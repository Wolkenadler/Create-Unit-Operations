# -*- coding: utf-8 -*-
"""高温炉 / 旋涂涂胶站 / 显影站 —— 中控台 5 面贴图（2026-12-30 减法重绘）。

约束：每面 3–7 色；只用 body/edge/brass/dark + 1–2 字面色；
无孤立像素；只用简化元件 + 底层画布原语。
"""
import math
from console_term_lib import *

# 本组字面色（每面最多用其中 2 个）
_Q = "#7fc8e0"          # 石英管壁（亮青）
_CERAMIC = "#d8c8a4"    # 陶瓷隔热块（暖白）
_VIO_D = "#6a4fb0"      # 深紫胶


# ──────────────────────────────────────────────────────────────────────────
# 1. furnace_station  石英管高温扩散/氧化/退火炉
# ──────────────────────────────────────────────────────────────────────────

def _furnace_station_front(c):
    c.flat(border=True, bevel=False)
    # 左：大炉温表（r≈4，指针指向高温区）
    c.big_dial(5, 5, 4, 40, rim="brass", face="dark", needle=ORANGE)
    # 左下：粗炉温条
    c.simple_bar(1, 10, 8, 13, 0.7, ORANGE, back_c="dark", border_c="edge")
    # 右：大竖向炉膛辉光窗（石英管大块 + 炽热大块）
    c.simple_win(10, 1, 14, 14, rim="brass", cavity="dark")
    c.rect(11, 2, 11, 13, _Q)            # 石英管壁整列
    c.rect(12, 2, 13, 13, ORANGE)        # 炉膛炽热大块


def _furnace_station_side(c):
    c.flat(border=True, bevel=False)
    # 左：3 条 2px 厚散热片
    for y in (2, 6, 10):
        c.rect(1, y, 9, y + 1, "dark")
    # 右：热电偶粗块（黄铜帽 + 2px 粗杆 + 赤红热端大块）
    c.rect(11, 1, 14, 3, "brass")
    c.rect(12, 4, 13, 9, "brass")
    c.rect(11, 10, 14, 13, RED)


def _furnace_station_top(c):
    c.flat(border=True, bevel=False)
    # 大排烟帽：同心粗环（外黄铜环 / 中炭黑环 / 中心黄铜核）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.7:
                if d > 4.7:
                    c.px(x, y, "brass")
                elif d > 2.7:
                    c.px(x, y, "dark")
                else:
                    c.px(x, y, "brass")


def _furnace_station_back(c):
    c.flat(border=True, bevel=False)
    # 左：大百叶
    c.simple_vent(1, 1, 9, 12, c="dark", gap=1)
    # 右：粗电缆（3px 粗整块）+ 卡箍
    c.simple_pipe_v(12, 1, 14, c="brass", w=3)
    c.rect(11, 5, 11, 8, "dark")


def _furnace_station_bottom(c):
    c.flat(border=True, bevel=False)
    # 中央大陶瓷隔热块（黄铜压边 + 暖白陶瓷块）
    c.frame(3, 3, 12, 12, "brass")
    c.rect(4, 4, 11, 11, _CERAMIC)
    # 四角支脚块
    for (fx, fy) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(fx, fy, fx + 2, fy + 2, "brass")


# ──────────────────────────────────────────────────────────────────────────
# 2. spin_coater  旋涂涂胶站（光刻胶匀胶）
# ──────────────────────────────────────────────────────────────────────────

def _spin_coater_front(c):
    c.flat(border=True, bevel=False)
    # 左：大旋涂圆窗（黄铜粗环 + 紫色晶圆圆盘 + 深紫胶滴/放射块）
    cx, cy = 5, 7
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 4.9:
                c.px(x, y, "brass" if d > 3.5 else VIOLET)
    # 中央胶滴大块 + 四向放射块
    c.rect(4, 6, 6, 8, _VIO_D)
    c.rect(4, 4, 5, 5, _VIO_D)
    c.rect(4, 9, 5, 10, _VIO_D)
    c.rect(2, 6, 2, 8, _VIO_D)
    c.rect(8, 6, 8, 8, _VIO_D)
    # 右：大胶液瓶（粗色块：黄铜盖 + 炭黑瓶身 + 紫色胶液）
    c.rect(11, 1, 13, 2, "brass")
    c.rect(10, 3, 14, 14, "dark")
    c.rect(11, 5, 13, 13, VIOLET)


def _spin_coater_side(c):
    c.flat(border=True, bevel=False)
    # 大紫色胶罐（粗桶 + 两道铜箍）
    c.rect(4, 3, 11, 13, VIOLET)
    c.rect(3, 5, 12, 6, "brass")
    c.rect(3, 10, 12, 11, "brass")
    c.rect(6, 7, 9, 9, _VIO_D)


