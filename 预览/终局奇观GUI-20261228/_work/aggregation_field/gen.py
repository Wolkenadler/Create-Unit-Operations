#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""W1 aggregation_field「超固态物质聚合场」机器 GUI 设计稿生成器（确定性）。

- 输出同目录 panel.json（字段：id, no, zh, en, uw, fin, power, canvas, info, legend, notes）。
- 复用 工具/gen_machine_gui_preview.py 的原语与色板（Kit / plate / window / glass /
  draw_slot / slot_grid / tank_v / slim_bar / draw_power_badge / draw_chips /
  draw_buttons / build_canvas / FIN / PAL / SCR / HOT / ...）；
  **不**使用、不修改其内置 23 台 DATA / DESIGN / panel_*，也不运行其 main()。
- 纯像素 ops（r / t / p；弧表、刻度、指针、斜线全部用 px_arc / px_line / disc 像素原语）。
- 运行：python 预览/终局奇观GUI-20261228/_work/aggregation_field/gen.py
  → 输出「OK ...」并写出 panel.json；自检失败抛 AssertionError。
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_root(start: str) -> str:
    d = start
    for _ in range(12):
        if os.path.isfile(os.path.join(d, "工具", "gen_machine_gui_preview.py")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    raise RuntimeError("找不到工程根（需包含 工具/gen_machine_gui_preview.py）：%s" % start)


ROOT = _find_root(HERE)
TOOLS = os.path.join(ROOT, "工具")
sys.dont_write_bytecode = True
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import gen_machine_gui_preview as G  # noqa: E402

OUT_PATH = os.path.join(HERE, "panel.json")

# ═══════════════════════════════════════════════════════════════════════════
# 本机标识（W1 · 终局奇观）
# ═══════════════════════════════════════════════════════════════════════════
ID = "aggregation_field"
NO = 1
ZH = "超固态物质聚合场"
EN = "Super-Solid Aggregation Field"
UW = 208                        # 建议 200~208，封顶 208
FIN = "olive"                   # 机床绿灰绿（PAL["olive"]）
POWER = "hybrid"                # FE + 应力 混合
PANEL_H = G.PANEL_H             # 134
BODY_Y = G.BODY_Y               # 23

# 色板快捷（全部取自 v4_textures_v5 经 G 的派生；不新造面板主色）
FIN_P = G.FIN[FIN]
BRASS = G.BRASS
COPPER = G.COPPER
GBLUE = G.GBLUE
INK = G.INK
INK_SUB = G.INK_SUB
CREAM_HI = G.CREAM_HI
SCR = G.SCR
HOT = G.HOT
LASER = G.LASER
POWER_HYBRID = G.POWER["hybrid"]     # #8a6fc8 紫（hybrid 徽标 + 2px 强调条）
POWER_FE = G.POWER["fe"]             # #4a86c8 冷蓝

# 本机电光青（design.md ROUND6 焦点 ①：co 上绕组环 / em·pc 顶面小场核的 t/u/v）
E_CY = "#3fe0e6"        # u 主电光青（指针 / 读数 / 线圈负载 / 端口外读数）
E_CY_HI = "#a6ecea"     # v 高亮（线圈 LED / 点高光）
E_CY_DK = "#1e8fa6"     # t 暗档（压力内圈弧）

# ═══════════════════════════════════════════════════════════════════════════
# 配方与示例读数（数值以 memory/mc-unit-operations-bedrock-alloy-design.md 与
# 预览/终局奇观-20261228/_work/aggregation_field/design.md 为准）
# ═══════════════════════════════════════════════════════════════════════════
RECIPE = {
    "in_items": [("烧结坯", 2, "used", "烧")],
    "out_items": [("人工基岩", 2, "out", "基")],
    "fluid": ("液态下界合金", 1000),     # mB / 批
    "gas": ("氩气", 1000),               # mB / 批
    "ticks": 600,                        # 刻（30 s）
    "fe_total": 240000,                  # FE / 批
    "fe_rate": 400,                      # FE/t
    "su": 128,                           # SU
    "heat": "高温",                       # 高温要求（C_HOT 指示）
}
# 期望值（硬校验：配方常量不得漂移）
EXPECT_RECIPE = {
    "in_items": [("烧结坯", 2)],
    "out_items": [("人工基岩", 2)],
    "fluid": ("液态下界合金", 1000),
    "gas": ("氩气", 1000),
    "ticks": 600, "fe_total": 240000, "fe_rate": 400, "su": 128, "heat": "高温",
}

# 槽位井：按 GasMachineBlockEntity 现有 4 进 / 4 出物品槽（只读展示）
N_SLOTS = 4
SLOTS_IN_POS = (7, 30)
SLOTS_OUT_POS = (47, 30)
SLOTS_IN_ITEMS = {0: ("used", "烧"), 1: ("used", "烧")}
SLOTS_OUT_ITEMS = {0: ("out", "基"), 1: ("out", "基")}

# 示例读数
SAMPLE = {
    "fe_cur": 168000, "fe_max": 240000, "fe_rate": 400,
    "su_cur": 128, "su_max": 128,
    "tick_cur": 412, "tick_max": 600,
    "pressure_mpa": 1180.0, "pressure_max": 1500.0, "over_mpa": 1300.0,
    "heat_c": 1180,
    "coils": [("NW", 92), ("NE", 91), ("SW", 94), ("SE", 90)],
    "field": "8.6 T",
    "ar_p": "0.42",       # MPa（氩气缓冲罐压力副读数）
    "tanks": [
        dict(name="液态下界合金", label="下界合金", x=89, y=30, w=14, h=27,
             cur=2500, cap=4000, per_craft=1000, color=COPPER["m"], hi=COPPER["l"]),
        dict(name="氩气", label="氩气", x=109, y=30, w=14, h=27,
             cur=3200, cap=4000, per_craft=1000, color=GBLUE["m"], hi=GBLUE["l"]),
    ],
}

# 停机 chips（示例高亮「缺料」；其余暗牌）
CHIPS = [
    ("缺电", False), ("缺应力", False), ("缺热", False), ("缺料", True),
    ("缺液", False), ("缺气", False), ("输出满", False), ("结构未成型", False),
]
CHIP_ON = "缺料"

# 底部静态按钮（首个按钮「运行」在运行态亮绿 LED，来自 G.draw_buttons 口径）
FOOT = ["运行", "暂停", "配方 1/1", "自动", "复位"]

# 端口指示（roles：ITEM_IN, ITEM_OUT, FLUID_IN, GAS, FE, STRESS, CONTROLLER）
# (短标签, LED 色, LED 高光, 完整 role)
PORTS = [
    ("IN", SCR["G"], LASER["G"], "ITEM_IN"),
    ("OUT", BRASS["l"], BRASS["h"], "ITEM_OUT"),
    ("液入", COPPER["l"], COPPER["h"], "FLUID_IN"),
    ("气", GBLUE["l"], GBLUE["h"], "GAS"),
    ("FE", POWER_FE, GBLUE["l"], "FE"),
    ("应力", COPPER["h"], COPPER["l"], "STRESS"),
    ("中控", CREAM_HI, CREAM_HI, "CONTROLLER"),
]

# 状态 / chips / 按钮：供 G.draw_chips / G.draw_buttons 复用
M = {
    "id": ID, "no": NO, "name": ZH, "en": EN,
    "state": "running",
    "status": "运行中 · 超固相聚合",
    "chips": [{"txt": t, "on": on} for t, on in CHIPS],
    "foot": FOOT,
}
D = {"fin": FIN, "power": POWER, "uw": UW}

# 几何常量（UI 局部坐标）
HDR = (5, 4, UW - 10, 17)
BADGE = (UW - 8 - 36, 6, 36, 13)          # (164, 6, 36, 13)
WIN_RECT = (127, 23, 74, 70)              # inner (130, 26, 68, 64)
BARS_X, BARS_W, BAR_H, BAR_Y0, BAR_STEP = 7, 114, 6, 73, 7
CAPTION_Y = 66.2
STATUS_Y = 95
PORTS_Y, PORTS_H, PORTS_GAP = 95, 8, 2

# 超高压压力表几何（UI 局部坐标；与静态版式一致）
GAUGE_CX, GAUGE_CY, GAUGE_R = 151, 59, 17
GAUGE_A0, GAUGE_SW = 225.0, 270.0
GAUGE_FRAC = max(0.0, min(1.0, SAMPLE["pressure_mpa"] / SAMPLE["pressure_max"]))   # 0.78667
GAUGE_OVER = max(0.0, min(1.0, SAMPLE["over_mpa"] / SAMPLE["pressure_max"]))       # 0.86667
GAUGE_ANGLE_BASE = GAUGE_A0 + GAUGE_SW * GAUGE_FRAC                                 # 437.4°

# 动画（预计算帧；见 ANIM.md）：仅超高压压力表指针围绕示例 1 180 MPa 正弦摆动
ANIM_FPS = 8
ANIM_FRAMES = 24                     # 周期 24 帧 = 3 s
ANIM_AMP_DEG = 4.0                   # ±4°（≈ ±22 MPa / ±1.9%）
ANIM_REGIONS_LOCAL = (
    (148, 56, 19, 6),   # A 主区：指针杆 + 轴心 + 内圈弧端 + 刻度（x 148..166, y 56..61）
    (160, 54, 7, 2),    # B 尖端上摆区（x 160..166, y 54..55）→ 两块都避开「MPa」字 bbox（y 52..56, x 147.4..154.6）
)
ANIM_COVER_COLOR = G.GRAPHITE["e"]   # 窗井玻璃底色（G.window inner 底）

# 状态补丁（ANIM_R2）：state_ops.running / state_ops.stopped 覆盖区（UI 局部坐标）
STOP_REASON = CHIP_ON                 # "缺料"（第一版静态示例停机原因）
STOP_STATUS = "暂停 · " + STOP_REASON  # 「暂停 · 缺料」
RUN_STATUS = M["status"]              # 「运行中 · 超固相聚合」
PATCH_FILL = FIN_P["k"]               # 面板搪瓷底填充色 #898e7e（覆盖区底色；plate 内部为纯色）
STATUS_PATCH_LOCAL = (7, 94, 66, 9)      # 状态 LED + 状态文字 → 画布 (45, 102, 66, 9)
CHIPS_PATCH_LOCAL = (7, 105, 152, 9)     # 停机 chips 行 → 画布 (45, 113, 152, 9)
BUTTONS_PATCH_LOCAL = (7, 116, 194, 13)  # 底部按钮行 → 画布 (45, 124, 194, 13)
# 静态 canvas.ops（第一版）紧凑 JSON 的 sha256 —— 加动画后必须保持不变
STATIC_OPS_SHA256 = "adef4cf9770c8fafce3c87736b4efa1e68b6fcd0cfd1f98b3c0d3ecda5cd0a8a"

# 配方行（宽 ≤ 116；4.1px 下约 112）
RECIPE_LINE = "烧结坯×2 + 下界液1000 + 氩1000 → 人工基岩×2"
RECIPE_LINE_SIZE = 4.1
RECIPE_LINE_MAXW = 116.0

# ═══════════════════════════════════════════════════════════════════════════
# 文本格式化（示例读数）
# ═══════════════════════════════════════════════════════════════════════════
def _fmt_int(n: int) -> str:
    return "{:,}".format(int(n))


def _fmt_space(n) -> str:
    return _fmt_int(n).replace(",", " ")     # 1180 → "1 180"


def _fmt_heat(c: int) -> str:
    return _fmt_space(c) + "°C"


FE_TEXT = "%s / %s FE · %d FE/t" % (
    _fmt_int(SAMPLE["fe_cur"]), _fmt_int(SAMPLE["fe_max"]), SAMPLE["fe_rate"])
SU_TEXT = "%d / %d SU" % (SAMPLE["su_cur"], SAMPLE["su_max"])
PROG_PCT = round(100.0 * SAMPLE["tick_cur"] / SAMPLE["tick_max"])
PROG_TEXT = "%d / %d 刻 · %d%%" % (SAMPLE["tick_cur"], SAMPLE["tick_max"], PROG_PCT)
HEAT_TEXT = "高温 " + _fmt_heat(SAMPLE["heat_c"])
RANGE_TEXT = "量程 0–%d MPa" % int(SAMPLE["pressure_max"])
PRESS_TEXT = "%s MPa" % _fmt_space(SAMPLE["pressure_mpa"])
TAG_TEXT = "9×9×9 · 终局奇观"
STATUS_TAG = "运行中 · 超固相聚合"

# ═══════════════════════════════════════════════════════════════════════════
# 各区绘制
# ═══════════════════════════════════════════════════════════════════════════
def draw_header(k):
    """标题铭牌：W1 黄铜编号 + 中文名 + 英文副标 + 9×9×9 小标 + hybrid 徽标。"""
    x, y, w, h = HDR
    G.plate(k, x, y, w, h, FIN_P["l"], FIN_P["e"], FIN_P["h"], FIN_P["d"], cut=2)
    # 编号牌（黄铜）
    G.plate(k, 8, 6, 15, 13, BRASS["l"], BRASS["e"], BRASS["h"], BRASS["m"], cut=1)
    k.t(15.5, 8, "W1", INK, 7, "c", bold=True, mono=True)
    # 中文名（两行式：上中文 / 下英文，避免 8 字中文 + 长英文与徽标相撞）
    k.t(27, 4, ZH, INK, 8.5, "l", bold=True)
    k.t(27, 13, EN, INK_SUB, 4.5, "l", mono=True)
    # 右侧小标 + 动力徽标
    G.draw_power_badge(k, BADGE[0], BADGE[1], BADGE[2], BADGE[3], POWER)
    k.t(BADGE[0] - 4, 10.5, TAG_TEXT, INK_SUB, 4.5, "r")


def draw_slots(k):
    """输入 4（2×2）+ 输出 4（2×2）只读槽位井。"""
    G.group_label(k, SLOTS_IN_POS[0], 23, "输入 4 · 只读", FIN)
    G.slot_grid(k, SLOTS_IN_POS[0], SLOTS_IN_POS[1], N_SLOTS, 2, FIN, items=SLOTS_IN_ITEMS)
    G.group_label(k, SLOTS_OUT_POS[0], 23, "输出 4 · 只读", FIN)
    G.slot_grid(k, SLOTS_OUT_POS[0], SLOTS_OUT_POS[1], N_SLOTS, 2, FIN, items=SLOTS_OUT_ITEMS)


def draw_tanks(k):
    """双罐：液态下界合金罐（铜色）+ 氩气罐（浅蓝），各带 mB 读数。"""
    for t in SAMPLE["tanks"]:
        cx = t["x"] + t["w"] / 2.0
        pct = 100.0 * t["cur"] / t["cap"]
        k.t(cx, 23, t["label"], INK, 4.5, "c", bold=True)
        G.tank_v(k, t["x"], t["y"], t["w"], t["h"], pct, t["color"], t["hi"], frame=BRASS["d"])
        k.t(cx, 60, "%d mB" % t["cur"], INK, 4, "c", bold=True, mono=True)


def draw_recipe_line(k):
    k.t(7, CAPTION_Y, RECIPE_LINE, INK, RECIPE_LINE_SIZE, "l")


def draw_bars(k):
    fe_pct = 100.0 * SAMPLE["fe_cur"] / SAMPLE["fe_max"]
    G.slim_bar(k, BARS_X, BAR_Y0, BARS_W, BAR_H, "FE", FE_TEXT, fe_pct, POWER_FE, GBLUE["l"])
    su_pct = 100.0 * SAMPLE["su_cur"] / SAMPLE["su_max"]
    G.slim_bar(k, BARS_X, BAR_Y0 + BAR_STEP, BARS_W, BAR_H, "应力", SU_TEXT, su_pct,
               COPPER["l"], COPPER["h"])
    pr_pct = 100.0 * SAMPLE["tick_cur"] / SAMPLE["tick_max"]
    G.slim_bar(k, BARS_X, BAR_Y0 + 2 * BAR_STEP, BARS_W, BAR_H, "进度", PROG_TEXT, pr_pct,
               SCR["G"], LASER["G"])


def draw_gauge(k, cx, cy, r, angle_deg):
    """超高压压力表（像素弧表）：表轨 / 超压区 / 内圈压力弧 / 刻度 / 指针 / 轴心 / MPa 字。
    静态调用 angle_deg = GAUGE_ANGLE_BASE（示例 1 180 MPa）；动画帧只改 angle_deg。"""
    a0, sw = GAUGE_A0, GAUGE_SW
    frac, over = GAUGE_FRAC, GAUGE_OVER
    # 外圈表轨（钢灰）
    G.px_arc(k, cx, cy, r, a0, a0 + sw, G.STEEL["m"], 2)
    # 超压区（1300–1500 MPa → HOT 橙）
    G.px_arc(k, cx, cy, r, a0 + sw * over, a0 + sw, HOT["3"], 2)
    # 当前压力内圈弧（暗电光青，0 → 78.7%；静态，不参与动画）
    G.px_arc(k, cx, cy, r - 7, a0, a0 + sw * frac, E_CY_DK, 2)
    # 刻度：0–100% 每 10%（i 偶数为主刻度）
    for i in range(11):
        a = math.radians(a0 + sw * i / 10.0)
        r_out = r - 2
        r_in = r - (5 if i % 2 == 0 else 4)
        x0 = int(round(cx + r_out * math.sin(a)))
        y0 = int(round(cy - r_out * math.cos(a)))
        x1 = int(round(cx + r_in * math.sin(a)))
        y1 = int(round(cy - r_in * math.cos(a)))
        G.px_line(k, x0, y0, x1, y1, CREAM_HI if i % 2 == 0 else G.STEEL["h"], 1)
    # 指针（电光青，中心 → r-4）
    a = math.radians(angle_deg)
    nx = int(round(cx + (r - 4) * math.sin(a)))
    ny = int(round(cy - (r - 4) * math.cos(a)))
    G.px_line(k, cx, cy, nx, ny, E_CY, 2)
    # 轴心
    G.disc(k, cx, cy, 3, INK)
    G.disc(k, cx, cy, 2, COPPER["l"])
    k.r(cx, cy, 1, 1, E_CY)
    # 弧内单位
    k.t(cx, cy - 7.5, "MPa", G.GRAPHITE["l"], 4, "c", mono=True)


def draw_signature_window(k):
    """签名仪表窗：超高压压力表（MPa 弧表 + 刻度 + 指针 + 超压区）+ 高温 pill
    + 四角超导线圈负载 / 场强 / 氩气压力副读数。"""
    ix, iy, iw, ih = G.window(k, *WIN_RECT)      # inner (130, 26, 68, 64) → 底 90

    # ── 标题 + 高温 pill（C_HOT）──────────────────────────────────────
    k.t(ix + 1, iy + 1, "超高压压力表", SCR["A"], 5, "l", bold=True)
    pw = int(math.ceil(G.tw(HEAT_TEXT, 4.5))) + 4
    px = ix + iw - 1 - pw
    py = iy + 1
    k.r(px, py, pw, 8, INK)
    k.r(px + 1, py + 1, pw - 2, 6, HOT["3"])
    k.r(px + 1, py + 1, pw - 2, 1, HOT["4"])
    k.t(px + pw / 2.0, py + 1, HEAT_TEXT, INK, 4.5, "c", bold=True)

    # ── 超高压压力表（270° 弧表；指针角度参数化，静态=示例 1 180 MPa）──
    draw_gauge(k, GAUGE_CX, GAUGE_CY, GAUGE_R, GAUGE_ANGLE_BASE)
    # 数值读数 + 量程注记
    k.t(GAUGE_CX, iy + 47, PRESS_TEXT, E_CY, 7, "c", bold=True, mono=True)
    k.t(ix + 1, iy + 56.5, RANGE_TEXT, G.GRAPHITE["l"], 4, "l")

    # ── 右列副读数：四角线圈负载 / 场强 / 氩压（起点在高温 pill 之下 y≥36）──
    rx = ix + 44                                   # 174
    k.t(rx, iy + 10, "线圈负载", CREAM_HI, 4.5, "l", bold=True)   # y=36
    for i, (nm, val) in enumerate(SAMPLE["coils"]):
        y0 = iy + 16 + i * 5                       # 42 / 47 / 52 / 57
        k.r(rx, y0 + 1, 3, 3, E_CY)
        k.r(rx, y0 + 1, 3, 1, E_CY_HI)
        k.t(rx + 5, y0, nm, CREAM_HI, 4, "l", mono=True)
        k.t(ix + iw - 1, y0, "%d%%" % val, E_CY, 4, "r", mono=True)
    k.r(rx, iy + 37, 24, 1, G.GRAPHITE["d"])       # 分隔线 y=63
    k.t(rx, iy + 39, "场强", G.GRAPHITE["l"], 4.5, "l")
    k.t(rx, iy + 44, SAMPLE["field"], E_CY, 6, "l", bold=True, mono=True)
    k.t(rx, iy + 51, "氩压 " + SAMPLE["ar_p"], CREAM_HI, 4.5, "l")
    k.t(rx, iy + 56.5, "MPa", G.GRAPHITE["l"], 4, "l", mono=True)
    return (ix, iy, iw, ih)


def draw_status_and_ports(k):
    """状态行（运行中 · 绿 LED）+ 右侧 7 个端口 LED 短牌。"""
    # 状态 LED
    k.r(7, 96, 5, 5, INK)
    k.r(8, 97, 3, 3, SCR["G"])
    k.r(8, 97, 3, 1, LASER["G"])
    k.t(16, STATUS_Y, M["status"], INK, 6, "l", bold=True)
    # 端口指示（右对齐到 uw-7）
    sz, y, h, gap = 4.5, PORTS_Y, PORTS_H, PORTS_GAP
    ws = [int(math.ceil(7.5 + G.tw(lbl, sz))) for lbl, _d, _h, _r in PORTS]
    x = (UW - 7) - (sum(ws) + gap * (len(PORTS) - 1))
    for (lbl, dot, dot_hi, _role), w in zip(PORTS, ws):
        k.r(x, y, w, h, INK)
        k.r(x + 1, y + 1, w - 2, h - 2, SCR["T"])
        k.r(x + 2, y + 2, 3, 3, dot)
        k.r(x + 2, y + 2, 3, 1, dot_hi if dot_hi != dot else CREAM_HI)
        k.t(x + 6, y + 1, lbl, CREAM_HI, sz, "l")
        x += w + gap
    return ws


def build_kit():
    k = G.Kit(UW, PANEL_H)
    # 面板搪瓷底板（3px 切角）+ 左侧 2px 动力强调条
    G.plate(k, 0, 0, UW, PANEL_H, FIN_P["k"], FIN_P["e"], FIN_P["h"], FIN_P["d"], cut=3)
    k.r(3, BODY_Y, 2, PANEL_H - 30, POWER_HYBRID)
    draw_header(k)
    draw_slots(k)
    draw_tanks(k)
    draw_recipe_line(k)
    draw_bars(k)
    draw_signature_window(k)
    draw_status_and_ports(k)
    G.draw_chips(k, M, D, UW)            # 停机 chips（CHIPS_Y=106）
    G.draw_buttons(k, M, D, UW)          # 底部静态按钮（BTN_Y=116, h=13）
    return k


# ═══════════════════════════════════════════════════════════════════════════
# 区划（UI 局部坐标；供 canvas["regions"] 与自检、汇总页解剖图使用）
# ═══════════════════════════════════════════════════════════════════════════
REGIONS = [
    {"n": 1, "x": 5, "y": 4, "w": UW - 10, "h": 17,
     "label": "标题铭牌：W1 黄铜编号 + 超固态物质聚合场 + Super-Solid Aggregation Field + 9×9×9 · 终局奇观"},
    {"n": 2, "x": BADGE[0], "y": BADGE[1], "w": BADGE[2], "h": BADGE[3],
     "label": "混合动力徽标 hybrid（紫 #8a6fc8）+ 左侧 2px 动力强调条"},
    {"n": 3, "x": 7, "y": 23, "w": 36, "h": 43,
     "label": "输入槽 4（2×2 · 只读）：烧结坯×2（槽 0/1），槽 2/3 空"},
    {"n": 4, "x": 47, "y": 23, "w": 36, "h": 43,
     "label": "输出槽 4（2×2 · 只读）：人工基岩×2（槽 0/1），槽 2/3 空"},
    {"n": 5, "x": 88, "y": 23, "w": 36, "h": 42,
     "label": "双罐：液态下界合金 2500 / 4000 mB（铜色）+ 氩气 3200 / 4000 mB（浅蓝），各 1000 mB/批"},
    {"n": 6, "x": 7, "y": 66, "w": 116, "h": 7,
     "label": "配方行：烧结坯×2 + 液态下界合金 1000 mB + 氩气 1000 mB → 人工基岩×2"},
    {"n": 7, "x": 7, "y": 73, "w": 114, "h": 20,
     "label": "读数条：FE 168,000 / 240,000 FE · 400 FE/t（70%）· 应力 128 / 128 SU · 进度 412 / 600 刻 · 69%"},
    {"n": 8, "x": WIN_RECT[0], "y": WIN_RECT[1], "w": WIN_RECT[2], "h": WIN_RECT[3],
     "label": "签名仪表窗：超高压压力表 0–1500 MPa 弧表 + 刻度 + 指针 1 180 MPa + 超压区 1300–1500（HOT）；高温 pill 1 180°C；四角线圈负载 NW/NE/SW/SE、场强 8.6 T、氩压 0.42 MPa"},
    {"n": 9, "x": 7, "y": 95, "w": UW - 14, "h": 8,
     "label": "状态行（运行中 · 超固相聚合）+ 端口指示 7 个：ITEM_IN / ITEM_OUT / FLUID_IN / GAS / FE / STRESS / CONTROLLER"},
    {"n": 10, "x": 7, "y": 106, "w": UW - 14, "h": 7,
     "label": "停机 chips ×8：缺电 / 缺应力 / 缺热 / 缺料（示例高亮）/ 缺液 / 缺气 / 输出满 / 结构未成型"},
    {"n": 11, "x": 7, "y": 116, "w": UW - 14, "h": 13,
     "label": "底部静态按钮：运行（绿 LED）/ 暂停 / 配方 1/1 / 自动 / 复位"},
]

INFO = [
    {"label": "画布与区划",
     "text": "uw=208；画布 392×256 = 四周 PAD 8 + JEI 左 24 / 右 132 占位 + 机器 UI 208×134（左上角 (38,8)）+ 10px 缝 + 原版玩家物品栏 176×96（y=152）；机器 UI + 缝 + 物品栏 = 240。左列自上而下：槽位井 / 双罐 / 配方行 / 三条读数条；右列为 74×70 签名仪表窗；下方状态行 + 端口指示、停机 chips、底部静态按钮。"},
    {"label": "标题铭牌与动力徽标",
     "text": "黄铜编号牌「W1」+ 中文名「超固态物质聚合场」8.5px 粗体 + 英文副标「Super-Solid Aggregation Field」4.5px mono + 右侧「9×9×9 · 终局奇观」小标；右上 hybrid 徽标（紫 #8a6fc8 · FE+应力）与面板左侧 2px 动力强调条。"},
    {"label": "输入槽 4 · 只读",
     "text": "2×2 槽位井（x=7..43, y=30..66）：烧结坯×2 占槽 0/1（标「烧」），槽 2/3 空；与 GasMachineBlockEntity 现有 4 进物品槽口径一致。"},
    {"label": "输出槽 4 · 只读",
     "text": "2×2 槽位井（x=47..83）：人工基岩×2 占槽 0/1（标「基」），槽 2/3 空（同 4 出物品槽口径）。"},
    {"label": "双罐",
     "text": "液态下界合金罐（铜色液位，示例 2500 / 4000 mB = 62.5%，接 FLUID_IN 口 (8,0,2) 上方 lq 缓冲罐）与氩气罐（浅蓝气位，示例 3200 / 4000 mB = 80%，接 GAS 口 (4,0,0) 上方 lq 缓冲罐）；每批各耗 1000 mB。"},
    {"label": "读数条与配方行",
     "text": "配方行：烧结坯×2 + 下界液1000 + 氩1000 → 人工基岩×2。三条 G.slim_bar：FE 168,000 / 240,000 FE · 400 FE/t（70%，冷蓝 #4a86c8）、应力 128 / 128 SU（100%，铜）、进度 412 / 600 刻 · 69%（绿；单批 600 刻 = 30 s）。"},
    {"label": "签名仪表窗",
     "text": "74×70 黄铜包边 glass 窗（G.window）：超高压压力表 0–1500 MPa（270° 像素弧表轨 + 11 级刻度 + 超压区 1300–1500 HOT 橙 + 内圈压力弧），示例 1 180 MPa（78.7%）电光青 #3fe0e6 指针与读数；右上高温 pill「高温 1 180°C」（C_HOT #e8853f/#eea055）；右列四角超导线圈负载 NW 92% / NE 91% / SW 94% / SE 90%、场强 8.6 T、氩压 0.42 MPa；底部量程注记。"},
    {"label": "状态行 + 端口指示",
     "text": "绿 LED + 「运行中 · 超固相聚合」；右侧 7 个端口 LED 短牌（右对齐到 uw-7）：IN=ITEM_IN、OUT=ITEM_OUT、液入=FLUID_IN、气=GAS、FE、应力=STRESS、中控=CONTROLLER（对应 design.md 端口表 IN (0,0,8)/OUT (8,0,8)/K (4,0,8)/FLUID_IN (8,0,2)/GAS (4,0,0)/FE (0,0,0)/STRESS (8,0,0)）。"},
    {"label": "停机 chips + 底部按钮",
     "text": "8 个停机 chips：缺电 / 缺应力 / 缺热 / 缺料（示例高亮，红牌 ALARM）/ 缺液 / 缺气 / 输出满 / 结构未成型；底部静态按钮：运行（绿 LED，当前态）/ 暂停 / 配方 1/1 / 自动 / 复位。"},
    {"label": "动画 + 状态补丁（8 fps · ANIM_R2）",
     "text": "anim：fps=8、frames=24（周期 3 s），仅超高压压力表电光青指针 ← 实时压力，围绕示例 1 180 MPa（78.7%）正弦摆动 ±4°（约 ±22 MPa / ±1.9%），两块覆盖区 [186, 64, 19, 6] + [198, 62, 7, 2]（避开「MPa」字）每帧先以窗底 GRAPHITE['e'] 完整覆盖再重绘表轨/内圈弧端/刻度/指针/轴心；state_ops.running = 绿 LED +「运行中 · 超固相聚合」+ 8 个停机 chips 全暗牌（清掉静态示例红牌；运行按钮 LED 静态已绿）；state_ops.stopped = 琥珀 LED +「暂停 · 缺料」+「缺料」chip 红牌 + 按钮行 paused（运行 LED 熄 / 暂停琥珀 LED）。运行中 = running 补丁 + 帧循环；已停机 = 仅 stopped 补丁、指针冻结第 0 帧。"},
]

LEGEND = [
    "电光青 #3fe0e6 / #a6ecea / #1e8fa6 — 本机点缀（ROUND6 焦点 ① t/u/v）：压力表指针、高压读数、线圈负载指示、压力内圈弧（仅小面积）",
    "高温 C_HOT #b24a26 / #cf6230 / #e8853f / #eea055 — 高温 pill「高温 1 180°C」、压力表超压区 1300–1500 MPa",
    "FE 冷蓝 #4a86c8 — FE 读数条与 FE 端口 LED（POWER['fe']，G.GBLUE['l'] 高光）",
    "应力铜 #cf8353 / #e6a87a — 应力读数条与应力端口 LED（PAL copper）",
    "液态下界合金罐 #a75f38 / #cf8353 — 熔融金属铜色液位（PAL copper m/l）",
    "氩气罐 #417a98 / #a8d2e2 — 浅蓝气位（PAL gblue m/l）",
    "混合动力紫 #8a6fc8 — hybrid 徽标 + 面板左侧 2px 动力强调条（POWER['hybrid']）",
    "橄榄饰面 olive #4c5149 / #5a6056 / #7e8375 / #898e7e / #979b8a / #a6aa96 / #b2b6a1 — 面板搪瓷底（PAL['olive'] e/d/m/k/l/h/H）",
    "玻璃窗 SCR #0d1013 / #1c2630 / #4e9a5a / #d9a441 — G.window 窗井与屏幕字；黄铜 #d6a75c / #ecc883 包边与编号牌",
    "物品栏原版色 #c6c6c6 / #8b8b8b / #404040 — G.build_inventory() 固定 176×96 原版外观（只读、不参与动画）",
    "端口 LED：IN 绿 / OUT 黄铜 / 液入 铜 / 气 浅蓝 / FE 冷蓝 / 应力 铜亮 / 中控 米白",
]

NOTES = [
    "静态设计稿：全部读数、进度、指针、LED 为示例值（FE 168,000/240,000 · 400 FE/t、应力 128/128 SU、进度 412/600 刻、压力 1 180/1500 MPa、线圈负载 92/91/94/90%、场强 8.6 T、氩压 0.42 MPa、炉温 1 180 °C、罐 2500/3200 mB）；实机由 Menu 数据槽实时读取（FE 缓冲 / 应力 SU / 进度 / 罐量 / 氩压 / 线圈负载 / 压力 / 炉温 / 结构成型 / 停机原因位）。",
    "配方核对（基岩合金加码包后）：烧结坯×2 + 液态下界合金 1000 mB + 氩气 1000 mB → 人工基岩×2；600 刻（30 s）/ 240,000 FE（400 FE/t）/ 128 SU / 高温。",
    "动力 hybrid：FE 与应力双路（任一不足即停）；端口按 design.md：IN (0,0,8) S、OUT (8,0,8) S、K (4,0,8) S、FLUID_IN (8,0,2) E、GAS (4,0,0) N、FE (0,0,0) W、STRESS (8,0,0) E。",
    "槽位口径：按 GasMachineBlockEntity 现存 4 进 / 4 出物品槽（只读展示；示例输入占 3 格、输出占 2 格）；本机 roles 无 FLUID_OUT，故只画 1 液罐（液态下界合金）+ 1 气罐（氩气），不画多余出液罐。",
    "chips 示例高亮「缺料」仅示意亮牌样式（与参考 23 台一致：运行态也可保留一个示例亮牌）；停机原因口径：缺电 / 缺应力 / 缺热 / 缺料 / 缺液 / 缺气 / 输出满 / 结构未成型。",
    "纯像素显示列表：ops 仅 r / t / p（G.Kit 生成；弧表、刻度、指针、斜线全部用 G.px_arc / px_line / disc 像素原语，输出都是 r 矩形）；0 渐变 / 0 模糊 / 0 噪点 / 0 外链 / 0 贴图。",
    "宽度与画布：uw=208（≤208 封顶）；画布 w=392=184+uw；h=256 = 四周 PAD 8×2 + 240（机器 UI 134 + 缝 10 + 物品栏 176×96 = 240；G.build_canvas 标准输出）。",
    "动画（ANIM.md）：panel.json['anim'] 预计算 24 帧 @ 8 fps（周期 3 s），只动超高压压力表指针（← 实时压力，示例 1 180 MPa ± 1.9% / ±4° 正弦）；其余面板全部静止；静态 canvas.ops 未改动（sha256 校验）。",
    "状态补丁（ANIM_R2）：anim['state_ops'] 含 running / stopped 两套整画布补丁（画在 canvas.ops 之后、frames_ops 之前）：running = 绿 LED +「运行中 · 超固相聚合」+ 停机 chips 全部暗牌（无红高亮）+ 运行按钮 LED 绿（静态已亮，保留）；stopped = 琥珀 LED +「暂停 · 缺料」+「缺料」chip 亮红 ALARM + 按钮行按 paused 重绘（运行 LED 熄、暂停按钮琥珀 LED）；两套补丁各自先以面板底 #898e7e 完整覆盖补丁区再重绘，不碰槽位/读数/仪表窗/物品栏；停机只画 stopped、不叠加帧（指针冻结在第 0 帧）。融合页默认运行态并循环播放。",
]


# ═══════════════════════════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════════════════════════
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
EXT_MARKS = ("http://", "https://", "www.", "url(", "data:", "<script", "<img", "src=", ".png", ".jpg")


def _is_hex(c):
    return isinstance(c, str) and bool(HEX_RE.match(c))


def op_bbox(o):
    """op 的逻辑包围盒 (x0,y0,x1,y1)（文本用 G.tw 估宽）。"""
    t = o[0]
    if t == "r":
        _, x, y, w, h, _c = o
        return (x, y, x + w, y + h)
    if t == "t":
        _, x, y, s, _c, size, flags, align = o
        w = G.tw(s, size, mono=bool(flags & 2))
        if align == 2:
            return (x - w, y, x, y + size)
        if align == 1:
            return (x - w / 2.0, y, x + w / 2.0, y + size)
        return (x, y, x + w, y + size)
    if t == "p":
        _, _c, a = o
        xs = a[0::2]; ys = a[1::2]
        return (min(xs), min(ys), max(xs), max(ys))
    if t == "a":
        _, cx, cy, r, _a0, _a1, _c, thick = o
        return (cx - r - thick, cy - r - thick, cx + r + thick, cy + r + thick)
    raise AssertionError("非法 op 类型：%r" % (t,))


def validate_ops(ops, w, h, name, eps=0.75):
    """ops 类型 / 颜色 / 边界校验；返回 (r/t/p/a 计数, 最右 x1, 最下 y1)。"""
    cnt = {"r": 0, "t": 0, "p": 0, "a": 0}
    maxx = maxy = 0.0
    texts = []
    for i, o in enumerate(ops):
        assert isinstance(o, list) and o, (name, i, "op 非列表")
        t = o[0]
        assert t in cnt, (name, i, "ops 类型非法", t)
        cnt[t] += 1
        if t == "r":
            assert len(o) == 6, (name, i, "r 长度")
            assert all(isinstance(v, int) for v in o[1:5]), (name, i, "r 坐标需 int", o)
            assert o[3] > 0 and o[4] > 0, (name, i, "r 宽高须 > 0", o)
            assert _is_hex(o[5]), (name, i, "r 颜色", o[5])
        elif t == "t":
            assert len(o) == 8, (name, i, "t 长度")
            assert isinstance(o[3], str) and o[3], (name, i, "t 文本")
            assert _is_hex(o[4]), (name, i, "t 颜色", o[4])
            assert isinstance(o[5], (int, float)) and 2 <= o[5] <= 16, (name, i, "t 字号", o[5])
            assert o[6] in (0, 1, 2, 3), (name, i, "t flags", o[6])
            assert o[7] in (0, 1, 2), (name, i, "t align", o[7])
            assert "\n" not in o[3] and len(o[3]) <= 48, (name, i, "t 文本过长/多行", o[3])
            texts.append(o[3])
        elif t == "p":
            assert len(o) == 3 and _is_hex(o[1]), (name, i, "p 结构/颜色")
            assert isinstance(o[2], list) and len(o[2]) >= 6 and len(o[2]) % 2 == 0, (name, i, "p 顶点")
            assert all(isinstance(v, int) for v in o[2]), (name, i, "p 坐标需 int")
        elif t == "a":
            assert len(o) == 8, (name, i, "a 长度")
            assert _is_hex(o[6]), (name, i, "a 颜色")
        x0, y0, x1, y1 = op_bbox(o)
        assert x0 >= -eps and y0 >= -eps and x1 <= w + eps and y1 <= h + eps, (
            name, i, "ops 越界", t, (round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)), (w, h), o)
        maxx = max(maxx, x1); maxy = max(maxy, y1)
    return cnt, maxx, maxy, texts


