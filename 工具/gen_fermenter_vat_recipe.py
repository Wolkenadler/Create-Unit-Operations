#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_fermenter_vat_recipe.py —— 专属方块 fermenter_vat 的合成配方唯一写口（2026-12-31，task-126）。

只写 1 个文件（不清理、不触碰其它任何配方/资源；幂等：同内容不重写）：
  src/main/resources/data/unit_operations/recipe/craft_fermenter_vat.json
    create:mechanical_crafting · accept_mirrored:false · category:"misc" · show_notification:false
    key: I=create:iron_sheet、C=create:copper_sheet、G=minecraft:glass
    pattern: ["ICI","CGC","ICI"] → unit_operations:fermenter_vat ×4
  与研究树无关（与 v5k 结构件一致，不加研究门禁；不改 research_tree）。

跑法：python 工具/gen_fermenter_vat_recipe.py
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
NAME = "craft_fermenter_vat"
UO = "unit_operations:"

DOC = {
    "type": "create:mechanical_crafting",
    "accept_mirrored": False,
    "category": "misc",
    "key": {
        "I": {"item": "create:iron_sheet"},
        "C": {"item": "create:copper_sheet"},
        "G": {"item": "minecraft:glass"},
    },
    "pattern": ["ICI", "CGC", "ICI"],
    "result": {"count": 4, "id": UO + "fermenter_vat"},
    "show_notification": False,
}


def validate(doc):
    assert list(doc.keys()) == ["type", "accept_mirrored", "category", "key", "pattern", "result", "show_notification"]
    assert doc["type"] == "create:mechanical_crafting"
    assert doc["accept_mirrored"] is False and doc["category"] == "misc" and doc["show_notification"] is False
    assert doc["key"] == {"I": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"},
                          "G": {"item": "minecraft:glass"}}
    assert doc["pattern"] == ["ICI", "CGC", "ICI"]
    assert len(doc["pattern"]) == 3 and all(len(r) == 3 for r in doc["pattern"])
    used = set("".join(doc["pattern"])) - {" "}
    assert used == set(doc["key"]), (used, set(doc["key"]))
    # 逐格核对材料数：I×4、C×4、G×1
    cells = "".join(doc["pattern"])
    assert {k: cells.count(k) for k in doc["key"]} == {"I": 4, "C": 4, "G": 1}
    assert doc["result"] == {"count": 4, "id": "unit_operations:fermenter_vat"}


def main():
    validate(DOC)
    path = os.path.join(RD, NAME + ".json")
    text = json.dumps(DOC, ensure_ascii=False, indent=2) + "\n"
    cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
    written = 0
    if cur != text:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        written = 1
    with open(path, encoding="utf-8", newline="") as fh:
        got = fh.read()
    assert got == text and "\r" not in got and got.endswith("\n")
    assert json.loads(got) == DOC
    print("fermenter_vat recipe: %s（ICI/CGC/ICI → fermenter_vat×4）；本次写入 %d；校验通过。" % (NAME, written))
    return 0


if __name__ == "__main__":
    sys.exit(main())
