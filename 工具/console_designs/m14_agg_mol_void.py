# -*- coding: utf-8 -*-
"""终局三台奇观终端贴图（逐像素 5 面）：
  aggregation_field       超固态物质聚合场
  molecular_reassembler   分子重组仪
  void_distillation_tower 虚空蒸馏塔
公共画布/色板来自 console_term_lib。
"""
from console_term_lib import *


# ════════════════════════════════════════════════════════════════════════
# 1. aggregation_field —— 超固态物质聚合场
# ════════════════════════════════════════════════════════════════════════
def _aggregation_field_front(c):
    c.chassis("aggregation_field_front")
    # 奇点 / 聚合核观察窗：内区 (3,3)-(7,9)
    c.win(1, 1, 9, 11)
    for y in range(3, 10):
        for x in range(3, 8):
            d = math.hypot(x - 5.0, y - 6.0)
            if d <= 0.9:
                c.px(x, y, WHITE)
            elif d <= 1.5:
                c.px(x, y, PLASMA)
            elif d <= 2.2:
                c.px(x, y, VIOLET if (x + y) % 2 == 0 else "#6a48b8")
            elif d <= 2.8:
                c.px(x, y, CYAN if (x - y) % 2 == 0 else CYAN_D)
            else:
                c.px(x, y, "#3a2a60" if (x + y) % 2 == 0 else "#241a40")
    # 约束场环上的弧光火花
    for (sx, sy) in ((3, 3), (7, 3), (3, 9), (7, 9), (5, 3), (5, 9)):
        c.px(sx, sy, ARC)
    # 场强表（右上）
    c.dial(12, 3, 2, 330, needle=PLASMA)
    # 超导线圈段（右中）：暗槽内双绕组 + 青白电流点
    c.box(10, 6, 14, 10, "screenHi", "frameLo")
    for yy in (7, 9):
        c.hline(11, 13, yy, COPPER)
        c.px(11, yy, COPPER_HI)
        c.px(13, yy, COPPER_LO)
    c.px(11, 8, ARC)
    c.px(12, 8, WHITE)
    c.px(13, 8, ARC)
    # 底部：调场旋钮 + 状态灯 + 紫色铭牌
    c.knob(1, 12, 30)
    c.leds(5, 13, [PLASMA, CYAN, GREEN], block=1)
    c.tag(11, 12, 14, 13, "#6a48b8", PLASMA)


def _aggregation_field_top(c):
    c.chassis("aggregation_field_top")
    # 场环发射器：中心聚合核 + 同心约束场环
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 8.0, y - 8.0)
            if d <= 1.0:
                c.px(x, y, WHITE)
            elif d <= 1.7:
                c.px(x, y, PLASMA)
            elif d <= 2.5:
                c.px(x, y, VIOLET)
            elif d <= 3.0:
                c.px(x, y, "#241a40")
            elif d <= 3.7:
                c.px(x, y, CYAN if (x + y) % 2 == 0 else CYAN_D)
            elif d <= 4.4:
                c.px(x, y, "brass" if (x + y) % 2 == 0 else "brassLo")
    # 四向发射极靴（钢制）+ 朝向中心的弧光尖端
    for (x0, y0, x1, y1) in ((7, 1, 8, 3), (7, 12, 8, 14), (1, 7, 3, 8), (12, 7, 14, 8)):
        c.rect(x0, y0, x1, y1, STEEL_M)
        c.px(x0, y0, STEEL_HI)
        c.px(x1, y1, STEEL_LO)
    c.px(7, 3, ARC)
    c.px(8, 3, ARC)
    c.px(7, 12, ARC)
    c.px(8, 12, ARC)
    c.px(3, 7, ARC)
    c.px(3, 8, ARC)
    c.px(12, 7, ARC)
    c.px(12, 8, ARC)