def rects_overlap(a, b):
    return not (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])


def self_check(ui_ops, canvas, texts_local, texts_all):
    checks = []

    def chk(cond, msg):
        assert cond, "自检失败：" + msg
        checks.append(msg)

    # 1) 标识 / 宽度 / 饰面 / 动力
    chk(ID == "aggregation_field" and NO == 1, "id=aggregation_field · no=1（W1）")
    chk(ZH == "超固态物质聚合场" and EN == "Super-Solid Aggregation Field", "中英文名与口径一致")
    chk(176 <= UW <= 208, "uw=%d ∈ [176, 208]（≤208 封顶）" % UW)
    chk(FIN in G.FINISHES and FIN == "olive", "fin=olive（机床绿灰绿 PAL['olive']）")
    chk(POWER == "hybrid", "power=hybrid（FE + 应力混合）")

    # 2) 配方常量硬校验
    got = {
        "in_items": [(n, c) for n, c, _k, _l in RECIPE["in_items"]],
        "out_items": [(n, c) for n, c, _k, _l in RECIPE["out_items"]],
        "fluid": RECIPE["fluid"], "gas": RECIPE["gas"], "ticks": RECIPE["ticks"],
        "fe_total": RECIPE["fe_total"], "fe_rate": RECIPE["fe_rate"], "su": RECIPE["su"],
        "heat": RECIPE["heat"],
    }
    chk(got == EXPECT_RECIPE, "配方常量与加码后定案一致（烧结坯×2+液1000+气1000→基岩×2；600 刻 / 240,000 FE / 400 FE/t / 128 SU / 300 高温）")

    # 3) 画布 / 区域
    cw, ch = canvas["w"], canvas["h"]
    chk(cw == 184 + UW, "画布 w=%d = 184 + uw(%d)" % (cw, UW))
    chk(ch == 256, "画布 h=%d = 240（ui 134 + 缝 10 + 物品栏 96）+ 四周 PAD 8×2" % ch)
    ui, inv, gap, jei = canvas["ui"], canvas["inv"], canvas["gap"], canvas["jei"]
    chk(ui == {"x": 38, "y": 8, "w": UW, "h": PANEL_H} and ui["h"] == 134, "ui 区 (38, 8, %d, 134) 与口径一致" % UW)
    chk(inv["w"] == 176 and inv["h"] == 96 and inv["y"] == 152 and inv["x"] == 54, "物品栏 176×96 原版、居中 y=152、x=54")
    chk(gap["h"] == 10 and gap["y"] == ui["y"] + PANEL_H, "机器 UI 与物品栏之间留缝 10")
    chk(ui["h"] + gap["h"] + inv["h"] == 240 == G.STACK_H, "ui 134 + 缝 10 + 物品栏 96 = 240")
    chk(ui["x"] + ui["w"] <= cw and ui["y"] + ui["h"] <= ch and inv["y"] + inv["h"] <= ch, "ui / inv 区域不越出画布")
    chk(jei["left"]["w"] == 24 and jei["right"]["w"] == 132, "JEI 左 24 / 右 132 占位")

    # 4) ops 类型 / 颜色 / 边界
    cnt_l, _mx, _my, _ = validate_ops(ui_ops, UW, PANEL_H, "ui-local")
    chk(cnt_l["a"] == 0, "机器 UI 面板 ops 仅 r/t/p（纯像素，无 'a' 矢量弧）：r=%d t=%d p=%d" % (cnt_l["r"], cnt_l["t"], cnt_l["p"]))
    cnt_c, _mx, _my, _ = validate_ops(canvas["ops"], cw, ch, "canvas")
    chk(cnt_c["r"] + cnt_c["t"] + cnt_c["p"] > 1000, "画布 ops 合法且完整：r=%d t=%d p=%d a=%d" % (cnt_c["r"], cnt_c["t"], cnt_c["p"], cnt_c["a"]))

    # 5) 0 外链 / 0 贴图
    blob = json.dumps(canvas, ensure_ascii=False)
    bad = [m for m in EXT_MARKS if m in blob]
    chk(not bad, "0 外链 / 0 贴图 / 0 渐变（ops 只有纯色 r/t/p）")

    # 6) 数量与配方一致
    chk(len(SLOTS_IN_ITEMS) == 2 and N_SLOTS == 4 and max(SLOTS_IN_ITEMS) < N_SLOTS, "输入槽 4 格（只读）· 示例占 2 格：烧结坯×2")
    chk(len(SLOTS_OUT_ITEMS) == 2 and max(SLOTS_OUT_ITEMS) < N_SLOTS, "输出槽 4 格（只读）· 示例占 2 格：人工基岩×2")
    chk(len(SAMPLE["tanks"]) == 2, "罐 2 只：液态下界合金罐 + 氩气罐")
    chk([t["name"] for t in SAMPLE["tanks"]] == ["液态下界合金", "氩气"], "罐名与配方 FLUID_IN / GAS 一致")
    chk(all(t["per_craft"] == RECIPE["fluid"][1] if i == 0 else t["per_craft"] == RECIPE["gas"][1]
            for i, t in enumerate(SAMPLE["tanks"])), "两罐每批耗量 = 1000 mB（液 / 气各 1000 mB）")
    chk(all(t["cur"] <= t["cap"] and 0 <= t["cur"] for t in SAMPLE["tanks"]), "罐量示例值在 0..cap 内")
    chk(len(SAMPLE["coils"]) == 4 and [c[0] for c in SAMPLE["coils"]] == ["NW", "NE", "SW", "SE"], "四角超导线圈副读数 4 个：NW / NE / SW / SE")
    chk(len(CHIPS) == 8 and sum(1 for _t, on in CHIPS if on) == 1 and CHIP_ON == "缺料", "停机 chips ×8，恰 1 个示例高亮（缺料）")
    chk(len(PORTS) == 7 and [p[3] for p in PORTS] == ["ITEM_IN", "ITEM_OUT", "FLUID_IN", "GAS", "FE", "STRESS", "CONTROLLER"], "端口指示 7 个与 roles 一致")
    chk(FOOT[0] == "运行" and len(FOOT) == 5, "底部按钮 5 个（运行 LED / 暂停 / 配方 1/1 / 自动 / 复位）")

    # 7) 关键读数文本全部出现在 ops 中
    need = [ZH, EN, "W1", FE_TEXT, SU_TEXT, PROG_TEXT, HEAT_TEXT, PRESS_TEXT, RANGE_TEXT,
            "超高压压力表", "线圈负载", "场强", SAMPLE["field"], "氩压 " + SAMPLE["ar_p"],
            "下界合金", "氩气", "2500 mB", "3200 mB", RECIPE_LINE,
            "输入 4 · 只读", "输出 4 · 只读", "运行中 · 超固相聚合"] + \
           [c[0] for c in CHIPS] + [p[0] for p in PORTS] + FOOT + \
           [c[0] for c in SAMPLE["coils"]]
    missing = [s for s in need if s not in texts_local]
    chk(not missing, "关键文本 / 读数 / 标签全部落在 UI ops 中（%d 项，缺 %s）" % (len(need), missing))
    chk("168,000 / 240,000 FE · 400 FE/t" in texts_local and FE_TEXT == "168,000 / 240,000 FE · 400 FE/t", "FE 读数：168,000 / 240,000 FE · 400 FE/t（70%）")
    chk(SU_TEXT == "128 / 128 SU", "应力读数：128 / 128 SU")
    chk(PROG_TEXT == "412 / 600 刻 · 69%", "进度读数：412 / 600 刻 · 69%")
    chk("高温 1 180°C" in texts_local, "高温指示 C_HOT：高温 1 180°C")
    chk("1 180 MPa" in texts_local, "压力表读数：1 180 MPa")

    # 8) 文本不出界 / 不互撞（关键排版宽度）
    badge_x = BADGE[0]
    chk(27 + G.tw(ZH, 8.5) <= badge_x - 4, "中文标题宽 %.1f 不撞动力徽标" % G.tw(ZH, 8.5))
    chk(27 + G.tw(EN, 4.5, mono=True) <= badge_x - 4, "英文副标宽 %.1f 不撞动力徽标" % G.tw(EN, 4.5, mono=True))
    tag_w = G.tw(TAG_TEXT, 4.5)
    chk(27 + G.tw(EN, 4.5, mono=True) + 3 <= (badge_x - 4) - tag_w, "9×9×9 小标与英文副标不互撞")
    chk(7 + G.tw(RECIPE_LINE, RECIPE_LINE_SIZE) <= 7 + RECIPE_LINE_MAXW, "配方行宽 %.1f ≤ %d" % (G.tw(RECIPE_LINE, RECIPE_LINE_SIZE), int(RECIPE_LINE_MAXW)))
    chk(G.tw(RECIPE_LINE, RECIPE_LINE_SIZE) <= BARS_W, "配方行不超出左列 114px")
    for lab, right in (("FE", FE_TEXT), ("应力", SU_TEXT), ("进度", PROG_TEXT)):
        lw = G.tw(lab, 5) + 3
        rw = G.tw(right, 5) + 3
        chk(lw + rw + 4 <= BARS_W, "读数条「%s」label/right 不重叠（lw=%.1f rw=%.1f）" % (lab, lw, rw))

    # 签名仪表窗内部排版
    ix, iy, iw, ih = WIN_RECT[0] + 3, WIN_RECT[1] + 3, WIN_RECT[2] - 6, WIN_RECT[3] - 6
    title_end = ix + 1 + G.tw("超高压压力表", 5)
    pw = int(math.ceil(G.tw(HEAT_TEXT, 4.5))) + 4
    pill_x = ix + iw - 1 - pw
    chk(title_end + 2 <= pill_x, "窗标题（止于 %.1f）与高温 pill（起于 %d）不重叠" % (title_end, pill_x))
    cx, cy, r = ix + 21, iy + 33, 17
    rx0 = ix + 44
    chk(cx - r - 1 >= ix and cx + r + 2 <= rx0, "压力表弧表（%d..%d）在窗内且与右列副读数（%d）留缝" % (cx - r, cx + r, rx0))
    pr_w = G.tw(PRESS_TEXT, 7, mono=True)
    chk(cx - pr_w / 2 >= ix and cx + pr_w / 2 <= ix + iw, "压力读数 %.1f 宽在窗内" % pr_w)
    for s, sz, mono in (("线圈负载", 4.5, False), (SAMPLE["field"], 6, True),
                        ("氩压 " + SAMPLE["ar_p"], 4.5, False), ("MPa", 4, True)):
        chk(rx0 + G.tw(s, sz, mono) <= ix + iw, "右列「%s」宽 %.1f 不越窗右缘" % (s, G.tw(s, sz, mono)))
    chk(ix + 1 + G.tw(RANGE_TEXT, 4) <= rx0 - 1, "量程注记宽 %.1f 不撞右列" % G.tw(RANGE_TEXT, 4))
    chk(iy + 57 + 4 <= iy + ih, "右列线圈最后一行（y=57+4）不越窗底")
    chk(iy + 56.5 + 4 <= iy + ih, "右列最后一行（MPa）不越窗底")
    chk(WIN_RECT[1] + 3 + 1 + 8 <= iy + 10, "右列起点（y=%d）在高温 pill 之下（pill 底 y=%d）" % (iy + 10, WIN_RECT[1] + 3 + 1 + 8))

    # 双罐标签 / 读数互不重叠
    tl0 = 96 - G.tw(SAMPLE["tanks"][0]["label"], 4.5) / 2
    tr0 = 96 + G.tw(SAMPLE["tanks"][0]["label"], 4.5) / 2
    tl1 = 116 - G.tw(SAMPLE["tanks"][1]["label"], 4.5) / 2
    tr1 = 116 + G.tw(SAMPLE["tanks"][1]["label"], 4.5) / 2
    chk(tr0 + 2 <= tl1, "双罐标签不重叠（%.1f..%.1f / %.1f..%.1f）" % (tl0, tr0, tl1, tr1))
    rw0 = G.tw("%d mB" % SAMPLE["tanks"][0]["cur"], 4, mono=True)
    rw1 = G.tw("%d mB" % SAMPLE["tanks"][1]["cur"], 4, mono=True)
    chk(96 + rw0 / 2 + 1 <= 116 - rw1 / 2, "双罐 mB 读数不重叠")
    chk(116 + rw1 / 2 <= UW - 7, "双罐读数不超出面板内容区")

    # 状态行 + 端口
    st_end = 9 + 7 + G.tw(M["status"], 6)
    port_total = sum(int(math.ceil(7.5 + G.tw(p[0], 4.5))) for p in PORTS) + PORTS_GAP * (len(PORTS) - 1)
    port_x0 = (UW - 7) - port_total
    chk(st_end + 4 <= port_x0, "状态文字（止于 %.1f）与端口短牌（起于 %d）不重叠" % (st_end, port_x0))
    chk(port_x0 >= 7 and (UW - 7) <= UW - 3, "端口短牌带在面板内容区内")

    # chips / 按钮宽度（与 G.draw_chips / G.draw_buttons 同口径）
    cwsum = sum(G.tw(c["txt"], 5) + 4 for c in M["chips"])
    cgap = 2 if cwsum + 2 * (len(M["chips"]) - 1) <= UW - 14 else 1
    chk(cwsum + cgap * (len(M["chips"]) - 1) <= UW - 14, "chips 总宽 %.1f ≤ %d" % (cwsum + cgap * (len(M["chips"]) - 1), UW - 14))
    active = FOOT[0]
    bw = 0
    for pad, gap2 in ((5, 3), (4, 2), (3, 2)):
        ws = [G.tw(t, 6) + pad * 2 + (6 if t == active else 0) for t in FOOT]
        bw = sum(ws) + gap2 * (len(FOOT) - 1)
        if bw <= UW - 14:
            break
    chk(bw <= UW - 14, "底部按钮总宽 %.1f ≤ %d" % (bw, UW - 14))

    # 9) 区划互不重叠（编号牌 2 嵌在标题铭牌 1 内，属设计嵌套）
    for i in range(len(REGIONS)):
        for j in range(i + 1, len(REGIONS)):
            a, b = REGIONS[i], REGIONS[j]
            if {a["n"], b["n"]} == {1, 2}:
                continue
            ra = (a["x"], a["y"], a["w"], a["h"])
            rb = (b["x"], b["y"], b["w"], b["h"])
            assert not rects_overlap(ra, rb), "区划重叠：%d 与 %d" % (a["n"], b["n"])
    chk(True, "11 个区划互不重叠（编号牌 2 嵌套于标题铭牌 1 除外）")
    for rgn in REGIONS:
        assert rgn["x"] >= 0 and rgn["y"] >= 0 and rgn["x"] + rgn["w"] <= UW and rgn["y"] + rgn["h"] <= PANEL_H, (
            "区划越界", rgn)
    chk(True, "11 个区划均在 208×134 面板内")

    # 10) 关键颜色存在 + 不越色板口径
    colors = set(o[5] for o in ui_ops if o[0] == "r") | set(o[4] for o in ui_ops if o[0] == "t")
    for c in (E_CY, E_CY_DK, HOT["3"], POWER_FE, POWER_HYBRID, FIN_P["k"], FIN_P["e"], SCR["S"]):
        chk(c in colors, "关键色 %s 出现在 UI ops" % c)
    # 电光青只作小面积点缀（粗检：像素面积占比）
    tot_area = sum(o[3] * o[4] for o in ui_ops if o[0] == "r")
    cy_area = sum(o[3] * o[4] for o in ui_ops if o[0] == "r" and o[5] in (E_CY, E_CY_HI, E_CY_DK))
    chk(0 < cy_area / max(1, tot_area) < 0.05, "电光青点缀面积占比 %.2f%%（< 5%%，小面积）" % (100.0 * cy_area / max(1, tot_area)))

    # 11) 画布整体元素出现（物品栏 / JEI 占位不被动坏）
    chk(canvas["inv"]["w"] == 176 and "物品栏" in texts_all, "物品栏面板（G.build_inventory，176×96 原版外观）已合入画布")
    chk("JEI" in texts_all, "JEI 左右占位已合入画布")
    chk(not any("W2" == s or "W3" == s for s in texts_all), "无其他机器内容混入")
    return checks


