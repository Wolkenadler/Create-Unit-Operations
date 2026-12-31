# -*- coding: utf-8 -*-
"""M11：冶金前三台（roasting_kiln / melting_furnace / vacuum_arc_furnace）
中控台 16×16 五面逐像素绘制（每台 5 面独立作画，特征元件随机器功能）。

  roasting_kiln       倾斜回转窑：剖面窗（倾斜筒体+火焰+料层+耐火内衬）+窑温表 / 齿圈托轮 / 排烟管 / 驱动电机 / 托轮支座
  melting_furnace     熔铸炉：倾出窗（倾转坩埚+熔流+铸模）+熔池温度表 / 燃烧器阀+燃气管 / 烟囱 / 烟气通风+铭牌 / 耐火砖基座
  vacuum_arc_furnace  真空电弧炉：电弧窗（自耗电极+蓝白弧+坩埚熔池）+真空表 / 真空泵+粗电缆 / 真空管+电极进给杆 / 真空法兰+通风 / 冷却水汇流排
公共画布/色板/元件来自 console_term_lib；图案用字面色（每通道 ≤ 238）。
"""
import math

from console_term_lib import *

# ── 本模块图案字面色（全部 ≤ #ee）──────────────────────────────────────────
FIRE_Y = "#eec850"
FIRE_O = "#e0873c"
FIRE_R = "#c04a22"
FIRE_D = "#7a2c14"
MOLT_HI = "#eed878"
MOLT = "#eeb040"
MOLT_LO = "#d07a2e"
MOLT_D = "#a0501e"
REFRA_L = "#c8b490"
REFRA_M = "#9a8868"
REFRA_D = "#7a6a52"
BRICK = "#a85a3c"
BRICK_D = "#8e4c34"
BRICK_L = "#b86a48"
MORTAR = "#3a2a22"
SHELL_D = "#2a2e33"
SHELL_L = "#3a3f45"
SHELL_M = "#5a6068"
SHELL_HI = "#8a929a"
RFC_DARK = "#140e0c"
MF_BG = "#160d0a"
ARC_W = "#c4e4ec"
ARC_M = "#2a78b8"
ARC_D = "#163a5a"
CABLE_HI = "#e06a50"
CABLE_LO = "#7a2a1c"


# ── 本模块内部小工具 ───────────────────────────────────────────────────────
def _wheel(c, cx, cy, r, rim, hi, lo, face="dark", spokes=None, hub=None):
    """圆形轮/托轮/手轮：rim 外圈（左上受光），face 盘面，spokes 十字辐条，hub 轴心。"""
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
    """圆形齿轮/齿圈：外圈轮齿交替 tooth/lo，轮体 col（左上 hi 受光），轴心 hub。"""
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


# ═══════════════════════════════════════════════════════════════════════════
# 1. roasting_kiln 焙烧回转窑
# ═══════════════════════════════════════════════════════════════════════════
def _roasting_kiln_front(c):
    c.chassis("roasting_kiln_front")
    # 右侧剖面观察窗（内区 x8..12, y3..10）
    c.win(6, 1, 13, 12)
    for y in range(3, 11):
        for x in range(8, 13):
            c.px(x, y, RFC_DARK)
    # 倾斜回转窑筒体：5 行厚（上内衬 / 外焰 / 焰芯 / 焙烧料层 / 下内衬）
    top = {8: 6, 9: 5, 10: 5, 11: 4, 12: 4}
    lining = {8: REFRA_L, 9: REFRA_M, 10: REFRA_L, 11: REFRA_M, 12: REFRA_L}
    flame_out = {8: FIRE_R, 9: FIRE_Y, 10: FIRE_Y, 11: "#e8c050", 12: FIRE_Y}
    flame_core = {8: FIRE_D, 9: FIRE_O, 10: FIRE_Y, 11: FIRE_Y, 12: FIRE_O}
    ore = {8: "#8a5a34", 9: "#b86c30", 10: MOLT_LO, 11: "#e89840", 12: "#e89840"}
    for x in range(8, 13):
        t = top[x]
        c.px(x, t, lining[x])
        c.px(x, t + 1, flame_out[x])
        c.px(x, t + 2, flame_core[x])
        c.px(x, t + 3, ore[x])
        c.px(x, t + 4, REFRA_D if x % 2 == 0 else REFRA_M)
    # 窑体上方余热烟气（自由区）
    c.px(8, 5, "#3a2014")
    c.px(8, 4, "#4a2818")
    c.px(9, 4, "#5a3220")
    c.px(10, 3, "#4a2c1e")
    c.px(11, 3, "#3a2a20")
    c.px(12, 3, "#2a1c14")
    # 窑底滚圈（胎带）+ 托轮 + 托轮座
    c.px(9, 10, "brass")
    c.px(10, 10, "brassLo")
    c.px(11, 9, STEEL_HI)
    c.px(12, 9, STEEL_LO)
    c.px(11, 10, "#3e444c")
    c.px(12, 10, "#2a2e33")
    # 左侧面板：窑温表（高位）+ 指示灯 + 调节旋钮 + 黄铜铭牌
    c.dial(3, 3, 2.2, 68, face="#10171d", rim="brass", needle=AMBER)
    c.leds(2, 7, [GREEN, AMBER], 1)
    c.knob(1, 9, pointer=40, base="brass")
    c.rect(1, 12, 5, 13, "brass")
    c.hline(1, 5, 12, "brassHi")
    c.hline(1, 5, 13, "brassLo")
    c.px(2, 13, "brassLo")
    # 窗下警示条
    c.hazard(8, 13, 12, 13)


