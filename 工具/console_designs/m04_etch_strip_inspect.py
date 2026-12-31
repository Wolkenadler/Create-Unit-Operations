# -*- coding: utf-8 -*-
"""m04：刻蚀站 / 去胶站 / 检测站 三台中控台 16×16 五面贴图（逐像素）。"""
import math

from console_term_lib import *


# ── 共用小件（仅本文件私有，各机画法/配色不同）──────────────────────────────
def _float_meter(c, x0, y0, x1, y1, liquid, float_hi, float_y):
    """竖管浮子流量计（x0..x1 外框 3 宽，内芯 1 列，顶部/底部黄铜帽）。"""
    c.box(x0, y0, x1, y1, "dark", "frameLo")
    for y in range(y0 + 1, y1):
        for x in range(x0 + 1, x1):
            c.px(x, y, liquid if y > float_y else "#0c1014")
    # 右侧壁刻度
    for y in range(y0 + 1, y1):
        if (y - y0) % 2 == 0:
            c.px(x1, y, "frameHi")
    # 浮子
    c.hline(x0, x1, float_y, "brassLo")
    c.hline(x0 + 1, x1 - 1, float_y, float_hi)
    c.px(x0 + 1, float_y, WHITE)
    # 顶/底黄铜帽
    c.hline(x0, x1, y0, "brass")
    c.px(x0, y0, "brassHi")
    c.px(x1, y0, "brassLo")
    c.hline(x0, x1, y1, "brassLo")
    c.px(x0, y1, "brass")
    c.px(x1, y1, "brassLo")


def _chlorine_tank(c, x0, x1, gauge=False):
    """立式氯气瓶（5 格宽）：y1 阀轮 / y2 肩 / y3..y12 瓶身 / y13 底座。"""
    cx = (x0 + x1) // 2
    # 阀轮与阀颈
    c.hline(cx - 1, cx + 1, 1, "brass")
    c.px(cx, 1, "brassHi")
    c.px(cx, 2, "brass")
    c.px(cx - 1, 2, "brassLo")
    c.px(cx + 1, 2, "brassLo")
    # 瓶肩
    c.hline(x0 + 1, x1 - 1, 3, STEEL_HI)
    c.px(x0 + 1, 3, STEEL_HI)
    c.px(x1 - 1, 3, STEEL_LO)
    # 瓶身钢筒（高光在左，暗边在右）
    for y in range(4, 13):
        c.px(x0, y, STEEL_LO)
        c.px(x0 + 1, y, STEEL_HI)
        c.px(x0 + 2, y, STEEL_M)
        c.px(x0 + 3, y, STEEL_M)
        c.px(x1, y, STEEL_LO)
    c.hline(x0, x1, 12, STEEL_LO)
    # 氯气色标带
    c.rect(x0, 6, x1, 7, CHLORINE)
    c.hline(x0, x1, 7, "#93a832")
    c.px(cx, 6, "dark")
    # 底座
    c.hline(x0, x1, 13, "frameLo")
    c.px(x0, 13, "edge")
    c.px(x1, 13, "edge")
    if gauge:
        c.dial(cx, 10, 2, 125, face="#10171d", rim="brass", needle=RED)


