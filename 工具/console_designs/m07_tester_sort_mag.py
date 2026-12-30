# -*- coding: utf-8 -*-
"""m07：tester（探针卡电性测试分选）/ sorting_table（倾斜振动分选摇床）/
magnetic_press（磁场取向压机）三台中控台 16×16 五面逐像素绘制。"""
import math

from console_term_lib import *


# ══════════════════════════════════════════════════════════════════════════
# tester —— 探针卡电性测试分选
# ══════════════════════════════════════════════════════════════════════════
def _tester_front(c):
    """正面：探针卡观察窗（针阵压焊盘）+ 良品率 % 屏 + pass/fail 灯 + 电压表。"""
    c.chassis("tester_front")
    # 探针卡观察窗（内区 3..6 × 3..5）
    c.win(1, 1, 8, 7)
    c.hline(3, 6, 3, STEEL_M)          # 探针卡基板
    for x in (3, 4, 5, 6):
        c.px(x, 4, ARC)                # 探针针尖
        c.px(x, 5, GOLD)               # 晶圆焊盘
    # 右侧指示面板：pass/fail 灯 + 电压表
    c.box(9, 1, 14, 7, "dark", "edge")
    c.rect(10, 2, 11, 3, GREEN)        # PASS 绿灯
    c.px(10, 2, WHITE)
    c.rect(13, 2, 14, 3, RED)          # FAIL 红灯
    c.px(13, 2, WHITE)
    c.dial(11, 5.5, 1.6, -35, needle=AMBER)
    # 良品率 % 屏
    c.crt(1, 8, 14, 14)
    c.readout(2, 9, "98%", GREEN)


def _tester_side(c):
    """侧面：测试插座 + 彩虹排线 + 机种色标。"""
    c.chassis("tester_side")
    # 机种色标条
    c.tag(2, 1, 13, 2, CYAN)
    # 测试插座（DIP 插座，金触点）
    c.box(2, 3, 6, 10, "dark", "frameLo")
    c.px(4, 3, "seam")                 # 缺口标记
    for y in (5, 7, 9):
        c.px(3, y, GOLD)
        c.px(5, y, GOLD)
    c.px(1, 5, GOLD)
    c.px(1, 7, GOLD)
    c.px(1, 9, GOLD)
    # 排线连接器 + 彩虹排线
    c.vline(7, 5, 10, "frameHi")
    c.vline(7, 5, 10, "frameLo")
    c.rect(7, 5, 7, 10, "frameLo")
    c.hline(7, 7, 5, "frameHi")
    cols = (RED, ORANGE, AMBER, GREEN, CYAN, BLUE, VIOLET)
    for i, x in enumerate(range(8, 15)):
        c.vline(x, 6, 8, cols[i % len(cols)])
    c.hline(8, 14, 9, "dark")
    c.vline(8, 6, 9, "edge")
    c.vline(14, 6, 9, "edge")


def _tester_top(c):
    """顶面：探针龙门（双导轨 + 横梁）+ 针卡 PCB + 下探针针列。"""
    c.chassis("tester_top")
    # 龙门双导轨
    for x0 in (2, 12):
        c.rect(x0, 2, x0 + 1, 13, "frameLo")
        c.vline(x0, 2, 13, STEEL_HI)
        c.vline(x0 + 1, 2, 13, STEEL_LO)
    # 横梁
    c.rect(1, 6, 14, 8, STEEL_M)
    c.hline(1, 14, 6, STEEL_HI)
    c.hline(1, 14, 8, STEEL_LO)
    # 滑块 + 针卡 PCB（绿板金触点）
    c.box(5, 2, 10, 5, GREEN_D, "edge")
    c.px(6, 3, GOLD)
    c.px(8, 3, GOLD)
    c.px(10, 4, GOLD)
    c.px(7, 4, STEEL_HI)
    c.px(9, 4, WHITE)
    # 下探针针列
    for x in (5, 7, 9):
        c.vline(x, 9, 11, STEEL_HI)
        c.px(x, 11, ARC)


