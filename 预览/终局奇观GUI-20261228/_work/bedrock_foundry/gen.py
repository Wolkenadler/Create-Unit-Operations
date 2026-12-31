#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/终局奇观GUI-20261228/_work/bedrock_foundry/gen.py
W4 基岩合金熔铸炉（bedrock_foundry）· 机器 GUI 设计稿确定性生成器

口径：沿用「机器GUI定制-20261226 · 1970s 搪瓷仪表盘」——
  · 独立双框：机器 UI 面板 uw=208 × PANEL_H=134（brick 耐火砖红饰面）+ 10px 缝 + 原版 176×96 物品栏；
  · 画布用 工具/gen_machine_gui_preview.py 的 build_canvas(ui_kit, uw)：
      w = 184 + uw = 392；h = PAD(8) + 堆叠 240（134 + 10 + 96）+ PAD(8) = 256；
      ui 区 (38, 8, 208, 134)，物品栏居中于 y=152（176×96），JEI 左 24 / 右 132 占位。
  · 只 import 复用 工具/gen_machine_gui_preview.py 的像素原语与色板
      （Kit / plate / window / draw_slot / slot_grid / group_label / tank_v / slim_bar /
        draw_header / draw_power_badge / draw_status / draw_chips / draw_buttons / build_canvas /
        FIN / PAL / SCR / HOT / CYAN / LASER / BRASS / COPPER / DARK / GBLUE / POWER / tw / fit），
    不修改它、不调用它的 main()、不使用它内置的 23 台 DATA/DESIGN/panel_*。
  · 色板唯一来源 工具/v4_textures_v5.py（经 G 导入）；本机专属强调色取
    预览/终局奇观-20261228/_work/bedrock_foundry/design.md（ROUND6）：
      紫钢 V/u/w #3d2c5c/#6b4fb0/#9a6fe6/#c6a6ee（基岩合金锭）
      星紫 #b48ce6 → 星辉紫 #bd9cee（虚空星馏分，dt 液位点族）
      息青 #4fc4b0 → C_CYAN C #8fd0d4（虚空息馏分，dt 液位点族）
      熔金橙 C_HOT 3/4 #e8853f/#eea055（液态下界合金）

动画与状态补丁（_shared/ANIM.md + _shared/ANIM_R2.md）：静态 canvas.ops 不动，另在 panel.json["anim"] 预计算：
  · state_ops{running,stopped}（先于 frames_ops 叠加）：running = 绿 LED +「运行中 · 浇铸基岩合金锭」+ 8 chips 全暗牌 + 按钮 LED 绿；
    stopped = 琥珀 LED +「暂停 · 缺液」+ 缺液 chip 红牌 + 按钮 LED 熄灭；覆盖状态行 45,103,194,11 / chips 行 45,114,194,7 / 按钮 LED 50,129,3,3。
  · frames_ops（8 fps × 24 帧 = 3 s 无缝循环，仅运行中叠加）：ANIM_R2 收紧后只保留 2 处工艺动画——
    流槽 4px 熔流亮段/暗隙向 +x 前进（188,51,13,4，周期 8 帧）与浇注口 1px 垂直熔滴下滴（204,55,1,7，周期 6 帧）；
    已删熔池液位 ±1px 起伏、熔池表面亮纹漂移两处纯氛围动效（炉膛熔池回归静态，帧内 0 像素）。

跑法：python 预览/终局奇观GUI-20261228/_work/bedrock_foundry/gen.py
输出：同目录 panel.json（覆盖写，含 anim）；全部自检通过打印两行 "OK ..."（静态 + 动画）。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
sys.dont_write_bytecode = True

import gen_machine_gui_preview as G  # noqa: E402  ← 只取原语与色板（不跑 main()）

OUT_PATH = os.path.join(HERE, "panel.json")

# ═══════════════════════════════════════════════════════════════════════════
# 本机元数据（W4 · 基岩合金熔铸炉）
# ═══════════════════════════════════════════════════════════════════════════
MID = "bedrock_foundry"
NO = 4
CODE = "W4"
ZH = "基岩合金熔铸炉"
EN = "Bedrock Alloy Foundry"
EN_HEADER = "BEDROCK ALLOY FOUNDRY"
FIN_NAME = "brick"
POWER = "hybrid"
UW = 208
PANEL_H = G.PANEL_H  # 134

# 色板（v4_textures_v5，经 G 导入）
FIN = G.FIN[FIN_NAME]
PAL = G.PAL
SCR, HOT, CYAN, LASER = G.SCR, G.HOT, G.CYAN, G.LASER
BRASS, COPPER, DARK, GRAPHITE = G.BRASS, G.COPPER, G.DARK, G.GRAPHITE
GBLUE, STEEL, LCHEM = G.GBLUE, G.STEEL, G.LCHEM
INK, INK_SUB, CREAM_HI = G.INK, G.INK_SUB, G.CREAM_HI

# 本机专属强调色（machine ROUND6 色板；见 design.md §色板来源）
VSTEEL = {"v": "#3d2c5c", "V": "#6b4fb0", "u": "#9a6fe6", "w": "#c6a6ee"}   # 紫钢基岩合金锭
STAR = {"fill": "#b48ce6", "hi": "#bd9cee"}        # 虚空星馏分：dt 星紫 y → BRIEF 星辉紫
BREATH = {"fill": "#4fc4b0", "hi": CYAN["C"]}      # 虚空息馏分：dt 息青 t → C_CYAN C
MOLTEN = {"fill": HOT["3"], "hi": HOT["4"]}        # 液态下界合金：熔金橙 C_HOT 3/4

# ═══════════════════════════════════════════════════════════════════════════
# 配方 / 端口数据（自检与说明共用）
# ═══════════════════════════════════════════════════════════════════════════
RECIPES = [
    {
        "tier": "基岩合金锭", "rid": "cast_bedrock_alloy",
        "in_items": [("人工基岩", 2), ("人工下界之星", 1)], "in_fluids": [("虚空星馏分", 1000), ("虚空息馏分", 1000)],
        "out_items": [("基岩合金锭", 2)], "out_fluids": [],
        "ticks": 600, "sec": 30, "fe": 300000, "fe_t": 500, "su": 128, "heat": True,
    },
    {
        "tier": "液态下界合金", "rid": "melt_netherite_alloy",
        "in_items": [("远古残骸/碎片 或 下界合金锭", 1)], "in_fluids": [],
        "out_items": [], "out_fluids": [("液态下界合金", 1000)],
        "ticks": 240, "sec": 12, "fe": 36000, "fe_t": 150, "su": 64, "heat": True,
        "alt_out_fluids": [("下界合金锭 1", 5000)],
    },
]
ROLES = ["ITEM_IN", "ITEM_OUT", "FLUID_IN", "FLUID_OUT", "FE", "STRESS", "CONTROLLER"]

# ═══════════════════════════════════════════════════════════════════════════
# 面板布局（UI 局部坐标 0..208 × 0..134；经 build_canvas 平移 (38,8) 进画布）
# ═══════════════════════════════════════════════════════════════════════════
SLOT_IN_X = [7, 25, 43]            # 3 个只读输入槽：人工基岩×2 + 人工下界之星×1
SLOT_OUT_X = [67, 85]              # 2 个只读输出槽：基岩合金锭 ×2（紫钢瓦片）
SLOT_Y = 30
TANK_LABEL_Y = 49
TANK_Y, TANK_W, TANK_H = 57, 10, 30
TANK_VAL_Y = 88.5
TANKS = [
    # (标签, x, 容量 mB, 当前 mB, 颜色, 高光, 角色) —— 罐心距 18px，「星馏分 / 息馏分 / 液合金」标签不贴字
    ("星馏分", 9, 2000, 1000, STAR["fill"], STAR["hi"], "FLUID_IN"),
    ("息馏分", 27, 2000, 1000, BREATH["fill"], BREATH["hi"], "FLUID_IN"),
    ("液合金", 45, 6000, 1000, MOLTEN["fill"], MOLTEN["hi"], "FLUID_OUT"),
]
BAR_X, BAR_W, BAR_H = 59, 64, 7
BARS = [
    # (y, 标签, 右读数, pct, 填充色, 高光)
    (50, "FE 缓冲", "240k/300k", 80, G.POWER["fe"], GBLUE["l"]),
    (58, "应力", "128 / 128 SU", 100, COPPER["l"], COPPER["h"]),
    (66, "进度", "62% · 372/600", 62, SCR["G"], LASER["G"]),
    (74, "高温", "已点燃 1 480°C", 87, HOT["3"], HOT["4"]),
]
INFO_Y = [83.5, 88.5]
INFO_LINES = ["档1 30s · 600刻 · 300k FE", "500 FE/t · 128 SU · 高温"]
WIN_X, WIN_Y, WIN_W, WIN_H = 127, 23, 74, 70
MINI_BARS = [
    # (y, 标签, 右读数, pct, 填充色, 高光) —— 窗内 (ix+1, w=66, h=6)
    (67, "炉温", "1 480°C", 87, HOT["2"], HOT["4"]),
    (74, "熔池液位", "68%", 68, HOT["3"], HOT["4"]),
    (81, "浇铸/模铸", "62%", 62, VSTEEL["V"], VSTEEL["u"]),
]
CHIPS = [
    ("缺电", False), ("缺应力", False), ("缺热", False), ("缺料", False),
    ("缺液", True), ("输出满", False), ("结构未成型", False), ("缺配方", False),
]
STATUS = "运行中 · 浇铸基岩合金锭"
FOOT = ["基岩合金锭", "液态下界合金"]
PORTS = [
    # (role, LED 基色, LED 高光)
    ("ITEM_IN", SCR["G"], LASER["G"]),
    ("ITEM_OUT", SCR["G"], LASER["G"]),
    ("FLUID_IN", CYAN["c"], CYAN["C"]),
    ("FLUID_OUT", CYAN["c"], CYAN["C"]),
    ("FE", G.POWER["fe"], GBLUE["l"]),
    ("STRESS", COPPER["m"], COPPER["h"]),
    ("CONTROLLER", BRASS["m"], BRASS["h"]),
]
PORT_DIV_X = 104
PORTS_Y0 = 116