# ═══════════════════════════════════════════════════════════════════════════
# 动画（ANIM.md · 预计算帧）：仅超高压压力表指针围绕示例 1 180 MPa 正弦摆动
# ═══════════════════════════════════════════════════════════════════════════
def gauge_scene_ops(angle_deg):
    """UI 局部坐标（208×134）的一整只压力表场景（与静态 draw_gauge 同一函数，
    因此静态像素逐条一致）。帧叠加时过滤到动画覆盖区后重绘。"""
    k = G.Kit(UW, PANEL_H)
    draw_gauge(k, GAUGE_CX, GAUGE_CY, GAUGE_R, angle_deg)
    return k.ops


def anim_angles():
    """24 帧正弦指针角度：437.4° ± 4.0°（第 0 帧 = 静态基线；第 23→0 帧与其它步长一致，无缝循环）。"""
    return [GAUGE_ANGLE_BASE + ANIM_AMP_DEG * math.sin(2.0 * math.pi * i / ANIM_FRAMES)
            for i in range(ANIM_FRAMES)]


def _op_intersects(o, rect):
    x0, y0, x1, y1 = op_bbox(o)
    rx, ry, rw, rh = rect
    return not (x1 <= rx or rx + rw <= x0 or y1 <= ry or ry + rh <= y0)


