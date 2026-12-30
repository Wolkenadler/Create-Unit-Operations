# -*- coding: utf-8 -*-
"""M10 终端贴图：大气收集机 / 灌装台 / 板框压滤机（16×16 逐像素）。"""
from console_term_lib import *


# ────────────────────────────── 大气收集机 ──────────────────────────────
def _atmosphere_collector_front(c):
    c.chassis("atmo_front")
    c.win(1, 1, 9, 9)                      # 进气涡轮窗，内区 (3,3)-(7,7)
    # X 形四叶涡轮 + 轮毂
    c.line(5, 5, 3, 3, STEEL_HI)
    c.line(5, 5, 7, 3, STEEL_HI)
    c.line(5, 5, 7, 7, STEEL_HI)
    c.line(5, 5, 3, 7, STEEL_HI)
    c.px(4, 5, STEEL_M)
    c.px(5, 4, STEEL_M)
    c.px(6, 5, STEEL_M)
    c.px(5, 6, STEEL_M)
    c.px(5, 5, WHITE)
    # 旋转气流线
    for x, y in ((3, 4), (6, 3), (7, 5), (4, 7)):
        c.px(x, y, CYAN)
    for x, y in ((3, 5), (5, 3), (7, 6), (5, 7)):
        c.px(x, y, CYAN_D)
    # 进气压力表（右列）
    c.dial(12, 3, 2, 55, needle=AMBER)
    # 运行指示灯
    c.leds(11, 7, [GREEN, AMBER], block=1)
    # 组分分析条：N2 / O2 / Ar / CO2
    c.box(1, 10, 14, 13, "dark", "edge")
    c.rect(2, 11, 8, 12, BLUE)       # N2 78%
    c.rect(9, 11, 11, 12, CYAN)      # O2 21%
    c.rect(12, 11, 12, 12, VIOLET)   # Ar
    c.rect(13, 11, 13, 12, RED)      # CO2
    c.px(2, 11, WHITE)
    c.px(9, 11, WHITE)


def _atmosphere_collector_side(c):
    c.chassis("atmo_side")
    # 立式滤膜罐：黄铜端盖 + 钢筒 + 折褶滤膜
    c.rect(1, 2, 8, 3, "brass")
    c.hline(1, 8, 2, "brassHi")
    c.hline(1, 8, 3, "brassLo")
    c.rect(1, 4, 8, 12, STEEL_LO)
    c.vline(1, 4, 12, STEEL_M)
    c.vline(8, 4, 12, "dark")
    for x in (3, 5, 7):
        c.vline(x, 5, 11, STEEL_HI)
    for x in (4, 6):
        c.vline(x, 5, 11, STEEL_M)
    c.rect(1, 13, 8, 13, "brass")
    c.px(1, 13, "brassHi")
    c.px(8, 13, "brassLo")
    # 铜软管 + 管路闸阀
    c.pipe_h(6, 9, 14, "copper")
    c.rect(11, 5, 12, 8, "brass")
    c.vline(11, 5, 8, "brassHi")
    c.vline(12, 5, 8, "brassLo")
    c.hline(10, 13, 5, "brassHi")
    # 排污旋塞
    c.knob(11, 11, 180, "brass")
    # 识别铭牌
    c.tag(10, 1, 14, 2, CYAN_D, line=CYAN)


def _atmosphere_collector_top(c):
    c.chassis("atmo_top")
    # 进气罩：黄铜压框 + 内嵌格栅
    c.box(1, 1, 14, 14, "dark", "brass")
    c.hline(1, 14, 1, "brassHi")
    c.vline(1, 1, 14, "brassHi")
    c.hline(1, 14, 14, "brassLo")
    c.vline(14, 1, 14, "brassLo")
    # 中梁
    for y in range(2, 14):
        c.px(7, y, STEEL_LO)
        c.px(8, y, STEEL_LO)
    # 横向格栅条
    for y in (3, 5, 7, 9, 11):
        c.hline(2, 13, y, STEEL_M)
        c.px(2, y, STEEL_HI)
        c.px(13, y, STEEL_LO)


