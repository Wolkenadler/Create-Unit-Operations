# -*- coding: utf-8 -*-
"""
配方合理性审计 · 数据抽取 + 机械检查（2026-12-27）
====================================================
只读：扫描 data/unit_operations/recipe/*.json 与注册表/标签/语言/研究树，
规范化每条配方的输入输出，跑一组机械可判定的检查，输出 audit_data.json。

用法： python 工具/audit_recipes_20261227/audit.py
"""
import json
import os
import re
import sys
import zipfile
import glob
import math
import collections

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
DATA_ROOT = os.path.join(ROOT, "src", "main", "resources", "data")

UO = "unit_operations:"


def short(i):
    return i.replace("unit_operations:", "u:").replace("minecraft:", "mc:").replace("create:", "cr:")


# ────────────────────────────────────────────────────────────────────────────
# 1. 注册表
# ────────────────────────────────────────────────────────────────────────────

def load_registries():
    reg = {}
    # 本模组物品：models/item/*.json
    reg["uo_items"] = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ASSETS, "models", "item", "*.json"))}
    reg["uo_blocks"] = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ASSETS, "blockstates", "*.json"))}
    # 外部物品：三个 jar 的 models/item
    ext = {"minecraft": set(), "create": set(), "createaddition": set()}
    jars = []
    vj = glob.glob(os.path.join(ROOT, "versions", "*", "*.jar"))
    jars.append((vj[0] if vj else None, "minecraft"))
    jars.append((os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar"), "create"))
    jars.append((os.path.join(ROOT, "[机械动力：创想附加] createaddition-1.7.2.jar"), "createaddition"))
    jar_tags = set()
    for path, ns in jars:
        if not path or not os.path.exists(path):
            print("!! missing jar for", ns)
            continue
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                m = re.match(r"assets/([a-z0-9_]+)/models/item/([a-z0-9_/]+)\.json$", n)
                if m and m.group(1) == ns:
                    ext[ns].add(m.group(2))
                m2 = re.match(r"data/([a-z0-9_]+)/tags/(item|fluid|block)/(.+)\.json$", n)
                if m2:
                    jar_tags.add(f"{m2.group(1)}:{m2.group(3)}")
    reg["ext_items"] = ext
    reg["jar_tags"] = jar_tags

    # 项目标签
    tags = set(jar_tags)
    for p in glob.glob(os.path.join(DATA_ROOT, "**", "tags", "*", "**", "*.json"), recursive=True):
        rel = os.path.relpath(p, DATA_ROOT).replace("\\", "/")
        m = re.match(r"([a-z0-9_]+)/tags/(item|fluid|block)/(.+)\.json$", rel)
        if m:
            tags.add(f"{m.group(1)}:{m.group(3)}")
    reg["tags"] = tags

    # 标签成员表（递归展开）：项目 data/**/tags/*/*.json + 三个 jar 的 data/<ns>/tags/<kind>/<path>.json
    tag_members = {}

    def add_tag_obj(ns, kind, path, obj):
        key = f"{ns}:{path}"
        vals = obj.get("values", []) if isinstance(obj, dict) else []
        tag_members.setdefault(key, []).extend(vals)

    for p in glob.glob(os.path.join(DATA_ROOT, "**", "tags", "*", "**", "*.json"), recursive=True):
        rel = os.path.relpath(p, DATA_ROOT).replace("\\", "/")
        m = re.match(r"([a-z0-9_]+)/tags/(item|fluid|block)/(.+)\.json$", rel)
        if m and m.group(2) == "item":
            try:
                add_tag_obj(m.group(1), m.group(2), m.group(3), json.load(open(p, encoding="utf-8")))
            except Exception:
                pass
    for path, ns in jars:
        if not path or not os.path.exists(path):
            continue
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                m = re.match(r"data/([a-z0-9_]+)/tags/item/(.+)\.json$", n)
                if m:
                    try:
                        add_tag_obj(m.group(1), "item", m.group(2), json.loads(z.read(n).decode("utf-8")))
                    except Exception:
                        pass

    def expand_tag(tag_id, seen=None):
        if seen is None:
            seen = set()
        if tag_id in seen:
            return set()
        seen.add(tag_id)
        out = set()
        for v in tag_members.get(tag_id, []):
            if isinstance(v, dict):  # {"id":..., "required":false}
                v = v.get("id", "")
            if v.startswith("#"):
                out |= expand_tag(v[1:], seen)
            else:
                out.add(v)
        return out

    reg["tag_members"] = tag_members
    reg["expand_tag"] = expand_tag

    # 流体/气体：ModFluids.java
    mf = open(os.path.join(JAVA, "fluid", "ModFluids.java"), encoding="utf-8").read()
    reg["uo_fluids"] = set(re.findall(r'FLUID_TYPES\.register\("([a-z0-9_]+)"', mf))
    # 气体物种：GasSpeciesRegistry.java
    gs = open(os.path.join(JAVA, "gas", "thermo", "GasSpeciesRegistry.java"), encoding="utf-8").read()
    reg["uo_gases"] = set(re.findall(r'new GasSpecies\(\s*"unit_operations:([a-z0-9_]+)"', gs))
    # 已知气体机器
    gmb = open(os.path.join(JAVA, "block", "GasMachineBalance.java"), encoding="utf-8").read()
    block = re.search(r"KNOWN_MACHINES = List\.of\((.*?)\);", gmb, re.S)
    consts = {}
    for m in re.finditer(r'public static final String ([A-Z_]+)\s*=\s*"([a-z0-9_]+)";', gmb):
        consts[m.group(1)] = m.group(2)
    machines = []
    if block:
        for tok in re.findall(r"[A-Z_]+", block.group(1)):
            if tok in consts:
                machines.append(consts[tok])
    reg["machines"] = machines
    # 工位短键
    sk = open(os.path.join(JAVA, "block", "StationKind.java"), encoding="utf-8").read()
    reg["stations"] = re.findall(r'[A-Z_]+\(\s*"([a-z_]+)"\s*,\s*"[a-z_]+"\s*,\s*PowerKind\.', sk)
    # 语言
    lang = {}
    for lg in ("zh_cn", "en_us"):
        lang[lg] = json.load(open(os.path.join(ASSETS, "lang", lg + ".json"), encoding="utf-8"))
    reg["lang"] = lang
    # 研究树
    reg["tree"] = json.load(open(os.path.join(DATA_ROOT, "unit_operations", "research_tree.json"), encoding="utf-8"))
    return reg


# ────────────────────────────────────────────────────────────────────────────
# 2. 配方规范化
# ────────────────────────────────────────────────────────────────────────────

def ing_item(x):
    """把一条原料（dict）转成 (kind, id, count)。"""
    if isinstance(x, str):
        return ("item", x, 1)
    if not isinstance(x, dict):
        return ("unknown", str(x), 1)
    if "fluid" in x or "fluidTag" in x:
        fid = x.get("fluid") or x.get("fluidTag")
        return ("fluid", fid, x.get("amount", 1000))
    if "gas" in x:
        return ("gas", x["gas"], x.get("amount", 1000))
    if "tag" in x:
        return ("tag", x["tag"], x.get("count", 1))
    if "item" in x:
        it = x["item"]
        if isinstance(it, str) and it.startswith("#"):
            return ("tag", it[1:], x.get("count", 1))
        return ("item", it, x.get("count", 1))
    if "id" in x:
        return ("item", x["id"], x.get("count", 1))
    return ("unknown", json.dumps(x, ensure_ascii=False), 1)


def out_item(x, default_count=1):
    if isinstance(x, str):
        return ("item", x, default_count, 1.0)
    if isinstance(x, dict):
        if "fluid" in x:
            return ("fluid", x["fluid"], x.get("amount", 1000), 1.0)
        if "gas" in x:
            return ("gas", x["gas"], x.get("amount", 1000), 1.0)
        # Create 的 results：fluid 结果写成 {"id": "<fluid>", "amount": 1000}，item 结果写 count
        if "amount" in x and "count" not in x:
            return ("fluid", x.get("id") or x.get("item"), x.get("amount", 1000), 1.0)
        return ("item", x.get("id") or x.get("item"), x.get("count", default_count), x.get("chance", 1.0))
    return ("unknown", str(x), 1, 1.0)


def flatten_pattern(pattern, key):
    out = []
    for row in pattern:
        for ch in row:
            if ch == " ":
                continue
            if ch not in key:
                out.append(("unknown", "missing-key:" + ch, 1))
            else:
                out.append(ing_item(key[ch]))
    return out


def normalize(name, d):
    t = d.get("type", "")
    r = {"id": UO + name, "file": name + ".json", "type": t,
         "ins": [], "outs": [], "attrs": {}, "raw_keys": sorted(d.keys())}
    A = r["attrs"]
    ins, outs = r["ins"], r["outs"]

    def add_in(kind, idv, cnt):
        ins.append({"kind": kind, "id": idv, "n": cnt})

    def add_out(kind, idv, cnt, chance=1.0):
        outs.append({"kind": kind, "id": idv, "n": cnt, "chance": chance})

    if t in ("create:mixing", "create:compacting", "create:crushing", "create:milling",
             "create:splashing", "create:cutting", "create:pressing"):
        for x in d.get("ingredients", []):
            add_in(*ing_item(x))
        for x in d.get("results", []):
            add_out(*out_item(x))
        if "heat_requirement" in d:
            A["heat"] = d["heat_requirement"]
        if "processing_time" in d:
            A["time"] = d["processing_time"]
    elif t == "create:mechanical_crafting":
        for k, idv, cnt in flatten_pattern(d.get("pattern", []), d.get("key", {})):
            add_in(k, idv, cnt)
        add_out(*out_item(d.get("result", {})))
    elif t == "create:sequenced_assembly":
        # 2026-12-29：序列装配（Create 6.0.10）
        # 口径：起始 ingredient 计 1 次；transitional item 是装配中的载体不计消耗/产出；
        # 每个序列步骤重复 loops 次，步骤里除首位载体外的额外原料（部署件 / 注液）计 loops 倍。
        add_in(*ing_item(d.get("ingredient", {})))
        trans = (d.get("transitional_item") or {}).get("id")
        loops = d.get("loops", 1)
        if not isinstance(loops, int) or loops < 1:
            loops = 1
        A["loops"] = loops
        A["transitional"] = trans
        A["steps"] = []
        start_item = (d.get("ingredient") or {}).get("item")
        for step in d.get("sequence", []) or []:
            st = step.get("type", "")
            A["steps"].append(st)
            for idx, x in enumerate(step.get("ingredients", []) or []):
                if idx == 0:
                    ref = x.get("item") if isinstance(x, dict) else None
                    if ref is None or ref == trans or ref == start_item:
                        continue
                k, idv, cnt = ing_item(x)
                add_in(k, idv, (cnt if isinstance(cnt, (int, float)) else 1) * loops)
        for x in d.get("results", []):
            add_out(*out_item(x))
    elif t == "minecraft:crafting_shaped":
        for k, idv, cnt in flatten_pattern(d.get("pattern", []), d.get("key", {})):
            add_in(k, idv, cnt)
        add_out(*out_item(d.get("result", {})))
    elif t == "minecraft:crafting_shapeless":
        for x in d.get("ingredients", []):
            add_in(*ing_item(x))
        add_out(*out_item(d.get("result", {})))
    elif t == "minecraft:blasting":
        add_in(*ing_item(d.get("ingredient", {})))
        add_out(*out_item(d.get("result", {})))
        A["time"] = d.get("cookingtime", 200)
    elif t == "unit_operations:process_station":
        for x in d.get("ingredients", []):
            add_in(*ing_item(x))
        if "fluid" in d:
            add_in("fluid", d["fluid"], d.get("fluid_amount", 0))  # 量由工位代码定
            A["fluid"] = d["fluid"]
        if "gas" in d:
            add_in("gas", d["gas"], 0)
        res = d.get("result")
        if isinstance(res, dict):
            add_out("item", res.get("id"), res.get("count", 1), 1.0)
        else:
            add_out("item", res, d.get("result_count", 1), 1.0)
        if "byproduct" in d:
            add_out("item", d["byproduct"], 1, 1.0)
            A["byproduct"] = d["byproduct"]
        if "fail_result" in d:
            A["fail_result"] = d["fail_result"]
        for k_src, k_dst in (("tier", "tier"), ("tier_op", "tier_op"), ("layer", "layer"),
                             ("layer_op", "layer_op"), ("chip_tier", "chip_tier"), ("chance", "chance"),
                             ("station", "station")):
            if k_src in d:
                A[k_dst] = d[k_src]
    elif t == "unit_operations:chemistry_pool":
        for x in d.get("item_inputs", []):
            k, i, c = ing_item(x.get("ingredient", {}))
            add_in(k, i, x.get("count", c))
        for x in d.get("fluid_inputs", []):
            add_in("fluid", x.get("fluid"), x.get("amount", 0))
        for x in d.get("gas_inputs", []):
            add_in("gas", x.get("fluid") or x.get("gas"), x.get("amount", 0))
            if "comp" in x:
                A.setdefault("comp_in", []).append(x["comp"])
        for x in d.get("item_outputs", []):
            add_out("item", x.get("id"), x.get("count", 1), x.get("chance", 1.0))
        for x in d.get("fluid_outputs", []):
            add_out("fluid", x.get("fluid"), x.get("amount", 0), 1.0)
        for x in d.get("gas_outputs", []):
            add_out("gas", x.get("fluid") or x.get("gas"), x.get("amount", 0), 1.0)
            if "comp" in x:
                A.setdefault("comp_out", []).append(x["comp"])
        for k_src, k_dst in (("processing_time", "time"), ("fe_per_tick", "fe_per_tick"),
                             ("min_rpm", "min_rpm"), ("stress", "stress"),
                             ("heat_requirement", "heat"), ("priority", "priority")):
            if k_src in d:
                A[k_dst] = d[k_src]
    elif t == "unit_operations:machine_recipe":
        A["machine"] = d.get("machine")
        inp = d.get("inputs", {}) or {}
        for x in inp.get("items", []) or []:
            k, i, c = ing_item(x)
            add_in(k, i, x.get("count", c))
            if "bottle_fluid" in x:
                A.setdefault("bottle_in", []).append(x["bottle_fluid"])
        for x in inp.get("fluids", []) or []:
            add_in("fluid", x.get("fluid"), x.get("amount", 0))
        for x in inp.get("gases", []) or []:
            add_in("gas", x.get("gas"), x.get("amount", 0))
            if "comp" in x:
                A.setdefault("comp_in", []).append(x["comp"])
        outp = d.get("outputs", {}) or {}
        for x in outp.get("items", []) or []:
            add_out("item", x.get("id"), x.get("count", 1), 1.0)
        for x in outp.get("fluids", []) or []:
            add_out("fluid", x.get("fluid"), x.get("amount", 0), 1.0)
        for x in outp.get("gases", []) or []:
            add_out("gas", x.get("gas"), x.get("amount", 0), 1.0)
            if "comp" in x:
                A.setdefault("comp_out", []).append(x["comp"])
        for k_src, k_dst in (("ticks", "time"), ("fe", "fe"), ("stress", "stress"), ("heat", "heat")):
            if k_src in d:
                A[k_dst] = d[k_src]
    elif t == "unit_operations:electrolysis_gas":
        add_in("fluid", d.get("electrolyte", {}).get("fluid"), d.get("electrolyte_amount", 0))
        add_out("gas", d.get("anode_gas"), d.get("anode_gas_amount", 0), 1.0)
        add_out("gas", d.get("cathode_gas"), d.get("cathode_gas_amount", 0), 1.0)
        if d.get("byproduct"):
            add_out("fluid", d["byproduct"], d.get("byproduct_amount", 0), 1.0)
        A["time"] = d.get("processing_time")
        A["fe_per_tick"] = d.get("fe_per_tick")
    elif t == "unit_operations:electrolysis_refining":
        k, i, c = ing_item(d.get("anode", {}))
        add_in(k, i, d.get("anode_count", c))
        add_in("fluid", d.get("electrolyte", {}).get("fluid"), d.get("electrolyte_amount", 0))
        pr = d.get("products", {})
        for key in ("deposit", "spent_anode", "anode_slime"):
            if key in pr:
                add_out("item", pr[key].get("id"), pr[key].get("count", 1), 1.0)
                A[key] = pr[key].get("id")
        A["time"] = d.get("processing_time")
        A["fe_per_tick"] = d.get("fe_per_tick")
        if "heat_requirement" in d:
            A["heat"] = d["heat_requirement"]
    elif t == "unit_operations:lithography_exposure":
        k, i, c = ing_item(d.get("reticle", {}))
        add_in(k, i, c)
        k, i, c = ing_item(d.get("wafer", {}))
        add_in(k, i, c)
        add_out("item", d.get("result"), 1, 1.0)
    elif t == "unit_operations:magnetic_press":
        k, i, c = ing_item(d.get("input", {}))
        add_in(k, i, d.get("input_count", c))
        add_out(*out_item(d.get("result", {})))
        A["time"] = d.get("processing_time")
        A["min_rpm"] = d.get("min_rpm")
    elif t == "unit_operations:sorting":
        k, i, c = ing_item(d.get("input", {}))
        add_in(k, i, c)
        for x in d.get("results", []):
            add_out(*out_item(x))
        A["time"] = d.get("processing_time")
    else:
        r["unparsed"] = True
    return r


# ────────────────────────────────────────────────────────────────────────────
# 3. 检查
# ────────────────────────────────────────────────────────────────────────────

def chain_of(name):
    if name.startswith("craft_"):
        return "机器/结构件合成"
    if name.startswith("fab_"):
        return "芯片链"
    if name.startswith("gas_"):
        return "气体线"
    if name.startswith("chem_") or name.startswith("filter_cake") or name.startswith("use_hf"):
        return "基础化学"
    if name.startswith(("re_", "p507", "precious")):
        return "稀土/贵金属"
    if name.startswith(("ore_", "low_grade_", "sort_", "tailings", "rock_", "ind_", "metal_",
                        "purify_", "slag_", "leach_", "molten", "refine")):
        return "矿物/材料"
    if name.startswith(("electroly", "chlor_alkali")):
        return "电解"
    if name.startswith(("ndfeb", "magnetic")):
        return "钕铁硼"
    if name.startswith(("alloy_", "bedrock", "pcl3", "proc_")):
        return "合金/回收"
    if name.startswith(("blank_", "recycle_")):
        return "电子件"
    return "其它"


def main():
    reg = load_registries()
    recipes = []
    raw = {}
    for p in sorted(glob.glob(os.path.join(RECIPE_DIR, "*.json"))):
        name = os.path.basename(p)[:-5]
        d = json.load(open(p, encoding="utf-8"))
        raw[name] = d
        r = normalize(name, d)
        r["chain"] = chain_of(name)
        recipes.append(r)

    findings = []

    def F(severity, cat, title, detail, evidence=None, fix=None):
        findings.append({"severity": severity, "category": cat, "title": title,
                         "detail": detail, "evidence": evidence or [], "fix": fix})

    # 3.1 引用完整性
    unknown_items, unknown_fluids, unknown_gases, unknown_tags, unknown_machines, unknown_stations = [], [], [], [], [], []
    all_item_ids = reg["uo_items"] | reg["ext_items"]["minecraft"] | reg["ext_items"]["create"] | reg["ext_items"]["createaddition"]
    for r in recipes:
        for side in ("ins", "outs"):
            for e in r[side]:
                k, i, n = e["kind"], e["id"], e["n"]
                if i is None:
                    findings.append({"severity": "P0", "category": "引用", "title": "条目 id 为空",
                                     "detail": f"{r['file']} 的 {side} 有空 id", "evidence": [r["id"]], "fix": None})
                    continue
                if k == "item":
                    if i.startswith(UO):
                        if i[len(UO):] not in reg["uo_items"]:
                            unknown_items.append((r["file"], i))
                    else:
                        ns = i.split(":")[0] if ":" in i else "minecraft"
                        if ns in reg["ext_items"]:
                            if i.split(":", 1)[1] not in reg["ext_items"][ns]:
                                unknown_items.append((r["file"], i))
                        else:
                            unknown_items.append((r["file"], i))
                elif k == "tag":
                    if i not in reg["tags"]:
                        unknown_tags.append((r["file"], i))
                elif k in ("fluid", "gas"):
                    if i.startswith(UO):
                        sid = i[len(UO):]
                        if sid not in reg["uo_fluids"] and sid not in reg["uo_gases"]:
                            unknown_fluids.append((r["file"], i))
                        if k == "gas" and sid not in reg["uo_gases"] and sid != "mixed_gas":
                            unknown_gases.append((r["file"], i))
        A = r["attrs"]
        if r["type"] == "unit_operations:machine_recipe":
            if A.get("machine") not in reg["machines"]:
                unknown_machines.append((r["file"], A.get("machine")))
        if r["type"] == "unit_operations:process_station":
            if A.get("station") not in reg["stations"]:
                unknown_stations.append((r["file"], A.get("station")))

    if unknown_items:
        F("P0", "引用", f"物品 id 查无此物（{len(unknown_items)} 处）",
          "配方引用了注册表里不存在的物品 id（运行时配方加载失败或 JEI 显示空气）。",
          [f"{f}: {i}" for f, i in unknown_items[:60]])
    if unknown_fluids:
        F("P0", "引用", f"流体/气体 id 查无此物（{len(unknown_fluids)} 处）", "",
          [f"{f}: {i}" for f, i in unknown_fluids[:60]])
    if unknown_gases:
        F("P0", "引用", f"气体 id 不在 18 物种 + mixed_gas 内（{len(unknown_gases)} 处）", "",
          [f"{f}: {i}" for f, i in unknown_gases[:60]])
    if unknown_tags:
        F("P0", "引用", f"标签查无此标签（{len(unknown_tags)} 处）", "",
          [f"{f}: {i}" for f, i in unknown_tags[:60]])
    if unknown_machines:
        F("P0", "引用", f"machine_recipe 的 machine 不在 {len(reg['machines'])} 台已知机器内（{len(unknown_machines)} 处）", "",
          [f"{f}: {i}" for f, i in unknown_machines[:60]])
    if unknown_stations:
        F("P0", "引用", f"process_station 的 station 不在 19 工位短键内（{len(unknown_stations)} 处）", "",
          [f"{f}: {i}" for f, i in unknown_stations[:60]])

    # 3.2 数值合法性
    bad_num = []
    for r in recipes:
        for e in r["ins"] + r["outs"]:
            if e["n"] is None or (isinstance(e["n"], (int, float)) and e["n"] <= 0) and not (r["type"].endswith("process_station") and e["kind"] == "fluid"):
                # process_station 的 fluid 量由工位定（0 是占位）
                bad_num.append((r["file"], "amount<=0", e))
            if "chance" in e and not (0 < e["chance"] <= 1.0):
                bad_num.append((r["file"], "chance out of range", e))
        if not r["outs"]:
            bad_num.append((r["file"], "no outputs", None))
        A = r["attrs"]
        for key in ("time", "ticks"):
            if key in A and (not isinstance(A[key], (int, float)) or A[key] <= 0):
                bad_num.append((r["file"], f"{key}<=0", A[key]))
        if r["type"] == "unit_operations:machine_recipe" and A.get("time", 0) <= 0:
            bad_num.append((r["file"], "ticks missing/<=0", A.get("time")))
    if bad_num:
        F("P1", "数值", f"数值越界/缺失（{len(bad_num)} 处）", "", [str(x) for x in bad_num[:40]])

    # 3.3 comp 合法性（mixed_gas 千分比）
    comp_bad = []
    for r in recipes:
        A = r["attrs"]
        for comp in A.get("comp_in", []) + A.get("comp_out", []):
            s = sum(comp.values())
            if s != 1000:
                comp_bad.append((r["file"], "comp sum", s, comp))
            for k in comp:
                kk = k if k.startswith(UO) else UO + k
                if kk[len(UO):] not in reg["uo_gases"]:
                    comp_bad.append((r["file"], "comp key", k))
        for e in r["ins"] + r["outs"]:
            if e["kind"] == "gas" and e["id"] != UO + "mixed_gas" and e["n"] is not None:
                pass
    for r in recipes:
        for e in r["ins"] + r["outs"]:
            if e["kind"] == "gas" and e["id"] == UO + "mixed_gas":
                pass
    if comp_bad:
        F("P0", "气体", f"混合气 comp 千分比异常（{len(comp_bad)} 处）", "", [str(x) for x in comp_bad[:40]])

    # 3.4 同配方重复（输入输出完全同构）
    # 2026-12-29 审计修订：签名补上「决定行为差异的属性」（工位/机器/流体/档位/层号/时间/热），
    # 避免把「同输入输出但不同工位/流体/机器」的并行路线误报为重复（如 clean 水洗 vs etch 氩洗、
    # 熔铸炉 vs 真空电弧炉炼钨）。只有属性也一致才算真重复。
    def _dup_attr(r):
        A = r["attrs"]
        t = r["type"]
        if t == "unit_operations:process_station":
            return (A.get("station"), A.get("fluid"), A.get("tier"), A.get("layer"),
                    A.get("chip_tier"), A.get("tier_op"), A.get("layer_op"),
                    A.get("heat"), A.get("time"))
        if t == "unit_operations:machine_recipe":
            return (A.get("machine"), A.get("time"), A.get("heat"), A.get("stress"))
        if t == "unit_operations:chemistry_pool":
            return (A.get("heat"), A.get("time"))
        if t == "create:sequenced_assembly":
            return (A.get("loops"), tuple(A.get("steps", [])), A.get("transitional"))
        return (A.get("heat"), A.get("time"))

    sig = collections.defaultdict(list)
    for r in recipes:
        a = (r["type"], _dup_attr(r),
             tuple(sorted((e["kind"], e["id"], e["n"]) for e in r["ins"] if not (r["type"].endswith("process_station") and e["kind"] == "fluid"))),
             tuple(sorted((e["kind"], e["id"], e["n"], round(e["chance"], 4)) for e in r["outs"])))
        sig[a].append((r["file"], r["type"]))
    dup_groups = [v for v in sig.values() if len(v) > 1]

    # 3.4b 配方格式检查（2026-12-29 新增）
    # Create 6.0.10 的 StaticProcessingRecipe（pressing / splashing）不接受时长字段；
    # 写了 processing_time/duration 会在数据包加载期 validation 失败被丢弃
    # （日志实例：PressRecipe failed validation: Recipe specified a duration）。
    fmt_bad = []
    for name, d in raw.items():
        t = d.get("type", "")
        if t in ("create:pressing", "create:splashing") and (
                "processing_time" in d or "duration" in d):
            fmt_bad.append((name + ".json", t, "带时长字段（该类配方不接受）",
                            d.get("processing_time", d.get("duration"))))
        if t == "create:sequenced_assembly":
            if not isinstance(d.get("ingredient"), dict) or not (
                    d["ingredient"].get("item") or d["ingredient"].get("tag")):
                fmt_bad.append((name + ".json", t, "缺少 ingredient", None))
            ti = (d.get("transitional_item") or {})
            if not (ti.get("id") or ti.get("item")):
                fmt_bad.append((name + ".json", t, "缺少 transitional_item", None))
            if not d.get("sequence"):
                fmt_bad.append((name + ".json", t, "sequence 为空", None))
            if not d.get("results"):
                fmt_bad.append((name + ".json", t, "results 为空", None))
            for i, step in enumerate(d.get("sequence", []) or []):
                if step.get("type") not in ("create:deploying", "create:pressing",
                                            "create:filling", "create:cutting"):
                    fmt_bad.append((name + ".json", t,
                                    "sequence[%d] 类型不被序列装配支持: %r" % (i, step.get("type")), None))
    if fmt_bad:
        F("P0", "格式", f"配方格式错误（{len(fmt_bad)} 条）",
          "加载期会被 Create/原版 validation 拒绝（recipe 被丢弃 / 日志 Parsing error）。",
          [f"{f}: {t} -> {why} ({val})" for f, t, why, val in fmt_bad[:60]])

    # 3.4c 同原料 / 同图案但产物不同（真冲突，2026-12-29 新增）
    # Create 机械合成 / 工作盆与vanilla RecipeManager.getRecipeFor 都只取首个匹配配方：
    # 同 type + 同图案（逐格物品/标签相同）或同 shapeless/compacting/mixing 配料、产物却不同
    # ⇒ 其中一条永远合不出来 / 产出随机，JEI 也会混在一起。
    def _cref(x):
        if isinstance(x, str):
            return x
        if isinstance(x, dict):
            if "item" in x:
                return x["item"]
            if "tag" in x:
                return "#" + x["tag"]
            if "fluid" in x:
                return "fluid:" + x["fluid"]
        return json.dumps(x, sort_keys=True)
    conflict_sig = collections.defaultdict(list)
    for name, d in raw.items():
        t = d.get("type", "")
        if t in ("create:mechanical_crafting", "minecraft:crafting_shaped"):
            key = d.get("key") or {}
            pat = d.get("pattern") or []
            rows = tuple(
                "".join((_cref(key.get(ch, "?")) if ch not in (" ",) else " ") for ch in row)
                for row in pat)
            out = json.dumps(d.get("result"), sort_keys=True)
            conflict_sig[(t, rows)].append((name + ".json", out))
        elif t == "minecraft:crafting_shapeless":
            ins = tuple(sorted(json.dumps(x, sort_keys=True) for x in d.get("ingredients", [])))
            out = json.dumps(d.get("result"), sort_keys=True)
            conflict_sig[(t, ins)].append((name + ".json", out))
        elif t in ("create:mixing", "create:compacting"):
            ins = tuple(sorted(_cref(x) for x in d.get("ingredients", [])))
            out = json.dumps(d.get("results"), sort_keys=True)
            conflict_sig[(t, ins, d.get("heat_requirement"))].append((name + ".json", out))
    conflict_groups = [v for v in conflict_sig.values()
                       if len({o for _f, o in v}) > 1]
    if conflict_groups:
        F("P1", "冲突", f"同配方不同产物冲突（{len(conflict_groups)} 组）",
          "同 type + 同图案/同配料却产出不同物品：RecipeManager 只取首个匹配，至少一条永远合不出来。",
          [" / ".join(f for f, _o in g) for g in conflict_groups[:60]])
    # 3.5 lang 覆盖
    lang_missing = []
    for r in recipes:
        for e in r["outs"]:
            if not e["id"] or not e["id"].startswith(UO):
                continue
            sid = e["id"][len(UO):]
            keys = [f"item.unit_operations.{sid}", f"block.unit_operations.{sid}"]
            if e["kind"] in ("fluid", "gas"):
                keys = [f"fluid_type.unit_operations.{sid}", f"block.unit_operations.{sid}"]
            for lg in ("zh_cn", "en_us"):
                L = reg["lang"][lg]
                if not any(k in L for k in keys):
                    lang_missing.append((lg, r["file"], e["kind"], e["id"]))
    lang_missing = sorted(set(lang_missing))

    # 3.6 研究树门禁
    gated = set()
    for node in reg["tree"]["nodes"]:
        u = node.get("unlock") or {}
        for rid in (u.get("recipes") or []):
            gated.add(rid)
    custom_types = {"unit_operations:process_station", "unit_operations:machine_recipe",
                    "unit_operations:chemistry_pool", "unit_operations:electrolysis_gas",
                    "unit_operations:electrolysis_refining", "unit_operations:lithography_exposure",
                    "unit_operations:magnetic_press", "unit_operations:sorting"}
    ungated_custom = [r["file"] for r in recipes if r["type"] in custom_types and r["id"] not in gated]
    gated_not_exist = sorted(g for g in gated if g not in {r["id"] for r in recipes})

    # 3.7 图：生产/消费（物品 + 流体/气体 分开统计，按物品为主）
    def node_key(e):
        return (e["kind"] if e["kind"] != "tag" else "tag", e["id"])

    produced_by = collections.defaultdict(list)   # (kind,id) -> recipes
    used_by = collections.defaultdict(list)
    expand_tag = reg["expand_tag"]
    tag_used = collections.defaultdict(list)
    for r in recipes:
        for e in r["outs"]:
            produced_by[node_key(e)].append(r["file"])
        for e in r["ins"]:
            used_by[node_key(e)].append(r["file"])
            if e["kind"] == "tag":
                for member in expand_tag(e["id"]):
                    tag_used[("item", member)].append(r["file"] + " (via #" + e["id"] + ")")

    # 可放置方块/机器 → 不当作"死端中间品"
    reg["uo_blocks"]

    # 未产出但被消耗的 uo 物品（可能是世界生成/战利品/旧数据）
    raw_consumed = []
    for (k, i), rs in used_by.items():
        if k == "item" and i.startswith(UO) and i[len(UO):] in reg["uo_items"] and (k, i) not in produced_by and (k, i) not in tag_used:
            raw_consumed.append((i, rs))
    raw_consumed.sort()

    # 产出但无人消耗
    orphan = []
    for (k, i), rs in produced_by.items():
        if k == "item" and i.startswith(UO) and (k, i) not in used_by and (k, i) not in tag_used:
            sid = i[len(UO):]
            orphan.append((i, rs, "block" if sid in reg["uo_blocks"] else "item"))
    orphan.sort()

    # 3.8 增益环（物品 + 流体 + 气体；单入或单出配方上的乘数边，Bellman-Ford 最大积）
    # 2026-12-27 审计修订：原版只建物品边，漏掉跨气体的环（如 Claus：S→H2S→S 的 ×2 环）。
    # 现在把 fluid:/gas: 也当节点（同一节点闭合的环两端口径自洽）；process_station 流体占位 n=0 不建边。
    edges = []
    for r in recipes:
        ins = [e for e in r["ins"] if e["kind"] in ("item", "fluid", "gas") and e.get("n") and e["n"] > 0]
        for e in r["ins"]:
            if e["kind"] == "tag":
                for member in reg["expand_tag"](e["id"]):
                    if member.startswith(UO) and member[len(UO):] in reg["uo_items"]:
                        ins.append({"kind": "item", "id": member, "n": e["n"]})
        outs = [e for e in r["outs"] if e["kind"] in ("item", "fluid", "gas") and e.get("n") and e["n"] > 0 and e["chance"] >= 0.999]
        if not ins or not outs:
            continue
        def nid(e):
            return e["id"] if e["kind"] == "item" else e["kind"] + ":" + e["id"]
        distinct_in = {nid(e) for e in ins}
        distinct_out = {nid(e) for e in outs}
        if len(distinct_in) == 1:
            src = nid(ins[0])
            src_n = sum(e["n"] for e in ins)
            for o in outs:
                ratio = o["n"] / src_n if src_n else 0
                if ratio > 0:
                    edges.append((src, nid(o), math.log(ratio), r["file"]))
        elif len(distinct_out) == 1 and len(distinct_in) == 1:
            # 同一物种多条输入（如 2 瓶同类）→ 可归并；不同物种的多个输入 → 不建边，
            # 否则把整份产出按 1:1 记到每个输入头上会造出假环
            # （例：gas_mix 用氮 1000 + 氢 3000 → 混合气 4000，不能记成 氮 → 4×混合气）。
            dst = nid(outs[0])
            dst_n = outs[0]["n"]
            for e in ins:
                ratio = dst_n / e["n"] if e["n"] else 0
                if ratio > 0:
                    edges.append((nid(e), dst, math.log(ratio), r["file"]))
    nodes = set()
    for a, b, w, f in edges:
        nodes.add(a); nodes.add(b)
    # Bellman-Ford 最大化
    dist = {n: 0.0 for n in nodes}
    parent = {}
    best_cycles = []
    N = len(nodes)
    for it in range(N):
        updated = False
        for a, b, w, f in edges:
            if dist[a] + w > dist[b] + 1e-12:
                dist[b] = dist[a] + w
                parent[b] = (a, w, f)
                updated = True
        if not updated:
            break
    # 取出正环（反复剥离：每轮找一条可松弛边，回溯 parent 取环，剪掉该环的边后再找）
    seen_cycle = set()
    work = list(edges)
    for _round in range(30):
        relax = None
        for a, b, w, f in work:
            if dist.get(a, 0.0) + w > dist.get(b, 0.0) + 1e-12:
                relax = (a, b)
                break
        if relax is None:
            break
        x = relax[1]
        ok = True
        for _ in range(N):
            if x not in parent:
                ok = False
                break
            x = parent[x][0]
        if not ok:
            break
        cyc = []
        y = x
        for _ in range(N + 1):
            if y not in parent:
                ok = False
                break
            p = parent[y]
            cyc.append((p[0], y, p[1], p[2]))
            y = p[0]
            if y == x:
                break
        if not ok or y != x:
            break
        key = frozenset(n for a, b, w, f in cyc for n in (a, b))
        if key not in seen_cycle:
            seen_cycle.add(key)
            best_cycles.append(cyc[::-1])
        cyc_nodes = {n for a, b, w, f in cyc for n in (a, b)}
        work = [e for e in work if not (e[0] in cyc_nodes and e[1] in cyc_nodes)]
        if not work:
            break
    gain_edges_note = [(a, b, round(math.e ** w, 3), f) for a, b, w, f in edges if w > 1e-9]

    # 3.9 统计
    typecount = collections.Counter(r["type"] for r in recipes)
    chaincount = collections.Counter(r["chain"] for r in recipes)

    data = {
        "meta": {
            "total": len(recipes),
            "typecount": dict(typecount),
            "chaincount": dict(chaincount),
            "registries": {k: (len(v) if isinstance(v, (set, list, dict)) else v) for k, v in reg.items() if k not in ("lang", "expand_tag", "tag_members", "tree")},
            "machines": reg["machines"],
            "stations": reg["stations"],
            "gases": sorted(reg["uo_gases"]),
            "fluids": sorted(reg["uo_fluids"]),
            "tree_nodes": len(reg["tree"]["nodes"]),
            "gated_recipes": len(gated),
        },
        "recipes": recipes,
        "findings_auto": findings,
        "checks": {
            "unknown_items": unknown_items,
            "unknown_fluids": unknown_fluids,
            "unknown_gases": unknown_gases,
            "unknown_tags": unknown_tags,
            "unknown_machines": unknown_machines,
            "unknown_stations": unknown_stations,
            "bad_numbers": [str(x) for x in bad_num],
            "comp_bad": [str(x) for x in comp_bad],
            "duplicate_groups": [[(f, t) for f, t in g] for g in dup_groups],
            "fmt_bad": fmt_bad,
            "conflict_groups": [[(f, t) for f, t in g] for g in conflict_groups],
            "lang_missing": lang_missing,
            "ungated_custom": ungated_custom,
            "gated_not_exist": gated_not_exist,
            "raw_consumed": [(i, rs) for i, rs in raw_consumed],
            "orphans": [(i, rs, kind) for i, rs, kind in orphan],
            "gain_cycle_edges": gain_edges_note,
            "gain_cycles": [[[a, b, round(math.e ** w, 4), f] for a, b, w, f in cyc] for cyc in best_cycles],
            "unparsed": [r["file"] for r in recipes if r.get("unparsed")],
        },
    }
    out = os.path.join(HERE, "audit_data.json")
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ── stdout 摘要 ──
    print("配方总数", len(recipes), "| 类型", len(typecount), "| 链", len(chaincount))
    print("未知物品", len(unknown_items), "未知流体", len(unknown_fluids), "未知气体", len(unknown_gases),
          "未知标签", len(unknown_tags), "未知机器", len(unknown_machines), "未知工位", len(unknown_stations))
    print("数值越界", len(bad_num), "| comp 异常", len(comp_bad), "| 重复组", len(dup_groups), "| 语言缺失", len(lang_missing), "| 格式错", len(fmt_bad), "| 物料冲突组", len(conflict_groups))
    print("未入研究树的自有类型配方", len(ungated_custom), "| 门禁指向不存在配方", len(gated_not_exist))
    print("无产出仅消耗(uo 物品)", len(raw_consumed), "| 有产出无消耗(uo 物品)", len(orphan),
          "其中方块", sum(1 for o in orphan if o[2] == "block"), "物品", sum(1 for o in orphan if o[2] == "item"))
    print("单步增益边(>1)", len(gain_edges_note))
    for a, b, r, f in gain_edges_note[:30]:
        print("   gain", short(a), "->", short(b), r, f.split("/")[-1])
    print("代表增益环", [[(short(a), short(b), f) for a, b, w, f in cyc] for cyc in best_cycles])
    print("未解析", [r["file"] for r in recipes if r.get("unparsed")])
    print("写到", out)


if __name__ == "__main__":
    main()
