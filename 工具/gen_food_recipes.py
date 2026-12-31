#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_food_recipes.py —— 10 条食物配方（form_*，task-117）唯一生成器（2026-12-31）。

只写以下 10 个文件（不清理、不触碰其它任何配方/资源；幂等：同内容不重写）：
  data/unit_operations/recipe/
    form_ration_bar.json            create:compacting（无热）
    form_berry_can.json             unit_operations:machine_recipe · bottling_station（N₂ 1000 mB）
    form_energy_gel.json            create:mixing（无热）
    form_plant_protein_steak.json   create:compacting · heated
    form_popping_candy.json         unit_operations:chemistry_pool（糖×2 + CO₂ 500 mB）
    form_sparkling_water.json       unit_operations:machine_recipe · bottling_station（CO₂ 1000 mB）
    form_ice_cream.json             create:mixing（牛奶 = NeoForge 流体 minecraft:milk 1000 mB）
    form_fortune_cookie.json        create:compacting（无热）
    form_spicy_protein_strip.json   create:compacting（无热）
    form_honey_cake.json            create:compacting · heated

口径（照现有同类型先例）：
  · Create（mixing/compacting）：ingredients 为单物品条目（count>1 重复条目，同 purify_iron_sponge /
    bronze_ingot_mix）；流体用 {"type":"neoforge:single","amount":…,"fluid":…}（同 cell_lco_18650 /
    craft_copper_cathode）；results count==1 省略 count；字段顺序 type / [heat_requirement] /
    ingredients / results / processing_time（同 fab_press_cure_prepreg / cell_lco_18650）。
  · 机器配方（bottling_station，同 gas_bottle_fill_*）：inputs.items / inputs.gases（gas/amount）→
    outputs.items（id/count）；ticks / fe / stress / heat（无热写 "—"）。
  · 化学池（同 chem_sodium_carbonate / chem_activated_carbon）：item_inputs[].{ingredient:{item},count}；
    gas_inputs[].{fluid,amount}（化学池气体输入键名是 fluid，沿用现有 75 条先例）；item_outputs[].{id,count,chance}；
  processing_time / fe_per_tick / stress；无热配方省略 heat_requirement（同 chem_co2_calcite）。
  · 牛奶：Create 6.0.10 没有 create:milk；NeoForge 21.1.250 注册了 minecraft:milk 流体
    （fluid_type.minecraft.milk；Create 的 milk_bottle 兼容配方也用 minecraft:milk），故冰淇淋走
    minecraft:milk 1000 mB（neoforge:single），不用 milk_bucket 物品。

跑法：python 工具/gen_food_recipes.py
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
    "form_ration_bar", "form_berry_can", "form_energy_gel", "form_plant_protein_steak",
    "form_popping_candy", "form_sparkling_water", "form_ice_cream", "form_fortune_cookie",
    "form_spicy_protein_strip", "form_honey_cake",
]


def it(iid):
    return {"item": iid}


def fl(fluid, amount):
    return {"type": "neoforge:single", "amount": amount, "fluid": fluid}


def create_doc(ctype, ingredients, results, processing_time, heat=None):
    doc = {"type": ctype}
    if heat:
        doc["heat_requirement"] = heat
    doc["ingredients"] = ingredients
    doc["results"] = results
    doc["processing_time"] = processing_time
    return doc


def out(iid, count):
    return {"id": iid, "count": count} if count != 1 else {"id": iid}


def machine_doc(machine, items_in, gases_in, items_out, ticks, fe, stress, heat="—"):
    inputs = {"items": items_in}
    if gases_in:
        inputs["gases"] = gases_in
    return {
        "type": "unit_operations:machine_recipe",
        "machine": machine,
        "inputs": inputs,
        "outputs": {"items": items_out},
        "ticks": ticks,
        "fe": fe,
        "stress": stress,
        "heat": heat,
    }