def _tester_back(c):
    """背面：圆形散热风扇 + 通风格栅 + 电源插座。"""
    c.chassis("tester_back")
    # 散热风扇（圆心 5,7）
    for y in range(1, 14):
        for x in range(1, 11):
            d = math.hypot(x - 5, y - 7)
            if 3.2 < d <= 4.2:
                c.px(x, y, "frameLo")
            elif d <= 3.2:
                c.px(x, y, "dark")
    for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        c.line(5, 7, 5 + dx * 2, 7 + dy * 2, STEEL_M)
        c.px(5 + dx * 2, 7 + dy * 2, STEEL_HI)
    c.rect(4, 6, 6, 8, "frameLo")
    c.px(5, 7, "brassHi")
    # 通风格栅
    c.box(9, 1, 14, 13, "dark", "frameLo")
    c.vent(10, 2, 13, 12, horizontal=True, dark_c="dark", hi_c="seam")
    # 电源插座
    c.rect(1, 12, 3, 13, "dark")
    c.px(1, 12, STEEL_HI)
    c.px(3, 13, STEEL_HI)


def _tester_bottom(c):
    """底面：四角精密调平脚 + 中央水平仪气泡座。"""
    c.chassis("tester_bottom")
    # 四角调平脚
    for fx, fy in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.box(fx, fy, fx + 2, fy + 2, "frameLo", "edge")
        c.px(fx + 1, fy + 1, "brassHi")
        c.px(fx, fy, "brassLo")
    # 调平螺杆（伸向中心）
    c.px(5, 3, "brass")
    c.px(10, 3, "brass")
    c.px(5, 12, "brass")
    c.px(10, 12, "brass")
    # 中央水平仪座
    c.box(5, 5, 10, 10, "dark", "frameLo")
    c.hline(6, 9, 7, GREEN_D)
    c.hline(6, 9, 8, GREEN_D)
    c.rect(7, 7, 8, 8, GREEN)
    c.px(7, 7, WHITE)
    c.px(5, 7, "brassHi")
    c.px(10, 8, "brassHi")


# ══════════════════════════════════════════════════════════════════════════
# sorting_table —— 倾斜振动分选摇床
# ══════════════════════════════════════════════════════════════════════════
def _sorting_front(c):
    """正面：倾斜筛网窗（网面 + 不同粒径矿石 + 振动箭头）+ 品位表 + 给料条。"""
    c.chassis("sorting_front")
    # 给料条（顶部输送矿石）
    c.rect(1, 1, 14, 2, "frameLo")
    c.hline(1, 14, 1, "frameHi")
    c.px(2, 1, COPPER_HI)
    c.px(2, 2, COPPER_LO)
    c.px(4, 1, AMBER)
    c.px(5, 1, GOLD)
    c.px(8, 1, STEEL_HI)
    c.px(8, 2, STEEL_LO)
    c.px(11, 1, COPPER)
    c.px(11, 2, COPPER_LO)
    # 倾斜筛网观察窗（内区 3..7 × 5..7）
    c.win(1, 3, 9, 9)
    # 菱形筛网
    c.line(3, 5, 5, 7, STEEL_LO)
    c.line(5, 5, 7, 7, STEEL_LO)
    c.line(3, 7, 5, 5, STEEL_LO)
    c.line(5, 7, 7, 5, STEEL_LO)
    # 大粒径矿石（2×2 铜矿）
    c.rect(3, 5, 4, 6, COPPER)
    c.px(3, 5, COPPER_HI)
    c.px(4, 6, COPPER_LO)
    # 中粒径矿石（金矿条）
    c.px(6, 5, GOLD)
    c.px(7, 5, AMBER_D)
    # 细粒径颗粒
    c.px(6, 7, GOLD)
    c.px(3, 7, STEEL_HI)
    # 振动方向箭头
    c.px(5, 6, AMBER)
    c.px(6, 6, AMBER)
    c.px(7, 6, AMBER_D)
    # 品位表（圆表 + 品位条）
    c.dial(12, 4.5, 2.1, 120, needle=GREEN)
    c.bar(10, 7, 14, 9, 0.65, GREEN)
    # 底部品位读数屏
    c.rect(1, 10, 14, 14, "screen")
    c.readout(2, 10, "65%", GREEN)


