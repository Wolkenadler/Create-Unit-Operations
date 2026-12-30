# -*- coding: utf-8 -*-
"""
可达性 / 机器缺口分析（2026-12-28，只读）
==========================================
回答两个问题：
  1) 配方链能不能跑通（从零研究起步 → 造主机 → 研究全树 → 所有配方输入可得）？
  2) 每条配方归哪台机器执行？有没有「有配方没机器」或「有机器没配方」的缺口？

口径：
  · 外部料（非 unit_operations: 物品/流体/气体、所有 #tag、ModOres.ORE_IDS 矿石方块物品、
    audit 算出的无配方产出世界岩矿）= 免费可得。
  · 「我们的机器」= MachineSpecsLibrary(22) + GasMachineSpecs(8) + MetallurgyMachineSpecs(5) + MachiningMachineSpecs(2)
    + EndgameMachineSpecs(6) + magnetic_press + lithography + sorting_table + transistor host（研究终端本体）。
    机器可造就 = 其控制台配方 + 全部结构块（spec cell 方块）的配方输入都可得。
  · Create/原版类型配方（mixing/compacting/crushing/milling/splashing/cutting/pressing/
    blasting/crafting）视作「Create/原版机器」执行，不需要我们的机器。
  · 自有机型配方受研究门禁（research_tree.json 的 owner）；研究节点可做 = 前置已完成 +
    cost.item 可得 + 研究主机（晶体管主机）已可造。
只写 工具/audit_recipes_20261227/reachability.json，不改任何 src。
"""
import os
import re
import sys
import json
import glob
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit  # noqa: E402

ROOT = audit.ROOT
JAVA = audit.JAVA
RECIPE_DIR = audit.RECIPE_DIR
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")

STATION_TO_MACHINE = {"arc": "arc_furnace", "zone": "zone_refiner", "crystal": "crystal_puller",
                      "saw": "wafer_saw", "polish": "polisher", "clean": "clean_station",
                      "furnace": "furnace_station", "spin": "spin_coater", "develop": "develop_station",
                      "etch": "etch_station", "strip": "strip_station", "inspect": "inspect_station",
                      "test": "tester", "sputter": "sputter_station", "ebeam": "mask_writer",
                      "pellicle": "pellicle_station", "die_attach": "die_attacher",
                      "wire_bond": "wire_bonder", "mold": "package_station"}
CRAFT_TYPES = ("create:mechanical_crafting", "create:sequenced_assembly", "minecraft:crafting_shaped",
               "minecraft:crafting_shapeless", "create:compacting", "create:mixing", "create:pressing",
               "create:crushing", "create:cutting", "create:milling", "create:splashing", "minecraft:blasting")


def parse_machine_shells():
    """machine id -> set(short block id)。"""
    shells = {}
    for fn, pat_fn in (("MachineSpecsLibrary.java", r"private static MachineSpec (?:build|spec)_([a-z0-9_]+)\(\)\s*\{(.*?)\n    \}"),
                       ("GasMachineSpecs.java", r"private static MachineSpec (?:build|spec)_([a-z0-9_]+)\(\)\s*\{(.*?)\n    \}"),
                       ("MetallurgyMachineSpecs.java", r"private static MachineSpec (?:build|spec)_([a-z0-9_]+)\(\)\s*\{(.*?)\n    \}"),
                       ("MachiningMachineSpecs.java", r"private static MachineSpec (?:build|spec)_([a-z0-9_]+)\(\)\s*\{(.*?)\n    \}"),
                       ("EndgameMachineSpecs.java", r"private static MachineSpec (?:build|spec)_([a-z0-9_]+)\(\)\s*\{(.*?)\n    \}"),
                       ("ThermalPowerSpec.java", r"private static MachineSpec (?:build|spec)_([a-z0-9_]+)\(\)\s*\{(.*?)\n    \}")):
        p = os.path.join(JAVA, "multiblock", fn)
        s = open(p, encoding="utf-8").read()
        for m in re.finditer(pat_fn, s, re.S):
            mid = m.group(1)
            ids = re.findall(r'cell\("(?:unit_operations:)?([a-z0-9_]+)"', m.group(2))
            shells[mid] = set(ids)
    # magnetic press (MachineSpecs.java)
    p = os.path.join(JAVA, "multiblock", "MachineSpecs.java")
    s = open(p, encoding="utf-8").read()
    consts = dict(re.findall(r'String ([A-Z0-9_]+_ID) = "([a-z0-9_]+)";', s))
    m = re.search(r"buildMagneticPress\(\)\s*\{(.*?)\n    \}", s, re.S)
    if m:
        ids = set()
        for c in re.findall(r"block\(\s*([A-Z0-9_]+_ID)", m.group(1)):
            if c in consts:
                ids.add(consts[c])
        shells["magnetic_press"] = ids
    # lithography (LithographyLayout.java)
    p = os.path.join(JAVA, "block", "LithographyLayout.java")
    s = open(p, encoding="utf-8").read()
    m = re.search(r"String\[\]\[\]\[\] ID = \{(.*?)\n    \};", s, re.S)
    if m:
        ids = set(re.findall(r'"([a-z0-9_]+)"', m.group(1))) - {"air"}
        shells["lithography"] = ids
        console = {"control_panel"}
        shells["lithography"] |= console
    return shells


