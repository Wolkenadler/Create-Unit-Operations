# -*- coding: utf-8 -*-
"""
工具/console_craft_defs.py —— 45 条机器中控台（craft_machine_console_*）配方的唯一真值源
（2026-12-29 配方审计与改进）。
（2026-12-31：基岩合金锻造台机器/中控台移除，`bedrock_forge` 条目随之移除，46 → 45 条。）
（2026-12-31：金属链优化，熔铸炉整机/中控台移除，`melting_furnace` 条目随之移除，45 → 44 条。）
（2026-12-31：发酵浸取罐新增，`fermenter` 条目加入，44 → 45 条。）

背景
----
改造前 46 条中控台全部是同一 `create:mechanical_crafting` 图案 `SCS / PHP / MAM`，
S=显示屏、C=铜板、P=控制电路板（启动链 4 条为电子管）、H=机柜饰面、M=特征料、A=辅料，
且 `thermal_power_unit` 与 `vacuum_arc_furnace` 两条完全同签名（H=brick、M=石墨电极），
JEI/游戏内混成一团、只能出其中一个。改造口径（2026-12-29 用户反馈）：

  * 保留 recipe id `craft_machine_console_<machine>`（研究树 unlock.recipes 原样命中）；
  * 每条中控台彼此可区分：独特图案（机械合成）/ 独特起始料 + 独特装配步骤（序列装配）；
  * 简单 / 前期机器保留 `create:mechanical_crafting`（现 22 条，含新增 fermenter；原 22 条含已移除的 melting_furnace），但图案 + 特征料各有辨识度；
  * 多工序电子终端与后期复杂终端改 `create:sequenced_assembly`（现 23 条，原 24 条含已移除的 bedrock_forge），
    步骤用 Create 原生 deploying / pressing / filling；全部 loops=1，
    且单条 sequence 步数 ≤7、总步骤数 len(sequence)×loops ≤7（用户要求：序列装配不要超过 7 步）；
  * 序列装配的 transitional item 用已注册、且当前没有任何配方产出或消耗的
    `unit_operations:machine_base_assembly`（基础总成）—— 不引入不存在物品、不与任何
    真实产物冲突（旧加工中心遗留件，现作为「中控台总成（未完成）」占位）；
  * 每条 sequenced_assembly 的起始 `ingredient` 互不相同（现 23 条 23 个不同物品），
    避免 Create 在「同起始料 + 同首步」时按配方列表顺序抢匹配；
  * 材料只用已注册物品：`unit_operations:` 见 assets/.../models/item/*.json；
    `create:` / `createaddition:` 见两个 jar；`minecraft:` 原版。
    尽量沿用改造前各机特征料 / 辅料（保持研究前置与门禁语义），新增料取本机或更早阶段产物
    （如 spin_coater 补光刻胶、真空电弧炉补钛海绵、烧结炉补石墨粉）。

统计（改造前 → 改造后）
----------------------
  create:mechanical_crafting 46 → 22
  create:sequenced_assembly    0 → 24
  重复签名（type+ingredients） 1 组（thermal_power_unit ≡ vacuum_arc_furnace）→ 0
  每条中控台唯一对应一台机器：46 / 46

2026-12-31 移除 bedrock_forge 中控台后：45 条 = 22 条 create:mechanical_crafting + 23 条 create:sequenced_assembly；
2026-12-31 金属链优化移除熔铸炉中控台后：44 条 = 21 条 create:mechanical_crafting + 23 条 create:sequenced_assembly；
2026-12-31 发酵浸取罐中控台加入后：45 条 = 22 条 create:mechanical_crafting + 23 条 create:sequenced_assembly；
每条中控台仍唯一对应一台机器：45 / 45。

本模块只提供纯数据 + 构建函数，不直接写盘；写盘由 工具/gen_console_recipes.py 以及
各专属生成器（gen_metallurgy_recipes / gen_machining_recipes / gen_endgame_machine_recipes /
gen_thermal_power_recipes / gen_fuel_cell_plant_recipes / gen_solar_pv_plant_recipes /
gen_design84_recipes）统一调用 build_console()，保证任何入口重跑都得到同一份 JSON。
"""