def _atmosphere_collector_back(c):
    c.chassis("atmo_back")
    # 排气百叶窗
    c.box(2, 1, 13, 9, "dark", "frameLo")
    for y in (2, 4, 6, 8):
        c.hline(3, 12, y, STEEL_M)
        if y < 8:
            c.hline(4, 12, y + 1, STEEL_LO)
    # 排气汇管 + 法兰
    c.pipe_h(11, 1, 14, "steel")
    for fx in (3, 12):
        c.rect(fx, 10, fx + 1, 13, STEEL_M)
        c.vline(fx, 10, 13, STEEL_HI)
        c.px(fx + 1, 13, STEEL_LO)


def _atmosphere_collector_bottom(c):
    c.chassis("atmo_bottom")
    # 底部进气格栅：横条缝 + 两条加强筋
    c.box(2, 2, 13, 13, "dark", "frameLo")
    c.vent(3, 3, 12, 12, horizontal=True, dark_c="dark", hi_c=STEEL_LO)
    c.vline(5, 3, 12, "frameHi")
    c.vline(10, 3, 12, "frameHi")


# ────────────────────────────── 灌装台 ──────────────────────────────
def _bottling_station_front(c):
    c.chassis("bottle_front")
    c.win(1, 1, 10, 10)                    # 灌装头窗，内区 (3,3)-(8,8)
    # 黄铜灌装头
    c.rect(4, 3, 7, 3, "brass")
    c.px(4, 3, "brassHi")
    c.px(7, 3, "brassLo")
    # 喷嘴
    c.px(5, 4, "brassHi")
    c.px(6, 4, "brassLo")
    # 气体/液丝
    c.px(5, 5, CYAN)
    c.px(3, 5, CYAN_D)
    c.px(8, 4, CYAN_D)
    # 钢瓶：瓶颈 + 肩 + 瓶身液位
    c.px(5, 6, STEEL_HI)
    c.px(6, 6, STEEL_M)
    c.rect(4, 7, 7, 7, STEEL_M)
    c.px(4, 7, STEEL_HI)
    c.px(7, 7, STEEL_LO)
    c.px(4, 8, STEEL_LO)
    c.px(5, 8, CYAN)
    c.px(6, 8, CYAN_D)
    c.px(7, 8, STEEL_LO)
    # 进气压力表（右列）
    c.dial(12.5, 3, 2, 40, needle=AMBER)
    # 瓶位就绪指示灯
    c.leds(12, 7, [GREEN], block=2)
    # 灌装流量/液位条
    c.bar(1, 11, 9, 13, 0.7, CYAN)
    # 流量调节旋钮
    c.knob(11, 11, 90, "brass")


def _bottling_station_side(c):
    c.chassis("bottle_side")
    # 钢瓶架：蓝标带钢瓶
    c.px(2, 1, "brassHi")
    c.px(3, 1, "brass")
    c.px(2, 2, STEEL_M)
    c.px(3, 2, STEEL_LO)
    c.rect(1, 3, 4, 12, STEEL_M)
    c.vline(1, 3, 12, STEEL_HI)
    c.vline(4, 3, 12, STEEL_LO)
    c.hline(1, 4, 3, STEEL_HI)
    c.hline(1, 4, 6, CYAN)
    c.hline(1, 4, 7, CYAN_D)
    c.rect(1, 13, 4, 13, STEEL_LO)
    # 备用瓶：琥珀标带
    c.px(9, 1, "brassHi")
    c.px(10, 1, "brass")
    c.px(9, 2, STEEL_M)
    c.px(10, 2, STEEL_LO)
    c.rect(8, 3, 11, 12, STEEL_M)
    c.vline(8, 3, 12, STEEL_HI)
    c.vline(11, 3, 12, STEEL_LO)
    c.hline(8, 11, 3, STEEL_HI)
    c.hline(8, 11, 7, AMBER)
    c.hline(8, 11, 8, AMBER_D)
    c.rect(8, 13, 11, 13, STEEL_LO)
    # 底部连通管 + 顶部充装软管
    c.pipe_h(11, 5, 7, "copper")
    c.pipe_v(12, 2, 6, "copper")
    # 黄铜压瓶带
    c.hline(1, 11, 9, "brassHi")
    c.hline(1, 11, 10, "brass")
    # 充装阀旋钮
    c.knob(12, 8, 90, "brass")


