# -*- coding: utf-8 -*-
"""D 组：冶金 5 台 + 机床 2 台（roasting_kiln / melting_furnace / vacuum_arc_furnace /
sintering_furnace / leaching_vat / lathe / machine_tool）中控台 16×16 五面逐像素绘制。

约定：机壳/边框/铆钉/黄铜/屏幕用 token；玻璃内景、表盘、液体、火焰、读数用字面颜色
（字面色逐通道 ≤ 238）。
"""
import math

from console_term_lib import *

# ── 本组图案字面色（全部 ≤ #eeeeee，避免超过 238）──────────────────────────
BG_DARK = "#140e0c"
GLASS_D = "#10141a"
FIRE_Y = "#eec850"
FIRE_O = "#e0873c"
FIRE_R = "#c04a22"
FIRE_D = "#8a3018"
MOLTEN = "#eeb040"
MOLTEN_HI = "#eed878"
MOLTEN_LO = "#d07a2e"
BRICK = "#a85a3c"
BRICK_D = "#8e4c34"
BRICK_L = "#b86a48"
MORTAR = "#3a2a22"
REFRA_L = "#c8b490"
REFRA_M = "#9a8868"
GRAPHITE = "#34373c"
GRAPHITE_HI = "#5a6068"
GRAPHITE_LO = "#1a1c1f"
GLOW_1 = "#eec850"
GLOW_2 = "#e89038"
SLURRY_S = "#c8c05a"
SLURRY_M = "#a89c4c"
SLURRY_D = "#7a7038"
SLURRY_B = "#d8d890"
ACID = "#b8d04a"
ACID_HI = "#d0e060"
ACID_LO = "#8ea832"
COOL = "#4fa8c8"
COOL_HI = "#8ad0e0"
COOL_LO = "#2e6a80"
ARC_B = "#7adce8"
ARC_W = "#cce8ee"
CABLE_R_HI, CABLE_R, CABLE_R_LO = "#e06a50", "#c04a32", "#7a2a1c"
CABLE_Y_HI, CABLE_Y, CABLE_Y_LO = "#e8c45a", "#d8b038", "#8a6a1e"
CABLE_B_HI, CABLE_B, CABLE_B_LO = "#6aace8", "#4a8fd9", "#235a8e"


# ── 本组内部小工具 ─────────────────────────────────────────────────────────
def _wheel(c, cx, cy, r, rim, hi, lo, face="dark", spokes=None, hub=None):
    """圆形轮/手轮：rim 外圈（左上受光），face 盘面，spokes 十字辐条，hub 轴心。"""
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > r + 0.35:
                continue
            if d > r - 0.95:
                if dx + dy < -r * 0.35:
                    c.px(x, y, hi)
                elif dx + dy > r * 0.35:
                    c.px(x, y, lo)
                else:
                    c.px(x, y, rim)
            elif hub and d <= 1.0:
                c.px(x, y, hub)
            elif spokes and (abs(dx) < 0.75 or abs(dy) < 0.75):
                c.px(x, y, spokes)
            else:
                c.px(x, y, face)


def _gear(c, cx, cy, r_out, r_body, r_hub, teeth, col, hi, lo, tooth=None, hub=None):
    """圆形齿轮：外圈轮齿交替 tooth/lo，轮体 col（左上 hi 受光），轴心 hub。"""
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > r_out + 0.35:
                continue
            if d > r_body:
                ang = math.atan2(dy, dx)
                phase = ((ang / (2.0 * math.pi)) * teeth) % 1.0
                c.px(x, y, (tooth or col) if phase < 0.5 else lo)
            elif d > r_hub:
                c.px(x, y, hi if dx + dy < -r_body * 0.55 else col)
            else:
                c.px(x, y, hub or hi)


def _ring(c, cx, cy, r_outer, r_rim, r_mid, r_inner, col_rim, col_rim_hi, col_mid, col_inner):
    """同心圆件（烟道口/法兰/真空口/隔热盘）。"""
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > r_outer:
                continue
            if d > r_rim:
                c.px(x, y, col_rim_hi if dx + dy < -1.5 else col_rim)
            elif d > r_mid:
                c.px(x, y, col_mid)
            elif d > r_inner:
                c.px(x, y, col_inner)
            else:
                continue


# ═══════════════════════════════════════════════════════════════════════════
# 1. roasting_kiln 焙烧回转窑
# ═══════════════════════════════════════════════════════════════════════════
def _rk_front(c):
    c.chassis("roasting_kiln_front")
    # 回转窑剖面观察窗（内区 3..7 × 4..10）
    c.win(1, 2, 9, 12)
    for y in range(4, 11):
        for x in range(3, 8):
            c.px(x, y, BG_DARK)
    yu = {3: 4, 4: 4, 5: 5, 6: 5, 7: 6}
    flame = {3: "#a84420", 4: FIRE_O, 5: FIRE_Y, 6: FIRE_Y, 7: "#e8c050"}
    ore = {3: "#7a6a55", 4: "#9a6a3e", 5: "#b86c30", 6: MOLTEN_LO, 7: "#e89840"}
    for x in range(3, 8):
        y0 = yu[x]
        c.px(x, y0, REFRA_L)        # 上壁耐火内衬
        c.px(x, y0 + 1, flame[x])   # 窑内火焰
        c.px(x, y0 + 2, ore[x])     # 焙烧料层
        c.px(x, y0 + 3, REFRA_M)    # 下壁耐火砖
    # 底部托轮
    for x, col in zip(range(3, 8), (STEEL_M, STEEL_HI, "dark", STEEL_HI, STEEL_M)):
        c.px(x, 10, col)
    # 右面板：窑温表 + 指示灯 + 调节旋钮
    c.dial(12, 4, 2.4, 62, face="#10171d", rim="brass", needle=AMBER)
    c.leds(11, 8, [GREEN, AMBER], 1)
    c.knob(11, 10, pointer=35, base="brass")
    c.hazard(2, 13, 9, 13)


def _rk_side(c):
    c.chassis("roasting_kiln_side")
    # 进料罩（顶部，向窑尾喂料）
    c.rect(4, 2, 7, 3, STEEL_LO)
    c.hline(4, 7, 2, STEEL_HI)
    c.px(5, 3, "dark")
    c.px(6, 3, "dark")
    # 大齿圈（窑体传动）
    _gear(c, 6, 8, 4.4, 3.4, 1.4, 8, STEEL_M, STEEL_HI, STEEL_LO, tooth=COPPER_HI, hub="brassHi")
    # 上方托轮
    _wheel(c, 12, 4, 1.9, STEEL_M, STEEL_HI, STEEL_LO, face=STEEL_LO)
    c.px(12, 4, "dark")
    # 下方托轮（黄铜轴头）
    _wheel(c, 12, 10, 2.3, STEEL_M, STEEL_HI, STEEL_LO, face=STEEL_LO, hub="brass")
    c.px(12, 10, "brassHi")
    # 底座警示条
    c.hazard(10, 13, 13, 13)


