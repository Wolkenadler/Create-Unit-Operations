# -*- coding: utf-8 -*-
"""
gas_lib.py -- Gas Collection Chamber (gas collection chamber) art library.

ASCII-only source on purpose: this project has been bitten by Python reading
.py files as GBK on Windows. All Chinese text lives in a UTF-8 data file.

Reuses the pool pipeline so the chamber stays in the same family:
  * gen_pools.make_style  -> the shared 1970s palette
  * pool_lib.resolve_faces / build_bbmodel / build_mc_model / png_bytes
  * pool_render.render    -> orthographic z-buffer 3D preview

Outputs are pure data: 64x64 atlas, geometry, bbmodel + MC block.json.
No rendering here, no registration, no build.
"""

import os
import sys
import math

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_pools as GP
import pool_lib as PL

ATLAS = 64
TS = 16

# 16 tiles on a 4x4 grid of the 64x64 atlas
TILES = {
    "BODY":    (0, 0),   "BODY_DK": (16, 0),  "PNL":  (32, 0),  "MTL":   (48, 0),
    "BRASS":   (0, 16),  "CU":      (16, 16), "GLASS": (32, 16), "GRID":  (48, 16),
    "FLG":     (0, 32),  "GAUGE":   (16, 32), "WOOD":  (32, 32), "VENT":  (48, 32),
    "RIVET":   (0, 48),  "DARK":    (16, 48), "RED":   (32, 48), "CERAMIC": (48, 48),
}
TILE_NAME = {
    "BODY": "cream enamel body panel", "BODY_DK": "cream body, shaded cast",
    "PNL": "warm charcoal instrument panel", "MTL": "steel",
    "BRASS": "brass trim", "CU": "copper",
    "GLASS": "sight glass, gas glow", "GRID": "wire mesh window",
    "FLG": "bolted flange / mouth face", "GAUGE": "analog gauge dial",
    "WOOD": "wood grip", "VENT": "louvered vent",
    "RIVET": "bolted band / rivet strip", "DARK": "recessed dark bore",
    "RED": "safety red pilot light", "CERAMIC": "ceramic insulator",
}

# ------------------------------------------------------------- palette (1970s + Create)
CREAM_HI = (242, 238, 227); CREAM = (230, 225, 211); CREAM_MID = (213, 207, 190)
CREAM_LO = (189, 182, 163); CREAM_DEEP = (162, 154, 134)
CHAR_HI = (74, 69, 62); CHAR = (58, 54, 49); CHAR_DEEP = (38, 35, 31)
ORANGE = (196, 96, 42); ORANGE_LO = (150, 72, 30)
MUSTARD = (194, 155, 60); OLIVE = (107, 115, 80); OLIVE_DEEP = (78, 84, 57)
RED = (163, 59, 42)
STEEL_HI = (216, 210, 194); STEEL = (168, 162, 146); STEEL_LO = (124, 119, 104)
STEEL_DEEP = (92, 88, 78)
BRASS_HI = (228, 199, 124); BRASS = (201, 162, 74); BRASS_LO = (150, 116, 44)
BRASS_DK = (104, 78, 28)
CU_HI = (217, 139, 92); CU = (186, 107, 61); CU_LO = (143, 75, 39); CU_DK = (97, 49, 25)
GAS_HI = (152, 208, 112); GAS = (106, 168, 76); GAS_LO = (60, 98, 46); GAS_DK = (38, 64, 32)
WOOD_HI = (178, 130, 82); WOOD = (142, 100, 62); WOOD_LO = (106, 72, 44); WOOD_DK = (76, 50, 30)
CER_HI = (243, 240, 232); CER = (219, 214, 200); CER_LO = (182, 176, 159)
CER_DK = (140, 134, 118)

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


# ------------------------------------------------------------- pixel helpers
def _orig(key):
    return TILES[key]


def _fill(im, key, x, y, w, h, c):
    u, v = TILES[key]
    for yy in range(int(h)):
        for xx in range(int(w)):
            im.putpixel((u + int(x + xx), v + int(y + yy)), c)


def _px(im, key, x, y, c):
    u, v = TILES[key]
    im.putpixel((u + int(x), v + int(y)), c)


def _rows(im, key, rows, pal):
    u, v = TILES[key]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            im.putpixel((u + x, v + y), pal[ch])


def _dither(im, key, x, y, w, h, c1, c2, level):
    """Ordered Bayer dither. level 0..16 = share of c2. Never random noise."""
    u, v = TILES[key]
    for yy in range(int(h)):
        for xx in range(int(w)):
            c = c2 if BAYER4[yy % 4][xx % 4] < level else c1
            im.putpixel((u + int(x + xx), v + int(y + yy)), c)


def _frame(im, key, x, y, w, h, c):
    for xx in range(int(w)):
        _px(im, key, x + xx, y, c)
        _px(im, key, x + xx, y + h - 1, c)
    for yy in range(int(h)):
        _px(im, key, x, y + yy, c)
        _px(im, key, x + w - 1, y + yy, c)


def _dash(im, key, x, y, w, h, c, period=4, offset=0):
    """Deterministic 2px horizontal dashes (brushed grain). No isolated pixels:
    every painted pixel has a same-colour neighbour, so it never trips the
    isolated-pixel assert in 思路-重写总纲 六."""
    u, v = TILES[key]
    for yy in range(int(h)):
        xx = 0
        while xx < w:
            if (xx + (yy % 2) * 2 + offset) % period == 0:
                im.putpixel((u + int(x + xx), v + int(y + yy)), c)
                if xx + 1 < w:
                    im.putpixel((u + int(x + xx + 1), v + int(y + yy)), c)
                xx += 2
            else:
                xx += 1


