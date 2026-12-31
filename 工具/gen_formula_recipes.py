#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_formula_recipes.py —— 11 条药剂 / 药用中间体化学池配方（form_*，task-120）唯一生成器（2026-12-31）。

只写以下 11 个文件（不清理、不触碰其它任何配方/资源；幂等：同内容不重写）：
  data/unit_operations/recipe/
    form_oxygen_carrier.json    氧合载体液
    form_thermal_serum.json     耐热血清
    form_neuro_stimulant.json   神经兴奋剂
    form_broad_antidote.json    广谱解毒剂
    form_analgesic.json         止痛药
    form_hemostatic_gel.json    止血凝胶
    form_antivenom.json         抗蛇毒血清
    form_antibiotic.json        抗生素
    form_epinephrine.json       肾上腺素
    form_salicylic_acid.json    水杨酸（中间体）
    form_sodium_alginate.json   海藻酸钠（中间体）

口径（照现有 75 条 unit_operations:chemistry_pool 先例，如 chem_sodium_carbonate / chem_activated_carbon）：
  · 字段顺序 type / item_inputs / fluid_inputs / gas_inputs / item_outputs / processing_time /
    fe_per_tick / stress / [heat_requirement]；无热配方省略 heat_requirement（同 chem_co2_calcite）。
  · item_inputs = [{"ingredient":{"item":…},"count":…}]；fluid_inputs / gas_inputs 的键名均为
    {"fluid":…,"amount":…}（化学池 gas_inputs 的键名就是 fluid，沿用现有先例）。
  · item_outputs = [{"id":…,"count":…,"chance":1.0}]。
  · 物质 id 全部为实盘既有 id：minecraft:water / unit_operations:oxygen（气体）/ unit_operations:carbon_dioxide（气体）/
    unit_operations:sodium_hydroxide_solution（流体）/ unit_operations:phenol / unit_operations:ethanol /
    unit_operations:caffeine_extract / minecraft:sugar / minecraft:glass_bottle / minecraft:magma_cream /
    minecraft:charcoal / minecraft:spider_eye / minecraft:cocoa_beans / minecraft:dried_kelp。
  · 全部 FE 驱动（2026-12-31 起化学池不再有 min_rpm 字段）；stress 取方案“SU”数值（16/24）。

跑法：python 工具/gen_formula_recipes.py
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

EXPECTED_IDS = [
    "form_oxygen_carrier", "form_thermal_serum", "form_neuro_stimulant", "form_broad_antidote",
    "form_analgesic", "form_hemostatic_gel", "form_antivenom", "form_antibiotic", "form_epinephrine",
    "form_salicylic_acid", "form_sodium_alginate",
]


def chem(item_inputs, fluid_inputs, gas_inputs, out_id, out_count, ticks, fept, stress, heat=None):
    doc = {"type": "unit_operations:chemistry_pool"}
    if item_inputs:
        doc["item_inputs"] = [{"ingredient": {"item": iid}, "count": cnt} for iid, cnt in item_inputs]
    if fluid_inputs:
        doc["fluid_inputs"] = [{"fluid": fid, "amount": amt} for fid, amt in fluid_inputs]
    if gas_inputs:
        doc["gas_inputs"] = [{"fluid": gid, "amount": amt} for gid, amt in gas_inputs]
    doc["item_outputs"] = [{"id": UO + out_id, "count": out_count, "chance": 1.0}]
    doc["processing_time"] = ticks
    doc["fe_per_tick"] = fept
    doc["stress"] = float(stress)
    if heat:
        doc["heat_requirement"] = heat
    return doc


