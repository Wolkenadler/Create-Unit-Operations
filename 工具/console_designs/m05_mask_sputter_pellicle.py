# -*- coding: utf-8 -*-
"""工艺后道三台终端贴图（逐像素 5 面）：
  mask_writer      电子束直写光刻掩模
  sputter_station  溅射镀膜站
  pellicle_station 贴膜站
公共画布/色板来自 console_term_lib。
"""
from console_term_lib import *


# ── 小工具 ──────────────────────────────────────────────────────────────
def _rubber(c, x0, y0, x1, y1):
    c.box(x0, y0, x1, y1, "#25292e", "edge")


# ════════════════════════════════════════════════════════════════════════
# 1. mask_writer —— 电子束直写掩模站
# ════════════════════════════════════════════════════════════════════════
def _mask_writer_front(c):
    c.chassis("mask_writer_front")
    # 电子束柱观察窗（内区 x3..7, y3..8）
    c.win(1, 1, 9, 10)
    # 枪尖
    c.px(4, 3, "brassLo")
    c.px(5, 3, "brassHi")
    c.px(6, 3, "brassLo")
    # 竖直青白束流
    c.px(5, 4, WHITE)
    c.px(4, 4, ARC)
    c.px(6, 4, ARC)
    c.px(4, 5, "#1e6f7c")
    c.px(5, 5, WHITE)
    c.px(6, 5, "#1e6f7c")
    c.px(5, 6, ARC)
    c.px(4, 6, CYAN_D)
    c.px(6, 6, CYAN_D)
    # 掩模方格（棋盘格图形）
    for x in range(3, 8):
        c.px(x, 7, GOLD if (x - 3) % 2 == 0 else "screenHi")
        c.px(x, 8, GOLD if (x - 3) % 2 == 1 else "screenHi")
    # 束流表（右上）
    c.dial(12, 4, 2, 35, needle=AMBER)
    # 高压警示条
    c.hazard(10, 7, 14, 8)
    # 高压警示牌（黄框黑底+闪电）
    c.box(10, 10, 14, 13, "dark", GOLD)
    for (x, y) in ((12, 11), (11, 12), (12, 12)):
        c.px(x, y, GOLD)
    # 底部：束流调节旋钮 + 状态灯 + 黄铜铭牌
    c.knob(1, 12, 30)
    c.leds(5, 13, [GREEN, AMBER, RED], block=1)
    c.rect(11, 12, 14, 13, "brass")
    c.hline(11, 14, 12, "brassHi")
    c.hline(11, 14, 13, "brassLo")
    c.px(12, 12, "brassLo")


def _mask_writer_top(c):
    c.chassis("mask_writer_top")
    # 高压穹顶（左上受光的金属球冠 + 黄铜压圈）
    for y in range(1, 15):
        for x in range(1, 15):
            dx, dy = x - 8, y - 8
            d = math.hypot(dx, dy)
            if d <= 4.5:
                if d > 3.9:
                    c.px(x, y, "brass" if (dx + dy) < 0 else "brassLo")
                else:
                    val = d / 4.5 + (dx + dy) * 0.055
                    if val < 0.32:
                        c.px(x, y, WHITE)
                    elif val < 0.56:
                        c.px(x, y, STEEL_HI)
                    elif val < 0.80:
                        c.px(x, y, STEEL_M)
                    else:
                        c.px(x, y, STEEL_LO)
    # 竖直电子枪柱穿过穹顶
    for y in range(1, 15):
        c.px(7, y, STEEL_HI)
        c.px(8, y, STEEL_M)
    # 枪柱陶瓷绝缘环
    for y in (4, 9):
        c.px(7, y, "dark")
        c.px(8, y, "dark")
    # 黄铜箍
    for y in (2, 7, 12):
        c.rect(6, y, 9, y, "brass")
        c.px(6, y, "brassHi")
        c.px(9, y, "brassLo")
    # 四角固定螺栓
    for (bx, by) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.px(bx, by, STEEL_HI)
        c.px(bx + 1, by, STEEL_LO)
        c.px(bx, by + 1, STEEL_LO)


