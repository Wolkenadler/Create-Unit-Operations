# -*- coding: utf-8 -*-
"""litho_lib.py -- Lithography machine DEDICATED STRUCTURAL PARTS.

This file is DATA ONLY: one shared family atlas (64x64, 16 tiles of 16x16),
geometry for each part, and exporters to .bbmodel / MC block.json.

ASCII-only on purpose: on Windows some python builds read .py as GBK and a
stray non-ASCII byte inside the source would raise SyntaxError. All Chinese
labels live in litho_texts.json and are read with encoding='utf-8'.

Coordinate / UV contract (same as pool_lib):
  * element coords live in one block cell, [0,16]^3 (BlockElement allows
    [-16,32]; we stay inside one cell so parts stack cleanly).
  * face uv rects are written in ATLAS pixel space (0..64). The MC model
    writer divides by 16/ATLAS to land back in the 0..16 space that
    FaceBakery expects; the .bbmodel keeps atlas space + resolution 64x64
    (Blockbench re-divides on export). Never divide twice.
"""

import os
import sys
import io
import json
import base64
import uuid as _uuid

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_pools as GP       # 1970s palette + font (unchanged, reused)
import pool_lib as PL        # resolve_faces / build_mc_model / build_bbmodel

ATLAS = 64
TS = 16
ATLAS_NS = "unit_operations"
ATLAS_FILE = "lithography_parts"
ATLAS_REF = ATLAS_NS + ":block/" + ATLAS_FILE

LIFT = 0.04                  # micro sink/overlap so meeting faces cull cleanly

# ------------------------------------------------------------------ tile map
# 16 tiles of 16x16 packed in the 64x64 family atlas.
TILES = {
    "CASE_S": (0, 0),   "CASE_T": (16, 0),  "CHAR": (32, 0),   "CHROME": (48, 0),
    "STEEL": (0, 16),   "PANEL": (16, 16),  "LOUVER": (32, 16), "GLASS": (48, 16),
    "WAFER": (0, 32),   "CHUCK": (16, 32),  "MASK": (32, 32),  "UV": (48, 32),
    "UVTOP": (0, 48),   "TERM": (16, 48),   "ORANGE": (32, 48), "DARK": (48, 48),
}
TILE_ORDER = ["CASE_S", "CASE_T", "CHAR", "CHROME", "STEEL", "PANEL",
              "LOUVER", "GLASS", "WAFER", "CHUCK", "MASK", "UV",
              "UVTOP", "TERM", "ORANGE", "DARK"]

# ------------------------------------------------------------------ palette
# Every value is taken from the "pool generation" warm set (gen_pools.S1):
# cream enamel body / warm-charcoal structure / low-saturation burnt orange.
# The only cool notes are the physical exceptions: chrome trim, glass, the
# silicon wafer and the UV glow. RAL-2004 #E75B12 is NEVER used.
PAL = {
    "H": (242, 238, 227, 255),   # cream highlight  #F2EEE3
    "B": (230, 225, 211, 255),   # cream body       #E6E1D3
    "M": (213, 207, 190, 255),   # cream mid        #D5CFBE
    "L": (189, 182, 163, 255),   # cream low        #BDB6A3
    "D": (162, 154, 134, 255),   # cream deep       #A29A86
    "j": (92, 86, 76, 255),      # charcoal light   (4th step, keeps the
                                 #   charcoal ramp 4-wide -> "colour-step
                                 #   continuity", not a 3-tone flat)
    "q": (74, 69, 62, 255),      # charcoal hi      #4A453E
    "Q": (58, 54, 49, 255),      # charcoal         #3A3631
    "Z": (38, 35, 31, 255),      # charcoal deep    #26231F
    "a": (196, 96, 42, 255),     # burnt orange     #C4602A
    "A": (150, 72, 30, 255),     # burnt orange low #96481E
    "y": (194, 155, 60, 255),    # mustard          #C29B3C
    "r": (163, 59, 42, 255),     # safety red 1px   #A33B2A
    "S": (216, 210, 194, 255),   # warm steel hi    #D8D2C2
    "s": (168, 162, 146, 255),   # warm steel       #A8A292
    "t": (124, 119, 104, 255),   # warm steel low   #7C7768
    "z": (96, 91, 78, 255),      # warm steel deep  (4th step)
    "c": (242, 244, 245, 255),   # chrome hi        #F2F4F5
    "C": (200, 204, 206, 255),   # chrome           #C8CCCE
    "K": (176, 182, 186, 255),   # chrome mid       (4th step)
    "k": (150, 156, 160, 255),   # chrome low
    "g": (152, 176, 180, 210),   # glass
    "i": (198, 218, 220, 230),   # glass highlight
    "e": (172, 194, 197, 215),   # glass mid
    "l": (118, 142, 148, 210),   # glass dark
    "w": (154, 162, 176, 255),   # wafer hi
    "W": (110, 118, 132, 255),   # wafer
    "v": (78, 84, 96, 255),      # wafer low
    "m": (232, 226, 208, 255),   # quartz mask hi
    "n": (206, 198, 178, 255),   # quartz mask
    "o": (168, 160, 142, 255),   # quartz mask low
    "u": (232, 240, 255, 255),   # UV core hi       #E8F0FF
    "T": (206, 219, 242, 255),   # UV core mid      (4th step)
    "U": (185, 201, 232, 255),   # UV core          #B9C9E8
    "V": (139, 158, 196, 255),   # UV core low
    "G": (201, 162, 74, 255),    # brass
    "f": (228, 199, 124, 255),   # brass hi
    "b": (150, 116, 44, 255),    # brass low
}

