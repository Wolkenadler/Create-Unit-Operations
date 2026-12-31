#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_metallurgy_lang.py —— 冶金机器 4 台的研究节点 / JEI 信息 lang 键生成器（2026-12-28；
2026-12-31 金属链优化熔铸炉整机/中控台移除，MIDS 去掉 melting_furnace；其字典条目为历史数据、不再写入）。

只插入缺失键（不重写既有键），另有 OVERWRITE_KEYS 白名单：
  · gui.unit_operations.research_node.<mid>.{title,sub,desc}（zh 取自 research_tree_data.NODE_DEFS；
    en 为本脚本内置译文）
  · jei.unit_operations.info.<mid>.1（中控台 JEI 信息页）
  · gui.unit_operations.manual.machine.<mid>（手册机器页标题，备用）
  · OVERWRITE_KEYS 里的已有键也会以本脚本为准覆盖（roasting_kiln JEI 尺寸笔误；
    2026-12-28 熔铸炉 5→10 条机器配方后同步 melting_furnace 的节点 title/sub/desc 与 JEI 信息，
    以及 chemical_engineering 的节点 title/sub/desc 化学池 38 条新口径）。
  2026-12-30 金属锭装备梯度 R2：melting_furnace 10→11 条机器配方（+钢锭 / 不锈钢锭），
    节点 desc 与中英文 JEI 信息同步（zh 节点 desc 仍以 research_tree_data.NODE_DEFS 为唯一来源）。
  2026-12-30 JEI 按机器拆分分类：ZH_JEI / EN_JEI 里 leaching_vat / roasting_kiln /
    melting_furnace 三条信息页改指「本机自己的 JEI 配方分类」（对着对应中控台按 U），
    不再写旧的共用大分类标题；直接定点改 lang 后须校验本脚本真值 == lang（不整份重写）。
