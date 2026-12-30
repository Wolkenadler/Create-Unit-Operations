# -*- coding: utf-8 -*-
"""基岩合金块 —— 第三轮（用户 2026-10-03：「你再出一版全新的，感觉还是有点问题」）。

## 前两轮各栽在哪（不重复）

- **第一轮**：全都在**加结构**（十字 / 井字 / 铆钉圈 / 斜纹 / 碎斑分格）
  ⇒ 读作「一个机器部件」，不是「一种材料」。
- **第二轮**：全都在**照抄原版块的骨架**（铁块 / 下界合金块 / 钻石块 / Create 铸铁块）
  ⇒ 要么像瓦楞板（铁块的横纹）、要么**被对称变成花纹**（下界合金块成了蛾形、钻石块成了菱形）。

## 第三轮：**换概念**，不是调参

🔴 **对称去掉了。** W3/W4 已经证明：**对"块"强制左右对称，会把材质变成"花纹"** ——
单张像石头，铺开像对称纹样。用户前面那句「纹理要对称」**是给护甲定的**
（护甲是单件、不拼），块不该跟着。

六个新概念，各自回答"这块合金是什么做的"里的**一件事**：

| 版 | 概念 | 依据（原料 / 工艺）|
|---|---|---|
| X1 | **锻打纹**（规则的一格格锤痕）| **锻** —— 它就叫"星锻"；真实锻件就是这面 |
| X2 | **大块砾岩**（大块、高对比的乱斑）| **人工基岩** —— 基岩读起来就是"大块的明暗乱斑" |
| X3 | **铸面倒角**（2px 倒角 + 平 face）| 铸件 —— 一块**实心金属**坐在世界里 |
| X4 | **星辉点阵**（规则排布的亮点）| **液态下界之星** —— 掺进去的星 |
| X5 | **冷却环纹**（从外往内的同心带）| 熔铸冷却 —— 铸块从外往内凝固 |
| X6 | **细密编织**（1px 交错铺满）| **碳-碳复合材料** —— 碳纤维布 |

每版都出**单张 + 2x2 平铺**。
"""
import io
import os
import sys

from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "块外观3")
os.makedirs(OUT, exist_ok=True)

R = [(0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39), (0x35, 0x3E, 0x4B),
     (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76), (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD),
     (0xA6, 0xB6, 0xC9), (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8)]


def new():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    return im, im.load()


def put(px, x, y, k):
    # ⚠️ 加边界检查：x4 的错位星核在 cy=15 时会算到 17 ⇒ 越界（第一次跑就炸在这）
    if not (0 <= x < 16 and 0 <= y < 16):
        return
    c = R[max(0, min(len(R) - 1, k))]
    px[x, y] = (c[0], c[1], c[2], 255)


# ── X1 锻打纹：4x4 格，每格里一处"锤痕"（左上高光 / 右下阴影）
def x1():
    im, px = new()
    for y in range(16):
        for x in range(16):
            put(px, x, y, 8)
    for cy in range(4):
        for cx in range(4):
            ox, oy = cx * 4 + 1, cy * 4 + 1
            put(px, ox, oy, 10)
            put(px, ox + 1, oy, 9)
            put(px, ox, oy + 1, 9)
            put(px, ox + 1, oy + 1, 6)
    return im


# ── X2 大块砾岩：4px 大块 / 高对比（基岩读起来就是"大块明暗乱斑"）
def x2():
    im, px = new()
    seed = 23
    for cy in range(4):
        for cx in range(4):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            r = seed % 100
            k = 10 if r < 40 else (8 if r < 70 else (5 if r < 90 else 3))
            for y in range(cy * 4, cy * 4 + 4):
                for x in range(cx * 4, cx * 4 + 4):
                    put(px, x, y, k)
    return im