# ------------------------------------------------------------------ brush
def _p(im, key):
    u0, v0 = TILES[key]
    return lambda x, y, c: im.putpixel((u0 + int(x), v0 + int(y)), c)


def paint_rows(im, key, rows):
    p = _p(im, key)
    for y, row in enumerate(rows):
        assert len(row) == 16, (key, y, len(row), row)
        for x, ch in enumerate(row):
            p(x, y, PAL[ch])


def dash(im, key, y, x0, x1, ch, n=4, seed=0):
    """Deterministic 2-px horizontal dashes = brushed-metal streaks.

    Two adjacent px = neither is isolated, so the isolated-pixel budget is
    untouched. Never random speckle (that is the project's 'AI look')."""
    p = _p(im, key)
    span = max(1, x1 - x0 - 1)
    for i in range(n):
        x = x0 + ((seed * 7 + i * 5) % span)
        p(x, y, PAL[ch])
        p(x + 1, y, PAL[ch])


# ------------------------------------------------------------------ painters
def paint_CASE_S(im):
    # 2026-11-22 清洗：第 0 行整行 H(#F2EEE3) 是比本体更白的顶边，
    # 在方块顶面读成一条白边 ⇒ 改回本体 B；同时去掉第 2 行两颗粒铆钉。
    paint_rows(im, "CASE_S", [
        "BBBBBBBBBBBBBBBB",  # 0 body (was a near-white highlight row)
        "BBBBBBBBBBBBBBBB",  # 1
        "BBBBBBBBBBBBBBBB",  # 2 (rivets removed)
        "BBBBBBBBBBBBBBBB",  # 3
        "MMMMMMMMMMMMMMMM",  # 4 seam
        "BBBBBBBBBBBBBBBB",  # 5
        "BBBBBBBBBBBBBBBB",  # 6
        "BBBaayyyyyyaaBBB",  # 7 data plate (small accent)
        "BBBBBBBBBBBBBBBB",  # 8
        "MMMMMMMMMMMMMMMM",  # 9 seam
        "BBBBBBBBBBBBBBBB",  # 10
        "BBBBBBBBBBBBBBBB",  # 11
        "LLLLLLLLLLLLLLLL",  # 12
        "LDDDDDDDDDDDDDDL",  # 13
        "DDDDDDDDDDDDDDDD",  # 14
        "ZZZZZZZZZZZZZZZZ",  # 15
    ])
    dash(im, "CASE_S", 5, 2, 14, "M", 3, 1)
    dash(im, "CASE_S", 6, 2, 14, "M", 2, 4)
    dash(im, "CASE_S", 10, 2, 14, "M", 3, 2)
    dash(im, "CASE_S", 11, 2, 14, "L", 2, 6)


def paint_CASE_T(im):
    # 2026-11-22 清洗：第 0 行与左列整条 H(#F2EEE3) 都是比本体更白的边线，
    # 顶面会读成白框 ⇒ 全部改回本体 B；只留右/下边 L 作低一档的收边。
    paint_rows(im, "CASE_T", [
        "BBBBBBBBBBBBBBBB",  # 0
        "BBBBBBBBBBBBBBBL",  # 1
        "BBBBBBBBBBBBBBBL",  # 2
        "BBBMMMMMMMMMMBBL",  # 3 service hatch frame
        "BBBMBBBBBBBBMBBL",  # 4
        "BBBMBBBBBBBBMBBL",  # 5
        "BBBMBBBBBBBBMBBL",  # 6
        "BBBMBBByyBBBMBBL",  # 7 hatch catch
        "BBBMBBByyBBBMBBL",  # 8
        "BBBMBBBBBBBBMBBL",  # 9
        "BBBMBBBBBBBBMBBL",  # 10
        "BBBMBBBBBBBBMBBL",  # 11
        "BBBMMMMMMMMMMBBL",  # 12
        "BBBBBBBBBBBBBBBL",  # 13
        "BBBBBBBBBBBBBBBL",  # 14
        "LLLLLLLLLLLLLLLL",  # 15
    ])
    dash(im, "CASE_T", 4, 4, 12, "M", 2, 3)
    dash(im, "CASE_T", 10, 4, 12, "M", 2, 5)


