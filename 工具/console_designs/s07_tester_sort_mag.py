# -*- coding: utf-8 -*-
"""s07 减法重绘：tester（探针卡测试分选）/ sorting_table（倾斜振动分选摇床）/
magnetic_press（磁场取向压机）三台中控台 16×16 五面。

约束：每面展开后 3–7 色；只用 body / edge / brass / dark + 最多 2 个字面色；
无孤立像素（每色 ≥2 个 4 邻连通像素）；只用简化元件 + 底层 rect/frame/px。"""
import math

from console_term_lib import *


def _circle(c, cx, cy, ro, ri=None, rim="brass", inner="dark"):
    """粗圆环：ro 外半径内填 rim，ri 以内填 inner（ri=None 时只画圆环）。"""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= ro:
                if ri is None or d > ri:
                    c.px(x, y, rim)
                else:
                    c.px(x, y, inner)


# ══════════════════════════════════════════════════════════════════════════
# tester —— 探针卡电性测试分选
# ══════════════════════════════════════════════════════════════════════════
def _tester_front(c):
    """正面：大探针卡窗（粗针阵块 + 大金焊盘块）+ 右侧大 PASS/FAIL 方块。"""
    c.flat(border=True, bevel=False)
    c.simple_win(1, 1, 10, 14, rim="brass", cavity="dark")
    # 粗针阵块：三列 2px 宽探针块
    c.rect(2, 2, 3, 5, "brass")
    c.rect(5, 2, 6, 5, "brass")
    c.rect(8, 2, 9, 5, "brass")
    # 大金焊盘块
    c.rect(2, 8, 9, 11, "brass")
    # 右侧 PASS / FAIL 大方块
    c.rect(11, 1, 14, 14, "dark")
    c.rect(11, 2, 14, 6, GREEN)
    c.rect(11, 9, 14, 13, RED)


def _tester_side(c):
    """侧面：大测试插座（金触点）+ 3px 粗排线。"""
    c.flat(border=True, bevel=False)
    c.simple_win(1, 1, 8, 14, rim="brass", cavity="dark")
    # 大测试插座触点
    c.rect(2, 3, 3, 6, "brass")
    c.rect(6, 3, 7, 6, "brass")
    c.rect(2, 9, 7, 12, "brass")
    # 3px 粗排线
    c.simple_pipe_h(10, 8, 14, c="brass", w=3)


def _tester_top(c):
    """顶面：大探针龙门（横梁 + 双立柱）+ 大针卡块。"""
    c.flat(border=True, bevel=False)
    c.rect(1, 2, 14, 4, "brass")      # 龙门横梁 3px
    c.rect(2, 5, 4, 14, "brass")      # 左立柱 3px
    c.rect(11, 5, 13, 14, "brass")    # 右立柱 3px
    c.rect(5, 6, 10, 12, "dark")      # 针卡座
    c.rect(6, 8, 9, 10, "brass")      # 大针卡块


def _tester_back(c):
    """背面：大风扇圆（粗环 + 十字叶片）+ 粗百叶。"""
    c.flat(border=True, bevel=False)
    _circle(c, 8, 5.5, 4.4, 1.8, "brass", "dark")
    c.rect(4, 5, 11, 6, "brass")      # 横叶片 2px
    c.rect(7, 1, 8, 9, "brass")       # 竖叶片 2px
    c.simple_vent(1, 10, 14, 14, c="dark", gap=1)


def _tester_bottom(c):
    """底面：4 个调平脚块 + 大水平仪块。"""
    c.flat(border=True, bevel=False)
    for (x0, y0) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        c.simple_win(x0, y0, x0 + 3, y0 + 3, rim="brass", cavity="dark")
    c.simple_win(5, 5, 10, 10, rim="brass", cavity="dark")
    c.rect(6, 7, 9, 8, GREEN)         # 水平气泡大块


# ══════════════════════════════════════════════════════════════════════════
# sorting_table —— 倾斜振动分选摇床
# ══════════════════════════════════════════════════════════════════════════
def _sorting_front(c):
    """正面：大倾斜筛网窗（粗菱形网 + 3 个大矿石块）+ 右侧大品位表。"""
    c.flat(border=True, bevel=False)
    c.simple_win(1, 1, 10, 14, rim="brass", cavity="dark")
    # 粗菱形筛网（2px 粗双斜线）
    for x in range(2, 10):
        for y in range(2, 14):
            if ((x + y + 1) % 5) < 2 or ((x - y + 1) % 5) < 2:
                c.px(x, y, "brass")
    # 大矿石块 ×3
    c.rect(5, 2, 7, 4, ORANGE)
    c.rect(2, 6, 4, 8, ORANGE)
    c.rect(6, 9, 8, 11, ORANGE)
    # 右侧大品位表（递减柱）
    c.rect(11, 1, 14, 14, "dark")
    c.rect(11, 2, 14, 4, GREEN)
    c.rect(11, 6, 13, 8, GREEN)
    c.rect(11, 10, 12, 12, GREEN)


