#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_endgame_items_fluids.py —— 终局材料与奇观 · 材料链 P1 资产（2026-12-28）

产出（全部幂等、确定性；只写本脚本清单里的对象）：
  A. 4 件手绘物品（16×16 手绘风像素格，3~7 色 / 逐通道 ≤238 / 8 邻域孤立 0）：
        tungsten_carbide / re_grain_refiner / hard_phase_blend / nd_laser_rod
      textures/item/<id>.png + models/item/<id>.json
     另 2 件直接对齐原版外观（不再自绘贴图）：
        artificial_nether_star —— models/item 用 minecraft:item/nether_star（与原版下界之星一致）
        artificial_bedrock —— 方块模型用 minecraft:block/bedrock（cube_all）；
            blockstates/artificial_bedrock.json + models/block/artificial_bedrock.json
            + models/item/artificial_bedrock.json（parent 方块模型）
  B. 5 只新液体（2026-12-29 起：原版 water_still/water_flow 换色 + 32 帧动画 + .mcmeta）：
        liquid_netherite / bionic_dragon_breath / void_star_distillate /
        void_breath_distillate / void_residue
      textures/block/<id>_{still,flow}.png + 各自 .png.mcmeta（唯一写口：
        工具/gen_liquid_water_recolor.py --install；本脚本委托它落盘）
      blockstates/<id>.json + models/block/<id>.json（particle 指向 still）
      models/item/<id>_bucket.json（neoforge:fluid_container，照 nitric_acid_bucket）
      （流体方块在 Java 里是 LiquidBlock.noLootTable()，与既有 nitric_acid 等一致，无 loot JSON）
  A4. 基岩合金加码包（2026-12-30）9 件物品（贴图内嵌 base64 = 预览/基岩合金加码-20261230/textures/*.png）：
        silicon_carbide / sic_whisker / special_steel_ingot / special_steel_billet /
        special_steel_part / special_steel_binder / composite_feed /
        composite_green_compact / composite_sintered_billet
      textures/item/<id>.png + models/item/<id>.json
  C. lang 键（zh_cn / en_us 对称；先重读 → 合并 → 立即写回 → json.load 复核，
     写前快照里已有的键若被并发覆盖会重试补回）：
        item.unit_operations.<6 items>
        item.unit_operations.<9 addon items>
        item.unit_operations.<5 fluids>_bucket
        block.unit_operations.<5 fluids>
        fluid_type.unit_operations.<5 fluids>

运行：python 工具/gen_endgame_items_fluids.py
"""
import base64
import colorsys
import io
import json
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
ITEM_TEX = os.path.join(ASSETS, "textures", "item")
ITEM_MODEL = os.path.join(ASSETS, "models", "item")
BLOCK_TEX = os.path.join(ASSETS, "textures", "block")
BLOCK_MODEL = os.path.join(ASSETS, "models", "block")
BLOCKSTATE = os.path.join(ASSETS, "blockstates")
LANG_DIR = os.path.join(ASSETS, "lang")
MANIFEST = os.path.join(HERE, ".gen_endgame_items_fluids_manifest.json")

sys.path.insert(0, HERE)
import gen_fluids_v2 as G   # noqa: E402  （field / plate / COVER / KEYS / LADDER_STEP）
import fluid_check as FC    # noqa: E402  （流体贴图离线判据）
import gen_liquid_water_recolor as RECOLOR  # noqa: E402  （液体贴图唯一写口）
import gen_fab_items as F   # noqa: E402  （特种钢锭立体化：原版 iron_ingot 长方体透视模板）

ITEM_IDS = (
    "tungsten_carbide", "re_grain_refiner", "hard_phase_blend",
    "nd_laser_rod",
)

# 2026-12-30 特种钢锭立体化：改走 gen_fab_items.make_vanilla_box_ingot
# （原版 iron_ingot 长方体透视），沿用原钢蓝 6 阶（≤238），不再内嵌 base64。
SPECIAL_STEEL_INGOT_PALETTE = (
    (18, 26, 38), (31, 44, 62), (45, 63, 86),
    (64, 90, 116), (139, 178, 205), (188, 220, 236))

# ── 基岩合金加码包（2026-12-30）：9 件新物品（8 件贴图内嵌 base64，
#    与 预览/基岩合金加码-20261230/textures/<id>.png 逐字节一致；自包含、不依赖预览目录；
#    special_steel_ingot 改为 make_vanilla_box_ingot 生成，不在此表内）──
ADDON_ITEM_IDS = (
    "silicon_carbide", "sic_whisker",
    "special_steel_ingot", "special_steel_billet", "special_steel_part",
    "special_steel_binder", "composite_feed",
    "composite_green_compact", "composite_sintered_billet",
)
ADDON_TEXTURE_B64 = {
    "silicon_carbide": "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABGklEQVR4nGMUklBgIBYwMbP8h7H//f3DCBZjIFHzrou7UPhM2BRiwzDNbvpuDHUbp8DVMyJ7AabQpzELwwVb6qeBaZDmJv8cuDeYsGk2MtACYxB4eP0eA7LTkTVjeMEHqvnchWsM65dvYcgLCGC4d/wSWG7Shg1g27nlpVBcxgjzAsgFuhEeDPKaSnBbQeDtg2dg+uPzN3Cxrw+fwV3BgmwazDYYm19SBEMzCIBcATOEBVkCpAFmI0wzIcCCnDiIBTDb4S7wQYq2c9uPwNnoTkcGKLFgBI02YjQj2w4CjAlz+sBe2D9vA1wQ5P9nJyABihxg6LaDDRCRVvkvZaGHNZpwaUIG4DCA2QYCIMNABuDSgA6w5gV8NqIDABJzkP1DPFXAAAAAAElFTkSuQmCC",
    "sic_whisker": "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABOUlEQVR4nGMUklBgoASw4JThYPkPZ//4w4hLGRNcMTKGgn2n9mA3GEkdE7Lilg2zUGw/9uweVlchG8wCYxT09DG8u/cEbpiTmQtW74AsAalF9QIDA8OlVdsYjHwcGPwa8hgmbNsEVnjqwhW4QpitIDEFLRU0A35AAunBtTsM57YcAAvVBKTBFYEMAxkKU7Nv1iokAzgQAQJyhZCSDNgQkEtgAGTrpoZJDHphXmD+l2cv4F5jgtmAC8iY6KHw7x05B3cVCDAKKaiAbQeZDnIBjI3sT5jtIM0g20GuA4lBvPAD4n+QZpgTQQAWFugApAamGaSXEZ6UoeEAsx05oJRsjMC2g2iYK2EWM6LkBagh6P4GBSzMlciaIV5ABlCJJ2cugTWB0gUMYNOM6QI0l2AALJkKe27Ek/vQAQA/wZhkyp2KigAAAABJRU5ErkJggg==",
}
ADDON_ZH = {
    "silicon_carbide": "碳化硅",
    "sic_whisker": "碳化硅晶须",
    "special_steel_ingot": "特种钢锭",
    "special_steel_billet": "特种钢坯",
    "special_steel_part": "特种钢件",
    "special_steel_binder": "特种钢粘结相粉",
    "composite_feed": "复合配料",
    "composite_green_compact": "复合压坯",
    "composite_sintered_billet": "烧结坯",
}
ADDON_EN = {
    "silicon_carbide": "Silicon Carbide",
    "sic_whisker": "Silicon Carbide Whisker",
    "special_steel_ingot": "Special Steel Ingot",
    "special_steel_billet": "Special Steel Billet",
    "special_steel_part": "Special Steel Part",
    "special_steel_binder": "Special Steel Binder Powder",
    "composite_feed": "Composite Feed",
    "composite_green_compact": "Composite Green Compact",
    "composite_sintered_billet": "Composite Sintered Billet",
}
FLUID_IDS = (
    "liquid_netherite", "bionic_dragon_breath", "void_star_distillate",
    "void_breath_distillate", "void_residue",
)

# ══════════════════════════════════════════════════════════════════════════
# A. 6 件物品贴图（16×16 手绘风）
# ══════════════════════════════════════════════════════════════════════════

def blank():
    return [["."] * 16 for _ in range(16)]


def rows_to_grid(rows):
    assert len(rows) == 16, len(rows)
    for r in rows:
        assert len(r) == 16, (len(r), r)
    return [list(r) for r in rows]


def make_tungsten_carbide():
    pal = {
        "o": (48, 54, 60),
        "d": (84, 92, 100),
        "b": (132, 140, 148),
        "l": (178, 186, 194),
        "h": (220, 228, 234),
    }
    g = rows_to_grid([
        "................",
        "................",
        "................",
        "......oooo......",
        ".....ohhhlo.....",
        "....ohllllbo....",
        "...ohllbbbbbo...",
        "...olbbbbbbbo...",
        "...obbbbbbbdo...",
        "...obbbbddbdo...",
        "...obbbdddddo...",
        "....obddddddo...",
        ".....oddddoo....",
        "......oooo......",
        "................",
        "................",
    ])
    return g, pal


def make_re_grain_refiner():
    pal = {
        "d": (116, 106, 124),
        "m": (158, 146, 166),
        "l": (204, 196, 211),
        "h": (234, 230, 224),
        "v": (176, 148, 196),
    }
    spans = {4: (7, 8), 5: (6, 9), 6: (5, 10), 7: (4, 11), 8: (3, 12),
             9: (3, 12), 10: (2, 13), 11: (2, 13), 12: (2, 13), 13: (3, 12)}
    mask = set()
    for y, (x0, x1) in spans.items():
        for x in range(x0, x1 + 1):
            mask.add((x, y))
    g = blank()
    for (x, y) in mask:
        edge = any((x + dx, y + dy) not in mask
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        g[y][x] = "d" if edge else "l"
    for y, (x0, x1) in spans.items():
        if y >= 8:
            for x in range(max(x0 + 1, x1 - 2), x1):
                if g[y][x] == "l":
                    g[y][x] = "m"
    for (x, y) in ((7, 6), (8, 6), (6, 7), (7, 7), (6, 8), (7, 8)):
        g[y][x] = "h"
    for (x, y) in ((8, 9), (9, 9), (8, 10), (9, 10), (5, 11), (6, 11), (5, 12), (6, 12)):
        g[y][x] = "v"
    return g, pal


def make_hard_phase_blend():
    pal = {
        "k": (46, 46, 50),
        "d": (88, 88, 92),
        "b": (158, 156, 150),
        "l": (204, 200, 190),
        "h": (232, 228, 214),
    }
    spans = {5: (7, 8), 6: (6, 9), 7: (5, 10), 8: (4, 11), 9: (3, 12),
             10: (3, 12), 11: (2, 13), 12: (2, 13), 13: (3, 12)}
    mask = set()
    for y, (x0, x1) in spans.items():
        for x in range(x0, x1 + 1):
            mask.add((x, y))
    g = blank()
    for (x, y) in mask:
        edge = any((x + dx, y + dy) not in mask
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        g[y][x] = "d" if edge else "b"
    for (x, y) in ((7, 7), (8, 7), (6, 8), (7, 8)):
        g[y][x] = "h"
    for (x, y) in ((5, 9), (6, 10), (7, 9), (8, 11), (10, 8), (10, 9),
                   (11, 10), (11, 11)):
        if g[y][x] in ("b", "d"):
            g[y][x] = "l"
    for (x, y) in ((5, 11), (6, 11), (8, 9), (9, 9), (4, 12), (5, 12),
                   (9, 11), (10, 11), (11, 12), (10, 12)):
        if g[y][x] in ("b",):
            g[y][x] = "k"
    # 编织感：两两成对的暗粒
    for (x, y) in ((7, 10), (8, 10)):
        g[y][x] = "k"
    return g, pal


def make_nd_laser_rod():
    pal = {
        "o": (30, 38, 56),
        "d": (48, 74, 106),
        "b": (76, 122, 158),
        "l": (146, 190, 206),
        "p": (130, 94, 176),
    }
    g = blank()
    # 竖直棒：x=4..10，y=2..13，两端斜切收口
    for y in range(2, 14):
        if y in (2, 13):
            x0, x1 = 5, 9
        else:
            x0, x1 = 4, 10
        if y in (2, 13):
            for x in range(x0, x1 + 1):
                g[y][x] = "o"
            continue
        g[y][x0] = "o"
        g[y][x0 + 1] = "l"
        g[y][x0 + 2] = "p"
        g[y][x0 + 3] = "p"
        g[y][x0 + 4] = "b"
        g[y][x0 + 5] = "d"
        g[y][x1] = "o"
    # 端面折光：棒身中部一小段高光（成块，不是散点）
    for y in (5, 6):
        g[y][5] = "l"
    return g, pal


ITEM_MAKERS = {
    "tungsten_carbide": make_tungsten_carbide,
    "re_grain_refiner": make_re_grain_refiner,
    "hard_phase_blend": make_hard_phase_blend,
    "nd_laser_rod": make_nd_laser_rod,
}

# ── 2026-12-30 金属类物品立体化实装（预览/金属类物品贴图-20261230/proposed）──
TUNGSTEN_CARBIDE_PALETTE = (
    (48, 54, 60), (84, 92, 100), (132, 140, 148),
    (132, 140, 148), (178, 186, 194), (220, 228, 234))
RE_GRAIN_REFINER_PAL6 = (
    (116, 106, 124), (137, 126, 145), (158, 146, 166),
    (176, 148, 196), (204, 196, 211), (234, 230, 224))
HARD_PHASE_BLEND_PAL6 = (
    (46, 46, 50), (88, 88, 92), (123, 122, 121),
    (158, 156, 150), (204, 200, 190), (232, 228, 214))


def _make_ingot_accent(pal, accent):
    im = F.make_vanilla_ingot(pal)
    px = im.load()
    for (x, y) in ((5, 5), (6, 5)):
        assert px[x, y][3] > 0
        px[x, y] = (min(238, accent[0]), min(238, accent[1]),
                    min(238, accent[2]), 255)
    return im


IMAGE_MAKERS = {
    "tungsten_carbide": lambda: F.make_vanilla_ingot(TUNGSTEN_CARBIDE_PALETTE),
    "re_grain_refiner": lambda: F.make_redstone_powder(RE_GRAIN_REFINER_PAL6, 0),
    "hard_phase_blend": lambda: F.make_redstone_powder(HARD_PHASE_BLEND_PAL6, 0),
}

# 加码包 9 件中：special_steel_ingot 走 make_vanilla_box_ingot；
# 下列 6 件 2026-12-30 由内嵌 base64 改为生成器真值（坯/件走 make_vanilla_ingot +
# 2px 点缀色；粘结相粉走红石粉 88px 轮廓模板）；仅 silicon_carbide / sic_whisker 仍内嵌。
ADDON_IMAGE_MAKERS = {
    "special_steel_billet": lambda: _make_ingot_accent(
        ((18, 26, 38), (43, 60, 82), (63, 88, 114),
         (94, 129, 157), (138, 176, 202), (188, 220, 236)), (109, 110, 166)),
    "composite_sintered_billet": lambda: _make_ingot_accent(
        ((19, 24, 32), (30, 37, 48), (44, 54, 68),
         (62, 76, 93), (90, 108, 128), (130, 152, 173)), (211, 168, 104)),
    "composite_green_compact": lambda: _make_ingot_accent(
        ((20, 27, 36), (36, 45, 57), (52, 65, 82),
         (73, 90, 108), (101, 121, 140), (136, 157, 175)), (118, 176, 166)),
    "special_steel_part": lambda: _make_ingot_accent(
        ((18, 26, 38), (29, 41, 58), (43, 60, 82),
         (63, 88, 114), (94, 129, 157), (138, 176, 202)), (188, 220, 236)),
    "composite_feed": lambda: _make_ingot_accent(
        ((20, 26, 34), (38, 45, 55), (55, 64, 76),
         (78, 89, 102), (112, 124, 138), (154, 167, 181)), (208, 164, 72)),
    "special_steel_binder": lambda: F.make_redstone_powder(
        ((18, 26, 38), (44, 61, 83), (64, 89, 114),
         (95, 129, 157), (140, 177, 203), (190, 220, 236)), 1),
}


def validate_image(name, img):
    """图像版校验（与 validate_item 同口径：3~7 色 / ≤238 / 8 邻同色孤立 0）。"""
    assert img.size == (16, 16) and img.mode == "RGBA", name
    px = img.load()
    used = set()
    max_ch = 0
    iso = 0
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            used.add((r, g, b))
            max_ch = max(max_ch, r, g, b)
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16 and px[nx, ny][3] > 0 \
                            and px[nx, ny][:3] == (r, g, b):
                        same = True
                        break
                if same:
                    break
            if not same:
                iso += 1
    assert 3 <= len(used) <= 7, (name, len(used), sorted(used))
    assert max_ch <= 238, (name, max_ch)
    assert iso == 0, (name, iso)
    return len(used), max_ch, iso


def clean_isolated(g):
    """8 邻域孤立像素并入邻域里最多的颜色（确定性；同票按 上/左/右/下）。"""
    order = ((0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1))
    grid = [row[:] for row in g]
    for _ in range(12):
        changed = False
        snap = [row[:] for row in grid]
        for y in range(16):
            for x in range(16):
                ch = snap[y][x]
                if ch == ".":
                    continue
                nb = []
                for dx, dy in order:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16:
                        nb.append(snap[ny][nx])
                if ch in nb:
                    continue
                counts = {}
                for c in nb:
                    if c != ".":
                        counts[c] = counts.get(c, 0) + 1
                if counts:
                    best = max(counts.items(), key=lambda kv: (kv[1], -order.index(
                        next((o for o in order
                              if 0 <= x + o[0] < 16 and 0 <= y + o[1] < 16
                              and snap[y + o[1]][x + o[0]] == kv[0]), order[0]))))[0]
                    grid[y][x] = best
                    changed = True
        if not changed:
            break
    return grid


def validate_item(name, grid, pal):
    assert len(grid) == 16 and all(len(r) == 16 for r in grid), name
    used = set()
    max_ch = 0
    for y in range(16):
        for x in range(16):
            ch = grid[y][x]
            if ch == ".":
                continue
            assert ch in pal, (name, ch)
            used.add(ch)
            max_ch = max(max_ch, max(pal[ch]))
    iso = 0
    for y in range(16):
        for x in range(16):
            ch = grid[y][x]
            if ch == ".":
                continue
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16 and grid[ny][nx] == ch:
                        same = True
                        break
                if same:
                    break
            if not same:
                iso += 1
    assert 3 <= len(used) <= 7, (name, len(used), sorted(used))
    assert max_ch <= 238, (name, max_ch)
    assert iso == 0, (name, iso)
    return len(used), max_ch, iso


# ══════════════════════════════════════════════════════════════════════════
# B. 5 只流体贴图（复用 gen_fluids_v2 的场 / 分位 / 色板写法）
# ══════════════════════════════════════════════════════════════════════════

# 色板：HSV 阶梯（hue_deg, sat[5], val[5]）—— 中档=主色锚点，阶梯步长沿 G.LADDER_STEP。
# 🔴 全部亮部逐通道 ≤238：高亮档 V 控制在 0.93 以下。
FLUID_RAMPS = {
    # 液态下界合金：暗紫褐金属熔体（比星馏分暗、比釜残亮、低饱和）
    "liquid_netherite": (285.0, [0.42, 0.40, 0.37, 0.33, 0.28],
                         [0.545, 0.570, 0.595, 0.620, 0.645]),
    # 虚空星馏分：紫罗兰轻馏分（星辉紫）
    "void_star_distillate": (296.0, [0.46, 0.43, 0.39, 0.34, 0.28],
                             [0.635, 0.660, 0.685, 0.710, 0.735]),
    # 虚空息馏分：冷青绿中馏分
    "void_breath_distillate": (168.0, [0.40, 0.37, 0.33, 0.28, 0.22],
                               [0.605, 0.630, 0.655, 0.680, 0.705]),
    # 虚空釜残：暗紫灰 / 焦褐重质残液（最暗）
    "void_residue": (312.0, [0.30, 0.28, 0.26, 0.23, 0.20],
                     [0.355, 0.380, 0.405, 0.430, 0.455]),
}

# 仿生龙息：对齐原版龙息（minecraft:dragon_breath）的紫粉色调
# （原版龙息瓶液态色主档 ~ (172,44,123) / (205,117,164)，高光 ~ (222,157,197)）
BIONIC_PALETTE = {
    "e": (76, 22, 54),      # 暗紫
    "d": (126, 32, 90),     # 紫红
    "b": (172, 44, 122),    # 龙息紫粉（主色，对齐原版龙息液态暗部）
    "c": (196, 96, 152),    # 粉
    "h": (196, 164, 190),   # 淡粉高光
}


def build_palettes():
    out = {}
    for name, (hue, sats, vals) in FLUID_RAMPS.items():
        pal = {}
        for k, s, v in zip(G.KEYS, sats, vals):
            r, g, b = colorsys.hsv_to_rgb(hue / 360.0, s, v)
            pal[k] = (min(255, max(0, round(r * 255))),
                      min(255, max(0, round(g * 255))),
                      min(255, max(0, round(b * 255))))
        out[name] = pal
    out["bionic_dragon_breath"] = dict(BIONIC_PALETTE)
    return out


def write_png_if_changed(path, img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    data = buf.getvalue()
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def write_bytes_if_changed(path, data):
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    with open(path, "wb") as f:
        f.write(data)
    return True


def write_text_if_changed(path, text):
    return write_bytes_if_changed(path, text.encode("utf-8"))


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def build_fluid_sheets(fluid_id, pal):
    """旧 16x16 静态色板实现（2026-12-29 起不再调用；液体走 gen_liquid_water_recolor）。"""
    pal_rgba = G.palette_rgba(pal)
    rows_s = G.plate(G.field_still, G.COVER_STILL)
    rows_f = G.plate(G.field_flow, G.COVER_FLOW)
    sheets = {}
    for suffix, rows in (("still", rows_s), ("flow", rows_f)):
        img = Image.new("RGBA", (16, 16))
        px = img.load()
        for y in range(16):
            for x in range(16):
                px[x, y] = pal_rgba[rows[y][x]]
        sheets[suffix] = img
    return sheets


# ══════════════════════════════════════════════════════════════════════════
# C. lang
# ══════════════════════════════════════════════════════════════════════════

LANG_ZH = {
    "item.unit_operations.tungsten_carbide": "碳化钨",
    "item.unit_operations.re_grain_refiner": "稀土晶粒细化剂",
    "item.unit_operations.hard_phase_blend": "硬质相复合粉",
    "block.unit_operations.artificial_bedrock": "人工基岩",
    "item.unit_operations.artificial_bedrock": "人工基岩",
    "item.unit_operations.nd_laser_rod": "掺钕激光玻璃棒",
    "item.unit_operations.artificial_nether_star": "人工下界之星",
    "fluid_type.unit_operations.liquid_netherite": "液态下界合金",
    "block.unit_operations.liquid_netherite": "液态下界合金",
    "item.unit_operations.liquid_netherite_bucket": "液态下界合金桶",
    "fluid_type.unit_operations.bionic_dragon_breath": "仿生龙息",
    "block.unit_operations.bionic_dragon_breath": "仿生龙息",
    "item.unit_operations.bionic_dragon_breath_bucket": "仿生龙息桶",
    "fluid_type.unit_operations.void_star_distillate": "虚空星馏分",
    "block.unit_operations.void_star_distillate": "虚空星馏分",
    "item.unit_operations.void_star_distillate_bucket": "虚空星馏分桶",
    "fluid_type.unit_operations.void_breath_distillate": "虚空息馏分",
    "block.unit_operations.void_breath_distillate": "虚空息馏分",
    "item.unit_operations.void_breath_distillate_bucket": "虚空息馏分桶",
    "fluid_type.unit_operations.void_residue": "虚空釜残",
    "block.unit_operations.void_residue": "虚空釜残",
    "item.unit_operations.void_residue_bucket": "虚空釜残桶",
}
LANG_EN = {
    "item.unit_operations.tungsten_carbide": "Tungsten Carbide",
    "item.unit_operations.re_grain_refiner": "Rare-Earth Grain Refiner",
    "item.unit_operations.hard_phase_blend": "Hard-Phase Blend",
    "block.unit_operations.artificial_bedrock": "Artificial Bedrock",
    "item.unit_operations.artificial_bedrock": "Artificial Bedrock",
    "item.unit_operations.nd_laser_rod": "Nd-Doped Laser Glass Rod",
    "item.unit_operations.artificial_nether_star": "Artificial Nether Star",
    "fluid_type.unit_operations.liquid_netherite": "Liquid Netherite",
    "block.unit_operations.liquid_netherite": "Liquid Netherite",
    "item.unit_operations.liquid_netherite_bucket": "Liquid Netherite Bucket",
    "fluid_type.unit_operations.bionic_dragon_breath": "Bionic Dragon's Breath",
    "block.unit_operations.bionic_dragon_breath": "Bionic Dragon's Breath",
    "item.unit_operations.bionic_dragon_breath_bucket": "Bionic Dragon's Breath Bucket",
    "fluid_type.unit_operations.void_star_distillate": "Void Star Distillate",
    "block.unit_operations.void_star_distillate": "Void Star Distillate",
    "item.unit_operations.void_star_distillate_bucket": "Void Star Distillate Bucket",
    "fluid_type.unit_operations.void_breath_distillate": "Void Breath Distillate",
    "block.unit_operations.void_breath_distillate": "Void Breath Distillate",
    "item.unit_operations.void_breath_distillate_bucket": "Void Breath Distillate Bucket",
    "fluid_type.unit_operations.void_residue": "Void Still Residue",
    "block.unit_operations.void_residue": "Void Still Residue",
    "item.unit_operations.void_residue_bucket": "Void Still Residue Bucket",
}


# 加码包 9 件物品 lang（item.unit_operations.<id>）
for _id in ADDON_ITEM_IDS:
    LANG_ZH["item.unit_operations." + _id] = ADDON_ZH[_id]
    LANG_EN["item.unit_operations." + _id] = ADDON_EN[_id]


def merge_lang(path, updates):
    """并发安全合并：读 → 合并 → 原子写 → 复核；若并发覆盖丢键则重试补回。"""
    for _ in range(8):
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        before = dict(doc)
        changed = False
        for k, v in updates.items():
            if doc.get(k) != v:
                doc[k] = v
                changed = True
        if changed:
            tmp = path + ".endgame.tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                json.dump(doc, f, ensure_ascii=False, indent=2)
                f.write("\n")
            os.replace(tmp, path)
        with open(path, "r", encoding="utf-8") as f:
            doc2 = json.load(f)
        missing_own = [k for k in updates if k not in doc2]
        lost = [k for k in before if k not in doc2]
        if not missing_own and not lost:
            return len(doc2)
    raise SystemExit("lang 合并失败（并发覆盖）：%s" % path)


# ══════════════════════════════════════════════════════════════════════════
# 主流程
# ══════════════════════════════════════════════════════════════════════════

def main():
    for d in (ITEM_TEX, ITEM_MODEL, BLOCK_TEX, BLOCK_MODEL, BLOCKSTATE, LANG_DIR):
        os.makedirs(d, exist_ok=True)
    produced = set()

    def rel(p):
        return os.path.relpath(p, ROOT).replace("\\", "/")

    # ── A. 物品贴图 + 模型 ──────────────────────────────────────────────
    print("终局材料物品（16×16；3~7 色 / ≤238 / 孤立 0）：")
    for iid in ITEM_IDS:
        if iid in IMAGE_MAKERS:
            img = IMAGE_MAKERS[iid]()
            colors, max_ch, iso = validate_image(iid, img)
        else:
            grid, pal = ITEM_MAKERS[iid]()
            grid = clean_isolated(grid)
            colors, max_ch, iso = validate_item(iid, grid, pal)
            img = Image.new("RGBA", (16, 16))
            px = img.load()
            for y in range(16):
                for x in range(16):
                    ch = grid[y][x]
                    px[x, y] = (0, 0, 0, 0) if ch == "." else pal[ch] + (255,)
        tp = os.path.join(ITEM_TEX, iid + ".png")
        write_png_if_changed(tp, img)
        produced.add(rel(tp))
        mp = os.path.join(ITEM_MODEL, iid + ".json")
        write_text_if_changed(mp, json_text({
            "parent": "item/generated",
            "textures": {"layer0": "unit_operations:item/" + iid},
        }))
        produced.add(rel(mp))
        print("  %-24s colors=%d max=%d iso=%d" % (iid, colors, max_ch, iso))

    # ── A2. 原版外观物品：人工下界之星（与原版下界之星同贴图，不再自绘）──
    star_model = os.path.join(ITEM_MODEL, "artificial_nether_star.json")
    write_text_if_changed(star_model, json_text({
        "parent": "item/generated",
        "textures": {"layer0": "minecraft:item/nether_star"},
    }))
    produced.add(rel(star_model))
    print("  %-24s vanilla texture=minecraft:item/nether_star" % "artificial_nether_star")

    # ── A3. 人工基岩方块：原版基岩六面贴图 + 方块模型 / blockstate / 物品模型 ──
    bedrock_bs = os.path.join(BLOCKSTATE, "artificial_bedrock.json")
    write_text_if_changed(bedrock_bs, json_text({
        "variants": {"": {"model": "unit_operations:block/artificial_bedrock"}}
    }))
    produced.add(rel(bedrock_bs))
    bedrock_bm = os.path.join(BLOCK_MODEL, "artificial_bedrock.json")
    write_text_if_changed(bedrock_bm, json_text({
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "minecraft:block/bedrock"},
    }))
    produced.add(rel(bedrock_bm))
    bedrock_im = os.path.join(ITEM_MODEL, "artificial_bedrock.json")
    write_text_if_changed(bedrock_im, json_text({
        "parent": "unit_operations:block/artificial_bedrock",
    }))
    produced.add(rel(bedrock_im))
    print("  %-24s block cube_all texture=minecraft:block/bedrock" % "artificial_bedrock")

    # ── A4. 基岩合金加码包 9 件物品（8 件内嵌 16×16 贴图 + special_steel_ingot
    #        走原版长方体锭模板 → textures/item + item 模型）──
    print("基岩合金加码包物品（16×16 内嵌贴图 / 原版长方体锭 / item/generated 模型）：")
    for iid in ADDON_ITEM_IDS:
        tp = os.path.join(ITEM_TEX, iid + ".png")
        if iid == "special_steel_ingot":
            img = F.make_vanilla_box_ingot(SPECIAL_STEEL_INGOT_PALETTE, "6")
            assert img.size == (16, 16) and img.mode == "RGBA", (iid, img.size, img.mode)
            px = img.load()
            cols = {(px[x, y][0], px[x, y][1], px[x, y][2])
                    for y in range(16) for x in range(16) if px[x, y][3] > 0}
            assert 3 <= len(cols) <= 7, (iid, len(cols))
            assert max(max(c) for c in cols) <= 238, (iid, sorted(cols))
            write_png_if_changed(tp, img)
            produced.add(rel(tp))
            mp = os.path.join(ITEM_MODEL, iid + ".json")
            write_text_if_changed(mp, json_text({
                "parent": "item/generated",
                "textures": {"layer0": "unit_operations:item/" + iid},
            }))
            produced.add(rel(mp))
            print("  %-24s 16x16 generated (make_vanilla_box_ingot)" % iid)
            continue
        if iid in ADDON_IMAGE_MAKERS:
            img = ADDON_IMAGE_MAKERS[iid]()
            colors, max_ch, iso = validate_image(iid, img)
            write_png_if_changed(tp, img)
            produced.add(rel(tp))
            mp = os.path.join(ITEM_MODEL, iid + ".json")
            write_text_if_changed(mp, json_text({
                "parent": "item/generated",
                "textures": {"layer0": "unit_operations:item/" + iid},
            }))
            produced.add(rel(mp))
            print("  %-24s 16x16 generated (colors=%d max=%d iso=%d)"
                  % (iid, colors, max_ch, iso))
            continue
        raw = base64.b64decode(ADDON_TEXTURE_B64[iid])
        with Image.open(io.BytesIO(raw)) as im:
            assert im.size == (16, 16), (iid, im.size)
            assert im.mode == "RGBA", (iid, im.mode)
            im.load()
        write_bytes_if_changed(tp, raw)
        produced.add(rel(tp))
        mp = os.path.join(ITEM_MODEL, iid + ".json")
        write_text_if_changed(mp, json_text({
            "parent": "item/generated",
            "textures": {"layer0": "unit_operations:item/" + iid},
        }))
        produced.add(rel(mp))
        print("  %-24s 16x16 %d B" % (iid, len(raw)))

    # ── B. 流体贴图 + 方块模型 / blockstate + 桶模型 ────────────────────
    palettes = build_palettes()
    print("终局液体（原版水换色 32 帧动画 + .mcmeta，委托 gen_liquid_water_recolor）：")
    for fid in FLUID_IDS:
        pal = palettes[fid]
        assert len(pal) <= 7, (fid, len(pal))
        for k, c in pal.items():
            assert max(c) <= 238, (fid, k, c)
        assets = RECOLOR.write_liquid(fid)
        for name in sorted(assets):
            produced.add(rel(os.path.join(BLOCK_TEX, name)))
        raw = {}
        for suffix in ("still", "flow"):
            tp = os.path.join(BLOCK_TEX, "%s_%s.png" % (fid, suffix))
            raw[suffix] = open(tp, "rb").read()
            ok, m = FC.check_file(tp, "%s_%s" % (fid, suffix), water=True)
            if not ok:
                raise SystemExit("流体贴图判据未过：%s_%s" % (fid, suffix))
        assert raw["still"] != raw["flow"], fid
        bs = os.path.join(BLOCKSTATE, fid + ".json")
        write_text_if_changed(bs, json_text({
            "variants": {"": {"model": "unit_operations:block/" + fid}}
        }))
        produced.add(rel(bs))
        bm = os.path.join(BLOCK_MODEL, fid + ".json")
        write_text_if_changed(bm, json_text({
            "textures": {"particle": "unit_operations:block/%s_still" % fid}
        }))
        produced.add(rel(bm))
        bucket_model = os.path.join(ITEM_MODEL, fid + "_bucket.json")
        write_text_if_changed(bucket_model, json_text({
            "loader": "neoforge:fluid_container",
            "parent": "neoforge:item/default",
            "fluid": "unit_operations:" + fid,
            "textures": {
                "base": "minecraft:item/bucket",
                "fluid": "neoforge:item/mask/bucket_fluid",
            },
        }))
        produced.add(rel(bucket_model))
        print("  %-24s colors=%d max=%d still!=flow OK" % (
            fid, len(pal), max(max(c) for c in pal.values())))

    # ── C. lang（zh_cn / en_us 对称合并）────────────────────────────────
    for fn, updates in (("zh_cn.json", LANG_ZH), ("en_us.json", LANG_EN)):
        path = os.path.join(LANG_DIR, fn)
        total = merge_lang(path, updates)
        print("  lang %-12s 合并 %d 键（现有 %d 键）" % (fn, len(updates), total))

    # ── manifest（幂等清理本脚本上次产出、这次不再产出的）───────────────
    old = set()
    if os.path.isfile(MANIFEST):
        try:
            old = set(json.load(open(MANIFEST, encoding="utf-8")).get("files", []))
        except (OSError, ValueError):
            old = set()
    removed = []
    for r in sorted(old - produced):
        p = os.path.join(ROOT, *r.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            removed.append(r)
    write_text_if_changed(MANIFEST, json_text({
        "generator": "gen_endgame_items_fluids.py",
        "count": len(produced),
        "files": sorted(produced)}))
    print("OK -> 物品 %d（含加码包 %d） / 流体 %d；产出 %d 文件；清理残留 %d"
          % (len(ITEM_IDS) + len(ADDON_ITEM_IDS), len(ADDON_ITEM_IDS), len(FLUID_IDS),
             len(produced), len(removed)))


if __name__ == "__main__":
    main()