def paint_CHAR(im):
    # 2026-11-22 清洗：删掉四组 2x2 深色点阵。它们不是「亮点」，但在梁/柱/
    # 基座上按 16x16 平铺后就是零散铆钉点，设计语言明确不要。保留
    # 顶部 1px 受光棱(j) 与底部 4 行深色收底(Z)，读作一整块炭黑钢件。
    paint_rows(im, "CHAR", [
        "jjjjjjjjjjjjjjjj",
        "qqqqqqqqqqqqqqqq",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
    ])


def paint_CHROME(im):
    # Uniform mid-tone so that any crop (thin trim, thick barrel) reads the
    # same; the highlight lives in short dashes, never a whole bright row.
    paint_rows(im, "CHROME", [
        "CCCCCCCCCCCCCCCC",
        "KKKKKKKKKKKKKKKK",
        "kkkkkkkkkkkkkkkk",
        "CCCCCCCCCCCCCCCC",
        "CCCCCCCCCCCCCCCC",
        "KKKKKKKKKKKKKKKK",
        "kkkkkkkkkkkkkkkk",
        "CCCCCCCCCCCCCCCC",
        "CCCCCCCCCCCCCCCC",
        "KKKKKKKKKKKKKKKK",
        "kkkkkkkkkkkkkkkk",
        "CCCCCCCCCCCCCCCC",
        "CCCCCCCCCCCCCCCC",
        "KKKKKKKKKKKKKKKK",
        "kkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkk",
    ])
    # 2026-11-22 清洗：删掉 6 行 #F2F4F5(c) 短高光。镜筒是圆柱面，这些
    # 近白小段在等轴测里读成白点/白线；铬本色 C/K/k 三档已够读。



def paint_STEEL(im):
    paint_rows(im, "STEEL", [
        "ssssssssssssssss",
        "ssssssssssssssss",
        "zzzzzzzzzzzzzzzz",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "ssssssssssssssss",
        "zzzzzzzzzzzzzzzz",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "ssssssssssssssss",
        "ssssssssssssssss",
        "zzzzzzzzzzzzzzzz",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "ssssssssssssssss",
        "zzzzzzzzzzzzzzzz",
    ])
    for y in (0, 3, 7, 9, 13):
        dash(im, "STEEL", y, 1, 15, "S", 3, y)


def paint_PANEL(im):
    """1970s instrument front: warm charcoal, two cream-faced gauges,
    three toggle switches, one single-pixel safety red lamp."""
    paint_rows(im, "PANEL", [
        "ZZZZZZZZZZZZZZZZ",  # 0
        "ZqqqqqqqqqqqqqqZ",  # 1
        "ZqyyyyyyyyyyyyqZ",  # 2 mustard label strip
        "ZqqqqqqqqqqqqqqZ",  # 3
        "ZZZZZZZZZZZZZZZZ",  # 4 gauge ring top
        "ZZSSSSZZZZSSSSZZ",  # 5
        "ZZSZSSZZZZSSZSZZ",  # 6 needles
        "ZZSSSSZZZZSSSSZZ",  # 7
        "ZZSSSSZZZZSSSSZZ",  # 8
        "ZZZZZZZZZZZZZZZZ",  # 9 gauge ring bottom
        "ZqqqqqqqqqqqqqqZ",  # 10
        "ZqqqqqqqqqqqqqqZ",  # 11
        "ZqqssqssqssqqqqZ",  # 12 switches
        "ZqqssqssqssqqqqZ",  # 13
        "ZqrqqqqqqqqqqqqZ",  # 14 one red pixel
        "ZZZZZZZZZZZZZZZZ",  # 15
    ])


def paint_LOUVER(im):
    # 2026-11-22 清洗：第 0 行 H(#F2EEE3) 是近白顶边 ⇒ 改 L，与第 15 行
    # 同档，读作通风栅的上下收边。
    paint_rows(im, "LOUVER", [
        "LLLLLLLLLLLLLLLL",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "ZZZZZZZZZZZZZZZZ",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "ZZZZZZZZZZZZZZZZ",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "ZZZZZZZZZZZZZZZZ",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "ZZZZZZZZZZZZZZZZ",
        "ssssssssssssssss",
        "tttttttttttttttt",
        "LLLLLLLLLLLLLLLL",
    ])


def paint_GLASS(im):
    # 2026-11-22 清洗：删掉左上 4 步对角高光(i)。它是纯装饰，顶/侧面 UV
    # 一拉就读成白斜线；玻璃只留顶部受光带(i/e) 与暗底(l)。
    paint_rows(im, "GLASS", [
        "iiiiiiiiiiiiiiii",
        "eeeeeeeeeeeeeeee",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "gggggggggggggggg",
        "eeeeeeeeeeeeeeee",
        "llllllllllllllll",
    ])


def paint_WAFER(im):
    paint_rows(im, "WAFER", [
        "vvvvvvvvvvvvvvvv",
        "vWWWWWWWWWWWWWWv",
        "VWWwwwwwwwwwwWWV",
        "VWwwwwwwwwwwwwWV",
        "VWwwwwwwwwwwwwWV",
        "VWwwwwwWWwwwwwWV",
        "VWwwwwWWWWwwwwWV",
        "VWwwwWWWWWWwwwWV",
        "VWwwwwWWWWwwwwWV",
        "VWwwwwwWWwwwwwWV",
        "VWwwwwwwwwwwwwWV",
        "VWwwwwwwwwwwwwWV",
        "VWWwwwwwwwwwwWWV",
        "VWWWWWWWWWWWWWWV",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
    ])


