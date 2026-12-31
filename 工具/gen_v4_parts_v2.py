#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_parts_v2.py —— 第四代「开宗立派」· 通用件 v2（返工版）。

返工口径（用户 2026-12-24）：
  · 不要单纯的贴图拉伸 → 每件方块是 16×16×16 完整立方体，六面各自手绘 16×16 贴图。
  · 不要太多噪点        → 干净平涂 + 1px 描边/高光/暗边，不做随机颗粒。
  · 符合我的世界游戏性  → 每件都是一整块 MC 方块（像 Create 的机壳/机器方块：正面/侧面/顶面/底面分开画），
                          没有 0.2–0.4px 的细碎盒子。
  · 风格 = 已拍板的 B 方向（1970s 搪瓷）+ 已通过的统一中控台画法。

只写预览目录：
  预览/第四代-通用件-v2-20261224/index.html
  预览/第四代-通用件-v2-20261224/_tex/<id>_{front,side,top,back,bottom,end}.png
  预览/第四代-通用件-v2-20261224/_views/<id>.png

跑法：python 工具/gen_v4_parts_v2.py
"""
import base64
import io
import os
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import machine_render as R  # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-通用件-v2-20261224")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")


# ── 调色板（B · 1970s 搪瓷，与材质库一致）────────────────────────────────
def P(e, d, m, l, h):
    return {"e": e, "d": d, "m": m, "l": l, "h": h}


CREAM = P("#5c5240", "#93896f", "#d3c8aa", "#e7dcbd", "#f0e7c9")
OLIVE = P("#2a2d27", "#4c5149", "#6e7366", "#939787", "#b9bca8")
STEEL = P("#2e312b", "#4f544b", "#7b8076", "#a3a89b", "#c9cdbd")
SDARK = P("#17181a", "#34363a", "#4c5054", "#6d7278", "#949aa2")
STAIN = P("#555652", "#8f9088", "#bcbdb2", "#dcdccf", "#f0efe2")
CAST = P("#1c1a17", "#3a3631", "#55504a", "#736d64", "#928b80")
BRASS = P("#3a2910", "#75511e", "#ad7c32", "#d6a75c", "#ecc883")
COPPER = P("#3e1f0d", "#733d1e", "#a75f38", "#cf8353", "#e6a87a")
GRAPH = P("#16140f", "#28251f", "#403c35", "#665f52", "#928a78")
CERAM = P("#5c5442", "#a79e82", "#d6ccb0", "#ebe2c8", "#f4ecd6")
GBLUE = P("#3a4048", "#4f687a", "#7190a4", "#a2c0ce", "#cfe0e4")
GAMB = P("#3a2e14", "#6e5420", "#a8853a", "#d2b062", "#eed692")
QUARTZ = P("#5a5340", "#9c9478", "#c9c1a2", "#e5dcc0", "#f2ebd4")
LCHEM = P("#3a3d1c", "#5b5f2c", "#7d833c", "#a8ae5c", "#cfd486")
BELT = P("#161513", "#26231f", "#3e3a34", "#6d6a60", "#9a968a")

CH_E, CH_D, CH_M = "#1c1a17", "#322f2a", "#48443d"
SCR_E, SCR_M = "#0d1013", "#1c2630"
AMB, CYN, GRN, RED = "#d9a441", "#5fb3b8", "#4e9a5a", "#c04a2c"


def grid(c):
    return [[c for _ in range(16)] for _ in range(16)]


def hline(g, y, x0, x1, c):
    for x in range(x0, x1 + 1):
        g[y][x] = c


def vline(g, x, y0, y1, c):
    for y in range(y0, y1 + 1):
        g[y][x] = c


def rect(g, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = c


def bevel(g, p):
    """1px 深描边 + 上左 1px 亮边 + 下右 1px 暗边。"""
    for x in range(16):
        g[0][x] = p["e"]
        g[15][x] = p["e"]
    for y in range(16):
        g[y][0] = p["e"]
        g[y][15] = p["e"]
    hline(g, 1, 1, 14, p["h"])
    hline(g, 14, 1, 14, p["d"])
    vline(g, 1, 1, 14, p["l"])
    vline(g, 14, 1, 14, p["d"])


def plate(p, inner=True):
    """钢/板材面：倒角 + 内板线 + 四角螺栓。"""
    g = grid(p["m"])
    bevel(g, p)
    if inner:
        hline(g, 3, 3, 12, p["d"])
        hline(g, 12, 3, 12, p["l"])
        vline(g, 3, 3, 12, p["d"])
        vline(g, 12, 3, 12, p["l"])
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            g[y][x] = p["d"]
    return g


def dark_plate():
    g = plate(SDARK, inner=False)
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        g[y][x] = SDARK["h"]
        g[y][x + 1] = SDARK["d"]
    return g


def cream_panel():
    """奶油搪瓷内凹面板（柜体 / 通用墙板）。"""
    g = grid(CREAM["m"])
    bevel(g, CREAM)
    hline(g, 2, 2, 13, CREAM["d"])
    hline(g, 13, 2, 13, CREAM["l"])
    vline(g, 2, 2, 13, CREAM["d"])
    vline(g, 13, 2, 13, CREAM["l"])
    return g


# ═══════════════════════════════════════════════════════════════════════════
# 各件的六面贴图（16×16）
# ═══════════════════════════════════════════════════════════════════════════

# 1 基座 --------------------------------------------------------------------
def plinth_side():
    g = grid(CREAM["m"])
    bevel(g, CREAM)
    # 黄铜嵌线
    hline(g, 9, 1, 14, BRASS["m"])
    g[9][1] = g[9][2] = BRASS["l"]
    g[9][13] = g[9][14] = BRASS["d"]
    # 底部踢脚（发黑钢）
    hline(g, 12, 1, 14, CREAM["d"])
    hline(g, 13, 1, 14, SDARK["m"])
    hline(g, 14, 1, 14, SDARK["d"])
    return g


def plinth_top():
    return plate(STEEL)


def plinth_bottom():
    return dark_plate()


# 2 柜体 / 墙板 --------------------------------------------------------------
def cabinet_side():
    return cream_panel()


def cabinet_top():
    return plate(STEEL)


def cabinet_bottom():
    return dark_plate()


# 3 重型壳 ---------------------------------------------------------------
def shell_side():
    g = grid(OLIVE["m"])
    bevel(g, OLIVE)
    # 腰部钢带（2 行）+ 下方投影
    hline(g, 7, 1, 14, SDARK["l"])
    hline(g, 8, 1, 14, SDARK["m"])
    hline(g, 9, 1, 14, OLIVE["d"])
    # 带上的黄铜铆钉（左右各一）
    g[8][3] = BRASS["l"]
    g[8][12] = BRASS["l"]
    return g


def shell_top():
    return plate(SDARK)


def shell_bottom():
    return dark_plate()


# 4 屋面盖 ---------------------------------------------------------------
def roof_side():
    g = grid(CREAM["m"])
    bevel(g, CREAM)
    # 黄铜嵌线 + 底部钢唇
    hline(g, 10, 1, 14, BRASS["m"])
    g[10][1] = g[10][2] = BRASS["l"]
    g[10][13] = g[10][14] = BRASS["d"]
    hline(g, 12, 1, 14, STEEL["l"])
    hline(g, 13, 1, 14, STEEL["m"])
    return g


def roof_top():
    g = plate(STEEL, inner=False)
    # 中心检修盖
    hline(g, 4, 5, 10, STEEL["d"])
    hline(g, 10, 5, 10, STEEL["l"])
    vline(g, 5, 4, 10, STEEL["d"])
    vline(g, 10, 4, 10, STEEL["l"])
    rect(g, 6, 5, 9, 9, STEEL["m"])
    g[7][7] = BRASS["m"]
    g[7][8] = BRASS["m"]
    return g


def roof_bottom():
    return plate(SDARK, inner=False)


# 5 立柱 -----------------------------------------------------------------
def post_side():
    g = grid(CREAM["m"])
    bevel(g, CREAM)
    # 两条竖向凹槽（柱身）
    for y in range(2, 14):
        g[y][5] = CREAM["d"]
        g[y][6] = CREAM["l"]
        g[y][10] = CREAM["d"]
        g[y][11] = CREAM["l"]
    return g


def post_top():
    return plate(STEEL)


def post_bottom():
    return dark_plate()


# 6 龙门横梁 ---------------------------------------------------------------
def beam_side():
    g = grid(STEEL["m"])
    bevel(g, STEEL)
    hline(g, 2, 1, 14, CREAM["m"])
    hline(g, 3, 1, 14, CREAM["m"])
    hline(g, 4, 1, 14, CREAM["d"])
    hline(g, 5, 1, 14, STEEL["d"])
    hline(g, 6, 1, 14, STEEL["d"])
    hline(g, 7, 1, 14, STEEL["d"])
    hline(g, 8, 1, 14, STEEL["d"])
    hline(g, 9, 1, 14, STEEL["d"])
    hline(g, 10, 1, 14, CREAM["l"])
    hline(g, 11, 1, 14, CREAM["m"])
    hline(g, 12, 1, 14, CREAM["m"])
    hline(g, 13, 1, 14, CREAM["m"])
    return g


# 2026-12-31：龙门横梁六面统一为原正面（beam_side）；beam_end() 保留作旧稿参考，不再用于 beam 六面。
def beam_end():
    g = plate(SDARK, inner=False)
    rect(g, 5, 5, 10, 10, STEEL["m"])
    hline(g, 5, 5, 10, STEEL["d"])
    hline(g, 10, 5, 10, STEEL["l"])
    g[7][7] = BRASS["m"]
    g[7][8] = BRASS["m"]
    return g


# 7 前台阶 -----------------------------------------------------------------
def step_top():
    g = plate(STEEL, inner=False)
    for y in (4, 7, 10):
        hline(g, y, 3, 12, STEEL["d"])
        hline(g, y + 1, 3, 12, STEEL["l"])
    return g


def step_side():
    g = grid(CREAM["m"])
    bevel(g, CREAM)
    hline(g, 2, 1, 14, BRASS["m"])
    g[2][1] = g[2][2] = BRASS["l"]
    g[2][13] = g[2][14] = BRASS["d"]
    hline(g, 13, 1, 14, CREAM["d"])
    return g


# 8 检修 / 装载门 ------------------------------------------------------------
def door_front():
    g = grid(CREAM["m"])
    bevel(g, CREAM)
    # 门扇（军绿）内嵌
    rect(g, 2, 2, 13, 13, OLIVE["m"])
    hline(g, 2, 2, 13, OLIVE["d"])
    hline(g, 13, 2, 13, OLIVE["l"])
    vline(g, 2, 2, 13, OLIVE["d"])
    vline(g, 13, 2, 13, OLIVE["l"])
    # 观察小窗
    rect(g, 4, 4, 9, 7, GBLUE["m"])
    hline(g, 4, 4, 9, CH_D)
    hline(g, 7, 4, 9, CH_D)
    vline(g, 4, 4, 7, CH_D)
    vline(g, 9, 4, 7, CH_D)
    g[5][5] = GBLUE["h"]
    g[5][6] = GBLUE["l"]
    # 把手（黄铜）
    rect(g, 11, 6, 12, 8, BRASS["m"])
    g[6][11] = BRASS["l"]
    g[8][12] = BRASS["d"]
    # 下部散热槽
    for x in (4, 6, 8, 10):
        g[11][x] = OLIVE["d"]
        g[11][x + 1] = OLIVE["d"]
    return g


def door_side():
    return cream_panel()


# 9-11 窗 -------------------------------------------------------------------
def make_window(gp):
    g = grid(STEEL["m"])
    bevel(g, STEEL)
    # 内框线
    hline(g, 2, 2, 13, STEEL["d"])
    hline(g, 13, 2, 13, STEEL["l"])
    vline(g, 2, 2, 13, STEEL["d"])
    vline(g, 13, 2, 13, STEEL["l"])
    # 玻璃 3..12
    for y in range(3, 13):
        for x in range(3, 13):
            v = (x + y) % 16
            c = gp["m"]
            if v in (6, 7):
                c = gp["l"]
            elif v == 8:
                c = gp["d"]
            elif v in (12, 13):
                c = gp["h"]
            g[y][x] = c
    return g


def window_frame():
    """窗方块的顶/底面：钢框 + 中空深色。"""
    g = plate(SDARK, inner=False)
    rect(g, 4, 4, 11, 11, CH_D)
    hline(g, 4, 4, 11, STEEL["d"])
    hline(g, 11, 4, 11, STEEL["l"])
    vline(g, 4, 4, 11, STEEL["d"])
    vline(g, 11, 4, 11, STEEL["l"])
    return g


# 12 排气罩 -----------------------------------------------------------------
def vent_side():
    g = grid(OLIVE["m"])
    bevel(g, OLIVE)
    for y0 in (3, 6, 9):
        hline(g, y0, 3, 12, SDARK["d"])
        hline(g, y0 + 1, 3, 12, SDARK["m"])
    return g


def vent_top():
    g = grid(OLIVE["m"])
    bevel(g, OLIVE)
    rect(g, 3, 3, 12, 12, SDARK["m"])
    hline(g, 3, 3, 12, SDARK["l"])
    hline(g, 12, 3, 12, SDARK["d"])
    vline(g, 3, 3, 12, SDARK["l"])
    vline(g, 12, 3, 12, SDARK["d"])
    rect(g, 5, 5, 10, 10, CH_D)
    return g


def vent_bottom():
    g = dark_plate()
    rect(g, 4, 4, 11, 11, CH_D)
    return g


# 13 通风栅 -----------------------------------------------------------------
def grille_side():
    g = grid(SDARK["m"])
    bevel(g, STEEL)
    for y in range(3, 13):
        c = SDARK["d"] if (y % 2 == 0) else STEEL["l"]
        hline(g, y, 2, 13, c)
    return g


# 14 电动载台 ----------------------------------------------------------------
def stage_side():
    g = grid(STEEL["m"])
    bevel(g, STEEL)
    # 立柱高光
    vline(g, 5, 2, 10, STEEL["l"])
    vline(g, 6, 2, 10, STEEL["h"])
    vline(g, 9, 2, 10, STEEL["d"])
    # 底座
    hline(g, 11, 1, 14, STEEL["d"])
    hline(g, 12, 1, 14, SDARK["m"])
    hline(g, 13, 1, 14, SDARK["d"])
    return g


def stage_top():
    g = grid(CERAM["m"])
    bevel(g, CERAM)
    rect(g, 2, 2, 13, 13, CERAM["l"])
    hline(g, 2, 2, 13, CERAM["d"])
    vline(g, 2, 2, 13, CERAM["d"])
    # 晶圆
    rect(g, 4, 4, 11, 11, GBLUE["m"])
    hline(g, 4, 4, 11, GBLUE["d"])
    vline(g, 4, 4, 11, GBLUE["d"])
    for (x, y) in ((6, 6), (7, 6), (6, 7), (9, 8), (10, 8), (9, 9)):
        g[y][x] = GBLUE["h"]
    return g


# 15 转盘 / 抛光盘 -----------------------------------------------------------
def platter_side():
    g = grid(CAST["m"])
    bevel(g, CAST)
    hline(g, 12, 1, 14, CAST["d"])
    hline(g, 13, 1, 14, SDARK["m"])
    return g


def platter_top():
    g = grid(STEEL["m"])
    bevel(g, STEEL)
    # 外环
    rect(g, 2, 2, 13, 13, STEEL["d"])
    hline(g, 2, 2, 13, STEEL["l"])
    vline(g, 2, 2, 13, STEEL["l"])
    # 抛光垫
    rect(g, 3, 3, 12, 12, SDARK["m"])
    hline(g, 3, 3, 12, SDARK["d"])
    vline(g, 3, 3, 12, SDARK["d"])
    # 轴心
    rect(g, 7, 7, 8, 8, BRASS["m"])
    g[7][7] = BRASS["l"]
    return g


# 16 热台 -----------------------------------------------------------------
def hotplate_side():
    g = grid(CAST["m"])
    bevel(g, CAST)
    hline(g, 12, 1, 14, SDARK["m"])
    hline(g, 13, 1, 14, SDARK["d"])
    return g


def hotplate_top():
    g = plate(STAIN)
    return g


# 17 传送带 -----------------------------------------------------------------
def conveyor_side():
    g = grid(SDARK["m"])
    bevel(g, STEEL)
    # 上护轨
    hline(g, 2, 1, 14, STEEL["l"])
    hline(g, 3, 1, 14, STEEL["m"])
    # 皮带断面
    hline(g, 4, 1, 14, BELT["m"])
    hline(g, 5, 1, 14, BELT["l"])
    hline(g, 6, 1, 14, BELT["m"])
    hline(g, 7, 1, 14, BELT["d"])
    # 机身侧板 + 黄铜线
    hline(g, 8, 1, 14, SDARK["m"])
    hline(g, 10, 1, 14, BRASS["m"])
    return g


def conveyor_end():
    return plate(SDARK, inner=False)


def conveyor_top():
    g = grid(BELT["m"])
    # 两侧护栏
    rect(g, 0, 0, 1, 15, STEEL["m"])
    rect(g, 14, 0, 15, 15, STEEL["m"])
    vline(g, 1, 0, 15, STEEL["l"])
    vline(g, 14, 0, 15, STEEL["d"])
    hline(g, 0, 0, 15, STEEL["h"])
    hline(g, 15, 0, 15, STEEL["d"])
    # 皮带齿纹
    for y in (3, 7, 11, 15):
        hline(g, y, 2, 13, BELT["l"])
    return g


# 18 反应槽 / 电解液槽 -------------------------------------------------------
def tank_side():
    g = grid(GRAPH["m"])
    bevel(g, GRAPH)
    # 黄铜槽沿（顶部）
    hline(g, 1, 1, 14, BRASS["h"])
    hline(g, 2, 1, 14, BRASS["m"])
    hline(g, 3, 1, 14, GRAPH["d"])
    return g


def tank_top():
    g = grid(GRAPH["m"])
    bevel(g, GRAPH)
    # 槽壁
    rect(g, 2, 2, 13, 13, LCHEM["m"])
    # 槽沿内边
    hline(g, 2, 2, 13, GRAPH["d"])
    vline(g, 2, 2, 13, GRAPH["d"])
    # 液面波纹
    for y in (4, 9):
        hline(g, y, 3, 12, LCHEM["l"])
    for y in (6, 11):
        hline(g, y, 3, 12, LCHEM["d"])
    for (x, y) in ((5, 4), (9, 9)):
        g[y][x] = LCHEM["h"]
    return g


# 19 石墨电极 ---------------------------------------------------------------
def electrode_side():
    g = grid(GRAPH["m"])
    bevel(g, GRAPH)
    # 极板竖条
    rect(g, 5, 2, 10, 13, GRAPH["l"])
    vline(g, 5, 2, 13, GRAPH["d"])
    vline(g, 10, 2, 13, GRAPH["d"])
    # 铜排横带
    hline(g, 9, 1, 14, COPPER["m"])
    hline(g, 10, 1, 14, COPPER["d"])
    g[9][1] = COPPER["l"]
    return g


def electrode_top():
    g = grid(GRAPH["d"])
    bevel(g, GRAPH)
    # 石墨板
    rect(g, 5, 3, 10, 12, GRAPH["l"])
    hline(g, 3, 5, 10, GRAPH["d"])
    # 铜排
    hline(g, 6, 2, 13, COPPER["m"])
    hline(g, 7, 2, 13, COPPER["d"])
    g[6][2] = COPPER["l"]
    return g


# 20 坩埚 -----------------------------------------------------------------
def crucible_side():
    g = grid(GRAPH["m"])
    bevel(g, GRAPH)
    hline(g, 8, 1, 14, BRASS["m"])
    hline(g, 9, 1, 14, BRASS["d"])
    g[8][1] = BRASS["l"]
    return g


def crucible_top():
    g = grid(GRAPH["m"])
    bevel(g, GRAPH)
    # 内沿
    rect(g, 2, 2, 13, 13, GRAPH["l"])
    hline(g, 2, 2, 13, GRAPH["d"])
    vline(g, 2, 2, 13, GRAPH["d"])
    # 熔体
    rect(g, 4, 4, 11, 11, COPPER["m"])
    hline(g, 4, 4, 11, COPPER["d"])
    vline(g, 4, 4, 11, COPPER["d"])
    for x in range(5, 8):
        g[6][x] = COPPER["l"]
    g[7][6] = COPPER["h"]
    return g


# 21 压机头 / 上模 ----------------------------------------------------------
def press_head_side():
    g = grid(STEEL["m"])
    bevel(g, STEEL)
    # 上部缸体（发黑钢）
    hline(g, 1, 1, 14, SDARK["m"])
    hline(g, 2, 1, 14, SDARK["m"])
    hline(g, 3, 1, 14, SDARK["m"])
    hline(g, 4, 1, 14, SDARK["d"])
    # 黄铜带
    hline(g, 7, 1, 14, BRASS["m"])
    hline(g, 8, 1, 14, BRASS["d"])
    g[7][1] = BRASS["l"]
    # 底部模具板
    hline(g, 11, 1, 14, SDARK["m"])
    hline(g, 12, 1, 14, SDARK["m"])
    hline(g, 13, 1, 14, SDARK["d"])
    return g


def press_head_top():
    g = grid(SDARK["m"])
    bevel(g, SDARK)
    rect(g, 4, 4, 11, 11, STEEL["m"])
    hline(g, 4, 4, 11, STEEL["l"])
    vline(g, 4, 4, 11, STEEL["l"])
    hline(g, 11, 4, 11, STEEL["d"])
    vline(g, 11, 4, 11, STEEL["d"])
    g[7][7] = BRASS["m"]
    g[7][8] = BRASS["m"]
    return g


def press_head_bottom():
    g = grid(SDARK["d"])
    bevel(g, SDARK)
    rect(g, 4, 4, 11, 11, STEEL["d"])
    return g


# 22 控制屏面板 ---------------------------------------------------------------
def screen_front():
    g = grid(CREAM["m"])
    bevel(g, CREAM)
    # 屏幕凹槽
    rect(g, 2, 2, 13, 9, CH_D)
    rect(g, 3, 3, 12, 8, SCR_E)
    # 三行读数
    for x in range(4, 7):
        g[4][x] = AMB
    for x in range(4, 6):
        g[6][x] = GRN
    for x in range(8, 12):
        g[6][x] = CYN
    for x in range(4, 10):
        g[7][x] = AMB
    # 黄铜线
    hline(g, 10, 2, 13, BRASS["m"])
    g[10][2] = g[10][3] = BRASS["l"]
    g[10][12] = g[10][13] = BRASS["d"]
    # 底部散槽
    for x0 in (2, 5, 8, 11):
        g[13][x0] = CH_D
        g[13][x0 + 1] = CH_D
    return g


# 23 玻璃护罩 ---------------------------------------------------------------
def guard_side():
    g = grid(GBLUE["m"])
    # 玻璃反光
    for y in range(2, 14):
        for x in range(2, 14):
            v = (x + y) % 16
            c = GBLUE["m"]
            if v in (6, 7):
                c = GBLUE["l"]
            elif v in (12, 13):
                c = GBLUE["h"]
            g[y][x] = c
    # 钢框（左右柱 + 上下梁）
    rect(g, 0, 0, 1, 15, STEEL["m"])
    rect(g, 14, 0, 15, 15, STEEL["m"])
    rect(g, 0, 0, 15, 1, STEEL["m"])
    rect(g, 0, 14, 15, 15, STEEL["m"])
    vline(g, 1, 1, 14, STEEL["l"])
    vline(g, 14, 1, 14, STEEL["d"])
    hline(g, 1, 2, 13, STEEL["l"])
    hline(g, 14, 2, 13, STEEL["d"])
    g[0][0] = g[0][15] = g[15][0] = g[15][15] = STEEL["e"]
    return g


# 24 母排 / 管路 -------------------------------------------------------------
def busbar_side():
    g = grid(SDARK["m"])
    bevel(g, SDARK)
    # 铜排横带
    for y in range(5, 10):
        hline(g, y, 1, 14, COPPER["m"])
    hline(g, 5, 1, 14, COPPER["l"])
    hline(g, 9, 1, 14, COPPER["d"])
    return g


def busbar_end():
    g = plate(STEEL, inner=False)
    rect(g, 5, 5, 10, 10, COPPER["m"])
    hline(g, 5, 5, 10, COPPER["d"])
    hline(g, 10, 5, 10, COPPER["l"])
    return g


# ═══════════════════════════════════════════════════════════════════════════
# 24 件定义： faces 字典（south=front, north=back, east/west=side, up=top, down=bottom）
#   简写：("same", g) → 六面同一张；("basic", side, top, bottom) → 四面 side / top / bottom
# ═══════════════════════════════════════════════════════════════════════════
def same(g):
    return {k: g for k in ("south", "north", "east", "west", "up", "down")}


def basic(side, top, bottom):
    return {"south": side, "north": side, "east": side, "west": side, "up": top, "down": bottom}


def frontish(front, side, top, bottom, back=None):
    return {"south": front, "north": back or side, "east": side, "west": side, "up": top, "down": bottom}


def beam_faces(face):
    """2026-12-31 六面统一：龙门横梁六个面共用同一张面（用户「贴图修复成6个面相同的」）。"""
    return same(face)


PARTS = [
    ("plinth", "基座", "结构", "搪瓷基座：黄铜嵌线 + 发黑钢踢脚 + 钢顶台", basic(plinth_side(), plinth_top(), plinth_bottom())),
    ("cabinet", "柜体 / 墙板", "结构", "奶油搪瓷内凹面板 + 钢顶板", basic(cabinet_side(), cabinet_top(), cabinet_bottom())),
    ("shell", "重型壳（炉壳 / 腔壁）", "结构", "军绿搪瓷 + 腰部钢带 + 黄铜铆钉", basic(shell_side(), shell_top(), shell_bottom())),
    ("roof", "屋面盖", "结构", "搪瓷侧壁 + 黄铜线 + 钢顶检修盖", basic(roof_side(), roof_top(), roof_bottom())),
    ("post", "立柱", "结构", "奶油搪瓷柱身 + 两道竖槽", basic(post_side(), post_top(), post_bottom())),
    ("beam", "龙门横梁", "结构", "六面统一：工字梁侧面（beam_side 同一面，六面同贴图）", beam_faces(beam_side())),
    ("step", "前台阶", "结构", "钢踏面（防滑槽）+ 搪瓷立面 + 黄铜鼻线", basic(step_side(), step_top(), dark_plate())),
    ("door", "检修 / 装载门", "结构", "军绿门扇 + 玻璃观察窗 + 黄铜把手 + 散热槽", frontish(door_front(), door_side(), plate(STEEL), dark_plate())),
    ("win_blue", "蓝玻璃观察窗", "窗", "钢框 + 蓝玻璃（斜向反光）", basic(make_window(GBLUE), window_frame(), window_frame())),
    ("win_amber", "黄光观察窗", "窗", "钢框 + 琥珀/黄光玻璃", basic(make_window(GAMB), window_frame(), window_frame())),
    ("win_quartz", "石英炉窗", "窗", "钢框 + 石英玻璃（炉/高温）", basic(make_window(QUARTZ), window_frame(), window_frame())),
    ("vent", "排气罩", "通风", "军绿罩体 + 百叶 + 顶部排气口", basic(vent_side(), vent_top(), vent_bottom())),
    ("grille", "通风栅", "通风", "钢框 + 百叶格栅", basic(grille_side(), plate(SDARK, inner=False), dark_plate())),
    ("stage", "电动载台（卡盘）", "功能", "钢立柱 + 陶瓷卡盘 + 晶圆", basic(stage_side(), stage_top(), dark_plate())),
    ("platter", "转盘 / 抛光盘", "功能", "铸铁座 + 钢环 + 抛光垫 + 黄铜轴心", basic(platter_side(), platter_top(), dark_plate())),
    ("hotplate", "热台", "功能", "铸铁加热块 + 不锈钢台面", basic(hotplate_side(), hotplate_top(), dark_plate())),
    ("conveyor", "传送带", "功能", "两侧钢护栏 + 皮带齿纹 + 侧板黄铜线", {"south": conveyor_side(), "north": conveyor_side(), "east": conveyor_end(), "west": conveyor_end(), "up": conveyor_top(), "down": dark_plate()}),
    ("tank", "反应槽 / 电解液槽", "功能", "石墨槽体 + 黄铜槽沿 + 药液液面", basic(tank_side(), tank_top(), dark_plate())),
    ("electrode", "石墨电极", "功能", "石墨极板 + 铜排", basic(electrode_side(), electrode_top(), dark_plate())),
    ("crucible", "坩埚", "功能", "石墨坩埚 + 黄铜箍 + 熔体", basic(crucible_side(), crucible_top(), dark_plate())),
    ("press_head", "压机头 / 上模", "功能", "缸体 + 黄铜带 + 模具板", basic(press_head_side(), press_head_top(), press_head_bottom())),
    ("screen", "控制屏面板", "功能", "搪瓷面板 + 炭黑 CRT 屏 + 黄铜线", frontish(screen_front(), cream_panel(), plate(STEEL), dark_plate())),
    ("guard", "玻璃护罩", "功能", "钢框 + 蓝玻璃（反光）", basic(guard_side(), plate(STEEL, inner=False), dark_plate())),
    ("busbar", "母排 / 管路", "功能", "铜排 + 两端钢法兰", {"south": busbar_side(), "north": busbar_side(), "east": busbar_end(), "west": busbar_end(), "up": plate(SDARK, inner=False), "down": dark_plate()}),
]


def to_im(g):
    im = Image.new("RGB", (16, 16), (0, 0, 0))
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), tuple(int(g[y][x][i:i + 2], 16) for i in (1, 3, 5)))
    return im


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_scene(cubes, W=540, az=45.0, el=30.0, center=None, fit=None, margin=0.88):
    texs = []
    idx = {}

    def ti(im):
        k = id(im)
        if k not in idx:
            idx[k] = len(texs)
            texs.append(R.to_tex(im))
        return idx[k]

    elements = []
    for (frm, to, faces) in cubes:
        fs = {}
        for f, im in faces.items():
            fs[f] = {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(im), "rotation": 0}
        elements.append({"frm": list(frm), "to": list(to), "faces": fs})
    tris = R.model_tris(elements)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(24, 26, 30),
                    center=center, fit=fit, margin=margin)


def main():
    os.makedirs(TEXDIR, exist_ok=True)
    os.makedirs(VIEWDIR, exist_ok=True)
    cards = []
    imgs = {}
    for (pid, zh, cat, desc, faces) in PARTS:
        ims = {k: to_im(g) for k, g in faces.items()}
        # 存盘：front / side / top / back / bottom / end
        ims["south"].save(os.path.join(TEXDIR, pid + "_front.png"))
        ims["north"].save(os.path.join(TEXDIR, pid + "_back.png"))
        ims["east"].save(os.path.join(TEXDIR, pid + "_side.png"))
        if pid in ("beam", "conveyor", "busbar"):
            ims["east"].save(os.path.join(TEXDIR, pid + "_end.png"))
        ims["up"].save(os.path.join(TEXDIR, pid + "_top.png"))
        ims["down"].save(os.path.join(TEXDIR, pid + "_bottom.png"))
        # 3D
        im = render_scene([((0, 0, 0), (16, 16, 16), ims)], W=300, az=45.0, el=28.0,
                          center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16))
        im.save(os.path.join(VIEWDIR, pid + ".png"))
        imgs[pid] = ims
        cards.append("<div class='card'><div class='top'><b>%s</b><code>%s</code><span class='cat'>%s</span></div>"
                     "<img src='data:image/png;base64,%s'>"
                     "<div class='desc'>%s</div></div>" % (zh, pid, cat, b64(im), desc))
        print("%-12s %-2s" % (pid, cat))

    # ── 小样：3×3 立面（基座 | 柜体/窗/门 | 屋面）──
    f = lambda pid, face: imgs[pid][face]

    def cube(x0, y0, faces):
        return ((x0, y0, 0), (x0 + 16, y0 + 16, 16), faces)

    cubes = [
        cube(0, 0, imgs["plinth"]), cube(16, 0, imgs["plinth"]), cube(32, 0, imgs["plinth"]),
        cube(0, 16, imgs["cabinet"]), cube(16, 16, imgs["win_blue"]), cube(32, 16, imgs["door"]),
        cube(0, 32, imgs["roof"]), cube(16, 32, imgs["roof"]), cube(32, 32, imgs["roof"]),
    ]
    scene = render_scene(cubes, W=620, az=45.0, el=26.0, center=(24, 24, 8), fit=(0, 0, 0, 48, 48, 16))
    scene.save(os.path.join(VIEWDIR, "_scene.png"))

    # ── 功能件一排 ──
    func = ["stage", "platter", "hotplate", "conveyor", "tank", "electrode", "crucible", "press_head", "screen", "guard", "busbar"]
    fcubes = []
    for i, p in enumerate(func):
        r, c = divmod(i, 6)
        fcubes.append(((c * 16, 0, r * 16), (c * 16 + 16, 16, r * 16 + 16), imgs[p]))
    fscene = render_scene(fcubes, W=900, az=45.0, el=30.0, center=(48, 8, 16),
                          fit=(0, 0, 0, 96, 16, 32))
    fscene.save(os.path.join(VIEWDIR, "_scene_func.png"))

    css = """