def _bottling_station_top(c):
    c.chassis("bottle_top")
    # 两条导轨
    c.hline(2, 13, 2, "frameLo")
    c.hline(2, 13, 13, "frameLo")
    # 黄铜灌装横梁
    c.rect(1, 4, 14, 11, "brass")
    c.hline(1, 14, 4, "brassHi")
    c.hline(1, 14, 11, "brassLo")
    c.vline(1, 5, 10, "brassHi")
    c.vline(14, 5, 10, "brassLo")
    # 三个灌装头（喷嘴朝下）
    for x0 in (2, 7, 12):
        c.rect(x0, 6, x0 + 1, 9, "dark")
        c.px(x0, 6, "brassHi")
        c.px(x0, 7, CYAN)
        c.px(x0 + 1, 8, CYAN_D)
        c.px(x0, 9, "brassLo")


def _bottling_station_back(c):
    c.chassis("bottle_back")
    # 供气总管 + 中央关断阀
    c.pipe_h(2, 1, 14, "copper")
    c.rect(6, 1, 9, 5, "brass")
    c.hline(6, 9, 1, "brassHi")
    c.hline(6, 9, 5, "brassLo")
    c.vline(6, 1, 5, "brassHi")
    c.vline(9, 1, 5, "brassLo")
    c.px(7, 3, "brassHi")
    c.px(8, 3, "brassLo")
    # 两侧下供气立管
    c.pipe_v(1, 5, 13, "copper")
    c.pipe_v(12, 5, 13, "copper")
    # 通风百叶
    c.box(4, 8, 11, 13, "dark", "frameLo")
    c.hline(5, 10, 9, "frameLo")
    c.hline(5, 10, 11, "frameLo")


def _bottling_station_bottom(c):
    c.chassis("bottle_bottom")
    # 防滑花纹钢板
    c.box(2, 2, 13, 13, STEEL_LO, "edge")
    for y in range(3, 13):
        for x in range(3, 13):
            if (x + y) % 4 == 0:
                c.px(x, y, STEEL_HI)
            elif (x - y) % 4 == 0:
                c.px(x, y, STEEL_M)
    # 四角黄铜地脚螺栓
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.px(x, y, "brassHi")


# ────────────────────────────── 板框压滤机 ──────────────────────────────
def _filter_press_front(c):
    c.chassis("press_front")
    c.win(1, 1, 10, 10)                    # 滤板组窗，内区 (3,3)-(8,8)
    # 顶部吊轨
    c.hline(3, 8, 3, STEEL_M)
    # 一排滤板与滤饼（交替竖直列）
    for y in range(4, 8):
        c.px(3, y, STEEL_HI)   # 固定端板
        c.px(4, y, ORANGE_D)   # 滤饼
        c.px(5, y, STEEL_M)    # 滤板
        c.px(6, y, COPPER)     # 滤饼
        c.px(7, y, STEEL_M)    # 滤板
        c.px(8, y, STEEL_LO)   # 压紧端板
    # 滤液滴
    c.px(4, 8, CYAN)
    c.px(6, 8, CYAN)
    # 液压压力表
    c.dial(12, 3, 2, 80, needle=AMBER)
    # 滤液管 + 黄铜接头
    c.pipe_v(12, 6, 13, "steel")
    c.rect(12, 7, 14, 8, "brass")
    c.hline(12, 14, 7, "brassHi")
    c.hline(12, 14, 8, "brassLo")
    # 排液/泄压旋钮
    c.knob(2, 11, 135, "brass")


def _filter_press_side(c):
    c.chassis("press_side")
    # 进料矿浆管（钢）+ 法兰
    c.pipe_h(5, 1, 14, "steel")
    for fx in (3, 11):
        c.vline(fx, 4, 8, STEEL_HI)
    # 闸阀阀体 + 手轮
    c.rect(6, 4, 9, 8, "brass")
    c.vline(6, 4, 8, "brassHi")
    c.vline(9, 4, 8, "brassLo")
    c.hline(6, 9, 4, "brassHi")
    c.hline(6, 9, 8, "brassLo")
    c.knob(7, 1, 0, "brass")
    # 取样/排料支管
    c.pipe_v(12, 8, 11, "copper")
    # 矿浆铭牌
    c.tag(1, 11, 4, 12, ORANGE_D, line=ORANGE)


