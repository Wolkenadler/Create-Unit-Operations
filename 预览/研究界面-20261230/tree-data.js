/* 自动生成：gen_preview.py（数据源 research_tree.json + zh_cn.json，勿手改） */
window.RESEARCH_DATA = {
 "meta": {
  "version": 1,
  "root": "basic_computing",
  "nodeCount": 63,
  "researchCount": 62,
  "lanes": [
   {
    "id": "root",
    "zh": "基础/起点",
    "en": "START",
    "color": "#e8f4ff"
   },
   {
    "id": "chem",
    "zh": "化工与电解",
    "en": "CHEM",
    "color": "#5fd6e8"
   },
   {
    "id": "gas",
    "zh": "气体化工",
    "en": "GAS",
    "color": "#8c9eff"
   },
   {
    "id": "metal",
    "zh": "冶金与材料",
    "en": "METAL",
    "color": "#ffb86b"
   },
   {
    "id": "fab",
    "zh": "硅片前道",
    "en": "FAB",
    "color": "#4da8ff"
   },
   {
    "id": "mask",
    "zh": "掩模与光刻",
    "en": "MASK",
    "color": "#c792ea"
   },
   {
    "id": "back",
    "zh": "后道封装",
    "en": "BACK",
    "color": "#7ee0a8"
   }
  ]
 },
 "nodes": [
  {
   "id": "basic_computing",
   "title": "基础计算",
   "sub": "晶体管主机开机",
   "brief": "起点节点：计算终端网络就绪并接入 FE，终端开机即自动记完成",
   "key": "",
   "stage": "P0",
   "branch": "root",
   "rank": 0,
   "root": true,
   "prereq": [],
   "cost": {
    "cards": 0,
    "fe": 0,
    "seconds": 0,
    "item": "",
    "itemName": ""
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": []
   },
   "pos": {
    "col": 0,
    "row": 0
   }
  },
  {
   "id": "chemical_engineering",
   "title": "化学工程",
   "sub": "化学反应池工艺",
   "brief": "化学反应池工艺",
   "key": "石膏 / 硼酸 / 磷酸 / 氢氟酸（硫酸线 P1 钥匙）；硫氧化、钼 / 锌 / 贵金属、稀土湿法 / 萃取（P507）与芯片化工前驱体；机床冷却液（",
   "stage": "P1",
   "branch": "chem",
   "rank": 1,
   "root": false,
   "prereq": [
    "basic_computing",
    "electrolysis",
    "leaching_vat"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "unit_operations:borosilicate_glass",
    "itemName": "硼硅玻璃"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:chem_co2_calcite",
     "unit_operations:chem_hydrofluoric_acid",
     "unit_operations:chem_phosphoric_acid",
     "unit_operations:chem_pool_2_ethylhexanol",
     "unit_operations:chem_pool_boric_acid",
     "unit_operations:chem_pool_coolant",
     "unit_operations:chem_pool_filter_cake_recover",
     "unit_operations:fab_chem_benzene",
     "unit_operations:fab_chem_chromium",
     "unit_operations:fab_chem_chromium_oxide",
     "unit_operations:fab_chem_e_beam_resist",
     "unit_operations:fab_chem_ethanol",
     "unit_operations:fab_chem_formaldehyde",
     "unit_operations:fab_chem_methanol",
     "unit_operations:fab_chem_naphthoquinone",
     "unit_operations:fab_chem_novolak",
     "unit_operations:fab_chem_phenol",
     "unit_operations:fab_chem_photoresist",
     "unit_operations:make_re_grain_refiner",
     "unit_operations:metal_molybdenum_oxide",
     "unit_operations:metal_molybdenum_powder",
     "unit_operations:metal_tungsten_powder",
     "unit_operations:molten_salt",
     "unit_operations:p507_regen",
     "unit_operations:p507_synthesis",
     "unit_operations:pcl3_synthesis",
     "unit_operations:precious_concentrate",
     "unit_operations:precious_reduce",
     "unit_operations:purify_zinc_oxide",
     "unit_operations:re_bastnasite_acid",
     "unit_operations:re_extract_load",
     "unit_operations:re_extract_load_phosphor",
     "unit_operations:re_extract_strip",
     "unit_operations:re_extract_strip_phosphor",
     "unit_operations:re_monazite_caustic",
     "unit_operations:re_monazite_dissolve",
     "unit_operations:re_purify_filtrate",
     "unit_operations:re_sulfate_purified",
     "unit_operations:rock_alumina"
    ]
   },
   "pos": {
    "col": 2,
    "row": 0
   }
  },
  {
   "id": "electrolysis",
   "title": "电解",
   "sub": "电解池工艺",
   "brief": "电解池四条产线：氯碱、电解水、铜电解精炼、熔盐电解",
   "key": "纯氧气 / 氢气 / 氯气、氢氧化钠溶液、高纯铜、钕锭",
   "stage": "P0",
   "branch": "chem",
   "rank": 1,
   "root": false,
   "prereq": [
    "basic_computing"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "unit_operations:graphite_electrode",
    "itemName": "石墨电极"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:electrolytic_copper",
     "unit_operations:electrolytic_neodymium"
    ]
   },
   "pos": {
    "col": 1,
    "row": 0
   }
  },
  {
   "id": "arc_smelting",
   "title": "电弧冶金",
   "sub": "电弧炉工艺",
   "brief": "电弧炉的硅热还原与石墨化：石英 ×2 +煤 → 冶金硅锭",
   "key": "冶金硅锭、石墨粉（硅链起点）",
   "stage": "P0",
   "branch": "metal",
   "rank": 1,
   "root": false,
   "prereq": [
    "basic_computing"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "unit_operations:graphite_electrode",
    "itemName": "石墨电极"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:fab_arc_silicon"
    ]
   },
   "pos": {
    "col": 1,
    "row": 1
   }
  },
  {
   "id": "zone_refiner",
   "title": "区域熔炼炉",
   "sub": "区域熔炼 · 高纯多晶硅",
   "brief": "冶金硅锭在区域熔炼炉里提纯为高纯多晶硅锭",
   "key": "暖瓷搪瓷 + 高纯铜母线（电解精炼）",
   "stage": "P2",
   "branch": "metal",
   "rank": 3,
   "root": false,
   "prereq": [
    "arc_smelting",
    "electrolysis",
    "organic_chemicals",
    "melting_furnace"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:high_purity_copper_ingot",
    "itemName": "高纯铜锭"
   },
   "unlock": {
    "machine": "zone_refiner",
    "machineName": "区域熔炼炉",
    "recipes": [
     "unit_operations:craft_machine_console_zone_refiner",
     "unit_operations:fab_zone_purify"
    ]
   },
   "pos": {
    "col": 6,
    "row": 2
   }
  },
  {
   "id": "magnetic_press",
   "title": "磁场取向压机",
   "sub": "钕铁硼取向成型",
   "brief": "钕铁硼取向成型",
   "key": "稀土萃取前段 + 电解钕",
   "stage": "P1",
   "branch": "metal",
   "rank": 3,
   "root": false,
   "prereq": [
    "electrolysis",
    "chemical_engineering",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:neodymium_metal",
    "itemName": "钕锭"
   },
   "unlock": {
    "machine": "magnetic_press",
    "machineName": "磁场取向压机",
    "recipes": [
     "unit_operations:craft_machine_console_magnetic_press",
     "unit_operations:magnetic_press_ndfeb"
    ]
   },
   "pos": {
    "col": 4,
    "row": 0
   }
  },
  {
   "id": "sorting_table",
   "title": "分选摇床",
   "sub": "尾矿分选 · 低品位矿",
   "brief": "石屑进摇床：尾矿 +12 种低品位矿，低品位矿再经鼓风机洗涤富集",
   "key": "高纯铜 + 焊锡锭",
   "stage": "P2",
   "branch": "chem",
   "rank": 3,
   "root": false,
   "prereq": [
    "electrolysis",
    "organic_chemicals",
    "melting_furnace"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:solder_ingot",
    "itemName": "焊锡锭"
   },
   "unlock": {
    "machine": "sorting_table",
    "machineName": "分选摇床",
    "recipes": [
     "unit_operations:craft_machine_console_sorting_table",
     "unit_operations:sort_stone_grit"
    ]
   },
   "pos": {
    "col": 6,
    "row": 4
   }
  },
  {
   "id": "wafer_saw",
   "title": "切片 / 划片机",
   "sub": "单晶硅锭切片 · 划片",
   "brief": "钝化晶圆按 10 / 6 / 3 / 1μm 档划成 4 / 6 / 8 / 12 颗裸片",
   "key": "暖瓷搪瓷 + 高纯铁锭（锯架）",
   "stage": "P2",
   "branch": "fab",
   "rank": 3,
   "root": false,
   "prereq": [
    "electrolysis",
    "organic_chemicals",
    "melting_furnace"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:high_purity_iron_ingot",
    "itemName": "高纯铁锭"
   },
   "unlock": {
    "machine": "wafer_saw",
    "machineName": "切片 / 划片机",
    "recipes": [
     "unit_operations:craft_machine_console_wafer_saw",
     "unit_operations:fab_dice_10um",
     "unit_operations:fab_dice_6um",
     "unit_operations:fab_dice_3um",
     "unit_operations:fab_dice_1um",
     "unit_operations:fab_saw_ingot"
    ]
   },
   "pos": {
    "col": 6,
    "row": 5
   }
  },
  {
   "id": "polisher",
   "title": "抛光机",
   "sub": "晶圆 / 基板抛光（CMP）",
   "brief": "硅片 +石英粉 +水 → 抛光硅片",
   "key": "暖瓷搪瓷 + 氧化铝（铝土 + NaOH）",
   "stage": "P1",
   "branch": "chem",
   "rank": 2,
   "root": false,
   "prereq": [
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:alumina",
    "itemName": "氧化铝"
   },
   "unlock": {
    "machine": "polisher",
    "machineName": "抛光机",
    "recipes": [
     "unit_operations:craft_machine_console_polisher",
     "unit_operations:fab_polish_substrate",
     "unit_operations:fab_polish_wafer",
     "unit_operations:rock_polish_wafer_alumina",
     "unit_operations:rock_polish_wafer_ceria",
     "unit_operations:rock_polish_wafer_lanthana"
    ]
   },
   "pos": {
    "col": 4,
    "row": 4
   }
  },
  {
   "id": "clean_station",
   "title": "清洗站",
   "sub": "晶圆 / 基板清洗",
   "brief": "抛光硅片 → 洁净硅片、抛光基板 → 清洗后基板",
   "key": "暖瓷搪瓷 + 硼酸（硫酸线）",
   "stage": "P1",
   "branch": "chem",
   "rank": 2,
   "root": false,
   "prereq": [
    "chemical_engineering",
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:boric_acid",
    "itemName": "硼酸"
   },
   "unlock": {
    "machine": "clean_station",
    "machineName": "清洗站",
    "recipes": [
     "unit_operations:craft_machine_console_clean_station",
     "unit_operations:fab_clean_substrate",
     "unit_operations:fab_clean_wafer",
     "unit_operations:use_hf_clean"
    ]
   },
   "pos": {
    "col": 4,
    "row": 1
   }
  },
  {
   "id": "spin_coater",
   "title": "涂胶站",
   "sub": "旋涂光刻胶 / 电子束胶",
   "brief": "首层涂胶、6 / 3 / 1μm 多层涂胶，以及掩模基板涂电子束胶",
   "key": "暖瓷搪瓷 + 压盘（v4_platter）",
   "stage": "P1",
   "branch": "fab",
   "rank": 2,
   "root": false,
   "prereq": [
    "chemical_engineering",
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:v4_platter",
    "itemName": "转盘 / 抛光盘"
   },
   "unlock": {
    "machine": "spin_coater",
    "machineName": "涂胶站",
    "recipes": [
     "unit_operations:craft_machine_console_spin_coater",
     "unit_operations:fab_spin_coat_6um_layer1",
     "unit_operations:fab_spin_coat_3um_layer1",
     "unit_operations:fab_spin_coat_3um_layer2",
     "unit_operations:fab_spin_coat_1um_layer1",
     "unit_operations:fab_spin_coat_1um_layer2",
     "unit_operations:fab_spin_coat_1um_layer3",
     "unit_operations:fab_spin_coat_first",
     "unit_operations:fab_spin_mask_blank"
    ]
   },
   "pos": {
    "col": 4,
    "row": 2
   }
  },
  {
   "id": "develop_station",
   "title": "显影站",
   "sub": "晶圆 / 掩模显影",
   "brief": "四档晶圆显影与掩模显影",
   "key": "暖瓷搪瓷 + 硼硅玻璃（耐碱显影槽）",
   "stage": "P1",
   "branch": "fab",
   "rank": 2,
   "root": false,
   "prereq": [
    "spin_coater",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:borosilicate_glass",
    "itemName": "硼硅玻璃"
   },
   "unlock": {
    "machine": "develop_station",
    "machineName": "显影站",
    "recipes": [
     "unit_operations:craft_machine_console_develop_station",
     "unit_operations:fab_develop_10um",
     "unit_operations:fab_develop_6um",
     "unit_operations:fab_develop_3um",
     "unit_operations:fab_develop_1um",
     "unit_operations:fab_mask_develop"
    ]
   },
   "pos": {
    "col": 5,
    "row": 1
   }
  },
  {
   "id": "inspect_station",
   "title": "检测站",
   "sub": "掩模缺陷检测",
   "brief": "掩模四档缺陷检测：良品率 0.98 / 0.96 / 0.94 / 0.92，失败出坏掩模",
   "key": "暖瓷搪瓷 + 磨制玫瑰石英（光学镜片）",
   "stage": "P1",
   "branch": "fab",
   "rank": 2,
   "root": false,
   "prereq": [
    "develop_station",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "create:polished_rose_quartz",
    "itemName": "抛光玫瑰石英"
   },
   "unlock": {
    "machine": "inspect_station",
    "machineName": "检测站",
    "recipes": [
     "unit_operations:craft_machine_console_inspect_station",
     "unit_operations:fab_mask_inspect_10um",
     "unit_operations:fab_mask_inspect_6um",
     "unit_operations:fab_mask_inspect_3um",
     "unit_operations:fab_mask_inspect_1um"
    ]
   },
   "pos": {
    "col": 6,
    "row": 1
   }
  },
  {
   "id": "mask_writer",
   "title": "电子束直写站",
   "sub": "掩模直写 · 档位上限",
   "brief": "电子束直写四档掩模",
   "key": "钨 / 钼（纯氢还原）+ 首块 10μm 掩模版（手搓 4 步）",
   "stage": "P2",
   "branch": "mask",
   "rank": 3,
   "root": false,
   "prereq": [
    "arc_smelting",
    "electrolysis",
    "organic_chemicals",
    "melting_furnace"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:tungsten_ingot",
    "itemName": "钨锭"
   },
   "unlock": {
    "machine": "mask_writer",
    "machineName": "电子束直写站",
    "recipes": [
     "unit_operations:craft_machine_console_mask_writer",
     "unit_operations:fab_ebeam_10um",
     "unit_operations:fab_ebeam_6um",
     "unit_operations:fab_ebeam_3um",
     "unit_operations:fab_ebeam_1um"
    ]
   },
   "pos": {
    "col": 6,
    "row": 3
   }
  },
  {
   "id": "pellicle_station",
   "title": "贴膜站",
   "sub": "掩模贴防护膜",
   "brief": "检测后掩模 +防护膜 → 四档掩模版，贴膜后回到曝光与直写，闭环",
   "key": "暖瓷搪瓷 + 防护膜",
   "stage": "P1",
   "branch": "mask",
   "rank": 2,
   "root": false,
   "prereq": [
    "inspect_station",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:pellicle",
    "itemName": "防护膜"
   },
   "unlock": {
    "machine": "pellicle_station",
    "machineName": "贴膜站",
    "recipes": [
     "unit_operations:craft_machine_console_pellicle_station",
     "unit_operations:fab_mask_pellicle_10um",
     "unit_operations:fab_mask_pellicle_6um",
     "unit_operations:fab_mask_pellicle_3um",
     "unit_operations:fab_mask_pellicle_1um"
    ]
   },
   "pos": {
    "col": 7,
    "row": 0
   }
  },
  {
   "id": "die_attacher",
   "title": "贴片机",
   "sub": "划片裸片贴装",
   "brief": "划片后的裸片 +贴片胶 +引线框架 → 贴装裸片",
   "key": "暖瓷搪瓷 + 热台（v4_hotplate）",
   "stage": "P2",
   "branch": "back",
   "rank": 3,
   "root": false,
   "prereq": [
    "wafer_saw",
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:v4_hotplate",
    "itemName": "热台"
   },
   "unlock": {
    "machine": "die_attacher",
    "machineName": "贴片机",
    "recipes": [
     "unit_operations:craft_machine_console_die_attacher",
     "unit_operations:fab_die_attach"
    ]
   },
   "pos": {
    "col": 7,
    "row": 4
   }
  },
  {
   "id": "wire_bonder",
   "title": "键合机",
   "sub": "金线键合",
   "brief": "贴装裸片 +键合丝→ 键合裸片",
   "key": "暖瓷搪瓷 + 键合线（bond_wire）",
   "stage": "P2",
   "branch": "back",
   "rank": 3,
   "root": false,
   "prereq": [
    "die_attacher",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:bond_wire",
    "itemName": "键合丝"
   },
   "unlock": {
    "machine": "wire_bonder",
    "machineName": "键合机",
    "recipes": [
     "unit_operations:craft_machine_console_wire_bonder",
     "unit_operations:fab_wire_bond"
    ]
   },
   "pos": {
    "col": 8,
    "row": 2
   }
  },
  {
   "id": "package_station",
   "title": "塑封机",
   "sub": "环氧塑封（MOLD）",
   "brief": "键合裸片 +塑封料 → 塑封芯片",
   "key": "暖瓷搪瓷 + 塑封料（酚醛 / 甲醛 / 氯碱线）",
   "stage": "P2",
   "branch": "back",
   "rank": 3,
   "root": false,
   "prereq": [
    "wire_bonder",
    "chemical_engineering",
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:molding_compound",
    "itemName": "塑封料"
   },
   "unlock": {
    "machine": "package_station",
    "machineName": "塑封机",
    "recipes": [
     "unit_operations:craft_machine_console_package_station",
     "unit_operations:fab_mold"
    ]
   },
   "pos": {
    "col": 9,
    "row": 0
   }
  },
  {
   "id": "tester",
   "title": "测试机",
   "sub": "成品测试 · 良品率",
   "brief": "塑封件四档测试：良品率 0.98 / 0.95 / 0.90 / 0.85，失败出坏芯片",
   "key": "暖瓷搪瓷 + 金线（高频探针）",
   "stage": "P2",
   "branch": "back",
   "rank": 3,
   "root": false,
   "prereq": [
    "package_station",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "createaddition:gold_wire",
    "itemName": "金导线"
   },
   "unlock": {
    "machine": "tester",
    "machineName": "测试机",
    "recipes": [
     "unit_operations:craft_machine_console_tester",
     "unit_operations:fab_test_10um",
     "unit_operations:fab_test_6um",
     "unit_operations:fab_test_3um",
     "unit_operations:fab_test_1um"
    ]
   },
   "pos": {
    "col": 10,
    "row": 0
   }
  },
  {
   "id": "crystal_puller",
   "title": "直拉单晶炉",
   "sub": "直拉单晶 · 籽晶",
   "brief": "高纯多晶硅锭 +籽晶 → 单晶硅锭",
   "key": "高纯多晶硅（区域熔炼炉）+ 镍基高温合金",
   "stage": "P2",
   "branch": "metal",
   "rank": 4,
   "root": false,
   "prereq": [
    "zone_refiner",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 10,
    "fe": 12000,
    "seconds": 90,
    "item": "unit_operations:purified_silicon_ingot",
    "itemName": "高纯多晶硅锭"
   },
   "unlock": {
    "machine": "crystal_puller",
    "machineName": "直拉单晶炉",
    "recipes": [
     "unit_operations:craft_machine_console_crystal_puller",
     "unit_operations:fab_crystal_pull",
     "unit_operations:pull_nd_laser_rod"
    ]
   },
   "pos": {
    "col": 7,
    "row": 2
   }
  },
  {
   "id": "furnace_station",
   "title": "高温炉",
   "sub": "氧化 / 钝化 / 熔融石英",
   "brief": "洁净硅片 +氧气 → 氧化硅片",
   "key": "洁净硅片（清洗站）+ 镍基高温合金",
   "stage": "P3",
   "branch": "metal",
   "rank": 5,
   "root": false,
   "prereq": [
    "crystal_puller",
    "wafer_saw",
    "clean_station",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 12,
    "fe": 16000,
    "seconds": 120,
    "item": "unit_operations:clean_wafer",
    "itemName": "洁净硅片"
   },
   "unlock": {
    "machine": "furnace_station",
    "machineName": "高温炉",
    "recipes": [
     "unit_operations:craft_machine_console_furnace_station",
     "unit_operations:fab_fused_silica",
     "unit_operations:fab_oxidize_wafer",
     "unit_operations:fab_passivate_10um",
     "unit_operations:fab_passivate_6um",
     "unit_operations:fab_passivate_3um",
     "unit_operations:fab_passivate_1um"
    ]
   },
   "pos": {
    "col": 8,
    "row": 1
   }
  },
  {
   "id": "etch_station",
   "title": "刻蚀站",
   "sub": "晶圆 / 掩模刻蚀",
   "brief": "四档晶圆刻蚀与掩模刻蚀",
   "key": "硅片（切片机）+ 氢氟酸（氟石 + 硫酸）",
   "stage": "P3",
   "branch": "fab",
   "rank": 5,
   "root": false,
   "prereq": [
    "furnace_station",
    "develop_station",
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 12,
    "fe": 16000,
    "seconds": 120,
    "item": "unit_operations:silicon_wafer",
    "itemName": "硅片"
   },
   "unlock": {
    "machine": "etch_station",
    "machineName": "刻蚀站",
    "recipes": [
     "unit_operations:craft_machine_console_etch_station",
     "unit_operations:fab_etch_10um",
     "unit_operations:fab_etch_6um",
     "unit_operations:fab_etch_3um",
     "unit_operations:fab_etch_1um",
     "unit_operations:fab_mask_etch",
     "unit_operations:gas_ar_clean_substrate"
    ]
   },
   "pos": {
    "col": 9,
    "row": 1
   }
  },
  {
   "id": "strip_station",
   "title": "去胶站",
   "sub": "去胶 · 晶圆检测",
   "brief": "四档去胶与掩模去胶",
   "key": "抛光硅片（抛光机）+ 高纯铜",
   "stage": "P3",
   "branch": "fab",
   "rank": 5,
   "root": false,
   "prereq": [
    "etch_station",
    "polisher",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 12,
    "fe": 16000,
    "seconds": 120,
    "item": "unit_operations:polished_wafer",
    "itemName": "抛光硅片"
   },
   "unlock": {
    "machine": "strip_station",
    "machineName": "去胶站",
    "recipes": [
     "unit_operations:craft_machine_console_strip_station",
     "unit_operations:fab_mask_strip",
     "unit_operations:fab_strip_10um",
     "unit_operations:fab_strip_6um",
     "unit_operations:fab_strip_3um",
     "unit_operations:fab_strip_1um",
     "unit_operations:gas_strip_ozone_10um",
     "unit_operations:gas_strip_ozone_6um",
     "unit_operations:gas_strip_ozone_3um",
     "unit_operations:gas_strip_ozone_1um"
    ]
   },
   "pos": {
    "col": 10,
    "row": 1
   }
  },
  {
   "id": "sputter_station",
   "title": "溅射镀膜站",
   "sub": "磁控溅射 · 掩膜闭环",
   "brief": "清洗后基板 +铬靶 → 镀铬基板",
   "key": "清洗后基板（清洗站）+ 钛（真空腔体）",
   "stage": "P4",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "furnace_station",
    "clean_station",
    "polisher",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:cleaned_substrate",
    "itemName": "清洗后基板"
   },
   "unlock": {
    "machine": "sputter_station",
    "machineName": "溅射镀膜站",
    "recipes": [
     "unit_operations:craft_machine_console_sputter_station",
     "unit_operations:fab_sputter_ar",
     "unit_operations:fab_sputter_chromium"
    ]
   },
   "pos": {
    "col": 9,
    "row": 2
   }
  },
  {
   "id": "tier_10um",
   "title": "10μm 制程",
   "sub": "曝光 + 10μm 芯片",
   "brief": "10μm 曝光+10μm 机器控制模块",
   "key": "首块 10μm 掩模版（手搓 4 步）+ 10μm 完整流片线",
   "stage": "P3",
   "branch": "mask",
   "rank": 5,
   "root": false,
   "prereq": [
    "strip_station",
    "tester",
    "mask_writer",
    "inspect_station",
    "pellicle_station"
   ],
   "cost": {
    "cards": 12,
    "fe": 16000,
    "seconds": 120,
    "item": "unit_operations:reticle_10um",
    "itemName": "10μm 掩模版"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:fab_craft_machine_control_module_10um",
     "unit_operations:lithography_exposure_10um"
    ]
   },
   "pos": {
    "col": 11,
    "row": 0
   }
  },
  {
   "id": "tier_6um",
   "title": "6μm 制程",
   "sub": "曝光 + 6μm 芯片",
   "brief": "6μm 曝光 +6μm 机器控制模块",
   "key": "10μm 芯片（直写机芯片槽）+ 溅射铬 / 氧化铬掩模基板",
   "stage": "P4",
   "branch": "mask",
   "rank": 6,
   "root": false,
   "prereq": [
    "tier_10um",
    "sputter_station"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:reticle_6um",
    "itemName": "6μm 掩模版"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:fab_craft_machine_control_module_6um",
     "unit_operations:lithography_exposure_6um"
    ]
   },
   "pos": {
    "col": 12,
    "row": 0
   }
  },
  {
   "id": "tier_3um",
   "title": "3μm 制程",
   "sub": "曝光 + 3μm 芯片",
   "brief": "3μm 曝光 +3μm 机器控制模块 +任务指挥核心",
   "key": "6μm 芯片 + 三层布线",
   "stage": "P4",
   "branch": "mask",
   "rank": 6,
   "root": false,
   "prereq": [
    "tier_6um"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:reticle_3um",
    "itemName": "3μm 掩模版"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:fab_craft_machine_control_module_3um",
     "unit_operations:fab_craft_quest_command_core",
     "unit_operations:lithography_exposure_3um"
    ]
   },
   "pos": {
    "col": 13,
    "row": 0
   }
  },
  {
   "id": "tier_1um",
   "title": "1μm 制程",
   "sub": "曝光 + 1μm 芯片",
   "brief": "1μm 曝光 +1μm 机器控制模块 +量子控制核心 +自检与能量护盾控制模块",
   "key": "3μm 芯片 + 四层布线 + 氧化铬抗反射层",
   "stage": "P4",
   "branch": "mask",
   "rank": 6,
   "root": false,
   "prereq": [
    "tier_3um"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:reticle_1um",
    "itemName": "1μm 掩模版"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:fab_craft_machine_control_module_1um",
     "unit_operations:lithography_exposure_1um"
    ]
   },
   "pos": {
    "col": 14,
    "row": 0
   }
  },
  {
   "id": "cryo_air_tower",
   "title": "深冷空分塔",
   "sub": "通用分离 · 8 种可分 / 18 种放掉",
   "brief": "通用分离 · 8 种可分 / 18 种放掉",
   "key": "氧化铝（电解氯碱）+ 硼硅玻璃；暖瓷搪瓷 + 精密构件；电解混合气出氯 / 氢",
   "stage": "P1",
   "branch": "gas",
   "rank": 2,
   "root": false,
   "prereq": [
    "electrolysis",
    "chemical_engineering",
    "atmosphere_collector",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:alumina",
    "itemName": "氧化铝"
   },
   "unlock": {
    "machine": "cryo_air_tower",
    "machineName": "深冷空分塔",
    "recipes": [
     "unit_operations:craft_machine_console_cryo_air_tower"
    ]
   },
   "pos": {
    "col": 5,
    "row": 0
   }
  },
  {
   "id": "steam_reformer",
   "title": "蒸汽重整炉",
   "sub": "水蒸气重整 · 合成气",
   "brief": "蒸汽重整炉把煤 / 燃气 / 水蒸气重整变换为 CO +H2 合成气",
   "key": "石墨电极 + 坩埚（Create 压实）",
   "stage": "P1",
   "branch": "gas",
   "rank": 2,
   "root": false,
   "prereq": [
    "arc_smelting",
    "electrolysis",
    "chemical_engineering",
    "organic_chemicals",
    "gas_mixer",
    "roasting_kiln"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:graphite_electrode",
    "itemName": "石墨电极"
   },
   "unlock": {
    "machine": "steam_reformer",
    "machineName": "蒸汽重整炉",
    "recipes": [
     "unit_operations:craft_machine_console_steam_reformer",
     "unit_operations:gas_chem_claus",
     "unit_operations:gas_chem_co2_methanol",
     "unit_operations:gas_chem_h2s",
     "unit_operations:gas_chem_mond_iron",
     "unit_operations:gas_reform_boil_steam",
     "unit_operations:gas_reform_coal_gasify",
     "unit_operations:gas_reform_partial_ox",
     "unit_operations:gas_reform_wgs_shift"
    ]
   },
   "pos": {
    "col": 7,
    "row": 3
   }
  },
  {
   "id": "ozone_generator",
   "title": "臭氧发生器",
   "sub": "介质阻挡放电 · 臭氧",
   "brief": "臭氧发生器用高压放电把纯氧 / 空气制成臭氧",
   "key": "硼硅玻璃 + 反应槽；纯氧（电解）",
   "stage": "P1",
   "branch": "gas",
   "rank": 2,
   "root": false,
   "prereq": [
    "electrolysis",
    "chemical_engineering",
    "organic_chemicals",
    "roasting_kiln"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:borosilicate_glass",
    "itemName": "硼硅玻璃"
   },
   "unlock": {
    "machine": "ozone_generator",
    "machineName": "臭氧发生器",
    "recipes": [
     "unit_operations:craft_machine_console_ozone_generator",
     "unit_operations:gas_chem_ozone_so2",
     "unit_operations:gas_gen_ozone"
    ]
   },
   "pos": {
    "col": 5,
    "row": 2
   }
  },
  {
   "id": "gas_mixer",
   "title": "气体混配器",
   "sub": "多气配比 · 混合气",
   "brief": "气体混配器按比例混配多路纯气",
   "key": "气瓶 + 气体阀门（气体网 P0 件）",
   "stage": "P1",
   "branch": "gas",
   "rank": 2,
   "root": false,
   "prereq": [
    "electrolysis",
    "organic_chemicals",
    "cryo_air_tower"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:gas_bottle",
    "itemName": "气瓶"
   },
   "unlock": {
    "machine": "gas_mixer",
    "machineName": "气体混配器",
    "recipes": [
     "unit_operations:craft_machine_console_gas_mixer",
     "unit_operations:gas_mix_ammonia_feed",
     "unit_operations:gas_mix_co2_h2",
     "unit_operations:gas_mix_hcl_feed",
     "unit_operations:gas_mix_sio2_precursor",
     "unit_operations:gas_mix_syngas_h2_co"
    ]
   },
   "pos": {
    "col": 6,
    "row": 0
   }
  },
  {
   "id": "ammonia_synthesis_tower",
   "title": "合成氨塔",
   "sub": "哈伯法 · 氨 + 硝酸",
   "brief": "合成氨塔把氮气 +氢气压合成氨",
   "key": "镍基高温合金（钨 / 铬 / 镍）+ 高纯铁（电解 / Mond）",
   "stage": "P2",
   "branch": "gas",
   "rank": 4,
   "root": false,
   "prereq": [
    "arc_smelting",
    "electrolysis",
    "steam_reformer",
    "cryo_air_tower",
    "organic_chemicals",
    "clean_station",
    "melting_furnace"
   ],
   "cost": {
    "cards": 10,
    "fe": 12000,
    "seconds": 90,
    "item": "unit_operations:nickel_superalloy_ingot",
    "itemName": "镍基高温合金锭"
   },
   "unlock": {
    "machine": "ammonia_synthesis_tower",
    "machineName": "合成氨塔",
    "recipes": [
     "unit_operations:craft_machine_console_ammonia_synthesis_tower",
     "unit_operations:gas_chem_nh3_oxidation",
     "unit_operations:gas_chem_nitric_acid",
     "unit_operations:gas_chem_nitric_oxidize",
     "unit_operations:gas_chem_no_oxidation",
     "unit_operations:gas_syn_ammonia"
    ]
   },
   "pos": {
    "col": 8,
    "row": 0
   }
  },
  {
   "id": "cvd_furnace",
   "title": "气相沉积炉",
   "sub": "硅烷 / 氯硅烷 · 多晶硅与 SiO₂ 薄膜",
   "brief": "气相沉积炉：SiHCl3 / SiH4 沉积多晶硅与 SiH4 / 氧气沉积 SiO2 薄膜",
   "key": "石墨电极 + 高纯多晶硅（区域熔炼炉）+ 氯硅烷 / 硅烷",
   "stage": "P2",
   "branch": "gas",
   "rank": 4,
   "root": false,
   "prereq": [
    "zone_refiner",
    "organic_chemicals",
    "clean_station",
    "gas_mixer"
   ],
   "cost": {
    "cards": 10,
    "fe": 12000,
    "seconds": 90,
    "item": "unit_operations:purified_silicon_ingot",
    "itemName": "高纯多晶硅锭"
   },
   "unlock": {
    "machine": "cvd_furnace",
    "machineName": "气相沉积炉",
    "recipes": [
     "unit_operations:craft_machine_console_cvd_furnace",
     "unit_operations:gas_chem_hcl",
     "unit_operations:gas_chem_sih4",
     "unit_operations:gas_chem_sihcl3",
     "unit_operations:gas_cvd_siemens_polysilicon",
     "unit_operations:gas_cvd_silane_polysilicon",
     "unit_operations:gas_cvd_sio2_film"
    ]
   },
   "pos": {
    "col": 7,
    "row": 1
   }
  },
  {
   "id": "atmosphere_collector",
   "title": "大气收集机",
   "sub": "大气取气 · 空气混合气",
   "brief": "大气收集机从环境大气无输入取气，经进气百叶、滤芯除尘与离心风机压缩，产出 4000 mB 空气…",
   "key": "螺旋桨（风机驱动）+ 铁板（机壳）",
   "stage": "P1",
   "branch": "gas",
   "rank": 1,
   "root": false,
   "prereq": [
    "basic_computing",
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "create:propeller",
    "itemName": "螺旋桨"
   },
   "unlock": {
    "machine": "atmosphere_collector",
    "machineName": "大气收集机",
    "recipes": [
     "unit_operations:craft_machine_console_atmosphere_collector",
     "unit_operations:gas_air_collect"
    ]
   },
   "pos": {
    "col": 4,
    "row": 3
   }
  },
  {
   "id": "bottling_station",
   "title": "灌装台",
   "sub": "空瓶 ↔ 满瓶 · 便携气瓶",
   "brief": "灌装台把气体灌进便携气瓶，或把满瓶放回空瓶并将气体排回管网：灌装 40 刻 · 400 FE…",
   "key": "空瓶 + 气瓶（便携转运）",
   "stage": "P1",
   "branch": "gas",
   "rank": 1,
   "root": false,
   "prereq": [
    "basic_computing",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "unit_operations:gas_bottle",
    "itemName": "气瓶"
   },
   "unlock": {
    "machine": "bottling_station",
    "machineName": "灌装台",
    "recipes": [
     "unit_operations:craft_machine_console_bottling_station",
     "unit_operations:gas_bottle_drain_ammonia",
     "unit_operations:gas_bottle_drain_argon",
     "unit_operations:gas_bottle_drain_carbon_dioxide",
     "unit_operations:gas_bottle_drain_carbon_monoxide",
     "unit_operations:gas_bottle_drain_chlorine",
     "unit_operations:gas_bottle_drain_hydrogen",
     "unit_operations:gas_bottle_drain_hydrogen_chloride",
     "unit_operations:gas_bottle_drain_hydrogen_sulfide",
     "unit_operations:gas_bottle_drain_mixed_gas",
     "unit_operations:gas_bottle_drain_nitric_oxide",
     "unit_operations:gas_bottle_drain_nitrogen",
     "unit_operations:gas_bottle_drain_nitrogen_dioxide",
     "unit_operations:gas_bottle_drain_oxygen",
     "unit_operations:gas_bottle_drain_ozone",
     "unit_operations:gas_bottle_drain_silane",
     "unit_operations:gas_bottle_drain_steam",
     "unit_operations:gas_bottle_drain_sulfur_dioxide",
     "unit_operations:gas_bottle_drain_sulfur_trioxide",
     "unit_operations:gas_bottle_drain_trichlorosilane",
     "unit_operations:gas_bottle_fill_ammonia",
     "unit_operations:gas_bottle_fill_argon",
     "unit_operations:gas_bottle_fill_carbon_dioxide",
     "unit_operations:gas_bottle_fill_carbon_monoxide",
     "unit_operations:gas_bottle_fill_chlorine",
     "unit_operations:gas_bottle_fill_hydrogen",
     "unit_operations:gas_bottle_fill_hydrogen_chloride",
     "unit_operations:gas_bottle_fill_hydrogen_sulfide",
     "unit_operations:gas_bottle_fill_mixed_gas",
     "unit_operations:gas_bottle_fill_nitric_oxide",
     "unit_operations:gas_bottle_fill_nitrogen",
     "unit_operations:gas_bottle_fill_nitrogen_dioxide",
     "unit_operations:gas_bottle_fill_oxygen",
     "unit_operations:gas_bottle_fill_ozone",
     "unit_operations:gas_bottle_fill_silane",
     "unit_operations:gas_bottle_fill_steam",
     "unit_operations:gas_bottle_fill_sulfur_dioxide",
     "unit_operations:gas_bottle_fill_sulfur_trioxide",
     "unit_operations:gas_bottle_fill_trichlorosilane"
    ]
   },
   "pos": {
    "col": 4,
    "row": 5
   }
  },
  {
   "id": "leaching_vat",
   "title": "选矿浸出槽",
   "sub": "碎矿浸出 · 精矿精制",
   "brief": "选矿浸出槽把粉碎矿按矿种分 4 类药方浸出成精矿",
   "key": "碎矿 + 方解石 + 水（串联浸出槽）",
   "stage": "P0",
   "branch": "metal",
   "rank": 1,
   "root": false,
   "prereq": [
    "basic_computing"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "unit_operations:crushed_pyrite",
    "itemName": "硫铁矿粗矿"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:refine_apatite",
     "unit_operations:refine_cobalt",
     "unit_operations:refine_fluorite",
     "unit_operations:refine_galena",
     "unit_operations:refine_ilmenite",
     "unit_operations:refine_manganese",
     "unit_operations:refine_molybdenite",
     "unit_operations:refine_nickel",
     "unit_operations:refine_pyrite",
     "unit_operations:refine_wolframite"
    ]
   },
   "pos": {
    "col": 1,
    "row": 2
   }
  },
  {
   "id": "roasting_kiln",
   "title": "焙烧回转窑",
   "sub": "氧化焙烧 · 精矿煅烧",
   "brief": "氧化焙烧 · 精矿煅烧",
   "key": "精制矿（浸出槽）+ 耐火黏土",
   "stage": "P1",
   "branch": "metal",
   "rank": 2,
   "root": false,
   "prereq": [
    "leaching_vat",
    "arc_smelting",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:refined_pyrite",
    "itemName": "精制硫铁矿"
   },
   "unlock": {
    "machine": "roasting_kiln",
    "machineName": "焙烧回转窑",
    "recipes": [
     "unit_operations:craft_machine_console_roasting_kiln",
     "unit_operations:metal_titanium_sponge",
     "unit_operations:metal_tungsten_oxide",
     "unit_operations:ore_ilmenite_roast",
     "unit_operations:ore_pyrite_roast",
     "unit_operations:re_bastnasite_roast",
     "unit_operations:refined_smelt_ilmenite",
     "unit_operations:refined_smelt_molybdenite",
     "unit_operations:refined_smelt_pyrite",
     "unit_operations:refined_smelt_wolframite"
    ]
   },
   "pos": {
    "col": 4,
    "row": 8
   }
  },
  {
   "id": "melting_furnace",
   "title": "熔铸炉",
   "sub": "感应熔炼 · 倾动浇铸",
   "brief": "熔铸炉以感应坩埚熔化粉料并倾动浇铸成锭",
   "key": "钨精矿（焙烧窑）+ 坩埚",
   "stage": "P2",
   "branch": "metal",
   "rank": 3,
   "root": false,
   "prereq": [
    "roasting_kiln",
    "arc_smelting",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:tungsten_concentrate",
    "itemName": "钨精矿"
   },
   "unlock": {
    "machine": "melting_furnace",
    "machineName": "熔铸炉",
    "recipes": [
     "unit_operations:craft_machine_console_melting_furnace",
     "unit_operations:ndfeb_alloy",
     "unit_operations:ore_solder_alloy",
     "unit_operations:purify_copper_ingot",
     "unit_operations:purify_iron_ingot",
     "unit_operations:purify_zinc_ingot",
     "unit_operations:refined_smelt_cassiterite",
     "unit_operations:refined_smelt_cobalt",
     "unit_operations:refined_smelt_galena",
     "unit_operations:refined_smelt_manganese",
     "unit_operations:refined_smelt_nickel"
    ]
   },
   "pos": {
    "col": 5,
    "row": 3
   }
  },
  {
   "id": "vacuum_arc_furnace",
   "title": "真空电弧炉",
   "sub": "真空自耗电弧 · 钛锭",
   "brief": "真空自耗电弧 · 钛锭",
   "key": "海绵钛（焙烧窑）+ 石墨电极",
   "stage": "P3",
   "branch": "metal",
   "rank": 4,
   "root": false,
   "prereq": [
    "melting_furnace",
    "electrolysis",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 10,
    "fe": 12000,
    "seconds": 90,
    "item": "unit_operations:titanium_sponge",
    "itemName": "海绵钛"
   },
   "unlock": {
    "machine": "vacuum_arc_furnace",
    "machineName": "真空电弧炉",
    "recipes": [
     "unit_operations:craft_machine_console_vacuum_arc_furnace",
     "unit_operations:metal_iridium_reduce",
     "unit_operations:metal_superalloy_ingot",
     "unit_operations:metal_titanium_ingot",
     "unit_operations:metal_tungsten_ingot_vacuum"
    ]
   },
   "pos": {
    "col": 6,
    "row": 6
   }
  },
  {
   "id": "sintering_furnace",
   "title": "真空烧结炉",
   "sub": "真空 / 保护气氛烧结 · 钕铁硼",
   "brief": "真空 / 保护气氛烧结 · 钕铁硼",
   "key": "钕铁硼合金 + 石墨电极（取向压机之后）",
   "stage": "P2",
   "branch": "metal",
   "rank": 3,
   "root": false,
   "prereq": [
    "magnetic_press",
    "melting_furnace",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:ndfeb_alloy",
    "itemName": "钕铁硼合金"
   },
   "unlock": {
    "machine": "sintering_furnace",
    "machineName": "真空烧结炉",
    "recipes": [
     "unit_operations:craft_machine_console_sintering_furnace",
     "unit_operations:ndfeb_powder",
     "unit_operations:ndfeb_sinter",
     "unit_operations:sinter_graphite_electrode",
     "unit_operations:sinter_hard_phase_blend",
     "unit_operations:sinter_molybdenum",
     "unit_operations:sinter_tungsten_carbide"
    ]
   },
   "pos": {
    "col": 6,
    "row": 7
   }
  },
  {
   "id": "lathe",
   "title": "车床",
   "sub": "车削回转体 · 主轴 / 丝杠",
   "brief": "车床把铁锭车成回转体机件",
   "key": "铁锭 + 安山合金（Create 普及件）+ 化学工程冷却液 + 车刀",
   "stage": "P1",
   "branch": "metal",
   "rank": 1,
   "root": false,
   "prereq": [
    "basic_computing",
    "chemical_engineering"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "create:shaft",
    "itemName": "传动杆"
   },
   "unlock": {
    "machine": "lathe",
    "machineName": "车床",
    "recipes": [
     "unit_operations:craft_machine_console_lathe",
     "unit_operations:craft_turning_tool",
     "unit_operations:lathe_ball_screw",
     "unit_operations:lathe_spindle_blank",
     "unit_operations:lathe_spindle_unit"
    ]
   },
   "pos": {
    "col": 3,
    "row": 0
   }
  },
  {
   "id": "machine_tool",
   "title": "卧式铣床",
   "sub": "铣削平面 / 槽 · 机件加工",
   "brief": "卧式铣床用立柱 +前伸横梁吊住卧式主轴头，圆盘铣刀在 5 格连纹 T 型槽工作台上铣削",
   "key": "主轴单元（车床）+ 铁板 + 滚珠丝杠 + 冷却液 + 铣刀",
   "stage": "P2",
   "branch": "metal",
   "rank": 2,
   "root": false,
   "prereq": [
    "lathe",
    "arc_smelting"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:spindle_unit",
    "itemName": "主轴"
   },
   "unlock": {
    "machine": "machine_tool",
    "machineName": "卧式铣床",
    "recipes": [
     "unit_operations:craft_machine_console_machine_tool",
     "unit_operations:craft_milling_cutter",
     "unit_operations:mill_machine_bed",
     "unit_operations:mill_machine_column",
     "unit_operations:mill_spindle_headstock",
     "unit_operations:mill_work_table"
    ]
   },
   "pos": {
    "col": 4,
    "row": 6
   }
  },
  {
   "id": "organic_chemicals",
   "title": "有机化工",
   "sub": "煤沥青 · 碳纤维 · 酚醛层压板 · 控制电路板",
   "brief": "把煤焦油 → 煤沥青 → 沥青纤维 → 预氧化 → 碳纤维 → 预浸料 → 固化 → 酚醛层压…",
   "key": "酚醛树脂 + 氯碱 + 化学池（煤焦油 → 碳纤维 → 酚醛层压板 → 覆铜板 → 蚀刻 → control_pcb）",
   "stage": "P1",
   "branch": "chem",
   "rank": 1,
   "root": false,
   "prereq": [
    "chemical_engineering",
    "electrolysis"
   ],
   "cost": {
    "cards": 4,
    "fe": 4000,
    "seconds": 45,
    "item": "unit_operations:novolak_resin",
    "itemName": "酚醛树脂"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:fab_chem_carbon_carbon",
     "unit_operations:fab_chem_coal_tar_pitch",
     "unit_operations:fab_chem_fiber_carbonize",
     "unit_operations:fab_chem_fiber_stabilize",
     "unit_operations:fab_chem_pcb_etch",
     "unit_operations:fab_chem_pitch_fiber",
     "unit_operations:fab_chem_prepreg",
     "unit_operations:fab_craft_control_pcb",
     "unit_operations:fab_press_copper_clad_laminate",
     "unit_operations:fab_press_cure_prepreg",
     "unit_operations:fab_press_phenolic_laminate",
     "unit_operations:fab_press_quartz_resonator"
    ]
   },
   "pos": {
    "col": 3,
    "row": 1
   }
  },
  {
   "id": "super_solid_aggregation",
   "title": "超固态物质聚合场",
   "sub": "人工基岩 · 凝相骨架聚合",
   "brief": "超固态物质聚合场：烧结坯×2 +液态下界合金 1000 mB +氩气 1000 mB → 人工…",
   "key": "烧结坯（复合配料：碳化钨 + 碳-碳 + 碳化硅晶须 + 特种钢粘结相粉 + 铱 + 稀土晶粒细化剂 → 搅拌 → 硬质相复合粉 → 压坯 → 真空烧结",
   "stage": "P4",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "tier_1um",
    "zone_refiner",
    "melting_furnace",
    "sintering_furnace",
    "vacuum_arc_furnace",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:tungsten_carbide",
    "itemName": "碳化钨"
   },
   "unlock": {
    "machine": "aggregation_field",
    "machineName": "超固态物质聚合场",
    "recipes": [
     "unit_operations:craft_machine_console_aggregation_field",
     "unit_operations:aggregate_artificial_bedrock",
     "unit_operations:arc_silicon_carbide",
     "unit_operations:arc_special_steel",
     "unit_operations:mill_sic_whisker",
     "unit_operations:mill_special_steel_binder",
     "unit_operations:mix_composite_feed",
     "unit_operations:press_compact",
     "unit_operations:sinter_composite_billet",
     "unit_operations:sinter_special_steel"
    ]
   },
   "pos": {
    "col": 15,
    "row": 1
   }
  },
  {
   "id": "molecular_reassembly",
   "title": "分子重组仪",
   "sub": "人工下界之星 · 点石成金 · 铱兜底",
   "brief": "分子重组仪：掺钕激光玻璃棒×1 +钨锭×2 +氢 2000 +氩 1000 → 人工下界之星×1",
   "key": "掺钕激光玻璃棒（直拉单晶炉：氧化钕 + 熔融石英）+ 钨锭 + 氢 / 氩",
   "stage": "P4",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "tier_1um",
    "crystal_puller",
    "zone_refiner",
    "melting_furnace",
    "chemical_engineering",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:neodymium_oxide",
    "itemName": "氧化钕"
   },
   "unlock": {
    "machine": "molecular_reassembler",
    "machineName": "分子重组仪",
    "recipes": [
     "unit_operations:craft_machine_console_molecular_reassembler",
     "unit_operations:reassemble_gold",
     "unit_operations:reassemble_iridium",
     "unit_operations:synthesize_artificial_star"
    ]
   },
   "pos": {
    "col": 15,
    "row": 0
   }
  },
  {
   "id": "void_distillation",
   "title": "虚空蒸馏塔",
   "sub": "虚空相分馏 · 星馏分 / 息馏分 / 釜残",
   "brief": "虚空蒸馏塔：人工下界之星 → 虚空星馏分 2000 mB +釜残 250 mB",
   "key": "人工下界之星（分子重组仪）+ 仿生龙息（稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽，化学池）",
   "stage": "P4",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "tier_1um",
    "molecular_reassembly",
    "chemical_engineering",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:rare_earth_phosphor",
    "itemName": "稀土荧光粉"
   },
   "unlock": {
    "machine": "void_distillation_tower",
    "machineName": "虚空蒸馏塔",
    "recipes": [
     "unit_operations:craft_machine_console_void_distillation_tower",
     "unit_operations:distill_bionic_breath",
     "unit_operations:distill_vanilla_breath_emergency",
     "unit_operations:distill_vanilla_star_emergency",
     "unit_operations:distill_void_star",
     "unit_operations:make_bionic_dragon_breath",
     "unit_operations:reflux_void_residue"
    ]
   },
   "pos": {
    "col": 16,
    "row": 0
   }
  },
  {
   "id": "bedrock_foundry",
   "title": "基岩合金熔铸炉",
   "sub": "液态下界合金 · 基岩合金浸渍熔铸",
   "brief": "基岩合金熔铸炉：熔 远古残骸 / 下界合金碎片 / 下界合金锭 → 液态下界合金",
   "key": "人工基岩（超固态聚合场）+ 人工下界之星（分子重组仪）+ 虚空星馏分 / 虚空息馏分（虚空蒸馏塔）",
   "stage": "P4",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "super_solid_aggregation",
    "void_distillation",
    "melting_furnace",
    "vacuum_arc_furnace"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:hard_phase_blend",
    "itemName": "硬质相复合粉"
   },
   "unlock": {
    "machine": "bedrock_foundry",
    "machineName": "基岩合金熔铸炉",
    "recipes": [
     "unit_operations:craft_machine_console_bedrock_foundry",
     "unit_operations:cast_bedrock_alloy",
     "unit_operations:melt_liquid_netherite_debris",
     "unit_operations:melt_liquid_netherite_ingot",
     "unit_operations:melt_liquid_netherite_scrap"
    ]
   },
   "pos": {
    "col": 17,
    "row": 1
   }
  },
  {
   "id": "spatial_compressor",
   "title": "空间压缩工厂",
   "sub": "9 → 1 空间压块 · 物流奇观",
   "brief": "空间压缩工厂：9 基岩合金锭 +虚空息馏分 100 mB → 基岩合金块，反向解压",
   "key": "基岩合金锭（熔铸炉）+ 虚空息馏分（虚空蒸馏塔）",
   "stage": "P4",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "bedrock_foundry",
    "void_distillation"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:bedrock_alloy_ingot",
    "itemName": "基岩合金锭"
   },
   "unlock": {
    "machine": "spatial_compressor",
    "machineName": "空间压缩工厂",
    "recipes": [
     "unit_operations:craft_machine_console_spatial_compressor",
     "unit_operations:spatial_compress_bedrock_alloy_block",
     "unit_operations:spatial_compress_gold_block",
     "unit_operations:spatial_compress_iron_block",
     "unit_operations:spatial_decompress_bedrock_alloy_block",
     "unit_operations:spatial_decompress_gold_block",
     "unit_operations:spatial_decompress_iron_block"
    ]
   },
   "pos": {
    "col": 18,
    "row": 0
   }
  },
  {
   "id": "bedrock_forge",
   "title": "基岩合金锻造台",
   "sub": "终局装备 · 9 件锻造",
   "brief": "基岩合金锻造台：锻造 9 件装备，每件追加特种钢件",
   "key": "基岩合金锭（熔铸炉）+ 基岩合金块（空间压缩工厂）+ 特种钢件（车床）+ 1μm 芯片 / 控制电路板（tier_1um）",
   "stage": "P4",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "bedrock_foundry",
    "spatial_compressor"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:bedrock_alloy_ingot",
    "itemName": "基岩合金锭"
   },
   "unlock": {
    "machine": "bedrock_forge",
    "machineName": "基岩合金锻造台",
    "recipes": [
     "unit_operations:craft_machine_console_bedrock_forge",
     "unit_operations:bedrock_gold_composite",
     "unit_operations:fab_craft_quantum_control_core",
     "unit_operations:fab_craft_self_check_shield_module",
     "unit_operations:forge_bedrock_axe",
     "unit_operations:forge_bedrock_boots",
     "unit_operations:forge_bedrock_chestplate",
     "unit_operations:forge_bedrock_helmet",
     "unit_operations:forge_bedrock_hoe",
     "unit_operations:forge_bedrock_leggings",
     "unit_operations:forge_bedrock_pickaxe",
     "unit_operations:forge_bedrock_shovel",
     "unit_operations:forge_bedrock_sword",
     "unit_operations:lathe_special_steel_part"
    ]
   },
   "pos": {
    "col": 19,
    "row": 0
   }
  },
  {
   "id": "filter_press",
   "title": "板框压滤机",
   "sub": "板框压滤 · 稀土浸出液固液分离",
   "brief": "板框压滤机把稀土浸出液固液分离成滤液与滤饼：1000 mB 稀土浸出液 +滤布 ×1 → 80…",
   "key": "滤布 + 稀土浸出液（化学池浸出）",
   "stage": "P1",
   "branch": "metal",
   "rank": 2,
   "root": false,
   "prereq": [
    "chemical_engineering",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 60,
    "item": "unit_operations:filter_cloth",
    "itemName": "滤布"
   },
   "unlock": {
    "machine": "filter_press",
    "machineName": "板框压滤机",
    "recipes": [
     "unit_operations:craft_machine_console_filter_press",
     "unit_operations:re_filter_press"
    ]
   },
   "pos": {
    "col": 4,
    "row": 7
   }
  },
  {
   "id": "thermal_power",
   "title": "火力发电机组",
   "sub": "燃煤 / 岩浆发电 · 8,192 FE/t",
   "brief": "火力发电机组把可烧物品与 Create Addition liquid_burning 液体燃…",
   "key": "石墨电极 + 控制电路板；煤炭 / 煤炭块 / 岩浆发电，蓝口出 8192 FE/t",
   "stage": "P2",
   "branch": "metal",
   "rank": 3,
   "root": false,
   "prereq": [
    "melting_furnace",
    "chemical_engineering",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 8,
    "fe": 8000,
    "seconds": 75,
    "item": "unit_operations:graphite_electrode",
    "itemName": "石墨电极"
   },
   "unlock": {
    "machine": "thermal_power_unit",
    "machineName": "火力发电机组",
    "recipes": [
     "unit_operations:craft_machine_console_thermal_power_unit"
    ]
   },
   "pos": {
    "col": 6,
    "row": 8
   }
  },
  {
   "id": "lead_acid_storage",
   "title": "铅酸蓄电池",
   "sub": "Pb / PbO₂ / H₂SO₄ · 最早可充",
   "brief": "Pb / PbO₂ / H₂SO₄ · 最早可充",
   "key": "化学工程 + 浸出槽 → 基础铅/玻璃/纤维 → 廉价起步电池",
   "stage": "P1",
   "branch": "chem",
   "rank": 2,
   "root": false,
   "prereq": [
    "chemical_engineering",
    "leaching_vat"
   ],
   "cost": {
    "cards": 4,
    "fe": 3000,
    "seconds": 40,
    "item": "unit_operations:lead_acid_battery",
    "itemName": "铅酸蓄电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:chem_lead_oxide",
     "unit_operations:mix_lead_acid_battery"
    ]
   },
   "pos": {
    "col": 3,
    "row": 2
   }
  },
  {
   "id": "sodium_ion_storage",
   "title": "钠离子电池",
   "sub": "Na(Ni,Fe,Mn)O₂ / 硬碳 · 无锂无钴",
   "brief": "Na(Ni,Fe,Mn)O₂ / 硬碳 · 无锂无钴",
   "key": "铅酸蓄电池 + 烧结炉 → 无锂无钴钠电链（水系电芯，低档免深链）",
   "stage": "P2",
   "branch": "chem",
   "rank": 4,
   "root": false,
   "prereq": [
    "lead_acid_storage",
    "sintering_furnace"
   ],
   "cost": {
    "cards": 8,
    "fe": 10000,
    "seconds": 75,
    "item": "unit_operations:sodium_ion_battery",
    "itemName": "钠离子电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:cell_sodium_ion",
     "unit_operations:chem_battery_electrolyte",
     "unit_operations:chem_dmc",
     "unit_operations:chem_sodium_carbonate",
     "unit_operations:craft_sodium_ion_battery",
     "unit_operations:sinter_hard_carbon",
     "unit_operations:sinter_sodium_cathode"
    ]
   },
   "pos": {
    "col": 7,
    "row": 5
   }
  },
  {
   "id": "lfp_blade_storage",
   "title": "磷酸铁锂刀片电池",
   "sub": "LiFePO₄ 刀片长电芯 · CTP 无模组",
   "brief": "磷酸铁锂刀片电池",
   "key": "钠离子电池 + 焙烧回转窑 + 电解 → 铁 + 锂（锂辉石酸焙烧法）→ 刀片电芯",
   "stage": "P3",
   "branch": "chem",
   "rank": 4,
   "root": false,
   "prereq": [
    "sodium_ion_storage",
    "roasting_kiln",
    "electrolysis"
   ],
   "cost": {
    "cards": 14,
    "fe": 22000,
    "seconds": 125,
    "item": "unit_operations:lfp_blade_battery",
    "itemName": "磷酸铁锂刀片电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:cell_lfp_blade",
     "unit_operations:chem_iron_phosphate",
     "unit_operations:chem_lithium_carbonate",
     "unit_operations:chem_lithium_sulfate",
     "unit_operations:craft_lfp_blade_battery",
     "unit_operations:electro_aluminum",
     "unit_operations:ore_spodumene_crush",
     "unit_operations:press_aluminum_foil",
     "unit_operations:roast_spodumene",
     "unit_operations:sinter_lfp_cathode",
     "unit_operations:spodumene_wash"
    ]
   },
   "pos": {
    "col": 8,
    "row": 4
   }
  },
  {
   "id": "ncm_4680_storage",
   "title": "三元锂电池",
   "sub": "NCM811 + 硅碳负极 · 4680",
   "brief": "NCM811 + 硅碳负极 · 4680",
   "key": "磷酸铁锂刀片电池 + 烧结炉 + 有机化工 → NCM811 高镍链 + 硅碳 + 特殊钢 5×5 封装",
   "stage": "P3",
   "branch": "chem",
   "rank": 5,
   "root": false,
   "prereq": [
    "lfp_blade_storage",
    "sintering_furnace",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 24,
    "fe": 44000,
    "seconds": 220,
    "item": "unit_operations:ncm_4680_battery",
    "itemName": "三元锂电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:cell_ncm_4680",
     "unit_operations:chem_lithium_hydroxide",
     "unit_operations:chem_ncm_precursor",
     "unit_operations:craft_ncm_4680_battery",
     "unit_operations:sinter_ncm_cathode",
     "unit_operations:sinter_sic_anode"
    ]
   },
   "pos": {
    "col": 9,
    "row": 4
   }
  },
  {
   "id": "solid_state_storage",
   "title": "固态电池",
   "sub": "LATP 陶瓷固态电解质 + 硅碳",
   "brief": "LATP 陶瓷固态电解质 + 硅碳",
   "key": "三元锂电池 + 超固态物质聚合场 → LATP 陶瓷固态电解质 + 固态电芯 5×5 封装",
   "stage": "P4",
   "branch": "chem",
   "rank": 6,
   "root": false,
   "prereq": [
    "ncm_4680_storage",
    "sintering_furnace",
    "super_solid_aggregation"
   ],
   "cost": {
    "cards": 38,
    "fe": 76000,
    "seconds": 360,
    "item": "unit_operations:solid_state_battery",
    "itemName": "固态电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:cell_solid_state",
     "unit_operations:chem_latp",
     "unit_operations:craft_solid_state_battery"
    ]
   },
   "pos": {
    "col": 16,
    "row": 1
   }
  },
  {
   "id": "supercapacitor_storage",
   "title": "超级电容器",
   "sub": "活性炭 / LiPF₆-DMC · 功率之王",
   "brief": "活性炭 / LiPF₆-DMC · 功率之王",
   "key": "固态电池 + 锂硫电池 + 超固态物质聚合场 → 活性炭双电层 + 特殊钢 5×5 封装（终局高门槛）",
   "stage": "P4",
   "branch": "chem",
   "rank": 6,
   "root": false,
   "prereq": [
    "solid_state_storage",
    "lfp_blade_storage",
    "super_solid_aggregation",
    "li_s_storage"
   ],
   "cost": {
    "cards": 64,
    "fe": 150000,
    "seconds": 620,
    "item": "unit_operations:supercapacitor",
    "itemName": "超级电容器"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:cell_supercap",
     "unit_operations:chem_activated_carbon",
     "unit_operations:craft_supercapacitor"
    ]
   },
   "pos": {
    "col": 18,
    "row": 1
   }
  },
  {
   "id": "nimh_storage",
   "title": "镍氢电池",
   "sub": "储氢合金 / 水基电解液 · 耐过充",
   "brief": "储氢合金 / 水基电解液 · 耐过充",
   "key": "铅酸蓄电池 + 镍/锰/铁 → 储氢合金 → 早期镍氢电池",
   "stage": "P1",
   "branch": "chem",
   "rank": 3,
   "root": false,
   "prereq": [
    "lead_acid_storage"
   ],
   "cost": {
    "cards": 6,
    "fe": 6000,
    "seconds": 55,
    "item": "unit_operations:nimh_battery",
    "itemName": "镍氢电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:chem_hydrogen_storage_alloy",
     "unit_operations:mix_nimh_battery"
    ]
   },
   "pos": {
    "col": 4,
    "row": 9
   }
  },
  {
   "id": "lco_storage",
   "title": "钴酸锂电池",
   "sub": "LiCoO₂ / 18650 蓝钢壳 · 高能量密度",
   "brief": "LiCoO₂ / 18650 蓝钢壳 · 高能量密度",
   "key": "磷酸铁锂刀片电池 + 钴/锂 → 钴酸锂 → 18650 钴酸锂电池",
   "stage": "P3",
   "branch": "chem",
   "rank": 5,
   "root": false,
   "prereq": [
    "lfp_blade_storage",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 12,
    "fe": 18000,
    "seconds": 105,
    "item": "unit_operations:lco_18650_battery",
    "itemName": "钴酸锂电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:cell_lco_18650",
     "unit_operations:chem_lco_cathode",
     "unit_operations:craft_lco_18650_battery"
    ]
   },
   "pos": {
    "col": 9,
    "row": 3
   }
  },
  {
   "id": "li_s_storage",
   "title": "锂硫电池",
   "sub": "硫碳复合正极 + 锂箔负极 · 高能量密度",
   "brief": "硫碳复合正极 + 锂箔负极 · 高能量密度",
   "key": "固态电池 + 超固态物质聚合场 → 锂硫电芯 5×5 封装（P4 高门槛）",
   "stage": "P4",
   "branch": "chem",
   "rank": 6,
   "root": false,
   "prereq": [
    "solid_state_storage",
    "super_solid_aggregation",
    "organic_chemicals"
   ],
   "cost": {
    "cards": 56,
    "fe": 120000,
    "seconds": 520,
    "item": "unit_operations:li_s_battery",
    "itemName": "锂硫电池"
   },
   "unlock": {
    "machine": "",
    "machineName": "",
    "recipes": [
     "unit_operations:cell_li_s",
     "unit_operations:chem_lithium_foil",
     "unit_operations:chem_sulfur_carbon_cathode",
     "unit_operations:craft_li_s_battery"
    ]
   },
   "pos": {
    "col": 17,
    "row": 0
   }
  },
  {
   "id": "fuel_cell_power",
   "title": "氢氧燃料电池发电机组",
   "sub": "H₂ + O₂ → 水 + 电 · 16,384 FE/t",
   "brief": "氢氧燃料电池发电机组是统一暖瓷满铺底座 +开放设备的 PEMFC 电站：只吃 unit_ope…",
   "key": "石墨电极 + 控制电路板；H₂ + O₂ 2:1 产水 + 16,384 FE/t（128 SU · 双气口）",
   "stage": "P3",
   "branch": "gas",
   "rank": 5,
   "root": false,
   "prereq": [
    "thermal_power",
    "steam_reformer",
    "cryo_air_tower",
    "electrolysis"
   ],
   "cost": {
    "cards": 12,
    "fe": 16000,
    "seconds": 120,
    "item": "unit_operations:graphite_electrode",
    "itemName": "石墨电极"
   },
   "unlock": {
    "machine": "fuel_cell_plant",
    "machineName": "氢氧燃料电池发电机组",
    "recipes": [
     "unit_operations:craft_machine_console_fuel_cell_plant"
    ]
   },
   "pos": {
    "col": 8,
    "row": 3
   }
  },
  {
   "id": "solar_power",
   "title": "太阳能光伏电站",
   "sub": "光伏棚 · 峰值 65,536 FE/t · 棚下作物 ×2",
   "brief": "太阳能光伏电站是四角柱水平平顶光伏棚：y=0 四角柱脚 4 格、y=1..2 四角 v5s_s…",
   "key": "硅片（切片机）+ 控制电路板；光伏棚峰值 65,536 FE/t（24h 均摊 16,384 · 棚下作物 ×2）",
   "stage": "P3",
   "branch": "metal",
   "rank": 6,
   "root": false,
   "prereq": [
    "fuel_cell_power",
    "crystal_puller",
    "tier_10um",
    "polisher"
   ],
   "cost": {
    "cards": 16,
    "fe": 24000,
    "seconds": 150,
    "item": "unit_operations:silicon_wafer",
    "itemName": "硅片"
   },
   "unlock": {
    "machine": "solar_pv_plant",
    "machineName": "太阳能光伏电站",
    "recipes": [
     "unit_operations:craft_machine_console_solar_pv_plant"
    ]
   },
   "pos": {
    "col": 12,
    "row": 1
   }
  }
 ]
};
