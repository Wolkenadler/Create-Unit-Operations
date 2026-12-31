# -*- coding: utf-8 -*-
"""
「机械动力：工法」研究科技树 —— 节点设计数据（实现侧唯一数据源，受 git 跟踪）。

由 工具/gen_research_tree.py 读取，生成 src/main/resources/data/unit_operations/research_tree.json；
预览页（预览/科技树与计算机-20261226/）与本表同源：改这一份后两边都重跑。
NODE_DEFS 字段：(id, 标题, 副题, 分支, rank, 前置, 样件物品 id, 机器 id, 说明, 门槛/钥匙)
"""

BRANCHES = [
    ('root', '起点', '#D8D2C4', 'v6 计算网络；P0 起步配方默认放行。'),
    ('chem', '化工与电解', '#3FA7A3', '化学池 / 电解池 / 清洗 / 抛光 / 分选：湿法与粉体起步。'),
    ('metal', '冶金与材料', '#D9A441', '电弧炉 → 区域熔炼 → 直拉单晶；高温炉 / 溅射 / 磁压机。'),
    ('fab', '硅片前道', '#5B9BD5', '切片、涂胶、显影、刻蚀、去胶、检测：晶圆在工位间流转。'),
    ('mask', '掩模与光刻', '#A57BD0', '直写 → 贴膜 → 四档制程（曝光 + 芯片应用）。'),
    ('back', '后道封装', '#7CB36A', '贴片 → 键合 → 塑封 → 测试：裸片到芯片。'),
    ('gas', '气体化工', '#D96C6C', '深冷空分 / 蒸汽重整 / 臭氧 / 混配 / 合成氨 / 气相沉积：气体原料与硅烷沉积。'),
]

RANK_COST = {
    1: {'cards': 4, 'fe': 4000, 'sec': 45},
    2: {'cards': 6, 'fe': 6000, 'sec': 60},
    3: {'cards': 8, 'fe': 8000, 'sec': 75},
    4: {'cards': 10, 'fe': 12000, 'sec': 90},
    5: {'cards': 12, 'fe': 16000, 'sec': 120},
    6: {'cards': 16, 'fe': 24000, 'sec': 150},
}

# 2026-12-29 终稿：高阶 3 档电池节点成本加码（原料不易获得 + 高阶研究门槛；rank 保持 6，成本单独覆盖）
NODE_COST_OVERRIDE = {
    # 2026-12-29 难度重平衡：低档更便宜更早（T0-T1 早期可达），高档按性能陡增、T7/T8 P4 高门槛。
    # 成本按档位性能（容量/功率每档 2x）大致单调递增：4 / 6 / 8 / 12 / 14 / 24 / 38 / 56 / 64 卡（≤ CARD_STACK 64，否则终端卡槽 64 张上限无法凑齐）。
    'lead_acid_storage': {'cards': 4, 'fe': 3000, 'sec': 40},
    'nimh_storage': {'cards': 6, 'fe': 6000, 'sec': 55},
    'sodium_ion_storage': {'cards': 8, 'fe': 10000, 'sec': 75},
    'lco_storage': {'cards': 12, 'fe': 18000, 'sec': 105},
    'lfp_blade_storage': {'cards': 14, 'fe': 22000, 'sec': 125},
    'ncm_4680_storage': {'cards': 24, 'fe': 44000, 'sec': 220},
    'solid_state_storage': {'cards': 38, 'fe': 76000, 'sec': 360},
    'li_s_storage': {'cards': 56, 'fe': 120000, 'sec': 520},
    'supercapacitor_storage': {'cards': 64, 'fe': 150000, 'sec': 620},
}

MACHINE_STAGE = {
    'lathe': 'P1',
    'machine_tool': 'P2',
    'leaching_vat': 'P0',
    'roasting_kiln': 'P1',
    # 2026-12-28 板框压滤机（稀土浸出液压滤，替代 Create 压机 + 工作盆过渡做法）
    'filter_press': 'P1',
    # 2026-12-29 火力发电机组（烧燃料 + 耗水产 FE；固定并炉倍率 S = 128）
    'thermal_power_unit': 'P2',
    # 2026-12-29 氢氧燃料电池发电机组（H₂ + O₂ → 水 + FE；满功率 16,384 FE/t · 128 SU · 7×3×4）
    'fuel_cell_plant': 'P3',
    # 2026-12-29 太阳能光伏电站（只靠太阳产 FE；峰值 65,536 FE/t · 缓冲 262,144 · 9×5×7 · 棚下作物 ×2）
    'solar_pv_plant': 'P3',
    # 2026-12-31 发酵浸取罐（machine=fermenter，P2；2 条机器配方 + 中控台）
    'fermenter': 'P2',
    'vacuum_arc_furnace': 'P3',
    'sintering_furnace': 'P2',
    'ammonia_synthesis_tower': 'P2',
    'atmosphere_collector': 'P1',
    'bottling_station': 'P1',
    'clean_station': 'P1',
    'cryo_air_tower': 'P1',
    'crystal_puller': 'P2',
    'cvd_furnace': 'P2',
    'develop_station': 'P1',
    'die_attacher': 'P2',
    'etch_station': 'P3',
    'furnace_station': 'P3',
    'gas_mixer': 'P1',
    'inspect_station': 'P1',
    'magnetic_press': 'P1',
    'mask_writer': 'P2',
    'ozone_generator': 'P1',
    'package_station': 'P2',
    'pellicle_station': 'P1',
    'polisher': 'P1',
    'sorting_table': 'P2',
    'spin_coater': 'P1',
    'sputter_station': 'P4',
    'steam_reformer': 'P1',
    'strip_station': 'P3',
    'tester': 'P2',
    'wafer_saw': 'P2',
    'wire_bonder': 'P2',
    'zone_refiner': 'P2',
    # 2026-12-29 储能电池七档：电芯装配线（7×3×4 卧式流水线；设计预览阶段先登记）
    'battery_cell_line': 'P2',
    # 2026-12-28 终局材料与奇观 6 台（全部 P4）
    'aggregation_field': 'P4',
    'molecular_reassembler': 'P4',
    'void_distillation_tower': 'P4',
    'bedrock_foundry': 'P4',
    'spatial_compressor': 'P4',
    'bedrock_forge': 'P4',
}

# 非机器 / 非档位节点的叙事阶段（2026-12-28 E1：与前置拓扑一致；
# 机器与档位节点见 MACHINE_STAGE / gen_research_tree.py 的 STAGE_OF_TIER）
NODE_STAGE = {
    'chemical_engineering': 'P1',
    'organic_chemicals': 'P1',
    # 2026-12-31 移除基岩合金锻造台后，bedrock_forge 保留节点 id、不再是机器节点（machine=None），
    # 阶段改由本表固定为 P4（原取自 MACHINE_STAGE）。
    'bedrock_forge': 'P4',
    # 2026-12-31 附魔书 / 旧世界遗产：遗物解析（纯技术节点，无机器 / 中控台，固定 P2）。
    'relic_analysis': 'P2',
    # 2026-12-31 金属锭优化：热法冶金（纯研究节点，无机器 / 中控台，固定 P1；沿用原 melting_furnace 节点位次）。
    'heat_metallurgy': 'P1',
    # 2026-12-31 发酵浸取罐（machine=fermenter，固定 P2）。
    'fermenter': 'P2',
    # 2026-12-31 制剂与营养（纯技术节点，无机器 / 中控台，固定 P2）。
    'formulation_nutrition': 'P2',
    # 2026-12-29 储能电池七档 6 节点（全部 chem 分支）
    'lead_acid_storage': 'P1',
    # 2026-12-29 储能电池七档 Wave 2：电芯装配线尚未实装，钠离子电池暂按 P2 固定。
    'sodium_ion_storage': 'P2',
    'lfp_blade_storage': 'P3',
    'ncm_4680_storage': 'P3',
    'solid_state_storage': 'P4',
    'supercapacitor_storage': 'P4',
    'nimh_storage': 'P1',
    'lco_storage': 'P3',
    'li_s_storage': 'P4',
}

# 2026-12-31 制剂与营养：按方案固定为 chem P2 · rank 2（6 卡 / 6,000 FE / 60 s），前置含 r3 机器节点
# fermenter + r1 bottling_station。轻加工纯技术节点允许这一条 rank 倒挂；除以下显式列出的
# （节点 → 前置）边外，gen_research_tree.py 的 E1「不得比前置便宜」检查照常生效。
RANK_PREREQ_EXEMPT = {
    'formulation_nutrition': {'fermenter'},
}

MACHINE_SPEC = {
    'lathe': (45, 18, 0),
    'machine_tool': (34, 46, 0),
    'leaching_vat': (35, 37, 0),
    'roasting_kiln': (38, 58, 0),
    'filter_press': (36, 48, 0),
    'thermal_power_unit': (382, 320, 0),
    'fuel_cell_plant': (46, 38, 0),
    'solar_pv_plant': (103, 212, 0),
    'fermenter': (78, 22, 1),
    'vacuum_arc_furnace': (48, 52, 0),
    'sintering_furnace': (46, 38, 0),
    'ammonia_synthesis_tower': (39, 111, 1),
    'arc_furnace': (122, 18, 0),
    'atmosphere_collector': (52, 28, 0),
    'bottling_station': (37, 23, 0),
    'chemistry_pool': (55, 20, 0),
    'clean_station': (50, 40, 1),
    'cryo_air_tower': (50, 125, 1),
    'crystal_puller': (120, 80, 2),
    'cvd_furnace': (39, 61, 2),
    'develop_station': (54, 36, 1),
    'die_attacher': (54, 36, 1),
    'electrolysis_pool': (27, 33, 0),
    'etch_station': (80, 0, 3),
    'furnace_station': (80, 0, 3),
    'gas_mixer': (21, 24, 0),
    'inspect_station': (36, 24, 1),
    'magnetic_press': (41, 4, 1),
    'mask_writer': (67, 33, 1),
    'ozone_generator': (29, 31, 0),
    'package_station': (67, 53, 1),
    'pellicle_station': (35, 25, 1),
    'polisher': (45, 30, 1),
    'sorting_table': (58, 32, 1),
    'spin_coater': (36, 24, 1),
    'sputter_station': (110, 30, 4),
    'steam_reformer': (40, 40, 0),
    # 2026-12-28 终局材料与奇观 6 台（非空气 / 空气 / 合成线路依赖层；见 EndgameMachineSpecs 头注）
    'aggregation_field': (227, 502, 4),
    'molecular_reassembler': (118, 449, 4),
    'void_distillation_tower': (211, 426, 4),
    'bedrock_foundry': (102, 288, 4),
    'spatial_compressor': (176, 517, 4),
    'bedrock_forge': (93, 285, 4),
    'strip_station': (51, 9, 3),
    'tester': (34, 26, 1),
    'wafer_saw': (48, 27, 1),
    'wire_bonder': (36, 24, 1),
    'zone_refiner': (153, 27, 1),
}