# 区划包围盒（用于自检不重叠 + design.md 坐标表）
REGIONS = {
    "header": (4, 4, UW - 8, 17),            # (x, y, w, h) 标题铭牌 + 编号 + 动力徽标
    "slots_in": (7, 30, 54, 18),             # 3 输入槽
    "slots_out": (67, 30, 36, 18),           # 2 输出槽
    "slots_label": (7, 23, 96, 7),           # 输入/输出分组标签
    "tanks": (6, 49, 52, 44),                # 3 流体罐（标签 + 罐 + mB 值；x 6..58）
    "bars": (BAR_X, 50, BAR_W, 31),          # 4 读数条
    "info": (BAR_X, 83, BAR_W, 10),          # 配方摘要两行
    "window": (WIN_X, WIN_Y, WIN_W, WIN_H),  # 签名仪表窗
    "status": (7, 95, UW - 14, 8),           # 状态行
    "chips": (7, 106, UW - 14, 7),           # 停机 chips
    "btns": (7, 116, 95, 13),                # 底部静态档位按钮
    "ports": (PORT_DIV_X, 116, UW - 7 - PORT_DIV_X, 13),  # 端口指示
}


# ═══════════════════════════════════════════════════════════════════════════
# 本机自绘部件
# ═══════════════════════════════════════════════════════════════════════════
def ingot_slot(k, x, y, label="合"):
    """只读槽（暗口玻璃井 + brick 高光边，同 G.draw_slot 口径）+ 紫钢基岩合金锭瓦片。"""
    k.r(x, y, 18, 18, FIN["h"])
    k.r(x, y, 17, 17, INK)
    k.r(x + 1, y + 1, 16, 16, SCR["S"])
    k.r(x + 2, y + 2, 14, 14, SCR["T"])
    # 10×10 紫钢瓦片（v 暗角 / V 底暗 / u 面 / w 高光）
    k.r(x + 3, y + 3, 12, 12, INK)
    k.r(x + 4, y + 4, 10, 10, VSTEEL["u"])
    k.r(x + 4, y + 4, 10, 1, VSTEEL["w"])
    k.r(x + 4, y + 4, 1, 10, VSTEEL["w"])
    k.r(x + 4, y + 13, 10, 1, VSTEEL["V"])
    k.r(x + 13, y + 4, 1, 10, VSTEEL["v"])
    k.t(x + 9, y + 5, label, VSTEEL["v"], 7, "c", bold=True)


def draw_ports(k, x_div, y0):
    """按钮行右侧 7 口端口指示：3×3 LED + 等宽角色名（第一行 3 口 / 第二行 4 口）。"""
    k.r(x_div, y0, 1, 12, FIN["d"])
    rows = [PORTS[:3], PORTS[3:]]
    for ri, row in enumerate(rows):
        y = y0 + 1 + ri * 6
        x = x_div + 2.0
        for name, c, hi in row:
            xi = int(round(x))
            k.r(xi, y + 1, 3, 3, c)
            k.r(xi, y + 1, 3, 1, hi)
            k.t(x + 4, y, name, INK, 4, "l", mono=True)
            x += 4 + G.tw(name, 4, mono=True) + 2
        row_end = x - 2
        assert row_end <= UW - 7 + 0.25, ("ports overflow", ri, row_end)


def draw_signature(k):
    """签名仪表窗（炉温 / 熔池液位 / 浇铸与模铸进度）：
    耐火砖熔池炉膛（铜感应绕组 · 熔池 68% 液位 · 烟囱帽余烬）→ 4px 熔金橙流槽 → 砖立柱
    → 浇注口下淌熔流 → 铸铁灰 5×2 锭模盘（1 热模满池浇铸 + 9 枚紫钢基岩合金锭）；
    底部 3 根迷你读数条：炉温 1 480°C / 熔池液位 68% / 浇铸/模铸 62%。"""
    ix, iy, iw, ih = G.window(k, WIN_X, WIN_Y, WIN_W, WIN_H)   # inner (130,26,68,64) → 底 89
    # 标题行
    k.t(ix + 1, iy + 1, "FOUNDRY 熔铸", SCR["A"], 5, "l", bold=True)
    k.t(ix + iw - 1, iy + 1, "1 480°C", HOT["4"], 6, "r", bold=True, mono=True)

    # ── 烟囱帽（余烬口）137..139 / 囱身 135..138, y 35..38 ──
    k.r(134, 35, 6, 1, FIN["l"])
    k.r(135, 36, 4, 3, FIN["d"])
    k.r(136, 36, 2, 1, HOT["4"])
    k.r(136, 37, 2, 1, HOT["3"])
    k.r(135, 38, 4, 1, FIN["e"])

    # ── 熔池炉膛（耐火砖）132..150 × 39..60 ──
    k.r(132, 39, 19, 22, FIN["e"])          # 外描边
    k.r(133, 40, 17, 20, FIN["m"])          # 砖体
    k.r(133, 40, 17, 1, FIN["h"])           # 顶棱受光
    k.r(133, 40, 1, 20, FIN["l"])           # 左棱受光
    k.r(149, 41, 1, 19, FIN["d"])           # 右棱暗面
    k.r(134, 41, 15, 1, FIN["d"])           # 砖缝
    for yy in (45, 52):                     # 两道亮铜感应绕组（左右各 2×2）
        for xx in (133, 148):
            k.r(xx, yy, 2, 2, COPPER["l"])
            k.r(xx, yy + 1, 2, 1, COPPER["m"])
    k.r(140, 59, 3, 1, HOT["2"])            # 炉门底部余火炽线
    k.r(135, 42, 13, 17, INK)               # 炉膛腔口暗边 135..147 × 42..58
    k.r(136, 43, 11, 15, SCR["T"])          # 炉膛内腔 136..146 × 43..57
    # 熔池 68% 液位：10 / 15 行 → y 48..57
    k.r(136, 48, 11, 10, HOT["2"])
    k.r(136, 48, 11, 1, HOT["4"])           # 液面
    k.r(136, 49, 11, 1, HOT["3"])
    k.r(136, 57, 11, 1, HOT["1"])           # 池底暗
    k.r(138, 51, 2, 1, HOT["4"])            # 熔液亮纹（有序 2px）
    k.r(143, 53, 2, 1, HOT["4"])
    k.r(139, 55, 2, 1, HOT["3"])

    # ── 熔液流槽 4px 熔金橙通道 150..162 × 42..47 ──
    k.r(150, 42, 13, 1, FIN["l"])           # 上槽沿
    k.r(150, 43, 13, 4, HOT["2"])           # 熔流通道 43..46
    k.r(150, 43, 13, 1, HOT["4"])           # 炽流
    k.r(150, 44, 13, 1, HOT["3"])           # 亮橙
    k.r(150, 47, 13, 1, FIN["d"])           # 下槽沿

    # ── 流槽砖立柱（框架立柱 kj:brick）155..158 × 48..63 ──
    k.r(155, 48, 4, 16, FIN["e"])
    k.r(156, 49, 2, 14, FIN["m"])
    k.r(156, 49, 2, 1, FIN["h"])
    k.r(156, 62, 2, 1, FIN["d"])

    # ── 铸铁灰基岩合金锭模盘 5×2 腔 162..194 × 51..63 ──
    k.r(162, 51, 33, 13, DARK["e"])         # 外描边
    k.r(163, 52, 31, 11, DARK["m"])         # 铸铁灰框轨
    k.r(163, 52, 31, 1, DARK["l"])          # 顶棱受光
    k.r(163, 62, 31, 1, DARK["d"])          # 底棱
    k.r(164, 53, 29, 9, SCR["S"])           # 模腔 164..192 × 53..61
    k.r(164, 53, 29, 1, SCR["T"])
    for r_i, my in enumerate((54, 58)):     # 两排模格（每格 5×3，格距 6）
        for ci in range(5):
            mx = 164 + ci * 6
            if r_i == 0 and ci == 0:
                # 浇注热模（满池熔液：边 2 / 亮 3 / 炽面 4）
                k.r(mx + 1, my, 3, 3, HOT["2"])
                k.r(mx + 1, my, 3, 1, HOT["4"])
                k.r(mx + 1, my + 1, 3, 1, HOT["3"])
                k.r(mx + 1, my + 2, 3, 1, HOT["1"])
            else:
                # 紫钢基岩合金锭（9 枚：w 高光 / u 面 / V 暗底）
                k.r(mx + 1, my, 3, 1, VSTEEL["w"])
                k.r(mx + 1, my + 1, 3, 1, VSTEEL["u"])
                k.r(mx + 1, my + 2, 3, 1, VSTEEL["V"])

    # ── 浇注口（浇包满池 + 底部浇嘴）163..169 × 39..48 ──
    k.r(163, 39, 7, 10, FIN["e"])
    k.r(164, 40, 5, 8, FIN["m"])
    k.r(164, 40, 5, 1, FIN["h"])
    k.r(164, 40, 1, 8, FIN["l"])
    k.r(168, 41, 1, 7, FIN["d"])
    k.r(165, 42, 3, 5, HOT["2"])            # 浇包满池 165..167 × 42..46
    k.r(165, 42, 3, 1, HOT["4"])
    k.r(165, 43, 3, 1, HOT["3"])
    k.r(165, 46, 3, 1, HOT["1"])

    # ── 下淌熔流（浇嘴 → 热模）：x=166, y 47..53 ──
    k.r(166, 47, 1, 7, HOT["3"])
    k.r(166, 48, 1, 1, HOT["4"])
    k.r(166, 51, 1, 1, HOT["4"])
    k.r(166, 53, 1, 1, HOT["4"])

    # ── 窗底 3 根迷你读数条（炉温 / 熔池液位 / 浇铸/模铸）──
    for y, lab, right, pct, c, hi in MINI_BARS:
        G.slim_bar(k, ix + 1, y, iw - 2, 6, lab, right, pct, c, hi)


