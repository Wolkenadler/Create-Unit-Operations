# -*- coding: utf-8 -*-
"""m08：深冷空分塔 / 合成氨塔 / 蒸汽重整炉 —— 16×16 中控台五面像素画。"""
from console_term_lib import *
import math


# ══════════════════════════════════════════════════════════════════════
# 1) cryo_air_tower —— 深冷空分塔（深冷精馏分离 O₂/N₂/Ar）
# ══════════════════════════════════════════════════════════════════════
def _cryo_air_tower_front(c):
    c.chassis("cryo_air_tower_front")
    # ── 深冷塔剖面观察窗（内区 3..7, 3..12）──
    ix0, iy0, ix1, iy1 = c.win(1, 1, 9, 14)
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    # 多层精馏塔板（筛板 + 筛孔）
    for y in (4, 6, 8):
        c.hline(ix0, ix1, y, STEEL_M)
        c.px(ix0, y, STEEL_HI)
        c.px(ix1, y, STEEL_LO)
        c.px(ix0 + 2, y, "dark")
    c.hline(ix0, ix1, 10, STEEL_LO)          # 液氧集液板
    # 底部蓝色液氧 + 液面高光
    c.rect(ix0, 11, ix1, iy1, BLUE)
    c.hline(ix0, ix1, 11, ARC)
    c.hline(ix0, ix1, iy1, "#235a8e")
    # 上升气泡
    for (bx, by) in ((4, 9), (6, 10), (4, 7), (5, 5), (6, 4), (4, 3)):
        c.px(bx, by, CYAN)
    c.px(5, 4, WHITE)
    # 塔壁白霜
    for y in (3, 5, 7, 9):
        c.px(ix0, y, WHITE)
    for y in (4, 6, 8, 10):
        c.px(ix1, y, "#cfe8f0")
    c.px(ix0 + 1, iy0, "#cfe8f0")
    # 低温温度表（指针偏左 ≈ -190℃）
    c.dial(12, 3, 2, 290, needle=CYAN, rim="brass")
    # 液氧出口读数 "O"
    c.readout(11, 7, "O", CYAN)
    # 运行指示灯
    c.leds(11, 13, [CYAN, GREEN], block=1)


def _cryo_air_tower_side(c):
    c.chassis("cryo_air_tower_side")
    # 主冷媒立管（蓝色）
    c.pipe_v(2, 1, 14, "blue")
    # 细回流冷管
    c.vline(6, 2, 13, CYAN_D)
    c.vline(7, 2, 13, CYAN)
    c.vline(8, 2, 13, "#235a8e")
    # 三处结霜环（白霜 + 冰蓝底边）
    for y in (3, 7, 11):
        c.rect(1, y, 9, y + 1, "#d8eef5")
        c.hline(1, 9, y, WHITE)
        c.hline(1, 9, y + 1, "#9fc8d8")
    # 管身散霜
    c.px(3, 5, WHITE)
    c.px(3, 9, "#cfe8f0")
    c.px(3, 13, WHITE)
    c.px(7, 5, WHITE)
    c.px(7, 9, "#cfe8f0")
    c.px(7, 13, "#cfe8f0")
    # 右侧识别色铭牌条（深冷青）+ 支架
    c.rect(11, 2, 12, 12, CYAN)
    c.vline(11, 3, 11, WHITE)
    c.vline(14, 3, 7, "frameLo")
    c.vline(14, 9, 13, "frameLo")


def _cryo_air_tower_top(c):
    c.chassis("cryo_air_tower_top")
    # 塔顶冷凝帽（俯视同心圆：黄铜外套 + 钢帽 + 液氧冷芯）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 7)
            if d <= 5.3:
                c.px(x, y, "brassLo" if d > 4.6 else ("brass" if d > 3.7 else STEEL_M))
            if d <= 3.7:
                c.px(x, y, "#22303c")
            if d <= 2.3:
                c.px(x, y, CYAN_D)
            if d <= 1.3:
                c.px(x, y, BLUE)
    c.px(7, 7, ARC)
    # 帽面白霜点
    for (fx, fy) in ((4, 4), (10, 3), (3, 10), (11, 9)):
        c.px(fx, fy, WHITE)
    # 放空短管（右下角）+ 白色放空气
    c.box(11, 10, 14, 13, "dark", "frameHi")
    c.vent(12, 11, 13, 12, horizontal=True)
    c.px(13, 9, "#9aa4ac")
    # 左下识别色条
    c.tag(2, 13, 4, 14, CYAN)