# ══════════════════════════════════════════════════════════════════════════════
# 1) 刻蚀站 etch_station —— 氯气等离子刻蚀
# ══════════════════════════════════════════════════════════════════════════════
def _etch_station_front(c):
    c.chassis("etch_station_front")
    # 紫色等离子腔观察窗：外 x1..8 y1..9，内 x3..6 y3..7
    c.win(1, 1, 8, 9)
    c.rect(3, 3, 6, 7, "#140c24")
    # y3 上电极
    c.px(3, 3, STEEL_HI)
    c.px(4, 3, STEEL_M)
    c.px(5, 3, STEEL_M)
    c.px(6, 3, STEEL_LO)
    # y4..5 紫色等离子 + 氯气丝
    c.px(3, 4, PLASMA)
    c.px(4, 4, VIOLET)
    c.px(5, 4, PLASMA)
    c.px(6, 4, CHLORINE)
    c.px(3, 5, VIOLET)
    c.px(4, 5, CHLORINE)
    c.px(5, 5, PLASMA)
    c.px(6, 5, VIOLET)
    # y6 晶圆
    c.px(3, 6, STEEL_HI)
    c.px(4, 6, STEEL_HI)
    c.px(5, 6, STEEL_M)
    c.px(6, 6, STEEL_LO)
    # y7 下电极/基座
    c.px(3, 7, COPPER_LO)
    c.px(4, 7, COPPER)
    c.px(5, 7, COPPER)
    c.px(6, 7, COPPER_LO)
    # 中：氯气浮子流量计 x9..11 y1..8
    _float_meter(c, 9, 1, 11, 8, CHLORINE, "#e6ee8a", 4)
    # 右：铭牌 / 旋钮 / RF 功率表
    c.tag(12, 1, 14, 2, VIOLET, "#6a52b8")
    c.knob(12, 4, 45)
    c.dial(12, 11, 2, 60, face="#10171d", rim="brass", needle=AMBER)
    # 左下：运行/告警灯
    c.leds(2, 12, [GREEN, AMBER], 2)


def _etch_station_side(c):
    c.chassis("etch_station_side")
    # 顶部联通管（两瓶阀轮之间）
    c.hline(5, 10, 1, "brassLo")
    c.px(7, 1, "brass")
    c.px(8, 1, "brass")
    # 双氯气瓶
    _chlorine_tank(c, 2, 6, gauge=False)
    _chlorine_tank(c, 9, 13, gauge=True)
    # 瓶底固定卡箍
    c.hline(2, 6, 14, "frameLo")
    c.hline(9, 13, 14, "frameLo")
    c.px(2, 14, "edge")
    c.px(6, 14, "edge")
    c.px(9, 14, "edge")
    c.px(13, 14, "edge")


def _etch_station_top(c):
    c.chassis("etch_station_top")
    # 氯气主歧管（横贯）
    c.pipe_h(4, 1, 14, "steel")
    # 两端法兰
    c.vline(1, 3, 7, "brass")
    c.px(1, 3, "brassHi")
    c.px(1, 7, "brassLo")
    c.vline(14, 3, 7, "brass")
    c.px(14, 3, "brassHi")
    c.px(14, 7, "brassLo")
    # 气体铭牌
    c.tag(5, 1, 10, 2, "#9fb43a", "dark")
    # 三路支管 + 阀门（手柄红/黄/绿）
    handles = (RED, AMBER, GREEN)
    for i, cx in enumerate((3, 7, 11)):
        c.pipe_v(cx - 1, 7, 9, "steel")
        c.box(cx - 1, 10, cx + 1, 12, "brass", "brassLo")
        c.px(cx - 1, 10, "brassHi")
        c.px(cx, 10, "brassHi")
        c.hline(cx - 2, cx + 2, 11, handles[i])
        c.px(cx, 11, "dark")
        c.hline(cx - 1, cx + 1, 13, "brassLo")


def _etch_station_back(c):
    c.chassis("etch_station_back")
    # RF 同轴接头（左上）
    c.box(1, 1, 5, 5, "dark", "brass")
    c.px(1, 1, "brassHi")
    c.px(2, 1, "brassHi")
    c.px(1, 2, "brassHi")
    c.px(5, 5, "brassLo")
    c.px(4, 5, "brassLo")
    c.px(5, 4, "brassLo")
    c.frame(2, 2, 4, 4, "frameLo")
    c.px(3, 3, ORANGE)
    # RF 标识
    c.readout(7, 2, "RF", ORANGE)
    # RF 铜缆：下走再右折到插头
    c.pipe_v(2, 6, 10, "copper")
    c.pipe_h(10, 2, 6, "copper")
    c.box(7, 9, 9, 13, "brass", "brassLo")
    c.px(7, 9, "brassHi")
    c.px(8, 9, "brassHi")
    c.px(8, 11, "dark")
    # 排气栅（右侧）
    c.box(10, 7, 14, 13, "dark", "frameLo")
    c.rect(11, 8, 13, 12, "dark")
    c.vent(11, 8, 13, 12, horizontal=True, dark_c="dark", hi_c="frameLo")
    c.px(10, 7, "rivet")
    c.px(14, 13, "rivet")
    # 底部排气方向标记
    c.px(2, 13, STEEL_HI)
    c.px(4, 13, STEEL_HI)
    c.px(3, 13, STEEL_LO)


