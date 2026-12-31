# -*- coding: utf-8 -*-
"""基岩合金块 —— **纹理合并**（用户 2026-10-03：「下界合金块你再做个**类似于机械动力的
纹理合并**」）。

## 我读到的意思（先出图，再确认）

🔴 **把「人工基岩的碎斑」和「金属的规则纹」叠成一张**。
这正好**解掉本工程从第一天起就在打架的那个矛盾**：
「**要融入基岩**」↔「**要和原版块类似**」—— 以前我一直当成**二选一**，所以来回翻。

## 两张底图

| 层 | 来源 | 它给什么 |
|---|---|---|
| **基岩层** | 原版 `bedrock` | **碎斑结构**（"人工基岩"的那一面）|
| **金属层** | Create `industrial_iron_block` | **规则微纹**（本工程一直拿它当"材质感"的范本）|

两层都**先各自映射到我们的冷白色板 `ramp[7..10]`**，再按不同策略叠。

## 六种叠法

| 版 | 叠法 |
|---|---|
| M1 | **叠暗**（取两层里更暗的）|
| M2 | **叠亮**（取更亮的）|
| M3 | **均值**（各一半）|
| M4 | **金属为底 + 基岩只压暗**（基岩暗处 −1 档）|
| M5 | **基岩为底 + 金属纹提亮**（金属亮处 +1 档）|
| M6 | **均值 + 只保留强碎斑**（弱碎斑抹平 ⇒ 更清爽）|

🔴 上限一律是 **`ramp[10]`** —— `ramp[11]` 是那颗**星核黄**，块不许用。
"""
import io
import os
import sys
import zipfile

from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "块合并")
os.makedirs(OUT, exist_ok=True)
MC = os.path.expanduser("~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")
CR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

R = [(0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39), (0x35, 0x3E, 0x4B),
     (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76), (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD),
     (0xA6, 0xB6, 0xC9), (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8)]
LO, HI = 7, 10


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def tone_index(jar, path):
    """把一张 16x16 贴图压成 **档位图**（每个像素一个 ramp 下标，落在 [LO, HI]）。"""
    im = Image.open(io.BytesIO(zipfile.ZipFile(jar).read(path))).convert("RGBA")
    px = im.load()
    tones = sorted({px[x, y][:3] for y in range(16) for x in range(16)
                    if px[x, y][3] > 0}, key=lum)
    n = len(tones)
    tbl = {}
    for i, t in enumerate(tones):
        tbl[t] = LO if n == 1 else LO + int(round(i * (HI - LO) / (n - 1)))
    out = [[LO] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            out[y][x] = tbl[(r, g, b)]
    return out


BED = tone_index(MC, "assets/minecraft/textures/block/bedrock.png")
MET = tone_index(CR, "assets/create/textures/block/industrial_iron_block.png")


def render(grid):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y in range(16):
        for x in range(16):
            k = max(0, min(len(R) - 1, grid[y][x]))
            c = R[k]
            px[x, y] = (c[0], c[1], c[2], 255)
    return im


def m1():
    return [[min(BED[y][x], MET[y][x]) for x in range(16)] for y in range(16)]


def m2():
    return [[max(BED[y][x], MET[y][x]) for x in range(16)] for y in range(16)]


def m3():
    return [[round((BED[y][x] + MET[y][x]) / 2) for x in range(16)] for y in range(16)]


def m4():
    """金属为底；基岩比它暗的地方压一档（= 碎斑只在"暗"这一侧露出来）。"""
    return [[MET[y][x] - 1 if BED[y][x] < MET[y][x] else MET[y][x]
             for x in range(16)] for y in range(16)]


def m5():
    """基岩为底；金属比它亮的地方提一档（= 规则纹只在"亮"这一侧露出来）。"""
    return [[min(HI, BED[y][x] + 1) if MET[y][x] > BED[y][x] else BED[y][x]
             for x in range(16)] for y in range(16)]


def m6():
    """均值 + 把"弱碎斑"抹平（两层差 <=1 的地方直接取金属层）。"""
    return [[round((BED[y][x] + MET[y][x]) / 2) if abs(BED[y][x] - MET[y][x]) >= 2
             else MET[y][x] for x in range(16)] for y in range(16)]


VARIANTS = [("M1_叠暗", m1), ("M2_叠亮", m2), ("M3_均值", m3),
            ("M4_金属底+基岩压暗", m4), ("M5_基岩底+金属提亮", m5), ("M6_均值+只留强碎斑", m6)]

tiles = []
for name, fn in VARIANTS:
    im = render(fn())
    im.save(os.path.join(OUT, name.split("_")[0] + "_16.png"))
    im.resize((128, 128), Image.NEAREST).save(os.path.join(OUT, name.split("_")[0] + "_128.png"))
    tiles.append((name, im))
    print("  %-20s 16 / 128" % name)

UP1, UP2, PAD, cols = 6, 3, 10, 3
S1, S2 = 16 * UP1, 16 * UP2 * 2
CK = [(0x33, 0x30, 0x2C, 255), (0x28, 0x26, 0x23, 255)]
rows = (len(tiles) + cols - 1) // cols

sheet = Image.new("RGBA", (cols * S1 + (cols + 1) * PAD, rows * (S1 + PAD) + PAD), (0x1A, 0x18, 0x16, 255))
for i, (name, im) in enumerate(tiles):
    c, r = i % cols, i // cols
    x, y = PAD + c * (S1 + PAD), PAD + r * (S1 + PAD)
    for by in range(0, S1, 16):
        for bx in range(0, S1, 16):
            sheet.paste(Image.new("RGBA", (16, 16), CK[(bx // 16 + by // 16) % 2]), (x + bx, y + by))
    sheet.alpha_composite(im.resize((S1, S1), Image.NEAREST), (x, y))
sheet.save(os.path.join(OUT, "_单张对比.png"))

ts = Image.new("RGBA", (cols * S2 + (cols + 1) * PAD, rows * S2 + (rows + 1) * PAD), (0x1A, 0x18, 0x16, 255))
for i, (name, im) in enumerate(tiles):
    c, r = i % cols, i // cols
    x, y = PAD + c * (S2 + PAD), PAD + r * (S2 + PAD)
    unit = im.resize((16 * UP2, 16 * UP2), Image.NEAREST)
    for ty in range(2):
        for tx in range(2):
            ts.alpha_composite(unit, (x + tx * 16 * UP2, y + ty * 16 * UP2))
ts.save(os.path.join(OUT, "_2x2平铺对比.png"))
print("对比 -> 预览/块合并/_单张对比.png 与 _2x2平铺对比.png")
