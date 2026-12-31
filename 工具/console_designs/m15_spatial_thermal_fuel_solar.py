# -*- coding: utf-8 -*-
"""M15 终端贴图：空间压缩工厂 / 火力发电机组 / 燃料电池发电机组 / 太阳能光伏电站（16×16 逐像素）。

发电三台统一走 1970s 电厂控制台风格：锅炉火窗 / 电堆窗 / 光伏曲线屏配指针表、黄铜饰件与危险条。
"""
import math
from console_term_lib import *

GREEN_HI = "#7fe09a"
BLUE_HI = "#6aace8"
BLUE_LO = "#235a8e"


# ────────────────────────────── 空间压缩工厂 ──────────────────────────────
def _spatial_compressor_front(c):
    c.chassis("sp_front")
    # 空间扭曲观察窗（内区 5×5：x3..7, y3..7）：同心畸变环 + 中心受压缩方块
    c.win(1, 1, 9, 9)
    cx, cy = 5.5, 5.5
    for y in range(3, 8):
        for x in range(3, 8):
            d = math.hypot(x - cx, y - cy)
            if d <= 0.9:
                continue                       # 留给中心方块
            elif d <= 1.75:
                c.px(x, y, PLASMA)             # 内层畸变环
            elif d <= 2.35:
                c.px(x, y, "#6b55b5")          # 中层
            else:
                c.px(x, y, "#463a7c")          # 外层暗环
    # 中心受压缩方块（2×2）
    c.px(5, 5, WHITE)
    c.px(6, 5, GOLD)
    c.px(5, 6, GOLD)
    c.px(6, 6, AMBER_D)
    # 环上亮弧与四角畸变火花
    c.px(5, 4, ARC)
    c.px(6, 7, ARC)
    for (x, y) in ((3, 3), (7, 3), (3, 7), (7, 7)):
        c.px(x, y, ARC)
    # 稳定度表
    c.dial(12, 3, 2, 35, needle=PLASMA)
    # 运行状态灯
    c.leds(11, 7, [GREEN, AMBER], block=1)
    # 约束线圈
    c.box(10, 9, 14, 13, "dark", "edge")
    c.hline(11, 13, 10, COPPER_HI)
    c.hline(11, 13, 11, COPPER)
    c.hline(11, 13, 12, COPPER_LO)
    c.px(12, 11, PLASMA)
    # 铭牌读数
    c.readout(1, 10, "SP", PLASMA)


def _spatial_compressor_side(c):
    c.chassis("sp_side")
    # 三条动力母排（铜排）
    for y in (2, 5, 8):
        c.rect(1, y, 5, y + 1, COPPER)
        c.hline(1, 5, y, COPPER_HI)
        c.hline(1, 5, y + 1, COPPER_LO)
    # 母排黄铜夹块
    c.rect(1, 10, 5, 10, "brass")
    c.hline(1, 5, 10, "brassHi")
    # 约束线圈（右侧大环，中心 10,8.5；绕组按角度交替明暗）
    cx, cy = 10.0, 8.5
    for y in range(4, 14):
        for x in range(5, 15):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if 1.6 <= d <= 4.3:
                ang = math.atan2(dy, dx)
                band = int((ang + math.pi) / (2 * math.pi) * 12) % 2
                if d > 3.8:
                    c.px(x, y, COPPER if band == 0 else COPPER_LO)
                else:
                    c.px(x, y, COPPER_HI if band == 0 else COPPER_LO)
            elif d < 1.6:
                c.px(x, y, PLASMA)
    c.px(9, 8, ARC)
    c.px(10, 8, ARC)
    # 识别铭牌
    c.tag(1, 11, 5, 12, "#5a4a9a", line=PLASMA)