def paint_CHUCK(im):
    paint_rows(im, "CHUCK", [
        "ZZZZZZZZZZZZZZZZ",
        "ZaaaaaaaaaaaaaaZ",
        "ZQQQQQQQQQQQQQQZ",
        "ZQQQQQQQQQQQQQQZ",
        "ZQQqqqqqqqqqqQQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQQqqqqqqqqqqQQZ",
        "ZQQQQQQQQQQQQQQZ",
        "ZQQQQQQQQQQQQQQZ",
        "ZaaaaaaaaaaaaaaZ",
        "ZZZZZZZZZZZZZZZZ",
    ])


def paint_MASK(im):
    """Quartz reticle with a chrome die pattern -- the one tile that is
    literally what a photomask looks like from above."""
    paint_rows(im, "MASK", [
        "oooooooooooooooo",
        "ommmmmmmmmmmmmmo",
        "ommmmmmmmmmmmmmo",
        "omZZmmZZmmZZmmmo",
        "omZZmmZZmmZZmmmo",
        "ommmmmmmmmmmmmmo",
        "ommZZmmZZmmZZmmo",
        "ommZZmmZZmmZZmmo",
        "ommmmmmmmmmmmmmo",
        "omZZmmZZmmZZmmmo",
        "omZZmmZZmmZZmmmo",
        "ommmmmmmmmmmmmmo",
        "ommZZmmZZmmZZmmo",
        "ommZZmmZZmmZZmmo",
        "ommmmmmmmmmmmmmo",
        "nnnnnnnnnnnnnnnn",
    ])


def paint_UV(im):
    paint_rows(im, "UV", [
        "uuuuuuuuuuuuuuuu",
        "uTTTTTTTTTTTTTTu",
        "uUUUUUUUUUUUUUUu",
        "uUUUUUUUUUUUUUUu",
        "uUUuuuuuuuuuuUUu",
        "uUuuuuuuuuuuuuUu",
        "uUuuuuuuuuuuuuUu",
        "uUuuuUUUUUUuuuUu",
        "uUuuuUUUUUUuuuUu",
        "uUuuuuuuuuuuuuUu",
        "uUuuuuuuuuuuuuUu",
        "uUUuuuuuuuuuuUUu",
        "uUUUUUUUUUUUUUUu",
        "uUUUUUUUUUUUUUUu",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
    ])


def paint_UVTOP(im):
    """Top of the source chamber: a charcoal cap with a recessed glowing
    lamp array -- keeps the emissive face from reading as a white blob."""
    paint_rows(im, "UVTOP", [
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZuuuuuuuuuuuuZZ",
        "ZZuUUUUUUUUUUuZZ",
        "ZZuUZZZZZZZZUuZZ",
        "ZZuUZuuuuuuZUuZZ",
        "ZZuUZuuuuuuZUuZZ",
        "ZZuUZuuuuuuZUuZZ",
        "ZZuUZuuuuuuZUuZZ",
        "ZZuUZZZZZZZZUuZZ",
        "ZZuUUUUUUUUUUuZZ",
        "ZZuuuuuuuuuuuuZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
    ])


def paint_TERM(im):
    paint_rows(im, "TERM", [
        "ZZZZZZZZZZZZZZZZ",
        "ZQQQQQQQQQQQQQQZ",
        "ZQaaaaaaaaaaaaQZ",
        "ZQQQQQQQQQQQQQQZ",
        "ZQqffqffqffqqqQZ",
        "ZQqGGqGGqGGqqqQZ",
        "ZQqbbqbbqbbqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqffqffqffqqqQZ",
        "ZQqGGqGGqGGqqqQZ",
        "ZQqbbqbbqbbqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQqqqqqqqqqqqqQZ",
        "ZQQQQQQQQQQQQQQZ",
        "ZZZZZZZZZZZZZZZZ",
    ])


def paint_ORANGE(im):
    paint_rows(im, "ORANGE", [
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "AAAAAAAAAAAAAAAA",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "aaaaaaaaaaaaaaaa",
        "AAAAAAAAAAAAAAAA",
        "AAAAAAAAAAAAAAAA",
    ])


def paint_DARK(im):
    paint_rows(im, "DARK", [
        "QQQQQQQQQQQQQQQQ",
        "qqqqqqqqqqqqqqqq",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "QQQQQQQQQQQQQQQQ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
        "ZZZZZZZZZZZZZZZZ",
    ])


