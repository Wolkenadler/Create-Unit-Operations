# -*- coding: utf-8 -*-
"""S11：冶金前三台（减法重绘版，16×16 五面逐像素）。

  roasting_kiln        front 倾斜回转窑剖面窗（粗窑体 + 橙黄火焰大块 + 料层粗带）/ 右大窑温表
                       side  大齿圈圆 + 大进料罩块
                       top   大排烟筒同心粗环
                       back  大驱动电机圆 + 粗百叶
                       bottom 2 个大托轮圆 + 粗横梁
  melting_furnace      front 大熔流窗（坩埚大块 + 3px 粗熔流 + 铸模大块）/ 右大温度表
                       side  3px 粗燃气管 + 大燃烧器火口块
                       top   大烟囱圆
                       back  大百叶 + 铭牌块
                       bottom 大块耐火砖 + 出铁口圆
  vacuum_arc_furnace   front 大真空电弧窗（粗电极柱 + 蓝白弧光大块 + 坩埚熔池大块）/ 右大真空表
                       side  大真空泵圆 + 3px 粗红电缆
                       top   粗真空管 + 电极进给杆
                       back  大真空法兰圆 + 百叶
                       bottom 大冷却水汇流排（粗管 + 2 支管）

约束：每面 3–7 色（body/edge/brass/dark + 1–2 字面色）、无孤立像素。
"""
import math

from console_term_lib import *

# 字面色（全部通道 ≤ 238）
BRICK = "#a85a3c"


# ────────────────────────────── 焙烧回转窑 ──────────────────────────────
def _rk_front(c):
    c.flat()
    c.simple_win(1, 1, 9, 14, rim="brass", cavity="dark")     # 内区 x2..8, y2..13
    # 粗倾斜窑体：45° 粗带（壳 2px + 料层 2px）
    for i, x in enumerate(range(2, 9)):
        yc = 11 - i
        c.rect(x, yc - 1, x, yc, "body")
        c.rect(x, yc + 1, x, yc + 2, "brass")
    # 橙黄火焰大块 + 亮芯
    c.rect(6, 10, 8, 13, ORANGE)
    c.rect(8, 8, 8, 9, ORANGE)
    c.rect(7, 9, 7, 9, ORANGE)
    c.rect(7, 11, 7, 12, AMBER)
    # 右侧大窑温表
    c.big_dial(12, 5, 3.5, 60, rim="brass", face="dark", needle=AMBER)


def _rk_side(c):
    c.flat()
    # 大齿圈圆
    cx, cy, r = 5, 9, 4.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= r + 0.35:
                c.px(x, y, "brass" if d > r - 0.95 else "dark")
    c.rect(cx, cy, cx + 1, cy + 1, "brass")                   # 轮毂 2×2
    # 大进料罩块
    c.rect(11, 1, 14, 6, "brass")
    c.rect(12, 2, 13, 5, "dark")


def _rk_top(c):
    c.flat()
    # 大排烟筒：同心粗环
    cx, cy = 8, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 6.35:
                if d > 4.6:
                    c.px(x, y, "brass")
                elif d > 3.2:
                    c.px(x, y, "dark")
                elif d > 1.9:
                    c.px(x, y, "brass")
                else:
                    c.px(x, y, "dark")


def _rk_back(c):
    c.flat()
    # 大驱动电机圆（横向轴杆）
    c.big_dial(5, 8, 4, 90, rim="brass", face="dark", needle="brass")
    # 大百叶
    c.simple_vent(10, 2, 14, 13, c="dark", gap=1)


def _rk_bottom(c):
    c.flat()
    # 粗横梁
    c.simple_pipe_h(8, 1, 14, c="brass", w=3)
    # 2 个大托轮圆
    for cx in (4, 11):
        c.big_dial(cx, 5, 3.5, 90, rim="brass", face="dark", needle="brass")


# ────────────────────────────── 熔铸炉 ──────────────────────────────────
def _mf_front(c):
    c.flat()
    c.simple_win(1, 1, 9, 14, rim="brass", cavity="dark")     # 内区 x2..8, y2..13
    # 坩埚大块
    c.rect(3, 2, 7, 5, "brass")
    c.rect(4, 3, 6, 4, "dark")
    # 3px 粗亮橙熔流
    c.simple_pipe_v(5, 5, 10, c=ORANGE, w=3)
    # 铸模大块 + 模内熔池
    c.rect(2, 11, 8, 13, "body")
    c.rect(4, 11, 7, 11, ORANGE)
    # 右侧大温度表
    c.big_dial(12, 5, 3.5, 90, rim="brass", face="dark", needle=ORANGE)


