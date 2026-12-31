# -*- coding: utf-8 -*-
"""m06 封装段三台机器：贴片机 / 键合机 / 塑封机 —— 16×16 五面像素画。"""
import math
from console_term_lib import *


# ─────────────────────────────────────────────────────────────────────────
# 贴片机 die_attacher：真空吸嘴取晶粒贴装到引线框架
# ─────────────────────────────────────────────────────────────────────────
def _die_attacher_front(c):
    c.chassis("die_attacher_front")
    # ① 取放臂观察窗：吸嘴 + 晶粒 + 引线框架
    c.win(1, 1, 9, 10)
    c.px(3, 3, "#20303c")
    c.px(4, 3, "#1a2833")
    c.px(7, 4, "#1a2833")
    c.px(5, 3, STEEL_HI)
    c.px(6, 3, STEEL_M)
    c.px(5, 4, STEEL_M)
    c.px(6, 4, STEEL_LO)
    # 吸嘴头
    c.px(4, 5, STEEL_LO)
    c.px(5, 5, STEEL_HI)
    c.px(6, 5, STEEL_M)
    c.px(7, 5, STEEL_LO)
    # 晶粒（金）
    c.px(5, 6, GOLD)
    c.px(6, 6, GOLD)
    c.px(5, 7, AMBER_D)
    c.px(6, 7, "#b8963e")
    # 引线框架铜条
    for x, col in ((3, COPPER), (4, COPPER), (5, COPPER_HI),
                   (6, COPPER), (7, COPPER_LO)):
        c.px(x, 8, col)
    # ② 对准十字 CRT 屏
    c.crt(10, 1, 14, 6)
    c.vline(12, 2, 5, GREEN)
    c.hline(11, 13, 4, GREEN)
    c.px(12, 4, WHITE)
    c.px(11, 2, CYAN_D)
    c.px(13, 2, CYAN_D)
    c.px(11, 5, CYAN_D)
    c.px(13, 5, CYAN_D)
    # ③ 指示灯 + 旋钮
    c.leds(11, 8, [GREEN, AMBER], block=1)
    c.knob(12, 10, pointer=35)
    # ④ 料盘条（载带 + 晶粒袋）
    c.box(1, 11, 9, 13, "dark", "frameLo")
    for x in range(2, 9):
        c.px(x, 12, GOLD if x % 2 == 0 else AMBER_D)


def _die_attacher_side(c):
    c.chassis("die_attacher_side")
    # 黄铜工具挂轨
    c.hline(2, 13, 2, "brassHi")
    c.hline(2, 13, 3, "brass")
    c.hline(2, 13, 4, "brassLo")
    # 挂钩座
    for hx in (3, 6, 9, 12):
        c.px(hx, 4, "frameLo")
    # 工具 1：长一字起子（钢杆 + 铜柄尾）
    c.vline(3, 5, 9, STEEL_M)
    c.px(3, 5, STEEL_HI)
    c.px(3, 10, STEEL_LO)
    c.px(3, 11, "brassHi")
    # 工具 2：真空吸嘴（钢套 + 金嘴）
    c.vline(6, 5, 8, STEEL_M)
    c.px(6, 5, STEEL_HI)
    c.px(5, 8, STEEL_LO)
    c.px(7, 8, STEEL_LO)
    c.px(6, 9, STEEL_LO)
    c.px(6, 10, GOLD)
    # 工具 3：内六角扳手（L 形）
    c.vline(9, 5, 9, STEEL_M)
    c.px(9, 5, STEEL_HI)
    c.px(10, 9, STEEL_LO)
    c.px(11, 9, STEEL_LO)
    # 工具 4：小毛刷（黄铜柄 + 钢刷头）
    c.vline(12, 5, 8, "brass")
    c.px(12, 5, "brassHi")
    c.px(12, 9, STEEL_M)
    c.px(12, 10, STEEL_LO)
    c.px(11, 10, STEEL_LO)
    c.px(13, 10, STEEL_LO)
    c.px(11, 11, STEEL_LO)
    c.px(13, 11, STEEL_LO)
    # 工具状态灯
    c.px(2, 6, CYAN)
    c.px(2, 7, CYAN_D)
    # 底部识别色条
    c.tag(4, 12, 11, 13, CYAN)


