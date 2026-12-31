# -*- coding: utf-8 -*-
"""s08：深冷空分塔 / 合成氨塔 / 蒸汽重整炉 —— 减法重绘 16×16 中控台五面像素画。

约束：每面 3–7 色（body/edge/brass/dark + 1–2 字面色）、无孤立像素、
只用 flat / simple_win / big_dial / simple_vent / simple_pipe_h/v 与底层原语。
"""
from console_term_lib import *
import math

# ── 本组字面色（亮部均 ≤238）──
BRICK = "#9e5230"   # 耐火砖


# ══════════════════════════════════════════════════════════════════════
# 1) cryo_air_tower —— 深冷空分塔（深冷精馏分离 O₂/N₂/Ar）
# ══════════════════════════════════════════════════════════════════════
def _cryo_front(c):
    c.flat()
    # 大深冷塔剖面窗（内区 2..7, 2..13）
    c.simple_win(1, 1, 8, 14, rim="brass", cavity="dark")
    # 2 层 2px 粗塔板
    c.rect(2, 4, 7, 5, "brass")
    c.rect(2, 7, 7, 8, "brass")
    # 白色冷霜大块（角部）
    c.rect(2, 2, 4, 3, WHITE)
    # 蓝色液氧大块（底部）
    c.rect(2, 10, 7, 13, BLUE)
    # 右侧大低温表（指针偏左上 ≈ -190℃）
    c.big_dial(12, 7, 3.3, 285, rim="brass", face="dark", needle=WHITE)


def _cryo_side(c):
    c.flat()
    # 3px 粗冷媒立管
    c.simple_pipe_v(5, 1, 14, c=BLUE, w=3)
    # 2 道白色结霜环（2px 粗，跨出管身）
    c.rect(4, 4, 8, 5, WHITE)
    c.rect(4, 10, 8, 11, WHITE)


def _cryo_top(c):
    c.flat()
    # 大冷凝帽：同心粗环（黄铜外环 / 深槽 / 液氧蓝环 / 白霜芯）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 7)
            if d <= 6.5:
                c.px(x, y, "brass")
            if d <= 4.6:
                c.px(x, y, "dark")
            if d <= 3.0:
                c.px(x, y, BLUE)
            if d <= 1.5:
                c.px(x, y, WHITE)


def _cryo_back(c):
    c.flat()
    # 大百叶（3 道 2px 粗横条）
    c.simple_vent(2, 2, 13, 9, c="dark", gap=1)
    # 铭牌块
    c.box(2, 10, 13, 13, "brass", "dark")


def _cryo_bottom(c):
    c.flat()
    # 大底座钢板
    c.rect(2, 3, 13, 12, "brass")
    # 排水圆口（深环 + 蓝水芯）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 4.0:
                c.px(x, y, "dark")
            if d <= 2.4:
                c.px(x, y, BLUE)


# ══════════════════════════════════════════════════════════════════════
# 2) ammonia_synthesis_tower —— 合成氨塔（高压触媒合成 NH₃）
# ══════════════════════════════════════════════════════════════════════
def _ammonia_front(c):
    c.flat()
    # 大合成塔剖面窗（内区 2..7, 2..13）
    c.simple_win(1, 1, 8, 14, rim="brass", cavity="dark")
    # 触媒层粗格（横 2 道 + 竖 1 道，均 2px 粗）
    c.rect(2, 3, 7, 4, "brass")
    c.rect(2, 7, 7, 8, "brass")
    c.rect(4, 2, 5, 9, "brass")
    # 绿色氨液大块（底部）
    c.rect(2, 10, 7, 13, GREEN)
    # 右侧大高压表
    c.big_dial(12, 7, 3.3, 105, rim="brass", face="dark", needle=AMBER)


def _ammonia_side(c):
    c.flat()
    # 3px 粗蛇形盘管（3 程 3 弯）
    c.simple_pipe_h(1, 2, 12, c="brass", w=3)     # 上程 rows 1..3
    c.simple_pipe_v(10, 1, 8, c="brass", w=3)     # 右回弯 cols 10..12
    c.simple_pipe_h(6, 2, 12, c="brass", w=3)     # 中程 rows 6..8
    c.simple_pipe_v(2, 6, 13, c="brass", w=3)     # 左回弯 cols 2..4
    c.simple_pipe_h(11, 2, 12, c="brass", w=3)    # 下程 rows 11..13