def _sorting_side(c):
    """侧面：大皮带（上下粗带）+ 双滚筒圆。"""
    c.flat(border=True, bevel=False)
    c.rect(4, 4, 11, 5, "brass")      # 上带 2px
    c.rect(4, 12, 11, 13, "brass")    # 下带 2px
    _circle(c, 4, 9, 3.9, 2.3, "brass", "dark")
    _circle(c, 11, 9, 3.9, 2.3, "brass", "dark")
    c.rect(4, 9, 5, 10, "brass")      # 左轮毂 2×2
    c.rect(11, 9, 12, 10, "brass")    # 右轮毂 2×2


def _sorting_top(c):
    """顶面：大筛床（粗横栅条）+ 大偏心轮圆。"""
    c.flat(border=True, bevel=False)
    c.simple_win(1, 1, 6, 14, rim="brass", cavity="dark")
    c.rect(2, 4, 5, 5, "brass")
    c.rect(2, 8, 5, 9, "brass")
    c.rect(2, 12, 5, 13, "brass")
    c.big_dial(11, 8, 3.6, 20, rim="brass", face="dark", needle=AMBER)


def _sorting_back(c):
    """背面：大振动电机圆 + 粗百叶。"""
    c.flat(border=True, bevel=False)
    c.big_dial(8, 5, 3.8, 20, rim="brass", face="dark", needle=AMBER)
    c.simple_vent(1, 10, 14, 14, c="dark", gap=1)


def _sorting_bottom(c):
    """底面：4 个弹簧支座大块。"""
    c.flat(border=True, bevel=False)
    for (x0, y0) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        c.simple_win(x0, y0, x0 + 3, y0 + 3, rim="brass", cavity="dark")


# ══════════════════════════════════════════════════════════════════════════
# magnetic_press —— 磁场取向压机
# ══════════════════════════════════════════════════════════════════════════
def _mag_front(c):
    """正面：大磁感线窗（青色 2px 粗闭环场线 + 中间样品大块）+ 右侧大电流表。"""
    c.flat(border=True, bevel=False)
    c.simple_win(1, 1, 9, 14, rim="brass", cavity="dark")
    # 青色粗闭环场线（双层框 = 2px 厚闭环）
    c.frame(2, 3, 8, 12, CYAN)
    c.frame(3, 4, 7, 11, CYAN)
    # 中间样品大块
    c.rect(4, 6, 6, 9, "brass")
    # 右侧大电流表
    c.big_dial(11.5, 8, 3.0, 30, rim="brass", face="dark", needle=AMBER)


def _mag_side(c):
    """侧面：2 条 3px 粗铜母排 + 2 个大电容柱。"""
    c.flat(border=True, bevel=False)
    c.simple_pipe_v(1, 1, 14, c=COPPER, w=3)    # 左铜母排
    c.simple_pipe_v(12, 1, 14, c=COPPER, w=3)   # 右铜母排
    for x0 in (5, 9):
        c.rect(x0, 2, x0 + 2, 3, "brass")       # 电容上端盖
        c.rect(x0, 4, x0 + 2, 11, "dark")       # 电容柱身
        c.rect(x0, 12, x0 + 2, 13, "brass")     # 电容下端盖


def _mag_top(c):
    """顶面：大铜线圈圆环 + 中央压头。"""
    c.flat(border=True, bevel=False)
    _circle(c, 8, 8, 6.65, ri=None, rim="brass")  # 2px 粗铜线圈环
    c.rect(6, 6, 9, 9, "dark")                   # 压头 4×4
    c.rect(7, 7, 8, 8, "brass")                  # 压头中心 2×2


def _mag_back(c):
    """背面：大整流器块（双黄铜端子）+ 粗翅片。"""
    c.flat(border=True, bevel=False)
    c.rect(2, 2, 13, 7, "dark")       # 整流器块 12×6
    c.rect(3, 3, 5, 6, "brass")       # 左端子
    c.rect(10, 3, 12, 6, "brass")     # 右端子
    c.simple_vent(1, 9, 14, 13, c="dark", gap=1)


def _mag_bottom(c):
    """底面：大底座 + 大接地块。"""
    c.flat(border=True, bevel=False)
    c.rect(1, 1, 14, 9, "dark")       # 大底座
    c.rect(2, 11, 13, 14, "brass")    # 接地铜块


DESIGNS = {
    "tester": {
        "desc": "探针卡电性测试分选中控台（减法重绘）",
        "front": _tester_front,
        "side": _tester_side,
        "top": _tester_top,
        "back": _tester_back,
        "bottom": _tester_bottom,
    },
    "sorting_table": {
        "desc": "倾斜振动分选摇床中控台（减法重绘）",
        "front": _sorting_front,
        "side": _sorting_side,
        "top": _sorting_top,
        "back": _sorting_back,
        "bottom": _sorting_bottom,
    },
    "magnetic_press": {
        "desc": "磁场取向压机中控台（减法重绘）",
        "front": _mag_front,
        "side": _mag_side,
        "top": _mag_top,
        "back": _mag_back,
        "bottom": _mag_bottom,
    },
}
