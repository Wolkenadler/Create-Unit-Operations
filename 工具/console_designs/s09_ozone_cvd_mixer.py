# -*- coding: utf-8 -*-
"""s09 臭氧发生器 / 气相沉积炉 / 气体混配器 —— 中控台 16×16 减法重绘贴图。

每面 3–7 色：只用 body / edge / brass / dark + 少量字面色；
只用 flat / simple_win / big_dial / simple_vent / simple_stripes /
simple_pipe_h / simple_pipe_v 与底层 rect/hline/vline/frame/box/px/fill。
"""
from console_term_lib import *

CERAMIC = "#e6e0d0"


# ══════════════════════════════════════════════════════════════════
# 1) ozone_generator —— 臭氧发生器
# ══════════════════════════════════════════════════════════════════

def _ozone_generator_front(c):
    c.flat(border=True, bevel=False)
    # 大放电室窗（左）：窗口 1..7 × 2..13，内腔 2..6 × 3..12
    c.simple_win(1, 2, 7, 13, rim="brass", cavity="dark")
    # 两条粗电极（上下极板，各 5×2）
    c.rect(2, 3, 6, 4, "brass")
    c.rect(2, 11, 6, 12, "brass")
    # 紫蓝电晕大块：VIOLET 底块 5×6 + ARC 内芯 3×4
    c.rect(2, 5, 6, 10, VIOLET)
    c.rect(3, 6, 5, 9, ARC)
    # 右侧大高压表
    c.big_dial(11, 5, 3.5, 75, rim="brass", face="dark", needle=AMBER)


def _ozone_generator_side(c):
    c.flat(border=True, bevel=False)
    # 3px 粗氧气管（顶部横管）
    c.simple_pipe_h(1, 1, 14, c=CYAN, w=3)
    # 散热腔底板
    c.rect(1, 4, 14, 14, "dark")
    # 4 条 2px 粗散热鳍
    for y in (4, 7, 10, 13):
        c.rect(2, y, 13, y + 1, "brass")


def _ozone_generator_top(c):
    c.flat(border=True, bevel=False)
    # 大高压套管：同心粗陶瓷环
    c.frame(2, 2, 13, 13, "brass")      # 外 brass 环 2px
    c.frame(3, 3, 12, 12, "brass")
    c.frame(4, 4, 11, 11, CERAMIC)      # 陶瓷环 2px
    c.frame(5, 5, 10, 10, CERAMIC)
    c.rect(6, 6, 9, 9, "dark")          # 中心套管孔 4×4


def _ozone_generator_back(c):
    c.flat(border=True, bevel=False)
    # 大风扇圆：brass 外圈 + dark 盘面 + 粗叶片 + 琥珀指针
    c.big_dial(8, 5, 4, 45, rim="brass", face="dark", needle=AMBER)
    c.rect(5, 5, 6, 6, "brass")
    c.rect(10, 5, 11, 6, "brass")
    # 粗警示条
    c.simple_stripes(1, 12, 14, 14, c1=AMBER, c2="dark", band=2)


def _ozone_generator_bottom(c):
    c.flat(border=True, bevel=False)
    # 4 大绝缘陶瓷脚（3×3）
    for (x, y) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(x, y, x + 2, y + 2, CERAMIC)
    # 粗接地排（3px 横排）
    c.simple_pipe_h(6, 1, 14, c="brass", w=3)


# ══════════════════════════════════════════════════════════════════
# 2) cvd_furnace —— 气相沉积炉
# ══════════════════════════════════════════════════════════════════

def _cvd_furnace_front(c):
    c.flat(border=True, bevel=False)
    # 大反应腔窗（左）：窗口 1..8 × 2..13，内腔 2..7 × 3..12
    c.simple_win(1, 2, 8, 13, rim="brass", cavity="dark")
    # 2px 粗气流线（两条竖直流入）
    c.rect(2, 3, 3, 7, CYAN)
    c.rect(6, 3, 7, 7, CYAN)
    # 晶圆大块（brass 6×2）
    c.rect(2, 8, 7, 9, "brass")
    # 加热大块（ORANGE 6×3）
    c.rect(2, 10, 7, 12, ORANGE)
    # 右侧 2 根粗流量计竖管（液柱大块：橙 / 青）
    c.rect(9, 1, 11, 2, "brass")        # A 顶盖
    c.rect(9, 3, 11, 4, "dark")         # A 空腔
    c.rect(9, 5, 11, 14, ORANGE)        # A 液柱
    c.rect(12, 1, 14, 2, "brass")       # B 顶盖
    c.rect(12, 3, 14, 7, "dark")        # B 空腔
    c.rect(12, 8, 14, 14, CYAN)         # B 液柱


def _cvd_furnace_side(c):
    c.flat(border=True, bevel=False)
    # 大前驱体气瓶
    c.rect(7, 1, 8, 1, "brass")         # 瓶阀颈
    c.rect(6, 2, 9, 2, BLUE)            # 瓶肩
    c.rect(5, 3, 10, 3, BLUE)
    c.rect(4, 4, 11, 12, BLUE)          # 瓶身
    c.rect(5, 6, 10, 8, "dark")         # 标签块
    c.rect(6, 7, 9, 7, "brass")         # 标签横条
    c.rect(3, 13, 12, 14, "brass")      # 瓶座


