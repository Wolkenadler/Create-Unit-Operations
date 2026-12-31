# -*- coding: utf-8 -*-
"""基岩合金块 —— 第五轮：**Y2 的配色 + 更纯粹的纹理**。

用户 2026-10-03：「**第一行第二个的配色，然后我想让纹理纯粹一点可以吗**」

- 「第一行第二个」= 第四轮的 **Y2**（更亮更白那版）⇒ 用它那套配色 ✓
- 「纹理纯粹一点」= **更干净、更少繁杂** ⇒ 两手：
  ① **把源色阶量化**（Create 铸铁块有 10 档灰，压成 2~4 档 ⇒ 面更"整"）；
  ② **抹掉孤立单像素**（去噪 —— 那些一格一格的偶然点正是"不纯粹"的来源）。

🔴 顺手修一个隐患：Y2 原来的窗口是 `body 7..11`，而 **`ramp[11]` 是那颗「星核黄」** ——
那是**护甲/工具上用来点"星辉"的一档**，**块不该用它**（用了整块材料就掺了黄）。
⇒ 窗口压到 **`7..10`**（四个冷白档，一个黄都不带）。
"""
import io
import os
import sys
import zipfile

from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "块外观5")
os.makedirs(OUT, exist_ok=True)
CR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

R = [(0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39), (0x35, 0x3E, 0x4B),
     (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76), (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD),
     (0xA6, 0xB6, 0xC9), (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8)]
SRC = Image.open(io.BytesIO(
    zipfile.ZipFile(CR).read("assets/create/textures/block/industrial_iron_block.png"))).convert("RGBA")
BMIN, BMAX = 7, 10          # Y2 的配色，但**把黄那一档挡在外面**


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def build(levels, denoise=False, shade=0):
    """levels = 把源压成几档（None = 不压，逐色映射＝基准）。"""
    px = SRC.load()
    tones = sorted({px[x, y][:3] for y in range(16) for x in range(16)
                    if px[x, y][3] > 0}, key=lum)
    n = len(tones)
    tbl = {}
    if levels is None:
        for i, t in enumerate(tones):
            k = BMIN if n == 1 else BMIN + int(round(i * (BMAX - BMIN) / (n - 1)))
            tbl[t] = k
    else:
        for i, t in enumerate(tones):
            g = 0 if n == 1 else int(i * levels // n)          # 0..levels-1
            k = BMIN if levels == 1 else BMIN + int(round(g * (BMAX - BMIN) / (levels - 1)))
            tbl[t] = k

    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    op = out.load()
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            k = tbl[(r, g, b)]
            c = R[max(0, min(len(R) - 1, k))]
            op[x, y] = (c[0], c[1], c[2], a)

    if denoise:
        # 抹掉"四个邻居都和自己不同"的孤立像素 -> 取邻居里最常见的档
        idx = {tuple(c[:3]): i for i, c in enumerate(R)}
        for _ in range(2):                                     # 跑两遍，抹干净一点
            snapshot = [[op[x, y] for x in range(16)] for y in range(16)]
            for y in range(16):
                for x in range(16):
                    cur = idx.get(snapshot[y][x][:3])
                    if cur is None:
                        continue
                    nb = []
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < 16 and 0 <= yy < 16:
                            i = idx.get(snapshot[yy][xx][:3])
                            if i is not None:
                                nb.append(i)
                    if len(nb) < 2:
                        continue
                    if all(i != cur for i in nb):
                        from collections import Counter
                        k = Counter(nb).most_common(1)[0][0]
                        c = R[k]
                        op[x, y] = (c[0], c[1], c[2], 255)

    if shade:
        # 上下渐变（shade = 档差），上亮下暗
        idx = {tuple(c[:3]): i for i, c in enumerate(R)}
        for y in range(16):
            d = shade if y < 5 else (-shade if y > 10 else 0)
            for x in range(16):
                r, g, b, a = op[x, y]
                i = idx.get((r, g, b))
                if i is None or not (0 <= i + d < len(R)):
                    continue
                c = R[i + d]
                op[x, y] = (c[0], c[1], c[2], a)
    return out


VARIANTS = [
    ("Z1_基准(逐色映射)", lambda: build(None)),
    ("Z2_压成4档", lambda: build(4)),
    ("Z3_压成3档", lambda: build(3)),
    ("Z4_压成2档", lambda: build(2)),
    ("Z5_3档+去噪", lambda: build(3, denoise=True)),
    ("Z6_3档+去噪+渐变", lambda: build(3, denoise=True, shade=1)),
]

tiles = []
for name, fn in VARIANTS:
    im = fn()
    im.save(os.path.join(OUT, name.split("_")[0] + "_16.png"))
    im.resize((128, 128), Image.NEAREST).save(os.path.join(OUT, name.split("_")[0] + "_128.png"))
    tiles.append((name, im))
    print("  %-18s 16 / 128" % name)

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
print("对比 -> 预览/块外观5/_单张对比.png 与 _2x2平铺对比.png")
