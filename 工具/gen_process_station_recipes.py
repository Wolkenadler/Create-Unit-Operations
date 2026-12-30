#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链 · 通用工位配方生成器（2026-11-21）
================================================

生成 12 条 `unit_operations:process_station` 配方：
  4 显影（develop）+ 4 刻蚀（etch）+ 4 封装（package）。

口径（思路-芯片链.md §四）：
  - JSON **只写身份**（工位种类 / 物品 / 流体 / 产出）；
  - 刻数 / 流体量 / FE / 应力 / 产出个数全在 StationBalance；
  - 显影液 = 现有 sodium_hydroxide_solution；刻蚀气 = 现有 chlorine；
  - 封装配方不写 fluid，吃晶圆 + 金粒 + 黏土。

跑法： cd 工具 && python gen_process_station_recipes.py
"""

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "src", "main", "resources", "data",
                   "unit_operations", "recipe")

KEYS = ("10um", "6um", "3um", "1um")

DEVELOP = {
    "type": "unit_operations:process_station",
    "station": "develop",
    "ingredients": [{"item": "unit_operations:exposed_wafer_<key>"}],
    "fluid": "unit_operations:sodium_hydroxide_solution",
    "result": "unit_operations:developed_wafer_<key>",
}
ETCH = {
    "type": "unit_operations:process_station",
    "station": "etch",
    "ingredients": [{"item": "unit_operations:developed_wafer_<key>"}],
    "fluid": "unit_operations:chlorine",
    "result": "unit_operations:etched_wafer_<key>",
}
PACKAGE = {
    "type": "unit_operations:process_station",
    "station": "package",
    "ingredients": [
        {"item": "unit_operations:etched_wafer_<key>"},
        {"item": "minecraft:gold_nugget"},
        {"item": "minecraft:clay_ball"},
    ],
    "result": "unit_operations:chip_<key>",
}


def subst(obj, key):
    """把模板里的 <key> 占位符替换成这一档的键（递归）。"""
    if isinstance(obj, str):
        return obj.replace("<key>", key)
    if isinstance(obj, list):
        return [subst(v, key) for v in obj]
    if isinstance(obj, dict):
        return {k: subst(v, key) for k, v in obj.items()}
    return obj


def write(name, data):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    return p


def main():
    os.makedirs(OUT, exist_ok=True)
    files = []
    for key in KEYS:
        files.append(write("process_develop_%s.json" % key, subst(DEVELOP, key)))
        files.append(write("process_etch_%s.json" % key, subst(ETCH, key)))
        files.append(write("process_package_%s.json" % key, subst(PACKAGE, key)))
    print("OK -> %d 条通用工位配方" % len(files))
    for p in files:
        print("  " + os.path.basename(p))


if __name__ == "__main__":
    main()
