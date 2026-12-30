#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_metallurgy_recipes.py —— 冶金缺失机器 5 台 + 板框压滤机 1 台的配方生成器（2026-12-28）。

把原先靠 Create 加热搅拌 / 原版高炉 / 粉碎硬凑的 33 条配方迁到
`unit_operations:machine_recipe`（machine = 5 台冶金机器之一），并生成 5 条中控台合成配方；
2026-12-28 补第 6 台板框压滤机 filter_press 的正式机器配方 re_filter_press（替代已退役的
Create 机械压机 + 工作盆过渡配方 re_filter_press_basin）与中控台合成配方：

  roasting_kiln 焙烧回转窑（9）：
    refined_smelt_pyrite / ilmenite / molybdenite / wolframite、ore_pyrite_roast /
    ore_ilmenite_roast、metal_tungsten_oxide、metal_titanium_sponge、
    re_bastnasite_roast（稀土前端 2026-12-28：氟碳铈矿粗矿氧化焙烧 → 焙烧氟碳铈矿）
  melting_furnace 熔铸炉（8）：
    purify_copper_ingot / iron / zinc；
    refined_smelt_{cassiterite→tin_ingot, cobalt→cobalt_ingot, galena→lead_ingot,
    manganese→manganese_ingot, nickel→nickel_ingot}（精矿 + 煤 → 锭×2 + 渣×1）
    （2026-12-30 配方审计去重：钼锭改由真空烧结炉 sinter_molybdenum 独家产出、
    钨锭改由真空电弧炉 metal_tungsten_ingot_vacuum 独家产出，本炉不再双写）
  vacuum_arc_furnace 真空电弧炉（3）：metal_titanium_ingot、metal_superalloy_ingot、
    metal_tungsten_ingot_vacuum
  sintering_furnace 真空烧结炉（3）：ndfeb_sinter、sinter_molybdenum、
    sinter_graphite_electrode
  create:milling 1 条（2026-12-30 配方绕路审计）：ndfeb_powder 原为真空烧结炉无热制粉
    （合金锭 → 粉，无氢无热），迁 Create 研磨（同 mill_special_steel_binder 写法），
    配方 id / 文件名不变
  leaching_vat 选矿浸出槽（12）：refine_{apatite,borax,cassiterite,cobalt,fluorite,galena,
    ilmenite,manganese,molybdenite,nickel,pyrite,wolframite}（O-11 按矿种分 4 类药方）
  filter_press 板框压滤机（1）：re_filter_press（稀土浸出液 1000 + 滤布 → 滤液 800 + 滤饼；
    160 刻 · 4800 FE · 32 SU · 常温不加热；正式多方块替代 Create 压机 + 工作盆过渡做法）
  + 6 条 craft_machine_console_<mid>（统一 SCS / PHP / MAM 格局）

口径：
  · ticks 取原配方 processing_time / cookingtime（未写缺省值者 100–120）；
  · fe/tick：焙烧 40、熔铸 60、真空电弧 120、烧结 120、浸出 30；
  · stress：焙烧 32、熔铸 48、真空电弧 64、烧结 48、浸出 24；
  · ore_*_roast 原 50% 铁粒副产改为必出 1 粒（machine_recipe 暂不支持概率产出）；
  · heat："高温" / "加热" / "—"（machine_recipe 的机内电加热：FE 供电即满足）；
  · 中控台 H 用 v4_cabinet_brick（不吃硼砂→硼硅玻璃链，避开零研究死锁；
    与 P0 起步三台中控台一致）。

幂等：同内容不重写。跑法：python 工具/gen_metallurgy_recipes.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import console_craft_defs as ccd  # 2026-12-29 中控台统一真值源（工具/console_craft_defs.py）
RD = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")

NS = "unit_operations:"
LEACH_ORES = ["apatite", "borax", "cassiterite", "cobalt", "fluorite", "galena",
              "ilmenite", "manganese", "molybdenite", "nickel", "pyrite", "wolframite"]


def item(rid, count=1):
    return {"item": rid, "count": count}


def tag(tid, count=1):
    return {"tag": tid, "count": count}


def out(rid, count=1):
    return {"id": rid, "count": count}