RECIPES = {
    # 水 1000 + 糖×1 + 氧气 1000 + 玻璃瓶×1 → 氧合载体液×1；120 刻 · 32 FE/t · 16 SU；无热
    "form_oxygen_carrier": chem(
        [("minecraft:sugar", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 1000)], [(UO + "oxygen", 1000)],
        "oxygen_carrier", 1, 120, 32, 16),
    # 水 1000 + 岩浆膏×1 + 糖×1 + 玻璃瓶×1 → 耐热血清×1；160 刻 · 48 FE/t · 24 SU · 加热
    "form_thermal_serum": chem(
        [("minecraft:magma_cream", 1), ("minecraft:sugar", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 1000)], [],
        "thermal_serum", 1, 160, 48, 24, heat="heated"),
    # 水 500 + 咖啡因浸膏×1 + 糖×1 + 玻璃瓶×1 → 神经兴奋剂×1；120 刻 · 40 FE/t · 16 SU · 加热
    "form_neuro_stimulant": chem(
        [(UO + "caffeine_extract", 1), ("minecraft:sugar", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 500)], [],
        "neuro_stimulant", 1, 120, 40, 16, heat="heated"),
    # 水 1000 + 木炭×1 + 糖×1 + 玻璃瓶×1 → 广谱解毒剂×1；160 刻 · 40 FE/t · 16 SU；无热
    "form_broad_antidote": chem(
        [("minecraft:charcoal", 1), ("minecraft:sugar", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 1000)], [],
        "broad_antidote", 1, 160, 40, 16),
    # 水 500 + 水杨酸×1 + 乙醇×1 + 玻璃瓶×1 → 止痛药×1；140 刻 · 36 FE/t · 16 SU · 加热
    "form_analgesic": chem(
        [(UO + "salicylic_acid", 1), (UO + "ethanol", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 500)], [],
        "analgesic", 1, 140, 36, 16, heat="heated"),
    # 水 1000 + 海藻酸钠×1 + 糖×1 + 玻璃瓶×1 → 止血凝胶×1；160 刻 · 40 FE/t · 16 SU；无热
    "form_hemostatic_gel": chem(
        [(UO + "sodium_alginate", 1), ("minecraft:sugar", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 1000)], [],
        "hemostatic_gel", 1, 160, 40, 16),
    # 水 1000 + 蜘蛛眼×1 + 糖×1 + 玻璃瓶×1 → 抗蛇毒血清×1；140 刻 · 40 FE/t · 16 SU · 加热
    "form_antivenom": chem(
        [("minecraft:spider_eye", 1), ("minecraft:sugar", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 1000)], [],
        "antivenom", 1, 140, 40, 16, heat="heated"),
    # 水 1000 + 糖×2 + 乙醇×1 + 玻璃瓶×1 → 抗生素×1；160 刻 · 36 FE/t · 16 SU · 加热
    "form_antibiotic": chem(
        [("minecraft:sugar", 2), (UO + "ethanol", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 1000)], [],
        "antibiotic", 1, 160, 36, 16, heat="heated"),
    # 水 500 + 咖啡因浸膏×1 + 可可豆×1 + 玻璃瓶×1 → 肾上腺素×1；120 刻 · 44 FE/t · 16 SU · 加热
    "form_epinephrine": chem(
        [(UO + "caffeine_extract", 1), ("minecraft:cocoa_beans", 1), ("minecraft:glass_bottle", 1)],
        [("minecraft:water", 500)], [],
        "epinephrine", 1, 120, 44, 16, heat="heated"),
    # 苯酚×1 + 氢氧化钠溶液 500 + 二氧化碳 500 → 水杨酸×1；120 刻 · 32 FE/t · 24 SU · 加热
    "form_salicylic_acid": chem(
        [(UO + "phenol", 1)], [(UO + "sodium_hydroxide_solution", 500)],
        [(UO + "carbon_dioxide", 500)],
        "salicylic_acid", 1, 120, 32, 24, heat="heated"),
    # 干海带×3 + 氢氧化钠溶液 500 → 海藻酸钠×1；80 刻 · 24 FE/t · 16 SU · 加热
    "form_sodium_alginate": chem(
        [("minecraft:dried_kelp", 3)], [(UO + "sodium_hydroxide_solution", 500)], [],
        "sodium_alginate", 1, 80, 24, 16, heat="heated"),
}

# 独立期望表（写前断言用）：
# id -> (out_id, items{item:count}, fluids[(id,amt)], gases[(id,amt)], ticks, fe/t, stress, heat|None)
EXPECT = {
    "form_oxygen_carrier": ("oxygen_carrier", {"minecraft:sugar": 1, "minecraft:glass_bottle": 1},
                            [("minecraft:water", 1000)], [("unit_operations:oxygen", 1000)], 120, 32, 16.0, None),
    "form_thermal_serum": ("thermal_serum", {"minecraft:magma_cream": 1, "minecraft:sugar": 1, "minecraft:glass_bottle": 1},
                           [("minecraft:water", 1000)], [], 160, 48, 24.0, "heated"),
    "form_neuro_stimulant": ("neuro_stimulant", {"unit_operations:caffeine_extract": 1, "minecraft:sugar": 1, "minecraft:glass_bottle": 1},
                             [("minecraft:water", 500)], [], 120, 40, 16.0, "heated"),
    "form_broad_antidote": ("broad_antidote", {"minecraft:charcoal": 1, "minecraft:sugar": 1, "minecraft:glass_bottle": 1},
                            [("minecraft:water", 1000)], [], 160, 40, 16.0, None),
    "form_analgesic": ("analgesic", {"unit_operations:salicylic_acid": 1, "unit_operations:ethanol": 1, "minecraft:glass_bottle": 1},
                       [("minecraft:water", 500)], [], 140, 36, 16.0, "heated"),
    "form_hemostatic_gel": ("hemostatic_gel", {"unit_operations:sodium_alginate": 1, "minecraft:sugar": 1, "minecraft:glass_bottle": 1},
                            [("minecraft:water", 1000)], [], 160, 40, 16.0, None),
    "form_antivenom": ("antivenom", {"minecraft:spider_eye": 1, "minecraft:sugar": 1, "minecraft:glass_bottle": 1},
                       [("minecraft:water", 1000)], [], 140, 40, 16.0, "heated"),
    "form_antibiotic": ("antibiotic", {"minecraft:sugar": 2, "unit_operations:ethanol": 1, "minecraft:glass_bottle": 1},
                        [("minecraft:water", 1000)], [], 160, 36, 16.0, "heated"),
    "form_epinephrine": ("epinephrine", {"unit_operations:caffeine_extract": 1, "minecraft:cocoa_beans": 1, "minecraft:glass_bottle": 1},
                         [("minecraft:water", 500)], [], 120, 44, 16.0, "heated"),
    "form_salicylic_acid": ("salicylic_acid", {"unit_operations:phenol": 1},
                            [("unit_operations:sodium_hydroxide_solution", 500)],
                            [("unit_operations:carbon_dioxide", 500)], 120, 32, 24.0, "heated"),
    "form_sodium_alginate": ("sodium_alginate", {"minecraft:dried_kelp": 3},
                             [("unit_operations:sodium_hydroxide_solution", 500)], [], 80, 24, 16.0, "heated"),
}


