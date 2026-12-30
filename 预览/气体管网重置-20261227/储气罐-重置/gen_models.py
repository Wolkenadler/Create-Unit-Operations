#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
储气罐 gas_tank · 新一系 V5 模型 JSON 草案生成器（第四版：Create 式储罐剪影 + 铁灰蓝 · 幂等可重跑）
================================================================================
按现状真实状态结构生成（不增删属性、不改变体键、不改模型文件名）：
  blockstates/gas_tank.json  ← 24 个变体：bottom × shape × top（与现状逐字节一致）
  models/block/gas_tank_<role>[_<shape>].json × 24（role = single/bottom/middle/top；
        shape = plain/window/window_nw/window_sw/window_ne/window_se）

几何（单位 px，0..16；全部 16×16 满格整盒，盒与盒只贴面、不相交、无同向共面）：
  Create fluid_tank 的 4 / 8 / 4 竖向节奏，做成我们自己的 1×1×1 格模板：
      ylo = 4 if bottom else 0      yhi = 12 if top else 16
  base  (0,0,0)-(16,4,16)    bottom=true：底座箍 4px（down 面 = 底面贴图；四侧取桶壁贴图 row 12..15）
  body  (0,ylo,0)-(16,yhi,16) 桶身带（四侧取统一桶壁贴图；开窗面取「素面凹槽盲窗」贴图）
  lid   (0,12,0)-(16,16,16)  top=true：顶盖箍 4px（up 面 = 盖面贴图；四侧取桶壁贴图 row 0..3）
  → single 3 盒 / bottom 2 盒 / middle 1 盒 / top 2 盒；六个 shape 同盒表，只有开窗面的贴图不同
    （window = 四侧盲窗；window_nw = north+west；window_sw = south+west；
      window_ne = north+east；window_se = south+east，与旧模型 win.* 逐面对应）。
  横并：所有盒 x/z 0..16 满格 → 相邻格贴面齐平、无内缩缝；桶壁贴图/压边箍带跨格连续成整面/整圈。
  竖叠：body 上下顶满（ylo=0 / yhi=16）→ 接缝空档 0；贴图 v = 16 − y，段间差 16 的整数倍 →
        iron 底纹与竖筋同相位连纹；整罐只在最底（base 4px）与最顶（lid 4px）各有一道厚压边；
        盲窗固定在 body 的 row 4..11 → 竖叠后窗按 16px 节距排成一列。
  UV：工具/gen_v5_blocks_assets.face_uv_rect 同口径（16×16 贴图按方块投影逐像素对位）；
      四侧整面 [0, v0, 16, v1]；up / down 整面 [0, 0, 16, 16]。
自检：盒子不相交 / 同向共面 0 / UV∈[0,16] / 贴图文件齐全 / 每盒 1..6 面 /
      竖直段包围盒一致与盖板期望（check_variant_continuity 口径）。
运行：python gen_models.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")
MODELS_DIR = os.path.join(HERE, "models", "block")
BLOCKSTATES_DIR = os.path.join(HERE, "blockstates")
NS = "unit_operations"

FACES = ("north", "south", "east", "west", "up", "down")
SIDE = ("north", "south", "east", "west")
SHAPES = ("plain", "window", "window_nw", "window_sw", "window_ne", "window_se")
VERTICALS = ("single", "top", "middle", "bottom")
STATE = {
    "single": (True, True),    # (top, bottom)
    "top": (True, False),
    "middle": (False, False),
    "bottom": (False, True),
}
WIN_SIDES = {
    "plain": (),
    "window": ("north", "south", "east", "west"),
    "window_nw": ("north", "west"),
    "window_sw": ("south", "west"),
    "window_ne": ("north", "east"),
    "window_se": ("south", "east"),
}
ROLE_FOR = {(True, True): "single", (True, False): "top",
            (False, False): "middle", (False, True): "bottom"}


def model_name(role, shape):
    return "gas_tank_%s%s" % (role, "" if shape == "plain" else "_" + shape)