def _cryo_air_tower_back(c):
    c.chassis("cryo_air_tower_back")
    # 真空绝热夹套面板
    c.box(2, 2, 13, 13, "bodyLo", "frameLo")
    c.frame(3, 3, 12, 12, "frame")
    # 上部通风百叶
    c.vent(5, 4, 10, 6, horizontal=True)
    # 夹套中缝 + 角螺栓
    c.hline(4, 11, 8, "frameHi")
    c.px(4, 8, STEEL_HI)
    c.px(11, 8, STEEL_HI)
    # 真空绝热层（白霜虚线）
    c.px(4, 10, WHITE)
    c.px(5, 10, CYAN_D)
    c.px(6, 10, WHITE)
    c.px(7, 10, CYAN_D)
    # 真空抽口阀（黄铜）
    c.knob(9, 9, 90)
    # 夹套四角固定螺栓
    c.px(4, 4, STEEL_HI)
    c.px(11, 4, STEEL_HI)
    c.px(11, 11, STEEL_HI)


def _cryo_air_tower_bottom(c):
    c.chassis("cryo_air_tower_bottom")
    # 冷箱钢底座
    c.box(2, 2, 13, 10, "#4a545e", "edge")
    # 加强筋
    c.hline(3, 12, 9, STEEL_LO)
    # 排水口（圆形栅格）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 5)
            if d <= 2.8:
                c.px(x, y, STEEL_HI if d > 2.0 else "#0c1014")
    c.px(7, 4, "#2a3036")
    c.px(6, 5, "#2a3036")
    c.px(8, 5, "#2a3036")
    # 排水滴
    c.px(7, 8, CYAN)
    c.px(8, 9, "#7fd8e8")
    # 底座支脚 + 地脚螺栓
    c.box(2, 11, 4, 13, "#3a434c", "edge")
    c.box(11, 11, 13, 13, "#3a434c", "edge")
    c.px(3, 12, STEEL_HI)
    c.px(12, 12, STEEL_HI)
    # 底座角霜
    c.px(3, 3, WHITE)
    c.px(12, 3, "#cfe8f0")


# ══════════════════════════════════════════════════════════════════════
# 2) ammonia_synthesis_tower —— 合成氨塔（高压合成 NH₃）
# ══════════════════════════════════════════════════════════════════════
def _ammonia_synthesis_tower_front(c):
    c.chassis("ammonia_synthesis_tower_front")
    # ── 合成塔剖面观察窗（内区 3..7, 3..12）──
    ix0, iy0, ix1, iy1 = c.win(1, 1, 9, 14)
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    # 顶部进气分布器
    c.hline(ix0, ix1, 3, STEEL_LO)
    c.px(ix0 + 2, 3, STEEL_HI)
    # 触媒层格栅（支撑格板 + 筛孔）
    for y in (4, 7, 10):
        c.hline(ix0, ix1, y, STEEL_M)
        c.px(ix0, y, STEEL_HI)
        c.px(ix1, y, STEEL_LO)
        c.px(ix0 + 1, y, "dark")
    # 两段触媒层（颗粒斑点）
    for (ya, yb) in ((5, 6), (8, 9)):
        c.rect(ix0, ya, ix1, yb, "#7a5a22")
        c.px(ix0, ya, GOLD)
        c.px(ix1, yb, AMBER_D)
        c.px(ix0 + 1, yb, GOLD)
        c.px(ix1, ya, AMBER_D)
    # 中心集气管（内件，虚线钢）
    for y in range(3, 11):
        c.px(ix0 + 2, y, STEEL_HI if y % 2 == 0 else STEEL_M)
    # 底部绿色氨液
    c.rect(ix0, 11, ix1, iy1, GREEN_D)
    c.hline(ix0, ix1, 11, GREEN)
    c.px(ix0 + 1, 11, "#9af0b0")
    c.hline(ix0, ix1, iy1, "#145a2c")
    # 绿色氨液滴
    c.px(6, 7, GREEN)
    c.px(4, 10, GREEN)
    c.px(6, 10, GREEN)
    # 高压表（指针偏右）
    c.dial(12, 3, 2, 105, needle=RED, rim="brass")
    # 换热盘管（铜色蛇形）
    for y in (6, 8, 10):
        c.hline(10, 14, y, COPPER_HI)
        c.hline(10, 14, y + 1, COPPER)
    c.vline(14, 7, 8, COPPER_LO)
    c.vline(10, 9, 10, COPPER_LO)
    # 指示灯
    c.leds(11, 13, [GREEN, AMBER], block=1)


