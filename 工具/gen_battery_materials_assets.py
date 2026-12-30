#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_battery_materials_assets.py —— 储能电池七档 Wave 2：材料链 / 电芯 / 锂辉石矿 /
流体 / 桶 / 世界生成 / lang 统一资产生成器（2026-12-29）。

数据真值：预览/储能电池-20261229/设计.md §3.2 + index.html §4.2 / §4.4 / §10。

产出（全部幂等、确定性、写前比对 / 写后重读校验）：
  A. 物品贴图 24 张（19 材料 + 5 电芯）+ models/item 24 个：
        textures/item/<id>.png（16×16 RGBA 手绘像素画；逐件独立构图 / 调色板，
        非复制拉伸 / 非简单改色：粉体 / 块体 / 锭 / 箔 / 五种封装电芯各不一样；
        dry_battery 为普通 AA 小电池物品图标——黑钢罐身 + 铜正极凸帽 + 金箍带 +
        白标签带黑「+」+ 银灰负极底，纯物品不可放置）。
  B. 锂辉石矿方块 spodumene：
        textures/block/spodumene.png（16×16 矿脉贴图）
        models/block/spodumene.json（cube_all）+ models/item/spodumene.json
        blockstates/spodumene.json（"" 单变体）
        data/.../loot_table/blocks/spodumene.json（掉自身 + survives_explosion）
        data/.../worldgen/configured_feature/{spodumene,spodumene_vein}.json
        data/.../worldgen/placed_feature/{spodumene,spodumene_vein}.json
        data/.../neoforge/biome_modifier/{spodumene,spodumene_vein}.json
        data/.../tags/block/spodumene_replaceables.json
        data/.../tags/worldgen/biome/has_spodumene.json
        data/c/tags/item/ores/spodumene.json
        data/minecraft/tags/block/{mineable/pickaxe,needs_iron_tool}.json 追加（幂等）
  C. 3 只新液体（2026-12-29 起：原版 water_still/water_flow 换色 + 32 帧动画 + .mcmeta）：
        textures/block/<id>_{still,flow}.png + 各自 .png.mcmeta（唯一写口：
        工具/gen_liquid_water_recolor.py --install；本脚本委托它落盘）
        blockstates/<id>.json + models/block/<id>.json（particle 指向 still）
        models/item/<id>_bucket.json（neoforge:fluid_container）
  D. lang zh_cn / en_us（合并写入，不覆盖既有键；同值幂等）：
        item.unit_operations.<19 材料 + 5 电芯>
        block/item.unit_operations.spodumene
        fluid_type/block/item_bucket.unit_operations.<4 流体>
        gui.unit_operations.research_node.<6 节点>.{title,sub,desc}
          （zh 逐字取 工具/research_tree_data.py 的 NODE_DEFS；en 为本表译文）
        手册研究树总量文本同步（52→58 节点 / 51→57 可研 / 334→363 门禁）
  E. 预览：预览/储能电池-20261229/materials_preview.png（24 物品 + 矿 + 8 流体贴图）。
  F. 校验：写后重读：物品贴图 16×16 / 通道 ≤238 / 无重复贴图；液体贴图 16×512 & 32×1024 + .mcmeta；引用存在；
     连跑两遍第二次 0 写入。

