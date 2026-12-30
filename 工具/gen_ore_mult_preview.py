# -*- coding: utf-8 -*-
"""
gen_ore_mult_preview.py  ——  倍矿 / 精制矿路线 配方预览 生成器（单文件、离线、0 外链）

只读：data/unit_operations/recipe/*.json、assets 图标、lang/zh_cn.json、ore_design.json
只写：预览/倍矿/index.html

运行： python -I -X utf8 工具/gen_ore_mult_preview.py
双跑逐字节一致：本脚本不读时间、不读随机、不读环境，输出仅由磁盘数据 + 固定字符串决定。
"""
import json
import os
import base64
import struct
import html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECIPE = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
ITEM_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "item")
BLOCK_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
LANG = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang", "zh_cn.json")
ORE_DESIGN = os.path.join(ROOT, "工具", "ore_design.json")
OUT_DIR = os.path.join(ROOT, "预览", "倍矿")
OUT_HTML = os.path.join(OUT_DIR, "index.html")

# 12 矿，顺序固定（按 ore_design.json 顺序）
ORE_ORDER = [
    "cassiterite", "galena", "fluorite", "pyrite", "borax", "apatite",
    "nickel", "wolframite", "ilmenite", "manganese", "cobalt", "molybdenite",
]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def b64_img(path):
    with open(path, "rb") as f:
        raw = f.read()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def png_dim(path):
    with open(path, "rb") as f:
        f.read(16)
        w, h = struct.unpack(">II", f.read(8))
    return w, h


LANGD = load_json(LANG)
DESIGN = load_json(ORE_DESIGN)
DESIGN_BY_ID = {o["id"]: o for o in DESIGN["ores"]}
VANILLA_ZH = {
    "minecraft:calcite": "方解石",
    "minecraft:water": "水",
    "minecraft:coal": "煤炭",
    "minecraft:quartz": "石英",
    "minecraft:glass": "玻璃",
}


def zh(item_id):
    """item id -> 中文名；支持 minecraft: / unit_operations: 前缀。"""
    if item_id in VANILLA_ZH:
        return VANILLA_ZH[item_id]
    key = "item." + item_id.replace(":", ".")
    if key in LANGD:
        return LANGD[key]
    short = item_id.split(":")[-1]
    for k, v in LANGD.items():
        if k.startswith("item.") and k.endswith("." + short):
            return v
    return short


def item_icon(item_id, from_block=False):
    short = item_id.split(":")[-1]
    if item_id.startswith("minecraft:"):
        return None
    folder = BLOCK_TEX if from_block else ITEM_TEX
    p = os.path.join(folder, short + ".png")
    if os.path.exists(p):
        return b64_img(p)
    other = ITEM_TEX if from_block else BLOCK_TEX
    p2 = os.path.join(other, short + ".png")
    if os.path.exists(p2):
        return b64_img(p2)
    return None


def result_list(res):
    """统一 1.20.4+ 的 results（id/count/chance）。"""
    out = []
    for r in res:
        out.append({
            "id": r.get("id", r.get("item", "")),
            "count": int(r.get("count", 1)),
            "chance": r.get("chance", None),
        })
    return out


def ingredient_list(ings):
    out = []
    for ing in ings:
        if "item" in ing:
            out.append({"kind": "item", "id": ing["item"]})
        elif "tag" in ing:
            out.append({"kind": "tag", "id": ing["tag"]})
        elif "fluid" in ing:
            out.append({"kind": "fluid", "id": ing["fluid"], "amount": ing.get("amount", 1000)})
    return out


def build_routes():
    routes = []
    for oid in ORE_ORDER:
        d = DESIGN_BY_ID[oid]
        # ---- 粉碎 ----
        crush = load_json(os.path.join(RECIPE, "ore_%s_crush.json" % oid))
        crush_inputs = ingredient_list(crush["ingredients"])
        crush_results = result_list(crush["results"])
        crush_time = crush.get("processing_time")

        # ---- 精制 ----
        refine = load_json(os.path.join(RECIPE, "refine_%s.json" % oid))
        refine_inputs = ingredient_list(refine["ingredients"])
        refine_results = result_list(refine["results"])
        refine_type = refine["type"]
        refine_heat = refine.get("heat_requirement")

        # ---- 精制后熔炼/压实 ----
        smelt = load_json(os.path.join(RECIPE, "refined_smelt_%s.json" % oid))
        if "ingredients" in smelt:
            smelt_inputs = ingredient_list(smelt["ingredients"])
        else:
            smelt_inputs = ingredient_list([smelt.get("ingredient", {})])
        smelt_results = result_list(smelt["results"] if "results" in smelt else [smelt["result"]])
        smelt_type = smelt["type"]
        smelt_heat = smelt.get("heat_requirement")
        smelt_time = smelt.get("cookingtime")

        # 精制输入的主料 = refine 的第一个 item 原料
        primary_in = None
        for ing in refine_inputs:
            if ing["kind"] in ("item", "tag"):
                primary_in = ing
                break
        # 粉碎产物中与主料匹配的那一味 → 每矿方块的期望产出
        crush_yield = 0.0
        byproducts = []
        for r in crush_results:
            if r["id"] == primary_in["id"] or r["id"].split(":")[-1] == primary_in["id"].split(":")[-1]:
                if r["chance"] is None:
                    crush_yield += r["count"]
                else:
                    crush_yield += r["count"] * r["chance"]
            else:
                byproducts.append(r)
        if crush_yield == 0.0:
            # 若主料 id 与粉碎产物不完全同名，累加第一味
            r0 = crush_results[0]
            crush_yield = r0["count"] * (1.0 if r0["chance"] is None else r0["chance"])
            byproducts = crush_results[1:]

        # 矿石单元口径：1 个主料粗矿 → refined 1 → 终产物 count
        final = smelt_results[0]
        unit_mult = float(final["count"])
        block_mult = crush_yield * unit_mult

        routes.append({
            "id": oid,
            "name": d.get("name", oid),
            "nameEn": d.get("nameEn", ""),
            "formula": d.get("formula", ""),
            "mineral": d.get("mineral", ""),
            "block_icon": item_icon("unit_operations:" + oid, from_block=True),
            "crush_file": "ore_%s_crush" % oid,
            "crush_inputs": crush_inputs,
            "crush_results": crush_results,
            "crush_time": crush_time,
            "refine_file": "refine_%s" % oid,
            "refine_type": refine_type,
            "refine_heat": refine_heat,
            "refine_inputs": refine_inputs,
            "refine_results": refine_results,
            "smelt_file": "refined_smelt_%s" % oid,
            "smelt_type": smelt_type,
            "smelt_heat": smelt_heat,
            "smelt_time": smelt_time,
            "smelt_inputs": smelt_inputs,
            "smelt_results": smelt_results,
            "primary_in": primary_in,
            "crush_yield": crush_yield,
            "byproducts": byproducts,
            "final": final,
            "unit_mult": unit_mult,
            "block_mult": block_mult,
        })
    return routes


def fmt_num(x):
    if abs(x - round(x)) < 1e-9:
        return "%d" % round(x)
    return ("%.2f" % x).rstrip("0").rstrip(".")


def icon_html(item_id, from_block=False, size=32):
    src = item_icon(item_id, from_block=from_block)
    label = html.escape(zh(item_id))
    if src:
        return '<img class="ico" width="%d" height="%d" alt="%s" src="%s">' % (size, size, label, src)
    return '<span class="ico ico-ph" style="width:%dpx;height:%dpx" title="%s"></span>' % (size, size, label)


def ingredient_chip(ing):
    if ing["kind"] == "fluid":
        name = {"minecraft:water": "水"}.get(ing["id"], zh(ing["id"]))
        return '<span class="chip fluid">%s %d mB</span>' % (html.escape(name), ing["amount"])
    if ing["kind"] == "tag":
        return '<span class="chip tag">标签 %s</span>' % html.escape(ing["id"])
    src = item_icon(ing["id"])
    ico = ('<img class="ico" width="24" height="24" alt="%s" src="%s">' % (html.escape(zh(ing["id"])), src)) if src else ""
    return '<span class="chip item">%s<span class="chip-n">%s</span></span>' % (
        ico, html.escape(zh(ing["id"])))


def output_chip(r):
    src = item_icon(r["id"])
    name = html.escape(zh(r["id"]))
    n = "×%d" % r["count"]
    pct = ""
    if r["chance"] is not None:
        pct = '<span class="pct">%s%%</span>' % fmt_num(r["chance"] * 100)
    if src:
        return ('<span class="chip out"><img class="ico" width="24" height="24" alt="%s" src="%s">'
                '%s<b>%s</b>%s</span>' % (name, src, name, n, pct))
    return '<span class="chip out">%s<b>%s</b>%s</span>' % (name, n, pct)