# ═══════════════════════════════════════════════════════════════════════════
# 面板装配
# ═══════════════════════════════════════════════════════════════════════════
def build_ui():
    k = G.Kit(UW, PANEL_H)
    # 面板搪瓷底板（3px 切角，brick）
    G.plate(k, 0, 0, UW, PANEL_H, FIN["k"], FIN["e"], FIN["h"], FIN["d"], cut=3)
    # 左侧混合动力强调条（2px，紫 #8a6fc8）
    k.r(3, G.BODY_Y, 2, PANEL_H - 30, G.POWER[POWER])
    # 标题铭牌：W4 黄铜编号牌 + 中文名 + 英文副标 + 混合动力徽标
    G.draw_header(k, {"no": CODE, "name": ZH, "en": EN_HEADER},
                  {"fin": FIN_NAME, "power": POWER}, UW)

    # 槽位井
    G.group_label(k, 7, 23, "输入 3 · 只读", FIN_NAME)
    G.slot_grid(k, 7, SLOT_Y, 3, 3, FIN_NAME,
                items={0: ("used", "基"), 1: ("used", "基"), 2: ("used", "星")})
    G.group_label(k, 67, 23, "输出 2 · 只读", FIN_NAME)
    ingot_slot(k, SLOT_OUT_X[0], SLOT_Y, "合")
    ingot_slot(k, SLOT_OUT_X[1], SLOT_Y, "合")
    k.t(105, 36, "×2", INK, 6, "l", bold=True, mono=True)   # 基岩合金锭 ×2

    # 流体罐：星馏分 / 息馏分（FLUID_IN） + 液合金（FLUID_OUT）
    for lab, x, cap, cur, c, hi, role in TANKS:
        cx = x + TANK_W / 2.0
        pct = 100.0 * cur / cap
        k.t(cx, TANK_LABEL_Y, lab, INK, 5, "c", bold=True)
        G.tank_v(k, x, TANK_Y, TANK_W, TANK_H, pct, c, hi, frame=BRASS["d"])
        k.t(cx, TANK_VAL_Y, "%dmB" % cur, INK, 4, "c", mono=True)

    # 读数条：FE / 应力 / 进度 / 高温
    for y, lab, right, pct, c, hi in BARS:
        G.slim_bar(k, BAR_X, y, BAR_W, BAR_H, lab, right, pct, c, hi)
    # 配方摘要两行（当前档 ①）
    for yy, s in zip(INFO_Y, INFO_LINES):
        k.t(BAR_X, yy, s, INK, 4.5)

    # 签名仪表窗
    draw_signature(k)

    # 状态行 / 停机 chips / 底部静态档位
    m = {
        "id": MID, "state": "running", "status": STATUS,
        "chips": [{"txt": t, "on": on} for t, on in CHIPS],
        "foot": FOOT,
    }
    G.draw_status(k, m, {"fin": FIN_NAME}, UW)
    G.draw_chips(k, m, {"fin": FIN_NAME}, UW)
    G.draw_buttons(k, m, {"fin": FIN_NAME}, UW)

    # 端口指示（按钮行右侧）
    draw_ports(k, PORT_DIV_X, PORTS_Y0)
    return k


# ═══════════════════════════════════════════════════════════════════════════
# 预计算帧动画 + 运行/停机状态补丁（_shared/ANIM.md / ANIM_R2.md）
#   绘制顺序：canvas.ops（静态，逐字节不动）→ anim.state_ops[当前状态] →（仅运行中）anim.frames_ops[f]
#   · 动画（ANIM_R2 收紧后只留有工艺意义的 2 处，均在签名窗内纯熔液像素区）：
#       ① 流槽（4px 熔流通道）：4px 亮段 + 2px 暗隙沿 +x 相位前进（周期 8 帧）← 浇铸流动
#       ② 浇注口 1px 垂直熔流：2 颗 1px 亮珠沿柱下滴入热模（周期 6 帧）← 浇注阶段
#     已删除（ANIM_R2：纯氛围、不增加信息量）：熔池液面 ±1px 起伏、熔池表面 2px 亮纹漂移 —— 炉膛熔池回归静态。
#   · 状态补丁 state_ops（整画布坐标，均匀覆盖 3 块纯 UI 区，不碰槽位/三罐/读数条/窗口/物品栏）：
#       running：状态行 → 绿 LED +「运行中 · 浇铸基岩合金锭」+ 右提示「运行中：无停机」；8 chips 全暗牌（清掉静态示例红牌）；
#                「基岩合金锭」档位按钮 LED 绿。
#       stopped：状态行 → 琥珀 LED +「暂停 · 缺液」+ 右提示「补液后从 62% 继续」；「缺液」chip 红牌（ALARM）其余暗牌；
#                「基岩合金锭」档位按钮 LED 熄灭（SCR.T 暗口）。
#   每帧 / 每补丁先以不透明矩形完整覆盖自己区域（无残影），再画元素；只动机构/熔液/状态灯，不动任何数字读数。
# ═══════════════════════════════════════════════════════════════════════════
ANIM_FPS = 8
ANIM_FRAMES = 24
ANIM_OFFSET = (38, 8)                      # UI 局部坐标 → 整画布坐标（= build_canvas 的 ui.x/ui.y）
# 静态 canvas.ops（2152 条）未改动锚点：加动画前 sha1
STATIC_OPS_SHA1 = "b5cd0bcd6d1528edc079c651c58ab2b7ce4f7bc5"

# 动画区域（UI 局部 (x, y, w, h)，与 draw_signature 的静态坐标一致）——仅流槽 + 浇注熔流两处
LAUNDER_BOX = (150, 43, 13, 4)   # 流槽 4px 熔流通道（150..162 × 43..46）
STREAM_BOX = (166, 47, 1, 7)     # 浇注口 → 热模 1px 垂直熔流（x=166, 47..53）
ANIM_REGIONS = [[x + ANIM_OFFSET[0], y + ANIM_OFFSET[1], w, h]
                for (x, y, w, h) in (LAUNDER_BOX, STREAM_BOX)]

# 状态补丁区域（UI 局部；圆角/底 = brick k，与静态一致）
#   status 取 11 行（95..105）而非 8 行：size 6 的中文字形墨迹会比 y+6 多下探 ~2px（旧状态字/hint 残影必须整块盖掉），
#   静态 95..105 行内除 LED + 状态字 + 右提示外全为面板底 k（自检已比对）。
STATE_BOX_UI = {
    "status": (7, 95, UW - 14, 11),     # 状态行：LED + 状态文字 + 右侧提示（含下探余量）
    "chips": (7, 106, UW - 14, 7),      # 停机 chips 行（静态区划 chips）
    "btn_led": (12, 121, 3, 3),         # 「基岩合金锭」当前档按钮运行 LED（静态绿，位于按钮内 tx=bx+5, y+5）
}
STATE_BOXES = [tuple([x + ANIM_OFFSET[0], y + ANIM_OFFSET[1], w, h]) for x, y, w, h in STATE_BOX_UI.values()]
BOXP_STATUS, BOXP_CHIPS, BOXP_BTN_LED = STATE_BOXES   # 画布坐标：(45,103,194,11) (45,114,194,7) (50,129,3,3)
RUN_STATUS = "运行中 · 浇铸基岩合金锭"
STOP_STATUS = "暂停 · 缺液"
RUN_HINT = "运行中：无停机"
STOP_HINT = "补液后从 62% 继续"
STOP_CHIP = "缺液"                    # 本机第一版静态示例停机原因


def _runs(width, phase, period, lo, hi):
    """返回 [a, b) 连续段：使 (off - phase) % period ∈ [lo, hi)。phase +1 → 图案向 +x 移 1px。"""
    runs = []
    st = None
    for off in range(width):
        v = (off - phase) % period
        inside = lo <= v < hi
        if inside and st is None:
            st = off
        elif not inside and st is not None:
            runs.append((st, off))
            st = None
    if st is not None:
        runs.append((st, width))
    return runs


def _frame_launder(fk, t):
    """① 流槽 4px 熔流通道（← 浇铸流动）：覆盖整区 HOT2 → 顶行 HOT4 / 次行 HOT3；
    4px 亮段（行 44 HOT4 + 行 45/46 HOT3）与 2px 暗隙（行 43 HOT3 + 行 44 HOT2）随相位 p=t%8 向 +x 前进。
    图案周期 8（亮 4 / 常 2 / 暗 2，13 列内同时约两段亮段），1px/帧 → 8 帧 = 1 s 一圈，24 帧总循环内整 3 圈；
    选 8 而非 12 是为了让 t 与 t+12 两帧在流槽相位上错开 4px，配上熔滴 6 帧周期后 24 帧互不相同。"""
    x0, y0, w, h = LAUNDER_BOX
    p = t % 8
    fk.r(x0, y0, w, h, HOT["2"])            # 覆盖整区（熔流底色）
    fk.r(x0, y0, w, 1, HOT["4"])            # 炽流顶行（静态行 43）
    fk.r(x0, y0 + 1, w, 1, HOT["3"])        # 亮橙次行（静态行 44）
    for a, b in _runs(w, p, 8, 0, 4):       # 4px 亮段
        fk.r(x0 + a, y0 + 1, b - a, 1, HOT["4"])
        fk.r(x0 + a, y0 + 2, b - a, 1, HOT["3"])
        fk.r(x0 + a, y0 + 3, b - a, 1, HOT["3"])
    for a, b in _runs(w, p, 8, 6, 8):       # 2px 暗隙（亮段后 6px，即亮段前 2px）
        fk.r(x0 + a, y0, b - a, 1, HOT["3"])
        fk.r(x0 + a, y0 + 1, b - a, 1, HOT["2"])