def _rect_pixels(ops, clip=None):
    """把 r ops 的像素集合展开（用于无残影 / 区域外不变自检）。"""
    out = set()
    for o in ops:
        if o[0] != "r":
            continue
        x, y, w, h = o[1], o[2], o[3], o[4]
        if clip is not None:
            cx0, cy0, cx1, cy1 = clip[0], clip[1], clip[0] + clip[2], clip[1] + clip[3]
            xa, ya = max(x, cx0), max(y, cy0)
            xb, yb = min(x + w, cx1), min(y + h, cy1)
        else:
            xa, ya, xb, yb = x, y, x + w, y + h
        for yy in range(ya, yb):
            for xx in range(xa, xb):
                out.add((xx, yy))
    return out


def anim_tip(angle_deg):
    """指针尖端像素（画布坐标：UI 局部 + (38, 8)）。"""
    a = math.radians(angle_deg)
    nx = int(round(GAUGE_CX + (GAUGE_R - 4) * math.sin(a))) + 38
    ny = int(round(GAUGE_CY - (GAUGE_R - 4) * math.cos(a))) + 8
    return (nx, ny)


# ── 状态补丁（ANIM_R2）：运行态 / 停机态 ──────────────────────────────────
def status_row_ops(state):
    """状态行（LED + 状态文字）UI 局部 ops；running 与静态逐条一致。"""
    k = G.Kit(UW, PANEL_H)
    if state == "running":
        led, led_hi, txt = SCR["G"], LASER["G"], RUN_STATUS
    else:
        led, led_hi, txt = SCR["A"], HOT["4"], STOP_STATUS
    k.r(7, 96, 5, 5, INK)
    k.r(8, 97, 3, 3, led)
    k.r(8, 97, 3, 1, led_hi)
    k.t(16, STATUS_Y, txt, INK, 6, "l", bold=True)
    return k.ops


