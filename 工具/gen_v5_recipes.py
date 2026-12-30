#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v5_recipes.py —— 新一系 v5 方块家族（v5k_* 35 + v5s_* 256 = 291 件）合成配方生成器。

为 blockstates/ 里全部 v5k_*.json / v5s_*.json 各生成一条：
  src/main/resources/data/unit_operations/recipe/craft_<blockid>.json
    craft_v5k_<pid>[_<fin>].json  /  craft_v5s_<pid>.json

格式与既有 craft_v4_*.json / craft_v4g_*.json 一致：
  · create:mechanical_crafting：type / accept_mirrored=false / category=misc /
      key（按字母排序）/ pattern / result {count,id} / show_notification=false
  · create:compacting：type / heat_requirement=heated / ingredients / results
  · minecraft:crafting_shaped：type / pattern / key / result {id,count}

配方设计
--------
· kit 35：4 件可换饰面件（deck / column / truss / foldroof）各 5 饰面，
  基色 id 不带后缀（deck/column/truss=steel，foldroof=porcelain），
  create:compacting heated、产出 4。饰面加法照 v4：
    steel    = create:zinc_ingot + cast_stone（2026-12-28 E2：普通锌锭，零研究可得；原高纯锌锭要熔铸炉 P2）
    porcelain= borosilicate_glass + boric_acid + gypsum
    olive    = cast_stone + green_dye + basalt_fiber
    brick    = acid_resistant_brick ×2 + cast_stone
    graphite = graphite_powder + refractory_clay + cast_stone
  部件核心照 v4 类比：deck≈plinth（iron_sheet×2）、column≈post（iron_sheet+andesite_alloy）、
  truss≈beam（iron_sheet×2+andesite_alloy）、foldroof≈roof（iron_sheet）。
  15 件固定件照 v4/v4g 同类（vat/tank≈v4_tank、
  hopper、pipe、valve≈mix_valve、gauge≈gauge_panel、pump、motor≈comp_motor、
  rail、carriage≈platter、roller≈conveyor、chuck、coil≈hotplate、electrode≈v4_electrode、
  busbar≈v4_busbar）。
· special 134（既有）+ 终局 92（ENDGAME_SPECIALS，键 = 最终 v5s_ id）：按机分族、按件名/用途给
  3×3 mechanical_crafting（壳体/腔体/炉膛/塔节等体积件走 compacting heated），用料只用
  Create / CreateAddition / 原版 / 本模组既有物品（+ WP-A 终局材料 id 白名单）。
  统一材料字母表见 KEY_ITEMS（终局新增 i=基岩合金锭 / a=人工基岩 / h=硬质相复合粉 /
  w=碳化钨 / e=碳-碳 / g=钴锭 / u=玄武岩纤维）。
  终局各机主题与整机量级：聚合场=e/w/g/X；重组仪=w/e/Q；蒸馏塔=H/L/Q/C/S；熔铸炉=H/R/Q/C/u/T；
  压缩工厂=i/S/C/W（全部配方合计 4 基岩合金锭）；锻造台=i/S/X/H（全部配方合计 6 基岩合金锭）。

安全 / 校验
-----------
  · 幂等 / 确定性：内存构建两次逐字节一致；只写内容变化的文件；写完读回全量校验。
  · 每条配方校验：pattern 矩形、字符与 key 双向覆盖、结果 id == 方块 id、
    所有引用的 unit_operations 物品都有 models/item、外部物品在 jar（若存在）或既有配方里出现。

