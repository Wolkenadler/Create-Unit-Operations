# -*- coding: utf-8 -*-
"""基岩合金块 —— **外观多版预览**（用户 2026-10-03：「你再优化一下外观我看看预览，
这轮先不实装，多出几版」）。

🔴 每版都出两种视图：
  · **单张**（放大 8 倍）—— 看它本身长什么样
  · **2x2 平铺**（放大 4 倍）—— 🔴 **块是要拼起来的**，
    "单张好看但拼起来烂"是这类贴图最常踩的坑（接缝对不上、纹样重复得太明显）。
"""
import os
import sys
import io
from PIL import Image, ImageDraw

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "块外观")
os.makedirs(OUT, exist_ok=True)

# 基岩合金 V4 色板（与最终贴图同一套）
R = [(0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39), (0x35, 0x3E, 0x4B),
     (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76), (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD),
     (0xA6, 0xB6, 0xC9), (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8)]


def new():
    return Image.new("RGBA", (16, 16), (0, 0, 0, 0))


def fill(px, x0, y0, x1, y1, k):
    c = R[max(0, min(len(R) - 1, k))]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = (c[0], c[1], c[2], 255)


def panel(px, frame_k=1, face_k=9):
    """通用底：外框（暗）+ 内面板（亮）+ 上下左右的色阶。"""
    fill(px, 0, 0, 15, 15, frame_k)
    fill(px, 1, 1, 14, 14, face_k)
    fill(px, 1, 1, 14, 1, face_k + 1)      # 上受光
    fill(px, 1, 14, 14, 14, face_k - 4)    # 下背光
    fill(px, 1, 1, 1, 14, face_k - 1)      # 左
    fill(px, 14, 1, 14, 14, face_k - 3)    # 右


# ── V1 十字分缝板（现在线上那版）
def v1():
    im = new()
    px = im.load()
    panel(px)
    for a in (7, 8):
        fill(px, 2, a, 13, a, 2)
        fill(px, a, 2, a, 13, 2)
    fill(px, 2, 7, 13, 7, 3)
    fill(px, 7, 2, 7, 13, 3)
    for b in ((3, 3), (12, 3), (3, 12), (12, 12)):
        fill(px, b[0], b[1], b[0], b[1], 1)
        fill(px, b[0], b[1] - 1, b[0], b[1] - 1, 10)
    return im


# ── V2 九宫格（井字缝）
def v2():
    im = new()
    px = im.load()
    panel(px)
    for a in (4, 5, 10, 11):
        fill(px, 2, a, 13, a, 2)
        fill(px, a, 2, a, 13, 2)
    for a in (4, 10):
        fill(px, 2, a, 13, a, 3)
        fill(px, a, 2, a, 13, 3)
    return im


# ── V3 单面板（不分缝）+ 四角铆钉
def v3():
    im = new()
    px = im.load()
    panel(px)
    fill(px, 2, 2, 13, 2, 10)
    for b in ((3, 3), (12, 3), (3, 12), (12, 12)):
        fill(px, b[0], b[1], b[0], b[1], 1)
        fill(px, b[0], b[1] - 1, b[0], b[1] - 1, 10)
    return im


# ── V4 铆钉圈（工装舱盖）
def v4():
    im = new()
    px = im.load()
    panel(px, frame_k=1, face_k=9)
    fill(px, 3, 3, 12, 12, 8)
    fill(px, 4, 4, 11, 11, 9)
    for i in range(3, 13, 3):
        for (x, y) in ((i, 2), (i, 13), (2, i), (13, i)):
            fill(px, x, y, x, y, 1)
    fill(px, 7, 7, 8, 8, 11)          # 中心一点星辉
    return im


# ── V5 基岩碎斑（回归"人工基岩"的碎）
def v5():
    im = new()
    px = im.load()
    panel(px, frame_k=2, face_k=8)
    # 确定性分块（3x3），块内同色 ⇒ 是"砾"不是"沙"
    seed = 17
    for by in range(2, 14, 3):
        for bx in range(2, 14, 3):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            r = seed % 100
            k = 10 if r < 50 else (8 if r < 80 else 5)
            fill(px, bx, by, min(bx + 2, 13), min(by + 2, 13), k)
    return im


