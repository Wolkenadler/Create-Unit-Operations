# -*- coding: utf-8 -*-
"""m13：卧式铣床 / 基岩合金锻造台 / 基岩合金熔铸炉 —— 中控台 16×16 五面逐像素绘制。

约定：机壳/边框/铆钉/黄铜/屏幕 token 随 palette 变；
玻璃内景、表盘指针、火焰、熔流、指示与读数用字面色（逐通道 ≤ #eeeeee）。
"""
import math

from console_term_lib import *

# ── 本组图案字面色 ─────────────────────────────────────────────────────────
GLASS_D = "#10141a"
FORGE_BG = "#160f0c"
OBSIDIAN = "#120e1a"
OBS_HI = "#2e2642"
OBS_HI2 = "#3a3050"
FIRE_Y = "#eec850"
FIRE_O = "#e0873c"
FIRE_R = "#c04a22"
FIRE_D = "#8a3018"
MOLT_HI = "#eed878"
MOLT = "#eeb040"
MOLT_LO = "#d07a2e"
WHITE_HOT = "#edd898"
BRASS_HI = "#e0b06a"
RED_HI = "#e06a50"
RED_LO = "#7a2a1c"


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


# ═══════════════════════════════════════════════════════════════════════════
# 1. machine_tool 卧式铣床
# ═══════════════════════════════════════════════════════════════════════════
def _mill_front(c):
    c.chassis("mill_front")
    # 卧式铣刀 + 工作台观察窗（内区 x3..8, y3..9）
    c.win(1, 1, 10, 11)
    c.rect(3, 3, 8, 9, GLASS_D)
    # 顶部飞溅切屑
    c.px(4, 3, "#c8ccd0")
    c.px(7, 3, WHITE)
    # 刀杆（横向，y4）＋ 铣刀盘（x4..6, y4..6）
    c.px(3, 4, STEEL_LO)
    c.px(4, 4, "#d0d6dc")   # 上齿
    c.px(5, 4, STEEL_HI)
    c.px(6, 4, "#d0d6dc")   # 上齿
    c.px(7, 4, STEEL_M)
    c.px(8, 4, STEEL_LO)
    # 刀盘盘体 + 轴毂
    c.px(4, 5, STEEL_M)
    c.px(5, 5, "#7c858e")
    c.px(6, 5, STEEL_M)
    c.px(3, 5, "#c8ccd0")   # 切屑
    c.px(7, 5, "#c8ccd0")
    c.px(8, 5, WHITE)
    # 下齿（切入工件）
    c.px(4, 6, "#d0d6dc")
    c.px(5, 6, STEEL_HI)
    c.px(6, 6, "#d0d6dc")
    # 工件（被铣平的平面）
    c.px(3, 7, "#6e767e")
    c.px(4, 7, STEEL_M)
    c.px(5, 7, STEEL_HI)
    c.px(6, 7, WHITE)
    c.px(7, 7, STEEL_HI)
    c.px(8, 7, STEEL_M)
    # 工作台 T 型槽（y8）
    c.px(3, 8, "#3a3f45")
    c.px(4, 8, STEEL_LO)
    c.px(5, 8, "#101316")
    c.px(6, 8, STEEL_LO)
    c.px(7, 8, "#101316")
    c.px(8, 8, "#3a3f45")
    # 台身下沿（y9）
    c.px(3, 9, "#2a2e33")
    c.px(4, 9, STEEL_LO)
    c.px(5, 9, "#2a2e33")
    c.px(6, 9, STEEL_LO)
    c.px(7, 9, "#2a2e33")
    c.px(8, 9, "#2a2e33")
    # 右侧：进给刻度表 + 状态灯 + 丝杠手轮
    c.dial(12.5, 4, 2.1, 55, face="#10171d", rim="brass", needle=GREEN)
    c.leds(11, 8, [GREEN, AMBER], 1)
    _wheel(c, 12, 11.5, 2.0, "brass", "brassHi", "brassLo",
           face="dark", spokes="brass", hub="brassHi")
    # 底部黄黑警示条
    c.hazard(2, 13, 8, 13)


