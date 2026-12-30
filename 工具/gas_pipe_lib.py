# -*- coding: utf-8 -*-
"""
gas_pipe_lib.py -- Gas Pipe (gas pipe) art library.

ASCII-only source on purpose: this project has been bitten by Python reading
.py files as GBK on Windows. All Chinese text lives in gas_pipe_texts.json.

Reuses the pool / chamber pipeline so the pipe stays in the same family:
  * gen_pools.make_style  -> the shared 1970s palette (truth source for colours)
  * pool_lib.resolve_faces / build_bbmodel / build_mc_model / png_bytes
  * pool_render.render    -> orthographic z-buffer 3D preview

Construction language is read straight out of the Create jar
(assets/create/models/block/fluid_pipe/*):
  core_x/y/z   an 8x8x8 hub cube at [4,4,4]-[12,12,12]
  connection/  an 8x8x4 barrel from the hub out to a block face
  rim/         a 10x10x2 flange ring at the block face
  casing       a 10x10x10 solid jacket
  window       a hollow glass spool
  drain        a flared funnel mouth
Create never models an elbow: it models per-face stubs and lets the blockstate
combine them, so a corner is (hub + two arms). We do the same.

Outputs are pure data: 64x64 atlas, geometry, bbmodel + MC block.json.
No rendering here, no registration, no build, no src/ writes.
"""

import os
import sys
import math
import copy

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_pools as GP
import pool_lib as PL
# 候选 C「我们的干净语法」的**唯一实现**（本轮由该模块的负责人建在 工具/ 下，
# 被 git 跟踪）。本文件只决定「洗哪几格」；像素级算法一律走它。
import gas_clean_c as GC

ATLAS = 64
TS = 16

# pipe body / bore (same numbers gen_gas_pipe_mp uses; kept here so the shared
# wall helper is self-contained). 4..12 = outer skin, 5..11 = bore.
SOCKET = 1.0
BODY = (4.0, 12.0)
BORE = (4.0 + SOCKET, 12.0 - SOCKET)

