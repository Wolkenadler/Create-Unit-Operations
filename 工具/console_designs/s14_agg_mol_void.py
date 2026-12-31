# -*- coding: utf-8 -*-
"""s14 减法重绘：aggregation_field / molecular_reassembler / void_distillation_tower
中控台贴图（16×16×5 面）。

约束：每面 3–7 色（body/edge/brass/dark + 至多 2 个字面色），无孤立像素。
只用简化元件：flat / simple_win / big_dial / simple_bar / simple_vent /
simple_stripes / simple_pipe_h / simple_pipe_v 及底层 rect/frame/px。
"""
import math

from console_term_lib import *


# ══════════════════════════════════════════════════════════════════════════
# aggregation_field 超固态物质聚合场：强场线圈约束聚合超固态奇异物质
# ══════════════════════════════════════════════════════════════════════════

def _aggregation_field_front(c):
    c.flat()
    # 左侧大奇观核窗（黄铜框 + 深腔，内区 8×10）
    c.simple_win(1, 1, 10, 12, rim="brass", cavity="dark")
    # 紫白大亮核（2×2 白芯 + 内圈紫环）+ 2 圈粗紫场环（外环 28px 厚环）
    for y in range(2, 12):
        for x in range(2, 10):
            d = math.hypot(x - 5.5, y - 6.5)
            if d <= 1.0:
                c.px(x, y, WHITE)
            elif d <= 2.2:
                c.px(x, y, PLASMA)
            elif 3.0 < d <= 4.4:
                c.px(x, y, PLASMA)
    # 右侧大场强表（r≈4，白指针）
    c.big_dial(13.5, 4.5, 4.0, 55, rim="brass", face="dark", needle=WHITE)
    # 右下场强粗条
    c.simple_bar(11, 10, 14, 13, 0.65, PLASMA)


def _aggregation_field_side(c):
    c.flat()
    # 上下 2 根 3px 粗铜母排
    c.simple_pipe_h(1, 0, 15, COPPER, w=3)
    c.simple_pipe_h(12, 0, 15, COPPER, w=3)
    # 大超导线圈块：黄铜框深腔 + 铜绕组 2 层 + 白超导芯
    c.simple_win(2, 4, 13, 11, rim="brass", cavity="dark")
    c.simple_pipe_h(5, 3, 12, COPPER, w=2)
    c.rect(4, 7, 11, 8, WHITE)
    c.simple_pipe_h(9, 3, 12, COPPER, w=2)


def _aggregation_field_top(c):
    c.flat()
    # 大场环圆：紫白核 + 内紫环 + 外粗紫环（同心）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 4.4:
                if 3.0 < d <= 4.4:
                    c.px(x, y, PLASMA)
                elif 1.0 < d <= 2.2:
                    c.px(x, y, PLASMA)
                elif d <= 1.0:
                    c.px(x, y, WHITE)
                else:
                    c.px(x, y, "dark")
    # 4 个发射极块（4×4 黄铜框 + 紫芯）
    for (x0, y0) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        c.frame(x0, y0, x0 + 3, y0 + 3, "brass")
        c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, PLASMA)


def _aggregation_field_back(c):
    c.flat()
    # 顶部粗警示条（2 行琥珀 / 2 行深色交替）
    c.simple_stripes(1, 1, 14, 6, AMBER, "dark", band=2)
    # 大百叶
    c.simple_vent(2, 8, 13, 14, c="dark", gap=1)


def _aggregation_field_bottom(c):
    c.flat()
    # 大绝缘底座窗（黄铜框 + 深腔）
    c.simple_win(1, 1, 14, 14, rim="brass", cavity="dark")
    # 4 个陶瓷柱块（角部 3×3 白块）
    for (x0, y0) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(x0, y0, x0 + 2, y0 + 2, WHITE)
    # 中央大陶瓷基座 + 黄铜端子
    c.rect(5, 5, 10, 10, WHITE)
    c.rect(7, 7, 8, 8, "brass")


# ══════════════════════════════════════════════════════════════════════════
# molecular_reassembler 分子重组仪：光束逐原子重排分子结构
# ══════════════════════════════════════════════════════════════════════════

def _molecular_reassembler_front(c):
    c.flat()
    # 大分子结构屏（黄铜框 + 深腔）
    c.simple_win(1, 1, 10, 12, rim="brass", cavity="dark")
    # 粗蓝六边形环（2–3px 厚）
    c.rect(4, 3, 7, 4, BLUE)
    c.rect(3, 4, 8, 4, BLUE)
    c.rect(2, 5, 3, 8, BLUE)
    c.rect(8, 5, 9, 8, BLUE)
    c.rect(3, 9, 8, 9, BLUE)
    c.rect(4, 10, 7, 10, BLUE)
    # 中心白分子核
    c.rect(5, 6, 6, 7, WHITE)
    # 右侧大稳定度表（r≈4，白指针）
    c.big_dial(13.5, 4.5, 4.0, 40, rim="brass", face="dark", needle=WHITE)
    # 右下稳定度粗条
    c.simple_bar(11, 10, 14, 13, 0.65, BLUE)


def _molecular_reassembler_side(c):
    c.flat()
    # 3px 粗进料管（左侧贯穿）
    c.simple_pipe_v(1, 0, 15, "brass", w=3)
    # 大蓝原料瓶：黄铜瓶塞 + 黄铜框玻璃腔 + 大蓝料液
    c.rect(8, 1, 11, 3, "brass")
    c.simple_win(5, 4, 14, 13, rim="brass", cavity="dark")
    c.rect(6, 7, 13, 12, BLUE)