def chips_ops(chip_on):
    """chips 行 UI 局部 ops。chip_on=None → 全部暗牌；chip_on="缺料" → 该 chip 红牌（= 静态）。"""
    chips = [{"txt": t, "on": (t == chip_on) if chip_on else False} for t, _on in CHIPS]
    k = G.Kit(UW, PANEL_H)
    G.draw_chips(k, dict(M, chips=chips), D, UW)
    return k.ops


def footer_ops(state):
    """底部按钮行 UI 局部 ops（与 G.draw_buttons 同口径：running → 运行键绿 LED；paused → 暂停键琥珀 LED、运行键 LED 熄）。"""
    k = G.Kit(UW, PANEL_H)
    G.draw_buttons(k, dict(M, state=state), D, UW)
    return k.ops


def build_state_ops(canvas):
    """state_ops：画在静态 canvas.ops 之后、frames_ops 之前；两套补丁各自先以面板底填充色
    完整覆盖对应 patch 区域，再重绘该区内容（无残影、不碰槽位/读数/仪表窗/物品栏）。"""
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]       # (38, 8)

    def cover(local_rect):
        return ["r", local_rect[0] + ux, local_rect[1] + uy, local_rect[2], local_rect[3], PATCH_FILL]

    running = (
        [cover(STATUS_PATCH_LOCAL)] + G.shift_ops(status_row_ops("running"), ux, uy)
        + [cover(CHIPS_PATCH_LOCAL)] + G.shift_ops(chips_ops(None), ux, uy)
        # 运行按钮 LED：静态（G.draw_buttons running）已是绿 LED，保留不重绘
    )
    stopped = (
        [cover(STATUS_PATCH_LOCAL)] + G.shift_ops(status_row_ops("stopped"), ux, uy)
        + [cover(CHIPS_PATCH_LOCAL)] + G.shift_ops(chips_ops(CHIP_ON), ux, uy)
        + [cover(BUTTONS_PATCH_LOCAL)] + G.shift_ops(footer_ops("paused"), ux, uy)
    )
    return {"running": running, "stopped": stopped}