MACHINE_CONSOLE_RID = {
    'lathe': 'craft_machine_console_lathe',
    'machine_tool': 'craft_machine_console_machine_tool',
    'leaching_vat': 'craft_machine_console_leaching_vat',
    'roasting_kiln': 'craft_machine_console_roasting_kiln',
    'filter_press': 'craft_machine_console_filter_press',
    'thermal_power_unit': 'craft_machine_console_thermal_power_unit',
    'fuel_cell_plant': 'craft_machine_console_fuel_cell_plant',
    'solar_pv_plant': 'craft_machine_console_solar_pv_plant',
    'fermenter': 'craft_machine_console_fermenter',
    'vacuum_arc_furnace': 'craft_machine_console_vacuum_arc_furnace',
    'sintering_furnace': 'craft_machine_console_sintering_furnace',
    'ammonia_synthesis_tower': 'craft_machine_console_ammonia_synthesis_tower',
    'arc_furnace': 'craft_machine_console_arc_furnace',
    'atmosphere_collector': 'craft_machine_console_atmosphere_collector',
    'bottling_station': 'craft_machine_console_bottling_station',
    'chemistry_pool': 'craft_chemistry_pool_terminal',
    'clean_station': 'craft_machine_console_clean_station',
    'cryo_air_tower': 'craft_machine_console_cryo_air_tower',
    'crystal_puller': 'craft_machine_console_crystal_puller',
    'cvd_furnace': 'craft_machine_console_cvd_furnace',
    'develop_station': 'craft_machine_console_develop_station',
    'die_attacher': 'craft_machine_console_die_attacher',
    'electrolysis_pool': 'craft_electrolysis_pool_terminal',
    'etch_station': 'craft_machine_console_etch_station',
    'furnace_station': 'craft_machine_console_furnace_station',
    'gas_mixer': 'craft_machine_console_gas_mixer',
    'inspect_station': 'craft_machine_console_inspect_station',
    'magnetic_press': 'craft_machine_console_magnetic_press',
    'mask_writer': 'craft_machine_console_mask_writer',
    'ozone_generator': 'craft_machine_console_ozone_generator',
    'package_station': 'craft_machine_console_package_station',
    'pellicle_station': 'craft_machine_console_pellicle_station',
    'polisher': 'craft_machine_console_polisher',
    'sorting_table': 'craft_machine_console_sorting_table',
    'spin_coater': 'craft_machine_console_spin_coater',
    'sputter_station': 'craft_machine_console_sputter_station',
    'steam_reformer': 'craft_machine_console_steam_reformer',
    'strip_station': 'craft_machine_console_strip_station',
    'tester': 'craft_machine_console_tester',
    'wafer_saw': 'craft_machine_console_wafer_saw',
    'wire_bonder': 'craft_machine_console_wire_bonder',
    'zone_refiner': 'craft_machine_console_zone_refiner',
    # 2026-12-28 终局材料与奇观 6 台中控台
    'aggregation_field': 'craft_machine_console_aggregation_field',
    'molecular_reassembler': 'craft_machine_console_molecular_reassembler',
    'void_distillation_tower': 'craft_machine_console_void_distillation_tower',
    'bedrock_foundry': 'craft_machine_console_bedrock_foundry',
    'spatial_compressor': 'craft_machine_console_spatial_compressor',
}

P0_CONSOLE_RIDS = (
    'craft_chemistry_pool_terminal',
    'craft_electrolysis_pool_terminal',
    'craft_machine_console_arc_furnace',
    # 2026-12-28 前期生存 P0（H3）：浸出槽中控台前移进 P0（零研究可造）。
    'craft_machine_console_leaching_vat',
)

# 2026-12-28 前期生存 P0（H4）：零门禁放行的现有配方（全部仍在 research_tree.json 里移出，
# 不进任何节点的 unlock.recipes；研究树节点数 / 拓扑不变，门禁 297 → 286）。
# 电解水 / 氯碱（电解池）；岩盐溶水 / SO2 / SO3 / 硫酸 / 煤焦油（化学池）；
# 石墨粉（电弧炉）；水浸锡石 / 硼砂（浸出槽）。
P0_DEFAULT_RECIPES = (
    'electrolysis_water',
    'chlor_alkali',
    'rock_salt_solution',
    'chem_pool_sulfur_dioxide',
    'chem_sulfur_trioxide',
    'chem_pool_sulfuric_acid',
    'fab_chem_coal_tar',
    'fab_arc_graphite',
    'refine_cassiterite',
    'refine_borax',
    # 2026-12-29 储能电池七档 Wave 2：T0 干电池组两条（零研究放行 10 → 12 条）
    'chem_manganese_dioxide',
    'craft_dry_battery',
    # 2026-12-29 终稿：干电池改普通物品，作低阶原料的实用配方（P0 放行）
    # 2026-12-31：仪表方块整块删除，其合成配方一并删除；此处仅留干电池灯笼。
    'craft_battery_lantern',
)

# 2026-12-31 R6 弓弩中间件（拍板记录 2026-12-31）：3 条新卧式铣床 machine_tool 配方
# 不登记进研究树（不新增节点、保持既有 gatedRecipeCount 不因它们变化；建好卧式铣床即可加工）。
UNGATED_RECIPES = (
    'mill_steel_bow_frame',
    'mill_stainless_steel_bow_frame',
    'mill_titanium_bow_frame',
)

STATION_TO_NODE = {
    'arc': 'arc_smelting',
    'clean': 'clean_station',
    'crystal': 'crystal_puller',
    'develop': 'develop_station',
    'die_attach': 'die_attacher',
    'ebeam': 'mask_writer',
    'etch': 'etch_station',
    'furnace': 'furnace_station',
    'inspect': 'inspect_station',
    'mold': 'package_station',
    'pellicle': 'pellicle_station',
    'polish': 'polisher',
    'saw': 'wafer_saw',
    'spin': 'spin_coater',
    'sputter': 'sputter_station',
    'strip': 'strip_station',
    'test': 'tester',
    'wire_bond': 'wire_bonder',
    'zone': 'zone_refiner',
}

LITHO_TO_NODE = {
    '10um': 'tier_10um',
    '1um': 'tier_1um',
    '3um': 'tier_3um',
    '6um': 'tier_6um',
}

CHIP_APPS = {
    'fab_craft_machine_control_module_10um': 'tier_10um',
    'fab_craft_machine_control_module_1um': 'tier_1um',
    'fab_craft_machine_control_module_3um': 'tier_3um',
    'fab_craft_machine_control_module_6um': 'tier_6um',
    'fab_craft_quantum_control_core': 'bedrock_forge',
    'fab_craft_quest_command_core': 'tier_3um',
    'fab_craft_self_check_shield_module': 'bedrock_forge',
    'fab_craft_control_pcb': 'organic_chemicals',
    'bedrock_gold_composite': 'bedrock_forge',
    'craft_integrated_jetpack': 'bedrock_forge',
    # 2026-12-31 移除基岩合金锻造台：9 件装备改为 7×7 Create 动力合成，仍归 bedrock_forge 节点门禁
    'forge_bedrock_helmet': 'bedrock_forge',
    'forge_bedrock_chestplate': 'bedrock_forge',
    'forge_bedrock_leggings': 'bedrock_forge',
    'forge_bedrock_boots': 'bedrock_forge',
    'forge_bedrock_sword': 'bedrock_forge',
    'forge_bedrock_pickaxe': 'bedrock_forge',
    'forge_bedrock_axe': 'bedrock_forge',
    'forge_bedrock_shovel': 'bedrock_forge',
    'forge_bedrock_hoe': 'bedrock_forge',
    # 2026-12-31 人工鞘翅 / 集成鞘翅 / 4 种细节材料（均 Create 动力合成或压实 / 压片）
    'craft_artificial_elytra': 'bedrock_forge',
    'craft_integrated_elytra': 'bedrock_forge',
    'craft_reinforced_grip': 'bedrock_forge',
    'press_leather_wrap': 'bedrock_forge',
    'craft_alloy_trim': 'bedrock_forge',
    'press_star_rivet': 'bedrock_forge',
    # 2026-12-31 附魔书 / 旧世界遗产（遗物解析）：仪式残卷序列装配 + 5 条装订 + 3 条原版锻造台取向；
    # 动力锯拆书 saw_relic_book 不设研究门禁，不加入本表。
    'ritual_scroll': 'relic_analysis',
    'bind_scroll_base': 'relic_analysis',
    'bind_scroll_tier_1': 'relic_analysis',
    'bind_scroll_tier_2': 'relic_analysis',
    'bind_scroll_tier_3': 'relic_analysis',
    'bind_scroll_tier_4': 'relic_analysis',
    'orient_binding_combat': 'relic_analysis',
    'orient_binding_tools': 'relic_analysis',
    'orient_binding_other': 'relic_analysis',
    # 2026-12-31 制剂与营养（食物 + 药剂一次到位，共 21 条 form_* 配方：化学池 / 灌装台 / Create 搅拌压实等）
    # 统一归 formulation_nutrition。
    'form_ration_bar': 'formulation_nutrition',
    'form_berry_can': 'formulation_nutrition',
    'form_energy_gel': 'formulation_nutrition',
    'form_plant_protein_steak': 'formulation_nutrition',
    'form_popping_candy': 'formulation_nutrition',
    'form_sparkling_water': 'formulation_nutrition',
    'form_ice_cream': 'formulation_nutrition',
    'form_fortune_cookie': 'formulation_nutrition',
    'form_spicy_protein_strip': 'formulation_nutrition',
    'form_honey_cake': 'formulation_nutrition',
    # 药剂 9 条 + 药用中间体 2 条
    'form_oxygen_carrier': 'formulation_nutrition',
    'form_thermal_serum': 'formulation_nutrition',
    'form_neuro_stimulant': 'formulation_nutrition',
    'form_broad_antidote': 'formulation_nutrition',
    'form_analgesic': 'formulation_nutrition',
    'form_hemostatic_gel': 'formulation_nutrition',
    'form_antivenom': 'formulation_nutrition',
    'form_antibiotic': 'formulation_nutrition',
    'form_epinephrine': 'formulation_nutrition',
    'form_salicylic_acid': 'formulation_nutrition',
    'form_sodium_alginate': 'formulation_nutrition',
}

# ── 气体线化学池配方（gas_chem_*，chemistry_pool 类型）按工艺归属的机器节点 ──
# 不在本表里的 chemistry_pool 配方（chem_pool_* / re_* / p507_* / fab_chem_* 等）仍归 chemical_engineering。
GAS_CHEM_TO_NODE = {
    # 氯硅烷 / 硅烷 / 氯化氢：CVD 硅沉积与钝化前驱体
    'gas_chem_hcl': 'cvd_furnace',
    'gas_chem_sihcl3': 'cvd_furnace',
    'gas_chem_sih4': 'cvd_furnace',
    # 合成气与酸性气：H2S / Claus 硫回收 / Mond 铁 / CO2 加氢制甲醇
    'gas_chem_h2s': 'steam_reformer',
    'gas_chem_claus': 'steam_reformer',
    'gas_chem_mond_iron': 'steam_reformer',
    'gas_chem_co2_methanol': 'steam_reformer',
    # 臭氧氧化 SO2 → SO3（硫酸线）
    'gas_chem_ozone_so2': 'ozone_generator',
    # 氨氧化 → NO / NO2 → 硝酸 → 硝酸氧化硅片
    'gas_chem_nh3_oxidation': 'ammonia_synthesis_tower',
    'gas_chem_no_oxidation': 'ammonia_synthesis_tower',
    'gas_chem_nitric_acid': 'ammonia_synthesis_tower',
    'gas_chem_nitric_oxidize': 'ammonia_synthesis_tower',
}

# ── L3 有机化工链（2026-12-28）：chemistry_pool 配方按工艺归 organic_chemicals ──
# 7 条新化学池；其余 fab_chem_* 仍归 chemical_engineering。
ORGANIC_CHEM_TO_NODE = {
    'fab_chem_coal_tar_pitch': 'organic_chemicals',
    'fab_chem_pitch_fiber': 'organic_chemicals',
    'fab_chem_fiber_stabilize': 'organic_chemicals',
    'fab_chem_fiber_carbonize': 'organic_chemicals',
    'fab_chem_prepreg': 'organic_chemicals',
    'fab_chem_pcb_etch': 'organic_chemicals',
}
# 2026-12-30 工艺审计：树脂炭化（碳-碳）由干法化学池迁真空烧结炉高温，仍在 organic_chemicals
# 门禁下（见 ENDGAME_RECIPE_TO_NODE 的跨类型映射）；纤维碳化因 control_pcb 依赖链会锁死烧结炉中控台，
# 暂留化学池并列为建议。

# ── L3 有机化工链 Create 压实（2026-12-28 Q26=A）：4 条压实配方归 organic_chemicals ──
# 固化 / 层压 / 覆铜 / 石英谐振器；节点说明「Create 压实 4 条」于此对齐入树。
ORGANIC_COMPACT_TO_NODE = {
    'fab_press_cure_prepreg': 'organic_chemicals',
    'fab_press_phenolic_laminate': 'organic_chemicals',
    'fab_press_copper_clad_laminate': 'organic_chemicals',
    'fab_press_quartz_resonator': 'organic_chemicals',
}

# ── 终局材料与奇观（2026-12-28）：化学池配方按工艺归虚空蒸馏塔节点 ──
# 仿生龙息配制 / 釜残回炼；make_re_grain_refiner 仍按默认归 chemical_engineering。
ENDGAME_CHEM_TO_NODE = {
    'make_bionic_dragon_breath': 'void_distillation',
    'reflux_void_residue': 'void_distillation',
}

# ── 机床刀头合成（2026-12-28）：车刀 / 铣刀是车床与卧式铣床的消耗件，随对应机器节点解锁 ──
TOOL_CRAFT_TO_NODE = {
    'craft_turning_tool': 'lathe',
    'craft_milling_cutter': 'machine_tool',
}

