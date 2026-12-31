# -*- coding: utf-8 -*-
"""
工具/pool_lib.py —— 《机械动力：工法》化学反应池 / 电解池 的**真·池子几何**

本文件只做「数据」：几何 + 贴图图集 + .bbmodel / MC block.json 的写出。
不做渲染（渲染在 pool_render.py）、不碰 src/、不注册、不构建。

为什么重做
----------
上一轮只做了贴图，用六张平面图糊出立体感 —— 那是示意图不是模型。
本轮做真几何：四壁 + 池底 + 池口沿，从上方能看进内腔、看见池壁与池底。

几何参照（实测，不是照抄任务书）
--------------------------------
`unzip -p libs/create-1.21.1-6.0.10.jar assets/create/models/block/basin/basin_canal.bbmodel`
那份 **Blockbench 亲手存的工程文件**里，Create 工作盆的真几何是：
    Side1 [0,2,0]-[2,16,16]   Side3 [14,2,0]-[16,16,16]
    Side4 [2,2,0]-[14,16,2]   Side2 [2,2,14]-[14,16,16]
    BasinBottom [2,0,2]-[14,2,14]
即：四片 2 厚的池壁 + 一圈池底，**开口朝上**，内腔 [2,2,2]-[14,16,14]。
注意它**不是** block.json 里那个「实心方块 + 内胆」的写法 ——
本文件按 bbmodel 的这套真几何来建模。

bbmodel 的格式依据（同样是那份文件）
-----------------------------------
顶层: meta{format_version:"3.2", model_format:"java_block", box_uv:false},
      name / parent / ambientocclusion / front_gui_light /
      resolution{width,height} / elements / outliner / textures
element: name, from[], to[], autouv, color, locked, origin[], faces{}, uuid
face:    uv[4], texture(整数索引), rotation(可选, 0 省略)
texture: path/name/folder/namespace/id/particle/mode/saved/uuid/source(data:image/png;base64,..)
       —— **base64 内嵌**，我们照做（用户手上没有我们的 assets 树）
树:     outliner（**没有** groups 键）—— 嵌套 group 对象，children 里放 element 的 uuid
"""

import os
import sys
import json
import base64
import io
import uuid as _uuid

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_pools as GP  # 复用上一轮那套 1970s 色板（一个字没改）

# ------------------------------------------------------------------ 常量
ATLAS = 64          # 图集 64x64
TS = 16             # 单块 tile 16x16
LIFT = 0.02         # 贴合面防 z-fighting 的微抬升

# tile 在图集里的左上角
TILES = {
    "OUT":  (0, 0),    "IN":   (16, 0),  "RIM": (32, 0),  "FLR": (48, 0),
    "BAS":  (0, 16),   "MTL":  (16, 16), "FIT": (32, 16), "FIT2": (48, 16),
    "TRM":  (0, 32),   "RED":  (16, 32), "UND": (32, 32), "SPR": (48, 32),
}
CHEM_TILES = ["OUT", "IN", "RIM", "FLR", "BAS", "MTL", "FIT", "UND"]
ELEC_TILES = ["OUT", "IN", "RIM", "FLR", "BAS", "MTL", "FIT", "FIT2", "TRM", "RED", "UND"]

TILE_NAME = {
    "OUT":  "外壳侧面（四壁外皮，含转角）",
    "IN":   "内衬（池壁内侧，朝内腔）",
    "RIM":  "池口沿",
    "FLR":  "池底（内腔底面）",
    "BAS":  "基座",
    "MTL":  "通用金属（桥架 / 轴座 / 搅拌轴 / 桨叶）",
    "FIT":  "加料口料斗（化学池）/ 铜母排（电解池）",
    "FIT2": "备用（电解池=陶瓷绝缘子）",
    "TRM":  "接线端子",
    "RED":  "安全红指示灯（只 1px 红）",
    "UND":  "底面 / 背光面",
    "SPR":  "未使用",
}

# 电解池电气件的固定色（不属于 1970s 机身色板，是「材料本色」）
CU = dict(hi=(217, 139, 92), mid=(185, 106, 60), lo=(142, 74, 38), dk=(96, 48, 24))
CER = dict(hi=(243, 240, 232), mid=(219, 214, 200), lo=(182, 176, 159), dk=(140, 134, 118))
BRASS = dict(hi=(228, 199, 124), mid=(201, 162, 74), lo=(150, 116, 44), dk=(104, 78, 28))

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def colors(s):
    """把 gen_pools 的风格字典转成 RGB 表，并补上电气件本色。"""
    C = {k: GP.H(v) for k, v in s.items() if isinstance(v, str) and v.startswith("#")}
    for d in (CU, CER, BRASS):
        for k, v in d.items():
            C["cu_" + k if d is CU else ("cer_" + k if d is CER else "br_" + k)] = v + (255,)
    C["sc_hi"] = (150, 62, 46, 255)   # 烧橙亮档
    C["sc"] = GP.H("#C4602A")
    C["sc_lo"] = GP.H("#96481E")
    for k in list(C):
        if len(C[k]) == 3:
            C[k] = C[k] + (255,)
    return C


# --------------------------------------------------------------- 图集画笔
def _p(im, key):
    u0, v0 = TILES[key]
    return (lambda x, y, c: im.putpixel((u0 + int(x), v0 + int(y)), c)), u0, v0


def _fill(im, key, x, y, w, h, c):
    p, u0, v0 = _p(im, key)
    for yy in range(int(h)):
        for xx in range(int(w)):
            p(x + xx, y + yy, c)


def _rows(im, key, rows, pal):
    """rows 是字符串列表，pal 是 字符->颜色。row0 = tile 顶部。"""
    p, u0, v0 = _p(im, key)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            p(x, y, pal[ch])