def _molecular_reassembler_top(c):
    c.flat()
    # 大发射头圆：黄铜外环 + 深腔 + 蓝发射环 + 白芯
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.6:
                if d > 4.8:
                    c.px(x, y, "brass")
                elif d > 2.8:
                    c.px(x, y, "dark")
                elif d > 1.0:
                    c.px(x, y, BLUE)
                else:
                    c.px(x, y, WHITE)


def _molecular_reassembler_back(c):
    c.flat()
    # 顶部粗黄铜横梁
    c.simple_pipe_h(1, 0, 15, "brass", w=3)
    # 两根 3px 粗铜电缆
    c.simple_pipe_v(2, 4, 15, COPPER, w=3)
    c.simple_pipe_v(11, 4, 15, COPPER, w=3)
    # 中央大百叶
    c.simple_vent(5, 4, 10, 14, c="dark", gap=1)


def _molecular_reassembler_bottom(c):
    c.flat()
    # 大稳定架：2px 粗黄铜方框 + 深腔
    c.rect(1, 1, 14, 14, "brass")
    c.rect(3, 3, 12, 12, "dark")
    # 大水平仪块：蓝液柱 + 白气泡
    c.rect(5, 6, 10, 9, BLUE)
    c.rect(7, 7, 8, 8, WHITE)


# ══════════════════════════════════════════════════════════════════════════
# void_distillation_tower 虚空蒸馏塔：负压下蒸馏虚空馏分
# ══════════════════════════════════════════════════════════════════════════

def _void_distillation_tower_front(c):
    c.flat()
    # 大虚空塔剖面窗（黄铜框 + 深腔，内区 8×11）
    c.simple_win(1, 1, 10, 13, rim="brass", cavity="dark")
    # 上层紫色馏分大块
    c.rect(3, 2, 8, 3, PLASMA)
    # 第 1 层粗塔板
    c.rect(2, 4, 9, 5, "brass")
    # 中层旋涡大块（深孔涡眼）
    c.rect(3, 6, 8, 9, PLASMA)
    c.rect(5, 7, 6, 8, "dark")
    # 第 2 层粗塔板
    c.rect(2, 10, 9, 11, "brass")
    # 右侧大负压表（r≈4，白指针偏负压侧）
    c.big_dial(13.5, 4.5, 4.0, 310, rim="brass", face="dark", needle=WHITE)
    # 右下负压粗条
    c.simple_bar(11, 10, 14, 13, 0.45, PLASMA)


def _void_distillation_tower_side(c):
    c.flat()
    # 3px 粗虚空导管（左侧贯穿）
    c.simple_pipe_v(1, 0, 15, "brass", w=3)
    # 大冷凝器块：黄铜框深腔 + 3 根 2px 粗紫冷凝管
    c.simple_win(4, 2, 14, 13, rim="brass", cavity="dark")
    c.rect(6, 4, 7, 11, PLASMA)
    c.rect(9, 4, 10, 11, PLASMA)
    c.rect(12, 4, 13, 11, PLASMA)


def _void_distillation_tower_top(c):
    c.flat()
    # 大抽口圆旋涡：黄铜外环 + 深腔 + 粗紫涡环 + 紫涡心
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.6:
                if d > 5.52:
                    c.px(x, y, "brass")
                elif d > 4.3:
                    c.px(x, y, "dark")
                elif d > 2.55:
                    c.px(x, y, PLASMA)
                elif d > 1.58:
                    c.px(x, y, "dark")
                else:
                    c.px(x, y, PLASMA)


def _void_distillation_tower_back(c):
    c.flat()
    # 大警示牌：黄铜框 + 深底 + 粗阶梯琥珀警示三角
    c.simple_win(3, 1, 12, 7, rim="brass", cavity="dark")
    c.rect(7, 2, 8, 3, AMBER)
    c.rect(6, 4, 9, 4, AMBER)
    c.rect(5, 5, 10, 5, AMBER)
    c.rect(4, 6, 11, 6, AMBER)
    # 大百叶
    c.simple_vent(2, 8, 13, 13, c="dark", gap=1)


def _void_distillation_tower_bottom(c):
    c.flat()
    # 大暗色锚座
    c.rect(2, 2, 13, 13, "dark")
    # 4 个锚栓大块（4×4 黄铜）
    for (x0, y0) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        c.rect(x0, y0, x0 + 3, y0 + 3, "brass")


DESIGNS = {
    "aggregation_field": {
        "desc": "强场线圈约束聚合超固态奇异物质",
        "front": _aggregation_field_front,
        "side": _aggregation_field_side,
        "top": _aggregation_field_top,
        "back": _aggregation_field_back,
        "bottom": _aggregation_field_bottom,
    },
    "molecular_reassembler": {
        "desc": "光束逐原子重排分子结构",
        "front": _molecular_reassembler_front,
        "side": _molecular_reassembler_side,
        "top": _molecular_reassembler_top,
        "back": _molecular_reassembler_back,
        "bottom": _molecular_reassembler_bottom,
    },
    "void_distillation_tower": {
        "desc": "负压下蒸馏虚空馏分",
        "front": _void_distillation_tower_front,
        "side": _void_distillation_tower_side,
        "top": _void_distillation_tower_top,
        "back": _void_distillation_tower_back,
        "bottom": _void_distillation_tower_bottom,
    },
}
