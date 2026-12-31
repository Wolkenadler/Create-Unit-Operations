#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/终局奇观GUI-20261228/_work/spatial_compressor/gen.py

W5「空间压缩工厂 / Spatial Compressor」机器面板 GUI 设计稿 · 确定性生成器。

口径：预览/终局奇观GUI-20261228/_shared/BRIEF.md（沿用「机器GUI定制-20261226 · 1970s 搪瓷仪表盘」）
  · 只 import 工具/gen_machine_gui_preview.py 的原语（Kit / plate / window / glass / draw_slot /
    slot_grid / group_label / tank_v / slim_bar / draw_power_badge / draw_header / build_canvas /
    region / PAL / SCR / HOT / LASER / CYAN / POWER / FIN），不跑它的 main()、不改它内置 23 台数据；
  · 机器本体设计稿：预览/终局奇观-20261228/_work/spatial_compressor/design.md + machine.json
    （冷轧钢灰厂房、折叠场环方笼 + 冲头/聚焦冠、西侧龙息注入器；青绿空间场 + 虚空紫龙息）；
  · 配方数值：预览/终局材料与奇观-20261228/index.html + memory/mc-unit-operations-bedrock-alloy-design.md
    （基岩合金块：基岩合金锭×9 + 龙息 100 mB → 块×1；100 刻 / 36,000 FE / 360 FE/t / 48 SU；
      解压 60 刻 / 12,000 FE / 32 SU；金块 / 铁块 9↔1 物流演示档 25 mB / 60 刻 / 12,000 FE / 32 SU）；
  · 纯像素显示列表（只出 r / t / p / a 四类 ops），无渐变 / 模糊 / 外链 / 贴图；
  · 只写本目录 panel.json；含完整自检，全部通过才落盘。

跑法：python 预览/终局奇观GUI-20261228/_work/spatial_compressor/gen.py
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True  # 不在 工具/ 下落 __pycache__

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import gen_machine_gui_preview as G  # noqa: E402  ← 原语 / 色板 / build_canvas

OUT_PATH = os.path.join(HERE, "panel.json")

# 第一版静态 canvas.ops 的 SHA-256（json.dumps(ops, ensure_ascii=False, separators=(",", ":"))）
# —— 加动画后自检逐字节比对，保证静态显示列表未被改动。
STATIC_OPS_SHA256 = "e724ce83b463bb56ec66f13a1d47fc5516942675aec862d272818f4e52cc1b52"

# ═══════════════════════════════════════════════════════════════════════════
# 本机数据
# ═══════════════════════════════════════════════════════════════════════════
MACHINE = {
    "id": "spatial_compressor",
    "no": 5,
    "zh": "空间压缩工厂",
    "en": "Spatial Compressor",
    "uw": 208,          # 试算宽，封顶 208
    "fin": "steel",     # 冷轧钢灰 / 钢灰饰面
    "power": "hybrid",  # FE + 应力 混合
}
HEAD = {"no": "W5", "name": MACHINE["zh"], "en": MACHINE["en"].upper()}   # draw_header 用
HEAD_D = {"fin": MACHINE["fin"], "power": MACHINE["power"]}

# 机器本体设计稿（ROUND6 design.md）的整机级焦点色：青绿空间场 / 虚空紫龙息
ACC = {"T": "#1c8d8a", "U": "#2fd6c0", "V": "#9aeee6"}     # 青绿空间场（T 深 / U 亮 / V 最亮芯）
VOID = {"D": "#4a2a7c", "Z": "#8f4fd8", "Y": "#c58fe8"}    # 虚空紫龙息

# 模式 / 档位（静态示意；当前 = 基岩合金块 · 压缩）
MODES = [
    {"key": "bedrock", "label": "基岩合金块", "in_item": "基岩合金锭", "in_n": 9, "out_item": "基岩合金块", "out_n": 1,
     "fluid_mb": 100, "ticks": 100, "fe": 36000, "fe_t": 360, "su": 48,
     "rev_ticks": 60, "rev_fe": 12000, "rev_su": 32},
    {"key": "gold", "label": "金块 9↔1", "in_item": "金锭", "in_n": 9, "out_item": "金块", "out_n": 1,
     "fluid_mb": 25, "ticks": 60, "fe": 12000, "fe_t": 200, "su": 32,
     "rev_ticks": 40, "rev_fe": 6000, "rev_su": 16},
    {"key": "iron", "label": "铁块 9↔1", "in_item": "铁锭", "in_n": 9, "out_item": "铁块", "out_n": 1,
     "fluid_mb": 25, "ticks": 60, "fe": 12000, "fe_t": 200, "su": 32,
     "rev_ticks": 40, "rev_fe": 6000, "rev_su": 16},
]
ACTIVE_MODE = MODES[0]
ACTIVE_DIR = "压缩"     # 另一档 = 解压

# 示例读数（停机示例：缺应力，进度冻结在 85/100 刻）
# ANIM_R2：运行 / 停机两态的状态行文案（静态第一版 = 停机示例 → state_ops.stopped 为空补丁）
STOP_STATUS = "停机 · 缺应力"
STOP_HINT = "示例高亮：缺应力 · 接轴后从 85% 继续"
RUN_STATUS = "运行中 · 压缩基岩合金块"
RUN_HINT = "运行态示意 · 场环 / 冲头 / 龙息 24 帧循环"
STATE = {
    "status": STOP_STATUS,
    "hint": STOP_HINT,
    "fe_cur": 24000, "fe_max": 36000,
    "su_cur": 0, "su_max": 48,
    "tick_cur": 85, "tick_max": 100,
    "fluid_cur": 100, "fluid_max": 1000,
    "ratio_pct": 78,            # 空间场压缩率读数
    "fold_cur": 3.2, "fold_max": 4.0,      # 折叠度
    "ram_pct": 64,              # 压缩冲头行程（64%）
}
assert STATE["fluid_max"] == 1000 and ACTIVE_MODE["fluid_mb"] == 100

# 停机 chips（恰好一个高亮：缺应力）
CHIPS = ["缺电", "缺应力", "缺料", "缺液", "输出满", "缺配方", "结构未成型"]
ACTIVE_CHIP = "缺应力"
assert ACTIVE_CHIP in CHIPS and CHIPS.count(ACTIVE_CHIP) == 1

# 端口指示（roles 与 machine.json 精确一致，各 1 个；含端口坐标 / 朝向）
PORTS = [
    {"role": "ITEM_IN", "c": G.BRASS["m"], "hi": G.BRASS["h"], "at": "S (1,0,8)", "note": "正面装料台"},
    {"role": "ITEM_OUT", "c": G.BRASS["l"], "hi": G.BRASS["h"], "at": "S (9,0,8)", "note": "正面取块"},
    {"role": "FLUID_IN", "c": VOID["Z"], "hi": VOID["Y"], "at": "W (0,0,3)", "note": "龙息进口（储罐 lq）"},
    {"role": "FE", "c": G.POWER["fe"], "hi": G.GBLUE["l"], "at": "E (10,0,3)", "note": "36,000 FE 输入"},
    {"role": "STRESS", "c": G.COPPER["l"], "hi": G.COPPER["h"], "at": "N (5,0,0)", "note": "机械应力（驱动电机 dy）"},
    {"role": "CONTROLLER", "c": G.SCR["A"], "hi": G.HOT["4"], "at": "S (5,0,8)", "note": "正面中控台 K"},
]

# 底部按钮（静态示意）：三档模式 + 方向 + 复位
BUTTONS = ["基岩合金块", "金块 9↔1", "铁块 9↔1", "压缩", "解压", "复位"]
ACTIVE_BUTTON_MODE = "基岩合金块"
ACTIVE_BUTTON_DIR = "压缩"

# ═══════════════════════════════════════════════════════════════════════════
# 布局常量（逻辑像素，面板局部坐标）
# ═══════════════════════════════════════════════════════════════════════════
UW = MACHINE["uw"]
PH = G.PANEL_H                        # 134

SLOT_X, SLOT_Y = 7, 30                # 输入 3×3 槽组左上
SLOT_COLS, SLOT_N = 3, 9
OUT_X, OUT_Y = 67, 30                 # 输出 1 格
TANK = (96, 31, 9, 33)                # 龙息罐 tank_v (x,y,w,h)
TANK_LABEL = (95, 23)
BARS_BODY = [                         # (x, y, w, h, key)
    (67, 68, 52, 7, "fe"),
    (67, 76, 52, 7, "stress"),
    (67, 84, 52, 7, "progress"),
]
WIN = (123, 23, 78, 70)               # 签名仪表窗 window()：内区 (126,26,72,64)
BARS_WIN = [                          # 窗内底部两条（内区局部）
    (127, 74, 70, 7, "fold"),
    (127, 83, 70, 7, "fluid"),
]
STATUS_Y = 94
STATUS_BAND_LOCAL = (7, 93, 194, 9)     # ANIM_R2 状态行带（LED + 状态字 + 右侧提示，y 93..101）
CHIPS_BAND_LOCAL = (7, 108, 194, 9)     # ANIM_R2 停机 chips 带（7 枚 chips 在 y 109..115，带 y 108..116）
PORT_Y = 102
CHIPS_Y = 109
BTN_Y, BTN_H = 118, 13

REGIONS = [
    {"n": 1, "x": 5, "y": 4, "w": UW - 10, "h": 17, "label": "标题铭牌：黄铜牌 W5 + 空间压缩工厂 + SPATIAL COMPRESSOR"},
    {"n": 2, "x": UW - 44, "y": 6, "w": 36, "h": 13, "label": "混合动力徽标：FE + 应力（紫 #8a6fc8）+ 左侧 2px 动力强调条"},
    {"n": 3, "x": 7, "y": 23, "w": 61, "h": 64, "label": "输入槽井：3×3 共 9 格只读槽（基岩合金锭×9）+ 输出 1 格（基岩合金块×1）"},
    {"n": 4, "x": 89, "y": 23, "w": 31, "h": 42, "label": "龙息罐：竖罐 9×33，虚空紫液色，100 / 1 000 mB"},
    {"n": 5, "x": 67, "y": 68, "w": 52, "h": 23, "label": "读数条：FE 24,000/36,000 · 应力 0/48 SU · 进度 85/100 刻"},
    {"n": 6, "x": 123, "y": 23, "w": 78, "h": 70, "label": "签名仪表窗：空间场折叠环示意 + 压缩冲头行程 64% + 压缩率 78% + 折叠度 3.2× + 龙息注入 100 mB"},
    {"n": 7, "x": 7, "y": 94, "w": UW - 14, "h": 15, "label": "状态行（停机 · 缺应力）+ 端口指示（ITEM_IN/ITEM_OUT/FLUID_IN/FE/STRESS/CONTROLLER）"},
    {"n": 8, "x": 7, "y": CHIPS_Y, "w": UW - 14, "h": 7, "label": "停机 chips 7 枚：缺电 / 缺应力(亮红) / 缺料 / 缺液 / 输出满 / 缺配方 / 结构未成型"},
    {"n": 9, "x": 7, "y": BTN_Y, "w": UW - 14, "h": BTN_H, "label": "底部档位/按钮：基岩合金块(当前) / 金块 9↔1 / 铁块 9↔1 + 压缩(当前) / 解压 / 复位"},
]


