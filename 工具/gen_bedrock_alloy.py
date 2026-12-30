# -*- coding: utf-8 -*-
"""
基岩合金（Bedrock Alloy）材质生成器。

## 原料与配色逻辑（用户 2026-10-03 给的）

  人工基岩（中灰噪点，无色相）+ 下界合金（暗棕灰，极低饱和）
  + 下界之星（近白、极淡冷青）+ 现实稀有材料（钨/铱/碳化钨，钢灰银白）
  + 🔴 **稀土**（用户 2026-10-03 追加：「甚至会有稀土」）

  ⇒ 按字面混 = 一坨灰（用户明确警告过「别太灰」）。
  ⇒ 🔴 **分工（两边都对得上现实）**：
     · 人工基岩 / 下界合金 / 钨 / 铱 —— 全是**无色相**的 ⇒ 负责**极暗的基底**（"重"和"黑"）
     · **下界之星**  —— 负责"合金会**发光**"这件事本身
     · 🔴 **稀土**     —— 负责它发**什么颜色**的光。
       现实里稀土就是**微量掺杂**：用量极小，却决定材料显什么色
       （钕玻璃的紫 / 铒玻璃的粉 / 铥的蓝 / 铕的红）。
       ⇒ 视觉上正好是"**暗基体里掺进去的、点状的、高饱和的发光点**"。
  ⇒ 所以**不靠中间调取胜**，靠「**明度两极化**」：
     极暗的基岩炭底 + 稀疏散布的稀土色星辉。

## 形状来源

  **全部形状从原版拿**（minecraft_1.21.1_client.jar）：按亮度重映射到本材料的色阶。
  · 方块用原版 bedrock 的**噪点图案**当遮罩（人工基岩本来就该长成这样）
  · 锭/护甲/工具用原版 netherite 那一套当**轮廓遮罩**
  · 工具的**木柄**按"暖色像素"判据保留（不重映射）—— 与原生工具一致
  ⇒ 这样形状一次到位，我只负责上色与材质。

## 产出

  预览/基岩合金/<色相>/<name>_16.png  与 _128.png
  预览/基岩合金/_色相对比.png
"""
import os
import sys
import io
import zipfile
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "基岩合金")
JAR = os.path.expanduser(
    "~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")

# =====================================================================
# 三套色阶（各 11 档 —— 「材质感来自色阶连续，不是细节堆砌」）
#   下标 0 = 最暗（描边 / 基岩暗斑）  下标 10 = 最亮（星辉）
# =====================================================================
RAMPS = {
    # A · 星白 —— 下界之星的本色。**不发散，最"重"的一版**
    "A_starwhite": [
        (0x10, 0x12, 0x14), (0x18, 0x1B, 0x1E), (0x22, 0x26, 0x2A),
        (0x2E, 0x33, 0x38), (0x3E, 0x44, 0x4A), (0x51, 0x5A, 0x61),
        (0x67, 0x71, 0x7A), (0x82, 0x90, 0x9A), (0xA0, 0xB2, 0xBC),
        (0xC0, 0xD4, 0xDE), (0xDE, 0xEE, 0xF6),
    ],
    # B · 钕（Nd）紫 —— 钕玻璃的紫。现实里最"稀土"的一色（钕铁硼永磁体那个钕）
    # 🔴 饱和度**从上往下递增**：暗段近中性，亮段才出色相 ——
    #    这样"暗基底 + 稀土色星辉"才成立（上一版亮段太白，四版看起来一个样）
    "B_neodymium": [
        (0x10, 0x0E, 0x14), (0x18, 0x16, 0x1E), (0x22, 0x1E, 0x2A),
        (0x2E, 0x28, 0x3A), (0x3E, 0x34, 0x4E), (0x52, 0x44, 0x66),
        (0x6A, 0x56, 0x84), (0x86, 0x6C, 0xA4), (0xA6, 0x86, 0xC4),
        (0xC4, 0xA2, 0xE0), (0xE0, 0xC4, 0xF4),
    ],
    # C · 铒（Er）玫红 —— 铒玻璃的粉（掺铒光纤放大器那个铒）
    "C_erbium": [
        (0x14, 0x10, 0x13), (0x1C, 0x16, 0x1A), (0x27, 0x1E, 0x23),
        (0x35, 0x28, 0x30), (0x47, 0x34, 0x42), (0x5D, 0x44, 0x55),
        (0x78, 0x56, 0x6C), (0x95, 0x6C, 0x86), (0xB4, 0x88, 0xA0),
        (0xD0, 0xA4, 0xBA), (0xE8, 0xC4, 0xD4),
    ],
    # D · 铥（Tm）蓝
    "D_thulium": [
        (0x0E, 0x12, 0x18), (0x15, 0x1B, 0x23), (0x1D, 0x26, 0x2F),
        (0x27, 0x34, 0x3F), (0x34, 0x45, 0x53), (0x46, 0x5A, 0x6B),
        (0x5A, 0x73, 0x86), (0x72, 0x8F, 0xA3), (0x8C, 0xAB, 0xC0),
        (0xA8, 0xC6, 0xDA), (0xC4, 0xDF, 0xF0),
    ],
    # =================================================================
    # E · 🔴 **配方版** —— 由**用户 2026-10-03 给的完整配方**推导，不是挑色相
    #
    #   基体（80% 物理相，**全部无色相**）：
    #     碳化钨（灰白硬质）+ 碳-碳复合材料（黑）+ 铱（银白，从阳极泥来）
    #     + 液态下界合金（**暗棕**，实测 #31292A / #271C1D）
    #   ⇒ 基底 = **暖调暗棕黑 → 银灰**（暖，不是中性灰 —— 中性灰就是"土"）
    #
    #   催化剂（20% 魔幻相，**三色**，实测像素）：
    #     龙息的蓝 #5D8FC2  +  龙息的粉 #DE9DC5  +  下界之星的暖黄白 #FDFFA8
    #   ⇒ 星辉走 VEIN_COLORS["E_recipe"]，**不从这个 ramp 里取**
    #     （ramp 必须单调递增，星辉是三色的、非单调的，混在一起会把
    #        vanilla 的亮部整片染成蓝粉 —— 那就不是 20% 了）
    # =================================================================
    "E_recipe": [
        (0x1A, 0x12, 0x10),   # 0 碳-碳复合材料的黑（暖黑）
        (0x24, 0x1A, 0x17),   # 1
        (0x31, 0x29, 0x2A),   # 2 下界合金本体（**实测色**）
        (0x3D, 0x36, 0x34),   # 3
        (0x4C, 0x4A, 0x48),   # 4 碳化钨 / 铱的银灰
        (0x5E, 0x5D, 0x5C),   # 5
        (0x74, 0x74, 0x75),   # 6
        (0x8C, 0x8C, 0x8E),   # 7
        (0xA6, 0xA6, 0xA9),   # 8 铱的高光
        (0xC2, 0xC2, 0xC6),   # 9
        (0xE0, 0xE0, 0xE4),   # 10
    ],
}

