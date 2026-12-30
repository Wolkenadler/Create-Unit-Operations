#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/其他GUI交互模拟-20261230/gen_interactive.py
生成「除终局 6 台以外的其它机器 GUI 交互模拟」单文件 HTML（interactive.html）。

只读：
  · src/main/java/.../client/*.java、menu/*.java、client/gui/StationGuiArt.java
  · src/main/resources/data/unit_operations/recipe/*.json
  · src/main/resources/assets/unit_operations/lang/zh_cn.json
  · src/main/resources/assets/unit_operations/textures/item/*.png
不写 src/，不跑 gradle。

输出（本目录）：
  · assets/station_<blockId>.png   19 工位静态美术底图（由 StationGuiArt ops 用 PIL 还原）
  · interactive.html               单文件离线交互页（内嵌底图 / 物品贴图 / 数据 + app.js）
  · index.html                     打开说明页

用法：python 预览/其他GUI交互模拟-20261230/gen_interactive.py   （幂等）
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
RES = os.path.join(ROOT, "src", "main", "resources")
LANG = os.path.join(RES, "assets", "unit_operations", "lang", "zh_cn.json")
ITEM_DIR = os.path.join(RES, "assets", "unit_operations", "textures", "item")
RECIPE_DIR = os.path.join(RES, "data", "unit_operations", "recipe")
STATION_ART = os.path.join(JAVA, "client", "gui", "StationGuiArt.java")
RESEARCH_TREE_JSON = os.path.join(RES, "data", "unit_operations", "research_tree.json")
PREVIEW_RESEARCH = os.path.join(os.path.dirname(HERE), "研究界面-20261230")

ASSET_DIR = os.path.join(HERE, "assets")
FONT_ZH = "C:/Windows/Fonts/msyh.ttc"
FONT_ZH_B = "C:/Windows/Fonts/msyhbd.ttc"


def read(path):
    with open(path, encoding="utf8") as f:
        return f.read()


LANG_ZH = json.loads(read(LANG))


def tr(key, default=None):
    return LANG_ZH.get(key, default if default is not None else key)


# ═══════════════════════════════════════════════════════════════════════
#  StationGuiArt 解析（19 工位）
# ═══════════════════════════════════════════════════════════════════════
def parse_station_art():
    s = read(STATION_ART)
    BS = chr(92)
    starts = [m.start() for m in re.finditer(r'put\("', s)]
    out = {}
    for i, st in enumerate(starts):
        en = starts[i + 1] if i + 1 < len(starts) else len(s)
        blk = s[st:en]
        m = re.match(r'put\("([a-z_]+)",\s*(\d+),\s*(\d+),\s*', blk)
        bid, w, tc = m.group(1), int(m.group(2)), int(m.group(3))
        pos = m.end()
        k = pos + 1
        while True:
            if blk[k] == BS:
                k += 2
                continue
            if blk[k] == '"':
                break
            k += 1
        blob = blk[pos + 1:k]
        rest = blk[k + 1:]
        groups = list(re.finditer(r"new (String|int)\[\]\s*\{([^}]*)\}", rest))
        # groups: texts, footKeys, footRects, chipKeys, finCols
        def parse_str_arr(body):
            return re.findall(r'"([^"]*)"', body)

        texts = parse_str_arr(groups[0].group(2))
        foot_keys = parse_str_arr(groups[1].group(2))
        foot_rects = [int(x) for x in re.findall(r"-?\d+", groups[2].group(2))]
        chip_keys = parse_str_arr(groups[3].group(2))
        fin = [int(x, 16) & 0xFFFFFF for x in re.findall(r"0x([0-9A-Fa-f]+)", groups[4].group(2))]
        seg = rest[groups[2].end():groups[3].start()]
        nums = [int(x) for x in re.findall(r"-?\d+", seg)]
        foot_pad, foot_out = nums[0], nums[1]
        tail = rest[groups[4].end():]
        rpm_max = int(re.findall(r"-?\d+", tail)[0])
        ops = [ln for ln in blob.replace(BS + "n", chr(10)).split(chr(10)) if ln]
        out[bid] = {
            "id": bid, "w": w, "texts": texts[:tc],
            "ops": ops,
            "footKeysRaw": foot_keys, "footKeys": [tr(k2) for k2 in foot_keys],
            "footRects": foot_rects, "footPad": foot_pad, "footOutIndex": foot_out,
            "chipKeysRaw": chip_keys, "chipKeys": [tr(k2) for k2 in chip_keys],
            "fin": fin, "rpmMax": rpm_max,
        }
    return out


def parse_station_kinds():
    s = read(os.path.join(JAVA, "block", "StationKind.java"))
    out = []
    for m in re.finditer(r'(\w+)\("([^"]+)",\s*"([^"]+)",\s*PowerKind\.(\w+)', s):
        enum, sid, bid, power = m.group(1), m.group(2), m.group(3), m.group(4)
        out.append({"enum": enum, "id": sid, "blockId": bid,
                    "power": {"ENERGY": "fe", "KINETIC": "stress", "HYBRID": "hybrid"}[power]})
    return out


def font(px, bold=False):
    key = max(4, int(round(px)))
    try:
        return ImageFont.truetype(FONT_ZH_B if bold else FONT_ZH, key)
    except Exception:
        return ImageFont.load_default()


def render_station_base(art, SS=3):
    """按 3× 分辨率绘制（与画布 SCALE=3 逐像素对齐），避免 1× 文本糊。"""
    w = art["w"]
    img = Image.new("RGBA", (w * SS, 240 * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for ln in art["ops"]:
        p = ln.split(",")
        if p[0] == "r":
            x, y, rw, rh = int(p[1]) * SS, int(p[2]) * SS, int(p[3]) * SS, int(p[4]) * SS
            col = int(p[5], 16)
            c = ((col >> 16) & 0xFF, (col >> 8) & 0xFF, col & 0xFF, (col >> 24) & 0xFF)
            if rw > 0 and rh > 0:
                d.rectangle([x, y, x + rw - 1, y + rh - 1], fill=c)
        else:
            x = int(p[1]) / 10.0 * SS
            y = int(p[2]) * SS
            col = int(p[3], 16)
            size = int(p[4]) / 10.0
            flags = int(p[5])
            ti = int(p[6])
            txt = art["texts"][ti]
            if txt.startswith("@"):
                txt = tr(txt[1:])
            bold = (flags & 1) != 0
            align = (flags >> 2) & 3
            px = max(4.0, size) * SS * 0.92
            f = font(px, bold)
            try:
                bb = d.textbbox((0, 0), txt, font=f)
                tw = bb[2] - bb[0]
            except Exception:
                tw = len(txt) * px * 0.6
            tx = x - (tw / 2 if align == 1 else (tw if align == 2 else 0))
            c = ((col >> 16) & 0xFF, (col >> 8) & 0xFF, col & 0xFF, 255)
            d.text((tx, y), txt, font=f, fill=c)
    return img


# ═══════════════════════════════════════════════════════════════════════
#  物品 / 流体 / 配方
# ═══════════════════════════════════════════════════════════════════════
VANILLA_ZH = {
    "minecraft:coal": "煤炭", "minecraft:quartz": "下界石英", "minecraft:quartz_block": "石英块",
    "minecraft:iron_ingot": "铁锭", "minecraft:gold_ingot": "金锭", "minecraft:gold_nugget": "金粒",
    "minecraft:iron_nugget": "铁粒", "minecraft:copper_ingot": "铜锭", "minecraft:redstone": "红石粉",
    "minecraft:paper": "纸", "minecraft:slime_ball": "黏液球", "minecraft:glass_pane": "玻璃板",
    "minecraft:clay_ball": "黏土球", "minecraft:diamond": "钻石", "minecraft:deepslate": "深板岩",
    "minecraft:blackstone": "黑石", "minecraft:calcite": "方解石",
    "create:iron_sheet": "铁板", "create:copper_sheet": "铜板",
    "create:andesite_alloy": "安山合金", "create:electron_tube": "电子管",
}

ITEM_IDS_USED = set()
ITEMS = {}
FLUIDS = {}


def item_name(item_id):
    ns, path = item_id.split(":", 1)
    if ns == "minecraft" or ns == "create":
        return VANILLA_ZH.get(item_id, path)
    for pref in ("item.", "block."):
        k = pref + ns + "." + path
        if k in LANG_ZH:
            return LANG_ZH[k]
    return path


def register_item(item_id):
    if not item_id or ":" not in item_id:
        return
    ITEM_IDS_USED.add(item_id)
    if item_id in ITEMS:
        return
    name = item_name(item_id)
    img = None
    ns, path = item_id.split(":", 1)
    if ns == "unit_operations":
        p = os.path.join(ITEM_DIR, path + ".png")
        if os.path.exists(p):
            img = base64.b64encode(open(p, "rb").read()).decode("ascii")
    ITEMS[item_id] = {"name": name, "img": img}


def register_fluid(fid):
    if not fid:
        return
    if fid in FLUIDS:
        return
    ns, path = fid.split(":", 1)
    if fid == "minecraft:water":
        name = "水"
    else:
        name = LANG_ZH.get("fluid_type." + ns + "." + path, path)
    FLUIDS[fid] = name


def fluid_name(fid):
    register_fluid(fid)
    return FLUIDS.get(fid, fid)


def register_recipe_items(rec):
    for it in rec.get("inputs", {}).get("items", []):
        if isinstance(it, dict) and it.get("item"):
            register_item(it["item"])
    for it in rec.get("outputs", {}).get("items", []):
        if isinstance(it, dict) and it.get("id"):
            register_item(it["id"])
    for g in rec.get("inputs", {}).get("gases", []):
        register_fluid(g.get("gas"))
    for g in rec.get("outputs", {}).get("gases", []):
        register_fluid(g.get("gas"))
    for f in rec.get("inputs", {}).get("fluids", []):
        register_fluid(f.get("fluid"))
    for f in rec.get("outputs", {}).get("fluids", []):
        register_fluid(f.get("fluid"))


def parse_item_list(lst, kind="input"):
    out = []
    for it in lst or []:
        if not isinstance(it, dict):
            continue
        iid = it.get("item") or it.get("id") or it.get("tag")
        if not iid:
            continue
        out.append({"id": iid, "count": int(it.get("count", 1))})
    return out


def parse_fluid_list(lst, gas=False):
    out = []
    for it in lst or []:
        if not isinstance(it, dict):
            continue
        fid = it.get("fluid") or it.get("gas")
        if not fid:
            continue
        if ":" not in fid:
            fid = "unit_operations:" + fid
        out.append({"id": fid, "amount": int(it.get("amount", 0))})
    return out


def load_all_recipes():
    recs = []
    for fn in sorted(os.listdir(RECIPE_DIR)):
        if not fn.endswith(".json"):
            continue
        try:
            d = json.loads(read(os.path.join(RECIPE_DIR, fn)))
        except Exception:
            continue
        d["_file"] = fn
        recs.append(d)
    return recs


ALL_RECIPES = load_all_recipes()


def norm_machine_recipe(d):
    ins = d.get("inputs", {}) or {}
    outs = d.get("outputs", {}) or {}
    rec = {
        "file": d.get("_file"), "machine": d.get("machine"),
        "inItems": parse_item_list(ins.get("items")),
        "inFluids": parse_fluid_list(ins.get("fluids")),
        "inGases": parse_fluid_list(ins.get("gases")),
        "outItems": parse_item_list(outs.get("items")),
        "outFluids": parse_fluid_list(outs.get("fluids")),
        "outGases": parse_fluid_list(outs.get("gases")),
        "ticks": int(d.get("ticks", 100) or 100),
        "fe": int(d.get("fe", 0) or 0),
        "stress": int(d.get("stress", 0) or 0),
        "heat": d.get("heat", "—") or "—",
    }
    for g in outs.get("gases", []):
        if isinstance(g, dict) and g.get("comp"):
            for k in g["comp"]:
                register_fluid("unit_operations:" + k.split(":")[-1])
    register_recipe_items(d)
    return rec


def pick_machine_recipe(machine_id, prefer=None):
    cands = [d for d in ALL_RECIPES if d.get("machine") == machine_id]
    if not cands:
        return None
    if prefer:
        for d in cands:
            if d.get("_file") == prefer:
                return norm_machine_recipe(d)
    def score(d):
        s = 0
        for it in (d.get("inputs", {}) or {}).get("items", []):
            if str(it.get("item", "")).startswith("unit_operations:"):
                s += 2
            elif "bottle_fluid" in it or "bottle_empty" in it:
                s += 1
        for it in (d.get("outputs", {}) or {}).get("items", []):
            if str(it.get("id", "")).startswith("unit_operations:"):
                s += 2
        s += len((d.get("inputs", {}) or {}).get("gases", []))
        s += len((d.get("inputs", {}) or {}).get("fluids", []))
        return s
    cands.sort(key=lambda d: (-score(d), d.get("_file", "")))
    return norm_machine_recipe(cands[0])


STATION_PREFER = {"crystal": "fab_crystal_pull.json", "arc": "fab_arc_silicon.json"}


def pick_station_recipe(station_id):
    cands = [d for d in ALL_RECIPES if d.get("type") == "unit_operations:process_station"
             and d.get("station") == station_id]
    if not cands:
        return None
    pref = STATION_PREFER.get(station_id)
    if pref:
        for d in cands:
            if d.get("_file") == pref:
                return _station_recipe_of(d)
    def score(d):
        s = 0
        for it in d.get("ingredients", []):
            iid = it.get("item") or it.get("tag") or ""
            path = iid.split(":")[-1]
            s += 2 if iid.startswith("unit_operations:") and os.path.exists(os.path.join(ITEM_DIR, path + ".png")) else 0
        res = d.get("result")
        rid = res if isinstance(res, str) else (res or {}).get("id", "")
        if rid:
            register_item(rid)
            path = rid.split(":")[-1]
            s += 3 if os.path.exists(os.path.join(ITEM_DIR, path + ".png")) else 0
        if d.get("fluid"):
            s += 2
        # prefer not fail-result heavy / simpler
        s -= len(d.get("ingredients", [])) * 0.2
        return s
    cands.sort(key=lambda d: (-score(d), d.get("_file", "")))
    return _station_recipe_of(cands[0])


def _station_recipe_of(d):
    ins = []
    for it in d.get("ingredients", []):
        iid = it.get("item") or it.get("tag") or ""
        if iid.startswith("#"):
            iid = "unit_operations:" + iid.lstrip("#")
        register_item(iid)
        ins.append({"id": iid, "count": int(it.get("count", 1))})
    res = d.get("result")
    if isinstance(res, str):
        rid, rcount = res, 1
    else:
        rid, rcount = (res or {}).get("id", ""), int((res or {}).get("count", 1))
    if rid:
        register_item(rid)
    fl = d.get("fluid")
    if fl:
        register_fluid(fl)
    return {"file": d.get("_file"), "inputs": ins, "output": {"id": rid, "count": rcount},
            "fluid": fl}


def parse_chemistry_pool_recipe(fname):
    d = next((x for x in ALL_RECIPES if x.get("_file") == fname), None)
    if d is None:
        return None
    rec = {
        "file": fname,
        "inItems": parse_item_list([{"item": x["ingredient"].get("item"),
                                     "count": x.get("count", 1)}
                                    for x in d.get("item_inputs", [])]),
        "inFluids": parse_fluid_list(d.get("fluid_inputs", [])),
        "inGases": parse_fluid_list(d.get("gas_inputs", [])),
        "outItems": parse_item_list(d.get("item_outputs", [])),
        "outFluids": parse_fluid_list(d.get("fluid_outputs", [])),
        "outGases": parse_fluid_list(d.get("gas_outputs", [])),
        "ticks": int(d.get("processing_time", 100) or 100),
        "fe": int(d.get("fe_per_tick", 0) or 0),
    }
    for it in rec["inItems"] + rec["outItems"]:
        register_item(it["id"])
    for f in rec["inFluids"] + rec["outFluids"] + rec["inGases"] + rec["outGases"]:
        register_fluid(f["id"])
    return rec


def parse_electrolysis_recipes():
    gas_recs = []
    ref_recs = []
    for d in ALL_RECIPES:
        t = d.get("type")
        if t == "unit_operations:electrolysis_gas":
            r = {
                "file": d.get("_file"),
                "kind": "gas",
                "electrolyte": d.get("electrolyte", {}).get("fluid"),
                "electrolyteAmount": int(d.get("electrolyte_amount", 0)),
                "anodeGas": d.get("anode_gas"), "anodeGasAmount": int(d.get("anode_gas_amount", 0)),
                "cathodeGas": d.get("cathode_gas"), "cathodeGasAmount": int(d.get("cathode_gas_amount", 0)),
                "byproduct": d.get("byproduct"), "byproductAmount": int(d.get("byproduct_amount", 0)),
                "ticks": int(d.get("processing_time", 100)), "fe": int(d.get("fe_per_tick", 64)),
            }
            for x in (r["electrolyte"], r["anodeGas"], r["cathodeGas"], r["byproduct"]):
                register_fluid(x)
            gas_recs.append(r)
        elif t == "unit_operations:electrolysis_refining":
            r = {
                "file": d.get("_file"),
                "kind": "refining",
                "anode": d.get("anode", {}).get("item"),
                "anodeCount": int(d.get("anode_count", 1)),
                "electrolyte": d.get("electrolyte", {}).get("fluid"),
                "electrolyteAmount": int(d.get("electrolyte_amount", 25)),
                "products": d.get("products", {}),
                "ticks": int(d.get("processing_time", 100)), "fe": int(d.get("fe_per_tick", 64)),
            }
            register_item(r["anode"])
            for v in r["products"].values():
                if isinstance(v, dict) and v.get("id"):
                    register_item(v["id"])
            register_fluid(r["electrolyte"])
            ref_recs.append(r)
    return gas_recs, ref_recs


def parse_gas_species():
    s = read(os.path.join(JAVA, "gas", "thermo", "GasSpeciesRegistry.java"))
    fields = {}
    for m in re.finditer(
            r"public static final GasSpecies (\w+) = new GasSpecies\(\s*"
            r'\"([^\"]+)\",\s*\"[^\"]*\",\s*\"[^\"]*\",\s*[\d.]+,\s*[\d.]+,\s*'
            r"(0x[0-9A-Fa-f]{6})", s):
        fields[m.group(1)] = (m.group(2), int(m.group(3), 16))
    m = re.search(r"SPECIES\s*=\s*List\.of\((.*?)\);", s, re.S)
    body = re.sub(r"//[^\n]*", "", m.group(1))
    order = [n.strip() for n in body.split(",") if n.strip()]
    out = {}
    for n in order:
        if n in fields:
            path, tint = fields[n]
            out[path.split(":")[-1]] = "#%06x" % tint
    return out


def parse_separation_short_names():
    s = read(os.path.join(JAVA, "block", "SeparationTargets.java"))
    m = re.search(r"SHORT_NAMES\s*=\s*List\.of\((.*?)\);", s, re.S)
    names = re.findall(r'"([^"]+)"', m.group(1))
    ids = ["nitrogen", "oxygen", "argon", "carbon_dioxide", "chlorine", "hydrogen",
           "carbon_monoxide", "silane", "sulfur_dioxide", "sulfur_trioxide", "ammonia",
           "steam", "nitric_oxide", "nitrogen_dioxide", "hydrogen_chloride",
           "trichlorosilane", "ozone", "hydrogen_sulfide"]
    return [{"id": i, "short": n} for i, n in zip(ids, names)]


# ═══════════════════════════════════════════════════════════════════════
#  研究终端 · 定稿新研究界面内嵌（数据源 research_tree.json + zh_cn.json）
#  ├─ 树数据：与 预览/研究界面-20261230/gen_preview.py 同口径，直接读真实 research_tree.json
#  ├─ 节点图标：读 预览/研究界面-20261230/node-icons.js（定案映射）+ 真实 PNG → base64 data URI
#  ├─ 样式 / 交互：读 预览/研究界面-20261230/style.css + app.js（注入 window.__RU 桥接 API）
#  └─ 组装成独立文档字符串嵌入 DATA.research.html → 运行时写入 iframe srcdoc（单文件离线）
# ═══════════════════════════════════════════════════════════════════════
RES_LANES = [
    {"id": "root", "zh": "基础/起点", "en": "START", "color": "#e8f4ff"},
    {"id": "chem", "zh": "化工与电解", "en": "CHEM", "color": "#5fd6e8"},
    {"id": "gas", "zh": "气体化工", "en": "GAS", "color": "#8c9eff"},
    {"id": "metal", "zh": "冶金与材料", "en": "METAL", "color": "#ffb86b"},
    {"id": "fab", "zh": "硅片前道", "en": "FAB", "color": "#4da8ff"},
    {"id": "mask", "zh": "掩模与光刻", "en": "MASK", "color": "#c792ea"},
    {"id": "back", "zh": "后道封装", "en": "BACK", "color": "#7ee0a8"},
]
RES_EXTERNAL_ITEM_NAMES = {
    "create:polished_rose_quartz": "抛光玫瑰石英",
    "create:propeller": "螺旋桨",
    "create:shaft": "传动杆",
    "createaddition:gold_wire": "金导线",
}
RES_BAD_BRIEF = ("2026", "审计", "批迁", "配方", "待后续", "迁回", "整罐深冷", "历史沿革")


def res_brief(desc, sub):
    """从长描述里取一句简短说明：去括号、取首句、限 48 字；含开发批注的回落副题（同 gen_preview.py）。"""
    s = re.sub(r"（[^（）]*）", "", desc or "")
    s = re.sub(r"\([^()]*\)", "", s)
    s = s.split("。")[0].split("；")[0].strip(" ：:，,")
    if not s or len(s) < 6 or any(b in s for b in RES_BAD_BRIEF):
        return sub
    s = s.replace("+ ", "+").strip()
    return s if len(s) <= 48 else s[:47].rstrip("、， /") + "…"


def res_item_name(item_id):
    if not item_id:
        return ""
    if item_id in RES_EXTERNAL_ITEM_NAMES:
        return RES_EXTERNAL_ITEM_NAMES[item_id]
    ns, path = item_id.split(":", 1)
    for prefix in ("item.", "block."):
        v = LANG_ZH.get(prefix + ns + "." + path)
        if v:
            return v
    return path.replace("_", " ")


def build_research_tree_data():
    tree = json.loads(read(RESEARCH_TREE_JSON))
    raw_nodes = tree["nodes"]
    by_id = {n["id"]: n for n in raw_nodes}
    nodes = []
    for n in raw_nodes:
        cost = n.get("cost") or {}
        unlock = n.get("unlock") or {}
        machine = unlock.get("machine")
        item = cost.get("item")
        nodes.append({
            "id": n["id"],
            "title": n["title"],
            "sub": n.get("sub") or "",
            "brief": res_brief(n.get("desc") or "", n.get("sub") or ""),
            "key": (n.get("gate") or "").strip()[:76],
            "stage": n.get("stage") or "",
            "branch": n.get("branch") or "",
            "rank": n.get("rank", 0),
            "root": bool(n.get("root")),
            "prereq": list(n.get("prereq") or []),
            "cost": {
                "cards": cost.get("cards", 0),
                "fe": cost.get("fe", 0),
                "seconds": cost.get("seconds", 0),
                "item": item or "",
                "itemName": res_item_name(item),
            },
            "unlock": {
                "machine": machine or "",
                "machineName": by_id.get(n["id"], {}).get("title", "") if machine else "",
                "recipes": list(unlock.get("recipes") or []),
            },
            "pos": {"col": n["pos"]["col"], "row": n["pos"]["row"]},
        })
    return {
        "meta": {
            "version": tree.get("version", 1),
            "root": tree.get("root", ""),
            "nodeCount": len(nodes),
            "researchCount": sum(1 for n in nodes if not n["root"]),
            "lanes": RES_LANES,
        },
        "nodes": nodes,
    }


def build_research_icons():
    src = read(os.path.join(PREVIEW_RESEARCH, "node-icons.js"))
    raw = json.loads(src[src.index("{"):src.rindex("}") + 1])
    out = {}
    for nid, v in raw.items():
        rel = v.get("rel", "")
        p = os.path.normpath(os.path.join(PREVIEW_RESEARCH, rel)) if rel else ""
        if p and os.path.exists(p):
            uri = "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode("ascii")
        else:
            uri = ""
        out[nid] = {"rel": uri, "name": v.get("name", ""), "cat": v.get("cat", ""), "custom": bool(v.get("custom"))}
    return out


def esc_script(s):
    return s.replace("</script", "<\\/script")


def build_research_doc():
    tree_js = ("/* 自动生成：gen_interactive.py（数据源 research_tree.json + zh_cn.json，同 gen_preview.py 口径） */\n"
               "window.RESEARCH_DATA = " + json.dumps(build_research_tree_data(), ensure_ascii=False, indent=1) + ";\n")
    icons_js = ("/* 自动生成：gen_interactive.py（定案图标映射；真实物品贴图 + 13 张自绘图，PNG 内嵌 base64） */\n"
                "window.NODE_ICONS = " + json.dumps(build_research_icons(), ensure_ascii=False, indent=1) + ";\n")
    css = read(os.path.join(PREVIEW_RESEARCH, "style.css"))
    app_js = read(os.path.join(PREVIEW_RESEARCH, "app.js"))
    k = app_js.rfind("})();")
    if k < 0:
        raise RuntimeError("research app.js: IIFE close not found")
    app_js = app_js[:k] + RESEARCH_API_JS + app_js[k:]
    tpl = read(os.path.join(PREVIEW_RESEARCH, "index.html"))
    html = tpl.replace('<link rel="stylesheet" href="style.css">',
                       "<style>\n" + css.replace("</style", "<\\/style") + "\n</style>")
    html = html.replace('<script src="tree-data.js"></script>',
                        "<script>\n" + esc_script(tree_js) + "\n</script>")
    html = html.replace('<script src="node-icons.js"></script>',
                        "<script>\n" + esc_script(icons_js) + "\n</script>")
    html = html.replace('<script src="app.js"></script>',
                        "<script>\n" + esc_script(app_js) + "\n</script>\n<script>\n" + esc_script(RESEARCH_BRIDGE_JS) + "\n</script>")
    if '<script src=' in html or 'href="style.css"' in html:
        raise RuntimeError("research doc: external reference left in embedded html")
    return html