def _roasting_kiln_side(c):
    c.chassis("roasting_kiln_side")
    # 顶部进料罩（漏斗 + 溜槽入窑）
    c.rect(10, 1, 12, 1, "#2a2e33")
    c.hline(9, 13, 2, STEEL_M)
    c.px(9, 2, STEEL_HI)
    c.px(13, 2, STEEL_LO)
    c.hline(10, 12, 3, STEEL_LO)
    c.px(10, 3, STEEL_M)
    c.px(11, 3, "#1b1f23")
    c.px(11, 4, "#3e444c")
    # 上托轮（压在齿圈顶部）
    _wheel(c, 4, 4, 1.8, STEEL_M, STEEL_HI, STEEL_LO, face=STEEL_LO, hub="brass")
    # 大齿圈（窑体传动）
    _gear(c, 6, 9, 4.2, 3.2, 1.3, 10, STEEL_M, STEEL_HI, STEEL_LO, tooth=COPPER_HI, hub="brassHi")
    # 传动小齿轮（与齿圈啮合）
    _gear(c, 11, 11, 2.2, 1.5, 0.6, 6, COPPER, COPPER_HI, COPPER_LO, tooth=COPPER_HI, hub="brassHi")
    # 状态灯 + 黄铜轴承盖板
    c.leds(12, 6, [GREEN], 1)
    c.rect(12, 8, 13, 9, "brass")
    c.hline(12, 13, 8, "brassHi")
    c.px(13, 9, "brassLo")


def _roasting_kiln_top(c):
    c.chassis("roasting_kiln_top")
    # 圆形排烟筒（俯视：钢法兰 + 烟道内衬 + 烟道孔）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 4.5, y - 5.5)
            if d > 3.9:
                continue
            if d > 3.1:
                s = (x - 4.5) + (y - 5.5)
                c.px(x, y, STEEL_HI if s < -0.6 else (STEEL_LO if s > 1.2 else STEEL_M))
            elif d > 2.0:
                c.px(x, y, "#262b31" if (x + y) % 2 == 0 else "#1e2228")
            else:
                c.px(x, y, "#0b0d10")
    # 烟道内余烬
    c.px(4, 6, "#5a2a16")
    c.px(5, 5, "#7a3418")
    # 法兰螺栓
    for k in range(6):
        a = k * math.pi / 3.0 + 0.4
        c.px(round(4.5 + 3.5 * math.cos(a)), round(5.5 + 3.5 * math.sin(a)), "#3e444c")
    # 横向排烟管接到右缘 + 管法兰
    c.pipe_h(4, 8, 13, "steel")
    c.rect(10, 3, 11, 7, STEEL_M)
    c.hline(10, 11, 3, STEEL_HI)
    c.hline(10, 11, 7, STEEL_LO)
    c.px(10, 5, "#3e444c")
    # 烟道闸门旋钮（右上）
    c.knob(11, 1, pointer=270, base="brass")
    # 检查门（左下）
    c.box(2, 9, 6, 13, "bodyLo", "frame")
    c.px(3, 10, "rivet")
    c.px(5, 12, "rivet")
    c.hline(3, 5, 11, "brass")
    c.px(3, 11, "brassLo")
    c.px(5, 11, "brassHi")
    c.px(4, 12, "dark")
    # 散热栅（右下）
    c.box(9, 9, 13, 13, "dark", "frameLo")
    c.vent(10, 10, 12, 12, horizontal=True)