# ------------------------------------------------------------- tile painters
def paint_body(im, key, hi, base, mid, lo, deep):
    """Cream enamel cabinet panel: seams by shade steps, rivets, a tiny data plate."""
    _fill(im, key, 0, 0, TS, TS, base)
    for x in range(TS):
        _px(im, key, x, 0, hi)
        _px(im, key, x, 1, hi)
        _px(im, key, x, 3, lo)          # upper seam
        _px(im, key, x, 12, lo)         # lower seam
        _px(im, key, x, 14, deep)
        _px(im, key, x, 15, deep)
    # form: side columns a shade darker (no black outline, same family)
    for y in range(TS):
        _px(im, key, 0, y, mid)
        _px(im, key, 15, y, mid)
    _dash(im, key, 2, 5, 12, 3, hi, period=5)
    _dash(im, key, 2, 9, 12, 3, mid, period=6)
    # rivets near the four corners (2x2 so they never count as isolated pixels)
    for (rx, ry) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _fill(im, key, rx, ry, 2, 2, deep)
    # small data plate (accent kept tiny: 4x2 out of 256)
    _fill(im, key, 6, 6, 4, 2, ORANGE)
    _fill(im, key, 6, 5, 4, 1, ORANGE_LO)
    _fill(im, key, 5, 8, 2, 1, MUSTARD)


def paint_body_plain(im, key, hi, base, mid, lo, deep):
    """Cream enamel panel with no data plate -- for large curved surfaces (flask bulb)
    so the accent stays small on the cabinet fronts only."""
    _fill(im, key, 0, 0, TS, TS, base)
    for x in range(TS):
        _px(im, key, x, 0, hi)
        _px(im, key, x, 1, hi)
        _px(im, key, x, 3, lo)
        _px(im, key, x, 12, lo)
        _px(im, key, x, 14, deep)
        _px(im, key, x, 15, deep)
    for y in range(TS):
        _px(im, key, 0, y, mid)
        _px(im, key, 15, y, mid)
    _dash(im, key, 2, 5, 12, 3, hi, period=5)
    _dash(im, key, 2, 9, 12, 3, mid, period=6)


def paint_pnl(im, key):
    """Warm charcoal instrument panel. Horizontally banded so any crop reads right."""
    _fill(im, key, 0, 0, TS, TS, CHAR)
    for x in range(TS):
        _px(im, key, x, 0, CHAR_DEEP)
        _px(im, key, x, 1, CHAR_DEEP)
        _px(im, key, x, 2, ORANGE)      # thin accent rail (1px tall, low share)
        _px(im, key, x, 3, ORANGE_LO)
        _px(im, key, x, 6, CHAR_HI)     # recessed top edge
        _px(im, key, x, 13, CHAR_HI)
        _px(im, key, x, 15, CHAR_DEEP)
    # recessed field with screws
    _fill(im, key, 2, 8, 12, 4, CHAR_DEEP)
    for (sx, sy) in ((2, 8), (12, 8)):
        _fill(im, key, sx, sy, 2, 2, STEEL_LO)
    _dash(im, key, 0, 4, 16, 2, CHAR_HI, period=5)
    _dash(im, key, 0, 14, 16, 1, CHAR_DEEP, period=5)


def paint_mtl(im, key):
    _fill(im, key, 0, 0, TS, TS, STEEL)
    for x in range(TS):
        _px(im, key, x, 0, STEEL_HI)
        _px(im, key, x, 1, STEEL_HI)
        _px(im, key, x, 6, STEEL_LO)     # grooves
        _px(im, key, x, 11, STEEL_LO)
        _px(im, key, x, 14, STEEL_LO)
        _px(im, key, x, 15, STEEL_DEEP)
    for y in range(TS):
        _px(im, key, 2, y, STEEL_HI)     # vertical sheen
        _px(im, key, 3, y, STEEL_HI)
    _dash(im, key, 0, 2, 16, 4, STEEL_HI, period=5)
    _dash(im, key, 0, 7, 16, 8, STEEL_LO, period=5, offset=2)


def _sheen(im, key, hi, base, lo, dk):
    _fill(im, key, 0, 0, TS, TS, base)
    for x in range(TS):
        _px(im, key, x, 0, hi)
        _px(im, key, x, 1, hi)
        _px(im, key, x, 3, base)
        _px(im, key, x, 4, hi)
        _px(im, key, x, 9, base)
        _px(im, key, x, 10, lo)
        _px(im, key, x, 13, lo)
        _px(im, key, x, 14, dk)
        _px(im, key, x, 15, dk)
    _dash(im, key, 0, 5, 16, 4, hi, period=5)
    _dash(im, key, 0, 11, 16, 2, dk, period=6)


def paint_brass(im, key):
    _sheen(im, key, BRASS_HI, BRASS, BRASS_LO, BRASS_DK)


def paint_cu(im, key):
    _sheen(im, key, CU_HI, CU, CU_LO, CU_DK)


