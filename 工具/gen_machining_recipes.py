#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_machining_recipes.py —— 机床 / 车床重置（2 台）的配方生成器（2026-12-28）。

  · 车床 lathe（3 条 machine_recipe，车削回转体）：
      lathe_spindle_unit  主轴坯×1 + 铁锭×2 → 主轴单元 ×1（100 刻 · 3000 FE · 32 SU · —）
      lathe_ball_screw    铁锭 + 安山合金 → 滚珠丝杠 ×1（100 刻 · 3000 FE · 32 SU · —）
      lathe_spindle_blank 铁锭 → 主轴坯 ×2            （80 刻 · 2400 FE · 32 SU · —）
  · 卧式铣床 machine_tool（4 条 machine_recipe，铣削平面 / 槽）：
      mill_machine_bed          铁板×2 → 床身 ×1                  （120 刻 · 4800 FE · 48 SU · —）
      mill_machine_column       铁板×2 + 安山合金 → 立柱 ×1        （120 刻 · 4800 FE · 48 SU · —）
      mill_work_table           铁板×2 + 滚珠丝杠 → 工作台 ×1      （120 刻 · 4800 FE · 48 SU · —）
      mill_spindle_headstock    主轴单元 + 铁板×2 → 主轴箱 ×1      （120 刻 · 4800 FE · 48 SU · —）
  · 2 条中控台合成配方（统一 SCS / PHP / MAM 格局，与冶金 5 台同模板）：
      craft_machine_console_lathe         H=v4_cabinet_brick · M=create:shaft · A=create:andesite_alloy
      craft_machine_console_machine_tool  H=v4_cabinet_brick · M=unit_operations:spindle_unit（车床产物）
                                          · A=create:iron_sheet
    ⇒ 研究顺序：车床（P1，零依赖）先造 → 车出主轴单元 → 铣床（P2）中控台。

幂等：同内容不重写。跑法：python 工具/gen_machining_recipes.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import console_craft_defs as ccd  # 2026-12-29 中控台统一真值源（工具/console_craft_defs.py）
RD = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")

NS = "unit_operations:"


def item(rid, count=1):
    return {"item": rid, "count": count}


def out(rid, count=1):
    return {"id": rid, "count": count}


def machine_recipe(machine, items_in=(), items_out=(), ticks=100, fe=3000, stress=32, heat="—",
                   fluids_in=()):
    doc = {"type": "unit_operations:machine_recipe", "machine": machine}
    inputs = {}
    if items_in:
        inputs["items"] = list(items_in)
    if fluids_in:
        inputs["fluids"] = list(fluids_in)
    if inputs:
        doc["inputs"] = inputs
    doc["outputs"] = {"items": list(items_out)}
    doc["ticks"] = ticks
    doc["fe"] = fe
    doc["stress"] = stress
    doc["heat"] = heat
    return doc


def coolant(amount):
    """机床的标称冷却液输入（每批 mB）；水由 BE 运行时按 ×8 替代（见 MachiningBalance）。"""
    return [{"fluid": NS + "coolant", "amount": amount}]


# 冷却液标称量（mB / 批）：车床 250、卧式铣床 500（契约见 MachiningBalance / 手册 / JEI）。
COOLANT_LATHE = 250
COOLANT_MILL = 500