def _roasting_kiln_back(c):
    c.chassis("roasting_kiln_back")
    # 状态灯
    c.leds(2, 2, [GREEN, AMBER], 1)
    # 减速箱 + 油位观察窗（左）
    c.box(2, 4, 6, 8, "bodyLo", "frame")
    c.px(3, 5, "rivet")
    c.px(5, 7, "rivet")
    c.rect(3, 6, 4, 7, "dark")
    c.px(3, 7, AMBER_D)
    c.px(4, 7, AMBER)
    # 输出联轴节
    c.hline(6, 8, 6, STEEL_HI)
    c.rect(7, 5, 7, 7, "#3e444c")
    c.px(7, 6, STEEL_HI)
    # 驱动电机（右：散热筋 + 黄铜端盖）
    c.rect(8, 5, 13, 11, STEEL_M)
    c.hline(8, 13, 5, STEEL_HI)
    c.hline(8, 13, 11, STEEL_LO)
    c.vline(10, 6, 10, STEEL_LO)
    c.vline(12, 6, 10, STEEL_LO)
    c.vline(8, 5, 11, "brass")
    c.px(8, 5, "brassHi")
    c.px(8, 11, "brassLo")
    # 电机顶部排风栅
    c.box(9, 1, 13, 4, "dark", "frameLo")
    c.vent(10, 2, 12, 3, horizontal=True)
    # 底部进风栅
    c.box(2, 10, 6, 13, "dark", "frameLo")
    c.vent(3, 11, 5, 12, horizontal=True)
    # 底部警示条
    c.hazard(10, 12, 13, 13)


def _roasting_kiln_bottom(c):
    c.chassis("roasting_kiln_bottom")
    # 四角地脚板 + 锚栓
    for (x, y) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(x, y, x + 2, y + 2, "bodyLo")
        c.frame(x, y, x + 2, y + 2, "frame")
        c.px(x + 1, y + 1, "rivet")
    # 横向承重梁
    c.rect(2, 6, 13, 9, "bodyLo")
    c.frame(2, 6, 13, 9, "frame")
    c.hline(3, 12, 9, "frameLo")
    # 两对托轮（左 / 右）
    _wheel(c, 4.5, 7.5, 2.7, STEEL_M, STEEL_HI, STEEL_LO, face="#3e444c", spokes=STEEL_LO, hub="brassHi")
    _wheel(c, 10.5, 7.5, 2.7, STEEL_M, STEEL_HI, STEEL_LO, face="#3e444c", spokes=STEEL_LO, hub="brassHi")


# ═══════════════════════════════════════════════════════════════════════════
# 2. melting_furnace 熔铸炉
# ═══════════════════════════════════════════════════════════════════════════
def _melting_furnace_front(c):
    c.chassis("melting_furnace_front")
    # 熔液倾出窗（内区 x3..8, y3..10）
    c.win(1, 1, 10, 12)
    for y in range(3, 11):
        for x in range(3, 9):
            c.px(x, y, MF_BG)
    # 倾转坩埚（向右倾出）+ 熔流 + 下方铸模
    g = {
        3: {4: "#2a2e33", 5: "#5a6068", 6: "#8a929a"},
        4: {3: "#2a2e33", 4: MOLT_LO, 5: MOLT, 6: MOLT, 7: "#5a6068"},
        5: {3: "#2a2e33", 4: MOLT_LO, 5: MOLT, 6: MOLT_HI, 7: MOLT_HI},
        6: {3: "#2a2e33", 4: "#5a6068", 5: MOLT_LO, 6: MOLT, 7: MOLT_HI},
        7: {4: "#2a2e33", 5: "#2a2e33", 6: "#5a6068", 7: MOLT_HI},
        8: {7: MOLT_HI},
        9: {4: "#2a2e33", 5: "#3a3f45", 6: "#3a3f45", 7: MOLT_HI, 8: "#2a2e33"},
        10: {4: "#2a2e33", 5: MOLT_LO, 6: MOLT, 7: MOLT_LO, 8: "#2a2e33"},
    }
    for y, cells in g.items():
        for x, col in cells.items():
            c.px(x, y, col)
    # 炉口余热辉光
    c.px(3, 8, "#2a140c")
    c.px(3, 9, "#2a140c")
    c.px(8, 8, "#2a140c")
    # 右侧面板：熔池温度表（高温红针）+ 高温灯 + 倾转旋钮 + 黄铜铭牌
    c.dial(12.5, 3, 2.0, 118, face="#10171d", rim="brass", needle=RED)
    c.leds(12, 7, [RED], 1)
    c.knob(11, 9, pointer=120, base="brass")
    c.rect(11, 12, 13, 13, "brass")
    c.hline(11, 13, 12, "brassHi")
    c.hline(11, 13, 13, "brassLo")
    c.px(12, 13, "brassLo")
    # 窗下警示条
    c.hazard(2, 13, 9, 13)