# ── V6 星辉斜纹（"星锻"那道纹）
def v6():
    im = new()
    px = im.load()
    panel(px)
    fill(px, 2, 2, 13, 2, 10)
    for i in range(0, 12):
        fill(px, 3 + i, 3 + i, 3 + i, 3 + i, 11)
        fill(px, 4 + i, 3 + i, 4 + i, 3 + i, 9)
    for b in ((2, 2), (13, 2), (2, 13), (13, 13)):
        fill(px, b[0], b[1], b[0], b[1], 1)
    return im


VARIANTS = [("V1_十字分缝（线上）", v1), ("V2_九宫格", v2), ("V3_单面板", v3),
            ("V4_铆钉圈", v4), ("V5_基岩碎斑", v5), ("V6_星辉斜纹", v6)]

tiles = []
for name, fn in VARIANTS:
    im = fn()
    im.save(os.path.join(OUT, name.split("_")[0] + "_16.png"))
    im.resize((128, 128), Image.NEAREST).save(
        os.path.join(OUT, name.split("_")[0] + "_128.png"))
    tiles.append((name, im))
    print("  %-18s 16 / 128" % name)

# ── 对比表：上排单张(x6)，下排 2x2 平铺(x3)
UP1, UP2, PAD, cols = 6, 3, 10, 3
S1, S2 = 16 * UP1, 16 * UP2 * 2


def cell(sheet, x, y, size, draw_fn, checker):
    for by in range(0, size, 16):
        for bx in range(0, size, 16):
            k = checker[(bx // 16 + by // 16) % 2]
            sheet.paste(Image.new("RGBA", (16, 16), k), (x + bx, y + by))
    draw_fn(x, y)


rows = 2
W = cols * max(S1, S2) + (cols + 1) * PAD
H = rows * (max(S1, S2) + PAD) + PAD
sheet = Image.new("RGBA", (W, H), (0x1A, 0x18, 0x16, 255))
CK = [(0x33, 0x30, 0x2C, 255), (0x28, 0x26, 0x23, 255)]
for i, (name, im) in enumerate(tiles):
    c, r = i % cols, i // cols
    x = PAD + c * (max(S1, S2) + PAD)
    y = PAD + r * (max(S1, S2) + PAD)
    big = im.resize((S1, S1), Image.NEAREST)
    for by in range(0, S1, 16):
        for bx in range(0, S1, 16):
            sheet.paste(Image.new("RGBA", (16, 16), CK[(bx // 16 + by // 16) % 2]), (x + bx, y + by))
    sheet.alpha_composite(big, (x, y))
# 平铺单独一张 —— 🔴 修过：原来只给了一行的高度却塞了 6 版，
#    V4/V5/V6 被画到画布外（截图上根本看不到）。现在按 rows2 排。
trows = (len(tiles) + cols - 1) // cols
tw = cols * S2 + (cols + 1) * PAD
th = trows * S2 + (trows + 1) * PAD
tile_sheet = Image.new("RGBA", (tw, th), (0x1A, 0x18, 0x16, 255))
for i, (name, im) in enumerate(tiles):
    c, r = i % cols, i // cols
    x = PAD + c * (S2 + PAD)
    y = PAD + r * (S2 + PAD)
    unit = im.resize((16 * UP2, 16 * UP2), Image.NEAREST)
    for ty in range(2):
        for tx in range(2):
            tile_sheet.alpha_composite(unit, (x + tx * 16 * UP2, y + ty * 16 * UP2))
sheet.save(os.path.join(OUT, "_单张对比.png"))
tile_sheet.save(os.path.join(OUT, "_2x2平铺对比.png"))
print("对比 -> 预览/块外观/_单张对比.png 与 _2x2平铺对比.png")