def _sorting_side(c):
    """侧面：出料皮带 + 双滚筒（带矿石）。"""
    c.chassis("sorting_side")
    # 皮带上下股
    c.rect(4, 3, 11, 4, STEEL_LO)
    c.hline(4, 11, 3, STEEL_HI)
    c.rect(4, 10, 11, 11, STEEL_LO)
    c.hline(4, 11, 11, "dark")
    # 双滚筒
    for cx in (4, 11):
        for y in range(1, 15):
            for x in range(1, 15):
                d = math.hypot(x - cx, y - 7)
                if 2.5 < d <= 3.4:
                    c.px(x, y, "frameLo")
                elif d <= 2.5:
                    c.px(x, y, "dark")
        c.hline(cx - 2, cx + 2, 7, STEEL_M)
        c.vline(cx, 5, 9, STEEL_M)
        c.px(cx, 7, "brassHi")
    # 皮带上的矿石
    c.px(6, 3, COPPER_HI)
    c.px(7, 3, COPPER)
    c.px(9, 3, GOLD)


def _sorting_top(c):
    """顶面：筛床（分格筛面 + 粗中细矿石）+ 偏心轮。"""
    c.chassis("sorting_top")
    # 筛床
    c.box(1, 2, 9, 13, "dark", "frameLo")
    # 筛面网纹
    for y in range(3, 13):
        for x in range(2, 9):
            if (x + y) % 2 == 0:
                c.px(x, y, "seam")
    # 横向分选挡条
    for y in (5, 8, 11):
        c.hline(2, 8, y, "frameLo")
    # 粗粒（大 2×2 铜矿）
    c.rect(2, 3, 3, 4, COPPER)
    c.px(2, 3, COPPER_HI)
    c.px(3, 4, COPPER_LO)
    # 中粒（2×2 金矿）
    c.rect(5, 6, 6, 7, GOLD)
    c.px(5, 6, WHITE)
    c.px(6, 7, AMBER_D)
    # 细粒
    c.px(3, 10, STEEL_HI)
    c.px(6, 9, GOLD)
    c.px(8, 10, STEEL_M)
    c.px(4, 12, STEEL_HI)
    c.px(7, 12, GOLD)
    # 偏心轮
    for y in range(1, 15):
        for x in range(9, 15):
            d = math.hypot(x - 12, y - 8)
            if 2.4 < d <= 3.3:
                c.px(x, y, "brass")
            elif d <= 2.4:
                c.px(x, y, "dark")
    c.line(12, 8, 12, 5, STEEL_M)
    c.line(12, 8, 14, 8, STEEL_M)
    c.line(12, 8, 10, 8, STEEL_M)
    c.rect(11, 7, 13, 9, "frameLo")
    c.px(12, 8, "brassHi")
    # 偏心配重块 + 曲柄销
    c.rect(12, 5, 13, 6, "brassHi")
    c.px(13, 5, "brassLo")
    c.px(13, 6, RED)
    # 连杆接到筛床
    c.line(9, 7, 11, 7, STEEL_HI)


