# -*- coding: utf-8 -*-
"""
机器依赖层（固定点；含结构块 spec，2026-12-27 修订）
=====================================================
旧版只看中控台配方 → 误判「层 0 = 电弧炉/化学池/电解池」。
新版把 MachineSpecsLibrary.java / GasMachineSpecs.java / MetallurgyMachineSpecs.java / MachiningMachineSpecs.java 每个 build_<mid>() 里的
cells[...] = cell("<block>", ...) 全部纳入：机器 = 中控台/终端配方 + 全部结构块配方。

cost(物品)：原版/Create/世界生成 = 0；结构块等 craft 配方 = max(输入 cost)；
            工法机器产物 = 1 + layer(机器)。
输出： 工具/audit_recipes_20261227/machine_layers.json
"""
import json
import os
import re
import glob
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")

CRAFT_TYPES = ("create:mechanical_crafting", "create:sequenced_assembly", "minecraft:crafting_shaped",
               "minecraft:crafting_shapeless", "create:compacting", "create:mixing", "create:pressing",
               "create:crushing", "create:cutting", "create:milling", "create:splashing", "minecraft:blasting")

STATION_TO_MACHINE = {"arc": "arc_furnace", "zone": "zone_refiner", "crystal": "crystal_puller", "saw": "wafer_saw",
                      "polish": "polisher", "clean": "clean_station", "furnace": "furnace_station",
                      "spin": "spin_coater", "develop": "develop_station", "etch": "etch_station",
                      "strip": "strip_station", "inspect": "inspect_station", "test": "tester",
                      "sputter": "sputter_station", "ebeam": "mask_writer", "pellicle": "pellicle_station",
                      "die_attach": "die_attacher", "wire_bond": "wire_bonder", "mold": "package_station"}

# 生成器里的机器 id → 解析到 spec 类
def parse_specs():
    specs = {}
    for fn in ("MachineSpecsLibrary.java", "GasMachineSpecs.java", "MetallurgyMachineSpecs.java",
               "MachiningMachineSpecs.java", "EndgameMachineSpecs.java", "ThermalPowerSpec.java"):
        p = os.path.join(JAVA, "multiblock", fn)
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        for m in re.finditer(r"private static MachineSpec (?:build|spec)_([a-z0-9_]+)\(\)\s*\{(.*?)\n    \}", s, re.S):
            mid = m.group(1)
            blocks = re.findall(r'cell\("([a-z0-9_:]+)"', m.group(2))
            blocks = [b for b in blocks if b.startswith("unit_operations:")]
            specs[mid] = sorted(set(b[len("unit_operations:"):] for b in blocks))
    return specs


def item_ins(d):
    t = d["type"]
    out = []
    if t in ("create:mechanical_crafting", "minecraft:crafting_shaped"):
        for row in d["pattern"]:
            for c in row:
                if c == " ":
                    continue
                e = d["key"][c]
                if "item" in e and isinstance(e["item"], str):
                    out.append(e["item"] if not e["item"].startswith("#") else "#" + e["item"][1:])
                elif "tag" in e:
                    out.append("#" + e["tag"])
    elif t == "minecraft:crafting_shapeless":
        for e in d["ingredients"]:
            if "item" in e and isinstance(e["item"], str):
                out.append(e["item"])
    elif t == "minecraft:blasting":
        e = d["ingredient"]
        out.append(e.get("item") if "item" in e else "#" + e.get("tag", ""))
    elif t == "create:sequenced_assembly":
        # 2026-12-29：起始 ingredient + 各序列步骤除首位载体外的额外原料
        g = d.get("ingredient", {})
        if "item" in g:
            out.append(g["item"])
        elif "tag" in g:
            out.append("#" + g["tag"])
        trans = (d.get("transitional_item") or {}).get("id")
        start = g.get("item")
        for step in d.get("sequence", []) or []:
            for idx, e in enumerate(step.get("ingredients", []) or []):
                if idx == 0:
                    ref = e.get("item") if isinstance(e, dict) else None
                    if ref is None or ref == trans or ref == start:
                        continue
                if isinstance(e, dict) and "item" in e and isinstance(e["item"], str):
                    out.append(e["item"])
                elif isinstance(e, dict) and "tag" in e:
                    out.append("#" + e["tag"])
    else:
        for e in d.get("ingredients", []):
            if "item" in e and isinstance(e["item"], str):
                out.append(e["item"])
            elif "tag" in e:
                out.append("#" + e["tag"])
    return out


