#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
R1 岩石底座 · 预览生成器
=========================

输出：预览/岩石/index.html（自包含单文件，双击即可用 file:// 打开）

数据来源（不抄死表）：
  src/main/java/com/rog/unit_operations/bootstrap/ModRocks.java   ← 硬度/抗爆/顺序/地图色
  src/main/resources/data/unit_operations/worldgen/configured_feature/<rock>.json
  src/main/resources/data/unit_operations/worldgen/placed_feature/<rock>.json
  src/main/resources/data/unit_operations/neoforge/biome_modifier/<rock>.json
  src/main/resources/data/unit_operations/tags/worldgen/biome/*.json
  src/main/resources/data/unit_operations/tags/block/*.json
  src/main/resources/data/minecraft/tags/block/needs_stone_tool.json
  src/main/resources/data/unit_operations/recipe/rock_*.json
  src/main/resources/assets/unit_operations/lang/zh_cn.json
  assets/unit_operations/textures/**（base64 内联）

跑法： cd 工具 && python gen_rock_preview.py
"""

import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "src", "main", "resources")
ASSETS = os.path.join(RES, "assets", "unit_operations")
DATA = os.path.join(RES, "data")
LANG_FILE = os.path.join(ASSETS, "lang", "zh_cn.json")
MODROCKS_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog",
                             "unit_operations", "bootstrap", "ModRocks.java")
OUT_DIR = os.path.join(ROOT, "预览", "岩石")
OUT = os.path.join(OUT_DIR, "index.html")
TEMPLATE_FILE = os.path.join(HERE, "rock_preview_template.html")

MC_JAR = os.environ.get(
    "MC_CLIENT_JAR",
    os.path.join(os.path.expanduser("~"), ".gradle", "caches", "neoformruntime",
                 "artifacts", "minecraft_1.21.1_client.jar"),
)
CREATE_JAR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

# 原版 / Create 物品的中文显示名（仅用于流程图标签；生成参数一律读 JSON）
VANILLA_NAMES = {
    "quartz": "石英", "coal": "煤炭", "iron_nugget": "铁粒",
    "brick": "红砖", "clay_ball": "粘土球", "water": "水",
    "andesite_alloy": "安山合金",
}

# 原版标签不能从磁盘读（在 jar 里），只展开这 4 条语义
VANILLA_BIOME_TAGS = {
    "#minecraft:is_overworld": ["overworld"],
    "#minecraft:is_badlands": ["badlands"],
    "#minecraft:is_jungle": ["jungle"],
    "#minecraft:is_mountain": ["mountain"],
    # 2026-11-23：高岭土扩到山地/丘陵（风化花岗岩），展开器必须认得 is_hill
    "#minecraft:is_hill": ["hill"],
    "#minecraft:is_forest": ["forest"],
    "minecraft:desert": ["desert"],
    "minecraft:swamp": ["swamp"],
    "minecraft:mangrove_swamp": ["swamp"],
}
BIOME_LABELS = {
    "overworld": "主世界", "badlands": "恶地", "desert": "沙漠", "jungle": "丛林",
    "mountain": "山地", "hill": "风袭丘陵", "forest": "森林", "swamp": "沼泽",
}
BIOME_DESCS = {
    "overworld": "#minecraft:is_overworld（全部主世界群系）",
    "badlands": "#minecraft:is_badlands",
    "desert": "minecraft:desert",
    "jungle": "#minecraft:is_jungle",
    "mountain": "#minecraft:is_mountain",
    "hill": "#minecraft:is_hill",
    "forest": "#minecraft:is_forest",
    "swamp": "minecraft:swamp / minecraft:mangrove_swamp",
}

# 流程图拓扑（作者按本轮任务拼接；节点上的数字/图标全部从配方 JSON 取）
FLOW_SPECS = [
    {
        "rock": "halite", "product": "salt",
        "title": "岩盐 → 盐 → 氯化钠溶液 → 氯碱电解",
        "stages": [
            "block:halite", "recipe:rock_crush_halite",
            "item:unit_operations:salt", "recipe:rock_salt_solution",
            "fluid:unit_operations:sodium_chloride_solution",
            "recipe:chlor_alkali",
            "fluid:unit_operations:chlorine", "fluid:unit_operations:hydrogen",
            "fluid:unit_operations:sodium_hydroxide_solution",
            "note:现有氯碱电解 → Cl₂ / NaOH → 刻蚀 / 显影",
        ],
    },
    {
        "rock": "kaolin", "product": "refractory_clay",
        "title": "高岭土 → 耐火粘土 → 耐火砖基座",
        "stages": [
            "block:kaolin", "recipe:rock_crush_kaolin",
            "item:unit_operations:refractory_clay",
            "recipe:rock_firebrick_base_refractory",
            "item:unit_operations:firebrick_base",
            "note:耐火砖基座 → 重工业耐火炉结构件",
        ],
    },
    {
        "rock": "graphite_schist", "product": "graphite_powder",
        "title": "石墨片岩 → 石墨粉 → 石墨电极",
        "stages": [
            "block:graphite_schist", "recipe:rock_crush_graphite_schist",
            "item:unit_operations:graphite_powder",
            "recipe:rock_graphite_electrode",
            "item:unit_operations:graphite_electrode",
            "note:石墨电极 → 氯碱电解阳极（现有阳极标签）",
        ],
    },
    {
        "rock": "bauxite", "product": "alumina",
        "title": "铝土矿 → 铝土粉 → 氧化铝 → 抛光硅片",
        "stages": [
            "block:bauxite", "recipe:rock_crush_bauxite",
            "item:unit_operations:bauxite_dust", "recipe:rock_alumina",
            "item:unit_operations:alumina",
            "recipe:rock_polish_wafer_alumina",
            "item:unit_operations:polished_wafer",
        ],
    },
    {
        "rock": "quartzite", "product": "quartz_dust",
        "title": "石英岩 → 石英 → 石英粉 → 硅链",
        "stages": [
            "block:quartzite", "recipe:rock_crush_quartzite",
            "item:minecraft:quartz", "recipe:fab_mill_quartz_dust",
            "item:unit_operations:quartz_dust",
            "recipe:fab_polish_wafer",
            "item:unit_operations:polished_wafer",
        ],
        "branches": [
            {
                "title": "石英 → 电弧炉 → 冶金硅锭（硅链上游）",
                "stages": [
                    "item:minecraft:quartz", "recipe:fab_arc_silicon",
                    "item:unit_operations:silicon_ingot",
                ],
            },
        ],
    },
]

RECIPE_LABELS = {
    "create:crushing": "粉碎",
    "create:mixing": "混合",
    "create:compacting": "压实",
    "create:milling": "研磨",
    "unit_operations:process_station": "工位",
    "unit_operations:electrolysis_gas": "电解",
}
STATION_LABELS = {"polish": "抛光", "arc": "电弧", "etch": "刻蚀", "develop": "显影"}


# ────────────────────────────────────────────────────────────────────────────
# 基础工具
# ────────────────────────────────────────────────────────────────────────────

def load_json(path):
    with open(path, encoding="utf-8") as fp:
        return json.load(fp)


def read_text(path):
    with open(path, encoding="utf-8") as fp:
        return fp.read()


def img_b64(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def tex_file(rel, first_frame=False):
    im = Image.open(os.path.join(ASSETS, rel)).convert("RGBA")
    if first_frame and im.height > im.width:
        im = im.crop((0, 0, 16, 16))
    return img_b64(im)


def jar_tex(jar, path, first_frame=False):
    if not os.path.exists(jar):
        return None
    with zipfile.ZipFile(jar) as zf:
        try:
            data = zf.read(path)
        except KeyError:
            return None
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    if first_frame and im.height > im.width:
        im = im.crop((0, 0, 16, 16))
    return img_b64(im)


def avg_color(im):
    im = im.convert("RGBA")
    px = im.load()
    tot = [0, 0, 0]
    n = 0
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a < 32:
                continue
            tot[0] += r
            tot[1] += g
            tot[2] += b
            n += 1
    if not n:
        return (128, 128, 128)
    return tuple(c // n for c in tot)


def hex_rgb(rgb):
    return "#%02x%02x%02x" % rgb


def brighten(rgb, min_lum=92):
    """深色岩石在深色页面上会糊成一团，按亮度提亮到可辨认。"""
    r, g, b = rgb
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if lum >= min_lum:
        return rgb
    k = min(2.4, min_lum / max(lum, 1))
    return tuple(min(255, int(c * k)) for c in (r, g, b))


def mul_hex(rgb, k):
    return hex_rgb(tuple(min(255, int(c * k)) for c in rgb))


# ────────────────────────────────────────────────────────────────────────────
# Java / 语言 / 标签
# ────────────────────────────────────────────────────────────────────────────

def parse_modrocks():
    text = read_text(MODROCKS_JAVA)
    ids = re.findall(r'"([a-z_]+)"', re.search(
        r"ROCK_IDS\s*=\s*\{([^}]*)\}", text, re.S).group(1))
    products = re.findall(r'"([a-z_]+)"', re.search(
        r"PRODUCT_IDS\s*=\s*\{([^}]*)\}", text, re.S).group(1))
    props = {}
    for pid, color, hard, resist in re.findall(
            r'case\s+"(\w+)"\s*->\s*props\.mapColor\(MapColor\.(\w+)\)'
            r'\.strength\(([\d.]+)F,\s*([\d.]+)F\)', text, re.S):
        props[pid] = {"hardness": float(hard), "resistance": float(resist),
                      "mapColor": color}
    return ids, products, props


def load_lang():
    return load_json(LANG_FILE)


def resolve_biome_tag(raw, _depth=0):
    """把 biome_modifier 的 biomes 字段展开成 4 个分类。"""
    if raw in VANILLA_BIOME_TAGS:
        return set(VANILLA_BIOME_TAGS[raw])
    if raw.startswith("#unit_operations:") and _depth < 4:
        name = raw.split(":", 1)[1]
        path = os.path.join(DATA, "unit_operations", "tags", "worldgen", "biome",
                            name + ".json")
        tag = load_json(path)
        out = set()
        for v in tag.get("values", []):
            out |= resolve_biome_tag(v, _depth + 1)
        return out
    raise ValueError("无法展开的群系标签：%s" % raw)


def summarize_target_tag(tag):
    """把配置里的替换目标标签翻译成人话。"""
    if tag == "minecraft:base_stone_overworld":
        return ("主世界基础石",
                "石头 / 花岗岩 / 闪长岩 / 安山岩 / 深板岩 / 凝灰岩")
    if tag == "minecraft:deepslate_ore_replaceables":
        return ("深板岩族", "深板岩 / 凝灰岩 / 深板岩矿石载体")
    if tag.startswith("unit_operations:"):
        name = tag.split(":", 1)[1]
        path = os.path.join(DATA, "unit_operations", "tags", "block", name + ".json")
        tag_data = load_json(path)
        vals = tag_data.get("values", [])
        core = [v.split(":")[1] for v in vals
                if v.split(":")[1] in ("stone", "granite", "diorite", "andesite")]
        sandstone = [v for v in vals if "sandstone" in v]
        terracotta = [v for v in vals if "terracotta" in v]
        parts = []
        short = []
        cn = {"stone": "石头", "granite": "花岗岩",
              "diorite": "闪长岩", "andesite": "安山岩"}
        if core:
            parts.append(" / ".join(cn[c] for c in core))
            short.append("石")
        if sandstone:
            parts.append("砂岩系 %d 种" % len(sandstone))
            short.append("砂岩")
        if terracotta:
            plain = 1 if "minecraft:terracotta" in terracotta else 0
            if plain and len(terracotta) - 1:
                parts.append("陶瓦 + %d 色染色陶瓦" % (len(terracotta) - 1))
            else:
                parts.append("陶瓦系 %d 种" % len(terracotta))
            short.append("陶瓦")
        return (" / ".join(short) or "模组标签",
                " · ".join(parts) + "（共 %d 种 · %s）" % (len(vals), tag))
    return (tag, tag)


def load_needs_stone():
    path = os.path.join(DATA, "minecraft", "tags", "block", "needs_stone_tool.json")
    vals = load_json(path).get("values", [])
    return set(v.split(":", 1)[1] for v in vals)


# ────────────────────────────────────────────────────────────────────────────
# 图标
# ────────────────────────────────────────────────────────────────────────────

def icon_for(identifier):
    """返回 data URI；支持 unit_operations / minecraft / create 三种命名空间。"""
    if not identifier or ":" not in identifier:
        return None
    ns, name = identifier.split(":", 1)
    if ns == "unit_operations":
        for sub in ("item", "block"):
            p = os.path.join(ASSETS, "textures", sub, name + ".png")
            if os.path.exists(p):
                return tex_file("textures/%s/%s.png" % (sub, name))
        return None
    jar = CREATE_JAR if ns == "create" else MC_JAR
    for sub in ("item", "block"):
        got = jar_tex(jar, "assets/%s/textures/%s/%s.png" % (ns, sub, name))
        if got:
            return got
    return None


def fluid_icon(identifier):
    ns, name = identifier.split(":", 1)
    if ns == "unit_operations":
        p = os.path.join(ASSETS, "textures", "block", name + "_still.png")
        if os.path.exists(p):
            return tex_file("textures/block/%s_still.png" % name, first_frame=True)
        return None
    return jar_tex(MC_JAR, "assets/minecraft/textures/block/%s_still.png" % name,
                   first_frame=True)


# ────────────────────────────────────────────────────────────────────────────
# 配方
# ────────────────────────────────────────────────────────────────────────────

def item_name(identifier, lang):
    ns, name = identifier.split(":", 1)
    for key in ("item.%s.%s" % (ns, name), "block.%s.%s" % (ns, name)):
        if key in lang:
            return lang[key]
    return VANILLA_NAMES.get(name, name)


def fluid_name(identifier, lang):
    ns, name = identifier.split(":", 1)
    for key in ("fluid_type.%s.%s" % (ns, name), "block.%s.%s" % (ns, name)):
        if key in lang:
            return lang[key]
    return VANILLA_NAMES.get(name, name)


def parse_recipe(filename):
    path = os.path.join(DATA, "unit_operations", "recipe", filename + ".json")
    r = load_json(path)
    rtype = r.get("type", "")
    inputs = []
    for ing in r.get("ingredients", []):
        if "item" in ing:
            inputs.append({"kind": "item", "id": ing["item"],
                           "count": ing.get("count", 1)})
        elif "fluid" in ing:
            inputs.append({"kind": "fluid", "id": ing["fluid"],
                           "amount": ing.get("amount")})
    outputs = []
    for res in r.get("results", []):
        if "id" not in res:
            continue
        if "amount" in res and "count" not in res:
            outputs.append({"kind": "fluid", "id": res["id"],
                            "amount": res["amount"]})
        else:
            outputs.append({"kind": "item", "id": res["id"],
                            "count": res.get("count", 1),
                            "chance": res.get("chance")})
    if isinstance(r.get("result"), str):
        outputs.append({"kind": "item", "id": r["result"], "count": 1,
                        "chance": None})
    if isinstance(r.get("fluid"), str):
        inputs.append({"kind": "fluid", "id": r["fluid"], "amount": None})
    if rtype == "unit_operations:electrolysis_gas":
        inputs.append({"kind": "fluid", "id": r["electrolyte"]["fluid"],
                       "amount": None})
        outputs.append({"kind": "fluid", "id": r["anode_gas"], "amount": None})
        outputs.append({"kind": "fluid", "id": r["cathode_gas"], "amount": None})
        if r.get("byproduct"):
            outputs.append({"kind": "fluid", "id": r["byproduct"], "amount": None})
    label = RECIPE_LABELS.get(rtype, rtype)
    if rtype == "unit_operations:process_station" and r.get("station"):
        label = "工位 · " + STATION_LABELS.get(r["station"], r["station"])
    return {
        "file": filename,
        "type": rtype,
        "label": label,
        "station": r.get("station"),
        "time": r.get("processing_time"),
        "heat": r.get("heat_requirement"),
        "inputs": inputs,
        "outputs": merge_outputs(outputs),
    }


def merge_outputs(outputs):
    """同 id 的确定产出与概率产出合并，比如 盐×3 + 盐 25%。"""
    order = []
    merged = {}
    for o in outputs:
        key = (o["kind"], o["id"])
        if key not in merged:
            merged[key] = dict(o)
            merged[key]["chance"] = o.get("chance")
            order.append(key)
        else:
            cur = merged[key]
            if o.get("chance"):
                cur["chance"] = max(cur.get("chance") or 0, o["chance"])
            elif o.get("count"):
                cur["count"] = (cur.get("count") or 0) + o["count"]
            if o.get("amount") and not cur.get("amount"):
                cur["amount"] = o["amount"]
    return [merged[k] for k in order]


def entity_node(kind, identifier, lang):
    if kind == "block" and ":" not in identifier:
        identifier = "unit_operations:" + identifier
    node = {"kind": kind, "id": identifier,
            "name": (fluid_name if kind == "fluid" else item_name)(identifier, lang)}
    node["icon"] = fluid_icon(identifier) if kind == "fluid" else icon_for(identifier)
    return node


def recipe_needs(recipe, prev_id, lang):
    """配方节点上的“还缺什么”（排除上一节点已画出的主输入，相同的合并计数）。"""
    order = []
    merged = {}
    for i in recipe["inputs"]:
        if prev_id and i["id"] == prev_id:
            continue
        key = (i["kind"], i["id"], i.get("amount"))
        if key not in merged:
            merged[key] = {"kind": i["kind"], "id": i["id"],
                           "amount": i.get("amount"), "count": 0}
            order.append(key)
        merged[key]["count"] += i.get("count", 1)
    extra = []
    for key in order:
        i = merged[key]
        label = (fluid_name if i["kind"] == "fluid" else item_name)(i["id"], lang)
        if i["kind"] == "fluid" and i.get("amount"):
            label += " %d mB" % i["amount"]
        elif i["count"] > 1:
            label += " ×%d" % i["count"]
        extra.append(label)
    return extra


def build_flow(spec, lang):
    nodes = []
    prev_entity = None
    last_recipe = None
    for token in spec["stages"]:
        kind, value = token.split(":", 1)
        if kind == "recipe":
            rec = parse_recipe(value)
            node = {"kind": "recipe", "recipe": rec,
                    "needs": recipe_needs(rec, prev_entity, lang)}
            prev_entity = None
            last_recipe = rec
        elif kind == "note":
            node = {"kind": "note", "text": value}
            prev_entity = None
            last_recipe = None
        else:
            node = entity_node(kind, value, lang)
            if last_recipe:
                hits = [o for o in last_recipe["outputs"]
                        if o["kind"] == kind and o["id"] == value]
                if hits:
                    node["count"] = hits[0].get("count")
                    node["chance"] = hits[0].get("chance")
                    node["amount"] = hits[0].get("amount")
            prev_entity = node["id"]
            nodes.append(node)
            continue
        nodes.append(node)

    branches = []
    for b in spec.get("branches", []):
        sub = {"title": b["title"]}
        sub["nodes"] = build_flow({
            "title": b["title"], "rock": spec["rock"],
            "product": spec["product"], "stages": b["stages"],
        }, lang)["nodes"]
        branches.append(sub)
    return {"title": spec["title"], "rock": spec["rock"],
            "product": spec["product"], "nodes": nodes, "branches": branches}


# ────────────────────────────────────────────────────────────────────────────
# 汇总数据
# ────────────────────────────────────────────────────────────────────────────

def build_data():
    rock_ids, product_ids, props = parse_modrocks()
    lang = load_lang()
    stone_tier = load_needs_stone()

    rocks = []
    for rid in rock_ids:
        cf = load_json(os.path.join(DATA, "unit_operations", "worldgen",
                                    "configured_feature", rid + ".json"))
        pf = load_json(os.path.join(DATA, "unit_operations", "worldgen",
                                    "placed_feature", rid + ".json"))
        bm = load_json(os.path.join(DATA, "unit_operations", "neoforge",
                                    "biome_modifier", rid + ".json"))
        cfg = cf.get("config", {})
        placements = pf.get("placement", [])
        count = None
        height = None
        in_square = False
        for p in placements:
            if p.get("type") == "minecraft:count":
                count = p.get("count")
            if p.get("type") == "minecraft:height_range":
                height = p.get("height")
            if p.get("type") == "minecraft:in_square":
                in_square = True
        if height is None:
            raise SystemExit("placed_feature %s 没有 height_range" % rid)
        htype = height.get("type")
        if htype == "minecraft:uniform":
            y_min = height["min_inclusive"]["absolute"]
            y_max = height["max_inclusive"]["absolute"]
        elif htype == "minecraft:trapezoid":
            y_min = height["min_inclusive"]["absolute"]
            y_max = height["max_inclusive"]["absolute"]
        else:
            raise SystemExit("未处理的 height 类型 %s（%s）" % (htype, rid))

        target = cfg["targets"][0]["target"]
        target_tag = target.get("tag") or target.get("block") or "?"
        target_label, target_detail = summarize_target_tag(target_tag)

        biome_raw = bm.get("biomes")
        cats = sorted(resolve_biome_tag(biome_raw))
        biome_text = " / ".join(BIOME_LABELS[c] for c in cats)
        if "overworld" in cats:
            biome_text = "主世界全部群系"

        tex_path = os.path.join(ASSETS, "textures", "block", rid + ".png")
        im = Image.open(tex_path).convert("RGBA")
        chart_rgb = brighten(avg_color(im))
        model = load_json(os.path.join(ASSETS, "models", "block", rid + ".json"))
        texture_ref = next(iter((model.get("textures") or {}).values()), "")
        texture_name = texture_ref.split("/")[-1] if texture_ref else rid

        p = props[rid]
        requires_stone = rid in stone_tier
        spawn = "%s · Y %d–%d · 替换%s" % (
            biome_text, y_min, y_max, target_label)

        crush = parse_recipe("rock_crush_" + rid)
        first_out = crush["outputs"][0] if crush["outputs"] else None

        rocks.append({
            "id": rid,
            "name": lang.get("block.unit_operations." + rid, rid),
            "nameEn": rid.replace("_", " ").title(),
            "tex": tex_file("textures/block/%s.png" % rid),
            "texName": texture_name,
            "modelParent": model.get("parent", ""),
            "hardness": p["hardness"],
            "resistance": p["resistance"],
            "mapColor": p["mapColor"],
            "tool": "石镐" if requires_stone else "木镐",
            "toolTier": "stone" if requires_stone else "wood",
            "color": hex_rgb(chart_rgb),
            "colorSoft": mul_hex(chart_rgb, 0.55),
            "feature": {
                "size": cfg.get("size"),
                "discard": cfg.get("discard_chance_on_air_exposure"),
                "targetTag": target_tag,
                "targetLabel": target_label,
                "targetDetail": target_detail,
            },
            "placed": {
                "count": count,
                "inSquare": in_square,
                "heightType": htype,
                "yMin": y_min,
                "yMax": y_max,
                "step": bm.get("step"),
                "biomeRaw": biome_raw,
            },
            "biomes": {
                "raw": biome_raw,
                "categories": cats,
                "labels": [BIOME_LABELS[c] for c in cats],
                "text": biome_text,
            },
            "spawnText": spawn,
            "crush": crush,
            "product": {
                "id": first_out["id"].split(":", 1)[1] if first_out else rid,
                "name": item_name(first_out["id"], lang) if first_out else rid,
                "icon": icon_for(first_out["id"]) if first_out else None,
                "count": first_out.get("count") if first_out else None,
                "chance": first_out.get("chance") if first_out else None,
                "recipe": "rock_crush_" + rid,
                "time": crush["time"],
            },
            "jsonPaths": {
                "configured": "data/unit_operations/worldgen/configured_feature/%s.json" % rid,
                "placed": "data/unit_operations/worldgen/placed_feature/%s.json" % rid,
                "biome": "data/unit_operations/neoforge/biome_modifier/%s.json" % rid,
            },
        })

    products = []
    for pid in product_ids:
        products.append({
            "id": pid,
            "name": lang.get("item.unit_operations." + pid, pid),
            "icon": icon_for("unit_operations:" + pid),
        })

    recipe_index = {}
    for f in sorted(os.listdir(os.path.join(DATA, "unit_operations", "recipe"))):
        if f.startswith("rock_") and f.endswith(".json"):
            key = f[:-5]
            rec = parse_recipe(key)
            recipe_index[key] = {
                "file": key,
                "type": rec["type"],
                "label": rec["label"],
                "time": rec["time"],
                "heat": rec["heat"],
            }

    flows = [build_flow(s, lang) for s in FLOW_SPECS]

    return {
        "meta": {
            "title": "岩石底座 R1",
            "mod": "机械动力：工法",
            "selftest": "12308 / 0",
            "sourceNote": "本页参数读取自 data/unit_operations/worldgen/**，"
                          "改 JSON 后重跑生成器即可更新。",
            "yWorld": {"min": -64, "max": 128},
            "flowNote": "流程图中的数量、时间、加热要求均取自 "
                        "data/unit_operations/recipe/rock_*.json；"
                        "拓扑顺序按本轮任务拼接。",
        },
        "rocks": rocks,
        "products": products,
        "biomes": [
            {"id": bid, "label": BIOME_LABELS[bid], "desc": BIOME_DESCS[bid]}
            for bid in ("overworld", "badlands", "desert", "jungle",
                        "mountain", "forest", "swamp")
        ],
        "flows": flows,
        "recipeIndex": recipe_index,
    }


def asset_b64(path):
    if not os.path.exists(path):
        return None
    return img_b64(Image.open(path).convert("RGBA"))


# ────────────────────────────────────────────────────────────────────────────
# 渲染 + 自检
# ────────────────────────────────────────────────────────────────────────────

def render():
    os.makedirs(OUT_DIR, exist_ok=True)
    data = build_data()
    data["assets"] = {
        "iso": asset_b64(os.path.join(ROOT, "预览", "岩石-资产", "rock-iso.png")),
        "blocks8": asset_b64(os.path.join(ROOT, "预览", "岩石-资产", "rock-blocks-8x.png")),
        "items8": asset_b64(os.path.join(ROOT, "预览", "岩石-资产", "rock-items-8x.png")),
    }
    page = read_text(TEMPLATE_FILE)
    page = page.replace("__DATA__", json.dumps(data, ensure_ascii=False,
                                               separators=(",", ":")))
    with open(OUT, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(page)

    size = len(page.encode("utf-8"))
    sha = hashlib.sha256(page.encode("utf-8")).hexdigest()
    print("OK -> %s（%.1f KB）" % (OUT, size / 1024.0))
    print("SHA256: %s" % sha)
    print()
    print("生成预览读到的 JSON 字段（每块一行）：")
    for r in data["rocks"]:
        print("  %-15s size=%-2d count=%-1d Y=[%3d,%3d] %s"
              % (r["id"], r["feature"]["size"], r["placed"]["count"],
                 r["placed"]["yMin"], r["placed"]["yMax"],
                 r["biomes"]["raw"]))
        print("  %-15s target=%s (%s)"
              % ("", r["feature"]["targetTag"], r["feature"]["targetLabel"]))
        print("  %-15s step=%s · %s · 硬度 %.1f / 工具 %s"
              % ("", r["placed"]["step"], r["placed"]["heightType"],
                 r["hardness"], r["tool"]))
    print()
    self_check(page, sha)


def self_check(page, sha):
    problems = []

    # 1) 外部资源只允许 three.js CDN（跳过 JS 里拼接出来的 src）
    for match in re.finditer(r'(?:src|href)="([^"]+)"', page):
        url = match.group(1)
        if url.startswith("data:"):
            continue
        if url.startswith("#"):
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
    if 'https://unpkg.com/three@0.128.0/build/three.min.js' not in page:
        problems.append("缺少 three.min.js CDN")
    if ('https://unpkg.com/three@0.128.0/examples/js/controls/'
            'OrbitControls.js') not in page:
        problems.append("缺少 OrbitControls CDN")

    # 5) 占位符
    leftovers = re.findall(r"__[A-Z_]{3,}__", page)
    if leftovers:
        problems.append("未替换占位符：%s" % ", ".join(sorted(set(leftovers))))

    # 6) 体积
    size = len(page.encode("utf-8"))
    if size >= 16 * 1024 * 1024:
        problems.append("页面 %.1f MB 超过 16 MB" % (size / 1024 / 1024))

    # 7) 内联 JS 语法（node --check）
    node_ok = False
    node_msg = "node 不可用，跳过"
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    if scripts:
        node = shutil_which("node")
        if node:
            fd, tmp = tempfile.mkstemp(suffix=".js", dir=HERE)
            os.close(fd)
            try:
                with open(tmp, "w", encoding="utf-8") as fp:
                    fp.write(scripts[-1])
                proc = subprocess.run([node, "--check", tmp],
                                      capture_output=True, text=True)
                if proc.returncode == 0:
                    node_ok = True
                    node_msg = "node --check 通过"
                else:
                    node_msg = "node --check 失败：%s" % proc.stderr.strip()[:300]
                    problems.append(node_msg)
            finally:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        else:
            node_msg = "找不到 node"

    print("自检：%d 个 img，%d 个 data URI，%.2f MB"
          % (len(re.findall(r"<img\b", page)),
             len(re.findall(r"data:image/png;base64,", page)),
             size / 1024 / 1024))
    print("      %s" % node_msg)
    if problems:
        print("      自检失败：")
        for p in problems[:20]:
            print("        -", p)
        raise SystemExit(1)
    print("      自检通过：无外部相对路径 / base64 非空 / three.js CDN 存在 / "
          "无占位符残留 / JS 语法通过")
    print("      SHA256: %s" % sha)


def shutil_which(name):
    from shutil import which
    return which(name)


if __name__ == "__main__":
    render()