def build_anim(canvas):
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]       # (38, 8)
    regs = [[r[0] + ux, r[1] + uy, r[2], r[3]] for r in ANIM_REGIONS_LOCAL]
    rects = [tuple(rg) for rg in regs]
    covers = [["r", rg[0], rg[1], rg[2], rg[3], ANIM_COVER_COLOR] for rg in regs]
    frames_ops = []
    for ang in anim_angles():
        scene_c = G.shift_ops(gauge_scene_ops(ang), ux, uy)
        kept = [o for o in scene_c if any(_op_intersects(o, rc) for rc in rects)]
        frames_ops.append([list(cv) for cv in covers] + kept)
    return {
        "fps": ANIM_FPS,
        "frames": ANIM_FRAMES,
        "summary": "运行中（默认）：先叠加 state_ops.running（绿 LED +「运行中 · 超固相聚合」+ 停机 chips 全部暗牌；运行按钮 LED 绿），再循环播放 24 帧——超高压压力表电光青指针 ← 实时压力，围绕示例 1 180 MPa（78.7%）按正弦小幅摆动 ±4°（约 ±22 MPa / ±1.9%，周期 3 s，8 fps 整数像素；尖端 3 个整像素位置跳变 1~2 px）；已停机：只叠加 state_ops.stopped（琥珀 LED +「暂停 · 缺料」+「缺料」chip 亮红 ALARM + 运行按钮 LED 熄 / 暂停按钮琥珀 LED），不叠加任何动画帧（指针冻结在第 0 帧 = 静态基线）。轴心、刻度、表轨、超压区、内圈压力弧与全部读数文字静止。",
        "binding": [
            "压力表指针 ← 实时压力读数（示例 1 180 MPa ± 1.9% ≈ ±22 MPa；角度 437.4° ± 4.0° 正弦，周期 24 帧 = 3 s，8 fps 整数像素；运行中才摆动，停机冻结第 0 帧）",
            "状态行 LED / 状态文字 / 停机 chips / 运行按钮 LED ← 机器运行态与停机原因位（state_ops.running / state_ops.stopped；缺料=烧结坯等输入不足）",
            "动画覆盖区 [186, 64, 19, 6] + [198, 62, 7, 2]（画布坐标，指针/轴心扫掠区）：每帧先用窗底 GRAPHITE['e'] 完整覆盖，再重绘区内的表轨/内圈压力弧/刻度/指针/轴心；「MPa」字 bbox 在两区之外，不被覆盖也不重绘（无文字重影）",
        ],
        "static": [
            "轴心、11 级刻度、外圈表轨与超压区（1300–1500 MPa）静止（同场景重绘，像素与静态一致）",
            "标题「超高压压力表」、高温 pill「高温 1 180°C」、弧内「MPa」字静止（在动画区外，不重绘）",
            "压力读数「1 180 MPa」、量程注记、内圈压力弧（0 → 78.7%）静止（数字读数文字保持静止）",
            "四角线圈负载 NW/NE/SW/SE、场强 8.6 T、氩压 0.42 MPa 静止",
            "槽位井、双罐、配方行、FE/应力/进度读数条、端口 LED、物品栏、JEI 占位全部静止",
            "无纯氛围动画：本机仅保留压力表指针（← 实时压力）1 项机构运动",
        ],
        "regions": regs,
        "frames_ops": frames_ops,
        "state_ops": build_state_ops(canvas),
    }