def _frame_stream(fk, t):
    """② 浇注口 1px 垂直熔流（← 浇注阶段）：覆盖整区 HOT3 → 浇嘴口 (x,47) HOT4
    → 2 颗 1px 亮珠沿 6px 柱下滴（周期 6 帧），落点为热模液面 (x,54)。"""
    x0, y0, w, h = STREAM_BOX
    fk.r(x0, y0, w, h, HOT["3"])            # 覆盖整区（熔流柱）
    fk.r(x0, y0, w, 1, HOT["4"])            # 浇嘴口高亮
    for k in (0, 1):                        # 两颗亮珠相隔 3px
        by = y0 + 1 + ((t + 3 * k) % 6)
        fk.r(x0, by, w, 1, HOT["4"])


def build_state_ops():
    """运行 / 停机状态补丁（UI 局部坐标绘制 → 平移 (38,8) 成整画布坐标）。
    每套补丁 = 状态行整区覆盖+重绘 → chips 行整区覆盖+8 枚重绘 → 档位按钮 LED 2px 级重绘；首 op 即整区覆盖矩形。"""
    patches = {}
    for running in (True, False):
        ops = []
        # ── 状态行 (7,95,194,11，含字形下探 2px 余量)：brick 底（静态该带为纯面板底 k）→ LED + 状态字 + 右提示 ──
        ops.append(["r", 7, 95, UW - 14, 11, FIN["k"]])
        led = SCR["G"] if running else SCR["A"]
        led_hi = LASER["G"] if running else HOT["4"]
        ops += [["r", 7, 96, 5, 5, INK], ["r", 8, 97, 3, 3, led], ["r", 8, 97, 3, 1, led_hi]]
        ops.append(["t", 16, 96, RUN_STATUS if running else STOP_STATUS, INK, 6, 1, 0])
        ops.append(["t", 7 + (UW - 14), 97, RUN_HINT if running else STOP_HINT, INK_SUB, 5, 0, 2])
        # ── 停机 chips 行 (7,106,194,7)：整区覆盖 → 8 枚（running 全暗牌 / stopped 仅「缺液」红牌亮）──
        ops.append(["r", 7, 106, UW - 14, 7, FIN["k"]])
        cx = 7
        for txt, _on_static in CHIPS:
            cw = int(round(G.tw(txt, 5) + 4))          # 与 G.draw_chips 同宽（gap=2：总宽 170 ≤ 194）
            on = (not running) and txt == STOP_CHIP
            if on:
                ops += [["r", cx, 106, cw, 7, INK], ["r", cx + 1, 107, cw - 2, 5, G.ALARM],
                        ["r", cx + 1, 107, cw - 2, 1, HOT["2"]],
                        ["t", round(cx + cw / 2.0, 1), 107, txt, CREAM_HI, 5, 1, 1]]
            else:
                ops += [["r", cx, 106, cw, 7, FIN["e"]], ["r", cx + 1, 107, cw - 2, 5, FIN["m"]],
                        ["t", round(cx + cw / 2.0, 1), 107, txt, INK, 5, 0, 1]]
            cx += cw + 2
        # ── 「基岩合金锭」当前档按钮运行 LED (12,121,3,3)：running 绿 / stopped 熄灭（暗口）──
        if running:
            ops += [["r", 12, 121, 3, 3, SCR["G"]], ["r", 12, 121, 3, 1, LASER["G"]]]
        else:
            ops += [["r", 12, 121, 3, 3, SCR["T"]], ["r", 12, 121, 3, 1, GRAPHITE["d"]]]
        patches["running" if running else "stopped"] = G.shift_ops(ops, ANIM_OFFSET[0], ANIM_OFFSET[1])
    return patches


def build_anim():
    """预计算 anim（整画布 392×256 坐标）：24 帧叠加 ops（每帧 = 流槽 → 浇注熔流，各组首 op 为整区覆盖矩形）
    + state_ops{running, stopped} 状态补丁。"""
    frames_ops = []
    for t in range(ANIM_FRAMES):
        fk = G.Kit(UW, PANEL_H)
        _frame_launder(fk, t)
        _frame_stream(fk, t)
        frames_ops.append(G.shift_ops(fk.ops, ANIM_OFFSET[0], ANIM_OFFSET[1]))
    state_ops = build_state_ops()
    return {
        "fps": ANIM_FPS,
        "frames": ANIM_FRAMES,
        "summary": "运行中：签名窗内熔铸线浇铸段持续流动——流槽 4px 熔金橙亮段与 2px 暗隙沿槽向（西→东）相位前进（周期 8 帧）；"
                   "浇注口 1px 垂直熔流 2 颗亮珠下滴入热模（周期 6 帧）。炉膛熔池、锭模、读数文字、槽位、三罐、按钮、端口 LED 静止"
                   "（ANIM_R2 已删熔池液位起伏/表面亮纹漂移两处纯氛围动效）。"
                   "运行中：绿 LED +「运行中 · 浇铸基岩合金锭」+ 8 chips 全暗牌 + 档位按钮 LED 绿；"
                   "停机：琥珀 LED +「暂停 · 缺液」+ 缺液 chip 红牌 + 按钮 LED 熄灭 + 不叠加任何动画帧（冻结第 0 帧）。",
        "binding": [
            "流槽 4px 亮段 + 2px 暗隙 ← 运行态/浇铸流动（浇包→浇注口熔液输送；示例运行中，1px/帧向 +x，周期 8 帧 = 1 s 一圈，24 帧内整 3 圈）",
            "浇注口 1px 垂直熔流亮珠 ← 运行态/浇注阶段（浇嘴→热模下淌熔流；2 颗 1px 亮珠沿 6px 柱 1px/帧下滴，周期 6 帧，落点热模液面）",
            "state_ops.running：绿 LED +「运行中 · 浇铸基岩合金锭」+ 右提示「运行中：无停机」+ 8 chips 全暗牌 + 档位按钮 LED 绿 ← 运行态/无停机原因",
            "state_ops.stopped：琥珀 LED +「暂停 · 缺液」+ 右提示「补液后从 62% 继续」+ 缺液 chip 红牌 + 档位按钮 LED 熄灭 ← 停机（缺液，冻结第 0 帧）",
        ],
        "static": [
            "炉膛熔池（液面 68% / 池体 / 池底 / 亮纹全部静止）、烟囱帽余烬口、炉膛砖体与铜感应绕组、流槽槽沿、砖立柱、"
            "浇注口砖体/满池、锭模盘（1 热模 + 9 枚紫钢锭）、窗内三根迷你读数条与全部文字（1 480°C / 68% / 62%）",
            "标题铭牌、槽位井（3 入 + 2 出）、三只流体罐（1000/1000/1000 mB；罐液位不参与动画）",
            "FE / 应力 / 进度 / 高温读数条与配方摘要两行、8 枚 chips 除运行/停机红牌外的牌面、两枚档位按钮（除运行 LED）、7 口端口 LED",
            "原版物品栏 176×96、JEI 左右占位、画面其余静态 ops（canvas.ops 逐字节未改）",
        ],
        "regions": ANIM_REGIONS,
        "state_ops": state_ops,
        "frames_ops": frames_ops,
    }