:root{--bg:#0f1115;--panel:#171a20;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px}
.card .top{display:flex;align-items:baseline;gap:8px;margin-bottom:4px;flex-wrap:wrap}
.card .top b{font-size:15px}
.card .top code{font-size:11px;color:var(--dim)}
.card .top .cat{margin-left:auto;font-size:11px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:0 8px}
.card img{width:100%;display:block;border-radius:8px;background:#181b20}
.card .desc{font-size:12px;color:var(--dim);margin-top:6px}
.scene{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px;margin:12px 0}
.scene img{width:100%;display:block;border-radius:8px;background:#181b20}
.scene .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
@media(max-width:760px){.grid{grid-template-columns:1fr 1fr}}
"""
    out = ["<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           "<title>工法 · 第四代 · 通用件 v2（返工）</title><style>%s</style></head><body>" % css,
           "<header><div class='wrap'><h1>机械动力：工法 · 第四代（新开一系）· 通用件 v2（返工）</h1>"
           "<div class='sub'>2026-12-24 · B 方向（1970s 搪瓷）· 24 件 · 每件 = 一整块 16×16×16 方块、六面各自手绘 16×16 贴图"
           " · 不拉伸贴图 / 无随机噪点 · 只读预览（未动 src / 未构建）</div></div></header>",
           "<div class='wrap'>",
           "<h2>一、返工口径</h2><div class='principles'>"
           "<div class='pr'><b>不拉伸贴图</b>：每件是 16×16×16 完整立方体；正面/侧面/顶面/底面分开画，每面一整张 16×16 像素画。</div>"
           "<div class='pr'><b>无噪点</b>：干净平涂 + 1px 描边/高光/暗边；不做随机颗粒，不做 0.2–0.4px 的细碎盒子。</div>"
           "<div class='pr'><b>符合 MC 游戏性</b>：每件都是一块标准方块（像 Create 机壳/机器方块），能正常放下、堆叠、朝向旋转；"
           "开放结构由留空气格实现，不靠细碎模型。</div>"
           "<div class='pr'><b>风格</b>：B · 1970s 搪瓷（奶油/军绿搪瓷、拉丝钢、黄铜、烧橙、蓝玻璃），与统一中控台同一套画法。</div>"
           "</div>",
           "<h2>二、小样：3×3 立面（基座 / 柜体·窗·门 / 屋面）</h2>"
           "<div class='scene'><div class='lab'>基座 ×3 ｜ 柜体 · 蓝窗 · 装载门 ｜ 屋面 ×3</div>"
           "<img src='data:image/png;base64,%s'></div>" % b64(scene),
           "<h2>三、功能件一排</h2>"
           "<div class='scene'><div class='lab'>电动载台 · 转盘 · 热台 · 传送带 · 反应槽 · 石墨电极 · 坩埚 · 压机头 · 控制屏 · 玻璃护罩 · 母排</div>"
           "<img src='data:image/png;base64,%s'></div>" % b64(fscene),
           "<h2>四、24 件方块</h2><div class='grid'>%s</div>" % "".join(cards),
           "<h2>五、下一步</h2><div class='principles'>"
           "<div class='pr'><b>第四步</b>：23 个工艺核心（一台一个专属模型）——把「一台一形」的签名补回来。</div>"
           "<div class='pr'><b>第五步</b>：逐台机器用新通用件 + 新核心 + 统一中控台重排 / 审计 / 实机。</div>"
           "</div></div></body></html>"]
    html = "\n".join(out)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", os.path.join(OUT, "index.html"), len(html), "bytes")


if __name__ == "__main__":
    main()
