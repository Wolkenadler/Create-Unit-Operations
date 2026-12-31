# -*- coding: utf-8 -*-
"""工艺前道 11 台中控台逐像素绘制（group A · process front）。

每台机器 5 个面（front/side/top/back/bottom）各自独立成画，机壳/边框/黄铜/屏幕
用 token 随 palette 变；玻璃内景、表盘、指示灯、液体、等离子、读数用字面颜色。
"""
import math
from console_term_lib import *

# ── 本组专用字面材质色（逐通道 <= f0）────────────────────────────────────────
ARC_C = "#7fe0f0"                                                              # 电弧（略调暗防超 238）
DEV, DEV_LT, DEV_HI, DEV_DK = "#2f9a52", "#58cc78", "#8ae8a0", "#1c6a3a"      # 显影液
RES, RES_HI, RES_LT, RES_DK = "#8f5fc8", "#c8a0f0", "#b48cf0", "#5a3c88"      # 光刻胶
WATER, WATER_LT, WATER_HI, WATER_DK = "#2f7fb8", "#5aa8d8", "#a0d4f0", "#1f5a86"
ASH_HI, ASH_LT, ASH_MD, ASH_DK, ASH_DD = "#e8c070", "#e8a050", "#e8873c", "#c85a26", "#6e3018"
CL, CL_HI, CL_LO = "#a4b444", "#c8d85a", "#6e7a2a"                            # 氯气
O2, O2_HI, O2_LO = "#3a7fc0", "#5aa0e8", "#1c4a78"                            # 氧气
CERA, CERA_HI, CERA_LO = "#d8d0bc", "#e8e0cc", "#a09480"                      # 陶瓷