# 🔴 星辉的三色（实测像素；只有 E 用，前四版仍走 ramp[8]/ramp[9]）
#    `core` 画在起点、`edge` 画在延续段 —— 起点是"脉核"，所以用最亮的那个色。
VEIN_COLORS = {
    # 龙息蓝（主脉）48% / 龙息粉 32% / 下界之星暖黄白 20%
    # ⚠️ 20% 那个比例**是刻意的**：配方里魔幻催化剂就是约 20%，
    #    星核（最亮的黄白）占星辉的五分之一，正好对上。
    "E_recipe": [
        ((0x5D, 0x8F, 0xC2, 255), (0x3E, 0x66, 0x91, 255)),   # 龙息蓝
        ((0xDE, 0x9D, 0xC5, 255), (0xA8, 0x6A, 0x93, 255)),   # 龙息粉
        ((0xFD, 0xFF, 0xA8, 255), (0xC2, 0xC4, 0x6E, 255)),   # 星核暖黄白
    ],
}

# =====================================================================
# 原版遮罩
# =====================================================================
_MASKS = {}


def mask(name):
    if name not in _MASKS:
        z = zipfile.ZipFile(JAR)
        _MASKS[name] = Image.open(io.BytesIO(z.read(name))).convert("RGBA")
    return _MASKS[name]


M_BEDROCK = "assets/minecraft/textures/block/bedrock.png"
M_BLOCK = "assets/minecraft/textures/block/netherite_block.png"
M_INGOT = "assets/minecraft/textures/item/netherite_ingot.png"
M_HELMET = "assets/minecraft/textures/item/netherite_helmet.png"
M_PICKAXE = "assets/minecraft/textures/item/netherite_pickaxe.png"
M_LAYER1 = "assets/minecraft/textures/models/armor/netherite_layer_1.png"


def lum(r, g, b):
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def recolor(src, ramp, keep_warm=True, gamma=1.0):
    """按亮度把原版像素重映射到 ramp。
    · keep_warm=True 时，**暖色像素原样保留** —— 那是工具的木柄，
      重映射会把木头染成金属色，和原版工具不是一个物种。"""
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    sp, op = src.load(), out.load()
    n = len(ramp) - 1
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = sp[x, y]
            if a == 0:
                continue
            if keep_warm and (r - b) > 25 and r > g > b:
                op[x, y] = (r, g, b, a)      # 木柄：不动
                continue
            l = lum(r, g, b)
            if gamma != 1.0:
                l = l ** gamma
            i = max(0, min(n, int(round(l * n))))
            c = ramp[i]
            op[x, y] = (c[0], c[1], c[2], a)
    return out