def _mill_side(c):
    c.chassis("mill_side")
    # 电机（左，水平散热片 + 黄铜端盖）
    c.rect(2, 5, 5, 10, STEEL_M)
    c.hline(2, 5, 5, STEEL_HI)
    c.hline(2, 5, 10, STEEL_LO)
    c.hline(2, 5, 7, STEEL_LO)
    c.hline(2, 5, 9, STEEL_LO)
    c.vline(6, 5, 10, "brass")
    c.px(6, 5, "brassHi")
    c.px(6, 10, "brassLo")
    # 电源接线管（顶部入电机）
    c.pipe_v(3, 1, 4, "steel")
    # 输出轴
    c.px(7, 7, STEEL_HI)
    c.px(7, 8, STEEL_M)
    # 皮带罩（右侧）
    c.box(8, 2, 13, 12, "frame", "frameLo")
    c.hline(9, 12, 2, "frameHi")
    c.vline(8, 3, 11, "frameHi")
    # 罩内大/小带轮 + 皮带
    _wheel(c, 10, 5, 1.9, STEEL_LO, STEEL_M, "#3e444c",
           face="#3e444c", hub="brassHi")
    _wheel(c, 11.5, 9.5, 1.6, STEEL_LO, STEEL_M, "#3e444c",
           face="#3e444c", hub="brassHi")
    c.line(8, 6, 10, 8, "dark")
    c.line(12, 6, 13, 8, "dark")
    # 罩壳螺栓
    for (x, y) in ((9, 3), (12, 3), (9, 11), (12, 11)):
        c.px(x, y, "rivet")
    # 底部警示条
    c.hazard(2, 12, 6, 13)


def _mill_top(c):
    c.chassis("mill_top")
    # 主轴箱
    c.box(2, 2, 8, 12, "bodyLo", "frame")
    c.hline(3, 7, 2, "frameHi")
    c.vline(2, 3, 11, "frame")
    for (x, y) in ((3, 3), (7, 3), (3, 11), (7, 11)):
        c.px(x, y, "rivet")
    # 主轴端面（圆形 + 黄铜轴头）
    _wheel(c, 5, 6, 2.6, STEEL_M, STEEL_HI, STEEL_LO, face="#3e444c")
    c.rect(4, 5, 5, 6, "brass")
    c.px(4, 5, "brassHi")
    c.px(5, 6, "brassLo")
    c.px(4, 6, "dark")
    # 黄铜油杯（箱体下部）
    c.rect(4, 10, 5, 11, "brass")
    c.px(4, 10, "brassHi")
    c.px(5, 11, "brassLo")
    c.px(5, 10, "dark")
    # 燕尾导轨（向右伸出）
    c.rect(9, 3, 13, 4, STEEL_M)
    c.hline(9, 13, 3, STEEL_HI)
    c.rect(9, 9, 13, 10, STEEL_M)
    c.hline(9, 13, 10, STEEL_LO)
    c.px(10, 4, STEEL_LO)
    c.px(12, 4, STEEL_LO)
    c.px(10, 9, STEEL_HI)
    c.px(12, 9, STEEL_HI)
    # 丝杠（中缝）
    c.hline(9, 14, 6, STEEL_HI)
    c.hline(9, 14, 7, STEEL_LO)
    # 变速拨杆 + 警示条
    c.knob(10, 11, pointer=45, base="brass")
    c.hazard(2, 13, 6, 13)


def _mill_back(c):
    c.chassis("mill_back")
    # 电气箱门板
    c.box(2, 2, 13, 12, "body", "frame")
    # 左侧铰链
    for y in (4, 6, 8, 10):
        c.px(2, y, "frameLo")
        c.px(3, y, "frameLo")
    # 大百叶散热栅
    c.box(4, 3, 9, 11, "dark", "frameLo")
    c.vent(5, 4, 8, 10, horizontal=True)
    # 顶部进线管
    c.pipe_v(11, 0, 2, "steel")
    # 断路器面板
    c.box(11, 3, 12, 5, "bodyLo", "frameLo")
    c.px(11, 4, "brass")
    c.px(12, 4, "brassLo")
    # 黄铜门把手
    c.vline(11, 7, 10, "brass")
    c.px(11, 7, "brassHi")
    c.px(11, 10, "brassLo")
    # 指示灯
    c.leds(11, 11, [GREEN, RED], 1)


