#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/新一系-氢氧燃料电池-设计B-20261229/gen_index.py
    —— 氢氧燃料电池发电机组 fuel_cell_plant · 设计 B（现代氢能 · 洁净科技实验室 / Clean Hydrogen Lab）
       单文件 HTML 预览 + _plan.md 生成器 · 紧凑版 7×4×4（与设计 A 紧凑版：预览/新一系-氢氧燃料电池-20261229/ 同 id /
       同 7×4×4 / 同 6 端口坐标朝向 / 同运行数值，只换设计语言）。

跑法（工程根目录）：
    python 预览/新一系-氢氧燃料电池-设计B-20261229/gen_index.py

产物（幂等；重复运行字节一致；只写本目录）：
    预览/新一系-氢氧燃料电池-设计B-20261229/index.html                单文件、0 外链、离线可开（设计预览 · 尚未实装）
    预览/新一系-氢氧燃料电池-设计B-20261229/_plan.md                  层图 / 端口 / 配平 / 研究 / 验证清单
    预览/新一系-氢氧燃料电池-设计B-20261229/_work/fuel_cell_plant/design.md
    预览/新一系-氢氧燃料电池-设计B-20261229/_work/fuel_cell_plant/out/fuel_cell_plant_*.png   （8 视角）
    预览/新一系-氢氧燃料电池-设计B-20261229/_work/fuel_cell_plant/out/parts/<pid>_3d.png / <pid>_faces.png

只读 src / 工具 / 其它预览（含设计 A 的渲染图，用于「设计语言 A vs B 对照」）；不跑 gradle / 部署 / commit。
数值来源：src/main/resources/data/unit_operations/recipe/{electrolysis_water,chlor_alkali,gas_reform_*,gas_air_collect}.json、
         src/main/java/com/rog/unit_operations/block/ThermalPowerBalance.java、
         src/main/java/com/rog/unit_operations/multiblock/{ThermalPowerSpec,MachineSpec,ModGasBlocks}.java、
         预览/储能电池-20261229/设计.md（T0–T8 九档 + CA 连接器）。
