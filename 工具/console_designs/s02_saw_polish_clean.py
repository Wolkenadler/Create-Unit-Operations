# -*- coding: utf-8 -*-
"""s02 减法重绘：wafer_saw / polisher / clean_station 中控台（16×16×5 面）。

约束：每面 3–7 色（body/edge/brass/dark + 至多 2 个字面色），无孤立像素。
只用简化元件：flat / simple_win / big_dial / simple_bar / simple_vent /
simple_stripes / simple_pipe_h / simple_pipe_v 及底层 rect/frame/px。
"""
import math

from console_term_lib import *


def _disc(c, cx, cy, r, col):
    """单色实心大圆（按像素中心距离填充）。"""
    for y in range(16):
        for x in range(16):
            if math.hypot(x - cx, y - cy) <= r:
                c.px(x, y, col)


# ══════════════════════════════════════════════════════════════════════════
# wafer_saw 圆锯片切片/划片机
# ══════════════════════════════════════════════════════════════════════════

def _wafer_saw_front(c):
    c.flat()
    # 左侧观察窗（外 9×11）：黄铜框 + 深腔
    c.simple_win(1, 1, 9, 11)
    # 大圆锯片（单色大圆 + 4 向粗锯齿块）
    _disc(c, 5, 6, 2.7, STEEL_HI)
    c.rect(4, 2, 5, 3, STEEL_HI)      # 上齿
    c.rect(4, 9, 5, 10, STEEL_HI)     # 下齿
    c.rect(2, 5, 3, 6, STEEL_HI)      # 左齿
    c.rect(7, 5, 8, 6, STEEL_HI)      # 右齿
    # 一条粗青色冷却液线（2px 粗斜阶，自窗顶浇向锯片）
    c.rect(6, 2, 7, 3, CYAN)
    c.rect(5, 3, 6, 4, CYAN)
    # 右侧大转速表（钢青指针）
    c.big_dial(12, 4, 3.6, 60, rim="brass", face="dark", needle=CYAN)
    # 右下转速粗条（配件）
    c.simple_bar(10, 10, 14, 13, 0.65, CYAN)


def _wafer_saw_side(c):
    c.flat()
    # 大散热面板（深腔）
    c.box(1, 2, 14, 13, "dark", "edge")
    # 4 条 2px 粗黄铜散热鳍
    for fx in (2, 5, 8, 11):
        c.rect(fx, 3, fx + 1, 12, "brass")


def _wafer_saw_top(c):
    c.flat()
    # 大护罩拱形块（阶梯收窄的黄铜拱壳）
    for (y, xa, xb) in ((2, 6, 9), (3, 5, 10), (4, 4, 11), (5, 3, 12),
                        (6, 2, 13), (7, 2, 13), (8, 2, 13), (9, 2, 13),
                        (10, 2, 13), (11, 2, 13)):
        c.hline(xa, xb, y, "brass")
    # 护罩下方深色槽口
    c.rect(5, 7, 10, 11, "dark")
    # 槽内露出的锯片块（钢）
    c.rect(6, 9, 9, 11, STEEL_HI)


def _wafer_saw_back(c):
    c.flat()
    # 大冷却液箱矩形（黄铜框 + 深腔）
    c.box(2, 2, 13, 13, "dark", "brass")
    # 液位大块（青色）
    c.rect(4, 7, 11, 11, CYAN)


def _wafer_saw_bottom(c):
    c.flat()
    # 大接液盘（黄铜框 + 深盘）
    c.box(2, 3, 13, 12, "dark", "brass")
    # 积液大块（青色）
    c.rect(5, 7, 10, 10, CYAN)
    # 四角橡胶脚块（2×2）
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, "dark")


# ══════════════════════════════════════════════════════════════════════════
# polisher 抛光机
# ══════════════════════════════════════════════════════════════════════════

def _polisher_front(c):
    c.flat()
    # 左上大圆形抛光盘窗（外 9×9）
    c.simple_win(1, 1, 9, 9)
    # 粗浆料环（琥珀大圆）
    _disc(c, 5, 5, 3.4, AMBER)
    # 抛光盘（钢大圆）
    _disc(c, 5, 5, 2.1, STEEL_HI)
    # 右下大压力表（r≈3.5）
    c.big_dial(11.5, 11.5, 3.5, 120, rim="brass", face="dark", needle=AMBER)
    # 左下浆料液位粗条（配件）
    c.simple_bar(2, 11, 6, 14, 0.6, AMBER)


def _polisher_side(c):
    c.flat()
    # 大浆料桶（粗桶身）
    c.rect(3, 2, 12, 13, "dark")
    # 2 道铜箍（2px 粗，略宽于桶身）
    c.rect(2, 4, 13, 5, "brass")
    c.rect(2, 10, 13, 11, "brass")
    # 桶身浆料液位块（琥珀）
    c.rect(5, 7, 10, 8, AMBER)


