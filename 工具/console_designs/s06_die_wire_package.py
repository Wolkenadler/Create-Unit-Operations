# -*- coding: utf-8 -*-
"""s06 封装段三台机器（减法重绘）：die_attacher / wire_bonder / package_station。

只用简化元件 + 底层 rect/hline/vline/frame/box/px/fill；
每面 3–7 色，颜色仅 body / edge / brass / dark + 1–2 字面色，无孤立像素。
"""
import math
from console_term_lib import *


# ─────────────────────────────────────────────────────────────────────────
# 贴片机 die_attacher
# ─────────────────────────────────────────────────────────────────────────
def _die_attacher_front(c):
    c.flat(border=True, bevel=False)
    # 左大取放臂窗：粗吸嘴 + 大金晶粒块 + 引线框架粗条
    c.simple_win(1, 1, 9, 11, rim="brass", cavity="dark")
    c.rect(3, 2, 7, 3, "brass")          # 吸嘴粗法兰
    c.rect(4, 4, 6, 6, "brass")          # 粗吸嘴杆 + 嘴尖
    c.rect(3, 7, 7, 8, GOLD)             # 大金晶粒块
    c.rect(2, 9, 8, 10, "brass")         # 引线框架粗条
    # 右侧大对准十字屏（粗十字）
    c.simple_win(9, 1, 14, 13, rim="brass", cavity="dark")
    c.rect(11, 3, 12, 10, CYAN)          # 竖臂 2px
    c.rect(10, 6, 13, 7, CYAN)           # 横臂 2px


def _die_attacher_side(c):
    c.flat(border=True, bevel=False)
    # 工具挂板 + 黄铜挂轨
    c.rect(2, 6, 13, 13, "dark")
    c.rect(1, 4, 14, 5, "brass")
    # 粗挂具 1：大锤头 + 粗柄
    c.rect(2, 6, 6, 8, STEEL_M)
    c.rect(3, 9, 5, 13, "brass")
    # 粗挂具 2：粗杆 + 大握把
    c.rect(10, 6, 12, 9, STEEL_M)
    c.rect(9, 10, 13, 13, "brass")


def _die_attacher_top(c):
    c.flat(border=True, bevel=False)
    # 左右 Y 向粗导轨
    c.rect(1, 1, 3, 14, STEEL_M)
    c.rect(12, 1, 14, 14, STEEL_M)
    # X 龙门粗横梁
    c.rect(1, 5, 14, 7, "brass")
    # 取放头滑车 + 晶粒
    c.rect(6, 4, 9, 9, "dark")
    c.rect(7, 6, 8, 7, GOLD)


def _die_attacher_back(c):
    c.flat(border=True, bevel=False)
    # 大拖链块（S 形粗链节）
    c.rect(1, 1, 13, 3, "dark")
    c.rect(11, 4, 13, 6, "dark")
    c.rect(5, 7, 13, 9, "dark")
    c.rect(11, 4, 12, 5, "brass")        # 转弯链销
    # 大百叶
    c.simple_vent(1, 10, 13, 14, c="edge", gap=1)


def _die_attacher_bottom(c):
    c.flat(border=True, bevel=False)
    # 大料盘槽 + 2 个金块
    c.simple_win(1, 2, 14, 10, rim="brass", cavity="dark")
    c.rect(3, 5, 6, 7, GOLD)
    c.rect(9, 5, 12, 7, GOLD)
    # 脚块
    c.rect(2, 13, 5, 14, "dark")
    c.rect(10, 13, 13, 14, "dark")


# ─────────────────────────────────────────────────────────────────────────
# 键合机 wire_bonder
# ─────────────────────────────────────────────────────────────────────────
def _wire_bonder_front(c):
    c.flat(border=True, bevel=False)
    # 大键合窗
    c.simple_win(1, 1, 14, 12, rim="brass", cavity="dark")
    # 大劈刀
    c.rect(3, 2, 6, 4, STEEL_M)
    c.rect(4, 5, 5, 6, STEEL_M)
    # 3px 粗金线弧
    c.rect(4, 7, 6, 8, GOLD)
    c.rect(6, 8, 8, 10, GOLD)
    # 大焊球窗
    c.simple_win(8, 5, 14, 13, rim="brass", cavity="dark")
    c.rect(9, 7, 13, 11, GOLD)


def _wire_bonder_side(c):
    c.flat(border=True, bevel=False)
    # 大金线卷圆：黄铜挡盘 + 金线盘 + 深色轴心
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.6:
                c.px(x, y, "brass")
            if d <= 5.1:
                c.px(x, y, GOLD)
    c.rect(7, 7, 8, 8, "dark")


def _wire_bonder_top(c):
    c.flat(border=True, bevel=False)
    # 左边大线轴
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 3.5, y - 4.5)
            if d <= 3.3:
                c.px(x, y, "brass")
            if d <= 2.1:
                c.px(x, y, GOLD)
    c.rect(3, 4, 4, 5, "dark")
    # 右边大线轴
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 11.5, y - 4.5)
            if d <= 3.3:
                c.px(x, y, "brass")
            if d <= 2.1:
                c.px(x, y, GOLD)
    c.rect(11, 4, 12, 5, "dark")
    # 键合头
    c.rect(5, 10, 10, 13, "dark")
    c.rect(6, 8, 9, 9, "brass")