NS = "unit_operations:"
MC = "minecraft:"

# 序列装配过渡件：已注册（ModItems.MACHINE_BASE_ASSEMBLY），无任何配方产出/消耗（不冲突）。
TRANSITIONAL = NS + "machine_base_assembly"

# 常用件
SCREEN = NS + "v4_screen"
PCB = NS + "control_pcb"
TUBE = "create:electron_tube"
COPPER = "create:copper_sheet"
IRON = "create:iron_sheet"
PRECISION = "create:precision_mechanism"
CAB = NS + "v4_cabinet"
CAB_BRICK = NS + "v4_cabinet_brick"
CAB_STEEL = NS + "v4_cabinet_steel"


# ═══════════════════════════════════════════════════════════════════════════
# 一、机械合成（22 条）：简单 / 前期 / 重工业机器（含 2026-12-31 新增 fermenter）
#    每条 pattern 两两不同；关键字母含义按机变化（见各条 key）。
# ═══════════════════════════════════════════════════════════════════════════
MECH = {
    # ── P0 起步链（4 条：P 位 = 电子管，不吃 control_pcb）──
    "arc_furnace": {
        # 2026-12-30 配方审计：X 由 graphite_electrode（烧结炉产物）改为 graphite_powder
        # （石墨片岩粉碎即得，零研究可得），避免删掉 Create 压实双写后电弧炉中控台自锁。
        "pattern": ["XSX", "HPH", "CYC"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": TUBE, "C": COPPER,
            "X": NS + "graphite_powder", "Y": NS + "v4_crucible",
        },
    },
    "leaching_vat": {
        "pattern": ["XHX", "CYC", "SPS"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": TUBE, "C": COPPER,
            "X": MC + "calcite", "Y": IRON,
        },
    },
    "lathe": {
        "pattern": ["XSH", "CYC", "PXS"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": TUBE, "C": COPPER,
            "X": "create:shaft", "Y": "create:andesite_alloy",
        },
    },
    "machine_tool": {
        "pattern": ["SHX", "YPY", "CXS"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": TUBE, "C": COPPER,
            "X": NS + "spindle_unit", "Y": IRON,
        },
    },
    # ── 冶金 5 台（砖柜体，重工业三件套：耐火/炉渣/滤布；原 6 台，熔铸炉 2026-12-31 移除）──
    "roasting_kiln": {
        "pattern": ["XSH", "CYC", "PSP"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": PCB, "C": COPPER,
            "X": NS + "refractory_clay", "Y": IRON,
        },
    },
    "vacuum_arc_furnace": {
        "pattern": ["XSH", "PYP", "CSC"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": PCB, "C": COPPER,
            "X": NS + "titanium_sponge", "Y": IRON,
        },
    },
    "sintering_furnace": {
        "pattern": ["SXS", "HYH", "CPC"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": PCB, "C": COPPER,
            "X": NS + "graphite_powder", "Y": NS + "acid_resistant_brick",
        },
    },
    "filter_press": {
        "pattern": ["XHX", "SPS", "CYC"],
        "key": {
            "S": SCREEN, "H": CAB_BRICK, "P": PCB, "C": COPPER,
            "X": NS + "filter_cloth", "Y": IRON,
        },
    },
    # ── 芯片链「机械型」5 台（区域熔炼 / 切片 / 抛光 / 清洗 / 贴膜）──
    "zone_refiner": {
        "pattern": ["SHS", "XPX", "CYC"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "high_purity_copper_ingot", "Y": NS + "v4_crucible",
        },
    },
    "wafer_saw": {
        "pattern": ["SXS", "HPH", "CYC"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "high_purity_iron_ingot", "Y": PRECISION,
        },
    },
    "polisher": {
        "pattern": ["SHS", "XPY", "CYC"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "alumina", "Y": PRECISION,
        },
    },
    "clean_station": {
        "pattern": ["XHS", "CYC", "PSP"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "boric_acid", "Y": PRECISION,
        },
    },
    "pellicle_station": {
        "pattern": ["SHX", "YPY", "XCS"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "pellicle", "Y": PRECISION,
        },
    },
    "sorting_table": {
        "pattern": ["SXS", "HYH", "PCP"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "solder_ingot", "Y": NS + "high_purity_copper_ingot",
        },
    },
    "magnetic_press": {
        # 2026-12-31 配方审计（task-84）：X/Y/H 改用 P1 可得的电子管 / 铁板 / 普通机柜，图案不变。
        "pattern": ["XHY", "SPS", "CYC"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": TUBE, "Y": IRON,
        },
    },
    # ── 气体 / 化工 / 发电辅助（机械型 6 台）──
    "atmosphere_collector": {
        "pattern": ["XSH", "CYC", "PPS"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": "create:propeller", "Y": IRON,
        },
    },
    "bottling_station": {
        "pattern": ["SHX", "CYC", "PSP"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "gas_bottle", "Y": IRON,
        },
    },
    "fermenter": {
        # 2026-12-31：发酵浸取罐（chem · P2 · 加热发酵浸取）—— 中心螺旋桨（搅拌），
        # 顶部液体管道（进料/排液），搪瓷机柜 + 双屏 + 铜板 + 控制电路板。
        "pattern": ["SFS", "HYH", "CPC"],
        "key": {
            "S": SCREEN, "F": "create:fluid_pipe", "H": CAB,
            "Y": "create:propeller", "C": COPPER, "P": PCB,
        },
    },
    "gas_mixer": {
        "pattern": ["XHY", "CPC", "SYS"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "gas_valve", "Y": NS + "gas_bottle",
        },
    },
    "cryo_air_tower": {
        "pattern": ["S   S", " X X ", " HPH ", " Y Y ", "  C  "],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "alumina", "Y": NS + "borosilicate_glass",
        },
    },
    "steam_reformer": {
        # 2026-12-31 配方审计（task-84）：X 石墨电极 → 石墨粉（P1 可得），图案不变。
        "pattern": ["XFS", "HPC", "SYF"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "graphite_powder", "Y": NS + "v4_crucible",
            "F": "create:fluid_pipe",
        },
    },
    "ozone_generator": {
        "pattern": ["HSX", "CYC", "PSP"],
        "key": {
            "S": SCREEN, "H": CAB, "P": PCB, "C": COPPER,
            "X": NS + "v4_electrode", "Y": NS + "borosilicate_glass",
        },
    },
}