def _etch_station_bottom(c):
    c.chassis("etch_station_bottom")
    # 上/下黄黑警示条
    c.hazard(1, 1, 14, 2)
    c.hazard(1, 12, 14, 13)
    # 左侧接地线
    c.hline(1, 4, 6, COPPER)
    c.hline(1, 4, 7, COPPER_LO)
    # 中央黄铜接地柱
    c.box(5, 4, 10, 9, "brass", "brassLo")
    c.frame(6, 5, 9, 8, "brassLo")
    c.rect(7, 6, 8, 7, COPPER_HI)
    c.px(7, 6, "dark")
    c.px(8, 7, "dark")
    c.px(5, 4, "brassHi")
    c.px(6, 4, "brassHi")
    # 右侧绿色接地符号
    c.vline(12, 4, 6, GREEN)
    c.hline(10, 14, 7, GREEN)
    c.hline(11, 13, 8, GREEN)
    c.px(12, 9, GREEN)


# ══════════════════════════════════════════════════════════════════════════════
# 2) 去胶站 strip_station —— 氧等离子灰化
# ══════════════════════════════════════════════════════════════════════════════
def _strip_station_front(c):
    c.chassis("strip_station_front")
    # 橙红氧等离子灰化窗：外 x1..8 y1..9，内 x3..6 y3..7
    c.win(1, 1, 8, 9)
    c.rect(3, 3, 6, 7, "#1e0f08")
    # y3 上电极
    c.px(3, 3, STEEL_M)
    c.px(4, 3, STEEL_M)
    c.px(5, 3, STEEL_M)
    c.px(6, 3, STEEL_LO)
    # y4..5 橙红辉光 + 灰烬飞屑
    c.px(3, 4, ORANGE)
    c.px(4, 4, GOLD)
    c.px(5, 4, ORANGE)
    c.px(6, 4, ORANGE_D)
    c.px(3, 5, RED)
    c.px(4, 5, ORANGE)
    c.px(5, 5, GOLD)
    c.px(6, 5, ORANGE)
    # y6 晶圆（表面残灰）
    c.px(3, 6, STEEL_HI)
    c.px(4, 6, STEEL_HI)
    c.px(5, 6, "#6a6f73")
    c.px(6, 6, STEEL_LO)
    # y7 基座
    c.px(3, 7, COPPER_LO)
    c.px(4, 7, COPPER)
    c.px(5, 7, COPPER)
    c.px(6, 7, COPPER_LO)
    # 中：O2 浮子流量计 x9..11 y1..8
    _float_meter(c, 9, 1, 11, 8, BLUE, "#a8d8f8", 5)
    # 右：铭牌 / 旋钮 / 功率表
    c.tag(12, 1, 14, 2, ORANGE, "#b85e22")
    c.knob(12, 4, 135)
    c.dial(12, 11, 2, 120, face="#10171d", rim="brass", needle=RED)
    # 左下：运行/告警灯
    c.leds(2, 12, [GREEN, RED], 2)


