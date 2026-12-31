# -*- coding: utf-8 -*-
"""m09 臭氧发生器 / 气相沉积炉 / 气体混配器 —— 中控台 16×16 逐像素设计。

三台机器各 5 个面，全部独立作画：
  ozone_generator  高压放电制 O3
  cvd_furnace      前驱体气相沉积
  gas_mixer        三气按比例混配
"""
import math

from console_term_lib import *


# ══════════════════════════════════════════════════════════════════
# 1) ozone_generator —— 臭氧发生器
# ══════════════════════════════════════════════════════════════════

def _ozone_generator_front(c):
    c.chassis("ozone_generator_front")
    # ── 放电室观察窗 ──
    ix0, iy0, ix1, iy1 = c.win(1, 2, 9, 11)
    c.rect(ix0, iy0, ix1, iy1, "#141026")        # 紫黑放电腔底
    # 两侧电极棒
    c.vline(ix0, iy0, iy1, STEEL_M)
    c.vline(ix1, iy0, iy1, STEEL_M)
    c.px(ix0, iy0, STEEL_HI)
    c.px(ix1, iy0, STEEL_HI)
    c.px(ix0, iy1, STEEL_LO)
    c.px(ix1, iy1, STEEL_LO)
    # 电极间紫蓝电晕辉光（中间亮、两侧暗）
    mid = (ix0 + ix1) // 2
    for y in range(iy0, iy1 + 1):
        c.px(mid - 1, y, VIOLET)
        c.px(mid, y, ARC)
        c.px(mid + 1, y, VIOLET)
    # 放电丝 / 火花
    c.px(mid - 1, iy0 + 1, PLASMA)
    c.px(mid + 1, iy0 + 3, PLASMA)
    c.px(mid, iy0 + 4, WHITE)
    c.px(mid - 1, iy0 + 5, PLASMA)
    # 气泡
    c.px(ix0 + 1, iy1 - 1, CYAN)
    c.px(ix1 - 1, iy0 + 1, CYAN)
    c.px(ix0 + 1, iy0 + 2, "#b8e8ec")

    # ── 高压表 ──
    c.dial(12, 5, 2, 70)
    # ── 氧气流量计 ──
    c.vlevel(11, 8, 13, 11, 0.6, CYAN, hi="#d8ecf4")
    # ── 铭牌 + 状态灯 ──
    c.tag(1, 12, 7, 13, ORANGE)
    c.leds(9, 13, [GREEN, AMBER, RED], block=1)


def _ozone_generator_side(c):
    c.chassis("ozone_generator_side")
    # ── 冷却散热片 ──
    c.frame(2, 2, 7, 8, "frameLo")
    c.vent(3, 3, 6, 7, horizontal=True, dark_c="dark", hi_c=STEEL_LO)
    # ── 冷却温度表 ──
    c.dial(11, 4, 2, 105)
    # ── 氧气进管（铜管 + 法兰） ──
    c.pipe_h(10, 0, 15, "copper")
    c.rect(5, 9, 6, 13, "brass")
    c.vline(5, 9, 13, "brassHi")
    c.vline(6, 9, 13, "brassLo")
    # 气流方向箭头
    c.px(11, 10, WHITE)
    c.px(12, 11, WHITE)
    c.px(11, 12, WHITE)
    # 氧气铭牌
    c.tag(1, 13, 3, 14, CYAN)


def _ozone_generator_top(c):
    c.chassis("ozone_generator_top")
    POR_HI, POR, POR_LO = "#ece8dc", "#d2ccbe", "#9c9484"
    # ── 高压接线端子 ──
    c.rect(7, 1, 8, 1, "brass")
    c.px(7, 1, "brassHi")
    c.px(8, 1, "brassLo")
    # ── 陶瓷伞裙（宽裙边 / 窄芯交替） ──
    for y in (3, 5, 7, 9):
        c.rect(4, y, 11, y, POR)
        c.hline(4, 11, y, POR_HI)
        c.px(11, y, POR_LO)
    for y in (2, 4, 6, 8, 10):
        c.rect(6, y, 9, y, POR_LO)
        c.hline(6, 9, y, POR)
    # ── 黄铜底座法兰 ──
    c.rect(3, 11, 12, 11, "brass")
    c.hline(3, 12, 11, "brassHi")
    c.px(12, 11, "brassLo")
    c.px(4, 11, "dark")
    c.px(11, 11, "dark")
    # ── 底部陶瓷馈通 ──
    c.rect(4, 13, 5, 14, POR)
    c.px(4, 13, POR_HI)
    c.px(5, 14, POR_LO)
    c.rect(10, 13, 11, 14, POR)
    c.px(10, 13, POR_HI)
    c.px(11, 14, POR_LO)


