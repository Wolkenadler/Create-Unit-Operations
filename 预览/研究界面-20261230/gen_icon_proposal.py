# -*- coding: utf-8 -*-
"""生成 预览/研究界面-20261230/图标方案.html（63 个研究节点代表物图标方案，幂等）。

用法：python 预览/研究界面-20261230/gen_icon_proposal.py
数据源（只读）：research_tree.json + lang/zh_cn.json + textures/item + textures/block（只校验存在，不复制贴图）。
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TREE_JSON = ROOT / "src/main/resources/data/unit_operations/research_tree.json"
LANG_JSON = ROOT / "src/main/resources/assets/unit_operations/lang/zh_cn.json"
TEX_ROOT = ROOT / "src/main/resources/assets/unit_operations/textures"
OUT = HERE / "图标方案.html"

BRANCH_ZH = {
    "root": "基础/起点", "chem": "化工与电解", "gas": "气体化工", "metal": "冶金与材料",
    "fab": "硅片前道", "mask": "掩模与光刻", "back": "后道封装",
}
SPECIAL_IID = {
    ("block", "void_star_distillate_still"): "unit_operations:void_star_distillate",
    ("block", "void_breath_distillate_still"): "unit_operations:void_breath_distillate",
    ("block", "void_residue_still"): "unit_operations:void_residue",
    ("block", "bedrock_alloy_block"): "unit_operations:bedrock_alloy_block",
}
ICON_DIRS = {"item": ("item", "../../src/main/resources/assets/unit_operations/textures/item/"),
             "block": ("block", "../../src/main/resources/assets/unit_operations/textures/block/")}


def opt(kind, tex, name, cat, iid=None):
    if iid is None:
        iid = SPECIAL_IID.get((kind, tex), f"unit_operations:{tex}")
    return {"kind": kind, "tex": tex, "name": name, "cat": cat, "iid": iid,
            "rel": ICON_DIRS[kind][1] + tex + ".png"}


def I(tex, name, cat, iid=None):
    return opt("item", tex, name, cat, iid)


def B(tex, name, cat, iid=None):
    return opt("block", tex, name, cat, iid)


# 代表物方案：primary = (选项, 依据一句话, 是否待定) + alts(2~3)
# cat: 产物 / 原料
ICONS = {
    # ── P0 起步 ──
    "basic_computing": ([
        I("blank_punch_card", "空白打孔卡", "产物"),
        I("spent_punch_card", "废打孔卡", "产物"),
        I("manual", "工法手册", "产物"),
        I("quartz_resonator", "石英谐振器", "产物"),
    ], "研究流程的起点程序卡（终端开机即完成，不耗卡）", False),
    "electrolysis": ([
        I("electrolytic_copper", "精炼铜", "产物"),
        I("high_purity_copper_ingot", "高纯铜锭", "产物"),
        I("neodymium_metal", "钕锭", "产物"),
        I("graphite_electrode", "石墨电极", "原料"),
    ], "电解精炼铜主产物（电解线代表产物）", False),
    "arc_smelting": ([
        I("silicon_ingot", "冶金硅锭", "产物"),
        I("graphite_powder", "石墨粉", "产物"),
        I("graphite_electrode", "石墨电极", "原料"),
        I("quartz_dust", "石英粉", "原料"),
    ], "电弧炉硅热还原主产物（整条硅链起点）", False),
    "leaching_vat": ([
        I("refined_pyrite", "精制硫铁矿", "产物"),
        I("crushed_pyrite", "硫铁矿粗矿", "原料"),
        I("refined_wolframite", "精制钨锰铁矿", "产物"),
        I("tailings", "尾矿", "产物"),
    ], "浸出精制典型产物（精制矿）", False),

    # ── P1 基础工业 ──
    "chemical_engineering": ([
        I("boric_acid", "硼酸", "产物"),
        I("borosilicate_glass", "硼硅玻璃", "产物"),
        I("gypsum", "石膏", "产物"),
        I("photoresist", "光刻胶", "产物"),
    ], "化学池硫酸线典型产物（硼砂 + 硫酸 → 硼酸）", False),
    "lathe": ([
        I("spindle_unit", "主轴", "产物"),
        I("ball_screw", "滚珠丝杠", "产物"),
        I("turning_tool", "车刀", "产物"),
        I("spindle_blank", "主轴坯", "产物"),
    ], "车床车削代表产物（主轴单元）", False),
    "organic_chemicals": ([
        I("control_pcb", "控制电路板", "产物"),
        I("novolak_resin", "酚醛树脂", "产物"),
        I("carbon_fiber", "碳纤维", "产物"),
        I("phenolic_laminate", "酚醛层压板", "产物"),
    ], "有机化工链终端产物（覆铜板 → 蚀刻电路板）", False),
    "lead_acid_storage": ([
        I("dry_battery", "干电池", "产物"),
        I("lead_oxide", "氧化铅", "产物"),
        I("lead_ingot", "铅锭", "原料"),
    ], "铅酸电池本体无独立物品贴图；暂以干电池贴图代表电池", True),
    "atmosphere_collector": ([
        I("gas_bottle_b2_win", "气瓶", "产物"),
        I("high_purity_iron_ingot", "高纯铁锭", "原料"),
        I("borosilicate_glass", "硼硅玻璃", "原料"),
    ], "空气混合气无独立图标，以气瓶代表取气产物", True),
    "bottling_station": ([
        I("gas_bottle_b2_win", "气瓶", "产物"),
        I("high_purity_iron_ingot", "高纯铁锭", "原料"),
        I("borosilicate_glass", "硼硅玻璃", "原料"),
    ], "灌装台核心产物（便携气瓶，灌装 / 放气）", False),
    "clean_station": ([
        I("clean_wafer", "洁净硅片", "产物"),
        I("cleaned_substrate", "清洗后基板", "产物"),
        I("boric_acid", "硼酸", "原料"),
        I("fused_silica_substrate", "熔融石英基板", "产物"),
    ], "清洗站主产物（洁净硅片 / 清洗后基板）", False),
    "filter_press": ([
        I("filter_cake", "滤饼", "产物"),
        I("filter_cloth", "滤布", "原料"),
        I("rare_earth_sulfate", "稀土硫酸盐", "产物"),
    ], "压滤固液分离产物（滤饼；滤液去稀土沉析）", False),
    "polisher": ([
        I("polished_wafer", "抛光硅片", "产物"),
        I("alumina", "氧化铝", "原料"),
        I("quartz_dust", "石英粉", "原料"),
        I("fused_silica_substrate", "熔融石英基板", "产物"),
    ], "抛光机主产物（CMP 抛光硅片）", False),
    "roasting_kiln": ([
        I("titanium_sponge", "海绵钛", "产物"),
        I("tungsten_oxide", "三氧化钨", "产物"),
        I("refined_pyrite", "精制硫铁矿", "原料"),
        I("roasted_bastnasite", "焙烧氟碳铈矿", "产物"),
    ], "焙烧 / 煅烧代表产物（钛铁矿 → 海绵钛）", False),
    "spin_coater": ([
        I("coated_wafer", "涂胶晶圆", "产物"),
        I("photoresist", "光刻胶", "原料"),
        I("e_beam_resist", "电子束光刻胶", "原料"),
        I("oxidized_wafer", "氧化硅片", "原料"),
    ], "旋涂主产物（涂胶晶圆）", False),
    "magnetic_press": ([
        I("ndfeb_green_compact", "钕铁硼生坯", "产物"),
        I("ndfeb_powder", "钕铁硼粉", "原料"),
        I("neodymium_metal", "钕锭", "原料"),
        I("ndfeb_magnet", "钕铁硼磁体", "产物"),
    ], "磁场取向成型产物（钕铁硼生坯）", False),
    "nimh_storage": ([
        I("hydrogen_storage_alloy", "储氢合金", "产物"),
        I("dry_battery", "干电池", "产物"),
        I("nickel_ingot", "镍锭", "原料"),
        I("manganese_ingot", "锰锭", "原料"),
    ], "镍氢电池本体无独立物品贴图；取核心产物储氢合金", True),
    "cryo_air_tower": ([
        I("alumina", "氧化铝", "原料"),
        I("gas_bottle_b2_win", "气瓶", "产物"),
        I("borosilicate_glass", "硼硅玻璃", "原料"),
    ], "分离气体（氧 / 氮 / 氩）无物品图标；暂用样件氧化铝", True),
    "ozone_generator": ([
        I("borosilicate_glass", "硼硅玻璃", "原料"),
        I("gas_bottle_b2_win", "气瓶", "产物"),
        I("sulfur_dust", "硫粉", "原料"),
    ], "臭氧为流体无物品图标；暂用样件硼硅玻璃", True),
    "gas_mixer": ([
        I("gas_bottle_b2_win", "气瓶", "产物"),
        I("borosilicate_glass", "硼硅玻璃", "原料"),
        I("control_pcb", "控制电路板", "原料"),
    ], "混配气无独立图标；气瓶与灌装台重复，待确认", True),
    "develop_station": ([
        I("developed_wafer_10um", "显影后的 10μm 晶圆", "产物"),
        I("developed_mask", "显影后掩模", "产物"),
        I("developed_wafer_1um", "显影后的 1μm 晶圆", "产物"),
        I("borosilicate_glass", "硼硅玻璃", "原料"),
    ], "显影站主产物（四档显影晶圆，取 10μm 档）", False),
    "inspect_station": ([
        I("inspected_mask", "检测后掩模", "产物"),
        I("defective_mask", "缺陷掩模", "产物"),
        I("mask_blank", "掩模基板", "原料"),
        I("developed_mask", "显影后掩模", "原料"),
    ], "检测合格产物（检测后掩模）", False),
    "pellicle_station": ([
        I("reticle_10um", "10μm 掩模版", "产物"),
        I("pellicle", "防护膜", "原料"),
        I("inspected_mask", "检测后掩模", "原料"),
        I("reticle_1um", "1μm 掩模版", "产物"),
    ], "贴膜后成品掩模版（取 10μm 档）", False),
    "steam_reformer": ([
        I("methanol", "甲醇", "产物"),
        I("graphite_electrode", "石墨电极", "原料"),
        I("sponge_iron", "海绵铁", "产物"),
        I("sulfur_dust", "硫粉", "产物"),
    ], "合成气下游产物（CO₂ + H₂ → 甲醇）", False),

    # ── P2 精密制造 ──
    "machine_tool": ([
        I("milling_cutter", "铣刀", "产物"),
        I("spindle_unit", "主轴", "原料"),
        I("work_table", "工作台", "产物"),
        I("machine_column", "旧机床立柱", "产物"),
    ], "卧式铣床加工产物（铣刀）", False),
    "melting_furnace": ([
        I("high_purity_copper_ingot", "高纯铜锭", "产物"),
        I("high_purity_iron_ingot", "高纯铁锭", "产物"),
        I("solder_ingot", "焊锡锭", "产物"),
        I("tungsten_concentrate", "钨精矿", "原料"),
    ], "感应熔炼浇铸产物（高纯铜锭）", False),
    "mask_writer": ([
        I("written_mask", "直写后掩模", "产物"),
        I("tungsten_ingot", "钨锭", "原料"),
        I("mask_blank", "掩模基板", "原料"),
        I("e_beam_resist", "电子束光刻胶", "原料"),
    ], "电子束直写产物（直写后掩模）", False),
    "sintering_furnace": ([
        I("ndfeb_magnet", "钕铁硼磁体", "产物"),
        I("tungsten_carbide", "碳化钨", "产物"),
        I("hard_phase_blend", "硬质相复合粉", "产物"),
        I("graphite_electrode", "石墨电极", "产物"),
    ], "真空烧结产物（钕铁硼磁体）", False),
    "sorting_table": ([
        I("low_grade_nickel", "低品位镍矿", "产物"),
        I("stone_grit", "石屑", "原料"),
        I("low_grade_galena", "低品位方铅矿", "产物"),
        I("tailings", "尾矿", "产物"),
    ], "分选产物 12 种低品位矿等概率，取低品位镍矿为代表待确认", True),
    "thermal_power": ([
        I("graphite_electrode", "石墨电极", "原料"),
        I("control_pcb", "控制电路板", "原料"),
        I("high_purity_copper_ingot", "高纯铜锭", "原料"),
    ], "发电产物为 FE 无物品图标；暂取样件石墨电极", True),
    "wafer_saw": ([
        I("diced_die", "裸片", "产物"),
        I("silicon_wafer", "硅片", "产物"),
        I("monocrystal_silicon_ingot", "单晶硅锭", "原料"),
        I("high_purity_iron_ingot", "高纯铁锭", "原料"),
    ], "划片产物（裸片）；切片产物硅片作备选", False),
    "zone_refiner": ([
        I("purified_silicon_ingot", "高纯多晶硅锭", "产物"),
        I("silicon_ingot", "冶金硅锭", "原料"),
        I("high_purity_copper_ingot", "高纯铜锭", "原料"),
    ], "区域熔炼提纯主产物（高纯多晶硅锭）", False),
    "die_attacher": ([
        I("die_attached", "贴片件", "产物"),
        I("diced_die", "裸片", "原料"),
        I("die_attach", "贴片胶", "原料"),
        I("lead_frame", "引线框架", "原料"),
    ], "贴片产物（贴装后裸片）", False),
    "crystal_puller": ([
        I("monocrystal_silicon_ingot", "单晶硅锭", "产物"),
        I("nd_laser_rod", "掺钕激光玻璃棒", "产物"),
        I("seed_crystal", "籽晶", "原料"),
        I("purified_silicon_ingot", "高纯多晶硅锭", "原料"),
    ], "直拉单晶主产物（单晶硅锭）", False),
    "cvd_furnace": ([
        I("purified_silicon_ingot", "高纯多晶硅锭", "产物"),
        I("oxidized_wafer", "氧化硅片", "产物"),
        I("graphite_electrode", "石墨电极", "原料"),
    ], "CVD 硅沉积产物与区域熔炼炉同为多晶硅锭，待确认是否改用氧化硅片", True),
    "sodium_ion_storage": ([
        I("sodium_ion_cell", "钠离子电芯", "产物"),
        I("sodium_cathode", "钠电正极材料", "产物"),
        I("hard_carbon", "硬碳负极材料", "产物"),
        I("sodium_carbonate", "碳酸钠", "原料"),
    ], "钠离子电池电芯（产物）", False),
    "wire_bonder": ([
        I("bonded_die", "键合件", "产物"),
        I("bond_wire", "键合丝", "原料"),
        I("diced_die", "裸片", "原料"),
        I("lead_frame", "引线框架", "原料"),
    ], "金线键合产物（键合件）", False),
    "ammonia_synthesis_tower": ([
        I("nickel_superalloy_ingot", "镍基高温合金锭", "原料"),
        I("high_purity_iron_ingot", "高纯铁锭", "原料"),
        I("gas_bottle_b2_win", "气瓶", "产物"),
    ], "氨 / 硝酸为流体无物品图标；暂用样件镍基高温合金锭", True),
    "package_station": ([
        I("molded_chip", "塑封件", "产物"),
        I("molding_compound", "塑封料", "原料"),
        I("bonded_die", "键合件", "原料"),
        I("novolak_resin", "酚醛树脂", "原料"),
    ], "环氧塑封产物（塑封件）", False),
    "tester": ([
        I("defective_chip", "次品芯片", "产物"),
        I("chip_10um", "10μm 芯片", "产物"),
        I("molded_chip", "塑封件", "原料"),
        I("chip_1um", "1μm 芯片", "产物"),
    ], "良品芯片贴图留给各档制程；测试机暂用次品芯片代表筛选，待确认", True),

    # ── P3 芯片制程 ──
    "vacuum_arc_furnace": ([
        I("titanium_ingot", "钛锭", "产物"),
        I("nickel_superalloy_ingot", "镍基高温合金锭", "产物"),
        I("iridium_ingot", "铱锭", "产物"),
        I("titanium_sponge", "海绵钛", "原料"),
    ], "真空自耗电弧熔炼产物（钛锭）", False),
    "lfp_blade_storage": ([
        I("lfp_blade_cell", "刀片电芯", "产物"),
        I("lfp_cathode", "磷酸铁锂正极材料", "产物"),
        I("iron_phosphate", "磷酸铁", "原料"),
        I("aluminum_foil", "铝箔", "原料"),
    ], "磷酸铁锂刀片电池电芯", False),
    "fuel_cell_power": ([
        I("graphite_electrode", "石墨电极", "原料"),
        I("control_pcb", "控制电路板", "原料"),
        I("hydrogen_storage_alloy", "储氢合金", "原料"),
        I("gas_bottle_b2_win", "气瓶", "原料"),
    ], "燃料电池本体无物品贴图，产物为水 / FE；暂用样件石墨电极", True),
    "furnace_station": ([
        I("oxidized_wafer", "氧化硅片", "产物"),
        I("passivated_wafer", "钝化晶圆", "产物"),
        I("clean_wafer", "洁净硅片", "原料"),
        I("fused_silica", "熔融石英", "产物"),
    ], "高温氧化产物（氧化硅片）", False),
    "etch_station": ([
        I("etched_wafer_10um", "刻蚀后的 10μm 晶圆", "产物"),
        I("etched_mask", "刻蚀后掩模", "产物"),
        I("silicon_wafer", "硅片", "原料"),
        I("etched_wafer_1um", "刻蚀后的 1μm 晶圆", "产物"),
    ], "四档晶圆刻蚀产物（取 10μm 档）", False),
    "lco_storage": ([
        I("lco_18650_cell", "钴酸锂电芯", "产物"),
        I("lco_cathode", "钴酸锂正极材料", "产物"),
        I("cobalt_ingot", "钴锭", "原料"),
        I("lithium_carbonate", "碳酸锂", "原料"),
    ], "钴酸锂电池电芯（18650）", False),
    "ncm_4680_storage": ([
        I("ncm_4680_cell", "大圆柱电芯", "产物"),
        I("ncm_cathode", "高镍三元正极材料", "产物"),
        I("ncm_precursor", "高镍三元前驱体", "原料"),
        I("silicon_carbon_anode", "硅碳负极材料", "产物"),
    ], "三元锂 4680 大圆柱电芯", False),
    "strip_station": ([
        I("patterned_wafer_10um", "图案化 10μm 晶圆", "产物"),
        I("stripped_mask", "去胶后掩模", "产物"),
        I("etched_wafer_10um", "刻蚀后的 10μm 晶圆", "原料"),
        I("polished_wafer", "抛光硅片", "原料"),
    ], "去胶后图形化晶圆（取 10μm 档）", False),
    "tier_10um": ([
        I("chip_10um", "10μm 芯片", "产物"),
        I("machine_control_module_10um", "10μm 机器控制模块", "产物"),
        I("reticle_10um", "10μm 掩模版", "原料"),
        I("exposed_wafer_10um", "已曝光的 10μm 晶圆", "产物"),
    ], "10μm 制程成品芯片", False),
    "solar_power": ([
        I("silicon_wafer", "硅片", "原料"),
        I("control_pcb", "控制电路板", "原料"),
        I("borosilicate_glass", "硼硅玻璃", "原料"),
    ], "光伏电站产物为 FE 无物品图标；暂用样件硅片", True),

    # ── P4 终局奇观 ──
    "sputter_station": ([
        I("ar_coated_substrate", "抗反射镀层基板", "产物"),
        I("chromed_substrate", "镀铬基板", "产物"),
        I("cleaned_substrate", "清洗后基板", "原料"),
        I("chromium_target", "铬靶材", "原料"),
    ], "磁控溅射闭环产物（抗反射镀层基板）", False),
    "tier_6um": ([
        I("chip_6um", "6μm 芯片", "产物"),
        I("machine_control_module_6um", "6μm 机器控制模块", "产物"),
        I("reticle_6um", "6μm 掩模版", "原料"),
        I("exposed_wafer_6um", "已曝光的 6μm 晶圆", "产物"),
    ], "6μm 制程成品芯片", False),
    "tier_3um": ([
        I("chip_3um", "3μm 芯片", "产物"),
        I("machine_control_module_3um", "3μm 机器控制模块", "产物"),
        I("quest_command_core", "任务指挥核心", "产物"),
        I("reticle_3um", "3μm 掩模版", "原料"),
    ], "3μm 制程成品芯片", False),
    "tier_1um": ([
        I("chip_1um", "1μm 芯片", "产物"),
        I("machine_control_module_1um", "1μm 机器控制模块", "产物"),
        I("quantum_control_core", "量子控制核心", "产物"),
        I("reticle_1um", "1μm 掩模版", "原料"),
    ], "1μm 制程成品芯片", False),
    "molecular_reassembly": ([
        I("iridium_ingot", "铱锭", "产物"),
        I("nd_laser_rod", "掺钕激光玻璃棒", "原料"),
        I("neodymium_oxide", "氧化钕", "原料"),
        I("tungsten_ingot", "钨锭", "原料"),
    ], "分子重组代表产物（铱重组）", False),
    "super_solid_aggregation": ([
        I("composite_sintered_billet", "烧结坯", "产物"),
        I("tungsten_carbide", "碳化钨", "原料"),
        I("silicon_carbide", "碳化硅", "产物"),
        I("hard_phase_blend", "硬质相复合粉", "产物"),
    ], "复合坯料烧结产物（烧结坯）", False),
    "solid_state_storage": ([
        I("solid_state_cell", "固态电芯", "产物"),
        I("latp_electrolyte", "磷酸钛铝锂固态电解质", "产物"),
        I("silicon_carbon_anode", "硅碳负极材料", "产物"),
        I("ncm_4680_cell", "大圆柱电芯", "原料"),
    ], "固态电池电芯（产物）", False),
    "void_distillation": ([
        B("void_star_distillate_still", "虚空星馏分", "产物"),
        B("void_breath_distillate_still", "虚空息馏分", "产物"),
        B("void_residue_still", "虚空釜残", "产物"),
        I("rare_earth_phosphor", "稀土荧光粉", "原料"),
    ], "虚空蒸馏主产物（流体贴图：虚空星馏分）", False),
    "bedrock_foundry": ([
        I("bedrock_alloy_ingot", "基岩合金锭", "产物"),
        I("hard_phase_blend", "硬质相复合粉", "原料"),
        B("bedrock_alloy_block", "基岩合金块", "产物"),
        I("titanium_ingot", "钛锭", "原料"),
    ], "基岩合金熔铸主产物（基岩合金锭）", False),
    "li_s_storage": ([
        I("li_s_cell", "锂硫电芯", "产物"),
        I("sulfur_carbon_cathode", "硫碳复合正极材料", "产物"),
        I("lithium_foil", "锂箔", "产物"),
        I("sulfur_dust", "硫粉", "原料"),
    ], "锂硫电池电芯（产物）", False),
    "spatial_compressor": ([
        B("bedrock_alloy_block", "基岩合金块", "产物"),
        I("bedrock_alloy_ingot", "基岩合金锭", "原料"),
        B("void_breath_distillate_still", "虚空息馏分", "原料"),
    ], "9 → 1 空间压块产物（基岩合金块）", False),
    "supercapacitor_storage": ([
        I("supercap_cell", "超级电容电芯", "产物"),
        I("activated_carbon", "活性炭", "产物"),
        I("special_steel_part", "特种钢件", "原料"),
    ], "超级电容器电芯（产物）", False),
    "bedrock_forge": ([
        I("bedrock_alloy_sword", "基岩合金剑", "产物"),
        I("bedrock_alloy_chestplate", "基岩合金胸甲", "产物"),
        I("quantum_control_core", "量子控制核心", "产物"),
        I("self_check_shield_module", "自检与能量护盾控制模块", "产物"),
    ], "终局 9 件锻造装备代表（基岩合金剑）", False),
}


# ── 定案：13 个原待定节点改为专属自绘 16×16 图标（产物）；电解固定石墨电极 ──
CUSTOM_META = {
    "lead_acid_storage": ("铅酸蓄电池电芯", "电池块物品：蓝灰外壳 + 顶盖红线/黑线端子 + 正面铅板纹与黄色闪电标",
                          [("#5d6f84", "电池外壳"), ("#dfe8f2", "顶盖 / 铅板"), ("#e0524a", "正极端子"), ("#ffd34d", "闪电标")]),
    "nimh_storage": ("镍氢圆柱电芯", "圆柱电芯物品：绿色电芯体 + 银色端帽与正极凸点 + 白色 NiMH 环带",
                     [("#5fd9a0", "电芯主体"), ("#7ee0d6", "高光带"), ("#dfe8f2", "端帽 / 环带"), ("#24845c", "侧影")]),
    "atmosphere_collector": ("压缩空气罐", "气瓶物品：钢蓝罐身 + 顶部黄铜瓶阀 + 青色空气环带（白色涡纹）",
                             [("#5d6f84", "罐身钢蓝"), ("#6fd8ff", "空气环带"), ("#dfe8f2", "高光"), ("#c9a36b", "黄铜阀")]),
    "cryo_air_tower": ("液氧低温杜瓦罐", "低温杜瓦罐物品：银蓝罐体 + 提环颈盖 + 冷霜带（白色雪花标）",
                       [("#3b6fd0", "杜瓦罐身"), ("#6fd8ff", "冷霜带"), ("#b8efff", "冷光高光"), ("#dfe8f2", "雪花 / 颈盖")]),
    "ozone_generator": ("臭氧发生玻璃管芯", "玻璃管芯物品：透明玻璃管 + 金属管帽 + 管内紫色臭氧液与气泡辉光",
                        [("#b07cff", "臭氧液"), ("#ff8ce0", "辉光 / 气泡"), ("#6fd8ff", "玻璃反光"), ("#5d6f84", "金属管帽")]),
    "gas_mixer": ("混合气钢瓶", "钢瓶物品：钢灰瓶身 + 红 / 青双色标环 + 黄铜瓶阀",
                  [("#5d6f84", "钢瓶"), ("#e0524a", "红标环"), ("#6fd8ff", "青标环"), ("#c9a36b", "黄铜阀")]),
    "sorting_table": ("矿石精矿块", "矿石物品：褐灰多面矿块 + 顶面亮部 + 嵌生金 / 蓝矿粒",
                      [("#8a5a3c", "矿块"), ("#c9a36b", "顶面亮部"), ("#ffd34d", "金矿粒"), ("#6fd8ff", "蓝矿粒")]),
    "thermal_power": ("燃料煤块", "煤块物品：深灰黑多面煤块 + 冷灰高光棱 + 暗红余烬裂隙",
                      [("#36424f", "煤块"), ("#7a8a9c", "冷灰高光"), ("#ff9a3c", "余烬"), ("#9fb0c4", "亮棱")]),
    "cvd_furnace": ("氧化硅片", "晶圆物品：圆形硅片 + 蓝紫氧化膜虹彩 + 管芯格线 + 底部平边",
                    [("#3b6fd0", "氧化膜深蓝"), ("#6fd8ff", "虹彩青"), ("#b07cff", "虹彩紫"), ("#dfe8f2", "格线 / 高光")]),
    "ammonia_synthesis_tower": ("氨水试剂瓶", "试剂瓶物品：玻璃瓶 + 青绿氨液 + 白色滴标标签 + 银盖",
                                [("#5fd9a0", "氨液"), ("#1d3557", "玻璃"), ("#dfe8f2", "标签 / 瓶盖"), ("#6fd8ff", "玻璃反光")]),
    "tester": ("测试探针卡", "探针卡物品：绿色基板 + 金手指触点 + 紫色被测芯片 + 探针 + 良 / 不良指示灯",
               [("#3fb5a8", "探针卡基板"), ("#b07cff", "被测芯片"), ("#ffd34d", "金手指 / 探针"), ("#e0524a", "不良灯")]),
    "fuel_cell_power": ("燃料电池电芯筒", "便携电芯筒物品：银灰筒身 + 青色氢环 + 红色氧环 + 水滴标 + 金色电极",
                        [("#9fb0c4", "筒身高光"), ("#6fd8ff", "氢环 / 水滴"), ("#e0524a", "氧环"), ("#ffd34d", "金电极")]),
    "solar_power": ("太阳能电池片", "单片光伏电池物品：深蓝切角电池片 + 银色主栅 / 细栅线 + 左上反光",
                    [("#3b6fd0", "光伏电池片"), ("#9fb0c4", "银色栅线"), ("#b8efff", "反光高光"), ("#244a94", "暗部")]),
}


def CU(nid, name):
    return {"kind": "custom", "tex": nid, "name": name, "cat": "产物",
            "iid": f"research_nodes/{nid}.png",
            "rel": f"../../src/main/resources/assets/unit_operations/textures/gui/research_nodes/{nid}.png"}

STAGE_META = {
    "P0": ("起步", "#cfd8e3"), "P1": ("基础工业", "#5fd6e8"), "P2": ("精密制造", "#6aa8ff"),
    "P3": ("芯片制程", "#c792ea"), "P4": ("终局奇观", "#ffb454"),
}


def main() -> None:
    tree = json.loads(TREE_JSON.read_text(encoding="utf-8"))
    nodes = tree["nodes"]
    missing = [n["id"] for n in nodes if n["id"] not in ICONS]
    extra = [k for k in ICONS if k not in {n["id"] for n in nodes}]
    if missing or extra:
        raise SystemExit(f"mapping mismatch: missing={missing} extra={extra}")
    data = []
    icons_js = {}
    for n in nodes:
        opts0, reason0, _unc0 = ICONS[n["id"]]
        nid = n["id"]
        opts = [dict(o) for o in opts0]
        if nid in CUSTOM_META:
            name, reason, _pal = CUSTOM_META[nid]
            opts = [CU(nid, name)] + [o for o in opts if o["tex"] != nid][:3]
        elif nid == "electrolysis":
            opts = [I("graphite_electrode", "石墨电极", "产物")] + [o for o in opts if o["tex"] != "graphite_electrode"][:3]
            reason = "裁定：电解节点固定用石墨电极（graphite_electrode）"
        else:
            reason = reason0
        # 规则统一：全部节点主代表物为「产物」
        opts[0]["cat"] = "产物"
        for o in opts:
            if o["kind"] == "custom":
                f = TEX_ROOT / "gui/research_nodes" / (o["tex"] + ".png")
            else:
                f = TEX_ROOT / o["kind"] / (o["tex"] + ".png")
            if not f.exists():
                raise SystemExit(f"missing texture for {nid}: {f}")
        custom = nid in CUSTOM_META
        data.append({
            "id": nid, "title": n["title"], "stage": n["stage"], "branch": n["branch"],
            "branchZh": BRANCH_ZH.get(n["branch"], n["branch"]), "rank": n["rank"],
            "sample": (n["cost"]["item"] or "").split(":")[-1],
            "reason": reason, "custom": bool(custom), "uncertain": False,
            "options": opts,
        })
        icons_js[nid] = {"rel": opts[0]["rel"], "name": opts[0]["name"], "cat": opts[0]["cat"], "custom": custom}
    from collections import Counter
    prim = Counter(d["options"][0]["tex"] for d in data)
    dups = {k: v for k, v in prim.items() if v > 1}
    custom_n = sum(1 for d in data if d["custom"])
    stats = {"total": len(data), "pending": 0, "done": len(data), "custom": custom_n,
             "dups": sum(v - 1 for v in dups.values()), "dupItems": sorted(dups)}
    print("nodes", len(data), "custom", custom_n, "dups", dups)
    payload = {"stats": stats, "stages": STAGE_META, "nodes": data,
               "customMeta": {k: {"name": v[0], "basis": v[1], "palette": v[2]} for k, v in CUSTOM_META.items()}}
    html = TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
    OUT.write_text(html, encoding="utf-8", newline="\n")
    print("wrote", OUT.relative_to(ROOT), "bytes", OUT.stat().st_size)

    # 供树预览节点卡使用的最终图标映射
    js = "/* 自动生成：gen_icon_proposal.py（定案图标映射，勿手改） */\nwindow.NODE_ICONS = " + json.dumps(icons_js, ensure_ascii=False, indent=1) + ";\n"
    (HERE / "node-icons.js").write_text(js, encoding="utf-8", newline="\n")
    print("wrote node-icons.js", len(icons_js))

    # 13 张自绘图标可视化方案页
    cdata = {"meta": payload["customMeta"], "nodes": [d for d in data if d["custom"]]}
    (HERE / "自绘图标方案.html").write_text(CUSTOM_TEMPLATE.replace("__DATA__", json.dumps(cdata, ensure_ascii=False)), encoding="utf-8", newline="\n")
    print("wrote 自绘图标方案.html")


TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>研究节点 · 代表物图标方案（机械动力：工法）</title>
<style>
:root{
  --bg:#060b12;--panel:#0d1622;--panel2:#101b2a;--line:rgba(130,180,230,.16);--line2:rgba(130,180,230,.3);
  --tx:#e9f2ff;--tx2:#b7cbe3;--dim:#7b92ad;--acc:#5fd8ff;--amber:#ffb454;--good:#56e0c4;--warn:#ffc857;--bad:#ff6b6b;
  --font:"Segoe UI","Microsoft YaHei UI","Microsoft YaHei","PingFang SC","Noto Sans SC",Arial,sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--tx);font:13px/1.5 var(--font);-webkit-font-smoothing:antialiased}
body{background:
  radial-gradient(1100px 520px at 8% -8%,rgba(52,110,210,.22),transparent 62%),
  radial-gradient(900px 520px at 104% 4%,rgba(255,170,70,.08),transparent 60%),
  repeating-linear-gradient(0deg,rgba(130,180,230,.03) 0 1px,transparent 1px 32px),
  repeating-linear-gradient(90deg,rgba(130,180,230,.03) 0 1px,transparent 1px 32px),#060c15;min-height:100vh}
button{font:inherit;color:inherit;background:none;border:0;cursor:pointer}
img{display:block}
.wrap{max-width:1480px;margin:0 auto;padding:0 22px 70px}
header.top{position:sticky;top:0;z-index:20;background:rgba(6,11,18,.86);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
.top-in{max-width:1480px;margin:0 auto;padding:12px 22px 10px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.brand .en{font-size:11px;letter-spacing:.18em;color:var(--acc);font-weight:700}
.brand h1{margin:0;font-size:19px;font-weight:700;letter-spacing:.02em}
.brand small{color:var(--dim);font-size:11px;font-weight:400;margin-left:8px}
.stats{display:flex;gap:6px;margin-left:6px;flex-wrap:wrap}
.chip{display:inline-flex;align-items:center;gap:6px;height:26px;padding:0 9px;border-radius:6px;border:1px solid var(--line);background:rgba(255,255,255,.035);font-size:11.5px;color:var(--tx2);white-space:nowrap}
.chip b{color:var(--tx);font-weight:700;font-variant-numeric:tabular-nums}
.chip.good{border-color:rgba(86,224,196,.4);color:var(--good)} .chip.good b{color:var(--good)}
.chip.warn{border-color:rgba(255,200,87,.45);color:var(--warn);background:rgba(255,200,87,.07)} .chip.warn b{color:var(--warn)}
.sp{flex:1}
.btn{height:30px;padding:0 11px;border-radius:6px;border:1px solid var(--line);background:rgba(255,255,255,.04);font-size:12px;color:var(--tx2);display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.btn:hover{border-color:var(--line2);color:var(--tx)}
.btn.on{border-color:var(--amber);color:var(--amber);background:rgba(255,180,84,.08)}
.btn.pri{background:linear-gradient(100deg,var(--acc),#a9e8ff);color:#07111c;border:0;font-weight:700}
.btn.pri:hover{filter:brightness(1.06)}
.filters{max-width:1480px;margin:0 auto;padding:0 22px 10px;display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.filters .lb{font-size:11px;color:var(--dim);letter-spacing:.08em;margin-right:2px}
.fbtn{height:26px;padding:0 10px;border-radius:5px;border:1px solid var(--line);background:rgba(255,255,255,.03);font-size:11.5px;color:var(--dim)}
.fbtn:hover{color:var(--tx)}
.fbtn.on{background:var(--acc);color:#07111c;border-color:var(--acc);font-weight:700}
.note{margin:16px 0 4px;padding:10px 14px;border-radius:8px;border:1px solid var(--line);background:rgba(255,255,255,.03);color:var(--tx2);font-size:12px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.note b{color:var(--tx)} .note .k{color:var(--amber)}
.sec{margin-top:22px}
.sec-h{display:flex;align-items:center;gap:10px;padding:8px 12px;border-radius:8px;border:1px solid var(--line);border-left:4px solid var(--c);background:linear-gradient(90deg,color-mix(in srgb,var(--c) 16%,transparent),rgba(255,255,255,.02) 55%,transparent)}
.sec-h .p{font-size:12px;font-weight:800;color:#0a1017;background:var(--c);border-radius:4px;padding:1px 8px;letter-spacing:.05em}
.sec-h h2{margin:0;font-size:15px;font-weight:700;letter-spacing:.04em}
.sec-h small{color:var(--dim);font-size:11px}
.sec-h .cnt{margin-left:auto;color:var(--dim);font-size:11.5px;font-variant-numeric:tabular-nums}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:10px;margin-top:10px}
.card{display:flex;gap:12px;padding:11px 12px;border-radius:10px;border:1px solid var(--line);background:linear-gradient(180deg,rgba(18,33,52,.9),rgba(10,20,34,.92));box-shadow:0 8px 22px rgba(0,0,0,.28)}
.card.pending{border-color:rgba(255,200,87,.5);background:linear-gradient(180deg,rgba(46,38,18,.72),rgba(16,20,28,.92))}
.card.hide{display:none}
.ic-tile{width:74px;height:74px;flex:none;border-radius:10px;border:1px solid var(--line2);display:grid;place-items:center;position:relative;overflow:hidden;
  background:
    linear-gradient(45deg,rgba(255,255,255,.045) 25%,transparent 25%,transparent 75%,rgba(255,255,255,.045) 75%) 0 0/14px 14px,
    linear-gradient(45deg,rgba(255,255,255,.045) 25%,transparent 25%,transparent 75%,rgba(255,255,255,.045) 75%) 7px 7px/14px 14px,
    radial-gradient(circle at 35% 30%,rgba(95,216,255,.16),transparent 60%),#0a1420}
.card.pending .ic-tile{border-color:rgba(255,200,87,.55);background-color:#15140c}
.ic-tile img{width:56px;height:56px;image-rendering:pixelated;filter:drop-shadow(0 3px 4px rgba(0,0,0,.55))}
.ic-tile .tag{position:absolute;left:4px;bottom:4px;font-size:9px;font-weight:700;padding:0 4px;border-radius:3px;line-height:14px}
.tag.pend{background:var(--warn);color:#1b1400} .tag.ok{background:rgba(86,224,196,.18);color:var(--good);border:1px solid rgba(86,224,196,.4)}
.tag.cust{background:rgba(176,124,255,.22);color:#d9c2ff;border:1px solid rgba(176,124,255,.5)}
.note a{color:var(--acc);text-decoration:none} .note a:hover{text-decoration:underline}
.body{flex:1;min-width:0}
.l1{display:flex;align-items:baseline;gap:7px}
.l1 .t{font-size:15px;font-weight:700;letter-spacing:.01em}
.l1 .i{margin-left:auto;font:10.5px Consolas,"Cascadia Mono",monospace;color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:46%}
.l2{display:flex;gap:4px;margin-top:4px;flex-wrap:wrap;align-items:center}
.pill{font-size:10px;padding:1px 6px;border-radius:4px;border:1px solid var(--line);background:rgba(255,255,255,.04);color:var(--tx2);white-space:nowrap}
.pill.st{color:var(--c);border-color:color-mix(in srgb,var(--c) 45%,transparent)}
.l3{display:flex;align-items:center;gap:6px;margin-top:7px;min-width:0}
.cat{font-size:10px;font-weight:700;padding:1px 6px;border-radius:4px;white-space:nowrap;flex:none}
.cat.p{background:rgba(86,224,196,.14);color:var(--good);border:1px solid rgba(86,224,196,.35)}
.chip.cust{border-color:rgba(176,124,255,.45);color:#c9a9ff;background:rgba(176,124,255,.08)} .chip.cust b{color:#d9c2ff}
.cat.r{background:rgba(255,180,84,.13);color:var(--amber);border:1px solid rgba(255,180,84,.38)}
.l3 .nm{font-size:13px;font-weight:700;white-space:normal;line-height:1.35;word-break:break-word}
.iid-line{font:10px Consolas,"Cascadia Mono",monospace;color:var(--dim);margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.reason{margin-top:3px;font-size:11px;color:var(--dim);line-height:1.45;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.alts{display:flex;gap:5px;margin-top:8px;flex-wrap:wrap}
.alt{display:flex;align-items:center;gap:4px;padding:2px 6px 2px 3px;border-radius:5px;border:1px solid var(--line);background:rgba(255,255,255,.03);max-width:100%}
.alt img{width:22px;height:22px;image-rendering:pixelated;flex:none}
.alt span{font-size:10.5px;color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:132px}
.alt:hover{border-color:var(--line2)} .alt:hover span{color:var(--tx)}
.alt.on{border-color:var(--acc);background:rgba(95,216,255,.12)} .alt.on span{color:var(--tx);font-weight:600}
.alt .c{font-size:9px;color:var(--dim);flex:none}
.confirm{margin-top:8px;height:24px;padding:0 9px;border-radius:5px;border:1px solid rgba(255,200,87,.45);background:rgba(255,200,87,.08);font-size:11px;color:var(--warn)}
.confirm:hover{background:rgba(255,200,87,.16)}
.confirm.done{border-color:rgba(86,224,196,.45);background:rgba(86,224,196,.08);color:var(--good)}
.hidden{display:none!important}
footer{margin-top:30px;color:var(--dim);font-size:11px;text-align:center}
</style>
</head>
<body>
<header class="top">
  <div class="top-in">
    <div class="brand">
      <div class="en">RESEARCH NODE ICONS</div>
      <h1>研究节点 · 代表物图标方案<small>仅方案评审 · 尚未写入树预览</small></h1>
    </div>
    <div class="stats" id="stats"></div>
    <span class="sp"></span>
    <button class="btn" id="onlyPending">只看自绘</button>
    <button class="btn" id="resetBtn">恢复默认</button>
    <button class="btn pri" id="exportBtn">导出选择 JSON</button>
  </div>
  <div class="filters" id="filters"></div>
</header>
<div class="wrap">
  <div class="note">
    <span><b>定案：</b>全部节点主代表物统一为「产物」（电解固定 <b>石墨电极</b>）；13 个原待定节点已改为专属自绘 16×16 图标（紫标「自绘」）。点击备选可切换预览；<a href="自绘图标方案.html">自绘图标 16×16 / 4x / 8x 预览</a> · <a href="index.html">树预览</a></span>
  </div>
  <div id="main"></div>
  <footer>代表物规则：全部取该研究的代表性产物 / 中间产物；电解按裁定固定石墨电极；13 个无现成贴图 / 重复的节点使用专属自绘图标；不优先使用机器方块 / 中控台本身。</footer>
</div>
<script>
const DB = __DATA__;
const KEY = 'ru_icon_selection_v1';
const NS = 'http://www.w3.org/2000/svg';
let state = { pick: {}, confirmed: {} };
try { const raw = localStorage.getItem(KEY); if (raw) { const s = JSON.parse(raw); state = { pick: s.pick || {}, confirmed: s.confirmed || {} }; } } catch (e) {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} };
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const pickOf = n => Math.min(n.options.length - 1, Math.max(0, state.pick[n.id] | 0));
const isPending = n => false;
const isCustom = n => !!n.custom;
const $ = id => document.getElementById(id);

function stats() {
  const cust = DB.nodes.filter(isCustom).length;
  $('stats').innerHTML =
    `<span class="chip">节点 <b>${DB.nodes.length}</b></span>` +
    `<span class="chip good">定案 <b>${DB.nodes.length}</b></span>` +
    `<span class="chip cust">自绘 <b>${cust}</b></span>` +
    `<span class="chip">主图标重复 <b>${DB.stats.dups}</b></span>`;
}

function render() {
  const stages = Object.keys(DB.stages);
  const order = { 'P0':0,'P1':1,'P2':2,'P3':3,'P4':4 };
  let html = '';
  for (const st of stages) {
    const list = DB.nodes.filter(n => n.stage === st);
    if (!list.length) continue;
    const [zh, c] = DB.stages[st];
    html += `<section class="sec" data-sec="${st}" style="--c:${c}">
      <div class="sec-h"><span class="p">${st}</span><h2>${zh}</h2><small>${list.length} 节点</small><span class="cnt">${list.filter(n=>n.custom).length} 自绘 / ${list.length} 节点</span></div>
      <div class="grid">${list.map(card).join('')}</div></section>`;
  }
  $('main').innerHTML = html;
  stats();
  applyFilters();
}

function card(n) {
  const idx = pickOf(n);
  const o = n.options[idx];
  const cust = n.custom && idx === 0;
  const [zh, c] = DB.stages[n.stage];
  const alts = n.options.map((op, i) => `<button class="alt${i===idx?' on':''}" data-node="${n.id}" data-idx="${i}" title="${esc(op.iid)}">
      <img src="${op.rel}" alt=""><span>${esc(op.name)}</span><span class="c">${op.cat[0]}</span></button>`).join('');
  return `<div class="card" data-card="${n.id}" style="--c:${c}">
    <div class="ic-tile">
      <img src="${o.rel}" alt="${esc(o.name)}" class="big">
      <span class="tag ${cust?'cust':'ok'}">${cust?'自绘':'定案'}</span>
    </div>
    <div class="body">
      <div class="l1"><span class="t">${esc(n.title)}</span><span class="i">${n.id}</span></div>
      <div class="l2"><span class="pill st">${n.stage} ${zh}</span><span class="pill">${esc(n.branchZh)}</span><span class="pill">R${n.rank}</span>${n.sample?`<span class="pill">样件 ${esc(n.sample)}</span>`:''}</div>
      <div class="l3"><span class="cat ${o.cat==='产物'?'p':'r'}">${o.cat}</span><span class="nm">${esc(o.name)}</span></div>
      <div class="iid-line">${esc(o.iid)}</div>
      <div class="reason">${esc(n.reason)}</div>
      <div class="alts">${alts}</div>
    </div>
  </div>`;
}

let filter = 'all', onlyPending = false;
function applyFilters() {
  for (const el of document.querySelectorAll('[data-card]')) {
    const n = DB.nodes.find(x => x.id === el.dataset.card);
    let show = true;
    if (filter !== 'all' && n.stage !== filter) show = false;
    if (onlyPending && !isCustom(n)) show = false;
    el.classList.toggle('hide', !show);
  }
  for (const sec of document.querySelectorAll('[data-sec]')) {
    const any = [...sec.querySelectorAll('[data-card]')].some(e => !e.classList.contains('hide'));
    sec.classList.toggle('hidden', !any);
  }
}
function rerenderCard(id) {
  const n = DB.nodes.find(x => x.id === id);
  const old = document.querySelector(`[data-card="${id}"]`);
  if (!old) return;
  const tmp = document.createElement('div'); tmp.innerHTML = card(n);
  old.replaceWith(tmp.firstElementChild);
  stats(); applyFilters();
}

$('main').addEventListener('click', e => {
  const alt = e.target.closest('.alt');
  if (alt) {
    state.pick[alt.dataset.node] = Number(alt.dataset.idx);
    save(); rerenderCard(alt.dataset.node); return;
  }
});
function buildFilters() {
  const stages = Object.keys(DB.stages);
  $('filters').innerHTML = `<span class="lb">阶段</span><button class="fbtn on" data-f="all">全部 63</button>` +
    stages.map(st => `<button class="fbtn" data-f="${st}">${st} ${DB.stages[st][0]} ${DB.nodes.filter(n=>n.stage===st).length}</button>`).join('');
  $('filters').addEventListener('click', e => {
    const b = e.target.closest('.fbtn'); if (!b) return;
    filter = b.dataset.f;
    document.querySelectorAll('.fbtn').forEach(x => x.classList.toggle('on', x === b));
    applyFilters();
  });
}
$('onlyPending').addEventListener('click', () => {
  onlyPending = !onlyPending;
  $('onlyPending').classList.toggle('on', onlyPending);
  applyFilters();
});
$('resetBtn').addEventListener('click', () => {
  state = { pick: {}, confirmed: {} }; save(); render();
});
$('exportBtn').addEventListener('click', () => {
  const out = {
    scheme: 'research-node-icons-20261230',
    exportedAt: new Date().toISOString(),
    total: DB.nodes.length,
    pending: 0,
    selections: DB.nodes.map(n => {
      const idx = pickOf(n); const o = n.options[idx];
      return {
        node: n.id, title: n.title, stage: n.stage, branch: n.branch,
        pick: idx, texture: o.kind === 'custom' ? ('gui/research_nodes/' + o.tex + '.png') : ((o.kind === 'block' ? 'block/' : 'item/') + o.tex + '.png'),
        item: o.iid, name: o.name, category: o.cat,
        uncertain: false, custom: !!n.custom, confirmed: true,
        pending: false,
        source: idx === 0 ? 'default' : 'user'
      };
    })
  };
  const blob = new Blob([JSON.stringify(out, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'research_icon_selection.json';
  document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
});
buildFilters();
render();
</script>
</body>
</html>
"""




