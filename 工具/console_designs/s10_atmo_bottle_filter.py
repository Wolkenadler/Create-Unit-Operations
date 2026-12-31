# -*- coding: utf-8 -*-
"""S10 减法重绘：大气收集机 / 灌装台 / 板框压滤机（16×16，每面 3–7 色）。"""
from console_term_lib import *


# ─────────────────────────── 大气收集机 ───────────────────────────
def _atmo_front(c):
    c.flat(border=True, bevel=False)
    # 大进气涡轮窗：粗四叶风扇（2px 粗十字叶片 + 2x2 轮毂）
    c.simple_win(1, 1, 9, 9, rim="brass", cavity="dark")
    c.rect(4, 2, 5, 8, "brass")
    c.rect(2, 4, 8, 5, "brass")
    c.rect(4, 4, 5, 5, "dark")
    # 青色气流大块（四象限）
    c.rect(2, 2, 3, 3, CYAN)
    c.rect(6, 2, 8, 3, CYAN)
    c.rect(2, 6, 3, 8, CYAN)
    c.rect(6, 6, 8, 8, CYAN)
    # 右侧大组分条：蓝 / 青 / 紫
    c.simple_bar(10, 2, 14, 5, 0.85, BLUE)
    c.simple_bar(10, 7, 14, 10, 0.6, CYAN)
    c.simple_bar(10, 11, 14, 14, 0.4, VIOLET)


def _atmo_side(c):
    c.flat(border=True, bevel=False)
    # 大滤膜罐：顶盖 / 筒身 / 底盖 + 2 道粗铜箍
    c.rect(1, 1, 10, 2, "brass")
    c.rect(2, 3, 9, 12, "dark")
    c.rect(1, 5, 10, 6, "brass")
    c.rect(1, 9, 10, 10, "brass")
    c.rect(1, 13, 10, 14, "brass")
    # 滤膜大块
    c.rect(4, 7, 7, 8, CYAN)
    # 右侧 3px 粗竖管 + 接头
    c.simple_pipe_v(12, 2, 14, c="brass", w=3)
    c.rect(10, 7, 11, 8, "brass")


def _atmo_top(c):
    c.flat(border=True, bevel=False)
    # 大进气罩：黄铜方框 + 粗格栅
    c.simple_win(2, 1, 13, 13, rim="brass", cavity="dark")
    c.simple_vent(3, 2, 12, 12, c="brass", gap=1)


def _atmo_back(c):
    c.flat(border=True, bevel=False)
    # 大排气百叶：黄铜外框 + 3 条 2px 粗竖百叶
    c.box(2, 1, 13, 14, "dark", "brass")
    c.rect(3, 3, 4, 12, "brass")
    c.rect(7, 3, 8, 12, "brass")
    c.rect(11, 3, 12, 12, "brass")


def _atmo_bottom(c):
    c.flat(border=True, bevel=False)
    # 大进气格栅：2px 粗井字格
    c.frame(2, 2, 13, 13, "brass")
    c.rect(3, 3, 12, 12, "dark")
    c.rect(3, 5, 12, 6, "brass")
    c.rect(3, 9, 12, 10, "brass")
    c.rect(5, 3, 6, 12, "brass")
    c.rect(9, 3, 10, 12, "brass")


# ─────────────────────────── 灌装台 ───────────────────────────
def _bottle_front(c):
    c.flat(border=True, bevel=False)
    # 大灌装头窗：粗喷嘴 + 大钢瓶 + 青色气体大块
    c.simple_win(1, 1, 8, 8, rim="brass", cavity="dark")
    c.rect(2, 4, 4, 7, "brass")      # 大钢瓶
    c.rect(3, 2, 4, 3, "brass")      # 粗喷嘴
    c.rect(3, 5, 4, 6, "dark")       # 钢瓶视窗
    c.rect(5, 2, 7, 7, CYAN)         # 青色气体大块
    # 右侧大压力表（实心黄铜盘 + 粗暗指针）
    c.big_dial(12, 4, 2, 0, rim="brass", face="brass", needle="dark")
    # 底部黄铜托梁
    c.rect(2, 12, 13, 13, "brass")


def _bottle_side(c):
    c.flat(border=True, bevel=False)
    # 左大钢瓶：瓶身 + 青色环带
    c.rect(2, 1, 5, 2, "brass")
    c.rect(1, 3, 6, 12, STEEL_M)
    c.rect(1, 7, 6, 8, CYAN)
    c.rect(2, 13, 5, 14, "brass")
    # 右大钢瓶：瓶身 + 紫色环带
    c.rect(10, 1, 13, 2, "brass")
    c.rect(9, 3, 14, 12, STEEL_M)
    c.rect(9, 7, 14, 8, VIOLET)
    c.rect(10, 13, 13, 14, "brass")