def _wire_bonder_back(c):
    c.flat(border=True, bevel=False)
    # 大百叶
    c.simple_vent(2, 2, 13, 9, c="dark", gap=1)
    # 铭牌块
    c.rect(3, 11, 12, 13, "brass")
    c.rect(4, 12, 11, 12, "dark")


def _wire_bonder_bottom(c):
    c.flat(border=True, bevel=False)
    # 大加热台：黄铜台框 + 粗蛇形加热线
    c.simple_win(1, 1, 14, 11, rim="brass", cavity="dark")
    c.rect(2, 2, 13, 3, ORANGE)
    c.rect(12, 4, 13, 4, ORANGE)
    c.rect(2, 5, 13, 6, ORANGE)
    c.rect(2, 7, 3, 7, ORANGE)
    c.rect(2, 8, 13, 9, ORANGE)
    # 脚块
    c.rect(2, 12, 5, 14, "dark")
    c.rect(10, 12, 13, 14, "dark")


# ─────────────────────────────────────────────────────────────────────────
# 塑封机 package_station
# ─────────────────────────────────────────────────────────────────────────
def _package_station_front(c):
    c.flat(border=True, bevel=False)
    # 左大合模压力表（r≈4）
    c.big_dial(4.5, 4.5, 3.6, 60, rim="brass", face="dark", needle=AMBER)
    # 左下合模压力条
    c.simple_bar(2, 10, 7, 13, 0.8, ORANGE, back_c="dark", border_c="edge")
    # 右大模具窗：上模 + 引线框架 + 熔料大块 + 下模
    c.simple_win(9, 1, 14, 14, rim="brass", cavity="dark")
    c.rect(10, 2, 13, 4, STEEL_M)        # 上模粗块
    c.rect(10, 5, 13, 6, "brass")        # 引线框架粗条
    c.rect(10, 7, 13, 10, ORANGE)        # 熔料大块
    c.rect(10, 11, 13, 13, STEEL_M)      # 下模粗块


def _package_station_side(c):
    c.flat(border=True, bevel=False)
    # 大料斗：黄铜口沿 + 大梯形块 + 出料嘴
    c.rect(1, 2, 14, 3, "brass")
    c.rect(2, 4, 13, 6, STEEL_M)
    c.rect(4, 7, 11, 9, STEEL_M)
    c.rect(6, 10, 9, 12, STEEL_M)
    c.rect(7, 13, 8, 14, "dark")


def _package_station_top(c):
    c.flat(border=True, bevel=False)
    # 4 根粗立柱
    c.rect(1, 1, 2, 2, STEEL_M)
    c.rect(13, 1, 14, 2, STEEL_M)
    c.rect(1, 13, 2, 14, STEEL_M)
    c.rect(13, 13, 14, 14, STEEL_M)
    # 大压头 + 侧耳
    c.rect(5, 5, 10, 10, "brass")
    c.rect(7, 7, 8, 8, "dark")
    c.rect(3, 7, 4, 8, "brass")
    c.rect(11, 7, 12, 8, "brass")


def _package_station_back(c):
    c.flat(border=True, bevel=False)
    # 大散热百叶
    c.simple_vent(1, 2, 8, 13, c="dark", gap=1)
    # 粗油管 L 形 + 黄铜卡箍
    c.simple_pipe_v(10, 1, 8, c=COPPER, w=3)
    c.simple_pipe_h(9, 10, 14, c=COPPER, w=3)
    c.rect(9, 4, 12, 5, "brass")


def _package_station_bottom(c):
    c.flat(border=True, bevel=False)
    # 底板 + 4 个大锚栓
    c.rect(2, 2, 13, 13, "dark")
    c.rect(3, 3, 6, 6, "brass")
    c.rect(9, 3, 12, 6, "brass")
    c.rect(3, 9, 6, 12, "brass")
    c.rect(9, 9, 12, 12, "brass")


DESIGNS = {
    "die_attacher": {
        "desc": "贴片机：取放臂窗 + 对准十字屏 / 工具挂架 / XY 龙门 / 拖链+百叶 / 料盘槽",
        "front": _die_attacher_front,
        "side": _die_attacher_side,
        "top": _die_attacher_top,
        "back": _die_attacher_back,
        "bottom": _die_attacher_bottom,
    },
    "wire_bonder": {
        "desc": "键合机：劈刀+金线弧+焊球窗 / 金线卷 / 双线轴+键合头 / 百叶+铭牌 / 加热台",
        "front": _wire_bonder_front,
        "side": _wire_bonder_side,
        "top": _wire_bonder_top,
        "back": _wire_bonder_back,
        "bottom": _wire_bonder_bottom,
    },
    "package_station": {
        "desc": "塑封机：合模压力表+模具窗 / 大料斗 / 4 立柱+压头 / 百叶+油管 / 底板+4 锚栓",
        "front": _package_station_front,
        "side": _package_station_side,
        "top": _package_station_top,
        "back": _package_station_back,
        "bottom": _package_station_bottom,
    },
}