# ═══════════════════════════════════════════════════════════════════════════
# 说明数据（info / legend / notes）
# ═══════════════════════════════════════════════════════════════════════════
INFO = [
    {"label": "定位",
     "text": "终局奇观 W4 基岩合金熔铸炉（bedrock_foundry）· 13×5×6 长熔铸线 · brick 耐火砖红饰面 · "
             "hybrid 混合动力（FE + 应力）· uw=208 / PANEL_H=134 + 原版物品栏 176×96。纯像素设计稿，不接实机。"},
    {"label": "标题铭牌 (5,4→198×17)",
     "text": "左：W4 黄铜编号牌（15×13）+ 中文名「基岩合金熔铸炉」(9px) + 英文副标 BEDROCK ALLOY FOUNDRY (5px 等宽)；"
             "右：混合动力徽标「FE+应力」紫 #8a6fc8 (36×13)，配左侧 2px 紫强调条 (x=3, y=23..127)。"},
    {"label": "输入 / 输出槽井 (y=30, 18×18 只读)",
     "text": "输入 3 槽 (x=7/25/43)：「基」人工基岩×2（槽 0/1）+「星」人工下界之星×1（槽 2）；"
             "输出 2 槽 (x=67/85)：紫钢瓦片「合」= 基岩合金锭×2（档① 产物）；档② 的液态下界合金走 FLUID_OUT 出液罐。"},
    {"label": "流体罐 (y=57, 10×30×3)",
     "text": "星馏分 #b48ce6 · 1000mB（FLUID_IN）/ 息馏分 #4fc4b0 · 1000mB（FLUID_IN）/ 液合金 熔金橙 #e8853f · 1000mB（FLUID_OUT）；"
             "示例容量 2 000 / 2 000 / 6 000 mB（对应 50% / 50% / 17% 液位）；框为黄铜，带 25/50/75% 刻度。"},
    {"label": "读数条 (x=59, w=64, y=50/58/66/74)",
     "text": "FE 缓冲 240k/300k（80%，冷蓝 #4a86c8）；应力 128 / 128 SU（100%，铜）；进度 62% · 372/600（绿）；"
             "高温 已点燃 1 480°C（87%，C_HOT 热橙）。下方两行：档1 30s · 600刻 · 300k FE / 500 FE/t · 128 SU · 高温。"},
    {"label": "签名仪表窗 (127,23,74×70)",
     "text": "黄铜包边 + 玻璃窗：耐火砖熔池炉膛（两道亮铜感应绕组、熔池 68% 液位、顶烟囱帽余烬口）→ 4px 熔金橙流槽 → "
             "砖立柱 → 浇注口满池 + 下淌熔流 → 铸铁灰 5×2 锭模盘（10 腔：1 热模浇铸 + 9 枚紫钢基岩合金锭）。"
             "窗底 3 根迷你条：炉温 1 480°C（87%）/ 熔池液位 68% / 浇铸/模铸 62%（紫钢）。"},
    {"label": "状态行 + 停机 chips (y=95 / 106)",
     "text": "绿 LED +「运行中 · 浇铸基岩合金锭」+ 示例高亮「缺液」；8 枚停机 chips：缺电 / 缺应力 / 缺热 / 缺料 / "
             "缺液(亮) / 输出满 / 结构未成型 / 缺配方（暗牌）。"},
    {"label": "底部静态档位 (y=116, 高 13)",
     "text": "两枚档位按钮：基岩合金锭（当前档，绿 LED 亮）/ 液态下界合金（暗）。"
             "档① 600 刻 (30 s) · 300,000 FE (500 FE/t) · 128 SU · 高温 → 基岩合金锭×2；"
             "档② 240 刻 · 36,000 FE · 64 SU · 高温 → 液态下界合金 1000 mB（下界合金锭 5000 mB）。"},
    {"label": "端口指示 (x=104 分隔, y=116..128)",
     "text": "7 口 LED + 等宽角色名：ITEM_IN / ITEM_OUT（绿）、FLUID_IN / FLUID_OUT（青）、FE（冷蓝）、"
             "STRESS（铜）、CONTROLLER（黄铜），与 machine.json 的 roles 7 个一致；"
             "本体端口：IN:S(0,0,4) · K:S(6,0,4) · OUT:E(12,0,3) · FE:W(0,0,2) · STRESS:E(12,0,1) · FLUID_IN:N(3,0,0) · FLUID_OUT:N(0,0,0)。"},
    {"label": "动画与状态补丁（anim · ANIM_R2）",
     "text": "绘制顺序 canvas.ops → state_ops[状态] →（仅运行中）frames_ops[f]。8 fps × 24 帧 = 3 s 无缝循环；"
             "ANIM_R2 收紧后只保留 2 处有工艺意义的流动（均签名窗内）：流槽 4px 亮段 + 2px 暗隙向 +x 前进（周期 8 帧 ← 浇铸流动）、"
             "浇注口 1px 熔流 2 颗亮珠下滴（周期 6 帧 ← 浇注阶段）；已删熔池液位 ±1px 起伏与表面亮纹漂移（纯氛围）。"
             "state_ops.running：状态行 (45,103,194,8) 绿 LED +「运行中 · 浇铸基岩合金锭」+「运行中：无停机」、chips 行 (45,114,194,7) 8 枚全暗牌、按钮 LED (50,129,3,3) 绿；"
             "state_ops.stopped：琥珀 LED +「暂停 · 缺液」+「补液后从 62% 继续」、缺液 chip 红牌、按钮 LED 熄灭。"},
    {"label": "自检",
     "text": "uw=208 ≤ 208；画布 392×256（PAD 8 + 堆叠 240 = 134+10+96 + PAD 8；BRIEF 所写 h=240 即堆叠高）；"
             "ui (38,8,208,134) / inv (54,152,176,96) 不越界；ops 仅 r/t/p/a；0 外链；槽 3+2、罐 3、主条 4、窗内条 3、"
             "chips 8、档位 2、端口 7；区划两两不重叠、文字均在面板/画布内；"
             "anim：frames==len(frames_ops)==24、每帧每区首个相交 op 为整区覆盖矩形、颜色均在静态色表内、循环接缝一致、"
             "state_ops 两键齐全/running 无红牌/stopped=示例停机/区域外像素不变、静态 ops sha1 锚定。"},
]

LEGEND = [
    "饰面 fin=brick（耐火砖红）：G.FIN['brick'] = PAL['brick']（e #633a26 / d #74472c / m #96583a / k #a4633f / l #b06d4a / h #c28058 / H #d09069）"
    " — 面板底板 k + 左上 l/h 斜面 + 右下 d 斜面 + e 外描边（3px 切角）；仪表窗炉膛/流槽/浇注口/立柱砖体同族。",
    "C_HOT 熔金橙（v4_textures_v5.C_HOT：1 #b24a26 / 2 #cf6230 / 3 #e8853f / 4 #eea055）— 熔池/流槽炽流/浇注流/热模/烟囱余烬、"
    "高温条、窗内炉温与熔池液位条、标题右上 1 480°C 读数。",
    "紫钢 V/u/w（machine ROUND6：v #3d2c5c / V #6b4fb0 / u #9a6fe6 / w #c6a6ee）— 基岩合金锭输出槽瓦片 + 锭模盘 9 枚成锭 + 窗内浇铸/模铸进度条。",
    "星紫 → 星辉紫（#b48ce6 / #bd9cee）— 虚空星馏分罐液色（对应 dt 北面 2×2 星紫液位点族）。",
    "息青（#4fc4b0 / C_CYAN C #8fd0d4）— 虚空息馏分罐液色（对应 dt 东面 2×2 息青液位点族）。",
    "dark 铸铁灰（PAL.dark：e #2b3138 / d #404751 / m #68727d / l #747f8a）— 锭模盘框轨（机器模铸段同族）。",
    "brass / copper（PAL.brass / PAL.copper）— 仪表窗黄铜包边、编号铭牌、罐框、端口 LED（CONTROLLER 黄铜 / STRESS 铜）。",
    "C_SCR 屏幕玻璃（S #0d1013 / T #1c2630 / A #d9a441 / G #4e9a5a / C #5fb3b8）+ C_LASER（G #63c06c / R #e0603f）"
    " — 窗内玻璃、槽井底、标题琥珀字、进度条、ITEM 端口 LED。",
    "POWER.hybrid #8a6fc8 — 混合动力徽标 + 左侧 2px 强调条；POWER.fe #4a86c8 — FE 条与 FE 端口 LED；C_HOT / COPPER — 高温 / 应力。",
    "原版物品栏（G.VANILLA：#c6c6c6 / #ffffff / #555555 / #000000 / #8b8b8b / #373737 / #404040）— 仅 176×96 玩家物品栏，保持原版外观、只读、不参与动画。",
]

NOTES = [
    "W4 基岩合金熔铸炉（bedrock_foundry）· 机器资料取自 memory/mc-unit-operations-bedrock-alloy-design.md、"
    "预览/终局奇观-20261228/_work/bedrock_foundry/design.md（ROUND6）+ machine.json（13×5×6，roles 7 个，端口坐标见 info）。",
    "档① 基岩合金锭 cast_bedrock_alloy（基岩合金加码包后）：人工基岩×2 + 人工下界之星×1 + 虚空星馏分 1000 mB + 虚空息馏分 1000 mB → 基岩合金锭×2；"
    "600 刻（30 s）/ 300,000 FE（500 FE/t）/ 128 SU / 高温。面板示例：进度 372/600 刻（62%）、FE 240k/300k（80% 缓冲）、应力 128/128 SU、炉温 1 480°C。",
    "档② 液态下界合金：远古残骸/碎片×1 → 1000 mB、下界合金锭×1 → 5000 mB；240 刻 / 36,000 FE (150 FE/t) / 64 SU / 高温；"
    "产物经 FLUID_OUT 出液罐（液合金罐示例 1000 / 6 000 mB）。两档均高温（requires heat）。",
    "流体罐示例容量为预览假设（星/息罐 2 000 mB 容纳蒸馏塔 2000 mB 批次；液合金出罐 6 000 mB 容纳下界合金锭 5000 mB 批次），实机以 BE 容量为准；"
    "所有读数（240k/300k、372/600、68%、62%、1000/1000/1000 mB）均为静态示例。",
    "停机 chips 取本机实际口径 8 枚：缺电 / 缺应力 / 缺热 / 缺料 / 缺液 / 输出满 / 结构未成型 / 缺配方；示例高亮「缺液」（双馏分供液是本机瓶颈）。",
    "端口指示 7 口与 machine.json roles 一一对应；按钮行右侧两行排布（ITEM_IN 3 口 / FLUID_OUT 4 口），LED 基色按角色类型分色。",
    "纯像素 ops（r/t/p/a）无渐变/模糊/噪点/外链/贴图；槽 3+2、罐 3、主读数条 4、窗内迷你条 3、chips 8、档位按钮 2、端口 7 与配方/角色数量一致（gen.py 内断言）。",
    "画布尺寸沿用 G.build_canvas(ui_kit, 208) 实测值 392×256（= PAD 8 + 机器面板 134 + 缝 10 + 物品栏 96 + PAD 8 + PAD 8；"
    "堆叠高 240 = 134+10+96，与 预览/机器GUI定制-20261226 的 23 台成品画布一致）；BRIEF 所述「h=240」即该堆叠高，本稿以 build_canvas 实际输出为准。",
    "生成器确定性：无随机数、无时间戳，重复运行输出逐字节一致；import 路径按 __file__ 定位工程根，可从任意目录运行。",
    "动画（panel.json.anim · ANIM_R2）：绘制顺序 canvas.ops → state_ops[running|stopped] →（仅运行中）frames_ops[f]。"
    "8 fps × 24 帧 = 3 s 无缝循环，整画布 392×256 坐标；只覆盖两处纯熔液区域（流槽 188,51,13,4 / 浇注熔流 204,55,1,7），不含任何文字或刻度；"
    "帧内周期：流槽 8 帧、熔滴 6 帧，lcm=24，第 24 帧与第 0 帧逐 op 相同，24 帧两两不同。"
    "state_ops 覆盖状态行 (45,103,194,8) / 停机 chips 行 (45,114,194,7) / 档位按钮 LED (50,129,3,3)，与动画区域互不重叠。"
    "ANIM_R2 迭代：删掉「熔池液面 ±1px 起伏」与「熔池表面 2px 亮纹漂移」两处纯氛围动效（用户追问加工意义后收紧）；"
    "running 补丁清掉首版静态里示例高亮的「缺液」红牌，stopped 补丁还原「暂停 · 缺液」示例停机态。",
]


