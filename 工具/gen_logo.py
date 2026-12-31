# -*- coding: utf-8 -*-
"""模组图标（128x128）—— 基于**基岩合金定好的材质**，多出几版。"""
import os, sys, io
from PIL import Image, ImageDraw

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "预览", "基岩合金v2", "V4_starforged_white")
OUT = os.path.join(ROOT, "预览", "图标")
os.makedirs(OUT, exist_ok=True)
N = 128
UP = 8

# mod 的工业色板（1970s）
IV  = (0xE6, 0xE1, 0xD3, 255)
IV3 = (0xBD, 0xB6, 0xA3, 255)
CH  = (0x3A, 0x36, 0x31, 255)
INK = (0x26, 0x23, 0x1F, 255)
BO  = (0xC4, 0x60, 0x2A, 255)
BG  = (0x22, 0x20, 0x1E, 255)
CLEAR = (0, 0, 0, 0)


def art(name):
    return Image.open(os.path.join(SRC, "final_%s_16.png" % name)).convert("RGBA")


def scaled(im):
    return im.resize((im.width * UP, im.height * UP), Image.NEAREST)


def center(base, im, dx=0, dy=0):
    base = base.copy()
    base.alpha_composite(im, ((base.width - im.width) // 2 + dx,
                              (base.height - im.height) // 2 + dy))
    return base


def at(im, k):
    """把 16x16 放大 k 倍（k=6 时 96px，四周留 16px 边距）。"""
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


# ── L1 纯锭（×6，四周留白）
def L1():
    return center(Image.new("RGBA", (N, N), CLEAR), at(art("ingot"), 6))

# ── L2 锭 + 暗底圆角板 + 合金细框
def L2():
    b = Image.new("RGBA", (N, N), CLEAR)
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([3, 3, N - 4, N - 4], radius=16, fill=BG,
                        outline=(0x6E, 0x7C, 0x90, 255), width=3)
    return center(b, at(art("ingot"), 6))

# ── L3 块 + 锭（**原料 + 成品**，讲材料的故事）
def L3():
    b = Image.new("RGBA", (N, N), CLEAR)
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([3, 3, N - 4, N - 4], radius=16, fill=BG,
                        outline=(0x6E, 0x7C, 0x90, 255), width=3)
    b.alpha_composite(at(art("block"), 5), (10, 10))
    b.alpha_composite(at(art("ingot"), 4), (58, 52))
    return b

# ── L4 1970s 面板：象牙板 + 炭色视窗 + 橙色指示，**锭放小**让面板露出来
def L4():
    b = Image.new("RGBA", (N, N), CLEAR)
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([2, 2, N - 3, N - 3], radius=10, fill=CH)
    d.rounded_rectangle([6, 6, N - 7, N - 7], radius=6, fill=IV)
    d.rectangle([6, N - 22, N - 7, N - 7], fill=IV3)
    d.rectangle([16, 14, N - 17, 30], fill=CH)          # 视窗带
    d.rectangle([22, 19, N - 40, 25], fill=BO)          # 窗里的橙
    d.ellipse([N - 34, 14, N - 18, 30], fill=CH)        # 旋钮
    d.ellipse([N - 30, 18, N - 22, 26], fill=(0x9A, 0x94, 0x8A, 255))
    d.point((18, N - 14), fill=(0xA3, 0x3B, 0x2A, 255))
    b.alpha_composite(at(art("ingot"), 5), (24, 34))
    return b

# ── L5 锭 + 背后星辉光晕
def L5():
    b = Image.new("RGBA", (N, N), CLEAR)
    glow = Image.new("RGBA", (N, N), CLEAR)
    gd = ImageDraw.Draw(glow)
    for i, a in ((58, 34), (50, 60), (42, 96)):
        gd.ellipse([64 - i, 64 - i, 64 + i, 64 + i], fill=(0xFD, 0xFF, 0xA8, a))
    b.alpha_composite(glow)
    return center(b, at(art("ingot"), 6))

# ── L6 锭 + 镐（材料 + 它的产物）
def L6():
    b = Image.new("RGBA", (N, N), CLEAR)
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([3, 3, N - 4, N - 4], radius=16, fill=BG,
                        outline=(0x6E, 0x7C, 0x90, 255), width=3)
    b.alpha_composite(at(art("ingot"), 4), (8, 56))
    b.alpha_composite(at(art("pickaxe"), 4), (54, 8))
    return b


VER = [("L1_ingot", L1), ("L2_ingot_plate", L2), ("L3_block", L3),
       ("L4_panel", L4), ("L5_glow", L5), ("L6_ingot_tool", L6)]

tiles = []
for name, fn in VER:
    im = fn()
    im.save(os.path.join(OUT, "logo_%s_128.png" % name))
    im.resize((32, 32), Image.NEAREST).save(os.path.join(OUT, "logo_%s_32.png" % name))
    tiles.append((name, im))
    print("  %-18s 128 / 32" % name)

# 对比表：上排 128（放大到 256 看），下排 32（实际小尺寸）
Z = 2
PAD = 8
cols = 3
S = N * Z
sheet = Image.new("RGBA", (cols * S + (cols + 1) * PAD, 2 * S + 3 * PAD), (0x1A, 0x18, 0x16, 255))
for i, (name, im) in enumerate(tiles):
    r, c = divmod(i, cols)
    x = PAD + c * (S + PAD)
    y = PAD + r * (S + PAD)
    for by in range(0, S, 16):
        for bx in range(0, S, 16):
            col = (0x33, 0x30, 0x2C, 255) if ((bx // 16 + by // 16) % 2 == 0) else (0x28, 0x26, 0x23, 255)
            sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
    sheet.alpha_composite(im.resize((S, S), Image.NEAREST), (x, y))
sheet.save(os.path.join(OUT, "_模组图标对比.png"))
print("对比 -> 预览/图标/_模组图标对比.png")