# 注入到研究 app.js 末尾（IIFE 内）的桥接 API：供试玩框架侧栏 / 演示工具 / 无头冒烟读取与操控
RESEARCH_API_JS = """
  // ── 试玩内嵌桥接 API（gen_interactive.py 注入，不改动上游交互逻辑） ──────────
  window.__RU = {
    ui, states, inv, view, NODES, BY, MACHINES, TIERS, VIS,
    cur, makeState, activateLayout, buildWorld, render, renderModal, renderLive,
    selectNode, enqueue, dequeue, applyScenario, nodeAction, centerOn, fitAll, setStage, focusStage, syncPlayBtn, completeHead,
    nodeStatus, faultOf, speedOf, ancestors, descendants,
    get layout() { return L; },
    layoutStats() { return window.RU_LAYOUT_STATS || null; },
    stateSnapshot() {
      const S = cur();
      const cfg = MACHINES[ui.machine];
      const st = nodeStatus(S, S.selected);
      const sel = BY[S.selected];
      return {
        machine: ui.machine, machineName: cfg.name, tier: TIERS[ui.machine].label, slots: cfg.slots,
        stage: ui.stage, scenario: S.scenario, playing: ui.playing, modal: ui.modal,
        selected: S.selected, selectedTitle: sel ? sel.title : '', selectedState: st,
        selectedCards: sel ? sel.cost.cards : 0, selectedSec: sel ? sel.cost.seconds : 0,
        selectedPrereq: sel ? sel.prereq.slice() : [],
        head: S.queue[0] || null, headTitle: S.queue[0] && BY[S.queue[0]] ? BY[S.queue[0]].title : '',
        queue: S.queue.slice(), queueLen: S.queue.length, progress: S.progress,
        done: [...S.done], cards: S.cards, spent: S.spent, fe: S.fe, feCap: S.feCap, temp: S.temp, load: S.load,
        units: S.units.map(u => ({ name: u.name, life: u.life })),
        visible: VIS[ui.machine].length, total: NODES.length,
        edges: L ? L.edges.length : 0, worldW: L ? L.worldW : 0, worldH: L ? L.worldH : 0,
        bridges: L ? L.bridgeCount : 0,
        zoom: view.k,
      };
    },
    completeNow() { const S = cur(); if (!S.queue.length) return false; completeHead(S, BY[S.queue[0]]); return true; },
    clearQueue() { const S = cur(); S.queue = []; S.progress = 0; S.started = false; render(); return true; },
    resetMachine() { const b = document.getElementById('resetBtn'); if (b) b.click(); return !!b; },
    setMachine(k) { const b = document.querySelector('[data-machine="' + k + '"]'); if (b) b.click(); return !!b; },
    setScenario(id) { const el = document.getElementById('scenarioSel'); if (!el) return false; applyScenario(cur(), id); const S = cur(); if (scenarioSel) scenarioSel.value = S.scenario; render(); return true; },
    setPlay(v) { if (ui.playing !== !!v) { ui.playing = !!v; syncPlayBtn(); } return ui.playing; },
    setModal(v) { ui.modal = !!v; ui.mpage = 0; renderModal(); return ui.modal; },
  };
"""