def machine_recipe(machine, items_in=(), fluids_in=(), items_out=(), fluids_out=(),
                   ticks=100, fe=4000, stress=32, heat="—"):
    doc = {"type": "unit_operations:machine_recipe", "machine": machine}
    ins = {}
    if items_in:
        ins["items"] = list(items_in)
    if fluids_in:
        ins["fluids"] = [{"fluid": f, "amount": a} for f, a in fluids_in]
    if ins:
        doc["inputs"] = ins
    outs = {}
    if items_out:
        outs["items"] = list(items_out)
    if fluids_out:
        outs["fluids"] = [{"fluid": f, "amount": a} for f, a in fluids_out]
    doc["outputs"] = outs
    doc["ticks"] = ticks
    doc["fe"] = fe
    doc["stress"] = stress
    doc["heat"] = heat
    return doc


RECIPES = {}


def add_station(mid, items_in, items_out, ticks, fept, stress, heat):
    return machine_recipe(mid, items_in=items_in, items_out=items_out, ticks=ticks,
                          fe=ticks * fept, stress=stress, heat=heat)


# ── roasting_kiln 焙烧回转窑（8 条）────────────────────────────────────────
for ore, product in (("pyrite", "sulfur_dust"), ("ilmenite", "titanium_dioxide"),
                     ("molybdenite", "molybdenum_concentrate"),
                     ("wolframite", "tungsten_concentrate")):
    RECIPES["refined_smelt_" + ore] = add_station(
        "roasting_kiln", [item(NS + "refined_" + ore)], [out(NS + product, 2)],
        120, 40, 32, "高温")
RECIPES["ore_pyrite_roast"] = add_station(
    "roasting_kiln", [tag("c:raw_materials/sulfur"), item("minecraft:coal")],
    [out(NS + "sulfur_dust"), out("minecraft:iron_nugget")], 100, 40, 32, "高温")
RECIPES["ore_ilmenite_roast"] = add_station(
    "roasting_kiln", [tag("c:raw_materials/titanium"), item("minecraft:coal")],
    [out(NS + "titanium_dioxide"), out("minecraft:iron_nugget")], 100, 40, 32, "高温")
RECIPES["metal_tungsten_oxide"] = machine_recipe(
    "roasting_kiln", items_in=[item(NS + "tungsten_concentrate")],
    fluids_in=[("unit_operations:sodium_hydroxide_solution", 500)],
    items_out=[out(NS + "tungsten_oxide")], ticks=120, fe=120 * 30, stress=32, heat="加热")
RECIPES["metal_titanium_sponge"] = add_station(
    "roasting_kiln", [item(NS + "titanium_dioxide"), item("minecraft:coal")],
    [out(NS + "titanium_sponge")], 200, 45, 32, "高温")
# 稀土前端 2026-12-28：氟碳铈矿氧化焙烧（Ce³⁺→Ce⁴⁺、脱 CO₂）→ 焙烧氟碳铈矿。
RECIPES["re_bastnasite_roast"] = add_station(
    "roasting_kiln", [item(NS + "crushed_bastnasite")],
    [out(NS + "roasted_bastnasite")], 120, 40, 32, "高温")

# ── melting_furnace 熔铸炉（8 条）──────────────────────────────────────────
# 2026-12-30 配方审计去重：删除 metal_molybdenum_ingot / metal_tungsten_ingot 两条双写
# （钼锭保留真空烧结炉 sinter_molybdenum，钨锭保留真空电弧炉 metal_tungsten_ingot_vacuum）。
for rid, src, product in (("purify_copper_ingot", "electrolytic_copper", "high_purity_copper_ingot"),
                          ("purify_iron_ingot", "sponge_iron", "high_purity_iron_ingot")):
    RECIPES[rid] = add_station("melting_furnace", [item(NS + src, 2)], [out(NS + product)],
                               120, 60, 48, "高温")
RECIPES["purify_zinc_ingot"] = add_station(
    "melting_furnace", [item(NS + "zinc_oxide"), item("minecraft:coal")],
    [out(NS + "high_purity_zinc_ingot")], 120, 60, 48, "高温")
