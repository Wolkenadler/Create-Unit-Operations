#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_transistor_computer_assets.py —— 晶体管计算机（第二批 · 主机本体）资产 / 配方 / 语言键生成器

输入：工具/transistor_tex/*.png（16×16 颜色候选贴图；概念稿 TEX 抽出，受 git 跟踪）
输出（全部落到 src/main/resources 下，幂等）：
  · assets/unit_operations/textures/block/<block>_{front,side,top,back}.png × 7 方块
  · assets/unit_operations/textures/item/{blank_punch_card,spent_punch_card}.png
  · assets/unit_operations/blockstates/<block>.json × 7（facing 四向：y 0/90/180/270）
  · assets/unit_operations/models/block/<block>.json × 7（cube：north=front / south=back /
    east=west=side / up=top / down=back）
  · assets/unit_operations/models/item/<block>.json × 7 + 两张卡片（item/generated）
  · data/unit_operations/loot_table/blocks/<block>.json × 7（掉落自身）
  · data/unit_operations/recipe/{craft_transistor_* ×7, blank_punch_card, recycle_spent_punch_card}
  · assets/unit_operations/lang/{zh_cn,en_us}.json 追加新键（已存在则跳过）

跑法：python 工具/gen_transistor_computer_assets.py
只写上面这些资源；不改 Java。
"""
import json
import os
import shutil
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEX_SRC = os.path.join(HERE, "transistor_tex")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
NS = "unit_operations"

# (block id, 贴图短名, {front, side, top, back 来源文件})
BLOCKS = [
    ("transistor_computer_terminal", {"front": "term", "side": "frame", "top": "term_top", "back": "frame"}),
    ("transistor_cpu_cabinet", {"front": "cpu_a", "side": "cpu_b", "top": "cpu_top", "back": "frame"}),
    ("transistor_storage_cabinet", {"front": "storage", "side": "storage", "top": "storage_top", "back": "storage"}),
    ("transistor_tape_drive", {"front": "tape", "side": "tape", "top": "tape_top", "back": "tape"}),
    ("transistor_psu_cabinet", {"front": "power", "side": "power", "top": "power_top", "back": "power"}),
    ("transistor_card_reader", {"front": "card", "side": "card", "top": "card_top", "back": "card"}),
    ("transistor_cooling_fan", {"front": "cool_b_front", "side": "cool_b_side", "top": "cool_b_top", "back": "cool_b_back"}),
]

ITEMS = [
    ("blank_punch_card", "ico_blank"),
    ("spent_punch_card", "ico_spent"),
]

# 配方（9 条）—— 与预览 预览/晶体管计算机-实装-20261226 一致
MECH = "create:mechanical_crafting"
RECIPES = {
    # 2026-12-28 前期生存 P0（H5 主机减负）：7 条配方原料/图案按用户拍板下调；
    # 主机布局 / 方块 / 蓝图 / 主机规格不变（全树材质 ≈ 234 铁板 / 64 电子管 / 428 铜板 / 28 黄铜）。
    "craft_transistor_computer_terminal": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": NS + ":v4_screen"}, "C": {"item": "create:copper_sheet"},
            "P": {"item": "create:electron_tube"}, "H": {"item": NS + ":v4_cabinet_brick"},
            "M": {"item": "create:copper_sheet"}, "A": {"item": "create:precision_mechanism"},
        },
        "pattern": ["SCS", "PHP", "MAM"],
        "result": {"count": 1, "id": NS + ":transistor_computer_terminal"},
        "show_notification": False,
    },
    "craft_transistor_cpu_cabinet": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "E": {"item": "create:electron_tube"},
            "P": {"item": "create:copper_sheet"}, "C": {"item": "minecraft:redstone"},
        },
        "pattern": ["S E", "PCP", "   "],
        "result": {"count": 4, "id": NS + ":transistor_cpu_cabinet"},
        "show_notification": False,
    },
    "craft_transistor_storage_cabinet": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "P": {"item": "create:copper_sheet"},
            "C": {"item": "minecraft:redstone"},
        },
        # 2026-12-29 配方冲突修复：原图案与 craft_transistor_card_reader 全同（同材料同图案不同产物）
        "pattern": ["PCP", "   ", "S  "],
        "result": {"count": 4, "id": NS + ":transistor_storage_cabinet"},
        "show_notification": False,
    },
    "craft_transistor_tape_drive": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "B": {"item": "create:brass_sheet"},
            "C": {"item": "create:electron_tube"},
        },
        "pattern": ["   ", "BCB", "S  "],
        "result": {"count": 4, "id": NS + ":transistor_tape_drive"},
        "show_notification": False,
    },
    "craft_transistor_psu_cabinet": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"},
            "W": {"item": "createaddition:copper_wire"},
        },
        "pattern": ["   ", "CWC", "S  "],
        "result": {"count": 4, "id": NS + ":transistor_psu_cabinet"},
        "show_notification": False,
    },
    "craft_transistor_card_reader": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "P": {"item": "create:copper_sheet"},
            "C": {"item": "minecraft:redstone"},
        },
        "pattern": ["   ", "PCP", "S  "],
        "result": {"count": 4, "id": NS + ":transistor_card_reader"},
        "show_notification": False,
    },
    "craft_transistor_cooling_fan": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"},
            "C": {"item": "create:propeller"},
        },
        "pattern": ["   ", "ACA", "S  "],
        "result": {"count": 4, "id": NS + ":transistor_cooling_fan"},
        "show_notification": False,
    },
    "blank_punch_card": {
        "type": "minecraft:crafting_shapeless",
        "ingredients": [{"item": "minecraft:paper"}, {"item": "minecraft:redstone"},
                        {"item": "minecraft:copper_ingot"}],
        "result": {"count": 4, "id": NS + ":blank_punch_card"},
    },
    "recycle_spent_punch_card": {
        "type": "minecraft:crafting_shapeless",
        "ingredients": [{"item": NS + ":spent_punch_card"}] * 4,
        "result": {"count": 1, "id": "minecraft:paper"},
    },
}

# 语言键（键 → [zh, en]）
LANG = {
    "block.unit_operations.transistor_computer_terminal": ["晶体管计算机终端", "Transistor Computer Terminal"],
    "block.unit_operations.transistor_cpu_cabinet": ["晶体管 CPU 柜", "Transistor CPU Cabinet"],
    "block.unit_operations.transistor_storage_cabinet": ["晶体管存储柜", "Transistor Storage Cabinet"],
    "block.unit_operations.transistor_tape_drive": ["晶体管磁带机", "Transistor Tape Drive"],
    "block.unit_operations.transistor_psu_cabinet": ["晶体管电源柜", "Transistor Power Cabinet"],
    "block.unit_operations.transistor_card_reader": ["晶体管读卡机", "Transistor Card Reader"],
    "block.unit_operations.transistor_cooling_fan": ["晶体管冷却风扇", "Transistor Cooling Fan"],
    "item.unit_operations.blank_punch_card": ["空白打孔卡", "Blank Punch Card"],
    "item.unit_operations.spent_punch_card": ["废打孔卡", "Spent Punch Card"],
    "tooltip.unit_operations.transistor_computer.pending": ["结构核对中…", "Checking structure..."],
    "tooltip.unit_operations.transistor_computer.formed": [
        "已成型（CPU %s · 存储 %s · 电源 %s · 冷却 %s 列）",
        "Formed (CPU %s · Storage %s · Power %s · Cooling %s columns)"],
    "tooltip.unit_operations.transistor_computer.missing": [
        "结构不完整（缺 %s 格）", "Incomplete structure (%s missing)"],
    "tooltip.unit_operations.transistor_computer.energy": ["FE 缓冲：%s / %s", "FE buffer: %s / %s"],
    "tooltip.unit_operations.transistor_computer.thermal": ["温度：%s / %s °C", "Temperature: %s / %s °C"],
    "tooltip.unit_operations.transistor_computer.active": [
        "正在研究：%s %s%%", "Researching: %s %s%%"],
    "tooltip.unit_operations.transistor_computer.idle": [
        "空闲（研究队列为空）", "Idle (research queue empty)"],
    "tooltip.unit_operations.transistor_computer.queue": ["研究队列：%s / %s", "Queue: %s / %s"],
    "tooltip.unit_operations.transistor_computer.fault.no_card": ["停机：缺卡", "Halted: no cards"],
    "tooltip.unit_operations.transistor_computer.fault.no_power": ["停机：缺电", "Halted: no power"],
    "tooltip.unit_operations.transistor_computer.fault.overheat": ["停机：过热", "Halted: overheat"],
    "tooltip.unit_operations.transistor_computer.fault.none": ["停机", "Halted"],
    "message.unit_operations.research_terminal.root_done": [
        "基础计算 已完成：研究终端已就绪", "Basic Computing completed: research terminal online"],
    "gui.unit_operations.research_terminal.title": ["RESEARCH TERMINAL", "RESEARCH TERMINAL"],
    "gui.unit_operations.research_terminal.subtitle": ["晶体管主机 · 世界共享", "Transistor Host · World Shared"],
    "gui.unit_operations.research_terminal.zoom.out": ["-", "-"],
    "gui.unit_operations.research_terminal.zoom.in": ["+", "+"],
    "gui.unit_operations.research_terminal.zoom.fit": ["全", "Fit"],
    "gui.unit_operations.research_terminal.zoom.focus": ["聚", "Focus"],
    "gui.unit_operations.research_terminal.stage.all": ["全部", "All"],
    "gui.unit_operations.research_terminal.state.done": ["已完成", "Done"],
    "gui.unit_operations.research_terminal.state.doing": ["研究中 %s%%", "Researching %s%%"],
    "gui.unit_operations.research_terminal.state.queued": ["排队中", "Queued"],
    "gui.unit_operations.research_terminal.state.ready": ["可研究", "Available"],
    "gui.unit_operations.research_terminal.state.locked": ["锁定", "Locked"],
    "gui.unit_operations.research_terminal.state.empty": ["空槽", "empty"],
    "gui.unit_operations.research_terminal.state.waiting": ["等待", "waiting"],
    "gui.unit_operations.research_terminal.state.head_ready": ["就绪", "ready"],
    "gui.unit_operations.research_terminal.detail.pre_root": ["— 起点", "— Start"],
    "gui.unit_operations.research_terminal.label.pre": ["前置", "Prereq"],
    "gui.unit_operations.research_terminal.label.cost": ["成本", "Cost"],
    "gui.unit_operations.research_terminal.cost.cards": [" 卡", " cards"],
    "gui.unit_operations.research_terminal.label.sample": ["样件", "Sample"],
    "gui.unit_operations.research_terminal.label.unlock_count": ["解锁 %s 条", "%s recipes"],
    "gui.unit_operations.research_terminal.btn.done": ["已完成 ✓", "Done ✓"],
    "gui.unit_operations.research_terminal.btn.doing": ["研究中 %s%%", "Researching %s%%"],
    "gui.unit_operations.research_terminal.btn.paused": ["停机：%s", "Halted: %s"],
    "gui.unit_operations.research_terminal.btn.dequeue": ["移出队列", "Remove from queue"],
    "gui.unit_operations.research_terminal.btn.enqueue": ["加入研究队列", "Add to research queue"],
    "gui.unit_operations.research_terminal.btn.locked": ["锁定 · 缺前置", "Locked · missing prereq"],
    "gui.unit_operations.research_terminal.status.fe": ["FE 储能 %s / %s", "FE %s / %s"],
    "gui.unit_operations.research_terminal.status.cards": ["卡槽 %s 空白 · %s 废卡", "Cards %s blank · %s spent"],
    "gui.unit_operations.research_terminal.status.temp": ["温度 %s / %s °C", "Temp %s / %s °C"],
    "gui.unit_operations.research_terminal.fault.no_card": ["缺卡", "No cards"],
    "gui.unit_operations.research_terminal.fault.no_power": ["缺电", "No power"],
    "gui.unit_operations.research_terminal.fault.overheat": ["过热", "Overheat"],
    "gui.unit_operations.research_terminal.fault.prereq": ["前置未完成", "Prerequisite missing"],
    "gui.unit_operations.research_terminal.fault.queue_full": ["队列满", "Queue full"],
    "gui.unit_operations.research_terminal.log.rejected": ["入队被拒：%s", "Rejected: %s"],
    "gui.unit_operations.research_terminal.log.fault": ["停机：%s（队首任务）", "Halted: %s (queue head)"],
    "gui.unit_operations.research_terminal.log.researching": [
        "研究中：%s %s%% · 队列 %s / %s", "Researching: %s %s%% · queue %s / %s"],
    "gui.unit_operations.research_terminal.log.ready": [
        "就绪：可研究 %s 个", "Ready: %s available"],
    "gui.unit_operations.research_terminal.log.hint": [
        "左键选节点 · 拖动平移 · 滚轮缩放 · 右键终端打开",
        "Click node · drag to pan · scroll to zoom · right-click terminal to open"],
    "gui.unit_operations.research_terminal.tooltip.cost": [
        "成本 %s 卡 · %s FE · %s s", "Cost %s cards · %s FE · %s s"],
}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def main():
    changed = 0

    # 1) 贴图
    for block, faces in BLOCKS:
        for face, src in faces.items():
            src_path = os.path.join(TEX_SRC, src + ".png")
            if not os.path.exists(src_path):
                raise SystemExit("缺少贴图源：%s" % src_path)
            dst = os.path.join(ASSETS, "textures", "block", "%s_%s.png" % (block, face))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            old = open(dst, "rb").read() if os.path.exists(dst) else None
            new = open(src_path, "rb").read()
            if old != new:
                open(dst, "wb").write(new)
                changed += 1
    for item, src in ITEMS:
        dst = os.path.join(ASSETS, "textures", "item", item + ".png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        new = open(os.path.join(TEX_SRC, src + ".png"), "rb").read()
        old = open(dst, "rb").read() if os.path.exists(dst) else None
        if old != new:
            open(dst, "wb").write(new)
            changed += 1

    # 2) blockstate / 模型 / 掉落表
    for block, _ in BLOCKS:
        bs = {"variants": {}}
        for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
            bs["variants"]["facing=" + facing] = {"model": "%s:block/%s" % (NS, block), "y": y}
        changed += write(os.path.join(ASSETS, "blockstates", block + ".json"),
                         json.dumps(bs, ensure_ascii=False, indent=2) + "\n")

        def tex(face):
            return "%s:block/%s_%s" % (NS, block, face)
        model = {
            "parent": "block/block",
            "textures": {
                "particle": tex("front"),
                "north": tex("front"), "south": tex("back"),
                "east": tex("side"), "west": tex("side"),
                "up": tex("top"), "down": tex("back"),
            },
            "elements": [{
                "from": [0, 0, 0], "to": [16, 16, 16],
                "faces": {f: {"uv": [0, 0, 16, 16], "texture": "#" + f}
                          for f in ("north", "south", "east", "west", "up", "down")},
            }],
        }
        changed += write(os.path.join(ASSETS, "models", "block", block + ".json"),
                         json.dumps(model, ensure_ascii=False, indent=2) + "\n")
        changed += write(os.path.join(ASSETS, "models", "item", block + ".json"),
                         json.dumps({"parent": "%s:block/%s" % (NS, block)}, ensure_ascii=False, indent=2) + "\n")
        loot = {
            "type": "minecraft:block",
            "pools": [{
                "rolls": 1, "bonus_rolls": 0,
                "entries": [{"type": "minecraft:item", "name": "%s:%s" % (NS, block)}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }],
        }
        changed += write(os.path.join(DATA, "loot_table", "blocks", block + ".json"),
                         json.dumps(loot, ensure_ascii=False, indent=2) + "\n")

    # 3) 两张卡片的物品模型
    for item, _ in ITEMS:
        m = {"parent": "item/generated", "textures": {"layer0": "%s:item/%s" % (NS, item)}}
        changed += write(os.path.join(ASSETS, "models", "item", item + ".json"),
                         json.dumps(m, ensure_ascii=False, indent=2) + "\n")

    # 4) 配方
    for rid, obj in RECIPES.items():
        changed += write(os.path.join(DATA, "recipe", rid + ".json"),
                         json.dumps(obj, ensure_ascii=False, indent=2) + "\n")

    # 5) 语言键（追加到两个 lang 的末尾；已存在的键跳过）
    for lang_file, idx in (("zh_cn.json", 0), ("en_us.json", 1)):
        path = os.path.join(ASSETS, "lang", lang_file)
        doc = json.loads(open(path, encoding="utf-8").read())
        add = {k: v[idx] for k, v in LANG.items() if k not in doc}
        if not add:
            print("%s: 无新键" % lang_file)
            continue
        text = open(path, encoding="utf-8").read().rstrip()
        if not text.endswith("}"):
            raise SystemExit("lang 文件格式异常：%s" % path)
        body = text[:-1].rstrip()
        lines = [json.dumps(k, ensure_ascii=False) + ": " + json.dumps(v, ensure_ascii=False)
                 for k, v in add.items()]
        new_text = body + ",\n  " + ",\n  ".join(lines) + "\n}\n"
        json.loads(new_text)  # 语法自检
        changed += write(path, new_text)
        print("%s: 追加 %d 键" % (lang_file, len(add)))

    print("=" * 68)
    print("晶体管计算机资产生成完成：变更 %d 个文件" % changed)
    print("方块 7 · 贴图 %d · 掉落表 7 · 物品模型 9 · 配方 %d · 语言键 %d"
          % (len(BLOCKS) * 4 + len(ITEMS), len(RECIPES), len(LANG)))


if __name__ == "__main__":
    main()
