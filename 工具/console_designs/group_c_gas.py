# -*- coding: utf-8 -*-
"""C 组中控台逐像素贴图：气体处理 8 台 + 板框压滤 1 台（共 9 台）。

每台机器 front/side/top/back/bottom 五面各自独立逐像素绘制：
  · 机壳 / 面板 / 黄铜 / 凹槽等结构用 palette token（随 neutral/clean/steel 变色）；
  · 玻璃内景、表盘指针、指示灯、液体、管道、读数等图案用字面色；
  · 本文件自定义的字面色逐通道均 ≤ 238（亮部经 console_term_lib.clamp_hex 收敛）。
"""
from console_term_lib import *

# ── 本组局部字面色（逐通道 ≤ 238）───────────────────────────────────────────
_GLASS = "#0b1118"          # 观察窗玻璃底
_GLASS_B = "#0a0f16"        # 深色玻璃底
_FURNACE = "#150c08"        # 炉膛暗底
_FROST = "#d6e6e8"          # 冷霜
_FROST_D = "#9fc4d8"        # 冷霜暗部
_LO2 = "#2a6fc4"            # 液氧
_LO2_HI = "#5aa8e8"         # 液氧亮面 / 气泡
_FROST_B = "#8fd0e8"        # 气泡亮青
_FLAME = "#c85a28"          # 火焰暗橙
_FLAME_HI = "#e8b040"       # 火焰亮黄
_BRICK = "#8a4630"          # 耐火砖
_BRICK_HI = "#a85a3a"
_MORTAR = "#3a1f16"         # 砖缝
_CERAMIC = "#d2c2a6"        # 陶瓷伞裙
_CERAMIC_HI = "#e6dcc6"
_CERAMIC_LO = "#94826a"
_CAT = "#7a8a3a"            # 合成触媒粒
_CAT_D = "#4e5a26"
_NH3 = "#3fc46a"            # 液氨
_NH3_D = "#1e7a3e"
_NH3_HI = "#8ae6a8"
_HVY = "#e8c040"            # 高压警示黄
_CAKE = "#9a6436"           # 滤饼
_CAKE_D = "#6a4222"
_CAKE_HI = "#b8804a"
_SLURRY = "#8a6a4a"         # 矿浆
_SLURRY_HI = "#c09a78"
_VIO = "#9a7be0"            # 前驱体液紫
_VIO_D = "#6a58a8"
_VIO_HI = "#c4b0e8"
_ARC_B = "#c8bce0"          # 辉光高亮(浅紫白)
_CYAN_B = "#a8e0e8"
_STEAM = "#bfe4ee"          # 蒸汽

GREEN_P = ("#74d48c", GREEN, GREEN_D)
BLUE_P = ("#6aace8", BLUE, "#235a8e")
ORANGE_P = ("#e89a5a", ORANGE, ORANGE_D)


def _pipe3h(c, y, x0, x1, hi, mid, lo):
    """3px 粗水平彩管（自定颜色）。"""
    c.hline(x0, x1, y, hi)
    c.hline(x0, x1, y + 1, mid)
    c.hline(x0, x1, y + 2, lo)


def _pipe3v(c, x, y0, y1, hi, mid, lo):
    """3px 粗竖直彩管（自定颜色）。"""
    c.vline(x, y0, y1, hi)
    c.vline(x + 1, y0, y1, mid)
    c.vline(x + 2, y0, y1, lo)


# ══════════════════════════════════════════════════════════════════════════
# 1. cryo_air_tower —— 深冷空分塔
# ══════════════════════════════════════════════════════════════════════════
def _cryo_front(c):
    c.chassis("cryo_front")
    # 深冷塔剖面观察窗（多层塔板 + 冷霜 + 液氧池 + 上升气泡）
    c.win(1, 1, 9, 12, rim="brass", gasket="dark", glass=_GLASS_B)
    c.rect(3, 3, 7, 10, _GLASS_B)
    # 塔顶蒸汽空间冷雾
    c.px(4, 3, _FROST_D); c.px(6, 3, _FROST_D)
    # 第 1 层塔板 y=4（右降液管）
    c.hline(3, 7, 4, STEEL_M)
    c.px(4, 4, STEEL_HI); c.px(6, 4, STEEL_HI); c.px(3, 4, _FROST)
    c.vline(7, 5, 5, STEEL_LO)
    c.px(4, 5, _FROST_D); c.px(6, 5, _FROST_D)
    # 第 2 层塔板 y=6（左降液管）
    c.hline(3, 7, 6, STEEL_M)
    c.px(4, 6, STEEL_HI); c.px(6, 6, STEEL_HI); c.px(7, 6, _FROST)
    c.vline(3, 7, 7, STEEL_LO)
    c.px(5, 7, _FROST_D)
    # 液氧池 y=8..10 + 上升气泡
    c.rect(3, 8, 7, 10, _LO2)
    c.hline(3, 7, 8, _LO2_HI)
    c.px(4, 9, _FROST_B); c.px(6, 9, _FROST_B); c.px(5, 10, _FROST_B)
    # 窗框挂霜
    c.px(1, 12, _FROST); c.px(2, 12, _FROST_D); c.px(1, 11, _FROST_D)
    c.px(9, 1, _FROST); c.px(8, 1, _FROST_D)
    # 低温温度表（指针偏左）
    c.dial(12, 4, 2, 290, face="#10171d", rim="brass", needle=CYAN, ticks=CYAN_D)
    # 低温色标牌
    c.rect(11, 7, 13, 8, CYAN_D)
    c.hline(11, 13, 7, CYAN)
    # 冷媒管（右侧竖下）+ 结霜
    _pipe3v(c, 11, 9, 13, "#6aace8", BLUE, "#235a8e")
    c.hline(10, 13, 9, "frameLo"); c.px(10, 9, "frameHi")
    c.px(11, 11, _FROST); c.px(12, 11, _FROST_D); c.px(13, 11, _FROST_D)


def _cryo_side(c):
    c.chassis("cryo_side")
    # 双立管：液氧冷管(蓝) + 冷媒管(铜)
    _pipe3v(c, 4, 2, 13, "#6aace8", BLUE, "#235a8e")
    _pipe3v(c, 9, 2, 13, COPPER_HI, COPPER, COPPER_LO)
    # 法兰
    for fy in (3, 12):
        c.hline(3, 7, fy, "frameHi"); c.px(3, fy, "frameLo"); c.px(7, fy, "frameLo")
        c.hline(8, 12, fy, "frameHi"); c.px(8, fy, "frameLo"); c.px(12, fy, "frameLo")
    # 管间支架
    c.px(7, 8, "frameLo"); c.px(8, 8, "frameLo")
    # 两道结霜环（横跨双管）
    for fy in (6, 10):
        c.hline(3, 12, fy, _FROST)
        c.px(3, fy + 1, _FROST_D); c.px(6, fy + 1, _FROST_D)
        c.px(8, fy + 1, _FROST_D); c.px(12, fy + 1, _FROST_D)
    c.px(2, 5, _FROST_D); c.px(13, 9, _FROST_D); c.px(2, 11, _FROST_D)


def _cryo_top(c):
    c.chassis("cryo_top")
    # 塔顶冷凝帽：同心圆盖 + 翅片 + 螺栓
    for y in range(2, 15):
        for x in range(2, 15):
            d = math.hypot(x - 8, y - 8)
            if d <= 5.7:
                c.px(x, y, "frameLo")
            if d <= 5.1:
                c.px(x, y, "frame")
            if d <= 4.0:
                c.px(x, y, "dark")
    # 冷凝翅片（十字 + 对角）
    for i in range(-3, 4):
        c.px(8 + i, 8, "frameLo")
        c.px(8, 8 + i, "frameLo")
    for i in range(-2, 3):
        c.px(8 + i, 8 + i, "frameLo")
        c.px(8 + i, 8 - i, "frameLo")
    # 中心集气毂
    c.rect(7, 7, 8, 8, "brass")
    c.px(7, 7, "brassHi"); c.px(8, 8, "brassLo")
    # 法兰螺栓
    for (bx, by) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.px(bx, by, "brassHi"); c.px(bx + 1, by + 1, "brassLo")
    # 左上放空口 + 冷雾
    c.rect(2, 2, 3, 3, "frameLo")
    c.px(2, 2, "frameHi"); c.px(3, 3, "dark")
    c.px(2, 1, _FROST); c.px(3, 1, _FROST_D); c.px(4, 2, _FROST_D)