# ═══════════════════════════════════════════════════════════════════════════
# 几何口径（与 工具/gen_v5_blocks_assets.py 逐字一致）
# ═══════════════════════════════════════════════════════════════════════════
def face_uv_rect(b, face):
    x0, y0, z0, x1, y1, z1 = b
    if face == "north":
        return [x0, 16 - y1, x1, 16 - y0]
    if face == "south":
        return [16 - x1, 16 - y1, 16 - x0, 16 - y0]
    if face == "west":
        return [z0, 16 - y1, z1, 16 - y0]
    if face == "east":
        return [16 - z1, 16 - y1, 16 - z0, 16 - y0]
    if face == "up":
        return [x0, z0, x1, z1]
    return [x0, 16 - z1, x1, 16 - z0]


# ═══════════════════════════════════════════════════════════════════════════
# 盒表：每格只有 base / body / lid 三个 16×16 满格整盒
# ═══════════════════════════════════════════════════════════════════════════
def boxes_for(vertical, shape):
    """返回 [(name, bbox, {face: texture_key})]，bbox = (x0,y0,z0,x1,y1,z1)。"""
    top, bottom = STATE[vertical]
    ylo = 4 if bottom else 0
    yhi = 12 if top else 16
    win = WIN_SIDES[shape]
    out = []
    if bottom:
        out.append(("base", (0, 0, 0, 16, 4, 16),
                    {"north": "side", "south": "side", "east": "side", "west": "side",
                     "down": "down"}))
    out.append(("body", (0, ylo, 0, 16, yhi, 16),
                {f: ("win" if f in win else "side") for f in SIDE}))
    if top:
        out.append(("lid", (0, 12, 0, 16, 16, 16),
                    {"north": "side", "south": "side", "east": "side", "west": "side",
                     "up": "up"}))
    return out


def num(v):
    v = round(float(v), 4)
    return int(v) if v == int(v) else v


def build_model(vertical, shape):
    boxes = boxes_for(vertical, shape)
    elements = []
    used = set()
    for name, b, texmap in boxes:
        faces = {}
        for face in FACES:
            if face not in texmap:
                continue
            faces[face] = {"uv": [num(v) for v in face_uv_rect(b, face)],
                           "texture": "#" + texmap[face]}
            used.add(texmap[face])
        assert 1 <= len(faces) <= 6, (name, faces)
        elements.append({"name": name,
                         "from": [num(v) for v in b[:3]],
                         "to": [num(v) for v in b[3:]],
                         "faces": faces})
    texs = {}
    for key in ("side", "win", "up", "down"):
        if key not in used:
            continue
        if key == "side":
            ref = "gas_tank_v5_%s_side" % vertical
        elif key == "win":
            ref = "gas_tank_v5_%s_win" % vertical
        elif key == "up":
            ref = "gas_tank_v5_top"
        else:
            ref = "gas_tank_v5_bottom"
        texs[key] = "%s:block/%s" % (NS, ref)
    texs = dict(particle="%s:block/gas_tank_v5_%s_side" % (NS, vertical), **texs)
    return {
        "parent": "block/block",
        "ambientocclusion": False,
        "textures": texs,
        "elements": elements,
    }


def build_blockstate():
    # 键序照现状 src/.../blockstates/gas_tank.json → 输出与现状文件逐字节一致
    variants = {}
    for bottom in (False, True):
        for top in (False, True):
            role = ROLE_FOR[(top, bottom)]
            for shape in sorted(SHAPES):
                key = "bottom=%s,shape=%s,top=%s" % (
                    "true" if bottom else "false", shape, "true" if top else "false")
                variants[key] = {"model": "%s:block/%s" % (NS, model_name(role, shape))}
    return {"variants": variants}


# ═══════════════════════════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════════════════════════
def _axis_overlap(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)