PAINTERS = {
    "CASE_S": paint_CASE_S, "CASE_T": paint_CASE_T, "CHAR": paint_CHAR,
    "CHROME": paint_CHROME, "STEEL": paint_STEEL, "PANEL": paint_PANEL,
    "LOUVER": paint_LOUVER, "GLASS": paint_GLASS, "WAFER": paint_WAFER,
    "CHUCK": paint_CHUCK, "MASK": paint_MASK, "UV": paint_UV,
    "UVTOP": paint_UVTOP, "TERM": paint_TERM, "ORANGE": paint_ORANGE,
    "DARK": paint_DARK,
}


def build_atlas():
    im = Image.new("RGBA", (ATLAS, ATLAS), (26, 24, 22, 255))
    for k in TILE_ORDER:
        PAINTERS[k](im)
    return im


# --------------------------------------------------------------- geometry
def _f(tile, rect):
    """tile-local rect (0..16) -> atlas-absolute (tile, rect, rotation)."""
    u0, v0 = TILES[tile]
    return (tile, (u0 + rect[0], v0 + rect[1], u0 + rect[2], v0 + rect[3]), 0)


def _faces(frm, to, side, top=None, bot=None, fulluv=False,
           north=None, south=None, west=None, east=None):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0

    def c(tile, w, h):
        if fulluv:
            return _f(tile, (0, 0, 16, 16))
        return _f(tile, (0, 0, min(w, 16), min(h, 16)))

    return {
        "north": c(north or side, dx, dy),
        "south": c(south or side, dx, dy),
        "west":  c(west or side, dz, dy),
        "east":  c(east or side, dz, dy),
        "up":    c(top or side, dx, dz),
        "down":  c(bot or side, dx, dz),
    }


def box(name, group, frm, to, side, top=None, bot=None, fulluv=False,
        north=None, south=None, west=None, east=None):
    return dict(name=name, group=group, frm=tuple(frm), to=tuple(to),
                faces=_faces(frm, to, side, top, bot, fulluv,
                             north, south, west, east))


def _e(e):
    """Small epsilon helper for exact face overlap."""
    return e


# ── 2026-12-28 去穿模：保并集的精确盒拆分 + 子面 UV 线性映射 ──────────────────
#   check_model_solid.py 要求同一模型内 element 两两不重叠（或小件 ≥90% 嵌入），
#   且同向共面零容差。下面这组 helper 把重叠盒按「保留盒优先、其余逐块减去已保留盒」
#   拆成互不重叠的子盒；子盒的面只保留原盒外边界上的面，UV 按原面四角双线性取子矩形
#   ⇒ 几何并集与贴图取样都逐点不变（观感不变，只是把嵌入式重叠消掉）。
_L_FACE_AXIS = {"north": (2, "lo"), "south": (2, "hi"), "west": (0, "lo"),
                "east": (0, "hi"), "down": (1, "lo"), "up": (1, "hi")}


def _l_face_corners(frm, to, face):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "north":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
    if face == "south":
        return [(x1, y1, z1), (x0, y1, z1), (x0, y0, z1), (x1, y0, z1)]
    if face == "west":
        return [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)]
    if face == "east":
        return [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)]
    if face == "up":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    return [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]


def _l_sub_box(a, b):
    ax0, ay0, az0 = a[0]
    ax1, ay1, az1 = a[1]
    bx0, by0, bz0 = b[0]
    bx1, by1, bz1 = b[1]
    ix0, iy0, iz0 = max(ax0, bx0), max(ay0, by0), max(az0, bz0)
    ix1, iy1, iz1 = min(ax1, bx1), min(ay1, by1), min(az1, bz1)
    if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
        return [a]
    out = []
    if ax0 < ix0:
        out.append(((ax0, ay0, az0), (ix0, ay1, az1)))
    if ix1 < ax1:
        out.append(((ix1, ay0, az0), (ax1, ay1, az1)))
    if ay0 < iy0:
        out.append(((ix0, ay0, az0), (ix1, iy0, az1)))
    if iy1 < ay1:
        out.append(((ix0, iy1, az0), (ix1, ay1, az1)))
    if az0 < iz0:
        out.append(((ix0, iy0, az0), (ix1, iy1, iz0)))
    if iz1 < az1:
        out.append(((ix0, iy0, iz1), (ix1, iy1, az1)))
    return out


def _l_map_face(frm, to, face, spec, sfrm, sto):
    tile, rect, rot = spec
    assert not rot, "litho 面不带 rotation（若将来加了 rotation 需扩这里）"
    u1, v1, u2, v2 = rect
    oc = _l_face_corners(frm, to, face)
    tl, tr, _, bl = oc
    e1 = [tr[i] - tl[i] for i in range(3)]
    e2 = [bl[i] - tl[i] for i in range(3)]
    ax1 = [i for i in range(3) if abs(e1[i]) > 1e-12][0]
    ax2 = [i for i in range(3) if abs(e2[i]) > 1e-12][0]
    nc = _l_face_corners(sfrm, sto, face)
    us, vs = [], []
    for p in nc:
        s = (p[ax1] - tl[ax1]) / e1[ax1]
        t = (p[ax2] - tl[ax2]) / e2[ax2]
        us.append(u1 + s * (u2 - u1))
        vs.append(v1 + t * (v2 - v1))
    return (tile, (round(min(us), 4), round(min(vs), 4),
                   round(max(us), 4), round(max(vs), 4)), 0)