def starveins(img, ramp, density=0.012, seed=7, vein_colors=None):
    """🔴 星辉脉络 —— 本材料的身份。

    **画短条，不是画点**（第一版画点，结果是一片白噪点 —— 那读起来是「噪声」，
    不是「裂纹」）。每条 2~3 px，方向由种子定。

    颜色：默认 ramp[9]/ramp[8]（色阶里饱和度最高的那两档，**不是最亮那档**
    —— 最亮档近白，用它等于把几套色相都画成一个样）。
    传了 `vein_colors` 就用那一组（配方版的三色星辉），按加权轮流取。"""
    w, h = img.size
    px = img.load()
    if vein_colors:
        # 按出现顺序摊开成一个长列表，实现加权（列表里重的色多写几次）
        pool = []
        for i, (core, edge) in enumerate(vein_colors):
            pool.extend([i] * (3 if i == 0 else 2 if i == 1 else 1))
        picks = [vein_colors[i] for i in pool]
    else:
        picks = [(ramp[9], ramp[8])]
    s = seed
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            s = (s * 1103515245 + 12345) & 0x7FFFFFFF
            if (s / 0x7FFFFFFF) >= density:
                continue
            if lum(r, g, b) >= 0.42:          # 只在**暗底**上长脉络
                continue
            core, edge = picks[s % len(picks)]
            n = 2 + ((s >> 3) % 2)             # 2~3 px
            dx, dy = (1, 0) if (s & 64) else (1, 1)   # 横条 / 斜下
            for k in range(n):
                xx, yy = x + dx * k, y + dy * k
                if not (0 <= xx < w and 0 <= yy < h):
                    break
                cr, cg, cb, ca = px[xx, yy]
                if ca == 0:
                    break
                c = core if k == 0 else edge
                px[xx, yy] = (c[0], c[1], c[2], ca)
    return img


def make(name, ramp, vein_density, variant):
    """纱：一份原版遮罩 -> 一份本材料"""
    if name == "block":
        base = mask(M_BEDROCK)                 # 人工基岩就该长成基岩的样子
    elif name == "block_solid":
        base = mask(M_BLOCK)
    elif name == "ingot":
        base = mask(M_INGOT)
    elif name == "helmet":
        base = mask(M_HELMET)
    elif name == "pickaxe":
        base = mask(M_PICKAXE)
    elif name == "armor_layer":
        base = mask(M_LAYER1)
    else:
        raise ValueError(name)
    im = recolor(base, ramp)
    if vein_density > 0:
        starveins(im, ramp, density=vein_density,
                  vein_colors=VEIN_COLORS.get(variant))
    return im


# 🔴 脉络密度**按件分**：方块是 16x16 满幅，可以密一点；
#    物品只有几个像素宽，同样的密度会糊成一团噪点。
VEIN = {"block": 0.014, "block_solid": 0.011, "ingot": 0.005,
        "helmet": 0.005, "pickaxe": 0.005, "armor_layer": 0.006}

VARIANTS = [
    ("A_starwhite", VEIN["block"]),
    ("B_neodymium", VEIN["block"]),
    ("C_erbium", VEIN["block"]),
    ("D_thulium", VEIN["block"]),
    ("E_recipe", VEIN["block"]),
]

PIECES = [("block", "方块"), ("ingot", "锭"), ("helmet", "头盔"), ("pickaxe", "镐")]

os.makedirs(OUT, exist_ok=True)
sheets = {}
for vname, density in VARIANTS:
    ramp = [tuple(c) + (255,) for c in RAMPS[vname]]
    d = os.path.join(OUT, vname)
    os.makedirs(d, exist_ok=True)
    imgs = []
    for pname, _ in PIECES:
        im = make(pname, ramp, VEIN[pname], vname)
        im.save(os.path.join(d, pname + "_16.png"))
        im.resize((im.width * 8, im.height * 8), Image.NEAREST).save(
            os.path.join(d, pname + "_128.png"))
        imgs.append((pname, im))
        print("  %-12s %-10s %dx%d" % (vname, pname, im.width, im.height))
    sheets[vname] = imgs

# ── 色相对比表：三行（每行一个色相，四件并排）────────────────────────
UP = 6
PAD = 6
cw = 16 * UP
cols = len(PIECES)
W_ = cols * cw + (cols + 1) * PAD
H_ = len(VARIANTS) * (cw + PAD) + PAD
sheet = Image.new("RGBA", (W_, H_), (0x2A, 0x27, 0x23, 255))
for ri, (vname, _) in enumerate(VARIANTS):
    y = PAD + ri * (cw + PAD)
    for ci, (pname, im) in enumerate(sheets[vname]):
        x = PAD + ci * (cw + PAD)
        for by in range(0, cw, 16):
            for bx in range(0, cw, 16):
                col = ((0x45, 0x40, 0x39, 255) if ((bx // 16 + by // 16) % 2 == 0)
                       else (0x35, 0x31, 0x2C, 255))
                sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
        sheet.alpha_composite(im.resize((cw, cw), Image.NEAREST), (x, y))
sheet.save(os.path.join(OUT, "_色相对比.png"))
print("色相对比 -> 预览/基岩合金/_色相对比.png")