def _mf_side(c):
    c.flat()
    # 3px 粗燃气管
    c.simple_pipe_h(2, 1, 14, c="brass", w=3)
    # 大燃烧器火口块
    c.rect(4, 5, 11, 13, "brass")
    c.rect(5, 6, 10, 12, "dark")
    c.rect(6, 8, 9, 11, ORANGE)


def _mf_top(c):
    c.flat()
    # 大烟囱圆
    cx, cy = 8, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 5.85:
                c.px(x, y, "brass" if d > 3.8 else "dark")


def _mf_back(c):
    c.flat()
    # 大百叶
    c.simple_vent(1, 1, 8, 14, c="dark", gap=1)
    # 铭牌块
    c.rect(10, 3, 14, 9, "brass")
    c.rect(11, 4, 13, 8, "dark")


def _mf_bottom(c):
    c.flat()
    # 大块耐火砖 + 灰缝
    c.rect(1, 1, 14, 14, BRICK)
    c.hline(1, 14, 7, "dark")
    c.vline(7, 1, 6, "dark")
    c.vline(12, 8, 14, "dark")
    # 出铁口圆
    c.big_dial(7, 11, 3.5, 90, rim="brass", face="dark", needle="brass")


# ────────────────────────────── 真空电弧炉 ──────────────────────────────
def _va_front(c):
    c.flat()
    c.simple_win(1, 1, 9, 14, rim="brass", cavity="dark")     # 内区 x2..8, y2..13
    # 粗电极柱
    c.simple_pipe_v(4, 2, 7, c="body", w=3)
    # 蓝白弧光大块
    c.rect(3, 8, 7, 10, ARC)
    # 坩埚熔池大块
    c.rect(2, 11, 8, 13, "brass")
    c.rect(3, 11, 7, 13, ORANGE)
    # 右侧大真空表
    c.big_dial(12, 5, 3.5, 150, rim="brass", face="dark", needle=ARC)


def _va_side(c):
    c.flat()
    # 大真空泵圆
    c.big_dial(6, 6, 4, 135, rim="brass", face="dark", needle=RED)
    # 3px 粗红电缆
    c.simple_pipe_h(11, 1, 14, c=RED, w=3)


def _va_top(c):
    c.flat()
    # 粗真空管
    c.simple_pipe_h(2, 1, 14, c="brass", w=3)
    # 电极进给杆
    c.simple_pipe_v(6, 5, 14, c="dark", w=3)


def _va_back(c):
    c.flat()
    # 大真空法兰圆（同心：外缘 / 密封槽 / 盘心）
    cx, cy = 5, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 4.35:
                if d > 3.0:
                    c.px(x, y, "brass")
                elif d > 1.9:
                    c.px(x, y, "dark")
                else:
                    c.px(x, y, "brass")
    # 百叶
    c.simple_vent(10, 2, 14, 13, c="dark", gap=1)


def _va_bottom(c):
    c.flat()
    # 大冷却水汇流排：粗主管 + 2 支管 + 法兰口
    c.simple_pipe_h(11, 1, 14, c=CYAN, w=3)
    c.simple_pipe_v(2, 3, 13, c=CYAN, w=3)
    c.simple_pipe_v(11, 3, 13, c=CYAN, w=3)
    c.rect(2, 1, 4, 2, "brass")
    c.rect(11, 1, 13, 2, "brass")


DESIGNS = {
    "roasting_kiln": {
        "desc": "焙烧回转窑中控台（减法）：倾斜窑剖面窗+窑温表 / 齿圈+进料罩 / 排烟筒 / 电机+百叶 / 托轮+横梁",
        "front": _rk_front,
        "side": _rk_side,
        "top": _rk_top,
        "back": _rk_back,
        "bottom": _rk_bottom,
    },
    "melting_furnace": {
        "desc": "熔铸炉中控台（减法）：坩埚熔流窗+温度表 / 燃气管+燃烧器 / 烟囱 / 百叶+铭牌 / 耐火砖+出铁口",
        "front": _mf_front,
        "side": _mf_side,
        "top": _mf_top,
        "back": _mf_back,
        "bottom": _mf_bottom,
    },
    "vacuum_arc_furnace": {
        "desc": "真空电弧炉中控台（减法）：电极弧光窗+真空表 / 真空泵+红电缆 / 真空管+进给杆 / 法兰+百叶 / 冷却水汇流排",
        "front": _va_front,
        "side": _va_side,
        "top": _va_top,
        "back": _va_back,
        "bottom": _va_bottom,
    },
}