def main():
    rec = {os.path.basename(p)[:-5]: json.load(open(p, encoding="utf-8"))
           for p in glob.glob(os.path.join(RECIPE_DIR, "*.json"))}
    specs = parse_specs()
    consoles = {}
    for n in rec:
        if n.startswith("craft_machine_console_"):
            consoles[n[len("craft_machine_console_"):]] = n
    consoles["chemistry_pool"] = "craft_chemistry_pool_terminal"
    consoles["electrolysis_pool"] = "craft_electrolysis_pool_terminal"
    consoles["electrolysis"] = "craft_electrolysis_pool_terminal"
    consoles["lithography"] = "craft_litho_control_panel"
    consoles["magnetic_press"] = "craft_machine_console_magnetic_press"
    machines = set(specs) | set(consoles) | {"magnetic_press", "sorting_table"}

    craft_prod = collections.defaultdict(list)
    machine_prod = collections.defaultdict(list)
    for n, d in rec.items():
        t = d["type"]
        if t in CRAFT_TYPES:
            outs = []
            if "results" in d:
                outs = [x.get("id") for x in d["results"] if "id" in x and ("count" in x or "chance" in x)]
            elif "result" in d:
                r = d["result"]
                outs = [r["id"] if isinstance(r, dict) else r]
            for o in outs:
                craft_prod[o].append(n)
        elif t == "unit_operations:process_station":
            r = d["result"]
            rid = r["id"] if isinstance(r, dict) else r
            machine_prod[rid].append(STATION_TO_MACHINE.get(d["station"]))
            if "byproduct" in d:
                machine_prod[d["byproduct"]].append(STATION_TO_MACHINE.get(d["station"]))
        elif t == "unit_operations:chemistry_pool":
            for x in d.get("item_outputs", []):
                machine_prod[x["id"]].append("chemistry_pool")
        elif t == "unit_operations:machine_recipe":
            for x in (d.get("outputs", {}).get("items") or []):
                machine_prod[x["id"]].append(d["machine"])
        elif t == "unit_operations:electrolysis_refining":
            for v in d.get("products", {}).values():
                machine_prod[v["id"]].append("electrolysis_pool")
        elif t == "unit_operations:magnetic_press":
            machine_prod[d["result"]["id"]].append("magnetic_press")
        elif t == "unit_operations:lithography_exposure":
            machine_prod[d["result"]].append("lithography")
        elif t == "unit_operations:sorting":
            for x in d.get("results", []):
                machine_prod[x["id"]].append("sorting_table")

    INF = 99
    cost = {}

    def c_of(x):
        if x.startswith("#") or not x.startswith("unit_operations:"):
            return 0
        if x in cost:
            return cost[x]
        if x not in craft_prod and x not in machine_prod:
            return 0
        return INF

    layer = {m: INF for m in machines}
    for rnd in range(90):
        changed = False
        for m in machines:
            xs = []
            c = consoles.get(m)
            if c in rec:
                xs += [c_of(x) for x in item_ins(rec[c])]
            for b in specs.get(m, []):
                bid = "unit_operations:" + b
                if bid in craft_prod:
                    # 结构块：取它自己配方的 cost（不递归到 machine_prod，避免把控制台算进结构块）
                    for rn in craft_prod[bid]:
                        xs += [c_of(x) for x in item_ins(rec[rn])]
            if xs and max(xs) < INF and max(xs) < layer[m]:
                layer[m] = max(xs)
                changed = True
        for o, rs in craft_prod.items():
            if not o or not o.startswith("unit_operations:"):
                continue
            for n in rs:
                xs = [c_of(x) for x in item_ins(rec[n])]
                if xs and max(xs) < INF and max(xs) < c_of(o):
                    cost[o] = max(xs)
                    changed = True
        for o, ms in machine_prod.items():
            if not o or not o.startswith("unit_operations:"):
                continue
            bs = min([layer.get(m, INF) for m in ms] or [INF])
            if bs < INF and 1 + bs < c_of(o):
                cost[o] = 1 + bs
                changed = True
        if not changed:
            break
    out = {"layer": {m: (v if v < INF else None) for m, v in layer.items()},
           "specs": {m: specs.get(m, []) for m in machines}}
    json.dump(out, open(os.path.join(HERE, "machine_layers.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    by = collections.defaultdict(list)
    for m, L in layer.items():
        by[L].append(m)
    print("rounds", rnd)
    for L in sorted(by):
        print("layer", L if L < INF else "INF", ":", ", ".join(sorted(by[L])))
    # 结构块里含 v5k_finish（steel/cream）的机器
    for m in sorted(machines):
        bl = specs.get(m, [])
        if not bl:
            print("  no spec parsed:", m)
    print("spec machines", len(specs))


if __name__ == "__main__":
    main()