def _cryo_back(c):
    c.chassis("cryo_back")
    # 真空绝热夹套斜纹带（顶部）
    for x in range(2, 14):
        c.px(x, 2, "frameLo" if x % 2 else _FROST_D)
    # 通风百叶
    c.box(2, 3, 13, 9, "dark", "frameLo")
    c.px(2, 3, "frameHi"); c.px(3, 3, "frameHi")
    for y in (4, 6, 8):
        c.hline(3, 12, y, "frame")
    for y in (5, 7):
        c.hline(3, 12, y, "seam")
    # 下部冷箱黄铜铭牌 + 液氧蓝识别条
    c.rect(3, 10, 12, 13, "brass")
    c.frame(3, 10, 12, 13, "brassLo")
    c.hline(4, 11, 11, "brassHi")
    c.hline(5, 10, 12, _LO2)
    c.px(4, 12, _LO2_HI); c.px(11, 12, _LO2_HI)
    c.px(11, 11, "brassLo"); c.px(12, 13, "rivet")


def _cryo_bottom(c):
    c.chassis("cryo_bottom")
    # 冷箱底座：上下两根重型钢梁 + 地脚螺栓
    for by in (2, 11):
        c.rect(2, by, 13, by + 2, "frameLo")
        c.hline(2, 13, by, "frameHi")
        c.hline(2, 13, by + 2, "dark")
        for bx in (3, 7, 11):
            c.px(bx, by + 1, "brassHi"); c.px(bx + 1, by + 1, "brassLo")
    # 侧向连接板
    c.vline(2, 5, 10, "frameLo"); c.vline(13, 5, 10, "frameLo")
    # 中央排水口（黄铜口 + 黑孔 + 液氧滴）
    for y in range(5, 12):
        for x in range(4, 12):
            d = math.hypot(x - 8, y - 8)
            if d <= 2.6:
                c.px(x, y, "brassLo")
            if d <= 1.9:
                c.px(x, y, "dark")
    c.px(7, 7, "brassHi")
    c.px(8, 8, _LO2); c.px(8, 9, _LO2_HI)
    # 排水口周围冷霜
    c.px(5, 6, _FROST); c.px(11, 7, _FROST_D)
    c.px(10, 10, _FROST_D); c.px(6, 10, _FROST)


# ══════════════════════════════════════════════════════════════════════════
# 2. ammonia_synthesis_tower —— 合成氨塔
# ══════════════════════════════════════════════════════════════════════════
def _ammonia_front(c):
    c.chassis("ammonia_front")
    # 合成塔剖面观察窗（触媒层格栅 + 内件 + 液氨）
    c.win(1, 1, 9, 12, rim="brass", gasket="dark", glass=_GLASS_B)
    c.rect(3, 3, 7, 10, _GLASS_B)
    # 塔内衬筒
    c.vline(3, 3, 10, STEEL_LO); c.vline(7, 3, 10, STEEL_LO)
    # 顶部进气分布器
    c.hline(4, 6, 3, STEEL_M); c.px(5, 3, "brass"); c.px(4, 3, STEEL_HI)
    # 上触媒层（格栅 + 触媒粒）y=4..5
    c.px(4, 4, _CAT); c.px(5, 4, _CAT_D); c.px(6, 4, _CAT)
    c.px(4, 5, _CAT_D); c.px(5, 5, _CAT); c.px(6, 5, _CAT_D)
    # 支撑格栅 + 冷激气管 y=6
    c.hline(4, 6, 6, STEEL_M); c.px(5, 6, CYAN)
    # 下触媒层 y=7..8
    c.px(4, 7, _CAT_D); c.px(5, 7, _CAT); c.px(6, 7, _CAT_D)
    c.px(4, 8, _CAT); c.px(5, 8, _CAT_D); c.px(6, 8, _CAT)
    # 底部支撑 + 液氨池 y=9..10
    c.hline(4, 6, 9, STEEL_M); c.px(5, 9, _GLASS)
    c.px(4, 10, _NH3_D); c.px(5, 10, _NH3); c.px(6, 10, _NH3_HI)
    # 挂在窗框下沿的液氨滴
    c.px(5, 11, _NH3); c.px(4, 11, _NH3_D)
    # 高压表（指针偏右）
    c.dial(12, 4, 2, 70, face="#10171d", rim="brass", needle=RED, ticks="#5b6570")
    # 右侧蛇形换热盘管（铜）
    for ry in (7, 9, 11, 13):
        c.hline(10, 13, ry, COPPER)
        c.px(10, ry, COPPER_HI)
    c.px(13, 8, COPPER_HI); c.px(10, 10, COPPER_LO); c.px(13, 12, COPPER_HI)


def _ammonia_side(c):
    c.chassis("ammonia_side")
    # 大 S 形换热盘管（3px 粗铜管，三程 + 弯头）
    c.pipe_h(2, 2, 12, mat="copper")
    c.pipe_v(10, 4, 6, mat="copper")
    c.pipe_h(6, 2, 12, mat="copper")
    c.pipe_v(2, 8, 10, mat="copper")
    c.pipe_h(10, 2, 12, mat="copper")
    # 管夹
    for ry in (2, 6, 10):
        c.vline(5, ry, ry + 2, "frameLo"); c.px(5, ry, "frameHi")
        c.vline(8, ry, ry + 2, "frameLo"); c.px(8, ry, "frameHi")
    # 下程出口黄铜法兰
    c.vline(12, 10, 12, "brass"); c.px(12, 10, "brassHi"); c.px(12, 12, "brassLo")


def _ammonia_top(c):
    c.chassis("ammonia_top")
    # 塔帽：同心大法兰盖 + 加强筋 + 螺栓
    for y in range(2, 15):
        for x in range(2, 15):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 5.6:
                c.px(x, y, "frameLo")
            if d <= 4.8:
                c.px(x, y, "frame")
            if d <= 3.9:
                c.px(x, y, "dark")
    # 斜十字加强筋
    for i in range(-2, 3):
        c.px(7 + i, 7 + i, "frameLo"); c.px(8 + i, 7 - i, "frameLo")
    # 中心人孔盖
    c.rect(6, 6, 9, 9, "brass")
    c.frame(6, 6, 9, 9, "brassLo")
    c.px(6, 6, "brassHi"); c.px(7, 6, "brassHi"); c.px(6, 7, "brassHi")
    c.px(8, 8, "dark"); c.px(8, 7, "dark"); c.px(7, 8, "dark")
    # 法兰螺栓
    for (bx, by) in ((7, 2), (13, 7), (8, 13), (2, 8), (4, 4), (11, 4), (4, 11), (11, 11)):
        c.px(bx, by, "brassHi")
    # 右上放空阀 + 逸出氨气
    c.knob(12, 2, 135, base="brass", pointer_c="dark")
    c.px(11, 4, "brassLo"); c.px(11, 5, "brass")
    c.px(11, 2, _NH3_HI); c.px(11, 3, _NH3)


def _ammonia_back(c):
    c.chassis("ammonia_back")
    # 上部放空口（钢格栅百叶）+ 逸出氨气
    c.box(2, 2, 13, 5, "#0c1210", "frameLo")
    c.px(2, 2, "frameHi"); c.px(3, 2, "frameHi")
    c.hline(3, 12, 3, "frame")
    c.hline(3, 12, 4, "seam")
    c.px(4, 1, _NH3); c.px(5, 1, _NH3_HI)
    c.px(9, 1, _NH3_HI); c.px(10, 1, _NH3)
    # 下部黄铜铭牌 + 刻字 NH3
    c.box(1, 7, 14, 13, "brass", "brassLo")
    c.hline(2, 13, 8, "brassHi")
    c.readout(3, 8, "NH3", "dark")
    c.px(13, 12, "brassLo")