def _die_attacher_top(c):
    c.chassis("die_attacher_top")
    # Y 导轨（左右竖梁）
    c.vline(2, 2, 13, STEEL_M)
    c.vline(3, 2, 13, STEEL_LO)
    c.vline(12, 2, 13, STEEL_LO)
    c.vline(13, 2, 13, STEEL_HI)
    # X 龙门横梁
    c.hline(2, 13, 5, STEEL_HI)
    c.hline(2, 13, 6, STEEL_M)
    c.hline(2, 13, 7, STEEL_LO)
    # 料盘轨
    c.box(4, 10, 11, 12, "dark", "frameLo")
    for x in range(5, 11):
        c.px(x, 11, GOLD if x % 2 == 1 else AMBER_D)
    # 取放头滑车（骑在横梁上）
    c.box(6, 4, 9, 8, "brass", "brassLo")
    c.hline(7, 8, 4, "brassHi")
    c.rect(7, 5, 8, 7, "dark")
    c.px(7, 5, CYAN)
    c.px(8, 7, GOLD)


def _die_attacher_back(c):
    c.chassis("die_attacher_back")
    # 拖链（U 形链节：上排 y3-4、右侧弯头 x9-10、下排 y8-9）
    for x in range(3, 9):
        col = "dark" if ((x - 3) // 2) % 2 == 0 else "frameLo"
        c.px(x, 3, col)
        c.px(x, 4, "frame" if col == "dark" else "dark")
    for y in range(3, 9):
        col = "dark" if ((y - 3) // 2) % 2 == 0 else "frameLo"
        c.px(9, y, col)
        c.px(10, y, "frame" if col == "dark" else "dark")
    for x in range(3, 10):
        col = "dark" if ((x - 3) // 2) % 2 == 0 else "frameLo"
        c.px(x, 8, "frame" if col == "dark" else "dark")
        c.px(x, 9, col)
    # 线缆黄铜接头（左侧上下两处）
    c.rect(1, 2, 2, 5, "brass")
    c.px(1, 2, "brassHi")
    c.px(2, 5, "brassLo")
    c.rect(1, 7, 2, 10, "brass")
    c.px(1, 7, "brassHi")
    c.px(2, 10, "brassLo")
    # 尾部滑块
    c.px(11, 5, STEEL_M)
    c.px(11, 6, STEEL_LO)
    # 下部通风栅
    c.vent(3, 11, 12, 13, horizontal=True)


def _die_attacher_bottom(c):
    c.chassis("die_attacher_bottom")
    # 四角调平脚
    for (fx, fy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.rect(fx - 1, fy - 1, fx + 1, fy + 1, STEEL_LO)
        c.rect(fx - 1, fy - 1, fx, fy, STEEL_M)
        c.px(fx - 1, fy - 1, STEEL_HI)
        c.px(fx, fy, "brassHi")
    # 中央料盘槽
    c.box(5, 6, 10, 9, "dark", "frameLo")
    c.rect(6, 7, 9, 8, COPPER_LO)
    c.px(6, 7, COPPER)
    c.px(9, 8, COPPER)
    c.px(7, 7, GOLD)
    c.px(8, 8, GOLD)
    # 槽口导轨与防滑筋
    c.hline(4, 11, 5, "frameLo")
    c.hline(4, 11, 10, "frameLo")
    c.vline(4, 5, 10, "seam")
    c.vline(11, 5, 10, "seam")


# ─────────────────────────────────────────────────────────────────────────
# 键合机 wire_bonder：劈刀引金线，超声键合焊球
# ─────────────────────────────────────────────────────────────────────────
def _wire_bonder_front(c):
    c.chassis("wire_bonder_front")
    # ① 劈刀 + 金线弧 + 焊球观察窗
    c.win(1, 1, 8, 10)
    c.px(6, 3, "#20303c")
    c.px(3, 5, "#1a2833")
    # 劈刀/瓷嘴
    c.px(4, 3, STEEL_HI)
    c.px(5, 3, STEEL_M)
    c.px(3, 4, STEEL_LO)
    c.px(4, 4, STEEL_HI)
    c.px(5, 4, STEEL_M)
    c.px(6, 4, STEEL_LO)
    c.px(4, 5, STEEL_LO)
    c.px(5, 5, STEEL_LO)
    # 金线弧
    for x in range(3, 7):
        c.px(x, 6, GOLD)
    # 左焊球（球焊）+ 右尾丝
    c.px(3, 7, GOLD)
    c.px(4, 7, WHITE)
    c.px(6, 7, GOLD)
    # 引线框架铜焊盘
    c.px(3, 8, COPPER)
    c.px(4, 8, COPPER_LO)
    c.px(5, 8, COPPER_LO)
    c.px(6, 8, COPPER)
    # ② 超声功率表（大表盘）
    c.dial(11.5, 4.5, 3, 112, needle=ORANGE)
    # ③ 指示灯 + 旋钮
    c.leds(10, 10, [GREEN, AMBER], block=1)
    c.knob(11, 12, pointer=70)
    # ④ 线轴条
    c.box(1, 11, 8, 13, "dark", "frameLo")
    for i, x in enumerate(range(2, 8)):
        c.px(x, 12, GOLD if i % 2 == 0 else AMBER_D)


def _wire_bonder_top(c):
    c.chassis("wire_bonder_top")
    # 双金线轴（左右各一盘，同心绕线 + 黄铜轴心）
    for cx in (4, 11):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - 4)
                if 1.7 <= d <= 2.85:
                    c.px(x, y, GOLD if int(d * 2) % 2 == 0 else AMBER_D)
                elif d < 1.7:
                    c.px(x, y, "brass" if d > 0.9 else "dark")
        c.px(cx - 1, 2, "#eed070")
    # 两股金线汇入键合头
    c.line(5, 6, 7, 8, GOLD)
    c.line(10, 6, 8, 8, GOLD)
    # 键合头（钢块 + 黄铜嘴座 + 瓷嘴）
    c.box(6, 8, 9, 12, "frame", "edge")
    c.hline(7, 8, 8, "frameHi")
    c.rect(7, 9, 8, 10, "dark")
    c.px(7, 9, STEEL_HI)
    c.px(8, 9, STEEL_M)
    c.rect(7, 11, 8, 12, "brass")
    c.px(7, 11, "brassHi")
    c.px(8, 12, "brassLo")
    c.px(7, 13, GOLD)
    c.px(8, 13, AMBER_D)


def _wire_bonder_side(c):
    c.chassis("wire_bonder_side")
    # 金线大卷盘（钢边 + 同心绕线 + 黄铜轴）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 7)
            if 4.9 <= d <= 5.35:
                c.px(x, y, STEEL_M)
            elif 3.0 < d < 4.9:
                c.px(x, y, GOLD if int(d * 2) % 2 == 0 else AMBER_D)
            elif d <= 1.5:
                c.px(x, y, "brass" if d > 0.8 else "dark")
    c.px(5, 3, "#eed070")
    # 张力臂 + 导轮
    c.vline(13, 4, 10, STEEL_M)
    c.px(13, 4, STEEL_HI)
    c.px(13, 10, STEEL_LO)
    c.px(12, 10, STEEL_M)
    c.px(14, 10, STEEL_M)
    c.px(12, 11, STEEL_M)
    c.px(14, 11, STEEL_M)
    c.px(13, 12, STEEL_LO)
    c.px(13, 11, GOLD)
    # 出线（卷盘 -> 导轮）
    c.line(11, 7, 13, 10, GOLD)
    # 底部黄铜底座
    c.box(2, 13, 7, 14, "brass", "brassLo")
    c.px(2, 13, "brassHi")


def _wire_bonder_back(c):
    c.chassis("wire_bonder_back")
    # 铭牌（紫底白字 US1）
    c.tag(1, 1, 14, 6, VIOLET)
    c.readout(2, 2, "US1", WHITE)
    # 通风栅
    c.vent(2, 8, 13, 12, horizontal=True)
    c.frame(2, 8, 13, 12, "frameLo")
    # 底部警示条
    c.hazard(2, 13, 13, 13)


def _wire_bonder_bottom(c):
    c.chassis("wire_bonder_bottom")
    # 四角耐热支脚
    for (fx, fy) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.rect(fx - 1, fy - 1, fx + 1, fy + 1, STEEL_LO)
        c.px(fx - 1, fy - 1, STEEL_HI)
        c.px(fx, fy, "brassHi")
        c.px(fx + 1, fy + 1, "dark")
    # 加热台（发热丝蛇形，中段最红）
    c.box(4, 4, 11, 11, "dark", "frameLo")
    for y in (6, 8, 10):
        col = RED if y == 8 else ORANGE
        c.hline(5, 10, y, col)
        c.px(5, y, "#ee6a48" if y == 8 else "#eca040")
    c.vline(10, 6, 8, ORANGE_D)
    c.vline(5, 8, 10, ORANGE_D)
    # 热电偶引线
    c.line(11, 3, 13, 2, CYAN_D)


# ─────────────────────────────────────────────────────────────────────────
# 塑封机 package_station：合模压注环氧树脂包封
# ─────────────────────────────────────────────────────────────────────────
def _package_station_front(c):
    c.chassis("package_station_front")
    # ① 左：合模压力大表（红针指高压）
    c.dial(4, 4, 3, 150, needle=RED)
    # ② 料筒温度条
    c.bar(1, 9, 7, 11, 0.72, ORANGE)
    c.px(2, 10, "#eca040")
    # ③ 状态灯
    c.leds(2, 13, [GREEN, AMBER], block=1)
    # ④ 右：模具观察窗（压头 + 上模 + 引线框架 + 下模）
    c.win(8, 1, 14, 12)
    c.px(12, 3, "#20303c")
    c.px(10, 10, "#1a2833")
    # 压头
    c.px(11, 3, STEEL_HI)
    c.px(11, 4, STEEL_M)
    # 上模
    c.px(10, 5, STEEL_HI)
    c.px(11, 5, STEEL_HI)
    c.px(12, 5, STEEL_M)
    c.px(10, 6, STEEL_M)
    c.px(11, 6, STEEL_LO)
    c.px(12, 6, STEEL_M)
    # 引线框架 + 熔融树脂
    c.px(10, 7, COPPER)
    c.px(11, 7, AMBER)
    c.px(12, 7, COPPER)
    # 下模
    c.px(10, 8, STEEL_M)
    c.px(11, 8, STEEL_HI)
    c.px(12, 8, STEEL_M)
    c.px(10, 9, STEEL_LO)
    c.px(11, 9, STEEL_M)
    c.px(12, 9, STEEL_LO)
    c.px(10, 10, STEEL_LO)
    c.px(12, 10, STEEL_LO)


def _package_station_top(c):
    c.chassis("package_station_top")
    # 横梁（连接四立柱）
    c.hline(4, 11, 3, "frameLo")
    c.hline(4, 11, 12, "frameLo")
    c.vline(3, 4, 11, "frameLo")
    c.vline(12, 4, 11, "frameLo")
    # 四立柱（钢柱 + 黄铜柱芯）
    for (cx, cy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.rect(cx - 1, cy - 1, cx + 1, cy + 1, STEEL_M)
        c.px(cx - 1, cy - 1, STEEL_HI)
        c.px(cx + 1, cy + 1, STEEL_LO)
        c.px(cx, cy, "brassHi")
    # 中央压机压头（黄铜大螺母 + 中心孔）
    c.box(5, 5, 10, 10, "dark", "frameLo")
    c.rect(6, 6, 9, 9, "brass")
    c.px(6, 6, "brassHi")
    c.px(7, 6, "brassHi")
    c.px(9, 9, "brassLo")
    c.px(8, 9, "brassLo")
    c.rect(7, 7, 8, 8, "brassLo")
    c.px(7, 7, "dark")
    c.px(8, 8, "dark")
    # 液压软管接立柱
    c.line(10, 7, 12, 5, COPPER)
    c.line(5, 8, 4, 10, COPPER_LO)


def _package_station_side(c):
    c.chassis("package_station_side")
    # 树脂料斗顶缘
    c.hline(2, 13, 2, "frameHi")
    c.hline(2, 13, 3, "frameLo")
    # 漏斗体（倒梯形，内装琥珀色树脂颗粒）
    rows = ((4, 2, 13), (5, 2, 13), (6, 3, 12), (7, 4, 11),
            (8, 5, 10), (9, 6, 9), (10, 6, 9))
    for y, x0, x1 in rows:
        c.px(x0, y, "frameHi")
        c.px(x1, y, "frameLo")
        for x in range(x0 + 1, x1):
            t = (x * 3 + y * 5) % 7
            if t == 0:
                col = AMBER_D
            elif t == 3:
                col = GOLD
            else:
                col = AMBER
            c.px(x, y, col)
    # 底部黄铜出料口
    c.hline(6, 9, 11, "brass")
    c.px(6, 11, "brassHi")
    c.px(9, 11, "brassLo")
    # 进料管（钢）
    c.vline(7, 12, 14, STEEL_M)
    c.vline(8, 12, 14, STEEL_LO)
    c.px(7, 12, STEEL_HI)
    c.px(7, 14, "dark")
    c.px(8, 14, "dark")
    # 料斗支腿
    c.vline(2, 12, 14, "frameLo")
    c.vline(13, 12, 14, "frameLo")


def _package_station_back(c):
    c.chassis("package_station_back")
    # 液压站散热栅
    c.box(1, 1, 14, 8, "dark", "frameLo")
    c.vent(2, 2, 13, 7, horizontal=True)
    # 油箱油位视镜
    c.vlevel(2, 9, 4, 13, 0.65, ORANGE, GOLD)
    # 液压管 + 黄铜阀体 + 阀杆手柄
    c.pipe_h(10, 6, 13, "copper")
    c.rect(9, 10, 10, 12, "brass")
    c.px(9, 10, "brassHi")
    c.px(10, 12, "brassLo")
    c.px(10, 11, "dark")
    c.px(10, 9, "brassHi")
    c.px(11, 9, "brass")
    # 底部警示条
    c.hazard(6, 13, 13, 13)


def _package_station_bottom(c):
    c.chassis("package_station_bottom")
    # 四角重型地脚锚栓（钢垫板 + 黄铜六角螺母 + 锚杆孔）
    for (cx, cy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.rect(cx - 2, cy - 2, cx + 2, cy + 2, "frameLo")
        c.px(cx - 2, cy - 2, "frameHi")
        c.px(cx + 2, cy + 2, "dark")
        c.rect(cx - 1, cy - 1, cx + 1, cy + 1, "brass")
        c.px(cx - 1, cy - 1, "brassHi")
        c.px(cx + 1, cy + 1, "brassLo")
        c.px(cx, cy, "edge")
    # 中央十字加强筋 + 钢底板 + 黄铜放油塞
    c.line(5, 5, 10, 10, "frameLo")
    c.line(10, 5, 5, 10, "frameLo")
    c.box(6, 6, 9, 9, "dark", "frameLo")
    c.px(7, 7, "brassHi")
    c.px(8, 8, "brass")
    c.px(7, 8, "brassLo")
    c.px(8, 7, "brassLo")


DESIGNS = {
    "die_attacher": {
        "desc": "真空吸嘴取晶粒贴装到引线框架",
        "front": _die_attacher_front,
        "side": _die_attacher_side,
        "top": _die_attacher_top,
        "back": _die_attacher_back,
        "bottom": _die_attacher_bottom,
    },
    "wire_bonder": {
        "desc": "劈刀牵引金线，超声键合焊球到焊盘",
        "front": _wire_bonder_front,
        "side": _wire_bonder_side,
        "top": _wire_bonder_top,
        "back": _wire_bonder_back,
        "bottom": _wire_bonder_bottom,
    },
    "package_station": {
        "desc": "合模压注环氧树脂包封芯片",
        "front": _package_station_front,
        "side": _package_station_side,
        "top": _package_station_top,
        "back": _package_station_back,
        "bottom": _package_station_bottom,
    },
}
