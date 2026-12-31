# -*- coding: utf-8 -*-
"""s15 减法重绘：spatial_compressor / thermal_power_unit / fuel_cell_plant / solar_pv_plant 中控台。

约束：每面 3–7 色（body/edge/brass/dark + 至多 2 个字面色），无孤立像素。
只用简化元件：flat / simple_win / big_dial / simple_bar / simple_vent /
simple_stripes / simple_pipe_h / simple_pipe_v 及底层 rect/frame/px。
发电 3 台按 1970s 电厂控制台风格：大窗 / 大表为主。
"""
import math

from console_term_lib import *


# ══════════════════════════════════════════════════════════════════════════
# 1. spatial_compressor 空间压缩工厂
# ══════════════════════════════════════════════════════════════════════════

def _spatial_compressor_front(c):
    c.flat()
    # 左：大空间扭曲窗（同心粗紫环 + 中心受压金方块）
    c.simple_win(1, 1, 9, 14, rim="brass", cavity="dark")
    for y in range(2, 14):
        for x in range(2, 9):
            d = math.hypot(x - 5.0, y - 7.5)
            if 3.2 <= d <= 4.5 or 1.7 <= d <= 2.9:
                c.px(x, y, VIOLET)
    c.rect(4, 6, 5, 9, GOLD)
    # 右：大稳定度表 + 稳定度粗条
    c.big_dial(12, 5, 2.4, 50, rim="brass", face="dark", needle=GOLD)
    c.simple_bar(10, 9, 14, 12, 0.65, GOLD)


def _spatial_compressor_side(c):
    c.flat()
    # 上下两条 3px 粗铜母排
    c.simple_pipe_h(2, 1, 14, COPPER, w=3)
    c.simple_pipe_h(11, 1, 14, COPPER, w=3)
    # 两侧黄铜母排支座
    c.rect(2, 5, 3, 10, "brass")
    c.rect(12, 5, 13, 10, "brass")
    # 中部大线圈环（粗铜环 + 暗腔 + 金芯）
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if 1.9 <= d <= 3.6:
                c.px(x, y, COPPER)
            elif d < 1.9:
                c.px(x, y, "dark")
    c.rect(7, 7, 8, 8, GOLD)


def _spatial_compressor_top(c):
    c.flat()
    # 大场发生器圆环：外黄铜环 + 内紫环 + 中心金核
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if 5.0 <= d <= 6.3:
                c.px(x, y, "brass")
            elif 2.6 <= d <= 3.8:
                c.px(x, y, VIOLET)
    c.rect(7, 7, 8, 8, GOLD)


def _spatial_compressor_back(c):
    c.flat()
    # 顶部 / 底部粗警示条
    c.simple_stripes(1, 1, 14, 4, AMBER, "dark", band=2)
    c.simple_stripes(1, 11, 14, 14, AMBER, "dark", band=2)
    # 中部大百叶
    c.simple_vent(2, 6, 13, 10, c="dark", gap=1)


def _spatial_compressor_bottom(c):
    c.flat()
    # 大重力锚座底板（深色钢板）
    c.box(2, 2, 13, 13, "dark", "edge")
    # 四角大锚栓块
    for (x0, y0) in ((3, 3), (10, 3), (3, 10), (10, 10)):
        c.rect(x0, y0, x0 + 2, y0 + 2, "brass")
    # 中心重力核心（紫方块 + 金芯）
    c.rect(6, 6, 9, 9, VIOLET)
    c.rect(7, 7, 8, 8, GOLD)


# ══════════════════════════════════════════════════════════════════════════
# 2. thermal_power_unit 火力发电机组（1970s 电厂控制台）
# ══════════════════════════════════════════════════════════════════════════

def _thermal_power_unit_front(c):
    c.flat()
    # 左：大锅炉火窗（外 1..8 × 1..14）
    c.simple_win(1, 1, 8, 14, rim="brass", cavity="dark")
    # 炉膛火焰：中央高橙焰 + 两侧红焰大块
    c.rect(4, 3, 5, 10, ORANGE)
    c.rect(2, 6, 3, 10, RED)
    c.rect(6, 6, 7, 10, RED)
    # 粗炉排（2px 黄铜横栅）
    c.simple_pipe_h(11, 2, 7, "brass", w=2)
    # 炉底余烬
    c.rect(2, 13, 7, 13, ORANGE)
    # 右：大蒸汽压力表（r≈3.3）+ 压力粗条
    c.big_dial(12, 8, 3.3, 55, rim="brass", face="dark", needle=ORANGE)
    c.simple_bar(10, 12, 14, 14, 1.0, ORANGE)


