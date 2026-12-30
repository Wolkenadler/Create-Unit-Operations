#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
30-C 低品位富集线 —— 资产 / 配方生成器（唯一写口）
=====================================================

生成什么
--------
* 14 张物品贴图（stone_grit / 12 low_grade_<ore> / tailings）+ 对应 item 模型；
* 分选机的方块模型 / blockstate / 筛床运动件模型 + 筛床贴图；
* 4 类配方 JSON：
    - create:crushing  minecraft:stone → stone_grit
    - unit_operations:sorting  stone_grit → tailings(必出) + 12 低品位矿(独立概率)
    - create:splashing  low_grade_<ore> → 既有第一段产物 ×12
    - create:compacting  tailings → minecraft:gravel（尾矿不是死端）
* 两份 lang 的新键（只追加缺失键，不动既有字节）。

纪律
----
* 贴图极简：2~3 色机器件 / 6 同族色阶物品；1px 暗边（同族暗色，不是统一黑框）；
  近白（L>0.85 且彩度<0.08）为 0；low_grade 是紧凑矿块（无孤立像素），
  stone_grit / tailings 是粉末堆（允许 3~5 颗 1px 散粒，照设计语言）。
* 不复制既有 crushed_* 的像素；low_grade 用各矿色板降饱和 + 灰色基质重画。
* 收率口径唯一真值点是 Java 纯类 SortingBalance（本脚本按同一公式生成概率）。

用法
----
    python 工具/gen_low_grade.py
    python 工具/gen_low_grade.py --check   # 只校验不写盘
