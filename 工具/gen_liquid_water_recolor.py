#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_liquid_water_recolor.py -- 所有「液体」流体 = 原版水贴图换色 + 32 帧流动动画。

用户口径（2026-12-29）：「然后所有液体用水换色吧，加上流动」
    只改液体（gases 保持现状：16×16 静态单帧、无 .mcmeta）。

产出（每只液体 4 个文件）
=========================
    textures/block/<id>_still.png         16×512  (32 帧 × 16×16，照原版 water_still)
    textures/block/<id>_still.png.mcmeta  {"animation":{"frametime":2}}   （照原版 water_still）
    textures/block/<id>_flow.png          32×1024 (32 帧 × 32×32，照原版 water_flow)
    textures/block/<id>_flow.png.mcmeta   {"animation":{}}                （照原版 water_flow）

着色算法（确定性、可复现、幂等）
================================
1. 参照贴图：`预览/贴图干净化/_原版参照/water_still.png` / `water_flow.png`
   （缺件时只读回落到 build/moddev/artifacts/neoforge-*-client-extra-*.jar 内的
   assets/minecraft/textures/block/water_{still,flow}.png）。原版水是灰度
   (r==g==b) + alpha=180；alpha 逐像素原样保留（保持原版水的 alpha 结构）。
2. 每只液体的色阶 PALETTES[id]["tones"] 是从「改版前 16×16 静态 still 贴图」
   里提取的明暗色阶（按感知亮度 0.299R+0.587G+0.114B 升序），body 是改版前的
   主色（众数）。逐只核对：body 必在 tones 中且为 index 2（中档）。
3. 对每一张参照图，取全图灰度众数 g_mode（still=165, flow=161）为「主色锚」，
   用每个灰度档的**中点百分位** P(g)（原版水直方图分布）做单调映射：
       P <= P(g_mode) : [P_min .. P_mode] 映射到色阶 [tone0 .. body]
       P >  P(g_mode) : [P_mode .. P_max] 映射到色阶 [body .. tone_last]
   用分布（而非绝对亮度）做横向拉开：原版水 165/174 两档占 78%，线性亮度映射
   会把多档挤进相邻 RGB（取整后撞色，众数漂离 body）；百分位映射让主峰铺开在
   整条色阶上。空隙灰度按相邻档线性插值（确定、单调）。
   ⇒ 原版水的波纹/明暗结构逐像素单调保留（不产生噪声），g_mode 处**精确**落在
   body 色（R/G/B 原值），因此输出贴图的众数像素 = body（与改版前主色一致，
   不破坏 SmartPipeFilter CHIP_COLORS / 自测主色锚点）。
4. 硬断言（不过即非零退出）：
   * 输出尺寸 16×512 / 32×1024、帧数 32；
   * alpha 逐像素 == 参照图 alpha（180）；
   * 近白像素（L>0.85 且 chroma<0.08）== 0（整张 still 与 flow）；
   * 不透明像素众数 == body（still 与 flow）；
   * still / flow 字节不同；20 只液体两两不是同一份像素（防复制粘贴）；
   * 气体贴图在本次运行前后 sha256 不变（只写液体路径）。

幂等
====
输出只依赖 参照贴图 + 本文件硬编码 PALETTES + 原版 mcmeta 文本；
PNG 由 Pillow 确定性编码（无时间戳/随机），同内容不重写文件。
第二次运行应「written 0 / unchanged N」。

用法
====
    python 工具/gen_liquid_water_recolor.py            # = --install
    python 工具/gen_liquid_water_recolor.py --check    # 只校验磁盘现状（不写）
    python 工具/gen_liquid_water_recolor.py --list     # 列出液体 id