def _dither(im, key, x, y, w, h, c1, c2, level):
    """有序抖动（Bayer4x4），非随机噪点。level 0..16 = c2 的占比。"""
    p, _, _ = _p(im, key)
    for yy in range(int(h)):
        for xx in range(int(w)):
            p(x + xx, y + yy, c2 if BAYER4[yy % 4][xx % 4] < level else c1)


def _seam(im, key, y, w, cdark, clight):
    """一条 1px 分缝：走同色系暗档，不走纯黑。"""
    p, _, _ = _p(im, key)
    for x in range(int(w)):
        p(x, y, cdark)
        if w > 4 and 0 < x < w - 1:
            p(x, y, cdark)


# ----------------------------------------------------------------- 各 tile
def paint_OUT(im, C):
    """外壳侧面 16x13（row0=y15 顶部）。左右各 2 列是转角，中间 12 列是正板面。
    N/S 壁外皮 = 整 16 列（含转角）；W/E 壁外皮 = 中间 12 列 —— 两者在角上无缝拼合。"""
    _fill(im, "OUT", 0, 0, 16, 16, C["body_deep"])
    _rows(im, "OUT", [
        "HHHHHHHHHHHHHHHH",   # 0 池口沿下受光
        "BBBBBBBBBBBBBBBB",
        "BmBBBBBBBBBBBBmB",   # 2 角螺栓
        "MMMMMMMMMMMMMMMM",   # 3 上分缝
        "BBBBBBBBBBBBBBBB",
        "BBBBBBBBBBBBBBBB",
        "BBBBBBaaaaBBBBBB",   # 6 小铭牌（点缀色，面积小）
        "BBBBBByyyyBBBBBB",
        "BBBBBBBBBBBBBBBB",
        "MMMMMMMMMMMMMMMM",   # 9 下分缝
        "LLLLLLLLLLLLLLLL",
        "DDDDDDDDDDDDDDDD",
        "DDDDDDDDDDDDDDDD",
    ], dict(H=C["body_hi"], B=C["body"], M=C["body_mid"], L=C["body_lo"],
            D=C["body_deep"], m=C["metal_hi"], a=C["accent"], y=C["accent2"]))
    # 转角两列压暗一档（读作转角立柱）
    p, _, _ = _p(im, "OUT")
    for y in range(1, 10):
        for x in (0, 1, 14, 15):
            p(x, y, C["body_mid"])
    for y in range(10, 13):
        for x in (0, 1, 14, 15):
            p(x, y, C["body_lo"])
    # 有序抖动：只在上/下两条带里，很轻；大块面保持平（靠色阶分面，不靠描边）
    _dither(im, "OUT", 2, 1, 12, 2, C["body"], C["body_hi"], 3)
    _dither(im, "OUT", 2, 10, 12, 3, C["body_lo"], C["body_deep"], 3)


def paint_IN(im, C):
    """内衬 16x13。中间 12 列是真内腔，左右各 2 列是被池壁挡住的暗边。"""
    _fill(im, "IN", 0, 0, 16, 16, C["panel_deep"])
    _rows(im, "IN", [
        "QQQQQQQQQQQQQQQQ",   # 0 池口内沿阴影
        "qqqqqqqqqqqqqqqq",
        "qqqqqqqqqqqqqqqq",
        "qqLqqqqqqqqqqLqq",   # 3 挂点
        "qqqqqqqqqqqqqqqq",
        "qqqqqqqqqqqqqqqq",
        "qqqqqqqqqqqqqqqq",
        "qLqqqqqqqqqqqqLq",   # 7 挂点
        "qqqqqqqqqqqqqqqq",
        "qqqqqqqqqqqqqqqq",
        "hhhhhhhhhhhhhhhh",   # 10 底部积垢 / 液痕带
        "QQQQQQQQQQQQQQQQ",   # 11 池底接缝
        "QQQQQQQQQQQQQQQQ",
    ], dict(q=C["panel"], Q=C["panel_deep"], L=C["metal_lo"], h=C["panel_deep"]))
    p, _, _ = _p(im, "IN")
    for y in range(0, 13):
        for x in (0, 1, 14, 15):
            p(x, y, C["panel_deep"])
    _dither(im, "IN", 2, 1, 12, 8, C["panel"], C["panel_hi"], 2)
    _dither(im, "IN", 2, 9, 12, 1, C["panel"], C["panel_deep"], 5)


def paint_RIM(im, C):
    """池口沿。v0..1 = 外皮 1px 环带（点缀色）；v2..4 = 顶面（金属）；v4..16 = 侧向顶面。"""
    _fill(im, "RIM", 0, 0, 16, 16, C["metal"])
    _rows(im, "RIM", [
        "aaaaaaaaaaaaaaaa",   # 0 外皮环带 = 点缀色
        "AAAAAAAAAAAAAAAA",   # 1 同色系暗档
        "nnnnnnnnnnnnnnnn",   # 2 顶面亮金属
        "mmmmmmmmmmmmmmmm",
    ], dict(a=C["accent"], A=C["accent_lo"], n=C["metal_hi"], m=C["metal"]))
    p, _, _ = _p(im, "RIM")
    for y in range(4, 16):
        for x in range(0, 16):
            p(x, y, C["metal_hi"] if x < 1 else (C["metal"] if x < 15 else C["metal_lo"]))
    _dither(im, "RIM", 0, 0, 16, 1, C["accent"], C["accent_lo"], 7)


def paint_FLR(im, C):
    """池底 12x12（v0..12）。中央泄流格栅 + 四角螺栓。"""
    _fill(im, "FLR", 0, 0, 16, 16, C["panel_deep"])
    _rows(im, "FLR", [
        "QQQQQQQQQQQQ",
        "QnnnnnnnnnnQ",
        "QnqqqqqqqqnQ",
        "QnqqqqqqqqnQ",
        "QnqqQQQQqqnQ",
        "QnqqQhhQqqnQ",
        "QnqqQhhQqqnQ",
        "QnqqQQQQqqnQ",
        "QnqqqqqqqqnQ",
        "QnqqqqqqqqnQ",
        "QnnnnnnnnnnQ",
        "QQQQQQQQQQQQ",
    ], dict(Q=C["panel_deep"], q=C["panel"], n=C["metal"], h=C["liq_lo"]))
    _dither(im, "FLR", 2, 2, 8, 8, C["panel"], C["panel_deep"], 4)