"""
import base64
import collections
import html
import io
import json
import math
import os
import re
import sys
from html.parser import HTMLParser

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SHARED = os.path.join(HERE, "_shared")
if SHARED not in sys.path:
    sys.path.insert(0, SHARED)
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import render as RD  # noqa: E402
import kit  # noqa: E402
import merge_preview as MP  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

MID = "fuel_cell_plant"
WORK = os.path.join(HERE, "_work", MID)
OUT = os.path.join(WORK, "out")
PARTS_OUT = os.path.join(OUT, "parts")
# 设计 A 套件目录（只读：取 A 的渲染图做「A vs B 对照」；本套件不写它，也不写 特色发电线路 独立页）
A_DIR = os.path.normpath(os.path.join(HERE, "..", "新一系-氢氧燃料电池-20261229"))
A_OUT = os.path.join(A_DIR, "_work", MID, "out")
LINEUP_PAGE_ZH = "预览/特色发电线路-20261229/index.html"

DATE = "2026-12-29"
TITLE = "工法 · 新一系 · 氢氧燃料电池发电机组 · 设计 B（紧凑版 · 现代洁净科技风）"
SIZE = (7, 4, 4)  # x0..6 / y0..3 / z0..3，正面朝南 z=3
N_SOLID = 55                     # 开放撬装：非空气 55 / 112 = 49.1%（≤55%，空气 57 = 50.9%）
N_TOTAL = 112
DEN_SOLID = 16384.0 / N_SOLID     # 297.89 FE/t/非空气格
DEN_BBOX = 16384.0 / N_TOTAL      # 146.29 FE/t/包围盒格

# ═══════════════════════════════════════════════════════════════════════════
# 端口规格（6 个接口；两 GAS 口同为 machine_gas_port，按端口格号区分 H₂ / O₂）
# ═══════════════════════════════════════════════════════════════════════════
PORT_META = {
    "CONTROLLER": dict(role="CONTROLLER", zh="中控台 K", block="machine_console_fuel_cell_plant",
                       pos=(3, 0, 3), face="S", face_zh="朝南", tok="K", color="#b3bdc3",
                       desc="正面居中基座 · 氢氧燃料电池发电机组中控台（专用 GUI：H₂/O₂/水三罐 + FE 缓冲 + 功率/效率示意 + 应力 RPM + 状态灯；护目镜与潜行空手右键报状态）"),
    "GAS_H2": dict(role="GAS", zh="氢气进 H₂", block="machine_gas_port",
                   pos=(1, 0, 0), face="N", face_zh="朝北", tok="GAS_H2", color="#34c7a8",
                   desc="背墙西侧基座 · 氢气进（只收 unit_operations:hydrogen；H₂ 罐 32,000 mB，只进不出）；与 O₂ 口同为 machine_gas_port，按端口格号区分"),
    "GAS_O2": dict(role="GAS", zh="氧气进 O₂", block="machine_gas_port",
                   pos=(5, 0, 0), face="N", face_zh="朝北", tok="GAS_O2", color="#3d9be9",
                   desc="背墙东侧基座 · 氧气进（只收 unit_operations:oxygen；O₂ 罐 16,000 mB，只进不出）；与 H₂ 口同为 machine_gas_port，按端口格号区分"),
    "FLUID_OUT": dict(role="FLUID_OUT", zh="副产水出", block="machine_fluid_port",
                      pos=(0, 0, 3), face="S", face_zh="朝南", tok="FLUID_OUT", color="#58b6e8",
                      desc="正面西端基座 · 副产水出（只出 minecraft:water；水罐 32,000 mB；满则「水满」停堆；可回送电解池闭环）"),
    "FE": dict(role="FE", zh="FE 出电", block="machine_fe_port",
               pos=(6, 0, 3), face="S", face_zh="朝南", tok="FE", color="#e6b450",
               desc="正面东端基座 · 纯输出（maxReceive=0；缓冲 128,000 FE；最大输出 16,384 FE/t；缓冲满 → 节流停堆）"),
    "STRESS": dict(role="STRESS", zh="应力输入", block="machine_stress_port",
                   pos=(0, 0, 1), face="W", face_zh="朝西", tok="STRESS", color="#9aa7b4",
                   desc="西侧基座 · 应力输入 128 SU（H₂/O₂ 循环泵 + 压缩机 + 冷却水泵；转速为 0 → 应力不足停堆）"),
}
PORT_ORDER = ["CONTROLLER", "GAS_H2", "GAS_O2", "FLUID_OUT", "FE", "STRESS"]
ROLE_OF = {k: PORT_META[k]["role"] for k in PORT_ORDER}
PORT_POS = {k: PORT_META[k]["pos"] for k in PORT_ORDER}
FACE_ARROW = {"N": "↑ 北", "E": "→ 东", "S": "↓ 南", "W": "← 西"}
FSTR2L = {"north": "N", "east": "E", "south": "S", "west": "W"}
FIN_ZH = {"porcelain": "冷白", "steel": "钛灰", "olive": "橄榄", "graphite": "石墨", "brick": "红砖"}
FACE_SUF = ("N", "E", "S", "W")

SPECIAL_BLOCK = {
    "fcp_core": "v5s_fcp_core", "fcp_ctrl": "v5s_fcp_ctrl", "fcp_balance": "v5s_fcp_balance",
}
OLD_SPECIAL_PARTS = ["fcp_stack", "fcp_manifold", "fcp_condenser", "fcp_inverter", "fcp_radiator"]
SPECIAL_BOX_ZH = {
    "fcp_core": ["深石墨底座（贴底 y=0）", "双极板叠片主体（满宽四向贴边）", "内收 2px 玻璃观察窗颈", "冷白顶板（满宽）", "左 H₂ 青绿快接凸台（贴顶 y=16）", "右 O₂ 天蓝快接凸台（贴顶 y=16）"],
    "fcp_ctrl": ["冷白柜体（x/z 内收 1px）", "顶风罩（贴顶 y=16）", "前凸显示门（贴 z=16）", "东侧接线盒（贴 x=16）"],
    "fcp_balance": ["主管体（正面内收 1px）", "左调压腔（H₂ 青绿，贴顶 y=16）", "右调压腔（O₂ 天蓝，贴顶 y=16）", "底部排凝短管（贴底 y=0）", "前凸双圆表门（贴 z=16）"],
}

# ═══════════════════════════════════════════════════════════════════════════
# 运行规格（设计值，待拍板 / 待实装）
# ═══════════════════════════════════════════════════════════════════════════
SPEC = dict(
    unit_fe=16, max_units=1024, max_fe=16384,
    h2_per_unit=2, o2_per_unit=1, water_per_unit=2,
    cap_h2=32000, cap_o2=16000, cap_water=32000, cap_fe=128000, max_extract=16384,
    stress_su=128, fe_per_h2=8, fe_per_o2=16,
)
# 电解水（已实装 recipe/electrolysis_water.json）：500 水 + 100 刻 × 64 FE/t → 500 H₂ + 250 O₂（原子单元/往返效率不随「加强也动」变）
ELECTRO = dict(water=500, ticks=100, fe_per_tick=64, h2=500, o2=250, fe=6400)
SPEC["fe_per_h2_electro"] = ELECTRO["fe"] / ELECTRO["h2"]              # 12.8 FE / mB H₂
SPEC["batch_units"] = ELECTRO["h2"] // SPEC["h2_per_unit"]            # 250 单元 / 批
SPEC["batch_fe"] = SPEC["batch_units"] * SPEC["unit_fe"]              # 4,000 FE / 批
SPEC["roundtrip"] = SPEC["batch_fe"] / ELECTRO["fe"]                  # 0.625
SPEC["batch_net"] = SPEC["batch_fe"] - ELECTRO["fe"]                  # -2,400 FE / 批
SPEC["max_h2"] = SPEC["max_units"] * SPEC["h2_per_unit"]              # 2,048 mB/t
SPEC["max_o2"] = SPEC["max_units"] * SPEC["o2_per_unit"]              # 1,024 mB/t
SPEC["max_water"] = SPEC["max_units"] * SPEC["water_per_unit"]        # 2,048 mB/t
SPEC["ticks_fe"] = SPEC["cap_fe"] // SPEC["max_fe"]                   # 7.8125 刻（128,000 ÷ 16,384）
SPEC["ticks_h2"] = SPEC["cap_h2"] // SPEC["max_h2"]                   # 15.625 刻（32,000 ÷ 2,048）
SPEC["electro_cells_full"] = (SPEC["max_h2"] / (ELECTRO["h2"] / ELECTRO["ticks"]))  # 409.6 台电解池（≈410，待实测 / 高门槛）
SPEC["chlor_cells_full"] = (SPEC["max_h2"] / (500 / 100))             # 409.6 台氯碱池（每台 5 mB/t H₂，待实测 / 高门槛）

# 火力发电机组（已实装，读 ThermalPowerBalance.java）
THERMAL = dict(id="thermal_power_unit", zh="火力发电机组", stage="P2 r3", node="thermal_power",
               cost="8 卡 / 8,000 FE / 75 s", size=(13, 9, 6), bbox=702, solid=382, max_power=8192,
               buffer=128000, max_extract=8192, water_cap=4000, fuel_cap=4000, base_fe=64000, exponent=1.2,
               multiplier=128, water_ticks_per_mb=8, specials=12,
               coal=dict(b=1600, e=64000, d=13, p=4923, water=200),
               coal_block=dict(b=16000, e=1014332, d=125, p=8115, water=2000),
               lava=dict(b=20000, e=1325782, d=162, p=8184, water=2500))

# 制氢 / 制氧来源（读取自已实装 recipe JSON）
H2_SOURCES = [
    dict(name="电解水", rid="electrolysis_water", machine="电解池（已实装）",
         inp="水 500 mB + FE 6,400（100 刻 × 64 FE/t）", out="H₂ 500 mB + O₂ 250 mB",
         ratio="H₂:O₂ = 2:1（正好是电堆化学计量）", cost="12.8 FE / mB H₂（O₂ 为等比副产，折算 25.6 FE / mB O₂）",
         verdict="电解闭环：500 H₂+250 O₂ → 4,000 FE + 500 水，往返 62.5%，净 −2,400 FE/批；水 500 mB 全部回收 → 水闭环。不是永动机。"),
    dict(name="氯碱", rid="chlor_alkali", machine="电解池（已实装）",
         inp="氯化钠溶液 1000 mB + FE 6,400（100 刻 × 64 FE/t）", out="Cl₂ 500 mB + H₂ 500 mB + NaOH 1000 mB",
         ratio="H₂ 为副产；O₂ 需另供（电解水 / 空分）", cost="H₂ 机会成本 ≈ 0（Cl₂ / NaOH 为主产品时）",
         verdict="副产氢消纳：500 H₂ → 4,000 FE（另需 250 O₂）；满功率 2,048 mB H₂/t 需约 410 台氯碱池满速（每台 5 mB/t 口径；待实测 / 高门槛）。"),
    dict(name="蒸汽重整（煤制合成气）", rid="gas_reform_coal_gasify + gas_reform_boil_steam", machine="蒸汽重整炉（已实装）",
         inp="1 煤 + 水 1000 mB（→ 蒸汽 1000 mB）+ FE 6,840（蒸汽 2,040 + 气化 4,800）", out="CO 1000 mB + H₂ 1000 mB（120+60 刻 · 32 SU · 高温）",
         ratio="H₂ 与 CO 等量；O₂ 需另供", cost="6.84 FE / mB H₂ + 1 煤；该煤直接烧火电 = 64,000 FE",
         verdict="1000 H₂ → 8,000 FE（需 500 O₂）< 烧煤 64,000 FE：不宜作主力发电，H₂ 宜进化工（合成氨 / HCl）或与 CO 联合利用。"),
    dict(name="大气收集 + 深冷空分（O₂ 路线）", rid="gas_air_collect", machine="大气收集机 / 深冷空分塔（已实装）",
         inp="空气混合气 4000 mB（N₂ 780 / O₂ 210 / Ar 9 / CO₂ 1‰）· 2,400 FE · 160 刻 · 32 SU；空分分离能耗另计",
         out="O₂（深冷空分塔选 O₂ 档）", ratio="无氢时单独供 O₂",
         cost="O₂ 单耗未在本页量化（空分 FE 待核）",
         verdict="仅在氢来自氯碱副产 / 蒸汽重整时补 O₂；电解水路线自带 2:1 O₂，无需空分。"),
]

STATES = [
    ("UNFORMED", "未成型", "结构未通过成型检测", "不耗气、不出电、不占应力；任一成型条件不满足即此态"),
    ("NO_H2", "缺氢", "H₂ 罐 < 2 mB（连 1 个电堆单元都不够）", "停堆：不扣 O₂、不产水、不发电"),
    ("NO_O2", "缺氧", "O₂ 罐 < 1 mB", "停堆：不扣 H₂、不产水、不发电"),
    ("WATER_FULL", "水满", "水罐余量 < 2 mB 且 FLUID_OUT 未被抽走", "停堆（不自动排空 / 不吞水）；抽走水后自动恢复"),
    ("FE_FULL", "FE 满", "FE 缓冲余量 < 16 FE（或被外部电网吃满）", "节流停堆；FE 被抽走后自动恢复"),
    ("NO_STRESS", "应力不足", "STRESS 口转速为 0（或未达 128 SU 需求）", "停堆：循环泵 / 冷却泵不转"),
    ("RUNNING", "运行中", "六项条件满足，1 ≤ u ≤ 1,023 单元/t", "按 u 单元逐刻扣气 / 产水 / 发电（部分功率）"),
    ("FULL", "满功率", "u = 1,024 单元/t", "2,048 H₂ + 1,024 O₂/t → 2,048 水 + 16,384 FE/t"),
]

# ═══════════════════════════════════════════════════════════════════════════
# 四梯队「特色发电线路 · 规划」
# ═══════════════════════════════════════════════════════════════════════════
LINEUP = [
    dict(key="thermal", tier="①", cls="ok", name="火力发电机组", id="thermal_power_unit", status="已实装",
         stage="P2 r3", branch="metal", cost="8 卡 / 8,000 FE / 75 s",
         prereq="melting_furnace · chemical_engineering · organic_chemicals",
         size="13×9×6", cells="382 非空气 / 702 包围盒", power="最高 8,192 FE/t（封顶）", buffer="128,000 FE",
         fuel="物品燃料（煤 / 煤炭块…）+ 液体燃料 / 水；起烧一次扣 ceil(b/8) mB 水",
         product="FE；无副产（烟囱排烟）", stress="无应力口", gas="无气体口",
         specials="v5s_tpu_* 12 件（库 14）", density="21.45 FE/t 每非空气格",
         pros=["P2 早、门槛低（8 卡 / 8,000 FE）", "吃煤 / 煤炭块 / 岩浆，便宜好找", "4 个端口、无应力无管网，搭好就烧"],
         cons=["封顶 8,192 FE/t，单机上限锁死", "占地 13×9×6 最大、红砖厂房+大烟囱", "耗水 + 排烟，不清洁", "128,000 缓冲只够满功率 15.6 刻"],
         use="前期到中期的绝对主力：有煤就能撑起全厂与研究终端。"),
    dict(key="fcp", tier="②", cls="live", name="氢氧燃料电池发电机组", id="fuel_cell_plant", status="设计预览 · 尚未实装",
         stage="P3 r5（建议）", branch="gas", cost="12 卡 / 16,000 FE / 120 s（建议）",
         prereq="thermal_power · steam_reformer · cryo_air_tower · electrolysis",
         size="7×4×4（开放撬装）", cells="55 非空气 / 112 包围盒（占 49.1% · 空气 57）", power="满功率 16,384 FE/t（2× 火电）", buffer="128,000 FE",
         fuel="H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率，2:1 化学计量）；无需进水",
         product="FE + 副产水 2,048 mB/t（可回送电解池闭环）", stress="128 SU（循环泵 / 压缩机 / 冷却泵）", gas="2 个 GAS 口（H₂ / O₂）",
         specials="v5s_fcp_* 3 件（紧凑版新做）", density="297.89 FE/t 每非空气格（13.9× 火电）",
         pros=["满功率 16,384 FE/t = 2× 火电；7×4×4 开放撬装仅 55 非空气格（占包围盒 49.1%，留白 50.9%）", "清洁：无烟无固废，副产水 1:1 回收，可电解闭环", "储能式：电解制氢 6,400 FE → 放回 4,000 FE（往返 62.5%），削峰填谷", "消纳氯碱副产氢 / 重整氢，变废为电"],
         cons=["要氢氧基础设施（电解池 / 储气罐 / 气泵 / 管网）", "电解闭环往返只有 62.5%，不能当永动机", "满功率 H₂ 2,048 mB/t：需约 410 台电解池或 ≥16 路并联气泵（待实测 / 高门槛）", "多了应力口（128 SU）与 2 个气口，接线比火电复杂"],
         use="P3 清洁高效主力 / 副产氢消纳 / 配合 9 档电池做电→氢→电储能。"),
    dict(key="solar", tier="③", cls="plan", name="太阳能光伏电站", id="solar_pv_plant", status="规划 / 概念（未设计细节）",
         stage="P3 r6（建议）", branch="metal（建议）", cost="16 卡 / 24,000 FE / 150 s（建议）",
         prereq="fuel_cell_power · crystal_puller · tier_10um · polisher（建议）",
         size="15×5×11（估算）", cells="≈ 420 非空气 / 825（估算）", power="白天 8,192–16,384 FE/t；夜间 0（估算）", buffer="32,000 FE（估算）",
         fuel="无燃料：必须露天 + 白天 + 晴天（雨天 / 雷暴折减）",
         product="FE；无副产", stress="无（建议）", gas="无",
         specials="约 4 件（光伏板 / 逆变器 / 支架 / 接线盒；估算）", density="≈ 39.0 FE/t 每格（正午，估算）",
         pros=["零燃料、零管网、零应力：放下见天就发电", "白天正午 16,384 FE/t 追平燃料电池", "接硅 / 光刻 / 玻璃 / 铝 / 银电子链，给终局产业链一个电力出口"],
         cons=["夜间 0、雨天折减 → 必须配 9 档电池削峰填谷", "占地最大（15×5×11 估算）、屋顶必须见天", "发电跟着太阳走，不等你"],
         use="白天基荷 + 给电池组白天充电；与 9 档电池 / CA 连接器组成光储。"),
    dict(key="rtg", tier="④", cls="plan", name="同位素温差电池机组（RTG / 小型堆）", id="rtg_power_cell", status="终局规划 / 概念（未设计细节）",
         stage="P4 r6（建议）", branch="metal（建议）", cost="16 卡 / 24,000 FE / 150 s（建议）",
         prereq="fuel_cell_power · vacuum_arc_furnace · tier_3um · zone_refiner（建议）",
         size="5×5×5（估算）", cells="≈ 86 非空气 / 125（估算）", power="恒定 32,768 FE/t（昼夜不停，估算）", buffer="128,000 FE（估算）",
         fuel="同位素燃料棒：1 根 / 24 实时小时（1,728,000 刻，极慢消耗，估算）",
         product="FE；无副产（废热辐射仅作外观示意）", stress="无", gas="无（免管网）",
         specials="约 4 件（堆芯 / 散热翅 / 屏蔽壳 / 接线端子；估算）", density="≈ 381.0 FE/t 每格（估算）",
         pros=["32,768 FE/t 恒定：4× 火电、2× 燃料电池", "5×5×5 小占地、无管网无气罐无应力", "放下就出电，免物流"],
         cons=["终局 P4 r6，燃料棒稀有（放射源链未设计，概念件）", "数值 / 尺寸 / 专属件均为估算，待拍板", "无燃料棒即停；散热 / 屏蔽只作外观示意"],
         use="终局奇观 / 研究终端 / 巨型设备专属电源；不抢燃料电池的清洁定位。"),
]

SOLAR = dict(peak=16384, day_ticks=12000, cycle=24000)
SOLAR["daily_fe"] = SOLAR["peak"] * SOLAR["day_ticks"] * 2 / math.pi    # 125,164,540 FE / 日（≈1.25 亿）
SOLAR["avg_fe"] = SOLAR["daily_fe"] / SOLAR["cycle"]                    # 5,215.19 FE/t


def solar_power(t):
    """t = 世界 dayTime (0..24000)：0 日出、6000 正午、12000 日落、18000 午夜。"""
    t = t % SOLAR["cycle"]
    if t > SOLAR["day_ticks"]:
        return 0.0
    return SOLAR["peak"] * math.sin(math.pi * t / SOLAR["day_ticks"])


# ═══════════════════════════════════════════════════════════════════════════
# 研究节点（建议）
# ═══════════════════════════════════════════════════════════════════════════
RESEARCH = dict(
    node="fuel_cell_power", zh="氢氧燃料电池", stage="P3", rank=5, branch="gas",
    cost="12 卡 / 16,000 FE / 120 s",
    prereq=[("thermal_power", "P2 r3", "metal", "火力发电机组"),
            ("steam_reformer", "P1 r2", "gas", "蒸汽重整炉"),
            ("cryo_air_tower", "P1 r2", "gas", "深冷空分塔"),
            ("electrolysis", "P0 r1", "chem", "电解")],
    sample="unit_operations:graphite_electrode（石墨电极 / 双极板材料，复用既有样件）",
    unlock=["机器 fuel_cell_plant（7×4×4 紧凑版）登记进 MachineSpecs.ALL", "中控台 machine_console_fuel_cell_plant + 合成配方 craft_machine_console_fuel_cell_plant（建议）",
            "3 件专属件 v5s_fcp_core / fcp_ctrl / fcp_balance（旧 5 件弃用）", "蓝图「氢氧燃料电池发电机组蓝图.nbt」+ 手册条目（建议）"],
    children=[("solar_power", "太阳能光伏电站", "P3 r6", "metal（建议）", "16 卡 / 24,000 FE / 150 s",
               ["fuel_cell_power", "crystal_puller", "tier_10um", "polisher"]),
              ("rtg_power", "同位素温差电池机组", "P4 r6", "metal（建议）", "16 卡 / 24,000 FE / 150 s",
               ["fuel_cell_power", "vacuum_arc_furnace", "tier_3um", "zone_refiner"])],
)

LINEUP_NODES = [
    # id, zh, stage, rank, branch, cost, kind (existing / new / plan), pos handled in svg
    ("thermal_power", "火力发电机组", "P2 r3", "metal", "8 卡 / 8,000 FE / 75 s", "existing"),
    ("steam_reformer", "蒸汽重整炉", "P1 r2", "gas", "6 卡 / 6,000 FE / 60 s", "existing"),
    ("cryo_air_tower", "深冷空分塔", "P1 r2", "gas", "6 卡 / 6,000 FE / 60 s", "existing"),
    ("electrolysis", "电解", "P0 r1", "chem", "4 卡 / 4,000 FE / 45 s", "existing"),
    ("crystal_puller", "直拉单晶炉", "P2 r4", "metal", "10 卡 / 12,000 FE / 90 s", "existing"),
    ("tier_10um", "10μm 制程", "P3 r5", "mask", "12 卡 / 16,000 FE / 120 s", "existing"),
    ("polisher", "抛光机", "P1 r2", "chem", "6 卡 / 6,000 FE / 60 s", "existing"),
    ("vacuum_arc_furnace", "真空电弧炉", "P3 r4", "metal", "10 卡 / 12,000 FE / 90 s", "existing"),
    ("tier_3um", "3μm 制程", "P4 r6", "mask", "16 卡 / 24,000 FE / 150 s", "existing"),
    ("zone_refiner", "区域熔炼炉", "P2 r3", "metal", "8 卡 / 8,000 FE / 75 s", "existing"),
    ("fuel_cell_power", "氢氧燃料电池", "P3 r5", "gas", "12 卡 / 16,000 FE / 120 s", "new"),
    ("solar_power", "太阳能光伏电站", "P3 r6", "metal", "16 卡 / 24,000 FE / 150 s", "plan"),
    ("rtg_power", "同位素温差电池", "P4 r6", "metal", "16 卡 / 24,000 FE / 150 s", "plan"),
]

LAYER_INFO = {
    0: ("y=0 · 轻薄底座 / 脚 + 端口（冷白 / 钛灰零散垫板 dz + 1 根 kj 支脚 + 6 端口 / 中控；其余 11 格留空）",
        "前墙 z=3：<code>FLUID_OUT:S (0,0,3) · dz:porcelain · dz:steel · K:S (3,0,3) 中控台 · dz:porcelain · dz:steel · FE:S (6,0,3)</code>；"
        "后墙 z=0：<code>GAS_H2:N (1,0,0) · dz:steel · dz:porcelain · dz:steel · GAS_O2:N (5,0,0)</code>（x0 / x6 角留空）；"
        "西端 <code>STRESS:W (0,0,1)</code>；另 (0,0,2) dz:steel（托西侧储罐并连 STRESS ↔ FLUID_OUT）、(6,0,2) dz:steel（托东侧储罐并连 FE）、(1,0,1) dz:porcelain（托循环泵 bp）、(2,0,2) kj:porcelain 支脚（托电堆核心后左角）。"
        "y=0 共 17 格（dz 10 + kj 1 + 端口 5 + 中控 1），其余 11 格留空；zy 方向只保留 6 条垫板 / 端口短链，不做整片地台。"),
    1: ("y=1 · 工艺层（后：进气压缩机 + 管道 + 平衡歧管 / 西：储罐 + 循环泵 + 前西歧管 / 中：2×2 电堆核心底层 + 气管 / 前：歧管 + 仪表 + 电堆窗 + 母排 + 电控柜；其余留空）",
        "后墙 z=0：<code>bp（H₂ 压缩机 (1,1,0)，坐在 GAS_H2 端口上方）· rg · fw:S (3,1,0) · rg · bp（O₂ 压缩机 (5,1,0)）</code>（x0 / x6 角留空）；"
        "西侧 (1,1,1) <code>bp</code> 循环泵（在 dz 垫板上）；(3,1,1) <code>rg:E</code> 气管由后脊 fw 接入电堆核心北面；(0,1,2) / (6,1,2) 各一只立式储罐 <code>lq</code>（分别坐在 (0,0,2)/(6,0,2) 垫板上，与电堆核心之间各留 1 格空气缝）；"
        "中央 (2..3,1,2..3) 为 2×2 电堆核心 <code>fx:S</code> 底层（向上叠 2 层到 y=2，共 8 格）；前立面 z=3：<code>fw:S (0,1,3，正对 FLUID_OUT) · yb 仪表 (1,1,3) · fx:S ×2（2×2 玻璃观察窗下层）· mp 母排 (4,1,3) · fk:S 电控逆变柜 (5,1,3)</code>（x6 留空）。"),
    2: ("y=2 · 露天设备上层（电堆核心上层 + 母排 + 电控柜上层 + 管道 / 阀门 / 仪表 / 储罐顶；无地台、无屋面）",
        "电堆核心第二层 <code>fx:S</code> ×4（(2..3,2,2..3)）；母排 <code>mp</code>（(4,2,3)）；电控逆变柜第二层 <code>fk:S</code>（(5,2,3)）；"
        "管线：电堆北面 (2,2,0)/(2,2,1) <code>rg:E</code> 接入管 + (3,2,1) <code>zf:E</code> 阀门；电堆西侧 (1,2,2) / 东侧 (4,2,2) 各一段 <code>rg</code> 支管 + (5,2,2) <code>zf</code> 阀门；"
        "仪表：<code>yb</code> 共 7 只——储罐顶 (0,2,2)/(6,2,2)、后歧管顶 (3,2,0)、前歧管顶 (0,2,3)、循环泵顶 (1,2,1)、两台进气压缩机顶 (1,2,0)/(5,2,0)。"
        "y=2 共 19 格，其余 9 格留空（(4,2,1)、(5,2,1) 等中庭可直接看到下方设备与管线）。"),
    3: ("y=3 · 小顶帽 / 排气柱（仅 2 格，不封顶）",
        "电堆核心顶 (3,3,3) <code>kj:porcelain</code> 排气 / 通风短柱；电控逆变柜顶 (5,3,3) <code>dg:porcelain:S</code> 单格小防雨帽（全机 dg 仅此 1 格）；其余 26 格留空。"),
}

# ═══════════════════════════════════════════════════════════════════════════
# 小工具
# ═══════════════════════════════════════════════════════════════════════════
def esc(s):
    return html.escape(str(s), quote=True)


def img_data(im, fmt="JPEG", quality=85, width=None):
    if width and im.width > width:
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    buf = io.BytesIO()
    if fmt.upper() == "JPEG":
        im.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def img_tag(uri, alt, cls=None, lazy=True):
    if uri:
        return "<img src='%s' alt='%s'%s%s>" % (
            uri, esc(alt), (" class='%s'" % cls) if cls else "",
            " loading='lazy' decoding='async'" if lazy else "")
    return "<div class='ph'>缺图：%s</div>" % esc(alt)


def _font(size):
    for fp in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:  # noqa: BLE001
                continue
    return ImageFont.load_default()


def fmt(n):
    """千分位（int）。"""
    return "{:,}".format(int(n))


def norm_token(tok):
    parts = tok.split(":")
    return ":".join([parts[0]] + [s for s in parts[1:] if s not in FACE_SUF])


def token_counts(layout):
    c = collections.Counter()
    for raw in layout.split():
        line = raw.strip()
        if not line or line.startswith("y="):
            continue
        c[norm_token(line)] += 1
    return c


def pretty_tok(tok):
    parts = tok.split(":")
    base = parts[0]
    if base in kit.TOK2PID:
        p = kit.PART[kit.TOK2PID[base]]
        if len(parts) == 1 and p["fins"]:
            return base + ":" + p["base_fin"]
    return tok


def tok_zh(tok):
    parts = tok.split(":")
    base = parts[0]
    if base in kit.TOK2PID:
        p = kit.PART[kit.TOK2PID[base]]
        fin = parts[1] if len(parts) > 1 else None
        return p["zh"] + ("·" + FIN_ZH.get(fin, fin) if fin and p["fins"] else "")
    return base


# ═══════════════════════════════════════════════════════════════════════════
# 渲染：机器视角 / 专属件 3D / 专属件六面贴图
# ═══════════════════════════════════════════════════════════════════════════
VIEWS = [
    ("main", "fuel_cell_plant_main.png", 45.0, 26.0, 640, "前右 3/4（东南视角 · az=45° el=26°）", "开放撬装：2×2 电堆核心 + 水气平衡歧管 + 电控逆变柜 + 母排 / 仪表 / 管线，垫板与设备之间留空"),
    ("back", "fuel_cell_plant_back.png", 135.0, 22.0, 640, "前左 3/4（西南视角 · az=135° el=22°）", "开放撬装：储罐 / 歧管 / 仪表 / 气管与电堆之间的镂空层次 + 西端（STRESS 应力口）"),
    ("front", "fuel_cell_plant_front.png", 90.0, 16.0, 560, "正面正视（自南向北 · az=90° el=16°）", "自左向右：水口 · 水气平衡歧管 · 仪表 · 电堆核心 2×2 玻璃窗 · 琥珀母排 · 电控逆变柜 · FE 口；中控台居中基座"),
    ("east", "fuel_cell_plant_east.png", 0.0, 18.0, 500, "东端 3/4（az=0° el=18°）", "FE 出电口朝南（6,0,3）· 电控逆变柜东侧琥珀母排接线盒 + 青绿警示条 · 东侧储罐 / 仪表 / 支管"),
    ("west", "fuel_cell_plant_west.png", 180.0, 18.0, 500, "西端 3/4（az=180° el=18°）", "STRESS 应力口朝西（0,0,1）· 西侧储罐 / 循环泵 / 水气平衡歧管玻璃液位管 / 电堆核心西侧液位计"),
    ("north", "fuel_cell_plant_north.png", 270.0, 18.0, 500, "背面 3/4（az=270° · el=18°）", "GAS_H2 (1,0,0) / GAS_O2 (5,0,0) 双气口朝北 · 两台进气压缩机 bp + 后脊 rg · fw · rg"),
    ("top", "fuel_cell_plant_top.png", 45.0, 55.0, 500, "俯视 3/4（az=45° el=55°）", "露天设备上层：电堆顶 + 母排 + 电控柜顶风栅 + 储罐顶仪表 + 管线 / 阀门，四周与夹缝留空"),
    ("nw", "fuel_cell_plant_nw.png", 225.0, 24.0, 500, "后左 3/4（az=225° el=24°）", "背面（双气口 + 压缩机 / 管道）+ 西端（储罐 / 平衡歧管）+ 上层留空"),
]
FACE_ORDER = [("north", "北 · 背面 (-Z)"), ("east", "东 (+X)"), ("south", "南 · 正面 (+Z)"),
              ("west", "西 (-X)"), ("up", "上 (+Y)"), ("down", "下 (-Y)")]


def render_views(cells, SP):
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for key, fn, az, el, w, lab, sub in VIEWS:
        im = RD.render_cells(cells, SP, SIZE, az=az, el=el, W=w, margin=0.88)
        im.save(os.path.join(OUT, fn))
        out[key] = (im, lab, sub)
    return out


def faces_sheet(p):
    raw = RD.sp_raw_faces(p)
    T, gap, lab, cols, rows = 96, 8, 20, 3, 2
    W = cols * T + (cols + 1) * gap
    H = rows * (T + lab) + (rows + 1) * gap
    im = Image.new("RGB", (W, H), (17, 22, 27))
    d = ImageDraw.Draw(im)
    font = _font(12)
    for i, (f, labtxt) in enumerate(FACE_ORDER):
        r, c = divmod(i, cols)
        x = gap + c * (T + gap)
        y = gap + r * (T + lab + gap)
        g = raw[f]
        tile = Image.new("RGB", (16, 16))
        px = tile.load()
        for yy in range(16):
            for xx in range(16):
                hx = g[yy][xx]
                px[xx, yy] = (int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16))
        im.paste(tile.resize((T, T), Image.NEAREST), (x, y + lab))
        d.rectangle([x - 1, y + lab - 1, x + T, y + lab + T], outline=(42, 51, 60))
        d.text((x + 2, y + 2), labtxt, fill=(147, 160, 173), font=font)
    return im


def render_special(SP):
    os.makedirs(PARTS_OUT, exist_ok=True)
    res = []
    for p in SP:
        c = {"tok": p["token"], "kind": "special", "pid": p["pid"], "fin": None, "facing": 0, "facing_str": "north"}
        im3 = RD.render_cells({(0, 0, 0): c}, SP, (1, 1, 1), az=45.0, el=26.0, W=320, margin=0.92)
        faces = faces_sheet(p)
        im3.save(os.path.join(PARTS_OUT, p["pid"] + "_3d.png"))
        faces.save(os.path.join(PARTS_OUT, p["pid"] + "_faces.png"))
        res.append({"part": p, "img3d": im3, "faces": faces})
    return res


# ═══════════════════════════════════════════════════════════════════════════
# 层图解析（machine.json layout → 单元格元数据）
# ═══════════════════════════════════════════════════════════════════════════
ROLE_FACE = {k: PORT_META[k]["face"] for k in PORT_ORDER}


def cell_meta(tok, SP, SPART):
    kind, val, fin, fac, fstr = RD.tok_kind(tok, SP)
    base = tok.split(":")[0]
    m = {"tok": tok, "base": base, "kind": kind, "cls": "air", "label": "", "sub": ""}
    if kind == "bad":
        raise SystemExit("非法 layout token: %r" % tok)
    if kind == "air":
        return m
    if kind in ("port", "console"):
        if kind == "console":
            key = "CONTROLLER"
        else:
            key = "GAS_H2" if base == "GAS_H2" else ("GAS_O2" if base == "GAS_O2" else base)
        pm = PORT_META[key]
        m.update(cls=("k" if kind == "console" else "port"), portkey=key,
                 label=pm["zh"], sub=pm["block"], fstr=ROLE_FACE[key], color=pm["color"])
        return m
    explicit_face = any(s in RD.FACE_LETTER for s in tok.split(":")[1:])
    ef = FSTR2L.get(fstr or "", "") if explicit_face else ""
    if kind == "special":
        p = SPART[val]
        m.update(cls="sp", label=p.get("zh", val), sub=p["pid"], fstr=ef, special=True)
        return m
    p = kit.PART[val]
    fin_zh = FIN_ZH.get(fin, fin) if p["fins"] else None
    label = p["zh"] + ("·" + fin_zh if fin_zh else "")
    m.update(cls=("kit-porc" if fin == "porcelain" else "kit-steel"), label=label,
             sub=("通用件 %s" % val), fstr=ef, kit=True)
    return m


# ═══════════════════════════════════════════════════════════════════════════
# SVG 图（全部 XML 合法）
# ═══════════════════════════════════════════════════════════════════════════
def _arrow(x1, y1, x2, y2, color, w=2.0, head=6):
    ang = math.atan2(y2 - y1, x2 - x1)
    bx = x2 - head * math.cos(ang)
    by = y2 - head * math.sin(ang)
    px = -math.sin(ang) * head * 0.55
    py = math.cos(ang) * head * 0.55
    return ("<line x1='%.1f' y1='%.1f' x2='%.1f' y2='%.1f' stroke='%s' stroke-width='%.1f'/>"
            "<polygon points='%.1f,%.1f %.1f,%.1f %.1f,%.1f' fill='%s'/>"
            % (x1, y1, x2, y2, color, w, x2, y2, bx + px, by + py, bx - px, by - py, color))


def _svg_open(W, H, label):
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' role='img' aria-label='%s'>"
            "<rect x='0' y='0' width='%d' height='%d' rx='10' fill='#11161b'/>" % (W, H, esc(label), W, H))


def _box(S, x, y, w, h, title, subs, col, bg, tsize=13, ssize=10, dash=False):
    S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='9' fill='%s' stroke='%s' stroke-width='1.6'%s/>"
             % (x, y, w, h, bg, col, " stroke-dasharray='5 3'" if dash else ""))
    S.append("<text x='%.1f' y='%d' font-size='%s' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
             % (x + w / 2.0, y + 18, tsize, col, esc(title)))
    for i, s in enumerate(subs):
        S.append("<text x='%.1f' y='%d' font-size='%s' fill='#93a0ad' text-anchor='middle'>%s</text>"
                 % (x + w / 2.0, y + 34 + i * 14, ssize, esc(s)))


def svg_plan(layout=None):
    """俯视平面（y=0 地台层）：端口 / 中控位置 + 朝向 + 上方工艺区段（7×4 网格）· 设计 B 紧凑版。"""
    floor = None
    if isinstance(layout, str) and layout.strip():
        floor = RD.parse_grid(layout)[0]
    W, H = 1040, 446
    x0, y0, cw, ch = 150, 92, 92, 60
    nx, nz = len(floor[0]), len(floor)
    grid_b = y0 + nz * ch
    cx = lambda x: x0 + x * cw + cw / 2.0
    cy = lambda z: y0 + z * ch + ch / 2.0
    S = [_svg_open(W, H, "氢氧燃料电池发电机组（设计 B · 紧凑版 7×4×4）y=0 基座层俯视端口平面图")]
    S.append("<text x='14' y='22' font-size='11' fill='#93a0ad'>北 / 后（z=0）↑ · GAS_H2 (1,0,0) 与 GAS_O2 (5,0,0) 双气口朝北 · 紧凑版 7×4×4（与设计 A 紧凑版端口一致）</text>")
    S.append("<text x='%d' y='22' font-size='11' fill='#93a0ad' text-anchor='end'>南 / 前 · 正面（z=3）↓</text>" % (W - 14))
    for x in range(nx):
        lab = "x=%d%s" % (x, " 西" if x == 0 else (" 东" if x == nx - 1 else ""))
        S.append("<text x='%.1f' y='%d' font-size='11' fill='#93a0ad' text-anchor='middle'>%s</text>" % (cx(x), y0 - 8, lab))
    for z in range(nz):
        lab = {0: "z=0 北/后", nz - 1: "z=%d 南/前" % (nz - 1)}.get(z, "z=%d" % z)
        S.append("<text x='10' y='%.1f' font-size='11' fill='#93a0ad'>%s</text>" % (cy(z) + 4, lab))

    ports = {}
    for k in PORT_ORDER:
        px, py, pz = PORT_POS[k]
        if py == 0:
            ports[(px, pz)] = k

    def cell_rect(x, z, fill, stroke, sw=1.2):
        S.append("<rect x='%.1f' y='%.1f' width='%d' height='%d' rx='7' fill='%s' stroke='%s' stroke-width='%.1f'/>"
                 % (x0 + x * cw + 3, y0 + z * ch + 3, cw - 6, ch - 6, fill, stroke, sw))

    short = {"CONTROLLER": "中控台 K", "GAS_H2": "H₂ 进气", "GAS_O2": "O₂ 进气", "FLUID_OUT": "水出", "FE": "FE 出电", "STRESS": "应力"}
    y0_lab = {"dz:porcelain": "地台·冷白", "dz:steel": "地台·钛灰", "kj:porcelain": "立柱", "bp": "循环泵"}
    for z in range(nz):
        for x in range(nx):
            k = ports.get((x, z))
            if k:
                pm = PORT_META[k]
                col = pm["color"]
                cell_rect(x, z, "#122026", col, 1.8)
                S.append("<text x='%.1f' y='%.1f' font-size='11.5' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
                         % (cx(x), cy(z) - 4, col, esc(short[k])))
                S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#93a0ad' text-anchor='middle'>%s · 朝%s</text>"
                         % (cx(x), cy(z) + 11, {"CONTROLLER": "K:S", "GAS_H2": "GAS_H2:N", "GAS_O2": "GAS_O2:N",
                                                "FLUID_OUT": "FLUID_OUT:S", "FE": "FE:S", "STRESS": "STRESS:W"}[k],
                            {"S": "南", "N": "北", "W": "西", "E": "东"}[pm["face"]]))
            else:
                tok = norm_token(floor[z][x]) if floor else "dz:steel"
                porc = tok.endswith(":porcelain")
                cell_rect(x, z, "#18242b" if porc else "#131b22", "#3d5a66" if porc else "#2c3a46")
                S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#c9d6dc' text-anchor='middle' font-family='Consolas,monospace'>%s</text>"
                         % (cx(x), cy(z) - 3, esc(tok)))
                S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#5f6b77' text-anchor='middle'>%s</text>"
                         % (cx(x), cy(z) + 11, esc(y0_lab.get(tok, tok_zh(tok)))))

    # 外向箭头
    fx = cx(PORT_POS["GAS_H2"][0])
    S.append(_arrow(fx, y0 - 4, fx, y0 - 30, PORT_META["GAS_H2"]["color"], 2.2))
    S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>GAS_H2 朝北 · 氢气进（H₂ 32,000 mB）</text>" % (fx, y0 - 38, PORT_META["GAS_H2"]["color"]))
    fx = cx(PORT_POS["GAS_O2"][0])
    S.append(_arrow(fx, y0 - 4, fx, y0 - 30, PORT_META["GAS_O2"]["color"], 2.2))
    S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>GAS_O2 朝北 · 氧气进（O₂ 16,000 mB）</text>" % (fx, y0 - 38, PORT_META["GAS_O2"]["color"]))
    # 西：STRESS (0,0,1) 朝西
    sz = PORT_POS["STRESS"][2]
    S.append(_arrow(x0 - 4, cy(sz), x0 - 30, cy(sz), PORT_META["STRESS"]["color"], 2.2))
    S.append("<text x='%d' y='%.1f' font-size='10.5' fill='%s' text-anchor='end'>STRESS 朝西</text>" % (x0 - 34, cy(sz) - 4, PORT_META["STRESS"]["color"]))
    S.append("<text x='%d' y='%.1f' font-size='9.5' fill='#93a0ad' text-anchor='end'>(0,0,1) · 128 SU</text>" % (x0 - 34, cy(sz) + 10))
    # 南
    for k, lab in (("FLUID_OUT", "FLUID_OUT 朝南 · 副产水出"), ("CONTROLLER", "K 朝南 · 中控台"), ("FE", "FE 朝南 · 出电 16,384 FE/t")):
        x = PORT_POS[k][0]
        col = PORT_META[k]["color"]
        S.append(_arrow(cx(x), grid_b + 4, cx(x), grid_b + 26, col, 2.2))
        S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>%s</text>" % (cx(x), grid_b + 42, col, lab))

    # 工艺区段条（设计 B 紧凑版：西公用 / 中 2×2×2 电堆核心 / 东母排 + 电控逆变柜）
    zones = [(0, 2, "水气平衡歧管 / 立式储罐 / 泵 / 仪表 · fw / lq / bp / yb（x0..1）", "#122a28", "#2f8a7c", "#7fe6d6"),
             (2, 4, "2×2×2 露天电堆核心 · fx（x2..3）", "#14202c", "#3d5a70", "#9fc6e0"),
             (4, 7, "琥珀母排 / 电控逆变柜 · mp / fk（x4..6）", "#2a2114", "#8a6a2a", "#ffd98f")]
    zy = grid_b + 58
    for a, b, lab, fill, stroke, tx in zones:
        S.append("<rect x='%.1f' y='%d' width='%.1f' height='26' rx='6' fill='%s' stroke='%s'/>"
                 % (x0 + a * cw + 3, zy, (b - a) * cw - 6, fill, stroke))
        S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>%s</text>"
                 % (x0 + (a + b) / 2.0 * cw, zy + 17, tx, esc(lab)))
    S.append("<text x='14' y='%d' font-size='10.5' fill='#93a0ad'>y=0 俯视：轻薄底座（零散 dz 垫板 10 格 + kj 支脚 1 格 + 6 接口，最小曼哈顿距离 2；其余 11 格留空）；上方 y=1..2 为开放撬装设备层（2×2×2 电堆核心 / 水气平衡歧管 / 电控逆变柜 / 储罐 / 管线 / 仪表），y=3 仅 2 格小顶帽（层图见下）。</text>" % (H - 12))
    S.append("</svg>")
    return "".join(S)


def svg_flow():
    """工艺流程：三相制氢 → 储气 → 燃料电池 → FE + 水（回电解闭环）。"""
    W, H = 1020, 356
    S = [_svg_open(W, H, "氢氧燃料电池发电机组工艺流程图")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>制氢 / 制氧三路来源（左）→ 储气罐 → 电堆叠片（2 H₂ + O₂ → 2 H₂O + 电）→ FE 出电 + 副产水回送（水闭环）</text>")
    # 左：三路来源
    src = [("电解水 electrolysis_water", "水 500 mB + 6,400 FE → H₂ 500 + O₂ 250", "#34c7a8", "#102724"),
           ("氯碱 chlor_alkali", "NaCl 液 1000 + 6,400 FE → Cl₂ 500 + H₂ 500 + NaOH", "#3d9be9", "#131e2b"),
           ("蒸汽重整 gas_reform_*", "1 煤 + 水 1000 + 6,840 FE → CO 1000 + H₂ 1000", "#9aa7b4", "#241a14")]
    for i, (t, sub, col, bg) in enumerate(src):
        y = 44 + i * 84
        _box(S, 12, y, 262, 66, t, [sub], col, bg, 12, 9.5)
        S.append(_arrow(276, y + 33, 306, 178, col, 1.8, 6))
    # 中左：储气
    _box(S, 310, 60, 150, 62, "H₂ 罐", ["32,000 mB · 只进不出", "只收 hydrogen"], "#34c7a8", "#102724", 13, 9.5)
    _box(S, 310, 150, 150, 62, "O₂ 罐", ["16,000 mB · 只进不出", "只收 oxygen"], "#3d9be9", "#131e2b", 13, 9.5)
    _box(S, 310, 240, 150, 62, "水罐", ["32,000 mB · 副产", "只出 water"], "#58b6e8", "#102428", 13, 9.5)
    S.append(_arrow(462, 91, 500, 130, "#34c7a8", 2.2, 6))
    S.append(_arrow(462, 181, 500, 160, "#3d9be9", 2.2, 6))
    S.append("<text x='478' y='112' font-size='10' fill='#a8f0dd' text-anchor='middle'>2 份</text>")
    S.append("<text x='478' y='186' font-size='10' fill='#7cc4f7' text-anchor='middle'>1 份</text>")
    # 中：电堆
    S.append("<rect x='504' y='74' width='208' height='150' rx='12' fill='#17222a' stroke='#6fb3c9' stroke-width='2.2'/>")
    S.append("<text x='608' y='100' font-size='16' font-weight='700' fill='#cfe6ee' text-anchor='middle'>紧凑电堆核心 fx ×8（2×2×2）</text>")
    S.append("<text x='608' y='120' font-size='11' fill='#9fc6e0' text-anchor='middle'>2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE</text>")
    S.append("<text x='608' y='138' font-size='11' fill='#9fc6e0' text-anchor='middle'>1,024 单元/t = 满功率 16,384 FE/t</text>")
    S.append("<text x='608' y='157' font-size='11' fill='#93a0ad' text-anchor='middle'>满功率：H₂ 2,048 + O₂ 1,024 mB/t</text>")
    S.append("<text x='608' y='175' font-size='11' fill='#93a0ad' text-anchor='middle'>→ 水 2,048 mB/t + FE 16,384/t</text>")
    S.append("<text x='608' y='197' font-size='10' fill='#e6b450' text-anchor='middle'>能量账：8 FE / mB H₂（电解 12.8 → 62.5%）</text>")
    S.append("<text x='608' y='213' font-size='10' fill='#93a0ad' text-anchor='middle'>应力 128 SU · 电堆核心 fx ×8 · 水气平衡歧管 fw ×2 · 电控逆变柜 fk ×2</text>")
    # 右：出电 + 水
    _box(S, 752, 60, 250, 66, "FE 出电 · machine_fe_port", ["(6,0,3) 朝南 · 最大 16,384 FE/t", "FE 缓冲 128,000 FE（满功率 7.8 刻）"], "#e6b450", "#2b1e10", 13, 9.5)
    _box(S, 752, 150, 250, 66, "副产水 · FLUID_OUT", ["(0,0,3) 朝南 · 2,048 mB/t（满功率）", "水满 → 停堆；可回送电解池"], "#58b6e8", "#102428", 13, 9.5)
    S.append(_arrow(714, 110, 750, 92, "#e6b450", 2.4, 7))
    S.append(_arrow(646, 226, 646, 324, "#58b6e8", 2.2, 6))
    S.append("<path d='M646,318 L340,318 L340,306' fill='none' stroke='#58b6e8' stroke-width='2.0' stroke-dasharray='6 4'/>")
    S.append(_arrow(340, 322, 340, 306, "#58b6e8", 2.0, 6))
    S.append("<text x='492' y='326' font-size='10.5' fill='#8fe6dc' text-anchor='middle'>水闭环：500 mB 水 → 电解 → 500 H₂ + 250 O₂ → 电堆 → 500 水（净耗水 0）</text>")
    S.append("<text x='16' y='%d' font-size='10.5' fill='#93a0ad'>注：水闭环不产能量——电解消耗 6,400 FE，电堆只放回 4,000 FE（往返 62.5%%）；本机是「储能式 / 副产氢消纳」电源，不是永动机。</text>" % (H - 8))
    S.append("</svg>")
    return "".join(S)


def svg_state():
    """状态机示意。"""
    W, H = 1020, 300
    S = [_svg_open(W, H, "氢氧燃料电池发电机组状态机")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>状态机：每刻先算 u = min(1024, FE 余量//16, H₂//2, O₂, 水余量//2)；u=0 按下列优先级报停堆原因，u≥1 运行</text>")
    nodes = [
        (20, 60, "未成型", "UNFORMED", "#9aa7b4", "#161b20"),
        (190, 60, "缺氢 NO_H2", "H₂ < 2 mB", "#34c7a8", "#102724"),
        (360, 60, "缺氧 NO_O2", "O₂ < 1 mB", "#3d9be9", "#131e2b"),
        (530, 60, "水满 WATER_FULL", "水余量 < 2 mB", "#58b6e8", "#102428"),
        (700, 60, "FE 满 FE_FULL", "FE 余量 < 16", "#e6b450", "#2b1e10"),
        (870, 60, "应力不足", "RPM = 0 / < 128 SU", "#9aa7b4", "#241a14"),
    ]
    for x, y, t, sub, col, bg in nodes:
        S.append("<rect x='%d' y='%d' width='140' height='52' rx='8' fill='%s' stroke='%s' stroke-width='1.6'/>" % (x, y, bg, col))
        S.append("<text x='%d' y='%d' font-size='11.5' font-weight='700' fill='%s' text-anchor='middle'>%s</text>" % (x + 70, y + 21, col, esc(t)))
        S.append("<text x='%d' y='%d' font-size='9.5' fill='#93a0ad' text-anchor='middle'>%s</text>" % (x + 70, y + 38, esc(sub)))
    # 运行 / 满功率
    S.append("<rect x='190' y='190' width='300' height='62' rx='10' fill='#102724' stroke='#34c7a8' stroke-width='2.0'/>")
    S.append("<text x='340' y='216' font-size='14' font-weight='700' fill='#8fe6dc' text-anchor='middle'>运行中 RUNNING</text>")
    S.append("<text x='340' y='236' font-size='10.5' fill='#93a0ad' text-anchor='middle'>1 ≤ u ≤ 1,023 单元/t · 部分功率（按可用余量等比节流）</text>")
    S.append("<rect x='540' y='190' width='300' height='62' rx='10' fill='#2b1e10' stroke='#e6b450' stroke-width='2.0'/>")
    S.append("<text x='690' y='216' font-size='14' font-weight='700' fill='#ffcf8f' text-anchor='middle'>满功率 FULL · u = 1,024</text>")
    S.append("<text x='690' y='236' font-size='10.5' fill='#93a0ad' text-anchor='middle'>2,048 H₂ + 1,024 O₂/t → 2,048 水 + 16,384 FE/t</text>")
    # 主路径
    S.append("<path d='M90,112 L90,168 L300,168 L300,188' fill='none' stroke='#7fc98a' stroke-width='2.0'/>")
    S.append(_arrow(300, 176, 300, 190, "#7fc98a", 2.0, 6))
    S.append("<text x='150' y='162' font-size='10' fill='#7fc98a'>六项条件全满足</text>")
    S.append(_arrow(492, 221, 538, 221, "#e6b450", 2.0, 6))
    S.append("<text x='515' y='214' font-size='9.5' fill='#e6b450' text-anchor='middle'>u=1,024</text>")
    S.append("<path d='M690,188 L690,140' fill='none' stroke='#93a0ad' stroke-width='1.6' stroke-dasharray='5 3'/>")
    S.append("<text x='700' y='160' font-size='9.5' fill='#93a0ad'>FE 抽走→恢复</text>")
    S.append("<path d='M300,190 L300,132' fill='none' stroke='#93a0ad' stroke-width='1.6' stroke-dasharray='5 3'/>")
    S.append("<text x='308' y='160' font-size='9.5' fill='#93a0ad'>缺气 / 水满 / FE 满时退回对应停堆态</text>")
    S.append("<text x='16' y='286' font-size='10.5' fill='#93a0ad'>优先级（u=0 时从上到下取第一个）：未成型 → 缺氢 → 缺氧 → 水满 → FE 满 → 应力不足；停堆一律不扣气、不产水、不发电、不占应力。未成型不耗气不出电。</text>")
    S.append("</svg>")
    return "".join(S)


def svg_balance():
    """能量账：电解水 6,400 FE → 燃料电池 4,000 FE（62.5%）+ 各来源对比条。"""
    W, H = 1020, 260
    S = [_svg_open(W, H, "氢氧燃料电池能量回报与制氢成本对比")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>能量账（每批：500 mB H₂ + 250 mB O₂）：电解投入 6,400 FE → 电堆放回 4,000 FE + 500 mB 水（水回电解 = 净耗水 0）；往返 62.5%，不是永动机</text>")
    # 输入条
    x0, scale = 250, 0.085
    S.append("<text x='16' y='74' font-size='12' fill='#93a0ad'>投入（电解水）</text>")
    S.append("<rect x='%d' y='58' width='%.0f' height='26' rx='5' fill='#7a3a2a' stroke='#e08b5a'/>" % (x0, 6400 * scale))
    S.append("<text x='%d' y='76' font-size='11.5' font-weight='700' fill='#ffd9c2'>6,400 FE（100 刻 × 64 FE/t）</text>" % (x0 + 10))
    S.append("<text x='16' y='122' font-size='12' fill='#93a0ad'>产出（电堆）</text>")
    S.append("<rect x='%d' y='106' width='%.0f' height='26' rx='5' fill='#1f4a44' stroke='#34c7a8'/>" % (x0, 4000 * scale))
    S.append("<text x='%d' y='124' font-size='11.5' font-weight='700' fill='#bff0ec'>4,000 FE（250 单元 × 16 FE）</text>" % (x0 + 10))
    S.append("<text x='%d' y='124' font-size='11.5' fill='#e08b5a'>差 −2,400 FE（效率 62.5%%）</text>" % (x0 + 4000 * scale + 12))
    # 各来源每 1000 H2 的 FE 对比
    S.append("<text x='16' y='170' font-size='12' fill='#93a0ad'>每 1,000 mB H₂ 的电量口径对比：</text>")
    bars = [("电解水制氢成本", 12800, "#e08b5a", "12,800 FE（12.8/mB）"),
            ("电堆放回（本机）", 8000, "#34c7a8", "8,000 FE（8/mB）"),
            ("蒸汽重整（气化+蒸汽，不含煤价）", 6840, "#3d9be9", "6,840 FE + 1 煤"),
            ("直接烧煤（火电）", 64000, "#e6b450", "64,000 FE / 煤（对照）")]
    bx = 250
    sc2 = 0.0085
    for i, (lab, v, col, txt) in enumerate(bars):
        y = 186 + i * 17
        S.append("<text x='240' y='%d' font-size='10' fill='#93a0ad' text-anchor='end'>%s</text>" % (y + 10, esc(lab)))
        S.append("<rect x='%d' y='%d' width='%.0f' height='12' rx='3' fill='%s' opacity='0.85'/>" % (bx, y, v * sc2, col))
        S.append("<text x='%d' y='%d' font-size='9.5' fill='#c9d2da'>%s</text>" % (bx + v * sc2 + 6, y + 10, esc(txt)))
    S.append("</svg>")
    return "".join(S)


def svg_research_local():
    """本机研究树局部：前置 → fuel_cell_power → 解锁 + 规划子节点。"""
    W, H = 1020, 470
    S = [_svg_open(W, H, "氢氧燃料电池研究树位置图")]
    S.append("<text x='16' y='24' font-size='11' fill='#93a0ad'>灰 = 既有前置节点 · 橙 = 本机所属新节点（建议 P3 r5 · gas）· 蓝 = 下游规划节点（概念）</text>")
    pre = RESEARCH["prereq"]
    py = [40, 110, 180, 250]
    for (nid, meta, br, zh), yy in zip(pre, py):
        _box(S, 14, yy, 196, 50, nid, [zh + " · " + meta + " · " + br], "#9aa7b4", "#161b20", 11.5, 9.5)
        S.append(_arrow(212, yy + 25, 262, 160, "#9aa7b4", 1.6, 5))
    # 中心
    S.append("<rect x='264' y='104' width='300' height='124' rx='11' fill='#2b1e10' stroke='#e6b450' stroke-width='2.2'/>")
    S.append("<text x='414' y='128' font-size='16' font-weight='700' fill='#ffcf8f' text-anchor='middle'>fuel_cell_power</text>")
    S.append("<text x='414' y='147' font-size='11' fill='#e6b450' text-anchor='middle'>氢氧燃料电池 · gas 分支 · P3 r5（建议）</text>")
    S.append("<text x='414' y='164' font-size='10' fill='#93a0ad' text-anchor='middle'>12 卡 / 16,000 FE / 120 s · 样件 graphite_electrode</text>")
    S.append("<text x='414' y='182' font-size='10.5' fill='#e9dcc0' text-anchor='middle'>解锁：fuel_cell_plant + 中控台 + 3 专属件</text>")
    S.append("<text x='414' y='199' font-size='10' fill='#93a0ad' text-anchor='middle'>+ 蓝图「氢氧燃料电池发电机组蓝图.nbt」</text>")
    S.append("<text x='414' y='216' font-size='9.5' fill='#93a0ad' text-anchor='middle'>MACHINE_STAGE['fuel_cell_plant'] = 'P3'</text>")
    # 解锁框
    S.append(_arrow(566, 150, 600, 150, "#e6b450", 2.2, 6))
    S.append("<rect x='602' y='34' width='404' height='228' rx='10' fill='#151c22' stroke='#3b4a58' stroke-width='1.4'/>")
    S.append("<text x='618' y='58' font-size='13' font-weight='700' fill='#6fb3c9'>fuel_cell_power 解锁 / 实装内容（建议）</text>")
    lines = [
        ("机器", ["fuel_cell_plant 氢氧燃料电池发电机组（7×4×4 紧凑版）", "中控台 machine_console_fuel_cell_plant"]),
        ("专属件", ["v5s_fcp_core · v5s_fcp_ctrl · v5s_fcp_balance", "（3 件 · 紧凑版新做；旧 5 件弃用）"]),
        ("配方/数据", ["craft_machine_console_fuel_cell_plant（建议）", "蓝图「氢氧燃料电池发电机组蓝图.nbt」· 手册条目"]),
        ("门禁", ["MACHINE_STAGE['fuel_cell_plant'] = 'P3'", "unlock.machine = fuel_cell_plant（建议）"]),
    ]
    ly = 84
    for k, vs in lines:
        S.append("<text x='618' y='%d' font-size='10.5' font-weight='700' fill='#e6b450'>%s</text>" % (ly, k))
        for j, v in enumerate(vs):
            S.append("<text x='692' y='%d' font-size='10' fill='#c9d2da'>%s</text>" % (ly + j * 15, esc(v)))
        ly += len(vs) * 15 + 10
    # 下游规划节点
    xs = [(60, "solar_power", "太阳能光伏电站（规划）", "P3 r6 · metal（建议）· 16 卡/24k/150s", "前置：fuel_cell_power · crystal_puller · tier_10um · polisher"),
          (540, "rtg_power", "同位素温差电池（规划）", "P4 r6 · metal（建议）· 16 卡/24k/150s", "前置：fuel_cell_power · vacuum_arc_furnace · tier_3um · zone_refiner")]
    for x, nid, t1, t2, t3 in xs:
        S.append("<rect x='%d' y='330' width='420' height='86' rx='9' fill='#131e25' stroke='#3d9be9' stroke-width='1.5' stroke-dasharray='6 4'/>" % x)
        S.append("<text x='%d' y='354' font-size='13' font-weight='700' fill='#7cc4f7' text-anchor='middle'>%s · %s</text>" % (x + 210, nid, esc(t1)))
        S.append("<text x='%d' y='374' font-size='10.5' fill='#93a0ad' text-anchor='middle'>%s</text>" % (x + 210, esc(t2)))
        S.append("<text x='%d' y='394' font-size='9.5' fill='#c9d2da' text-anchor='middle'>%s</text>" % (x + 210, esc(t3)))
    S.append("<path d='M414,228 L414,296 L270,296 L270,328' fill='none' stroke='#3d9be9' stroke-width='1.8' stroke-dasharray='5 4'/>")
    S.append(_arrow(270, 316, 270, 330, "#3d9be9", 1.8, 6))
    S.append("<path d='M414,228 L414,296 L750,296 L750,328' fill='none' stroke='#3d9be9' stroke-width='1.8' stroke-dasharray='5 4'/>")
    S.append(_arrow(750, 316, 750, 330, "#3d9be9", 1.8, 6))
    S.append("<text x='16' y='448' font-size='10.5' fill='#93a0ad'>阶段 / 阶 / 成本自洽：fuel_cell_power（P3 r5 · 12 卡/16,000 FE/120 s）≥ 全部前置（最高 thermal_power P2 r3 · 8 卡/8,000 FE/75 s）；</text>")
    S.append("<text x='16' y='464' font-size='10.5' fill='#93a0ad'>solar_power（P3 r6）与 rtg_power（P4 r6）为规划节点，标「规划 / 概念，未设计细节」，成本 / 前置均为建议值，待拍板。</text>")
    S.append("</svg>")
    return "".join(S)


def svg_lineup_tree():
    """特色发电线路研究分支：既有节点 → fuel_cell_power → solar_power / rtg_power。"""
    W, H = 1040, 640
    S = [_svg_open(W, H, "特色发电线路研究树分支图")]
    S.append("<text x='16' y='24' font-size='11' fill='#93a0ad'>灰 = 既有节点（已实装 / 已入树）· 橙 = 本套件建议新节点（燃料电池 P3 r5 · 已出设计预览）· 蓝虚线 = 规划节点（概念，未设计细节）</text>")
    # 既有前置（左列）
    left = [
        (44, "thermal_power", "火力发电机组", "P2 r3 · metal · 8k/8k/75s"),
        (104, "steam_reformer", "蒸汽重整炉", "P1 r2 · gas · 6k/6k/60s"),
        (164, "cryo_air_tower", "深冷空分塔", "P1 r2 · gas · 6k/6k/60s"),
        (224, "electrolysis", "电解", "P0 r1 · chem · 4k/4k/45s"),
    ]
    for y, nid, zh, meta in left:
        _box(S, 14, y, 196, 50, nid, [zh + " · " + meta], "#9aa7b4", "#161b20", 11.5, 9.5)
        S.append(_arrow(212, y + 25, 300, 168, "#9aa7b4", 1.6, 5))
    # fuel_cell_power
    S.append("<rect x='302' y='104' width='274' height='128' rx='11' fill='#2b1e10' stroke='#e6b450' stroke-width='2.2'/>")
    S.append("<text x='439' y='130' font-size='16' font-weight='700' fill='#ffcf8f' text-anchor='middle'>fuel_cell_power</text>")
    S.append("<text x='439' y='149' font-size='11.5' fill='#e6b450' text-anchor='middle'>氢氧燃料电池 · P3 r5 · gas</text>")
    S.append("<text x='439' y='166' font-size='10' fill='#93a0ad' text-anchor='middle'>12 卡 / 16,000 FE / 120 s</text>")
    S.append("<text x='439' y='184' font-size='10.5' fill='#e9dcc0' text-anchor='middle'>解锁 fuel_cell_plant（7×4×4）</text>")
    S.append("<text x='439' y='201' font-size='10' fill='#93a0ad' text-anchor='middle'>16,384 FE/t · 128,000 FE 缓冲 · 3 专属件</text>")
    S.append("<text x='439' y='218' font-size='9.5' fill='#7fc98a' text-anchor='middle'>✔ 已出设计预览（尚未实装）</text>")
    # solar extra prereqs
    extra_s = [(44, "crystal_puller", "直拉单晶炉", "P2 r4 · metal · 10k/12k/90s"),
               (104, "tier_10um", "10μm 制程", "P3 r5 · mask · 12k/16k/120s"),
               (164, "polisher", "抛光机", "P1 r2 · chem · 6k/6k/60s")]
    for y, nid, zh, meta in extra_s:
        _box(S, 14, 300 + y, 196, 46, nid, [zh + " · " + meta], "#9aa7b4", "#161b20", 11, 9)
    # solar node
    S.append("<rect x='302' y='324' width='274' height='104' rx='11' fill='#131e25' stroke='#3d9be9' stroke-width='1.8' stroke-dasharray='6 4'/>")
    S.append("<text x='439' y='350' font-size='15' font-weight='700' fill='#7cc4f7' text-anchor='middle'>solar_power（规划）</text>")
    S.append("<text x='439' y='369' font-size='11' fill='#3d9be9' text-anchor='middle'>太阳能光伏电站 · P3 r6 · metal（建议）</text>")
    S.append("<text x='439' y='386' font-size='10' fill='#93a0ad' text-anchor='middle'>16 卡 / 24,000 FE / 150 s（建议）</text>")
    S.append("<text x='439' y='404' font-size='10' fill='#93a0ad' text-anchor='middle'>白天 8,192–16,384 FE/t · 夜间 0 · 无燃料</text>")
    S.append("<text x='439' y='419' font-size='9.5' fill='#93a0ad' text-anchor='middle'>⏳ 概念，未设计细节</text>")
    S.append(_arrow(439, 234, 439, 322, "#3d9be9", 1.8, 6))
    for y in (330, 376, 422):
        S.append(_arrow(212, y, 300, 376, "#9aa7b4", 1.5, 5))
    # rtg extra prereqs（右下）
    extra_r = [(44, "vacuum_arc_furnace", "真空电弧炉", "P3 r4 · metal · 10k/12k/90s"),
               (104, "tier_3um", "3μm 制程", "P4 r6 · mask · 16k/24k/150s"),
               (164, "zone_refiner", "区域熔炼炉", "P2 r3 · metal · 8k/8k/75s")]
    for y, nid, zh, meta in extra_r:
        _box(S, 640, 300 + y, 186, 46, nid, [zh + " · " + meta], "#9aa7b4", "#161b20", 11, 9)
    S.append("<rect x='640' y='468' width='386' height='104' rx='11' fill='#131e25' stroke='#3d9be9' stroke-width='1.8' stroke-dasharray='6 4'/>")
    S.append("<text x='833' y='494' font-size='15' font-weight='700' fill='#7cc4f7' text-anchor='middle'>rtg_power（规划）</text>")
    S.append("<text x='833' y='513' font-size='11' fill='#3d9be9' text-anchor='middle'>同位素温差电池机组 · P4 r6 · metal（建议）</text>")
    S.append("<text x='833' y='530' font-size='10' fill='#93a0ad' text-anchor='middle'>16 卡 / 24,000 FE / 150 s（建议）</text>")
    S.append("<text x='833' y='547' font-size='10' fill='#93a0ad' text-anchor='middle'>恒定 32,768 FE/t · 燃料棒 1 根 / 24 h · 5×5×5</text>")
    S.append("<text x='833' y='562' font-size='9.5' fill='#93a0ad' text-anchor='middle'>⏳ 概念，未设计细节</text>")
    S.append("<path d='M576,196 L606,196 L606,520 L638,520' fill='none' stroke='#3d9be9' stroke-width='1.8' stroke-dasharray='5 4'/>")
    S.append(_arrow(626, 520, 640, 520, "#3d9be9", 1.8, 6))
    for y in (474, 520, 566):
        S.append(_arrow(612, y, 638, 520, "#9aa7b4", 1.5, 5))
    S.append("<text x='16' y='620' font-size='10.5' fill='#93a0ad'>拓扑自洽：fuel_cell_power（P3 r5 · 12 卡/16,000 FE/120 s）不早于 / 不便宜于任何前置（最高 thermal_power P2 r3、steam_reformer P1 r2、cryo_air_tower P1 r2、electrolysis P0 r1）；</text>")
    S.append("<text x='16' y='636' font-size='10.5' fill='#93a0ad'>solar_power（P3 r6）≥ fuel_cell_power（P3 r5）与 tier_10um（P3 r5）；rtg_power（P4 r6）≥ tier_3um（P4 r6）且成本相同。树总量 61 → 64（+3；其中 2 个为规划节点）。</text>")
    S.append("</svg>")
    return "".join(S)


def svg_energy_flow():
    """能源流向图：三路制氢 → 电堆 → FE 母线 → 负载 / 9 档电池 + CA 连接器削峰填谷。"""
    W, H = 1060, 500
    S = [_svg_open(W, H, "特色发电线路能源流向与削峰填谷示意图")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>能源流向：制氢（电解水 / 氯碱 / 蒸汽重整）→ H₂ / O₂ 储气罐 → 燃料电池 → FE 母线 + 水（回电解）；电池 T0–T8 + CA 连接器 / 电池组做削峰填谷</text>")
    # 左：发电
    _box(S, 14, 44, 200, 62, "电解水", ["水 + 6,400 FE → H₂ 500 + O₂ 250", "12.8 FE / mB H₂"], "#34c7a8", "#102724", 12.5, 9.5)
    _box(S, 14, 118, 200, 62, "氯碱", ["NaCl 液 + 6,400 FE", "→ Cl₂ 500 + H₂ 500 + NaOH 1000"], "#3d9be9", "#131e2b", 12.5, 9.5)
    _box(S, 14, 192, 200, 62, "蒸汽重整", ["1 煤 + 水 1000 + 6,840 FE", "→ CO 1000 + H₂ 1000"], "#9aa7b4", "#241a14", 12.5, 9.5)
    _box(S, 14, 266, 200, 62, "大气收集 + 深冷空分", ["空气 4000 + 2,400 FE → O₂ 档", "补氧（无电解氢时）"], "#9aa7b4", "#161b20", 12.5, 9.5)
    # 储气罐
    _box(S, 244, 70, 150, 62, "H₂ 储气罐", ["4,000 mB / 格（可合并）", "燃料电池罐 32,000 mB"], "#34c7a8", "#102724", 12.5, 9.5)
    _box(S, 244, 150, 150, 62, "O₂ 储气罐", ["4,000 mB / 格（可合并）", "燃料电池罐 16,000 mB"], "#3d9be9", "#131e2b", 12.5, 9.5)
    _box(S, 244, 236, 150, 62, "水罐 / 电解池", ["副产水 2,048 mB/t", "回送电解 → 闭环"], "#58b6e8", "#102428", 12.5, 9.5)
    S.append(_arrow(216, 74, 242, 96, "#34c7a8", 1.8, 6))
    S.append(_arrow(216, 148, 242, 104, "#3d9be9", 1.8, 6))
    S.append(_arrow(216, 222, 242, 172, "#3d9be9", 1.8, 6))
    S.append(_arrow(216, 296, 242, 196, "#9aa7b4", 1.8, 6))
    # 发电梯队
    gens = [
        (430, 44, "① 火力发电机组", "thermal_power_unit · 已实装", "P2 r3 · 8,192 FE/t · 缓冲 128,000", "吃煤 / 岩浆 + 水；烟囱", "#e6b450", "#2b1e10"),
        (430, 140, "② 氢氧燃料电池", "fuel_cell_plant · 设计预览", "P3 r5 · 16,384 FE/t · 缓冲 128,000", "吃 H₂ 2,048 + O₂ 1,024 mB/t；副产水", "#34c7a8", "#102724"),
        (430, 236, "③ 太阳能光伏电站", "solar_pv_plant · 规划 / 概念", "P3 r6 · 白天 8,192–16,384 FE/t · 夜间 0", "无燃料；露天白天晴天；占地大", "#3d9be9", "#131e2b"),
        (430, 332, "④ 同位素温差电池", "rtg_power_cell · 终局规划 / 概念", "P4 r6 · 恒定 32,768 FE/t · 缓冲 128,000", "燃料棒 1 根 / 24 h · 5×5×5 · 免管网", "#9aa7b4", "#241a14"),
    ]
    for x, y, t, sub, p, fuel, col, bg in gens:
        S.append("<rect x='%d' y='%d' width='330' height='78' rx='10' fill='%s' stroke='%s' stroke-width='1.8'/>" % (x, y, bg, col))
        S.append("<text x='%d' y='%d' font-size='13.5' font-weight='700' fill='%s'>%s</text>" % (x + 12, y + 20, col, esc(t)))
        S.append("<text x='%d' y='%d' font-size='10' fill='#93a0ad'>%s</text>" % (x + 12, y + 37, esc(sub)))
        S.append("<text x='%d' y='%d' font-size='10.5' fill='#e9dcc0'>%s</text>" % (x + 12, y + 53, esc(p)))
        S.append("<text x='%d' y='%d' font-size='9.5' fill='#93a0ad'>%s</text>" % (x + 12, y + 69, esc(fuel)))
    S.append(_arrow(394, 150, 428, 80, "#93a0ad", 1.6, 5))
    S.append("<path d='M394,150 L410,150 L410,168 L428,168' fill='none' stroke='#34c7a8' stroke-width='1.8'/>")
    S.append(_arrow(412, 168, 428, 168, "#34c7a8", 1.8, 6))
    S.append(_arrow(548, 122, 548, 138, "#93a0ad", 1.6, 5))
    # 母线
    S.append("<rect x='780' y='44' width='70' height='366' rx='8' fill='#2b1e10' stroke='#e6b450' stroke-width='1.8'/>")
    S.append("<text x='815' y='215' font-size='12' font-weight='700' fill='#ffcf8f' text-anchor='middle' transform='rotate(-90 815 215)'>FE 母线 · 16,384 FE/t 级</text>")
    for y in (83, 179, 275, 371):
        S.append(_arrow(760, y, 778, y, "#e6b450", 1.8, 6))
    # 右：负载 + 储能
    _box(S, 874, 44, 172, 70, "负载", ["机器 / 中控 / 研究终端", "研究终端 520–1,008 FE/s"], "#e6b450", "#2b1e10", 12.5, 9.5)
    _box(S, 874, 130, 172, 70, "9 档电池 T0–T8", ["单块 512k → 131M FE", "充满放 1:1 无损耗"], "#6fb3c9", "#131e25", 12.5, 9.5)
    _box(S, 874, 216, 172, 70, "CA 连接器 / 电池组", ["小 1,000 · 大 5,000 FE/t", "T3+ 需多面大连接器"], "#9aa7b4", "#161b20", 12.5, 9.5)
    _box(S, 874, 302, 172, 70, "CA 蓄能块（对照）", ["2,000,000 FE · 5,000 FE/t", "T3 起工法电池容量 / 功率双超"], "#9aa7b4", "#241a14", 12.5, 9.5)
    S.append(_arrow(850, 78, 872, 78, "#e6b450", 1.8, 6))
    S.append(_arrow(850, 165, 872, 165, "#e6b450", 1.8, 6))
    S.append(_arrow(872, 165, 852, 165, "#6fb3c9", 1.6, 5))
    S.append(_arrow(850, 250, 872, 250, "#e6b450", 1.8, 6))
    S.append(_arrow(872, 250, 852, 250, "#6fb3c9", 1.6, 5))
    # 底部削峰填谷说明
    S.append("<rect x='14' y='420' width='1032' height='64' rx='9' fill='#151c22' stroke='#3b4a58' stroke-width='1.4'/>")
    S.append("<text x='28' y='441' font-size='11.5' fill='#6fb3c9'>削峰填谷（光储 / 氢储）：白天光伏 8,192–16,384 FE/t → 负载 + 给 T0–T8 电池充电（CA 大连接器 5,000 FE/t/面）；夜间光伏 0 → 电池放电顶负载（T5 起放电 ≥ 16k FE/t，T8 放 262,144 FE/t）；</text>")
    S.append("<text x='28' y='460' font-size='11.5' fill='#6fb3c9'>燃料电池 16,384 FE/t 作清洁基荷 / 消纳副产氢（电解闭环 62.5%）；火电 8,192 FE/t 作兜底；RTG 32,768 FE/t 恒定作终局基荷。燃料电池满功率 16,384 FE/t 需 4 面 CA 大连接器（5,000 FE/t/面）。</text>")
    S.append("<text x='28' y='476' font-size='10.5' fill='#93a0ad'>电池数值读自 预览/储能电池-20261229/设计.md（T0–T8 九档；CA 蓄能块 2,000,000 FE / 5,000 FE/t / 100%）。规划机器为概念，仅作能源流示意。</text>")
    S.append("</svg>")
    return "".join(S)


def svg_daynight():
    """昼夜输出曲线（t=0 日出 / 6000 正午 / 12000 日落 / 18000 午夜）。"""
    W, H = 1020, 300
    L, R, T, B = 64, 984, 44, 236
    S = [_svg_open(W, H, "特色发电线路昼夜输出曲线")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>昼夜输出曲线：横轴 = 世界 dayTime（0 日出 · 6000 正午 · 12000 日落 · 18000 午夜）· 纵轴 FE/t（0–32,768）</text>")
    # 夜幕背景
    S.append("<rect x='%.1f' y='%d' width='%.1f' height='%d' fill='#0d1420' opacity='0.8'/>" % (L + (R - L) * 0.5, T, (R - L) * 0.5, B - T))
    S.append("<rect x='%.1f' y='%d' width='%.1f' height='%d' fill='#1a2433' opacity='0.35'/>" % (L, T, (R - L) * 0.25, B - T))
    S.append("<rect x='%.1f' y='%d' width='%.1f' height='%d' fill='#1a2433' opacity='0.35'/>" % (L + (R - L) * 0.75, T, (R - L) * 0.25, B - T))
    maxv = 32768
    def px(t): return L + (R - L) * t / 24000.0
    def py(v): return B - (B - T) * v / maxv
    for v in (0, 8192, 16384, 24576, 32768):
        S.append("<line x1='%d' y1='%.1f' x2='%d' y2='%.1f' stroke='#2a333c' stroke-width='1'/>" % (L, py(v), R, py(v)))
        S.append("<text x='%d' y='%.1f' font-size='10' fill='#93a0ad' text-anchor='end'>%s</text>" % (L - 6, py(v) + 4, fmt(v)))
    for t, lab in ((0, "0 日出"), (6000, "6000 正午"), (12000, "12000 日落"), (18000, "18000 午夜"), (24000, "24000")):
        S.append("<line x1='%.1f' y1='%d' x2='%.1f' y2='%d' stroke='#2a333c' stroke-width='1'/>" % (px(t), T, px(t), B))
        S.append("<text x='%.1f' y='%d' font-size='10' fill='#93a0ad' text-anchor='middle'>%s</text>" % (px(t), B + 16, lab))
    S.append("<text x='%d' y='%d' font-size='10' fill='#5f6b77' text-anchor='middle'>夜间</text>" % (int(px(15000)), B - 8))
    S.append("<text x='%d' y='%d' font-size='10' fill='#5f6b77' text-anchor='middle'>夜间</text>" % (int(px(21000)), B - 8))
    # 曲线
    def poly(fn, col, w=2.4, dash=False):
        pts = []
        for i in range(0, 481):
            t = i * 50
            v = fn(t)
            pts.append("%.1f,%.1f" % (px(t), py(v)))
        S.append("<polyline points='%s' fill='none' stroke='%s' stroke-width='%.1f'%s/>"
                 % (" ".join(pts), col, w, " stroke-dasharray='6 4'" if dash else ""))
    poly(lambda t: 32768, "#9aa7b4", 2.4)
    poly(lambda t: 16384, "#34c7a8", 2.4)
    poly(lambda t: 8192, "#e6b450", 2.4)
    poly(lambda t: 5215, "#9aa7b4", 1.8, True)  # 光伏日均参考线（全天均摊 ≈ 5,215）
    poly(solar_power, "#3d9be9", 3.0)
    # 图例
    lg = [(16, 262, "#9aa7b4", "④ RTG 32,768 恒定（终局规划）"),
          (232, 262, "#34c7a8", "② 燃料电池 16,384 恒定（需持续供气）"),
          (486, 262, "#e6b450", "① 火电 8,192（燃料允许时）"),
          (706, 262, "#3d9be9", "③ 光伏 P(t)=16,384·sin(πt/12000)，夜间 0（规划估算）")]
    for x, y, col, lab in lg:
        S.append("<line x1='%d' y1='%d' x2='%d' y2='%d' stroke='%s' stroke-width='3'/>" % (x, y, x + 22, y, col))
        S.append("<text x='%d' y='%d' font-size='10.5' fill='#c9d2da'>%s</text>" % (x + 28, y + 4, esc(lab)))
    S.append("<text x='16' y='286' font-size='10' fill='#93a0ad'>光伏日均估算：16,384 × 12,000 × 2/π ≈ %s FE/日 ÷ 24,000 刻 ≈ %.0f FE/t（全天均摊；晴天）· 雨天 / 雷暴按折减（建议 50%% / 20%%，待拍板）。</text>"
             % (fmt(round(SOLAR["daily_fe"])), SOLAR["avg_fe"]))
    S.append("</svg>")
    return "".join(S)


def svg_density():
    """单位占地输出对比（FE/t 每非空气格）条形图。"""
    W, H = 1020, 250
    rows = [
        ("① 火电 thermal_power_unit（已实装）", 8192 / 382, "#e6b450", "8,192 FE/t ÷ 382 格 = 21.45"),
        ("② 燃料电池 fuel_cell_plant（紧凑版设计）", 16384 / N_SOLID, "#34c7a8", "16,384 FE/t ÷ %d 格 = %.2f" % (N_SOLID, DEN_SOLID)),
        ("③ 光伏 solar_pv_plant（规划 · 正午估算）", 16384 / 420, "#3d9be9", "16,384 FE/t ÷ ≈420 格 = 39.01（日均为 12.4）"),
        ("④ RTG rtg_power_cell（终局规划估算）", 32768 / 86, "#9aa7b4", "32,768 FE/t ÷ ≈86 格 = 381.02"),
    ]
    S = [_svg_open(W, H, "特色发电线路单位占地输出对比")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>单位占地输出对比（FE/t 每非空气格）：火电 vs 燃料电池 vs 光伏（正午） vs RTG（终局）；规划 / 估算值标虚线</text>")
    x0, scale = 330, 1.0
    for i, (lab, v, col, txt) in enumerate(rows):
        y = 46 + i * 44
        S.append("<text x='322' y='%d' font-size='10.5' fill='#c9d2da' text-anchor='end'>%s</text>" % (y + 18, esc(lab)))
        S.append("<rect x='%d' y='%d' width='%.1f' height='24' rx='4' fill='%s' opacity='0.9'%s/>"
                 % (x0, y, v * scale, col, " stroke-dasharray='4 3'" if i >= 2 else ""))
        S.append("<text x='%.1f' y='%d' font-size='10.5' fill='#e9edf0'>%s FE/t/格 · %s</text>" % (x0 + v * scale + 8, y + 17, ("%.2f" % v), esc(txt)))
    S.append("<text x='16' y='236' font-size='10' fill='#93a0ad'>口径：满功率（火电 / 燃料电池 / RTG）或正午峰值（光伏）/ 机器非空气格数；光伏日均为 5,215 FE/t → 12.4 FE/t/格。包围盒口径：火电 11.67、燃料电池 146.29 FE/t 每包围盒格（12.5×）；非空气 55 / 112 = 49.1%（≤55%，空气 57 = 50.9%）。</text>")
    S.append("</svg>")
    return "".join(S)


# ═══════════════════════════════════════════════════════════════════════════
# HTML 片段
# ═══════════════════════════════════════════════════════════════════════════
def layer_table(layers, y, cellfn):
    nz = len(layers[y])
    nx = len(layers[y][0])
    T = ["<div class='layerwrap'><table class='lgrid'>"]
    T.append("<tr><th class='rowh'>z \\ x</th>" + "".join(
        "<th>x=%d%s</th>" % (x, " 西" if x == 0 else (" 东" if x == nx - 1 else "")) for x in range(nx)) + "</tr>")
    for z in range(nz):
        row = layers[y][z]
        zl = {0: "z=0 · 北/后", nz - 1: "z=%d · 南/前" % (nz - 1)}.get(z, "z=%d" % z)
        T.append("<tr><th class='rowh'>%s</th>" % zl)
        for x in range(nx):
            m = cellfn(row[x])
            if m["kind"] == "air":
                T.append("<td><div class='cell air'>空气</div></td>")
                continue
            face = ""
            if m.get("fstr"):
                face = "<span class='fc'>%s</span>" % esc(FACE_ARROW.get(m["fstr"], m["fstr"]))
            T.append("<td><div class='cell %s' title='%s'><span class='tk'>%s</span><span class='zn'>%s</span>%s</div></td>"
                     % (m["cls"], esc(m["label"] + " · " + m["tok"]), esc(m["tok"]), esc(m["label"]), face))
        T.append("</tr>")
    T.append("</table></div>")
    return "".join(T)


def build_material_table(machine, report):
    st = report["stats"]
    pid_cnt = st["pid_cnt"]
    tc = token_counts(machine.get("layout", ""))
    rows = []
    for tok, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0])):
        base = tok.split(":")[0]
        if base in kit.TOK2PID:
            zh = tok_zh(pretty_tok(tok))
            cls = "通用件"
        else:
            zh = {"fx": "氢氧电堆核心", "fk": "电控逆变柜", "fw": "水气平衡歧管"}.get(base, base)
            cls = "专属件"
        rows.append((tok, zh, cls, n))
    R = ["<div class='rwrap'><table class='rtab' style='min-width:520px'>"
         "<tr><th>layout token</th><th>名称</th><th>类别</th><th>格数</th></tr>"]
    for tok, zh, cls, n in rows:
        R.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td class='num'>%d</td></tr>" % (esc(tok), esc(zh), cls, n))
    R.append("<tr><td colspan='3'><b>合计（含中控台 ×1 + 端口 ×5）</b></td><td class='num'><b>%d</b></td></tr>" % st["n_solid"])
    R.append("</table></div>")
    return "".join(R)


def build_spec_tables():
    """运行规格 + 配平算式 + 制氢来源 + 与火电对比。"""
    S = []
    per20 = SPEC["max_units"] * 20
    S.append("<div class='rwrap'><table class='rtab' style='min-width:860px'>"
             "<tr><th>口径</th><th>H₂ 消耗</th><th>O₂ 消耗</th><th>水产出</th><th>FE 产出</th><th>说明</th></tr>")
    rows = [
        ("1 个电堆单元（原子）", "2 mB", "1 mB", "2 mB", "16 FE", "2 H₂ + O₂ → 2 H₂O + 电（2:1 化学计量，整数单元无舍入误差）"),
        ("1 刻 · 满功率（u = 1,024）", "%s mB" % fmt(SPEC["max_h2"]), "%s mB" % fmt(SPEC["max_o2"]), "%s mB" % fmt(SPEC["max_water"]), "%s FE" % fmt(SPEC["max_fe"]), "满功率 16,384 FE/t = 2× 火电 8,192 FE/t"),
        ("20 刻（1 s）· 满功率", "%s mB" % fmt(per20 * 2), "%s mB" % fmt(per20), "%s mB" % fmt(per20 * 2), "%s FE" % fmt(per20 * 16), "每秒 327,680 FE"),
        ("100 刻（5 s）· 满功率", "%s mB" % fmt(SPEC["max_h2"] * 100), "%s mB" % fmt(SPEC["max_o2"] * 100), "%s mB" % fmt(SPEC["max_water"] * 100), "%s FE" % fmt(SPEC["max_fe"] * 100), "= 409.6 批电解水（电解投入 2,621,440 FE）"),
        ("1 批电解水的氢氧（250 单元）", "500 mB", "250 mB", "500 mB", "4,000 FE", "电解投入 6,400 FE → 往返 62.5%，净 −2,400 FE；水 500 mB 全回收 → 水闭环"),
    ]
    for r in rows:
        S.append("<tr><td><b>%s</b></td><td class='num'>%s</td><td class='num'>%s</td><td class='num'>%s</td><td class='num'>%s</td><td>%s</td></tr>" % tuple(esc(x) for x in r))
    S.append("</table></div>")
    return "".join(S)


def build_balance_table():
    S = ["<div class='rwrap'><table class='rtab' style='min-width:860px'>"
         "<tr><th>项目</th><th>算式</th><th>结果</th><th>结论</th></tr>"]
    rows = [
        ("电解水制氢成本", "6,400 FE ÷ 500 mB H₂", "12.8 FE / mB H₂（O₂ 25.6 FE / mB，为等比副产）", "500 水 + 6,400 FE → 500 H₂ + 250 O₂（100 刻 × 64 FE/t，electrolysis_water.json）"),
        ("燃料电池能量产出", "16 FE ÷ 2 mB H₂", "8 FE / mB H₂（16 FE / mB O₂；2 FE / mB 副产水）", "1 单元 = 2 H₂ + 1 O₂ → 16 FE + 2 水；250 单元 = 500 H₂ + 250 O₂ → 4,000 FE + 500 水"),
        ("往返效率（电解 ↔ 电堆）", "8 ÷ 12.8", "62.5%", "电解闭环净 −2,400 FE / 批（−37.5%）：<b>不能无限刷电</b>；属储能 / 调峰装置"),
        ("满功率 FE/t", "1,024 单元/t × 16 FE", "16,384 FE/t", "= 2 × 火电 8,192；FE 缓冲 128,000（满功率 7.8 刻）"),
        ("满功率耗气", "16,384 ÷ 8 FE/mB", "H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t", "气罐 32,000 / 16,000 mB 可撑 15.6 刻；水罐 32,000 mB 可撑 15.6 刻"),
        ("满功率需氢（台数折算）", "2,048 mB/t ÷ 5 mB/t/台", "≈ 409.6 台电解池满速（或 409.6 台氯碱池副产）", "气体管网：单台 256 RPM 气泵 ≈ 128 mB/t → 满功率需 ≥16 路并联气泵 / 高压储罐阵列（待实测 / 高门槛）"),
        ("占地功率密度", "满功率 ÷ 非空气格", "16,384 ÷ 55 = 297.89 FE/t/格（火电 21.45 → 13.9×）", "包围盒口径 146.29 vs 11.67 FE/t/格（12.5×）；非空气 55/112 = 49.1% ≤ 55%"),
        ("副产水回收", "1 mB 水 / mB H₂", "满功率 2,048 mB/t；= 电解耗水 2,048 mB/t（1:1）", "水闭环：电解 500 水 → 电堆 500 水，净耗水 0；水满则停堆（不自动排空）"),
        ("副产氢路线（氯碱）", "500 H₂（副产）+ 250 O₂ → 4,000 FE", "H₂ 机会成本 ≈ 0（Cl₂ / NaOH 为主产品）", "副产氢消纳：把放空的 H₂ 变成电 + 水；这是本机最划算的用法"),
        ("蒸汽重整路线", "1 煤 + 水 1000 + 6,840 FE → 1000 H₂ + 1000 CO → 8,000 FE（另需 500 O₂）", "对比直接烧煤 64,000 FE：−56,000 FE", "不宜作主力发电；H₂ 进化工（合成氨 / HCl）或与 CO 联合利用"),
    ]
    for a, b, c, d in rows:
        S.append("<tr><td><b>%s</b></td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>" % (a, esc(b), c, d))
    S.append("</table></div>")
    return "".join(S)


def build_h2_sources_table():
    S = ["<div class='rwrap'><table class='rtab' style='min-width:960px'>"
         "<tr><th>来源</th><th>配方 / 机器</th><th>投入</th><th>产出</th><th>配比</th><th>氢成本</th><th>结论</th></tr>"]
    for s in H2_SOURCES:
        S.append("<tr><td><b>%s</b></td><td><code>%s</code><br>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                 % (esc(s["name"]), esc(s["rid"]), esc(s["machine"]), esc(s["inp"]), esc(s["out"]), esc(s["ratio"]), esc(s["cost"]), esc(s["verdict"])))
    S.append("</table></div>")
    return "".join(S)


def build_compare_table():
    rows = [
        ("状态", "已实装（src/main/java/.../ThermalPowerSpec.java）", "设计预览 · 尚未实装（本套件）"),
        ("研究节点", "thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s", "fuel_cell_power · P3 r5 · gas · 12 卡 / 16,000 FE / 120 s（建议）"),
        ("尺寸（宽×高×深）", "13×9×6（x0..12 / y0..8 / z0..5）", "7×4×4（x0..6 / y0..3 / z0..3 · 紧凑开放撬装）"),
        ("包围盒格 / 非空气", "702 / 382", "112 / 55（占 49.1% · 空气 57）"),
        ("专属件", "v5s_tpu_* 12 件（库 14）", "v5s_fcp_* 3 件（紧凑版新做：fcp_core / fcp_ctrl / fcp_balance）"),
        ("端口", "4：CONTROLLER / ITEM_IN / FLUID_IN / FE", "6：CONTROLLER / GAS_H2 / GAS_O2 / FLUID_OUT / FE / STRESS"),
        ("输入", "物品燃料（煤 / 煤炭块…）+ 液体燃料 / 水（起烧扣 ceil(b/8) mB 水）", "H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率）；无需进水"),
        ("副产", "无（烟囱排烟）", "副产水 2,048 mB/t（可回送电解闭环）"),
        ("额定满功率", "8,192 FE/t（封顶；E 超出则拉长 d，总电量不变）", "16,384 FE/t（2× 火电）"),
        ("内部 FE 缓冲", "128,000 FE（满功率 15.6 刻）", "128,000 FE（满功率 7.8 刻）"),
        ("FE 端口", "machine_fe_port 朝东 (12,0,2)，maxExtract 8,192", "machine_fe_port 朝南 (6,0,3)，maxExtract 16,384"),
        ("效率 / 能量口径", "E = round(64,000 × (b/1600)^1.2)，S = 128，d = max(1, round(b/128))", "8 FE / mB H₂（= 电解制氢 12.8 FE/mB 的 62.5%）；1 单元 = 2 H₂ + 1 O₂ → 2 水 + 16 FE"),
        ("代表值", "煤 64,000 FE · 13 刻 · 4,923 FE/t · 200 水；煤炭块 1,014,332 FE · 125 刻 · 8,115 FE/t；岩浆 1,325,782 FE · 162 刻 · 8,184 FE/t", "满功率：H₂ 2,048 + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t；1 批电解氢氧 → 4,000 FE + 500 水（电解投入 6,400 FE）"),
        ("其他条件", "无应力、无气体口", "STRESS 128 SU（循环泵 / 压缩机 / 冷却泵）+ 2 个气口 + 液体出口"),
        ("占地功率密度", "8,192 ÷ 382 = 21.45 FE/t/格（包围盒 11.67）", "16,384 ÷ 55 = 297.89 FE/t/格（包围盒 146.29）"),
        ("清洁度", "耗水 + 排烟", "无烟无固废；副产水 1:1 回收，可电解闭环"),
        ("定位", "前期到中期主力：吃料便宜、搭好就烧", "P3 清洁高效 / 储能调峰（往返 62.5%）/ 副产氢消纳"),
    ]
    T = ["<div class='rwrap'><table class='rtab' style='min-width:900px'>"
         "<tr><th>对比项</th><th>① 火力发电机组 <code>thermal_power_unit</code></th><th>② 氢氧燃料电池发电机组 <code>fuel_cell_plant</code></th></tr>"]
    for a, b, c in rows:
        T.append("<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (esc(a), b, c))
    T.append("</table></div>")
    return "".join(T)


# 追加样式
EXTRA_CSS = """
/* ── 设计 B（现代洁净科技风）主题覆盖：主色改青绿 / 琥珀金，线条改冷石墨 ── */
:root{--acc:#34c7a8;--acc2:#8fe0dc;--line:#27343c;--panel:#141c22;--panel2:#19262d}
header{background:linear-gradient(180deg,#101c22,#0c1216)}
h2{border-left-color:#34c7a8}
.badge.live{color:#8fe6d6;border-color:#2f6f6c;background:#102a29}
.badge.plan{color:#7cc4f7;border-color:#2f5a8a;background:#101c2a}
.banner{background:linear-gradient(90deg,#0f2c2e,#0e2024);border-color:#2f6f6c;color:#b9ece3}
.banner b{color:#7fe6d6}
.banner code{color:#d6f5ef;background:rgba(255,255,255,.06)}
/* ── 氢氧燃料电池发电机组设计预览追加样式（沿用新一系套件变量 / 卡片 / 通用件图鉴） ── */
.stats{grid-template-columns:repeat(auto-fit,minmax(185px,1fr))}
.stat .n.sm{font-size:19px;line-height:1.35}
.banner{margin:14px 0 0;padding:12px 16px;border-radius:10px;font-size:14px;line-height:1.65;border:1px solid #2f6f6c;background:linear-gradient(90deg,#0f2c2e,#0e2024);color:#b9ece3}
.banner b{color:#7fe6d6}
.banner code{font-family:Consolas,monospace;font-size:.94em;color:#d6f5ef;background:rgba(255,255,255,.06);padding:1px 5px;border-radius:3px}
.badge.live{color:#ffb75e;border-color:#8a5a2a;background:#2c1d10}
.badge.plan{color:#7cc4f7;border-color:#2f5a8a;background:#101c2a}
h2 .hsub{font-weight:400;font-size:12px;color:var(--dim);margin-left:8px}
.vgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:10px 0 4px}
.vcard{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px}
.vcard img{width:100%;height:auto;display:block;border-radius:6px;background:#11161b}
.vcard .lab{font-size:11px;color:var(--dim);margin-bottom:4px;min-height:2.6em}
.vcard .sub{font-size:11px;color:var(--acc2);margin-top:4px}
.layerblock{margin:12px 0 16px;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.layerhd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line)}
.layerhd b{color:var(--acc);font-size:13px}
.layerhd .ld{color:var(--dim);font-size:12px;margin-top:4px;line-height:1.6}
.layerhd .ld code,.pdesc code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.layerwrap{overflow-x:auto;padding:10px 12px 12px}
table.lgrid{border-collapse:separate;border-spacing:5px;min-width:860px}
.lgrid th{font-size:11px;color:var(--dim);font-weight:600;padding:2px 4px;white-space:nowrap;text-align:center}
.lgrid th.rowh{text-align:right;padding-right:8px}
.lgrid td{vertical-align:top;padding:0}
.cell{min-width:84px;min-height:56px;border-radius:7px;padding:5px 7px;border:1px solid var(--line);background:#12171c;display:flex;flex-direction:column;gap:1px;overflow:hidden}
.cell .tk{font-family:Consolas,monospace;font-size:12px;color:var(--tx);white-space:nowrap}
.cell .zn{font-size:11px;color:var(--dim);white-space:nowrap}
.cell .fc{font-size:11px;color:var(--acc);font-weight:600;white-space:nowrap}
.cell.kit-porc{background:#18242b;border-color:#3d5a66}
.cell.kit-steel{background:#131b22;border-color:#2c3a46}
.cell.sp{background:#10201f;border-color:#2f6f6c}
.cell.sp .tk{color:#8fe6dc}
.cell.sp .zn{color:#8fb8b5}
.cell.port{background:#221a10;border-color:#8a5a2a}
.cell.port .tk{color:#ffcf8f}
.cell.k{background:#25170f;border-color:#a05a2a}
.cell.k .tk{color:#ffb37a}
.cell.air{background:transparent;border:1px dashed var(--line);color:var(--dim);align-items:center;justify-content:center}
.legend{display:flex;flex-wrap:wrap;gap:8px;padding:0 12px 12px}
.lg{font-size:11px;color:var(--dim);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.lg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.svgbox{background:#11161b;border:1px solid var(--line);border-radius:10px;padding:8px;margin:10px 0;overflow-x:auto}
.svgbox svg{display:block;width:100%;height:auto;min-width:720px}
.svgcap{font-size:11px;color:var(--dim);padding:4px 6px 0;line-height:1.55}
.pgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:10px 0}
.pcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden;display:flex;flex-direction:column}
.pcard .phd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line)}
.pcard .phd h3{font-size:16px}
.pcard .phd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px;margin-left:6px;font-weight:400}
.pcard .phd .tags{margin-top:5px;display:flex;flex-wrap:wrap;gap:5px}
.pcard .pbody{display:grid;grid-template-columns:176px 1fr;gap:10px;padding:10px 12px 12px}
.pcard .pbody .col img{width:100%;height:auto;display:block;border-radius:6px;background:#11161b;border:1px solid var(--line)}
.pcard .pbody .col .cap{font-size:10.5px;color:var(--dim);margin:3px 0 8px}
.pcard .pfaces{display:flex;gap:12px;align-items:center;padding:8px 12px 12px;border-top:1px dashed var(--line)}
.pcard .pfaces img{width:330px;max-width:100%;height:auto;display:block;border-radius:6px;background:#11161b;border:1px solid var(--line);flex:0 0 auto}
.pcard .pfaces .cap{font-size:11px;color:var(--dim);line-height:1.55}
@media(max-width:560px){.pcard .pfaces{flex-direction:column;align-items:flex-start}}
.pcard .pdesc{font-size:12px;color:var(--dim);line-height:1.6}
.pcard .pdesc b{color:var(--tx)}
.pcard .boxes{font-family:Consolas,monospace;font-size:11px;color:var(--acc2);margin-top:6px;overflow-wrap:anywhere;line-height:1.55}
.pcard .pal{font-size:11px;color:var(--dim);margin-top:6px}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 3px 0 6px;vertical-align:-1px;border:1px solid rgba(255,255,255,.18)}
.rwrap{overflow-x:auto}
table.rtab{border-collapse:collapse;width:100%;font-size:12px;min-width:980px}
.rtab th,.rtab td{border:1px solid var(--line);padding:5px 8px;vertical-align:top;text-align:left}
.rtab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.rtab td code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px;white-space:nowrap}
.rtab tr:nth-child(even) td{background:rgba(255,255,255,.015)}
.rtab b{color:var(--tx);font-weight:600}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.tag-t{display:inline-block;font-size:11px;border-radius:4px;padding:0 5px;border:1px solid var(--line);color:var(--acc2);white-space:nowrap;margin-bottom:2px}
.pos{color:#7fc98a}
.neg{color:#e08b5a}
table.ptab{border-collapse:collapse;width:100%;font-size:12.5px;min-width:760px}
.ptab th,.ptab td{border:1px solid var(--line);padding:6px 9px;vertical-align:top;text-align:left}
.ptab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.ptab td code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.ptab .face{white-space:nowrap;font-weight:600}
ul.chk{list-style:none;margin:6px 0 0;padding:0}
ul.chk li{padding:2px 0 2px 18px;position:relative;font-size:12px;color:var(--dim);line-height:1.55}
ul.chk li:before{content:'✓';position:absolute;left:0;color:#7fc98a}
ul.chk li b{color:var(--tx)}
ul.chk li code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
ul.warn{list-style:none;margin:6px 0 0;padding:0}
ul.warn li{padding:2px 0 2px 20px;position:relative;font-size:12px;color:var(--dim);line-height:1.55}
ul.warn li:before{content:'⚠';position:absolute;left:0;color:#e0a84a}
ul.warn li b{color:var(--tx)}
.foot{margin-top:44px;border-top:1px solid var(--line);padding:16px 22px 34px;color:var(--dim);font-size:12px;text-align:center;line-height:1.7}
.faq dt{font-weight:700;color:var(--tx);margin-top:10px;font-size:13px}
.faq dd{margin:4px 0 0 0;color:var(--dim);font-size:12.5px;line-height:1.65}
.faq dd code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.tcard{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:0;overflow:hidden;display:flex;flex-direction:column}
.tcard .thd{padding:12px 14px;border-bottom:1px solid var(--line);background:var(--panel2)}
.tcard .thd .tt{font-size:16px;font-weight:700}
.tcard .thd .tid{font-family:Consolas,monospace;font-size:11.5px;color:var(--dim);margin-left:6px}
.tcard .tbody{padding:10px 14px 14px;display:flex;flex-direction:column;gap:8px;font-size:12.5px}
.tcard .kv{display:grid;grid-template-columns:86px 1fr;gap:4px 8px;font-size:12px}
.tcard .kv .k{color:var(--dim)}
.tcard .kv .v{color:var(--tx)}
.tcard ul{margin:0;padding-left:16px;color:var(--dim);font-size:12px;line-height:1.6}
.tcard ul li b{color:var(--tx)}
.tcard .st{display:inline-block;font-size:11px;border-radius:12px;padding:1px 9px;border:1px solid var(--line)}
.tcard.ok{border-top:3px solid #7fc98a}
.tcard.ok .st{color:#7fc98a;border-color:#3a5a3c;background:#122016}
.tcard.live{border-top:3px solid #e6b450}
.tcard.live .st{color:#ffb75e;border-color:#8a5a2a;background:#2c1d10}
.tcard.plan{border-top:3px solid #3d9be9;border-style:dashed}
.tcard.plan .st{color:#7cc4f7;border-color:#2f5a8a;background:#101c2a}
.tgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:12px;margin:12px 0}
.proscons{display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:12px}
.proscons .pc{background:#11161b;border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.proscons h5{margin:0 0 4px;font-size:12px;color:var(--acc2)}
.proscons ul{margin:0;padding-left:16px;color:var(--dim);line-height:1.55}
.kpi{display:flex;gap:8px;flex-wrap:wrap}
.kpi span{font-size:11.5px;border:1px solid var(--line);border-radius:14px;padding:1px 9px;color:var(--dim);background:#11161b}
.kpi b{color:var(--acc)}
.warnbox{background:#12222a;border:1px solid #2f5a66;border-radius:8px;padding:10px 14px;color:#bfe0e6;font-size:12.5px;margin:10px 0;line-height:1.65}
.agrid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin:10px 0}
.abcol{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px}
.abcol img{width:100%;height:auto;display:block;border-radius:6px;background:#11161b}
.abhd{font-size:12px;color:var(--dim);margin-bottom:6px}
.abhd b{color:var(--acc)}
.abparts{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:12px;margin:10px 0}
.abpart{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.abpart h4{margin:0 0 6px;font-size:13px;color:var(--acc)}
.abpart .row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.abpart .cellimg{background:#11161b;border:1px solid var(--line);border-radius:8px;padding:6px}
.abpart .cellimg img{width:100%;height:auto;display:block}
.abpart .cap{font-size:10.5px;color:var(--dim);margin:4px 0 2px}
.abpart p{font-size:12px;color:var(--dim);line-height:1.6;margin:6px 0 0}
.abpick{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:10px 0}
.abpick .pk{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;font-size:12.5px;color:var(--dim);line-height:1.7}
.abpick .pk b{color:var(--acc)}
@media(max-width:900px){.agrid,.abpick{grid-template-columns:1fr}}
@media(max-width:560px){.abpart .row{grid-template-columns:1fr}}
.warnbox code{font-family:Consolas,monospace;color:#ffe2b8;background:rgba(255,255,255,.06);padding:0 4px;border-radius:2px}
.okbox{background:#12241c;border:1px solid #2f5a3a;border-radius:8px;padding:10px 14px;color:#bfe6c8;font-size:12.5px;margin:10px 0;line-height:1.65}
.road{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:10px 0}
.road .rc{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:12px;color:var(--dim);line-height:1.6}
.road .rc b{display:block;color:var(--acc);font-size:13px;margin-bottom:4px}
.road .rc code{font-family:Consolas,monospace;color:#e9dcc0}
@media(max-width:1000px){.pgrid{grid-template-columns:1fr}}
@media(max-width:560px){.pcard .pbody{grid-template-columns:1fr}.proscons{grid-template-columns:1fr}}
"""


def build_lineup_section(standalone=False):
    """「特色发电线路 · 规划」大板块（本页内嵌 + 独立页共用；含 4 张梯队卡 / 对比表 / 3 张 SVG / 路线图）。"""
    A = []
    A.append("<h2 id='lineup'>特色发电线路 · 规划 <span class='hsub'>四级互补梯队：火电（已实装）→ 氢氧燃料电池（设计预览）→ 太阳能光伏（规划）→ 同位素温差电池（终局规划）</span></h2>")
    A.append("<div class='warnbox'><b>规划口径：</b>只有 <b>① 火力发电机组</b> 已实装；<b>② 氢氧燃料电池发电机组</b> 是本套件设计预览（<code>fuel_cell_plant</code>，未写入 src）；"
             "<b>③ 太阳能光伏电站</b>（<code>solar_pv_plant</code>）与 <b>④ 同位素温差电池机组</b>（<code>rtg_power_cell</code>）是<b>规划 / 概念</b>——尺寸、输出、成本、专属件均为估算，未设计细节。"
             "所有“建议”数值待拍板。独立页：<code>预览/特色发电线路-20261229/index.html</code>。</div>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>4 级</div><div class='l'>互补梯队（已实装 1 · 设计预览 1 · 规划 2）</div></div>"
             "<div class='stat'><div class='n'>8,192 → 16,384 → 32,768</div><div class='l'>FE/t 阶梯：火电 / 燃料电池（= 光伏正午）/ RTG</div></div>"
             "<div class='stat'><div class='n'>21.4 → 297.9 → 381.0</div><div class='l'>FE/t 每非空气格：火电 / 燃料电池（7×4×4 开放撬装 55 格 / 112 = 49.1%）/ RTG（估算）</div></div>"
             "<div class='stat'><div class='n'>62.5%</div><div class='l'>燃料电池电解闭环往返效率（非永动机）</div></div>"
             "<div class='stat'><div class='n'>5,215</div><div class='l'>光伏全天均摊 FE/t（正午 16,384 · 夜间 0）</div></div>"
             "<div class='stat'><div class='n'>61 → 64</div><div class='l'>研究树节点（+3：fuel_cell_power 实、solar_power / rtg_power 规划）</div></div>"
             "</div>")
    # 四梯队卡
    A.append("<h3 style='margin-top:18px'>四级互补梯队卡片</h3>")
    A.append("<div class='tgrid'>")
    for t in LINEUP:
        A.append("<div class='tcard %s'><div class='thd'><div><span class='tt'>%s %s</span><span class='tid'>%s</span></div>"
                 "<div style='margin-top:6px'><span class='st'>%s</span></div></div><div class='tbody'>"
                 "<div class='kv'>"
                 "<div class='k'>研究</div><div class='v'>%s · %s · %s</div>"
                 "<div class='k'>前置</div><div class='v'>%s</div>"
                 "<div class='k'>尺寸</div><div class='v'>%s · %s</div>"
                 "<div class='k'>输出</div><div class='v'><b>%s</b> · 缓冲 %s</div>"
                 "<div class='k'>输入</div><div class='v'>%s</div>"
                 "<div class='k'>产出</div><div class='v'>%s</div>"
                 "<div class='k'>应力/气体</div><div class='v'>%s · %s</div>"
                 "<div class='k'>专属件</div><div class='v'>%s</div>"
                 "<div class='k'>功率密度</div><div class='v'>%s</div>"
                 "<div class='k'>适用场景</div><div class='v'>%s</div>"
                 "</div>"
                 "<div class='proscons'><div class='pc'><h5>优点</h5><ul>%s</ul></div><div class='pc'><h5>缺点 / 约束</h5><ul>%s</ul></div></div>"
                 "</div></div>"
                 % (esc(t["cls"]), t["tier"], esc(t["name"]), esc(t["id"]), esc(t["status"]),
                    esc(t["stage"]), esc(t["branch"]), esc(t["cost"]), esc(t["prereq"]),
                    esc(t["size"]), esc(t["cells"]), esc(t["power"]), esc(t["buffer"]),
                    esc(t["fuel"]), esc(t["product"]), esc(t["stress"]), esc(t["gas"]),
                    esc(t["specials"]), esc(t["density"]), esc(t["use"]),
                    "".join("<li>%s</li>" % esc(p) for p in t["pros"]),
                    "".join("<li>%s</li>" % esc(p) for p in t["cons"])))
    A.append("</div>")

    # 对比表
    A.append("<h3 style='margin-top:18px'>四级梯队对比表</h3>")
    A.append("<div class='rwrap'><table class='rtab' style='min-width:1040px'>"
             "<tr><th>梯队 / 机器</th><th>状态</th><th>研究（建议）</th><th>尺寸 / 非空气</th><th>满功率</th><th>FE 缓冲</th>"
             "<th>输入</th><th>副产 / 产物</th><th>应力 / 管网</th><th>专属件</th><th>占地功率密度</th></tr>")
    for t in LINEUP:
        A.append("<tr><td><b>%s %s</b><br><code>%s</code></td><td>%s</td><td>%s<br>%s<br>%s</td><td>%s<br>%s</td>"
                 "<td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s<br>%s</td><td>%s</td><td>%s</td></tr>"
                 % (t["tier"], esc(t["name"]), esc(t["id"]), esc(t["status"]), esc(t["stage"]), esc(t["branch"]), esc(t["cost"]),
                    esc(t["size"]), esc(t["cells"]), esc(t["power"]), esc(t["buffer"]), esc(t["fuel"]), esc(t["product"]),
                    esc(t["stress"]), esc(t["gas"]), esc(t["specials"]), esc(t["density"])))
    A.append("</table></div>")
    A.append("<div class='svgcap'>对比口径：火电读自 <code>ThermalPowerBalance.java</code>（已实装）；燃料电池为本套件设计值；光伏 / RTG 为概念估算（标「估算 / 建议」）。</div>")

    # 研究树分支 SVG
    A.append("<h3 style='margin-top:18px'>研究树分支（建议）</h3>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 · 特色发电线路研究分支：thermal_power + steam_reformer + cryo_air_tower + electrolysis → fuel_cell_power（P3 r5 · 12 卡/16,000 FE/120 s，建议）→ solar_power（P3 r6）/ rtg_power（P4 r6）。规划节点与前置 / 成本均为建议，待拍板。</div></div>" % svg_lineup_tree())

    # 能源流向 SVG
    A.append("<h3 style='margin-top:18px'>能源流向与削峰填谷</h3>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 · 能源流向：电解水 / 氯碱 / 蒸汽重整 → H₂/O₂ 储气罐 → 燃料电池 → FE 母线 + 水（回电解）；9 档电池 T0–T8 + CA 连接器 / 电池组削峰填谷（白天光伏充电 / 夜间放电；燃料电池与 RTG 可作基荷）。</div></div>" % svg_energy_flow())

    # 昼夜曲线 SVG
    A.append("<h3 style='margin-top:18px'>昼夜输出曲线（光伏估算 vs 基荷电源）</h3>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 · 光伏 P(t) = 16,384 × sin(π·t/12000)（t∈[0,12000] 白天，否则 0；晴天）；日内电量 ≈ %s FE（全天均摊 ≈ %.0f FE/t）。燃料电池 / 火电 / RTG 为恒定输出线（取决于燃料 / 供气）。</div></div>"
             % (svg_daynight(), fmt(round(SOLAR["daily_fe"])), SOLAR["avg_fe"]))

    # 密度条 SVG
    A.append("<h3 style='margin-top:18px'>单位占地输出对比</h3>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 · 满功率（或光伏正午峰值）÷ 非空气格；规划机（光伏 / RTG）为估算，虚线柱。</div></div>" % svg_density())

    # 数值表：每 FE 原料成本 / 净回报 / 发电成本 / 面积输出
    A.append("<h3 style='margin-top:18px'>配平 / 数值表（每 FE 原料成本与净回报粗算）</h3>")
    A.append("<div class='rwrap'><table class='rtab' style='min-width:1000px'>"
             "<tr><th>电源</th><th>输出</th><th>每 FE 的原料成本（粗算）</th><th>净回报 / 效率口径</th><th>面积口径输出</th><th>与 CA 蓄能块 / 电池组关系</th></tr>"
             "<tr><td><b>① 火电</b><br><code>thermal_power_unit</code></td><td>满功率 8,192 FE/t（煤 4,923 · 煤炭块 8,115 · 岩浆 8,184）</td>"
             "<td>煤 1/64,000 煤/FE ≈ 0.0000156 煤/FE；煤炭块 9/1,014,332 ≈ 0.0000089 煤/FE（长燃烧 ×1.2 超额）；水 200 mB/64,000 FE = 0.003125 mB/FE</td>"
             "<td>煤热值 64,000 FE / 份（基准）；无净能量回报概念（燃料→电）；煤炭块 112,704 FE/煤（1.76× 煤）</td>"
             "<td>11.67 FE/t/包围盒格 · 21.45 FE/t/非空气格</td>"
             "<td>1 台火电 8,192 FE/t：需 2 面 CA 大连接器（5,000 FE/t/面）或 T4+ 电池高功率档；T5 起可并联吃多台火电</td></tr>"
             "<tr><td><b>② 燃料电池</b><br><code>fuel_cell_plant</code></td><td>满功率 16,384 FE/t（2× 火电）</td>"
             "<td>电解水氢：6,400 FE ÷ 4,000 FE = <b>1.6 FE 投入 / FE 产出</b>（净 −0.6）；氯碱副产氢：H₂ 机会成本 ≈ 0 → ≈ 0 FE/FE（另需 O₂）</td>"
             "<td>电解闭环往返 62.5%（净 −2,400 FE/批，<b>不永动</b>）；副产氢路线净赚 4,000 FE/批 + 500 水</td>"
             "<td>146.29 FE/t/包围盒格 · 297.89 FE/t/非空气格（13.9× 火电；非空气 55 / 112 = 49.1%）</td>"
             "<td>16,384 FE/t 需 4 面 CA 大连接器（5,000 FE/t/面，3.28 面进位 4）；结合 T5–T8 可做「电→氢→电」储能（往返 62.5%）与削峰</td></tr>"
             "<tr><td><b>③ 光伏</b><br><code>solar_pv_plant</code>（规划）</td><td>白天 8,192–16,384 FE/t（正午 16,384）；夜间 0；日均摊 ≈ 5,215 FE/t</td>"
             "<td>燃料 0；一次性材料：硅 / 玻璃 / 铝 / 银 + 光刻链（估算，待定）</td>"
             "<td>无燃料成本；日均电量 ≈ 1.25 亿 FE/日（≈125,164,540 FE，晴天估算）；雨天 / 雷暴折减待拍板</td>"
             "<td>≈ 39.0 FE/t/格（正午估算）· 日均为 12.4</td>"
             "<td>必须配电池：白天充 T0–T8（CA 大连接器 5,000 FE/t/面）；夜间由电池放电（T5 放 32,768、T8 放 262,144 FE/t）；CA 蓄能块 2M FE/5,000 可作小型缓冲</td></tr>"
             "<tr><td><b>④ RTG</b><br><code>rtg_power_cell</code>（终局规划）</td><td>恒定 32,768 FE/t（昼夜不停）</td>"
             "<td>燃料棒 1 根 / 24 实时小时（极慢）；每 FE 燃料成本视燃料棒定价（待定）</td>"
             "<td>恒定基荷、无管网；无燃料棒即停</td>"
             "<td>≈ 381.0 FE/t/格（5×5×5 估算）</td>"
             "<td>32,768 FE/t 需 7 面 CA 大连接器（或 6 面 + 研究终端自用）；可给 T6 固态（65,536 充/放）充电</td></tr>"
             "</table></div>")
    A.append("<div class='svgcap'>CA 口径：创想附加蓄能块 2,000,000 FE / 5,000 FE/t / 100%；CA 连接器 小 1,000 FE/t、大 5,000 FE/t；工法电池 T0–T8（512,000 FE → 131,072,000 FE；T8 充电 65,536 / 放电 262,144 FE/t），满充满放 1:1。读自 <code>预览/储能电池-20261229/设计.md</code>。</div>")

    # 路线图 / 待拍板
    A.append("<h3 style='margin-top:18px'>路线图与待拍板</h3>")
    A.append("<div class='road'>"
             "<div class='rc'><b>阶段 1 · 已实装</b><code>thermal_power_unit</code> 火力发电机组（P2 r3，8,192 FE/t，“加强也动” ×4）。<br>本套件只读引用。</div>"
             "<div class='rc'><b>阶段 2 · 已出设计预览（下一步拍板实装）</b><code>fuel_cell_plant</code> 氢氧燃料电池发电机组（P3 r5 建议，16,384 FE/t，128,000 FE 缓冲，<b>7×4×4 开放撬装 · 55 非空气（占 49.1%）</b>，3 件新专属件 fcp_core / fcp_ctrl / fcp_balance（旧 5 件弃用），6 端口）。<br>拍板项：配平（8 FE/mB H₂）、双 GAS 口 BE 支持、气罐容量、研究节点。</div>"
             "<div class='rc'><b>阶段 3 · 规划（概念）</b><code>solar_pv_plant</code> 太阳能光伏电站（P3 r6 建议，白天 8,192–16,384 FE/t，夜间 0，15×5×11 估算）。<br>先定：昼夜 / 天气折减、占地、硅 / 光刻 / 玻璃 / 铝 / 银配方链。</div>"
             "<div class='rc'><b>阶段 4 · 终局规划（概念）</b><code>rtg_power_cell</code> 同位素温差电池机组（P4 r6 建议，恒定 32,768 FE/t，5×5×5，燃料棒 1 根/24 h）。<br>先定：放射源链 / 燃料棒、数值是否 32,768、是否要屏蔽机制。</div>"
             "</div>")
    A.append("<div class='warnbox'><b>待拍板清单：</b>① 燃料电池 16,384 FE/t 与 8 FE/mB H₂（62.5% 往返）是否接受为定稿；② 满功率 H₂ 2,048 mB/t（≈410 台电解池 / ≥16 路并联气泵，待实测 / 高门槛）是否太高，或改降额定 / 改产氢配方；"
             "③ 双 <code>machine_gas_port</code>（同方块 id 两格，按格号区分 H₂ / O₂）需要新 BE + <code>ModBlockCapabilities</code> 分支，是否接受，或改为单气口吃 2:1 混合气；"
             "④ 气罐容量（32,000 / 16,000 / 32,000 mB）与 FE 缓冲 128,000；⑤ 应力 128 SU 是否保留；⑥ 研究节点 P3 r5 / gas / 12 卡·16,000 FE·120 s；"
             "⑦ 光伏 / RTG 的尺寸、输出、成本、专属件均为估算，是否按此方向立项出各自设计预览。</div>")

    # 每台实装落点 / 验证概要
    A.append("<h3 style='margin-top:18px'>每台「实装落点 / 验证清单」概要</h3>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>① 火力发电机组（已实装，仅列现状）</b><ul class='chk'>"
             "<li><code>ThermalPowerSpec</code> / <code>ThermalPowerBlockEntity</code> / <code>ThermalPowerBalance</code>；12 件 <code>v5s_tpu_*</code> + 原版红砖；研究 <code>thermal_power</code> P2 r3。</li>"
             "<li>验证：自测 15,785 条断言全过；蓝图 / 手册 / JEI 已接。</li></ul></div>"
             "<div class='pr'><b>② 氢氧燃料电池发电机组（设计预览，待拍板实装）</b><ul class='chk'>"
             "<li>待实装：<code>FuelCellPlantSpec</code>（登记 <code>MachineSpecs.ALL</code>）、<code>FuelCellPlantConsoleBlock</code>（<code>machine_console_fuel_cell_plant</code>）、<code>FuelCellPlantBlockEntity</code>（双 GAS 口按端口格号分罐 + FLUID_OUT + FE 纯输出 + 应力 128 SU + 8 态）、3 件 <code>v5s_fcp_*</code>（fcp_core / fcp_ctrl / fcp_balance；旧 5 件弃用）、菜单 / 界面、蓝图、手册、JEI。</li>"
             "<li>研究：<code>fuel_cell_power</code> · gas · P3 · r5 · 12 卡 / 16,000 FE / 120 s；<code>MACHINE_STAGE['fuel_cell_plant'] = 'P3'</code>；重跑 <code>gen_research_tree.py</code> / <code>reachability.py</code>（61 → 62 节点）。</li>"
             "<li>验证：7×4×4 成型（缺格 / 多格 / 错向）；6 端口朝向与反查（含双 GAS 格号）；H₂/O₂ 只收对应纯气；u = min(...) 逐刻配平；水满 / FE 满 / 缺气 / 应力不足停堆；FE 缓冲只出不进；水回电解闭环 62.5%；蓝图放置；JEI；手册。</li></ul></div>"
             "<div class='pr'><b>③ 太阳能光伏电站（规划 / 概念，未设计细节）</b><ul class='chk'>"
             "<li>待定：<code>SolarPvPlantSpec</code> + BE（读世界时间 / 天气 / 上方露天判定）；专属件约 4 件（光伏板 / 逆变器 / 支架 / 接线盒）；面积估算 15×5×11。</li>"
             "<li>研究建议：<code>solar_power</code> · metal · P3 r6 · 16 卡 / 24,000 FE / 150 s；前置 <code>fuel_cell_power · crystal_puller · tier_10um · polisher</code>。</li>"
             "<li>验证：昼夜曲线（夜间 0 / 正午 16,384）、雨天折减、露天判定、与电池充放电联动。</li></ul></div>"
             "<div class='pr'><b>④ 同位素温差电池机组（终局规划 / 概念，未设计细节）</b><ul class='chk'>"
             "<li>待定：<code>RtgPowerCellSpec</code> + BE（燃料棒槽极慢消耗 + 32,768 FE/t 恒定输出）；专属件约 4 件（堆芯 / 散热翅 / 屏蔽壳 / 接线端子）；尺寸估算 5×5×5。</li>"
             "<li>研究建议：<code>rtg_power</code> · metal · P4 r6 · 16 卡 / 24,000 FE / 150 s；前置 <code>fuel_cell_power · vacuum_arc_furnace · tier_3um · zone_refiner</code>。</li>"
             "<li>验证：恒定输出、燃料棒 1 根 / 1,728,000 刻、无管网、无应力。</li></ul></div>"
             "</div>")
    return "".join(A)


# ═══════════════════════════════════════════════════════════════════════════
# 设计语言 A vs B 对照
# ═══════════════════════════════════════════════════════════════════════════
def _ab_img(path, quality=82, width=None, fmt="JPEG"):
    """读设计 A 套件的只读渲染图（不存在则返回空串，页面显示占位）。"""
    if not os.path.isfile(path):
        return ""
    try:
        return img_data(Image.open(path), fmt=fmt, quality=quality, width=width)
    except Exception:  # noqa: BLE001
        return ""


def svg_ab_palette():
    """设计语言 A（1970s 暖瓷工业风）vs B（现代洁净科技实验室）配色 swatch 对比图。"""
    W, H = 1060, 356
    S = [_svg_open(W, H, "设计语言 A vs B 配色 swatch 对比图")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>配色对照：左 = 设计 A（1970s 暖瓷 / 钢灰 / 铜 / 蓝青）· 右 = 设计 B（冷白·钛白 / 拉丝钛灰 / 深石墨 / 蓝绿玻璃 / 琥珀金 / 氢青绿·氧天蓝）</text>")
    A_ROWS = [
        ("A · 主色 暖瓷 porcelain", ["#e7dcbd", "#ded3b5", "#d3c8aa", "#93896f"]),
        ("A · 辅色 钢灰 steel", ["#a3a89b", "#989d90", "#8f9488", "#5c6158"]),
        ("A · 铜 / 黄铜", ["#e6a87a", "#cf8353", "#a75f38", "#d6a75c"]),
        ("A · 蓝青 / 氢氧", ["#3fa7a3", "#2b7c79", "#a9e6e8", "#7fb8e8", "#3a6ea5"]),
    ]
    B_ROWS = [
        ("B · 主色 冷白 / 钛白", ["#eef2f4", "#d7dee2", "#b3bdc3", "#e5ebee", "#d3dbe0"]),
        ("B · 辅色 拉丝钛灰", ["#8d979f", "#5f6a72", "#39424a", "#c4cdd2"]),
        ("B · 深石墨 / 琥珀金", ["#1f252b", "#39424a", "#5d6872", "#e6b450", "#b08836"]),
        ("B · 蓝绿玻璃 / 识别色", ["#8fe0dc", "#4fb9b5", "#23676a", "#34c7a8", "#3d9be9", "#58b6e8", "#c9eeec"]),
    ]

    def rows(y0, data, x0, tag):
        yy = y0
        for label, chips in data:
            S.append("<text x='%d' y='%d' font-size='11.5' fill='#c9d2da' font-weight='700'>%s</text>" % (x0, yy + 14, esc(label)))
            cx0 = x0
            for hv in chips:
                S.append("<rect x='%d' y='%d' width='56' height='22' rx='4' fill='%s' stroke='#46525d'/>" % (cx0, yy + 22, hv))
                S.append("<text x='%d' y='%d' font-size='8.5' fill='#93a0ad' font-family='Consolas,monospace'>%s</text>" % (cx0, yy + 56, esc(hv)))
                cx0 += 62
            yy += 72
    rows(34, A_ROWS, 20, "A")
    rows(34, B_ROWS, 546, "B")
    S.append("<line x1='530' y1='34' x2='530' y2='%d' stroke='#2a3a44' stroke-width='1.2'/>" % (H - 20))
    S.append("<text x='16' y='%d' font-size='10.5' fill='#93a0ad'>注：B 的贴图色值受渲染审计 MAXCH=238 约束（冷白最亮 #e5ebee）；设计目标色 #eef2f4 / #d7dee2 / #b3bdc3 列在主色首三格示意。识别色：氢青绿 #34c7a8 · 氧天蓝 #3d9be9 · 水 #58b6e8 · 高压琥珀金 #e6b450 · 冰白 LED #c9eeec。</text>" % (H - 8))
    S.append("</svg>")
    return "".join(S)


AB_PART_ROWS = {
    "fcp_core": dict(
        a="设计 A 紧凑件 `fcp_cell`（3 盒，布局 6 格）：上下钢端板（铜集流板）夹双极板叠片芯（四周内收 1px）；正面叠片暗石墨 / 铜集流交替 + 蓝青膜电极通道 + 两侧拉杆，背面双气路汇流槽（H₂ 浅青 / O₂ 蓝）+ 铜母排耳，东侧铜输出母线 + 蓝青冷却口圆盘",
        b="设计 B 新件 `fcp_core`（6 盒，布局 8 格）：深石墨底座 + 双极板叠片主体 + 内收 2px 玻璃观察窗颈 + 冷白顶板 + 左 H₂ 青绿 / 右 O₂ 天蓝快接凸台；正面玻璃观察窗内见琥珀双极板叠片 + 青绿膜电极通道 + 冰白 LED 细缝，东侧圆形冷却风栅，西侧蓝绿玻璃液位计 + 琥珀竖母排，顶面双快接口",
        shape="设计 A 紧凑件 fcp_cell 3 盒（暖瓷 / 钢灰 / 铜，2×2×2 阵 6 格）→ 设计 B 新件 fcp_core 6 盒（冷白顶板 + 深石墨玻璃窗颈 + 快接凸台，2×2×2 核心 8 格）；B 旧版 fcp_stack 7 盒八角塔 2×2×3（12 格穿出屋面）已弃用"),
    "fcp_ctrl": dict(
        a="设计 A 紧凑件 `fcp_control`（3 盒，布局 2 格）：暖瓷柜体 + 顶风罩 + 正面凸出仪表门；正面蓝青显示屏 + 状态灯 + 百叶 + 铜母排端子，背面散热翅片 + 双铜电缆入口 + 蓝青铭牌条，东侧三根铜母排 + 蓝青警示条",
        b="设计 B 新件 `fcp_ctrl`（4 盒，布局 2 格）：冷白柜体（x/z 内收 1px）+ 顶风罩 + 前凸显示门 + 东侧接线盒；深色显示屏（琥珀顶线 + 青绿三柱图）+ 三色状态灯 + 深色百叶 + 钛把手，背面琥珀双电缆端子 + 青绿铭牌条，东侧三根琥珀母排 + 青绿警示条",
        shape="设计 A fcp_control 3 盒（1×2 柜 2 格）→ 设计 B 新件 fcp_ctrl 4 盒（1×2 小控制柜 2 格，多东侧接线盒）；B 旧版 fcp_inverter 4 盒 2×2×2 柜阵（8 格）已弃用"),
    "fcp_balance": dict(
        a="设计 A 紧凑件 `fcp_recovery`（4 盒，布局 4 格）：进气 / 水回收一体模块——主管体 + 顶部双调压腔（左 H₂ 青 / 右 O₂ 蓝）+ 底部集水杯；正面双压力表 + 蓝青水位窗与铜排水横管，背面双管法兰 + 铜均压 / 排水管，东端圆盖 + 支管 + 铜旁通竖管",
        b="设计 B 新件 `fcp_balance`（5 盒，布局 2 格）：进气调压 + 水回收一体——主管体（正面内收 1px）+ 顶部双调压腔（H₂ 青绿 / O₂ 天蓝）+ 前凸双圆表门 + 底部排凝短管；正面双圆盘表（青绿 / 天蓝外环 + 深玻璃盘面 + 冰白指针），背面双快接法兰 + 琥珀均压管，东端深石墨圆端盖 + 琥珀旁通竖管，西侧蓝绿玻璃液位管 + 琥珀排水弯头",
        shape="设计 A fcp_recovery 4 盒（4 格）→ 设计 B 新件 fcp_balance 5 盒（2 格：后脊进气 + 前西水回收）；B 旧版 fcp_manifold + fcp_condenser（5 + 4 盒）已弃用"),
}
AB_A_PID = {"fcp_core": "fcp_cell", "fcp_ctrl": "fcp_control", "fcp_balance": "fcp_recovery"}


def build_ab_section(views, specials):
    """「设计语言 A vs B 对照」章节：配色 swatch / 同机位 3D / 专属件（旧 5 件弃用 → 新 3 件）/ 适用场景。"""
    A = []
    A.append("<h2 id='ab'>设计语言 A vs B 对照 <span class='hsub'>同一台机器 · 同 id / 同 7×4×4（紧凑版）/ 同 6 端口 / 同运行数值 · 两套视觉语言二选一</span></h2>")
    A.append("<p style='color:var(--dim);font-size:12.5px;line-height:1.7'>"
             "<b>设计 A（1970s 工业风 · 紧凑版）</b>：暖瓷白 + 钢灰 + 铜色 + 蓝青识别带，折板顶 / 桁架 / 阀门手轮 / 温度表盘，厚重历史感，与新一系既有火电 / 压滤 / 电芯装配线同一套视觉语言"
             "（独立套件 <code>预览/新一系-氢氧燃料电池-20261229/index.html</code>）。"
             "<b>设计 B（紧凑版 · 现代氢能 · 洁净科技实验室 / Clean Hydrogen Lab）</b>：冷白/钛白 + 拉丝钛灰 + 深石墨 + 蓝绿玻璃 + 琥珀金 + 氢青绿 / 氧天蓝，细线条、圆盘仪表、玻璃观察窗 / 液位管、冰白 LED 细缝，清爽、实验示范站感。"
             "两版机器本体 id、7×4×4 紧凑尺寸、6 个端口坐标与朝向、配平 / 状态机 / 研究门禁 / 实装清单完全一致，区别只在「设计语言」（配色 + 专属件造型 + 内部排布）。</p>")

    # ① 配色 swatch
    A.append("<h3 style='margin-top:16px'>① 配色 swatch 对比</h3>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 A/B-1 · 配色 swatch：A 暖色系（瓷白 / 钢灰 / 铜 / 蓝青）vs B 冷色系（冷白·钛白 / 拉丝钛灰 / 深石墨 / 蓝绿玻璃 / 琥珀金 / 氢青绿·氧天蓝）。B 贴图色值受渲染审计 MAXCH=238 约束（冷白最亮 #e5ebee），设计目标色 #eef2f4 / #d7dee2 / #b3bdc3 置于 B 主色首三格。</div></div>" % svg_ab_palette())

    # ② 同机位 3D 对照
    A.append("<h3 style='margin-top:16px'>② 同机位 3D 对照（同一套体素渲染器 / 同一相机参数）</h3>")
    a_main = _ab_img(os.path.join(A_OUT, "fuel_cell_plant_main.png"), quality=82, width=600)
    a_front = _ab_img(os.path.join(A_OUT, "fuel_cell_plant_front.png"), quality=82, width=560)
    b_main = img_data(views["main"][0], quality=82, width=600)
    b_front = img_data(views["front"][0], quality=82, width=560)
    A.append("<div class='agrid'>"
             "<div class='abcol'><div class='abhd'><b>设计 A</b> · 1970s 暖瓷工业风 · 前右 3/4（az=45° el=26°）</div>%s</div>"
             "<div class='abcol'><div class='abhd'><b>设计 B · 紧凑版</b> · 现代洁净科技实验室 · 前右 3/4（az=45° el=26°）</div>%s</div>"
             "<div class='abcol'><div class='abhd'><b>设计 A</b> · 正面正视（az=90° el=16°）</div>%s</div>"
             "<div class='abcol'><div class='abhd'><b>设计 B · 紧凑版</b> · 正面正视（az=90° el=16°）</div>%s</div>"
             "</div>" % (img_tag(a_main, "设计 A 主视角"), img_tag(b_main, "设计 B 主视角"),
                         img_tag(a_front, "设计 A 正面"), img_tag(b_front, "设计 B 正面")))
    A.append("<div class='svgcap'>同机位对照（设计 A 图只读自 <code>预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/out/</code>；A 紧凑版 7×4×4 · 87 非空气，3 件 fcp_cell / fcp_control / fcp_recovery；B 紧凑开放撬装 7×4×4 · 55 非空气（占 49.1%），3 件 fcp_core / fcp_ctrl / fcp_balance —— 同体量 / 同 6 端口 / 同数值，B 略更精简）。"
             "剪影差异：A = 暖瓷 / 钢灰 / 铜 / 蓝青机身（1970s 工业风）；B 紧凑开放撬装 = 7×4×4 冷白 / 钛银机身 + 2×2×2 露天电堆核心玻璃观察窗 + 水气平衡歧管双圆表 + 琥珀母排 + 电控逆变柜 + 储罐 / 管线 / 仪表 + 轻薄垫板底座（非空气 55 / 112 = 49.1%，四周与夹缝留空；dg 仅 1 格小防雨帽）。</div>")

    # ③ 专属件：旧 5 件弃用 → 新 3 件
    A.append("<h3 style='margin-top:16px'>③ 专属件：旧 5 件弃用 → 新 3 件（紧凑版全部全新设计）</h3>")
    A.append("<div class='warnbox'><b>旧件弃用：</b><code>fcp_stack</code> / <code>fcp_manifold</code> / <code>fcp_condenser</code> / <code>fcp_inverter</code> / <code>fcp_radiator</code>"
             "（方块 id <code>v5s_fcp_stack / v5s_fcp_manifold / v5s_fcp_condenser / v5s_fcp_inverter / v5s_fcp_radiator</code>）不再用于 7×4×4 紧凑版——造型 / 盒表 / 命名均不复用，也不再出现在用件表、卡片、图鉴中。"
             "紧凑版只保留 3 件新专属件：<code>fcp_core</code>（token <code>fx</code>，6 盒）/ <code>fcp_ctrl</code>（token <code>fk</code>，4 盒）/ <code>fcp_balance</code>（token <code>fw</code>，5 盒）；其余复用 v5 通用件（本套件 <code>_shared/kit.py</code> DESIGN_B_PAL 副本冷白 / 钛灰改色）。</div>")
    A.append("<div class='rwrap'><table class='rtab' style='min-width:900px'>"
             "<tr><th>专属件（设计 B 紧凑版）</th><th>设计 A 对照（暖瓷 / 钢灰 / 铜 / 蓝青）</th><th>设计 B 新件（冷白 / 钛灰 / 深石墨 / 蓝绿玻璃 / 琥珀金 / 青绿·天蓝）</th><th>造型差异 / 紧凑化</th></tr>")
    for sp in specials:
        p = sp["part"]
        row = AB_PART_ROWS[p["pid"]]
        A.append("<tr><td><b>%s</b><br><code>%s</code> · token <code>%s</code></td><td>%s</td><td>%s</td><td>%s</td></tr>"
                 % (esc(p.get("zh", p["pid"])), esc(p["pid"]), esc(p["token"]), esc(row["a"]), esc(row["b"]), esc(row["shape"])))
    A.append("</table></div>")
    A.append("<div class='abparts'>")
    for sp in specials:
        p = sp["part"]
        pid = p["pid"]
        row = AB_PART_ROWS[pid]
        a_pid = AB_A_PID.get(pid, pid)
        a3 = _ab_img(os.path.join(A_OUT, "parts", a_pid + "_3d.png"), quality=82, width=220)
        af = _ab_img(os.path.join(A_OUT, "parts", a_pid + "_faces.png"), fmt="PNG", width=330)
        b3 = img_data(sp["img3d"], quality=82, width=220)
        bf = img_data(sp["faces"], fmt="PNG")
        A.append(
            "<div class='abpart'><h4>%s <span style='color:var(--dim);font-family:Consolas,monospace;font-weight:400'>%s</span></h4>"
            "<div class='row'>"
            "<div><div class='cap'><b>设计 A</b> · 对照件 <code>%s</code> 3D 单件 + 六面贴图</div><div class='cellimg'>%s%s</div></div>"
            "<div><div class='cap'><b>设计 B 紧凑版（新件）</b> · 3D 单件 + 六面贴图</div><div class='cellimg'>%s%s</div></div>"
            "</div><p>%s</p></div>"
            % (esc(p.get("zh", pid)), esc(pid), esc(a_pid), img_tag(a3, "设计 A %s 3D" % a_pid), img_tag(af, "设计 A %s 六面" % a_pid),
               img_tag(b3, "设计 B %s 3D" % p.get("zh", pid)), img_tag(bf, "设计 B %s 六面" % p.get("zh", pid)), esc(row["shape"])))
    A.append("</div>")

    # ④ 适用场景 / 你更喜欢哪一种
    A.append("<h3 style='margin-top:16px'>④ 适用场景 · 你更喜欢哪一种？</h3>")
    A.append("<div class='abpick'>"
             "<div class='pk'><b>设计 A · 1970s 暖瓷工业风 —— 适合：</b><br>"
             "与既有新一系火力发电机组 / 压滤 / 电芯装配线摆在一起时的「同厂同代」整体感；喜欢折板屋檐、桁架、手轮阀、铜色母排与暖瓷厚涂的重工业温度；老电厂 / 工业博物感。</div>"
             "<div class='pk'><b>设计 B · 紧凑版现代洁净科技实验室 —— 适合：</b><br>氢能主题的「清爽、洁净、现代」叙事：冷白/钛银机体 + 蓝绿玻璃观察窗看见电堆叠片 + 圆盘仪表 + 琥珀金高压母排 + 冰白 LED 细缝；7×4×4 开放钢架 / 露天设备撬装、轻薄底座 + 留白（非空气 55/112 = 49.1%）；适合与现代计算设备 / 研究桌 / 洁净室风产线同场，实验室示范站、科普展台感更强。</div>"
             "</div>")
    A.append("<div class='okbox'><b>怎么选：</b>两版机器 id、7×4×4 尺寸、6 端口、满功率 16,384 FE/t、配平、状态机、研究节点与实装清单完全一致 —— 实装时可任选其一作为默认外观，另一套作为皮肤 / 变体；"
             "也可以在下方「取舍与问答」后回复「选 A / 选 B / 都要」。本页仅呈现设计 B 紧凑版（并与 A 对照），不改 <code>src/</code>、不构建、不部署。</div>")
    return "".join(A)


def build_html(machine, SP, views, specials, report):
    st = report["stats"]
    roles = st["roles"]
    pid_cnt = st["pid_cnt"]
    used_kit = [p for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0]
    used_kit_toks = " / ".join(p["token"] for p in used_kit)
    sp_cells = sum(pid_cnt.get(p["pid"], 0) for p in SP)
    kit_cells = sum(v for k, v in pid_cnt.items() if k in kit.PART)
    tc = token_counts(machine.get("layout", ""))
    zh = machine.get("zh", MID)

    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>%s · 设计预览（尚未实装）</title><style>%s%s</style></head><body>"
             % (esc(TITLE), MP.CSS, EXTRA_CSS))

    # ── 页首 ──
    A.append(
        "<header><div class='wrap'><h1>机械动力：工法 · 新一系 · 氢氧燃料电池发电机组 · 设计 B · 紧凑开放式撬装版（现代洁净科技风） <span style='font-size:.72em;color:#93a0ad;font-family:Consolas,monospace'>fuel_cell_plant · Open-Air Skid · 7×4×4</span></h1>"
        "<div class='sub'>%s · 1 台（氢氧燃料电池发电机组 <code>fuel_cell_plant</code> · H₂ + O₂ → 水 + 电 · 比火力发电机组（8,192 FE/t）更高一级的清洁电站）· "
        "<b>设计 B · 紧凑开放式撬装：7×4×4 现代氢能 · 洁净科技实验室</b>（冷白/钛白 + 拉丝钛灰 + 深石墨 + 蓝绿玻璃 + 琥珀金；开放式钢架 / 露天设备撬装：轻薄垫板底座 + 2×2×2 露天电堆核心 + 水气平衡歧管 + 电控逆变柜 + 储罐 / 管线 / 仪表，非空气 55 / 112 = 49.1%%、空气 57 = 50.9%% 留白；dg 仅 1 格小防雨帽）· 3 件 <code>v5s_fcp_*</code> 新专属件 + %d 种 v5k 通用件（%s，经本套件 <code>_shared/kit.py</code> 副本调色板改色）· "
        "与设计 A（1970s 暖瓷工业风）同 id / 同 7×4×4 / 同 6 端口坐标朝向 / 同运行数值，只换设计语言 · 只做设计预览（未改 src / 未构建 / 未部署 / 未 commit）</div>"
        "<div class='badges'><span class='badge live'>⚠ 设计预览 · 尚未实装</span>"
        "<span class='badge ok'>设计 B · 紧凑开放撬装 · 现代洁净科技风</span>"
        "<span class='badge ok'>校验 0 错 0 警 · %d 非空气 / %d 空气（占 %.1f%% ≤ 55%%）</span>"
        "<span class='badge'>尺寸 7×4×4（x0..6 / y0..3 / z0..3 · 正面朝南）</span>"
        "<span class='badge'>开放化：旧 9×6×5 206 格 → 7×4×4 55 格（留白 50.9%%；专属件 5 → 3；dg 17 → 1）</span>"
        "<span class='badge'>模型盒子 %d · 接触边 %d · 几何分量 %d（悬空 %d）</span>"
        "<span class='badge'>专属件 3 种 / %d 格 · 通用件 %d 种 / %d 格</span>"
        "<span class='badge'>端口 6（双 GAS 口）· 满功率 16,384 FE/t · 缓冲 128,000 FE</span>"
        "<span class='badge'>研究节点 fuel_cell_power（建议 P3 r5）</span>"
        "<span class='badge plan'>特色发电线路 · 四级规划 ↓</span></div>"
        "<div class='banner'><span style='font-size:18px;line-height:1'>⚠</span><div><b>设计预览 · 尚未实装（设计 B · 紧凑开放式撬装 · 现代洁净科技风）</b> —— 按用户「不要单纯紧凑，臃肿是空间占得太满」：本轮重做为<b>开放式钢架 / 露天设备撬装</b>——"
        "尺寸 9×6×5 → <b>7×4×4</b>（包围盒 270 → 112）；非空气 206 → <b>55</b>（占包围盒 <b>49.1%% ≤ 55%%</b>，空气 <b>57 = 50.9%%</b> 留白）；模型盒子 681 → <b>245</b>、接触边 1,230 → <b>325</b>；"
        "专属件 5 → <b>3</b>（旧 <code>fcp_stack / fcp_manifold / fcp_condenser / fcp_inverter / fcp_radiator</code> 全部弃用，新做 <code>fcp_core</code> 电堆核心 / <code>fcp_ctrl</code> 电控逆变柜 / <code>fcp_balance</code> 水气平衡歧管）。"
        "<b>三层修订合并：</b>① 地台件 <code>dz</code> 只在 y=0 且改为零散垫板（10 格）+ 1 根 kj 支脚，不做整片地台、y=2 / y=3 无 dz；② 全机折板顶 <code>dg</code> 仅 <b>1 格</b>（(5,3,3) 电控柜顶小防雨帽），不再成排 / 成坡铺顶；③ y=1–2 为露天设备层（电堆上半 / 母排 / 电控柜上半 / 管线 / 仪表 / 储罐顶），设备间留空气缝，y=3 仅 2 格（kj 排气短柱 + 1 格防雨帽）、不封顶；"
        "<b>数值 / 运行逻辑 / 端口角色 / 研究 / 规划全部不变</b>（6 端口 (3,0,3) / (1,0,0) / (5,0,0) / (0,0,3) / (6,0,3) / (0,0,1)，最小曼哈顿距离 2）。"
        "本次<strong>不写入 src / 不构建 / 不部署 / 不 commit</strong>；本页包含与设计 A（1970s 暖瓷工业风）的逐项对照（<a href='#ab'>设计语言 A vs B 对照</a>）"
        "与大章节「特色发电线路 · 规划」（四梯队 + 能源流 SVG）。设计 A 独立页：<code>预览/新一系-氢氧燃料电池-20261229/index.html</code>；独立规划页：<code>预览/特色发电线路-20261229/index.html</code>。</div></div>"
        "</div></header>" % (DATE, len(used_kit), used_kit_toks, st["n_solid"], st["total"] - st["n_solid"],
                            100.0 * st["n_solid"] / st["total"],
                            st["n_boxes"], st["n_edges"], st["n_geo_components"], st.get("n_geo_floating", 0), sp_cells, len(used_kit), kit_cells))

    # ── 导航 ──
    A.append("<nav class='top'>"
             "<a href='#overview'>总览</a><a href='#render'>渲染</a><a href='#ab'>A vs B 对照</a><a href='#layers'>层图</a>"
             "<a href='#ports'>端口</a><a href='#parts'>专属件</a><a href='#kit'>通用件</a>"
             "<a href='#spec'>运行与配平</a><a href='#lineup'>特色发电线路</a><a href='#research'>研究树</a>"
             "<a href='#impl'>实装清单</a><a href='#faq'>取舍与问答</a>"
             "</nav><div class='wrap'>")

    # ── 一、总览 ──
    A.append("<h2 id='overview'>一、机器总览</h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>7×4×4</div><div class='l'>包围盒（x0..6 / y0..3 / z0..3 · 112 格）· 正面朝南 z=3 · 开放撬装</div></div>"
             "<div class='stat'><div class='n'>%d</div><div class='l'>非空气格（%d 专属件 + %d 通用件 + 1 中控台 + 5 端口）· 占 49.1%% ≤ 55%% · 空气 %d（50.9%% 留白）</div></div>"
             "<div class='stat'><div class='n'>%d</div><div class='l'>模型盒子（接触边 %d · 单连通 · 悬空 0）</div></div>"
             "<div class='stat'><div class='n'>3</div><div class='l'>专属件 <code>v5s_fcp_*</code>（fcp_core 电堆核心 / fcp_ctrl 电控逆变柜 / fcp_balance 水气平衡歧管；旧 5 件弃用）</div></div>"
             "<div class='stat'><div class='n'>6</div><div class='l'>端口（K · GAS_H2 · GAS_O2 · FLUID_OUT · FE · STRESS）· 最小曼哈顿距离 2</div></div>"
             "<div class='stat'><div class='n'>16,384 FE/t</div><div class='l'>满功率（2× 火电 8,192）· FE 缓冲 128,000 FE</div></div>"
             "<div class='stat'><div class='n sm'>H₂ 2,048 · O₂ 1,024 · 水 2,048 mB/t</div><div class='l'>满功率逐刻吞吐（2:1 化学计量）· 8 FE / mB H₂</div></div>"
             "<div class='stat'><div class='n'>62.5%%</div><div class='l'>电解闭环往返效率（6,400 → 4,000 FE/批，非永动机）· 水闭环</div></div>"
             "</div>" % (N_SOLID, sum(pid_cnt.get(p["pid"], 0) for p in SP),
                         sum(v for k, v in pid_cnt.items() if k in kit.PART), N_TOTAL - N_SOLID,
                         st["n_boxes"], st["n_edges"]))
    A.append("<div class='principles' style='margin-top:10px'>"
             "<div class='pr'><b>一句话定位：</b>%s</div>"
             "<div class='pr'><b>签名：</b>%s</div>"
             "<div class='pr'><b>主色：</b>%s</div>"
             "<div class='pr'><b>边界：</b>只吃 H₂ + O₂（2:1），只出 FE + 水（水可回收）；不烧煤、不烧油、无烟囱。"
             "不是永动机：电解水制氢 12.8 FE/mB H₂，本机只放回 8 FE/mB H₂（62.5%% 往返）；"
             "它的价值在「副产氢消纳 / 电→氢→电储能 / 比火电高一倍的清洁功率」，而不是凭空造电。与火电互不依赖（都用 <code>machine_fe_port</code> 出电）。</div>"
             "<div class='pr'><b>设计 B · 紧凑开放式撬装要点（与 A 的差异 / 开放化）：</b>配色从「暖瓷 + 钢灰 + 铜 + 蓝青」换成「冷白/钛白 + 拉丝钛灰 + 深石墨 + 蓝绿玻璃 + 琥珀金 + 氢青绿/氧天蓝 + 冰白 LED」；"
             "造型为开放式钢架 / 露天设备撬装：y=0 零散垫板 dz + 端口 / 中控 + 1 根 kj 支脚；y=1–2 露天设备层（2×2×2 电堆核心玻璃观察窗、水气平衡歧管双圆表、1×2 小电控逆变柜、琥珀母排、立式储罐、管道 / 阀门、8 只仪表），设备之间留空气缝；y=3 仅 2 格（kj 排气短柱 + 1 格 <code>dg:porcelain:S</code> 电控柜小防雨帽，全机 dg 仅 1 格、不封顶）；"
             "3 件新专属件（fcp_core / fcp_ctrl / fcp_balance）替代旧 5 件（fcp_stack / manifold / condenser / inverter / radiator 全部弃用）；通用件借本套件 <code>_shared/kit.py</code> 副本调色板整体改色。尺寸 9×6×5 → 7×4×4（非空气 206 → 55，占 49.1% ≤ 55%，空气 57 留白），数值 / 端口角色 / 运行逻辑与设计 A 紧凑版逐项一致，详见 <a href='#ab'>设计语言 A vs B 对照</a>。</div>"
             "</div>" % (esc(machine.get("pitch", "")), esc(machine.get("signature", "")), esc(machine.get("palette", ""))))

    # ── 二、渲染 ──
    A.append("<h2 id='render'>二、3D 渲染（多角度）</h2>")
    A.append("<div class='views' style='border:1px solid var(--line);border-radius:10px;overflow:hidden'>")
    for key in ("main", "back"):
        im, lab, sub = views[key]
        A.append("<div class='col'><div class='lab'>%s · %s</div>%s</div>"
                 % (esc(lab), esc(sub), img_tag(img_data(im, quality=85), "%s %s" % (zh, lab), lazy=False)))
    A.append("</div>")
    A.append("<div class='vgrid'>")
    for key in ("front", "east", "west", "north", "top", "nw"):
        im, lab, sub = views[key]
        A.append("<div class='vcard'><div class='lab'>%s</div>%s<div class='sub'>%s</div></div>"
                 % (esc(lab), img_tag(img_data(im, quality=80, width=420), "%s %s" % (zh, lab)), esc(sub)))
    A.append("</div>")
    A.append("<div class='svgcap'>视图说明：相机方位角 az 自 +X（东）起向 +Z（南）计；az=45° 即东南视角（正面 + 东端 FE 口），az=135° 即西南视角（正面 + 西端应力口），az=90° 自南向北正视，az=270° 自北向南看背面（双气口）。"
             "渲染器：<code>_shared/render.py</code>（与电芯装配线 / 火力发电套件同一套体素渲染器，同一 <code>parts.py</code> 真相源）。</div>")

    # ── 设计语言 A vs B 对照 ──
    A.append(build_ab_section(views, specials))

    # ── 三、层图 ──
    A.append("<h2 id='layers'>三、层图与布局 <span class='hsub'>7×4×4 · 自 machine.json layout 生成 · %d 非空气 / %d 空气（占 49.1%% ≤ 55%% · 4 层 y=0..3 · 开放撬装留白）</span></h2>" % (N_SOLID, N_TOTAL - N_SOLID))
    layers = RD.parse_grid(machine["layout"])
    SPART = {p["pid"]: p for p in SP}
    memo = {}

    def cellfn(tok):
        if tok not in memo:
            memo[tok] = cell_meta(tok, SP, SPART)
        return memo[tok]

    for y in range(SIZE[1]):
        title, desc = LAYER_INFO[y]
        A.append("<div class='layerblock'><div class='layerhd'><b>%s</b><div class='ld'>%s</div></div>%s"
                 "<div class='legend'>"
                 "<span class='lg'><i style='background:#221a10;border:1px solid #8a5a2a'></i>端口（GAS_H2 / GAS_O2 / FLUID_OUT / FE / STRESS）</span>"
                 "<span class='lg'><i style='background:#25170f;border:1px solid #a05a2a'></i>中控台 K（CONTROLLER）</span>"
                 "<span class='lg'><i style='background:#10201f;border:1px solid #2f6f6c'></i>专属件 v5s_fcp_*（fx 电堆核心 / fk 电控逆变柜 / fw 水气平衡歧管；旧 5 件弃用）</span>"
                 "<span class='lg'><i style='background:#18242b;border:1px solid #3d5a66'></i>通用件 · 冷白饰面（porcelain→洁净白：dz:porcelain / kj:porcelain / jl:porcelain / dg:porcelain）</span>"
                 "<span class='lg'><i style='background:#131b22;border:1px solid #2c3a46'></i>通用件 · 拉丝钛灰（steel：dz:steel / yb / rg / lq / zf / bp / mp）</span>"
                 "<span class='lg'>箭头 = 朝向（↑ 北 / → 东 / ↓ 南 / ← 西）</span>"
                 "</div></div>"
                 % (esc(title), desc, layer_table(layers, y, cellfn)))
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 1 · 氢氧燃料电池发电机组（紧凑开放式撬装 7×4×4）y=0 轻薄底座俯视平面（北在上，z=0 北/后 → z=3 南/前；x=0 西 → x=6 东）——6 个端口 / 中控在外圈朝外，dz 仅为零散垫板 + 1 根 kj 支脚（其余留空）；下方色带为上方 y=1..2 的对应功能区（水气平衡歧管 / 储罐 / 泵 / 仪表 → 2×2×2 露天电堆核心 → 琥珀母排 / 电控逆变柜）。</div></div>" % svg_plan(machine["layout"]))
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 2 · 工艺流程（三路制氢 → 储气罐 → 电堆叠片 → FE + 水回电解闭环）；「2 H₂ + O₂ → 2 H₂O + 电」，8 FE / mB H₂。</div></div>" % svg_flow())
    A.append("<h3 style='margin-top:14px'>建造材料清单（按 layout token 计格）</h3>")
    A.append(build_material_table(machine, report))

    # ── 四、端口表 ──
    A.append("<h2 id='ports'>四、端口表 <span class='hsub'>6 个接口（坐标 (x,y,z) · facing）· 两两不相邻（最小曼哈顿距离 2）· 角色不变 · 按 7×4×4 重排</span></h2>")
    A.append("<div class='rwrap'><table class='ptab'>"
             "<tr><th>端口</th><th>角色</th><th>坐标 (x,y,z)</th><th>朝向</th><th>方块</th><th>作用 / 说明</th><th>layout token</th></tr>")
    for k in PORT_ORDER:
        pm = PORT_META[k]
        pos = PORT_POS[k]
        A.append("<tr><td><b style='color:%s'>%s</b></td><td><code>%s</code></td><td class='num'><code>(%d,%d,%d)</code></td>"
                 "<td class='face'>%s %s</td><td><code>%s</code></td><td>%s</td><td><code>%s:%s</code></td></tr>"
                 % (pm["color"], esc(pm["zh"]), pm["role"], pos[0], pos[1], pos[2], pm["face"], pm["face_zh"],
                    esc(pm["block"]), esc(pm["desc"]), esc(pm["tok"]), pm["face"]))
    A.append("</table></div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>说明：<b>双 GAS 口</b>——两格都是既有方块 <code>machine_gas_port</code>（<code>MachineRole.GAS</code>），"
             "真实 <code>MachineSpec</code> 构造期只对「已实现端口」(ITEM/FE/STRESS) 强制唯一，GAS 为预留角色可多格，<code>GasPortRefresh</code> 遍历布局里全部 <code>machine_gas_port</code> 格刷新；"
             "但现有 <code>ModBlockCapabilities</code> 的气体口分派只认既有控制器类型，新 BE 需要新增 <code>FuelCellPlantBlockEntity</code> 分支并用 <code>found.portCell()</code> 区分 H₂ 口 / O₂ 口（H₂ 口只灌 H₂ 罐、O₂ 口只灌 O₂ 罐）。"
             "本套件 <code>_shared/render.py</code> 仅做了一处预览扩展：允许同一台机器有两格 GAS（<code>GAS_H2</code> / <code>GAS_O2</code> 两个 layout token，都映射到 <code>GAS</code> 角色），其余校验不变。"
             "FE 为 <code>machine_fe_port</code> 纯输出（<code>maxReceive=0</code>、<code>maxExtract=16,384</code>）；FLUID_OUT 为 <code>machine_fluid_port</code> 的 <code>FLUID_OUT</code> 角色（<code>minecraft:water</code>）；"
             "STRESS 为 <code>machine_stress_port</code>（128 SU）。坐标 / 朝向与 <code>machine.json</code> / summary.json <code>stats.roles</code> 逐项核对一致。</p>")

    # ── 五、专属件 ──
    A.append("<h2 id='parts'>五、3 件专属件（紧凑版新做） <span class='hsub'>v5s_fcp_core / fcp_ctrl / fcp_balance · 全部 facing=\"4\" / 布局 :S · 贴图按绝对坐标投影 · %d 格 · 旧 5 件 v5s_fcp_stack / manifold / condenser / inverter / radiator 全部弃用</span></h2>" % sp_cells)
    A.append("<div class='warnbox'><b>专属件换代：</b>旧 9×6×5 版的 5 件专属件 <code>fcp_stack</code>（7 盒八角电堆塔）/ <code>fcp_manifold</code>（5 盒进气歧管）/ <code>fcp_condenser</code>（4 盒水回收冷凝器）/ <code>fcp_inverter</code>（4 盒逆变器柜）/ <code>fcp_radiator</code>（5 盒散热器）——造型、盒表、命名均不再复用（也不出现在本页用件表 / 卡片 / 图鉴中）。"
             "紧凑版新做 3 件：<code>fcp_core</code>（token <code>fx</code>，6 盒，2×2×2 电堆核心 8 格）/ <code>fcp_ctrl</code>（token <code>fk</code>，4 盒，1×2 小控制柜 2 格）/ <code>fcp_balance</code>（token <code>fw</code>，5 盒，进气调压 + 水回收一体 2 格）。</div>")
    A.append("<div class='pgrid'>")
    for sp in specials:
        p = sp["part"]
        pid = p["pid"]
        cnt = pid_cnt.get(pid, 0)
        bzh = SPECIAL_BOX_ZH.get(pid, [])
        boxes = " · ".join("(%d,%d,%d)-(%d,%d,%d)%s" % (b[0], b[1], b[2], b[3], b[4], b[5],
                                                       (" " + bzh[i]) if i < len(bzh) else "")
                           for i, b in enumerate(p["boxes"]))
        A.append(
            "<div class='pcard'><div class='phd'><h3>%s <span class='id'>%s</span></h3>"
            "<div class='tags'><span class='pill'>pid <b>%s</b></span><span class='pill'>token <b>%s</b></span>"
            "<span class='pill'>方块 id <b>%s</b></span><span class='pill'>%d 盒</span><span class='pill'>布局用量 <b>%d</b> 格</span></div></div>"
            "<div class='pbody'><div class='col'>%s<div class='cap'>3D 单件（az=45° el=26°）· 正面朝南</div></div>"
            "<div><div class='pdesc'><b>%s</b> · %s<br>%s</div><div class='boxes'>盒表：%s</div>"
            "<div class='pal'>配色（设计 B）：冷白/钛白<span class='sw' style='background:#e5ebee'></span>"
            "拉丝钛灰<span class='sw' style='background:#8d979f'></span>"
            "深石墨<span class='sw' style='background:#39424a'></span>"
            "琥珀金<span class='sw' style='background:#e6b450'></span>"
            "蓝绿玻璃<span class='sw' style='background:#8fe0dc'></span>"
            "氢青绿 H₂<span class='sw' style='background:#34c7a8'></span>"
            "氧天蓝 O₂<span class='sw' style='background:#3d9be9'></span>"
            "水<span class='sw' style='background:#58b6e8'></span>"
            "冰白 LED<span class='sw' style='background:#c9eeec'></span>（每面独立手绘 · 每面 ≤7 色 · 无连纹）</div></div></div>"
            "<div class='pfaces'>%s<div class='cap'>六面 16×16 贴图（按 北 · 东 · 南 / 西 · 上 · 下 排列；16px 原图 NEAREST 放大 6×；四面互不雷同、无复制 / 旋转 / 镜像）</div></div></div>"
            % (esc(p.get("zh", pid)), esc(p.get("en", "")), esc(pid), esc(p["token"]), esc(SPECIAL_BLOCK[pid]),
               len(p["boxes"]), cnt,
               img_tag(img_data(sp["img3d"], quality=85), "%s 3D 单件" % p.get("zh", pid)),
               esc(p.get("zh", pid)), esc(p.get("en", "")), esc(p.get("desc", "")), esc(boxes),
               img_tag(img_data(sp["faces"], fmt="PNG"), "%s 六面贴图" % p.get("zh", pid))))
    A.append("</div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>朝向约定：三件新专属件均 <code>facing=\"4\"</code>（4 向盒体旋转），布局全部以 <code>:S</code> 摆放；特殊件贴图由渲染器按<b>绝对世界面</b>投影（世界南面 = 贴图 south），"
             "与 <code>parts.py</code> 的 <code>SPECIAL</code> 表 / summary.json <code>special_parts</code> 逐项一致；颜色字符合计每面 ≤7（底纹 iron 4 色 + 至多 3 个强调色），已过 <code>audit_grid</code> 与「六面不雷同」校验。</p>")

    # ── 六、通用件图鉴 ──
    A.append("<h2 id='kit'>六、新通用机件 v5 图鉴（19 件 · 本机用到 %d 件）</h2>" % len(used_kit))
    used_flat = []
    for p in used_kit:
        for tok, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0])):
            if tok.split(":")[0] == p["token"]:
                pt = pretty_tok(tok)
                used_flat.append("<code>%s</code> %s×%d" % (pt, tok_zh(pt), n))
    A.append("<p style='color:var(--dim);font-size:12.5px'>本机用到的 %d 种通用件（按「基础件+饰面」计格）："
             % len(used_kit) + "、".join(used_flat)
             + "（<code>dz</code> / <code>kj</code> / <code>jl</code> / <code>dg</code> 可按工位选冷白 <code>:porcelain</code> 或拉丝钛灰 <code>:steel</code> 饰面，其余为钛灰 / 深色原色）。"
             "<b>设计 B 改色说明：</b>本套件 <code>_shared/kit.py</code> 是独立副本，已在其中把 v5 色板整体重映射 —— porcelain 暖瓷 → 冷白/钛白、steel 钢灰 → 拉丝钛灰、copper 铜 → 高压琥珀金、gblue 玻璃蓝 → 蓝绿玻璃、lchem → 氢青绿、graphite/dark → 深石墨；"
             "其它套件的 <code>_shared</code> 未动。其余 %d 件为同套件图鉴（未在本机使用）。</p>" % (19 - len(used_kit)))
    A.append("<div class='kgal'>%s</div>" % MP.kit_gallery())

    # ── 七、运行规格与配平 ──
    A.append("<h2 id='spec'>七、运行规格、状态机与配平 <span class='hsub'>设计值，待拍板 / 待实装</span></h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>16,384 FE/t</div><div class='l'>满功率 = 1,024 电堆单元/t × 16 FE（= 2× 火电）· 最大输出 16,384 FE/t</div></div>"
             "<div class='stat'><div class='n'>128,000 FE</div><div class='l'>FE 缓冲（只出不进 · 满功率 7.8 刻）· machine_fe_port 纯输出</div></div>"
             "<div class='stat'><div class='n sm'>H₂ 32,000 mB</div><div class='l'>氢气罐（只收 hydrogen）· 满功率撑 15.6 刻</div></div>"
             "<div class='stat'><div class='n sm'>O₂ 16,000 mB</div><div class='l'>氧气罐（只收 oxygen）· 与 H₂ 储罐 2:1 等比</div></div>"
             "<div class='stat'><div class='n sm'>水 32,000 mB</div><div class='l'>副产水罐（只出 minecraft:water）· 满功率撑 15.6 刻</div></div>"
             "<div class='stat'><div class='n'>128 SU</div><div class='l'>应力输入（循环泵 / 压缩机 / 冷却泵）· 转速 0 → 停堆</div></div>"
             "<div class='stat'><div class='n'>8 状态</div><div class='l'>未成型 / 缺氢 / 缺氧 / 水满 / FE 满 / 应力不足 / 运行中 / 满功率</div></div>"
             "<div class='stat'><div class='n'>8 FE/mB H₂</div><div class='l'>电堆能量口径（电解 12.8 FE/mB H₂ → 往返 62.5%）</div></div>"
             "</div>")
    A.append("<h3 style='margin-top:14px'>逐刻运行逻辑（整数单元，无舍入漂移）</h3>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>电堆单元（原子）：</b>1 单元 = 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE（2 H₂ + O₂ → 2 H₂O + 电，2:1 化学计量）。"
             "每刻先算 <code>u = min(1024, FE 余量 // 16, H₂ 罐 // 2, O₂ 罐, 水罐余量 // 2)</code>；"
             "u ≥ 1 时同刻原子扣 <code>2u</code> mB H₂、<code>u</code> mB O₂，加 <code>16u</code> FE、<code>2u</code> mB 水；"
             "u = 0 时按状态优先级报停堆（不扣气、不产水、不发电）。满功率 u = 1,024 → 2,048 H₂ + 1,024 O₂ → 2,048 水 + 16,384 FE / 刻。</div>"
             "<div class='pr'><b>进气 / 出水：</b>H₂ 口（GAS_H2，(1,0,0) 朝北）只灌 H₂ 罐、O₂ 口（GAS_O2，(5,0,0) 朝北）只灌 O₂ 罐，各只进不出、拒混合气 / 异种气；"
             "水口（FLUID_OUT，(0,0,3) 朝南）只出 <code>minecraft:water</code>，只出不进；水罐满则停堆（不自动排空），抽走即恢复。</div>"
             "<div class='pr'><b>FE 出电：</b><code>machine_fe_port</code>（(6,0,3) 朝南）暴露控制器蓄电罐的<b>抽取面</b>（<code>maxExtract = 16,384 FE/t</code>，<code>maxReceive = 0</code>）；"
             "FE 缓冲满（余量 &lt; 16 FE）即节流停堆；与火电同一方块、同一能力写法，区别只在 <code>maxExtract</code> 与 <code>maxReceive = 0</code>。</div>"
             "<div class='pr'><b>应力 / 未成型：</b>STRESS (0,0,1) 朝西需 128 SU 且转速非 0；未成型不耗气、不出电、不占应力。"
             "独立 BE：<code>FuelCellPlantBlockEntity</code>（<code>MultiblockController</code> + <code>ContainerData</code> + <code>IHaveGoggleInformation</code>），设计规格见下。</div>"
             "</div>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 3 · 状态机：u = min(1,024, FE 余量//16, H₂//2, O₂, 水余量//2)；u=0 时按 未成型 → 缺氢 → 缺氧 → 水满 → FE 满 → 应力不足 的优先级报停堆；u≥1 运行（部分功率），u=1,024 满功率。</div></div>" % svg_state())
    A.append("<div class='rwrap'><table class='rtab' style='min-width:760px'><tr><th>状态</th><th>中文</th><th>触发条件</th><th>行为</th></tr>")
    for code, zh, cond, act in STATES:
        A.append("<tr><td><code>%s</code></td><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (esc(code), esc(zh), esc(cond), esc(act)))
    A.append("</table></div>")
    A.append("<h3 style='margin-top:14px'>配平算式表（每刻 / 每 20 刻 / 每批）</h3>")
    A.append(build_spec_tables())
    A.append("<h3 style='margin-top:14px'>净能量回报与制氢成本</h3>")
    A.append(build_balance_table())
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 4 · 能量账：电解水投入 6,400 FE → 电堆放回 4,000 FE（62.5%%，净 −2,400 FE/批）；水 500 mB 回电解闭环（净耗水 0）；每 1,000 mB H₂ 口径下与直接烧煤 / 蒸汽重整对照。</div></div>" % svg_balance())
    A.append("<h3 style='margin-top:14px'>氢气 / 氧气来源（读自已实装配方）</h3>")
    A.append(build_h2_sources_table())
    A.append("<h3 style='margin-top:14px'>与火力发电机组对比（更高级在哪）</h3>")
    A.append(build_compare_table())
    A.append("<div class='okbox'><b>结论：</b>燃料电池把单机功率翻倍到 16,384 FE/t、紧凑开放撬装只占 55 非空气格（7×4×4 包围盒的 49.1%，留白 50.9%；功率密度 297.89 FE/t/格 = 13.9× 火电）、不烧煤不排烟、副产水可回电解闭环；"
             "代价是要 H₂/O₂ 基础设施、128 SU 应力与 62.5% 的电解往返效率。它不是「免费电」，而是比火电更高一级的<b>清洁高效电站 / 储能调峰 / 副产氢消纳</b>。</div>")

    # ── 八、特色发电线路 · 规划（大章节） ──
    A.append(build_lineup_section(standalone=False))

    # ── 九、研究树 ──
    A.append("<h2 id='research'>九、研究树位置 <span class='hsub'>新增 fuel_cell_power · gas 分支 · P3 r5（建议）</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 5 · 研究树局部：thermal_power + steam_reformer + cryo_air_tower + electrolysis → fuel_cell_power（P3 r5 · 12 卡 / 16,000 FE / 120 s）解锁本机；下游规划子节点 solar_power（P3 r6）/ rtg_power（P4 r6）。</div></div>" % svg_research_local())
    A.append("<div class='rwrap'><table class='rtab' style='min-width:760px'>"
             "<tr><th>节点</th><th>阶段 / 阶</th><th>分支</th><th>成本</th><th>前置</th><th>解锁（与本机相关）</th></tr>")
    A.append("<tr><td><code>thermal_power</code></td><td>P2 r3</td><td>metal</td><td>8 卡 / 8,000 FE / 75 s</td><td><code>melting_furnace</code>、<code>chemical_engineering</code>、<code>organic_chemicals</code></td><td>火力发电机组（已实装；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>steam_reformer</code></td><td>P1 r2</td><td>gas</td><td>6 卡 / 6,000 FE / 60 s</td><td><code>arc_smelting</code>、<code>electrolysis</code>、<code>chemical_engineering</code>、<code>organic_chemicals</code>、<code>gas_mixer</code>、<code>roasting_kiln</code></td><td>蒸汽重整炉（制 H₂/CO；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>cryo_air_tower</code></td><td>P1 r2</td><td>gas</td><td>6 卡 / 6,000 FE / 60 s</td><td><code>electrolysis</code>、<code>chemical_engineering</code>、<code>atmosphere_collector</code>、<code>organic_chemicals</code></td><td>深冷空分塔（O₂ 分离；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>electrolysis</code></td><td>P0 r1</td><td>chem</td><td>4 卡 / 4,000 FE / 45 s</td><td><code>basic_computing</code></td><td>电解池（电解水 2:1 产 H₂/O₂；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>fuel_cell_power</code> ★</td><td><b>P3 r5</b></td><td>gas</td><td><b>12 卡 / 16,000 FE / 120 s</b></td><td><code>thermal_power</code>、<code>steam_reformer</code>、<code>cryo_air_tower</code>、<code>electrolysis</code></td>"
             "<td><b>氢氧燃料电池发电机组（7×4×4 紧凑版；中控台 machine_console_fuel_cell_plant + 3 件 v5s_fcp_* 专属件 fcp_core / fcp_ctrl / fcp_balance + 蓝图 / 手册条目）</b></td></tr>")
    for nid, zh, meta, br, cost, pre in RESEARCH["children"]:
        A.append("<tr><td><code>%s</code>（规划）</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s（概念，未设计细节）</td></tr>"
                 % (nid, esc(meta), esc(br), esc(cost), "、".join("<code>%s</code>" % esc(p) for p in pre), esc(zh)))
    A.append("</table></div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>说明：<code>MACHINE_STAGE['fuel_cell_plant'] = 'P3'</code>；<code>unlock.machine = fuel_cell_plant</code>、<code>unlock.console = craft_machine_console_fuel_cell_plant</code>（建议）。"
             "样件复用 <code>unit_operations:graphite_electrode</code>（石墨电极 / 双极板材料），不新增物品。"
             "树总量 61 → 62（只加本机节点）；若同时立项光伏 / RTG 规划节点则 61 → 64（+3）。阶段 / 阶 / 成本均不早于、不便宜于任何前置（已按 <code>STAGE_ORDER</code> 与 RANK_COST 自检）。</p>")

    # ── 十、实装落点与验证清单 ──
    A.append("<h2 id='impl'>十、实装落点与验证清单 <span class='hsub'>待拍板后再实装</span></h2>")
    A.append("<div class='warnbox'><b>当前状态：尚未实装。</b> 本节是拍板后的施工清单：氢氧燃料电池发电机组（7×4×4 紧凑版）、3 件新专属件（fcp_core / fcp_ctrl / fcp_balance）、中控台、研究节点、蓝图均未落入 <code>src/</code>；"
             "本套件只提供设计真相源（<code>_work/fuel_cell_plant/machine.json</code> + <code>parts.py</code>）与预览。"
             "<code>工具/v5_textures.py</code> 未改动：本套件目录不在其 <code>SPECIAL_BASES</code> 列表里，不会被正式生成器扫到；拍板实装时再把它加入 <code>SPECIAL_BASES</code>（或先加 <code>EXCLUDE_WORK</code>）。"
             "<b>设计 A / B 二选一：</b>两版机器事实（id、7×4×4 紧凑尺寸、6 端口、数值）完全一致；拍板实装时选设计 B 则采用本套件 <code>parts.py</code>（新 3 件）+ 本套件色板映射（冷白/钛灰/琥珀金/蓝绿玻璃/氢青绿），选设计 A 则用 <code>预览/新一系-氢氧燃料电池-20261229/</code> 的暖瓷版。</div>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>待实装文件（建议）</b><ul class='chk'>"
             "<li><code>multiblock/FuelCellPlantSpec.java</code> —— <code>MachineSpec</code> 登记进 <code>MachineSpecs.ALL</code>（7×4×4 布局 / 6 端口反查 / 蓝图共用；两格 GAS 均 <code>machine_gas_port</code>，构造期不冲突）</li>"
             "<li><code>block/FuelCellPlantConsoleBlock.java</code> —— <code>machine_console_fuel_cell_plant</code></li>"
             "<li><code>blockentity/FuelCellPlantBlockEntity.java</code> —— <code>MultiblockController</code> + <code>ContainerData</code> + <code>IHaveGoggleInformation</code>；"
             "H₂ 罐 32,000 mB / O₂ 罐 16,000 mB / 水罐 32,000 mB / FE 128,000 FE；纯门：<code>FE</code> 只出不进（<code>maxExtract=16,384</code>、<code>maxReceive=0</code>）；"
             "<b>双 GAS 口按端口格号分罐</b>：<code>getGasPortCapability(int portCell)</code> 或按世界端口位置区分 H₂ 口 / O₂ 口（H₂ 口 fill 只进 H₂ 罐、drain 恒空；O₂ 口同理）</li>"
             "<li><code>menu/FuelCellPlantMenu.java</code> + <code>client/FuelCellPlantScreen.java</code>（三罐 + FE 缓冲 + 功率/效率 + 应力 RPM + 状态灯；沿用通用机器面板模板）</li>"
             "<li>注册：<code>ModV5Blocks</code> 追加 3 个 <code>v5s_fcp_*</code>（fcp_core / fcp_ctrl / fcp_balance）；<code>ModBlockCapabilities</code> 气体口 / 流体口 / FE 口分派各加 <code>FuelCellPlantBlockEntity</code> 分支（气体口分支要用 <code>found.portCell()</code>）；<code>ModCreativeTabs</code>；<code>ClientSetup</code>（Screen）</li>"
             "</ul></div>"
             "<div class='pr'><b>资源与数据</b><ul class='chk'>"
             "<li>3 件新专属件方块状态 / 模型 / 贴图（<code>parts.py</code> 手绘贴图 + 盒表 → 生成器，与 <code>V5Shapes</code> 3 条盒表一致：fcp_core 6 盒 / fcp_ctrl 4 盒 / fcp_balance 5 盒；每面 ≤7 色、六面不雷同）；旧 5 件不实装</li>"
             "<li>中控台合成配方 <code>craft_machine_console_fuel_cell_plant</code>（建议：与火电中控台同形，换 3 件新专属件 fcp_core / fcp_ctrl / fcp_balance / 石墨双极板材料，数值待定）</li>"
             "<li>lang zh/en、掉落表、JEI 机器页（复用既有 <code>machine_recipe</code> / 机器展示类目）、手册新一页含本机一栏</li>"
             "<li>蓝图「氢氧燃料电池发电机组蓝图.nbt」（<code>gen_blueprint_gas.py</code> 蓝图安装表 +1）</li>"
             "</ul></div>"
             "<div class='pr'><b>研究门禁收口（<code>工具/research_tree_data.py</code>）</b><ul class='chk'>"
             "<li><code>NODE_DEFS</code> 追加 <code>fuel_cell_power</code>（gas · P3 · rank 5 · 12 卡 / 16,000 FE / 120 s · 前置 thermal_power / steam_reformer / cryo_air_tower / electrolysis · 样件 graphite_electrode · machine fuel_cell_plant）</li>"
             "<li><code>MACHINE_STAGE['fuel_cell_plant'] = 'P3'</code>；<code>MACHINE_CONSOLE_RID['fuel_cell_plant'] = 'craft_machine_console_fuel_cell_plant'</code>；<code>MACHINE_SPEC['fuel_cell_plant'] = (55, 57, 0)</code></li>"
             "<li><code>ResearchUiLayout.NODE_COUNT</code> 61 → 62（+1）；重跑 <code>gen_research_tree.py</code> / <code>reachability.py</code>（拓扑校验、0 阻塞）</li>"
             "</ul></div>"
             "<div class='pr'><b>验证清单（实装后跑）</b><ul class='chk'>"
             "<li>静态校验：<code>check_model_solid</code> / <code>check_model_faces</code> / <code>check_blockstates</code> / <code>check_lang_keys</code> / <code>check_blueprint_installer</code>；<code>check_energy_sink.py --selftest</code>（<code>machine_fe_port</code> 纯输出 <code>maxReceive=0</code> 属受控豁免）</li>"
             "<li>研究：<code>audit.py</code> / <code>reachability.py</code>（62 节点、0 阻塞）</li>"
             "<li>构造冒烟：FuelCellPlantSpec（两格 GAS 不冲突）+ ConsoleBlock + BE + Menu/Screen；3 个 <code>v5s_fcp_*</code> 注册与世界渲染</li>"
             "<li>实机手测：7×4×4 成型（缺格 / 多格 / 错向）；6 端口朝向与端口反查（H₂ 口 / O₂ 口分别反查同一控制器并区分罐）；"
             "H₂/O₂ 只收对应纯气、拒混合气；u = min(...) 逐刻配平（2,048 H₂ + 1,024 O₂ → 2,048 水 + 16,384 FE / 刻，整数无漂移）；"
             "缺氢 / 缺氧 / 水满 / FE 满 / 应力不足停堆与恢复；FE 缓冲只出不进；水回电解池闭环（6,400 → 4,000 FE）；蓝图放置；JEI；手册</li>"
             "<li>性能：16,384 FE/t 输出对接 CA 大连接器（5,000 FE/t/面，需 4 面）；满功率 2,048 mB/t H₂ 的气管吞吐（≥16 路并联气泵 / 储罐直连，待实测 / 高门槛）实测</li>"
             "</ul></div>"
             "</div>")

    # ── 十一、设计取舍 / 问答 ──
    A.append("<h2 id='faq'>十一、设计取舍与常见问答</h2>")
    A.append("<dl class='faq'>"
             "<dt>Q1：为什么满功率 16,384 FE/t 却只给 8 FE / mB H₂？</dt>"
             "<dd>电解水已实装：500 mB 水 + 6,400 FE（100 刻 × 64 FE/t）→ 500 H₂ + 250 O₂，即 12.8 FE / mB H₂。若燃料电池给出高于 12.8 FE / mB H₂，玩家用「电解池 → 燃料电池」就能凭空刷电（用户示例的 100 mB/20 刻 = 819 FE/mB 会放大 64×）。"
             "取 PEMFC 实际电平 60% 左右 → 8 FE / mB H₂（62.5% 往返），既避免永动机，又让 16,384 FE/t 的额定功率站得住——只要你有足够的氢。</dd>"
             "<dt>Q2：那满功率 2,048 mB H₂/t 是不是太吃气？</dt>"
             "<dd>是重工业级：≈ 409.6 台（约 410 台）电解池满速（每台 5 mB/t H₂），或 409.6 台氯碱池副产。单台 256 RPM 气泵管网限速约 128 mB/t，满功率需 ≥16 路并联气泵或高压储罐阵列直连（待实测 / 高门槛）；"
             "设计上允许按可用气量部分功率运行（u &lt; 1,024）。「加强也动」已拍板：燃料电池随火电同步放大到 16,384 FE/t（2× 新火电 8,192）；若实测气量门槛过高，可下调额定（如 8,192 FE/t → 1,024 mB H₂/t）或调整产氢配方。</dd>"
             "<dt>Q3：为什么是两个 <code>machine_gas_port</code> 而不是一个新方块？</dt>"
             "<dd>源码里只有 <code>machine_gas_port</code> 一种气体口（<code>MachineRole.GAS</code>），且 <code>MachineSpec</code> 只对已实现端口（ITEM/FE/STRESS）强制唯一，GAS 可多格；<code>GasPortRefresh</code> 也按全部 GAS 格刷新。"
             "现有气体机器只用了单气口，能力分派按控制器类型；新 BE 增加分支并接收 <code>found.portCell()</code> 即可区分 H₂ 口 / O₂ 口。复用既有方块，不新增端口方块。</dd>"
             "<dt>Q4：水为什么是 FLUID_OUT 而不是循环回内部？</dt>"
             "<dd>副产水必须看得见、能接走：BE 内部有 32,000 mB 水罐，满则「水满」停堆；玩家可把 FLUID_OUT 接到电解池或水罐，实现「电解水 → 燃料电池 → 水 → 电解」闭环（净耗水 0，净耗电 37.5%）。</dd>"
             "<dt>Q5：和火电比到底「高级」在哪？</dt>"
             "<dd>① 单机 16,384 vs 8,192 FE/t；② 紧凑开放撬装 7×4×4 功率密度 297.9 vs 21.4 FE/t/非空气格（包围盒 146.3 vs 11.7；旧 9×6×5 口径 79.5 / 60.7）；③ 清洁（无烟无固废，水闭环）；④ 是「储能 / 调峰 / 副产氢消纳」装置，接 9 档电池可削峰填谷；⑤ 研究更晚（P3 r5 vs P2 r3），要气体化工链支撑。</dd>"
             "<dt>Q6：光伏和 RTG 为什么只是规划？</dt>"
             "<dd>用户本轮只要求先把燃料电池的 HTML 预览做出来并规划「特色发电线路」。光伏 / RTG 的尺寸、输出、研究、专属件都是估算 / 建议，标「规划 / 概念，未设计细节」，待拍板后再各自出设计预览。</dd>"
             "<dt>Q7：紧凑版（7×4×4）相对旧 9×6×5 改了什么？三次修订后是什么形态？</dt>"
             "<dd>只收紧体量与造型、改成留白，不改数值：尺寸 9×6×5 → 7×4×4（包围盒 270 → 112）；非空气 206 → <b>55</b>（占 49.1% ≤ 55%；空气 57 = 50.9% 留白）；模型盒子 681 → 245、接触边 1,230 → 325；"
             "取消 2×2×3 八角电堆塔 / 2×2 冷凝器 / 2×2×2 逆变器柜阵 / 5 件散热器阵列，收成 2×2×2 露天电堆核心 <code>fcp_core</code> + 1×2 小控制柜 <code>fcp_ctrl</code> + 进气调压与水回收一体歧管 <code>fcp_balance</code>；旧 5 件专属件（fcp_stack / manifold / condenser / inverter / radiator）全部弃用、不复用造型 / 盒表 / 命名。"
             "<b>三次修订：</b>① 地台件 <code>dz</code> 只在 y=0 且改为零散垫板（10 格）+ 1 根 kj 支脚，y=2 / y=3 无任何 dz；② 全机折板顶 <code>dg</code> 仅 1 格（(5,3,3) 电控柜顶小防雨帽），不再成排 / 成坡铺顶；③ y=1–2 为露天设备层（电堆上半 / 母排 / 电控柜上半 / 管线 / 阀门 / 仪表 / 储罐顶 / 泵），设备间留空气缝；y=3 仅 2 格（kj 排气短柱 + 1 格防雨帽）、不封顶。"
             "6 端口角色不变、坐标 (3,0,3)/(1,0,0)/(5,0,0)/(0,0,3)/(6,0,3)/(0,0,1)（两两曼哈顿距离 ≥ 2）；16,384 FE/t、128,000 缓冲、128 SU、罐容、8 状态、研究节点与四梯队规划全部不变。</dd>"
             "<dt>Q8：和创想附加的电池 / CA 连接器怎么衔接？</dt>"
             "<dd>燃料电池 16,384 FE/t 需 4 面 CA 大连接器（5,000 FE/t/面）；火电 8,192 需 2 面。储能侧工法 9 档电池（T0 512,000 FE → T8 131,072,000 FE；T8 充 65,536 / 放 262,144 FE/t，1:1 无损）自 T3 起容量与功率双超 CA 蓄能块（2M FE / 5,000 FE/t）。</dd>"
             "</dl>")

    A.append("<div class='foot'>机械动力：工法 · 新一系 · 氢氧燃料电池发电机组 · 设计 B · 紧凑版（现代洁净科技风） 设计预览（%s）· 仅设计预览，未实装<br>"
             "生成器：<code>预览/新一系-氢氧燃料电池-设计B-20261229/gen_index.py</code> · 单文件离线（全部图片 base64 内嵌，0 外链）· 设计 A 对照页 <code>预览/新一系-氢氧燃料电池-20261229/index.html</code> · "
             "数据来源：<code>src/main/resources/data/unit_operations/recipe/</code>（electrolysis_water / chlor_alkali / gas_reform_* / gas_air_collect）、"
             "<code>ThermalPowerBalance.java</code>、<code>ThermalPowerSpec.java</code>、<code>MachineSpec.java</code>、<code>预览/储能电池-20261229/设计.md</code> · "
             "<code>_work/fuel_cell_plant/machine.json</code> + <code>parts.py</code> · 独立规划页 <code>预览/特色发电线路-20261229/index.html</code></div>" % DATE)
    A.append("</div>")
    A.append("<script>document.querySelectorAll('nav.top a').forEach(a=>a.addEventListener('click',e=>{var t=document.querySelector(a.getAttribute('href'));if(t){e.preventDefault();t.scrollIntoView({behavior:'smooth'});}}));</script>")
    A.append("</body></html>")
    return "\n".join(A)



# ═══════════════════════════════════════════════════════════════════════════
# 设计说明（design.md）
# ═══════════════════════════════════════════════════════════════════════════
DESIGN_MD = """# 氢氧燃料电池发电机组 `fuel_cell_plant` · 设计说明（设计 B · 紧凑开放式撬装 · 现代氢能 · 洁净科技实验室）

> 设计预览 · 尚未实装。数值均为设计值，待拍板。与设计 A 紧凑版（`预览/新一系-氢氧燃料电池-20261229/`，1970s 暖瓷工业风）
> **同 id / 同 7×4×4 / 同 6 端口坐标朝向 / 同运行数值**，只换设计语言（配色 + 专属件造型 + 内部排布）。
> **2026-12-29 三次修订（用户：不要单纯紧凑，臃肿是空间占得太满；不要滥用折板顶 dg）**：尺寸 **9×6×5 → 7×4×4**（x0..6 / y0..3 / z0..3，正面朝南 z=3；包围盒 270 → 112）；
> 非空气 **206 → 55**（占包围盒 **49.1% ≤ 55%**；空气 **57 = 50.9% 留白**）；模型盒子 **681 → 245**、接触边 **1,230 → 325**；
> 专属件 **5 件 → 3 件**——旧 `fcp_stack` / `fcp_manifold` / `fcp_condenser` / `fcp_inverter` / `fcp_radiator`（`v5s_fcp_stack` 等 5 个方块 id）**全部弃用**（造型 / 盒表 / 命名不复用、不再出现在用件表 / 卡片 / 图鉴），新做
> `fcp_core`（token `fx`，氢氧电堆核心，6 盒）/ `fcp_ctrl`（token `fk`，电控逆变柜，4 盒）/ `fcp_balance`（token `fw`，水气平衡歧管，5 盒）。
> 形态：**开放式钢架 / 露天设备撬装（open-air skid）**——y=0 轻薄底座（零散 `dz` 垫板 10 格 + 1 根 `kj` 支脚 + 6 端口 / 中控，其余 11 格留空）；y=1–2 露天设备（2×2×2 电堆核心、水气平衡歧管、电控逆变柜、立式储罐、泵、管线 / 阀门、8 只仪表），设备间留空气缝、不封顶；y=3 仅 2 格（`kj` 排气短柱 + 1 格 `dg:porcelain:S` 电控柜小防雨帽）。
> **dz 只在 y=0**（y=2 / y=3 无 dz）；**全机 dg 仅 1 格**（不再成排 / 成坡铺顶）；无 2×2×3 八角塔 / 2×2 冷凝器 / 2×2×2 逆变柜阵 / 5 件散热器阵列。
> **数值与运行逻辑全部不变**：满功率 **16,384 FE/t**（2× 新火电 8,192）、FE 缓冲 **128,000**、应力 **128 SU**、H₂ 32,000 / O₂ 16,000 / 水 32,000 mB；原子单元 2 H₂ + 1 O₂ → 2 水 + 16 FE（8 FE/mB、62.5% 往返）；8 状态；满功率 ≈ 410 台电解池满速。
> 规划数值同步（与设计 A 一致）：光伏峰值 16,384 FE/t（日内 ≈ 1.25 亿 FE、均摊 ≈ 5,215 FE/t）、RTG 恒定 32,768 FE/t；研究节点与成本不变。

## 一、一句话定位

比火力发电机组（`thermal_power_unit`，13×9×6，最高 8,192 FE/t）更高一级的清洁电站：**7×4×4 现代氢能 · 洁净科技实验室 · 紧凑开放式撬装机组**（正面朝南），
吃 **H₂ + O₂（2:1 化学计量）** 产 **FE + 水**（PEMFC 质子交换膜燃料电池），**满功率 16,384 FE/t（2× 火电）**、FE 缓冲 128,000 FE、副产水 1:1 回收（可回送电解池闭环）。
设计 B 的视觉主张：冷白/钛白机壳 + 拉丝钛灰框架 + 深石墨暗部 + 蓝绿玻璃观察窗 / 液位管 + 琥珀金高压母排 + 氢青绿 / 氧天蓝识别色 + 冰白 LED 细缝 —— 清爽、细线条、实验室示范站感；本轮改为**开放式钢架 / 露天设备撬装**：不再把包围盒塞满，轻薄底座 + 露天设备 + 大量留白（非空气 55 / 112 = 49.1%），冷白 / 钛银 / 青蓝观感与细节全部保留。

## 二、签名剪影

- **7×4×4 开放撬装**（x0..6 / y0..3 / z0..3，正面 z=3 朝南；包围盒 112 格、非空气 55 格、空气 57 格 = 50.9% 留白）：y=0 轻薄底座（零散垫板 dz 10 + kj 支脚 1 + 6 端口 / 中控，11 格留空）；y=1–2 露天设备层：中央 **2×2×2 露天电堆核心** `fx:S`（8 格，2 块高，不再穿出屋面），前西角 / 后脊各一只 **水气平衡歧管** `fw:S`，前东侧 **小电控逆变柜** `fk:S`（1×2 格）+ 琥珀母排 `mp`（(4,1,3)/(4,2,3)），西 / 东各一只立式储罐 `lq`（与电堆之间各留 1 格空气缝），后脊两台进气压缩机 `bp` + 循环泵 `bp` + 气管 `rg` / 阀门 `zf` + 8 只仪表 `yb`；y=3 仅 2 格（电堆顶 `kj` 排气短柱 + 电控柜顶 1 格 `dg` 小防雨帽）。
- **自左向右的能源流**：后墙 GAS_H2 (1,0,0) / GAS_O2 (5,0,0) → 进气压缩机 `bp` → 后脊 `rg · fw:S · rg`（中央水气平衡歧管）→ 中央 2×2×2 电堆核心 → 琥珀母排 `mp` → 电控逆变柜 `fk:S` → 前右 FE 出电口 (6,0,3)；副产水经前西角歧管从前左水口 (0,0,3) 出。
- **正面 z=3 四层**：y=0 水口 · 垫板 · 垫板 · 中控台 K · 垫板 · 垫板 · FE 口；y=1 水气平衡歧管 fw（双圆盘表）· 仪表 yb · 电堆核心 fx ×2（2×2 玻璃观察窗下层）· 母排 mp · 电控逆变柜 fk；y=2 仪表 yb（歧管顶）· 电堆核心 fx ×2（玻璃窗上层）· 母排 mp · 电控逆变柜 fk（上层）；y=3 仅 (5,3,3) 1 格 `dg:porcelain:S` 防雨帽 + (3,3,3) 1 格 `kj` 排气短柱。
- **背面 z=0 服务脊**：y=1 `bp（(1,1,0) 压在 GAS_H2 上）· rg · fw:S · rg · bp（(5,1,0) 压在 GAS_O2 上）`；y=2 电堆北面两根接入管 `rg:E` / `zf:E` + 后歧管顶仪表 yb；y=0 三格零散垫板 `dz:steel · dz:porcelain · dz:steel` 夹在两气口之间（两端空气）。
- **顶面 y=3**：不封顶；仅电堆顶排气短柱 `kj` + 电控柜顶单格防雨帽 `dg:porcelain:S`（全机 dg = 1）。

## 三、主色饰面（设计 B 调色板）

- **主色：冷白 / 钛白（clean white，`porcelain` 饰面改色）**：`#eef2f4 / #d7dee2 / #b3bdc3`（贴图实际色阶受审计 MAXCH=238 约束：h `#e5ebee` / k `#d3dbe0` / m `#c3ccd1` / l `#dfe6ea`）—— y=0 垫板 `dz:porcelain`、单格防雨帽 `dg:porcelain:S`、电控逆变柜 `fk` 柜体、电堆核心 `fx` 顶板 / 端板、水气平衡歧管 `fw` 主体。
- **辅色：拉丝钛灰 / 不锈钢（`steel`）**：`#8d979f / #5f6a72 / #39424a` —— y=0 垫板 `dz:steel`、框架 / 支脚 / 排气柱 `kj`、管段 `rg`、阀门 `zf`、泵站 `bp`、仪表盘 `yb`、立式储罐 `lq`、母排 `mp`。
- **框架 / 暗部：深石墨（`graphite` / `dark`）**：`#1f252b / #39424a / #5d6872` —— 观察窗内芯、风扇护罩、绝缘垫、机座暗部。
- **玻璃 / 透明罩：蓝绿玻璃（`gblue`）**：`#8fe0dc / #4fb9b5 / #23676a` —— 电堆观察窗、液位计 / 液位管、视镜。
- **识别色**：氢 H₂ 青绿 `#34c7a8`、氧 O₂ 天蓝 `#3d9be9`、水 `#58b6e8`、电力 / 高压琥珀金 `#e6b450`（`copper` → 琥珀金：双极板集流、母排、集管、端子）；少量冰白 LED 细缝灯带 `#c9eeec`。
- 3 件新专属件每件每面 16×16 独立手绘、每面 ≤7 色、六面互不雷同（不复制 / 不旋转 / 不镜像）；通用件由本套件 `_shared/kit.py` 副本把 v5 色板整体重映射（porcelain → 冷白、steel → 拉丝钛灰、copper → 琥珀金、gblue → 蓝绿玻璃、lchem → 氢青绿、graphite/dark → 深石墨），其它套件 `_shared` 未动。

## 四、逐层说明

> x 0..6 西→东；z 0..3 北（后）→ 南（前 / 正面 z=3）；y 0..3 下→上。非空气 **55** 格 / 空气 **57** 格（包围盒 112 格；非空气占 **49.1% ≤ 55%**）；y=0 17 / y=1 17 / y=2 19 / y=3 2。

**y=0 轻薄底座 / 脚 + 端口（17 格 · 11 格留空）**

```
z=0  .             GAS_H2:N  dz:steel   dz:porcelain  dz:steel   GAS_O2:N  .
z=1  STRESS:W      dz:porcelain  .      .             .          .         .
z=2  dz:steel      .         kj:porcelain  .          .          .         dz:steel
z=3  FLUID_OUT:S   dz:porcelain  dz:steel  K:S        dz:porcelain  dz:steel  FE:S
```

- 后墙 z=0：`GAS_H2:N (1,0,0)` / `GAS_O2:N (5,0,0)` 双气口朝北，中间三格零散垫板 `dz:steel · dz:porcelain · dz:steel`（x0 / x6 角留空）。
- 前墙 z=3：水出口 `FLUID_OUT:S (0,0,3)`、中控台 `K:S (3,0,3)`、FE 出电口 `FE:S (6,0,3)`，垫板 `dz:steel/dz:porcelain` 交错。
- 西端 (0,0,1) `STRESS:W` 应力口朝西；垫板 (0,0,2) 托西侧储罐并连 STRESS ↔ FLUID_OUT、(6,0,2) 托东侧储罐并连 FE、(1,0,1) 托循环泵 bp、(2,0,2) `kj:porcelain` 支脚托电堆核心后左角。
- 6 个接口两两不相邻，最小曼哈顿距离 2；dz 共 10 格（仅在 y=0，零散垫板、无整片地台、无 2×2 同款）。

**y=1 工艺层（17 格）**

```
z=0  .             bp          rg        fw:S      rg        bp          .
z=1  .             bp          .         rg:E      .         .           .
z=2  lq            .           fx:S      fx:S      .         .           lq
z=3  fw:S          yb          fx:S      fx:S      mp        fk:S        .
```

- 后墙 z=0：两台进气压缩机 `bp`（(1,1,0)/(5,1,0)，坐在 GAS_H2 / GAS_O2 端口上方）夹 `rg · fw:S (3,1,0) · rg` 后脊（x0 / x6 角留空）。
- 西侧 (1,1,1) 循环泵 `bp`（在垫板上）；(3,1,1) `rg:E` 气管由后脊 fw 接入电堆核心北面；西 / 东立式储罐 `lq` 在 (0,1,2)/(6,1,2)（分别坐在垫板上，与电堆核心之间各留 1 格空气缝）。
- 中央 (2..3,1,2..3)：2×2 电堆核心 `fx:S` 底层；前立面 z=3 左起：前西角 `fw:S` (0,1,3，正对 FLUID_OUT) · `yb` 仪表 (1,1,3) · `fx:S` ×2（电堆玻璃观察窗下层）· `mp` 母排 (4,1,3) · `fk:S` 电控逆变柜 (5,1,3)（x6 留空）。

**y=2 露天设备上层（19 格 · 无地台、无屋面）**

```
z=0  .             yb          rg:E      yb        .         yb          .
z=1  .             yb          rg:E      zf:E      .         .           .
z=2  yb            rg          fx:S      fx:S      rg        zf          yb
z=3  yb            .           fx:S      fx:S      mp        fk:S        .
```

- 电堆核心第二层 `fx:S` ×4（(2..3,2,2..3)）；母排 `mp`（(4,2,3)）；电控逆变柜第二层 `fk:S`（(5,2,3)）。
- 管线：电堆北面 (2,2,0)/(2,2,1) `rg:E` 接入管 + (3,2,1) `zf:E` 阀门；电堆西侧 (1,2,2) / 东侧 (4,2,2) 各一段 `rg` 支管 + (5,2,2) `zf` 阀门。
- 仪表 `yb` ×7：储罐顶 (0,2,2)/(6,2,2)、后歧管顶 (3,2,0)、前歧管顶 (0,2,3)、循环泵顶 (1,2,1)、两台进气压缩机顶 (1,2,0)/(5,2,0)。
- 其余 9 格留空（(4,2,1)/(5,2,1) 等中庭可直接看到下方设备与管线）；本层无 dz、无 dg。

**y=3 小顶帽 / 排气柱（2 格 · 不封顶）**

```
z=0  . . . . . . .
z=1  . . . . . . .
z=2  . . . kj:porcelain . . .
z=3  . . . . . dg:porcelain:S .
```

- 电堆核心顶 (3,3,3) `kj:porcelain` 排气 / 通风短柱；电控逆变柜顶 (5,3,3) `dg:porcelain:S` 单格小防雨帽（全机 dg 仅此 1 格）。

**用件统计**：`dz:steel`×6、`dz:porcelain`×4（均仅在 y=0 垫板）、`kj:porcelain`×2、`bp`×3、`rg`×4、`rg:E`×3、`zf`×1、`zf:E`×1、`yb`×8、`fcp_core`×8、`fcp_ctrl`×2、`fcp_balance`×2、`lq`×2、`mp`×2、`dg:porcelain:S`×1，另中控台 ×1、端口 ×5 = **55 格**（占包围盒 112 的 **49.1%**，空气 57 = 50.9%）；模型盒子 **245**、接触边 **325**、几何分量 1（悬空 0）；同层单件占比最高 36.8%（y=2 yb 7/19；y=0 dz:steel 6/17 = 35.3%；y=1 fx 4/17 = 23.5%；y=3 仅 2 格）；无 2×2 同款平铺（通用件；电堆核心 fx 2×2 为专属件）；**y=2 / y=3 无 dz；全机 dg = 1 格**。

## 五、端口表（坐标 (x,y,z) · facing）—— 6 个角色不变，按 7×4×4 重排（与设计 A 紧凑版一致）

| 端口 | 角色 | 坐标 | facing | 方块 | 说明 |
|---|---|---|---|---|---|
| `CONTROLLER` | `CONTROLLER` | `(3,0,3)` | S 朝南 | `machine_console_fuel_cell_plant` | 正面居中基座 · 专用 GUI：H₂/O₂/水三罐 + FE 缓冲 + 功率/效率 + 应力 RPM + 状态灯 |
| `GAS_H2` | `GAS` | `(1,0,0)` | N 朝北 | `machine_gas_port` | 背墙西侧基座 · 氢气进（只收 `unit_operations:hydrogen`；H₂ 罐 32,000 mB，只进不出） |
| `GAS_O2` | `GAS` | `(5,0,0)` | N 朝北 | `machine_gas_port` | 背墙东侧基座 · 氧气进（只收 `unit_operations:oxygen`；O₂ 罐 16,000 mB，只进不出） |
| `FLUID_OUT` | `FLUID_OUT` | `(0,0,3)` | S 朝南 | `machine_fluid_port` | 正面西端基座 · 副产水出（只出 `minecraft:water`；水罐 32,000 mB；满则停堆） |
| `FE` | `FE` | `(6,0,3)` | S 朝南 | `machine_fe_port` | 正面东端基座 · 纯输出（`maxReceive=0`；`maxExtract=16,384 FE/t`；缓冲 128,000 FE） |
| `STRESS` | `STRESS` | `(0,0,1)` | W 朝西 | `machine_stress_port` | 西侧基座 · 应力输入 128 SU（循环泵 / 压缩机 / 冷却泵；转速 0 → 停堆） |

6 个接口两两不相邻（最小曼哈顿距离 2）。双 GAS 口均为既有 `machine_gas_port`：新 BE 按 `found.portCell()` 区分 H₂ / O₂ 罐。

## 六、专属件（3 件，紧凑版全新设计；旧 5 件弃用）

**旧件弃用（不再复用造型 / 盒表 / 命名，也不出现在用件表 / 卡片 / 图鉴）**：`fcp_stack`（旧 7 盒八角电堆塔）、`fcp_manifold`（旧 5 盒进气歧管）、`fcp_condenser`（旧 4 盒水回收冷凝器）、`fcp_inverter`（旧 4 盒逆变器柜）、`fcp_radiator`（旧 5 盒散热器）——对应方块 id `v5s_fcp_stack` / `v5s_fcp_manifold` / `v5s_fcp_condenser` / `v5s_fcp_inverter` / `v5s_fcp_radiator` 全部弃用。

| token | pid | 方块 id | 中文 / 英文 | 盒数 | 设计 B 说明 |
|---|---|---|---|---|---|
| `fx` | `fcp_core` | `v5s_fcp_core` | 氢氧电堆核心 / Compact PEM Stack Core | 6 | 深石墨底座 + 双极板叠片主体（满宽四向贴边）+ 内收 2px 玻璃观察窗颈 + 冷白顶板 + 左 H₂ 青绿 / 右 O₂ 天蓝快接凸台；正面玻璃观察窗内见琥珀双极板叠片 + 青绿膜电极通道 + 玻璃反光，窗顶冰白 LED 细缝；背面琥珀汇流排 + 双快接竖管；东侧圆形冷却风栅，西侧蓝绿玻璃液位计 + 琥珀竖母排；顶面双快接口 + 琥珀正极端子排；底面深石墨绝缘垫 + 琥珀排液塞 + 四角青绿定位点 |
| `fk` | `fcp_ctrl` | `v5s_fcp_ctrl` | 电控逆变柜 / Control Inverter Cabinet | 4 | 冷白柜体（x/z 内收 1px）+ 顶风罩 + 正面凸出显示门 + 东侧接线盒；正面深色显示屏（琥珀顶线 + 青绿三柱图）+ 状态灯（青绿 / 琥珀 / 冰白）+ 深色百叶 + 钛把手，背面琥珀双电缆端子 + 横向百叶 + 青绿铭牌条，东侧三根琥珀母排 + 青绿高压警示条，西侧门铰链 + 竖散热槽 + 青绿运行灯带 + 琥珀接地排，顶面圆形风栅 + 琥珀接线柱，底面双轨 + 进线孔 + 琥珀接地点 |
| `fw` | `fcp_balance` | `v5s_fcp_balance` | 水气平衡歧管 / Gas-Water Balance Manifold | 5 | 进气调压 + 水回收一体：冷白主管体（正面内收 1px）+ 顶部双调压腔（左 H₂ 青绿 / 右 O₂ 天蓝）+ 前凸双圆表门 + 底部排凝短管；正面双圆盘表（左青绿 / 右天蓝外环 + 深玻璃盘面 + 冰白指针）+ 底部冰白 LED 状态条，背面双快接法兰 + 琥珀均压管，东端深石墨圆端盖 + 钛同心环 + 青绿轴心 + 琥珀旁通竖管，西侧蓝绿玻璃液位管（上半亮玻璃 / 下半水）+ 琥珀排水弯头，顶面双调压腔圆帽 + 琥珀平衡桥，底面深石墨垫 + 琥珀排凝塞 + 青绿冷凝水珠位 |

## 七、运行规格与配平（「加强也动」新值；原子单元与往返效率不变）

- **BE**：`FuelCellPlantBlockEntity`（`MultiblockController` + `ContainerData` + `IHaveGoggleInformation`）；H₂ 罐 32,000 mB、O₂ 罐 16,000 mB、水罐 32,000 mB、FE 缓冲 128,000 FE（只出不进，`maxExtract=16,384`）；应力 128 SU。
- **电堆单元（原子，不变）**：1 单元 = 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE（8 FE/mB H₂ = 电解 12.8 FE/mB 的 62.5% 往返）。每刻 `u = min(1024, FE 余量//16, H₂//2, O₂, 水余量//2)`；u≥1 时原子扣气 / 产水 / 发电；u=0 停堆。
- **满功率**：u=1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t（= 2× 新火电 8,192 FE/t）；每 20 刻 40,960 H₂ + 20,480 O₂ → 327,680 FE + 40,960 水；每 100 刻 = 409.6 批电解水（电解投入 2,621,440 FE）。
- **缓冲时长**：FE 128,000 ÷ 16,384 = 7.8 刻；H₂ 32,000 ÷ 2,048 = 15.6 刻；O₂ 16,000 ÷ 1,024 = 15.6 刻；水 32,000 ÷ 2,048 = 15.6 刻。
- **状态**：未成型 / 缺氢 / 缺氧 / 水满 / FE 满 / 应力不足 / 运行中 / 满功率；停堆不扣气、不产水、不发电、不占应力。

| 来源 | 配方 / 机器 | 投入 | 产出 | 氢成本 | 结论 |
|---|---|---|---|---|---|
| 电解水 | `electrolysis_water` · 电解池（已实装） | 水 500 mB + 6,400 FE（100 刻 × 64 FE/t） | H₂ 500 + O₂ 250 | 12.8 FE / mB H₂ | 闭环：500 H₂ + 250 O₂ → 4,000 FE + 500 水；往返 62.5%，净 −2,400 FE/批，水闭环 |
| 氯碱 | `chlor_alkali` · 电解池（已实装） | NaCl 液 1000 mB + 6,400 FE | Cl₂ 500 + H₂ 500 + NaOH 1000 | 副产 ≈ 0 | 副产氢消纳：500 H₂ → 4,000 FE（另需 250 O₂）；满功率 2,048 mB H₂/t 需约 410 台氯碱池满速（待实测 / 高门槛） |
| 蒸汽重整 | `gas_reform_coal_gasify` + `boil_steam` · 蒸汽重整炉（已实装） | 1 煤 + 水 1000 mB + 6,840 FE | CO 1000 + H₂ 1000 | 6.84 FE/mB + 1 煤 | 1000 H₂ → 8,000 FE < 烧煤 64,000 FE：宜进化工，不作主力发电 |
| 大气收集 + 空分 | `gas_air_collect` · 大气收集机 / 深冷空分塔（已实装） | 空气 4000 mB + 2,400 FE · 160 刻 · 32 SU | O₂（空分档） | 空分能耗待核 | 仅在无电解氢时补 O₂ |

**净能量回报**：8 FE / mB H₂ ÷ 12.8 FE / mB H₂ = **62.5%**（电解闭环净 −2,400 FE/批，不变）。满功率 16,384 FE/t 需 H₂ 2,048 mB/t ≈ **409.6 台（约 410 台）电解池满速**（每台 5 mB/t）或 409.6 台氯碱池副产（待实测 / 高门槛）；单台 256 RPM 气泵管网约 128 mB/t → 需 ≥16 路并联气泵 / 高压储罐阵列（待实测）。占地功率密度 16,384 ÷ 55 = **297.89 FE/t/非空气格**（火电 21.45 → 13.9×；包围盒口径 146.29 vs 11.67 → 12.5×；旧 9×6×5 206 格口径为 79.53 / 60.68）。

## 八、与火力发电机组对比（火电 ×4 后）

| 对比项 | 火力发电机组 `thermal_power_unit`（已实装，×4） | 氢氧燃料电池发电机组 `fuel_cell_plant`（设计 B 紧凑开放撬装预览） |
|---|---|---|
| 研究 | thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s | fuel_cell_power · P3 r5 · gas · 12 卡 / 16,000 FE / 120 s（建议） |
| 尺寸 / 非空气 | 13×9×6 / 382 格 | 7×4×4 / 55 格（占包围盒 49.1% · 空气 57；旧 9×6×5 / 206 格） |
| 满功率 | 8,192 FE/t（封顶；煤 64,000 FE） | 16,384 FE/t（2×） |
| FE 缓冲 | 128,000 FE（满功率 15.6 刻） | 128,000 FE（满功率 7.8 刻） |
| 输入 | 物品燃料 + 液体燃料 + 水（起烧扣 ceil(b/8) mB） | H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率）；无需进水 |
| 副产 | 无（烟囱排烟） | 副产水 2,048 mB/t（可回电解闭环） |
| 其他条件 | 无应力 / 无气体口 | STRESS 128 SU + 双 GAS 口 + FLUID_OUT |
| 效率口径 | E = round(64,000 × (b/1600)^1.2)，S = 128，d = max(1, round(b/128)) | 8 FE / mB H₂（= 电解制氢 12.8 FE/mB 的 62.5%） |
| 占地功率密度 | 21.45 FE/t/非空气格（包围盒 11.67） | 297.89 FE/t/非空气格（包围盒 146.29） |
| 定位 | 前期到中期主力，吃料便宜 | P3 清洁高效 / 储能调峰 / 副产氢消纳 |

## 九、设计语言 A vs B（紧凑版对照）

| 维度 | 设计 A · 1970s 暖瓷工业风（紧凑版 7×4×4） | 设计 B · 紧凑开放撬装 · 现代氢能 · 洁净科技实验室（7×4×4） |
|---|---|---|
| 配色 | 暖瓷 `#e7dcbd/#ded3b5/#d3c8aa` + 钢灰 `#a3a89b` + 铜 `#cf8353` + 蓝青 `#3fa7a3` + 氢浅青 `#a9e6e8` / 氧蓝 `#7fb8e8` | 冷白/钛白 `#eef2f4/#d7dee2/#b3bdc3` + 拉丝钛灰 `#8d979f/#5f6a72/#39424a` + 深石墨 `#1f252b` + 蓝绿玻璃 `#8fe0dc/#4fb9b5/#23676a` + 琥珀金 `#e6b450` + 氢青绿 `#34c7a8` / 氧天蓝 `#3d9be9` / 水 `#58b6e8` + 冰白 LED `#c9eeec` |
| 电堆核心 | A 紧凑版电堆件（暖瓷 / 钢灰 / 铜） | `fcp_core` 新件（fx，6 盒）：深石墨底座 + 叠片主体 + 内收玻璃窗颈 + 冷白顶板 + 双快接凸台；2×2×2 露天核心（8 格） |
| 电控 / 逆变 | A 紧凑版控制 / 逆变件 | `fcp_ctrl` 新件（fk，4 盒）：冷白柜体 + 顶风罩 + 前凸显示门 + 东接盒；1×2 小控制柜（2 格） |
| 水气平衡 | A 紧凑版歧管 / 水回收件 | `fcp_balance` 新件（fw，5 盒）：进气调压 + 水回收一体；2 格（后脊进气 + 前西水回收） |
| 专属件 | A 紧凑版专属件（见 `预览/新一系-氢氧燃料电池-20261229/`） | 3 件 `v5s_fcp_core / fcp_ctrl / fcp_balance`（旧 5 件 `v5s_fcp_stack / manifold / condenser / inverter / radiator` 全部弃用） |
| 形态 / 屋面 | A 紧凑版（87 非空气） | 开放式钢架 / 露天设备撬装：非空气 55 / 112 = 49.1%（空气 57 = 50.9% 留白）；y=0 零散垫板 + kj 支脚；y=1–2 露天设备；y=3 仅 2 格（kj 排气短柱 + 1 格 dg 防雨帽），不封顶 |
| 观感 | 厚重、历史感、与火电 / 压滤同厂同代 | 清爽、细线条、实验室示范站 / 现代氢能示范站；开放撬装更透气 |
| 机器事实 | 7×4×4 · 6 端口 · 16,384 FE/t · 水闭环 · 128 SU | **完全相同**（仅外观 / 内部排布不同） |

## 十、特色发电线路 · 规划（四级互补梯队，「加强也动」新值）

1. **① 火力发电机组 `thermal_power_unit`**（已实装，P2 r3，8,192 FE/t，128,000 缓冲，13×9×6，12 件 `v5s_tpu_*`；煤 64,000 FE / 13 刻 / 4,923 FE/t）。
2. **② 氢氧燃料电池发电机组 `fuel_cell_plant`**（设计预览 · 尚未实装，P3 r5 建议，16,384 FE/t，128,000 缓冲，**7×4×4 紧凑开放撬装，55 非空气（占 49.1%），3 件 `v5s_fcp_*`（fcp_core / fcp_ctrl / fcp_balance，旧 5 件弃用）**；设计 A / 设计 B 两套视觉语言）。
3. **③ 太阳能光伏电站 `solar_pv_plant`**（规划 / 概念，P3 r6 建议，metal，16 卡 / 24,000 FE / 150 s；白天 8,192–16,384 FE/t、夜间 0；估算 15×5×11 ≈420 非空气；日内 ≈ 125,164,540 FE（≈1.25 亿）/日，均摊 ≈ 5,215 FE/t；约 4 件专属件估算）。
4. **④ 同位素温差电池机组 `rtg_power_cell`**（终局规划 / 概念，P4 r6 建议，metal，16 卡 / 24,000 FE / 150 s；恒定 32,768 FE/t；燃料棒 1 根 / 24 实时小时（不变）；估算 5×5×5 ≈86 非空气；≈381.0 FE/t/格；约 4 件专属件估算）。

- 研究树：61 → 64 节点（+3：fuel_cell_power 实、solar_power / rtg_power 规划）；分段/阶/成本全部不早于、不便宜于前置（研究建议与成本不变）。
- 能源流：电解水 / 氯碱 / 蒸汽重整 → H₂/O₂ 储气罐 → 燃料电池 → FE 母线 + 水（回电解）；9 档电池 T0–T8 与 CA 连接器 / CA 蓄能块做削峰填谷。
- 本页内嵌完整「特色发电线路 · 规划」章节（梯队卡 / 对比表 / 研究树 SVG / 能源流 SVG / 昼夜曲线 / 密度条 / 路线图）；独立页 `预览/特色发电线路-20261229/index.html` 与设计 A 套件同源。

## 十一、为什么这么设计（设计 B · 紧凑开放撬装）

1. **留白而不降配**：尺寸 9×6×5 → 7×4×4、非空气 206 → 55（占包围盒 49.1% ≤ 55%，空气 57 = 50.9%；功率密度 79.5 → 297.9 FE/t/格）；数值 / 端口角色 / 研究 / 规划全部不变。
2. **开放式钢架 / 露天设备撬装**：y=0 零散垫板 + 1 根 kj 支脚 + 端口 / 中控；y=1–2 电堆核心、歧管、电控柜、储罐、泵、管线、阀门、仪表之间留空气缝；y=3 只留 2 格（排气短柱 + 防雨帽），不封顶、不砌墙。
3. **dg ≤ 2（实际 1 格）**：全机仅电控柜顶 (5,3,3) 一格 `dg:porcelain:S` 小防雨帽；不再用折板顶铺屋面 / 铺坡 / 当墙。
4. **dz 只在 y=0**：10 格零散垫板（dz:steel 6 + dz:porcelain 4）+ 端口 / 中控，无整片地台；y=2 / y=3 无任何 dz。
5. **新 3 件专属件（旧 5 件弃用）**：`fcp_core` 6 盒紧凑电堆芯（2×2×2，8 格）；`fcp_ctrl` 4 盒小控制柜（1×2，2 格）；`fcp_balance` 5 盒进气调压 + 水回收一体歧管（2 格）。
6. **去重复与留白断言**：同层单件占比 ≤ 36.8%，无通用件 2×2 同款平铺（仅 fx 核心 2×2 专属件）；非空气占比 49.1% ≤ 55%、dg = 1 ≤ 2、y≥2 无 dz / 无整片同类；几何分量 1、悬空 0。

## 十二、实装落点与验证清单

- 文件 / 数据 / 研究门禁 / 验证清单与设计 A 紧凑版一致（见 `预览/新一系-氢氧燃料电池-20261229/_plan.md` 与本页 `_plan.md`）：`FuelCellPlantSpec` / `FuelCellPlantConsoleBlock` / `FuelCellPlantBlockEntity` / `FuelCellPlantMenu` + `Screen`、3 件 `v5s_fcp_*`（fcp_core / fcp_ctrl / fcp_balance）、`fuel_cell_power`（gas · P3 · r5 · 12 卡 / 16,000 FE / 120 s）。
- **新数值（「加强也动」，不变）**：BE 内部 H₂ 32,000 / O₂ 16,000 / 水 32,000 mB / FE 128,000 FE；FE 端口 `maxExtract=16,384`、`maxReceive=0`；应力 128 SU；`u = min(1024, FE//16, H₂//2, O₂, 水//2)`；原子单元 2 H₂ + 1 O₂ → 2 水 + 16 FE。火电同期 ×4（`ThermalPowerBalance` MAX_POWER 8,192 / ENERGY_CAPACITY 128,000 / BASE_FE 64,000）。
- 若拍板采用设计 B 紧凑开放撬装：专属件贴图用本套件 `_work/fuel_cell_plant/parts.py`（6/4/5 盒盒表与 `V5Shapes` 需按新 3 件更新：`fcp_core` 6 盒、`fcp_ctrl` 4 盒、`fcp_balance` 5 盒；旧 5 件 `v5s_fcp_stack / manifold / condenser / inverter / radiator` 不实装），v5k 通用件贴图按本套件 `_shared/kit.py` 的 `DESIGN_B_PAL` 映射重新生成（冷白 / 拉丝钛灰 / 深石墨 / 蓝绿玻璃 / 琥珀金 / 氢青绿）；若采用设计 A 紧凑版则用暖瓷版。
- 验证：7×4×4 成型；6 端口朝向与反查（双 GAS 口区分；新坐标 CONTROLLER (3,0,3) · GAS_H2 (1,0,0) · GAS_O2 (5,0,0) · FLUID_OUT (0,0,3) · FE (6,0,3) · STRESS (0,0,1)）；H₂/O₂ 只收对应纯气；u = min(...) 逐刻配平（2,048 H₂ + 1,024 O₂ → 2,048 水 + 16,384 FE / 刻）；缺氢 / 缺氧 / 水满 / FE 满 / 应力不足停堆与恢复；FE 只出不进；水回电解闭环；满功率 2,048 mB/t H₂ 的气管吞吐（≥16 路并联气泵 / 储罐直连，待实测 / 高门槛）；16,384 FE/t 对接 CA 大连接器（5,000 FE/t/面，需 4 面）；蓝图放置；JEI；手册。
"""


def build_plan(machine, report, SP):
    st = report["stats"]
    pid_cnt = st["pid_cnt"]
    P = []
    tc = token_counts(machine.get("layout", ""))
    n_used_kit = sum(1 for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0)
    P.append("# 新一系 · 氢氧燃料电池发电机组 fuel_cell_plant · 设计 B · 紧凑开放式撬装（7×4×4 · 55/112 = 49.1% 非空气）层图与设计说明（%s）\n" % DATE)
    P.append("> 1 台（氢氧燃料电池发电机组 / Hydrogen-Oxygen Fuel Cell Plant · 设计 B「现代氢能 · 洁净科技实验室」· H₂ + O₂ → 水 + 电 · 比火力发电机组更高一级的清洁电站）· 沿用新一系 v5 通用件（19 件，本机用到 %d 件，经本套件 `_shared/kit.py` 副本调色板整体改色：冷白/拉丝钛灰/深石墨/蓝绿玻璃/琥珀金）+ 3 件新专属特殊件 `v5s_fcp_*`（fcp_core / fcp_ctrl / fcp_balance；旧 5 件 v5s_fcp_stack / manifold / condenser / inverter / radiator 全部弃用、不复用盒表 / 命名）· **只设计 + 预览（设计预览 · 尚未实装）**\n" % n_used_kit)
    P.append("> 预览：`预览/新一系-氢氧燃料电池-设计B-20261229/index.html` · 设计 A 对照页：`预览/新一系-氢氧燃料电池-20261229/index.html` · 独立规划页（只读引用，本套件不写）：`预览/特色发电线路-20261229/index.html` · 生成器：`预览/新一系-氢氧燃料电池-设计B-20261229/gen_index.py`（幂等；只写本目录）\n")
    P.append("> 机器事实与设计 A 紧凑版完全一致：同 id `fuel_cell_plant` / 同 7×4×4 / 同 6 端口坐标朝向 / 同运行数值；差异只在设计语言（配色 / 专属件造型 / 内部排布）。紧凑版把旧 9×6×5（非空气 206 / 盒子 681 / 5 件专属件）收成 7×4×4 开放撬装（非空气 55 / 112 = 49.1%、空气 57 = 50.9%、盒子 245、接触边 325 / 3 件新专属件；dg 仅 1 格、y≥2 无 dz）。\n")
    P.append("> 数据来源：`src/main/resources/data/unit_operations/recipe/`（electrolysis_water / chlor_alkali / gas_reform_* / gas_air_collect）、`ThermalPowerBalance.java`、`ThermalPowerSpec.java`、`MachineSpec.java`、`预览/储能电池-20261229/设计.md`。\n")
    P.append("\n## 新一系 v5 通用件（%d 件）\n" % len(kit.PARTS))
    P.append("| token | 名称 | 朝向 | 饰面 | 连纹 | 盒子 | 用途 |\n|---|---|---|---|---|---|---|")
    for p in kit.PARTS:
        conn = "、".join("%s(%s)" % (k[0].upper(), v) for k, v in p["conn"].items()) or "—"
        boxes = " ".join("(%d,%d,%d)-(%d,%d,%d)" % b for b in p["boxes"])
        P.append("| `%s` | %s / %s | %s | %s | %s | %d 盒: %s | %s |" % (
            p["token"], p["zh"], p["en"], p["facing"],
            ("5 种，默认 %s" % p["base_fin"]) if p["fins"] else p["base_fin"], conn,
            len(p["boxes"]), boxes, p["desc"]))
    P.append("")
    P.append("\n---\n\n## %s\n" % MID)
    P.append("- 中文名：%s · 英文：%s · 族：设计 B 紧凑版现代洁净科技风（v5 通用件副本调色板改色 + 3 件新专属件重画；旧 5 件弃用）· 阶段：P3（建议 `MACHINE_STAGE['fuel_cell_plant'] = 'P3'` · 研究节点 `fuel_cell_power` · gas · P3 r5）\n"
             % (machine.get("zh"), machine.get("en")))
    P.append("- 尺寸：%d×%d×%d（宽×高×深；x0..%d / y0..%d / z0..%d，正面朝南 z=%d）· 非空气 %d 格（空气 %d）· 模型盒子 %d · 接触边 %d · 几何分量 %d（悬空 %d）\n"
             % (SIZE[0], SIZE[1], SIZE[2], SIZE[0] - 1, SIZE[1] - 1, SIZE[2] - 1, SIZE[2] - 1, st["n_solid"], st["total"] - st["n_solid"], st["n_boxes"], st["n_edges"], st["n_geo_components"], st.get("n_geo_floating", 0)))
    P.append("- 状态：**设计预览 · 尚未实装**（按用户要求先出 HTML 预览，机器未写入 src / 未构建 / 未部署 / 未 commit）\n")
    P.append("- 端口（6，含 2 个 GAS 口；两两不相邻，最小曼哈顿距离 2；角色不变、按 7×4×4 重排）：\n")
    for k in PORT_ORDER:
        pm = PORT_META[k]
        P.append("  - `%s` (%d,%d,%d) 朝%s（%s）· `%s` —— %s\n"
                 % (k, pm["pos"][0], pm["pos"][1], pm["pos"][2], {"N": "北", "E": "东", "S": "南", "W": "西"}[pm["face"]], pm["face"], pm["block"], pm["zh"]))
    P.append("- 专属特殊件（3 件新做，全部 `facing=\"4\"` / 布局 `:S`；旧 5 件 `fcp_stack` / `fcp_manifold` / `fcp_condenser` / `fcp_inverter` / `fcp_radiator` 全部弃用，不复用造型 / 盒表 / 命名、不出现在用件表 / 卡片 / 图鉴）：\n")
    for x in SP:
        P.append("  - `%s` %s（token `%s`，%d 盒，方块 `%s`，布局用量 %d 格）：%s\n"
                 % (x["pid"], x.get("zh", ""), x["token"], len(x["boxes"]), SPECIAL_BLOCK[x["pid"]], pid_cnt.get(x["pid"], 0), x.get("desc", "")))
    sp_zh = {p["token"]: p.get("zh", p["token"]) for p in SP}

    def _disp(tok):
        base = tok.split(":")[0]
        if base in kit.TOK2PID:
            return tok_zh(pretty_tok(tok))
        return sp_zh.get(base, base)

    P.append("- 用件（按「基础件 + 饰面」计格）：%s，另中控台 ×1、端口 ×5 = %d 格\n" % ("、".join(
        "%s×%d" % (_disp(t), n) for t, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0]))
        if t.split(":")[0] in kit.TOK2PID or t.split(":")[0] in sp_zh), st["n_solid"]))
    P.append("- 运行（设计值，待拍板）：满功率 16,384 FE/t（u=1,024 单元/t × 16 FE，= 2× 新火电 8,192）；H₂ 2,048 + O₂ 1,024 mB/t → 水 2,048 mB/t；FE 缓冲 128,000；H₂ 罐 32,000 / O₂ 罐 16,000 / 水罐 32,000 mB；应力 128 SU；8 态。\n")
    P.append("\n### 层图\n\n```\n%s\n```\n" % machine.get("layout", ""))
    P.append("\n### 层图说明\n\n")
    for y in range(SIZE[1]):
        title, desc = LAYER_INFO[y]
        d = re.sub(r"<[^>]+>", "", desc)
        P.append("- **%s**：%s\n" % (title, d))
    P.append("\n### 端口表\n\n")
    P.append("| 端口 | 角色 | 坐标 (x,y,z) | facing | 方块 | 作用 / 说明 |\n|---|---|---|---|---|---|")
    for k in PORT_ORDER:
        pm = PORT_META[k]
        P.append("| `%s` | `%s` | `(%d,%d,%d)` | %s %s | `%s` | %s |"
                 % (k, pm["role"], pm["pos"][0], pm["pos"][1], pm["pos"][2], pm["face"], pm["face_zh"], pm["block"], pm["desc"].replace("|", "\\|")))
    P.append("\n双 GAS 口均为既有 `machine_gas_port`（`MachineRole.GAS` 可多格）；新 BE 需按 `found.portCell()` 区分 H₂ / O₂ 罐。FE 为 `machine_fe_port` 纯输出（`maxReceive=0`、`maxExtract=16,384`）。\n")
    P.append("\n### 运行规格与配平（设计值，待拍板）\n\n")
    P.append("| 口径 | H₂ | O₂ | 水 | FE | 说明 |\n|---|---|---|---|---|---|")
    P.append("| 1 电堆单元 | 2 mB | 1 mB | 2 mB | 16 FE | 2 H₂ + O₂ → 2 H₂O + 电 |")
    P.append("| 满功率 1 刻（u=1,024） | 2,048 mB | 1,024 mB | 2,048 mB | 16,384 FE | 2× 火电 8,192 FE/t |")
    P.append("| 满功率 20 刻 | 40,960 mB | 20,480 mB | 40,960 mB | 327,680 FE | 每秒 |")
    P.append("| 1 批电解水的氢氧（250 单元） | 500 mB | 250 mB | 500 mB | 4,000 FE | 电解投入 6,400 FE → 往返 62.5%，净 −2,400 FE，水闭环 |")
    P.append("\n- 电解水（`electrolysis_water.json`）：水 500 mB + 6,400 FE（100 刻 × 64 FE/t）→ H₂ 500 + O₂ 250 → 12.8 FE / mB H₂。")
    P.append("- 燃料电池：8 FE / mB H₂（= 12.8 的 62.5%）→ **不永动**；水 1 mB / mB H₂，满功率 2,048 mB/t，与电解耗水 1:1 闭环。")
    P.append("- 满功率 H₂ 2,048 mB/t ≈ 409.6 台（约 410 台）电解池满速（5 mB/t/台）或氯碱池副产；单台 256 RPM 气泵 ≈ 128 mB/t → 需 ≥16 路并联气泵 / 高压储罐（待实测 / 高门槛）。")
    P.append("- 副产氢（氯碱）路线最划算：H₂ 机会成本 ≈ 0，500 H₂ → 4,000 FE + 500 水；蒸汽重整 1000 H₂ → 8,000 FE < 烧煤 64,000 FE，宜进化工。")
    P.append("\n### 与火力发电机组对比\n\n")
    P.append("| 项 | 火力发电机组 thermal_power_unit（已实装） | 氢氧燃料电池发电机组 fuel_cell_plant（设计预览） |\n|---|---|---|")
    P.append("| 研究 | thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s | fuel_cell_power · P3 r5 · gas · 12 卡 / 16,000 FE / 120 s（建议） |")
    P.append("| 尺寸 / 非空气 | 13×9×6 / 382 | 7×4×4 / 55（开放撬装，占 49.1%；旧 9×6×5 / 206） |")
    P.append("| 满功率 / 缓冲 | 8,192 FE/t / 128,000 FE | 16,384 FE/t / 128,000 FE（满功率 7.8 刻） |")
    P.append("| 输入 | 物品燃料 + 液体燃料 + 水 | H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率） |")
    P.append("| 副产 | 无（排烟） | 副产水 2,048 mB/t（可回电解闭环） |")
    P.append("| 其他条件 | 无应力 / 无气体口 | 应力 128 SU + 双 GAS 口 + FLUID_OUT |")
    P.append("| 效率口径 | E = round(64,000 × (b/1600)^1.2)，S=128，d = max(1, round(b/128)) | 8 FE / mB H₂（电解 12.8 → 62.5%） |")
    P.append("| 占地功率密度 | 21.45 FE/t/非空气格（包围盒 11.67） | 297.89 FE/t/非空气格（包围盒 146.29；非空气 55/112 = 49.1%） |")
    P.append("\n### 特色发电线路 · 规划（四级互补梯队）\n\n")
    for t in LINEUP:
        P.append("- **%s %s** `%s` · %s · %s · %s · %s · %s · 缓冲 %s · 输入：%s · 产物：%s · 专属件 %s · %s\n"
                 % (t["tier"], t["name"], t["id"], t["status"], t["stage"], t["branch"], t["cost"], t["size"], t["buffer"], t["fuel"], t["product"], t["specials"], t["density"]))
    P.append("- 规划页：`预览/特色发电线路-20261229/index.html`；研究分支、能源流向 / 削峰填谷、昼夜曲线、占地密度、配平数值表、路线图见页面。")
    P.append("- 光伏估算：P(t) = 16,384·sin(πt/12000)（t∈[0,12000]），夜间 0；日均 ≈ %s FE/日，均摊 ≈ %.0f FE/t；15×5×11（≈420 非空气 / 825）。" % (fmt(round(SOLAR["daily_fe"])), SOLAR["avg_fe"]))
    P.append("- RTG 估算：恒定 32,768 FE/t；燃料棒 1 根 / 24 实时小时；5×5×5（≈86 非空气 / 125）；免管网 / 免应力。")
    P.append("- 研究树 61 → 64（+3：fuel_cell_power 实、solar_power P3 r6 / rtg_power P4 r6 规划，均为建议）。")
    P.append("- 设计语言 A vs B 对照（配色 swatch / 同机位 3D / 专属件造型材质 / 适用场景）见 index.html 的「设计语言 A vs B 对照」章节与 design.md 第九节。\n")
    P.append("\n### 研究节点与门禁（建议）\n\n")
    P.append("- `fuel_cell_power`（氢氧燃料电池 · gas · **P3 r5** · 12 卡 / 16,000 FE / 120 s · 样件 `unit_operations:graphite_electrode`）")
    P.append("- 前置：`thermal_power`（P2 r3）、`steam_reformer`（P1 r2）、`cryo_air_tower`（P1 r2）、`electrolysis`（P0 r1）")
    P.append("- 解锁：**氢氧燃料电池发电机组中控台 + 3 件 `v5s_fcp_*` 专属件（fcp_core / fcp_ctrl / fcp_balance；旧 5 件弃用）+ fuel_cell_plant 机器登记 + 蓝图 / 手册条目**")
    P.append("- 规划子节点：`solar_power`（P3 r6 · metal · 16 卡/24,000 FE/150 s；前置 fuel_cell_power · crystal_puller · tier_10um · polisher）、`rtg_power`（P4 r6 · metal · 16 卡/24,000 FE/150 s；前置 fuel_cell_power · vacuum_arc_furnace · tier_3um · zone_refiner）")
    P.append("- `MACHINE_STAGE['fuel_cell_plant'] = 'P3'`；树总量 61 → 62（只加本机）/ 64（含规划节点）。\n")
    P.append("\n### 设计说明（design.md）\n\n%s\n" % DESIGN_MD)
    P.append("\n### 核对与扩展记录\n\n")
    P.append("- 端口 6 项、坐标、朝向与 machine.json / summary.json `stats.roles` 逐项一致；两格 GAS 在 layout 中为 `GAS_H2:N` / `GAS_O2:N`（本套件 `_shared/render.py` 的预览扩展：两 token 都映射 `GAS` 角色，期望格数 = roles 列表里该角色出现次数）。\n")
    P.append("- 数值来源：`electrolysis_water.json`（500 水 → 500 H₂ + 250 O₂，100 刻 × 64 FE/t = 6,400 FE）、`chlor_alkali.json`（500 Cl₂ + 500 H₂ + 1000 NaOH，6,400 FE）、`gas_reform_coal_gasify.json` / `gas_reform_boil_steam.json`、`gas_air_collect.json`、`ThermalPowerBalance.java`（MAX_POWER 8,192 / ENERGY_CAPACITY 128,000 / S=128 / E=64000×(b/1600)^1.2（“加强也动” ×4））、`ThermalPowerSpec.java`（13×9×6 / 382 非空气）、`MachineSpec.java`（已实现端口唯一、GAS 可多格）、`预览/储能电池-20261229/设计.md`（T0–T8、CA 连接器 1,000 / 5,000 FE/t）。\n")
    P.append("- 紧凑开放撬装（7×4×4）：旧 9×6×5 的 5 件专属件 `fcp_stack` / `fcp_manifold` / `fcp_condenser` / `fcp_inverter` / `fcp_radiator`（`v5s_fcp_stack` / `v5s_fcp_manifold` / `v5s_fcp_condenser` / `v5s_fcp_inverter` / `v5s_fcp_radiator`）全部弃用；新做 `fcp_core`（token `fx`，6 盒）/ `fcp_ctrl`（token `fk`，4 盒）/ `fcp_balance`（token `fw`，5 盒）；`_work/fuel_cell_plant/parts.py` 为唯一真相源。\n")
    P.append("- 三次修订（离线留白）：非空气 55 / 112 = 49.1% ≤ 55%（空气 57 = 50.9%）；dz 只在 y=0（10 格零散垫板）、y≥2 无 dz；全机 dg 仅 1 格（(5,3,3) 电控柜顶小防雨帽）；y=3 另 1 格 kj 排气短柱，不封顶；y=1–2 为露天设备层。\n")
    P.append("- 本套件未改动 `工具/v5_textures.py`：新套件目录不在其 `SPECIAL_BASES` 列表内，不会被正式生成器扫描；拍板实装时再加入。\n")
    open(os.path.join(HERE, "_plan.md"), "w", encoding="utf-8", newline="\n").write("\n".join(P))


# ═══════════════════════════════════════════════════════════════════════════
# 校验
# ═══════════════════════════════════════════════════════════════════════════
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class BalanceParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            return
        self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append("多余的结束标签 </%s> @%s" % (tag, self.getpos()))
            return
        top, pos = self.stack[-1]
        if top != tag:
            self.errors.append("标签不匹配：<%s>(%s) vs </%s> @%s" % (top, pos, tag, self.getpos()))
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    break
            return
        self.stack.pop()


def validate_html(text):
    errs = []
    p = BalanceParser()
    p.feed(text)
    p.close()
    errs += p.errors
    if p.stack:
        errs.append("未闭合标签：%s" % ", ".join("<%s>@%s" % (t, pos) for t, pos in p.stack[:10]))
    import xml.etree.ElementTree as ET
    svgs = re.findall(r"<svg\b.*?</svg>", text, flags=re.S)
    for i, s in enumerate(svgs):
        try:
            ET.fromstring(s)
        except Exception as e:  # noqa: BLE001
            errs.append("SVG #%d XML 解析失败：%s" % (i + 1, e))
    ext = [m.group(0) for m in re.finditer(r"(?:src|href)\s*=\s*['\"](?:https?:)?//[^'\"]+['\"]", text)]
    if ext:
        errs.append("发现外链：%s" % ext[:3])
    if re.search(r"<link\b", text):
        errs.append("发现外链 <link> 标签")
    if re.search(r"<script\b[^>]*\bsrc\s*=", text):
        errs.append("发现外链 <script src>")
    return errs, len(svgs)



# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    machine = json.load(open(os.path.join(WORK, "machine.json"), encoding="utf-8"))
    if machine.get("id") != MID:
        raise SystemExit("machine.json id != %s" % MID)
    if tuple(machine.get("size") or ()) and tuple(machine["size"]) != SIZE:
        raise SystemExit("machine.json size != %r" % (SIZE,))
    SP = RD.load_special(MID)
    serrs = RD.validate_special(SP)
    errs, cells, report = RD.validate(machine, SP)
    errs = serrs + errs
    if errs:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(errs))
    st = report["stats"]
    # 规格断言：端口坐标 / 朝向 / 数量
    for k in PORT_ORDER:
        role = ROLE_OF[k]
        got = [tuple(p) for p in st["roles"].get(role, [])]
        if role == "GAS":
            exp = sorted(PORT_POS[x] for x in ("GAS_H2", "GAS_O2"))
            if sorted(got) != exp:
                raise SystemExit("GAS 口坐标 %r != 规格 %r" % (got, exp))
        else:
            if got != [PORT_POS[k]]:
                raise SystemExit("端口 %s 坐标 %r != 规格 %r" % (k, got, [PORT_POS[k]]))
        if role != "GAS":
            f = cells[PORT_POS[k]].get("facing_str", "").upper()[:1]
            if f != PORT_META[k]["face"]:
                raise SystemExit("端口 %s 朝向 %s != 规格 %s" % (k, f, PORT_META[k]["face"]))
    for k in ("GAS_H2", "GAS_O2"):
        f = cells[PORT_POS[k]].get("facing_str", "").upper()[:1]
        if f != PORT_META[k]["face"]:
            raise SystemExit("端口 %s 朝向 %s != 规格 %s" % (k, f, PORT_META[k]["face"]))
    pos = list(PORT_POS.values())
    mind = min(abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) for i, a in enumerate(pos) for b in pos[i + 1:])
    if mind < 2:
        raise SystemExit("端口最小曼哈顿距离 %d < 2" % mind)
    if tuple(st["size"]) != SIZE:
        raise SystemExit("尺寸 %r != %r" % (st["size"], SIZE))
    if st["n_solid"] != N_SOLID or st["total"] != N_TOTAL:
        raise SystemExit("非空气 %r / 总 %r != %r/%r" % (st["n_solid"], st["total"], N_SOLID, N_TOTAL))
    if st.get("n_geo_floating", 0) != 0 or st["n_geo_components"] != 1:
        raise SystemExit("几何分量 %r / 悬空 %r != 1/0" % (st["n_geo_components"], st.get("n_geo_floating")))
    if sorted(p["pid"] for p in SP) != sorted(SPECIAL_BLOCK):
        raise SystemExit("专属件集合不符：%r" % [p["pid"] for p in SP])
    # 布局去重复断言：同层单件占比 ≤ 0.45；任意 kit 非特殊件 2×2 同款 ≤ 0（基座 / 屋面不许 2×2 同款平铺）
    layers = RD.parse_grid(machine["layout"])
    SP_TOKENS = {p["token"] for p in SP}
    # 开放撬装 / 留白 / dg / 上层断言（2026-12-29 三次修订）
    if st["n_solid"] / float(st["total"]) > 0.55:
        raise SystemExit("非空气占比 %.1f%% > 55%%（非空气 %d / 包围盒 %d）" % (100.0 * st["n_solid"] / st["total"], st["n_solid"], st["total"]))
    if not (50 <= st["n_solid"] <= 70):
        raise SystemExit("非空气格 %d 不在 50..70" % st["n_solid"])
    dg_cells = []
    for y in range(SIZE[1]):
        for z in range(SIZE[2]):
            for x in range(SIZE[0]):
                tok = layers[y][z][x]
                base = tok.split(":")[0]
                if base == "dg":
                    dg_cells.append((x, y, z))
                if y >= 2 and base == "dz":
                    raise SystemExit("y=%d 出现地台件 dz：%r @(%d,%d,%d)" % (y, tok, x, y, z))
    if len(dg_cells) > 2:
        raise SystemExit("dg 用量 %d > 2：%r" % (len(dg_cells), dg_cells))
    for y in range(2, SIZE[1]):
        raw = collections.Counter()
        for z in range(SIZE[2]):
            for x in range(SIZE[0]):
                t = layers[y][z][x]
                if t != ".":
                    raw[t] += 1
        n_layer = sum(raw.values())
        if n_layer >= 6 and raw.most_common(1)[0][1] / float(n_layer) > 0.45:
            raise SystemExit("y=%d 上层出现整片同类：%s" % (y, raw.most_common(1)[0]))
        for z in range(SIZE[2] - 1):
            for x in range(SIZE[0] - 1):
                q = [layers[y][z][x], layers[y][z][x + 1], layers[y][z + 1][x], layers[y][z + 1][x + 1]]
                if q[0] == q[1] == q[2] == q[3] and q[0] != "." and q[0].split(":")[0] != "fx":
                    raise SystemExit("y=%d 上层出现 2×2 整片：%s @(%d,%d)" % (y, q[0], x, z))
    L = 0
    for y in range(SIZE[1]):
        cnt = collections.Counter()
        for z in range(SIZE[2]):
            for x in range(SIZE[0]):
                tok = layers[y][z][x]
                if tok == ".":
                    continue
                key = tok if tok.split(":")[0] in ("dz", "dg", "kj", "jl") else tok.split(":")[0]
                cnt[key] += 1
        n_cells = sum(cnt.values())
        if n_cells >= 10 and cnt.most_common(1)[0][1] / n_cells > 0.45:
            raise SystemExit("y=%d 同层单件占比过高：%s" % (y, cnt.most_common(1)[0]))
        for z in range(SIZE[2] - 1):
            for x in range(SIZE[0] - 1):
                q = [layers[y][z][x], layers[y][z][x + 1], layers[y][z + 1][x], layers[y][z + 1][x + 1]]
                if q[0] == q[1] == q[2] == q[3] and q[0] != "." and q[0].split(":")[0] not in SP_TOKENS:
                    raise SystemExit("y=%d 出现 2×2 同款平铺：%s @(%d,%d)" % (y, q[0], x, z))
    # 配平自检（整数口径）
    assert SPEC["max_units"] * SPEC["unit_fe"] == SPEC["max_fe"] == 16384
    assert SPEC["max_units"] * SPEC["h2_per_unit"] == SPEC["max_h2"] == 2048
    assert SPEC["max_units"] * SPEC["o2_per_unit"] == SPEC["max_o2"] == 1024
    assert SPEC["max_units"] * SPEC["water_per_unit"] == SPEC["max_water"] == 2048
    assert SPEC["max_fe"] == 2 * THERMAL["max_power"] == 2 * 8192
    assert SPEC["cap_fe"] == THERMAL["buffer"] == 128000 and SPEC["stress_su"] == 128
    assert abs(SOLAR["daily_fe"] - 16384 * 12000 * 2 / math.pi) < 1
    assert SPEC["batch_units"] * SPEC["unit_fe"] == SPEC["batch_fe"] == 4000
    assert abs(SPEC["fe_per_h2_electro"] - 12.8) < 1e-9 and abs(SPEC["roundtrip"] - 0.625) < 1e-9
    assert THERMAL["coal"]["e"] == 64000 and THERMAL["coal"]["p"] == 4923
    assert abs(THERMAL["coal_block"]["e"] - round(64000 * (16000 / 1600) ** 1.2)) < 2
    assert abs(THERMAL["lava"]["e"] - round(64000 * (20000 / 1600) ** 1.2)) < 2

    # 渲染
    views = render_views(cells, SP)
    specials = render_special(SP)
    # 写 summary.json（供核对）
    summary = dict(id=MID, zh=machine.get("zh"), en=machine.get("en"), size=list(SIZE),
                   stats={k: st[k] for k in ("size", "total", "n_solid", "n_boxes", "n_edges", "n_geo_components", "n_geo_floating", "roles", "pid_cnt")},
                   special_parts=[dict(pid=p["pid"], token=p["token"], zh=p.get("zh"), en=p.get("en"), boxes=[list(b) for b in p["boxes"]], desc=p.get("desc")) for p in SP])
    open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(summary, ensure_ascii=False, indent=1))
    # design.md
    open(os.path.join(WORK, "design.md"), "w", encoding="utf-8", newline="\n").write(DESIGN_MD)
    # HTML
    html_text = build_html(machine, SP, views, specials, report)
    herrs, nsvg = validate_html(html_text)
    if herrs:
        raise SystemExit("HTML 校验失败：\n  - " + "\n  - ".join(herrs))
    out_html = os.path.join(HERE, "index.html")
    open(out_html, "w", encoding="utf-8", newline="\n").write(html_text)
    # _plan.md
    build_plan(machine, report, SP)
    nimg = html_text.count("<img ")
    nb64 = html_text.count("data:image/")
    print("OK -> %s  (%d bytes, %d imgs / %d data-URI, %d svg, 校验 0 错)" % (out_html, len(html_text.encode("utf-8")), nimg, nb64, nsvg))
    print("OK -> %s  (%d bytes)" % (os.path.join(HERE, "_plan.md"), os.path.getsize(os.path.join(HERE, "_plan.md"))))
    print("OK -> %s" % os.path.join(WORK, "design.md"))
    print("（设计 B 只写本目录；设计 A 页与 特色发电线路 独立页不写）")
    print("统计: %d×%d×%d 非空气 %d 盒 %d 边 %d 几何分量 %d 悬空 %d 最小端口距离 %d" % (
        st["size"][0], st["size"][1], st["size"][2], st["n_solid"], st["n_boxes"], st["n_edges"],
        st["n_geo_components"], st.get("n_geo_floating", 0), mind))


if __name__ == "__main__":
    main()