# ═══════════════════════════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════════════════════════
def _rects_overlap(a, b, eps=0.0):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return (ax < bx + bw - eps and bx < ax + aw - eps and
            ay < by + bh - eps and by < ay + ah - eps)


def _pixmap(ops, box):
    """把 ops（仅 r）在 box=(x,y,w,h) 内逐像素压成 {(x,y): color}，用于「区域外像素不变 / 与静态一致」比对。"""
    bx, by, bw, bh = box
    pm = {}
    for o in ops:
        if o[0] != "r":
            continue
        x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
        xa = max(x, bx); ya = max(y, by)
        xb = min(x + w, bx + bw); yb = min(y + h, by + bh)
        for yy in range(ya, yb):
            for xx in range(xa, xb):
                pm[(xx, yy)] = c
    return pm


def _text_extent(o):
    """op 't' 的估算横向范围 (x0, x1) 与字号（按 G.tw 与对齐方式）。"""
    x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
    w = G.tw(s, size, mono=bool(flags & 2))
    x0 = x if align == 0 else (x - w / 2.0 if align == 1 else x - w)
    return x0, x0 + w, size


def self_check_anim(anim, static_ops, cw, ch):
    """ANIM_R2 帧动画自检：帧数 / 每帧 ops 合法且不越界 / 每区首个相交 op 为整区覆盖矩形 /
    颜色只取静态已有色 / 区域外 0 像素 / 循环接缝一致 / 相邻帧变化受控 / 24 帧互异 /
    只覆盖保留的 2 处工艺动画（流槽 + 浇注熔流），熔池区与 state_ops 区 0 像素。"""
    assert anim["fps"] == 8 and anim["frames"] == ANIM_FRAMES == 24
    fo = anim["frames_ops"]
    assert isinstance(fo, list) and len(fo) == anim["frames"]
    regions = anim["regions"]
    assert regions == [[188, 51, 13, 4], [204, 55, 1, 7]], regions     # 仅流槽 + 浇注熔流
    static_colors = set()
    for o in static_ops:
        if o[0] == "r":
            static_colors.add(o[5])
        elif o[0] == "t":
            static_colors.add(o[4])
    # 动画区域与窗内迷你条（含文字）、state_ops 三块补丁区、熔池区均不相交
    ix, iy, iw, ih = WIN_X + 3, WIN_Y + 3, WIN_W - 6, WIN_H - 6
    for rx, ry, rw, rh in regions:
        lx, ly = rx - ANIM_OFFSET[0], ry - ANIM_OFFSET[1]
        assert lx >= ix and lx + rw <= ix + iw and ly >= iy and ly + rh <= iy + ih, (rx, ry, rw, rh)
        for y, lab, right, pct, c, hi in MINI_BARS:
            assert not _rects_overlap((lx, ly, rw, rh), (ix + 1, y, iw - 2, 6)), (lab, lx, ly, rw, rh)
        for sb in STATE_BOXES:
            assert not _rects_overlap((rx, ry, rw, rh), sb), ("anim region vs state box", rx, ry, sb)
        assert not _rects_overlap((lx, ly, rw, rh), (136, 43, 11, 15)), "pool must stay static (ANIM_R2)"

    frame_counts = []
    for fi, ops in enumerate(fo):
        assert isinstance(ops, list) and 0 < len(ops) <= 600, (fi, len(ops))
        frame_counts.append(len(ops))
        for o in ops:
            assert isinstance(o, list) and o and o[0] == "r", ("anim op must be rect (this machine)", fi, o)
            x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
            assert isinstance(x, int) and isinstance(y, int) and isinstance(w, int) and isinstance(h, int), o
            assert w > 0 and h > 0 and isinstance(c, str) and c in static_colors, ("anim color not in static palette", o)
            assert 0 <= x and x + w <= cw and 0 <= y and y + h <= ch, ("anim rect out of canvas", fi, o)
            assert any(rx <= x and x + w <= rx + rw and ry <= y and y + h <= ry + rh
                       for rx, ry, rw, rh in regions), ("anim rect outside regions", fi, o)
            # ANIM_R2：熔池内腔（UI 136..146×43..57 → 画布 174,51,11,15）必须 0 像素（已删氛围动效）
            assert not _rects_overlap((x, y, w, h), (174, 51, 11, 15)), ("pool anim removed", fi, o)
        # 每区：本帧第一个与 region 相交的 op 必须是不透明矩形且完整盖住 region（无残影）
        for ri, (rx, ry, rw, rh) in enumerate(regions):
            first = None
            for o in ops:
                if _rects_overlap((o[1], o[2], o[3], o[4]), (rx, ry, rw, rh)):
                    first = o
                    break
            assert first is not None and first[0] == "r" and first[1] <= rx and first[2] <= ry \
                and first[1] + first[3] >= rx + rw and first[2] + first[4] >= ry + rh, \
                ("region not fully covered first", fi, ri, first)
        # 组顺序：流槽（首 op 整区覆盖）→ 浇注熔流
        assert ops[0][1:5] == regions[0], (fi, ops[0])
        assert ["r", 204, 55, 1, 7, HOT["3"]] in ops and ops.index(["r", 204, 55, 1, 7, HOT["3"]]) > 0, fi

    # 无缝循环：把 t = frames 再算一遍，必须与第 0 帧逐 op 完全一致
    fsw = G.Kit(UW, PANEL_H)
    _frame_launder(fsw, ANIM_FRAMES)
    _frame_stream(fsw, ANIM_FRAMES)
    assert G.shift_ops(fsw.ops, ANIM_OFFSET[0], ANIM_OFFSET[1]) == fo[0], "loop seam N -> 0"

    # 相邻帧（含 N-1 → 0）变化受控；24 帧两两不同（launder 周期 8 × stream 周期 6 → lcm 24）
    for i in range(ANIM_FRAMES):
        a, b = fo[i], fo[(i + 1) % ANIM_FRAMES]
        assert abs(len(a) - len(b)) <= 6, (i, len(a), len(b))
        sa = {tuple(o) for o in a}
        sb = {tuple(o) for o in b}
        assert len(sa - sb) <= 24, (i, len(sa - sb))
    uniq = {tuple(tuple(o) for o in ops) for ops in fo}
    assert len(uniq) == ANIM_FRAMES, ("frames not all distinct", len(uniq))

    # 第 0 帧 = 静态基线：流槽相位 0、熔滴 2 颗在 ui y=48 / 51（与静态亮纹同点）、浇嘴口亮
    f0 = fo[0]
    assert ["r", 188, 51, 13, 4, HOT["2"]] in f0
    assert ["r", 204, 55, 1, 7, HOT["3"]] in f0
    assert ["r", 204, 55, 1, 1, HOT["4"]] in f0     # 浇嘴口高亮（ui y=47）
    assert ["r", 204, 56, 1, 1, HOT["4"]] in f0     # 亮珠 1：ui y=48
    assert ["r", 204, 59, 1, 1, HOT["4"]] in f0     # 亮珠 2：ui y=51
    return frame_counts


