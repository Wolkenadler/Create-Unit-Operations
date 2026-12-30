#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_ports_preview.py —— 第四代「开宗立派」· 机器端口方块预览（B · 1970s 搪瓷 · 立体多元素版）。

口径（第二轮返工，2026-12-25）：
  · 每个端口 = 完整 16³ 躯干方块 + 真实凹凸的多元素几何（elements 盒体），不是单块平面贴图。
  · 贴图仍是 6 面手绘 16×16（+ 应力口的轴/联轴环贴图），元素面用 UV 子矩形 1:1 映射，不拉伸。
  · 正面（模型 north）：
      machine_fe_port       凸出钢框 + 内凹蓝面板 + 4 凸起铜端子（黄铜螺母）+ 凸起琥珀闪电徽章
      machine_stress_port   凸出钢框 + 铜轴承座（5..11，z=-1.5）+ 4×4 钢轴（z -5.0..+0.5，伸 5px）
                            + 6.2×6.2 黄铜联轴环（z -2.0..-1.4）+ 键条 + 4×4 端面倒角
      item_input_port       凸出黄铜面板框 + 内凹炭黑喉口 + 上沿凸起唇线 + 向下凸起箭头（▼ 进）
      item_output_port      同上；下沿凸起唇线 + 向上凸起箭头（▲ 出）
      machine_fluid_port    凸起铜法兰 + 两层深度蓝色液窗（外框 z=-0.3 / 内玻璃 z=-0.05）+ 小黄铜堵头
      machine_gas_port      凸起黄铜法兰 + 凸起绿色阀体 + 立体黄铜手柄横跨 + 中央轮毂帽
      furnace_power_port    铸铁壳 + 同款 FE 正面（竖炉底座变体）
      furnace_stress_port   铸铁壳 + 同款应力正面 + 钢轴（竖炉底座变体）
  · 侧面/顶/背/底：真实凸起条（散热百叶 / 铸造肋 / 黄铜压边带 / 检修盖 / 铭牌 / 进风百叶 / 螺栓），非正面凸出 ≤0.8px。
  · 所有凸起件嵌入躯干 0.1–0.2px，避免与躯干表面共面（z-fighting）；脚本内带共面重叠检查。

