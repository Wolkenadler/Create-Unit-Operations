#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_fuel_cell_plant_assets.py —— 氢氧燃料电池发电机组（fuel_cell_plant）非 v5 方块资源唯一写口（2026-12-29）。

  · machine_console_fuel_cell_plant（氢氧燃料电池发电机组中控台）：blockstate 4 facing × 3 palette = 12 变体，
    复用既有控制台模型 unit_operations:block/machine_console_{neutral,clean,steel} + 物品模型 parent neutral；
  · 掉落表（掉自身）；
  · lang（block/item 中英 + 专用面板 gui.* / 护目镜 tooltip.* 键）；
  · pickaxe 标签并入（中控台 + 15 件 v5s_fcp_* 专属件；幂等）。

15 件专属件 v5s_fcp_* 的方块模型 / 贴图 / 方块状态 / 掉落表由 工具/gen_v5_blocks_assets.py 生成
（预览/新一系-氢氧燃料电池-20261229 已在 工具/v5_textures.py 的 SPECIAL_BASES 收录）。

跑法：python 工具/gen_fuel_cell_plant_assets.py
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

FCP_V5_IDS = (
    "v5s_fcp_stack", "v5s_fcp_stack_top", "v5s_fcp_humidifier", "v5s_fcp_separator",
    "v5s_fcp_inverter", "v5s_fcp_h2_tank", "v5s_fcp_o2_tank", "v5s_fcp_cooling_fan",
    "v5s_fcp_tank_cap", "v5s_fcp_radiator", "v5s_fcp_regulator", "v5s_fcp_exhaust",
    "v5s_fcp_water_tank", "v5s_fcp_dc_box", "v5s_fcp_compressor",
)

NAMES = {
    "machine_console_fuel_cell_plant": (
        "氢氧燃料电池发电机组中控台", "Hydrogen-Oxygen Fuel Cell Plant Console"),
}

GUI = "gui.unit_operations.fuel_cell_plant."
TIP = "tooltip.unit_operations.fuel_cell_plant."

GUI_ZH = {
    GUI + "title": "氢氧燃料电池发电机组  FUEL CELL PLANT",
    GUI + "footer": "UNIT OPERATIONS · 氢氧燃料电池发电机组",
    GUI + "status.prefix": "状态：%s",
    GUI + "status.unformed": "未成型（对不上 %s 格）",
    GUI + "status.no_h2": "缺氢 · H2 %s mB",
    GUI + "status.no_o2": "缺氧 · O2 %s mB",
    GUI + "status.water_full": "水满 · 水罐 %s mB",
    GUI + "status.fe_full": "FE 满 · 缓冲 %s FE",
    GUI + "status.no_stress": "应力不足 · %s RPM",
    GUI + "status.running": "运行中 · u=%s/%s",
    GUI + "status.full": "满功率 · u=%s/%s",
    GUI + "structure.pending": "待校验结构",
    GUI + "state.unformed": "未成型",
    GUI + "state.no_h2": "缺氢",
    GUI + "state.no_o2": "缺氧",
    GUI + "state.water_full": "水满",
    GUI + "state.fe_full": "FE 满",
    GUI + "state.no_stress": "应力不足",
    GUI + "state.running": "运行中",
    GUI + "state.full": "满功率",
    GUI + "energy_buffer": "FE 缓冲",
    GUI + "power_now": "当前功率 %s FE/t",
    GUI + "power_rated": "满功率 %s FE/t",
    GUI + "stack_bar": "电堆 %s%%",
    GUI + "units_right": "u = %s / %s",
    GUI + "h2_tank": "H2 罐",
    GUI + "o2_tank": "O2 罐",
    GUI + "water_tank": "副产水罐",
    GUI + "stress": "应力",
    GUI + "stress_right": "%s RPM · %s / %s SU",
    GUI + "hint1": "2 H2 + O2 → 2 H2O + 16 FE · 8 FE/mB H2",
    GUI + "hint2": "电解往返 62.5% · 满功率产水 2,048 mB/t",
}