# 内嵌研究文档内的日志桥：把关键交互（切换机器 / 选节点 / 入队 / 移出 / 维护 / 队列推进 / 状态预设 / 重置）转给外层试玩页
RESEARCH_BRIDGE_JS = r"""
(function () {
  'use strict';
  var lastSnap = null;
  function api() { try { return window.__RU || null; } catch (e) { return null; } }
  function post(msg) { try { parent.postMessage(Object.assign({ __research: 1 }, msg), '*'); } catch (e) {} }
  function log(html, cls) { post({ type: 'log', html: html, cls: cls || '' }); }
  function titleOf(id) { var A = api(); var n = A && A.BY[id]; return n ? n.title : String(id); }
  function idxOf(id) { var A = api(); var n = A && A.BY[id]; return n ? Math.max(0, (n._i | 0) - 1) : 0; }
  function snapshot() { var A = api(); if (!A) return null; try { return A.stateSnapshot(); } catch (e) { return null; } }
  document.addEventListener('click', function (e) {
    var t = e.target; if (!t || !t.closest) return;
    var A = api(); if (!A) return;
    var mtab = t.closest('[data-machine]');
    if (mtab) { setTimeout(function () { log('切换研究机器 → ' + mtab.textContent.trim() + '（按该机分级重算布局 / 可见节点）', 's'); }, 0); return; }
    var nodeEl = t.closest('.node');
    if (nodeEl) { var nid = nodeEl.dataset.id; setTimeout(function () { log('点选节点「' + titleOf(nid) + '」→ 详情面板更新（本地状态，不发包）', 's'); }, 0); return; }
    var act = t.closest('[data-act]');
    if (act) {
      var S = A.cur(), sid = S.selected;
      if (act.dataset.act === 'enqueue') {
        setTimeout(function () { var b = idxOf(sid); log('点击「加入研究队列」(' + titleOf(sid) + ') → <span class="b">按钮 id=' + b + '</span> → <span class="s">clickMenuButton(' + b + ')</span> → enqueue(节点 ' + sid + ')', 'ok'); }, 0);
      } else if (act.dataset.act === 'dequeue') {
        var pos = S.queue.indexOf(sid);
        setTimeout(function () { var b = 64 + Math.max(0, pos); log('点击「移出队列」(' + titleOf(sid) + ') → <span class="b">按钮 id=' + b + '</span> → <span class="s">clickMenuButton(' + b + ')</span> → dequeue(队列位 ' + pos + ')', 'ok'); }, 0);
      }
      return;
    }
    var deq = t.closest('[data-deq]');
    if (deq) {
      var id3 = deq.dataset.deq, p3 = A.cur().queue.indexOf(id3);
      setTimeout(function () { var b = 64 + Math.max(0, p3); log('队列槽 × 移出「' + titleOf(id3) + '」→ <span class="b">按钮 id=' + b + '</span> → <span class="s">clickMenuButton(' + b + ')</span>', 'ok'); }, 0);
      return;
    }
    if (t.closest('#maintBtn')) { log('点击「维护」→ <span class="b">按钮 id=200</span> → clickMenuButton(200) → 打开计算柜维护 / 更换界面（ComputerMaintenanceScreen）', 's'); return; }
    if (t.closest('[data-rep]')) { log('维护弹层：更换计算柜 → 消耗模拟库存（电子管 ×4 / 保养套件 ×1）', 's'); return; }
    if (t.closest('[data-repall]')) { log('维护弹层：全部更换 → 消耗模拟库存', 's'); return; }
    var pre = t.closest('[data-pre]');
    if (pre) { var pid = pre.dataset.pre; setTimeout(function () { log('详情前置 chip → 跳到「' + titleOf(pid) + '」', 's'); }, 0); return; }
    if (t.closest('[data-recipes]')) { log('详情：展开 / 收起解锁配方列表', 's'); return; }
    var nact = t.closest('[data-nact]');
    if (nact) {
      var S4 = A.cur(), id4 = S4.selected;
      var map = { ready: '可研', done: '已完成', locked: '锁定', doing: '研究中' };
      setTimeout(function () { log('演示：节点「' + titleOf(id4) + '」→ ' + (map[nact.dataset.nact] || nact.dataset.nact), 's'); }, 0);
      return;
    }
    if (t.closest('#resetBtn')) { log('重置当前机器（含模拟库存 / 队列 / 阶段页签）', 's'); return; }
    if (t.closest('#playBtn')) { setTimeout(function () { var A5 = api(); log('模拟推进 → ' + (A5 && A5.ui.playing ? '继续推进' : '暂停推进'), 's'); }, 0); return; }
  }, true);
  document.addEventListener('change', function (e) {
    if (e.target && e.target.id === 'scenarioSel') {
      var v = e.target.value;
      setTimeout(function () { log('状态预设 → ' + v, 's'); }, 0);
    }
  }, true);
  setInterval(function () {
    var s = snapshot(); if (!s) return;
    if (lastSnap) {
      if (lastSnap.machine === s.machine && lastSnap.head && lastSnap.head !== s.head && s.done.indexOf(lastSnap.head) >= 0) {
        log('模拟研究完成：<b>' + titleOf(lastSnap.head) + '</b> → 已完成（队列剩 ' + s.queueLen + ' 项）', 'ok');
      }
      if (lastSnap.modal !== s.modal) log(s.modal ? '打开计算柜维护弹层（ComputerMaintenanceScreen）' : '关闭维护弹层', 's');
    }
    lastSnap = s;
    post({ type: 'snap', snap: s });
  }, 160);
})();
"""


