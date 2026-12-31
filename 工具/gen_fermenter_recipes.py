#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_fermenter_recipes.py —— 发酵浸取罐（machine = fermenter）2 条机器配方唯一写出点（2026-12-31）。

机器真值：src/main/java/com/rog/unit_operations/multiblock/FermenterSpec.java
          （5×5×4 · 控制器 (2,0,4) 朝南 · FE/FLUID_IN/ITEM_IN/ITEM_OUT，无应力口；见该文件头注）。
          2026-12-31 task-135：发酵罐不再消耗应力（STRESS 端口移除），两条配方 stress 16 → 0。
配方类型：unit_operations:machine_recipe（与 leaching_vat / melting_furnace 等同一套 CODEC；
          machine 字段须在 GasMachineBalance.KNOWN_MACHINES 内，集成阶段追加 "fermenter"）。

产出（只写这 2 个文件，幂等：同内容不重写）：
  src/main/resources/data/unit_operations/recipe/ferment_wheat_protein.json
      小麦×2 + 水 1000 mB → 小麦蛋白×1；100 刻 · 2400 FE（24 FE/刻）· 无应力（stress 0）· 加热
  src/main/resources/data/unit_operations/recipe/ferment_caffeine_extract.json
      可可豆×4 + 乙醇×1 → 咖啡因浸膏×1；100 刻 · 3200 FE（32 FE/刻）· 无应力（stress 0）· 加热

口径：
  · 乙醇按现有物品 unit_operations:ethanol（FabProcess.ETHANOL；化学池 fab_chem_ethanol
    由糖 + 水发酵制得），走 inputs.items，不是流体；
  · 水按 inputs.fluids（照 refine_apatite.json / aggregate_artificial_bedrock.json）；
  · 热档 "加热"（GasMachineBalance.Heat.HEATED 的 JSON 标签；机内电加热，FE 充足即满足）；
  · 两件产物都是普通中间体（wheat_protein / caffeine_extract，ModFermentItems 注册，堆叠 64）。

跑法：python 工具/gen_fermenter_recipes.py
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

NS = "unit_operations:"


def item(rid, count=1):
    return {"item": rid, "count": count}


def out(rid, count=1):
    return {"id": rid, "count": count}


def machine_recipe(machine, items_in=(), fluids_in=(), items_out=(), ticks=100, fe=0,
                   stress=0, heat="—"):
    doc = {"type": "unit_operations:machine_recipe", "machine": machine}
    ins = {}
    if items_in:
        ins["items"] = list(items_in)
    if fluids_in:
        ins["fluids"] = [{"fluid": f, "amount": a} for f, a in fluids_in]
    if ins:
        doc["inputs"] = ins
    doc["outputs"] = {"items": list(items_out)}
    doc["ticks"] = ticks
    doc["fe"] = fe
    doc["stress"] = stress
    doc["heat"] = heat
    return doc


RECIPES = {
    # 小麦蛋白：小麦×2 + 水 1000 mB → 小麦蛋白×1（100 刻 · 24 FE/刻 · 无应力 · 加热）
    "ferment_wheat_protein": machine_recipe(
        "fermenter",
        items_in=[item("minecraft:wheat", 2)],
        fluids_in=[("minecraft:water", 1000)],
        items_out=[out(NS + "wheat_protein", 1)],
        ticks=100, fe=2400, stress=0, heat="加热"),
    # 咖啡因浸膏：可可豆×4 + 乙醇×1 → 咖啡因浸膏×1（100 刻 · 32 FE/刻 · 无应力 · 加热）
    "ferment_caffeine_extract": machine_recipe(
        "fermenter",
        items_in=[item("minecraft:cocoa_beans", 4), item(NS + "ethanol", 1)],
        items_out=[out(NS + "caffeine_extract", 1)],
        ticks=100, fe=3200, stress=0, heat="加热"),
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
    assert len(RECIPES) == 2, len(RECIPES)
    for name, doc in RECIPES.items():
        assert doc["type"] == "unit_operations:machine_recipe", name
        assert doc["machine"] == "fermenter", (name, doc["machine"])
        assert doc["heat"] in ("—", "加热", "高温"), (name, doc["heat"])
        assert doc["fe"] % doc["ticks"] == 0, name  # 按刻整除（无取整余量）
        assert doc["fe"] // doc["ticks"] in (24, 32), (name, doc["fe"] // doc["ticks"])
        assert doc["stress"] == 0, name  # 2026-12-31 task-135：发酵罐无应力口，不消耗应力
        assert doc["outputs"]["items"], name
    n = 0
    for name in sorted(RECIPES):
        if write_if_changed(name, RECIPES[name]):
            n += 1
    print("fermenter recipes: %d machine_recipe; written %d (wheat_protein 24 FE/t, "
          "caffeine_extract 32 FE/t, both 100 ticks / no stress (0 SU) / 加热)" % (len(RECIPES), n))


if __name__ == "__main__":
    main()
