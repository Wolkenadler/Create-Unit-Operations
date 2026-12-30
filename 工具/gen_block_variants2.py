# -*- coding: utf-8 -*-
"""基岩合金块 —— 第二轮（用户 2026-10-03：「块的你再改改，刚才的都不行」）。

## 🔴 第一轮为什么全不行（方向性错误，不是参数问题）

回头读用户最初那句：「块的话我要的是那种**和原版块类似的感觉**」。

而**原版材料块**（`iron_block` / `gold_block` / `netherite_block` / `diamond_block`）
**根本没有分缝、没有铆钉、没有十字、没有斜纹** —— 它们是
**一块均匀的材料**，表面只有**极低对比的、规则的微纹**。

第一轮六版**全都在加"结构"**（十字 / 井字 / 铆钉圈 / 斜纹 / 碎斑分格）
⇒ 那读作「**一个机器部件**」，不是「**一种材料**」。方向错了，每一版都会被打回。

## 第二轮的做法

**全部做成"均匀材料面"**，而且**直接拿原版那几块的真实骨架当参照**
（这正是"和原版块类似的感觉"的字面兑现）：

| 版 | 骨架来源 | 说明 |
|---|---|---|
| W1 | **Create `industrial_iron_block`** | 它内部是**周期 2~4px 的规则图案**（本工程一直拿它当"材质感"的范本）|
| W2 | **原版 `iron_block`** | 最干净的一块（孤立像素率 0.0547）|
| W3 | **原版 `netherite_block`** | 低对比暗斑 |
| W4 | **原版 `diamond_block`** | 有"宝石面"式的分区 |
| W5 | 自绘：**水平细纹 + 上下渐变** | 最朴素的"一块材料" |
| W6 | 自绘：**2x2 交错微纹** | Create 那种规则感的手绘版 |

🔴 **三条共同铁律**：
  ① **无分缝 / 无铆钉 / 无符号** —— 它是材料，不是机器部件。
  ② 🔴 **窄窗口映射**（`body_min`/`body_max`）：原版这几块的色域很窄，
     摊到全色阶会把细纹**放大成强条纹**（第一轮栽过，出来是黄白横条）。关掉 `spec`。
  ③ **对称**（用户前面定过「纹理要对称」）—— 微纹对比很低，镜像轴看不出来。

每版都出**单张 + 2x2 平铺**。
"""
import io
import os
import sys
import zipfile
import collections

from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "块外观2")
os.makedirs(OUT, exist_ok=True)
MC = os.path.expanduser("~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")
CR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

RAMPS = {
    "V4": [(0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39), (0x35, 0x3E, 0x4B),
           (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76), (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD),
           (0xA6, 0xB6, 0xC9), (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8)],
}
RAMP = [tuple(c) + (255,) for c in RAMPS["V4"]]


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def load(jar, path):
    return Image.open(io.BytesIO(zipfile.ZipFile(jar).read(path))).convert("RGBA")


def remap(src, body_min, body_max, spec=None, symmetric=True):
    """🔴 色号排名映射 + **窄窗口**（防拉伸）+ 可选对称。"""
    px = src.load()
    tones = sorted({px[x, y][:3] for y in range(16) for x in range(16)
                    if px[x, y][3] > 0}, key=lum)
    n = len(tones)
    tbl = {}
    for i, t in enumerate(tones):
        if spec is not None and i == n - 1 and n >= 3:
            k = spec
        elif n <= 1:
            k = body_min
        else:
            k = body_min + int(round(i * (body_max - body_min) / (n - 1)))
        tbl[t] = RAMP[max(0, min(len(RAMP) - 1, k))]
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
                l, r_ = op[x, y], op[15 - x, y]
                if l[3] == 0 and r_[3] == 0:
                    continue
                c = l if l[3] > 0 else r_
                v = (c[0], c[1], c[2], max(l[3], r_[3]))
                op[x, y] = v
                op[15 - x, y] = v
    return out


# ── W1 Create 的 industrial_iron_block（规则纹的范本）
def w1():
    return remap(load(CR, "assets/create/textures/block/industrial_iron_block.png"),
                 5, 10, spec=None)


# ── W2 原版 iron_block（最干净的一块）
def w2():
    return remap(load(MC, "assets/minecraft/textures/block/iron_block.png"),
                 0, 7, spec=None)


# ── W3 原版 netherite_block（低对比暗斑）
def w3():
    return remap(load(MC, "assets/minecraft/textures/block/netherite_block.png"),
                 3, 10, spec=None)


# ── W4 原版 diamond_block（宝石面式分区）
def w4():
    return remap(load(MC, "assets/minecraft/textures/block/diamond_block.png"),
                 2, 9, spec=None)


# ── W5 自绘：水平细纹 + 上下渐变（最朴素的"一块材料"）
def w5():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y in range(16):
        base = 9 - (y * 2) // 15          # 上亮下暗，只有 2 档差
        for x in range(16):
            k = base - (1 if (y % 3 == 0) else 0)   # 每 3 行一道细纹
            c = RAMP[max(0, min(len(RAMP) - 1, k))]
            px[x, y] = (c[0], c[1], c[2], 255)
    return im


# ── W6 自绘：2x2 交错微纹（Create 那种规则感）
def w6():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y in range(16):
        for x in range(16):
            k = 9 if ((x // 2) + (y // 2)) % 2 == 0 else 8
            c = RAMP[k]
            px[x, y] = (c[0], c[1], c[2], 255)
    return im


VARIANTS = [("W1_Create铸铁纹", w1), ("W2_原版铁块", w2), ("W3_原版下界合金块", w3),
            ("W4_原版钻石块", w4), ("W5_水平细纹", w5), ("W6_交错微纹", w6)]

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

tw = cols * S2 + (cols + 1) * PAD
th = rows * S2 + (rows + 1) * PAD
ts = Image.new("RGBA", (tw, th), (0x1A, 0x18, 0x16, 255))
for i, (name, im) in enumerate(tiles):
    c, r = i % cols, i // cols
    x, y = PAD + c * (S2 + PAD), PAD + r * (S2 + PAD)
    unit = im.resize((16 * UP2, 16 * UP2), Image.NEAREST)
    for ty in range(2):
        for tx in range(2):
            ts.alpha_composite(unit, (x + tx * 16 * UP2, y + ty * 16 * UP2))
ts.save(os.path.join(OUT, "_2x2平铺对比.png"))
print("对比 -> 预览/块外观2/_单张对比.png 与 _2x2平铺对比.png")