def _spatial_compressor_top(c):
    c.chassis("sp_top")
    # 场发生器：黄铜外环 + 绕组线圈环 + 暗槽 + 等离子核心（外径 12×12）
    cx, cy = 7.5, 7.5
    for y in range(1, 15):
        for x in range(1, 15):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            if 5.4 <= d <= 6.4:
                if dx < 0 and dy < 0:
                    c.px(x, y, "brassHi")
                elif dx > 0 and dy > 0:
                    c.px(x, y, "brassLo")
                else:
                    c.px(x, y, "brass")
            elif 3.9 <= d < 5.4:
                band = int((ang + math.pi) / (2 * math.pi) * 16) % 2
                c.px(x, y, COPPER_HI if band == 0 else COPPER_LO)
            elif 2.4 <= d < 3.9:
                c.px(x, y, "dark")
            elif d < 2.4:
                c.px(x, y, PLASMA if d > 1.0 else ARC)
    c.px(7, 7, WHITE)
    c.px(8, 8, WHITE)
    # 四个场发射极
    for (x, y) in ((7, 1), (8, 1), (7, 14), (8, 14)):
        c.px(x, y, "brassHi")
    for (x, y) in ((1, 7), (1, 8), (14, 7), (14, 8)):
        c.px(x, y, "brassHi")


def _spatial_compressor_back(c):
    c.chassis("sp_back")
    # 顶部黄黑警示条
    c.hazard(1, 2, 14, 3)
    # 警示三角 + 闪电
    for x0, x1, y in ((3, 3, 5), (2, 4, 6), (2, 4, 7), (1, 5, 8), (1, 5, 9)):
        c.hline(x0, x1, y, AMBER)
    for (x, y) in ((3, 6), (3, 7), (2, 7), (2, 8), (3, 8), (3, 9)):
        c.px(x, y, "dark")
    # 通风格栅
    c.box(6, 5, 13, 12, "dark", "frameLo")
    for y in (6, 8, 10):
        c.hline(7, 12, y, STEEL_M)
        c.px(7, y, STEEL_HI)
    for y in (7, 9, 11):
        c.hline(7, 12, y, STEEL_LO)
    # 警示铭牌
    c.tag(1, 11, 5, 12, AMBER_D, line=AMBER)


def _spatial_compressor_bottom(c):
    c.chassis("sp_bottom")
    # 重力锚座底板（厚钢板 + 斜角）
    c.box(1, 2, 14, 13, STEEL_LO, "edge")
    c.hline(2, 13, 3, STEEL_M)
    c.vline(2, 3, 12, STEEL_M)
    c.hline(2, 13, 12, "#1c2024")
    c.vline(13, 3, 12, "#1c2024")
    # 四角重力锚栓
    for (x, y) in ((2, 3), (11, 3), (2, 10), (11, 10)):
        c.rect(x, y, x + 1, y + 1, "brass")
        c.px(x, y, "brassHi")
        c.px(x + 1, y + 1, "brassLo")
        c.px(x + 1, y, "dark")
    # 中心重力环
    cx, cy = 7.5, 7.5
    for y in range(4, 12):
        for x in range(4, 12):
            d = math.hypot(x - cx, y - cy)
            if 3.0 <= d <= 3.9:
                c.px(x, y, "brass" if (x + y) < 15 else "brassLo")
            elif d < 3.0:
                c.px(x, y, "dark")
    # 向下重力箭头
    c.rect(7, 5, 8, 7, AMBER)
    c.hline(6, 9, 8, AMBER)
    c.hline(7, 8, 9, AMBER)
    c.px(7, 5, WHITE)


# ────────────────────────────── 火力发电机组 ──────────────────────────────
def _thermal_power_unit_front(c):
    c.chassis("th_front")
    # 锅炉火窗（内区 5×6：x3..7, y3..8）
    c.win(1, 1, 9, 10)
    c.rect(3, 3, 7, 8, "#1c0d08")
    # 橙红火焰：底部炽热金黄、中段橙、火舌红
    heights = {3: 2, 4: 4, 5: 5, 6: 4, 7: 2}
    for x, h in heights.items():
        for k in range(h):
            y = 7 - k
            if k == h - 1:
                col = RED_D
            elif k == 0:
                col = GOLD
            elif k >= h - 2:
                col = RED
            else:
                col = ORANGE
            c.px(x, y, col)
    # 炉排
    c.hline(3, 7, 8, STEEL_LO)
    c.px(3, 8, STEEL_M)
    c.px(4, 8, "dark")
    c.px(6, 8, "dark")
    c.px(7, 8, STEEL_M)
    # 蒸汽压力表 / 功率表
    c.dial(12, 3, 2, 65, needle=RED)
    c.dial(12, 9, 2, 110, needle=AMBER)
    # 调压旋钮
    c.knob(11, 12, 45, "brass")
    # 机组铭牌
    c.tag(1, 11, 6, 12, RED_D, line=ORANGE)