def _rk_top(c):
    c.chassis("roasting_kiln_top")
    # 圆形排烟筒（俯视：钢法兰 + 黑烟道）
    _ring(c, 8, 7.5, 5.0, 4.0, 2.6, 99, STEEL_M, STEEL_HI, "#262b31", "#0b0d10")
    for y in range(16):
        for x in range(16):
            if math.hypot(x - 8, y - 7.5) <= 2.6:
                c.px(x, y, "#0b0d10")
    for (x, y) in ((5, 4), (11, 4), (5, 11), (11, 11)):
        c.px(x, y, "#3e444c")
    # 筒内余烬
    c.px(8, 8, "#5a2a16")
    c.px(9, 8, "#3a1c10")
    # 侧向弯管到右缘
    c.pipe_h(11, 11, 14, "steel")
    c.px(12, 11, STEEL_HI)
    # 左侧小铜管
    c.pipe_h(2, 2, 4, "copper")
    # 左下拉丝通风口
    c.vent(3, 12, 5, 13, horizontal=True)


def _rk_back(c):
    c.chassis("roasting_kiln_back")
    # 驱动电机（左）
    c.rect(3, 4, 8, 10, STEEL_M)
    c.hline(3, 8, 4, STEEL_HI)
    c.hline(3, 8, 10, STEEL_LO)
    c.vline(4, 5, 9, STEEL_LO)
    c.vline(6, 5, 9, STEEL_LO)
    c.vline(2, 4, 10, "brass")
    c.px(2, 4, "brassHi")
    c.px(2, 10, "brassLo")
    c.vline(8, 5, 9, STEEL_HI)
    # 输出轴 + 联轴节
    c.hline(9, 10, 7, STEEL_HI)
    c.rect(10, 6, 10, 8, "#3e444c")
    c.px(10, 7, STEEL_HI)
    # 接线盒
    c.box(11, 5, 13, 9, "bodyLo", "frame")
    c.px(12, 6, "rivet")
    # 通风栅
    c.box(10, 1, 13, 4, "dark", "frameLo")
    c.vent(11, 2, 12, 3, horizontal=True)
    # 警示条 + 指示灯
    c.hazard(3, 12, 8, 13)
    c.leds(11, 11, [GREEN, AMBER], 1)


def _rk_bottom(c):
    c.chassis("roasting_kiln_bottom")
    # 纵向联结梁
    c.rect(6, 2, 9, 13, "bodyLo")
    c.frame(6, 2, 9, 13, "frameLo")
    c.rivet(7, 5)
    c.rivet(7, 10)
    # 左上 / 右下托轮支座
    c.box(2, 2, 6, 6, "bodyLo", "frame")
    c.box(9, 9, 13, 13, "bodyLo", "frame")
    _wheel(c, 3.5, 3.5, 2.1, STEEL_M, STEEL_HI, STEEL_LO, face=STEEL_LO, hub="brass")
    _wheel(c, 11.5, 11.5, 2.1, STEEL_M, STEEL_HI, STEEL_LO, face=STEEL_LO, hub="brass")
    c.px(4, 4, "dark")
    c.px(12, 12, "dark")
    # 地脚螺栓
    for (x, y) in ((2, 2), (5, 5), (10, 10), (13, 13), (2, 12), (13, 2)):
        c.px(x, y, "rivet")


# ═══════════════════════════════════════════════════════════════════════════
# 2. melting_furnace 熔铸炉
# ═══════════════════════════════════════════════════════════════════════════
def _mf_front(c):
    c.chassis("melting_furnace_front")
    # 熔液倾出窗（内区 3..9 × 4..10）
    c.win(1, 2, 11, 12)
    for y in range(4, 11):
        for x in range(3, 10):
            c.px(x, y, BG_DARK)
    # 倾转坩埚（左上，向右倾出）
    rows = {
        4: {3: "#3a3f45", 4: "#5a6068", 5: STEEL_M, 6: STEEL_HI, 7: STEEL_HI},
        5: {3: "#3a3f45", 4: MOLTEN, 5: MOLTEN_HI, 6: MOLTEN, 7: MOLTEN},
        6: {3: "#5a6068", 4: MOLTEN, 5: MOLTEN_LO, 6: MOLTEN, 7: MOLTEN},
        7: {3: "#2a2e33", 4: "#3a3f45", 5: "#5a6068", 6: "#3a3f45"},
    }
    for y, cells in rows.items():
        for x, col in cells.items():
            c.px(x, y, col)
    # 熔流（x7 向下）+ 飞溅辉光
    c.px(7, 7, MOLTEN_HI)
    c.px(7, 8, MOLTEN)
    c.px(6, 8, "#5a2a12")
    c.px(8, 8, "#5a2a12")
    c.px(7, 9, MOLTEN_HI)
    # 铸模（底部 x5..9, y9..10）
    c.px(5, 9, "#2a2e33")
    c.px(6, 9, MOLTEN_LO)
    c.px(8, 9, MOLTEN)
    c.px(9, 9, "#3e444c")
    c.px(5, 10, "#2a2e33")
    c.px(6, 10, "#3e444c")
    c.px(7, 10, "#3e444c")
    c.px(8, 10, "#3e444c")
    c.px(9, 10, "#2a2e33")
    # 右面板：熔池温度表（指针偏右高温）+ 高温灯 + 倾转旋钮
    c.dial(12, 4, 2.4, 115, face="#10171d", rim="brass", needle=RED)
    c.leds(11, 8, [RED], 2)
    c.knob(11, 11, pointer=300, base="brass")


def _mf_side(c):
    c.chassis("melting_furnace_side")
    # 燃气主管 + 下行支管
    c.pipe_h(2, 2, 13, "copper")
    c.pipe_v(10, 2, 9, "copper")
    # 燃烧器（右下）与火口
    c.box(9, 10, 13, 13, "#3e444c", "#1b1f23")
    c.rect(10, 11, 12, 12, "#1b1f23")
    c.hline(10, 12, 12, FIRE_O)
    c.px(11, 12, FIRE_Y)
    # 燃烧器阀体 + 红色手轮
    c.box(4, 4, 6, 6, "#6e767e", "#3e444c")
    c.vline(5, 4, 5, STEEL_HI)
    _wheel(c, 5, 9, 2.6, RED, CABLE_R_HI, RED_D, face="dark", spokes=RED, hub="brassHi")
    # 黄铜铭牌
    c.box(2, 12, 6, 13, "brass", "brassLo")
    c.hline(3, 5, 12, "brassHi")
    c.px(4, 13, "brassLo")