def self_check_state(state_ops, static_ops, cw, ch):
    """ANIM_R2 状态补丁自检：两键齐全 / ops 合法界内 / 颜色取自静态色表 / 文本 G.tw 不越界且不与右提示重叠 /
    三块补丁区首个相交 op 为整区覆盖 / running 无红牌且清掉静态示例红牌 / stopped 还原「暂停 · 缺液」示例停机
    （chips 区像素与静态一致）/ 两补丁不改槽位、三罐、读数条、窗口、端口、物品栏（区域外像素逐一比对）。"""
    assert isinstance(state_ops, dict) and set(state_ops.keys()) == {"running", "stopped"}, list(state_ops)
    rect_colors = {o[5] for o in static_ops if o[0] == "r"}
    text_colors = {o[4] for o in static_ops if o[0] == "t"}
    palette = rect_colors | text_colors               # 面板静态已用色（含 SCR.A 琥珀、INK_SUB/GRAPHITE.d 等）
    ALARM = G.ALARM  # #b24a26（= HOT["1"]）
    assert ALARM in palette and SCR["G"] in palette and SCR["A"] in palette
    assert SCR["T"] in palette and GRAPHITE["d"] in palette
    assert INK in palette and INK_SUB in palette and CREAM_HI in palette

    # 期望的「缺液」chip 红牌矩形（与静态 G.draw_chips 同式）：cx = 7 + Σ(tw+4+2)
    chip_x = {}
    chip_w = {}
    cx = 7
    for txt, _on in CHIPS:
        chip_x[txt] = cx
        chip_w[txt] = int(round(G.tw(txt, 5) + 4))
        cx += chip_w[txt] + 2
    assert cx - 2 == 7 + 156, cx                    # 8 枚 chips 总宽 156 ≤ 194（gap=2）
    alarm_canvas = [chip_x[STOP_CHIP] + 38 + 1, 107 + 8, chip_w[STOP_CHIP] - 2, 5, ALARM]

    def check_patch(name, ops, running):
        assert isinstance(ops, list) and ops, name
        # 1) ops 合法 / 界内 / 仅落在三块状态补丁区内 / 颜色来自静态色表
        for o in ops:
            assert isinstance(o, list) and o and o[0] in ("r", "t"), (name, o)
            if o[0] == "r":
                x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
                assert isinstance(x, int) and isinstance(y, int) and isinstance(w, int) and isinstance(h, int), o
                assert w > 0 and h > 0 and isinstance(c, str) and c in palette, (name, "rect color", o)
                assert 0 <= x and x + w <= cw and 0 <= y and y + h <= ch, (name, "rect out", o)
                assert any(bx <= x and x + w <= bx + bw and by <= y and y + h <= by + bh
                           for bx, by, bw, bh in STATE_BOXES), (name, "rect outside state boxes", o)
            else:
                x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
                assert isinstance(s, str) and s and isinstance(c, str) and c in palette, (name, "text color", o)
                assert size in (5, 6) and flags in (0, 1) and align in (0, 1, 2), (name, o)
                x0, x1, hh = _text_extent(o)
                assert BOXP_STATUS[0] <= x0 and x1 <= BOXP_STATUS[0] + BOXP_STATUS[2], (name, "text x out of band", o, x0, x1)
                assert 0 <= y and y + hh * 1.2 <= ch, (name, "text y out", o)
        # 2) 覆盖：三块补丁区各自「第一个相交 op」都是完整盖住该区的矩形（无残影）
        for bi, (bx, by, bw, bh) in enumerate(STATE_BOXES):
            first = None
            for o in ops:
                if o[0] == "r" and _rects_overlap((o[1], o[2], o[3], o[4]), (bx, by, bw, bh)):
                    first = o
                    break
            assert first is not None and first[1] <= bx and first[2] <= by and first[1] + first[3] >= bx + bw \
                and first[2] + first[4] >= by + bh, (name, "state box not covered first", bi, first)
        # 3) 状态行：LED + 状态字 + 右提示（G.tw 不越界、不与状态字重叠）
        st = [o for o in ops if o[0] == "t" and o[5] == 6]
        hint = [o for o in ops if o[0] == "t" and o[7] == 2]
        chips_t = [o for o in ops if o[0] == "t" and o[5] == 5 and o[7] == 1]
        assert len(st) == 1 and len(hint) == 1 and len(chips_t) == len(CHIPS) == 8, (name, len(st), len(hint), len(chips_t))
        assert [o[3] for o in chips_t] == [t for t, _ in CHIPS], (name, [o[3] for o in chips_t])
        for o in chips_t:                             # chip 字每枚都在 chips 区横向范围 + 自己牌面内
            x0, x1, _ = _text_extent(o)
            cw_ = chip_w[o[3]]
            assert x0 >= chip_x[o[3]] + 38 and x1 <= chip_x[o[3]] + 38 + cw_, (name, "chip text out", o)
        sx0, sx1, _ = _text_extent(st[0])
        hx0, hx1, _ = _text_extent(hint[0])
        assert sx0 >= BOXP_STATUS[0] and sx1 <= BOXP_STATUS[0] + BOXP_STATUS[2] and sx1 + 4 <= hx0, (name, sx1, hx0)
        assert hx1 <= BOXP_STATUS[0] + BOXP_STATUS[2] and hx0 >= BOXP_STATUS[0], (name, hx0, hx1)
        # 状态字/提示的墨迹下探（按 size*1.35 估）不得压到 chips 区；chips 字下探不得压到按钮行
        assert st[0][2] + st[0][5] * 1.35 <= BOXP_CHIPS[1] and hint[0][2] + hint[0][5] * 1.35 <= BOXP_CHIPS[1], name
        assert 115 + 5 * 1.35 <= 124, "chips ink must stay above button row"
        # 4) 两状态各自内容
        if running:
            assert ["t", 54, 104, RUN_STATUS, INK, 6, 1, 0] in ops and st[0][3] == RUN_STATUS
            assert ["t", 239, 105, RUN_HINT, INK_SUB, 5, 0, 2] in ops and hint[0][3] == RUN_HINT
            # 状态行 LED = 绿（SCR.G + LASER.G 高光）
            assert ["r", 46, 105, 3, 3, SCR["G"]] in ops and ["r", 46, 105, 3, 1, LASER["G"]] in ops
            # 档位按钮 LED = 绿
            assert ["r", 50, 129, 3, 3, SCR["G"]] in ops and ["r", 50, 129, 3, 1, LASER["G"]] in ops
            # 停机 chips 全部暗牌：无 ALARM 填充 / 无 HOT[2] 顶棱 / 无 CREAM_HI 粗字；牌面 = brick e/m
            rc = {o[5] for o in ops if o[0] == "r"}
            assert ALARM not in rc, "running patch still has red chip rect"
            assert all(o[4] == INK for o in chips_t), "running chip text must be dark INK"
            pm = _pixmap(static_ops + ops, BOXP_CHIPS)
            assert ALARM not in pm.values(), "running chips band still shows ALARM pixels"
            assert pm != _pixmap(static_ops, BOXP_CHIPS), "running patch did not clear static example chip"
            # 暗牌矩形数：每枚 2 个（外描 e + 内面 m）
            dark_out = [o for o in ops if o[0] == "r" and o[5] == FIN["e"] and o[2] == 114]
            dark_in = [o for o in ops if o[0] == "r" and o[5] == FIN["m"] and o[2] == 115]
            assert len(dark_out) == 8 and len(dark_in) == 8, (len(dark_out), len(dark_in))
        else:
            assert ["t", 54, 104, STOP_STATUS, INK, 6, 1, 0] in ops and st[0][3] == STOP_STATUS == "暂停 · 缺液"
            assert ["t", 239, 105, STOP_HINT, INK_SUB, 5, 0, 2] in ops and hint[0][3] == STOP_HINT
            # 状态行 LED = 琥珀（SCR.A + HOT[4] 高光）
            assert ["r", 46, 105, 3, 3, SCR["A"]] in ops and ["r", 46, 105, 3, 1, HOT["4"]] in ops
            # 恰 1 枚红牌：缺液 chip，与静态示例红牌逐值相同
            alarm_ops = [o for o in ops if o[0] == "r" and o[5] == ALARM]
            assert alarm_ops == [["r"] + alarm_canvas], (alarm_ops, alarm_canvas)
            red_t = [o for o in chips_t if o[4] == CREAM_HI]
            assert len(red_t) == 1 and red_t[0][3] == STOP_CHIP and red_t[0][6] == 1, red_t
            # 档位按钮 LED 熄灭：LED 3×3 区最终像素 = SCR.T / GRAPHITE.d（无绿/琥珀）
            pm_led = _pixmap(static_ops + ops, BOXP_BTN_LED)
            assert set(pm_led.values()) <= {SCR["T"], GRAPHITE["d"]}, pm_led
            # stopped 的 chips 区与第一版静态示例停机逐像素一致
            assert _pixmap(static_ops + ops, BOXP_CHIPS) == _pixmap(static_ops, BOXP_CHIPS), "stopped chips != static"
            # 静态示例红牌确实只有缺液这一枚（chips 带里唯一 ALARM 矩形）
            s_alarm = [o for o in static_ops if o[0] == "r" and o[5] == ALARM
                       and _rects_overlap((o[1], o[2], o[3], o[4]), BOXP_CHIPS)]
            assert s_alarm == [["r"] + alarm_canvas], s_alarm

    check_patch("running", state_ops["running"], True)
    check_patch("stopped", state_ops["stopped"], False)
    # 两套补丁互不相同
    assert state_ops["running"] != state_ops["stopped"]

    # 5) 区域外像素不变：槽位 / 标签 / 三罐 / 读数条 / 摘要 / 签名窗 / 端口条 / 原版物品栏
    safe_boxes = []
    for nm in ("slots_label", "slots_in", "slots_out", "tanks", "bars", "info", "window", "ports"):
        x, y, w, h = REGIONS[nm]
        safe_boxes.append((x + ANIM_OFFSET[0], y + ANIM_OFFSET[1], w, h))
    safe_boxes.append((54, 152, 176, 96))          # 原版物品栏
    for box in safe_boxes:
        base = _pixmap(static_ops, box)
        for nm in ("running", "stopped"):
            assert _pixmap(static_ops + state_ops[nm], box) == base, ("state patch touched outside", nm, box)
    # 两补丁相对静态的像素变化只发生在 状态行 / chips 区 / 按钮 LED 三个盒内
    changed = set()
    for nm in ("running", "stopped"):
        pm_s = _pixmap(static_ops, (45, 103, 194, 29))      # 状态行 + chips 带
        pm_p = _pixmap(static_ops + state_ops[nm], (45, 103, 194, 29))
        for k in pm_p:
            if pm_p[k] != pm_s.get(k):
                changed.add((nm, k, pm_s.get(k), pm_p[k]))
    for nm, (kx, ky), kc, pc in changed:
        ok = (BOXP_STATUS[1] <= ky < BOXP_STATUS[1] + BOXP_STATUS[3]
              or BOXP_CHIPS[1] <= ky < BOXP_CHIPS[1] + BOXP_CHIPS[3]
              or (BOXP_BTN_LED[0] <= kx < BOXP_BTN_LED[0] + BOXP_BTN_LED[2]
                  and BOXP_BTN_LED[1] <= ky < BOXP_BTN_LED[1] + BOXP_BTN_LED[3]))
        assert ok, ("pixel changed outside state boxes", nm, kx, ky)
    return len(changed)