def paint_glass(im, key):
    """Sight glass with a static green gas glow (visual hint only, not a fluid)."""
    for y in range(TS):
        if y <= 1:
            c = GAS_HI
        elif y <= 4:
            c = GAS_HI
        elif y <= 9:
            c = GAS
        elif y <= 13:
            c = GAS_LO
        else:
            c = GAS_DK
        for x in range(TS):
            im.putpixel((TILES[key][0] + x, TILES[key][1] + y), c)
    _dither(im, key, 0, 2, 16, 3, GAS_HI, GAS, 8)
    _dither(im, key, 0, 10, 16, 4, GAS, GAS_LO, 8)
    # specular streak (reads as glass)
    spec = (206, 232, 176)
    for (sx, sy) in ((3, 3), (4, 4), (5, 5), (3, 4), (4, 3), (2, 5)):
        _px(im, key, sx, sy, spec)
    # a couple of gas motes (2px clusters, not isolated noise)
    for (mx, my) in ((11, 6), (12, 6), (4, 10), (5, 10), (10, 12), (11, 12)):
        _px(im, key, mx, my, GAS_HI)
    _frame(im, key, 0, 0, TS, TS, GAS_DK)


def paint_grid(im, key):
    """Wire mesh window: dark gas behind, steel lattice in front."""
    _fill(im, key, 0, 0, TS, TS, GAS_LO)
    _dither(im, key, 0, 0, TS, TS, GAS_LO, GAS_DK, 5)
    for i in range(TS):
        for x in range(TS):
            if x % 4 == 0:
                _px(im, key, x, i, STEEL_LO)
        for y in range(TS):
            if y % 4 == 0:
                _px(im, key, i, y, STEEL_LO)
    for (gx, gy) in ((2, 2), (6, 6), (10, 10), (12, 2), (2, 12)):
        _fill(im, key, gx, gy, 2, 2, STEEL_HI)
    _frame(im, key, 0, 0, TS, TS, STEEL_DEEP)


def paint_flg(im, key):
    """Bolted flange face / mouth face: bore in the middle, bolts around."""
    _fill(im, key, 0, 0, TS, TS, STEEL_DEEP)
    _dash(im, key, 0, 0, TS, TS, STEEL_LO, period=6)
    _frame(im, key, 0, 0, TS, TS, STEEL_LO)
    # bolt circle (2x2 heads, clamped inside the tile)
    cx, cy = 7.5, 7.5
    for k in range(8):
        a = math.radians(k * 45)
        bx = max(0, min(TS - 2, int(round(cx + 5.6 * math.cos(a)))))
        by = max(0, min(TS - 2, int(round(cy + 5.6 * math.sin(a)))))
        _fill(im, key, bx, by, 2, 2, STEEL_HI)
    # central bore
    _fill(im, key, 3, 3, 10, 10, STEEL_LO)
    _fill(im, key, 4, 4, 8, 8, CHAR_DEEP)
    _frame(im, key, 3, 3, 10, 10, STEEL_HI)


def paint_gauge(im, key):
    """1970s analog dial: ivory face, bezel, ticks, needle."""
    _fill(im, key, 0, 0, TS, TS, CREAM_HI)
    _frame(im, key, 0, 0, TS, TS, BRASS)
    _frame(im, key, 1, 1, 14, 14, BRASS_LO)
    cx, cy = 7.5, 8.5
    for k in range(12):
        a = math.radians(k * 30)
        tx = max(2, min(TS - 3, int(round(cx + 5.4 * math.cos(a)))))
        ty = max(2, min(TS - 3, int(round(cy - 5.4 * math.sin(a)))))
        _fill(im, key, tx, ty, 2, 2, CHAR)
    # needle to the lower-left + red tip (contiguous so no isolated pixels)
    for t in range(1, 6):
        nx = int(round(cx - t * 0.85))
        ny = int(round(cy + t * 0.55))
        _px(im, key, nx, ny, CHAR_DEEP)
        _px(im, key, nx, ny + 1, CHAR_DEEP)
    _fill(im, key, cx - 5, cy + 3, 2, 2, RED)
    _fill(im, key, 7, 8, 2, 2, BRASS_LO)


def paint_wood(im, key):
    _fill(im, key, 0, 0, TS, TS, WOOD)
    for x in range(TS):
        if x % 4 in (0, 1):
            for y in range(TS):
                _px(im, key, x, y, WOOD_LO)
    for y in (2, 7, 12):
        for x in range(TS):
            _px(im, key, x, y, WOOD_DK)
    _dash(im, key, 0, 4, TS, 3, WOOD_HI, period=6)
    _frame(im, key, 0, 0, TS, TS, WOOD_DK)


def paint_vent(im, key):
    for x in range(TS):
        for y in range(TS):
            if x % 4 == 3:
                c = STEEL_DEEP
            elif x % 4 == 0:
                c = STEEL_HI
            else:
                c = STEEL
            im.putpixel((TILES[key][0] + x, TILES[key][1] + y), c)
    for x in range(TS):
        _px(im, key, x, 0, STEEL_HI)
        _px(im, key, x, 1, STEEL_HI)
        _px(im, key, x, 14, STEEL_LO)
        _px(im, key, x, 15, STEEL_DEEP)
    for y in (7, 8):
        for x in range(TS):
            _px(im, key, x, y, STEEL_LO)


def paint_rivet(im, key):
    """Bolted band / rivet strip: metal band with repeating raised bolt heads."""
    _fill(im, key, 0, 0, TS, TS, STEEL)
    for x in range(TS):
        _px(im, key, x, 0, STEEL_HI)
        _px(im, key, x, 1, STEEL_HI)
        _px(im, key, x, 13, STEEL_LO)
        _px(im, key, x, 14, STEEL_LO)
        _px(im, key, x, 15, STEEL_DEEP)
    for y in (6, 7):
        for x in range(TS):
            _px(im, key, x, y, STEEL_LO)
    _dash(im, key, 0, 2, TS, 3, STEEL_LO, period=6, offset=1)
    for (bx, by) in ((2, 3), (7, 3), (12, 3), (4, 10), (9, 10)):
        _fill(im, key, bx, by, 2, 2, STEEL_HI)