def _thermal_power_unit_side(c):
    c.chassis("th_side")
    # 煤斗（上宽下窄漏斗 + 煤块）
    c.rect(1, 2, 6, 2, STEEL_M)
    c.hline(1, 6, 2, STEEL_HI)
    c.rect(1, 3, 6, 4, "#22252a")
    c.rect(2, 5, 5, 6, "#22252a")
    c.rect(3, 7, 4, 9, "#22252a")
    # 煤斗钢壁
    for (x, y) in ((1, 3), (1, 4), (6, 3), (6, 4), (2, 5), (2, 6), (5, 5), (5, 6),
                   (3, 7), (4, 7), (3, 8), (4, 8), (3, 9), (4, 9)):
        c.px(x, y, STEEL_LO)
    # 煤块
    for (x, y, col) in ((2, 3, "#595d64"), (4, 3, "#3a3d42"), (5, 4, "#595d64"),
                        (3, 4, "#4a4e54"), (2, 5, "#595d64"), (4, 5, "#3a3d42"),
                        (3, 6, "#595d64"), (5, 6, "#4a4e54"), (3, 8, "#4a4e54"),
                        (4, 9, "#3a3d42")):
        c.px(x, y, col)
    # 汽轮机壳（钢制圆筒 + 分面法兰 + 螺栓 + 主轴伸出端）
    c.box(8, 4, 13, 12, STEEL_M, "edge")
    c.hline(9, 12, 5, STEEL_HI)
    c.hline(9, 12, 11, STEEL_LO)
    c.hline(8, 13, 7, STEEL_HI)
    c.hline(8, 13, 8, STEEL_LO)
    c.px(10, 7, "brassHi")
    c.px(12, 7, "brassHi")
    c.px(14, 7, "brassHi")
    c.px(14, 8, "brassLo")
    # 顶部蒸汽进管
    c.pipe_v(10, 1, 3, "copper")
    # 机组铭牌
    c.tag(1, 11, 5, 12, ORANGE_D, line=ORANGE)


def _thermal_power_unit_top(c):
    c.chassis("th_top")
    # 砖砌烟囱（俯视：红砖环 + 烟道黑孔）
    cx, cy = 5.0, 5.0
    for y in range(1, 10):
        for x in range(1, 10):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d <= 3.7:
                if d > 2.5:
                    if dx < 0 and dy < 0:
                        c.px(x, y, RED)
                    elif dx > 0 and dy > 0:
                        c.px(x, y, RED_D)
                    else:
                        c.px(x, y, "#b33f2a")
                elif d > 1.5:
                    c.px(x, y, "#3a120c")
                else:
                    c.px(x, y, "dark")
            elif d <= 4.1:
                c.px(x, y, "edge")
    # 蒸汽管：竖管 + 横管弯头 + 黄铜法兰
    c.pipe_v(12, 1, 5, "copper")
    c.pipe_h(6, 8, 14, "copper")
    c.rect(12, 3, 14, 4, "brass")
    c.hline(12, 14, 3, "brassHi")
    c.hline(12, 14, 4, "brassLo")
    c.vline(8, 5, 9, "brass")
    c.px(8, 5, "brassHi")
    c.px(8, 9, "brassLo")
    # 煤仓口（顶视，内有煤块）
    c.box(2, 10, 8, 13, "#22252a", "frameLo")
    for (x, y, col) in ((3, 11, "#595d64"), (5, 11, "#4a4e54"), (6, 12, "#3a3d42"),
                        (4, 12, "#595d64"), (7, 11, "#3a3d42"), (3, 12, "#4a4e54")):
        c.px(x, y, col)
    c.hline(2, 8, 10, "brassHi")


