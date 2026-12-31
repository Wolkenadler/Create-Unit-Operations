# -*- coding: utf-8 -*-
"""s01 减法重绘：arc_furnace / zone_refiner / crystal_puller 中控台（16×16×5 面）。

约束：每面 3–7 色（body/edge/brass/dark + 至多 2 个字面色），无孤立像素。
只用简化元件：flat / simple_win / big_dial / simple_bar / simple_vent /
simple_stripes / simple_pipe_h / simple_pipe_v 及底层 rect/frame/px。
"""
import math

from console_term_lib import *


# ══════════════════════════════════════════════════════════════════════════
# arc_furnace 电弧炉：石墨电极电弧熔化硅料/金属
# ══════════════════════════════════════════════════════════════════════════

def _arc_furnace_front(c):
    c.flat()
    # 左侧大观察窗（外 9×12，黄铜框 + 深腔）
    c.simple_win(1, 1, 9, 12)
    # 两根粗电极（2px 宽黄铜柱，自上垂下）
    c.rect(3, 2, 4, 4, "brass")
    c.rect(6, 2, 7, 4, "brass")
    # 粗锯齿电弧（2px 宽折线，连接电极与熔池）
    c.rect(4, 5, 5, 5, ARC)
    c.rect(5, 6, 6, 6, ARC)
    c.rect(6, 7, 7, 7, ARC)
    # 底部橙色熔池大块
    c.rect(2, 8, 8, 10, ORANGE)
    # 右侧大电流表（r≈3.2，指针偏右）
    c.big_dial(12.5, 5, 3.4, 45, rim="brass", face="dark", needle=ORANGE)
    # 右下电流粗条（配件）
    c.simple_bar(10, 10, 14, 13, 0.65, ORANGE)


def _arc_furnace_side(c):
    c.flat()
    # 两根 3px 粗电缆（竖直贯穿）
    c.simple_pipe_v(2, 0, 15, COPPER, w=3)
    c.simple_pipe_v(11, 0, 15, COPPER, w=3)
    # 一条横向铜排跨接两条电缆
    c.simple_pipe_h(6, 0, 15, "brass", w=3)


def _arc_furnace_top(c):
    c.flat()
    # 大方形烟囱口（黄铜方框 + 深腔 + 内唇）
    c.simple_win(2, 2, 13, 13, rim="brass", cavity="dark")
    c.frame(5, 5, 10, 10, "brass")


def _arc_furnace_back(c):
    c.flat()
    # 顶部粗警示条
    c.simple_stripes(1, 1, 14, 4, AMBER, "dark", band=2)
    # 大百叶
    c.simple_vent(2, 6, 13, 13, c="dark", gap=1)


def _arc_furnace_bottom(c):
    c.flat()
    # 大排渣栅块（黄铜外框 + 深槽 + 两根粗栅条）
    c.simple_win(2, 3, 13, 12, rim="brass", cavity="dark")
    c.rect(5, 4, 6, 11, "brass")
    c.rect(9, 4, 10, 11, "brass")


# ══════════════════════════════════════════════════════════════════════════
# zone_refiner 区域熔炼炉：加热环横移提纯硅锭
# ══════════════════════════════════════════════════════════════════════════

def _zone_refiner_front(c):
    c.flat()
    # 左侧大横窗（外 9×10）
    c.simple_win(1, 3, 9, 12, rim="brass", cavity="dark")
    # 粗橙色加热环（上下两道粗带）
    c.rect(2, 4, 8, 5, ORANGE)
    c.rect(2, 10, 8, 11, ORANGE)
    # 横躺硅锭大条（银白）
    c.rect(3, 6, 7, 9, WHITE)
    # 右侧大温度表（r≈3.2）
    c.big_dial(12.5, 5, 3.4, 45, rim="brass", face="dark", needle=ORANGE)


def _zone_refiner_top(c):
    c.flat()
    # 3 道粗铜加热环（横向 3px 铜条 + 两端黄铜端块）
    for y in (2, 6, 10):
        c.rect(3, y, 12, y + 2, COPPER)
        c.rect(1, y, 2, y + 2, "brass")
        c.rect(13, y, 14, y + 2, "brass")


def _zone_refiner_side(c):
    c.flat()
    # 2 条粗铜母排
    c.simple_pipe_h(2, 0, 15, COPPER, w=3)
    c.simple_pipe_h(11, 0, 15, COPPER, w=3)
    # 2 个陶瓷绝缘子大块
    c.rect(3, 6, 6, 9, WHITE)
    c.rect(9, 6, 12, 9, WHITE)