def _mf_top(c):
    c.chassis("melting_furnace_top")
    # 方形烟囱 + 砖衬圈 + 烟道口
    c.rect(3, 2, 12, 11, STEEL_M)
    c.frame(3, 2, 12, 11, STEEL_LO)
    c.hline(3, 12, 2, STEEL_HI)
    c.vline(3, 2, 11, STEEL_HI)
    c.rect(5, 4, 10, 9, BRICK)
    c.frame(5, 4, 10, 9, BRICK_D)
    c.px(5, 4, BRICK_L)
    c.px(6, 4, BRICK_L)
    c.px(5, 5, BRICK_L)
    c.rect(6, 5, 9, 8, "#262b31")
    c.rect(7, 6, 8, 7, "#0b0d10")
    c.px(7, 7, "#5a2a16")
    c.px(8, 7, "#7a3418")
    # 四角螺栓
    for (x, y) in ((4, 3), (11, 3), (4, 10), (11, 10)):
        c.px(x, y, "#3e444c")
    # 侧向烟道到右缘
    c.pipe_h(11, 12, 14, "steel")
    # 吊耳
    c.rect(2, 3, 2, 5, "brass")
    c.rect(13, 3, 13, 5, "brassLo")
    c.px(2, 3, "brassHi")
    # 左下拉丝通风警示条
    c.hazard(3, 12, 7, 13)


def _mf_back(c):
    c.chassis("melting_furnace_back")
    # 烟气通风百叶 + 短烟道接口
    c.box(2, 2, 8, 8, "dark", "frame")
    c.vent(3, 3, 7, 7, horizontal=True)
    c.pipe_v(4, 0, 2, "steel")
    # 黄铜铭牌（右上）
    c.rect(9, 2, 13, 5, "brass")
    c.frame(9, 2, 13, 5, "brassLo")
    c.hline(9, 13, 2, "brassHi")
    c.hline(10, 12, 3, "brassLo")
    c.hline(10, 11, 4, "brassLo")
    c.px(12, 4, "brassLo")
    # 下部警示条 + 接线盒指示灯
    c.hazard(2, 10, 7, 11)
    c.box(10, 8, 13, 10, "bodyLo", "frame")
    c.leds(10, 12, [GREEN, RED], 1)


def _mf_bottom(c):
    c.chassis("melting_furnace_bottom")
    # 耐火砖基座（错缝砌筑）
    c.rect(2, 2, 13, 13, BRICK)
    for y in (5, 8, 11):
        c.hline(2, 13, y, MORTAR)
    for x in (5, 8, 11):
        c.vline(x, 2, 4, MORTAR)
    for x in (4, 7, 10):
        c.vline(x, 6, 7, MORTAR)
        c.vline(x, 12, 13, MORTAR)
    for x in (6, 9, 12):
        c.vline(x, 9, 10, MORTAR)
    # 砖色错落
    c.rect(6, 2, 7, 4, BRICK_L)
    c.rect(2, 6, 3, 7, BRICK_D)
    c.rect(8, 6, 9, 7, BRICK_L)
    c.rect(2, 9, 5, 10, BRICK_D)
    c.rect(10, 9, 11, 10, BRICK_L)
    c.rect(5, 12, 6, 13, BRICK_L)
    c.rect(11, 12, 13, 13, BRICK_D)
    c.frame(2, 2, 13, 13, MORTAR)
    # 中央放液孔
    c.rect(7, 7, 8, 8, "#1b1f23")
    for (x, y) in ((6, 7), (6, 8), (9, 7), (9, 8), (7, 6), (8, 6), (7, 9), (8, 9)):
        c.px(x, y, "#3e444c")
    # 四角钢包角
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, STEEL_M)
        c.px(x, y, STEEL_HI)
        c.px(x + 1, y + 1, STEEL_LO)


# ═══════════════════════════════════════════════════════════════════════════
# 3. vacuum_arc_furnace 真空电弧炉
# ═══════════════════════════════════════════════════════════════════════════
def _vaf_front(c):
    c.chassis("vacuum_arc_furnace_front")
    # 真空电弧观察窗（内区 3..7 × 4..9）
    c.win(1, 2, 9, 11)
    for y in range(4, 10):
        for x in range(3, 8):
            c.px(x, y, "#0c1218")
    c.px(3, 4, "#2a3a44")
    c.px(7, 4, "#2a3a44")
    # 水冷铜夹头
    c.px(4, 4, COPPER_HI)
    c.px(5, 4, COPPER)
    c.px(6, 4, COPPER_HI)
    # 自耗电极
    c.px(5, 5, "#3a3f45")
    c.px(6, 5, "#2a2e33")
    c.px(5, 6, "#3a3f45")
    c.px(6, 6, "#2a2e33")
    c.px(3, 5, "#141c24")
    c.px(7, 5, "#141c24")
    c.px(3, 6, "#141c24")
    c.px(7, 6, "#141c24")
    # 蓝白电弧
    c.px(3, 7, "#1e3a5a")
    c.px(4, 7, "#2a6aa8")
    c.px(5, 7, ARC_B)
    c.px(6, 7, ARC_W)
    c.px(7, 7, "#2a6aa8")
    # 坩埚熔池
    c.px(3, 8, "#3e444c")
    c.px(4, 8, "#e8a040")
    c.px(5, 8, GLOW_1)
    c.px(6, 8, "#e8a040")
    c.px(7, 8, "#3e444c")
    c.px(3, 9, "#141c24")
    c.px(4, 9, "#2a2e33")
    c.px(5, 9, "#3e444c")
    c.px(6, 9, "#2a2e33")
    c.px(7, 9, "#141c24")
    # 右面板：真空表（指针低位）+ 指示灯 + 旋钮
    c.dial(12, 4, 2.4, 235, face="#10171d", rim="brass", needle=CYAN)
    c.leds(11, 8, [GREEN, CYAN], 1)
    c.knob(11, 10, pointer=90, base="brass")
    c.hazard(10, 13, 13, 13)