def paint_dark(im, key):
    """Recessed bore（管道内壁暗腔）。2026-10-04 用户裁定：气体族的暗腔统一成
    **纯黑 #000000**，与阀门 / 分离器（gas_parts 瓦片 (0,80)）、气泵（gas_pump 瓦片
    (64,0)）、气体管道（gas_pipe_C 瓦片 (0,32)）同口径。

    🔴 必须**整格**纯黑、不许再加 dither / frame —— 判据 工具/check_dark_cavity.py
       两头都钉：点名的这格必须**整格** #000000，且**除它之外图集不许有纯黑**
       （加了抖动或描边就两头都不成立）。旧口径是暖炭色 CHAR_DEEP + 抖动，已退役。"""
    _fill(im, key, 0, 0, TS, TS, (0, 0, 0, 255))


def paint_red(im, key):
    """Safety pilot light: dark housing, exactly one red texel + glow."""
    _fill(im, key, 0, 0, TS, TS, CHAR_DEEP)
    for x in range(TS):
        _px(im, key, x, 0, CHAR)
        _px(im, key, x, 15, CHAR)
    _fill(im, key, 4, 4, 8, 8, CHAR)
    _fill(im, key, 5, 5, 6, 6, CHAR_HI)
    _fill(im, key, 6, 6, 3, 3, RED)
    _fill(im, key, 5, 6, 1, 3, (200, 84, 52))
    _fill(im, key, 6, 5, 3, 1, (200, 84, 52))


def paint_ceramic(im, key):
    _fill(im, key, 0, 0, TS, TS, CER)
    for y in range(TS):
        c = CER_HI if y in (0, 1, 8, 9) else (CER_DK if y in (3, 11, 15) else CER)
        for x in range(TS):
            im.putpixel((TILES[key][0] + x, TILES[key][1] + y), c)
    _dither(im, key, 0, 4, TS, 4, CER, CER_LO, 5)
    _frame(im, key, 0, 0, TS, TS, CER_LO)


def build_atlas():
    im = Image.new("RGBA", (ATLAS, ATLAS), (26, 24, 22, 255))
    paint_body(im, "BODY", CREAM_HI, CREAM, CREAM_MID, CREAM_LO, CREAM_DEEP)
    paint_body_plain(im, "BODY_DK", CREAM, CREAM_MID, CREAM_LO, CREAM_DEEP, (142, 134, 116))
    paint_pnl(im, "PNL")
    paint_mtl(im, "MTL")
    paint_brass(im, "BRASS")
    paint_cu(im, "CU")
    paint_glass(im, "GLASS")
    paint_grid(im, "GRID")
    paint_flg(im, "FLG")
    paint_gauge(im, "GAUGE")
    paint_wood(im, "WOOD")
    paint_vent(im, "VENT")
    paint_rivet(im, "RIVET")
    paint_dark(im, "DARK")
    paint_red(im, "RED")
    paint_ceramic(im, "CERAMIC")
    return im


# ------------------------------------------------------------- face UV mapping
def _tile_rect(key, w, h, full=False, off=(0, 0)):
    """Map a face of model size (w,h) onto a (w x h) region of the tile, 1 texel = 1 px.
    'full' forces the whole 16x16 tile (used for dials / windows that must show all art)."""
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


def _spec(key, w, h, full):
    return (key, _tile_rect(key, w, h, full), 0)


def box(E, name, grp, frm, to, side, top=None, bot=None, over=None, full=()):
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
        f[k] = _spec(tk, w, h, k in full)
    E.append(dict(name=name, group=grp,
                  frm=(float(x0), float(y0), float(z0)),
                  to=(float(x1), float(y1), float(z1)), faces=f))


# ------------------------------------------------- symmetry helpers (mirror x & z)
# REQUIREMENT (user, this round): the model must be FULLY symmetric -- invariant
# under x -> 16-x AND z -> 16-z (front/back and left/right look the same).
# quad() emits 4 copies rotated 90 deg about the vertical axis through (8,8);
# pair() emits a 180 deg copy (mirror in BOTH x and z); pairx() emits an x-mirror.
# _oct() is centred on (cx,cz) so it is symmetric by construction.
FACE_ROT = {
    0: {},
    1: {"north": "east", "east": "south", "south": "west", "west": "north"},
    2: {"north": "south", "east": "west", "south": "north", "west": "east"},
    3: {"north": "west", "east": "north", "south": "east", "west": "south"},
}
FACE_MX = {"north": "north", "south": "south", "east": "west", "west": "east",
           "up": "up", "down": "down"}


def _rot_box(frm, to, k):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if k == 0:
        return frm, to
    if k == 1:
        return (16.0 - z1, y0, x0), (16.0 - z0, y1, x1)
    if k == 2:
        return (16.0 - x1, y0, 16.0 - z1), (16.0 - x0, y1, 16.0 - z0)
    return (z0, y0, 16.0 - x1), (z1, y1, 16.0 - x0)


def _map_over(over, fmap):
    return None if not over else {fmap.get(k, k): v for k, v in over.items()}


def _map_full(full, fmap):
    return tuple(fmap.get(f, f) for f in full)