def _cvd_furnace_top(c):
    c.flat(border=True, bevel=False)
    # 排气短颈
    c.rect(6, 0, 9, 1, "brass")
    # 大排气罩：brass 外框 + dark 内腔
    c.box(2, 2, 13, 13, "dark", "brass")
    # 粗百叶（brass 2px 条 × 3）
    c.simple_vent(4, 4, 11, 11, c="brass", gap=1)


def _cvd_furnace_back(c):
    c.flat(border=True, bevel=False)
    # 粗排气管：3px 横管 + 3px 立管
    c.simple_pipe_h(1, 1, 14, c="brass", w=3)
    c.simple_pipe_v(12, 1, 14, c="brass", w=3)
    # 粗百叶
    c.rect(2, 5, 10, 13, "dark")
    c.simple_vent(3, 6, 9, 12, c="brass", gap=1)


def _cvd_furnace_bottom(c):
    c.flat(border=True, bevel=False)
    # 大加热盘（左）
    c.box(1, 1, 9, 9, "dark", "brass")
    c.rect(3, 3, 7, 7, ORANGE)
    # 排水块（右）
    c.box(10, 1, 14, 9, "dark", "brass")
    c.rect(11, 5, 13, 8, CYAN)
    # 粗排水横管
    c.simple_pipe_h(12, 1, 14, c="brass", w=3)


# ══════════════════════════════════════════════════════════════════
# 3) gas_mixer —— 气体混配器
# ══════════════════════════════════════════════════════════════════

def _gas_mixer_front(c):
    c.flat(border=True, bevel=False)
    # 大混合室视窗
    c.simple_win(1, 1, 14, 14, rim="brass", cavity="dark")
    # 3 条粗彩色进气条
    c.rect(3, 2, 4, 6, GREEN)
    c.rect(7, 2, 8, 5, BLUE)
    c.rect(11, 2, 12, 6, ORANGE)
    # 中央混合大块（brass）+ 底部出料粗条
    c.rect(5, 6, 10, 9, "brass")
    c.rect(7, 10, 8, 13, "brass")


def _gas_mixer_side(c):
    c.flat(border=True, bevel=False)
    # 3 根 3px 粗彩色进气管（绿 / 蓝 / 橙）
    c.simple_pipe_h(2, 1, 14, c=GREEN, w=3)
    c.simple_pipe_h(6, 1, 14, c=BLUE, w=3)
    c.simple_pipe_h(10, 1, 14, c=ORANGE, w=3)
    # 双管卡（brass 2px 竖条）
    c.rect(7, 1, 8, 14, "brass")


def _gas_mixer_top(c):
    c.flat(border=True, bevel=False)
    # 3 根粗立管（绿 / 蓝 / 橙，各 3px 宽）
    c.simple_pipe_v(1, 1, 6, c=GREEN, w=3)
    c.simple_pipe_v(6, 1, 6, c=BLUE, w=3)
    c.simple_pipe_v(11, 1, 6, c=ORANGE, w=3)
    # 大歧管（brass 4px 横梁）
    c.simple_pipe_h(7, 1, 14, c="brass", w=4)
    # 出料立管
    c.simple_pipe_v(6, 11, 14, c="brass", w=3)


def _gas_mixer_back(c):
    c.flat(border=True, bevel=False)
    # 大百叶
    c.box(1, 1, 14, 8, "dark", "brass")
    c.simple_vent(3, 2, 12, 7, c="brass", gap=1)
    # 铭牌块（brass 大板 + 两道 dark 凹槽）
    c.rect(2, 10, 13, 13, "brass")
    c.rect(4, 11, 6, 12, "dark")
    c.rect(9, 11, 11, 12, "dark")


def _gas_mixer_bottom(c):
    c.flat(border=True, bevel=False)
    # 4 调平脚（brass 3×3）
    for (x, y) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(x, y, x + 2, y + 2, "brass")
    # 水平仪大块
    c.box(4, 5, 11, 10, "dark", "brass")
    c.rect(5, 7, 10, 8, GREEN)


DESIGNS = {
    "ozone_generator": {
        "desc": "高压放电把 O₂ 转为 O₃",
        "front": _ozone_generator_front,
        "side": _ozone_generator_side,
        "top": _ozone_generator_top,
        "back": _ozone_generator_back,
        "bottom": _ozone_generator_bottom,
    },
    "cvd_furnace": {
        "desc": "前驱体气相沉积成膜",
        "front": _cvd_furnace_front,
        "side": _cvd_furnace_side,
        "top": _cvd_furnace_top,
        "back": _cvd_furnace_back,
        "bottom": _cvd_furnace_bottom,
    },
    "gas_mixer": {
        "desc": "三路进气按比例混配",
        "front": _gas_mixer_front,
        "side": _gas_mixer_side,
        "top": _gas_mixer_top,
        "back": _gas_mixer_back,
        "bottom": _gas_mixer_bottom,
    },
}
