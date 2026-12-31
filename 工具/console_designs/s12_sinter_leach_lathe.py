# -*- coding: utf-8 -*-
"""s12：sintering_furnace / leaching_vat / lathe 三台中控台 16×16 减法重绘。

每面仅用 token body / edge / brass / dark + 1–2 个字面色（≤238），3–7 色，无孤立像素。
只用简化元件：flat / simple_win / big_dial / simple_bar / simple_vent /
simple_pipe_h/v 与底层 rect / hline / vline / frame / box / px / fill。
"""
import math

from console_term_lib import *

# ── 本文件字面色（逐通道 ≤238）──────────────────────────────────────────────
EMBER = "#e0873c"      # 烧结发热体 / 表针
BLANK = "#b8a890"      # 叠放坯件
GRAPHITE = "#34373c"   # 石墨隔热脚
CERAMIC = "#c8b490"    # 陶瓷垫块
SLURRY_L = "#c8c05a"   # 矿浆上层
SLURRY_D = "#7a7038"   # 矿浆下层
ACID = "#b8d04a"       # 酸液
COOL = "#4fa8c8"       # 冷却液
STEEL_M = "#8a929a"    # 工件粗条
GOLD = "#e8c45a"       # 刀尖 / 转速针 / 屑块
CABLE_R = "#8e2a1c"    # 电源电缆
COPPER = "#c8773a"     # 铜冷却管


# ═══════════════════════════════════════════════════════════════════════════
# 1. sintering_furnace 烧结炉
# ═══════════════════════════════════════════════════════════════════════════
def _sf_front(c):
    c.flat(border=True)
    # 大烧结腔窗：内区 2..7 × 3..12
    c.simple_win(1, 2, 8, 13, rim="brass", cavity="dark")
    # 两条粗发热体（各 2 行）
    c.rect(2, 3, 7, 4, EMBER)
    c.rect(2, 11, 7, 12, EMBER)
    # 叠放坯件大块（4×4）
    c.rect(3, 6, 6, 9, BLANK)
    # 右侧大真空表
    c.big_dial(11.5, 4, 2.8, 120, rim="brass", face="dark", needle=EMBER)
    # 右侧真空度粗条
    c.simple_bar(9, 9, 14, 12, 0.7, EMBER)


def _sf_side(c):
    c.flat(border=True)
    # 3px 粗电源电缆（红） + 3px 铜冷却管
    c.simple_pipe_v(2, 1, 14, c=CABLE_R, w=3)
    c.simple_pipe_v(10, 1, 14, c=COPPER, w=3)
    # 黄铜卡箍
    c.rect(1, 7, 5, 8, "brass")
    c.rect(9, 7, 13, 8, "brass")


def _sf_top(c):
    c.flat(border=True)
    # 大抽真空口圆法兰：黄铜外环 + 深腔 + 黄铜中心芯
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.2:
                if d > 3.6:
                    c.px(x, y, "brass")
                elif d <= 1.5:
                    c.px(x, y, "brass")
                else:
                    c.px(x, y, "dark")


def _sf_back(c):
    c.flat(border=True)
    # 大百叶（2px 条 + 1px 缝）
    c.simple_vent(2, 2, 8, 13, c="edge", gap=1)
    # 大压力表
    c.big_dial(11.5, 7.5, 3.0, 300, rim="brass", face="dark", needle=EMBER)


def _sf_bottom(c):
    c.flat(border=True)
    # 4 个大石墨隔热脚（3×3）
    for (x0, y0) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(x0, y0, x0 + 2, y0 + 2, GRAPHITE)
    # 大陶瓷垫块（6×6）
    c.rect(5, 5, 10, 10, CERAMIC)


# ═══════════════════════════════════════════════════════════════════════════
# 2. leaching_vat 浸出槽
# ═══════════════════════════════════════════════════════════════════════════
def _lv_front(c):
    c.flat(border=True)
    # 大浸出槽窗：内区 2..8 × 3..12
    c.simple_win(1, 2, 9, 13, rim="brass", cavity="dark")
    # 矿浆分层大块
    c.rect(2, 10, 8, 12, SLURRY_D)
    c.rect(2, 8, 8, 9, SLURRY_L)
    # 粗搅拌轴（2px 宽）
    c.rect(5, 3, 6, 11, "brass")
    # 2 片大桨叶
    c.rect(2, 4, 4, 5, "brass")
    c.rect(7, 6, 8, 7, "brass")
    # 右侧粗液位管
    c.simple_win(11, 2, 14, 13, rim="brass", cavity="dark")
    c.rect(12, 7, 13, 12, SLURRY_L)


def _lv_side(c):
    c.flat(border=True)
    # 大酸罐
    c.frame(1, 1, 9, 14, "brass")
    c.rect(2, 2, 8, 13, "dark")
    c.rect(2, 9, 8, 13, ACID)
    # 视液镜大块
    c.simple_win(10, 3, 14, 12, rim="brass", cavity="dark")
    c.rect(11, 8, 13, 11, ACID)