def _thermal_power_unit_back(c):
    c.chassis("th_back")
    # 排烟百叶
    c.box(1, 2, 14, 8, "dark", "frameLo")
    for y in (3, 5, 7):
        c.hline(2, 13, y, STEEL_M)
        c.px(2, y, STEEL_HI)
    for y in (4, 6):
        c.hline(2, 13, y, STEEL_LO)
    # 积灰烟痕
    for (x, y) in ((4, 3), (5, 3), (10, 5), (11, 7), (6, 6)):
        c.px(x, y, "#2a2c30")
    # 水平烟道总管 + 黄铜法兰
    c.pipe_h(11, 1, 14, "steel")
    for (x, y) in ((3, 12), (4, 11), (11, 12), (12, 11)):
        c.px(x, y, "#3a3e44")
    c.rect(6, 10, 8, 13, "brass")
    c.vline(6, 10, 13, "brassHi")
    c.vline(8, 10, 13, "brassLo")
    c.px(7, 11, "dark")
    c.px(7, 13, "dark")


def _thermal_power_unit_bottom(c):
    c.chassis("th_bottom")
    # 灰坑
    c.box(1, 2, 14, 13, "#1c1814", STEEL_LO)
    # 灰渣堆
    c.hline(2, 6, 11, "#55524c")
    c.hline(8, 12, 11, "#4a4742")
    c.hline(3, 5, 10, "#5f5b54")
    c.hline(9, 11, 10, "#55524c")
    c.px(4, 9, "#6a665e")
    c.px(10, 9, "#55524c")
    c.hline(2, 13, 12, "#3e3b36")
    # 余烬
    for (x, y, col) in ((2, 9, ORANGE_D), (5, 10, ORANGE_D), (6, 11, RED_D),
                        (9, 9, ORANGE_D), (10, 10, RED_D), (13, 11, ORANGE_D)):
        c.px(x, y, col)
    # 铸铁炉栅（竖条）
    for bx in (3, 7, 11):
        c.rect(bx, 3, bx + 1, 12, STEEL_M)
        c.vline(bx, 3, 12, STEEL_HI)
        c.vline(bx + 1, 3, 12, STEEL_LO)
    # 角部锚栓
    for (x, y) in ((2, 3), (13, 3), (2, 11), (13, 11)):
        c.px(x, y, "brassHi")


# ────────────────────────────── 燃料电池发电机组 ──────────────────────────────
def _fuel_cell_plant_front(c):
    c.chassis("fc_front")
    # 电堆观察窗（内区 5×6：x3..7, y3..8）
    c.win(1, 1, 9, 10)
    # 上端黄铜端板
    c.hline(3, 7, 3, "brass")
    c.px(3, 3, "brassHi")
    c.px(7, 3, "brassLo")
    # 双极板（石墨）与膜电极交替叠层
    for y in (4, 6, 8):
        for x in range(3, 8):
            c.px(x, y, STEEL_LO if x % 2 == 0 else "#2a2e33")
    for y in (5, 7):
        c.hline(3, 7, y, CYAN_D)
        c.px(4, y, CYAN)
        c.px(6, y, CYAN)
    # 蓝色水珠与底部积水
    c.px(5, 4, BLUE)
    c.px(5, 5, BLUE)
    c.px(7, 6, BLUE)
    c.px(7, 7, BLUE)
    c.px(4, 8, BLUE)
    c.px(5, 8, CYAN)
    c.px(6, 8, BLUE_LO)
    # 电压表 / 电流表
    c.dial(12, 3, 2, 55, needle=GREEN)
    c.dial(12, 9, 2, 125, needle=BLUE)
    # 调节旋钮
    c.knob(11, 12, 90, "brass")
    # H2（绿）/ O2（蓝）管接口
    for cx, col in ((2.5, GREEN), (6.5, BLUE)):
        for yy in range(11, 15):
            for xx in range(1, 9):
                d = math.hypot(xx - cx, yy - 12.5)
                if d <= 2.15:
                    if d > 1.4:
                        c.px(xx, yy, "brass")
                    elif d > 0.8:
                        c.px(xx, yy, "dark")
                    else:
                        c.px(xx, yy, col)