# ═══════════════════════════════════════════════════════════════════════
#  构建 DATA
# ═══════════════════════════════════════════════════════════════════════
EXTRA_ITEMS = [
    "unit_operations:chip_10um", "unit_operations:chip_6um", "unit_operations:chip_3um",
    "unit_operations:chip_1um", "unit_operations:reticle_10um", "unit_operations:reticle_6um",
    "unit_operations:reticle_3um", "unit_operations:reticle_1um", "unit_operations:coated_wafer",
    "unit_operations:exposed_wafer_10um", "unit_operations:exposed_wafer_6um",
    "unit_operations:exposed_wafer_3um", "unit_operations:exposed_wafer_1um",
    "unit_operations:copper_anode", "unit_operations:copper_cathode",
    "unit_operations:electrolytic_copper", "unit_operations:spent_anode", "unit_operations:anode_slime",
    "unit_operations:chromium_ingot", "unit_operations:chromium_target",
    "unit_operations:chromium_oxide_target", "unit_operations:ndfeb_powder",
    "unit_operations:ndfeb_green_compact", "unit_operations:turning_tool",
    "unit_operations:milling_cutter", "unit_operations:maintenance_kit",
    "unit_operations:special_steel_part", "unit_operations:ball_screw",
    "unit_operations:spindle_blank", "unit_operations:spindle_unit", "unit_operations:machine_bed",
    "unit_operations:stone_grit", "unit_operations:tailings",
    "unit_operations:low_grade_cassiterite", "unit_operations:low_grade_galena",
    "unit_operations:quartz_dust", "unit_operations:silicon_ingot", "unit_operations:photoresist",
    "unit_operations:polished_wafer", "unit_operations:mask_blank", "unit_operations:written_mask",
    "unit_operations:sulfur_dust", "unit_operations:oxygen", "unit_operations:sulfuric_acid",
    "unit_operations:gas_bottle", "unit_operations:activated_carbon", "unit_operations:coal_tar_pitch",
    "minecraft:coal", "minecraft:quartz", "create:electron_tube", "create:iron_sheet",
    "create:andesite_alloy",
]


