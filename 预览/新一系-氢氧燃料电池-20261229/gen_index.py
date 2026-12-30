#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/新一系-氢氧燃料电池-20261229/gen_index.py
    —— 氢氧燃料电池发电机组 fuel_cell_plant（从 0 重制 · 满铺平面底座 + 开放设备 7×3×4）
       单文件 HTML 预览 + _plan.md + design.md + summary.json + 渲染图生成器

跑法（工程根目录）：
    python 预览/新一系-氢氧燃料电池-20261229/gen_index.py

产物（幂等；重复运行字节一致）：
    预览/新一系-氢氧燃料电池-20261229/index.html              单文件、0 外链、离线可开（设计预览 · 尚未实装）
    预览/新一系-氢氧燃料电池-20261229/_plan.md                层图 / 端口 / 配平 / 研究 / 验证清单
    预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/design.md
    预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/out/summary.json
    预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/out/fuel_cell_plant_{main,back,front,east,west,north,top,nw}.png
    预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/out/parts/<pid>_3d.png / <pid>_faces.png

只读 src / 工具 / 其它预览；不跑 gradle / 部署 / commit。
数值来源：src/main/resources/data/unit_operations/recipe/{electrolysis_water,chlor_alkali,gas_reform_*,gas_air_collect}.json、
         src/main/java/com/rog/unit_operations/block/ThermalPowerBalance.java、
         src/main/java/com/rog/unit_operations/multiblock/{ThermalPowerSpec,MachineSpec}.java、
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

DATE = "2026-12-29"
TITLE = "工法 · 新一系 · 氢氧燃料电池发电机组（从 0 重制 · 统一暖瓷满铺底座 + 开放设备） fuel_cell_plant"
SIZE = (7, 3, 4)  # x0..6 / y0..2 / z0..3，正面朝南 z=3
N_SOLID = 46
N_TOTAL = 84

# ═══════════════════════════════════════════════════════════════════════════
# 端口规格（6 个接口；两 GAS 口同为 machine_gas_port，按端口格号区分 H₂ / O₂）
# ═══════════════════════════════════════════════════════════════════════════
PORT_META = {
    "CONTROLLER": dict(role="CONTROLLER", zh="中控台 K", block="machine_console_fuel_cell_plant",
                       pos=(3, 0, 3), face="S", face_zh="朝南", tok="K", color="#c77b3a",
                       desc="正面居中基座 · 氢氧燃料电池发电机组中控台（专用 GUI：H₂/O₂/水三罐 + FE 缓冲 + 功率/效率示意 + 应力 RPM + 状态灯；护目镜与潜行空手右键报状态）"),
    "GAS_H2": dict(role="GAS", zh="氢气进 H₂", block="machine_gas_port",
                   pos=(1, 0, 0), face="N", face_zh="朝北", tok="GAS_H2", color="#3fa7a3",
                   desc="后墙西侧基座（H₂ 缓冲罐正下方）· 氢气进（只收 unit_operations:hydrogen；H₂ 罐 32,000 mB，只进不出）；与 O₂ 口同为 machine_gas_port，按端口格号区分"),
    "GAS_O2": dict(role="GAS", zh="氧气进 O₂", block="machine_gas_port",
                   pos=(5, 0, 0), face="N", face_zh="朝北", tok="GAS_O2", color="#4f8fd0",
                   desc="后墙东侧基座（O₂ 缓冲罐正下方）· 氧气进（只收 unit_operations:oxygen；O₂ 罐 16,000 mB，只进不出）；与 H₂ 口同为 machine_gas_port，按端口格号区分"),
    "FLUID_OUT": dict(role="FLUID_OUT", zh="副产水出", block="machine_fluid_port",
                      pos=(0, 0, 3), face="S", face_zh="朝南", tok="FLUID_OUT", color="#4fa3b8",
                      desc="正面西端基座 · 副产水出（只出 minecraft:water；水罐 32,000 mB；满则「水满」停堆；可回送电解池闭环）"),
    "FE": dict(role="FE", zh="FE 出电", block="machine_fe_port",
               pos=(6, 0, 3), face="S", face_zh="朝南", tok="FE", color="#d9a441",
               desc="正面东端基座（fi 逆变柜 / dc 直流汇流箱前下方）· 纯输出（maxReceive=0；缓冲 128,000 FE；最大输出 16,384 FE/t；缓冲满 → 节流停堆）"),
    "STRESS": dict(role="STRESS", zh="应力输入", block="machine_stress_port",
                   pos=(0, 0, 1), face="W", face_zh="朝西", tok="STRESS", color="#b9764a",
                   desc="西侧基座（bp 泵站正下方）· 应力输入 128 SU（H₂/O₂ 循环泵 + 压缩机 + 冷却水泵；转速为 0 → 应力不足停堆）"),
}
PORT_ORDER = ["CONTROLLER", "GAS_H2", "GAS_O2", "FLUID_OUT", "FE", "STRESS"]
ROLE_OF = {k: PORT_META[k]["role"] for k in PORT_ORDER}
PORT_POS = {k: PORT_META[k]["pos"] for k in PORT_ORDER}
FACE_ARROW = {"N": "↑ 北", "E": "→ 东", "S": "↓ 南", "W": "← 西"}
FSTR2L = {"north": "N", "east": "E", "south": "S", "west": "W"}
FIN_ZH = {"porcelain": "暖瓷", "steel": "钢灰", "olive": "橄榄", "graphite": "石墨", "brick": "红砖"}
FACE_SUF = ("N", "E", "S", "W")

# 15 件专属件（pid → 方块 id）：核心 5 + 缓冲/冷却 4 + 第 4 版新增 6；每件在布局只用 1 格
SPECIAL_BLOCK = {
    "fcp_stack": "v5s_fcp_stack",
    "fcp_stack_top": "v5s_fcp_stack_top",
    "fcp_humidifier": "v5s_fcp_humidifier",
    "fcp_separator": "v5s_fcp_separator",
    "fcp_inverter": "v5s_fcp_inverter",
    "fcp_h2_tank": "v5s_fcp_h2_tank",
    "fcp_o2_tank": "v5s_fcp_o2_tank",
    "fcp_cooling_fan": "v5s_fcp_cooling_fan",
    "fcp_tank_cap": "v5s_fcp_tank_cap",
    "fcp_radiator": "v5s_fcp_radiator",
    "fcp_regulator": "v5s_fcp_regulator",
    "fcp_exhaust": "v5s_fcp_exhaust",
    "fcp_water_tank": "v5s_fcp_water_tank",
    "fcp_dc_box": "v5s_fcp_dc_box",
    "fcp_compressor": "v5s_fcp_compressor",
}
SPECIAL_BOX_ZH = {
    "fcp_stack": ["底端板（钢，满宽）", "叠片芯下段（四周内收 1px；正面铜集流板 / 石墨双极板交替）",
                  "东侧铜母排耳（对齐 mp 母排 y 9..12）", "西侧冷却水接口短管（对齐 fw 东接口）"],
    "fcp_stack_top": ["叠片芯上段（续段 12 层）", "上端板（钢，满宽）", "顶部正极汇流座（铜）",
                      "四角拉杆螺帽（西北）", "四角拉杆螺帽（东北）", "四角拉杆螺帽（西南）", "四角拉杆螺帽（东南）"],
    "fcp_humidifier": ["配气基座（满 x/z）", "西侧 H₂ 增湿筒", "东侧 O₂ 增湿筒", "顶部平衡桥"],
    "fcp_separator": ["裙座", "筒体（圆柱）", "上封头", "顶部放空短管", "东侧接口短管（接电堆西侧短管）"],
    "fcp_inverter": ["柜体（满 x/z，z 到 15）", "正面凸出门板（贴 z=16）", "顶部风罩"],
    "fcp_h2_tank": ["满宽钢裙座", "立式圆筒体（氢青识别带）", "肩部封头", "顶部出气短管（贴 y=16）",
                    "正面压力表盒（贴 z=16）"],
    "fcp_o2_tank": ["满宽钢座板", "下筒身（宽台阶）", "上筒身（内收台阶）", "封头", "顶部出气短管（贴 y=16）",
                    "东侧氧蓝阀座（贴 x=16）", "正面压力表盘盒（贴 z=16）"],
    "fcp_cooling_fan": ["满宽钢底座", "机壳散热芯体", "正面圆形风扇护罩框（贴 z=16）", "顶部出风筒（贴 y=16）"],
    "fcp_tank_cap": ["满宽底法兰", "阀颈", "防雨帽檐", "放空管口（贴 y=16）"],
    "fcp_radiator": ["满宽钢底座", "水平翅片芯体", "西侧水室（贴 x=0）", "东侧水室（贴 x=16）",
                     "顶部出风筒（贴 y=16，可托空冷风扇）"],
    "fcp_regulator": ["满宽底法兰", "下阀体", "西膜头调压腔", "东膜头调压腔", "顶部阀杆座（贴 y=16）",
                      "正面压力表盘（贴 z=16）"],
    "fcp_exhaust": ["满宽底法兰", "排气筒身", "防雨裙", "防雨帽（贴 y=16）"],
    "fcp_water_tank": ["满宽钢底座", "方罐体", "顶部人孔（贴 y=16）", "正面水位观察窗（贴 z=16）",
                       "东侧出水口（贴 x=16）"],
    "fcp_dc_box": ["满宽钢底座", "钢灰柜体", "正面凸出门板（贴 z=16）", "顶部走线罩（贴 y=16）"],
    "fcp_compressor": ["满宽钢底座", "电机筒（西半）", "蜗壳压头（东半）", "顶部出气口（贴 y=16）",
                       "东侧出气嘴（贴 x=16）"],
}

SPECIAL_ORDER = ["fcp_stack", "fcp_stack_top", "fcp_humidifier", "fcp_separator", "fcp_inverter",
                 "fcp_h2_tank", "fcp_o2_tank", "fcp_cooling_fan", "fcp_tank_cap",
                 "fcp_radiator", "fcp_regulator", "fcp_exhaust", "fcp_water_tank", "fcp_dc_box", "fcp_compressor"]

# ═══════════════════════════════════════════════════════════════════════════
# 运行规格（冻结数值）
# ═══════════════════════════════════════════════════════════════════════════
SPEC = dict(
    unit_fe=16, max_units=1024, max_fe=16384,
    h2_per_unit=2, o2_per_unit=1, water_per_unit=2,
    cap_h2=32000, cap_o2=16000, cap_water=32000, cap_fe=128000, max_extract=16384,
    stress_su=128, fe_per_h2=8, fe_per_o2=16,
)
# 电解水（已实装 recipe/electrolysis_water.json）：500 水 + 100 刻 × 64 FE/t → 500 H₂ + 250 O₂
ELECTRO = dict(water=500, ticks=100, fe_per_tick=64, h2=500, o2=250, fe=6400)
SPEC["fe_per_h2_electro"] = ELECTRO["fe"] / ELECTRO["h2"]              # 12.8 FE / mB H₂
SPEC["batch_units"] = ELECTRO["h2"] // SPEC["h2_per_unit"]            # 250 单元 / 批
SPEC["batch_fe"] = SPEC["batch_units"] * SPEC["unit_fe"]              # 4,000 FE / 批
SPEC["roundtrip"] = SPEC["batch_fe"] / ELECTRO["fe"]                  # 0.625
SPEC["batch_net"] = SPEC["batch_fe"] - ELECTRO["fe"]                  # -2,400 FE / 批
SPEC["max_h2"] = SPEC["max_units"] * SPEC["h2_per_unit"]              # 2,048 mB/t
SPEC["max_o2"] = SPEC["max_units"] * SPEC["o2_per_unit"]              # 1,024 mB/t
SPEC["max_water"] = SPEC["max_units"] * SPEC["water_per_unit"]        # 2,048 mB/t
SPEC["ticks_fe"] = SPEC["cap_fe"] // SPEC["max_fe"]                   # 7.8 刻
SPEC["ticks_h2"] = SPEC["cap_h2"] // SPEC["max_h2"]                   # 15.6 刻
SPEC["electro_cells_full"] = (SPEC["max_h2"] / (ELECTRO["h2"] / ELECTRO["ticks"]))  # 409.6 台电解池
SPEC["chlor_cells_full"] = (SPEC["max_h2"] / (500 / 100))             # 409.6 台氯碱池（每台 5 mB/t H₂）
SPEC["density_solid"] = SPEC["max_fe"] / N_SOLID                      # 356.17 FE/t/非空气格
SPEC["density_box"] = SPEC["max_fe"] / N_TOTAL                        # 195.05 FE/t/包围盒格

# 火力发电机组（已实装，读 ThermalPowerBalance.java）
THERMAL = dict(id="thermal_power_unit", zh="火力发电机组", stage="P2 r3", node="thermal_power",
               cost="8 卡 / 8,000 FE / 75 s", size=(13, 9, 6), bbox=702, solid=382, max_power=8192,
               buffer=128000, max_extract=8192, water_cap=4000, fuel_cap=4000, base_fe=64000, exponent=1.2,
               multiplier=128, water_ticks_per_mb=8, specials=12,
               coal=dict(b=1600, e=64000, d=13, p=4923, water=200),
               coal_block=dict(b=16000, e=1014332, d=125, p=8115, water=2000),
               lava=dict(b=20000, e=1325782, d=162, p=8184, water=2500))
THERMAL["density_solid"] = THERMAL["max_power"] / THERMAL["solid"]
THERMAL["density_box"] = THERMAL["max_power"] / THERMAL["bbox"]