def paint_BAS(im, C):
    """基座。v0..2 = 外皮环带；v2..14 = 底面。"""
    _fill(im, "BAS", 0, 0, 16, 16, C["body_deep"])
    _rows(im, "BAS", [
        "nmmmmmmmmmmn",       # 0
        "DDDDDDDDDDDD",       # 1
        "QQQQQQQQQQQQ",       # 2 起：底面
        "QnnnnnnnnnnQ",
        "QnqqqqqqqqnQ",
        "QnqqqqqqqqnQ",
    ], dict(n=C["metal"], m=C["metal_hi"], D=C["body_deep"], Q=C["panel_deep"], q=C["panel"]))
    _dither(im, "BAS", 1, 0, 10, 1, C["metal_hi"], C["metal"], 6)


def paint_MTL(im, C):
    """通用金属板 16x16：桥架 / 轴座 / 轴 / 桨叶共用。"""
    _fill(im, "MTL", 0, 0, 16, 16, C["metal"])
    _dither(im, "MTL", 0, 0, 16, 16, C["metal"], C["metal_lo"], 3)
    p, _, _ = _p(im, "MTL")
    for x in range(16):
        p(x, 0, C["metal_hi"])
        p(x, 15, C["metal_lo"])
    for y in range(16):
        p(0, y, C["metal_hi"])
        p(15, y, C["metal_lo"])
    for y in (4, 11):
        for x in range(16):
            p(x, y, C["metal_lo"])


def _remap(im, key, y0, y1, mapping):
    """把 tile 内 y0..y1 行里等于 mapping 键的颜色换成对应值。"""
    p, u0, v0 = _p(im, key)
    for y in range(y0, y1):
        for x in range(TS):
            cur = im.getpixel((u0 + x, v0 + y))
            if cur in mapping:
                im.putpixel((u0 + x, v0 + y), mapping[cur])


def paint_UND(im, C):
    _fill(im, "UND", 0, 0, 16, 16, C["panel_deep"])
    _dither(im, "UND", 0, 0, 16, 16, C["panel_deep"], C["body_deep"], 5)


def paint_FEED(im, C):
    """加料口料斗：金属筒身 + 芥末黄工艺环（呼应 1970s）。"""
    _fill(im, "FIT", 0, 0, 16, 16, C["metal"])
    _rows(im, "FIT", [
        "yyyyyyyyyyyyyyyy",   # 0 顶圈
        "YYYYYYYYYYYYYYYY",
        "mmmmmmmmmmmmmmmm",
        "nnnnnnnnnnnnnnnn",
    ], dict(y=C["accent2"], Y=C["accent_lo"], m=C["metal"], n=C["metal_hi"]))
    _dither(im, "FIT", 0, 4, 16, 12, C["metal"], C["metal_lo"], 3)
    p, _, _ = _p(im, "FIT")
    for x in range(16):
        p(x, 4, C["metal_lo"])
        p(x, 12, C["metal_lo"])


def paint_CU(im, C):
    """铜母排。"""
    _fill(im, "FIT", 0, 0, 16, 16, C["cu_mid"])
    p, _, _ = _p(im, "FIT")
    for y in range(16):
        for x in range(16):
            c = C["cu_hi"] if y in (0, 1) else (C["cu_lo"] if y >= 6 else C["cu_mid"])
            p(x, y, c)
    _dither(im, "FIT", 0, 2, 16, 4, C["cu_mid"], C["cu_hi"], 5)
    _dither(im, "FIT", 0, 6, 16, 10, C["cu_lo"], C["cu_dk"], 4)


def paint_CER(im, C):
    """陶瓷绝缘子：白瓷 + 一圈圈棱。"""
    _fill(im, "FIT2", 0, 0, 16, 16, C["cer_mid"])
    p, _, _ = _p(im, "FIT2")
    for y in range(16):
        c = C["cer_hi"] if y in (0, 1, 2, 8, 9) else (C["cer_lo"] if y in (3, 10, 15) else C["cer_mid"])
        for x in range(16):
            p(x, y, c)
    _dither(im, "FIT2", 0, 4, 16, 4, C["cer_mid"], C["cer_lo"], 5)


def paint_TRM(im, C):
    """接线端子：暖炭块 + 黄铜螺钉。"""
    _fill(im, "TRM", 0, 0, 16, 16, C["panel"])
    _rows(im, "TRM", [
        "QQQQQQQQQQQQQQQQ",
        "QqqqqqqqqqqqqqqQ",
        "QqqqqqQQqqqqqqqQ",
        "QqqqqQyyQqqqqqqQ",
        "QqqqqQyyQqqqqqqQ",
        "QqqqqqQQqqqqqqqQ",
        "QqqqqqqqqqqqqqqQ",
        "QQQQQQQQQQQQQQQQ",
    ], dict(Q=C["panel_deep"], q=C["panel"], y=C["br_mid"]))
    _dither(im, "TRM", 1, 8, 14, 8, C["panel"], C["panel_deep"], 5)


def paint_RED(im, C):
    """安全红灯：(0,0) 那 1 个 texel 是红，其余是暗色灯座。"""
    _fill(im, "RED", 0, 0, 16, 16, C["panel_deep"])
    p, _, _ = _p(im, "RED")
    for y in range(4):
        for x in range(4):
            p(x, y, C["panel"])
    p(0, 0, C["red"])          # 就是这 1px
    p(1, 0, C["sc_hi"])
    p(0, 1, C["sc_hi"])


PAINTERS = dict(OUT=paint_OUT, IN=paint_IN, RIM=paint_RIM, FLR=paint_FLR,
                BAS=paint_BAS, MTL=paint_MTL, UND=paint_UND, FEED=paint_FEED,
                CU=paint_CU, CER=paint_CER, TRM=paint_TRM, RED=paint_RED)