def _mask_writer_side(c):
    c.chassis("mask_writer_side")
    # 粗高压电缆横贯侧面（4px 粗红护套）
    cable = ("#e06a50", "#c04a32", "#c04a32", "#7a2a1c")
    for i, col in enumerate(cable):
        c.hline(0, 15, 7 + i, col)
    # 波纹护套
    for x in (2, 5, 8, 11, 14):
        c.vline(x, 7, 10, "#8a2e20")
    # 两个钢制电缆卡箍
    for cx in (2, 10):
        c.frame(cx, 6, cx + 3, 11, "edge")
        c.rect(cx + 1, 7, cx + 2, 10, STEEL_M)
        c.px(cx + 1, 7, STEEL_HI)
        c.px(cx + 2, 10, STEEL_LO)
        c.px(cx + 1, 6, STEEL_HI)
        c.px(cx + 2, 6, STEEL_M)
        c.px(cx + 1, 11, STEEL_M)
        c.px(cx + 2, 11, STEEL_LO)
    # 上部高压标牌与危险条
    c.readout(8, 1, "HV", AMBER)
    c.hazard(2, 2, 5, 3)
    # 下部危险条
    c.hazard(2, 12, 13, 13)


def _mask_writer_back(c):
    c.chassis("mask_writer_back")
    # 高压联锁隔离开关（左）：面板 + 红色刀闸手柄
    c.box(1, 2, 7, 11, "frameLo", "edge")
    c.rect(2, 3, 6, 10, "dark")
    c.px(2, 4, "brassHi")
    c.px(6, 4, "brassHi")
    c.line(5, 8, 2, 4, RED)
    c.line(6, 9, 3, 5, "#e06a50")
    c.rect(4, 8, 6, 9, RED_D)
    c.px(5, 9, RED)
    # 联锁指示灯（红=锁定）
    c.rect(2, 9, 3, 10, "dark")
    c.px(2, 9, RED)
    # 右侧通风栅
    c.box(8, 2, 14, 8, "dark", "frameLo")
    c.vent(9, 3, 13, 7, horizontal=True)
    # 联锁钥匙插座（黄铜）
    c.box(10, 10, 12, 12, "brass", "brassLo")
    c.px(11, 11, "dark")
    c.px(10, 10, "brassHi")
    # 就绪灯
    c.rect(13, 11, 14, 12, "dark")
    c.px(13, 11, GREEN)
    # 底部危险条
    c.hazard(1, 13, 6, 13)


def _mask_writer_bottom(c):
    c.chassis("mask_writer_bottom")
    # 上下陶瓷底座警示条
    c.hazard(2, 1, 13, 2)
    c.hazard(2, 13, 13, 14)
    # 陶瓷绝缘底座（伞裙同心环）
    ceramic = "#e0dbcc"
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 8, y - 8)
            if d <= 4.3:
                if d > 3.6:
                    c.px(x, y, STEEL_M)
                elif d > 2.9:
                    c.px(x, y, ceramic)
                elif d > 2.4:
                    c.px(x, y, STEEL_HI)
                elif d > 1.7:
                    c.px(x, y, ceramic)
                elif d > 1.2:
                    c.px(x, y, STEEL_HI)
                else:
                    c.px(x, y, "#c9c3b2")
    # 陶瓷高光与中心黄铜螺栓
    c.px(6, 6, WHITE)
    c.px(6, 7, WHITE)
    c.px(8, 8, "brass")
    c.px(8, 9, "brassLo")
    c.px(7, 8, "brassHi")


# ════════════════════════════════════════════════════════════════════════
# 2. sputter_station —— 溅射镀膜站
# ════════════════════════════════════════════════════════════════════════
def _sputter_front(c):
    c.chassis("sputter_station_front")
    # 圆形靶材窗（内区 x3..7, y3..9）
    c.win(1, 1, 9, 11)
    # 圆靶 + 紫/青辉光环
    for y in range(3, 10):
        for x in range(3, 8):
            d = math.hypot(x - 5.0, y - 6.0)
            if d <= 2.05:
                c.px(x, y, COPPER)
            elif d <= 3.15:
                if (x + y) % 3 == 0:
                    c.px(x, y, CYAN)
                else:
                    c.px(x, y, PLASMA if (x + y) % 2 == 0 else VIOLET)
    # 靶面金属反光
    c.px(4, 5, COPPER_HI)
    c.px(5, 5, COPPER_HI)
    c.px(5, 6, COPPER_HI)
    c.px(6, 7, COPPER_LO)
    c.px(6, 8, COPPER_LO)
    # 氩离子点（轰击靶面的亮蓝点）
    for (ix, iy) in ((7, 4), (3, 5), (7, 8), (4, 8), (5, 9)):
        c.px(ix, iy, ARC)
    # 两只小真空表（右上 / 右中）
    c.dial(12, 3, 2, 25, needle=CYAN)
    c.dial(12, 8, 2, -40, needle=AMBER)
    # 底部氩气条 + 状态灯
    c.bar(1, 12, 9, 14, 0.72, CYAN)
    c.leds(11, 13, [GREEN, CYAN], block=1)


