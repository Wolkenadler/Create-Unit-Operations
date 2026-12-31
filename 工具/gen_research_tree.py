# -*- coding: utf-8 -*-
"""
「机械动力：工法」研究科技树 —— 数据生成器（受 git 跟踪）

数据源：工具/research_tree_data.py（节点 / 成本 / 分支）+ 仓库实有配方
        src/main/resources/data/unit_operations/recipe/*.json（归属与存在性逐条核对）。
输出：  src/main/resources/data/unit_operations/research_tree.json
        （由 Java 侧 com.rog.unit_operations.research.ResearchTree 在加载时再校验一遍）

用法：python 工具/gen_research_tree.py
只写 research_tree.json，不碰其它文件。审计不过（缺配方 / 重复归属 / 前置不存在 / 环）即非零退出。
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RECIPE_DIR = ROOT / "src/main/resources/data/unit_operations/recipe"
OUT = ROOT / "src/main/resources/data/unit_operations/research_tree.json"

_spec = importlib.util.spec_from_file_location("research_tree_data", HERE / "research_tree_data.py")
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)

# 档位节点的叙事阶段（与合成线路 P1–P4 阶梯对齐）
STAGE_OF_TIER = {"tier_10um": "P3", "tier_6um": "P4", "tier_3um": "P4", "tier_1um": "P4"}
TIER_ORDER = {"10um": 0, "6um": 1, "3um": 2, "1um": 3}

RECIPES = {}
for p in sorted(RECIPE_DIR.glob("*.json")):
    RECIPES[p.stem] = json.loads(p.read_text(encoding="utf-8"))

NODE_IDS = {d[0] for d in D.NODE_DEFS}
machine_to_node = {d[7]: d[0] for d in D.NODE_DEFS if d[7]}
errors = []

# ── 1. 配方归属（每条受门禁配方有且仅属于一个节点；记录以无命名空间 id 存档，导出时补全） ──
owner = {}
kind = {}
ENDGAME_OVERRIDE = getattr(D, "ENDGAME_RECIPE_TO_NODE", {})


def assign(rid, nid, k):
    if rid not in RECIPES:
        errors.append(f"配方不存在：{rid}（→ {nid}）")
        return
    if rid in owner and owner[rid] != nid:
        errors.append(f"配方重复归属：{rid} 已属 {owner[rid]}，又归 {nid}")
        return
    owner[rid] = nid
    kind[rid] = k


# 2026-12-31 制剂与营养：CHIP_APPS 内的配方可来自任意类型（化学池 / 灌装台 machine_recipe /
# Create 搅拌与压实等），先由 CHIP_APPS 统一认领为 chip_app（优先于按类型 / 机器的默认归属），
# 下方主归属循环遇到已认领配方直接跳过，避免被自动归到 chemical_engineering / bottling_station。
CHIP_APP_IDS = set(D.CHIP_APPS)
for rid, nid in D.CHIP_APPS.items():
    assign(rid, nid, "chip_app")


for rid, j in RECIPES.items():
    if rid in CHIP_APP_IDS:
        continue
    t = j.get("type", "")
    # 2026-12-29 储能电池七档（Wave 2）：BATTERY_RECIPE_TO_NODE 覆盖优先
    # （非化学池：烧结炉 / 焙烧窑 / 电解池 / Create / 机械合成；覆盖默认机器节点归属）。
    if rid in getattr(D, "BATTERY_RECIPE_TO_NODE", {}):
        assign(rid, D.BATTERY_RECIPE_TO_NODE[rid], "battery")
        continue
    if t == "unit_operations:process_station":
        st = j.get("station")
        if st not in D.STATION_TO_NODE:
            errors.append(f"未知 process_station.station={st}（{rid}）")
            continue
        assign(rid, D.STATION_TO_NODE[st], "station")
    elif t == "unit_operations:chemistry_pool":
        # 气体线 12 条 gas_chem_* 按工艺归各气体机器节点；L3 有机化工 7 条归 organic_chemicals；
        # 终局 2 条归 void_distillation（映射表见 research_tree_data.py）；其余 chemistry_pool 仍归化学工程。
        # 2026-12-29 储能电池七档：BATTERY_CHEM_TO_NODE 的 12 条按工艺归各电池节点。
        if rid in getattr(D, "BATTERY_CHEM_TO_NODE", {}):
            assign(rid, D.BATTERY_CHEM_TO_NODE[rid], "battery")
        elif rid in D.ORGANIC_CHEM_TO_NODE:
            assign(rid, D.ORGANIC_CHEM_TO_NODE[rid], "chemistry_pool")
        elif rid in getattr(D, "ENDGAME_CHEM_TO_NODE", {}):
            assign(rid, D.ENDGAME_CHEM_TO_NODE[rid], "chemistry_pool")
        else:
            nid = D.GAS_CHEM_TO_NODE.get(rid, "chemical_engineering")
            assign(rid, nid, "gas_chemistry" if rid in D.GAS_CHEM_TO_NODE else "chemistry_pool")
    elif t == "unit_operations:machine_recipe":
        # 气体机器配方（52 条 = 空分塔动态分馏 0 + 合成氨 1 + 重整 4 + 臭氧 1 + CVD 3 + 混配 4 + 收集 1 + 灌装台 38）
        # + 冶金机器配方（38 条 = 焙烧窑 9 + 熔铸炉 10 + 电弧炉 3 + 烧结炉 3 + 浸出槽 12
        #   + 板框压滤机 1 条 re_filter_press）
        # 按 JSON 的 machine 字段归对应机器节点。
        # 2026-12-30 基岩合金加码包：ENDGAME_RECIPE_TO_NODE 覆盖（归终局节点）优先。
        if rid in ENDGAME_OVERRIDE:
            assign(rid, ENDGAME_OVERRIDE[rid], "machine_recipe")
            continue
        mid = j.get("machine")
        if mid not in machine_to_node:
            errors.append(f"machine_recipe.machine 没有对应节点：{mid}（{rid}）")
            continue
        assign(rid, machine_to_node[mid], "machine_recipe")
    elif t in ("unit_operations:electrolysis_gas", "unit_operations:electrolysis_refining"):
        assign(rid, "electrolysis", "electrolysis")
    elif t == "unit_operations:lithography_exposure":
        sfx = rid.rsplit("_", 1)[-1]
        if sfx not in D.LITHO_TO_NODE:
            errors.append(f"曝光配方后缀无法识别：{rid}")
            continue
        assign(rid, D.LITHO_TO_NODE[sfx], "exposure")
    elif t == "unit_operations:magnetic_press":
        # 2026-12-30 加码包 press_compact 归 super_solid_aggregation；其余仍归 magnetic_press。
        assign(rid, ENDGAME_OVERRIDE.get(rid, "magnetic_press"), "magnetic_press")
    elif t == "unit_operations:sorting":
        assign(rid, "sorting_table", "sorting")

# 2026-12-30 基岩合金加码包 / 工艺审计：Create 配方默认不按类型入树，按映射补门禁
for rid, nid in ENDGAME_OVERRIDE.items():
    if rid not in RECIPES:
        errors.append(f"加码包映射里的配方不存在：{rid}")
        continue
    if nid not in NODE_IDS:
        errors.append(f"加码包映射里的节点不存在：{nid}（{rid}）")
        continue
    rtype = RECIPES[rid].get("type", "")
    if rtype.startswith("create:"):
        # create:compacting：press_compact 由磁压机迁 Create 压实（工艺审计 2026-12-30）
        if rtype not in ("create:milling", "create:mixing", "create:compacting"):
            errors.append(f"加码包 Create 配方类型非法：{rid} {rtype}")
            continue
        assign(rid, nid, "endgame_create")
    elif rtype not in ("unit_operations:machine_recipe", "unit_operations:magnetic_press"):
        errors.append(f"加码包映射里的配方类型未预期：{rid} {rtype}")

# 2026-12-30 配方绕路审计：9 条自研配方迁回 Create / 原版标准加工框架（id / 归属不变；
# rock_salt_solution 仍走 P0_DEFAULT_RECIPES 零门禁，不在映射表内）。
for rid, nid in getattr(D, "DETOUR_CREATE_TO_NODE", {}).items():
    if rid not in RECIPES:
        errors.append(f"绕路迁移映射里的配方不存在：{rid}")
        continue
    if nid not in NODE_IDS:
        errors.append(f"绕路迁移映射里的节点不存在：{nid}（{rid}）")
        continue
    rtype = RECIPES[rid].get("type", "")
    if rtype not in getattr(D, "DETOUR_CREATE_TYPES", ()):
        errors.append(f"绕路迁移映射里的配方类型未预期：{rid} {rtype}")
        continue
    assign(rid, nid, "endgame_create")

# 2026-12-28 Q26=A：4 条 L3 Create 压实配方（固化 / 层压 / 覆铜 / 石英谐振器）归 organic_chemicals
for rid, nid in getattr(D, "ORGANIC_COMPACT_TO_NODE", {}).items():
    if rid not in RECIPES:
        errors.append(f"有机化工压实映射里的配方不存在：{rid}")
        continue
    if nid not in NODE_IDS:
        errors.append(f"有机化工压实映射里的节点不存在：{nid}（{rid}）")
        continue
    if RECIPES[rid].get("type") != "create:compacting":
        errors.append(f"有机化工压实映射里的配方不是 create:compacting：{rid}")
        continue
    assign(rid, nid, "organic_create")

for rid, nid in D.GAS_CHEM_TO_NODE.items():
    if rid not in RECIPES:
        errors.append(f"气体化学映射里的配方不存在：{rid}")
    elif RECIPES[rid].get("type") != "unit_operations:chemistry_pool":
        errors.append(f"气体化学映射里的配方不是 chemistry_pool：{rid}")

for rid, nid in D.ORGANIC_CHEM_TO_NODE.items():
    if rid not in RECIPES:
        errors.append(f"有机化工映射里的配方不存在：{rid}")
    elif RECIPES[rid].get("type") != "unit_operations:chemistry_pool":
        errors.append(f"有机化工映射里的配方不是 chemistry_pool：{rid}")
    if nid not in NODE_IDS:
        errors.append(f"有机化工映射里的节点不存在：{nid}（{rid}）")

for rid, nid in getattr(D, "ENDGAME_CHEM_TO_NODE", {}).items():
    if rid not in RECIPES:
        errors.append(f"终局化学池映射里的配方不存在：{rid}")
    elif RECIPES[rid].get("type") != "unit_operations:chemistry_pool":
        errors.append(f"终局化学池映射里的配方不是 chemistry_pool：{rid}")
    if nid not in NODE_IDS:
        errors.append(f"终局化学池映射里的节点不存在：{nid}（{rid}）")

# 2026-12-29 储能电池七档（Wave 2）：电池映射表校验（化学池 12 + 其他 16）
BATTERY_TYPES = ("unit_operations:chemistry_pool", "unit_operations:machine_recipe",
                 "unit_operations:electrolysis_refining", "create:crushing", "create:splashing",
                 "create:pressing", "create:mixing", "create:mechanical_crafting")
for rid, nid in getattr(D, "BATTERY_CHEM_TO_NODE", {}).items():
    if rid not in RECIPES:
        errors.append(f"电池化学池映射里的配方不存在：{rid}")
    elif RECIPES[rid].get("type") != "unit_operations:chemistry_pool":
        errors.append(f"电池化学池映射里的配方不是 chemistry_pool：{rid}")
    if nid not in NODE_IDS:
        errors.append(f"电池化学池映射里的节点不存在：{nid}（{rid}）")
for rid, nid in getattr(D, "BATTERY_RECIPE_TO_NODE", {}).items():
    if rid not in RECIPES:
        errors.append(f"电池配方映射里的配方不存在：{rid}")
    elif RECIPES[rid].get("type") not in BATTERY_TYPES:
        errors.append(f"电池配方映射里的配方类型未预期：{rid} {RECIPES[rid].get('type')}")
    if nid not in NODE_IDS:
        errors.append(f"电池配方映射里的节点不存在：{nid}（{rid}）")

for rid, nid in D.CHIP_APPS.items():
    assign(rid, nid, "chip_app")

# 机床刀头合成（2026-12-28）：车刀 → lathe 节点；铣刀 → machine_tool 节点
for rid, nid in D.TOOL_CRAFT_TO_NODE.items():
    if rid not in RECIPES:
        errors.append(f"工具合成映射里的配方不存在：{rid}")
    elif RECIPES[rid].get("type") != "create:mechanical_crafting":
        errors.append(f"工具合成映射里的配方不是 create:mechanical_crafting：{rid}")
    if nid not in NODE_IDS:
        errors.append(f"工具合成映射里的节点不存在：{nid}（{rid}）")
for rid, nid in D.TOOL_CRAFT_TO_NODE.items():
    assign(rid, nid, "tool_craft")

for mid, rid in D.MACHINE_CONSOLE_RID.items():
    if rid in D.P0_CONSOLE_RIDS:
        if rid in RECIPES:
            # P0 终端/中控台免门禁：不得出现在任何节点的解锁表里
            if rid in owner:
                errors.append(f"P0 中控台不得被门禁：{rid}")
        else:
            errors.append(f"P0 中控台配方不存在：{rid}")
        continue
    nid = machine_to_node.get(mid)
    if nid is None:
        errors.append(f"机器 {mid} 没有对应节点")
        continue
    assign(rid, nid, "console")


# 2026-12-28 前期生存 P0（H4）：零门禁放行 —— 从归属表移除（不得留在任何节点的 unlock.recipes）。
for rid in getattr(D, "P0_DEFAULT_RECIPES", ()):
    if rid not in RECIPES:
        errors.append(f"P0 放行配方不存在：{rid}")
        continue
    owner.pop(rid, None)
    kind.pop(rid, None)

# 2026-12-31 R6 弓弩中间件：3 条新 machine_tool 配方按拍板记录不登记进研究树（零研究门禁），
# 从归属表移除，不计入 gatedRecipeCount（门禁 3 条仍可由卧式铣床直接加工）。
for rid in getattr(D, "UNGATED_RECIPES", ()):
    if rid not in RECIPES:
        errors.append(f"树外放行配方不存在：{rid}")
        continue
    owner.pop(rid, None)
    kind.pop(rid, None)


def sort_key(rid):
    m = re.search(r"_(10|6|3|1)um", rid)
    t = TIER_ORDER.get((m.group(1) + "um") if m else "", 9)
    lm = re.search(r"_layer(\d+)", rid)
    layer = int(lm.group(1)) if lm else 0
    base = re.sub(r"_(10|6|3|1)um", "", rid)
    base = re.sub(r"_layer\d+", "", base)
    return (base, t, layer, rid)


unlocks = {d[0]: [] for d in D.NODE_DEFS}
for rid, nid in owner.items():
    unlocks[nid].append(rid)
for nid in unlocks:
    unlocks[nid].sort(key=lambda rid: (0 if kind[rid] == "console" else 1, sort_key(rid)))

# ── 2. 节点对象 + 前置 / 环 / 深度 ──
nodes = []
by_id = {}
defs_index = {}
for i, d in enumerate(D.NODE_DEFS):
    nid, title, sub, branch, rank, prereq, sample, mid, desc, gate = d
    defs_index[nid] = i
    for p in prereq:
        if p not in NODE_IDS:
            errors.append(f"前置不存在：{nid} → {p}")
    cost = getattr(D, "NODE_COST_OVERRIDE", {}).get(nid) or D.RANK_COST.get(rank, {"cards": 0, "fe": 0, "sec": 0})
    stage = "P0"
    console = None
    machine = None
    if mid:
        stage = D.MACHINE_STAGE[mid]
        rid_console = D.MACHINE_CONSOLE_RID[mid]
        # 2026-12-28 前期生存 P0（H3）：P0_CONSOLE_RIDS 里的中控台不进任何节点的 unlock（零门禁）；
        # ResearchTree 校验 machine / console 同有同无 ⇒ 这类节点的 machine 元数据也留空
        # （stage 仍按 MACHINE_STAGE 算，如 leaching_vat → P0）。
        p0Console = rid_console in D.P0_CONSOLE_RIDS
        console = None if p0Console else "unit_operations:" + rid_console
        machine = None if p0Console else mid
    elif nid in STAGE_OF_TIER:
        stage = STAGE_OF_TIER[nid]
    else:
        stage = getattr(D, "NODE_STAGE", {}).get(nid, "P0")
    node = {
        "id": nid, "title": title, "sub": sub, "desc": desc, "stage": stage, "branch": branch,
        "rank": rank, "root": nid == "basic_computing",
        "prereq": list(prereq),
        "cost": {"cards": cost["cards"], "fe": cost["fe"], "seconds": cost["sec"],
                 "item": ("unit_operations:" + sample.split(":")[1]) if sample and sample.startswith("unit_operations:") else sample},
        "unlock": {"machine": machine, "console": console, "recipes": []},
        "gate": gate,
        "pos": {"col": 0, "row": 0},
    }
    if node["root"]:
        if prereq or rank != 0:
            errors.append("根节点必须无边且 rank=0")
        if console or unlocks[nid]:
            errors.append("根节点不得解锁配方（P0 默认放行）")
    if node["stage"] not in ("P0", "P1", "P2", "P3", "P4"):
        errors.append(f"阶段非法：{nid} → {node['stage']}")
    if node["branch"] not in {b[0] for b in D.BRANCHES}:
        errors.append(f"分支非法：{nid} → {node['branch']}")
    nodes.append(node)
    by_id[nid] = node

for rid, nid in owner.items():
    by_id[nid]["unlock"]["recipes"].append("unit_operations:" + rid)
for n in nodes:
    con = n["unlock"]["console"]
    n["unlock"]["recipes"].sort(key=lambda full: (0 if full == con else 1,
                                                    sort_key(full.split(":", 1)[1])))
    if con and con not in n["unlock"]["recipes"]:
        errors.append(f"中控台未进解锁表：{n['id']} → {con}")

# 拓扑 + 深度（Kahn）
indeg = {n["id"]: len(n["prereq"]) for n in nodes}
children = {n["id"]: [] for n in nodes}
for n in nodes:
    for p in n["prereq"]:
        if p in children:
            children[p].append(n["id"])
queue = [n["id"] for n in nodes if indeg[n["id"]] == 0]
order = []
while queue:
    x = queue.pop(0)
    order.append(x)
    for c in children[x]:
        indeg[c] -= 1
        if indeg[c] == 0:
            queue.append(c)
if len(order) != len(nodes):
    errors.append("前置关系存在环")
depth = {}
for x in order:
    depth[x] = 0 if not by_id[x]["prereq"] else 1 + max(depth[p] for p in by_id[x]["prereq"])

# stage / rank 与前置拓扑自洽（E1）：节点不得早于任何前置、不得比前置便宜
STAGE_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4}
RANK_PREREQ_EXEMPT = getattr(D, "RANK_PREREQ_EXEMPT", {})
for x in order:
    nx = by_id[x]
    for p in nx["prereq"]:
        np = by_id[p]
        if STAGE_ORDER[nx["stage"]] < STAGE_ORDER[np["stage"]]:
            errors.append(f"stage 倒挂：{x}（{nx['stage']}）< 前置 {p}（{np['stage']}）")
        if nx["rank"] < np["rank"] and p not in RANK_PREREQ_EXEMPT.get(x, ()):
            errors.append(f"rank 倒挂：{x}（r{nx['rank']}）< 前置 {p}（r{np['rank']}）")

# 布局（与预览页一致：按深度分列，列内按父节点重心排序）
max_col = max(depth.values()) + 1
cols = {d: sorted([n for n in nodes if depth[n["id"]] == d], key=lambda n: defs_index[n["id"]]) for d in range(max_col)}
y_of = {}
for d in range(max_col):
    lst = cols[d]
    if d > 0:
        lst.sort(key=lambda n: (
            sum(y_of[p] for p in n["prereq"]) / len(n["prereq"]) if n["prereq"] else 1e9,
            defs_index[n["id"]]))
    for i, n in enumerate(lst):
        y_of[n["id"]] = i
for d in range(max_col):
    for row, n in enumerate(sorted(cols[d], key=lambda n: y_of[n["id"]])):
        n["pos"] = {"col": d, "row": row}

# ── 3. 审计汇总 ──
if errors:
    for e in errors:
        print("✗", e)
    sys.exit(1)

gated = len(owner)
uo = sum(1 for v in kind.values() if v in (
    "station", "chemistry_pool", "gas_chemistry", "machine_recipe",
    "electrolysis", "exposure", "magnetic_press", "sorting", "tool_craft",
    "endgame_create", "organic_create", "battery"))
console_n = sum(1 for v in kind.values() if v == "console")
chip_n = sum(1 for v in kind.values() if v == "chip_app")
tot_cards = sum(n["cost"]["cards"] for n in nodes)
tot_fe = sum(n["cost"]["fe"] for n in nodes)
tot_sec = sum(n["cost"]["seconds"] for n in nodes)
# 2026-12-28 E1/E2/L5/L6/L14/G-17：285 → 296
#   +1 gas_mix_hcl_feed（gas_mixer）· +4 真空电弧/烧结新配方 · +5 L14 迁入自有类型
#   （ molten_salt / rock_salt_solution / rock_alumina + ndfeb_alloy / ore_solder_alloy）
#   · +1 chem_pool_2_ethylhexanol（chemical_engineering）
# 2026-12-28 稀土前端按矿种重做：+1 re_bastnasite_roast（roasting_kiln · machine_recipe）
#   · re_leach_concentrate 退役，re_monazite_dissolve 接替（chemical_engineering 仍 43 条）
# 2026-12-28 前期生存 P0：P0_DEFAULT_RECIPES 10 条移出门禁 + 浸出槽中控台进 P0_CONSOLE_RIDS
#   ⇒ 297 → 286（专有类型 254→244 · 中控台 35→34 · 芯片应用 8 不变）
# 2026-12-30 基岩合金加码包：+9 条新配方（8 条 super_solid_aggregation + 1 条 bedrock_forge）
#   ⇒ 326 → 335 · 专有类型 277 → 286 · 中控台 40 / 芯片应用 9 不变
# 2026-12-28 Q26=A：+4 条 L3 Create 压实配方（固化 / 层压 / 覆铜 / 石英谐振器）归 organic_chemicals
#   ⇒ 335 → 339 · 专有类型 286 → 290 · 中控台 40 / 芯片应用 9 不变
# 2026-12-28 板框压滤机 filter_press 节点：+1 机器配方 re_filter_press + 1 中控台合成
#   ⇒ 339 → 341 · 专有类型 290 → 291 · 中控台 40 → 41 / 芯片应用 9 不变
# 2026-12-29 深冷空分塔分气实装：删 8 条 gas_cryo_extract_* 配方（改动态分馏 Plan）
#   ⇒ 341 → 333 · 专有类型 291 → 283 · 中控台 41 / 芯片应用 9 不变
# 2026-12-29 火力发电机组 thermal_power 节点：+1 中控台合成 craft_machine_console_thermal_power_unit
#   （非 machine_recipe 机器，无机器配方）
#   ⇒ 333 → 334 · 专有类型 283 不变 · 中控台 41 → 42 / 芯片应用 9 不变
# 2026-12-29 储能电池七档 Wave 2：+6 节点 + 28 条电池配方门禁 + 1 条可选 chem_co2_calcite
#   （默认归 chemical_engineering）⇒ 334 → 363 · 专有类型 283 → 312 · 中控台 42 / 芯片应用 9 不变。
# 2026-12-29 氢氧燃料电池发电机组 fuel_cell_power 节点：+1 中控台合成 craft_machine_console_fuel_cell_plant
#   （非 machine_recipe 机器，无机器配方）⇒ 371 → 372 · 专有类型 320 不变 · 中控台 42 → 43 / 芯片应用 9 不变。
# 2026-12-29 太阳能光伏电站 solar_power 节点：+1 中控台合成 craft_machine_console_solar_pv_plant
#   （非 machine_recipe 机器，无机器配方）⇒ 372 → 373 · 专有类型 320 不变 · 中控台 43 → 44 / 芯片应用 9 不变。
# 2026-12-29 电池难度重平衡：新增 5 条电芯 Create 搅拌配方（cell_sodium_ion / cell_lfp_blade /
#   cell_ncm_4680 / cell_solid_state / cell_supercap，均归各电池节点）
#   ⇒ 373 → 378 · 专有类型 320 → 325 · 中控台 44 / 芯片应用 9 不变。
# 2026-12-30 配方审计去重：删 4 条重复配方，其中 2 条原受门禁（metal_tungsten_ingot /
#   metal_molybdenum_ingot 均归 melting_furnace · machine_recipe）⇒ 门禁 378 → 376 ·
#   专有类型 325 → 323 · 中控台 44 / 芯片应用 9 不变。
#   （alloy_nickel_superalloy / rock_graphite_electrode 为 Create 类型，本就不入树门禁。）
# 2026-12-30 金属锭装备梯度 R2：+2 条熔铸炉机器配方（melt_steel_ingot / melt_stainless_steel_ingot）
#   ⇒ 门禁 376 → 378 · 专有类型 323 → 325 · 中控台 44 / 芯片应用 9 不变。
# 2026-12-30 基岩合金胸甲飞行：+1 条 Create 动力合成 craft_integrated_jetpack（归 bedrock_forge ·
#   chip_app）⇒ 门禁 378 → 379 · 专有类型 325 不变 · 中控台 44 不变 · 芯片应用 9 → 10。
# 2026-12-31 移除基岩合金锻造台：9 条 forge_bedrock_* 由 machine_recipe 改归 chip_app（专有类型 −9）；
#   删中控台合成 craft_machine_console_bedrock_forge（中控台 −1）；CHIP_APPS 10 → 25
#   （+9 装备 + 人工鞘翅 / 集成鞘翅 / 4 种细节材料 6 条）⇒ 门禁 379 − 1 + 6 = 384 ·
#   专有类型 325 → 316 · 中控台 44 → 43 · 芯片应用 10 → 25；
#   bedrock_forge 节点保留 id，machine / console = None（阶段由 NODE_STAGE 固定 P4），解锁 20 条。
# 2026-12-31 附魔书 / 旧世界遗产：新增纯技术节点 relic_analysis（P2 · rank 3 · metal，追加末尾），
#   CHIP_APPS 25 → 34（仪式残卷 ritual_scroll + 5 条 bind_scroll_* + 3 条 orient_binding_*；
#   动力锯拆书 saw_relic_book 不设研究门禁、不入表）⇒ 门禁 393 = 316 + 43 + 34 ·
#   节点 64 / 可研 63 / 前置边 187 / 成本 716 卡 · 1,055,000 FE · 6,845 s；
#   专有类型 316 / 中控台 43 不变；bedrock_forge 解锁 20 不变。
# 2026-12-31 金属锭优化（P0+P1）：删除 melting_furnace 机器节点，原位替换为纯研究节点 heat_metallurgy
#   （P1 · rank 1 · metal，machine/console None；节点仍是 64 / 可研 63）；12 条熔铸配方（11 条转为
#   create:mixing heated + ore_solder_alloy）经 DETOUR_CREATE_TO_NODE 归 heat_metallurgy（专有类型不变）；
#   sinter_special_steel 转 create:compacting heated 仍归 sintering_furnace（ENDGAME 覆盖改值，专有类型不变）；
#   删中控台合成 craft_machine_console_melting_furnace（中控台 43 → 42）；12 个下游节点前置
#   melting_furnace → heat_metallurgy、新节点前置 basic_computing + arc_smelting ⇒ 前置边 187 → 186，
#   最长深度 19 → 17；节点成本 -4 卡 / -4,000 FE / -30 s ⇒ 716→712 卡 · 1,051,000 FE · 6,815 s；
#   CHIP_APPS 34 不变 ⇒ 门禁 392 = 316 + 42 + 34。
# 2026-12-31 发酵浸取罐（machine=fermenter，chem · P2 · rank 3，追加节点末尾）：+1 节点 / +1 可研，
#   前置 organic_chemicals + bottling_station ⇒ 前置边 186 → 188；解锁 = 中控台合成
#   craft_machine_console_fermenter + 2 条 machine_recipe（ferment_wheat_protein / ferment_caffeine_extract）
#   ⇒ 专有类型 316 → 318、中控台 42 → 43、芯片应用 34 不变；门禁 392 → 395 = 318 + 43 + 34；
#   成本 +8 卡 / +8,000 FE / +75 s ⇒ 720 卡 · 1,059,000 FE · 6,890 s；节点 65 / 可研 64。
# 2026-12-31 制剂与营养（chem · P2 · rank 2，追加节点末尾）：+1 节点 / +1 可研，前置
#   fermenter + bottling_station ⇒ 前置边 188 → 190；CHIP_APPS 34 → 55（+21 条 form_* 配方：
#   10 条食物 + 9 条药剂 + 2 条药用中间体，化学池 / 灌装台 / Create 等类型统一由 CHIP_APPS 优先认领为
#   chip_app）⇒ 门禁 395 → 416 = 318 + 43 + 55；
#   专有类型 318 / 中控台 43 不变；成本 +6 卡 / +6,000 FE / +60 s ⇒ 726 卡 · 1,065,000 FE · 6,950 s；
#   节点 66 / 可研 65。
# 2026-12-31 旧机床孤品清理：删 5 条 machine_recipe（machine_tool 4 条：mill_machine_bed /
#   mill_machine_column / mill_spindle_headstock / mill_work_table；lathe 1 条：lathe_ball_screw）
#   ⇒ 总配方 981 → 976 · 专有类型 318 → 313 · 中控台 43 / 芯片应用 55 不变
#   ⇒ 门禁 416 → 411 = 313 + 43 + 55；节点 66 / 可研 65 / 边 190 / 深度 17 /
#   成本 726 卡 · 1,065,000 FE · 6,950 s 不变；machine_tool 解锁 6→2、lathe 解锁 5→4。
if (gated, uo, console_n, chip_n) != (411, 313, 43, 55):
    print(f"✗ 归属统计不符预期：gated={gated} uo={uo} console={console_n} chip={chip_n}")
    sys.exit(1)

doc = {
    "version": 1,
    "root": "basic_computing",
    "nodes": nodes,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

print("=" * 72)
print("研究科技树 JSON 已生成：", OUT.relative_to(ROOT))
print(f"节点 {len(nodes)}（起点 1 + 研究 {len(nodes) - 1}）· 分支 {len(D.BRANCHES)} · 最长深度 {max(depth.values())}（{max_col} 列）")
print(f"门禁配方 {gated} = 专有类型 {uo} + P1+ 中控台 {console_n} + 芯片应用 {chip_n}；归属唯一，配方均存在")
print(f"成本合计：{tot_cards} 卡 · {tot_fe:,} FE · 基准 {tot_sec:,} s")
print(f"文件大小：{OUT.stat().st_size:,} B")