def build_atlas(kind, style_key):
    """kind: 'chem'|'elec'。返回 (PIL 图集, 用到的 tile key 列表, 风格字典)。"""
    s, _ = GP.make_style(style_key, "react" if kind == "chem" else "electro")
    C = colors(s)
    im = Image.new("RGBA", (ATLAS, ATLAS), (26, 24, 22, 255))
    for k in ("OUT", "IN", "RIM", "FLR", "BAS", "MTL", "UND"):
        PAINTERS[k](im, C)
    if s.get("_split"):
        # S3「冷暖对分」：机身上半仍奶油，下半整块换成暖炭面板（靠色阶分面，加一条水平分界）
        mp = {C["body_hi"]: C["panel_hi"], C["body"]: C["panel"],
              C["body_mid"]: C["panel_hi"], C["body_lo"]: C["panel"],
              C["body_deep"]: C["panel_deep"]}
        _remap(im, "OUT", 5, 13, mp)
        _remap(im, "BAS", 0, 2, {C["body_deep"]: C["panel_deep"]})
    if kind == "chem":
        paint_FEED(im, C)
    else:
        PAINTERS["CU"](im, C)
        PAINTERS["CER"](im, C)
        PAINTERS["TRM"](im, C)
        PAINTERS["RED"](im, C)
    used = CHEM_TILES if kind == "chem" else ELEC_TILES
    return im, used, s


# ------------------------------------------------------------- 几何（元素）
def _f(tile, rect):
    """rect 是 tile **局部**坐标；这里立刻加上 tile 在图集里的偏移，
    之后全流程（bbmodel / MC json / 渲染）用的都是 64x64 图集的绝对 UV。"""
    u0, v0 = TILES[tile]
    return (tile, (u0 + rect[0], v0 + rect[1], u0 + rect[2], v0 + rect[3]), 0)