def _aggregation_field_side(c):
    c.chassis("aggregation_field_side")
    # 顶部超导母线（铜排横贯）
    c.pipe_h(2, 0, 15, "copper")
    # 母线瓷瓶卡子
    for bx in (3, 8, 13):
        c.rect(bx, 1, bx, 5, STEEL_M)
        c.px(bx, 1, STEEL_HI)
        c.px(bx, 5, STEEL_LO)
        c.rect(bx - 1, 4, bx + 1, 4, "brass")
        c.px(bx - 1, 4, "brassHi")
        c.px(bx + 1, 4, "brassLo")
    # 三组竖立超导绕组（暗槽 + 铜环 + 弧光电流）
    for x0 in (1, 6, 11):
        c.box(x0, 6, x0 + 3, 12, "screenHi", "frameLo")
        for yy in (7, 9, 11):
            c.hline(x0 + 1, x0 + 2, yy, COPPER)
            c.px(x0 + 1, yy, COPPER_HI)
            c.px(x0 + 2, yy, COPPER_LO)
        c.px(x0 + 1, 8, ARC)
        c.px(x0 + 2, 8, WHITE)
        c.px(x0 + 1, 10, CYAN)
        c.px(x0 + 2, 10, CYAN_D)
    # 底部黄铜接地汇流条
    c.hline(1, 14, 13, "brass")
    c.px(1, 13, "brassHi")
    c.px(14, 13, "brassLo")


def _aggregation_field_back(c):
    c.chassis("aggregation_field_back")
    # 左侧散热通风栅
    c.box(1, 2, 7, 9, "dark", "frameLo")
    c.vent(2, 3, 6, 8, horizontal=True)
    # 右侧场辐射警示牌（黄框黑底 + 紫白核心 + 四角弧光）
    c.box(9, 2, 14, 7, "dark", GOLD)
    c.px(11, 4, PLASMA)
    c.px(12, 4, WHITE)
    c.px(11, 5, VIOLET)
    c.px(12, 5, PLASMA)
    for (px_, py_) in ((10, 3), (13, 3), (10, 6), (13, 6)):
        c.px(px_, py_, GOLD)
    # 中部黄黑警示条
    c.hazard(1, 11, 14, 12)
    # 底部黄铜接地块 + 状态灯
    c.rect(1, 13, 6, 14, "brass")
    c.px(1, 13, "brassHi")
    c.px(6, 14, "brassLo")
    c.leds(9, 13, [RED, AMBER, VIOLET], block=1)


def _aggregation_field_bottom(c):
    c.chassis("aggregation_field_bottom")
    # 重型绝缘底板（深色钢板）
    c.box(2, 2, 13, 13, "#2c3138", "edge")
    # 底板中央场接地汇流环（紫白）
    for y in range(3, 13):
        for x in range(3, 13):
            d = math.hypot(x - 8.0, y - 8.0)
            if 2.2 < d <= 2.9:
                c.px(x, y, PLASMA if (x + y) % 2 == 0 else VIOLET)
            elif 2.9 < d <= 3.4:
                c.px(x, y, "dark")
    # 四角陶瓷绝缘柱 + 黄铜螺柱
    for (cx, cy) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.rect(cx - 1, cy - 1, cx + 1, cy + 1, "#e0dbcc")
        c.px(cx - 1, cy - 1, WHITE)
        c.px(cx + 1, cy + 1, STEEL_LO)
        c.px(cx, cy, "brassHi")
        c.px(cx - 1, cy + 1, "#c9c3b2")
        c.px(cx + 1, cy - 1, "#c9c3b2")
    # 中心接地黄铜螺栓（十字）
    c.rect(7, 8, 9, 8, "brass")
    c.rect(8, 7, 8, 9, "brass")
    c.px(8, 8, "brassHi")
    c.px(9, 8, "brassLo")
    c.px(8, 9, "brassLo")