def _l_split(e, pieces):
    out = []
    of, ot = e["frm"], e["to"]
    for pi, (frm, to) in enumerate(pieces):
        faces = {}
        for face, spec in e["faces"].items():
            ax, which = _L_FACE_AXIS[face]
            po = of[ax] if which == "lo" else ot[ax]
            pn = frm[ax] if which == "lo" else to[ax]
            if abs(pn - po) > 1e-9:
                continue
            faces[face] = _l_map_face(of, ot, face, spec, frm, to)
        if not faces:
            continue
        d = dict(e)
        d["frm"] = tuple(frm)
        d["to"] = tuple(to)
        d["faces"] = faces
        d["name"] = "%s_%d" % (e["name"], pi)
        out.append(d)
    return out


def disjoint_boxes(els, protect=lambda e: False):
    """保并集拆分：返回两两不重叠的 element 列表（保护件原样不动）。"""
    prot = [e for e in els if protect(e)]
    rest = [e for e in els if not protect(e)]

    def bvol(e):
        f, t = e["frm"], e["to"]
        return (t[0] - f[0]) * (t[1] - f[1]) * (t[2] - f[2])

    order = sorted(range(len(rest)), key=lambda i: (-bvol(rest[i]), i))
    kept = [((e["frm"][0], e["frm"][1], e["frm"][2]),
             (e["to"][0], e["to"][1], e["to"][2])) for e in prot]
    out = list(prot)
    for i in order:
        e = rest[i]
        box = ((e["frm"][0], e["frm"][1], e["frm"][2]),
               (e["to"][0], e["to"][1], e["to"][2]))
        pieces = [box]
        for k in kept:
            nxt = []
            for p in pieces:
                nxt.extend(_l_sub_box(p, k))
            pieces = nxt
            if not pieces:
                break
        kept.extend(pieces)
        if pieces == [box]:
            out.append(e)
        elif pieces:
            out.extend(_l_split(e, pieces))
    return out


# ------------------------------------------------------------- the 12 parts
def piece_casing():
    """Body wall panel: cream enamel cabinet plate, dark underside."""
    return [box("casing", "body", (0, 0, 0), (16, 16, 16), "CASE_S",
                top="CASE_T", bot="DARK", fulluv=True)]


def piece_plinth():
    """Machinery plinth: charcoal base block standing on 4 steel feet."""
    e = [box("plinth", "base", (0, 2.0, 0), (16, 16, 16), "CHAR",
             top="CHAR", bot="DARK", fulluv=True)]
    for i, (a, b) in enumerate(((0, 0), (13, 0), (0, 13), (13, 13))):
        e.append(box("foot%d" % i, "feet", (a, 0, b), (a + 3, 2.0, b + 3),
                     "STEEL", top="STEEL", bot="STEEL"))
    return e


def piece_frame_post():
    """Vertical structural post: charcoal pier with 4 chrome corner ribs."""
    e = [box("post", "frame", (2, 0, 2), (14, 16, 14), "CHAR",
             top="STEEL", bot="DARK", fulluv=True)]
    for i, (a, b) in enumerate(((0, 0), (14, 0), (0, 14), (14, 14))):
        e.append(box("rib%d" % i, "frame", (a, 0, b), (a + 2, 16, b + 2),
                     "STEEL", top="STEEL", bot="STEEL"))
    return e


def piece_frame_beam():
    """Horizontal structural beam: warm-charcoal body with one steel line
    and a 1px burnt orange safety stripe -- structural, not a silver bar."""
    return [
        box("flange_b", "beam", (0, 0, 0), (16, 2.5, 16), "CHAR",
            top="CHAR", bot="DARK", fulluv=True),
        box("stripe", "beam", (0, 2.5, 0), (16, 3.5, 16), "ORANGE",
            top="ORANGE", bot="ORANGE", fulluv=True),
        box("web", "beam", (0, 3.5, 0), (16, 12.5, 16), "CHAR",
            top="CHAR", bot="CHAR", fulluv=True),
        box("line", "beam", (0, 12.5, 0), (16, 13.5, 16), "STEEL",
            top="STEEL", bot="STEEL", fulluv=True),
        box("flange_t", "beam", (0, 13.5, 0), (16, 16, 16), "CHAR",
            top="CHAR", bot="CHAR", fulluv=True),
    ]


def _oct(name, group, r, y0, y1, side, top=None, bot=None):
    """Pixel octagon disc: horizontal body + two disjoint z arms (same union as
    the old crossing pair, but no overlapping volume / coplanar faces)."""
    a = 8 - r
    b = 8 - r * 0.62
    e = []
    e.append(box(name + "_x", group, (a, y0, b), (16 - a, y1, 16 - b),
                 side, top=top, bot=bot))
    z_el = box(name + "_z", group, (b, y0, a), (16 - b, y1, 16 - a),
               side, top=top, bot=bot)
    z_el["faces"] = {k: v for k, v in z_el["faces"].items()}
    e.extend(_l_split(z_el, [((b, y0, a), (16 - b, y1, b)),
                             ((b, y0, 16 - b), (16 - b, y1, 16 - a))]))
    return e