# 制氢 / 制氧来源（读取自已实装 recipe JSON）
H2_SOURCES = [
    dict(name="电解水", rid="electrolysis_water", machine="电解池（已实装）",
         inp="水 500 mB + FE 6,400（100 刻 × 64 FE/t）", out="H₂ 500 mB + O₂ 250 mB",
         ratio="H₂:O₂ = 2:1（正好是电堆化学计量）", cost="12.8 FE / mB H₂（O₂ 为等比副产，折算 25.6 FE / mB O₂）",
         verdict="电解闭环：500 H₂+250 O₂ → 4,000 FE + 500 水，往返 62.5%，净 −2,400 FE/批；水 500 mB 全部回收 → 水闭环。不是永动机。"),
    dict(name="氯碱", rid="chlor_alkali", machine="电解池（已实装）",
         inp="氯化钠溶液 1000 mB + FE 6,400（100 刻 × 64 FE/t）", out="Cl₂ 500 mB + H₂ 500 mB + NaOH 1000 mB",
         ratio="H₂ 为副产；O₂ 需另供（电解水 / 空分）", cost="H₂ 机会成本 ≈ 0（Cl₂ / NaOH 为主产品时）",
         verdict="副产氢消纳：500 H₂ → 4,000 FE（另需 250 O₂）；满功率 2,048 mB H₂/t 需约 410 台氯碱池满速（每台 5 mB/t H₂）。"),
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

# 研究节点（建议）
RESEARCH = dict(
    node="fuel_cell_power", zh="氢氧燃料电池", stage="P3", rank=5, branch="gas",
    cost="12 卡 / 16,000 FE / 120 s",
    prereq=[("thermal_power", "P2 r3", "metal", "火力发电机组"),
            ("steam_reformer", "P1 r2", "gas", "蒸汽重整炉"),
            ("cryo_air_tower", "P1 r2", "gas", "深冷空分塔"),
            ("electrolysis", "P0 r1", "chem", "电解")],
    sample="unit_operations:graphite_electrode（石墨电极 / 双极板材料，复用既有样件）",
    unlock=["机器 fuel_cell_plant（7×3×4 满铺平面底座 · 从 0 重制）登记进 MachineSpecs.ALL",
            "中控台 machine_console_fuel_cell_plant + 合成配方 craft_machine_console_fuel_cell_plant（建议）",
            "15 件专属件 v5s_fcp_stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor",
            "蓝图「氢氧燃料电池发电机组蓝图.nbt」+ 手册条目（建议）"],
)

LAYER_INFO = {
    0: ("y=0 · 满铺平面底座层（28 格 = 22 格统一 dz:porcelain 地台 + 6 接口 / 中控，整层实格、统一暖瓷连纹成一整块平面）",
        "前边轨 z=3：<code>FLUID_OUT:S (0,0,3) · dz:porcelain · dz:porcelain · K:S (3,0,3) · dz:porcelain · dz:porcelain · FE:S (6,0,3)</code>；"
        "后边轨 z=0：<code>dz:porcelain · GAS_H2:N (1,0,0) · dz:porcelain · dz:porcelain · dz:porcelain · GAS_O2:N (5,0,0) · dz:porcelain</code>；"
        "中间 z=1 / z=2 两排同一饰面铺满（<code>STRESS:W (0,0,1)</code> + 全部 <code>dz:porcelain</code>）。"
        "全机 dz 只铺在这一层（22 格，全部 <code>dz:porcelain</code>）；7×4 = 28 格整面满铺、不留空气洞；6 个接口全部嵌在外圈 y=0 朝外，两两曼哈顿距离最小 2（GAS_H2×STRESS、FLUID_OUT×STRESS）。"),
    1: ("y=1 · 开放设备层（12 格：后墙气源侧 5 格 + 中排工艺线 5 格 + 前排板式散热器 / 直流汇流箱 2 格）",
        "后墙 z=0：<code>. cp:N h2:N fh:N o2:N dy .</code>——H₂ 循环压缩机 cp（(1,1,0)）· H₂ 缓冲罐 h2（压在 GAS_H2 上方）· 增湿配气器 fh · O₂ 缓冲罐 o2（压在 GAS_O2 上方）· 压缩机电机 dy（(5,1,0)，出轴朝西接 o2 东阀座）；"
        "中排 z=1：<code>bp · 空气 · fw:N · fs:N · mp · fi:N · 空气</code>——bp 泵站压在 STRESS 口上 · (1,1,1) 空气缝 · fw 气水分离器（东短管接 fs 西短管）· 中央 fs 电堆下段 · mp 铜母排 · fi 逆变柜；"
        "前排 z=2：(1,1,2) <code>rd:N</code> 板式散热器（正面水平翅片 + 西侧铜手轮）· (6,1,2) <code>dc:N</code> 直流汇流箱（正面断路器 / 铜汇流排 / 指示灯）。"),
    2: ("y=2 · 顶部设备层（6 格：后墙 3 座不同顶件 + 中排 2 件 + 前排空冷风扇 1 件）",
        "后墙 z=0：<code>(2,2,0) tc:N</code> 储罐顶帽（落在 h2 顶出气短管上）· <code>(3,2,0) wt:S</code> 副产水储罐（落在 fh 顶、转 180° 水位窗朝北）· <code>(4,2,0) pr:N</code> 调压器（落在 o2 顶出气短管上，双膜头调压腔 + 正面压力表）；"
        "中排 z=1：<code>(2,2,1) ex:N</code> 排气放空筒（落在 fw 顶部放空短管上）· <code>(3,2,1) fu:N</code> 电堆上段（与 fs 组成 2 格高中央堆塔）；"
        "前排 z=2：<code>(1,2,2) cf:N</code> 空冷散热风扇（落在 rd 顶部出风筒上，正面圆形风扇护罩）；其余全空——开放设备、不封顶、dg 0 格。全部 15 件专属件各只用 1 格、无同款重复堆叠。"),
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
    ("main", "fuel_cell_plant_main.png", 45.0, 26.0, 640, "前右 3/4（东南视角 · az=45° el=26°）",
     "统一暖瓷满铺底座 + 开放设备：中央电堆塔 fs+fu · 堆西 fw 分离器 · 堆东 mp 母排 + fi 逆变柜 · 后墙 H₂/O₂ 缓冲罐 + fh + cp 循环压缩机 + dy 电机 · 前排板式散热器 rd + 空冷风扇 cf + 直流汇流箱 dc"),
    ("back", "fuel_cell_plant_back.png", 135.0, 22.0, 640, "前左 3/4（西南视角 · az=135° el=22°）",
     "正面 + 西端 bp 泵站（STRESS 口上方）· fw 紫铜手轮阀 · 板式散热器 rd（放水手轮）· 后墙 cp 循环压缩机 + H₂ 缓冲罐 h2 + 顶帽 tc"),
    ("front", "fuel_cell_plant_front.png", 90.0, 16.0, 560, "正面正视（自南向北 · az=90° el=16°）",
     "自左向右：水口 + bp 泵 · 板式散热器 rd（顶叠空冷风扇 cf）· fw 分离器 + 排气放空筒 ex · 电堆塔 fs+fu（中控台 K 居中）· mp 母排 + O₂ 罐顶调压器 pr · fi 逆变柜 · 直流汇流箱 dc + FE 口"),
    ("east", "fuel_cell_plant_east.png", 0.0, 18.0, 500, "东端 3/4（az=0° el=18°）",
     "fi 逆变柜东侧铜母排接线板 · 直流汇流箱 dc · FE 出电口朝南 (6,0,3) · O₂ 缓冲罐 o2 + 调压器 pr · dy 压缩机电机"),
    ("west", "fuel_cell_plant_west.png", 180.0, 18.0, 500, "西端 3/4（az=180° el=18°）",
     "STRESS 应力口朝西 (0,0,1) · bp 泵站 · fw 紫铜手轮阀 · 板式散热器 rd 西侧放水手轮 · H₂ 缓冲罐 h2 + 顶帽 tc + cp 循环压缩机"),
    ("north", "fuel_cell_plant_north.png", 270.0, 18.0, 500, "背面 3/4（az=270° el=18°）",
     "GAS_H2 (1,0,0) / GAS_O2 (5,0,0) 双气口朝北 · 后墙 cp 循环压缩机 + h2/tc + fh/副产水罐 wt（水位窗朝北）+ o2/pr + dy 电机"),
    ("top", "fuel_cell_plant_top.png", 45.0, 55.0, 500, "俯视 3/4（az=45° el=55°）",
     "统一暖瓷满铺底座（28 格 dz:porcelain）+ 开放设备：后排 cp/h2+fh+o2/dy，中排 bp/fw/fs+fu/mp/fi，前排 rd+cf / dc；顶部 6 件各不相同（tc / wt / pr / ex / fu / cf）"),
    ("nw", "fuel_cell_plant_nw.png", 225.0, 24.0, 500, "后左 3/4（az=225° el=24°）",
     "背面（双气口 + 循环压缩机 / 缓冲罐 / 增湿器 / 副产水罐 / 调压器）+ 西端（bp 泵站 + 散热器手轮阀）"),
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
                 label=pm["zh"], sub=pm["block"], fstr=pm["face"], color=pm["color"])
        return m
    if kind == "special":
        p = SPART[val]
        # 专属件以 :N（facing 0，不旋转）摆放：模型南面 = 世界南面（正面），不画朝向箭头
        m.update(cls="sp", label=p.get("zh", val), sub=p["pid"], fstr="", special=True)
        return m
    p = kit.PART[val]
    fin_zh = FIN_ZH.get(fin, fin) if p["fins"] else None
    label = p["zh"] + ("·" + fin_zh if fin_zh else "")
    explicit_face = any(s in RD.FACE_LETTER for s in tok.split(":")[1:])
    ef = FSTR2L.get(fstr or "", "") if explicit_face and fstr in FSTR2L else ""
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
    """俯视平面（y=0 满铺平面底座层）：端口 / 中控位置 + 朝向 + 上方设备带（7×4 网格）。"""
    floor = None
    if isinstance(layout, str) and layout.strip():
        floor = RD.parse_grid(layout)[0]
    W, H = 1060, 480
    x0, y0, cw, ch = 138, 92, 110, 64
    grid_b = y0 + 4 * ch
    cx = lambda x: x0 + x * cw + cw / 2.0
    cy = lambda z: y0 + z * ch + ch / 2.0
    S = [_svg_open(W, H, "氢氧燃料电池发电机组 y=0 满铺平面底座层俯视端口平面图")]
    S.append("<text x='14' y='22' font-size='11' fill='#93a0ad'>北 / 后（z=0）↑ · GAS_H2 (1,0,0) 与 GAS_O2 (5,0,0) 双气口朝北</text>")
    S.append("<text x='%d' y='22' font-size='11' fill='#93a0ad' text-anchor='end'>南 / 前 · 正面（z=3）↓</text>" % (W - 14))
    for x in range(7):
        lab = "x=%d%s" % (x, " 西" if x == 0 else (" 东" if x == 6 else ""))
        S.append("<text x='%.1f' y='%d' font-size='11' fill='#93a0ad' text-anchor='middle'>%s</text>" % (cx(x), y0 - 46, lab))
    for z in range(4):
        lab = {0: "z=0 北/后", 3: "z=3 南/前"}.get(z, "z=%d" % z)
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
    y0_lab = {"dz:porcelain": "地台·暖瓷", "dz:steel": "地台·钢灰"}
    for z in range(4):
        for x in range(7):
            k = ports.get((x, z))
            if k:
                pm = PORT_META[k]
                col = pm["color"]
                cell_rect(x, z, "#1d1710", col, 1.8)
                S.append("<text x='%.1f' y='%.1f' font-size='11.5' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
                         % (cx(x), cy(z) - 4, col, esc(short[k])))
                S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#93a0ad' text-anchor='middle'>%s · 朝%s</text>"
                         % (cx(x), cy(z) + 11, {"CONTROLLER": "K:S", "GAS_H2": "GAS_H2:N", "GAS_O2": "GAS_O2:N",
                                                "FLUID_OUT": "FLUID_OUT:S", "FE": "FE:S", "STRESS": "STRESS:W"}[k],
                            {"S": "南", "N": "北", "W": "西", "E": "东"}[pm["face"]]))
            else:
                tok = norm_token(floor[z][x]) if floor else "dz:steel"
                if tok == ".":
                    S.append("<rect x='%.1f' y='%.1f' width='%d' height='%d' rx='7' fill='none' stroke='#2c3842' stroke-width='1.2' stroke-dasharray='5 3'/>"
                             % (x0 + x * cw + 3, y0 + z * ch + 3, cw - 6, ch - 6))
                    S.append("<text x='%.1f' y='%.1f' font-size='10' fill='#5f6b77' text-anchor='middle'>空气（留空）</text>"
                             % (cx(x), cy(z) + 4))
                else:
                    porc = tok.endswith(":porcelain")
                    cell_rect(x, z, "#1c1812" if porc else "#14191e", "#5a4a36" if porc else "#2c3842")
                    S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#cfc3a6' text-anchor='middle' font-family='Consolas,monospace'>%s</text>"
                             % (cx(x), cy(z) - 3, esc(tok)))
                    S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#5f6b77' text-anchor='middle'>%s</text>"
                             % (cx(x), cy(z) + 11, esc(y0_lab.get(tok, tok_zh(tok)))))

    # 外向箭头
    fx = cx(1)
    S.append(_arrow(fx, y0 - 4, fx, y0 - 24, PORT_META["GAS_H2"]["color"], 2.2))
    S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>GAS_H2 朝北 · 氢气进（H₂ 32,000 mB）</text>" % (fx, y0 - 31, PORT_META["GAS_H2"]["color"]))
    fx = cx(5)
    S.append(_arrow(fx, y0 - 4, fx, y0 - 24, PORT_META["GAS_O2"]["color"], 2.2))
    S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>GAS_O2 朝北 · 氧气进（O₂ 16,000 mB）</text>" % (fx, y0 - 31, PORT_META["GAS_O2"]["color"]))
    # 西：STRESS (0,0,1) 朝西
    S.append(_arrow(x0 - 4, cy(1), x0 - 30, cy(1), PORT_META["STRESS"]["color"], 2.2))
    S.append("<text x='%d' y='%.1f' font-size='10.5' fill='%s' text-anchor='end'>STRESS 朝西</text>" % (x0 - 34, cy(1) - 4, PORT_META["STRESS"]["color"]))
    S.append("<text x='%d' y='%.1f' font-size='9.5' fill='#93a0ad' text-anchor='end'>(0,0,1) · 128 SU</text>" % (x0 - 34, cy(1) + 10))
    # 南
    for x, k, lab in ((0, "FLUID_OUT", "FLUID_OUT 朝南 · 副产水出"), (3, "CONTROLLER", "K 朝南 · 中控台"), (6, "FE", "FE 朝南 · 出电 16,384 FE/t")):
        col = PORT_META[k]["color"]
        S.append(_arrow(cx(x), grid_b + 4, cx(x), grid_b + 26, col, 2.2))
        S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>%s</text>" % (cx(x), grid_b + 42, col, lab))

    # 上方设备带（y=1 前排 x0..5）
    zones = [(0, 1, "bp 泵", "#241a14", "#8a5a2a", "#ffcf8f"),
             (1, 2, "散热 rd", "#10201f", "#2f6f6c", "#7fd4cf"),
             (2, 3, "fw 分离", "#10201f", "#2f6f6c", "#7fd4cf"),
             (3, 4, "电堆塔 fs+fu", "#1f2a33", "#3d5a70", "#9fc6e0"),
             (4, 5, "母排 mp", "#2a1f14", "#8a5a2a", "#ffcf8f"),
             (5, 7, "逆变 fi · 汇流 dc", "#2a1f14", "#8a5a2a", "#ffcf8f")]
    zy = grid_b + 58
    for a, b, lab, fill, stroke, tx in zones:
        S.append("<rect x='%.1f' y='%d' width='%.1f' height='26' rx='6' fill='%s' stroke='%s'/>"
                 % (x0 + a * cw + 3, zy, (b - a) * cw - 6, fill, stroke))
        S.append("<text x='%.1f' y='%d' font-size='10.5' fill='%s' text-anchor='middle'>%s</text>"
                 % (x0 + (a + b) / 2.0 * cw, zy + 17, tx, esc(lab)))
    S.append("<text x='14' y='%d' font-size='10.5' fill='#93a0ad'>y=0 俯视：满铺平面底座——7×4 = 28 格全部实铺，统一暖瓷 dz:porcelain（22 格 dz + 6 接口 / 中控，连纹成一整块平面、不留空气洞，最小曼哈顿距离 2）；上方 y=1 中排为 bp / 散热器 rd / fw / 电堆塔 fs+fu / mp / fi，后墙为 cp 循环压缩机 · H₂ 罐 h2 · fh · O₂ 罐 o2 · 电机 dy，前排另有 dc 汇流箱（层图见下）。</text>" % (H - 12))
    S.append("</svg>")
    return "".join(S)


def svg_flow():
    """工艺流程：三路制氢 → 储气 → 燃料电池堆塔 → FE + 水（回电解闭环）。"""
    W, H = 1020, 356
    S = [_svg_open(W, H, "氢氧燃料电池发电机组工艺流程图")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>制氢 / 制氧三路来源（左）→ 储气罐 → 电堆塔 fs+fu（2 H₂ + O₂ → 2 H₂O + 电）→ FE 出电 + 副产水回送（水闭环）</text>")
    src = [("电解水 electrolysis_water", "水 500 mB + 6,400 FE → H₂ 500 + O₂ 250", "#3fa7a3", "#102724"),
           ("氯碱 chlor_alkali", "NaCl 液 1000 + 6,400 FE → Cl₂ 500 + H₂ 500 + NaOH", "#4f8fd0", "#131e2b"),
           ("蒸汽重整 gas_reform_*", "1 煤 + 水 1000 + 6,840 FE → CO 1000 + H₂ 1000", "#b9764a", "#241a14")]
    for i, (t, sub, col, bg) in enumerate(src):
        y = 44 + i * 84
        _box(S, 12, y, 262, 66, t, [sub], col, bg, 12, 9.5)
        S.append(_arrow(276, y + 33, 306, 178, col, 1.8, 6))
    _box(S, 310, 60, 150, 62, "H₂ 罐", ["32,000 mB · 只进不出", "只收 hydrogen"], "#3fa7a3", "#102724", 13, 9.5)
    _box(S, 310, 150, 150, 62, "O₂ 罐", ["16,000 mB · 只进不出", "只收 oxygen"], "#4f8fd0", "#131e2b", 13, 9.5)
    _box(S, 310, 240, 150, 62, "水罐", ["32,000 mB · 副产", "只出 water"], "#4fa3b8", "#102428", 13, 9.5)
    S.append(_arrow(462, 91, 500, 130, "#3fa7a3", 2.2, 6))
    S.append(_arrow(462, 181, 500, 160, "#4f8fd0", 2.2, 6))
    S.append("<text x='478' y='112' font-size='10' fill='#9fe3e8' text-anchor='middle'>2 份</text>")
    S.append("<text x='478' y='186' font-size='10' fill='#8fc0ee' text-anchor='middle'>1 份</text>")
    S.append("<rect x='504' y='74' width='208' height='150' rx='12' fill='#17222a' stroke='#6fb3c9' stroke-width='2.2'/>")
    S.append("<text x='608' y='100' font-size='16' font-weight='700' fill='#cfe6ee' text-anchor='middle'>燃料电池堆塔 fs + fu</text>")
    S.append("<text x='608' y='120' font-size='11' fill='#9fc6e0' text-anchor='middle'>2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE</text>")
    S.append("<text x='608' y='138' font-size='11' fill='#9fc6e0' text-anchor='middle'>1,024 单元/t = 满功率 16,384 FE/t</text>")
    S.append("<text x='608' y='157' font-size='11' fill='#93a0ad' text-anchor='middle'>满功率：H₂ 2,048 + O₂ 1,024 mB/t</text>")
    S.append("<text x='608' y='175' font-size='11' fill='#93a0ad' text-anchor='middle'>→ 水 2,048 mB/t + FE 16,384/t</text>")
    S.append("<text x='608' y='197' font-size='10' fill='#d9a441' text-anchor='middle'>能量账：8 FE / mB H₂（电解 12.8 → 62.5%）</text>")
    S.append("<text x='608' y='213' font-size='10' fill='#93a0ad' text-anchor='middle'>应力 128 SU · 缓冲罐 h2/o2 · 循环压缩机 cp · 增湿 fh · 分离 fw · 母排 mp · 逆变 fi · 空冷 rd+cf</text>")
    _box(S, 752, 60, 250, 66, "FE 出电 · machine_fe_port", ["(6,0,3) 朝南 · 最大 16,384 FE/t", "FE 缓冲 128,000 FE（满功率 7.8 刻）"], "#d9a441", "#2b1e10", 13, 9.5)
    _box(S, 752, 150, 250, 66, "副产水 · FLUID_OUT", ["(0,0,3) 朝南 · 2,048 mB/t（满功率）", "水满 → 停堆；可回送电解池"], "#4fa3b8", "#102428", 13, 9.5)
    S.append(_arrow(714, 110, 750, 92, "#d9a441", 2.4, 7))
    S.append(_arrow(646, 226, 646, 324, "#4fa3b8", 2.2, 6))
    S.append("<path d='M646,318 L340,318 L340,306' fill='none' stroke='#4fa3b8' stroke-width='2.0' stroke-dasharray='6 4'/>")
    S.append(_arrow(340, 322, 340, 306, "#4fa3b8", 2.0, 6))
    S.append("<text x='492' y='326' font-size='10.5' fill='#7fd4cf' text-anchor='middle'>水闭环：500 mB 水 → 电解 → 500 H₂ + 250 O₂ → 电堆 → 500 水（净耗水 0）</text>")
    S.append("<text x='16' y='%d' font-size='10.5' fill='#93a0ad'>注：水闭环不产能量——电解消耗 6,400 FE，电堆只放回 4,000 FE（往返 62.5%%）；本机是「储能式 / 副产氢消纳」电源，不是永动机。</text>" % (H - 8))
    S.append("</svg>")
    return "".join(S)


def svg_state():
    """状态机示意。"""
    W, H = 1020, 300
    S = [_svg_open(W, H, "氢氧燃料电池发电机组状态机")]
    S.append("<text x='16' y='24' font-size='12' fill='#93a0ad'>状态机：每刻先算 u = min(1,024, FE 余量//16, H₂//2, O₂, 水余量//2)；u=0 按下列优先级报停堆原因，u≥1 运行</text>")
    nodes = [
        (20, 60, "未成型", "UNFORMED", "#9aa7b4", "#161b20"),
        (190, 60, "缺氢 NO_H2", "H₂ < 2 mB", "#3fa7a3", "#102724"),
        (360, 60, "缺氧 NO_O2", "O₂ < 1 mB", "#4f8fd0", "#131e2b"),
        (530, 60, "水满 WATER_FULL", "水余量 < 2 mB", "#4fa3b8", "#102428"),
        (700, 60, "FE 满 FE_FULL", "FE 余量 < 16", "#d9a441", "#2b1e10"),
        (870, 60, "应力不足", "RPM = 0 / < 128 SU", "#b9764a", "#241a14"),
    ]
    for x, y, t, sub, col, bg in nodes:
        S.append("<rect x='%d' y='%d' width='140' height='52' rx='8' fill='%s' stroke='%s' stroke-width='1.6'/>" % (x, y, bg, col))
        S.append("<text x='%d' y='%d' font-size='11.5' font-weight='700' fill='%s' text-anchor='middle'>%s</text>" % (x + 70, y + 21, col, esc(t)))
        S.append("<text x='%d' y='%d' font-size='9.5' fill='#93a0ad' text-anchor='middle'>%s</text>" % (x + 70, y + 38, esc(sub)))
    S.append("<rect x='190' y='190' width='300' height='62' rx='10' fill='#102724' stroke='#3fa7a3' stroke-width='2.0'/>")
    S.append("<text x='340' y='216' font-size='14' font-weight='700' fill='#7fd4cf' text-anchor='middle'>运行中 RUNNING</text>")
    S.append("<text x='340' y='236' font-size='10.5' fill='#93a0ad' text-anchor='middle'>1 ≤ u ≤ 1,023 单元/t · 部分功率（按可用余量等比节流）</text>")
    S.append("<rect x='540' y='190' width='300' height='62' rx='10' fill='#2b1e10' stroke='#d9a441' stroke-width='2.0'/>")
    S.append("<text x='690' y='216' font-size='14' font-weight='700' fill='#ffcf8f' text-anchor='middle'>满功率 FULL · u = 1,024</text>")
    S.append("<text x='690' y='236' font-size='10.5' fill='#93a0ad' text-anchor='middle'>2,048 H₂ + 1,024 O₂/t → 2,048 水 + 16,384 FE/t</text>")
    S.append("<path d='M90,112 L90,168 L300,168 L300,188' fill='none' stroke='#7fc98a' stroke-width='2.0'/>")
    S.append(_arrow(300, 176, 300, 190, "#7fc98a", 2.0, 6))
    S.append("<text x='150' y='162' font-size='10' fill='#7fc98a'>六项条件全满足</text>")
    S.append(_arrow(492, 221, 538, 221, "#d9a441", 2.0, 6))
    S.append("<text x='515' y='214' font-size='9.5' fill='#d9a441' text-anchor='middle'>u=1,024</text>")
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
    x0, scale = 250, 0.085
    S.append("<text x='16' y='74' font-size='12' fill='#93a0ad'>投入（电解水）</text>")
    S.append("<rect x='%d' y='58' width='%.0f' height='26' rx='5' fill='#7a3a2a' stroke='#e08b5a'/>" % (x0, 6400 * scale))
    S.append("<text x='%d' y='76' font-size='11.5' font-weight='700' fill='#ffd9c2'>6,400 FE（100 刻 × 64 FE/t）</text>" % (x0 + 10))
    S.append("<text x='16' y='122' font-size='12' fill='#93a0ad'>产出（电堆）</text>")
    S.append("<rect x='%d' y='106' width='%.0f' height='26' rx='5' fill='#1f4a44' stroke='#3fa7a3'/>" % (x0, 4000 * scale))
    S.append("<text x='%d' y='124' font-size='11.5' font-weight='700' fill='#bff0ec'>4,000 FE（250 单元 × 16 FE）</text>" % (x0 + 10))
    S.append("<text x='%d' y='124' font-size='11.5' fill='#e08b5a'>差 −2,400 FE（效率 62.5%%）</text>" % (x0 + 4000 * scale + 12))
    S.append("<text x='16' y='170' font-size='12' fill='#93a0ad'>每 1,000 mB H₂ 的电量口径对比：</text>")
    bars = [("电解水制氢（1,000 H₂ 成本）", 12800, "#e08b5a", "12,800 FE（12.8/mB）"),
            ("电堆放回（1,000 H₂ 产出）", 8000, "#3fa7a3", "8,000 FE（8/mB）"),
            ("蒸汽重整（气化+蒸汽，不含煤价）", 6840, "#4f8fd0", "6,840 FE + 1 煤"),
            ("直接烧煤（火电，1 煤 对照）", 64000, "#d9a441", "64,000 FE / 煤（对照）")]
    bx = 250
    sc2 = 0.0095
    for i, (lab, v, col, txt) in enumerate(bars):
        y = 186 + i * 17
        S.append("<text x='240' y='%d' font-size='10' fill='#93a0ad' text-anchor='end'>%s</text>" % (y + 10, esc(lab)))
        S.append("<rect x='%d' y='%d' width='%.0f' height='12' rx='3' fill='%s' opacity='0.85'/>" % (bx, y, v * sc2, col))
        S.append("<text x='%d' y='%d' font-size='9.5' fill='#c9d2da'>%s</text>" % (bx + v * sc2 + 6, y + 10, esc(txt)))
    S.append("</svg>")
    return "".join(S)


def svg_research_local():
    """本机研究树局部：前置 → fuel_cell_power → 解锁内容。"""
    W, H = 1020, 380
    S = [_svg_open(W, H, "氢氧燃料电池研究树位置图")]
    S.append("<text x='16' y='24' font-size='11' fill='#93a0ad'>灰 = 既有前置节点 · 橙 = 本机所属新节点（建议 P3 r5 · gas）</text>")
    pre = RESEARCH["prereq"]
    py = [40, 110, 180, 250]
    for (nid, meta, br, zh), yy in zip(pre, py):
        _box(S, 14, yy, 196, 50, nid, [zh + " · " + meta + " · " + br], "#9aa7b4", "#161b20", 11.5, 9.5)
        S.append(_arrow(212, yy + 25, 262, 175, "#9aa7b4", 1.6, 5))
    S.append("<rect x='264' y='104' width='300' height='144' rx='11' fill='#2b1e10' stroke='#d9a441' stroke-width='2.2'/>")
    S.append("<text x='414' y='128' font-size='16' font-weight='700' fill='#ffcf8f' text-anchor='middle'>fuel_cell_power</text>")
    S.append("<text x='414' y='147' font-size='11' fill='#d9a441' text-anchor='middle'>氢氧燃料电池 · gas 分支 · P3 r5（建议）</text>")
    S.append("<text x='414' y='164' font-size='10' fill='#93a0ad' text-anchor='middle'>12 卡 / 16,000 FE / 120 s · 样件 graphite_electrode</text>")
    S.append("<text x='414' y='182' font-size='10.5' fill='#e9dcc0' text-anchor='middle'>解锁：fuel_cell_plant + 中控台 + 15 专属件</text>")
    S.append("<text x='414' y='199' font-size='10' fill='#93a0ad' text-anchor='middle'>+ 蓝图「氢氧燃料电池发电机组蓝图.nbt」</text>")
    S.append("<text x='414' y='216' font-size='9.5' fill='#93a0ad' text-anchor='middle'>MACHINE_STAGE['fuel_cell_plant'] = 'P3'</text>")
    S.append("<text x='414' y='233' font-size='9.5' fill='#7fc98a' text-anchor='middle'>✔ 已出设计预览（尚未实装）</text>")
    S.append(_arrow(566, 176, 600, 176, "#d9a441", 2.2, 6))
    S.append("<rect x='602' y='34' width='404' height='288' rx='10' fill='#151c22' stroke='#3b4a58' stroke-width='1.4'/>")
    S.append("<text x='618' y='58' font-size='13' font-weight='700' fill='#6fb3c9'>fuel_cell_power 解锁 / 实装内容（建议）</text>")
    lines = [
        ("机器", ["fuel_cell_plant 氢氧燃料电池发电机组（7×3×4 满铺底座）", "中控台 machine_console_fuel_cell_plant"]),
        ("专属件", ["v5s_fcp_stack / stack_top / humidifier / separator / inverter", "v5s_fcp_h2_tank / o2_tank / cooling_fan / tank_cap", "v5s_fcp_radiator / regulator / exhaust / water_tank /", "dc_box / compressor（共 15 件专属件，各用 1 格）"]),
        ("配方/数据", ["craft_machine_console_fuel_cell_plant（建议）", "蓝图「氢氧燃料电池发电机组蓝图.nbt」· 手册条目"]),
        ("门禁", ["MACHINE_STAGE['fuel_cell_plant'] = 'P3'", "unlock.machine = fuel_cell_plant（建议）"]),
    ]
    ly = 84
    for k, vs in lines:
        S.append("<text x='618' y='%d' font-size='10.5' font-weight='700' fill='#d9a441'>%s</text>" % (ly, k))
        for j, v in enumerate(vs):
            S.append("<text x='692' y='%d' font-size='10' fill='#c9d2da'>%s</text>" % (ly + j * 15, esc(v)))
        ly += len(vs) * 15 + 10
    S.append("<text x='16' y='%d' font-size='10.5' fill='#93a0ad'>阶段 / 阶 / 成本自洽：fuel_cell_power（P3 r5 · 12 卡/16,000 FE/120 s）≥ 全部前置（最高 thermal_power P2 r3 · 8 卡/8,000 FE/75 s）。</text>" % (H - 28))
    S.append("<text x='16' y='%d' font-size='10.5' fill='#93a0ad'>树总量 61 → 62（只加本机节点）。节点 / 成本 / 前置均为建议值，待拍板。</text>" % (H - 12))
    S.append("</svg>")
    return "".join(S)


# ═══════════════════════════════════════════════════════════════════════════
# HTML 片段 / 表格
# ═══════════════════════════════════════════════════════════════════════════
def layer_table(layers, y, cellfn):
    T = ["<div class='layerwrap'><table class='lgrid'>"]
    T.append("<tr><th class='rowh'>z \\ x</th>" + "".join(
        "<th>x=%d%s</th>" % (x, " 西" if x == 0 else (" 东" if x == 6 else "")) for x in range(7)) + "</tr>")
    for z in range(4):
        row = layers[y][z]
        zl = {0: "z=0 · 北/后", 3: "z=3 · 南/前"}.get(z, "z=%d" % z)
        T.append("<tr><th class='rowh'>%s</th>" % zl)
        for x in range(7):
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
    tc = token_counts(machine.get("layout", ""))
    rows = []
    sp_zh = {"fs": "燃料电池堆·下（fcp_stack）", "fu": "燃料电池堆·上（fcp_stack_top）",
             "fh": "增湿配气器（fcp_humidifier）", "fw": "气水分离器（fcp_separator）",
             "fi": "逆变控制柜（fcp_inverter）"}
    port_zh = {"K": "中控台 K（CONTROLLER）", "GAS_H2": "H₂ 气口（GAS_H2）", "GAS_O2": "O₂ 气口（GAS_O2）",
               "FLUID_OUT": "副产水口（FLUID_OUT）", "FE": "FE 出电口（FE）", "STRESS": "应力口（STRESS）"}
    for tok, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0])):
        if tok == ".":
            continue
        base = tok.split(":")[0]
        if base in kit.TOK2PID:
            zh = tok_zh(pretty_tok(tok))
            cls = "通用件"
        elif base in port_zh:
            zh = port_zh[base]
            cls = "端口 / 中控"
        elif base in sp_zh:
            zh = sp_zh[base]
            cls = "专属件（全新 5 件）"
        else:
            zh = base
            cls = "其它"
        rows.append((tok, zh, cls, n))
    R = ["<div class='rwrap'><table class='rtab' style='min-width:520px'>"
         "<tr><th>layout token</th><th>名称</th><th>类别</th><th>格数</th></tr>"]
    for tok, zh, cls, n in rows:
        R.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td class='num'>%d</td></tr>" % (esc(tok), esc(zh), cls, n))
    R.append("<tr><td colspan='3'><b>合计（含中控台 ×1 + 端口 ×5）</b></td><td class='num'><b>%d</b></td></tr>" % st["n_solid"])
    R.append("</table></div>")
    return "".join(R)