# ════════════════════════════════════════════════════════════════════════
# 2. molecular_reassembler —— 分子重组仪
# ════════════════════════════════════════════════════════════════════════
def _molecular_reassembler_front(c):
    c.chassis("molecular_reassembler_front")
    # 左：分子结构屏（六边形分子链）
    c.crt(1, 1, 7, 8)
    hexv = ((4, 2), (6, 3), (6, 5), (4, 6), (2, 5), (2, 3))
    for i in range(6):
        ax, ay = hexv[i]
        bx, by = hexv[(i + 1) % 6]
        c.line(ax, ay, bx, by, CYAN_D)
    for i, (ax, ay) in enumerate(hexv):
        c.px(ax, ay, GREEN if i % 2 == 0 else GOLD)
    c.px(4, 4, WHITE)
    c.px(4, 5, CYAN)
    # 支链原子
    c.line(6, 3, 6, 2, CYAN_D)
    c.px(6, 2, BLUE)
    c.line(2, 5, 2, 7, CYAN_D)
    c.px(2, 7, AMBER)
    # 右：重组腔观察窗：内区 (10,3)-(12,7)
    c.win(8, 1, 14, 9)
    # 顶部喷注嘴（黄铜）
    c.rect(10, 3, 12, 3, "brass")
    c.px(10, 3, "brassHi")
    c.px(12, 3, "brassLo")
    c.px(11, 3, "dark")
    # 重组光束（青白）+ 游离粒子
    c.px(10, 4, ARC)
    c.px(11, 4, WHITE)
    c.px(12, 4, ARC)
    c.px(10, 5, CYAN_D)
    c.px(11, 5, ARC)
    c.px(12, 5, CYAN_D)
    c.px(10, 6, ARC)
    c.px(11, 6, WHITE)
    c.px(12, 6, ARC)
    # 底部重组产物分子
    c.px(10, 7, GREEN)
    c.px(11, 7, GOLD)
    c.px(12, 7, GREEN)
    # 底部：稳定度表 + 调谐旋钮 + 状态灯 + 绿色铭牌
    c.dial(12, 12, 2, 40, needle=GREEN)
    c.knob(1, 11, 45)
    c.tag(4, 10, 8, 11, GREEN, GREEN_D)
    c.leds(5, 13, [GREEN, AMBER], block=1)