跑法：python 工具/gen_v5_recipes.py
"""
import json
import os
import re
import sys
import zipfile

sys.dont_write_bytecode = True

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
BLOCKSTATE_DIR = os.path.join(ASSETS, "blockstates")
ITEM_MODEL_DIR = os.path.join(ASSETS, "models", "item")

NS = "unit_operations"
EXPECTED_KIT = 35
# 2026-12-29：电芯装配线（battery_cell_line）设计预览尚未实装，由 v5_textures.EXCLUDE_WORK 排除；
# 2026-12-29 氢氧燃料电池 fuel_cell_plant 15 件 fcp_* 收录：253 专属 + 35 kit = 288
# 2026-12-29 太阳能光伏电站 solar_pv_plant 3 件 spv_* 收录：256 专属 + 35 kit = 291
EXPECTED_SPECIAL = 256
EXPECTED_TOTAL = 291
EXPECTED_ENDGAME_SPECIAL = 92

# WP-A 新建物品（models/item 尚未落地时也允许引用；落地后走正常 uo_models 校验）
ENDGAME_NEW_ITEMS = {
    "tungsten_carbide", "re_grain_refiner", "hard_phase_blend",
    "artificial_bedrock", "nd_laser_rod", "artificial_nether_star",
}

CREATE_JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")
CA_JAR = os.path.join(ROOT, "[机械动力：创想附加] createaddition-1.7.2.jar")


# ═══════════════════════════════════════════════════════════════════════════
# 统一材料字母表（mechanical_crafting / shaped 的 key）
# ═══════════════════════════════════════════════════════════════════════════
KEY_ITEMS = {
    "S": "create:iron_sheet",
    "C": "create:copper_sheet",
    "B": "create:brass_sheet",
    "A": "create:andesite_alloy",
    "W": "createaddition:copper_wire",
    "G": "minecraft:glass",
    "Q": "minecraft:quartz",
    "E": "create:electron_tube",
    "K": "create:shaft",
    "P": "create:precision_mechanism",
    "U": "create:propeller",
    "F": "create:fluid_pipe",
    "N": "minecraft:gold_ingot",
    "T": "unit_operations:cast_stone",
    "R": "unit_operations:refractory_clay",
    "H": "unit_operations:acid_resistant_brick",
    "X": "unit_operations:graphite_electrode",
    "D": "unit_operations:graphite_powder",
    "L": "unit_operations:borosilicate_glass",
    "O": "unit_operations:solder_ingot",
    "V": "unit_operations:gas_valve",
    "J": "unit_operations:gas_pipe",
    "Y": "unit_operations:gas_bottle",
    "Z": "unit_operations:clean_wafer",
    "c": "unit_operations:control_pcb",
    "m": "unit_operations:mask_blank",
    "t": "unit_operations:chromium_target",
    "f": "unit_operations:pellicle",
    # ── 终局材料与奇观（2026-12-28；小写新字母，既有 pattern 均未使用）──
    "i": "unit_operations:bedrock_alloy_ingot",
    "a": "unit_operations:artificial_bedrock",
    "h": "unit_operations:hard_phase_blend",
    "w": "unit_operations:tungsten_carbide",
    "e": "unit_operations:carbon_carbon",
    "g": "unit_operations:cobalt_ingot",
    "u": "unit_operations:basalt_fiber",
}

# 饰面添加剂（照 v4_plinth / v4_shell / v4_roof / v4_cabinet 的饰面差异法）
FIN_ADD = {
    "steel": ["create:zinc_ingot", "unit_operations:cast_stone"],
    "porcelain": ["unit_operations:borosilicate_glass", "unit_operations:boric_acid",
              "unit_operations:gypsum"],
    "olive": ["unit_operations:cast_stone", "minecraft:green_dye",
              "unit_operations:basalt_fiber"],
    "brick": ["unit_operations:acid_resistant_brick",
              "unit_operations:acid_resistant_brick", "unit_operations:cast_stone"],
    "graphite": ["unit_operations:graphite_powder", "unit_operations:refractory_clay",
                 "unit_operations:cast_stone"],
}

# 4 件可换饰面件：pid -> (base_fin, [除 base 外的 4 饰面], 核心用料)
FIN_PARTS = {
    "deck": ("steel", ["porcelain", "olive", "brick", "graphite"],
             # 2026-12-29: +copper_sheet to avoid collision with craft_v4_plinth
             ["create:iron_sheet", "create:iron_sheet", "create:copper_sheet"]),
    "column": ("steel", ["porcelain", "olive", "brick", "graphite"],
               ["create:iron_sheet", "create:andesite_alloy"]),
    "truss": ("steel", ["porcelain", "olive", "brick", "graphite"],
              ["create:iron_sheet", "create:iron_sheet", "create:andesite_alloy"]),
    "foldroof": ("porcelain", ["olive", "steel", "brick", "graphite"],
                 # 2026-12-29: +copper_sheet to avoid collision with craft_v4_roof_brick/graphite
                 ["create:iron_sheet", "create:copper_sheet"]),
}

# 15 件固定 kit：(pattern, keymap, count) mechanical_crafting 或 ("shaped", ...)
FIXED_KIT = {
    "vat": ("mc", ["S S", "SGS", "SSS"], "SG", 4),
    "tank": ("mc", ["SGS", "SSS"], "SG", 4),
    "hopper": ("mc", ["SSS", "S S", " A "], "SA", 2),
    # 2026-12-30 配方冲突修复：原 [" S ","SAS"," S "] 与 Create 的 propeller（#c:plates/iron ×4 + andesite_alloy）逐格全同
    # ⇒ 机械合成器/工作台同一张图同时命中两条不同产物；中心改 create:shaft（K），保留 v5k_pipe id 与 4 件产出。
    "pipe": ("mc", [" S ", "SKS", " S "], "SK", 4),
    "valve": ("mc", [" K ", "SAS", " S "], "KSA", 2),
    "gauge": ("mc", ["SGS", "SCS", " A "], "GSCA", 2),
    "pump": ("mc", [" S ", "SAS", "SCS"], "SAC", 2),
    "motor": ("mc", ["WWW", "SAS", "SCS"], "WSAC", 2),
    "rail": ("shaped", ["SSS", "A A"], "SA", 4),
    "carriage": ("mc", ["S S", "SSS", " A "], "SA", 2),
    "roller": ("mc", ["SKS", "SKS"], "SK", 2),
    "chuck": ("mc", ["SAS", "SAS", "SSS"], "SA", 2),
    "coil": ("mc", ["WWW", "SSS", "WWW"], "WS", 2),
    "electrode": ("mc", [" C ", "GIG", " C "], None, 2),  # 专表：G=graphite_electrode, I=iron
    "busbar": ("mc", ["CCC", " A ", "SSS"], "CAS", 2),
}

# special 134：(pid, 规则)
#   ("mc", pattern, keys, count)  keys 为 KEY_ITEMS 里的字母串
#   ("cp", [item_id, ...], count)  compacting heated
SPECIALS = [
    # ── arc_furnace 电弧炉 ──
    # 2026-12-29 de-dup (was = v5s_vd_base_skirt): cast_stone -> graphite_powder
    ("hearth", ("cp", ["unit_operations:acid_resistant_brick",
                       "unit_operations:acid_resistant_brick",
                       "unit_operations:refractory_clay",
                       "unit_operations:refractory_clay",
                       "unit_operations:graphite_powder",
                       "create:iron_sheet"], 2)),
    ("ebridge", ("mc", ["CCC", "SSS", "SAS"], "CS", 2)),
    ("xfmr", ("mc", ["WXW", "SSS", "SAS"], "WSX", 2)),
    # ── chemistry_pool 化学池 ──
    ("chem_weir", ("mc", ["S S", "SGS", "SAS"], "SGA", 2)),  # 2026-12-29 de-dup (was = v5k_vat)
    ("chem_agiv", ("mc", ["SAS", "SKS", "SGS"], "AKG", 2)),
    ("chem_hood", ("mc", ["SSS", "S S", "SA "], "SA", 2)),  # 2026-12-29 de-dup (was = v5k_hopper)
    # ── clean_station 清洗工位 ──
    ("clean_sg", ("mc", ["E E", "SSS", "SAS"], "ESA", 2)),
    ("clean_jp", ("mc", ["SSS", " A ", "S S"], "SA", 2)),
    ("clean_lj", ("mc", ["SAS", "S S", "SGS"], "SGA", 2)),  # 2026-12-29 de-dup (was = dev_weir/filmcutter/ox_flue)
    # ── crystal_puller 单晶炉 ──
    ("pull_chamber", ("cp", ["create:iron_sheet", "create:iron_sheet",
                             "create:iron_sheet", "create:iron_sheet",
                             "unit_operations:graphite_powder",
                             "unit_operations:refractory_clay",
                             "unit_operations:cast_stone"], 2)),
    ("seed_head", ("mc", ["SWS", "SKS", "SSS"], "WKS", 2)),
    ("crucible_hearth", ("cp", ["unit_operations:graphite_powder",
                                "unit_operations:graphite_powder",
                                "unit_operations:refractory_clay",
                                "unit_operations:refractory_clay",
                                "unit_operations:graphite_electrode",
                                "unit_operations:cast_stone"], 2)),
    # ── develop_station 显影工位 ──
    ("dev_weir", ("mc", ["SAS", "S S", "SWS"], "SWA", 2)),  # 2026-12-29 de-dup
    ("dev_elbow", ("mc", [" A ", "SAS", "S S"], "SA", 2)),
    ("dev_spray", ("mc", ["A A", "SSS", "S S"], "SA", 2)),
    # ── die_attacher 贴片机 ──
    ("attach_head", ("mc", [" S ", "SCS", " B "], "SCB", 2)),
    ("heat_stage", ("mc", ["WWW", "SCS", "SAS"], "WCSA", 2)),
    ("epoxy_gun", ("mc", [" A ", "SGS", " B "], "ASGB", 2)),
    # ── electrolysis_pool 电解池 ──
    ("ep_cell", ("cp", ["create:iron_sheet", "create:iron_sheet",
                        "unit_operations:cast_stone", "unit_operations:cast_stone",
                        "unit_operations:graphite_powder",  # 2026-12-30：电极改石墨粉（P0 壳件不依赖烧结炉）
                        "unit_operations:refractory_clay"], 2)),
    ("ep_hood", ("cp", ["unit_operations:graphite_powder",
                        "unit_operations:graphite_powder",
                        "unit_operations:refractory_clay",
                        "unit_operations:refractory_clay",
                        "unit_operations:cast_stone"], 2)),
    ("ep_rect", ("mc", ["SGS", "SES", "SCS"], "GSEC", 2)),
    # ── etch_station 刻蚀工位 ──
    ("etch_vessel", ("cp", ["unit_operations:graphite_powder",
                            "unit_operations:graphite_powder",
                            "unit_operations:refractory_clay",
                            "unit_operations:refractory_clay",
                            "unit_operations:graphite_electrode",
                            "create:iron_sheet"], 2)),
    ("etch_viewport", ("mc", ["SQS", "SLS", "SSS"], "QSL", 2)),
    ("etch_slitvalve", ("mc", ["S S", "SSS", "SAS"], "SA", 2)),
    ("etch_shower", ("mc", [" S ", "SAS", "SSS"], "SA", 2)),
    # ── furnace_station 氧化炉 ──
    ("ox_door", ("mc", ["SGS", "XXX", "SAS"], "GSXA", 2)),
    ("ox_retort", ("mc", ["SSS", "QLQ", "SSS"], "QLS", 2)),
    ("ox_flue", ("mc", ["SAS", "S S", "SSS"], "SA", 2)),
    # ── inspect_station 检测工位 ──
    ("spec_stage", ("mc", ["S S", "SCS", "SBS"], "CSB", 2)),  # E2/C-03：Z(clean_wafer) → C 铜板
    # (v5s_stage: clean_wafer → copper_sheet)
    ("spec_objective", ("mc", [" S ", "SES", "XGX"], "SEXG", 2)),
    ("spec_boom", ("mc", ["SSS", "DXD", "SSS"], "SDX", 2)),
    # ── magnetic_press 磁压机 ──
    ("mag_coil", ("mc", ["WWW", "XAX", "SSS"], "WXAS", 2)),
    # 2026-12-29 de-dup (was = v4_press_head): one iron_sheet -> brass_sheet
    ("press_ram", ("cp", ["create:iron_sheet", "create:iron_sheet",
                          "create:iron_sheet", "create:brass_sheet",
                          "create:andesite_alloy", "create:andesite_alloy",
                          "create:copper_sheet"], 2)),
    ("die_bed", ("cp", ["create:iron_sheet", "create:iron_sheet",
                        "unit_operations:cast_stone", "unit_operations:cast_stone",
                        "create:copper_sheet", "unit_operations:refractory_clay"], 2)),
    # ── mask_writer 掩模直写机 ──
    ("eb_flange", ("mc", [" S ", "SCS", "SAS"], "SCA", 2)),
    ("eb_column", ("mc", ["SSS", "WCW", "SSS"], "WCS", 2)),
    ("eb_gun", ("mc", ["SES", "SQS", "SAS"], "ESQA", 2)),
    ("eb_stage", ("mc", ["SSS", "SQS", "SCS"], "SQC", 2)),  # E2/C-03：m(mask_blank) → Q 石英
    # ── package_station 封装工位 ──
    ("pkg_crown", ("cp", ["unit_operations:borosilicate_glass",
                          "unit_operations:borosilicate_glass",
                          "create:iron_sheet", "create:iron_sheet",
                          "unit_operations:cast_stone"], 2)),
    ("pkg_ram", ("mc", ["SSS", "S S", "SSS"], "S", 2)),
    ("pkg_mold", ("mc", ["SAS", "WWW", "STS"], "SAWT", 2)),
    ("pkg_pot", ("mc", [" B ", "SCS", "SSS"], "BCS", 2)),
    # ── pellicle_station 贴膜工位 ──
    ("lamhead", ("mc", ["SSS", "fXf", " A "], "fXA", 2)),
    ("maskstage", ("mc", ["SSS", "SQS", "SAS"], "SQA", 2)),  # E2/C-03：m(mask_blank) → Q 石英
    ("filmcutter", ("mc", ["SAS", "S S", "SKS"], "SKA", 2)),  # 2026-12-29 de-dup
    # ── polisher 抛光机 ──
    ("platen_pad", ("mc", ["SXS", "SBS", "SSS"], "XBS", 2)),
    ("carrier_head", ("mc", ["SAS", "SSS", "SAS"], "SA", 2)),
    ("slurry_arm", ("mc", ["SSS", " A ", " S "], "SA", 2)),
    ("swing_arm", ("mc", [" A ", "SKS", "S S"], "AKS", 2)),
    # ── sorting_table 分选台 ──
    ("riffle_deck", ("mc", ["SSS", "SKS", "SAS"], "SAK", 2)),  # 2026-12-29 de-dup
    ("scan_gate", ("mc", ["SES", "SSS", "S S"], "ES", 2)),
    ("ecc_drive", ("mc", ["SSS", "SKS", "SSS"], "KS", 2)),
    ("diverter", ("mc", ["SSS", "SKS", "S S"], "KS", 2)),
    # ── spin_coater 匀胶机 ──
    ("sp_bowl", ("mc", ["S S", "SSS", "SKS"], "SK", 2)),
    ("sp_arm", ("mc", ["SAS", "S S", " S "], "SA", 2)),
    ("sp_pivot", ("mc", [" S ", "SKS", "SSS"], "KS", 2)),
    # ── sputter_station 溅射工位 ──
    ("vac_chamber", ("cp", ["create:iron_sheet", "create:iron_sheet",
                            "create:iron_sheet", "create:iron_sheet",
                            "unit_operations:cast_stone", "minecraft:glass"], 2)),
    ("sight_port", ("mc", ["SSS", "SLS", "SAS"], "SLA", 2)),
    ("magnetron", ("mc", ["SCS", "StS", "SAS"], "CStA", 2)),
    # ── strip_station 去胶工位 ──
    ("asher_drum", ("cp", ["create:iron_sheet", "create:iron_sheet",
                           "unit_operations:borosilicate_glass",
                           "unit_operations:borosilicate_glass",
                           "unit_operations:cast_stone", "create:andesite_alloy"], 2)),
    # ── tester 测试工位 ──
    ("pier_bearing", ("cp", ["create:iron_sheet", "create:iron_sheet",
                             "create:iron_sheet", "unit_operations:cast_stone",
                             "unit_operations:cast_stone"], 2)),
    ("probe_card", ("mc", ["CXC", "cXc", "SSS"], "CXcS", 2)),
    ("test_head", ("mc", ["SSS", "XcE", "SAS"], "XcESA", 1)),
    ("wafer_stage", ("mc", ["SCS", "SKS", "EAS"], "CSKEA", 2)),  # E2/C-03：Z→铜板、c(control_pcb)→E 电子管
    # ── wafer_saw 划片机 ──
    ("sawhead", ("mc", ["SSS", "SKS", " S "], "KS", 2)),
    ("vchuck", ("mc", [" S ", "SQS", "SAS"], "QSA", 2)),
    ("trough", ("mc", ["S S", "S S", "SAS"], "SA", 2)),
    # ── wire_bonder 键合机 ──
    ("wire_bonder_stage", ("mc", ["SSS", "SCS", "SAS"], "CSA", 2)),
    ("wire_bonder_head", ("mc", ["SXS", "cXS", " B "], "XcSB", 1)),
    ("wire_bonder_spool", ("mc", [" S ", "SNS", " S "], "NS", 2)),
    # ── zone_refiner 区熔炉 ──
    ("zone_tube", ("mc", ["SSS", "QLQ", "SAS"], "QLSA", 2)),  # 2026-12-29 de-dup (was = ox_retort)
    ("zone_ring", ("mc", ["WWW", "SGS", " A "], "WGSA", 2)),
    ("zone_door", ("mc", ["SSS", "SQS", "SKS"], "QSK", 2)),  # 2026-12-29 de-dup (was = maskstage)
    # ── ammonia_synthesis_tower 合成塔 ──
    ("conv_exchanger", ("cp", ["create:iron_sheet", "create:iron_sheet",
                               "unit_operations:borosilicate_glass",
                               "unit_operations:borosilicate_glass",
                               "create:copper_sheet",
                               "unit_operations:cast_stone"], 2)),
    # 2026-12-29 de-dup (was = v5s_crucible): last item -> graphite_powder
    ("cat_bed", ("cp", ["create:iron_sheet", "create:iron_sheet",
                        "create:copper_sheet", "create:copper_sheet",
                        "unit_operations:refractory_clay",
                        "unit_operations:graphite_powder"], 2)),
    ("conv_dome", ("mc", ["SSS", "SAS", " S "], "SA", 2)),
    ("circ_compressor", ("mc", ["SCS", "SXS", "SAS"], "CSXA", 2)),
    # ── cryo_air_tower 深冷空分塔 ──
    ("cbd", ("mc", ["LLL", "SLS", "SLS"], "LS", 2)),
    ("cbe", ("mc", ["LLL", "L  ", "L  "], "L", 2)),
    ("fex", ("mc", ["CSC", "CSC", "CSC"], "CS", 2)),
    ("dcl", ("cp", ["create:iron_sheet", "create:iron_sheet",
                    "create:iron_sheet", "create:iron_sheet",
                    "unit_operations:cast_stone", "create:andesite_alloy"], 2)),
    # ── cvd_furnace 化学气相沉积炉 ──
    ("qtube", ("mc", [" S ", "SQS", " S "], "QS", 2)),
    ("injector_cap", ("mc", [" B ", "SJS", " S "], "BJS", 2)),
    ("load_door", ("mc", ["SAS", "SSS", "S S"], "SA", 2)),
    ("exhaust_hood", ("mc", ["SSS", "S S", "SCS"], "SC", 2)),  # 2026-12-29 de-dup (was = ac_intake)
    # ── gas_mixer 混气机 ──
    ("cyl_rack", ("mc", ["SSS", "Y Y", "SSS"], "YS", 2)),
    ("mix_manifold", ("mc", [" B ", "SVS", "SSS"], "BVS", 2)),
    ("mix_buffer", ("mc", ["SCS", "SAS", "SCS"], "CSA", 2)),
    # ── ozone_generator 臭氧发生器 ──
    ("oz_xfmr", ("mc", ["W W", "XCX", "SAS"], "WXCSA", 2)),
    ("oz_tube", ("mc", ["SQS", "CQC", "SQS"], "QCS", 2)),
    ("oz_cool", ("mc", ["SUS", "SSS", "CSC"], "USC", 2)),
    # ── atmosphere_collector 大气收集机 ──
    ("ac_intake", ("mc", ["SSS", "S S", "SAS"], "SA", 2)),
    ("ac_filter", ("mc", ["SLS", "SLS", "SAS"], "SLA", 2)),
    ("ac_fan", ("mc", ["SUS", "SKS", "SAS"], "SUKA", 2)),
    # ── bottling_station 灌装台 ──
    ("bt_fill_head", ("mc", [" B ", "SVS", " A "], "BVSA", 2)),
    ("bt_bottle_nest", ("mc", ["S S", "SVS", "SSS"], "VS", 2)),
    ("bt_gas_manifold", ("mc", ["SVS", "SAS", "SSS"], "VAS", 2)),
    # ── steam_reformer 蒸汽转化炉 ──
    ("rf_tube_bay", ("mc", ["SSS", "SQS", "SQS"], "SQ", 2)),
    ("rf_hearth_bay", ("mc", ["SQS", "SRS", "SSS"], "QRS", 2)),
    ("rf_header", ("mc", [" S ", "SJS", "SAS"], "JSA", 2)),
    ("rf_flue", ("mc", [" S ", "SAS", "SKS"], "SKA", 2)),  # 2026-12-29 de-dup (was = etch_shower)
    # ── 2026-12-28 冶金缺失机器 5 台（19 件；预览/新一系-冶金-20261228）──
    # leaching_vat 选矿浸出槽
    ("lv_feeder", ("mc", ["SAS", "SKS", "STS"], "SAKT", 2)),  # 2026-12-29 de-dup (was = mill_knee)
    ("lv_agit", ("mc", ["SKS", "SAS", "SRS"], "KSAR", 2)),
    ("lv_weir", ("mc", ["S S", "SAS", "STS"], "SAT", 2)),
    # melting_furnace 熔铸炉
    ("crucible", ("cp", ["create:iron_sheet", "create:iron_sheet",
                         "create:copper_sheet", "create:copper_sheet",
                         "unit_operations:refractory_clay",
                         "unit_operations:refractory_clay"], 2)),
    ("launder", ("mc", ["SSS", "CCC", "SSS"], "SC", 2)),
    ("mold_tray", ("mc", ["S S", "STS", "SSS"], "ST", 2)),
    ("power_cab", ("mc", ["SWS", "SES", "SCS"], "WSEC", 2)),
    # roasting_kiln 焙烧回转窑
    ("kiln_shell", ("cp", ["create:iron_sheet", "create:iron_sheet",
                           "create:iron_sheet", "create:iron_sheet",
                           "unit_operations:refractory_clay",
                           "unit_operations:refractory_clay",
                           "unit_operations:cast_stone"], 2)),
    ("riding_ring", ("mc", ["SAS", "S S", "SAS"], "SA", 2)),
    ("feed_hood", ("mc", ["SSS", "S S", "HAS"], "SHA", 2)),
    ("burner_hood", ("mc", ["SSS", "SRS", "HAS"], "SRHA", 2)),
    # sintering_furnace 真空烧结炉
    ("sf_shell", ("cp", ["unit_operations:acid_resistant_brick",
                         "unit_operations:acid_resistant_brick",
                         "unit_operations:acid_resistant_brick",
                         "unit_operations:acid_resistant_brick",
                         "unit_operations:refractory_clay",
                         "unit_operations:cast_stone"], 2)),
    ("sf_door", ("mc", ["SKS", "SAS", "SSS"], "SAK", 2)),
    # 2026-12-29 de-dup (was = v5s_crucible_hearth): last item -> acid_resistant_brick
    ("sf_chamber", ("cp", ["unit_operations:graphite_powder",
                           "unit_operations:graphite_powder",
                           "unit_operations:refractory_clay",
                           "unit_operations:refractory_clay",
                           "unit_operations:graphite_powder",  # 2026-12-30：电极改石墨粉（本炉自产电极，不能自锁）
                           "unit_operations:acid_resistant_brick"], 2)),
    ("sf_tray", ("mc", ["S S", "SKS", "SAS"], "SKA", 2)),  # 2026-12-29 de-dup (was = etch_slitvalve; 避开 sp_bowl)
    # vacuum_arc_furnace 真空电弧炉
    ("vac_shell", ("cp", ["create:iron_sheet", "create:iron_sheet",
                          "create:iron_sheet", "create:iron_sheet",
                          "create:iron_sheet", "unit_operations:cast_stone"], 2)),
    ("cu_crucible", ("cp", ["create:copper_sheet", "create:copper_sheet",
                            "create:copper_sheet", "create:copper_sheet",
                            "create:iron_sheet", "create:iron_sheet"], 2)),
    ("arc_viewport", ("mc", ["SQS", "SLS", "SAS"], "SQLA", 2)),
    ("electrode_head", ("mc", ["SCS", "SXS", "SKS"], "SXCAK", 2)),  # 2026-12-29 de-dup (was = circ_compressor)
    # ── 车床 lathe（2026-12-28 重置 · 5 件）──
    ("lathe_bed", ("cp", ["create:iron_sheet", "create:iron_sheet",
                          "create:iron_sheet", "unit_operations:cast_stone",
                          "unit_operations:cast_stone", "create:andesite_alloy"], 2)),
    ("lathe_headstock", ("mc", ["SSS", "SPS", "SAS"], "SPA", 1)),
    ("lathe_chuck", ("mc", ["SAS", "ACA", "SAS"], "SAC", 1)),
    ("lathe_carriage", ("mc", ["SKS", "SSS", "SAS"], "SKSA", 1)),
    ("lathe_tailstock", ("mc", ["S S", "SSS", " K "], "SK", 1)),
    # ── 卧式铣床 machine_tool（2026-12-28 重置 · 6 件）──
    # 2026-12-29 de-dup (was = v5s_lathe_bed): one cast_stone -> graphite_powder
    ("mill_column", ("cp", ["create:iron_sheet", "create:iron_sheet",
                            "create:iron_sheet", "create:andesite_alloy",
                            "unit_operations:cast_stone", "unit_operations:graphite_powder"], 2)),
    ("mill_table", ("mc", ["SSS", "SAS", "SCS"], "SAC", 2)),  # 2026-12-29 de-dup (was = litho_casing/riffle_deck)
    ("mill_spindle", ("mc", ["SPS", "SSS", "SAK"], "SPA", 1)),
    ("mill_knee", ("mc", ["SAS", "SKS", "SSS"], "SAK", 1)),
    ("mill_overarm", ("mc", ["SSS", " A ", "SSS"], "SA", 2)),
    ("mill_feedbox", ("mc", ["SKS", "SPS", "SSS"], "SKP", 1)),
    # ── 2026-12-28 压滤 filter_press（板框压滤机 · 3 件；预览/新一系-压滤-20261228）──
    # fp_head 固定头板/进料座：瓷白铸板 + 进料法兰（管段）+ 拉杆耳座
    ("fp_head", ("mc", ["SFS", "SAS", "STS"], "SFAT", 2)),
    # fp_pack 板框组/滤板叠片：石墨压缝（石墨粉/铸铁）+ 瓷白滤板（耐酸砖/铁板）
    ("fp_pack", ("mc", ["SHS", "DTD", "SHS"], "SHTD", 2)),
    # fp_ram 压紧板/液压缸：压紧板 + 石墨缸筒 + 端盖法兰
    ("fp_ram", ("cp", ["create:iron_sheet", "create:iron_sheet",
                       "create:iron_sheet", "create:andesite_alloy",
                       "create:copper_sheet", "unit_operations:graphite_powder"], 2)),
    # ── 2026-12-29 火力发电 thermal_power_unit（红砖 1970s 电站 · 12 件；预览/新一系-火力发电-20261229）──
    # tpu_brick_plinth 红砖基座：砖 + 石基 + 压顶
    # 2026-12-29 de-dup (was = v5s_vd_foot): iron_sheet -> copper_sheet
    ("tpu_brick_plinth", ("cp", ["unit_operations:acid_resistant_brick",
                                 "unit_operations:acid_resistant_brick",
                                 "unit_operations:cast_stone",
                                 "unit_operations:cast_stone",
                                 "unit_operations:refractory_clay",
                                 "create:copper_sheet"], 2)),
    # tpu_brick_cornice 红砖檐口：石檐 + 砖牛腿
    ("tpu_brick_cornice", ("mc", ["HTH", "STS", "HHH"], "HT", 2)),
    # tpu_boiler_shell 锅炉壳：铆接砖钢壳 + 检修门
    # 2026-12-29 de-dup：v5k_deck_brick 加铜板后与本条同配料 → 一条铁板改铜板
    ("tpu_boiler_shell", ("cp", ["create:iron_sheet", "create:copper_sheet",
                                 "create:copper_sheet",
                                 "unit_operations:acid_resistant_brick",
                                 "unit_operations:acid_resistant_brick",
                                 "unit_operations:cast_stone"], 2)),
    # tpu_firebox_door 铸铁炉门：铸铁门板 + 炉栅 + 铜把手
    ("tpu_firebox_door", ("mc", ["SSS", "SRS", "SCS"], "SR", 2)),
    # tpu_turbine_hall 汽机间高窗：砖框 + 玻璃
    ("tpu_turbine_hall", ("mc", ["HSH", "SLS", "HSH"], "HSL", 2)),
    # tpu_generator 铜翅片发电机：铜板/铜线/黄铜/铁芯
    ("tpu_generator", ("mc", ["CWC", "SBS", "SCS"], "CWBS", 1)),
    # tpu_chimney 烟囱筒身：砖 + 钢箍
    ("tpu_chimney", ("cp", ["unit_operations:acid_resistant_brick",
                            "unit_operations:acid_resistant_brick",
                            "unit_operations:acid_resistant_brick",
                            "unit_operations:refractory_clay",
                            "unit_operations:refractory_clay",
                            "unit_operations:cast_stone"], 2)),
    # tpu_chimney_cap 烟囱帽：砖冠 + 石唇 + 钢颈
    ("tpu_chimney_cap", ("mc", ["HHH", "SAS", "HTH"], "HSA", 2)),
    # tpu_switchgear 配电柜：钢柜 + 铜线 + 电子管
    ("tpu_switchgear", ("mc", ["SWS", "SES", "SKS"], "WSEK", 1)),  # 2026-12-29 de-dup (was = power_cab)
    # tpu_pipe 涂装母管：镀锌管 + 铜/黄铜法兰
    ("tpu_pipe", ("mc", [" C ", "SAS", " C "], "CSA", 4)),  # 2026-12-29 de-dup (was = v5k_pipe/milling_cutter)
    # tpu_roof 屋面 + 天窗：铁板 + 玻璃
    ("tpu_roof", ("mc", ["SSS", "SLS", "SSS"], "SL", 2)),
    # tpu_roof_plain 瓦楞屋面 + 通风帽
    ("tpu_roof_plain", ("mc", ["SSS", "SAS"], "SA", 2)),
    # ── 2026-12-29 氢氧燃料电池 fuel_cell_plant（15 件专属件 fcp_*；预览/新一系-氢氧燃料电池-20261229）──
    # fcp_stack 燃料电池堆·下：铁板端板 + 铜板集流 + 石墨双极板
    ("fcp_stack", ("cp", ["create:iron_sheet", "create:iron_sheet",
                          "create:copper_sheet", "create:copper_sheet",
                          "unit_operations:graphite_electrode",
                          "unit_operations:graphite_electrode"], 1)),
    # fcp_stack_top 燃料电池堆·上：铁板端板 + 铜板集流 + 石墨极板 + 铜母排
    ("fcp_stack_top", ("mc", ["SCS", "CXC", "SSS"], "SCX", 1)),
    # fcp_humidifier 增湿配气器：气管 + 气瓶 + 流体管
    ("fcp_humidifier", ("mc", ["SJS", "SYS", "SFS"], "SJYF", 1)),
    # fcp_separator 气水分离器：铁板罐体 + 气管 + 阀门
    ("fcp_separator", ("mc", ["SFS", "SVS", "SSS"], "SFV", 1)),
    # fcp_inverter 逆变控制柜：电子管 + 铜线 + 电路板
    ("fcp_inverter", ("mc", ["SES", "SWS", "ScS"], "SEWc", 1)),
    # fcp_h2_tank H₂ 缓冲罐：铁板筒体 + 玻璃观察窗 + 铸铁座
    ("fcp_h2_tank", ("mc", ["SGS", "SGS", "STS"], "SGT", 1)),
    # fcp_o2_tank O₂ 缓冲罐：铁板筒体 + 玻璃观察窗 + 安山合金阀座
    ("fcp_o2_tank", ("mc", ["SGS", "SGS", "SAS"], "SGA", 1)),
    # fcp_cooling_fan 空冷散热风扇：轴 + 螺旋桨 + 铁板罩壳
    ("fcp_cooling_fan", ("mc", ["SKS", "SUS", "SSS"], "SKU", 1)),
    # fcp_tank_cap 储罐顶帽：铁板法兰 + 气阀
    ("fcp_tank_cap", ("mc", [" S ", "SVS", "SSS"], "SV", 1)),
    # fcp_radiator 板式散热器：铁板芯体 + 铜板集管
    ("fcp_radiator", ("mc", ["SCS", "SSS", "SCS"], "SC", 1)),
    # fcp_regulator 调压器：气阀 + 气管 + 铁板阀体
    ("fcp_regulator", ("mc", ["SVS", "SJS", "SSS"], "SVJ", 1)),
    # fcp_exhaust 排气放空筒：铁板筒身 + 气管 + 气阀
    ("fcp_exhaust", ("mc", [" S ", "SJS", "SVS"], "SJV", 1)),
    # fcp_water_tank 副产水储罐：铁板方罐 + 玻璃水位窗 + 流体管
    ("fcp_water_tank", ("mc", ["SGS", "SFS", "SSS"], "SGF", 1)),
    # fcp_dc_box 直流汇流箱：铜线 + 铜板汇流排 + 电路板
    ("fcp_dc_box", ("mc", ["SWS", "SCS", "ScS"], "SWCc", 1)),
    # fcp_compressor 氢气循环压缩机：铁板壳 + 安山合金 + 铜板 + 铜线 + 精密构件
    ("fcp_compressor", ("cp", ["create:iron_sheet", "create:iron_sheet",
                              "create:andesite_alloy", "create:copper_sheet",
                              "createaddition:copper_wire",
                              "create:precision_mechanism"], 1)),
    # ── 2026-12-29 太阳能光伏电站 solar_pv_plant（3 件专属件 spv_*；预览/新一系-太阳能光伏电站-20261229）──
    # spv_panel 光伏板·标准段：铁/铝框 + 玻璃 + 硅片 + 铜汇流排 + 石英
    ("spv_panel", ("mc", ["SSS", "GZG", "SCQ"], "SGZCQ", 2)),
    # spv_panel_end 光伏板·汇流端：标准段再加铜汇流排与铜缆端子
    ("spv_panel_end", ("mc", ["SCS", "GZG", "ZCQ"], "SGZCQ", 2)),
    # spv_trestle 高架支架：钢立柱 + 底法兰 + 安山合金斜撑 + 铸铁柱脚
    ("spv_trestle", ("mc", ["S S", " A ", "STS"], "SAT", 4)),
]

# ═══════════════════════════════════════════════════════════════════════════
# 终局奇观 92 件（2026-12-28）：键 = 最终 v5s_ id（29 件已有 v5s_ 前缀的勿再拼）
#   ("mc", pattern, "", count)  create:mechanical_crafting（pattern 字母自动查 KEY_ITEMS）
#   ("cp", [item_id, ...], count)  create:compacting heated
# ═══════════════════════════════════════════════════════════════════════════
ENDGAME_SPECIALS = {
    # ── aggregation_field 超固态物质聚合场 · 14 件（主题：碳-碳 e / 碳化钨 w / 钴锭 g / 石墨电极 X）──
    "v5s_as_chamber": ("cp", ["unit_operations:tungsten_carbide",
                              "unit_operations:tungsten_carbide",
                              "unit_operations:carbon_carbon",
                              "unit_operations:carbon_carbon",
                              "unit_operations:graphite_electrode",
                              "create:iron_sheet"], 2),
    "v5s_as_hotface": ("mc", ["SXS", "SwS", "SgS"], "", 2),
    "v5s_as_anvil": ("mc", ["www", "wSw", "SgS"], "", 1),
    "v5s_as_ram": ("mc", ["SwS", "wew", "SXS"], "", 2),
    "v5s_as_crown": ("cp", ["unit_operations:tungsten_carbide",
                            "unit_operations:tungsten_carbide",
                            "unit_operations:carbon_carbon",
                            "unit_operations:carbon_carbon",
                            "unit_operations:cobalt_ingot",
                            "create:iron_sheet"], 2),
    "v5s_as_coil": ("mc", ["XwX", "eee", "XwX"], "", 2),
    "v5s_as_emitter": ("mc", [" S ", "SwS", "XeX"], "", 2),
    "v5s_as_capbank": ("mc", ["XeX", "wSw", "XeX"], "", 2),
    "v5s_as_actuator": ("cp", ["unit_operations:tungsten_carbide",
                               "unit_operations:tungsten_carbide",
                               "unit_operations:graphite_electrode",
                               "unit_operations:graphite_electrode",
                               "unit_operations:cobalt_ingot",
                               "create:iron_sheet"], 2),
    "v5s_as_feed_lock": ("mc", ["S S", "SwS", "SXS"], "", 2),
    "v5s_as_quench_tray": ("cp", ["create:iron_sheet", "create:iron_sheet",
                                  "unit_operations:tungsten_carbide",
                                  "unit_operations:tungsten_carbide",
                                  "unit_operations:cobalt_ingot",
                                  "unit_operations:carbon_carbon"], 2),
    "v5s_as_plinth": ("cp", ["unit_operations:carbon_carbon",
                             "unit_operations:carbon_carbon",
                             "unit_operations:tungsten_carbide",
                             "unit_operations:graphite_electrode",
                             "create:iron_sheet", "create:iron_sheet"], 2),
    "v5s_as_foot": ("cp", ["unit_operations:carbon_carbon",
                           "unit_operations:tungsten_carbide",
                           "unit_operations:tungsten_carbide",
                           "unit_operations:graphite_electrode",
                           "unit_operations:cobalt_ingot",
                           "unit_operations:cobalt_ingot"], 2),
    "v5s_as_fieldring": ("mc", ["SXS", "wXw", "SXS"], "", 2),

    # ── molecular_reassembler 分子重组仪 · 15 件（主题：碳化钨 w / 碳-碳 e / 石英 Q）──
    "v5s_mr_resonance_chamber": ("cp", ["unit_operations:tungsten_carbide",
                                        "unit_operations:tungsten_carbide",
                                        "unit_operations:carbon_carbon",
                                        "unit_operations:carbon_carbon",
                                        "minecraft:quartz",
                                        "create:iron_sheet"], 2),
    "v5s_mr_service_hatch": ("mc", ["SwS", "SeS", "SQS"], "", 2),
    "v5s_mr_cradle": ("mc", ["wew", "eQe", "SwS"], "", 2),
    "v5s_mr_field_ring": ("mc", ["SeS", "wQw", "SeS"], "", 2),
    "v5s_mr_field_coil": ("mc", ["wew", "eQe", "wew"], "", 2),
    "v5s_mr_field_crown": ("mc", [" Q ", "QwQ", "SeS"], "", 2),
    "v5s_mr_laser_head": ("mc", ["SQS", "wQw", "SBS"], "", 2),
    "v5s_mr_focuser": ("mc", ["SwS", "wLw", "SwS"], "", 1),
    "v5s_mr_gas_manifold": ("mc", ["SJS", "wQw", "SJS"], "", 2),
    "v5s_mr_capacitor": ("mc", ["eQe", "wSw", "eQe"], "", 2),
    "v5s_mr_sample_lock": ("mc", ["S S", "SQS", "SwS"], "", 2),
    "v5s_mr_heat_sink": ("cp", ["unit_operations:tungsten_carbide",
                                "unit_operations:tungsten_carbide",
                                "unit_operations:carbon_carbon",
                                "create:copper_sheet",
                                "minecraft:quartz", "create:iron_sheet"], 2),  # 2026-12-30 de-dup (was ≡ resonance_chamber)
    "v5s_mr_field_tuner": ("mc", ["SwS", "wQw", "SES"], "", 1),
    "v5s_mr_plinth": ("cp", ["unit_operations:tungsten_carbide",
                             "unit_operations:carbon_carbon",
                             "unit_operations:carbon_carbon",
                             "minecraft:quartz", "minecraft:quartz",
                             "create:iron_sheet"], 2),
    "v5s_mr_foot": ("cp", ["unit_operations:carbon_carbon",
                           "minecraft:quartz", "minecraft:quartz",
                           "create:iron_sheet", "create:iron_sheet",
                           "unit_operations:borosilicate_glass"], 2),

    # ── void_distillation_tower 虚空蒸馏塔 · 16 件（主题：砖 H / 玻璃 L / 石英 Q / 钢 S / 铜 C）──
    "v5s_vd_plinth": ("cp", ["unit_operations:acid_resistant_brick",
                             "unit_operations:acid_resistant_brick",
                             "unit_operations:refractory_clay",
                             "create:iron_sheet", "create:iron_sheet",
                             "unit_operations:cast_stone"], 2),
    "v5s_vd_foot": ("cp", ["unit_operations:acid_resistant_brick",
                           "unit_operations:acid_resistant_brick",
                           "unit_operations:refractory_clay",
                           "create:iron_sheet",
                           "unit_operations:cast_stone",
                           "unit_operations:cast_stone"], 2),
    "v5s_vd_base_skirt": ("cp", ["unit_operations:acid_resistant_brick",
                                 "unit_operations:acid_resistant_brick",
                                 "unit_operations:refractory_clay",
                                 "unit_operations:refractory_clay",
                                 "create:iron_sheet",
                                 "unit_operations:cast_stone"], 2),
    "v5s_vd_reboiler": ("mc", ["SQS", "QLQ", "SCS"], "", 2),
    "v5s_vd_tray_column": ("cp", ["create:iron_sheet", "create:iron_sheet",
                                  "unit_operations:borosilicate_glass",
                                  "unit_operations:borosilicate_glass",
                                  "minecraft:quartz",
                                  "unit_operations:refractory_clay"], 2),
    "v5s_vd_manway_section": ("mc", ["SQS", "QLQ", "SQS"], "", 2),
    "v5s_vd_feed_preheater": ("mc", ["SCS", "SQS", "SLS"], "", 2),
    "v5s_vd_condenser": ("mc", ["SCS", "QLQ", "SCS"], "", 2),
    "v5s_vd_reflux": ("mc", ["S S", "SQS", "SLS"], "", 2),
    "v5s_vd_reflux_drum": ("cp", ["create:iron_sheet", "create:iron_sheet",
                                  "unit_operations:borosilicate_glass",
                                  "unit_operations:borosilicate_glass",
                                  "minecraft:quartz",
                                  "create:copper_sheet"], 2),
    "v5s_vd_top_hood": ("mc", ["SLS", "SQS", "SRS"], "", 2),
    "v5s_vd_vent": ("cp", ["create:iron_sheet", "create:iron_sheet",
                           "unit_operations:borosilicate_glass",
                           "minecraft:quartz", "create:copper_sheet"], 2),
    "v5s_vd_ladder": ("mc", ["S S", "SKS", "S S"], "", 2),
    "v5s_vd_platform": ("mc", ["SSS", "SCS", "S S"], "", 2),
    "v5s_vd_feed_riser": ("mc", ["S S", "SQS", "S S"], "", 2),
    "v5s_vd_feed_elbow": ("mc", [" S ", "SCS", " S "], "", 2),

    # ── bedrock_foundry 基岩合金熔铸炉 · 16 件（主题：砖 H / 石英 Q / 玄武岩 u / 铜板 C / 钢 S）──
    "v5s_bf_heater": ("mc", ["SHS", "HRH", "SuS"], "", 2),
    "v5s_bf_melt_hearth": ("cp", ["unit_operations:acid_resistant_brick",
                                  "unit_operations:acid_resistant_brick",
                                  "unit_operations:refractory_clay",
                                  "unit_operations:refractory_clay",
                                  "unit_operations:basalt_fiber",
                                  "unit_operations:cast_stone"], 2),
    "v5s_bf_tap_hole": ("mc", ["SHS", "HCH", "SHS"], "", 2),
    "v5s_bf_flue_stack": ("mc", ["H H", "HRH", "H H"], "", 2),
    "v5s_bf_flue_crown": ("mc", ["SHS", "H H", "SHS"], "", 2),
    "v5s_bf_infusion_chamber": ("cp", ["unit_operations:acid_resistant_brick",
                                       "unit_operations:acid_resistant_brick",
                                       "minecraft:quartz", "minecraft:quartz",
                                       "create:copper_sheet",
                                       "unit_operations:basalt_fiber"], 2),
    "v5s_bf_infusion_hatch": ("mc", ["SHS", "HQH", "SCS"], "", 2),
    "v5s_bf_vacuum_lock": ("mc", ["S S", "SQS", "SCS"], "", 2),
    "v5s_bf_launder": ("mc", ["SSS", "CuC", "SSS"], "", 2),
    "v5s_bf_pour_spout": ("mc", [" S ", "SCS", "SQS"], "", 2),
    "v5s_bf_mold_tray": ("mc", ["S S", "STS", "SCS"], "", 2),
    "v5s_bf_pour_mold": ("mc", ["STS", "TQT", "STS"], "", 2),
    "v5s_bf_runout_table": ("mc", ["SSS", "TCT", "SSS"], "", 2),
    "v5s_bf_distillate_tank": ("mc", ["SCS", "SQS", "S S"], "", 2),
    "v5s_bf_plinth": ("cp", ["unit_operations:acid_resistant_brick",
                             "unit_operations:acid_resistant_brick",
                             "unit_operations:refractory_clay",
                             "unit_operations:cast_stone",
                             "unit_operations:cast_stone",
                             "unit_operations:basalt_fiber"], 2),  # 2026-12-30 de-dup (was ≡ melt_hearth)
    "v5s_bf_foot": ("cp", ["unit_operations:acid_resistant_brick",
                           "unit_operations:refractory_clay",
                           "unit_operations:refractory_clay",
                           "unit_operations:cast_stone",
                           "create:iron_sheet", "create:iron_sheet"], 2),

    # ── spatial_compressor 空间压缩工厂 · 15 件（主题：基岩合金锭 i / 铁板 S / 铜板 C / 铜线 W）──
    #    全部配方合计 4 基岩合金锭（compression_chamber / cap / plinth / foot 各 1）
    "v5s_sc_compression_chamber": ("cp", ["unit_operations:bedrock_alloy_ingot",
                                          "create:iron_sheet", "create:iron_sheet",
                                          "create:copper_sheet", "create:copper_sheet",
                                          "createaddition:copper_wire"], 2),
    "v5s_sc_hatch": ("mc", ["SSS", "SWS", "S S"], "", 2),  # 2026-12-30 de-dup (was ≡ vd_platform)
    "v5s_sc_sink": ("mc", ["CWC", "SSS", "C C"], "", 2),
    "v5s_sc_fold_ring": ("mc", ["SCS", "S S", "SCS"], "", 2),
    "v5s_sc_fold_corner": ("mc", ["C C", "SSS", "C C"], "", 2),
    "v5s_sc_pylon": ("mc", ["S S", "SWS", "S S"], "", 2),
    "v5s_sc_cap": ("mc", ["SiS", "SCS", "SSS"], "", 2),
    "v5s_sc_ram": ("cp", ["create:iron_sheet", "create:iron_sheet",
                          "create:copper_sheet", "create:copper_sheet",
                          "createaddition:copper_wire",
                          "createaddition:copper_wire"], 2),
    "v5s_sc_crown": ("mc", ["SWS", "SCS", "SWS"], "", 2),
    "v5s_sc_field_bank": ("mc", ["CWC", "WSW", "CWC"], "", 2),
    "v5s_sc_conduit": ("mc", ["SCS", "C C", "SCS"], "", 2),
    "v5s_sc_cargo_dock": ("cp", ["create:iron_sheet", "create:iron_sheet",
                                 "create:copper_sheet",
                                 "createaddition:copper_wire",
                                 "create:andesite_alloy",
                                 "create:andesite_alloy"], 2),
    "v5s_sc_injector": ("mc", [" S ", "SCS", " W "], "", 2),
    "v5s_sc_plinth": ("cp", ["unit_operations:bedrock_alloy_ingot",
                             "create:iron_sheet", "create:iron_sheet",
                             "create:copper_sheet", "create:andesite_alloy",
                             "createaddition:copper_wire"], 2),  # 2026-12-30 de-dup (was ≡ compression_chamber)
    "v5s_sc_foot": ("cp", ["unit_operations:bedrock_alloy_ingot",
                           "create:iron_sheet", "create:copper_sheet",
                           "createaddition:copper_wire"], 2),

    # ── bedrock_forge 基岩合金锻造台 · 16 件（主题：基岩合金锭 i / 铁板 S / 石墨电极 X / 砖 H / 铜 C）──
    #    全部配方合计 6 基岩合金锭（hearth / bellows / plinth / anvil / hammer / dais 各 1）
    "v5s_bfg_hearth": ("cp", ["unit_operations:bedrock_alloy_ingot",
                              "create:iron_sheet", "create:iron_sheet",
                              "unit_operations:graphite_electrode",
                              "unit_operations:acid_resistant_brick",
                              "unit_operations:acid_resistant_brick"], 2),
    "v5s_bfg_mouth": ("mc", ["SXS", "SHS", "S S"], "", 2),
    "v5s_bfg_hood": ("mc", ["SSS", "S S", "SXS"], "", 2),
    "v5s_bfg_chimney": ("mc", ["SSS", "SXS", "SSS"], "", 2),
    "v5s_bfg_bellows": ("cp", ["unit_operations:bedrock_alloy_ingot",
                               "create:iron_sheet", "create:iron_sheet",
                               "create:copper_sheet",
                               "unit_operations:acid_resistant_brick",
                               "unit_operations:acid_resistant_brick"], 2),
    "v5s_bfg_plinth": ("mc", ["SiS", "SXS", "SSS"], "", 2),
    "v5s_bfg_anvil": ("cp", ["unit_operations:bedrock_alloy_ingot",
                             "create:iron_sheet", "create:iron_sheet",
                             "unit_operations:graphite_electrode",
                             "unit_operations:acid_resistant_brick",
                             "create:copper_sheet"], 1),  # 2026-12-30 de-dup (was ≡ hearth)
    "v5s_bfg_frame": ("mc", ["SXS", "S S", "SXS"], "", 2),
    "v5s_bfg_beam": ("mc", ["SXS", "SSS", "SXS"], "", 2),
    "v5s_bfg_hammer": ("mc", ["XiX", "SXS", "SSS"], "", 1),
    "v5s_bfg_stock": ("mc", ["S S", "SXS", "S S"], "", 2),
    "v5s_bfg_rack": ("mc", ["SSS", "X X", "SSS"], "", 2),
    "v5s_bfg_quench": ("mc", ["SCS", "S S", "SSS"], "", 2),
    "v5s_bfg_armor": ("mc", ["SSS", "SXS", "S S"], "", 2),
    "v5s_bfg_dais": ("cp", ["unit_operations:bedrock_alloy_ingot",
                            "create:iron_sheet", "create:iron_sheet",
                            "unit_operations:acid_resistant_brick",
                            "unit_operations:acid_resistant_brick",
                            "create:andesite_alloy"], 2),  # 2026-12-30 de-dup (was ≡ bellows)
    "v5s_bfg_foot": ("cp", ["create:iron_sheet", "create:iron_sheet",
                            "create:iron_sheet",
                            "unit_operations:graphite_electrode",
                            "unit_operations:acid_resistant_brick",
                            "create:copper_sheet"], 2),
}



# ═══════════════════════════════════════════════════════════════════════════
# 目录（从 blockstates 实际落盘的真值读）
# ═══════════════════════════════════════════════════════════════════════════
def load_catalog():
    kit, special = [], []
    for name in sorted(os.listdir(BLOCKSTATE_DIR)):
        if not name.endswith(".json"):
            continue
        bid = name[:-5]
        if bid.startswith("v5k_"):
            kit.append(bid)
        elif bid.startswith("v5s_"):
            special.append(bid)
    return kit, special


# ═══════════════════════════════════════════════════════════════════════════
# JSON 构建
# ═══════════════════════════════════════════════════════════════════════════
def _ref(item_id):
    if item_id.startswith("#"):
        return {"tag": item_id[1:]}
    return {"item": item_id}


def build_mc(pattern, keymap, count, out_id):
    key_sorted = {k: _ref(keymap[k]) for k in sorted(keymap)}
    return {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": key_sorted,
        "pattern": list(pattern),
        "result": {"count": int(count), "id": out_id},
        "show_notification": False,
    }


def build_shaped(pattern, keymap, count, out_id):
    key_in_order = {k: _ref(keymap[k]) for k in sorted(keymap)}
    return {
        "type": "minecraft:crafting_shaped",
        "pattern": list(pattern),
        "key": key_in_order,
        "result": {"id": out_id, "count": int(count)},
    }


def build_cp(items, count, out_id):
    return {
        "type": "create:compacting",
        "heat_requirement": "heated",
        "ingredients": [{"item": it} for it in items],
        "results": [{"id": out_id, "count": int(count)}],
    }


def dump_json(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def _keys_from(keymap, letters):
    return {k: KEY_ITEMS[k] for k in letters}


def pattern_keymap(pattern):
    """pattern 里出现的每个非空字符 → KEY_ITEMS 对应物品（自动取用到的字母）。"""
    letters = sorted(set("".join(pattern)) - {" ", "."})
    missing = [ch for ch in letters if ch not in KEY_ITEMS]
    if missing:
        raise AssertionError("pattern 含未登记材料字母 %r: %r" % (missing, pattern))
    return {ch: KEY_ITEMS[ch] for ch in letters}


def build_all():
    kit_ids, special_ids = load_catalog()
    assert len(kit_ids) == EXPECTED_KIT, "v5k 方块数 %d != %d" % (len(kit_ids), EXPECTED_KIT)
    assert len(special_ids) == EXPECTED_SPECIAL, "v5s 方块数 %d != %d" % (len(special_ids), EXPECTED_SPECIAL)

    out = {}  # bid -> doc

    # ── kit：可换饰面 20 ──
    for pid, (base_fin, other_fins, core) in FIN_PARTS.items():
        for fin in [base_fin] + other_fins:
            bid = "v5k_%s" % pid if fin == base_fin else "v5k_%s_%s" % (pid, fin)
            items = list(core) + list(FIN_ADD[fin])
            out[bid] = build_cp(items, 4, "%s:%s" % (NS, bid))

    # ── kit：固定件 15 ──
    for pid, (typ, pattern, _letters, count) in FIXED_KIT.items():
        bid = "v5k_%s" % pid
        oid = "%s:%s" % (NS, bid)
        if pid == "electrode":
            # 2026-12-30 配方审计：石墨电极只留真空烧结炉路线后，P0 壳件改吃石墨粉
            # （石墨片岩粉碎即得），避免电弧炉/电解池外壳反过来依赖石墨电极。
            keymap = {"G": "unit_operations:graphite_powder",
                      "I": "create:iron_sheet",
                      "C": "create:copper_sheet"}
            out[bid] = build_mc(pattern, keymap, count, oid)
        else:
            keymap = pattern_keymap(pattern)
            if typ == "mc":
                out[bid] = build_mc(pattern, keymap, count, oid)
            elif typ == "shaped":
                out[bid] = build_shaped(pattern, keymap, count, oid)
            else:
                raise AssertionError("未知 kit 规则: %r" % (typ,))

    # ── special 101 ──
    for pid, rule in SPECIALS:
        bid = "v5s_%s" % pid
        oid = "%s:%s" % (NS, bid)
        if rule[0] == "mc":
            _, pattern, _letters, count = rule
            out[bid] = build_mc(pattern, pattern_keymap(pattern), count, oid)
        elif rule[0] == "cp":
            _, items, count = rule
            out[bid] = build_cp(items, count, oid)
        else:
            raise AssertionError("未知 special 规则: %r" % (rule,))

    assert len(SPECIALS) == EXPECTED_SPECIAL - EXPECTED_ENDGAME_SPECIAL, len(SPECIALS)

    # ── 终局奇观 92 件（final bid 直接作键）──
    for bid, rule in ENDGAME_SPECIALS.items():
        oid = "%s:%s" % (NS, bid)
        if rule[0] == "mc":
            _, pattern, _letters, count = rule
            out[bid] = build_mc(pattern, pattern_keymap(pattern), count, oid)
        elif rule[0] == "cp":
            _, items, count = rule
            out[bid] = build_cp(items, count, oid)
        else:
            raise AssertionError("未知 endgame special 规则: %r" % (rule,))
    assert len(ENDGAME_SPECIALS) == EXPECTED_ENDGAME_SPECIAL, len(ENDGAME_SPECIALS)
    assert len(out) == EXPECTED_TOTAL, len(out)
    want = set(kit_ids) | set(special_ids)
    if set(out) != want:
        missing = sorted(want - set(out))
        extra = sorted(set(out) - want)
        raise AssertionError("覆盖不一致：缺 %r，多 %r" % (missing, extra))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# 校验
# ═══════════════════════════════════════════════════════════════════════════
def collect_item_refs(doc):
    refs = []

    def walk(node, in_result=False):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "item" and isinstance(v, str):
                    refs.append((v, in_result))
                elif k == "id" and isinstance(v, str) and "amount" not in node:
                    refs.append((v, in_result))
                elif k == "tag" and isinstance(v, str):
                    refs.append(("#" + v, in_result))
                else:
                    walk(v, in_result or k in ("result", "results"))
        elif isinstance(node, list):
            for v in node:
                walk(v, in_result)

    walk(doc, False)
    return refs


def _jar_item_names(path, ns):
    names = set()
    if not os.path.exists(path):
        return None
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            m = re.match(r"assets/%s/models/item/([a-z0-9_]+)\.json$" % ns, n)
            if m:
                names.add(m.group(1))
            m = re.match(r"assets/%s/blockstates/([a-z0-9_]+)\.json$" % ns, n)
            if m:
                names.add(m.group(1))
    return names


def existing_recipe_external_ids():
    """既有非 v5 配方里引用过的外部 id（jar 缺失时的兜底集合）。"""
    ids = set()
    for name in os.listdir(RECIPE_DIR):
        if not name.endswith(".json") or name.startswith("craft_v5"):
            continue
        try:
            with open(os.path.join(RECIPE_DIR, name), encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError):
            continue
        for ref, _res in collect_item_refs(doc):
            if ":" in ref and not ref.startswith(NS + ":"):
                ids.add(ref)
    return ids


def validate_doc(bid, doc, uo_models, ext_jars, ext_fallback):
    errs = []
    oid = "%s:%s" % (NS, bid)
    typ = doc.get("type")
    if typ not in ("create:mechanical_crafting", "create:compacting",
                   "minecraft:crafting_shaped"):
        errs.append("非法 type %r" % (typ,))

    if typ == "create:mechanical_crafting":
        res = doc.get("result", {})
        if res.get("id") != oid:
            errs.append("result.id %r != %s" % (res.get("id"), oid))
        if not isinstance(res.get("count"), int) or res["count"] < 1:
            errs.append("result.count 非法: %r" % (res.get("count"),))
        if doc.get("category") != "misc" or doc.get("show_notification") is not False:
            errs.append("category/show_notification 不合 v4g 口径")
        if doc.get("accept_mirrored") is not False:
            errs.append("accept_mirrored 应为 false")
    elif typ == "minecraft:crafting_shaped":
        res = doc.get("result", {})
        if res.get("id") != oid:
            errs.append("result.id %r != %s" % (res.get("id"), oid))
        if not isinstance(res.get("count"), int) or res["count"] < 1:
            errs.append("result.count 非法: %r" % (res.get("count"),))
    elif typ == "create:compacting":
        if doc.get("heat_requirement") != "heated":
            errs.append("compacting 需 heat_requirement=heated")
        rs = doc.get("results", [])
        if len(rs) != 1 or rs[0].get("id") != oid:
            errs.append("results 必须恰为 [%s]" % oid)
        for ing in doc.get("ingredients", []):
            if set(ing.keys()) != {"item"}:
                errs.append("compacting 配料必须只有 item: %r" % (ing,))
        if len(doc.get("ingredients", [])) < 3:
            errs.append("compacting 配料过少")

    if typ in ("create:mechanical_crafting", "minecraft:crafting_shaped"):
        pattern, key = doc.get("pattern"), doc.get("key")
        if not pattern or not key:
            errs.append("缺 pattern/key")
        else:
            widths = {len(r) for r in pattern}
            if len(widths) != 1:
                errs.append("pattern 非矩形: %r" % (pattern,))
            if len(pattern) > 9 or max(widths) > 9:
                errs.append("pattern 超过 9×9")
            used = set()
            for row in pattern:
                for ch in row:
                    if ch in " .":
                        continue
                    used.add(ch)
                    if ch not in key:
                        errs.append("pattern 字符 %r 不在 key" % (ch,))
            for ch in key:
                if ch not in used:
                    errs.append("key 字符 %r 未在 pattern 出现" % (ch,))
            for ch, ref in key.items():
                if set(ref.keys()) - {"item", "tag"} or not (set(ref) & {"item", "tag"}):
                    errs.append("key %r 引用非法: %r" % (ch, ref))
            if type(doc.get("result")) is not dict:
                errs.append("缺单数 result")

    # 物品引用存在性
    for ref, _in_res in collect_item_refs(doc):
        if ref.startswith("#"):
            errs.append("未使用 tag 引用（禁止）: %s" % ref)
            continue
        if ":" not in ref:
            errs.append("非法物品 id: %s" % ref)
            continue
        ns, short = ref.split(":", 1)
        if ns == NS:
            if short not in uo_models and short not in ENDGAME_NEW_ITEMS:
                errs.append("unit_operations:%s 无 models/item" % short)
            continue
        jar = ext_jars.get(ns)
        if jar is not None:
            if short not in jar:
                errs.append("外部物品 %s 不在 %s jar 资源中" % (ref, ns))
        elif ref not in ext_fallback:
            errs.append("外部物品 %s 既无 jar 也不在既有配方中" % ref)
    return errs


def verify_docs(docs):
    """全量校验；返回错误字符串列表。"""
    uo_models = {n[:-5] for n in os.listdir(ITEM_MODEL_DIR) if n.endswith(".json")}
    jars = {
        "create": _jar_item_names(CREATE_JAR, "create"),
        "createaddition": _jar_item_names(CA_JAR, "createaddition"),
    }
    vanilla = None
    import glob
    vj = glob.glob(os.path.join(ROOT, "libraries", "net", "minecraft", "client",
                                "*", "*extra.jar"))
    if vj:
        vanilla = _jar_item_names(vj[0], "minecraft")
    jars["minecraft"] = vanilla
    fallback = existing_recipe_external_ids()

    errs = []
    for bid in sorted(docs):
        for e in validate_doc(bid, docs[bid], uo_models, jars, fallback):
            errs.append("%s: %s" % (bid, e))
    return errs, jars


def main():
    docs = build_all()
    text1 = {bid: dump_json(doc) for bid, doc in docs.items()}
    # 确定性：重建一次逐字节一致
    docs2 = build_all()
    text2 = {bid: dump_json(doc) for bid, doc in docs2.items()}
    assert text1 == text2, "两次构建不一致（非确定性）"

    errs, jars = verify_docs(docs)
    if errs:
        print("校验失败 %d 条：" % len(errs))
        for e in errs:
            print("  - " + e)
        return 1

    # 清理检查：recipe 目录里不应有目录外的 craft_v5* 残留
    target = {"craft_%s.json" % bid for bid in docs}
    stale = []
    for name in sorted(os.listdir(RECIPE_DIR)):
        if name.startswith("craft_v5") and name not in target:
            stale.append(name)
    if stale:
        print("发现目录外 craft_v5* 残留（不自动删除，请人工确认）: %r" % stale)
        return 1

    written = 0
    unchanged = 0
    for bid in sorted(docs):
        name = "craft_%s.json" % bid
        path = os.path.join(RECIPE_DIR, name)
        text = text1[bid]
        old = None
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8", newline="") as fh:
                old = fh.read()
        if old == text:
            unchanged += 1
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        written += 1

    # 读回全量校验
    for bid in sorted(docs):
        path = os.path.join(RECIPE_DIR, "craft_%s.json" % bid)
        with open(path, "r", encoding="utf-8", newline="") as fh:
            got = fh.read()
        if got != text1[bid]:
            print("读回不一致: %s" % bid)
            return 1
        if json.loads(got) != docs[bid]:
            print("读回 JSON 语义不一致: %s" % bid)
            return 1
        if "\r" in got or not got.endswith("\n"):
            print("换行/末尾格式不对: %s" % bid)
            return 1

    by_type = {}
    for bid, doc in docs.items():
        by_type[doc["type"]] = by_type.get(doc["type"], 0) + 1
    print("v5 配方总数: %d（v5k %d + v5s %d）"
          % (len(docs), sum(1 for b in docs if b.startswith("v5k_")),
             sum(1 for b in docs if b.startswith("v5s_"))))
    for typ in sorted(by_type):
        print("  %-32s %d" % (typ, by_type[typ]))
    print("本次写入: %d；未变化: %d" % (written, unchanged))
    print("外部物品校验来源：create jar=%s, createaddition jar=%s, minecraft jar=%s"
          % (jars.get("create") is not None, jars.get("createaddition") is not None,
             jars.get("minecraft") is not None))
    print("全部校验通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