def build_data():
    os.makedirs(ASSET_DIR, exist_ok=True)
    arts = parse_station_art()
    kinds = parse_station_kinds()
    for iid in EXTRA_ITEMS:
        register_item(iid)

    tabs = []

    # ── 1. 19 工位 ──────────────────────────────────────────────────────
    for kd in kinds:
        art = arts.get(kd["blockId"])
        if not art:
            continue
        img = render_station_base(art)
        apath = os.path.join(ASSET_DIR, "station_%s.png" % kd["blockId"])
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        png = buf.getvalue()
        if (not os.path.exists(apath)) or open(apath, "rb").read() != png:
            with open(apath, "wb") as f:
                f.write(png)
        kd["base"] = base64.b64encode(png).decode("ascii")
        kd["w"] = art["w"]
        kd["h"] = 240
        kd["basePath"] = "assets/station_%s.png" % kd["blockId"]
        kd["zh"] = tr("station.unit_operations." + kd["id"], kd["id"])
        kd["art"] = {
            "w": art["w"], "footKeys": art["footKeys"], "footKeysRaw": art["footKeysRaw"],
            "footRects": art["footRects"],
            "footPad": art["footPad"], "footOutIndex": art["footOutIndex"],
            "chipKeys": art["chipKeys"], "chipKeysRaw": art["chipKeysRaw"],
            "fin": art["fin"], "rpmMax": art["rpmMax"],
        }
        kd["recipe"] = pick_station_recipe(kd["id"])
        kd["hasTank"] = kd["id"] in ("polish", "clean", "furnace", "develop", "etch", "strip")
        kd["isFurnace"] = kd["id"] in ("zone", "crystal")
        kd["isEbeam"] = kd["id"] == "ebeam"
        tabs.append({"id": "st_" + kd["blockId"], "group": 1, "family": "station",
                     "name": kd["zh"], "spec": kd})

    # ── 2. 8 台气体机 ───────────────────────────────────────────────────
    gas_ids = [
        ("cryo_air_tower", "深冷空分塔", "cryo_air_tower"),
        ("ammonia_synthesis_tower", "合成氨塔", "gas_syn_ammonia.json"),
        ("steam_reformer", "蒸汽重整炉", "gas_reform_boil_steam.json"),
        ("ozone_generator", "臭氧发生器", "gas_gen_ozone.json"),
        ("cvd_furnace", "气相沉积炉", "gas_cvd_siemens_polysilicon.json"),
        ("gas_mixer", "气体混合器", "gas_mix_ammonia_feed.json"),
        ("atmosphere_collector", "大气收集器", "gas_air_collect.json"),
        ("bottling_station", "灌装台", "gas_bottle_fill_oxygen.json"),
    ]
    for mid, zh, pref in gas_ids:
        rec = pick_machine_recipe(mid, prefer=pref)
        sep = mid == "cryo_air_tower"
        rows = {"inGas": 2, "outGas": 2, "inFluid": 2 if mid == "steam_reformer" else 1,
                "outFluid": 0}
        if sep:
            rec = {
                "file": "cryo(cryo_air_tower)", "machine": mid,
                "inItems": [], "inFluids": [], "inGases": [],
                "outItems": [], "outFluids": [], "outGases": [],
                "ticks": 200, "fe": 4000, "stress": 64, "heat": "—",
            }
        spec = {"id": mid, "zh": zh, "sep": sep, "rows": rows, "recipe": rec,
                "title": tr("block.unit_operations.machine_console_" + mid, zh + "中控台"),
                "panelH": 218 if sep else 186, "outCap": 20000 if sep else 4000}
        tabs.append({"id": "gas_" + mid, "group": 2, "family": "gas", "name": zh, "spec": spec})

    # ── 3. 化学池 + 电解池 ───────────────────────────────────────────────
    chem_rec = parse_chemistry_pool_recipe("chem_battery_electrolyte.json")
    tabs.append({"id": "chem_pool", "group": 3, "family": "chem", "name": "化学反应池",
                 "spec": {"recipe": chem_rec, "panelW": 320, "panelH": 130}})

    gas_recs, ref_recs = parse_electrolysis_recipes()
    elec = next((r for r in gas_recs if r["file"] == "chlor_alkali.json"), gas_recs[0])
    ref = next((r for r in ref_recs if r["file"] == "electrolytic_copper.json"), ref_recs[0])
    register_item("copper_anode")
    register_item("copper_cathode")
    tabs.append({"id": "electro_pool", "group": 3, "family": "electro",
                 "name": "电解池",
                 "spec": {"gasRecipe": elec, "refRecipe": ref, "panelW": 240, "panelH": 164}})

    # ── 4. 磁压机 / 分选机 / 机床 ─────────────────────────────────────────
    press_rec = {
        "file": "磁压机（chromium_ingot → chromium_target，演示数值）",
        "input": "unit_operations:chromium_ingot", "count": 1,
        "output": "unit_operations:chromium_target", "outCount": 1,
        "ticks": 60, "fe": 500,
    }
    tabs.append({"id": "magnetic_press", "group": 4, "family": "press",
                 "name": "磁场取向压机",
                 "spec": {"recipe": press_rec, "panelW": 200, "panelH": 108}})

    sort_rec = next((d for d in ALL_RECIPES if d.get("type") == "unit_operations:sorting"), {})
    sort_rec_v = None
    if sort_rec:
        sort_rec_v = {
            "file": sort_rec.get("_file"),
            "input": sort_rec.get("input", {}).get("item"),
            "ticks": int(sort_rec.get("processing_time", 60)),
            "results": parse_item_list(sort_rec.get("results", [])),
        }
        register_item(sort_rec_v["input"])
        for r in sort_rec_v["results"]:
            register_item(r["id"])
    tabs.append({"id": "sorting_table", "group": 4, "family": "sorting",
                 "name": "分选摇床",
                 "spec": {"recipe": sort_rec_v, "panelW": 200, "panelH": 88}})

    lathe_rec = pick_machine_recipe("lathe", prefer="lathe_spindle_blank.json")
    mill_rec = pick_machine_recipe("machine_tool", prefer="mill_machine_bed.json")
    register_item("turning_tool")
    register_item("milling_cutter")
    tabs.append({"id": "machining_lathe", "group": 4, "family": "machining",
                 "name": "车床", "spec": {"device": "lathe", "recipe": lathe_rec,
                                         "panelW": 196, "panelH": 140,
                                         "toolId": "unit_operations:turning_tool"}})
    tabs.append({"id": "machining_mill", "group": 4, "family": "machining",
                 "name": "卧式铣床", "spec": {"device": "mill", "recipe": mill_rec,
                                            "panelW": 196, "panelH": 140,
                                            "toolId": "unit_operations:milling_cutter"}})

    # ── 5. 火力发电 / 燃料电池 / 太阳能 / 光刻 ───────────────────────────
    register_item("coal")
    tabs.append({"id": "thermal_power", "group": 5, "family": "thermal",
                 "name": "火力发电", "spec": {"panelW": 196, "panelH": 190}})

    tabs.append({"id": "fuel_cell", "group": 5, "family": "fuelcell",
                 "name": "氢氧燃料电池", "spec": {"panelW": 196, "panelH": 190}})

    tabs.append({"id": "solar_pv", "group": 5, "family": "solar",
                 "name": "太阳能光伏电站", "spec": {"panelW": 180, "panelH": 108, "h": 108}})

    litho_recs = []
    for d in ALL_RECIPES:
        if d.get("type") == "unit_operations:lithography_exposure":
            ret = d.get("reticle", {}).get("item")
            waf = d.get("wafer", {}).get("item")
            res = d.get("result")
            register_item(ret)
            register_item(waf)
            register_item(res)
            litho_recs.append({"reticle": ret, "wafer": waf, "result": res,
                               "micron": re.search(r"(\d+)um", d.get("_file", "10um")).group(1)})
    # 2026-12-30 新界面「光刻机 · 投影曝光台」：208×190 面板 + 10px 缝 + 176×96 物品栏 = 208×296
    tabs.append({"id": "lithography", "group": 5, "family": "lithography",
                 "name": "光刻机", "spec": {"recipes": litho_recs, "panelW": 208, "panelH": 190, "h": 296}})

    # ── 6. 维护屏 / 研究终端 / 选气 / 智能管道 ──────────────────────────
    register_item("maintenance_kit")
    register_item("special_steel_part")
    tabs.append({"id": "computer_maintenance", "group": 6, "family": "maint",
                 "name": "计算柜维护", "spec": {"panelW": 520, "panelH": 348, "h": 348}})

    # 2026-12-30 定稿新研究界面（竖向树 / 三机分级 T0·T1·T2 / 直角正交走线 / 维护），内嵌独立文档
    tabs.append({"id": "research_terminal", "group": 6, "family": "research",
                 "name": "研究终端", "spec": {"w": 1280, "h": 720, "research": True}})

    tabs.append({"id": "smart_pipe_filter", "group": 6, "family": "fluidchoice",
                 "name": "智能流体管道过滤",
                 "spec": {"mode": "pipe", "panelW": 176, "panelH": 126, "h": 126}})

    tabs.append({"id": "gas_smart_pipe_grid", "group": 6, "family": "gasgrid",
                 "name": "智能气体管道选气",
                 "spec": {"panelW": 176, "panelH": 194, "h": 194}})

    species = parse_gas_species()
    sep_short = parse_separation_short_names()
    for s in sep_short:
        if s["id"] in species:
            s["tint"] = species[s["id"]]
        else:
            s["tint"] = "#9a9a9a"
        s["name"] = fluid_name("unit_operations:" + s["id"])
    # 18 种气体 name/short/tint
    gas_all = []
    for s in sep_short:
        gas_all.append({"id": s["id"], "short": s["short"], "tint": s["tint"], "name": s["name"]})
    # gas short lookup for pipeline grid / separator
    fluid_choices = [
        {"id": "unit_operations:coolant", "name": fluid_name("unit_operations:coolant"), "tint": "#2f9e8a"},
        {"id": "unit_operations:copper_sulfate_solution", "name": fluid_name("unit_operations:copper_sulfate_solution"), "tint": "#2d7fd0"},
        {"id": "unit_operations:sodium_chloride_solution", "name": fluid_name("unit_operations:sodium_chloride_solution"), "tint": "#7fa7c9"},
        {"id": "unit_operations:sodium_hydroxide_solution", "name": fluid_name("unit_operations:sodium_hydroxide_solution"), "tint": "#b8c95a"},
    ]
    fluid_short = {
        "unit_operations:coolant": "冷却液",
        "unit_operations:copper_sulfate_solution": "硫酸铜",
        "unit_operations:sodium_chloride_solution": "氯化钠",
        "unit_operations:sodium_hydroxide_solution": "氢氧化钠",
    }
    # 保留用到的若干语言键（js 直接读）
    lang_keys = [
        "gui.unit_operations.machine_panel.input", "gui.unit_operations.machine_panel.output",
        "gui.unit_operations.machine_panel.progress", "gui.unit_operations.machine_panel.energy",
        "gui.unit_operations.machine_panel.gas_in_fmt", "gui.unit_operations.machine_panel.gas_out_fmt",
        "gui.unit_operations.machine_panel.fluid_in_fmt", "gui.unit_operations.machine_panel.fluid_out_fmt",
        "gui.unit_operations.machine_panel.chem_fluid_in_fmt", "gui.unit_operations.machine_panel.chem_gas_in_fmt",
        "gui.unit_operations.machine_panel.chem_fluid_out_fmt", "gui.unit_operations.machine_panel.chem_gas_out_fmt",
        "gui.unit_operations.machine_panel.anode", "gui.unit_operations.machine_panel.cathode",
        "gui.unit_operations.machine_panel.electrolyte_fmt", "gui.unit_operations.machine_panel.byproduct",
        "gui.unit_operations.machine_panel.gas_accum", "gui.unit_operations.machine_panel.status",
        "gui.unit_operations.machine_panel.electrolysis.idle", "gui.unit_operations.machine_panel.electrolysis.missing",
        "gui.unit_operations.machine_panel.electrolysis.paused_fe", "gui.unit_operations.machine_panel.electrolysis.pending",
        "gui.unit_operations.machine_panel.electrolysis.running", "gui.unit_operations.machine_panel.electrolysis.waiting",
        "gui.unit_operations.machine_panel.press.fe", "gui.unit_operations.machine_panel.press.idle",
        "gui.unit_operations.machine_panel.press.input", "gui.unit_operations.machine_panel.press.output_full",
        "gui.unit_operations.machine_panel.press.stress", "gui.unit_operations.machine_panel.press.working",
        "gui.unit_operations.machine_panel.sorting.missing", "gui.unit_operations.machine_panel.sorting.paused_power",
        "gui.unit_operations.machine_panel.sorting.pending", "gui.unit_operations.machine_panel.sorting.running",
        "gui.unit_operations.machine_panel.sorting.waiting", "gui.unit_operations.machining.coolant_none",
        "gui.unit_operations.machining.coolant_water_fmt", "gui.unit_operations.machining.rpm",
        "gui.unit_operations.machining.rpm_fmt", "gui.unit_operations.machining.rpm_low",
        "gui.unit_operations.machining.rpm_none", "gui.unit_operations.machining.rpm_ok",
        "gui.unit_operations.machining.title.lathe", "gui.unit_operations.machining.title.machine_tool",
        "gui.unit_operations.machining.tool_label", "gui.unit_operations.machining.tool_none",
        "gui.unit_operations.machining.tool_uses", "gui.unit_operations.machining.tool_uses_fmt",
        "gui.unit_operations.thermal_power.burn_detail", "gui.unit_operations.thermal_power.burn_hint",
        "gui.unit_operations.thermal_power.burn_idle", "gui.unit_operations.thermal_power.burn_progress",
        "gui.unit_operations.thermal_power.burn_remaining", "gui.unit_operations.thermal_power.energy_buffer",
        "gui.unit_operations.thermal_power.fluid.empty", "gui.unit_operations.thermal_power.fluid.unknown",
        "gui.unit_operations.thermal_power.footer", "gui.unit_operations.thermal_power.fuel",
        "gui.unit_operations.thermal_power.fuel_fluid_hint", "gui.unit_operations.thermal_power.fuel_items",
        "gui.unit_operations.thermal_power.liquid_fuel", "gui.unit_operations.thermal_power.power_now",
        "gui.unit_operations.thermal_power.power_rated", "gui.unit_operations.thermal_power.status.idle",
        "gui.unit_operations.thermal_power.status.no_fuel", "gui.unit_operations.thermal_power.status.no_water",
        "gui.unit_operations.thermal_power.status.output_full", "gui.unit_operations.thermal_power.status.prefix",
        "gui.unit_operations.thermal_power.status.running", "gui.unit_operations.thermal_power.status.unformed",
        "gui.unit_operations.thermal_power.structure.pending", "gui.unit_operations.thermal_power.structure.unformed",
        "gui.unit_operations.thermal_power.title", "gui.unit_operations.thermal_power.water_tank",
        "gui.unit_operations.fuel_cell_plant.energy_buffer", "gui.unit_operations.fuel_cell_plant.footer",
        "gui.unit_operations.fuel_cell_plant.h2_tank", "gui.unit_operations.fuel_cell_plant.hint1",
        "gui.unit_operations.fuel_cell_plant.hint2", "gui.unit_operations.fuel_cell_plant.o2_tank",
        "gui.unit_operations.fuel_cell_plant.power_now", "gui.unit_operations.fuel_cell_plant.power_rated",
        "gui.unit_operations.fuel_cell_plant.stack_bar", "gui.unit_operations.fuel_cell_plant.state.fe_full",
        "gui.unit_operations.fuel_cell_plant.state.full", "gui.unit_operations.fuel_cell_plant.state.no_h2",
        "gui.unit_operations.fuel_cell_plant.state.no_o2", "gui.unit_operations.fuel_cell_plant.state.no_stress",
        "gui.unit_operations.fuel_cell_plant.state.running", "gui.unit_operations.fuel_cell_plant.state.unformed",
        "gui.unit_operations.fuel_cell_plant.state.water_full", "gui.unit_operations.fuel_cell_plant.status.fe_full",
        "gui.unit_operations.fuel_cell_plant.status.full", "gui.unit_operations.fuel_cell_plant.status.no_h2",
        "gui.unit_operations.fuel_cell_plant.status.no_o2", "gui.unit_operations.fuel_cell_plant.status.no_stress",
        "gui.unit_operations.fuel_cell_plant.status.prefix", "gui.unit_operations.fuel_cell_plant.status.running",
        "gui.unit_operations.fuel_cell_plant.status.unformed", "gui.unit_operations.fuel_cell_plant.status.water_full",
        "gui.unit_operations.fuel_cell_plant.stress", "gui.unit_operations.fuel_cell_plant.stress_right",
        "gui.unit_operations.fuel_cell_plant.structure.pending", "gui.unit_operations.fuel_cell_plant.title",
        "gui.unit_operations.fuel_cell_plant.units_right", "gui.unit_operations.fuel_cell_plant.water_tank",
        "gui.unit_operations.solar_pv_plant.battery_label", "gui.unit_operations.solar_pv_plant.power_label",
        "gui.unit_operations.solar_pv_plant.power_unit", "gui.unit_operations.solar_pv_plant.state.fe_full",
        "gui.unit_operations.solar_pv_plant.state.night", "gui.unit_operations.solar_pv_plant.state.noon",
        "gui.unit_operations.solar_pv_plant.state.occluded", "gui.unit_operations.solar_pv_plant.state.running",
        "gui.unit_operations.solar_pv_plant.state.unformed", "gui.unit_operations.solar_pv_plant.title",
        "gui.unit_operations.lithography.energy", "gui.unit_operations.lithography.energy.readout",
        "gui.unit_operations.lithography.process.none", "gui.unit_operations.lithography.process.value",
        "gui.unit_operations.lithography.progress", "gui.unit_operations.lithography.slot.output",
        "gui.unit_operations.lithography.slot.reticle", "gui.unit_operations.lithography.slot.wafer",
        "gui.unit_operations.lithography.status.exposing", "gui.unit_operations.lithography.status.no_reticle",
        "gui.unit_operations.lithography.status.ready", "gui.unit_operations.lithography.status.unformed",
        "gui.unit_operations.lithography.status.no_wafer", "gui.unit_operations.lithography.status.no_power",
        "gui.unit_operations.lithography.status.output_full",
        "gui.unit_operations.lithography.title",
        # 2026-12-30 新界面（LithographyScreen 投影曝光台）新增键
        "gui.unit_operations.lithography.header", "gui.unit_operations.lithography.footer",
        "gui.unit_operations.lithography.draw_value", "gui.unit_operations.lithography.ticks",
        "gui.unit_operations.lithography.output.empty", "gui.unit_operations.lithography.output.full",
        "gui.unit_operations.lithography.output.ready",
        "gui.unit_operations.lithography.process.readout",
        "gui.unit_operations.lithography.slot.wafer_full",
        "gui.unit_operations.lithography.chip.unformed", "gui.unit_operations.lithography.chip.no_power",
        "gui.unit_operations.lithography.chip.no_wafer", "gui.unit_operations.lithography.chip.output_full",
    ]
    lang = {k: tr(k) for k in lang_keys}
    # 全部 gas machine status / cryo 键
    for k, v in LANG_ZH.items():
        if k.startswith("tooltip.unit_operations.gas_machine.status") or \
                k.startswith("gui.unit_operations.cryo_sep.") or \
                k.startswith("tooltip.unit_operations.chemistry_pool."):
            lang[k] = v

    item_out = {}
    for iid, it in ITEMS.items():
        item_out[iid] = it

    return {
        "tabs": tabs,
        "items": item_out,
        "fluids": FLUIDS,
        "gasAll": gas_all,
        "speciesTint": species,
        "fluidChoices": fluid_choices,
        "fluidShort": fluid_short,
        "lang": lang,
        "vanillaNames": VANILLA_ZH,
        "research": {"html": build_research_doc()},
    }


