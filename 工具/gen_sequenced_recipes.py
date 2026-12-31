#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔴 已废弃（2026-11-21 写实重制）：本脚本生成的 5 条 `create:sequenced_assembly` 是错误配方，
   已被 `gen_fab_recipes.py` + 19 个 ProcessStationBlock 工位线取代。**不要运行**；保留仅作沿革。
   当前配方生成器：`gen_fab_recipes.py`（芯片链）/ `gen_station_recipes.py`（19 站本体）。

芯片链 · Create 序列装配配方生成器（2026-11-21）
================================================

生成 5 条真正的 `create:sequenced_assembly` 配方：

  1. 涂胶：硅片 + 光刻胶（Deployer）→ 涂胶晶圆
  2-5. 后道（四档）：已曝光晶圆
        → 显影（Spout·NaOH 250mB）
        → 刻蚀（Spout·氯气 250mB）
        → 划片（Saw）
        → 贴装引线框架（Deployer·lead_frame）
        → 键合丝（Deployer·bond_wire）
        → 贴片胶（Deployer·die_attach）
        → 压合（Press）→ Xμm 芯片

过渡物：`unit_operations:incomplete_assembly`（半成品组件）。
这些配方用 Create 原版机器（机械手 / 注液口 / 锯 / 压床）就能跑；
工位自己的 `BeltProcessingBehaviour` 是同一套工序的 A 形态。

跑法： cd 工具 && python gen_sequenced_recipes.py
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
TRANSITIONAL_ID = {"id": "unit_operations:incomplete_assembly"}
# 🔴 步骤 ingredients 必须是 {"item": ...}；{"id": ...} 只用于 results / transitional_item
TRANSITIONAL_ITEM = {"item": "unit_operations:incomplete_assembly"}


def write(name, data):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    return p


def coat_recipe():
    return {
        "type": "create:sequenced_assembly",
        "ingredient": {"item": "unit_operations:silicon_wafer"},
        "results": [{"id": "unit_operations:coated_wafer"}],
        "sequence": [
            {
                "type": "create:deploying",
                "ingredients": [
                    TRANSITIONAL_ITEM,
                    {"item": "unit_operations:photoresist"},
                ],
                "results": [TRANSITIONAL_ID],
            },
        ],
        "transitional_item": TRANSITIONAL_ID,
    }


def chip_recipe(key):
    t = TRANSITIONAL_ITEM
    return {
        "type": "create:sequenced_assembly",
        "ingredient": {"item": "unit_operations:exposed_wafer_" + key},
        "results": [{"id": "unit_operations:chip_" + key}],
        "sequence": [
            # 显影：注液口 + 氢氧化钠溶液
            {
                "type": "create:filling",
                "ingredients": [
                    t,
                    {"type": "neoforge:single", "amount": 250,
                     "fluid": "unit_operations:sodium_hydroxide_solution"},
                ],
                "results": [TRANSITIONAL_ID],
            },
            # 刻蚀：注液口 + 氯气
            {
                "type": "create:filling",
                "ingredients": [
                    t,
                    {"type": "neoforge:single", "amount": 250,
                     "fluid": "unit_operations:chlorine"},
                ],
                "results": [TRANSITIONAL_ID],
            },
            # 划片：机械锯
            {
                "type": "create:cutting",
                "ingredients": [t],
                "processing_time": 50,
                "results": [TRANSITIONAL_ID],
            },
            # 引线框架：机械手
            {
                "type": "create:deploying",
                "ingredients": [t, {"item": "unit_operations:lead_frame"}],
                "results": [TRANSITIONAL_ID],
            },
            # 键合丝：机械手
            {
                "type": "create:deploying",
                "ingredients": [t, {"item": "unit_operations:bond_wire"}],
                "results": [TRANSITIONAL_ID],
            },
            # 贴片胶：机械手
            {
                "type": "create:deploying",
                "ingredients": [t, {"item": "unit_operations:die_attach"}],
                "results": [TRANSITIONAL_ID],
            },
            # 压合：压床
            {
                "type": "create:pressing",
                "ingredients": [t],
                "results": [TRANSITIONAL_ID],
            },
        ],
        "transitional_item": TRANSITIONAL_ID,
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    files = [write("sequenced_coat_wafer.json", coat_recipe())]
    for key in KEYS:
        files.append(write("sequenced_chip_%s.json" % key, chip_recipe(key)))
    print("OK -> %d 条序列装配配方" % len(files))
    for p in files:
        print("  " + os.path.basename(p))


if __name__ == "__main__":
    main()