跑法：python 工具/gen_battery_materials_assets.py
"""
import colorsys
import importlib.util
import io
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data")
UO_DATA = os.path.join(DATA, "unit_operations")
ITEM_TEX = os.path.join(ASSETS, "textures", "item")
BLOCK_TEX = os.path.join(ASSETS, "textures", "block")
ITEM_MODEL = os.path.join(ASSETS, "models", "item")
BLOCK_MODEL = os.path.join(ASSETS, "models", "block")
BLOCKSTATE = os.path.join(ASSETS, "blockstates")
LANG_DIR = os.path.join(ASSETS, "lang")
LOOT = os.path.join(UO_DATA, "loot_table", "blocks")
CONF = os.path.join(UO_DATA, "worldgen", "configured_feature")
PLACED = os.path.join(UO_DATA, "worldgen", "placed_feature")
BIOME = os.path.join(UO_DATA, "neoforge", "biome_modifier")
TAG_BLOCK = os.path.join(UO_DATA, "tags", "block")
TAG_BIOME = os.path.join(UO_DATA, "tags", "worldgen", "biome")
PREVIEW = os.path.join(ROOT, "预览", "储能电池-20261229", "materials_preview.png")

MAXCH = 238

# ══════════════════════════════════════════════════════════════════════════
# 0. 清单（id / 中文 / 英文；顺序 = 设计 §3.2）
# ══════════════════════════════════════════════════════════════════════════

MATERIALS = [
    ("manganese_dioxide", "二氧化锰", "Manganese Dioxide"),
    ("lead_oxide", "氧化铅", "Lead Oxide"),
    ("sodium_carbonate", "碳酸钠", "Sodium Carbonate"),
    ("sodium_cathode", "钠电正极材料", "Sodium-Ion Cathode Material"),
    ("hard_carbon", "硬碳负极材料", "Hard Carbon Anode Material"),
    ("crushed_spodumene", "锂辉石粗矿", "Crushed Spodumene"),
    ("refined_spodumene", "精制锂辉石", "Refined Spodumene"),
    ("roasted_spodumene", "硫酸锂焙砂", "Roasted Spodumene (Lithium Sulfate Calcine)"),
    ("lithium_carbonate", "碳酸锂", "Lithium Carbonate"),
    ("aluminum_ingot", "铝锭", "Aluminum Ingot"),
    ("aluminum_foil", "铝箔", "Aluminum Foil"),
    ("iron_phosphate", "磷酸铁", "Iron Phosphate"),
    ("lfp_cathode", "磷酸铁锂正极材料", "LFP Cathode Material"),
    ("lithium_hydroxide", "氢氧化锂", "Lithium Hydroxide"),
    ("ncm_precursor", "高镍三元前驱体", "NCM Precursor"),
    ("ncm_cathode", "高镍三元正极材料", "NCM Cathode Material"),
    ("silicon_carbon_anode", "硅碳负极材料", "Silicon-Carbon Anode Material"),
    ("latp_electrolyte", "磷酸钛铝锂固态电解质", "LATP Solid Electrolyte"),
    ("activated_carbon", "活性炭", "Activated Carbon"),
    ("dry_battery", "干电池", "Dry Cell"),
    ("hydrogen_storage_alloy", "储氢合金", "Hydrogen Storage Alloy"),
    ("lco_cathode", "钴酸锂正极材料", "Lithium Cobalt Oxide Cathode Material"),
    ("sulfur_carbon_cathode", "硫碳复合正极材料", "Sulfur-Carbon Composite Cathode Material"),
    ("lithium_foil", "锂箔", "Lithium Foil"),
]

CELLS = [
    ("sodium_ion_cell", "钠离子电芯", "Sodium-Ion Cell"),
    ("lfp_blade_cell", "刀片电芯", "LFP Blade Cell"),
    ("ncm_4680_cell", "大圆柱电芯", "NCM 4680 Cell"),
    ("solid_state_cell", "固态电芯", "Solid-State Cell"),
    ("supercap_cell", "超级电容电芯", "Supercapacitor Cell"),
    ("lco_18650_cell", "钴酸锂电芯", "LCO 18650 Cell"),
    ("li_s_cell", "锂硫电芯", "Lithium–Sulfur Cell"),
]

FLUIDS = [
    # (id, zh, en, hue_deg, sats[5], vals[5])
    # 2026-12-29 终稿：锂链 lithium_sulfate_solution + DMC 中间体 + 通用电解液 battery_electrolyte。
    ("lithium_sulfate_solution", "硫酸锂溶液", "Lithium Sulfate Solution",
     166.0, [0.30, 0.28, 0.25, 0.21, 0.16], [0.505, 0.530, 0.555, 0.580, 0.605]),
    ("dimethyl_carbonate", "碳酸二甲酯", "Dimethyl Carbonate",
     50.0, [0.42, 0.38, 0.33, 0.27, 0.20], [0.545, 0.570, 0.595, 0.620, 0.645]),
    ("battery_electrolyte", "电解液", "Electrolyte",
     96.0, [0.34, 0.31, 0.27, 0.22, 0.17], [0.500, 0.525, 0.550, 0.575, 0.600]),
]

RESEARCH_NODES_EN = {
    "lead_acid_storage": (
        "Lead-Acid Battery",
        "Pb / PbO₂ / H₂SO₄ · earliest rechargeable",
        "Lead-Acid Battery (Pb–PbO₂; lead_acid_storage, P1 r2, 4 cards / 3,000 FE / 40 s; "
        "prerequisites chemical_engineering + leaching_vat; sample lead_acid_battery). Unlocks 2 recipes: "
        "chem_lead_oxide (chemistry pool, heated: 1 lead ingot + 500 mB oxygen → 2 lead oxide; 80 ticks · "
        "24 FE/t) and mix_lead_acid_battery (Create mixing: 1 lead ingot + 2 lead oxide + 1 borosilicate glass "
        "+ 1 basalt fiber + 500 mB sulfuric acid → lead-acid battery; 100 ticks). Tier T0: 4,096,000 FE, "
        "8,192/8,192 FE/t, lossless full charge/discharge 1:1 (100%); 2.05x CA capacity / 1.64x CA power.",
    ),
    "sodium_ion_storage": (
        "Sodium-Ion Battery",
        "Na(Ni,Fe,Mn)O₂ / hard carbon · no lithium, no cobalt",
        "Sodium-Ion Battery (Na-ion; sodium_ion_storage, P2 r4, 8 cards / 10,000 FE / 75 s; prerequisites "
        "lead_acid_storage + sintering_furnace; sample sodium_ion_battery). Unlocks 7 recipes: "
        "chem_sodium_carbonate, sinter_sodium_cathode, sinter_hard_carbon, cell_sodium_ion (aqueous, no "
        "electrolyte), craft_sodium_ion_battery, plus shared chem_dmc and chem_battery_electrolyte. "
        "Tier T2: 16,384,000 FE, 32,768/32,768 FE/t, lossless full charge/discharge 1:1 (100%); 8.19x CA capacity / 6.55x CA power.",
    ),
    "lfp_blade_storage": (
        "LFP Blade Battery",
        "LiFePO₄ blade cell · CTP module-free",
        "LFP Blade Battery (LiFePO₄; lfp_blade_storage, P3 r4, 14 cards / 22,000 FE / 125 s; prerequisites "
        "sodium_ion_storage + roasting_kiln + electrolysis; sample lfp_blade_battery). Unlocks 11 chain "
        "recipes: spodumene 5-step lithium chain, aluminum electrolysis + foil pressing, iron phosphate, "
        "LFP cathode sintering, cell_lfp_blade mixing and craft_lfp_blade_battery. "
        "Tier T4: 65,536,000 FE, 131,072/131,072 FE/t, lossless full charge/discharge 1:1 (100%); "
        "32.77x CA capacity / 26.21x CA power.",
    ),
    "ncm_4680_storage": (
        "Ternary Lithium Battery",
        "NCM811 + silicon-carbon · 4680 large cylindrical cell",
        "Ternary Lithium Battery (NCM811; ncm_4680_storage, P3 r5, 24 cards / 44,000 FE / 220 s; prerequisites "
        "lfp_blade_storage + sintering_furnace + organic_chemicals; sample ncm_4680_battery). Unlocks 6 chain "
        "recipes: lithium hydroxide, NCM811 precursor (10 Ni + 2 Co + 1 Mn), cathode sintering, silicon-carbon "
        "anode sintering, cell_ncm_4680 mixing and craft_ncm_4680_battery (5x5: 8 cells + 6 aluminum + 3 copper "
        "+ 1 PCB + 1 basalt fiber + 2 special steel + 1 carbon-carbon). Tier T5: 131,072,000 FE, 262,144/262,144 FE/t, "
        "lossless full charge/discharge 1:1 (100%); 65.54x CA capacity / 52.43x CA power.",
    ),
    "solid_state_storage": (
        "Solid-State Battery",
        "LATP ceramic electrolyte + silicon-carbon · capacity king",
        "Solid-State Battery (LATP; solid_state_storage, P4 r6, 38 cards / 76,000 FE / 360 s; prerequisites "
        "ncm_4680_storage + sintering_furnace + super_solid_aggregation; sample solid_state_battery). Unlocks 3 "
        "chain recipes: chem_latp (superheated, 240 ticks), cell_solid_state (electrolyte-free mixing, 400 ticks) "
        "and craft_solid_state_battery (5x5: 9 cells + 6 aluminum + 3 copper + 2 PCBs + 2 special steel + 2 carbon-carbon). "
        "Tier T6: 262,144,000 FE, 524,288/524,288 FE/t, lossless full charge/discharge 1:1 (100%); "
        "131.07x CA capacity / 104.86x CA power.",
    ),
    "supercapacitor_storage": (
        "Supercapacitor",
        "Activated carbon / LiPF₆-DMC · power king",
        "Supercapacitor (EDLC; supercapacitor_storage, P4 r6, 64 cards / 150,000 FE / 620 s; prerequisites "
        "solid_state_storage + lfp_blade_storage + super_solid_aggregation + li_s_storage; sample supercapacitor). "
        "Unlocks 3 chain recipes: chem_activated_carbon (superheated), cell_supercap mixing and craft_supercapacitor "
        "(5x5: 10 supercap cells + 6 special steel + 4 copper + 2 PCBs + 1 carbon-carbon). "
        "Tier T8: 524,288,000 FE, 1,048,576 in / 4,194,304 out FE/t (discharge = 4x charge = 4x T7; full charge 500 t / full discharge 125 t), "
        "lossless full charge/discharge 1:1 (100%); 262.14x CA capacity / 209.72x charge / 838.86x discharge CA, power king.",
    ),
    "nimh_storage": (
        "NiMH Battery",
        "Hydrogen storage alloy / water electrolyte · early-game",
        "NiMH battery (NiMH; nimh_storage, P1 r3, 6 cards / 6,000 FE / 55 s; prerequisite "
        "lead_acid_storage; sample nimh_battery). Unlocks 2 recipes: "
        "chem_hydrogen_storage_alloy (chemistry pool, heated: 2 nickel ingots + 2 manganese ingots "
        "+ 1 iron ingot → 4 hydrogen storage alloy; 100 ticks · 24 FE/t) and mix_nimh_battery "
        "(Create mixing: 1 nickel ingot + 3 hydrogen storage alloy + 1 basalt fiber + 1 borosilicate glass "
        "+ 1000 mB water → 1 NiMH battery; 100 ticks). "
        "Tier T1: 8,192,000 FE, 16,384/16,384 FE/t, lossless full charge/discharge 1:1 (100%); "
        "4.10x CA capacity / 3.28x CA power.",
    ),
    "lco_storage": (
        "Lithium Cobalt Oxide Battery",
        "LiCoO₂ / 18650 blue steel can · high energy density",
        "Lithium Cobalt Oxide Battery (LCO 18650; lco_storage, P3 r5, 12 cards / 18,000 FE / 105 s; "
        "prerequisites lfp_blade_storage + organic_chemicals; sample lco_18650_battery). Unlocks 3 recipes: "
        "chem_lco_cathode (chemistry pool, heated: 1 lithium carbonate + 1 cobalt ingot + 1000 mB oxygen "
        "→ 2 LCO; 120 ticks · 32 FE/t), cell_lco_18650 (Create mixing: 2 LCO + 2 graphite powder "
        "+ 1 aluminum foil + 1 copper sheet + 1 basalt fiber + 1000 mB electrolyte → 2 LCO 18650 cells; "
        "260 ticks) and craft_lco_18650_battery (mechanical crafting: 4 LCO 18650 cells "
        "+ 2 aluminum ingots + 1 copper sheet + 1 control PCB → 1 LCO 18650 battery). "
        "Tier T3: 32,768,000 FE, 65,536/65,536 FE/t, lossless full charge/discharge 1:1 (100%); "
        "16.38x CA capacity / 13.11x CA power.",
    ),
    "li_s_storage": (
        "Lithium-Sulfur Battery",
        "Sulfur-carbon cathode + lithium foil anode · high energy density",
        "Lithium-Sulfur Battery (Li–S; li_s_storage, P4 r6, 56 cards / 120,000 FE / 520 s; prerequisites "
        "solid_state_storage + super_solid_aggregation + organic_chemicals; sample li_s_battery). Unlocks 4 recipes: "
        "chem_sulfur_carbon_cathode (160 ticks · 40 FE/t), chem_lithium_foil (superheated, 200 ticks · 64 FE/t), "
        "cell_li_s (Create mixing, 480 ticks, 1500 mB electrolyte) and craft_li_s_battery (5x5: 9 Li-S cells "
        "+ 1 aluminum ingot + 2 copper sheets + 2 PCBs + 3 carbon-carbon composites + 6 special steel ingots). "
        "Tier T7: 524,288,000 FE, 1,048,576/1,048,576 FE/t, lossless full charge/discharge 1:1 (100%); "
        "capacity king (262.14x CA capacity / 209.72x CA power).",
    ),
}

# ══════════════════════════════════════════════════════════════════════════
# 1. 物品像素画（16×16 ASCII；每件独立构图与调色板）
# ══════════════════════════════════════════════════════════════════════════

def grid(text):
    rows = [r for r in text.strip("\n").split("\n")]
    assert len(rows) == 16, ("行数不是 16", len(rows), rows)
    for i, r in enumerate(rows):
        assert len(r) == 16, ("第 %d 行不是 16 列: %r (%d)" % (i, r, len(r)))
    return rows


def hx(s):
    s = s.lstrip("#")
    return (min(MAXCH, int(s[0:2], 16)), min(MAXCH, int(s[2:4], 16)),
            min(MAXCH, int(s[4:6], 16)), 255)


# 粉体共同色槽：o 外轮廓 / d 暗 / b 中 / h 亮 / s 高光 / x 点缀
POWDER_PALETTES = {
    "manganese_dioxide": {"o": "#18161c", "d": "#2a2730", "b": "#3b3641", "h": "#524a57",
                          "s": "#6a5a50", "x": "#7d6a5c"},
    "lead_oxide": {"o": "#5e4414", "d": "#86611c", "b": "#ad7f24", "h": "#cda236",
                   "s": "#e4bf54", "x": "#f0d070"},
    "sodium_carbonate": {"o": "#66747f", "d": "#8b9aa7", "b": "#b1c0cc", "h": "#d2dde6",
                         "s": "#e6edf1", "x": "#f0f4f6"},
    "sodium_cathode": {"o": "#191b1f", "d": "#2c3036", "b": "#444950", "h": "#5f656d",
                       "s": "#7d838b", "x": "#d08030"},
    "hard_carbon": {"o": "#0a0a0c", "d": "#19191c", "b": "#2c2c30", "h": "#424246",
                    "s": "#5a5a60", "x": "#707078"},
    "crushed_spodumene": {"o": "#4a5258", "d": "#6d777e", "b": "#909aa1", "h": "#b4bdc3",
                          "s": "#d2d9dd", "x": "#a6bac2", "a": "#9ab0b8"},
    "refined_spodumene": {"o": "#525b61", "d": "#7a858c", "b": "#a1abb2", "h": "#c4ccd2",
                          "s": "#dee5e9", "x": "#b4d6e0"},
    "roasted_spodumene": {"o": "#4c3a20", "d": "#72562e", "b": "#96723f", "h": "#ba9356",
                          "s": "#d6b478", "x": "#e6cb92"},
    "lithium_carbonate": {"o": "#74808a", "d": "#9ba7b1", "b": "#c2ccd4", "h": "#dce4ea",
                          "s": "#eaeff2", "x": "#f0f4f6"},
    "iron_phosphate": {"o": "#40505a", "d": "#627683", "b": "#869ba7", "h": "#aabdc7",
                       "s": "#c8d8e0", "x": "#dcE6ea".lower()},
    "lfp_cathode": {"o": "#30361f", "d": "#4a542d", "b": "#66733c", "h": "#839052",
                    "s": "#a0ad66", "x": "#b6c27a"},
    "ncm_precursor": {"o": "#1c1510", "d": "#30251b", "b": "#483729", "h": "#65503d",
                      "s": "#836c56", "x": "#9a8268"},
    "ncm_cathode": {"o": "#16181b", "d": "#2b2e33", "b": "#43474d", "h": "#5e636a",
                    "s": "#80868e", "x": "#b4bcc4"},
    "silicon_carbon_anode": {"o": "#0c0e10", "d": "#1c1f23", "b": "#2e3237", "h": "#454a50",
                             "s": "#5c6268", "x": "#aab2b8"},
    "latp_electrolyte": {"o": "#5c6468", "d": "#889195", "b": "#b2bcc0", "h": "#d2dcde",
                         "s": "#e4eaec", "x": "#d2c6ae"},
    "activated_carbon": {"o": "#060608", "d": "#141418", "b": "#24242a", "h": "#383840",
                         "s": "#4e4e58", "x": "#5e5e68"},
}

POWDER_GRIDS = {
    # 深色 MnO₂ 粉：低矮圆堆 + 棕色细点
    "manganese_dioxide": grid("""