def parse_host():
    """晶体管主机：符号 → 方块短 id 集合。"""
    p = os.path.join(JAVA, "multiblock", "TransistorComputerLayout.java")
    s = open(p, encoding="utf-8").read()
    consts = dict(re.findall(r'public static final String ([A-Z_]+_ID) = "([a-z0-9_]+)";', s))
    rows_m = re.search(r"ROWS\s*=\s*\{(.*?)\};", s, re.S)
    chars = set("".join(re.findall(r'"([^"]*)"', rows_m.group(1)))) - {"."}
    cmap = dict(re.findall(r"case '(.)' -> block\(([A-Z_]+_ID)", s))
    ids = set()
    for ch in chars:
        c = cmap.get(ch)
        if c and c in consts:
            ids.add(consts[c])
    return ids


def main():
    reg = audit.load_registries()
    recipes = []
    for p in sorted(glob.glob(os.path.join(RECIPE_DIR, "*.json"))):
        name = os.path.basename(p)[:-5]
        d = json.load(open(p, encoding="utf-8"))
        r = audit.normalize(name, d)
        recipes.append(r)
    tree = reg["tree"]
    owner = {}
    for n in tree["nodes"]:
        for rid in ((n.get("unlock") or {}).get("recipes") or []):
            owner[rid] = n["id"]

    # ── 物种节点 ──
    GASES = set("unit_operations:" + g for g in reg["uo_gases"]) | {"unit_operations:mixed_gas"}

    def nid(kind, idv):
        # 气体物种既可能以 fluid（process_station 的 fluid 字段）也可能以 gas（化学池/机器）出现，统一成 gas:
        if kind == "fluid" and idv in GASES:
            kind = "gas"
        return idv if kind == "item" else kind + ":" + idv

    def is_uo(x):
        return isinstance(x, str) and x.startswith("unit_operations:")

    # 世界生成原矿方块物品（ModOres.ORE_IDS）+ 无配方产出的世界岩矿
    ore_src = open(os.path.join(JAVA, "bootstrap", "ModOres.java"), encoding="utf-8").read()
    m = re.search(r"ORE_IDS = \{(.*?)\};", ore_src, re.S)
    ore_blocks = re.findall(r'"([a-z0-9_]+)"', m.group(1))
    raw_world = [i for i, rs in ((i, rs) for i, rs in [])]  # placeholder
    # 用 audit 产出：无产出仅消耗的 uo 物品（去掉工位失败品/废卡）
    ad = json.load(open(os.path.join(HERE, "audit_data.json"), encoding="utf-8"))
    raw_items = [x for x, _ in ad["checks"]["raw_consumed"]
                 if not re.match(r"unit_operations:(defective_|spent_punch_card)", x)]
    free = set()
    for o in ore_blocks:
        free.add("unit_operations:" + o)
    for x in raw_items:
        free.add(x)

    def inp_free(e):
        k, i = e["kind"], e["id"]
        if k == "tag":
            return True
        if not is_uo(i):
            return True
        return i in free

    # ── 机器表 ──
    shells = parse_machine_shells()
    host_ids = parse_host()
    sys.path.insert(0, os.path.join(ROOT, "工具"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("rtd", os.path.join(ROOT, "工具", "research_tree_data.py"))
    rtd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rtd)
    consoles = dict(rtd.MACHINE_CONSOLE_RID)
    consoles.setdefault("lithography", "craft_litho_control_panel")
    machines = {}
    for mid in sorted(set(shells) | set(consoles)):
        machines[mid] = {"shell": shells.get(mid, set()), "console": consoles.get(mid)}
    # 归一 machine id：station 机器名与 book 一致；electrolysis_pool / chemistry_pool 已在 consoles
    if "chemistry_pool" not in consoles:
        machines["chemistry_pool"] = {"shell": shells.get("chemistry_pool", set()),
                                      "console": "craft_chemistry_pool_terminal"}

    def recipe_machine(r):
        t = r["type"]
        if t == "unit_operations:process_station":
            return STATION_TO_MACHINE.get(r["attrs"].get("station"))
        if t == "unit_operations:chemistry_pool":
            return "chemistry_pool"
        if t in ("unit_operations:electrolysis_gas", "unit_operations:electrolysis_refining"):
            return "electrolysis_pool"
        if t == "unit_operations:machine_recipe":
            return r["attrs"].get("machine")
        if t == "unit_operations:lithography_exposure":
            return "lithography"
        if t == "unit_operations:magnetic_press":
            return "magnetic_press"
        if t == "unit_operations:sorting":
            return "sorting_table"
        return None  # Create / 原版

    rm = {}
    for r in recipes:
        rm[r["file"]] = recipe_machine(r)

    # 机器覆盖检查
    missing_machine = [r["file"] for r in recipes if r["type"].startswith("unit_operations:") and rm[r["file"]] not in machines]
    machine_recipes = collections.Counter(m for m in rm.values() if m)
    zero_recipe_machines = sorted(m for m in machines if machine_recipes[m] == 0)

    # ── 模拟 ──
    have = set(free)

    def add_have(kind, idv):
        key = nid(kind, idv)
        if key not in have:
            have.add(key)
            return True
        return False

    def inputs_ok(r):
        for e in r["ins"]:
            if not inp_free(e) and nid(e["kind"], e["id"]) not in have:
                return False
        return True

    def apply_craft(r):
        changed = False
        for e in r["outs"]:
            if e["kind"] == "tag":
                continue
            if add_have(e["kind"], e["id"]):
                changed = True
        return changed

    def machine_ready_blocks(mid):
        # 控制台 + 结构块（方块物品）是否都可得；控制台本身也在 shell 里
        req = set()
        for b in machines[mid]["shell"]:
            if b:
                req.add("unit_operations:" + b)
        return [x for x in req if x not in have]

    craft_recs = [r for r in recipes if r["type"] in CRAFT_TYPES]
    our_recs = [r for r in recipes if r["type"].startswith("unit_operations:")]

    # 阶段 0：零研究（done = 根节点），只能跑 craft/create 配方 + 未受门禁的自有配方
    root = tree["root"]
    done = {root}

    def run_closure(done_set):
        """在给定已研究节点集下，反复跑 craft 配方 + 未受门禁/已解锁的自有配方（机器需可造）。"""
        built_prev = None
        for _ in range(200):
            changed = False
            for r in craft_recs:
                # 2026-12-28：被研究门禁的合成配方（如各机器中控台 / control_pcb）同样按 done 拦 ——
                # 此前 craft 类型一律不查 owner，零研究模拟会「造出」被门禁的中控台（lathe 等被误算可造）。
                if r["id"] in owner and owner[r["id"]] not in done_set:
                    continue
                if inputs_ok(r) and apply_craft(r):
                    changed = True
            # 机器可造？
            built = set()
            for mid in machines:
                if not machine_ready_blocks(mid):
                    built.add(mid)
            # 自有配方（已解锁 + 机器可造）
            for r in our_recs:
                m = rm[r["file"]]
                if m not in built:
                    continue
                if tree["nodes"] and r["id"] in owner and owner[r["id"]] not in done_set:
                    continue
                if inputs_ok(r) and apply_craft(r):
                    changed = True
            if not changed:
                return built
        return set()

    built0 = run_closure(done)
    host_req = sorted("unit_operations:" + b for b in host_ids)
    host_missing0 = [x for x in host_req if x not in have]

    # 阶段 1：研究循环（研究要主机可造）
    node_by_id = {n["id"]: n for n in tree["nodes"]}
    research_enabled = not host_missing0
    research_log = []
    stalled = {}
    for _round in range(60):
        if not research_enabled:
            break
        progressed = False
        for n in tree["nodes"]:
            nid2 = n["id"]
            if nid2 in done:
                continue
            if any(p not in done for p in n["prereq"]):
                continue
            # 2026-12-29：cost.item（样件）只是设计 / 终端料槽提示 —— ResearchNode.item 的
            # javadoc 明写「仅作设计 / 终端料槽提示，仿真不扣」，游戏里研究入队 / 推进不检查也不扣
            # 样件物品（见 ResearchNode / ResearchState）。旧模拟把它当硬前置，会让
            # 「样件 = 本节点解锁的配方产物」（储能电池六节点：样件 lead_acid_battery / … /
            # supercapacitor）形成假的死锁。这里不再按 cost.item 拦研究。
            done.add(nid2)
            stalled.pop(nid2, None)
            research_log.append(nid2)
            progressed = True
            run_closure(done)
        if not progressed:
            break
    built_final = run_closure(done)
    stalled = {k: v for k, v in stalled.items() if k not in done}
    blocked_recipes = []
    for r in our_recs:
        m = rm[r["file"]]
        reasons = []
        if m not in built_final:
            reasons.append("机器不可造: " + str(m))
        if r["id"] in owner and owner[r["id"]] not in done:
            reasons.append("未解锁: " + owner[r["id"]])
        miss = [nid(e["kind"], e["id"]) for e in r["ins"] if not inp_free(e) and nid(e["kind"], e["id"]) not in have]
        if miss:
            reasons.append("缺输入: " + ", ".join(miss[:4]))
        if reasons:
            blocked_recipes.append({"file": r["file"], "reasons": reasons})
    # 不可达的产物（任何配方产出的 uo 物种但最终不可得）
    prod_all = set()
    for r in recipes:
        for e in r["outs"]:
            if e["kind"] != "tag" and is_uo(e["id"]):
                prod_all.add(nid(e["kind"], e["id"]))
    unreachable = sorted(x for x in prod_all if x not in have)

    out = {
        "recipes": len(recipes),
        "machines": len(machines),
        "host_shell_blocks": sorted(host_ids),
        "host_missing_at_zero_research": host_missing0,
        "built_zero_research": sorted(built0),
        "research_enabled": research_enabled,
        "done_after_sim": len(done),
        "total_nodes": len(tree["nodes"]),
        "stalled_nodes": stalled,
        "blocked_recipes": blocked_recipes,
        "unreachable_products": unreachable,
        "missing_machine_recipes": missing_machine,
        "machines_zero_recipes": zero_recipe_machines,
        "machine_recipe_counts": dict(machine_recipes),
        "have_count": len(have),
        "done_list": sorted(done),
        "machine_missing_final": {mid: machine_ready_blocks(mid) for mid in machines if mid not in built_final},
        "probe": {k: (k in have) for k in [
            "unit_operations:graphite_electrode", "unit_operations:borosilicate_glass",
            "fluid:unit_operations:oxygen", "gas:unit_operations:oxygen",
            "unit_operations:sulfur_dust", "gas:unit_operations:sulfur_dioxide",
            "gas:unit_operations:sulfur_trioxide", "fluid:unit_operations:sulfuric_acid",
            "fluid:unit_operations:copper_sulfate_solution", "unit_operations:copper_anode",
            "unit_operations:electrolytic_copper", "unit_operations:high_purity_copper_ingot",
            "unit_operations:tungsten_concentrate", "unit_operations:tungsten_oxide",
            "unit_operations:tungsten_powder", "unit_operations:tungsten_ingot",
            "gas:unit_operations:nitrogen", "gas:unit_operations:ammonia",
        ]},
    }
    json.dump(out, open(os.path.join(HERE, "reachability.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("recipes", len(recipes), "machines", len(machines))
    print("host shell blocks:", sorted(host_ids))
    print("host missing at zero research:", host_missing0)
    print("built at zero research:", sorted(built0))
    print("research enabled:", research_enabled, "| done", len(done), "/", len(tree["nodes"]))
    print("stalled:", stalled)
    print("blocked recipes:", len(blocked_recipes))
    for b in blocked_recipes[:20]:
        print("  ", b["file"], b["reasons"])
    print("unreachable products:", len(unreachable), unreachable[:30])
    print("missing machine recipes:", missing_machine[:10], len(missing_machine))
    print("machines with zero recipes:", zero_recipe_machines)
    print("machine recipe counts:", dict(sorted(machine_recipes.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