def _ammonia_synthesis_tower_top(c):
    c.chassis("ammonia_synthesis_tower_top")
    # 塔帽法兰盘（钢法兰 + 密封面 + 中心出气口）
    cx, cy = 7, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 5.4:
                c.px(x, y, STEEL_M)
            if d <= 4.5:
                c.px(x, y, "#2a343c")
            if d <= 1.6:
                c.px(x, y, "brass")
            if d <= 0.8:
                c.px(x, y, "dark")
    # 法兰螺栓（8 颗）
    for (dx, dy) in ((0, -4), (3, -3), (4, 0), (3, 3),
                     (0, 4), (-3, 3), (-4, 0), (-3, -3)):
        c.px(cx + dx, cy + dy, WHITE)
    # 放空阀手轮（右上角黄铜轮）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 12, y - 3)
            if d <= 2.3:
                c.px(x, y, "brass" if d > 1.4 else "dark")
    c.hline(10, 14, 3, "brassHi")
    c.vline(12, 1, 5, "brassHi")
    c.px(12, 3, "brassLo")
    # 左下识别色条
    c.tag(2, 13, 5, 14, GREEN)


def _ammonia_synthesis_tower_side(c):
    c.chassis("ammonia_synthesis_tower_side")
    # 换热盘管管道（铜色蛇形三程）
    for y0 in (1, 5, 9):
        c.pipe_h(y0, 2, 11, "copper")
    c.pipe_v(9, 2, 6, "copper")      # 右侧回弯
    c.pipe_v(2, 6, 10, "copper")     # 左侧回弯
    # 盘管管卡
    c.px(6, 1, STEEL_HI)
    c.px(6, 2, STEEL_LO)
    c.px(6, 9, STEEL_HI)
    c.px(6, 10, STEEL_LO)
    # 底部液氨产品管（绿色）
    c.hline(2, 12, 13, GREEN)
    c.hline(2, 12, 14, "#1e7a3e")
    c.px(4, 13, "#9af0b0")
    c.px(8, 13, "#9af0b0")
    # 出口截止阀（黄铜旋钮）
    c.knob(12, 9, 180)


def _ammonia_synthesis_tower_back(c):
    c.chassis("ammonia_synthesis_tower_back")
    # 放空口（圆形排放口 + 钢法兰）
    cx, cy = 7, 4
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 3.3:
                c.px(x, y, STEEL_M)
            if d <= 2.3:
                c.px(x, y, "#0c1014")
    # 法兰螺栓
    for (dx, dy) in ((0, -3), (3, 0), (0, 3), (-3, 0)):
        c.px(cx + dx, cy + dy, WHITE)
    # 排放口内格栅
    c.hline(cx - 1, cx + 1, cy - 1, "#3a3f44")
    c.hline(cx - 1, cx + 1, cy + 1, "#3a3f44")
    # 两侧红色放空警示灯
    c.px(2, 3, RED)
    c.px(2, 4, RED_D)
    c.px(13, 3, RED)
    c.px(13, 4, RED_D)
    # 黄铜铭牌 "NH3"
    c.box(1, 8, 14, 14, "brass", "brassLo")
    c.px(2, 9, "brassHi")
    c.px(2, 13, "brassHi")
    c.readout(3, 9, "NH3", "brassLo")