def _filter_press_top(c):
    c.chassis("press_top")
    # 液压油缸：红色缸筒 + 两端钢端盖 + 活塞杆
    c.rect(2, 5, 10, 10, RED_D)
    c.hline(2, 10, 5, RED)
    c.hline(2, 10, 10, "#5f1c12")
    c.rect(1, 4, 2, 11, STEEL_M)
    c.vline(1, 4, 11, STEEL_HI)
    c.vline(2, 4, 11, STEEL_LO)
    c.rect(10, 4, 11, 11, STEEL_M)
    c.vline(10, 4, 11, STEEL_HI)
    c.vline(11, 4, 11, STEEL_LO)
    c.rect(12, 7, 14, 8, STEEL_HI)
    c.hline(12, 14, 8, STEEL_M)
    # 两个液压油口
    for fx in (4, 7):
        c.rect(fx, 3, fx + 1, 4, "brass")
        c.hline(fx, fx + 1, 3, "brassHi")


def _filter_press_back(c):
    c.chassis("press_back")
    # 液压泵电机
    c.rect(1, 3, 5, 9, STEEL_M)
    c.vline(1, 3, 9, STEEL_HI)
    c.vline(5, 3, 9, STEEL_LO)
    c.hline(1, 5, 3, STEEL_HI)
    c.hline(2, 4, 5, STEEL_LO)
    c.hline(2, 4, 7, STEEL_LO)
    c.px(3, 6, "brass")
    # 泵-散热器联轴
    c.vline(6, 5, 7, "brass")
    c.px(6, 5, "brassHi")
    c.px(6, 7, "brassLo")
    # 液压泵站散热栅
    c.box(7, 2, 13, 10, "dark", "frameLo")
    for x in (8, 10, 12):
        c.vline(x, 3, 9, STEEL_LO)
    # 油箱 + 油位视条
    c.box(1, 11, 13, 13, "dark", "frameLo")
    c.hline(2, 8, 12, AMBER_D)


def _filter_press_bottom(c):
    c.chassis("press_bottom")
    # 接液盘：钢盘沿 + 深盘底
    c.frame(1, 2, 14, 12, STEEL_M)
    c.hline(1, 14, 2, STEEL_HI)
    c.hline(1, 14, 12, STEEL_LO)
    c.rect(2, 3, 13, 11, "dark")
    # 滤液池 + 液面
    c.rect(2, 9, 13, 11, CYAN_D)
    c.hline(2, 13, 9, CYAN)
    # 上方落滴
    for x, ys in ((5, (3, 5, 7)), (10, (4, 6, 8))):
        for y in ys:
            c.px(x, y, CYAN)
    # 落点涟漪
    c.px(4, 10, CYAN)
    c.px(6, 10, CYAN)
    c.px(9, 10, CYAN)
    c.px(11, 10, CYAN)
    # 底部排液塞
    c.px(7, 12, "brassHi")
    c.px(8, 12, "brassLo")


DESIGNS = {
    "atmosphere_collector": {
        "desc": "风机抽吸大气并分离收集气体",
        "front": _atmosphere_collector_front,
        "side": _atmosphere_collector_side,
        "top": _atmosphere_collector_top,
        "back": _atmosphere_collector_back,
        "bottom": _atmosphere_collector_bottom,
    },
    "bottling_station": {
        "desc": "将分离出的气体灌装入钢瓶",
        "front": _bottling_station_front,
        "side": _bottling_station_side,
        "top": _bottling_station_top,
        "back": _bottling_station_back,
        "bottom": _bottling_station_bottom,
    },
    "filter_press": {
        "desc": "板框压滤分离滤液与滤饼",
        "front": _filter_press_front,
        "side": _filter_press_side,
        "top": _filter_press_top,
        "back": _filter_press_back,
        "bottom": _filter_press_bottom,
    },
}
