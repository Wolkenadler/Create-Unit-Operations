# -*- coding: utf-8 -*-
"""
基岩合金**配方里那批中间材料**的贴图（用户 2026-10-03 给的配方）。

配方（80% 物理相 + 20% 魔幻催化剂）：

  物理相                            魔幻相（约 20%）
  ─────────────────────────         ─────────────────────
  碳化钨 Tungsten Carbide            液态下界之星（超越物理规则的能量）
  碳-碳复合材料 Carbon-Carbon        龙息浓缩液（空间稳定性）
  铱 Iridium（从阳极泥提取）
  熔融下界合金（浸渍成基体）

## 🔴 设计判据：**每件材料必须"一眼分得开"**

JEI 里十几件中间物并排，玩家要在半秒内认出来。
⇒ 每件材料给一组「**色相 + 纹理语言**」，两者都不许撞：

  | 材料 | 色相 | 纹理语言 |
  |---|---|---|
  | 碳化钨 | 冷灰白 | **细密的硬质晶粒**（硬质合金的烧结晶粒）|
  | 碳-碳复合材料 | 暖黑 | 🔴 **编织纹**（碳纤维布，这是它唯一的识别特征）|
  | 铱 | 冷银白，**比碳化钨更亮更"镜面"** | 致密、高反光 |
  | 人工基岩 | 中灰（基岩的乱斑）| 混乱噪点 —— 与原版 bedrock 同源 |
  | 熔融下界合金 | 暗棕金，熔融 | 流动的亮暗带 |
  | 液态下界之星 | 白黄 + 青 | 星芒 + 流光 |
  | 龙息浓缩液 | **蓝 + 粉双色** | 两色分层 |

## 形状来源
  锭 / 块 用原版遮罩（netherite_ingot / bedrock）按亮度重映射；
  板 / 粉 / 流体是程序画的（原版没有对应形状）。

产出：预览/材料/<name>_16.png + _128.png，以及 _材料总表.png
"""
import os
import sys
import io
import zipfile
from PIL import Image, ImageDraw

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "材料")
JAR = os.path.expanduser(
    "~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")
S = 16
UP = 8

_z = zipfile.ZipFile(JAR)


def vmask(path):
    return Image.open(io.BytesIO(_z.read(path))).convert("RGBA")


M_INGOT = "assets/minecraft/textures/item/netherite_ingot.png"
M_BEDROCK = "assets/minecraft/textures/block/bedrock.png"


def lum(r, g, b):
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def recolor(src, ramp, keep_warm=False):
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    sp, op = src.load(), out.load()
    n = len(ramp) - 1
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = sp[x, y]
            if a == 0:
                continue
            if keep_warm and (r - b) > 25 and r > g > b:
                op[x, y] = (r, g, b, a)
                continue
            i = max(0, min(n, int(round(lum(r, g, b) * n))))
            c = ramp[i]
            op[x, y] = (c[0], c[1], c[2], a)
    return out


def grain(img, ramp, density=0.30, lo=0.15, hi=0.55, seed=11):
    """晶粒：在暗底上按确定性伪随机铺**中间档**的颗粒 —— 硬质材料的"砂"感。
    与 starveins 不同，它用中间档而不是最亮档 ⇒ 读起来是"材质"不是"发光"。"""
    w, h = img.size
    px = img.load()
    s = seed
    n = len(ramp) - 1
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            s = (s * 1103515245 + 12345) & 0x7FFFFFFF
            l = lum(r, g, b)
            if l < lo or l > hi or (s / 0x7FFFFFFF) >= density:
                continue
            k = 6 + (s % 3)                 # 抬高档位（不越顶）
            k = min(n, k)
            c = ramp[k]
            px[x, y] = (c[0], c[1], c[2], a)
    return img