# ═══════════════════════════════════════════════════════════════════════════
# 二、序列装配（23 条）：多工序电子终端 + 后期复杂终端（原 24 条，2026-12-31 移除 bedrock_forge）
#    每条 = 唯一起始料 + 装配序列（deploy / press / fill）。
#    步骤统一语法：
#      ("deploy", item)              部署一件物品
#      ("press",)                    压印一步
#      ("fill", fluid, amount)       注液（neoforge:single）
#      ("cut",)                      锯切一步（含 processing_time=100）
# ═══════════════════════════════════════════════════════════════════════════
SEQ = {
    # ── 芯片链电子终端（14 条，loops=1）──
    "crystal_puller": {
        "ingredient": NS + "purified_silicon_ingot",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "stainless_steel_ingot"),  # task-84：镍基高温合金(P3) → 不锈钢锭(P2)
            ("deploy", PCB), ("press",),
        ],
    },
    "spin_coater": {
        "ingredient": NS + "v4_platter",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", PRECISION), ("deploy", NS + "photoresist"),
            ("deploy", PCB), ("press",),
        ],
    },
    "develop_station": {
        "ingredient": NS + "borosilicate_glass",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN), ("deploy", PRECISION),
            ("fill", NS + "sodium_hydroxide_solution", 250),
            ("deploy", PCB), ("press",),
        ],
    },
    "inspect_station": {
        "ingredient": "create:polished_rose_quartz",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", PRECISION), ("deploy", PCB), ("press",),
        ],
    },
    "mask_writer": {
        "ingredient": NS + "steel_ingot",  # task-84：起始料钨锭(P3) → 钢锭(P2)
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "reticle_10um"), ("deploy", TUBE),
            ("deploy", PCB), ("press",),
        ],
    },
    "die_attacher": {
        "ingredient": NS + "v4_hotplate",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", PRECISION), ("deploy", PCB), ("press",),
        ],
    },
    "wire_bonder": {
        "ingredient": NS + "v4_stage",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "bond_wire"), ("deploy", PCB), ("press",),
        ],
    },
    "package_station": {
        "ingredient": NS + "v4_press_head",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "molding_compound"), ("deploy", PCB), ("press",),
        ],
    },
    "tester": {
        "ingredient": PRECISION,
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", "createaddition:gold_wire"), ("deploy", PCB), ("press",),
        ],
    },
    "furnace_station": {
        "ingredient": NS + "clean_wafer",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "nickel_superalloy_ingot"),
            ("deploy", PCB), ("press",),
        ],
    },
    "etch_station": {
        "ingredient": NS + "silicon_wafer",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "high_purity_copper_ingot"),
            ("fill", NS + "sulfuric_acid", 250),
            ("deploy", PCB), ("press",),
        ],
    },
    "strip_station": {
        "ingredient": NS + "polished_wafer",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "high_purity_copper_ingot"),
            ("fill", "minecraft:water", 250),
            ("deploy", PCB), ("press",),
        ],
    },
    "sputter_station": {
        "ingredient": NS + "titanium_ingot",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "cleaned_substrate"),
            ("deploy", PCB), ("press",),
        ],
    },
    "cvd_furnace": {
        "ingredient": NS + "graphite_electrode",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "purified_silicon_ingot"),
            ("deploy", PCB), ("press",),
        ],
    },
    # ── 发电 / 化工后期终端（4 条；全部 loops=1，总步数 ≤7）──
    "thermal_power_unit": {
        "ingredient": CAB_BRICK,
        "loops": 1,
        "steps": [
            ("deploy", SCREEN), ("deploy", NS + "graphite_electrode"),
            ("deploy", IRON), ("deploy", PCB), ("press",),
        ],
    },
    "fuel_cell_plant": {
        "ingredient": CAB_STEEL,
        "loops": 1,
        "steps": [
            ("deploy", SCREEN), ("deploy", NS + "graphite_electrode"),
            ("deploy", IRON), ("deploy", PCB), ("press",),
        ],
    },
    "solar_pv_plant": {
        "ingredient": NS + "monocrystal_silicon_ingot",
        "loops": 1,
        "steps": [
            ("deploy", CAB_STEEL), ("deploy", SCREEN),
            ("deploy", NS + "silicon_wafer"),
            ("deploy", PCB), ("press",),
        ],
    },
    "ammonia_synthesis_tower": {
        "ingredient": NS + "high_purity_iron_ingot",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "stainless_steel_ingot"),  # task-84：镍基高温合金(P3) → 不锈钢锭(P2)
            ("deploy", PCB), ("press",),
        ],
    },
    # ── 终局 5 台（全部 loops=1，总步数 ≤7；原 6 台，2026-12-31 移除 bedrock_forge）──
    "aggregation_field": {
        "ingredient": NS + "hard_phase_blend",
        "loops": 1,
        "steps": [
            ("deploy", CAB_STEEL), ("deploy", SCREEN),
            ("deploy", NS + "tungsten_carbide"),
            ("deploy", PCB), ("press",),
        ],
    },
    "molecular_reassembler": {
        "ingredient": NS + "nd_laser_rod",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "quartz_resonator"),
            ("deploy", PCB), ("press",),
        ],
    },
    "void_distillation_tower": {
        "ingredient": NS + "rare_earth_phosphor",
        "loops": 1,
        "steps": [
            ("deploy", CAB), ("deploy", SCREEN),
            ("deploy", NS + "quartz_resonator"),
            ("deploy", PCB), ("press",),
        ],
    },
    "bedrock_foundry": {
        "ingredient": NS + "tungsten_carbide",
        "loops": 1,
        "steps": [
            ("deploy", CAB_BRICK), ("deploy", SCREEN),
            ("deploy", NS + "hard_phase_blend"),
            ("deploy", PCB), ("press",),
        ],
    },
    "spatial_compressor": {
        "ingredient": NS + "bedrock_alloy_ingot",
        "loops": 1,
        "steps": [
            ("deploy", CAB_STEEL), ("deploy", SCREEN),
            ("deploy", PRECISION), ("deploy", PCB), ("press",),
        ],
    },
}