def _strip_station_side(c):
    c.chassis("strip_station_side")
    # 顶部阀轮 + 阀颈
    c.hline(5, 10, 1, "brass")
    c.px(7, 1, "brassHi")
    c.px(8, 1, "brassHi")
    c.px(7, 2, "brass")
    c.px(8, 2, "brassLo")
    # 瓶肩
    c.hline(6, 9, 3, BLUE)
    c.px(6, 3, "#6aace8")
    c.px(9, 3, "#235a8e")
    c.hline(5, 10, 4, BLUE)
    c.px(5, 4, "#6aace8")
    c.px(10, 4, "#235a8e")
    # 蓝色氧气瓶身 x4..11 y5..12
    c.rect(4, 5, 11, 12, BLUE)
    c.vline(4, 5, 12, "#235a8e")
    c.vline(5, 5, 12, "#6aace8")
    c.vline(11, 5, 12, "#235a8e")
    # 两道黄铜箍带
    c.hline(4, 11, 6, "brass")
    c.px(4, 6, "brassHi")
    c.px(5, 6, "brassHi")
    c.px(11, 6, "brassLo")
    c.hline(4, 11, 12, "brass")
    c.px(5, 12, "brassHi")
    c.px(11, 12, "brassLo")
    # 白色 O2 大字
    c.readout(5, 7, "O2", WHITE)
    # 底座
    c.hline(4, 11, 13, "#235a8e")
    c.px(4, 13, "#0f3558")
    c.px(11, 13, "#0f3558")
    # 右侧供气铜管
    c.pipe_h(2, 11, 14, "steel")
    # 左侧小压力表
    c.dial(2, 4, 1, 60, face="#10171d", rim="brass", needle=GREEN)


def _strip_station_top(c):
    c.chassis("strip_station_top")
    # 顶部排风短管（肋纹）
    c.vent(6, 1, 9, 4, horizontal=False, dark_c="dark", hi_c="frameLo")
    c.hline(5, 10, 5, "frameLo")
    c.px(5, 5, "frameHi")
    c.px(10, 5, "frameLo")
    # 过渡罩肩
    c.hline(3, 12, 6, "frameLo")
    c.px(3, 6, "edge")
    c.px(12, 6, "edge")
    # 排风罩主体 x2..13 y7..13
    c.box(2, 7, 13, 13, "frameLo", "edge")
    c.rect(3, 8, 12, 12, "dark")
    c.hline(3, 12, 9, "frameLo")
    c.hline(3, 12, 11, "frameLo")
    c.px(3, 9, "frameHi")
    c.px(3, 11, "frameHi")
    # 四角螺栓
    c.px(2, 7, "rivet")
    c.px(13, 7, "rivet")
    c.px(2, 13, "rivet")
    c.px(13, 13, "rivet")


def _strip_station_back(c):
    c.chassis("strip_station_back")
    # 顶部排气主管
    c.pipe_h(3, 1, 14, "steel")
    # 主管法兰阀
    c.rect(6, 2, 7, 6, "brass")
    c.px(6, 2, "brassHi")
    c.px(7, 2, "brassLo")
    c.px(6, 6, "brassLo")
    c.px(7, 6, "brassLo")
    c.px(6, 4, "dark")
    c.px(7, 4, "dark")
    # 排气栅（左下）
    c.box(2, 7, 7, 13, "dark", "frameLo")
    c.rect(3, 8, 6, 12, "dark")
    c.vent(3, 8, 6, 12, horizontal=True, dark_c="dark", hi_c="frameLo")
    c.px(2, 7, "rivet")
    c.px(7, 13, "rivet")
    # 电源插头 + 红色电缆（右下）
    c.box(9, 8, 11, 12, "brass", "brassLo")
    c.px(9, 8, "brassHi")
    c.px(10, 8, "brassHi")
    c.px(10, 10, "dark")
    c.px(9, 10, RED)
    c.pipe_h(10, 11, 14, "red")
    # 左上角灰烬标记
    c.px(2, 1, "#8a8478")
    c.px(4, 1, "#5c5850")
    c.px(3, 1, "#a8a296")


def _strip_station_bottom(c):
    c.chassis("strip_station_bottom")
    # 上/下黄黑警示条
    c.hazard(1, 1, 14, 2)
    c.hazard(1, 12, 14, 13)
    # 灰烬托盘（黄铜沿 + 炭黑底）
    c.box(2, 4, 13, 11, "dark", "brassLo")
    c.px(2, 4, "brassHi")
    c.px(3, 4, "brassHi")
    c.px(13, 11, "brassLo")
    c.rect(3, 5, 12, 10, "dark")
    # 托盘竖栅条
    for x in (4, 6, 8, 10, 12):
        c.vline(x, 5, 10, "frameLo")
    # 残留灰烬颗粒
    c.px(3, 6, "#9a9488")
    c.px(5, 7, "#7c776e")
    c.px(7, 6, "#9a9488")
    c.px(9, 8, "#5c5850")
    c.px(11, 7, "#8a857a")
    c.px(5, 9, "#4a4742")
    c.px(9, 5, "#a8a296")
    c.px(3, 9, "#6e6a62")