def patch_fluid_panel_names(data):
    # 给内置模拟用到的已知流体名（lang 里没有的就保留 path）
    pass


def main():
    data = build_data()
    tpl = read(os.path.join(HERE, "template.html"))
    with open(os.path.join(HERE, "style.css"), encoding="utf8") as f:
        css = f.read()
    with open(os.path.join(HERE, "app.js"), encoding="utf8") as f:
        js = f.read()
    html = tpl
    html = html.replace("/*__CSS__*/", css)
    data_json = json.dumps(data, ensure_ascii=False)
    # 内嵌研究文档含 </script> 等闭标签：JSON 字符串内转义 "/"（仍合法 JSON）避免提前闭合外层 <script>
    data_json = data_json.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = html.replace("/*__DATA__*/null", data_json)
    html = html.replace("/*__JS__*/", js)
    out_path = os.path.join(HERE, "interactive.html")
    old = open(out_path, encoding="utf8").read() if os.path.exists(out_path) else None
    if old == html:
        print("unchanged:", out_path)
    else:
        with open(out_path, "w", encoding="utf8", newline="\n") as f:
            f.write(html)
        print("written:", out_path, len(html), "bytes")
    # index 说明页
    idx = INDEX_HTML
    idx_path = os.path.join(HERE, "index.html")
    old_i = open(idx_path, encoding="utf8").read() if os.path.exists(idx_path) else None
    if old_i == idx:
        print("unchanged:", idx_path)
    else:
        with open(idx_path, "w", encoding="utf8", newline="\n") as f:
            f.write(idx)
        print("written:", idx_path)
    # 总入口目录（预览/交互试玩-20261230）里的单文件副本，保持同步
    copy_to = os.path.join(os.path.dirname(HERE), "交互试玩-20261230", "其他机器GUI.html")
    if os.path.isdir(os.path.dirname(copy_to)):
        old_c = open(copy_to, encoding="utf8").read() if os.path.exists(copy_to) else None
        if old_c == html:
            print("unchanged:", copy_to)
        else:
            with open(copy_to, "w", encoding="utf8", newline="\n") as f:
                f.write(html)
            print("written:", copy_to)