def _melting_furnace_side(c):
    c.chassis("melting_furnace_side")
    # 燃气主干管（上部横贯）+ 管法兰
    c.pipe_h(2, 2, 13, "copper")
    c.rect(8, 1, 9, 5, STEEL_M)
    c.hline(8, 9, 1, STEEL_HI)
    c.hline(8, 9, 5, STEEL_LO)
    c.px(8, 3, "#3e444c")
    # 燃烧器燃气支管（右侧下行）+ 管箍
    c.pipe_v(11, 2, 7, "copper")
    c.rect(11, 5, 13, 5, STEEL_M)
    c.px(11, 5, STEEL_HI)
    c.px(13, 5, STEEL_LO)
    # 燃烧器本体 + 火口喷焰（向左）
    c.rect(10, 8, 13, 12, "#3e444c")
    c.frame(10, 8, 13, 12, "#1b1f23")
    c.hline(11, 12, 8, STEEL_HI)
    c.px(12, 10, STEEL_M)
    c.px(13, 11, STEEL_LO)
    c.vline(9, 9, 11, "#0c0f12")
    c.px(9, 9, FIRE_Y)
    c.px(9, 10, FIRE_O)
    c.px(9, 11, FIRE_R)
    # 燃烧器阀体 + 黄铜阀盖 + 红色手轮
    c.rect(4, 5, 7, 6, "#6e767e")
    c.hline(4, 7, 5, "#8a929a")
    c.hline(4, 7, 6, "#3e444c")
    c.hline(5, 6, 4, "brass")
    _wheel(c, 5.5, 9, 2.6, RED, CABLE_HI, CABLE_LO, face="dark", spokes=RED, hub="brassHi")
    # 黄铜铭牌（左下）
    c.rect(2, 12, 7, 13, "brass")
    c.hline(2, 7, 12, "brassHi")
    c.hline(2, 7, 13, "brassLo")
    c.px(3, 13, "brassLo")
    c.px(5, 13, "brassLo")


def _melting_furnace_top(c):
    c.chassis("melting_furnace_top")
    # 圆形烟囱俯视：钢法兰 + 耐火砖衬圈 + 烟道口
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 7)
            if d > 5.2:
                continue
            if d > 4.3:
                s = (x - 8) + (y - 7)
                c.px(x, y, STEEL_HI if s < -1.5 else (STEEL_LO if s > 2.0 else STEEL_M))
            elif d > 3.3:
                c.px(x, y, "#6a7278" if (x + y) % 2 == 0 else "#565e66")
            elif d > 2.2:
                c.px(x, y, BRICK if (x - y) % 2 == 0 else BRICK_D)
            elif d > 1.0:
                c.px(x, y, "#1a1418")
            else:
                c.px(x, y, "#0b0d10")
    # 烟口余烬
    c.px(8, 8, "#e0873c")
    c.px(9, 7, "#a04f1e")
    c.px(7, 8, "#7a3418")
    # 法兰螺栓
    for k in range(8):
        a = k * math.pi / 4.0 + math.pi / 8.0
        c.px(round(8 + 4.75 * math.cos(a)), round(7 + 4.75 * math.sin(a)), "#262b31")
    # 左侧横向烟道 + 连接法兰
    c.pipe_h(11, 2, 5, "steel")
    c.rect(5, 10, 6, 13, STEEL_M)
    c.hline(5, 6, 10, STEEL_HI)
    c.hline(5, 6, 13, STEEL_LO)
    # 烟道闸门手轮（右上）
    c.knob(11, 2, pointer=270, base="brass")
    # 右下警示条
    c.hazard(10, 13, 13, 13)