def _ammonia_top(c):
    c.flat()
    # 大塔帽圆法兰（同心：黄铜外环 / 深槽 / 黄铜芯）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 6, y - 8)
            if d <= 5.2:
                c.px(x, y, "brass")
            if d <= 3.4:
                c.px(x, y, "dark")
            if d <= 1.6:
                c.px(x, y, "brass")
    # 粗放空阀（4×4 黄铜阀体 + 2×2 深阀芯）
    c.rect(11, 1, 14, 4, "brass")
    c.rect(12, 2, 13, 3, "dark")


def _ammonia_back(c):
    c.flat()
    # 大圆放空口（黄铜法兰 + 深孔）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 5)
            if d <= 3.7:
                c.px(x, y, "brass")
            if d <= 2.2:
                c.px(x, y, "dark")
    # 铭牌块
    c.box(2, 10, 13, 13, "brass", "dark")


def _ammonia_bottom(c):
    c.flat()
    # 大裙座圆（深盘 / 黄铜环 / 深孔）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 7)
            if d <= 6.4:
                c.px(x, y, "dark")
            if d <= 4.6:
                c.px(x, y, "brass")
            if d <= 2.4:
                c.px(x, y, "dark")
    # 4 个锚栓块（2×2 黄铜，四角）
    for (bx, by) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(bx, by, bx + 1, by + 1, "brass")


# ══════════════════════════════════════════════════════════════════════
# 3) steam_reformer —— 蒸汽重整炉（CH₄ + H₂O → CO + H₂）
# ══════════════════════════════════════════════════════════════════════
def _steam_front(c):
    c.flat()
    # 大炉管窗（内区 2..11, 2..13）
    c.simple_win(1, 1, 12, 14, rim="brass", cavity="dark")
    # 顶部集管（2px 粗）
    c.rect(2, 2, 11, 3, "brass")
    # 3 根 2px 粗炉管（管间留 2px 深腔缝）
    for tx in (2, 6, 10):
        c.rect(tx, 4, tx + 1, 10, "brass")
    # 橙黄火焰大块（底部）
    c.rect(2, 11, 11, 13, ORANGE)
    c.rect(4, 12, 9, 13, GOLD)
    # 右侧 3px 粗蒸汽流量计粗管 + 浮子
    c.simple_pipe_v(13, 0, 15, c="brass", w=3)
    c.rect(13, 4, 15, 9, "dark")
    c.rect(13, 8, 15, 9, GOLD)


def _steam_side(c):
    c.flat()
    # 3px 粗蒸汽管（水平）
    c.simple_pipe_h(9, 2, 13, c="brass", w=3)
    # 大手轮圆（黄铜轮环 + 深色轮毂）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 10, y - 5)
            if d <= 3.5:
                c.px(x, y, "brass")
            if d <= 1.5:
                c.px(x, y, "dark")


def _steam_top(c):
    c.flat()
    # 大烟道方口（黄铜厚口 / 深烟道 / 橙色炉火芯）
    c.rect(1, 1, 14, 14, "brass")
    c.rect(3, 3, 12, 12, "dark")
    c.rect(6, 6, 9, 9, ORANGE)


def _steam_back(c):
    c.flat()
    # 粗烟气管（L 形，3px 粗）
    c.simple_pipe_h(2, 1, 14, c="brass", w=3)
    c.simple_pipe_v(2, 2, 8, c="brass", w=3)
    # 大百叶（3 道 2px 粗横条）
    c.simple_vent(6, 6, 13, 13, c="dark", gap=1)


def _steam_bottom(c):
    c.flat()
    # 大块错缝耐火砖
    c.rect(2, 2, 13, 13, BRICK)
    # 2px 粗水平灰缝
    c.rect(2, 5, 13, 6, "dark")
    c.rect(2, 9, 13, 10, "dark")
    # 2px 粗错缝竖灰缝
    c.rect(5, 2, 6, 4, "dark")
    c.rect(9, 7, 10, 8, "dark")
    c.rect(5, 11, 6, 13, "dark")


DESIGNS = {
    "cryo_air_tower": {
        "desc": "深冷空分塔：深冷精馏分离 O₂/N₂/Ar",
        "front": _cryo_front,
        "side": _cryo_side,
        "top": _cryo_top,
        "back": _cryo_back,
        "bottom": _cryo_bottom,
    },
    "ammonia_synthesis_tower": {
        "desc": "合成氨塔：高压触媒合成 NH₃",
        "front": _ammonia_front,
        "side": _ammonia_side,
        "top": _ammonia_top,
        "back": _ammonia_back,
        "bottom": _ammonia_bottom,
    },
    "steam_reformer": {
        "desc": "蒸汽重整炉：甲烷水蒸气重整制合成气",
        "front": _steam_front,
        "side": _steam_side,
        "top": _steam_top,
        "back": _steam_back,
        "bottom": _steam_bottom,
    },
}