def piece_wafer_stage():
    """Wafer stage: charcoal chuck on an orange ring, silicon wafer on top."""
    e = []
    e += _oct("chuck", "stage", 7.0, 0.0, 7.0, "CHUCK", top="STEEL", bot="DARK")
    e += _oct("platen", "stage", 5.6, 7.0, 9.0, "STEEL", top="STEEL", bot="STEEL")
    e += _oct("wafer", "wafer", 5.0, 9.0, 10.0, "WAFER", top="WAFER", bot="WAFER")
    return e


def piece_lens_barrel():
    """Projection objective: the vertical chrome barrel on the optical axis.
    Stacked per layer (this piece fills one cell of the column)."""
    e = []
    e += _oct("barrel", "optic", 6.3, 0, 16, "CHROME", top="CHROME", bot="CHROME")
    e += _oct("collar_lo", "optic", 6.9, 3.0, 4.2, "STEEL", top="STEEL", bot="STEEL")
    e += _oct("collar_hi", "optic", 6.9, 11.8, 13.0, "STEEL", top="STEEL", bot="STEEL")
    e += _oct("hood", "optic", 6.7, 15.0, 16, "CHROME", top="CHROME", bot="CHROME")
    return disjoint_boxes(e, protect=lambda el: el["name"].startswith("barrel"))


def piece_control_panel():
    """Main cabinet = the controller block. Front face is the operator
    interface: gauges, toggles, brass nameplate, FE terminal strip."""
    e = [box("cabinet", "cab", (0, 0, 0), (16, 16, 16), "CASE_S",
             top="CASE_T", bot="DARK", fulluv=True)]
    e.append(box("panel", "panel", (1.5, 4.0, -1.0), (14.5, 13.0, 0.0),
                 "PANEL", fulluv=True))
    e.append(box("lever", "panel", (11.6, 5.0, -1.05), (12.4, 9.0, -0.2), "CHROME"))
    e.append(box("knob", "panel", (11.3, 9.0, -1.05), (12.7, 10.2, -0.1), "ORANGE",
                 top="ORANGE", bot="ORANGE"))
    e.append(box("plate", "panel", (3.0, 13.4, -1.0), (13.0, 14.8, -0.2), "TERM",
                 fulluv=True))
    e.append(box("term", "fe", (10.0, 1.0, -0.8), (15.5, 3.0, -0.1), "TERM",
                 fulluv=True))
    e.append(box("foot", "fe", (0.0, 0.0, -0.8), (5.5, 2.0, -0.1), "TERM",
                 fulluv=True))
    return e


def piece_reticle_stage():
    """Reticle stage: 4-fold symmetric stage with a quartz mask clamped in."""
    e = [box("plate", "body", (1, 0, 1), (15, 4.0, 15), "CHAR",
             top="STEEL", bot="DARK", fulluv=True)]
    for i, (a, b) in enumerate(((1, 1), (12, 1), (1, 12), (12, 12))):
        e.append(box("clamp%d" % i, "clamp", (a, 4.0, b), (a + 3, 9.0, b + 3),
                     "STEEL", top="ORANGE", bot="STEEL"))
    e.append(box("mask", "mask", (4.2, 4.5, 4.2), (11.8, 7.5, 11.8), "MASK",
                 top="MASK", bot="MASK", fulluv=True))
    return e


def piece_source_chamber():
    """UV source chamber: open cage with a glowing cold-violet core, capped
    by an emissive tile (block-level light is a later concern, not this round)."""
    e = [box("base", "body", (1, 0, 1), (15, 3.0, 15), "CHAR",
             top="STEEL", bot="DARK", fulluv=True)]
    e.append(box("core", "core", (4, 3.0, 4), (12, 13.0, 12), "UV",
                 top="UV", bot="UV", fulluv=True))
    for i, (a, b) in enumerate(((1, 1), (12, 1), (1, 12), (12, 12))):
        e.append(box("post%d" % i, "cage", (a, 3.0, b), (a + 3, 13.0, b + 3),
                     "CHAR", top="CHROME", bot="DARK"))
    e.append(box("cap", "body", (1, 13.0, 1), (15, 16, 15), "CHAR",
                 top="UVTOP", bot="STEEL", fulluv=True))
    return e


