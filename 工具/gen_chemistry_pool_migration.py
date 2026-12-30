#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_chemistry_pool_migration.py —— 稀土湿法 / 萃取 + 芯片化工 + 旧酸线迁入化学池（2026-12-28；稀土前端 2026-12-28 重做）。

把 13 条原本靠 create:mixing 的配方原地翻译为 `unit_operations:chemistry_pool`（文件名 / id 不变），
另新增 1 条 chem_pool_2_ethylhexanol（O-06：P507 真实烷基化原料 2-乙基己醇）：
  · 稀土湿法 / 萃取 11 条：re_monazite_caustic / re_monazite_dissolve /
    re_bastnasite_acid / re_extract_load / re_extract_load_phosphor / re_extract_strip /
    re_extract_strip_phosphor / re_purify_filtrate / re_sulfate_purified /
    p507_synthesis / p507_regen；
  · 旧酸线 2 条：chem_hydrofluoric_acid / chem_phosphoric_acid。
2026-12-28 稀土前端按矿种重做：删除 rare_earth_concentrate / rare_earth_slurry 黑盒，
旧 re_leach_concentrate 退役（由 re_bastnasite_roast（焙烧窑）+ re_monazite_dissolve 取代；
re_bastnasite_acid 改吃焙烧氟碳铈矿、re_monazite_caustic 改出稀土氢氧化物碱饼）。

另外删除两份与化学池版重复的旧 Create 搅拌文件（不再产出）：
  · chem_boric_acid.json      —— 由 chem_pool_boric_acid.json 承担；
  · filter_cake_recover.json  —— 由 chem_pool_filter_cake_recover.json 承担；
  · re_leach_concentrate.json —— 稀土精矿浆化黑盒，已退役。

荧光负载段用磷酸 250 mB 与主线烧碱 250 mB 区分输入，避免化学池自动选配方只命中一条。

字段格式照 chem_pool_boric_acid.json：
  type / item_inputs:[{ingredient:{item},count}] / fluid_inputs:[{fluid,amount}] /
  item_outputs:[{id,count,chance}]（chance 显式写，必出 1.0） / fluid_outputs:[{fluid,amount}] /
  processing_time / fe_per_tick:0 / min_rpm:0.0 / stress:0.0 / heat_requirement:"heated"（仅原加热配方）。
缺的列表省略。原 JSON 缺 processing_time 的补 100。

幂等：同内容不重写；重复文件已删则不再报删除。
跑法：python 工具/gen_chemistry_pool_migration.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RD = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")

UO = "unit_operations:"

# 与已有池版重复、本批删除的旧 Create 搅拌文件（不再产出）。
DELETE_FILES = ["chem_boric_acid", "filter_cake_recover", "re_leach_concentrate"]


def item_in(short, count=1):
    return {"ingredient": {"item": short}, "count": count}


def fluid_in(fluid, amount):
    return {"fluid": fluid, "amount": amount}


def item_out(short, count=1, chance=1.0):
    return {"id": short, "count": count, "chance": chance}


def fluid_out(fluid, amount):
    return {"fluid": fluid, "amount": amount}


def pool(item_ins=None, fluid_ins=None, gas_ins=None, item_outs=None, fluid_outs=None,
         time=100, heated=False):
    d = {"type": "unit_operations:chemistry_pool"}
    if item_ins:
        d["item_inputs"] = list(item_ins)
    if fluid_ins:
        d["fluid_inputs"] = list(fluid_ins)
    if gas_ins:
        d["gas_inputs"] = list(gas_ins)
    if item_outs:
        d["item_outputs"] = list(item_outs)
    if fluid_outs:
        d["fluid_outputs"] = list(fluid_outs)
    d["processing_time"] = time
    d["fe_per_tick"] = 0
    d["min_rpm"] = 0.0
    d["stress"] = 0.0
    if heated:
        d["heat_requirement"] = "heated"
    return d


