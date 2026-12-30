# -*- coding: utf-8 -*-
"""基岩合金 —— 总预览图（原版对照 + 终版 + 1:1 实际尺寸）"""
import os, sys, io, zipfile
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "基岩合金v2")
MC = os.path.expanduser("~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")
_z = zipfile.ZipFile(MC)
UP = 8
BG = (0x22, 0x20, 0x1E, 255)
PANEL = (0x2E, 0x2B, 0x27, 255)
CHECK_A = (0x45, 0x40, 0x39, 255)
CHECK_B = (0x35, 0x31, 0x2C, 255)

VANILLA = [("assets/minecraft/textures/item/netherite_ingot.png", "ingot"),
           ("assets/minecraft/textures/block/netherite_block.png", "block"),
           ("assets/minecraft/textures/item/netherite_helmet.png", "helmet"),
           ("assets/minecraft/textures/item/netherite_chestplate.png", "chestplate"),
           ("assets/minecraft/textures/item/netherite_leggings.png", "leggings"),
           ("assets/minecraft/textures/item/netherite_boots.png", "boots"),
           ("assets/minecraft/textures/item/netherite_pickaxe.png", "pickaxe"),
           ("assets/minecraft/textures/item/netherite_sword.png", "sword")]
ALLOY = ["ingot", "block", "helmet", "chestplate", "leggings", "boots",
         "pickaxe", "sword", "axe", "shovel", "hoe"]

D = os.path.join(OUT, "V4_starforged_white")
N = 11                     # 最大列数
PAD = 6
CW = 16 * UP


def load(p):
    return Image.open(p).convert("RGBA")


def put(sheet, x, y, im):
    for by in range(0, CW, 16):
        for bx in range(0, CW, 16):
            sheet.paste(Image.new("RGBA", (16, 16),
                                  CHECK_A if ((bx // 16 + by // 16) % 2 == 0) else CHECK_B),
                        (x + bx, y + by))
    sheet.alpha_composite(im.resize((CW, CW), Image.NEAREST), (x, y))


rows = 3
W = N * CW + (N + 1) * PAD
H = rows * CW + (rows + 1) * PAD + 60
sheet = Image.new("RGBA", (W, H), BG)
# 第 1 行：原版下界合金对照
for i, (path, nm) in enumerate(VANILLA):
    put(sheet, PAD + i * (CW + PAD), PAD, load(io.BytesIO(_z.read(path))))
# 第 2 行：基岩合金终版
for i, nm in enumerate(ALLOY):
    put(sheet, PAD + i * (CW + PAD), PAD + (CW + PAD), load(os.path.join(D, "final_" + nm + "_16.png")))
# 第 3 行：1:1 实际大小（创造栏/物品栏里就是这个大小），左对齐
y1 = PAD + 2 * (CW + PAD)
x = PAD
for nm in ALLOY:
    im = load(os.path.join(D, "final_" + nm + "_16.png"))
    sheet.alpha_composite(im, (x, y1 + (CW - 16) // 2))
    x += 16 + 4
sheet.save(os.path.join(OUT, "_预览.png"))
print("预览 -> 预览/基岩合金v2/_预览.png  (%dx%d)" % (W, H))
print("  第 1 行 = 原版下界合金（对照）")
print("  第 2 行 = 基岩合金终版（放大 8 倍）")
print("  第 3 行 = 1:1 实际大小")