def quad(E, name, grp, frm, to, side, top=None, bot=None, over=None, full=()):
    """Add the feature four times, rotated 90/180/270 about the block centre (C4)."""
    for k in range(4):
        f2, t2 = _rot_box(frm, to, k)
        box(E, "%s.%d" % (name, k), grp, f2, t2, side, top=top, bot=bot,
            over=_map_over(over, FACE_ROT[k]), full=_map_full(full, FACE_ROT[k]))


def pair(E, name, grp, frm, to, side, top=None, bot=None, over=None, full=()):
    """Add the feature and its 180 deg copy (mirror in BOTH x and z)."""
    for k in (0, 2):
        f2, t2 = _rot_box(frm, to, k)
        box(E, "%s.%d" % (name, k), grp, f2, t2, side, top=top, bot=bot,
            over=_map_over(over, FACE_ROT[k]), full=_map_full(full, FACE_ROT[k]))


def pairx(E, name, grp, frm, to, side, top=None, bot=None, over=None, full=()):
    """Add the feature and its mirror across x=8 (z unchanged)."""
    x0, y0, z0 = frm
    x1, y1, z1 = to
    box(E, name + ".w", grp, frm, to, side, top=top, bot=bot, over=over, full=full)
    box(E, name + ".e", grp, (16.0 - x1, y0, z0), (16.0 - x0, y1, z1), side,
        top=top, bot=bot, over=_map_over(over, FACE_MX), full=_map_full(full, FACE_MX))


def _oct(E, name, grp, y0, y1, r, c, side, top=None, bot=None, full=(), cx=8.0, cz=8.0):
    """One octagonal slab (square with cut corners) from 5 boxes -> reads round.
    Centred on (cx,cz) so it is inherently mirror-symmetric about the centre."""
    a, b = cx - r, cx + r
    d, e = cz - r, cz + r
    box(E, name + ".c", grp, (a + c, y0, d + c), (b - c, y1, e - c), side, top=top, bot=bot, full=full)
    box(E, name + ".n", grp, (a + c, y0, d), (b - c, y1, d + c), side, top=top, bot=bot, full=full)
    box(E, name + ".s", grp, (a + c, y0, e - c), (b - c, y1, e), side, top=top, bot=bot, full=full)
    box(E, name + ".w", grp, (a, y0, d + c), (a + c, y1, e - c), side, top=top, bot=bot, full=full)
    box(E, name + ".e", grp, (b - c, y0, d + c), (b, y1, e - c), side, top=top, bot=bot, full=full)


def symmetry_report(els):
    """True mirror check: every element must have a partner mirrored across x=8
    and another across z=8. Returns (x_ok, z_ok, bad_x, bad_z, n)."""
    def k(f, t):
        return tuple(round(v, 4) for v in f), tuple(round(v, 4) for v in t)
    have = set(k(e["frm"], e["to"]) for e in els)
    bad_x, bad_z = [], []
    for e in els:
        x0, y0, z0 = e["frm"]
        x1, y1, z1 = e["to"]
        if k((16.0 - x1, y0, z0), (16.0 - x0, y1, z1)) not in have:
            bad_x.append(e["name"])
        if k((x0, y0, 16.0 - z1), (x1, y1, 16.0 - z0)) not in have:
            bad_z.append(e["name"])
    return (not bad_x), (not bad_z), bad_x, bad_z, len(els)


# ------------------------------------------------------------- the 8 variants
def geom_v1():
    """V1 box cabinet; four identical round portholes; centred bolted flange; vent + lifting cage."""
    E = []
    B, M, W, T = "bottom", "body", "window", "top"
    box(E, "flange", B, (1, 0, 1), (15, 1.4, 15), "FLG", top="FLG", bot="FLG", full=("down",))
    quad(E, "bolt", B, (2.2, 1.4, 2.2), (3.4, 2.1, 3.4), "RIVET", top="RIVET")
    box(E, "cabinet", M, (2, 1.4, 2), (14, 12, 14), "BODY", top="BODY", bot="DARK")
    box(E, "band", M, (1.5, 3.2, 1.5), (14.5, 4.4, 14.5), "RIVET", top="RIVET", bot="RIVET")
    quad(E, "win.frame", W, (5.2, 4.6, 1.55), (10.8, 9.2, 2.45), "BRASS")
    quad(E, "win.glass", W, (6.0, 5.0, 1.45), (10.0, 8.8, 2.5), "DARK",
         over={"north": "GLASS"}, full=("north",))
    quad(E, "gauge", W, (6.4, 9.7, 1.62), (9.6, 11.5, 2.28), "MTL",
         over={"north": "GAUGE"}, full=("north",))
    box(E, "cap", T, (1.8, 12, 1.8), (14.2, 13.4, 14.2), "PNL", top="PNL", bot="DARK")
    box(E, "stack", T, (6.6, 13.4, 6.6), (9.4, 15.2, 9.4), "VENT", top="VENT")
    box(E, "flare", T, (5.8, 15.2, 5.8), (10.2, 16.0, 10.2), "VENT", top="VENT")
    quad(E, "loop.post", T, (4.2, 13.4, 4.2), (5.0, 14.8, 5.0), "MTL")
    quad(E, "loop.bar", T, (5.0, 14.8, 4.2), (11.0, 15.4, 5.0), "MTL")
    return E