def _ozone_generator_back(c):
    c.chassis("ozone_generator_back")
    # ── 冷却风扇（左） ──
    fx, fy = 5, 6
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - fx, y - fy)
            if d <= 3.6:
                c.px(x, y, "frameLo" if d > 3.0 else "dark")
    c.line(5, 6, 7, 3, STEEL_M)
    c.line(5, 6, 3, 8, STEEL_M)
    c.line(5, 6, 8, 7, STEEL_LO)
    c.px(5, 6, "brassHi")
    c.px(4, 6, "brass")
    c.px(6, 6, "brass")
    c.px(5, 5, "brass")
    c.px(5, 7, "brass")
    # ── 高压警示牌（右） ──
    c.box(10, 2, 14, 8, "dark", "frameLo")
    bolt = ((1, 0), (1, 1), (0, 1), (0, 2), (1, 2), (2, 2),
            (2, 3), (1, 3), (1, 4))
    for dx, dy in bolt:
        c.px(11 + dx, 3 + dy, GOLD)
    # ── 警示条 ──
    c.hazard(2, 11, 13, 12)


def _ozone_generator_bottom(c):
    c.chassis("ozone_generator_bottom")
    POR_HI, POR, POR_LO = "#ece8dc", "#d2ccbe", "#9c9484"
    # ── 四角绝缘陶瓷脚 ──
    for x, y in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(x, y, x + 2, y + 2, POR)
        c.hline(x, x + 2, y, POR_HI)
        c.hline(x, x + 2, y + 2, POR_LO)
        c.px(x, y, POR_HI)
        c.px(x + 2, y, POR_LO)
        c.px(x + 1, y + 1, "brass")
    # ── 中央铭牌板 O3 ──
    c.box(3, 4, 11, 11, "dark", "frameLo")
    c.readout(4, 5, "O3", CYAN)
    # ── 底部接地铜排 ──
    c.pipe_h(12, 4, 11, "copper")


# ══════════════════════════════════════════════════════════════════
# 2) cvd_furnace —— 气相沉积炉
# ══════════════════════════════════════════════════════════════════

def _cvd_furnace_front(c):
    c.chassis("cvd_furnace_front")
    # ── 顶部气路面板：3 根流量计 + 针阀 ──
    tubes = ((1, GREEN, 2), (4, BLUE, 1), (7, ORANGE, 3))
    for x, col, n in tubes:
        c.frame(x, 1, x + 2, 5, "frameLo")
        c.rect(x + 1, 2, x + 1, 4, "dark")
        for i in range(n):
            c.px(x + 1, 4 - i, col)
        c.px(x + 1, 5, "brass")

    # ── 反应腔观察窗 ──
    ix0, iy0, ix1, iy1 = c.win(1, 6, 9, 14)
    c.rect(ix0, iy0, ix1, iy1, "#1a0f0a")
    # 气流线（前驱体自上而下）
    c.px(3, 8, CYAN_D)
    c.px(5, 8, CYAN)
    c.px(7, 8, CYAN_D)
    c.px(4, 9, CYAN_D)
    c.px(6, 9, CYAN)
    c.px(5, 10, CYAN_D)
    # 加热晶圆（GOLD 膜面 + 光泽点）
    c.px(3, 11, COPPER_LO)
    c.px(4, 11, COPPER)
    c.px(5, 11, GOLD)
    c.px(6, 11, "#d8ecf4")
    c.px(7, 11, COPPER_LO)
    # 晶圆下方加热丝辉光
    c.px(4, 12, ORANGE_D)
    c.px(5, 12, ORANGE)
    c.px(6, 12, ORANGE_D)

    # ── 右侧：压力表 / 调节旋钮 / 灯 / 铭牌 ──
    c.dial(12, 3, 2, 35)
    c.knob(11, 7, 40)
    c.leds(11, 11, [GREEN, AMBER], block=1)
    c.tag(10, 13, 14, 13, AMBER)


def _cvd_furnace_side(c):
    c.chassis("cvd_furnace_side")
    # ── 进气管（先画管，再从瓶后穿出） ──
    c.pipe_h(1, 6, 15, "steel")
    c.vline(11, 1, 3, "brass")
    c.px(11, 1, "brassHi")
    c.px(11, 3, "brassLo")
    # ── 前驱体气瓶 ──
    c.rect(5, 1, 5, 1, "brass")                    # 瓶阀颈
    c.rect(4, 2, 6, 2, "#2f6aa8")                  # 瓶肩
    c.px(4, 2, "#5a9ee0")
    c.rect(3, 3, 7, 12, "#2f6aa8")                 # 瓶身
    c.vline(4, 3, 12, "#5a9ee0")                   # 高光
    c.vline(3, 3, 12, "#245a90")
    c.vline(7, 3, 12, "#1c4066")                   # 暗边
    # 瓶身标签
    c.rect(4, 5, 6, 8, "#dfe4e8")
    c.px(5, 6, CYAN_D)
    c.px(5, 7, "#c04a32")
    # 瓶座
    c.hline(2, 8, 13, STEEL_LO)
    # ── 压力表 + 警示条 ──
    c.dial(11, 8, 2, 150)
    c.hazard(9, 12, 14, 13)


