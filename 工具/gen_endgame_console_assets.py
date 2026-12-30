#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_endgame_console_assets.py —— 终局奇观 6 台中控台方块资源生成器（2026-12-28）。

为 6 个中控台（machine_console_<mid>）生成与既有气体机器中控台逐格式一致的资源：
  · assets/unit_operations/blockstates/machine_console_<mid>.json   4 facing × 3 palette = 12 变体
  · assets/unit_operations/models/item/machine_console_<mid>.json   parent = block/machine_console_neutral
  · data/unit_operations/loot_table/blocks/machine_console_<mid>.json  掉回自己
  · assets/unit_operations/lang/{zh_cn,en_us}.json                  block/item 键 + 面板出液键（只插缺失键）
  · data/minecraft/tags/block/mineable/pickaxe.json                 并入 unit_operations:machine_console_<mid>

幂等：同内容不重写；只插缺失键，不改写既有内容。
跑法：python 工具/gen_endgame_console_assets.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
PICKAXE_TAG = os.path.join(ROOT, "src", "main", "resources", "data", "minecraft",
                           "tags", "block", "mineable", "pickaxe.json")

CONSOLES = [
    ("aggregation_field", "超固态物质聚合场中控台", "Aggregation Field Console"),
    ("molecular_reassembler", "分子重组仪中控台", "Molecular Reassembler Console"),
    ("void_distillation_tower", "虚空蒸馏塔中控台", "Void Distillation Tower Console"),
    ("bedrock_foundry", "基岩合金熔铸炉中控台", "Bedrock Foundry Console"),
    ("spatial_compressor", "空间压缩工厂中控台", "Spatial Compressor Console"),
    ("bedrock_forge", "基岩合金锻造台中控台", "Bedrock Forge Console"),
]

# 面板/护目镜新增的通用键（2 进 + 2 出液体罐显示用）
EXTRA_LANG = {
    "zh_cn.json": {
        "tooltip.unit_operations.gas_machine.output_fluid": "出液",
        "gui.unit_operations.machine_panel.fluid_out_fmt": "出液 %s",
    },
    "en_us.json": {
        "tooltip.unit_operations.gas_machine.output_fluid": "Fluid Out",
        "gui.unit_operations.machine_panel.fluid_out_fmt": "Fluid Out %s",
    },
}

PALETTES = ("neutral", "clean", "steel")
FACINGS = (("north", 0), ("east", 90), ("south", 180), ("west", 270))


def write_if_changed(path, text):
    cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
    if cur == text:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def blockstate(cid):
    # 2026-12-30：让位给唯一生成器 gen_console_terminal_assets —— 指向每台专属模型。
    import gen_console_terminal_assets as CT
    return json.dumps(CT.blockstate(cid[len("machine_console_"):]),
                      ensure_ascii=False, indent=2) + "\n"


def item_model(cid):
    import gen_console_terminal_assets as CT
    return json.dumps(CT.item_model(cid[len("machine_console_"):]),
                      ensure_ascii=False, indent=2) + "\n"


def loot_table(cid):
    return json.dumps({
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + cid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }, ensure_ascii=False, indent=2) + "\n"


def patch_lang(fname, idx):
    path = os.path.join(ASSETS, "lang", fname)
    s = open(path, encoding="utf-8").read()
    added = 0
    pairs = []
    for mid, zh, en in CONSOLES:
        cid = "machine_console_" + mid
        value = zh if idx == 1 else en
        for key in ("block.unit_operations." + cid, "item.unit_operations." + cid):
            pairs.append((key, value))
    for key, value in EXTRA_LANG[fname].items():
        pairs.append((key, value))
    for key, value in pairs:
        if ('"%s"' % key) in s:
            continue
        j = s.rstrip().rfind("}")
        prefix = s[:j].rstrip()
        if not prefix.endswith(","):
            prefix += ","
        s = prefix + '\n  "%s": "%s"\n' % (key, value) + s[j:]
        added += 1
    if added == 0:
        return 0, False
    json.loads(s)   # 写前自检：改完必须是合法 JSON
    changed = write_if_changed(path, s)
    return added, changed


def update_pickaxe_tag():
    data = {"replace": False, "values": []}
    if os.path.isfile(PICKAXE_TAG):
        data = json.load(open(PICKAXE_TAG, encoding="utf-8"))
    values = data.get("values") or []
    seen = set(values)
    changed = False
    for mid, _zh, _en in CONSOLES:
        full = "unit_operations:machine_console_" + mid
        if full not in seen:
            values.append(full)
            seen.add(full)
            changed = True
    data["values"] = values
    if changed:
        write_if_changed(PICKAXE_TAG, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return changed


def main():
    n = 0
    for mid, _zh, _en in CONSOLES:
        cid = "machine_console_" + mid
        outs = [
            (os.path.join(ASSETS, "blockstates", cid + ".json"), blockstate(cid)),
            (os.path.join(ASSETS, "models", "item", cid + ".json"), item_model(cid)),
            (os.path.join(DATA, "loot_table", "blocks", cid + ".json"), loot_table(cid)),
        ]
        for path, text in outs:
            if write_if_changed(path, text):
                n += 1
    z_add, z_ch = patch_lang("zh_cn.json", 1)
    e_add, e_ch = patch_lang("en_us.json", 2)
    p_ch = update_pickaxe_tag()
    print("endgame console assets: wrote %d files; lang zh +%d en +%d; pickaxe %s"
          % (n, z_add, e_add, "updated" if p_ch else "unchanged"))


if __name__ == "__main__":
    main()
