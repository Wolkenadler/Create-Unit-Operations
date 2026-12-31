#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_machine_construction.py -- 通用件实装第一刀（pilot）的资产生成器。

产物（只新增 machine_plinth 一组，不碰现有 30 件结构件的任何资产）：
  * assets/unit_operations/blockstates/machine_plinth.json
      3 palette × 4 facing = 12 变体；y = 0/90/180/270；无 "" 兜底键。
      palette=neutral -> block/machine_plinth_neutral
      palette=clean   -> block/plinth（🔴 直接复用现有 plinth 模型）
      palette=steel   -> block/machine_plinth_steel
  * assets/unit_operations/models/block/machine_plinth_neutral.json
  * assets/unit_operations/models/block/machine_plinth_steel.json
      两个都是 parent = unit_operations:block/plinth，只覆盖 #0 贴图变量
      ⇒ 几何逐字复用现有 plinth 模型（不复制 element，不改旧模型）。
  * assets/unit_operations/models/item/machine_plinth.json
  * assets/unit_operations/textures/block/machine_plinth_neutral.png（16×16 中性灰/白）
  * data/unit_operations/loot_table/blocks/machine_plinth.json

用法（工程根目录）：
    python 工具/gen_machine_construction.py            # 写盘
    python 工具/gen_machine_construction.py --check    # 只打印，不落盘
"""

import json
import os
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")

BLOCK_ID = "machine_plinth"
BASE_MODEL = "unit_operations:block/plinth"
NEUTRAL_MODEL = "unit_operations:block/machine_plinth_neutral"
STEEL_MODEL = "unit_operations:block/machine_plinth_steel"

FACINGS = [("north", 0), ("east", 90), ("south", 180), ("west", 270)]
PALETTES = [
    ("neutral", NEUTRAL_MODEL),
    ("clean", BASE_MODEL),
    ("steel", STEEL_MODEL),
]

# 中性 palette 的 3 个平涂色阶（中性灰 / 白；不偏蓝、不偏黄）。
NEUTRAL_BASE = (208, 210, 212)
NEUTRAL_EDGE = (158, 161, 164)
NEUTRAL_LINE = (232, 234, 236)


def blockstate():
    variants = {}
    for palette, model in PALETTES:
        for facing, y in FACINGS:
            variants["facing=%s,palette=%s" % (facing, palette)] = {
                "model": model,
                "y": y,
            }
    return {"variants": variants}


def child_model(texture):
    """parent = 现有 plinth 模型；只覆盖 #0 与 particle。"""
    return {
        "parent": BASE_MODEL,
        "textures": {
            "0": texture,
            "particle": texture,
        },
    }


def item_model():
    return {"parent": NEUTRAL_MODEL}


def loot_table():
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{
                "type": "minecraft:item",
                "name": "unit_operations:%s" % BLOCK_ID,
            }],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def make_neutral_texture():
    """16×16 中性灰 / 白：平涂 + 1px 暗边 + 一道横向结构线（亮/暗各 1px）。"""
    from PIL import Image
    img = Image.new("RGB", (16, 16), NEUTRAL_BASE)
    px = img.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = NEUTRAL_BASE
    # 四边 1px 暗边（读作一块独立的结构件，而不是满格方块）。
    for i in range(16):
        px[i, 0] = NEUTRAL_EDGE
        px[i, 15] = NEUTRAL_EDGE
        px[0, i] = NEUTRAL_EDGE
        px[15, i] = NEUTRAL_EDGE
    # 一道横向结构线（与现有 iron_beam / steel_shell 的 1px 结构线同语言）。
    for x in range(1, 15):
        px[x, 7] = NEUTRAL_LINE
        px[x, 8] = NEUTRAL_EDGE
    return img


def write_json(path, obj, check_only):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    if check_only:
        print("=== %s ===" % rel)
        print(text)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote %s" % rel)


def write_png(path, image, check_only):
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    if check_only:
        print("=== %s === %dx%d" % (rel, image.width, image.height))
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path)
    print("wrote %s" % rel)


def main():
    check_only = "--check" in sys.argv

    base = os.path.join(ASSETS, "models", "block", "plinth.json")
    if not os.path.isfile(base):
        print("[ERROR] 找不到复用的基础模型：%s" % base)
        return 2

    write_json(os.path.join(ASSETS, "blockstates", "%s.json" % BLOCK_ID),
               blockstate(), check_only)
    write_json(os.path.join(ASSETS, "models", "block", "%s_neutral.json" % BLOCK_ID),
               child_model("unit_operations:block/machine_plinth_neutral"), check_only)
    write_json(os.path.join(ASSETS, "models", "block", "%s_steel.json" % BLOCK_ID),
               child_model("unit_operations:block/steel_shell"), check_only)
    write_json(os.path.join(ASSETS, "models", "item", "%s.json" % BLOCK_ID),
               item_model(), check_only)
    write_json(os.path.join(DATA, "loot_table", "blocks", "%s.json" % BLOCK_ID),
               loot_table(), check_only)
    write_png(os.path.join(ASSETS, "textures", "block", "machine_plinth_neutral.png"),
              make_neutral_texture(), check_only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