def build_elements(kind):
    """返回元素列表。faces 里每个键 -> (tile, (u1,v1,u2,v2), rotation)。"""
    E = []

    def add(name, group, frm, to, faces):
        E.append(dict(name=name, group=group, frm=tuple(frm), to=tuple(to), faces=faces))

    O = lambda r: _f("OUT", r)
    I = lambda r: _f("IN", r)
    R = lambda r: _f("RIM", r)
    U = lambda r: _f("UND", r)
    M = lambda r: _f("MTL", r)
    F = lambda r: _f("FIT", r)
    F2 = lambda r: _f("FIT2", r)
    T = lambda r: _f("TRM", r)
    RD = lambda r: _f("RED", r)

    BODY, RIM = "池体", "池口"

    # ---- 四壁（2 厚；N/S 壁通宽含转角，W/E 壁只占中间 12 —— 转角不重叠、无 z-fighting）
    add("池壁·北", BODY, (0, 2, 0), (16, 15, 2), {
        "north": O((0, 0, 16, 13)), "south": I((0, 0, 16, 13)),
        "west":  O((0, 0, 2, 13)),  "east":  O((0, 0, 2, 13)),
        "up":    O((0, 0, 16, 2)),  "down":  U((0, 0, 16, 2))})
    add("池壁·南", BODY, (0, 2, 14), (16, 15, 16), {
        "north": I((0, 0, 16, 13)), "south": O((0, 0, 16, 13)),
        "west":  O((0, 0, 2, 13)),  "east":  O((0, 0, 2, 13)),
        "up":    O((0, 0, 16, 2)),  "down":  U((0, 2, 16, 4))})
    add("池壁·西", BODY, (0, 2, 2), (2, 15, 14), {
        "north": O((2, 0, 4, 13)),  "south": O((2, 0, 4, 13)),
        "west":  O((2, 0, 14, 13)), "east":  I((2, 0, 14, 13)),
        "up":    O((0, 0, 2, 12)),  "down":  U((0, 4, 2, 16))})
    add("池壁·东", BODY, (14, 2, 2), (16, 15, 14), {
        "north": O((12, 0, 14, 13)), "south": O((12, 0, 14, 13)),
        "west":  I((2, 0, 14, 13)),  "east":  O((2, 0, 14, 13)),
        "up":    O((14, 0, 16, 12)), "down":  U((2, 4, 4, 16))})

    # ---- 池口沿（1px 环带，分件粒度 —— 单独一件才好上点缀色）
    add("池口沿·北", RIM, (0, 15, 0), (16, 16, 2), {
        "north": R((0, 0, 16, 1)), "south": R((0, 0, 16, 1)),
        "west":  R((0, 0, 2, 1)),  "east":  R((0, 0, 2, 1)),
        "up":    R((0, 2, 16, 4)), "down":  R((0, 5, 16, 6))})
    add("池口沿·南", RIM, (0, 15, 14), (16, 16, 16), {
        "north": R((0, 0, 16, 1)), "south": R((0, 0, 16, 1)),
        "west":  R((0, 0, 2, 1)),  "east":  R((0, 0, 2, 1)),
        "up":    R((0, 2, 16, 4)), "down":  R((0, 5, 16, 6))})
    add("池口沿·西", RIM, (0, 15, 2), (2, 16, 14), {
        "north": R((0, 0, 2, 1)), "south": R((0, 0, 2, 1)),
        "west":  R((0, 0, 12, 1)), "east": R((0, 0, 12, 1)),
        "up":    R((0, 4, 2, 16)), "down": R((0, 5, 2, 6))})
    add("池口沿·东", RIM, (14, 15, 2), (16, 16, 14), {
        "north": R((0, 0, 2, 1)), "south": R((0, 0, 2, 1)),
        "west":  R((0, 0, 12, 1)), "east": R((0, 0, 12, 1)),
        "up":    R((0, 4, 2, 16)), "down": R((0, 5, 2, 6))})

    # ---- 池底 + 基座（内腔底面 = 池底顶面，y=4）
    add("池底", BODY, (2, 2, 2), (14, 4, 14), {
        "north": I((0, 0, 12, 2)), "south": I((0, 2, 12, 4)),
        "west":  I((0, 4, 12, 6)), "east":  I((0, 6, 12, 8)),
        "up":    _f("FLR", (0, 0, 12, 12)), "down": _f("BAS", (0, 2, 12, 14))})
    add("基座", BODY, (2, 0, 2), (14, 2, 14), {
        "north": _f("BAS", (0, 0, 12, 2)), "south": _f("BAS", (0, 0, 12, 2)),
        "west":  _f("BAS", (0, 0, 12, 2)), "east":  _f("BAS", (0, 0, 12, 2)),
        "up":    _f("BAS", (0, 0, 12, 2)), "down": _f("BAS", (0, 2, 12, 14))})

    if kind == "chem":
        GRP_F, GRP_A = "加料口", "搅拌轴接口"
        y0 = 16 + LIFT
        # 加料口：真·方管（4 片围成，中间真空，从上往下能看进池子）
        add("加料口·西", GRP_F, (5, y0, 0), (6, 19, 3), {
            "north": F((0, 0, 1, 3)), "south": F((0, 0, 1, 3)),
            "west":  F((0, 4, 3, 7)), "east":  F((4, 4, 5, 7)),
            "up":    F((0, 0, 1, 3)), "down":  F((0, 4, 1, 6))})
        add("加料口·东", GRP_F, (10, y0, 0), (11, 19, 3), {
            "north": F((0, 0, 1, 3)), "south": F((0, 0, 1, 3)),
            "west":  F((4, 4, 5, 7)), "east":  F((0, 4, 3, 7)),
            "up":    F((0, 0, 1, 3)), "down":  F((0, 4, 1, 6))})
        add("加料口·北", GRP_F, (6, y0, 0), (10, 19, 0.7), {
            "north": F((0, 0, 4, 3)), "south": F((0, 4, 4, 7)),
            "west":  F((0, 0, 1, 3)), "east":  F((0, 0, 1, 3)),
            "up":    F((0, 0, 4, 1)), "down":  F((0, 4, 4, 5))})
        add("加料口·南", GRP_F, (6, y0, 2.3), (10, 19, 3), {
            "north": F((0, 4, 4, 7)), "south": F((0, 0, 4, 3)),
            "west":  F((0, 0, 1, 3)), "east":  F((0, 0, 1, 3)),
            "up":    F((0, 0, 4, 1)), "down":  F((0, 4, 4, 5))})
        # 搅拌轴接口：跨池桥架 + 轴座 + 搅拌轴 + 桨叶
        add("轴桥", GRP_A, (0, 16 + LIFT, 3), (16, 18 + LIFT, 6), {
            "north": M((0, 0, 16, 2)), "south": M((0, 2, 16, 4)),
            "west":  M((0, 4, 3, 6)),  "east":  M((0, 4, 3, 6)),
            "up":    M((0, 6, 16, 9)), "down":  M((0, 9, 16, 12))})
        add("轴座", GRP_A, (6.5, 18 + LIFT, 3.5), (9.5, 20, 5.5), {
            "north": M((0, 0, 3, 2)), "south": M((0, 2, 3, 4)),
            "west":  M((0, 4, 2, 6)), "east":  M((0, 4, 2, 6)),
            "up":    M((0, 6, 3, 9)), "down":  M((0, 9, 3, 12))})
        add("搅拌轴", GRP_A, (7.5, 11, 4.2), (8.5, 18 + 3 * LIFT, 5.2), {
            "north": M((0, 0, 1, 7)), "south": M((1, 0, 2, 7)),
            "west":  M((2, 0, 3, 7)), "east":  M((3, 0, 4, 7)),
            "up":    M((4, 0, 5, 1)), "down":  M((4, 1, 5, 2))})
        add("搅拌桨", GRP_A, (6, 10, 3.4), (10, 11, 5.6), {
            "north": M((0, 0, 4, 1)), "south": M((0, 1, 4, 2)),
            "west":  M((0, 2, 2, 3)), "east":  M((2, 2, 4, 3)),
            "up":    M((4, 2, 8, 4)), "down":  M((4, 4, 8, 6))})
    else:
        GRP_B, GRP_I, GRP_T, GRP_L = "母排", "绝缘子", "接线端子", "指示灯"
        # 绝缘子（陶瓷，先立起来）
        for tag, xa, xb in (("西", 0.55, 1.45), ("东", 14.55, 15.45)):
            for zi, z in (("甲", 3), ("乙", 9)):
                add("绝缘子·%s%s" % (tag, zi), GRP_I, (xa, 16, z), (xb, 17, z + 2), {
                    "north": F2((0, 0, 1, 1)), "south": F2((0, 1, 1, 2)),
                    "west":  F2((0, 2, 1, 3)), "east":  F2((1, 2, 2, 3)),
                    "up":    F2((0, 3, 1, 4)), "down":  F2((0, 4, 1, 5))})
                add("绝缘子帽·%s%s" % (tag, zi), GRP_I,
                    (xa + 0.2, 17, z + 0.2), (xb - 0.2, 17.6, z + 1.8), {
                        "north": F2((0, 0, 1, 1)), "south": F2((0, 1, 1, 2)),
                        "west":  F2((0, 2, 1, 3)), "east":  F2((1, 2, 2, 3)),
                        "up":    F2((0, 3, 1, 4)), "down":  F2((0, 4, 1, 5))})
        # 母排（铜，架在绝缘子上）
        add("母排·西", GRP_B, (0.25, 17.6, 2), (1.75, 18.6, 14), {
            "north": F((0, 0, 1, 1)), "south": F((0, 0, 1, 1)),
            "west":  F((0, 2, 12, 3)), "east":  F((0, 3, 12, 4)),
            "up":    F((0, 0, 1, 1)), "down":  F((0, 0, 1, 1))})
        add("母排·东", GRP_B, (14.25, 17.6, 2), (15.75, 18.6, 14), {
            "north": F((0, 0, 1, 1)), "south": F((0, 0, 1, 1)),
            "west":  F((0, 2, 12, 3)), "east":  F((0, 3, 12, 4)),
            "up":    F((0, 0, 1, 1)), "down":  F((0, 0, 1, 1))})
        # 接线端子（创想附加 FE 电力接口）
        ty = 18.6 + LIFT
        for tag, xa, xb in (("西", 0.05, 1.95), ("东", 14.05, 15.95)):
            for zi, z in (("甲", 4.0), ("乙", 10.0)):
                add("端子·%s%s" % (tag, zi), GRP_T, (xa, ty, z), (xb, ty + 1.2, z + 2), {
                    "north": T((0, 0, 2, 1)), "south": T((0, 1, 2, 2)),
                    "west":  T((0, 2, 2, 3)), "east":  T((2, 2, 4, 3)),
                    "up":    T((0, 3, 2, 4)), "down":  T((0, 4, 2, 5))})
        # 安全红指示灯（真 1px 红，做在北壁外皮上 —— 让预览相机一眼看得见）
        add("安全红灯", GRP_L, (7.4, 11.5, -0.15), (8.6, 12.7, 0.2), {
            "north": RD((0, 0, 1, 1)), "south": RD((0, 0, 1, 1)),
            "west":  RD((0, 1, 1, 2)), "east":  RD((1, 1, 2, 2)),
            "up":    RD((0, 2, 1, 3)), "down":  RD((0, 3, 1, 4))})
    return E


FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
          "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def _sample(face, frm, to, step=0.2):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    pts = []
    if face in ("north", "south"):
        a0, a1, b0, b1, zz = x0, x1, y0, y1, (z0 if face == "north" else z1)
        a = a0
        while a <= a1 + 1e-9:
            b = b0
            while b <= b1 + 1e-9:
                pts.append((a, b, zz)); b += step
            a += step
    elif face in ("west", "east"):
        a0, a1, b0, b1, xx = z0, z1, y0, y1, (x0 if face == "west" else x1)
        a = a0
        while a <= a1 + 1e-9:
            b = b0
            while b <= b1 + 1e-9:
                pts.append((xx, b, a)); b += step
            a += step
    else:
        a0, a1, b0, b1, yy = x0, x1, z0, z1, (y1 if face == "up" else y0)
        a = a0
        while a <= a1 + 1e-9:
            b = b0
            while b <= b1 + 1e-9:
                pts.append((a, yy, b)); b += step
            a += step
    return pts


def _inside(pt, frm, to, tol=1e-6):
    return (frm[0] - tol <= pt[0] <= to[0] + tol and
            frm[1] - tol <= pt[1] <= to[1] + tol and
            frm[2] - tol <= pt[2] <= to[2] + tol)


def resolve_faces(elements, keep_overrides=()):
    """自动剔除「完全埋在别件里」的面（否则同面共面会 z-fighting）。
    判据：把该面按网格采样，所有采样点沿法线外推 0.02 后都落在别的元素体内 -> 剔除。
    只覆盖一部分的面保留（被挡住的边缘部分肉眼看不出）。"""
    for i, e in enumerate(elements):
        n = FACE_N
        out = {}
        for face, spec in e["faces"].items():
            pts = _sample(face, e["frm"], e["to"])
            nx, ny, nz = n[face]
            covered = True
            for (px, py, pz) in pts:
                q = (px + nx * 0.03, py + ny * 0.03, pz + nz * 0.03)
                hit = False
                for j, o in enumerate(elements):
                    if j == i:
                        continue
                    if _inside(q, o["frm"], o["to"]):
                        hit = True
                        break
                if not hit:
                    covered = False
                    break
            if covered and (e["name"], face) not in keep_overrides:
                continue
            out[face] = spec
        e["visible"] = out
    return elements


# ------------------------------------------------------------ bbmodel 写出
def _tex_entry(name, png_bytes, particle=True):
    return {
        "path": name, "name": name, "folder": "block",
        "namespace": "unit_operations", "id": "0", "particle": particle,
        "mode": "bitmap", "saved": True,
        "uuid": str(_uuid.uuid4()),
        "source": "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii"),
    }


def _element_json(e):
    faces = {}
    for face in ("north", "east", "south", "west", "up", "down"):
        if face not in e["visible"]:
            continue
        tile, rect, rot = e["visible"][face]
        f = {"uv": [round(float(v), 4) for v in rect], "texture": 0}
        if rot:
            f["rotation"] = rot
        faces[face] = f
    c = [(e["frm"][k] + e["to"][k]) / 2.0 for k in range(3)]
    return {
        "name": e["name"],
        "from": [round(float(v), 4) for v in e["frm"]],
        "to": [round(float(v), 4) for v in e["to"]],
        "autouv": 0, "color": e["color"], "locked": False,
        "origin": [round(v, 4) for v in c],
        "faces": faces,
        "uuid": e["uuid"],
    }


def live_elements(elements, where=""):
    """🔴 过滤掉「一个可画面都没有」的 element —— **唯一的发射口**必须走这里。

    事故（2026-10-03 实机紫黑，日志 23:55:50）::
        Failed to load model unit_operations:models/block/gas_drain.json
        com.google.gson.JsonParseException: Expected between 1 and 6 unique faces, got 0

    `resolve_faces()` 会把「完全埋在别件里」的面逐个剔掉；若**六个面全被剔**
    （螺栓整个陷在法兰里、环箍整个陷在壳体里…），`e["visible"]` 就是空 dict，
    照原样写出 JSON 就是 `"faces": {}` ⇒ **原版 `BlockElement.Deserializer.getFaces`
    要求 1..6 个面 ⇒ 抛异常 ⇒ 整个模型不加载 ⇒ 游戏里整件紫黑**。

    处置：**把这种 element 整个丢掉**。它六个面全被遮住 ⇒ 本来就一个像素也画不出来
    （原版对不透明遮挡面照样做深度测试），**删掉与"允许它带空 faces 存在"在视觉上等价**，
    而后者根本不让模型加载 ⇒ 删除是唯一无副作用的修法。
    🔴 **绝不"随便补一个面"** —— 那会凭空多出一块可见几何（本项目明令禁止）。
    """
    live = [e for e in elements if e.get("visible")]
    n = len(elements) - len(live)
    if n and where:
        print("[pool_lib] %s：丢弃 %d 个「零可见面」element（全部面被邻件遮死，"
              "删掉与渲染等价；不删会写成 faces:{} 让整个模型不加载）" % (where, n))
    return live