# ══════════════════════════════════════════════════════════════════════════════
# 3) 检测站 inspect_station —— 光学检测/良品率
# ══════════════════════════════════════════════════════════════════════════════
def _inspect_station_front(c):
    c.chassis("inspect_station_front")
    # 显微镜视野窗：外 x1..9 y1..10，内 x3..7 y3..8
    c.win(1, 1, 9, 10)
    c.rect(3, 3, 7, 8, "#0a1410")
    # 十字准星（暗绿）
    c.hline(3, 7, 5, "#1e7a3e")
    c.vline(5, 3, 8, "#1e7a3e")
    # 绿色扫描线（y7 整行 + 右端亮点）
    c.hline(3, 7, 7, GREEN)
    c.px(7, 7, "#c8f0d0")
    # 缺陷点
    c.px(6, 4, RED)
    c.px(4, 6, RED_D)
    # 芯片焊盘/走线
    c.px(3, 3, "#1e7a3e")
    c.px(7, 3, "#1e7a3e")
    c.px(3, 8, "#1e7a3e")
    c.px(7, 8, "#1e7a3e")
    c.px(4, 4, "#16522c")
    c.px(6, 6, "#16522c")
    c.px(5, 5, CYAN_D)
    # 良品率 % 屏（右上）
    c.crt(10, 1, 14, 7)
    c.readout(11, 2, "9", GREEN)
    c.readout(10, 9, "%", GREEN)
    # pass / fail 灯（左下）
    c.leds(2, 12, [GREEN, RED], 2)


def _inspect_station_top(c):
    c.chassis("inspect_station_top")
    # 双目目镜（左右各一）
    c.box(2, 1, 5, 4, "dark", "brass")
    c.rect(3, 2, 4, 3, "screenHi")
    c.px(3, 2, CYAN)
    c.px(4, 3, CYAN_D)
    c.px(2, 1, "brassHi")
    c.box(10, 1, 13, 4, "dark", "brass")
    c.rect(11, 2, 12, 3, "screenHi")
    c.px(11, 2, CYAN)
    c.px(12, 3, CYAN_D)
    c.px(10, 1, "brassHi")
    # 镜筒（斜向汇入物镜转盘）
    c.line(3, 5, 6, 7, STEEL_M)
    c.line(4, 5, 7, 6, STEEL_HI)
    c.line(12, 5, 9, 7, STEEL_M)
    c.line(11, 5, 8, 6, STEEL_HI)
    # 物镜转盘/镜头（圆盘，中心蓝色物镜）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 8)
            if d <= 3.35:
                c.px(x, y, "brass" if d > 2.4 else "dark")
    c.px(8, 5, "brassHi")
    c.px(7, 5, "brassHi")
    c.px(6, 8, "frameLo")
    c.px(10, 8, "frameLo")
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 8)
            if d <= 1.45:
                c.px(x, y, CYAN_D)
    c.px(7, 7, CYAN)
    c.px(8, 8, "#0e3a44")
    # 右下调焦旋钮
    c.knob(12, 11, 60)
    # 左下载玻片
    c.box(2, 12, 6, 13, "#123a44", "frameLo")
    c.px(3, 12, CYAN)
    c.px(4, 13, CYAN_D)
    c.px(5, 13, CYAN_D)