def validate(docs):
    assert set(docs) == set(EXPECTED_IDS), sorted(set(docs) ^ set(EXPECTED_IDS))
    assert len(EXPECTED_IDS) == 11
    for rid in EXPECTED_IDS:
        doc = docs[rid]
        oid, items, fluids, gases, ticks, fept, stress, heat = EXPECT[rid]
        keys = ["type"]
        if items:
            keys.append("item_inputs")
        if fluids:
            keys.append("fluid_inputs")
        if gases:
            keys.append("gas_inputs")
        keys += ["item_outputs", "processing_time", "fe_per_tick", "stress"]
        if heat:
            keys.append("heat_requirement")
        assert list(doc.keys()) == keys, (rid, list(doc.keys()), keys)
        assert doc["type"] == "unit_operations:chemistry_pool", rid
        got_items = {i["ingredient"]["item"]: i["count"] for i in doc.get("item_inputs", [])}
        assert got_items == items, (rid, got_items, items)
        for i in doc.get("item_inputs", []):
            assert set(i) == {"ingredient", "count"} and set(i["ingredient"]) == {"item"}, (rid, i)
        assert [(f["fluid"], f["amount"]) for f in doc.get("fluid_inputs", [])] == fluids, (rid, doc.get("fluid_inputs"))
        assert [(g["fluid"], g["amount"]) for g in doc.get("gas_inputs", [])] == gases, (rid, doc.get("gas_inputs"))
        for g in doc.get("fluid_inputs", []) + doc.get("gas_inputs", []):
            assert set(g) == {"fluid", "amount"}, (rid, g)
        assert doc["item_outputs"] == [{"id": UO + oid, "count": 1, "chance": 1.0}], (rid, doc["item_outputs"])
        assert (doc["processing_time"], doc["fe_per_tick"], doc["stress"]) == (ticks, fept, stress), rid
        assert doc.get("heat_requirement") == heat, (rid, doc.get("heat_requirement"), heat)
        # 实盘物质 id 断言（输入只能是既有物品/流体/气体；输出物品为本次新增药剂/中间体）
        for iid in list(got_items) + [f["fluid"] for f in doc.get("fluid_inputs", [])] + [g["fluid"] for g in doc.get("gas_inputs", [])]:
            assert iid.split(":", 1)[1] not in ("", None), (rid, iid)
        if heat:
            assert heat == "heated", rid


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
    validate(RECIPES)
    written = 0
    for rid in EXPECTED_IDS:
        if write_if_changed(rid, RECIPES[rid]):
            written += 1
    for rid in EXPECTED_IDS:
        path = os.path.join(RD, rid + ".json")
        with open(path, encoding="utf-8", newline="") as fh:
            got = fh.read()
        assert got == json.dumps(RECIPES[rid], ensure_ascii=False, indent=2) + "\n", rid
        assert "\r" not in got and got.endswith("\n"), rid
        assert json.loads(got) == RECIPES[rid], rid
    n = sum(1 for rid in EXPECTED_IDS if os.path.isfile(os.path.join(RD, rid + ".json")))
    assert n == 11, n
    heated = sum(1 for r in RECIPES.values() if r.get("heat_requirement") == "heated")
    print("formula recipes: %d 条 chemistry_pool（heated %d / 无热 %d）；本次写入 %d；全部校验通过。"
          % (len(EXPECTED_IDS), heated, len(EXPECTED_IDS) - heated, written))
    return 0


if __name__ == "__main__":
    sys.exit(main())