def _cvd_furnace_top(c):
    c.chassis("cvd_furnace_top")
    # ── 排气短颈 ──
    c.rect(5, 1, 10, 3, STEEL_M)
    c.hline(5, 10, 1, STEEL_HI)
    c.vline(5, 1, 3, STEEL_HI)
    c.vline(10, 1, 3, STEEL_LO)
    c.hline(5, 10, 3, STEEL_LO)
    c.rect(6, 2, 9, 2, "dark")
    c.px(7, 2, AMBER)
    c.px(8, 2, AMBER)
    # ── 喇叭形排气罩 ──
    c.rect(4, 4, 11, 4, STEEL_M)
    c.hline(4, 11, 4, STEEL_HI)
    c.rect(3, 5, 12, 5, STEEL_M)
    c.hline(3, 12, 5, STEEL_HI)
    c.px(12, 5, STEEL_LO)
    c.rect(2, 6, 13, 6, STEEL_M)
    c.hline(2, 13, 6, STEEL_HI)
    c.px(13, 6, STEEL_LO)
    # ── 罩体 + 百叶栅 ──
    c.rect(2, 7, 13, 12, STEEL_LO)
    c.frame(2, 7, 13, 12, "frameLo")
    c.rect(3, 8, 12, 11, "dark")
    c.vent(3, 8, 12, 11, horizontal=True, dark_c="dark", hi_c=STEEL_LO)


def _cvd_furnace_back(c):
    c.chassis("cvd_furnace_back")
    # ── 排气管：立管 + 横管弯头 ──
    c.pipe_v(4, 4, 14, "steel")
    c.pipe_h(8, 4, 15, "steel")
    # 法兰环
    c.rect(3, 5, 7, 5, "brass")
    c.hline(3, 7, 5, "brassHi")
    c.px(7, 5, "brassLo")
    c.rect(3, 13, 7, 13, "brass")
    c.hline(3, 7, 13, "brassHi")
    c.px(7, 13, "brassLo")
    c.rect(11, 7, 12, 11, "brass")
    c.vline(11, 7, 11, "brassHi")
    c.vline(12, 7, 11, "brassLo")
    # ── 通风栅（右上） ──
    c.frame(9, 1, 14, 6, "frameLo")
    c.vent(10, 2, 13, 5, horizontal=True, dark_c="dark", hi_c=STEEL_LO)
    # ── 铭牌 ──
    c.tag(9, 12, 14, 13, AMBER)


def _cvd_furnace_bottom(c):
    c.chassis("cvd_furnace_bottom")
    # ── 加热器底座盘管 ──
    c.box(2, 2, 13, 6, "#1c1210", "frameLo")
    for x in range(3, 13):
        c.px(x, 3, ORANGE if (x % 2) else RED)
        c.px(x, 4, GOLD if (x % 2) else ORANGE)
        c.px(x, 5, ORANGE_D if (x % 2) else RED_D)
    # ── 排水管 + 阀 ──
    c.pipe_h(9, 1, 7, "copper")
    c.rect(5, 8, 6, 12, "brass")
    c.vline(5, 8, 12, "brassHi")
    c.vline(6, 8, 12, "brassLo")
    c.knob(9, 9, 45)
    # ── 冷凝水滴 + 集水 ──
    c.px(13, 8, CYAN)
    c.px(12, 9, BLUE)
    c.px(13, 9, CYAN)
    c.px(12, 10, CYAN)
    c.px(13, 10, BLUE)
    c.px(12, 11, CYAN_D)
    c.hline(11, 14, 13, CYAN_D)


# ══════════════════════════════════════════════════════════════════
# 3) gas_mixer —— 气体混配器
# ══════════════════════════════════════════════════════════════════