def prune_zero_face_elements(model):
    """🔴 给「**把已存在的模型 JSON 拷进 src**」的脚本用（gen_gas_blocks / _pump_assets /
    _tank_block 都是这条链）：读进来的模型若带零面 element，必须在这里删掉再写出。

    为什么光修 `build_mc_model` 不够：那几个脚本**不重新构建模型**，它们从
    `预览/<主题>/mc/...` 里 `json.load` 一份旧产物再 `json.dump` 进 src ——
    旧产物里的 `"faces": {}`（当年由未修的 culler 产出）会被**原样搬进 src**，
    于是"下次重跑又生出来"。这个函数就是那道闸。

    返回 (删了几个, 重编了几个 groups 索引)。
    """
    els = model.get("elements") or []
    keep = [i for i, e in enumerate(els)
            if isinstance(e, dict) and isinstance(e.get("faces"), dict) and e["faces"]]
    if len(keep) == len(els):
        return 0, 0
    old2new = {o: n for n, o in enumerate(keep)}
    model["elements"] = [els[i] for i in keep]
    renum = 0
    if isinstance(model.get("groups"), list):
        out = []
        for x in model["groups"]:
            if isinstance(x, int):
                if x in old2new:
                    out.append(old2new[x])
                    renum += 1
            else:
                out.append(x)
        model["groups"] = out
    return len(els) - len(keep), renum


def build_bbmodel(elements, groups, tex_name, png_bytes):
    elements = live_elements(elements, "build_bbmodel")
    outliner = []
    for gname, color, members in groups:
        outliner.append({
            "name": gname, "uuid": str(_uuid.uuid4()), "export": True,
            "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
            "origin": [8, 8, 8],
            "children": [e["uuid"] for e in elements if e["group"] == gname and e in members],
        })
    return {
        "meta": {"format_version": "3.2", "model_format": "java_block", "box_uv": False},
        "name": tex_name.rsplit(".", 1)[0],
        "parent": "block/block",
        "ambientocclusion": True,
        "front_gui_light": False,
        # Blockbench 口径：UV 用 64x64 图集绝对坐标，故 resolution 必须是 64x64。
        # Blockbench 导出 java 方块模型时会自行执行 uv * 16 / resolution(=64) = uv/4，
        # 与 MC 的 0..16 空间衔接。若这里写 16，导出会变成 uv*1（二次错误）。
        "resolution": {"width": ATLAS, "height": ATLAS},
        "elements": [_element_json(e) for e in elements],
        "outliner": outliner,
        "textures": [_tex_entry(tex_name, png_bytes)],
    }


# ----------------------------------------------------------- MC 侧 block.json
# 🔴 2026-11-21：破坏粒子不能用 128x128 图集 —— 粒子引擎会从整张图集随机取
#    16x16 碎片，看起来"脏"。这里把气体族各图集映射到**专用的 16x16** 粒子贴图。
PARTICLE_FOR = {
    "unit_operations:block/gas_pipe_C": "unit_operations:block/gas_pipe_particle",
    "unit_operations:block/gas_parts": "unit_operations:block/gas_particle",
    "unit_operations:block/gas_pump": "unit_operations:block/gas_particle",
    "unit_operations:block/gas_tank_t1": "unit_operations:block/gas_particle",
    "unit_operations:block/gas_bottle_b2": "unit_operations:block/gas_particle",
    "unit_operations:block/gas_chamber": "unit_operations:block/gas_particle",
    "unit_operations:block/gas_drain": "unit_operations:block/gas_particle",
}


def particle_ref(tex_ref):
    """模型贴图引用 -> 破坏粒子用的干净 16x16 贴图引用。"""
    return PARTICLE_FOR.get(tex_ref, tex_ref)


def build_mc_model(elements, groups, tex_ref):
    elements = live_elements(elements, "build_mc_model")   # 🔴 见 live_elements 的事故说明
    els = []
    for e in elements:
        faces = {}
        for face in ("north", "east", "south", "west", "up", "down"):
            if face not in e["visible"]:
                continue
            tile, rect, rot = e["visible"][face]
            # rect 是 64x64 图集绝对 UV（0..64 空间）；MC 模型的 UV 恒在 0..16 空间
            # （FaceBakery 逐字执行 getU(uv/16)），故写进 MC json 前必须换算：
            # uv_mc = uv_atlas * 16 / ATLAS（ATLAS=64 时即 ÷4）。
            # ⚠️ bbmodel 侧（_element_json）保持 64 口径不动，两处不可同除。
            uv = [round(float(v) * 16.0 / ATLAS, 4) for v in rect]
            f = {"uv": uv, "texture": "#0"}
            if rot:
                f["rotation"] = rot
            # 🔴 可选 tintindex（默认**不写** —— 既有模型逐字节不变）：
            #    挂着 `tint=1` 的 element 的面会被原版 BlockColors 染色，
            #    储气罐的液位计就靠它显气色（见 tank2v_lib.put_instruments）。
            if e.get("tint"):
                f["tintindex"] = 0
            faces[face] = f
        if not faces:                      # 🔴 绝不允许写出 "faces": {}（整模型不加载）
            raise AssertionError(
                "element %r 一个可画面都没有 —— live_elements 漏了？"
                "（写出 faces:{} 会让原版 BlockElement 反序列化抛异常、整个模型紫黑）"
                % e.get("name"))
        els.append({"name": e["name"],
                    "from": [round(float(v), 4) for v in e["frm"]],
                    "to": [round(float(v), 4) for v in e["to"]],
                    "faces": faces})
    gs = []
    for gname, color, members in groups:
        gs.append({"name": gname, "origin": [8, 8, 8], "color": color, "children": []})
        for i, e in enumerate(elements):
            if e["group"] == gname:
                gs.append(i)
    return {
        "credit": "Made with Blockbench",
        "parent": "block/block",
        "textures": {"0": tex_ref, "particle": particle_ref(tex_ref)},
        "elements": els,
        "groups": gs,
    }