# 5 条精矿 + 煤还原熔炼（原 create:mixing heated 120 刻）：锭×2 + 渣×1
for ore, ingot in (("cassiterite", "tin_ingot"),
                   ("cobalt", "cobalt_ingot"),
                   ("galena", "lead_ingot"),
                   ("manganese", "manganese_ingot"),
                   ("nickel", "nickel_ingot")):
    RECIPES["refined_smelt_" + ore] = add_station(
        "melting_furnace",
        [item(NS + "refined_" + ore), item("minecraft:coal")],
        [out(NS + ingot, 2), out(NS + "smelt_slag_" + ore)],
        120, 60, 48, "高温")

# ── vacuum_arc_furnace 真空电弧炉（1 条）───────────────────────────────────
RECIPES["metal_titanium_ingot"] = add_station(
    "vacuum_arc_furnace", [item(NS + "titanium_sponge", 2)], [out(NS + "titanium_ingot")],
    200, 120, 64, "高温")

# ── sintering_furnace 真空烧结炉（2 条）───────────────────────────────────
RECIPES["ndfeb_sinter"] = add_station(
    "sintering_furnace", [item(NS + "ndfeb_green_compact")], [out(NS + "ndfeb_magnet")],
    160, 120, 48, "高温")
# 2026-12-30 配方绕路审计：ndfeb_powder 原为烧结炉无热无氢制粉（合金锭 → 粉），
# 逻辑 = Create 研磨；迁 create:milling（同 mill_special_steel_binder 写法，id 不变）。
CREATE_RECIPES = {
    "ndfeb_powder": {
        "type": "create:milling",
        "ingredients": [{"item": NS + "ndfeb_alloy"}],
        "processing_time": 200,
        "results": [{"id": NS + "ndfeb_powder"}],
    },
}

# ── leaching_vat 选矿浸出槽（12 条）────────────────────────────────────────
# 2026-12-28 O-11：按矿种分 4 类药方（不再统一「水 500 + 方解石」）：
#   acid        硫化矿 / 磷酸盐·萤石 → 硫酸 500 + 水 500
#   acid_conc   氧化矿（钛铁矿 / 锰）→ 硫酸 1000 + 水 500
#   alkali      红土镍 / 黑钨矿 → 氢氧化钠溶液 500 + 水 500
#   wash        重选水洗（锡石 / 硼砂）→ 水 1000（不加热）
LEACH_CLASSES = {
    "acid": (["pyrite", "galena", "molybdenite", "cobalt", "apatite", "fluorite"],
             [("unit_operations:sulfuric_acid", 500), ("minecraft:water", 500)], "加热"),
    "acid_conc": (["ilmenite", "manganese"],
                  [("unit_operations:sulfuric_acid", 1000), ("minecraft:water", 500)], "加热"),
    "alkali": (["nickel", "wolframite"],
               [("unit_operations:sodium_hydroxide_solution", 500), ("minecraft:water", 500)], "加热"),
    "wash": (["cassiterite", "borax"], [("minecraft:water", 1000)], "—"),
}
for _cls, (_ores, _fluids, _heat) in LEACH_CLASSES.items():
    for ore in _ores:
        RECIPES["refine_" + ore] = machine_recipe(
            "leaching_vat",
            items_in=[item(NS + "crushed_" + ore)],
            fluids_in=_fluids,
            items_out=[out(NS + "refined_" + ore)],
            ticks=100, fe=100 * 30, stress=24, heat=_heat)

# ── 2026-12-28 L6：真空电弧炉 +2 / 真空烧结炉 +2（用现有物品/流体）────────
# 真空电弧炉：镍基高温合金 VAR 重熔 + 钨粉真空电弧熔炼
RECIPES["metal_superalloy_ingot"] = add_station(
    "vacuum_arc_furnace",
    [item(NS + "nickel_ingot", 2), item(NS + "chromium_ingot"),
     item("minecraft:iron_ingot"), item(NS + "tungsten_ingot")],
    [out(NS + "nickel_superalloy_ingot", 2)], 160, 120, 64, "高温")
RECIPES["metal_tungsten_ingot_vacuum"] = add_station(
    "vacuum_arc_furnace", [item(NS + "tungsten_powder", 2)],
    [out(NS + "tungsten_ingot")], 160, 120, 64, "高温")
# 真空烧结炉：钼粉烧结 + 石墨电极焙烧
RECIPES["sinter_molybdenum"] = add_station(
    "sintering_furnace", [item(NS + "molybdenum_powder", 2)],
    [out(NS + "molybdenum_ingot")], 160, 120, 48, "高温")
