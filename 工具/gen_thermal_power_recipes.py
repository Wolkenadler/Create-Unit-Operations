# -*- coding: utf-8 -*-
"""
工具/gen_thermal_power_recipes.py —— 火力发电机组（thermal_power_unit）配方写口（2026-12-29）。

只生成 1 条中控台合成：
  craft_machine_console_thermal_power_unit.json（create:mechanical_crafting，统一 SCS / PHP / MAM）
    S = unit_operations:v4_screen
    C = create:copper_sheet
    H = unit_operations:v4_cabinet_brick
    P = unit_operations:control_pcb
    A = create:iron_sheet           （辅料 ×1）
    M = unit_operations:graphite_electrode （特征料 ×2；高温/电气主料）
火力发电机组不是 machine_recipe 机器（烧燃料 + 液体燃烧 + 耗水产 FE），
结构件 craft_v5s_tpu_*（12 条）由 工具/gen_v5_recipes.py 维护，本脚本不碰。

跑法：python 工具/gen_thermal_power_recipes.py（幂等；只写有变化的文件）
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
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import console_craft_defs as ccd  # 2026-12-29 中控台统一真值源（工具/console_craft_defs.py）

MID = "thermal_power_unit"
A_ITEM = "create:iron_sheet"
M_ITEM = NS + "graphite_electrode"


def console_craft(mid, a_item, m_item):
    return {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": {
            "A": {"item": a_item},
            "C": {"item": "create:copper_sheet"},
            "H": {"item": NS + "v4_cabinet_brick"},
            "M": {"item": m_item},
            "P": {"item": NS + "control_pcb"},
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
    name = "craft_machine_console_" + MID
    # 2026-12-29：火力发电中控台改为 create:sequenced_assembly（双程装配，起始料 = 砖砌机柜）
    doc = ccd.build_console(MID)
    assert doc["type"] == "create:sequenced_assembly"
    assert doc["results"][0]["id"] == NS + "machine_console_" + MID
    n = 1 if write_if_changed(name, doc) else 0
    print("thermal power recipes: 1 console craft; written %d" % n)


if __name__ == "__main__":
    main()