def _ammonia_bottom(c):
    c.chassis("ammonia_bottom")
    # 重型裙座：钢环 + 8 向加强筋 + 中心轴承座
    for y in range(2, 14):
        for x in range(2, 14):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 5.7:
                c.px(x, y, "frameLo")
            if d <= 4.9:
                c.px(x, y, "frame")
            if d <= 4.3:
                c.px(x, y, "dark")
    for i in range(-3, 4):
        for (rx, ry) in ((7 + i, 7), (8 + i, 8), (7, 7 + i), (8, 8 + i),
                         (7 + i, 7 + i), (8 + i, 8 + i), (7 + i, 8 - i), (8 + i, 7 - i)):
            if math.hypot(rx - 7.5, ry - 7.5) <= 4.3:
                c.px(rx, ry, "frameLo")
    for y in range(4, 12):
        for x in range(4, 12):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 2.5:
                c.px(x, y, "brassLo")
            if d <= 1.6:
                c.px(x, y, "dark")
    c.px(6, 6, "brassHi"); c.px(5, 7, "brass")
    # 四角地脚螺栓（钢）
    for (bx, by) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.px(bx, by, STEEL_HI); c.px(bx + 1, by, STEEL_M)
        c.px(bx, by + 1, STEEL_M); c.px(bx + 1, by + 1, STEEL_LO)


# ══════════════════════════════════════════════════════════════════════════
# 3. steam_reformer —— 蒸汽重整炉
# ══════════════════════════════════════════════════════════════════════════
def _reformer_front(c):
    c.chassis("reformer_front")
    # 重整炉膛观察窗（一排竖炉管 + 橙黄火焰）
    c.win(1, 2, 9, 12, rim="brass", gasket="dark", glass=_FURNACE)
    c.rect(3, 4, 7, 10, _FURNACE)
    # 顶部集气 header
    c.hline(3, 7, 4, STEEL_LO); c.px(5, 4, "brassLo")
    # 3 根竖直炉管 x=3,5,7
    for tx in (3, 5, 7):
        c.vline(tx, 5, 7, STEEL_M)
        c.px(tx, 5, STEEL_HI)
        c.px(tx, 8, "#c86a3a")
        c.vline(tx, 9, 10, "#b85a2e")
    # 管间火焰 (x=4,6)：底部烧嘴 → 火舌上舔
    for fx in (4, 6):
        c.px(fx, 10, ORANGE)
        c.px(fx, 9, _FLAME_HI)
        c.px(fx, 8, _FLAME_HI)
        c.px(fx, 7, _FLAME)
        c.px(fx, 6, _FLAME_HI)
        c.px(fx, 5, _FLAME)
    # 右上：炉温表（红针偏右=高温）
    c.dial(12, 4, 2, 85, face="#10171d", rim="brass", needle=RED, ticks="#5b6570")
    # 右下：蒸汽浮子流量计（竖玻璃管 + 黄铜浮子 + 蒸汽柱）
    c.box(10, 8, 13, 13, "dark", "frameLo")
    c.px(11, 12, _STEAM); c.px(12, 12, "#9fd0e0"); c.px(11, 11, _STEAM)
    c.hline(11, 12, 10, "brass"); c.px(11, 10, "brassHi")
    c.px(12, 10, "brassLo")
    c.px(10, 9, "frameHi"); c.px(10, 11, "frameHi"); c.px(10, 12, "frameLo")
    c.px(13, 9, "frameLo"); c.px(13, 11, "frameHi")


def _reformer_side(c):
    c.chassis("reformer_side")
    # 上部蒸汽主管（铜，3px）
    c.pipe_h(2, 2, 13, mat="copper")
    # 蒸汽闸阀阀体
    c.box(5, 4, 10, 7, "frameLo", "edge")
    c.rect(6, 5, 9, 6, "frame")
    c.px(5, 4, "brassHi"); c.px(10, 4, "brassHi")
    c.px(5, 7, "brassLo"); c.px(10, 7, "brassLo")
    # 阀杆（接入手轮）
    c.px(7, 7, "frameHi"); c.px(8, 7, "frameHi")
    # 红色大手轮（燃烧阀）
    for y in range(6, 14):
        for x in range(4, 12):
            d = math.hypot(x - 8, y - 10)
            if 2.4 <= d <= 3.6:
                c.px(x, y, RED)
            elif d < 2.4:
                c.px(x, y, "dark")
    # 轮辐 + 黄铜轮毂
    c.vline(7, 7, 13, RED_D); c.vline(8, 7, 13, RED_D)
    c.hline(5, 11, 9, RED_D); c.hline(5, 11, 10, RED_D)
    c.rect(7, 9, 8, 10, "brass")
    c.px(7, 9, "brassHi"); c.px(8, 10, "brassLo")
    # 右侧点火烧嘴
    c.rect(12, 6, 13, 8, "frameLo")
    c.px(12, 6, "frameHi"); c.px(13, 8, "dark")
    c.px(12, 5, _FLAME_HI); c.px(13, 5, _FLAME)


def _reformer_top(c):
    c.chassis("reformer_top")
    # 耐火砖烟道围框（错缝砖纹）
    for y in range(2, 14):
        for x in range(2, 14):
            row = (y - 2) // 3
            if (y - 2) % 3 == 2 or (x - 2 + row * 2) % 4 == 0:
                c.px(x, y, _MORTAR)
            else:
                c.px(x, y, _BRICK_HI if (x + row) % 5 == 0 else _BRICK)
    # 中央方形烟道口
    c.box(5, 5, 10, 10, "#0c0a09", "edge")
    # 十字格栅
    c.vline(7, 6, 9, "frameLo"); c.vline(8, 6, 9, "frameLo")
    c.hline(6, 9, 7, "frameLo"); c.hline(6, 9, 8, "frameLo")
    # 余烬与烟灰
    c.px(6, 6, ORANGE_D); c.px(9, 9, ORANGE_D)
    c.px(6, 9, "#4a3a30"); c.px(9, 6, "#4a3a30")
    # 四角钢压板螺栓
    for (bx, by) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.px(bx, by, "rivet")
        c.px(bx + (1 if bx < 8 else -1), by, "frameLo")


def _reformer_back(c):
    c.chassis("reformer_back")
    # 烟气管道：顶部横管 + 右侧下行弯头（钢）
    c.pipe_h(2, 2, 12, mat="steel")
    c.pipe_v(9, 4, 12, mat="steel")
    # 弯头法兰
    c.hline(8, 12, 5, "frameLo"); c.px(8, 5, "frameHi"); c.px(12, 5, "dark")
    # 左下方通风百叶
    c.box(2, 7, 7, 12, "dark", "frameLo")
    c.px(2, 7, "frameHi")
    for y in (8, 10):
        c.hline(3, 6, y, "frame")
    for y in (9, 11):
        c.hline(3, 6, y, "seam")
    # 管道烟灰痕
    c.px(10, 8, "#2e2a26"); c.px(11, 10, "#2e2a26")


def _reformer_bottom(c):
    c.chassis("reformer_bottom")
    # 满铺耐火砖基座（错缝砖纹）
    for y in range(2, 14):
        for x in range(2, 14):
            row = (y - 2) // 3
            if (y - 2) % 3 == 2 or (x - 2 + row * 2) % 4 == 0:
                c.px(x, y, _MORTAR)
            else:
                c.px(x, y, _BRICK_HI if (x + row) % 5 == 0 else _BRICK)
    # 四角钢压板 + 螺栓
    for (bx, by) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(bx, by, bx + 2, by + 2, "frameLo")
        c.hline(bx, bx + 2, by, "frameHi")
        c.px(bx + 1, by + 1, "rivet")
        c.px(bx + 2, by + 2, "dark")


