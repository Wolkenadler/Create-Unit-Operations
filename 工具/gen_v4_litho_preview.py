#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_litho_preview.py —— 第四代 · 光刻机（第 24 台，方案 B）预览。

只读 / 只写预览：
  读  src/main/java/.../block/LithographyLayout.java     （旧 60 格 ID 表，解析后与脚本内副本逐格比对）
  读  src/main/java/.../bootstrap/ModV4Blocks.java       （39 个 v4 方块 id）
  读  src/main/resources/.../textures/block/             （v4_* / v4c_* v5 贴图、旧 lithography_parts.png 图集、v4p_* 端口、v4_console_*）
  读  src/main/resources/.../models/block/               （旧 12 件模型；machine_fe_port / machine_console_clean 统一中控台模型）
  读  src/main/resources/.../lang/zh_cn.json             （中文显示名）
  写  预览/第四代-光刻机-20261226/index.html              （自包含，图片 base64 内嵌）
  写  预览/第四代-光刻机-20261226/_plan.md
  写  预览/第四代-光刻机-20261226/_views/*.png            （现状 / 第四代 渲染 + 层图）

口径（2026-12-26 方案 B）：
  · 尺寸 5(X) × 3(Z) × 4(Y) = 60 格不变；53 固体 + 7 空气（空气格坐标与旧布局逐格一致）。
  · 不用旧 12 件：改用第四代 39 个 v4 方块里的通用件 + 8 功能头；无核心方块。
  · K = 统一中控台 machine_console_lithography（新方块，待注册；原位 (2,1,0)、authored 朝向 NORTH=0）。
  · A = 标准端口 machine_fe_port（原位 (1,2,2)、authored 朝向 SOUTH=2 朝背面外）；不新增物品口。
  · 渲染：v5 贴图真值（src 里的 v4_* 基础贴图 + v4c_* 连纹贴图，按 6 邻同 block id 取 mask）；
    现状 = src 旧模型 + 64×64 图集 lithography_parts.png（模型 UV 0..16 × 4 = 图集像素）。
  · 只写预览目录；不改 src / 不构建 / 不部署 / 不 commit。

跑法：python 工具/gen_v4_litho_preview.py
"""
import base64
import hashlib
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

import numpy as np
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import machine_render as R               # noqa: E402
import gen_v4_blocks_assets as B         # noqa: E402  （V4_BLOCKS / TEXDIR / ASSETS）
import gen_v4_machines_preview as M      # noqa: E402  （TOK / FIN_BASE_PID / parse_grid / FACE_DIRS）
import v4_textures_v5 as V5              # noqa: E402  （CONN_FACES 真值）

OUT = os.path.join(ROOT, "预览", "第四代-光刻机-20261226")
VIEWDIR = os.path.join(OUT, "_views")
ASSETS = B.ASSETS
TEXDIR = B.TEXDIR
MODELDIR = os.path.join(ASSETS, "models", "block")
LANG = os.path.join(ASSETS, "lang", "zh_cn.json")
JAVA_ROOT = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
LITHO_JAVA = os.path.join(JAVA_ROOT, "block", "LithographyLayout.java")
MODV4_JAVA = os.path.join(JAVA_ROOT, "bootstrap", "ModV4Blocks.java")

BG = (22, 24, 28)
FACES = ("north", "south", "east", "west", "up", "down")
FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
DIR_ZH = {0: "北（-Z，正面）", 1: "东（+X）", 2: "南（+Z，背面）", 3: "西（-X）"}
NORTH, SOUTH = 0, 2

SKY = 5       # SIZE_X
SKZ = 3       # SIZE_Z
SKY_H = 4     # SIZE_Y

# ══════════════════════════════════════════════════════════════════════════
# 一、旧布局（= LithographyLayout.ID 的脚本副本，运行时解析 Java 源逐格比对）
# ══════════════════════════════════════════════════════════════════════════
OLD_ID = [
    [  # Y0 —— 基座 + 晶圆台
        ["plinth", "plinth", "air", "plinth", "plinth"],
        ["plinth", "plinth", "wafer_stage", "plinth", "plinth"],
        ["plinth", "plinth", "plinth", "plinth", "plinth"],
    ],
    [  # Y1 —— 投影物镜 + 主机柜（控制器）
        ["frame_post", "casing", "control_panel", "casing", "frame_post"],
        ["casing", "air", "lens_barrel", "air", "casing"],
        ["frame_post", "casing", "casing", "casing", "frame_post"],
    ],
    [  # Y2 —— 掩模台
        ["frame_post", "casing", "viewport", "casing", "frame_post"],
        ["vent_panel", "air", "reticle_stage", "air", "vent_panel"],
        ["frame_post", "fe_port", "viewport", "casing", "frame_post"],
    ],
    [  # Y3 —— 汞灯室
        ["frame_post", "frame_beam", "viewport", "frame_beam", "frame_post"],
        ["vent_panel", "air", "source_chamber", "air", "vent_panel"],
        ["frame_post", "frame_beam", "casing", "frame_beam", "frame_post"],
    ],
]

OLD_PARTS = ["casing", "plinth", "frame_post", "frame_beam", "wafer_stage", "lens_barrel",
             "control_panel", "reticle_stage", "source_chamber", "viewport", "vent_panel", "fe_port"]


def old_authored_facing(x, y, z):
    """与 LithographyLayout.expectedAuthoredFacing 逐条同规则：特征面朝外。"""
    if x == 2 and z == 0 and y in (1, 2, 3):
        return NORTH          # 控制器 / 掩模插入口 / 顶部观察窗
    if x == 2 and y == 2 and z == 2:
        return SOUTH          # 背面观察窗
    if x == 1 and y == 2 and z == 2:
        return SOUTH          # fe_port，警示面朝 +Z（朝外）
    return None


def parse_java_old_table(path):
    """解析 LithographyLayout.java 的 ID 表（[y][z][x] → 短名 / 'air'）。"""
    src = open(path, encoding="utf-8").read()
    i = src.index("private static final String[][][] ID = {")
    j = src.index("};", i)
    rows = []
    for line in src[i:j].splitlines():
        code = line.split("//", 1)[0].strip()
        if not code.startswith("{"):
            continue
        toks = []
        for m in re.finditer(r'"([a-z_]+)"|\bAIR\b', code):
            toks.append("air" if m.group(0) == "AIR" else m.group(1))
        if len(toks) == SKY:
            rows.append(toks)
    if len(rows) != SKY_H * SKZ:
        raise AssertionError("解析 LithographyLayout.ID 得到 %d 行 != %d" % (len(rows), SKY_H * SKZ))
    return [[rows[y * SKZ + z] for z in range(SKZ)] for y in range(SKY_H)]


def parse_modv4_ids(path):
    src = open(path, encoding="utf-8").read()
    i = src.index("public static final String[] IDS = {")
    j = src.index("};", i)
    return re.findall(r'"([a-z0-9_]+)"', src[i:j])


# ══════════════════════════════════════════════════════════════════════════
# 二、第四代布局（方案 B）—— token 同 gen_v4_machines_preview.TOK
#   pl 基座 / cb 柜体 / sh 重型壳 / rf 屋面 / ps 立柱 / bm 横梁
#   wb 蓝窗 / wa 黄光窗 / wq 石英窗 / vt 排气罩 / gr 通风栅
#   st 载台 / pt 转盘 / hp 热台 / cv 传送带 / tk 槽 / el 电极 / cr 坩埚
#   ph 压机头 / sc 控制屏 / bb 母排
#   bl 刀头 / bo 键合头 / ca 承载头 / so 显微头 / eb 电子束柱 / pb 探针卡 / sn 扫描头 / tg 靶盘
#   K 统一中控台（光刻机中控台，新方块 machine_console_lithography）
#   A 标准端口（旧 fe_port 原位 → machine_fe_port，朝背面外）
#   . 空气
# ══════════════════════════════════════════════════════════════════════════
V4_LAYOUT = """
y=0
pl:cream pl:cream . pl:cream pl:cream
pl:cream pl:cream st pl:cream pl:cream
pl:cream pl:cream pl:cream pl:cream pl:cream
y=1
ps cb K cb ps
cb . so . cb
ps cb cb cb ps
y=2
ps cb wb cb ps
vt . st . vt
ps A wb cb ps
y=3
ps bm wb bm ps
vt . hp . vt
ps bm cb bm ps
"""

CONSOLE_ID = "machine_console_lithography"     # 新方块（待注册）
CONSOLE_MODEL = "machine_console_clean"        # 统一中控台模型（north = 正面 CRT 屏）
CONSOLE_FACING = NORTH                         # 原位 = 旧 control_panel 的朝向（朝北 = 朝正面外）
PORT_ID = "machine_fe_port"                    # 既有标准 FE 端口
PORT_FACING = SOUTH                            # 原位 = 旧 fe_port 的朝向（朝南 = 朝背面外）


def v4_id_for_token(tok):
    """token → (blockId, pid, finish)。id 必须命中 ModV4Blocks.IDS。"""
    base, _, fin = tok.partition(":")
    if base not in M.TOK:
        raise AssertionError("未知 token %r" % (tok,))
    pid = M.TOK[base]
    fb = M.FIN_BASE_PID.get(pid)
    if fin:
        if fb is None:
            raise AssertionError("token %r 的件 %s 不支持饰面" % (tok, pid))
        if fin == fb:
            raw = "v4_" + pid          # 饰面 == 基色 → 已注册的基础 id（pl:cream → v4_plinth）
        else:
            raw = "v4_%s_%s" % (pid, fin)
    else:
        raw = "v4_" + pid
    return raw, pid, (fin if fin else None)


def decode_layout(text, ids39):
    layers = M.parse_grid(text)
    if len(layers) != SKY_H:
        raise AssertionError("层数 %d != %d" % (len(layers), SKY_H))
    cells = {}
    for y, layer in enumerate(layers):
        if len(layer) != SKZ:
            raise AssertionError("y=%d 行数 %d != %d" % (y, len(layer), SKZ))
        for z, row in enumerate(layer):
            if len(row) != SKY:
                raise AssertionError("y=%d z=%d 列数 %d != %d" % (y, z, len(row), SKY))
            for x, tok in enumerate(row):
                if tok == ".":
                    cells[(x, y, z)] = {"tok": ".", "kind": "air", "bid": "minecraft:air"}
                elif tok == "K":
                    cells[(x, y, z)] = {"tok": "K", "kind": "console", "bid": CONSOLE_ID,
                                        "model": CONSOLE_MODEL, "facing": CONSOLE_FACING}
                elif tok == "A":
                    cells[(x, y, z)] = {"tok": "A", "kind": "port", "bid": PORT_ID,
                                        "model": PORT_ID, "facing": PORT_FACING}
                else:
                    bid, pid, fin = v4_id_for_token(tok)
                    if bid not in ids39:
                        raise AssertionError("token %r → %s 不在 39 个已注册 v4 方块里" % (tok, bid))
                    cells[(x, y, z)] = {"tok": tok, "kind": "v4", "bid": bid, "pid": pid, "fin": fin}
    return cells


# ══════════════════════════════════════════════════════════════════════════
# 三、贴图 / 模型加载
# ══════════════════════════════════════════════════════════════════════════
_TEX = {}


def load_named_tex(name):
    """src textures/block/<name>.png（16×16）→ float32 RGBA。"""
    key = ("named", name)
    if key not in _TEX:
        p = os.path.join(TEXDIR, name + ".png")
        if not os.path.isfile(p):
            raise AssertionError("缺贴图: " + p)
        im = Image.open(p).convert("RGBA")
        if im.size != (16, 16):
            raise AssertionError("贴图不是 16×16: %s %r" % (name, im.size))
        _TEX[key] = np.asarray(im, dtype=np.float32)
    return _TEX[key]


def load_raw_tex(name):
    """原始分辨率贴图（旧 64×64 图集 etc.）→ float32 RGBA。"""
    key = ("raw", name)
    if key not in _TEX:
        p = os.path.join(TEXDIR, name + ".png")
        if not os.path.isfile(p):
            raise AssertionError("缺贴图: " + p)
        im = Image.open(p).convert("RGBA")
        _TEX[key] = np.asarray(im, dtype=np.float32)
    return _TEX[key]


def rotate_box(frm, to, facing):
    """绕格中心 (8,8,8) 顺时针旋转 facing×90°（同 audit_machines_visual.rotate_box）。"""
    if facing in (0, -1):
        return list(frm), list(to)
    pts = [tuple(frm), tuple(to)]
    for _ in range(facing % 4):
        pts = [(16 - p[2], p[1], p[0]) for p in pts]
    return ([min(p[0] for p in pts), min(p[1] for p in pts), min(p[2] for p in pts)],
            [max(p[0] for p in pts), max(p[1] for p in pts), max(p[2] for p in pts)])


_MODEL_CACHE = {}


def _load_model(name):
    if name not in _MODEL_CACHE:
        p = os.path.join(MODELDIR, name + ".json")
        if not os.path.isfile(p):
            raise AssertionError("缺模型: " + p)
        _MODEL_CACHE[name] = json.load(open(p, encoding="utf-8"))
    return _MODEL_CACHE[name]


def src_model_tris(model_name, x, y, z, facing, uv_scale=1.0):
    """读 src 模型 JSON → 三角面列表（UV = 模型 0..16 空间 × uv_scale；旧图集 uv_scale=4）。"""
    model = _load_model(model_name)
    texs, texmap = [], {}
    for k, ref in (model.get("textures") or {}).items():
        if k == "particle" or ref is None:
            continue
        p = ref.split(":", 1)[1] if ":" in ref else ref
        if p.startswith("block/"):
            p = p[6:]
        texmap[k] = len(texs)
        texs.append(load_raw_tex(p) if uv_scale != 1.0 else load_named_tex(p))
    tris = []
    for e in model.get("elements", []):
        f2, t2 = rotate_box(e["from"], e["to"], facing if facing >= 0 else 0)
        f2 = (f2[0] + x * 16.0, f2[1] + y * 16.0, f2[2] + z * 16.0)
        t2 = (t2[0] + x * 16.0, t2[1] + y * 16.0, t2[2] + z * 16.0)
        for face, spec in (e.get("faces") or {}).items():
            ref = spec.get("texture", "#missing").lstrip("#")
            key = texmap.get(ref, 0)
            uv = spec.get("uv") or [0, 0, 16, 16]
            rect = tuple(float(v) * uv_scale for v in uv)
            p = R._corners(f2, t2, face)
            uvc = R._uv_corners(rect, spec.get("rotation", 0))
            sh = R.SHADE[face]
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [p[a], p[b], p[c]], "uv": [uvc[a], uvc[b], uvc[c]],
                             "shade": sh, "tex": key})
    return tris, texs


# ══════════════════════════════════════════════════════════════════════════
# 四、渲染
# ══════════════════════════════════════════════════════════════════════════
def _quad(tris, tid, x, y, z, face, uv_rect=(0.0, 0.0, 16.0, 16.0)):
    frm = (x * 16.0, y * 16.0, z * 16.0)
    to = ((x + 1) * 16.0, (y + 1) * 16.0, (z + 1) * 16.0)
    p = R._corners(frm, to, face)
    uv = R._uv_corners(uv_rect, 0)
    sh = R.SHADE[face]
    k = tid()
    for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
        tris.append({"p": [p[a], p[b], p[c]], "uv": [uv[a], uv[b], uv[c]], "shade": sh, "tex": k})


def v4_face_tex(cells, x, y, z, c, face, mode):
    """v4 格某一面用哪张贴图：连纹开（conn）按同 block id 6 邻取 mask；关（iso）用基础贴图。"""
    bid, pid = c["bid"], c["pid"]
    if mode == "conn" and (pid, face) in V5.CONN_FACES:
        mask = 0
        for bit, (dx, dy, dz) in zip((1, 2, 4, 8), M.FACE_DIRS[face]):
            nb = cells.get((x + dx, y + dy, z + dz))
            if nb is not None and nb["kind"] == "v4" and nb["bid"] == bid:
                mask |= bit
        return "v4c_%s_%s_m%02d" % (bid[3:], face, mask)
    return "%s_%s" % (bid, face)


def build_tris_v4(cells, mode):
    texs, index = [], {}

    def tid(name):
        if name not in index:
            index[name] = len(texs)
            texs.append(load_named_tex(name))
        return index[name]

    tris = []
    for (x, y, z), c in sorted(cells.items()):
        if c["kind"] == "air":
            continue
        if c["kind"] == "v4":
            for face in FACES:
                nx, ny, nz = FACE_N[face]
                nb = cells.get((x + nx, y + ny, z + nz))
                if nb is not None and nb["kind"] != "air":
                    continue
                name = v4_face_tex(cells, x, y, z, c, face, mode)
                _quad(tris, lambda n=name: tid(n), x, y, z, face)
        else:
            t, tx = src_model_tris(c["model"], x, y, z, c.get("facing", 0), 1.0)
            off = len(texs)
            texs.extend(tx)
            for tri in t:
                tri["tex"] += off
            tris.extend(t)
    return texs, tris


def build_tris_old(mode=None):
    texs, index = [], {}

    def tid(name):
        if name not in index:
            index[name] = len(texs)
            texs.append(load_raw_tex(name))
        return index[name]

    tris = []
    for y in range(SKY_H):
        for z in range(SKZ):
            for x in range(SKY):
                bid = OLD_ID[y][z][x]
                if bid == "air":
                    continue
                facing = old_authored_facing(x, y, z)
                t, tx = src_model_tris(bid, x, y, z, facing if facing is not None else 0, 4.0)
                off = len(texs)
                texs.extend(tx)
                for tri in t:
                    tri["tex"] += off
                tris.extend(t)
    return texs, tris


def render_all_view(texs, tris, sx, sy, sz, az, el, W=640, margin=0.90):
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=BG,
                    center=center, fit=fit, margin=margin)


_ICON_CACHE = {}


def block_icon(kind, key, model=None, facing=0, W=96):
    """单块 3D 图标（v4 格用基础贴图立方体；端口/中控台用 src 模型）。"""
    ck = (kind, key, model, facing, W)
    if ck in _ICON_CACHE:
        return _ICON_CACHE[ck]
    texs, index = [], {}

    def tid(name):
        if name not in index:
            index[name] = len(texs)
            texs.append(load_named_tex(name))
        return index[name]

    tris = []
    if kind == "v4":
        for face in FACES:
            _quad(tris, lambda n="%s_%s" % (key, face): tid(n), 0, 0, 0, face)
    else:
        t, tx = src_model_tris(model, 0, 0, 0, facing, 1.0)
        texs.extend(tx)
        tris.extend(t)
    im = R.render(texs, tris, W=W, ss=2, az=315.0, el=30.0, bg=BG,
                  center=(8.0, 8.0, 8.0), fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0), margin=0.88)
    _ICON_CACHE[ck] = im
    return im


def cell_icon(c, W=96):
    if c["kind"] == "v4":
        return block_icon("v4", c["bid"], W=W)
    if c["kind"] == "console":
        return block_icon("model", c["model"], model=c["model"], facing=0, W=W)
    if c["kind"] == "port":
        return block_icon("model", c["model"], model=c["model"], facing=0, W=W)
    raise AssertionError(c)


# ══════════════════════════════════════════════════════════════════════════
# 五、层图（PIL 拼图：每格 = 方块 3D 小图标 + token + 中文名）
# ══════════════════════════════════════════════════════════════════════════
def _font(size, bold=False):
    path = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


LAYER_TITLES = {
    0: "基座 + 晶圆台（正面中央 = 晶圆装卸口，保持空气）",
    1: "投影物镜层 + 中控台（光轴 (2,1) = 镜头件；两侧为透气通道）",
    2: "掩模台层 + 标准端口（背面 (1,2,2) = FE 口；两侧通风栅板）",
    3: "汞灯室层 + 顶部观察窗（龙门横梁与立柱收顶）",
}
Z_LABELS = {0: "z=0\n正面（-Z）", 1: "z=1\n光轴行", 2: "z=2\n背面（+Z）"}


def draw_layer(y, cells, zh, name_of):
    CW, CH = 136, 160
    X0, Y0 = 104, 58
    W = X0 + SKY * CW + 14
    H = Y0 + SKZ * CH + 16
    im = Image.new("RGB", (W, H), (20, 22, 27))
    d = ImageDraw.Draw(im)
    f_title = _font(17, bold=True)
    f_small = _font(11)
    f_tok = _font(14, bold=True)
    f_name = _font(12)
    d.text((14, 12), "y=%d · %s" % (y, LAYER_TITLES[y]), font=f_title, fill=(232, 235, 239))
    for x in range(SKY):
        d.text((X0 + x * CW + CW // 2, Y0 - 16), "x=%d" % x, font=f_small,
               fill=(150, 160, 174), anchor="mm")
    for z in range(SKZ):
        lines = Z_LABELS[z].split("\n")
        for i, ln in enumerate(lines):
            d.text((10, Y0 + z * CH + CH // 2 - 12 + i * 18), ln, font=f_small,
                   fill=(150, 160, 174))
    for z in range(SKZ):
        for x in range(SKY):
            c = cells[(x, y, z)]
            cx0, cy0 = X0 + x * CW, Y0 + z * CH
            if c["kind"] == "air":
                d.rounded_rectangle([cx0 + 5, cy0 + 5, cx0 + CW - 5, cy0 + CH - 5], radius=9,
                                    fill=(15, 17, 21), outline=(74, 82, 96), width=2)
                # 虚线内框
                for t in range(12):
                    xx = cx0 + 16 + t * 8
                    if xx + 4 < cx0 + CW - 14:
                        d.line([xx, cy0 + 14, xx + 4, cy0 + 14], fill=(60, 66, 78), width=1)
                        d.line([xx, cy0 + CH - 14, xx + 4, cy0 + CH - 14], fill=(60, 66, 78), width=1)
                d.text((cx0 + CW // 2, cy0 + CH // 2 - 12), "空气", font=_font(16, bold=True),
                       fill=(130, 140, 155), anchor="mm")
                d.text((cx0 + CW // 2, cy0 + CH // 2 + 12), "必须为空气（.).", font=f_small,
                       fill=(110, 120, 134), anchor="mm")
                d.text((cx0 + CW // 2, cy0 + CH - 32), "(%d,%d,%d)" % (x, y, z), font=f_small,
                       fill=(96, 106, 120), anchor="mm")
                continue
            d.rounded_rectangle([cx0 + 5, cy0 + 5, cx0 + CW - 5, cy0 + CH - 5], radius=9,
                                fill=(24, 27, 34), outline=(48, 54, 66), width=1)
            ic = cell_icon(c, W=92)
            im.paste(ic, (cx0 + (CW - 92) // 2, cy0 + 8))
            d.text((cx0 + CW // 2, cy0 + 112), c["tok"], font=f_tok, fill=(227, 197, 142), anchor="mm")
            d.text((cx0 + CW // 2, cy0 + 131), name_of(c), font=f_name, fill=(222, 227, 234), anchor="mm")
            if c["kind"] == "console":
                d.text((cx0 + CW // 2, cy0 + 147), "↑ 朝北 · 屏幕朝外（正面）", font=f_small,
                       fill=(196, 96, 42), anchor="mm")
            elif c["kind"] == "port":
                d.text((cx0 + CW // 2, cy0 + 147), "↓ 朝南 · 背面朝外（FE）", font=f_small,
                       fill=(95, 179, 184), anchor="mm")
            elif c["pid"] == "win_blue":
                d.text((cx0 + CW // 2, cy0 + 147), "观察窗", font=f_small,
                       fill=(110, 120, 134), anchor="mm")
    return im


# ══════════════════════════════════════════════════════════════════════════
# 六、自检
# ══════════════════════════════════════════════════════════════════════════
def audit(cells, ids39):
    checks = []

    def ok(name, cond, detail=""):
        if not cond:
            raise AssertionError("自检失败: %s %s" % (name, detail))
        checks.append((name, detail))

    java_old = parse_java_old_table(LITHO_JAVA)
    ok("旧布局与 LithographyLayout.java 的 ID 表逐格一致", java_old == OLD_ID,
       "解析 12 行 × 5 列 = 60 格")
    ok("ModV4Blocks.IDS 解析到 39 个已注册方块", len(ids39) == 39, "%d 个" % len(ids39))
    ok("尺寸 = 5(X) × 3(Z) × 4(Y) = 60 格", len(cells) == SKY * SKZ * SKY_H,
       "%d 格" % len(cells))

    old_air = {(x, y, z) for y in range(SKY_H) for z in range(SKZ) for x in range(SKY)
               if OLD_ID[y][z][x] == "air"}
    new_air = {k for k, c in cells.items() if c["kind"] == "air"}
    old_solid = {(x, y, z) for y in range(SKY_H) for z in range(SKZ) for x in range(SKY)
                 if OLD_ID[y][z][x] != "air"}
    new_solid = {k for k, c in cells.items() if c["kind"] != "air"}
    ok("空气格 7 格，坐标与旧布局完全一致（正面晶圆装卸口 + 6 格透气通道）", new_air == old_air,
       "、".join("(%d,%d,%d)" % p for p in sorted(new_air)))
    ok("固体格 53 格，占位与旧布局完全一致（无新增/无缺格）", new_solid == old_solid,
       "53 格")
    ok("7 空气格：1 个正面晶圆装卸口 + 中列两侧 3 层 × 2 竖向透气通道",
       new_air == {(2, 0, 0)} | {(x, y, 1) for x in (1, 3) for y in (1, 2, 3)})

    ctrls = [(p, c) for p, c in cells.items() if c["kind"] == "console"]
    ok("控制器（K）唯一", len(ctrls) == 1, "1 格")
    cp, cc = ctrls[0]
    old_ctrl = [(x, y, z) for y in range(SKY_H) for z in range(SKZ) for x in range(SKY)
                if OLD_ID[y][z][x] == "control_panel"][0]
    ok("K 原位 = 旧 control_panel (2,1,0)", cp == old_ctrl == (2, 1, 0), "%r" % (cp,))
    ok("K 朝向 = 旧 control_panel authored 朝向 NORTH(0)", cc["facing"] == old_authored_facing(*cp) == NORTH)
    ok("K 在表面（正面 z=0，屏幕朝外 -Z）", cp[2] == 0 and cc["facing"] == NORTH)

    ports = [(p, c) for p, c in cells.items() if c["kind"] == "port"]
    ok("标准 FE 端口（A）唯一", len(ports) == 1, "1 格")
    pp, pc = ports[0]
    old_fe = [(x, y, z) for y in range(SKY_H) for z in range(SKZ) for x in range(SKY)
              if OLD_ID[y][z][x] == "fe_port"][0]
    ok("A 原位 = 旧 fe_port (1,2,2)（背面偏一格，按美术）", pp == old_fe == (1, 2, 2), "%r" % (pp,))
    ok("A 朝向 = 旧 fe_port authored 朝向 SOUTH(2)（背面朝外 +Z）",
       pc["facing"] == old_authored_facing(*pp) == SOUTH)
    ok("A 在表面（背面 z=2，FACING 指向朝外 +Z）", pp[2] == SKZ - 1 and pc["facing"] == SOUTH)
    ok("控制器 / 端口都是全格方块且位于包围盒表面（非内部）",
       cp[2] == 0 and pp[2] == SKZ - 1)

    bad = [(p, c) for p, c in cells.items() if c["kind"] == "v4" and c["bid"] not in ids39]
    ok("所有 v4 token 都映射到 ModV4Blocks.IDS 的 39 个已注册 id 之一", not bad, "%d 格" % len(new_solid))
    old_short_set = {c for c in OLD_PARTS}
    ok("旧 12 件的短 id 不出现在新布局的 v4 方块里",
       all(c["bid"] not in old_short_set for c in cells.values()))
    ok("K/A 用既有/待注册方块 id（非 v4 件）",
       cc["bid"] == CONSOLE_ID and pc["bid"] == PORT_ID)
    ok("端口/中控台模型文件存在（machine_fe_port / machine_console_clean）",
       all(os.path.isfile(os.path.join(MODELDIR, m + ".json"))
           for m in (PORT_ID, CONSOLE_MODEL)))
    # 所有用到的 v4 方块 6 面基础贴图存在
    used_v4 = sorted({c["bid"] for c in cells.values() if c["kind"] == "v4"})
    missing = []
    for bid in used_v4:
        for f in FACES:
            if not os.path.isfile(os.path.join(TEXDIR, "%s_%s.png" % (bid, f))):
                missing.append("%s_%s" % (bid, f))
    ok("用到的每个 v4 方块 6 面贴图都在 src（共 %d 种）" % len(used_v4), not missing)
    # 连纹贴图存在性
    conn_missing = []
    for (x, y, z), c in cells.items():
        if c["kind"] != "v4":
            continue
        for f in FACES:
            if (c["pid"], f) in V5.CONN_FACES:
                for m in range(16):
                    nm = "v4c_%s_%s_m%02d" % (c["bid"][3:], f, m)
                    if not os.path.isfile(os.path.join(TEXDIR, nm + ".png")):
                        conn_missing.append(nm)
    ok("用到的连纹面 16 mask 贴图都在 src", not conn_missing)

    # 6 邻连通性（全部固体连到 y=0）
    seen, stack = set(), [(x, 0, z) for z in range(SKZ) for x in range(SKY)
                          if cells[(x, 0, z)]["kind"] != "air"]
    seen.update(stack)
    while stack:
        x, y, z = stack.pop()
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            nx, ny, nz = x + dx, y + dy, z + dz
            if (0 <= nx < SKY and 0 <= ny < SKY_H and 0 <= nz < SKZ
                    and (nx, ny, nz) not in seen and cells[(nx, ny, nz)]["kind"] != "air"):
                seen.add((nx, ny, nz))
                stack.append((nx, ny, nz))
    ok("53 格固体 6 邻连通且全部连到地面（y=0，无悬空格）", len(seen) == len(new_solid),
       "%d / %d" % (len(seen), len(new_solid)))
    ok("旧 12 件 53 格全部被覆盖：每个旧固体格在新布局里都有非空气 token",
       all(cells[p]["kind"] != "air" for p in old_solid))
    return checks


# ══════════════════════════════════════════════════════════════════════════
# 七、主流程
# ══════════════════════════════════════════════════════════════════════════
def b64_png(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def b64_jpeg(im, q=88):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


REASONS = {
    "plinth": ("pl:cream", "v4_plinth", "旧基座 = 奶油搪瓷底板 + 四角暖钢地脚；v4_plinth 基色就是 cream（奶油拉丝 + 底部压边黄铜线）。13 格连成一大片，连纹后黄铜线与踢脚跨块贯通，底面自动暗钢。"),
    "casing": ("cb", "v4_cabinet", "旧机身壁板 = 奶油搪瓷柜体；v4_cabinet 是奶油拉丝柜体（6 面可连纹）。Y1 背面 3 格一排连成整面；不选 sh/olive 以保持洁净室的奶油搪瓷主色。"),
    "frame_post": ("ps", "v4_post", "旧框架立柱 = 十字镂空立柱；v4_post 是竖向拉丝立柱（六面可连纹）——四角各 3 格竖连成一根整柱，对应旧的 4 根角柱。"),
    "frame_beam": ("bm", "v4_beam", "旧框架梁 = Y3 顶层横梁；v4_beam 是「龙门横梁」（奶油侧面 + 钢顶面，上/下/南/北可连纹），原位 4 格。"),
    "wafer_stage": ("st", "v4_stage", "旧晶圆台 = 三层递减圆台（光轴 Y0 位）；v4_stage「电动载台」顶面带十字导向槽，是 22 台里所有载台的统一落点。"),
    "lens_barrel": ("so", "v4_head_scope", "【暂用】旧投影物镜筒（光轴 (2,1,1)）；8 功能头里 so 显微头 = 发黑钢筒 + 钢环带 + 底部陶瓷镜头圈 + 顶面蓝玻璃，最接近镜头筒。备选 eb 电子束柱（钢柱 + 两道铜线圈）。👉 缺「镜头筒」专用件，见待拍板 #1。"),
    "control_panel": ("K", CONSOLE_ID, "旧主机柜（控制器）→ 第四代统一中控台（新方块 machine_console_lithography，外观 = v4_console_front/back/side/top/bottom，北面 = CRT 屏）。原位 (2,1,0)、authored 朝向 NORTH(0)（屏幕朝正面外）。旧 BE 的曝光状态机（三槽 / 进度 / FE 蓄电罐 / 护目镜 / 面板）沿用。"),
    "reticle_stage": ("st", "v4_stage", "旧掩模台 = 平台 + 四向夹爪（光轴 (2,2,1)）；用同一款「电动载台」（十字导向槽），与晶圆台上下呼应。备选 pt 转盘（旋转台面，语义上更像匀胶/抛光，不如 st 贴切）。"),
    "source_chamber": ("hp", "v4_hotplate", "【暂用】旧汞灯室 = 开敞笼架 + 中央紫外发光核（光轴 (2,3,1)）；v4_hotplate「热台」顶面是同心橙色发热环，从顶部 / 侧缝读作发光热源。备选 el 石墨电极（汞弧灯电极语义）/ cr 坩埚（侧面热橙带）。见待拍板 #5。"),
    "viewport": ("wb", "v4_win_blue", "旧观察窗 = 钢框 + 玻璃薄片；v4_win_blue「蓝玻璃观察窗」= 蓝色多层 45° 对角光泽玻璃（四侧可连纹；顶/底 = 2px 钢窗框），是第四代腔体 / 光学工位（掩模写入机、蚀刻、溅射、塑封）的统一窗件。正面 (2,2,0) 与顶前 (2,3,0) 上下相邻 → 连成一竖条蓝窗；背面 (2,2,2) 独立一扇。备选：改 wq 石英炉窗（浅色石英玻璃，更偏炉系）。"),
    "vent_panel": ("vt", "v4_vent", "旧通风栅板 = 整格百叶；v4_vent「排气罩」= 橄榄色粗百叶（四侧可连纹，顶面带有序排气口）。两侧 Y2/Y3 各上下相邻 2 格连成一段竖百叶。"),
    "fe_port": ("A", PORT_ID, "旧电气接口块 → 标准端口 machine_fe_port「机器电力口」（既有方块，不改）。原位 (1,2,2)（背面偏一格，按美术）、authored 朝向 SOUTH(2) 朝背面外；纯汇蓄电罐仍挂在控制器 BE，经标准端口角色 FE 暴露。"),
}

TOKEN_CLASS = {
    "pl": "通用件·基座", "cb": "通用件·柜体", "sh": "通用件·重型壳", "rf": "通用件·屋面",
    "ps": "通用件·立柱", "bm": "通用件·横梁", "wb": "通用件·窗", "wa": "通用件·窗",
    "wq": "通用件·窗", "vt": "通用件·通风", "gr": "通用件·通风", "st": "功能件",
    "pt": "功能件", "hp": "功能件", "cv": "功能件", "tk": "功能件", "el": "功能件",
    "cr": "功能件", "ph": "功能件", "sc": "功能件", "bb": "功能件",
    "bl": "功能头", "bo": "功能头", "ca": "功能头", "so": "功能头", "eb": "功能头",
    "pb": "功能头", "sn": "功能头", "tg": "功能头",
}

TOKEN_ZH = {
    "pl": "基座", "cb": "柜体", "sh": "重型壳", "rf": "屋面盖", "ps": "立柱", "bm": "横梁",
    "wb": "蓝玻璃观察窗", "wa": "琥珀窗", "wq": "石英炉窗", "vt": "排气罩", "gr": "通风栅",
    "st": "电动载台", "pt": "转盘 / 抛光盘", "hp": "热台", "cv": "传送带", "tk": "反应槽",
    "el": "石墨电极", "cr": "坩埚", "ph": "压机头", "sc": "控制屏", "bb": "母排",
    "bl": "刀头", "bo": "键合·贴片头", "ca": "承载头", "so": "显微头", "eb": "电子束柱",
    "pb": "探针卡", "sn": "扫描头", "tg": "靶盘",
}

# 每格的说明（只给空格的特别格 / 光轴 / 端口 / 窗）
def build_cell_notes():
    notes = {}
    for y in range(SKY_H):
        for z in range(SKZ):
            for x in range(SKY):
                if (x, y, z) == (2, 0, 0):
                    notes[(2, 0, 0)] = "晶圆装卸口（正面，保持空气）"
                elif (x, y, z) in ((1, 1, 1), (3, 1, 1), (1, 2, 1), (3, 2, 1), (1, 3, 1), (3, 3, 1)):
                    notes[(x, y, z)] = "透气通道（光轴两侧，保持空气）"
                elif (x, y, z) == (2, 1, 1):
                    notes[(2, 1, 1)] = "光轴 · 投影物镜（暂用显微头，待拍板 #1）"
                elif (x, y, z) == (2, 0, 1):
                    notes[(2, 0, 1)] = "光轴 · 晶圆台"
                elif (x, y, z) == (2, 2, 1):
                    notes[(2, 2, 1)] = "光轴 · 掩模台"
                elif (x, y, z) == (2, 3, 1):
                    notes[(2, 3, 1)] = "光轴 · 汞灯室（暂用热台，待拍板 #5）"
                elif (x, y, z) == (2, 1, 0):
                    notes[(2, 1, 0)] = "控制器（统一中控台，原位；朝北 · 屏幕朝正面外）"
                elif (x, y, z) == (1, 2, 2):
                    notes[(1, 2, 2)] = "FE 端口（原位，背面偏一格；朝南 · 朝外）"
                elif (x, y, z) == (2, 2, 0):
                    notes[(2, 2, 0)] = "正面观察窗（旧掩模插入口）"
                elif (x, y, z) == (2, 3, 0):
                    notes[(2, 3, 0)] = "顶部观察窗（与正面窗上下连纹）"
                elif (x, y, z) == (2, 2, 2):
                    notes[(2, 2, 2)] = "背面观察窗"
                elif (x, y, z) in ((0, 2, 1), (4, 2, 1), (0, 3, 1), (4, 3, 1)):
                    notes[(x, y, z)] = "侧面通风栅板（上下连纹）"
    return notes


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(VIEWDIR, exist_ok=True)
    zh = json.load(open(LANG, encoding="utf-8"))
    ids39 = parse_modv4_ids(MODV4_JAVA)
    if len(ids39) != 39:
        raise AssertionError("ModV4Blocks.IDS 解析到 %d 个 != 39" % len(ids39))
    ids39_set = set(ids39)

    # ── 1) 解码 + 自检 ─────────────────────────────────────────────────────
    cells = decode_layout(V4_LAYOUT, ids39_set)
    checks = audit(cells, ids39_set)
    print("自检通过 %d 条:" % len(checks))
    for name, detail in checks:
        print("  [OK] %s%s" % (name, ("  · " + detail) if detail else ""))

    def zh_block(bid):
        return zh.get("block.unit_operations." + bid, bid)

    def name_of(c):
        if c["kind"] == "console":
            return "光刻机中控台（新）"
        return zh_block(c["bid"])

    # ── 2) 渲染：现状（旧模型 + 图集） ──────────────────────────────────────
    old_texs, old_tris = build_tris_old()
    old_iso = render_all_view(old_texs, old_tris, SKY, SKY_H, SKZ, 315.0, 28.0, W=640)
    old_front = render_all_view(old_texs, old_tris, SKY, SKY_H, SKZ, 270.0, 14.0, W=560)
    old_iso.save(os.path.join(VIEWDIR, "old_iso.png"))
    old_front.save(os.path.join(VIEWDIR, "old_front.png"))
    old_back = render_all_view(old_texs, old_tris, SKY, SKY_H, SKZ, 45.0, 24.0, W=560)
    old_back.save(os.path.join(VIEWDIR, "old_back.png"))

    # ── 3) 渲染：第四代方案（v5 贴图；连纹开 / 关） ─────────────────────────
    conn_texs, conn_tris = build_tris_v4(cells, "conn")
    v4_iso_conn = render_all_view(conn_texs, conn_tris, SKY, SKY_H, SKZ, 315.0, 28.0, W=640)
    v4_front_conn = render_all_view(conn_texs, conn_tris, SKY, SKY_H, SKZ, 270.0, 14.0, W=560)
    v4_iso_conn.save(os.path.join(VIEWDIR, "v4_iso_conn.png"))
    v4_front_conn.save(os.path.join(VIEWDIR, "v4_front_conn.png"))
    v4_back_conn = render_all_view(conn_texs, conn_tris, SKY, SKY_H, SKZ, 45.0, 24.0, W=560)
    v4_back_conn.save(os.path.join(VIEWDIR, "v4_back_conn.png"))

    # 光轴四层剖视（只取 x=2, z=1 竖列：st / so / st / hp）
    axis_cells = {(2, y, 1): cells[(2, y, 1)] for y in range(SKY_H)}
    axis_texs, axis_tris = build_tris_v4(axis_cells, "conn")
    axis_im = R.render(axis_texs, axis_tris, W=340, ss=2, az=315.0, el=22.0, bg=BG,
                       center=(2.5 * 16.0, 2.0 * 16.0, 1.5 * 16.0),
                       fit=(2.0 * 16.0, 0.0, 1.0 * 16.0, 3.0 * 16.0, 4.0 * 16.0, 2.0 * 16.0),
                       margin=0.90)
    axis_im.save(os.path.join(VIEWDIR, "axis_column.png"))

    iso_texs, iso_tris = build_tris_v4(cells, "iso")
    v4_iso_iso = render_all_view(iso_texs, iso_tris, SKY, SKY_H, SKZ, 315.0, 28.0, W=640)
    v4_iso_iso.save(os.path.join(VIEWDIR, "v4_iso_iso.png"))
    # 连纹开/关必须像素级有差异
    if np.array_equal(np.asarray(v4_iso_conn.convert("RGB")), np.asarray(v4_iso_iso.convert("RGB"))):
        raise AssertionError("连纹开 / 关渲染逐像素相同")

    # 另一侧视角（从西-北看：看西侧通风与背面端口所在背面不可见，改看背面? 不必要）
    # ── 4) 层图 ────────────────────────────────────────────────────────────
    layer_imgs = []
    for y in range(SKY_H):
        im = draw_layer(y, cells, zh, name_of)
        p = os.path.join(VIEWDIR, "layer_y%d.png" % y)
        im.save(p)
        layer_imgs.append(im)

    # ── 5) 统计 ────────────────────────────────────────────────────────────
    notes = build_cell_notes()
    stats = {}
    for (x, y, z), c in cells.items():
        key = c["bid"] if c["kind"] != "air" else "air"
        st = stats.setdefault(key, {"bid": key, "tok": c["tok"], "kind": c["kind"],
                                    "n": 0, "zh": ("空气" if c["kind"] == "air" else name_of(c))})
        st["n"] += 1

    # 旧件 → v4 计数
    old_to_v4 = {}
    for y in range(SKY_H):
        for z in range(SKZ):
            for x in range(SKY):
                ob = OLD_ID[y][z][x]
                if ob == "air":
                    continue
                c = cells[(x, y, z)]
                d = old_to_v4.setdefault(ob, {})
                d[c["tok"]] = d.get(c["tok"], 0) + 1
    # 断言旧 12 件每一件在新布局中出现的映射与 REASONS 一致（计数之和 = 旧件格数）
    for ob in OLD_PARTS:
        old_n = sum(1 for y in range(SKY_H) for z in range(SKZ) for x in range(SKY)
                    if OLD_ID[y][z][x] == ob)
        got = sum(old_to_v4.get(ob, {}).values())
        if old_n != got:
            raise AssertionError("旧件 %s 格数 %d != 映射覆盖 %d" % (ob, old_n, got))
        tok_expect = REASONS[ob][0]
        if set(old_to_v4.get(ob, {})) != {tok_expect}:
            raise AssertionError("旧件 %s 的 v4 token 集合 %r != 映射表 %r"
                                 % (ob, sorted(old_to_v4.get(ob, {})), tok_expect))
    print("旧 12 件映射覆盖检查 OK（每件格数 100% 对上）")

    # 统计输出
    print("v4 方块统计（53 固体 + 7 空气 = 60）:")
    for k, v in sorted(stats.items(), key=lambda kv: (-kv[1]["n"], kv[0])):
        print("  %-32s %-12s %2d  %s" % (k, v["tok"], v["n"], v["zh"]))

    # ── 6) CSS / HTML ──────────────────────────────────────────────────────
    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--ok:#7fbf6e;--cy:#5fb3b8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:32px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:14px 0 8px;font-size:15px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:14px 0;overflow:hidden}
.card .hd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line);font-size:14px;display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc)}
.card .bd{padding:10px 14px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.pair img{width:100%;display:block;border-radius:8px;background:#16181d}
.lab{font-size:12px;color:var(--dim);margin-bottom:4px}
.layimg{width:100%;display:block;border-radius:8px;background:#14161b}
.legend{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:6px;margin:8px 0}
.lg{display:flex;gap:10px;align-items:center;background:#14171c;border:1px solid var(--line);border-radius:8px;padding:6px 10px}
.lg img{width:34px;height:34px;border-radius:5px;background:#16181d}
.lg .t{font-family:Consolas,monospace;color:#e3c58e;font-size:13px;min-width:78px}
.lg .n{font-size:13px}
.lg .i{font-family:Consolas,monospace;color:var(--dim);font-size:11px}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
th{background:var(--panel2);color:var(--dim);font-weight:600;position:sticky;top:0}
td code{font-size:11px}
.tr-scroll{max-height:560px;overflow:auto;border:1px solid var(--line);border-radius:8px}
tr.air td{color:#8a93a1;background:#121419}
tr.k td{background:#1d1a17}
tr.a td{background:#141c1f}
.ic{width:26px;height:26px;border-radius:4px;vertical-align:middle;background:#16181d}
.num{text-align:right;font-variant-numeric:tabular-nums}
.ok{color:var(--ok)}
.cy{color:var(--cy)}
.acc{color:var(--acc)}
ul.tight{margin:6px 0;padding-left:20px}
ul.tight li{margin:4px 0}
.q{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:8px 0}
.q b.n{color:var(--acc);margin-right:6px}
.cand{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}
.cand .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:6px 8px;text-align:center;font-size:12px}
.cand .c img{width:64px;height:64px;display:block;margin:0 auto 4px;border-radius:6px;background:#16181d}
.cand .c .on{color:var(--acc);font-weight:600}
.muted{color:var(--dim);font-size:12px}
@media(max-width:820px){.pair{grid-template-columns:1fr}}
"""
    out = []
    A = out.append
    A("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
      "<meta name='viewport' content='width=device-width,initial-scale=1'>"
      "<title>工法 · 第四代 · 光刻机（方案 B）预览</title><style>%s</style></head><body>" % css)
    A("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 光刻机（第 24 台 · 方案 B 预览）</h1>"
      "<div class='sub'>2026-12-26 · 方案 B：光刻机从旧 12 件 / 旧结构检测迁到第四代统一多方块"
      "（无核心 · v4 通用件 24 件 + 8 功能头 + 统一中控台 + 标准端口）· 尺寸 5×3×4 = 60 格（53 固体 + 7 空气）不变"
      " · 只读预览（未改 src / 未构建 / 未部署 / 未 commit）· 由 <code>工具/gen_v4_litho_preview.py</code> 生成</div></div></header>")
    A("<div class='wrap'>")

    # ── 一、方案 B 说明 ────────────────────────────────────────────────────
    A("<h2>一、方案 B 说明：从旧 12 件 / 旧结构检测 → 第四代统一多方块</h2>")
    A("<div class='principles'>"
      "<div class='pr'><b>尺寸与格数不变</b>：5(X)×3(Z)×4(Y)=60 格；53 固体 + 7 空气。"
      "7 个空气格坐标与旧 <code>LithographyLayout</code> 逐格一致：正面晶圆装卸口 (2,0,0) + 中列两侧 3 层×2 的竖向透气通道 (1/3,1..3,1)。</div>"
      "<div class='pr'><b>无核心、无旧专用件</b>：旧 12 件（casing / plinth / frame_post / frame_beam / wafer_stage / lens_barrel / "
      "control_panel / reticle_stage / source_chamber / viewport / vent_panel / fe_port）不再出现在新布局里；"
      "改用第四代 39 个已注册 v4 方块里的 9 种（6 种通用件/窗/通风 + 2 种功能件 + 1 种功能头）。</div>"
      "<div class='pr'><b>光轴四层（x=2, z=1）</b>：Y0 晶圆台 <code>st</code> → Y1 投影物镜 <code>so</code>（暂用，待拍板）→ "
      "Y2 掩模台 <code>st</code> → Y3 汞灯室 <code>hp</code>（暂用，待拍板）。功能位全由 v4 功能件 / 功能头承担。</div>"
      "<div class='pr'><b>统一中控台</b>：<code>K</code> = 新方块 <code>machine_console_lithography</code>（外观 = 既有统一中控台模型 "
      "<code>v4_console_front/back/side/top/bottom</code>，北面 = CRT 屏）。原位 (2,1,0)、authored 朝向 NORTH(0)（屏幕朝正面外），与旧主机柜逐格同位同向。</div>"
      "<div class='pr'><b>标准端口</b>：<code>A</code> = 既有标准端口 <code>machine_fe_port</code>（机器电力口），原位 (1,2,2)（背面偏一格，按美术）、"
      "authored 朝向 SOUTH(2) 朝背面外。纯汇蓄电罐仍在控制器 BE，经标准端口角色 <code>FE</code> 暴露。本预览<strong>不新增物品口</strong>（理由见第六节 / 待拍板 #2）。</div>"
      "<div class='pr'><b>v5 贴图 + 连纹</b>：直接用 src 里已实装的 v5 贴图真值（<code>v4_*</code> 234 张 + <code>v4c_*</code> 2208 张）；"
      "本机用到 6 种连纹件（pl / cb / ps / bm / wb / vt，按 6 邻同 block id 取 16 mask），"
      "3 种非连纹件（st / so / hp）——无需新贴图、无需改贴图生成器。</div>"
      "</div>")

    # ── 二、现状 vs 第四代 ────────────────────────────────────────────────
    A("<h2>二、现状（旧 12 件）→ 第四代方案（同一相机对比）</h2>")
    A("<div class='card'><div class='hd'><b>等轴斜视（az=315° / el=28°：正面 -Z + 东侧 +X + 顶面）</b>"
      "<span class='id'>5×3×4 · 60 格 · 53 固体 + 7 空气</span></div><div class='bd'><div class='pair'>"
      "<div><div class='lab'>现状 · 旧 12 件（来源：src 旧 12 件模型 models/block/&lt;part&gt;.json + 64×64 图集 "
      "<code>lithography_parts.png</code>，按 <code>LithographyLayout</code> 的 60 格 / 朝向由本脚本以同一相机重渲染；"
      "与旧预览 <code>预览/光刻机结构件/整台_assembled.png</code> 同源）</div>"
      "<img src='data:image/jpeg;base64,%s'></div>" % b64_jpeg(old_iso))
    A("<div><div class='lab'>第四代方案 · v5 贴图 + 连纹开（K = 统一中控台新方块、A = 标准 FE 端口、"
      "光轴 = st / so / st / hp）</div><img src='data:image/jpeg;base64,%s'></div>" % b64_jpeg(v4_iso_conn))
    A("</div><div class='muted' style='margin-top:8px'>相机、中心点、取景框（整台 80×64×48 px 包围盒）完全相同，可直接左右对照。</div></div></div>")

    A("<div class='card'><div class='hd'><b>第四代方案 · 连纹开 vs 关（同机位 az=315° / el=28°）</b></div><div class='bd'><div class='pair'>"
      "<div><div class='lab'>关连纹（孤立基础贴图：每格四周各自收边 / 内框）</div><img src='data:image/jpeg;base64,%s'></div>"
      "<div><div class='lab'>开连纹（同 block id 6 邻取 mask：基座/柜体/立柱/横梁/蓝玻璃窗/排气罩跨块拼成整片）</div>"
      "<img src='data:image/jpeg;base64,%s'></div></div></div></div>"
      % (b64_jpeg(v4_iso_iso), b64_jpeg(v4_iso_conn)))

    A("<div class='card'><div class='hd'><b>正面视（az=270° / el=14°：看正面中心 —— 晶圆装卸口 + 中控台 + 两扇窗）</b></div><div class='bd'><div class='pair'>"
      "<div><div class='lab'>现状 · 旧 12 件（正面：基座缺口 = 晶圆装卸口；Y1 主机柜；Y2 掩模窗；Y3 顶窗）</div>"
      "<img src='data:image/jpeg;base64,%s'></div>"
      "<div><div class='lab'>第四代方案（正面：pl:cream 缺口 = 晶圆装卸口；K 中控台屏幕朝前；wb 蓝玻璃窗竖条连纹；ps 立柱 / bm 横梁收顶）</div>"
      "<img src='data:image/jpeg;base64,%s'></div></div></div></div>"
      % (b64_jpeg(old_front), b64_jpeg(v4_front_conn)))

    A("<div class='card'><div class='hd'><b>背面视（az=45° / el=24°：看 FE 端口原位 (1,2,2) 与背面观察窗 (2,2,2)）</b></div><div class='bd'><div class='pair'>"
      "<div><div class='lab'>现状 · 旧 fe_port（(1,2,2) 背面偏西一格，朝南 = 背面朝外）</div>"
      "<img src='data:image/jpeg;base64,%s'></div>"
      "<div><div class='lab'>第四代方案 · A = machine_fe_port（同一格、同一朝向 SOUTH(2)；Y2 背面 = ps / A / wb / cb / ps；Y3 背面 = ps / bm / cb / bm / ps）</div>"
      "<img src='data:image/jpeg;base64,%s'></div></div></div></div>"
      % (b64_jpeg(old_back), b64_jpeg(v4_back_conn)))

    A("<div class='card'><div class='hd'><b>光轴四层剖视（只取 x=2, z=1 竖列：y0 晶圆台 st → y1 投影物镜 so → y2 掩模台 st → y3 汞灯室 hp）</b>"
      "<span class='id'>由下往上</span></div><div class='bd' style='display:flex;gap:18px;flex-wrap:wrap;align-items:center'>"
      "<img src='data:image/png;base64,%s' style='width:300px;border-radius:8px;background:#16181d'>"
      "<div><ul class='tight'>"
      "<li><b>y=0</b> <code>st</code> 电动载台 —— 晶圆台（顶面十字导向槽）</li>"
      "<li><b>y=1</b> <code>so</code> 显微头 —— 投影物镜筒（暂用；待拍板 #1）</li>"
      "<li><b>y=2</b> <code>st</code> 电动载台 —— 掩模台（与晶圆台同款；待拍板 #4）</li>"
      "<li><b>y=3</b> <code>hp</code> 热台 —— 汞灯室（顶面橙色同心发热环；暂用；待拍板 #5）</li>"
      "</ul><div class='muted'>这 4 格在整机里被前 / 后 / 两侧包住，正常视角看不到（旧机也一样）；此处单独抽出来看。</div></div>"
      "</div></div>" % b64_png(axis_im))

    # ── 三、逐层图 ────────────────────────────────────────────────────────
    A("<h2>三、逐层图 y=0..3（每层 5×3；图上 = z=0 正面 -Z，图下 = z=2 背面 +Z；x 从左到右 0..4）</h2>")
    A("<div class='muted'>每格 = 该方块的单块 3D 小图标（v5 基础贴图；端口 / 中控台用 src 模型）+ token + 中文名；"
      "空气格画虚线框；K / A 标注朝向。完整逐格清单见第四节。</div>")
    for y in range(SKY_H):
        A("<div class='card'><div class='hd'><b>y=%d · %s</b><span class='tag'>%s</span></div><div class='bd'>"
          "<img class='layimg' src='data:image/png;base64,%s'></div></div>"
          % (y, LAYER_TITLES[y], "4 层中的第 %d 层（从下往上）" % (y + 1), b64_png(layer_imgs[y])))

    # 图例
    A("<h3>图例（本机用到的 token → v4 方块 id → 中文名 / 格数）</h3><div class='legend'>")
    leg_order = ["pl:cream", "cb", "ps", "bm", "st", "so", "hp", "wb", "vt", "K", "A"]
    for tok in leg_order:
        ent = [v for v in stats.values() if v["tok"] == tok]
        if not ent:
            continue
        v = ent[0]
        c = next(c for c in cells.values() if c["tok"] == tok)
        ic = b64_png(cell_icon(c, W=64))
        if tok == "K":
            cls = "中控台（新方块，待注册）"
            bid = CONSOLE_ID
        elif tok == "A":
            cls = "标准端口（既有）"
            bid = PORT_ID
        else:
            base = tok.partition(":")[0]
            cls = TOKEN_CLASS[base]
            bid = v["bid"]
        A("<div class='lg'><img src='data:image/png;base64,%s'><div><div><span class='t'>%s</span> "
          "<span class='n'>%s</span> <span class='i'>×%d</span></div>"
          "<div class='i'>unit_operations:%s · %s</div></div></div>"
          % (ic, esc(tok), esc(name_of(c)), v["n"], esc(bid), esc(cls)))
    A("<div class='lg'><div style='width:34px;height:34px;border-radius:5px;border:2px dashed #4a5260;background:#0f1115'></div>"
      "<div><div><span class='t'>.</span> <span class='n'>空气</span> <span class='i'>×%d</span></div>"
      "<div class='i'>minecraft:air · 必须为空气（填了不成型）</div></div></div>" % stats["air"]["n"])
    A("</div>")

    # ── 四、逐格清单与统计 ────────────────────────────────────────────────
    A("<h2>四、逐格清单与方块数量统计</h2>")
    A("<h3>4.1 方块数量统计（60 格 = 53 固体 + 7 空气）</h3>")
    A("<table><tr><th>#</th><th>图标</th><th>v4 方块 id（完整）</th><th>token</th><th>中文名</th><th>类别</th><th class='num'>格数</th><th class='num'>占比</th></tr>")
    order_stats = sorted([v for k, v in stats.items() if k != "air"], key=lambda v: (-v["n"], v["bid"]))
    tot_solid = sum(v["n"] for v in order_stats)
    for i, v in enumerate(order_stats, 1):
        c = next(c for c in cells.values() if c["tok"] == v["tok"])
        ic = b64_png(cell_icon(c, W=64))
        if v["tok"] == "K":
            cls = "统一中控台（新方块，待注册）"
            bid = CONSOLE_ID
        elif v["tok"] == "A":
            cls = "标准端口（既有）"
            bid = PORT_ID
        else:
            base = v["tok"].partition(":")[0]
            cls = TOKEN_CLASS[base]
            bid = v["bid"]
        A("<tr><td class='num'>%d</td><td><img class='ic' src='data:image/png;base64,%s'></td>"
          "<td><code>unit_operations:%s</code></td><td><code>%s</code></td><td>%s</td><td>%s</td>"
          "<td class='num'>%d</td><td class='num'>%.1f%%</td></tr>"
          % (i, ic, esc(bid), esc(v["tok"]), esc(v["zh"]), esc(cls), v["n"], 100.0 * v["n"] / tot_solid))
    A("<tr class='air'><td class='num'>—</td><td></td><td><code>minecraft:air</code></td><td><code>.</code></td>"
      "<td>空气</td><td>必须为空气</td><td class='num'>%d</td><td class='num'>%.1f%%（占 60 格）</td></tr>"
      % (stats["air"]["n"], 100.0 * stats["air"]["n"] / 60))
    A("<tr><th colspan='6'>合计（固体）</th><th class='num'>%d</th><th class='num'>+ 空气 %d = 60 格</th></tr></table>"
      % (tot_solid, stats["air"]["n"]))

    A("<h3>4.2 逐格清单（60 格，按 y → z → x；格号 = (y*3+z)*5+x，与旧 LithographyLayout.cellIndex 同序）</h3>")
    A("<div class='tr-scroll'><table><tr><th>格号</th><th>(x,y,z)</th><th>旧件（旧 id）</th><th>v4 token</th>"
      "<th>v4 方块 id</th><th>角色 / 朝向</th><th>说明</th></tr>")
    for y in range(SKY_H):
        for z in range(SKZ):
            for x in range(SKY):
                c = cells[(x, y, z)]
                ob = OLD_ID[y][z][x]
                cell_i = (y * SKZ + z) * SKY + x
                old_txt = ("空气" if ob == "air" else "%s <code>%s</code>" % (esc(zh_block(ob)), esc(ob)))
                if c["kind"] == "air":
                    A("<tr class='air'><td class='num'>%d</td><td>(%d,%d,%d)</td><td>%s</td><td><code>.</code></td>"
                      "<td><code>minecraft:air</code></td><td>AIR</td><td>%s</td></tr>"
                      % (cell_i, x, y, z, old_txt, esc(notes.get((x, y, z), "必须为空气"))))
                    continue
                if c["kind"] == "console":
                    bid = CONSOLE_ID
                    role = "CONTROLLER · 朝北 NORTH(0)"
                    trc = "k"
                elif c["kind"] == "port":
                    bid = PORT_ID
                    role = "FE · 朝南 SOUTH(2)"
                    trc = "a"
                else:
                    bid = c["bid"]
                    role = "GLASS · 无朝向" if c["pid"] in ("win_blue", "win_amber", "win_quartz") else "SHELL · 无朝向"
                    trc = ""
                A("<tr%s><td class='num'>%d</td><td>(%d,%d,%d)</td><td>%s</td><td><code>%s</code></td>"
                  "<td><code>unit_operations:%s</code></td><td>%s</td><td>%s</td></tr>"
                  % ((" class='%s'" % trc) if trc else "", cell_i, x, y, z, old_txt, esc(c["tok"]),
                     esc(bid), esc(role), esc(notes.get((x, y, z), ""))))
    A("</table></div>")

    # ── 五、旧 12 件 → v4 件 映射表 ───────────────────────────────────────
    A("<h2>五、旧 12 件 → 第四代 v4 件 映射表与理由</h2>")
    A("<table><tr><th>旧件（短 id）</th><th>旧中文名</th><th class='num'>旧格数</th><th>v4 token</th>"
      "<th>v4 方块 id</th><th class='num'>新格数</th><th>理由</th></tr>")
    for ob in OLD_PARTS:
        old_n = sum(1 for y in range(SKY_H) for z in range(SKZ) for x in range(SKY) if OLD_ID[y][z][x] == ob)
        tok, bid, why = REASONS[ob]
        A("<tr><td><code>%s</code></td><td>%s</td><td class='num'>%d</td><td><code>%s</code></td>"
          "<td><code>%s</code></td><td class='num'>%d</td><td>%s</td></tr>"
          % (esc(ob), esc(zh_block(ob)), old_n, esc(tok), esc(bid if not bid.startswith("v4_") else "unit_operations:" + bid),
             old_n, esc(why)))
    A("<tr><th colspan='2'>合计</th><th class='num'>53</th><th colspan='2'>11 种 v4 方块（9 种已注册 v4 件 + 1 新中控台 + 1 既有端口）</th>"
      "<th class='num'>53</th><th>旧 12 件 53 格 100% 覆盖（脚本逐格计数断言）；旧件一件不留。</th></tr></table>")
    A("<div class='muted'>注：<code>lens_barrel → so</code> 与 <code>source_chamber → hp</code> 是「现有件里最接近」的暂用方案，"
      "两者都列在待拍板（#1 镜头筒件 / #5 汞灯室件）；如拍板换件，只需改 <code>V4_LAYOUT</code> 对应一格的 token 并重跑本脚本。</div>")

    # ── 六、端口 / 控制器位置 ─────────────────────────────────────────────
    A("<h2>六、端口 / 控制器位置（原位原朝向）</h2>")
    A("<table><tr><th>角色</th><th>authored 坐标</th><th>authored 朝向</th><th>相对控制器偏移 (dx,dy,dz)</th>"
      "<th>旧件（旧位）</th><th>v4 方块</th><th>说明</th></tr>"
      "<tr class='k'><td>CONTROLLER（K）</td><td>(2,1,0)</td><td>NORTH(0) · 屏幕朝 -Z（正面外）</td><td>(0,0,0)</td>"
      "<td>control_panel @ (2,1,0) 朝北</td><td><code>unit_operations:machine_console_lithography</code>（新方块，待注册）</td>"
      "<td>正面中央、从下往上第 2 层 —— 旧主机柜原位。整台 <code>authoredMachineFacing = NORTH(0)</code>（旧口径：正面 = -Z）；"
      "注意 22 台 v4 机是 <code>SOUTH(2)</code>（正面 = +Z），这是光刻机与它们唯一的朝向口径差异，MachineSpec 已由 "
      "<code>authoredMachineFacing</code> 显式表达，不冲突。</td></tr>"
      "<tr class='a'><td>FE（A）</td><td>(1,2,2)</td><td>SOUTH(2) · 朝 +Z（背面外）</td><td>(-1,+1,+2)</td>"
      "<td>fe_port @ (1,2,2) 朝南</td><td><code>unit_operations:machine_fe_port</code>（既有标准端口）</td>"
      "<td>背面、从下往上第 3 层、偏西一格（按美术，正中央是背面观察窗）。只在朝外那一面（+Z）暴露控制器蓄电罐（纯汇）。"
      "旧 <code>energyOfFePort</code> 的「按旧 fe_port 朝向反推控制器」由标准端口角色反查（MachinePortPlacement）取代。</td></tr>"
      "<tr><td>ITEM_IN / ITEM_OUT</td><td>—（不设）</td><td>—</td><td>—</td><td>无（旧布局没有物品口）</td>"
      "<td>—</td><td><b>保留原样，不新增</b>：旧布局语义 = 右键中控台开曝光面板（掩模版 / 涂胶晶圆 / 产物三槽）人工放料；"
      "空气格 (2,0,0) 是晶圆装卸口（通道而非方块）。如要自动化（漏斗 / 物流），见待拍板 #2（推荐 K 两侧 (1,1,0)/(3,1,0) 的 cb 换 item_input_port / item_output_port）。</td></tr>"
      "</table>")

    # ── 七、迁移影响 ──────────────────────────────────────────────────────
    A("<h2>七、迁移影响（下轮实装范围 —— 本轮只出预览，一行 src 未动）</h2>")
    A("<div class='card'><div class='bd'><ul class='tight'>"
      "<li><b>旧 12 件退役</b>：<code>casing / plinth / frame_post / frame_beam / wafer_stage / lens_barrel / control_panel / "
      "reticle_stage / source_chamber / viewport / vent_panel / fe_port</code> 不再出现在成型表与创造栏（"
      "沿用旧核心 / 旧炉结构件的做法：Java 注册 / 物品 / 旧存档兼容保留，留待清理轮）。"
      "<code>ModCreativeTabs.LITHOGRAPHY_PARTS</code> 的 12 件从「工法：机器构造」页移除；"
      "<code>StructureShapes</code> 前 13 件、<code>StructurePartBlock</code> / <code>DirectionalStructurePartBlock</code> / "
      "<code>FePortBlock</code> / <code>FePortBlockEntity</code> / <code>LithographyControllerBlock</code> 转为旧体系遗留。</li>"
      "<li><b><code>LithographyLayout</code> → <code>MachineSpec</code></b>："
      "① 布局数据搬进 <code>MachineSpecsLibrary</code>（<code>build_lithography()</code>，5×4×3，controller (2,1,0)，"
      "<code>authoredMachineFacing = NORTH(0)</code>，53 格 + 7 AIR）；"
      "② <code>gen_v4_machines_preview.LAYOUTS</code> 增加 <code>lithography</code> 层图（本预览的 <code>V4_LAYOUT</code> 原样），"
      "<code>gen_v4_machine_specs.py</code> 的「22 台 / 顺序 / 白名单」自检改成 23 台，<code>expected_controller_id('lithography')</code> "
      "→ <code>machine_console_lithography</code>；<code>MachineSpecsLibrary.ALL</code> 22 → 23 台、<code>MachineSpecs.ALL</code> 23 → 24 台；"
      "③ 控制器方块换成新方块 <code>machine_console_lithography</code>（统一中控台模型 <code>v4_console_*</code>，5 朝向 blockstate + 方块物品 + lang + loot + pickaxe tag）；"
      "④ <b>BE 保留</b>：<code>LithographyControllerBlockEntity</code> 的曝光状态机（三槽 / 配方 / 进度 / 400k FE 纯汇 / 护目镜 / ContainerData）迁到新方块，"
      "改为 <code>implements MultiblockController</code>、通过 <code>MachineSpecs.byId(\"lithography\")</code> 做结构核验（<code>runValidation</code> 里逐格比 <code>MachineSpec</code> 的 cells，"
      "含 AIR 与 2 个带朝向格：K 朝北、A 朝南）；<code>Formed</code> 属性 ↔ <code>isStructureFormed()</code>；"
      "⑤ <code>ModBlockCapabilities</code>：删旧 <code>energyOfFePort</code> 专用分支，FE 走标准 <code>machine_fe_port</code> provider（角色 <code>FE</code> 反查控制器）；"
      "⑥ <code>ModStructureBlocks</code>：<code>fe_port</code> / 旧 12 件不再登记为新 spec 的 USE 路径（<code>LithographyControllerBlock</code> 退役）；"
      "⑦ 自测：第 24 / 27 组对 <code>LithographyLayout.ID</code> 的逐格钉死、<code>StructureShapes</code> 形状断言、"
      "第 45 / 46 组（制程 id 表）等按旧布局写的断言需要改写；新增「lithography spec 与层图一致」「K/A 坐标朝向」断言。</li>"
      "<li><b>蓝图「光刻机蓝图.nbt」重生成</b>：光刻机成为 MachineSpec 后，<code>gen_blueprint_machines.py</code> 不再把 lithography 放 "
      "<code>LEGACY</code> 里复制旧 NBT，而是直接从 <code>MachineSpecsLibrary.build_lithography()</code> 生成 "
      "<code>assets/unit_operations/schematics/光刻机蓝图.nbt</code>（生成数 20 → 21 台；53 格换成 v4 id + 2 个带朝向格 K 朝北 / A 朝南，7 空气不动）；"
      "旧 ASCII <code>lithography_5x3x4.nbt</code>（由 <code>gen_blueprint_lithography.py</code> 生成）停更 / 退役，"
      "<code>BlueprintInstaller.LEGACY</code> 的旧 md5 记录保留不动（只用于识别玩家盘里的旧文件，不删）；"
      "<code>BlueprintInstaller.BLUEPRINTS</code> 清单仍 24 张不变；<code>gen_blueprint_preview.py</code> 的 SKIP / LEGACY 名单同步；"
      "开发用 <code>versions/机械动力：工法/schematics/光刻机蓝图.nbt</code> 副本随构建/部署同步。</li>"
      "<li><b>不变的部分</b>：4 档曝光配方 <code>lithography_exposure_10um / 6um / 3um / 1um</code>（物品 id <code>reticle_*</code> / "
      "<code>coated_wafer</code> / <code>exposed_wafer_*</code> 不变）、JEI 类别与 <code>LithographyExposureRecipe</code>、"
      "<code>LithographyProcess</code> / <code>LithographyBalance</code>、曝光面板 <code>LithographyScreen</code> / <code>LithographyMenu</code>、"
      "护目镜读数、Ponder 文本 / 工法手册入口 —— 只换「结构件与成型表」，功能链路不动。"
      "手册配图（<code>manual_litho_*.png</code>，源 <code>预览/光刻机结构件/</code>）与 Ponder 示意结构需另轮按新外观重画（待拍板 #10）。</li>"
      "<li><b>中控台配方待定</b>：<code>machine_console_lithography</code> 的合成配方（材料 / 是否沿用 19 工位中控台那套格式）未定，"
      "暂按「待拍板 #7」占位；在配方出之前可用既有中控台配方作参照。</li>"
      "<li><b>数据兼容</b>：旧存档里已搭好的旧 12 件光刻机在升级后不再成型（方块仍是旧 id，检测表已换）——"
      "要么「拆了按新蓝图重搭」，要么实装时保留一段旧表兼容（读旧 12 件 id 时仍认）——列待拍板 #8。</li>"
      "</ul></div></div>")

    # ── 八、待拍板 / 开放问题 ─────────────────────────────────────────────
    def cand_img(bid):
        return b64_png(block_icon("v4", bid, W=128))

    A("<h2>八、待拍板 / 开放问题清单</h2>")
    A("<div class='q'><b class='n'>1</b><b>投影物镜筒件（lens_barrel 的落点）</b> —— 8 个功能头里没有「镜头筒」专用件。"
      "本预览暂用 <code>so</code>（显微头）顶在光轴 (2,1,1)。请拍板：用现有头，还是新做第九个功能头（例：<code>v4_head_lens</code> "
      "「投影物镜筒」—— 暗钢筒 + 黄铜环 + 底部大镜片，1970s 投影光刻机镜筒）？"
      "<div class='cand'>"
      "<div class='c'><img src='data:image/png;base64,%s'><span class='on'>so 显微头（暂用）</span><br>暗钢筒+钢环+陶瓷镜头圈</div>"
      "<div class='c'><img src='data:image/png;base64,%s'>eb 电子束柱<br>钢柱+两道铜线圈</div>"
      "<div class='c'><img src='data:image/png;base64,%s'>tg 靶盘<br>铜靶盘+黄铜轴（最不像）</div>"
      "</div></div>" % (cand_img("v4_head_scope"), cand_img("v4_head_ebeam"), cand_img("v4_head_target")))

    A("<div class='q'><b class='n'>2</b><b>物品口是否新增</b> —— 本预览<strong>保持原样不设物品口</strong>（与旧布局语义一致：右键中控台开面板，人工放掩模版 / 涂胶晶圆）。"
      "若要接漏斗 / 物流自动化：推荐把中控台两侧的 <code>cb</code> —— (1,1,0) 与 (3,1,0)，正面朝北 —— 换成 "
      "<code>item_input_port</code> / <code>item_output_port</code>（角色 <code>ITEM_IN</code> / <code>ITEM_OUT</code> 分别暴露控制器输入 / 输出槽，"
      "取代部分 <code>cb</code> 格，不破坏 53 格总数与 7 空气格）；也可以放在背面 / 顶面。等拍板。</div>")

    A("<div class='q'><b class='n'>3</b><b>尺寸是否保持</b> —— 保持 5×3×4 = 60 格、53 固体 + 7 空气（推荐，本预览即按此）。"
      "理由：玩家已有「照着蓝图搭」的肌肉记忆、蓝图 5x3x4 名字、旧预览与手册都按这套坐标；7 个空气格是用户拍板的「晶圆装卸口 + 透气通道」语义。不建议改尺寸。</div>")

    A("<div class='q'><b class='n'>4</b><b>掩模台用哪件</b> —— 本预览用 <code>st</code>（电动载台，与晶圆台同款）。备选 <code>pt</code>（转盘 / 抛光盘）。"
      "掩模台是 XY 定位台，<code>st</code> 的十字导向槽更贴切；<code>pt</code> 更适合匀胶 / 抛光。默认 st。"
      "<div class='cand'><div class='c'><img src='data:image/png;base64,%s'><span class='on'>st 电动载台（暂用）</span></div>"
      "<div class='c'><img src='data:image/png;base64,%s'>pt 转盘</div></div></div>"
      % (cand_img("v4_stage"), cand_img("v4_platter")))

    A("<div class='q'><b class='n'>5</b><b>汞灯室用哪件</b> —— 本预览用 <code>hp</code>（热台：顶面同心橙色发热环，读作发光热源）。"
      "备选 <code>el</code>（石墨电极，汞弧灯的电极语义）、<code>cr</code>（坩埚，侧面热橙带）。请拍板（或新做「汞灯室」件）。"
      "<div class='cand'>"
      "<div class='c'><img src='data:image/png;base64,%s'><span class='on'>hp 热台（暂用）</span></div>"
      "<div class='c'><img src='data:image/png;base64,%s'>el 石墨电极</div>"
      "<div class='c'><img src='data:image/png;base64,%s'>cr 坩埚</div>"
      "</div></div>" % (cand_img("v4_hotplate"), cand_img("v4_electrode"), cand_img("v4_crucible")))

    A("<div class='q'><b class='n'>6</b><b>观察窗颜色</b> —— 本预览 3 扇全用 <code>wb</code>（蓝玻璃观察窗：蓝色多层 45° 对角光泽，与掩模写入机 / 蚀刻 / 溅射同一窗件；"
      "在奶油机身上形成蓝色视觉焦点）。可选：换 <code>wq</code>（石英炉窗：浅色石英玻璃，更偏炉系），或混用（正面两扇 wb + 背面 wq）。"
      "<div class='cand'><div class='c'><img src='data:image/png;base64,%s'><span class='on'>wb 蓝玻璃观察窗（暂用）</span></div>"
      "<div class='c'><img src='data:image/png;base64,%s'>wq 石英炉窗</div></div></div>"
      % (cand_img("v4_win_blue"), cand_img("v4_win_quartz")))

    A("<div class='q'><b class='n'>7</b><b>中控台方块 id 与配方</b> —— 建议新方块 id <code>machine_console_lithography</code>（光刻机中控台），"
      "外观沿用统一中控台（<code>v4_console_front / back / side / top / bottom</code>）；合成配方待定（材料 / 是否与 19 工位中控台同格式）。"
      "是否也登记进 <code>ModMachineConsoles</code>（与磁压机 / 两池旧中控台同列）待定。</div>")

    A("<div class='q'><b class='n'>8</b><b>旧 12 件处置与旧存档兼容</b> —— 建议沿用旧核心 / 旧炉结构件的做法："
      "移出创造栏「工法：机器构造」页、Java 注册与资源保留（旧自测 / 配方不断链），清理轮再删；"
      "旧存档中已搭好的旧光刻机升级后不再成型（拆了按新蓝图重搭）。是否要保留「旧 12 件 id 仍认」的过渡兼容，待拍板。</div>")

    A("<div class='q'><b class='n'>9</b><b>FE 端口方块</b> —— 本预览 A = 既有标准端口 <code>machine_fe_port</code>（新平面搪瓷贴图），原位 (1,2,2) 朝南。"
      "旧 <code>fe_port</code> 专用方块（存在性 BE）随旧体系退役。是否同意？（默认同意）</div>")

    A("<div class='q'><b class='n'>10</b><b>教程四路同步</b> —— 蓝图 NBT 重生成（必做）；"
      "工法手册配图（<code>manual_litho_*.png</code>）与 Ponder 示意结构是否同轮按新外观重画？建议同轮做（否则手册还是旧 12 件图，玩家照着搭不出来）。</div>")

    A("<div class='q'><b class='n'>11</b><b>「连纹」是否需要新贴图</b> —— 不需要：本机用到的 6 种连纹件的 v5 基础 + 16 mask 贴图都已实装（234 + 2208）；"
      "3 种非连纹件（st / so / hp）用基础贴图。若拍板 #1 / #5 换件或新做件，再按 v5 规则补画。</div>")

    # ── 九、自检 ──────────────────────────────────────────────────────────
    A("<h2>九、自检（本脚本断言，全部通过）</h2><div class='card'><div class='bd'><ul class='tight'>")
    for name, detail in checks:
        A("<li><span class='ok'>✔</span> %s%s</li>" % (esc(name), (" <span class='muted'>· " + esc(detail) + "</span>") if detail else ""))
    A("<li><span class='ok'>✔</span> 连纹开 / 关渲染逐像素有差异（连纹确实生效）</li>")
    A("<li><span class='ok'>✔</span> 旧 12 件每件格数 100% 被映射覆盖（逐格计数断言）</li>")
    A("</ul></div></div>")

    A("</div></body></html>")
    html = "\n".join(out)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)

    # ── 7) _plan.md ───────────────────────────────────────────────────────
    L = []
    L.append("# 第四代 · 光刻机（第 24 台 · 方案 B）预览 · 计划书\n")
    L.append("生成：2026-12-26；由 `工具/gen_v4_litho_preview.py` 生成；只写预览目录；未改 src / 未构建 / 未部署 / 未 commit。\n")
    L.append("## 一、口径\n")
    L.append("- **方案 B**：光刻机（旧 12 件 / 旧结构检测）改成第四代统一多方块：无核心、v4 通用件 + 8 功能头 + 统一中控台 + 标准端口。")
    L.append("- 尺寸 **5(X) × 3(Z) × 4(Y) = 60 格**；**53 固体 + 7 空气**；7 个空气格坐标与旧 `LithographyLayout` 逐格一致（正面晶圆装卸口 + 光轴两侧 3 层×2 透气通道）。")
    L.append("- 正面 = -Z（z=0）；光轴 = 中央竖列 (x=2, z=1)；`authoredMachineFacing = NORTH(0)`（旧口径；22 台 v4 机为 SOUTH(2)）。")
    L.append("- K = `machine_console_lithography`（新方块，待注册；原位 (2,1,0)、authored 朝向 NORTH(0)，屏幕朝正面外）。")
    L.append("- A = `machine_fe_port`（既有标准 FE 端口；原位 (1,2,2)、authored 朝向 SOUTH(2) 朝背面外）。")
    L.append("- 不新增物品口（保持原布局语义；见待拍板 #2）。\n")
    L.append("## 二、逐层图（token）\n")
    L.append("```")
    L.append(V4_LAYOUT.strip("\n"))
    L.append("```\n")
    L.append("每层 5×3；行 = z（上 = z=0 正面 -Z，下 = z=2 背面 +Z），列 = x 0..4。\n")
    L.append("## 三、逐层说明\n")
    for y in range(SKY_H):
        L.append("- **y=%d**：%s" % (y, LAYER_TITLES[y]))
    L.append("")
    L.append("## 四、方块数量统计（60 格 = 53 固体 + 7 空气）\n")
    L.append("| v4 方块 id | token | 中文名 | 类别 | 格数 |")
    L.append("|---|---|---|---|---:|")
    for v in order_stats:
        if v["tok"] == "K":
            cls, bid = "统一中控台（新方块，待注册）", CONSOLE_ID
        elif v["tok"] == "A":
            cls, bid = "标准端口（既有）", PORT_ID
        else:
            cls, bid = TOKEN_CLASS[v["tok"].partition(":")[0]], v["bid"]
        L.append("| `unit_operations:%s` | `%s` | %s | %s | %d |" % (bid, v["tok"], v["zh"], cls, v["n"]))
    L.append("| `minecraft:air` | `.` | 空气 | 必须为空气 | %d |" % stats["air"]["n"])
    L.append("| **合计** | | | | **%d + %d = 60** |\n" % (tot_solid, stats["air"]["n"]))
    L.append("## 五、旧 12 件 → v4 件 映射表\n")
    L.append("| 旧件 | 旧中文名 | 旧格数 | v4 token | v4 方块 id | 新格数 | 理由 |")
    L.append("|---|---|---:|---|---|---:|---|")
    for ob in OLD_PARTS:
        old_n = sum(1 for y in range(SKY_H) for z in range(SKZ) for x in range(SKY) if OLD_ID[y][z][x] == ob)
        tok, bid, why = REASONS[ob]
        full = bid if not bid.startswith("v4_") else "unit_operations:" + bid
        L.append("| `%s` | %s | %d | `%s` | `%s` | %d | %s |" % (ob, zh_block(ob), old_n, tok, full, old_n, why))
    L.append("")
    L.append("## 六、逐格清单（60 格；格号 = (y*3+z)*5+x）\n")
    L.append("| 格号 | (x,y,z) | 旧件 | v4 token | v4 方块 id | 角色 / 朝向 | 说明 |")
    L.append("|---:|---|---|---|---|---|---|")
    for y in range(SKY_H):
        for z in range(SKZ):
            for x in range(SKY):
                c = cells[(x, y, z)]
                ob = OLD_ID[y][z][x]
                ci = (y * SKZ + z) * SKY + x
                if c["kind"] == "air":
                    L.append("| %d | (%d,%d,%d) | 空气 | `.` | `minecraft:air` | AIR | %s |"
                             % (ci, x, y, z, notes.get((x, y, z), "必须为空气")))
                    continue
                if c["kind"] == "console":
                    bid, role = CONSOLE_ID, "CONTROLLER · 朝北 NORTH(0)"
                elif c["kind"] == "port":
                    bid, role = PORT_ID, "FE · 朝南 SOUTH(2)"
                else:
                    bid = c["bid"]
                    role = "GLASS · 无朝向" if c["pid"] in ("win_blue", "win_amber", "win_quartz") else "SHELL · 无朝向"
                L.append("| %d | (%d,%d,%d) | %s | `%s` | `unit_operations:%s` | %s | %s |"
                         % (ci, x, y, z, ("空气" if ob == "air" else "`%s`" % ob), c["tok"], bid, role,
                            notes.get((x, y, z), "")))
    L.append("")
    L.append("## 七、端口 / 控制器位置\n")
    L.append("- **K（CONTROLLER）**：authored (2,1,0)，相对控制器 (0,0,0)，朝向 NORTH(0)（屏幕朝 -Z 正面外）；旧 `control_panel` 原位原朝向。")
    L.append("- **A（FE）**：authored (1,2,2)，相对控制器 (-1,+1,+2)，朝向 SOUTH(2)（朝 +Z 背面外）；旧 `fe_port` 原位原朝向。只从朝外那一面暴露控制器 400k FE 蓄电罐（纯汇）。")
    L.append("- 物品口：不设（保持原样，右键中控台开面板）。\n")
    L.append("## 八、迁移影响\n")
    L.append("- 旧 12 件退役（移出创造栏；Java 注册保留，沿用旧核心做法）；旧 `LithographyControllerBlock` / `LithographyLayout` 体系退役。")
    L.append("- `LithographyLayout` → `MachineSpec`：`MachineSpecsLibrary.build_lithography()`（5×4×3，controller (2,1,0)，authoredMachineFacing NORTH(0)，53 格 + 7 AIR）；")
    L.append("  `gen_v4_machines_preview.LAYOUTS` 加 `lithography`；`gen_v4_machine_specs.py` 自检 22 → 23 台；`MachineSpecs.ALL` 23 → 24；")
    L.append("  `LithographyControllerBlockEntity` 改 `implements MultiblockController` 并吃 `MachineSpec`；`ModBlockCapabilities.energyOfFePort` 旧专用分支删除，FE 走标准 `machine_fe_port`；")
    L.append("  自测第 24 / 27 组等旧布局断言改写。")
    L.append("- 蓝图：`光刻机蓝图.nbt` 改由 `gen_blueprint_machines.py` 从新 spec 生成（生成数 20 → 21；旧 ASCII `lithography_5x3x4.nbt` 停更/退役，`BlueprintInstaller.LEGACY` 旧记录保留不动）；`BlueprintInstaller.BLUEPRINTS` 仍 24 张不变；`gen_blueprint_preview.py` 的 SKIP / LEGACY 同步。")
    L.append("- 不变：`lithography_exposure_*` 4 档配方、物品 id、JEI、`LithographyProcess` / `LithographyBalance`、面板 / 护目镜读数、Ponder 入口。")
    L.append("- 需另轮：工法手册配图 `manual_litho_*.png` 与 Ponder 结构按新外观重画。")
    L.append("- 中控台配方：`machine_console_lithography` 配方待定。\n")
    L.append("## 九、待拍板 / 开放问题\n")
    L.append("1. 镜头筒件：暂用 `so`（显微头）；备选 `eb`；或新做第九功能头 `v4_head_lens`（投影物镜筒）。")
    L.append("2. 物品口：保持不设（推荐/默认）；如要自动化，推荐 K 两侧 (1,1,0)/(3,1,0) 的 `cb` 换 `item_input_port` / `item_output_port`（朝北）。")
    L.append("3. 尺寸：保持 5×3×4 = 60 格（53 + 7 空气），不改。")
    L.append("4. 掩模台：`st` 电动载台（推荐）vs `pt` 转盘。")
    L.append("5. 汞灯室：`hp` 热台（暂用）vs `el` 石墨电极 vs `cr` 坩埚（或新做件）。")
    L.append("6. 观察窗：全 `wb` 蓝玻璃观察窗（暂用，与掩模写入机/蚀刻/溅射同窗件）vs `wq` 石英炉窗 vs 混用。")
    L.append("7. 中控台 id `machine_console_lithography` 与统一中控台外观；配方待定。")
    L.append("8. 旧 12 件处置：移出创造栏 + 注册保留（推荐）；旧存档兼容是否保留。")
    L.append("9. FE 端口：A = 既有 `machine_fe_port`；旧 `fe_port` 退役。")
    L.append("10. 教程四路同步：蓝图必做；手册配图 / Ponder 是否同轮重画。")
    L.append("11. 连纹无需新贴图（6 种连纹件已实装）。\n")
    L.append("## 十、自检（本脚本断言）\n")
    for name, detail in checks:
        L.append("- [x] %s%s" % (name, ("（%s）" % detail) if detail else ""))
    L.append("- [x] 连纹开 / 关渲染逐像素有差异")
    L.append("- [x] 旧 12 件每件格数 100% 被映射覆盖\n")
    with open(os.path.join(OUT, "_plan.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")

    h = hashlib.sha256(html.encode("utf-8")).hexdigest()
    print("wrote", os.path.join(OUT, "index.html"), len(html), "chars | imgs", html.count("data:image/"),
          "| sha256", h)
    print("wrote", os.path.join(OUT, "_plan.md"))
    print("wrote", VIEWDIR, "views:", sorted(os.listdir(VIEWDIR)))


if __name__ == "__main__":
    main()
