#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_battery_recipes.py —— 储能电池七档 Wave 2 配方生成器（2026-12-29）。

数据真值：预览/储能电池-20261229/index.html §4.3 完整配方表（数值以该表为准）
          + 设计.md §3.3。

产出 31 条（Wave 2：30 + 1 条可选 `chem_co2_calcite`）：
  · T0（P0 放行 2）：chem_manganese_dioxide, craft_dry_battery（结果组件 battery_charge=24000）
  · T1 lead_acid_storage：chem_lead_oxide, mix_lead_acid_battery
  · T2 sodium_ion_storage：chem_sodium_carbonate, sinter_sodium_cathode, sinter_hard_carbon,
        chem_dmc, chem_sodium_electrolyte, craft_sodium_ion_battery
  · T3 lfp_blade_storage：ore_spodumene_crush, spodumene_wash, roast_spodumene,
        chem_lithium_sulfate, chem_lithium_carbonate, electro_aluminum, press_aluminum_foil,
        chem_lithium_electrolyte, chem_iron_phosphate, sinter_lfp_cathode,
        craft_lfp_blade_battery
  · T4 ncm_4680_storage：chem_lithium_hydroxide, chem_ncm_precursor, sinter_ncm_cathode,
        sinter_sic_anode, craft_ncm_4680_battery
  · T5 solid_state_storage：chem_latp, craft_solid_state_battery
  · T6 supercapacitor_storage：chem_activated_carbon, craft_supercapacitor
  · 可选：chem_co2_calcite（方解石 + 硫酸 → 石膏 + 二氧化碳）