def _sputter_top(c):
    c.chassis("sputter_station_top")
    # 三靶转塔：黄铜转盘
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 8, y - 8)
            if d <= 4.9:
                if d > 4.2:
                    c.px(x, y, "brass" if (x + y) % 4 < 2 else "brassLo")
                elif d > 3.7:
                    c.px(x, y, "brassLo")
                else:
                    c.px(x, y, "frameLo" if (x + y) % 3 else "frame")
    # 三块不同材质的圆形靶
    targets = ((8, 5, COPPER, COPPER_HI, COPPER_LO),
               (4, 10, STEEL_HI, WHITE, STEEL_LO),
               (11, 10, GOLD, "#f0d878", "#8a6a22"))
    for (cx, cy, mid, hi, lo) in targets:
        for y in range(1, 15):
            for x in range(1, 15):
                d = math.hypot(x - cx, y - cy)
                if d <= 1.75:
                    c.px(x, y, mid)
        c.px(cx - 1, cy - 1, hi)
        c.px(cx, cy - 1, hi)
        c.px(cx + 1, cy + 1, lo)
    # 中心转轴
    c.rect(7, 7, 9, 9, "brass")
    c.px(7, 7, "brassHi")
    c.px(9, 9, "brassLo")
    c.px(8, 8, "dark")
    # 顶部换靶锁销
    c.rect(7, 1, 8, 2, STEEL_M)
    c.px(7, 1, STEEL_HI)


def _sputter_side(c):
    c.chassis("sputter_station_side")
    # 氩气瓶（左）：蓝色瓶身 + 白标带 + 黄铜瓶阀
    c.rect(1, 1, 3, 1, "brass")
    c.px(2, 1, "brassHi")
    c.rect(2, 2, 4, 2, "#4a8fd9")
    c.px(2, 2, "#6aace8")
    c.rect(2, 3, 5, 12, "#4a8fd9")
    c.vline(2, 3, 12, "#6aace8")
    c.vline(5, 3, 12, "#235a8e")
    c.rect(2, 7, 5, 8, WHITE)
    c.px(4, 7, "#235a8e")
    c.px(3, 8, "#235a8e")
    c.rect(2, 12, 5, 12, "#235a8e")
    c.rect(2, 13, 5, 13, "dark")
    # 输气钢制管道（右上）
    c.pipe_h(3, 6, 14, "steel")
    # 管道阀门旋钮
    c.knob(6, 1, 180)
    # 管道上的小真空表
    c.dial(10, 4, 1.5, 15, needle=CYAN)
    # 真空泵（右下）：泵体 + 进气口 + 散热栅
    c.rect(11, 6, 12, 7, STEEL_M)
    c.px(11, 6, STEEL_HI)
    c.px(12, 7, STEEL_LO)
    c.box(9, 8, 14, 13, "frameLo", "edge")
    c.rect(10, 9, 13, 12, "dark")
    c.vent(10, 9, 13, 12, horizontal=True)
    c.px(13, 13, STEEL_HI)


