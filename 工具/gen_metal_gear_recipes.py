#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_metal_gear_recipes.py —— 金属装备梯度 R2：49 条装备工作台配方生成器（2026-12-30）。

范围（只写这 49 个文件；不触碰已有 craft_bronze_{sword,pickaxe,axe,shovel,hoe}.json）：
  · 青铜甲 4 件：bronze_{helmet,chestplate,leggings,boots}
  · 钢 / 不锈钢 / 钛 / 镍基高温合金 / 特种钢 各 9 件（4 甲 + 5 工具）
输出：src/main/resources/data/unit_operations/recipe/craft_<item id>.json
格式：minecraft:crafting_shaped（无研究门禁；与 craft_bronze_sword.json 同格式：2 空格缩进，
      type → pattern → key → result 键序，result 内 id → count）。

图案（N = 对应档锭，S = minecraft:stick）：
  helmet NNN/N N（5 锭）；chestplate N N/NNN/NNN（8）；leggings NNN/N N/N N（7）；
  boots N N/N N（4）；sword N/N/S（2 锭 1 棍）；pickaxe NNN/ S / S （3 锭 2 棍）；
  axe NN/NS/ S（3 锭 2 棍）；shovel N/S/S（1 锭 2 棍）；hoe NN/ S/ S（2 锭 2 棍）。

幂等：同内容不重写。跑法：python 工具/gen_metal_gear_recipes.py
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
STICK = "minecraft:stick"

# 键 N 的锭 id：档位前缀 → 锭物品 id
INGOTS = {
    "bronze": NS + "bronze_ingot",
    "steel": NS + "steel_ingot",
    "stainless_steel": NS + "stainless_steel_ingot",
    "titanium": NS + "titanium_ingot",
    "nickel_superalloy": NS + "nickel_superalloy_ingot",
    "special_steel": NS + "special_steel_ingot",
}

# 部位 → 图案；锭数 = 图案里 N 的个数（头盔 5 / 胸甲 8 / 护腿 7 / 靴子 4）
ARMOR = {
    "helmet": ["NNN", "N N"],
    "chestplate": ["N N", "NNN", "NNN"],
    "leggings": ["NNN", "N N", "N N"],
    "boots": ["N N", "N N"],
}
TOOLS = {
    "sword": ["N", "N", "S"],
    "pickaxe": ["NNN", " S ", " S "],
    "axe": ["NN", "NS", " S"],
    "shovel": ["N", "S", "S"],
    "hoe": ["NN", " S", " S"],
}

INGOT_COUNT = {
    "helmet": 5, "chestplate": 8, "leggings": 7, "boots": 4,
    "sword": 2, "pickaxe": 3, "axe": 3, "shovel": 1, "hoe": 2,
}


def gear_recipe(item_id, ingot_id, pattern):
    key = {"N": {"item": ingot_id}}
    if any("S" in row for row in pattern):
        key["S"] = {"item": STICK}
    return {
        "type": "minecraft:crafting_shaped",
        "pattern": pattern,
        "key": key,
        "result": {"id": NS + item_id, "count": 1},
    }


def build_recipes():
    recipes = {}
    # 青铜：只新增 4 件护甲（5 件青铜工具已有 craft_bronze_* 配方，不动）
    for part, pattern in ARMOR.items():
        rid = "bronze_" + part
        recipes[rid] = gear_recipe(rid, INGOTS["bronze"], pattern)
    # 五个新档：每档 4 甲 + 5 工具 = 9 条
    for tier in ("steel", "stainless_steel", "titanium", "nickel_superalloy", "special_steel"):
        for part, pattern in ARMOR.items():
            rid = tier + "_" + part
            recipes[rid] = gear_recipe(rid, INGOTS[tier], pattern)
        for part, pattern in TOOLS.items():
            rid = tier + "_" + part
            recipes[rid] = gear_recipe(rid, INGOTS[tier], pattern)
    return recipes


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
    recipes = build_recipes()
    # 49 条硬门槛：青铜甲 4 + 五档 × 9；id 不重复；形状里 N 的个数必须等于该部位锭数
    assert len(recipes) == 49, len(recipes)
    assert len(set(recipes)) == 49
    for rid, doc in recipes.items():
        part = rid.rsplit("_", 1)[-1]
        assert sum(row.count("N") for row in doc["pattern"]) == INGOT_COUNT[part], rid
        if any("S" in row for row in doc["pattern"]):
            assert doc["key"].get("S") == {"item": STICK}, rid
        assert doc["result"] == {"id": NS + rid, "count": 1}, rid
    # 只写这 49 个文件；同内容不重写
    written = [rid for rid in sorted(recipes) if write_if_changed("craft_" + rid, recipes[rid])]
    print("metal gear recipes: %d recipes (bronze armor 4 + 5 tiers x 9); written %d"
          % (len(recipes), len(written)))
    for rid in written:
        print("  wrote craft_" + rid + ".json")


if __name__ == "__main__":
    main()