# ══════════════════════════════════════════════════════════════════════════
# 4. ozone_generator —— 臭氧发生器
# ══════════════════════════════════════════════════════════════════════════
def _ozone_front(c):
    c.chassis("ozone_front")
    # 放电室观察窗（两电极 + 紫蓝电晕辉光 + 微泡）
    c.win(1, 1, 9, 10, rim="brass", gasket="dark", glass="#0a0c16")
    c.rect(3, 3, 7, 8, "#0a0c16")
    # 上电极 y=4
    c.hline(3, 7, 4, STEEL_M); c.px(3, 4, STEEL_HI); c.px(7, 4, STEEL_LO)
    # 电晕辉光带 y=5..6
    c.px(3, 5, PLASMA); c.px(4, 5, ARC); c.px(5, 5, _ARC_B)
    c.px(6, 5, ARC); c.px(7, 5, PLASMA)
    c.px(3, 6, "#3a3080"); c.px(4, 6, _VIO_HI); c.px(5, 6, ARC)
    c.px(6, 6, _VIO_HI); c.px(7, 6, "#3a3080")
    # 下电极 y=7
    c.hline(3, 7, 7, STEEL_M); c.px(3, 7, STEEL_LO); c.px(7, 7, STEEL_HI)
    # 臭氧微泡 y=3 与 y=8
    c.px(4, 3, _VIO_D); c.px(6, 3, ARC)
    c.px(3, 8, "#3a3080"); c.px(4, 8, ARC); c.px(6, 8, ARC); c.px(7, 8, "#3a3080")
    # 高压表（紫针偏右）
    c.dial(12, 4, 2, 75, face="#10171d", rim="brass", needle=PLASMA, ticks="#5b6570")
    # 臭氧辉光灯座
    c.rect(10, 7, 13, 10, "dark")
    c.px(11, 8, _ARC_B); c.px(12, 8, PLASMA)
    c.px(11, 9, PLASMA); c.px(12, 9, VIOLET)
    # 氧气流量计（水平条）+ 调节旋钮
    c.bar(2, 11, 11, 13, 0.65, CYAN)
    c.knob(12, 11, 90, base="brass", pointer_c="dark")


def _ozone_side(c):
    c.chassis("ozone_side")
    # 竖向冷却散热片
    c.rect(2, 2, 13, 9, "dark")
    for fx in (2, 4, 6, 8, 10, 12):
        c.vline(fx, 2, 9, "frame")
        c.px(fx, 2, "frameHi")
        c.px(fx, 9, "frameLo")
    c.hline(2, 13, 2, "frameHi")
    c.hline(2, 13, 9, "frameLo")
    # 氧气进管（蓝，3px）+ 黄铜活接
    c.pipe_h(11, 2, 13, mat="blue")
    c.vline(8, 11, 13, "brass")
    c.px(8, 11, "brassHi"); c.px(8, 13, "brassLo")
    c.px(4, 13, "frameLo"); c.px(5, 13, "frameLo")


def _ozone_top(c):
    c.chassis("ozone_top")
    # 高压套管（俯视）：同心陶瓷伞裙 + 中心黄铜接线柱
    for y in range(2, 14):
        for x in range(2, 14):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 1.4:
                c.px(x, y, "brassHi" if (x + y) <= 15 else "brass")
            elif d <= 2.8:
                c.px(x, y, _CERAMIC_HI if (x + y) < 14 else
                     (_CERAMIC_LO if (x + y) > 17 else _CERAMIC))
            elif d <= 3.4:
                c.px(x, y, "dark")
            elif d <= 4.7:
                c.px(x, y, _CERAMIC_HI if (x + y) < 13 else
                     (_CERAMIC_LO if (x + y) > 18 else _CERAMIC))
            elif d <= 5.2:
                c.px(x, y, "dark")
            elif d <= 6.2:
                c.px(x, y, _CERAMIC_HI if (x + y) < 12 else
                     (_CERAMIC_LO if (x + y) > 19 else _CERAMIC))
            elif d <= 6.5:
                c.px(x, y, _CERAMIC_LO)
    # 套管接线端子螺栓
    c.px(7, 7, "brass"); c.px(8, 8, "brassLo")
    # 角落高压电弧火花
    c.px(3, 2, "#6ad0e0"); c.px(12, 13, "#6ad0e0")


def _ozone_back(c):
    c.chassis("ozone_back")
    # 圆形排风扇：黄铜圈 + 深色风道 + 4 片弯叶
    cx, cy = 6, 8
    for y in range(2, 14):
        for x in range(1, 12):
            d = math.hypot(x - cx, y - cy)
            if d <= 5.0:
                c.px(x, y, "brassLo")
            if d <= 4.3:
                c.px(x, y, "dark")
    for k in range(4):
        ang = k * 90 + 20
        for rr in (1.6, 2.6, 3.5):
            bx = int(round(cx + math.cos(math.radians(ang + rr * 14)) * rr))
            by = int(round(cy + math.sin(math.radians(ang + rr * 14)) * rr))
            c.px(bx, by, STEEL_HI if rr < 3 else STEEL_M)
    c.px(6, 8, "brassHi"); c.px(5, 8, "brass"); c.px(6, 7, "brass")
    # 右上高压警示三角（红边黄底 + 深色闪电点）
    c.px(12, 2, RED)
    c.px(11, 3, RED); c.px(12, 3, _HVY); c.px(13, 3, RED)
    c.px(10, 4, RED); c.px(11, 4, _HVY); c.px(12, 4, "dark")
    c.px(13, 4, _HVY); c.px(14, 4, RED)
    # 红色高压指示灯
    c.rect(12, 9, 13, 10, RED)
    c.px(12, 9, "#e06a50"); c.px(13, 10, RED_D)