幂等：同内容不重写。跑法：python 工具/gen_battery_recipes.py
"""
import json
import os
import sys
import zipfile

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
ASSETS_ITEM = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations",
                           "models", "item")

UO = "unit_operations:"
MC = "minecraft:"


def item(rid, count=1):
    return {"item": rid, "count": count} if count != 1 else {"item": rid}


def out(rid, count=1, chance=None):
    d = {"id": rid}
    if count != 1:
        d["count"] = count
    if chance is not None:
        d["chance"] = chance
    return d


def chem(items_in=(), fluids_in=(), gases_in=(), items_out=(), fluids_out=(), gases_out=(),
         ticks=100, fept=0, heat=None, rpm=0.0, stress=0.0):
    doc = {"type": "unit_operations:chemistry_pool"}
    if items_in:
        doc["item_inputs"] = [{"ingredient": {"item": i}, "count": c} for i, c in items_in]
    if fluids_in:
        doc["fluid_inputs"] = [{"fluid": f, "amount": a} for f, a in fluids_in]
    if gases_in:
        doc["gas_inputs"] = [{"fluid": g, "amount": a} for g, a in gases_in]
    if items_out:
        doc["item_outputs"] = [{"id": i, "count": c, "chance": 1.0} for i, c in items_out]
    if fluids_out:
        doc["fluid_outputs"] = [{"fluid": f, "amount": a} for f, a in fluids_out]
    if gases_out:
        doc["gas_outputs"] = [{"fluid": g, "amount": a} for g, a in gases_out]
    doc["processing_time"] = ticks
    doc["fe_per_tick"] = fept
    doc["min_rpm"] = rpm
    doc["stress"] = stress
    if heat:
        doc["heat_requirement"] = heat
    return doc


def machine(machine_id, items_in=(), fluids_in=(), gases_in=(), items_out=(), fluids_out=(),
            gases_out=(), ticks=100, fe=4000, stress=32, heat="—"):
    inputs = {}
    if items_in:
        inputs["items"] = [item(i, c) for i, c in items_in]
    if fluids_in:
        inputs["fluids"] = [{"fluid": f, "amount": a} for f, a in fluids_in]
    if gases_in:
        inputs["gases"] = [{"gas": g, "amount": a} for g, a in gases_in]
    outputs = {}
    if items_out:
        outputs["items"] = [out(i, c) for i, c in items_out]
    if fluids_out:
        outputs["fluids"] = [{"fluid": f, "amount": a} for f, a in fluids_out]
    if gases_out:
        outputs["gases"] = [{"gas": g, "amount": a} for g, a in gases_out]
    return {"type": "unit_operations:machine_recipe", "machine": machine_id,
            "inputs": inputs, "outputs": outputs,
            "ticks": ticks, "fe": fe, "stress": stress, "heat": heat}


def mech_craft(pattern, key, result_id, count=1, components=None):
    res = {"count": count, "id": result_id}
    if components:
        res["components"] = components
    return {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": {k: {"item": v} for k, v in sorted(key.items())},
        "pattern": pattern,
        "result": res,
        "show_notification": False,
    }


def mixing(items_in, fluids_in, results, ticks):
    ing = [{"item": i} for i in items_in]
    for f, a in fluids_in:
        ing.append({"type": "neoforge:single", "amount": a, "fluid": f})
    return {"type": "create:mixing", "ingredients": ing,
            "results": [out(i, c) for i, c in results], "processing_time": ticks}


def crushing(ingredient_item, results, ticks=None):
    d = {"type": "create:crushing", "ingredients": [{"item": ingredient_item}]}
    if ticks is not None:
        d["processing_time"] = ticks
    d["results"] = [out(i, c) for i, c in results]
    return d


def splashing(ingredient_item, results):
    return {"type": "create:splashing", "ingredients": [{"item": ingredient_item}],
            "results": [out(i, c) for i, c in results]}


def pressing(ingredient_item, results, ticks=None):
    # create:pressing 不接受 processing_time 字段（写了会配方加载报错）
    d = {"type": "create:pressing", "ingredients": [{"item": ingredient_item}]}
    d["results"] = [out(i, c) for i, c in results]
    return d


RECIPES = {}

# ── T0 · 锌锰干电池组（零研究放行 2 条）────────────────────────────────────
RECIPES["chem_manganese_dioxide"] = chem(
    items_in=[(UO + "manganese_ingot", 1)], gases_in=[(UO + "oxygen", 1000)],
    items_out=[(UO + "manganese_dioxide", 1)], ticks=100, fept=32, heat="heated")
# 2026-12-29 终稿：干电池改为普通物品（不再是电池方块 / 不带 battery_charge 组件），
# craft_dry_battery 保留为 P0 放行配方，产出普通物品 dry_battery（低级原料）。
RECIPES["craft_dry_battery"] = mech_craft(
    ["ZMMZ", "ZBGZ", "BSGM", "M   "],
    {"Z": "create:zinc_ingot", "M": UO + "manganese_dioxide",
     "G": UO + "graphite_powder", "S": UO + "salt", "B": UO + "borosilicate_glass"},
    UO + "dry_battery")

# ── 干电池（普通物品）作为低阶原料的实用配方（P0 放行）──────────────────────
# 1) 电池式指针仪表（干电池供电）→ 复用既有 v5k_gauge（原黄铜仪表为另一条配方）
RECIPES["craft_battery_gauge"] = mech_craft(
    ["IGI", "IDI", " R "],
    {"I": "create:iron_sheet", "G": MC + "glass", "D": UO + "dry_battery",
     "R": MC + "redstone"},
    UO + "v5k_gauge", count=2)
# 2) 干电池应急提灯 → 原版 lantern（早期照明：电池 + 铁片 + 玻璃）
RECIPES["craft_battery_lantern"] = mech_craft(
    [" I ", "IDI", " G "],
    {"I": "create:iron_sheet", "D": UO + "dry_battery", "G": MC + "glass"},
    MC + "lantern", count=2)

# ── T1 · 铅酸蓄电池（lead_acid_storage）────────────────────────────────────
RECIPES["chem_lead_oxide"] = chem(
    items_in=[(UO + "lead_ingot", 1)], gases_in=[(UO + "oxygen", 500)],
    items_out=[(UO + "lead_oxide", 2)], ticks=80, fept=24, heat="heated")
RECIPES["mix_lead_acid_battery"] = mixing(
    [UO + "lead_ingot"] * 1 + [UO + "lead_oxide"] * 2 + [UO + "borosilicate_glass"] * 1
    + [UO + "basalt_fiber"] * 1,
    [(UO + "sulfuric_acid", 500)],
    [(UO + "lead_acid_battery", 1)], 100)

# ── T2 · 钠离子电池（sodium_ion_storage）───────────────────────────────────
RECIPES["chem_sodium_carbonate"] = chem(
    fluids_in=[(UO + "sodium_hydroxide_solution", 1000)],
    gases_in=[(UO + "carbon_dioxide", 1000)],
    items_out=[(UO + "sodium_carbonate", 2)], ticks=80, fept=16, heat="heated")
RECIPES["sinter_sodium_cathode"] = machine(
    "sintering_furnace",
    items_in=[(UO + "sodium_carbonate", 1), (UO + "nickel_ingot", 1),
              (UO + "manganese_ingot", 1), (MC + "iron_ingot", 1)],
    items_out=[(UO + "sodium_cathode", 4)], ticks=160, fe=16000, stress=32, heat="高温")
RECIPES["chem_dmc"] = chem(
    items_in=[(UO + "methanol", 2)],
    gases_in=[(UO + "carbon_monoxide", 1000), (UO + "oxygen", 500)],
    fluids_out=[(UO + "dimethyl_carbonate", 1000)],
    ticks=120, fept=32, heat="heated")
# 2026-12-29 终稿：通用电解液（一条）：DMC 1000 + 三氯化磷×2 + 氢氟酸 4000 + 氯气 2000 + 碳酸钠×1
#   → 电解液 1000 mB + 副产 HCl 2000 mB；取代旧钠/锂双电解液。
RECIPES["chem_battery_electrolyte"] = chem(
    items_in=[(UO + "sodium_carbonate", 1), (UO + "phosphorus_trichloride", 2)],
    fluids_in=[(UO + "hydrofluoric_acid", 4000), (UO + "dimethyl_carbonate", 1000)],
    gases_in=[(UO + "chlorine", 2000)],
    fluids_out=[(UO + "battery_electrolyte", 1000)],
    gases_out=[(UO + "hydrogen_chloride", 2000)],
    ticks=200, fept=48, heat="heated")
RECIPES["sinter_hard_carbon"] = machine(
    "sintering_furnace",
    items_in=[(UO + "coal_tar_pitch", 1)],
    items_out=[(UO + "hard_carbon", 2)], ticks=120, fe=12000, stress=24, heat="高温")
RECIPES["cell_sodium_ion"] = mixing(
    [UO + "sodium_cathode"] * 2 + [UO + "hard_carbon"] * 2
    + [UO + "salt"] * 1 + ["create:copper_sheet"] * 1,
    [(MC + "water", 1000)],
    [(UO + "sodium_ion_cell", 2)], 160)
RECIPES["craft_sodium_ion_battery"] = mech_craft(
    ["ACA", "CBC", "CP "],
    {"A": MC + "iron_ingot", "C": UO + "sodium_ion_cell",
     "B": UO + "control_pcb", "P": "create:copper_sheet"},
    UO + "sodium_ion_battery")

# ── T3 · 磷酸铁锂刀片电池（lfp_blade_storage）───────────────────────────────
RECIPES["ore_spodumene_crush"] = crushing(
    UO + "spodumene", [(UO + "crushed_spodumene", 2)], ticks=240)
RECIPES["spodumene_wash"] = splashing(
    UO + "crushed_spodumene", [(UO + "refined_spodumene", 1)])
RECIPES["roast_spodumene"] = machine(
    "roasting_kiln",
    items_in=[(UO + "refined_spodumene", 1)],
    fluids_in=[(UO + "sulfuric_acid", 500)],
    items_out=[(UO + "roasted_spodumene", 1)],
    ticks=120, fe=4800, stress=32, heat="高温")
RECIPES["chem_lithium_sulfate"] = chem(
    items_in=[(UO + "roasted_spodumene", 1)],
    fluids_in=[(MC + "water", 1000)],
    fluids_out=[(UO + "lithium_sulfate_solution", 1000)],
    ticks=100, fept=16, heat="heated")
RECIPES["chem_lithium_carbonate"] = chem(
    items_in=[(UO + "sodium_carbonate", 1)],
    fluids_in=[(UO + "lithium_sulfate_solution", 1000)],
    items_out=[(UO + "lithium_carbonate", 1)],
    ticks=120, fept=32, heat="heated")
RECIPES["electro_aluminum"] = {
    "type": "unit_operations:electrolysis_refining",
    "heat_requirement": "superheated",
    "anode": {"item": UO + "alumina"},
    "anode_count": 1,
    "cathode": {"tag": "unit_operations:cathode"},
    "electrolyte": {"fluid": UO + "molten_salt"},
    "electrolyte_amount": 25,
    "products": {
        "deposit": {"id": UO + "aluminum_ingot", "count": 2},
        "spent_anode": {"id": UO + "leach_residue", "count": 1},
        "anode_slime": {"id": UO + "leach_residue", "count": 1},
    },
    "processing_time": 100,
    "fe_per_tick": 64,
}
RECIPES["press_aluminum_foil"] = pressing(
    UO + "aluminum_ingot", [(UO + "aluminum_foil", 2)], ticks=50)
RECIPES["chem_iron_phosphate"] = chem(
    items_in=[(MC + "iron_ingot", 1)],
    fluids_in=[(UO + "phosphoric_acid", 1000)],
    gases_in=[(UO + "oxygen", 500)],
    items_out=[(UO + "iron_phosphate", 1)],
    ticks=100, fept=32, heat="heated")
RECIPES["sinter_lfp_cathode"] = machine(
    "sintering_furnace",
    items_in=[(UO + "iron_phosphate", 2), (UO + "lithium_carbonate", 1)],
    items_out=[(UO + "lfp_cathode", 2)],
    gases_out=[(UO + "carbon_dioxide", 500)],
    ticks=240, fe=28800, stress=64, heat="高温")
RECIPES["cell_lfp_blade"] = mixing(
    [UO + "lfp_cathode"] * 2 + [UO + "graphite_powder"] * 2
    + [UO + "aluminum_foil"] * 1 + [UO + "basalt_fiber"] * 1,
    [(UO + "battery_electrolyte", 1000)],
    [(UO + "lfp_blade_cell", 2)], 320)
RECIPES["craft_lfp_blade_battery"] = mech_craft(
    ["ACA", "CBC", "CP "],
    {"A": UO + "aluminum_ingot", "C": UO + "lfp_blade_cell",
     "B": UO + "control_pcb", "P": "create:copper_sheet"},
    UO + "lfp_blade_battery")

# ── T4 · 三元大圆柱 4680（ncm_4680_storage）────────────────────────────────
RECIPES["chem_lithium_hydroxide"] = chem(
    items_in=[(UO + "lithium_carbonate", 1)],
    fluids_in=[(MC + "water", 1000)],
    items_out=[(UO + "lithium_hydroxide", 2)],
    gases_out=[(UO + "carbon_dioxide", 500)],
    ticks=120, fept=32, heat="heated")
RECIPES["chem_ncm_precursor"] = chem(
    items_in=[(UO + "nickel_ingot", 10), (UO + "cobalt_ingot", 2), (UO + "manganese_ingot", 1)],
    fluids_in=[(UO + "sulfuric_acid", 4000), (UO + "sodium_hydroxide_solution", 4000)],
    items_out=[(UO + "ncm_precursor", 10)],
    gases_out=[(UO + "hydrogen", 2000)],
    ticks=260, fept=48, heat="heated")
RECIPES["sinter_ncm_cathode"] = machine(
    "sintering_furnace",
    items_in=[(UO + "ncm_precursor", 2), (UO + "lithium_hydroxide", 2)],
    gases_in=[(UO + "oxygen", 1000)],
    items_out=[(UO + "ncm_cathode", 2)],
    ticks=300, fe=40000, stress=80, heat="高温")
RECIPES["sinter_sic_anode"] = machine(
    "sintering_furnace",
    items_in=[(UO + "silicon_ingot", 1), (UO + "graphite_powder", 2),
              (UO + "coal_tar_pitch", 1)],
    items_out=[(UO + "silicon_carbon_anode", 2)],
    ticks=240, fe=32000, stress=64, heat="高温")
# T5 三元锂电池加厚：电芯×6 + 铝锭×3 + 铜板×2 + control_pcb×1 + 玄武岩纤维×1（4×4 机械合成）
RECIPES["cell_ncm_4680"] = mixing(
    [UO + "ncm_cathode"] * 2 + [UO + "silicon_carbon_anode"] * 2
    + [UO + "aluminum_foil"] * 1 + ["create:copper_sheet"] * 1
    + [UO + "basalt_fiber"] * 1,
    [(UO + "battery_electrolyte", 1000)],
    [(UO + "ncm_4680_cell", 2)], 360)
RECIPES["craft_ncm_4680_battery"] = mech_craft(
    ["CACAC", "ACBCA", "CPRPC", "ASCSA", " KPK "],
    {"A": UO + "aluminum_ingot", "C": UO + "ncm_4680_cell",
     "B": UO + "control_pcb", "P": "create:copper_sheet",
     "R": UO + "basalt_fiber", "S": UO + "special_steel_ingot",
     "K": UO + "carbon_carbon"},
    UO + "ncm_4680_battery")

# ── T5 · 固态电池（solid_state_storage）────────────────────────────────────
RECIPES["chem_latp"] = chem(
    items_in=[(UO + "lithium_carbonate", 2), (UO + "alumina", 1), (UO + "titanium_dioxide", 2)],
    fluids_in=[(UO + "phosphoric_acid", 1000)],
    items_out=[(UO + "latp_electrolyte", 2)],
    ticks=240, fept=64, heat="superheated")
# T6 固态电池加厚：固态电芯×8 + 铝锭×4 + 铜板×2 + control_pcb×2 + 特种钢锭×2（5×5 机械合成）
RECIPES["cell_solid_state"] = mixing(
    [UO + "latp_electrolyte"] * 2 + [UO + "ncm_cathode"] * 2
    + [UO + "silicon_carbon_anode"] * 2 + [UO + "aluminum_foil"] * 1
    + ["create:copper_sheet"] * 1,
    [],
    [(UO + "solid_state_cell", 2)], 400)
RECIPES["craft_solid_state_battery"] = mech_craft(
    ["CACAC", "ACBCA", "CPKPC", "SCKCS", " B P "],
    {"A": UO + "aluminum_ingot", "C": UO + "solid_state_cell",
     "B": UO + "control_pcb", "P": "create:copper_sheet",
     "S": UO + "special_steel_ingot", "K": UO + "carbon_carbon"},
    UO + "solid_state_battery")

# ── T6 · 超级电容（supercapacitor_storage）─────────────────────────────────
RECIPES["chem_activated_carbon"] = chem(
    items_in=[(UO + "carbon_carbon", 2)],
    gases_in=[(UO + "steam", 1500)],
    items_out=[(UO + "activated_carbon", 2)],
    ticks=160, fept=64, heat="superheated")
# T8 超级电容器加厚：超容电芯×8 + 特种钢锭×4 + 铜板×4 + control_pcb×2（4×5 机械合成）
RECIPES["cell_supercap"] = mixing(
    [UO + "activated_carbon"] * 2 + [UO + "aluminum_foil"] * 2
    + [UO + "carbon_carbon"] * 2 + ["create:copper_sheet"] * 1,
    [(UO + "battery_electrolyte", 1000)],
    [(UO + "supercap_cell", 2)], 300)
RECIPES["craft_supercapacitor"] = mech_craft(
    ["CSCSC", "SPCPS", "CBPBC", "CSKSC", "C P C"],
    {"S": UO + "special_steel_ingot", "C": UO + "supercap_cell",
     "P": "create:copper_sheet", "B": UO + "control_pcb",
     "K": UO + "carbon_carbon"},
    UO + "supercapacitor")

# ── T1 镍氢电池（nimh_storage）─────────────────────────────────────────────
RECIPES["chem_hydrogen_storage_alloy"] = chem(
    items_in=[(UO + "nickel_ingot", 2), (UO + "manganese_ingot", 2),
              (MC + "iron_ingot", 1)],
    items_out=[(UO + "hydrogen_storage_alloy", 4)],
    ticks=100, fept=24, heat="heated")
RECIPES["mix_nimh_battery"] = mixing(
    [UO + "nickel_ingot"] * 1 + [UO + "hydrogen_storage_alloy"] * 3
    + [UO + "basalt_fiber"] * 1 + [UO + "borosilicate_glass"] * 1,
    [(MC + "water", 1000)],
    [(UO + "nimh_battery", 1)], 100)

# ── T3 钴酸锂电池（lco_storage）────────────────────────────────────────────
RECIPES["chem_lco_cathode"] = chem(
    items_in=[(UO + "lithium_carbonate", 1), (UO + "cobalt_ingot", 1)],
    gases_in=[(UO + "oxygen", 1000)],
    items_out=[(UO + "lco_cathode", 2)],
    ticks=120, fept=32, heat="heated")
# 电芯装配线 (battery_cell_line) 仍留待 Wave 3；先以 Create 搅拌产出电芯，保持可达性 0 阻塞
RECIPES["cell_lco_18650"] = mixing(
    [UO + "lco_cathode"] * 2 + [UO + "graphite_powder"] * 2
    + [UO + "aluminum_foil"] * 1 + ["create:copper_sheet"] * 1
    + [UO + "basalt_fiber"] * 1,
    [(UO + "battery_electrolyte", 1000)],
    [(UO + "lco_18650_cell", 2)], 260)
RECIPES["craft_lco_18650_battery"] = mech_craft(
    ["ACA", "CBC", "CP "],
    {"A": UO + "aluminum_ingot", "C": UO + "lco_18650_cell",
     "B": UO + "control_pcb", "P": "create:copper_sheet"},
    UO + "lco_18650_battery")

# ── T7 锂硫电池（li_s_storage）─────────────────────────────────────────────
RECIPES["chem_sulfur_carbon_cathode"] = chem(
    items_in=[(UO + "sulfur_dust", 2), (UO + "carbon_carbon", 1)],
    items_out=[(UO + "sulfur_carbon_cathode", 2)],
    ticks=160, fept=40, heat="heated")
RECIPES["chem_lithium_foil"] = chem(
    items_in=[(UO + "lithium_carbonate", 2)],
    gases_in=[(UO + "hydrogen", 1500)],
    items_out=[(UO + "lithium_foil", 2)],
    ticks=200, fept=64, heat="superheated")
RECIPES["cell_li_s"] = mixing(
    [UO + "sulfur_carbon_cathode"] * 3 + [UO + "lithium_foil"] * 3
    + [UO + "aluminum_foil"] * 2 + [UO + "carbon_carbon"] * 2,
    [(UO + "battery_electrolyte", 1500)],
    [(UO + "li_s_cell", 2)], 480)
# T7 锂硫电池加厚：锂硫电芯×8 + 铝锭×4 + 铜板×2 + control_pcb×2 + 碳-碳复合材料×4 + 特种钢锭×2（5×5 机械合成）
RECIPES["craft_li_s_battery"] = mech_craft(
    ["CSCSC", "SCBCS", "KPKPK", "CSBKC", "C A C"],
    {"A": UO + "aluminum_ingot", "C": UO + "li_s_cell",
     "B": UO + "control_pcb", "P": "create:copper_sheet",
     "K": UO + "carbon_carbon", "S": UO + "special_steel_ingot"},
    UO + "li_s_battery")

# ── 可选补充配方：CO₂ 来源（方解石 + 硫酸 → 石膏 + CO₂）─────────────────────
RECIPES["chem_co2_calcite"] = chem(
    items_in=[(MC + "calcite", 1)],
    fluids_in=[(UO + "sulfuric_acid", 500)],
    items_out=[(UO + "gypsum", 1)],
    gases_out=[(UO + "carbon_dioxide", 1000)],
    ticks=100, fept=0)

def write_if_changed(name, doc):
    path = os.path.join(RECIPE_DIR, name + ".json")
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
    if cur == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def validate():
    assert len(RECIPES) == 46, len(RECIPES)  # 31 Wave2 - 2 钠/锂电解液 + chem_battery_electrolyte + 9 新3档 + 2 干电池实用
    uo_items = {fn[:-5] for fn in os.listdir(ASSETS_ITEM) if fn.endswith(".json")}
    mf = open(os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                           "fluid", "ModFluids.java"), encoding="utf-8").read()
    import re
    uo_fluids = set(re.findall(r'FLUID_TYPES\.register\("([a-z0-9_]+)"', mf))
    gs = open(os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                           "gas", "thermo", "GasSpeciesRegistry.java"), encoding="utf-8").read()
    uo_gases = set(re.findall(r'new GasSpecies\(\s*"unit_operations:([a-z0-9_]+)"', gs))
    gas_fluids = {"oxygen", "carbon_dioxide", "carbon_monoxide", "chlorine", "hydrogen",
                  "steam", "hydrogen_chloride"}

    def chk(kind, rid, where):
        if not isinstance(rid, str) or not rid.startswith(UO):
            return
        p = rid[len(UO):]
        if kind == "item" and p not in uo_items:
            raise AssertionError("%s 引用未注册物品 %s" % (where, rid))
        if kind == "fluid" and p not in uo_fluids:
            raise AssertionError("%s 引用未注册流体 %s" % (where, rid))
        if kind == "gas" and p not in gas_fluids:
            raise AssertionError("%s 引用未注册气体 %s" % (where, rid))

    # 物品 / 方块 / 流体 / 气体引用存在性 + 槽位上限
    for rid, doc in RECIPES.items():
        t = doc["type"]
        if t == "unit_operations:chemistry_pool":
            assert len(doc.get("fluid_inputs", [])) <= 2, rid
            assert len(doc.get("gas_inputs", [])) <= 2, rid
            for x in doc.get("item_inputs", []):
                chk("item", x["ingredient"]["item"], rid)
            for x in doc.get("fluid_inputs", []) + doc.get("fluid_outputs", []):
                chk("fluid", x["fluid"], rid)
            # 🔴 化学池的 gas_inputs 键名是 "fluid"；这里也接受 "gas" 防御
            for x in doc.get("gas_inputs", []) + doc.get("gas_outputs", []):
                chk("gas", x.get("fluid") or x.get("gas"), rid)
            for x in doc.get("item_outputs", []):
                chk("item", x["id"], rid)
        elif t == "unit_operations:machine_recipe":
            ins = doc.get("inputs", {})
            outs = doc.get("outputs", {})
            assert len(ins.get("items", [])) <= 4, rid
            assert len(ins.get("fluids", [])) <= 2, rid
            assert len(ins.get("gases", [])) <= 2, rid
            for x in ins.get("items", []) + outs.get("items", []):
                chk("item", x.get("item") or x.get("id"), rid)
            for x in ins.get("fluids", []) + outs.get("fluids", []):
                chk("fluid", x["fluid"], rid)
            for x in ins.get("gases", []) + outs.get("gases", []):
                chk("gas", x["gas"], rid)
            assert doc["machine"] in ("sintering_furnace", "roasting_kiln", "battery_cell_line"), (rid, doc["machine"])
        elif t == "unit_operations:electrolysis_refining":
            chk("item", doc["anode"]["item"], rid)
            chk("fluid", doc["electrolyte"]["fluid"], rid)
            for k in ("deposit", "spent_anode", "anode_slime"):
                chk("item", doc["products"][k]["id"], rid)
        elif t.startswith("create:"):
            for ing in doc.get("ingredients", []):
                chk("item", ing.get("item"), rid)
                chk("fluid", ing.get("fluid"), rid)
            for r in doc.get("results", []):
                chk("item", r["id"], rid)
            if t == "create:mechanical_crafting":
                flat = "".join(doc["pattern"])
                keys = set(doc["key"])
                assert set(flat.replace(" ", "")) == keys, (rid, set(flat), keys)
                assert len(doc["pattern"]) <= 5 and max(len(r) for r in doc["pattern"]) <= 5, rid
                for v in doc["key"].values():
                    chk("item", v["item"], rid)
                chk("item", doc["result"]["id"], rid)
            if t == "create:mixing":
                # BasinRecipe 上限：物品输入 ≤ 64 / 流体输入 ≤ 2（物品与流体分开计数；
                # 盆物品格 9 格只影响同场投料摆放，配方校验按 BasinRecipe 上限）。
                item_ings = [g for g in doc["ingredients"] if "item" in g]
                fluid_ings = [g for g in doc["ingredients"] if "fluid" in g]
                assert len(item_ings) <= 64 and len(fluid_ings) <= 2, rid
    # 2026-12-29 终稿：干电池是普通物品，craft_dry_battery 不带 battery_charge 组件；
    # 9 档电池的合成/机械合成结果也都不带组件（空电产出 0 FE）。
    r = RECIPES["craft_dry_battery"]["result"]
    assert "components" not in r
    assert r["id"] == UO + "dry_battery"
    for bid in ("lead_acid_battery", "nimh_battery", "sodium_ion_battery", "lco_18650_battery",
                "lfp_blade_battery", "ncm_4680_battery", "solid_state_battery",
                "li_s_battery", "supercapacitor"):
        for rid, doc in RECIPES.items():
            if doc.get("type") == "create:mechanical_crafting" and doc["result"]["id"] == UO + bid:
                assert "components" not in doc["result"], rid


def main():
    validate()
    written = 0
    for name in sorted(RECIPES):
        if write_if_changed(name, RECIPES[name]):
            written += 1
    print("battery recipes (Wave 2+): %d files; wrote %d"
          % (len(RECIPES), written))


if __name__ == "__main__":
    main()