ALL_MIDS = sorted(set(MECH) | set(SEQ))


# ═══════════════════════════════════════════════════════════════════════════
# 三、构建 JSON
# ═══════════════════════════════════════════════════════════════════════════

def _deploy(item):
    return {
        "type": "create:deploying",
        "ingredients": [{"item": TRANSITIONAL}, {"item": item}],
        "results": [{"id": TRANSITIONAL}],
    }


def _press():
    return {
        "type": "create:pressing",
        "ingredients": [{"item": TRANSITIONAL}],
        "results": [{"id": TRANSITIONAL}],
    }


def _fill(fluid, amount):
    return {
        "type": "create:filling",
        "ingredients": [
            {"item": TRANSITIONAL},
            {"type": "neoforge:single", "amount": amount, "fluid": fluid},
        ],
        "results": [{"id": TRANSITIONAL}],
    }


def _cut():
    return {
        "type": "create:cutting",
        "ingredients": [{"item": TRANSITIONAL}],
        "results": [{"id": TRANSITIONAL}],
        "processing_time": 100,
    }


def build_console(mid):
    """返回中控台 craft_machine_console_<mid> 的配方 JSON dict（确定性键序）。"""
    if mid in MECH:
        spec = MECH[mid]
        key = {ch: {"item": spec["key"][ch]} for ch in sorted(spec["key"])}
        return {
            "type": "create:mechanical_crafting",
            "accept_mirrored": False,
            "category": "misc",
            "key": key,
            "pattern": list(spec["pattern"]),
            "result": {"count": 1, "id": NS + "machine_console_" + mid},
            "show_notification": False,
        }
    if mid in SEQ:
        spec = SEQ[mid]
        seq = []
        for step in spec["steps"]:
            kind = step[0]
            if kind == "deploy":
                seq.append(_deploy(step[1]))
            elif kind == "press":
                seq.append(_press())
            elif kind == "fill":
                seq.append(_fill(step[1], step[2]))
            elif kind == "cut":
                seq.append(_cut())
            else:
                raise ValueError("未知序列步骤: %r" % (step,))
        loops = int(spec["loops"])
        # 🔴 用户要求：序列装配不要超过 7 步 —— 单次 sequence ≤7 且 loops×步数 ≤7。
        if len(seq) > 7 or loops * len(seq) > 7:
            raise AssertionError("序列装配步数超限 %s: len(sequence)=%d × loops=%d（上限 7）"
                                 % (mid, len(seq), loops))
        return {
            "type": "create:sequenced_assembly",
            "ingredient": {"item": spec["ingredient"]},
            "loops": loops,
            "results": [{"count": 1, "id": NS + "machine_console_" + mid}],
            "sequence": seq,
            "transitional_item": {"id": TRANSITIONAL},
        }
    raise KeyError("未知中控台: %s" % mid)


def recipe_name(mid):
    return "craft_machine_console_" + mid


def console_ids():
    return list(ALL_MIDS)