def geom_v2():
    """V2 squat octagonal dome; one full ring sight glass; centred downward bell mouth."""
    E = []
    B, M, W, T = "bottom", "body", "window", "top"
    _oct(E, "bell0", B, 0.0, 1.2, 7.4, 2.6, "MTL", top="MTL", bot="DARK")
    _oct(E, "bell1", B, 1.2, 2.4, 6.2, 2.2, "MTL", top="MTL", bot="MTL")
    _oct(E, "bell2", B, 2.4, 3.4, 5.0, 1.8, "MTL", top="DARK", bot="MTL")
    _oct(E, "can0", M, 3.4, 6.2, 5.0, 1.8, "BODY", top="BODY", bot="DARK")
    _oct(E, "can1", M, 6.2, 8.2, 5.2, 1.9, "BODY", top="BODY")
    _oct(E, "can2", M, 8.2, 10.0, 5.0, 1.8, "BODY", top="BODY")
    _oct(E, "ring", W, 6.6, 8.0, 5.7, 2.0, "GLASS", top="BRASS", bot="BRASS")
    _oct(E, "dome0", T, 10.0, 11.2, 4.2, 1.5, "BODY", top="BODY")
    _oct(E, "dome1", T, 11.2, 12.2, 3.0, 1.1, "BODY", top="BODY")
    box(E, "cap", T, (7.0, 12.2, 7.0), (9.0, 13.4, 9.0), "BRASS", top="BRASS")
    box(E, "finial", T, (7.3, 13.4, 7.3), (8.7, 14.4, 8.7), "BRASS", top="BRASS")
    quad(E, "valve", T, (9.0, 12.2, 7.4), (10.2, 13.6, 8.6), "BRASS", top="BRASS")
    return E


def geom_v3():
    """V3 octagonal flask bulb + centred four-claw tri-clamp + mesh ring window + neck."""
    E = []
    B, M, W, N, P = "bottom", "bulb", "window", "neck", "pipe"
    box(E, "stub", B, (5.5, 0, 5.5), (10.5, 2.0, 10.5), "CU", top="DARK", bot="DARK", full=("down",))
    quad(E, "clamp", B, (3.6, 2.0, 3.6), (12.4, 3.4, 4.8), "BRASS")
    quad(E, "claw", B, (5.5, 0.4, 4.4), (10.5, 2.2, 5.4), "BRASS")
    for i, (y0, y1, r, c) in enumerate((
            (3.4, 4.6, 2.6, 1.0), (4.6, 5.8, 4.0, 1.4), (5.8, 7.0, 5.2, 1.8),
            (7.0, 9.4, 6.1, 2.1), (9.4, 10.6, 5.2, 1.8), (10.6, 11.8, 4.0, 1.4),
            (11.8, 12.8, 2.6, 1.0))):
        _oct(E, "bulb%d" % i, M, y0, y1, r, c, "BODY_DK", top="BODY_DK", bot="BODY_DK")
    _oct(E, "mesh", W, 7.2, 9.2, 6.35, 2.15, "GRID", top="GRID", bot="GRID")
    box(E, "neck", N, (6.6, 12.8, 6.6), (9.4, 15.2, 9.4), "MTL", top="MTL")
    box(E, "neck.ring", N, (6.1, 12.6, 6.1), (9.9, 13.6, 9.9), "BRASS", top="BRASS")
    box(E, "neck.flange", N, (6.2, 15.2, 6.2), (9.8, 15.9, 9.8), "BRASS", top="BRASS")
    quad(E, "pipe", P, (9.2, 13.0, 7.2), (10.2, 14.6, 8.8), "CU")
    return E


def geom_v4():
    """V4 flat wide hood; four identical instrument panels (no window); centred hood mouth."""
    E = []
    B, M, I, T = "bottom", "body", "panel", "top"
    # 2026-12-28 去穿模（check_model_solid）：盒与盒只贴面不重叠、不共面——
    #   · 底沿四边改为「南北整条 + 东西短条」围框（原来四角互叠 1.2 px / 共面）
    #   · 喉筒顶收到 2.6（贴 hood 底）；仪表板 / 表 / 旋钮 / 指示灯贴着 hood 正面（z=1.2/1.0）分层
    #   · 铜 manifold 的 # 架按并集精确拆成 14 块（绕 exhaust 让位；x/z 镜像成对）
    box(E, "lip.0", B, (0.6, 1.4, 0.5), (15.4, 2.6, 2.2), "MTL", top="MTL", bot="FLG")
    box(E, "lip.1", B, (13.8, 1.4, 2.2), (15.5, 2.6, 13.8), "MTL", top="MTL", bot="FLG")
    box(E, "lip.2", B, (0.6, 1.4, 13.8), (15.4, 2.6, 15.5), "MTL", top="MTL", bot="FLG")
    box(E, "lip.3", B, (0.5, 1.4, 2.2), (2.2, 2.6, 13.8), "MTL", top="MTL", bot="FLG")
    box(E, "throat", B, (2.4, 0.4, 2.4), (13.6, 2.6, 13.6), "DARK", top="DARK", bot="DARK", full=("down",))
    box(E, "hood", M, (1.2, 2.6, 1.2), (14.8, 8.2, 14.8), "BODY", top="BODY", bot="DARK")
    quad(E, "panel", I, (3.6, 3.1, 1.0), (12.4, 7.7, 1.2), "MTL", over={"north": "PNL"})
    quad(E, "gauge", I, (5.9, 4.3, 0.72), (10.1, 7.0, 1.0), "MTL",
         over={"north": "GAUGE"}, full=("north",))
    quad(E, "knobL", I, (11.2, 4.4, 0.8), (12.1, 5.8, 1.0), "BRASS", over={"north": "WOOD"})
    quad(E, "knobR", I, (3.9, 4.4, 0.8), (4.8, 5.8, 1.0), "BRASS", over={"north": "WOOD"})
    quad(E, "pilot", I, (7.2, 7.2, 0.8), (8.8, 7.6, 1.0), "DARK",
         over={"north": "RED"}, full=("north",))
    box(E, "plate.top", T, (1.4, 8.2, 1.4), (14.6, 9.6, 14.6), "BODY", top="BODY")
    box(E, "plate.mid", T, (3.4, 9.6, 3.4), (12.6, 10.4, 12.6), "BODY", top="BODY")
    for _i, (_x0, _z0, _x1, _z1) in enumerate((
            (4.6, 6.4, 7.2, 7.6), (4.6, 8.4, 7.2, 9.6), (6.4, 7.6, 7.2, 8.4),
            (6.4, 4.6, 7.6, 6.4), (6.4, 9.6, 7.6, 11.4), (7.2, 6.4, 8.8, 7.2),
            (7.2, 8.8, 8.8, 9.6), (8.4, 4.6, 9.6, 6.4), (8.4, 9.6, 9.6, 11.4),
            (8.8, 7.6, 9.6, 8.4), (8.8, 6.4, 11.4, 7.6), (8.8, 8.4, 11.4, 9.6))):
        box(E, "manifold.%d" % _i, T, (_x0, 10.4, _z0), (_x1, 11.2, _z1), "CU", top="CU")
    box(E, "exhaust", T, (7.2, 10.4, 7.2), (8.8, 12.6, 8.8), "VENT", top="VENT")
    return E