def _lv_top(c):
    c.flat(border=True)
    # 大搅拌电机圆
    c.big_dial(7.5, 7.5, 5.0, 45, rim="brass", face="dark", needle="brass")


def _lv_back(c):
    c.flat(border=True)
    # 百叶
    c.simple_vent(2, 2, 7, 9, c="edge", gap=1)
    # 粗排液管（3px 水平 + 3px 竖支管）
    c.simple_pipe_v(10, 4, 10, c="brass", w=3)
    c.simple_pipe_h(11, 2, 13, c="brass", w=3)
    # 管口深色法兰
    c.rect(13, 10, 14, 14, "dark")


def _lv_bottom(c):
    c.flat(border=True)
    # 大围堰格栅
    c.rect(1, 1, 14, 14, "dark")
    c.frame(1, 1, 14, 14, "brass")
    c.rect(2, 5, 13, 6, "brass")
    c.rect(2, 9, 13, 10, "brass")
    c.rect(4, 2, 5, 13, "brass")
    c.rect(10, 2, 11, 13, "brass")
    # 积水块
    c.rect(6, 7, 9, 8, SLURRY_L)


# ═══════════════════════════════════════════════════════════════════════════
# 3. lathe 车床
# ═══════════════════════════════════════════════════════════════════════════
def _lt_front(c):
    c.flat(border=True)
    # 大卡盘工件车刀窗：内区 2..7 × 3..12
    c.simple_win(1, 2, 8, 13, rim="brass", cavity="dark")
    # 粗卡盘
    c.rect(2, 3, 3, 11, "brass")
    # 工件粗条
    c.rect(4, 6, 7, 8, STEEL_M)
    # 刀架 + 金刀尖块
    c.rect(4, 10, 7, 11, "brass")
    c.rect(6, 9, 7, 10, GOLD)
    # 右侧大转速表
    c.big_dial(11.5, 4.5, 3.0, 120, rim="brass", face="dark", needle=GOLD)
    # 进给粗条
    c.simple_bar(9, 9, 14, 12, 0.6, STEEL_M)


def _lt_side(c):
    c.flat(border=True)
    # 大冷却液箱
    c.frame(1, 1, 8, 14, "brass")
    c.rect(2, 2, 7, 13, "dark")
    c.rect(2, 7, 7, 13, COOL)
    # 3px 粗管
    c.simple_pipe_v(11, 2, 13, c="brass", w=3)


def _lt_top(c):
    c.flat(border=True)
    # 大齿轮箱（深色箱板 + 黄铜大齿轮）
    c.rect(1, 2, 8, 9, "dark")
    c.big_dial(4.5, 5.5, 2.8, 30, rim="brass", face="dark", needle="brass")
    # 2 根粗拨杆
    c.rect(9, 2, 10, 9, "brass")
    c.rect(8, 10, 10, 12, "dark")
    c.rect(13, 2, 14, 9, "brass")
    c.rect(12, 10, 14, 12, "dark")


def _lt_back(c):
    c.flat(border=True)
    # 百叶
    c.simple_vent(2, 2, 7, 13, c="edge", gap=1)
    # 大电机圆
    c.big_dial(11.5, 7.5, 3.0, 45, rim="brass", face="dark", needle="brass")


def _lt_bottom(c):
    c.flat(border=True)
    # 大接屑盘
    c.frame(1, 3, 14, 9, "brass")
    c.rect(2, 4, 13, 8, "dark")
    c.rect(8, 6, 10, 7, GOLD)
    # 调平脚块（4 个 2×3）
    for x0 in (1, 5, 9, 13):
        c.rect(x0, 11, x0 + 1, 13, "brass")


DESIGNS = {
    "sintering_furnace": {
        "front": _sf_front,
        "side": _sf_side,
        "top": _sf_top,
        "back": _sf_back,
        "bottom": _sf_bottom,
        "desc": "烧结炉：front 大烧结腔窗（两条粗发热体+叠放坯件大块）+右侧大真空表；"
                "side 3px 电源电缆+3px 铜冷却管；top 大抽真空口圆法兰；"
                "back 大百叶+大压力表；bottom 4 个大石墨隔热脚+大陶瓷垫块。",
    },
    "leaching_vat": {
        "front": _lv_front,
        "side": _lv_side,
        "top": _lv_top,
        "back": _lv_back,
        "bottom": _lv_bottom,
        "desc": "浸出槽：front 大浸出槽窗（粗搅拌轴+2 片大桨叶+矿浆分层大块）+右侧粗液位管；"
                "side 大酸罐+视液镜大块；top 大搅拌电机圆；"
                "back 粗排液管+百叶；bottom 大围堰格栅+积水块。",
    },
    "lathe": {
        "front": _lt_front,
        "side": _lt_side,
        "top": _lt_top,
        "back": _lt_back,
        "bottom": _lt_bottom,
        "desc": "车床：front 大卡盘工件车刀窗（粗卡盘+工件粗条+金刀尖块）+右侧大转速表；"
                "side 大冷却液箱+3px 粗管；top 大齿轮箱+2 根粗拨杆；"
                "back 大电机圆+百叶；bottom 大接屑盘+调平脚块。",
    },
}