def _sputter_back(c):
    c.chassis("sputter_station_back")
    # 主真空管道（上部横贯）
    c.pipe_h(2, 0, 15, "steel")
    # 法兰
    for fx in (3, 10):
        c.rect(fx, 1, fx + 1, 5, STEEL_M)
        c.hline(fx, fx + 1, 1, STEEL_HI)
        c.hline(fx, fx + 1, 5, STEEL_LO)
        c.px(fx, 2, STEEL_HI)
    # 竖直抽气支管
    c.pipe_v(7, 5, 15, "steel")
    # 支管法兰
    c.rect(6, 8, 9, 8, STEEL_LO)
    c.rect(6, 9, 9, 9, STEEL_M)
    c.px(6, 9, STEEL_HI)
    # 左侧通风栅
    c.box(1, 7, 5, 13, "dark", "frameLo")
    c.vent(2, 8, 4, 12, horizontal=True)
    # 右侧真空度表
    c.dial(12, 10, 2, -25, needle=CYAN)
    # 底部危险条
    c.hazard(1, 14, 5, 14)
    c.hazard(11, 14, 14, 14)


def _sputter_bottom(c):
    c.chassis("sputter_station_bottom")
    # 四角减震橡胶垫 + 中心泵体螺栓
    for (x0, y0) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        _rubber(c, x0, y0, x0 + 3, y0 + 3)
        c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, STEEL_M)
        c.px(x0 + 1, y0 + 1, STEEL_HI)
        c.px(x0 + 2, y0 + 2, STEEL_LO)
    # 中央泵体圆盘 + 地脚螺栓
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 8, y - 8)
            if d <= 2.6:
                if d > 2.0:
                    c.px(x, y, STEEL_LO)
                else:
                    c.px(x, y, STEEL_M)
    c.px(7, 7, STEEL_HI)
    c.px(8, 8, "brass")
    c.px(9, 8, "brassLo")
    c.px(8, 9, "brassLo")


# ════════════════════════════════════════════════════════════════════════
# 3. pellicle_station —— 贴膜站
# ════════════════════════════════════════════════════════════════════════
def _pellicle_front(c):
    c.chassis("pellicle_station_front")
    # 双滚轮贴膜窗（内区 x3..7, y3..9）
    c.win(1, 1, 9, 11)
    # 进膜
    c.hline(4, 6, 3, CYAN_D)
    # 上滚轮
    c.hline(3, 7, 4, STEEL_HI)
    c.hline(3, 7, 5, STEEL_M)
    c.px(3, 4, "brass")
    c.px(7, 4, "brassHi")
    c.px(3, 5, "brassLo")
    c.px(7, 5, "brassLo")
    # 透明膜带 + 青色反光（上下一对滚轮之间）
    film = (CYAN_D, CYAN, WHITE, CYAN, CYAN_D)
    for i, col in enumerate(film):
        c.px(3 + i, 6, col)
    # 下滚轮
    c.hline(3, 7, 7, STEEL_M)
    c.hline(3, 7, 8, STEEL_LO)
    c.px(3, 7, "brass")
    c.px(7, 7, "brassHi")
    c.px(3, 8, "brassLo")
    c.px(7, 8, "brassLo")
    # 出膜
    c.hline(4, 6, 9, CYAN_D)
    # 张力表（右上）
    c.dial(12, 3, 2, 20, needle=GREEN)
    # 右侧张力微调旋钮
    c.knob(11, 7, 45)
    # 底部膜带条 + 状态灯
    c.bar(1, 12, 9, 14, 0.65, CYAN)
    c.leds(11, 13, [GREEN, AMBER], block=1)


def _pellicle_top(c):
    c.chassis("pellicle_station_top")
    # 两卷膜之间展开的膜带
    c.rect(4, 7, 11, 9, CYAN_D)
    c.hline(5, 10, 8, CYAN)
    # 双膜卷（同心绕层 + 黄铜轴芯）
    for (cx, cy, r) in ((4, 8, 3.4), (11, 8, 3.1)):
        for y in range(1, 15):
            for x in range(1, 15):
                d = math.hypot(x - cx, y - cy)
                if d <= r:
                    t = d / r
                    if t > 0.76:
                        c.px(x, y, CYAN_D)
                    elif t > 0.53:
                        c.px(x, y, CYAN)
                    elif t > 0.30:
                        c.px(x, y, CYAN_D)
                    elif t > 0.15:
                        c.px(x, y, "brass")
                    else:
                        c.px(x, y, "dark")
        # 膜面高光
        c.px(cx - 2, cy - 2, WHITE)