def build_spec_tables():
    S = []
    per20 = SPEC["max_units"] * 20 // 1000 * 1000  # 20,480 units
    S.append("<div class='rwrap'><table class='rtab' style='min-width:860px'>"
             "<tr><th>口径</th><th>H₂ 消耗</th><th>O₂ 消耗</th><th>水产出</th><th>FE 产出</th><th>说明</th></tr>")
    rows = [
        ("1 个电堆单元（原子）", "2 mB", "1 mB", "2 mB", "16 FE", "2 H₂ + O₂ → 2 H₂O + 电（2:1 化学计量，整数单元无舍入误差）"),
        ("1 刻 · 满功率（u = 1,024）", "%s mB" % fmt(SPEC["max_h2"]), "%s mB" % fmt(SPEC["max_o2"]), "%s mB" % fmt(SPEC["max_water"]), "%s FE" % fmt(SPEC["max_fe"]), "满功率 16,384 FE/t = 2× 火电 8,192 FE/t"),
        ("20 刻（1 s）· 满功率", "%s mB" % fmt(SPEC["max_h2"] * 20), "%s mB" % fmt(SPEC["max_o2"] * 20), "%s mB" % fmt(SPEC["max_water"] * 20), "%s FE" % fmt(SPEC["max_fe"] * 20), "每秒 327,680 FE"),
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
        ("满功率需氢（台数折算）", "2,048 mB/t ÷ 5 mB/t/台", "≈ 409.6 台电解池满速（或 409.6 台氯碱池副产）", "气体管网：单台 256 RPM 气泵 ≈ 128 mB/t → 满功率需 ≥16 路并联气泵 / 高压储罐阵列（高门槛，待实装实测）"),
        ("占地功率密度", "满功率 ÷ 非空气格", "16,384 ÷ %d = %.2f FE/t/格（火电 %.2f → %.1f×）" % (N_SOLID, SPEC["density_solid"], THERMAL["density_solid"], SPEC["density_solid"] / THERMAL["density_solid"]),
         "包围盒口径 %.2f vs %.2f FE/t/格（%.1f×）；7×3×4 统一暖瓷满铺平面底座 + 开放设备（非空气 %d / %d = %.1f%%、dz 只铺 y=0 22 格、dg 0 格）" % (SPEC["density_box"], THERMAL["density_box"], SPEC["density_box"] / THERMAL["density_box"], N_SOLID, N_TOTAL, 100.0 * N_SOLID / N_TOTAL)),
        ("副产水回收", "1 mB 水 / mB H₂", "满功率 2,048 mB/t；= 电解耗水 2,048 mB/t（1:1）", "水闭环：电解 500 水 → 电堆 500 水，净耗水 0；水满则停堆（不自动排空）"),
        ("副产氢路线（氯碱）", "500 H₂（副产）+ 250 O₂ → 4,000 FE", "H₂ 机会成本 ≈ 0（Cl₂ / NaOH 为主产品）", "副产氢消纳：把放空的 H₂ 变成电 + 水；这是本机最划算的用法（满功率 2,048 mB H₂/t ≈ 410 台氯碱池满速）"),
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
        ("尺寸（宽×高×深）", "13×9×6（x0..12 / y0..8 / z0..5）", "7×3×4 统一暖瓷满铺平面底座 + 开放设备（x0..6 / y0..2 / z0..3）"),
        ("包围盒格 / 非空气", "702 / 382", "%d / %d（非空气 %.1f%% / 空气 %d；y=0 满铺 28 格、dz 只铺 y=0 22 格、dg 0 格）" % (N_TOTAL, N_SOLID, 100.0 * N_SOLID / N_TOTAL, N_TOTAL - N_SOLID)),
        ("专属件", "v5s_tpu_* 12 件（库 14）", "v5s_fcp_* 15 件（核心 5 + 缓冲/冷却 4 + 散热器/调压器/放空筒/水罐/汇流箱/压缩机 6；每件只用 1 格，从 0 重制）"),
        ("端口", "4：CONTROLLER / ITEM_IN / FLUID_IN / FE", "6：CONTROLLER / GAS_H2 / GAS_O2 / FLUID_OUT / FE / STRESS"),
        ("输入", "物品燃料（煤 / 煤炭块…）+ 液体燃料 / 水（起烧扣 ceil(b/8) mB 水）", "H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率）；无需进水"),
        ("副产", "无（烟囱排烟）", "副产水 2,048 mB/t（可回送电解闭环）"),
        ("额定满功率", "8,192 FE/t（封顶；E 超出则拉长 d，总电量不变）", "16,384 FE/t（2× 火电）"),
        ("内部 FE 缓冲", "128,000 FE（满功率 15.6 刻）", "128,000 FE（满功率 7.8 刻）"),
        ("FE 端口", "machine_fe_port 朝东 (12,0,2)，maxExtract 8,192", "machine_fe_port 朝南 (6,0,3)，maxExtract 16,384"),
        ("效率 / 能量口径", "E = round(64,000 × (b/1600)^1.2)，S = 128，d = max(1, round(b/128))", "8 FE / mB H₂（= 电解制氢 12.8 FE/mB 的 62.5%）；1 单元 = 2 H₂ + 1 O₂ → 2 水 + 16 FE"),
        ("代表值", "煤 64,000 FE · 13 刻 · 4,923 FE/t · 200 水；煤炭块 1,014,332 FE · 125 刻 · 8,115 FE/t；岩浆 1,325,782 FE · 162 刻 · 8,184 FE/t", "满功率：H₂ 2,048 + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t；1 批电解氢氧 → 4,000 FE + 500 水（电解投入 6,400 FE）"),
        ("其他条件", "无应力、无气体口", "STRESS 128 SU（循环泵 / 压缩机 / 冷却泵）+ 2 个气口 + 液体出口"),
        ("占地功率密度", "8,192 ÷ 382 = %.2f FE/t/格（包围盒 %.2f）" % (THERMAL["density_solid"], THERMAL["density_box"]),
         "16,384 ÷ %d = %.2f FE/t/格（包围盒 %.2f）" % (N_SOLID, SPEC["density_solid"], SPEC["density_box"])),
        ("清洁度", "耗水 + 排烟", "无烟无固废；副产水 1:1 回收，可电解闭环"),
        ("定位", "前期到中期主力：吃料便宜、搭好就烧", "P3 清洁高效 / 储能调峰（往返 62.5%）/ 副产氢消纳"),
    ]
    T = ["<div class='rwrap'><table class='rtab' style='min-width:900px'>"
         "<tr><th>对比项</th><th>① 火力发电机组 <code>thermal_power_unit</code></th><th>② 氢氧燃料电池发电机组 <code>fuel_cell_plant</code></th></tr>"]
    for a, b, c in rows:
        T.append("<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (esc(a), b, c))
    T.append("</table></div>")
    return "".join(T)


# 追加样式（沿用旧预览暗色卡片风）
EXTRA_CSS = """
/* ── 氢氧燃料电池发电机组（从 0 重制）设计预览追加样式 ── */
.stats{grid-template-columns:repeat(auto-fit,minmax(185px,1fr))}
.stat .n.sm{font-size:19px;line-height:1.35}
.banner{margin:14px 0 0;padding:12px 16px;border-radius:10px;background:linear-gradient(90deg,#3a2412,#241a12);border:1px solid #8a5a2a;color:#ffd29a;font-size:14px;line-height:1.65}
.banner b{color:#ffb75e}
.banner code{font-family:Consolas,monospace;font-size:.94em;color:#ffe2b8;background:rgba(255,255,255,.06);padding:1px 5px;border-radius:3px}
.badge.live{color:#ffb75e;border-color:#8a5a2a;background:#2c1d10}
.badge.plan{color:#8fc0ee;border-color:#2f5a8a;background:#101c2a}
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
table.lgrid{border-collapse:separate;border-spacing:5px;min-width:1040px}
.lgrid th{font-size:11px;color:var(--dim);font-weight:600;padding:2px 4px;white-space:nowrap;text-align:center}
.lgrid th.rowh{text-align:right;padding-right:8px}
.lgrid td{vertical-align:top;padding:0}
.cell{min-width:96px;min-height:56px;border-radius:7px;padding:5px 7px;border:1px solid var(--line);background:#12171c;display:flex;flex-direction:column;gap:1px;overflow:hidden}
.cell .tk{font-family:Consolas,monospace;font-size:12px;color:var(--tx);white-space:nowrap}
.cell .zn{font-size:11px;color:var(--dim);white-space:nowrap}
.cell .fc{font-size:11px;color:var(--acc);font-weight:600;white-space:nowrap}
.cell.kit-porc{background:#1b1c17;border-color:#3b3a2e}
.cell.kit-steel{background:#141a1f;border-color:#2c3842}
.cell.sp{background:#10201f;border-color:#2f6f6c}
.cell.sp .tk{color:#7fd4cf}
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
.foot{margin-top:44px;border-top:1px solid var(--line);padding:16px 22px 34px;color:var(--dim);font-size:12px;text-align:center;line-height:1.7}
.faq dt{font-weight:700;color:var(--tx);margin-top:10px;font-size:13px}
.faq dd{margin:4px 0 0 0;color:var(--dim);font-size:12.5px;line-height:1.65}
.faq dd code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.warnbox{background:#241a14;border:1px solid #5a3a22;border-radius:8px;padding:10px 14px;color:#f0c9a2;font-size:12.5px;margin:10px 0;line-height:1.65}
.warnbox code{font-family:Consolas,monospace;color:#ffe2b8;background:rgba(255,255,255,.06);padding:0 4px;border-radius:2px}
.okbox{background:#12241c;border:1px solid #2f5a3a;border-radius:8px;padding:10px 14px;color:#bfe6c8;font-size:12.5px;margin:10px 0;line-height:1.65}
@media(max-width:1000px){.pgrid{grid-template-columns:1fr}}
@media(max-width:560px){.pcard .pbody{grid-template-columns:1fr}}
"""


def build_html(machine, SP, views, specials, report):
    st = report["stats"]
    pid_cnt = st["pid_cnt"]
    used_kit = [p for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0]
    used_kit_toks = " / ".join(p["token"] for p in used_kit)
    sp_cells = sum(pid_cnt.get(p["pid"], 0) for p in SP)
    kit_cells = sum(v for k, v in pid_cnt.items() if k in kit.PART)
    tc = token_counts(machine.get("layout", ""))
    SPART = {p["pid"]: p for p in SP}
    zh = machine.get("zh", MID)

    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>%s · 设计预览（尚未实装）</title><style>%s%s</style></head><body>"
             % (esc(TITLE), MP.CSS, EXTRA_CSS))

    # ── 页首 ──
    A.append(
        "<header><div class='wrap'><h1>机械动力：工法 · 新一系 · 氢氧燃料电池发电机组（从 0 重制 · 统一暖瓷满铺底座 + 开放设备） "
        "<span style='font-size:.72em;color:#93a0ad;font-family:Consolas,monospace'>fuel_cell_plant</span></h1>"
        "<div class='sub'>%s · 1 台（氢氧燃料电池发电机组 <code>fuel_cell_plant</code> · H₂ + O₂ → 水 + 电 · 比火力发电机组（8,192 FE/t）更高一级的清洁电站）· "
        "<b>7×3×4 统一暖瓷满铺平面底座 + 开放设备电站</b>（y=0 满铺 7×4 = 28 格整块暖瓷平面 → 后墙 H₂/O₂ 缓冲罐 + 增湿配气器 fh + H₂ 循环压缩机 cp + 电机 dy → 中排 bp 泵站 → fw 气水分离器 → fs+fu 中央 2 格高堆塔 → mp 母排 → fi 逆变柜 → FE 出电 + 副产水回收；前排板式散热器 rd + 空冷风扇 cf + 直流汇流箱 dc；顶部储罐顶帽 tc / 副产水储罐 wt / 调压器 pr / 排气放空筒 ex）· "
        "15 件专属件 <code>v5s_fcp_*</code>（每件只用 1 格、无同款重复堆叠）+ %d 种通用件（%s）· 只做设计预览（未改 src / 未构建 / 未部署 / 未 commit）</div>"
        "<div class='badges'><span class='badge live'>⚠ 设计预览 · 尚未实装</span>"
        "<span class='badge ok'>校验 0 错 0 警 · %d 非空气 / %d 空气</span>"
        "<span class='badge'>尺寸 7×3×4（x0..6 / y0..2 / z0..3 · 正面朝南）</span>"
        "<span class='badge'>模型盒子 %d · 几何分量 %d（悬空 %d）</span>"
        "<span class='badge'>专属件 15 种 / %d 格 · 通用件 %d 种 / %d 格</span>"
        "<span class='badge'>端口 6（双 GAS 口）· 满功率 16,384 FE/t · 缓冲 128,000 FE</span>"
        "<span class='badge'>研究节点 fuel_cell_power（建议 P3 r5）</span></div>"
        "<div class='banner'><span style='font-size:18px;line-height:1'>⚠</span><div><b>设计预览 · 尚未实装 · 从 0 重制（2026-12-29 第 4 版：统一满铺底座 + 每件专属件只用 1 格、无重复堆叠）</b> —— 7×3×4「统一暖瓷满铺平面底座 + 开放设备」："
        "y=0 底层 <b>7×4 = 28 格全部实铺、统一 <code>dz:porcelain</code></b>（22 格同饰面 dz 连纹成一整块平面 + 6 个接口 / 中控），不留空气洞；"
        "y=1 开放设备层（12 格）：后墙 <code>. cp:N h2:N fh:N o2:N dy .</code>，中排 <code>bp · 空气 · fw:N fs:N mp fi:N · 空气</code>，前排 <code>rd:N</code>（板式散热器）与 <code>dc:N</code>（直流汇流箱）；"
        "y=2 顶部设备层（6 格）：<code>tc:N</code> 储罐顶帽 / <code>wt:S</code> 副产水储罐 / <code>pr:N</code> 调压器 / <code>ex:N</code> 排气放空筒 / <code>fu:N</code> 电堆上段 / <code>cf:N</code> 空冷风扇 —— 六件各不相同、各落在一座设备顶上；"
        "不封顶、无 <code>dg</code>（0 格）；非空气 <b>%d / %d = %.1f%%</b>（空气 %d / %.1f%%；目标 52–62%%）；"
        "专属件共 15 件 <code>v5s_fcp_stack</code> / <code>stack_top</code> / <code>humidifier</code> / <code>separator</code> / <code>inverter</code> + <code>h2_tank</code> / <code>o2_tank</code> / <code>cooling_fan</code> / <code>tank_cap</code> + 新增 <code>radiator</code>（板式散热器）/ <code>regulator</code>（调压器）/ <code>exhaust</code>（排气放空筒）/ <code>water_tank</code>（副产水储罐）/ <code>dc_box</code>（直流汇流箱）/ <code>compressor</code>（氢气循环压缩机）；"
        "数值 / 运行逻辑不变（满功率 16,384 FE/t、FE 缓冲 128,000、应力 128 SU、8 状态、研究 P3 r5）。"
        "本页只做设计预览，不写入 <code>src</code> / 不构建 / 不部署 / 不 commit。</div></div>"
        "</div></header>"
        % (DATE, len(used_kit), used_kit_toks, st["n_solid"], st["total"] - st["n_solid"],
           st["n_boxes"], st["n_geo_components"], st.get("n_geo_floating", 0), sp_cells, len(used_kit), kit_cells,
           st["n_solid"], st["total"], 100.0 * st["n_solid"] / st["total"], st["total"] - st["n_solid"], 100.0 * (st["total"] - st["n_solid"]) / st["total"]))

    # ── 导航 ──
    A.append("<nav class='top'>"
             "<a href='#overview'>总览</a><a href='#render'>渲染</a><a href='#layers'>层图</a>"
             "<a href='#ports'>端口</a><a href='#parts'>专属件</a><a href='#kit'>通用件</a>"
             "<a href='#spec'>运行与配平</a><a href='#compare'>对比火电</a>"
             "<a href='#research'>研究节点</a><a href='#impl'>实装清单</a><a href='#faq'>取舍与问答</a>"
             "</nav><div class='wrap'>")

    # ── 一、总览 ──
    A.append("<h2 id='overview'>一、机器总览</h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>7×3×4</div><div class='l'>包围盒（x0..6 / y0..2 / z0..3 · 共 84 格）· 正面朝南 z=3 · 统一暖瓷满铺底座：y=0 28 格全部实铺（22 格 dz:porcelain 连纹成整块平面）、dz 只铺 y=0、dg 0 格</div></div>"
             "<div class='stat'><div class='n'>%d</div><div class='l'>非空气格（15 专属件 + %d 通用件 + 1 中控台 + 5 端口）· 空气 %d（%.1f%%）· 占比 %.1f%%（52–62%%）</div></div>"
             "<div class='stat'><div class='n'>%d</div><div class='l'>模型盒子（接触边 %d · 单连通 · 悬空 0）</div></div>"
             "<div class='stat'><div class='n'>15</div><div class='l'>专属件 <code>v5s_fcp_*</code>（核心 5：fs 电堆下 / fu 电堆上 / fh 增湿配气 / fw 气水分离 / fi 逆变柜；+ h2 H₂ 罐 / o2 O₂ 罐 / cf 空冷风扇 / tc 储罐顶帽 / rd 板式散热器 / pr 调压器 / ex 排气放空筒 / wt 副产水储罐 / dc 直流汇流箱 / cp 氢气循环压缩机）· 每件只用 1 格</div></div>"
             "<div class='stat'><div class='n'>6</div><div class='l'>端口（K · GAS_H2 · GAS_O2 · FLUID_OUT · FE · STRESS）· 全部外圈 y=0 · 最小曼哈顿距离 2</div></div>"
             "<div class='stat'><div class='n'>16,384 FE/t</div><div class='l'>满功率（2× 火电 8,192）· FE 缓冲 128,000 FE</div></div>"
             "<div class='stat'><div class='n sm'>H₂ 2,048 · O₂ 1,024 · 水 2,048 mB/t</div><div class='l'>满功率逐刻吞吐（2:1 化学计量）· 8 FE / mB H₂</div></div>"
             "<div class='stat'><div class='n'>62.5%%</div><div class='l'>电解闭环往返效率（6,400 → 4,000 FE/批，非永动机）· 水闭环</div></div>"
             "</div>" % (st["n_solid"], kit_cells, st["total"] - st["n_solid"], 100.0 * (st["total"] - st["n_solid"]) / st["total"],
                         100.0 * st["n_solid"] / st["total"], st["n_boxes"], st["n_edges"]))
    A.append("<div class='principles' style='margin-top:10px'>"
             "<div class='pr'><b>一句话定位：</b>%s</div>"
             "<div class='pr'><b>签名：</b>%s</div>"
             "<div class='pr'><b>主色：</b>%s</div>"
             "<div class='pr'><b>边界：</b>只吃 H₂ + O₂（2:1），只出 FE + 水（水可回收）；不烧煤、不烧油、无烟囱。"
             "不是永动机：电解水制氢 12.8 FE/mB H₂，本机只放回 8 FE/mB H₂（62.5%% 往返）；"
             "它的价值在「副产氢消纳 / 电→氢→电储能 / 比火电高一倍的清洁功率」，而不是凭空造电。与火电互不依赖（都用 <code>machine_fe_port</code> 出电）。</div>"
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
             "渲染器：<code>_shared/render.py</code>（与其它新一系套件同一套体素渲染器，同一 <code>parts.py</code> 真相源）。</div>")

    # ── 三、层图 ──
    A.append("<h2 id='layers'>三、层图与布局 <span class='hsub'>7×3×4 · 自 machine.json layout 生成 · %d 非空气 / %d 空气（非空气占 %.1f%% · 52–62%% 目标区间 · 统一暖瓷满铺平面底座 + 开放设备）</span></h2>"
             % (N_SOLID, N_TOTAL - N_SOLID, 100.0 * N_SOLID / N_TOTAL))
    layers = RD.parse_grid(machine["layout"])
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
                 "<span class='lg'><i style='background:#10201f;border:1px solid #2f6f6c'></i>专属件 v5s_fcp_* ×15（fs/fu/fh/fw/fi + h2/o2/cf/tc + rd/pr/ex/wt/dc/cp · 每件只用 1 格）</span>"
                 "<span class='lg'><i style='background:#1b1c17;border:1px solid #3b3a2e'></i>通用件 · 暖瓷饰面（dz:porcelain，y=0 整层统一满铺 + fi 暖瓷柜体）</span>"
                 "<span class='lg'><i style='background:#141a1f;border:1px solid #2c3842'></i>通用件 · 钢灰（bp 泵站 / dy 电机 / mp 母排，各 1 格）</span>"
                 "<span class='lg'>箭头 = 朝向（↑ 北 / → 东 / ↓ 南 / ← 西）</span>"
                 "<span class='lg'>专属件 :N = 正面朝南（不旋转）；wt:S 转 180° 水位窗朝北</span>"
                 "</div></div>"
                 % (esc(title), desc, layer_table(layers, y, cellfn)))
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 1 · 氢氧燃料电池发电机组 y=0 满铺平面底座层俯视平面（北在上，z=0 北/后 → z=3 南/前；x=0 西 → x=6 东）——7×4 = 28 格全部实铺、统一暖瓷 dz:porcelain（22 格 dz 连纹成一整块平面 + 6 接口/中控），6 个端口 / 中控全部嵌在外圈 y=0 并朝外；下方色带为上方 y=1 中排设备带（bp → 散热器 rd → fw → 电堆塔 fs+fu → mp → fi / 汇流箱 dc）。</div></div>" % svg_plan(machine["layout"]))
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 2 · 工艺流程（三路制氢 → 储气罐 → 燃料电池堆塔 fs+fu → FE 出电 + 副产水回电解闭环）；「2 H₂ + O₂ → 2 H₂O + 电」，8 FE / mB H₂。</div></div>" % svg_flow())
    A.append("<h3 style='margin-top:14px'>建造材料清单（按 layout token 计格）</h3>")
    A.append(build_material_table(machine, report))

    # ── 四、端口表 ──
    A.append("<h2 id='ports'>四、端口表 <span class='hsub'>6 个接口（坐标 (x,y,z) · facing）· 两两不相邻（最小曼哈顿距离 2）</span></h2>")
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
             "本套件 <code>_shared/render.py</code> 允许同一台机器有两格 GAS（<code>GAS_H2</code> / <code>GAS_O2</code> 两个 layout token，都映射到 <code>GAS</code> 角色），其余校验不变。"
             "FE 为 <code>machine_fe_port</code> 纯输出（<code>maxReceive=0</code>、<code>maxExtract=16,384</code>）；FLUID_OUT 为 <code>machine_fluid_port</code> 的 <code>FLUID_OUT</code> 角色（<code>minecraft:water</code>）；"
             "STRESS 为 <code>machine_stress_port</code>（128 SU）。坐标 / 朝向与 <code>machine.json</code> / summary.json <code>stats.roles</code> 逐项核对一致。</p>")

    # ── 五、专属件 ──
    A.append("<h2 id='parts'>五、15 件专属件（核心 5 + 缓冲/冷却 4 + 本次新增 6；每件只用 1 格） <span class='hsub'>v5s_fcp_* · 全部 facing=\"4\" / 布局 :N 正面朝南（wt:S 转 180° 水位窗朝北）· 贴图按绝对面投影 · %d 格</span></h2>" % sp_cells)
    A.append("<div class='warnbox'><b>15 件专属件（每件全新 pid / token / 盒表 / 每面 16×16 独立手绘贴图，互不复制/拉伸；布局每件只用 1 格、绝不并排或竖叠同款）：</b>"
             "核心 5 件：<code>v5s_fcp_stack</code> 燃料电池堆·下（<code>fs</code>）· <code>v5s_fcp_stack_top</code> 燃料电池堆·上（<code>fu</code>）· "
             "<code>v5s_fcp_humidifier</code> 增湿配气器（<code>fh</code>）· <code>v5s_fcp_separator</code> 气水分离器（<code>fw</code>）· "
             "<code>v5s_fcp_inverter</code> 逆变控制柜（<code>fi</code>）；缓冲 / 冷却 4 件：<code>v5s_fcp_h2_tank</code> H₂ 缓冲罐（<code>h2</code>）· "
             "<code>v5s_fcp_o2_tank</code> O₂ 缓冲罐（<code>o2</code>）· <code>v5s_fcp_cooling_fan</code> 空冷散热风扇（<code>cf</code>）· "
             "<code>v5s_fcp_tank_cap</code> 储罐顶帽（<code>tc</code>）；本次新增 6 件：<code>v5s_fcp_radiator</code> 板式散热器（<code>rd</code>）· "
             "<code>v5s_fcp_regulator</code> 调压器（<code>pr</code>）· <code>v5s_fcp_exhaust</code> 排气放空筒（<code>ex</code>）· "
             "<code>v5s_fcp_water_tank</code> 副产水储罐（<code>wt</code>）· <code>v5s_fcp_dc_box</code> 直流汇流箱（<code>dc</code>）· "
             "<code>v5s_fcp_compressor</code> 氢气循环压缩机（<code>cp</code>）。全部按「南面 = 正面」建模，布局以 <code>:N</code>（facing 0，不旋转）摆放使正面朝世界南面（z=3）；"
             "副产水储罐 <code>wt:S</code> 转 180° 使水位窗朝北（背面可见）。</div>")
    A.append("<div class='pgrid'>")
    for sp in specials:
        p2 = sp["part"]
        pid = p2["pid"]
        cnt = pid_cnt.get(pid, 0)
        bzh = SPECIAL_BOX_ZH.get(pid, [])
        boxes = " · ".join("(%d,%d,%d)-(%d,%d,%d)%s" % (b[0], b[1], b[2], b[3], b[4], b[5],
                                                       (" " + bzh[i]) if i < len(bzh) else "")
                           for i, b in enumerate(p2["boxes"]))
        A.append(
            "<div class='pcard'><div class='phd'><h3>%s <span class='id'>%s</span></h3>"
            "<div class='tags'><span class='pill'>pid <b>%s</b></span><span class='pill'>token <b>%s</b></span>"
            "<span class='pill'>方块 id <b>%s</b></span><span class='pill'>%d 盒</span><span class='pill'>布局用量 <b>%d</b> 格</span></div></div>"
            "<div class='pbody'><div class='col'>%s<div class='cap'>3D 单件（az=45° el=26°）· 正面朝南</div></div>"
            "<div><div class='pdesc'><b>%s</b> · %s<br>%s</div><div class='boxes'>盒表：%s</div>"
            "<div class='pal'>配色：暖瓷 porcelain<span class='sw' style='background:#d3c8aa'></span>"
            "钢灰 steel<span class='sw' style='background:#8f9488'></span>"
            "紫铜 copper<span class='sw' style='background:#cf8353'></span>"
            "石墨 graphite<span class='sw' style='background:#545f6c'></span>"
            "蓝青玻璃 gblue<span class='sw' style='background:#417a98'></span>"
            "氢青 H₂<span class='sw' style='background:#a9e6e8'></span>"
            "氧蓝 O₂<span class='sw' style='background:#7fb8e8'></span>（每面独立手绘 · 每面 3–7 色 · 无连纹）</div></div></div>"
            "<div class='pfaces'>%s<div class='cap'>六面 16×16 贴图（按 北 · 东 · 南 / 西 · 上 · 下 排列；16px 原图 NEAREST 放大 6×；六面互不雷同、无复制 / 旋转 / 镜像）</div></div></div>"
            % (esc(p2.get("zh", pid)), esc(p2.get("en", "")), esc(pid), esc(p2["token"]), esc(SPECIAL_BLOCK[pid]),
               len(p2["boxes"]), cnt,
               img_tag(img_data(sp["img3d"], quality=85), "%s 3D 单件" % p2.get("zh", pid)),
               esc(p2.get("zh", pid)), esc(p2.get("en", "")), esc(p2.get("desc", "")), esc(boxes),
               img_tag(img_data(sp["faces"], fmt="PNG"), "%s 六面贴图" % p2.get("zh", pid))))
    A.append("</div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>朝向约定：十五件均 <code>facing=\"4\"</code>（4 向盒体），布局以 <code>:N</code> 摆放（facing 0 = 不旋转，正面朝世界南）；<code>wt:S</code> 转 180° 使副产水储罐水位窗朝北。"
             "特殊件贴图由渲染器按<b>局部面 → 世界面</b>随盒体一起投影，与 <code>parts.py</code> 的 <code>SPECIAL</code> 表 / summary.json <code>special_parts</code> 逐项一致；每面 3–7 色、无孤立像素、六面不雷同、maxch ≤238，已过 <code>audit_grid</code> 与「六面不雷同」校验。</p>")

    # ── 六、通用件图鉴 ──
    A.append("<h2 id='kit'>六、新通用机件图鉴（19 件 · 本机用到 %d 件）</h2>" % len(used_kit))
    used_flat = []
    for p2 in used_kit:
        for tok, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0])):
            if tok.split(":")[0] == p2["token"]:
                pt = pretty_tok(tok)
                used_flat.append("<code>%s</code> %s×%d" % (pt, tok_zh(pt), n))
    A.append("<p style='color:var(--dim);font-size:12.5px'>本机用到的 %d 种通用件（按「基础件+饰面」计格）："
             % len(used_kit) + "、".join(used_flat)
             + "（<code>dz</code> 统一暖瓷 <code>:porcelain</code> 满铺底座；<code>bp</code> 泵站 / <code>dy</code> 电机 / <code>mp</code> 母排各 1 格）。"
             "其余 %d 件为同套件图鉴（未在本机使用）。</p>" % (19 - len(used_kit)))
    A.append("<div class='kgal'>%s</div>" % MP.kit_gallery())

    # ── 七、运行规格与配平 ──
    A.append("<h2 id='spec'>七、运行规格、状态机与配平 <span class='hsub'>冻结数值（与旧预览一致）</span></h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>16,384 FE/t</div><div class='l'>满功率 = 1,024 电堆单元/t × 16 FE（= 2× 火电 8,192）· 最大输出 16,384 FE/t</div></div>"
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
             "每刻先算 <code>u = min(1,024, FE 余量 // 16, H₂ 罐 // 2, O₂ 罐, 水罐余量 // 2)</code>；"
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
    for code, zh_s, cond, act in STATES:
        A.append("<tr><td><code>%s</code></td><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (esc(code), esc(zh_s), esc(cond), esc(act)))
    A.append("</table></div>")
    A.append("<h3 style='margin-top:14px'>配平算式表（每刻 / 每 20 刻 / 每批）</h3>")
    A.append(build_spec_tables())
    A.append("<h3 style='margin-top:14px'>净能量回报与制氢成本</h3>")
    A.append(build_balance_table())
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 4 · 能量账：电解水投入 6,400 FE → 电堆放回 4,000 FE（62.5%%，净 −2,400 FE/批）；水 500 mB 回电解闭环（净耗水 0）；每 1,000 mB H₂ 口径下与直接烧煤 / 蒸汽重整对照。</div></div>" % svg_balance())
    A.append("<h3 style='margin-top:14px'>氢气 / 氧气来源（读自已实装配方）</h3>")
    A.append(build_h2_sources_table())

    # ── 八、与火电对比 ──
    A.append("<h2 id='compare'>八、与火力发电机组对比（更高级在哪）</h2>")
    A.append(build_compare_table())
    A.append("<div class='okbox'><b>结论：</b>燃料电池（7×3×4 统一暖瓷满铺平面底座 + 开放设备）把单机功率翻倍到 16,384 FE/t、占地 %d 非空气格（占包围盒 %.1f%%，功率密度 %.2f FE/t/格，%.1f× 火电；y=0 满铺 28 格统一 dz:porcelain、dz 只铺 y=0 22 格、dg 0 格）、不烧煤不排烟、副产水可回电解闭环；"
             "代价是要 H₂/O₂ 基础设施、128 SU 应力与 62.5%% 的电解往返效率。它不是「免费电」，而是比火电更高一级的<b>清洁高效电站 / 储能调峰 / 副产氢消纳</b>。</div>"
             % (N_SOLID, 100.0 * N_SOLID / N_TOTAL, SPEC["density_solid"], SPEC["density_solid"] / THERMAL["density_solid"]))

    # ── 九、研究节点 ──
    A.append("<h2 id='research'>九、研究节点 <span class='hsub'>新增 fuel_cell_power · gas 分支 · P3 r5（建议）</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 5 · 研究树局部：thermal_power + steam_reformer + cryo_air_tower + electrolysis → fuel_cell_power（P3 r5 · 12 卡 / 16,000 FE / 120 s）解锁本机。</div></div>" % svg_research_local())
    A.append("<div class='rwrap'><table class='rtab' style='min-width:760px'>"
             "<tr><th>节点</th><th>阶段 / 阶</th><th>分支</th><th>成本</th><th>前置</th><th>解锁（与本机相关）</th></tr>")
    A.append("<tr><td><code>thermal_power</code></td><td>P2 r3</td><td>metal</td><td>8 卡 / 8,000 FE / 75 s</td><td><code>melting_furnace</code>、<code>chemical_engineering</code>、<code>organic_chemicals</code></td><td>火力发电机组（已实装；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>steam_reformer</code></td><td>P1 r2</td><td>gas</td><td>6 卡 / 6,000 FE / 60 s</td><td><code>arc_smelting</code>、<code>electrolysis</code>、<code>chemical_engineering</code>、<code>organic_chemicals</code>、<code>gas_mixer</code>、<code>roasting_kiln</code></td><td>蒸汽重整炉（制 H₂/CO；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>cryo_air_tower</code></td><td>P1 r2</td><td>gas</td><td>6 卡 / 6,000 FE / 60 s</td><td><code>electrolysis</code>、<code>chemical_engineering</code>、<code>atmosphere_collector</code>、<code>organic_chemicals</code></td><td>深冷空分塔（O₂ 分离；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>electrolysis</code></td><td>P0 r1</td><td>chem</td><td>4 卡 / 4,000 FE / 45 s</td><td><code>basic_computing</code></td><td>电解池（电解水 2:1 产 H₂/O₂；本节点前置之一）</td></tr>")
    A.append("<tr><td><code>fuel_cell_power</code> ★</td><td><b>P3 r5</b></td><td>gas</td><td><b>12 卡 / 16,000 FE / 120 s</b></td><td><code>thermal_power</code>、<code>steam_reformer</code>、<code>cryo_air_tower</code>、<code>electrolysis</code></td>"
             "<td><b>氢氧燃料电池发电机组（中控台 machine_console_fuel_cell_plant + 15 件 v5s_fcp_* 专属件 + 蓝图 / 手册条目）</b></td></tr>")
    A.append("</table></div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>说明：<code>MACHINE_STAGE['fuel_cell_plant'] = 'P3'</code>；<code>unlock.machine = fuel_cell_plant</code>、<code>unlock.console = craft_machine_console_fuel_cell_plant</code>（建议）。"
             "样件复用 <code>unit_operations:graphite_electrode</code>（石墨电极 / 双极板材料），不新增物品。"
             "树总量 61 → 62（只加本机节点）；阶段 / 阶 / 成本均不早于、不便宜于任何前置（已按 <code>STAGE_ORDER</code> 与 RANK_COST 自检）。</p>")

    # ── 十、实装落点与验证清单 ──
    A.append("<h2 id='impl'>十、实装落点与验证清单 <span class='hsub'>待拍板后再实装</span></h2>")
    A.append("<div class='warnbox'><b>当前状态：尚未实装。</b> 本节是拍板后的施工清单：氢氧燃料电池发电机组（7×3×4 统一暖瓷满铺平面底座 + 开放设备）、15 件专属件、中控台、研究节点、蓝图均未落入 <code>src/</code>；"
             "本套件只提供设计真相源（<code>_work/fuel_cell_plant/machine.json</code> + <code>parts.py</code>）与预览。"
             "<code>工具/v5_textures.py</code> 未改动：本套件目录不在其 <code>SPECIAL_BASES</code> 列表里，不会被正式生成器扫到；拍板实装时再把它加入 <code>SPECIAL_BASES</code>（或先加 <code>EXCLUDE_WORK</code>）。</div>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>待实装文件（建议）</b><ul class='chk'>"
             "<li><code>multiblock/FuelCellPlantSpec.java</code> —— <code>MachineSpec</code> 登记进 <code>MachineSpecs.ALL</code>（7×3×4 布局 / 6 端口反查 / 蓝图共用；两格 GAS 均 <code>machine_gas_port</code>，构造期不冲突）</li>"
             "<li><code>block/FuelCellPlantConsoleBlock.java</code> —— <code>machine_console_fuel_cell_plant</code></li>"
             "<li><code>blockentity/FuelCellPlantBlockEntity.java</code> —— <code>MultiblockController</code> + <code>ContainerData</code> + <code>IHaveGoggleInformation</code>；"
             "H₂ 罐 32,000 mB / O₂ 罐 16,000 mB / 水罐 32,000 mB / FE 128,000 FE；纯门：<code>FE</code> 只出不进（<code>maxExtract=16,384</code>、<code>maxReceive=0</code>）；"
             "<b>双 GAS 口按端口格号分罐</b>：<code>getGasPortCapability(int portCell)</code> 或按世界端口位置区分 H₂ 口 / O₂ 口（H₂ 口 fill 只进 H₂ 罐、drain 恒空；O₂ 口同理）</li>"
             "<li><code>menu/FuelCellPlantMenu.java</code> + <code>client/FuelCellPlantScreen.java</code>（三罐 + FE 缓冲 + 功率/效率 + 应力 RPM + 状态灯；沿用通用机器面板模板）</li>"
             "<li>注册：<code>ModV5Blocks</code> 追加 15 个 <code>v5s_fcp_*</code>（v5s_fcp_stack / v5s_fcp_stack_top / v5s_fcp_humidifier / v5s_fcp_separator / v5s_fcp_inverter / v5s_fcp_h2_tank / v5s_fcp_o2_tank / v5s_fcp_cooling_fan / v5s_fcp_tank_cap / v5s_fcp_radiator / v5s_fcp_regulator / v5s_fcp_exhaust / v5s_fcp_water_tank / v5s_fcp_dc_box / v5s_fcp_compressor）；<code>ModBlockCapabilities</code> 气体口 / 流体口 / FE 口分派各加 <code>FuelCellPlantBlockEntity</code> 分支（气体口分支要用 <code>found.portCell()</code>）；<code>ModCreativeTabs</code>；<code>ClientSetup</code>（Screen）</li>"
             "</ul></div>"
             "<div class='pr'><b>资源与数据</b><ul class='chk'>"
             "<li>15 件专属件方块状态 / 模型 / 贴图（<code>parts.py</code> 手绘贴图 + 盒表 → 生成器，与 <code>V5Shapes</code> 盒表一致；每面 3–7 色、无孤立像素、六面不雷同）</li>"
             "<li>中控台合成配方 <code>craft_machine_console_fuel_cell_plant</code>（建议：与火电中控台同形，换 15 件专属件 / 石墨双极板材料，数值待定）</li>"
             "<li>lang zh/en、掉落表、JEI 机器页（复用既有 <code>machine_recipe</code> / 机器展示类目）、手册新一页含本机一栏</li>"
             "<li>蓝图「氢氧燃料电池发电机组蓝图.nbt」（<code>gen_blueprint_gas.py</code> 蓝图安装表 +1）</li>"
             "</ul></div>"
             "<div class='pr'><b>研究门禁收口（<code>工具/research_tree_data.py</code>）</b><ul class='chk'>"
             "<li><code>NODE_DEFS</code> 追加 <code>fuel_cell_power</code>（gas · P3 · rank 5 · 12 卡 / 16,000 FE / 120 s · 前置 thermal_power / steam_reformer / cryo_air_tower / electrolysis · 样件 graphite_electrode · machine fuel_cell_plant）</li>"
             "<li><code>MACHINE_STAGE['fuel_cell_plant'] = 'P3'</code>；<code>MACHINE_CONSOLE_RID['fuel_cell_plant'] = 'craft_machine_console_fuel_cell_plant'</code>；<code>MACHINE_SPEC['fuel_cell_plant'] = (%d, %d, 0)</code></li>"
             "<li><code>ResearchUiLayout.NODE_COUNT</code> 61 → 62（+1）；重跑 <code>gen_research_tree.py</code> / <code>reachability.py</code>（拓扑校验、0 阻塞）</li>"
             "</ul></div>"
             "<div class='pr'><b>验证清单（实装后跑）</b><ul class='chk'>"
             "<li>静态校验：<code>check_model_solid</code> / <code>check_model_faces</code> / <code>check_blockstates</code> / <code>check_lang_keys</code> / <code>check_blueprint_installer</code>；<code>check_energy_sink.py --selftest</code>（<code>machine_fe_port</code> 纯输出 <code>maxReceive=0</code> 属受控豁免）</li>"
             "<li>研究：<code>audit.py</code> / <code>reachability.py</code>（62 节点、0 阻塞）</li>"
             "<li>构造冒烟：FuelCellPlantSpec（两格 GAS 不冲突）+ ConsoleBlock + BE + Menu/Screen；15 个 <code>v5s_fcp_*</code> 注册与世界渲染</li>"
             "<li>实机手测：7×3×4 成型（缺格 / 多格 / 错向）；6 端口朝向与端口反查（H₂ 口 / O₂ 口分别反查同一控制器并区分罐）；"
             "H₂/O₂ 只收对应纯气、拒混合气；u = min(...) 逐刻配平（2,048 H₂ + 1,024 O₂ → 2,048 水 + 16,384 FE / 刻，整数无漂移）；"
             "缺氢 / 缺氧 / 水满 / FE 满 / 应力不足停堆与恢复；FE 缓冲只出不进；水回电解池闭环（6,400 → 4,000 FE）；蓝图放置；JEI；手册</li>"
             "<li>性能：16,384 FE/t 输出需 4 面 CA 大连接器（4×5,000 = 20,000）；满功率 2,048 mB/t H₂ 的气管吞吐（≈410 台电解池 / ≥16 路并联气泵 / 储气罐直连）实测</li>"
             "</ul></div>"
             "</div>" % (N_SOLID, N_TOTAL - N_SOLID))

    # ── 十一、设计取舍 / 问答 ──
    A.append("<h2 id='faq'>十一、设计取舍与常见问答</h2>")
    A.append("<dl class='faq'>"
             "<dt>Q1：为什么满功率 16,384 FE/t 却只给 8 FE / mB H₂？</dt>"
             "<dd>电解水已实装：500 mB 水 + 6,400 FE（100 刻 × 64 FE/t）→ 500 H₂ + 250 O₂，即 12.8 FE / mB H₂。若燃料电池给出高于 12.8 FE / mB H₂，玩家用「电解池 → 燃料电池」就能凭空刷电。"
             "取 PEMFC 实际电平 60%% 左右 → 8 FE / mB H₂（62.5%% 往返），既避免永动机，又让 16,384 FE/t 的额定功率站得住——只要你有足够的氢。</dd>"
             "<dt>Q2：那满功率 2,048 mB H₂/t 是不是太吃气？</dt>"
             "<dd>是重工业级：≈ 409.6 台电解池满速（每台 5 mB/t H₂），或 409.6 台氯碱池副产。单台 256 RPM 气泵管网限速约 128 mB/t，满功率需 ≥16 路并联气泵或高压储罐阵列直连；"
             "设计上允许按可用气量部分功率运行（u &lt; 1,024）。若拍板认为过重，可下调额定（如 8,192 FE/t → 1,024 mB H₂/t）或调整产氢配方；本页数值为设计值、待拍板。</dd>"
             "<dt>Q3：为什么是两个 <code>machine_gas_port</code> 而不是一个新方块？</dt>"
             "<dd>源码里只有 <code>machine_gas_port</code> 一种气体口（<code>MachineRole.GAS</code>），且 <code>MachineSpec</code> 只对已实现端口（ITEM/FE/STRESS）强制唯一，GAS 可多格；<code>GasPortRefresh</code> 也按全部 GAS 格刷新。"
             "现有气体机器只用了单气口，能力分派按控制器类型；新 BE 增加分支并接收 <code>found.portCell()</code> 即可区分 H₂ 口 / O₂ 口。复用既有方块，不新增端口方块。</dd>"
             "<dt>Q4：水为什么是 FLUID_OUT 而不是循环回内部？</dt>"
             "<dd>副产水必须看得见、能接走：BE 内部有 32,000 mB 水罐，满则「水满」停堆；玩家可把 FLUID_OUT 接到电解池或水罐，实现「电解水 → 燃料电池 → 水 → 电解」闭环（净耗水 0，净耗电 37.5%%）。</dd>"
             "<dt>Q5：和火电比到底「高级」在哪？</dt>"
             "<dd>① 单机 16,384 vs 8,192 FE/t（2×）；② 功率密度 %.2f vs %.2f FE/t/非空气格（包围盒 %.1f vs %.1f；7×3×4 统一暖瓷满铺底座 + 开放设备 %d 非空气格 / %d = %.1f%%、y=0 满铺 28 格同一饰面、dz 只铺 y=0 22 格、dg 0 格）；③ 清洁（无烟无固废，水闭环）；④ 是「储能 / 调峰 / 副产氢消纳」装置，接 9 档电池可削峰填谷；⑤ 研究更晚（P3 r5 vs P2 r3），要气体化工链支撑。</dd>"
             "<dt>Q6：为什么是这个「统一暖瓷满铺底座 + 开放设备」的形态？</dt>"
             "<dd>y=0 底层做全且统一：7×4 = 28 格全部实铺、统一 <code>dz:porcelain</code>（22 格同饰面 dz 连纹成一整块平面 + 6 接口 / 中控），不留空气洞；"
             "上层所有格子都是有明确功能的 PEMFC 电站设备，且<b>每件专属件只用 1 格、绝不并排或竖叠同款</b>：后墙气源侧 = H₂ 缓冲罐 h2 / 增湿配气器 fh / O₂ 缓冲罐 o2 + H₂ 循环压缩机 cp + 压缩机电机 dy；"
             "中排 = bp 泵站（STRESS 口上）/ fw 气水分离器 / 中央 fs+fu 2 格高电堆塔 / mp 铜母排 / fi 逆变柜；前排 = 板式散热器 rd（顶叠空冷风扇 cf）+ 直流汇流箱 dc；"
             "顶部 6 件各不相同、各落在一座设备顶上（tc 储罐顶帽 / wt 副产水储罐 / pr 调压器 / ex 排气放空筒 / fu 电堆上段 / cf 空冷风扇）。"
             "自西向东一条清晰的「应力 → 储气缓冲 → 增湿配气 → 电堆 → 气水分离 → 母排 → 逆变 → 出电」能源流；不封顶、dg 0 格，包围盒 7×3×4（84 格），非空气 %d / %d = %.1f%%。"
             "15 件专属件按「南面 = 正面」建模，:N 正面朝南；wt:S 转 180° 让副产水储罐水位窗朝北可见。</dd>"
             "<dt>Q7：和创想附加的电池 / CA 连接器怎么衔接？</dt>"
             "<dd>燃料电池 16,384 FE/t 需 4 面 CA 大连接器（4×5,000 = 20,000），火电 8,192 需 2 面（10,000）。储能侧工法 9 档电池（T0 512,000 FE → T8 131,072,000 FE；T8 充 65,536 / 放 262,144 FE/t，1:1 无损）自 T3 起容量与功率双超 CA 蓄能块（2M FE / 5,000 FE/t）。</dd>"
             "</dl>" % (SPEC["density_solid"], THERMAL["density_solid"], SPEC["density_box"], THERMAL["density_box"],
                        N_SOLID, N_TOTAL, 100.0 * N_SOLID / N_TOTAL, N_SOLID, N_TOTAL, 100.0 * N_SOLID / N_TOTAL))

    A.append("<div class='foot'>机械动力：工法 · 新一系 · 氢氧燃料电池发电机组（从 0 重制）设计预览（%s）· 仅设计预览，未实装<br>"
             "生成器：<code>预览/新一系-氢氧燃料电池-20261229/gen_index.py</code> · 单文件离线（全部图片 base64 内嵌，0 外链）· "
             "数据来源：<code>src/main/resources/data/unit_operations/recipe/</code>（electrolysis_water / chlor_alkali / gas_reform_* / gas_air_collect）、"
             "<code>ThermalPowerBalance.java</code>、<code>ThermalPowerSpec.java</code>、<code>MachineSpec.java</code>、<code>预览/储能电池-20261229/设计.md</code> · "
             "<code>_work/fuel_cell_plant/machine.json</code> + <code>parts.py</code></div>" % DATE)
    A.append("</div>")
    A.append("<script>document.querySelectorAll('nav.top a').forEach(a=>a.addEventListener('click',e=>{var t=document.querySelector(a.getAttribute('href'));if(t){e.preventDefault();t.scrollIntoView({behavior:'smooth'});}}));</script>")
    A.append("</body></html>")
    return "\n".join(A)


# ═══════════════════════════════════════════════════════════════════════════
# 设计说明（design.md）
# ═══════════════════════════════════════════════════════════════════════════
DESIGN_MD = """# 氢氧燃料电池发电机组 `fuel_cell_plant` · 设计说明（从 0 重制 · 统一暖瓷满铺底座 + 开放设备 7×3×4）

> 设计预览 · 尚未实装。数值为冻结设计值（与旧预览一致）。2026-12-29 从 0 重制 + 第 4 版返工：7×3×4「统一暖瓷满铺平面底座 + 开放设备」——**每件专属件只用 1 格、绝不同款重复或竖叠**；共 15 件专属件（核心 5 件 + 缓冲 / 冷却 4 件 + 本次新增 6 件：板式散热器 / 调压器 / 排气放空筒 / 副产水储罐 / 直流汇流箱 / 氢气循环压缩机），通用件仅 dz / bp / mp / dy。

## 一、一句话定位

比火力发电机组（`thermal_power_unit`，13×9×6，最高 8,192 FE/t）更高一级的清洁电站：7×3×4 统一暖瓷满铺平面底座 + 开放设备机组（正面朝南 z=3），
吃 **H₂ + O₂（2:1 化学计量）** 产 **FE + 水**（PEMFC 质子交换膜燃料电池），
**满功率 16,384 FE/t（2× 火电 8,192）**、FE 缓冲 128,000 FE、副产水 1:1 回收（可回送电解池闭环）。

## 二、签名剪影

- **7×3×4 「统一暖瓷满铺底座 + 开放设备」**（x0..6 / y0..2 / z0..3，正面 z=3 朝南；非空气 46 / 84 = 54.8%，空气 38 / 45.2%，dg 0 格）：
  - **满铺平面底座（y=0，28 格全实格、统一 `dz:porcelain`）**：底层 7×4 一整块暖瓷平面铺满——22 格同饰面 `dz:porcelain` 连纹成一整块平面 + 6 个接口 / 中控（K · GAS_H2 · GAS_O2 · FLUID_OUT · FE · STRESS），不留任何空气洞；dz 只铺在 y=0。
  - **后墙气源侧（z=0）**：y=1 `. cp:N h2:N fh:N o2:N dy .`——H₂ 循环压缩机 `cp`（(1,1,0)）· H₂ 缓冲罐 `h2`（压在 GAS_H2 上方，氢青识别带 + 正面压力表）· 增湿配气器 `fh`（双筒双表）· O₂ 缓冲罐 `o2`（压在 GAS_O2 上方，氧蓝识别带 + 压力表盘 + 东侧阀座）· 压缩机电机 `dy`（(5,1,0)，出轴朝西接 o2 东阀座）。y=2：`(2,2,0) tc:N` 储罐顶帽（落在 h2 顶出气短管上）· `(3,2,0) wt:S` 副产水储罐（落在 fh 顶，转 180° 水位窗朝北）· `(4,2,0) pr:N` 调压器（落在 o2 顶出气短管上，双膜头调压腔 + 正面压力表）。
  - **中排工艺线（z=1）**：y=1 `bp · 空气 · fw:N · fs:N · mp · fi:N · 空气`——`bp` 泵站压在 STRESS 口上 · `fw` 气水分离器（东短管接电堆西侧短管，正面蓝青水位窗）· 中央 `fs` 电堆下段 · `mp` 铜母排（接电堆东侧铜母排耳 → 逆变柜）· `fi` 逆变柜（正对 FE 口）。y=2：`(2,2,1) ex:N` 排气放空筒（落在 fw 顶部放空短管上，百叶筒身 + 防雨帽）· `(3,2,1) fu:N` 电堆上段（与 fs 组成 2 格高中央堆塔）。
  - **前排（z=2）**：y=1 `(1,1,2) rd:N` 板式散热器（正面水平翅片 + 西侧铜手轮）· `(6,1,2) dc:N` 直流汇流箱（正面断路器 / 铜汇流排 / 指示灯）；y=2 `(1,2,2) cf:N` 空冷散热风扇（落在 rd 顶部出风筒上，正面圆形风扇护罩）。
  - **不封顶、dg 0 格**：y=1 共 12 格、y=2 共 6 格——全部为功能设备；15 件专属件各只用 1 格、通用件仅 dz 22 + bp 1 + mp 1 + dy 1，无任何同款重复堆叠。
- **自西向东的能源流**：STRESS 应力 / bp 泵 → H₂ / O₂ 缓冲罐（h2 / o2）→ 增湿配气 fh（顶副产水罐 wt）→ 中央 fs+fu 堆塔 → fw 气水分离（顶排气放空筒 ex）→ 东侧 mp 铜母排 → fi 逆变柜 → 直流汇流箱 dc → FE 出电；副产水经 fw → 南侧 FLUID_OUT 出；板式散热器 rd + 空冷风扇 cf 为电堆散热，氢气循环压缩机 cp + 电机 dy 驱动气源增压。
- **正面 z=3**：y=0 水口 · dz · dz · 中控台 K · dz · dz · FE 口；y=1 泵 / 板式散热器 / 分离器 / 电堆下段 / 母排 / 逆变柜 / 直流汇流箱；y=2 空冷风扇 / 排气放空筒 / 电堆上段 / 调压器。
- **背面 z=0**：y=0 dz · GAS_H2 · dz · dz · dz · GAS_O2 · dz；y=1 `cp:N h2:N fh:N o2:N dy`；y=2 `tc:N · wt:S · pr:N`。

## 三、主色饰面

- **主色：暖瓷白 `porcelain`**：y=0 满铺底座 `dz:porcelain`（22 格，同饰面连纹成一整块平面）、`fi` 逆变控制柜暖瓷柜体。
- **辅色：钢灰 `steel`**：燃料电池堆 `fs` / `fu` 钢端板与叠片芯、增湿配气器 `fh`、气水分离器 `fw`、H₂ 缓冲罐 `h2`、O₂ 缓冲罐 `o2`、空冷散热风扇 `cf`、储罐顶帽 `tc`、板式散热器 `rd`、调压器 `pr`、排气放空筒 `ex`、副产水储罐 `wt`、直流汇流箱 `dc`、氢气循环压缩机 `cp`、泵站 `bp`、电机 `dy`、母排 `mp`。
- **点缀：紫铜**（电堆铜集流板 / 东侧母排耳、`mp` 三根铜排、`fi` 铜母排接线板与电缆格兰头、`fw` 排水塞与西侧手轮阀、`h2` / `o2` 安全阀接管与手轮、`cf` 轮毂与电缆格兰头、`rd` 集管与放水阀、`pr` 出口弯管与手轮、`ex` 取样口、`wt` 排水阀与出水法兰、`dc` 汇流排与电缆格兰头、`cp` 蜗壳轮毂、`tc` 放空旁路、`fu` 顶部铜极座）+ **蓝青玻璃 `gblue`**（`fw` 水位观察窗、`wt` 蓝青水位观察窗、`fi` 显示屏与状态灯、`fs` 西侧观察窗、`fh` 双筒观察口）+ **氢青**（H₂ 罐 / 筒识别带）/ **氧蓝**（O₂ 罐 / 筒识别带）识别色。
- 15 件专属件每件每面 16×16 独立手绘、每面 3–7 色、无孤立像素、六面互不雷同（maxch ≤238，全部过 `audit_grid` 与 `RD.validate_special`）；通用件自带连纹与饰面。

## 四、逐层说明

> x 0..6 西→东；z 0..3 北（后）→ 南（前 / 正面 z=3）；y 0..2 下→上。非空气 46 / 84 = 54.8%（空气 38）；地台 dz 只在 y=0（22 格，统一 `dz:porcelain`）；dg 0 格。

**y=0 满铺平面底座层（28 格 = 22 格统一 `dz:porcelain` 地台 + 6 接口 / 中控，整层实格、不留空气洞）**

```
z=0  dz:porcelain  GAS_H2:N  dz:porcelain  dz:porcelain  dz:porcelain  GAS_O2:N  dz:porcelain
z=1  STRESS:W  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain
z=2  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain
z=3  FLUID_OUT:S  dz:porcelain  dz:porcelain  K:S  dz:porcelain  dz:porcelain  FE:S
```

- 全层统一暖瓷 `dz:porcelain`：地台纹理横向连纹，拼成一整块平面底座；前边轨 z=3：水出口 `FLUID_OUT:S (0,0,3)` · 中控台 `K:S (3,0,3)` · FE 出电口 `FE:S (6,0,3)`；后边轨 z=0：双气口 `GAS_H2:N (1,0,0)` / `GAS_O2:N (5,0,0)`。
- 6 个接口全部外圈 y=0 朝外，两两曼哈顿距离最小 2（GAS_H2×STRESS、FLUID_OUT×STRESS），其余 ≥3。

**y=1 开放设备层（12 格；z=3 全空）**

```
z=0  .  cp:N  h2:N  fh:N  o2:N  dy  .
z=1  bp  .  fw:N  fs:N  mp  fi:N  .
z=2  .  rd:N  .  .  .  .  dc:N
z=3  .  .  .  .  .  .  .
```

- 后墙 z=0：`cp:N (1,1,0)` 氢气循环压缩机 · `h2:N (2,1,0)` H₂ 缓冲罐（压在 GAS_H2 上方）· `fh:N (3,1,0)` 增湿配气器 · `o2:N (4,1,0)` O₂ 缓冲罐（压在 GAS_O2 上方）· `dy (5,1,0)` 压缩机电机（出轴朝西接 o2 东侧阀座）。
- 中排 z=1：`bp (0,1,1)` 泵站压在 STRESS 口上 · (1,1,1) 空气缝 · `fw:N (2,1,1)` 气水分离器（东接口短管接 `fs` 西侧短管，正面蓝青水位窗）· `fs:N (3,1,1)` 燃料电池堆·下 · `mp (4,1,1)` 母排（三根铜排：西接电堆东侧铜母排耳、东接逆变柜）· `fi:N (5,1,1)` 逆变控制柜（正对 FE 口）。
- 前排 z=2：`rd:N (1,1,2)` 板式散热器（正面水平翅片，西侧紫铜放水手轮）· `dc:N (6,1,2)` 直流汇流箱（正面断路器拨杆 / 铜汇流排 / 指示灯，位于 FE 口斜后方）。

**y=2 顶部设备层（6 格；其余 22 格全空）**

```
z=0  .  .  tc:N  wt:S  pr:N  .  .
z=1  .  .  ex:N  fu:N  .  .  .
z=2  .  cf:N  .  .  .  .  .
z=3  .  .  .  .  .  .  .
```

- 后墙：(2,2,0) `tc:N` 储罐顶帽（落在 h2 顶出气短管上）· (3,2,0) `wt:S` 副产水储罐（落在 fh 顶，转 180° 水位窗朝北，蓝青观察窗）· (4,2,0) `pr:N` 调压器（落在 o2 顶出气短管上，双膜头调压腔 + 正面压力表）。
- 中排：(2,2,1) `ex:N` 排气放空筒（落在 fw 顶部放空短管上）· (3,2,1) `fu:N` 电堆上段（压在 fs 上组成 2 格高中央堆塔）。
- 前排：(1,2,2) `cf:N` 空冷散热风扇（落在 rd 顶部出风筒上，正面圆形风扇护罩）；其余全空——开放设备、不封顶、dg 0 格。

**用件统计**：`dz:porcelain`×22、`bp`×1、`mp`×1、`dy`×1、`fs:N`×1（fcp_stack）、`fu:N`×1（fcp_stack_top）、`fh:N`×1（fcp_humidifier）、`fw:N`×1（fcp_separator）、`fi:N`×1（fcp_inverter）、`h2:N`×1（fcp_h2_tank）、`o2:N`×1（fcp_o2_tank）、`cf:N`×1（fcp_cooling_fan）、`tc:N`×1（fcp_tank_cap）、`rd:N`×1（fcp_radiator）、`pr:N`×1（fcp_regulator）、`ex:N`×1（fcp_exhaust）、`wt:S`×1（fcp_water_tank）、`dc:N`×1（fcp_dc_box）、`cp:N`×1（fcp_compressor），另中控台 ×1、端口 ×5 = 46 格；模型盒子 126、接触边 180、几何分量 1（悬空 0）。

## 五、端口表（坐标 (x,y,z) · facing）

| 端口 | 角色 | 坐标 | facing | 方块 | 说明 |
|---|---|---|---|---|---|
| `CONTROLLER` | `CONTROLLER` | `(3,0,3)` | S 朝南 | `machine_console_fuel_cell_plant` | 正面居中基座 · 专用 GUI：H₂/O₂/水三罐 + FE 缓冲 + 功率/效率 + 应力 RPM + 状态灯 |
| `GAS_H2` | `GAS` | `(1,0,0)` | N 朝北 | `machine_gas_port` | 后墙西侧基座（H₂ 缓冲罐正下方）· 氢气进（只收 `unit_operations:hydrogen`；H₂ 罐 32,000 mB，只进不出） |
| `GAS_O2` | `GAS` | `(5,0,0)` | N 朝北 | `machine_gas_port` | 后墙东侧基座（O₂ 缓冲罐正下方）· 氧气进（只收 `unit_operations:oxygen`；O₂ 罐 16,000 mB，只进不出） |
| `FLUID_OUT` | `FLUID_OUT` | `(0,0,3)` | S 朝南 | `machine_fluid_port` | 正面西端基座 · 副产水出（只出 `minecraft:water`；水罐 32,000 mB；满则停堆） |
| `FE` | `FE` | `(6,0,3)` | S 朝南 | `machine_fe_port` | 正面东端基座（fi 逆变柜 / dc 直流汇流箱前下方）· 纯输出（`maxReceive=0`；`maxExtract=16,384 FE/t`；缓冲 128,000 FE） |
| `STRESS` | `STRESS` | `(0,0,1)` | W 朝西 | `machine_stress_port` | 西侧基座（bp 泵站正下方）· 应力输入 128 SU（循环泵 / 压缩机 / 冷却水泵；转速 0 → 停堆） |

6 个接口两两不相邻（最小曼哈顿距离 2：GAS_H2×STRESS、FLUID_OUT×STRESS）。双 GAS 口均为既有 `machine_gas_port`：`MachineSpec` 只对已实现端口 (ITEM/FE/STRESS) 强制唯一，GAS 可多格；新 BE 按 `found.portCell()` 区分 H₂ / O₂ 罐。

## 六、15 件专属件（核心 5 + 缓冲 / 冷却 4 + 本次新增 6；每件只用 1 格）

| token | pid | 方块 id | 中文 / 英文 | 盒数 | 造型要点 |
|---|---|---|---|---|---|
| `fs` | `fcp_stack` | `v5s_fcp_stack` | 燃料电池堆·下 / Fuel Cell Stack (Lower) | 4 | 钢底端板（满宽）+ 石墨 / 紫铜叠片芯下段（四周内收 1px，正面铜集流板 / 石墨双极板交替 13 层 + 两根钢拉杆）+ 东侧铜母排耳（对齐 mp）+ 西侧冷却水接口短管（对齐 fw 东短管）；北面双气路入口法兰，西面蓝青观察窗，底面十字垫 + 铜排水塞 |
| `fu` | `fcp_stack_top` | `v5s_fcp_stack_top` | 燃料电池堆·上 / Fuel Cell Stack (Upper) | 7 | 叠片芯上段 + 钢上端板（满宽）+ 顶部铜正极汇流座 + 四角拉杆螺帽；北面泄压口，东面铜极柱 + 铜夹具，顶面铜汇流座 + 排气孔 |
| `fh` | `fcp_humidifier` | `v5s_fcp_humidifier` | 增湿配气器 / Gas Humidifier & Regulator | 4 | 钢配气基座 + 西 H₂ 增湿筒 / 东 O₂ 增湿筒 + 顶部平衡桥；正面双压力表（左 O₂ 蓝 / 右 H₂ 青），背面双筒进气百叶，东 / 西侧进气法兰，顶面双筒帽 |
| `fw` | `fcp_separator` | `v5s_fcp_separator` | 气水分离器 / Water Separator | 5 | 裙座 + 圆柱筒体 + 上封头 + 顶部放空短管 + 东侧接口短管；正面蓝青水位观察窗，背面散热肋 + 紫铜排水塞，西侧紫铜手轮阀，顶面封头同心环 |
| `fi` | `fcp_inverter` | `v5s_fcp_inverter` | 逆变控制柜 / Inverter Cabinet | 3 | 暖瓷柜体 + 正面凸出门板（蓝青显示屏带波形 / 状态灯 / 百叶 / 把手）+ 顶部风罩格栅；背面竖向散热槽 + 双铜电缆格兰头，东侧铜母排接线板，西侧门铰链 + 琥珀警示牌 |
| `h2` | `fcp_h2_tank` | `v5s_fcp_h2_tank` | H₂ 缓冲罐 / H₂ Buffer Tank | 5 | 满宽钢裙座 + 立式圆筒（氢青识别带 + 竖高光）+ 肩部封头 + 顶部出气短管（贴 y=16）+ 正面压力表盒；背面补气法兰，东侧紫铜安全阀接管，西侧紫铜放空手轮，顶面同心肩环 + 氢青顶口 |
| `o2` | `fcp_o2_tank` | `v5s_fcp_o2_tank` | O₂ 缓冲罐 / O₂ Buffer Tank | 7 | 满宽钢座板 + 两级台阶方筒（氧蓝识别带）+ 封头 + 顶部出气短管（贴 y=16）+ 东侧氧蓝阀座 + 正面压力表盘盒；背面补气法兰，西侧人孔盖 + 琥珀警示牌，顶面氧蓝顶口 |
| `cf` | `fcp_cooling_fan` | `v5s_fcp_cooling_fan` | 空冷散热风扇 / Air Cooling Fan | 4 | 满宽钢底座 + 机壳 + 正面圆形风扇护罩框（同心护圈 + 4 叶片 + 紫铜轮毂）+ 顶部出风筒；背面电机罩 + 紫铜电缆格兰头，东侧竖鳍 + 接管法兰，西侧横鳍 + 紫铜弯管，顶面格栅 |
| `tc` | `fcp_tank_cap` | `v5s_fcp_tank_cap` | 储罐顶帽 / Tank Vent Cap | 4 | 满宽底法兰 + 阀颈（正面百叶）+ 防雨帽檐（琥珀警示条）+ 放空短管；背面圆形泄压阀，西侧紫铜放空旁路，顶面中央放空口，底面密封环 |
| `rd` | `fcp_radiator` | `v5s_fcp_radiator` | 板式散热器 / Plate Fin Radiator | 5 | 满宽钢底座 + 水平翅片芯体（正面密集翅片 + 竖向拉杆）+ 东 / 西两侧水室 + 顶部出风筒（贴 y=16，可托空冷风扇）；背面竖翅 + 紫铜集管，东侧接管法兰，西侧紫铜放水手轮，顶面出风筒方口 |
| `pr` | `fcp_regulator` | `v5s_fcp_regulator` | 调压器 / Gas Pressure Regulator | 6 | 满宽底法兰 + 下阀体 + 东 / 西双膜头调压腔 + 顶部阀杆座（贴 y=16）+ 正面压力表盘；背面出口法兰，东侧紫铜出口弯管，西侧紫铜手轮，顶面双膜头圆顶 |
| `ex` | `fcp_exhaust` | `v5s_fcp_exhaust` | 排气放空筒 / Exhaust Vent Stack | 4 | 满宽底法兰 + 细高筒身（正面百叶 + 筒箍）+ 防雨裙（正面琥珀警示条）+ 防雨帽（贴 y=16）；背面圆形泄压挡板，西侧紫铜取样口，顶面中央放空口 |
| `wt` | `fcp_water_tank` | `v5s_fcp_water_tank` | 副产水储罐 / Product Water Tank | 5 | 满宽钢底座 + 方罐体 + 顶部人孔（贴 y=16）+ 正面蓝青水位观察窗（可见液面与液位刻度，贴 z=16）+ 东侧出水口法兰；背面爬梯 + 紫铜排水阀 + 琥珀警示牌，西侧人孔盖 + 液位标尺 |
| `dc` | `fcp_dc_box` | `v5s_fcp_dc_box` | 直流汇流箱 / DC Combiner Box | 4 | 满宽钢底座 + 钢灰柜体 + 正面凸出门板（4 路断路器拨杆 + 紫铜汇流排 + 指示灯 / 标签 / 把手）+ 顶部走线罩（贴 y=16）；背面散热槽 + 三只紫铜电缆格兰头 + 琥珀警示牌，东侧散热鳍 + 紫铜馈线管，西侧门铰链 + 接地铜排 |
| `cp` | `fcp_compressor` | `v5s_fcp_compressor` | 氢气循环压缩机 / H₂ Recirculation Compressor | 5 | 满宽钢底座 + 西侧电机筒（冷却鳍 + 接线盒）+ 东侧蜗壳压头（圆形端盖 + 紫铜轮毂）+ 顶部出气口（贴 y=16）+ 东侧出气嘴；背面风扇罩 + 加强肋，西侧电机尾罩格栅，顶面压头顶 + 电机顶鳍 |

**朝向约定**：十五件均按「南面 = 正面」建模（`parts.py` 的 raw south = 正面，east = +X）。布局以 `:N`（facing 0，不旋转）摆放时正面朝世界南面（z=3）：`fw` 东短管接 `fs` 西短管、`fs` 东母排耳接 `mp` 铜排、`fi` 东接线板朝东、`h2` / `o2` 正面压力表朝南、`rd` / `dc` / `pr` 正面朝南；副产水储罐 `wt:S` 转 180°（落在 fh 顶、水位窗朝北，背面可见）。

## 七、运行规格与配平

- **BE**：`FuelCellPlantBlockEntity`（`MultiblockController` + `ContainerData` + `IHaveGoggleInformation`）；H₂ 罐 32,000 mB、O₂ 罐 16,000 mB、水罐 32,000 mB、FE 缓冲 128,000 FE（只出不进，`maxExtract=16,384`）；应力 128 SU。
- **电堆单元**：1 单元 = 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE。每刻 `u = min(1,024, FE 余量//16, H₂//2, O₂, 水余量//2)`；u≥1 时原子扣气 / 产水 / 发电；u=0 停堆。
- **满功率**：u=1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t（每 20 刻 40,960 H₂ + 20,480 O₂ → 327,680 FE + 40,960 水）。
- **状态**：未成型 / 缺氢 / 缺氧 / 水满 / FE 满 / 应力不足 / 运行中 / 满功率；停堆不扣气、不产水、不发电、不占应力。

| 来源 | 配方 / 机器 | 投入 | 产出 | 氢成本 | 结论 |
|---|---|---|---|---|---|
| 电解水 | `electrolysis_water` · 电解池（已实装） | 水 500 mB + 6,400 FE（100 刻 × 64 FE/t） | H₂ 500 + O₂ 250 | 12.8 FE / mB H₂ | 闭环：500 H₂ + 250 O₂ → 4,000 FE + 500 水；往返 62.5%，净 −2,400 FE/批，水闭环 |
| 氯碱 | `chlor_alkali` · 电解池（已实装） | NaCl 液 1000 mB + 6,400 FE | Cl₂ 500 + H₂ 500 + NaOH 1000 | 副产 ≈ 0 | 副产氢消纳：500 H₂ → 4,000 FE（另需 250 O₂） |
| 蒸汽重整 | `gas_reform_coal_gasify` + `boil_steam` · 蒸汽重整炉（已实装） | 1 煤 + 水 1000 mB + 6,840 FE | CO 1000 + H₂ 1000 | 6.84 FE/mB + 1 煤 | 1000 H₂ → 8,000 FE < 烧煤 64,000 FE：宜进化工，不作主力发电 |
| 大气收集 + 空分 | `gas_air_collect` · 大气收集机 / 深冷空分塔（已实装） | 空气 4000 mB + 2,400 FE · 160 刻 · 32 SU | O₂（空分档） | 空分能耗待核 | 仅在无电解氢时补 O₂ |

**净能量回报**：8 FE / mB H₂ ÷ 12.8 FE / mB H₂ = **62.5%**（电解闭环净 −2,400 FE/批）。满功率 16,384 FE/t 需 H₂ 2,048 mB/t ≈ 409.6 台电解池满速（每台 5 mB/t）或 409.6 台氯碱池副产；单台 256 RPM 气泵管网约 128 mB/t → 需 ≥16 路并联气泵 / 高压储罐阵列（待实测）。占地功率密度 16,384 ÷ 46 = 356.17 FE/t/非空气格（火电 21.45 → 16.6×；包围盒口径 195.05 vs 11.67 → 16.7×）；非空气 46 / 84 = 54.8%，空气 38。

## 八、与火力发电机组对比

| 对比项 | 火力发电机组 `thermal_power_unit`（已实装） | 氢氧燃料电池发电机组 `fuel_cell_plant`（设计预览 · 从 0 重制） |
|---|---|---|
| 研究 | thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s | fuel_cell_power · P3 r5 · gas · 12 卡 / 16,000 FE / 120 s（建议） |
| 尺寸 / 非空气 | 13×9×6 / 382 格 | 7×3×4 / 46 格（包围盒 84；非空气 54.8% / 空气 38；y=0 满铺 28 格统一 dz:porcelain、dz 只铺 y=0 22 格、dg 0 格） |
| 满功率 | 8,192 FE/t（封顶） | 16,384 FE/t（2×） |
| FE 缓冲 | 128,000 FE（满功率 15.6 刻） | 128,000 FE（满功率 7.8 刻） |
| 输入 | 物品燃料 + 液体燃料 + 水（起烧扣 ceil(b/8) mB） | H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率）；无需进水 |
| 副产 | 无（烟囱排烟） | 副产水 2,048 mB/t（可回电解闭环） |
| 其他条件 | 无应力 / 无气体口 | STRESS 128 SU + 双 GAS 口 + FLUID_OUT |
| 效率口径 | E = round(64,000 × (b/1600)^1.2)，S=128，d = max(1, round(b/128)) | 8 FE / mB H₂（电解 12.8 → 62.5%） |
| 占地功率密度 | 21.45 FE/t/非空气格（包围盒 11.67） | 356.17 FE/t/非空气格（包围盒 195.05） |
| 定位 | 前期到中期主力：吃料便宜、搭好就烧 | P3 清洁高效 / 储能调峰（往返 62.5%）/ 副产氢消纳 |

## 九、研究节点（建议）

- 节点：`fuel_cell_power`（氢氧燃料电池 · gas 分支 · **P3 r5** · 12 卡 / 16,000 FE / 120 s · 样件 `unit_operations:graphite_electrode`）
- 前置：`thermal_power`（P2 r3）、`steam_reformer`（P1 r2）、`cryo_air_tower`（P1 r2）、`electrolysis`（P0 r1）
- 解锁：氢氧燃料电池发电机组中控台（`machine_console_fuel_cell_plant`）+ 15 件 `v5s_fcp_*` 专属件 + `fuel_cell_plant` 机器登记 + 蓝图 / 手册条目
- `MACHINE_STAGE['fuel_cell_plant'] = 'P3'`；`MACHINE_SPEC['fuel_cell_plant'] = (46, 38, 0)`；树总量 61 → 62（+1）。

## 十、实装落点与验证清单（拍板后）

- 新增：`multiblock/FuelCellPlantSpec.java`、`block/FuelCellPlantConsoleBlock.java`、`blockentity/FuelCellPlantBlockEntity.java`（H₂ 32,000 / O₂ 16,000 / 水 32,000 mB、FE 128,000；双 GAS 按端口格号分罐；FE 只出不进）、`menu/FuelCellPlantMenu.java`、`client/FuelCellPlantScreen.java`
- 注册：`ModV5Blocks` 追加 15 个 `v5s_fcp_*`（stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor）；`ModBlockCapabilities` 气体口 / 流体口 / FE 口各加 `FuelCellPlantBlockEntity` 分支；`ModCreativeTabs`；`ClientSetup`
- 资源：15 件专属件方块状态 / 模型 / 贴图（`parts.py` → 生成器）、中控台配方 `craft_machine_console_fuel_cell_plant`（建议）、lang、掉落表、JEI、手册、蓝图「氢氧燃料电池发电机组蓝图.nbt」
- 研究：`工具/research_tree_data.py` 追加 `fuel_cell_power`；`MACHINE_STAGE` / `MACHINE_CONSOLE_RID` / `MACHINE_SPEC`；`ResearchUiLayout.NODE_COUNT` 61 → 62；重跑 `gen_research_tree.py` / `reachability.py`
- 静态校验：`check_model_solid` / `check_model_faces` / `check_blockstates` / `check_lang_keys` / `check_blueprint_installer`；`check_energy_sink.py --selftest`
- 研究：`audit.py` / `reachability.py`（62 节点、0 阻塞）
- 构造冒烟：FuelCellPlantSpec + ConsoleBlock + BE + Menu / Screen；15 个 `v5s_fcp_*` 注册
- 实机手测：7×3×4 成型；6 端口朝向与反查（双 GAS 口区分）；H₂/O₂ 只收对应纯气；u = min(...) 逐刻配平；缺氢 / 缺氧 / 水满 / FE 满 / 应力不足停堆与恢复；FE 只出不进；水回电解闭环；蓝图放置；JEI；手册
- 性能：满功率 2,048 mB/t H₂ 的气管吞吐（≈410 台电解池 / ≥16 路并联气泵 / 储气罐直连）实测；16,384 FE/t 输出需 4 面 CA 大连接器（4×5,000 = 20,000）

## 十一、返工与微调说明（第 4 版）

1. **去掉所有同款重复 / 竖叠**：第 3 版里的空冷风扇 6 格（三座 2 格高风扇塔）、储罐顶帽 4 格、压缩机电机 2 格、逆变柜 2 格全部取消——现在**每件专属件 pid 在布局中最多只用 1 格**，通用件除满铺 `dz` 外每种最多 1 格（`bp` 1 / `mp` 1 / `dy` 1）。
2. **新增 6 件各不相同的专属件**（原 5 件核心件贴图盒表未动；h2 / o2 / cf / tc 各保留 1 格并改造用途）：
   - `v5s_fcp_radiator` 板式散热器（`rd`）：满宽底座 + 水平翅片芯体 + 东西水室 + 顶部出风筒（(1,1,2)，上叠 1 格 `cf`）；
   - `v5s_fcp_regulator` 调压器（`pr`）：双膜头调压腔 + 顶阀杆 + 正面压力表（(4,2,0)，落在 O₂ 罐顶）；
   - `v5s_fcp_exhaust` 排气放空筒（`ex`）：百叶筒身 + 防雨裙 + 防雨帽（(2,2,1)，落在 fw 顶部放空短管上）；
   - `v5s_fcp_water_tank` 副产水储罐（`wt`）：方罐 + 蓝青水位观察窗 + 人孔 + 东出水口（(3,2,0)，落在 fh 顶，转 180° 水位窗朝北）；
   - `v5s_fcp_dc_box` 直流汇流箱（`dc`）：断路器拨杆 / 铜汇流排 / 指示灯门板 + 顶走线罩（(6,1,2)）；
   - `v5s_fcp_compressor` 氢气循环压缩机（`cp`）：电机筒 + 蜗壳压头 + 顶出气口（(1,1,0)）。
   每件每面 16×16 独立手绘、每面 3–7 色、无孤立像素、六面互不雷同、maxch ≤238，过 `RD.validate_special`。
3. **内容靠「不同」撑起**：y=1 12 格（后墙 5 + 中排 5 + 前排 2）、y=2 6 格（6 件各不相同、各落在一座设备顶上：tc / wt / pr / ex / fu / cf）；非空气 46 / 84 = 54.8%（52–62% 目标区间）；无任何同款相邻或竖叠（断言：每专属件 pid 计数 ≤1、每非 dz 通用件 pid 计数 ≤1）。
4. 保持 7×3×4、y=0 28 格统一暖瓷满铺、端口与数值全部不变。
"""


def build_plan(machine, report, SP):
    st = report["stats"]
    pid_cnt = st["pid_cnt"]
    P = []
    tc = token_counts(machine.get("layout", ""))
    n_used_kit = sum(1 for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0)
    P.append("# 新一系 · 氢氧燃料电池发电机组 fuel_cell_plant（从 0 重制 · 统一暖瓷满铺底座 + 开放设备 7×3×4）· 层图与设计说明（%s）\n" % DATE)
    P.append("> 1 台（氢氧燃料电池发电机组 / Hydrogen-Oxygen Fuel Cell Power Plant · H₂ + O₂ → 水 + 电 · 比火力发电机组更高一级的清洁电站）· 沿用新一系 v5 通用件（19 件 / 35 个方块 id，本机用到 %d 件）+ 15 件专属件 `v5s_fcp_stack` / `stack_top` / `humidifier` / `separator` / `inverter` / `h2_tank` / `o2_tank` / `cooling_fan` / `tank_cap` / `radiator` / `regulator` / `exhaust` / `water_tank` / `dc_box` / `compressor`（每件只用 1 格）· **只设计 + 预览（设计预览 · 尚未实装）**\n" % n_used_kit)
    P.append("> **从 0 重制 + 第 4 版返工**：7×3×4「统一暖瓷满铺平面底座 + 开放设备」——y=0 底层 7×4 = 28 格全部实铺、统一 `dz:porcelain` 连纹成一整块平面（22 格 dz + 6 接口 / 中控，不留空气洞）；y=1 后墙 `. cp:N h2:N fh:N o2:N dy .`、中排 `bp . fw:N fs:N mp fi:N .`、前排 `rd:N` / `dc:N`；y=2 顶部 `tc:N` / `wt:S` / `pr:N` / `ex:N` / `fu:N` / `cf:N` 六件各不相同、各落在一座设备顶上；不封顶、dg 0 格。每件专属件 pid 最多 1 格、通用件除 dz 外每种 1 格；非空气 %d / %d = %.1f%%（空气 %d，目标 52–62%%），dz 只铺 y=0（22 格，统一暖瓷）。\n"
             % (N_SOLID, N_TOTAL, 100.0 * N_SOLID / N_TOTAL, N_TOTAL - N_SOLID))
    P.append("> 预览：`预览/新一系-氢氧燃料电池-20261229/index.html` · 生成器：`预览/新一系-氢氧燃料电池-20261229/gen_index.py`（幂等；重跑会重渲染视角 + 重写 index.html / _plan.md / design.md / summary.json）\n")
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
    P.append("- 中文名：%s · 英文：%s · 族：新一系 v5 暖瓷/钢灰通用件 + 15 件专属件（从 0 重制）· 阶段：P3（建议 `MACHINE_STAGE['fuel_cell_plant'] = 'P3'` · 研究节点 `fuel_cell_power` · gas · P3 r5）\n"
             % (machine.get("zh"), machine.get("en")))
    P.append("- 尺寸：%d×%d×%d（宽×高×深；x0..%d / y0..%d / z0..%d，正面朝南 z=%d）· 非空气 %d 格（空气 %d，非空气占 %.1f%% · 目标 52–62%%）· 模型盒子 %d · 接触边 %d · 几何分量 %d（悬空 %d）· 占地功率密度 16,384 ÷ %d = %.2f FE/t/非空气格（包围盒 %.2f）\n"
             % (SIZE[0], SIZE[1], SIZE[2], SIZE[0] - 1, SIZE[1] - 1, SIZE[2] - 1, SIZE[2] - 1,
                st["n_solid"], st["total"] - st["n_solid"], 100.0 * st["n_solid"] / st["total"],
                st["n_boxes"], st["n_edges"], st["n_geo_components"], st.get("n_geo_floating", 0),
                st["n_solid"], 16384.0 / st["n_solid"], 16384.0 / st["total"]))
    P.append("- 状态：**设计预览 · 尚未实装**（只设计 + 预览，机器未写入 src / 未构建 / 未部署 / 未 commit）\n")
    P.append("- 端口（6，含 2 个 GAS 口；全部外圈 y=0；两两不相邻，最小曼哈顿距离 2）：\n")
    for k in PORT_ORDER:
        pm = PORT_META[k]
        P.append("  - `%s` (%d,%d,%d) 朝%s（%s）· `%s` —— %s\n"
                 % (k, pm["pos"][0], pm["pos"][1], pm["pos"][2], {"N": "北", "E": "东", "S": "南", "W": "西"}[pm["face"]], pm["face"], pm["block"], pm["zh"]))
    P.append("- 专属特殊件（15 件：核心 5 + 缓冲/冷却 4 + 新增 6；全部 `facing=\"4\"` / 布局 `:N` 正面朝南，副产水罐 `wt:S` 转 180° 水位窗朝北；每件只用 1 格）：\n")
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
    P.append("- 运行（冻结设计值）：满功率 16,384 FE/t（u=1,024 单元/t × 16 FE）；H₂ 2,048 + O₂ 1,024 mB/t → 水 2,048 mB/t；FE 缓冲 128,000；H₂ 罐 32,000 / O₂ 罐 16,000 / 水罐 32,000 mB；应力 128 SU；8 态。\n")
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
    P.append("\n### 运行规格与配平（冻结设计值）\n\n")
    P.append("| 口径 | H₂ | O₂ | 水 | FE | 说明 |\n|---|---|---|---|---|---|")
    P.append("| 1 电堆单元 | 2 mB | 1 mB | 2 mB | 16 FE | 2 H₂ + O₂ → 2 H₂O + 电 |")
    P.append("| 满功率 1 刻（u=1,024） | 2,048 mB | 1,024 mB | 2,048 mB | 16,384 FE | 2× 火电 8,192 FE/t |")
    P.append("| 满功率 20 刻 | 40,960 mB | 20,480 mB | 40,960 mB | 327,680 FE | 每秒 |")
    P.append("| 1 批电解水的氢氧（250 单元） | 500 mB | 250 mB | 500 mB | 4,000 FE | 电解投入 6,400 FE → 往返 62.5%，净 −2,400 FE，水闭环 |")
    P.append("\n- 电解水（`electrolysis_water.json`）：水 500 mB + 6,400 FE（100 刻 × 64 FE/t）→ H₂ 500 + O₂ 250 → 12.8 FE / mB H₂。")
    P.append("- 燃料电池：8 FE / mB H₂（= 12.8 的 62.5%）→ **不永动**；水 1 mB / mB H₂，满功率 2,048 mB/t，与电解耗水 1:1 闭环。")
    P.append("- 满功率 H₂ 2,048 mB/t ≈ 409.6 台电解池满速（5 mB/t/台）或氯碱池副产；单台 256 RPM 气泵 ≈ 128 mB/t → 需 ≥16 路并联气泵 / 高压储罐（待实测）。")
    P.append("- 副产氢（氯碱）路线最划算：H₂ 机会成本 ≈ 0，500 H₂ → 4,000 FE + 500 水；蒸汽重整 1000 H₂ → 8,000 FE < 烧煤 64,000 FE，宜进化工。")
    P.append("\n### 与火力发电机组对比\n\n")
    P.append("| 项 | 火力发电机组 thermal_power_unit（已实装） | 氢氧燃料电池发电机组 fuel_cell_plant（设计预览） |\n|---|---|---|")
    P.append("| 研究 | thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s | fuel_cell_power · P3 r5 · gas · 12 卡 / 16,000 FE / 120 s（建议） |")
    P.append("| 尺寸 / 非空气 | 13×9×6 / 382 | 7×3×4 统一暖瓷满铺底座 + 开放设备 / %d（包围盒 84；非空气 %.1f%% / 空气 %d；y=0 满铺 28 格统一 dz:porcelain、dz 只铺 y=0 22 格、dg 0 格） |" % (N_SOLID, 100.0 * N_SOLID / N_TOTAL, N_TOTAL - N_SOLID))
    P.append("| 满功率 / 缓冲 | 8,192 FE/t / 128,000 FE | 16,384 FE/t / 128,000 FE |")
    P.append("| 输入 | 物品燃料 + 液体燃料 + 水 | H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率） |")
    P.append("| 副产 | 无（排烟） | 副产水 2,048 mB/t（可回电解闭环） |")
    P.append("| 其他条件 | 无应力 / 无气体口 | 应力 128 SU + 双 GAS 口 + FLUID_OUT |")
    P.append("| 效率口径 | E = round(64,000 × (b/1600)^1.2)，S=128，d = max(1, round(b/128)) | 8 FE / mB H₂（电解 12.8 → 62.5%） |")
    P.append("| 占地功率密度 | 21.45 FE/t/非空气格（包围盒 11.67） | %.2f FE/t/非空气格（包围盒 %.2f） |" % (SPEC["density_solid"], SPEC["density_box"]))
    P.append("\n### 研究节点与门禁（建议）\n\n")
    P.append("- `fuel_cell_power`（氢氧燃料电池 · gas · **P3 r5** · 12 卡 / 16,000 FE / 120 s · 样件 `unit_operations:graphite_electrode`）")
    P.append("- 前置：`thermal_power`（P2 r3）、`steam_reformer`（P1 r2）、`cryo_air_tower`（P1 r2）、`electrolysis`（P0 r1）")
    P.append("- 解锁：**氢氧燃料电池发电机组中控台 + 15 件 `v5s_fcp_*` 专属件（stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor）+ fuel_cell_plant 机器登记 + 蓝图 / 手册条目**")
    P.append("- `MACHINE_STAGE['fuel_cell_plant'] = 'P3'`；树总量 61 → 62（只加本机）。\n")
    P.append("\n### 设计说明（design.md）\n\n%s\n" % DESIGN_MD)
    P.append("\n### 核对与扩展记录\n\n")
    P.append("- 端口 6 项、坐标、朝向与 machine.json / summary.json `stats.roles` 逐项一致（CONTROLLER (3,0,3) · GAS_H2 (1,0,0) · GAS_O2 (5,0,0) · FLUID_OUT (0,0,3) · FE (6,0,3) · STRESS (0,0,1)）；两格 GAS 在 layout 中为 `GAS_H2:N` / `GAS_O2:N`（`_shared/render.py` 的预览扩展：两 token 都映射 `GAS` 角色，期望格数 = roles 列表里该角色出现次数）。\n")
    P.append("- 形态与统计：尺寸 7×3×4（84 格）；非空气 %d / %d = %.1f%%（目标 52–62%%）；y=0 底层 28 格全部实铺且统一 `dz:porcelain`（22 格 dz + 6 接口 / 中控）；dz 只在 y=0；dg = 0 格；无 2×2 同款平铺、悬空 0、几何分量 1；专属件集合 = 15 件（每件 pid 布局计数 ≤1）；通用件除 dz 外每种 ≤1 格。\n" % (N_SOLID, N_TOTAL, 100.0 * N_SOLID / N_TOTAL))
    P.append("- 返工要点（第 4 版）：① 去掉所有同款重复 / 竖叠（上一版空冷风扇 6 格 / 储罐顶帽 4 格 / 压缩机电机 2 格 / 逆变柜 2 格全部取消），断言「专属件 pid 计数最大值 ≤1」「非 dz 通用件 pid 计数 ≤1」；② 新增 6 件各不相同专属件 `v5s_fcp_radiator` / `regulator` / `exhaust` / `water_tank` / `dc_box` / `compressor`（每件逐面 16×16 手绘、每面 3–7 色、无孤立像素、六面不雷同、maxch ≤238，过 `RD.validate_special`）；③ 布局 7×3×4：y0 28 满铺统一暖瓷、y1 12、y2 6，上层全部为功能设备、无重复堆叠；④ 端口 / 数值 / 5 件核心专属件不变。\n")
    P.append("- 数值来源：`electrolysis_water.json`（500 水 → 500 H₂ + 250 O₂，100 刻 × 64 FE/t = 6,400 FE）、`chlor_alkali.json`（500 Cl₂ + 500 H₂ + 1000 NaOH，6,400 FE）、`gas_reform_coal_gasify.json` / `gas_reform_boil_steam.json`、`gas_air_collect.json`、`ThermalPowerBalance.java`（MAX_POWER 8,192 / ENERGY_CAPACITY 128,000 / S=128 / E=64000×(b/1600)^1.2）、`ThermalPowerSpec.java`（13×9×6 / 382 非空气）、`MachineSpec.java`（已实现端口唯一、GAS 可多格）、`预览/储能电池-20261229/设计.md`（T0–T8、CA 连接器 1,000 / 5,000 FE/t）。\n")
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


# 旧设计残留词（绝不允许出现在生成的页面 / 计划 / 设计说明中）
FORBIDDEN = ("fcp_cell", "fcp_recovery", "fcp_control", "fcp_manifold", "fcp_condenser",
             "紧凑版", "52 格", "52 非空气", "3 件专属", "3 件全新", "fs 堆", "50–70", "50-70", "7×4×4",
             "42 / 84", "50.0%", "44 格",
             "50 / 84", "59.5%", "9 件专属件", "排风塔", "逆变柜 ×2", "fi 逆变柜 ×2", "cf:S")


def scan_forbidden(tag, text):
    bad = [w for w in FORBIDDEN if w in text]
    if bad:
        raise SystemExit("%s 残留旧设计词：%r" % (tag, bad))


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    machine = json.load(open(os.path.join(WORK, "machine.json"), encoding="utf-8"))
    if machine.get("id") != MID:
        raise SystemExit("machine.json id != %s" % MID)
    if tuple(machine.get("size") or ()) != SIZE:
        raise SystemExit("machine.json size != %r" % (SIZE,))
    SP = RD.load_special(MID)
    serrs = RD.validate_special(SP)
    errs, cells, report = RD.validate(machine, SP)
    errs = serrs + errs
    if errs:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(errs))
    st = report["stats"]

    # ── 端口坐标 / 朝向 / 数量 ──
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
        f = cells[PORT_POS[k]].get("facing_str", "").upper()[:1]
        if f != PORT_META[k]["face"]:
            raise SystemExit("端口 %s 朝向 %s != 规格 %s" % (k, f, PORT_META[k]["face"]))
    pos = list(PORT_POS.values())
    mind = min(abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) for i, a in enumerate(pos) for b in pos[i + 1:])
    if mind < 2:
        raise SystemExit("端口最小曼哈顿距离 %d < 2" % mind)

    # ── 尺寸 / 非空气 / 几何 ──
    if tuple(st["size"]) != SIZE:
        raise SystemExit("尺寸 %r != %r" % (st["size"], SIZE))
    if st["total"] != N_TOTAL:
        raise SystemExit("总格 %r != %d" % (st["total"], N_TOTAL))
    if st["n_solid"] != N_SOLID:
        raise SystemExit("非空气 %r != %d" % (st["n_solid"], N_SOLID))
    pct = 100.0 * st["n_solid"] / st["total"]
    if pct < 52.0 or pct > 62.0:
        raise SystemExit("非空气占比 %d/%d = %.1f%% 不在 52%%–62%%（目标 46–52 格）" % (st["n_solid"], st["total"], pct))
    if st.get("n_geo_floating", 0) != 0 or st["n_geo_components"] != 1:
        raise SystemExit("几何分量 %r / 悬空 %r != 1/0" % (st["n_geo_components"], st.get("n_geo_floating")))

    # ── 专属件集合：15 件（核心 5 + 缓冲/冷却 4 + 新增 6）──
    got_pids = sorted(p["pid"] for p in SP)
    if got_pids != sorted(SPECIAL_ORDER):
        raise SystemExit("专属件集合不符：%r" % got_pids)
    if len(SP) != 15:
        raise SystemExit("专属件应为 15 件，实际 %d" % len(SP))
    if sorted(SPECIAL_BLOCK) != sorted(SPECIAL_ORDER):
        raise SystemExit("SPECIAL_BLOCK 键不符")
    for pid in SPECIAL_ORDER:
        if SPECIAL_BLOCK[pid] != "v5s_" + pid:
            raise SystemExit("专属件方块 id 不符：%s" % SPECIAL_BLOCK[pid])
    sp_toks = {p["token"] for p in SP}
    if len(sp_toks) != 15:
        raise SystemExit("专属件 token 重复：%r" % sp_toks)
    for need in ("fcp_stack", "fcp_stack_top", "fcp_humidifier", "fcp_separator", "fcp_inverter",
                 "fcp_h2_tank", "fcp_o2_tank", "fcp_cooling_fan", "fcp_tank_cap",
                 "fcp_radiator", "fcp_regulator", "fcp_exhaust", "fcp_water_tank", "fcp_dc_box", "fcp_compressor"):
        if need not in got_pids:
            raise SystemExit("缺专属件 %s" % need)

    # ── 无同款重复 / 竖叠：每个专属件 pid 布局计数 ≤ 1；通用件除满铺 dz 外每种 ≤ 1 ──
    for p in SP:
        n = st["pid_cnt"].get(p["pid"], 0)
        if n > 1:
            raise SystemExit("专属件 %s 重复使用 %d 格（须 ≤1，禁止同款重复 / 竖叠）" % (p["pid"], n))
    for pid, n in st["pid_cnt"].items():
        if pid in kit.PART and pid != "deck" and n > 1:
            raise SystemExit("通用件 %s 重复使用 %d 格（除 dz 满铺外每种须 ≤1）" % (pid, n))
    need_cnt = {"deck": 22, "pump": 1, "motor": 1, "busbar": 1,
                "fcp_stack": 1, "fcp_stack_top": 1, "fcp_humidifier": 1, "fcp_separator": 1, "fcp_inverter": 1,
                "fcp_h2_tank": 1, "fcp_o2_tank": 1, "fcp_cooling_fan": 1, "fcp_tank_cap": 1,
                "fcp_radiator": 1, "fcp_regulator": 1, "fcp_exhaust": 1, "fcp_water_tank": 1,
                "fcp_dc_box": 1, "fcp_compressor": 1}
    for pid, n in need_cnt.items():
        if st["pid_cnt"].get(pid, 0) != n:
            raise SystemExit("用件 %s 数量 %r != %d" % (pid, st["pid_cnt"].get(pid, 0), n))
    if len(st["pid_cnt"]) != len(need_cnt):
        raise SystemExit("用件种类数 %d != %d（%r）" % (len(st["pid_cnt"]), len(need_cnt), sorted(st["pid_cnt"])))

    # ── 层图规则：7×3×4；y0 满铺 28 格且统一 dz:porcelain；y1 12 格、y2 6 格；dz 只 y0（22 格）；dg 0 ──
    layers = RD.parse_grid(machine["layout"])
    if len(layers) != SIZE[1]:
        raise SystemExit("layout 层数 %d != %d" % (len(layers), SIZE[1]))
    empty_y0 = [(x, z) for z in range(SIZE[2]) for x in range(SIZE[0]) if layers[0][z][x] == "."]
    if empty_y0:
        raise SystemExit("y=0 满铺底座出现空气洞：%r" % empty_y0[:6])
    for yy in range(1, SIZE[1]):
        bad = [layers[yy][z][x] for z in range(SIZE[2]) for x in range(SIZE[0])
               if layers[yy][z][x].split(":")[0] == "dz"]
        if bad:
            raise SystemExit("y=%d 出现地台 dz：%r" % (yy, bad[:6]))
    dz_cells = [(x, y, z, layers[y][z][x]) for y in range(SIZE[1]) for z in range(SIZE[2]) for x in range(SIZE[0])
                if layers[y][z][x].split(":")[0] == "dz"]
    if len(dz_cells) != 22 or any(c[1] != 0 for c in dz_cells):
        raise SystemExit("dz 应为 22 格且只在 y=0：%r" % dz_cells[:6])
    if any(c[3] != "dz:porcelain" for c in dz_cells):
        raise SystemExit("y=0 地台饰面不统一（须全部 dz:porcelain）：%r" % sorted({c[3] for c in dz_cells}))
    ycnt = [sum(1 for z in range(SIZE[2]) for x in range(SIZE[0]) if layers[yy][z][x] != ".")
            for yy in range(SIZE[1])]
    if ycnt != [28, 12, 6]:
        raise SystemExit("各层非空气格数 %r != [28, 12, 6]" % ycnt)
    dg_cells = [(x, y, z) for y in range(SIZE[1]) for z in range(SIZE[2]) for x in range(SIZE[0])
                if layers[y][z][x].split(":")[0] == "dg"]
    if dg_cells:
        raise SystemExit("折板顶 dg 应为 0 格，实际 %r" % dg_cells)
    REMOVED_BASES = ("kj", "ld", "jl", "lq", "rg", "yb", "zf", "rk")
    for y in range(SIZE[1]):
        for z in range(SIZE[2]):
            for x in range(SIZE[0]):
                b0 = layers[y][z][x].split(":")[0]
                if b0 in REMOVED_BASES:
                    raise SystemExit("布局出现已移除 token：%s @(%d,%d,%d)" % (layers[y][z][x], x, y, z))
    for pid in ("column", "hopper", "truss", "tank", "pipe", "gauge", "valve", "vat"):
        if st["pid_cnt"].get(pid, 0):
            raise SystemExit("用件仍含已移除通用件 %s：%r" % (pid, st["pid_cnt"]))
    # 2×2 同款平铺只查上层（y>=1）：y=0 是有意统一铺满的整块暖瓷平面
    for yy in range(1, SIZE[1]):
        for z in range(SIZE[2] - 1):
            for x in range(SIZE[0] - 1):
                q = [layers[yy][z][x], layers[yy][z][x + 1], layers[yy][z + 1][x], layers[yy][z + 1][x + 1]]
                if q[0] == q[1] == q[2] == q[3] and q[0] != ".":
                    raise SystemExit("y=%d 出现 2×2 同款平铺：%s @(%d,%d)" % (yy, q[0], x, z))

    # ── 专属件朝向：除 fcp_water_tank（wt:S 转 180° 水位窗朝北）外全部 :N（facing 0，正面朝南）──
    TOK2PID_SP = {p["token"]: p["pid"] for p in SP}
    for (x, y, z), c in cells.items():
        if c.get("kind") == "special":
            if TOK2PID_SP.get(c["tok"].split(":")[0]) != c["pid"]:
                raise SystemExit("专属件 token 映射不符：%s" % c["tok"])
            f = c.get("facing", 0)
            want = 2 if c["pid"] == "fcp_water_tank" else 0
            if f != want:
                raise SystemExit("专属件 %s @(%d,%d,%d) facing=%r != %r" % (c["pid"], x, y, z, f, want))

    # ── 文案不应残留旧形态 / 框架 / 凑数件 / 旧统计 ──
    FRAME_WORDS = ("门式", "桁架", "立柱", "门架")
    layer_text = " ".join(v[0] + v[1] for v in LAYER_INFO.values())
    mach_text = " ".join(str(machine.get(k, "")) for k in ("pitch", "signature", "palette", "notes"))
    for tag, txt in (("LAYER_INFO", layer_text), ("machine.json 文案", mach_text), ("design.md", DESIGN_MD)):
        hit = [w for w in FRAME_WORDS if w in txt]
        if hit:
            raise SystemExit("%s 残留框架类文案：%r" % (tag, hit))
        m = re.search(r"(?<![A-Za-z_])(kj|jl|ld|lq|rg|yb)(?![A-Za-z_])", txt)
        if m:
            raise SystemExit("%s 残留已移除 token：%s" % (tag, m.group(0)))

    # ── 数值断言（冻结值）──
    assert SPEC["max_units"] * SPEC["unit_fe"] == SPEC["max_fe"] == 16384
    assert SPEC["max_units"] * SPEC["h2_per_unit"] == SPEC["max_h2"] == 2048
    assert SPEC["max_units"] * SPEC["o2_per_unit"] == SPEC["max_o2"] == 1024
    assert SPEC["max_units"] * SPEC["water_per_unit"] == SPEC["max_water"] == 2048
    assert SPEC["batch_units"] * SPEC["unit_fe"] == SPEC["batch_fe"] == 4000
    assert abs(SPEC["fe_per_h2_electro"] - 12.8) < 1e-9 and abs(SPEC["roundtrip"] - 0.625) < 1e-9
    assert abs(SPEC["electro_cells_full"] - 409.6) < 1e-9
    assert SPEC["cap_fe"] == 128000 and SPEC["max_extract"] == 16384 and SPEC["stress_su"] == 128
    assert SPEC["cap_h2"] == 32000 and SPEC["cap_o2"] == 16000 and SPEC["cap_water"] == 32000
    assert SPEC["fe_per_h2"] == 8 and SPEC["unit_fe"] == 16
    assert THERMAL["coal"]["e"] == 64000 and THERMAL["coal"]["p"] == 4923
    assert abs(THERMAL["coal_block"]["e"] - round(64000 * (16000 / 1600) ** 1.2)) < 2 and THERMAL["coal_block"]["e"] == 1014332
    assert abs(THERMAL["lava"]["e"] - round(64000 * (20000 / 1600) ** 1.2)) < 2 and THERMAL["lava"]["p"] == 8184 and THERMAL["lava"]["d"] == 162
    assert THERMAL["max_power"] == 8192 and THERMAL["buffer"] == 128000 and THERMAL["max_extract"] == 8192
    assert abs(SPEC["density_solid"] - 16384 / 46) < 1e-9 and abs(SPEC["density_box"] - 16384 / 84) < 1e-9
    assert abs(round(SPEC["roundtrip"] * 100, 1) - 62.5) < 1e-9

    # ── 渲染 ──
    views = render_views(cells, SP)
    specials = render_special(SP)

    # ── summary.json ──
    summary = dict(id=MID, zh=machine.get("zh"), en=machine.get("en"), size=list(SIZE), total=st["total"], n_solid=st["n_solid"],
                   n_boxes=st["n_boxes"], n_edges=st["n_edges"], n_geo_components=st["n_geo_components"],
                   n_geo_floating=st.get("n_geo_floating", 0), roles=st["roles"], pid_cnt=st["pid_cnt"],
                   special_parts=[dict(pid=p["pid"], token=p["token"], zh=p.get("zh"), en=p.get("en"),
                                       block="v5s_" + p["pid"], boxes=[list(b) for b in p["boxes"]], desc=p.get("desc")) for p in SP],
                   views={k: "out/%s" % fn for k, fn, _az, _el, _w, _lab, _sub in VIEWS},
                   ok=True, errors=[], warns=report.get("warns", []))
    open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(summary, ensure_ascii=False, indent=1))

    # ── design.md ──
    open(os.path.join(WORK, "design.md"), "w", encoding="utf-8", newline="\n").write(DESIGN_MD)

    # ── HTML ──
    html_text = build_html(machine, SP, views, specials, report)
    herrs, nsvg = validate_html(html_text)
    if herrs:
        raise SystemExit("HTML 校验失败：\n  - " + "\n  - ".join(herrs))
    scan_forbidden("index.html", html_text)
    if "设计预览 · 尚未实装" not in html_text:
        raise SystemExit("缺少「设计预览 · 尚未实装」标识")
    h_txt = html_text.replace(MP.kit_gallery(), "")  # 通用件图鉴是 19 件全量目录（含未用件），不参与文案扫描
    h_txt = re.sub(r"<style>.*?</style>", "", h_txt, flags=re.S)
    h_txt = re.sub(r"data:image/[a-z]+;base64,[A-Za-z0-9+/=]+", "", h_txt)
    h_txt = re.sub(r"<[^>]+>", " ", h_txt)  # 去标签（class 名等属性不算文案）
    hit = [w for w in FRAME_WORDS if w in h_txt]
    if hit:
        raise SystemExit("index.html 残留框架类文案：%r" % hit)
    m = re.search(r"(?<![A-Za-z_])(kj|jl|ld|lq|rg|yb)(?![A-Za-z_])", h_txt)
    if m:
        raise SystemExit("index.html 残留已移除 token：%s" % m.group(0))
    out_html = os.path.join(HERE, "index.html")
    open(out_html, "w", encoding="utf-8", newline="\n").write(html_text)

    # ── _plan.md ──
    build_plan(machine, report, SP)
    plan_text = open(os.path.join(HERE, "_plan.md"), encoding="utf-8").read()
    scan_forbidden("_plan.md", plan_text)
    scan_forbidden("design.md", DESIGN_MD)

    nimg = html_text.count("<img ")
    nb64 = html_text.count("data:image/")
    print("OK -> %s  (%d bytes, %d imgs / %d data-URI, %d svg, 校验 0 错)" % (out_html, len(html_text.encode("utf-8")), nimg, nb64, nsvg))
    print("OK -> %s  (%d bytes)" % (os.path.join(HERE, "_plan.md"), os.path.getsize(os.path.join(HERE, "_plan.md"))))
    print("OK -> %s" % os.path.join(WORK, "design.md"))
    print("OK -> %s" % os.path.join(OUT, "summary.json"))
    print("统计: %d×%d×%d 非空气 %d (%.1f%%) 各层 %r 盒 %d 边 %d 几何分量 %d 悬空 %d 最小端口距离 %d" % (
        st["size"][0], st["size"][1], st["size"][2], st["n_solid"], pct, ycnt, st["n_boxes"], st["n_edges"],
        st["n_geo_components"], st.get("n_geo_floating", 0), mind))


if __name__ == "__main__":
    main()
