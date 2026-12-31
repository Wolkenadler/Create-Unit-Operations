#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_visual_v3_preview.py —— 23 台多方块机器「第三版 · 全新重设计」预览。

只读：
  src/.../multiblock/MachineSpecsLibrary.java / MachineSpecs.java（当前部署版）
  预览/通用件总览/index.html（__GENERIC 形状信息）
只写（仅预览目录）：
  预览/视觉第三版-全新-20261224/index.html
  预览/视觉第三版-全新-20261224/_plan.md
  预览/视觉第三版-全新-20261224/_audit.json

做法：
  · 不改 src。在内存里定义一套新的 v3 通用件（mockup 方块模型，复用现有 clean 贴图），
    再给 23 台机器各写一份全新的层图（anchor 格 = 端口/核心/中控台/工艺方块 原样保留）。
  · 复用 audit_machines_visual.analyze() 做前后对比审计 + render_machine() 出图。
  · 磁压机（Create 原生件搭成）保留现状，不重排。

跑法：
  python 工具/gen_visual_v3_preview.py            # 全量（含渲染 + HTML）
  python 工具/gen_visual_v3_preview.py --analyze  # 只算不渲染
"""
import base64
import copy
import io
import json
import math
import os
import sys
from collections import Counter, defaultdict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import audit_machines_visual as A  # noqa: E402

OUT = os.path.join(ROOT, "预览", "视觉第三版-全新-20261224")
FACES = ("north", "south", "east", "west", "up", "down")

# ═══════════════════════════════════════════════════════════════════════════
# 1. v3 通用件（mockup 模型：只进 MODEL_CACHE，不写模型文件）
# ═══════════════════════════════════════════════════════════════════════════
# 现有 clean 贴图（machine_gXX_clean_<key>），按材质语义复用。
W = "machine_g01_clean_i_white"
ST = "machine_g01_clean_i_steel"
SD = "machine_g01_clean_i_steel_dark"
BR = "machine_g01_clean_i_brass"
BLU = "machine_g01_clean_i_blue"
GK = "machine_g01_clean_i_gasket"
GR = "machine_g16_clean_graphite"
GRD = "machine_g16_clean_graphite_dark"
GST = "machine_g16_clean_steel"
GSD = "machine_g16_clean_steel_dark"
FB = "machine_g03_clean_firebrick"
DS = "machine_g03_clean_dark_steel"
SP = "machine_g03_clean_steel_plate"
BGL = "machine_g22_clean_blue_glass"
CG = "machine_g22_clean_steel"
DG = "machine_g23_clean_dgy_acr"
DGY = "machine_g23_clean_dgy_steel"
QS = "machine_g24_clean_quartz_solid"
GP = "machine_g24_clean_glass_pane"
CI = "machine_g24_clean_cast_iron"
PB = "machine_g33_clean_polished_blackstone"
COPPER = "machine_g33_clean_copper"
MOLT = "machine_g17_clean_molten"
PALU = "machine_g02_clean_palu"
PALUD = "machine_g02_clean_palu_d"
PSTEEL = "machine_g02_clean_psteel"
COOL = "machine_g15_clean_cooling"
EL = "machine_g34_clean_electrolyte"
OPT = "machine_g30_clean_i_optics"
STAGE = "machine_g30_clean_i_stage"


def _mk(name, boxes):
    textures = {}
    els = []
    for (x0, y0, z0, x1, y1, z1, tex) in boxes:
        if tex not in textures:
            textures[tex] = "unit_operations:block/" + tex
        els.append({"from": [x0, y0, z0], "to": [x1, y1, z1],
                    "faces": {f: {"texture": "#" + tex} for f in FACES}})
    A.MODEL_CACHE[(name, "clean")] = {"elements": els, "textures": textures,
                                      "_file": name + ".json"}


# ── 基座（y=0）─────────────────────────────────────────────────────────────
def _base(body, base_tex, top, slot, accent):
    return [
        (0, 0, 0, 16, 1.6, 16, base_tex),
        (0.4, 1.6, 0.4, 15.6, 15.4, 15.6, body),
        (0, 15.4, 0, 16, 16, 16, top),
        (1.6, 3.4, 15.6, 8.8, 7.0, 15.85, slot),
        (9.6, 3.4, 15.6, 14.4, 7.0, 15.85, slot),
        (0.4, 9.2, 15.6, 15.6, 9.9, 15.9, accent),
    ]


# ── 柜体 / 墙板 ─────────────────────────────────────────────────────────────
def _cab(body, base_tex, top, accent, seam):
    return [
        (0, 0, 0, 16, 1.2, 16, base_tex),
        (0.5, 1.2, 0.5, 15.5, 15.4, 15.5, body),
        (0, 15.4, 0, 16, 16, 16, top),
        (0.5, 8.0, 15.5, 15.5, 8.8, 15.85, accent),
        (0.5, 4.2, 15.5, 15.5, 4.5, 15.65, seam),
    ]


# ── 观察窗 ──────────────────────────────────────────────────────────────────
def _win(frame, glass):
    return [
        (0, 0, 0, 16, 1.6, 16, frame),
        (0, 14.4, 0, 16, 16, 16, frame),
        (0, 1.6, 0, 1.6, 14.4, 16, frame),
        (14.4, 1.6, 0, 16, 14.4, 16, frame),
        (1.6, 1.6, 1.6, 14.4, 14.4, 14.4, glass),
    ]


# ── 屋面 ────────────────────────────────────────────────────────────────────
def _roof(body, cap, top):
    return [
        (0, 0, 0, 16, 1.6, 16, cap),
        (0.8, 1.6, 0.8, 15.2, 12.0, 15.2, body),
        (0, 12.0, 0, 16, 15.2, 16, cap),
        (1.6, 15.2, 1.6, 14.4, 16, 14.4, top),
    ]


def _roof_vent(body, cap, vent_tex):
    return [
        (0, 0, 0, 16, 1.6, 16, cap),
        (0.8, 1.6, 0.8, 15.2, 11.2, 15.2, body),
        (0, 11.2, 0, 16, 13.2, 16, cap),
        (4.4, 13.2, 4.4, 11.6, 15.4, 11.6, vent_tex),
        (3.6, 15.4, 3.6, 12.4, 16, 12.4, SD),
    ]


# ── 立柱 / 横梁 ─────────────────────────────────────────────────────────────
def _post(body, cap):
    return [
        (0.5, 0, 0.5, 15.5, 2.0, 15.5, SD),
        (4.6, 2.0, 4.6, 11.4, 13.6, 11.4, body),
        (1.0, 13.6, 1.0, 15.0, 15.8, 15.0, cap),
        (4.6, 15.8, 4.6, 11.4, 16, 11.4, SD),
    ]


def _beam(body, rail, bracket=False):
    b = [
        (0, 0, 4.8, 16, 2.8, 11.2, SD),
        (0, 2.8, 6.6, 16, 9.6, 9.8, body),
        (0, 9.6, 4.8, 16, 14.4, 11.2, body),
        (0, 13.2, 5.8, 16, 14.4, 10.2, rail),
        (0, 10.4, 11.2, 16, 11.0, 11.45, BR),
        (4.0, 10.4, 0.0, 12.0, 14.4, 4.8, rail),
        (4.0, 10.4, 11.2, 12.0, 14.4, 16.0, rail),
    ]
    return b


def _define_kit():
    _mk("v3_base_white", _base(W, GK, ST, SD, BR))
    _mk("v3_base_steel", _base(GST, GK, GSD, GRD, BR))
    _mk("v3_base_graphite", _base(GR, GK, GSD, GRD, BR))
    _mk("v3_base_brick", _base(FB, GK, DS, DS, SP))
    _mk("v3_base_alu", _base(PALU, GK, PSTEEL, PALUD, BLU))

    _mk("v3_cab_white", _cab(W, GK, ST, BR, SD))
    _mk("v3_cab_steel", _cab(GST, GK, GSD, BR, GRD))
    _mk("v3_cab_graphite", _cab(GR, GK, GSD, BR, GRD))
    _mk("v3_cab_brick", _cab(FB, GK, DS, SP, DS))
    _mk("v3_cab_alu", _cab(PALU, GK, PSTEEL, BLU, PALUD))

    _mk("v3_win_blue", _win(CG, BGL))
    _mk("v3_win_yellow", _win(DGY, DG))
    _mk("v3_win_quartz", _win(CI, QS))
    _mk("v3_win_dark", _win(CG, GP))

    _mk("v3_roof_white", _roof(W, ST, SD))
    _mk("v3_roof_steel", _roof(GST, GSD, GRD))
    _mk("v3_roof_graphite", _roof(GR, GSD, GRD))
    _mk("v3_roof_brick", _roof(FB, DS, SP))
    _mk("v3_roof_vent", _roof_vent(W, ST, GRD))
    _mk("v3_roof_vent_g", _roof_vent(GR, GSD, GRD))

    _mk("v3_duct", [
        (0, 0, 0, 16, 1.6, 16, SD),
        (3.2, 1.6, 3.2, 12.8, 12.8, 12.8, GST),
        (3.0, 7.2, 3.0, 13.0, 8.0, 13.0, BR),
        (2.4, 12.8, 2.4, 13.6, 14.4, 13.6, GR),
        (3.2, 14.4, 3.2, 12.8, 15.4, 12.8, GSD),
        (3.8, 15.4, 3.8, 12.2, 16, 12.2, GRD),
    ])

    _mk("v3_post_white", _post(W, ST))
    _mk("v3_post_steel", _post(ST, SD))
    _mk("v3_post_alu", _post(PALU, PSTEEL))

    _mk("v3_beam_white", _beam(W, SD))
    _mk("v3_beam_alu", _beam(PALU, PSTEEL, bracket=True))

    _mk("v3_stage", [
        (0.5, 0, 0.5, 15.5, 4.4, 15.5, SD),
        (4.8, 4.4, 4.8, 11.2, 12.4, 11.2, ST),
        (2.4, 12.4, 2.4, 13.6, 15.0, 13.6, CI),
        (4.0, 15.0, 4.0, 12.0, 16.0, 12.0, STAGE),
    ])

    _mk("v3_crucible", [
        (1.6, 0, 1.6, 14.4, 13.4, 14.4, GR),
        (3.2, 13.4, 3.2, 12.8, 14.8, 12.8, MOLT),
        (1.6, 14.8, 1.6, 14.4, 16, 14.4, GRD),
        (4.0, 5.0, 14.4, 12.0, 11.0, 15.0, BR),
    ])

    _mk("v3_rod", [
        (6.6, 0, 6.6, 9.4, 16, 9.4, ST),
        (6.0, 4.0, 6.0, 10.0, 5.2, 10.0, SD),
        (6.0, 10.4, 6.0, 10.0, 11.6, 10.0, SD),
    ])

    _mk("v3_tank", [
        (0, 0, 0, 16, 3.2, 16, GR),
        (0, 3.2, 0, 16, 10.4, 1.6, GR),
        (0, 3.2, 14.4, 16, 10.4, 16, GR),
        (0, 3.2, 1.6, 1.6, 10.4, 14.4, GR),
        (14.4, 3.2, 1.6, 16, 10.4, 14.4, GR),
        (0, 10.4, 0, 16, 11.0, 1.6, BR),
        (0, 10.4, 14.4, 16, 11.0, 16, BR),
        (0, 10.4, 1.6, 1.6, 11.0, 14.4, BR),
        (14.4, 10.4, 1.6, 16, 11.0, 14.4, BR),
        (1.6, 5.6, 1.6, 14.4, 8.6, 14.4, EL),
    ])

    _mk("v3_electrode", [
        (0, 0, 2.4, 16, 3.2, 13.6, GRD),
        (4.8, 3.2, 2.4, 11.2, 14.4, 13.6, GR),
        (5.6, 14.4, 3.2, 10.4, 16, 12.8, GRD),
        (3.6, 10.4, 13.6, 12.4, 12.0, 15.6, COPPER),
        (4.8, 5.2, 13.4, 11.2, 9.2, 14.0, GRD),
    ])

    _mk("v3_blade_head", [
        (0, 10.0, 4.0, 16, 16, 12.0, SD),
        (4.0, 5.6, 5.6, 12.0, 10.4, 10.4, W),
        (5.6, 3.2, 6.4, 10.4, 5.6, 9.6, W),
        (7.2, 0.4, 6.8, 8.8, 3.2, 9.2, ST),
        (4.0, 8.8, 10.4, 12.0, 9.4, 10.75, BR),
    ])

    _mk("v3_arm_head", [
        (0, 10.4, 0, 16, 14.4, 8, ST),
        (4, 2.0, 4, 12, 12, 12, W),
        (6, 0.4, 6, 10, 2.0, 10, SD),
        (4, 6.0, 12, 12, 6.8, 12.3, BR),
    ])

    _mk("v3_wire_head", [
        (0, 10.4, 4.8, 16, 14.4, 11.2, ST),
        (4, 2.4, 4, 12, 11, 12, W),
        (5.6, 0.0, 5.6, 10.4, 2.4, 10.4, SD),
        (2.4, 11.0, 4.4, 5.6, 15.2, 7.6, BR),
        (4, 6.6, 12, 12, 7.4, 12.3, BR),
    ])

    _mk("v3_press_head", [
        (4, 8, 0, 12, 12, 12, W),
        (4, 1, 4, 12, 16, 12, W),
        (5, 0, 5, 11, 1, 11, SD),
        (3.2, 12, 3.2, 12.8, 13.2, 12.8, ST),
        (4, 6.0, 12, 12, 6.8, 12.3, BR),
    ])

    _mk("v3_carrier_head", [
        (2.8, 0.4, 2.8, 13.2, 4.0, 13.2, SD),
        (4.4, 4.0, 4.4, 11.6, 10.0, 11.6, ST),
        (0, 10.0, 0, 16, 14.0, 11.6, W),
        (4.4, 6.0, 11.6, 11.6, 6.8, 12.0, BR),
    ])

    _mk("v3_screen", [
        (0, 0, 0, 16, 1.2, 16, GK),
        (0.5, 1.2, 0.5, 15.5, 15.4, 15.5, W),
        (0, 15.4, 0, 16, 16, 16, ST),
        (2.8, 5.2, 15.5, 13.2, 12.0, 15.9, OPT),
        (2.8, 3.6, 15.5, 4.4, 4.4, 15.85, BLU),
        (5.0, 3.6, 15.5, 5.8, 4.4, 15.85, SD),
        (2.8, 13.0, 15.5, 9.0, 13.6, 15.85, BR),
    ])

    _mk("v3_press_upper", [
        (0.4, 0, 0.4, 15.6, 6.4, 15.6, GSD),
        (0.2, 6.4, 0.2, 15.8, 9.6, 15.8, ST),
        (2.4, 9.6, 2.4, 13.6, 14.4, 13.6, GST),
        (3.2, 14.4, 3.2, 12.8, 16, 12.8, SD),
    ])

    _mk("v3_press_ram", [
        (4.4, 0, 4.4, 11.6, 2.4, 11.6, ST),
        (1.6, 2.4, 1.6, 14.4, 12.8, 14.4, GST),
        (0.5, 5.6, 0.5, 15.5, 7.2, 15.5, SD),
        (0.5, 10.8, 0.5, 15.5, 12.4, 15.5, SD),
        (4.0, 12.8, 4.0, 12.0, 16, 12.0, GST),
    ])

    _mk("v3_press_column", [
        (3.2, 0, 3.2, 12.8, 16, 12.8, GST),
        (1.0, 0, 1.0, 15.0, 2.4, 15.0, SD),
        (1.0, 13.2, 1.0, 15.0, 15.6, 15.0, BR),
        (1.0, 15.6, 1.0, 15.0, 16, 15.0, SD),
    ])

    _mk("v3_drive_low", [
        (0, 0, 0, 16, 1.6, 16, GK),
        (0.8, 1.6, 0.8, 15.2, 4.0, 15.2, GST),
        (2.0, 4.0, 2.0, 14.0, 4.8, 14.0, SD),
        (0.8, 3.2, 15.2, 15.2, 3.9, 15.5, BR),
    ])

    _mk("v3_conveyor", [
        (0, 0, 0, 16, 3.6, 16, PALUD),
        (1.0, 3.6, 1.6, 15.0, 7.2, 14.4, PALUD),
        (0, 3.6, 1.6, 1.0, 7.2, 14.4, PSTEEL),
        (15.0, 3.6, 1.6, 16, 7.2, 14.4, PSTEEL),
        (0, 7.2, 0, 16, 16, 1.8, PSTEEL),
        (0, 7.2, 14.2, 16, 16, 15.8, PSTEEL),
        (0, 8.6, 15.8, 16, 9.4, 16, BLU),
        (0, 11.0, 0, 16, 11.6, 1.8, PALUD),
        (0, 11.0, 14.2, 16, 11.6, 15.8, PALUD),
    ])

    # ── 两个池子的「新终端」独立模型（按 工具/console_each_specs.py 的正面/顶部/侧面方案）──
    # 化学反应池终端：双罐液位管 + 搅拌俯视窗 + 温度表；顶部双罐 + 搅拌电机；东侧试剂桶。
    _mk("v3_term_chem", [
        (0, 0, 0, 16, 1.2, 16, GK),
        (0.4, 1.2, 0.4, 15.6, 14.6, 15.2, GST),
        (0.2, 14.6, 0.2, 15.8, 15.4, 15.8, GSD),
        (1.2, 2.2, 15.2, 14.8, 13.6, 15.45, GSD),
        # 正面：液位管 A/B
        (3.2, 6.4, 15.45, 5.2, 12.7, 15.75, CG),
        (3.45, 6.7, 15.75, 4.95, 10.6, 15.9, COOL),
        (5.7, 6.4, 15.45, 7.7, 12.7, 15.75, CG),
        (5.95, 6.7, 15.75, 7.45, 9.4, 15.9, BR),
        # 搅拌俯视窗
        (8.2, 7.2, 15.45, 12.8, 12.7, 15.75, CG),
        (8.5, 7.5, 15.75, 12.5, 12.4, 15.9, COOL),
        # 温度表 / 状态灯 / 铭牌
        (8.2, 4.0, 15.45, 10.2, 6.4, 15.85, W),
        (9.1, 5.0, 15.85, 9.3, 5.4, 15.95, SD),
        (10.8, 4.2, 15.45, 12.8, 5.2, 15.85, BLU),
        (3.2, 4.0, 15.45, 7.7, 5.2, 15.85, BR),
        # 顶部：双罐 + 搅拌电机
        (3.0, 15.4, 3.0, 7.6, 15.8, 10.6, CG),
        (3.3, 15.8, 3.3, 7.3, 16, 10.3, COOL),
        (8.4, 15.4, 3.0, 13.0, 15.8, 10.6, CG),
        (8.7, 15.8, 3.3, 12.7, 16, 10.3, BR),
        (9.4, 15.4, 11.4, 12.0, 16, 14.0, GST),
        # 东侧试剂桶
        (15.2, 2.0, 4.2, 16, 9.8, 10.6, COOL),
        (15.0, 3.2, 4.0, 16, 4.4, 10.8, SD),
        (15.0, 7.6, 4.0, 16, 8.8, 10.8, SD),
    ])

    # 电解池终端：电极窗 + 槽压/电流表 + H₂ 流量条 + 高压警示；顶部电极母排 + 集气罩；东侧整流器。
    _mk("v3_term_electro", [
        (0, 0, 0, 16, 1.2, 16, GK),
        (0.4, 1.2, 0.4, 15.6, 14.6, 15.2, GST),
        (0.2, 14.6, 0.2, 15.8, 15.4, 15.8, GSD),
        (1.2, 2.2, 15.2, 14.8, 13.6, 15.45, GSD),
        # 正面：电极窗
        (3.2, 6.0, 15.45, 8.4, 12.7, 15.75, CG),
        (3.5, 6.3, 15.75, 8.1, 12.4, 15.9, BGL),
        # 槽压表 / 电流表
        (8.9, 9.4, 15.45, 10.8, 12.8, 15.85, W),
        (9.7, 10.8, 15.85, 9.9, 11.2, 15.95, SD),
        (11.2, 9.4, 15.45, 12.8, 12.8, 15.85, W),
        (11.9, 10.6, 15.85, 12.1, 11.0, 15.95, SD),
        # H₂ 流量条 / 标签 / 状态灯 / 高压警示
        (8.9, 6.2, 15.45, 10.0, 8.8, 15.75, CG),
        (9.1, 6.4, 15.75, 9.8, 7.9, 15.9, COOL),
        (10.4, 6.4, 15.45, 12.8, 8.4, 15.85, BR),
        (8.9, 4.2, 15.45, 12.8, 5.2, 15.85, BLU),
        (3.2, 4.0, 15.45, 8.4, 5.2, 15.85, BR),
        # 顶部：双母排 + 集气罩
        (2.8, 15.4, 3.0, 6.8, 15.8, 10.6, SD),
        (3.2, 15.8, 3.6, 6.4, 16, 10.0, COPPER),
        (9.2, 15.4, 3.0, 13.2, 15.8, 10.6, SD),
        (9.6, 15.8, 3.6, 12.8, 16, 10.0, COPPER),
        (7.0, 15.4, 4.4, 9.0, 16, 9.6, GST),
        # 东侧整流器（带散热片）
        (14.6, 2.0, 3.4, 16, 10.6, 12.2, GST),
        (14.8, 2.6, 2.6, 16, 3.4, 13.0, SD),
        (14.8, 4.4, 2.6, 16, 5.2, 13.0, SD),
        (14.8, 6.2, 2.6, 16, 7.0, 13.0, SD),
        (14.8, 8.0, 2.6, 16, 8.8, 13.0, SD),
    ])


# token → mockup 名（方块 id = unit_operations:v3_xxx）
TOK2PART = {
    "bw": "v3_base_white", "bs": "v3_base_steel", "bg": "v3_base_graphite",
    "br": "v3_base_brick", "ba": "v3_base_alu",
    "cw": "v3_cab_white", "cs": "v3_cab_steel", "cg": "v3_cab_graphite",
    "cb": "v3_cab_brick", "ca": "v3_cab_alu",
    "wb": "v3_win_blue", "wy": "v3_win_yellow", "wq": "v3_win_quartz",
    "wd": "v3_win_dark",
    "rw": "v3_roof_white", "rs": "v3_roof_steel", "rg": "v3_roof_graphite",
    "rb": "v3_roof_brick", "vw": "v3_roof_vent", "vg": "v3_roof_vent_g",
    "du": "v3_duct",
    "pw": "v3_post_white", "ps": "v3_post_steel", "pa": "v3_post_alu",
    "bW": "v3_beam_white", "bA": "v3_beam_alu",
    "st": "v3_stage", "cr": "v3_crucible", "rd": "v3_rod", "tk": "v3_tank",
    "el": "v3_electrode", "bh": "v3_blade_head", "ah": "v3_arm_head",
    "wh": "v3_wire_head", "ph": "v3_press_head", "ch": "v3_carrier_head",
    "sc": "v3_screen", "pu": "v3_press_upper", "pr": "v3_press_ram",
    "pc": "v3_press_column", "cv": "v3_conveyor", "dv": "v3_drive_low",
}
WIN_PARTS = {"v3_win_blue", "v3_win_yellow", "v3_win_quartz", "v3_win_dark"}
# 工艺核心角色（池子的槽液 / 电极列）
CORE_PARTS = {"v3_tank", "v3_electrode"}

# 两个池子的特殊 token：新终端（控制器）/ 标准流体口 / 标准气体口（固定 id + 朝向 + 角色）
SPECIAL_TOKENS = {
    "tm": ("unit_operations:v3_term_chem", 2, "CONTROLLER"),
    "te": ("unit_operations:v3_term_electro", 2, "CONTROLLER"),
    "fi": ("unit_operations:machine_fluid_port", 2, "FLUID_IN"),
    "fo": ("unit_operations:machine_fluid_port", 2, "FLUID_OUT"),
    "gp": ("unit_operations:machine_gas_port", 1, "GAS"),
}

# 两个池子：旧 chemistry_pool / electrolysis_pool 方块、旧池体核心、旧池专用口全部弃用。
# 只保留这些「非旧池方块」的 anchor 原样（FE/应力/物品进出/烈焰人/电解池 gas_chamber）。
KEPT_ANCHORS = {
    "chemistry_pool": {(0, 0, 1), (4, 0, 1), (2, 0, 2), (2, 1, 0), (0, 1, 2)},
    "electrolysis_pool": {(0, 0, 1), (4, 0, 1), (2, 0, 2), (2, 1, 0), (0, 1, 2), (2, 2, 2)},
}
# 弃用清单（生成物里不得再出现这些方块）
# 注意：machine_console_chemistry_pool / machine_console_electrolysis_pool 不是弃用件 ——
# 它们就是「新终端方块」，只是从 (1,0,4) 挪到正面中央 (2,1,4) 当控制器，并换成独立终端模型。
DEPRECATED_OLD = {
    "chemistry_pool": {"chemistry_pool", "chem_pool_liquor", "chem_pool_fluid_in_port",
                       "chem_pool_fluid_out_port", "chem_pool_gas_port"},
    "electrolysis_pool": {"electrolysis_pool", "electro_pool_core",
                          "electro_pool_fluid_in_port", "electro_pool_fluid_out_port"},
}

MACHINE_NAMES = {
    "zone_refiner": "区域熔炼炉", "crystal_puller": "直拉单晶炉",
    "chemistry_pool": "化学反应池", "electrolysis_pool": "电解池",
    "arc_furnace": "电弧炉", "wafer_saw": "划片机", "polisher": "抛光机",
    "clean_station": "清洗站", "furnace_station": "高温氧化炉",
    "spin_coater": "匀胶机", "develop_station": "显影站", "etch_station": "蚀刻站",
    "strip_station": "去胶站", "inspect_station": "检测站", "mask_writer": "掩模写入机",
    "sputter_station": "溅射台", "pellicle_station": "薄膜站", "die_attacher": "贴片机",
    "wire_bonder": "键合机", "package_station": "塑封机", "tester": "测试机",
    "sorting_table": "分选机", "magnetic_press": "磁场取向压机",
}

# ═══════════════════════════════════════════════════════════════════════════
# 2. 23 台全新层图（'A' = anchor 原样保留；'.' = 空气；其它 = v3 件）
# ═══════════════════════════════════════════════════════════════════════════
LAYOUTS = {}

LAYOUTS["zone_refiner"] = """
y=0
br br br br br br br br br
br br br br br br br br br
br br br br br br br br br
br br br br br br br br br
br A  br br A  br A  br br
y=1
cg cg cg cg cg cg cg cg cg
cg cg cg cg cg cg cg cg cg
A  cg cg cg A  cg cg cg A
cg wq wq wq wq wq wq wq cg
.  .  .  .  .  .  .  .  .
y=2
cg cg cg cg cg cg cg cg cg
cg cg cg cg cg cg cg cg cg
cg cg cg cg cg cg cg cg cg
cg wq wq wq wq wq wq wq cg
.  .  .  .  .  .  .  .  .
y=3
rg rg rg rg rg rg rg rg rg
rg rg vg rg rg rg vg rg rg
rg rg rg rg rg rg rg rg rg
rg rg rg rg rg rg rg rg rg
.  .  .  .  .  .  .  .  .
"""

LAYOUTS["crystal_puller"] = """
y=0
bg bg bg bg bg
bg bg bg bg bg
A  bg bg bg A
bg bg bg bg bg
bg bg A  bg bg
y=1
cg cg cg A  cg
cg cg cg cg cg
cg cg cr cg cg
cg cg wq cg cg
cg A  wq cg cg
y=2
.  .  .  .  .
.  cg wq cg .
.  wq A  wq .
.  cg wq cg .
.  .  .  .  .
y=3
.  .  .  .  .
.  cg wq cg .
.  wq A  wq .
.  cg wq cg .
.  .  .  .  .
y=4
.  .  .  .  .
.  cg wq cg .
.  wq rd wq .
.  cg wq cg .
.  .  .  .  .
y=5
rg rg rg rg rg
rg rg vg rg rg
rg rg rg rg rg
rg rg rg rg rg
rg rg rg rg rg
y=6
.  .  .  .  .
.  cg wb cg .
.  wb rd wb .
.  cg wb cg .
.  .  .  .  .
y=7
.  .  .  .  .
.  rg rg rg .
.  rg vg rg .
.  rg rg rg .
.  .  .  .  .
"""

LAYOUTS["chemistry_pool"] = """
y=0
bg bg bg bg bg
A  bg bg bg A
bg bg A  bg bg
bg bg bg bg bg
bg bg bg bg bg
y=1
cb cb A  cb cb
cb tk tk tk cb
A  cb cb cb gp
cb tk tk tk cb
wb fi tm fo wb
y=2
cg cg vg cg cg
.  .  .  .  .
.  .  .  .  .
.  .  .  .  .
.  .  .  .  .
"""

LAYOUTS["electrolysis_pool"] = """
y=0
bg bg bg bg bg
A  bg bg bg A
bg bg A  bg bg
bg bg bg bg bg
bg bg bg bg bg
y=1
cg cg A  cg cg
cg el el el cg
A  tk tk wb wq
cg el el el cg
wb fi te fo wb
y=2
.  cg vg cg .
.  cg cg cg .
.  cg A  cg .
.  .  .  .  .
.  .  .  .  .
"""

LAYOUTS["arc_furnace"] = """
y=0
br br br br br br br
br br br br br br br
br br br br br br br
br br br br br br br
br A  br br br A  br
y=1
cg cg cg cg cg cg cg
cg cg cg cg cg cg cg
A  wq A  A  A  wq A
cg wq wq wq wq wq cg
.  .  cg A  cg .  .
y=2
cg cg cg cg cg cg cg
cg cg cg cg cg cg cg
cg cg el el el cg cg
cg wq wq wq wq wq cg
.  .  .  .  .  .  .
y=3
rg rg rg rg rg rg rg
rg rg rg vg rg rg rg
rg rg cg cg cg rg rg
rg rg rg rg rg rg rg
.  .  .  .  .  .  .
"""

LAYOUTS["wafer_saw"] = """
y=0
bw bw bw bw bw
A  bw bw bw A
bw bw bw bw bw
bw bw bw bw bw
bw bw bw bw bw
y=1
cw cw A  cw cw
cw cw cw cw cw
A  .  A  .  cw
cw .  .  .  cw
.  .  A  .  .
y=2
.  .  .  .  .
.  .  .  .  .
bW bW bh bW bW
.  .  .  .  .
.  .  .  .  .
"""

LAYOUTS["polisher"] = """
y=0
bw bw bw bw bw
A  bw bw bw A
bw bw bw bw bw
bw bw bw bw bw
bw bw bw bw bw
y=1
cw cw A  cw cw
cw cw cw cw cw
A  .  A  .  A
cw .  .  .  cw
.  .  A  .  .
y=2
.  .  .  .  .
.  .  bW .  .
.  .  ch .  .
.  .  .  .  .
.  .  .  .  .
"""

LAYOUTS["clean_station"] = """
y=0
bw bw bw bw bw bw
A  bw bw bw bw A
bw bw bw bw bw bw
bw bw bw bw bw bw
bw bw bw bw bw bw
y=1
cw cw A  cw cw cw
cw A  A  cw cw wb
A  .  .  .  .  A
.  .  .  .  .  wb
.  .  .  A  .  .
y=2
.  rw vw rw rw .
.  .  .  .  .  .
.  .  .  .  .  .
.  .  .  .  .  .
.  .  .  .  .  .
"""

LAYOUTS["furnace_station"] = """
y=0
bg bg bg bg bg
A  bg bg bg A
bg bg bg bg bg
bg bg bg bg bg
y=1
cg cg cg cg A
cg A  A  cg cg
A  A  A  cg A
cg wq A  wq cg
y=2
cg cg cg cg cg
cg A  A  cg cg
cg A  A  cg cg
cg wq wq wq cg
y=3
rg rg rg rg rg
rg A  A  vg rg
rg A  rg rg rg
rg rg rg rg rg
"""

LAYOUTS["spin_coater"] = """
y=0
bw bw bw bw
A  bw bw A
bw bw dv bw
bw bw bw bw
bw bw bw bw
y=1
cw A  cw cw
cw cw cw cw
A  .  A  .
cw .  .  .
.  .  A  .
y=2
.  .  vw .
.  wy wy wy
.  .  .  .
.  .  .  .
.  .  .  .
"""

LAYOUTS["develop_station"] = """
y=0
bw bw bw bw bw bw
A  bw bw bw bw A
bw bw bw bw bw bw
bw bw bw bw bw bw
bw bw bw bw bw bw
y=1
cw cw A  cw cw cw
cw A  A  A  A  cw
A  .  .  .  .  A
.  .  .  .  .  cw
.  .  A  .  .  .
y=2
.  rw vw rw vw .
.  wy wy wy wy .
.  .  .  .  .  .
.  .  .  .  .  .
.  .  .  .  .  .
"""

LAYOUTS["etch_station"] = """
y=0
bs bs bs bs bs
A  bs bs bs A
bs bs bs bs bs
bs bs bs bs bs
y=1
cg cg A  cg cg
A  A  A  A  A
A  A  A  A  A
A  wb A  A  A
y=2
cg cg cg cg cg
A  A  A  A  A
A  A  A  A  A
A  wb wb wb A
y=3
rg rg rg rg rg
A  A  vg rg A
A  A  A  A  A
.  .  .  .  .
"""

LAYOUTS["strip_station"] = """
y=0
bs bs bs bs bs
A  bs bs bs A
bs bs bs bs bs
bs bs bs bs bs
y=1
cg cg cg cg A
cg A  A  A  cg
A  wb wb wb A
.  .  A  .  .
y=2
cg cg cg cg cg
rg A  vg A  rg
.  rg rg rg .
.  .  .  .  .
"""

LAYOUTS["inspect_station"] = """
y=0
bw bw bw bw
A  bw bw A
bw bw bw bw
bw bw bw bw
bw bw bw bw
y=1
cw A  cw cw
cw cw cw cw
A  .  st .
cw .  .  .
.  .  A  .
y=2
.  .  .  .
.  sc pw .
.  .  A  .
.  .  .  .
.  .  .  .
"""

LAYOUTS["mask_writer"] = """
y=0
bw bw bw bw bw
bw bw bw bw bw
A  bw bw bw A
bw bw bw bw bw
y=1
cw cw cw cw cw
A  cw cw cw A
cw cw cw cw cw
cw cw A  cw cw
y=2
.  cw wb cw .
.  wb rd wb .
.  cw wb cw .
.  .  .  .  .
y=3
.  cw wb cw .
.  wb rd wb .
.  cw wb cw .
.  .  .  .  .
y=4
.  rw rg rw .
.  rg rg A  .
.  rw rg rw .
.  .  .  .  .
"""

LAYOUTS["sputter_station"] = """
y=0
bs bs bs bs bs bs bs
A  bs bs bs bs bs A
bs bs bs bs bs bs bs
bs bs bs bs bs bs bs
bs bs bs bs bs bs bs
y=1
cg cg cg cg cg cg cg
cg cg cg cg cg cg cg
A  cg cg cg cg cg A
cg .  .  .  .  .  cg
cg wb wb A  wb wb cg
y=2
cg cg cg cg cg cg cg
cg cg cg cg cg cg cg
cg cg cg cg cg cg cg
cg .  .  .  .  .  cg
cg wb wb wb wb wb cg
y=3
.  rg rg rg rg rg .
.  rg rg wb vg rg .
.  rg wb A  wb rg .
.  .  .  .  .  .  .
.  .  .  .  .  .  .
"""

LAYOUTS["pellicle_station"] = """
y=0
bw bw bw bw
A  bw bw A
bw bw bw bw
bw bw bw bw
bw bw bw bw
y=1
cw A  cw cw
cw cw cw cw
A  A  .  .
cw .  .  .
.  .  A  .
y=2
.  .  .  .
.  cw sc .
.  ph .  .
.  .  .  .
.  .  .  .
"""

LAYOUTS["die_attacher"] = """
y=0
ba ba ba ba ba ba
ba ba ba ba ba ba
ba ba ba ba ba ba
A  ba ba ba ba A
ba ba ba ba ba ba
y=1
ca ca A  ca ca ca
ca ca ca ca ca ca
A  .  A  A  .  ca
wb .  .  .  .  wb
.  .  .  A  .  .
y=2
.  .  .  .  .  .
.  sc cw cw .  .
.  .  ah ah .  .
.  .  .  .  .  .
.  .  .  .  .  .
"""

LAYOUTS["wire_bonder"] = """
y=0
ba ba ba ba ba
ba ba ba ba ba
ba ba ba ba ba
A  ba ba ba A
y=1
ca ca A  ca ca
ca A  A  A  ca
A  .  .  .  ca
.  .  A  .  .
y=2
.  .  .  .  .
.  bA wh bA .
.  .  .  .  .
.  .  .  .  .
"""

LAYOUTS["package_station"] = """
y=0
bs bs bs bs bs bs
bs bs bs bs bs bs
bs bs bs bs bs bs
bs bs bs bs bs bs
A  bs bs bs bs A
y=1
cs cs A  cs cs cs
cs cs A  A  cs cs
wb .  .  .  .  wb
A  .  .  .  .  cs
.  .  A  .  .  .
y=2
cs cs cs cs cs cs
.  pc pu pu pc .
.  .  .  .  .  .
.  .  .  .  .  .
.  .  .  .  .  .
y=3
cs cs cs cs cs cs
.  cs pr pr cs .
.  .  .  .  .  .
.  .  .  .  .  .
.  .  .  .  .  .
"""

LAYOUTS["tester"] = """
y=0
bw bw bw bw
A  bw bw A
bw bw bw bw
bw bw bw bw
bw bw bw bw
y=1
cw A  cw cw
cw st cw cw
A  .  .  .
cw .  .  .
.  .  A  .
y=2
.  cw .  .
.  A  sc .
.  .  .  .
.  .  .  .
.  .  .  .
"""

LAYOUTS["sorting_table"] = """
y=0
ba ba ba ba ba ba
ba ba ba ba ba ba
ba ba ba ba ba ba
ba ba ba ba ba ba
A  ba ba ba ba A
y=1
ca ca wb wb ca ca
cv cv cv cv cv A
A  cv cv cv cv A
cv cv cv cv cv A
.  .  .  A  .  .
y=2
.  .  .  .  .  .
.  .  bA .  .  .
.  .  A  .  .  .
.  .  bA .  .  .
.  .  .  .  .  .
"""

# 逐台设计说明（概念 + 关键改动）
NOTES = {
    "zone_refiner": "横向区熔炉：耐火砖基座 + 石墨炉体 + 石墨炉冠（两个排气罩）；正面两层共 14 格石英观察窗对准硅锭；两端透气窗。去掉 g21 挡唇 / g11 顶轨 / g36 空笼 / g19 铭牌 / g35 拱。",
    "crystal_puller": "直拉炉塔：石墨基座 → 坩埚段（熔硅可见，正面双层石英窗）→ 3×3 观察窗外罩（晶体在窗内）→ 5×5 炉肩法兰（带排气）→ 3×3 提升腔（蓝窗）→ 3×3 炉帽。去掉 8 座 g09 探针塔与顶轨。",
    "chemistry_pool": "化学反应池（新终端版）：旧 chemistry_pool 方块 / chem_pool_liquor 核心 / 旧池专用口全部弃用。石墨基座 + 耐火砖池壁 + 两排开口反应槽（v3_tank，槽液可见，作工艺核心）；正面中央 = 新终端 machine_console_chemistry_pool（独立终端模型：双罐液位管 + 搅拌窗 + 温度表 / 顶部双罐 + 电机 / 东侧试剂桶）当控制器；液体口/气体口改用标准 machine_fluid_port / machine_gas_port；后墙排风。",
    "electrolysis_pool": "电解池（新终端版）：旧 electrolysis_pool 方块 / electro_pool_core 核心 / 旧池专用口全部弃用。石墨基座 + 石墨池体，两排石墨电极（v3_electrode，带铜排）夹住中间电解液槽（v3_tank，作工艺核心）；东侧蓝窗 + 石英窗；正面中央 = 新终端 machine_console_electrolysis_pool（独立终端模型：电极窗 + 槽压/电流表 + H₂ 流量条 / 顶部母线 + 集气罩 / 东侧整流器）当控制器；顶部 gas_chamber 原位原样；液体口改用标准 machine_fluid_port。",
    "arc_furnace": "电弧炉：耐火砖基座 + 石墨炉壳 + 3 根石墨电极从炉顶插入熔池；正面两层共 10 格石英大窗；两端观察窗；石墨炉冠 + 排气。去掉 g35 拱 / g14 顶冠 / g36。",
    "wafer_saw": "开放式龙门划片机：白基座 + 后/侧白柜；中间完全敞开露出卡盘核心；上方龙门横梁（两端落在侧柜上）跨过卡盘，中央刀头罩下探到晶圆。正面/顶部开口，不包盒子。",
    "polisher": "CMP 抛光机：白基座 + 白柜；抛光盘核心在敞开的工作区；上方横梁 + 抛光头压向抛光盘；正面开放。去掉 g21 挡唇 / g15 顶栏 / g36 罩笼。",
    "clean_station": "清洗湿台：白基座 + 白色背/侧柜；中央水槽核心敞开；后墙上沿白顶 + 两个排气罩；正面开放。",
    "furnace_station": "高温氧化炉：石墨基座 + 石墨/钢封闭炉体；石英管核心贯穿三层；正面两层石英观察窗对准石英管；顶部排气罩。",
    "spin_coater": "匀胶机：白基座 + 白柜；旋涂卡盘位于敞开工作区；后上方黄光玻璃罩 + 排气；正面开放。",
    "develop_station": "显影湿台：白基座 + 白柜；4 格显影槽一字排开；槽上方黄光玻璃罩；后墙上沿白顶 + 排气；正面开放。",
    "etch_station": "蚀刻站：钢基座 + 石墨封闭等离子腔（etch_chamber 核心 31 格原样）；正面 3 格蓝玻璃观察窗 + 装载小窗；顶部排气。",
    "strip_station": "去胶站：钢基座 + 石墨腔体；正面 3 格蓝窗；顶部排气，后墙加高。",
    "inspect_station": "检测站：白基座 + 白柜；敞开工作区内的晶圆载台（高台顶到探头）；后立柱 + 显微镜核心；旁边一块显示屏。去掉 g11 顶拱 / g12。",
    "mask_writer": "掩模写入机：白基座 + 全封闭白柜机身；中央 3×3 电子束塔（蓝窗围着束柱）上到顶层，顶部炉帽 + 枪头核心；去掉 g29 薄桥架 16 格 / g36 / g21。",
    "sputter_station": "溅射台：钢基座 + 石墨真空腔（7×5 大腔体）；正面两层大蓝窗（中间中控台）、窗后留一格深的检修凹口；顶部中央靶材转盘核心被蓝窗围住 + 排气。去掉 g36 22 格 / g20 9 格。",
    "pellicle_station": "薄膜站：白基座 + 白柜；装载台核心（pellicle_mount_platen）在敞开工作区；后柜上方压头压向装载台 + 一块显示屏。去掉 g09 探针塔 / g21 / g36。",
    "die_attacher": "贴片机：铝基座 + 铝白柜；两个贴片台核心在敞开工作区；上方两个贴片头从背柜伸出；左侧显示屏。去掉 g07 细柱 / g12 龙门 / g36。",
    "wire_bonder": "键合机：铝基座 + 铝白柜；3 格热台核心在敞开工作区；上方铝龙门横梁 + 中央键合头（带焊线盘）。去掉 g07/g08/g06/g13/g36 拼凑。",
    "package_station": "塑封压机：钢基座 + 钢背墙；下模核心 + 上模 + 顶冠主缸（两格）+ 导柱 ×2，全部在 z=1 同一平面；正面和两侧开放（从东/西都能看到模具）。去掉 g15 16 格 / g14 顶冠 / g10 8 格 / g36。",
    "tester": "开放式测试机：白基座 + 白柜；晶圆载台（高台顶到探针卡）+ 探针卡核心（锚定格）；后柜支撑；旁边显示屏。去掉 g09 探针塔 / g21 / g36。",
    "sorting_table": "分选机：铝基座 + 高护栏传送带（5×3 带面，护栏到顶）+ 扫描头核心在带面上方 + 前后铝龙门横梁；三个出料口在东侧原位。",
    "magnetic_press": "磁场取向压机：Create 原生件（工业铁块 + 安山机壳 + 玻璃）搭成，结构最干净 —— 本轮保留现状，不重排。",
}

# ═══════════════════════════════════════════════════════════════════════════
# 3. 解析 / 构建
# ═══════════════════════════════════════════════════════════════════════════
ANCHOR_ROLES = {"CONTROLLER", "CORE", "ITEM_IN", "ITEM_OUT", "FE", "STRESS",
                "FLUID_IN", "FLUID_OUT", "GAS", "HEAT"}


def is_anchor(e):
    if e[2] in ("AIR", "IGNORED"):
        return False
    if e[2] in ANCHOR_ROLES:
        return True
    return not A.short_id(e[0]).startswith("machine_g")


def parse_grid(text):
    layers = []
    cur = None
    for raw in text.strip("\n").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("y="):
            cur = []
            layers.append(cur)
            continue
        cur.append(line.split())
    return layers


def build_after(spec, text):
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    layers = parse_grid(text)
    if len(layers) != sy:
        raise RuntimeError("%s 层数 %d != %d" % (spec["id"], len(layers), sy))
    for y, layer in enumerate(layers):
        if len(layer) != sz:
            raise RuntimeError("%s y=%d 行数 %d != %d" % (spec["id"], y, len(layer), sz))
        for z, row in enumerate(layer):
            if len(row) != sx:
                raise RuntimeError("%s y=%d z=%d 列数 %d != %d" % (spec["id"], y, z, len(row), sx))
    cur = copy.deepcopy(spec)
    cells = cur["cells_flat"]
    kept = KEPT_ANCHORS.get(spec["id"])          # None = 全部 anchor 原样保留
    anchors = 0
    for y in range(sy):
        for z in range(sz):
            for x in range(sx):
                i = (y * sz + z) * sx + x
                e = cells[i]
                tok = layers[y][z][x]
                anc = is_anchor(e)
                must_keep = anc and (kept is None or (x, y, z) in kept)
                if tok == "A":
                    if not must_keep:
                        raise RuntimeError("%s (%d,%d,%d) 不是必须保留的 anchor，却写了 A（当前 %s %s）"
                                           % (spec["id"], x, y, z, e[2], e[0]))
                    anchors += 1
                    continue
                if must_keep:
                    raise RuntimeError("%s (%d,%d,%d) 是必须保留的 anchor（%s %s），必须写 A，却写了 %r"
                                       % (spec["id"], x, y, z, e[2], e[0], tok))
                if tok == ".":
                    cells[i] = ("minecraft:air", -1, "AIR", ["minecraft:air"])
                elif tok in TOK2PART:
                    part = TOK2PART[tok]
                    if part in WIN_PARTS:
                        role = "GLASS"
                    elif part in CORE_PARTS:
                        role = "CORE"
                    else:
                        role = "SHELL"
                    cells[i] = ("unit_operations:" + part, -1, role, ["unit_operations:" + part])
                elif tok in SPECIAL_TOKENS:
                    bid, facing, role = SPECIAL_TOKENS[tok]
                    cells[i] = (bid, facing, role, [bid])
                else:
                    raise RuntimeError("%s (%d,%d,%d) 未知 token %r"
                                       % (spec["id"], x, y, z, tok))
    cur["source"] = "v3-proposal"
    return cur, anchors


def count_spec(spec):
    c = Counter()
    for e in spec["cells_flat"]:
        if e[2] in ("AIR", "IGNORED"):
            continue
        sid = A.short_id(e[0])
        c[sid] += 1
    return c


def diff_summary(before, after):
    cb, ca = count_spec(before), count_spec(after)
    keys = sorted(set(cb) | set(ca))
    out = []
    for k in keys:
        if cb.get(k, 0) != ca.get(k, 0):
            out.append((k, cb.get(k, 0), ca.get(k, 0)))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# 4. 渲染 + HTML
# ═══════════════════════════════════════════════════════════════════════════
def b64jpeg(im, quality=84):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def render_spec(spec, az=45.0, el=26.0, W=420):
    return A.render_machine(spec, az=az, el=el, W=W)


def render_part(part, W=150):
    _define_kit()
    tmp = {"id": "part", "sizeX": 1, "sizeY": 1, "sizeZ": 1,
           "controller": [0, 0, 0], "authoredMachineFacing": 2,
           "cells_flat": [("unit_operations:" + part, -1,
                           "GLASS" if part in WIN_PARTS else "SHELL",
                           ["unit_operations:" + part])],
           "source": "part"}
    return A.render_machine(tmp, az=45.0, el=26.0, W=W)


CSS = """
:root{--bg:#101216;--panel:#181b21;--panel2:#20242c;--line:#2e333d;--tx:#e8ebef;
--dim:#98a1af;--acc:#d9a441;--p0:#ff6b6b;--p1:#ffb057;--p2:#7fb2e5;--ok:#5ec27e}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:28px 32px 18px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#101216)}
h1{margin:0 0 6px;font-size:26px;letter-spacing:.5px}
h2{margin:34px 0 12px;font-size:19px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0 0 6px;font-size:17px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1480px;margin:0 auto;padding:0 20px 60px}
.stats{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px 14px;min-width:120px}
.stat b{display:block;font-size:20px;color:var(--acc)}
.stat span{color:var(--dim);font-size:12px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.pr b{color:var(--acc)}
.kit{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}
.kit .k{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.kit .k img{width:100%;max-width:150px;display:block;margin:0 auto;border-radius:6px;background:#14161a}
.kit .k code{font-size:11px;color:var(--dim)}
table{width:100%;border-collapse:collapse;font-size:12.5px;background:var(--panel);border:1px solid var(--line)}
th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--dim);font-weight:600;background:var(--panel2)}
td.c{text-align:center}
.p0{color:var(--p0)}.p1{color:var(--p1)}.p2{color:var(--p2)}.okc{color:var(--ok)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:18px 0;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:12px;padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.imgs{display:grid;grid-template-columns:1fr 1fr;gap:0;border-bottom:1px solid var(--line)}
.imgs .col{padding:10px 12px 12px}
.imgs .col+.col{border-left:1px solid var(--line)}
.imgs .lab{font-size:12px;color:var(--dim);margin-bottom:6px;letter-spacing:.5px}
.imgs img{width:100%;display:block;border-radius:8px;background:#16181d}
.body{padding:12px 16px 14px}
.note{color:var(--tx)}
.chg{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.chg span{font-family:Consolas,monospace;font-size:11.5px;background:#14171c;border:1px solid var(--line);border-radius:5px;padding:1px 7px}
.chg .down{color:var(--p0)}.chg .up{color:var(--ok)}
.audit{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;font-size:12px}
.audit span{background:#14171c;border:1px solid var(--line);border-radius:5px;padding:1px 8px}
.findings{margin:8px 0 0;padding-left:18px;color:var(--dim);font-size:12px}
@media(max-width:760px){.imgs{grid-template-columns:1fr}.imgs .col+.col{border-left:none;border-top:1px solid var(--line)}}
"""


HTML_HEAD = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>机械动力：工法 —— 23 台机器 · 视觉第三版（全新）</title>
<style>%s</style></head><body>
<header><div class="wrap">
<h1>机械动力：工法 · 23 台多方块机器 · 视觉第三版（全新重设计）</h1>
<div class="sub">2026-12-24 · 只读预览（未改 src / 未构建 / 未部署） · 对比基线 = 当前部署 jar 2aa343ba · 由 工具/gen_visual_v3_preview.py 生成</div>
<div class="stats">%s</div>
</div></header><div class="wrap">
"""


def build_html(rows, kit_imgs, before_imgs, after_imgs, before_res, after_res):
    out = []
    out.append(HTML_HEAD % (CSS, "".join(
        "<div class='stat'><b>%s</b><span>%s</span></div>" % (v, k) for k, v in rows["stats"])))
    # 原则
    out.append("<h2>一、这一版改了什么（设计口径）</h2><div class='principles'>")
    for b, t in rows["principles"]:
        out.append("<div class='pr'><b>%s</b><br>%s</div>" % (b, t))
    out.append("</div>")
    # kit
    out.append("<h2>二、v3 通用件（%d 件 · mockup 内存模型 · 复用现有 clean 贴图）</h2>" % len(kit_imgs))
    out.append("<div class='kit'>")
    for name, desc, b64 in kit_imgs:
        out.append("<div class='k'><img src='data:image/jpeg;base64,%s'>"
                   "<div><code>%s</code></div><div class='sub' style='font-size:11.5px'>%s</div></div>"
                   % (b64, name, esc(desc)))
    out.append("</div>")
    # summary table
    out.append("<h2>三、前后审计总表（analyze：P0 阻断 / P1 严重 / P2 观感）</h2>")
    out.append("<table><tr><th>机器</th><th>尺寸</th><th>现状 P0/P1/P2</th><th>v3 P0/P1/P2</th>"
               "<th>现状材质主占比</th><th>v3 材质主占比</th><th>现状 悬空/脱开</th><th>v3 悬空/脱开</th></tr>")
    tot_b = [0, 0, 0]
    tot_a = [0, 0, 0]
    for r in rows["table"]:
        tot_b = [tot_b[i] + r["before_sev"][i] for i in range(3)]
        tot_a = [tot_a[i] + r["after_sev"][i] for i in range(3)]
        out.append(
            "<tr><td><a href='#m-%s' style='color:var(--tx)'><b>%s</b></a></td><td>%s</td>"
            "<td class='c'><span class='p0'>%d</span>/<span class='p1'>%d</span>/<span class='p2'>%d</span></td>"
            "<td class='c'><span class='p0'>%d</span>/<span class='p1'>%d</span>/<span class='p2'>%d</span></td>"
            "<td class='c'>%.0f%%</td><td class='c'>%.0f%%</td><td class='c'>%d / %d</td><td class='c'>%d / %d</td></tr>"
            % (r["id"], esc(r["name"]), r["dims"],
               r["before_sev"][0], r["before_sev"][1], r["before_sev"][2],
               r["after_sev"][0], r["after_sev"][1], r["after_sev"][2],
               r["before_mat"] * 100, r["after_mat"] * 100,
               r["before_float"], r["before_detached"],
               r["after_float"], r["after_detached"]))
    out.append("<tr><td><b>合计</b></td><td></td><td class='c'><span class='p0'>%d</span>/<span class='p1'>%d</span>/<span class='p2'>%d</span></td>"
               "<td class='c'><span class='p0'>%d</span>/<span class='p1'>%d</span>/<span class='p2'>%d</span></td>"
               "<td colspan='4'></td></tr>"
               % (tot_b[0], tot_b[1], tot_b[2], tot_a[0], tot_a[1], tot_a[2]))
    out.append("</table>")
    # cards
    out.append("<h2>四、逐台 前 / 后</h2>")
    for r in rows["table"]:
        mid = r["id"]
        out.append("<div class='card' id='m-%s'>" % mid)
        out.append("<div class='hd'><h3>%s</h3><span class='id'>%s · %s</span>%s</div>"
                   % (esc(r["name"]), mid, r["dims"],
                      "<span class='tag'>保留现状</span>" if r.get("keep") else
                      "<span class='tag'>v3 重排</span>"))
        if mid in before_imgs:
            out.append("<div class='imgs'>"
                       "<div class='col'><div class='lab'>现状（before · 当前部署 jar）</div>"
                       "<img src='data:image/jpeg;base64,%s'></div>"
                       "<div class='col'><div class='lab'>v3（after · 全新提案）</div>"
                       "<img src='data:image/jpeg;base64,%s'></div></div>"
                       % (before_imgs[mid], after_imgs[mid]))
        out.append("<div class='body'>")
        out.append("<div class='note'>%s</div>" % esc(NOTES.get(mid, "")))
        if r["changes"]:
            out.append("<div class='chg'>" + "".join(
                "<span class='%s'>%s %d→%d</span>" % ("down" if c < b else "up", esc(k), b, c)
                for k, b, c in r["changes"]) + "</div>")
        if not r.get("keep"):
            out.append("<div class='audit'>"
                       "<span>网格 %d→%d 格</span>"
                       "<span>实体 %d→%d</span>"
                       "<span>空气 %d→%d</span>"
                       "<span>玻璃 %d→%d</span>"
                       "<span>材质主占比 %.0f%%→%.0f%%</span>"
                       "<span>P0/P1/P2 %d/%d/%d→%d/%d/%d</span></div>"
                       % (r["dims_cells"], r["dims_cells"], r["before_solid"], r["after_solid"],
                          r["before_air"], r["after_air"], r["before_glass"], r["after_glass"],
                          r["before_mat"] * 100, r["after_mat"] * 100,
                          r["before_sev"][0], r["before_sev"][1], r["before_sev"][2],
                          r["after_sev"][0], r["after_sev"][1], r["after_sev"][2]))
            if r["after_findings"]:
                out.append("<ul class='findings'>" + "".join(
                    "<li><b>%s %s</b> %s</li>" % (f["sev"], f["code"], esc(f["msg"]))
                    for f in r["after_findings"]) + "</ul>")
        out.append("</div></div>")
    # notes
    out.append("<h2>五、实装落点（拍板后）</h2>")
    out.append("<div class='principles'>")
    for b, t in rows["impl"]:
        out.append("<div class='pr'><b>%s</b><br>%s</div>" % (b, t))
    out.append("</div>")
    out.append("</div></body></html>")
    return "\n".join(out)


KIT_DESC = {
    "v3_base_white": "白基座（洁净）", "v3_base_steel": "钢基座（重型）",
    "v3_base_graphite": "石墨基座（炉/腔）", "v3_base_brick": "耐火砖基座（熔炉）",
    "v3_base_alu": "铝基座（后道）",
    "v3_cab_white": "白柜/墙板", "v3_cab_steel": "钢柜/墙板",
    "v3_cab_graphite": "石墨柜/腔壁", "v3_cab_brick": "耐火砖池壁",
    "v3_cab_alu": "铝白柜/墙板",
    "v3_win_blue": "蓝玻璃观察窗", "v3_win_yellow": "黄光玻璃窗",
    "v3_win_quartz": "石英观察窗（炉）", "v3_win_dark": "安全玻璃窗",
    "v3_roof_white": "白实心屋面", "v3_roof_steel": "钢实心屋面",
    "v3_roof_graphite": "石墨实心屋面", "v3_roof_brick": "砖砌炉冠",
    "v3_roof_vent": "白屋面 + 排气罩", "v3_roof_vent_g": "石墨屋面 + 排气罩",
    "v3_duct": "排气烟囱",
    "v3_post_white": "白立柱", "v3_post_steel": "钢立柱", "v3_post_alu": "铝立柱",
    "v3_beam_white": "龙门横梁（白）", "v3_beam_alu": "龙门横梁（铝 + 滑座）",
    "v3_stage": "电动载台（顶到探头）", "v3_crucible": "坩埚（熔硅可见）",
    "v3_rod": "提拉/束柱", "v3_tank": "开口槽", "v3_electrode": "石墨电极 + 铜排",
    "v3_blade_head": "刀头罩 + 刀片", "v3_arm_head": "贴片头",
    "v3_wire_head": "键合头 + 焊线盘", "v3_press_head": "压头",
    "v3_carrier_head": "抛光压头", "v3_screen": "显示屏柜",
    "v3_press_upper": "上模", "v3_press_ram": "主缸", "v3_press_column": "导柱",
    "v3_conveyor": "高护栏传送带", "v3_drive_low": "低矮驱动座（纳旋涂主轴）",
    "v3_term_chem": "化学反应池新终端（= machine_console_chemistry_pool 独立模型）",
    "v3_term_electro": "电解池新终端（= machine_console_electrolysis_pool 独立模型）",
    "machine_fluid_port": "标准流体口（复用现有方块）",
    "machine_gas_port": "标准气体口（复用现有方块）",
}


def analyze_one(spec, meta):
    findings, stats, _seams = A.analyze(spec, meta)
    sev = Counter(f["severity"] for f in findings)
    return {
        "sev": [sev.get("P0", 0), sev.get("P1", 0), sev.get("P2", 0)],
        "findings": [{"sev": f["severity"], "code": f["code"], "msg": f["msg"]}
                     for f in findings],
        "stats": stats,
        "floating": sum(1 for f in findings if f["code"] == "FLOATING"),
        "detached": len(stats.get("detached", [])),
        "mat": stats.get("topMaterialShare", 0.0),
        "solid": stats.get("solid", 0),
        "air": stats.get("air", 0),
        "glass": stats.get("glass", 0),
    }


def main():
    do_render = "--analyze" not in sys.argv
    os.makedirs(OUT, exist_ok=True)
    _define_kit()

    specs = A.parse_library() + [A.parse_pilot()]
    meta = A.load_meta()

    before = {s["id"]: s for s in specs}
    after = {}
    for s in specs:
        mid = s["id"]
        if mid == "magnetic_press":
            after[mid] = copy.deepcopy(s)
            continue
        sp, n_anchor = build_after(s, LAYOUTS[mid])
        after[mid] = sp
    # 校验 anchor：
    #   · 普通机器（KEPT_ANCHORS 里没有）：所有 anchor 逐格原样保留；
    #   · 两个池子：只有 KEPT_ANCHORS 列出的格原样保留，其余旧池方块（旧本体/核心/专用口）
    #     必须已被替换；且生成物里不得残留任何 DEPRECATED_OLD 方块。
    for mid in before:
        bcells = before[mid]["cells_flat"]
        acells = after[mid]["cells_flat"]
        kept = KEPT_ANCHORS.get(mid)
        for i, e in enumerate(bcells):
            if not is_anchor(e):
                continue
            x, y, z = A.cell_xyz(before[mid], i)
            if kept is None or (x, y, z) in kept:
                if e[:3] != acells[i][:3]:
                    raise RuntimeError("%s anchor (%d) 被改: %s → %s" % (mid, i, e[:3], acells[i][:3]))
            else:
                if e[:3] == acells[i][:3]:
                    raise RuntimeError("%s 旧池方块 (%d,%d,%d) %s 没有弃用"
                                       % (mid, x, y, z, e[0]))
        if mid in DEPRECATED_OLD:
            left = sorted({A.short_id(e[0]) for e in acells
                           if A.short_id(e[0]) in DEPRECATED_OLD[mid]})
            if left:
                raise RuntimeError("%s 生成物仍残留弃用方块: %s" % (mid, left))

    print("=== analyze ===")
    res_b, res_a = {}, {}
    for s in specs:
        mid = s["id"]
        rb = analyze_one(before[mid], meta)
        ra = analyze_one(after[mid], meta)
        res_b[mid], res_a[mid] = rb, ra
        print("%-18s before %d/%d/%d mat %.0f%% | after %d/%d/%d mat %.0f%% float %d det %d"
              % (mid, rb["sev"][0], rb["sev"][1], rb["sev"][2], rb["mat"] * 100,
                 ra["sev"][0], ra["sev"][1], ra["sev"][2], ra["mat"] * 100,
                 ra["floating"], ra["detached"]))
        if ra["sev"][0] or ra["sev"][1] or "--verbose" in sys.argv:
            for f in ra["findings"]:
                if f["sev"] != "P2" or "--verbose" in sys.argv:
                    print("     [%s %s] %s" % (f["sev"], f["code"], f["msg"][:120]))

    if not do_render:
        return

    # renders
    print("=== render ===")
    # kit 图：去重列出用到的所有件
    used = set()
    for mid in LAYOUTS:
        used |= set(LAYOUTS[mid].replace("\n", " ").split()) - {".", "A", "y=0", "y=1", "y=2", "y=3", "y=4", "y=5", "y=6", "y=7"}
    kit_tok2part = dict(TOK2PART)
    kit_tok2part.update({"tm": "v3_term_chem", "te": "v3_term_electro",
                         "fi": "machine_fluid_port", "fo": "machine_fluid_port",
                         "gp": "machine_gas_port"})
    kit_parts = {}
    for tok in sorted(used):
        part = kit_tok2part.get(tok)
        if part:
            kit_parts[part] = KIT_DESC.get(part, "")
    kit_imgs = []
    for part in sorted(kit_parts):
        im = render_part(part)
        if im is not None:
            kit_imgs.append((part, kit_parts[part], b64jpeg(im, 82)))
            print("kit", part)

    before_imgs, after_imgs = {}, {}
    for s in specs:
        mid = s["id"]
        if mid == "magnetic_press":
            continue
        im_b = render_spec(before[mid], az=45.0, el=26.0, W=460)
        im_a = render_spec(after[mid], az=45.0, el=26.0, W=460)
        before_imgs[mid] = b64jpeg(im_b)
        after_imgs[mid] = b64jpeg(im_a)
        print("render", mid)

    # table rows
    table = []
    for s in specs:
        mid = s["id"]
        rb, ra = res_b[mid], res_a[mid]
        sp_b, sp_a = before[mid], after[mid]
        keep = mid == "magnetic_press"
        table.append({
            "id": mid, "name": MACHINE_NAMES.get(mid, mid),
            "dims": "%d×%d×%d" % (sp_b["sizeX"], sp_b["sizeY"], sp_b["sizeZ"]),
            "dims_cells": sp_b["sizeX"] * sp_b["sizeY"] * sp_b["sizeZ"],
            "keep": keep,
            "before_sev": rb["sev"], "after_sev": ra["sev"],
            "before_mat": rb["mat"], "after_mat": ra["mat"],
            "before_float": rb["floating"], "before_detached": rb["detached"],
            "after_float": ra["floating"], "after_detached": ra["detached"],
            "before_solid": rb["solid"], "after_solid": ra["solid"],
            "before_air": rb["air"], "after_air": ra["air"],
            "before_glass": rb["glass"], "after_glass": ra["glass"],
            "changes": [] if keep else diff_summary(sp_b, sp_a),
            "after_findings": [] if keep else [f for f in ra["findings"]],
        })

    tb0 = sum(r["before_sev"][0] for r in table)
    tb1 = sum(r["before_sev"][1] for r in table)
    tb2 = sum(r["before_sev"][2] for r in table)
    ta0 = sum(r["after_sev"][0] for r in table)
    ta1 = sum(r["after_sev"][1] for r in table)
    ta2 = sum(r["after_sev"][2] for r in table)
    rows = {
        "stats": [
            ("机器", "23 台（22 台重排 + 磁压机保留）"),
            ("现状 P0/P1/P2", "%d / %d / %d" % (tb0, tb1, tb2)),
            ("v3 P0/P1/P2", "%d / %d / %d" % (ta0, ta1, ta2)),
            ("新通用件", "%d 件" % len(kit_imgs)),
            ("现状悬空/脱开", "%d / %d" % (sum(r["before_float"] for r in table),
                                         sum(r["before_detached"] for r in table))),
            ("v3 悬空/脱开", "%d / %d" % (sum(r["after_float"] for r in table),
                                         sum(r["after_detached"] for r in table))),
        ],
        "principles": [
            ("① 全新通用件 v3_x（%d 件）" % len(kit_imgs),
             "不再用 g01..g36 拼凑。基座/柜体/观察窗/屋面/排风/立柱/横梁/载台/坩埚/电极/压头/传送带 等按材质语义重做：主壳实心完整、无空栏杆、无薄网格。"),
            ("② g21 / g11 / g36 / g09 / g15 顶栏 / g05 罩笼 全停用",
             "薄网格、顶轨、开敞罩笼、装饰探针塔、墙顶栏杆、驱动座罩笼 —— 用户点名的「无意义重复组件」一次性清掉。"),
            ("③ 开放 vs 封闭按真实功能",
             "湿台/龙门/检测/测试/贴片/键合/分选/压机 = 开放，露出卡盘/刀头/探针/模具；蚀刻/去胶/氧化炉/溅射/掩模写入 = 封闭腔体 + 大玻璃观察窗。"),
            ("④ 划片机 = 开放式龙门锯切腔",
             "钢基座 + 白柜，中央开口露出卡盘核心，龙门横梁跨过卡盘、刀头罩下探 —— 不再包成实心方块。测试机 = 载台顶到探针卡 + 后柜支撑，开放可见。"),
            ("⑤ 材质统一：一机一主色",
             "洁净工位 = 白漆 + 钢灰 + 黄铜线 + 蓝玻璃；腔体/炉 = 石墨 + 钢；熔炉/化学 = 耐火砖 + 石墨；后道 = 铝 + 白 + 蓝；主材占比 ≥ 55%。"),
            ("⑥ 尺寸 / 端口 / 核心 / 朝向 —— 除两个池子外一格不动",
             "20 台的尺寸、FE/应力/物品/流体/气体端口、工艺核心、中控台位置与朝向按现状 anchor 原样保留；化学反应池 / 电解池按第 ⑦ 条改用新终端。"),
            ("⑦ 化学反应池 / 电解池：弃用旧方块，改用新终端",
             "旧 chemistry_pool / electrolysis_pool 方块、旧 chem_pool_liquor / electro_pool_core 核心、旧 chem_pool_* / electro_pool_* 专用口全部去掉；控制器 = machine_console_chemistry_pool / machine_console_electrolysis_pool 新终端（按 console_each_specs.py 的独立终端模型，放正面中央 (2,1,4)）；液体/气体口改用标准 machine_fluid_port / machine_gas_port；池体改用 v3 反应槽 / 电解液槽 + 石墨电极 + 池壁。"),
        ],
        "table": table,
        "impl": [
            ("① v3 通用件 & 贴图生成器",
             "在 工具/gen_machine_shapes.py（或新 gen_machine_v3_parts.py）登记 v3_* 盒表 + 材质贴图；贴图沿用现有 clean 材质族，按材质 key 生成而不是每件一套。"),
            ("② 层图写口",
             "本脚本 LAYOUTS 即新层图；实装时转成 gen_machine_specs.py 的 OVERRIDE_CELLS（或新 v3 spec 生成器），22 台逐格输出 MachineSpecsLibrary。"),
            ("③ 蓝图 / 结构件注册 / 自测",
             "gen_blueprint_machines.py 重生成 22 张中文蓝图；结构件 blockstate/model/loot/lang/JEI 登记 v3 件；自测补 v3 锚点/端口/计数判据。"),
            ("④ 旧件处置",
             "g21/g11/g36/g09/g05 等旧件定义可保留（不删 id），但新 spec 不再引用；旧存档成型机器需按新蓝图重搭。"),
        ],
    }

    html = build_html(rows, kit_imgs, before_imgs, after_imgs, res_b, res_a)
    hpath = os.path.join(OUT, "index.html")
    open(hpath, "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", hpath, len(html), "bytes")

    # audit json
    aj = {mid: {"before": res_b[mid], "after": res_a[mid]} for mid in before}
    open(os.path.join(OUT, "_audit.json"), "w", encoding="utf-8").write(
        json.dumps(aj, ensure_ascii=False, indent=1))

    # plan md
    plan = build_plan(table, res_b, res_a)
    open(os.path.join(OUT, "_plan.md"), "w", encoding="utf-8", newline="\n").write(plan)
    print("wrote plan")


def build_plan(table, res_b, res_a):
    L = []
    L.append("# 视觉第三版（全新）· 逐台清单 —— 给后续实装 agent\n")
    L.append("生成：2026-12-24。只读审计 + 内存里换 v3 通用件与层图出预览；未改 src、未构建、未部署、未 commit。\n")
    L.append("## 口径\n")
    L.append("- 新通用件 v3_*（mockup，预览内定义）：基座 / 柜体 / 观察窗 / 屋面 / 排风 / 立柱 / 横梁 / 载台 / 坩埚 / 电极 / 压头 / 传送带 等，全部复用现有 clean 贴图。")
    L.append("- **g21 / g11 / g36 / g09 / g15 顶栏 / g05 罩笼 全部停用**（gXX 旧件在新层图里 0 引用）。")
    L.append("- 尺寸 / 端口 / 核心 / 中控台 / 朝向 = 现状 anchor，一格不动（脚本已逐格校验；两个池子除外，见下）。")
    L.append("- **化学反应池 / 电解池**：弃用旧 `chemistry_pool` / `electrolysis_pool` 方块、旧 `chem_pool_liquor` / `electro_pool_core` 核心、旧 `chem_pool_*` / `electro_pool_*` 专用口；控制器改用 **新终端** `machine_console_chemistry_pool` / `machine_console_electrolysis_pool`（独立终端模型，正面中央 `(2,1,4)`；预览里以 mockup `v3_term_chem` / `v3_term_electro` 呈现）；液体/气体口改标准 `machine_fluid_port` / `machine_gas_port`；池体改 v3 槽 / 电极 + 池壁。生成物已断言 0 残留弃用方块。")
    L.append("- 磁压机保留现状。\n")
    L.append("## 总表\n")
    L.append("| 机器 | 尺寸 | 现状 P0/P1/P2 | v3 P0/P1/P2 | 现状主材 | v3 主材 | 现状悬空/脱开 | v3 悬空/脱开 |")
    L.append("|---|---|---|---|---|---|---|---|")
    for r in table:
        L.append("| %s `%s` | %s | %d/%d/%d | %d/%d/%d | %.0f%% | %.0f%% | %d/%d | %d/%d |" % (
            r["name"], r["id"], r["dims"],
            r["before_sev"][0], r["before_sev"][1], r["before_sev"][2],
            r["after_sev"][0], r["after_sev"][1], r["after_sev"][2],
            r["before_mat"] * 100, r["after_mat"] * 100,
            r["before_float"], r["before_detached"], r["after_float"], r["after_detached"]))
    L.append("")
    L.append("## 逐台层图 + 说明\n")
    for r in table:
        mid = r["id"]
        L.append("### %s `%s`（%s）\n" % (r["name"], mid, r["dims"]))
        L.append("- %s" % NOTES.get(mid, ""))
        if not r.get("keep"):
            L.append("- 变化：%s" % ", ".join("%s %d→%d" % c for c in r["changes"]))
            L.append("- v3 审计：P0/P1/P2 = %d/%d/%d；悬空 %d；脱开 %d" % (
                r["after_sev"][0], r["after_sev"][1], r["after_sev"][2],
                r["after_float"], r["after_detached"]))
            if r["after_findings"]:
                for f in r["after_findings"]:
                    L.append("  - %s %s：%s" % (f["sev"], f["code"], f["msg"]))
            L.append("```")
            L.append(LAYOUTS[mid].strip("\n"))
            L.append("```")
        L.append("")
    L.append("## 实装落点\n")
    L.append("1. 新件写口：在 `工具/gen_machine_shapes.py` 或新脚本登记 v3_* 盒表 + 贴图（材质 key 生成）。")
    L.append("2. spec 写口：把 LAYOUTS 转进 `工具/gen_machine_specs.py`，逐格输出 `MachineSpecsLibrary.java`（anchor 保持原样）。")
    L.append("3. 蓝图：`python 工具/gen_blueprint_machines.py` 重生成 22 张中文蓝图并 `--verify-only`。")
    L.append("4. 资源/自测：新结构件 blockstate / model / loot / lang / JEI / 创造栏；自测补 v3 锚点、端口唯一、蓝图读回判据。")
    L.append("5. 旧件：g21/g11/g36/g09/g05 定义保留不删 id，新 spec 不再引用；旧存档成型机器按新蓝图重搭。")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