................
................
................
................
......oooo......
.....odddoo.....
....odbdbddo....
...odbbhbbddo...
...odbbxbbhdo...
..odbdbdbbbddo..
..oddbbdbbdbdo..
.odbbhbbdbddbdo.
.odbdxbbbbddhdo.
.oddbddbbdbdddo.
.oddddddddddddo.
..oooooooooooo..
"""),
    # 黄丹 PbO 粉：橙黄粉堆 + 高点高光
    "lead_oxide": grid("""
................
................
................
................
.......oo.......
.....ooddoo.....
....odbbbddo....
...odbhbbbddo...
...odbhxbbbddo..
..odbbbbdbbddo..
..odbbdbbbdbbdo.
.odbbbdbbhbbddo.
.odhbbbbdbbddo..
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # 白碳酸钠粉：堆 + 冷蓝阴影 + 结晶亮点
    "sodium_carbonate": grid("""
................
................
................
.......oo.......
......ohho......
.....ohsbho.....
....ohbbbhbo....
...odbbhbbbddo..
..odbbsbbhbbddo.
..odbbbbbdbbddo.
.odhbbsbbbbbddo.
.odbdbdbbdbbddo.
.odbbhbbbbdbddo.
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # 钠电正极：灰黑粉 + 橙色钠斑点
    "sodium_cathode": grid("""
................
................
................
................
......oooo......
....ooddddoo....
...odbdbdbbdo...
..odbxbbbhbddo..
..odbbbbdbbdddo.
.odbdbhbbdbbddo.
.odbbbbxbbdbbdo.
.odbdbdbbhbbddo.
.odhbbbbdbbdddo.
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # 硬碳：黑块颗粒（不是粉堆）
    "hard_carbon": grid("""
................
................
................
...ooo....ooo...
..odhbo..odhbo..
..odbbo..odbbo..
..obddo..obddo..
...ooo....ooo...
................
......ooo.......
.....odhbo..oo..
.....odbbo.ohbo.
.....obddo.obbo.
......ooo..oddo.
....oo.....ooo..
...ohbo.........
"""),
    # 粗矿：浅灰棱角碎石
    "crushed_spodumene": grid("""
................
................
................
.....oo.........
....odhbo..ooo..
...odhbbbo.ohbo.
...odbbado.obbo.
...oddddo..oddo.
....ooo....ooo..
................
..ooo.....oo....
.odhbo...ohbo...
.odbbbo..obbo...
.oddddo..oddo...
..ooo....ooo....
................
"""),
    # 精制锂辉石：浅灰细粉 + 白色晶屑
    "refined_spodumene": grid("""
................
................
................
......o..o......
.....odood......
....odbbbdo.....
...odbhsbxddo...
..odhbxbbbbdddo.
..odbbbbhsbddo..
.odbsbbbbbbbddo.
.odbdbhbbdbbddo.
.odhbbbbbxdbddo.
.odbdbhbbbbdddo.
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # 焙砂：暖棕黄粉
    "roasted_spodumene": grid("""
................
................
................
...oo.....oo....
..ohbo...ohbo...
..obbo...obbo...
...oo.....oo....
......oooo......
....ooddddoo....
...odbhhbbddo...
..odbbsbbbbddo..
..odbbbdbbhbddo.
.odbbhbbbdbbddo.
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # 碳酸锂：白盐粉（很亮）
    "lithium_carbonate": grid("""
................
................
................
.......oo.......
......ohso......
.....ohsxho.....
....ohbbhbhho...
...ohbsbbhbbdo..
...odbbbbhsbddo.
..odhbbsbbbbddo.
..odbbbbdbbbddo.
.odbbsbbbbdbddo.
.odbbbbbdbbdddo.
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # 磷酸铁：浅蓝灰粉
    "iron_phosphate": grid("""
................
................
................
................
......oooo......
....ooddddoo....
...odbhhbbddo...
..odhbbsbhbddo..
..odbbbbdbbddo..
.odbbhbbbdbbddo.
.odbdbdbbdbbddo.
.odbbbbhbbdbddo.
.odhbbdbdbbdddo.
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # LFP 正极：橄榄绿粉
    "lfp_cathode": grid("""
................
................
................
................
................
................
.....oooooo.....
...oodbbddoo....
..odbbsbbbdddo..
.odbbhbbdbbdddo.
.odbdbdbbbbddo..
.odbbbbdddbbddo.
.oddddddddddddd.
..oooooooooooo..
................
................
"""),
    # 前驱体：黑褐粉
    "ncm_precursor": grid("""
................
................
................
................
......oooo......
.....oddddo.....
....odbdbddo....
...odbbhbbddo...
..odbdbxbbbddo..
..odbbbbhbbddo..
.odbbhbdbbbbddo.
.odbbdbbbbbbddo.
.odbdbhbbdbdddo.
.odbddbbbbdddo..
.oddddddddddddo.
..ooooooooooooo.
"""),
    # NCM 正极：深灰粉 + 金属亮点
    "ncm_cathode": grid("""
................
................
................
....oo..oo......
...ohboohbo.....
...obboobbo..oo.
..odbbdoddo.ohbo
..odbbbbbbdo.obo
.odbbhbbbbdddoo.
.odbdbdbbxbbddo.
.odbbbbbbdbbddo.
.odbdbhbbbbdddo.
.odbddbbbbdddo..
..ooooooooooooo.
................
................
"""),
    # 硅碳负极：黑粉 + 灰白硅粒
    "silicon_carbon_anode": grid("""
................
................
................
...ooo...ooo....
..odhbo.odhbo...
..odbbo.odbbo...
..obddo.obddo...
...ooo...ooo....
.......ooo......
......odhbo.....
..ooo.odbbo.oo..
.odhbo.obddo.obo
.odbbo..ooo..odo
.obddo......oo..
..ooo...........
................
"""),
    # LATP：白色陶瓷颗粒 + 暖瓷色
    "latp_electrolyte": grid("""
................
................
................
...oo...ooo.....
..ohbo.ohbbo....
..obbo.obddo....
...oo...ooo.....
.......ooo..oo..
......ohbo.ohbo.
..ooo.obbo.obbo.
.ohbo..oo...oo..
.obbo...........
..oo....ooo.....
.......ohbbo....
........ooo.....
................
"""),
    # 活性炭：黑多孔块
    "activated_carbon": grid("""
................
................
................
...ooo...ooo....
..odhbo.odhbo...
..odbbo.odbbo...
..obddo.obddo...
...ooo...ooo....
.......ooo......
......odhbo.....
..ooo.odbbo.oo..
.odhbo.obddo.obo
.odbbo..ooo..odo
.obddo......oo..
..ooo...........
................
"""),
}

# 锭 / 箔 / 晶屑 / 电芯的独立画 (调色板 + 网格)
# 2026-12-30 铝锭立体化：改走 gen_fab_items.make_vanilla_box_ingot
# （原版 iron_ingot 长方体透视：顶面平行四边形+长正面+端面，挤出 3px）；
# 沿用原 5 色 o/d/b/h/s（暗边=o, 端面=d, 正面=b, 顶面基色=h, 高光=s），不新增色。
ALUMINUM_INGOT_PALETTE = ((52, 60, 68), (92, 103, 112), (134, 146, 156),
                          (176, 188, 196), (212, 220, 226))
VANILLA_INGOT_IDS = frozenset(("aluminum_ingot",))

CUSTOM_GRIDS = {
    # 铝箔：斜置铝箔卷 + 拉出的箔带
    "aluminum_foil": ({"o": "#343c44", "d": "#5c6770", "b": "#86929c", "h": "#b0bcc4",
                       "s": "#d4dce2", "x": "#e8eef2", "c": "#a8d0dc"},
                      grid("""
................
................
......oooo......
....oohhhhoo....
...ohsbbbbhho...
..ohsbbddbbhho..
..ohbbdssdbbbo..
..ohbbdsxdbbo...
..ohbbdssdbbbo..
..ohsbbddbbhho..
...ohhbbbbhoo...
..ooohhhhooo....
.osssssssso.....
osccccccco......
.osssssso.......
..oooooo........
""")),
    # 氢氧化锂：白色片状结晶簇（菱形薄片）
    "lithium_hydroxide": ({"o": "#5e707c", "d": "#869ca8", "b": "#b0c4ce", "h": "#d2e0e8",
                           "s": "#e6eef2", "x": "#b8dce4"},
                          grid("""
................
................
................
......oo........
.....ohso.......
....ohbbho..oo..
...ohbxbbhoohso.
...obbbddo.obbo.
....oddo...oddo.
.....oo.....oo..
..oo......oo....
.ohso....ohso...
.obbo....obbo...
..oo..oo..oo....
.....ohso.......
.....oooo.......
""")),
    # 钠离子电芯：方形铝壳 + 橙色标签带 + 顶部极柱
    "sodium_ion_cell": ({"o": "#242a30", "d": "#4e5a64", "b": "#7c8a94", "h": "#aab6be",
                         "s": "#d0dae0", "x": "#e4ecf0", "a": "#a85e20", "B": "#d08030",
                         "C": "#e89a48", "t": "#5a4a3a"},
                        grid("""
................
.......oo.......
......otto......
...oooooooooo...
..oxssssssshbo..
..osbbbbbbbbbo..
..osbbbbbbbbdo..
..oBBBBBBBBBao..
..oCCCCCCCCCao..
..osbbbbbbbbdo..
..osbboooobhbo..
..osbbbbbbbbdo..
..osbbbbbbbbdo..
..osdddbbddddo..
..oddddddddddo..
...oooooooooo...
""")),
    # 刀片电芯：细长刀片（横向）
    "lfp_blade_cell": ({"o": "#242a30", "d": "#4e5a64", "b": "#7c8a94", "h": "#aab6be",
                        "s": "#d0dae0", "x": "#e4ecf0", "a": "#2f6c80", "B": "#5fa8c9",
                        "C": "#8cc8e0", "t": "#b86a28"},
                       grid("""
................
................
................
................
................
..oooooooooooo..
.otsbbbbbbbbto..
.otbBBBBBBBBto..
.otbBBBBBBBBto..
.otbbbbbbbbddo..
.otbbbbbbbbddo..
..oooooooooooo..
................
................
................
................
""")),
    # 4680 大圆柱：竖立大圆柱 + 圆顶盖
    "ncm_4680_cell": ({"o": "#1c2024", "d": "#3e4650", "b": "#69747e", "h": "#97a4ae",
                       "s": "#c2ced6", "x": "#e0e8ec", "a": "#9a5a24", "B": "#d08030",
                       "C": "#e8a050", "t": "#5a4a3a"},
                      grid("""
................
......oooo......
....oohhshoo....
...ohsBCCBBho...
...osBCCCCBbo...
...ooaaaaaaoo...
..oxssssssshbo..
..osbbbbbbbbbo..
..osbbbbbbbbdo..
..osbbbbbbbbdo..
..osbboooobhdo..
..osbbbbbbbbdo..
..osbbbbbbbbdo..
..osdddbbddddo..
...oddddddddo...
....oooooooo....
""")),
    # 固态电芯：白色陶瓷片 + 绿边 + 金触点
    "solid_state_cell": ({"o": "#2c3a34", "d": "#4e6658", "b": "#7c9484", "h": "#a8c0b0",
                          "s": "#cedcd2", "x": "#e6eeea", "a": "#b89a44", "B": "#d9b45c",
                          "C": "#ecd088", "g": "#3c5450"},
                         grid("""
................
................
...oooooooooo...
..oCCssssssCCo..
..oCxhsssssxCo..
..oxshhhhhhxso..
..osssggggssso..
..ossdgBBgdso...
..ossdgBBgdso...
..osssggggssso..
..oxshhhhhhxso..
..oCxhsssssxCo..
..oCCssssssCCo..
...oooooooooo...
................
................
""")),
    # 超容电芯：绿色卷绕芯（圆柱 + 顶面螺旋）
    "supercap_cell": ({"o": "#1e2618", "d": "#384a2a", "b": "#556a3e", "h": "#758c58",
                       "s": "#98ac78", "x": "#c0cc9c", "a": "#2c2f33", "B": "#4a4e54",
                       "C": "#8a5a2a", "t": "#6a7880"},
                      grid("""
................
.....oooooo.....
....oCCCCCCo....
...oCsxxsssbo...
...osxCBBCxbo...
...osxBChCxbo...
..oosxxCCxxdoo..
..oasbbbbbbdao..
..oasbbbbbbdao..
..oasbbbbbbdao..
..oasbbooobdao..
..oasbbbbbbdao..
..oasddbbdddao..
..oaaddddddaao..
...oddddddddo...
....oooooooo....
""")),
    # 干电池 —— 普通物品：常见 AA / 5 号圆柱小电池（黑钢罐身 + 铜正极凸帽 + 金色箍带 +
    # 白色标签带黑墨「+」极性标 + 银灰负极底盘；左侧高光 / 右侧暗部，不可放置、纯物品）
    "dry_battery": ({"o": "#191c21", "k": "#272c34", "b": "#363d48", "h": "#596471",
                     "w": "#eeebe0", "l": "#d6d0bc",
                     "y": "#eed272", "c": "#d4a23c", "n": "#94661e",
                     "p": "#e09a62", "u": "#b96a35", "v": "#7a4420",
                     "r": "#23272e",
                     "s": "#b8c0ca", "t": "#8a94a0", "e": "#5c6672"},
                    grid("""
................
......oooo......
......opuo......
.....oooooo.....
....oppuuuvo....
....ohbbbbko....
....owwwwwlo....
....owwwrwlo....
....owwrrrlo....
....owwwrwlo....
....oyccccno....
....ohbbbbko....
....osssttto....
....otttteeo....
....oooooooo....
................
""")),
    # 储氢合金 —— 钢灰金属颗粒堆（镍/稀土）
    "hydrogen_storage_alloy": ({"o": "#1e2a24", "d": "#3a4a42", "b": "#5c7268",
                                "h": "#86a090", "s": "#b4ccc0", "x": "#d4dce0"},
                               grid("""
................
................
......oooo......
.....osxxso.....
....osxhxxso....
...osxhhxxsdo...
...oshhbbbsdo...
..osxhbbsddsdo..
..oshbbsdddsdo..
..osbbssddddoo..
..odbbdddddddo..
..oddbbdddddo...
...oddddddddo...
....oooooooo....
................
................
""")),
    # 钴酸锂 —— 蓝黑正极粉（钴蓝亮屑）
    "lco_cathode": ({"o": "#0e1626", "d": "#1b2b4a", "b": "#2c436e", "h": "#44639a",
                     "s": "#6a8cc4", "x": "#9ab8e8"},
                    grid("""
................
................
................
.......oo.......
......osso......
.....osxso......
....osxhhso.....
...osxhbbhso....
..osxhbbbbhso...
..oshbbbbbbsdo..
.osxbbbbbbbsdo..
.osbbbbddbbsdo..
.odbbdddddddo...
.odddddddddddo..
..ooooooooooo...
................
""")),
    # 硫碳复合正极 —— 硫磺黄 + 碳黑颗粒
    "sulfur_carbon_cathode": ({"o": "#1a1a10", "d": "#4a4420", "b": "#9a8a26",
                               "h": "#d4bc3e", "s": "#f2dc5a", "x": "#222222"},
                              grid("""
................
................
......oooo......
.....osxso......
....osxhxso.....
...osxhhxxso....
...oshxbbxso....
..osxhbbsbxso...
..oshbbddbbsdo..
..osxbbbdsbbso..
..odbbdsbbbddo..
..odbbsbbdddo...
...oddddddddo...
....oooooooo....
................
................
""")),
    # 锂箔 —— 银色金属箔片（折角高光）
    "lithium_foil": ({"o": "#4a5058", "d": "#7a828c", "b": "#aab2ba", "h": "#d2dae0",
                      "s": "#eef2f4", "x": "#ffffff", "e": "#c2cad0", "f": "#e8eef2"},
                     grid("""
................
................
....oooooooo....
...osssssssso...
..osshhhhhhhsso.
..osshxxxxhhsdo.
..osshhxxhhhsdo.
..oshhhhhhhhsdo.
..oshhsssshhsdo.
..oshsddddshsdo.
..osseeeeesdsdo.
..osbddddddbsdo.
...osbbbbbbdo...
....oddddddo....
.....oooooo.....
................
""")),
    # 钴酸锂电芯 —— 蓝色 18650 钢壳圆柱（顶面正极帽）
    "lco_18650_cell": ({"o": "#101826", "d": "#1e3358", "b": "#2c4c86", "h": "#4a70b8",
                        "s": "#86a8e0", "x": "#d6a75c", "a": "#aeb9c6"},
                       grid("""
................
......oooo......
.....oxxxso.....
....oosxxsoo....
...oabbbbbbao...
...oashhshsbo...
...oashxxhsbo...
...oashxxhsbo...
...oashhhhsbo...
...oashbbhsbo...
...oashbbhsbo...
...oasbbbbsbo...
...oashhshsbo...
...oaabbbbaao...
....oddddddo....
.....oooooo.....
""")),
    # 锂硫电芯 —— 硫磺黄电芯 + 深碳端盖
    "li_s_cell": ({"o": "#1c1a10", "d": "#6a5a18", "b": "#b8a02c", "h": "#e6cc4e",
                   "s": "#f6e87a", "x": "#3a3d42", "a": "#2b2d30"},
                  grid("""
................
......oooo......
.....oxxxso.....
....ooaxxao.....
...oaabbbbao....
...oashhhhso....
...oashxxhso....
...oashxxhso....
...oashhhhso....
...oashbbhso....
...oashbbhso....
...oasbbbbso....
...oashhhhso....
...oaabbbbao....
....oddddddo....
.....oooooo.....
""")),
}

ITEM_PALETTES = {}
ITEM_GRIDS = {}

for _name, _grid in POWDER_GRIDS.items():
    ITEM_GRIDS[_name] = _grid
    ITEM_PALETTES[_name] = dict(POWDER_PALETTES[_name])
for _name, (_pal, _grid) in CUSTOM_GRIDS.items():
    ITEM_GRIDS[_name] = _grid
    ITEM_PALETTES[_name] = dict(_pal)

assert set(ITEM_GRIDS) | VANILLA_INGOT_IDS == {m[0] for m in MATERIALS} | {c[0] for c in CELLS}, (
    "贴图清单与物品清单不一致", sorted((set(ITEM_GRIDS) | VANILLA_INGOT_IDS)
                                      ^ ({m[0] for m in MATERIALS} | {c[0] for c in CELLS})))

# ── 2026-12-30 金属类物品立体化实装（预览/金属类物品贴图-20261230/proposed）──
# 铝箔/锂箔 → Create 金属板式斜置带厚度板片；6 件粉体 → 原版红石粉 88px 轮廓模板。
ALUMINUM_FOIL_PAL = (
    (52, 60, 68), (92, 103, 112), (134, 146, 156),
    (176, 188, 196), (212, 220, 226), (232, 238, 238))
ALUMINUM_FOIL_ACCENT = {(9, 9): (168, 208, 220), (10, 9): (168, 208, 220)}
LITHIUM_FOIL_PAL = (
    (74, 80, 88), (122, 130, 140), (170, 178, 186),
    (194, 202, 208), (210, 218, 224), (238, 238, 238))

POWDER_REDSTONE_SPECS = {
    "hydrogen_storage_alloy": (2, ((30, 42, 36), (58, 74, 66), (92, 114, 104),
                                   (134, 160, 144), (180, 204, 192), (212, 220, 224))),
    "manganese_dioxide": (1, ((24, 22, 28), (42, 39, 48), (59, 54, 65),
                              (82, 74, 87), (104, 90, 90), (125, 106, 92))),
    "lead_oxide": (2, ((94, 68, 20), (134, 97, 28), (173, 127, 36),
                       (205, 162, 54), (222, 185, 83), (238, 208, 112))),
    "sodium_carbonate": (1, ((102, 116, 127), (120, 135, 147), (139, 154, 167),
                             (177, 192, 204), (210, 221, 230), (230, 237, 238))),
    "roasted_spodumene": (2, ((76, 58, 32), (114, 86, 46), (150, 114, 63),
                              (186, 147, 86), (200, 164, 103), (214, 180, 120))),
    "lithium_carbonate": (0, ((116, 128, 138), (155, 167, 177), (194, 204, 212),
                              (220, 228, 234), (234, 238, 238), (238, 238, 238))),
    "iron_phosphate": (0, ((64, 80, 90), (81, 99, 110), (98, 118, 131),
                           (134, 155, 167), (170, 189, 199), (200, 216, 224))),
    "lithium_hydroxide": (2, ((94, 112, 124), (134, 156, 168), (176, 196, 206),
                              (184, 220, 228), (210, 224, 232), (230, 238, 238))),
}


def _make_metal_override(iid):
    if iid == "aluminum_foil":
        return F.make_sheet(ALUMINUM_FOIL_PAL, ALUMINUM_FOIL_ACCENT)
    if iid == "lithium_foil":
        return F.make_sheet(LITHIUM_FOIL_PAL)
    if iid in POWDER_REDSTONE_SPECS:
        variant, pal6 = POWDER_REDSTONE_SPECS[iid]
        return F.make_redstone_powder(pal6, variant)
    return None

# ══════════════════════════════════════════════════════════════════════════
# 2. 锂辉石矿石贴图（确定性：石基噪声 + 斜向浅蓝白晶体）
# ══════════════════════════════════════════════════════════════════════════

def _hash(x, y, seed):
    h = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) & 0xFFFFFFFF
    h = (h * 1274126177) & 0xFFFFFFFF
    h ^= (h >> 16)
    return (h & 0xFFFF) / 65535.0


def spodumene_block_grid():
    stone = [(120, 120, 122), (132, 131, 133), (106, 107, 110), (144, 143, 144), (98, 100, 104)]
    g = [[None] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            n = _hash(x, y, 7)
            v = 0.55 * n + 0.45 * _hash(x // 2, y // 2, 13)
            g[y][x] = stone[min(4, int(v * 5))]
    # 晶体核心：四组斜向长柱（上左→下右 / 上右→下左）
    crystals = [
        [(2, 11), (3, 10), (3, 9), (4, 8), (5, 7), (5, 6), (6, 5), (7, 4), (8, 4)],
        [(9, 12), (9, 11), (10, 10), (10, 9), (11, 8), (12, 7), (12, 6), (13, 5)],
        [(12, 14), (13, 13), (13, 12), (14, 11)],
        [(1, 4), (2, 3), (3, 3)],
    ]
    for pts in crystals:
        for (x, y) in pts:
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < 16 and 0 <= yy < 16:
                    # 外圈暗边 / 内芯淡蓝白
                    if dx == 1 and dy == 1:
                        g[yy][xx] = (176, 196, 204)
                    elif dx == 0 and dy == 1:
                        g[yy][xx] = (204, 222, 230)
                    elif dx == 1 and dy == 0:
                        g[yy][xx] = (152, 172, 184)
                    else:
                        g[yy][xx] = (222, 234, 238)
    # 晶体边描深（矿物轮廓）
    core = set()
    for pts in crystals:
        for (x, y) in pts:
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                core.add((x + dx, y + dy))
    out = [[None] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if (x, y) in core:
                out[y][x] = g[y][x]
            else:
                near = any((x + dx, y + dy) in core for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if near:
                    out[y][x] = (72, 78, 84)
                else:
                    out[y][x] = g[y][x]
    return ["".join("") for _ in range(0)] or out


def grid_to_image(rows, palette):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            assert ch in palette, ("缺颜色槽", ch)
            px[x, y] = hx(palette[ch])
    # 通道 ≤238（本工程美术口径）
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            assert max(r, g, b) <= MAXCH, ("通道超 238", x, y, (r, g, b))
    return img


def rgb_grid_to_image(rows):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    px = img.load()
    for y in range(16):
        for x in range(16):
            r, g, b = rows[y][x]
            assert max(r, g, b) <= MAXCH
            px[x, y] = (r, g, b, 255)
    return img


# ══════════════════════════════════════════════════════════════════════════
# 3. 液体贴图（2026-12-29 起：委托 gen_liquid_water_recolor 写原版水换色 32 帧动画；
#    下方 build_fluid_sheets 为旧 16×16 静态实现，保留仅作沿革、不再被 build_all 调用）
# ══════════════════════════════════════════════════════════════════════════

sys.path.insert(0, HERE)
import gen_fluids_v2 as G  # noqa: E402
import gen_liquid_water_recolor as RECOLOR  # noqa: E402
import gen_fab_items as F  # noqa: E402  （铝锭立体化：原版 iron_ingot 长方体透视模板）


def fluid_palette(hue, sats, vals):
    pal = {}
    for k, s, v in zip(G.KEYS, sats, vals):
        r, g, b = colorsys.hsv_to_rgb(hue / 360.0, s, v)
        pal[k] = (min(255, max(0, round(r * 255))),
                  min(255, max(0, round(g * 255))),
                  min(255, max(0, round(b * 255))))
    return pal


def build_fluid_sheets(fluid):
    _id, _zh, _en, hue, sats, vals = fluid
    pal = fluid_palette(hue, sats, vals)
    assert all(max(c) <= MAXCH for c in pal.values()), (_id, pal)
    pal_rgba = G.palette_rgba(pal)
    rows_s = G.plate(G.field_still, G.COVER_STILL)
    rows_f = G.plate(G.field_flow, G.COVER_FLOW)
    sheets = {}
    for suffix, rows in (("still", rows_s), ("flow", rows_f)):
        img = Image.new("RGBA", (16, 16))
        px = img.load()
        for y in range(16):
            for x in range(16):
                px[x, y] = pal_rgba[rows[y][x]]
        sheets[suffix] = img
    return sheets


# ══════════════════════════════════════════════════════════════════════════
# 4. JSON 模板
# ══════════════════════════════════════════════════════════════════════════

def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def item_model(tex_id):
    return {"parent": "minecraft:item/generated",
            "textures": {"layer0": "unit_operations:item/" + tex_id}}


def bucket_model(fluid_id):
    return {
        "loader": "neoforge:fluid_container",
        "parent": "neoforge:item/default",
        "fluid": "unit_operations:" + fluid_id,
        "textures": {
            "base": "minecraft:item/bucket",
            "fluid": "neoforge:item/mask/bucket_fluid",
        },
    }


def loot_table(tid):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + tid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def spodumene_worldgen():
    """锂辉石矿 + 大型矿脉 三层 JSON（照 12 矿管线结构；不做低品位 / 摇床变体）。"""
    out = {}
    ore_target = [{
        "state": {"Name": "unit_operations:spodumene"},
        "target": {"predicate_type": "minecraft:tag_match",
                   "tag": "unit_operations:spodumene_replaceables"},
    }]
    out[os.path.join(CONF, "spodumene.json")] = {
        "type": "minecraft:ore",
        "config": {"discard_chance_on_air_exposure": 0.1, "size": 8, "targets": ore_target},
    }
    out[os.path.join(PLACED, "spodumene.json")] = {
        "feature": "unit_operations:spodumene",
        "placement": [
            {"type": "minecraft:count", "count": 4},
            {"type": "minecraft:in_square"},
            {"type": "minecraft:height_range",
             "height": {"type": "minecraft:uniform",
                        "min_inclusive": {"absolute": -32},
                        "max_inclusive": {"absolute": 48}}},
        ],
    }
    out[os.path.join(BIOME, "spodumene.json")] = {
        "type": "neoforge:add_features",
        "biomes": "#unit_operations:has_spodumene",
        "features": "unit_operations:spodumene",
        "step": "underground_ores",
    }
    # 大型矿脉：size 6 × height 4 / richness 0.48 / chance 160（照镍/钛那一档）
    vein_min_y, vein_max_y = -24, 16
    out[os.path.join(CONF, "spodumene_vein.json")] = {
        "type": "unit_operations:large_vein",
        "config": {
            "size": 6, "height": 4, "richness": 0.48,
            "min_y": vein_min_y, "max_y": vein_max_y, "raw_chance": 0.02,
            "wall": {"Name": "minecraft:tuff"},
            "raw": {"Name": "unit_operations:spodumene"},
            "targets": ore_target,
        },
    }
    out[os.path.join(PLACED, "spodumene_vein.json")] = {
        "feature": "unit_operations:spodumene_vein",
        "placement": [
            {"type": "minecraft:count", "count": 1},
            {"type": "minecraft:rarity_filter", "chance": 160},
            {"type": "minecraft:in_square"},
            {"type": "minecraft:height_range",
             "height": {"type": "minecraft:uniform",
                        "min_inclusive": {"absolute": vein_min_y},
                        "max_inclusive": {"absolute": vein_max_y}}},
        ],
    }
    out[os.path.join(BIOME, "spodumene_vein.json")] = {
        "type": "neoforge:add_features",
        "biomes": "#unit_operations:has_spodumene",
        "features": "unit_operations:spodumene_vein",
        "step": "underground_ores",
    }
    return out


# ══════════════════════════════════════════════════════════════════════════
# 5. lang
# ══════════════════════════════════════════════════════════════════════════

def research_node_zh():
    spec = importlib.util.spec_from_file_location(
        "research_tree_data", os.path.join(HERE, "research_tree_data.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = {}
    for d in mod.NODE_DEFS:
        if d[0] in RESEARCH_NODES_EN:
            out[d[0]] = (d[1], d[2], d[8])
    assert set(out) == set(RESEARCH_NODES_EN), ("研究节点缺失", sorted(set(RESEARCH_NODES_EN) - set(out)))
    return out


def build_lang_updates():
    zh, en = {}, {}
    for iid, z, e in MATERIALS + CELLS:
        zh["item.unit_operations." + iid] = z
        en["item.unit_operations." + iid] = e
    zh["block.unit_operations.spodumene"] = "锂辉石矿"
    zh["item.unit_operations.spodumene"] = "锂辉石矿"
    en["block.unit_operations.spodumene"] = "Spodumene Ore"
    en["item.unit_operations.spodumene"] = "Spodumene Ore"
    for fid, z, e, _h, _s, _v in FLUIDS:
        zh["fluid_type.unit_operations." + fid] = z
        zh["block.unit_operations." + fid] = z
        zh["item.unit_operations." + fid + "_bucket"] = z + "桶"
        en["fluid_type.unit_operations." + fid] = e
        en["block.unit_operations." + fid] = e
        en["item.unit_operations." + fid + "_bucket"] = e + " Bucket"
    nzh = research_node_zh()
    for nid, (title_en, sub_en, desc_en) in RESEARCH_NODES_EN.items():
        t, s, d = nzh[nid]
        p = "gui.unit_operations.research_node." + nid + "."
        zh[p + "title"], zh[p + "sub"], zh[p + "desc"] = t, s, d
        en[p + "title"], en[p + "sub"], en[p + "desc"] = title_en, sub_en, desc_en
    return zh, en


def merge_lang(path, updates, replace_pairs=()):
    """读 → 合并不覆盖已有键（同值跳过；不同值报错）→ 精确文本替换 → 写回。"""
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    doc = json.loads(raw)
    before = dict(doc)
    for k, v in updates.items():
        if k in doc and doc[k] != v:
            # 电池研究节点文案随难度重平衡更新，允许覆盖；其它键仍拒绝。
            if not any(k.startswith("gui.unit_operations.research_node." + nid + ".")
                       for nid in RESEARCH_NODES_EN):
                raise AssertionError("lang 键已存在且值不同，拒绝覆盖: %s" % k)
        doc[k] = v
    for old, new in replace_pairs:
        hits = [k for k, val in doc.items() if old in val]
        for k in hits:
            doc[k] = doc[k].replace(old, new)
    if doc == before:
        return raw, 0
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    tmp = path + ".battery2.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)
    return text, len(doc) - len(before)


def tag_append(path, ids):
    for i in ids:
        assert i.startswith("unit_operations:")
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        changed = False
        for i in ids:
            if i not in doc["values"]:
                doc["values"].append(i)
                changed = True
        if not changed:
            return open(path, "rb").read()
        return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return (json.dumps({"replace": False, "values": list(ids)}, ensure_ascii=False, indent=2)
            + "\n").encode("utf-8")


# ══════════════════════════════════════════════════════════════════════════
# 6. 构建全部资产（纯内存、确定性）
# ══════════════════════════════════════════════════════════════════════════

def png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=False, compress_level=6)
    return buf.getvalue()


def build_all():
    files = {}
    images = {}  # label -> Image (for preview + duplicate check)

    # A. 物品贴图 + 模型
    for iid, _zh, _en in MATERIALS + CELLS:
        if iid in VANILLA_INGOT_IDS:
            img = F.make_vanilla_box_ingot(ALUMINUM_INGOT_PALETTE, "5")
            assert img.size == (16, 16) and img.mode == "RGBA", (iid, img.size, img.mode)
            # 约束：3–7 色 / ≤238 / 孤立 0（与 gen_fab_items 原版锭口径一致）
            px = img.load()
            cols = {(px[x, y][0], px[x, y][1], px[x, y][2])
                    for y in range(16) for x in range(16) if px[x, y][3] > 0}
            assert 3 <= len(cols) <= 7, (iid, len(cols))
            assert all(max(c) <= MAXCH for c in cols), (iid, sorted(cols))
        elif iid in ("aluminum_foil", "lithium_foil") or iid in POWDER_REDSTONE_SPECS:
            img = _make_metal_override(iid)
        else:
            img = grid_to_image(ITEM_GRIDS[iid], ITEM_PALETTES[iid])
        files[os.path.join(ITEM_TEX, iid + ".png")] = png_bytes(img)
        files[os.path.join(ITEM_MODEL, iid + ".json")] = json_text(item_model(iid)).encode("utf-8")
        images[iid] = img

    # B. 锂辉石矿方块
    spod_img = rgb_grid_to_image(spodumene_block_grid())
    files[os.path.join(BLOCK_TEX, "spodumene.png")] = png_bytes(spod_img)
    files[os.path.join(BLOCK_MODEL, "spodumene.json")] = json_text(
        {"parent": "minecraft:block/cube_all", "textures": {"all": "unit_operations:block/spodumene"}}
    ).encode("utf-8")
    files[os.path.join(ITEM_MODEL, "spodumene.json")] = json_text(
        {"parent": "unit_operations:block/spodumene"}).encode("utf-8")
    files[os.path.join(BLOCKSTATE, "spodumene.json")] = json_text(
        {"variants": {"": {"model": "unit_operations:block/spodumene"}}}).encode("utf-8")
    files[os.path.join(LOOT, "spodumene.json")] = json_text(loot_table("spodumene")).encode("utf-8")
    images["spodumene"] = spod_img
    for path, doc in spodumene_worldgen().items():
        files[path] = json_text(doc).encode("utf-8")
    files[os.path.join(TAG_BLOCK, "spodumene_replaceables.json")] = json_text(
        {"replace": False, "values": [
            "minecraft:stone", "minecraft:deepslate",
            "unit_operations:graphite_schist", "unit_operations:quartzite"]}).encode("utf-8")
    files[os.path.join(TAG_BIOME, "has_spodumene.json")] = json_text(
        {"replace": False, "values": [
            "#unit_operations:province_mountain", "#unit_operations:province_background"]}).encode("utf-8")
    files[os.path.join(DATA, "c", "tags", "item", "ores", "spodumene.json")] = json_text(
        {"replace": False, "values": ["unit_operations:spodumene"]}).encode("utf-8")
    files[os.path.join(DATA, "minecraft", "tags", "block", "mineable", "pickaxe.json")] = tag_append(
        os.path.join(DATA, "minecraft", "tags", "block", "mineable", "pickaxe.json"),
        ["unit_operations:spodumene"])
    files[os.path.join(DATA, "minecraft", "tags", "block", "needs_iron_tool.json")] = tag_append(
        os.path.join(DATA, "minecraft", "tags", "block", "needs_iron_tool.json"),
        ["unit_operations:spodumene"])

    # C. 3 只新液体（2026-12-29：底图改为原版水换色 32 帧动画；委托唯一写口）
    for fluid in FLUIDS:
        fid = fluid[0]
        assets = RECOLOR.liquid_assets(fid)
        for sfx in ("still", "flow"):
            name = fid + "_" + sfx + ".png"
            files[os.path.join(BLOCK_TEX, name)] = assets[name]
            files[os.path.join(BLOCK_TEX, name + ".mcmeta")] = assets[name + ".mcmeta"]
            with Image.open(io.BytesIO(assets[name])) as im:
                rgba = im.convert("RGBA")
                fs = rgba.size[0]
                images[fid + "_" + sfx] = rgba.crop((0, 0, fs, fs))
        files[os.path.join(BLOCKSTATE, fid + ".json")] = json_text(
            {"variants": {"": {"model": "unit_operations:block/" + fid}}}).encode("utf-8")
        files[os.path.join(BLOCK_MODEL, fid + ".json")] = json_text(
            {"textures": {"particle": "unit_operations:block/" + fid + "_still"}}).encode("utf-8")
        files[os.path.join(ITEM_MODEL, fid + "_bucket.json")] = json_text(
            bucket_model(fid)).encode("utf-8")

    # D. lang
    zh_path = os.path.join(LANG_DIR, "zh_cn.json")
    en_path = os.path.join(LANG_DIR, "en_us.json")
    zh_up, en_up = build_lang_updates()
    zh_text, zh_add = merge_lang(zh_path, zh_up, replace_pairs=[
        ("研究科技树共 58 个节点：起点 1 个 + 可研究 57 个",
         "研究科技树共 61 个节点：起点 1 个 + 可研究 60 个"),
        ("Current gating is 334", "Current gating is 334"),
        ("当前门禁 369 条 = 318 专有配方 + 42 中控台 / 终端 + 9 芯片应用",
         "当前门禁 371 条 = 320 专有配方 + 42 中控台 / 终端 + 9 芯片应用"),
        ("全部 57 个可研节点都能研", "全部 60 个可研节点都能研"),
        ("研究树仍 61 节点 / 372 门禁", "研究树仍 61 节点 / 371 门禁"),
    ])
    en_text, en_add = merge_lang(en_path, en_up, replace_pairs=[
        ("has 58 nodes: 1 root + 57 researchable nodes",
         "has 61 nodes: 1 root + 60 researchable nodes"),
        ("Current gating is 369 recipes = 318 exclusive recipes + 42 consoles/terminals + 9 chip applications.",
         "Current gating is 371 recipes = 320 exclusive recipes + 42 consoles/terminals + 9 chip applications."),
        ("all 57 researchable nodes (rank 1-6)", "all 60 researchable nodes (rank 1-6)"),
        ("(research tree remains 61 nodes / 372 gated)", "(research tree remains 61 nodes / 371 gated)"),
        ("tree stays 61 nodes / 372 gates", "tree stays 61 nodes / 371 gates"),
    ])
    files[zh_path] = zh_text.encode("utf-8")
    files[en_path] = en_text.encode("utf-8")
    return files, images, zh_add, en_add


# ══════════════════════════════════════════════════════════════════════════
# 7. 预览图
# ══════════════════════════════════════════════════════════════════════════

def compose_preview(images):
    scale = 4
    pad = 8
    cell = 16 * scale
    items = [m[0] for m in MATERIALS] + [c[0] for c in CELLS] + ["spodumene"] + \
            [f[0] + "_still" for f in FLUIDS] + [f[0] + "_flow" for f in FLUIDS]
    cols = 8
    rows = (len(items) + cols - 1) // cols
    W = cols * (cell + pad) + pad
    H = rows * (cell + pad) + pad
    sheet = Image.new("RGBA", (W, H), (24, 26, 30, 255))
    for i, name in enumerate(items):
        im = images[name].resize((cell, cell), Image.NEAREST)
        x = pad + (i % cols) * (cell + pad)
        y = pad + (i // cols) * (cell + pad)
        sheet.alpha_composite(im, (x, y))
    buf = io.BytesIO()
    sheet.save(buf, format="PNG", optimize=False, compress_level=6)
    return buf.getvalue()


# ══════════════════════════════════════════════════════════════════════════
# 8. 主流程 + 写后校验
# ══════════════════════════════════════════════════════════════════════════

def main():
    for d in (ITEM_TEX, BLOCK_TEX, ITEM_MODEL, BLOCK_MODEL, BLOCKSTATE, LANG_DIR,
              LOOT, CONF, PLACED, BIOME, TAG_BLOCK, TAG_BIOME,
              os.path.join(DATA, "c", "tags", "item", "ores")):
        assert os.path.isdir(d), "缺目录: " + d
    os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)

    files, images, zh_add, en_add = build_all()
    files2, images2, _, _ = build_all()
    assert files == files2 and set(images) == set(images2), "两次构建不一致"

    # 贴图非复制：24 物品 + 矿 + 8 流体两两不同
    seen = {}
    for name, im in images.items():
        h = im.tobytes()
        assert h not in seen, ("贴图重复", name, seen.get(h))
        seen[h] = name

    written, unchanged = 0, 0
    for path in sorted(files):
        data = files[path]
        old = open(path, "rb").read() if os.path.isfile(path) else None
        if old == data:
            unchanged += 1
            continue
        with open(path, "wb") as f:
            f.write(data)
        written += 1

    # 写后重读校验
    for iid, _z, _e in MATERIALS + CELLS:
        p = os.path.join(ITEM_TEX, iid + ".png")
        im = Image.open(p)
        assert im.size == (16, 16) and im.mode == "RGBA", (iid, im.size, im.mode)
        cols = list(im.getdata())
        assert any(c[3] > 0 for c in cols) and any(c[3] == 0 for c in cols), (iid, "空图或满图")
        assert all(max(c[0], c[1], c[2]) <= MAXCH for c in cols if c[3] > 0), iid
        assert os.path.isfile(os.path.join(ITEM_MODEL, iid + ".json")), iid
    assert Image.open(os.path.join(BLOCK_TEX, "spodumene.png")).size == (16, 16)
    for fid, *_ in FLUIDS:
        for sfx, want_size in (("still", (16, 512)), ("flow", (32, 1024))):
            p = os.path.join(BLOCK_TEX, fid + "_" + sfx + ".png")
            im = Image.open(p)
            assert im.size == want_size and im.mode == "RGBA", (fid, sfx, im.size)
            mp = p + ".mcmeta"
            assert os.path.isfile(mp), (fid, sfx, "missing .mcmeta")
            meta = json.load(open(mp, encoding="utf-8"))
            assert "animation" in meta, (fid, sfx, meta)
        assert os.path.isfile(os.path.join(BLOCKSTATE, fid + ".json"))
        assert os.path.isfile(os.path.join(BLOCK_MODEL, fid + ".json"))
        assert os.path.isfile(os.path.join(ITEM_MODEL, fid + "_bucket.json"))
        bm = json.load(open(os.path.join(ITEM_MODEL, fid + "_bucket.json"), encoding="utf-8"))
        assert bm["fluid"] == "unit_operations:" + fid
    for lg in ("zh_cn", "en_us"):
        L = json.load(open(os.path.join(LANG_DIR, lg + ".json"), encoding="utf-8"))
        for iid, *_ in MATERIALS + CELLS:
            assert "item.unit_operations." + iid in L
        assert "block.unit_operations.spodumene" in L and "item.unit_operations.spodumene" in L
        for fid, *_ in FLUIDS:
            assert "fluid_type.unit_operations." + fid in L
            assert "block.unit_operations." + fid in L
            assert "item.unit_operations." + fid + "_bucket" in L
        for nid in RESEARCH_NODES_EN:
            for fld in ("title", "sub", "desc"):
                assert "gui.unit_operations.research_node." + nid + "." + fld in L, (lg, nid, fld)
    # 引用存在性：矿脉 JSON 指向的方块 / 标签 / 像素
    vc = json.load(open(os.path.join(CONF, "spodumene_vein.json"), encoding="utf-8"))
    assert vc["config"]["raw"]["Name"] == "unit_operations:spodumene"
    assert os.path.isfile(os.path.join(TAG_BLOCK, "spodumene_replaceables.json"))
    assert os.path.isfile(os.path.join(TAG_BIOME, "has_spodumene.json"))
    pt = json.load(open(os.path.join(DATA, "minecraft", "tags", "block", "mineable",
                                     "pickaxe.json"), encoding="utf-8"))
    assert "unit_operations:spodumene" in pt["values"]
    it = json.load(open(os.path.join(DATA, "minecraft", "tags", "block",
                                     "needs_iron_tool.json"), encoding="utf-8"))
    assert "unit_operations:spodumene" in it["values"]

    prev = compose_preview(images)
    old = open(PREVIEW, "rb").read() if os.path.isfile(PREVIEW) else None
    prev_w = old != prev
    if prev_w:
        with open(PREVIEW, "wb") as f:
            f.write(prev)

    zl = len(json.load(open(os.path.join(LANG_DIR, "zh_cn.json"), encoding="utf-8")))
    el = len(json.load(open(os.path.join(LANG_DIR, "en_us.json"), encoding="utf-8")))
    print("battery materials assets (Wave 2):")
    print("  items      : 19 materials + 5 cells (+ spodumene block item) · textures 24 + ore 1")
    print("  fluids     : %d × {still 16x512/32f, flow 32x1024/32f, 2 mcmeta, block model, blockstate, bucket model}" % len(FLUIDS))
    print("  lang       : +%d zh / +%d en (zh total %d, en total %d)" % (zh_add, en_add, zl, el))
    print("  written    : %d files, unchanged %d; preview %s"
          % (written, unchanged, "written" if prev_w else "unchanged"))
    print("  preview    : %s" % PREVIEW)


if __name__ == "__main__":
    main()