def _vaf_side(c):
    c.chassis("vacuum_arc_furnace_side")
    # 进气真空管（顶部）
    c.pipe_h(2, 2, 8, "steel")
    # 真空泵（圆形泵体 + 黄铜转子）
    _wheel(c, 5, 9, 3.3, STEEL_M, STEEL_HI, STEEL_LO, face="#243a4a")
    c.rect(4, 8, 6, 9, "brass")
    c.px(5, 8, "brassHi")
    c.px(4, 9, "brassLo")
    c.px(5, 9, "dark")
    for (x, y) in ((5, 6), (8, 9), (5, 12), (2, 9)):
        c.px(x, y, "#3e444c")
    c.rect(4, 5, 6, 5, "#7c858e")
    # 粗电缆（右侧红色）+ 卡箍
    c.pipe_v(11, 1, 8, "red")
    for yy in (4, 7):
        c.hline(11, 13, yy, STEEL_HI)
        c.px(12, yy, "#3e444c")
    # 接线端子箱
    c.box(10, 9, 13, 12, "bodyLo", "frame")
    c.px(11, 10, "rivet")
    c.px(12, 11, RED)


def _vaf_top(c):
    c.chassis("vacuum_arc_furnace_top")
    # 真空管（横贯底部）
    c.pipe_h(11, 1, 14, "steel")
    # 管上闸阀手轮
    _wheel(c, 12, 12, 1.8, "brass", "brassHi", "brassLo", face="dark", spokes="brass", hub="dark")
    # 电极进给杆（中轴）
    c.pipe_v(7, 1, 10, "steel")
    # 陶瓷绝缘子（顶部，套在进给杆外）
    c.rect(6, 2, 10, 4, "#d0ccc0")
    c.hline(6, 10, 3, "#9a9488")
    c.hline(6, 10, 4, "#9a9488")
    c.rect(7, 1, 9, 1, "brass")
    # 齿条齿
    for y in range(5, 11):
        if y % 2 == 0:
            c.px(6, y, STEEL_M)
            c.px(10, y, STEEL_M)
    # 左上小真空表
    c.dial(3, 3, 1.9, 240, face="#10171d", rim="brass", needle=CYAN)
    # 右侧吊耳座
    c.box(11, 4, 13, 7, "bodyLo", "frame")
    c.px(12, 5, "dark")
    c.px(12, 6, "rivet")


def _vaf_back(c):
    c.chassis("vacuum_arc_furnace_back")
    # 大真空法兰（中心，带螺栓圈）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 6.5, y - 8)
            if d > 4.95:
                continue
            if d > 4.05:
                c.px(x, y, STEEL_HI if (x - 6.5) + (y - 8) < -1.5 else STEEL_M)
            elif d > 3.1:
                c.px(x, y, "#7c858e")
            elif d > 1.4:
                c.px(x, y, "#1b1f23")
            else:
                c.px(x, y, "#0c0f12")
    for k in range(8):
        a = k * math.pi / 4.0
        c.px(round(6.5 + 4.02 * math.cos(a)), round(8 + 4.02 * math.sin(a)), "#262b31")
    c.px(7, 8, "#1e3a5a")
    c.px(6, 8, "#16304a")
    # 右侧通风格栅
    c.box(12, 3, 14, 9, "dark", "frameLo")
    c.vent(13, 4, 13, 8, horizontal=True)
    # 左上指示灯 + 左下危险条
    c.leds(3, 2, [GREEN, AMBER], 1)
    c.hazard(2, 13, 6, 13)


def _vaf_bottom(c):
    c.chassis("vacuum_arc_furnace_bottom")
    # 冷却水汇流排（蓝色主管 + 两路支管）
    c.pipe_h(5, 2, 13, "blue")
    c.pipe_v(3, 5, 10, "blue")
    c.pipe_v(10, 5, 10, "blue")
    # 中部联通管 + 红色阀轮
    c.pipe_h(8, 5, 10, "blue")
    _wheel(c, 8, 9, 1.9, RED, CABLE_R_HI, RED_D, face="dark", spokes=RED, hub="brassHi")
    # 压力表（小）
    c.dial(8, 2.4, 1.8, 60, face="#10171d", rim="brass", needle=CYAN)
    # 排放旋塞 + 端部接线盒
    c.knob(12, 11, pointer=180, base="brass")
    c.box(2, 11, 5, 13, "bodyLo", "frame")
    c.px(3, 12, "rivet")


# ═══════════════════════════════════════════════════════════════════════════
# 4. sintering_furnace 真空烧结炉
# ═══════════════════════════════════════════════════════════════════════════
def _sf_front(c):
    c.chassis("sintering_furnace_front")
    # 烧结腔观察窗（内区 3..7 × 4..9）
    c.win(1, 2, 9, 11)
    for y in range(4, 10):
        for x in range(3, 8):
            c.px(x, y, "#160f0c")
    # 两侧发热体棒（炽热辉光）
    for y, col in ((4, GLOW_1), (5, GLOW_2), (6, GLOW_2), (7, "#e8a040"), (8, GLOW_1)):
        c.px(3, y, col)
        c.px(7, y, col)
    c.px(3, 9, FIRE_D)
    c.px(7, 9, FIRE_D)
    # 炉膛顶/空腔
    for x in (4, 5, 6):
        c.px(x, 4, "#3a2014")
        c.px(x, 5, "#241812")
    # 叠放坯件（下热上温）
    c.px(4, 6, "#a87848")
    c.px(5, 6, "#d0a058")
    c.px(6, 6, "#a87848")
    c.px(4, 7, GLOW_2)
    c.px(5, 7, FIRE_Y)
    c.px(6, 7, GLOW_2)
    c.px(4, 8, "#e0a040")
    c.px(5, 8, MOLTEN_HI)
    c.px(6, 8, "#e0a040")
    # 炉床
    for x in (4, 5, 6):
        c.px(x, 9, "#2a2018")
    # 右面板：真空表（指针低位）+ 温控曲线屏 + 指示灯
    c.dial(12, 3, 2.4, 240, face="#10171d", rim="brass", needle=CYAN)
    c.crt(10, 6, 14, 10)
    c.px(11, 9, GREEN_D)
    c.px(12, 8, GREEN)
    c.px(13, 7, GREEN)
    c.leds(11, 12, [GREEN, AMBER], 1)


