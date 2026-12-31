# -*- coding: utf-8 -*-
"""把「基岩合金」的终版资产铺成**能进游戏的**资源树。

产出（全部落在 src/main/resources/assets/unit_operations/）：
  textures/item/<name>.png          物品图标（16x16，直接取 final_*_16）
  textures/block/<name>.png         方块贴图
  textures/models/armor/<name>_layer_1.png / _layer_2.png   **穿戴层**
  models/item/<name>.json           物品模型
  models/block/<name>.json          方块模型
  blockstates/<name>.json           方块状态
"""
import os, sys, io, json, zipfile, shutil
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "预览", "基岩合金v2", "V4_starforged_white")
RES = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MC = os.path.expanduser("~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")
NS = "unit_operations"
_z = zipfile.ZipFile(MC)

# 色板（与 gen_alloy_v2 的 V4 一致）
RAMP = [(0x14,0x17,0x1C),(0x1D,0x22,0x29),(0x28,0x2F,0x39),(0x35,0x3E,0x4B),
        (0x45,0x50,0x5F),(0x58,0x64,0x76),(0x6E,0x7C,0x90),(0x88,0x98,0xAD),
        (0xA6,0xB6,0xC9),(0xC6,0xD4,0xE2),(0xE4,0xEE,0xF6),(0xFD,0xFF,0xA8)]

# 🔴 基岩合金块的**终版贴图**（用户 2026-10-03 定案：第五轮的 Z1）
#    纹样 = Create `industrial_iron_block`（周期 2~4px 的规则图案 —— 本工程一直拿它
#    当"材质感"的范本），**逐色映射**到 `ramp[7..10]`。
#    ⚠️ 上限必须是 **10**，不能到 11 —— `ramp[11]` 是那颗「**星核黄**」，
#       是留给护甲/工具点星辉的；块用了整块材料就掺黄了（Z6 那版就栽在这）。
CR_JAR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")
BLOCK_SRC = "assets/create/textures/block/industrial_iron_block.png"
BLOCK_BMIN, BLOCK_BMAX = 7, 10


def make_block_texture():
    """🔴 **自包含**：自己带色板和 lum。

    ⚠️ 第一版这里用了脚本**后面才定义**的 `lum` / `x` ⇒ `NameError`，
    而且它发生在 `main` 流程里、**整份资源都没铺成**（构建却照样过 —— 因为
    jar 里那份是上一次的旧贴图）。这类"脚本写错了但构建不报错"的坑，
    本工程记过好几次了。⇒ 需要用到的东西就地定义，**不依赖定义顺序**。
    """
    ramp = [(0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39), (0x35, 0x3E, 0x4B),
            (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76), (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD),
            (0xA6, 0xB6, 0xC9), (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8)]

    def l(c):
        return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

    src = Image.open(io.BytesIO(zipfile.ZipFile(CR_JAR).read(BLOCK_SRC))).convert("RGBA")
    sp = src.load()
    tones = sorted({sp[x, y][:3] for y in range(16) for x in range(16)
                    if sp[x, y][3] > 0}, key=l)
    n = len(tones)
    tbl = {}
    for i, t in enumerate(tones):
        k = BLOCK_BMIN if n == 1 else BLOCK_BMIN + int(round(
            i * (BLOCK_BMAX - BLOCK_BMIN) / (n - 1)))
        tbl[t] = ramp[max(0, min(len(ramp) - 1, k))]
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    op = out.load()
    for y in range(16):
        for xx in range(16):
            r, g, b, alpha = sp[xx, y]
            if alpha == 0:
                continue
            c = tbl[(r, g, b)]
            op[xx, y] = (c[0], c[1], c[2], alpha)
    return out


TOOLS = ["pickaxe", "sword", "axe", "shovel", "hoe"]
ARMOR = ["helmet", "chestplate", "leggings", "boots"]


def w(path, text):
    p = os.path.join(RES, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def copy(src, dst):
    p = os.path.join(RES, dst)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    shutil.copy2(src, p)


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def rank_remap(src, ramp):
    px = src.load()
    tones = sorted({px[x, y][:3] for y in range(src.height) for x in range(src.width)
                    if px[x, y][3] > 0}, key=lum)
    n = len(tones)
    tbl = {}
    for i, t in enumerate(tones):
        tbl[t] = ramp[0 if n == 1 else int(round(i * (len(ramp) - 1) / (n - 1)))]
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    op = out.load()
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            c = tbl[(r, g, b)]
            op[x, y] = (c[0], c[1], c[2], a)
    return out


# ── 1. 物品 / 方块贴图
copy(os.path.join(SRC, "final_ingot_16.png"), "textures/item/bedrock_alloy_ingot.png")
# 🔴 块贴图**生成**（不再从预览目录拷 —— 见上面 make_block_texture 的注释）
os.makedirs(os.path.join(RES, "textures/block"), exist_ok=True)
make_block_texture().save(os.path.join(RES, "textures/block/bedrock_alloy_block.png"))
for t in TOOLS:
    copy(os.path.join(SRC, "final_%s_16.png" % t), "textures/item/bedrock_alloy_%s.png" % t)
for a in ARMOR:
    copy(os.path.join(SRC, "final_%s_16.png" % a), "textures/item/bedrock_alloy_%s.png" % a)

# ── 2. 🔴 穿戴层（原版 netherite 的两张 UV 图重映射）
x = [tuple(c) + (255,) for c in RAMP]
for lname, src in (("layer_1", "assets/minecraft/textures/models/armor/netherite_layer_1.png"),
                   ("layer_2", "assets/minecraft/textures/models/armor/netherite_layer_2.png")):
    im = Image.open(io.BytesIO(_z.read(src))).convert("RGBA")
    out = rank_remap(im, x)
    p = os.path.join(RES, "textures/models/armor/%s_%s.png" % ("bedrock_alloy", lname))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    out.save(p)
    print("  穿戴层 %-8s %dx%d" % (lname, im.width, im.height))

# ── 3. 模型 / blockstate
BLOCK = "bedrock_alloy_block"
w("blockstates/%s.json" % BLOCK,
  json.dumps({"variants": {"": {"model": "%s:block/%s" % (NS, BLOCK)}}}, indent=2))
w("models/block/%s.json" % BLOCK,
  json.dumps({"parent": "minecraft:block/cube_all",
              "textures": {"all": "%s:block/%s" % (NS, BLOCK)}}, indent=2))
w("models/item/%s.json" % BLOCK,
  json.dumps({"parent": "%s:block/%s" % (NS, BLOCK)}, indent=2))
w("models/item/bedrock_alloy_ingot.json",
  json.dumps({"parent": "minecraft:item/generated",
              "textures": {"layer0": "%s:item/bedrock_alloy_ingot" % NS}}, indent=2))
for n in ARMOR:
    w("models/item/bedrock_alloy_%s.json" % n,
      json.dumps({"parent": "minecraft:item/generated",
                  "textures": {"layer0": "%s:item/bedrock_alloy_%s" % (NS, n)}}, indent=2))
for n in TOOLS:
    # 工具用 handheld（拿在手里/物品栏的角度与原版一致）
    w("models/item/bedrock_alloy_%s.json" % n,
      json.dumps({"parent": "minecraft:item/handheld",
                  "textures": {"layer0": "%s:item/bedrock_alloy_%s" % (NS, n)}}, indent=2))

print("资源铺完 ->", RES)
for root, _, fs in os.walk(RES):
    for f in fs:
        print("   ", os.path.relpath(os.path.join(root, f), RES).replace("\\", "/"))
