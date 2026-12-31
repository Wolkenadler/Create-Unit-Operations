# -*- coding: utf-8 -*-
"""Redraw item/tap.png as a recognizable TAP (not a drill-bit clone).

Design (vertical, matches the other 5 cutting tools' view):
  TOP    rows 1-5   square drive head (cube-shaded so it reads as a SQUARE,
                    not a round shank) -- the #1 tell apart from a drill
  MIDDLE rows 6-11  straight body, STRAIGHT longitudinal flutes
                    (constant light|dark|light vertical rails -- no checker)
  BOTTOM rows 12-15 blunt tapered LEAD cone (NOT a sharp point)

Palette = the exact family palette already used by the other five tools
(steel grays + yellow/brown cutting accent), outline = (25,25,32) as peers.
"""
import os, sys, io
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ITEM = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "item")
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gen_fab_items as F  # noqa: E402  （2026-12-30 丝锥 3D 立体化网格真值）

# ---- family palette (values copied from the existing five tools) ----
A = (25, 25, 32, 255)      # outline (dark charcoal, NOT pure black)
L = (216, 216, 216, 255)   # steel light  (top face)
M = (165, 165, 165, 255)   # steel mid
D = (112, 112, 112, 255)   # steel dark
K = (74, 74, 74, 255)      # steel darker (right face shadow)
Y = (255, 235, 140, 255)   # bright yellow (cutting teeth)
T = (206, 160, 90, 255)    # tan
CLEAR = (0, 0, 0, 0)

PAL = {".": CLEAR, "A": A, "L": L, "M": M, "D": D, "K": K, "Y": Y, "T": T}

# 16x16 character grid
GRID = [
    "................",  # 0
    ".....AAAAAA.....",  # 1  square drive: top edge (6 wide) -> reads as a SQUARE
    ".....ALLLLA.....",  # 2  lit top face of the square block
    ".....AMMDDA.....",  # 3  front face split by the square's vertical corner
    ".....AMKDDA.....",  # 4  lower-left face darkens (cube bottom shading)
    ".....AAAAAA.....",  # 5  square-drive bottom rim
    "......AMKA......",  # 6  body: STRAIGHT longitudinal flute (K groove, constant)
    "......AMKA......",  # 7
    "......AMKA......",  # 8
    "......AMKA......",  # 9
    "......AMKA......",  # 10
    "......AMKA......",  # 11
    "......AMKA......",  # 12 lead cone begins (taper step)
    ".......ADA......",  # 13 guide taper
    ".......AYA......",  # 14 cutting teeth (yellow-brown accent)
    ".......ATA......",  # 15 blunt flat bottom (NOT a sharp point like the drill)
]


def build():
    # 2026-12-30 晚用户选 ③：丝锥还原旧版（方头驱动 + 螺纹杆身 + 金色锥尖），
    # 真值为 gen_fab_items.MACHINE_TOOL_GRIDS["tap"] 旧版网格；clamp238=False
    # 保留旧版 255 亮档，与 预览/金属类物品贴图-20261230/before/tap.png 逐像素/逐字节一致。
    rows, pal = F.MACHINE_TOOL_GRIDS["tap"]
    return F.make_grid_image(rows, pal, clamp238=False)


def render_compare():
    """before | after | drill  -- 8x NEAREST on dark and light backgrounds."""
    before = Image.open(os.path.join(ROOT, "备份-20261003-丝锥重画", "tap.png")).convert("RGBA")
    after = Image.open(os.path.join(ITEM, "tap.png")).convert("RGBA")
    drill = Image.open(os.path.join(ITEM, "drill_bit.png")).convert("RGBA")
    UP = 8
    pad = 10
    def up(im):
        return im.resize((16 * UP, 16 * UP), Image.NEAREST)
    tiles = [up(x) for x in (before, after, drill)]
    labels = ["TAP  before", "TAP  after", "DRILL_BIT"]
    W = (16 * UP) * 3 + pad * 4
    H = (16 * UP) + pad * 2
    for tag, bg in (("对照.png", (34, 32, 30, 255)), ("对照_浅底.png", (226, 226, 226, 255))):
        canvas = Image.new("RGBA", (W, H), bg)
        for i, t in enumerate(tiles):
            canvas.alpha_composite(t, (pad + i * (16 * UP + pad), pad))
        out = os.path.join(ROOT, "预览", "丝锥重画", tag)
        _write_png_if_changed(out, canvas)
        print("synced", out)


def _write_png_if_changed(path, im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    data = buf.getvalue()
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def main():
    os.makedirs(os.path.join(ROOT, "预览", "丝锥重画"), exist_ok=True)
    im = build()
    _write_png_if_changed(os.path.join(ITEM, "tap.png"), im)
    print("tap.png synced", os.path.join(ITEM, "tap.png"))
    # also drop a 8x standalone for inspection
    _write_png_if_changed(os.path.join(ROOT, "预览", "丝锥重画", "tap_after_8x.png"),
                          im.resize((128, 128), Image.NEAREST))
    render_compare()


if __name__ == "__main__":
    main()