def _melting_furnace_back(c):
    c.chassis("melting_furnace_back")
    # 左上烟气出口短管 + 法兰
    c.pipe_v(2, 1, 3, "steel")
    c.rect(2, 4, 6, 5, STEEL_M)
    c.hline(2, 6, 4, STEEL_HI)
    c.hline(2, 6, 5, STEEL_LO)
    c.px(6, 5, STEEL_LO)
    # 黄铜铭牌（左中）
    c.rect(2, 7, 6, 9, "brass")
    c.frame(2, 7, 6, 9, "brassLo")
    c.hline(2, 6, 7, "brassHi")
    c.px(3, 8, "brassLo")
    c.px(5, 8, "brassLo")
    c.px(4, 9, "brassLo")
    # 右侧大百叶通风栅
    c.box(8, 2, 13, 9, "dark", "frame")
    c.vent(9, 3, 12, 8, horizontal=True)
    # 状态灯 + 警示条
    c.leds(9, 11, [GREEN, RED], 1)
    c.hazard(8, 12, 13, 13)
    c.hazard(2, 11, 6, 12)


def _melting_furnace_bottom(c):
    c.chassis("melting_furnace_bottom")
    # 耐火砖基座（错缝砌筑）
    c.rect(2, 2, 13, 13, BRICK)
    for y in (5, 8, 11):
        c.hline(2, 13, y, MORTAR)
    for (x, y0, y1) in ((5, 2, 4), (9, 2, 4), (4, 6, 7), (7, 6, 7), (11, 6, 7),
                        (5, 9, 10), (8, 9, 10), (11, 9, 10),
                        (4, 12, 13), (8, 12, 13), (11, 12, 13)):
        c.vline(x, y0, y1, MORTAR)
    c.frame(2, 2, 13, 13, MORTAR)
    c.px(3, 3, BRICK_L)
    c.px(10, 3, BRICK_L)
    c.px(6, 7, BRICK_D)
    c.px(3, 10, BRICK_L)
    c.px(12, 12, BRICK_D)
    # 中央出铁口（钢圈 + 高温残液）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 2.95:
                continue
            if d > 2.15:
                s = (x - 7.5) + (y - 7.5)
                c.px(x, y, STEEL_HI if s < -0.8 else (STEEL_LO if s > 1.2 else STEEL_M))
            elif d > 1.35:
                c.px(x, y, "#2a1a12")
            else:
                c.px(x, y, MOLT if (x + y) % 2 == 0 else MOLT_HI)
    # 出铁槽（向右下斜出）
    for (x, y, col) in ((9, 10, "#1b1f23"), (10, 11, "#1b1f23"), (11, 12, "#1b1f23"), (12, 13, "#1b1f23"),
                        (10, 10, MOLT_LO), (11, 11, MOLT), (12, 12, MOLT_HI)):
        c.px(x, y, col)
    # 四角钢包角
    for (cx, cy, dx, dy) in ((2, 2, 1, 1), (13, 2, -1, 1), (2, 13, 1, -1), (13, 13, -1, -1)):
        c.px(cx, cy, STEEL_HI)
        c.px(cx + dx, cy, STEEL_M)
        c.px(cx, cy + dy, STEEL_M)
        c.px(cx + dx, cy + dy, STEEL_LO)