def build_html(routes):
    total_routes = len(routes)
    # 分桶
    # 2026-11-23 倍矿 A：5 条金属熔炼由 blasting 改 mixing（2 锭 + 1 渣），
    # 因此不能再按 smelt_type 分桶；按「首产物是不是锭」分类。
    ingot = [r for r in routes if r["final"]["id"].endswith("_ingot")]
    comp = [r for r in routes if not r["final"]["id"].endswith("_ingot")]
    metal_block = [r for r in routes if abs(r["block_mult"] - 4.0) < 1e-6]
    dust_block = [r for r in routes if abs(r["block_mult"] - 10.0) < 1e-6]

    # 计算图标总数（去重）
    icon_set = set()
    for r in routes:
        for ing in r["refine_inputs"] + r["crush_inputs"]:
            icon_set.add(ing.get("id"))
        for x in r["crush_results"] + r["refine_results"] + r["smelt_results"]:
            icon_set.add(x["id"])
        icon_set.add("unit_operations:" + r["id"])
    icon_set.discard(None)

    # ---------- 12 条路线表 ----------
    rows = []
    for r in routes:
        bx = []
        for b in r["byproducts"]:
            cnt = "" if b["count"] == 1 else "×%d" % b["count"]
            pct = (" @%.0f%%" % (b["chance"] * 100)) if b["chance"] is not None else ""
            bx.append("%s%s%s" % (html.escape(zh(b["id"])), cnt, pct))
        bytxt = "，副产 " + "、".join(bx) if bx else ""
        rows.append(
            '<tr>'
            '<td class="c-ore"><div class="orecell">%s<div><b>%s</b><span class="sub">%s</span></div></div></td>'
            '<td class="c-crush">%s<span class="sub">期望 %s 个 / 矿方块 · %s ticks%s</span></td>'
            '<td class="c-ref">%s<span class="sub">1 %s + 水 500 + 方解石 → 1 %s</span></td>'
            '<td class="c-out">%s<span class="sub"><code>%s</code></span></td>'
            '<td class="c-mul"><b>%s×</b><span class="sub">/ 矿石单元</span></td>'
            '<td class="c-mul"><b>%s×</b><span class="sub">/ 矿方块</span></td>'
            '<td class="c-id"><code>%s</code><br><code>%s</code><br><code>%s</code></td>'
            '</tr>' % (
                icon_html("unit_operations:" + r["id"], from_block=True, size=32),
                html.escape(r["name"]),
                html.escape(r["formula"] + (" · " + r["mineral"] if r["mineral"] else "")),
                icon_html(r["primary_in"]["id"], size=28),
                fmt_num(r["crush_yield"]),
                (str(r["crush_time"]) if r["crush_time"] else "—"),
                bytxt,
                icon_html(r["primary_in"]["id"], size=24),
                html.escape(zh(r["primary_in"]["id"])),
                html.escape(zh(r["refine_results"][0]["id"])),
                output_chip(r["final"]),
                html.escape(r["final"]["id"]),
                fmt_num(r["unit_mult"]),
                fmt_num(r["block_mult"]),
                r["crush_file"], r["refine_file"], r["smelt_file"],
            ))

    # ---------- 配方卡 ----------
    cards = []
    for r in routes:
        # 粉碎卡
        cin = "".join(ingredient_chip(i) for i in r["crush_inputs"])
        cout = "".join(output_chip(x) for x in r["crush_results"])
        # 精制卡
        rin = "".join(ingredient_chip(i) for i in r["refine_inputs"])
        rout = "".join(output_chip(x) for x in r["refine_results"])
        # 终处理卡
        sin = "".join(ingredient_chip(i) for i in r["smelt_inputs"])
        sout = "".join(output_chip(x) for x in r["smelt_results"])
        cards.append(
            '<article class="card" id="card-%s">'
            '<header class="card-h">%s<b>%s</b><span class="sub">%s</span></header>'
            '<div class="recipe">'
            '<div class="rc-title">粉碎 · <code>%s</code></div>'
            '<div class="rc-body"><div class="rc-io"><div class="rc-label">输入</div><div class="chips">%s</div></div>'
            '<div class="arrow">→</div>'
            '<div class="rc-io"><div class="rc-label">输出</div><div class="chips">%s</div></div></div>'
            '<div class="rc-meta"><span class="tagline">type <code>create:crushing</code></span>%s</div>'
            '</div>'
            '<div class="recipe">'
            '<div class="rc-title">精制 · <code>%s</code></div>'
            '<div class="rc-body"><div class="rc-io"><div class="rc-label">输入</div><div class="chips">%s</div></div>'
            '<div class="arrow">→</div>'
            '<div class="rc-io"><div class="rc-label">输出</div><div class="chips">%s</div></div></div>'
            '<div class="rc-meta"><span class="tagline">type <code>%s</code></span>'
            '<span class="tagline heat">%s</span></div>'
            '</div>'
            '<div class="recipe">'
            '<div class="rc-title">终处理 · <code>%s</code></div>'
            '<div class="rc-body"><div class="rc-io"><div class="rc-label">输入</div><div class="chips">%s</div></div>'
            '<div class="arrow">→</div>'
            '<div class="rc-io"><div class="rc-label">输出</div><div class="chips">%s</div></div></div>'
            '<div class="rc-meta"><span class="tagline">type <code>%s</code></span>%s%s</div>'
            '</div>'
            '</article>' % (
                r["id"],
                icon_html("unit_operations:" + r["id"], from_block=True, size=28),
                html.escape(r["name"]), html.escape(r["formula"]),
                r["crush_file"],
                cin, cout,
                ('<span class="tagline">processing_time %s ticks</span>' % r["crush_time"]) if r["crush_time"] else "",
                r["refine_file"],
                rin, rout,
                html.escape(r["refine_type"]),
                ('<span class="tagline heat">加热 heated</span>' if r["refine_heat"] == "heated" else ""),
                r["smelt_file"],
                sin, sout,
                html.escape(r["smelt_type"]),
                ('<span class="tagline heat">加热 heated</span>' if r["smelt_heat"] == "heated" else ""),
                ('<span class="tagline">cookingtime %s ticks</span>' % r["smelt_time"]) if r["smelt_time"] else "",
            ))

    # ---------- 数值账 ----------
    acct_rows = []
    for r in routes:
        kind = "产锭" if r["final"]["id"].endswith("_ingot") else (
            "产粉/矿（×4）" if r["unit_mult"] == 4 else "产精矿/氧化物（×2）")
        acct_rows.append(
            '<tr><td>%s <b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                icon_html("unit_operations:" + r["id"], from_block=True, size=22),
                html.escape(r["name"]),
                html.escape(zh(r["final"]["id"])),
                fmt_num(r["crush_yield"]),
                fmt_num(r["unit_mult"]),
                fmt_num(r["block_mult"]),
                kind,
                "毛 = 净（无同种自耗）",
            ))

    # ---------- 附录：34 条 O1 处理配方清单 ----------
    all_ore_files = sorted([f for f in os.listdir(RECIPE) if f.startswith("ore_") and f.endswith(".json")])
    groups = {"crush": [], "wash": [], "smelt": [], "to_ingot": [], "other": []}
    for f in all_ore_files:
        rid = f[:-5]
        if rid.endswith("_crush"):
            groups["crush"].append(rid)
        elif rid.endswith("_wash"):
            groups["wash"].append(rid)
        elif rid.endswith("_smelt"):
            groups["smelt"].append(rid)
        elif rid.endswith("_to_ingot"):
            groups["to_ingot"].append(rid)
        else:
            groups["other"].append(rid)
    other_desc = []
    for rid in groups["other"]:
        j = load_json(os.path.join(RECIPE, rid + ".json"))
        other_desc.append("%s（%s）" % (rid, j["type"]))
    appendix = (
        '<p class="sub">目录 <code>data/unit_operations/recipe/ore_*.json</code> 共 <b>%d</b> 条：</p>'
        '<ul class="app">'
        '<li><b>矿→粉碎 %d 条</b>：%s</li>'
        '<li><b>洗矿 %d 条</b>：%s</li>'
        '<li><b>熔炼（blasting）%d 条</b>：%s</li>'
        '<li><b>九粒合成 %d 条</b>：%s</li>'
        '<li><b>加热混合 / 其它 %d 条</b>：%s</li>'
        '</ul>' % (
            len(all_ore_files),
            len(groups["crush"]), "、".join("<code>%s</code>" % x for x in groups["crush"]),
            len(groups["wash"]), "、".join("<code>%s</code>" % x for x in groups["wash"]),
            len(groups["smelt"]), "、".join("<code>%s</code>" % x for x in groups["smelt"]),
            len(groups["to_ingot"]), "、".join("<code>%s</code>" % x for x in groups["to_ingot"]),
            len(groups["other"]), "、".join("<code>%s</code>" % x for x in other_desc),
        ))

    # ---------- 流程总览 ----------
    flow = (
        '<div class="flow">'
        '<div class="fnode"><div class="frole">矿石方块</div><div class="fdesc">c:ores/* 标签（锡石/方铅矿/镍直接吃物品）</div></div>'
        '<div class="farrow">粉碎<br><span class="sub">create:crushing</span></div>'
        '<div class="fnode"><div class="frole">粗矿 / 粉 / 矿</div><div class="fdesc">crushed_&lt;ore&gt; · dust · rock</div></div>'
        '<div class="farrow">精制<br><span class="sub">水 500 + 方解石 · 加热混合</span></div>'
        '<div class="fnode hi"><div class="frole">精制矿</div><div class="fdesc">refined_&lt;ore&gt;</div></div>'
        '<div class="farrow">熔炼 / 压实<br><span class="sub">blasting · compacting</span></div>'
        '<div class="fnode out"><div class="frole">2× / 4× 产物</div><div class="fdesc">锭 · 精矿 · 氧化物 · 粉</div></div>'
        '</div>'
    )

    # ---------- 三阶段：倍矿科技树 / 机器卡 / 关系 ----------
    # 前期、中期 = 已实装 recipe；后期 = 设计稿（不列 recipe id）
    GLYPH_PRE = (
        '<svg viewBox="0 0 120 96" class="glyph" aria-hidden="true">'
        '<rect x="12" y="16" width="96" height="34" rx="7" fill="none" stroke="var(--line)"/>'
        '<circle cx="44" cy="33" r="9" fill="none" stroke="var(--orange)" stroke-width="2"/>'
        '<circle cx="76" cy="33" r="9" fill="none" stroke="var(--orange)" stroke-width="2"/>'
        '<path d="M18 66 q11 -8 22 0 t22 0 t22 0 t22 0" fill="none" stroke="#7fa3ad" stroke-width="2"/>'
        '<path d="M18 76 q11 -8 22 0 t22 0 t22 0 t22 0" fill="none" stroke="#5d7d86" stroke-width="2"/>'
        '</svg>'
    )
    GLYPH_MID = (
        '<svg viewBox="0 0 120 96" class="glyph" aria-hidden="true">'
        '<path d="M14 20 h30 l-3 26 a12 12 0 0 1 -24 0 z" fill="none" stroke="var(--line)" stroke-width="2"/>'
        '<path d="M14 20 h30" stroke="var(--line)" stroke-width="2"/>'
        '<path d="M52 40 h14" stroke="var(--orange)" stroke-width="2"/>'
        '<path d="M66 30 h12 M66 36 h12 M66 42 h12 M66 48 h12" stroke="var(--orange)" stroke-width="2"/>'
        '<rect x="86" y="24" width="20" height="30" rx="4" fill="none" stroke="var(--line)" stroke-width="2"/>'
        '<path d="M88 58 q8 8 16 0" fill="none" stroke="#7fa3ad" stroke-width="2"/>'
        '<text x="40" y="84" font-size="9" fill="var(--rice-lo)" text-anchor="middle">盆 · 压滤 · 罐</text>'
        '</svg>'
    )
    GLYPH_LATE = (
        '<svg viewBox="0 0 120 96" class="glyph" aria-hidden="true">'
        '<rect x="12" y="26" width="10" height="46" rx="2" fill="none" stroke="var(--orange)" stroke-width="2"/>'
        '<rect x="26" y="26" width="10" height="46" rx="2" fill="none" stroke="var(--orange)" stroke-width="2"/>'
        '<rect x="40" y="26" width="10" height="46" rx="2" fill="none" stroke="var(--line)" stroke-width="2"/>'
        '<path d="M64 22 h26 v12 h-6 v12 h6 v12 h-6 v12 h6 v12 h-26 v-12 h6 v-12 h-6 v-12 h6 v-12 h-6 z" '
        'fill="none" stroke="var(--rice)" stroke-width="2"/>'
        '<path d="M104 34 l-8 14 h6 l-8 16" fill="none" stroke="#c99a45" stroke-width="2"/>'
        '<text x="32" y="86" font-size="9" fill="var(--rice-lo)" text-anchor="middle">槽阵列 · 萃取塔</text>'
        '</svg>'
    )

    STAGES = [
        {
            "num": "I", "key": "pre", "label": "前期",
            "machine": "粉碎-水选机组（选矿 / 重选近似）",
            "block": "1.75×（金属 / 精矿）· 2.00×（非金属粉）",
            "unit": "1.00×（金属：粗矿 → 1 锭）· 1.00×（非金属：粉即产物）",
            "power": "应力（粉碎轮对 / 鼓风机）", "complex": "低",
            "mats": "矿石方块；洗矿用水（鼓风机水洗）",
            "state": "已实装", "state_cls": "ok",
            "basis": "ore_*_crush ×12 + ore_*_wash ×7 + ore_*_smelt ×5 + ore_*_to_ingot ×6",
            "footprint": "粉碎轮对 ≈3×3×2；水洗槽 ≈2×1×1（示意）",
            "ports": "上料：传送带 / 漏斗 / 置物台；出料：传送带 / 机械臂；水：鼓风机水洗",
            "io": "矿石方块 → crushed_<ore> / dust / rock；洗矿 → 9 粒 / 精矿（+ 副产）",
            "unlock": "开局即可：Create 粉碎轮 + 鼓风机 + 传送带（纯应力网络）",
            "glyph": GLYPH_PRE,
            "note": "全部为现成 Create 工序，<b>不新增自定义方块</b>；洗矿是重选的近似，不把分选折进粉碎产物。",
            "machines": [
                "Create 粉碎轮对（应力，相对旋转）",
                "Create 鼓风机 + 水洗（splashing）",
                "传送带 / 漏斗 / 置物台 / 机械臂（物流）",
            ],
            "steps": [
                "采矿获得矿石方块（12 矿：铁镐 8 / 钻石镐 3 / 木镐 1）",
                "粉碎：create:crushing → 粗矿 / 粉 / 矿，期望 1.75（非金属粉 2.00）",
                "洗矿（7 矿）：create:splashing → 9 粒 = 1 锭；副产石英 / 银粒",
                "旁路：原矿直熔（5 矿）/ 九粒合成（6 矿），不经过倍矿主线",
            ],
            "byproducts": "方铅矿洗矿 15% 银粒；锡石 75% 石英；钨锰铁矿 25% 石英；磷灰石 15% 萤石粉；萤石 25% 方解石",
            "loss": "无链内同种自耗；9 粒 = 1 锭，毛 = 净；洗矿水不计入倍率",
            "real": "破碎磨矿 + 重选 / 洗矿（跳汰、摇床、螺旋）；Create 没有分选机，用「洗涤」近似",
            "status_note": "12 条粉碎、7 条洗矿、5 条原矿直熔、6 条九粒合成全部已实装",
        },
        {
            "num": "II", "key": "mid", "label": "中期",
            "machine": "焙烧-浸出-压滤-熔炼机组",
            "block": "3.50×（金属 / 精矿）· 8.00×（非金属粉）",
            "unit": "2.00×（金属 / 精矿）· 4.00×（非金属粉）",
            "power": "应力 + 热 + 流体 + 气体", "complex": "中",
            "mats": "水 500 mB + 方解石 1 / 粗料；酸 / 碱（气体线自产）；滤布（filter_cloth）；煤（焙烧旁路）",
            "state": "部分已实装 / 方案已定", "state_cls": "part",
            "basis": "refine_* ×12 + refined_smelt_* ×12（已实装）；酸 / 碱 / 滤布接入通用线 = 设计",
            "footprint": "工作盆 + 搅拌器 ≈3×3×2；压滤 = 板框压滤机 filter_press（3×2×3 正式多方块）；化学池 1×1（示意）",
            "ports": "盆上料 / 出料；流体管 + 泵进水 / 酸 / 碱；化学池输入罐接气体管网；方解石 / 煤 / 滤布走传送带 / 漏斗",
            "io": "粗矿 / 粉 + 水 500 + 方解石 → refined_<ore> → 2× 锭 / 2× 精矿 / 4× 粉",
            "unlock": "应力 + 加热（烈焰人燃烧室）+ 流体搬运（管道 / 泵）+ 方解石供给；酸 / 碱需先建气体线",
            "glyph": GLYPH_MID,
            "note": "已实装 <code>refine_*</code> 实际只吃「水 500 mB + 方解石 1」；酸 / 碱 / 滤布尚未写进通用 <code>refine_*</code>（设计待实装）。酸 / 碱已在铜（硫酸）/ 钨 / 铝 / 稀土（碱）子线实装，并由气体线自产；氧 / 氢另在锌、钼、钨子线实装。",
            "machines": [
                "Create 工作盆 + 机械搅拌器（应力）",
                "烈焰人燃烧室（加热）",
                "流体管道 + 机械泵（水 / 酸 / 碱 / 滤液）",
                "压滤：板框压滤机 filter_press（3×2×3 正式多方块，机器配方 re_filter_press）",
                "化学池 chemistry_pool（盆子类，create:mixing 复用；输入罐接气体管网）",
                "气体管网：收集室 / 气泵 / 管 / 分离器 / 储气罐 / 分气池",
            ],
            "steps": [
                "粗料：crushed_<ore> / dust / phosphate_rock（来自前期）",
                "配料：水 500 mB + 方解石 1（已实装，全部 12 条 refine_*）",
                "加热混合：create:mixing + heated → refined_<ore> 1:1",
                "熔炼 / 压实：blasting ×2 锭（5 矿）或 compacting heated ×2 精矿 / ×4 粉（7 矿）",
                "已实装子线：酸浸 purify_copper_leach；碱浸 rock_alumina / metal_tungsten_oxide；稀土酸 / 碱浸 re_*",
                "已实装配方：re_filter_press（板框压滤机 filter_press 机器配方；浸出液 1000 + 滤布 → 滤液 800 + 滤饼；160 刻 · 4800 FE · 32 SU）",
                "设计：把酸 / 碱 / 滤布接进通用 refine_* 为可选项；默认保持水 + 方解石（见 05）",
            ],
            "byproducts": "通用 refine_* / refined_smelt_* 无副产；焙烧旁路 50% 铁粒；硫铁矿 → 硫粉可回酸线",
            "loss": "水 500 mB + 方解石 1 / 精制单位；无同种金属自耗 ⇒ 毛 = 净；稀土压滤另有滤布 / 滤饼",
            "real": "焙烧 → 浸出（酸 / 碱）→ 净化 → 压滤 → 还原熔炼 / 压团（湿法 + 火法）",
            "status_note": "12 条 refine_* + 12 条 refined_smelt_* 已实装；酸 / 碱 / 滤布接入通用线 = 设计",
        },
        {
            "num": "III", "key": "late", "label": "后期",
            "machine": "电解精炼 / 溶剂萃取 / 熔盐电解机组",
            "block": "5.25×（必做）/ 7.00×（可选）",
            "unit": "3.00×（必做）/ 4.00×（可选）",
            "power": "FE（电解）+ 应力（搅拌）+ 热 / 流体 / 气体", "complex": "高",
            "mats": "电解液（硫酸铜 / 熔盐）、电极、FE、酸、O₂ / H₂ / Cl₂",
            "state": "部分已实装 / 施工规格", "state_cls": "warn",
            "basis": "electrolytic_copper / electrolytic_neodymium / electrolysis_gas 已实装；3×3×2 槽与萃取塔无方块 / 无 recipe",
            "footprint": "电解池 1×1 + 上方搅拌；未来熔盐槽 3×3×2；萃取塔 3×3×3 / 柱式（设计）",
            "ports": "FE 端子（创想附加）+ 电极插座（阳 / 阴）；电解液进 / 出；气体只经收集室；副产出口",
            "io": "精矿 / 氧化物 + 电解液 + FE → 高纯金属 + 阳极泥 / 残极 / 铁渣",
            "unlock": "FE 电网 + 气体 / 酸供给 + 电解液；大型多方块在 v1 实机通过后再评估",
            "glyph": GLYPH_LATE,
            "note": "5.25× 是<b>必做路径</b>（渣回收，现有机器的 recipe 规格）；7.00× 是<b>可选深回收</b>。两者都在 5–7× 区间内。当前已实装的是电解池（铜 / 钕）、电解产气与盆分离，<b>没有</b> 3×3×2 熔盐槽 / 萃取塔的方块与 recipe。⚠️ 电解池本身是<b>守恒精炼</b>（铜：3 沉积 + 1 残极 = 4 当量 / 板），<b>不单独产生倍率</b>；后期倍率来自渣回收，不要把电解池当倍率机。",
            "machines": [
                "电解池 electrolysis_pool（FE 64/t，250 mB / 循环，5 秒 / 循环）",
                "电解产气：氯碱 / 电解水 + 气体收集室 + 管网",
                "盆分离 re_extract_basin（v1，P507 + 硫酸加热）",
                "未来 3×3×2 熔盐电解槽（设计，无方块）",
                "未来 3×3×3 / 柱式萃取塔（设计，无方块）",
                "创想附加 FE 接线端子（createaddition）",
            ],
            "steps": [
                "精矿 / 氧化物 → 酸浸或焙烧（复用中期化学池 / 工作盆）",
                "电解精炼：electrolysis_refining → 阴极沉积 + 残极 + 阳极泥（铜已实装）",
                "溶剂萃取：re_extract_basin（P507 + 硫酸加热，稀土已实装盆分离）",
                "熔盐电解：现有电解池复用产钕（已实装）；3×3×2 槽为设计",
                "高纯金属 → 压锭 / 下游；阳极泥 → 贵金属（设计）",
            ],
            "byproducts": "阳极泥 anode_slime；残极 spent_anode；铁渣 iron_slag；硫 / 氧副产",
            "loss": "电解液 250 mB / 循环；熔盐消耗（待补）；残极回炉（设计）；阳极泥 → 贵金属（设计，无消费者）",
            "real": "铜电解精炼 / Wohlwill 金电解；P507 溶剂萃取分离稀土；熔盐电解（Hall-Héroult 类）",
            "status_note": "铜 / 钕电解、电解产气、盆分离已实装；3×3×2 熔盐槽与萃取塔 = 设计",
        },
    ]

    stage_rows = []
    for s in STAGES:
        stage_rows.append(
            '<tr>'
            '<td class="c-stage"><span class="stage stage-%s">%s</span><span class="sub">%s</span></td>'
            '<td><b>%s</b></td>'
            '<td class="c-mul"><b>%s</b></td>'
            '<td>%s</td>'
            '<td>%s</td>'
            '<td>%s</td>'
            '<td class="sub">%s</td>'
            '<td><span class="state %s">%s</span></td>'
            '</tr>' % (
                s["key"], s["num"], html.escape(s["label"]),
                html.escape(s["machine"]),
                html.escape(s["block"]),
                html.escape(s["unit"]),
                html.escape(s["power"]),
                html.escape(s["complex"]),
                html.escape(s["mats"]),
                s["state_cls"], html.escape(s["state"]),
            ))
    stage_table = (
        '<div class="tablewrap"><table class="stagetable">'
        '<thead><tr><th>阶段</th><th>机器</th><th>倍率（矿方块口径）</th><th>矿石单元口径</th>'
        '<th>动力</th><th>复杂度</th><th>关键物料</th><th>状态</th></tr></thead>'
        '<tbody>%s</tbody></table></div>'
        '<div class="stage-legend">'
        '<span><span class="state ok">已实装</span> 磁盘 recipe 可直接跑</span>'
        '<span><span class="state part">部分</span> 机器 / 配方已有一半，耗材或接线待补</span>'
        '<span><span class="state warn">设计</span> 只有目标，无方块 / 无 recipe</span>'
        '</div>'
        '<p class="sub">「矿方块口径」= 每 1 个矿石方块的总产出；「矿石单元口径」= 每 1 个粗矿 / 粉 / 矿的总产出。两者不可混用。后期两列为设计目标，待调。</p>'
        % "\n".join(stage_rows)
    )

    tech_tree = (
        '<div class="techtree">'
        '<div class="tnode pre"><div class="tbadge">I</div><div><b>前期</b>'
        '<span class="sub">粉碎-水选 · 1.75× / 2.00× 方块</span></div></div>'
        '<div class="tup"><span class="up-k">升级需</span>应力 + 加热 + 流体 + 气体</div>'
        '<div class="tnode mid"><div class="tbadge">II</div><div><b>中期</b>'
        '<span class="sub">精制-熔炼 · 3.5× / 8×</span></div></div>'
        '<div class="tup"><span class="up-k">升级需</span>FE + 电解液 + 多方块</div>'
        '<div class="tnode late"><div class="tbadge">III</div><div><b>后期</b>'
        '<span class="sub">电解 / 萃取 · 5.25× 必做 / 7.00× 可选</span></div></div>'
        '</div>'
        '<p class="sub">阶梯关系：高级机<b>不替换</b>低级机，可并行 / 回退；前期仍是所有矿石的入口，中期精制只是把粗矿再提一档，后期电解再叠加在精矿之上。</p>'
    )

    machine_cards = []
    for s in STAGES:
        machines_html = "".join(
            '<span class="chip m">%s</span>' % html.escape(x) for x in s["machines"])
        steps_html = "".join('<li>%s</li>' % html.escape(x) for x in s["steps"])
        machine_cards.append(
            '<article class="machine">'
            '<header class="m-head"><span class="stage stage-%s">%s</span><b>%s</b>'
            '<span class="state %s">%s</span></header>'
            '<div class="m-body">'
            '<div class="m-glyph">%s<div class="sub">等轴测示意 · 1m 尺度</div></div>'
            '<dl class="m-spec">'
            '<div><dt>footprint</dt><dd>%s</dd></div>'
            '<div><dt>动力</dt><dd>%s</dd></div>'
            '<div><dt>复杂度</dt><dd>%s</dd></div>'
            '<div><dt>机器清单</dt><dd><div class="chips">%s</div></dd></div>'
            '<div><dt>工序步骤</dt><dd><ol class="steps">%s</ol></dd></div>'
            '<div><dt>端口 / 物流</dt><dd>%s</dd></div>'
            '<div><dt>输入 / 输出</dt><dd>%s</dd></div>'
            '<div><dt>倍率</dt><dd><b>%s</b>（矿方块） · %s（矿石单元）</dd></div>'
            '<div><dt>副产</dt><dd>%s</dd></div>'
            '<div><dt>损耗 / 循环</dt><dd>%s</dd></div>'
            '<div><dt>现实对应</dt><dd>%s</dd></div>'
            '<div><dt>解锁条件</dt><dd>%s</dd></div>'
            '<div><dt>数据来源</dt><dd>%s</dd></div>'
            '<div><dt>状态</dt><dd>%s</dd></div>'
            '</dl>'
            '</div>'
            '<div class="m-note">%s</div>'
            '</article>' % (
                s["key"], s["num"], html.escape(s["machine"]),
                s["state_cls"], html.escape(s["state"]),
                s["glyph"],
                html.escape(s["footprint"]), html.escape(s["power"]), html.escape(s["complex"]),
                machines_html, steps_html,
                html.escape(s["ports"]), html.escape(s["io"]),
                html.escape(s["block"]), html.escape(s["unit"]),
                html.escape(s["byproducts"]), html.escape(s["loss"]), html.escape(s["real"]),
                html.escape(s["unlock"]), html.escape(s["basis"]), html.escape(s["status_note"]),
                s["note"],
            ))
    machine_cards = "\n".join(machine_cards)

    # ---------- 05 中期：现实工序 → 现有落点 ----------
    PROCESS_MAP = [
        ("破碎磨矿", "create:crushing（粉碎轮对）", "ore_*_crush ×12", "已实装", "ok"),
        ("重选 / 洗矿", "create:splashing（鼓风机 + 水）", "ore_*_wash ×7", "已实装（近似）", "ok"),
        ("氧化 / 硫酸化焙烧", "工作盆 + 加热 + 煤 / O₂",
         "ore_ilmenite_roast · ore_pyrite_roast · purify_zinc_oxide · metal_molybdenum_oxide", "已实装", "ok"),
        ("酸浸（H₂SO₄）", "化学池 / 工作盆 mixing",
         "purify_copper_leach · re_bastnasite_acid · re_sulfate_purified", "已实装（Cu / 稀土）", "ok"),
        ("碱浸 / 碱熔（NaOH）", "化学池 / 工作盆 mixing",
         "rock_alumina · metal_tungsten_oxide · re_monazite_caustic · re_purify_filtrate", "已实装（Al / W / 稀土）", "ok"),
        ("压滤", "板框压滤机 filter_press（3×2×3 正式多方块）",
         "re_filter_press", "配方已实装", "ok"),
        ("净化 / 沉淀", "工作盆 mixing + 加热",
         "re_purify_filtrate · purify_iron_sponge", "已实装（稀土 / 铁）", "ok"),
        ("精制（通用 12 矿）", "工作盆 mixing + heated",
         "refine_* ×12", "已实装（只吃水 + 方解石）", "part"),
        ("还原熔炼 / 压团", "blasting / compacting heated",
         "refined_smelt_* ×12", "已实装", "ok"),
        ("电解精炼", "电解池 electrolysis_pool（FE）",
         "electrolytic_copper · electrolytic_neodymium", "已实装（铜 / 钕）；铜阳极板待补", "part"),
        ("溶剂萃取", "盆分离 re_extract_basin（v1）/ 未来萃取塔",
         "re_extract_basin", "v1 已实装；P507 待补；塔 = 设计", "part"),
        ("熔盐电解", "现有电解池（v1）/ 未来 3×3×2 槽",
         "electrolytic_neodymium（复用池）", "部分；熔盐待补；槽 = 设计", "warn"),
    ]
    process_rows = []
    for name, machine, rid, state, cls in PROCESS_MAP:
        process_rows.append(
            '<tr><td><b>%s</b></td><td>%s</td><td><code>%s</code></td>'
            '<td><span class="state %s">%s</span></td></tr>' % (
                html.escape(name), html.escape(machine), html.escape(rid), cls, html.escape(state)))
    process_map = (
        '<div class="tablewrap"><table class="maptable">'
        '<thead><tr><th>现实工序</th><th>现有落点</th><th>实际 recipe / 接口</th><th>状态</th></tr></thead>'
        '<tbody>%s</tbody></table></div>' % "\n".join(process_rows)
    )

    # ---------- 06 气体兼容：酸 / 碱自产 ----------
    gas_flow = (
        '<div class="flow">'
        '<div class="fnode hi"><div class="frole">电解池</div><div class="fdesc">电解水产 O₂ / H₂<br>氯碱产 Cl₂ / H₂ / NaOH</div></div>'
        '<div class="farrow">收集室<br><span class="sub">GasSource</span></div>'
        '<div class="fnode"><div class="frole">气体管网</div><div class="fdesc">气泵 · 管 · 储气罐</div></div>'
        '<div class="farrow">分离<br><span class="sub">旋转填料床</span></div>'
        '<div class="fnode"><div class="frole">O₂ / H₂ / Cl₂</div><div class="fdesc">纯气</div></div>'
        '<div class="farrow">化学池<br><span class="sub">chemistry_pool</span></div>'
        '<div class="fnode out"><div class="frole">酸 / 碱</div><div class="fdesc">H₂SO₄ · NaOH · HF · H₃PO₄ · H₃BO₃</div></div>'
        '</div>'
    )
    GAS_ROWS = [
        ("氧气 O₂", "electrolysis_water", "水 + FE（电解池）", "已实装"),
        ("氢气 H₂", "electrolysis_water · chlor_alkali", "电解水 / 氯化钠溶液", "已实装"),
        ("氯气 Cl₂", "chlor_alkali", "氯化钠溶液 + FE", "已实装"),
        ("氢氧化钠溶液 NaOH", "chlor_alkali（副产）", "氯化钠溶液", "已实装"),
        ("二氧化硫 SO₂", "chem_sulfur_dioxide", "硫粉 + O₂ 1000", "已实装"),
        ("三氧化硫 SO₃", "chem_sulfur_trioxide", "SO₂ 1000 + O₂ 500", "已实装"),
        ("硫酸 H₂SO₄", "chem_sulfuric_acid", "SO₃ 1000 + 水 1000", "已实装"),
        ("氢氟酸 HF", "chem_hydrofluoric_acid", "萤石粉 ×2 + H₂SO₄ 500", "已实装"),
        ("磷酸 H₃PO₄", "chem_phosphoric_acid", "磷矿 ×2 + H₂SO₄ 500", "已实装"),
        ("硼酸 H₃BO₃", "chem_boric_acid", "硼砂粉 ×2 + H₂SO₄ 500", "已实装"),
    ]
    gas_rows = []
    for name, rid, inp, state in GAS_ROWS:
        gas_rows.append(
            '<tr><td><b>%s</b></td><td><code>%s</code></td><td>%s</td>'
            '<td><span class="state ok">%s</span></td></tr>' % (
                html.escape(name), html.escape(rid), html.escape(inp), html.escape(state)))
    gas_block = (
        gas_flow
        + '<div class="tablewrap" style="margin-top:14px"><table class="maptable">'
        '<thead><tr><th>产物</th><th>实际 recipe</th><th>输入</th><th>状态</th></tr></thead>'
        '<tbody>%s</tbody></table></div>' % "\n".join(gas_rows)
        + '<div class="tip sub"><b>2026-11-23 气体兼容：</b>蚀刻 / 氧化 / 去胶三站与 <code>chemistry_pool</code> 输入罐已登记气体能力，'
        '自建气体管网的 O₂ / Cl₂ 可直接进机器；<b>电解池本身不挂气体能力</b>，池内积气只能经气体收集室。'
        '因此中期酸浸 / 碱浸不再是纸上路线：H₂SO₄、NaOH、HF、H₃PO₄、H₃BO₃ 都有实际 recipe。'
        '缺的是把这些酸 / 碱接进 12 条通用 <code>refine_*</code>（默认不接，见 07），以及 B 后续的 P507 生产配方（见 06）。</div>'
        '<div class="box" style="margin-top:14px"><h3>实际吃气 / 吃碱的机器（已实装）</h3>'
        '<ul class="gaslist">'
        '<li><b>蚀刻站 ETCH</b>：<code>fab_etch_*</code> 吃 Cl₂（气体能力，背面气口）。</li>'
        '<li><b>氧化站 FURNACE</b>：<code>fab_oxidize_wafer</code> 吃 O₂（右面气口）。</li>'
        '<li><b>去胶站 STRIP</b>：<code>fab_strip_*</code> 吃 O₂（右面气口）。</li>'
        '<li><b>化学池 chemistry_pool</b>：输入罐接气体管网；<code>chem_sulfur_dioxide</code> / <code>chem_sulfur_trioxide</code> / <code>chem_sulfuric_acid</code> / <code>metal_molybdenum_oxide</code> / <code>purify_zinc_oxide</code> 吃 O₂ / SO₂ / SO₃。</li>'
        '<li><b>氢还原</b>：<code>metal_tungsten_powder</code> / <code>metal_molybdenum_powder</code> 吃 H₂。</li>'
        '<li><b>显影 / 碱浸</b>：<code>fab_develop_*</code>、<code>rock_alumina</code>、<code>metal_tungsten_oxide</code>、<code>re_monazite_caustic</code> 吃 NaOH 溶液（液体，非气体）。</li>'
        '<li class="sub">清洗 / 显影 / 抛光等液体站不向气体管暴露；电解池也不暴露，池内积气只经收集室。</li>'
        '</ul></div>'
    )

    # ---------- 07 阶梯与旁路 ----------
    stage_relation = (
        '<div class="grid2">'
        '<div class="box"><h3>不是三条互斥线，是一条升级阶梯</h3>'
        '<ul class="def">'
        '<li><b>前期</b>（粉碎-水选）：便宜、无热无酸、只要应力；1.75× 矿方块 / 1.00× 矿石单元。玩家<b>可以一直停在前期</b>。</li>'
        '<li><b>中期</b>（焙烧-浸出-压滤-熔炼）：要酸 / 碱、方解石、滤布与<b>热 + 流体 + 气体</b>；金属 / 精矿到 3.50× 矿方块（2.00× 单元），非金属粉到 8.00×（4.00× 单元）。</li>'
        '<li><b>后期</b>（电解 / 萃取 / 熔盐）：要 <b>FE + 电解液 + 多方块 + 酸 / 气体 + 副产</b>；必做渣回收 5.25× 矿方块（3.00× 单元），可选深回收 7.00×（4.00× 单元），<b>目前是施工规格</b>。</li>'
        '</ul></div>'
        '<div class="box"><h3>旁路保留（不是废线）</h3>'
        '<ul class="def">'
        '<li><b>钨 / 钼洗矿直出精矿</b>：<code>ore_wolframite_wash</code> → 钨精矿；<code>ore_molybdenite_wash</code> → 钼精矿。</li>'
        '<li><b>钛 / 硫焙烧</b>：<code>ore_ilmenite_roast</code> → TiO₂；<code>ore_pyrite_roast</code> → 硫粉（回酸线）。</li>'
        '<li><b>锡 / 铅 / 镍 / 锰 / 钴</b>：原矿直熔 <code>ore_*_smelt</code> + 九粒合成 <code>ore_*_to_ingot</code>，不强制走倍矿。</li>'
        '<li><b>原版铁 / 铜 / 锌提纯</b>：<code>purify_*</code> 独立于 12 矿；铁用煤 + 方解石直接还原，铜用硫酸浸出，锌用氧气焙烧——全部已实装。</li>'
        '<li><b>稀土 v1</b>：<code>re_*</code> 走酸 / 碱 / 压滤 / 盆分离 / 电解，不依赖通用 refine_*。</li>'
        '</ul></div>'
        '</div>'
        '<div class="tip sub"><b>升级不替换：</b>高级机器只是提高单位矿石的产出上限；前期机仍然有效，可并行运行，也可在缺酸 / 缺电时回退。不存在「建了中期就必须拆前期」。</div>'
    )

    # ---------- 01 口径 ----------
    scope_block = (
        '<div class="grid2">'
        '<div class="box"><h3>矿石单元 / 毛 / 净</h3>'
        '<ul class="def">'
        '<li><b>矿石单元</b> = 1 个粗矿 / 粉 / 矿（<code>crushed_&lt;ore&gt;</code>、<code>*_dust</code>、<code>phosphate_rock</code>），≈ 1 个矿石（烧出来正好 1 锭当量）。</li>'
        '<li><b>毛倍率</b> = 链末可计量产物 ÷ 矿石单元输入（<b>不扣</b>链内自耗的同种产物）。</li>'
        '<li><b>净倍率</b> = 毛倍率 − 链内自耗同种产物 ÷ 矿石单元。</li>'
        '<li>本工程 12 条精制线消耗水与方解石，<b>不回头吃同种矿 / 锭</b> ⇒ <b>毛 = 净</b>。</li>'
        '</ul></div>'
        '<div class="box"><h3>两个口径，别混</h3>'
        '<ul class="def">'
        '<li><b>矿石单元口径</b>：1 个粗矿 → 精制 1:1 → 终产物 N 个 ⇒ 倍率 = N（金属 2.00×，粉 / 矿 4.00×）。</li>'
        '<li><b>矿方块口径</b>：1 个矿石方块经 Create 粉碎得期望产出，再 × N（金属 1.75 × 2 = 3.50×；粉 / 矿 2 × 4 = 8.00×）。</li>'
        '<li>对照表（原版 / Create / IE）都是<b>矿方块口径</b>；本页两列分开写。</li>'
        '</ul></div>'
        '</div>'
        '<h3>三阶段倍率换算（相对谁）</h3>'
        '<div class="tablewrap"><table class="cmptable">'
        '<thead><tr><th>阶段</th><th>矿方块口径</th><th>相对谁</th><th>矿石单元口径</th><th>相对谁</th><th>换算</th><th>状态</th></tr></thead>'
        '<tbody>'
        '<tr><td><span class="stage stage-pre">I</span> 前期（金属 / 精矿）</td><td class="c-mul"><b>1.75×</b></td>'
        '<td>1 矿石方块 vs 原版 1 锭</td><td class="c-mul"><b>1.00×</b></td><td>1 粗矿 vs 1 锭</td>'
        '<td>1.75 × 1.00</td><td><span class="state ok">已实装</span></td></tr>'
        '<tr><td><span class="stage stage-pre">I</span> 前期（非金属粉）</td><td class="c-mul"><b>2.00×</b></td>'
        '<td>1 矿石方块 vs 1 份粉 / 矿</td><td class="c-mul"><b>1.00×</b></td><td>1 份粉 vs 1 份粉</td>'
        '<td>2.00 × 1.00</td><td><span class="state ok">已实装</span></td></tr>'
        '<tr><td><span class="stage stage-mid">II</span> 中期（金属 / 精矿）</td><td class="c-mul"><b>3.50×</b></td>'
        '<td>1 矿石方块 vs 原版 1 锭 / 精矿</td><td class="c-mul"><b>2.00×</b></td><td>1 粗矿 vs 2 锭 / 精矿</td>'
        '<td>1.75 × 2.00</td><td><span class="state ok">已实装</span></td></tr>'
        '<tr><td><span class="stage stage-mid">II</span> 中期（非金属粉）</td><td class="c-mul"><b>8.00×</b></td>'
        '<td>1 矿石方块 vs 1 份粉 / 矿</td><td class="c-mul"><b>4.00×</b></td><td>1 份粉 vs 4 份粉</td>'
        '<td>2.00 × 4.00</td><td><span class="state ok">已实装</span></td></tr>'
        '<tr><td><span class="stage stage-late">III</span> 后期（施工规格）</td><td class="c-mul"><b>5.25× 必做 / 7.00× 可选</b></td>'
        '<td>1 矿石方块 vs 原版 1 锭</td><td class="c-mul"><b>3.00× / 4.00×</b></td><td>1 粗矿 vs 3–4 锭</td>'
        '<td>1.75 × (3.00 / 4.00)</td><td><span class="state warn">未实装</span></td></tr>'
        '</tbody></table></div>'
        '<div class="tip sub"><b>旧工程 4.00 不要混：</b>旧工程 <code>mc-ore-multiplication.md</code> 的 4.00 是'
        '<b>矿石单元净倍率</b>（1 粗矿 → 4 成品），折算到矿方块 ≈ 4.00 × 1.75 = <b>7.00×</b>。'
        '本工程后期上限 7× 与它对齐；中期 3.50× 是<b>初版数值</b>，不是 4.00。不要把旧工程的 4.00 当成本工程已实装。</div>'
    )

    # ---------- 11 待补 / 待实装 ----------
    GAP_ROWS = [
        ("滤布", "unit_operations:filter_cloth", "仅被 re_filter_press（板框压滤机）消耗；有生产配方 filter_cloth（string + wool）",
         "稀土压滤线无法持续运行", "待补：织布配方（羊毛 / 线）或先用现有过滤件替代（需改配方）", "warn"),
        ("P507 萃取剂", "unit_operations:p507_extractant", "仅被 re_extract_basin 消耗，<b>无生产配方</b>",
         "稀土分离无法持续运行", "待补：有机合成线；再生 / spent_extractant 也待定", "warn"),
        ("熔盐", "unit_operations:molten_salt", "仅被 electrolytic_neodymium 作电解液，<b>无生产配方</b>",
         "钕电解断料", "待补：盐 + 加热（工作盆 mixing heated）最直接", "warn"),
        ("铜阳极板", "unit_operations:copper_anode", "仅被 electrolytic_copper 作阳极，<b>无生产配方</b>",
         "铜电解精炼断料", "待补：粗铜压实（create:compacting heated）；不要新造电解出口", "warn"),
        ("通用 refine_* 的酸 / 碱 / 滤布", "refine_* ×12", "实际只吃水 500 + 方解石 1",
         "中期概念里的酸 / 碱 / 滤布未进通用线", "设计：酸 / 碱已能自产，先接进 refine_*；滤布待补", "part"),
        ("3×3×2 熔盐电解槽", "—", "设计保留，<b>无方块 / 无 recipe</b>",
         "后期 5–7× 的电解段未落地", "设计：v1 先复用现有 electrolysis_pool；大型机器实机通过后再评估", "warn"),
        ("3×3×3 / 柱式萃取塔", "—", "设计保留；v1 用盆分离 re_extract_basin",
         "多级萃取效率未落地", "设计：先实机 v1", "warn"),
        ("分选机（重选 / 筛分）", "—", "Create 只有粉碎轮，没有分选；洗矿是近似",
         "低品位岩石富集的提纯段不完整", "设计：摇床 / 筛分机待评估；<b>不把分选折进粉碎产物</b>", "warn"),
        ("低品位岩石富集线", "—", "刷石机 → 石头 → 粉碎 → 分选 → 提纯，<b>未实装</b>",
         "无限原料 + 极低收率的目标未落地", "设计：依赖分选机；与倍矿三阶段分开评估", "warn"),
        ("高纯铜 / 铁 / 锌锭", "high_purity_*", "已产出，<b>无消费者</b>",
         "死端（不影响倍矿主线，但占物品表）", "待接下游或标为过渡件", "part"),
        ("阳极泥 / 残极", "anode_slime · spent_anode", "电解池已产出，<b>无消费者</b>",
         "贵金属线未接", "设计：阳极泥 → 贵金属；残极回炉", "warn"),
    ]
    gap_rows = []
    for name, iid, status, impact, plan, cls in GAP_ROWS:
        gap_rows.append(
            '<tr><td><b>%s</b></td><td><code>%s</code></td><td>%s</td><td>%s</td>'
            '<td class="sub">%s</td></tr>' % (
                html.escape(name), html.escape(iid), status, html.escape(impact), html.escape(plan)))
    gap_block = (
        '<div class="tablewrap"><table class="maptable">'
        '<thead><tr><th>对象</th><th>id</th><th>现状（磁盘事实）</th><th>影响</th><th>建议 / 设计落点</th></tr></thead>'
        '<tbody>%s</tbody></table></div>' % "\n".join(gap_rows)
        + '<p class="gap-note">以上均按磁盘 recipe 实际引用统计（“无生产配方” = 全 recipe 目录中没有任何文件把它写进 results / products）。'
        '未实装项一律标“设计”，不编造 recipe id。</p>'
    )

    # ---------- 02 前期流程 ----------
    flow_pre = (
        '<div class="flow">'
        '<div class="fnode"><div class="frole">矿石方块</div><div class="fdesc">12 矿（9 条走 c:ores/* 标签 + 锡石/方铅矿/镍 3 条吃明确物品）</div></div>'
        '<div class="farrow">粉碎<br><span class="sub">1.75×（金属）· 2×（粉）</span></div>'
        '<div class="fnode hi"><div class="frole">粗矿 / 粉 / 矿</div><div class="fdesc">crushed_&lt;ore&gt; · dust · rock</div></div>'
        '<div class="farrow">洗矿 / 直熔<br><span class="sub">×1.00 · 9 粒 = 1 锭</span></div>'
        '<div class="fnode out"><div class="frole">锭 / 粉（1.00× 单元）</div><div class="fdesc">+ 石英 / 银粒副产</div></div>'
        '</div>'
    )

    # ---------- 08-10 路线表 / 配方卡 / 数值账 ----------
    routes_table = (
        '<div class="tablewrap"><table>'
        '<thead><tr><th>矿石</th><th>粉碎产出（每方块）</th><th>精制</th><th>终产物</th>'
        '<th>/ 矿石单元</th><th>/ 矿方块</th><th>recipe id</th></tr></thead>'
        '<tbody>%s</tbody></table></div>' % "\n".join(rows)
    )
    recipe_cards = '<div class="cards">%s</div>' % "\n".join(cards)

    accounts_block = (
        '<div class="tablewrap"><table>'
        '<thead><tr><th>矿石</th><th>终产物</th><th>粉碎期望</th><th>/ 矿石单元</th>'
        '<th>/ 矿方块</th><th>类别</th><th>毛 / 净</th></tr></thead>'
        '<tbody>%s</tbody></table></div>' % "\n".join(acct_rows)
        + '<div class="grid2" style="margin-top:14px">'
        '<div class="box"><h3>总体</h3><ul class="def">'
        '<li>共 <b>%d</b> 条精制路线：<b>%d</b> 条产锭（<b>mixing ×2 + 1 渣</b>；A 已实装），<b>%d</b> 条产精矿 / 氧化物 / 硫粉（compacting ×2），<b>%d</b> 条产自身粉 / 矿（compacting ×4）。</li>'
        '<li>金属 &amp; 精矿线：矿方块口径 <b>4.00×</b>、矿石单元口径 <b>2.00×</b>（%d 条）。</li>'
        '<li>非金属粉线：矿方块口径 <b>10.00×</b>、矿石单元口径 <b>4.00×</b>（%d 条：磷灰石 / 硼砂 / 萤石）。</li>'
        '<li class="sub">上述为<b>初版数值</b>；用户 2026-11-23 明确「具体配方微调留给后面」。若后续按旧工程 4.00 净倍率对齐，应改精制 / 熔炼的 count，而非本页结构。</li>'
        '</ul></div>'
        '<div class="box"><h3>口径对照（参考，非本工程实测）</h3><ul class="def">'
        '<li>原版（矿石方块 → 1 锭）：<b>1.00×</b></li>'
        '<li>Create 矿石方块口径（crushing → 1.75 粗矿 → 1 锭）：<b>1.75×</b>（深板岩 2.25×）</li>'
        '<li>Create 原料口径（splashing 粗矿 = 9 粒 = 1 锭）：<b>1.00×</b></li>'
        '<li>Immersive Engineering（粉碎 / 电弧炉）：<b>2.00×</b></li>'
        '<li>本工程<b>A 已实装</b>：共享前期 2.00 / 2.50；中期金属线 <b>4.00×</b>、非金属粉 <b>10.00×</b>；后期渣回收 <b>6.00× / 3.00×</b></li>'
        '<li>旧工程 4.00（矿石单元净倍率）折算矿方块：<b>≈7.00×</b>（参考，本工程未实装）</li>'
        '</ul>'
        '<p class="sub">对照值摘自工程记忆 <code>mc-ore-multiplication.md §五</code>，本工程未复测；仅作尺度参照，且均为「矿方块口径」。</p>'
        '</div></div>' % (
            total_routes, len(ingot), len(comp) - len(dust_block), len(dust_block),
            len(metal_block), len(dust_block),
        )
    )

    findings_block = (
        '<div class="note">'
        '<h3>核对结论 / 已发现差异（不掩盖）</h3>'
        '<ul class="def">'
        '<li><b>三阶段数据归属：</b>前期 = 实际 <code>ore_*_crush</code>（12）+ <code>ore_*_wash</code>（7）+ 直熔（5）+ 九粒（6）；'
        '中期 = 实际 <code>refine_*</code>（12）+ <code>refined_smelt_*</code>（12）；'
        '<b>后期 = 部分已实装（电解池 / 电解产气 / 盆分离）+ 施工规格</b>（渣回收 5.25× 必做 / 7.00× 可选，未实装）。</li>'
        '<li><b>中期物料差异：</b>阶段表「关键物料」含酸 / 碱 / 滤布，但已实装通用 <code>refine_*</code> 实际只吃「水 500 mB + 方解石」——'
        '酸 / 碱已在铜（硫酸）/ 钨 / 铝 / 稀土（碱）子线实装（<code>purify_copper_leach</code>、<code>rock_alumina</code>、<code>metal_tungsten_oxide</code>、<code>re_*</code>），'
        '锌 / 钼 / 钨另用 O₂ / H₂；<b>默认不接进 12 条通用 refine_*</b>（见 05）。'
        '滤布 / P507 / 熔盐 / 铜阳极板当前磁盘无生产配方；本施工图在 04 给出可实装方案，实装后此项不再成立。</li>'
        '<li>12 条 <code>refine_*</code> 全部为 <code>create:mixing</code> + <code>heated</code>，输入固定为「粗料 + 水 500 + 方解石 1」，输出 1 个 <code>refined_*</code>。</li>'
        '<li><b>3 条精制输入不是 <code>crushed_&lt;ore&gt;</code>：</b>磷灰石用 <code>phosphate_rock</code>、硼砂用 <code>borax_dust</code>、萤石用 <code>fluorite_dust</code>（这 3 矿粉碎直接产粉 / 矿）。</li>'
        '<li>12 条 <code>refined_smelt_*</code>：<b>5 条 blasting ×2 锭</b>（锡 / 铅 / 镍 / 锰 / 钴），'
        '<b>7 条 compacting heated</b>（4 条 ×2 精矿 / 氧化物 / 硫粉，3 条 ×4 自身粉 / 矿）。</li>'
        '<li>非金属 3 条（磷灰石 / 硼砂 / 萤石）的精制终产物与精制输入同名（粉 / 矿 → 精制 → 4× 同粉 / 矿），属「自倍产」而非换金属。</li>'
        '<li>旁路：钨 / 钼 <code>*_wash</code> 粗矿直接洗出精矿；钛 / 硫 <code>*_roast</code>（mixing heated）从原矿直出氧化物 / 硫粉；'
        '锡 / 铅 / 镍 / 锰 / 钴另有 <code>*_smelt</code>（原矿 blasting 1 锭）与 <code>*_to_ingot</code>（9 粒合成）。</li>'
        '<li><b>气体：</b>O₂ / H₂ / Cl₂ / NaOH 来自电解池（<code>electrolysis_water</code> / <code>chlor_alkali</code>）；'
        'SO₂ / SO₃ / H₂SO₄ / HF / H₃PO₄ / H₃BO₃ 都有实际 <code>chem_*</code> recipe。'
        '电解池本身不挂气体能力，只能经收集室；化学池输入罐与蚀刻 / 氧化 / 去胶三站已接自建气体管网（2026-11-23 补丁）。</li>'
        '<li>未发现缺失的 <code>refine_*</code> / <code>refined_smelt_*</code>：12 矿各一对齐全；未引用不存在的 recipe id。</li>'
        '</ul></div>'
    )

    source_files = (
        "、".join("<code>%s.json</code>" % r["crush_file"] for r in routes) + "；" +
        "、".join("<code>%s.json</code>" % r["refine_file"] for r in routes) + "；" +
        "、".join("<code>%s.json</code>" % r["smelt_file"] for r in routes)
    )

    # ================= 施工图（可实装规格；当前磁盘尚未落盘） =================

    def pill(state, cls):
        return '<span class="state %s">%s</span>' % (cls, state)

    def table(headers, rows, cls="maptable"):
        th = "".join("<th>%s</th>" % h for h in headers)
        body = "\n".join(
            "<tr>" + "".join("<td>%s</td>" % c for c in row) + "</tr>" for row in rows)
        return ('<div class="tablewrap"><table class="%s"><thead><tr>%s</tr></thead>'
                '<tbody>%s</tbody></table></div>' % (cls, th, body))

    # ---------- 03 逐阶段施工图 ----------
    PRE_ROWS = [
        ["粉碎（金属 9 矿）", "<code>ore_&lt;ore&gt;_crush</code> ×9", "<code>create:crushing</code>",
         "<code>#c:ores/&lt;metal&gt;</code> ×1",
         "1× <code>crushed_&lt;ore&gt;</code> + 75% 额外（期望 1.75）", "200–220", "应力",
         "Create 粉碎轮对；矿方块走传送带 / 漏斗，粗矿出料", pill("已实装", "ok")],
        ["粉碎（非金属 3 矿）", "<code>ore_borax_crush</code> · <code>ore_apatite_crush</code> · <code>ore_fluorite_crush</code>",
         "<code>create:crushing</code>", "<code>#c:ores/boron|phosphorus|fluorite</code> ×1",
         "2× <code>borax_dust</code> / <code>phosphate_rock</code> / <code>fluorite_dust</code>（+ 概率副产）",
         "200–210", "应力", "同上", pill("已实装", "ok")],
        ["洗矿（7 矿）", "<code>ore_&lt;ore&gt;_wash</code> ×7", "<code>create:splashing</code>",
         "<code>#c:raw_materials/&lt;metal&gt;</code> 或 1× <code>crushed_&lt;ore&gt;</code>",
         "9× 粒 + 副产（银 / 石英）", "200", "应力 + 水",
         "鼓风机 + 水洗槽；粗矿进，粒 / 精矿出", pill("已实装", "ok")],
        ["原矿直熔（旁路 5 矿）", "<code>ore_&lt;ore&gt;_smelt</code> ×5", "<code>minecraft:blasting</code>",
         "<code>#c:raw_materials/&lt;metal&gt;</code> ×1", "1× 锭", "100–110", "炉燃料",
         "熔炉；不经过倍矿主线", pill("已实装", "ok")],
        ["九粒合成（旁路 6 矿）", "<code>ore_&lt;ore&gt;_to_ingot</code> ×6", "<code>minecraft:crafting_shaped</code>",
         "9× 粒（tag）", "1× 锭", "—", "—", "工作台 / 机械合成", pill("已实装", "ok")],
        ["钛 / 硫焙烧（旁路）", "<code>ore_ilmenite_roast</code> · <code>ore_pyrite_roast</code>",
         "<code>create:mixing</code> + <code>heated</code>", "1× 原矿 tag + 1× <code>minecraft:coal</code>",
         "<code>titanium_dioxide</code> / <code>sulfur_dust</code> 1 + 50% 铁粒", "—", "加热",
         "工作盆 + 搅拌器 + 烈焰人燃烧室", pill("已实装", "ok")],
        ["钨 / 钼洗矿（旁路）", "<code>ore_wolframite_wash</code> · <code>ore_molybdenite_wash</code>",
         "<code>create:splashing</code>", "1× <code>crushed_&lt;ore&gt;</code>",
         "1× <code>tungsten_concentrate</code> / <code>molybdenum_concentrate</code>", "200", "应力 + 水",
         "鼓风机 + 水洗槽", pill("已实装", "ok")],
    ]
    MID_ROWS = [
        ["精制（12 矿）", "<code>refine_&lt;ore&gt;</code> ×12", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>crushed_&lt;ore&gt;</code> / dust / <code>phosphate_rock</code> + 500 mB <code>minecraft:water</code> + 1× <code>minecraft:calcite</code>",
         "1× <code>refined_&lt;ore&gt;</code>", "未写（建议补 100）", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人；水经管道 / 泵，方解石走带 / 漏斗", pill("已实装", "ok")],
        ["金属熔炼（5 矿，改）", "<code>refined_smelt_&lt;ore&gt;</code> ×5（锡 / 铅 / 镍 / 锰 / 钴）",
         "<b>改</b> <code>create:mixing</code> + <code>heated</code>",
         "1× <code>refined_&lt;ore&gt;</code> + 1× <code>minecraft:coal</code>",
         "2× 锭 + 1× <code>smelt_slag_&lt;ore&gt;</code>", "120（建议）", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人；煤走带，渣走带 / 漏斗", pill("需改配方", "part")],
        ["精矿 / 氧化物 / 硫（4 矿）", "<code>refined_smelt_&lt;ore&gt;</code> ×4（钨 / 钼 / 钛 / 硫）",
         "<code>create:compacting</code> + <code>heated</code>", "1× <code>refined_&lt;ore&gt;</code>",
         "2× <code>tungsten_concentrate</code> / <code>molybdenum_concentrate</code> / <code>titanium_dioxide</code> / <code>sulfur_dust</code>",
         "—", "应力 + 热", "工作盆 + 压床", pill("已实装", "ok")],
        ["非金属粉（3 矿）", "<code>refined_smelt_&lt;ore&gt;</code> ×3（磷灰石 / 硼砂 / 萤石）",
         "<code>create:compacting</code> + <code>heated</code>", "1× <code>refined_&lt;ore&gt;</code>",
         "4× <code>phosphate_rock</code> / <code>borax_dust</code> / <code>fluorite_dust</code>",
         "—", "应力 + 热", "工作盆 + 压床", pill("已实装", "ok")],
        ["酸浸（子线）", "<code>purify_copper_leach</code> · <code>re_bastnasite_acid</code> · <code>re_sulfate_purified</code>",
         "<code>create:mixing</code> + <code>heated</code>", "粗矿 / 稀土精矿 + 500 mB <code>sulfuric_acid</code>（+ 水）",
         "<code>copper_sulfate_solution</code> / 稀土中间液", "100–1000", "应力 + 热 + 气体",
         "化学池 / 工作盆；酸经管道 / 泵，气体经自建管网", pill("已实装", "ok")],
        ["碱浸（子线）", "<code>rock_alumina</code> · <code>metal_tungsten_oxide</code> · <code>re_monazite_caustic</code> · <code>re_purify_filtrate</code>",
         "<code>create:mixing</code> + <code>heated</code>", "铝土 / 钨精矿 / 稀土 + 500 mB <code>sodium_hydroxide_solution</code>",
         "氧化铝 / 氧化钨 / 稀土中间液", "—", "应力 + 热", "化学池 / 工作盆", pill("已实装", "ok")],
        ["压滤（稀土）", "<code>re_filter_press</code>", "<code>unit_operations:machine_recipe</code>",
         "1000 mB <code>rare_earth_leachate</code> + 1× <code>filter_cloth</code>",
         "800 mB <code>rare_earth_filtrate</code> + 1× <code>filter_cake</code>", "160", "应力 32 SU + 电 4800 FE",
         "板框压滤机 filter_press（3×2×3 正式多方块）；矿浆经泵，滤布 / 滤饼走带", pill("已实装", "ok")],
    ]
    LATE_ROWS = [
        ["渣回收（必做，5 矿）", "<code>late_slag_recover_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>smelt_slag_&lt;ore&gt;</code> + 250 mB <code>sulfuric_acid</code> + 1× <code>minecraft:coal</code>",
         "1× 锭 + 1× <code>leach_residue</code>", "160", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人；渣 / 煤走带，酸经泵", pill("需新配方", "part")],
        ["渣深回收（可选，5 矿）", "<code>late_deep_recover_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>smelt_slag_&lt;ore&gt;</code> + 500 mB <code>sulfuric_acid</code> + 2× <code>minecraft:coal</code>",
         "2× 锭 + 2× <code>leach_residue</code>", "240", "应力 + 热", "同上", pill("可选", "warn")],
        ["尾矿处置", "<code>leach_residue_disposal</code>", "<code>create:compacting</code>",
         "1× <code>leach_residue</code> + 250 mB <code>minecraft:water</code>", "1× <code>minecraft:gravel</code>",
         "80", "应力", "工作盆 + 压床；残渣走带", pill("需新配方", "part")],
        ["铜电解（已实装）", "<code>electrolytic_copper</code>", "<code>unit_operations:electrolysis_refining</code>",
         "1× <code>copper_anode</code> + 250 mB <code>copper_sulfate_solution</code> + 6400 FE",
         "3× <code>electrolytic_copper</code> + 1× <code>spent_anode</code> + 1× <code>anode_slime</code>", "100（5 秒）", "FE 64/t",
         "电解池；阳极 / 阴极插槽，FE 端子，电解液经管道", pill("已实装", "ok")],
        ["钕电解（已实装）", "<code>electrolytic_neodymium</code>", "<code>unit_operations:electrolysis_refining</code>",
         "1× <code>neodymium_oxide</code> + 250 mB <code>molten_salt</code> + 6400 FE",
         "1× <code>neodymium_metal</code> + 1× <code>iron_slag</code>", "100（5 秒）", "FE 64/t",
         "电解池；电极插槽 + FE 端子", pill("已实装", "ok")],
        ["电解产气（已实装）", "<code>electrolysis_water</code> · <code>chlor_alkali</code>", "<code>unit_operations:electrolysis_gas</code>",
         "250 mB 水 / <code>sodium_chloride_solution</code> + 6400 FE（每循环）", "O₂ / H₂ / Cl₂ 混合气（NaOH 副产）", "100", "FE 64/t",
         "电解池 → 气体收集室 → 管网", pill("已实装", "ok")],
        ["盆分离（已实装）", "<code>re_extract_basin</code>", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>rare_earth_sulfate</code> + 1× <code>p507_extractant</code> + 500 mB <code>sulfuric_acid</code>",
         "1× <code>cerium_oxide</code> + 60% <code>neodymium_oxide</code> + 50% <code>lanthanum_oxide</code> + 15% <code>rare_earth_phosphor</code>",
         "120", "应力 + 热", "工作盆 + 搅拌器；P507 / 酸走带 / 泵", pill("已实装", "ok")],
        ["未来熔盐槽 / 萃取塔", "—", "—", "—", "—", "—", "FE / 应力",
         "3×3×2 熔盐电解槽 / 3×3×3 柱式萃取塔（设计，无方块）", pill("设计", "warn")],
    ]
    construction_block = (
        '<h3>03.1 前期 · 粉碎-水选</h3>'
        + table(["步骤", "recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器 / 物流", "状态"], PRE_ROWS, "spectable maptable")
        + '<h3>03.2 中期 · 精制-熔炼</h3>'
        + table(["步骤", "recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器 / 物流", "状态"], MID_ROWS, "spectable maptable")
        + '<h3>03.3 后期 · 渣回收 / 电解 / 萃取</h3>'
        + table(["步骤", "recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器 / 物流", "状态"], LATE_ROWS, "spectable maptable")
        + '<p class="sub">「精确输入 / 输出」里的数量为单次配方量；实际产线用重复条目表达 count（Create 的 <code>mixing</code> 物品 ingredient 没有 count 字段）。'
        'processing_time 标「未写」的沿用 Create 默认；新配方建议值已写在表内。所有新 id 都是<b>建议命名</b>，不是磁盘现有 id。</p>'
        '<div class="box"><h3>状态分类与工作面</h3><ul class="def">'
        '<li><b>已实装</b>：磁盘 recipe 可直接跑。<b>需改配方</b>：已有文件改 type / results（5 条金属熔炼）。'
        '<b>需新配方</b>：新增 JSON（渣回收 / 尾矿 / 4 耗材）。<b>需新物品</b>：5 渣 + 1 尾矿。<b>需新模型贴图</b>：这 6 件新物品。</li>'
        '<li><b>需新机器：无。</b>本轮全部用现有工作盆 / 搅拌器 / 压床 / 烈焰人 / 管道 / 泵 / 化学池 / 电解池 / Create 机械压机。'
        '<b>需新 recipe 类型：无。</b></li>'
        '<li><b>工作面：</b>工作盆上方放搅拌器或压床；物品走传送带 / 漏斗 / 机械臂；流体走侧面管道 + 机械泵；'
        '电解池用阳极 / 阴极插槽（随朝向）+ FE 端子 + 电解液管；化学池气体口在模型东侧；'
        '蚀刻 / 氧化 / 去胶三站的气体口由 <code>StationKind.gasSide()</code> 钉死（蚀刻背面 / 氧化右面 / 去胶右面）。</li>'
        '<li><b>门槛：</b>应力不由 recipe 指定，按 Create 机器自身 SU（搅拌器 / 压床 / 粉碎轮 / 鼓风机）与网络转速；'
        'FE 门槛见电解池 <code>ElectrolysisBalance</code>（64 FE/t，一次循环 6400 FE）；'
        '本轮新配方全部 <code>heated</code>，<b>不用超热</b>。</li>'
        '</ul></div>'
    )

    # ---------- 04 四个断料耗材方案 ----------
    CONSUMABLE_ROWS = [
        ["滤布", "<code>filter_cloth</code>", "<code>create:mechanical_crafting</code>",
         "pattern <code>SSS / SWS / (空)</code>：5× <code>minecraft:string</code> + 1× <code>#minecraft:wool</code>", "2× <code>filter_cloth</code>",
         "—", "应力（机械合成）", "Mechanical Crafter", "<code>data/unit_operations/recipe/filter_cloth.json</code>",
         pill("需新配方", "part")],
        ["P507 萃取剂", "<code>p507_extractant</code>", "<code>create:mixing</code> + <code>heated</code>",
         "500 mB <code>phosphoric_acid</code> + 1× <code>ethanol</code> + 1× <code>benzene</code>",
         "2× <code>p507_extractant</code>", "120", "应力 + 热", "工作盆 + 搅拌器 + 烈焰人",
         "<code>recipe/p507_extractant.json</code>", pill("需新配方", "part")],
        ["熔盐", "<code>molten_salt</code>", "<code>create:mixing</code> + <code>heated</code>",
         "2× <code>salt</code>", "1000 mB <code>molten_salt</code>", "100", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人", "<code>recipe/molten_salt.json</code>", pill("需新配方", "part")],
        ["铜阳极板", "<code>copper_anode</code>", "<code>create:compacting</code> + <code>heated</code>",
         "4× <code>minecraft:copper_ingot</code>", "1× <code>copper_anode</code>", "100", "应力 + 热",
         "工作盆 + 压床", "<code>recipe/copper_anode.json</code>", pill("需新配方", "part")],
        ["残极回收", "<code>spent_anode</code>", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>spent_anode</code> + 1× <code>minecraft:coal</code>", "1× <code>minecraft:copper_ingot</code>",
         "100", "应力 + 热", "工作盆 + 搅拌器 + 烈焰人", "<code>recipe/spent_anode_recycle.json</code>",
         pill("需新配方", "part")],
        ["阳极泥回收", "<code>anode_slime</code>", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>anode_slime</code> + 250 mB <code>sulfuric_acid</code>",
         "50% 1× <code>silver_nugget</code> + 1× <code>leach_residue</code>", "120", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人", "<code>recipe/anode_slime_recover.json</code>", pill("需新配方", "part")],
    ]
    consumables_block = (
        table(["耗材", "建议 recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器", "文件", "状态"], CONSUMABLE_ROWS, "spectable maptable")
        + '<div class="tip sub"><b>为什么不破坏倍率 / 现实工序：</b>'
        '① 滤布、P507、熔盐只服务稀土 / 钕子线，不进入 12 矿倍矿主线；'
        '② 铜阳极板是<b>精炼入口</b>，不是倍矿入口：4 铜锭 → 1 阳极 → 3 电解铜 + 1 残极 → 残极回收 1 铜锭，铜守恒；'
        '严禁从 <code>crushed_raw_copper</code> 或电解铜直接合成阳极，否则会开铜增殖环；'
        '③ P507 用现有 <code>ethanol</code>（糖 + 水）、<code>benzene</code>（煤焦油）与 <code>phosphoric_acid</code>（磷矿 + 硫酸）生产，不新增有机流体；'
        '④ 熔盐用现有 <code>salt</code>（卤石粉碎）加热，不新增盐类物品。'
        '⑤ 滤布在现有 <code>create:compacting</code> 配方里被<b>消耗</b>（1 块 / 1000 mB 浆料）；本轮不做「滤布可复用 / 返还」机制，'
        '如要做需改 recipe 类型或增加返还输出，属于后续可选项。</div>'
    )

    # ---------- 05 中期酸 / 碱默认路线 ----------
    ACID_ROWS = [
        ["锡 cassiterite", "重选 → 焙烧 → 还原熔炼", "水 500 + 方解石 1（不变）", "后期渣回收用 H₂SO₄", "3.50× 不变；后期 +1 锭 / 精制"],
        ["铅 galena", "焙烧 → 还原熔炼（Betts 精炼）", "水 500 + 方解石 1（不变）", "后期渣回收用 H₂SO₄", "3.50× 不变；后期 +1 锭 / 精制"],
        ["镍 nickel", "重选 / 浮选 → 焙烧 → 还原或浸出", "水 500 + 方解石 1（不变）", "后期渣回收用 H₂SO₄", "3.50× 不变；后期 +1 锭 / 精制"],
        ["锰 manganese", "焙烧 → 酸浸 / 还原", "水 500 + 方解石 1（不变）", "后期渣回收用 H₂SO₄", "3.50× 不变；后期 +1 锭 / 精制"],
        ["钴 cobalt", "焙烧 → 酸浸 / 还原", "水 500 + 方解石 1（不变）", "后期渣回收用 H₂SO₄", "3.50× 不变；后期 +1 锭 / 精制"],
        ["钨 wolframite", "重选 → 碱浸 → 氢还原", "水 500 + 方解石 1（不变）", "30-A <code>metal_tungsten_oxide</code> 用 NaOH", "3.50× 为精矿，不是最终 5–7×"],
        ["钼 molybdenite", "浮选 → 氧化焙烧 → 氨浸 / 氢还原", "水 500 + 方解石 1（不变）", "30-A <code>metal_molybdenum_oxide</code> 用 O₂，粉用 H₂", "3.50× 为精矿，不是最终 5–7×"],
        ["钛 ilmenite", "重选 → 硫酸 / 氯化 → 还原", "水 500 + 方解石 1（不变）", "30-A <code>metal_titanium_sponge</code> 用煤还原", "3.50× 为 TiO₂，不是最终 5–7×"],
        ["硫铁矿 pyrite", "焙烧 → SO₂ → 硫酸", "水 500 + 方解石 1（不变）", "酸线：<code>chem_sulfur_dioxide</code> → <code>trioxide</code> → <code>sulfuric_acid</code>", "3.50× 为硫粉"],
        ["萤石 fluorite", "酸解 → HF", "水 500 + 方解石 1（不变）", "<code>chem_hydrofluoric_acid</code> 用 H₂SO₄", "8.00× 为萤石粉"],
        ["磷灰石 apatite", "酸解 → 磷酸", "水 500 + 方解石 1（不变）", "<code>chem_phosphoric_acid</code> 用 H₂SO₄", "8.00× 为磷矿"],
        ["硼砂 borax", "水浸 / 酸解 → 硼酸", "水 500 + 方解石 1（不变）", "<code>chem_boric_acid</code> 用 H₂SO₄", "8.00× 为硼砂粉"],
    ]
    acid_default_block = (
        '<div class="tip"><b>默认拍板：12 条通用 <code>refine_*</code> 维持「水 500 mB + 方解石 1」，不接酸 / 碱 / 滤布。</b>'
        '酸 / 碱只服务现实里确实走湿法的子线：铜（H₂SO₄）、钨 / 铝 / 稀土（NaOH）、锌 / 钼（O₂）、钨 / 钼粉（H₂），以及后期渣回收（H₂SO₄）。</div>'
        + table(["矿", "现实主线", "通用 refine_* 默认", "酸 / 碱归属", "对倍率的影响"], ACID_ROWS)
        + '<p class="sub"><b>影响：</b>3.50× / 8.00× 全部不变；酸 / 碱的经济成本落在子线与后期，不进入 12 矿中期倍率。'
        '<b>理由：</b>锡 / 铅 / 镍 / 锰 / 钴的主线是重选 / 焙烧 / 还原，不是全湿法；给 12 条全加酸会同时改动 12 条配方、酸经济与尾矿模型，收益只是「看起来更湿法」。'
        '若用户明确要求「12 矿全湿法」，可另开一轮：把 5 条金属 <code>refine_*</code> 改为「酸浸 + 压滤 + 净化」，但那会改中期 3.50× 的成立方式。</p>'
    )

    # ---------- 06 后期必做 / 可选路径 ----------
    LATE_PATH_ROWS = [
        ["必做", "5 条金属熔炼改配方", "<code>refined_smelt_&lt;ore&gt;</code> ×5", "1 refined + 1 coal → 2 锭 + 1 slag", "无新方块；工作盆 + 烈焰人", "3.50× 中期不变；slag 进入下一步"],
        ["必做", "5 条渣回收", "<code>late_slag_recover_&lt;ore&gt;</code> ×5", "1 slag + 250 mB H₂SO₄ + 1 coal → 1 锭 + 1 leach_residue", "无新方块；工作盆 + 烈焰人 + 泵", "每精制 3 锭 ⇒ <b>5.25× 方块 / 3.00× 单元</b>"],
        ["必做", "尾矿处置", "<code>leach_residue_disposal</code>", "1 residue + 250 mB water → 1 gravel", "无新方块；工作盆 + 压床", "尾矿不堆死端"],
        ["可选", "5 条渣深回收", "<code>late_deep_recover_&lt;ore&gt;</code> ×5", "1 slag + 500 mB H₂SO₄ + 2 coal → 2 锭 + 2 residue", "无新方块；同工作盆", "每精制 4 锭 ⇒ <b>7.00× 方块 / 4.00× 单元</b>"],
        ["可选", "3×3×2 熔盐电解槽", "—", "—", "设计多方块（FE + 电极 + 熔盐）", "只提升吞吐 / 效率，不改变必做路径"],
        ["可选", "3×3×3 / 柱式萃取塔", "—", "—", "设计多方块（应力 / 流体）", "只提升稀土分离效率，不改变必做路径"],
    ]
    LATE_APPLY_ROWS = [
        ["锡 / 铅 / 镍 / 锰 / 钴", "5–7×（必做 5.25×，可选 7.00×）", "渣回收 + 深回收", "可电解 / 可渣回收的基金属"],
        ["铜 / 锌 / 铁（原版）", "精炼守恒，不是倍率机", "电解池 3 沉积 + 1 残极 = 4 当量 / 板", "铜阳极板 4 锭 → 3 电解铜 + 1 残极 → 回收 1 锭"],
        ["钨 / 钼 / 钛", "3.50× 止于精矿 / 氧化物", "30-A 提纯（NaOH / O₂ / H₂ / 煤还原）", "不是 5–7×；最终锭收率低于精矿倍率"],
        ["磷灰石 / 硼砂 / 萤石", "8.00× 方块 / 4.00× 单元", "不进入后期电解", "非金属粉线，后期不适用"],
    ]
    late_path_block = (
        '<div class="grid2">'
        '<div class="box"><h3>必做路径（不依赖未实装机器）</h3><ul class="def">'
        '<li><b>改 5 条金属熔炼</b>：<code>minecraft:blasting</code> → <code>create:mixing</code> + <code>heated</code>，输入 1 refined + 1 coal，输出 2 锭 + 1 slag。</li>'
        '<li><b>5 条渣回收</b>：1 slag + 250 mB H₂SO₄ + 1 coal → 1 锭 + 1 <code>leach_residue</code>；用现有工作盆 + 搅拌器 + 烈焰人 + 泵。</li>'
        '<li><b>尾矿处置</b>：1 residue + 250 mB water → 1 gravel；用现有工作盆 + 压床。</li>'
        '<li><b>结果</b>：每 1 refined = 2 + 1 = 3 锭 ⇒ 矿方块 <b>5.25×</b>、矿石单元 <b>3.00×</b>；毛 = 净（无同种自耗）。</li>'
        '</ul></div>'
        '<div class="box"><h3>可选升级（可后置）</h3><ul class="def">'
        '<li><b>5 条渣深回收</b>：1 slag + 500 mB H₂SO₄ + 2 coal → 2 锭 + 2 residue；每 refined 4 锭 ⇒ <b>7.00× / 4.00×</b>。</li>'
        '<li><b>3×3×2 熔盐电解槽</b>：只提升吞吐 / 电解效率，<b>不是必做路径</b>。</li>'
        '<li><b>3×3×3 / 柱式萃取塔</b>：只提升稀土分离效率，<b>不是必做路径</b>。</li>'
        '<li class="sub">5.25× 已经在 5–7× 区间内；7.00× 是区间上限。用户可先接受 5.25× 必做，再决定是否做深回收。</li>'
        '</ul></div></div>'
        + '<h3>适用范围</h3>'
        + table(["矿 / 线", "后期倍率", "实际路径", "说明"], LATE_APPLY_ROWS)
        + '<div class="tip sub"><b>诚实口径：</b>5–7× 只对锡 / 铅 / 镍 / 锰 / 钴这 5 条可渣回收的基金属成立；'
        '钨 / 钼 / 钛的 3.50× 是精矿 / 氧化物，不是最终锭；非金属保持 8.00×；'
        '铜 / 锌 / 铁的电解是守恒精炼，不是倍率机。<b>不要把 5–7× 套到所有 12 矿上。</b></div>'
        '<div class="note"><h3>循环 / 损耗 / 残余死端</h3><ul class="def">'
        '<li><b>1 slag → 1 锭</b> 是平衡目标（5.25×），不是严格质量守恒；现实渣回收率因渣型而异，深回收 2 锭是上限设计。</li>'
        '<li><b>残极闭环</b>：<code>spent_anode</code> + 煤 → 1 铜锭，保证铜不增殖；<b>滤布 / P507 是消耗品</b>，不回收；P507 再生 / <code>spent_extractant</code> 可后置。</li>'
        '<li><b>高纯铜 / 铁 / 锌锭</b>仍无下游消费者：本轮不接，标为半导体 / 电气下游的预留件，不阻塞倍矿主线。</li>'
        '<li><b>尾矿</b>只有固体 <code>leach_residue</code> → 砾石；不建模废液流体，避免堆未验证系统。</li>'
        '</ul></div>'
    )

    # ---------- 07 平衡算账 + worked example ----------
    BALANCE_ROWS = [
        ["前期", "1 粗矿 / 粉", "1.75（金属）· 2.00（非金属）", "1.00", "粉碎 1 + 75% 额外；非金属直接 2"],
        ["中期", "2 锭 / 2 精矿 / 4 粉", "3.50（金属 / 精矿）· 8.00（非金属粉）", "2.00 · 4.00", "精制 1:1 + 熔炼 ×2 / 压实 ×4"],
        ["后期必做", "3 锭（2 + 1 渣回收）", "5.25", "3.00", "+1 锭 / refined"],
        ["后期可选", "4 锭（2 + 2 深回收）", "7.00", "4.00", "+2 锭 / refined"],
        ["非金属", "4 粉", "8.00", "4.00", "不进入后期"],
    ]
    balance_block = (
        table(["阶段", "每精制单位产出", "矿方块口径", "矿石单元口径", "倍率串"], BALANCE_ROWS)
        + '<h3>Worked example · 锡石（期望值）</h3>'
        '<div class="box"><ul class="def">'
        '<li><b>输入</b>：4 个锡石矿方块。</li>'
        '<li><b>前期</b>：4 × 1.75 = <b>7</b> 个 <code>crushed_cassiterite</code>（期望；实际按 75% 概率波动）。</li>'
        '<li><b>中期</b>：7 × 1 refined = 7 refined；7 × (2 锭 + 1 slag) = <b>14 锡锭 + 7 slag</b>。中期累计 14 / 4 = <b>3.50× 方块</b>、14 / 7 = <b>2.00× 单元</b>。</li>'
        '<li><b>后期必做</b>：7 slag × 1 锭 = <b>7 锡锭 + 7 leach_residue</b>。总计 21 / 4 = <b>5.25× 方块</b>、21 / 7 = <b>3.00× 单元</b>。毛 = 净（煤 / 酸 / 水 / 方解石不是锡）。</li>'
        '<li><b>后期可选</b>：7 slag × 2 锭 = 14 锭；总计 28 / 4 = <b>7.00× 方块</b>、28 / 7 = <b>4.00× 单元</b>。</li>'
        '<li><b>辅料（4 方块，必做）</b>：水 7 × 500 = <b>3500 mB</b>；方解石 <b>7</b>；煤 7（熔炼）+ 7（渣回收）= <b>14</b>；H₂SO₄ 7 × 250 = <b>1750 mB</b>；尾矿 7 → 7 砾石。</li>'
        '<li><b>辅料（4 方块，可选深回收）</b>：水 3500 mB；方解石 7；煤 7 + 14 = 21；H₂SO₄ 7 × 500 = 3500 mB；尾矿 14 → 14 砾石。</li>'
        '</ul></div>'
        '<h3>Worked example · 萤石（非金属，8×）</h3>'
        '<div class="box"><ul class="def">'
        '<li>4 个萤石矿方块 → 8 <code>fluorite_dust</code>（每方块 2）。</li>'
        '<li>8 次 <code>refine_fluorite</code>：水 4000 mB + 方解石 8 → 8 <code>refined_fluorite</code>。</li>'
        '<li>8 次 <code>refined_smelt_fluorite</code>（compacting heated）→ <b>32 fluorite_dust</b>。</li>'
        '<li>32 / 4 = <b>8.00× 方块</b>；32 / 8 = <b>4.00× 单元</b>。无后期。</li>'
        '</ul></div>'
        '<h3>Worked example · 钨锰铁矿（精矿倍率 ≠ 最终锭）</h3>'
        '<div class="box"><ul class="def">'
        '<li>4 个钨锰铁矿方块 → 7 <code>crushed_wolframite</code> → 7 <code>refined_wolframite</code> → 14 <code>tungsten_concentrate</code>（中期 14 / 4 = <b>3.50× 精矿</b>）。</li>'
        '<li>30-A：14 concentrate + 14 × 500 = 7000 mB NaOH → 14 <code>tungsten_oxide</code>；14 WO₃ + 14000 mB H₂ → 14 <code>tungsten_powder</code>；2 powder → 1 ingot ⇒ <b>7 钨锭</b>。</li>'
        '<li>最终 7 / 4 = <b>1.75× 钨锭 / 方块</b>；<b>不是 5–7×</b>。钨的 3.50× 只在精矿口径成立。</li>'
        '</ul></div>'
        '<div class="tip sub"><b>尾矿 / 废液去处：</b>本方案只建模固体尾矿 <code>leach_residue</code> → 砾石；'
        '不新增废液流体，避免为「完整」堆未验证系统。若后续要做，可加「废酸 + 方解石 → 石膏 + 水」，非必做。'
        '<b>毛 / 净：</b>12 矿主线不吃同种金属，毛 = 净；煤 / 酸 / 水 / 方解石是辅料，不计入毛净。</div>'
    )

    # ---------- 08 实装清单 / DoD ----------
    IMPL_ITEM_ROWS = [
        ["<code>smelt_slag_cassiterite</code>", "锡渣", "5 条金属熔炼副产", "深灰 / 颗粒", "ModItems · 模型 · 贴图 · lang · 创造栏"],
        ["<code>smelt_slag_galena</code>", "铅渣", "同上", "深灰 / 颗粒", "同上"],
        ["<code>smelt_slag_nickel</code>", "镍渣", "同上", "深灰 / 颗粒", "同上"],
        ["<code>smelt_slag_manganese</code>", "锰渣", "同上", "深灰 / 颗粒", "同上"],
        ["<code>smelt_slag_cobalt</code>", "钴渣", "同上", "深灰 / 颗粒", "同上"],
        ["<code>leach_residue</code>", "浸出尾矿", "渣回收副产", "浅灰 / 粉堆", "ModItems · 模型 · 贴图 · lang · 创造栏"],
    ]
    IMPL_RECIPE_ROWS = [
        ["<code>filter_cloth.json</code>", "create:mechanical_crafting", "5 string + 1 #minecraft:wool → 2 filter_cloth", "必做"],
        ["<code>p507_extractant.json</code>", "create:mixing + heated", "500 mB phosphoric_acid + 1 ethanol + 1 benzene → 2 p507", "必做"],
        ["<code>molten_salt.json</code>", "create:mixing + heated", "2 salt → 1000 mB molten_salt", "必做"],
        ["<code>copper_anode.json</code>", "create:compacting + heated", "4 minecraft:copper_ingot → 1 copper_anode", "必做"],
        ["<code>spent_anode_recycle.json</code>", "create:mixing + heated", "1 spent_anode + 1 coal → 1 copper_ingot", "必做"],
        ["<code>anode_slime_recover.json</code>", "create:mixing + heated", "1 anode_slime + 250 mB H₂SO₄ → 50% silver_nugget + 1 leach_residue", "必做"],
        ["<code>late_slag_recover_&lt;ore&gt;.json</code> ×5", "create:mixing + heated", "1 slag + 250 mB H₂SO₄ + 1 coal → 1 ingot + 1 residue", "必做"],
        ["<code>leach_residue_disposal.json</code>", "create:compacting", "1 residue + 250 mB water → 1 gravel", "必做"],
        ["<code>refined_smelt_&lt;ore&gt;.json</code> ×5（改）", "minecraft:blasting → create:mixing + heated", "1 refined + 1 coal → 2 ingot + 1 slag", "必做"],
        ["<code>late_deep_recover_&lt;ore&gt;.json</code> ×5", "create:mixing + heated", "1 slag + 500 mB H₂SO₄ + 2 coal → 2 ingot + 2 residue", "可后置"],
    ]
    IMPL_FILE_ROWS = [
        ["<code>src/main/resources/data/unit_operations/recipe/*.json</code>", "新增 / 修改配方", "每个 recipe 独立文件，可并行；改 5 条 smelt 时注意把「锭」放在 results 第 1 位"],
        ["<code>src/main/java/com/rog/unit_operations/bootstrap/ModItems.java</code>", "注册 6 件新物品", "共享文件，串行写"],
        ["<code>src/main/java/com/rog/unit_operations/bootstrap/ModCreativeTabs.java</code>", "创造栏加入 6 件", "共享文件，串行写"],
        ["<code>src/main/resources/assets/unit_operations/lang/zh_cn.json</code> / <code>en_us.json</code>", "6 件中英文名", "共享文件，串行写"],
        ["<code>assets/unit_operations/models/item/*.json</code>", "6 个物品模型", "每件独立文件，可并行"],
        ["<code>assets/unit_operations/textures/item/*.png</code>", "6 张贴图", "用 <code>工具/gen_fab_items.py</code> 的粉堆 / 渣堆画法；近白 0"],
        ["<code>assets/unit_operations/blockstates/*</code>", "无改动", "本轮不新增方块，因此不需要 blockstate / 方块模型"],
        ["<code>src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java</code>", "新增第 115 组", "共享文件，串行写"],
        ["<code>工具/gen_ore_mult_preview.py</code>", "改配方后更新分桶", "目前 <code>ingot</code> 分桶按 <code>smelt_type==minecraft:blasting</code>；5 条改 mixing 后需改为按 recipe id / 首产物分类"],
    ]
    IMPL_ORDER = [
        "① 物品与资产：<code>ModItems</code> → <code>gen_fab_items.py</code> 贴图 → 模型 → lang → <code>ModCreativeTabs</code>。",
        "② 四个耗材配方 + 残极 / 阳极泥 / 尾矿处置（6–8 条独立 JSON）。",
        "③ 改 5 条 <code>refined_smelt_*</code>（blasting → mixing heated，输出锭 + 渣）。",
        "④ 新增 5 条 <code>late_slag_recover_*</code>（必做 5.25×）。",
        "⑤ 新增 5 条 <code>late_deep_recover_*</code>（可选 7.00×，可后置）。",
        "⑥ 新增自测第 115 组；跑构建 + 自测。",
        "⑦ 更新生成器分桶逻辑与预览；双跑逐字节一致。",
    ]
    DOD = [
        "四个断料耗材全部有生产配方：<code>filter_cloth</code> / <code>p507_extractant</code> / <code>molten_salt</code> / <code>copper_anode</code>。",
        "5 条金属 <code>refined_smelt_*</code> 输出 2 锭 + 1 渣；5 条 <code>late_slag_recover_*</code> 输出 1 锭 + 1 尾矿；尾矿可处置。",
        "必做路径实测 4 方块 → 21 锭（5.25× 方块 / 3.00× 单元）；可选深回收 28 锭（7.00× / 4.00×）。",
        "铜阳极守恒：4 铜锭 → 1 阳极 → 3 电解铜 + 1 残极 → 回收 1 铜锭；无铜增殖环。",
        "6 件新物品有贴图 / 模型 / 中英 lang / 创造栏；近白 0。",
        "构建 + 自测全绿；无新增 recipe 类型；无新增方块；JEI 现有分类可显示新配方。",
        "预览页重新生成两次逐字节一致；大小 / SHA 更新。",
    ]
    impl_block = (
        '<h3>08.1 新增物品（6 件）</h3>'
        '<p class="sub">以上 6 件 = <b>需新物品 + 需新模型贴图</b>（物品模型 / 16×16 贴图 / 中英 lang / 创造栏）。'
        '<b>需新机器 = 0</b>；<b>需新 recipe 类型 = 0</b>；<b>需新方块 / blockstate = 0</b>。</p>'
        + table(["id", "中文名", "来源", "贴图语言", "落点"], IMPL_ITEM_ROWS)
        + '<h3>08.2 新增 / 修改配方</h3>'
        + table(["文件", "type", "输入 → 输出", "优先级"], IMPL_RECIPE_ROWS)
        + '<p class="sub"><b>本轮不新增 recipe 类型、不新增方块、不新增 JEI 类别。</b>新配方全部落在现有 '
        '<code>create:mixing</code> / <code>create:compacting</code> / <code>create:mechanical_crafting</code> / '
        '<code>create:crushing</code> / <code>minecraft:crafting_shaped</code> / <code>unit_operations:electrolysis_*</code> 类型下；'
        'JEI 现有分类会直接显示新配方。若实现时想加专用 JEI 页，属于可后置，不是必做。</p>'
        '<h3>08.3 文件落点（共享文件需串行）</h3>'
        + table(["文件", "改动", "注意"], IMPL_FILE_ROWS)
        + '<h3>08.4 建议实现顺序</h3><ol class="steps">'
        + "".join("<li>%s</li>" % x for x in IMPL_ORDER)
        + '</ol><h3>08.5 定义完成（DoD）</h3><ul class="def">'
        + "".join("<li>%s</li>" % x for x in DOD)
        + '</ul><h3>08.6 自测第 115 组（建议断言）</h3><ul class="def">'
        '<li>6 件新物品已注册；模型 / 贴图 / 中英 lang 齐全；近白像素 0。</li>'
        '<li>4 个耗材配方存在且输出正确；<code>filter_cloth</code> / <code>p507</code> / <code>molten_salt</code> / <code>copper_anode</code> 不再「无生产配方」。</li>'
        '<li>5 条 <code>refined_smelt_*</code> 为 <code>create:mixing</code> + <code>heated</code>，results[0] 是锭，results[1] 是渣。</li>'
        '<li>5 条 <code>late_slag_recover_*</code> 输入 / 输出 / 酸量 / 时间逐字匹配本页。</li>'
        '<li>铜守恒：<code>copper_anode</code> 吃 4 锭；电解产物 3 + 1；<code>spent_anode</code> 回收 1 锭。</li>'
        '<li>没有新增 recipe 类型；<code>ModRecipes</code> 未改。</li>'
        '</ul>'
    )

    # ---------- 09 仍需拍板的点 ----------
    DECISION_ROWS = [
        ["12 条通用 <code>refine_*</code> 是否全湿法", "否：保持水 + 方解石；酸 / 碱只服务子线与渣回收", "3.50× / 8.00× 不变；改动最小", "若要求全湿法，另开一轮改 12 条配方与尾矿模型"],
        ["后期默认值", "必做 <b>5.25×</b>；可选深回收 <b>7.00×</b>", "5.25× 已在 5–7× 区间内；7.00× 是上限", "先接受 5.25×，再决定是否做深回收"],
        ["铜阳极守恒口径", "4 铜锭 → 1 阳极 → 3 电解铜 + 1 残极 → 回收 1 铜锭", "防止铜增殖环；电解不是倍矿机", "若想用铜阳极做倍矿，会破坏守恒，不建议"],
        ["新物品命名", "<code>smelt_slag_&lt;ore&gt;</code> ×5 + <code>leach_residue</code>", "与现有 <code>iron_slag</code> / <code>filter_cake</code> 同族命名", "如需统一为 <code>slag_&lt;ore&gt;</code>，实现前改名即可"],
        ["滤布成本", "5 string + 1 wool → 2 cloth；每 1000 mB 浆料吃 1 块", "稀土线专用；不进入 12 矿倍矿", "若嫌贵，可改 4 string + 1 wool → 2"],
    ]
    decisions_block = (
        table(["事项", "默认实现（已选定）", "理由", "备注"], DECISION_ROWS)
        + '<div class="tip sub">除上表外，本轮<b>没有把「设计可选」留成空壳</b>：四个耗材、后期必做路径、中期酸 / 碱默认路线都已给出可实装规格。'
        '实现 agent 可按 08 的顺序直接开工；若用户对 09 的默认值有异议，再按备注调整。</div>'
    )

    # ================= A / B 两路线（主线范围，2026-11-23 收束） =================
    # 本轮只做 12 矿通用主线：矿 → 粉碎 → 精制/浸出 → 熔炼/电解/回收 → 锭/精矿。
    # 旁路、机器合成配方、稀土/贵金属/基岩-金 一律移到「另一步骤」。

    ab_scope = (
        '<div class="grid2">'
        '<div class="box"><h3>本轮主线（只做这一条）</h3><ul class="def">'
        '<li><b>12 矿通用主线</b>：矿石 → 粉碎 → 精制 / 浸出 → 熔炼 / 电解 / 回收 → 锭 / 精矿。A/B 都只围绕这条主线。</li>'
        '<li><b>共享前期</b>：金属 1 方块 → <b>2.00</b> 粗矿；非金属 1 方块 → <b>2.50</b> 粉 / 矿（两段破碎 / 细磨）。</li>'
        '<li><b>不纳入本轮</b>：钨 / 钼洗矿直出精矿、锡 / 铅原矿直熔、九粒合成、稀土 / 贵金属、基岩-金；这些是「另一 / 后续步骤」。</li>'
        '<li><b>不纳入本轮</b>：分选机、磁压机、化学池 / 电解池 / 气体网 / 光刻机结构件的<b>合成配方</b>；'
        '主线只写「用哪台现有机器 / 需要什么机器能力」，不写「这台机器怎么合成」。</li>'
        '</ul></div>'
        '<div class="box"><h3>三个口径分开写</h3><ul class="def">'
        '<li><b>矿方块口径</b>：每 1 个矿石方块的总产出。A/B 的主数字用这个。</li>'
        '<li><b>矿石单元口径</b>：每 1 个粗矿 / 粉 / 矿输入的总产出 = 矿方块口径 ÷ 前期产出（金属 2.00 / 非金属 2.50）。</li>'
        '<li><b>主金属 vs 副产 credits</b>：B 把主金属与副产金属分开算；合计 = 主金属 + 副产，不把副产混进主金属倍率。</li>'
        '<li><b>旧工程 4.00 只作参考</b>：它是矿石单元净倍率，按本版前期 2.00 折算 ≈ 8.00× 矿方块；A 的 3.00× 单元 / B 的 5.00× 单元都只与本版口径比较。</li>'
        '</ul></div></div>'
        '<div class="tablewrap"><table class="cmptable">'
        '<thead><tr><th>路线</th><th>共享前期</th><th>主金属（矿方块）</th><th>主金属（矿石单元）</th><th>副产 credits（矿方块 / 单元）</th><th>合计（矿方块 / 单元）</th><th>非金属粉</th></tr></thead>'
        '<tbody>'
        '<tr><td><span class="stage stage-pre">A</span> 标准现实线（<b>已实装</b>）</td><td>金属 2.00 / 非金属 2.50</td><td class="c-mul"><b>6.00×</b></td><td class="c-mul"><b>3.00×</b></td><td>0（副产只列不计）</td><td class="c-mul"><b>6.00× / 3.00×</b></td><td class="c-mul"><b>10.00× / 4.00×</b></td></tr>'
        '<tr><td><span class="stage stage-mid">B</span> 复杂高倍线（<b>后续</b>）</td><td>金属 2.00 / 非金属 2.50</td><td class="c-mul"><b>9.00×</b></td><td class="c-mul"><b>4.50×</b></td><td class="c-mul"><b>1.00× / 0.50×</b></td><td class="c-mul"><b>10.00× / 5.00×</b></td><td class="c-mul"><b>12.00× / 4.80×</b></td></tr>'
        '</tbody></table></div>'
    )

    ab_compare = (
        '<div class="tablewrap"><table class="spectable maptable">'
        '<thead><tr><th>维度</th><th>A 标准现实线</th><th>B 复杂高倍线</th></tr></thead><tbody>'
        '<tr><td><b>主步骤数</b></td><td>5：粉碎 → 精制 → 熔炼 → 渣回收 → 尾矿</td><td>9：粉碎 → 焙烧 → 两级逆流浸出 → 溶剂萃取 → 还原 / 电积 → 副产回收 → 尾矿（+ 非金属浮选）</td></tr>'
        '<tr><td><b>机器</b></td><td>粉碎轮 + 工作盆 + 搅拌器 + 烈焰人 + 压床 + 泵</td><td>A 的全部 + 第二级浸出盆 + 萃取盆 + 副产回收盆 + 气体 / 酸管网；仍无新方块</td></tr>'
        '<tr><td><b>试剂</b></td><td>水、方解石、煤、H₂SO₄（只用于渣回收）</td><td>水、方解石、煤、H₂SO₄ 3500 mB / 方块、P507 2 / 方块、O₂ 1000 mB / 方块（焙烧；酸再生另 +500）</td></tr>'
        '<tr><td><b>动力</b></td><td>应力 + 热</td><td>应力 + 热 + 流体 + 气体（铜 / 稀土支线可选用现有电解池 FE）</td></tr>'
        '<tr><td><b>副产</b></td><td>前期洗矿副产（银 / 石英）只列不计；主倍率不含副产</td><td>主金属 9.00× + 副产 1.00×（银 / 钴 / 镍等，单独计）</td></tr>'
        '<tr><td><b>主金属倍率</b></td><td class="c-mul"><b>6.00× 方块 / 3.00× 单元</b></td><td class="c-mul"><b>9.00× 方块 / 4.50× 单元</b></td></tr>'
        '<tr><td><b>副产 credits</b></td><td>0（不计入主倍率）</td><td class="c-mul"><b>1.00× 方块 / 0.50× 单元</b></td></tr>'
        '<tr><td><b>合计</b></td><td class="c-mul"><b>6.00× / 3.00×</b></td><td class="c-mul"><b>10.00× / 5.00×</b></td></tr>'
        '<tr><td><b>复杂度</b></td><td>中：5 步、4–5 台现有机器</td><td>高：9 步、多 2 个浸出 / 萃取 / 副产盆，管路与酸平衡更复杂</td></tr>'
        '<tr><td><b>实装成本</b></td><td>共享 12 条粉碎改 + 5 条熔炼改 + 5 条渣回收 + 1 条尾矿；6 件新物品</td><td>共享 12 条粉碎改 + 5 焙烧 + 5 一级浸出 + 5 二级浸出 + 5 萃取 + 5 还原 + 5 副产 + 3 浮选 + P507 + 尾矿；11 件新物品</td></tr>'
        '<tr><td><b>推荐场景</b></td><td><b>已实装</b>：先跑通 12 矿主线</td><td><b>后续</b>：高投入高收益；愿意建酸再生与萃取段的玩家</td></tr>'
        '</tbody></table></div>'
    )

    ab_pre = (
        '<div class="tablewrap"><table class="spectable maptable">'
        '<thead><tr><th>步骤</th><th>recipe id</th><th>type</th><th>精确输入</th><th>精确输出</th><th>time</th><th>动力</th><th>机器 / 物流</th><th>状态</th></tr></thead><tbody>'
        '<tr><td>金属粉碎（9 矿）</td><td><code>ore_&lt;ore&gt;_crush</code> ×9（改）</td><td><code>create:crushing</code></td>'
        '<td><code>#c:ores/&lt;metal&gt;</code> ×1</td><td><b>2× <code>crushed_&lt;ore&gt;</code></b>（原 1 + 75%）</td><td>240</td><td>应力</td>'
        '<td>Create 粉碎轮对；矿方块走传送带 / 漏斗，粗矿出料</td><td>' + pill("已实装", "ok") + '</td></tr>'
        '<tr><td>非金属粉碎（3 矿）</td><td><code>ore_borax_crush</code> · <code>ore_apatite_crush</code> · <code>ore_fluorite_crush</code>（改）</td><td><code>create:crushing</code></td>'
        '<td><code>#c:ores/boron|phosphorus|fluorite</code> ×1</td><td><b>2× 主粉 + 50% 额外 = 2.50 期望</b>（保留原概率副产）</td><td>230</td><td>应力</td>'
        '<td>同上</td><td>' + pill("已实装", "ok") + '</td></tr>'
        '<tr><td>旁路（不在主线）</td><td>洗矿 / 原矿直熔 / 九粒 / 焙烧直出</td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td>'
        '<td>附录 D「另一 / 后续步骤」</td><td>' + pill("另一步骤", "warn") + '</td></tr>'
        '</tbody></table></div>'
        '<div class="tip sub"><b>现实依据：</b>两段破碎 + 细磨提高解离度，金属粗矿期望从 1.75 提到 2.00；非金属（萤石 / 磷灰石 / 硼砂）细磨后按 2.50 计。'
        '<b>代价：</b>processing_time 220→240 / 210→230，应力网络不变；不新增机器。A/B 共享这两条改动。</div>'
    )

    # ---------- 路线 A ----------
    A_ROWS = [
        ["精制（12 矿）", "<code>refine_&lt;ore&gt;</code> ×12", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>crushed_&lt;ore&gt;</code> / dust / <code>phosphate_rock</code> + 500 mB <code>minecraft:water</code> + 1× <code>minecraft:calcite</code>",
         "1× <code>refined_&lt;ore&gt;</code>", "未写（建议 100）", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人；水经泵 / 管，方解石走带", pill("已实装", "ok")],
        ["金属熔炼（5 矿，改）", "<code>refined_smelt_&lt;ore&gt;</code> ×5（锡 / 铅 / 镍 / 锰 / 钴）",
         "<b>改</b> <code>create:mixing</code> + <code>heated</code>",
         "1× <code>refined_&lt;ore&gt;</code> + 1× <code>minecraft:coal</code>",
         "2× 锭 + 1× <code>smelt_slag_&lt;ore&gt;</code>", "120", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人；煤 / 渣走带", pill("已实装", "ok")],
        ["精矿 / 氧化物 / 硫（4 矿）", "<code>refined_smelt_&lt;ore&gt;</code> ×4（钨 / 钼 / 钛 / 硫）",
         "<code>create:compacting</code> + <code>heated</code>", "1× <code>refined_&lt;ore&gt;</code>",
         "2× <code>tungsten_concentrate</code> / <code>molybdenum_concentrate</code> / <code>titanium_dioxide</code> / <code>sulfur_dust</code>",
         "—", "应力 + 热", "工作盆 + 压床", pill("已实装", "ok")],
        ["非金属粉（3 矿）", "<code>refined_smelt_&lt;ore&gt;</code> ×3（磷灰石 / 硼砂 / 萤石）",
         "<code>create:compacting</code> + <code>heated</code>", "1× <code>refined_&lt;ore&gt;</code>",
         "4× <code>phosphate_rock</code> / <code>borax_dust</code> / <code>fluorite_dust</code>",
         "—", "应力 + 热", "工作盆 + 压床", pill("已实装", "ok")],
        ["A 后期 · 渣回收（5 矿）", "<code>slag_recover_a_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "1× <code>smelt_slag_&lt;ore&gt;</code> + 500 mB <code>sulfuric_acid</code> + 1× <code>minecraft:coal</code>",
         "1× 锭 + 1× <code>leach_residue</code>", "160", "应力 + 热",
         "工作盆 + 搅拌器 + 烈焰人；渣 / 煤走带，酸经泵", pill("已实装", "ok")],
        ["A 后期 · 尾矿", "<code>leach_residue_disposal</code>", "<code>create:compacting</code>",
         "1× <code>leach_residue</code> + 250 mB <code>minecraft:water</code>", "1× <code>minecraft:gravel</code>",
         "80", "应力", "工作盆 + 压床", pill("已实装", "ok")],
    ]
    A_BALANCE = [
        ["金属 · 1 方块", "2 crushed → 2 refined → 4 锭 + 2 slag → 2 锭", "6.00× 方块", "3.00× 单元", "2.0 前期 × (2.0 中期 + 1.0 渣回收)"],
        ["非金属 · 1 方块", "2.50 dust → 2.50 refined → 10 dust", "10.00× 方块", "4.00× 单元", "2.50 前期 × 4.0 压实"],
    ]
    ab_route_a = (
        '<p class="sub"><b>定位：</b>标准现实线，<b>2026-11-23 已实装</b>。共享 2.00 / 2.50 前期；中期精制 + 熔炼（×2），后期加一步渣回收。'
        '设备少、酸只用于渣回收、无 P507 / 无多级浸出。下表所有 <b>已实装</b> 行都已在磁盘 recipe 里。</p>'
        + table(["步骤", "recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器 / 物流", "状态"], A_ROWS, "spectable maptable")
        + '<h3>A · 平衡算账</h3>'
        + table(["口径", "每方块串", "矿方块", "矿石单元", "倍率串"], A_BALANCE)
        + '<div class="box"><h3>A · worked example · 锡石（1 方块）</h3><ul class="def">'
        '<li>1 方块 → <b>2 crushed_cassiterite</b>（共享前期 2.00）。</li>'
        '<li>2 × <code>refine_cassiterite</code>：水 1000 mB + 方解石 2 → 2 refined。</li>'
        '<li>2 × 改后熔炼：2 refined + 2 煤 → <b>4 锡锭 + 2 slag</b>。</li>'
        '<li>2 × <code>slag_recover_a_cassiterite</code>：2 slag + 1000 mB H₂SO₄ + 2 煤 → <b>2 锡锭 + 2 leach_residue</b>。</li>'
        '<li><b>合计 6 锡锭 / 方块 = 6.00× 方块；6 ÷ 2 = 3.00× 单元。</b>毛 = 净（煤 / 酸 / 水 / 方解石不是锡）。</li>'
        '<li>辅料：水 1000 mB、方解石 2、煤 4、H₂SO₄ 1000 mB、尾矿 2 → 2 砾石。</li>'
        '</ul></div>'
        '<div class="box"><h3>A · worked example · 萤石（2 方块，取整）</h3><ul class="def">'
        '<li>2 方块 → <b>5 fluorite_dust</b>（2.50 / 方块）。</li>'
        '<li>5 × <code>refine_fluorite</code>：水 2500 mB + 方解石 5 → 5 refined。</li>'
        '<li>5 × 压实 ×4 → <b>20 fluorite_dust</b>；20 ÷ 2 = <b>10.00× 方块</b>；20 ÷ 5 = <b>4.00× 单元</b>。无后期。</li>'
        '</ul></div>'
        '<div class="note"><h3>A · 主线 DoD（本轮）</h3><ul class="def">'
        '<li>共享前期 12 条粉碎改完：金属 2.00 / 非金属 2.50。</li>'
        '<li>5 条金属熔炼改 <code>create:mixing</code> + <code>heated</code>，输出 2 锭 + 1 slag。</li>'
        '<li>5 条 <code>slag_recover_a_*</code> + 1 条 <code>leach_residue_disposal</code>。</li>'
        '<li>实测 1 方块 → 6 锭（6.00× / 3.00×）；非金属 2 方块 → 20 粉（10.00× / 4.00×）。</li>'
        '<li>不新增机器 / recipe 类型 / 方块；A 不使用 P507、滤布、熔盐、铜阳极。</li>'
        '</ul></div>'
    )

    # ---------- 路线 B ----------
    B_ROWS = [
        ["B1 焙烧（5 矿）", "<code>roast_b_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "2× <code>crushed_&lt;ore&gt;</code> + 1000 mB <code>oxygen</code>",
         "2× <code>roasted_&lt;ore&gt;</code>；硫化矿（B 内的方铅）另出 1000 mB <code>sulfur_dioxide</code>", "100", "应力 + 热 + 气体",
         "工作盆 + 搅拌器 + 烈焰人；O₂ 经气体管网", pill("需新配方", "part")],
        ["B2 一级浸出", "<code>leach_b1_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "2× <code>roasted_&lt;ore&gt;</code> + 1500 mB <code>sulfuric_acid</code> + 2000 mB <code>minecraft:water</code>",
         "2× <code>leach_cake_&lt;ore&gt;</code> + 2× <code>leach_residue</code>", "160", "应力 + 热 + 流体",
         "工作盆 + 搅拌器 + 烈焰人；酸 / 水经泵", pill("需新配方", "part")],
        ["B3 二级逆流浸出", "<code>leach_b2_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "2× <code>leach_residue</code> + 1000 mB <code>sulfuric_acid</code> + 1000 mB <code>minecraft:water</code>",
         "2× <code>leach_cake_&lt;ore&gt;</code> + 2× <code>leach_residue</code>", "160", "应力 + 热 + 流体",
         "第二级工作盆；用新酸浸一级残渣，体现逆流", pill("需新配方", "part")],
        ["B4 溶剂萃取", "<code>sx_b_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "4× <code>leach_cake_&lt;ore&gt;</code>（两级各 2）+ 2× <code>p507_extractant</code> + 500 mB <code>sulfuric_acid</code>",
         "3× <code>refined_&lt;ore&gt;</code> + 3× <code>leach_residue</code>", "140", "应力 + 热 + 流体",
         "萃取盆 + 搅拌器 + 烈焰人；P507 / 酸走带 / 泵", pill("需新配方", "part")],
        ["B5 还原 / 电积", "<code>reduce_b_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "3× <code>refined_&lt;ore&gt;</code> + 2× <code>minecraft:coal</code>（镍 / 钴可用 2000 mB H₂）",
         "9× 锭 + 3× <code>leach_residue</code>", "200", "应力 + 热（+ H₂ 气体）",
         "工作盆 + 搅拌器 + 烈焰人；铜 / 稀土支线可改用现有电解池", pill("需新配方", "part")],
        ["B6 副产回收", "<code>byproduct_b_&lt;ore&gt;</code> ×5", "<code>create:mixing</code> + <code>heated</code>",
         "8× <code>leach_residue</code> + 500 mB <code>sulfuric_acid</code> + 2× <code>minecraft:calcite</code>",
         "9× 副产粒（银 / 钴 / 镍，= 1 锭当量）+ 1× <code>leach_residue</code>", "160", "应力 + 热",
         "副产回收盆 + 搅拌器 + 烈焰人；残渣走带", pill("需新配方", "part")],
        ["B7 尾矿", "<code>leach_residue_disposal</code>", "<code>create:compacting</code>",
         "1× <code>leach_residue</code> + 250 mB <code>minecraft:water</code>", "1× <code>minecraft:gravel</code>",
         "80", "应力", "工作盆 + 压床", pill("需新配方", "part")],
        ["B8 非金属浮选（3 矿）", "<code>float_b_&lt;ore&gt;</code> ×3", "<code>create:mixing</code> + <code>heated</code>",
         "5× dust / rock + 250 mB <code>sodium_hydroxide_solution</code> + 500 mB <code>minecraft:water</code>",
         "6× 同 dust / rock + 1× <code>leach_residue</code>（+50% 富集）", "120", "应力 + 热 + 流体",
         "浮选盆 + 搅拌器 + 烈焰人；碱液经泵", pill("需新配方", "part")],
    ]
    B_MAP = [
        ["锡 cassiterite", "<code>tin_ingot</code> ×9", "<code>silver_nugget</code> ×9"],
        ["铅 galena", "<code>lead_ingot</code> ×9", "<code>silver_nugget</code> ×9"],
        ["镍 nickel", "<code>nickel_ingot</code> ×9", "<code>cobalt_nugget</code> ×9"],
        ["锰 manganese", "<code>manganese_ingot</code> ×9", "<code>nickel_nugget</code> ×9"],
        ["钴 cobalt", "<code>cobalt_ingot</code> ×9", "<code>nickel_nugget</code> ×9"],
    ]
    B_BALANCE = [
        ["主金属", "9 锭 / 方块", "9.00× 方块", "4.50× 单元", "3 refined × 3 锭"],
        ["副产 credits", "9 粒 = 1 锭当量 / 方块", "1.00× 方块", "0.50× 单元", "银 / 钴 / 镍，单独计"],
        ["合计", "10 锭当量 / 方块", "10.00× 方块", "5.00× 单元", "主金属 + 副产"],
        ["非金属（2 方块）", "5 dust → 6 浮选 → 24 dust", "12.00× 方块", "4.80× 单元", "2.50 × 1.2 × 4"],
    ]
    ab_route_b = (
        '<p class="sub"><b>定位：</b>复杂高倍线，<b>后续 / 未实装</b>。在 A 的共享前期上，用<b>焙烧 + 两级逆流浸出 + 溶剂萃取 + 还原 / 电积 + 副产回收 + 酸再生</b>把同一矿石单元的总金属当量回收出来。'
        '主金属与副产 credits 分开算；不靠凭空多出金属。B 使用 P507（主线耗材），不使用滤布 / 熔盐 / 铜阳极。</p>'
        + '<div class="tip sub"><b>质量平衡：</b>1 个矿石方块（2 粗矿）设计含 <b>9 主金属 + 1 副产 = 10 当量</b>。A 的火法回收 6 主金属（约 67%）；'
        'B 的湿法 + 渣再处理回收 9 主金属（100% 设计上限）+ 1 副产。B 的 9 不是「多出来的金属」，是同一矿石里 A 没回收的部分；'
        '实际产线可按 90–95% 调，本页用整数 batch 表示上限。</div>'
        + table(["步骤", "recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器 / 物流", "状态"], B_ROWS, "spectable maptable")
        + '<h3>B · 每个矿石的产物映射</h3>'
        + table(["矿", "主金属（×9 / 方块）", "副产（×9 粒 / 方块）"], B_MAP)
        + '<h3>B · 平衡算账（1 方块 = 2 粗矿 = 1 batch）</h3>'
        + table(["口径", "每方块串", "矿方块", "矿石单元", "倍率串"], B_BALANCE)
        + '<div class="box"><h3>B · worked example · 锡石（1 方块 batch）</h3><ul class="def">'
        '<li>1 方块 → 2 crushed_cassiterite（共享前期）。</li>'
        '<li>2 × <code>roast_b_cassiterite</code>：2 crushed + 1000 mB O₂ → 2 roasted（氧化矿，无 SO₂）。</li>'
        '<li>2 × <code>leach_b1_cassiterite</code>：2 roasted + 1500 H₂SO₄ + 2000 水 → 2 cake + 2 residue。</li>'
        '<li>2 × <code>leach_b2_cassiterite</code>：2 residue + 1000 H₂SO₄ + 1000 水 → 2 cake + 2 residue（二级逆流）。</li>'
        '<li>1 × <code>sx_b_cassiterite</code>：4 cake + 2 P507 + 500 H₂SO₄ → 3 refined + 3 residue。</li>'
        '<li>1 × <code>reduce_b_cassiterite</code>：3 refined + 2 煤 → <b>9 锡锭</b> + 3 residue。</li>'
        '<li>1 × <code>byproduct_b_cassiterite</code>：8 residue + 500 H₂SO₄ + 2 方解石 → <b>9 silver_nugget（= 1 银锭当量）</b> + 1 residue。</li>'
        '<li>1 × <code>leach_residue_disposal</code>：1 residue + 250 水 → 1 gravel。</li>'
        '<li><b>主金属 9.00× 方块 / 4.50× 单元；副产 1.00× / 0.50×；合计 10.00× / 5.00×。</b>毛 = 净（主金属不吃同种金属）。</li>'
        '<li>辅料：H₂SO₄ 3500 mB、煤 2、P507 2、O₂ 1000 mB（焙烧；再生另 +500）、水 3250 mB、方解石 2、尾矿 1 → 1 砾石。</li>'
        '<li><b>酸再生：</b>硫化矿（B 内的方铅；酸线的硫铁）焙烧出 1000 mB SO₂ → 经现有气体线制 1000 mB H₂SO₄（另需 500 mB O₂），可抵 3500 中的 1000；氧化矿无再生。</li>'
        '</ul></div>'
        '<div class="box"><h3>B · worked example · 萤石（2 方块 batch）</h3><ul class="def">'
        '<li>2 方块 → 5 fluorite_dust → <code>float_b_fluorite</code>：5 dust + 250 NaOH + 500 水 → 6 dust + 1 residue。</li>'
        '<li>6 × <code>refine_fluorite</code> → 6 refined；6 × 压实 ×4 → <b>24 fluorite_dust</b>。</li>'
        '<li>24 ÷ 2 = <b>12.00× 方块</b>；24 ÷ 5 = <b>4.80× 单元</b>。副产：1 尾矿 → 1 砾石。</li>'
        '</ul></div>'
        '<div class="note"><h3>B · 主线 DoD（本轮）</h3><ul class="def">'
        '<li>共享前期 12 条粉碎改完；5 条 <code>roast_b_*</code>、5 条 <code>leach_b1_*</code>、5 条 <code>leach_b2_*</code>、5 条 <code>sx_b_*</code>、5 条 <code>reduce_b_*</code>、5 条 <code>byproduct_b_*</code>、3 条 <code>float_b_*</code>、1 条尾矿、1 条 P507。</li>'
        '<li>实测 1 方块 → 9 主金属 + 1 副产当量（10.00× / 5.00×）；非金属 2 方块 → 24 粉（12.00× / 4.80×）。</li>'
        '<li>11 件新物品：5 roasted + 5 leach_cake + 1 leach_residue；P507 复用现有物品。</li>'
        '<li>不新增机器 / recipe 类型 / 方块；不使用滤布 / 熔盐 / 铜阳极；铜 / 稀土支线才用现有电解池。</li>'
        '</ul></div>'
    )

    # ---------- 06 主线耗材 ----------
    AB_CONSUMABLE_ROWS = [
        ["P507 萃取剂", "<code>p507_extractant</code>", "<b>B 后续</b>（溶剂萃取）", "B 后续的 <code>sx_b_*</code> 每方块吃 2；A 不用", "B 后续再做（500 mB 磷酸 + 1 乙醇 + 1 苯 → 2 P507）"],
        ["滤布", "<code>filter_cloth</code>", "<b>另一条线</b>（稀土压滤）", "A/B 主线不用；B 的固液分离折进 mixing 输出，不单独建模滤布", "本轮不做"],
        ["熔盐", "<code>molten_salt</code>", "<b>另一条线</b>（钕电解）", "只服务 <code>electrolytic_neodymium</code>", "本轮不做"],
        ["铜阳极板", "<code>copper_anode</code>", "<b>另一条线</b>（原版铜电解）", "只服务 <code>electrolytic_copper</code>；12 矿主线不用", "本轮不做"],
        ["H₂SO₄ / NaOH / O₂ / H₂", "现有流体", "<b>主线试剂</b>", "A 渣回收 1000 mB H₂SO₄ / 方块；B 浸出 3500 mB / 方块；NaOH 只用于 B 非金属浮选", "现有气体 / 酸线供给，不新增生产配方"],
    ]
    AB_P507_ROWS = [
        ["P507 萃取剂（B 后续）", "<code>p507_extractant</code>", "<code>create:mixing</code> + <code>heated</code>",
         "500 mB <code>phosphoric_acid</code> + 1× <code>ethanol</code> + 1× <code>benzene</code>",
         "2× <code>p507_extractant</code>", "120", "应力 + 热", "工作盆 + 搅拌器 + 烈焰人",
         "<code>data/unit_operations/recipe/p507_extractant.json</code>", pill("B 后续", "warn")],
    ]
    AB_OTHER_CONSUMABLES = [
        ["滤布（稀土压滤）", "<code>filter_cloth</code>", "<code>create:mechanical_crafting</code>",
         "pattern <code>SSS / SWS / (空)</code>：5 string + 1 <code>#minecraft:wool</code>", "2× filter_cloth", "—", "应力",
         "Mechanical Crafter", "<code>recipe/filter_cloth.json</code>", pill("另一条线", "warn")],
        ["熔盐（钕电解）", "<code>molten_salt</code>", "<code>create:mixing</code> + <code>heated</code>",
         "2× <code>salt</code>", "1000 mB <code>molten_salt</code>", "100", "应力 + 热", "工作盆 + 搅拌器 + 烈焰人",
         "<code>recipe/molten_salt.json</code>", pill("另一条线", "warn")],
        ["铜阳极（原版铜电解）", "<code>copper_anode</code>", "<code>create:compacting</code> + <code>heated</code>",
         "4× <code>minecraft:copper_ingot</code>", "1× <code>copper_anode</code>", "100", "应力 + 热", "工作盆 + 压床",
         "<code>recipe/copper_anode.json</code>", pill("另一条线", "warn")],
    ]
    ab_consumables = (
        table(["耗材 / 试剂", "id", "归属", "主线用量 / 说明", "本轮动作"], AB_CONSUMABLE_ROWS, "spectable maptable")
        + '<h3>06.1 B 后续耗材 · 精确配方（未开工）</h3>'
        + table(["耗材", "建议 recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器", "文件", "状态"], AB_P507_ROWS, "spectable maptable")
        + '<h3>06.2 另一条线耗材（不在本轮，仅保留方案）</h3>'
        + table(["耗材", "建议 recipe id", "type", "精确输入", "精确输出", "time", "动力", "机器", "文件", "状态"], AB_OTHER_CONSUMABLES, "spectable maptable")
        + '<div class="tip sub"><b>结论：</b>主线必做的新耗材只有 <b>P507（仅 B）</b>；滤布 / 熔盐 / 铜阳极全部移到「另一条线」，不进 A/B 主线 DoD。'
        '硫酸 / 碱 / 氧 / 氢都用现有气体 / 酸线，不在本轮新增生产配方。</div>'
    )

    # ---------- 07 酸 / 气体 ----------
    AB_ACID_ROWS = [
        ["A", "渣回收：1 slag + 500 mB H₂SO₄ + 1 煤", "1000 mB / 方块", "无（氧化矿 / 火法）", "12 条 refine_* 仍水 + 方解石"],
        ["B", "焙烧 + 两级浸出 + 萃取 + 副产回收", "3500 mB / 方块", "硫化矿（方铅 / 硫铁）1000 mB / 方块", "12 条 refine_* 仍水 + 方解石；B 另走浸出"],
    ]
    ab_acid = (
        table(["路线", "酸用途", "H₂SO₄ 消耗", "酸再生", "12 条通用 refine_*"], AB_ACID_ROWS, "spectable maptable")
        + '<div class="tip sub"><b>12 条通用 refine_* 仍不接酸 / 碱 / 滤布</b>；A 的酸只用于渣回收，B 的酸用于浸出 / 萃取 / 副产回收。'
        '酸由现有气体线自产（硫铁矿 → SO₂ → SO₃ → H₂SO₄；氯碱 → NaOH），不新增酸类配方。</div>'
        + '<h3>07.1 现有气体 / 酸线（证据）</h3>'
        + gas_block
    )

    # ---------- 08 实装清单两栏 ----------
    AB_MAIN_ROWS = [
        ["共享", "12 条 <code>ore_*_crush</code> 改 2.00 / 2.50", "12 条 JSON 改", "已实装"],
        ["A", "5 条 <code>refined_smelt_*</code> 改 mixing；5 条 <code>slag_recover_a_*</code>；1 条 <code>leach_residue_disposal</code>", "11 条 JSON + 6 件物品", "已实装"],
        ["B", "5 roast + 5 leach1 + 5 leach2 + 5 sx + 5 reduce + 5 byproduct + 3 float + 1 P507 + 1 residue", "35 条 JSON + 11 件物品", "后续 / 未实装"],
        ["共用", "构建 + 自测 + JEI 现有分类；不新增机器 / recipe 类型 / 方块", "—", "已实装"],
    ]
    AB_OTHER = [
        ["路线 B（复杂高倍线）", "焙烧 + 两级逆流浸出 + 溶剂萃取 + 还原 / 电积 + 副产回收 + 酸再生", "后续"],
        ["旁路", "钨 / 钼洗矿直出精矿；锡 / 铅原矿直熔；九粒合成；钛 / 硫焙烧直出", "另一 / 后续步骤"],
        ["稀土 / 贵金属 / 基岩-金", "<code>re_*</code> / 阳极泥 / 基岩合金链", "另一条线"],
        ["机器合成配方", "分选机、磁压机、化学池 / 电解池 / 气体网 / 光刻机结构件", "另一个步骤"],
        ["耗材", "P507（B 后续）、滤布（稀土压滤）、熔盐（钕电解）、铜阳极（原版铜电解）", "另一条线 / 后续"],
        ["大型机器", "3×3×2 熔盐槽、3×3×3 / 柱式萃取塔", "后续评估"],
        ["下游", "高纯铜 / 铁 / 锌锭、分选机、低品位岩石富集", "后续"],
    ]
    AB_DOD = [
        "共享：12 条粉碎改完，金属 2.00 / 非金属 2.50；构建 + 自测绿。<b>已实装</b>。",
        "A：1 方块 → 6 锭（6.00× / 3.00×）；2 方块 → 20 粉（10.00× / 4.00×）；6 件新物品。<b>已实装</b>。",
        "B：1 方块 → 9 主金属 + 1 副产当量（10.00× / 5.00×）；2 方块 → 24 粉（12.00× / 4.80×）；11 件新物品。<b>后续 / 未实装</b>。",
        "A 的 P507 / 滤布 / 熔盐 / 铜阳极均不需要；B 后续才需要 P507。",
        "无新增机器 / recipe 类型 / 方块 / blockstate；机器合成配方不在本轮。",
        "预览页双跑逐字节一致；大小 / SHA 更新。",
    ]
    ab_impl = (
        '<h3>08.1 主线必做（本轮）</h3>'
        + table(["归属", "内容", "落点", "优先级"], AB_MAIN_ROWS, "spectable maptable")
        + '<h3>08.2 另一 / 后续步骤（不在本轮）</h3>'
        + table(["类别", "内容", "归属"], AB_OTHER, "spectable maptable")
        + '<h3>08.3 主线 DoD</h3><ul class="def">'
        + "".join("<li>%s</li>" % x for x in AB_DOD)
        + '</ul><h3>08.4 已实装顺序（A）</h3><ol class="steps">'
        '<li>共享前期：12 条 <code>ore_*_crush</code> 已改 2.00 / 2.50。<b>已实装</b>。</li>'
        '<li>A：5 条金属熔炼 + 5 条渣回收 + 1 条尾矿 + 6 件物品。<b>已实装</b>。</li>'
        '<li>生成器分桶已改为按首产物分类；预览重出。</li>'
        '</ol>'
        '<h3>08.5 B 后续实现顺序（未开工）</h3><ol class="steps">'
        '<li>共享前期已完成，B 直接复用。</li>'
        '<li>5 焙烧 + 5 一级浸出 + 5 二级浸出 + 5 萃取 + 5 还原 + 5 副产 + 3 浮选 + P507 + 尾矿 + 11 件物品。</li>'
        '</ol>'
    )

    # ---------- 09 拍板 ----------
    AB_DECISION_ROWS = [
        ["选 A 还是 B", "<b>A 已实装</b>；B 为后续高投入高收益可选", "A 5 步、设备少、6.00× / 10.00×；B 9 步、P507 / 浸出 / 萃取、10.00× / 12.00×", "A 已落地；B 后续评估，共享前期可直接复用"],
        ["共享前期 2.00 / 2.50", "<b>已实装</b>：12 条粉碎（金属 2.00 / 非金属 2.50）", "两段破碎 / 细磨提高解离度；processing_time +10–20%", "若回退，A/B 倍率整体按 1.75 / 2.00 折算"],
        ["B 副产 credits 1.00× 方块", "后续：9 粒副产 = 1 锭当量 / 方块", "副产金属单独计，不混进主金属；银 / 钴 / 镍", "若嫌高，可降到 0.50× 方块（4–5 粒）"],
        ["B 的 P507 是否主线", "后续：B 主线；A 不用", "溶剂萃取是 B 的核心复杂度；P507 用现有乙醇 / 苯 / 磷酸生产", "B 未开工；A 不需要 P507"],
        ["机器合成 / 旁路范围", "不在本轮：只做 12 矿主线", "用户口径：机器配方与旁路是另一步骤", "附录保留，不占主线 DoD"],
    ]
    ab_decisions = (
        table(["事项", "默认实现（已选定）", "理由", "备注"], AB_DECISION_ROWS, "spectable maptable")
        + '<div class="tip sub"><b>A 已在磁盘实装（共享前期 + A 的 11 条 recipe + 6 件物品）</b>；B 仍是后续可选，旁路、稀土、机器合成配方、大型机器全部在 08.2「另一 / 后续步骤」。'
        '后续若要做 B，直接复用 A 的共享前期。</div>'
    )

    # ---------- 02.5 前中后期差距对比 ----------
    AB_GAP_MATRIX = [
        ["前期 · 改前基线", "1.75 / 1.00", "2.00 / 1.00", "0", "金属 1.75 / 1.00", "粉碎 + 洗矿（粉碎轮 / 鼓风机）", "0 新（现有）", "应力、水", "低"],
        ["前期 · A / B", "2.00 / 1.00", "2.50 / 1.00", "0", "金属 2.00 / 1.00；非金属 2.50 / 1.00", "两段粉碎 / 细磨；仍是粉碎轮", "0 新 + 12 条改 / 0 件", "应力、time +10–20%", "低"],
        ["中期 · 改前基线", "3.50 / 2.00", "8.00 / 4.00", "0", "金属 3.50 / 2.00；非金属 8.00 / 4.00", "精制 + 熔炼 / 压实；工作盆 + 烈焰人", "0 新（现有 24 条）/ 0 件", "应力 + 热；水 500 + 方解石 1", "中"],
        ["中期 · A（已实装）", "4.00 / 2.00", "10.00 / 4.00", "0", "金属 4.00 / 2.00；非金属 10.00 / 4.00", "精制 + 熔炼 ×2；同基线机器", "0 新 + 5 条改 / 0 件", "水 500 + 方解石 1 + 煤 1", "中"],
        ["中期 · B（后续）", "9.00 / 4.50", "12.00 / 4.80", "0（副产在后期）", "金属 9.00 / 4.50；非金属 12.00 / 4.80", "焙烧 + 两级逆流浸出 + 溶剂萃取 + 还原", "29 新 / 11 件", "H₂SO₄ 3000 + O₂ 1000 + P507 2 + 水 3000 + 煤 2", "高"],
        ["后期 · 改前基线", "—", "—", "—", "—", "未实装", "—", "—", "—"],
        ["后期 · A（已实装）", "6.00 / 3.00", "10.00 / 4.00", "0", "金属 6.00 / 3.00；非金属 10.00 / 4.00", "渣回收 + 尾矿；工作盆 + 压床", "6 新 / 6 件", "H₂SO₄ 500 / slag + 煤 1", "中"],
        ["后期 · B（后续）", "主 9.00 / 4.50", "12.00 / 4.80", "1.00 / 0.50", "合计 10.00 / 5.00", "副产回收 + 酸再生；工作盆 + 气体网", "6 新 / 0 件", "H₂SO₄ 500 + 方解石 2 + 水 250", "高"],
    ]
    ab_gap_matrix = (
        '<p class="sub">读法：每行是一个「阶段 × 路线」；「主金属」与「非金属」都是<b>矿方块 / 矿石单元</b>两个口径；「新增」是相对上一阶段。'
        'B 的副产 credits 只在后期出现（中期先把主金属回收完）。所有数字与 01 / 03 / 07 一致。</p>'
        + table(["阶段 · 路线", "主金属（方块 / 单元）", "非金属（方块 / 单元）", "副产 credits（方块 / 单元）", "合计", "关键工序 / 机器", "新增 recipe / 物品", "主要辅料 / 能耗", "复杂度 / 成本"], AB_GAP_MATRIX, "spectable maptable")
    )

    AB_GAP_DELTA = [
        ["改前 前→中 · 金属", "+1.75 / +1.00", "—", "精制 + 熔炼", "24 现有 / 0", "水 + 方解石 + 热", "+1.75 ÷ 24 = +0.073×", "—（0 新增）", "—（0 新机器）"],
        ["改前 前→中 · 非金属", "—", "+6.00 / +3.00", "精制 + 压实", "24 现有 / 0", "水 + 方解石 + 热", "+6.00 ÷ 24 = +0.25×", "—（0 新增）", "—（0 新机器）"],
        ["A 已实装 前→中 · 金属", "+2.00 / +1.00", "—", "精制 + 熔炼（现成机器）", "0 新 + 5 改 / 0", "水 + 方解石 + 煤", "+2.00 ÷ 5 改 = +0.40×", "0 新增", "0 新机器"],
        ["A 已实装 前→中 · 非金属", "—", "+7.50 / +3.00", "精制 + 压实（现成）", "0 新 / 0", "水 + 方解石", "现有配方，0 新 recipe", "0 新增", "0 新机器"],
        ["A 已实装 中→后 · 金属", "+2.00 / +1.00", "—", "渣回收 + 尾矿", "6 新 / 6", "H₂SO₄ + 煤", "+2.00 ÷ 6 = +0.33×", "+2.00 ÷ 6 = +0.33×", "0 新机器"],
        ["A 已实装 中→后 · 非金属", "0", "0", "无", "0", "—", "—", "—", "—"],
        ["B 后续 前→中 · 金属", "+7.00 / +3.50", "—", "焙烧 + 两级浸出 + 萃取 + 还原", "29 新 / 11", "H₂SO₄ 3000 + O₂ 1000 + P507 2 + 水 3000 + 煤 2", "+7.00 ÷ 29 = +0.24×", "+7.00 ÷ 11 = +0.64×", "0 新机器"],
        ["B 后续 前→中 · 非金属", "—", "+9.50 / +3.80", "浮选 + 现有精制 / 压实", "3 新 / 0", "NaOH 250 + 水 500", "+9.50 ÷ 3 = +3.17×", "0 新增", "0 新机器"],
        ["B 后续 中→后 · 金属", "+1.00 / +0.50（副产）", "—", "副产回收 + 酸再生", "6 新 / 0", "H₂SO₄ 500 + 方解石 2 + 水 250", "+1.00 ÷ 6 = +0.17×", "0 新增", "0 新机器"],
        ["B 后续 vs A · 总差（合计）", "主 +3.00 / +1.50；副 +1.00 / +0.50", "+2.00 / +0.80", "B 多湿法段（焙烧 / 浸出 / 萃取）", "+29 新 / +5", "多酸 / 气 / P507", "+4.00 ÷ 29 = +0.14×（合计）", "+4.00 ÷ 5 = +0.80×（合计）", "0 新机器"],
    ]
    ab_gap_delta = (
        '<p class="sub">Δ = 本阶段合计 − 上一阶段合计。最后一列把「每多 1 条配方 / 1 件物品 / 1 台机器」换来的矿方块倍率增益单独列出。'
        '「0 新机器」= <b>0 种新机器方块</b>；B 需要更多工作盆 / 压床<b>实例</b>，但都是现有方块，所以机器增益按 0 计，'
        '避免把「现有机器跑新配方」算成新机器成本。</p>'
        + table(["路线 / 增量", "主金属 Δ（方块 / 单元）", "非金属 Δ（方块 / 单元）", "新增工序 / 机器", "新增 recipe / 物品", "新增试剂", "配方增益", "物品增益", "机器增益"], AB_GAP_DELTA, "spectable maptable")
    )

    ab_gap_chart = (
        '<div class="barchart">'
        '<div class="bar-row"><div class="bar-stage">前期</div><div class="bar-lines">'
        '<div class="bar-line"><span class="bar-name">改前</span><div class="bar-track"><div class="bar base" style="width:17.5%"></div></div><span class="bar-val">1.75×</span></div>'
        '<div class="bar-line"><span class="bar-name">A</span><div class="bar-track"><div class="bar a" style="width:20%"></div></div><span class="bar-val">2.00×</span></div>'
        '<div class="bar-line"><span class="bar-name">B 后续</span><div class="bar-track"><div class="bar b" style="width:20%"></div></div><span class="bar-val">2.00×</span></div>'
        '</div></div>'
        '<div class="bar-row"><div class="bar-stage">中期</div><div class="bar-lines">'
        '<div class="bar-line"><span class="bar-name">改前</span><div class="bar-track"><div class="bar base" style="width:35%"></div></div><span class="bar-val">3.50×</span></div>'
        '<div class="bar-line"><span class="bar-name">A</span><div class="bar-track"><div class="bar a" style="width:40%"></div></div><span class="bar-val">4.00×</span></div>'
        '<div class="bar-line"><span class="bar-name">B 后续</span><div class="bar-track"><div class="bar b" style="width:90%"></div></div><span class="bar-val">9.00×</span></div>'
        '</div></div>'
        '<div class="bar-row"><div class="bar-stage">后期</div><div class="bar-lines">'
        '<div class="bar-line"><span class="bar-name">改前</span><div class="bar-track"></div><span class="bar-val">未实装</span></div>'
        '<div class="bar-line"><span class="bar-name">A</span><div class="bar-track"><div class="bar a" style="width:60%"></div></div><span class="bar-val">6.00×</span></div>'
        '<div class="bar-line"><span class="bar-name">B 后续</span><div class="bar-track"><div class="bar b" style="width:90%"></div><div class="bar-seg" style="width:10%"></div></div><span class="bar-val">10.00×（主 9.00 + 副 1.00）</span></div>'
        '</div></div>'
        '<div class="bar-legend"><span><i style="background:#6f6a60"></i>改前基线</span><span><i style="background:var(--ok)"></i>A 已实装</span><span><i style="background:var(--orange)"></i>B 后续（主金属）</span><span><i style="background:var(--warn)"></i>B 后续（副产）</span></div>'
        '<p class="bar-note">条长 = 主金属矿方块倍率，满格 10.00×。B 后期 10.00× = 主 9.00× + 副 1.00×；改前基线后期未实装，A 已实装。</p>'
        '</div>'
    )

    ab_gap_conclusion = (
        '<div class="box"><h3>一句话结论</h3><ul class="def">'
        '<li><b>A 已实装；性价比最高的增量在「前→中」</b>：金属 +2.00× 方块只靠 5 条改造配方、0 新物品、0 新机器；非金属 +7.50× 方块靠现有精制 / 压实。A 的后期 +2.00× 要 6 条新配方 + 6 件物品，仍然便宜，但增益小于前→中。</li>'
        '<li><b>B 若后续实装，额外复杂度主要花在「前→中」</b>：29 条新配方 + 11 件物品，换来 B 自己的前→中 +7.00× 金属方块（A 同段是 +2.00×；B 中期相对 A 是 +5.00×）；'
        '后期副产回收只多 6 条配方换 +1.00×。B 的贵不在后期，而在焙烧 / 两级浸出 / 萃取 / 还原这一段。</li>'
        '<li><b>建议：</b>A 已落地，可直接跑通 12 矿主线；B 作为后续高投入高收益选项，已有酸 / 气 / 萃取基础时再评估。'
        '两者共享前期，B 可直接复用 A 的前期，不需要拆 A。</li>'
        '</ul></div>'
    )

    html_doc = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>倍矿 · 精制矿路线（配方预览）</title>
<style>
:root{
  --charcoal:#26231F; --charcoal2:#2e2a25; --charcoal3:#35302a;
  --rice:#A8A292; --rice-hi:#D8D2C4; --rice-lo:#6f6a60;
  --orange:#C4602A; --orange-d:#96481E; --orange-hi:#E0844A;
  --line:#403a33; --ok:#7f9a5a; --warn:#c99a45;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{
  background:var(--charcoal); color:var(--rice);
  font-family:"Segoe UI","Microsoft YaHei",system-ui,-apple-system,"Noto Sans SC",sans-serif;
  line-height:1.62; font-size:15px; -webkit-font-smoothing:antialiased;
}
.wrap{max-width:1120px;margin:0 auto;padding:32px 20px 80px}
h1,h2,h3{color:var(--rice-hi);font-weight:650;letter-spacing:.3px}
h1{font-size:26px;margin:0 0 6px}
h2{font-size:19px;margin:44px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}
h2 .n{color:var(--orange);font-weight:700;margin-right:10px}
h3{font-size:16px;margin:22px 0 10px;color:var(--orange-hi)}
p{margin:8px 0}
code{font-family:"Cascadia Code",Consolas,monospace;font-size:.86em;color:var(--orange-hi);
     background:#1d1b18;border:1px solid var(--line);border-radius:4px;padding:1px 5px}
.sub{color:var(--rice-lo);font-size:12.5px}
.lead{max-width:820px}
header.top{margin-bottom:26px}
.title-row{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px}
.badge{font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;border:1px solid var(--line);background:#1f1c19}
.badge.ok{color:#cfe0b8;border-color:#4d5e3a;background:#232a1d}
.badge.part{color:#e9c3ab;border-color:#7a4526;background:#2e2118}
.badge.warn{color:#f0d6a2;border-color:#6b5527;background:#2c2417}
.badge.info{color:#e9c3ab;border-color:#7a4526;background:#2e2118}
.ico{display:inline-block;vertical-align:middle;image-rendering:pixelated;border-radius:3px}
.ico-ph{display:inline-block;vertical-align:middle;background:var(--charcoal3);border:1px solid var(--line);border-radius:3px}

/* 口径 */
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.box{background:var(--charcoal2);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.box h3{margin-top:0}
.def{list-style:none;padding:0;margin:0}
.def li{padding:7px 0;border-bottom:1px dashed var(--line)}
.def li:last-child{border-bottom:none}
.def b{color:var(--rice-hi)}
.tip{border-left:3px solid var(--orange);padding:10px 14px;background:#2b2219;border-radius:0 8px 8px 0;margin:12px 0}

/* 流程 */
.flow{display:flex;align-items:stretch;gap:0;flex-wrap:wrap;background:var(--charcoal2);
      border:1px solid var(--line);border-radius:12px;padding:18px}
.fnode{flex:1 1 120px;min-width:110px;background:var(--charcoal3);border:1px solid var(--line);
       border-radius:9px;padding:12px;text-align:center}
.fnode.hi{border-color:var(--orange-d);background:#33251b}
.fnode.out{border-color:#4d5e3a;background:#232a1d}
.frole{color:var(--rice-hi);font-weight:650}
.fdesc{font-size:11.5px;color:var(--rice-lo);margin-top:2px}
.farrow{flex:0 0 auto;display:flex;flex-direction:column;justify-content:center;align-items:center;
        padding:0 8px;color:var(--orange);font-size:12px;font-weight:600;text-align:center;min-width:70px}
.farrow .sub{color:var(--rice-lo);font-weight:400;font-size:10.5px}

/* 表格 */
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--charcoal2)}
table{border-collapse:collapse;width:100%%;min-width:960px;font-size:13.5px}
th,td{text-align:left;padding:11px 12px;border-bottom:1px solid var(--line);vertical-align:middle}
th{background:#1f1c19;color:var(--rice-hi);font-weight:600;position:sticky;top:0;white-space:nowrap}
tbody tr:hover{background:#2b2722}
tbody tr:last-child td{border-bottom:none}
.orecell{display:flex;align-items:center;gap:10px}
.orecell b{color:var(--rice-hi)}
.orecell .sub{display:block}
.c-mul b{color:var(--orange-hi);font-size:15px}
.c-mul .sub{display:block}
.c-id code{font-size:11.5px;line-height:1.5;display:inline-block}
.c-crush .sub,.c-ref .sub,.c-out .sub{display:block;margin-top:3px}

/* 配方卡 */
.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:var(--charcoal2);border:1px solid var(--line);border-radius:12px;padding:0;overflow:hidden}
.card-h{display:flex;align-items:center;gap:9px;padding:12px 14px;background:#1f1c19;border-bottom:1px solid var(--line)}
.card-h b{color:var(--rice-hi);font-size:14.5px}
.card-h .sub{margin-left:auto}
.recipe{padding:12px 14px;border-bottom:1px dashed var(--line)}
.recipe:last-child{border-bottom:none}
.rc-title{font-size:12.5px;color:var(--rice-lo);margin-bottom:8px}
.rc-title code{font-size:11px}
.rc-body{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.rc-io{flex:1 1 auto;min-width:130px}
.rc-label{font-size:11px;color:var(--rice-lo);margin-bottom:5px}
.arrow{color:var(--orange);font-size:20px;font-weight:700}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{display:inline-flex;align-items:center;gap:5px;background:var(--charcoal3);
      border:1px solid var(--line);border-radius:7px;padding:3px 7px;font-size:12px;color:var(--rice)}
.chip.out{border-color:#57452f}
.chip b{color:var(--orange-hi);font-weight:650}
.chip.fluid{color:#9fbcc4;border-color:#3c555c;background:#20302f}
.chip.tag{color:#c9b98f;border-color:#5c5232;background:#2a2518}
.chip-n{color:var(--rice-lo);font-size:11px}
.pct{color:var(--warn);font-size:11px}
.rc-meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.tagline{font-size:11px;color:var(--rice-lo);background:#1f1c19;border:1px solid var(--line);
         border-radius:6px;padding:2px 8px}
.tagline.heat{color:#e7b07f;border-color:#6b4526}

/* 三阶段：科技树 / 阶段表 / 机器卡 */
.stage{display:inline-block;font-size:11.5px;font-weight:700;letter-spacing:.4px;
       padding:2px 9px;border-radius:6px;border:1px solid var(--line)}
.stage-pre{color:#d9e6c6;background:#232a1d;border-color:#4d5e3a}
.stage-mid{color:#f0c69c;background:#2e2118;border-color:#7a4526}
.stage-late{color:#a9c4cc;background:#20302f;border-color:#3c555c}
.state{display:inline-block;font-size:11px;font-weight:600;padding:2px 8px;border-radius:999px}
.state.ok{color:#cfe0b8;background:#232a1d;border:1px solid #4d5e3a}
.state.warn{color:#f0d6a2;background:#2c2417;border:1px solid #6b5527}
.state.part{color:#e9c3ab;background:#2e2118;border:1px solid #7a4526}

/* 三阶段扩展：机器清单 / 工序 / 对照表 / 待补 */
.chip.m{color:#d8d2c4;border-color:#4a4238;background:#2a2621}
.steps{margin:2px 0 0;padding-left:18px}
.steps li{margin:2px 0;line-height:1.5}
.cmptable{min-width:900px}
.maptable{min-width:1000px}
.spectable{min-width:1280px}
.maptable td{font-size:12.5px;line-height:1.6}
.maptable code{font-size:11px}
.gaslist{margin:6px 0 0;padding-left:18px}
.gaslist li{margin:3px 0}
.gap-note{color:var(--rice-lo);font-size:12.5px;margin-top:8px}
.stage-legend{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0 0;font-size:12px;color:var(--rice-lo)}
.stage-legend .state{margin-left:2px}

/* 前中后期差距对比：CSS 条形图 */
.barchart{background:var(--charcoal2);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.bar-row{display:grid;grid-template-columns:56px 1fr;gap:12px;margin:12px 0}
.bar-row:first-child{margin-top:4px}
.bar-row:last-child{margin-bottom:4px}
.bar-stage{color:var(--rice-hi);font-weight:650;font-size:13px;padding-top:2px}
.bar-lines{display:flex;flex-direction:column;gap:6px}
.bar-line{display:grid;grid-template-columns:52px 1fr 76px;align-items:center;gap:8px}
.bar-name{font-size:11px;color:var(--rice-lo);text-align:right}
.bar-track{height:13px;background:#1f1c19;border:1px solid var(--line);border-radius:999px;overflow:hidden;display:flex}
.bar{height:100%%;border-radius:999px 0 0 999px}
.bar.base{background:#6f6a60}
.bar.a{background:var(--ok)}
.bar.b{background:var(--orange)}
.bar-seg{height:100%%;background:var(--warn)}
.bar-val{font-size:11px;color:var(--rice-hi);white-space:nowrap}
.bar-note{font-size:11px;color:var(--rice-lo);margin:2px 0 0 68px}
.bar-legend{display:flex;flex-wrap:wrap;gap:12px;margin-top:10px;font-size:11.5px;color:var(--rice-lo)}
.bar-legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:middle}

.techtree{display:flex;align-items:center;flex-wrap:wrap;gap:0;background:var(--charcoal2);
          border:1px solid var(--line);border-radius:12px;padding:16px;margin:6px 0 16px}
.tnode{flex:1 1 150px;display:flex;align-items:center;gap:10px;background:var(--charcoal3);
       border:1px solid var(--line);border-radius:9px;padding:11px 13px;min-width:150px}
.tnode.pre{border-color:#4d5e3a}
.tnode.mid{border-color:#7a4526}
.tnode.late{border-color:#3c555c}
.tnode b{display:block;color:var(--rice-hi);font-size:14px}
.tnode .sub{display:block;font-size:11px}
.tbadge{flex:0 0 auto;width:26px;height:26px;border-radius:50%%;display:flex;align-items:center;
        justify-content:center;font-weight:700;font-size:12px;background:#1f1c19;
        border:1px solid var(--line);color:var(--orange-hi)}
.tup{flex:0 0 auto;display:flex;flex-direction:column;align-items:center;justify-content:center;
     padding:0 10px;font-size:10.5px;color:var(--rice-lo);text-align:center;min-width:96px}
.tup .up-k{color:var(--orange);font-weight:700;font-size:11px;margin-bottom:2px}
.tup::after{content:"";display:block;width:100%%;height:1px;background:var(--line);margin-top:6px}

.c-stage .sub{display:block;margin-top:3px}
.stagetable{min-width:800px}

.machine{background:var(--charcoal2);border:1px solid var(--line);border-radius:12px;
         padding:0;margin:0 0 16px;overflow:hidden}
.m-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:12px 16px;
        background:#1f1c19;border-bottom:1px solid var(--line)}
.m-head b{color:var(--rice-hi);font-size:15px;flex:1 1 auto;min-width:180px}
.m-body{display:grid;grid-template-columns:200px 1fr;gap:16px;padding:16px}
.m-glyph{display:flex;flex-direction:column;align-items:center;justify-content:center;
         background:var(--charcoal3);border:1px solid var(--line);border-radius:10px;padding:10px}
.glyph{width:100%%;max-width:170px;height:auto}
.m-spec{display:grid;grid-template-columns:1fr 1fr;gap:8px 18px;margin:0}
.m-spec>div{display:flex;flex-direction:column;gap:1px}
.m-spec dt{font-size:10.5px;color:var(--rice-lo);letter-spacing:.3px;text-transform:uppercase}
.m-spec dd{margin:0;color:var(--rice);font-size:13px}
.m-spec dd b{color:var(--orange-hi)}
.m-note{padding:10px 16px;border-top:1px dashed var(--line);font-size:12.5px;color:var(--rice-lo);background:#241f1b}

/* 附录 */
.app{list-style:none;padding:0;margin:10px 0}
.app li{padding:7px 0;border-bottom:1px dashed var(--line);font-size:13px;line-height:1.9}
.app li:last-child{border-bottom:none}
.app code{font-size:11px}

.note{background:#2b2219;border:1px solid #6b5527;border-radius:10px;padding:14px 16px;margin:12px 0}
.note h3{margin-top:0;color:#f0d6a2}
.note.old{background:#232a2c;border-color:#3c555c}
.note.old h3{color:#9fbcc4}
.foot{margin-top:50px;padding-top:16px;border-top:1px solid var(--line);color:var(--rice-lo);font-size:12px}

@media (max-width:820px){
  .grid2,.cards{grid-template-columns:1fr}
  .wrap{padding:22px 14px 60px}
  h1{font-size:22px}
  .flow{padding:12px}
  .farrow{min-width:100%%;padding:6px 0}
  .techtree{padding:12px}
  .tup{min-width:100%%;padding:6px 0}
  .m-body{grid-template-columns:1fr}
  .m-spec{grid-template-columns:1fr}
}
</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <div class="title-row"><h1>倍矿 · 两路线施工图（A 标准 / B 高倍）</h1></div>
  <div class="badges">
    <span class="badge ok">A 已实装</span>
    <span class="badge part">B 后续</span>
    <span class="badge warn">未实机</span>
    <span class="badge info">主线范围</span>
    <span class="badge info">旁路/机器配方在另一步骤</span>
  </div>
  <p class="lead sub">本轮只做 <b>12 矿通用主线</b>：矿 → 粉碎 → 精制 / 浸出 → 熔炼 / 电解 / 回收 → 锭 / 精矿。A/B 共享前期，中后期分叉：A 标准现实线（6.00× 金属 / 10.00× 非金属粉），B 复杂高倍线（主 9.00× + 副产 1.00× = 10.00×，非金属 12.00×）。旁路、稀土 / 贵金属、机器合成配方、大型机器全部在 08.2「另一 / 后续步骤」，不占主线 DoD。建议 id 都是施工命名，不是现有 id。</p>
</header>

<h2><span class="n">01</span>口径与主线范围</h2>
%(ab_scope)s

<h2><span class="n">02</span>路线对比矩阵（A vs B）</h2>
%(ab_compare)s

<h2><span class="n">02.5</span>前中后期差距对比</h2>
<p class="sub">这一节把「前 / 中 / 后」三个阶段 ×「改前基线 / A 已实装 / B 后续」摆在一起，先看差距，再看 03 的施工图。所有数字与 01 / 03 / 07 同一套口径。</p>
<h3>阶段 × 路线矩阵</h3>
%(ab_gap_matrix)s
<h3>阶段间增量 Δ（每多 1 条配方 / 1 件物品 / 1 台机器换来的增益）</h3>
%(ab_gap_delta)s
<h3>主金属倍率条形图（CSS，无外部库）</h3>
%(ab_gap_chart)s
%(ab_gap_conclusion)s

<h2><span class="n">03</span>共享前期施工图（A/B 共用）</h2>
%(ab_pre)s

<h2><span class="n">04</span>路线 A · 标准现实线（已实装）</h2>
%(ab_route_a)s

<h2><span class="n">05</span>路线 B · 复杂高倍线（后续 / 未实装）</h2>
%(ab_route_b)s

<h2><span class="n">06</span>主线耗材与试剂（按主线 / 旁路分开）</h2>
%(ab_consumables)s

<h2><span class="n">07</span>酸 / 气体与 12 条 refine_* 的边界</h2>
%(ab_acid)s

<h2><span class="n">08</span>实装清单：主线必做 / 另一步骤</h2>
%(ab_impl)s

<h2><span class="n">09</span>拍板点：选 A 还是 B</h2>
%(ab_decisions)s

<h2><span class="n">附录 A</span>当前磁盘 12 条路线（A 已实装）</h2>
<p class="sub"><b>这是磁盘当前真相：</b>A 已实装——共享前期 2.00 / 2.50、金属中期 4.00×、非金属 10.00×、后期渣回收 6.00× / 3.00×。B 仍是后续规格（未实装）。附录用于核对现有 recipe 与 A 的最终倍率。</p>
%(routes_table)s
%(accounts_block)s

<h2><span class="n">附录 B</span>已实装配方卡</h2>
<details><summary>展开 12 条配方卡（粉碎 / 精制 / 终处理）</summary>
%(recipe_cards)s
</details>

<h2><span class="n">附录 C</span>另一 / 后续步骤（不在本轮）</h2>
<div class="grid2">
<div class="box"><h3>旁路与其它线</h3><ul class="def">
<li><b>路线 B（复杂高倍线）</b>：焙烧 + 两级逆流浸出 + 溶剂萃取 + 还原 / 电积 + 副产回收；<b>后续 / 未实装</b>。</li>
<li><b>钨 / 钼洗矿直出精矿</b>：<code>ore_wolframite_wash</code> / <code>ore_molybdenite_wash</code>。</li>
<li><b>锡 / 铅原矿直熔</b>：<code>ore_*_smelt</code>；<b>九粒合成</b>：<code>ore_*_to_ingot</code>。</li>
<li><b>钛 / 硫焙烧直出</b>：<code>ore_ilmenite_roast</code> / <code>ore_pyrite_roast</code>。</li>
<li><b>稀土 / 贵金属 / 基岩-金</b>：<code>re_*</code>、阳极泥、基岩合金链。</li>
</ul></div>
<div class="box"><h3>机器合成 / 大型机器 / 耗材</h3><ul class="def">
<li><b>机器合成配方</b>：分选机、磁压机、化学池 / 电解池 / 气体网 / 光刻机结构件。</li>
<li><b>大型机器</b>：3×3×2 熔盐电解槽、3×3×3 / 柱式萃取塔。</li>
<li><b>耗材</b>：滤布（稀土压滤）、熔盐（钕电解）、铜阳极（原版铜电解）。</li>
<li><b>下游</b>：高纯铜 / 铁 / 锌锭、分选机、低品位岩石富集。</li>
</ul></div>
</div>

<h2><span class="n">附录 D</span>数据来源与当前磁盘事实</h2>
%(appendix)s
<p class="sub">读取的文件（24 条核心 + 12 条粉碎）：<br>%(source_files)s</p>
<div class="note">
<h3>核对结论 / 已发现差异（不掩盖）</h3>
<ul class="def">
<li><b>附录 A 是磁盘当前真相：</b>12 条 <code>refine_*</code> + 12 条 <code>refined_smelt_*</code> 已实装，前期 1.75、金属中期 3.50×、非金属 8.00×。A/B 的 2.00 / 2.50 前期与更高倍率是<b>施工规格，尚未落盘</b>。</li>
<li><b>12 条通用 <code>refine_*</code> 仍只吃水 500 + 方解石 1：</b>A 不接酸；B 的酸用在焙烧 / 浸出 / 萃取 / 副产回收，不写进通用 <code>refine_*</code>。</li>
<li><b>四个耗材的归属：</b>P507 是 B 主线（SX）；<code>filter_cloth</code> / <code>molten_salt</code> / <code>copper_anode</code> 是另一条线，本轮不占 DoD。当前磁盘四者都无生产配方；B 会补 P507。</li>
<li><b>旁路与机器配方不在本轮：</b>见 08.2 / 附录 C。主线只写「用哪台现有机器 / 需要什么机器能力」。</li>
<li><b>未引用不存在的 recipe id：</b>附录 A 的 id 都来自磁盘；A/B 新 id 均标「建议命名」。</li>
</ul></div>

<h2><span class="n">附录 E</span>旧工程参考（未实装）</h2>
<div class="note old">
<h3>四倍电解线 —— 旧工程概念，本工程未实装</h3>
<p>工程记忆 <code>mc-ore-multiplication.md</code> 记载过旧工程的「4.00 净倍率」电解线。本页只把它当<b>口径参考</b>：它是矿石单元净倍率，按本版前期 2.00 折算 ≈ 8.00× 矿方块；A 的 3.00× 单元 / B 的 5.00× 单元都只与本版口径比较。<b>不要把旧工程的 4.00 当成本工程已实装数值。</b></p>
</div>

<div class="foot">
  <p>机械动力：工法 · 倍矿两路线施工图 · 生成器 <code>工具/gen_ore_mult_preview.py</code>（单文件、离线、0 外链）。所有图标取自工程 16×16 实际贴图，未重画 / 未加噪点。</p>
</div>

</div>
</body>
</html>
""" % {
        "ab_scope": ab_scope,
        "ab_compare": ab_compare,
        "ab_gap_matrix": ab_gap_matrix,
        "ab_gap_delta": ab_gap_delta,
        "ab_gap_chart": ab_gap_chart,
        "ab_gap_conclusion": ab_gap_conclusion,
        "ab_pre": ab_pre,
        "ab_route_a": ab_route_a,
        "ab_route_b": ab_route_b,
        "ab_consumables": ab_consumables,
        "ab_acid": ab_acid,
        "ab_impl": ab_impl,
        "ab_decisions": ab_decisions,
        "routes_table": routes_table,
        "accounts_block": accounts_block,
        "recipe_cards": recipe_cards,
        "appendix": appendix,
        "source_files": source_files,
    }
    return html_doc


def main():
    # 2026-12-28 Q22=B：倍矿预览为 2026-12 初历史快照；旧脚本字段已漂移，标记停用、不再写出坏页。
    print("gen_ore_mult_preview.py 已停用（历史快照；现行配方以 data/unit_operations/recipe JSON 为准）")
    return
    routes = build_routes()
    doc = build_html(routes)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)
    print("written:", OUT_HTML)
    print("bytes:", len(doc.encode("utf-8")))
    print("routes:", len(routes))
    for r in routes:
        print("  %-12s crush=%-5s unit=%sx block=%sx -> %s x%s" % (
            r["id"], fmt_num(r["crush_yield"]), fmt_num(r["unit_mult"]),
            fmt_num(r["block_mult"]), r["final"]["id"], r["final"]["count"]))


if __name__ == "__main__":
    main()