"""
from __future__ import annotations

import glob
import hashlib
import io
import json
import math
import os
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")

try:
    from PIL import Image
except Exception as exc:  # noqa: BLE001
    raise SystemExit("needs Pillow: %s" % exc)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                   "unit_operations", "textures", "block")
REF_DIR = os.path.join(ROOT, "预览", "贴图干净化", "_原版参照")
JAR_GLOB = os.path.join(ROOT, "build", "moddev", "artifacts",
                        "neoforge-*-client-extra-aka-minecraft-resources.jar")

STILL_W, STILL_H = 16, 512
FLOW_W, FLOW_H = 32, 1024
FRAMES = 32
BODY_INDEX = 2

# 照原版水实际 .mcmeta 的内容（仍/流）。
STILL_MCMETA = json.dumps(
    {"animation": {"frametime": 2}}, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
FLOW_MCMETA = json.dumps(
    {"animation": {}}, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"

# ── 液体清单（20 只）与改版前静态 still 提取的明暗色阶 ─────────────────────
# 只列液体；气体（19 只，chlorine/hydrogen/oxygen/sulfur_dioxide/sulfur_trioxide/
# mixed_gas/nitrogen/argon/carbon_dioxide/ammonia/carbon_monoxide/steam/nitric_oxide/
# nitrogen_dioxide/hydrogen_chloride/trichlorosilane/silane/ozone/hydrogen_sulfide）
# 不在本表，贴图保持现状不动。
# tones: 改版前 16×16 静态 still 的不透明色集合，按感知亮度升序（暗 → 亮）。
# body:  改版前 still 的不透明像素众数（= RAMPS/设计色的中档），也是换色后的主色锚。
PALETTES = {
    "coolant": {
        "body": 0x2C9184,
        "tones": [0x1B7A6E, 0x238679, 0x2C9184, 0x3C9D90],
    },
    "copper_sulfate_solution": {
        "body": 0x24558C,
        "tones": [0x134175, 0x1A4A81, 0x24558C, 0x346298],
    },
    "sodium_chloride_solution": {
        "body": 0x8E9AA3,
        "tones": [0x73828C, 0x7F8E98, 0x8E9AA3, 0x9DA7AF],
    },
    "sodium_hydroxide_solution": {
        "body": 0x889C92,
        "tones": [0x6F857A, 0x7B9086, 0x889C92, 0x96A79F],
    },
    "sulfuric_acid": {
        "body": 0xC9D6A8,
        "tones": [0xB1BF8C, 0xBCCA99, 0xC9D6A8, 0xD5E1B7],
    },
    "hydrofluoric_acid": {
        "body": 0xA8D6C9,
        "tones": [0x8CBFB1, 0x99CABC, 0xA8D6C9, 0xB7E1D5],
    },
    "phosphoric_acid": {
        "body": 0xD6C9A8,
        "tones": [0xBFB18C, 0xCABC99, 0xD6C9A8, 0xE1D5B7],
    },
    "rare_earth_leachate": {
        "body": 0x655A47,
        "tones": [0x4E4433, 0x594F3D, 0x655A47, 0x706552],
    },
    "rare_earth_filtrate": {
        "body": 0x989079,
        "tones": [0x817962, 0x8C856D, 0x989079, 0xA39C87],
    },
    "rare_earth_purified": {
        "body": 0x7F9890,
        "tones": [0x668178, 0x728C83, 0x7F9890, 0x8DA39C],
    },
    "molten_salt": {
        "body": 0xA79682,
        "tones": [0x907F6C, 0x9C8A77, 0xA79682, 0xB3A290],
    },
    "nitric_acid": {
        "body": 0xD9C49A,
        "tones": [0xC2AF8A, 0xCEBA92, 0xD9C49A, 0xE4CEA2, 0xF0D9AA],
    },
    "liquid_netherite": {
        "body": 0x8A6098,
        "tones": [0x7C518B, 0x835791, 0x8A6098, 0x916A9E, 0x9976A4],
    },
    "bionic_dragon_breath": {
        "body": 0xAC2C7A,
        "tones": [0x4C1636, 0x7E205A, 0xAC2C7A, 0xC46098, 0xC4A4BE],
    },
    "void_star_distillate": {
        "body": 0xAA6BAF,
        "tones": [0x9D57A2, 0xA360A8, 0xAA6BAF, 0xB177B5, 0xB887BB],
    },
    "void_breath_distillate": {
        "body": 0x70A79C,
        "tones": [0x5D9A8E, 0x65A195, 0x70A79C, 0x7DADA4, 0x8CB4AC],
    },
    "void_residue": {
        "body": 0x674C62,
        "tones": [0x5B3F55, 0x61465B, 0x674C62, 0x6E5469, 0x745D6F],
    },
    "lithium_sulfate_solution": {
        "body": 0x6A8E85,
        "tones": [0x5A8178, 0x61877E, 0x6A8E85, 0x75948D, 0x829A95],
    },
    "dimethyl_carbonate": {
        "body": 0x988F66,
        "tones": [0x8B8151, 0x91885A, 0x988F66, 0x9E9773, 0xA49F84],
    },
    "battery_electrolyte": {
        "body": 0x768C66,
        "tones": [0x658054, 0x6D865C, 0x768C66, 0x7F9372, 0x89997F],
    },
}

LIQUIDS = list(PALETTES.keys())

# 气体（只用于 --check / 运行前后不变确认；本脚本绝不写这些文件）。
GASES = [
    "chlorine", "hydrogen", "oxygen", "sulfur_dioxide", "sulfur_trioxide",
    "mixed_gas", "nitrogen", "argon", "carbon_dioxide", "ammonia",
    "carbon_monoxide", "steam", "nitric_oxide", "nitrogen_dioxide",
    "hydrogen_chloride", "trichlorosilane", "silane", "ozone", "hydrogen_sulfide",
]


def hex_to_rgb(v):
    return ((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF)


def rgb_to_hex(c):
    return (c[0] << 16) | (c[1] << 8) | c[2]


def lum01(c):
    return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255.0


def chroma01(c):
    return (max(c) - min(c)) / 255.0


def is_near_white(c):
    return lum01(c) > 0.85 and chroma01(c) < 0.08


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ── 参照贴图加载 ─────────────────────────────────────────────────────────────
_REF_CACHE = {}


def _load_ref(kind):
    """kind in {'still','flow'} -> RGBA Image of vanilla water（只读）。"""
    if kind in _REF_CACHE:
        return _REF_CACHE[kind]
    name = "water_%s.png" % kind
    data = None
    local = os.path.join(REF_DIR, name)
    if os.path.isfile(local):
        with open(local, "rb") as fh:
            data = fh.read()
        src = local
    else:
        jars = sorted(glob.glob(JAR_GLOB))
        if not jars:
            raise SystemExit("找不到原版参照 %s，也找不到 client-extra jar" % local)
        with zipfile.ZipFile(jars[-1]) as zf:
            arc = "assets/minecraft/textures/block/" + name
            data = zf.read(arc)
        src = "%s!%s" % (jars[-1], arc)
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    want = (STILL_W, STILL_H) if kind == "still" else (FLOW_W, FLOW_H)
    if im.size != want:
        raise SystemExit("参照 %s 尺寸 %s != %s" % (src, im.size, want))
    px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
    for i, (r, g, b, a) in enumerate(px):
        if not (r == g == b):
            raise SystemExit("参照 %s 不是灰度图（offset %d: %r）" % (src, i, (r, g, b, a)))
    counts = {}
    for (r, _g, _b, _a) in px:
        counts[r] = counts.get(r, 0) + 1
    mode = max(sorted(counts), key=lambda k: counts[k])
    gmin, gmax = min(counts), max(counts)
    total = len(px)
    # 每个灰度档的「中点百分位」P(g) ∈ (0,1)：=(更暗像素数 + 0.5*本档像素数)/总数。
    # 用分布而不是绝对亮度做映射 → 把原版水偏窄的主峰（165/174 占 78%）拉开到
    # 整条流体色阶，既保留波纹结构又不会让相邻灰度在 RGB 取整后粘成一档。
    pct = {}
    acc = 0
    for g in sorted(counts):
        pct[g] = (acc + 0.5 * counts[g]) / float(total)
        acc += counts[g]
    info = {
        "image": im,
        "pixels": px,
        "size": im.size,
        "frame": im.size[0],
        "frames": im.size[1] // im.size[0],
        "mode": mode,
        "gmin": gmin,
        "gmax": gmax,
        "pct": pct,
        "pct_min": pct[gmin],
        "pct_max": pct[gmax],
        "pct_mode": pct[mode],
        "alphas": sorted({p[3] for p in px}),
        "src": src,
    }
    if info["frames"] != FRAMES:
        raise SystemExit("参照 %s 帧数 %d != %d" % (src, info["frames"], FRAMES))
    _REF_CACHE[kind] = info
    return info


# ── 亮度 → 流体色阶 LUT ──────────────────────────────────────────────────────
def _lerp(a, b, t):
    return int(math.floor(a + (b - a) * t + 0.5))


def _ramp_at(tones, pos):
    pos = max(0.0, min(float(len(tones) - 1), pos))
    i = int(math.floor(pos))
    f = pos - i
    if i >= len(tones) - 1:
        return tones[-1]
    a, b = tones[i], tones[i + 1]
    return (_lerp(a[0], b[0], f), _lerp(a[1], b[1], f), _lerp(a[2], b[2], f))


def build_lut(fluid_id, kind):
    """该液体在该参照图上的 灰度→RGB 查找表（0..255）。"""
    if fluid_id not in PALETTES:
        raise KeyError("not a liquid in PALETTES: %s" % fluid_id)
    spec = PALETTES[fluid_id]
    body = hex_to_rgb(spec["body"])
    tones = [hex_to_rgb(t) for t in spec["tones"]]
    if len(tones) < 3 or tones[BODY_INDEX] != body:
        raise SystemExit("%s: tones[BODY_INDEX] != body" % fluid_id)
    ref = _load_ref(kind)
    mode = ref["mode"]
    pmin, pmax, pmode = ref["pct_min"], ref["pct_max"], ref["pct_mode"]
    pct = ref["pct"]
    lut = []
    for g in range(256):
        if g in pct:
            p = pct[g]
        elif g < ref["gmin"]:
            p = pmin
        elif g > ref["gmax"]:
            p = pmax
        else:
            # 参照图未出现的中间灰度：线性插值百分位（确定、单调）
            lo = max(k for k in pct if k < g)
            hi = min(k for k in pct if k > g)
            p = pct[lo] + (pct[hi] - pct[lo]) * (g - lo) / float(hi - lo)
        if p <= pmode:
            t = 1.0 if pmode == pmin else (p - pmin) / float(pmode - pmin)
            t = max(0.0, min(1.0, t))
            pos = t * BODY_INDEX
        else:
            t = 0.0 if pmax == pmode else (p - pmode) / float(pmax - pmode)
            t = max(0.0, min(1.0, t))
            pos = BODY_INDEX + t * (len(tones) - 1 - BODY_INDEX)
        lut.append(_ramp_at(tones, pos))
    if lut[mode] != body:
        raise SystemExit("%s/%s: LUT[mode] != body" % (fluid_id, kind))
    for g, c in enumerate(lut):
        if is_near_white(c):
            raise SystemExit("%s/%s: LUT gray=%d -> #%06X is near-white"
                             % (fluid_id, kind, g, rgb_to_hex(c)))
    return lut


_LUT_CACHE = {}


def get_lut(fluid_id, kind):
    key = (fluid_id, kind)
    if key not in _LUT_CACHE:
        _LUT_CACHE[key] = build_lut(fluid_id, kind)
    return _LUT_CACHE[key]


def recolor_sheet(fluid_id, kind):
    """返回着色后的 RGBA Image（尺寸同参照图）。"""
    ref = _load_ref(kind)
    lut = get_lut(fluid_id, kind)
    out = Image.new("RGBA", ref["size"])
    dst = out.load()
    w, h = ref["size"]
    src_px = ref["pixels"]
    i = 0
    for y in range(h):
        for x in range(w):
            r, _g, _b, a = src_px[i]
            i += 1
            cr, cg, cb = lut[r]
            dst[x, y] = (cr, cg, cb, a)
    return out


def encode_png(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


# ── 单只液体的 4 件产物（bytes） ─────────────────────────────────────────────
_ASSET_CACHE = {}


def liquid_assets(fluid_id):
    """{filename: bytes} — still/flow png + 各自 .png.mcmeta（确定性）。"""
    if fluid_id in _ASSET_CACHE:
        return _ASSET_CACHE[fluid_id]
    if fluid_id not in PALETTES:
        raise KeyError("not a liquid: %s" % fluid_id)
    out = {}
    for kind, mc in (("still", STILL_MCMETA), ("flow", FLOW_MCMETA)):
        im = recolor_sheet(fluid_id, kind)
        name = "%s_%s.png" % (fluid_id, kind)
        out[name] = encode_png(im)
        out[name + ".mcmeta"] = mc
    _ASSET_CACHE[fluid_id] = out
    return out


def _validate_assets(fluid_id):
    """硬断言：尺寸/帧数/alpha/近白/众数/结构。返回摘要 dict。"""
    spec = PALETTES[fluid_id]
    body = hex_to_rgb(spec["body"])
    refs = {k: _load_ref(k) for k in ("still", "flow")}
    out = {}
    for kind, want_size in (("still", (STILL_W, STILL_H)), ("flow", (FLOW_W, FLOW_H))):
        im = recolor_sheet(fluid_id, kind)
        if im.size != want_size or im.mode != "RGBA":
            raise SystemExit("%s_%s: size/mode %s %s" % (fluid_id, kind, im.size, im.mode))
        w, h = im.size
        if h % w or h // w != FRAMES:
            raise SystemExit("%s_%s: frame count %s != %d" % (fluid_id, kind, h // w, FRAMES))
        px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
        ref_px = refs[kind]["pixels"]
        # alpha 逐像素同参照（原版水 alpha 结构）
        alpha_ok = all(px[i][3] == ref_px[i][3] for i in range(len(px)))
        if not alpha_ok:
            raise SystemExit("%s_%s: alpha 结构偏离原版水" % (fluid_id, kind))
        near_white = sum(1 for c in px if c[3] >= 128 and is_near_white(c))
        if near_white != 0:
            raise SystemExit("%s_%s: near-white=%d" % (fluid_id, kind, near_white))
        counts = {}
        for (r, g, b, a) in px:
            if a >= 128:
                counts[(r, g, b)] = counts.get((r, g, b), 0) + 1
        dom = max(sorted(counts), key=lambda k: counts[k])
        if dom != body:
            raise SystemExit("%s_%s: dominant #%06X != body #%06X"
                             % (fluid_id, kind, rgb_to_hex(dom), rgb_to_hex(body)))
        out[kind] = {
            "size": im.size,
            "frames": FRAMES,
            "alpha": refs[kind]["alphas"],
            "near_white": near_white,
            "dominant": rgb_to_hex(dom),
            "colors": len(counts),
            "sha": sha256_bytes(encode_png(im)),
        }
    a = liquid_assets(fluid_id)
    if a["%s_still.png" % fluid_id] == a["%s_flow.png" % fluid_id]:
        raise SystemExit("%s: still == flow bytes" % fluid_id)
    return out


def write_liquid(fluid_id, verbose=False):
    """写一只液体的 4 件产物（字节相同则不重写）。返回 {filename: bytes}。"""
    assets = liquid_assets(fluid_id)
    _validate_assets(fluid_id)
    written = unchanged = 0
    for name, data in assets.items():
        path = os.path.join(TEX, name)
        old = None
        if os.path.isfile(path):
            with open(path, "rb") as fh:
                old = fh.read()
        if old == data:
            unchanged += 1
            continue
        os.makedirs(TEX, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        written += 1
    if verbose:
        print("  %-28s written=%d unchanged=%d" % (fluid_id, written, unchanged))
    return assets


def _gas_snapshot():
    snap = {}
    for g in GASES:
        for suffix in ("_still.png", "_flow.png"):
            p = os.path.join(TEX, g + suffix)
            snap[g + suffix] = sha256_file(p) if os.path.isfile(p) else None
    return snap


def _check_gases_untouched(before=None):
    """气体必须仍是 16×16 静态单帧、无 .mcmeta（现状不动）。"""
    bad = []
    for g in GASES:
        for suffix in ("_still", "_flow"):
            p = os.path.join(TEX, g + suffix + ".png")
            meta = p + ".mcmeta"
            if not os.path.isfile(p):
                bad.append("missing %s" % os.path.basename(p))
                continue
            if os.path.isfile(meta):
                bad.append("gas %s has .mcmeta" % os.path.basename(p))
            im = Image.open(p)
            if im.size != (16, 16):
                bad.append("gas %s size %s != 16x16" % (os.path.basename(p), im.size))
    if before is not None:
        after = _gas_snapshot()
        for k, v in before.items():
            if after.get(k) != v:
                bad.append("gas texture changed: %s" % k)
    return bad


def check_all():
    """只校验磁盘（不写）。返回失败列表。"""
    bad = []
    for fid in LIQUIDS:
        _validate_assets(fid)
        assets = liquid_assets(fid)
        for name, data in assets.items():
            path = os.path.join(TEX, name)
            if not os.path.isfile(path):
                bad.append("missing %s" % name)
                continue
            with open(path, "rb") as fh:
                if fh.read() != data:
                    bad.append("out of date: %s" % name)
    bad += _check_gases_untouched()
    # 防复制粘贴：20 只液体 still 像素两两不同；flow 同
    seen = {}
    for fid in LIQUIDS:
        for kind in ("still", "flow"):
            im = recolor_sheet(fid, kind)
            key = hashlib.md5(im.tobytes()).hexdigest()
            if key in seen:
                bad.append("pixel-identical: %s_%s == %s" % (fid, kind, seen[key]))
            seen[key] = "%s_%s" % (fid, kind)
    return bad


def main(argv):
    args = argv[1:]
    if "--list" in args:
        print("liq %d: %s" % (len(LIQUIDS), ", ".join(LIQUIDS)))
        print("gas %d (untouched): %s" % (len(GASES), ", ".join(GASES)))
        return 0
    if "--check" in args:
        bad = check_all()
        if bad:
            print("CHECK FAILED (%d):" % len(bad))
            for b in bad[:60]:
                print("  - " + b)
            return 1
        print("CHECK OK: %d liquids (water-recolor 32-frame animation + mcmeta), "
              "%d gases untouched 16x16 static" % (len(LIQUIDS), len(GASES)))
        return 0

    before = _gas_snapshot()
    print("liquid water recolor: %d liquids (gases %d untouched)" % (len(LIQUIDS), len(GASES)))
    print("ref still: %s  (mode gray=%d, %d frames)" % (
        _load_ref("still")["src"], _load_ref("still")["mode"], _load_ref("still")["frames"]))
    print("ref flow : %s  (mode gray=%d, %d frames)" % (
        _load_ref("flow")["src"], _load_ref("flow")["mode"], _load_ref("flow")["frames"]))
    rows = []
    for fid in LIQUIDS:
        info = _validate_assets(fid)
        assets = liquid_assets(fid)
        written = unchanged = 0
        for name, data in assets.items():
            path = os.path.join(TEX, name)
            old = None
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    old = fh.read()
            if old == data:
                unchanged += 1
            else:
                with open(path, "wb") as fh:
                    fh.write(data)
                written += 1
        rows.append((fid, info["still"]["dominant"], info["still"]["colors"],
                     info["flow"]["colors"], info["still"]["near_white"],
                     info["flow"]["near_white"], written, unchanged,
                     "%.3f/%.3f" % (lum01(hex_to_rgb(PALETTES[fid]["body"])),
                                    chroma01(hex_to_rgb(PALETTES[fid]["body"])))))

    bad = check_all()
    bad += _check_gases_untouched(before)
    print("%-28s %-8s %-6s %-6s %-4s %-4s %-7s %-9s %s"
          % ("liquid", "body", "c_st", "c_fl", "nw_s", "nw_f", "written", "unchanged", "L/chroma"))
    for r in rows:
        print("%-28s #%06X %-6d %-6d %-4d %-4d %-7d %-9d %s" % r)
    # 防复制粘贴
    seen = {}
    for fid in LIQUIDS:
        for kind in ("still", "flow"):
            im = recolor_sheet(fid, kind)
            key = hashlib.md5(im.tobytes()).hexdigest()
            if key in seen:
                bad.append("pixel-identical: %s_%s == %s" % (fid, kind, seen[key]))
            seen[key] = "%s_%s" % (fid, kind)
    print("-" * 92)
    print("outputs: %d liquids x 4 files = %d files "
          "(still 16x512 32f, flow 32x1024 32f, 2 mcmeta each)"
          % (len(LIQUIDS), len(LIQUIDS) * 4))
    print("gases: %d untouched (16x16 static, no mcmeta)" % len(GASES))
    if bad:
        print("\nFAILURES:")
        for b in bad:
            print("  - " + b)
        return 1
    total_written = sum(r[6] for r in rows)
    total_unchanged = sum(r[7] for r in rows)
    print("\nALL OK: written=%d unchanged=%d (rerun should be written=0)"
          % (total_written, total_unchanged))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