def _thermal_power_unit_side(c):
    c.flat()
    # 左上大煤斗（黄铜框 + 深色煤块）
    c.box(1, 1, 6, 7, "dark", "brass")
    # 煤斗下料口（2px 粗黄铜溜槽）
    c.rect(3, 8, 4, 13, "brass")
    # 右：大汽轮机圆（粗黄铜环 + 暗腔 + 金转子）
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 10.5, y - 8.5)
            if d <= 4.0:
                c.px(x, y, "brass" if d >= 2.4 else "dark")
    c.rect(10, 8, 11, 9, GOLD)


def _thermal_power_unit_top(c):
    c.flat()
    # 大砖烟囱圆：黄铜外圈 + 砖红烟囱 + 暗烟道
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 6.0, y - 6.0)
            if d <= 2.0:
                c.px(x, y, "dark")
            elif d <= 3.6:
                c.px(x, y, RED)
            elif d <= 4.7:
                c.px(x, y, "brass")
    # 3px 粗蒸汽管
    c.simple_pipe_h(12, 1, 14, "brass", w=3)


def _thermal_power_unit_back(c):
    c.flat()
    # 大排烟百叶（黄铜大外框 + 粗黄铜百叶）
    c.simple_win(1, 1, 14, 12, rim="brass", cavity="dark")
    c.simple_vent(2, 2, 13, 11, c="brass", gap=2)


def _thermal_power_unit_bottom(c):
    c.flat()
    # 大灰坑格栅块（黄铜框 + 深坑 + 十字粗格条）
    c.box(2, 2, 13, 13, "dark", "brass")
    c.rect(5, 3, 6, 12, "brass")
    c.rect(9, 3, 10, 12, "brass")
    c.rect(3, 7, 12, 8, "brass")


# ══════════════════════════════════════════════════════════════════════════
# 3. fuel_cell_plant 氢氧燃料电池发电机组
# ══════════════════════════════════════════════════════════════════════════

def _fuel_cell_plant_front(c):
    c.flat()
    # 左：大电堆窗（外 1..9 × 1..14）
    c.simple_win(1, 1, 9, 14, rim="brass", cavity="dark")
    # 粗双极板叠层（2px 黄铜板）
    c.rect(2, 2, 8, 3, "brass")
    c.rect(2, 6, 8, 7, "brass")
    c.rect(2, 10, 8, 11, "brass")
    # 板间蓝色水珠大块
    c.rect(2, 4, 4, 5, BLUE)
    c.rect(6, 4, 8, 5, BLUE)
    c.rect(2, 8, 3, 9, BLUE)
    c.rect(5, 8, 8, 9, BLUE)
    c.rect(3, 12, 4, 13, BLUE)
    c.rect(6, 12, 8, 13, BLUE)
    # 右：大电压表 + 电压粗条
    c.big_dial(12, 6, 2.4, 50, rim="brass", face="dark", needle=GREEN)
    c.simple_bar(10, 10, 14, 13, 0.65, GREEN)


def _fuel_cell_plant_side(c):
    c.flat()
    # 绿 / 蓝两条 3px 粗歧管
    c.simple_pipe_h(2, 1, 14, GREEN, w=3)
    c.simple_pipe_h(11, 1, 14, BLUE, w=3)
    # 中央黄铜阀块（带暗色阀口）
    c.box(5, 5, 10, 10, "brass", "edge")
    c.rect(7, 7, 8, 8, "dark")


def _fuel_cell_plant_top(c):
    c.flat()
    # 大排汽帽圆：粗黄铜环 + 暗腔
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 5.5, y - 5.5)
            if d <= 2.3:
                c.px(x, y, "dark")
            elif d <= 4.0:
                c.px(x, y, "brass")
    # 右侧注水帽块（黄铜框 + 蓝水体）
    c.box(10, 2, 14, 7, BLUE, "brass")
    # 右下水位粗条
    c.simple_bar(10, 10, 14, 13, 0.7, BLUE)


def _fuel_cell_plant_back(c):
    c.flat()
    # 大百叶（黄铜外框 + 黄铜粗百叶）
    c.simple_win(1, 1, 14, 9, rim="brass", cavity="dark")
    c.simple_vent(2, 2, 13, 8, c="brass", gap=1)
    # 底部大铭牌块（黄铜框 + 绿底）
    c.box(3, 11, 12, 14, GREEN, "brass")


def _fuel_cell_plant_bottom(c):
    c.flat()
    # 大排水口圆：黄铜环 + 暗孔
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 5.5, y - 6.0)
            if d < 2.4:
                c.px(x, y, "dark")
            elif d <= 4.0:
                c.px(x, y, "brass")
    # 积水大块（右侧竖块 + 底部横块）
    c.rect(11, 4, 14, 10, BLUE)
    c.rect(2, 11, 14, 13, BLUE)


# ══════════════════════════════════════════════════════════════════════════
# 4. solar_pv_plant 光伏电站
# ══════════════════════════════════════════════════════════════════════════

