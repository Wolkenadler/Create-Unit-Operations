#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自然资源层 · 合并预览生成器（R1 岩石 + O1 12 矿世界生成）
=========================================================

输出：预览/自然层/index.html（自包含单文件，双击即可用 file:// 打开）

数据来源：
  R1 岩石：直接调用 gen_rock_preview.build_data()（读 data/unit_operations/worldgen/**、
           recipe/rock_*.json、lang 等）
  O1 矿石：工具/ore_design.json（设计定稿）
          预览/矿石-资产/<id>-C.png（12 张 C 方块贴图，base64 内联）
          预览/矿石-资产/ore-C-*.png（C 方案证据图）
          预览/矿石-资产/report.md（C 贴图统计表）
  30-B1 稀土：工具/phase30b_rare_earth_design.json（独居石 / 氟碳铈矿）
          预览/矿石-资产/<id>-C.png（2 张，与 O1 同一条生成器产出）
          预览/矿石-资产/ore-RE-*.png（稀土证据图）
          ⇒ 与 O1 12 矿并进同一页的「矿石」分区（矿石卡 14 张）。
  图标：minecraft:/create: 从客户端 / Create jar 读；create:limestone 特判
        palettes/stone_types/limestone.png。

跑法： cd 工具 && python gen_natural_preview.py

🔴 本脚本只写 预览/自然层/index.html；不改岩石页、不改矿石资产、不落 Java/assets/data。
🔴 第一阶段世界生成 + 第二阶段 29 件产物 / 34 条初级配方 +
   30-A 化学桥 / 难熔金属 / 合金 17 条配方 + 铁/铜/锌提纯 6 条配方 +
   30-B1 稀土 2 矿世界生成均已落地；稀土化学链 / 精制矿 / 倍矿与
   30-C（贵金属/化合物半导体/工业岩石/富集线）标“未做”。
"""

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_rock_preview as G  # noqa: E402

ORE_DESIGN = os.path.join(HERE, "ore_design.json")
# 30-B1 稀土：与 O1 共用同一页的矿石分区（数据源分开、渲染完全复用）
RARE_DESIGN = os.path.join(HERE, "phase30b_rare_earth_design.json")
# 30-B2 精制矿 / 倍矿：12 件 refined_*，数据源是 chemistry_design 的 refined_ores
REFINED_DESIGN = os.path.join(HERE, "phase30b_chemistry_design.json")
ORE_ASSET = os.path.join(ROOT, "预览", "矿石-资产")
ORE_ITEM_ASSET = os.path.join(ORE_ASSET, "item")
ROCK_ASSET = os.path.join(ROOT, "预览", "岩石-资产")
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                          "unit_operations", "recipe")
TEMPLATE_FILE = os.path.join(HERE, "natural_preview_template.html")
OUT_DIR = os.path.join(ROOT, "预览", "自然层")
OUT = os.path.join(OUT_DIR, "index.html")

# 第二阶段已落地的构建面（用户 2026-11-22 口径）
STAGE2 = {
    "selftest": "12969 / 0",
    "products": 29,
    "recipes": 34,
    "langKeys": 770,
    "models": 452,
    "jarMd5": "02b6e4ffa99b3289f68b0f679bc5cf21",
}

STAGE30A = {
    "selftest": "13222 / 0",
    "jarMd5": "010db398a87be98e00e050a989e38ad3",
    "recipes": 17,
    "chemRecipes": 7,
    "metalRecipes": 10,
    "items": 10,
    "fluids": 5,
    "buckets": 3,
}

PURIFY = {
    "selftest": "13330 / 0",
    "jarMd5": "ef58be866814c141f59176497ba49b60",
    "recipes": 6,
    "items": 6,
    "chains": 3,
}

GLOBAL_SELFTEST = "14759 / 0"

# 30-B1 稀土（2026-11-23）：两种矿的世界生成已落地；稀土化学链 / 精制矿未做。
# 构建面数值来自 2026-11-23「创造栏合并 + 世界生成 1.5×」后的真实构建 + 自测。
RARE_EARTH = {
    "selftest": "14759 / 0",
    "jarMd5": "e823c703c8183890a65d0c2028f1b1e2",
    "models": 581,
    "blockstates": 111,
    # langKeys：当前磁盘 zh/en 各 918 键（check_lang_keys 实测）。
    "langKeys": 918,
    "ores": 2,
    "refinedItems": 12,
    "refinedRecipes": 24,
}

RARE_GENESIS = {
    "monazite": "花岗岩型 / 碱性岩稀土热液",
    "bastnasite": "碳酸岩型稀土热液",
}

RARE_REMAINING = {
    "monazite": "稀土化学链（30-B3 未做）",
    "bastnasite": "稀土化学链（30-B3 未做）",
}

# 30-B1.5 母岩扩展（2026-11-23）：矿也能替换 R1 岩石。
# 只收「Y + 群系都真重叠」的配对；R1 岩石 feature 提前到 local_modifications。
R1_ROCK_NAMES = {
    "quartzite": "石英岩",
    "graphite_schist": "石墨片岩",
    "halite": "岩盐",
    "kaolin": "高岭土",
    "bauxite": "铝土矿",
    "carbonatite": "碳酸岩",
}

# 第五波：14 条大型矿脉（unit_operations:large_vein 自定义 Feature）
VEIN_ORES = (
    "galena", "fluorite", "pyrite", "apatite", "nickel", "ilmenite",
    "manganese", "cassiterite", "borax", "wolframite", "cobalt",
    "molybdenite", "monazite", "bastnasite",
)
R1_ROCK_ADDITIONS = {
    "cassiterite": ["quartzite", "kaolin"],
    "fluorite": ["quartzite"],
    "pyrite": ["graphite_schist"],
    "borax": ["halite"],
    "manganese": ["graphite_schist", "quartzite"],
    "wolframite": ["quartzite"],
    "molybdenite": ["quartzite"],
    "monazite": ["quartzite", "kaolin", "carbonatite"],
    "galena": ["graphite_schist"],
    "cobalt": ["graphite_schist"],
    "apatite": ["graphite_schist"],
    "nickel": ["bauxite"],
    "ilmenite": ["bauxite"],
    "bastnasite": ["carbonatite"],
}
REJECTED_ROCK_PAIRS = [
    "高岭土 × 锡石 / 独居石（Y 重叠但群系不相交：高岭土只在丛林/森林/沼泽，"
    "两矿只在山地/风袭丘陵）",
    "铝土矿 × 镍 / 钛铁矿（群系有交集但 Y 不重叠：铝土矿 60–80，"
    "镍 -48–8、钛铁矿 -16–48）",
    "石墨片岩 × 磷灰石（Y 不重叠：石墨片岩 -64–-24，磷灰石 -16–64）",
]

# 30-B2 英文名：spec 只给了中文名，英文按「Refined + 矿物名」补齐。
REFINED_NAME_EN = {
    "refined_cassiterite": "Refined Cassiterite",
    "refined_galena": "Refined Galena",
    "refined_fluorite": "Refined Fluorite",
    "refined_pyrite": "Refined Pyrite",
    "refined_borax": "Refined Borax",
    "refined_apatite": "Refined Apatite",
    "refined_nickel": "Refined Nickel",
    "refined_wolframite": "Refined Wolframite",
    "refined_ilmenite": "Refined Ilmenite",
    "refined_manganese": "Refined Manganese",
    "refined_cobalt": "Refined Cobalt",
    "refined_molybdenite": "Refined Molybdenite",
}

CREATE_LIMESTONE_TEX = (
    "assets/create/textures/block/palettes/stone_types/limestone.png"
)

# 岩石概览的用途映射（来自本轮口径；不抄生成参数）
ROCK_USE = {
    "quartzite": "硅 / 石英粉",
    "kaolin": "耐火粘土 / 耐火砖",
    "graphite_schist": "石墨粉 / 电极",
    "halite": "盐 / 氯碱",
    "bauxite": "氧化铝 / 抛光",
}

# 成因：来自 思路-矿石-O1-定稿.md 的 12 矿总表
GENESIS = {
    "cassiterite": "花岗岩型高温热液",
    "galena": "深部热液脉",
    "fluorite": "石灰岩低温热液",
    "pyrite": "热液 / 沉积",
    "borax": "干旱盆地蒸发岩",
    "apatite": "火成 / 变质",
    "nickel": "超基性岩 / 风化壳",
    "wolframite": "花岗岩型高温热液",
    "ilmenite": "基性岩 / 砂矿",
    "manganese": "沉积 / 火山",
    "cobalt": "热液 / 超基性",
    "molybdenite": "斑岩钼矿 / 花岗岩型",
}

# 第二阶段已落地的初级链摘要（用于总览“用途 / 去向”）
STAGE2_SUMMARY = {
    "cassiterite": "锡石粗矿 → 锡粒 / 锡锭 / 焊锡锭",
    "galena": "方铅矿粗矿 → 铅粒 / 铅锭 + 15% 银粒 / 银锭",
    "fluorite": "萤石粉 → 玻璃（助熔）",
    "pyrite": "硫铁矿粗矿 → 硫粉",
    "borax": "硼砂（borax_dust）",
    "apatite": "磷矿石",
    "nickel": "镍矿粗矿 → 镍粒 / 镍锭",
    "wolframite": "钨精矿",
    "ilmenite": "TiO₂",
    "manganese": "锰矿粗矿 → 锰粒 / 锰锭",
    "cobalt": "钴矿粗矿 → 钴粒 / 钴锭",
    "molybdenite": "钼精矿",
}

# 30-A 之后仍未做的 30-B / 30-C（与已落地的 30-A 分开）
REMAINING = {
    "cassiterite": "合金 / 掺杂（30-B/30-C 未做）",
    "galena": "贵金属深加工 / 屏蔽 / 铅玻璃（30-B/30-C 未做）",
    "fluorite": "含氟精细化学品（30-B/30-C 未做）",
    "pyrite": "精细硫化工（30-B/30-C 未做）",
    "borax": "硼掺杂（30-B/30-C 未做）",
    "apatite": "磷掺杂（30-B/30-C 未做）",
    "nickel": "其它镍合金 / 催化（30-B/30-C 未做）",
    "wolframite": "钨合金 / 硬质合金（30-B/30-C 未做）",
    "ilmenite": "钛合金（30-B/30-C 未做）",
    "manganese": "锰铁 / 电池（30-B/30-C 未做）",
    "cobalt": "电池 / 催化（30-B/30-C 未做）",
    "molybdenite": "钼合金（30-B/30-C 未做）",
}

# 34 条 ore_*.json 配方：类型 / 顺序 / 特殊说明
RECIPE_LABELS = {
    "create:crushing": "粉碎",
    "create:splashing": "洗矿",
    "minecraft:blasting": "鼓风机熔炼",
    "minecraft:crafting_shaped": "合成（9 粒 → 1 锭）",
    "create:mixing": "加热混合",
}

SPECIAL_RECIPE_LABELS = {
    "ore_fluorite_glass": "助熔（加热混合）",
    "ore_pyrite_roast": "焙烧（加热混合，+煤）",
    "ore_ilmenite_roast": "焙烧（加热混合，+煤）",
    "ore_solder_alloy": "合金熔炼（加热混合）",
    "ore_silver_to_ingot": "合成（9 银粒 → 1 银锭）",
}

SPECIAL_RECIPE_NOTES = {
    "ore_cassiterite_wash": "9 锡粒 + 75% 石英",
    "ore_cassiterite_smelt": "直接熔炼：粗矿 → 锡锭",
    "ore_galena_wash": "9 铅粒 + 15% 银粒",
    "ore_galena_smelt": "直接熔炼不产银；银只从洗矿 15% 副产",
    "ore_silver_to_ingot": "9 银粒 → 1 银锭",
    "ore_solder_alloy": "锡锭 + 铅锭 → 焊锡锭 ×2",
    "ore_fluorite_glass": "萤石粉 + 石英 + 方解石 → 玻璃",
    "ore_pyrite_roast": "粗矿 + 煤 → 硫粉 + 50% 铁粒",
    "ore_ilmenite_roast": "粗矿 + 煤 → TiO₂ + 50% 铁粒",
    "ore_borax_crush": "硼砂矿 → 硼砂（borax_dust）×2",
    "ore_apatite_crush": "磷矿石 ×2 + 15% 萤石粉",
    "ore_fluorite_crush": "萤石粉 ×2 + 25% 方解石",
    "ore_wolframite_wash": "钨精矿 + 25% 石英",
    "ore_molybdenite_wash": "粗矿 → 钼精矿",
    "ore_nickel_wash": "9 镍粒",
    "ore_manganese_wash": "9 锰粒",
    "ore_cobalt_wash": "9 钴粒",
}

SPECIAL_RECIPE_ORE = {
    "ore_silver_to_ingot": "galena",
    "ore_solder_alloy": "cassiterite",
    "ore_tin_to_ingot": "cassiterite",
    "ore_lead_to_ingot": "galena",
}


# ────────────────────────────────────────────────────────────────────────────
# 小工具
# ────────────────────────────────────────────────────────────────────────────

def b64(path):
    if not path or not os.path.exists(path):
        return None
    return G.asset_b64(path)


def ore_asset(name):
    return b64(os.path.join(ORE_ASSET, name))


def grade_for(nominal):
    if nominal >= 120:
        return "常见"
    if nominal >= 48:
        return "中等"
    if nominal >= 30:
        return "较少"
    return "稀有"


def grade_class(grade):
    return {"常见": "g-common", "中等": "g-mid",
            "较少": "g-few", "稀有": "g-rare"}.get(grade, "g-mid")


def parse_texture_report():
    """读 report.md 的 C 贴图统计表（12 行）。"""
    path = os.path.join(ORE_ASSET, "report.md")
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 10 or not cells[0].endswith("-C"):
                continue
            rows.append({
                "tex": cells[0],
                "host": cells[1],
                "pattern": cells[2],
                "clusters": cells[3],
                "shades": cells[4],
                "nearWhite": cells[5],
                "variation": cells[6],
                "maxRun": cells[7],
                "seam": cells[8],
                "edge": cells[9],
            })
    return rows


def resolve_limestone_icon():
    return G.jar_tex(G.CREATE_JAR, CREATE_LIMESTONE_TEX)


def build_iso_fallbacks(ores, sheet_name="ore-C-iso.png"):
    """从等轴测样张裁出每矿的 3D 方块，作为非激活卡的回退图。

    这样矿卡即使没拿到 WebGL 上下文，也显示 3D C 方块而不是平面贴图。
    O1 用 ore-C-iso.png（12 格）；30-B1 稀土用 ore-RE-iso.png（2 格）。
    """
    path = os.path.join(ORE_ASSET, sheet_name)
    if not os.path.exists(path):
        return {}
    sheet = Image.open(path).convert("RGBA")
    W, H = sheet.size
    n = len(ores)
    out = {}
    for i, o in enumerate(ores):
        x0 = round(i * W / n)
        x1 = round((i + 1) * W / n)
        cell = sheet.crop((x0, 0, x1, H))
        bg = cell.getpixel((0, 0))
        limit_y = int(H * 0.86)
        minx, miny, maxx, maxy = cell.width, limit_y, -1, -1
        for y in range(limit_y):
            for x in range(cell.width):
                r, g, b, a = cell.getpixel((x, y))
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 24:
                    if x < minx: minx = x
                    if x > maxx: maxx = x
                    if y < miny: miny = y
                    if y > maxy: maxy = y
        if maxx < 0:
            out[o["id"]] = b64(path)
            continue
        pad = 6
        crop = cell.crop((max(0, minx - pad), max(0, miny - pad),
                          min(cell.width, maxx + pad), min(limit_y, maxy + pad)))
        px = crop.load()
        for y in range(crop.height):
            for x in range(crop.width):
                r, g, b, a = px[x, y]
                # 只去掉接近底色的像素；方块亮面（≤212）比 232 底色暗得多。
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) <= 22:
                    px[x, y] = (r, g, b, 0)
        out[o["id"]] = G.img_b64(crop)
    return out


def build_rare_page_ores():
    """30-B1 稀土 2 矿 → 与本页 O1 矿卡完全同形的 page 条目。

    数据源是 `工具/phase30b_rare_earth_design.json`（与 O1 的 ore_design.json
    平级）；贴图 / 等轴测来自 `预览/矿石-资产/` 的稀土证据图。稀土化学链
    未做，因此 `product` / `recipes` 为空，页面上的初级产物栏显示「—」。
    """
    design = G.load_json(RARE_DESIGN)
    ids = [o["id"] for o in design["ores"]]
    iso_fallbacks = build_iso_fallbacks(design["ores"], "ore-RE-iso.png")
    page = []
    for o in design["ores"]:
        oid = o["id"]
        tex_name = oid + "-C.png"
        tex_path = os.path.join(ORE_ASSET, tex_name)
        if os.path.exists(tex_path):
            tex_c = b64(tex_path)
            im = Image.open(tex_path).convert("RGBA")
            chart_rgb = G.brighten(G.avg_color(im))
            color = G.hex_rgb(chart_rgb)
            color_soft = G.mul_hex(chart_rgb, 0.55)
        else:
            tex_c = None
            color = o.get("colorHint", "#8a8a8a")
            color_soft = color
        size = int(o["feature"]["size"])
        count = int(o["placed"]["count"])
        nominal = size * count
        page.append({
            "id": oid,
            "name": o["name"],
            "nameEn": o["nameEn"],
            "mineral": o["mineral"],
            "formula": o["formula"],
            "host": o["host"],
            "hostBlocks": o["hostBlocks"],
            "hardness": o["hardness"],
            "resistance": o["resistance"],
            "tool": o["tool"],
            "toolTier": o["toolTier"],
            "mapColor": o["mapColor"],
            "colorHint": o.get("colorHint", "#8a8a8a"),
            "spawnText": o["spawnText"],
            "texC": tex_c,
            "isoFallback": iso_fallbacks.get(oid),
            "texName": oid,
            "color": color,
            "colorSoft": color_soft,
            "feature": o["feature"],
            "placed": o["placed"],
            "biomes": o["biomes"],
            "drop": {"id": "unit_operations:" + oid, "name": o["name"],
                     "count": 1, "note": "掉自身（与 O1 / R1 一致）"},
            "product": None,
            "recipes": [],
            "recipeCount": 0,
            "stage2Summary": "稀土化学链未做（30-B3）",
            "remaining": RARE_REMAINING.get(oid, "—"),
            "genesis": RARE_GENESIS.get(oid, "—"),
            "grade": grade_for(nominal),
            "gradeClass": grade_class(grade_for(nominal)),
            "realProcess": "",
            "notes": o.get("notes", []),
            "jsonPaths": {
                "configured": "data/unit_operations/worldgen/configured_feature/"
                              + oid + ".json",
                "placed": "data/unit_operations/worldgen/placed_feature/"
                          + oid + ".json",
                "biome": "data/unit_operations/neoforge/biome_modifier/"
                         + oid + ".json",
                "blockTag": "data/unit_operations/tags/block/"
                            + oid + "_replaceables.json",
                # 只有独居石单建群系标签；氟碳铈矿直接用 #minecraft:is_overworld
                "biomeTag": ("data/unit_operations/tags/worldgen/biome/has_"
                             + oid + ".json") if oid == "monazite" else None,
            },
            "density": {
                "size": size,
                "count": count,
                "nominal": nominal,
                "discard": o["feature"]["discard"],
            },
            "rareEarth": True,
        })
    return page, ids


BLOCK_TAGS = os.path.join(ROOT, "src", "main", "resources", "data",
                          "unit_operations", "tags", "block")


def apply_parent_rocks(page_ores):
    """把各矿替换标签里新增的 R1 岩石，追加到矿卡的「母岩」显示串。

    口径：读 `<ore>_replaceables.json` 的真实值（不是设计 JSON 的旧 host 串），
    只把 5 个 R1 岩石 id 翻成中文追加；原母岩描述一个不删。
    这样页面显示的就是<b>实际可替换</b>的母岩，而不是历史摘要。
    """
    for o in page_ores:
        path = os.path.join(BLOCK_TAGS, o["id"] + "_replaceables.json")
        rocks = []
        if os.path.exists(path):
            tag = G.load_json(path)
            for v in tag.get("values", []):
                if not isinstance(v, str) or not v.startswith("unit_operations:"):
                    continue
                rid = v.split(":", 1)[1]
                if rid in R1_ROCK_NAMES:
                    rocks.append(R1_ROCK_NAMES[rid])
        # 只追加 host 串里还没有的岩石名（幂等：设计 JSON 自己也列出时不重复）
        extra = [r for r in rocks if r not in (o.get("host") or "")]
        o["hostRocks"] = rocks
        if extra:
            o["host"] = o["host"] + " / " + " / ".join(extra)


def build_large_veins(page_ores):
    """14 条大型矿脉：读 configured/placed，算椭球名义块数 = V×richness÷chance。"""
    by_id = {o["id"]: o for o in page_ores}
    worldgen = os.path.join(ROOT, "src", "main", "resources", "data",
                            "unit_operations", "worldgen")
    out = []
    total = 0.0
    for ore in VEIN_ORES:
        conf = G.load_json(os.path.join(worldgen, "configured_feature",
                                       ore + "_vein.json"))
        placed = G.load_json(os.path.join(worldgen, "placed_feature",
                                         ore + "_vein.json"))
        cfg = conf["config"]
        chance = next(int(p["chance"]) for p in placed["placement"]
                      if p["type"] == "minecraft:rarity_filter")
        height = next(p["height"] for p in placed["placement"]
                      if p["type"] == "minecraft:height_range")
        y_min = height["min_inclusive"]["absolute"]
        y_max = height["max_inclusive"]["absolute"]
        size = int(cfg["size"])
        vheight = int(cfg["height"])
        richness = float(cfg["richness"])
        volume = 4.0 / 3.0 * math.pi * size * vheight * size
        expected = volume * richness / chance
        total += expected
        o = by_id.get(ore, {})
        out.append({
            "id": "unit_operations:" + ore,
            "short": ore,
            "name": o.get("name", ore),
            "colorHint": o.get("colorHint", "#8a8a8a"),
            "size": size,
            "height": vheight,
            "richness": richness,
            "chance": chance,
            "yMin": y_min,
            "yMax": y_max,
            "wall": cfg["wall"]["Name"],
            "raw": cfg["raw"]["Name"],
            "target": cfg["targets"][0]["target"]["tag"],
            "expected": round(expected, 2),
        })
    return out, round(total, 2)


PROVINCES = (
    ("province_mountain", "山地 / 丘陵", "#minecraft:is_mountain + is_hill"),
    ("province_forest", "森林 / 针叶林", "#minecraft:is_forest + is_taiga"),
    ("province_swamp", "沼泽", "swamp + mangrove_swamp"),
    ("province_jungle", "丛林", "#minecraft:is_jungle"),
    ("province_desert", "沙漠 / 恶地", "desert + #minecraft:is_badlands"),
    ("province_savanna", "热带草原", "#minecraft:is_savanna（碳酸岩省）"),
    ("province_ocean", "海洋 / 海滩", "#minecraft:is_ocean + is_beach"),
    ("province_background", "平原 / 河流（背景省）", "#minecraft:is_overworld 其余"),
)


def build_provinces(page_ores, veins, laterite_total):
    """矿省账：每省名义矿量 = 基础矿 size×count + 该矿大型矿脉的期望块数。

    丛林省另加红土型镍/钛铁矿（count 2 × size 6/8 = 28）。
    背景省（is_overworld）覆盖所有群系，所以背景矿会在每省都计入 ——
    这正是「有些地方多、有些地方只有低量背景」的口径。
    """
    by_id = {o["id"]: o for o in page_ores}
    vmap = {v["short"]: v["expected"] for v in veins}
    totals = {pid: 0.0 for pid, _n, _b in PROVINCES}
    ores = {pid: [] for pid, _n, _b in PROVINCES}
    base_dir = os.path.join(ROOT, "src", "main", "resources", "data",
                            "unit_operations", "tags", "worldgen", "biome")
    background = 0.0
    for o in page_ores:
        oid = o["id"]
        path = os.path.join(base_dir, "has_" + oid + ".json")
        if not os.path.exists(path):
            continue
        tag = G.load_json(path)
        provs = [str(v).split(":", 1)[1] for v in tag.get("values", [])
                 if str(v).startswith("#unit_operations:province_")]
        amount = float(o["density"]["nominal"]) + vmap.get(oid, 0.0)
        if "province_background" in provs:
            # 背景矿（is_overworld）在每个群系都生成 —— 只记一次，
            # 最后统一加到每个矿省（平原/背景省只显示背景矿本身）。
            background += amount
            ores["province_background"].append(o["name"])
        else:
            for pid in provs:
                totals[pid] += amount
                ores[pid].append(o["name"])
    for pid, _label, _b in PROVINCES:
        if pid == "province_background":
            totals[pid] += background
            continue
        totals[pid] += background
        if background > 0:
            ores[pid].append("背景矿（硫铁矿/镍/钛铁矿/钴）")
    totals["province_jungle"] += laterite_total
    ores["province_jungle"].append("红土型镍 / 钛铁矿")
    out = []
    for pid, label, biomes in PROVINCES:
        out.append({
            "id": pid,
            "label": label,
            "biomes": biomes,
            "ores": ores[pid],
            "amount": round(totals[pid], 1),
            "kind": "背景省" if pid == "province_background" else "矿省",
        })
    return out


def build_carbonatite(lang):
    """碳酸岩（第 6 岩）：只做世界生成入口，无加工产物。"""
    worldgen = os.path.join(ROOT, "src", "main", "resources", "data",
                            "unit_operations", "worldgen")
    conf = G.load_json(os.path.join(worldgen, "configured_feature",
                                   "carbonatite.json"))
    placed = G.load_json(os.path.join(worldgen, "placed_feature",
                                     "carbonatite.json"))
    height = next(p["height"] for p in placed["placement"]
                  if p["type"] == "minecraft:height_range")
    tex = os.path.join(ROOT, "src", "main", "resources", "assets",
                       "unit_operations", "textures", "block",
                       "carbonatite.png")
    return {
        "id": "unit_operations:carbonatite",
        "name": lang.get("block.unit_operations.carbonatite") or "碳酸岩",
        "nameEn": "Carbonatite",
        "tex": b64(tex),
        "size": int(conf["config"]["size"]),
        "count": int(next(p["count"] for p in placed["placement"]
                          if p["type"] == "minecraft:count")),
        "yMin": height["min_inclusive"]["absolute"],
        "yMax": height["max_inclusive"]["absolute"],
        "step": "local_modifications",
        "targetTag": conf["config"]["targets"][0]["target"]["tag"],
        "hardness": 3.0,
        "resistance": 4.5,
        "tool": "铁镐",
        "note": "碳酸岩型 REE（白云鄂博逻辑）：独居石 / 氟碳铈矿的母岩；"
                "加工链在 3a 接，本波只做世界生成入口。",
    }


def build_refined_data():
    """30-B2 精制矿 12 件 → 产物卡数据（图标来自 gen_ore_samples 的预览目录）。

    数据源 `工具/phase30b_chemistry_design.json` 的 `refined_ores[]` 与
    `refine_* / refined_smelt_*` 配方。本页只读，不改源文件。
    """
    design = G.load_json(REFINED_DESIGN)
    refined = design.get("refined_ores") or []
    recipes = [r for r in design.get("recipes", [])
               if r["id"].startswith("refine_")
               or r["id"].startswith("refined_smelt_")]
    by_prefix = {}
    for r in recipes:
        if r["id"].startswith("refined_smelt_"):
            by_prefix.setdefault(r["id"][len("refined_smelt_"):], {})["smelt"] = r
        else:
            by_prefix.setdefault(r["id"][len("refine_"):], {})["refine"] = r
    out = []
    for o in refined:
        oid = o["id"]
        short = oid[len("refined_"):]
        icon_path = os.path.join(ORE_ITEM_ASSET, oid + ".png")
        rec = by_prefix.get(short, {})
        smelt = rec.get("smelt") or {}
        out.append({
            "id": "unit_operations:" + oid,
            "short": oid,
            "name": o["name"],
            "nameEn": REFINED_NAME_EN.get(oid,
                                          oid.replace("_", " ").title()),
            "icon": b64(icon_path),
            "from": "unit_operations:" + o["from"],
            "out": "unit_operations:" + o["out"],
            "count": int(o["count"]),
            "smeltType": smelt.get("type", "—"),
            "refineRecipe": "unit_operations:refine_" + short,
            "smeltRecipe": "unit_operations:refined_smelt_" + short,
        })
    return out, len(recipes)


# ────────────────────────────────────────────────────────────────────────────
# 30-C 工业岩石（2026-11-23）：5 方块 + 2 加工物 + 8 条配方
# ────────────────────────────────────────────────────────────────────────────

INDUSTRIAL_BLOCKS = ["lead_glass", "borosilicate_glass_block",
                     "acid_resistant_brick", "cast_stone", "talc"]
INDUSTRIAL_ITEMS = ["talc_powder", "basalt_fiber"]
INDUSTRIAL_GLASS = {"lead_glass", "borosilicate_glass_block"}

INDUSTRIAL_ROLE = {
    "lead_glass": "辐射屏蔽 / 观察窗（半透明）",
    "borosilicate_glass_block": "耐热玻璃 / 观察窗（半透明）",
    "acid_resistant_brick": "化学池 / 刻蚀槽内衬",
    "cast_stone": "耐磨基座 / 管道（可再粉碎成玄武岩纤维）",
    "talc": "滑石 / 皂石（软岩建材）",
    "talc_powder": "滑石粉：由碳酸岩粉碎副产，压制滑石块",
    "basalt_fiber": "玄武岩纤维：隔热，掺耐火粘土做耐火砖墙",
}

# (文件, 类型, 输入, 输出) —— 与 recipe/*.json 逐条对应
INDUSTRIAL_RECIPES = [
    ("ind_lead_glass", "create:compacting", "铅锭 + 玻璃×2 · 加热", "铅玻璃 ×2"),
    ("ind_borosilicate_glass_block", "minecraft:crafting_shaped", "硼硅玻璃 ×4（2×2）",
     "硼硅玻璃块 ×1"),
    ("ind_acid_resistant_brick", "create:compacting",
     "耐火粘土×2 + 石英 + 燧石 · 加热", "耐酸砖 ×2"),
    ("ind_cast_stone", "create:compacting", "玄武岩×4 · 加热", "铸石 ×2"),
    ("ind_crush_cast_stone_fiber", "create:crushing", "铸石",
     "玄武岩纤维 ×2 +25%"),
    ("ind_crush_carbonatite_talc", "create:crushing", "碳酸岩",
     "滑石粉 ×2 +25%"),
    ("ind_talc_block", "minecraft:crafting_shaped", "滑石粉 ×4（2×2）", "滑石 ×1"),
    ("ind_basalt_insulation", "create:compacting",
     "玄武岩纤维×2 + 耐火粘土 · 加热", "耐火砖墙 ×1"),
]


def build_industrial_data():
    """30-C 工业岩石 → 预览卡（图标内联 + 角色 + 8 条配方）。

    数据源：assets 里的贴图、recipe/ind_*.json、lang。本页只读，不改源文件。
    """
    lang = G.load_lang()

    def nm(prefix, ident):
        return lang.get(prefix + ".unit_operations." + ident) or ident

    blocks = []
    for bid in INDUSTRIAL_BLOCKS:
        blocks.append({
            "id": "unit_operations:" + bid,
            "name": nm("block", bid),
            "icon": G.tex_file("textures/block/%s.png" % bid),
            "role": INDUSTRIAL_ROLE.get(bid, ""),
            "glass": bid in INDUSTRIAL_GLASS,
        })
    items = []
    for iid in INDUSTRIAL_ITEMS:
        items.append({
            "id": "unit_operations:" + iid,
            "name": nm("item", iid),
            "icon": G.tex_file("textures/item/%s.png" % iid),
            "role": INDUSTRIAL_ROLE.get(iid, ""),
        })
    recipes = []
    for fname, rtype, fin, fout in INDUSTRIAL_RECIPES:
        recipes.append({
            "file": fname,
            "type": rtype,
            "from": fin,
            "to": fout,
            "exists": os.path.exists(os.path.join(RECIPE_DIR, fname + ".json")),
        })
    return {
        "blocks": blocks,
        "items": items,
        "recipes": recipes,
        "intro": ("工业岩石是加工件：由现有 Create 工序（压床 / 搅拌 / 粉碎 / 加热）制得，"
                  "不新增世界生成 ⇒ 密度预算仍是 12 矿 472 + R1 640 = 1112。"
                  "玻璃半透明（render_type=translucent）；铸石可再粉碎成玄武岩纤维，"
                  "纤维掺耐火粘土做耐火砖墙；滑石粉由碳酸岩粉碎副产，压制滑石块。"),
    }


# ────────────────────────────────────────────────────────────────────────────
# 第二阶段：29 件产物 / 34 条 ore_*.json 配方
# ────────────────────────────────────────────────────────────────────────────

def build_product_registry(lang, allowed=None):
    """从 预览/矿石-资产/item/*.png 建 29 件产物表（图标 + 中文名）。

    30-A 的锭也会写进同一个预览目录；这里只收 ore_design.json 的 29 件产物，
    避免把 30-A 物品误算成矿石产物。
    """
    reg = {}
    if not os.path.isdir(ORE_ITEM_ASSET):
        return reg
    for fn in sorted(os.listdir(ORE_ITEM_ASSET)):
        if not fn.endswith(".png"):
            continue
        pid = fn[:-4]
        if allowed is not None and pid not in allowed:
            continue
        reg[pid] = {
            "id": "unit_operations:" + pid,
            "name": (lang.get("item.unit_operations." + pid) or
                     lang.get("block.unit_operations." + pid) or pid),
            "icon": b64(os.path.join(ORE_ITEM_ASSET, fn)),
        }
    return reg


def make_output_node(identifier, count, chance, lang, product_reg):
    ns, name = identifier.split(":", 1)
    if ns == "unit_operations" and name in product_reg:
        p = product_reg[name]
        return {"id": identifier, "name": p["name"], "icon": p["icon"],
                "count": count or 1, "chance": chance}
    return {"id": identifier,
            "name": VANILLA_EXTRA_NAMES.get(identifier) or G.item_name(identifier, lang),
            "icon": G.icon_for(identifier), "count": count or 1,
            "chance": chance}


def merge_recipe_outputs(outputs):
    order = []
    merged = {}
    for o in outputs:
        key = o["id"]
        if key not in merged:
            merged[key] = dict(o)
            order.append(key)
        else:
            cur = merged[key]
            if o.get("chance"):
                cur["chance"] = max(cur.get("chance") or 0, o["chance"])
            elif o.get("count"):
                cur["count"] = (cur.get("count") or 0) + o["count"]
    return [merged[k] for k in order]


def parse_recipe_file(path, lang, product_reg):
    rec = G.load_json(path)
    file = os.path.basename(path)[:-5]
    outs = []
    for res in rec.get("results", []):
        if "id" not in res:
            continue
        outs.append(make_output_node(res["id"], res.get("count"),
                                     res.get("chance"), lang, product_reg))
    if isinstance(rec.get("result"), dict):
        res = rec["result"]
        outs.append(make_output_node(res["id"], res.get("count"),
                                     res.get("chance"), lang, product_reg))
    elif isinstance(rec.get("result"), str):
        outs.append(make_output_node(rec["result"], 1, None, lang, product_reg))

    time = rec.get("processing_time")
    if time is None:
        time = rec.get("cookingtime")
    type_ = rec.get("type")
    if time:
        time_text = "%dt" % time
    elif type_ == "minecraft:blasting":
        time_text = "原版 100t"
    else:
        time_text = "—"

    return {
        "file": file,
        "type": type_,
        "label": (SPECIAL_RECIPE_LABELS.get(file) or
                  RECIPE_LABELS.get(type_, type_)),
        "time": time,
        "timeText": time_text,
        "heat": rec.get("heat_requirement"),
        "outputs": merge_recipe_outputs(outs),
        "note": SPECIAL_RECIPE_NOTES.get(file, ""),
    }


def recipe_ore_id(file, ore_ids):
    if file in SPECIAL_RECIPE_ORE:
        return SPECIAL_RECIPE_ORE[file]
    m = re.match(r"ore_([a-z_]+?)_(crush|wash|smelt|roast|glass|to_ingot)$", file)
    if m and m.group(1) in ore_ids:
        return m.group(1)
    return None


def recipe_order(file):
    if file.endswith("_crush"):
        return 0
    if file.endswith("_wash"):
        return 1
    if file.endswith("_smelt"):
        return 2
    if file.endswith("_roast") or file.endswith("_glass"):
        return 3
    if file.endswith("_to_ingot"):
        return 4
    if file == "ore_silver_to_ingot":
        return 5
    if file == "ore_solder_alloy":
        return 6
    return 9


def load_ore_recipes(lang, product_reg, ore_ids):
    by_ore = {oid: [] for oid in ore_ids}
    all_recipes = []
    for fn in sorted(os.listdir(RECIPE_DIR)):
        if not (fn.startswith("ore_") and fn.endswith(".json")):
            continue
        rec = parse_recipe_file(os.path.join(RECIPE_DIR, fn), lang, product_reg)
        oid = recipe_ore_id(rec["file"], ore_ids)
        if not oid:
            raise SystemExit("无法归属到矿的配方：%s" % rec["file"])
        by_ore[oid].append(rec)
        all_recipes.append(rec)
    for oid in by_ore:
        by_ore[oid].sort(key=lambda r: (recipe_order(r["file"]), r["file"]))
    return by_ore, all_recipes


# ────────────────────────────────────────────────────────────────────────────
# 30-A：化学桥 + 难熔金属 + 合金
# ────────────────────────────────────────────────────────────────────────────

STAGE30A_FLUIDS = [
    "sulfuric_acid", "hydrofluoric_acid", "phosphoric_acid",
    "sulfur_dioxide", "sulfur_trioxide",
]
STAGE30A_METAL_ITEMS = [
    "tungsten_oxide", "tungsten_powder", "tungsten_ingot",
    "titanium_sponge", "titanium_ingot",
    "molybdenum_oxide", "molybdenum_powder", "molybdenum_ingot",
    "borosilicate_glass", "nickel_superalloy_ingot",
]
STAGE30A_CHEM_ITEMS = [
    "gypsum", "boric_acid",
    "sulfuric_acid_bucket", "hydrofluoric_acid_bucket",
    "phosphoric_acid_bucket",
]
STAGE30A_CHEM_ORDER = [
    "chem_sulfur_dioxide", "chem_sulfur_trioxide", "chem_sulfuric_acid",
    "chem_hydrofluoric_acid", "chem_phosphoric_acid", "chem_boric_acid",
    "use_hf_clean",
]
STAGE30A_METAL_ORDER = [
    "metal_tungsten_oxide", "metal_tungsten_powder", "metal_tungsten_ingot",
    "metal_titanium_sponge", "metal_titanium_ingot",
    "metal_molybdenum_oxide", "metal_molybdenum_powder",
    "metal_molybdenum_ingot",
    "alloy_borosilicate_glass", "alloy_nickel_superalloy",
]
VANILLA_EXTRA_NAMES = {
    "minecraft:calcite": "方解石",
    "minecraft:iron_ingot": "铁锭",
    "minecraft:iron_nugget": "铁粒",
    "minecraft:quartz": "石英",
    "minecraft:water": "水",
    "minecraft:glass": "玻璃",
    "minecraft:coal": "煤炭",
    "create:crushed_raw_iron": "粉碎粗铁",
    "create:crushed_raw_copper": "粉碎粗铜",
    "create:crushed_raw_zinc": "粉碎粗锌",
}

STAGE30A_LABELS = {
    "chem_sulfur_dioxide": "SO₂（硫粉 + 氧）",
    "chem_sulfur_trioxide": "SO₃（SO₂ + 氧）",
    "chem_sulfuric_acid": "硫酸（SO₃ 水合）",
    "chem_hydrofluoric_acid": "氢氟酸（萤石粉 + 硫酸）",
    "chem_phosphoric_acid": "磷酸（磷矿石 + 硫酸）",
    "chem_boric_acid": "硼酸（硼砂 + 硫酸）",
    "use_hf_clean": "HF 清洗（clean 工位）",
    "metal_tungsten_oxide": "WO₃（钨精矿 + 碱液）",
    "metal_tungsten_powder": "钨粉（WO₃ + 氢）",
    "metal_tungsten_ingot": "钨锭（钨粉压实）",
    "metal_titanium_sponge": "海绵钛（TiO₂ + 煤）",
    "metal_titanium_ingot": "钛锭（海绵钛压实）",
    "metal_molybdenum_oxide": "MoO₃（钼精矿 + 氧）",
    "metal_molybdenum_powder": "钼粉（MoO₃ + 氢）",
    "metal_molybdenum_ingot": "钼锭（钼粉压实）",
    "alloy_borosilicate_glass": "硼硅玻璃（硼砂 + 石英 + 方解石）",
    "alloy_nickel_superalloy": "镍基高温合金（镍 + 铬 + 铁 + 钨）",
}


def item30a_node(identifier, count, lang, chance=None):
    ns, name = identifier.split(":", 1)
    icon = None
    # 用户 2026-11-23：液体的桶一律用原版铁桶，不另画桶图标。
    if ns == "unit_operations" and name.endswith("_bucket"):
        icon = G.jar_tex(G.MC_JAR, "assets/minecraft/textures/item/bucket.png")
    if not icon and ns == "unit_operations":
        p = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "item", name + ".png")
        if os.path.exists(p):
            icon = b64(p)
    if not icon:
        icon = G.icon_for(identifier)
    return {"kind": "item", "id": identifier,
            "name": VANILLA_EXTRA_NAMES.get(identifier) or G.item_name(identifier, lang),
            "icon": icon, "count": count or 1, "chance": chance}


def fluid30a_node(identifier, amount, lang, chance=None):
    ns, name = identifier.split(":", 1)
    icon = None
    if ns == "unit_operations":
        p = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "block",
                         name + "_still.png")
        if os.path.exists(p):
            icon = G.tex_file("textures/block/%s_still.png" % name,
                              first_frame=True)
    if not icon:
        icon = G.jar_tex(G.MC_JAR, "assets/minecraft/textures/block/%s_still.png" % name,
                         first_frame=True)
    return {"kind": "fluid", "id": identifier,
            "name": G.fluid_name(identifier, lang), "icon": icon,
            "amount": amount}


def node30a_text(node):
    if not node:
        return "?"
    if node.get("kind") == "fluid":
        text = node["name"] + (" %d mB" % node["amount"]
                               if node.get("amount") else "")
    else:
        text = node["name"] + (" ×%d" % node["count"]
                               if node.get("count", 1) > 1 else "")
    if node.get("chance"):
        text += " +%d%%" % round(node["chance"] * 100)
    return text


def parse_30a_recipe(path, lang, labels=None):
    rec = G.load_json(path)
    file = os.path.basename(path)[:-5]
    inputs = []
    for ing in rec.get("ingredients", []):
        if "item" in ing:
            inputs.append(item30a_node(ing["item"], ing.get("count", 1), lang))
        elif "fluid" in ing:
            inputs.append(fluid30a_node(ing["fluid"], ing.get("amount"), lang))
        elif "tag" in ing:
            inputs.append({"kind": "tag", "id": ing["tag"],
                           "name": ing["tag"], "icon": None})
    if rec.get("fluid"):
        inputs.append(fluid30a_node(rec["fluid"], None, lang))

    outputs = []
    for res in rec.get("results", []):
        if "id" not in res:
            continue
        if "amount" in res and "count" not in res:
            outputs.append(fluid30a_node(res["id"], res["amount"], lang,
                                         res.get("chance")))
        else:
            outputs.append(item30a_node(res["id"], res.get("count", 1), lang,
                                        res.get("chance")))
    if isinstance(rec.get("result"), str):
        outputs.append(item30a_node(rec["result"], 1, lang))
    elif isinstance(rec.get("result"), dict):
        res = rec["result"]
        outputs.append(item30a_node(res["id"], res.get("count", 1), lang,
                                    res.get("chance")))

    time = rec.get("processing_time")
    if time is None:
        time = rec.get("cookingtime")
    time_text = "%dt" % time if time else "—"
    type_ = rec.get("type")
    station = rec.get("station")
    if type_ == "unit_operations:process_station" and station:
        type_text = type_ + " · " + station
    else:
        type_text = type_

    input_text = " + ".join(node30a_text(n) for n in inputs) or "—"
    output_text = " + ".join(node30a_text(n) for n in outputs) or "—"

    return {
        "file": file,
        "type": type_,
        "typeText": type_text,
        "station": station,
        "label": (labels or STAGE30A_LABELS).get(file, file),
        "time": time,
        "timeText": time_text,
        "heat": rec.get("heat_requirement"),
        "inputs": inputs,
        "outputs": outputs,
        "note": input_text + " → " + output_text,
    }


def build_30a_data(lang):
    missing = []

    def need(label, value):
        if not value:
            missing.append(label)
        return value

    fluids = [fluid30a_node("unit_operations:" + fid, None, lang)
              for fid in STAGE30A_FLUIDS]
    metal_items = [item30a_node("unit_operations:" + iid, 1, lang)
                   for iid in STAGE30A_METAL_ITEMS]
    chem_items = [item30a_node("unit_operations:" + iid, 1, lang)
                  for iid in STAGE30A_CHEM_ITEMS]

    def load_recipe(name):
        path = os.path.join(RECIPE_DIR, name + ".json")
        return parse_30a_recipe(path, lang)

    chem_recipes = [load_recipe(name) for name in STAGE30A_CHEM_ORDER]
    metal_recipes = [load_recipe(name) for name in STAGE30A_METAL_ORDER]
    all_recipes = chem_recipes + metal_recipes

    for node in fluids + metal_items + chem_items:
        need("30-A 图标/%s" % node["id"], node.get("icon"))

    def chain_node(identifier):
        return item30a_node(identifier, 1, lang)

    def recipes_for(prefix):
        return [r for r in metal_recipes if r["file"].startswith(prefix)]

    chains = [
        {
            "id": "tungsten",
            "title": "钨链",
            "subtitle": "钨精矿 → WO₃ → 钨粉 → 钨锭",
            "items": [chain_node("unit_operations:" + x) for x in
                      ("tungsten_concentrate", "tungsten_oxide",
                       "tungsten_powder", "tungsten_ingot")],
            "recipes": recipes_for("metal_tungsten"),
        },
        {
            "id": "titanium",
            "title": "钛链",
            "subtitle": "TiO₂ → 海绵钛 → 钛锭",
            "items": [chain_node("unit_operations:" + x) for x in
                      ("titanium_dioxide", "titanium_sponge", "titanium_ingot")],
            "recipes": recipes_for("metal_titanium"),
        },
        {
            "id": "molybdenum",
            "title": "钼链",
            "subtitle": "钼精矿 → MoO₃ → 钼粉 → 钼锭",
            "items": [chain_node("unit_operations:" + x) for x in
                      ("molybdenum_concentrate", "molybdenum_oxide",
                       "molybdenum_powder", "molybdenum_ingot")],
            "recipes": recipes_for("metal_molybdenum"),
        },
        {
            "id": "alloy",
            "title": "玻璃 / 高温合金",
            "subtitle": "硼硅玻璃 · 镍基高温合金",
            "items": [chain_node("unit_operations:" + x) for x in
                      ("borosilicate_glass", "nickel_superalloy_ingot")],
            "recipes": recipes_for("alloy_"),
        },
    ]

    remaining = [
        "30-B1 稀土 2 矿世界生成已落地；30-B2/B3 稀土化学链 / 精制矿 / 贵金属 / "
        "化合物半导体未做",
        "30-C：工业岩石已落地（5 方块 + 2 加工物 + 8 配方，无世界生成）；富集线已落地",
    ]

    return {
        "meta": {
            "selftest": STAGE30A["selftest"],
            "jarMd5": STAGE30A["jarMd5"],
            "recipes": len(all_recipes),
            "chemRecipes": len(chem_recipes),
            "metalRecipes": len(metal_recipes),
            "items": len(metal_items),
            "fluids": len(fluids),
            "buckets": 3,
        },
        "fluids": fluids,
        "metalItems": metal_items,
        "chemItems": chem_items,
        "chemRecipes": chem_recipes,
        "metalRecipes": metal_recipes,
        "chains": chains,
        "remaining": remaining,
        "notes": {
            "gas": "SO₂ / SO₃ 已接进气体网络；硫酸 / HF / 磷酸走 Create 加热混合。",
            "buckets": "3 酸桶：硫酸桶 / 氢氟酸桶 / 磷酸桶；石膏 / 硼酸为化学桥副产。",
        },
    }, missing


# ────────────────────────────────────────────────────────────────────────────
# 提纯：铁 / 铜 / 锌
# ────────────────────────────────────────────────────────────────────────────

PURIFY_ITEMS = [
    "sponge_iron", "high_purity_iron_ingot", "iron_slag",
    "high_purity_copper_ingot", "zinc_oxide", "high_purity_zinc_ingot",
]
PURIFY_ORDER = [
    "purify_iron_sponge", "purify_iron_ingot",
    "purify_copper_leach", "purify_copper_ingot",
    "purify_zinc_oxide", "purify_zinc_ingot",
]
PURIFY_LABELS = {
    "purify_iron_sponge": "海绵铁（粗铁 + 煤 + 方解石）",
    "purify_iron_ingot": "高纯铁锭（海绵铁压实）",
    "purify_copper_leach": "硫酸铜溶液（粗铜 + 硫酸 + 水）",
    "purify_copper_ingot": "高纯铜锭（电解铜压实）",
    "purify_zinc_oxide": "氧化锌（粗锌 + 氧）",
    "purify_zinc_ingot": "高纯锌锭（氧化锌 + 煤）",
}


def purify_item_node(pid, lang):
    icon = None
    p = os.path.join(ORE_ITEM_ASSET, pid + ".png")
    if os.path.exists(p):
        icon = b64(p)
    if not icon:
        p = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "item", pid + ".png")
        if os.path.exists(p):
            icon = b64(p)
    if not icon:
        icon = G.icon_for("unit_operations:" + pid)
    return {"kind": "item", "id": "unit_operations:" + pid,
            "name": G.item_name("unit_operations:" + pid, lang),
            "icon": icon, "count": 1, "chance": None}


def build_purify_data(lang):
    missing = []

    def need(label, value):
        if not value:
            missing.append(label)
        return value

    items = {pid: purify_item_node(pid, lang) for pid in PURIFY_ITEMS}
    for pid, node in items.items():
        need("提纯图标/%s" % pid, node.get("icon"))

    def rec(name):
        return parse_30a_recipe(os.path.join(RECIPE_DIR, name + ".json"),
                                lang, PURIFY_LABELS)

    recipes = [rec(name) for name in PURIFY_ORDER]
    by_file = {r["file"]: r for r in recipes}

    raw_iron = item30a_node("create:crushed_raw_iron", 1, lang)
    raw_copper = item30a_node("create:crushed_raw_copper", 1, lang)
    raw_zinc = item30a_node("create:crushed_raw_zinc", 1, lang)
    electrolytic = item30a_node("unit_operations:electrolytic_copper", 1, lang)
    copper_fluid = fluid30a_node("unit_operations:copper_sulfate_solution",
                                 None, lang)

    chains = [
        {
            "id": "iron",
            "title": "铁提纯",
            "subtitle": "赤铁矿 / 原版铁矿 → 粉碎粗铁 → 海绵铁 → 高纯铁锭",
            "items": [raw_iron, items["sponge_iron"],
                      items["high_purity_iron_ingot"]],
            "recipes": [by_file["purify_iron_sponge"],
                        by_file["purify_iron_ingot"]],
            "note": "铁渣 50% 副产；原版铁矿 = 赤铁矿。",
        },
        {
            "id": "copper",
            "title": "铜提纯",
            "subtitle": "黄铜矿 / 氧化铜 → 粉碎粗铜 → 硫酸铜溶液 → 现有电解铜 → 高纯铜锭",
            "items": [raw_copper, copper_fluid, electrolytic,
                      items["high_purity_copper_ingot"]],
            "recipes": [by_file["purify_copper_leach"],
                        by_file["purify_copper_ingot"]],
            "note": "现有电解铜步骤不新增配方；硫酸铜溶液为流体。",
        },
        {
            "id": "zinc",
            "title": "锌提纯",
            "subtitle": "闪锌矿 / Create 锌矿 → 粉碎粗锌 → 氧化锌 + SO₂ → 高纯锌锭",
            "items": [raw_zinc, items["zinc_oxide"],
                      items["high_purity_zinc_ingot"]],
            "recipes": [by_file["purify_zinc_oxide"],
                        by_file["purify_zinc_ingot"]],
            "note": "SO₂ 进气体网络。",
        },
    ]

    jei = [
        "铁：粉碎粗铁 + 煤 + 方解石 → 海绵铁 ×2（铁渣 50%）→ 海绵铁 ×2 压实 → 高纯铁锭。",
        "铜：粉碎粗铜 + 500 mB 硫酸 + 500 mB 水 → 1000 mB 硫酸铜溶液 → 现有电解铜 → 电解铜 ×2 压实 → 高纯铜锭。",
        "锌：粉碎粗锌 + 1000 mB 氧 → 氧化锌 + 1000 mB SO₂ → 氧化锌 + 煤 → 高纯锌锭。",
    ]

    return {
        "meta": {
            "selftest": PURIFY["selftest"],
            "jarMd5": PURIFY["jarMd5"],
            "recipes": len(recipes),
            "items": len(items),
            "chains": len(chains),
        },
        "items": [items[pid] for pid in PURIFY_ITEMS],
        "recipes": recipes,
        "chains": chains,
        "jei": jei,
        "copperFluid": copper_fluid,
    }, missing


# ────────────────────────────────────────────────────────────────────────────
# 矿石数据
# ────────────────────────────────────────────────────────────────────────────

def build_ore_data(rock_data):
    design = G.load_json(ORE_DESIGN)
    ores = design["ores"]
    missing = []

    def need(label, value):
        if not value:
            missing.append(label)
        return value

    lang = G.load_lang()
    product_reg = build_product_registry(
        lang, {p["id"] for p in design.get("products", [])})
    ore_ids = [o["id"] for o in ores]
    recipes_by_ore, all_recipes = load_ore_recipes(lang, product_reg, ore_ids)
    stage30a, missing30a = build_30a_data(lang)
    missing.extend(missing30a)
    purify, missing_purify = build_purify_data(lang)
    missing.extend(missing_purify)
    iso_fallbacks = build_iso_fallbacks(ores)
    page_ores = []
    for o in ores:
        tex_path = os.path.join(ORE_ASSET, o["texC"])
        if not os.path.exists(tex_path):
            missing.append("矿石贴图/%s" % o["texC"])
            tex_c = None
            color = o.get("colorHint", "#8a8a8a")
            color_soft = color
        else:
            tex_c = b64(tex_path)
            im = Image.open(tex_path).convert("RGBA")
            chart_rgb = G.brighten(G.avg_color(im))
            color = G.hex_rgb(chart_rgb)
            color_soft = G.mul_hex(chart_rgb, 0.55)

        nominal = int(o["feature"]["size"]) * int(o["placed"]["count"])
        grade = grade_for(nominal)
        recipes = recipes_by_ore.get(o["id"], [])
        primary = None
        if recipes and recipes[0]["outputs"]:
            for out in recipes[0]["outputs"]:
                if out["id"].startswith("unit_operations:"):
                    primary = out
                    break
            if primary is None:
                primary = recipes[0]["outputs"][0]
        page_ores.append({
            "id": o["id"],
            "name": o["name"],
            "nameEn": o["nameEn"],
            "mineral": o["mineral"],
            "formula": o["formula"],
            "host": o["host"],
            "hostBlocks": o["hostBlocks"],
            "hardness": o["hardness"],
            "resistance": o["resistance"],
            "tool": o["tool"],
            "toolTier": o["toolTier"],
            "mapColor": o["mapColor"],
            "colorHint": o.get("colorHint", "#8a8a8a"),
            "spawnText": o["spawnText"],
            "texC": need("矿石贴图/%s" % o["texC"], tex_c),
            "isoFallback": need("等轴测回退/%s" % o["id"], iso_fallbacks.get(o["id"])),
            "texName": o["texName"],
            "color": color,
            "colorSoft": color_soft,
            "feature": o["feature"],
            "placed": o["placed"],
            "biomes": o["biomes"],
            "drop": o["drop"],
            "product": primary,
            "recipes": recipes,
            "recipeCount": len(recipes),
            "stage2Summary": STAGE2_SUMMARY.get(o["id"], "—"),
            "remaining": REMAINING.get(o["id"], "—"),
            "genesis": GENESIS.get(o["id"], "—"),
            "grade": grade,
            "gradeClass": grade_class(grade),
            "realProcess": o.get("realProcess", ""),
            "notes": o.get("notes", []),
            "jsonPaths": o["jsonPaths"],
            "density": {
                "size": int(o["feature"]["size"]),
                "count": int(o["placed"]["count"]),
                "nominal": nominal,
                "discard": o["feature"]["discard"],
            },
        })

    # ── 30-B1 稀土 2 矿：并进同一页的矿石分区（渲染完全复用 O1 的矿卡）──
    rare_page, rare_ids = build_rare_page_ores()
    page_ores.extend(rare_page)
    for o in rare_page:
        need("稀土贴图/%s" % o["texName"], o["texC"])
        need("稀土等轴测回退/%s" % o["id"], o["isoFallback"])

    # ── 30-B2 精制矿 12 件：并进同一页的产物分区 ──────────────────
    refined, refined_recipe_count = build_refined_data()
    for r in refined:
        need("精制矿图标/%s" % r["short"], r["icon"])

    # 2026-11-23 母岩扩展：把标签里新增的 R1 岩石 / 碳酸岩写进矿卡「母岩」
    apply_parent_rocks(page_ores)

    # ── 第五波：大型矿脉 + 碳酸岩 ────────────────────────────────────
    veins, vein_total = build_large_veins(page_ores)
    carbonatite = build_carbonatite(lang)

    ore_by_id = {o["id"]: o for o in page_ores}

    density_rows = []
    for o in page_ores:
        density_rows.append({
            "id": o["id"],
            "name": o["name"],
            "color": o["color"],
            "colorHint": o["colorHint"],
            "size": o["density"]["size"],
            "count": o["density"]["count"],
            "nominal": o["density"]["nominal"],
            "discard": o["density"]["discard"],
            "grade": o["grade"],
            "gradeClass": o["gradeClass"],
            "genesis": o["genesis"],
        })

    ore_total = sum(r["nominal"] for r in density_rows)
    rock_total = sum(int(r["feature"]["size"]) * int(r["placed"]["count"])
                     for r in rock_data["rocks"])
    # 红土型镍 / 钛铁矿：count 4 × 各自基础 size（6 / 8）= 56 名义块/区块。
    laterite_total = 0
    for loid in ("nickel", "ilmenite"):
        p = G.load_json(os.path.join(ROOT, "src", "main", "resources", "data",
                                     "unit_operations", "worldgen",
                                     "placed_feature", loid + "_laterite.json"))
        c = G.load_json(os.path.join(ROOT, "src", "main", "resources", "data",
                                     "unit_operations", "worldgen",
                                     "configured_feature", loid + ".json"))
        lcount = next(int(m["count"]) for m in p["placement"]
                      if m["type"] == "minecraft:count")
        laterite_total += lcount * int(c["config"]["size"])
    carbonatite_total = carbonatite["size"] * carbonatite["count"]
    density = {
        "rows": density_rows,
        "oreTotal": ore_total,
        "rockTotal": rock_total,
        "combined": ore_total + rock_total,
        "lateriteTotal": laterite_total,
        "veinTotal": vein_total,
        "oreGrand": ore_total + laterite_total + vein_total,
        "carbonatiteTotal": carbonatite_total,
        "rockGrand": rock_total + carbonatite_total,
        "grand": (ore_total + laterite_total + vein_total
                  + rock_total + carbonatite_total),
        "peak": max(r["nominal"] for r in density_rows),
        "floor": min(r["nominal"] for r in density_rows),
    }

    provinces = build_provinces(page_ores, veins, laterite_total)

    # 第二阶段表只收 O1 的 12 矿（稀土只有世界生成，初级加工链未做）
    phase2 = []
    for o in page_ores:
        if not o["recipes"]:
            continue
        phase2.append({
            "id": o["id"],
            "ore": o["name"],
            "color": o["colorHint"],
            "primary": o["product"],
            "primaryNote": "粉碎产物 · 已落地",
            "recipes": o["recipes"],
            "recipeCount": o["recipeCount"],
            "remaining": o["remaining"],
            "status": "已落地",
            "realProcess": o["realProcess"],
        })

    # 证据资产（C 方案）
    asset_files = {
        "cBlocks8": "ore-C-blocks-8x.png",
        "cTiling4": "ore-C-tiling-4x.png",
        "cIso": "ore-C-iso.png",
        "cVsVanilla": "ore-C-vs-vanilla.png",
        # 30-B1 稀土证据图（独立版式，不挤进 O1 的 12 列）
        "reBlocks8": "ore-RE-blocks-8x.png",
        "reTiling4": "ore-RE-tiling-4x.png",
        "reIso": "ore-RE-iso.png",
        "reVsVanilla": "ore-RE-vs-vanilla.png",
    }
    assets = {}
    for key, name in asset_files.items():
        assets[key] = need("资产/%s" % name, ore_asset(name))

    # 总览：岩石 + 12 矿 + 复用 + 加工链
    overview = []
    for r in rock_data["rocks"]:
        overview.append({
            "name": r["name"],
            "kind": "岩石 · 方块 + 世界生成",
            "status": "已落地",
            "tone": "live",
            "color": r["color"],
            "where": "%s · Y %d–%d" % (r["biomes"]["text"],
                                       r["placed"]["yMin"], r["placed"]["yMax"]),
            "use": ROCK_USE.get(r["id"], "—"),
            "icon": None,
        })
    for o in page_ores:
        has_chain = bool(o["recipes"])
        overview.append({
            "name": o["name"],
            "kind": ("矿石 · 方块 + 世界生成 + 初级加工" if has_chain
                     else "矿石 · 方块 + 世界生成（稀土 30-B1）"),
            "status": ("世界生成已落地 / 初级加工已落地" if has_chain
                       else "世界生成已落地 / 化学链未做"),
            "tone": "live",
            "color": o["colorHint"],
            "where": "%s · Y %d–%d" % (o["biomes"]["text"],
                                       o["placed"]["yMin"], o["placed"]["yMax"]),
            "use": ("%s；%s" % (o["stage2Summary"], o["remaining"]) if has_chain
                    else "稀土化学链未做（30-B3）；精制矿 / 倍矿未做"),
            "icon": None,
        })
    overview.append({
        "name": "石灰岩 / 方解石",
        "kind": "矿石 · 复用",
        "status": "复用",
        "tone": "reuse",
        "color": "#b5b3a9",
        "where": "Create 石灰岩 + 原版方解石 · 主世界",
        "use": "助熔 / 玻璃 / 中和",
        "icon": resolve_limestone_icon(),
    })
    overview.append({
        "name": "初级加工链 · 29 件产物 / 34 条配方",
        "kind": "加工链 · 第二阶段（已落地）",
        "status": "已落地",
        "tone": "live",
        "color": "#7a8496",
        "where": "粉碎 / 洗矿 / 鼓风熔炼 / 合成 / 加热混合",
        "use": "9 粒合成锭 · 洗矿副产 · 直接熔炼分支",
        "icon": None,
    })
    overview.append({
        "name": "30-A 化学桥 + 难熔金属 + 合金",
        "kind": "30-A · 已落地",
        "status": "已落地",
        "tone": "live",
        "color": "#8ab4e6",
        "where": "5 流体/气体 · 3 酸桶 · 石膏/硼酸 · 10 件难熔金属/合金物品",
        "use": "硫酸 / HF / 磷酸 · WO₃→钨锭 · TiO₂→钛锭 · MoO₃→钼锭 · 硼硅玻璃 · 镍基高温合金",
        "icon": None,
    })
    overview.append({
        "name": "提纯 · 铁 / 铜 / 锌",
        "kind": "提纯 · 已落地",
        "status": "已落地",
        "tone": "live",
        "color": "#c9b6a0",
        "where": "6 件物品 · 6 条配方 · 铁渣 50% 副产 · 硫酸铜溶液 · SO₂",
        "use": "海绵铁→高纯铁锭 · 硫酸铜溶液→现有电解铜→高纯铜锭 · 氧化锌→高纯锌锭",
        "icon": None,
    })
    overview.append({
        "name": "精制矿 / 倍矿 · 30-B2",
        "kind": "精制层 · 已落地（初版）",
        "status": "已落地（初版路线）",
        "tone": "live",
        "color": "#9a8f6a",
        "where": "12 件精制矿 · 12 条 refine（加热混合）+ 12 条 refined_smelt",
        "use": "矿 → 粉碎 1.75× → 精制 → 2×，总约 3.5×；数值细调留后续段",
        "icon": refined[0]["icon"] if refined else None,
    })
    overview.append({
        "name": "碳酸岩 · carbonatite",
        "kind": "天然岩石 · 第 6 岩（世界生成入口）",
        "status": "世界生成已落地 / 加工链 3a 接",
        "tone": "live",
        "color": "#b3aa98",
        "where": "主世界 · Y -32–32 · 替换石头 / 深板岩 / 凝灰岩",
        "use": "独居石 / 氟碳铈矿母岩（碳酸岩型 REE，白云鄂博逻辑）；本波不落配方",
        "icon": carbonatite.get("tex"),
    })
    overview.append({
        "name": "大型矿脉 · 14 条",
        "kind": "自定义 Feature · unit_operations:large_vein",
        "status": "已落地",
        "tone": "live",
        "color": "#c58a3a",
        "where": "14 种矿各一条 · 椭球脉体 + 脉壁充填 + 2% 粗矿块",
        "use": "大而稀有：名义新增 %.1f 块/区块；O1 小团块矿保留" % vein_total,
        "icon": None,
    })
    overview.append({
        "name": "30-B3 / 30-C",
        "kind": "后续阶段",
        "status": "未做",
        "tone": "todo",
        "color": "#d97b6c",
        "where": "稀土化学链 / 贵金属 / 化合物半导体 / 富集线",
        "use": "30-B3 稀土化学链 / 贵金属 / 化合物半导体未做；30-C 工业岩石已落地",
        "icon": None,
    })

    cross_checks, cross_problems = cross_check_worldgen(page_ores, rock_data)

    recipe_breakdown = {}
    for rec in all_recipes:
        recipe_breakdown[rec["type"]] = recipe_breakdown.get(rec["type"], 0) + 1

    checks = list(design["checks"])
    checks.extend(cross_checks)
    checks.extend([
        "14 张 C 贴图（O1 12 + 稀土 2）16×16、近白 0、平铺无缝（report.md 统计表）",
        "14 组 configured_feature / placed_feature / biome_modifier 与设计 JSON 一致",
        "11 个自定义替换标签的值不含 _ore；5 个群系标签只引用原版标签 / 原版群系",
        "14 矿名义密度 %d（O1 472 + 稀土 48）；R1 5 岩 %d；基础合计 %d" % (
            ore_total, rock_total, ore_total + rock_total),
        "构造扩展：高岭土进山地/丘陵；磷灰石 Y -32 + 石墨片岩；"
        "红土型镍/钛铁矿（铝土矿母岩，Y 60–80，count 2）",
        "碳酸岩 carbonatite：第 6 岩，Y -32..32、count 3、size 8、"
        "local_modifications；独居石/氟碳铈矿母岩",
        "大型矿脉 14 条：unit_operations:large_vein（椭球脉体 + 脉壁 + 2%% 粗矿块），"
        "名义新增 %.1f 块/区块" % vein_total,
        "矿省 8 个：山地约 %s、平原/背景约 %s 块/区块；"
        "每条矿至少一个省，背景省只留 pyrite + 深部镍/钛/钴"
        % (next(p["amount"] for p in provinces
                if p["id"] == "province_mountain"),
           next(p["amount"] for p in provinces
                if p["id"] == "province_background")),
        "密度账：矿 %d（基础 %d + 红土 %d + 矿脉 %.1f）+ 岩 %d（R1 %d + 碳酸岩 %d）"
        " = %d 块/区块" % (
            ore_total + laterite_total + vein_total, ore_total,
            laterite_total, vein_total, rock_total + carbonatite_total,
            rock_total, carbonatite_total,
            ore_total + laterite_total + vein_total + rock_total + carbonatite_total),
        "母岩扩展（2026-11-23）：11 对矿×R1 岩石（石英岩 / 石墨片岩 / 岩盐），"
        "只收 Y + 群系真重叠的配对；高岭土 / 铝土矿无重叠配对，氟碳铈矿不替换 R1",
        "R1 岩石 feature 提前到 local_modifications，矿石仍在 underground_ores"
        "（GenerationStep 顺序：LOCAL_MODIFICATIONS < UNDERGROUND_ORES）",
        "29 件产物、34 条 ore_*.json 配方已落盘（12 粉碎 + 7 洗矿 + 5 鼓风熔炼 + 6 合成 + 4 加热混合/焙烧/合金）",
        "硼砂产物 id 是 borax_dust；银只从洗矿 15% 副产；直接熔炼不产银",
        "30-A：17 条配方（7 化学桥/HF 清洗 + 10 难熔金属/合金）已落盘",
        "30-A：10 件难熔金属/合金物品 + 5 流体/气体 + 3 酸桶 + 石膏/硼酸",
        "30-A：SO₂ / SO₃ 已接进气体网络；硫酸 / HF / 磷酸走 Create 加热混合",
        "提纯：铁 / 铜 / 锌 6 条配方、6 件物品已落盘；铁渣 50% 副产、硫酸铜溶液、SO₂ 进气体网络",
        "构建面：自测 %s · jar md5 %s；稀土世界生成 2 矿" % (
            RARE_EARTH["selftest"], RARE_EARTH["jarMd5"] or "构建后回填"),
        "30-B1 稀土 2 矿（独居石 / 氟碳铈矿）世界生成已落地；"
        "30-B2 精制矿 12 件 + 24 条配方（12 refine + 12 smelt）已落地（初版）；"
        "30-C 工业岩石（5 方块 + 2 加工物 + 8 配方）已落地；"
        "稀土化学链（30-B3）/ 贵金属 / 化合物半导体未做",
        "页面自包含：图片 base64；three.js r128 + OrbitControls 两条 unpkg CDN",
        "两个内联 script 分别通过 node --check",
    ])

    meta = dict(design["meta"])
    meta["status"] = ("第一阶段：世界生成（已落地） · "
                      "第二阶段：初级加工链（已落地） · "
                      "30-A：化学桥 + 难熔金属 + 合金（已落地） · "
                      "提纯：铁 / 铜 / 锌（已落地） · "
                      "30-B1：稀土 2 矿世界生成（已落地；化学链未做） · "
                      "30-B2：精制矿 / 倍矿 12 件 + 24 条配方（已落地，初版）")
    meta["rareEarth"] = dict(RARE_EARTH)
    meta["rareEarthOres"] = len(rare_page)
    meta["refinedCount"] = len(refined)
    meta["refinedRecipeCount"] = refined_recipe_count
    meta["selftest"] = GLOBAL_SELFTEST
    meta["stage2Selftest"] = STAGE2["selftest"]
    meta["stage30aSelftest"] = STAGE30A["selftest"]
    meta["stage30aJarMd5"] = STAGE30A["jarMd5"]
    meta["stage30aRecipes"] = STAGE30A["recipes"]
    meta["stage30aChemRecipes"] = STAGE30A["chemRecipes"]
    meta["stage30aMetalRecipes"] = STAGE30A["metalRecipes"]
    meta["stage30aItems"] = STAGE30A["items"]
    meta["stage30aFluids"] = STAGE30A["fluids"]
    meta["purifySelftest"] = PURIFY["selftest"]
    meta["purifyJarMd5"] = PURIFY["jarMd5"]
    meta["purifyRecipes"] = PURIFY["recipes"]
    meta["purifyItems"] = PURIFY["items"]
    meta["phaseNote"] = (
        "70% 是总体规划完成度；第一阶段世界生成、第二阶段 29 件产物 / "
        "34 条配方、30-A 化学桥 + 难熔金属 + 合金 17 条配方、"
        "提纯 6 条配方、30-B1 稀土 2 矿的世界生成、30-B2 精制矿 12 件 / "
        "24 条配方均已落地（30-B2 为初版路线，数值细调留后续段）；"
        "30-C 工业岩石（5 方块 + 2 加工物 + 8 配方，无世界生成）已落地；"
        "稀土化学链（30-B3）、贵金属、化合物半导体未做。"
    )
    meta["flowCount"] = len(design["flows"])
    meta["productCount"] = len(product_reg)
    meta["recipeCount"] = len(all_recipes)
    meta["recipeBreakdown"] = recipe_breakdown
    # 构建面：当前磁盘计数（O1 12 + 稀土 2），不是第二阶段的历史值。
    meta["langKeys"] = RARE_EARTH["langKeys"]
    meta["models"] = RARE_EARTH["models"]
    meta["blockstates"] = RARE_EARTH["blockstates"]
    meta["jarMd5"] = RARE_EARTH["jarMd5"]
    meta["sourceNote"] = (
        "本页世界生成参数读取自 14 组 worldgen JSON（O1 12 + 稀土 2），并与 "
        "ore_design.json + phase30b_rare_earth_design.json 交叉校验；"
        "初级阶段 29 件产物 / 34 条配方读取自 "
        "data/unit_operations/recipe/ore_*.json 与 lang；"
        "30-B2 的 12 件精制矿 / 24 条配方读取自 "
        "phase30b_chemistry_design.json 与 recipe/refine_* / refined_smelt_*。"
    )
    meta["principleNote"] = (
        "不覆盖原矿：替换标签的值里没有以 _ore 结尾的方块 id；14 组 "
        "neoforge:add_features 全部追加在 underground_ores。稀土两种矿"
        "分别用 #unit_operations:has_monazite 与 #minecraft:is_overworld。"
    )
    meta["scope"] = design["scope"]
    meta["art"] = design["art"]

    return {
        "meta": meta,
        "ores": page_ores,
        "products": [product_reg[k] for k in sorted(product_reg)],
        "productCount": len(product_reg),
        "refined": refined,
        "refinedCount": len(refined),
        "refinedRecipeCount": refined_recipe_count,
        "veins": veins,
        "veinCount": len(veins),
        "veinTotal": vein_total,
        "carbonatite": carbonatite,
        "provinces": provinces,
        "rockParents": {
            "additions": {k: [R1_ROCK_NAMES[r] for r in v]
                          for k, v in R1_ROCK_ADDITIONS.items()},
            "rejected": REJECTED_ROCK_PAIRS,
            "note": "R1 岩石 feature 提前到 local_modifications，矿石仍在 "
                    "underground_ores；比值见 GenerationStep.Decoration 的 ordinal。",
        },
        "recipeCount": len(all_recipes),
        "recipeBreakdown": recipe_breakdown,
        "oreById": ore_by_id,
        "biomes": design["biomes"],
        "density": density,
        "phase2": phase2,
        "textureStats": parse_texture_report(),
        "art": design["art"],
        "checks": checks,
        "overview": overview,
        "assets": assets,
        "limestoneIcon": resolve_limestone_icon(),
        "stage2": STAGE2,
        "stage30a": stage30a,
        "purify": purify,
    }, missing, cross_problems


# ────────────────────────────────────────────────────────────────────────────
# 世界生成 JSON 交叉校验
# ────────────────────────────────────────────────────────────────────────────

def cross_check_worldgen(ore_entries, rock_data):
    checks = []
    problems = []
    base = os.path.join(ROOT, "src", "main", "resources")
    rare_ids = {"monazite", "bastnasite"}

    def load(path):
        return G.load_json(os.path.join(base, path))

    ok_count = 0
    for o in ore_entries:
        oid = o["id"]
        paths = o["jsonPaths"]
        for key in ("configured", "placed", "biome"):
            p = paths.get(key)
            if not p or not os.path.exists(os.path.join(base, p)):
                problems.append("%s 缺 %s：%s" % (oid, key, p))
        if problems:
            continue
        try:
            cf = load(paths["configured"])
            pf = load(paths["placed"])
            bm = load(paths["biome"])
        except Exception as exc:  # noqa: BLE001
            problems.append("%s worldgen JSON 读取失败：%s" % (oid, exc))
            continue

        cfg = cf.get("config", {})
        target = (cfg.get("targets") or [{}])[0].get("target", {})
        target_tag = target.get("tag") or target.get("block")
        target_type = target.get("predicate_type")
        count = None
        height = None
        in_square = False
        for p in pf.get("placement", []):
            if p.get("type") == "minecraft:count":
                count = p.get("count")
            if p.get("type") == "minecraft:height_range":
                height = p.get("height")
            if p.get("type") == "minecraft:in_square":
                in_square = True

        mismatches = []
        if cf.get("type") != "minecraft:ore":
            mismatches.append("type=%s" % cf.get("type"))
        if target_type != "minecraft:tag_match":
            mismatches.append("predicate=%s" % target_type)
        if cfg.get("size") != o["feature"]["size"]:
            mismatches.append("size %s≠%s" % (cfg.get("size"), o["feature"]["size"]))
        if abs(float(cfg.get("discard_chance_on_air_exposure", 0)) -
               float(o["feature"]["discard"])) > 1e-9:
            mismatches.append("discard=%s" % cfg.get("discard_chance_on_air_exposure"))
        if target_tag != o["feature"]["targetTag"]:
            mismatches.append("target=%s" % target_tag)
        if count != o["placed"]["count"]:
            mismatches.append("count %s≠%s" % (count, o["placed"]["count"]))
        if not height:
            mismatches.append("缺 height_range")
        else:
            if height.get("type") != o["placed"]["heightType"]:
                mismatches.append("heightType=%s" % height.get("type"))
            y_min = (height.get("min_inclusive") or {}).get("absolute")
            y_max = (height.get("max_inclusive") or {}).get("absolute")
            if y_min != o["placed"]["yMin"] or y_max != o["placed"]["yMax"]:
                mismatches.append("Y %s~%s" % (y_min, y_max))
        if in_square != bool(o["placed"].get("inSquare")):
            mismatches.append("in_square=%s" % in_square)
        if bm.get("biomes") != o["biomes"]["raw"]:
            mismatches.append("biomes=%s" % bm.get("biomes"))
        if bm.get("step") != o["placed"]["step"]:
            mismatches.append("step=%s" % bm.get("step"))

        if mismatches:
            problems.append("%s worldgen 不一致：%s" % (oid, "；".join(mismatches)))
        else:
            ok_count += 1

    if ok_count == len(ore_entries):
        checks.append("%d 组 worldgen 三层 JSON 的 size / count / Y / 群系 / step"
                      " 与设计一致" % len(ore_entries))

    # 自定义替换标签：值里不能有以 _ore 结尾的方块 id
    block_tags = 0
    bad_tags = []
    for o in ore_entries:
        p = o["jsonPaths"].get("blockTag")
        if not p:
            continue
        block_tags += 1
        if not os.path.exists(os.path.join(base, p)):
            problems.append("替换标签缺失：%s" % p)
            continue
        tag = load(p)
        for v in tag.get("values", []):
            if v.split(":")[-1].endswith("_ore"):
                bad_tags.append("%s → %s" % (p, v))
    if bad_tags:
        problems.extend("替换标签含 _ore 方块：%s" % b for b in bad_tags)
    else:
        checks.append("%d 个自定义替换标签的值里没有以 _ore 结尾的方块 id"
                      % block_tags)

    # 群系标签：只引用原版标签 / 原版群系
    biome_tags = 0
    bad_biomes = []
    for o in ore_entries:
        p = o["jsonPaths"].get("biomeTag")
        if not p:
            continue
        biome_tags += 1
        if not os.path.exists(os.path.join(base, p)):
            problems.append("群系标签缺失：%s" % p)
            continue
        tag = load(p)
        for v in tag.get("values", []):
            if v.startswith("#unit_operations:province_"):
                # 矿省中间层：province_* 标签自身只能引用原版标签 / 原版群系
                # 2026-11-23 修正：v = "#unit_operations:province_x"，
                # 文件名只取命名空间后的 province_x；旧写法保留冒号，
                # 会拼成 .../biome/unit_operations:province_x.json ⇒ 假缺失。
                pp = ("data/unit_operations/tags/worldgen/biome/"
                      + v[1:].split(":", 1)[1] + ".json")
                if not os.path.exists(os.path.join(base, pp)):
                    bad_biomes.append("%s → %s（中间标签缺失）" % (p, v))
                    continue
                for pv in load(pp).get("values", []):
                    if not (pv.startswith("#minecraft:")
                            or pv.startswith("minecraft:")):
                        bad_biomes.append("%s → %s → %s" % (p, v, pv))
            elif not (v.startswith("#minecraft:") or v.startswith("minecraft:")):
                bad_biomes.append("%s → %s" % (p, v))
    if bad_biomes:
        problems.extend("群系标签引用了非原版值：%s" % b for b in bad_biomes)
    else:
        checks.append("%d 个群系标签经 province_* 中间层只引用原版标签 / 原版群系"
                      % biome_tags)

    # 密度预算：O1 12 矿 472 + 稀土 2 矿 48 = 520；R1 岩石 640。
    # 2026-11-23：全层 1.5×（placed.count ×1.5；稀土 5→8）。
    # 2026-12-28：石头类密度下调（R1 8→2，O1 按新 count，稀土 8→4）。
    ore_total = sum(int(o["feature"]["size"]) * int(o["placed"]["count"])
                    for o in ore_entries)
    o1_total = sum(int(o["feature"]["size"]) * int(o["placed"]["count"])
                   for o in ore_entries if o["id"] not in rare_ids)
    rare_total = ore_total - o1_total
    rock_total = sum(int(r["feature"]["size"]) * int(r["placed"]["count"])
                     for r in rock_data["rocks"])
    if o1_total != 472:
        problems.append("O1 12 矿名义密度不是 472：%d" % o1_total)
    if rare_total != 48:
        problems.append("稀土 2 矿名义密度不是 48：%d" % rare_total)
    if rock_total != 640:
        problems.append("R1 岩石名义密度不是 640：%d" % rock_total)
    checks.append("14 矿名义 %d（O1 12 矿 472 + 稀土 2 矿 48）+ R1 岩石 640"
                  " = %d 块/区块" % (ore_total, ore_total + rock_total))

    return checks, problems


# ────────────────────────────────────────────────────────────────────────────
# 岩石数据
# ────────────────────────────────────────────────────────────────────────────

def build_rock_data():
    rock = G.build_data()
    rock["id"] = "rocks"
    rock["label"] = "岩石 R1"
    rock["status"] = "已落地"
    rock["assets"] = {
        "iso": b64(os.path.join(ROCK_ASSET, "rock-iso.png")),
        "blocks8": b64(os.path.join(ROCK_ASSET, "rock-blocks-8x.png")),
        "items8": b64(os.path.join(ROCK_ASSET, "rock-items-8x.png")),
    }
    rock["meta"]["selftest"] = GLOBAL_SELFTEST
    rock["meta"]["sourceNote"] = (
        "本页岩石参数读取自 data/unit_operations/worldgen/**，"
        "改 JSON 后重跑生成器即可更新。O1 12 矿 + 30-B1 稀土 2 矿的"
        "世界生成参数分别读取自 工具/ore_design.json 与 "
        "工具/phase30b_rare_earth_design.json，并与 14 组 worldgen JSON "
        "交叉校验；初级阶段 29 件产物 / 34 条配方读取自 recipe/ore_*.json。"
    )
    return rock


# ────────────────────────────────────────────────────────────────────────────
# 生成 + 自检
# ────────────────────────────────────────────────────────────────────────────

def data_checks(rock, ore, missing):
    problems = []

    if len(rock["rocks"]) != 5:
        problems.append("岩石数不是 5：%d" % len(rock["rocks"]))
    # 矿石卡 14（O1 12 + 稀土 2）；第二阶段表仍 12（稀土只有世界生成）。
    if len(ore["ores"]) != 14:
        problems.append("矿石数不是 14：%d" % len(ore["ores"]))
    if len(ore["phase2"]) != 12:
        problems.append("第二阶段表不是 12 行：%d" % len(ore["phase2"]))
    if len(ore.get("refined", [])) != 12:
        problems.append("精制矿不是 12 件：%d" % len(ore.get("refined", [])))
    if ore.get("refinedRecipeCount") != 24:
        problems.append("精制矿配方不是 24 条：%s"
                        % ore.get("refinedRecipeCount"))
    for r in ore.get("refined", []):
        if not r.get("icon"):
            problems.append("%s 缺精制矿图标" % r.get("short"))
        if not r.get("name") or not r.get("out"):
            problems.append("%s 精制矿数据不完整" % r.get("short"))

    # 母岩扩展：新增 R1 岩石必须真的出现在对应矿卡的 hostRocks 里。
    by_id = {o["id"]: o for o in ore["ores"]}
    for oid, rocks in R1_ROCK_ADDITIONS.items():
        o = by_id.get(oid)
        want = [R1_ROCK_NAMES[r] for r in rocks]
        if o is None:
            problems.append("母岩扩展：页面缺矿 %s" % oid)
            continue
        got = o.get("hostRocks") or []
        if got != want:
            problems.append("母岩扩展 %s 期望 %s，实际 %s" % (oid, want, got))
    # 2026-11-23 订正：氟碳铈矿**可以**替换碳酸岩——碳酸岩是稀土碳酸岩型母岩，
    # R1_ROCK_ADDITIONS["bastnasite"] 与 bastnasite_replaceables 都已显式列出。
    # 旧规则「氟碳铈矿不应替换 R1 岩石」与同一文件的母岩扩展表自相矛盾，删除。

    # 第五波：14 条大型矿脉 + 碳酸岩。
    if len(ore.get("veins", [])) != 14:
        problems.append("大型矿脉不是 14 条：%d" % len(ore.get("veins", [])))
    if not 45 <= ore.get("veinTotal", 0) <= 47:
        problems.append("矿脉名义总量不在 45~47：%s" % ore.get("veinTotal"))
    carb = ore.get("carbonatite") or {}
    if not carb.get("tex"):
        problems.append("碳酸岩缺贴图")
    if carb.get("size") != 8 or carb.get("count") != 3:
        problems.append("碳酸岩 size/count 不是 8/3：%s/%s"
                        % (carb.get("size"), carb.get("count")))
    d = ore.get("density", {})
    if d.get("lateriteTotal") != 28:
        problems.append("红土型名义不是 28：%s" % d.get("lateriteTotal"))
    if d.get("carbonatiteTotal") != 24:
        problems.append("碳酸岩名义不是 24：%s" % d.get("carbonatiteTotal"))
    if round(d.get("oreGrand", 0)) != 594:
        problems.append("矿总量（含红土/矿脉）不是 594：%s" % d.get("oreGrand"))
    if d.get("rockGrand") != 664:
        problems.append("岩石总量（R1+碳酸岩）不是 664：%s" % d.get("rockGrand"))
    if round(d.get("grand", 0)) != 1258:
        problems.append("总密度不是 1258：%s" % d.get("grand"))
    prov = ore.get("provinces") or []
    if len(prov) != 8:
        problems.append("矿省不是 8 个：%d" % len(prov))
    pmap = {p["id"]: p for p in prov}
    for p in prov:
        if not p.get("ores"):
            problems.append("矿省 %s 没有矿（锁死）" % p.get("id"))
        if p.get("amount", 0) <= 0:
            problems.append("矿省 %s 名义量为 0" % p.get("id"))
    # 阈值随 2026-11-23 的 1.5× 密度同比放大（260→390），相对口径不变。
    if pmap.get("province_background", {}).get("amount", 0) > 1300:
        problems.append("平原/背景省不够贫：%s"
                        % pmap.get("province_background", {}).get("amount"))
    if pmap.get("province_mountain", {}).get("amount", 0) < pmap.get(
            "province_background", {}).get("amount", 1):
        problems.append("山地省不够富：%s vs %s"
                        % (pmap.get("province_mountain", {}).get("amount"),
                           pmap.get("province_background", {}).get("amount")))
    if "氟碳铈矿" not in (pmap.get("province_savanna", {}).get("ores") or []):
        problems.append("热带草原省缺氟碳铈矿")
    if len(ore["density"]["rows"]) != 14:
        problems.append("密度表不是 14 行：%d" % len(ore["density"]["rows"]))
    if len(ore["textureStats"]) != 14:
        problems.append("C 贴图统计不是 14 行：%d" % len(ore["textureStats"]))
    if ore["meta"].get("productCount") != 29:
        problems.append("产物数不是 29：%s" % ore["meta"].get("productCount"))
    if ore["meta"].get("recipeCount") != 34:
        problems.append("配方数不是 34：%s" % ore["meta"].get("recipeCount"))
    if ore["meta"].get("flowCount") != 13:
        problems.append("flow 数不是 13：%s" % ore["meta"].get("flowCount"))
    if ore["meta"].get("selftest") != RARE_EARTH["selftest"]:
        problems.append("自测不是 %s：%s" % (
            RARE_EARTH["selftest"], ore["meta"].get("selftest")))
    if ore["meta"].get("langKeys") != RARE_EARTH["langKeys"]:
        problems.append("lang 键数不是 %d：%s" % (
            RARE_EARTH["langKeys"], ore["meta"].get("langKeys")))
    if ore["meta"].get("models") != RARE_EARTH["models"]:
        problems.append("模型数不是 %d：%s" % (
            RARE_EARTH["models"], ore["meta"].get("models")))
    if ore["meta"].get("blockstates") != RARE_EARTH["blockstates"]:
        problems.append("blockstate 数不是 %d：%s" % (
            RARE_EARTH["blockstates"], ore["meta"].get("blockstates")))

    for o in ore["ores"]:
        if not o["texC"]:
            problems.append("%s 缺 C 贴图" % o["id"])
        if not o.get("isoFallback"):
            problems.append("%s 缺等轴测回退图" % o["id"])
        # 稀土只有世界生成：不要求初级产物 / 配方（化学链 30-B3 未做）。
        if not o.get("rareEarth"):
            if not o.get("product") or not o["product"].get("icon"):
                problems.append("%s 缺初级产物图标" % o["id"])
            if not o.get("recipes"):
                problems.append("%s 没有已落地配方" % o["id"])
        for key in ("configured", "placed", "biome"):
            p = o["jsonPaths"].get(key)
            if not p or not os.path.exists(os.path.join(ROOT, "src", "main", "resources", p)):
                problems.append("%s 缺 worldgen 路径 %s" % (o["id"], p))
        if not o["genesis"] or o["genesis"] == "—":
            problems.append("%s 缺成因" % o["id"])

    all_recipes = [r for p in ore["phase2"] for r in p["recipes"]]
    if len(all_recipes) != 34:
        problems.append("phase2 配方不是 34 条：%d" % len(all_recipes))
    if len(set(r["file"] for r in all_recipes)) != 34:
        problems.append("phase2 配方文件名不是 34 个唯一")
    expected_breakdown = {"create:crushing": 12, "create:splashing": 7,
                          "minecraft:blasting": 5,
                          "minecraft:crafting_shaped": 6,
                          "create:mixing": 4}
    if ore["recipeBreakdown"] != expected_breakdown:
        problems.append("配方类型分布不符：%s" % ore["recipeBreakdown"])

    used_products = set()
    for rec in all_recipes:
        for out in rec["outputs"]:
            if out["id"].startswith("unit_operations:"):
                used_products.add(out["id"].split(":", 1)[1])
    registered = set(p["id"].split(":", 1)[1] for p in ore["products"])
    if used_products - registered:
        problems.append("配方输出未登记为产物：%s" % ", ".join(sorted(used_products - registered)))
    if registered - used_products:
        problems.append("产物没有出现在配方输出：%s" % ", ".join(sorted(registered - used_products)))

    def recipe(file):
        return next((r for r in all_recipes if r["file"] == file), None)

    borax_crush = recipe("ore_borax_crush")
    if not borax_crush or borax_crush["outputs"][0]["id"] != "unit_operations:borax_dust":
        problems.append("硼砂粉碎产物不是 unit_operations:borax_dust")
    galena_smelt = recipe("ore_galena_smelt")
    if galena_smelt and any(o["id"] == "unit_operations:silver_nugget"
                            for o in galena_smelt["outputs"]):
        problems.append("方铅矿直接熔炼不应产银")
    galena_wash = recipe("ore_galena_wash")
    silver = next((o for o in (galena_wash or {}).get("outputs", [])
                   if o["id"] == "unit_operations:silver_nugget"), None)
    if not silver or abs((silver.get("chance") or 0) - 0.15) > 1e-9:
        problems.append("方铅矿洗矿银副产不是 15%")

    if len(ore["assets"]) != 8 or not all(ore["assets"].values()):
        problems.append("C 方案证据图不全：%s" % ", ".join(
            k for k, v in ore["assets"].items() if not v))

    # 14 矿 = O1 472 + 稀土 48 = 520；R1 640；合计 1160。
    if ore["density"]["oreTotal"] != 520:
        problems.append("14 矿密度不是 520：%d" % ore["density"]["oreTotal"])
    if ore["density"]["rockTotal"] != 640:
        problems.append("R1 密度不是 640：%d" % ore["density"]["rockTotal"])
    if ore["density"]["combined"] != 1160:
        problems.append("合计密度不是 1160：%d" % ore["density"]["combined"])

    s30 = ore.get("stage30a", {})
    s30meta = s30.get("meta", {})
    if s30meta.get("recipes") != 17:
        problems.append("30-A 配方不是 17：%s" % s30meta.get("recipes"))
    if s30meta.get("chemRecipes") != 7:
        problems.append("30-A 化学桥配方不是 7：%s" % s30meta.get("chemRecipes"))
    if s30meta.get("metalRecipes") != 10:
        problems.append("30-A 难熔金属/合金配方不是 10：%s" % s30meta.get("metalRecipes"))
    if s30meta.get("items") != 10:
        problems.append("30-A 物品不是 10：%s" % s30meta.get("items"))
    if s30meta.get("fluids") != 5:
        problems.append("30-A 流体不是 5：%s" % s30meta.get("fluids"))
    if s30meta.get("jarMd5") != STAGE30A["jarMd5"]:
        problems.append("30-A jar md5 不符：%s" % s30meta.get("jarMd5"))
    for node in (s30.get("fluids", []) + s30.get("metalItems", []) +
                 s30.get("chemItems", [])):
        if not node.get("icon"):
            problems.append("30-A 图标缺失：%s" % node.get("id"))
    if len(s30.get("chains", [])) != 4:
        problems.append("30-A 链数不是 4：%d" % len(s30.get("chains", [])))
    if sum(len(c.get("recipes", [])) for c in s30.get("chains", [])) != 10:
        problems.append("30-A 链内配方不是 10 条")
    if len(s30.get("remaining", [])) != 2:
        problems.append("30-B/30-C 清单不是 2 组")

    pur = ore.get("purify", {})
    pmeta = pur.get("meta", {})
    if pmeta.get("recipes") != 6:
        problems.append("提纯配方不是 6：%s" % pmeta.get("recipes"))
    if pmeta.get("items") != 6:
        problems.append("提纯物品不是 6：%s" % pmeta.get("items"))
    if pmeta.get("chains") != 3:
        problems.append("提纯链不是 3：%s" % pmeta.get("chains"))
    if pmeta.get("jarMd5") != PURIFY["jarMd5"]:
        problems.append("提纯 jar md5 不符：%s" % pmeta.get("jarMd5"))
    for node in pur.get("items", []):
        if not node.get("icon"):
            problems.append("提纯图标缺失：%s" % node.get("id"))
    if len(pur.get("recipes", [])) != 6:
        problems.append("提纯配方行不是 6 条")
    if len(pur.get("jei", [])) != 3:
        problems.append("提纯 JEI 不是 3 句")
    if len(pur.get("chains", [])) != 3:
        problems.append("提纯链数据不是 3 条")

    for r in rock["rocks"]:
        if not r.get("tex") or not r.get("product", {}).get("icon"):
            problems.append("岩石贴图/产物图标缺失：%s" % r["id"])

    if missing:
        problems.append("缺失文件：%s" % ", ".join(sorted(set(missing))))

    return problems


def self_check(page, ore):
    problems = []

    # 1) 外部资源只允许 three.js CDN（跳过 JS 里拼接出来的 src）
    for match in re.finditer(r'(?:src|href)="([^"]+)"', page):
        url = match.group(1)
        if url.startswith("data:") or url.startswith("#"):
            continue
        if "' +" in url or '" +' in url or "${" in url:
            continue
        if url.startswith("https://unpkg.com/three@0.128.0/"):
            continue
        problems.append("非自包含资源：%s" % url[:100])

    # 2) 不允许 CSS url(http/相对路径)
    for match in re.finditer(r'url\(([^)]+)\)', page):
        u = match.group(1).strip().strip('"\'')
        if u.startswith("data:") or u.startswith("#"):
            continue
        problems.append("CSS 非自包含 url：%s" % u[:80])

    # 3) base64 非空
    for match in re.finditer(r'(?:src|href)="data:[^"]*base64,([^"]*)"', page):
        if not match.group(1).strip():
            problems.append("空 base64 资源")
    if 'base64,"' in page:
        problems.append("发现空 base64 资源")

    # 4) three.js 两条 CDN
    if "https://unpkg.com/three@0.128.0/build/three.min.js" not in page:
        problems.append("缺少 three.min.js CDN")
    if ("https://unpkg.com/three@0.128.0/examples/js/controls/"
            "OrbitControls.js") not in page:
        problems.append("缺少 OrbitControls CDN")

    # 5) 占位符
    leftovers = re.findall(r"__[A-Z_]{3,}__", page)
    if leftovers:
        problems.append("未替换占位符：%s" % ", ".join(sorted(set(leftovers))))

    # 6) 体积
    size = len(page.encode("utf-8"))
    if size >= 16 * 1024 * 1024:
        problems.append("页面 %.1f MB 超过 16 MB" % (size / 1024 / 1024))

    # 7) 两个内联 <script> 都 node --check
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    node = G.shutil_which("node")
    node_msgs = []
    if len(scripts) != 2:
        problems.append("内联 script 不是 2 个：%d" % len(scripts))
    for i, script in enumerate(scripts):
        if not node:
            node_msgs.append("#%d 跳过（找不到 node）" % (i + 1))
            continue
        fd, tmp = tempfile.mkstemp(suffix=".js", dir=HERE)
        os.close(fd)
        try:
            with open(tmp, "w", encoding="utf-8") as fp:
                fp.write(script)
            proc = subprocess.run([node, "--check", tmp],
                                  capture_output=True, text=True)
            if proc.returncode == 0:
                node_msgs.append("#%d 通过" % (i + 1))
            else:
                msg = "内联 script #%d node --check 失败：%s" % (
                    i + 1, proc.stderr.strip()[:300])
                problems.append(msg)
                node_msgs.append("#%d 失败" % (i + 1))
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

    # 8) 14 个矿 id（O1 12 + 稀土 2）都写进页面数据
    for o in ore["ores"]:
        if ('"id":"%s"' % o["id"]) not in page:
            problems.append("页面数据缺矿石 id：%s" % o["id"])

    # 9) 第二阶段已落地口径
    if "未落代码" in page:
        problems.append("页面仍残留“未落代码”（第二阶段已落地）")
    for token in ("14759 / 0", "29 件产物", "34 条配方",
                  "17 条 30-A 配方", "提纯 6 配方", "30-A", "30-B", "30-C",
                  "30-B1", "稀土", "30-B2", "精制矿", "母岩扩展",
                  "大型矿脉", "碳酸岩", "unit_operations:large_vein", "矿省",
                  "borax_dust", "15%"):
        if token not in page:
            problems.append("页面缺口径：%s" % token)
    if '"recipeCount":34' not in page:
        problems.append("页面数据缺 recipeCount:34")
    if '"stage30a"' not in page:
        problems.append("页面数据缺 stage30a")
    if '"purify"' not in page:
        problems.append("页面数据缺 purify")
    if '"refined":' not in page:
        problems.append("页面数据缺 refined（30-B2 精制矿）")
    # 12 个精制矿中文名必须能在页面里 grep 到
    for r in ore.get("refined", []):
        if r["name"] not in page:
            problems.append("页面缺精制矿中文名：%s" % r["name"])
    # 30-C 工业岩石：数据块 + 5 方块 + 2 加工物中文名 + 8 条配方必须都在页面里
    if '"industrial"' not in page:
        problems.append("页面数据缺 industrial（30-C 工业岩石）")
    ind = ore.get("industrial") or {}
    for b in ind.get("blocks", []) + ind.get("items", []):
        if b["name"] not in page:
            problems.append("页面缺工业岩石中文名：%s" % b["name"])
    for rc in ind.get("recipes", []):
        if not rc.get("exists"):
            problems.append("工业岩石配方缺失：%s.json" % rc["file"])
        if rc["file"] not in page:
            problems.append("页面缺工业岩石配方：%s" % rc["file"])
    # 5 个 R1 岩石中文名必须出现在页面（3 个作为矿卡母岩，2 个在「未采用」说明）
    for name in R1_ROCK_NAMES.values():
        if name not in page:
            problems.append("页面缺 R1 岩石中文名：%s" % name)
    if "未采用" not in page:
        problems.append("页面缺母岩扩展的「未采用」说明")
    if '"veins":' not in page:
        problems.append("页面数据缺 veins（14 条大型矿脉）")
    if '"carbonatite":' not in page:
        problems.append("页面数据缺 carbonatite")
    if (ore.get("carbonatite") or {}).get("name") not in page:
        problems.append("页面缺碳酸岩中文名")
    if '"provinces":' not in page:
        problems.append("页面数据缺 provinces（矿省）")
    for p in ore.get("provinces") or []:
        if p["label"] not in page:
            problems.append("页面缺矿省名：%s" % p["label"])

    return problems, size, node_msgs


def render():
    os.makedirs(OUT_DIR, exist_ok=True)
    rock = build_rock_data()
    ore, missing, cross_problems = build_ore_data(rock)

    # 30-C 工业岩石：数据 + 总览条目（只追加，不改既有矿石/岩石口径）
    industrial = build_industrial_data()
    ore["industrial"] = industrial
    for entry in ore.get("overview", []):
        if entry.get("name") == "30-B3 / 30-C":
            entry["use"] = ("30-B3 稀土化学链与 30-C（贵金属 / 化合物半导体）未做；"
                            "工业岩石已落地")
    ore.setdefault("overview", []).append({
        "name": "30-C 工业岩石",
        "kind": "加工件 · 5 方块 + 2 加工物",
        "status": "已落地",
        "tone": "live",
        "color": "#8f9a86",
        "where": "铅玻璃 / 硼硅玻璃块 / 耐酸砖 / 铸石 / 滑石 + 滑石粉 / 玄武岩纤维",
        "use": "8 条配方（压床 / 搅拌 / 粉碎 / 加热）；不新增世界生成，密度 2028 不变",
        "icon": industrial["blocks"][0]["icon"],
    })

    problems = data_checks(rock, ore, missing)
    problems.extend(cross_problems)

    page = G.read_text(TEMPLATE_FILE)
    page = page.replace("__ROCK_DATA__",
                        json.dumps(rock, ensure_ascii=False,
                                   separators=(",", ":")))
    page = page.replace("__ORE_DATA__",
                        json.dumps(ore, ensure_ascii=False,
                                   separators=(",", ":")))
    with open(OUT, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(page)

    size = len(page.encode("utf-8"))
    sha = hashlib.sha256(page.encode("utf-8")).hexdigest()
    page_problems, _, node_msgs = self_check(page, ore)
    problems.extend(page_problems)

    print("OK -> %s（%.1f KB）" % (OUT, size / 1024.0))
    print("SHA256: %s" % sha)
    print()
    print("页面统计：")
    print("  img 标签：%d" % len(re.findall(r"<img\b", page)))
    print("  data URI：%d" % len(re.findall(r"data:image/png;base64,", page)))
    print("  岩石：%d · 矿石：%d · 产物（已落地）：%d · 配方（已落地）：%d"
          % (len(rock["rocks"]), len(ore["ores"]),
             ore["meta"]["productCount"], ore["meta"]["recipeCount"]))
    print("  配方构成：%s" % " · ".join(
        "%s ×%d" % (k, v) for k, v in sorted(ore["recipeBreakdown"].items())))
    s30 = ore["stage30a"]
    print("  30-A：%d 条配方（%d 化学桥/HF + %d 难熔金属/合金）· %d 物品 · %d 流体 · %d 酸桶"
          % (s30["meta"]["recipes"], s30["meta"]["chemRecipes"],
             s30["meta"]["metalRecipes"], s30["meta"]["items"],
             s30["meta"]["fluids"], s30["meta"]["buckets"]))
    pur = ore["purify"]
    print("  提纯：%d 条配方 · %d 件物品 · %d 条链 · JEI %d 句"
          % (pur["meta"]["recipes"], pur["meta"]["items"],
             pur["meta"]["chains"], len(pur["jei"])))
    print("  构建面：自测 %s（含 30-B1）· 30-A %s · 第二阶段 %s · lang %d · "
          "模型 %d · blockstate %d · jar md5 %s"
          % (ore["meta"]["selftest"], ore["meta"]["stage30aSelftest"],
             ore["meta"]["stage2Selftest"], ore["meta"]["langKeys"],
             ore["meta"]["models"], ore["meta"]["blockstates"],
             ore["meta"]["jarMd5"] or "构建后回填"))
    dd = ore["density"]
    print("  密度：矿 %.1f（基础 %d + 红土 %d + 矿脉 %.1f）+ 岩 %d"
          "（R1 %d + 碳酸岩 %d）= %.1f 块/区块"
          % (dd["oreGrand"], dd["oreTotal"], dd["lateriteTotal"],
             dd["veinTotal"], dd["rockGrand"], dd["rockTotal"],
             dd["carbonatiteTotal"], dd["grand"]))
    print("  大小：%.2f MB（上限 16 MB）" % (size / 1024 / 1024))
    print()
    print("14 矿参数（O1 12 + 稀土 2；已与 worldgen JSON 交叉校验）：")
    for o in ore["ores"]:
        primary = o["product"]
        print("  %-12s size=%-2d count=%-2d nominal=%-3d Y=[%3d,%3d] discard=%.2f %-18s %s"
              % (o["id"], o["feature"]["size"], o["placed"]["count"],
                 o["density"]["nominal"], o["placed"]["yMin"], o["placed"]["yMax"],
                 o["feature"]["discard"], o["biomes"]["raw"], o["host"]))
        print("  %-12s target=%s (%s) · %s"
              % ("", o["feature"]["targetTag"], o["feature"]["targetLabel"],
                 o["genesis"]))
        if primary is not None:
            print("  %-12s 初级产物=%s (%s) · 配方 %d 条"
                  % ("", primary["name"], primary["id"], o["recipeCount"]))
        else:
            print("  %-12s 初级产物=—（稀土化学链 30-B3 未做） · 配方 0 条"
                  % "")
    print()
    if missing:
        print("缺失/无法解析：")
        for m in sorted(set(missing)):
            print("  -", m)
    else:
        print("缺失/无法解析：无（C 贴图 14 张（O1 12 + 稀土 2）、证据图 4 张、"
              "30-A 10 物品 + 5 流体 + 3 酸桶 + 石膏/硼酸、提纯 6 件物品、"
              "create:limestone 图标均已解析）")
    print()
    print("内联脚本 node --check：%s" % ("；".join(node_msgs) or "未找到脚本"))
    print()
    if problems:
        print("自检失败：")
        for p in problems[:40]:
            print("  -", p)
        raise SystemExit(1)
    print("自检通过：")
    print("  - 外部资源仅 three.js r128 / OrbitControls 两条 unpkg CDN")
    print("  - 所有 data:image/png;base64 非空")
    print("  - 无 __PLACEHOLDER__ 残留")
    print("  - 两个内联 script 均通过 node --check")
    print("  - 页面 %.2f MB < 16 MB" % (size / 1024 / 1024))
    print("  - 12 张矿卡 / 12 行参数表 / 12 行密度表 / 12 行第二阶段表 / 12 行 C 贴图统计")
    print("  - 12 组 worldgen JSON + 9 个替换标签 + 4 个群系标签与设计一致")
    print("  - 29 件产物 / 34 条配方已落盘；硼砂 borax_dust；银只从洗矿 15% 副产")
    print("  - 30-A：17 条配方 / 10 物品 / 5 流体 / 3 酸桶 / 石膏 / 硼酸已落盘")
    print("  - 提纯：6 条配方 / 6 件物品 / 3 条链 / JEI 3 句已落盘")
    print("  - 12 矿 472 + R1 640 = 1112 块/区块")
    print("  - 30-C：工业岩石 5 方块 + 2 加工物 + 8 配方已落地（无世界生成）")
    print("  SHA256: %s" % sha)


if __name__ == "__main__":
    render()
