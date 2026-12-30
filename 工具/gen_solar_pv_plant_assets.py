#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_solar_pv_plant_assets.py —— 太阳能光伏电站（solar_pv_plant）中控台 / 机器资源写口（2026-12-29）。

  · machine_console_solar_pv_plant（太阳能光伏电站中控台）：blockstate 4 facing × 3 palette = 12 变体，
    复用既有控制台模型 unit_operations:block/machine_console_{neutral,clean,steel} + 物品模型 parent neutral；
  · 掉落表（掉自身）；
  · lang（block/item 中英 + 简化面板 gui.* / 护目镜与潜行右键 tooltip.* 键）；
  · pickaxe 标签并入（中控台 + 3 件 v5s_spv_* 专属件；幂等）。

3 件专属件 v5s_spv_* 的方块模型 / 贴图 / 方块状态 / 掉落表由 工具/gen_v5_blocks_assets.py 生成
（阶段 1 已完成）。

跑法：python 工具/gen_solar_pv_plant_assets.py
"""
import io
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
ITEM_MODELDIR = os.path.join(ASSETS, "models", "item")
BLOCKSTATEDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
LANGDIR = os.path.join(ASSETS, "lang")
PICKAXE_TAG = os.path.join(ROOT, "src", "main", "resources", "data", "minecraft",
                           "tags", "block", "mineable", "pickaxe.json")

FACINGS = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
PALETTES = ("neutral", "clean", "steel")

SPV_V5_IDS = (
    "v5s_spv_panel", "v5s_spv_panel_end", "v5s_spv_trestle",
)

NAMES = {
    "machine_console_solar_pv_plant": (
        "太阳能光伏电站中控台", "Solar Photovoltaic Power Plant Console"),
}

GUI = "gui.unit_operations.solar_pv_plant."
TIP = "tooltip.unit_operations.solar_pv_plant."

GUI_ZH = {
    GUI + "title": "太阳能光伏电站  中控台",
    GUI + "power_label": "当前发电量",
    GUI + "power_unit": "FE/t",
    GUI + "battery_label": "内置电池",
    GUI + "state.unformed": "未成型",
    GUI + "state.occluded": "遮挡",
    GUI + "state.night": "夜间",
    GUI + "state.fe_full": "缓冲满",
    GUI + "state.running": "运行中",
    GUI + "state.noon": "运行中 · 正午峰值",
}

GUI_EN = {
    GUI + "title": "SOLAR PV PLANT CONSOLE",
    GUI + "power_label": "Current output",
    GUI + "power_unit": "FE/t",
    GUI + "battery_label": "Internal battery",
    GUI + "state.unformed": "Unformed",
    GUI + "state.occluded": "Occluded",
    GUI + "state.night": "Night",
    GUI + "state.fe_full": "Buffer full",
    GUI + "state.running": "Running",
    GUI + "state.noon": "Running · Noon peak",
}

TIP_ZH = {
    TIP + "title": "太阳能光伏电站",
    TIP + "time": " 时间: %s",
    TIP + "power": " 当前发电量: %s FE/t（峰值 %s）",
    TIP + "energy": " 内置电池: %s / %s FE",
    TIP + "status": " 状态: %s",
    TIP + "status.pending": "待校验",
    TIP + "status_component.pending": "太阳能光伏电站：待校验结构",
    TIP + "status_component.unformed": "太阳能光伏电站：未成型（对不上 %s 格）",
    TIP + "status_component.formed": "太阳能光伏电站：%s（当前发电量 %s FE/t，内置电池 %s/%s FE，状态 %s）",
}

TIP_EN = {
    TIP + "title": "Solar Photovoltaic Power Plant",
    TIP + "time": " Time: %s",
    TIP + "power": " Output: %s FE/t (peak %s)",
    TIP + "energy": " Internal battery: %s / %s FE",
    TIP + "status": " Status: %s",
    TIP + "status.pending": "Checking",
    TIP + "status_component.pending": "Solar PV Power Plant: checking structure",
    TIP + "status_component.unformed": "Solar PV Power Plant: unformed (%s mismatched cells)",
    TIP + "status_component.formed": "Solar PV Power Plant: %s (output %s FE/t, internal battery %s/%s FE, status %s)",
}


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def loot_table(bid):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + bid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def lang_append(raw, entries):
    """只在 raw 末尾 `}` 前插入缺失键，保留既有字节不动；返回 (new_text, added_keys)。"""
    data = json.loads(raw)
    missing = [(k, v) for k, v in entries if k not in data]
    if not missing:
        return raw, []
    stripped = raw.rstrip()
    assert stripped.endswith("}"), "lang 文件应以 } 结尾"
    body = stripped[:-1].rstrip()
    sep = "" if body.endswith("{") else ","
    lines = ["  %s: %s" % (json.dumps(k, ensure_ascii=False), json.dumps(v, ensure_ascii=False))
             for k, v in missing]
    new_text = body + sep + "\n" + ",\n".join(lines) + "\n}\n"
    assert json.loads(new_text) == dict(data, **dict(missing))
    return new_text, [k for k, _ in missing]


def build():
    files = {}
    cid = "machine_console_solar_pv_plant"
    # 2026-12-30：中控台 blockstate/item 模型让位给唯一生成器 gen_console_terminal_assets
    import gen_console_terminal_assets as CT
    _mid = cid[len("machine_console_"):]
    files[os.path.join(BLOCKSTATEDIR, cid + ".json")] = json_bytes(CT.blockstate(_mid))
    files[os.path.join(ITEM_MODELDIR, cid + ".json")] = json_bytes(CT.item_model(_mid))
    files[os.path.join(LOOTDIR, cid + ".json")] = json_bytes(loot_table(cid))

    lang = {"zh_cn.json": [], "en_us.json": []}
    for bid, (zh, en) in NAMES.items():
        for fn, val in (("zh_cn.json", zh), ("en_us.json", en)):
            lang[fn].append(("block.unit_operations." + bid, val))
            lang[fn].append(("item.unit_operations." + bid, val))
    for k, v in GUI_ZH.items():
        lang["zh_cn.json"].append((k, v))
    for k, v in GUI_EN.items():
        lang["en_us.json"].append((k, v))
    for k, v in TIP_ZH.items():
        lang["zh_cn.json"].append((k, v))
    for k, v in TIP_EN.items():
        lang["en_us.json"].append((k, v))
    assert set(GUI_ZH) == set(GUI_EN) and set(TIP_ZH) == set(TIP_EN)
    for lang_zh, lang_en in ((GUI_ZH, GUI_EN), (TIP_ZH, TIP_EN)):
        for k in lang_zh:
            assert lang_zh[k].count("%s") == lang_en[k].count("%s"), (k, lang_zh[k], lang_en[k])
    return files, lang


def write_if_changed(path, data):
    if os.path.isfile(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def main():
    files, lang = build()
    files2, lang2 = build()
    assert files == files2 and lang == lang2, "生成器非确定性"
    written = 0
    unchanged = 0
    for path in sorted(files):
        if write_if_changed(path, files[path]):
            written += 1
        else:
            unchanged += 1
    inserted = {}
    for fn, entries in lang.items():
        path = os.path.join(LANGDIR, fn)
        with io.open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        new_text, added = lang_append(raw, entries)
        if added:
            with io.open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new_text)
        inserted[fn] = added

    pdata = {"replace": False, "values": []}
    if os.path.isfile(PICKAXE_TAG):
        with io.open(PICKAXE_TAG, encoding="utf-8") as f:
            pdata = json.load(f)
    values = pdata.get("values") or []
    seen = set(values)
    p_changed = False
    for bid in list(NAMES) + list(SPV_V5_IDS):
        full = "unit_operations:" + bid
        if full not in seen:
            values.append(full)
            seen.add(full)
            p_changed = True
    pdata["values"] = values
    if p_changed:
        write_if_changed(PICKAXE_TAG, json_bytes(pdata))

    print("solar pv plant assets: %d files (%d written, %d unchanged); lang zh +%d en +%d; pickaxe %s"
          % (len(files), written, unchanged, len(inserted["zh_cn.json"]),
             len(inserted["en_us.json"]), "updated" if p_changed else "unchanged"))


if __name__ == "__main__":
    main()