# ═══════════════════════════════════════════════════════════════════════════
# 绘制小工具（静态 + 动画共用）
# ═══════════════════════════════════════════════════════════════════════════
def _box_outline(k, x, y, s, c):
    """1px 方框四条边（s×s）。"""
    k.r(x, y, s, 1, c)
    k.r(x, y + s - 1, s, 1, c)
    k.r(x, y, 1, s, c)
    k.r(x + s - 1, y, 1, s, c)


# ═══════════════════════════════════════════════════════════════════════════
# 绘制：机器 UI 面板（uw × 134 局部坐标）
# ═══════════════════════════════════════════════════════════════════════════
def draw_ui():
    uw = UW
    fin = MACHINE["fin"]
    F = G.FIN[fin]
    k = G.Kit(uw, PH)

    # 面板底板（切角 3px）+ 左侧 2px 混合动力强调条（紫 #8a6fc8）
    G.plate(k, 0, 0, uw, PH, F["k"], F["e"], F["h"], F["d"], cut=3)
    k.r(3, G.BODY_Y, 2, PH - 30, G.POWER[MACHINE["power"]])

    # ── 1. 标题铭牌 + 混合动力徽标（复用 draw_header：W5 / 空间压缩工厂 / SPATIAL COMPRESSOR / FE+应力）──
    G.draw_header(k, HEAD, HEAD_D, uw)

    # ── 2. 输入 3×3（9 格只读槽，基岩合金锭×9）+ 输出 1 格（基岩合金块×1）──
    G.group_label(k, SLOT_X, 23, "输入 3×3 · 9 锭", fin)
    G.slot_grid(k, SLOT_X, SLOT_Y, SLOT_N, SLOT_COLS, fin,
                items={i: ("used", "锭") for i in range(SLOT_N)})
    G.group_label(k, OUT_X, 23, "输出", fin)
    G.draw_slot(k, OUT_X, OUT_Y, "out", "块", interactive=False, fin_name=fin)
    k.t(67, 50, "基岩合金块", G.INK_SUB, 4.5, "l")
    k.t(67, 56, "9 锭→1 块", G.INK_SUB, 4.5, "l")
    k.t(7, 86, "只读 · 9 锭已满", G.INK_SUB, 4.5, "l")

    # ── 3. 龙息罐（虚空紫液色；铜法兰框；100 / 1 000 mB = 10%）──
    tx, ty, tw_, th_ = TANK
    G.group_label(k, TANK_LABEL[0], TANK_LABEL[1], "龙息", fin, size=5)
    fluid_pct = 100.0 * STATE["fluid_cur"] / STATE["fluid_max"]
    G.tank_v(k, tx, ty, tw_, th_, fluid_pct, VOID["Z"], VOID["Y"], frame=G.COPPER["m"])
    k.t(108, 32, str(STATE["fluid_cur"]), VOID["Z"], 5, "l", bold=True, mono=True)
    k.t(108, 39, "mB", G.INK_SUB, 4.5, "l", mono=True)
    k.t(108, 46, "每批", G.INK_SUB, 4.5, "l")

    # ── 4. 左中列三条读数条：FE / 应力 / 进度 ──
    fe_pct = 100.0 * STATE["fe_cur"] / STATE["fe_max"]
    su_pct = 100.0 * STATE["su_cur"] / STATE["su_max"]
    tk_pct = 100.0 * STATE["tick_cur"] / STATE["tick_max"]
    G.slim_bar(k, 67, 68, 52, 7, "FE", "{:,}/{:,}".format(STATE["fe_cur"], STATE["fe_max"]), fe_pct,
               G.POWER["fe"], G.GBLUE["l"])
    G.slim_bar(k, 67, 76, 52, 7, "应力", "{} / {} SU".format(STATE["su_cur"], STATE["su_max"]), su_pct,
               G.COPPER["l"], G.COPPER["h"])
    G.slim_bar(k, 67, 84, 52, 7, "进度", "{} / {} 刻".format(STATE["tick_cur"], STATE["tick_max"]), tk_pct,
               G.SCR["G"], G.LASER["G"])

    # ── 5. 签名仪表窗：空间场压缩率 / 折叠度表 + 压缩冲头行程 + 龙息注入读数 ──
    ix, iy, iw, ih = G.window(k, *WIN)      # 内区 (126,26,72,64)
    # 标题行：左「空间场压缩」琥珀小字 + 右 压缩率读数 78%（青绿最亮芯 V）
    k.t(ix + 1, iy + 1, "空间场压缩", G.SCR["A"], 4.5, "l", bold=True)
    k.t(ix + iw - 1, iy, "{}%".format(STATE["ratio_pct"]), ACC["V"], 6.5, "r", bold=True, mono=True)

    # 5a. 左：像素场环 / 菱形折叠示意（30×30 场环盒，中心 143,49；玻璃底用 G.glass）
    x0, y0 = 128, 34
    k.r(x0, y0, 30, 30, G.GRAPHITE["d"])
    G.glass(k, x0 + 1, y0 + 1, 28, 28)          # SCR T 内框 + SCR S 玻璃底
    for bx, by in ((x0 + 1, y0 + 1), (x0 + 27, y0 + 1), (x0 + 1, y0 + 27), (x0 + 27, y0 + 27)):
        k.r(bx, by, 2, 2, G.GRAPHITE["l"])
        k.r(bx, by, 1, 1, G.GRAPHITE["h"])
    # 外层折叠场环（青绿 T 环 + 四边中段 U + 芯 V，对应 sc_ring 场槽 T/U/U/T）
    rx0, ry0, rs = 130, 36, 26
    for ex, ey, ew, eh in ((rx0, ry0, rs, 1), (rx0, ry0 + rs - 1, rs, 1),
                           (rx0, ry0, 1, rs), (rx0 + rs - 1, ry0, 1, rs)):
        k.r(ex, ey, ew, eh, ACC["T"])
    k.r(rx0 + 8, ry0, 10, 1, ACC["U"]); k.r(rx0 + 11, ry0, 4, 1, ACC["V"])
    k.r(rx0 + 8, ry0 + rs - 1, 10, 1, ACC["U"]); k.r(rx0 + 11, ry0 + rs - 1,4, 1, ACC["V"])
    k.r(rx0, ry0 + 8, 1, 10, ACC["U"]); k.r(rx0, ry0 + 11, 1, 4, ACC["V"])
    k.r(rx0 + rs - 1, ry0 + 8, 1, 10, ACC["U"]); k.r(rx0 + rs - 1, ry0 + 11, 1, 4, ACC["V"])

    # 3 层内缩折叠方框（21 → 15 → 9）+ 四角折叠折线 + 中心菱形亮芯（U 外 / V 内）
    _box_outline(k, 133, 39, 21, G.GRAPHITE["l"])
    _box_outline(k, 136, 42, 15, ACC["T"])
    _box_outline(k, 139, 45, 9, ACC["U"])
    G.px_line(k, 133, 39, 136, 42, G.GRAPHITE["m"])
    G.px_line(k, 153, 39, 150, 42, G.GRAPHITE["m"])
    G.px_line(k, 133, 59, 136, 56, G.GRAPHITE["m"])
    G.px_line(k, 153, 59, 150, 56, G.GRAPHITE["m"])
    G.px_poly(k, [(143, 46), (146, 49), (143, 52), (140, 49)], ACC["U"])
    G.px_poly(k, [(143, 48), (144, 49), (143, 50), (142, 49)], ACC["V"])

    # 西侧龙息注入器（对应 sc_inject：铜嘴 + 虚空紫射流射入场环）
    k.r(126, 47, 2, 5, G.COPPER["m"])
    k.r(126, 47, 2, 1, G.COPPER["h"])
    k.r(126, 51, 2, 1, G.COPPER["d"])
    k.r(128, 49, 3, 1, VOID["Y"])
    k.r(128, 48, 2, 1, VOID["Z"]); k.r(128, 50, 2, 1, VOID["Z"])
    k.r(131, 48, 1, 3, VOID["Z"])

    # 示意图下方标注（折叠度）
    k.t(143, 66, "折叠环 · {:.1f}×".format(STATE["fold_cur"]), ACC["U"], 4.5, "c", bold=True)

    # 5b. 中右：压缩冲头行程竖表（64%）
    k.r(166, 34, 9, 33, G.INK)
    k.r(167, 35, 7, 31, G.GRAPHITE["d"])
    k.r(167, 35, 1, 31, G.GRAPHITE["m"])
    # 顶：场聚焦冠（青绿发射环）
    k.r(167, 35, 7, 1, ACC["V"])
    k.r(167, 36, 7, 2, ACC["U"])
    k.r(167, 36, 1, 2, ACC["T"]); k.r(173, 36, 1, 2, ACC["T"])
    # 行程刻度（左边缘 3 个刻度点）
    for ty_ in (38, 47, 56):
        k.r(167, ty_, 1, 1, G.GRAPHITE["l"])
    head_y = 38 + int(round(18 * STATE["ram_pct"] / 100.0))    # 64% → 50
    # 冲头杆（铜）+ 冲头（铜块，下压 64%）
    k.r(169, 38, 3, head_y - 38, G.COPPER["m"])
    k.r(169, 38, 1, head_y - 38, G.COPPER["l"])
    k.r(171, 38, 1, head_y - 38, G.COPPER["d"])
    k.r(167, head_y, 7, 4, G.COPPER["m"])
    k.r(167, head_y, 7, 1, G.COPPER["h"])
    k.r(167, head_y + 1, 7, 2, G.COPPER["l"])
    k.r(167, head_y + 3, 7, 1, G.COPPER["d"])
    # 底：压缩腔底 + 被压空间青绿芯（余下 36% 行程间隙）
    k.r(167, 64, 7, 1, G.GRAPHITE["l"])
    k.r(167, 65, 7, 1, G.INK)
    k.r(168, 60, 5, 4, ACC["T"])
    k.r(169, 60, 3, 4, ACC["U"])
    k.r(170, 61, 1, 2, ACC["V"])

    # 5c. 右列读数：冲头行程 64% / 龙息注入 100 mB/批
    txx = 177
    k.t(txx, 33, "冲头行程", G.GRAPHITE["l"], 4.5, "l")
    k.t(txx, 39, "{}%".format(STATE["ram_pct"]), G.SCR["A"], 7, "l", bold=True, mono=True)
    k.t(txx, 49, "龙息注入", G.GRAPHITE["l"], 4.5, "l")
    k.t(txx, 55, str(STATE["fluid_cur"]), VOID["Y"], 6, "l", bold=True, mono=True)
    k.t(txx, 62, "mB/批", G.GRAPHITE["l"], 4.5, "l")

    # 5d. 窗内底部两条：折叠度 / 龙息注入（紫液条）
    fold_pct = 100.0 * STATE["fold_cur"] / STATE["fold_max"]
    G.slim_bar(k, 127, 74, 70, 7, "折叠度", "{:.1f} / {:.0f}×".format(STATE["fold_cur"], STATE["fold_max"]),
               fold_pct, ACC["T"], ACC["U"])
    G.slim_bar(k, 127, 83, 70, 7, "龙息注入", "{}/1 000 mB".format(STATE["fluid_cur"]),
               fluid_pct, VOID["Z"], VOID["Y"])

    # ── 6. 状态行（停机 LED 琥珀 + 状态文字 + 右侧提示）──
    k.r(7, 95, 5, 5, G.INK)
    k.r(8, 96, 3, 3, G.SCR["A"])
    k.r(8, 96, 3, 1, G.HOT["4"])
    k.t(16, STATUS_Y, STATE["status"], G.INK, 6, "l", bold=True)
    k.t(201, 95, STATE["hint"], G.INK_SUB, 5, "r")

    # ── 7. 端口指示行（6 口：彩色 LED 点 + 等宽角色名）──
    k.t(7, PORT_Y, "端口", G.INK, 5, "l", bold=True)
    px_ = 21
    for p in PORTS:
        k.r(px_, PORT_Y, 4, 4, p["c"])
        k.r(px_, PORT_Y, 4, 1, p["hi"])
        k.r(px_, PORT_Y + 4, 4, 1, F["e"])
        k.t(px_ + 6, PORT_Y, p["role"], G.INK_SUB, 5, "l", mono=True)
        px_ += 6 + int(round(G.tw(p["role"], 5, mono=True))) + 4

    # ── 8. 停机 chips（缺应力亮红，其余暗牌）──
    cx = 7
    for t in CHIPS:
        cw = int(round(G.tw(t, 5))) + 4
        if t == ACTIVE_CHIP:
            k.r(cx, CHIPS_Y, cw, 7, G.INK)
            k.r(cx + 1, CHIPS_Y + 1, cw - 2, 5, G.ALARM)
            k.r(cx + 1, CHIPS_Y + 1, cw - 2, 1, G.HOT["2"])
            k.t(cx + cw / 2.0, CHIPS_Y + 1, t, G.CREAM_HI, 5, "c", bold=True)
        else:
            k.r(cx, CHIPS_Y, cw, 7, F["e"])
            k.r(cx + 1, CHIPS_Y + 1, cw - 2, 5, F["m"])
            k.t(cx + cw / 2.0, CHIPS_Y + 1, t, G.INK, 5, "c")
        cx += cw + 2

    # ── 9. 底部档位/按钮（静态示意：模式档 3 + 方向 2 + 复位）──
    pad, gap = 4, 2
    bx = 7
    for t in BUTTONS:
        is_mode_on = (t == ACTIVE_BUTTON_MODE)
        is_dir_on = (t == ACTIVE_BUTTON_DIR)
        bw = int(round(G.tw(t, 6))) + pad * 2 + (6 if is_mode_on else 0)
        if is_dir_on:
            G.plate(k, bx, BTN_Y, bw, BTN_H, G.BRASS["l"], G.COPPER["d"], G.BRASS["h"], G.BRASS["m"], cut=1)
        else:
            G.plate(k, bx, BTN_Y, bw, BTN_H, F["l"], F["e"], F["h"], F["d"], cut=1)
        txp = bx + pad
        if is_mode_on:
            k.r(txp, BTN_Y + 5, 3, 3, G.SCR["G"])
            k.r(txp, BTN_Y + 5, 3, 1, G.LASER["G"])
            txp += 6
        k.t(txp, BTN_Y + 4, t, G.INK, 6, "l", bold=(is_mode_on or is_dir_on))
        bx += bw + gap

    return k, [dict(r) for r in REGIONS]


