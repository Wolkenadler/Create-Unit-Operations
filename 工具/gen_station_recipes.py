#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链 F5 · **19 个工位方块的合成配方**生成器
================================================

设计稿 §一 的闭环要求：
  · 19 个通用单方块工位都要有机器本体配方（否则玩家拿不到）；
  · `mask_writer` 必须被**首块手搓 10μm 掩模版**门控 ——
    设计稿原话「用第一块 10μm 掩膜版，配合极其复杂结构，造出最基础的掩膜版制造机」。
    ⇒ 它的 5×5 机械合成里必须出现 `unit_operations:reticle_10um`。

本脚本只写 `src/main/resources/data/unit_operations/recipe/fab_station_<blockId>.json`，
类型统一为 `create:mechanical_crafting`（Create 6.0.10 的 5×5 / 3×3 工作台都认）。
其余 18 站用 Create 的 andesite_alloy / shaft / cogwheel / copper_casing /
brass_casing / precision_mechanism / electron_tube + 原版材料，保证在拿到首块掩模版
之前就能把上游工位搭起来。

跑法： python 工具/gen_station_recipes.py
退出码：0 = 全部写出；1 = 配置自检失败。
"""

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                          "unit_operations", "recipe")

# ── 材料缩写（全部是 Create 6.0.10 / 原版里存在的 id）────────────────────
KEY_ITEMS = {
    "A": "create:andesite_alloy",
    "S": "create:shaft",
    "C": "create:cogwheel",
    "K": "create:copper_casing",
    "B": "create:brass_casing",
    "P": "create:precision_mechanism",
    "E": "create:electron_tube",
    "T": "create:fluid_tank",
    "I": "minecraft:iron_block",
    "G": "minecraft:glass",
    "Q": "minecraft:quartz",
    "R": "minecraft:redstone",
    "L": "minecraft:blast_furnace",
    "V": "minecraft:cauldron",
    "D": "minecraft:diamond",
    "X": "unit_operations:reticle_10um",
}

# blockId -> (pattern, 用到的 key 字符)
STATIONS = {
    "arc_furnace": (["AKA", "KSK", "AHA"], "AKSH"),          # H 用 hopper
    "zone_refiner": (["ACA", "SPS", "ACA"], "ACSP"),
    "crystal_puller": (["AEA", "SPS", "AQA"], "AESPQ"),
    "wafer_saw": (["ASA", "SDS", "ASA"], "ASD"),
    "polisher": (["ACA", "SPS", "AIA"], "ACSPI"),
    "clean_station": (["AKA", "SVS", "AKA"], "AKSV"),
    "furnace_station": (["ALA", "SPS", "ALA"], "ALSP"),
    "spin_coater": (["AGA", "SPS", "AGA"], "AGSP"),
    "develop_station": (["AKA", "SVS", "AQA"], "AKSVQ"),
    "etch_station": (["AEA", "SPS", "AGA"], "AESPG"),
    "strip_station": (["AEA", "SVS", "AGA"], "AEVSG"),
    "inspect_station": (["AGA", "SES", "AGA"], "AGES"),
    "sputter_station": (["BEB", "SPS", "BEB"], "BESP"),
    "pellicle_station": (["ACA", "SPS", "ACA"], "ACSP"),
    "die_attacher": (["ASA", "SPS", "ASA"], "ASSP"),
    "wire_bonder": (["AEA", "SPS", "AEA"], "AESP"),
    "package_station": (["BIB", "SPS", "BIB"], "BISP"),
    "tester": (["AEA", "SPS", "AGA"], "AESPG"),
    # 🔴 门控：5×5 里的 X = reticle_10um（首块手搓掩模版）。
    "mask_writer": (["BPAPB", "PEQEP", "ARXRA", "PEQEP", "BPAPB"], "BPAQERX"),
}

# 个别站额外补上 hopper（arc_furnace 的 H）
EXTRA_KEYS = {"H": "minecraft:hopper"}


def build(block_id, pattern, key_chars):
    keys = {}
    for ch in key_chars:
        item = KEY_ITEMS.get(ch) or EXTRA_KEYS.get(ch)
        if item is None:
            raise RuntimeError("%s: key %r 没有对应物品" % (block_id, ch))
        keys[ch] = {"item": item}
    return {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": keys,
        "pattern": pattern,
        "result": {"count": 1, "id": "unit_operations:" + block_id},
        "show_notification": False,
    }


def main():
    if not os.path.isdir(RECIPE_DIR):
        print("[错误] 配方目录不存在：%s" % RECIPE_DIR)
        return 1
    if len(STATIONS) != 19:
        print("[错误] 工位数 = %d（应为 19）" % len(STATIONS))
        return 1
    if "mask_writer" not in STATIONS:
        print("[错误] 缺 mask_writer")
        return 1
    mw = STATIONS["mask_writer"][0]
    if not any("X" in row for row in mw):
        print("[错误] mask_writer 配方没有 reticle_10um 门控（X）")
        return 1

    for block_id, (pattern, key_chars) in STATIONS.items():
        width = len(pattern[0])
        if any(len(row) != width for row in pattern):
            print("[错误] %s 的 pattern 行宽不一致" % block_id)
            return 1
        used = {ch for row in pattern for ch in row if ch != " "}
        missing = used - set(key_chars)
        if missing:
            print("[错误] %s 的 pattern 用了未声明的 key：%s" % (block_id, sorted(missing)))
            return 1
        unused = set(key_chars) - used
        if unused:
            print("[错误] %s 声明了 pattern 未使用的 key：%s" % (block_id, sorted(unused)))
            return 1
        data = build(block_id, pattern, key_chars)
        path = os.path.join(RECIPE_DIR, "fab_station_%s.json" % block_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("写出 %s" % os.path.relpath(path, ROOT))
    print("共 %d 条工位合成配方（mask_writer 含 reticle_10um 门控）。" % len(STATIONS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