"""

import io
import json
import math
import os
import struct
import sys
import zlib

from PIL import Image

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gen_fab_items as F  # noqa: E402  （2026-12-30 石屑/尾矿改红石粉 88px 轮廓模板）
NS = "unit_operations"
RES = os.path.join(ROOT, "src", "main", "resources")
ASSETS = os.path.join(RES, "assets", NS)
DATA = os.path.join(RES, "data", NS, "recipe")
ITEM_TEX = os.path.join(ASSETS, "textures", "item")
BLOCK_TEX = os.path.join(ASSETS, "textures", "block")
ITEM_MODELS = os.path.join(ASSETS, "models", "item")
BLOCK_MODELS = os.path.join(ASSETS, "models", "block")
BLOCKSTATES = os.path.join(ASSETS, "blockstates")
LANG = os.path.join(ASSETS, "lang")
MINEABLE_PICKAXE = os.path.join(RES, "data", "minecraft", "tags", "block",
                                "mineable", "pickaxe.json")
LOOT_BLOCKS = os.path.join(RES, "data", "unit_operations", "loot_table", "blocks")

CHECK_ONLY = "--check" in sys.argv

# ══════════════════════════════════════════════════════════════════════════
# 数值口径（与 SortingBalance.java 逐字一致；自测会比对）
# ══════════════════════════════════════════════════════════════════════════

ORES = ["cassiterite", "galena", "fluorite", "pyrite",
        "borax", "apatite", "nickel", "wolframite",
        "ilmenite", "manganese", "cobalt", "molybdenite"]
# 2026-12-28：与 SortingBalance.FIRST_STAGE_PRODUCTS 逐项对齐（旧值
# fluorite_dust / borax_dust / phosphate_rock 会把重跑产物写错，现有 JSON 是 crushed_*）
FIRST_STAGE = ["crushed_cassiterite", "crushed_galena", "crushed_fluorite",
               "crushed_pyrite", "crushed_borax", "crushed_apatite",
               "crushed_nickel", "crushed_wolframite", "crushed_ilmenite",
               "crushed_manganese", "crushed_cobalt", "crushed_molybdenite"]
RARE = {"wolframite", "cobalt", "molybdenite"}
WEIGHT_COMMON = 10
WEIGHT_RARE = 3
WEIGHT_TOTAL = (len(ORES) - len(RARE)) * WEIGHT_COMMON + len(RARE) * WEIGHT_RARE
TOTAL_ORE_CHANCE = 0.01
STONE_GRIT_TICKS = 60
# 12 矿的“本矿代表色”（取自既有 crushed_* / *_dust 的主色），只用于降饱和派生。
ORE_COLORS = {
    "cassiterite": (96, 72, 52),
    "galena": (110, 120, 132),
    "fluorite": (120, 118, 140),
    "pyrite": (158, 132, 62),
    "borax": (174, 182, 192),
    "apatite": (130, 134, 94),
    "nickel": (158, 164, 148),
    "wolframite": (108, 88, 68),
    "ilmenite": (108, 112, 120),
    "manganese": (94, 88, 80),
    "cobalt": (150, 118, 126),
    "molybdenite": (124, 136, 154),
}

# ══════════════════════════════════════════════════════════════════════════
# 调色 / 像素小工具
# ══════════════════════════════════════════════════════════════════════════


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def scale(c, f):
    return tuple(clamp(x * f) for x in c)


def desat(c, factor):
    """向亮度插值：factor=0 全灰、1 保持原色。"""
    luma = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    return tuple(clamp(luma + (x - luma) * factor) for x in c)


def ramp(base, factors):
    return [scale(base, f) for f in factors]


def new_img():
    return Image.new("RGBA", (16, 16), (0, 0, 0, 0))


def put(im, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        im.putpixel((x, y), (c[0], c[1], c[2], 255))


def is_near_white(c):
    l = (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255.0
    mx, mn = max(c), min(c)
    sat = 0.0 if mx == 0 else (mx - mn) / mx
    return l > 0.85 and sat < 0.08


def unique_colors(im):
    return {p[:3] for p in im.getdata() if p[3] > 0}


def near_white_count(im):
    return sum(1 for p in im.getdata()
               if p[3] > 0 and is_near_white(p[:3]))


def isolated_count(im):
    """4 邻域没有任何同色邻居的不透明像素数（粉末散粒除外，由调用方决定）。"""
    px = im.load()
    n = 0
    for y in range(16):
        for x in range(16):
            p = px[x, y]
            if p[3] == 0:
                continue
            same = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < 16 and 0 <= ny < 16):
                    continue
                q = px[nx, ny]
                if q == p:
                    same = True
                    break
            if not same:
                n += 1
    return n


# ── 矿块图标（low_grade）：紧凑 6×5 团块 + 2 颗矿色杂质 ──────────────────


def draw_low_grade(ore):
    base = desat(ORE_COLORS[ore], 0.42)
    matrix = (92, 88, 82)
    # 色阶：基质灰 → 矿色暗 / 中 / 亮（同一族）
    tones = ramp(base, [0.52, 0.72, 0.92])
    matrix_tones = ramp(matrix, [0.62, 0.82, 1.0])
    im = new_img()
    # 一块 6~9 宽的不规则矿块（每行左右边界，紧凑、无孤立像素）。
    rows = [
        (5, 10),   # y=7 顶
        (4, 11),   # y=8
        (4, 12),   # y=9
        (5, 12),   # y=10
        (6, 11),   # y=11 底
    ]
    for i, (x0, x1) in enumerate(rows):
        y = 7 + i
        if i <= 1:
            main = tones[1]
        elif i <= 3:
            main = tones[2]
        else:
            main = matrix_tones[2]
        # 右约 1/4 压暗：split 取 x1-1，保证右段至少 2 px（同色相邻）。
        split = x1 - 1
        for x in range(x0, x1 + 1):
            c = scale(main, 0.82) if x >= split else main
            put(im, x, y, c)
    # 2 颗矿色杂质：各画 2 px 连片（不是孤立点），放在团块内部。
    impurity = scale(base, 1.12)
    put(im, 6, 8, impurity)
    put(im, 7, 8, impurity)
    put(im, 8, 10, impurity)
    put(im, 9, 10, impurity)
    # 顶部受光 2 px（同族亮阶，非白）
    top = scale(base, 1.16)
    put(im, 6, 7, top)
    put(im, 7, 7, top)
    return im


def draw_powder(palette, seed, speck_color):
    """粉末堆：低矮不规则堆 + 暗底 / 亮顶 + 3~5 颗 1px 散粒。"""
    dark, mid, light = palette
    im = new_img()
    # 矮堆：底行最宽，向上收；用固定 seed 的微扰决定缺口。
    rows = [
        (6, 3, 12),   # y, x0, x1
        (7, 3, 12),
        (8, 4, 11),
        (9, 5, 10),
        (10, 6, 9),
    ]
    state = seed
    for (y, x0, x1) in rows:
        for x in range(x0, x1 + 1):
            state = (state * 1103515245 + 12345) & 0x7FFFFFFF
            # 左右边缘 / 偶尔缺口
            if (x in (x0, x1)) and (state & 3) == 0:
                continue
            if y == rows[-1][0]:
                c = light
            elif y >= 9:
                c = mid
            else:
                c = dark
            if x in (x0, x1):
                c = scale(c, 0.82)
            put(im, x, y, c)
    # 堆外 3 颗 1px 散粒（设计语言允许粉末散粒）
    for (x, y) in ((2, 11), (13, 10), (11, 11)):
        put(im, x, y, scale(speck_color, 0.92))
    return im


def draw_deck_texture():
    """筛床：1px 暗边 + 深底 + 浅色网格 + 一条铜色结构线（3 色）。

    网格线放在 x/y ∈ {3,7,11}：线本身沿整行 / 整列连通；线与线之间是
    2×2 / 3×3 的暗色小片，每个暗像素都有同色正交邻居 ⇒ <b>孤立像素 0</b>
    （不是 1px 点阵）。
    """
    dark = (58, 54, 48)
    edge = (36, 33, 29)
    mesh = (108, 104, 96)
    copper = (166, 102, 54)
    grid = {3, 7, 11}
    im = new_img()
    for y in range(16):
        for x in range(16):
            c = dark
            if x in (0, 15) or y in (0, 15):
                c = edge
            elif x in grid or y in grid:
                c = mesh
            if y == 0:
                c = copper     # 一条结构线（不是整圈描边）
            put(im, x, y, c)
    return im


# ══════════════════════════════════════════════════════════════════════════
# 模型 / JSON 写口
# ══════════════════════════════════════════════════════════════════════════


_WRITES = 0


def _write_bytes_if_changed(path, data):
    global _WRITES
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    _WRITES += 1
    return True


def write_png(path, im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    _write_bytes_if_changed(path, buf.getvalue())


def write_json(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    _write_bytes_if_changed(path, text.encode("utf-8"))


def item_model(item_id):
    return {"parent": "minecraft:item/generated",
            "textures": {"layer0": f"{NS}:item/{item_id}"}}


def all_faces(texture, uv=(0, 0, 16, 16)):
    return {d: {"texture": texture, "uv": list(uv)}
            for d in ("north", "east", "south", "west", "up", "down")}


def box(frm, to, faces):
    return {"from": list(frm), "to": list(to), "faces": faces}


def sorting_table_model():
    return {
        "parent": "block/block",
        "ambientocclusion": False,
        "render_type": "minecraft:solid",
        "textures": {
            "body": f"{NS}:block/machine_dark",
            "copper": f"{NS}:block/machine_copper",
            "deck": f"{NS}:block/sorting_table_deck",
            "particle": f"{NS}:block/machine_dark",
        },
        "elements": [
            # 底座
            box([0, 0, 0], [16, 4, 16], all_faces("#body")),
            # 背面齿轮箱（轴从这里进；静态壳体包住轴根）
            box([5, 4, 12], [11, 11, 16], all_faces("#body")),
            # 齿轮箱顶盖的铜色结构线
            box([5.5, 11, 12.5], [10.5, 12, 15.5], all_faces("#copper")),
            # 左右导轨
            box([1, 4, 3], [3, 10, 14], all_faces("#copper")),
            box([13, 4, 3], [15, 10, 14], all_faces("#copper")),
            # 前唇 + 后横梁（筛床托架）
            box([3, 6, 1], [13, 8, 3], all_faces("#body")),
            # 2026-12-28 去穿模（check_model_solid）：后横梁按齿轮箱 x5..11 让位拆两段
            # （中段原埋在齿轮箱体内，拆掉与渲染等价；两端贴齿轮箱侧面，不重叠）
            box([3, 8, 13], [5, 10, 14], all_faces("#body")),
            box([11, 8, 13], [13, 10, 14], all_faces("#body")),
        ],
    }


def sorting_table_deck_model():
    return {
        "parent": "block/block",
        "ambientocclusion": False,
        "render_type": "minecraft:cutout",
        "textures": {
            "copper": f"{NS}:block/machine_copper",
            "deck": f"{NS}:block/sorting_table_deck",
            "particle": f"{NS}:block/sorting_table_deck",
        },
        "elements": [
            # 筛网面板（顶 / 底面用网格贴图）
            box([3.8, 10.4, 3.8], [12.2, 10.9, 12.2], all_faces("#deck")),
            # 四边压条（铜色）
            box([3, 10.0, 3], [3.8, 11.6, 13], all_faces("#copper")),
            box([12.2, 10.0, 3], [13, 11.6, 13], all_faces("#copper")),
            box([3.8, 10.0, 3], [12.2, 11.6, 3.8], all_faces("#copper")),
            box([3.8, 10.0, 12.2], [12.2, 11.6, 13], all_faces("#copper")),
        ],
    }


def blockstate():
    variants = {}
    for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        variants[f"facing={facing}"] = {
            "model": f"{NS}:block/sorting_table",
            "y": y,
        }
    return {"variants": variants}


def loot_table(block_id):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{
                "type": "minecraft:item",
                "name": f"{NS}:{block_id}",
            }],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def ensure_pickaxe_tag(block_id):
    """把方块 id 追加到 mineable/pickaxe 标签（只追加缺失项，不乱序）。"""
    rid = f"{NS}:{block_id}"
    with open(MINEABLE_PICKAXE, encoding="utf-8") as f:
        text = f.read()
    if f'"{rid}"' in text:
        return 0
    body = text.rstrip()
    assert body.endswith("}"), MINEABLE_PICKAXE
    close = body.rfind("]")
    assert close != -1
    # 在最后一个值之后补逗号 + 新行
    head = body[:close].rstrip()
    if not head.endswith("["):
        head = head + ","
    new_text = head + "\n    \"" + rid + "\"\n  " + body[close:] + "\n"
    if not CHECK_ONLY:
        with open(MINEABLE_PICKAXE, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)
    return 1


# ══════════════════════════════════════════════════════════════════════════
# 配方
# ══════════════════════════════════════════════════════════════════════════


def chance_of(ore):
    weight = WEIGHT_RARE if ore in RARE else WEIGHT_COMMON
    return TOTAL_ORE_CHANCE * weight / WEIGHT_TOTAL


def sorting_recipe():
    results = [{"id": f"{NS}:tailings", "count": 1, "chance": 1.0}]
    for ore in ORES:
        results.append({
            "id": f"{NS}:low_grade_{ore}",
            "count": 1,
            "chance": round(chance_of(ore), 7),
        })
    return {
        "type": f"{NS}:sorting",
        "input": {"item": f"{NS}:stone_grit"},
        "processing_time": STONE_GRIT_TICKS,
        "results": results,
    }


def crush_stone_recipe():
    return {
        "type": "create:crushing",
        "ingredients": [{"item": "minecraft:stone"}],
        "processing_time": 150,
        "results": [{"id": f"{NS}:stone_grit"}],
    }


def tailings_recipe():
    # 2026-12-28（自测第 115 组口径）：尾矿去处 = milling 磨粉 → 砂砾（无加热、100 刻）
    return {
        "type": "create:milling",
        "ingredients": [{"item": f"{NS}:tailings"}],
        "processing_time": 100,
        "results": [{"id": "minecraft:gravel"}],
    }


def wash_recipe(ore):
    # Create 6.0.10：SplashingRecipe.canSpecifyDuration()=false，写 processing_time
    # 会在加载时触发 "Recipe specified a duration ... SplashingRecipe failed validation"
    # 并被整条丢弃；omit 该字段，时长由 Create 固定。
    return {
        "type": "create:splashing",
        "ingredients": [{"item": f"{NS}:low_grade_{ore}"}],
        "results": [{"id": f"{NS}:{FIRST_STAGE[ORES.index(ore)]}"}],
    }


# ══════════════════════════════════════════════════════════════════════════
# lang
# ══════════════════════════════════════════════════════════════════════════

ZH = {
    "block.unit_operations.sorting_table": "分选摇床",
    "item.unit_operations.stone_grit": "石屑",
    "item.unit_operations.tailings": "尾矿",
    "tooltip.unit_operations.sorting.power": "应力驱动：≥ %s RPM，占用 %s SU",
    "tooltip.unit_operations.sorting.speed": "转速：%s RPM",
    "tooltip.unit_operations.sorting.progress": "分选进度：%s / %s 刻",
    "tooltip.unit_operations.sorting.yield": "总出矿概率：%s%%（其余为尾矿）",
    "gui.unit_operations.jei.sorting": "分选摇床",
    "gui.unit_operations.jei.sorting.duration": "耗时 %s 刻",
    "gui.unit_operations.jei.sorting.yield": "总出矿概率 %s%%",
    "gui.unit_operations.jei.sorting.chance": "本次独立概率：%s%%",
}
ZH_ORE = {
    "cassiterite": "锡石", "galena": "方铅矿", "fluorite": "萤石",
    "pyrite": "硫铁矿", "borax": "硼砂", "apatite": "磷灰石",
    "nickel": "镍", "wolframite": "钨锰铁矿", "ilmenite": "钛铁矿",
    "manganese": "锰", "cobalt": "钴", "molybdenite": "辉钼矿",
}
EN = {
    "block.unit_operations.sorting_table": "Sorting Shaker Table",
    "item.unit_operations.stone_grit": "Stone Grit",
    "item.unit_operations.tailings": "Tailings",
    "tooltip.unit_operations.sorting.power": "Kinetic: >= %s RPM, %s SU",
    "tooltip.unit_operations.sorting.speed": "Speed: %s RPM",
    "tooltip.unit_operations.sorting.progress": "Sorting: %s / %s ticks",
    "tooltip.unit_operations.sorting.yield": "Ore yield: %s%% (rest is tailings)",
    "gui.unit_operations.jei.sorting": "Sorting Shaker Table",
    "gui.unit_operations.jei.sorting.duration": "%s ticks",
    "gui.unit_operations.jei.sorting.yield": "Total ore yield %s%%",
    "gui.unit_operations.jei.sorting.chance": "Independent chance: %s%%",
}
EN_ORE = {
    "cassiterite": "Cassiterite", "galena": "Galena", "fluorite": "Fluorite",
    "pyrite": "Pyrite", "borax": "Borax", "apatite": "Apatite",
    "nickel": "Nickel", "wolframite": "Wolframite", "ilmenite": "Ilmenite",
    "manganese": "Manganese", "cobalt": "Cobalt", "molybdenite": "Molybdenite",
}
for _ore in ORES:
    ZH[f"item.unit_operations.low_grade_{_ore}"] = f"低品位{ZH_ORE[_ore]}"
    EN[f"item.unit_operations.low_grade_{_ore}"] = f"Low-Grade {EN_ORE[_ore]}"


def append_lang(path, new_keys):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    missing = [(k, v) for k, v in new_keys.items()
               if f'"{k}"' not in text]
    if not missing:
        return 0
    body = text.rstrip()
    assert body.endswith("}"), path
    body = body[:-1].rstrip()
    lines = []
    for k, v in missing:
        lines.append("  " + json.dumps(k, ensure_ascii=False) + ": "
                     + json.dumps(v, ensure_ascii=False))
    addition = ",\n".join(lines)
    if body.endswith(","):
        new_text = body + "\n" + addition + "\n}\n"
    else:
        new_text = body + ",\n" + addition + "\n}\n"
    if not CHECK_ONLY:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)
    return len(missing)


# ══════════════════════════════════════════════════════════════════════════
# main
# ══════════════════════════════════════════════════════════════════════════


def main():
    written = 0

    # ① 物品贴图 + 模型
    # 2026-12-30 石屑 / 尾矿改用原版红石粉 88px 轮廓模板（6 阶同族色板）
    stone_grit = F.make_redstone_powder(
        [(61, 57, 52), (74, 70, 64), (85, 82, 75),
         (115, 112, 105), (118, 114, 107), (140, 136, 128)], 1)
    tailings = F.make_redstone_powder(
        [(46, 38, 31), (56, 46, 38), (69, 57, 46),
         (92, 79, 66), (112, 96, 80), (118, 101, 85)], 2)
    item_textures = [("stone_grit", stone_grit)]
    for ore in ORES:
        item_textures.append((f"low_grade_{ore}", draw_low_grade(ore)))
    item_textures.append(("tailings", tailings))

    for item_id, im in item_textures:
        if not CHECK_ONLY:
            write_png(os.path.join(ITEM_TEX, item_id + ".png"), im)
            write_json(os.path.join(ITEM_MODELS, item_id + ".json"), item_model(item_id))
        written += 1

    # ② 分选机方块资产
    deck = draw_deck_texture()
    if not CHECK_ONLY:
        write_png(os.path.join(BLOCK_TEX, "sorting_table_deck.png"), deck)
        write_json(os.path.join(BLOCK_MODELS, "sorting_table.json"), sorting_table_model())
        write_json(os.path.join(BLOCK_MODELS, "sorting_table_deck.json"),
                   sorting_table_deck_model())
        write_json(os.path.join(BLOCKSTATES, "sorting_table.json"), blockstate())
        write_json(os.path.join(ITEM_MODELS, "sorting_table.json"),
                   {"parent": f"{NS}:block/sorting_table"})
        write_json(os.path.join(LOOT_BLOCKS, "sorting_table.json"),
                   loot_table("sorting_table"))
        ensure_pickaxe_tag("sorting_table")
    written += 5

    # ③ 配方
    recipes = {
        "crush_stone_grit.json": crush_stone_recipe(),
        "sort_stone_grit.json": sorting_recipe(),
        "tailings_to_gravel.json": tailings_recipe(),
    }
    for ore in ORES:
        recipes[f"low_grade_{ore}_wash.json"] = wash_recipe(ore)
    for name, data in recipes.items():
        if not CHECK_ONLY:
            write_json(os.path.join(DATA, name), data)
        written += 1

    # ④ lang
    zh_added = append_lang(os.path.join(LANG, "zh_cn.json"), ZH)
    en_added = append_lang(os.path.join(LANG, "en_us.json"), EN)

    # ⑤ 自检（写盘后读回；--check 时直接查内存图）
    problems = []
    for item_id, im in item_textures:
        if near_white_count(im) > 0:
            problems.append(f"{item_id}: near-white {near_white_count(im)}")
        # 粉堆允许散粒；low_grade 不允许孤立像素
        if item_id.startswith("low_grade_") and isolated_count(im) > 0:
            problems.append(f"{item_id}: isolated {isolated_count(im)}")
        if len(unique_colors(im)) < 3:
            problems.append(f"{item_id}: colors {len(unique_colors(im))}")
    if near_white_count(deck) > 0:
        problems.append("sorting_table_deck: near-white")
    if isolated_count(deck) > 0:
        problems.append(f"sorting_table_deck: isolated {isolated_count(deck)}")

    print(f"written: {_WRITES} files (内容相同则跳过); lang zh+{zh_added} en+{en_added}")
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1
    print("OK: near-white 0; low_grade isolated 0; deck isolated 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