跑法：python 工具/gen_metallurgy_lang.py
"""
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang")

MIDS = ["leaching_vat", "roasting_kiln", "vacuum_arc_furnace", "sintering_furnace", "filter_press"]

EN_NODE = {
    "leaching_vat": (
        "Leaching Vat", "Ore leaching · concentrate refining",
        "The Leaching Vat (8×3×3) leaches crushed ore with 4 ore-class reagent recipes to refine concentrate (12 machine recipes: sulfide / apatite / fluorite → 500 mB sulfuric acid + 500 mB water; ilmenite / manganese → 1000 mB sulfuric acid + 500 mB water; nickel / wolframite → 500 mB sodium hydroxide solution + 500 mB water; cassiterite / borax → 1000 mB water gravity wash, unheated; 100 ticks · 3000 FE · 24 SU; wash unheated, others heated). O-11: no longer one uniform water + calcite recipe. Console sample = crushed pyrite, center = calcite."),
    "roasting_kiln": (
        "Roasting Kiln", "Oxidizing roast · concentrate calcination",
        "The Roasting Kiln (8×4×3) oxidizes and calcines concentrate in an inclined rotary shell (8 machine recipes: refined_smelt_{pyrite→2 sulfur dust, ilmenite→2 titanium dioxide, molybdenite→2 molybdenum concentrate, wolframite→2 tungsten concentrate}; raw ore + coal → sulfur dust / titanium dioxide + 1 iron nugget; tungsten concentrate + 500 mB NaOH solution → tungsten oxide; TiO2 + coal → titanium sponge). Simplifications: titanium sponge uses carbothermal reduction (O-02, not Kroll TiCl4/Mg); tungsten concentrate + NaOH one step to WO3 (O-12); pyrite main line discards iron and the roast bypass gives only 1 nugget (O-13, 0.5× shortcut). Console sample = refined pyrite, center = refractory clay."),
    "melting_furnace": (
        "Melting Furnace", "Induction melting · tilting cast",
        "The Melting Furnace (7×3×4) melts powder in an induction crucible and tilts to cast ingots (11 machine recipes since 2026-12-30: 2 refined copper → high-purity copper ingot, 2 sponge iron → high-purity iron ingot, zinc oxide + coal → high-purity zinc ingot; 5 concentrate + coal reduction smelts refined_smelt_{cassiterite→2 tin ingots, cobalt→2 cobalt ingots, galena→2 lead ingots, manganese→2 manganese ingots, nickel→2 nickel ingots} each with 1 slag byproduct; NdFeB alloy = 2 neodymium + 14 iron + 1 borax dust → 1 alloy; steel ingot = 2 high-purity iron ingots + 1 graphite powder → 2 steel ingots (160 ticks · 9600 FE · 48 SU · high heat); stainless steel ingot = 2 high-purity iron ingots + 1 chromium ingot + 1 nickel ingot → 2 stainless steel ingots (200 ticks · 12000 FE · 48 SU · high heat); other recipes 120 ticks · 7200 FE · 48 SU · high heat; solder (= tin ingot + lead ingot → 2 solder ingots) moved to Create heated mixing ore_solder_alloy on 2026-12-30). Duplicate-ingot cleanup (2026-12-30): molybdenum ingot is now exclusive to the Vacuum Sintering Furnace (sinter_molybdenum) and tungsten ingot to the Vacuum Arc Furnace (metal_tungsten_ingot_vacuum). Simplifications: borax as boron source for NdFeB (O-04, no FeB / elemental boron); Sn/Pb 1:1 solder ≈ Sn36Pb64 (O-08). Console sample = tungsten concentrate, center = crucible."),
    "vacuum_arc_furnace": (
        "Vacuum Arc Furnace", "Vacuum consumable arc · titanium ingot",
        "The Vacuum Arc Furnace (5×5×4) melts reactive metals inside a sealed vacuum shell using a vertical consumable electrode and a water-cooled copper crucible (3 machine recipes: 2 titanium sponge → titanium ingot (200 ticks · 24000 FE · 64 SU · high heat); nickel superalloy VAR remelt (2 nickel + chromium + iron + tungsten → 2 nickel superalloy ingots); 2 tungsten powder → tungsten ingot (vacuum arc, 160 ticks · 19200 FE · 64 SU); GAS port for argon). Simplification: upstream titanium sponge is still carbothermal TiO2 + coal reduction (O-02); the VAR furnace only handles downstream melting. Console sample = titanium sponge, center = graphite electrode."),
    "sintering_furnace": (
        "Vacuum Sintering Furnace", "Vacuum / atmosphere sintering · NdFeB",
        "The Vacuum Sintering Furnace (7×3×4) sinters in a graphite heated chamber inside a thick brick shell (14 machine recipes: NdFeB green compact → sintered NdFeB magnet; 2 molybdenum powder → molybdenum ingot (powder-metallurgy sintering); 2 graphite powder + refractory clay → graphite electrode; hard-phase / composite billet / battery cathode / special steel sintering, etc.; NdFeB alloy → NdFeB powder moved to Create milling ndfeb_powder on 2026-12-30; GAS port for argon / hydrogen). Simplifications: borax as boron source for NdFeB (O-04, no FeB / elemental boron); vacuum / atmosphere sintering is approximated. Console sample = NdFeB alloy, center = graphite electrode."),
    "filter_press": (
        "Plate-and-Frame Filter Press", "Plate-and-frame filtration · leach liquor solid-liquid separation",
        "The Plate-and-Frame Filter Press (3×2×3, P1) separates rare-earth leach liquor into filtrate and filter cake: 1000 mB rare-earth leachate + 1 filter cloth → 800 mB rare-earth filtrate + 1 filter cake (160 ticks · 4800 FE · 32 SU · unheated). Controller (1,0,2) south; ITEM_IN (0,0,2) west (cloth, first layer left of the controller), ITEM_OUT (2,0,2) east (cake, first layer right of the controller), FLUID_IN (0,0,1) west, FLUID_OUT (1,0,0) north, FE (2,0,1) east, STRESS (0,1,0) west; blueprint: 板框压滤机蓝图.nbt. Replaces the retired Create Mechanical Press + basin transitional recipe (O-10: the 200 mB difference goes into the cake, filter cloth consumed per batch). Console centre = filter cloth (auxiliary = iron sheet)."),
}

ZH_JEI = {
    "leaching_vat": "【倍矿路线 A】选矿浸出槽（8×3×3）：碎矿 + 4 类药方 → 精矿 ×1（12 条机器配方 refine_<矿>：硫化矿/磷灰石/萤石 硫酸 500+水 500；钛铁矿/锰 硫酸 1000+水 500；镍/黑钨 NaOH 500+水 500；锡石/硼砂 水 1000 重选不加热；100 刻 · 3000 FE · 24 SU；O-11 不再统一水+方解石）。配方在本机自己的 JEI 配方分类里；搜「倍矿」或对着中控台按 U 查看。控制器 (3,0,2) 朝南；FE 北 (5,0,0)、应力西 (0,0,0)、液体进东 (7,0,1)；物品进 (0,0,2) / 物品出 (6,0,2) 朝南。蓝图「选矿浸出槽蓝图.nbt」。",
    "roasting_kiln": "【倍矿路线 A】焙烧回转窑（8×4×3）：精矿氧化焙烧 / 原矿+煤焙烧 / 钨精矿+NaOH 500 → 三氧化钨 / 二氧化钛+煤 → 海绵钛 / 氟碳铈矿粗矿 → 焙烧氟碳铈矿 / 锂辉石焙烧，共 10 条机器配方（含倍矿 refined_smelt_{pyrite,ilmenite,molybdenite,wolframite} → 硫磺粉/二氧化钛/钼精矿/钨精矿 ×2；100–200 刻 · 40–45 FE/刻 · 32 SU）。配方在本机自己的 JEI 配方分类里，对着中控台按 U 查看。已知简化：海绵钛碳热还原（O-02）、钨一步 WO3（O-12）、黄铁矿主线铁全丢/旁路仅 1 铁粒（O-13）。控制器 (4,0,2) 朝南；FE 东 (7,0,0)、应力北 (4,0,0)、液体进西 (0,0,0)；物品进 (0,0,2) / 物品出 (7,0,2) 朝南。蓝图「焙烧回转窑蓝图.nbt」。",
    "melting_furnace": "【倍矿路线 A】熔铸炉（7×3×4）：感应坩埚熔化粉料并倾动浇铸成锭，11 条机器配方（精炼铜/海绵铁 → 对应高纯锭；氧化锌+煤 → 高纯锌锭；5 条倍矿精矿+煤还原熔炼 refined_smelt_{cassiterite,cobalt,galena,manganese,nickel} → 锭×2 + 1 熔炼渣，渣再经 create:mixing 的 slag_recover_a_<矿> 回收 1 锭；钕铁硼合金 2 钕+14 铁+1 硼砂；钢锭 = 高纯铁锭×2 + 石墨粉×1 → 钢锭×2（160 刻 · 9600 FE · 48 SU · 高温）；不锈钢锭 = 高纯铁锭×2 + 铬锭×1 + 镍锭×1 → 不锈钢锭×2（200 刻 · 12000 FE · 48 SU · 高温）；其余配方 120 刻 · 7200 FE · 48 SU · 高温）。2026-12-30 焊锡（锡锭+铅锭 → ×2）迁回 Create 加热搅拌 ore_solder_alloy；钼锭已归真空烧结炉、钨锭已归真空电弧炉（本炉不再双写）。配方在本机自己的 JEI 配方分类里，对着中控台按 U 查看。已知简化：NdFeB 硼砂作硼源（O-04）、焊料 Sn/Pb 1:1（O-08）。控制器 (3,0,3) 朝南；FE 西 (0,0,0)、应力东 (6,0,0)；物品进 (0,0,3) 朝南 / 物品出 (6,0,2) 朝东。蓝图「熔铸炉蓝图.nbt」。",
    "vacuum_arc_furnace": "真空电弧炉（5×5×4）：3 条机器配方——海绵钛×2 → 钛锭（200 刻 · 24000 FE · 64 SU · 高温）；镍基高温合金 VAR 重熔（2 镍+铬+铁+钨 → 合金锭×2）；钨粉×2 → 钨锭（160 刻 · 19200 FE · 64 SU）；GAS 口接氩气保护。已知简化：上游海绵钛仍是碳热还原（O-02）。控制器 (2,0,3) 朝南；FE 东 (4,0,1)、应力北 (2,0,0)、气体口西 (0,0,1)；物品进 (0,0,3) / 物品出 (4,0,3) 朝南。蓝图「真空电弧炉蓝图.nbt」。",
    "sintering_furnace": "真空烧结炉（7×3×4）：14 条机器配方——钕铁硼生坯 → 烧结磁体（160 刻 · 19200 FE · 48 SU · 高温）；钼粉×2 → 钼锭（160 刻 · 19200 FE · 48 SU · 高温）；石墨粉×2+耐火黏土 → 石墨电极；另含硬质相 / 复合压坯 / 电池正极 / 特种钢等烧结配方；钕铁硼合金 → 钕铁硼粉 已于 2026-12-30 迁回 Create 磨石 ndfeb_powder（create:milling · 200 刻）；GAS 口接氩气/氢气。已知简化：NdFeB 硼砂作硼源（O-04）。控制器 (3,0,3) 朝南；FE 东 (6,0,0)、应力西 (0,0,1)、气体口北 (2,0,0)；物品进 (0,0,3) / 物品出 (6,0,3) 朝南。蓝图「真空烧结炉蓝图.nbt」。",
    "filter_press": "板框压滤机（3×2×3）：稀土浸出液压滤——1000 mB 稀土浸出液 + 滤布 ×1 → 800 mB 稀土滤液 + 滤饼 ×1（160 刻 · 4800 FE · 32 SU · 常温不加热；O-10：200 mB 差额计入滤饼、滤布每批消耗）。正式多方块替代已退役的 Create 机械压机 + 工作盆过渡做法。控制器 (1,0,2) 朝南；物品进 (0,0,2) 朝西（中控台左侧第一层）、物品出 (2,0,2) 朝东（中控台右侧第一层）、液体进 (0,0,1) 朝西、液体出 (1,0,0) 朝北、FE (2,0,1) 朝东、应力 (0,1,0) 朝西。蓝图「板框压滤机蓝图.nbt」。",
}

EN_JEI = {
    "leaching_vat": "[Ore Multiplication Route A] Leaching Vat (8×3×3): crushed ore + 4 ore-class reagent recipes → 1 refined concentrate (12 machine recipes refine_<ore>: sulfide/apatite/fluorite 500 H2SO4 + 500 water; ilmenite/manganese 1000 H2SO4 + 500 water; nickel/wolframite 500 NaOH solution + 500 water; cassiterite/borax 1000 water gravity wash, unheated; 100 ticks · 3000 FE · 24 SU; O-11 no longer uniform water + calcite). Recipes live in this machine's own JEI recipe category; search '倍矿' or press U on its console. Controller (3,0,2) south; FE north (5,0,0), STRESS west (0,0,0), FLUID_IN east (7,0,1); item in (0,0,2) / out (6,0,2) south. Blueprint: 选矿浸出槽蓝图.nbt.",
    "roasting_kiln": "[Ore Multiplication Route A] Roasting Kiln (8×4×3): concentrate oxidizing roast / raw ore + coal roast / tungsten concentrate + 500 mB NaOH → tungsten oxide / TiO2 + coal → titanium sponge / bastnasite crushed → roasted bastnasite / spodumene roast — 10 machine recipes (including multiplication refined_smelt_{pyrite,ilmenite,molybdenite,wolframite} → 2 sulfur dust / titanium dioxide / molybdenum concentrate / tungsten concentrate; 100–200 ticks · 40–45 FE/t · 32 SU). Recipes live in this machine's own JEI recipe category - press U on its console. Simplifications: carbothermal titanium sponge (O-02), one-step WO3 (O-12), pyrite iron loss / 1-nugget bypass (O-13). Controller (4,0,2) south; FE east (7,0,0), STRESS north (4,0,0), FLUID_IN west (0,0,0); item in (0,0,2) / out (7,0,2) south. Blueprint: 焙烧回转窑蓝图.nbt.",
    "melting_furnace": "[Ore Multiplication Route A] Melting Furnace (7×3×4): induction crucible melting + tilting cast ingots, 11 machine recipes (refined copper, sponge iron → high-purity ingots; zinc oxide + coal → high-purity zinc ingot; 5 multiplication concentrates + coal reduction smelt refined_smelt_{cassiterite,cobalt,galena,manganese,nickel} → 2 ingots + 1 smelt slag, the slag is then recovered in create:mixing slag_recover_a_<ore> for 1 more ingot; NdFeB alloy 2 Nd + 14 Fe + 1 borax; steel ingot 2 high-purity iron ingots + 1 graphite powder → 2 steel ingots (160 ticks · 9600 FE · 48 SU · high heat); stainless steel ingot 2 high-purity iron ingots + 1 chromium ingot + 1 nickel ingot → 2 stainless steel ingots (200 ticks · 12000 FE · 48 SU · high heat); other recipes 120 ticks · 7200 FE · 48 SU · high heat; solder tin + lead → 2 moved back to Create heated mixing ore_solder_alloy on 2026-12-30). Recipes live in this machine's own JEI recipe category - press U on its console. Simplifications: borax boron source (O-04), Sn/Pb 1:1 solder (O-08). Controller (3,0,3) south; FE west (0,0,0), STRESS east (6,0,0); item in (0,0,3) south / out (6,0,2) east. Blueprint: 熔铸炉蓝图.nbt.",
    "vacuum_arc_furnace": "Vacuum Arc Furnace (5×5×4): 3 machine recipes — 2 titanium sponge → titanium ingot (200 ticks · 24000 FE · 64 SU · high heat); nickel superalloy VAR remelt (2 Ni + Cr + Fe + W → 2 superalloy ingots); 2 tungsten powder → tungsten ingot (160 ticks · 19200 FE · 64 SU); GAS port for argon. Simplification: upstream titanium sponge is still carbothermal (O-02). Controller (2,0,3) south; FE east (4,0,1), STRESS north (2,0,0), GAS west (0,0,1); item in (0,0,3) / out (4,0,3) south. Blueprint: 真空电弧炉蓝图.nbt.",
    "sintering_furnace": "Vacuum Sintering Furnace (7×3×4): 14 machine recipes — NdFeB green compact → sintered magnet (160 ticks · 19200 FE · 48 SU · high heat); 2 molybdenum powder → molybdenum ingot (160 ticks · 19200 FE · 48 SU · high heat); 2 graphite powder + refractory clay → graphite electrode; hard-phase / composite billet / battery cathode / special steel sintering, etc.; NdFeB alloy → NdFeB powder moved back to Create milling ndfeb_powder (200 ticks) on 2026-12-30; GAS port for argon/hydrogen. Simplification: borax boron source for NdFeB (O-04). Controller (3,0,3) south; FE east (6,0,0), STRESS west (0,0,1), GAS north (2,0,0); item in (0,0,3) / out (6,0,3) south. Blueprint: 真空烧结炉蓝图.nbt.",
    "filter_press": "Plate-and-Frame Filter Press (3×2×3): rare-earth leach-liquor filtration — 1000 mB rare-earth leachate + 1 filter cloth → 800 mB rare-earth filtrate + 1 filter cake (160 ticks · 4800 FE · 32 SU · unheated; O-10: the 200 mB difference goes into the cake, filter cloth consumed per batch). Proper multiblock replacing the retired Create Mechanical Press + basin transitional recipe. Controller (1,0,2) south; item in (0,0,2) west (first layer left of the controller), item out (2,0,2) east (first layer right of the controller), FLUID_IN (0,0,1) west, FLUID_OUT (1,0,0) north, FE (2,0,1) east, STRESS (0,1,0) west. Blueprint: 板框压滤机蓝图.nbt.",
}

MANUAL_ZH = {
    "leaching_vat": "选矿浸出槽 8×3×3", "roasting_kiln": "焙烧回转窑 8×4×3",
    "melting_furnace": "熔铸炉 7×3×4", "vacuum_arc_furnace": "真空电弧炉 5×5×4",
    "sintering_furnace": "真空烧结炉 7×3×4", "filter_press": "板框压滤机 3×2×3",
}
MANUAL_EN = {
    "leaching_vat": "Leaching Vat 8×3×3", "roasting_kiln": "Roasting Kiln 8×4×3",
    "melting_furnace": "Melting Furnace 7×3×4", "vacuum_arc_furnace": "Vacuum Arc Furnace 5×5×4",
    "sintering_furnace": "Vacuum Sintering Furnace 7×3×4",
    "filter_press": "Plate-and-Frame Filter Press 3×2×3",
}


# 非冶金节点但本脚本同步的节点（zh 取 research_tree_data.NODE_DEFS；en 为内置译文）。
EXTRA_NODE_IDS = ["chemical_engineering"]
EN_EXTRA_NODE = {
    "chemical_engineering": (
        "Chemical Engineering", "Chemical Reaction Pool processes",
        "The Chemical Reaction Pool now has 75 recipes (2026-12-30 detour audit: rock_salt_solution / fab_chem_photoresist / fab_chem_e_beam_resist / chem_pool_coolant moved back to Create mixing): 4 original + 12 migrated in batch 1 + 22 migrated in batch 5 (rare-earth hydrometallurgy / extraction 11 = 9 re_* + 2 p507; 9 chip chemicals; 2 old acid line) + 1 coolant + 3 migrated by L14 (molten_salt / rock_salt_solution / rock_alumina) + 1 2-ethylhexanol (O-06: real alkylation feedstock for P507, approximated from ethanol + formaldehyde + hydrogen; P507 now consumes 2-ethylhexanol with benzene as an approximate diluent). Known simplifications: press-filter 1000→800 mB 200 mB difference absorbed into filter cake and cloth consumed per batch (O-10, now run in the Plate-and-Frame Filter Press filter_press instead of the retired Create press + basin); tungsten concentrate + NaOH one-step WO3 (O-12); pyrite main line discards iron (O-13); Create-borrowed processing recipes keep Create default time (O-14); carbothermal titanium (O-02), borax boron source for NdFeB (O-04), Sn/Pb 1:1 solder as a Sn36Pb64 approximation and nickel superalloy with 45 wt% W (5 ingots in, 2 out) (O-08). O-09: galena slag recovery now gives 15% silver nugget; La2O3 / rare-earth phosphor have downstream uses."),
}


def load_node_defs():
    spec = importlib.util.spec_from_file_location("rtd", os.path.join(HERE, "research_tree_data.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {d[0]: d for d in mod.NODE_DEFS}


# 明确允许覆盖的既有键（其余既有键一律保持原值、不重写）。
OVERWRITE_KEYS = {
    "gui.unit_operations.research_node.chemical_engineering.title",
    "gui.unit_operations.research_node.chemical_engineering.sub",
    "gui.unit_operations.research_node.chemical_engineering.desc",
}
for _mid in MIDS:
    OVERWRITE_KEYS |= {
        "jei.unit_operations.info." + _mid + ".1",
        "gui.unit_operations.research_node." + _mid + ".title",
        "gui.unit_operations.research_node." + _mid + ".sub",
        "gui.unit_operations.research_node." + _mid + ".desc",
    }


def insert_keys(path, additions):
    s = open(path, encoding="utf-8").read()
    changed = 0
    for key, val in additions:
        kjson = json.dumps(key, ensure_ascii=False)
        vjson = json.dumps(val, ensure_ascii=False)
        if kjson in s:
            if key in OVERWRITE_KEYS:
                pat = re.compile(re.escape(kjson)
                                 + r'(\s*:\s*)("(?:[^"\\]|\\.)*")')
                m = pat.search(s)
                if m is not None and m.group(2) != vjson:
                    s = s[:m.start(2)] + vjson + s[m.end(2):]
                    changed += 1
            continue
        j = s.rstrip().rfind("}")
        prefix = s[:j].rstrip()
        if not prefix.endswith(","):
            prefix += ","
        s = prefix + "\n  %s: %s\n" % (kjson, vjson) + s[j:]
        changed += 1
    if changed:
        json.loads(s)  # 插完必须仍是合法 JSON
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    return changed


def main():
    defs = load_node_defs()
    zh_add, en_add = [], []
    for mid in MIDS:
        d = defs[mid]
        _id, title, sub, _branch, _rank, _pre, _sample, _machine, desc, _gate = d
        pfx = "gui.unit_operations.research_node." + mid
        zh_add += [(pfx + ".title", title), (pfx + ".sub", sub), (pfx + ".desc", desc)]
        et, es, ed = EN_NODE[mid]
        en_add += [(pfx + ".title", et), (pfx + ".sub", es), (pfx + ".desc", ed)]
        zh_add += [("jei.unit_operations.info." + mid + ".1", ZH_JEI[mid]),
                   ("gui.unit_operations.manual.machine." + mid, MANUAL_ZH[mid])]
        en_add += [("jei.unit_operations.info." + mid + ".1", EN_JEI[mid]),
                   ("gui.unit_operations.manual.machine." + mid, MANUAL_EN[mid])]
    for nid in EXTRA_NODE_IDS:
        d = defs[nid]
        _id, title, sub, _branch, _rank, _pre, _sample, _machine, desc, _gate = d
        pfx = "gui.unit_operations.research_node." + nid
        zh_add += [(pfx + ".title", title), (pfx + ".sub", sub), (pfx + ".desc", desc)]
        et, es, ed = EN_EXTRA_NODE[nid]
        en_add += [(pfx + ".title", et), (pfx + ".sub", es), (pfx + ".desc", ed)]
    a1 = insert_keys(os.path.join(LANG_DIR, "zh_cn.json"), zh_add)
    a2 = insert_keys(os.path.join(LANG_DIR, "en_us.json"), en_add)
    print("metallurgy lang: zh +%d en +%d" % (a1, a2))


if __name__ == "__main__":
    main()