def _ozone_bottom(c):
    c.chassis("ozone_bottom")
    # 四角陶瓷绝缘脚 + 黄铜中心螺栓
    for (fx, fy) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(fx, fy, fx + 2, fy + 2, _CERAMIC_LO)
        c.hline(fx, fx + 2, fy, _CERAMIC)
        c.hline(fx, fx + 2, fy + 1, _CERAMIC_HI)
        c.hline(fx, fx + 2, fy + 2, _CERAMIC_LO)
        c.px(fx + 1, fy + 1, "brass")
        c.px(fx, fy, _CERAMIC_HI)
    # 中央接地铜排 + 接地端子
    c.hline(4, 11, 7, COPPER); c.hline(4, 11, 8, COPPER_LO)
    c.px(4, 7, COPPER_HI); c.px(11, 7, COPPER_HI)
    c.rect(7, 9, 8, 10, "frameLo")
    c.px(7, 9, "frameHi"); c.px(7, 10, "brass"); c.px(8, 10, "brassLo")
    # 绝缘脚斜撑
    c.line(3, 5, 4, 7, "frameLo"); c.line(12, 5, 11, 7, "frameLo")
    c.line(3, 10, 4, 8, "frameLo"); c.line(12, 10, 11, 8, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 5. cvd_furnace —— 气相沉积炉
# ══════════════════════════════════════════════════════════════════════════
def _cvd_front(c):
    c.chassis("cvd_front")
    # 反应腔观察窗（左）
    c.win(1, 1, 8, 10, rim="brass", gasket="dark", glass=_GLASS)
    c.rect(3, 3, 6, 8, _GLASS)
    # 顶部喷淋头 y=3
    c.hline(3, 6, 3, STEEL_LO)
    c.px(3, 3, STEEL_HI); c.px(4, 3, "dark"); c.px(5, 3, "dark"); c.px(6, 3, STEEL_M)
    # 气流线 y=4..5
    c.px(3, 4, CYAN_D); c.px(4, 4, CYAN); c.px(5, 4, "#245a6a"); c.px(6, 4, CYAN_D)
    c.px(3, 5, "#245a6a"); c.px(4, 5, CYAN); c.px(5, 5, _CYAN_B); c.px(6, 5, "#245a6a")
    # 加热晶圆 y=6（沉积膜紫/青光泽）
    c.px(3, 6, _VIO_HI); c.px(4, 6, ARC); c.px(5, 6, _ARC_B); c.px(6, 6, PLASMA)
    # 加热基座 y=7
    c.px(3, 7, ORANGE); c.px(4, 7, _FLAME_HI); c.px(5, 7, _FLAME_HI); c.px(6, 7, ORANGE)
    # 底座 y=8
    c.px(3, 8, STEEL_LO); c.px(4, 8, ORANGE_D); c.px(5, 8, ORANGE_D); c.px(6, 8, STEEL_LO)
    # 右侧 3 根浮子流量计（青/绿/橙气体）
    for tx, fy, col, cold in ((9, 4, CYAN, CYAN_D), (11, 6, GREEN, GREEN_D),
                              (13, 5, ORANGE, ORANGE_D)):
        c.rect(tx, 2, tx + 1, 9, "dark")
        c.px(tx, 2, "frameHi"); c.px(tx + 1, 2, "frameLo")
        c.px(tx, 9, "frame"); c.px(tx + 1, 9, "frameLo")
        c.px(tx, fy, col); c.px(tx + 1, fy, cold)
        # 小阀（2×2 黄铜）
        c.px(tx, 10, STEEL_M)
        c.rect(tx, 11, tx + 1, 12, "brass")
        c.px(tx, 11, "brassHi"); c.px(tx + 1, 11, "dark"); c.px(tx + 1, 12, "brassLo")


def _cvd_side(c):
    c.chassis("cvd_side")
    # 前驱体钢瓶（左）：瓶颈 + 阀 + 圆肩 + 紫色标签带
    c.rect(4, 1, 5, 1, "brass"); c.px(4, 1, "brassHi"); c.px(5, 1, "brassLo")
    c.rect(4, 2, 5, 2, STEEL_M); c.px(4, 2, STEEL_HI); c.px(5, 2, STEEL_LO)
    c.hline(3, 6, 3, STEEL_M); c.px(3, 3, STEEL_HI); c.px(6, 3, STEEL_LO)
    c.rect(2, 4, 6, 13, STEEL_M)
    c.vline(2, 4, 13, STEEL_LO)
    c.vline(3, 4, 13, STEEL_HI)
    c.vline(6, 4, 13, STEEL_LO)
    c.hline(2, 6, 8, _VIO); c.hline(2, 6, 9, _VIO_D)
    c.px(4, 9, _VIO_HI)
    # 输气管（铜）：阀口 → 右侧下行
    c.px(5, 2, COPPER)
    c.pipe_h(2, 6, 13, mat="copper")
    c.pipe_v(11, 4, 13, mat="copper")
    # 管路减压小表
    c.dial(9, 6, 1, 40, face="#10171d", rim="brass", needle=_VIO, ticks="#5b6570")
    c.px(9, 9, "brassLo"); c.px(9, 8, "brass")


def _cvd_top(c):
    c.chassis("cvd_top")
    # 排气罩宽口
    c.box(2, 2, 13, 8, "#141a1f", "frameLo")
    c.hline(2, 13, 2, "frameHi"); c.vline(2, 2, 8, "frameHi")
    c.hline(2, 13, 8, "frameLo"); c.vline(13, 2, 8, "frameLo")
    for gy in (4, 6):
        c.hline(3, 12, gy, "frame")
    # 罩内废气色
    c.px(5, 3, ORANGE_D); c.px(7, 3, "#6a5a4a"); c.px(10, 3, "#5a6a70")
    c.px(4, 5, "#5a6a70"); c.px(8, 5, ORANGE_D); c.px(11, 5, "#6a5a4a")
    c.px(6, 7, "#6a7a80"); c.px(9, 7, "#5a6a70")
    # 收口锥
    c.hline(4, 11, 9, "frame"); c.px(4, 9, "frameHi"); c.px(11, 9, "frameLo")
    c.hline(5, 10, 10, "frameLo")
    # 排气管（下部）+ 法兰
    c.pipe_v(6, 10, 13, mat="steel")
    c.hline(5, 9, 12, "frame"); c.px(5, 12, "frameHi"); c.px(9, 12, "frameLo")
    # 逸出废气
    c.px(10, 10, CYAN_D); c.px(11, 11, "#5a8a94"); c.px(4, 11, "#5a6a70")


def _cvd_back(c):
    c.chassis("cvd_back")
    # 排气管：左上 L 形粗管（钢）
    c.pipe_v(2, 2, 13, mat="steel")
    c.pipe_h(2, 2, 12, mat="steel")
    # 垂直管法兰
    c.hline(2, 4, 9, "frame"); c.px(2, 9, "frameHi"); c.px(4, 9, "frameLo")
    # 水平管法兰
    c.vline(8, 2, 4, "frame"); c.px(8, 2, "frameHi"); c.px(8, 4, "frameLo")
    # 右下方通风百叶
    c.box(7, 6, 13, 12, "dark", "frameLo")
    for y in (7, 9, 11):
        c.hline(8, 12, y, "frame")
    for y in (8, 10):
        c.hline(8, 12, y, "seam")


def _cvd_bottom(c):
    c.chassis("cvd_bottom")
    # 加热器底座板
    c.box(2, 2, 13, 10, "dark", "frameLo")
    c.hline(2, 13, 2, "frameHi"); c.vline(2, 2, 10, "frameHi")
    # 三条发热丝 + 两侧黄铜母线
    for hy in (4, 6, 8):
        c.hline(4, 11, hy, ORANGE_D)
        c.hline(5, 10, hy, ORANGE)
        c.px(7, hy, _FLAME_HI); c.px(8, hy, _FLAME_HI)
    c.vline(3, 4, 8, "brass"); c.px(3, 4, "brassHi"); c.px(3, 8, "brassLo")
    c.vline(12, 4, 8, "brass"); c.px(12, 4, "brassHi"); c.px(12, 8, "brassLo")
    # 底部排水口 + 水滴
    c.rect(6, 11, 9, 11, "brass"); c.px(6, 11, "brassHi"); c.px(9, 11, "brassLo")
    c.px(7, 12, _LO2); c.px(8, 12, _LO2_HI)
    c.px(8, 13, "#6ab0e8")


# ══════════════════════════════════════════════════════════════════════════
# 6. gas_mixer —— 气体混配器
# ══════════════════════════════════════════════════════════════════════════
def _mixer_front(c):
    c.chassis("mixer_front")
    # 混合室视窗
    c.win(4, 1, 13, 8, rim="brass", gasket="dark", glass="#0b1218")
    c.rect(6, 3, 11, 6, "#0b1218")
    # y=3 三股进气（绿/蓝/橙）
    c.px(6, 3, "#74d48c"); c.px(7, 3, GREEN)
    c.px(8, 3, BLUE); c.px(9, 3, "#3a72b0")
    c.px(10, 3, ORANGE); c.px(11, 3, ORANGE_D)
    # y=4 交汇过渡
    c.px(6, 4, GREEN); c.px(7, 4, "#4aa890"); c.px(8, 4, CYAN)
    c.px(9, 4, "#9a8ab8"); c.px(10, 4, "#d0905a"); c.px(11, 4, ORANGE)
    # y=5 搅拌叶轮 + 混合
    c.px(6, 5, "#4aa890"); c.px(7, 5, CYAN); c.px(8, 5, STEEL_HI)
    c.px(9, 5, STEEL_M); c.px(10, 5, "#b89090"); c.px(11, 5, "#d0905a")
    # y=6 成品混合气 + 气泡
    c.px(6, 6, "#5a8a98"); c.px(7, 6, "#7a9aa8"); c.px(8, 6, "#98a0b0")
    c.px(9, 6, WHITE); c.px(10, 6, "#98a0b0"); c.px(11, 6, "#8a90a0")
    # 左侧 3 个比例阀（绿/蓝/橙）
    for (vx, vy, hi, mid, lo) in (
            (1, 1, "#74d48c", GREEN, GREEN_D),
            (1, 4, "#6aace8", BLUE, "#235a8e"),
            (1, 7, "#e89a5a", ORANGE, ORANGE_D)):
        c.rect(vx, vy, vx + 2, vy + 2, mid)
        c.px(vx, vy, hi); c.px(vx + 1, vy, hi); c.px(vx, vy + 1, hi)
        c.px(vx + 2, vy + 2, lo); c.px(vx + 1, vy + 2, lo); c.px(vx + 2, vy + 1, lo)
        c.px(vx + 1, vy + 1, "brassHi")
    # 配比读数（底部）
    c.readout(2, 10, "50", AMBER)
    # 右侧压力表
    c.dial(12, 11, 2, 45, face="#10171d", rim="brass", needle=GREEN, ticks="#5b6570")


def _mixer_side(c):
    c.chassis("mixer_side")
    # 三根不同颜色进气短管（绿 / 蓝 / 橙）
    _pipe3h(c, 2, 2, 13, *GREEN_P)
    _pipe3h(c, 6, 2, 13, *BLUE_P)
    _pipe3h(c, 10, 2, 13, *ORANGE_P)
    # 管箍
    for y0 in (2, 6, 10):
        for cx_ in (4, 11):
            c.vline(cx_, y0, y0 + 2, "frameLo")
            c.px(cx_, y0, "frameHi")
    # 各管中部手阀
    for y0 in (2, 6, 10):
        c.px(8, y0, "brassHi"); c.px(8, y0 + 1, "brass"); c.px(8, y0 + 2, "brassLo")


def _mixer_top(c):
    c.chassis("mixer_top")
    # 三根进气立管（绿/蓝/橙）汇入钢制横集管
    _pipe3v(c, 2, 2, 7, *GREEN_P)
    _pipe3v(c, 6, 2, 7, *BLUE_P)
    _pipe3v(c, 10, 2, 7, *ORANGE_P)
    c.pipe_h(7, 2, 13, mat="steel")
    # 中心黄铜出口立管 + 法兰
    _pipe3v(c, 6, 9, 13, "#e0b06a", "#c8924a", "#8a5f2a")
    c.hline(5, 9, 11, "brassLo"); c.px(5, 11, "brassHi"); c.px(9, 11, "brassLo")
    # 集管汇流指示
    c.px(9, 8, "brassHi"); c.px(10, 8, "brassLo")


def _mixer_back(c):
    c.chassis("mixer_back")
    # 上部通风百叶
    c.box(2, 2, 13, 6, "dark", "frameLo")
    c.px(2, 2, "frameHi"); c.px(3, 2, "frameHi")
    for y in (3, 5):
        c.hline(3, 12, y, "frame")
    c.hline(3, 12, 4, "seam")
    # 下部黄铜铭牌 + 刻字 N2
    c.box(2, 7, 13, 13, "brass", "brassLo")
    c.hline(2, 13, 7, "brassHi")
    c.readout(6, 8, "N2", "dark")
    c.px(12, 12, "dark"); c.px(3, 12, "brassHi")


def _mixer_bottom(c):
    c.chassis("mixer_bottom")
    # 四角黄铜调平脚
    for (fx, fy) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(fx, fy, fx + 2, fy + 2, "brassLo")
        c.hline(fx, fx + 2, fy, "brass")
        c.vline(fx, fy, fy + 2, "brass")
        c.px(fx + 1, fy + 1, "brassHi")
    # 斜撑
    c.line(4, 4, 5, 6, "frameLo"); c.line(11, 4, 10, 6, "frameLo")
    c.line(4, 11, 5, 9, "frameLo"); c.line(11, 11, 10, 9, "frameLo")
    # 中央水平仪（绿色气泡）
    c.rect(5, 6, 10, 9, "frameLo")
    c.hline(5, 10, 6, "frameHi"); c.hline(5, 10, 9, "dark")
    c.rect(6, 7, 9, 8, "dark")
    c.px(7, 7, GREEN); c.px(8, 7, "#74d48c")
    c.px(7, 8, GREEN_D); c.px(8, 8, GREEN)
    c.px(6, 7, "frameLo"); c.px(9, 8, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 7. atmosphere_collector —— 大气收集机
# ══════════════════════════════════════════════════════════════════════════
def _collector_front(c):
    c.chassis("collector_front")
    # 进气涡轮观察窗（旋转风扇叶片 + 气流线）
    c.win(1, 1, 9, 10, rim="brass", gasket="dark", glass="#0a1016")
    c.rect(3, 3, 7, 8, "#0a1016")
    # 4 叶涡轮
    cx, cy = 5, 5
    for k in range(4):
        ang = k * 90 + 30
        for rr in (1.4, 2.4):
            bx = int(round(cx + math.cos(math.radians(ang + rr * 22)) * rr))
            by = int(round(cy + math.sin(math.radians(ang + rr * 22)) * rr))
            c.px(bx, by, STEEL_HI if rr < 2 else STEEL_M)
    c.px(5, 5, "brassHi")
    # 旋转残影弧 + 气流线
    c.px(7, 6, STEEL_LO); c.px(3, 4, STEEL_LO); c.px(4, 7, STEEL_LO); c.px(6, 3, STEEL_LO)
    c.px(7, 3, CYAN_D); c.px(3, 7, CYAN_D)
    c.px(4, 8, CYAN); c.px(7, 8, CYAN); c.px(5, 8, "#2a6a7a")
    # 进气压力表（指针偏左上=微负压）
    c.dial(12, 4, 2, 300, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 右下黄铜小铭牌
    c.rect(10, 7, 13, 9, "brass")
    c.frame(10, 7, 13, 9, "brassLo")
    c.px(10, 7, "brassHi"); c.px(11, 7, "brassHi")
    c.px(11, 8, "dark"); c.px(12, 8, "dark")
    # 底部组分条：N2(蓝) / O2(青) / Ar(紫) / CO2(橙)
    c.hline(2, 13, 11, "frameLo")
    c.hline(2, 7, 12, "#8cc0ee"); c.hline(2, 7, 13, "#4a8fd9")
    c.hline(8, 10, 12, ARC); c.hline(8, 10, 13, CYAN_D)
    c.px(11, 12, "#c8b0e8"); c.px(11, 13, VIOLET)
    c.hline(12, 13, 12, "#e8a070"); c.hline(12, 13, 13, ORANGE_D)


def _collector_side(c):
    c.chassis("collector_side")
    # 顶部入口短管
    c.rect(6, 1, 8, 1, "frameLo"); c.px(6, 1, "frameHi"); c.px(8, 1, "frameLo")
    # 滤膜罐：封头 + 罐体 + 黄铜箍带
    c.hline(5, 9, 2, "frameLo"); c.px(5, 2, "frameHi"); c.px(9, 2, "dark")
    c.hline(4, 10, 3, "frameLo"); c.px(4, 3, "frameHi"); c.px(10, 3, "dark")
    c.rect(3, 4, 11, 12, STEEL_M)
    c.vline(3, 4, 12, STEEL_LO)
    c.vline(4, 4, 12, STEEL_HI)
    c.vline(11, 4, 12, STEEL_LO)
    c.hline(3, 11, 5, "brass"); c.px(3, 5, "brassHi"); c.px(11, 5, "brassLo")
    c.hline(3, 11, 11, "brass"); c.px(3, 11, "brassHi"); c.px(11, 11, "brassLo")
    # 视镜：滤膜叠层
    c.box(5, 6, 9, 10, "#0c1418", "brassLo")
    c.px(5, 6, "brassHi"); c.px(9, 10, "brassLo")
    c.px(6, 7, STEEL_M); c.px(7, 7, CYAN); c.px(8, 7, STEEL_M)
    c.px(6, 8, STEEL_LO); c.px(7, 8, STEEL_M); c.px(8, 8, STEEL_LO)
    c.px(6, 9, STEEL_M); c.px(7, 9, CYAN); c.px(8, 9, STEEL_M)
    # 底座 + 排水
    c.hline(4, 10, 13, "frameLo"); c.px(4, 13, "frameHi"); c.px(10, 13, "frameLo")
    c.px(7, 13, BLUE)


def _collector_top(c):
    c.chassis("collector_top")
    # 圆形进气罩 + 深色罩口 + 十字格栅
    for y in range(2, 14):
        for x in range(2, 14):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 6.2:
                c.px(x, y, "frameLo")
            if d <= 5.7:
                c.px(x, y, "frame")
            if d <= 5.0:
                c.px(x, y, "dark")
    c.vline(7, 3, 12, "frameLo"); c.vline(8, 3, 12, "frameLo")
    c.hline(3, 12, 7, "frameLo"); c.hline(3, 12, 8, "frameLo")
    # 罩口中心毂
    c.px(7, 7, "brassHi"); c.px(8, 8, "brassLo")
    # 格栅内气流
    c.px(5, 5, CYAN); c.px(10, 5, CYAN_D)
    c.px(5, 10, CYAN_D); c.px(10, 10, CYAN)
    # 法兰螺栓
    for (bx, by) in ((3, 4), (12, 4), (3, 11), (12, 11)):
        c.px(bx, by, "brassHi")


def _collector_back(c):
    c.chassis("collector_back")
    # 黄铜框宽百叶排气口
    c.frame(2, 3, 13, 12, "brass")
    c.hline(2, 13, 3, "brassHi"); c.hline(2, 13, 12, "brassLo")
    c.vline(2, 3, 12, "brassHi"); c.vline(13, 3, 12, "brassLo")
    c.rect(3, 4, 12, 11, "dark")
    for ly in (4, 6, 8, 10):
        c.hline(3, 12, ly, "frame")
        c.hline(3, 12, ly + 1, "#1e2429")
    for lx in (3, 12):
        for ly in (4, 6, 8, 10):
            c.px(lx, ly, "frameHi")
    # 上方逸气
    c.px(5, 2, "#6a9098"); c.px(9, 2, "#6a9098"); c.px(10, 2, "#4a6a72")


def _collector_bottom(c):
    c.chassis("collector_bottom")
    # 底部进气格栅：钢框 + 竖栅条 + 横撑
    c.box(2, 2, 13, 13, "dark", "frameLo")
    c.hline(2, 13, 2, "frameHi"); c.vline(2, 2, 13, "frameHi")
    for gx in (4, 6, 8, 10, 12):
        c.vline(gx, 3, 12, "frame")
        c.px(gx, 3, "frameHi"); c.px(gx, 12, "frameLo")
    c.hline(3, 12, 7, "frameLo"); c.hline(3, 12, 8, "frameLo")
    # 进气气流
    c.px(3, 5, CYAN_D); c.px(5, 4, CYAN_D); c.px(9, 10, CYAN_D); c.px(11, 5, CYAN_D)
    # 角部螺栓
    for (bx, by) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.px(bx, by, "brassHi")


# ══════════════════════════════════════════════════════════════════════════
# 8. bottling_station —— 灌装台
# ══════════════════════════════════════════════════════════════════════════
def _bottling_front(c):
    c.chassis("bottling_front")
    # 灌装头观察窗（喷嘴 + 钢瓶 + 气体丝）
    c.win(1, 1, 9, 12, rim="brass", gasket="dark", glass=_GLASS)
    c.rect(3, 3, 7, 10, _GLASS)
    # 灌装头 + 喷嘴
    c.px(4, 3, "brassHi"); c.px(5, 3, "brass"); c.px(6, 3, "brassLo")
    c.px(5, 4, "brassLo")
    # 气体丝
    c.px(5, 5, ARC); c.px(4, 5, CYAN_D); c.px(5, 6, _CYAN_B); c.px(6, 6, CYAN_D)
    # 钢瓶：瓶口阀 y=7、瓶体 y=8..10、青色标签带
    c.px(4, 7, STEEL_M); c.px(5, 7, "brass"); c.px(6, 7, STEEL_LO)
    c.px(4, 8, STEEL_HI); c.px(5, 8, STEEL_M); c.px(6, 8, STEEL_LO)
    c.px(4, 9, CYAN); c.px(5, 9, "#74d0e0"); c.px(6, 9, CYAN_D)
    c.px(4, 10, STEEL_HI); c.px(5, 10, STEEL_M); c.px(6, 10, STEEL_LO)
    # 压力表
    c.dial(12, 4, 2, 60, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 瓶位指示灯面板（绿/黄/红 三灯）
    c.box(10, 7, 13, 13, "dark", "frameLo")
    c.px(11, 8, GREEN); c.px(12, 8, GREEN_D)
    c.px(11, 10, AMBER); c.px(12, 10, AMBER_D)
    c.px(11, 12, RED); c.px(12, 12, RED_D)


def _bottling_side(c):
    c.chassis("bottling_side")
    # 双备用钢瓶 + 固定箍带
    for ix, band, band_d in ((2, CYAN, CYAN_D), (9, GREEN, GREEN_D)):
        # 阀/瓶颈
        c.px(ix + 2, 1, "brassHi")
        c.px(ix + 2, 2, "brass")
        # 圆肩
        c.px(ix + 1, 3, STEEL_HI); c.px(ix + 2, 3, "brassLo"); c.px(ix + 3, 3, STEEL_LO)
        # 瓶体 y=4..13
        c.vline(ix, 4, 13, STEEL_LO)
        c.vline(ix + 1, 4, 13, STEEL_HI)
        c.vline(ix + 2, 4, 13, STEEL_M)
        c.vline(ix + 3, 4, 13, STEEL_M)
        c.vline(ix + 4, 4, 13, STEEL_LO)
        # 标签带
        c.hline(ix, ix + 4, 7, band)
        c.hline(ix, ix + 4, 8, band_d)
    # 固定箍带
    c.hline(2, 13, 10, "frameHi")
    c.hline(2, 13, 11, "frameLo")
    c.px(2, 10, "brassHi"); c.px(13, 10, "brassHi")
    c.px(2, 11, "brassLo"); c.px(13, 11, "brassLo")


def _bottling_top(c):
    c.chassis("bottling_top")
    # 上部导轨
    c.hline(2, 13, 2, "frameHi"); c.hline(2, 13, 3, "frameLo")
    c.px(5, 2, "dark"); c.px(10, 2, "dark")
    # 灌装横梁
    c.rect(2, 5, 13, 8, "frameLo")
    c.hline(2, 13, 5, "frameHi"); c.hline(2, 13, 8, "dark")
    c.vline(2, 5, 8, "frameHi"); c.vline(13, 5, 8, "frameLo")
    for bx in (4, 7, 10, 12):
        c.px(bx, 6, "brass"); c.px(bx, 7, "brassLo")
    # 三个灌装头（下垂喷嘴）+ 气流滴
    for nx in (3, 7, 11):
        c.rect(nx, 9, nx + 1, 11, "brass")
        c.px(nx, 9, "brassHi"); c.px(nx + 1, 11, "brassLo")
        c.px(nx, 12, ARC); c.px(nx + 1, 12, CYAN_D)


def _bottling_back(c):
    c.chassis("bottling_back")
    # 供气总管（钢，3px）
    c.pipe_h(3, 2, 13, mat="steel")
    # 红色截断阀阀体
    c.box(5, 2, 8, 6, "frameLo", "edge")
    c.rect(6, 3, 7, 4, RED)
    c.px(6, 3, "#e06a50"); c.px(7, 4, RED_D)
    c.px(5, 2, "brassHi"); c.px(8, 2, "brassHi")
    c.px(5, 6, "brassLo"); c.px(8, 6, "brassLo")
    # 左下黄铜小铭牌
    c.rect(2, 9, 5, 11, "brass"); c.frame(2, 9, 5, 11, "brassLo")
    c.hline(2, 5, 9, "brassHi")
    c.hline(3, 4, 10, "dark")
    # 右下通风百叶
    c.box(7, 8, 13, 13, "dark", "frameLo")
    for y in (9, 11):
        c.hline(8, 12, y, "frame")
    for y in (10, 12):
        c.hline(8, 12, y, "seam")


def _bottling_bottom(c):
    c.chassis("bottling_bottom")
    # 防滑花纹钢板（菱形凸纹交替）
    for y in range(2, 14):
        for x in range(2, 14):
            cell = ((x - 2) // 2 + (y - 2) // 2) % 2
            lx = (x - 2) % 2
            ly = (y - 2) % 2
            if (cell == 0 and lx == ly) or (cell == 1 and lx != ly):
                c.px(x, y, "frameHi")
            else:
                c.px(x, y, "bodyLo")
    # 中央排水槽
    c.rect(6, 7, 9, 8, "dark")
    c.px(7, 7, "edge"); c.px(8, 8, "edge")
    # 四角螺栓
    for (bx, by) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.px(bx, by, "rivet")
        c.px(bx + 1 if bx < 8 else bx - 1, by, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 9. filter_press —— 板框压滤机
# ══════════════════════════════════════════════════════════════════════════
def _filter_front(c):
    c.chassis("filter_front")
    # 滤板组观察窗（一排滤板 + 滤饼 + 滤液滴）
    c.win(1, 1, 9, 10, rim="brass", gasket="dark", glass="#0d0f12")
    c.rect(3, 3, 7, 8, "#0d0f12")
    # 上压紧梁 y=3
    c.hline(3, 7, 3, STEEL_LO); c.px(3, 3, STEEL_M); c.px(7, 3, STEEL_M)
    # 滤板 (x=3,5,7) 与滤饼 (x=4,6)
    for tx in (3, 5, 7):
        c.vline(tx, 4, 7, STEEL_M)
        c.px(tx, 4, STEEL_HI); c.px(tx, 7, STEEL_LO)
    for kx in (4, 6):
        c.px(kx, 4, _CAKE_D); c.px(kx, 5, _CAKE)
        c.px(kx, 6, _CAKE_HI); c.px(kx, 7, _CAKE_D)
    # 底部滤液槽 + 滤液滴（滤饼下方）
    c.px(3, 8, "#235a8e"); c.px(5, 8, "#2a6fb0"); c.px(7, 8, "#235a8e")
    c.px(4, 8, ARC); c.px(6, 8, ARC)
    # 液压压力表
    c.dial(12, 5, 2, 60, face="#10171d", rim="brass", needle=AMBER, ticks="#5b6570")
    # 表下放液小阀
    c.knob(11, 8, 0, base="brass", pointer_c="dark")
    # 下部滤液管（蓝，3px）+ 黄铜管箍
    c.pipe_h(11, 2, 13, mat="blue")
    c.vline(4, 11, 13, "brass"); c.px(4, 11, "brassHi"); c.px(4, 13, "brassLo")
    c.vline(9, 11, 13, "brass"); c.px(9, 11, "brassHi"); c.px(9, 13, "brassLo")


def _filter_side(c):
    c.chassis("filter_side")
    # 进料矿浆主管（钢，3px）+ 法兰
    c.pipe_h(4, 2, 13, mat="steel")
    c.vline(4, 4, 6, "frameHi"); c.px(4, 6, "frameLo")
    c.vline(11, 4, 6, "frameHi"); c.px(11, 6, "frameLo")
    # 阀体
    c.box(5, 3, 10, 9, "frameLo", "edge")
    # 红色大手轮（进料阀）
    for y in range(3, 11):
        for x in range(4, 12):
            d = math.hypot(x - 7.5, y - 6.5)
            if 2.1 <= d <= 3.3:
                c.px(x, y, RED)
            elif d < 2.1:
                c.px(x, y, "dark")
    c.vline(7, 4, 9, RED_D); c.vline(8, 4, 9, RED_D)
    c.hline(5, 10, 6, RED_D); c.hline(5, 10, 7, RED_D)
    c.rect(7, 6, 8, 7, "brass")
    c.px(7, 6, "brassHi"); c.px(8, 7, "brassLo")
    # 下部矿浆回流细管 + 小阀
    c.hline(2, 9, 12, _SLURRY_HI); c.hline(2, 9, 13, _SLURRY)
    c.px(4, 13, "#5a4432"); c.px(7, 13, "#5a4432")
    c.knob(10, 11, 90, base="brass", pointer_c="dark")


def _filter_top(c):
    c.chassis("filter_top")
    # 液压油缸：横置缸筒 + 黄铜端盖 + 右侧活塞杆
    c.rect(4, 4, 9, 11, STEEL_M)
    c.hline(4, 9, 4, STEEL_HI)
    c.hline(4, 9, 11, STEEL_LO)
    # 左端盖
    c.rect(2, 3, 3, 12, "brass")
    c.vline(2, 3, 12, "brassHi")
    c.px(3, 3, "brassHi"); c.px(3, 12, "brassLo")
    # 右端盖
    c.rect(10, 3, 11, 12, "brass")
    c.vline(10, 3, 12, "brassHi")
    c.px(11, 3, "brass"); c.px(11, 12, "brassLo")
    # 活塞杆（顶视 3px）
    c.hline(12, 14, 7, STEEL_HI); c.hline(12, 14, 8, STEEL_M); c.hline(12, 14,9, STEEL_LO)
    # 进回油管（铜）
    c.vline(5, 2, 3, COPPER); c.px(5, 4, "brass")
    c.vline(8, 2, 3, COPPER); c.px(8, 4, "brass")
    c.px(5, 1, COPPER_HI); c.px(8, 1, COPPER_LO)
    # 端盖螺栓
    c.px(2, 5, "brassLo"); c.px(2, 10, "brassLo")
    c.px(11, 5, "brassLo"); c.px(11, 10, "brassLo")


def _filter_back(c):
    c.chassis("filter_back")
    # 上部液压泵站散热栅（竖向翅片）
    c.rect(2, 2, 13, 9, "dark")
    c.frame(2, 2, 13, 9, "frameLo")
    c.hline(2, 13, 2, "frameHi"); c.vline(2, 2, 9, "frameHi")
    for fx in (3, 5, 7, 9, 11):
        c.vline(fx, 3, 8, "frame")
        c.px(fx, 3, "frameHi"); c.px(fx, 8, "frameLo")
    # 下部油箱面板 + 黄铜接头 + 铜油管
    c.rect(2, 10, 13, 13, "frameLo")
    c.hline(2, 13, 10, "frameHi"); c.hline(2, 13, 13, "dark")
    c.rect(3, 11, 4, 12, "brass"); c.px(3, 11, "brassHi"); c.px(4, 12, "brassLo")
    c.rect(6, 11, 7, 12, "brass"); c.px(6, 11, "brassHi"); c.px(7, 12, "brassLo")
    c.hline(8, 12, 11, COPPER); c.hline(8, 12, 12, COPPER_LO)
    c.px(12, 11, COPPER_HI)


def _filter_bottom(c):
    c.chassis("filter_bottom")
    # 接液盘：凸起盘沿 + 盘内积液 + 滤饼碎渣 + 右侧溢流口
    c.frame(2, 2, 13, 13, "frameLo")
    c.hline(2, 13, 2, "frameHi"); c.vline(2, 2, 13, "frameHi")
    c.rect(3, 3, 12, 12, "dark")
    # 积液（自下而上）
    c.rect(3, 9, 12, 12, "#2a5a8a")
    c.hline(3, 12, 9, BLUE)
    c.px(5, 10, "#6ab0e8"); c.px(9, 11, "#6ab0e8"); c.px(7, 12, "#6ab0e8")
    # 滤饼碎渣
    c.px(10, 10, _CAKE_D); c.px(11, 10, _SLURRY); c.px(4, 11, _CAKE_D)
    # 盘底支撑铆点
    c.px(3, 3, "frameLo"); c.px(12, 3, "frameLo")
    c.px(3, 12, "frameLo"); c.px(12, 12, "dark")
    # 右侧溢流口
    c.px(13, 10, BLUE); c.px(14, 10, CYAN_D); c.px(14, 11, BLUE)


DESIGNS = {
    "cryo_air_tower": {
        "desc": "深冷空分塔：压缩空气深冷液化后精馏分离 O₂ / N₂ / Ar。",
        "front": _cryo_front, "side": _cryo_side, "top": _cryo_top,
        "back": _cryo_back, "bottom": _cryo_bottom,
    },
    "ammonia_synthesis_tower": {
        "desc": "合成氨塔：N₂ 与 H₂ 在高温高压催化剂床上合成氨。",
        "front": _ammonia_front, "side": _ammonia_side, "top": _ammonia_top,
        "back": _ammonia_back, "bottom": _ammonia_bottom,
    },
    "steam_reformer": {
        "desc": "蒸汽重整炉：甲烷与水蒸气在镍催化剂炉管中重整制 H₂/CO 合成气。",
        "front": _reformer_front, "side": _reformer_side, "top": _reformer_top,
        "back": _reformer_back, "bottom": _reformer_bottom,
    },
    "ozone_generator": {
        "desc": "臭氧发生器：高压电晕放电把氧气转化为臭氧。",
        "front": _ozone_front, "side": _ozone_side, "top": _ozone_top,
        "back": _ozone_back, "bottom": _ozone_bottom,
    },
    "cvd_furnace": {
        "desc": "气相沉积炉：前驱体气体在加热晶圆表面反应沉积薄膜。",
        "front": _cvd_front, "side": _cvd_side, "top": _cvd_top,
        "back": _cvd_back, "bottom": _cvd_bottom,
    },
    "gas_mixer": {
        "desc": "气体混配器：多路气体按设定比例混合成工艺混合气。",
        "front": _mixer_front, "side": _mixer_side, "top": _mixer_top,
        "back": _mixer_back, "bottom": _mixer_bottom,
    },
    "atmosphere_collector": {
        "desc": "大气收集机：风机抽吸大气并膜分离富集目标气体。",
        "front": _collector_front, "side": _collector_side, "top": _collector_top,
        "back": _collector_back, "bottom": _collector_bottom,
    },
    "bottling_station": {
        "desc": "灌装台：把气体/液体定量灌装进高压钢瓶。",
        "front": _bottling_front, "side": _bottling_side, "top": _bottling_top,
        "back": _bottling_back, "bottom": _bottling_bottom,
    },
    "filter_press": {
        "desc": "板框压滤机：压紧滤板把矿浆固液分离。",
        "front": _filter_front, "side": _filter_side, "top": _filter_top,
        "back": _filter_back, "bottom": _filter_bottom,
    },
}