# ═══════════════════════════════════════════════════════════════════════════
# 预计算帧动画（_shared/ANIM.md）
#   · 8 fps 阶梯、整数像素跳变、24 帧 = 3.0 s 循环；静态 canvas.ops 不动；
#   · 整画布坐标（392×256）叠加在静态 ops 之后；每帧先以不透明底矩形整块覆盖自己的
#     两个动画区（regions），再重画区域内全部元素 → 无残影；
#   · 只动签名仪表窗内的机构：折叠场环亮粒巡检 / 折叠方框收张 / 冲头行程竖表往复 /
#     龙息注入射流相位前进；其余（槽位、文字读数、物品栏、端口、chips、按钮）全部静止。
# ═══════════════════════════════════════════════════════════════════════════
ANIM_FPS = 8
ANIM_FRAMES = 24                       # 周期 = 24 / 8 = 3.0 s
ANIM_UX, ANIM_UY = 38, 8               # G.build_canvas 的 ui 偏移（PAD+JEI_L+JEI_GAP=38；PAD=8）
FOLD_REGION_LOCAL = (126, 34, 33, 30)  # 折叠场环盒 (128,34,30,30) + 西侧龙息注入嘴/射流 (126..131, 47..51)
RAM_REGION_LOCAL = (166, 34, 9, 33)    # 压缩冲头行程竖表 (166..174, 34..66)
ANIM_REGIONS = [
    [FOLD_REGION_LOCAL[0] + ANIM_UX, FOLD_REGION_LOCAL[1] + ANIM_UY, FOLD_REGION_LOCAL[2], FOLD_REGION_LOCAL[3]],
    [RAM_REGION_LOCAL[0] + ANIM_UX, RAM_REGION_LOCAL[1] + ANIM_UY, RAM_REGION_LOCAL[2], RAM_REGION_LOCAL[3]],
]  # → [[164, 42, 33, 30], [204, 42, 9, 33]]（整画布坐标）


def _sround(x):
    """四舍五入（远离 0 对称取整），用于正弦 → 整数像素。"""
    return int(math.copysign(math.floor(abs(x) + 0.5), x))


def _fold_delta(p):
    """折叠方框收张量 d ∈ {-1, 0, +1}（24 帧正弦；+1 = 收，-1 = 张）。"""
    return _sround(1.0 * math.sin(2 * math.pi * p / ANIM_FRAMES))


def _ram_dy(p):
    """冲头相对静态 64%（head_y=50）的往复位移，±3px（24 帧正弦）。"""
    return _sround(2.5 * math.sin(2 * math.pi * p / ANIM_FRAMES))