只写预览目录（幂等）：
  预览/第四代-端口-20261225/index.html
  预览/第四代-端口-20261225/_tex/<id>_<key>.png         （6 面 + 应力口轴/联轴环/示意轴 + 流体备选正面）
  预览/第四代-端口-20261225/_views/*.png
  预览/第四代-端口-20261225/_models/<id>.json           （MC block model JSON，供以后实装直接抄）
  预览/第四代-端口-20261225/_texpool/                    （本次重渲染用的 v4/v4c 贴图；只读复用机器预览的 _texpool）

跑法：python 工具/gen_v4_ports_preview.py
"""
import base64
import io
import json
import math
import os
import shutil
import sys

sys.dont_write_bytecode = True   # 只写预览目录：不往 工具/__pycache__ 落 .pyc

from PIL import Image
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_parts_v2 as PV2          # noqa: E402
import gen_v4_machines_preview as M    # noqa: E402
import audit_machines_visual as A      # noqa: E402
import machine_render as R             # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-端口-20261225")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")
MODELDIR = os.path.join(OUT, "_models")
LOCALPOOL = os.path.join(OUT, "_texpool")
EXIST_POOL = os.path.join(ROOT, "预览", "第四代-机器-20261224", "_texpool")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
EPS = 1e-6


# ── 调色板（B · 1970s 搪瓷；复用 PV2 的 CREAM/OLIVE/STEEL/SDARK/CAST/BRASS/COPPER/…）──
def P(e, d, m, l, h):
    return {"e": e, "d": d, "m": m, "l": l, "h": h}


# 蓝面板（FE）：搪瓷电蓝，亮部 ≤ 238
EBLUE = P("#14263a", "#274d72", "#3b76a8", "#64a8d4", "#a6d6ec")
# 铜蓝（流体）：铜法兰上的蓝色液窗
FLUIDB = P("#17303f", "#27566f", "#3f84a3", "#74bed7", "#b0dfec")
# 黄绿（气体）：绿色阀体
GASG = P("#1f3320", "#33603a", "#4f9050", "#7fc06e", "#b4e2a0")
# 示意用外部 Create 轴（暖铜 / 铁色）
EXT = P("#2b1f16", "#4a3524", "#6e5036", "#9a7250", "#c79a6c")
HOLE_D = "#101113"
HOLE_E = "#070809"
THROAT = "#1c1a17"
THROAT_L = "#2b251c"


# ═══════════════════════════════════════════════════════════════════════════
# 16×16 手绘贴图（6 面 + 轴 / 联轴环 / 示意轴）
# ═══════════════════════════════════════════════════════════════════════════
def _paint(g, cells, c):
    for (x, y) in cells:
        g[y][x] = c


def _bolts(g, pts=((2, 2), (13, 2), (2, 13), (13, 13)), c=None):
    for (x, y) in pts:
        g[y][x] = c or PV2.BRASS["l"]


def std_side():
    """标准钢壳侧面：三道横向散热百叶 + 黄铜压边（几何上对应凸起条）。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    for y0 in (3, 6, 9):
        PV2.hline(g, y0, 4, 11, PV2.SDARK["d"])
        PV2.hline(g, y0 + 1, 4, 11, PV2.SDARK["m"])
    PV2.hline(g, 12, 1, 14, PV2.BRASS["m"])
    g[12][1] = g[12][2] = PV2.BRASS["l"]
    g[12][13] = g[12][14] = PV2.BRASS["d"]
    return g


def std_top():
    """标准钢壳顶面：检修盖内框 + 黄铜提手线 + 四角螺栓。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 4, 4, 11, PV2.STEEL["d"])
    PV2.vline(g, 4, 4, 11, PV2.STEEL["d"])
    PV2.hline(g, 11, 4, 11, PV2.STEEL["l"])
    PV2.vline(g, 11, 4, 11, PV2.STEEL["l"])
    PV2.hline(g, 7, 6, 9, PV2.BRASS["m"])
    PV2.hline(g, 8, 6, 9, PV2.BRASS["d"])
    g[7][6] = PV2.BRASS["l"]
    _bolts(g)
    return g


def std_back():
    """标准钢壳背面：进风百叶 + 黄铜铭牌 + 烧橙警示点 + 四角螺栓。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    for y0 in (3, 6):
        PV2.hline(g, y0, 4, 11, PV2.SDARK["d"])
        PV2.hline(g, y0 + 1, 4, 11, PV2.SDARK["m"])
    PV2.hline(g, 10, 4, 9, PV2.BRASS["l"])
    PV2.hline(g, 11, 4, 9, PV2.BRASS["m"])
    g[12][4] = PV2.BRASS["d"]; g[12][5] = PV2.BRASS["d"]; g[12][6] = PV2.BRASS["d"]
    g[11][12] = "#c4602a"
    g[12][12] = "#96481e"
    _bolts(g)
    return g


def cast_side():
    """竖炉底座铸铁壳侧面：两道竖向铸造肋 + 黄铜压边。"""
    g = PV2.grid(PV2.CAST["m"]); PV2.bevel(g, PV2.CAST)
    for x in (5, 10):
        PV2.vline(g, x, 3, 9, PV2.CAST["d"])
        PV2.vline(g, x + 1, 3, 9, PV2.CAST["l"])
    PV2.hline(g, 11, 1, 14, PV2.BRASS["m"])
    PV2.hline(g, 12, 1, 14, PV2.BRASS["d"])
    g[11][1] = g[11][2] = PV2.BRASS["l"]
    g[12][13] = g[12][14] = PV2.BRASS["d"]
    return g


def cast_top():
    """竖炉底座铸铁壳顶面：方检修盖 + 四角螺栓。"""
    g = PV2.grid(PV2.CAST["m"]); PV2.bevel(g, PV2.CAST)
    PV2.hline(g, 4, 4, 11, PV2.CAST["d"])
    PV2.vline(g, 4, 4, 11, PV2.CAST["d"])
    PV2.hline(g, 11, 4, 11, PV2.CAST["l"])
    PV2.vline(g, 11, 4, 11, PV2.CAST["l"])
    _bolts(g)
    return g


def cast_back():
    """竖炉底座铸铁壳背面：两道铸造百叶 + 黄铜铭牌。"""
    g = PV2.grid(PV2.CAST["m"]); PV2.bevel(g, PV2.CAST)
    for y0 in (4, 7):
        PV2.hline(g, y0, 4, 11, PV2.CAST["d"])
        PV2.hline(g, y0 + 1, 4, 11, PV2.CAST["l"])
    PV2.hline(g, 10, 4, 8, PV2.BRASS["m"])
    PV2.hline(g, 11, 4, 8, PV2.BRASS["d"])
    return g


def bottom_plate():
    return PV2.dark_plate()


def front_frame(panel, housing=None):
    """正面 16×16：钢/铸铁外框 2px + 彩色面板 2..14（含四角黄铜螺栓像素）。"""
    hp = housing or PV2.STEEL
    g = PV2.grid(hp["m"]); PV2.bevel(g, hp)
    PV2.rect(g, 2, 2, 13, 13, panel["e"])
    PV2.rect(g, 3, 3, 12, 12, panel["m"])
    PV2.hline(g, 3, 3, 12, panel["l"]); PV2.vline(g, 3, 3, 12, panel["l"])
    PV2.hline(g, 12, 3, 12, panel["d"]); PV2.vline(g, 12, 3, 12, panel["d"])
    _bolts(g, c=PV2.BRASS["l"])
    return g


# ── 1. FE 电力口：蓝面板 + 齐平端子 + 琥珀闪电 ──────────────────────────────
def face_fe_front(housing=None):
    g = front_frame(EBLUE, housing)
    # 四颗端子（2×2 铜端子，左上亮 / 右下暗）
    for (x, y) in ((4, 4), (10, 4), (4, 10), (10, 10)):
        g[y][x] = PV2.COPPER["l"]; g[y][x + 1] = PV2.COPPER["m"]
        g[y + 1][x] = PV2.COPPER["m"]; g[y + 1][x + 1] = PV2.COPPER["d"]
    # 中央 4×6 琥珀闪电（x=6..9, y=5..10）
    bolt = [
        [(8, 5), (9, 5)],
        [(7, 6), (8, 6)],
        [(6, 7), (7, 7), (8, 7), (9, 7)],
        [(8, 8), (9, 8)],
        [(7, 9), (8, 9)],
        [(6, 10), (7, 10)],
    ]
    for row in bolt:
        _paint(g, row, PV2.GAMB["l"])
    _paint(g, [(8, 5), (7, 6), (6, 7), (8, 8), (7, 9), (6, 10)], PV2.GAMB["h"])
    return g


# ── 2. 应力口：铜色 4×4 轴孔（轴由几何体伸出）────────────────────────────────
def face_stress_front(housing=None):
    g = front_frame(PV2.COPPER, housing)
    # 铜色方形轴唇（5..10 一圈，上左亮 / 下右暗）
    PV2.rect(g, 5, 5, 10, 10, PV2.COPPER["l"])
    PV2.hline(g, 5, 5, 10, PV2.COPPER["h"]); PV2.vline(g, 5, 5, 10, PV2.COPPER["h"])
    PV2.hline(g, 10, 5, 10, PV2.COPPER["d"]); PV2.vline(g, 10, 5, 10, PV2.COPPER["d"])
    # 4×4 深轴孔（6..9）+ 2×2 最深处
    PV2.rect(g, 6, 6, 9, 9, HOLE_D)
    PV2.rect(g, 7, 7, 8, 8, HOLE_E)
    PV2.hline(g, 9, 7, 9, "#1d1d20")
    PV2.vline(g, 9, 7, 9, "#1d1d20")
    return g


# ── 3/4. 物品进出：黄铜 + 喉口 + 方向箭头 ──────────────────────────────────
def _item_arrow_cells(kind):
    """返回 (lip_y, arrow_rows, hi_cells)：arrow_rows = [(grid_row, [cols...]), ...]。"""
    if kind == "in":
        rows = [
            (5, [7, 8]),
            (6, [7, 8]),
            (7, [4, 5, 6, 7, 8, 9, 10, 11]),
            (8, [6, 7, 8, 9]),
            (9, [7, 8]),
        ]
        hi = [(7, 5), (7, 6), (4, 7), (5, 7), (6, 8), (7, 9)]
        return 4, rows, hi
    rows = [
        (6, [7, 8]),
        (7, [6, 7, 8, 9]),
        (8, [4, 5, 6, 7, 8, 9, 10, 11]),
        (9, [7, 8]),
        (10, [7, 8]),
    ]
    hi = [(7, 6), (6, 7), (4, 8), (5, 8), (7, 9), (7, 10)]
    return 11, rows, hi


def face_item_front(kind):
    """kind = 'in'（向下箭头，进）/ 'out'（向上箭头，出）。"""
    g = front_frame(PV2.BRASS)
    # 喉口凹槽（4..11），内圈略亮
    PV2.rect(g, 4, 4, 11, 11, THROAT)
    PV2.rect(g, 5, 5, 10, 10, THROAT_L)
    lip_y, rows, hi = _item_arrow_cells(kind)
    # 唇线（黄铜亮线，提示口沿）
    PV2.hline(g, lip_y, 4, 11, PV2.BRASS["h"])
    for (gy, cols) in rows:
        for gx in cols:
            g[gy][gx] = PV2.BRASS["h"]
    _paint(g, hi, PV2.CREAM["l"])
    return g


# ── 5. 流体口：铜蓝（铜法兰 + 蓝色液窗 + 小黄铜堵头）────────────────────────
def _fluid_window(g, plain=False):
    PV2.rect(g, 5, 5, 10, 10, FLUIDB["m"])
    if plain:
        _paint(g, [(5, 5), (6, 5), (5, 6)], FLUIDB["l"])
        _paint(g, [(10, 10), (9, 10), (10, 9)], FLUIDB["d"])
        return
    for y in range(5, 11):
        for x in range(5, 11):
            d = x + y
            if d <= 12:
                g[y][x] = FLUIDB["l"]
            elif d >= 18:
                g[y][x] = FLUIDB["d"]
    _paint(g, [(5, 5), (6, 5), (5, 6)], FLUIDB["h"])
    _paint(g, [(8, 8), (9, 9)], FLUIDB["h"])
    _paint(g, [(9, 8), (10, 9)], FLUIDB["l"])
    _paint(g, [(10, 10), (9, 10), (10, 9)], FLUIDB["d"])


def face_fluid_front(variant=None):
    """variant = None（现行方块：中性液窗）/ 'in'（备选：向下箭头）/ 'out'（备选：向上箭头）。"""
    g = front_frame(PV2.COPPER)
    # 铜法兰（4..11 一圈，上左亮 / 下右暗）
    PV2.rect(g, 4, 4, 11, 11, PV2.COPPER["l"])
    PV2.hline(g, 4, 4, 11, PV2.COPPER["h"]); PV2.vline(g, 4, 4, 11, PV2.COPPER["h"])
    PV2.hline(g, 11, 4, 11, PV2.COPPER["d"]); PV2.vline(g, 11, 4, 11, PV2.COPPER["d"])
    _fluid_window(g, plain=(variant is not None))
    # 小黄铜堵头（网格 cols 6..8, rows 12..13 → 世界 x 6..9, y 2..4）
    g[12][6] = PV2.BRASS["l"]; g[12][7] = PV2.BRASS["h"]; g[12][8] = PV2.BRASS["m"]
    g[13][6] = PV2.BRASS["m"]; g[13][7] = PV2.BRASS["e"]; g[13][8] = PV2.BRASS["d"]
    if variant == "in":
        arrow = [(7, 5), (8, 5), (7, 6), (8, 6),
                 (5, 7), (6, 7), (7, 7), (8, 7), (9, 7), (10, 7),
                 (6, 8), (7, 8), (8, 8), (9, 8), (7, 9), (8, 9)]
        _paint(g, arrow, PV2.CREAM["l"])
        _paint(g, [(7, 5), (7, 6), (5, 7), (6, 7), (6, 8), (7, 9)], "#e9ddb4")
    elif variant == "out":
        arrow = [(7, 6), (8, 6), (6, 7), (7, 7), (8, 7), (9, 7),
                 (5, 8), (6, 8), (7, 8), (8, 8), (9, 8), (10, 8),
                 (7, 9), (8, 9), (7, 10), (8, 10)]
        _paint(g, arrow, PV2.CREAM["l"])
        _paint(g, [(7, 6), (6, 7), (7, 7), (5, 8), (6, 8), (7, 9), (7, 10)], "#e9ddb4")
    return g


# ── 6. 气体口：黄绿（黄铜法兰 + 绿色阀体 + 黄铜手柄）────────────────────────
def face_gas_front(housing=None):
    g = front_frame(PV2.BRASS, housing)
    # 绿色阀体（八边形 4..11，切四角）
    PV2.rect(g, 4, 4, 11, 11, GASG["m"])
    for (x, y) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        g[y][x] = PV2.BRASS["d"]
    PV2.hline(g, 4, 5, 10, GASG["h"]); PV2.vline(g, 4, 5, 10, GASG["l"])
    PV2.hline(g, 11, 5, 10, GASG["e"]); PV2.vline(g, 11, 5, 10, GASG["e"])
    _paint(g, [(5, 5), (6, 5), (5, 6)], GASG["l"])
    _paint(g, [(10, 10), (9, 10), (10, 9)], GASG["e"])
    # 黄铜阀门扳手（横跨绿阀体的水平手柄，两端伸出 1px）+ 中心轮毂
    PV2.hline(g, 7, 3, 12, PV2.BRASS["h"])
    PV2.hline(g, 8, 3, 12, PV2.BRASS["d"])
    g[7][3] = PV2.BRASS["l"]; g[8][3] = PV2.BRASS["m"]
    g[7][12] = PV2.BRASS["m"]; g[8][12] = PV2.BRASS["e"]
    g[7][7] = PV2.BRASS["h"]; g[7][8] = PV2.BRASS["h"]
    g[8][7] = PV2.COPPER["d"]; g[8][8] = PV2.BRASS["e"]
    return g


# ── 轴 / 联轴环 / 示意轴 贴图 ───────────────────────────────────────────────
def tex_shaft_side():
    """4×4 钢轴侧面 / 顶底面：纵向高光棱线（行 6..9 = 侧面剖面；列 6..9 = 顶底剖面）+ 键槽刻痕。"""
    g = PV2.grid(PV2.STEEL["m"])
    # 侧面剖面（行 6..9：l / h / m / d）
    for x in range(16):
        g[6][x] = PV2.STEEL["l"]
        g[7][x] = PV2.STEEL["h"]
        g[8][x] = PV2.STEEL["m"]
        g[9][x] = PV2.STEEL["d"]
    for x in (10, 11):                       # 键槽刻痕（深色 2px）
        g[7][x] = PV2.STEEL["d"]; g[8][x] = PV2.STEEL["e"]
    # 顶 / 底面剖面（列 6..9：l / h / m / d）
    for y in range(16):
        g[y][6] = PV2.STEEL["l"]
        g[y][7] = PV2.STEEL["h"]
        g[y][8] = PV2.STEEL["m"]
        g[y][9] = PV2.STEEL["d"]
    for y in (5, 6):                         # 顶面刻痕（靠轴端）
        g[y][7] = PV2.STEEL["d"]; g[y][8] = PV2.STEEL["e"]
    for y in (10, 11):                       # 底面刻痕（靠轴端）
        g[y][7] = PV2.STEEL["d"]; g[y][8] = PV2.STEEL["e"]
    return g


def tex_shaft_end():
    """4×4 轴端面，画在网格 (6..10, 6..10)：倒角 + 中心凹点。"""
    g = PV2.grid(PV2.STEEL["d"])
    # 4×4 倒角（上左亮 / 下右暗）
    g[6][6] = PV2.STEEL["h"]; g[6][7] = PV2.STEEL["h"]; g[6][8] = PV2.STEEL["m"]; g[6][9] = PV2.STEEL["d"]
    g[7][6] = PV2.STEEL["h"]; g[7][7] = PV2.STEEL["d"]; g[7][8] = PV2.STEEL["m"]; g[7][9] = PV2.STEEL["d"]
    g[8][6] = PV2.STEEL["m"]; g[8][7] = PV2.STEEL["m"]; g[8][8] = PV2.STEEL["e"]; g[8][9] = PV2.STEEL["d"]
    g[9][6] = PV2.STEEL["d"]; g[9][7] = PV2.STEEL["d"]; g[9][8] = PV2.STEEL["d"]; g[9][9] = PV2.STEEL["e"]
    # 中心 2×2 凹点（比周围深）
    g[7][7] = PV2.STEEL["e"]
    g[8][8] = "#161718"
    return g


def tex_collar():
    """黄铜/铜联轴环：环在网格 5..11（对应世界 5..11），内圈深铜。"""
    g = PV2.grid(PV2.COPPER["m"])
    PV2.rect(g, 5, 5, 10, 10, PV2.BRASS["m"])
    PV2.hline(g, 5, 5, 10, PV2.BRASS["h"])
    PV2.vline(g, 5, 5, 10, PV2.BRASS["l"])
    PV2.hline(g, 10, 5, 10, PV2.BRASS["d"])
    PV2.vline(g, 10, 5, 10, PV2.BRASS["e"])
    # 两颗小螺栓位
    g[5][6] = PV2.BRASS["d"]; g[5][9] = PV2.BRASS["d"]
    g[10][6] = PV2.BRASS["e"]; g[10][9] = PV2.BRASS["e"]
    # 左/右立柱的螺栓位
    g[6][5] = PV2.BRASS["d"]; g[9][5] = PV2.BRASS["d"]
    g[6][10] = PV2.BRASS["e"]; g[9][10] = PV2.BRASS["e"]
    PV2.rect(g, 6, 6, 9, 9, PV2.COPPER["d"])
    return g


def tex_shaft_ext():
    """示意用外部 Create 轴（暖铜 / 铁色）：纵向高光 + 两段刻槽。"""
    g = PV2.grid(EXT["m"])
    for x in range(16):
        g[6][x] = EXT["l"]; g[7][x] = EXT["h"]
        g[8][x] = EXT["m"]; g[9][x] = EXT["d"]
    for y in range(16):
        g[y][6] = EXT["l"]; g[y][7] = EXT["h"]
        g[y][8] = EXT["m"]; g[y][9] = EXT["d"]
    for x in (2, 3, 12, 13):
        g[7][x] = EXT["d"]; g[8][x] = EXT["e"]
    for y in (2, 3, 12, 13):
        g[y][7] = EXT["d"]; g[y][8] = EXT["e"]
    return g


# ═══════════════════════════════════════════════════════════════════════════
# 几何：多元素模型（盒体 + UV 子矩形；正面 = -Z）
# ═══════════════════════════════════════════════════════════════════════════
def _cl(a, b):
    a = max(0.0, min(16.0, a)); b = max(0.0, min(16.0, b))
    if b - a < 1.0:
        if b <= 15.0:
            b = min(16.0, a + 1.0)
        else:
            a = max(0.0, b - 1.0)
    return a, b


def uv_rect(frm, to, face):
    """盒体某面在 16×16 贴图上的 1:1 投影 UV（与 machine_render._corners 方向一致）。"""
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "north":
        u0, u1 = _cl(x0, x1); v0, v1 = _cl(16.0 - y1, 16.0 - y0)
    elif face == "south":
        u0, u1 = _cl(16.0 - x1, 16.0 - x0); v0, v1 = _cl(16.0 - y1, 16.0 - y0)
    elif face == "east":
        u0, u1 = _cl(16.0 - z1, 16.0 - z0); v0, v1 = _cl(16.0 - y1, 16.0 - y0)
    elif face == "west":
        u0, u1 = _cl(z0, z1); v0, v1 = _cl(16.0 - y1, 16.0 - y0)
    elif face == "up":
        u0, u1 = _cl(x0, x1); v0, v1 = _cl(z0, z1)
    else:  # down
        u0, u1 = _cl(x0, x1); v0, v1 = _cl(16.0 - z1, 16.0 - z0)
    return (u0, v0, u1, v1)


def E(frm, to, tex, uv=None, ftex=None):
    el = {"frm": tuple(float(v) for v in frm), "to": tuple(float(v) for v in to), "tex": tex}
    if uv:
        el["uv"] = {k: tuple(float(x) for x in v) for k, v in uv.items()}
    if ftex:
        el["ftex"] = dict(ftex)
    return el


def all_uv(uv):
    return {f: uv for f in FACES}


def side_uv(uv):
    return {"east": uv, "west": uv, "up": uv, "down": uv, "south": uv}


# ── 壳体浮雕（标准钢壳 / 铸铁壳）────────────────────────────────────────────
def shell_std_elems():
    out = []
    # 侧面散热百叶 ×3 + 黄铜压边带（东 / 西）
    for (y0, y1) in ((11, 13), (8, 10), (5, 7)):
        out.append(E((15.8, y0, 4), (16.6, y1, 12), "east"))
        out.append(E((-0.6, y0, 4), (0.2, y1, 12), "west"))
    out.append(E((15.8, 3, 1), (16.7, 4, 15), "east"))
    out.append(E((-0.7, 3, 1), (0.2, 4, 15), "west"))
    # 顶面：检修盖 + 提手条 + 四角螺栓
    out.append(E((4, 15.8, 4), (12, 16.5, 12), "up"))
    out.append(E((6, 16.2, 7), (10, 16.8, 9), "up"))
    for (x0, z0) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        out.append(E((x0, 15.8, z0), (x0 + 1, 16.6, z0 + 1), "up"))
    # 背面：进风百叶 ×2 + 铭牌 + 警示标
    out.append(E((4, 11, 15.8), (12, 13, 16.6), "south"))
    out.append(E((4, 8, 15.8), (12, 10, 16.6), "south"))
    out.append(E((6, 3, 15.8), (12, 6, 16.7), "south"))
    out.append(E((3, 3, 15.8), (4, 5, 16.7), "south"))
    # 底面：四角螺栓
    for x0 in (3, 12):
        for z0 in (11, 3):
            out.append(E((x0, -0.6, z0), (x0 + 2, 0.2, z0 + 2), "down"))
    return out


def shell_cast_elems():
    out = []
    # 侧面竖向铸造肋 ×2（东：z 9..11 / 4..6；西：z 5..7 / 10..12）+ 黄铜压边带
    for (z0, z1) in ((9, 11), (4, 6)):
        out.append(E((15.8, 6, z0), (16.6, 13, z1), "east"))
    for (z0, z1) in ((5, 7), (10, 12)):
        out.append(E((-0.6, 6, z0), (0.2, 13, z1), "west"))
    out.append(E((15.8, 3, 1), (16.7, 5, 15), "east"))
    out.append(E((-0.7, 3, 1), (0.2, 5, 15), "west"))
    # 顶面：检修盖 + 四角螺栓
    out.append(E((4, 15.8, 4), (12, 16.5, 12), "up"))
    for (x0, z0) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        out.append(E((x0, 15.8, z0), (x0 + 1, 16.6, z0 + 1), "up"))
    # 背面：铸造百叶 ×2 + 铭牌
    out.append(E((4, 10, 15.8), (12, 12, 16.6), "south"))
    out.append(E((4, 7, 15.8), (12, 9, 16.6), "south"))
    out.append(E((7, 4, 15.8), (12, 6, 16.7), "south"))
    # 底面：四角螺栓
    for x0 in (3, 12):
        for z0 in (11, 3):
            out.append(E((x0, -0.6, z0), (x0 + 2, 0.2, z0 + 2), "down"))
    return out


# ── 正面通用件 ──────────────────────────────────────────────────────────────
def body_elem():
    """16³ 躯干方块（六面各取本端口贴图；正面被框 / 面板盖住）。"""
    return E((0, 0, 0), (16, 16, 16), "south",
             uv=all_uv((0, 0, 16, 16)),
             ftex={"north": "north", "south": "south", "east": "east",
                   "west": "west", "up": "up", "down": "down"})


def front_frame_elems(out):
    """凸出钢框 4 条（z -1.0..-0.02，浮在躯干正面前 0.02px，避免与躯干外表面共面）。"""
    out += [
        E((0, 14, -1.0), (16, 16, -0.02), "north"),
        E((0, 0, -1.0), (16, 2, -0.02), "north"),
        E((0, 2.05, -1.0), (2, 13.95, -0.02), "north"),
        E((14, 2.05, -1.0), (16, 13.95, -0.02), "north"),
    ]


def panel_box_elem(out):
    """内凹整块功能面板（z -0.4..+0.2，比钢框低 0.6px；四边嵌入钢框 0.1）。"""
    out.append(E((1.9, 1.9, -0.4), (14.1, 14.1, 0.2), "north"))


def corner_bolt_elems(out, pixel=(2, 2, 3, 3)):
    """面板四角凸起黄铜螺栓（1×1，z -1.4..-0.2）。"""
    for (x0, y0) in ((2.05, 12.95), (12.95, 12.95), (2.05, 2.05), (12.95, 2.05)):
        out.append(E((x0, y0, -1.4), (x0 + 1, y0 + 1, -0.2), "north", uv=all_uv(pixel)))


# ── 1. FE 正面 ─────────────────────────────────────────────────────────────
def front_fe_elems(out):
    front_frame_elems(out)
    panel_box_elem(out)
    corner_bolt_elems(out)
    # 4 颗凸起铜端子（2×2，z -1.4..-0.2）+ 黄铜螺母（1×1，z -1.9..-1.3）
    for (x, y) in ((4, 10), (10, 10), (4, 4), (10, 4)):
        out.append(E((x, y, -1.4), (x + 2, y + 2, -0.2), "north", uv=side_uv((4, 4, 6, 6))))
        out.append(E((x + 0.5, y + 0.5, -1.9), (x + 1.5, y + 1.5, -1.3), "north", uv=all_uv((2, 2, 3, 3))))
    # 中央琥珀闪电徽章（x 5.95..10.05, y 4.05..11.95, z -0.9..-0.2；比面板高 0.5px）
    out.append(E((5.95, 4.05, -0.9), (10.05, 11.95, -0.2), "north",
                 uv={"north": (6, 4, 10, 12), **side_uv((8, 5, 9, 6))}))


# ── 2. 应力正面（含轴 / 联轴环 / 键条）──────────────────────────────────────
def front_stress_elems(out):
    front_frame_elems(out)
    panel_box_elem(out)
    corner_bolt_elems(out)
    # 凸起铜色方形轴承座 / 轴唇（外 5..11，内孔 5.95..10.05，z -1.5..-0.2）
    seat = [
        ((5.05, 10.05, -1.5), (10.95, 11.0, -0.2)),
        ((5.05, 5.0, -1.5), (10.95, 5.95, -0.2)),
        ((5.0, 6.0, -1.5), (5.95, 10.0, -0.2)),
        ((10.05, 6.0, -1.5), (11.0, 10.0, -0.2)),
    ]
    for frm, to in seat:
        out.append(E(frm, to, "north", uv=side_uv((5, 5, 6, 6))))
    # 黄铜/铜联轴环（外 4.9..11.1，内 5.9..10.1，z -2.0..-1.4，嵌入轴承座 0.1）
    collar = [
        (((4.95, 10.1, -2.0), (11.05, 11.1, -1.4)), (5, 5, 11, 6)),
        (((4.95, 4.9, -2.0), (11.05, 5.9, -1.4)), (5, 10, 11, 11)),
        (((4.9, 6.1, -2.0), (5.9, 9.9, -1.4)), (5, 5, 6, 11)),
        (((10.1, 6.1, -2.0), (11.1, 9.9, -1.4)), (10, 5, 11, 11)),
    ]
    for (frm, to), nuv in collar:
        out.append(E(frm, to, "collar", uv={"north": nuv, **side_uv((5, 5, 6, 6))}))
    # 4×4 钢轴（x 6..10, y 6..10, z -5.0..+0.5，全长 5.5px，向外伸出 5px）
    out.append(E((6, 6, -5.0), (10, 10, 0.5), "shaft_side", ftex={"north": "shaft_end"}, uv={
        "north": (6, 6, 10, 10),
        "south": (0, 6, 16, 10),
        "east": (0, 6, 16, 10),
        "west": (0, 6, 16, 10),
        "up": (6, 0, 10, 16),
        "down": (6, 0, 10, 16),
    }))
    # 轴顶键条（x 8.1..8.9, y 9.8..10.35, z -4.4..-2.1；嵌入轴 0.2）
    out.append(E((8.1, 9.8, -4.4), (8.9, 10.35, -2.1), "shaft_side", uv=all_uv((7, 0, 8, 16))))


def shaft_ext_elems():
    """装轴示意：外部 Create 轴段（z -12.0..-5.02，暖铜/铁色），接在端口钢轴外侧。"""
    return [E((6, 6, -12.0), (10, 10, -5.02), "shaft_ext", ftex={"north": "shaft_end"}, uv={
        "north": (6, 6, 10, 10),
        "south": (0, 6, 16, 10),
        "east": (0, 6, 16, 10),
        "west": (0, 6, 16, 10),
        "up": (6, 0, 10, 16),
        "down": (6, 0, 10, 16),
    })]


# ── 3/4. 物品进出正面 ───────────────────────────────────────────────────────
def _arrow_bands(kind):
    """从贴图箭头像素导出凸起箭头分段（世界坐标，带 0.05 间隙）。"""
    if kind == "in":
        return [
            ((7.05, 9.05, -1.3), (8.95, 10.95, 0.1)),      # 轴 y 9..11
            ((4.05, 8.05, -1.3), (11.95, 8.95, 0.1)),      # 宽头 y 8..9
            ((6.05, 7.05, -1.3), (9.95, 7.95, 0.1)),       # 中头 y 7..8
            ((7.05, 6.05, -1.3), (8.95, 6.95, 0.1)),       # 尖 y 6..7
        ], (7, 5, 8, 6)
    return [
        ((7.05, 9.05, -1.3), (8.95, 9.95, 0.1)),           # 尖 y 9..10
        ((6.05, 8.05, -1.3), (9.95, 8.95, 0.1)),           # 中头 y 8..9
        ((4.05, 7.05, -1.3), (11.95, 7.95, 0.1)),          # 宽头 y 7..8
        ((7.05, 5.05, -1.3), (8.95, 6.95, 0.1)),           # 轴 y 5..7
    ], (7, 6, 8, 7)


def front_item_elems(out, kind):
    front_frame_elems(out)
    # 黄铜面板四条（围出 8×8 喉口 4..12；四边嵌入钢框 0.1，条间留 0.05 缝）
    out.append(E((1.9, 12, -0.4), (14.1, 14.1, 0.2), "north"))
    out.append(E((1.9, 1.9, -0.4), (14.1, 4, 0.2), "north"))
    out.append(E((1.9, 4.05, -0.4), (4, 11.95, 0.2), "north"))
    out.append(E((12, 4.05, -0.4), (14.1, 11.95, 0.2), "north"))
    corner_bolt_elems(out)
    # 喉口底板（炭黑，z -0.05..+0.2，比面板低 0.35px；四边嵌入面板条 0.2）
    out.append(E((3.8, 3.8, -0.05), (12.2, 12.2, 0.2), "north",
                 uv={"north": (4, 4, 12, 12), **side_uv((4, 4, 5, 5))}))
    # 凸起唇线（进 = 上沿 y 11..12.3；出 = 下沿 y 3.7..5；z -1.5..-0.2）
    if kind == "in":
        out.append(E((4.05, 11, -1.5), (11.95, 12.3, -0.2), "north",
                     uv={"north": (4, 4, 12, 5), **side_uv((3, 3, 4, 4))}))
    else:
        out.append(E((4.05, 3.7, -1.5), (11.95, 5, -0.2), "north",
                     uv={"north": (4, 11, 12, 12), **side_uv((3, 3, 4, 4))}))
    # 凸起方向箭头（4 段，z -1.3..+0.1；前脸按投影取贴图箭头像素）
    bands, auv = _arrow_bands(kind)
    for frm, to in bands:
        out.append(E(frm, to, "north", uv=side_uv(auv)))


# ── 5. 流体正面 ─────────────────────────────────────────────────────────────
def front_fluid_elems(out):
    front_frame_elems(out)
    # 铜面板四条（围出 5..11 液窗；四边嵌入钢框 0.1，条间留 0.05 缝）
    out.append(E((1.9, 11, -0.4), (14.1, 14.1, 0.2), "north"))
    out.append(E((1.9, 1.9, -0.4), (14.1, 5, 0.2), "north"))
    out.append(E((1.9, 5.05, -0.4), (5, 10.95, 0.2), "north"))
    out.append(E((11, 5.05, -0.4), (14.1, 10.95, 0.2), "north"))
    corner_bolt_elems(out)
    # 凸起铜法兰环（外 4..12 / 内 4.95..11.05，z -1.5..-0.2，比钢框高 0.5px）
    out.append(E((4.05, 11.05, -1.5), (11.95, 12, -0.2), "north",
                 uv={"north": (4, 4, 12, 5), **side_uv((4, 4, 5, 5))}))
    out.append(E((4.05, 4, -1.5), (11.95, 4.95, -0.2), "north",
                 uv={"north": (4, 11, 12, 12), **side_uv((4, 4, 5, 5))}))
    out.append(E((4, 5.15, -1.5), (4.95, 10.85, -0.2), "north",
                 uv={"north": (4, 5, 5, 11), **side_uv((4, 4, 5, 5))}))
    out.append(E((11.05, 5.15, -1.5), (12, 10.85, -0.2), "north",
                 uv={"north": (11, 5, 12, 11), **side_uv((4, 4, 5, 5))}))
    # 液窗第一层：蓝色窗框（5..11 一圈，z -0.3..+0.2；与面板条 / 法兰各留 0.05 缝）
    out.append(E((4.95, 10, -0.3), (11.05, 11.1, 0.2), "north",
                 uv={"north": (5, 5, 11, 6), **side_uv((5, 5, 6, 6))}))
    out.append(E((4.95, 4.9, -0.3), (11.05, 6, 0.2), "north",
                 uv={"north": (5, 10, 11, 11), **side_uv((5, 5, 6, 6))}))
    out.append(E((4.9, 6.05, -0.3), (6, 9.95, 0.2), "north",
                 uv={"north": (5, 6, 6, 10), **side_uv((5, 5, 6, 6))}))
    out.append(E((10, 6.05, -0.3), (11.1, 9.95, 0.2), "north",
                 uv={"north": (10, 6, 11, 10), **side_uv((5, 5, 6, 6))}))
    # 液窗第二层：内层蓝色玻璃（x 5.9..10.1, y 5.9..10.1, z -0.05..+0.15，再深 0.25px）
    out.append(E((5.9, 5.9, -0.05), (10.1, 10.1, 0.15), "north",
                 uv={"north": (6, 6, 10, 10), **side_uv((7, 7, 8, 8))}))
    # 小黄铜堵头（x 6..9, y 2.05..3.9, z -1.5..-0.2，比框高 0.5px）
    out.append(E((6, 2.05, -1.5), (9, 3.9, -0.2), "north",
                 uv={f: (6, 12, 9, 14) for f in FACES}))


# ── 6. 气体正面 ─────────────────────────────────────────────────────────────
def front_gas_elems(out):
    front_frame_elems(out)
    panel_box_elem(out)
    corner_bolt_elems(out)
    # 凸起黄铜法兰环（外 3..13 / 内 4..12，z -1.2..-0.2，比钢框高 0.2px）
    out.append(E((3.1, 12, -1.2), (12.9, 13, -0.2), "north", uv=side_uv((3, 3, 4, 4))))
    out.append(E((3.1, 3, -1.2), (12.9, 4, -0.2), "north", uv=side_uv((3, 3, 4, 4))))
    out.append(E((3, 4.05, -1.2), (4, 11.95, -0.2), "north", uv=side_uv((3, 3, 4, 4))))
    out.append(E((12, 4.05, -1.2), (13, 11.95, -0.2), "north", uv=side_uv((3, 3, 4, 4))))
    # 凸起绿色阀体（x 3.9..12.1, y 3.9..12.1，z -1.5..-0.2，嵌入法兰环 0.1）
    out.append(E((3.9, 3.9, -1.5), (12.1, 12.1, -0.2), "north",
                 uv={"north": (4, 4, 12, 12), **side_uv((9, 9, 10, 10))}))
    # 立体黄铜阀门手柄横跨（x 2.95..13.05, y 7..9, z -1.7..-0.9）
    out.append(E((2.95, 7, -1.7), (13.05, 9, -0.9), "north",
                 uv={"north": (3, 7, 13, 9), **side_uv((4, 7, 5, 8))}))
    # 中央轮毂帽（x 7.05..8.95, y 7.05..8.95, z -2.0..-1.6，嵌入手柄 0.1）
    out.append(E((7.05, 7.05, -2.0), (8.95, 8.95, -1.6), "north",
                 uv={"north": (7, 7, 9, 9), **side_uv((7, 7, 8, 8))}))


# ═══════════════════════════════════════════════════════════════════════════
# 端口定义（贴图 + 多元素）
# ═══════════════════════════════════════════════════════════════════════════
def _std_tex(front):
    return {"north": front, "south": std_back(), "east": std_side(),
            "west": std_side(), "up": std_top(), "down": bottom_plate()}


def _cast_tex(front, shaft=False):
    t = {"north": front, "south": cast_back(), "east": cast_side(),
         "west": cast_side(), "up": cast_top(), "down": bottom_plate()}
    if shaft:
        t.update({"shaft_side": tex_shaft_side(), "shaft_end": tex_shaft_end(),
                  "collar": tex_collar(), "shaft_ext": tex_shaft_ext()})
    return t


def _std_tex_shaft(front):
    t = _std_tex(front)
    t.update({"shaft_side": tex_shaft_side(), "shaft_end": tex_shaft_end(),
              "collar": tex_collar(), "shaft_ext": tex_shaft_ext()})
    return t


def build_ports():
    ports = []

    def add(pid, zh, tag, role, housing, tex, elems, desc, struct, facing, io, faces_used, variants=None):
        elems = [body_elem()] + list(elems)
        ports.append({
            "id": pid, "zh": zh, "tag": tag, "block": "unit_operations:" + pid,
            "role": role, "housing": housing, "tex": tex, "elements": elems,
            "desc": desc, "struct": struct, "facing": facing, "io": io,
            "faces_used": faces_used, "variants": variants or [],
            "shaft": ("shaft_side" in tex),
        })

    # 1. FE
    el = shell_std_elems(); front_fe_elems(el)
    add("machine_fe_port", "FE 电力口", "FE · 标准", "FE", "std",
        _std_tex(face_fe_front()), el,
        "蓝面板 + 齐平端子：钢框内凹蓝色搪瓷面板，四颗 2×2 铜端子带黄铜螺母，中央琥珀闪电徽章；侧面散热百叶 + 黄铜压边。",
        "钢框凸出 1.0px，蓝色面板内凹到 z=-0.4（比框低 0.6px）；四颗 2×2 铜端子凸到 z=-1.4（比框高 0.4px），每颗带 1×1 黄铜螺母凸到 z=-1.9（总凸出 1.9px）；中央 4×8 琥珀闪电徽章凸到 z=-0.9（比面板高 0.5px）；面板四角 1×1 黄铜螺栓凸到 z=-1.4；侧面 3 条百叶 + 黄铜压边带凸 0.6–0.7px，顶面检修盖 0.5px + 提手条 0.8px + 四角螺栓，背面进风百叶/铭牌/警示标凸 0.6–0.7px，底面 4 颗螺栓凸 0.6px。",
        "FACING（水平四向）· 模型正面 = north，blockstate y 旋转；只有 FACING 面朝外暴露 FE。",
        "不区分进 / 出（FE 只从 FACING 面交出去，其余五面不暴露）。",
        "正面 = 蓝端子板（立体）；背 / 顶 / 底 / 两侧 = 钢壳（带凸起百叶 / 盖 / 螺栓）。")
    # 2. STRESS
    el = shell_std_elems(); front_stress_elems(el)
    add("machine_stress_port", "应力口", "STRESS · 标准", "STRESS", "std",
        _std_tex_shaft(face_stress_front()), el,
        "铜色 4×4 轴孔 + 伸出钢轴：铜轴承座（z=-1.5）围住 4×4 轴孔，4×4 钢轴沿 FACING 向外伸出 5px，靠端口套 6.2×6.2 黄铜联轴环，轴顶有键条，轴端 4×4 倒角 + 中心凹点。",
        "钢框凸出 1.0px + 铜面板内凹到 z=-0.4；凸起铜色方形轴承座（外 5..11 / 内孔 5.95..10.05）凸到 z=-1.5（比框高 0.5px）；4×4 钢轴（x 6..10, y 6..10, z -5.0..+0.5，全长 5.5px，向外伸出 5px）带纵向高光棱线 + 键槽刻痕；轴顶键条（x 8.1..8.9, y 9.8..10.35, z -4.4..-2.1）凸 0.35px；6.2×6.2 黄铜/铜联轴环（外 4.9..11.1 / 内 5.9..10.1, z -2.0..-1.4，比轴承座高 0.5px）；轴端 4×4 倒角端面 + 中心凹点；侧面 / 顶 / 背 / 底同 FE 钢壳。",
        "FACING（水平四向）· 模型正面 = north；只有 FACING 面接 Create 轴（KineticBlockEntity）。",
        "不区分进 / 出（双向传动）；轴只接 FACING 面，钢轴沿 FACING 法线伸出 5px。",
        "正面 = 铜色轴承座 + 4×4 钢轴 + 6.2×6.2 联轴环；背 / 顶 / 底 / 两侧 = 钢壳。")
    # 3. ITEM IN
    el = shell_std_elems(); front_item_elems(el, "in")
    add("item_input_port", "物品输入口", "ITEM_IN · 黄铜", "ITEM_IN", "std",
        _std_tex(face_item_front("in")), el,
        "黄铜进料口：凸起钢框 + 内凹黄铜面板围出炭黑喉口，上沿凸起唇线，喉口里凸起箭头向下（▼ 进）。",
        "钢框凸出 1.0px；黄铜面板四边内凹到 z=-0.4 围出 8×8 喉口，喉口底板在 z=-0.05（比面板深 0.35px）；上沿凸起黄铜唇线（x 4..12, y 11..12.3, z=-1.5，比框高 0.5px）；凸起箭头（z -1.3..+0.1，比面板高 0.9px）：轴 x7..9/y9..11 + 宽头 x4..12/y8..9 + 中头 x6..10/y7..8 + 尖 x7..9/y6..7，向下指（▼）；四角黄铜螺栓 + 钢壳浮雕。",
        "FACING（水平四向）· 模型正面 = north；玩家 / 漏斗只从 FACING 面放取。",
        "进 = 向下凸起箭头（▼）+ 上沿唇线；出 = 向上凸起箭头（▲）+ 下沿唇线（与 item_output_port 一眼可分）。",
        "正面 = 黄铜面板 + 喉口 + 向下凸起箭头；背 / 顶 / 底 / 两侧 = 钢壳。")
    # 4. ITEM OUT
    el = shell_std_elems(); front_item_elems(el, "out")
    add("item_output_port", "物品输出口", "ITEM_OUT · 黄铜", "ITEM_OUT", "std",
        _std_tex(face_item_front("out")), el,
        "黄铜出料口：凸起钢框 + 内凹黄铜面板围出炭黑喉口，下沿凸起唇线，喉口里凸起箭头向上（▲ 出）。",
        "钢框凸出 1.0px；黄铜面板四边内凹到 z=-0.4 围出 8×8 喉口，喉口底板在 z=-0.05（比面板深 0.35px）；下沿凸起黄铜唇线（x 4..12, y 3.7..5, z=-1.5，比框高 0.5px）；凸起箭头（z -1.3..+0.1，比面板高 0.9px）：尖 x7..9/y9..10 + 中头 x6..10/y8..9 + 宽头 x4..12/y7..8 + 轴 x7..9/y5..7，向上指（▲）；四角黄铜螺栓 + 钢壳浮雕。",
        "FACING（水平四向）· 模型正面 = north；玩家 / 漏斗只从 FACING 面放取。",
        "出 = 向上凸起箭头（▲）+ 下沿唇线；进 = 向下凸起箭头（▼）+ 上沿唇线。",
        "正面 = 黄铜面板 + 喉口 + 向上凸起箭头；背 / 顶 / 底 / 两侧 = 钢壳。")
    # 5. FLUID
    el = shell_std_elems(); front_fluid_elems(el)
    add("machine_fluid_port", "流体口", "FLUID · 铜蓝", "FLUID_IN / FLUID_OUT（同一 block id）", "std",
        _std_tex(face_fluid_front(None)), el,
        "铜蓝：凸起铜法兰 + 两层深度蓝色液窗（外框 z=-0.3 / 内玻璃 z=-0.05）+ 面板下方小黄铜堵头；现行方块只有 FACING，没有 flow 属性。",
        "钢框凸出 1.0px；铜面板四边内凹到 z=-0.4 围出 6×6 液窗；凸起铜法兰环（外 4..12 / 内 4.95..11.05，z -1.5..-0.2，比框高 0.5px）；液窗分两层深度：外层蓝色窗框（5..11 一圈，z=-0.3，比法兰低 1.2px）+ 内层蓝色玻璃（x 6..10, y 6..10, z=-0.05，再深 0.25px）；面板下方小黄铜堵头（x 6..9, y 2.05..3.9, z=-1.5，比框高 0.5px）；四角黄铜螺栓 + 钢壳浮雕。",
        "FACING（水平四向）· 模型正面 = north；MachineReservedPortBlock，目前只做结构件（能力仍走机器控制器）。",
        "🔴 同一 block id 同时用于 FLUID_IN 与 FLUID_OUT：v4 层图里 fi / fo 都指向 machine_fluid_port，只靠 spec 的 MachineRole（FLUID_IN/FLUID_OUT）与位置区分；blockstate 无 flow 属性，所以正式版正面是中性铜蓝液窗。想让玩家一眼分进出 → 需加 flow=in|out blockstate 或拆成两个 block id（备选正面已画，见下方；立体几何相同，只换正面贴图）。",
        "正面 = 铜法兰 + 两层液窗 + 小黄铜堵头；背 / 顶 / 底 / 两侧 = 钢壳。",
        variants=[("in", "备选 · 流入（液窗内向下箭头）", face_fluid_front("in")),
                  ("out", "备选 · 流出（液窗内向上箭头）", face_fluid_front("out"))])
    # 6. GAS
    el = shell_std_elems(); front_gas_elems(el)
    add("machine_gas_port", "气体口", "GAS · 黄绿", "GAS", "std",
        _std_tex(face_gas_front()), el,
        "黄绿：凸起黄铜法兰 + 凸起绿色阀体 + 立体黄铜阀门手柄横跨 + 中央轮毂帽。",
        "钢框凸出 1.0px；黄铜面板内凹到 z=-0.4；凸起黄铜法兰环（外 3..13 / 内 4..12，z -1.2..-0.2，比框高 0.2px）；凸起绿色八边形阀体（x 3.9..12.1, y 3.9..12.1, z -1.5..-0.2，比法兰高 0.3px）；立体黄铜阀门手柄横跨（x 2.95..13.05, y 7..9, z -1.7..-0.9）；中央轮毂帽（x 7.05..8.95, y 7.05..8.95, z -2.0..-1.6，总凸出 2.0px）；四角黄铜螺栓 + 钢壳浮雕。",
        "FACING（水平四向）· 模型正面 = north；MachineReservedPortBlock，目前只做结构件（能力仍走机器控制器）。",
        "只有 GAS 一个角色，不区分进 / 出；黄铜黄 + 绿色阀体一眼区别于流体的铜蓝液窗。",
        "正面 = 黄铜法兰 + 绿色阀体 + 立体黄铜手柄；背 / 顶 / 底 / 两侧 = 钢壳。")
    # 7. 竖炉底座 FE 变体
    el = shell_cast_elems(); front_fe_elems(el)
    add("furnace_power_port", "竖炉底座 FE 口（变体）", "FE · 底座变体", "FE", "cast",
        _cast_tex(face_fe_front(housing=PV2.CAST)), el,
        "同家族 FE 变体：铸铁壳（竖炉底座）+ 同款凸起钢框 / 蓝面板 / 四颗铜端子 + 黄铜螺母 / 琥珀闪电徽章。",
        "正面前件同 machine_fe_port（钢框 1.0px、蓝面板 -0.4px、铜端子 -1.4px + 黄铜螺母 -1.9px、闪电徽章 -0.9px、四角螺栓 -1.4px）；壳体换铸铁壳：侧面 2 条竖向铸造肋真实凸起 0.6px + 黄铜压边带凸 0.7px，顶面检修盖凸 0.5px + 四角螺栓，背面 2 道铸造百叶 + 铭牌凸 0.6–0.7px，底面 4 颗螺栓凸 0.6px。",
        "FACING（水平四向）· 模型正面 = north；嵌在竖炉基座 (0,0,0)，成型时 FACING 必须等于整机正面。",
        "不区分进 / 出；只有 FACING 面暴露 FE（块级能量能力在 ModBlockCapabilities）。",
        "正面 = 蓝端子板（立体）；背 / 顶 / 底 / 两侧 = 铸铁壳（带凸起铸造肋 / 盖 / 螺栓）。")
    # 8. 竖炉底座应力变体
    el = shell_cast_elems(); front_stress_elems(el)
    add("furnace_stress_port", "竖炉底座应力口（变体）", "STRESS · 底座变体", "STRESS", "cast",
        _cast_tex(face_stress_front(housing=PV2.CAST), shaft=True), el,
        "同家族应力变体：铸铁壳（竖炉底座）+ 同款铜轴承座 / 4×4 钢轴（伸出 5px）/ 6.2×6.2 黄铜联轴环 / 键条 / 4×4 端面。",
        "正面 + 轴同 machine_stress_port（钢框 1.0px、铜面板 -0.4px、铜轴承座外 5..11 到 z=-1.5、4×4 钢轴 x 6..10 / y 6..10 / z -5.0..+0.5 伸出 5px、联轴环外 4.9..11.1 到 z=-2.0、轴顶键条 z -4.4..-2.1、轴端 4×4 倒角 + 中心凹点）；壳体换铸铁壳（侧面 2 条竖向铸造肋凸 0.6px + 黄铜压边带凸 0.7px）。区域熔炼炉在 (4,0,0)、直拉单晶炉在 (2,0,0)。",
        "FACING（水平四向）· 模型正面 = north；成型时 FACING 必须等于整机正面，只有 FACING 面接 Create 轴。",
        "不区分进 / 出（双向传动）；钢轴沿 FACING 法线伸出 5px，只有 FACING 面接轴。",
        "正面 = 铜轴承座 + 4×4 钢轴 + 联轴环；背 / 顶 / 底 / 两侧 = 铸铁壳。")
    return ports


# ═══════════════════════════════════════════════════════════════════════════
# 端口 usage（从 v4 层图 + spec 读回；不写任何文件）
# ═══════════════════════════════════════════════════════════════════════════
FACE_NAME_CN = {0: "北", 1: "东", 2: "南", 3: "西"}
STANDARD_IDS = {"machine_fe_port", "machine_stress_port", "item_input_port",
                "item_output_port", "machine_fluid_port", "machine_gas_port"}


def collect_usage():
    specs = {s["id"]: s for s in A.parse_library()}
    usage = {}
    for mid, text in M.LAYOUTS.items():
        sp = specs[mid]
        sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
        layers = M.parse_grid(text)
        for y in range(sy):
            for z in range(sz):
                for x in range(sx):
                    tok = layers[y][z][x]
                    i = (y * sz + z) * sx + x
                    if tok == "A":
                        e = sp["cells_flat"][i]
                        bid = e[0]
                        if bid.startswith("unit_operations:") and "port" in bid:
                            usage.setdefault(A.short_id(bid), []).append((mid, x, y, z, e[1], e[2]))
                    elif tok in M.SPECIAL:
                        bid, facing, role = M.SPECIAL[tok]
                        usage.setdefault(A.short_id(bid), []).append((mid, x, y, z, facing, role))
    return usage


# ═══════════════════════════════════════════════════════════════════════════
# 几何处理 / 校验
# ═══════════════════════════════════════════════════════════════════════════
def hex_rgb(c):
    return (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))


def prep_elements(model):
    """元素 → [(frm, to, {face: (tex_key, uv)})]，并按 p 缓存。"""
    if "_prep" in model:
        return model["_prep"]
    out = []
    for el in model["elements"]:
        frm = tuple(float(v) for v in el["frm"])
        to = tuple(float(v) for v in el["to"])
        faces = {}
        for face in FACES:
            key = el.get("ftex", {}).get(face, el["tex"])
            uv = el.get("uv", {}).get(face)
            if uv is None:
                uv = uv_rect(frm, to, face)
            faces[face] = (key, tuple(float(v) for v in uv))
        out.append((frm, to, faces))
    model["_prep"] = out
    return out


def _face_rects(el):
    """盒体 6 面：[(axis, coord, sign, r1, r2, face_name)]，其中 r1/r2 是该平面内两轴的区间。"""
    x0, y0, z0 = el["frm"]
    x1, y1, z1 = el["to"]
    return [
        ("z", z0, -1, (x0, x1), (y0, y1), "north"),
        ("z", z1, +1, (x0, x1), (y0, y1), "south"),
        ("x", x0, -1, (y0, y1), (z0, z1), "west"),
        ("x", x1, +1, (y0, y1), (z0, z1), "east"),
        ("y", y0, -1, (x0, x1), (z0, z1), "down"),
        ("y", y1, +1, (x0, x1), (z0, z1), "up"),
    ]


def _inside_box(p, frm, to, eps=1e-6):
    return all(frm[k] + eps < p[k] < to[k] - eps for k in range(3))


def coplanar_conflicts(elements):
    """检查共面重叠面（z-fighting）：忽略藏在躯干 / 其他元素内部的隐藏面。"""
    body = ((0.0, 0.0, 0.0), (16.0, 16.0, 16.0))
    boxes = [(e["frm"], e["to"]) for e in elements]
    faces = []
    for ei, el in enumerate(elements):
        for (axis, coord, sign, r1, r2, fname) in _face_rects(el):
            faces.append((ei, axis, coord, sign, r1, r2, fname))
    # 隐藏判据：重叠区中心点严格位于躯干或其它元素内部
    def hidden(center, skip):
        if _inside_box(center, body[0], body[1]):
            return True
        for j, (bf, bt) in enumerate(boxes):
            if j in skip:
                continue
            if _inside_box(center, bf, bt):
                return True
        return False

    bad = []
    n = len(faces)
    for i in range(n):
        ei, ax, c, sg, a1, a2, fn = faces[i]
        for j in range(i + 1, n):
            ej, bx, d, sg2, b1, b2, fn2 = faces[j]
            if ax != bx or abs(c - d) > EPS:
                continue
            lo1 = max(a1[0], b1[0]); hi1 = min(a1[1], b1[1])
            lo2 = max(a2[0], b2[0]); hi2 = min(a2[1], b2[1])
            if hi1 - lo1 <= EPS or hi2 - lo2 <= EPS:
                continue
            # 重叠区中心（3D）
            m1 = (lo1 + hi1) * 0.5; m2 = (lo2 + hi2) * 0.5
            if ax == "z":
                ctr = (m1, m2, c)
            elif ax == "x":
                ctr = (c, m1, m2)
            else:
                ctr = (m1, c, m2)
            if hidden(ctr, (ei, ej)):
                continue
            bad.append((fn, tuple(round(v, 3) for v in elements[ei]["frm"]),
                        tuple(round(v, 3) for v in elements[ei]["to"]),
                        fn2, tuple(round(v, 3) for v in elements[ej]["frm"]),
                        tuple(round(v, 3) for v in elements[ej]["to"]),
                        ax, round(c, 3), round(hi1 - lo1, 3), round(hi2 - lo2, 3)))
    return bad


def port_stats(p):
    zmin = min(el["frm"][2] for el in p["elements"])
    front = max(0.0, -zmin)
    nonfront = 0.0
    for el in p["elements"]:
        for k in (0, 1):
            nonfront = max(nonfront, -el["frm"][k], el["to"][k] - 16.0)
        nonfront = max(nonfront, el["to"][2] - 16.0)
    return len(p["elements"]), front, nonfront


def validate_ports(ports):
    """16×16 / 亮部 ≤238 / 六面齐全 / 元素坐标范围 / UV 合法 / 无共面重叠面。"""
    report = []
    for p in ports:
        assert set(FACES) <= set(p["tex"]), (p["id"], set(p["tex"]))
        for k, g in p["tex"].items():
            assert len(g) == 16 and all(len(row) == 16 for row in g), (p["id"], k)
            mx = 0
            for row in g:
                for c in row:
                    assert isinstance(c, str) and len(c) == 7 and c[0] == "#", (p["id"], k, c)
                    mx = max(mx, max(hex_rgb(c)))
            assert mx <= MAXLUM, "%s %s 亮部 %d > %d" % (p["id"], k, mx, MAXLUM)
        for kind, _lab, g in p.get("variants", []):
            assert len(g) == 16 and all(len(row) == 16 for row in g)
            for row in g:
                for c in row:
                    assert max(hex_rgb(c)) <= MAXLUM, (p["id"], kind, c)
        # 元素
        n_el, front, nonfront = port_stats(p)
        front_limit = 5.0 if p["shaft"] else 2.0
        assert front <= front_limit + 1e-6, "%s 正面凸出 %.2f > %.2f" % (p["id"], front, front_limit)
        assert nonfront <= 0.8 + 1e-6, "%s 非正面凸出 %.2f > 0.8" % (p["id"], nonfront)
        for el in p["elements"]:
            frm, to = el["frm"], el["to"]
            assert len(frm) == 3 and len(to) == 3
            for k in range(3):
                assert frm[k] < to[k], (p["id"], el)
            for k in (0, 1):
                assert -0.8 - 1e-6 <= frm[k] and to[k] <= 16.8 + 1e-6, ("非正面越界", p["id"], el)
            assert -front_limit - 1e-6 <= frm[2], ("正面越界", p["id"], el)
            assert to[2] <= 16.8 + 1e-6, ("背面越界", p["id"], el)
            for (frm2, to2, faces) in [(frm, to, {})]:
                pass
        for (frm, to, faces) in prep_elements(p):
            for face, (key, uv) in faces.items():
                assert key in p["tex"], ("缺贴图", p["id"], key)
                assert all(0.0 - 1e-6 <= v <= 16.0 + 1e-6 for v in uv), ("UV 越界", p["id"], face, uv)
        bad = coplanar_conflicts(p["elements"])
        assert not bad, "共面重叠（%s）:\n%s" % (p["id"], "\n".join(map(str, bad[:12])))
        report.append((p["id"], n_el, front, nonfront))
    return report


def export_model(p):
    """导出 MC block model JSON（textures 指向 _tex/<id>_<key>.png）。"""
    texs = {}
    for k in p["tex"]:
        texs[k] = "unit_operations:block/%s_%s" % (p["id"], k)
    texs["particle"] = "unit_operations:block/%s_north" % p["id"]
    elements = []
    for (frm, to, faces) in prep_elements(p):
        f = {}
        for face in FACES:
            key, uv = faces[face]
            f[face] = {"uv": [round(float(v), 3) for v in uv], "texture": "#" + key}
        elements.append({
            "from": [round(float(v), 3) for v in frm],
            "to": [round(float(v), 3) for v in to],
            "faces": f,
        })
    return {
        "parent": "minecraft:block/block",
        "textures": texs,
        "elements": elements,
    }


# ═══════════════════════════════════════════════════════════════════════════
# 渲染
# ═══════════════════════════════════════════════════════════════════════════
# 模型面 → 世界面（绕 Y 顺时针 facing*90°：x' = 16-z, z' = x）
FACE_ROT = {
    0: {"north": "north", "south": "south", "east": "east", "west": "west", "up": "up", "down": "down"},
    1: {"east": "north", "south": "east", "west": "south", "north": "west", "up": "up", "down": "down"},
    2: {"south": "north", "west": "east", "north": "south", "east": "west", "up": "up", "down": "down"},
    3: {"west": "north", "north": "east", "east": "south", "south": "west", "up": "up", "down": "down"},
}
MODEL_TO_WORLD = {k: {m: w for w, m in FACE_ROT[k].items()} for k in FACE_ROT}


def build_model_tris(model, key_index, offset=(0.0, 0.0, 0.0), rot=0):
    tris = []
    ox, oy, oz = offset
    m2w = MODEL_TO_WORLD[rot]
    for (frm, to, faces) in prep_elements(model):
        for mf in FACES:
            key, uv = faces[mf]
            pts = R._corners(frm, to, mf)
            if rot:
                rp = []
                for (x, y, z) in pts:
                    for _ in range(rot):
                        x, y, z = 16.0 - z, y, x
                    rp.append((x, y, z))
                pts = rp
            pts = [(x + ox, y + oy, z + oz) for (x, y, z) in pts]
            uvc = R._uv_corners(uv, 0)
            sh = R.SHADE[m2w[mf]]
            ti = key_index[key]
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [pts[a], pts[b], pts[c]],
                             "uv": [uvc[a], uvc[b], uvc[c]], "shade": sh, "tex": ti})
    return tris


def _tight_frame(im, W, bg=(24, 26, 30), margin=0.88):
    """把渲染结果按非背景像素紧裁，再居中补方到 W×W（让高低 / 斜排布局也贴满画面）。"""
    arr = np.asarray(im.convert("RGB"), dtype=np.int16)
    mask = np.abs(arr - np.array(bg, dtype=np.int16)).max(axis=2) > 4
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return im.resize((int(W), int(W)), Image.LANCZOS)
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    crop = im.crop((x0, y0, x1, y1))
    w, h = crop.size
    side = max(1, int(math.ceil(max(w, h) / margin)))
    canvas = Image.new("RGB", (side, side), bg)
    canvas.paste(crop, ((side - w) // 2, (side - h) // 2))
    return canvas.resize((int(W), int(W)), Image.LANCZOS)


def render_models(model_list, offsets=None, az=315.0, el=28.0, W=420.0, bg=(24, 26, 30), margin=0.88):
    """多模型场景渲染；按全部几何（含凸起 / 轴）bbox 取景，再紧裁贴满画面。"""
    texs, tris = [], []
    for i, m in enumerate(model_list):
        kidx = {}
        for k, g in m["tex"].items():
            kidx[k] = len(texs)
            texs.append(R.to_tex(PV2.to_im(g)))
        off = offsets[i] if offsets else (0.0, 0.0, 0.0)
        tris += build_model_tris(m, kidx, off, 0)
    pts = [p for t in tris for p in t["p"]]
    mn = [min(p[k] for p in pts) for k in range(3)]
    mx = [max(p[k] for p in pts) for k in range(3)]
    center = tuple((mn[k] + mx[k]) * 0.5 for k in range(3))
    fit = (mn[0], mn[1], mn[2], mx[0], mx[1], mx[2])
    W0 = int(round(W * 1.8))
    im = R.render(texs, tris, W=W0, ss=2, az=az, el=el, bg=bg, center=center, fit=fit, margin=0.95)
    return _tight_frame(im, W, bg=bg, margin=margin)


def render_machine_cmp(spec, port_models=None, az=45.0, el=26.0, W=440):
    """第四代机器渲染（old：port_models=None 用 src 旧端口模型；new：port_models=新多元素端口）。

    整块 / 多元素端口都按 FACING 绕格中心旋转（x' = 16-z, z' = x）并正确换面；其余格与原
    audit_machines_visual.render_machine 一致。old / new 用同一取景（四周各留 5px 给轴 / 凸起）。
    """
    cells = spec["cells_flat"]
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    texs, tris = [], []
    cache = {}
    for i, entry in enumerate(cells):
        bid, facing, role = entry[:3]
        if role == "AIR" or bid == "minecraft:air":
            continue
        x, y, z = A.cell_xyz(spec, i)
        f = facing if facing >= 0 else 0
        short = A.short_id(bid)
        if port_models and short in port_models:
            m = port_models[short]
            if m["id"] not in cache:
                kidx = {}
                for k, g in m["tex"].items():
                    kidx[k] = len(texs)
                    texs.append(R.to_tex(PV2.to_im(g)))
                cache[m["id"]] = kidx
            tris += build_model_tris(m, cache[m["id"]], (x * 16.0, y * 16.0, z * 16.0), f)
        else:
            t, tx = A.model_tris_at(A.pick_render_bid(entry), (x, y, z), f)
            off = len(texs)
            for tri in t:
                tri["tex"] += off
            tris.extend(t)
            texs.extend(tx)
    if not tris:
        return None
    pad = 5.0
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (-pad, -pad, -pad, sx * 16.0 + pad, sy * 16.0 + pad, sz * 16.0 + pad)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el,
                    bg=(22, 24, 28), center=center, fit=fit, margin=0.88)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def b64jpeg(im, q=84):
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


# ── 贴图 / 模型缓存：本地 _texpool 优先，只读回退到机器预览的 _texpool ──────
def _load_tex(path, fallback=(150, 120, 100)):
    if path in A.TEX_CACHE:
        return A.TEX_CACHE[path]
    for base in (LOCALPOOL, EXIST_POOL):
        full = os.path.join(base, path + ".png")
        if os.path.exists(full):
            im = Image.open(full).convert("RGBA")
            break
    else:
        im = Image.new("RGBA", (16, 16), fallback + (255,))
    arr = R.to_tex(im)
    A.TEX_CACHE[path] = arr
    return arr


def build_after_with_conn(mid, spec):
    """复用 gen_v4_machines_preview 的层图构建 + 连纹（v4c_*）逻辑；贴图写进 LOCALPOOL。"""
    after, info = M.build_after(spec, M.LAYOUTS[mid])
    cells = after["cells_flat"]
    for i, inf in enumerate(info):
        if inf is None:
            continue
        pid, fin = inf
        if not any((pid, f) in M.CONN for f in M.FACES):
            continue
        masks = {f: M.face_mask(after, i, f, info, pid, fin) for f in M.FACES}
        if not any(masks.values()):
            continue
        name = "v4c_%s_%d" % (mid, i)
        texs, mf = {}, {}
        for f in M.FACES:
            fn = M.CONN.get((pid, f))
            grid = fn(masks[f], fin) if fn is not None else M.finished_face(pid, fin, f)
            tname = "%s_%s" % (name, f)
            PV2.to_im(grid).save(os.path.join(LOCALPOOL, tname + ".png"))
            texs[tname] = "unit_operations:block/" + tname
            mf[f] = {"texture": "#" + tname}
        A.MODEL_CACHE[(name, "clean")] = {
            "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": mf}],
            "textures": texs, "_file": name + ".json"}
        old = cells[i]
        cells[i] = ("unit_operations:" + name, old[1], old[2], ["unit_operations:" + name])
    return after


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
COMPARE_MACHINES = [
    ("zone_refiner", "区域熔炼炉", "长条区熔炉：FE + 应力 + 物品进出（四个口全在 A 锚点）"),
    ("crystal_puller", "直拉单晶炉", "高塔直拉炉：FE + 应力 + 物品进出"),
    ("chemistry_pool", "化学反应池", "两池之一：FE + 应力 + 物品进出（A 锚点）+ 流体进 / 出（fi / fo）+ 气体口（gp）"),
    ("polisher", "抛光机", "带物品口 + 流体口的工位：FE + 应力 + 物品进出 + machine_fluid_port（FLUID_IN）"),
]

MACHINE_NAMES = {
    "zone_refiner": "区域熔炼炉", "crystal_puller": "直拉单晶炉", "chemistry_pool": "化学反应池",
    "electrolysis_pool": "电解池", "arc_furnace": "电弧炉", "wafer_saw": "划片机", "polisher": "抛光机",
    "clean_station": "清洗站", "furnace_station": "高温氧化炉", "spin_coater": "匀胶机",
    "develop_station": "显影站", "etch_station": "蚀刻站", "strip_station": "去胶站",
    "inspect_station": "检测站", "mask_writer": "掩模写入机", "sputter_station": "溅射台",
    "pellicle_station": "薄膜站", "die_attacher": "贴片机", "wire_bonder": "键合机",
    "package_station": "塑封机", "tester": "测试机", "sorting_table": "分选机",
    "magnetic_press": "磁场取向压机",
}


def main():
    # 0) 清空并重建本预览目录（幂等；绝不碰机器预览的 _texpool）
    os.makedirs(OUT, exist_ok=True)
    for d in (TEXDIR, VIEWDIR, MODELDIR, LOCALPOOL):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    ports = build_ports()
    stats = validate_ports(ports)
    for (pid, n_el, front, nonfront) in stats:
        print("port %-20s elements=%d front=%.2fpx nonfront=%.2fpx" % (pid, n_el, front, nonfront))
    port_by_id = {p["id"]: p for p in ports}
    usage = collect_usage()

    # 1) 贴图 → _tex/（6 面 + 应力口轴/联轴环/示意轴 + 流体备选正面）
    n_tex = 0
    for p in ports:
        for k, g in p["tex"].items():
            im = PV2.to_im(g)
            assert im.size == (16, 16)
            im.save(os.path.join(TEXDIR, "%s_%s.png" % (p["id"], k)))
            n_tex += 1
        for kind, _lab, g in p.get("variants", []):
            PV2.to_im(g).save(os.path.join(TEXDIR, "%s_%s_front.png" % (p["id"], kind)))
            n_tex += 1
    print("saved textures:", n_tex)

    # 2) _models/<id>.json 导出（MC block model JSON）
    for p in ports:
        obj = export_model(p)
        with open(os.path.join(MODELDIR, p["id"] + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
    print("saved models:", len(ports))

    # 3) 贴图加载器（本地 _texpool 优先，只读回退机器 _texpool）
    A.TEX_CACHE = {}
    A.load_tex = _load_tex
    M.POOLTEX = LOCALPOOL
    M.MODEL_NAMES.clear()
    A.MODEL_CACHE.clear()

    # 4) 单块立体视图 + 应力装轴示意 + 流体备选视图 + 排排站
    views, var_views = {}, {}
    for p in ports:
        pid = p["id"]
        views[pid] = {
            "iso": render_models([p], az=315.0, el=28.0, W=460),
            "front": render_models([p], az=270.0, el=6.0, W=380),
            "side": render_models([p], az=0.0, el=12.0, W=380),
            "back": render_models([p], az=135.0, el=24.0, W=380),
        }
        for k, im in views[pid].items():
            im.save(os.path.join(VIEWDIR, "%s_%s.png" % (pid, k)))
        if p.get("shaft"):
            ext = {"id": pid + "_ext", "tex": {"shaft_ext": tex_shaft_ext(), "shaft_end": tex_shaft_end()},
                   "elements": shaft_ext_elems()}
            im = render_models([p, ext], az=315.0, el=22.0, W=580)
            im.save(os.path.join(VIEWDIR, "%s_shaft.png" % pid))
            views[pid]["shaft"] = im
        if p.get("variants"):
            for kind, _lab, g in p["variants"]:
                pv = dict(p)
                pv["tex"] = dict(p["tex"])
                pv["tex"]["north"] = g
                pv.pop("_prep", None)
                im = render_models([pv], az=270.0, el=6.0, W=380)
                im.save(os.path.join(VIEWDIR, "%s_%s_front.png" % (pid, kind)))
                var_views[(pid, kind)] = im
    # 排排站：上排 FE / 应力 / 物品进 / 物品出，下排 流体 / 气体 / 竖炉 FE / 竖炉 应力
    # 相机在 (+x, -z) 侧（az=315）看正面；沿 (-1,0,-1) 排一行 = 屏幕水平同深度；
    # 第二排沿 (+1,0,-1)*32 下移 = 屏幕正下方，不横向错位。
    offs = []
    for i in range(len(ports)):
        r, c = divmod(i, 4)
        offs.append((-c * 15.5 + r * 32.0, 0.0, -c * 15.5 - r * 32.0))
    overview = render_models(ports, offsets=offs, az=315.0, el=27.0, W=1100)
    overview.save(os.path.join(VIEWDIR, "_overview.png"))
    print("saved single views + overview")

    # 5) 装到机器上：旧端口 vs 新端口
    specs = {s["id"]: s for s in A.parse_library() + [A.parse_pilot()]}
    after_specs = {}
    for mid, zh, note in COMPARE_MACHINES:
        after_specs[mid] = build_after_with_conn(mid, specs[mid])

    old_imgs, new_imgs = {}, {}
    for mid, zh, note in COMPARE_MACHINES:
        sp = after_specs[mid]
        old_imgs[mid] = {}
        for key, az in (("a", 45.0), ("b", 225.0)):
            im = render_machine_cmp(sp, port_models=None, az=az, el=26.0, W=440)
            im.save(os.path.join(VIEWDIR, "compare_%s_old_%s.png" % (mid, key)))
            old_imgs[mid][key] = b64jpeg(im)
    for mid, zh, note in COMPARE_MACHINES:
        sp = after_specs[mid]
        new_imgs[mid] = {}
        for key, az in (("a", 45.0), ("b", 225.0)):
            im = render_machine_cmp(sp, port_models=port_by_id, az=az, el=26.0, W=440)
            im.save(os.path.join(VIEWDIR, "compare_%s_new_%s.png" % (mid, key)))
            new_imgs[mid][key] = b64jpeg(im)
        print("rendered compare:", mid)

    # 6) HTML
    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0;font-size:17px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:16px 0;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:12px;padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.views{display:grid;grid-template-columns:1.35fr 1fr 1fr 1fr;gap:10px;padding:12px 14px;border-bottom:1px solid var(--line)}
.views .v{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.views .v img{width:100%;display:block;border-radius:6px;background:#181b20}
.views .lab{font-size:12px;color:var(--dim);margin-bottom:5px}
.tex{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;padding:0 14px 12px}
.tex .t{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.tex .t img{width:100%;max-width:160px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px}
.tex .lab{font-size:11px;color:var(--dim);margin-top:4px;font-family:Consolas,monospace}
.body{padding:10px 16px 14px}
.body .row{margin:4px 0}
.body .k{color:var(--acc);font-weight:600}
.note{color:var(--tx)}
.dim{color:var(--dim);font-size:12px}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{border-bottom:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top;font-size:12.5px}
th{background:var(--panel2);color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
.cmp .pair{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--line)}
.cmp .pair .col{padding:10px 12px 12px}
.cmp .pair .col+.col{border-left:1px solid var(--line)}
.cmp .pair .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.cmp img{width:100%;display:block;border-radius:8px;background:#16181d}
.ports{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;padding:0 14px 12px}
.ports .p{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.ports .p img{width:100%;max-width:230px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px;background:#181b20}
.ports .lab{font-size:12px;color:var(--dim);text-align:center;margin-bottom:4px}
.bigimg{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px;margin:12px 0}
.bigimg img{width:100%;display:block;border-radius:8px;background:#16181d}
.bigimg .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.inline{background:#14171c;border:1px solid var(--line);border-radius:8px;margin:0 14px 12px;padding:10px 12px}
.inline img{width:100%;display:block;border-radius:8px;background:#16181d}
.inline .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
@media(max-width:960px){.views{grid-template-columns:1fr 1fr}.tex{grid-template-columns:repeat(3,1fr)}.cmp .pair{grid-template-columns:1fr}.cmp .pair .col+.col{border-left:none;border-top:1px solid var(--line)}.ports{grid-template-columns:1fr}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 端口方块（B · 1970s 搪瓷 · 立体）</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代（新开一系）· 机器端口方块（立体多元素）</h1>"
               "<div class='sub'>2026-12-25 · B 方向（1970s 搪瓷）· 整块 16³ 躯干 + 真实凹凸浮雕件（elements 多盒体）· "
               "应力口 = 铜轴承座 + 4×4 钢轴（伸出 5px）+ 6.2×6.2 黄铜联轴环 · 6 个标准端口 + 2 个竖炉底座变体 · "
               "只读预览（未动 src / 未构建 / 未部署）</div></div></header>")
    out.append("<div class='wrap'>")

    # 一、端口 block id 清单
    out.append("<h2>一、第四代实际出现的端口 block id（先列全）</h2>")
    out.append("<table><thead><tr><th>block id</th><th>角色</th><th>第四代层图出现次数 / 位置</th><th>朝向 / 进出区分</th></tr></thead><tbody>")
    rows = [
        ("unit_operations:machine_fe_port", "FE 电力口",
         "22 台第四代机器各 1 个（原位 4 向 FACING，均为 A 锚点）", "FACING 四向；只有 FACING 面暴露 FE；不分进出"),
        ("unit_operations:machine_stress_port", "应力口",
         "22 台第四代机器各 1 个（原位 4 向 FACING，均为 A 锚点）", "FACING 四向；只有 FACING 面接轴；不分进出；轴沿 FACING 向外伸出 5px"),
        ("unit_operations:item_input_port", "物品输入口",
         "22 台机器各 1 个 + 两池各 1 个（A 锚点）", "FACING 四向；正面凸起箭头向下（▼ 进）"),
        ("unit_operations:item_output_port", "物品输出口",
         "22 台机器各 1 个 + 两池各 1 个（A 锚点）；分选机东侧另有 2 个同方块格（spec 角色 SHELL，对应「东侧三个出料口原位」，共 24 处 / 22 台）",
         "FACING 四向；正面凸起箭头向上（▲ 出）"),
        ("unit_operations:machine_fluid_port", "流体口（进 / 出共用）",
         "polisher / clean_station / develop_station 各 1 个 FLUID_IN（位置锚点）；chemistry_pool / electrolysis_pool 的 fi（FLUID_IN）+ fo（FLUID_OUT）也走同一 block id",
         "🔴 blockstate 只有 FACING；没有 flow=in|out；进出只靠 spec 的 MachineRole + 位置"),
        ("unit_operations:machine_gas_port", "气体口",
         "furnace_station / etch_station / strip_station 各 1 个（A 锚点）；chemistry_pool 的 gp 也走同一 block id",
         "blockstate 只有 FACING；只有 GAS 一个角色；不分进出"),
        ("unit_operations:furnace_power_port", "竖炉底座 FE 口（变体）",
         "第四代 22 台层图里不出现；但 Java 竖炉布局仍用：ZoneRefinerLayout (0,0,0)、CrystalPullerLayout (0,0,0)",
         "FACING 四向；嵌在基座，成型时朝向 = 整机正面；只有 FACING 面暴露 FE"),
        ("unit_operations:furnace_stress_port", "竖炉底座应力口（变体）",
         "第四代 22 台层图里不出现；Java 竖炉布局：ZoneRefinerLayout (4,0,0)、CrystalPullerLayout (2,0,0)",
         "FACING 四向；嵌在基座，成型时朝向 = 整机正面；只有 FACING 面接轴；轴伸出 5px"),
    ]
    for r in rows:
        out.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td></tr>" % r)
    out.append("</tbody></table>")
    out.append("<div class='principles' style='margin-top:10px'>"
               "<div class='pr'><b>这一版是立体多元素</b>：每个端口 = 16³ 躯干方块 + 凸起框 / 内凹面板 / 凸起端子·箭头·法兰·阀体·螺栓 / 凸起散热百叶·压边带·检修盖·铭牌 / 4×4 钢轴 + 联轴环；"
               "正面可凸出到 1–2px（应力钢轴伸出 5px），非正面凸出 ≤0.8px；躯干浮雕嵌入 0.2px、正面钢框浮在躯干正面前 0.02px、相邻凸起件留 0.05px 缝或互相嵌入 0.1–0.2px，"
               "保证不与躯干表面 / 彼此共面（脚本内共面重叠检查 0 冲突）。</div>"
               "<div class='pr'><b>已弃用 / 不在本页</b>：旧的池专用口 <code>chem_pool_fluid_in_port</code> / "
               "<code>chem_pool_fluid_out_port</code> / <code>chem_pool_gas_port</code> / "
               "<code>electro_pool_fluid_in_port</code> / <code>electro_pool_fluid_out_port</code> 在第四代两池层图里已被 "
               "<code>fi / fo / gp</code>（标准 <code>machine_fluid_port</code> / <code>machine_gas_port</code>）替代，不再出现"
               "（src 的旧 spec 表里它们还在，是 v4 层图构建时按 KEPT_ANCHORS 弃用替换掉的）。</div>"
               "<div class='pr'><b>不是端口</b>：<code>create:blaze_burner</code>（HEAT 热源）、<code>unit_operations:gas_chamber</code>（电解池顶部收集室）"
               "虽也是 <code>A</code> 锚点，但属于功能件，不在本轮端口重画范围。</div>"
               "<div class='pr'><b>两套「竖炉」别混</b>：第四代层图的 <code>zone_refiner</code> / <code>crystal_puller</code> 来自 "
               "<code>MachineSpecsLibrary</code> 的 9×4×5 / 5×8×5 spec（用 <code>machine_fe_port</code> / <code>machine_stress_port</code>）；"
               "Java 里另一套多方块竖炉 <code>ZoneRefinerLayout</code>（5×3×3）/ <code>CrystalPullerLayout</code>（3×6×3）才用 "
               "<code>furnace_power_port</code> / <code>furnace_stress_port</code>，所以这两个底座变体单独列在最后两张卡。</div>"
               "<div class='pr'><b>模型已另存</b>：<code>_models/&lt;id&gt;.json</code>（8 个，MC block model JSON：from/to/faces + uv + texture 引用），"
               "贴图路径 = <code>unit_operations:block/&lt;id&gt;_&lt;key&gt;</code> ↔ <code>_tex/&lt;id&gt;_&lt;key&gt;.png</code>（<code>north</code> = 正面）。</div>"
               "<div class='pr'><b>朝向约定</b>：所有端口模型正面 authored <code>north</code>（-Z），blockstate 按 "
               "<code>facing=north/east/south/west → y=0/90/180/270</code> 旋转；功能面永远 = FACING 那一面。</div>"
               "</div>")

    # 二、排排站
    out.append("<h2>二、端口方块排排站（立体）</h2>")
    out.append("<div class='bigimg'><div class='lab'>上排：FE 电力口 · 应力口（含伸出钢轴）· 物品输入口 · 物品输出口　｜　"
               "下排：流体口 · 气体口 · 竖炉底座 FE 口 · 竖炉底座应力口（含伸出钢轴）（正面朝镜头）</div>"
               "<img src='data:image/png;base64,%s'></div>" % b64(overview))

    # 三、逐端口卡片
    out.append("<h2>三、8 个端口方块（立体 3D 为主）</h2>")
    for p in ports:
        pid = p["id"]
        n_el, front, nonfront = port_stats(p)
        use = usage.get(pid, [])
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s</span></div>" % (p["zh"], p["block"], p["tag"]))
        v = views[pid]
        out.append("<div class='views'>"
                   "<div class='v'><div class='lab'>斜视（3/4 视角 · 正面朝镜头）</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='v'><div class='lab'>正面（FACING 功能面）</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='v'><div class='lab'>侧面（散热百叶 / 铸造肋）</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='v'><div class='lab'>背面斜视（钢壳 / 铸铁壳）</div><img src='data:image/png;base64,%s'></div>"
                   "</div>" % (b64(v["iso"]), b64(v["front"]), b64(v["side"]), b64(v["back"])))
        if p.get("shaft"):
            out.append("<div class='inline'><div class='lab'>装轴示意：外部 Create 轴插入（暖铜/铁色 = 示意用外部轴段 z −12.0..−5.02；"
                       "端口自带 4×4 钢轴 z −5.0..+0.5，向外伸出 5px）</div>"
                       "<img src='data:image/png;base64,%s'></div>" % b64(v["shaft"]))
        # 面贴图（6 面 + 应力口轴/联轴环等）
        out.append("<div class='tex'>")
        face_labs = {"north": "front · north（功能面）", "south": "back · south",
                     "east": "east · 侧面", "west": "west · 侧面", "up": "top · up",
                     "down": "bottom · down", "shaft_side": "shaft_side（轴身）",
                     "shaft_end": "shaft_end（轴端）", "collar": "collar（联轴环）",
                     "shaft_ext": "shaft_ext（示意外部轴）"}
        for k in p["tex"]:
            big = PV2.to_im(p["tex"][k]).resize((16 * 12, 16 * 12), Image.NEAREST)
            out.append("<div class='t'><img src='data:image/png;base64,%s'><div class='lab'>%s</div></div>"
                       % (b64(big), face_labs.get(k, k)))
        out.append("</div>")
        # 文字
        out.append("<div class='body'>"
                   "<div class='row'><span class='k'>设计</span>：%s</div>"
                   "<div class='row'><span class='k'>立体结构</span>：%s</div>"
                   "<div class='row dim'><span class='k'>几何</span>：元素数 %d · 正面最大凸出 %.2fpx · 非正面最大凸出 %.2fpx%s</div>"
                   "<div class='row'><span class='k'>朝向约定（FACING）</span>：%s</div>"
                   "<div class='row'><span class='k'>输入 / 输出区分</span>：%s</div>"
                   "<div class='row'><span class='k'>用的面</span>：%s</div>"
                   % (p["desc"], p["struct"], n_el, front, nonfront,
                      (" · 钢轴伸出 5.0px" if p["shaft"] else ""), p["facing"], p["io"], p["faces_used"]))
        if use:
            mids = []
            for (mid, x, y, z, facing, role) in use:
                if mid not in mids:
                    mids.append(mid)
            if pid in STANDARD_IDS:
                out.append("<div class='row'><span class='k'>第四代层图用例</span>：%d 处 / %d 台（%s）</div>"
                           % (len(use), len(mids), "、".join(MACHINE_NAMES.get(m_, m_) for m_ in mids)))
                samples = "；".join("%s(%d,%d,%d) facing=%s role=%s" % (
                    m_, x, y, z, FACE_NAME_CN.get(facing, str(facing)), role)
                    for (m_, x, y, z, facing, role) in use[:6])
                out.append("<div class='row dim'>坐标示例：%s%s</div>" % (samples, " …" if len(use) > 6 else ""))
                if pid == "item_output_port":
                    out.append("<div class='row dim'>注：分选机东侧 (5,1,2)/(5,1,3) 两格 spec 角色写作 SHELL，但方块 id 就是 item_output_port（东侧三个出料口原位）。</div>")
            else:
                out.append("<div class='row'><span class='k'>使用处</span>：竖炉布局类（Java）：%s</div>"
                           % ("、".join(MACHINE_NAMES.get(m_, m_) for m_ in mids)))
        out.append("</div>")
        # 流体备选正面
        if p.get("variants"):
            out.append("<div class='body' style='border-top:1px solid var(--line)'>"
                       "<div class='row'><span class='k'>流入 / 流出怎么表现</span>：现行 <code>machine_fluid_port</code> 是 "
                       "<code>MachineReservedPortBlock</code>，blockstate 只有 <code>facing</code> 四向，没有 flow 属性；"
                       "v4 层图里 <code>fi</code>（FLUID_IN）与 <code>fo</code>（FLUID_OUT）都是同一个 block id，"
                       "只靠 spec 的 <code>MachineRole</code> 和位置区分。因此本轮正式版正面 = 中性铜蓝液窗（上图）。"
                       "若要让玩家在场景里一眼分清进出，需要二选一：① 给方块加 <code>flow=in|out</code> blockstate（或 blockstate 指到 in/out 两个模型）；"
                       "② 拆成两个 block id。下面两张是<strong>备选正面</strong>（不改 blockstate 就用不上；立体几何与正式版完全相同，只换正面贴图）：</div></div>")
            out.append("<div class='ports'>")
            for kind, lab, g in p["variants"]:
                big = PV2.to_im(g).resize((16 * 12, 16 * 12), Image.NEAREST)
                vv = var_views.get((pid, kind))
                out.append("<div class='p'><div class='lab'>%s</div>"
                           "<img src='data:image/png;base64,%s'>"
                           "<div class='lab' style='margin-top:6px'>立体正面视图（同几何 · 换正面贴图）</div>"
                           "<img src='data:image/png;base64,%s'></div>"
                           % (lab, b64(big), b64(vv) if vv is not None else ""))
            out.append("</div>")

    # 四、装到机器上
    out.append("<h2>四、装到机器上：旧端口 vs 新立体端口</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>替换方式</b>：第四代层图 / spec 一格不改，只把端口格的方块模型换成新多元素端口（按 FACING 绕格中心旋转并正确换面）；"
               "其余第四代通用件 + 连纹（v4c_*）+ 统一中控台 + 热源 / 收集室完全一致。</div>"
               "<div class='pr'><b>两个角度</b>：A = az 45°（看东 / 南两面），B = az 225°（看西 / 北两面）；"
               "每台 2×2 并排：上排 A 角旧 / 新，下排 B 角旧 / 新。取景四周各留 5px，容纳伸出的钢轴与凸起件。</div>"
               "<div class='pr'><b>旧端口模型</b> = 当前 src 里的小盒子叠加模型（11-26 纯色面板）；<b>新端口</b> = 16³ 躯干 + 多元素凸起浮雕（应力口带 5px 伸出钢轴 + 联轴环）。</div>"
               "</div>")
    for mid, zh, note in COMPARE_MACHINES:
        sp = after_specs[mid]
        port_cells = []
        for i, e in enumerate(sp["cells_flat"]):
            short = A.short_id(e[0])
            if short in port_by_id:
                x, y, z = A.cell_xyz(sp, i)
                port_cells.append((short, x, y, z, e[1], e[2]))
        out.append("<div class='card cmp'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>旧 → 新立体</span></div>" % (zh, mid))
        out.append("<div class='body'><div class='note'>%s</div>"
                   "<div class='row dim'>端口格（%d）：%s</div></div>" % (
                       note, len(port_cells),
                       "；".join("%s (%d,%d,%d) facing=%s %s" % (
                           s_, x, y, z, FACE_NAME_CN.get(f, str(f)), role)
                           for (s_, x, y, z, f, role) in port_cells)))
        for key, ang in (("a", "A 角 · az 45°（东 / 南面）"), ("b", "B 角 · az 225°（西 / 北面）")):
            out.append("<div class='pair'>"
                       "<div class='col'><div class='lab'>旧端口 · %s</div><img src='data:image/jpeg;base64,%s'></div>"
                       "<div class='col'><div class='lab'>新立体端口 · %s</div><img src='data:image/jpeg;base64,%s'></div>"
                       "</div>" % (ang, old_imgs[mid][key], ang, new_imgs[mid][key]))
        out.append("</div>")

    # 五、口径与待拍板
    out.append("<h2>五、风格口径、校验与待拍板</h2><div class='principles'>"
               "<div class='pr'><b>B · 1970s 搪瓷</b>：钢壳 / 铸铁壳 + 明亮功能色面板（电蓝 / 铜 / 黄铜 / 铜蓝 / 黄绿）；"
               "4–6 阶明暗 + 1px 深描边 + 1–2px 高光 + 转角螺栓；无随机噪点 / 脏点；所有贴图亮部 ≤238。</div>"
               "<div class='pr'><b>立体几何</b>：每端口 %d–%d 个盒体元素（躯干 + 凸起框/端子/箭头/法兰/阀体/手柄/螺栓 + 凸起百叶/压边/检修盖/铭牌/底面螺栓 + 应力口的轴承座/联轴环/钢轴/键条）；"
               "躯干浮雕嵌入 0.2px、正面钢框浮在躯干前 0.02px、相邻凸起件留 0.05px 缝或互嵌 0.1–0.2px；脚本内共面重叠检查 0 冲突（无 z-fighting）。</div>" % (
                   min(s[1] for s in stats), max(s[1] for s in stats)) +
               "<div class='pr'><b>应力口是带轴的</b>：<code>machine_stress_port</code> / <code>furnace_stress_port</code> 的模型自带 4×4 钢轴（x 6..10, y 6..10, z -5.0..+0.5，伸出 5px）、"
               "6.2×6.2 黄铜联轴环（z -2.0..-1.4）与轴顶键条；另有“装轴示意”视图展示外部 Create 轴段（z -12.0..-5.02）插进来的样子。</div>"
               "<div class='pr'><b>校验</b>：贴图 16×16、亮部 ≤238；元素坐标范围（正面 ≤2px / 应力轴 ≤5px，非正面 ≤0.8px）；UV 在 0..16；"
               "共面重叠检查通过；脚本连续 3 次运行全目录 SHA-256 一致（幂等）。</div>"
               "<div class='pr'><b>待拍板 ①</b>：流体口是否要加 <code>flow=in|out</code> blockstate（或拆成两个 block id）来区分流入 / 流出？"
               "若保持现行单一 block id，则只能沿用中性液窗。</div>"
               "<div class='pr'><b>待拍板 ②</b>：竖炉底座端口要不要跟进换皮（实装时把它们也换成新模型）？"
               "注意两条技术路线：a) 直接替换原模型；b) 同时把 <code>machine_fe_port</code> / <code>machine_stress_port</code> 与竖炉底座端口合并——本轮按「不合并」出变体。</div>"
               "<div class='pr'><b>实装提示</b>：<code>machine_fluid_port</code> / <code>machine_gas_port</code> 目前只是 "
               "<code>MachineReservedPortBlock</code> 结构件（无能力）；本轮只换外观与几何，不改变行为。"
               "<code>_models/&lt;id&gt;.json</code> 可直接抄成 block model；贴图从 <code>_tex/</code> 拷到 textures/block 并按 <code>&lt;id&gt;_&lt;key&gt;.png</code> 命名即可。"
               "模型里元素超出 0..16（背面 / 顶 / 侧 ≤0.8px，正面 ≤2px，应力钢轴到 z=-5）在 MC block model 允许范围内。</div>"
               "</div>")
    out.append("</div></body></html>")
    html = "\n".join(out)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote html", len(html), "chars")
    print("done:", OUT)


if __name__ == "__main__":
    main()
