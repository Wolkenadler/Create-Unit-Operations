# -*- coding: utf-8 -*-
"""E 组：终局奇观 6 台 + 发电 3 台 —— 中控台 16×16 五面逐像素设计。

aggregation_field / molecular_reassembler / void_distillation_tower /
bedrock_forge / bedrock_foundry / spatial_compressor /
thermal_power_unit / fuel_cell_plant / solar_pv_plant

约定：机壳/边框/黄铜/屏幕用 token（随 palette 变），玻璃内景、表盘、
指示灯、液体、火焰、读数等图案用字面色（逐通道 ≤ 238）。
"""
import math

from console_term_lib import *

VIOLET_D = "#5a3f9a"     # 深紫（场/虚空暗部）
VIOLET_HI = "#c4b4e8"    # 浅紫（铭牌刻线）


def _pad(c, x, y, base="brass"):
    """2×2 垫块/螺栓：左上高光、右下暗边（base 可为 token 或字面色）。"""
    hi = base + "Hi" if (base + "Hi") in TOKENS else base
    lo = base + "Lo" if (base + "Lo") in TOKENS else base
    c.rect(x, y, x + 1, y + 1, base)
    c.px(x, y, hi)
    c.px(x + 1, y + 1, lo)


# ══════════════════════════════════════════════════════════════════════════
# 1. aggregation_field 超固态物质聚合场
# ══════════════════════════════════════════════════════════════════════════
def _agg_front(c):
    c.chassis("aggregation_field_front")
    # 奇点/聚合核观察窗（4×6 内景）：紫白亮核 + 同心场环纹
    c.win(2, 2, 9, 11)
    rows = [
        (4, [VIOLET_D, VIOLET, VIOLET, VIOLET_D]),
        (5, [VIOLET, PLASMA, WHITE, VIOLET]),
        (6, [VIOLET, WHITE, ARC, PLASMA]),
        (7, [VIOLET, PLASMA, WHITE, VIOLET]),
        (8, [VIOLET_D, VIOLET, VIOLET, VIOLET_D]),
        (9, ["#231d3a", VIOLET_D, VIOLET_D, "#231d3a"]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            c.px(4 + i, y, col)
    # 场强表
    c.dial(12, 4, 2, 40, needle=CYAN)
    # 状态灯 + 调场手轮
    c.leds(11, 8, [VIOLET, GREEN], block=1)
    c.knob(11, 10, pointer=20)
    # 底部紫色铭牌
    c.tag(2, 12, 9, 13, VIOLET, VIOLET_HI)


def _agg_side(c):
    c.chassis("aggregation_field_side")
    # 超导线圈段（左）：黄铜柱 + 铜绕组 + 等离子缝隙
    c.vline(2, 2, 13, "brass")
    c.vline(8, 2, 13, "brassLo")
    c.hline(2, 8, 2, "brassHi")
    c.hline(2, 8, 13, "brassLo")
    c.rect(3, 3, 7, 12, "dark")
    for by in (3, 6, 9):
        c.hline(3, 7, by, COPPER)
        c.px(3, by, COPPER_HI)
        c.px(7, by, COPPER_LO)
        c.hline(3, 7, by + 1, "#a05a28")
        c.px(3, by + 1, COPPER)
        c.px(7, by + 1, COPPER_LO)
    for gy in (5, 8, 11):
        c.hline(3, 7, gy, PLASMA)
        c.px(5, gy, WHITE)
    c.px(4, 12, ARC)
    c.px(6, 12, ARC)
    # 超导母线（右）：粗铜排 + 绝缘夹
    c.pipe_v(11, 1, 14, "copper")
    for cy in (3, 8, 13):
        c.hline(10, 14, cy, "brass")
        c.px(10, cy, "brassHi")
        c.px(14, cy, "brassLo")
    c.px(12, 5, ARC)
    c.px(12, 10, ARC)


def _agg_top(c):
    c.chassis("aggregation_field_top")
    # 俯视场环/发射器：黄铜外环 + 紫色场环 + 白核
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 6.2:
                continue
            if d > 5.4:
                c.px(x, y, "brassLo")
            elif d > 5.0:
                c.px(x, y, "brass")
            elif d > 3.8:
                c.px(x, y, VIOLET_D)
            elif d > 3.4:
                c.px(x, y, VIOLET)
            elif d > 2.2:
                c.px(x, y, VIOLET_D)
            elif d > 1.8:
                c.px(x, y, PLASMA)
            elif d > 0.8:
                c.px(x, y, WHITE)
            else:
                c.px(x, y, ARC)
    # 四角发射器夹块
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


def _agg_back(c):
    c.chassis("aggregation_field_back")
    # 顶部黄黑警示条
    c.hazard(2, 2, 13, 3)
    # 高压标识板
    c.plate(1, 4, 14, 9, "dark", "frameLo")
    c.readout(3, 5, "HV", AMBER)
    c.rect(11, 5, 12, 6, RED)
    c.px(11, 5, WHITE)
    # 底部百叶通风
    c.plate(1, 10, 14, 13, "dark", "frameLo")
    c.vent(2, 11, 13, 12, horizontal=True)
    c.vline(5, 11, 12, "frameLo")
    c.vline(10, 11, 12, "frameLo")


def _agg_bottom(c):
    c.chassis("aggregation_field_bottom")
    # 重型绝缘基座：暗色瓷板 + 方形场绕组环 + 四角黄铜支脚
    c.box(2, 2, 13, 13, "#1c2026", "frameLo")
    c.frame(4, 4, 11, 11, "#3a3f48")
    c.frame(6, 6, 9, 9, VIOLET_D)
    c.rect(7, 7, 8, 8, PLASMA)
    c.px(7, 7, WHITE)
    c.px(8, 8, ARC)
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


# ══════════════════════════════════════════════════════════════════════════
# 2. molecular_reassembler 分子重组仪
# ══════════════════════════════════════════════════════════════════════════
def _mol_front(c):
    c.chassis("molecular_reassembler_front")
    # 左：分子结构屏（六边形分子环 + 连接线 + 原子）
    c.crt(1, 2, 7, 8)
    hex_v = [(4, 3), (6, 4), (6, 6), (4, 7), (2, 6), (2, 4)]
    for i in range(6):
        x0, y0 = hex_v[i]
        x1, y1 = hex_v[(i + 1) % 6]
        c.line(x0, y0, x1, y1, CYAN_D)
    for i, (ax, ay) in enumerate(hex_v):
        c.px(ax, ay, RED if i == 1 else GREEN)
    c.px(4, 5, AMBER)          # 芳香环中心
    c.px(4, 4, CYAN_D)         # 内双键
    # 右：重组腔观察窗（光束 + 粒子 + 产物）
    c.win(8, 2, 14, 11)
    rows = [
        (4, [GOLD, GOLD, PLASMA]),
        (5, [ARC, WHITE, ARC]),
        (6, [GREEN, ARC, PLASMA]),
        (7, [ARC, WHITE, GREEN]),
        (8, [PLASMA, GREEN, ARC]),
        (9, [GREEN_D, GREEN, GREEN_D]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            c.px(10 + i, y, col)
    # 左下稳定度表
    c.dial(4, 11, 2, 20, needle=GREEN)
    # 右下状态灯 + 运行灯
    c.leds(10, 13, [GREEN, VIOLET], block=1)
    c.px(14, 13, AMBER)


def _mol_top(c):
    c.chassis("molecular_reassembler_top")
    # 俯视发射头：黄铜外圈 + 青色聚焦环 + 金喷嘴 + 白色束核
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 5.8:
                continue
            if d > 4.9:
                c.px(x, y, "brass")
            elif d > 4.5:
                c.px(x, y, "brassLo")
            elif d > 3.6:
                c.px(x, y, "#141a20")
            elif d > 3.2:
                c.px(x, y, CYAN)
            elif d > 2.2:
                c.px(x, y, "#141a20")
            elif d > 1.8:
                c.px(x, y, GOLD)
            elif d > 0.8:
                c.px(x, y, "#141a20")
            else:
                c.px(x, y, ARC)
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


def _mol_side(c):
    c.chassis("molecular_reassembler_side")
    # 主进料管（钢）+ 黄铜法兰
    c.pipe_h(6, 1, 14, "steel")
    for fx in (2, 11):
        c.rect(fx, 5, fx + 1, 9, "brass")
        c.px(fx, 5, "brassHi")
        c.px(fx + 1, 9, "brassLo")
        c.px(fx, 6, "brassHi")
        c.px(fx + 1, 8, "brassLo")
    # 流向箭头
    c.px(5, 6, AMBER)
    c.px(6, 7, AMBER)
    c.px(5, 8, AMBER)
    # 进料指示灯 + 管压表
    c.leds(2, 3, [GREEN, AMBER], block=1)
    c.dial(7, 3, 2, 55, needle=AMBER)
    # 下支管（进重组腔）
    c.pipe_v(8, 9, 13, "steel")
    c.rect(8, 12, 10, 13, "brass")
    c.px(8, 12, "brassHi")
    c.px(10, 13, "brassLo")
    # 手轮 + 绿色进料牌
    c.knob(3, 11, pointer=45)
    c.tag(12, 11, 14, 12, GREEN, "#a8e0b8")


def _mol_back(c):
    c.chassis("molecular_reassembler_back")
    # 左侧竖向百叶通风 + 铭牌
    c.plate(2, 2, 6, 10, "dark", "frameLo")
    c.vent(3, 3, 5, 9, horizontal=True)
    c.tag(2, 11, 6, 12, VIOLET, VIOLET_HI)
    # 右侧电缆槽：红/蓝动力电缆 + 线卡
    c.rect(8, 2, 14, 13, "#14181d")
    c.vline(9, 2, 13, RED)
    c.vline(10, 2, 13, RED_D)
    c.vline(12, 2, 13, BLUE)
    c.vline(13, 2, 13, "#235a8e")
    c.hline(8, 14, 2, "frameLo")
    for cy in (5, 10):
        c.hline(8, 14, cy, "frameLo")
        c.px(8, cy, "frameHi")


def _mol_bottom(c):
    c.chassis("molecular_reassembler_bottom")
    # 稳定器支脚：中央稳定陀螺环 + 四角黄铜支脚
    c.box(3, 3, 12, 12, "#171c22", "frameLo")
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if 3.0 < d <= 4.2:
                c.px(x, y, "brass" if d > 3.6 else "brassLo")
            elif 2.0 < d <= 3.0:
                c.px(x, y, CYAN if d > 2.4 else CYAN_D)
            elif 1.2 < d <= 2.0:
                c.px(x, y, GREEN)
            elif d <= 1.2:
                c.px(x, y, GREEN_D)
    c.px(7, 7, WHITE)
    c.px(8, 8, WHITE)
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


# ══════════════════════════════════════════════════════════════════════════
# 3. void_distillation_tower 虚空蒸馏塔
# ══════════════════════════════════════════════════════════════════════════
def _void_front(c):
    c.chassis("void_distillation_tower_front")
    # 虚空塔剖面窗（4×8 内景）：塔板 + 紫色馏分 + 旋涡
    c.win(1, 2, 8, 13)
    TRAY = "#5a6068"
    rows = [
        (4, [None, VIOLET_D, VIOLET_D, None]),
        (5, [VIOLET_D, PLASMA, VIOLET, VIOLET_D]),
        (6, [VIOLET_D, VIOLET, PLASMA, VIOLET_D]),
        (7, [TRAY, TRAY, TRAY, TRAY]),
        (8, [VIOLET_D, VIOLET, PLASMA, VIOLET_D]),
        (9, [VIOLET_D, PLASMA, WHITE, VIOLET_D]),
        (10, [TRAY, TRAY, TRAY, TRAY]),
        (11, [VIOLET, PLASMA, VIOLET, VIOLET_D]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            if col is not None:
                c.px(3 + i, y, col)
    # 负压表（指针偏左）
    c.dial(12, 4, 2, 300, needle=CYAN)
    # 馏分液位管（紫）
    c.vlevel(11, 8, 13, 13, 0.7, VIOLET, hi=WHITE)
    # 状态灯柱
    c.rect(10, 8, 10, 12, "dark")
    c.px(10, 9, GREEN)
    c.px(10, 11, AMBER)


def _void_top(c):
    c.chassis("void_distillation_tower_top")
    # 俯视虚空抽口：黄铜喉口 + 紫白旋涡 + 黑色虚空核
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 6.0:
                continue
            if d > 5.2:
                c.px(x, y, "brass" if d > 5.6 else "brassLo")
            elif d > 4.5:
                c.px(x, y, "#15121f")
            elif d > 3.3:
                ang = math.atan2(y - 7.5, x - 7.5)
                sw = (ang * 2.0 + d * 1.4) % 1.0
                c.px(x, y, PLASMA if sw < 0.45 else VIOLET)
            elif d > 2.4:
                c.px(x, y, "#15121f")
            elif d > 1.3:
                ang = math.atan2(y - 7.5, x - 7.5)
                sw = (ang * 3.0 - d * 1.2) % 1.0
                c.px(x, y, WHITE if sw < 0.35 else VIOLET_D)
            else:
                c.px(x, y, "#07060c")
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


def _void_side(c):
    c.chassis("void_distillation_tower_side")
    # 虚空导管（紫，左）
    c.vline(2, 1, 14, PLASMA)
    c.vline(3, 1, 14, "#6a4fc0")
    c.vline(4, 1, 14, "#3a2a78")
    for cy in (3, 7, 11):
        c.hline(2, 4, cy, "brass")
        c.px(4, cy, "brassLo")
    c.px(3, 5, WHITE)
    c.px(3, 9, WHITE)
    c.px(3, 13, ARC)
    # 冷凝器（右）：黄铜/紫芯冷却板组 + 接液盘
    c.box(7, 2, 14, 10, "dark", "frameLo")
    for x in (8, 10, 12):
        c.vline(x, 3, 9, "brass")
        c.vline(x + 1, 3, 9, "#3a2f66")
    c.hline(7, 14, 2, "frameHi")
    # 冷凝滴 + 接液盘
    c.px(9, 11, CYAN)
    c.px(11, 11, CYAN_D)
    c.px(12, 11, CYAN)
    c.rect(7, 12, 14, 13, "dark")
    c.hline(8, 13, 13, VIOLET)
    c.px(9, 12, PLASMA)
    c.px(12, 12, PLASMA)


def _void_back(c):
    c.chassis("void_distillation_tower_back")
    # 顶部警示条
    c.hazard(1, 2, 14, 3)
    # 中央圆形排风机
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 8.5)
            if 3.6 < d <= 4.5:
                c.px(x, y, "#6a7078")
            elif 1.2 < d <= 3.6:
                c.px(x, y, "dark")
            elif d <= 1.2:
                c.px(x, y, "brass")
    # 十字扇叶 + 黄铜轮毂
    c.vline(7, 5, 11, "#3a4048")
    c.hline(5, 10, 8, "#3a4048")
    c.px(6, 6, "#4a5560")
    c.px(9, 6, "#4a5560")
    c.px(6, 10, "#4a5560")
    c.px(9, 10, "#4a5560")
    c.rect(7, 8, 8, 9, "brass")
    c.px(7, 8, "brassHi")
    # 四角紫色状态灯
    for (lx, ly) in ((2, 12), (12, 12)):
        c.rect(lx, ly, lx + 1, ly + 1, "dark")
        c.px(lx, ly + 1, VIOLET)
        c.px(lx + 1, ly + 1, VIOLET_D)


def _void_bottom(c):
    c.chassis("void_distillation_tower_bottom")
    # 暗色锚座：深紫十字锚爪 + 中央虚空符 + 紫晶爪尖
    c.box(2, 2, 13, 13, "#14111c", "edge")
    c.rect(6, 3, 9, 12, "#2a2438")
    c.rect(3, 6, 12, 9, "#2a2438")
    c.vline(6, 3, 12, "#3a3050")
    c.hline(3, 12, 6, "#3a3050")
    c.vline(9, 3, 12, "#1c1826")
    c.hline(3, 12, 9, "#1c1826")
    c.rect(7, 7, 8, 8, "#6a4fc0")
    c.px(7, 7, PLASMA)
    c.px(8, 8, VIOLET_D)
    for (gx, gy) in ((7, 3), (8, 3), (7, 12), (8, 12),
                     (3, 7), (3, 8), (12, 7), (12, 8)):
        c.px(gx, gy, PLASMA)
    for (gx, gy) in ((5, 6), (10, 6), (5, 9), (10, 9)):
        c.px(gx, gy, VIOLET)


# ══════════════════════════════════════════════════════════════════════════
# 4. bedrock_forge 基岩合金锻造台
# ══════════════════════════════════════════════════════════════════════════
def _forge_front(c):
    c.chassis("bedrock_forge_front")
    # 锤砧观察窗（5×6 内景）：举起的重锤 + 炽热坯料 + 火星 + 铁砧
    c.win(1, 2, 9, 11)
    rows = [
        (4, [None, None, STEEL_M, STEEL_HI, None]),
        (5, [None, GOLD, "#6a4a28", None, ORANGE]),
        (6, [None, None, "#6a4a28", None, None]),
        (7, [AMBER, ORANGE, GOLD, WHITE, ORANGE]),
        (8, [None, "#5a6068", STEEL_M, "#5a6068", None]),
        (9, [None, "#3a4048", "#4a5058", "#3a4048", None]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            if col is not None:
                c.px(3 + i, y, col)
    # 炉膛火口（窗下）
    c.hline(1, 6, 12, "edge")
    c.rect(1, 13, 6, 13, "dark")
    c.px(2, 13, ORANGE)
    c.px(3, 13, GOLD)
    c.px(4, 13, ORANGE)
    c.px(5, 13, RED)
    c.px(3, 12, ORANGE)
    # 锤击应变表（红针）
    c.dial(12, 4, 2, 70, needle=RED)
    # 冲击灯 + 铭牌 + 按钮/运行灯
    c.leds(11, 8, [AMBER, RED], block=1)
    c.tag(10, 10, 14, 11, AMBER, "#e8c890")
    c.rect(11, 12, 12, 13, "brass")
    c.px(11, 12, "brassHi")
    c.px(12, 13, "brassLo")
    c.rect(13, 12, 14, 13, "dark")
    c.px(13, 13, GREEN)


def _forge_top(c):
    c.chassis("bedrock_forge_top")
    # 俯视锻锤机构：双导轨 + 横梁 + 活塞杆 + 锤头
    for rx in (4, 10):
        c.vline(rx, 2, 13, STEEL_HI)
        c.vline(rx + 1, 2, 13, STEEL_LO)
    c.hline(4, 11, 2, "brass")
    c.px(4, 2, "brassHi")
    c.px(11, 2, "brassLo")
    c.hline(4, 11, 13, "brass")
    c.px(4, 13, "brassHi")
    c.px(11, 13, "brassLo")
    c.rect(7, 3, 8, 4, "brass")
    c.px(7, 3, "brassHi")
    c.px(8, 4, "brassLo")
    # 锤头（钢块 + 高光暗边 + 底部热印）
    c.rect(6, 5, 9, 10, STEEL_M)
    c.hline(6, 9, 5, STEEL_HI)
    c.vline(6, 5, 10, STEEL_HI)
    c.hline(6, 9, 10, STEEL_LO)
    c.vline(9, 5, 10, STEEL_LO)
    c.rect(7, 6, 8, 8, "#7a828a")
    c.hline(7, 8, 9, ORANGE)
    c.px(7, 9, GOLD)
    # 两侧缓冲垫
    for (fx, fy) in ((2, 5), (12, 5), (2, 9), (12, 9)):
        c.rect(fx, fy, fx + 1, fy + 1, "frameLo")
        c.px(fx, fy, "frameHi")


def _forge_side(c):
    c.chassis("bedrock_forge_side")
    # 皮革风箱（横褶）
    c.box(2, 3, 7, 11, "#4a3018", "brassLo")
    for y in range(4, 11):
        c.hline(3, 6, y, "#5a3c20" if y % 2 == 0 else "#34220f")
    for y in (5, 7, 9):
        c.px(3 + (y % 2), y, "#8a5f2a")
    # 风管：竖直主风道 + 连接管 + 黄铜箍
    c.pipe_v(10, 2, 13, "steel")
    c.pipe_h(6, 8, 10, "steel")
    c.hline(10, 12, 2, "brass")
    c.px(10, 2, "brassHi")
    c.hline(10, 12, 13, "brass")
    c.px(10, 13, "brassHi")
    # 风压表（装在风道上）
    c.dial(11, 8, 2, 30, needle=AMBER)


def _forge_back(c):
    c.chassis("bedrock_forge_back")
    # 左侧排气烟道（余火透出）
    c.pipe_v(2, 1, 13, "steel")
    c.hline(2, 4, 2, "brass")
    c.hline(2, 4, 13, "brass")
    c.px(3, 3, ORANGE)
    c.px(3, 4, "#c04a32")
    # 右上警示条 + 右下大百叶
    c.hazard(7, 2, 13, 3)
    c.plate(7, 5, 13, 12, "dark", "frameLo")
    c.vent(8, 6, 12, 11, horizontal=True)
    c.vline(10, 6, 11, "frameLo")


def _forge_bottom(c):
    c.chassis("bedrock_forge_bottom")
    # 重型铁砧底座：钢底板 + 砧面 + 左右砧角 + 中央热斑
    c.box(2, 2, 13, 13, "#3a4046", "edge")
    c.frame(3, 3, 12, 12, "#5a6068")
    c.rect(5, 5, 10, 10, "#6a7078")
    c.hline(5, 10, 5, "#8a929a")
    c.vline(5, 5, 10, "#8a929a")
    c.hline(5, 10, 10, "#3a4048")
    c.vline(10, 5, 10, "#3a4048")
    c.rect(3, 7, 4, 8, "#8a929a")
    c.px(3, 7, "#b0b8c0")
    c.px(4, 8, "#5a6068")
    c.rect(11, 7, 12, 8, "#8a929a")
    c.px(11, 7, "#b0b8c0")
    c.px(12, 8, "#5a6068")
    c.rect(7, 7, 8, 8, ORANGE)
    c.px(7, 7, GOLD)
    c.px(8, 8, "#c04a32")
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


# ══════════════════════════════════════════════════════════════════════════
# 5. bedrock_foundry 基岩合金熔铸炉
# ══════════════════════════════════════════════════════════════════════════
def _foundry_front(c):
    c.chassis("bedrock_foundry_front")
    # 熔流观察窗（5×7 内景）：黑曜炉膛 + 亮橙白熔流 + 底部熔池
    c.win(1, 2, 9, 12)
    OBS, OBS2 = "#1a1424", "#2e2440"
    M1, M4 = "#e8d8a8", "#c05a20"
    rows = [
        (4, [OBS, OBS, OBS2, OBS, OBS]),
        (5, [OBS, GOLD, ORANGE, OBS, OBS]),
        (6, [OBS, OBS, ORANGE, GOLD, OBS]),
        (7, [OBS, OBS, GOLD, M1, ORANGE]),
        (8, [OBS, OBS, ORANGE, GOLD, ORANGE]),
        (9, [ORANGE, GOLD, M1, ORANGE, M4]),
        (10, [GOLD, M1, GOLD, ORANGE, M4]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            c.px(3 + i, y, col)
    # 超高温表（红针打满）+ 冷却水管 + 灯柱
    c.dial(12, 4, 2, 140, needle=RED)
    c.pipe_v(11, 7, 13, "blue")
    c.px(12, 8, WHITE)
    c.px(12, 11, CYAN)
    c.rect(10, 7, 10, 12, "dark")
    c.px(10, 8, RED)
    c.px(10, 10, AMBER)
    # 底部警示条
    c.hazard(1, 13, 9, 13)


def _foundry_top(c):
    c.chassis("bedrock_foundry_top")
    # 俯视加料斗：黄铜方口 + 阶梯漏斗 + 喉口余热 + 料块
    c.frame(2, 2, 13, 13, "brass")
    c.hline(2, 13, 2, "brassHi")
    c.vline(2, 2, 13, "brassHi")
    c.hline(2, 13, 13, "brassLo")
    c.vline(13, 2, 13, "brassLo")
    c.rect(3, 3, 12, 12, "#2a1f3a")
    c.frame(4, 4, 11, 11, "#1a1424")
    c.rect(5, 5, 10, 10, "#2a1f3a")
    c.frame(6, 6, 9, 9, "dark")
    c.rect(7, 7, 8, 8, "#5a2a10")
    c.px(7, 7, ORANGE)
    c.px(8, 8, "#c05a20")
    # 料块
    c.rect(4, 5, 5, 5, GOLD)
    c.px(5, 5, ORANGE)
    c.px(10, 4, GOLD)
    c.px(11, 4, ORANGE)
    c.px(4, 10, ORANGE)
    c.px(5, 10, GOLD)
    c.px(10, 10, GOLD)
    c.px(11, 11, ORANGE)
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


def _foundry_side(c):
    c.chassis("bedrock_foundry_side")
    # 主冷却水总管（蓝）+ 黄铜箍
    c.pipe_h(5, 1, 14, "blue")
    for fx in (4, 8, 12):
        c.vline(fx, 5, 7, "brass")
        c.px(fx, 5, "brassHi")
    # 三根下垂冷却支管 + 接头 + 水珠
    for tx in (2, 5, 8):
        c.vline(tx, 8, 13, "#6aace8")
        c.vline(tx + 1, 8, 13, "#235a8e")
        c.hline(tx, tx + 1, 10, "brass")
    c.px(4, 11, CYAN)
    c.px(4, 12, CYAN_D)
    c.px(7, 12, CYAN)
    c.px(7, 13, CYAN_D)
    # 阀门手轮 + 水温表 + 冷却牌
    c.knob(6, 2, pointer=90)
    c.dial(12, 11, 2, 200, needle=CYAN)
    c.tag(10, 2, 14, 3, BLUE, "#a0c8e8")


def _foundry_back(c):
    c.chassis("bedrock_foundry_back")
    # 两个圆形排烟口（内部余火）
    for (cx, cy) in ((4, 4), (11, 4)):
        for y in range(1, 8):
            for x in range(1, 15):
                d = math.hypot(x - cx, y - cy)
                if 1.6 < d <= 2.5:
                    c.px(x, y, "#6a7078")
                elif d <= 1.6:
                    c.px(x, y, ORANGE if d <= 1.0 else "#3a2418")
    # 下部大百叶通风 + 热气透出
    c.plate(2, 8, 13, 13, "dark", "frameLo")
    c.vent(3, 9, 12, 12, horizontal=True)
    c.vline(7, 9, 12, "frameLo")
    c.px(4, 9, ORANGE)
    c.px(5, 10, "#c04a32")


def _foundry_bottom(c):
    c.chassis("bedrock_foundry_bottom")
    # 耐火基座：红褐耐火砖 + 错缝砖缝 + 灼热裂纹 + 四角黄铜座
    c.box(2, 2, 13, 13, "#5a3a30", "edge")
    for my in (5, 8, 11):
        c.hline(3, 12, my, "#2a1a16")
    c.vline(6, 3, 4, "#2a1a16")
    c.vline(10, 3, 4, "#2a1a16")
    c.vline(4, 6, 7, "#2a1a16")
    c.vline(8, 6, 7, "#2a1a16")
    c.vline(11, 6, 7, "#2a1a16")
    c.vline(5, 9, 10, "#2a1a16")
    c.vline(9, 9, 10, "#2a1a16")
    c.vline(7, 12, 12, "#2a1a16")
    # 砖面高光
    c.px(4, 3, "#7a4a3c")
    c.px(8, 3, "#7a4a3c")
    c.px(6, 6, "#7a4a3c")
    c.px(9, 9, "#7a4a3c")
    c.px(4, 12, "#7a4a3c")
    # 灼热裂纹
    c.px(7, 4, ORANGE)
    c.px(8, 7, GOLD)
    c.px(9, 10, ORANGE)
    c.px(10, 11, "#c05a20")
    c.px(4, 9, ORANGE_D)
    c.px(11, 4, ORANGE_D)
    c.px(5, 12, "#c05a20")
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


# ══════════════════════════════════════════════════════════════════════════
# 6. spatial_compressor 空间压缩工厂
# ══════════════════════════════════════════════════════════════════════════
def _spatial_front(c):
    c.chassis("spatial_compressor_front")
    # 空间扭曲观察窗（5×7 内景）：青/紫同心畸变环 + 中央受压缩钢块
    c.win(1, 2, 9, 12)
    rows = [
        (4, [None, CYAN_D, CYAN, CYAN_D, None]),
        (5, [CYAN_D, CYAN, ARC, CYAN, CYAN_D]),
        (6, [CYAN, "#b0b8c0", WHITE, STEEL_M, CYAN]),
        (7, [VIOLET, STEEL_M, WHITE, STEEL_LO, VIOLET]),
        (8, [CYAN, STEEL_LO, "#4a5058", "#3a4048", CYAN]),
        (9, [CYAN_D, CYAN, VIOLET, CYAN, CYAN_D]),
        (10, [None, CYAN_D, CYAN, CYAN_D, None]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            if col is not None:
                c.px(3 + i, y, col)
    # 稳定度表
    c.dial(12, 4, 2, 15, needle=CYAN)
    # 约束线圈（双柱：铜绕组 + 等离子缝）
    for cx in (10, 13):
        c.rect(cx, 7, cx + 1, 12, "dark")
        for yy in (7, 9, 11):
            c.hline(cx, cx + 1, yy, COPPER)
            c.px(cx, yy, COPPER_HI)
            c.px(cx + 1, yy, COPPER_LO)
        c.px(cx, 8, PLASMA)
        c.px(cx + 1, 10, PLASMA)
        c.px(cx, 12, ARC)
    # 底部警示条
    c.hazard(1, 13, 9, 13)


def _spatial_top(c):
    c.chassis("spatial_compressor_top")
    # 俯视场发生器：暗蓝面板 + 菱形（曼哈顿距离）场环 + 角发射极
    c.box(2, 2, 13, 13, "#121a22", "frameLo")
    for y in range(3, 13):
        for x in range(3, 13):
            m = abs(x - 7.5) + abs(y - 7.5)
            if m >= 8:
                c.px(x, y, "brass")
            elif m >= 6:
                c.px(x, y, CYAN_D)
            elif m >= 4:
                c.px(x, y, CYAN)
            elif m >= 2:
                c.px(x, y, PLASMA)
            else:
                c.px(x, y, GOLD)
    c.px(7, 7, WHITE)
    c.px(8, 8, ARC)


def _spatial_side(c):
    c.chassis("spatial_compressor_side")
    # 左侧超导约束环：铜绕组环 + 等离子内环 + 白色弧核
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 5, y - 8)
            if 3.3 <= d <= 4.4:
                c.px(x, y, COPPER if (x + y) % 2 == 0 else "#a05a28")
            elif d <= 2.2:
                if d <= 1.0:
                    c.px(x, y, ARC)
                elif d <= 1.6:
                    c.px(x, y, PLASMA)
                else:
                    c.px(x, y, "#101820")
            elif d <= 3.25:
                c.px(x, y, "#101820")
    # 右侧动力母排（粗铜排）+ 夹箍 + 引线
    c.pipe_v(12, 1, 14, "copper")
    c.hline(11, 14, 4, "brass")
    c.hline(11, 14, 10, "brass")
    c.px(11, 4, "brassHi")
    c.px(11, 10, "brassHi")
    c.px(13, 6, ARC)
    c.px(13, 13, ARC)
    c.hline(9, 11, 8, "brass")
    c.px(10, 8, "brassHi")


def _spatial_back(c):
    c.chassis("spatial_compressor_back")
    # 顶部警示条 + 上部横百叶
    c.hazard(2, 2, 13, 2)
    c.plate(2, 3, 13, 6, "dark", "frameLo")
    c.vent(3, 4, 12, 5, horizontal=True)
    c.vline(6, 4, 5, "frameLo")
    c.vline(9, 4, 5, "frameLo")
    # 左右竖向小百叶
    for y in range(7, 14):
        col = "dark" if (y - 7) % 2 == 0 else "seam"
        c.hline(2, 4, y, col)
        c.hline(11, 13, y, col)
    # 中央三针电源口
    for y in range(4, 14):
        for x in range(4, 12):
            d = math.hypot(x - 7.5, y - 10)
            if 2.3 < d <= 3.1:
                c.px(x, y, "brass")
            elif d <= 2.3:
                c.px(x, y, "dark")
    c.px(7, 9, GOLD)
    c.px(8, 9, GOLD)
    c.px(7, 11, GOLD)
    c.px(7, 9, WHITE)


def _spatial_bottom(c):
    c.chassis("spatial_compressor_bottom")
    # 重力锚座：暗底 + 重型锚环 + 向下重力箭头 + 四角黄铜锚爪
    c.box(2, 2, 13, 13, "#141a20", "edge")
    for y in range(3, 13):
        for x in range(3, 13):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.2 <= d <= 5.2:
                c.px(x, y, "#4a5560")
            elif d <= 4.2:
                c.px(x, y, "#0e1218")
    c.rect(7, 4, 8, 8, "#8a929a")
    c.px(7, 4, STEEL_HI)
    c.hline(5, 10, 9, "#8a929a")
    c.hline(6, 9, 10, "#8a929a")
    c.hline(7, 8, 11, "#8a929a")
    c.px(7, 11, ARC)
    c.px(8, 11, ARC)
    c.px(4, 4, ARC)
    c.px(11, 11, ARC)
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


# ══════════════════════════════════════════════════════════════════════════
# 7. thermal_power_unit 火力发电机组（1970s 电厂控制台）
# ══════════════════════════════════════════════════════════════════════════
def _thermal_front(c):
    c.chassis("thermal_power_unit_front")
    # 锅炉火窗（4×6 内景）：炉排 + 橙红火焰
    c.win(1, 2, 8, 11)
    BG = "#1a1210"
    rows = [
        (4, [BG, "#a04f1e", BG, BG]),
        (5, [BG, ORANGE, "#c04a32", BG]),
        (6, ["#c04a32", GOLD, ORANGE, "#a04f1e"]),
        (7, [ORANGE, GOLD, GOLD, ORANGE]),
        (8, [ORANGE, GOLD, ORANGE, ORANGE]),
        (9, ["#5a6068", "#c04a32", "#a04f1e", "#5a6068"]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            c.px(3 + i, y, col)
    # 蒸汽压力表（红针）+ 灯 + 功率表（黄针）
    c.dial(12, 4, 2, 100, needle=RED)
    c.leds(11, 8, [GREEN, AMBER], block=1)
    c.dial(12, 11, 2, 60, needle=AMBER)
    # 底部加煤门（把手）
    c.rect(2, 12, 7, 13, "#2e2218")
    c.hline(2, 7, 12, "brassLo")
    c.px(3, 12, "brassHi")
    c.hline(4, 5, 13, "brass")
    c.px(2, 13, "#4a3520")
    c.px(7, 13, "#4a3520")


def _thermal_top(c):
    c.chassis("thermal_power_unit_top")
    # 砖砌烟囱（俯视圆筒）+ 中心余火
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 5, y - 5)
            if d <= 1.5:
                c.px(x, y, "#100c0a")
            elif d <= 2.3:
                c.px(x, y, "#3a2a22")
            elif d <= 3.2:
                c.px(x, y, "#a0503a" if (x + y) % 2 == 0 else "#7a3a2a")
    c.px(5, 5, "#c04a32")
    # 蒸汽管：竖管 + 横管 + 黄铜箍
    c.pipe_v(10, 3, 10, "steel")
    c.pipe_h(11, 1, 14, "steel")
    c.hline(10, 12, 3, "brass")
    c.px(10, 3, "brassHi")
    c.px(12, 13, "brassLo")
    # 阀门手轮 + 蒸汽
    c.knob(2, 10, pointer=0)
    c.px(6, 10, "#c0c8d0")
    c.px(7, 9, "#9aa2aa")


def _thermal_side(c):
    c.chassis("thermal_power_unit_side")
    # 煤斗（左上漏斗 + 煤块）
    c.hline(1, 6, 2, "#9aa2aa")
    c.px(1, 2, "#c0c8d0")
    c.px(6, 2, "#5a6068")
    for y in (3, 4):
        c.px(1, y, "#8a929a")
        c.px(6, y, "#5a6068")
        c.hline(2, 5, y, "#0c0c0c")
    for y in (5, 6):
        c.px(2, y, "#8a929a")
        c.px(5, y, "#5a6068")
        c.hline(3, 4, y, "#0c0c0c")
    c.px(2, 3, "#4a4a50")
    c.px(5, 3, "#2a2a30")
    c.px(3, 4, "#4a4a50")
    c.px(5, 4, "#2a2a30")
    c.px(4, 5, "#3a3a40")
    c.px(3, 6, "#2a2a30")
    # 螺旋给煤机（横向煤槽 + 螺旋叶 + 煤粒）
    c.hline(2, 9, 7, "#4a5058")
    c.hline(2, 9, 8, "#151515")
    for sx in (4, 6, 8):
        c.px(sx, 7, "#8a929a")
    for sx in (3, 5, 7):
        c.px(sx, 8, "#3a3a40")
    # 汽轮机壳（右下大圆 + 黄铜叶片 + 轮毂）
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 11, y - 10)
            if 2.5 <= d <= 3.3:
                c.px(x, y, "#7a828a")
            elif d <= 2.4:
                if d <= 0.8:
                    c.px(x, y, "brassHi")
                elif d <= 1.2:
                    c.px(x, y, "#3a4048")
                else:
                    deg = math.degrees(math.atan2(y - 10, x - 11))
                    sec = int(((deg + 360.0) % 360.0) // 45.0)
                    c.px(x, y, "brass" if sec % 2 == 0 else "#1c2026")


def _thermal_back(c):
    c.chassis("thermal_power_unit_back")
    # 左上排烟竖管（烟灰痕迹）
    c.pipe_v(2, 1, 9, "steel")
    c.hline(2, 4, 9, "brass")
    c.px(2, 9, "brassHi")
    c.px(3, 3, "#141414")
    c.px(3, 6, "#141414")
    c.px(2, 5, "#141414")
    # 右上大百叶通风
    c.plate(6, 2, 13, 10, "dark", "frameLo")
    c.vent(7, 3, 12, 9, horizontal=True)
    # 底部清灰门 + 把手
    c.box(3, 11, 12, 13, "#2e2218", "frameLo")
    c.px(7, 12, "brass")
    c.px(8, 12, "brass")
    c.px(3, 12, "brassLo")
    c.px(12, 12, "brassLo")


def _thermal_bottom(c):
    c.chassis("thermal_power_unit_bottom")
    # 灰坑栅：灰床 + 灰烬斑点 + 炉渣余烬 + 三道钢格栅条
    c.box(2, 2, 13, 13, "#241e1c", "edge")
    c.rect(3, 3, 12, 12, "#3a3432")
    for (ax, ay, ac) in ((4, 4, "#5a5450"), (8, 3, "#4a4442"), (11, 5, "#5a5450"),
                         (5, 8, "#4a4442"), (9, 11, "#5a5450"), (4, 12, "#4a4442"),
                         (11, 11, "#5a5450")):
        c.px(ax, ay, ac)
    for (ex, ey, ec) in ((5, 4, "#c04a32"), (6, 5, ORANGE), (5, 9, ORANGE_D),
                         (6, 10, "#c04a32"), (9, 5, "#c04a32"), (10, 6, ORANGE_D),
                         (9, 11, ORANGE), (10, 12, "#c04a32")):
        c.px(ex, ey, ec)
    for bx in (3, 7, 11):
        c.rect(bx, 3, bx + 1, 12, "#5a6068")
        c.vline(bx, 3, 12, "#8a929a")
        c.vline(bx + 1, 3, 12, "#3a4048")
    c.hline(3, 12, 7, "#6a7078")
    c.px(3, 7, "#8a929a")
    c.px(12, 7, "#3a4048")


# ══════════════════════════════════════════════════════════════════════════
# 8. fuel_cell_plant 氢氧燃料电池发电机组
# ══════════════════════════════════════════════════════════════════════════
def _fuel_front(c):
    c.chassis("fuel_cell_plant_front")
    # 电堆观察窗（4×6 内景）：双极板叠层 + 蓝/青水珠通道
    c.win(1, 2, 8, 11)
    rows = [
        (4, ["#5a6068", "#8a929a", "#8a929a", "#5a6068"]),
        (5, [GREEN_D, BLUE, CYAN, "#2a2f36"]),
        (6, ["#5a6068", "#8a929a", "#8a929a", "#5a6068"]),
        (7, ["#2a2f36", CYAN, BLUE, GREEN_D]),
        (8, ["#5a6068", "#8a929a", "#8a929a", "#5a6068"]),
        (9, ["#1e7a3e", BLUE, CYAN, BLUE]),
    ]
    for y, cols in rows:
        for i, col in enumerate(cols):
            c.px(3 + i, y, col)
    # 电压表（绿针）
    c.dial(12, 4, 2, 300, needle=GREEN)
    # H2（绿）/ O2（蓝）管接口
    c.rect(10, 7, 11, 8, GREEN)
    c.px(10, 7, WHITE)
    c.px(11, 8, GREEN_D)
    c.rect(13, 7, 14, 8, BLUE)
    c.px(13, 7, WHITE)
    c.px(14, 8, "#235a8e")
    # 电流表（黄针）
    c.dial(12, 11, 2, 70, needle=AMBER)
    # 底部 H2/O2 双色标
    c.rect(2, 12, 4, 13, GREEN)
    c.hline(2, 4, 12, WHITE)
    c.px(4, 13, GREEN_D)
    c.rect(5, 12, 7, 13, BLUE)
    c.hline(5, 7, 12, WHITE)
    c.px(7, 13, "#235a8e")


def _fuel_top(c):
    c.chassis("fuel_cell_plant_top")
    # 俯视排汽/水帽：黄铜圆顶 + 暗色排汽槽 + 蓝水芯 + 外围水冷环
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 5.6:
                continue
            if d > 4.8:
                c.px(x, y, "#141a20")
            elif d > 4.0:
                c.px(x, y, BLUE if (x + y) % 2 == 0 else "#235a8e")
            elif d > 2.8:
                if x + y < 14:
                    c.px(x, y, "brassHi")
                elif x + y > 16:
                    c.px(x, y, "brassLo")
                else:
                    c.px(x, y, "brass")
            elif d > 1.6:
                if 6 <= x <= 9 and 6 <= y <= 9:
                    c.px(x, y, "#1c2026")
                else:
                    c.px(x, y, "#3a4048")
            else:
                c.px(x, y, BLUE)
    c.px(7, 7, CYAN)
    c.px(8, 7, CYAN)
    c.px(7, 8, CYAN)
    c.px(8, 8, WHITE)
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


def _fuel_side(c):
    c.chassis("fuel_cell_plant_side")
    # 氢气总管（绿，上）
    c.hline(1, 14, 2, "#7fe08a")
    c.hline(1, 14, 3, GREEN)
    c.hline(1, 14, 4, GREEN_D)
    # 氧气总管（蓝，下）
    c.hline(1, 14, 9, "#8ac0e8")
    c.hline(1, 14, 10, BLUE)
    c.hline(1, 14, 11, "#235a8e")
    # 黄铜法兰
    for fx in (5, 10):
        c.vline(fx, 2, 4, "brass")
        c.vline(fx, 9, 11, "brass")
        c.px(fx, 2, "brassHi")
        c.px(fx, 9, "brassHi")
    # 两路阀门手轮 + 中间压力表
    c.knob(2, 5, pointer=90)
    c.dial(7, 6, 2, 45, needle=GREEN)
    c.knob(11, 5, pointer=180)
    # 冷凝水滴 / 排水口
    c.rect(7, 12, 8, 13, "dark")
    c.px(7, 13, BLUE)
    c.px(8, 12, CYAN)
    c.px(4, 12, CYAN_D)
    c.px(11, 13, CYAN)


def _fuel_back(c):
    c.chassis("fuel_cell_plant_back")
    # 大字 H2O 铭牌
    c.plate(2, 2, 14, 9, "dark", "frameLo")
    c.readout(3, 3, "H2O", GREEN)
    c.px(4, 8, BLUE)
    c.px(5, 8, CYAN)
    c.px(8, 8, BLUE)
    c.px(9, 8, BLUE)
    c.px(11, 8, CYAN)
    c.px(12, 8, BLUE)
    # 下部百叶通风
    c.plate(2, 10, 13, 13, "dark", "frameLo")
    c.vent(3, 11, 12, 12, horizontal=True)
    c.vline(7, 11, 12, "frameLo")
    c.vline(10, 11, 12, "frameLo")


def _fuel_bottom(c):
    c.chassis("fuel_cell_plant_bottom")
    # 冷凝水排口：黄铜排水环 + 蓝/青涟漪 + 暗色排水孔 + 四角排水阀座
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.4 <= d <= 5.5:
                if x + y < 15:
                    c.px(x, y, "brassHi")
                elif x + y > 16:
                    c.px(x, y, "brassLo")
                else:
                    c.px(x, y, "brass")
            elif 3.3 < d <= 4.3:
                c.px(x, y, "#6aace8")
            elif 2.3 < d <= 3.3:
                c.px(x, y, BLUE)
            elif 1.4 < d <= 2.3:
                c.px(x, y, CYAN)
            elif d <= 1.4:
                c.px(x, y, "#0c1014")
    c.px(7, 7, "#07090c")
    c.px(8, 7, "#07090c")
    c.px(4, 4, "brassHi")
    c.px(11, 11, "brassLo")
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        _pad(c, fx, fy)


# ══════════════════════════════════════════════════════════════════════════
# 9. solar_pv_plant 太阳能光伏电站
# ══════════════════════════════════════════════════════════════════════════
def _solar_front(c):
    c.chassis("solar_pv_plant_front")
    # 光伏曲线屏（7×7 内景）：坐标轴 + 小太阳 + 辐照曲线（琥珀）+ 功率曲线（绿）
    c.crt(1, 2, 9, 10)
    c.hline(2, 8, 9, "#3a4650")
    c.vline(2, 3, 9, "#3a4650")
    # 小太阳
    c.px(4, 4, GOLD)
    c.px(3, 4, AMBER)
    c.px(5, 4, AMBER)
    c.px(4, 3, AMBER)
    c.px(4, 5, AMBER)
    # 辐照曲线（琥珀，拱形）
    for (cx, cy) in ((3, 8), (4, 7), (5, 6), (6, 5), (7, 6), (8, 7)):
        c.px(cx, cy, AMBER)
    # 功率曲线（绿，略低的拱形）
    for (cx, cy) in ((4, 8), (5, 7), (6, 6), (7, 7), (8, 8)):
        c.px(cx, cy, GREEN)
    # 辐照表
    c.dial(12, 4, 2, 80, needle=AMBER)
    # 状态灯排
    c.rect(10, 7, 14, 7, "dark")
    c.px(11, 7, GREEN)
    c.px(13, 7, AMBER)
    # 逆变器散热栅
    c.plate(10, 8, 14, 12, "dark", "frameLo")
    c.vent(11, 9, 13, 11, horizontal=True)
    # 底部蓝色铭牌
    c.tag(2, 11, 8, 12, BLUE, "#a0c8e8")


def _solar_top(c):
    c.chassis("solar_pv_plant_top")
    # 俯视太阳能电池板：黄铜边框 + 深蓝电池片 + 银栅线 + 太阳反光
    c.frame(1, 2, 14, 13, "brass")
    c.hline(1, 14, 2, "brassHi")
    c.vline(1, 2, 13, "brassHi")
    c.hline(1, 14, 13, "brassLo")
    c.vline(14, 2, 13, "brassLo")
    c.rect(2, 3, 13, 12, "#1b4278")
    for (hx, hy) in ((3, 4), (7, 4), (11, 4), (3, 9), (7, 9), (11, 9)):
        c.px(hx, hy, "#3a72b8")
        c.px(hx + 1, hy + 1, "#2a5a98")
    for gx in (5, 9):
        c.vline(gx, 3, 12, "#b8c0c8")
    c.hline(2, 13, 7, "#b8c0c8")
    c.px(3, 3, WHITE)
    c.px(4, 4, "#8ac0e8")
    c.px(12, 11, WHITE)
    c.px(11, 10, "#8ac0e8")
    c.px(6, 10, GOLD)
    c.px(7, 11, AMBER)


def _solar_side(c):
    c.chassis("solar_pv_plant_side")
    # 逆变器箱（左）+ 状态小屏 + 竖向散热鳍片
    c.box(2, 2, 8, 12, "frame", "edge")
    c.hline(2, 8, 2, "frameHi")
    c.vline(2, 2, 12, "frameHi")
    c.rect(3, 3, 7, 5, "dark")
    c.px(4, 4, GREEN)
    c.px(5, 4, GREEN)
    c.px(6, 4, AMBER)
    c.px(4, 5, CYAN_D)
    c.px(6, 5, CYAN_D)
    c.vent(3, 7, 7, 11, horizontal=False, dark_c="frameLo", hi_c="frameHi")
    # 直流电缆：红（+）/ 黑（-）+ 线卡 + 接线端子
    c.vline(10, 2, 13, RED)
    c.vline(11, 2, 13, RED_D)
    c.vline(13, 2, 13, "#3a4048")
    c.vline(14, 2, 13, "#181c20")
    c.rect(10, 2, 11, 2, "brass")
    c.rect(13, 2, 14, 2, "brass")
    for cy in (5, 10):
        c.hline(9, 14, cy, "frameLo")
        c.px(9, cy, "frameHi")


def _solar_back(c):
    c.chassis("solar_pv_plant_back")
    # 上部百叶通风
    c.plate(2, 2, 13, 6, "dark", "frameLo")
    c.vent(3, 3, 12, 5, horizontal=True)
    c.vline(6, 3, 5, "frameLo")
    c.vline(10, 3, 5, "frameLo")
    # 下部交流接线端：黄铜端子 + 红/蓝/绿出线 + 并网绿灯
    c.rect(2, 8, 13, 13, "#3a3f46")
    c.frame(2, 8, 13, 13, "frameLo")
    for (tx, col, dk) in ((3, RED, RED_D), (6, BLUE, "#235a8e"), (9, GREEN, GREEN_D)):
        c.rect(tx, 10, tx + 1, 11, "brass")
        c.px(tx, 10, "brassHi")
        c.px(tx + 1, 11, "brassLo")
        c.px(tx, 11, "brassLo")
        c.rect(tx, 12, tx + 1, 13, col)
        c.px(tx + 1, 13, dk)
    c.rect(11, 9, 12, 10, GREEN)
    c.px(11, 9, WHITE)


def _solar_bottom(c):
    c.chassis("solar_pv_plant_bottom")
    # 安装导轨（两道铝轨 + 安装槽孔）+ 支架脚 + 中央安装螺栓
    for ry in (4, 10):
        c.hline(2, 13, ry, "#b0b8c0")
        c.hline(2, 13, ry + 1, "#6a7078")
        for sx in (3, 6, 9, 12):
            c.px(sx, ry, "#3a4048")
            c.px(sx, ry + 1, "#3a4048")
    for sx in (2, 12):
        c.rect(sx, 6, sx + 1, 9, "#5a6068")
        c.vline(sx, 6, 9, "#8a929a")
        c.vline(sx + 1, 6, 9, "#3a4048")
    c.rect(7, 6, 8, 9, "#4a5058")
    c.rect(7, 7, 8, 8, "brass")
    c.px(7, 7, "brassHi")
    c.px(8, 8, "brassLo")


# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "aggregation_field": {
        "desc": "超固态物质聚合场中控台：以强场线圈约束并聚合超固态奇异物质。",
        "front": _agg_front, "side": _agg_side, "top": _agg_top,
        "back": _agg_back, "bottom": _agg_bottom,
    },
    "molecular_reassembler": {
        "desc": "分子重组仪中控台：按分子结构屏设定在重组腔中把进料逐级重排。",
        "front": _mol_front, "side": _mol_side, "top": _mol_top,
        "back": _mol_back, "bottom": _mol_bottom,
    },
    "void_distillation_tower": {
        "desc": "虚空蒸馏塔中控台：抽取虚空介质经塔板逐级分馏出紫色奇异馏分。",
        "front": _void_front, "side": _void_side, "top": _void_top,
        "back": _void_back, "bottom": _void_bottom,
    },
    "bedrock_forge": {
        "desc": "基岩合金锻造台中控台：炉膛高温加热并用重锤锻打基岩合金坯。",
        "front": _forge_front, "side": _forge_side, "top": _forge_top,
        "back": _forge_back, "bottom": _forge_bottom,
    },
    "bedrock_foundry": {
        "desc": "基岩合金熔铸炉中控台：超高温熔化基岩合金并经浇口浇铸成型。",
        "front": _foundry_front, "side": _foundry_side, "top": _foundry_top,
        "back": _foundry_back, "bottom": _foundry_bottom,
    },
    "spatial_compressor": {
        "desc": "空间压缩工厂中控台：折叠局部空间把物资压入压缩奇点。",
        "front": _spatial_front, "side": _spatial_side, "top": _spatial_top,
        "back": _spatial_back, "bottom": _spatial_bottom,
    },
    "thermal_power_unit": {
        "desc": "火力发电机组中控台：燃煤锅炉产生蒸汽驱动汽轮发电机组发电。",
        "front": _thermal_front, "side": _thermal_side, "top": _thermal_top,
        "back": _thermal_back, "bottom": _thermal_bottom,
    },
    "fuel_cell_plant": {
        "desc": "氢氧燃料电池发电机组中控台：氢氧电堆直接发电并生成水。",
        "front": _fuel_front, "side": _fuel_side, "top": _fuel_top,
        "back": _fuel_back, "bottom": _fuel_bottom,
    },
    "solar_pv_plant": {
        "desc": "太阳能光伏电站中控台：光伏阵列经逆变器把日光转为交流电并网。",
        "front": _solar_front, "side": _solar_side, "top": _solar_top,
        "back": _solar_back, "bottom": _solar_bottom,
    },
}