GUI_EN = {
    GUI + "title": "HYDROGEN-OXYGEN FUEL CELL POWER PLANT",
    GUI + "footer": "UNIT OPERATIONS · FUEL CELL PLANT",
    GUI + "status.prefix": "Status: %s",
    GUI + "status.unformed": "Unformed (%s mismatched cells)",
    GUI + "status.no_h2": "No hydrogen · H2 %s mB",
    GUI + "status.no_o2": "No oxygen · O2 %s mB",
    GUI + "status.water_full": "Water full · tank %s mB",
    GUI + "status.fe_full": "FE full · buffer %s FE",
    GUI + "status.no_stress": "No stress · %s RPM",
    GUI + "status.running": "Running · u=%s/%s",
    GUI + "status.full": "Full power · u=%s/%s",
    GUI + "structure.pending": "Checking structure",
    GUI + "state.unformed": "Unformed",
    GUI + "state.no_h2": "No hydrogen",
    GUI + "state.no_o2": "No oxygen",
    GUI + "state.water_full": "Water full",
    GUI + "state.fe_full": "FE full",
    GUI + "state.no_stress": "No stress",
    GUI + "state.running": "Running",
    GUI + "state.full": "Full power",
    GUI + "energy_buffer": "FE buffer",
    GUI + "power_now": "Output %s FE/t",
    GUI + "power_rated": "Max %s FE/t",
    GUI + "stack_bar": "Stack %s%%",
    GUI + "units_right": "u = %s / %s",
    GUI + "h2_tank": "H2 tank",
    GUI + "o2_tank": "O2 tank",
    GUI + "water_tank": "Water tank",
    GUI + "stress": "Stress",
    GUI + "stress_right": "%s RPM · %s / %s SU",
    GUI + "hint1": "2 H2 + O2 → 2 H2O + 16 FE · 8 FE/mB H2",
    GUI + "hint2": "Electrolysis round trip 62.5% · 2,048 mB/t water at full power",
}

TIP_ZH = {
    TIP + "title": "氢氧燃料电池发电机组",
    TIP + "energy": " FE: %s / %s",
    TIP + "power": " 当前功率: %s FE/t（上限 %s）",
    TIP + "h2": " H2: %s / %s mB",
    TIP + "o2": " O2: %s / %s mB",
    TIP + "water": " 副产水: %s / %s mB",
    TIP + "stress": " 应力: %s RPM · %s / %s SU",
    TIP + "status": " 状态: %s",
    TIP + "status.pending": "待校验",
    TIP + "status_component.pending": "氢氧燃料电池发电机组：待校验结构",
    TIP + "status_component.unformed": "氢氧燃料电池发电机组：未成型（对不上 %s 格）",
    TIP + "status_component.formed": "氢氧燃料电池发电机组：%s（FE %s/%s，H2 %s/%s mB，O2 %s/%s mB，水 %s/%s mB）",
}

TIP_EN = {
    TIP + "title": "Hydrogen-Oxygen Fuel Cell Power Plant",
    TIP + "energy": " FE: %s / %s",
    TIP + "power": " Power: %s FE/t (max %s)",
    TIP + "h2": " H2: %s / %s mB",
    TIP + "o2": " O2: %s / %s mB",
    TIP + "water": " Water: %s / %s mB",
    TIP + "stress": " Stress: %s RPM · %s / %s SU",
    TIP + "status": " Status: %s",
    TIP + "status.pending": "Checking",
    TIP + "status_component.pending": "Fuel Cell Plant: checking structure",
    TIP + "status_component.unformed": "Fuel Cell Plant: unformed (%s mismatched cells)",
    TIP + "status_component.formed": "Fuel Cell Plant: %s (FE %s/%s, H2 %s/%s mB, O2 %s/%s mB, water %s/%s mB)",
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
    cid = "machine_console_fuel_cell_plant"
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
    for bid in list(NAMES) + list(FCP_V5_IDS):
        full = "unit_operations:" + bid
        if full not in seen:
            values.append(full)
            seen.add(full)
            p_changed = True
    pdata["values"] = values
    if p_changed:
        write_if_changed(PICKAXE_TAG, json_bytes(pdata))

    print("fuel cell plant assets: %d files (%d written, %d unchanged); lang zh +%d en +%d; pickaxe %s"
          % (len(files), written, unchanged, len(inserted["zh_cn.json"]),
             len(inserted["en_us.json"]), "updated" if p_changed else "unchanged"))


if __name__ == "__main__":
    main()