def geom_v5():
    """V5 tall process tower; two opposite portholes (N/S); ring hoops; two ladders (W/E)."""
    E = []
    B, C, W, L, T = "bottom", "column", "window", "ladder", "top"
    box(E, "throat", B, (4.0, 0, 4.0), (12.0, 1.2, 12.0), "DARK", top="DARK", bot="DARK", full=("down",))
    box(E, "flange", B, (2.0, 1.2, 2.0), (14.0, 2.6, 14.0), "FLG", top="FLG", bot="FLG")
    quad(E, "bolt", B, (2.4, 2.6, 2.4), (3.4, 3.2, 3.4), "RIVET", top="RIVET")
    box(E, "column", C, (3.6, 2.6, 3.6), (12.4, 15.0, 12.4), "BODY", top="BODY", bot="DARK")
    for i, y in enumerate((4.6, 11.2, 13.4)):
        box(E, "hoop%d" % i, C, (3.3, y, 3.3), (12.7, y + 0.9, 12.7), "RIVET", top="RIVET", bot="RIVET")
    pair(E, "win.frame", W, (6.4, 6.6, 2.9), (9.6, 10.2, 3.7), "BRASS")
    pair(E, "win.glass", W, (6.8, 7.0, 2.72), (9.2, 9.8, 3.8), "DARK",
         over={"north": "GLASS"}, full=("north",))
    pair(E, "rail.a", L, (2.0, 2.6, 6.4), (2.9, 14.6, 7.1), "MTL")
    pair(E, "rail.b", L, (2.0, 2.6, 8.9), (2.9, 14.6, 9.6), "MTL")
    for i, y in enumerate((3.6, 5.2, 6.8, 8.4, 10.0, 11.6, 13.2)):
        pair(E, "rung%d" % i, L, (1.9, y, 7.1), (3.0, y + 0.5, 8.9), "MTL", top="MTL")
    box(E, "stack.neck", T, (5.6, 15.0, 5.6), (10.4, 15.8, 10.4), "VENT", top="VENT")
    box(E, "stack.mouth", T, (4.8, 15.8, 4.8), (11.2, 16.0, 11.2), "VENT", top="VENT")
    quad(E, "rail.post", T, (4.0, 15.0, 4.0), (4.8, 16.0, 4.8), "MTL")
    quad(E, "rail.bar", T, (4.8, 15.4, 4.0), (11.2, 16.0, 4.8), "MTL")
    return E


def geom_v6():
    """V6 box body under a four-sided stepped roof; centred top skylight; corner vents."""
    E = []
    B, M, K, T = "bottom", "body", "roof", "top"
    box(E, "flange", B, (1.6, 0, 1.6), (14.4, 1.6, 14.4), "FLG", top="FLG", bot="FLG", full=("down",))
    quad(E, "bolt", B, (2.6, 1.6, 2.6), (3.8, 2.3, 3.8), "RIVET", top="RIVET")
    box(E, "body", M, (2, 1.6, 2), (14, 9.0, 14), "BODY", top="BODY", bot="DARK")
    box(E, "band", M, (1.5, 3.2, 1.5), (14.5, 4.8, 14.5), "RIVET", top="RIVET", bot="RIVET")
    box(E, "roof0", K, (1.4, 9.0, 1.4), (14.6, 10.4, 14.6), "BODY", top="BODY")
    box(E, "roof1", K, (3.0, 10.4, 3.0), (13.0, 11.6, 13.0), "BODY", top="BODY")
    box(E, "roof2", K, (4.6, 11.6, 4.6), (11.4, 12.6, 11.4), "BODY", top="BODY")
    box(E, "roof3", K, (6.0, 12.6, 6.0), (10.0, 13.4, 10.0), "BODY", top="BODY")
    box(E, "skylight", T, (5.6, 13.4, 5.6), (10.4, 14.2, 10.4), "DARK",
        over={"up": "GLASS"}, full=("up",))
    quad(E, "skyframe", T, (5.0, 13.4, 5.0), (11.0, 14.2, 5.6), "BRASS", top="BRASS")
    quad(E, "vent", T, (3.4, 11.6, 7.2), (4.6, 13.0, 8.8), "VENT", top="VENT")
    return E