RECIPES = {
    # ── 稀土湿法 / 萃取（11 条）─────────────────────────────────────────
    # 氟碳铈矿（轻稀土氟碳酸盐）酸浸：焙烧矿 + 硫酸 → 稀土浸出液 + 氢氟酸（含氟副产）。
    "re_bastnasite_acid": pool(
        item_ins=[item_in(UO + "roasted_bastnasite", 1)],
        fluid_ins=[fluid_in(UO + "sulfuric_acid", 500)],
        fluid_outs=[fluid_out(UO + "rare_earth_leachate", 1000),
                    fluid_out(UO + "hydrofluoric_acid", 125)],
        time=120, heated=True),
    # 独居石（稀土磷酸盐）NaOH 碱分解：碱饼（稀土氢氧化物）+ 磷酸盐副产。
    "re_monazite_caustic": pool(
        item_ins=[item_in(UO + "crushed_monazite", 1)],
        fluid_ins=[fluid_in(UO + "sodium_hydroxide_solution", 500)],
        item_outs=[item_out(UO + "rare_earth_hydroxide", 1, 1.0),
                   item_out(UO + "phosphate_rock", 1, 0.5)],
        time=120, heated=True),
    # 独居石碱饼硫酸溶解 → 稀土浸出液（与氟碳铈矿线在此汇合）。
    "re_monazite_dissolve": pool(
        item_ins=[item_in(UO + "rare_earth_hydroxide", 1)],
        fluid_ins=[fluid_in(UO + "sulfuric_acid", 500)],
        fluid_outs=[fluid_out(UO + "rare_earth_leachate", 1000)],
        time=120, heated=True),
    "re_extract_load": pool(
        item_ins=[item_in(UO + "rare_earth_sulfate", 1),
                  item_in(UO + "p507_extractant", 1)],
        fluid_ins=[fluid_in(UO + "sodium_hydroxide_solution", 250)],
        item_outs=[item_out(UO + "loaded_extractant", 1, 1.0)],
        time=120),
    "re_extract_load_phosphor": pool(
        item_ins=[item_in(UO + "rare_earth_sulfate", 1),
                  item_in(UO + "p507_extractant", 1)],
        fluid_ins=[fluid_in(UO + "phosphoric_acid", 250)],
        item_outs=[item_out(UO + "loaded_extractant_phosphor", 1, 1.0)],
        time=120),
    "re_extract_strip": pool(
        item_ins=[item_in(UO + "loaded_extractant", 1)],
        fluid_ins=[fluid_in(UO + "sulfuric_acid", 500)],
        item_outs=[item_out(UO + "cerium_oxide", 1, 0.5),
                   item_out(UO + "neodymium_oxide", 1, 0.3),
                   item_out(UO + "lanthanum_oxide", 1, 0.2),
                   item_out(UO + "spent_extractant", 1, 1.0)],
        time=120, heated=True),
    "re_extract_strip_phosphor": pool(
        item_ins=[item_in(UO + "loaded_extractant_phosphor", 1)],
        fluid_ins=[fluid_in(UO + "sulfuric_acid", 500)],
        item_outs=[item_out(UO + "rare_earth_phosphor", 1, 1.0),
                   item_out(UO + "spent_extractant", 1, 1.0)],
        time=120, heated=True),
    "re_purify_filtrate": pool(
        fluid_ins=[fluid_in(UO + "rare_earth_filtrate", 800),
                   fluid_in(UO + "sodium_hydroxide_solution", 500)],
        item_outs=[item_out(UO + "iron_slag", 1, 1.0)],
        fluid_outs=[fluid_out(UO + "rare_earth_purified", 800)],
        time=100, heated=True),
    "re_sulfate_purified": pool(
        fluid_ins=[fluid_in(UO + "rare_earth_purified", 800),
                   fluid_in(UO + "sulfuric_acid", 500)],
        item_outs=[item_out(UO + "rare_earth_sulfate", 1, 1.0)],
        time=100, heated=True),
    # 2026-12-28 O-06：真实烷基化用 2-乙基己醇（原用 2 乙醇代用）；苯保留作稀释剂（近似磺化煤油）。
    "p507_synthesis": pool(
        item_ins=[item_in(UO + "phosphorus_trichloride", 1),
                  item_in(UO + "2_ethylhexanol", 2),
                  item_in(UO + "benzene", 1)],
        item_outs=[item_out(UO + "p507_extractant", 1, 1.0)],
        time=120, heated=True),
    "p507_regen": pool(
        item_ins=[item_in(UO + "spent_extractant", 1)],
        fluid_ins=[fluid_in(UO + "sodium_hydroxide_solution", 250)],
        item_outs=[item_out(UO + "p507_extractant", 1, 1.0)],
        time=100, heated=True),
    # ── 2026-12-28 O-06：2-乙基己醇（P507 烷基化原料；乙醇 + 甲醛 + 氢气近似合成）──
    "chem_pool_2_ethylhexanol": pool(
        item_ins=[item_in(UO + "ethanol", 2),
                  item_in(UO + "formaldehyde", 1)],
        gas_ins=[fluid_in(UO + "hydrogen", 1000)],
        item_outs=[item_out(UO + "2_ethylhexanol", 1, 1.0)],
        fluid_outs=[fluid_out("minecraft:water", 500)],
        time=120, heated=True),
    # ── 旧酸线（2 条）───────────────────────────────────────────────────
    "chem_hydrofluoric_acid": pool(
        item_ins=[item_in(UO + "fluorite_dust", 2)],
        fluid_ins=[fluid_in(UO + "sulfuric_acid", 500)],
        fluid_outs=[fluid_out(UO + "hydrofluoric_acid", 1000)],
        item_outs=[item_out(UO + "gypsum", 1, 1.0)],
        time=100, heated=True),
    "chem_phosphoric_acid": pool(
        item_ins=[item_in(UO + "phosphate_rock", 2)],
        fluid_ins=[fluid_in(UO + "sulfuric_acid", 500)],
        fluid_outs=[fluid_out(UO + "phosphoric_acid", 1000)],
        item_outs=[item_out(UO + "gypsum", 1, 1.0)],
        time=100, heated=True),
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
    assert len(RECIPES) == 14, len(RECIPES)
    n = 0
    for name in sorted(RECIPES):
        if write_if_changed(name, RECIPES[name]):
            n += 1
    removed = []
    for name in DELETE_FILES:
        path = os.path.join(RD, name + ".json")
        if os.path.isfile(path):
            os.remove(path)
            removed.append(name + ".json")
    print("chemistry_pool migration: %d recipes; written %d; removed %d%s"
          % (len(RECIPES), n, len(removed),
             (" (" + ", ".join(removed) + ")") if removed else ""))


if __name__ == "__main__":
    main()