def _jet_phase(p):
    """龙息射流亮芯相位 0..3（4px 行程；每 2 帧前进 1px → 8 帧循环，24 帧内 3 次）。"""
    return (p // 2) % 4


def _ring_base(p):
    """场环亮粒周长起点 s∈[0,100)（26×26 环周长 100px，24 帧走完一圈；p=0 对齐静态 V 中段）。"""
    return (11 + (p * 100) // ANIM_FRAMES) % 100


def _ring_pixel(s):
    """26×26 折叠场环（(130,36) 起）周长索引 → 1×1 像素坐标（自左上顺时针）。"""
    s %= 100
    if s < 25:
        return 130 + s, 36
    if s < 50:
        return 155, 36 + (s - 25)
    if s < 75:
        return 155 - (s - 50), 61
    return 130, 61 - (s - 75)


def _frame_local_ops(p):
    """第 p 帧的叠加 ops（面板局部坐标，随后 shift 到整画布坐标）。"""
    k = G.Kit(UW, PH)

    # ── 动画区 1：折叠场环盒 + 西侧龙息注入（先整块覆盖 graphite e 窗井底）──
    fx, fy, fw, fh = FOLD_REGION_LOCAL
    k.r(fx, fy, fw, fh, G.GRAPHITE["e"])
    x0, y0 = 128, 34
    k.r(x0, y0, 30, 30, G.GRAPHITE["d"])
    G.glass(k, x0 + 1, y0 + 1, 28, 28)
    for bx, by in ((x0 + 1, y0 + 1), (x0 + 27, y0 + 1), (x0 + 1, y0 + 27), (x0 + 27, y0 + 27)):
        k.r(bx, by, 2, 2, G.GRAPHITE["l"])
        k.r(bx, by, 1, 1, G.GRAPHITE["h"])
    # 场环底（T 环 + U/V 中段，与静态一致）
    rx0, ry0, rs = 130, 36, 26
    for ex, ey, ew, eh in ((rx0, ry0, rs, 1), (rx0, ry0 + rs - 1, rs, 1),
                           (rx0, ry0, 1, rs), (rx0 + rs - 1, ry0, 1, rs)):
        k.r(ex, ey, ew, eh, ACC["T"])
    k.r(rx0 + 8, ry0, 10, 1, ACC["U"]); k.r(rx0 + 11, ry0, 4, 1, ACC["V"])
    k.r(rx0 + 8, ry0 + rs - 1, 10, 1, ACC["U"]); k.r(rx0 + 11, ry0 + rs - 1, 4, 1, ACC["V"])
    k.r(rx0, ry0 + 8, 1, 10, ACC["U"]); k.r(rx0, ry0 + 11, 1, 4, ACC["V"])
    k.r(rx0 + rs - 1, ry0 + 8, 1, 10, ACC["U"]); k.r(rx0 + rs - 1, ry0 + 11, 1, 4, ACC["V"])
    # 1 颗青绿亮粒（4px V 芯 + 3px U 尾）顺时针沿场环巡行一圈：100px / 24 帧 ≈ 4~5px/帧；
    # p=0 时亮芯恰好落在静态顶边 V 中段 (s=11..14)，尾 U 落在静态 U 段上 → 帧 0 = 静态基线
    s_base = _ring_base(p)
    for t in range(4):
        qx, qy = _ring_pixel(s_base + t)
        k.r(qx, qy, 1, 1, ACC["V"])
    for t in range(1, 4):
        qx, qy = _ring_pixel(s_base - t)
        k.r(qx, qy, 1, 1, ACC["U"])
    # 折叠方框收张：中框 15↔17/13、内框 9↔11/7（±1px/边）
    d = _fold_delta(p)
    ms = 15 - 2 * d
    ins = 9 - 2 * d
    _box_outline(k, 133, 39, 21, G.GRAPHITE["l"])
    mx0, my0 = 143 - ms // 2, 49 - ms // 2
    ix0, iy0 = 143 - ins // 2, 49 - ins // 2
    _box_outline(k, mx0, my0, ms, ACC["T"])
    _box_outline(k, ix0, iy0, ins, ACC["U"])
    G.px_line(k, 133, 39, mx0, my0, G.GRAPHITE["m"])
    G.px_line(k, 153, 39, mx0 + ms - 1, my0, G.GRAPHITE["m"])
    G.px_line(k, 133, 59, mx0, my0 + ms - 1, G.GRAPHITE["m"])
    G.px_line(k, 153, 59, mx0 + ms - 1, my0 + ms - 1, G.GRAPHITE["m"])
    G.px_poly(k, [(143, 46), (146, 49), (143, 52), (140, 49)], ACC["U"])
    G.px_poly(k, [(143, 48), (144, 49), (143, 50), (142, 49)], ACC["V"])
    # 龙息注入嘴（静止）+ 虚空紫射流：暗底 + 1×3 亮芯相位前进（x=128→131，8 帧循环 ×3）
    k.r(126, 47, 2, 5, G.COPPER["m"])
    k.r(126, 47, 2, 1, G.COPPER["h"])
    k.r(126, 51, 2, 1, G.COPPER["d"])
    k.r(128, 49, 4, 1, VOID["Z"])
    k.r(128, 48, 3, 1, VOID["Z"]); k.r(128, 50, 3, 1, VOID["Z"])
    k.r(131, 48, 1, 3, VOID["Z"])
    k.r(128 + _jet_phase(p), 48, 1, 3, VOID["Y"])

    # ── 动画区 2：压缩冲头行程竖表（先整块覆盖 INK 外框）──
    rx, ry, rw, rh = RAM_REGION_LOCAL
    k.r(rx, ry, rw, rh, G.INK)
    k.r(167, 35, 7, 31, G.GRAPHITE["d"])
    k.r(167, 35, 1, 31, G.GRAPHITE["m"])
    k.r(167, 35, 7, 1, ACC["V"])
    k.r(167, 36, 7, 2, ACC["U"])
    k.r(167, 36, 1, 2, ACC["T"]); k.r(173, 36, 1, 2, ACC["T"])
    for ty_ in (38, 47, 56):
        k.r(167, ty_, 1, 1, G.GRAPHITE["l"])
    head_y = 50 + _ram_dy(p)                # 静态 64% → head_y=50；往复 ±3px
    k.r(169, 38, 3, head_y - 38, G.COPPER["m"])
    k.r(169, 38, 1, head_y - 38, G.COPPER["l"])
    k.r(171, 38, 1, head_y - 38, G.COPPER["d"])
    k.r(167, head_y, 7, 4, G.COPPER["m"])
    k.r(167, head_y, 7, 1, G.COPPER["h"])
    k.r(167, head_y + 1, 7, 2, G.COPPER["l"])
    k.r(167, head_y + 3, 7, 1, G.COPPER["d"])
    k.r(167, 64, 7, 1, G.GRAPHITE["l"])
    k.r(167, 65, 7, 1, G.INK)
    k.r(168, 60, 5, 4, ACC["T"])
    k.r(169, 60, 3, 4, ACC["U"])
    k.r(170, 61, 1, 2, ACC["V"])
    return k.ops


def _chip_width(t):
    return int(round(G.tw(t, 5))) + 4


def _state_running_local_ops():
    """ANIM_R2 · 运行态补丁（面板局部坐标）：状态行带 + 停机 chips 带整块重绘，其余不碰。

    · 状态行带 (7,93,194,9)：面板底覆盖 → 绿 LED（SCR.G + LASER.G 亮线）+「运行中 · 压缩基岩合金块」+ 运行态提示；
    · chips 带 (7,108,194,9)：面板底覆盖 → 7 枚 chips 全部重画为暗牌（无任何红色高亮）；
    · 底部绿色 LED 是「当前模式档（基岩合金块）」的选择指示、与运行/停机无关（本面板无「运行」按钮），两态共用静态即可。
    """
    F = G.FIN[MACHINE["fin"]]
    k = G.Kit(UW, PH)
    sx, sy, sw, sh = STATUS_BAND_LOCAL
    k.r(sx, sy, sw, sh, F["k"])
    k.r(7, 95, 5, 5, G.INK)
    k.r(8, 96, 3, 3, G.SCR["G"])
    k.r(8, 96, 3, 1, G.LASER["G"])
    k.t(16, STATUS_Y, RUN_STATUS, G.INK, 6, "l", bold=True)
    k.t(201, 95, RUN_HINT, G.INK_SUB, 5, "r")
    cx_, cy_, cw_, ch_ = CHIPS_BAND_LOCAL
    k.r(cx_, cy_, cw_, ch_, F["k"])
    cx = 7
    for t in CHIPS:
        w = _chip_width(t)
        k.r(cx, CHIPS_Y, w, 7, F["e"])
        k.r(cx + 1, CHIPS_Y + 1, w - 2, 5, F["m"])
        k.t(cx + w / 2.0, CHIPS_Y + 1, t, G.INK, 5, "c")
        cx += w + 2
    return k.ops


def build_state_ops():
    """运行 / 停机状态补丁（整画布坐标；绘制顺序 canvas.ops → state_ops[状态] → frames_ops）。

    stopped = 空补丁：第一版静态画面本身就是「停机 · 缺应力」示例（琥珀 LED + 停机字 + 缺应力亮红 chip
    + 右侧提示「示例高亮：缺应力 · 接轴后从 85% 继续」），不叠加任何 ops 即与静态像素一致，动画冻结在第 0 帧。
    """
    return {
        "running": G.shift_ops(_state_running_local_ops(), ANIM_UX, ANIM_UY),
        "stopped": [],
    }


def build_anim():
    """预计算 24 帧叠加 ops + 运行/停机状态补丁（整画布 392×256 坐标），返回 panel.json 的 anim 字段。"""
    frames_ops = []
    for p in range(ANIM_FRAMES):
        frames_ops.append(G.shift_ops(_frame_local_ops(p), ANIM_UX, ANIM_UY))
    return {
        "fps": ANIM_FPS,
        "frames": ANIM_FRAMES,
        "summary": ("运行中（state_ops.running：绿 LED +「运行中 · 压缩基岩合金块」+ 停机 chips 全暗牌）时播放："
                    "折叠场环 1 颗青绿亮粒（4px 亮芯 + 3px 尾）顺时针沿 26×26 场环巡行一圈（周期 24 帧）；"
                    "内缩折叠方框 15/9 按正弦收张（±1px/边 → 13/7 收 · 17/11 张，收=压缩相位、张=回弹相位，与冲头同相位，周期 24 帧）；"
                    "压缩冲头行程竖表冲头沿行程上下往复（±3px，与折叠框同相位，周期 24 帧）；西侧龙息注入射流 1×3 亮芯相位前进"
                    "（4px 行程，每 2 帧 1px，8 帧循环 ×3）。停机/缺应力（state_ops.stopped = 空补丁，静态基线：琥珀 LED +「停机 · 缺应力」+ 缺应力 chip 亮红）"
                    "不叠加任何帧，冻结在第 0 帧。"),
        "binding": [
            "折叠场环亮粒位置 ← 运行态 + 场环励磁相位（周长 100px，每帧前进 4~5px，1 圈 = 24 帧 = 3.0 s；4px V 芯 + 3px U 尾）",
            "折叠方框收张 15→13 / 9→7（收·压缩相位，与冲头下压同相）↔ 15→17 / 9→11（张·回弹相位，与冲头回升同相）← 空间场压缩相位（正弦取整 ±1px/边，周期 24 帧）",
            "压缩冲头行程竖表冲头 y ← 压缩冲头行程（示例 64% → 静态 head_y=50；运行往返 ±3px，与折叠框收张同相位，周期 24 帧；读数文字 64% 静止）",
            "龙息注入射流亮芯 x ← 龙息注入相位（128→131 共 4px，每 2 帧前进 1px，8 帧循环 ×3 次 = 24 帧）",
            "运行/停机状态 ← BE 运行态：运行中 = state_ops.running（绿 LED +「运行中 · 压缩基岩合金块」+ chips 全暗牌）并循环播放 24 帧；停机 = state_ops.stopped（空补丁 = 静态「停机 · 缺应力」+ 缺应力 chip 亮红）冻结第 0 帧",
        ],
        "static": [
            "槽位井 10 格、物品栏、标题铭牌、动力徽标、龙息罐液位、FE/应力/进度条、全部读数文字（78% / 64% / 100 / 折叠度 3.2 / 4× / 100/1 000 mB）、端口行、底部按钮（基岩合金块模式档绿 LED 为模式选择指示，与运行态无关）均静止；状态行 / 停机 chips 仅由 state_ops 两态补丁改写",
            "仪表窗内静止元素：场环底环与中段、折叠外框 21 与中心菱形、冲头表场聚焦冠/刻度/底座/青绿压缩芯、龙息注入嘴铜块",
        ],
        "regions": [list(r) for r in ANIM_REGIONS],
        "state_ops": build_state_ops(),
        "frames_ops": frames_ops,
    }


# ═══════════════════════════════════════════════════════════════════════════
# 说明数据（panel.json: info / legend / notes）
# ═══════════════════════════════════════════════════════════════════════════
INFO = [
    {"label": "标题铭牌",
     "text": "左上黄铜牌 W5 + 中文名「空间压缩工厂」+ 英文副标 SPATIAL COMPRESSOR；右上紫 #8a6fc8 混合动力徽标「FE+应力」；面板左缘 2px 紫动力强调条 (3,23,2,104)。"},
    {"label": "输入 / 输出槽",
     "text": "输入 3×3 共 9 格只读槽 (7/25/43 × 30/48/66)，示例 9 格全部为基岩合金锭「锭」；输出 1 格 (67,30) 为基岩合金块「块」×1；槽下注「9 锭→1 块」「只读 · 9 锭已满」。"},
    {"label": "龙息罐",
     "text": "竖罐 tank_v (96,31,9,33)，铜法兰框，虚空紫液色 #8f4fd8 / 亮边 #c58fe8；示例 100 / 1 000 mB（10%），右侧读数「100 mB 每批」；龙息 = 虚空息馏分 void_breath_distillate。"},
    {"label": "读数条",
     "text": "三条 slim_bar (67,68/76/84, 52×7)：FE 24,000 / 36,000 FE（66.7%，冷蓝 #4a86c8）；应力 0 / 48 SU（0%，铜，缺应力停机示例）；进度 85 / 100 刻（85%，绿）。配方满载 100 刻 / 36,000 FE / 360 FE/t / 48 SU。"},
    {"label": "签名仪表窗",
     "text": "window (123,23,78,70)，内区 (126,26,72×64)：像素场环 + 菱形折叠示意（30×30 盒、青绿外环 T/U/V、3 层内缩方框 21→15→9、中心 V 亮芯、西侧铜嘴虚空紫射流，对应 sc_ring / sc_crown / sc_inject）；冲头行程竖表 64%；压缩率 78%；折叠度 3.2 / 4×；龙息注入 100 / 1 000 mB。"},
    {"label": "状态行 + 停机 chips",
     "text": "琥珀停机 LED +「停机 · 缺应力」+ 右侧提示「示例高亮：缺应力 · 接轴后从 85% 继续」；7 枚 chips (y=109)：缺电 / 缺应力（亮红 ON）/ 缺料 / 缺液 / 输出满 / 缺配方 / 结构未成型，其余暗牌。"},
    {"label": "底部按钮 / 档位",
     "text": "模式档 [基岩合金块（当前，绿 LED）] [金块 9↔1] [铁块 9↔1] + 方向 [压缩（当前，黄铜高亮）] [解压] + [复位]（y=118，高 13，静态示意）。"},
    {"label": "端口指示",
     "text": "端口行 (y=102)：ITEM_IN S(1,0,8) 黄铜点 · ITEM_OUT S(9,0,8) 黄铜亮点 · FLUID_IN W(0,0,3) 虚空紫点 · FE E(10,0,3) 冷蓝点 · STRESS N(5,0,0) 铜点 · CONTROLLER K:S(5,0,8) 琥珀点；共 6 口。"},
    {"label": "配方 / 档位数值",
     "text": "基岩合金块（独占）：基岩合金锭×9 + 龙息 100 mB → 基岩合金块×1，100 刻 / 36,000 FE / 48 SU；反向解压 60 刻 / 12,000 FE / 32 SU；金块 / 铁块 9↔1（物流演示）：压缩 60 刻 / 12,000 FE / 32 SU（龙息 25 mB），解压 40 刻 / 6,000 FE / 16 SU。"},
    {"label": "布局尺寸",
     "text": "uw=208（封顶）、PANEL_H=134、物品栏 176×96 原版外观、缝 10；画布 392×256（= 184+uw × 134+10+96+2×PAD8），与 23 台成品 index.html 的 build_canvas 口径一致（栈高 240 + 上下 PAD 8）。"},
]

LEGEND = [
    "青绿 #2fd6c0 / T #1c8d8a / V #9aeee6 — 空间场（折叠场环 sc_ring + 场聚焦冠 sc_crown；取自终局奇观 W5 设计稿 THEME）",
    "虚空紫 #8f4fd8 / Y #c58fe8 / D #4a2a7c — 龙息（虚空息馏分 void_breath_distillate / 注入器 sc_inject）",
    "钢灰 steel（v5 PAL）— 面板饰面 e #4f544b / d #5c6158 / m #8f9488 / k #989d90 / l #a3a89b / h #b2b6a8 / H #c0c4b6",
    "冷蓝 #4a86c8 — FE 电力（POWER.fe：动力徽标 / FE 条 / FE 端口点）",
    "紫 #8a6fc8 — 混合动力徽标（POWER.hybrid）+ 左侧 2px 强调条",
    "铜 #a75f38 / #cf8353 / #e6a87a — 应力条 / 龙息罐铜法兰 / 冲头 / 注入嘴（v5 PAL copper）",
    "黄铜 #ad7c32 / #d6a75c / #ecc883 — 输出槽 / 端口点 / 压缩档高亮 / 铭牌（v5 PAL brass）",
    "琥珀 #d9a441 — 屏幕标题 / 停机 LED / 冲头读数（v5 C_SCR.A）；红 #b24a26 / 橙 #cf6230 / #eea055 — 报警 chip（v5 C_HOT）",
    "绿 #4e9a5a / #63c06c — 模式 LED / 进度条（v5 C_SCR.G / C_LASER.G）；石墨 #333b46 / #545f6c / #687382 / #798695 — 仪表窗玻璃与文字（v5 PAL graphite）",
]

NOTES = [
    "纯设计稿：静态显示列表（只读槽位、静态仪表与灯）+ panel.json.anim 预计算帧动画（8 fps × 24 帧 = 3.0 s，整画布坐标叠加在静态 canvas.ops 之后）；无交互、无渐变 / 模糊 / 外链 / 贴图。",
    "动画（anim）只动签名仪表窗内 4 处机构：折叠场环亮粒巡检、折叠方框收张（15/9 → 13/7↔17/11）、压缩冲头行程竖表往复 ±3px、龙息注入射流 1×3 亮芯相位前进（8 帧循环 ×3）；折叠框收张与冲头共用同一压缩相位（收=压缩、张=回弹）；静态 canvas.ops / 版式 / 配色一字未改（SHA-256 自检）。",
    "状态联动（ANIM_R2）：anim.state_ops.running = 状态行带 + chips 带整块覆盖重绘（绿 LED +「运行中 · 压缩基岩合金块」+ 运行提示 + 7 枚 chips 全暗牌，28 ops）；anim.state_ops.stopped = 空补丁（静态第一版即「停机 · 缺应力」示例：琥珀 LED + 缺应力 chip 亮红，像素与静态一致）；绘制顺序 canvas.ops → state_ops[状态] → frames_ops（仅运行中播放，停机冻结第 0 帧）。",
    "示例停机：缺应力（应力 0 / 48 SU），进度冻结在 85 / 100 刻；FE 24,000 / 36,000 充足、龙息 100 mB 够一批、9 锭满仓、输出未满。",
    "龙息罐缓冲容量示例 1,000 mB（每批消耗 100 mB → 10% 液位）；金 / 铁块档每批 25 mB。",
    "金块 / 铁块 9↔1 与解压为物流演示档（同机切换）；面板以三档模式按钮 + 压缩 / 解压方向按钮静态示意，当前选中「基岩合金块 · 压缩」。",
    "签名仪表窗沿用机器本体的两个整机级焦点：青绿折叠场环 / 聚焦冠（#2fd6c0）与西侧虚空紫龙息注入器（#8f4fd8）。",
    "画布沿用 G.build_canvas：ui 区 (38,8,208,134) + 缝 10 + 原版物品栏 176×96；栈高 240，画布含上下 PAD=8 共 256 高；w = 184 + uw = 392。",
    "自检由 gen.py 内置执行（见运行输出），只写本目录 panel.json；不触碰 _shared/、工具/、src/、其它 _work/、git。",
]


# ═══════════════════════════════════════════════════════════════════════════
# 组装
# ═══════════════════════════════════════════════════════════════════════════
def build_panel():
    ui, regions = draw_ui()
    cv = G.build_canvas(ui, UW, regions)
    panel = {
        "id": MACHINE["id"],
        "no": MACHINE["no"],
        "zh": MACHINE["zh"],
        "en": MACHINE["en"],
        "uw": UW,
        "fin": MACHINE["fin"],
        "power": MACHINE["power"],
        "canvas": cv,
        "info": INFO,
        "legend": LEGEND,
        "notes": NOTES,
        "anim": build_anim(),
    }
    return panel, ui


# ═══════════════════════════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════════════════════════
def _is_hex(c):
    return isinstance(c, str) and len(c) == 7 and c[0] == "#"


def _text_bbox(o):
    """["t", x, y, s, color, size, flags, align] → (x0, y0, x1, y1)。"""
    x, y, s, size, flags, align = o[1], o[2], o[3], o[5], o[6], o[7]
    w = G.tw(s, size, mono=bool(flags & 2))
    if align == 1:
        x0, x1 = x - w / 2.0, x + w / 2.0
    elif align == 2:
        x0, x1 = x - w, x
    else:
        x0, x1 = x, x + w
    return (x0, y, x1, y + size)


def _op_bbox(o):
    """op 的包围盒 (x0, y0, x1, y1)（x1/y1 为开区间）。"""
    t = o[0]
    if t == "r":
        return (o[1], o[2], o[1] + o[3], o[2] + o[4])
    if t == "t":
        return _text_bbox(o)
    if t == "p":
        xs, ys = o[2][0::2], o[2][1::2]
        return (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
    if t == "a":
        rr = o[3] + o[7]
        return (o[1] - rr, o[2] - rr, o[1] + rr + 1, o[2] + rr + 1)
    raise AssertionError("unknown op %r" % (o,))


def _op_color(o):
    t = o[0]
    return o[5] if t == "r" else o[4] if t == "t" else o[1] if t == "p" else o[6]


def _check_op(op, where):
    """结构合法性：只允许 r / t / p / a。"""
    if not isinstance(op, list) or not op:
        raise AssertionError("%s: op 不是非空 list: %r" % (where, op))
    t = op[0]
    if t == "r":
        assert len(op) == 6, (where, "r op 长度", op)
        for i in (1, 2, 3, 4):
            assert isinstance(op[i], int), (where, "r op 坐标非整数", op)
        assert op[3] > 0 and op[4] > 0, (where, "r op 宽高非正", op)
        assert _is_hex(op[5]), (where, "r op 颜色", op)
    elif t == "t":
        assert len(op) == 8, (where, "t op 长度", op)
        assert isinstance(op[1], (int, float)) and isinstance(op[2], int), (where, "t op 坐标", op)
        assert isinstance(op[3], str) and op[3], (where, "t op 文本", op)
        assert _is_hex(op[4]), (where, "t op 颜色", op)
        assert isinstance(op[5], (int, float)) and 3 <= op[5] <= 12, (where, "t op 字号", op)
        assert op[6] in (0, 1, 2, 3) and op[7] in (0, 1, 2), (where, "t op flags/align", op)
    elif t == "p":
        assert len(op) == 3 and _is_hex(op[1]), (where, "p op 头", op)
        pts = op[2]
        assert isinstance(pts, list) and len(pts) >= 6 and len(pts) % 2 == 0, (where, "p op 点列", op)
        assert all(isinstance(v, int) for v in pts), (where, "p op 点非整数", op)
    elif t == "a":
        assert len(op) == 8, (where, "a op 长度", op)
        for i in (1, 2, 3, 4, 5, 7):
            assert isinstance(op[i], (int, float)), (where, "a op 数值", op)
        assert _is_hex(op[6]), (where, "a op 颜色", op)
    else:
        raise AssertionError("%s: 非法 op 类型 %r（只允许 r/t/p/a）" % (where, t))


def self_check(panel, ui):
    checks = []

    def chk(cond, msg):
        if not cond:
            raise AssertionError("自检失败: " + msg)
        checks.append(msg)

    # ── 身份 ──
    chk(panel["id"] == "spatial_compressor" and panel["no"] == 5, "id = spatial_compressor / no = 5")
    chk(panel["zh"] == "空间压缩工厂" and panel["en"] == "Spatial Compressor", "中文名 / 英文名")
    chk(panel["power"] == "hybrid" and panel["fin"] == "steel", "power = hybrid / fin = steel")

    # ── 尺寸 / 双框 ──
    uw = panel["uw"]
    cv = panel["canvas"]
    chk(G.UI_W_MIN <= uw <= G.UI_W_MAX and uw == 208, "uw = %d ≤ 208（PAD/SLOT 试算封顶）" % uw)
    chk(cv["w"] == 184 + uw == 392, "canvas w = 184 + uw = %d" % cv["w"])
    chk(cv["h"] == G.PAD * 2 + G.PANEL_H + G.INV_GAP + G.INV_H == 256, "canvas h = 2×PAD + 栈高 = %d" % cv["h"])
    stack_h = cv["ui"]["h"] + cv["gap"]["h"] + cv["inv"]["h"]
    chk(stack_h == 240, "面板栈高 = PANEL_H 134 + 缝 10 + 物品栏 96 = %d" % stack_h)
    chk(cv["ui"] == {"x": 38, "y": 8, "w": uw, "h": 134}, "ui 区 (38, 8, %d, 134)" % uw)
    chk(cv["inv"]["w"] == 176 and cv["inv"]["h"] == 96, "物品栏 176×96（原版外观）")
    chk(cv["gap"]["h"] == 10, "机器 UI 与物品栏之间留缝 10")
    for reg in ("ui", "inv", "gap", "jei"):
        r = cv[reg]
        if reg == "gap":
            ok = 0 <= r["x"] and r["x"] + r["w"] <= cv["w"] and 0 <= r["y"] and r["y"] + r["h"] <= cv["h"]
        elif reg == "jei":
            ok = all(0 <= r[k]["x"] and r[k]["x"] + r[k]["w"] <= cv["w"] and
                     r[k]["y"] >= 0 and r[k]["y"] + r[k]["h"] <= cv["h"] for k in ("left", "right"))
        else:
            ok = 0 <= r["x"] and r["x"] + r["w"] <= cv["w"] and 0 <= r["y"] and r["y"] + r["h"] <= cv["h"]
        chk(ok, "%s 区不越界画布" % reg)

    # ── ops 结构 / 边界 ──
    uops = ui.ops
    cops = cv["ops"]
    chk(len(uops) > 300 and len(cops) > 600, "显示列表规模：ui %d ops / canvas %d ops" % (len(uops), len(cops)))
    for i, o in enumerate(cops):
        _check_op(o, "canvas[%d]" % i)
    chk(set(o[0] for o in cops) <= {"r", "t", "p", "a"}, "ops 类型仅 r / t / p / a（无渐变 / 模糊 / 外链）")

    # UI 局部 ops 全部落在面板 (0..uw, 0..PH) 内
    minx = miny = 10 ** 9
    maxx = maxy = -10 ** 9
    for i, o in enumerate(uops):
        if o[0] == "r":
            x, y, w, h = o[1], o[2], o[3], o[4]
            assert 0 <= x and 0 <= y and x + w <= uw and y + h <= PH, ("ui rect 越界", o)
            minx, miny, maxx, maxy = min(minx, x), min(miny, y), max(maxx, x + w), max(maxy, y + h)
        elif o[0] == "t":
            x0, y0, x1, y1 = _text_bbox(o)
            assert x0 >= -0.01 and y0 >= 0 and x1 <= uw + 0.01 and y1 <= PH + 0.01, ("ui text 越界", o, (x0, y0, x1, y1))
            minx, miny, maxx, maxy = min(minx, x0), min(miny, y0), max(maxx, x1), max(maxy, y1)
        elif o[0] == "p":
            pts = o[2]
            xs, ys = pts[0::2], pts[1::2]
            assert min(xs) >= 0 and max(xs) <= uw and min(ys) >= 0 and max(ys) <= PH, ("ui poly 越界", o)
        elif o[0] == "a":
            cx, cy, r = o[1], o[2], o[3]
            assert cx - r - o[7] >= 0 and cx + r + o[7] <= uw and cy - r - o[7] >= 0 and cy + r + o[7] <= PH, ("ui arc 越界", o)
    chk(True, "ui 局部 ops 全部落在 (0..%d, 0..%d)（实际 bbox x %.1f..%.1f / y %.1f..%.1f）" % (uw, PH, minx, maxx, miny, maxy))

    # 文本两两不重叠（同基线带内）
    texts = [o for o in uops if o[0] == "t"]
    overlaps = []
    for i in range(len(texts)):
        a = _text_bbox(texts[i])
        for j in range(i + 1, len(texts)):
            b = _text_bbox(texts[j])
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 0.6 and oy > 0.6:
                overlaps.append((texts[i][3], texts[j][3], round(ox, 1), round(oy, 1)))
    chk(not overlaps, "面板内 %d 条文本两两不重叠（按 G.tw 估算宽）: %s" % (len(texts), overlaps))

    # ── 颜色来源 ──
    allowed = set()
    for name in G.PAL:
        allowed |= set(G.PAL[name].values())
    allowed |= set(G.SCR.values()) | set(G.HOT.values()) | set(G.LASER.values()) | set(G.CYAN.values())
    allowed |= set(G.POWER.values())
    allowed |= set(ACC.values()) | set(VOID.values())
    ucolors = set()
    for o in uops:
        ucolors.add(o[5] if o[0] == "r" else o[4] if o[0] == "t" else o[1] if o[0] == "p" else o[6])
    stray = sorted(c for c in ucolors if c not in allowed)
    chk(not stray, "面板颜色全部来自 v5 PAL / SCR / HOT / LASER / CYAN / POWER + 本机主题青绿·虚空紫（%d 色，越界 %s）" % (len(ucolors), stray))
    for c in list(ACC.values()) + [VOID["Z"], VOID["Y"]]:
        chk(c in ucolors, "主题色 %s 已用于面板" % c)
    # 物品栏区域必须是原版外观
    inv = cv["inv"]
    vanilla = set(G.VANILLA.values())
    inv_ops = [o for o in cops if o[0] == "r" and inv["x"] <= o[1] < inv["x"] + inv["w"] and inv["y"] <= o[2] < inv["y"] + inv["h"]]
    inv_cols = set(o[5] for o in inv_ops)
    ref_inv = G.build_inventory()
    chk(inv_cols <= vanilla, "物品栏只使用原版灰/白/黑")
    chk({"#c6c6c6", "#ffffff", "#555555", "#000000", "#8b8b8b", "#373737"} <= inv_cols, "物品栏原版面板/槽位取色齐全")
    chk(len(inv_ops) == sum(1 for o in ref_inv.ops if o[0] == "r") and
        any(o[0] == "t" and o[3] == "物品栏" and o[4] == "#404040" for o in cops),
        "物品栏 = G.build_inventory() 原版外观（%d rect + 「物品栏」#404040 标签）" % len(inv_ops))

    # ── 0 外链 / 无渐变模糊贴图 ──
    blob = json.dumps(panel, ensure_ascii=False)
    bad = [w for w in ("http://", "https://", "data:", "<img", "<link", "<script", "src=", "url(", "gradient", "blur", "box-shadow", "generic_54") if w in blob]
    chk(not bad, "0 外链 / 0 内嵌贴图 / 0 渐变模糊（禁用词: %s）" % bad)

    # ── 槽位 / 罐 / 条 / chips / 端口 / 档位 与配方一致 ──
    wells = set()
    for o in uops:
        if o[0] == "r" and o[3] == 16 and o[4] == 16 and o[5] == G.SCR["S"]:
            wells.add((o[1] - 1, o[2] - 1))
    want_wells = {(SLOT_X + (i % SLOT_COLS) * 18, SLOT_Y + (i // SLOT_COLS) * 18) for i in range(SLOT_N)}
    want_wells.add((OUT_X, OUT_Y))
    chk(wells == want_wells and len(wells) == 10,
        "只读槽井 10 格 = 输入 3×3（9 格，基岩合金锭×9）+ 输出 1 格（基岩合金块×1）")
    texts_all = [o[3] for o in uops if o[0] == "t"]
    for need in ("输入 3×3 · 9 锭", "输出", "基岩合金块", "9 锭→1 块", "只读 · 9 锭已满"):
        chk(need in texts_all, "槽位区文本「%s」存在" % need)
    # 9 个输入槽填「锭」+ 1 个输出槽「块」
    chk(texts_all.count("锭") == 9 and texts_all.count("块") == 1, "槽位图标：9×「锭」+ 1×「块」（计数与配方一致）")

    # 龙息罐：铜法兰框 + 紫填充（100 / 1000 mB → 31×0.10 ≈ 3px）
    tx, ty, tw_, th_ = TANK
    tank_frame = any(o[0] == "r" and o[1] == tx - 1 and o[2] == ty - 1 and o[3] == tw_ + 2 and o[4] == th_ + 2
                     and o[5] == G.COPPER["m"] for o in uops)
    fluid_pct = 100.0 * STATE["fluid_cur"] / STATE["fluid_max"]
    fh = int(round((th_ - 2) * fluid_pct / 100.0))
    tank_fill = [o for o in uops if o[0] == "r" and o[5] == VOID["Z"] and o[1] == tx + 1 and o[3] == tw_ - 2
                 and o[2] + o[4] == ty + th_ - 1 and o[4] == fh]
    chk(tank_frame and len(tank_fill) == 1, "龙息罐 1 只：tank_v 紫填充 100/1000 mB（%d px 高）+ 亮边" % fh)
    chk("龙息" in texts_all and "100" in texts_all and "mB" in texts_all, "龙息罐读数「龙息 / 100 mB」存在")

    # 读数条：slim_bar 暗框 (INK, h=7) 共 3 + 2 = 5 条（FE / 应力 / 进度 + 折叠度 / 龙息注入）
    bar_rects = []
    for i, o in enumerate(uops):
        if o[0] == "r" and o[4] == 7 and o[5] == G.INK and i + 1 < len(uops):
            n = uops[i + 1]
            if (n[0] == "r" and n[1] == o[1] + 1 and n[2] == o[2] + 1 and n[3] == o[3] - 2
                    and n[4] == 5 and n[5] == G.SCR["S"]):
                bar_rects.append((o[1], o[2], o[3]))
    want_bars = [(67, 68, 52), (67, 76, 52), (67, 84, 52), (127, 74, 70), (127, 83, 70)]
    chk(sorted(bar_rects) == sorted(want_bars), "slim_bar 读数条 5 条：FE / 应力 / 进度 + 折叠度 / 龙息注入")
    for need in ("FE", "24,000/36,000", "应力", "0 / 48 SU", "进度", "85 / 100 刻", "折叠度", "3.2 / 4×", "龙息注入", "100/1 000 mB"):
        chk(need in texts_all, "读数文本「%s」存在" % need)
    chk(STATE["fe_cur"] == 24000 and STATE["fe_max"] == 36000 and ACTIVE_MODE["fe"] == 36000 and ACTIVE_MODE["ticks"] == 100
        and ACTIVE_MODE["su"] == 48 and ACTIVE_MODE["fluid_mb"] == 100,
        "FE/应力/进度/龙息读数与配方一致（36,000 FE / 100 刻 / 48 SU / 100 mB）")

    # 签名仪表窗：window 框 + 青绿场环 + 菱形折叠 + 冲头行程 + 龙息注入读数
    win_ok = any(o[0] == "r" and o[1] == WIN[0] and o[2] == WIN[1] and o[3] == WIN[2] and o[4] == WIN[3] for o in uops)
    chk(win_ok, "签名仪表窗 window(123,23,78,70) 存在（内区 126,26,72×64）")
    win_ops = []
    for o in uops:
        if o[0] == "r":
            if WIN[0] <= o[1] and o[1] + o[3] <= WIN[0] + WIN[2] and WIN[1] <= o[2] and o[2] + o[4] <= WIN[1] + WIN[3]:
                win_ops.append(o)
        elif o[0] == "t":
            x0, y0, x1, y1 = _text_bbox(o)
            if x0 >= WIN[0] - 0.01 and x1 <= WIN[0] + WIN[2] + 0.01 and y0 >= WIN[1] and y1 <= WIN[1] + WIN[3] + 0.01:
                win_ops.append(o)
        elif o[0] == "p":
            xs, ys = o[2][0::2], o[2][1::2]
            if WIN[0] <= min(xs) and max(xs) <= WIN[0] + WIN[2] and WIN[1] <= min(ys) and max(ys) <= WIN[1] + WIN[3]:
                win_ops.append(o)
    win_cols = set()
    for o in win_ops:
        win_cols.add(o[5] if o[0] == "r" else o[4] if o[0] == "t" else o[1])
    chk(ACC["T"] in win_cols and ACC["U"] in win_cols and ACC["V"] in win_cols and VOID["Z"] in win_cols and VOID["Y"] in win_cols,
        "签名仪表窗内含青绿场环 T/U/V + 虚空紫 T 射流 Z/Y")
    for need in ("空间场压缩", "78%", "冲头行程", "64%", "折叠环 · 3.2×", "龙息注入", "mB/批"):
        chk(need in texts_all, "签名仪表文本「%s」存在" % need)
    # 像素场环结构：折叠方框 21/15/9 三层（各 4 条 1px 边）+ 中心菱形 2 层（px_poly 逐行 span）
    dia_u = [o for o in uops if o[0] == "r" and o[5] == ACC["U"] and 138 <= o[1] <= 146 and 44 <= o[2] <= 53]
    dia_v = [o for o in uops if o[0] == "r" and o[5] == ACC["V"] and 138 <= o[1] <= 146 and 44 <= o[2] <= 53]
    chk(len(dia_u) >= 5 and len(dia_v) >= 1, "折叠中心菱形 2 层（U 外 / V 内亮芯）：U %d span / V %d span" % (len(dia_u), len(dia_v)))
    for s, col in ((21, G.GRAPHITE["l"]), (15, ACC["T"]), (9, ACC["U"])):
        x, y = 143 - s // 2, 49 - s // 2
        edges = sum(1 for o in uops if o[0] == "r" and o[5] == col and
                    ((o[1] == x and o[2] == y and o[3] == s and o[4] == 1) or
                     (o[1] == x and o[2] == y + s - 1 and o[3] == s and o[4] == 1) or
                     (o[1] == x and o[2] == y and o[3] == 1 and o[4] == s) or
                     (o[1] == x + s - 1 and o[2] == y and o[3] == 1 and o[4] == s)))
        chk(edges == 4, "折叠方框 %d×%d 四边齐（%s）" % (s, s, col))

    # 停机 chips：7 枚，恰 1 枚亮红（缺应力）
    chip_cols = [o for o in uops if o[0] == "r" and o[4] == 5 and o[5] == G.ALARM]
    chk(len(chip_cols) == 1, "停机 chips 恰 1 枚亮红（当前示例停机原因）")
    chip_txts = [o for o in uops if o[0] == "t" and o[2] == CHIPS_Y + 1 and o[3] in CHIPS]
    chk(sorted(o[3] for o in chip_txts) == sorted(CHIPS) and len(CHIPS) == 7, "7 枚 chips 文本齐全：%s" % " / ".join(CHIPS))
    on_txt = [o[3] for o in chip_txts if o[4] == G.CREAM_HI]
    chk(on_txt == [ACTIVE_CHIP], "亮红 chip = %s" % ACTIVE_CHIP)

    # 端口指示：6 口，角色名齐全
    port_txts = [o[3] for o in uops if o[0] == "t" and o[2] == PORT_Y and o[6] == 2]
    chk(port_txts == [p["role"] for p in PORTS] and len(port_txts) == 6,
        "端口指示 6 口：%s" % " / ".join(port_txts))
    chk([p["role"] for p in PORTS] == ["ITEM_IN", "ITEM_OUT", "FLUID_IN", "FE", "STRESS", "CONTROLLER"],
        "端口 roles 与 machine.json 完全一致")

    # 底部档位 / 按钮：6 个，含三档模式 + 压缩/解压
    btn_txts = [o[3] for o in uops if o[0] == "t" and o[2] == BTN_Y + 4]
    chk(btn_txts == BUTTONS and len(btn_txts) == 6, "底部按钮/档位 6 个：%s" % " / ".join(btn_txts))
    chk([m["label"] for m in MODES] == BUTTONS[:3] and len(MODES) == 3, "模式档 3 个与 MODES 一致（基岩合金块 / 金块 9↔1 / 铁块 9↔1）")

    # 标题 + 动力徽标
    for need in ("W5", "空间压缩工厂", "SPATIAL COMPRESSOR", "FE+应力"):
        chk(need in texts_all, "标题/动力文本「%s」存在" % need)
    chk(any(o[0] == "r" and o[1] == 3 and o[2] == 23 and o[3] == 2 and o[5] == G.POWER["hybrid"] for o in uops),
        "左侧 2px 混合动力强调条（#8a6fc8）")

    # ── anim（_shared/ANIM.md：8 fps 预计算帧叠加；静态 canvas.ops 不动）──
    anim = panel.get("anim")
    chk(isinstance(anim, dict), "panel.json 含 anim 字段")
    nf = anim["frames"]
    chk(anim["fps"] == 8 and nf == ANIM_FRAMES == 24 and len(anim["frames_ops"]) == nf,
        "anim: fps=%d · frames=%d · frames_ops=%d（周期 %.1f s）" % (anim["fps"], nf, len(anim["frames_ops"]), nf / anim["fps"]))
    chk(len(anim["summary"]) > 20 and len(anim["binding"]) == 5 and len(anim["static"]) == 2,
        "anim: summary / binding(5) / static(2) 说明齐全")
    regions = [tuple(r) for r in anim["regions"]]
    chk(regions == [tuple(r) for r in ANIM_REGIONS] and len(regions) == 2,
        "anim: regions = %s（整画布坐标：折叠场环盒+注入 / 冲头行程表）" % (anim["regions"],))
    for (rx, ry, rw, rh) in regions:
        assert 0 <= rx and 0 <= ry and rx + rw <= cv["w"] and ry + rh <= cv["h"], ("anim region 越界", (rx, ry, rw, rh))
    (ra, rb) = regions
    chk(not (ra[0] < rb[0] + rb[2] and rb[0] < ra[0] + ra[2] and ra[1] < rb[1] + rb[3] and rb[1] < ra[1] + ra[3]),
        "anim: regions 在画布内且互不重叠")
    max_frame_ops = 0
    anim_colors = set()
    sigs = set()
    for f, fops in enumerate(anim["frames_ops"]):
        max_frame_ops = max(max_frame_ops, len(fops))
        for i, o in enumerate(fops):
            _check_op(o, "anim[%d][%d]" % (f, i))
            bb = _op_bbox(o)
            assert 0 <= bb[0] and 0 <= bb[1] and bb[2] <= cv["w"] and bb[3] <= cv["h"], ("anim op 越界画布", f, o)
            assert any(rx <= bb[0] and bb[2] <= rx + rw and ry <= bb[1] and bb[3] <= ry + rh for (rx, ry, rw, rh) in regions), \
                ("anim op 越出动画区域", f, o)
            anim_colors.add(_op_color(o))
        # 每个 region：首个与它相交的 op 必须是不透明矩形且完全盖住 region（无残影）
        for (rx, ry, rw, rh) in regions:
            first = None
            for o in fops:
                bb = _op_bbox(o)
                if bb[0] < rx + rw and bb[2] > rx and bb[1] < ry + rh and bb[3] > ry:
                    first = o
                    break
            ok = (first is not None and first[0] == "r" and first[1] <= rx and first[2] <= ry
                  and first[1] + first[3] >= rx + rw and first[2] + first[4] >= ry + rh)
            assert ok, ("anim 帧未先完整覆盖 region（会残影）", f, (rx, ry, rw, rh), first)
        sigs.add(json.dumps(fops, ensure_ascii=False))
    chk(max_frame_ops <= 600, "anim: 每帧叠加 ops ≤ 600（最大 %d，最小 %d）" % (max_frame_ops, min(len(x) for x in anim["frames_ops"])))
    chk(len(sigs) == nf, "anim: %d 帧两两不同（实际 %d 个独立帧）" % (nf, len(sigs)))
    stray_a = sorted(c for c in anim_colors if c not in allowed)
    chk(not stray_a, "anim: 颜色全部来自本面板已有色板（%d 色，越界 %s）" % (len(anim_colors), stray_a))
    # 无缝循环：第 23 帧 → 第 0 帧状态连续
    d_ring = (_ring_base(0) - _ring_base(nf - 1)) % 100
    d_ram = abs(_ram_dy(0) - _ram_dy(nf - 1))
    d_fold = abs(_fold_delta(0) - _fold_delta(nf - 1))
    d_jet = (_jet_phase(0) - _jet_phase(nf - 1)) % 4
    chk(3 <= d_ring <= 6 and d_ram <= 1 and d_fold <= 1 and d_jet == 1,
        "anim: 无缝循环（帧 23→0 场环 +%dpx / 冲头 %dpx / 折叠 %dpx / 射流相位 3→0）" % (d_ring, d_ram, d_fold))
    # 帧 0 = 静态基线（head_y=50、折叠中框 15 / 内框 9、射流亮芯在 128）
    f0 = anim["frames_ops"][0]
    chk(any(o[0] == "r" and o[1] == 167 + ANIM_UX and o[2] == 50 + ANIM_UY and o[3] == 7 and o[4] == 1 and o[5] == G.COPPER["h"] for o in f0)
        and any(o[0] == "r" and o[1] == 136 + ANIM_UX and o[2] == 42 + ANIM_UY and o[3] == 15 and o[4] == 1 and o[5] == ACC["T"] for o in f0)
        and any(o[0] == "r" and o[1] == 139 + ANIM_UX and o[2] == 45 + ANIM_UY and o[3] == 9 and o[4] == 1 and o[5] == ACC["U"] for o in f0)
        and any(o[0] == "r" and o[1] == 128 + ANIM_UX and o[2] == 48 + ANIM_UY and o[3] == 1 and o[4] == 3 and o[5] == VOID["Y"] for o in f0),
        "anim: 帧 0 = 静态基线（冲头 head_y=50 / 折叠 15·9 / 射流亮芯在 128）")
    # 冲头往复只改杆长与冲头位置，不越出竖表
    ys = sorted(set(o[2] - ANIM_UY for fops in anim["frames_ops"] for o in fops
                    if o[0] == "r" and o[5] == G.COPPER["h"] and o[1] - ANIM_UX == 167 and o[3] == 7))
    chk(ys == [47, 48, 49, 50, 51, 52, 53], "anim: 冲头 head_y 往复 47..53（±3px）: %s" % ys)

    # ── ANIM_R2：折叠框收张与冲头共享同一压缩相位（收=压缩、张=回弹）──
    same_phase = all(((dl == 0 and abs(_ram_dy(p)) <= 1) or (dl != 0 and ((dl > 0) == (_ram_dy(p) > 0))))
                     for p in range(ANIM_FRAMES) for dl in (_fold_delta(p),))
    chk(same_phase, "ANIM_R2: 折叠框收张与冲头同相位（p=6 收 13/7 + 冲头 %+d 下压；p=18 张 17/11 + 冲头 %+d 回升）"
        % (_ram_dy(6), _ram_dy(18)))
    # ── ANIM_R2：运行 / 停机状态补丁 state_ops ──
    so = anim.get("state_ops")
    chk(isinstance(so, dict) and set(so.keys()) == {"running", "stopped"}, "ANIM_R2: anim.state_ops 两键齐全（running / stopped）")
    run_ops, stop_ops = so["running"], so["stopped"]
    chk(len(run_ops) > 20 and stop_ops == [],
        "ANIM_R2: state_ops.running = %d ops（运行态补丁）；state_ops.stopped = 空补丁（静态第一版即停机示例 → 像素与静态一致）" % len(run_ops))
    chk(STATE["status"] == STOP_STATUS == "停机 · 缺应力" and STATE["hint"] == STOP_HINT and "缺应力" in STATE["hint"]
        and STOP_STATUS in texts_all and STOP_HINT in texts_all,
        "ANIM_R2: 静态状态文案即停机示例「%s」+「%s」（stopped 空补丁无残影/无差异）" % (STOP_STATUS, STOP_HINT))
    chk(any(o[0] == "r" and o[1] == 8 and o[2] == 96 and o[3] == 3 and o[4] == 3 and o[5] == G.SCR["A"] for o in uops)
        and not any(o[0] == "r" and o[1] == 8 and o[2] == 96 and o[3] == 3 and o[4] == 3 and o[5] == G.SCR["G"] for o in uops),
        "ANIM_R2: 静态停机 LED = 琥珀 SCR.A（非绿）")
    # 带（整画布坐标）与保护区（面板局部）：不与动画 regions / 槽位 / 罐 / 读数条 / 窗 / 按钮相交
    bands_local = [STATUS_BAND_LOCAL, CHIPS_BAND_LOCAL]
    bands_canvas = [(bx + ANIM_UX, by + ANIM_UY, bw, bh) for (bx, by, bw, bh) in bands_local]
    protected = [(7, 23, 61, 62), (89, 23, 31, 42), (67, 68, 52, 23), (123, 23, 78, 70), (7, 118, 194, 13)]
    assert not any(bx < rx + rw and rx < bx + bw and by < ry + rh and ry < by + bh
                   for (bx, by, bw, bh) in bands_canvas for (rx, ry, rw, rh) in regions), "state_ops 带与动画 regions 重叠"
    assert not any(bx < px_ + pw_ and px_ < bx + bw and by < py_ + ph_ and py_ < by + bh
                   for (bx, by, bw, bh) in bands_local for (px_, py_, pw_, ph_) in protected), "state_ops 带碰到保护区"
    chk(True, "ANIM_R2: state_ops 带 = 状态行 %s + chips %s；与动画 regions / 槽位 / 龙息罐 / 读数条 / 签名窗 / 按钮不重叠（物品栏 y=152 以下不涉及）"
        % (list(bands_canvas[0]), list(bands_canvas[1])))
    # running 补丁：合法 / 界内 / 限于两带 / 颜色 / 无红橙 / 覆盖 / 绿 LED / 文案
    run_cols = set()
    run_ts = []
    for i, o in enumerate(run_ops):
        _check_op(o, "state_ops.running[%d]" % i)
        bb = _op_bbox(o)
        assert 0 <= bb[0] and 0 <= bb[1] and bb[2] <= cv["w"] and bb[3] <= cv["h"], ("state_ops.running op 越界画布", o)
        assert any(rx <= bb[0] and bb[2] <= rx + rw and ry <= bb[1] and bb[3] <= ry + rh for (rx, ry, rw, rh) in bands_canvas), \
            ("state_ops.running op 越出状态行带 / chips 带", o)
        run_cols.add(_op_color(o))
        if o[0] == "t":
            run_ts.append(o)
    chk(not (run_cols & {G.ALARM, G.HOT["1"], G.HOT["2"], G.HOT["3"]}),
        "ANIM_R2: state_ops.running 无任何红/橙报警色（停机 chips 全部暗牌）")
    stray_r = sorted(c for c in run_cols if c not in allowed)
    chk(not stray_r, "ANIM_R2: state_ops.running 颜色全部取自面板色板（越界 %s）" % stray_r)
    Fk = G.FIN[MACHINE["fin"]]["k"]
    for (rx, ry, rw, rh) in bands_canvas:
        first = next(o for o in run_ops if _op_bbox(o)[0] < rx + rw and _op_bbox(o)[2] > rx and _op_bbox(o)[1] < ry + rh and _op_bbox(o)[3] > ry)
        assert (first[0] == "r" and first[5] == Fk and first[1] <= rx and first[2] <= ry
                and first[1] + first[3] >= rx + rw and first[2] + first[4] >= ry + rh), \
            ("ANIM_R2: state_ops.running 未先以面板底矩形整块覆盖带", (rx, ry, rw, rh), first)
    chk(True, "ANIM_R2: state_ops.running 两带均先以不透明面板底 %s 整块覆盖再重画（无残影，覆盖静态红灯与停机字）" % Fk)
    chk(any(o[0] == "r" and o[1] == 8 + ANIM_UX and o[2] == 96 + ANIM_UY and o[3] == 3 and o[4] == 3 and o[5] == G.SCR["G"] for o in run_ops)
        and any(o[0] == "r" and o[1] == 8 + ANIM_UX and o[2] == 96 + ANIM_UY and o[3] == 3 and o[4] == 1 and o[5] == G.LASER["G"] for o in run_ops)
        and not any(o[0] == "r" and o[1] == 8 + ANIM_UX and o[2] == 96 + ANIM_UY and o[3] == 3 and o[4] == 3 and o[5] == G.SCR["A"] for o in run_ops),
        "ANIM_R2: state_ops.running 状态 LED = 绿 SCR.G + 亮线 LASER.G（覆盖琥珀停机 LED）")
    rt = {o[3]: o for o in run_ts}
    chk(RUN_STATUS in rt and RUN_HINT in rt and all(t in rt for t in CHIPS),
        "ANIM_R2: state_ops.running 含「%s」+ 提示「%s」+ 7 枚暗牌 chips" % (RUN_STATUS, RUN_HINT))
    for o in run_ts:
        x0, y0, x1, y1 = _text_bbox(o)
        x0 -= ANIM_UX; x1 -= ANIM_UX; y0 -= ANIM_UY; y1 -= ANIM_UY
        assert x0 >= 0 and x1 <= uw and y0 >= 0 and y1 <= PH, ("ANIM_R2: state_ops.running 文本越界面板", o)
    sb_ = _text_bbox(rt[RUN_STATUS])
    hb_ = _text_bbox(rt[RUN_HINT])
    chk(sb_[2] + 2 <= hb_[0] and hb_[2] <= 201 + ANIM_UX,
        "ANIM_R2: running 文本不越界且状态字 / 提示不重叠（状态字止 x=%.1f / 提示起 x=%.1f / 面板内 ≤ 201）"
        % (sb_[2] - ANIM_UX, hb_[0] - ANIM_UX))
    rt_over = []
    for i in range(len(run_ts)):
        a = _text_bbox(run_ts[i])
        for j in range(i + 1, len(run_ts)):
            b = _text_bbox(run_ts[j])
            if min(a[2], b[2]) - max(a[0], b[0]) > 0.6 and min(a[3], b[3]) - max(a[1], b[1]) > 0.6:
                rt_over.append((run_ts[i][3], run_ts[j][3]))
    chk(not rt_over, "ANIM_R2: state_ops.running %d 条文本两两不重叠（按 G.tw 估算宽）: %s" % (len(run_ts), rt_over))

    # 静态 canvas.ops 未被动画改动（与第一版 SHA-256 逐字节比对）
    static_blob = json.dumps(panel["canvas"]["ops"], ensure_ascii=False, separators=(",", ":"))
    sha = hashlib.sha256(static_blob.encode("utf-8")).hexdigest()
    chk(sha == STATIC_OPS_SHA256, "静态 canvas.ops 逐字节未改动（SHA-256 %s…）" % sha[:12])

    # 确定性：再建一次必须逐字节一致
    p2, _ = build_panel()
    chk(json.dumps(panel, ensure_ascii=False) == json.dumps(p2, ensure_ascii=False), "确定性：两次构建 ops 完全一致")

    return checks


def main():
    panel, ui = build_panel()
    checks = self_check(panel, ui)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(panel, f, ensure_ascii=False, indent=1)
        f.write("\n")
    fsize = os.path.getsize(OUT_PATH)
    assert fsize <= 450 * 1024, ("panel.json 体积超 450 KB", fsize)
    cv = panel["canvas"]
    anim = panel["anim"]
    fops = [len(x) for x in anim["frames_ops"]]
    print("OK spatial_compressor W5「%s」 uw=%d fin=%s power=%s canvas=%dx%d stack=%d ops(ui=%d,canvas=%d) "
          "wells=10 tank=1 bars=5 chips=%d ports=%d modes=%d checks=%d"
          % (panel["zh"], panel["uw"], panel["fin"], panel["power"], cv["w"], cv["h"],
             cv["ui"]["h"] + cv["gap"]["h"] + cv["inv"]["h"], len(ui.ops), len(cv["ops"]),
             len(CHIPS), len(PORTS), len(MODES), len(checks)))
    so = anim["state_ops"]
    print("anim: fps=%d frames=%d period=%.1fs frame_ops=%d..%d total_anim_ops=%d regions=%d "
          "state_ops(running=%d,stopped=%d) json=%.1fKB (<=450KB)"
          % (anim["fps"], anim["frames"], anim["frames"] / anim["fps"], min(fops), max(fops),
             sum(fops), len(anim["regions"]), len(so["running"]), len(so["stopped"]), fsize / 1024.0))
    print("written:", OUT_PATH)


if __name__ == "__main__":
    main()