def chem_doc(item_inputs, gas_inputs, item_outputs, processing_time, fe_per_tick, stress):
    doc = {"type": "unit_operations:chemistry_pool"}
    if item_inputs:
        doc["item_inputs"] = [
            {"ingredient": {"item": iid}, "count": cnt} for iid, cnt in item_inputs]
    if gas_inputs:
        doc["gas_inputs"] = [{"fluid": gid, "amount": amt} for gid, amt in gas_inputs]
    doc["item_outputs"] = [
        {"id": oid, "count": cnt, "chance": 1.0} for oid, cnt in item_outputs]
    doc["processing_time"] = processing_time
    doc["fe_per_tick"] = fe_per_tick
    doc["stress"] = float(stress)
    return doc


RECIPES = {
    # 压缩营养棒：小麦蛋白×1 + 小麦×2 + 糖×1 + 干海带×1 → ×2；压实无热 100 刻
    "form_ration_bar": create_doc(
        "create:compacting",
        [it(UO + "wheat_protein"), it("minecraft:wheat"), it("minecraft:wheat"),
         it("minecraft:sugar"), it("minecraft:dried_kelp")],
        [out(UO + "ration_bar", 2)], 100),
    # 蜜渍浆果罐头：甜浆果×4 + 糖×1 + 玻璃瓶×1 + 氮气 1000 mB → ×1；灌装台 60 刻 · 600 FE · 16 SU
    "form_berry_can": machine_doc(
        "bottling_station",
        [{"item": "minecraft:sweet_berries", "count": 4},
         {"item": "minecraft:sugar", "count": 1},
         {"item": "minecraft:glass_bottle", "count": 1}],
        [{"gas": UO + "nitrogen", "amount": 1000}],
        [{"id": UO + "berry_can", "count": 1}],
        60, 600, 16),
    # 咖啡因能量胶：咖啡因浸膏×1 + 糖×2 + 蜂蜜瓶×1 → ×2；搅拌无热 80 刻
    "form_energy_gel": create_doc(
        "create:mixing",
        [it(UO + "caffeine_extract"), it("minecraft:sugar"), it("minecraft:sugar"),
         it("minecraft:honey_bottle")],
        [out(UO + "energy_gel", 2)], 80),
    # 植物蛋白排：小麦蛋白×2 + 小麦×1 + 糖×1 + 干海带×1 → ×1；压实加热 120 刻
    "form_plant_protein_steak": create_doc(
        "create:compacting",
        [it(UO + "wheat_protein"), it(UO + "wheat_protein"), it("minecraft:wheat"),
         it("minecraft:sugar"), it("minecraft:dried_kelp")],
        [out(UO + "plant_protein_steak", 1)], 120, heat="heated"),
    # 跳跳糖：糖×2 + 二氧化碳 500 mB → ×2；化学池 40 刻 · 8 FE/t · 8 SU（无热，省略 heat_requirement）
    "form_popping_candy": chem_doc(
        [("minecraft:sugar", 2)],
        [(UO + "carbon_dioxide", 500)],
        [(UO + "popping_candy", 2)],
        40, 8, 8),
    # 气泡水：玻璃瓶×1 + 糖×1 + 二氧化碳 1000 mB → ×1；灌装台 40 刻 · 400 FE · 16 SU
    "form_sparkling_water": machine_doc(
        "bottling_station",
        [{"item": "minecraft:glass_bottle", "count": 1},
         {"item": "minecraft:sugar", "count": 1}],
        [{"gas": UO + "carbon_dioxide", "amount": 1000}],
        [{"id": UO + "sparkling_water", "count": 1}],
        40, 400, 16),
    # 冰淇淋：雪球×2 + 甜浆果×2 + 糖×1 + 牛奶 1000 mB → ×2；搅拌无热 80 刻
    "form_ice_cream": create_doc(
        "create:mixing",
        [it("minecraft:snowball"), it("minecraft:snowball"),
         it("minecraft:sweet_berries"), it("minecraft:sweet_berries"),
         it("minecraft:sugar"), fl("minecraft:milk", 1000)],
        [out(UO + "ice_cream", 2)], 80),
    # 幸运饼干：小麦×2 + 糖×1 + 鸡蛋×1 → ×2；压实无热 80 刻
    "form_fortune_cookie": create_doc(
        "create:compacting",
        [it("minecraft:wheat"), it("minecraft:wheat"), it("minecraft:sugar"),
         it("minecraft:egg")],
        [out(UO + "fortune_cookie", 2)], 80),
    # 香辣蛋白条：小麦蛋白×1 + 糖×1 + 岩浆膏×1 → ×2；压实无热 80 刻
    "form_spicy_protein_strip": create_doc(
        "create:compacting",
        [it(UO + "wheat_protein"), it("minecraft:sugar"), it("minecraft:magma_cream")],
        [out(UO + "spicy_protein_strip", 2)], 80),
    # 蜂蜜蛋糕：小麦×3 + 蜂蜜瓶×1 + 鸡蛋×1 + 糖×1 → ×1；压实加热 100 刻
    "form_honey_cake": create_doc(
        "create:compacting",
        [it("minecraft:wheat"), it("minecraft:wheat"), it("minecraft:wheat"),
         it("minecraft:honey_bottle"), it("minecraft:egg"), it("minecraft:sugar")],
        [out(UO + "honey_cake", 1)], 100, heat="heated"),
}