def _pellicle_side(c):
    c.chassis("pellicle_station_side")
    # 大膜卷（侧面大圆卷，多层绕膜）
    cx, cy, r = 5, 8, 4.4
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                t = d / r
                if t > 0.85:
                    c.px(x, y, CYAN_D)
                elif t > 0.70:
                    c.px(x, y, CYAN)
                elif t > 0.55:
                    c.px(x, y, CYAN_D)
                elif t > 0.40:
                    c.px(x, y, CYAN)
                elif t > 0.30:
                    c.px(x, y, CYAN_D)
                elif t > 0.18:
                    c.px(x, y, "brass")
                else:
                    c.px(x, y, "dark")
    c.px(3, 5, WHITE)
    c.px(4, 5, WHITE)
    # 膜从卷面引出到导向辊
    c.line(7, 5, 12, 3, CYAN_D)
    c.px(9, 4, CYAN)
    # 导向臂（钢制斜臂）
    c.line(9, 9, 12, 5, STEEL_M)
    c.line(10, 9, 13, 5, STEEL_LO)
    c.px(9, 9, STEEL_HI)
    # 导向小辊
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 13, y - 3)
            if d <= 1.5:
                if d > 0.8:
                    c.px(x, y, "brass")
                else:
                    c.px(x, y, "dark")
    c.px(12, 2, "brassHi")
    # 右下张力调节旋钮 + 状态灯
    c.knob(11, 9, 30)
    c.leds(12, 13, [GREEN], block=1)


def _pellicle_back(c):
    c.chassis("pellicle_station_back")
    # 上部通风栅
    c.box(2, 2, 13, 5, "dark", "frameLo")
    c.vent(3, 3, 12, 4, horizontal=True)
    # 接膜舱口（下方舱门 + 黄铜把手 + 膜带）
    c.box(4, 7, 11, 13, "frameLo", "edge")
    c.rect(5, 8, 10, 12, "screenHi")
    c.rect(6, 9, 9, 9, "brass")
    c.px(6, 9, "brassHi")
    c.px(9, 9, "brassLo")
    c.hline(6, 9, 11, CYAN_D)
    c.hline(7, 8, 12, CYAN_D)
    # 左侧铰链
    c.px(3, 8, STEEL_HI)
    c.px(3, 9, STEEL_M)
    c.px(3, 11, STEEL_M)
    c.px(3, 12, STEEL_LO)
    # 右侧舱门锁扣
    c.rect(12, 9, 13, 10, "brass")
    c.px(12, 9, "brassHi")
    c.px(13, 10, "brassLo")


def _pellicle_bottom(c):
    c.chassis("pellicle_station_bottom")
    # 十字铜接地排
    c.hline(1, 14, 7, COPPER)
    c.hline(1, 14, 8, COPPER_LO)
    c.vline(7, 1, 14, COPPER)
    c.vline(8, 1, 14, COPPER_LO)
    # 中央接地排接线盒
    c.box(6, 6, 9, 9, STEEL_M, "edge")
    c.px(7, 7, "brass")
    c.px(8, 8, "brassLo")
    c.px(8, 7, STEEL_HI)
    # 四角防静电脚垫（铜触点）
    for (x0, y0) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.box(x0, y0, x0 + 2, y0 + 2, "#2c3138", "edge")
        c.px(x0 + 1, y0 + 1, COPPER_HI)
    # 脚垫到接地排的铜汇流线
    c.line(4, 4, 6, 6, COPPER)
    c.line(11, 4, 9, 6, COPPER)
    c.line(4, 11, 6, 9, COPPER)
    c.line(11, 11, 9, 9, COPPER)


DESIGNS = {
    "mask_writer": {
        "desc": "聚焦电子束直写光刻掩模版",
        "front": _mask_writer_front,
        "side": _mask_writer_side,
        "top": _mask_writer_top,
        "back": _mask_writer_back,
        "bottom": _mask_writer_bottom,
    },
    "sputter_station": {
        "desc": "氩离子轰击靶材溅射沉积薄膜",
        "front": _sputter_front,
        "side": _sputter_side,
        "top": _sputter_top,
        "back": _sputter_back,
        "bottom": _sputter_bottom,
    },
    "pellicle_station": {
        "desc": "把透明防尘膜张紧贴到掩模版表面",
        "front": _pellicle_front,
        "side": _pellicle_side,
        "top": _pellicle_top,
        "back": _pellicle_back,
        "bottom": _pellicle_bottom,
    },
}