def _ammonia_synthesis_tower_bottom(c):
    c.chassis("ammonia_synthesis_tower_bottom")
    # 重型裙座底板
    c.box(2, 2, 13, 13, "#4a545e", "edge")
    # 裙座内孔（同心钢圈）
    cx, cy = 7, 7
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 3.5:
                c.px(x, y, "#0c1014")
            elif d <= 4.3:
                c.px(x, y, STEEL_M)
            elif d <= 4.7:
                c.px(x, y, STEEL_HI)
    # 地脚螺栓（四角 2×2 钢螺母）
    for (bx, by) in ((3, 3), (11, 3), (3, 11), (11, 11)):
        c.rect(bx, by, bx + 1, by + 1, STEEL_HI)
        c.px(bx, by, WHITE)
        c.px(bx + 1, by + 1, STEEL_LO)


# ══════════════════════════════════════════════════════════════════════
# 3) steam_reformer —— 蒸汽重整炉（CH₄ + H₂O → CO + H₂）
# ══════════════════════════════════════════════════════════════════════
def _steam_reformer_front(c):
    c.chassis("steam_reformer_front")
    # ── 重整炉管观察窗（内区 3..7, 3..12）──
    ix0, iy0, ix1, iy1 = c.win(1, 1, 9, 14)
    c.rect(ix0, iy0, ix1, iy1, "#1a0f0a")     # 炉膛热底
    # 上下集管
    c.hline(ix0, ix1, 3, STEEL_M)
    c.hline(ix0, ix1, 12, STEEL_LO)
    # 一排竖炉管（x = 3, 5, 7）
    c.vline(3, 4, 11, STEEL_HI)
    c.vline(5, 4, 11, STEEL_M)
    c.vline(7, 4, 11, STEEL_LO)
    # 管间橙黄火焰（两列，自下而上渐变）
    flame4 = (AMBER_D, ORANGE, ORANGE, GOLD, "#f5d060", GOLD, ORANGE, GOLD)
    flame6 = (ORANGE_D, ORANGE, ORANGE_D, ORANGE, GOLD, ORANGE, GOLD, "#f5d060")
    for i, y in enumerate(range(4, 12)):
        c.px(4, y, flame4[i])
        c.px(6, y, flame6[i])
    # 蒸汽浮子流量计（竖管 + 黄铜浮子 + 蒸汽柱）
    c.frame(10, 2, 13, 9, "frameLo")
    c.vline(10, 2, 9, "frameHi")
    c.rect(11, 3, 12, 8, "#0c1014")
    c.rect(11, 6, 12, 8, CYAN_D)
    c.px(11, 6, CYAN)
    c.px(12, 8, "#9fe8f0")
    c.hline(11, 12, 5, "brass")
    c.px(11, 5, "brassHi")
    # 刻度线
    for ty in (3, 5, 7):
        c.px(14, ty, WHITE)
    # 炉温表（指针偏右）
    c.dial(12, 12, 2, 150, needle=RED, rim="brass")


def _steam_reformer_top(c):
    c.chassis("steam_reformer_top")
    # 方形烟道外法兰
    c.box(2, 2, 13, 13, "#4a545e", "edge")
    c.frame(3, 3, 12, 12, "frameLo")
    # 烟道口（内衬 + 余烬灰）
    c.box(5, 5, 10, 10, "#0c1014", "edge")
    c.px(6, 9, ORANGE_D)
    c.px(9, 6, ORANGE_D)
    c.px(6, 6, "#2a2f34")
    c.px(9, 9, "#2a2f34")
    c.px(7, 8, "#3a3f44")
    c.px(8, 7, "#3a3f44")
    # 法兰螺栓
    c.px(4, 4, STEEL_HI)
    c.px(11, 4, STEEL_HI)
    c.px(4, 11, STEEL_HI)
    # 烟道闸板手柄（黄铜）
    c.line(10, 10, 13, 13, "brassHi")
    c.px(13, 13, "brassLo")


