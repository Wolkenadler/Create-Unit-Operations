# -*- coding: utf-8 -*-
"""基岩合金块 —— 第四轮：**围绕 W1 精修**。

## 为什么往回走

用户 2026-10-03 看完第三轮说：「**现在的还不如上一版第一行第一个呢**」。
⇒ 上一版（第二轮 `块外观2`）**第一行第一个 = W1（Create `industrial_iron_block` 的纹样映射）**
⇒ **那才是他要的基准**，第三轮六个新概念全是**偏离**。

## 这一轮的做法：**不动纹样，只动映射**

W1 的**纹样**来自 Create 的 `industrial_iron_block`（本工程一直拿它当"材质感"的范本：
内部是**周期 2~4px 的规则图案**，不是随机噪点）。
它和本合金的**色板**是靠**色号排名映射 + 窄窗口**接上的 —— 而窗口开在哪、开多宽，
决定了它看起来是"白亮"还是"灰暗"、是"细腻"还是"对比强"。

🔴 **所以这一轮只调那个窗口**（外加两个叠加项），**纹样一个字都不动**：

| 版 | 窗口 / 叠加 | 想解决什么 |
|---|---|---|
| Y1 | `body 5..10`（= W1 原样，**基准**）| 对照用；后面几版都跟它比 |
| Y2 | `body 7..11`（更亮、更白）| 想让它更接近护甲/锭那个亮白 |
| Y3 | `body 3..10`（跨度更宽）| 想让规则纹更看得清 |
| Y4 | W1 + **星辉点**（每 5px 一点）| 把"星锻"掺进去一点 |
| Y5 | W1 + **上下渐变** | 给一整片墙加一点方向感 |
| Y6 | W1 + **左右对称** | 复核用户前面那句「纹理要对称」到底要不要管块 |

每版都出**单张 + 2x2 平铺**。
"""
import io
import os
import sys
import zipfile

from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "块外观4")
os.makedirs(OUT, exist_ok=True)
CR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

R = [(0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39), (0x35, 0x3E, 0x4B),
     (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76), (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD),
     (0xA6, 0xB6, 0xC9), (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8)]
SRC = Image.open(io.BytesIO(
    zipfile.ZipFile(CR).read("assets/create/textures/block/industrial_iron_block.png"))).convert("RGBA")


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def base(bmin, bmax, symmetric=False):
    """W1 的映射：色号排名 -> ramp 的 [bmin, bmax] 窗口。纹样来自 Create 的铸铁块。"""
    px = SRC.load()
    tones = sorted({px[x, y][:3] for y in range(16) for x in range(16)
                    if px[x, y][3] > 0}, key=lum)
    n = len(tones)
    tbl = {}
    for i, t in enumerate(tones):
        k = bmin if n == 1 else bmin + int(round(i * (bmax - bmin) / (n - 1)))
        tbl[t] = R[max(0, min(len(R) - 1, k))]
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    op = out.load()
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            c = tbl[(r, g, b)]
            op[x, y] = (c[0], c[1], c[2], a)
    if symmetric:
        for y in range(16):
            for x in range(8):
                l, rr = op[x, y], op[15 - x, y]
                if l[3] == 0 and rr[3] == 0:
                    continue
                c = l if l[3] > 0 else rr
                v = (c[0], c[1], c[2], max(l[3], rr[3]))
                op[x, y] = v
                op[15 - x, y] = v
    return out


def star_dots(im):
    px = im.load()
    for cy in range(0, 16, 5):
        for cx in range(0, 16, 5):
            x, y = (cx + 2) % 16, (cy + 2) % 16
            c = R[11]
            px[x, y] = (c[0], c[1], c[2], 255)
    return im


def shade(im):
    """上下渐变：上亮下暗，只差 1 档 —— 给一整片墙一点方向感。"""
    px = im.load()
    idx = {tuple(c[:3]): i for i, c in enumerate(R)}
    for y in range(16):
        d = 1 if y < 6 else (-1 if y > 10 else 0)
        for x in range(16):
            r, g, b, a = px[x, y]
            i = idx.get((r, g, b))
            if i is None or i + d < 0 or i + d >= len(R):
                continue
            c = R[i + d]
            px[x, y] = (c[0], c[1], c[2], a)
    return im


VARIANTS = [
    ("Y1_基准(W1原样)", lambda: base(5, 10)),
    ("Y2_更亮", lambda: base(7, 11)),
    ("Y3_对比更宽", lambda: base(3, 10)),
    ("Y4_加星辉点", lambda: star_dots(base(5, 10))),
    ("Y5_加上下渐变", lambda: shade(base(5, 10))),
    ("Y6_左右对称", lambda: base(5, 10, symmetric=True)),
]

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
print("对比 -> 预览/块外观4/_单张对比.png 与 _2x2平铺对比.png")