def _molecular_reassembler_top(c):
    c.chassis("molecular_reassembler_top")
    # 四角重组发射头（铜制）+ 斜向喷束
    for (cx, cy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(cx, cy, cx + 1, cy + 1, COPPER)
        c.px(cx, cy, COPPER_HI)
        c.px(cx + 1, cy + 1, COPPER_LO)
        tx = cx + (1 if cx < 8 else 0)
        ty = cy + (1 if cy < 8 else 0)
        c.px(tx, ty, ARC)
    c.line(3, 3, 5, 5, ARC)
    c.line(12, 3, 10, 5, ARC)
    c.line(3, 12, 5, 10, ARC)
    c.line(12, 12, 10, 10, ARC)
    # 中央重组核心（方形钢壳 + 黄铜喷口环）
    c.box(6, 6, 9, 9, STEEL_M, "edge")
    c.frame(7, 7, 8, 8, "brass")
    c.px(7, 7, ARC)
    c.px(8, 8, WHITE)
    c.px(6, 6, STEEL_HI)
    c.px(9, 9, STEEL_LO)
    # 十字定位销
    c.px(8, 4, STEEL_HI)
    c.px(8, 11, STEEL_LO)
    c.px(4, 8, STEEL_HI)
    c.px(11, 8, STEEL_LO)


def _molecular_reassembler_side(c):
    c.chassis("molecular_reassembler_side")
    # 上方钢制进料主管
    c.pipe_h(2, 0, 15, "steel")
    # 主管法兰
    for fx in (4, 11):
        c.rect(fx, 1, fx + 1, 5, STEEL_M)
        c.hline(fx, fx + 1, 1, STEEL_HI)
        c.hline(fx, fx + 1, 5, STEEL_LO)
    # 中部铜进料支管 + 黄铜卡箍 + 阀门旋钮
    c.pipe_h(7, 5, 15, "copper")
    c.rect(7, 6, 8, 10, "brass")
    c.px(7, 6, "brassHi")
    c.px(8, 10, "brassLo")
    c.knob(10, 5, 90)
    # 左侧蓝色原料瓶（液位白标 + 黄铜瓶口）
    c.rect(2, 5, 3, 5, "brass")
    c.px(2, 5, "brassHi")
    c.rect(1, 6, 4, 11, "#4a8fd9")
    c.vline(1, 6, 11, "#6aace8")
    c.vline(4, 6, 11, "#235a8e")
    c.rect(1, 8, 4, 9, WHITE)
    c.px(2, 8, "#235a8e")
    c.px(3, 9, "#235a8e")
    c.rect(1, 12, 4, 13, "dark")
    # 右下进料压力表 + 状态灯
    c.dial(12, 12, 2, -30, needle=CYAN)
    c.leds(6, 13, [GREEN, CYAN], block=1)


def _molecular_reassembler_back(c):
    c.chassis("molecular_reassembler_back")
    # 右上通风栅（竖条）
    c.box(9, 2, 14, 8, "dark", "frameLo")
    c.vent(10, 3, 13, 7, horizontal=False)
    # 左上接线盒
    c.box(1, 2, 7, 8, "frameLo", "edge")
    c.rect(2, 3, 6, 7, "screenHi")
    # 三色接线端子
    for i, col in enumerate((RED, BLUE, AMBER)):
        c.rect(3 + i, 3, 3 + i, 4, col)
    # 接线盒内状态灯
    c.leds(3, 6, [GREEN, AMBER], block=1)
    # 三根粗电缆沿下部横贯（红/蓝/琥珀）
    for i, (col, lite) in enumerate(((RED, "#e06a50"), (BLUE, "#6aace8"), (AMBER, "#f0c860"))):
        y = 10 + i
        c.hline(1, 14, y, col)
        c.px(1, y, lite)
    # 电缆钢制卡箍
    for cx in (4, 10):
        c.vline(cx, 9, 12, STEEL_M)
        c.px(cx, 9, STEEL_HI)
        c.px(cx, 12, STEEL_LO)
    # 底部蓝色铭牌
    c.tag(1, 13, 6, 14, "#4a8fd9", "#6aace8")


def _molecular_reassembler_bottom(c):
    c.chassis("molecular_reassembler_bottom")
    # 十字稳定架
    c.hline(2, 13, 7, STEEL_M)
    c.hline(2, 13, 8, STEEL_LO)
    c.vline(7, 2, 13, STEEL_M)
    c.vline(8, 2, 13, STEEL_LO)
    # 四角稳定器支脚（橡胶脚垫 + 钢座 + 调平螺）
    for (x0, y0) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        c.box(x0, y0, x0 + 3, y0 + 3, "#25292e", "edge")
        c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, STEEL_M)
        c.px(x0 + 1, y0 + 1, STEEL_HI)
        c.px(x0 + 2, y0 + 2, STEEL_LO)
        c.px(x0 + 1, y0 + 2, "brass")
    # 支脚连杆
    c.line(4, 4, 6, 6, STEEL_M)
    c.line(11, 4, 9, 6, STEEL_M)
    c.line(4, 11, 6, 9, STEEL_M)
    c.line(11, 11, 9, 9, STEEL_M)
    # 中心水平气泡稳定器（绿泡）
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 8.0, y - 8.0)
            if 1.5 < d <= 2.3:
                c.px(x, y, STEEL_HI if (x + y) % 2 == 0 else STEEL_M)
            elif d <= 1.5:
                c.px(x, y, "#10171d")
    c.px(7, 8, GREEN)
    c.px(8, 8, GREEN)
    c.px(8, 7, GREEN)
    c.px(7, 7, WHITE)
    c.px(9, 9, GREEN_D)