# ══════════════════════════════════════════════════════════════════════════
# 1. arc_furnace 电弧炉
# ══════════════════════════════════════════════════════════════════════════
def _arc_front(c):
    c.chassis("arc_furnace_front")
    ix0, iy0, ix1, iy1 = c.win(2, 2, 9, 9)          # 内区 x4..7, y4..7
    c.rect(ix0, iy0, ix1, iy1, "#0b0d11")
    # 两根石墨电极
    c.px(4, 4, STEEL_M); c.px(7, 4, STEEL_M)
    c.px(4, 5, STEEL_LO); c.px(7, 5, STEEL_LO)
    # 锯齿电弧
    c.px(5, 5, ARC_C); c.px(6, 5, "#0b0d11")
    c.px(5, 6, ARC_C); c.px(6, 6, ARC_C)
    c.px(4, 6, "#0b0d11"); c.px(7, 6, "#0b0d11")
    # 橙熔池
    c.px(4, 7, ORANGE); c.px(5, 7, GOLD); c.px(6, 7, GOLD); c.px(7, 7, ORANGE_D)
    # 右侧电流表
    c.dial(12, 5, 2.5, 125, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 三色指示灯（竖条）
    c.rect(10, 8, 14, 9, "dark")
    c.vline(10, 8, 9, GREEN); c.px(10, 8, WHITE)
    c.vline(12, 8, 9, AMBER); c.px(12, 8, WHITE)
    c.vline(14, 8, 9, RED); c.px(14, 8, "#e87058")
    # 电流读数
    c.readout(8, 10, "12", AMBER)
    # 黄铜旋钮 + 红色合闸手柄
    c.knob(2, 11, 315, "brass")
    c.rect(5, 11, 7, 13, "dark")
    c.vline(6, 11, 12, RED)
    c.px(6, 11, "#e87058"); c.px(6, 12, RED_D)
    c.px(5, 13, "frameLo"); c.px(7, 13, "frameLo")


def _arc_side(c):
    c.chassis("arc_furnace_side")
    # 铜排
    c.rect(2, 3, 13, 6, COPPER)
    c.frame(2, 3, 13, 6, COPPER_LO)
    c.hline(3, 12, 4, COPPER_HI)
    c.vline(7, 4, 5, COPPER_LO)
    c.px(4, 5, "brassHi"); c.px(11, 5, "brassHi")
    # 三根粗电缆 + 黄铜线卡
    for x in (3, 7, 11):
        c.vline(x, 7, 12, "#555b63")
        c.vline(x + 1, 7, 12, "#1f2327")
        c.hline(x - 1, x + 2, 9, "brass")
        c.px(x - 1, 9, "brassHi"); c.px(x + 2, 9, "brassLo")
        c.rect(x - 1, 13, x + 2, 13, "frameLo")


def _arc_top(c):
    c.chassis("arc_furnace_top")
    # 方形烟囱：黄铜外框 + 钢壳 + 黑烟道
    c.rect(3, 3, 12, 12, "brass")
    c.hline(3, 12, 3, "brassHi"); c.vline(3, 3, 12, "brassHi")
    c.hline(3, 12, 12, "brassLo"); c.vline(12, 3, 12, "brassLo")
    c.rect(4, 4, 11, 11, STEEL_LO)
    c.frame(4, 4, 11, 11, STEEL_M)
    c.rect(5, 5, 10, 10, "dark")
    c.frame(5, 5, 10, 10, "#3a3f45")
    c.rect(6, 6, 9, 9, "#1a1816")
    # 烟道内余烬与烟
    c.px(7, 7, ORANGE); c.px(8, 8, RED_D); c.px(8, 7, "#3a2a1c"); c.px(7, 8, ORANGE_D)
    # 角落螺栓
    for (bx, by) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.px(bx, by, STEEL_HI)
    # 四角散热槽
    for (sx, sy) in ((2, 5), (13, 5), (2, 10), (13, 10)):
        c.vline(sx, sy, sy + 1, "dark")


def _arc_back(c):
    c.chassis("arc_furnace_back")
    # 排烟栅
    c.frame(2, 2, 13, 7, "frameLo")
    c.vent(3, 3, 12, 6, horizontal=True, dark_c="dark", hi_c="frameLo")
    c.hazard(2, 8, 13, 9)
    # 高温警告牌（HOT）
    c.rect(2, 10, 13, 14, "dark")
    c.readout(3, 10, "HOT", AMBER)
    c.px(2, 10, AMBER); c.px(13, 10, AMBER)


def _arc_bottom(c):
    c.chassis("arc_furnace_bottom")
    # 钢底板
    c.frame(2, 2, 13, 13, "frame")
    c.rect(3, 3, 12, 12, "bodyLo")
    # 排渣栅
    for y in range(5, 11, 2):
        c.hline(5, 10, y, "frameLo")
        c.hline(5, 10, y + 1, "dark")
    # 栅下渣火
    c.px(6, 6, ORANGE_D); c.px(9, 6, ORANGE_D); c.px(7, 8, ORANGE)
    c.px(8, 10, RED_D); c.px(6, 10, ORANGE_D)
    # 锚栓
    for (bx, by) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.px(bx, by, "rivet")
    # 底部排渣口
    c.rect(6, 13, 9, 13, "dark")
    c.px(7, 13, ORANGE); c.px(8, 13, ORANGE_D)


# ══════════════════════════════════════════════════════════════════════════
# 2. zone_refiner 区域熔炼炉
# ══════════════════════════════════════════════════════════════════════════
def _zone_front(c):
    c.chassis("zone_refiner_front")
    # 温度曲线屏（琥珀折线）
    c.crt(2, 2, 13, 7)
    pts = ((3, 6), (4, 5), (5, 4), (6, 3), (7, 4), (8, 5), (9, 6), (10, 5), (11, 4), (12, 3))
    for i, (x, y) in enumerate(pts):
        c.px(x, y, AMBER if i % 2 == 0 else GOLD)
    c.px(6, 4, "#7a5a20"); c.px(12, 4, "#7a5a20")   # 曲线下方淡影
    # 左下横躺熔区窗
    ix0, iy0, ix1, iy1 = c.win(2, 8, 9, 13)        # 内区 x4..7, y10..11
    c.rect(ix0, iy0, ix1, iy1, "#0c0e10")
    c.px(4, 10, GOLD); c.px(5, 10, STEEL_HI); c.px(6, 10, STEEL_HI); c.px(7, 10, ORANGE)
    c.px(4, 11, ORANGE); c.px(5, 11, STEEL_M); c.px(6, 11, STEEL_LO); c.px(7, 11, ORANGE_D)
    # 右下行程表 + 刻度
    c.dial(12, 10, 2.2, -35, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    c.hline(10, 14, 13, "frameLo")
    c.px(10, 13, WHITE); c.px(12, 13, WHITE); c.px(14, 13, WHITE)
    # 绿色运行灯
    c.px(10, 8, GREEN)


def _zone_top(c):
    c.chassis("zone_refiner_top")
    c.frame(2, 2, 13, 13, "frameLo")
    # 石英管
    c.rect(3, 6, 12, 9, "#141b22")
    c.hline(3, 12, 6, "#1e2a36")
    # 熔区辉光（加热环之间）
    for gx in (5, 9):
        c.px(gx, 7, ORANGE_D); c.px(gx + 1, 7, ORANGE_D)
        c.px(gx, 8, ORANGE); c.px(gx + 1, 8, ORANGE_D)
    # 三道铜加热环
    for rx in (3, 7, 11):
        c.rect(rx, 4, rx + 1, 11, COPPER)
        c.vline(rx, 4, 11, COPPER_HI)
        c.vline(rx + 1, 4, 11, COPPER_LO)
        c.hline(rx, rx + 1, 4, COPPER_HI)
        c.hline(rx, rx + 1, 11, COPPER_LO)
        c.px(rx, 6, "brassHi"); c.px(rx, 9, "brassHi")
    # 上下固定梁
    c.hline(4, 11, 3, "frameLo"); c.hline(4, 11, 12, "frameLo")
    c.px(4, 3, "frameHi"); c.px(11, 3, "frameHi")


def _zone_side(c):
    c.chassis("zone_refiner_side")
    # 铜母排
    c.rect(2, 3, 13, 5, COPPER)
    c.frame(2, 3, 13, 5, COPPER_LO)
    c.hline(3, 12, 4, COPPER_HI)
    c.px(4, 4, "brassHi"); c.px(11, 4, "brassHi")
    # 陶瓷绝缘子 ×3
    for x in (4, 8, 12):
        for y in range(6, 13):
            c.px(x, y, CERA_HI if y % 2 == 0 else CERA)
            c.px(x + 1, y, CERA_LO if y % 2 == 0 else CERA)
        c.px(x, 6, "brassHi"); c.px(x + 1, 6, "brassLo")
        c.px(x, 13, "brass"); c.px(x + 1, 13, "brassLo")
    # 底部接地线
    c.hline(2, 13, 13, "#3a3f45")


def _zone_back(c):
    c.chassis("zone_refiner_back")
    # 冷却风扇栅
    c.dial(6, 6, 2.6, 45, face="#15181c", rim="frameLo", needle="frameHi", ticks="frameLo")
    c.line(6, 6, 4, 8, "frameHi")
    c.line(6, 6, 8, 8, "frameHi")
    c.px(6, 6, "frameHi")
    # 黄铜铭牌
    c.rect(10, 5, 13, 10, "brass")
    c.hline(10, 13, 5, "brassHi"); c.hline(10, 13, 10, "brassLo")
    c.vline(13, 5, 10, "brassLo")
    c.px(10, 5, "brassHi")
    c.hline(11, 12, 7, "brassLo"); c.hline(11, 12, 8, "brassLo")
    c.px(11, 9, "brassLo")
    # 底部散热缝
    c.vent(3, 11, 9, 13, horizontal=True, dark_c="dark", hi_c="frameLo")


def _zone_bottom(c):
    c.chassis("zone_refiner_bottom")
    # 耐火砖底
    c.rect(2, 2, 13, 13, "#8f4d38")
    for y in (5, 8, 11):
        c.hline(2, 13, y, "#3a221a")
    for (x, y0, y1) in ((5, 3, 4), (10, 3, 4), (3, 6, 7), (8, 6, 7), (12, 6, 7),
                        (5, 9, 10), (10, 9, 10), (4, 12, 13), (9, 12, 13)):
        c.vline(x, y0, y1, "#3a221a")
    for (x0, x1, y) in ((6, 7, 3), (11, 11, 3), (3, 4, 6), (9, 10, 6), (6, 7, 9),
                        (11, 12, 9), (5, 6, 12), (10, 11, 12)):
        c.hline(x0, x1, y, "#a65c40")
    # 四角陶瓷绝缘脚
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(fx, fy, fx + 1, fy + 1, CERA)
        c.px(fx, fy, CERA_HI); c.px(fx + 1, fy + 1, CERA_LO)
        c.px(fx + 1, fy, "#c0b6a0"); c.px(fx, fy + 1, "#c0b6a0")


# ══════════════════════════════════════════════════════════════════════════
# 3. crystal_puller 直拉单晶炉
# ══════════════════════════════════════════════════════════════════════════
def _puller_front(c):
    c.chassis("crystal_puller_front")
    # 窄高竖直晶棒窗
    ix0, iy0, ix1, iy1 = c.win(2, 2, 8, 13)        # 内区 x4..6, y4..11
    c.rect(ix0, iy0, ix1, iy1, "#0b0d11")
    # 银白晶棒
    for y in range(4, 10):
        c.px(4, y, "#d8dee4")
        c.px(5, y, "#a8b0b8")
    c.px(4, 4, "#e0e6ec"); c.px(4, 5, "#e0e6ec"); c.px(5, 4, "#b8c0c8")
    c.px(4, 10, "#c0c8d0"); c.px(5, 10, "#8a929a")
    # 刻度
    for y in (4, 6, 8):
        c.px(6, y, "#8a929a")
    c.px(6, 10, "#5a6068")
    # 橙色熔液
    c.px(4, 11, GOLD); c.px(5, 11, ORANGE); c.px(6, 11, ORANGE_D)
    # 右侧提拉速度表
    c.dial(11, 5, 2.5, -40, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 熔液液位管
    c.vlevel(11, 9, 13, 13, 0.65, ORANGE, GOLD)
    # 灯
    c.rect(9, 9, 10, 13, "dark")
    c.px(9, 10, GREEN); c.px(10, 10, GREEN)
    c.px(9, 12, AMBER); c.px(10, 12, AMBER)


def _puller_top(c):
    c.chassis("crystal_puller_top")
    # 上下导轨
    c.hline(5, 10, 3, "frameLo"); c.hline(5, 10, 12, "frameLo")
    c.px(6, 3, "frameHi"); c.px(9, 3, "frameHi")
    # 绞盘鼓
    c.rect(5, 6, 10, 9, STEEL_M)
    c.hline(5, 10, 6, STEEL_HI); c.hline(5, 10, 9, STEEL_LO)
    for x in (6, 8, 10):
        c.vline(x, 6, 9, STEEL_LO)
    # 两端黄铜法兰
    c.rect(3, 4, 4, 11, "brass")
    c.vline(3, 4, 11, "brassHi"); c.vline(4, 4, 11, "brassLo")
    c.hline(3, 4, 4, "brassHi"); c.hline(3, 4, 11, "brassLo")
    c.rect(11, 4, 12, 11, "brass")
    c.vline(11, 4, 11, "brassHi"); c.vline(12, 4, 11, "brassLo")
    c.hline(11, 12, 4, "brassHi"); c.hline(11, 12, 11, "brassLo")
    # 中央籽晶夹环
    c.vline(7, 5, 10, "brass"); c.vline(8, 5, 10, "brassLo")
    c.px(7, 5, "brassHi"); c.px(8, 10, "brassLo")


def _puller_side(c):
    c.chassis("crystal_puller_side")
    # 竖直钢索
    c.rect(6, 8, 8, 13, STEEL_M)
    c.vline(6, 8, 13, STEEL_HI); c.vline(7, 8, 13, STEEL_M); c.vline(8, 8, 13, STEEL_LO)
    # 滑轮
    c.dial(7, 5, 3.0, 90, face="#15181c", rim=STEEL_M, needle="brass", ticks=STEEL_LO)
    c.px(7, 5, "brassHi")
    # 钢索导向夹
    c.rect(5, 10, 9, 11, "brass")
    c.hline(5, 9, 10, "brassHi"); c.hline(5, 9, 11, "brassLo")
    c.vline(6, 10, 11, STEEL_M); c.vline(7, 10, 11, STEEL_HI); c.vline(8, 10, 11, STEEL_LO)
    # 底部张力轮座
    c.rect(5, 13, 9, 13, "frameLo")


def _puller_back(c):
    c.chassis("crystal_puller_back")
    # 散热栅
    c.frame(2, 2, 13, 7, "frameLo")
    c.vent(3, 3, 12, 6, horizontal=True, dark_c="dark", hi_c="frameLo")
    c.hazard(3, 8, 12, 8)
    # 警示牌 + 高压闪电
    c.rect(4, 9, 11, 13, "dark")
    c.px(8, 10, AMBER); c.px(9, 10, AMBER)
    c.px(7, 11, AMBER); c.px(8, 11, AMBER)
    c.px(7, 12, AMBER); c.px(8, 12, AMBER); c.px(9, 12, AMBER)
    c.px(8, 13, AMBER); c.px(9, 13, AMBER)
    c.px(5, 10, "frameLo"); c.px(10, 10, "frameLo")
    c.px(5, 13, "frameLo"); c.px(10, 13, "frameLo")


def _puller_bottom(c):
    c.chassis("crystal_puller_bottom")
    # 陶瓷绝缘环底座
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.4 < d <= 6.2:
                c.px(x, y, CERA if (x + y) % 3 else CERA_LO)
            elif d <= 4.4:
                c.px(x, y, "#15181c")
    # 环上隔热槽
    for (x, y) in ((7, 2), (8, 2), (7, 13), (8, 13), (2, 7), (2, 8), (13, 7), (13, 8)):
        c.px(x, y, CERA_LO)
    # 内圈铜电极
    c.rect(7, 7, 8, 8, COPPER)
    c.px(7, 7, COPPER_HI); c.px(8, 8, COPPER_LO)
    c.px(5, 7, "#242a30"); c.px(10, 8, "#242a30")


# ══════════════════════════════════════════════════════════════════════════
# 4. wafer_saw 切片/划片机
# ══════════════════════════════════════════════════════════════════════════
def _saw_front(c):
    c.chassis("wafer_saw_front")
    # 圆锯片护罩窗
    ix0, iy0, ix1, iy1 = c.win(1, 2, 9, 10)        # 内区 x3..7, y4..8
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    # 金刚石圆锯片
    for y in range(4, 9):
        for x in range(3, 8):
            d = math.hypot(x - 5, y - 6)
            if d <= 0.9:
                c.px(x, y, "dark")
            elif d <= 1.9:
                c.px(x, y, STEEL_M)
            elif d <= 2.5:
                c.px(x, y, STEEL_HI if (x + y) % 2 == 0 else STEEL_LO)
    c.px(5, 6, "brass")
    # 青色冷却液喷射
    c.px(3, 4, CYAN); c.px(4, 4, CYAN); c.px(5, 4, CYAN_D)
    c.px(6, 8, CYAN_D); c.px(7, 8, CYAN_D); c.px(4, 8, CYAN_D)
    # 转速表
    c.dial(12, 5, 2.5, 55, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 进给条
    c.bar(10, 9, 14, 11, 0.66, CYAN)
    # 指示灯
    c.leds(10, 13, [GREEN, AMBER], block=1)


def _saw_top(c):
    c.chassis("wafer_saw_top")
    # 护罩拱
    for y in range(4, 13):
        if y == 4:
            xa, xb = 5, 10
        elif y in (5, 12):
            xa, xb = 4, 11
        else:
            xa, xb = 3, 12
        c.hline(xa, xb, y, STEEL_M)
    c.hline(5, 10, 4, STEEL_HI)
    c.px(4, 5, STEEL_HI); c.vline(3, 6, 11, STEEL_HI)
    c.px(11, 5, STEEL_LO); c.vline(12, 6, 11, STEEL_LO)
    c.hline(4, 11, 12, STEEL_LO)
    # 锯片槽
    c.rect(4, 7, 11, 9, "dark")
    for x in range(4, 12):
        c.px(x, 8, STEEL_HI if x % 2 == 0 else STEEL_LO)
    c.px(7, 8, "brass"); c.px(8, 8, "brassLo")
    # 左侧冷却液喷嘴
    c.vline(2, 7, 9, "brass")
    c.px(2, 8, CYAN_D)
    c.px(3, 8, "dark")


def _saw_side(c):
    c.chassis("wafer_saw_side")
    # 6 片散热鳍（横置）
    c.rect(2, 2, 13, 13, "dark")
    for i in range(6):
        y = 2 + i * 2
        c.hline(3, 12, y, STEEL_HI)
        c.hline(3, 12, y + 1, STEEL_LO)
    c.vline(2, 2, 13, "brassLo"); c.vline(13, 2, 13, "brassLo")
    c.px(2, 2, "brass"); c.px(13, 2, "brass"); c.px(2, 13, "brass"); c.px(13, 13, "brass")


def _saw_back(c):
    c.chassis("wafer_saw_back")
    # 冷却液箱
    c.box(2, 3, 9, 12, "frameLo", "frame")
    c.hline(3, 8, 3, "brass"); c.px(3, 3, "brassHi"); c.px(8, 3, "brassLo")
    c.rect(4, 5, 7, 10, "#0d1a1e")
    c.rect(4, 7, 7, 10, WATER_DK)
    c.hline(4, 7, 7, WATER_LT)
    c.px(5, 8, WATER_LT); c.px(6, 9, WATER); c.px(5, 10, WATER_DK)
    # 冷却液铜管
    c.pipe_h(5, 10, 13, "copper")
    # 排放阀 + 滴液
    c.rect(11, 10, 13, 11, "brass")
    c.hline(11, 13, 10, "brassHi"); c.hline(11, 13, 11, "brassLo")
    c.px(12, 12, WATER_LT); c.px(12, 13, WATER)


def _saw_bottom(c):
    c.chassis("wafer_saw_bottom")
    # 接液盘
    c.box(2, 2, 13, 13, "#0e1c22", "frameLo")
    for y in range(5, 11):
        for x in range(4, 12):
            if ((x - 7.5) / 3.6) ** 2 + ((y - 7.5) / 2.4) ** 2 <= 1.0:
                c.px(x, y, WATER_DK)
    for (x, y, col) in ((6, 7, WATER_LT), (7, 6, WATER_LT), (9, 8, WATER_LT),
                        (8, 9, WATER_LT), (5, 6, WATER), (10, 9, WATER)):
        c.px(x, y, col)
    # 排液孔
    c.rect(7, 7, 8, 8, "#0a1418")
    c.px(7, 7, "brass")
    # 四角橡胶脚
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(fx, fy, fx + 1, fy + 1, "#181a1c")
        c.px(fx, fy, "#3a3e42")
        c.px(fx + 1, fy + 1, "#0e1012")


# ══════════════════════════════════════════════════════════════════════════
# 5. polisher 抛光机
# ══════════════════════════════════════════════════════════════════════════
def _polish_front(c):
    c.chassis("polisher_front")
    # 左侧上下两只压力表
    c.dial(4, 4, 2.5, 115, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    c.dial(4, 9, 2.5, 60, face="#10171d", rim="brass", needle=RED, ticks="#5b6570")
    # 右侧抛光盘俯视窗
    ix0, iy0, ix1, iy1 = c.win(7, 2, 14, 9)        # 内区 x9..12, y4..7
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    for y in range(4, 8):
        for x in range(9, 13):
            d = math.hypot(x - 10.5, y - 5.5)
            if d <= 0.8:
                c.px(x, y, "brassHi" if (x, y) == (10, 5) else "brass")
            elif d <= 1.7:
                c.px(x, y, STEEL_HI if (x + y) % 2 == 0 else STEEL_M)
            else:
                c.px(x, y, AMBER if (x + y) % 2 == 0 else AMBER_D)
    # 底部压力旋钮 + 指示灯
    c.knob(2, 12, 90, "brass")
    c.leds(8, 11, [GREEN, AMBER, RED], block=1)


def _polish_top(c):
    c.chassis("polisher_top")
    # 电机圆盖
    for y in range(2, 13):
        for x in range(1, 11):
            d = math.hypot(x - 5, y - 7)
            if d <= 4.4:
                if d > 3.5:
                    col = STEEL_M if (x + y) % 2 == 0 else STEEL_LO
                elif d > 2.2:
                    col = "dark" if y % 2 == 0 else STEEL_LO
                elif d > 1.2:
                    col = STEEL_M
                else:
                    col = "brassHi" if (x, y) == (5, 7) else "brass"
                c.px(x, y, col)
    # 浆料滴管（L 形钢臂 + 黄铜嘴）
    c.pipe_v(11, 2, 7, "steel")
    c.pipe_h(8, 10, 13, "steel")
    c.rect(9, 11, 10, 12, "brass")
    c.px(9, 11, "brassHi"); c.px(10, 12, "brassLo")
    # 浆料滴
    c.px(9, 13, AMBER); c.px(10, 13, AMBER_D)


def _polish_side(c):
    c.chassis("polisher_side")
    # 浆料桶
    c.rect(3, 3, 10, 12, "#a8a08c")
    c.vline(3, 3, 12, "#c8c0ac"); c.vline(4, 3, 12, "#b8b09c")
    c.vline(10, 3, 12, "#6e6858")
    c.rect(3, 2, 10, 2, "#5a6068")
    c.rect(3, 13, 10, 13, "#3e444c")
    # 两道铜箍
    for hy in (5, 10):
        c.hline(3, 10, hy, COPPER_HI)
        c.hline(3, 10, hy + 1, COPPER)
    # 浆料液位视窗
    c.rect(6, 7, 7, 9, "#141210")
    c.px(6, 8, AMBER); c.px(7, 8, AMBER)
    c.px(6, 9, AMBER_D); c.px(7, 9, AMBER_D)
    # 出料龙头
    c.rect(11, 7, 12, 8, COPPER)
    c.hline(11, 12, 7, COPPER_HI)
    c.px(11, 9, COPPER_LO); c.px(12, 9, COPPER_LO)
    c.px(11, 10, AMBER); c.px(11, 11, AMBER_D)


def _polish_back(c):
    c.chassis("polisher_back")
    # 散热栅
    c.frame(2, 2, 13, 8, "frameLo")
    c.vent(3, 3, 12, 7, horizontal=True, dark_c="dark", hi_c="frameLo")
    # 电缆口
    c.dial(5, 11, 2.4, 0, face="#15181c", rim=STEEL_M, needle=STEEL_HI, ticks=STEEL_LO)
    c.hline(8, 13, 11, "#4a4f55")
    c.hline(8, 13, 12, "#22262a")
    # 黄铜电缆卡
    c.vline(10, 10, 13, "brass")
    c.px(10, 10, "brassHi"); c.px(10, 13, "brassLo")


def _polish_bottom(c):
    c.chassis("polisher_bottom")
    # 中央排液口
    for y in range(5, 11):
        for x in range(5, 11):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 3.0:
                if d > 1.9:
                    c.px(x, y, STEEL_M)
                else:
                    c.px(x, y, "#15181c" if d > 0.9 else AMBER_D)
    # 排出管
    c.pipe_h(8, 10, 13, "steel")
    # 四角减震脚
    for (fx, fy) in ((2, 3), (11, 3), (2, 11), (11, 11)):
        c.rect(fx, fy, fx + 2, fy + 1, "#1b1d1f")
        c.hline(fx, fx + 2, fy, "#40454a")
        c.px(fx + 2, fy + 1, "#0e1012")


# ══════════════════════════════════════════════════════════════════════════
# 6. clean_station 清洗站
# ══════════════════════════════════════════════════════════════════════════
def _clean_front(c):
    c.chassis("clean_station_front")
    # 大水槽窗
    ix0, iy0, ix1, iy1 = c.win(2, 2, 9, 11)        # 内区 x4..7, y4..9
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    # 水面
    c.px(4, 5, WATER_LT); c.px(5, 5, WATER_HI); c.px(6, 5, WATER_LT); c.px(7, 5, WATER)
    # 水体
    c.hline(4, 7, 6, WATER); c.hline(4, 7, 7, WATER); c.hline(4, 7, 8, WATER)
    c.hline(4, 7, 9, WATER_DK)
    # 浸没晶圆
    c.px(5, 6, "#dce8f0"); c.px(6, 6, "#b0c4d4")
    c.px(5, 7, "#b0c4d4"); c.px(6, 7, "#8aa8be")
    # 气泡与涟漪
    c.px(7, 6, WATER_HI); c.px(4, 7, WATER_HI)
    c.px(4, 8, WATER_LT); c.px(7, 8, WATER_LT)
    c.px(5, 9, WATER); c.px(6, 9, WATER_DK)
    c.px(4, 4, "#16242c"); c.px(7, 4, "#16242c")
    # 竖液位管
    c.vlevel(11, 2, 13, 8, 0.8, WATER_LT, WATER_HI)
    # 超声表
    c.dial(12, 11, 2.2, 50, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 黄铜铭牌条
    c.rect(2, 12, 6, 13, "brass")
    c.hline(2, 6, 12, "brassHi"); c.hline(2, 6, 13, "brassLo")


def _clean_top(c):
    c.chassis("clean_station_top")
    # 双滤罐（俯视圆盖）
    for cx in (4, 11):
        for y in range(3, 12):
            for x in range(1, 15):
                d = math.hypot(x - cx, y - 7)
                if d <= 3.9:
                    if d > 3.0:
                        c.px(x, y, STEEL_HI if (x + y) % 2 == 0 else STEEL_LO)
                    elif d > 2.2:
                        c.px(x, y, "#2a2f35")
                    else:
                        c.px(x, y, "#3f8a66" if (x + y) % 2 == 0 else "#2c6a4c")
        # 黄铜提手
        c.hline(cx - 1, cx + 1, 6, "brass")
        c.px(cx - 1, 6, "brassHi"); c.px(cx + 1, 6, "brassLo")
        c.px(cx, 7, "brassHi"); c.px(cx, 8, "brassLo")


def _clean_side(c):
    c.chassis("clean_station_side")
    # 水平水管
    c.pipe_h(7, 1, 13, "copper")
    # 两端法兰
    for fx in (2, 12):
        c.rect(fx, 5, fx + 1, 10, "brass")
        c.vline(fx, 5, 10, "brassHi"); c.vline(fx + 1, 5, 10, "brassLo")
    # 阀体 + 黄铜手轮（暗色阀体衬托八边轮缘与十字轮辐）
    c.rect(5, 5, 9, 9, "#22262b")
    for y in range(3, 12):
        for x in range(3, 12):
            d = math.hypot(x - 7, y - 7)
            if 2.5 < d <= 3.35:
                if x <= 7 and y <= 7:
                    col = "brassHi"
                elif x >= 7 and y >= 7:
                    col = "brassLo"
                else:
                    col = "brass"
                c.px(x, y, col)
    c.hline(5, 9, 7, "brass"); c.vline(7, 5, 9, "brass")
    c.rect(6, 6, 8, 8, "brass")
    c.px(6, 6, "brassHi"); c.px(7, 7, "brassHi"); c.px(8, 8, "brassLo")
    # 滴水
    c.px(4, 11, WATER_LT); c.px(11, 11, WATER_LT); c.px(12, 12, WATER)


def _clean_back(c):
    c.chassis("clean_station_back")
    # 进水蓝管 + 法兰
    c.pipe_h(2, 2, 13, "blue")
    c.rect(5, 2, 6, 4, "brass")
    c.px(5, 2, "brassHi"); c.px(6, 4, "brassLo")
    # 出水铜管 + 法兰
    c.pipe_h(9, 2, 13, "copper")
    c.rect(9, 9, 10, 11, "brass")
    c.px(9, 9, "brassHi"); c.px(10, 11, "brassLo")
    # 流向箭头
    c.px(11, 6, AMBER); c.px(12, 5, AMBER); c.px(12, 6, AMBER); c.px(12, 7, AMBER)
    # 底部排放口
    c.rect(5, 13, 10, 13, "dark")
    c.px(6, 13, WATER); c.px(7, 13, WATER_LT); c.px(8, 13, WATER_LT); c.px(9, 13, WATER_DK)


def _clean_bottom(c):
    c.chassis("clean_station_bottom")
    # 不锈钢漏水栅
    c.rect(2, 2, 13, 13, STEEL_M)
    c.hline(2, 13, 2, STEEL_HI); c.vline(2, 2, 13, STEEL_HI)
    c.hline(2, 13, 13, STEEL_LO); c.vline(13, 2, 13, STEEL_LO)
    for y in range(4, 12):
        if y % 2 == 0:
            c.hline(4, 11, y, "dark")
        else:
            c.hline(4, 11, y, STEEL_LO)
    # 栅下积水反光
    c.px(6, 4, WATER); c.px(9, 6, WATER); c.px(5, 8, WATER_DK); c.px(10, 10, WATER_DK)
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.px(x, y, "rivet")


# ══════════════════════════════════════════════════════════════════════════
# 7. furnace_station 高温炉
# ══════════════════════════════════════════════════════════════════════════
def _furnace_front(c):
    c.chassis("furnace_station_front")
    # 炉温大表
    c.dial(4.5, 5, 3.1, 70, face="#10171d", rim="brass", needle=RED, ticks="#5b6570")
    # 升温条
    c.bar(2, 9, 8, 11, 0.75, ORANGE)
    # 铭牌
    c.rect(2, 12, 4, 13, "brass")
    c.hline(2, 4, 12, "brassHi"); c.hline(2, 4, 13, "brassLo")
    # 超温红灯
    c.rect(5, 12, 8, 13, "dark")
    c.rect(6, 12, 7, 13, RED)
    c.px(6, 12, "#e87058"); c.px(7, 13, RED_D)
    # 竖直炉膛辉光窗（石英管）
    ix0, iy0, ix1, iy1 = c.win(9, 2, 14, 13)       # 内区 x11..12, y4..11
    c.rect(ix0, iy0, ix1, iy1, "#0c0a08")
    rows = {
        4: ("#5a4632", "#3a2c1e"),
        5: ("#8a3a1c", "#6a2c16"),
        6: ("#c85a26", "#a04a1e"),
        7: ("#e8873c", "#c85a26"),
        8: ("#e8c45a", "#e8873c"),
        9: ("#e8873c", "#c85a26"),
        10: ("#c85a26", "#8a3a1c"),
        11: ("#6a2c16", "#3a2414"),
    }
    for y, (ca, cb) in rows.items():
        c.px(11, y, ca); c.px(12, y, cb)
    # 料舟 + 晶圆
    c.px(11, 8, "#5a4632"); c.px(12, 8, "#c85a26")
    c.px(12, 7, "#e8c45a")
    c.px(11, 10, "#8a8272"); c.px(12, 10, "#8a8272")


def _furnace_top(c):
    c.chassis("furnace_station_top")
    # 排烟帽（同心钢圈 + 黑烟道 + 盖帽）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.3:
                if d > 5.2:
                    col = STEEL_HI if (x + y) % 2 == 0 else STEEL_LO
                elif d > 4.1:
                    col = STEEL_M
                elif d > 2.9:
                    col = "#15181c"
                elif d > 2.1:
                    col = STEEL_LO
                else:
                    col = "brass" if d <= 0.8 else STEEL_M
                c.px(x, y, col)
    # 烟道内烟尘
    c.px(7, 4, "#4a4f55"); c.px(11, 7, "#3a3f45"); c.px(4, 8, "#3a3f45"); c.px(8, 11, "#4a4f55")
    # 盖板十字筋
    c.px(7, 6, STEEL_LO); c.px(8, 6, STEEL_LO); c.px(7, 9, STEEL_LO); c.px(8, 9, STEEL_LO)


def _furnace_side(c):
    c.chassis("furnace_station_side")
    # 上下固定梁
    c.hline(2, 10, 2, "frameLo"); c.hline(2, 10, 13, "frameLo")
    # 散热片 ×3 + 暗缝
    for fx in (2, 5, 8):
        c.vline(fx, 3, 12, STEEL_HI)
        c.vline(fx + 1, 3, 12, STEEL_LO)
    for gx in (4, 7, 10):
        c.vline(gx, 3, 12, "dark")
    # 热电偶（黄铜接线头 + 钢护套 + 铜探头 + 引线）
    c.rect(11, 2, 13, 4, "brass")
    c.hline(11, 13, 2, "brassHi")
    c.px(11, 3, "brassHi"); c.px(13, 4, "brassLo")
    c.vline(11, 5, 8, "#d94a32")
    c.px(11, 5, "#e87058")
    c.vline(12, 5, 11, STEEL_M)
    c.px(12, 5, STEEL_HI); c.px(12, 12, COPPER_HI); c.px(12, 11, COPPER)


def _furnace_back(c):
    c.chassis("furnace_station_back")
    # 竖条通风格
    c.frame(2, 2, 13, 8, "frameLo")
    c.vent(3, 3, 12, 7, horizontal=False, dark_c="dark", hi_c="frameLo")
    # 圆形电源插口
    for y in range(8, 15):
        for x in range(1, 8):
            d = math.hypot(x - 4, y - 11)
            if d <= 2.8:
                if d > 2.0:
                    c.px(x, y, STEEL_HI if (x + y) % 2 == 0 else STEEL_M)
                else:
                    c.px(x, y, "#15181c")
    c.px(4, 11, "brass"); c.px(3, 11, "brassLo"); c.px(5, 11, "brassLo"); c.px(4, 10, "brassLo")
    # 黄铜格兰头 + 粗电源电缆
    c.rect(7, 9, 8, 13, "brass")
    c.vline(7, 9, 13, "brassHi"); c.vline(8, 9, 13, "brassLo")
    c.rect(9, 10, 13, 12, "#3a3f45")
    c.hline(9, 13, 10, "#4a4f55"); c.hline(9, 13, 12, "#1f2327")


def _furnace_bottom(c):
    c.chassis("furnace_station_bottom")
    # 中央陶瓷隔热块（四片）
    c.rect(4, 4, 11, 11, "#cfc7b2")
    c.hline(4, 11, 7, "#8a8070"); c.hline(4, 11, 8, "#8a8070")
    c.vline(7, 4, 11, "#8a8070"); c.vline(8, 4, 11, "#8a8070")
    c.hline(4, 6, 4, "#e0d8c4")
    c.vline(11, 9, 11, "#a89e88")
    # 四角陶瓷支脚
    for (fx, fy) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(fx, fy, fx + 2, fy + 2, CERA)
        c.hline(fx, fx + 2, fy, CERA_HI); c.vline(fx, fy, fy + 2, CERA_HI)
        c.hline(fx, fx + 2, fy + 2, CERA_LO); c.vline(fx + 2, fy, fy + 2, CERA_LO)
        c.px(fx + 1, fy + 1, STEEL_LO)


# ══════════════════════════════════════════════════════════════════════════
# 8. spin_coater 涂胶站
# ══════════════════════════════════════════════════════════════════════════
def _coater_front(c):
    c.chassis("spin_coater_front")
    # 旋涂卡盘窗
    ix0, iy0, ix1, iy1 = c.win(2, 2, 9, 10)        # 内区 x4..7, y4..8
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    for y in range(4, 9):
        for x in range(4, 8):
            d = math.hypot(x - 5.5, y - 6)
            if d <= 0.9:
                col = RES_HI
            elif d <= 1.9:
                col = RES_LT if (x + y) % 2 == 0 else RES
            elif d <= 2.3:
                col = RES_DK if (x + y) % 2 == 0 else "#4a3278"
            else:
                col = "#2a1c40"
            c.px(x, y, col)
    # 放射状甩胶残影
    for (x, y) in ((4, 4), (7, 4), (4, 8), (7, 8)):
        c.px(x, y, RES)
    c.px(4, 5, RES_DK); c.px(7, 5, RES_DK)
    # 转速表
    c.dial(12, 4, 2.5, 100, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 膜厚条
    c.bar(10, 7, 14, 9, 0.55, VIOLET)
    # 光刻胶液位瓶
    c.rect(11, 10, 13, 13, "#241c34")
    c.hline(11, 13, 10, "frameLo")
    c.px(12, 10, "brass")
    c.rect(11, 12, 13, 13, RES)
    c.px(12, 12, RES_HI); c.px(11, 13, RES_DK)


def _coater_top(c):
    c.chassis("spin_coater_top")
    # 旋涂电机（俯视）
    for y in range(5, 14):
        for x in range(1, 10):
            d = math.hypot(x - 5, y - 9)
            if d <= 3.9:
                if d > 2.9:
                    col = STEEL_HI if (x + y) % 2 == 0 else STEEL_LO
                elif d > 2.3:
                    col = "dark"
                elif d > 1.0:
                    col = STEEL_M if (x + y) % 2 == 0 else STEEL_LO
                else:
                    col = "brassHi" if (x, y) == (5, 9) else "brass"
                c.px(x, y, col)
    # 滴胶臂
    c.rect(8, 4, 13, 5, STEEL_M)
    c.hline(8, 13, 4, STEEL_HI); c.hline(8, 13, 5, STEEL_LO)
    c.rect(7, 4, 9, 5, "brass")
    c.px(7, 4, "brassHi"); c.px(9, 5, "brassLo")
    # 胶滴
    c.px(8, 6, RES_HI); c.px(8, 7, RES); c.px(8, 8, RES_DK)


def _coater_side(c):
    c.chassis("spin_coater_side")
    # 紫色光刻胶罐
    c.rect(3, 3, 12, 13, "#3c3448")
    c.hline(3, 12, 3, "#5a4e6e"); c.vline(3, 3, 13, "#5a4e6e")
    c.vline(12, 3, 13, "#241e30"); c.hline(3, 12, 13, "#241e30")
    # 视窗与胶液
    c.rect(5, 5, 10, 11, "#160f24")
    c.rect(5, 7, 10, 11, RES)
    c.hline(5, 10, 7, RES_HI)
    c.px(6, 9, RES_LT); c.px(9, 10, RES_LT); c.px(7, 8, RES_DK)
    # 黄铜箍带
    for hy in (4, 12):
        c.hline(3, 12, hy, "brass")
        c.px(3, hy, "brassHi"); c.px(12, hy, "brassLo")
    # 顶盖加料口
    c.rect(6, 2, 9, 2, "brass")
    c.px(6, 2, "brassHi"); c.px(9, 2, "brassLo")


def _coater_back(c):
    c.chassis("spin_coater_back")
    # 通风栅
    c.frame(2, 2, 13, 6, "frameLo")
    c.vent(3, 3, 12, 5, horizontal=True, dark_c="dark", hi_c="frameLo")
    # 排液管（L 形）
    c.pipe_h(9, 2, 10, "steel")
    c.pipe_v(10, 9, 13, "steel")
    # 阀门手柄
    c.rect(8, 8, 9, 9, "brass")
    c.px(8, 8, "brassHi"); c.px(9, 9, "brassLo")
    # 残胶滴
    c.px(5, 13, RES); c.px(6, 13, RES_DK)


def _coater_bottom(c):
    c.chassis("spin_coater_bottom")
    c.frame(2, 2, 13, 13, "frameLo")
    c.rect(3, 3, 12, 12, "#14101c")
    # 同心胶槽
    for y in range(4, 12):
        for x in range(4, 12):
            d = math.hypot(x - 7.5, y - 7.5)
            if 2.6 < d <= 3.4:
                c.px(x, y, RES_DK)
            elif d <= 1.6:
                c.px(x, y, RES if (x + y) % 2 == 0 else "#7a54b0")
    c.px(6, 5, RES_HI); c.px(9, 9, RES_LT)
    # 四角橡胶吸盘脚
    for (cx, cy) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        for y in range(cy - 2, cy + 3):
            for x in range(cx - 2, cx + 3):
                d = math.hypot(x - cx, y - cy)
                if d <= 2.2:
                    c.px(x, y, "#202326" if d > 1.2 else "#141618")
        c.px(cx - 1, cy - 1, "#42474d")


# ══════════════════════════════════════════════════════════════════════════
# 9. develop_station 显影站
# ══════════════════════════════════════════════════════════════════════════
def _dev_front(c):
    c.chassis("develop_station_front")
    # 绿色显影液槽窗
    ix0, iy0, ix1, iy1 = c.win(2, 2, 9, 10)        # 内区 x4..7, y4..8
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    c.px(5, 4, "#16242a"); c.px(6, 4, "#16242a")
    # 液面
    c.px(4, 5, DEV_LT); c.px(5, 5, DEV_HI); c.px(6, 5, DEV_LT); c.px(7, 5, DEV)
    # 显影液
    c.hline(4, 7, 6, DEV); c.hline(4, 7, 7, DEV); c.hline(4, 7, 8, DEV_DK)
    # 晶圆
    c.px(5, 6, "#d8f0dc"); c.px(6, 6, "#a8d8b4")
    c.px(5, 7, "#a8d8b4"); c.px(6, 7, "#6a9a78")
    # 气泡
    c.px(7, 6, DEV_HI); c.px(4, 7, DEV_HI)
    c.px(7, 8, DEV_LT); c.px(4, 8, DEV_LT)
    # 时间条
    c.bar(2, 11, 9, 13, 0.62, GREEN)
    # 浓度 % 屏
    c.crt(10, 2, 14, 8)
    c.readout(11, 3, "%", GREEN)
    # 液位管
    c.vlevel(10, 9, 13, 13, 0.65, DEV, DEV_HI)


def _dev_top(c):
    c.chassis("develop_station_top")
    # 左槽（框 + 显影液 + 环形搅流 + 十字搅拌桨）
    c.frame(2, 3, 7, 12, "frameLo")
    c.rect(3, 4, 6, 11, DEV_DK)
    c.rect(3, 5, 6, 10, DEV)
    for y in range(5, 11):
        for x in range(3, 7):
            d = math.hypot(x - 4.5, y - 7.5)
            if 1.4 < d <= 2.5:
                c.px(x, y, DEV_LT if (x + y) % 2 == 0 else DEV)
    c.rect(4, 7, 5, 8, STEEL_HI)
    c.px(5, 8, STEEL_M)
    for (x, y) in ((4, 5), (5, 5), (4, 10), (5, 10), (3, 7), (3, 8), (6, 7), (6, 8)):
        c.px(x, y, STEEL_LO)
    # 右槽（框 + 较亮的显影液 + 横桨）
    c.frame(8, 3, 13, 12, "frameLo")
    c.rect(9, 4, 12, 11, DEV_DK)
    c.rect(9, 5, 12, 10, DEV_LT)
    for y in range(5, 11):
        for x in range(9, 13):
            if (x + y) % 3 == 0:
                c.px(x, y, DEV)
            elif (x + y) % 5 == 0:
                c.px(x, y, DEV_HI)
    c.hline(9, 12, 7, STEEL_HI); c.hline(9, 12, 8, STEEL_M)
    c.px(10, 7, "brassHi"); c.px(11, 8, "brassLo")
    # 两槽间的黄铜连通夹
    c.rect(7, 7, 8, 8, "brass")
    c.px(7, 7, "brassHi"); c.px(8, 8, "brassLo")
    # 顶部搅拌电机帽
    c.rect(4, 2, 5, 2, "brass"); c.px(4, 2, "brassHi")
    c.rect(10, 2, 11, 2, "brass"); c.px(10, 2, "brassHi")


def _dev_side(c):
    c.chassis("develop_station_side")
    # 绿色药液桶
    c.hline(5, 10, 3, "#4fb070")
    c.hline(4, 11, 4, "#2f8a52")
    c.rect(3, 5, 12, 13, "#2f8a52")
    c.vline(3, 5, 13, "#4fb070")
    c.vline(12, 5, 13, "#1c5c36")
    c.hline(3, 12, 13, "#1c5c36")
    # 桶箍
    c.hline(4, 11, 6, "#1c5c36")
    c.hline(4, 11, 11, "#1c5c36")
    # 加料口
    c.rect(7, 2, 8, 3, "brass")
    c.px(7, 2, "brassHi"); c.px(8, 3, "brassLo")
    # 液位视镜
    c.rect(6, 7, 9, 10, "#12241a")
    c.rect(6, 8, 9, 10, DEV)
    c.hline(6, 9, 8, DEV_HI)
    c.px(7, 9, DEV_LT); c.px(8, 10, DEV_LT)
    # 标签
    c.rect(4, 8, 5, 10, "#d8dcc8")
    c.hline(4, 5, 9, "#3a5a44")
    # 出料嘴 + 滴液
    c.rect(13, 10, 13, 11, COPPER)
    c.px(13, 10, COPPER_HI); c.px(13, 12, DEV_LT); c.px(13, 13, DEV_DK)


def _dev_back(c):
    c.chassis("develop_station_back")
    # 排气栅
    c.frame(2, 2, 9, 6, "frameLo")
    c.vent(3, 3, 8, 5, horizontal=True, dark_c="dark", hi_c="frameLo")
    # 排液管（L 形）
    c.pipe_h(9, 2, 8, "steel")
    c.pipe_v(8, 9, 13, "steel")
    # 阀门 + 红柄
    c.rect(4, 9, 5, 11, "brass")
    c.px(4, 9, "brassHi"); c.px(5, 11, "brassLo")
    c.px(5, 8, RED)
    # 右侧通风格
    c.frame(10, 9, 13, 13, "frameLo")
    c.vent(11, 10, 12, 12, horizontal=False, dark_c="dark", hi_c="frameLo")


def _dev_bottom(c):
    c.chassis("develop_station_bottom")
    # 网格格栅
    c.rect(2, 2, 13, 13, "#101814")
    for x in range(3, 13, 2):
        c.vline(x, 3, 12, STEEL_LO)
    for y in range(3, 13, 2):
        c.hline(3, 12, y, STEEL_LO)
    # 药液渍
    for (x, y) in ((4, 4), (8, 6), (6, 10), (10, 8)):
        c.px(x, y, DEV_DK)
    # 中央排水口
    for y in range(5, 11):
        for x in range(5, 11):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 2.7:
                if d > 1.7:
                    c.px(x, y, "brass" if d > 2.1 else "brassLo")
                else:
                    c.px(x, y, "#0c1410" if d > 0.8 else DEV)
    c.px(7, 7, DEV_HI)


# ══════════════════════════════════════════════════════════════════════════
# 10. etch_station 刻蚀站
# ══════════════════════════════════════════════════════════════════════════
def _etch_front(c):
    c.chassis("etch_station_front")
    # 紫色等离子腔窗
    ix0, iy0, ix1, iy1 = c.win(2, 2, 9, 13)        # 内区 x4..7, y4..11
    c.rect(ix0, iy0, ix1, iy1, "#140e24")
    # 上电极
    c.px(4, 4, STEEL_M); c.px(5, 4, STEEL_HI); c.px(6, 4, STEEL_M); c.px(7, 4, STEEL_LO)
    # 紫色等离子辉光
    c.px(4, 5, "#6a48b0"); c.px(5, 5, PLASMA); c.px(6, 5, PLASMA); c.px(7, 5, "#6a48b0")
    # 氯气丝
    c.px(4, 6, CHLORINE); c.px(5, 6, "#8a5fd8"); c.px(6, 6, "#8a5fd8"); c.px(7, 6, CHLORINE)
    # 晶圆
    c.px(4, 7, CHLORINE); c.px(5, 7, "#d8e0e8"); c.px(6, 7, "#aab6c4"); c.px(7, 7, CHLORINE)
    # 下电极
    c.px(4, 8, STEEL_M); c.px(5, 8, STEEL_M); c.px(6, 8, STEEL_LO); c.px(7, 8, STEEL_LO)
    # 腔体下部
    c.px(4, 9, "#3a2c66"); c.px(5, 9, "#5a40a0"); c.px(6, 9, "#5a40a0"); c.px(7, 9, "#3a2c66")
    c.hline(4, 7, 10, "#241c40")
    c.hline(4, 7, 11, "#1a1430")
    c.px(5, 11, "#2a2450"); c.px(6, 11, "#2a2450")   # 抽气口
    # 中：氯气浮子流量计（竖管 + 浮子）
    c.box(10, 7, 12, 13, "#0e1612", "frameLo")
    c.px(11, 8, "#0e1612")
    c.px(11, 9, CHLORINE); c.px(11, 10, CHLORINE)
    c.px(11, 11, CL_LO); c.px(11, 12, CL_LO)
    c.px(10, 8, "frameHi"); c.px(12, 8, "frameHi")
    c.px(10, 11, "frameHi"); c.px(12, 11, "frameHi")
    c.px(11, 7, "brass"); c.px(11, 13, "brass")
    # 右上：RF 功率表
    c.dial(12, 4, 2.5, 45, face="#10171d", rim="brass", needle=VIOLET, ticks="#5b6570")


def _etch_top(c):
    c.chassis("etch_station_top")
    # 气体歧管
    c.pipe_h(3, 2, 13, "steel")
    # 三路阀门
    for cx in (4, 8, 12):
        c.vline(cx, 5, 7, "brassLo")
        c.hline(cx - 2, cx + 2, 7, "brass")
        c.px(cx - 2, 7, "brassHi"); c.px(cx + 2, 7, "brassLo")
        c.rect(cx - 1, 8, cx + 1, 11, "brass")
        c.px(cx - 1, 8, "brassHi"); c.px(cx + 1, 11, "brassLo")
        c.px(cx, 9, "brassHi"); c.px(cx, 10, "brassLo")
        c.vline(cx, 12, 13, STEEL_M)
    # 气种色点（Cl2 / 载气 / 缓冲气）
    c.px(4, 2, CHLORINE); c.px(8, 2, "#7fb0e0"); c.px(12, 2, "#e0a860")


def _etch_side(c):
    c.chassis("etch_station_side")
    # 双氯气瓶
    for bx in (2, 9):
        c.rect(bx + 1, 3, bx + 2, 4, CL)
        c.rect(bx, 5, bx + 3, 13, CL)
        c.vline(bx, 5, 13, CL_HI); c.vline(bx + 3, 5, 13, CL_LO)
        c.px(bx + 1, 3, CL_HI); c.px(bx + 2, 4, CL_LO)
        c.rect(bx + 1, 2, bx + 2, 2, "brass")
        c.px(bx + 1, 2, "brassHi"); c.px(bx + 2, 2, "brassLo")
        c.hline(bx, bx + 3, 8, "#d8dcc8")
        c.px(bx + 1, 8, "#3a4a26"); c.px(bx + 2, 8, "#3a4a26")
        c.hline(bx, bx + 3, 11, STEEL_LO)
        c.px(bx, 11, STEEL_M)
        c.hline(bx, bx + 3, 13, CL_LO)
    # 中央黄铜汇流块
    c.rect(6, 8, 8, 9, "brass")
    c.hline(6, 8, 8, "brassHi"); c.hline(6, 8, 9, "brassLo")


def _etch_back(c):
    c.chassis("etch_station_back")
    # RF 接线盒
    c.box(5, 2, 10, 4, "brass", "brassLo")
    c.hline(5, 10, 2, "brassHi")
    c.px(5, 3, "brassHi"); c.px(10, 3, "brassLo")
    # 粗铜同轴缆
    c.pipe_v(6, 5, 13, "copper")
    c.hline(5, 9, 8, "frameLo"); c.hline(5, 9, 13, "frameLo")
    # 排气格栅
    c.frame(10, 4, 13, 12, "frameLo")
    c.vent(11, 5, 12, 11, horizontal=True, dark_c="dark", hi_c="frameLo")


def _etch_bottom(c):
    c.chassis("etch_station_bottom")
    # 黄黑警示条（上下）
    c.hazard(2, 2, 13, 3)
    c.hazard(2, 12, 13, 13)
    # 中央面板
    c.frame(2, 4, 13, 11, "frame")
    c.rect(3, 5, 12, 10, "bodyLo")
    # 接地铜柱 + 螺母
    c.rect(7, 4, 8, 8, COPPER)
    c.vline(7, 4, 8, COPPER_HI); c.vline(8, 4, 8, COPPER_LO)
    c.rect(6, 6, 9, 6, "brass")
    c.px(6, 6, "brassHi"); c.px(9, 6, "brassLo")
    # 接地符号
    c.hline(5, 10, 9, GREEN)
    c.hline(6, 9, 10, GREEN)
    c.hline(7, 8, 11, GREEN)
    # 面板螺栓
    for (x, y) in ((3, 5), (12, 5), (3, 10), (12, 10)):
        c.px(x, y, "rivet")


# ══════════════════════════════════════════════════════════════════════════
# 11. strip_station 去胶站
# ══════════════════════════════════════════════════════════════════════════
def _strip_front(c):
    c.chassis("strip_station_front")
    # 橙红氧等离子灰化窗
    ix0, iy0, ix1, iy1 = c.win(2, 2, 9, 10)        # 内区 x4..7, y4..8
    c.rect(ix0, iy0, ix1, iy1, "#160d0a")
    # 喷淋电极
    c.px(4, 4, STEEL_LO); c.px(5, 4, STEEL_HI); c.px(6, 4, STEEL_HI); c.px(7, 4, STEEL_LO)
    # 灰化辉光
    c.px(4, 5, ASH_DK); c.px(5, 5, ASH_LT); c.px(6, 5, ASH_LT); c.px(7, 5, ASH_DK)
    c.px(4, 6, ASH_MD); c.px(5, 6, ASH_HI); c.px(6, 6, ASH_HI); c.px(7, 6, ASH_MD)
    # 晶圆
    c.px(4, 7, ASH_MD); c.px(5, 7, "#e8dcd0"); c.px(6, 7, "#b8aca0"); c.px(7, 7, ASH_MD)
    # 热底座
    c.px(4, 8, ASH_DD); c.px(5, 8, "#8a3a1c"); c.px(6, 8, "#6e3018"); c.px(7, 8, ASH_DD)
    # 中：O2 浮子流量计（竖管 + 浮子）
    c.box(10, 2, 12, 8, "#0c1220", "frameLo")
    c.px(11, 3, "#0c1220"); c.px(11, 4, "#0c1220")
    c.px(11, 5, "#b0d8f0"); c.px(11, 6, "#6ab4e8")
    c.px(11, 7, "#2a5a8a")
    c.px(10, 3, "frameHi"); c.px(12, 3, "frameHi")
    c.px(10, 6, "frameHi"); c.px(12, 6, "frameHi")
    c.px(11, 2, "brass"); c.px(11, 8, "brass")
    # 右下：功率表
    c.dial(12, 11, 2.2, 55, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")


def _strip_top(c):
    c.chassis("strip_station_top")
    # 排烟罩主体
    c.rect(2, 4, 13, 13, STEEL_M)
    c.hline(2, 13, 4, STEEL_HI); c.vline(2, 4, 13, STEEL_HI)
    c.hline(2, 13, 13, STEEL_LO); c.vline(13, 4, 13, STEEL_LO)
    # 百叶
    for y in (6, 8, 10, 12):
        c.hline(4, 11, y, "dark")
    # 排气管口
    c.rect(5, 2, 10, 4, STEEL_M)
    c.frame(5, 2, 10, 4, STEEL_LO)
    c.rect(6, 3, 9, 3, "dark")
    c.hline(5, 10, 2, STEEL_M)
    # 四角螺钉
    for (x, y) in ((3, 5), (12, 5), (3, 12), (12, 12)):
        c.px(x, y, "rivet")


def _strip_side(c):
    c.chassis("strip_station_side")
    # 氧气瓶（圆肩钢瓶）
    c.rect(6, 3, 9, 3, O2)
    c.rect(5, 4, 10, 4, O2)
    c.rect(4, 5, 11, 13, O2)
    c.hline(5, 10, 4, O2_HI)
    c.vline(4, 5, 13, O2_HI); c.vline(11, 5, 13, O2_LO)
    c.hline(4, 11, 13, O2_LO)
    c.px(5, 5, O2_HI); c.px(10, 13, O2_LO)
    # 瓶帽阀门
    c.rect(6, 2, 9, 2, "brass")
    c.px(6, 2, "brassHi"); c.px(9, 2, "brassLo")
    c.px(7, 3, "brassLo"); c.px(8, 3, "brassLo")
    # O2 标签
    c.rect(4, 7, 11, 11, "#dce8f0")
    c.readout(5, 7, "O2", O2_LO)
    c.px(4, 12, O2_HI); c.px(11, 12, O2_LO)


def _strip_back(c):
    c.chassis("strip_station_back")
    # 排气圆口
    for y in range(1, 10):
        for x in range(1, 10):
            d = math.hypot(x - 5, y - 5)
            if d <= 3.5:
                if d > 2.6:
                    c.px(x, y, STEEL_HI if (x + y) % 2 == 0 else STEEL_LO)
                elif d > 1.7:
                    c.px(x, y, STEEL_M)
                else:
                    c.px(x, y, "#14171a")
    c.px(5, 5, "#2e3237"); c.px(4, 5, "#3a3f45"); c.px(6, 4, "#3a3f45")
    # 右上通风缝
    c.frame(9, 2, 13, 7, "frameLo")
    c.vent(10, 3, 12, 6, horizontal=True, dark_c="dark", hi_c="frameLo")
    # 右下三相电源接头
    c.box(9, 9, 13, 13, "dark", "frameLo")
    c.vline(10, 10, 12, RED)
    c.vline(11, 10, 12, AMBER)
    c.vline(12, 10, 12, BLUE)


def _strip_bottom(c):
    c.chassis("strip_station_bottom")
    # 左右黄黑警示条
    c.hazard(2, 2, 3, 13)
    c.hazard(12, 2, 13, 13)
    # 灰烬托盘格栅
    c.rect(4, 2, 11, 13, "dark")
    for y in range(3, 14, 2):
        c.hline(4, 11, y, STEEL_LO)
    # 灰烬与余烬
    for (x, y, col) in ((5, 4, "#8a8a86"), (6, 4, "#6a6a66"), (9, 4, ORANGE_D),
                        (9, 6, "#7a7a76"), (7, 8, "#8a8a86"), (6, 8, "#c85a26"),
                        (10, 10, "#5a5a56"), (6, 12, "#7a7a76"), (8, 12, ORANGE_D)):
        c.px(x, y, col)


# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "arc_furnace": {
        "desc": "石墨电极电弧熔化硅料/金属，为拉晶与合金化提供熔体。",
        "front": _arc_front, "side": _arc_side, "top": _arc_top,
        "back": _arc_back, "bottom": _arc_bottom,
    },
    "zone_refiner": {
        "desc": "移动加热环反复扫过硅锭，利用分凝提纯多晶硅（区域熔炼）。",
        "front": _zone_front, "side": _zone_side, "top": _zone_top,
        "back": _zone_back, "bottom": _zone_bottom,
    },
    "crystal_puller": {
        "desc": "籽晶浸入熔硅后旋转提拉，直拉生长单晶硅棒。",
        "front": _puller_front, "side": _puller_side, "top": _puller_top,
        "back": _puller_back, "bottom": _puller_bottom,
    },
    "wafer_saw": {
        "desc": "金刚石圆锯片高速旋转把晶锭切片/划片成晶圆。",
        "front": _saw_front, "side": _saw_side, "top": _saw_top,
        "back": _saw_back, "bottom": _saw_bottom,
    },
    "polisher": {
        "desc": "旋转抛光盘配合浆料把晶圆表面研磨镜面化。",
        "front": _polish_front, "side": _polish_side, "top": _polish_top,
        "back": _polish_back, "bottom": _polish_bottom,
    },
    "clean_station": {
        "desc": "超声水槽清除晶圆表面颗粒与残留药液。",
        "front": _clean_front, "side": _clean_side, "top": _clean_top,
        "back": _clean_back, "bottom": _clean_bottom,
    },
    "furnace_station": {
        "desc": "石英管高温扩散/氧化/退火，在晶圆表面生长氧化层或掺杂。",
        "front": _furnace_front, "side": _furnace_side, "top": _furnace_top,
        "back": _furnace_back, "bottom": _furnace_bottom,
    },
    "spin_coater": {
        "desc": "高速旋转卡盘把光刻胶均匀甩涂在晶圆表面。",
        "front": _coater_front, "side": _coater_side, "top": _coater_top,
        "back": _coater_back, "bottom": _coater_bottom,
    },
    "develop_station": {
        "desc": "显影液溶解曝光区的光刻胶，把掩模图形显出来。",
        "front": _dev_front, "side": _dev_side, "top": _dev_top,
        "back": _dev_back, "bottom": _dev_bottom,
    },
    "etch_station": {
        "desc": "氯气等离子体选择性刻蚀晶圆上未被保护的区域。",
        "front": _etch_front, "side": _etch_side, "top": _etch_top,
        "back": _etch_back, "bottom": _etch_bottom,
    },
    "strip_station": {
        "desc": "氧气等离子灰化剥离残余光刻胶。",
        "front": _strip_front, "side": _strip_side, "top": _strip_top,
        "back": _strip_back, "bottom": _strip_bottom,
    },
}