# ═══════════════════════════════════════════════════════════════════════════
# 3. vacuum_arc_furnace 真空电弧炉
# ═══════════════════════════════════════════════════════════════════════════
def _vacuum_arc_furnace_front(c):
    c.chassis("vacuum_arc_furnace_front")
    # 真空电弧观察窗（内区 x7..11, y3..10）
    c.win(5, 1, 13, 12)
    for y in range(3, 11):
        for x in range(7, 12):
            c.px(x, y, "#0c1218")
    # 真空炉室内壁
    for y in range(3, 9):
        c.px(7, y, "#141c24")
        c.px(11, y, "#141c24")
    # 水冷铜夹头（顶部）
    c.px(8, 3, COPPER)
    c.px(9, 3, COPPER_HI)
    c.px(10, 3, COPPER)
    c.px(8, 4, COPPER_LO)
    c.px(10, 4, COPPER_LO)
    # 自耗电极（上部粗、末端收细）
    c.px(8, 5, "#4a5058")
    c.px(9, 5, "#6a7278")
    c.px(10, 5, "#4a5058")
    c.px(8, 6, ARC_D)
    c.px(9, 6, "#5a6068")
    c.px(10, 6, ARC_D)
    # 蓝白电弧
    c.px(7, 7, ARC_D)
    c.px(8, 7, ARC_M)
    c.px(9, 7, ARC)
    c.px(10, 7, ARC_M)
    c.px(11, 7, ARC_D)
    c.px(7, 8, ARC_D)
    c.px(8, 8, ARC)
    c.px(9, 8, WHITE)
    c.px(10, 8, ARC)
    c.px(11, 8, ARC_D)
    # 水冷铜坩埚 + 熔池
    c.px(7, 9, COPPER)
    c.px(8, 9, "#e89840")
    c.px(9, 9, MOLT_HI)
    c.px(10, 9, "#e89840")
    c.px(11, 9, COPPER_LO)
    c.px(7, 10, COPPER_LO)
    c.px(8, 10, SHELL_D)
    c.px(9, 10, SHELL_L)
    c.px(10, 10, SHELL_D)
    c.px(11, 10, COPPER_LO)
    # 左侧面板：真空表（指针低位）+ 指示灯 + 功率调节旋钮
    c.dial(2.5, 3, 2.0, 300, face="#10171d", rim="brass", needle=CYAN)
    c.leds(2, 7, [GREEN], 1)
    c.leds(2, 9, [CYAN], 1)
    c.knob(1, 10, pointer=225, base="brass")
    # 窗下危险条
    c.hazard(7, 13, 11, 13)


def _vacuum_arc_furnace_side(c):
    c.chassis("vacuum_arc_furnace_side")
    # 顶部抽真空主管 + 法兰 + 下行接入泵体
    c.pipe_h(2, 7, 13, "steel")
    c.pipe_v(9, 2, 5, "steel")
    c.rect(12, 2, 13, 5, STEEL_M)
    c.vline(12, 2, 5, STEEL_HI)
    c.vline(13, 2, 5, STEEL_LO)
    c.px(12, 3, "#3e444c")
    # 真空泵（圆形泵体 + 黄铜转子）
    _wheel(c, 10, 9, 3.3, STEEL_M, STEEL_HI, STEEL_LO, face="#1c3446", spokes="#2e5a78", hub="brassHi")
    c.rect(10, 8, 11, 10, "brass")
    c.px(10, 8, "brassHi")
    c.px(11, 10, "brassLo")
    c.px(10, 9, "dark")
    c.px(11, 9, "dark")
    # 左侧真空表（指针低位）
    c.dial(3.5, 4, 2.0, 300, face="#10171d", rim="brass", needle=CYAN)
    # 百叶通风口
    c.box(2, 7, 5, 10, "dark", "frameLo")
    c.vent(3, 8, 4, 9, horizontal=True)
    # 粗电缆（底部横贯入泵）+ 钢卡箍
    c.pipe_h(11, 2, 8, "red")
    c.vline(5, 11, 13, STEEL_M)
    c.px(5, 11, STEEL_HI)


def _vacuum_arc_furnace_top(c):
    c.chassis("vacuum_arc_furnace_top")
    # 横向真空管（下部）+ 管法兰
    c.pipe_h(11, 2, 13, "steel")
    c.rect(4, 10, 5, 13, STEEL_M)
    c.vline(4, 10, 13, STEEL_HI)
    c.vline(5, 10, 13, STEEL_LO)
    # 电极进给杆（中轴竖直）+ 两侧齿条
    c.pipe_v(7, 1, 10, "steel")
    for y in range(4, 11):
        if y % 2 == 0:
            c.px(6, y, STEEL_M)
            c.px(10, y, STEEL_M)
            c.px(9, y, STEEL_LO)
    # 陶瓷绝缘子（套在进给杆上）+ 黄铜顶帽
    c.rect(6, 2, 10, 4, "#d0ccc0")
    c.hline(6, 10, 3, "#a8a294")
    c.hline(6, 10, 4, "#c0bcae")
    c.rect(7, 1, 9, 1, "brass")
    c.px(7, 1, "brassHi")
    c.px(9, 1, "brassLo")
    # 左上小真空表
    c.dial(3.5, 4, 1.9, 300, face="#10171d", rim="brass", needle=CYAN)
    # 真空管闸阀手轮
    _wheel(c, 11, 11.5, 1.9, "brass", "brassHi", "brassLo", face="dark", spokes="brass", hub="dark")
    # 右侧吊耳座
    c.box(11, 3, 13, 7, "bodyLo", "frame")
    c.px(12, 4, "rivet")
    c.px(12, 6, "dark")