def _zone_refiner_back(c):
    c.flat()
    # 大圆形风扇：黄铜外圈 + 深色内盘
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.4:
                c.px(x, y, "brass" if d > 5.5 else "dark")
    # 两片大叶片 + 轮毂（钢灰）
    c.rect(6, 3, 9, 5, STEEL_HI)
    c.rect(6, 10, 9, 12, STEEL_HI)
    c.rect(7, 7, 8, 8, STEEL_HI)


def _zone_refiner_bottom(c):
    c.flat()
    # 大块错缝耐火砖（ORANGE_D 砖块，body 作砖缝）
    c.rect(1, 1, 6, 3, ORANGE_D)
    c.rect(8, 1, 14, 3, ORANGE_D)
    c.rect(1, 5, 3, 7, ORANGE_D)
    c.rect(5, 5, 10, 7, ORANGE_D)
    c.rect(12, 5, 14, 7, ORANGE_D)
    c.rect(1, 9, 6, 11, ORANGE_D)
    c.rect(8, 9, 14, 11, ORANGE_D)
    c.rect(1, 13, 6, 14, ORANGE_D)
    c.rect(8, 13, 14, 14, ORANGE_D)


# ══════════════════════════════════════════════════════════════════════════
# crystal_puller 直拉单晶炉：籽晶提拉晶棒
# ══════════════════════════════════════════════════════════════════════════

def _crystal_puller_front(c):
    c.flat()
    # 高窄大晶棒窗（外 7×13）
    c.simple_win(1, 1, 7, 13, rim="brass", cavity="dark")
    # 银白晶棒大条（3px 粗）
    c.rect(3, 3, 5, 9, WHITE)
    # 底部橙色熔液块
    c.rect(2, 10, 6, 12, ORANGE)
    # 右侧大提拉表（r≈3.2）
    c.big_dial(11.5, 5, 3.4, 45, rim="brass", face="dark", needle=ORANGE)
    # 右下提拉粗条（配件）
    c.simple_bar(9, 10, 14, 13, 0.6, ORANGE)


def _crystal_puller_side(c):
    c.flat()
    # 大滑轮圆：黄铜外圈 + 深色内盘
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 5.5)
            if d <= 5.1:
                c.px(x, y, "brass" if d > 4.2 else "dark")
    # 轮毂（2×2 钢灰）
    c.rect(7, 5, 8, 6, STEEL_HI)
    # 粗钢索（2px 竖线，自滑轮底部垂下）
    c.rect(7, 11, 8, 14, STEEL_HI)


def _crystal_puller_top(c):
    c.flat()
    # 大绞盘鼓矩形（黄铜鼓身 + 两端深色法兰）
    c.rect(2, 4, 13, 10, "brass")
    c.rect(2, 4, 3, 10, "dark")
    c.rect(12, 4, 13, 10, "dark")
    # 籽晶杆（2px 钢灰竖杆贯穿鼓心）
    c.rect(7, 0, 8, 15, STEEL_HI)


def _crystal_puller_back(c):
    c.flat()
    # 大百叶
    c.simple_vent(2, 1, 13, 8, c="dark", gap=1)
    # 底部粗警示条
    c.simple_stripes(1, 9, 14, 14, AMBER, "dark", band=2)


def _crystal_puller_bottom(c):
    c.flat()
    # 大陶瓷环底座（同心粗环：白 / 深 / 白 / 深）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.4:
                if d > 5.2:
                    c.px(x, y, WHITE)
                elif d > 3.3:
                    c.px(x, y, "dark")
                elif d > 1.5:
                    c.px(x, y, WHITE)
                else:
                    c.px(x, y, "dark")


DESIGNS = {
    "arc_furnace": {
        "desc": "电弧熔化硅料/金属",
        "front": _arc_furnace_front,
        "side": _arc_furnace_side,
        "top": _arc_furnace_top,
        "back": _arc_furnace_back,
        "bottom": _arc_furnace_bottom,
    },
    "zone_refiner": {
        "desc": "区域熔炼提纯硅锭",
        "front": _zone_refiner_front,
        "side": _zone_refiner_side,
        "top": _zone_refiner_top,
        "back": _zone_refiner_back,
        "bottom": _zone_refiner_bottom,
    },
    "crystal_puller": {
        "desc": "直拉法生长单晶硅棒",
        "front": _crystal_puller_front,
        "side": _crystal_puller_side,
        "top": _crystal_puller_top,
        "back": _crystal_puller_back,
        "bottom": _crystal_puller_bottom,
    },
}