def _fuel_cell_plant_top(c):
    c.chassis("fc_top")
    # 排汽帽（圆形径向格栅）
    cx, cy = 5.0, 5.0
    for y in range(1, 10):
        for x in range(1, 10):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d <= 4.2:
                if d > 3.2:
                    if dx < 0 and dy < 0:
                        c.px(x, y, STEEL_HI)
                    elif dx > 0 and dy > 0:
                        c.px(x, y, STEEL_LO)
                    else:
                        c.px(x, y, STEEL_M)
                else:
                    ang = math.atan2(dy, dx)
                    band = int((ang + math.pi) / (2 * math.pi) * 8) % 2
                    c.px(x, y, STEEL_LO if band == 0 else "dark")
    c.px(5, 5, STEEL_HI)
    # 排汽短管
    c.pipe_h(2, 10, 14, "steel")
    # 注水帽（黄铜滚花盖）
    c.rect(10, 10, 13, 13, "brass")
    c.hline(10, 13, 10, "brassHi")
    c.vline(10, 10, 13, "brassHi")
    c.hline(10, 13, 13, "brassLo")
    c.vline(13, 10, 13, "brassLo")
    c.rect(11, 11, 12, 12, "brassLo")
    c.px(11, 11, "brassHi")
    c.px(12, 12, "dark")
    c.px(10, 10, "dark")
    c.px(13, 13, "dark")
    # 水珠标记
    c.px(8, 11, CYAN)
    c.px(8, 12, BLUE)
    c.px(8, 13, BLUE_LO)


def _fuel_cell_plant_side(c):
    c.chassis("fc_side")
    # 氢气歧管（绿）
    c.vline(2, 1, 13, GREEN_HI)
    c.vline(3, 1, 13, GREEN)
    c.vline(4, 1, 13, GREEN_D)
    c.rect(1, 3, 5, 4, "brass")
    c.hline(1, 5, 3, "brassHi")
    c.hline(1, 5, 4, "brassLo")
    c.knob(2, 6, 90, "brass")
    # 氧气歧管（蓝）
    c.vline(11, 1, 13, BLUE_HI)
    c.vline(12, 1, 13, BLUE)
    c.vline(13, 1, 13, BLUE_LO)
    c.rect(10, 9, 14, 10, "brass")
    c.hline(10, 14, 9, "brassHi")
    c.hline(10, 14, 10, "brassLo")
    c.knob(11, 6, 270, "brass")
    # 中央电堆接头
    c.box(6, 5, 9, 12, "dark", "frameLo")
    for y in (6, 8, 10):
        c.hline(7, 8, y, CYAN)
    for y in (7, 9, 11):
        c.hline(7, 8, y, STEEL_M)
    # 歧管支管接入
    c.hline(5, 5, 6, GREEN)
    c.px(5, 7, GREEN_D)
    c.hline(10, 10, 8, BLUE)
    c.px(10, 9, BLUE_LO)


def _fuel_cell_plant_back(c):
    c.chassis("fc_back")
    # 通风百叶（左侧）
    c.box(1, 2, 7, 13, "dark", "frameLo")
    for y in (3, 5, 7, 9, 11):
        c.hline(2, 6, y, STEEL_M)
        c.px(2, y, STEEL_HI)
    for y in (4, 6, 8, 10, 12):
        c.hline(2, 6, y, STEEL_LO)
    # 黄铜铭牌（刻字 H + 水滴）
    c.box(9, 2, 14, 10, "brass", "edge")
    c.px(9, 2, "brassHi")
    c.px(14, 2, "brassHi")
    c.px(9, 10, "brassLo")
    c.px(14, 10, "brassLo")
    c.readout(10, 3, "H", "dark")
    c.hline(10, 13, 9, "brassLo")
    c.px(13, 4, BLUE)
    c.px(13, 5, CYAN)
    # H2/O2 色标
    c.box(9, 11, 14, 13, "dark", "edge")
    c.rect(10, 12, 11, 12, GREEN)
    c.rect(12, 12, 13, 12, BLUE)


def _fuel_cell_plant_bottom(c):
    c.chassis("fc_bottom")
    # 冷凝水排口：黄铜法兰环 + 密封槽 + 蓝色积水与排水篦
    cx, cy = 7.5, 7.5
    for y in range(1, 15):
        for x in range(1, 15):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d <= 5.6:
                if d > 4.4:
                    if dx < 0 and dy < 0:
                        c.px(x, y, "brassHi")
                    elif dx > 0 and dy > 0:
                        c.px(x, y, "brassLo")
                    else:
                        c.px(x, y, "brass")
                elif d > 3.3:
                    c.px(x, y, "dark")
                else:
                    c.px(x, y, BLUE if (x + y) % 3 else CYAN)
    # 排水篦条
    for bx in (6, 8):
        c.vline(bx, 5, 10, "dark")
    # 四处地脚螺栓
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "brass")
        c.px(x, y, "brassHi")
        c.px(x + 1, y + 1, "brassLo")