# ════════════════════════════════════════════════════════════════════════
# 3. void_distillation_tower —— 虚空蒸馏塔
# ════════════════════════════════════════════════════════════════════════
def _void_distillation_tower_front(c):
    c.chassis("void_distillation_tower_front")
    # 虚空塔剖面观察窗：内区 (3,3)-(7,9)
    c.win(1, 1, 9, 11)
    c.rect(3, 3, 7, 9, "#140c24")
    # 塔壁
    c.vline(3, 3, 9, STEEL_LO)
    c.vline(7, 3, 9, "#3a3560")
    # 顶部虚空旋涡
    c.px(5, 3, WHITE)
    c.px(4, 3, PLASMA)
    c.px(6, 3, PLASMA)
    c.px(4, 4, "#6a48b8")
    c.px(6, 4, "#6a48b8")
    c.px(5, 4, PLASMA)
    # 两层黄铜塔板 + 溢流堰
    for yy in (5, 7):
        c.hline(4, 6, yy, "brass")
        c.px(4, yy, "brassHi")
        c.px(6, yy, "brassLo")
        c.px(6, yy + 1, "brassLo")
    # 塔板上紫色馏分液膜 + 下滴液滴
    c.px(4, 6, VIOLET)
    c.px(5, 6, PLASMA)
    c.px(4, 8, VIOLET)
    c.px(5, 8, VIOLET)
    c.px(6, 8, ARC)
    # 底部积液池
    c.rect(4, 9, 6, 9, VIOLET)
    c.px(5, 9, WHITE)
    # 负压表（右上）：指针偏左
    c.dial(12, 3, 2, 300, needle=VIOLET)
    # 馏分液位管（右中）
    c.vlevel(11, 6, 13, 11, 0.55, VIOLET, hi=WHITE)
    # 底部状态灯 + 紫色铭牌
    c.leds(2, 13, [VIOLET, CYAN, GREEN], block=1)
    c.tag(11, 12, 14, 13, "#6a48b8", PLASMA)


def _void_distillation_tower_top(c):
    c.chassis("void_distillation_tower_top")
    # 方形法兰座 + 四角螺栓
    c.box(2, 2, 13, 13, STEEL_LO, "edge")
    c.frame(3, 3, 12, 12, "frameLo")
    for (bx, by) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.px(bx, by, "rivet")
    # 圆形虚空抽口：黄铜法兰环 + 钢环 + 暗腔 + 紫色旋涡
    for y in range(2, 14):
        for x in range(2, 14):
            d = math.hypot(x - 8.0, y - 8.0)
            if 4.4 < d <= 5.0:
                c.px(x, y, "brass" if (x + y) % 2 == 0 else "brassLo")
            elif 3.6 < d <= 4.4:
                c.px(x, y, STEEL_HI if (x + y) % 3 == 0 else STEEL_M)
            elif 2.8 < d <= 3.6:
                c.px(x, y, "#1a1230")
            elif 1.8 < d <= 2.8:
                ang = math.atan2(y - 8.0, x - 8.0)
                sw = (ang + d * 1.1) % (math.pi / 2)
                if sw < 0.9:
                    c.px(x, y, VIOLET)
                elif sw < 1.4:
                    c.px(x, y, "#3a1f6a")
                else:
                    c.px(x, y, "#120a22")
            elif d <= 1.8:
                c.px(x, y, PLASMA if d > 0.9 else WHITE)


def _void_distillation_tower_side(c):
    c.chassis("void_distillation_side")
    # 左侧竖向虚空导管（钢护套 + 紫色内流）
    c.rect(1, 1, 4, 14, STEEL_LO)
    c.vline(1, 2, 13, STEEL_HI)
    c.vline(4, 2, 13, "edge")
    c.vline(2, 2, 13, "#3a1f6a")
    c.vline(3, 2, 13, VIOLET)
    # 导管黄铜法兰箍
    for fy in (3, 11):
        c.rect(1, fy, 4, fy, "brass")
        c.px(1, fy, "brassHi")
        c.px(4, fy, "brassLo")
    # 导管内虚空流辉光
    c.px(3, 6, PLASMA)
    c.px(3, 8, PLASMA)
    # 导管→冷凝器黄铜接头
    c.rect(4, 6, 5, 8, "brass")
    c.px(4, 6, "brassHi")
    c.px(5, 8, "brassLo")
    # 右侧冷凝器（翅片管）
    c.box(6, 4, 14, 11, "screenHi", "frameLo")
    for fx in (7, 9, 11, 13):
        c.vline(fx, 5, 10, STEEL_M)
        c.px(fx, 5, STEEL_HI)
        c.px(fx, 10, STEEL_LO)
    # 冷凝液滴
    for (dx, dy) in ((8, 6), (10, 8), (12, 6), (8, 9), (12, 9), (10, 6)):
        c.px(dx, dy, PLASMA if (dx + dy) % 2 == 0 else VIOLET)
    # 底部导轨 + 状态灯
    c.hline(6, 14, 13, "frameLo")
    c.leds(10, 13, [VIOLET, CYAN], block=1)