def _inspect_station_side(c):
    c.chassis("inspect_station_side")
    # 插座安装板 x3..13 y1..11
    c.box(3, 1, 13, 11, "bodyLo", "frameLo")
    c.px(4, 2, "rivet")
    c.px(12, 2, "rivet")
    c.px(4, 10, "rivet")
    c.px(12, 10, "rivet")
    c.hline(3, 13, 1, "frameHi")
    # 圆形航空插座（黄铜环 + 炭黑芯）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 6)
            if d <= 3.35:
                c.px(x, y, "brass" if d > 2.25 else "dark")
    c.px(7, 3, "brassHi")
    c.px(6, 4, "brassHi")
    c.px(5, 5, "brassHi")
    c.px(11, 8, "brassLo")
    # 5 针镀金插针
    c.px(8, 4, GOLD)
    c.px(7, 5, GOLD)
    c.px(9, 5, GOLD)
    c.px(7, 7, GOLD)
    c.px(9, 7, GOLD)
    c.px(8, 6, "dark")
    # 相机电缆向下引出 + 黄铜卡箍
    c.pipe_v(7, 10, 14, "steel")
    c.hline(6, 10, 11, "brass")
    c.px(6, 11, "brassHi")
    c.px(10, 11, "brassLo")
    c.px(8, 11, "brassLo")
    # 左下相机识别色条
    c.tag(1, 12, 4, 13, GREEN, "#1e7a3e")


def _inspect_station_back(c):
    c.chassis("inspect_station_back")
    # 主通风栅 x2..8 y2..8
    c.box(2, 2, 8, 8, "dark", "frameLo")
    c.rect(3, 3, 7, 7, "dark")
    c.vent(3, 3, 7, 7, horizontal=True, dark_c="dark", hi_c="frameLo")
    c.px(2, 2, "rivet")
    c.px(8, 2, "rivet")
    c.px(2, 8, "rivet")
    c.px(8, 8, "rivet")
    # 副通风栅 x10..13 y2..7
    c.box(10, 2, 13, 7, "dark", "frameLo")
    c.rect(11, 3, 12, 6, "dark")
    c.vent(11, 3, 12, 6, horizontal=True, dark_c="dark", hi_c="frameLo")
    c.px(10, 2, "rivet")
    c.px(13, 7, "rivet")
    # 序列号黄铜铭牌 x9..14 y10..13
    c.tag(9, 10, 14, 13, "brass", STEEL_M)
    c.px(10, 12, "dark")
    c.px(12, 12, "dark")
    c.px(11, 13, "dark")
    c.px(13, 13, "dark")
    c.px(9, 10, "brassHi")


def _inspect_station_bottom(c):
    c.chassis("inspect_station_bottom")
    # 四角减震泡沫脚
    pads = ((1, 1), (11, 1), (1, 11), (11, 11))
    for (x0, y0) in pads:
        c.box(x0, y0, x0 + 3, y0 + 3, "#2c3034", "#565c62")
        c.px(x0 + 1, y0 + 1, "#15181a")
        c.px(x0 + 2, y0 + 2, "#15181a")
        c.px(x0 + 2, y0 + 1, "#3e4348")
        c.px(x0 + 1, y0 + 2, "#3e4348")
        c.px(x0, y0, "#6a7178")
    # 对焦齿条：横向导轨 + 上下齿
    c.rect(1, 6, 14, 9, "dark")
    c.hline(1, 14, 7, STEEL_HI)
    c.hline(1, 14, 8, STEEL_M)
    for x in range(1, 15, 2):
        c.px(x, 6, "frameLo")
        c.px(x, 9, "frameLo")
    # 中央对焦小齿轮（黄铜）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 7.5)
            if d <= 2.3:
                c.px(x, y, "brass")
            if d <= 1.1:
                c.px(x, y, "brassLo")
    c.px(8, 5, "brassLo")
    c.px(8, 10, "brassLo")
    c.px(8, 7, "dark")
    c.px(8, 8, "dark")


DESIGNS = {
    "etch_station": {
        "desc": "氯气等离子刻蚀",
        "front": _etch_station_front,
        "side": _etch_station_side,
        "top": _etch_station_top,
        "back": _etch_station_back,
        "bottom": _etch_station_bottom,
    },
    "strip_station": {
        "desc": "氧等离子去胶灰化",
        "front": _strip_station_front,
        "side": _strip_station_side,
        "top": _strip_station_top,
        "back": _strip_station_back,
        "bottom": _strip_station_bottom,
    },
    "inspect_station": {
        "desc": "光学检测与良品率判定",
        "front": _inspect_station_front,
        "side": _inspect_station_side,
        "top": _inspect_station_top,
        "back": _inspect_station_back,
        "bottom": _inspect_station_bottom,
    },
}