# ── 储能电池七档（2026-12-29 · Wave 2）：化学池 12 条按工艺归对应电池节点 ──
# 覆盖 chemistry_pool 的默认归属（chemical_engineering）；
# P0 放行的 chem_manganese_dioxide 不在本表（P0_DEFAULT_RECIPES 放行），
# 可选 chem_co2_calcite 留在默认 chemical_engineering。
BATTERY_CHEM_TO_NODE = {
    'chem_lead_oxide': 'lead_acid_storage',
    'chem_sodium_carbonate': 'sodium_ion_storage',
    'chem_dmc': 'sodium_ion_storage',
    'chem_battery_electrolyte': 'sodium_ion_storage',
    'chem_lithium_sulfate': 'lfp_blade_storage',
    'chem_lithium_carbonate': 'lfp_blade_storage',
    'chem_iron_phosphate': 'lfp_blade_storage',
    'chem_lithium_hydroxide': 'ncm_4680_storage',
    'chem_ncm_precursor': 'ncm_4680_storage',
    'chem_latp': 'solid_state_storage',
    'chem_activated_carbon': 'supercapacitor_storage',
    'chem_hydrogen_storage_alloy': 'nimh_storage',
    'chem_lco_cathode': 'lco_storage',
    'chem_sulfur_carbon_cathode': 'li_s_storage',
    'chem_lithium_foil': 'li_s_storage',
}

# ── 储能电池七档（2026-12-29 · Wave 2）：非化学池配方按工艺归对应电池节点 ──
# 覆盖 machine_recipe（sintering_furnace / roasting_kiln）与 electrolysis_refining 的
# 默认机器节点归属，并为 Create / 机械合成配方补门禁。
# Wave 2 = 16 条：烧结 5 + 机械合成/搅拌 6 + 电解 1 + 焙烧 1 + Create 粉碎/水洗/压片 3。
# 电芯装配线（battery_cell_line）设计预览阶段先不实装：5 条电芯机器配方
#   （cell_sodium_ion / cell_lfp_blade / cell_ncm_4680 / cell_solid_state / cell_supercap）
#   与中控台 / 4 件 v5s_bcl_* 合成留待后续波次，不入门禁。
BATTERY_RECIPE_TO_NODE = {
    'mix_lead_acid_battery': 'lead_acid_storage',
    'sinter_sodium_cathode': 'sodium_ion_storage',
    'sinter_hard_carbon': 'sodium_ion_storage',
    'craft_sodium_ion_battery': 'sodium_ion_storage',
    'ore_spodumene_crush': 'lfp_blade_storage',
    'spodumene_wash': 'lfp_blade_storage',
    'roast_spodumene': 'lfp_blade_storage',
    'electro_aluminum': 'lfp_blade_storage',
    'press_aluminum_foil': 'lfp_blade_storage',
    'sinter_lfp_cathode': 'lfp_blade_storage',
    'craft_lfp_blade_battery': 'lfp_blade_storage',
    'sinter_ncm_cathode': 'ncm_4680_storage',
    'sinter_sic_anode': 'ncm_4680_storage',
    'craft_ncm_4680_battery': 'ncm_4680_storage',
    'craft_solid_state_battery': 'solid_state_storage',
    'craft_supercapacitor': 'supercapacitor_storage',
    'mix_nimh_battery': 'nimh_storage',
    'cell_sodium_ion': 'sodium_ion_storage',
    'cell_lfp_blade': 'lfp_blade_storage',
    'cell_ncm_4680': 'ncm_4680_storage',
    'cell_solid_state': 'solid_state_storage',
    'cell_supercap': 'supercapacitor_storage',
    'cell_lco_18650': 'lco_storage',
    'craft_lco_18650_battery': 'lco_storage',
    'cell_li_s': 'li_s_storage',
    'craft_li_s_battery': 'li_s_storage',
}

# ── 基岩合金加码包（2026-12-30）：9 条新配方统一归终局节点 ──
# 除 lathe_special_steel_part 归 bedrock_forge（装备锻造前置的特种钢件）外，
# 其余沿「碳化硅 / 特种钢 / 复合配料 → 复合压坯 → 烧结坯」主链归 super_solid_aggregation。
# 覆盖按 machine 的默认归属（vacuum_arc_furnace / sintering_furnace / lathe / magnetic_press），
# 并为 3 条 Create 粉碎/搅拌配方（默认不入树）补上门禁。
# 2026-12-31 金属锭优化：sinter_special_steel 改 create:compacting heated（真空烧结炉热成型工序），
# 门禁仍保留在本表并改归 sintering_furnace（Create compacting 由下面 create 分支受理）。
ENDGAME_RECIPE_TO_NODE = {
    'arc_silicon_carbide': 'super_solid_aggregation',
    'mill_sic_whisker': 'super_solid_aggregation',
    'arc_special_steel': 'super_solid_aggregation',
    'sinter_special_steel': 'sintering_furnace',
    'mill_special_steel_binder': 'super_solid_aggregation',
    'mix_composite_feed': 'super_solid_aggregation',
    'press_compact': 'super_solid_aggregation',
    'sinter_composite_billet': 'super_solid_aggregation',
    'lathe_special_steel_part': 'bedrock_forge',
    # 2026-12-30 工艺审计（基岩合金链）：稀土晶粒细化剂改 Create 干混（原化学池干法 0 FE 加热）；
    # 纤维碳化 / 树脂炭化改真空烧结炉高温（原化学池干法 superheated）。门禁归属保持不变。
    'make_re_grain_refiner': 'chemical_engineering',
    'fab_chem_carbon_carbon': 'organic_chemicals',
}

# ── 2026-12-30 配方绕路审计：9 条自研配方迁回 Create / 原版标准加工框架 ──
# 配方 id / 门禁归属保持不变（create:* 默认不入树，这里补回原节点门禁）。
#   · magnetic_press_ndfeb → create:compacting（原 unit_operations:magnetic_press）
#   · ndfeb_powder          → create:milling    （原 machine_recipe · sintering_furnace）
#   · fab_saw_ingot         → create:cutting    （原 process_station · saw）
#   · ore_solder_alloy      → create:mixing heated（原 machine_recipe · melting_furnace）
#   · fab_fused_silica      → minecraft:blasting（原 process_station · furnace）
#   · fab_chem_photoresist / fab_chem_e_beam_resist / chem_pool_coolant
#                           → create:mixing     （原 chemistry_pool）
#   · rock_salt_solution 已在 P0_DEFAULT_RECIPES 零门禁放行，不在此表。
# 2026-12-31 金属锭优化：熔铸炉删除，12 条熔铸配方（11 条 machine→create:mixing heated + 已 Create 的
#   ore_solder_alloy）改归纯研究节点 heat_metallurgy；原 melting_furnace 节点不再存在。
DETOUR_CREATE_TO_NODE = {
    'magnetic_press_ndfeb': 'magnetic_press',
    'ndfeb_powder': 'sintering_furnace',
    'fab_saw_ingot': 'wafer_saw',
    'purify_iron_ingot': 'heat_metallurgy',
    'melt_steel_ingot': 'heat_metallurgy',
    'melt_stainless_steel_ingot': 'heat_metallurgy',
    'ndfeb_alloy': 'heat_metallurgy',
    'ore_solder_alloy': 'heat_metallurgy',
    'purify_copper_ingot': 'heat_metallurgy',
    'purify_zinc_ingot': 'heat_metallurgy',
    'refined_smelt_cassiterite': 'heat_metallurgy',
    'refined_smelt_cobalt': 'heat_metallurgy',
    'refined_smelt_galena': 'heat_metallurgy',
    'refined_smelt_manganese': 'heat_metallurgy',
    'refined_smelt_nickel': 'heat_metallurgy',
    'fab_fused_silica': 'furnace_station',
    'fab_chem_photoresist': 'chemical_engineering',
    'fab_chem_e_beam_resist': 'chemical_engineering',
    'chem_pool_coolant': 'chemical_engineering',
}

DETOUR_CREATE_TYPES = (
    'create:compacting', 'create:milling', 'create:cutting',
    'create:mixing', 'minecraft:blasting',
)