# ────────────────────────────── 太阳能光伏电站 ──────────────────────────────
def _solar_pv_plant_front(c):
    c.chassis("sol_front")
    # 光伏曲线屏（内区 7×7：x2..8, y2..8）
    c.crt(1, 1, 9, 9)
    # 小太阳
    c.px(3, 3, GOLD)
    c.px(3, 2, AMBER)
    c.px(3, 4, AMBER)
    c.px(2, 3, AMBER)
    c.px(4, 3, AMBER)
    # 辐照度曲线（琥珀）与功率曲线（青）：双钟形
    irr = ((3, 6), (4, 5), (5, 4), (6, 4), (7, 5), (8, 6))
    pwr = ((3, 7), (4, 6), (5, 5), (6, 5), (7, 6), (8, 7))
    for i in range(len(irr) - 1):
        c.line(irr[i][0], irr[i][1], irr[i + 1][0], irr[i + 1][1], AMBER)
    for i in range(len(pwr) - 1):
        c.line(pwr[i][0], pwr[i][1], pwr[i + 1][0], pwr[i + 1][1], CYAN)
    # 底部横轴
    c.hline(2, 8, 8, STEEL_LO)
    # 辐照表
    c.dial(12, 3, 2, 100, needle=GOLD)
    # 逆变器散热栅
    c.box(10, 7, 14, 11, "dark", "edge")
    c.vent(11, 8, 13, 10, horizontal=True, dark_c="dark", hi_c=STEEL_LO)
    # 调节旋钮
    c.knob(11, 12, 45, "brass")
    # 铭牌读数
    c.readout(1, 10, "PV", GOLD)


def _solar_pv_plant_top(c):
    c.chassis("sol_top")
    # 太阳能电池板：铝框 + 悬空缝
    c.rect(1, 2, 14, 13, "dark")
    c.frame(1, 2, 14, 13, STEEL_HI)
    c.hline(1, 14, 2, STEEL_HI)
    c.vline(1, 2, 13, STEEL_HI)
    c.hline(1, 14, 13, "frameLo")
    c.vline(14, 2, 13, "frameLo")
    # 电池片（2 行 × 3 列蓝色片 + 银栅线）
    for (y0, y1) in ((3, 6), (8, 11)):
        for x0 in (2, 6, 10):
            c.rect(x0, y0, x0 + 2, y1, BLUE)
            c.hline(x0, x0 + 2, y0, BLUE_HI)
            c.hline(x0, x0 + 2, y1, BLUE_LO)
            c.vline(x0 + 1, y0, y1, STEEL_HI)
    # 太阳反光（斜向高光）
    for (x, y) in ((2, 3), (3, 4), (4, 5), (5, 6), (6, 7)):
        c.px(x, y, WHITE)
    for (x, y) in ((4, 3), (5, 4), (6, 5)):
        c.px(x, y, "#a8cce8")


def _solar_pv_plant_side(c):
    c.chassis("sol_side")
    # 逆变器箱体
    c.rect(1, 2, 9, 9, STEEL_LO)
    c.frame(1, 2, 9, 9, "edge")
    c.hline(1, 9, 2, STEEL_HI)
    c.vline(1, 2, 9, STEEL_HI)
    # 品牌横条
    c.hline(2, 8, 3, "brassHi")
    c.px(2, 3, "brass")
    c.px(8, 3, "brassLo")
    # 小显示屏（功率柱）
    c.rect(3, 4, 7, 6, "screen")
    c.vline(4, 5, 6, CYAN)
    c.vline(5, 4, 6, CYAN)
    c.vline(6, 5, 6, GREEN)
    c.px(4, 6, WHITE)
    # 状态灯
    c.leds(3, 8, [GREEN, AMBER], block=1)
    # 直流电缆（红 / 钢灰）+ 黄铜格兰头
    c.pipe_h(4, 10, 14, "red")
    c.vline(9, 4, 6, "brass")
    c.px(9, 4, "brassHi")
    c.px(9, 6, "brassLo")
    c.pipe_h(8, 10, 14, "steel")
    c.vline(9, 8, 10, "brass")
    c.px(9, 8, "brassHi")
    c.px(9, 10, "brassLo")
    # 接线端子
    c.rect(11, 12, 13, 13, "brass")
    c.px(11, 12, "brassHi")
    c.px(13, 13, "brassLo")
    c.px(12, 13, "dark")
    # 铭牌读数
    c.readout(1, 10, "DC", CYAN)