CUSTOM_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>13 个自绘研究节点物品图标 · 16×16 方案（机械动力：工法）</title>
<style>
:root{--bg:#060b12;--panel:#0d1622;--line:rgba(130,180,230,.16);--line2:rgba(130,180,230,.32);--tx:#e9f2ff;--tx2:#b7cbe3;--dim:#7b92ad;--acc:#5fd8ff;--amber:#ffb454;--good:#56e0c4;--violet:#b07cff;--font:"Segoe UI","Microsoft YaHei UI","Microsoft YaHei","PingFang SC","Noto Sans SC",Arial,sans-serif}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--tx);font:13px/1.5 var(--font);-webkit-font-smoothing:antialiased}
body{background:radial-gradient(1100px 520px at 8% -8%,rgba(52,110,210,.22),transparent 62%),radial-gradient(900px 520px at 104% 4%,rgba(176,124,255,.1),transparent 60%),repeating-linear-gradient(0deg,rgba(130,180,230,.03) 0 1px,transparent 1px 32px),repeating-linear-gradient(90deg,rgba(130,180,230,.03) 0 1px,transparent 1px 32px),#060c15;min-height:100vh}
a{color:var(--acc);text-decoration:none} a:hover{text-decoration:underline}
.wrap{max-width:1480px;margin:0 auto;padding:22px 22px 70px}
.top{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:6px}
.brand .en{font-size:11px;letter-spacing:.18em;color:var(--violet);font-weight:700}
.brand h1{margin:0;font-size:20px;font-weight:700}
.brand small{color:var(--dim);font-size:11px;font-weight:400;margin-left:8px}
.chip{height:26px;padding:0 9px;display:inline-flex;align-items:center;gap:6px;border-radius:6px;border:1px solid var(--line);background:rgba(255,255,255,.035);font-size:11.5px;color:var(--tx2)}
.chip b{color:var(--tx)} .chip.c{border-color:rgba(176,124,255,.45);color:#d9c2ff;background:rgba(176,124,255,.08)}
.sp{flex:1}
.btn{height:30px;padding:0 11px;border-radius:6px;border:1px solid var(--line);background:rgba(255,255,255,.04);font-size:12px;color:var(--tx2);display:inline-flex;align-items:center}
.btn:hover{border-color:var(--line2);color:var(--tx)}
.note{margin:14px 0 8px;padding:10px 14px;border:1px solid var(--line);border-radius:8px;background:rgba(255,255,255,.03);color:var(--tx2);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(460px,1fr));gap:12px;margin-top:12px}
.card{border:1px solid var(--line);border-radius:12px;background:linear-gradient(180deg,rgba(18,33,52,.92),rgba(10,20,34,.94));padding:14px;box-shadow:0 10px 26px rgba(0,0,0,.3)}
.head{display:flex;align-items:baseline;gap:8px}
.head b{font-size:15px;font-weight:700}
.head code{margin-left:auto;font:10.5px Consolas,"Cascadia Mono",monospace;color:var(--dim)}
.basis{color:var(--dim);font-size:11.5px;margin-top:3px}
.sizes{display:flex;align-items:flex-end;gap:18px;margin-top:12px;padding:12px;border-radius:10px;border:1px solid var(--line);background:#0a1420;overflow-x:auto}
.sz{display:flex;flex-direction:column;align-items:center;gap:6px;flex:none}
.sz span{font-size:10px;color:var(--dim);letter-spacing:.06em}
.tile{display:grid;place-items:center;border-radius:8px;border:1px solid var(--line2);background:
  linear-gradient(45deg,rgba(255,255,255,.05) 25%,transparent 25%,transparent 75%,rgba(255,255,255,.05) 75%) 0 0/12px 12px,
  linear-gradient(45deg,rgba(255,255,255,.05) 25%,transparent 25%,transparent 75%,rgba(255,255,255,.05) 75%) 6px 6px/12px 12px,#0b1624}
.tile img{image-rendering:pixelated;display:block}
.pal{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
.sw{display:flex;align-items:center;gap:5px;font-size:10.5px;color:var(--tx2);border:1px solid var(--line);border-radius:5px;padding:2px 7px 2px 4px;background:rgba(255,255,255,.03)}
.sw i{width:12px;height:12px;border-radius:3px;display:inline-block;border:1px solid rgba(255,255,255,.25)}
.sw small{color:var(--dim);font-family:Consolas,monospace;font-size:9.5px}
.path{margin-top:8px;font:10px Consolas,"Cascadia Mono",monospace;color:var(--dim)}
footer{margin-top:28px;color:var(--dim);font-size:11px;text-align:center}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div class="brand"><div class="en">CUSTOM RESEARCH NODE ICONS</div><h1>13 个自绘研究节点物品图标<small>16×16 像素 · 单件物品居中 · 深色描边 + 材质层次 + 高光</small></h1></div>
    <div class="chip c">自绘 <b>13</b></div><div class="chip">已定案</div>
    <span class="sp"></span>
    <a class="btn" href="图标方案.html">← 63 节点图标方案</a>
    <a class="btn" href="index.html">树预览 →</a>
  </div>
  <div class="note">生成器：<code>gen_custom_node_icons.py</code>（幂等）→ 输出到 <code>src/main/resources/assets/unit_operations/textures/gui/research_nodes/</code>；物品形态（透明背景、单件居中、深色描边 + 明暗高光，风格对齐 <code>textures/item/*.png</code>）；下列 1× / 4× / 8× 均由 16×16 原图最近邻放大（离线本地贴图）。</div>
  <div class="grid" id="grid"></div>
  <footer>13 个节点原为待定（无现成物品贴图或与其它节点重复），按产物主题自绘为「背包里可拿在手上」的单件物品图标（电池 / 气瓶 / 罐 / 试剂瓶 / 矿块 / 煤块 / 晶圆 / 探针卡 / 电芯筒 / 电池片）；已应用为树预览节点卡 32px 图标。</footer>
</div>
<script>
const D = __DATA__;
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
document.getElementById('grid').innerHTML = D.nodes.map(n => {
  const o = n.options[0]; const m = D.meta[n.id];
  const pal = m.palette.map(p => `<span class="sw"><i style="background:${p[0]}"></i>${esc(p[1])} <small>${p[0]}</small></span>`).join('');
  const sz = [[16, '1× 原图'], [64, '4× 放大'], [128, '8× 放大']].map(([s, lb]) =>
    `<div class="sz"><div class="tile" style="width:${s + 8}px;height:${s + 8}px"><img src="${o.rel}" width="${s}" height="${s}" alt=""></div><span>${lb}</span></div>`).join('');
  return `<div class="card">
    <div class="head"><b>${esc(n.title)}</b><code>${n.id}</code></div>
    <div class="basis">${esc(m.basis)}</div>
    <div class="sizes">${sz}</div>
    <div class="pal">${pal}</div>
    <div class="path">textures/gui/research_nodes/${n.id}.png · 主代表物：${esc(o.name)}（产物）</div>
  </div>`;
}).join('');
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