def _sf_side(c):
    c.chassis("sintering_furnace_side")
    # 三相电源电缆（红 / 黄 / 蓝）
    c.vline(2, 1, 5, CABLE_R_HI)
    c.vline(3, 1, 5, CABLE_R_LO)
    c.vline(4, 1, 5, CABLE_Y_HI)
    c.vline(5, 1, 5, CABLE_Y_LO)
    c.vline(6, 1, 5, CABLE_B_HI)
    c.vline(7, 1, 5, CABLE_B_LO)
    # 接线端子箱
    c.box(2, 6, 7, 9, "bodyLo", "frame")
    c.px(3, 7, "rivet")
    c.px(6, 8, "rivet")
    c.hline(4, 5, 7, "brassLo")
    c.hline(4, 5, 8, "brassLo")
    # 下行电缆 + 警示条
    c.vline(3, 10, 10, CABLE_R)
    c.vline(4, 10, 10, CABLE_R_LO)
    c.hazard(2, 11, 3, 12)
    # 冷却水管（右侧下行 + 底部左折）+ 管箍
    c.pipe_v(11, 1, 10, "blue")
    c.pipe_h(10, 5, 13, "blue")
    c.hline(11, 13, 3, STEEL_HI)
    c.px(12, 3, "#3e444c")
    # 冷却阀 + 状态灯
    c.knob(9, 10, pointer=270, base="brass")
    c.leds(5, 12, [GREEN, AMBER], 1)


def _sf_top(c):
    c.chassis("sintering_furnace_top")
    # 矩形法兰板 + 四角螺栓
    c.box(3, 3, 12, 11, "bodyLo", "frame")
    c.hline(4, 11, 3, "frameHi")
    for (x, y) in ((4, 4), (11, 4), (4, 10), (11, 10)):
        c.px(x, y, "rivet")
    # 圆形抽真空口（法兰环 + 黑孔）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 7)
            if d > 3.6:
                continue
            if d > 2.45:
                c.px(x, y, STEEL_HI if (x - 8) + (y - 7) < -0.5 else STEEL_M)
            elif d > 1.45:
                c.px(x, y, "#161a1e")
            else:
                c.px(x, y, "#080a0c")
    # 抽真空短管通到上缘
    c.pipe_v(7, 0, 2, "steel")
    c.hline(6, 10, 3, STEEL_HI)
    # 侧面小阀手轮 + 警示条
    c.knob(12, 12, pointer=270, base="brass")
    c.hazard(3, 12, 6, 13)


def _sf_back(c):
    c.chassis("sintering_furnace_back")
    # 左侧通风百叶
    c.box(2, 2, 8, 10, "dark", "frame")
    c.vent(3, 3, 7, 9, horizontal=True)
    # 右上小真空表
    c.dial(12, 4, 2.2, 70, face="#10171d", rim="brass", needle=GREEN)
    # 右中温度条 + 指示灯
    c.bar(10, 7, 13, 9, 0.65, AMBER)
    c.leds(11, 11, [GREEN, AMBER], 1)
    # 左下警示条
    c.hazard(2, 12, 7, 13)