def _steam_reformer_side(c):
    c.chassis("steam_reformer_side")
    # 识别色条（橙）
    c.tag(2, 2, 5, 3, ORANGE)
    # 主蒸汽管（蓝色水平）+ 法兰
    c.pipe_h(5, 1, 14, "blue")
    c.rect(4, 4, 5, 8, "frame")
    c.rect(10, 4, 11, 8, "frame")
    c.px(4, 4, "frameHi")
    c.px(10, 4, "frameHi")
    c.px(5, 6, "rivet")
    c.px(11, 6, "rivet")
    # 燃烧燃料气管（铜色）
    c.pipe_h(11, 2, 13, "copper")
    # 燃烧阀（黄铜旋钮）
    c.knob(6, 10, 45)
    # 燃烧器小火苗
    c.px(12, 10, ORANGE)
    c.px(13, 10, GOLD)


def _steam_reformer_back(c):
    c.chassis("steam_reformer_back")
    # 烟气管道（L 形钢烟管）
    c.pipe_v(3, 1, 7, "steel")
    c.pipe_h(6, 4, 12, "steel")
    # 烟管热变色斑
    c.px(4, 2, ORANGE_D)
    c.px(5, 4, "#7a4a2a")
    c.px(7, 7, ORANGE_D)
    c.px(9, 8, "#7a4a2a")
    # 上部通风百叶
    c.frame(9, 1, 13, 4, "frameLo")
    c.vent(10, 2, 12, 3, horizontal=True)
    # 清灰门（右下）
    c.box(9, 10, 13, 13, "dark", "edge")
    c.px(12, 11, "brass")
    c.px(12, 12, "brassLo")
    # 下部识别色条（橙）
    c.tag(2, 12, 5, 13, ORANGE)


def _steam_reformer_bottom(c):
    c.chassis("steam_reformer_bottom")
    # 耐火砖基座
    c.rect(2, 2, 13, 13, "#9a5230")
    # 水平灰缝
    for y in (4, 7, 10, 13):
        c.hline(2, 13, y, "#3a2a22")
    # 错缝竖灰缝 + 砖面高光
    for band in range(4):
        y0 = 2 + band * 3
        xs = (5, 9) if band % 2 == 0 else (3, 7, 11)
        for x in xs:
            c.vline(x, y0, y0 + 1, "#3a2a22")
        for x in range(2, 14):
            if c.get(x, y0) == "#9a5230":
                c.px(x, y0, "#b86a40")
    # 四角钢压条
    for (bx, by) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.px(bx, by, STEEL_M)


DESIGNS = {
    "cryo_air_tower": {
        "desc": "深冷空分塔：深冷精馏分离 O₂/N₂/Ar",
        "front": _cryo_air_tower_front,
        "side": _cryo_air_tower_side,
        "top": _cryo_air_tower_top,
        "back": _cryo_air_tower_back,
        "bottom": _cryo_air_tower_bottom,
    },
    "ammonia_synthesis_tower": {
        "desc": "合成氨塔：高压触媒合成 NH₃",
        "front": _ammonia_synthesis_tower_front,
        "side": _ammonia_synthesis_tower_side,
        "top": _ammonia_synthesis_tower_top,
        "back": _ammonia_synthesis_tower_back,
        "bottom": _ammonia_synthesis_tower_bottom,
    },
    "steam_reformer": {
        "desc": "蒸汽重整炉：甲烷水蒸气重整制合成气",
        "front": _steam_reformer_front,
        "side": _steam_reformer_side,
        "top": _steam_reformer_top,
        "back": _steam_reformer_back,
        "bottom": _steam_reformer_bottom,
    },
}