def self_check_anim(anim, canvas, checks, ui_ops_static=None):
    def chk(cond, msg):
        assert cond, "动画自检失败：" + msg
        checks.append("[动画] " + msg)

    cw, ch = canvas["w"], canvas["h"]
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]
    regions = anim["regions"]
    regs_local = ANIM_REGIONS_LOCAL
    chk(regions == [[r[0] + ux, r[1] + uy, r[2], r[3]] for r in regs_local],
        "动画 regions = %s（画布坐标，= UI 局部 %s + (38,8)）" % (regions, [list(r) for r in regs_local]))
    chk(len(regions) == 2 and all(0 <= r[0] and 0 <= r[1] and r[0] + r[2] <= cw and r[1] + r[3] <= ch for r in regions)
        and not rects_overlap(regions[0], regions[1]), "2 块动画 region 均在画布 392×256 内且互不重叠")
    wc = (WIN_RECT[0] + 3 + ux, WIN_RECT[1] + 3 + uy, WIN_RECT[2] - 6, WIN_RECT[3] - 6)
    chk(all(r[0] >= wc[0] and r[1] >= wc[1] and r[0] + r[2] <= wc[0] + wc[2] and r[1] + r[3] <= wc[1] + wc[3] for r in regions),
        "两块 region 均在签名仪表窗玻璃区（画布 %d,%d,%d,%d）内，窗底为纯色 GRAPHITE['e']" % wc)
    chk(anim["fps"] == 8 and anim["frames"] == 24 and len(anim["frames_ops"]) == 24,
        "fps=8 · frames=24 · len(frames_ops)=24（周期 24/8 = 3.0 s）")
    chk(anim["summary"] and anim["binding"] and anim["static"], "summary / binding / static 文案已填写")
    rects = [tuple(r) for r in regions]
    R_px = set()
    for r in regions:
        for y in range(r[1], r[1] + r[3]):
            for x in range(r[0], r[0] + r[2]):
                R_px.add((x, y))

    static_colors = set(o[5] for o in canvas["ops"] if o[0] == "r") | set(o[4] for o in canvas["ops"] if o[0] == "t")
    counts = []
    for i, fr in enumerate(anim["frames_ops"]):
        assert isinstance(fr, list) and fr, ("帧为空", i)
        for k, rg in enumerate(rects):
            cv = fr[k]
            ok = (cv[0] == "r" and cv[1] <= rg[0] and cv[2] <= rg[1]
                  and cv[1] + cv[3] >= rg[0] + rg[2] and cv[2] + cv[4] >= rg[1] + rg[3]
                  and cv[5] == ANIM_COVER_COLOR)
            assert ok, ("每帧前两块覆盖 op 未完整覆盖对应 region", i, k, cv)
        validate_ops(fr, cw, ch, "anim-frame-%d" % i)
        counts.append(len(fr))
        assert len(fr) <= 600, ("单帧 ops 超过 600", i, len(fr))
        for o in fr:
            col = o[5] if o[0] == "r" else (o[4] if o[0] == "t" else o[1])
            assert col in static_colors, ("动画帧用了面板外色值", i, col)
    chk(True, "24 帧全部合法：每帧前 2 条 op 为完整覆盖两块 region 的不透明矩形 %s，越界 0、类型仅 r、色值全取自静态面板；每帧 %d~%d 条 ops（≤600，共 %d 条）"
        % (ANIM_COVER_COLOR, min(counts), max(counts), sum(counts)))

    # 像素级：每帧叠加 = 静态底图仅在 regions 内替换为帧场景（无残影、区域外 0 改动、不重绘「MPa」字）
    def px_map(ops):
        out = {}
        for o in ops:
            if o[0] == "r":
                for yy in range(o[2], o[2] + o[4]):
                    for xx in range(o[1], o[1] + o[3]):
                        out[(xx, yy)] = o[5]
        return out

    base_map = px_map(G.shift_ops(gauge_scene_ops(GAUGE_ANGLE_BASE), ux, uy))
    angles = anim_angles()
    changed = []
    for i, ang in enumerate(angles):
        scene = G.shift_ops(gauge_scene_ops(ang), ux, uy)
        kept = [o for o in scene if any(_op_intersects(o, rc) for rc in rects)]
        assert anim["frames_ops"][i][2:] == kept, ("帧叠加 ops 与过滤后的压力表场景不一致", i)
        assert not any(o[0] == "t" for o in kept), ("帧叠加不得重绘文字（「MPa」字应在 region 外）", i)
        scene_map = px_map(scene)
        kept_map = px_map(kept)
        # 1) 帧场景与静态场景的差异只在 regions 内（不泄漏到区外）
        for p in set(base_map) | set(scene_map):
            if base_map.get(p) != scene_map.get(p):
                assert p in R_px, ("帧改动泄漏到 regions 外", i, p)
        # 2) kept op 落在 regions 外的像素必须与静态同色（无双绘伪影；文字不在 kept）
        for p, c in kept_map.items():
            if p not in R_px:
                assert base_map.get(p) == c, ("kept op 在 regions 外覆盖了不同颜色的静态像素", i, p, c, base_map.get(p))
        # 3) 叠加结果（覆盖区重涂窗底 + kept）在 regions 内 == 帧场景（背景取窗底），无残影
        for p in R_px:
            got = kept_map.get(p, ANIM_COVER_COLOR)
            want = scene_map.get(p, ANIM_COVER_COLOR)
            assert got == want, ("叠加后 regions 内结果 != 帧场景（残影/空洞）", i, p, got, want)
        changed.append(sum(1 for p in R_px if kept_map.get(p, ANIM_COVER_COLOR) != base_map.get(p, ANIM_COVER_COLOR)))
    vis = sum(1 for c in changed if c > 0)
    chk(changed[0] == 0 and changed[12] == 0 and 12 <= vis <= 18,
        "像素级无残影：叠加结果 == 静态底图在 regions 内替换为帧场景；区域外 0 像素变化、区外 kept op 与静态同色；未重绘任何文字；%d/24 帧发生可见变化（第 0/12 帧 = 静态基线，改动像素 %d~%d px）"
        % (vis, min(changed), max(changed)))

    # 无缝循环：角度步长与指针尖端像素步长（含 23→0 回绕）连续
    steps = [abs(angles[(i + 1) % ANIM_FRAMES] - angles[i]) for i in range(ANIM_FRAMES)]
    wrap = steps[-1]
    chk(max(steps) <= 1.2 and wrap <= max(steps[:-1]) + 1e-9,
        "无缝循环：角度步长 %.3f°~%.3f°（回绕 23→0 步长 %.3f° ≤ 其它最大步长 %.3f°）"
        % (min(steps), max(steps), wrap, max(steps[:-1])))
    tips = [anim_tip(a) for a in angles]
    tip_steps = [max(abs(tips[i][0] - tips[(i + 1) % ANIM_FRAMES][0]), abs(tips[i][1] - tips[(i + 1) % ANIM_FRAMES][1]))
                 for i in range(ANIM_FRAMES)]
    chk(max(tip_steps) <= 1, "指针尖端像素步长 ≤ 1px（含回绕）；3 个尖端位置 %s" % sorted(set(tips)))
    chk(len(set(tips)) == 3 and tips[0] == anim_tip(GAUGE_ANGLE_BASE), "指针围绕示例 1 180 MPa 摆动 ±%.1f°（%d 个离散尖端位置）" % (ANIM_AMP_DEG, len(set(tips))))

    # 静态 canvas.ops 未改动（第一版 sha256）
    blob = json.dumps(canvas["ops"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    h = hashlib.sha256(blob).hexdigest()
    chk(h == STATIC_OPS_SHA256, "静态 canvas.ops 与第一版逐字节一致（%d ops · sha256 %s…）" % (len(canvas["ops"]), h[:16]))

    # 状态补丁 state_ops（ANIM_R2）
    self_check_state(anim["state_ops"], ui_ops_static, canvas, anim, checks)
    return checks


def _find_slice(seq, sub):
    n, m = len(seq), len(sub)
    if m == 0 or m > n:
        return -1
    first = sub[0]
    for i in range(n - m + 1):
        if seq[i] == first and seq[i:i + m] == sub:
            return i
    return -1


def self_check_state(state_ops, ui_ops, canvas, anim, checks):
    """ANIM_R2 自检：state_ops.running / stopped 两套状态补丁。"""
    def chk(cond, msg):
        assert cond, "状态补丁自检失败：" + msg
        checks.append("[状态] " + msg)

    cw, ch = canvas["w"], canvas["h"]
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]
    chk(isinstance(state_ops, dict) and sorted(state_ops.keys()) == ["running", "stopped"]
        and state_ops["running"] and state_ops["stopped"], "state_ops 两键齐全且非空（running / stopped）")

    def crect(local):
        return (local[0] + ux, local[1] + uy, local[2], local[3])

    def cover_op(local):
        r = crect(local)
        return ["r", r[0], r[1], r[2], r[3], PATCH_FILL]

    SP, CP, BP = crect(STATUS_PATCH_LOCAL), crect(CHIPS_PATCH_LOCAL), crect(BUTTONS_PATCH_LOCAL)

    def rects_overlap2(a, b):
        return not (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])

    chk(not rects_overlap2(SP, CP) and not rects_overlap2(SP, BP) and not rects_overlap2(CP, BP),
        "三块补丁区互不重叠：状态行 %s / chips %s / 按钮 %s（画布坐标）" % (list(SP), list(CP), list(BP)))
    chk(all(not any(rects_overlap2(rg, p) for p in (SP, CP, BP)) for rg in anim["regions"]),
        "补丁区与动画 regions %s 互不重叠（state_ops 与 frames_ops 不打架）" % (anim["regions"],))
    ui_rect = (canvas["ui"]["x"], canvas["ui"]["y"], canvas["ui"]["w"], canvas["ui"]["h"])
    for nm, p in (("状态行", SP), ("chips", CP), ("按钮", BP)):
        assert p[0] >= ui_rect[0] + 7 and p[1] >= ui_rect[1] + 23 and p[0] + p[2] <= ui_rect[0] + ui_rect[2] - 3 and p[1] + p[3] <= ui_rect[1] + ui_rect[3] - 3, ("补丁区越出面板内容区", nm, p)
    chk(True, "三块补丁区均在面板内容区内（不碰槽位/双罐/读数条/仪表窗/物品栏）")

    static_colors = set(o[5] for o in canvas["ops"] if o[0] == "r") | set(o[4] for o in canvas["ops"] if o[0] == "t")
    patch_rects = {"running": [(SP, cover_op(STATUS_PATCH_LOCAL)), (CP, cover_op(CHIPS_PATCH_LOCAL))],
                   "stopped": [(SP, cover_op(STATUS_PATCH_LOCAL)), (CP, cover_op(CHIPS_PATCH_LOCAL)),
                               (BP, cover_op(BUTTONS_PATCH_LOCAL))]}
    for st in ("running", "stopped"):
        ops = state_ops[st]
        validate_ops(ops, cw, ch, "state_ops-%s" % st)
        for o in ops:
            col = o[5] if o[0] == "r" else (o[4] if o[0] == "t" else o[1])
            assert col in static_colors, ("state_ops 用了面板外色值", st, col)
            x0, y0, x1, y1 = op_bbox(o)
            assert any(x0 >= p[0] - 0.75 and y0 >= p[1] - 0.75 and x1 <= p[0] + p[2] + 0.75 and y1 <= p[1] + p[3] + 0.75
                       for p, _cv in patch_rects[st]), ("state_ops 内容超出其补丁区", st, o)
        for p, cv in patch_rects[st]:
            assert cv in ops, ("缺补丁覆盖矩形", st, cv)
    chk(True, "两套补丁 ops 合法/界内/色值全取自静态面板；每块补丁区均以 1 条不透明覆盖矩形（%s 面板底）开头且内容不越出各自补丁区" % PATCH_FILL)

    # 静态切片一致性（running 补丁的状态行 / 停机 chips 补丁与静态同源同像素）
    st_run, st_stop = status_row_ops("running"), status_row_ops("stopped")
    ch_off, ch_on = chips_ops(None), chips_ops(CHIP_ON)
    ft_run, ft_paused = footer_ops("running"), footer_ops("paused")
    chk(_find_slice(ui_ops, st_run) >= 0 and _find_slice(ui_ops, ch_on) >= 0 and _find_slice(ui_ops, ft_run) >= 0
        and _find_slice(ui_ops, ch_off) < 0 and _find_slice(ui_ops, ft_paused) < 0,
        "静态状态行 = status_row_ops(running)、静态 chips = chips_ops(缺料 on)、静态按钮行 = footer_ops(running) 逐条切片一致；全暗牌 chips 与 paused 按钮行仅出现在补丁中")
    chk(not any(o[0] == "r" and o[5] == G.ALARM for o in ch_off),
        "running 停机 chips 全部暗牌：0 个 ALARM 红牌 / 0 个 HOT['2'] 高光")
    chk(any(o[0] == "r" and o[5] == G.ALARM for o in ch_on) and sum(1 for o in ch_on if o[0] == "r" and o[5] == G.ALARM) == 1,
        "stopped chips：仅「缺料」1 个红牌（ALARM #b24a26），其余暗牌（与静态 chips 逐条一致）")

    # running 补丁结构：覆盖状态行（绿 LED + 运行中文案）+ 覆盖 chips（全暗）
    run_ops, stop_ops = state_ops["running"], state_ops["stopped"]
    run_s = G.shift_ops(st_run, ux, uy)
    run_c = G.shift_ops(ch_off, ux, uy)
    chk(run_ops[0] == cover_op(STATUS_PATCH_LOCAL) and run_ops[1:1 + len(run_s)] == run_s
        and run_ops[1 + len(run_s)] == cover_op(CHIPS_PATCH_LOCAL) and run_ops[2 + len(run_s):] == run_c,
        "running 补丁 = [覆盖状态行 + 绿 LED +「%s」] + [覆盖 chips + 8 个暗牌]（运行按钮 LED 静态已是绿，保留）" % RUN_STATUS)
    chk(not any((o[5] if o[0] == "r" else o[4] if o[0] == "t" else o[1]) in (G.ALARM, HOT["2"]) for o in run_ops),
        "running 补丁整体 0 个红色高亮 chip（无 ALARM / HOT['2']）")
    chk(["r", 12, 121, 3, 3, SCR["G"]] in ui_ops and ["r", 12, 121, 3, 1, LASER["G"]] in ui_ops,
        "运行按钮 LED 在静态中已为绿（(12,121,3,3) SCR['G'] + LASER['G'] 高光），running 保留")
    chk(any(o[0] == "t" and o[3] == RUN_STATUS for o in run_ops) and any(o[0] == "t" and o[3] == "运行中 · 超固相聚合" for o in run_ops),
        "running 状态文字「运行中 · 超固相聚合」已重绘")

    # stopped 补丁结构：琥珀 LED +「暂停 · 缺料」+ 缺料红牌 + 按钮行 paused（运行 LED 熄 / 暂停琥珀 LED）
    stop_s = G.shift_ops(st_stop, ux, uy)
    stop_c = G.shift_ops(ch_on, ux, uy)
    stop_f = G.shift_ops(ft_paused, ux, uy)
    chk(stop_ops[0] == cover_op(STATUS_PATCH_LOCAL) and stop_ops[1:1 + len(stop_s)] == stop_s
        and stop_ops[1 + len(stop_s)] == cover_op(CHIPS_PATCH_LOCAL) and stop_ops[2 + len(stop_s):2 + len(stop_s) + len(stop_c)] == stop_c
        and stop_ops[2 + len(stop_s) + len(stop_c)] == cover_op(BUTTONS_PATCH_LOCAL)
        and stop_ops[3 + len(stop_s) + len(stop_c):] == stop_f,
        "stopped 补丁 = [覆盖状态行 + 琥珀 LED +「%s」] + [覆盖 chips +「缺料」红牌] + [覆盖按钮行 + paused 按钮（运行 LED 熄 / 暂停琥珀 LED）]" % STOP_STATUS)
    chk(any(o == ["r", 8, 97, 3, 3, SCR["A"]] for o in st_stop) and any(o == ["r", 8, 97, 3, 1, HOT["4"]] for o in st_stop)
        and any(o[0] == "t" and o[3] == STOP_STATUS for o in stop_ops)
        and not any(o[0] == "r" and o[5] in (SCR["G"], LASER["G"]) for o in stop_ops),
        "stopped 状态行：琥珀 LED（SCR['A'] + HOT['4']）+「%s」，整包无绿色 LED" % STOP_STATUS)
    chk(any(o[0] == "r" and o[5] == SCR["A"] for o in ft_paused) and any(o[0] == "r" and o[5] == HOT["4"] for o in ft_paused)
        and not any(o[0] == "r" and o[5] in (SCR["G"], LASER["G"]) for o in ft_paused)
        and ft_paused != ft_run,
        "stopped 按钮行按 paused 重排（G.draw_buttons）：运行按钮 LED 熄灭（0 个绿色 LED），暂停按钮亮琥珀 LED（SCR['A']/HOT['4']）")
    chk(st_run != st_stop and ch_off != ch_on and ft_run != ft_paused,
        "running / stopped 两套补丁确有差异（状态 LED+文案、chips 高亮、按钮 LED 布局）")

    # 文本不越界 / 不撞端口短牌
    port_total = sum(int(math.ceil(7.5 + G.tw(p[0], 4.5))) for p in PORTS) + PORTS_GAP * (len(PORTS) - 1)
    port_x0 = (UW - 7) - port_total
    for txt in (RUN_STATUS, STOP_STATUS):
        tw_ = G.tw(txt, 6)
        chk(16 + tw_ <= SP[0] + SP[2] - ux and 16 + tw_ + 4 <= port_x0,
            "状态文字「%s」宽 %.1f：止于 x=%.1f ≤ 补丁右缘 %d 且距端口短牌（x=%d）留 ≥4px"
            % (txt, tw_, 16 + tw_, STATUS_PATCH_LOCAL[0] + STATUS_PATCH_LOCAL[2], port_x0))
    chk(7 + sum(G.tw(c["txt"], 5) + 4 for c in dict(M, chips=[{"txt": t, "on": False} for t, _o in CHIPS])["chips"]) + 2 * 7
        <= CHIPS_PATCH_LOCAL[0] + CHIPS_PATCH_LOCAL[2] - 1,
        "全部暗牌 chips 总宽 151 ≤ chips 补丁区宽 152")

    # 像素级（矩形像素层）：两套补丁覆盖完整无空洞、补丁区外 0 改动、运行/停机结果正确
    static_px = {}
    for o in canvas["ops"]:
        if o[0] == "r":
            for yy in range(o[2], o[2] + o[4]):
                for xx in range(o[1], o[1] + o[3]):
                    static_px[(xx, yy)] = o[5]

    def apply_patch(base, ops, regions):
        res = dict(base)
        for o in ops:
            if o[0] != "r":
                continue
            ox, oy, ow, oh, col = o[1], o[2], o[3], o[4], o[5]
            for rg in regions:
                if ox == rg[0] and oy == rg[1] and ow == rg[2] and oh == rg[3] and col == PATCH_FILL:
                    for yy in range(rg[1], rg[1] + rg[3]):
                        for xx in range(rg[0], rg[0] + rg[2]):
                            res.pop((xx, yy), None)
            for yy in range(oy, oy + oh):
                for xx in range(ox, ox + ow):
                    res[(xx, yy)] = col
        return res

    def rset(rg):
        return set((x, y) for x in range(rg[0], rg[0] + rg[2]) for y in range(rg[1], rg[1] + rg[3]))

    R_SP, R_CP, R_BP = rset(SP), rset(CP), rset(BP)
    run_res = apply_patch(static_px, run_ops, [SP, CP])
    # 补丁区外 0 改动（无新增/修改像素）
    for p in set(static_px) | set(run_res):
        if p in R_SP or p in R_CP:
            continue
        assert run_res.get(p) == static_px.get(p), ("running 补丁改动了补丁区外像素", p)
    # running：状态行区矩形像素与静态一致；chips 区完整覆盖且 0 红牌
    assert all(run_res.get(p) == static_px.get(p) for p in R_SP), "running 状态行像素与静态不一致"
    assert not any(run_res.get(p) == G.ALARM for p in R_CP), "running chips 区仍有 ALARM 红牌"
    assert all(p in run_res for p in R_CP), "running chips 区有未覆盖空洞"
    # stopped：区外 0 改动；chips 区与静态一致；状态行/按钮区无绿色 LED、有琥珀 LED
    stop_res = apply_patch(static_px, stop_ops, [SP, CP, BP])
    for p in set(static_px) | set(stop_res):
        if p in R_SP or p in R_CP or p in R_BP:
            continue
        assert stop_res.get(p) == static_px.get(p), ("stopped 补丁改动了补丁区外像素", p)
    assert all(p in stop_res for p in (R_SP | R_CP | R_BP)), "stopped 有未覆盖空洞/残影"
    assert all(stop_res.get(p) == static_px.get(p) for p in R_CP), "stopped chips 像素与静态不一致"
    assert any(stop_res.get(p) == G.ALARM for p in R_CP), "stopped chips 区缺 ALARM 红牌"
    assert not any(stop_res.get(p) in (SCR["G"], LASER["G"]) for p in (R_SP | R_BP)), "stopped 状态行/按钮区仍有绿色 LED"
    assert any(stop_res.get(p) == SCR["A"] for p in R_SP) and any(stop_res.get(p) == SCR["A"] for p in R_BP), "stopped 缺琥珀 LED（状态行/暂停按钮）"
    chk(True, "像素级：两套补丁覆盖完整无空洞、补丁区外 0 改动；running 状态行与静态一致、chips 区 0 红牌；stopped chips 与静态一致、状态行/按钮区无绿色、状态行与暂停按钮亮琥珀 LED")

    # 确定性
    assert build_state_ops(canvas) == state_ops, "state_ops 不确定"
    chk(True, "state_ops 确定性：重复构建逐条一致（running %d ops / stopped %d ops）" % (len(run_ops), len(stop_ops)))
    return checks