def _sf_bottom(c):
    c.chassis("sintering_furnace_bottom")
    # 中央石墨隔热盘（多层环 + 螺栓）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 4.4:
                continue
            if d > 3.1:
                c.px(x, y, "#5a6068" if (x - 7.5) + (y - 7.5) < -1.0 else "#4a4e54")
            elif d > 1.5:
                c.px(x, y, GRAPHITE)
            else:
                c.px(x, y, "#131518")
    for (x, y) in ((7, 4), (11, 7), (7, 11), (4, 7)):
        c.px(x, y, "rivet")
    # 四角石墨隔热脚
    for (cx, cy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.rect(cx - 1, cy - 1, cx + 1, cy + 1, GRAPHITE)
        c.frame(cx - 1, cy - 1, cx + 1, cy + 1, GRAPHITE_LO)
        c.px(cx - 1, cy - 1, GRAPHITE_HI)
        c.px(cx, cy, "#131518")


# ═══════════════════════════════════════════════════════════════════════════
# 5. leaching_vat 选矿浸出槽
# ═══════════════════════════════════════════════════════════════════════════
def _lv_front(c):
    c.chassis("leaching_vat_front")
    # 浸出槽观察窗（内区 3..8 × 3..8）
    c.win(1, 1, 10, 10)
    for y in range(3, 9):
        for x in range(3, 9):
            c.px(x, y, "#141210")
    c.px(3, 3, "#3a3630")
    c.px(8, 3, "#3a3630")
    # 矿浆：液面 y4 / 槽身 y5 / 深槽 y6..y7 / 槽底 y8
    surf = {3: "#b8b050", 4: SLURRY_S, 5: SLURRY_S, 6: "#c4bc5e", 7: SLURRY_S, 8: "#b8b050"}
    body = {3: "#9a9048", 4: SLURRY_M, 5: SLURRY_M, 6: SLURRY_M, 7: SLURRY_M, 8: "#9a9048"}
    deep = {3: SLURRY_D, 4: "#8e8440", 5: SLURRY_D, 6: SLURRY_D, 7: SLURRY_D, 8: SLURRY_D}
    bot = {3: "#5e5630", 4: "#6e6634", 5: "#5e5630", 6: "#6e6634", 7: "#5e5630", 8: "#5e5630"}
    for x in range(3, 9):
        c.px(x, 4, surf[x])
        c.px(x, 5, body[x])
        c.px(x, 6, deep[x])
        c.px(x, 7, deep[x])
        c.px(x, 8, bot[x])
    # 搅拌轴（中央，自顶入浆）
    for y in range(3, 7):
        c.px(5, y, STEEL_M)
        c.px(6, y, STEEL_LO)
    # 搅拌桨叶（两层）
    c.px(4, 6, "#c8ccd2")
    c.px(7, 6, "#c8ccd2")
    c.px(4, 7, STEEL_HI)
    c.px(7, 7, STEEL_HI)
    # 气泡
    for (x, y) in ((4, 5), (7, 5), (5, 7), (8, 7)):
        c.px(x, y, SLURRY_B)
    # 右侧液位竖管 + 刻度
    c.vlevel(11, 2, 13, 10, 0.62, ACID, hi=ACID_HI)
    for y in (3, 5, 7, 9):
        c.px(14, y, STEEL_M)
    # 底部加酸管 + 红色酸阀
    c.pipe_h(11, 2, 13, "copper")
    _wheel(c, 8, 12, 1.6, RED, CABLE_R_HI, RED_D, face="dark", spokes=RED, hub="brassHi")


def _lv_side(c):
    c.chassis("leaching_vat_side")
    # 酸罐（左侧立式储罐，鼓顶 + 液位窗）
    c.rect(2, 3, 8, 12, STEEL_LO)
    c.rect(3, 2, 7, 2, STEEL_M)
    c.hline(2, 8, 3, STEEL_HI)
    c.vline(2, 4, 12, STEEL_HI)
    c.vline(8, 4, 12, "#3e444c")
    c.hline(2, 8, 12, STEEL_LO)
    c.box(4, 5, 7, 10, "dark", "frameLo")
    c.rect(5, 6, 6, 9, "#1b1f23")
    c.rect(5, 7, 6, 9, ACID)
    c.hline(5, 6, 7, ACID_HI)
    c.px(6, 9, ACID_LO)
    # 罐顶加酸口
    c.rect(4, 1, 6, 1, "brass")
    c.px(5, 1, "brassHi")
    # 底部出酸管 + 红色阀轮
    c.pipe_h(9, 8, 14, "copper")
    _wheel(c, 12, 10, 2.0, RED, CABLE_R_HI, RED_D, face="dark", spokes=RED, hub="brassHi")
    # 指示灯 + 危险条
    c.leds(11, 3, [AMBER, GREEN], 1)
    c.hazard(10, 13, 13, 13)


def _lv_top(c):
    c.chassis("leaching_vat_top")
    # 安装底板 + 四角螺栓
    c.box(2, 2, 13, 13, "bodyLo", "frame")
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.px(x, y, "rivet")
    # 搅拌电机散热罩（圆形，径向散热片）
    for y in range(16):
        for x in range(16):
            dx, dy = x - 8, y - 7.5
            d = math.hypot(dx, dy)
            if d > 4.35:
                continue
            if d > 3.75:
                if dx + dy < -1.0:
                    c.px(x, y, STEEL_HI)
                elif dx + dy < 3.0:
                    c.px(x, y, STEEL_M)
                else:
                    c.px(x, y, STEEL_LO)
            else:
                ang = math.atan2(dy, dx)
                phase = ((ang / (2.0 * math.pi)) * 16.0) % 1.0
                c.px(x, y, STEEL_LO if phase < 0.5 else STEEL_M)
    # 中心搅拌轴头（黄铜）
    _wheel(c, 8, 7.5, 1.6, "brass", "brassHi", "brassLo", face="brass", hub="dark")
    # 进线管（左上入电机罩）
    c.pipe_h(2, 2, 5, "steel")


def _lv_back(c):
    c.chassis("leaching_vat_back")
    # 左上百叶通风口 + 警示条
    c.box(2, 2, 9, 6, "dark", "frame")
    c.vent(3, 3, 8, 5, horizontal=True)
    c.hazard(2, 8, 9, 9)
    # 右上排气小表
    c.dial(12, 3, 2.0, 45, face="#10171d", rim="brass", needle=GREEN)
    # 下部排液管（竖管 + 法兰 + 黄铜阀轮）
    c.pipe_v(10, 6, 13, "steel")
    c.hline(10, 12, 9, STEEL_HI)
    c.px(11, 9, "#3e444c")
    _wheel(c, 11.5, 11, 1.9, "brass", "brassHi", "brassLo", face="dark", spokes="brass", hub="dark")
    # 左下取样旋塞 + 滴液
    c.knob(3, 11, pointer=180, base="brass")
    c.px(2, 13, ACID)


def _lv_bottom(c):
    c.chassis("leaching_vat_bottom")
    # 防渗衬板
    c.box(2, 2, 13, 13, "#5a5e32", "#2a2c18")
    # 防渗膜上的酸液残迹
    for (x, y) in ((4, 4), (4, 11), (11, 4), (11, 11), (8, 3), (3, 8)):
        c.px(x, y, ACID_LO)
    # 围堰格栅（钢条）
    c.vline(5, 3, 12, "#3a3f45")
    c.vline(6, 3, 12, "#6a7278")
    c.vline(9, 3, 12, "#3a3f45")
    c.vline(10, 3, 12, "#6a7278")
    c.hline(3, 12, 5, "#2e3339")
    c.hline(3, 12, 6, "#6a7278")
    c.hline(3, 12, 9, "#2e3339")
    c.hline(3, 12, 10, "#6a7278")
    # 中央集液口
    c.rect(7, 7, 8, 8, "#101316")
    for (x, y) in ((6, 7), (6, 8), (9, 7), (9, 8), (7, 6), (8, 6), (7, 9), (8, 9)):
        c.px(x, y, "#5a6068")


# ═══════════════════════════════════════════════════════════════════════════
# 6. lathe 车床
# ═══════════════════════════════════════════════════════════════════════════
def _lt_front(c):
    c.chassis("lathe_front")
    # 卡盘 + 工件 + 车刀观察窗（内区 3..7 × 4..9）
    c.win(1, 2, 9, 11)
    for y in range(4, 10):
        for x in range(3, 8):
            c.px(x, y, GLASS_D)
    # 卡盘盘体 + 上下卡爪（左）
    c.px(3, 5, "#3e444c")
    c.px(3, 6, "#5a6068")
    c.px(3, 7, "#5a6068")
    c.px(3, 8, "#3e444c")
    c.px(4, 5, STEEL_M)
    c.px(4, 6, STEEL_HI)
    c.px(4, 7, STEEL_M)
    c.px(4, 8, STEEL_M)
    # 旋转工件（水平轴 y6..y7）
    c.px(5, 6, STEEL_HI)
    c.px(6, 6, WHITE)
    c.px(7, 6, STEEL_HI)
    c.px(5, 7, "#7c858e")
    c.px(6, 7, STEEL_M)
    c.px(7, 7, "#7c858e")
    # 车刀（右下，刀尖抵住工件）
    c.px(5, 9, "#2a2e33")
    c.px(6, 9, "#3e444c")
    c.px(7, 9, STEEL_LO)
    c.px(6, 8, STEEL_M)
    c.px(7, 8, GOLD)
    # 飞溅切屑
    for (x, y, col) in ((3, 4, "#c8ccd0"), (4, 4, WHITE), (6, 4, "#d0d4d8"), (7, 4, "#c8ccd0"),
                        (7, 5, "#c8ccd0")):
        c.px(x, y, col)
    # 右面板：主轴转速表 + 指示灯 + 进给手轮
    c.dial(12, 4, 2.4, 35, face="#10171d", rim="brass", needle=GREEN)
    c.leds(11, 8, [GREEN], 1)
    _wheel(c, 12, 11, 2.0, "brass", "brassHi", "brassLo", face="dark", spokes="brass", hub="brassHi")
    # 底部冷却液管 + 喷嘴滴液
    c.pipe_h(12, 2, 5, "blue")
    c.px(6, 12, COOL_HI)
    c.px(6, 13, COOL)


def _lt_side(c):
    c.chassis("lathe_side")
    # 接屑盘（左上，带切屑）
    c.box(2, 2, 8, 5, "#4a5058", "#101316")
    c.hline(3, 7, 2, "#7c858e")
    for (x, y, col) in ((3, 4, "#c8ccd0"), (5, 3, WHITE), (6, 4, STEEL_M), (7, 3, "#c8ccd0")):
        c.px(x, y, col)
    # 状态灯
    c.leds(3, 7, [GREEN, AMBER], 1)
    # 冷却液箱（左下，带液位窗）
    c.box(2, 9, 8, 13, COOL_LO, "#101316")
    c.rect(3, 10, 7, 12, "#2e6a80")
    c.hline(3, 7, 10, COOL)
    c.px(4, 11, COOL_HI)
    c.px(5, 11, COOL_HI)
    c.px(4, 12, COOL_LO)
    # 冷却液管（右侧下行 + 底部左折回冷却液箱）
    c.pipe_v(11, 1, 10, "blue")
    c.pipe_h(10, 8, 13, "blue")


def _lt_top(c):
    c.chassis("lathe_top")
    # 拨杆槽板（顶部）+ 两根黄铜拨杆
    c.box(3, 1, 13, 4, "#101316", "frame")
    c.hline(4, 12, 2, "#262b31")
    c.rect(4, 3, 12, 3, "#262b31")
    c.knob(4, 2, pointer=270, base="brass")
    c.knob(9, 2, pointer=90, base="brass")
    # 主轴箱齿轮对（剖视，大小齿轮啮合）
    _gear(c, 6, 9, 3.2, 2.4, 1.0, 8, STEEL_M, STEEL_HI, STEEL_LO, tooth=STEEL_HI, hub="brassHi")
    _gear(c, 11, 10, 2.2, 1.6, 0.7, 6, COPPER, COPPER_HI, COPPER_LO, tooth=COPPER_HI, hub="brassHi")
    for (x, y) in ((2, 13), (13, 13), (2, 5), (13, 6)):
        c.px(x, y, "rivet")


def _lt_back(c):
    c.chassis("lathe_back")
    # 电机（左，带散热片与风扇罩）
    c.rect(3, 4, 7, 10, STEEL_M)
    c.hline(3, 7, 4, STEEL_HI)
    c.hline(3, 7, 10, STEEL_LO)
    c.hline(3, 7, 6, STEEL_LO)
    c.hline(3, 7, 8, STEEL_LO)
    c.rect(1, 4, 2, 10, "#3e444c")
    for y in (5, 7, 9):
        c.hline(1, 2, y, "#6a7278")
    # 输出轴
    c.hline(8, 9, 7, STEEL_HI)
    c.px(9, 7, "#3e444c")
    # 黄铜铭牌（右上）
    c.rect(10, 2, 13, 5, "brass")
    c.frame(10, 2, 13, 5, "brassLo")
    c.hline(10, 13, 2, "brassHi")
    c.hline(11, 12, 3, "brassLo")
    c.hline(11, 12, 4, "brassLo")
    # 散热栅（右下）
    c.box(10, 7, 13, 10, "dark", "frameLo")
    c.vent(11, 8, 12, 9, horizontal=True)
    # 警示条 + 指示灯
    c.hazard(3, 12, 7, 13)
    c.leds(11, 12, [GREEN, AMBER], 1)


def _lt_bottom(c):
    c.chassis("lathe_bottom")
    # 接屑盘（横向长槽）
    c.box(2, 6, 13, 9, "#3a3f45", "#101316")
    c.hline(3, 12, 6, "#5a6068")
    for (x, y, col) in ((4, 8, "#c8ccd0"), (5, 7, STEEL_M), (6, 7, WHITE), (8, 8, STEEL_M),
                        (10, 7, "#c8ccd0"), (11, 8, WHITE)):
        c.px(x, y, col)
    c.px(8, 7, COOL)
    c.px(9, 8, COOL_LO)
    # 四角调平脚（圆脚 + 黄铜螺柱）
    for (cx, cy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                if d <= 1.85:
                    c.px(x, y, STEEL_LO if d > 1.2 else STEEL_M)
        c.px(cx, cy, "brassHi")
        c.px(cx - 1, cy - 1, STEEL_HI)


# ═══════════════════════════════════════════════════════════════════════════
# 7. machine_tool 卧式铣床
# ═══════════════════════════════════════════════════════════════════════════
def _mt_front(c):
    c.chassis("machine_tool_front")
    # 卧式铣刀 + 工作台观察窗（内区 3..9 × 3..7）
    c.win(1, 1, 11, 9)
    for y in range(3, 8):
        for x in range(3, 10):
            c.px(x, y, GLASS_D)
    # 刀杆（顶部横贯）
    for x in range(3, 10):
        c.px(x, 3, STEEL_LO if x in (3, 9) else STEEL_M)
    # 卧式铣刀盘 + 齿
    c.px(4, 4, "#c8ccd0")      # 飞溅切屑
    c.px(5, 4, STEEL_HI)
    c.px(6, 4, "#d0d6dc")
    c.px(7, 4, STEEL_HI)
    c.px(8, 4, WHITE)          # 飞溅切屑
    c.px(4, 5, "#d0d6dc")      # 齿
    c.px(5, 5, STEEL_M)
    c.px(6, 5, STEEL_HI)       # 轴毂
    c.px(7, 5, STEEL_M)
    c.px(8, 5, "#d0d6dc")      # 齿
    # 工件（被铣削的平面）
    c.px(3, 6, "#7c858e")
    c.px(4, 6, STEEL_M)
    c.px(5, 6, "#9aa2aa")
    c.px(6, 6, STEEL_HI)
    c.px(7, 6, "#9aa2aa")
    c.px(8, 6, STEEL_M)
    c.px(9, 6, "#7c858e")
    # 工作台 T 型槽
    c.px(3, 7, "#3e444c")
    c.px(4, 7, STEEL_LO)
    c.px(5, 7, "#101316")
    c.px(6, 7, STEEL_LO)
    c.px(7, 7, "#101316")
    c.px(8, 7, STEEL_LO)
    c.px(9, 7, "#3e444c")
    # 右侧竖排状态灯
    c.leds(13, 3, [GREEN], 1)
    c.leds(13, 5, [AMBER], 1)
    c.leds(13, 7, [RED], 1)
    # 底部：进给刻度表 + 丝杠手轮 + 调节旋钮
    c.box(2, 10, 6, 12, "screen", "frameLo")
    c.vline(3, 10, 11, "#c8ccd0")
    c.px(4, 10, STEEL_M)
    c.vline(5, 10, 11, "#c8ccd0")
    _wheel(c, 8.5, 11.5, 2.0, "brass", "brassHi", "brassLo", face="dark", spokes="brass", hub="brassHi")
    c.knob(12, 11, pointer=45, base="brass")
    c.hazard(2, 13, 6, 13)


def _mt_side(c):
    c.chassis("machine_tool_side")
    # 电机（左，水平散热片 + 黄铜端盖）
    c.rect(2, 5, 5, 10, STEEL_M)
    c.hline(2, 5, 5, STEEL_HI)
    c.hline(2, 5, 10, STEEL_LO)
    c.hline(2, 5, 7, STEEL_LO)
    c.hline(2, 5, 9, STEEL_LO)
    c.vline(6, 5, 10, "brass")
    c.px(6, 5, "brassHi")
    c.px(6, 10, "brassLo")
    # 电源接线管（顶部进入电机）
    c.pipe_v(3, 1, 4, "steel")
    # 输出轴
    c.px(7, 7, STEEL_HI)
    c.px(7, 8, STEEL_M)
    # 皮带罩（右侧）
    c.rect(8, 3, 13, 12, "frame")
    c.frame(8, 3, 13, 12, "frameLo")
    c.hline(9, 12, 3, "frameHi")
    c.vline(8, 4, 11, "frameHi")
    for (x, y) in ((8, 3), (13, 3), (8, 12), (13, 12)):
        c.px(x, y, "body")
    # 罩上轴承座
    _wheel(c, 10.5, 7.5, 1.9, STEEL_LO, STEEL_M, "#3e444c", face="#3e444c", hub="brassHi")
    # 罩壳螺栓
    for (x, y) in ((9, 4), (12, 4), (9, 11), (12, 11)):
        c.px(x, y, "rivet")
    # 底部危险条
    c.hazard(2, 12, 5, 13)


def _mt_top(c):
    c.chassis("machine_tool_top")
    # 主轴箱（左中大方块）
    c.box(2, 2, 10, 10, "bodyLo", "frame")
    c.hline(3, 9, 2, "frameHi")
    c.vline(9, 4, 8, "frameLo")
    # 主轴端面（圆形 + 黄铜轴头）
    _wheel(c, 5.5, 6, 2.8, STEEL_M, STEEL_HI, STEEL_LO, face="#3e444c")
    c.rect(5, 5, 6, 6, "brass")
    c.px(5, 5, "brassHi")
    c.px(6, 6, "brassLo")
    c.px(5, 6, "dark")
    c.px(3, 3, "rivet")
    c.px(9, 9, "rivet")
    # 悬臂（向右伸出）+ 心轴
    c.hline(10, 14, 4, STEEL_HI)
    c.hline(10, 14, 8, STEEL_M)
    c.rect(10, 5, 14, 7, "#2a2e33")
    c.hline(10, 14, 6, STEEL_M)
    # 变速拨杆 + 底部警示条
    c.knob(11, 12, pointer=90, base="brass")
    c.px(12, 11, STEEL_HI)
    c.hazard(2, 12, 8, 13)


def _mt_back(c):
    c.chassis("machine_tool_back")
    # 电气箱门板
    c.box(2, 2, 13, 12, "body", "frame")
    # 铰链（左侧）
    for y in (4, 7, 10):
        c.px(2, y, "frameLo")
        c.px(3, y, "frameLo")
    # 大百叶散热栅
    c.box(4, 3, 8, 11, "dark", "frameLo")
    c.vent(5, 4, 7, 10, horizontal=True)
    # 黄黑警示贴
    c.rect(10, 3, 12, 5, AMBER)
    c.frame(10, 3, 12, 5, "#3a2a10")
    c.px(11, 4, "#1b1f23")
    # 黄铜门把手
    c.vline(12, 6, 9, "brass")
    c.px(12, 6, "brassHi")
    c.px(12, 9, "brassLo")
    # 指示灯
    c.leds(10, 11, [GREEN, RED], 1)


def _mt_bottom(c):
    c.chassis("machine_tool_bottom")
    # 接屑盘（整面浅盘 + 两道排液槽）
    c.box(2, 3, 13, 12, "#3a3f45", "#101316")
    c.rect(3, 4, 12, 11, "#2a2e33")
    c.hline(4, 11, 6, "#101316")
    c.hline(4, 11, 9, "#101316")
    # 切屑
    for (x, y, col) in ((4, 5, "#c8ccd0"), (6, 4, WHITE), (9, 5, STEEL_M), (11, 4, "#c8ccd0"),
                        (5, 7, WHITE), (8, 7, "#c8ccd0"), (10, 7, STEEL_M),
                        (4, 10, "#c8ccd0"), (7, 10, STEEL_M), (11, 10, WHITE), (9, 11, "#c8ccd0")):
        c.px(x, y, col)
    # 冷却液积液
    c.px(6, 8, COOL_HI)
    c.px(7, 8, COOL)
    # 四角方形调平脚
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, STEEL_M)
        c.px(x, y, STEEL_HI)
        c.px(x + 1, y + 1, STEEL_LO)


# ── 导出 ───────────────────────────────────────────────────────────────────
DESIGNS = {
    "roasting_kiln": {
        "desc": "倾斜回转窑焙烧矿石，氧化/还原转化为下一工序原料。",
        "front": _rk_front, "side": _rk_side, "top": _rk_top, "back": _rk_back, "bottom": _rk_bottom,
    },
    "melting_furnace": {
        "desc": "熔炼金属并倾转坩埚浇铸成锭/坯。",
        "front": _mf_front, "side": _mf_side, "top": _mf_top, "back": _mf_back, "bottom": _mf_bottom,
    },
    "vacuum_arc_furnace": {
        "desc": "真空下自耗电极电弧熔炼活泼/难熔金属。",
        "front": _vaf_front, "side": _vaf_side, "top": _vaf_top, "back": _vaf_back, "bottom": _vaf_bottom,
    },
    "sintering_furnace": {
        "desc": "真空/气氛下高温烧结粉末坯件致密化。",
        "front": _sf_front, "side": _sf_side, "top": _sf_top, "back": _sf_back, "bottom": _sf_bottom,
    },
    "leaching_vat": {
        "desc": "酸/碱溶液浸出矿浆，把目标金属转入液相。",
        "front": _lv_front, "side": _lv_side, "top": _lv_top, "back": _lv_back, "bottom": _lv_bottom,
    },
    "lathe": {
        "desc": "主轴夹持旋转工件，车刀车削轴/套类零件。",
        "front": _lt_front, "side": _lt_side, "top": _lt_top, "back": _lt_back, "bottom": _lt_bottom,
    },
    "machine_tool": {
        "desc": "卧式铣刀旋转铣削平面、台阶与沟槽。",
        "front": _mt_front, "side": _mt_side, "top": _mt_top, "back": _mt_back, "bottom": _mt_bottom,
    },
}