def _gas_mixer_front(c):
    c.chassis("gas_mixer_front")
    # ── 3 个比例阀（绿/蓝/橙 标识） ──
    c.knob(1, 1, 30, base=GREEN)
    c.knob(4, 1, 120, base=BLUE)
    c.knob(7, 1, 200, base=ORANGE)
    # 汇流排
    c.hline(2, 7, 4, "brass")
    c.px(2, 4, "brassHi")
    c.px(7, 4, "brassLo")

    # ── 混合室视窗（渐变混合气） ──
    ix0, iy0, ix1, iy1 = c.win(1, 5, 7, 13)
    grad = ((7, "#1e7a3e"), (8, "#2a8a7a"), (9, "#3a7ab8"),
            (10, "#b06a32"), (11, "#a04f1e"))
    for y, col in grad:
        c.hline(ix0, ix1, y, col)
    # 混合涡流高光
    c.px(4, 7, "#7fe0a0")
    c.px(5, 9, ARC)
    c.px(4, 10, "#ecbc90")

    # ── 配比读数屏 ──
    c.rect(8, 4, 14, 9, "screen")
    c.readout(8, 5, "75", CYAN)
    # 顶部状态灯
    c.leds(11, 2, [GREEN, AMBER], block=1)
    # ── 右压力表 ──
    c.dial(11, 12, 2, 60)


def _gas_mixer_top(c):
    c.chassis("gas_mixer_top")
    # ── 三根彩色进气立管 ──
    pipes = ((3, "#7fe0a0", GREEN, GREEN_D),
             (7, "#8fbce8", BLUE, "#235a8e"),
             (11, "#ecae70", ORANGE, ORANGE_D))
    for x, hi, mid, lo in pipes:
        c.vline(x, 1, 4, hi)
        c.vline(x + 1, 1, 4, mid)
        c.px(x + 1, 2, WHITE)
    # ── 混合歧管横梁 ──
    c.pipe_h(6, 1, 14, "brass")
    for x, hi, mid, lo in pipes:
        c.rect(x - 1, 5, x + 2, 5, "brass")
        c.px(x, 5, mid)
        c.px(x + 1, 5, mid)
    # 歧管流向高光
    c.px(4, 7, WHITE)
    c.px(11, 7, WHITE)
    # ── 混合气出口立管 ──
    c.pipe_v(6, 9, 14, "steel")
    c.rect(5, 10, 9, 10, "brass")
    c.px(5, 10, "brassHi")
    c.px(9, 10, "brassLo")


def _gas_mixer_side(c):
    c.chassis("gas_mixer_side")
    # ── 3 根不同颜色进气短管（绿/蓝/橙），贯穿侧面 ──
    rows = ((2, "#7fe0a0", GREEN, GREEN_D),
            (6, "#8fbce8", BLUE, "#235a8e"),
            (10, "#ecae70", ORANGE, ORANGE_D))
    for y, hi, mid, lo in rows:
        c.hline(0, 15, y, hi)
        c.hline(0, 15, y + 1, mid)
        c.hline(0, 15, y + 2, lo)
        # 流向箭头
        c.px(8, y, WHITE)
        c.px(9, y + 1, WHITE)
        c.px(8, y + 2, WHITE)
    # ── 两道管卡（压住三管） ──
    for yy in range(1, 15):
        c.px(4, yy, "frameLo")
        c.px(5, yy, "frameHi")
        c.px(11, yy, "frameLo")
        c.px(12, yy, "frameHi")
    # 管卡螺栓
    c.px(4, 7, "brass")
    c.px(11, 7, "brass")


def _gas_mixer_back(c):
    c.chassis("gas_mixer_back")
    # ── 通风栅 ──
    c.frame(2, 2, 13, 6, "frameLo")
    c.vent(3, 3, 12, 5, horizontal=True, dark_c="dark", hi_c=STEEL_LO)
    # ── 铭牌板 ──
    c.box(1, 8, 14, 14, "dark", "brass")
    c.readout(2, 9, "AIR", GOLD)


def _gas_mixer_bottom(c):
    c.chassis("gas_mixer_bottom")
    # ── 四角调平脚（钢垫 + 黄铜调节螺杆） ──
    for cx, cy in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.rect(cx - 1, cy - 1, cx + 1, cy + 1, STEEL_M)
        c.px(cx - 1, cy - 1, STEEL_HI)
        c.px(cx + 1, cy + 1, STEEL_LO)
        c.px(cx, cy, "brass")
        c.px(cx - 1, cy + 1, STEEL_LO)
        c.px(cx + 1, cy - 1, STEEL_HI)
    # ── 底座横梁 ──
    c.hline(4, 11, 5, "frameLo")
    c.hline(4, 11, 10, "frameLo")
    # ── 中央气泡水平仪 ──
    c.box(3, 6, 12, 9, "#0f2a1c", "brass")
    c.hline(4, 11, 7, GREEN)
    c.hline(4, 11, 8, GREEN_D)
    c.px(7, 7, "#b8e8c8")
    c.px(8, 7, "#b8e8c8")
    c.px(7, 8, "#9fe0b0")
    c.px(8, 8, "#9fe0b0")
    c.px(7, 7, WHITE)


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