INDEX_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>其他 GUI 交互模拟 · 打开说明</title>
<style>
  body{margin:0;background:#0f1215;color:#e8e4d8;font-family:"Microsoft YaHei",system-ui,sans-serif;line-height:1.7}
  .wrap{max-width:860px;margin:0 auto;padding:28px 20px 60px}
  h1{font-size:22px;color:#d9a441;margin:0 0 8px}
  a.big{display:inline-block;margin:12px 0;background:#d6a75c;color:#0d1013;font-weight:bold;padding:10px 22px;border-radius:5px;text-decoration:none;border:1px solid #733d1e}
  a.big:hover{background:#ecc883}
  code{font-family:Consolas,monospace;color:#eea055}
  li{margin:3px 0}
  .dim{color:#8a97a3;font-size:13px}
</style>
</head>
<body>
<div class="wrap">
  <h1>其他 GUI 交互模拟（2026-12-30）</h1>
  <p>本目录是「除终局奇观 6 台以外」的机器 GUI 交互模拟：单文件离线页面，双击即可在浏览器里点按 / 拖动 / 拿放。</p>
  <p><a class="big" href="interactive.html">打开 interactive.html →</a></p>
  <p class="dim">生成方式（幂等，可重复跑，第二次输出 unchanged）：</p>
  <pre><code>python 预览/其他GUI交互模拟-20261230/gen_interactive.py</code></pre>
  <p>文件说明：</p>
  <ul>
    <li><code>interactive.html</code> —— 单文件交互页（内嵌底图 / 物品贴图 / 数据 / JS）</li>
    <li><code>gen_interactive.py</code> —— 生成器：只读 Java 源码 / lang / 配方 / 物品贴图，把 <code>template.html</code> + <code>style.css</code> + <code>app.js</code> + DATA 拼成单文件</li>
    <li><code>template.html</code> / <code>style.css</code> / <code>app.js</code> —— 页面模板、样式与交互脚本源码</li>
    <li><code>assets/station_*.png</code> —— 19 工位静态美术底图（由 <code>StationGuiArt.java</code> 的 ops 用 PIL 还原）</li>
    <li>研究终端内容由生成器从 <code>预览/研究界面-20261230/</code>（定稿新研究界面：<code>index.html</code> / <code>style.css</code> / <code>app.js</code> / <code>node-icons.js</code>）读取，树数据直接由真实 <code>research_tree.json</code> + <code>zh_cn.json</code> 生成，节点图标 PNG base64 内嵌，整体作为独立文档字符串写入 <code>DATA.research.html</code>，运行时进 iframe srcdoc —— 仍是单文件离线页。</li>
  </ul>
  <p>覆盖：19 工位、8 台气体机（含深冷空分塔「分离控制」模态）、化学池 / 电解池、磁压机 / 分选机 / 车床 / 卧式铣床、火力发电 / 氢氧燃料电池 / 太阳能光伏电站 / 光刻机、计算柜维护、研究终端（定稿新研究界面：竖向树 / 三机分级 T0·T1·T2 / 传递归约显示边 / 直角正交走线 / 详情 / 队列 / 维护）、智能流体管道过滤、智能气体管道选气网格。</p>
  <p class="dim">模拟口径：坐标 / 按钮协议 / 状态字按 Java 源码在浏览器 canvas 重绘；配方与物品贴图来自工程资源；数值状态机为演示用简化，不代表真实服务端数值。</p>
</div>
</body>
</html>
"""

if __name__ == "__main__":
    main()