def _polisher_top(c):
    c.flat()
    # 左大电机圆盘（黄铜外圈 + 钢盖 + 2×2 轴心）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 5.5, y - 7.5)
            if d <= 4.6:
                c.px(x, y, "brass" if d > 3.4 else STEEL_HI)
    c.rect(5, 7, 6, 8, "dark")
    # 右直滴管块（3px 粗黄铜竖管 + 深色喷嘴）
    c.simple_pipe_v(12, 1, 7, "brass", w=3)
    c.rect(11, 8, 14, 9, "dark")
    # 浆料滴流 + 底部积液块（琥珀）
    c.rect(12, 10, 13, 12, AMBER)
    c.rect(11, 13, 14, 14, AMBER)


def _polisher_back(c):
    c.flat()
    # 大百叶（粗黄铜横条）
    c.simple_vent(2, 2, 13, 13, c="brass", gap=1)


def _polisher_bottom(c):
    c.flat()
    # 大排液圆盘（黄铜外盘 + 深色内环）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 5.0:
                c.px(x, y, "brass" if d > 3.6 else "dark")
    # 盘心残液块（琥珀）
    c.rect(7, 7, 8, 8, AMBER)
    # 四角减震脚块（2×2）
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, "dark")


# ══════════════════════════════════════════════════════════════════════════
# clean_station 清洗站
# ══════════════════════════════════════════════════════════════════════════

def _clean_station_front(c):
    c.flat()
    # 大水槽窗（外 9×11）
    c.simple_win(1, 1, 9, 11)
    # 液体大块（青色）
    c.rect(2, 6, 8, 10, CYAN)
    # 浸没晶圆大块（白，4×4）
    c.rect(4, 7, 7, 10, WHITE)
    # 2 个大泡（2×2）
    c.rect(2, 6, 3, 7, WHITE)
    c.rect(2, 9, 3, 10, WHITE)
    # 右侧粗液位管（深色管身 + 黄铜上下帽 + 青色液柱）
    c.rect(11, 2, 14, 13, "dark")
    c.rect(11, 2, 14, 3, "brass")
    c.rect(11, 12, 14, 13, "brass")
    c.rect(12, 7, 13, 11, CYAN)


def _clean_station_side(c):
    c.flat()
    # 3px 粗水管（青色横贯）
    c.simple_pipe_h(2, 0, 15, CYAN, w=3)
    # 大手轮：黄铜外圈 + 深色内盘
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 9.5)
            if d <= 4.6:
                c.px(x, y, "brass" if d > 3.3 else "dark")
    # 2px 粗十字轮辐（黄铜）
    c.rect(7, 5, 8, 14, "brass")
    c.rect(3, 9, 12, 10, "brass")


def _clean_station_top(c):
    c.flat()
    # 两个大滤罐圆（黄铜外圈 + 深色盖 + 2×2 中心螺栓）
    for cx in (4, 11):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - 7.5)
                if d <= 4.0:
                    c.px(x, y, "brass" if d > 2.7 else "dark")
        c.rect(cx - 1, 7, cx, 8, "brass")


def _clean_station_back(c):
    c.flat()
    # 粗进水管（青色竖管，3px）
    c.simple_pipe_v(2, 0, 15, CYAN, w=3)
    # 粗出水管（黄铜竖管，3px）
    c.simple_pipe_v(11, 0, 15, "brass", w=3)
    # 中段连通横管（深色，2px 粗）
    c.simple_pipe_h(6, 3, 12, "dark", w=2)


def _clean_station_bottom(c):
    c.flat()
    # 大漏水栅：深色凹槽 + 4 道 2px 粗黄铜栅条
    c.box(2, 1, 13, 14, "dark", "edge")
    c.simple_vent(3, 2, 12, 13, c="brass", gap=1)


DESIGNS = {
    "wafer_saw": {
        "desc": "圆锯片切片/划片",
        "front": _wafer_saw_front,
        "side": _wafer_saw_side,
        "top": _wafer_saw_top,
        "back": _wafer_saw_back,
        "bottom": _wafer_saw_bottom,
    },
    "polisher": {
        "desc": "抛光机",
        "front": _polisher_front,
        "side": _polisher_side,
        "top": _polisher_top,
        "back": _polisher_back,
        "bottom": _polisher_bottom,
    },
    "clean_station": {
        "desc": "清洗站",
        "front": _clean_station_front,
        "side": _clean_station_side,
        "top": _clean_station_top,
        "back": _clean_station_back,
        "bottom": _clean_station_bottom,
    },
}