def _vacuum_arc_furnace_back(c):
    c.chassis("vacuum_arc_furnace_back")
    # 大真空法兰（右侧：外圈 + 螺栓圈 + 内孔）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 9.5, y - 8)
            if d > 4.4:
                continue
            if d > 3.5:
                s = (x - 9.5) + (y - 8)
                c.px(x, y, STEEL_HI if s < -1.0 else (STEEL_LO if s > 1.2 else STEEL_M))
            elif d > 2.2:
                c.px(x, y, "#4a5058" if (x + y) % 2 == 0 else "#3e444c")
            elif d > 1.2:
                c.px(x, y, "#11161b")
            else:
                c.px(x, y, "#080a0c")
    # 法兰面螺栓
    for k in range(8):
        a = k * math.pi / 4.0 + 0.39
        c.px(round(9.5 + 2.85 * math.cos(a)), round(8 + 2.85 * math.sin(a)), "#101316")
    # 孔内蓝光
    c.px(9, 8, "#1e3a5a")
    c.px(10, 8, "#16304a")
    # 左侧百叶通风口
    c.box(2, 2, 5, 10, "dark", "frame")
    c.vent(3, 3, 4, 9, horizontal=True)
    # 状态灯 + 警示条 + 黄铜铭牌
    c.leds(6, 3, [GREEN, CYAN], 1)
    c.hazard(2, 11, 5, 12)
    c.rect(6, 13, 9, 13, "brass")
    c.px(6, 13, "brassHi")
    c.px(7, 13, "brassLo")
    c.px(9, 13, "brassLo")


def _vacuum_arc_furnace_bottom(c):
    c.chassis("vacuum_arc_furnace_bottom")
    # 冷却水汇流排：上下两条横向总管 + 三路竖直支管
    c.pipe_h(1, 2, 13, "blue")
    c.pipe_h(11, 2, 13, "blue")
    for x in (2, 6, 11):
        c.pipe_v(x, 1, 11, "blue")
    # 支管黄铜接头
    for x in (2, 6, 11):
        c.hline(x, x + 2, 4, "brass")
        c.px(x, 4, "brassHi")
        c.px(x + 2, 4, "brassLo")
    # 左支管：冷却水阀（红色手轮）
    _wheel(c, 3.5, 8, 2.0, RED, CABLE_HI, CABLE_LO, face="dark", spokes=RED, hub="brassHi")
    # 中支管：水压表
    c.dial(8, 8, 2.0, 70, face="#10171d", rim="brass", needle=AMBER)
    # 右支管：排空旋塞
    c.knob(11, 7, pointer=180, base="brass")


# ── 导出 ───────────────────────────────────────────────────────────────────
DESIGNS = {
    "roasting_kiln": {
        "desc": "倾斜回转窑焙烧矿石，氧化/还原转化为下一工序原料。",
        "front": _roasting_kiln_front, "side": _roasting_kiln_side, "top": _roasting_kiln_top,
        "back": _roasting_kiln_back, "bottom": _roasting_kiln_bottom,
    },
    "melting_furnace": {
        "desc": "熔炼金属并倾转坩埚浇铸成锭/坯。",
        "front": _melting_furnace_front, "side": _melting_furnace_side, "top": _melting_furnace_top,
        "back": _melting_furnace_back, "bottom": _melting_furnace_bottom,
    },
    "vacuum_arc_furnace": {
        "desc": "真空下自耗电极电弧熔炼活泼/难熔金属。",
        "front": _vacuum_arc_furnace_front, "side": _vacuum_arc_furnace_side, "top": _vacuum_arc_furnace_top,
        "back": _vacuum_arc_furnace_back, "bottom": _vacuum_arc_furnace_bottom,
    },
}