def _solar_pv_plant_back(c):
    c.chassis("sol_back")
    # 通风格栅
    c.box(1, 2, 7, 8, "dark", "frameLo")
    for y in (3, 5, 7):
        c.hline(2, 6, y, STEEL_M)
        c.px(2, y, STEEL_HI)
    for y in (4, 6):
        c.hline(2, 6, y, STEEL_LO)
    # AC 标识
    c.readout(8, 2, "AC", AMBER)
    # 警示条
    c.hazard(8, 7, 14, 8)
    # 交流接线端子排（三只黄铜接线柱）
    c.box(1, 10, 14, 13, "dark", "frameLo")
    for x in (3, 7, 11):
        c.rect(x, 11, x + 1, 12, "brass")
        c.px(x, 11, "brassHi")
        c.px(x + 1, 11, "dark")
        c.px(x + 1, 12, "brassLo")


def _solar_pv_plant_bottom(c):
    c.chassis("sol_bottom")
    # 四角支架脚
    for (x0, y0) in ((1, 1), (12, 1), (1, 13), (12, 13)):
        c.rect(x0, y0, x0 + 2, y0 + 1, STEEL_M)
        c.hline(x0, x0 + 2, y0, STEEL_HI)
        c.hline(x0, x0 + 2, y0 + 1, STEEL_LO)
        c.px(x0 + 1, y0 + 1, "brassHi")
    # 两道 C 型安装导轨
    for y in (4, 9):
        c.hline(1, 14, y, STEEL_HI)
        c.hline(1, 14, y + 1, "#3e444c")
        c.hline(1, 14, y + 2, STEEL_LO)
    # 黄铜压块（跨导轨）
    for x in (3, 11):
        c.rect(x, 3, x + 1, 6, "brass")
        c.px(x, 3, "brassHi")
        c.px(x + 1, 6, "brassLo")
        c.rect(x, 8, x + 1, 11, "brass")
        c.px(x, 8, "brassHi")
        c.px(x + 1, 11, "brassLo")
    # 导轨长孔
    for x in (6, 8):
        c.px(x, 5, "dark")
        c.px(x, 10, "dark")
    # 接地铜排
    c.px(8, 7, COPPER)
    c.px(8, 8, COPPER_LO)


DESIGNS = {
    "spatial_compressor": {
        "desc": "折叠局部空间压缩物资",
        "front": _spatial_compressor_front,
        "side": _spatial_compressor_side,
        "top": _spatial_compressor_top,
        "back": _spatial_compressor_back,
        "bottom": _spatial_compressor_bottom,
    },
    "thermal_power_unit": {
        "desc": "燃煤锅炉驱动汽轮机发电",
        "front": _thermal_power_unit_front,
        "side": _thermal_power_unit_side,
        "top": _thermal_power_unit_top,
        "back": _thermal_power_unit_back,
        "bottom": _thermal_power_unit_bottom,
    },
    "fuel_cell_plant": {
        "desc": "氢氧燃料电池电堆发电",
        "front": _fuel_cell_plant_front,
        "side": _fuel_cell_plant_side,
        "top": _fuel_cell_plant_top,
        "back": _fuel_cell_plant_back,
        "bottom": _fuel_cell_plant_bottom,
    },
    "solar_pv_plant": {
        "desc": "太阳能光伏阵列逆变发电",
        "front": _solar_pv_plant_front,
        "side": _solar_pv_plant_side,
        "top": _solar_pv_plant_top,
        "back": _solar_pv_plant_back,
        "bottom": _solar_pv_plant_bottom,
    },
}