def build_blockstate(model_ref):
    return {"variants": {"": {"model": model_ref}}}


# ------------------------------------------------------------- 分区调试图
def debug_map(atlas, used, title, scale=8):
    W = ATLAS * scale
    img = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    px = img.load()
    for y in range(W):
        for x in range(W):
            c = 0x33 if ((x // scale + y // scale) % 2 == 0) else 0x28
            px[x, y] = (c, c, c, 255)
    img.alpha_composite(atlas.resize((W, W), Image.NEAREST), (0, 0))
    ov = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    tints = [(229, 57, 53), (67, 160, 71), (30, 136, 229), (251, 192, 45),
             (171, 71, 188), (0, 188, 212), (255, 112, 67), (124, 179, 66),
             (255, 167, 38), (141, 110, 99), (120, 144, 156), (255, 255, 255)]
    for i, k in enumerate(used):
        u0, v0 = TILES[k]
        t = tints[i % len(tints)]
        od.rectangle([u0 * scale, v0 * scale, (u0 + TS) * scale - 1, (v0 + TS) * scale - 1],
                     fill=(t[0], t[1], t[2], 88), outline=(255, 255, 255, 235), width=2)
    img.alpha_composite(ov)
    f = GP.get_font(13)
    d = ImageDraw.Draw(img)
    for i, k in enumerate(used):
        u0, v0 = TILES[k]
        d.rectangle([u0 * scale + 3, v0 * scale + 3, u0 * scale + 24, v0 * scale + 19],
                    fill=(0, 0, 0, 235))
        d.text((u0 * scale + 6, v0 * scale + 5), k, fill=(255, 255, 255, 255), font=f)
    pad = 26 + len(used) * 16 + 44
    tail = ("半透明色块 = 该 tile 在 64x64 图集上的实际位置；白框 = tile 边界。棋盘格区域模型不采样。",
            "1 texel = 1 模型像素。外壳 16x13 满铺；内衬只用中间 12 列（左右各 2 列被池壁挡住）。")
    tw = max([f.getlength(s) for s in tail] +
             [f.getlength("%-4s %-28s 16x16 @(%d,%d)" % (k, TILE_NAME.get(k, ""), *TILES[k]))
              for k in used] + [f.getlength(title)]) + 24
    out = Image.new("RGBA", (max(W, int(tw)), W + pad), (0x18, 0x18, 0x18, 255))
    out.alpha_composite(img, (0, 0))
    td = ImageDraw.Draw(out)
    y = W + 6
    td.text((10, y), title, fill=(255, 255, 255, 255), font=f); y += 20
    for i, k in enumerate(used):
        t = tints[i % len(tints)]
        u0, v0 = TILES[k]
        td.rectangle([10, y, 24, y + 13], fill=t)
        td.text((32, y + 1), "%-4s %-28s 16x16 @(%d,%d)"
                % (k, TILE_NAME.get(k, ""), u0, v0), fill=(228, 228, 228, 255), font=f)
        y += 16
    y += 6
    for s in tail:
        td.text((10, y), s, fill=(178, 178, 178, 255), font=f); y += 17
    return out


# ---------------------------------------------------------------- 指标
def metrics(atlas, used):
    from collections import Counter
    import statistics
    px = atlas.load()
    tot = iso = dark = 0
    cols = Counter()
    lums = []
    for k in used:
        u0, v0 = TILES[k]
        for y in range(v0, v0 + TS):
            for x in range(u0, u0 + TS):
                r, g, b, a = px[x, y]
                if a < 128:
                    continue
                tot += 1
                cols[(r, g, b)] += 1
                L = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                lums.append(L)
                if L < 0.5:
                    dark += 1
                same = False
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if not (u0 <= nx < u0 + TS and v0 <= ny < v0 + TS):
                            continue
                        q = px[nx, ny]
                        if q[3] >= 128 and q[:3] == (r, g, b):
                            same = True
                            break
                    if same:
                        break
                if not same:
                    iso += 1
    return {"opaque": tot, "unique": len(cols),
            "iso": round(iso / tot, 4) if tot else 0.0,
            "dark": round(dark / tot, 4) if tot else 0.0,
            "lum_med": round(statistics.median(lums), 3) if lums else 0.0}


def png_bytes(im, optimize=True):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=optimize)
    return buf.getvalue()


GROUP_DEF = {
    "chem": [("池体", 0), ("池口", 1), ("加料口", 2), ("搅拌轴接口", 3)],
    "elec": [("池体", 0), ("池口", 1), ("母排", 4), ("绝缘子", 5), ("接线端子", 6), ("指示灯", 7)],
}


def assemble(kind):
    """跑一遍几何 + 面剔除，返回 (elements, groups 定义)。"""
    els = build_elements(kind)
    for i, e in enumerate(els):
        e["uuid"] = str(_uuid.uuid4())
    gdef = GROUP_DEF[kind]
    gmap = {g: c for g, c in gdef}
    for e in els:
        e["color"] = gmap.get(e["group"], 0)
    resolve_faces(els)
    groups = [(g, c, els) for g, c in gdef]
    return els, groups