def weave(img, dark, light, lo=0.20, hi=0.62):
    """🔴 编织纹 —— 碳-碳复合材料的唯一识别特征（碳纤维布是**织**出来的）。
    2x2 的经纬交错：偶数格亮、奇数格暗。

    🔴 **只在中间档上织**（`lo`/`hi` 卡住）：第一版没卡界，
    把**描边和最亮档也织了** ⇒ 整件变成一个没有轮廓的黑糊（自测一眼就看出来）。
    描边（暗）和高光（亮）必须保留 —— 它们是形状本身。"""
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            l = lum(r, g, b)
            if l < lo or l > hi:
                continue                     # 描边 / 高光：不动
            on = ((x // 2) + (y // 2)) % 2 == 0
            c = light if on else dark
            px[x, y] = (c[0], c[1], c[2], a)
    return img


# =====================================================================
# 一 · 固态材料
# =====================================================================
def tungsten_carbide():
    """碳化钨：冷灰白 + 细密晶粒。硬质合金 = 烧结的碳化钨晶粒 + 钴粘结相。"""
    ramp = [(0x1C, 0x1E, 0x21), (0x28, 0x2B, 0x2F), (0x36, 0x39, 0x3E),
            (0x46, 0x49, 0x4F), (0x58, 0x5C, 0x62), (0x6C, 0x70, 0x77),
            (0x82, 0x87, 0x8E), (0x9A, 0x9F, 0xA6), (0xB4, 0xB9, 0xC0),
            (0xCE, 0xD3, 0xD9), (0xE6, 0xEA, 0xEF)]
    return grain(recolor(vmask(M_INGOT), ramp), ramp, density=0.34)


def iridium():
    """铱：比碳化钨**更亮更镜面**（高反光 + 极高密度）。
    与碳化钨的分界靠**亮度**：铱整体高一档、且晶粒少（镜面不显砂）。"""
    ramp = [(0x20, 0x23, 0x27), (0x2E, 0x32, 0x37), (0x3F, 0x44, 0x4A),
            (0x52, 0x58, 0x5F), (0x68, 0x6F, 0x77), (0x80, 0x88, 0x91),
            (0x9A, 0xA3, 0xAC), (0xB6, 0xBF, 0xC8), (0xD2, 0xDA, 0xE2),
            (0xEC, 0xF2, 0xF8), (0xFF, 0xFF, 0xFF)]
    return grain(recolor(vmask(M_INGOT), ramp), ramp, density=0.10)


def carbon_carbon():
    """碳-碳复合材料：暖黑 + **编织纹**。"""
    ramp = [(0x14, 0x12, 0x12), (0x1D, 0x1A, 0x1A), (0x27, 0x23, 0x22),
            (0x33, 0x2E, 0x2C), (0x41, 0x3B, 0x38), (0x51, 0x4A, 0x46),
            (0x63, 0x5B, 0x56), (0x77, 0x6E, 0x68), (0x8D, 0x83, 0x7C),
            (0xA5, 0x9A, 0x92), (0xBF, 0xB3, 0xAA)]
    im = recolor(vmask(M_INGOT), ramp)
    # 编织纹只上中间档，保住描边与高光（对比拉大一点，否则织了看不出来）
    return weave(im, (0x1A, 0x17, 0x17, 255), (0x51, 0x48, 0x44, 255))


def artificial_bedrock():
    """人工基岩：**与原版 bedrock 同源**的乱斑（它就是人造的基岩），
    但比原版**稍暖、稍亮**一点 —— 它是"造"出来的，不是天然的。"""
    ramp = [(0x2A, 0x28, 0x26), (0x3A, 0x38, 0x35), (0x4A, 0x47, 0x43),
            (0x5B, 0x57, 0x52), (0x6D, 0x68, 0x62), (0x80, 0x7A, 0x73),
            (0x94, 0x8D, 0x85), (0xA8, 0xA0, 0x97), (0xBD, 0xB4, 0xAA),
            (0xD2, 0xC8, 0xBD), (0xE8, 0xDD, 0xD1)]
    return recolor(vmask(M_BEDROCK), ramp)


def rare_earth():
    """稀土精矿：**粉状**（现实里稀土就是矿粉/氧化物粉）。
    形状是程序画的：一小堆粉末（圆顶 + 颗粒）。色相先用**钕紫**。"""
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # 堆：一个扁圆顶
    d.ellipse([1, 8, 14, 15], fill=(0x2A, 0x22, 0x36, 255))       # 外描边（暖炭偏紫）
    d.ellipse([2, 9, 13, 14], fill=(0x6E, 0x5A, 0x8C, 255))       # 本体
    d.ellipse([3, 9, 11, 12], fill=(0x96, 0x7E, 0xB4, 255))       # 受光面
    d.ellipse([4, 9, 8, 10], fill=(0xC4, 0xA6, 0xDC, 255))        # 高光
    # 颗粒（确定性）
    s = 5
    px = im.load()
    for _ in range(26):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        x = 2 + (s % 12)
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        y = 9 + (s % 5)
        r, g, b, a = px[x, y]
        if a == 0:
            continue
        c = [(0xE0, 0xC4, 0xF4, 255), (0x6E, 0x5A, 0x8C, 255)][s % 2]
        px[x, y] = c
    return im


# =====================================================================
# 二 · 流体（still + flow + mcmeta）
# =====================================================================
def fluid(name, ramp, bands, seed=3):
    """流体贴图：16x16 的 still + flow + mcmeta（frametime 2，与已有的 coolant 一致）。
    `bands` = 流动带的高度与亮度差 —— 熔融体必须有**明暗带**才像"在流动"。"""
    still = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = still.load()
    s = seed
    for y in range(S):
        for x in range(S):
            s = (s * 1103515245 + 12345) & 0x7FFFFFFF
            band = int((y * bands) % len(ramp))
            jitter = (s % 3) - 1
            k = max(0, min(len(ramp) - 1, band + jitter))
            c = ramp[k]
            px[x, y] = (c[0], c[1], c[2], 255)
    flow = still.rotate(0)                 # 占位：真做时按流体方向另画
    return still, flow


FLUIDS = {
    # 熔融下界合金 —— 暗棕金，熔融
    "liquid_netherite": [
        (0x33, 0x22, 0x1A), (0x4A, 0x31, 0x22), (0x63, 0x42, 0x2A),
        (0x7E, 0x55, 0x33), (0x9A, 0x69, 0x3C), (0xB6, 0x7E, 0x46),
        (0xD2, 0x96, 0x52), (0xE8, 0xB0, 0x68),
    ],
    # 液态下界之星 —— 星核的黄白 + 冷青的辉。
    # 🔴 暗端必须够暗：第一版整条几乎全白，读起来像**冰**不像"熔融的星"。
    #    星的亮度是**对比**出来的，不是"整体调亮"出来的。
    "liquid_nether_star": [
        (0x1E, 0x2E, 0x33), (0x2E, 0x46, 0x4A), (0x44, 0x62, 0x64),
        (0x5E, 0x80, 0x80), (0x7C, 0x9E, 0x9A), (0x9E, 0xBC, 0xB4),
        (0xC6, 0xDA, 0xC6), (0xEE, 0xF0, 0xB4), (0xFD, 0xFF, 0xA8),
    ],
    # 龙息浓缩液 —— 蓝 + 粉双色
    "dragon_breath_concentrate": [
        (0x2E, 0x47, 0x61), (0x3E, 0x66, 0x91), (0x5D, 0x8F, 0xC2),
        (0x8F, 0xAE, 0xD4), (0xB3, 0xCF, 0xEC), (0xDE, 0x9D, 0xC5),
        (0xE8, 0xB8, 0xD6), (0xEE, 0xD2, 0xE6),
    ],
}

# =====================================================================
# 渲染
# =====================================================================
SOLIDS = [
    ("tungsten_carbide", tungsten_carbide, "碳化钨"),
    ("carbon_carbon", carbon_carbon, "碳-碳复合材料"),
    ("iridium", iridium, "铱"),
    ("artificial_bedrock", artificial_bedrock, "人工基岩"),
    ("rare_earth", rare_earth, "稀土精矿"),
]

os.makedirs(OUT, exist_ok=True)
tiles = []

for name, fn, cn in SOLIDS:
    im = fn()
    im.save(os.path.join(OUT, name + "_16.png"))
    im.resize((S * UP, S * UP), Image.NEAREST).save(os.path.join(OUT, name + "_128.png"))
    tiles.append((cn, im))
    print("  %-22s %s" % (name, cn))

for name, ramp in FLUIDS.items():
    r = [tuple(c) + (255,) for c in ramp]
    still, flow = fluid(name, r, bands=1.7)
    still.save(os.path.join(OUT, name + "_still_16.png"))
    still.resize((S * UP, S * UP), Image.NEAREST).save(os.path.join(OUT, name + "_still_128.png"))
    flow.save(os.path.join(OUT, name + "_flow_16.png"))
    import json
    json.dump({"animation": {"frametime": 2}},
              open(os.path.join(OUT, name + "_still_16.png.mcmeta"), "w", newline="\n"))
    # 流体用 3 个副本拼一格展示（省得看不清流动）
    strip = Image.new("RGBA", (S * 3, S), (0, 0, 0, 0))
    for i in range(3):
        strip.alpha_composite(still, (i * S, 0))
    tiles.append((name.replace("liquid_", "液态").replace("_concentrate", "浓缩液")
                  .replace("dragon_breath", "龙息"), strip))
    print("  %-22s 流体（still + flow + mcmeta）" % name)

# 材料总表
PAD = 6
cw = 16 * UP
cols = 4
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGBA", (cols * cw + (cols + 1) * PAD, rows * cw + (rows + 1) * PAD),
                  (0x2A, 0x27, 0x23, 255))
for i, (cn, im) in enumerate(tiles):
    r, c = divmod(i, cols)
    x = PAD + c * (cw + PAD)
    y = PAD + r * (cw + PAD)
    for by in range(0, cw, 16):
        for bx in range(0, cw, 16):
            col = ((0x45, 0x40, 0x39, 255) if ((bx // 16 + by // 16) % 2 == 0)
                   else (0x35, 0x31, 0x2C, 255))
            sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
    w = im.width * UP // (3 if im.width == 48 else 1)
    sheet.alpha_composite(im.resize((im.width * UP, im.height * UP), Image.NEAREST), (x, y))
sheet.save(os.path.join(OUT, "_材料总表.png"))
print("材料总表 -> 预览/材料/_材料总表.png")