RECIPES["sinter_graphite_electrode"] = add_station(
    "sintering_furnace",
    [item(NS + "graphite_powder", 2), item(NS + "refractory_clay")],
    [out(NS + "graphite_electrode")], 160, 120, 48, "高温")

# ── filter_press 板框压滤机（1 条）────────────────────────────────────────
# 2026-12-28 稀土前端：正式多方块压滤（3×2×3），替代已退役的 Create 机械压机 + 工作盆
# 过渡配方 re_filter_press_basin（create:compacting，已删除）。
RECIPES["re_filter_press"] = machine_recipe(
    "filter_press",
    items_in=[item(NS + "filter_cloth")],
    fluids_in=[("unit_operations:rare_earth_leachate", 1000)],
    items_out=[out(NS + "filter_cake")],
    fluids_out=[("unit_operations:rare_earth_filtrate", 800)],
    ticks=160, fe=4800, stress=32, heat="—")

# ── 6 条中控台合成配方（统一 SCS / PHP / MAM 格局）─────────────────────────
CONSOLE_CRAFTS = {
    "roasting_kiln": ("create:iron_sheet", NS + "refractory_clay"),
    "melting_furnace": ("create:copper_sheet", NS + "v4_crucible"),
    "vacuum_arc_furnace": ("create:iron_sheet", NS + "graphite_electrode"),
    "sintering_furnace": (NS + "acid_resistant_brick", NS + "graphite_electrode"),
    "leaching_vat": ("create:iron_sheet", "minecraft:calcite"),
    # 板框压滤机：A 铁板（辅料）/ M 滤布（中心料 ×2，与节点样件同件）
    "filter_press": ("create:iron_sheet", NS + "filter_cloth"),
}


# L3 启动链剪环（2026-12-28）：选矿浸出槽中控台 P 位改电子管（零研究可得），
# 其余 4 台冶金中控台仍吃 control_pcb。
BOOTSTRAP_ELECTRON_TUBE = {"leaching_vat"}


def console_craft(mid, a_item, m_item):
    p_item = "create:electron_tube" if mid in BOOTSTRAP_ELECTRON_TUBE else NS + "control_pcb"
    return {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": {
            "A": {"item": a_item},
            "C": {"item": "create:copper_sheet"},
            "H": {"item": NS + "v4_cabinet_brick"},
            "M": {"item": m_item},
            "P": {"item": p_item},
            "S": {"item": NS + "v4_screen"},
        },
        "pattern": ["SCS", "PHP", "MAM"],
        "result": {"count": 1, "id": NS + "machine_console_" + mid},
        "show_notification": False,
    }


def write_if_changed(name, doc):
    path = os.path.join(RD, name + ".json")
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
    if cur == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def main():
    out_docs = dict(RECIPES)
    for mid in CONSOLE_CRAFTS:
        # 2026-12-29：中控台配方改由 console_craft_defs 统一维护（可区分图案/特征料）
        out_docs["craft_machine_console_" + mid] = ccd.build_console(mid)
    # 自检：machine 字段必须是 6 台之一
    known = {"roasting_kiln", "melting_furnace", "vacuum_arc_furnace",
             "sintering_furnace", "leaching_vat", "filter_press"}
    for name, doc in RECIPES.items():
        assert doc["machine"] in known, (name, doc["machine"])
        assert doc["type"] == "unit_operations:machine_recipe", name
    # 2026-12-30：36 条 machine_recipe（去重删 melting_furnace 2 条：Mo/W 粉→锭；
    # 绕路审计迁出 ndfeb_powder → create:milling 1 条）
    assert len(RECIPES) == 36, len(RECIPES)
    for name, doc in CREATE_RECIPES.items():
        assert doc["type"] == "create:milling", name
        out_docs[name] = doc
    n = 0
    for name in sorted(out_docs):
        if write_if_changed(name, out_docs[name]):
            n += 1
    print("metallurgy recipes: %d machine_recipe + %d create + %d console crafts; written %d"
          % (len(RECIPES), len(CREATE_RECIPES), len(CONSOLE_CRAFTS), n))


if __name__ == "__main__":
    main()