def _solar_pv_plant_front(c):
    c.flat()
    # 左：大光伏曲线屏（外 1..10 × 1..14）
    c.simple_win(1, 1, 10, 14, rim="brass", cavity="dark")
    # 大太阳圆（金色实心）
    for y in range(2, 14):
        for x in range(2, 10):
            if math.hypot(x - 4.5, y - 4.5) <= 2.6:
                c.px(x, y, GOLD)
    # 2px 粗出力曲线（绿，逐列 2px 厚连续上升）
    ys = (12, 11, 11, 10, 9, 9, 8, 7)
    for i, x in enumerate(range(2, 10)):
        y = ys[i]
        c.rect(x, y - 1, x, y, GREEN)
    # 右：大辐照表 + 辐照粗条
    c.big_dial(12, 5, 2.4, 50, rim="brass", face="dark", needle=GOLD)
    c.simple_bar(11, 9, 14, 12, 1.0, GOLD)


def _solar_pv_plant_top(c):
    c.flat()
    # 大太阳能板（黄铜外框 + 深腔）
    c.simple_win(1, 1, 14, 12, rim="brass", cavity="dark")
    # 粗蓝电池片（2 列 × 3 行，5×2 大块）
    for (x0, y0) in ((2, 2), (9, 2), (2, 6), (9, 6), (2, 10), (9, 10)):
        c.rect(x0, y0, x0 + 4, y0 + 1, BLUE)
    # 粗栅线（2px 宽黄铜汇流条）
    c.rect(7, 2, 8, 11, "brass")
    c.rect(2, 4, 13, 5, "brass")
    c.rect(2, 8, 13, 9, "brass")


def _solar_pv_plant_side(c):
    c.flat()
    # 大逆变器箱（黄铜框 + 暗腔）
    c.box(1, 1, 9, 9, "dark", "brass")
    # 逆变器状态绿块 + 粗输出条
    c.rect(2, 2, 4, 3, GREEN)
    c.rect(6, 2, 8, 3, GREEN)
    c.simple_bar(2, 5, 8, 8, 0.7, GREEN)
    # 3px 粗直流缆（右侧竖缆 + 底部横缆 + 箱底接线）
    c.simple_pipe_v(12, 1, 10, COPPER, w=3)
    c.simple_pipe_h(11, 1, 14, COPPER, w=3)
    c.simple_pipe_v(4, 9, 10, COPPER, w=3)


def _solar_pv_plant_back(c):
    c.flat()
    # 大百叶（黄铜外框 + 黄铜粗百叶）
    c.simple_win(1, 1, 14, 8, rim="brass", cavity="dark")
    c.simple_vent(2, 2, 13, 7, c="brass", gap=1)
    # 粗端子块（黄铜框 + 深腔 + 3 个粗铜端子）
    c.simple_win(1, 10, 14, 14, rim="brass", cavity="dark")
    for x0 in (2, 6, 10):
        c.rect(x0, 11, x0 + 1, 13, COPPER)


def _solar_pv_plant_bottom(c):
    c.flat()
    # 上下两条 3px 粗安装导轨
    c.simple_pipe_h(2, 1, 14, "brass", w=3)
    c.simple_pipe_h(11, 1, 14, "brass", w=3)
    # 支架脚块（深色粗块）
    c.rect(3, 5, 5, 10, "dark")
    c.rect(10, 5, 12, 10, "dark")


DESIGNS = {
    "spatial_compressor": {
        "desc": "强场压缩空间的结构锚定发电单元",
        "front": _spatial_compressor_front,
        "side": _spatial_compressor_side,
        "top": _spatial_compressor_top,
        "back": _spatial_compressor_back,
        "bottom": _spatial_compressor_bottom,
    },
    "thermal_power_unit": {
        "desc": "燃煤锅炉驱动汽轮机的火电单元",
        "front": _thermal_power_unit_front,
        "side": _thermal_power_unit_side,
        "top": _thermal_power_unit_top,
        "back": _thermal_power_unit_back,
        "bottom": _thermal_power_unit_bottom,
    },
    "fuel_cell_plant": {
        "desc": "氢氧燃料电池电堆发电单元",
        "front": _fuel_cell_plant_front,
        "side": _fuel_cell_plant_side,
        "top": _fuel_cell_plant_top,
        "back": _fuel_cell_plant_back,
        "bottom": _fuel_cell_plant_bottom,
    },
    "solar_pv_plant": {
        "desc": "光伏电池板阵列发电单元",
        "front": _solar_pv_plant_front,
        "side": _solar_pv_plant_side,
        "top": _solar_pv_plant_top,
        "back": _solar_pv_plant_back,
        "bottom": _solar_pv_plant_bottom,
    },
}