# ------------------------------------------------------------------ palette
# Colour truth = whatever gen_pools declares. We read it, we do not restate it.
def _h(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


CREAM_HI = _h(GP.CREAM_HI); CREAM = _h(GP.CREAM); CREAM_MID = _h(GP.CREAM_MID)
CREAM_LO = _h(GP.CREAM_LO); CREAM_DEEP = _h(GP.CREAM_DEEP)
CHAR_HI = _h(GP.CHAR_HI); CHAR = _h(GP.CHAR); CHAR_DEEP = _h(GP.CHAR_DEEP)
ORANGE = _h(GP.ORANGE); ORANGE_LO = _h(GP.ORANGE_LO)
MUSTARD = _h(GP.MUSTARD); RED = _h(GP.SAFETY_RED)

# 🔴 2026-10-04「哪边进、哪边出」轮：端口标识用的**松青**（低饱和，落在 1970s 那套
# .44/.40/.36 饱和度梯度里，不是现代高饱和青色）。与家族的烧橙 ORANGE 色相相距约
# 156 度、明度相近 ⇒ 两者是近互补对，夜里 / 远距离下剩不下箭头细节时**颜色仍可分**。
# 只在 gas_pipe_lib 声明一次；气泵 / 分离器两边都从这里读（单一色板真值源）。
TEAL_HI = (110, 148, 143, 255)
TEAL = (80, 116, 113, 255)
TEAL_LO = (58, 88, 87, 255)
TEAL_DK = (40, 62, 62, 255)
ORANGE_HI = (214, 118, 64, 255)     # gas_pipe_lib.paint_orange's top-lit row
ORANGE_DK = (110, 52, 22, 255)      # paint_orange's bottom shadow row

_S, _PAL = GP.make_style("S1", "react")
STEEL_HI = _h(_S["metal_hi"]); STEEL = _h(_S["metal"]); STEEL_LO = _h(_S["metal_lo"])
# one step below the declared metal_lo -- same warm steel family, not black
STEEL_DEEP = (92, 88, 78, 255)

# material native colours (same dicts the electrolysis pool uses)
BRASS_HI = PL.BRASS["hi"] + (255,); BRASS = PL.BRASS["mid"] + (255,)
BRASS_LO = PL.BRASS["lo"] + (255,); BRASS_DK = PL.BRASS["dk"] + (255,)
CU_HI = PL.CU["hi"] + (255,); CU = PL.CU["mid"] + (255,)
CU_LO = PL.CU["lo"] + (255,); CU_DK = PL.CU["dk"] + (255,)

# Medium placeholder FILLED (2026-10-03): gases now exist -- chlorine (muted
# yellow-green, hue 72) and hydrogen (pale near-white, hue 188) -- see
# 工具/gen_fluids_v2.py RAMPS and ModFluids CHLORINE / HYDROGEN. A static tile
# cannot be per-fluid, so MED carries the flagship gas (chlorine): the same
# low-saturation 1970s ladder as the fluid art, anchored on the project ramp
# (hue 72, sat .44/.40/.36/.31, val .400/.485/.570/.655 -> those four values).
# Hydrogen's near-white glass would need per-fluid tinting (out of scope this
# round; the pipe body itself is style C's opaque jacket, which uses no MED).
MED_HI = (167, 157, 115, 255); MED = (145, 135, 93, 255)
MED_LO = (124, 114, 74, 255); MED_DK = (102, 93, 57, 255)
# faint gas tint for the sight-glass glow (same chlorine ramp, low alpha)
GLASS_GAS = (145, 135, 93, 70)

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

# tile -> top-left on the 64x64 atlas
TILES = {
    "PIPE":   (0, 0),   "PIPE_H": (16, 0),  "STEEL": (32, 0),  "BOLT":  (48, 0),
    "CREAM":  (0, 16),  "RIVET":  (16, 16), "GLASS": (32, 16), "MED":   (48, 16),
    "DARK":   (0, 32),  "END":    (16, 32), "VALVE": (32, 32), "WHEEL": (48, 32),
    "GAUGE":  (0, 48),  "BRASS":  (16, 48), "CU":    (32, 48), "ORANGE": (48, 48),
}
TILE_NAME = {
    "PIPE": "vertical pipe skin, cylinder shading", "PIPE_H": "horizontal pipe skin",
    "STEEL": "warm steel plate", "BOLT": "bolt head / bright steel",
    "CREAM": "cream enamel lagging jacket", "RIVET": "rivet hoop band",
    "GLASS": "sight glass (transparent core)", "MED": "medium placeholder (neutral)",
    "DARK": "recessed dark bore", "END": "blind end cap face",
    "VALVE": "valve body", "WHEEL": "hand wheel",
    "GAUGE": "pressure gauge dial", "BRASS": "brass trim", "CU": "copper gasket",
    "ORANGE": "burnt orange warning band",
}


# ------------------------------------------------------------- tile painters
def _p(im, key):
    u0, v0 = TILES[key]
    return (lambda x, y, c: im.putpixel((u0 + int(x), v0 + int(y)), c))


def _fill(im, key, c, x=0, y=0, w=TS, h=TS):
    p = _p(im, key)
    for yy in range(int(h)):
        for xx in range(int(w)):
            p(x + xx, y + yy, c)


def _px(im, key, x, y, c):
    _p(im, key)(x, y, c)


def _row(im, key, y, c, x=0, w=TS):
    p = _p(im, key)
    for xx in range(int(x), int(x + w)):
        p(xx, y, c)


def _col(im, key, x, c, y=0, h=TS):
    p = _p(im, key)
    for yy in range(int(y), int(y + h)):
        p(x, yy, c)


def _frame(im, key, x, y, w, h, c):
    for xx in range(int(w)):
        _px(im, key, x + xx, y, c)
        _px(im, key, x + xx, y + h - 1, c)
    for yy in range(int(h)):
        _px(im, key, x, y + yy, c)
        _px(im, key, x + w - 1, y + yy, c)


def _dither(im, key, x, y, w, h, c1, c2, level):
    """Ordered Bayer dither (never random noise). level 0..16 = share of c2."""
    p = _p(im, key)
    for yy in range(int(h)):
        for xx in range(int(w)):
            p(x + xx, y + yy, c2 if BAYER4[yy % 4][xx % 4] < level else c1)


def _dash(im, key, x, y, w, h, c, period=4, offset=0):
    """Deterministic 2px dashes -- every painted pixel has a same-colour
    neighbour, so it never trips the isolated-pixel assert."""
    p = _p(im, key)
    for yy in range(int(h)):
        xx = 0
        while xx < w:
            if (xx + (yy % 2) * 2 + offset) % period == 0:
                p(x + xx, y + yy, c)
                if xx + 1 < w:
                    p(x + xx + 1, y + yy, c)
                xx += 2
            else:
                xx += 1


# Cylinder profiles, 16 texels wide. An 8x8 barrel samples the MIDDLE 8 columns
# (or rows), so the middle 8 must already read as a full lit round tube.
# _TUBE_V: symmetric side highlight (for a vertical tube's N/E/S/W faces)
# _TUBE_H: monotonic top-lit -> bottom-shadow (for a horizontal tube's faces)
_D = CHAR_DEEP
_M = CHAR
_H = CHAR_HI
_TUBE_V = [_D, _D, _D, _M, _M, _H, _H, _H, _H, _H, _M, _D, _D, _D, _D, _D]
_TUBE_H = [_H, _H, _H, _H, _H, _M, _M, _M, _M, _M, _D, _D, _D, _D, _D, _D]


def paint_pipe_v(im, key):
    """Vertical pipe skin: cylinder shading across the columns, flat vertically
    (ribs are real geometry, not texture -- keeps any vertical crop readable)."""
    for x in range(TS):
        _col(im, key, x, _TUBE_V[x])
    _dash(im, key, 0, 4, TS, 3, CHAR, period=6)
    _dash(im, key, 0, 10, TS, 3, CHAR_HI, period=7, offset=1)
    for y in range(TS):
        if y % 5 == 0:
            _row(im, key, y, CHAR_DEEP, 0, 3)
            _row(im, key, y, CHAR_DEEP, 13, 3)


def paint_pipe_h(im, key):
    """Horizontal pipe skin: top-lit -> bottom-shadow applied down the rows."""
    for y in range(TS):
        _row(im, key, y, _TUBE_H[y])
    _dash(im, key, 0, 4, TS, 3, CHAR, period=6)
    _dash(im, key, 0, 10, TS, 3, CHAR_HI, period=7, offset=1)
    for x in range(TS):
        if x % 5 == 0:
            _col(im, key, x, CHAR_DEEP, 0, 3)
            _col(im, key, x, CHAR_DEEP, 13, 3)


def paint_steel(im, key):
    _fill(im, key, STEEL)
    _row(im, key, 0, STEEL_HI); _row(im, key, 1, STEEL_HI); _row(im, key, 2, STEEL)
    _row(im, key, 13, STEEL_LO); _row(im, key, 14, STEEL_LO); _row(im, key, 15, STEEL_DEEP)
    _col(im, key, 0, STEEL_HI); _col(im, key, 15, STEEL_LO)
    _row(im, key, 6, STEEL_LO)
    _dash(im, key, 0, 3, TS, 3, STEEL_HI, period=5)
    _dash(im, key, 0, 8, TS, 4, STEEL_LO, period=5, offset=2)


def paint_bolt(im, key):
    _fill(im, key, STEEL_HI)
    _frame(im, key, 0, 0, TS, TS, STEEL)
    _dither(im, key, 1, 1, 14, 14, STEEL_HI, STEEL, 4)
    _px(im, key, 4, 4, (255, 252, 240, 255))
    _px(im, key, 5, 4, (255, 252, 240, 255))


def paint_cream(im, key):
    """Cream enamel lagging jacket -- shade steps, no black outline."""
    _fill(im, key, CREAM)
    _row(im, key, 0, CREAM_HI); _row(im, key, 1, CREAM_HI)
    _row(im, key, 3, CREAM_LO); _row(im, key, 12, CREAM_LO)
    _row(im, key, 14, CREAM_DEEP); _row(im, key, 15, CREAM_DEEP)
    _col(im, key, 0, CREAM_MID); _col(im, key, 15, CREAM_MID)
    _dash(im, key, 2, 5, 12, 3, CREAM_HI, period=5)
    _dash(im, key, 2, 9, 12, 3, CREAM_MID, period=6)
    for (rx, ry) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _fill(im, key, CREAM_DEEP, rx, ry, 2, 2)
    # 🔴 2026-10-06「管道上的橙色点」轮：**这块 2x2 橙印花已删**。
    #    用户原话：「**把管道上的橙色点删掉。**」
    #    它是什么：本格 (7..8 列) x (6..7 行) 的 4 个橙像素，落在奶白珐琅板的正中；
    #    因为壳的外皮 / 臂与管口的 tube 环 / 三块 cap 都采这块瓦片，它会在**每一面
    #    奶白**上盖出一枚小橙方点 —— 玩家看到的就是「管子上一个橙点」。
    #    判读依据（两张用户截图 + 出货图集实测）见本轮交付报告「判读」一节。
    #
    #    🔴 更正 + 逐字留沿革（**别删这段，下一人要靠它复算「为什么曾经有橙点、
    #       以及为什么在 C 里删不掉」**）：
    #      本轮之前的旧码逐字是 ——
    #          _fill(im, key, ORANGE, 7, 7, 2, 1)          # stencil tick, 2/256 px
    #          _fill(im, key, ORANGE_LO, 7, 6, 2, 1)
    #      ⚠️ 当时以为「候选 C 的干净通道会顺手把它洗掉」——**实测没有**（这是本轮的
    #      关键事实，别再凭印象）：C 的**硬约束 2「小面积高饱和标记保护」**
    #      （`gas_clean_c.protect_markers`，MARKER_MAX 0.25 / MARKER_SAT 0.45）专为
    #      「平材料上的一枚小标记」而设。烧橙恰好命中：ORANGE #C4602A 的
    #      (196-42)/196 = 0.79 ≥ 0.45、ORANGE_LO #96481E 同理 ⇒ 两者都是 `vivid()`；
    #      而 4 px / 256 px = 1.6% < 0.25 ⇒ **整块原样写回**。实测出货图集
    #      `gas_pipe_C.png` 的 CREAM 格 (0,16) 里，那 4 个橙像素一个不少
    #      （(150,72,30) x2 + (196,96,42) x2）—— 这就是「候选 C 已经删过一处 2x2 橙
    #      印花」这条说法的**证伪**：C 从来没删掉过它。
    #      ⇒ 要真删只能在**源美术**这里删（生成器是唯一真相源）。**不能**改成收窄
    #      `protect_markers`：那条保护正是为气泵通电态那枚 2x2 小红灯加的
    #      （2026-10-06 前车之鉴：裸跑 C 把小红灯洗成灰，而判据照样绿）。
    #
    #    🔴 **删的是「那一点」，不是把橙从族里抹掉**（与用户那句冲突时以用户那句为准，
    #       但语汇边界要如实登记）：保留不动的有 ——
    #         · 臂的 `tick` 环（`gen_gas_pipe_mp._segments()` 的 ORANGE 瓦片，
    #           「这里接着东西」的家族语汇，自测第 34 组「五环俱在（含 tick）」点名）；
    #         · `paint_orange` 那张「烧橙警戒环」瓦片本身（族识别色，别动）；
    #         · 臂的 `trim` 黄铜环 / `hoop` 铆钉环 / `flange` 暖钢环（更不许动）。
    #       用户说的是「点」（一枚小方点），不是「环 / 带」。


def paint_rivet(im, key):
    _fill(im, key, STEEL)
    _row(im, key, 0, STEEL_HI); _row(im, key, 1, STEEL_HI)
    _row(im, key, 13, STEEL_LO); _row(im, key, 14, STEEL_LO); _row(im, key, 15, STEEL_DEEP)
    _row(im, key, 6, STEEL_LO); _row(im, key, 7, STEEL_LO)
    _dash(im, key, 0, 2, TS, 3, STEEL_LO, period=6, offset=1)
    for (bx, by) in ((2, 3), (7, 3), (12, 3), (4, 10), (9, 10)):
        _fill(im, key, STEEL_HI, bx, by, 2, 2)


def paint_glass(im, key):
    """Sight glass: a thin steel edge and a fully transparent core (alpha 0) so
    the renderer lets whatever is inside the tube show through. The frame is
    deliberately 1px -- a thick frame stops reading as glass and reads as a box."""
    _fill(im, key, (0, 0, 0, 0))
    _frame(im, key, 0, 0, TS, TS, STEEL_DEEP)
    _frame(im, key, 1, 1, 14, 14, STEEL)
    for i in range(2, 14):
        _px(im, key, i, 1, (206, 216, 212, 255))
        _px(im, key, 1, i, (206, 216, 212, 255))
    # glass glow (filled 2026-10-03): a faint gas haze inside the pane -- gases
    # are defined now, so the sight glass shows the medium, not empty air.
    _fill(im, key, GLASS_GAS, 2, 2, 12, 12)
    # a couple of opaque glints on the pane corner (2px clusters)
    for (gx, gy) in ((2, 2), (12, 2), (2, 12)):
        _fill(im, key, (234, 242, 240, 255), gx, gy, 2, 2)


def paint_med(im, key):
    """NEUTRAL medium placeholder: hue-free warm grey with a soft flow."""
    _fill(im, key, MED)
    for y in range(TS):
        c = MED_HI if y <= 2 else (MED if y <= 9 else (MED_LO if y <= 13 else MED_DK))
        _row(im, key, y, c)
    _dither(im, key, 0, 1, TS, 3, MED_HI, MED, 7)
    _dither(im, key, 0, 10, TS, 4, MED_LO, MED_DK, 6)
    _dash(im, key, 1, 5, 14, 3, MED_HI, period=6)
    _frame(im, key, 0, 0, TS, TS, MED_DK)


def paint_dark(im, key):
    """Recessed bore. 2026-10-04 user ruling: unify the gas dark cavity to PURE
    BLACK #000000, same as the valve / separator (gas_parts tile 0,80) and the
    pump (gas_pump tile 64,0). The old warm-charcoal #26231F bore is retired --
    no dither and no frame, or the tile would stop being whole-tile pure black
    (the checker asserts both directions: the named tile must be ENTIRELY
    #000000, and no pure black may appear outside it)."""
    _fill(im, key, (0, 0, 0, 255))


def paint_end(im, key):
    """Blind end cap face: bolted ring + shallow dome highlight."""
    _fill(im, key, STEEL)
    _frame(im, key, 0, 0, TS, TS, STEEL_LO)
    _dither(im, key, 0, 0, TS, TS, STEEL, STEEL_LO, 3)
    for k in range(8):
        a = math.radians(k * 45)
        bx = max(0, min(TS - 2, int(round(7.5 + 6.0 * math.cos(a)))))
        by = max(0, min(TS - 2, int(round(7.5 + 6.0 * math.sin(a)))))
        _fill(im, key, STEEL_HI, bx, by, 2, 2)
    _fill(im, key, STEEL_HI, 5, 5, 6, 6)
    _fill(im, key, STEEL, 6, 6, 4, 4)
    _fill(im, key, STEEL_HI, 7, 6, 2, 2)


def paint_valve(im, key):
    _fill(im, key, CHAR)
    _row(im, key, 0, CHAR_HI); _row(im, key, 1, CHAR_HI)
    _row(im, key, 2, ORANGE); _row(im, key, 3, ORANGE_LO)
    _row(im, key, 14, CHAR_DEEP); _row(im, key, 15, CHAR_DEEP)
    _col(im, key, 0, CHAR_HI); _col(im, key, 15, CHAR_DEEP)
    _fill(im, key, CHAR_DEEP, 2, 8, 12, 4)
    _dash(im, key, 0, 5, TS, 3, CHAR_HI, period=5)
    for (sx, sy) in ((2, 8), (12, 8), (2, 10), (12, 10)):
        _fill(im, key, STEEL_LO, sx, sy, 2, 2)


def paint_wheel(im, key):
    """Hand wheel: dark rim, burnt-orange tyre, brass spokes."""
    _fill(im, key, CHAR_DEEP)
    _frame(im, key, 0, 0, TS, TS, CHAR)
    c = 7.5
    for k in range(64):
        a = 2 * math.pi * k / 64
        x = int(round(c + 6.2 * math.cos(a)))
        y = int(round(c + 6.2 * math.sin(a)))
        if 0 <= x < TS and 0 <= y < TS:
            _px(im, key, x, y, ORANGE)
            _px(im, key, min(TS - 1, x + 1), y, ORANGE)
    for k in range(4):
        a = math.radians(k * 45)
        for t in range(7):
            x = int(round(c + t * math.cos(a)))
            y = int(round(c + t * math.sin(a)))
            _px(im, key, x, y, BRASS)
            _px(im, key, x, y + 1, BRASS_LO)
    _fill(im, key, BRASS, 6, 6, 3, 3)
    _fill(im, key, CHAR_DEEP, 7, 7, 2, 2)


def paint_gauge(im, key):
    """1970s analog dial: ivory face, brass bezel, ticks, needle."""
    _fill(im, key, CREAM_HI)
    _frame(im, key, 0, 0, TS, TS, BRASS)
    _frame(im, key, 1, 1, 14, 14, BRASS_LO)
    cx, cy = 7.5, 8.5
    for k in range(12):
        a = math.radians(k * 30)
        tx = max(2, min(TS - 3, int(round(cx + 5.4 * math.cos(a)))))
        ty = max(2, min(TS - 3, int(round(cy - 5.4 * math.sin(a)))))
        _fill(im, key, CHAR, tx, ty, 2, 2)
    for t in range(1, 6):
        nx = int(round(cx - t * 0.85))
        ny = int(round(cy + t * 0.55))
        _px(im, key, nx, ny, CHAR_DEEP)
        _px(im, key, nx, ny + 1, CHAR_DEEP)
    _fill(im, key, RED, cx - 5, cy + 3, 2, 2)
    _fill(im, key, BRASS_LO, 7, 8, 2, 2)


def paint_brass(im, key):
    _fill(im, key, BRASS)
    _row(im, key, 0, BRASS_HI); _row(im, key, 1, BRASS_HI)
    _row(im, key, 3, BRASS); _row(im, key, 4, BRASS_HI)
    _row(im, key, 9, BRASS); _row(im, key, 10, BRASS_LO)
    _row(im, key, 13, BRASS_LO); _row(im, key, 14, BRASS_DK); _row(im, key, 15, BRASS_DK)
    _dash(im, key, 0, 5, TS, 4, BRASS_HI, period=5)
    _dash(im, key, 0, 11, TS, 2, BRASS_DK, period=6)


def paint_cu(im, key):
    _fill(im, key, CU)
    _row(im, key, 0, CU_HI); _row(im, key, 1, CU_HI)
    _row(im, key, 3, CU); _row(im, key, 4, CU_HI)
    _row(im, key, 9, CU); _row(im, key, 10, CU_LO)
    _row(im, key, 13, CU_LO); _row(im, key, 14, CU_DK); _row(im, key, 15, CU_DK)
    _dash(im, key, 0, 5, TS, 4, CU_HI, period=5)
    _dash(im, key, 0, 11, TS, 2, CU_DK, period=6)


def paint_orange(im, key):
    _fill(im, key, ORANGE)
    _row(im, key, 0, (214, 118, 64, 255))
    _row(im, key, 1, ORANGE)
    _row(im, key, 14, ORANGE_LO); _row(im, key, 15, (110, 52, 22, 255))
    _dither(im, key, 0, 2, TS, 5, ORANGE, (214, 118, 64, 255), 3)
    _dither(im, key, 0, 10, TS, 4, ORANGE_LO, (110, 52, 22, 255), 3)
    _dash(im, key, 0, 7, TS, 2, ORANGE_LO, period=6)


PAINTERS = dict(PIPE=paint_pipe_v, PIPE_H=paint_pipe_h, STEEL=paint_steel,
                BOLT=paint_bolt, CREAM=paint_cream, RIVET=paint_rivet,
                GLASS=paint_glass, MED=paint_med, DARK=paint_dark, END=paint_end,
                VALVE=paint_valve, WHEEL=paint_wheel, GAUGE=paint_gauge,
                BRASS=paint_brass, CU=paint_cu, ORANGE=paint_orange)


# ============================================================================
# 「候选 C · 我们的干净语法」图集后处理（2026-10-06 用户拍板走 C）
# ============================================================================
# 🔴 唯一实现 = `工具/gas_clean_c.py`（本文件顶部 `import gas_clean_c as GC`）。
#    **这一节只做「洗哪几格」，不做「怎么洗」** —— 像素级算法一行都不在这里。
#
# 🔴 沿革（逐字留，别删）
#   * 2026-10-06 上一轮在 预览/贴图干净化/_工具/texlib.py + 预览/气体网络干净化/_工具/
#     transforms.py 里定义了 baseline/A/B/C 四个变体，只写预览、不落盘；用户看过
#     01~04 号对照板后**选 C**（口径：去虚线 / 去脏点 / 去 1px 抖动 + ① 色阶钉 ≤4 档
#     逐像素吸附 + ② 顶亮底暗 ≤4 档竖向渐变（只对平材料格）+ ③ 家族签名「珐琅缝」）。
#   * 本轮该模块的负责人把 C 搬进 `工具/gas_clean_c.py`（**被 git 跟踪的唯一一份实现**；
#     理由：预览树那两个 _工具 目录 `git ls-files` 实测**未被跟踪**，生成器不能依赖
#     会被清理掉的临时脚本），gen_gas_chamber / gen_gas_drain / gen_gas_tank_block /
#     gas_bottle_lib 各调一次 `GC.clean_image(...)`。**本件是同一条路。**
#   * 🔴 本文件**一度**把 C 的整条管线（_c_lum / _c_band_merge / _c_dash_remove /
#     _c_row_bands / _c_coarsen / _c_despeckle / _c_posterize / _c_snap_palette /
#     _c_seam / _c_protect_markers / _c_f_C / _c_apply_tile / _c_walk …约 20 个函数）
#     **逐字内联**进来过一次。发现 `gas_clean_c.py` 之后**整段删除** —— 同一套算法
#     两份实现正是本工程记过的「静默分叉」。**不要**再把副本抄回来。
#
# 🔴 两条硬约束（判据点名，由 GC 自己落实，这里只登记）：
#   * **DARK 瓦片整格 #000000 原样放过**（check_dark_cavity 点名 gas_pipe_C 的
#     (0,32)）：GC 内部「整格纯黑 ⇒ 原样返回」，这里再点名跳过一次；
#     GC 的 `no_new_black` 还把点名格之外**新造**的纯黑抬到 (1,1,1)。
#   * **小面积高饱和标记保护**：格内高饱和像素占比 < 25% 时那些像素**原样写回**
#     （不做这条会把状态灯 / 端口标识洗成灰 —— 上一轮实测）。
#
# 🔴 为什么洗在**库里**（而不是写在某个调用方）：
#   * 这 16 格是**共用瓦片** —— gas_parts / gas_pump / gas_tank / gas_bottle / 分离器
#     的图集都是从 gas_pipe_lib.build_atlas「长大」的。pump_lib 的注释已经把口径写死：
#     「那些格子由各自的族去洗（**gas_pipe_lib 是它们的真值源**）」
#     ⇒ 真值源洗在这里，别的族将来重新生成时自动拿到同一批干净瓦片，不会出现
#     「管道图干净了、气泵图还是脏的」这种跨族静默分叉。
#   ⚠️ 影响面（如实登记）：sep_lib / pump_lib / tank*_lib / gas_bottle_lib 都调
#     GPL.build_atlas —— 它们**重新生成**时会继承这批干净瓦片。本轮**只重跑
#     gen_gas_pipe_mp.py**，别的族的 src 产物一个字节都不动（跑不跑由主 agent 定）。
#
# 🔴 自证（改这一节之后必须做，否则等于没证据）：
#      import gas_pipe_lib as P
#      P.build_atlas("C") == <上一轮那张 预览/气体网络干净化/_候选贴图/C/gas_pipe_C.png>
#      ⇒ 逐字节 True（出货图集就是用户拍板的那一版 C）。

# 🔴 只洗**本库拥有的** 16 格。sep_lib / pump_lib 在 import 时会把**自己的**瓦片
#    注册进 TILES、并把共享的模块级 ATLAS 撑到 128 —— 那些格子由它们自己洗
#    （pump_lib 的注释逐字同款：「只洗气泵自己的瓦片…那些格子由各自的族去洗」）。
#    这张快照在**本模块 import 时**取，那时 TILES 还只有我们自己那 16 格。
_OWN_TILES = tuple(TILES)


def clean_atlas_C(im):
    """把本库那 16 格逐格过一遍候选 C（唯一实现 = `GC.clean_image`）；DARK 格不动。

    🔴 **逐格调 GC，而不是 `GC.clean_image(整张图)`** —— 这条差别必须保留，别"简化"：
       `clean_image` 是按 16px 网格**盲走**整张图的。当图集恰好就是这 16 格时
       （`gas_pipe_C.png` 自己）两者完全等价；但 `build_atlas` 会被 sep_lib / pump_lib
       调用，它们把画布撑到 128x128、**大片区域是空底色 (26,24,22)**。盲走会给那些
       空格也涂上「珐琅缝」的 ±1 横条（实测把 (0,112) 的纯底色洗成 5 色），既不美观，
       也直接撞上气泵侧的 `工具/check_gas_pump_arrow.py`：它断言「这块矩形在本轮之前
       必须是纯底色」。⇒ 只把**我们自己那 16 格**的 crop 交给 GC。

    🔴 2026-10-06 收口轮：`GC.clean_image` 现在默认含 ④ 收口（吸附回本格洗前调色板）
       ⇒ 这 16 格洗完**每格 ≤ 手绘档数**（PIPE 3 / STEEL 4 / CREAM 7 …），不再冒出
       9~20 色的中间杂色。**别在这里再补一次收口**（C 不是不动点，补 = 洗两遍）。
    """
    out = im.copy()
    for k in _OWN_TILES:
        if k == "DARK":
            continue                          # 🔴 点名暗腔格整格不动
        x0, y0 = TILES[k]
        out.paste(GC.clean_image(out.crop((x0, y0, x0 + TS, y0 + TS))), (x0, y0))
    return out




def build_atlas(style, clean=True):
    """图集：先画，再过一遍「候选 C」的干净通道。

    clean=True（默认）= **出货的那一版**（2026-10-06 用户拍板走候选 C）。
    clean=False       = 洗之前的那一版，只为 before/after 对照与
                        「这一步到底改了什么」留个可返回的入口。
    style 参数历史保留（A/B/C 三套的贴图当前逐字相同，几何差别在 STYLE_MAT）。

    🔴 `clean` 是**跨族接口**，不是可选装饰：`工具/gen_gas_tank_block.py` 明确调
       `GPL.build_atlas("C", clean=False)`，再自己跑一次 `GC.clean_image(raw, …)`
       —— 它要「整张 127x128 洗**恰好一次**」（候选 C **不幂等**，实测同一张图洗两遍
       会差 2206/4096 像素、单通道最大差 80）。**别**把这个 kwarg 改名/去掉/改成
       「永远洗」：前两者会让那边当场 TypeError（响亮，可接受），后者会让共享的这 16
       格被**双重干净化**、与 gas_pipe_C.png 分叉（静默，正是本工程最忌讳的形态）。

    🔴 2026-10-06 收口轮钉死（逐字留，别再改这套口径）：
       · `GC.clean_image` 现在的默认（`close=True`）**含 ④ 收口**（吸附回本格洗前调色板）
         ⇒ **`clean=True` 出来的就是含收口的完整 C**，与其它三族同一条管线。
       · `clean=False` 出来的是**原始美术**：共享这 16 格的色集合是手绘档数
         （PIPE 3 / STEEL 4 / CREAM 7 …）。调用方若在它上面再跑一次 `GC.clean_image`，
         就是「**恰好一次**」的完整 C（grep 实测的唯一调用方 = `gen_gas_tank_block.py`）。
       · **四条链必须收敛**：气泵（`pump_lib.build_atlas`）/ 共用图集（`sep_lib`）/
         管道（`gen_gas_pipe_mp`）都走 `clean_atlas_C`；储气罐走 `clean=False + 自己洗`
         （因为它的画布是 128 且要洗整张）。三者对**共享这 16 格**的运算逐格相同
         （都只走 `GC.clean_image`），谁也不许多洗一遍。
    """
    im = Image.new("RGBA", (ATLAS, ATLAS), (26, 24, 22, 255))
    for k in TILES:
        PAINTERS[k](im, k)
    if clean:
        im = clean_atlas_C(im)
    return im


# ------------------------------------------------------------- face UV mapping
def _tile_rect(key, w, h, full=False, off=(0, 0)):
    """Map a face of model size (w,h) onto a (w x h) texel region of the tile,
    1 texel = 1 px, centred. 'full' samples the whole 16x16 tile (glass frames,
    dials: art that must show in full). Offsets shift the crop so the four sides
    of one tube can pick a lit / shadowed slice of the same cylinder profile."""
    u, v = TILES[key]
    if full:
        return (u, v, u + TS, v + TS)
    w = max(1, min(TS, int(round(w))))
    h = max(1, min(TS, int(round(h))))
    ox = u + (TS - w) // 2 + off[0]
    oy = v + (TS - h) // 2 + off[1]
    ox = max(u, min(u + TS - w, ox))
    oy = max(v, min(v + TS - h, oy))
    return (ox, oy, ox + w, oy + h)


def box(E, name, grp, frm, to, side, top=None, bot=None, over=None, off=None, full=()):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    dims = {"north": (x1 - x0, y1 - y0), "south": (x1 - x0, y1 - y0),
            "west": (z1 - z0, y1 - y0), "east": (z1 - z0, y1 - y0),
            "up": (x1 - x0, z1 - z0), "down": (x1 - x0, z1 - z0)}
    tmap = {"north": side, "south": side, "west": side, "east": side,
            "up": top or side, "down": bot or side}
    if over:
        tmap.update(over)
    f = {}
    for k, tk in tmap.items():
        w, h = dims[k]
        o = (off or {}).get(k, (0, 0))
        f[k] = (tk, _tile_rect(tk, w, h, k in full, o), 0)
    E.append(dict(name=name, group=grp,
                  frm=(float(x0), float(y0), float(z0)),
                  to=(float(x1), float(y1), float(z1)), faces=f))


# --------------------------------------------------------------- style mats
# Each style keeps the SAME piece set and the same geometry language; what
# changes is the material of the body, the joint band tile, and what the
# signature spool piece actually is.
STYLE_MAT = {
    "A": dict(body="PIPE", hbody="PIPE_H", band="ORANGE", spool="blind"),
    "B": dict(body="PIPE", hbody="PIPE_H", band="ORANGE", spool="glass"),
    "C": dict(body="CREAM", hbody="CREAM", band="RIVET", spool="jacket"),
}
STYLES = ["A", "B", "C"]
PIECES = ["straight", "run", "elbow", "tee", "flange", "spool", "valve",
          "endcap", "port"]


# vertical barrel side faces: n/e/s/w pick different slices of the cylinder
V_OFF = {"north": (-2, 0), "east": (0, 0), "south": (3, 0), "west": (1, 0)}
# horizontal barrel side faces: up/down get the lit / shadowed rows
H_OFF = {"north": (0, 1), "east": (0, 1), "south": (0, 2), "west": (0, 1),
         "up": (0, -4), "down": (0, 4)}


def vbarrel(E, name, grp, frm, to, M):
    box(E, name, grp, frm, to, M["body"], top="DARK", bot="DARK",
        off=dict(V_OFF, up=(0, -4), down=(0, 4)))


def hbarrel(E, name, grp, frm, to, M):
    box(E, name, grp, frm, to, M["hbody"], top=M["hbody"], bot=M["hbody"],
        off=H_OFF)


def ring(E, name, grp, frm, to, tile, M):
    """A collar / band around a barrel -- 10x10 shell, steel flanges."""
    box(E, name, grp, frm, to, tile, top=tile, bot=tile)


# face names on the two sides of an axis: (low-side face, high-side face)
AXIS_FACES = {0: ("west", "east"), 1: ("down", "up"), 2: ("north", "south")}


def ring_sq(E, name, grp, axis, a0, a1, out, hole, tile,
            inner=None, off=None):
    """A **square ring** (4 slabs) perpendicular to `axis` -- a collar with a
    real opening in the middle, NOT a solid plate.

    🔴 2026-10-04 (the "gas pipe has no dark cavity" round). Every cross piece of
    an arm used to be ONE solid box (flange / tick / trim / hoop / barrel), so the
    pipe's mouth was sealed by a 10x10 plate and the black bore behind it could
    never be seen -- measured 100% coverage of the bore at the block face, all six
    directions (see 工具/_staging/pipe_bore/probe.py). Create's pipe mouth is a
    tunnel (its `connection/<dir>` box simply omits the face at the block
    boundary). This helper is what lets our arm do the same.

    a0, a1 : span along `axis` (absolute model coords)
    out    : (lo, hi) outer square  on the two perpendicular axes
    hole   : (lo, hi) opening       on the two perpendicular axes
    inner  : tile for the faces that LOOK INTO the opening (so the bore can be
             one continuous black tunnel); None = same tile as the ring.
    """
    o1, o2 = [i for i in range(3) if i != axis]
    f1lo, f1hi = AXIS_FACES[o1]
    f2lo, f2hi = AXIS_FACES[o2]
    # slab = (name, offset axis, its lo, its hi, the other perp lo, its hi,
    #         which face of this slab looks into the opening)
    slabs = [
        (f1lo, o1, out[0], hole[0], out[0], out[1], f1hi),
        (f1hi, o1, hole[1], out[1], out[0], out[1], f1lo),
        (f2lo, o2, out[0], hole[0], hole[0], hole[1], f2hi),
        (f2hi, o2, hole[1], out[1], hole[0], hole[1], f2lo),
    ]
    for (nm, ax, lo, hi, p0, p1, face_in) in slabs:
        frm = [0.0, 0.0, 0.0]
        to = [0.0, 0.0, 0.0]
        frm[axis], to[axis] = min(a0, a1), max(a0, a1)
        frm[ax], to[ax] = lo, hi
        rest = o2 if ax == o1 else o1
        frm[rest], to[rest] = p0, p1
        over = {face_in: inner} if inner else None
        box(E, "%s.%s" % (name, nm), grp, tuple(frm), tuple(to), tile,
            top=tile, bot=tile, over=over, off=off)


# ------------------------------------------------------------------ geometry
def _bolt_ring_y(E, name, grp, y0, y1, r, tile="BOLT", n=8):
    """Ring of bolt heads in the X-Z plane, straddling a joint at height y."""
    for k in range(n):
        a = math.radians(k * 360.0 / n)
        bx = 8.0 + r * math.cos(a)
        bz = 8.0 + r * math.sin(a)
        box(E, "%s.%d" % (name, k), grp,
            (bx - 0.8, y0, bz - 0.8), (bx + 0.8, y1, bz + 0.8), tile,
            top=tile, bot=tile)


def _bolt_ring_x(E, name, grp, x0, x1, r, tile="BOLT", n=8):
    """Ring of bolt heads in the Y-Z plane, straddling a joint at x."""
    for k in range(n):
        a = math.radians(k * 360.0 / n)
        by = 8.0 + r * math.cos(a)
        bz = 8.0 + r * math.sin(a)
        box(E, "%s.%d" % (name, k), grp,
            (x0, by - 0.8, bz - 0.8), (x1, by + 0.8, bz + 0.8), tile,
            top=tile, bot=tile)


def piece_straight(M):
    """Vertical straight: 8x8 barrel, 10x10 flanged ends, one joint band."""
    E = []
    vbarrel(E, "barrel", "pipe", (4, 0, 4), (12, 16, 12), M)
    ring(E, "flange.lo", "joint", (3, 0, 3), (13, 1.6, 13), "STEEL", M)
    ring(E, "flange.hi", "joint", (3, 14.4, 3), (13, 16, 13), "STEEL", M)
    ring(E, "band", "joint", (3.4, 7.4, 3.4), (12.6, 8.6, 12.6), M["band"], M)
    if M["band"] == "RIVET":
        ring(E, "hoop.lo", "joint", (3.6, 3.6, 3.6), (12.4, 4.6, 12.4), "RIVET", M)
        ring(E, "hoop.hi", "joint", (3.6, 11.4, 3.6), (12.4, 12.4, 12.4), "RIVET", M)
    return E


def piece_run(M):
    """Horizontal straight along X -- same parts, horizontal skin tiles."""
    E = []
    hbarrel(E, "barrel", "pipe", (0, 4, 4), (16, 12, 12), M)
    ring(E, "flange.w", "joint", (0, 3, 3), (1.6, 13, 13), "STEEL", M)
    ring(E, "flange.e", "joint", (14.4, 3, 3), (16, 13, 13), "STEEL", M)
    ring(E, "band", "joint", (7.4, 3.4, 3.4), (8.6, 12.6, 12.6), M["band"], M)
    if M["band"] == "RIVET":
        ring(E, "hoop.w", "joint", (3.6, 3.6, 3.6), (4.6, 12.4, 12.4), "RIVET", M)
        ring(E, "hoop.e", "joint", (11.4, 3.6, 3.6), (12.4, 12.4, 12.4), "RIVET", M)
    return E


def piece_elbow(M):
    """90 deg bend: hub cube [4,4,4]-[12,12,12] + a down arm + an east arm.
    Same construction Create uses (core + connectors), never a bespoke bend."""
    E = []
    box(E, "hub", "pipe", (4, 4, 4), (12, 12, 12), M["body"],
        top="DARK", bot="DARK", off=dict(V_OFF, up=(0, -4), down=(0, 4)))
    vbarrel(E, "arm.down", "pipe", (4, 0, 4), (12, 4, 12), M)
    hbarrel(E, "arm.east", "pipe", (12, 4, 4), (16, 12, 12), M)
    ring(E, "flange.lo", "joint", (3, 0, 3), (13, 1.6, 13), "STEEL", M)
    ring(E, "flange.e", "joint", (14.4, 3, 3), (16, 13, 13), "STEEL", M)
    return E


def piece_tee(M):
    """Three-way: hub cube + west arm + east arm + up arm."""
    E = []
    box(E, "hub", "pipe", (4, 4, 4), (12, 12, 12), M["body"],
        top="DARK", bot="DARK", off=dict(V_OFF, up=(0, -4), down=(0, 4)))
    hbarrel(E, "arm.west", "pipe", (0, 4, 4), (4, 12, 12), M)
    hbarrel(E, "arm.east", "pipe", (12, 4, 4), (16, 12, 12), M)
    vbarrel(E, "arm.up", "pipe", (4, 12, 4), (12, 16, 12), M)
    ring(E, "flange.w", "joint", (0, 3, 3), (1.6, 13, 13), "STEEL", M)
    ring(E, "flange.e", "joint", (14.4, 3, 3), (16, 13, 13), "STEEL", M)
    ring(E, "flange.up", "joint", (3, 14.4, 3), (13, 16, 13), "STEEL", M)
    ring(E, "band", "joint", (3.6, 12.2, 3.6), (12.4, 13.2, 12.4), M["band"], M)
    return E


def piece_flange(M):
    """Heavy bolted coupling: two 10x10 flanges face to face + a bolt circle +
    a copper gasket ring peeking out of the joint."""
    E = []
    vbarrel(E, "barrel", "pipe", (4, 0, 4), (12, 16, 12), M)
    ring(E, "plate.lo", "joint", (3, 5.8, 3), (13, 7.8, 13), "STEEL", M)
    ring(E, "plate.hi", "joint", (3.2, 7.8, 3.2), (12.8, 9.8, 12.8), "STEEL", M)
    ring(E, "gasket", "joint", (2.8, 7.6, 2.8), (13.2, 8.0, 13.2), "CU", M)
    _bolt_ring_y(E, "bolt", "joint", 6.6, 9.0, 5.6)
    ring(E, "band", "joint", (3.6, 12.4, 3.6), (12.4, 13.4, 12.4), M["band"], M)
    return E


def piece_spool(M):
    """The signature piece -- its material IS the style. It spans the full 0..16
    so it can be slotted straight into a line like the plain straight does."""
    E = []
    kind = M["spool"]
    ring(E, "flange.lo", "joint", (3, 0, 3), (13, 1.6, 13), "STEEL", M)
    ring(E, "flange.hi", "joint", (3, 14.4, 3), (13, 16, 13), "STEEL", M)
    if kind == "glass":
        vbarrel(E, "barrel.lo", "pipe", (4, 1.6, 4), (12, 4.6, 12), M)
        vbarrel(E, "barrel.hi", "pipe", (4, 11.4, 4), (12, 14.4, 12), M)
        # glass sleeve: four thin panes -> see through to the medium inside
        for nm, frm, to in (("gla.n", (4.4, 4.6, 4.4), (11.6, 11.4, 4.9)),
                            ("gla.s", (4.4, 4.6, 11.1), (11.6, 11.4, 11.6)),
                            ("gla.w", (4.4, 4.6, 4.9), (4.9, 11.4, 11.1)),
                            ("gla.e", (11.1, 4.6, 4.9), (11.6, 11.4, 11.1))):
            box(E, nm, "sight", frm, to, "GLASS", top="GLASS", bot="GLASS",
                full=("north", "south", "east", "west"))
        box(E, "medium", "sight", (6.0, 2.6, 6.0), (10.0, 13.4, 10.0), "MED",
            top="MED", bot="MED")
        ring(E, "band.lo", "joint", (3.4, 4.8, 3.4), (12.6, 5.8, 12.6), "ORANGE", M)
        ring(E, "band.hi", "joint", (3.4, 10.2, 3.4), (12.6, 11.2, 12.6), "ORANGE", M)
    elif kind == "jacket":
        box(E, "jacket", "jacket", (3, 1.6, 3), (13, 14.4, 13), "CREAM",
            top="CREAM", bot="CREAM")
        for i, y in enumerate((3.0, 7.0, 11.0)):
            ring(E, "hoop%d" % i, "jacket", (2.7, y, 2.7), (13.3, y + 1.1, 13.3), "RIVET", M)
        ring(E, "trim.lo", "jacket", (2.8, 1.6, 2.8), (13.2, 2.6, 13.2), "BRASS", M)
        ring(E, "trim.hi", "jacket", (2.8, 13.4, 2.8), (13.2, 14.4, 13.2), "BRASS", M)
        ring(E, "tick", "jacket", (2.9, 8.3, 2.9), (13.1, 8.9, 13.1), "ORANGE", M)
    else:   # blind spool: a solid machined section with a bolted blind plate
        vbarrel(E, "body", "pipe", (4, 1.6, 4), (12, 14.4, 12), M)
        box(E, "plate", "joint", (4.6, 5.6, 2.4), (11.4, 10.4, 4.4), "END",
            top="STEEL", bot="STEEL", over={"north": "END"}, full=("north",))
        for i, (bx, by) in enumerate(((5.2, 6.6), (8.0, 5.0), (10.8, 6.6),
                                      (5.2, 9.4), (8.0, 11.0), (10.8, 9.4))):
            box(E, "stud.%d" % i, "joint", (bx - 0.5, by - 0.5, 1.9),
                (bx + 0.5, by + 0.5, 2.6), "BOLT", top="BOLT", bot="BOLT")
        box(E, "spout", "joint", (7.2, 8.6, 2.0), (8.8, 9.8, 3.2), "BRASS",
            top="BRASS", bot="BRASS")
    return E


def piece_valve(M):
    """Valve body + side yoke + hand wheel + one pressure gauge.

    The tube is a SOLID box, so anything tucked inside x/z 4..12 gets its faces
    culled as 'buried' and vanishes. That is why the yoke and the wheel are hung
    off the SIDE (and made wider than the tube) instead of stacked on the axis:
    a top-mounted wheel inside the tube renders as nothing at all.
    """
    E = []
    vbarrel(E, "barrel", "pipe", (4, 0, 4), (12, 16, 12), M)
    box(E, "body", "valve", (3.0, 5.4, 3.0), (13.0, 10.6, 13.0), "VALVE",
        top="VALVE", bot="VALVE")
    box(E, "bonnet", "valve", (3.6, 10.6, 3.6), (12.4, 11.8, 12.4), "STEEL",
        top="STEEL", bot="STEEL")
    box(E, "yoke", "valve", (5.6, 6.6, 1.4), (10.4, 9.4, 3.2), "STEEL",
        top="STEEL", bot="STEEL")
    box(E, "wheel", "valve", (4.4, 5.4, 0.4), (11.6, 10.6, 1.6), "WHEEL",
        top="WHEEL", bot="WHEEL", over={"north": "WHEEL"}, full=("north",))
    box(E, "gauge.boss", "valve", (5.6, 6.6, 12.6), (9.0, 9.4, 13.4), "STEEL",
        top="STEEL", bot="STEEL", over={"south": "GAUGE"}, full=("south",))
    return E


def piece_endcap(M):
    """Blind end facing +X: barrel + bolted blind flange + dome + bleed bolt."""
    E = []
    hbarrel(E, "barrel", "pipe", (0, 4, 4), (10, 12, 12), M)
    ring(E, "plate", "joint", (9.4, 3, 3), (12.6, 13, 13), "STEEL", M)
    _bolt_ring_x(E, "bolt", "joint", 10.2, 12.6, 5.6)
    box(E, "dome", "joint", (12.2, 5.2, 5.2), (14.4, 10.8, 10.8), "END",
        top="END", bot="END", over={"east": "END"}, full=("east",))
    box(E, "bleed", "joint", (14.2, 7.2, 7.2), (16.0, 8.8, 8.8), "BRASS",
        top="BRASS", bot="BRASS", over={"east": "BRASS"})
    return E


def piece_port(M):
    """The V4 interface: a 10x10 bolted flange landing on the chamber roof,
    a stepped reducer up to the 8x8 barrel, and a spigot hanging BELOW the
    block (local y < 0) that sleeves the chamber's 1.6x1.6 exhaust stack.

    Chamber facts it is built against (read from gas_chamber_V4.json):
      exhaust [7.2,10.4,7.2]-[8.8,12.6,8.8] -> 1.6 wide, top at chamber y=12.6
      this piece lives in the cell above (chamber y=16) so the exhaust top is
      at local y = 12.6 - 16 = -3.4.
    """
    E = []
    # spigot: four thin walls, inner 2.0 so the 1.6 stack fits with clearance
    for nm, frm, to in (("spig.n", (6.6, -3.6, 6.6), (9.4, 0.0, 7.0)),
                        ("spig.s", (6.6, -3.6, 9.0), (9.4, 0.0, 9.4)),
                        ("spig.w", (6.6, -3.6, 7.0), (7.0, 0.0, 9.0)),
                        ("spig.e", (9.0, -3.6, 7.0), (9.4, 0.0, 9.0))):
        box(E, nm, "port", frm, to, "STEEL", top="STEEL", bot="STEEL")
    ring(E, "flange", "port", (3, 0.0, 3), (13, 2.0, 13), "STEEL", M)
    _bolt_ring_y(E, "bolt", "port", 0.2, 1.8, 5.6)
    ring(E, "gasket", "port", (3.2, 2.0, 3.2), (12.8, 2.6, 12.8), "CU", M)
    ring(E, "reducer", "port", (4.0, 2.0, 4.0), (12.0, 3.4, 12.0), "STEEL", M)
    ring(E, "band", "port", (3.6, 3.4, 3.6), (12.4, 4.4, 12.4), M["band"], M)
    vbarrel(E, "barrel", "port", (4, 3.4, 4), (12, 16, 12), M)
    return E


GEOFUNC = {"straight": piece_straight, "run": piece_run, "elbow": piece_elbow,
           "tee": piece_tee, "flange": piece_flange, "spool": piece_spool,
           "valve": piece_valve, "endcap": piece_endcap, "port": piece_port}

GROUPS = [("pipe", 0), ("joint", 1), ("sight", 2), ("jacket", 3),
          ("valve", 4), ("port", 5)]


# --------------------------------------------------------------- utilities
def shift(els, dx=0.0, dy=0.0, dz=0.0):
    out = []
    for e in els:
        d = dict(e)
        d["frm"] = (e["frm"][0] + dx, e["frm"][1] + dy, e["frm"][2] + dz)
        d["to"] = (e["to"][0] + dx, e["to"][1] + dy, e["to"][2] + dz)
        if "visible" in e:
            d["visible"] = dict(e["visible"])
        out.append(d)
    return out


def merge(*lists):
    out = []
    for L in lists:
        out.extend(L)
    return out


def finalize(els, coarse=None):
    """Assign uuid/colour, then cull fully-buried faces.

    coarse: if given, temporarily raise pool_lib._sample's step so a big
    assembled scene stays tractable (0.2 is meant for single small models).
    """
    import uuid as _uuid
    gmap = {g: c for g, c in GROUPS}
    for e in els:
        e["uuid"] = str(_uuid.uuid4())
        e["color"] = gmap.get(e["group"], 0)
    if coarse is None:
        PL.resolve_faces(els)
    else:
        orig = PL._sample

        def _step(face, frm, to, step=None):
            return orig(face, frm, to, step=coarse)
        PL._sample = _step
        try:
            PL.resolve_faces(els)
        finally:
            PL._sample = orig
    return els


def assemble_piece(piece, style, coarse=None):
    M = STYLE_MAT[style]
    els = GEOFUNC[piece](M)
    return finalize(els, coarse)


# --------------------------------------- hub-shell jacket: generator-owned
# 🔴 2026-10-05「退回旧版 + 修贴图重合」轮。旧版这里放的是 `assemble_wall(axis)`
#    —— 按轴切的外壳板条（`gas_pipe_wall_{x,y,z}`）。那一版在**弯头 / 三通 / 十字**
#    内部有 38 / 36 / 120 对「同平面 + 同法线 + 重叠 > 0」（wall_y/wall_z 的 ±X 板
#    逐字节相同、wall_x 与 wall_z 在角柱上互压）。
#    现在外壳由 `gen_gas_pipe_mp` 用**一份全局互不相交的划分**生成：
#      `gas_pipe_shell`      = 外壳去掉六个 6x6 面心（20 个互不相交的盒）
#      `gas_pipe_cap_{x,y,z}` = 每条轴的一对面心
#    覆盖规则**照抄旧版**（见 build_blockstate），所以逐状态外观不变、重叠为 0。
#    🔴 本文件不再声明任何 `assemble_wall` / `WALL_MODEL` / `WALL_FULL`
#    （生成器是唯一真相源；留死代码会诱导复活旧形态）。


def bbox(els):
    xs = [e["frm"][0] for e in els] + [e["to"][0] for e in els]
    ys = [e["frm"][1] for e in els] + [e["to"][1] for e in els]
    zs = [e["frm"][2] for e in els] + [e["to"][2] for e in els]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def used_tiles(els):
    seen = []
    for e in els:
        for spec in e.get("visible", e["faces"]).values():
            k = spec[0]
            if k not in seen:
                seen.append(k)
    return seen


def metrics(atlas, used):
    """Same metric definitions as pool_lib.metrics, but over OUR tile table
    (pool_lib.metrics would KeyError on our tile keys)."""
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


def debug_map(atlas, used, title, scale=8):
    """Tile map with OUR tile names (pool_lib.debug_map would mislabel)."""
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
             (255, 167, 38), (141, 110, 99), (120, 144, 156), (255, 255, 255),
             (233, 30, 99), (139, 195, 74), (63, 81, 181), (255, 235, 59)]
    for i, k in enumerate(used):
        u0, v0 = TILES[k]
        t = tints[i % len(tints)]
        # outline only -- a translucent fill here just muddies the art we are
        # trying to show; the colour swatch lives in the legend below instead.
        od.rectangle([u0 * scale, v0 * scale, (u0 + TS) * scale - 1, (v0 + TS) * scale - 1],
                     outline=(t[0], t[1], t[2], 235), width=3)
    img.alpha_composite(ov)
    f = GP.get_font(13)
    d = ImageDraw.Draw(img)
    for i, k in enumerate(used):
        u0, v0 = TILES[k]
        d.rectangle([u0 * scale + 3, v0 * scale + 3, u0 * scale + 46, v0 * scale + 19],
                    fill=(0, 0, 0, 235))
        d.text((u0 * scale + 6, v0 * scale + 5), k, fill=(255, 255, 255, 255), font=f)
    pad = 26 + len(used) * 16 + 44
    tail = ("tinted box = tile position on the 64x64 atlas; white frame = tile bounds.",
            "1 texel = 1 model pixel. Glass tile core is alpha=0 (see-through).")
    tw = max([f.getlength(s) for s in tail] +
             [f.getlength("%-8s %-34s 16x16 @(%d,%d)" % (k, TILE_NAME.get(k, ""), *TILES[k]))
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
        td.text((32, y + 1), "%-8s %-34s 16x16 @(%d,%d)"
                % (k, TILE_NAME.get(k, ""), u0, v0), fill=(228, 228, 228, 255), font=f)
        y += 16
    y += 6
    for s in tail:
        td.text((10, y), s, fill=(178, 178, 178, 255), font=f); y += 17
    return out