NODE_DEFS = [
    ('basic_computing', '基础计算', 'v6 计算网络', 'root', 0, [], None, None, '起点节点：新世界默认已完成，不耗卡、不耗 FE、不计时间，是所有分支的前置。准备好后，从 7 条分支里选第一个节点加入研究队列。', ''),
    ('chemical_engineering', '化学工程', '化学反应池工艺', 'chem', 1, ['basic_computing', 'electrolysis', 'leaching_vat'], 'unit_operations:borosilicate_glass', None, '化学池现含 75 条（2026-12-30 配方绕路审计：rock_salt_solution / fab_chem_photoresist / fab_chem_e_beam_resist / chem_pool_coolant 4 条迁回 Create 搅拌 create:mixing，冷却液为加热搅拌；历史沿革）：原 4 条（硫粉 + 氧气 → 二氧化硫；三氧化硫 + 水 → 硫酸；硼砂 + 硫酸 → 硼酸；滤饼 → 石膏）+ 第 1 批迁 12 条 + 第 5 批迁 22 条（稀土湿法 / 萃取 11 条：re_* 9 条 + p507 2 条；芯片化工 9 条；旧酸线 2 条）+ 机床冷却液 1 条 + 本批 L14 迁 3 条（molten_salt / rock_salt_solution / rock_alumina）+ 2-乙基己醇 1 条（O-06：P507 真实烷基化原料，乙醇 + 甲醛 + 氢气近似合成；P507 改吃 2-乙基己醇、苯作稀释剂近似煤油）。2026-12-28 稀土前端按矿种重做：氟碳铈矿粗矿经焙烧回转窑（roasting_kiln）氧化焙烧后硫酸酸浸 → 稀土浸出液 + 125 mB 氢氟酸；独居石粗矿 NaOH 碱分解 → 稀土氢氧化物碱饼 + 50% 磷矿石 → 硫酸溶解 → 稀土浸出液；两线汇合后经板框压滤机（filter_press，滤布）压滤 → 滤液 800 + 滤饼 → NaOH 净化除铁（铁渣）→ 净化液 → 硫酸沉析 → 稀土硫酸盐 → 两级 P507 萃取。已退役笼统的稀土精矿 / 浆料（rare_earth_concentrate / rare_earth_slurry）。已知简化：压滤 1000→800 mB 的 200 mB 差额计入滤饼、滤布每批消耗（O-10）；滤饼回收只出石膏（磷随独居石碱分解副产）；钨精矿 + NaOH 一步 WO₃（O-12）；黄铁矿主线铁全丢（O-13）；Create 借用加工配方沿用 Create 默认时长（O-14）；钛碳热还原（O-02）、NdFeB 用硼砂作硼源（O-04）、焊料 Sn/Pb 1:1 为 Sn36Pb64 近似、镍基高温合金 W 占比 45 wt% 且 5 锭进 2 锭出（O-08）。O-09：方铅矿渣回收加 15% 银粒；La₂O₃ / 稀土荧光粉已接下游。2026-12-28 前期生存 P0：岩盐溶水 / 二氧化硫 / 三氧化硫 / 硫酸 / 煤焦油 5 条已零门禁放行（节点仍解锁 38 条）。', '石膏 / 硼酸 / 磷酸 / 氢氟酸（硫酸线 P1 钥匙）；硫氧化、钼 / 锌 / 贵金属、稀土湿法 / 萃取（P507）与芯片化工前驱体；机床冷却液（车床 / 卧式铣床的冷却液入口）'),
    ('electrolysis', '电解', '电解池工艺', 'chem', 1, ['basic_computing'], 'unit_operations:graphite_electrode', None, '电解池四条产线：氯碱（氯气 + 氢气 + 氢氧化钠溶液）、电解水（氧气 + 氢气）、铜电解精炼（精炼铜 + 残极 + 阳极泥；精炼铜再经 Create 加热搅拌（热法冶金）精炼为高纯铜锭）、熔盐电解（氧化钕 + 熔盐 → 钕锭）。P1 的纯气、碱、高纯铜与稀土金属全部由此起步。2026-12-28 前期生存 P0：电解水 / 氯碱 2 条已零门禁放行（节点仍解锁精炼铜 / 电解钕 2 条）。', '纯氧气 / 氢气 / 氯气、氢氧化钠溶液、高纯铜、钕锭'),
    ('arc_smelting', '电弧冶金', '电弧炉工艺', 'metal', 1, ['basic_computing'], 'unit_operations:graphite_electrode', None, '电弧炉的硅热还原与石墨化：石英 ×2 + 煤 → 冶金硅锭（整条硅链的起点）；煤 ×4 → 石墨粉。2026-12-28 前期生存 P0：石墨粉（煤×4）已零门禁放行（节点仍解锁冶金硅锭 1 条）。', '冶金硅锭、石墨粉（硅链起点）'),
    ('zone_refiner', '区域熔炼炉', '区域熔炼 · 高纯多晶硅', 'metal', 3, ['arc_smelting', 'electrolysis', 'organic_chemicals', 'heat_metallurgy'], 'unit_operations:high_purity_copper_ingot', 'zone_refiner', '冶金硅锭在区域熔炼炉里提纯为高纯多晶硅锭（失败返料）。中控台特征料 = 高纯铜锭（Create 加热搅拌 / 热法冶金），中心料 = 坩埚。', '暖瓷搪瓷 + 高纯铜母线（电解精炼）'),
    ('magnetic_press', '磁场取向压机', '钕铁硼取向成型', 'metal', 3, ['electrolysis', 'chemical_engineering', 'organic_chemicals'], 'unit_operations:neodymium_metal', 'magnetic_press', '磁场取向压机（当前 0 条配方，待后续功能）：原「钕铁硼粉 → 钕铁硼生坯（随后烧结为磁体）」已于 2026-12-30 迁回 Create 工作盆压实（create:compacting，magnetic_press_ndfeb），机器方块 / 中控台 / 研究节点保留。稀土 / 贵金属线全程只吃 P0 的化学池 / 电解池（压滤用板框压滤机 filter_press 节点，3×2×3 正式多方块）；中控台走钢灰柜体（高纯锌）。', '稀土萃取前段 + 电解钕'),
    ('sorting_table', '分选摇床', '尾矿分选 · 低品位矿', 'chem', 3, ['electrolysis', 'organic_chemicals', 'heat_metallurgy'], 'unit_operations:solder_ingot', 'sorting_table', '石屑进摇床：尾矿 + 12 种低品位矿（各约 0.10% 概率），低品位矿再经鼓风机洗涤富集。中控台特征料 = 高纯铜锭，中心料 = 焊锡锭（2026-12-30 起焊锡由 Create 加热搅拌 ore_solder_alloy 产出；节点仍前置 heat_metallurgy）。', '高纯铜 + 焊锡锭'),
    ('wafer_saw', '切片 / 划片机', '单晶硅锭切片 · 划片', 'fab', 3, ['electrolysis', 'organic_chemicals', 'heat_metallurgy'], 'unit_operations:high_purity_iron_ingot', 'wafer_saw', '钝化晶圆按 10 / 6 / 3 / 1μm 档划成 4 / 6 / 8 / 12 颗裸片（4 条机器配方 fab_dice_*）；原「单晶硅锭 → 硅片 ×8（籽晶副产）」已于 2026-12-30 迁回 Create 动力锯（create:cutting，fab_saw_ingot）。', '暖瓷搪瓷 + 高纯铁锭（锯架）'),
    ('polisher', '抛光机', '晶圆 / 基板抛光（CMP）', 'chem', 2, ['electrolysis', 'organic_chemicals'], 'unit_operations:alumina', 'polisher', '硅片 + 石英粉 + 水 → 抛光硅片；熔融石英 → 抛光基板（掩模线起点）；另有氧化铝 / 氧化铈 / 氧化镧浆料三条替代路线（氧化镧来自稀土反萃）。氧化铝来自铝土 + 氢氧化钠（氯碱副产）。', '暖瓷搪瓷 + 氧化铝（铝土 + NaOH）'),
    ('clean_station', '清洗站', '晶圆 / 基板清洗', 'chem', 2, ['chemical_engineering', 'electrolysis', 'organic_chemicals'], 'unit_operations:boric_acid', 'clean_station', '抛光硅片 → 洁净硅片、抛光基板 → 清洗后基板；另有氢氟酸清洗工艺（抛光硅片 + 氢氟酸 → 洁净硅片）。硼酸来自化学池硫酸线。', '暖瓷搪瓷 + 硼酸（硫酸线）'),
    ('spin_coater', '涂胶站', '旋涂光刻胶 / 电子束胶', 'fab', 2, ['chemical_engineering', 'electrolysis', 'organic_chemicals'], 'unit_operations:v4_platter', 'spin_coater', '首层涂胶（10μm 起步：氧化硅片 + 光刻胶 → 涂胶晶圆）、6 / 3 / 1μm 多层涂胶（层 1–3），以及掩模基板涂电子束胶。光刻胶 / 电子束胶链吃苯酚–甲醛–氯气（化学池 + 氯碱）。', '暖瓷搪瓷 + 压盘（v4_platter）'),
    ('develop_station', '显影站', '晶圆 / 掩模显影', 'fab', 2, ['spin_coater', 'organic_chemicals'], 'unit_operations:borosilicate_glass', 'develop_station', '四档晶圆显影（10 / 6 / 3 / 1μm，吃氢氧化钠溶液）与掩模显影（直写后掩模 → 显影后掩模，档位随件携带）。', '暖瓷搪瓷 + 硼硅玻璃（耐碱显影槽）'),
    ('inspect_station', '检测站', '掩模缺陷检测', 'fab', 2, ['develop_station', 'organic_chemicals'], 'create:polished_rose_quartz', 'inspect_station', '掩模四档缺陷检测：良品率 0.98 / 0.96 / 0.94 / 0.92，失败出坏掩模（可粉碎回收石英粉）。光学镜片用 Create 磨制玫瑰石英。（E2/C-03：v5s_spec_stage 已去 clean_wafer，改铜板。）', '暖瓷搪瓷 + 磨制玫瑰石英（光学镜片）'),
    ('mask_writer', '电子束直写站', '掩模直写 · 档位上限', 'mask', 3, ['arc_smelting', 'electrolysis', 'organic_chemicals', 'heat_metallurgy'], 'unit_operations:tungsten_ingot', 'mask_writer', '电子束直写四档掩模（10 / 6 / 3 / 1μm）。芯片插槽里放的芯片档位决定可写上限：空槽 → 10μm；10μm 芯片 → 10 / 6μm；6μm 芯片 → 10 / 6 / 3μm；3μm 或 1μm → 全档。首块 10μm 掩模版仍走纯手搓 4 步，直写机中控台的中心料就是它（手工名与贴膜站量产同名 reticle_10um，按设计保留双路径 C-14）。中控台起始料 = 钢锭（Create 加热搅拌 / 热法冶金），另需首块 10μm 掩模版（手搓 4 步）。（E2/C-03：v5s_eb_stage 去 mask_blank，改石英。）', '钨 / 钼（纯氢还原）+ 首块 10μm 掩模版（手搓 4 步）'),
    ('pellicle_station', '贴膜站', '掩模贴防护膜', 'mask', 2, ['inspect_station', 'organic_chemicals'], 'unit_operations:pellicle', 'pellicle_station', '检测后掩模 + 防护膜 → 四档掩模版（reticle_10 / 6 / 3 / 1μm），贴膜后回到曝光与直写，闭环。（E2/C-03：v5s_maskstage 去 mask_blank，改石英。）', '暖瓷搪瓷 + 防护膜'),
    ('die_attacher', '贴片机', '划片裸片贴装', 'back', 3, ['wafer_saw', 'electrolysis', 'organic_chemicals'], 'unit_operations:v4_hotplate', 'die_attacher', '划片后的裸片 + 贴片胶 + 引线框架 → 贴装裸片。中控台走暖瓷柜体，特征料 = 精密构件，中心料 = 热台（v4_hotplate）。', '暖瓷搪瓷 + 热台（v4_hotplate）'),
    ('wire_bonder', '键合机', '金线键合', 'back', 3, ['die_attacher', 'organic_chemicals'], 'unit_operations:bond_wire', 'wire_bonder', '贴装裸片 + 键合丝（金锭动力锯切出，Create 配方不设门禁）→ 键合裸片。', '暖瓷搪瓷 + 键合线（bond_wire）'),
    ('package_station', '塑封机', '环氧塑封（MOLD）', 'back', 3, ['wire_bonder', 'chemical_engineering', 'electrolysis', 'organic_chemicals'], 'unit_operations:molding_compound', 'package_station', '键合裸片 + 塑封料 → 塑封芯片。塑封料走苯酚–甲醛–氯碱湿法线；特征料 = 塑封料，中心料 = 压机头 / 上模。', '暖瓷搪瓷 + 塑封料（酚醛 / 甲醛 / 氯碱线）'),
    ('tester', '测试机', '成品测试 · 良品率', 'back', 3, ['package_station', 'organic_chemicals'], 'createaddition:gold_wire', 'tester', '塑封件四档测试（10 / 6 / 3 / 1μm）：良品率 0.98 / 0.95 / 0.90 / 0.85，失败出坏芯片（粉碎回收金粒）；产出 chip_10 / 6 / 3 / 1μm，即档位门里的准入证。（E2/C-03：v5s_wafer_stage 去 clean_wafer / control_pcb，改铜板 + 电子管。）', '暖瓷搪瓷 + 金线（高频探针）'),
    ('crystal_puller', '直拉单晶炉', '直拉单晶 · 籽晶', 'metal', 4, ['zone_refiner', 'organic_chemicals'], 'unit_operations:purified_silicon_ingot', 'crystal_puller', '高纯多晶硅锭 + 籽晶 → 单晶硅锭（籽晶副产，失败返高纯多晶硅）。中控台特征料 = 镍基高温合金锭（绞盘 / 提拉机构），中心料 = 首炉高纯多晶硅锭。', '高纯多晶硅（区域熔炼炉）+ 镍基高温合金'),
    ('furnace_station', '高温炉', '氧化 / 钝化 / 熔融石英', 'metal', 5, ['crystal_puller', 'wafer_saw', 'clean_station', 'organic_chemicals'], 'unit_operations:clean_wafer', 'furnace_station', '洁净硅片 + 氧气 → 氧化硅片；四档钝化（层 1–4，完成一层才能进下一档）（5 条工位配方）；原「石英块 → 熔融石英」已于 2026-12-30 迁回原版高炉烧炼（minecraft:blasting，fab_fused_silica）。', '洁净硅片（清洗站）+ 镍基高温合金'),
    ('etch_station', '刻蚀站', '晶圆 / 掩模刻蚀', 'fab', 5, ['furnace_station', 'develop_station', 'electrolysis', 'organic_chemicals'], 'unit_operations:silicon_wafer', 'etch_station', '四档晶圆刻蚀（10 / 6 / 3 / 1μm，吃氢氟酸湿法刻蚀）与掩模刻蚀（显影后掩模，吃氯气）；中心料 = 硅片（切片机）。', '硅片（切片机）+ 氢氟酸（氟石 + 硫酸）'),
    ('strip_station', '去胶站', '去胶 · 晶圆检测', 'fab', 5, ['etch_station', 'polisher', 'organic_chemicals'], 'unit_operations:polished_wafer', 'strip_station', '四档去胶（10 / 6 / 3 / 1μm，吃氧气）与掩模去胶；晶圆检测良品率 0.98 / 0.96 / 0.94 / 0.92，失败出坏片。中心料 = 抛光硅片。', '抛光硅片（抛光机）+ 高纯铜'),
    ('sputter_station', '溅射镀膜站', '磁控溅射 · 掩膜闭环', 'metal', 6, ['furnace_station', 'clean_station', 'polisher', 'organic_chemicals'], 'unit_operations:cleaned_substrate', 'sputter_station', '清洗后基板 + 铬靶 → 镀铬基板；镀铬基板 + 氧化铬靶 → 镀抗反射层基板（AR 基板），再经涂电子束胶成为掩模基板。6μm 起的掩模全部依赖这条掩膜闭环；中心料 = 清洗后基板。', '清洗后基板（清洗站）+ 钛（真空腔体）'),
    ('tier_10um', '10μm 制程', '曝光 + 10μm 芯片', 'mask', 5, ['strip_station', 'tester', 'mask_writer', 'inspect_station', 'pellicle_station'], 'unit_operations:reticle_10um', None, '10μm 曝光（lithography_exposure_10um）+ 10μm 机器控制模块。首块 10μm 掩模版是唯一纯手搓掩模（4 步：石英块 + 钻石 → 高纯石英 → + 钻石 + 石英粉 → 手工抛光基板 → + 铬锭 + 电子束胶 → 手工镀铬涂胶基板 → + 钻石 + 金块 + 红石 → reticle_10um）。已知简化 / 口径：去胶检测良率 98/96/94/92%、测试 98/95/90/85%，每片裸片 4/6/10/16（F-06：1μm 期望 ≈9.7 芯片/片，约 10μm 3.84 的 2.5×）；裸片数为抽象值（F-07），四层循环为抽象层循环、无独立层间薄膜/掺杂/金属化（F-12），每片每层 1 个光刻胶（F-08），按设计接受。', '首块 10μm 掩模版（手搓 4 步）+ 10μm 完整流片线'),
    ('tier_6um', '6μm 制程', '曝光 + 6μm 芯片', 'mask', 6, ['tier_10um', 'sputter_station'], 'unit_operations:reticle_6um', None, '6μm 曝光 + 6μm 机器控制模块。直写机芯片槽需放 10μm 芯片；掩模基板走「熔融石英 → 抛光 → 清洗 → 溅射铬 → 溅射氧化铬 → 涂胶」的掩膜闭环；晶圆二层布线（6μm 涂胶 → 曝光 → 显影 → 刻蚀 → 去胶）。', '10μm 芯片（直写机芯片槽）+ 溅射铬 / 氧化铬掩模基板'),
    ('tier_3um', '3μm 制程', '曝光 + 3μm 芯片', 'mask', 6, ['tier_6um'], 'unit_operations:reticle_3um', None, '3μm 曝光 + 3μm 机器控制模块 + 任务指挥核心（3μm 芯片 + 控制电路板 + 绿宝石块 + 金块）。直写机需 6μm 芯片；三层布线。', '6μm 芯片 + 三层布线'),
    ('tier_1um', '1μm 制程', '曝光 + 1μm 芯片', 'mask', 6, ['tier_3um'], 'unit_operations:reticle_1um', None, '1μm 曝光 + 1μm 机器控制模块 + 量子控制核心 + 自检与能量护盾控制模块（1μm 芯片 + 基岩合金块）。直写机需 3μm / 1μm 芯片；四层布线 + 氧化铬抗反射层，是整条链的终点。F-06 后 1μm 期望芯片 ≈9.7 / 片（每片 16 裸片 × 0.92⁴ × 0.85），约 10μm 的 2.5×。', '3μm 芯片 + 四层布线 + 氧化铬抗反射层'),
    # ── 气体化工（2026-12-26 气体线纳入门禁；2026-12-27 追加第七台大气收集机；
    #    2026-12-27 第 3 期空分塔改通用分离塔 8 条配方 → 机器配方 17→24 条）：
    #    7 台气体机器 + 24 条机器配方 + 12 条气体化学 ──
    ('cryo_air_tower', '深冷空分塔', '通用分离 · 8 种可分 / 18 种放掉', 'gas', 2, ['electrolysis', 'chemical_engineering', 'atmosphere_collector', 'organic_chemicals'], 'unit_operations:alumina', 'cryo_air_tower', '深冷空分塔（通用分离塔）把任意混合气（最多 18 种组分，如大气收集机的空气、电解池的氯碱/电解水混合气、混配器配气）整罐深冷分离：面板「分离控制」18 行列表（滚轮翻看）——8 种可分（N₂/O₂/Ar/CO₂/Cl₂/H₂/CO/SiH₄）单选 1 种「分出」，18 种任一可多选「放掉」直接放空；分出/放掉 = floor(批次×千分比/1000)，余气 = 批次 − 分出 − 放空（mixed_gas 带新成分），纯气进 1 号罐、余气进 2 号罐；200 刻 · 4000 FE · 64 SU，出气罐 2×20000 mB；余气可回塔改目标再分。中控台特征料 = 氧化铝（铝土 + 氢氧化钠），中心料 = 硼硅玻璃。', '氧化铝（电解氯碱）+ 硼硅玻璃；暖瓷搪瓷 + 精密构件；电解混合气出氯 / 氢'),
    ('steam_reformer', '蒸汽重整炉', '水蒸气重整 · 合成气', 'gas', 2, ['arc_smelting', 'electrolysis', 'chemical_engineering', 'organic_chemicals', 'gas_mixer', 'roasting_kiln'], 'unit_operations:graphite_electrode', 'steam_reformer', '蒸汽重整炉把煤 / 燃气 / 水蒸气重整变换为 CO + H2 合成气（煤气化 / 部分氧化 / 变换 / 产汽 4 条机器配方）；合成气再供甲醇合成、Mond 法高纯铁、H2S / Claus 硫回收与合成氨进料（化学池 4 条）。已知口径：气-气反应 0 SU、气-固反应 32 SU；FE 按刻取整后有 ±2–3% 偏差（G-16，按设计接受）。中控台特征料 = 石墨电极，中心料 = 坩埚。', '石墨电极 + 坩埚（Create 压实）'),
    ('ozone_generator', '臭氧发生器', '介质阻挡放电 · 臭氧', 'gas', 2, ['electrolysis', 'chemical_engineering', 'organic_chemicals', 'roasting_kiln'], 'unit_operations:borosilicate_glass', 'ozone_generator', '臭氧发生器用高压放电把纯氧 / 空气制成臭氧（1 条机器配方）；臭氧氧化 SO2 → SO3（硫酸线）与臭氧去胶 / 基板清洗（化学池 + 工位配方）。中控台特征料 = 硼硅玻璃，中心料 = 反应槽 / 电解液槽。', '硼硅玻璃 + 反应槽；纯氧（电解）'),
    ('gas_mixer', '气体混配器', '多气配比 · 混合气', 'gas', 2, ['electrolysis', 'organic_chemicals', 'cryo_air_tower'], 'unit_operations:gas_bottle', 'gas_mixer', '气体混配器按比例混配多路纯气（H2/CO 合成气、CO2/H2 甲醇气、SiO₂ 前驱气、氨合成进料、HCl 1:1 进料共 5 条机器配方；G-17 补 gas_mix_hcl_feed：H2 1000 + Cl2 1000 → 2000 mB 500/500 混合气）；已改管网进气（从 GAS 口接纯气，不再吃气瓶），进气罐 2×4000 mB。已知口径：FE 按刻取整、混配器配方 stress=0（按设计接受，G-16）。中控台特征料 = 气瓶，中心料 = 气体阀门。', '气瓶 + 气体阀门（气体网 P0 件）'),
    ('ammonia_synthesis_tower', '合成氨塔', '哈伯法 · 氨 + 硝酸', 'gas', 4, ['arc_smelting', 'electrolysis', 'steam_reformer', 'cryo_air_tower', 'organic_chemicals', 'clean_station', 'heat_metallurgy'], 'unit_operations:nickel_superalloy_ingot', 'ammonia_synthesis_tower', '合成氨塔把氮气 + 氢气压合成氨（1 条机器配方）；氨再经氧化 → NO → NO2 → 硝酸 → 硝酸氧化硅片（化学池 4 条）。已知口径：FE 按刻取整、应力 0 SU（G-16）；硝酸氧化硅片需洁净硅片（clean_station）；中控台需高纯铁与不锈钢锭（Create 加热搅拌 / 热法冶金）。中控台起始料 = 高纯铁锭，部署料含不锈钢锭。', '镍基高温合金（钨 / 铬 / 镍）+ 高纯铁（电解 / Mond）'),
    ('cvd_furnace', '气相沉积炉', '硅烷 / 氯硅烷 · 多晶硅与 SiO₂ 薄膜', 'gas', 4, ['zone_refiner', 'organic_chemicals', 'clean_station', 'gas_mixer'], 'unit_operations:purified_silicon_ingot', 'cvd_furnace', '气相沉积炉（CVD）：SiHCl3 / SiH4 沉积多晶硅（西门子法，2 条）与 SiH4 / 氧气沉积 SiO2 薄膜（1 条）；HCl 与氯硅烷在化学池循环回收（3 条）。四档钝化走高温炉炉管（fab_passivate_*）。已知简化：SiHCl3 + 3H2 → SiH4 + 3HCl 是歧化 + SiCl4 氢化的净式（G-15），不单列 SiCl4 中间体。中控台特征料 = 石墨电极，中心料 = 高纯多晶硅锭（区域熔炼炉）。', '石墨电极 + 高纯多晶硅（区域熔炼炉）+ 氯硅烷 / 硅烷'),
    ('atmosphere_collector', '大气收集机', '大气取气 · 空气混合气', 'gas', 1, ['basic_computing', 'electrolysis', 'organic_chemicals'], 'create:propeller', 'atmosphere_collector', '大气收集机从环境大气无输入取气，经进气百叶、滤芯除尘与离心风机压缩，产出 4000 mB 空气配比混合气（N₂ 780 / O₂ 210 / Ar 9 / CO₂ 1‰，1 条机器配方）；只吃 FE 与旋转应力。中控台特征料 = 螺旋桨，中心料 = 铁板。', '螺旋桨（风机驱动）+ 铁板（机壳）'),
    # ── 2026-12-27 第 4 期：气体线第八台灌装台（38 条机器配方）──
    ('bottling_station', '灌装台', '空瓶 ↔ 满瓶 · 便携气瓶', 'gas', 1, ['basic_computing', 'organic_chemicals'], 'unit_operations:gas_bottle', 'bottling_station', '灌装台（5×4×3）把气体灌进便携气瓶（18 种纯气 + 任意配比混合气，19 条灌装配方），或把满瓶放回空瓶并将气体排回管网（19 条放气配方，共 38 条机器配方）：灌装 40 刻 · 400 FE · 16 SU，放气 20 刻 · 200 FE · 8 SU；混合气成分原样继承。中控台特征料 = 气瓶，中心料 = 铁板。', '空瓶 + 气瓶（便携转运）'),
    # ── 2026-12-28 冶金缺失机器 5 台（焙烧回转窑 / 熔铸炉 / 真空电弧炉 / 真空烧结炉 / 选矿浸出槽）──
    ('leaching_vat', '选矿浸出槽', '碎矿浸出 · 精矿精制', 'metal', 1, ['basic_computing'], 'unit_operations:crushed_pyrite', 'leaching_vat', '选矿浸出槽（8×3×3）把粉碎矿按矿种分 4 类药方浸出成精矿（12 条机器配方：硫化矿 / 磷灰石 / 萤石 → 硫酸 500 + 水 500；钛铁矿 / 锰 → 硫酸 1000 + 水 500；镍 / 黑钨 → 氢氧化钠溶液 500 + 水 500；锡石 / 硼砂 → 水 1000 重选水洗不加热；100 刻 · 3000 FE · 24 SU；水洗无热、其余加热）。中控台特征料 = 碎黄铁矿（粉碎产物），中心料 = 方解石。O-11：不再统一水 + 方解石，改按硫化矿 / 氧化矿 / 碱浸 / 重选 4 类分药方。2026-12-28 前期生存 P0：浸出槽中控台前移进 P0、水浸锡石 / 硼砂 2 条零门禁放行；节点解锁剩余 10 条酸 / 碱浸（P0 起步节点）。', '碎矿 + 方解石 + 水（串联浸出槽）'),
    ('roasting_kiln', '焙烧回转窑', '氧化焙烧 · 精矿煅烧', 'metal', 2, ['leaching_vat', 'arc_smelting', 'organic_chemicals'], 'unit_operations:refined_pyrite', 'roasting_kiln', '焙烧回转窑（8×4×3）在倾斜回转筒里把精矿氧化焙烧 / 煅烧成可冶炼物料（9 条机器配方：refined_smelt_{pyrite→硫磺粉×2, ilmenite→二氧化钛×2, molybdenite→钼精矿×2, wolframite→钨精矿×2}；原矿 + 煤焙烧出硫磺粉 / 二氧化钛 + 1 铁粒；钨精矿 + 氢氧化钠溶液 500 mB → 三氧化钨；二氧化钛 + 煤 → 海绵钛；氟碳铈矿粗矿 → 焙烧氟碳铈矿（稀土前端氧化焙烧，120 刻 · 4800 FE · 32 SU · 高温））。已知简化：海绵钛用 TiO₂ + 煤碳热还原（O-02，非克劳尔 TiCl₄ / Mg 循环）；钨精矿 + NaOH 一步出 WO₃（O-12，跳过 Na₂WO₄ 浸出 / 酸沉 / 煅烧）；黄铁矿主线铁全丢、焙烧旁路只 1 铁粒（O-13，0.5× 捷径）。中控台特征料 = 精制黄铁矿，中心料 = 耐火黏土。', '精制矿（浸出槽）+ 耐火黏土'),
    ('heat_metallurgy', '热法冶金', 'Create 加热搅拌 · 钢铁与精炼', 'metal', 1, ['basic_computing', 'arc_smelting'], 'unit_operations:sponge_iron', None, '用机械动力的加热搅拌与压实完成钢铁与金属精炼：高纯铁、钢锭、不锈钢、铜锌提纯、合金与精矿还原；钢档不再需要熔铸炉。', '海绵铁 + 石墨粉 + 煤与合金料（Create 加热搅拌 / 压实）'),
    ('vacuum_arc_furnace', '真空电弧炉', '真空自耗电弧 · 钛锭', 'metal', 4, ['heat_metallurgy', 'electrolysis', 'organic_chemicals'], 'unit_operations:titanium_sponge', 'vacuum_arc_furnace', '真空电弧炉（5×5×4）在封闭真空炉壳内用竖直自耗电极 + 水冷铜坩埚熔炼活性金属（3 条机器配方：海绵钛×2 → 钛锭（200 刻 · 24000 FE · 64 SU · 高温）；镍基高温合金 VAR 重熔（2 镍 + 铬 + 铁 + 钨 → 镍基高温合金锭×2）；钨粉×2 → 钨锭（真空电弧，160 刻 · 19200 FE · 64 SU）；GAS 口接氩气保护）。已知简化：上游海绵钛仍是 TiO₂ + 煤碳热还原（O-02），真空电弧炉只承担下游熔炼。中控台特征料 = 海绵钛，中心料 = 石墨电极。', '海绵钛（焙烧窑）+ 石墨电极'),
    ('sintering_furnace', '真空烧结炉', '真空 / 保护气氛烧结 · 钕铁硼', 'metal', 3, ['magnetic_press', 'heat_metallurgy', 'organic_chemicals'], 'unit_operations:ndfeb_alloy', 'sintering_furnace', '真空烧结炉（7×3×4）在砖砌厚壳炉箱里用石墨加热炉膛烧结（13 条机器配方：钕铁硼生坯 → 烧结钕铁硼磁体；钼粉×2 → 钼锭（粉末冶金烧结）；石墨粉×2 + 耐火黏土 → 石墨电极；另含硬质相 / 复合压坯 / 电池正极等烧结配方；特种钢坯改由本节点门禁的 Create 压实（create:compacting heated，200 刻）热成型；GAS 口接氩气 / 氢气）。2026-12-30 配方审计：钕铁硼合金 → 钕铁硼粉 迁回 Create 磨石（create:milling · ndfeb_powder，200 刻）。已知简化：NdFeB 用硼砂作硼源（O-04，未上 FeB / 单质硼）；真空 / 气氛烧结为近似。中控台特征料 = 钕铁硼合金，中心料 = 石墨电极。', '钕铁硼合金 + 石墨电极（取向压机之后）'),
    # ── 2026-12-28 机床 / 车床重置（旧 3×2×2 空壳退役，新一系 v5 两台）──
    ('lathe', '车床', '车削回转体 · 主轴 / 丝杠', 'metal', 1, ['basic_computing', 'chemical_engineering'], 'create:shaft', 'lathe', '车床（7×3×3，P1）把铁锭车成回转体机件（2 条机器配方：铁锭×2 + 主轴坯 → 主轴单元；铁锭 → 主轴坯 ×2；80–100 刻 · 2400–3000 FE · 32 SU）。三前置 = 应力 + FE + 冷却液：冷却液/水从背面 FLUID_IN 口进（250 mB/批；水 8 倍耗量），刀头槽放车刀（冷却液 1000 次 / 水 50 次），缺液或缺刀头停机且保留进度。中控台特征料 = 传动轴，结构件核心料 = 铁板 / 安山合金；主轴单元是卧式铣床中控台的中心料。', '铁锭 + 安山合金（Create 普及件）+ 化学工程冷却液 + 车刀'),
    ('machine_tool', '卧式铣床', '铣削平面 / 槽 · 机件加工', 'metal', 2, ['lathe', 'arc_smelting'], 'unit_operations:spindle_unit', 'machine_tool', '卧式铣床（5×4×4，P2）用立柱 + 前伸横梁吊住卧式主轴头，圆盘铣刀在 5 格连纹 T 型槽工作台上铣削（3 条钢 / 不锈钢 / 钛弓身机加配方不设研究门禁，建好铣床即可加工；本节点解锁控制台合成与铣刀合成）。三前置 = 应力 + FE + 冷却液：冷却液/水从背面 FLUID_IN 口进（500 mB/批；水 8 倍耗量），刀头槽放铣刀（冷却液 1000 次 / 水 50 次），缺液或缺刀头停机且保留进度。中控台特征料 = 主轴单元（车床产物），中心料 = 铁板。', '主轴单元（车床）+ 铁板 + 冷却液 + 铣刀'),
    ('organic_chemicals', '有机化工', '煤沥青 · 碳纤维 · 酚醛层压板 · 控制电路板', 'chem', 1, ['chemical_engineering', 'electrolysis'], 'unit_operations:novolak_resin', None, '把煤焦油 → 煤沥青 → 沥青纤维 → 预氧化 → 碳纤维 → 预浸料 → 固化 → 酚醛层压板 → 覆铜板 → 蚀刻裸板 → control_pcb 整条链接上：化学池 6 条（含碳纤维；碳-碳复合材料旁路改真空烧结炉高温炭化，不用于 PCB 链）+ 真空烧结炉 1 条 + Create 压实 4 条（固化 / 层压 / 覆铜 / 石英谐振器）+ Create 机械合成 1 条总装；0 新机器 / 0 新流体 / 0 新方块。吃 control_pcb 的 32 个中控台节点以此为前置；沥青纺丝需接入应力口并提供 16 SU 应力。', '酚醛树脂 + 氯碱 + 化学池（煤焦油 → 碳纤维 → 酚醛层压板 → 覆铜板 → 蚀刻 → control_pcb）'),
    # ── 2026-12-28 终局材料与奇观：6 台奇观机器（全部 P4 · rank 6 · metal 泳道）──
    ('super_solid_aggregation', '超固态物质聚合场', '人工基岩 · 凝相骨架聚合', 'metal', 6, ['tier_1um', 'zone_refiner', 'heat_metallurgy', 'sintering_furnace', 'vacuum_arc_furnace', 'organic_chemicals'], 'unit_operations:tungsten_carbide', 'aggregation_field', '超固态物质聚合场（9×9×9）：烧结坯×2 + 熔融下界合金 1000 mB + 氩气 1000 mB → 人工基岩×2（600 刻 · 240,000 FE · 128 SU · 高温）。本节点解锁 9 项（含中控台）：碳化硅（石英块 + 石墨粉 → 碳化硅 → Create 粉碎 晶须）、特种钢（高纯铁 + 铬 + 钨粉 + 石墨粉 → 特种钢锭 → Create 粉碎 粘结相粉；特种钢坯的 Create 压实归真空烧结炉节点）、复合配料（Create 搅拌）→ 硬质相复合粉（真空烧结）→ 复合压坯（磁压机）→ 烧结坯（真空烧结）。', '烧结坯（复合配料：碳化钨 + 碳-碳 + 碳化硅晶须 + 特种钢粘结相粉 + 铱 + 稀土晶粒细化剂 → 搅拌 → 硬质相复合粉 → 压坯 → 真空烧结）+ 熔融下界合金 + 氩气'),
    ('molecular_reassembly', '分子重组仪', '人工下界之星 · 点石成金 · 铱兜底', 'metal', 6, ['tier_1um', 'crystal_puller', 'zone_refiner', 'heat_metallurgy', 'chemical_engineering', 'organic_chemicals'], 'unit_operations:neodymium_oxide', 'molecular_reassembler', '分子重组仪（9×9×7）：掺钕激光玻璃棒×1 + 钨锭×2 + 氢 2000 + 氩 1000 → 人工下界之星×1（600 刻 · 480,000 FE · 128 SU · 高温）；另有点石成金（深板岩×32 + 虚空星馏分 100 + 虚空息馏分 100 → 金锭）与铱兜底（80 万 FE）。', '掺钕激光玻璃棒（直拉单晶炉：氧化钕 + 熔融石英）+ 钨锭 + 氢 / 氩'),
    ('void_distillation', '虚空蒸馏塔', '虚空相分馏 · 星馏分 / 息馏分 / 釜残', 'metal', 6, ['tier_1um', 'molecular_reassembly', 'chemical_engineering', 'organic_chemicals'], 'unit_operations:rare_earth_phosphor', 'void_distillation_tower', '虚空蒸馏塔（7×7×13）：人工下界之星 → 虚空星馏分 2000 mB + 釜残 250 mB（高温段）；仿生龙息 2000 mB → 虚空息馏分 1000 mB + 釜残 1000 mB（加热段）；原版下界之星 / 龙息瓶只作 1/4 应急。另配化学池配方 仿生龙息配制 + 釜残回炼。', '人工下界之星（分子重组仪）+ 仿生龙息（稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽，化学池）'),
    ('bedrock_foundry', '基岩合金熔铸炉', '熔融下界合金 · 基岩合金浸渍熔铸', 'metal', 6, ['super_solid_aggregation', 'void_distillation', 'heat_metallurgy', 'vacuum_arc_furnace'], 'unit_operations:hard_phase_blend', 'bedrock_foundry', '基岩合金熔铸炉（13×5×6）：熔 远古残骸 / 下界合金碎片 / 下界合金锭 → 熔融下界合金（1000 / 1000 / 5000 mB）；浸渍熔铸 人工基岩×2 + 人工下界之星×1 + 虚空星馏分 1000 mB + 虚空息馏分 1000 mB → 基岩合金锭×2（600 刻 · 300,000 FE · 128 SU · 高温）。取代占位 fab_chem_bedrock_alloy。', '人工基岩（超固态聚合场）+ 人工下界之星（分子重组仪）+ 虚空星馏分 / 虚空息馏分（虚空蒸馏塔）'),
    ('spatial_compressor', '空间压缩工厂', '9 → 1 空间压块 · 物流奇观', 'metal', 6, ['bedrock_foundry', 'void_distillation'], 'unit_operations:bedrock_alloy_ingot', 'spatial_compressor', '空间压缩工厂（11×9×7）：9 基岩合金锭 + 虚空息馏分 100 mB → 基岩合金块（100 刻 · 36,000 FE），反向解压；金 / 铁块 9↔1。基岩合金块唯一来源（删 3×3 手搓）。', '基岩合金锭（熔铸炉）+ 虚空息馏分（虚空蒸馏塔）'),
    # ── 2026-12-28 板框压滤机（稀土前端正式多方块压滤；追加在末尾以保持既有协议下标不变）──
    ('bedrock_forge', '基岩合金装备', '终局装备 · 动力合成', 'metal', 6, ['bedrock_foundry', 'spatial_compressor'], 'unit_operations:bedrock_alloy_ingot', None, '9 件基岩合金装备由 Create 动力合成器以 7×7 动力合成（49 台）：保留原有基础用料（锭 / 特性原料 / 特种钢件），并加入 4 种细节材料——强化握柄、防滑缠带、星锻镶边、星锻铆钉。胸甲另含集成式喷气背包×1 与集成鞘翅×1。集成式喷气背包 = 特种钢件×2 + 镍基高温合金锭×3 + 钛锭×4 + 1μm 机器控制模块×1；人工鞘翅 = 碳-碳复合材料×2 + 特种钢件×2 + 复合弓弦×2 + 1μm 机器控制模块×1 + 钛锭×1；集成鞘翅由唯一配方制成（人工鞘翅×1 + 特种钢件×3 + 1μm 机器控制模块×1），再随胸甲配方装入。本节点解锁以上全部配方。', '基岩合金锭（熔铸炉）+ 基岩合金块（空间压缩工厂）+ 特种钢件（车床）+ 1μm 芯片 / 控制电路板（tier_1um）'),
    ('filter_press', '板框压滤机', '板框压滤 · 稀土浸出液固液分离', 'metal', 2, ['chemical_engineering', 'organic_chemicals'], 'unit_operations:filter_cloth', 'filter_press', '板框压滤机（3×2×3）把稀土浸出液固液分离成滤液与滤饼：1000 mB 稀土浸出液 + 滤布 ×1 → 800 mB 稀土滤液 + 滤饼 ×1（160 刻 · 4800 FE · 32 SU · 常温不加热）。控制器 (1,0,2) 朝南；物品进 (0,0,2) 朝西（中控台左侧第一层，投滤布）、物品出 (2,0,2) 朝东（中控台右侧第一层，卸滤饼）、液体进 (0,0,1) 朝西、液体出 (1,0,0) 朝北、FE (2,0,1) 朝东、应力 (0,1,0) 朝西；蓝图「板框压滤机蓝图.nbt」。正式多方块替代已退役的 Create 机械压机 + 工作盆过渡做法（O-10：1000→800 mB 的 200 mB 差额计入滤饼、滤布每批消耗）。中控台中心料 = 滤布（辅料铁板）。', '滤布 + 稀土浸出液（化学池浸出）'),
    # ── 2026-12-29 火力发电机组（烧燃料 + 耗水产 FE；追加在末尾以保持既有协议下标不变）──
    ('thermal_power', '火力发电机组', '燃煤 / 岩浆发电 · 8,192 FE/t', 'metal', 3, ['heat_metallurgy', 'chemical_engineering', 'organic_chemicals'], 'unit_operations:graphite_electrode', 'thermal_power_unit', '火力发电机组（thermal_power_unit，13×9×6，P2，382 非空气 / 320 空气）把可烧物品（原版 stack.getBurnTime，如煤 / 木炭 1600 刻、煤炭块 16000 刻）与 Create Addition liquid_burning 液体燃料（1000 mB 起烧，岩浆 20000 刻）转成 FE：一份燃料总电量 E = round(64000 × (b/1600)^1.2)，固定并炉倍率 S = 128，燃烧刻 d = max(1, round(b/128))，额定输出封顶 8192 FE/t（超出则拉长 d = ceil(E/8192)，总电量不变）；每刻实发 floor(E/d) 且余数摊到末尾若干刻，求和严格等于 E。水耗起烧一次扣 ceil(b/8) mB（蓄水罐 4000 mB，只认水）；液体燃料罐 4000 mB，液体进液口一个口按流体自动分罐（水 → 水罐，有 liquid_burning 配方 → 燃料罐）。内部只出不进 FE 缓冲 128,000 FE（不能回灌），FE 经朝外蓝色 FE 口 machine_fe_port 输出（≤8192 FE/t）。例子：煤 64,000 FE · 13 刻 · 4923 FE/t · 200 mB 水；煤炭块 1,014,332 FE · 125 刻 · 8115 FE/t · 2000 mB；岩浆（1000 mB / 岩浆桶）1,325,782 FE · 162 刻 · 8184 FE/t · 2500 mB。控制器 (8,1,5) 朝南（machine_console_thermal_power_unit）；物品进 (4,0,5) 朝南、液体进 (0,0,2) 朝西、FE (12,0,2) 朝东；无应力 / 无气体口。状态：空转 IDLE / 运行中 RUNNING / 未成型 UNFORMED / 缺燃料 NO_FUEL / 缺水 NO_WATER / 输出缓冲满 OUTPUT_FULL（暂停态冻结进度不吞料）。中控台 Create 序列装配（起始 耐火砖柜体×1 → 部署 显示屏 / 石墨电极 / 铁板 / 控制电路板 → 压片；1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）；12 种 v5s_tpu_* 结构件 + 红砖填充；蓝图「火力发电机组蓝图.nbt」。', '石墨电极 + 控制电路板；煤炭 / 煤炭块 / 岩浆发电，蓝口出 8192 FE/t'),
    # ── 2026-12-29 储能电池七档（Wave 2 · 追加在末尾以保持既有协议下标不变；全部 chem 分支）──
    # 门禁数说明：Wave 2 先建 6 节点 + 已实装的材料/流体/电芯/电池成品配方门禁（28 条）。
    ('lead_acid_storage', '铅酸蓄电池', 'Pb / PbO₂ / H₂SO₄ · 最早可充', 'chem', 2, ['chemical_engineering', 'leaching_vat'], 'unit_operations:lead_acid_battery', None, '铅酸蓄电池（Pb–PbO₂ 体系；lead_acid_storage，P1 r2，4 卡 / 3,000 FE / 40 s；前置 化学工程 + 浸出槽；样件 lead_acid_battery）。解锁 2 条配方：chem_lead_oxide（化学池 · 加热：铅锭×1 + 氧气 500 mB → 氧化铅×2；80 刻 · 24 FE/t）与 mix_lead_acid_battery（Create 搅拌：铅锭×1 + 氧化铅×2 + 硼硅玻璃×1 + 玄武岩纤维×1 + 硫酸 500 mB → 铅酸蓄电池×1；100 刻）。档位 T0：4,096,000 FE · 8,192 / 8,192 FE/t · 满充满放 1:1 无损耗（100%）· 2.05× 容量 / 1.64× 功率 CA。', '化学工程 + 浸出槽 → 基础铅/玻璃/纤维 → 廉价起步电池'),
    ('sodium_ion_storage', '钠离子电池', 'Na(Ni,Fe,Mn)O₂ / 硬碳 · 无锂无钴', 'chem', 4, ['lead_acid_storage', 'sintering_furnace'], 'unit_operations:sodium_ion_battery', None, '钠离子电池（Na-ion 体系；sodium_ion_storage，P2 r4，8 卡 / 10,000 FE / 75 s；前置 铅酸蓄电池 + 真空烧结炉；样件 sodium_ion_battery）。解锁 7 条配方：chem_sodium_carbonate（化学池 · 加热：NaOH 溶液 1000 + CO₂ 1000 → 碳酸钠×2；80 刻 · 16 FE/t）、sinter_sodium_cathode（烧结炉 · 高温：碳酸钠×1 + 镍锭×1 + 锰锭×1 + 铁锭×1 → 钠电正极材料×4；160 刻 · 16,000 FE · 32 SU）、sinter_hard_carbon（烧结炉 · 高温：煤沥青×1 → 硬碳×2；120 刻 · 12,000 FE · 24 SU）、cell_sodium_ion（Create 搅拌：钠电正极×2 + 硬碳×2 + 盐×1 + 铜板×1 + 水 1000 → 钠离子电芯×2；160 刻；水系路线免电解液）、craft_sodium_ion_battery（机械合成：钠离子电芯×4 + 铁锭×2 + 铜板×1 + 控制电路板×1 → 钠离子电池×1），以及供高阶通用的 chem_dmc 与 chem_battery_electrolyte。档位 T2：16,384,000 FE · 32,768 / 32,768 FE/t · 满充满放 1:1 无损耗（100%）· 8.19× 容量 / 6.55× 功率 CA。', '铅酸蓄电池 + 烧结炉 → 无锂无钴钠电链（水系电芯，低档免深链）'),
    ('lfp_blade_storage', '磷酸铁锂刀片电池', 'LiFePO₄ 刀片长电芯 · CTP 无模组', 'chem', 4, ['sodium_ion_storage', 'roasting_kiln', 'electrolysis'], 'unit_operations:lfp_blade_battery', None, '磷酸铁锂刀片电池（LFP 体系；lfp_blade_storage，P3 r4，14 卡 / 22,000 FE / 125 s；前置 钠离子电池 + 焙烧回转窑 + 电解；样件 lfp_blade_battery）。解锁 11 条配方：锂辉石线 5 条（ore_spodumene_crush / spodumene_wash / roast_spodumene / chem_lithium_sulfate / chem_lithium_carbonate）、铝 2 条（electro_aluminum / press_aluminum_foil）、chem_iron_phosphate、sinter_lfp_cathode（240 刻 · 28,800 FE · 64 SU）、cell_lfp_blade（Create 搅拌：磷酸铁锂正极×2 + 石墨粉×2 + 铝箔×1 + 玄武岩纤维×1 + 电解液 1000 → 刀片电芯×2；320 刻）与 craft_lfp_blade_battery（机械合成：刀片电芯×4 + 铝锭×2 + 铜板×1 + 控制电路板×1 → 磷酸铁锂刀片电池×1）。档位 T4：65,536,000 FE · 131,072 / 131,072 FE/t · 满充满放 1:1 无损耗（100%）· 32.77× 容量 / 26.21× 功率 CA。', '钠离子电池 + 焙烧回转窑 + 电解 → 铁 + 锂（锂辉石酸焙烧法）→ 刀片电芯'),
    ('ncm_4680_storage', '三元锂电池', 'NCM811 + 硅碳负极 · 4680', 'chem', 5, ['lfp_blade_storage', 'sintering_furnace', 'organic_chemicals'], 'unit_operations:ncm_4680_battery', None, '三元锂电池（NCM811 体系；ncm_4680_storage，P3 r5，24 卡 / 44,000 FE / 220 s；前置 磷酸铁锂刀片电池 + 真空烧结炉 + 有机化工；样件 ncm_4680_battery）。解锁 6 条配方：chem_lithium_hydroxide、chem_ncm_precursor（化学池 · 加热：镍锭×10 + 钴锭×2 + 锰锭×1 + 硫酸 4000 + NaOH 4000 → 前驱体×10 + 氢气 2000；260 刻 · 48 FE/t）、sinter_ncm_cathode（300 刻 · 40,000 FE · 80 SU）、sinter_sic_anode（240 刻 · 32,000 FE · 64 SU）、cell_ncm_4680（Create 搅拌：三元正极×2 + 硅碳负极×2 + 铝箔×1 + 铜板×1 + 玄武岩纤维×1 + 电解液 1000 → 大圆柱电芯×2；360 刻）与 craft_ncm_4680_battery（机械合成 5×5：电芯×8 + 铝锭×6 + 铜板×3 + 控制电路板×1 + 玄武岩纤维×1 + 特种钢锭×2 + 碳-碳复合材料×1 → 三元锂电池×1）。档位 T5：131,072,000 FE · 262,144 / 262,144 FE/t · 满充满放 1:1 无损耗（100%）· 65.54× 容量 / 52.43× 功率 CA。', '磷酸铁锂刀片电池 + 烧结炉 + 有机化工 → NCM811 高镍链 + 硅碳 + 特殊钢 5×5 封装'),
    ('solid_state_storage', '固态电池', 'LATP 陶瓷固态电解质 + 硅碳', 'chem', 6, ['ncm_4680_storage', 'sintering_furnace', 'super_solid_aggregation'], 'unit_operations:solid_state_battery', None, '固态电池（LATP 体系；solid_state_storage，P4 r6，38 卡 / 76,000 FE / 360 s；前置 三元锂电池 + 真空烧结炉 + 超固态物质聚合场；样件 solid_state_battery）。解锁 3 条配方：chem_latp（化学池 · 过热：碳酸锂×2 + 氧化铝×1 + 二氧化钛×2 + 磷酸 1000 → LATP 电解质×2；240 刻 · 64 FE/t）、cell_solid_state（Create 搅拌：LATP×2 + 三元正极×2 + 硅碳×2 + 铝箔×1 + 铜板×1 → 固态电芯×2；400 刻；免注液）与 craft_solid_state_battery（机械合成 5×5：固态电芯×9 + 铝锭×6 + 铜板×3 + 控制电路板×2 + 特种钢锭×2 + 碳-碳复合材料×2 → 固态电池×1）。档位 T6：262,144,000 FE · 524,288 / 524,288 FE/t · 满充满放 1:1 无损耗（100%）· 131.07× 容量 / 104.86× 功率 CA。', '三元锂电池 + 超固态物质聚合场 → LATP 陶瓷固态电解质 + 固态电芯 5×5 封装'),
    ('supercapacitor_storage', '超级电容器', '活性炭 / LiPF₆-DMC · 功率之王', 'chem', 6, ['solid_state_storage', 'lfp_blade_storage', 'super_solid_aggregation', 'li_s_storage'], 'unit_operations:supercapacitor', None, '超级电容器（EDLC 体系；supercapacitor_storage，P4 r6，64 卡 / 150,000 FE / 620 s；前置 固态电池 + 磷酸铁锂刀片电池 + 超固态物质聚合场 + 锂硫电池；样件 supercapacitor）。解锁 3 条配方：chem_activated_carbon（化学池 · 过热：碳-碳×2 + 水蒸气 1500 → 活性炭×2；160 刻 · 64 FE/t）、cell_supercap（Create 搅拌：活性炭×2 + 铝箔×2 + 碳-碳×2 + 铜板×1 + 电解液 1000 → 超容电芯×2；300 刻）与 craft_supercapacitor（机械合成 5×5：超容电芯×10 + 特种钢锭×6 + 铜板×4 + 控制电路板×2 + 碳-碳×1 → 超级电容器×1）。档位 T8：524,288,000 FE · 充 1,048,576 / 放 4,194,304 FE/t（放电 = 4× 充电 = 4× T7 放电）· 满充满放 1:1 无损耗（100%）· 容量 262.14× / 充 209.72× / 放 838.86× CA，功率之王。', '固态电池 + 锂硫电池 + 超固态物质聚合场 → 活性炭双电层 + 特殊钢 5×5 封装（终局高门槛）'),
    ('nimh_storage', '镍氢电池', '储氢合金 / 水基电解液 · 耐过充', 'chem', 3, ['lead_acid_storage'], 'unit_operations:nimh_battery', None, '镍氢电池（NiMH；nimh_storage，P1 r3，6 卡 / 6,000 FE / 55 s；前置 铅酸蓄电池；样件 nimh_battery）。解锁 2 条配方：chem_hydrogen_storage_alloy（化学池 · 加热：镍锭×2 + 锰锭×2 + 铁锭×1 → 储氢合金×4；100 刻 · 24 FE/t）与 mix_nimh_battery（Create 搅拌：镍锭×1 + 储氢合金×3 + 玄武岩纤维×1 + 硼硅玻璃×1 + 水 1000 mB → 镍氢电池×1；100 刻）。档位 T1：8,192,000 FE · 16,384 / 16,384 FE/t · 满充满放 1:1 无损耗（100%）· 4.10× 容量 / 3.28× 功率 CA。', '铅酸蓄电池 + 镍/锰/铁 → 储氢合金 → 早期镍氢电池'),
    ('lco_storage', '钴酸锂电池', 'LiCoO₂ / 18650 蓝钢壳 · 高能量密度', 'chem', 5, ['lfp_blade_storage', 'organic_chemicals'], 'unit_operations:lco_18650_battery', None, '钴酸锂电池（LCO 18650；lco_storage，P3 r5，12 卡 / 18,000 FE / 105 s；前置 磷酸铁锂刀片电池 + 有机化工；样件 lco_18650_battery）。解锁 3 条配方：chem_lco_cathode（化学池 · 加热：碳酸锂×1 + 钴锭×1 + 氧气 1000 → 钴酸锂正极材料×2；120 刻 · 32 FE/t）、cell_lco_18650（Create 搅拌：钴酸锂正极材料×2 + 石墨粉×2 + 铝箔×1 + 铜板×1 + 玄武岩纤维×1 + 电解液 1000 mB → 钴酸锂电芯×2；260 刻）与 craft_lco_18650_battery（机械合成：钴酸锂电芯×4 + 铝锭×2 + 铜板×1 + 控制电路板×1 → 钴酸锂电池×1）。档位 T3：32,768,000 FE · 65,536 / 65,536 FE/t · 满充满放 1:1 无损耗（100%）· 16.38× 容量 / 13.11× 功率 CA。', '磷酸铁锂刀片电池 + 钴/锂 → 钴酸锂 → 18650 钴酸锂电池'),
    ('li_s_storage', '锂硫电池', '硫碳复合正极 + 锂箔负极 · 高能量密度', 'chem', 6, ['solid_state_storage', 'super_solid_aggregation', 'organic_chemicals'], 'unit_operations:li_s_battery', None, '锂硫电池（Li–S；li_s_storage，P4 r6，56 卡 / 120,000 FE / 520 s；前置 固态电池 + 超固态物质聚合场 + 有机化工；样件 li_s_battery）。解锁 4 条配方：chem_sulfur_carbon_cathode（化学池 · 加热：硫粉×2 + 碳-碳×1 → 硫碳复合正极材料×2；160 刻 · 40 FE/t）、chem_lithium_foil（化学池 · 过热：碳酸锂×2 + 氢气 1500 → 锂箔×2；200 刻 · 64 FE/t）、cell_li_s（Create 搅拌：硫碳复合正极材料×3 + 锂箔×3 + 铝箔×2 + 碳-碳×2 + 电解液 1500 → 锂硫电芯×2；480 刻）与 craft_li_s_battery（机械合成 5×5：锂硫电芯×9 + 铝锭×1 + 铜板×2 + 控制电路板×2 + 碳-碳复合材料×3 + 特种钢锭×6 → 锂硫电池×1）。档位 T7：524,288,000 FE · 1,048,576 / 1,048,576 FE/t · 满充满放 1:1 无损耗（100%）· 容量之王（262.14× CA 容量 / 209.72× 功率 CA）。', '固态电池 + 超固态物质聚合场 → 锂硫电芯 5×5 封装（P4 高门槛）'),
    # ── 2026-12-29 氢氧燃料电池发电机组（H₂ + O₂ → 水 + FE；追加在末尾以保持既有协议下标不变 · gas 分支）──
    ('fuel_cell_power', '氢氧燃料电池发电机组', 'H₂ + O₂ → 水 + 电 · 16,384 FE/t', 'gas', 5, ['thermal_power', 'steam_reformer', 'cryo_air_tower', 'electrolysis'], 'unit_operations:graphite_electrode', 'fuel_cell_plant', '氢氧燃料电池发电机组（fuel_cell_plant，7×3×4，P3，非空气 46 / 空气 38）是统一暖瓷满铺底座 + 开放设备的 PEMFC 电站：只吃 unit_operations:hydrogen 与 unit_operations:oxygen（2:1 化学计量）产 FE + 副产水，不烧煤油、无烟囱。电堆原子单元 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE（8 FE/mB H₂）；每刻 u = min(1,024, FE 余量//16, H₂//2, O₂, 水罐余量//2)；满功率 u=1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t（2× 火电 8,192）。罐容 H₂ 32,000 / O₂ 16,000 / 水 32,000 mB；内部只出不进 FE 缓冲 128,000 FE（GeneratorEnergyStorage），FE 经朝外蓝色 FE 口 machine_fe_port 输出（≤16,384 FE/t）；副产水（minecraft:water）经 FLUID_OUT 口只出不进，可回送电解池闭环（电解 500 水 + 6,400 FE → 500 H₂ + 250 O₂，往返效率 62.5%）。双 GAS 口：GAS_H2 (1,0,0) 朝北、GAS_O2 (5,0,0) 朝北，两格都是 machine_gas_port，按端口格号区分 H₂ / O₂，只收对应纯气、只进不出；STRESS 口 (0,0,1) 朝西，256 RPM 满速 = 128 SU（2 RPM = 1 SU，su = clamp(rpm//2,0,128)），应力不足停堆且不占应力；控制器 (3,0,3) 朝南（machine_console_fuel_cell_plant）；FLUID_OUT (0,0,3) 朝南、FE (6,0,3) 朝南。8 态优先级：未成型 UNFORMED → 缺氢 NO_H2 → 缺氧 NO_O2 → 水满 WATER_FULL → FE 满 FE_FULL → 应力不足 NO_STRESS → 运行中 RUNNING → 满功率 FULL；停堆态 u=0（不扣气、不产水、不发电）。15 件 v5s_fcp_* 专属件（stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor）+ 通用件 dz:porcelain×22 / bp / mp / dy；y=0 满铺 28 格暖瓷底座、y=1 12 格、y=2 6 格、不封顶、dg 0 格。中控台 Create 序列装配（起始 钢柜体×1 → 部署 显示屏 / 石墨电极 / 铁板 / 控制电路板 → 压片；1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）；蓝图「氢氧燃料电池发电机组蓝图.nbt」。', '石墨电极 + 控制电路板；H₂ + O₂ 2:1 产水 + 16,384 FE/t（128 SU · 双气口）'),
    ('solar_power', '太阳能光伏电站', '光伏棚 · 峰值 65,536 FE/t · 棚下作物 ×2', 'metal', 6, ['fuel_cell_power', 'crystal_puller', 'tier_10um', 'polisher'], 'unit_operations:silicon_wafer', 'solar_pv_plant', '太阳能光伏电站（solar_pv_plant，9×5×7，P3，非空气 103 / 空气 212）是四角柱水平平顶光伏棚：y=0 四角柱脚 4 格（(0,0,6) 中控台朝南 / (8,0,6) FE 口朝东 / (0,0,0)(8,0,0) 暖瓷地台）、y=1..2 四角 v5s_spv_trestle 8 格、y=3 钢灰承托环 v5k_deck 28 格、y=4 薄板 63 格（56 v5s_spv_panel + 7 v5s_spv_panel_end），棚下开放空气 212 格（y=0 59 / y=1 59 / y=2 59 / y=3 35）。只靠太阳发电、零消耗：t = dayTime % 24000（0 日出 06:00 · 6000 正午 12:00 · 12000 日落 18:00）；0 ≤ t < 12000 时 P(t) = round(65,536 × sin²(π·t / 12000)) FE/t，否则 0；关键点 0 / 32,768（09:00）/ 49,152（10:00）/ 61,146（11:00）/ 65,536（12:00）/ 32,768（15:00）/ 0 / 0；日总 ≈ 393,216,000 FE/日，24h 均摊 16,384 FE/t（= 火电 8,192 的 2×、= 燃料电池 16,384；正午峰值 65,536 = 8× 火电 / 4× 燃料电池）。内部只出不进 FE 缓冲 262,144 FE（GeneratorEnergyStorage），FE 经朝外蓝色 FE 口 machine_fe_port 输出，每刻最多可被抽走 65,536 FE/t（正午满缓冲 4 刻抽空）。5 态优先级：未成型 UNFORMED → 遮挡 OCCLUDED（任一光伏板格正上方同列更高处有非空气方块）→ 夜间 NIGHT → 缓冲满 FE_FULL → 运行中 RUNNING；缓冲满时不注入但面板仍按公式显示 P(t)，正午为运行中并标注「正午峰值」。成型时每 tick 对棚下 212 格开放区每株未成熟作物以 3/4096 概率追加一次 randomTick（生长 ×2，agrivoltaics 农业复合）。整机仅 2 接口：控制器 CONTROLLER (0,0,6) 朝南（machine_console_solar_pv_plant）+ FE (8,0,6) 朝东；无物品 / 流体 / 应力 / 气体口。3 件 v5s_spv_* 专属件（spv_panel / spv_panel_end / spv_trestle）+ 通用件 v5k_deck×28 / v5k_deck_porcelain×2。中控台 Create 序列装配（起始 单晶硅锭×1 → 部署 钢柜体 / 显示屏 / 硅片 / 控制电路板 → 压片；1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）；蓝图「太阳能光伏电站蓝图.nbt」。', '硅片（切片机）+ 控制电路板；光伏棚峰值 65,536 FE/t（24h 均摊 16,384 · 棚下作物 ×2）'),
    # ── 2026-12-31 附魔书 / 旧世界遗产：遗物解析（纯技术节点 · 追加在末尾以保持既有协议下标不变 · metal 分支）──
    ('relic_analysis', '遗物解析', '旧世界遗产 · 残卷装订与取向', 'metal', 3, ['organic_chemicals', 'heat_metallurgy'], 'unit_operations:relic_scroll', None, '解析旧世界遗留的残卷与装订术。解锁仪式残卷的序列装配、装订书的动力合成，以及原版锻造台的战斗 / 工具 / 其他取向配方；Boss 成书与遗迹残卷无需研究即可获得。', '残卷（遗迹 / Boss / 仪式）+ 装订材料 + 取向材料'),
    # ── 2026-12-31 发酵浸取罐（machine=fermenter · chem 分支 · 追加在末尾以保持既有协议下标不变）──
    ('fermenter', '发酵浸取罐', '发酵浸取 · 蛋白与咖啡因', 'chem', 3, ['organic_chemicals', 'bottling_station'], 'unit_operations:wheat_protein', 'fermenter', '发酵浸取罐（5×5×4）用专用发酵罐槽体（3×3 的 fermenter_vat）与加热把原料发酵/浸取成中间体，不需要应力（2 条机器配方：小麦×2 + 水 1000 mB → 小麦蛋白×1，100 刻 · 2400 FE；可可豆×4 + 乙醇×1 → 咖啡因浸膏×1，100 刻 · 3200 FE；均为加热档，FE 充足即加热）。中控台走暖白搪瓷 + 黄铜箍 + 玻璃视窗（琥珀发酵液）。', '小麦 / 可可豆 + 水 / 乙醇（加热搅拌发酵）'),
    # ── 2026-12-31 制剂与营养（纯技术节点 · chem 分支 · 追加在末尾以保持既有协议下标不变）──
    ('formulation_nutrition', '制剂与营养', '药剂 · 营养 · 食品加工', 'chem', 2, ['fermenter', 'bottling_station'], 'unit_operations:ethanol', None, '用化学池、发酵/浸取罐与灌装台制备药剂、营养食品与趣味食品。', '乙醇 / 小麦蛋白 / 咖啡因浸膏 + 玻璃瓶 / 空瓶（化学池 · 发酵浸取罐 · 灌装台）'),
]