def _sorting_back(c):
    """背面：振动电机（散热筋 + 偏心块）+ 通风格栅 + 电缆管。"""
    c.chassis("sorting_back")
    # 通风格栅（先画，避免压住偏心块）
    c.box(10, 1, 14, 9, "dark", "frameLo")
    c.vent(11, 2, 13, 8, horizontal=True, dark_c="dark", hi_c="seam")
    # 振动电机壳体
    c.box(1, 2, 7, 9, "frameLo", "edge")
    for x in (3, 5):
        c.vline(x, 3, 8, "dark")
    # 偏心块（挂在电机轴端）
    c.rect(8, 3, 9, 8, "brass")
    c.px(8, 3, "brassHi")
    c.px(9, 8, "brassLo")
    c.px(8, 5, "brassHi")
    c.px(9, 6, "dark")
    c.px(8, 6, "brassLo")
    # 安装底轨 + 螺栓
    c.rect(2, 10, 10, 11, "frameLo")
    c.hline(2, 10, 10, "frameHi")
    c.px(3, 11, "rivet")
    c.px(6, 11, "rivet")
    c.px(9, 11, "rivet")
    # 电缆管
    c.pipe_h(12, 1, 13, "steel")


def _sorting_bottom(c):
    """底面：四角弹簧支座 + 中央阻尼座。"""
    c.chassis("sorting_bottom")

    def spring(x0, y0):
        for i in range(5):
            if i % 2 == 0:
                c.hline(x0, x0 + 2, y0 + i, STEEL_HI)
            else:
                c.hline(x0 + 1, x0 + 3, y0 + i, STEEL_M)
        c.hline(x0, x0 + 3, y0 + 5, "frameLo")

    spring(2, 2)
    spring(10, 2)
    spring(2, 9)
    spring(10, 9)
    # 中央阻尼座
    c.box(6, 5, 9, 10, "frameLo", "edge")
    c.px(7, 6, "rivet")
    c.px(8, 9, "rivet")
    c.hline(7, 8, 7, "dark")
    c.hline(7, 8, 8, "dark")


# ══════════════════════════════════════════════════════════════════════════
# magnetic_press —— 磁场取向压机
# ══════════════════════════════════════════════════════════════════════════
def _mag_front(c):
    """正面：磁感线观察窗（样品 + 青色场线 + 取向箭头）+ 线圈电流表 + 合模压力条。"""
    c.chassis("mag_press_front")
    # 磁感线窗（内区 3..7 × 3..7）
    c.win(1, 1, 9, 9)
    # 青色磁感线闭环
    for x, y in ((3, 3), (7, 3), (3, 7), (7, 7)):
        c.px(x, y, CYAN_D)
    for x in (4, 5, 6):
        c.px(x, 3, CYAN)
        c.px(x, 7, CYAN)
    for y in (4, 5, 6):
        c.px(3, y, CYAN)
        c.px(7, y, CYAN)
    # 压坯样品 2×2
    c.rect(4, 5, 5, 6, COPPER)
    c.px(4, 5, COPPER_HI)
    c.px(5, 6, COPPER_LO)
    # 取向箭头（向上）
    c.px(6, 4, GOLD)
    c.px(6, 5, AMBER)
    c.px(6, 6, AMBER)
    # 线圈电流表
    c.dial(12, 4, 2.1, 65, needle=ORANGE)
    # 合模压力条
    c.bar(10, 7, 14, 10, 0.8, ORANGE)
    # 高压警示条
    c.hazard(2, 11, 13, 12)


def _mag_side(c):
    """侧面：三根铜母排 + 双电容组。"""
    c.chassis("mag_press_side")
    # 三根铜母排
    for y in (2, 6, 10):
        c.pipe_h(y, 1, 8, "copper")
    # 母排夹具螺栓
    for y in (3, 7, 11):
        c.px(4, y, "brassHi")
        c.px(7, y, "brassHi")
    # 母排到电容的引线
    c.px(9, 3, COPPER_HI)
    c.px(9, 7, COPPER_HI)
    c.px(9, 11, COPPER_HI)
    # 电容组（两只立式电容，色环区分）
    for x0, band in ((10, BLUE), (13, CYAN)):
        c.rect(x0, 3, x0 + 1, 11, "frameLo")
        c.vline(x0, 3, 11, STEEL_HI)
        c.hline(x0, x0 + 1, 3, WHITE)
        c.hline(x0, x0 + 1, 4, STEEL_HI)
        c.hline(x0, x0 + 1, 9, band)
        c.hline(x0, x0 + 1, 10, band)
        c.px(x0, 11, "edge")
        c.px(x0 + 1, 11, "edge")
    # 底部绝缘底座
    c.rect(9, 13, 14, 13, "frameLo")
    c.px(10, 13, "rivet")
    c.px(14, 13, "rivet")