def _void_distillation_tower_back(c):
    c.chassis("void_distillation_back")
    # 顶部黄黑警示条
    c.hazard(2, 2, 13, 3)
    # 中央通风栅（黄铜框）
    c.box(4, 5, 10, 10, "dark", "brass")
    c.vent(5, 6, 9, 9, horizontal=True)
    # 左侧虚空警示牌（紫框暗底 + 涡纹）
    c.rect(1, 5, 3, 10, "#241a40")
    c.frame(1, 5, 3, 10, VIOLET)
    c.px(2, 6, PLASMA)
    c.px(1, 7, VIOLET)
    c.px(3, 7, VIOLET)
    c.px(2, 8, WHITE)
    c.px(2, 9, "#6a48b8")
    # 右侧指示灯面板
    c.box(12, 5, 14, 9, "dark", "frameLo")
    c.px(13, 6, RED)
    c.px(13, 7, RED_D)
    c.px(13, 8, PLASMA)
    # 底部黄黑警示条
    c.hazard(2, 12, 13, 13)


def _void_distillation_tower_bottom(c):
    c.chassis("void_distillation_bottom")
    # 暗色锚座钢板（切角八边形）
    c.rect(2, 2, 13, 13, "#181420")
    c.frame(2, 2, 13, 13, "edge")
    for (cx, cy) in ((2, 2), (3, 2), (2, 3), (13, 2), (12, 2), (13, 3),
                     (2, 13), (3, 13), (2, 12), (13, 13), (12, 13), (13, 12)):
        c.px(cx, cy, "edge")
    # 四角黄铜大锚栓（六角头）
    for (cx, cy) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.rect(cx - 1, cy - 1, cx + 1, cy + 1, "brass")
        c.px(cx - 1, cy - 1, "brassHi")
        c.px(cx + 1, cy + 1, "brassLo")
        c.px(cx, cy, "dark")
        c.px(cx - 1, cy + 1, "brassLo")
        c.px(cx + 1, cy - 1, "brassHi")
    # 十字虚空锚纹（紫色发光缝）
    c.hline(5, 10, 7, VIOLET)
    c.hline(5, 10, 8, "#3a1f6a")
    c.vline(7, 5, 10, VIOLET)
    c.vline(8, 5, 10, "#3a1f6a")
    # 中心虚空核心
    c.rect(7, 7, 8, 8, PLASMA)
    c.px(7, 7, WHITE)
    c.px(8, 8, VIOLET)


DESIGNS = {
    "aggregation_field": {
        "desc": "强场线圈约束聚合超固态奇异物质",
        "front": _aggregation_field_front,
        "side": _aggregation_field_side,
        "top": _aggregation_field_top,
        "back": _aggregation_field_back,
        "bottom": _aggregation_field_bottom,
    },
    "molecular_reassembler": {
        "desc": "光束逐原子重排分子结构",
        "front": _molecular_reassembler_front,
        "side": _molecular_reassembler_side,
        "top": _molecular_reassembler_top,
        "back": _molecular_reassembler_back,
        "bottom": _molecular_reassembler_bottom,
    },
    "void_distillation_tower": {
        "desc": "负压下蒸馏虚空馏分",
        "front": _void_distillation_tower_front,
        "side": _void_distillation_tower_side,
        "top": _void_distillation_tower_top,
        "back": _void_distillation_tower_back,
        "bottom": _void_distillation_tower_bottom,
    },
}