# 独立期望表（写前断言用）：id -> (类型, 输出 id, 输出数量, 时间, 热档, 物品材料计数, 流体/气体)
EXPECT = {
    "form_ration_bar": ("create:compacting", "ration_bar", 2, 100, None,
                        {"unit_operations:wheat_protein": 1, "minecraft:wheat": 2, "minecraft:sugar": 1, "minecraft:dried_kelp": 1}, ()),
    "form_berry_can": ("unit_operations:machine_recipe", "berry_can", 1, 60, "—",
                       {"minecraft:sweet_berries": 4, "minecraft:sugar": 1, "minecraft:glass_bottle": 1},
                       (("gas", "unit_operations:nitrogen", 1000),)),
    "form_energy_gel": ("create:mixing", "energy_gel", 2, 80, None,
                        {"unit_operations:caffeine_extract": 1, "minecraft:sugar": 2, "minecraft:honey_bottle": 1}, ()),
    "form_plant_protein_steak": ("create:compacting", "plant_protein_steak", 1, 120, "heated",
                                 {"unit_operations:wheat_protein": 2, "minecraft:wheat": 1, "minecraft:sugar": 1, "minecraft:dried_kelp": 1}, ()),
    "form_popping_candy": ("unit_operations:chemistry_pool", "popping_candy", 2, 40, None,
                           {"minecraft:sugar": 2}, (("gas", "unit_operations:carbon_dioxide", 500),)),
    "form_sparkling_water": ("unit_operations:machine_recipe", "sparkling_water", 1, 40, "—",
                             {"minecraft:glass_bottle": 1, "minecraft:sugar": 1},
                             (("gas", "unit_operations:carbon_dioxide", 1000),)),
    "form_ice_cream": ("create:mixing", "ice_cream", 2, 80, None,
                       {"minecraft:snowball": 2, "minecraft:sweet_berries": 2, "minecraft:sugar": 1},
                       (("fluid", "minecraft:milk", 1000),)),
    "form_fortune_cookie": ("create:compacting", "fortune_cookie", 2, 80, None,
                            {"minecraft:wheat": 2, "minecraft:sugar": 1, "minecraft:egg": 1}, ()),
    "form_spicy_protein_strip": ("create:compacting", "spicy_protein_strip", 2, 80, None,
                                 {"unit_operations:wheat_protein": 1, "minecraft:sugar": 1, "minecraft:magma_cream": 1}, ()),
    "form_honey_cake": ("create:compacting", "honey_cake", 1, 100, "heated",
                        {"minecraft:wheat": 3, "minecraft:honey_bottle": 1, "minecraft:egg": 1, "minecraft:sugar": 1}, ()),
}
MACHINE_FIELDS = ["type", "machine", "inputs", "outputs", "ticks", "fe", "stress", "heat"]
CHEM_FIELDS = ["type", "item_inputs", "gas_inputs", "item_outputs", "processing_time",
               "fe_per_tick", "stress"]