def _mag_top(c):
    """顶面：铜线圈环（同心圆）+ 中央压头。"""
    c.chassis("mag_press_top")
    # 铜线圈环
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.0 < d <= 5.2:
                if x + y < 14:
                    c.px(x, y, COPPER_HI)
                elif x + y > 17:
                    c.px(x, y, COPPER_LO)
                else:
                    c.px(x, y, COPPER)
            elif d <= 4.0:
                c.px(x, y, "dark")
    # 中央压头（方形压模）
    c.box(5, 5, 10, 10, STEEL_M, "edge")
    c.frame(6, 6, 9, 9, STEEL_LO)
    c.rect(7, 7, 8, 8, "dark")
    c.px(7, 7, "brassHi")
    c.px(8, 8, "brassLo")
    # 四角压柱螺栓
    c.px(5, 5, STEEL_HI)
    c.px(10, 10, STEEL_LO)


def _mag_back(c):
    """背面：散热片 + 整流桥模块 + 直流输出母排。"""
    c.chassis("mag_press_back")
    # 散热片（竖向翅片）
    c.box(1, 2, 7, 12, "frameLo", "edge")
    c.vent(2, 3, 6, 11, horizontal=False, dark_c="dark", hi_c="frameHi")
    # 整流桥模块
    c.box(9, 2, 14, 7, "dark", "edge")
    for x in (10, 13):
        c.rect(x, 3, x, 4, STEEL_HI)
        c.px(x, 3, WHITE)
        c.px(x, 4, AMBER)
        c.rect(x, 5, x, 6, STEEL_HI)
        c.px(x, 5, CYAN)
        c.px(x, 6, AMBER)
    # 直流输出母排 + 接线夹
    for y in (9, 12):
        c.hline(9, 14, y, COPPER_HI)
        c.hline(9, 14, y + 1, COPPER_LO)
        c.rect(11, y, 12, y + 1, "brass")
        c.px(11, y, "brassHi")


def _mag_bottom(c):
    """底面：重型底座钢板 + 接地符号 + 地脚螺栓。"""
    c.chassis("mag_press_bottom")
    # 接地引线与接地符号
    c.vline(7, 1, 4, GREEN)
    c.px(7, 1, GOLD)
    c.hline(4, 10, 5, GREEN)
    c.hline(5, 9, 6, GREEN)
    c.hline(6, 8, 7, GREEN)
    # 重型底座钢板
    c.box(2, 9, 13, 13, "frameLo", "edge")
    c.hline(3, 12, 10, "frameHi")
    # 地脚螺栓
    for x, y in ((3, 11), (12, 11), (3, 12), (12, 12)):
        c.px(x, y, "rivet")


DESIGNS = {
    "tester": {
        "desc": "探针卡电性测试分选",
        "front": _tester_front,
        "side": _tester_side,
        "top": _tester_top,
        "back": _tester_back,
        "bottom": _tester_bottom,
    },
    "sorting_table": {
        "desc": "倾斜振动分选摇床",
        "front": _sorting_front,
        "side": _sorting_side,
        "top": _sorting_top,
        "back": _sorting_back,
        "bottom": _sorting_bottom,
    },
    "magnetic_press": {
        "desc": "磁场取向压机",
        "front": _mag_front,
        "side": _mag_side,
        "top": _mag_top,
        "back": _mag_back,
        "bottom": _mag_bottom,
    },
}