# ── X3 铸面倒角：2px 倒角（上左亮 / 下右暗）+ 平 face + 极淡细纹
def x3():
    im, px = new()
    for y in range(16):
        for x in range(16):
            put(px, x, y, 9)
    for i in range(16):
        put(px, i, 0, 10); put(px, i, 1, 10)          # 上倒角（亮）
        put(px, 0, i, 10); put(px, 1, i, 9)
        put(px, i, 15, 4); put(px, i, 14, 5)          # 下倒角（暗）
        put(px, 15, i, 4); put(px, 14, i, 5)
    for y in range(3, 13, 3):                          # face 上的极淡细纹
        for x in range(3, 13):
            put(px, x, y, 8)
    return im


# ── X4 星辉点阵：规则排布的亮点（不是随机撒点）
def x4():
    im, px = new()
    for y in range(16):
        for x in range(16):
            put(px, x, y, 8)
    for cy in range(0, 16, 5):
        for cx in range(0, 16, 5):
            put(px, cx + 2, cy + 2, 10)
            put(px, cx + 1, cy + 2, 9)
            put(px, cx + 2, cy + 1, 9)
            put(px, (cx + 2) % 16, (cy + 5) % 16, 11)  # 一点星核（错开一格）
    return im


# ── X5 冷却环纹：从外往内的同心带（铸块从外往内凝固）
def x5():
    im, px = new()
    for y in range(16):
        for x in range(16):
            d = min(x, y, 15 - x, 15 - y)              # 到边缘的层数
            put(px, x, y, [10, 9, 8, 6, 9, 8, 7, 5][d % 8])
    return im


# ── X6 细密编织：1px 交错铺满（碳纤维布）
def x6():
    im, px = new()
    for y in range(16):
        for x in range(16):
            on = ((x + y) % 2 == 0)
            put(px, x, y, 9 if on else 7)
    return im


VARIANTS = [("X1_锻打纹", x1), ("X2_大块砾岩", x2), ("X3_铸面倒角", x3),
            ("X4_星辉点阵", x4), ("X5_冷却环纹", x5), ("X6_细密编织", x6)]

tiles = []
for name, fn in VARIANTS:
    im = fn()
    im.save(os.path.join(OUT, name.split("_")[0] + "_16.png"))
    im.resize((128, 128), Image.NEAREST).save(os.path.join(OUT, name.split("_")[0] + "_128.png"))
    tiles.append((name, im))
    print("  %-16s 16 / 128" % name)

UP1, UP2, PAD, cols = 6, 3, 10, 3
S1, S2 = 16 * UP1, 16 * UP2 * 2
CK = [(0x33, 0x30, 0x2C, 255), (0x28, 0x26, 0x23, 255)]
rows = (len(tiles) + cols - 1) // cols

sheet = Image.new("RGBA", (cols * S1 + (cols + 1) * PAD, rows * (S1 + PAD) + PAD),
                  (0x1A, 0x18, 0x16, 255))
for i, (name, im) in enumerate(tiles):
    c, r = i % cols, i // cols
    x, y = PAD + c * (S1 + PAD), PAD + r * (S1 + PAD)
    for by in range(0, S1, 16):
        for bx in range(0, S1, 16):
            sheet.paste(Image.new("RGBA", (16, 16), CK[(bx // 16 + by // 16) % 2]), (x + bx, y + by))
    sheet.alpha_composite(im.resize((S1, S1), Image.NEAREST), (x, y))
sheet.save(os.path.join(OUT, "_单张对比.png"))

ts = Image.new("RGBA", (cols * S2 + (cols + 1) * PAD, rows * S2 + (rows + 1) * PAD),
               (0x1A, 0x18, 0x16, 255))
for i, (name, im) in enumerate(tiles):
    c, r = i % cols, i // cols
    x, y = PAD + c * (S2 + PAD), PAD + r * (S2 + PAD)
    unit = im.resize((16 * UP2, 16 * UP2), Image.NEAREST)
    for ty in range(2):
        for tx in range(2):
            ts.alpha_composite(unit, (x + tx * 16 * UP2, y + ty * 16 * UP2))
ts.save(os.path.join(OUT, "_2x2平铺对比.png"))
print("对比 -> 预览/块外观3/_单张对比.png 与 _2x2平铺对比.png")