def _bottle_top(c):
    c.flat(border=True, bevel=False)
    # 大灌装横梁
    c.rect(1, 2, 14, 4, "brass")
    # 3 个粗灌装头
    c.rect(2, 5, 4, 8, "brass")
    c.rect(6, 5, 8, 8, "brass")
    c.rect(11, 5, 13, 8, "brass")
    # 灌装头下方青色气团
    c.rect(2, 9, 4, 10, CYAN)
    c.rect(6, 9, 8, 10, CYAN)
    c.rect(11, 9, 13, 10, CYAN)


def _bottle_back(c):
    c.flat(border=True, bevel=False)
    # 粗供气总管（3px 横管）+ 左侧粗竖支管
    c.simple_pipe_h(2, 1, 14, c="brass", w=3)
    c.simple_pipe_v(2, 2, 8, c="brass", w=3)
    # 右下大散热百叶：3 条 2px 粗横条
    c.rect(6, 6, 14, 13, "dark")
    c.rect(6, 6, 14, 7, "brass")
    c.rect(6, 9, 14, 10, "brass")
    c.rect(6, 12, 14, 13, "brass")


def _bottle_bottom(c):
    c.flat(border=True, bevel=False)
    # 大防滑板：黄铜框 + 2px 粗横条纹
    c.box(2, 2, 13, 13, "dark", "brass")
    c.simple_stripes(3, 3, 12, 12, c1=STEEL_M, c2="dark", band=2)
    # 4 个锚栓大块
    c.rect(4, 4, 5, 5, "brass")
    c.rect(9, 4, 10, 5, "brass")
    c.rect(4, 9, 5, 10, "brass")
    c.rect(9, 9, 10, 10, "brass")


# ─────────────────────────── 板框压滤机 ───────────────────────────
def _press_front(c):
    c.flat(border=True, bevel=False)
    # 大滤板组窗：4 条 2px 粗竖条交替（滤板 / 滤饼）
    c.simple_win(1, 1, 10, 9, rim="brass", cavity="dark")
    c.rect(2, 2, 3, 8, STEEL_M)
    c.rect(4, 2, 5, 8, ORANGE)
    c.rect(6, 2, 7, 8, STEEL_M)
    c.rect(8, 2, 9, 8, ORANGE)
    # 右下大液压表
    c.big_dial(12, 12, 2, 135, rim="brass", face="brass", needle="dark")


def _press_side(c):
    c.flat(border=True, bevel=False)
    # 3px 粗进料管横贯
    c.simple_pipe_h(6, 1, 14, c=STEEL_M, w=3)
    # 大阀轮圆：黄铜轮圈 + 粗辐条
    c.big_dial(8, 8, 4, 45, rim="brass", face="dark", needle="brass")


def _press_top(c):
    c.flat(border=True, bevel=False)
    # 大液压油缸粗筒横贯 + 端盖 + 活塞杆
    c.rect(1, 6, 2, 7, "brass")      # 左活塞杆
    c.rect(3, 4, 12, 9, STEEL_M)     # 粗筒身
    c.rect(5, 6, 10, 7, "dark")      # 缸内活塞暗块
    c.rect(12, 3, 14, 10, "brass")   # 右端盖


def _press_back(c):
    c.flat(border=True, bevel=False)
    # 大泵散热百叶：黄铜框 + 2px 粗横百叶
    c.box(2, 1, 13, 14, "dark", "brass")
    c.simple_vent(3, 2, 12, 13, c="brass", gap=1)


def _press_bottom(c):
    c.flat(border=True, bevel=False)
    # 大接液盘 + 滤液大块
    c.box(2, 2, 13, 13, "dark", "brass")
    c.rect(3, 7, 12, 12, CYAN)


DESIGNS = {
    "atmosphere_collector": {
        "desc": "风机抽吸大气并分离收集气体",
        "front": _atmo_front,
        "side": _atmo_side,
        "top": _atmo_top,
        "back": _atmo_back,
        "bottom": _atmo_bottom,
    },
    "bottling_station": {
        "desc": "将分离出的气体灌装入钢瓶",
        "front": _bottle_front,
        "side": _bottle_side,
        "top": _bottle_top,
        "back": _bottle_back,
        "bottom": _bottle_bottom,
    },
    "filter_press": {
        "desc": "板框压滤分离滤液与滤饼",
        "front": _press_front,
        "side": _press_side,
        "top": _press_top,
        "back": _press_back,
        "bottom": _press_bottom,
    },
}