def self_check(models):
    errs = []
    for name, m in models.items():
        els = m["elements"]
        for e in els:
            f, t = e["from"], e["to"]
            if not all(0 <= f[i] < t[i] <= 16 for i in range(3)):
                errs.append("%s %s 越界/空盒" % (name, e.get("name")))
            if not 1 <= len(e["faces"]) <= 6:
                errs.append("%s %s 面数 %d" % (name, e.get("name"), len(e["faces"])))
            for fc, spec in e["faces"].items():
                uv = spec["uv"]
                if not (len(uv) == 4 and all(0 <= v <= 16 for v in uv)):
                    errs.append("%s %s %s UV 越界 %s" % (name, e.get("name"), fc, uv))
                ref = spec["texture"][1:]
                if ref not in m["textures"]:
                    errs.append("%s %s 贴图键缺失 %s" % (name, e.get("name"), ref))
                    continue
                png = m["textures"][ref].split(":block/")[1] + ".png"
                if not os.path.isfile(os.path.join(TEX_DIR, png)):
                    errs.append("%s 贴图文件缺失 %s" % (name, png))
        for i in range(len(els)):
            a = els[i]["from"] + els[i]["to"]
            for j in range(i + 1, len(els)):
                b = els[j]["from"] + els[j]["to"]
                ox = _axis_overlap(a[0], a[3], b[0], b[3])
                oy = _axis_overlap(a[1], a[4], b[1], b[4])
                oz = _axis_overlap(a[2], a[5], b[2], b[5])
                if ox > 1e-6 and oy > 1e-6 and oz > 1e-6:
                    errs.append("%s 盒相交 %s × %s" % (name, els[i]["name"], els[j]["name"]))
                for axis in range(3):
                    for side in (0, 1):
                        pa = a[axis + (3 if side else 0)]
                        pb = b[axis + (3 if side else 0)]
                        if abs(pa - pb) > 1e-6:
                            continue
                        o = [_axis_overlap(a[k], a[k + 3], b[k], b[k + 3])
                             for k in range(3) if k != axis]
                        if o[0] > 1e-6 and o[1] > 1e-6:
                            errs.append("%s 同向共面 %s × %s axis=%d" % (
                                name, els[i]["name"], els[j]["name"], axis))
    for shape in SHAPES:
        bbs = {}
        caps = {}
        for v in VERTICALS:
            els = models[model_name(v, shape)]["elements"]
            xs = [e["from"][0] for e in els] + [e["to"][0] for e in els]
            ys = [e["from"][1] for e in els] + [e["to"][1] for e in els]
            zs = [e["from"][2] for e in els] + [e["to"][2] for e in els]
            bbs[v] = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
            up = any("up" in e["faces"] and e["to"][1] > 16 - 1e-6 for e in els)
            down = any("down" in e["faces"] and e["from"][1] < 1e-6 for e in els)
            caps[v] = (up, down)
        ref = bbs["single"]
        for v in VERTICALS:
            bb = bbs[v]
            if not (bb == ref == (0, 0, 0, 16, 16, 16)):
                errs.append("%s role %s 包围盒 %s != (0,0,0,16,16,16)" % (shape, v, bb))
        want = {"single": (True, True), "top": (True, False),
                "middle": (False, False), "bottom": (False, True)}
        for v in VERTICALS:
            if caps[v] != want[v]:
                errs.append("%s role %s 盖板 %s != %s" % (shape, v, caps[v], want[v]))
    return errs


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_if_changed(path, data):
    if os.path.isfile(path):
        with open(path, "rb") as f:
            old = f.read()
        if old == data:
            return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    return True


def main():
    models = {}
    for v in VERTICALS:
        for shape in SHAPES:
            models[model_name(v, shape)] = build_model(v, shape)
    assert {k: json_bytes(m) for k, m in models.items()} == \
           {k: json_bytes(build_model(v, sh)) for v in VERTICALS for sh in SHAPES
            for k in [model_name(v, sh)]}
    errs = self_check(models)
    if errs:
        print("MODEL SELF-CHECK FAILED (%d):" % len(errs))
        for e in errs[:40]:
            print("  -", e)
        raise SystemExit(1)
    os.makedirs(MODELS_DIR, exist_ok=True)
    n_written = 0
    for name in sorted(models):
        n_written += write_if_changed(os.path.join(MODELS_DIR, name + ".json"),
                                      json_bytes(models[name]))
    bs = build_blockstate()
    n_written += write_if_changed(os.path.join(BLOCKSTATES_DIR, "gas_tank.json"),
                                  json_bytes(bs))
    total_el = sum(len(m["elements"]) for m in models.values())
    total_fc = sum(len(e["faces"]) for m in models.values() for e in m["elements"])
    print("gas_tank V5 (iron-blue Create-style) models: %d model JSON + 1 blockstate (written %d changed)" % (
        len(models), n_written))
    print("  self-check OK: 0 box overlap / 0 same-direction coplanar / UV<=16 / "
          "textures present / 1..6 faces / vertical family consistent / caps OK")
    print("  elements=%d faces=%d" % (total_el, total_fc))


if __name__ == "__main__":
    main()