def geom_v7():
    """V7 tall octagonal canister; four vertical strip windows; centred bell mouth; hoops."""
    E = []
    B, M, W, T = "bottom", "body", "window", "top"
    _oct(E, "bell0", B, 0.0, 1.2, 7.0, 2.5, "MTL", top="MTL", bot="DARK")
    _oct(E, "bell1", B, 1.2, 2.2, 6.0, 2.1, "MTL", top="DARK", bot="MTL")
    _oct(E, "can", M, 2.2, 11.6, 5.6, 2.0, "BODY", top="BODY", bot="DARK")
    for i, y in enumerate((3.4, 10.2)):
        quad(E, "hoop%d" % i, M, (2.0, y, 2.0), (14.0, y + 0.8, 3.2), "RIVET", top="RIVET", bot="RIVET")
    quad(E, "win.frame", W, (6.5, 4.2, 2.15), (9.5, 9.8, 3.8), "BRASS")
    quad(E, "win.glass", W, (6.9, 4.6, 2.05), (9.1, 9.4, 3.85), "DARK",
         over={"north": "GLASS"}, full=("north",))
    _oct(E, "cap", T, 11.6, 12.8, 5.0, 1.8, "BODY", top="BODY")
    box(E, "knob", T, (7.0, 12.8, 7.0), (9.0, 13.8, 9.0), "BRASS", top="BRASS")
    quad(E, "valve", T, (9.2, 12.8, 7.3), (10.4, 14.2, 8.7), "BRASS", top="BRASS")
    return E


def geom_v8():
    """V8 twin octagonal canisters on a shared centred flange; ring windows; centred manifold."""
    E = []
    B, C, W, T = "bottom", "column", "window", "top"
    pairx(E, "throat", B, (3.4, 0.0, 6.6), (6.0, 1.4, 9.4), "DARK",
          top="DARK", bot="DARK", full=("down",))
    box(E, "flange", B, (0.8, 0.8, 2.2), (15.2, 2.0, 13.8), "FLG", top="FLG", bot="FLG", full=("down",))
    for cx in (4.1, 11.9):
        _oct(E, "col%d" % int(cx * 10), C, 2.0, 14.0, 2.6, 1.05, "BODY",
             top="BODY", bot="DARK", cx=cx)
        _oct(E, "ring%d" % int(cx * 10), W, 6.4, 8.0, 2.85, 1.1, "GLASS",
             top="BRASS", bot="BRASS", cx=cx)
    box(E, "bridge", T, (6.7, 7.4, 6.9), (9.3, 9.0, 9.1), "MTL", top="MTL")
    box(E, "manifold", T, (2.6, 14.0, 6.6), (13.4, 15.0, 9.4), "CU", top="CU")
    pairx(E, "stack", T, (3.3, 15.0, 6.8), (5.5, 16.0, 9.2), "VENT", top="VENT")
    return E


VARIANTS = ["V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8"]
GEOFUNC = {"V1": geom_v1, "V2": geom_v2, "V3": geom_v3, "V4": geom_v4,
           "V5": geom_v5, "V6": geom_v6, "V7": geom_v7, "V8": geom_v8}
GROUPS = {
    "V1": [("bottom", 0), ("body", 1), ("window", 2), ("top", 3)],
    "V2": [("bottom", 0), ("body", 1), ("window", 2), ("top", 3)],
    "V3": [("bottom", 0), ("bulb", 1), ("window", 2), ("neck", 5), ("pipe", 6)],
    "V4": [("bottom", 0), ("body", 1), ("panel", 2), ("top", 3)],
    "V5": [("bottom", 0), ("column", 1), ("window", 2), ("ladder", 4), ("top", 3)],
    "V6": [("bottom", 0), ("body", 1), ("roof", 2), ("top", 3)],
    "V7": [("bottom", 0), ("body", 1), ("window", 2), ("top", 3)],
    "V8": [("bottom", 0), ("column", 1), ("window", 2), ("top", 3)],
}


def assemble(vid):
    els = GEOFUNC[vid]()
    gdef = GROUPS[vid]
    gmap = {g: c for g, c in gdef}
    for e in els:
        e["uuid"] = str(__import__("uuid").uuid4())
        e["color"] = gmap.get(e["group"], 0)
    PL.resolve_faces(els)
    groups = [(g, c, els) for g, c in gdef]
    return els, groups


def used_tiles(els):
    seen = []
    for e in els:
        for spec in e["visible"].values():
            k = spec[0]
            if k not in seen:
                seen.append(k)
    return seen


# ------------------------------------------------------------- diagnostics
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
    tail = ("tinted box = tile position on the 64x64 atlas; white frame = tile bounds.",
            "1 texel = 1 model pixel. Faces map to a same-size region of their tile.")
    tw = max([f.getlength(s) for s in tail] +
             [f.getlength("%-9s %-30s 16x16 @(%d,%d)" % (k, TILE_NAME.get(k, ""), *TILES[k]))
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
        td.text((32, y + 1), "%-9s %-30s 16x16 @(%d,%d)"
                % (k, TILE_NAME.get(k, ""), u0, v0), fill=(228, 228, 228, 255), font=f)
        y += 16
    y += 6
    for s in tail:
        td.text((10, y), s, fill=(178, 178, 178, 255), font=f); y += 17
    return out