# ═══════════════════════════════════════════════════════════════════════════
# 生成
# ═══════════════════════════════════════════════════════════════════════════
def build_panel():
    # 确定性：连续生成两次，ops 必须完全一致
    k1 = build_kit()
    k2 = build_kit()
    assert k1.ops == k2.ops, "生成器不确定：两次 ops 不一致"
    canvas = G.build_canvas(k1, UW, [dict(r) for r in REGIONS])
    texts_local = [o[3] for o in k1.ops if o[0] == "t"]
    texts_all = [o[3] for o in canvas["ops"] if o[0] == "t"]
    checks = self_check(k1.ops, canvas, texts_local, texts_all)
    anim = build_anim(canvas)
    anim2 = build_anim(canvas)
    assert json.dumps(anim, ensure_ascii=False, sort_keys=True) == json.dumps(anim2, ensure_ascii=False, sort_keys=True), \
        "动画帧不确定：两次生成不一致"
    self_check_anim(anim, canvas, checks, k1.ops)
    panel = {
        "id": ID,
        "no": NO,
        "zh": ZH,
        "en": EN,
        "uw": UW,
        "fin": FIN,
        "power": POWER,
        "canvas": canvas,
        "info": [dict(x) for x in INFO],
        "legend": list(LEGEND),
        "notes": list(NOTES),
        "anim": anim,
    }
    return panel, checks


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    panel, checks = build_panel()
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(panel, f, ensure_ascii=False, indent=1)
        f.write("\n")
    size = os.path.getsize(OUT_PATH)
    assert size <= 450 * 1024, "panel.json 超过 450 KB 建议上限：%d" % size
    cv = panel["canvas"]
    ops = cv["ops"]
    an = panel["anim"]
    fc = [len(f) for f in an["frames_ops"]]
    print("OK aggregation_field「%s」 uw=%d fin=%s power=%s · 画布 %d×%d · ops=%d（r=%d t=%d p=%d）" % (
        ZH, panel["uw"], FIN, POWER, cv["w"], cv["h"], len(ops),
        sum(1 for o in ops if o[0] == "r"), sum(1 for o in ops if o[0] == "t"),
        sum(1 for o in ops if o[0] == "p")))
    print("  动画: fps=%d · frames=%d（周期 %.1f s）· 指针 ±%.1f°（示例 1 180 MPa）· region=%s · 每帧 ops %d~%d（共 %d）"
          % (an["fps"], an["frames"], an["frames"] / float(an["fps"]), ANIM_AMP_DEG,
             an["regions"][0], min(fc), max(fc), sum(fc)))
    so = an["state_ops"]
    print("  状态补丁: state_ops.running=%d ops / state_ops.stopped=%d ops · 覆盖 状态行[45,102,66,9] + chips[45,113,152,9]%s"
          % (len(so["running"]), len(so["stopped"]),
             " + 按钮行[45,124,194,13]" if len(so["stopped"]) > len(so["running"]) else ""))
    print("  动画 regions: %s" % an["regions"])
    print("  输出: %s (%.1f KB)" % (os.path.relpath(OUT_PATH, ROOT), size / 1024.0))
    print("  自检: %d 项全部通过" % len(checks))
    for c in checks:
        print("    [OK] %s" % c)


if __name__ == "__main__":
    main()