def _spin_coater_top(c):
    c.flat(border=True, bevel=False)
    # 左：大电机圆盘（黄铜环 + 炭黑盘面 + 紫色轴心）
    cx, cy = 5, 5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 4.8:
                c.px(x, y, "brass" if d > 3.4 else "dark")
    for y in range(16):
        for x in range(16):
            if math.hypot(x - cx, y - cy) <= 1.8:
                c.px(x, y, VIOLET)
    # 右：直滴胶臂（黄铜粗臂 + 末端紫色胶滴）
    c.simple_pipe_h(5, 9, 14, c="brass", w=3)
    c.rect(12, 8, 13, 9, VIOLET)


def _spin_coater_back(c):
    c.flat(border=True, bevel=False)
    # 左：粗百叶
    c.simple_vent(1, 1, 9, 12, c="dark", gap=1)
    # 右：粗排液管（3px 粗整块）+ 接箍
    c.simple_pipe_v(11, 1, 14, c="brass", w=3)
    c.rect(11, 7, 13, 8, "dark")


def _spin_coater_bottom(c):
    c.flat(border=True, bevel=False)
    # 大接液盘（黄铜盘沿 + 炭黑盘底 + 紫色残胶大块）
    c.simple_win(3, 3, 12, 11, rim="brass", cavity="dark")
    c.rect(5, 5, 10, 9, VIOLET)
    # 四角吸盘脚块
    for (fx, fy) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")


# ──────────────────────────────────────────────────────────────────────────
# 3. develop_station  显影站（显影液槽）
# ──────────────────────────────────────────────────────────────────────────

def _develop_station_front(c):
    c.flat(border=True, bevel=False)
    # 左：大绿色显影槽窗（绿色液体 + 白色晶圆 + 2 个大泡）
    c.simple_win(1, 1, 10, 14, rim="brass", cavity="dark")
    c.rect(2, 9, 9, 13, GREEN)           # 绿色液体大块
    c.rect(5, 3, 8, 10, WHITE)           # 浸没晶圆大块
    c.rect(2, 9, 3, 10, WHITE)           # 大泡 1
    c.rect(2, 12, 3, 13, WHITE)          # 大泡 2
    # 右：粗竖液位管（绿液自下而上）
    c.simple_win(11, 1, 14, 14, rim="brass", cavity="dark")
    c.rect(12, 8, 13, 13, GREEN)


def _develop_station_side(c):
    c.flat(border=True, bevel=False)
    # 大绿色药液桶（黄铜盖 + 绿桶身 + 两道铜箍 + 深绿液芯）
    c.rect(4, 2, 11, 3, "brass")
    c.rect(4, 4, 11, 13, GREEN)
    c.rect(3, 6, 12, 7, "brass")
    c.rect(3, 11, 12, 12, "brass")
    c.rect(6, 8, 9, 10, GREEN_D)


def _develop_station_top(c):
    c.flat(border=True, bevel=False)
    # 左：大槽（亮绿药液）
    c.simple_win(1, 1, 5, 14, rim="brass", cavity="dark")
    c.rect(2, 3, 4, 13, GREEN)
    # 右：大槽（深绿旧液）
    c.simple_win(10, 1, 14, 14, rim="brass", cavity="dark")
    c.rect(11, 3, 13, 13, GREEN_D)
    # 中：大搅拌桨（黄铜粗轴 + 炭黑大桨叶）
    c.rect(7, 2, 8, 8, "brass")
    c.rect(6, 9, 9, 13, "dark")


def _develop_station_back(c):
    c.flat(border=True, bevel=False)
    # 上：粗百叶（整排）
    c.simple_vent(1, 1, 14, 8, c="dark", gap=1)
    # 下：粗排液管（横贯 3px 粗整块）
    c.simple_pipe_h(11, 1, 14, c="brass", w=3)


def _develop_station_bottom(c):
    c.flat(border=True, bevel=False)
    # 左：大格栅
    c.simple_vent(1, 1, 9, 14, c="dark", gap=1)
    # 右：排液口圆块（黄铜粗环 + 炭黑中心）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 12, y - 8)
            if d <= 2.9:
                c.px(x, y, "brass" if d > 1.6 else "dark")


DESIGNS = {
    "furnace_station": {
        "desc": "石英管高温扩散/氧化/退火炉",
        "front": _furnace_station_front,
        "side": _furnace_station_side,
        "top": _furnace_station_top,
        "back": _furnace_station_back,
        "bottom": _furnace_station_bottom,
    },
    "spin_coater": {
        "desc": "旋涂涂胶站（光刻胶匀胶）",
        "front": _spin_coater_front,
        "side": _spin_coater_side,
        "top": _spin_coater_top,
        "back": _spin_coater_back,
        "bottom": _spin_coater_bottom,
    },
    "develop_station": {
        "desc": "显影站（显影液槽）",
        "front": _develop_station_front,
        "side": _develop_station_side,
        "top": _develop_station_top,
        "back": _develop_station_back,
        "bottom": _develop_station_bottom,
    },
}