RECIPES = {
    # ── lathe 车床（3 条）──
    # 2026-12-30 配方包含冲突修复：原「铁锭×2 + 冷却液」与 lathe_spindle_blank
    # 「铁锭×1 + 冷却液」同为 2 个输入条目；machine_recipe 同条目数按 id 排序，
    # lathe_spindle_blank 字典序在前 → 永远抢走主轴单元（spindle_unit 不可得，
    # machine_tool 中控台断链）。现主轴承坯作为中间件 + 输入条目 3 > 2，
    # 既让 spindle_blank 有去处，又保证主轴单元优先匹配。
    "lathe_spindle_unit": machine_recipe(
        "lathe", [item("minecraft:iron_ingot", 2), item(NS + "spindle_blank")],
        [out(NS + "spindle_unit")],
        ticks=100, fe=3000, stress=32, fluids_in=coolant(COOLANT_LATHE)),
    "lathe_ball_screw": machine_recipe(
        "lathe", [item("minecraft:iron_ingot"), item("create:andesite_alloy")],
        [out(NS + "ball_screw")], ticks=100, fe=3000, stress=32,
        fluids_in=coolant(COOLANT_LATHE)),
    "lathe_spindle_blank": machine_recipe(
        "lathe", [item("minecraft:iron_ingot")], [out(NS + "spindle_blank", 2)],
        ticks=80, fe=2400, stress=32, fluids_in=coolant(COOLANT_LATHE)),
    # ── machine_tool 卧式铣床（4 条）──
    "mill_machine_bed": machine_recipe(
        "machine_tool", [item("create:iron_sheet", 2)], [out(NS + "machine_bed")],
        ticks=120, fe=4800, stress=48, fluids_in=coolant(COOLANT_MILL)),
    "mill_machine_column": machine_recipe(
        "machine_tool", [item("create:iron_sheet", 2), item("create:andesite_alloy")],
        [out(NS + "machine_column")], ticks=120, fe=4800, stress=48,
        fluids_in=coolant(COOLANT_MILL)),
    "mill_work_table": machine_recipe(
        "machine_tool", [item("create:iron_sheet", 2), item(NS + "ball_screw")],
        [out(NS + "work_table")], ticks=120, fe=4800, stress=48,
        fluids_in=coolant(COOLANT_MILL)),
    "mill_spindle_headstock": machine_recipe(
        "machine_tool", [item(NS + "spindle_unit"), item("create:iron_sheet", 2)],
        [out(NS + "spindle_headstock")], ticks=120, fe=4800, stress=48,
        fluids_in=coolant(COOLANT_MILL)),
}

# 刀头耗材合成（Create 机械合成，与 v5s_* 同风格；研究归属：
#   craft_turning_tool → lathe 节点；craft_milling_cutter → machine_tool 节点）。
TOOL_CRAFTS = {
    "craft_turning_tool": {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": {
            "A": {"item": "create:andesite_alloy"},
            "S": {"item": "create:iron_sheet"},
        },
        # 2026-12-29 配方冲突修复：原 ["SAS"] 与 craft_v4_grille 逐格全同（铁板+安山合金）
        "pattern": ["SAS", " A "],
        "result": {"count": 1, "id": NS + "turning_tool"},
        "show_notification": False,
    },
    "craft_milling_cutter": {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": {
            "A": {"item": "create:andesite_alloy"},
            "S": {"item": "create:iron_sheet"},
        },
        # 2026-12-29 配方冲突修复：原十字与 craft_v5k_pipe 逐格全同（铁板×4 + 安山合金）
        "pattern": ["S S", "SAS", " S "],
        "result": {"count": 1, "id": NS + "milling_cutter"},
        "show_notification": False,
    },
}

# 冷却液调配（2026-12-30 配方绕路审计：纯调配、无电无气，原化学池 → Create 搅拌
# create:mixing heated；水 1000 + 磷酸 250 + 甲醇 1 → 冷却液 1000 mB；归 chemical_engineering）。
COOLANT_RECIPE = {
    "chem_pool_coolant": {
        "type": "create:mixing",
        "heat_requirement": "heated",
        "ingredients": [
            {"item": NS + "methanol"},
            {"type": "neoforge:single", "amount": 1000, "fluid": "minecraft:water"},
            {"type": "neoforge:single", "amount": 250, "fluid": NS + "phosphoric_acid"},
        ],
        "results": [
            {"id": NS + "coolant", "amount": 1000},
        ],
        "processing_time": 100,
    },
}

CONSOLE_CRAFTS = {
    "lathe": ("create:andesite_alloy", "create:shaft"),
    "machine_tool": ("create:iron_sheet", NS + "spindle_unit"),
}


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
            "P": {"item": "create:electron_tube"},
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
    out_docs = dict(RECIPES)
    for mid in CONSOLE_CRAFTS:
        # 2026-12-29：中控台配方改由 console_craft_defs 统一维护（可区分图案/特征料）
        out_docs["craft_machine_console_" + mid] = ccd.build_console(mid)
    out_docs.update(TOOL_CRAFTS)
    out_docs.update(COOLANT_RECIPE)
    known = {"lathe", "machine_tool"}
    for name, doc in RECIPES.items():
        assert doc["machine"] in known, (name, doc["machine"])
        assert doc["type"] == "unit_operations:machine_recipe", name
    assert len(RECIPES) == 7, len(RECIPES)
    n = 0
    for name in sorted(out_docs):
        if write_if_changed(name, out_docs[name]):
            n += 1
    print("machining recipes: %d machine_recipe + %d console crafts + %d tool crafts + %d coolant; written %d"
          % (len(RECIPES), len(CONSOLE_CRAFTS), len(TOOL_CRAFTS), len(COOLANT_RECIPE), n))


if __name__ == "__main__":
    main()