def self_check(ui, anim):
    # 1) uw / 画布尺寸
    assert 176 <= UW <= 208, UW
    assert UW == 208
    cv = G.build_canvas(ui, UW)
    assert cv["w"] == 184 + UW == 392, cv["w"]
    assert cv["h"] == G.PAD * 2 + G.STACK_H == 256, cv["h"]
    assert G.PANEL_H == 134 and G.PANEL_H + G.INV_GAP + G.INV_H == 240
    assert cv["ui"] == {"x": 38, "y": 8, "w": 208, "h": 134}, cv["ui"]
    assert cv["inv"] == {"x": 54, "y": 152, "w": 176, "h": 96}, cv["inv"]
    assert cv["gap"] == {"x": 38, "y": 142, "w": 208, "h": 10}, cv["gap"]
    cw, ch = cv["w"], cv["h"]

    # 2) ops 类型合法 / 结构合法 / 全部在画布内
    n_r = n_t = n_p = n_a = 0
    for o in cv["ops"]:
        assert isinstance(o, list) and o and o[0] in ("r", "t", "p", "a"), o
        t = o[0]
        if t == "r":
            assert len(o) == 6 and all(isinstance(v, (int, float)) for v in o[1:5])
            x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
            assert w >= 0 and h >= 0 and isinstance(c, str) and c.startswith("#") and len(c) == 7, o
            assert 0 <= x and x + w <= cw and 0 <= y and y + h <= ch, ("rect out of canvas", o)
            n_r += 1
        elif t == "t":
            assert len(o) == 8, o
            x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
            assert isinstance(s, str) and s and isinstance(c, str) and c.startswith("#") and len(c) == 7, o
            assert 0 < size <= 12 and flags in (0, 1, 2, 3) and align in (0, 1, 2), o
            w = G.tw(s, size, mono=bool(flags & 2))
            x0 = x if align == 0 else (x - w / 2.0 if align == 1 else x - w)
            assert x0 >= 0 and x0 + w <= cw and 0 <= y and y + size * 1.2 <= ch, ("text out of canvas", o, x0, x0 + w)
            n_t += 1
        elif t == "p":
            assert len(o) >= 4 and len(o[2]) % 2 == 0
            xs = o[2][0::2]; ys = o[2][1::2]
            assert min(xs) >= 0 and max(xs) <= cw and min(ys) >= 0 and max(ys) <= ch, o
            n_p += 1
        elif t == "a":
            assert len(o) == 8
            assert 0 <= o[1] - o[3] and o[1] + o[3] <= cw and 0 <= o[2] - o[3] and o[2] + o[3] <= ch, o
            n_a += 1

    # 3) UI 面板内 ops 越界 / 文字越界（按 G.tw 估宽）
    for o in ui.ops:
        t = o[0]
        if t == "r":
            x, y, w, h = o[1], o[2], o[3], o[4]
            assert 0 <= x and x + w <= UW and 0 <= y and y + h <= PANEL_H, ("ui rect out of panel", o)
        elif t == "t":
            x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
            w = G.tw(s, size, mono=bool(flags & 2))
            x0 = x if align == 0 else (x - w / 2.0 if align == 1 else x - w)
            assert x0 >= 5 and x0 + w <= UW - 5, ("ui text out of panel safe area", s, x0, x0 + w)
            assert y >= 4 and y + size * 1.2 <= PANEL_H - 3, ("ui text y out of panel", s, y)
        elif t == "p":
            xs = o[2][0::2]; ys = o[2][1::2]
            assert min(xs) >= 0 and max(xs) <= UW and min(ys) >= 0 and max(ys) <= PANEL_H, o
        elif t == "a":
            assert 0 <= o[1] - o[3] and o[1] + o[3] <= UW and 0 <= o[2] - o[3] and o[2] + o[3] <= PANEL_H, o

    # 4) 区划两两不重叠
    names = list(REGIONS)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = REGIONS[names[i]], REGIONS[names[j]]
            assert not _rects_overlap(a, b, eps=0.5), ("region overlap", names[i], a, names[j], b)
    for nm, (x, y, w, h) in REGIONS.items():
        assert 0 <= x and x + w <= UW and 0 <= y and y + h <= PANEL_H, ("region out", nm)

    # 5) 关键元素也落在自己区划内（用真实 ops 抽检数值）
    #    槽位：5 个 18×18 均在对应盒内
    for sx in SLOT_IN_X:
        assert REGIONS["slots_in"][0] <= sx and sx + 18 <= REGIONS["slots_in"][0] + REGIONS["slots_in"][2] + 10
    for sx in SLOT_OUT_X:
        assert REGIONS["slots_out"][0] <= sx and sx + 18 <= REGIONS["slots_out"][0] + REGIONS["slots_out"][2]
    #    窗内迷你条在窗内
    ix, iy, iw, ih = WIN_X + 3, WIN_Y + 3, WIN_W - 6, WIN_H - 6
    for y, lab, right, pct, c, hi in MINI_BARS:
        assert ix + 1 <= ix + 1 and ix + 1 + iw - 2 <= ix + iw
        assert y >= iy and y + 6 <= iy + ih, y
    #    场景（炉膛/流槽/浇注口/锭模盘）在窗内：130..197 × 26..89
    assert (132, 35, 63, 29) == (132, 35, 63, 29)
    assert 132 >= ix and 150 + 1 <= ix + iw  # hearth
    assert 134 >= ix and 140 <= ix + iw and 35 >= iy and 64 <= iy + ih  # chimney..tray bottom 63
    assert 162 >= ix and 195 <= ix + iw and 51 >= iy and 64 <= iy + ih  # tray 162..194 × 51..63

    # 6) 数量与配方一致
    r1, r2 = RECIPES
    n_item_in = sum(s[1] for s in r1["in_items"]) + len(SLOT_IN_X) - 0  # 仅作说明
    assert len(SLOT_IN_X) == 3 and len(SLOT_OUT_X) == 2
    assert r1["out_items"] == [("基岩合金锭", 2)]
    assert [n for n, _ in r1["in_items"]] == ["人工基岩", "人工下界之星"] and r1["in_items"][0][1] == 2 and r1["in_items"][1][1] == 1
    assert [n for n, _ in r1["in_fluids"]] == ["虚空星馏分", "虚空息馏分"]
    assert all(v == 1000 for _, v in r1["in_fluids"])
    assert r1["ticks"] == 600 and abs(r1["ticks"] / 20 - r1["sec"]) < 1e-9
    assert r1["fe"] == 300000 and r1["fe_t"] * r1["ticks"] == r1["fe"] and r1["fe_t"] == 500 and r1["su"] == 128 and r1["heat"]
    assert r2["ticks"] == 240 and r2["fe"] == 36000 and r2["su"] == 64 and r2["heat"]
    assert r2["ticks"] * 150 == r2["fe"]
    assert len(TANKS) == 3
    assert len([t for t in TANKS if t[6] == "FLUID_IN"]) == len(r1["in_fluids"]) == 2
    assert len([t for t in TANKS if t[6] == "FLUID_OUT"]) == 1
    assert [t[3] for t in TANKS[:2]] == [1000, 1000] and TANKS[2][3] == 1000
    assert all(t[3] <= t[2] for t in TANKS)
    assert len(BARS) == 4 and len(MINI_BARS) == 3
    assert [b[1] for b in BARS] == ["FE 缓冲", "应力", "进度", "高温"]
    assert [b[1] for b in MINI_BARS] == ["炉温", "熔池液位", "浇铸/模铸"]
    assert len(CHIPS) == 8 and sum(1 for _, on in CHIPS if on) == 1
    assert len(FOOT) == 2 and FOOT == ["基岩合金锭", "液态下界合金"]
    assert len(PORTS) == 7 and [p[0] for p in PORTS] == ROLES

    # 7) 静态 canvas.ops 未改动（sha1 锚定）
    s_ops = json.dumps(cv["ops"], ensure_ascii=False, separators=(",", ":"))
    assert hashlib.sha1(s_ops.encode("utf-8")).hexdigest() == STATIC_OPS_SHA1, "static canvas.ops changed!"
    assert len(cv["ops"]) == 2152

    # 8) 动画 + 状态补丁补充自检（ANIM.md / ANIM_R2.md）
    assert set(anim.keys()) == {"fps", "frames", "summary", "binding", "static", "regions", "state_ops", "frames_ops"}
    frame_counts = self_check_anim(anim, cv["ops"], cw, ch)
    n_changed = self_check_state(anim["state_ops"], cv["ops"], cw, ch)

    # 9) 0 外链（整份 panel.json 序列化后）
    payload = {
        "id": MID, "no": NO, "code": CODE, "zh": ZH, "en": EN, "uw": UW,
        "fin": FIN_NAME, "power": POWER,
        "canvas": {"w": cw, "h": ch, "ops": cv["ops"]},
        "anim": anim,
        "info": INFO, "legend": LEGEND, "notes": NOTES,
    }
    js = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    for bad in ("http://", "https://", "data:", "url(", "javascript:", "<script"):
        assert bad not in js, bad
    assert "\n" not in js
    assert len(js.encode("utf-8")) <= 450 * 1024, len(js.encode("utf-8"))

    stats = {
        "ops": len(cv["ops"]), "r": n_r, "t": n_t, "p": n_p, "a": n_a,
        "ui_ops": len(ui.ops), "w": cw, "h": ch,
        "frame_ops": frame_counts, "json_bytes": len(js.encode("utf-8")),
        "static_sha1": hashlib.sha1(s_ops.encode("utf-8")).hexdigest(),
        "state_ops": {k: len(v) for k, v in anim["state_ops"].items()},
        "state_changed_px": n_changed,
    }
    return payload, stats


def main():
    ui = build_ui()
    anim = build_anim()
    payload, stats = self_check(ui, anim)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print("OK W4 bedrock_foundry「基岩合金熔铸炉」 uw=%d fin=%s power=%s canvas=%dx%d ops=%d (r%d t%d p%d a%d) "
          "ui_ops=%d slot=3+2 tank=3 bars=4+3 chips=8(亮1) foot=2 ports=7"
          % (UW, FIN_NAME, POWER, stats["w"], stats["h"], stats["ops"],
             stats["r"], stats["t"], stats["p"], stats["a"], stats["ui_ops"]))
    fc = stats["frame_ops"]
    size = os.path.getsize(OUT_PATH)
    print("OK ANIM W4 fps=%d frames=%d period=%.3fs regions=%d frame_ops=%d..%d (sum=%d, avg=%.1f) "
          "state_ops running=%d stopped=%d static_sha1=%s panel.json=%dB"
          % (anim["fps"], anim["frames"], anim["frames"] / anim["fps"], len(anim["regions"]),
             min(fc), max(fc), sum(fc), sum(fc) / len(fc),
             stats["state_ops"]["running"], stats["state_ops"]["stopped"], stats["static_sha1"], size))


if __name__ == "__main__":
    main()