def piece_viewport():
    """Observation window: charcoal frame + a thin glass pane. Built to face
    a +-Z wall (front/back); the pane deliberately sits mid-cell."""
    e = [box("rail_b", "frame", (0, 0, 0), (16, 2.0, 16), "CHAR",
             top="STEEL", bot="DARK")]
    e.append(box("rail_t", "frame", (0, 14.0, 0), (16, 16, 16), "CHAR",
                 top="STEEL", bot="CHAR"))
    e.append(box("post_w", "frame", (0, 2.0, 0), (2.0, 14.0, 16), "CHAR"))
    e.append(box("post_e", "frame", (14.0, 2.0, 0), (16, 14.0, 16), "CHAR"))
    e.append(box("pane", "glass", (2.0, 2.0, 7.3), (14.0, 14.0, 8.7), "GLASS",
                 top="GLASS", bot="GLASS", fulluv=True))
    e.append(box("tag", "frame", (2.0, 0.0, -0.6), (6.0, 1.6, 0.0), "ORANGE"))
    return e


def piece_vent_panel():
    """Ventilation panel: warm steel louvres over a charcoal case back."""
    return [box("vent", "body", (0, 0, 0), (16, 16, 16), "LOUVER",
                top="CHAR", bot="DARK", fulluv=True)]


def piece_fe_port():
    """FE / utility interface block: charcoal junction with brass terminals
    on all four sides (small, attached, split -- per the art rules)."""
    e = [box("jbox", "body", (0, 0, 0), (16, 16, 16), "CHAR",
             top="STEEL", bot="DARK", fulluv=True)]
    studs = (
        ("n", (4.0, 5.0, -1.2), (6.4, 8.0, 0.0)),
        ("n2", (9.6, 5.0, -1.2), (12.0, 8.0, 0.0)),
        ("s", (4.0, 5.0, 16.0), (6.4, 8.0, 17.2)),
        ("s2", (9.6, 5.0, 16.0), (12.0, 8.0, 17.2)),
        ("w", (-1.2, 5.0, 4.0), (0.0, 8.0, 6.4)),
        ("w2", (-1.2, 5.0, 9.6), (0.0, 8.0, 12.0)),
        ("e", (16.0, 5.0, 4.0), (17.2, 8.0, 6.4)),
        ("e2", (16.0, 5.0, 9.6), (17.2, 8.0, 12.0)),
    )
    for name, frm, to in studs:
        e.append(box("stud_" + name, "term", frm, to, "TERM",
                     top="TERM", bot="TERM"))
    e.append(box("tag", "term", (3.0, 1.0, -0.8), (8.0, 3.0, 0.0), "ORANGE",
                 fulluv=True))
    return e


PART_ORDER = ["casing", "plinth", "frame_post", "frame_beam",
              "wafer_stage", "lens_barrel", "control_panel", "reticle_stage",
              "source_chamber", "viewport", "vent_panel", "fe_port"]

BUILDERS = {
    "casing": piece_casing,
    "plinth": piece_plinth,
    "frame_post": piece_frame_post,
    "frame_beam": piece_frame_beam,
    "wafer_stage": piece_wafer_stage,
    "lens_barrel": piece_lens_barrel,
    "control_panel": piece_control_panel,
    "reticle_stage": piece_reticle_stage,
    "source_chamber": piece_source_chamber,
    "viewport": piece_viewport,
    "vent_panel": piece_vent_panel,
    "fe_port": piece_fe_port,
}

# group name -> Blockbench colour index (fixed, deterministic)
GROUP_COLOR = {
    "body": 0, "feet": 1, "frame": 2, "beam": 3, "stage": 4, "wafer": 5,
    "optic": 6, "cab": 7, "panel": 0, "fe": 1, "clamp": 2, "mask": 3,
    "core": 4, "cage": 5, "glass": 6, "term": 7,
}


def build_part(key):
    """Return a fresh element list with uuid/group/color filled in."""
    els = BUILDERS[key]()
    for e in els:
        e["uuid"] = str(_uuid.uuid4())
        e["group"] = e.get("group", "body")
        e["color"] = GROUP_COLOR.get(e["group"], 0)
    return els


def groups_of(key, els):
    """[(group_name, color, els)] in first-appearance order."""
    out = []
    for e in els:
        g = e["group"]
        if g not in [o[0] for o in out]:
            out.append((g, GROUP_COLOR.get(g, 0), els))
    return out


# ------------------------------------------------------------------ metrics
def tile_metrics(atlas):
    """Per-tile (i.e. per 'material texture') colour count + isolated-pixel
    rate. This is the metric the Create benchmark was measured with."""
    from collections import Counter
    px = atlas.load()
    out = {}
    for k in TILE_ORDER:
        u0, v0 = TILES[k]
        tot = iso = 0
        cols = Counter()
        for y in range(v0, v0 + TS):
            for x in range(u0, u0 + TS):
                r, g, b, a = px[x, y]
                if a < 128:
                    continue
                tot += 1
                cols[(r, g, b)] += 1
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
        out[k] = dict(opaque=tot, unique=len(cols),
                      iso=round(iso / tot, 4) if tot else 0.0)
    return out


def hex_of(s):
    return GP.H(s)


def used_tiles(els):
    """tile keys actually sampled by an element list (renderer texture set)."""
    used = set()
    for e in els:
        for spec in (e.get("visible") or e["faces"]).values():
            used.add(spec[0])
    return sorted(used)