def validate(docs):
    assert set(docs) == set(EXPECTED_IDS), sorted(set(docs) ^ set(EXPECTED_IDS))
    assert len(EXPECTED_IDS) == 10
    for rid in EXPECTED_IDS:
        doc = docs[rid]
        typ, oid, ocnt, ticks, heat, items, extras = EXPECT[rid]
        assert doc["type"] == typ, (rid, doc["type"], typ)
        out_id = UO + oid
        if typ.startswith("create:"):
            assert list(doc.keys()) == (["type", "heat_requirement", "ingredients", "results", "processing_time"]
                                        if heat else ["type", "ingredients", "results", "processing_time"]), (rid, list(doc.keys()))
            assert doc.get("heat_requirement") == heat, (rid, doc.get("heat_requirement"), heat)
            got_items, got_extras = {}, []
            for ing in doc["ingredients"]:
                if "item" in ing:
                    got_items[ing["item"]] = got_items.get(ing["item"], 0) + 1
                    assert set(ing) == {"item"}, (rid, ing)
                else:
                    assert set(ing) == {"type", "amount", "fluid"} and ing["type"] == "neoforge:single", (rid, ing)
                    got_extras.append(("fluid", ing["fluid"], ing["amount"]))
            assert got_items == items, (rid, got_items, items)
            assert tuple(got_extras) == extras, (rid, got_extras, extras)
            assert len(doc["results"]) == 1 and doc["results"][0] == out(out_id, ocnt), (rid, doc["results"])
            assert doc["processing_time"] == ticks, (rid, doc["processing_time"], ticks)
        elif typ == "unit_operations:machine_recipe":
            assert list(doc.keys()) == MACHINE_FIELDS, (rid, list(doc.keys()))
            assert doc["machine"] == "bottling_station", rid
            got = {i["item"]: i["count"] for i in doc["inputs"]["items"]}
            assert got == items, (rid, got, items)
            assert set(doc["inputs"].keys()) == {"items", "gases"}, (rid, list(doc["inputs"].keys()))
            got_extras = tuple(("gas", g["gas"], g["amount"]) for g in doc["inputs"]["gases"])
            assert got_extras == extras, (rid, got_extras, extras)
            assert doc["outputs"] == {"items": [{"id": out_id, "count": ocnt}]}, (rid, doc["outputs"])
            assert doc["ticks"] == ticks and doc["heat"] == heat, (rid, doc["ticks"], doc["heat"])
            assert doc["fe"] > 0 and doc["stress"] > 0 and set(doc["inputs"]["gases"][0]) == {"gas", "amount"}
        elif typ == "unit_operations:chemistry_pool":
            assert list(doc.keys()) == CHEM_FIELDS, (rid, list(doc.keys()))
            assert "heat_requirement" not in doc, rid  # 无热配方按 chem_co2_calcite 先例省略
            got = {i["ingredient"]["item"]: i["count"] for i in doc["item_inputs"]}
            assert got == items, (rid, got, items)
            for i in doc["item_inputs"]:
                assert set(i) == {"ingredient", "count"} and set(i["ingredient"]) == {"item"}, (rid, i)
            assert doc["gas_inputs"] == [{"fluid": g, "amount": a} for _k, g, a in extras], (rid, doc["gas_inputs"])
            assert doc["item_outputs"] == [{"id": out_id, "count": ocnt, "chance": 1.0}], (rid, doc["item_outputs"])
            assert doc["processing_time"] == ticks and doc["fe_per_tick"] == 8, rid
            assert doc["stress"] == 8.0, rid
        else:
            raise AssertionError((rid, typ))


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
    # 读回全量校验
    for rid in EXPECTED_IDS:
        path = os.path.join(RD, rid + ".json")
        with open(path, encoding="utf-8", newline="") as fh:
            got = fh.read()
        assert got == json.dumps(RECIPES[rid], ensure_ascii=False, indent=2) + "\n", rid
        assert "\r" not in got and got.endswith("\n"), rid
        assert json.loads(got) == RECIPES[rid], rid
    n = sum(1 for rid in EXPECTED_IDS if os.path.isfile(os.path.join(RD, rid + ".json")))
    assert n == 10, n
    print("food recipes: %d 条（compacting 5 / mixing 2 / bottling_station 2 / chemistry_pool 1）；本次写入 %d；全部校验通过。"
          % (len(EXPECTED_IDS), written))
    return 0


if __name__ == "__main__":
    sys.exit(main())