def _mill_bottom(c):
    c.chassis("mill_bottom")
    # 接屑盘
    c.box(2, 4, 13, 11, "#3a3f45", "#101316")
    c.rect(3, 5, 12, 10, "#2a2e33")
    c.hline(4, 11, 7, "#101316")
    c.hline(4, 11, 9, "#101316")
    # 切屑与冷却液积液
    for (x, y, col) in ((4, 6, "#c8ccd0"), (6, 5, WHITE), (9, 5, STEEL_M),
                        (11, 6, "#c8ccd0"), (5, 8, WHITE), (8, 8, "#c8ccd0"),
                        (10, 8, STEEL_M), (4, 10, "#c8ccd0"), (7, 10, STEEL_M),
                        (11, 10, WHITE), (9, 6, "#c8ccd0")):
        c.px(x, y, col)
    c.px(6, 9, CYAN)
    c.px(7, 9, "#237a88")
    # 四角圆形调平脚（钢盘 + 黄铜螺柱）
    for (cx, cy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        for yy in range(16):
            for xx in range(16):
                d = math.hypot(xx - cx, yy - cy)
                if d <= 1.85:
                    c.px(xx, yy, STEEL_LO if d > 1.15 else STEEL_M)
        c.px(cx, cy, "brassHi")
        c.px(cx - 1, cy - 1, STEEL_HI)


# ═══════════════════════════════════════════════════════════════════════════
# 2. bedrock_forge 基岩合金锻造台
# ═══════════════════════════════════════════════════════════════════════════
def _forge_front(c):
    c.chassis("forge_front")
    # 锤砧观察窗（内区 x3..8, y3..8）
    c.win(1, 1, 10, 10)
    c.rect(3, 3, 8, 8, FORGE_BG)
    # 举起重锤（锤杆 y3 + 锤头 y4）
    c.px(5, 3, STEEL_M)
    c.px(6, 3, STEEL_LO)
    c.px(3, 3, GOLD)
    c.px(4, 4, "#5a6068")
    c.px(5, 4, STEEL_HI)
    c.px(6, 4, STEEL_HI)
    c.px(7, 4, "#5a6068")
    c.px(8, 4, AMBER)
    # 飞溅火星（锤与坯之间）
    c.px(4, 5, FIRE_O)
    c.px(5, 5, FIRE_Y)
    c.px(6, 5, GOLD)
    c.px(7, 5, FIRE_O)
    c.px(3, 5, AMBER)
    # 炽热坯料（y6）
    c.px(4, 6, FIRE_O)
    c.px(5, 6, FIRE_Y)
    c.px(6, 6, FIRE_Y)
    c.px(7, 6, FIRE_O)
    # 铁砧顶面（y7）＋ 砧身（y8）
    c.px(3, 7, STEEL_LO)
    c.px(4, 7, "#5a6068")
    c.px(5, 7, "#7c858e")
    c.px(6, 7, "#7c858e")
    c.px(7, 7, "#5a6068")
    c.px(8, 7, STEEL_LO)
    c.px(3, 8, "#1b1f23")
    c.px(4, 8, "#2a2e33")
    c.px(5, 8, "#3e444c")
    c.px(6, 8, "#3e444c")
    c.px(7, 8, "#2a2e33")
    c.px(8, 8, "#1b1f23")
    # 右侧：锤击应变表 + 炉膛火口
    c.dial(12, 4, 2.2, 65, face="#10171d", rim="brass", needle=AMBER)
    c.box(10, 8, 14, 13, "dark", "brassLo")
    c.px(12, 9, "#3a1c10")
    c.px(11, 10, "#5a2a12")
    c.px(12, 10, FIRE_D)
    c.px(13, 10, "#5a2a12")
    c.px(11, 11, "#a04f1e")
    c.px(12, 11, FIRE_O)
    c.px(13, 11, "#a04f1e")
    c.px(11, 12, FIRE_O)
    c.px(12, 12, FIRE_Y)
    c.px(13, 12, FIRE_O)
    # 底部：警示灯 + 危险条
    c.leds(2, 12, [RED, AMBER], 1)
    c.hazard(6, 13, 9, 13)


def _forge_side(c):
    c.chassis("forge_side")
    # 进风口（顶部短管接入风箱）
    c.pipe_v(5, 0, 1, "steel")
    # 风箱：上压板 / 褶皱皮囊 / 下压板
    c.rect(2, 2, 8, 3, "brass")
    c.hline(3, 7, 2, "brassHi")
    c.px(2, 3, "brassLo")
    pleat = ("#2a2e33", "#5a6068", "#3e444c", "#2a2e33", "#5a6068", "#3e444c")
    for i, x in enumerate(range(3, 9)):
        c.vline(x, 4, 10, pleat[i % len(pleat)])
    c.hline(3, 8, 7, "#1b1f23")
    c.rect(2, 11, 8, 12, "brass")
    c.hline(3, 7, 11, "brassHi")
    c.px(8, 12, "brassLo")
    c.px(3, 3, "brassLo")
    c.px(7, 11, "brassLo")
    # 出风管（右侧）+ 管箍
    c.pipe_h(5, 9, 14, "steel")
    c.vline(11, 4, 8, "#3e444c")
    c.vline(12, 4, 8, STEEL_HI)
    # 风压表（右下）
    c.dial(12, 11, 1.8, 80, face="#10171d", rim="brass", needle=CYAN)
    # 底部警示条（左下）
    c.hazard(2, 13, 7, 13)


def _forge_top(c):
    c.chassis("forge_top")
    # 底座板 + 四角螺栓
    c.box(2, 2, 13, 13, "bodyLo", "frame")
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.px(x, y, "rivet")
    # 两根导轨柱
    c.rect(4, 3, 5, 12, STEEL_M)
    c.vline(4, 3, 12, STEEL_HI)
    c.vline(5, 3, 12, STEEL_LO)
    c.rect(10, 3, 11, 12, STEEL_M)
    c.vline(10, 3, 12, STEEL_HI)
    c.vline(11, 3, 12, STEEL_LO)
    # 上横梁 + 活塞杆
    c.hline(6, 9, 3, STEEL_LO)
    c.px(7, 4, STEEL_HI)
    c.px(8, 4, STEEL_M)
    # 锤头（方形滑块 + 黄铜中心）
    c.rect(6, 5, 9, 7, STEEL_M)
    c.frame(6, 5, 9, 7, STEEL_LO)
    c.hline(6, 9, 5, STEEL_HI)
    c.rect(7, 6, 8, 6, "brass")
    c.px(7, 6, "brassHi")
    # 下砧模（带炽热坯料）
    c.rect(6, 9, 9, 12, "#3e444c")
    c.frame(6, 9, 9, 12, "#1b1f23")
    c.px(7, 10, FIRE_O)
    c.px(8, 10, FIRE_Y)
    c.px(7, 11, "#5a6068")
    c.px(8, 11, "#5a6068")
    c.px(7, 12, "#2a2e33")
    c.px(8, 12, "#2a2e33")
    # 黄铜楔铁
    c.rect(2, 7, 2, 8, "brass")
    c.px(2, 7, "brassHi")
    c.px(13, 8, "brassLo")
    # 底部警示条
    c.hazard(3, 13, 8, 13)


def _forge_back(c):
    c.chassis("forge_back")
    # 圆形排烟风机（叶片 + 黄铜轮毂）
    for yy in range(16):
        for xx in range(16):
            dx, dy = xx - 5, yy - 6
            d = math.hypot(dx, dy)
            if d > 4.0:
                continue
            if d > 3.1:
                if dx + dy < -1.2:
                    c.px(xx, yy, STEEL_HI)
                elif dx + dy > 1.8:
                    c.px(xx, yy, STEEL_LO)
                else:
                    c.px(xx, yy, STEEL_M)
            elif d > 1.2:
                ang = math.atan2(dy, dx)
                ph = ((ang / (2.0 * math.pi)) * 5.0) % 1.0
                c.px(xx, yy, STEEL_M if ph < 0.38 else "#161a1e")
            else:
                c.px(xx, yy, "brass")
    c.px(5, 6, "brassHi")
    c.px(6, 7, "brassLo")
    # 排烟囱（右上）+ 法兰
    c.vline(11, 0, 3, STEEL_HI)
    c.vline(12, 0, 3, STEEL_M)
    c.vline(13, 0, 3, STEEL_LO)
    c.hline(10, 14, 3, STEEL_LO)
    c.px(10, 3, STEEL_M)
    # 百叶通风口（右下）
    c.box(10, 6, 13, 10, "dark", "frameLo")
    c.vent(11, 7, 12, 9, horizontal=False)
    # 指示灯
    c.leds(10, 12, [AMBER, RED], 1)
    # 警示条（左下）
    c.hazard(2, 12, 6, 13)


def _forge_bottom(c):
    c.chassis("forge_bottom")
    # 重型铸铁底板
    c.box(2, 2, 13, 13, "#3a3f45", "#101316")
    c.hline(3, 12, 2, "#5a6068")
    c.vline(2, 3, 12, "#4a5058")
    # 加强筋槽
    c.hline(4, 11, 3, "#2a2e33")
    c.hline(4, 11, 12, "#2a2e33")
    c.vline(3, 5, 10, "#2a2e33")
    c.vline(12, 5, 10, "#2a2e33")
    # 中央砧脚（方形墩座）
    c.rect(5, 5, 10, 10, "#5a6068")
    c.frame(5, 5, 10, 10, "#1b1f23")
    c.hline(6, 9, 5, "#7c858e")
    c.rect(6, 6, 9, 9, "#3e444c")
    c.frame(6, 6, 9, 9, "#2a2e33")
    # 中央锚固螺栓（黄铜）
    c.rect(7, 7, 8, 8, "brass")
    c.px(7, 7, "brassHi")
    c.px(8, 8, "brassLo")
    c.px(7, 8, "dark")
    # 四角地脚螺栓（六角钢 + 黄铜螺母）
    for (bx, by) in ((3, 4), (11, 4), (3, 10), (11, 10)):
        c.rect(bx, by, bx + 1, by + 1, STEEL_M)
        c.px(bx, by, STEEL_HI)
        c.px(bx + 1, by + 1, STEEL_LO)
        c.px(bx, by + 1, "brass")
        c.px(bx + 1, by, "brassLo")


# ═══════════════════════════════════════════════════════════════════════════
# 3. bedrock_foundry 基岩合金熔铸炉
# ═══════════════════════════════════════════════════════════════════════════
def _foundry_front(c):
    c.chassis("foundry_front")
    # 熔流观察窗（内区 x3..8, y3..10）
    c.win(1, 1, 10, 12)
    c.rect(3, 3, 8, 10, OBSIDIAN)
    # 黑曜炉膛纹路（紫黑高光）
    c.px(3, 4, OBS_HI)
    c.px(8, 4, OBS_HI2)
    c.px(3, 7, OBS_HI)
    c.px(8, 7, "#1e1830")
    c.px(8, 8, OBS_HI2)
    c.px(4, 8, "#1e1830")
    # 坩埚浇口（顶部）
    c.px(4, 3, "#3e444c")
    c.px(5, 3, "#5a6068")
    c.px(6, 3, "#5a6068")
    c.px(7, 3, "#3e444c")
    c.px(3, 3, GOLD)
    c.px(4, 4, "#2a2e33")
    c.px(5, 4, MOLT_HI)
    c.px(6, 4, MOLT)
    c.px(7, 4, "#2a2e33")
    # 亮橙白熔流（x5..6 垂直下落）
    c.px(4, 5, "#5a2a12")
    c.px(5, 5, MOLT_HI)
    c.px(6, 5, MOLT)
    c.px(7, 5, "#5a2a12")
    c.px(4, 6, "#5a2a12")
    c.px(5, 6, MOLT)
    c.px(6, 6, MOLT_HI)
    c.px(7, 6, "#5a2a12")
    c.px(4, 7, "#3a1c10")
    c.px(5, 7, MOLT)
    c.px(6, 7, MOLT_HI)
    c.px(7, 7, "#3a1c10")
    c.px(5, 8, MOLT)
    c.px(6, 8, MOLT_HI)
    c.px(7, 5, AMBER)
    c.px(4, 8, FIRE_O)
    # 铸模（y9 模壁 + 熔池，y10 盛池）
    c.px(3, 9, "#3e444c")
    c.px(4, 9, "#2a2e33")
    c.px(5, 9, MOLT_HI)
    c.px(6, 9, WHITE_HOT)
    c.px(7, 9, "#2a2e33")
    c.px(8, 9, "#3e444c")
    c.px(3, 10, "#3e444c")
    c.px(4, 10, MOLT_LO)
    c.px(5, 10, MOLT_HI)
    c.px(6, 10, WHITE_HOT)
    c.px(7, 10, MOLT_LO)
    c.px(8, 10, "#3e444c")
    # 右侧：超高温表（指针打右）+ 高温灯 + 冷却水管
    c.dial(12, 4, 2.2, 150, face="#10171d", rim="brass", needle=RED)
    c.leds(11, 7, [RED, CYAN], 1)
    c.pipe_v(11, 9, 13, "blue")
    c.hline(11, 13, 11, "#7c858e")
    c.px(12, 11, "#3e444c")
    # 底部危险条
    c.hazard(2, 13, 8, 13)


def _foundry_side(c):
    c.chassis("foundry_side")
    # 冷却水回路：上横管 / 右立管 / 下横管 / 左立管
    c.pipe_h(2, 2, 11, "blue")
    c.pipe_v(10, 2, 12, "blue")
    c.pipe_h(10, 2, 10, "blue")
    c.pipe_v(2, 4, 12, "blue")
    # 管箍
    c.vline(6, 2, 4, "#7c858e")
    c.px(6, 3, "#3e444c")
    c.hline(10, 12, 6, "#7c858e")
    c.px(11, 6, "#3e444c")
    c.vline(7, 10, 12, "#7c858e")
    c.px(7, 11, "#3e444c")
    # 中央冷却水阀（红色手轮）
    _wheel(c, 7, 7, 2.1, RED, RED_HI, RED_LO,
           face="dark", spokes=RED, hub="brassHi")
    # 管壁冷凝水珠
    c.px(9, 2, "#8ad0e0")
    c.px(13, 9, "#8ad0e0")
    # 底部警示条
    c.hazard(2, 13, 9, 13)


def _foundry_top(c):
    c.chassis("foundry_top")
    # 方形加料斗外框
    c.box(2, 2, 13, 13, "#5a6068", "#1b1f23")
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.px(x, y, "rivet")
    # 内收斜壁
    c.box(3, 3, 12, 12, "#3e444c", "#2a2e33")
    c.hline(4, 11, 3, "#5a6068")
    c.vline(3, 4, 11, "#4a5058")
    c.hline(4, 11, 12, "#2a2e33")
    c.vline(12, 4, 11, "#2a2e33")
    # 料口（深黑）＋ 四角斜坡
    c.rect(5, 5, 10, 10, "#0c0a10")
    c.px(5, 5, "#3e444c")
    c.px(10, 5, "#3e444c")
    c.px(5, 10, "#3e444c")
    c.px(10, 10, "#3e444c")
    # 斗内基岩矿块 / 熔剂块
    c.px(6, 6, "#4a3a6a")
    c.px(8, 6, "#6a5a4a")
    c.px(9, 6, "#3a2f28")
    c.px(7, 7, "#2a2438")
    c.px(9, 7, "#5a4a3a")
    c.px(6, 8, "#8a6a3a")
    c.px(8, 8, "#9a7be0")
    c.px(6, 9, "#3a2f28")
    c.px(7, 9, "#4a3a6a")
    c.px(9, 9, "#5a4a3a")
    # 两侧黄铜吊耳
    c.px(1, 7, "brass")
    c.px(1, 8, "brassLo")
    c.px(14, 7, "brass")
    c.px(14, 8, "brassLo")


def _foundry_back(c):
    c.chassis("foundry_back")
    # 主排烟囱（左，带法兰与烟垢）
    c.vline(3, 1, 8, STEEL_HI)
    c.vline(4, 1, 8, STEEL_M)
    c.vline(5, 1, 8, STEEL_M)
    c.vline(6, 1, 8, STEEL_M)
    c.vline(7, 1, 8, STEEL_LO)
    c.hline(4, 6, 1, "#7c858e")
    c.hline(2, 8, 4, STEEL_LO)
    c.px(2, 4, STEEL_HI)
    c.px(8, 4, STEEL_M)
    c.hline(2, 8, 8, STEEL_LO)
    c.px(2, 8, STEEL_HI)
    c.px(8, 8, STEEL_M)
    c.px(5, 5, "#161a1e")
    c.px(4, 7, "#3e444c")
    c.px(6, 6, "#3e444c")
    # 右上通风格栅
    c.box(10, 2, 13, 7, "dark", "frameLo")
    c.vent(11, 3, 12, 6, horizontal=True)
    # 左下清灰检查门
    c.box(2, 10, 7, 12, "bodyLo", "frame")
    c.px(2, 11, "frameLo")
    c.px(3, 11, "frameLo")
    c.px(6, 11, "brass")
    c.px(6, 11, "brassHi")
    # 右下指示灯 + 危险条
    c.leds(10, 10, [CYAN, RED], 1)
    c.hazard(9, 13, 13, 13)


def _foundry_bottom(c):
    c.chassis("foundry_bottom")
    # 耐火浇注块基座
    c.box(2, 2, 13, 13, "#9a8868", "#3a2a22")
    # 分块缝
    c.vline(5, 3, 12, "#6a5a44")
    c.vline(8, 3, 12, "#6a5a44")
    c.vline(11, 3, 12, "#6a5a44")
    c.hline(3, 12, 5, "#6a5a44")
    c.hline(3, 12, 8, "#6a5a44")
    c.hline(3, 12, 11, "#6a5a44")
    # 块色差
    for (x0, y0, x1, y1, col) in (
            (3, 3, 4, 4, "#a89878"), (9, 3, 10, 4, "#8a7a5a"),
            (3, 6, 4, 7, "#8a7a5a"), (12, 6, 12, 7, "#a89878"),
            (6, 9, 7, 10, "#a89878"), (9, 12, 10, 12, "#8a7a5a"),
            (3, 12, 4, 12, "#a89878"), (12, 12, 12, 12, "#8a7a5a")):
        c.rect(x0, y0, x1, y1, col)
    # 中央放液地坑（环形炭衬 + 黑坑 + 余热）
    for yy in range(16):
        for xx in range(16):
            d = math.hypot(xx - 7.5, yy - 7.5)
            if d <= 2.35:
                c.px(xx, yy, "#3a2a22" if d > 1.5 else "#140e0c")
    c.px(7, 7, "#a04f1e")
    c.px(8, 7, "#5a2a12")
    # 四角钢包角（L 形）
    for (cx, cy, sx, sy) in ((2, 2, 1, 1), (13, 2, -1, 1),
                             (2, 13, 1, -1), (13, 13, -1, -1)):
        c.px(cx, cy, STEEL_M)
        c.px(cx + sx, cy, STEEL_HI)
        c.px(cx, cy + sy, STEEL_LO)
        c.px(cx + sx, cy + sy, STEEL_M)


# ── 导出 ───────────────────────────────────────────────────────────────────
DESIGNS = {
    "machine_tool": {
        "desc": "卧式铣床：卧式铣刀旋转铣削平面、台阶与沟槽。",
        "front": _mill_front, "side": _mill_side, "top": _mill_top,
        "back": _mill_back, "bottom": _mill_bottom,
    },
    "bedrock_forge": {
        "desc": "基岩合金锻造台：重锤反复锻打炽热基岩坯料成型。",
        "front": _forge_front, "side": _forge_side, "top": _forge_top,
        "back": _forge_back, "bottom": _forge_bottom,
    },
    "bedrock_foundry": {
        "desc": "基岩合金熔铸炉：黑曜炉膛超高温熔化基岩合金并浇铸。",
        "front": _foundry_front, "side": _foundry_side, "top": _foundry_top,
        "back": _foundry_back, "bottom": _foundry_bottom,
    },
}
