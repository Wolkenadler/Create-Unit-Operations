# -*- coding: utf-8 -*-
"""m01 电弧炉 / 区域熔炼炉 / 直拉单晶炉 三台中控台的逐像素绘制函数（16×16×5 面）。"""
import math

from console_term_lib import *


# ══════════════════════════════════════════════════════════════════════════
# arc_furnace 电弧炉：石墨电极电弧熔化硅料/金属
# ══════════════════════════════════════════════════════════════════════════

def _arc_furnace_front(c):
    c.chassis("arc_furnace_front")
    # 左：电弧观察窗（两根石墨电极夹 + 锯齿电弧 + 橙熔池）
    ix0, iy0, ix1, iy1 = c.win(1, 1, 8, 10)
    c.rect(ix0, iy0, ix1, iy1, "#221310")
    # 电极夹（顶部横梁）与两根石墨电极
    c.px(3, 3, STEEL_HI)
    c.px(4, 3, STEEL_M)
    c.px(5, 3, STEEL_M)
    c.px(6, 3, STEEL_HI)
    c.vline(3, 4, 5, STEEL_M)
    c.vline(6, 4, 5, STEEL_M)
    c.px(3, 5, STEEL_LO)
    c.px(6, 5, STEEL_LO)
    # 锯齿电弧（青白）
    c.px(4, 5, ARC)
    c.px(5, 5, WHITE)
    c.px(4, 6, WHITE)
    c.px(5, 6, ARC)
    # 熔池（橙 + 金高光）
    c.px(3, 7, ORANGE)
    c.px(4, 7, GOLD)
    c.px(5, 7, ORANGE)
    c.px(6, 7, ORANGE)
    c.px(3, 8, ORANGE_D)
    c.px(4, 8, ORANGE)
    c.px(5, 8, ORANGE)
    c.px(6, 8, ORANGE_D)
    # 右上：电流表（指针偏右）
    c.dial(11.5, 4, 3, 58, face="#10171d", needle=AMBER)
    c.readout(9, 8, "A", CYAN)
    # 底：黄铜旋钮 + 红色合闸手柄 + 三色灯（绿/黄/红）
    c.knob(2, 11, pointer=35)
    c.rect(5, 11, 8, 13, "dark")
    c.line(6, 13, 8, 11, RED)
    c.px(6, 13, RED_D)
    c.px(7, 13, RED_D)
    c.px(8, 11, GOLD)
    c.rect(12, 11, 14, 13, "dark")
    c.rect(12, 11, 13, 11, GREEN)
    c.px(12, 11, WHITE)
    c.rect(12, 12, 13, 12, AMBER)
    c.px(12, 12, WHITE)
    c.rect(12, 13, 13, 13, RED)


def _arc_furnace_top(c):
    c.chassis("arc_furnace_top")
    # 方形烟囱：外罩 -> 斜角箍 -> 黄铜烟道箍 -> 烟道口（余烬微光）
    c.frame(2, 2, 13, 13, "edge")
    c.frame(3, 3, 12, 12, "frameHi")
    c.rect(4, 4, 11, 11, "frame")
    c.frame(5, 5, 10, 10, "brass")
    c.hline(5, 10, 5, "brassHi")
    c.vline(5, 5, 10, "brassHi")
    c.hline(5, 10, 10, "brassLo")
    c.vline(10, 5, 10, "brassLo")
    c.rect(6, 6, 9, 9, "dark")
    c.rect(7, 7, 8, 8, "#2a1510")
    c.px(7, 8, ORANGE_D)
    c.px(8, 7, "#3a1a10")
    # 四角螺栓
    for (x, y) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.px(x, y, "brassLo")


def _arc_furnace_side(c):
    c.chassis("arc_furnace_side")
    # 顶部电缆夹排
    c.hline(1, 14, 2, "brassLo")
    c.px(2, 2, "brassHi")
    c.px(7, 2, "brassHi")
    c.px(12, 2, "brassHi")
    # 三根粗电缆（三相色环：红 / 黄 / 蓝）
    for x0, band in ((2, RED), (6, AMBER), (10, BLUE)):
        c.vline(x0, 3, 9, "#4d545e")
        c.vline(x0 + 1, 3, 9, "#2c3038")
        c.vline(x0 + 2, 3, 9, "#1a1c20")
        c.rect(x0, 5, x0 + 2, 6, band)
        c.px(x0 + 2, 6, "#1a1c20")
        # 电缆接头（黄铜格兰头）
        c.rect(x0, 10, x0 + 2, 10, "brassLo")
        c.px(x0, 10, "brassHi")
    # 底部铜排（3px 厚）
    c.pipe_h(11, 1, 14, "copper")
    c.px(4, 12, "brassLo")
    c.px(9, 12, "brassLo")


def _arc_furnace_back(c):
    c.chassis("arc_furnace_back")
    # 上部：排烟栅（黄铜边框 + 横向百叶）
    c.frame(1, 1, 14, 8, "brassLo")
    c.hline(1, 14, 1, "brassHi")
    c.vent(2, 2, 13, 7, horizontal=True, dark_c="dark", hi_c="frameLo")
    # 左下：高压警告牌（琥珀底 + 闪电）
    c.box(2, 9, 7, 13, AMBER, "dark")
    c.px(5, 10, "dark")
    c.px(4, 11, "dark")
    c.px(5, 11, "dark")
    c.px(4, 12, "dark")
    # 右下：黄铜铭牌 + 黄黑警示条
    c.rect(9, 9, 13, 11, "brass")
    c.hline(9, 13, 9, "brassHi")
    c.hline(9, 13, 11, "brassLo")
    c.vline(13, 9, 11, "brassLo")
    c.hline(10, 12, 10, "brassLo")
    c.hazard(9, 12, 13, 13)


def _arc_furnace_bottom(c):
    c.chassis("arc_furnace_bottom")
    # 钢底板 + 角螺栓
    c.rect(2, 2, 13, 13, STEEL_LO)
    c.frame(2, 2, 13, 13, STEEL_M)
    c.hline(3, 12, 2, STEEL_HI)
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.px(x, y, STEEL_HI)
    # 排渣栅（黄铜框 + 钢栅条，缝内见炉渣余火）
    c.frame(4, 4, 11, 11, "brassLo")
    c.hline(5, 10, 4, "brass")
    c.vent(5, 5, 10, 10, horizontal=True, dark_c="dark", hi_c=STEEL_M)
    c.px(7, 7, ORANGE_D)
    c.px(8, 7, ORANGE_D)
    c.px(7, 9, "#5a2a14")


# ══════════════════════════════════════════════════════════════════════════
# zone_refiner 区域熔炼炉：移动加热环反复扫过硅锭提纯（分凝）
# ══════════════════════════════════════════════════════════════════════════

def _zone_refiner_front(c):
    c.chassis("zone_refiner_front")
    # 上：CRT 温度曲线屏（琥珀折线，峰顶金色）
    c.crt(1, 1, 13, 6)
    segs = ((2, 5, 3, 4), (3, 4, 4, 4), (4, 4, 5, 3), (5, 3, 6, 2),
            (6, 2, 7, 2), (7, 2, 8, 2), (8, 2, 9, 3), (9, 3, 10, 4),
            (10, 4, 11, 4), (11, 4, 12, 5))
    for (x0, y0, x1, y1) in segs:
        c.line(x0, y0, x1, y1, AMBER)
    c.px(6, 2, GOLD)
    c.px(7, 2, GOLD)
    c.px(8, 2, GOLD)
    # 左下：横躺熔区窗（硅锭 + 橙色加热环）
    ix0, iy0, ix1, iy1 = c.win(1, 7, 9, 13)
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    # 加热环顶弧（窗口内第 1 行）
    c.px(4, 9, ORANGE_D)
    c.px(5, 9, ORANGE)
    c.px(6, 9, ORANGE_D)
    # 硅锭上排（亮）与加热区（金）
    c.px(3, 10, STEEL_HI)
    c.px(4, 10, STEEL_HI)
    c.px(5, 10, GOLD)
    c.px(6, 10, STEEL_HI)
    c.px(7, 10, STEEL_HI)
    # 硅锭下排（暗）与环底（橙）
    c.px(3, 11, STEEL_M)
    c.px(4, 11, STEEL_M)
    c.px(5, 11, ORANGE)
    c.px(6, 11, STEEL_M)
    c.px(7, 11, STEEL_M)
    # 右下：行程表（表盘）+ 底部行程刻度
    c.dial(12, 10, 2.5, 135, face="#10171d", needle=CYAN)
    c.hline(10, 14, 13, "frameLo")
    c.px(10, 13, "rivet")
    c.px(12, 13, "rivet")
    c.px(14, 13, "rivet")


def _zone_refiner_top(c):
    c.chassis("zone_refiner_top")
    # 横向硅锭通道（左右贯通）
    c.frame(1, 5, 14, 10, "frameLo")
    c.rect(2, 6, 13, 9, "dark")
    c.hline(2, 13, 6, "#12181e")
    c.hline(2, 13, 9, "#12181e")
    # 硅锭（上亮下暗）
    c.hline(2, 13, 7, STEEL_HI)
    c.hline(2, 13, 8, STEEL_M)
    # 三道铜加热环（竖向跨过硅锭，环心灼热）
    for cx in (4, 8, 12):
        c.vline(cx - 1, 4, 11, COPPER_HI)
        c.vline(cx, 4, 11, COPPER)
        c.vline(cx + 1, 4, 11, COPPER_LO)
        c.px(cx, 4, "brassHi")
        c.px(cx, 11, "brassLo")
        c.px(cx, 7, GOLD)
        c.px(cx, 8, ORANGE)


def _zone_refiner_side(c):
    c.chassis("zone_refiner_side")
    # 两根陶瓷绝缘子立柱（带伞裙凸缘）
    for x0 in (3, 10):
        c.rect(x0, 1, x0 + 1, 13, "#cfc9ba")
        c.vline(x0, 1, 13, "#e6e2d6")
        for y in (2, 7, 12):
            c.hline(x0 - 1, x0 + 2, y, "#b2ac9c")
            c.px(x0 - 1, y, "#ddd8ca")
            c.px(x0 + 2, y, "#8f8a7c")
    # 两道水平铜母排
    c.pipe_h(3, 1, 14, "copper")
    c.pipe_h(9, 1, 14, "copper")
    # 母排与绝缘子处的压紧螺栓
    for x0 in (3, 10):
        c.px(x0, 4, "brassLo")
        c.px(x0 + 1, 4, "brassHi")
        c.px(x0, 10, "brassLo")
        c.px(x0 + 1, 10, "brassHi")


def _zone_refiner_back(c):
    c.chassis("zone_refiner_back")
    # 圆形冷却风扇（外圈钢环 + 内腔 + 轮毂 + 四片扇叶）
    cx, cy = 7.5, 6.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 4.9:
                if d > 3.9:
                    c.px(x, y, "frameHi" if (x - cx) + (y - cy) < 0 else "frameLo")
                else:
                    c.px(x, y, "dark")
    # 四片扇叶（2×3 斜向叶片，外端压住外圈）
    c.rect(5, 3, 6, 5, STEEL_M)
    c.rect(9, 3, 10, 5, STEEL_M)
    c.rect(5, 8, 6, 10, STEEL_M)
    c.rect(9, 8, 10, 10, STEEL_M)
    c.px(5, 3, STEEL_HI)
    c.px(9, 3, STEEL_HI)
    c.px(5, 8, STEEL_HI)
    c.px(9, 8, STEEL_HI)
    c.px(6, 5, STEEL_LO)
    c.px(10, 5, STEEL_LO)
    c.px(6, 10, STEEL_LO)
    c.px(10, 10, STEEL_LO)
    # 轮毂
    c.rect(7, 6, 8, 7, "brass")
    c.px(7, 6, "brassHi")
    c.px(8, 7, "brassLo")
    # 底部黄铜铭牌
    c.rect(3, 12, 12, 13, "brass")
    c.hline(3, 12, 12, "brassHi")
    c.hline(4, 11, 13, "brassLo")
    c.px(3, 13, "brassLo")
    c.px(12, 13, "brassLo")


def _zone_refiner_bottom(c):
    c.chassis("zone_refiner_bottom")
    # 耐火砖炉底（错缝砖墙）
    c.rect(2, 2, 13, 13, "#8a4a32")
    for (x, y) in ((4, 3), (8, 3), (3, 6), (6, 6), (10, 7),
                   (4, 9), (8, 10), (6, 13), (10, 12)):
        c.px(x, y, "#a85e42")
    mortar = "#2e1c16"
    for y in (5, 8, 11):
        c.hline(2, 13, y, mortar)
    for x in (6, 10):
        c.vline(x, 2, 4, mortar)
    for x in (4, 8, 12):
        c.vline(x, 6, 7, mortar)
    for x in (6, 10):
        c.vline(x, 9, 10, mortar)
    for x in (4, 8, 12):
        c.vline(x, 12, 13, mortar)
    # 四角陶瓷垫脚
    for (fx, fy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        c.rect(fx - 1, fy - 1, fx + 1, fy + 1, "#d8d4c8")
        c.frame(fx - 1, fy - 1, fx + 1, fy + 1, "#8f8a7c")
        c.px(fx, fy, "#efebe0")


# ══════════════════════════════════════════════════════════════════════════
# crystal_puller 直拉单晶炉：籽晶浸入熔硅后旋转提拉生长单晶硅棒
# ══════════════════════════════════════════════════════════════════════════

def _crystal_puller_front(c):
    c.chassis("crystal_puller_front")
    # 左：窄高竖直晶棒观察窗（银白晶棒自橙熔液长出 + 刻度）
    ix0, iy0, ix1, iy1 = c.win(1, 1, 7, 13)
    c.rect(ix0, iy0, ix1, iy1, "#0c1014")
    # 内景刻度（左列）
    c.px(3, 4, STEEL_M)
    c.px(3, 6, STEEL_M)
    c.px(3, 8, STEEL_M)
    # 晶棒：顶端缩颈（单列），下段双列银白
    c.px(4, 3, WHITE)
    rod = {4: "#c2ccd6", 5: "#d8e0e8", 6: "#b4c0cc",
           7: WHITE, 8: "#c8d2dc", 9: "#dce4ec"}
    for y, col in rod.items():
        c.px(4, y, col)
        c.px(5, y, "#8e9aa6")
    # 熔液液面（金高光）+ 熔池深处
    c.px(3, 10, ORANGE)
    c.px(4, 10, GOLD)
    c.px(5, 10, ORANGE)
    c.px(3, 11, ORANGE_D)
    c.px(4, 11, ORANGE)
    c.px(5, 11, ORANGE_D)
    # 右上：提拉速度表
    c.dial(11.5, 4, 3, 35, face="#10171d", needle=CYAN)
    # 左下：熔液液位管
    c.vlevel(8, 8, 10, 13, 0.55, ORANGE, hi=GOLD)
    # 右下：三色状态灯（绿 / 黄 / 红）
    c.rect(11, 8, 14, 13, "dark")
    c.rect(12, 8, 13, 8, GREEN)
    c.px(12, 8, WHITE)
    c.rect(12, 10, 13, 10, AMBER)
    c.px(12, 10, WHITE)
    c.rect(12, 12, 13, 12, RED)


def _crystal_puller_top(c):
    c.chassis("crystal_puller_top")
    # 绞盘鼓（横置卷筒 + 钢索绕纹）+ 左右黄铜法兰
    c.rect(2, 3, 13, 11, "dark")
    c.rect(4, 4, 11, 10, "frameLo")
    c.hline(4, 11, 4, "frameHi")
    c.hline(4, 11, 10, "frame")
    for x in (5, 7, 9):
        c.vline(x, 5, 9, "#2c3038")
    for x in (6, 8, 10):
        c.vline(x, 6, 8, "frame")
    # 左侧法兰
    c.vline(2, 3, 11, "brassHi")
    c.vline(3, 3, 11, "brass")
    c.px(3, 3, "brassHi")
    c.px(3, 11, "brassLo")
    c.px(3, 7, "brassLo")
    # 右侧法兰
    c.vline(12, 3, 11, "brass")
    c.vline(13, 3, 11, "brassLo")
    c.px(12, 3, "brassHi")
    c.px(12, 11, "brassLo")
    c.px(12, 7, "brassLo")
    # 下方：籽晶杆（黄铜卡头 + 竖直细杆伸向前缘）
    c.rect(6, 11, 9, 13, "dark")
    c.rect(6, 11, 9, 11, "brass")
    c.hline(6, 8, 11, "brassHi")
    c.px(9, 11, "brassLo")
    c.vline(7, 12, 13, STEEL_HI)
    c.vline(8, 12, 13, STEEL_M)
    c.px(7, 13, WHITE)


def _crystal_puller_side(c):
    c.chassis("crystal_puller_side")
    # 竖直钢索（上段露出滑轮，下段进导管）
    c.vline(7, 1, 8, STEEL_HI)
    c.vline(8, 1, 8, STEEL_LO)
    # 顶部滑轮（钢制轮缘 + 绳槽 + 黄铜轮毂）
    cx, cy = 7.5, 4.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 3.4:
                if d > 2.4:
                    c.px(x, y, "frameHi" if (x - cx) + (y - cy) < 0 else "frameLo")
                elif d > 1.1:
                    c.px(x, y, "dark")
                else:
                    c.px(x, y, "brass")
    c.px(7, 4, "brassHi")
    c.px(8, 5, "brassLo")
    # 竖直钢索导管（钢制，顶部黄铜卡箍 + 底部法兰）
    c.pipe_v(6, 9, 13, "steel")
    c.hline(5, 9, 9, "brassLo")
    c.px(5, 9, "brassHi")
    c.px(9, 9, "brass")
    c.rect(5, 13, 9, 13, "brassLo")
    c.px(5, 13, "brassHi")


def _crystal_puller_back(c):
    c.chassis("crystal_puller_back")
    # 上部：散热栅（黄铜边框 + 横向百叶）
    c.frame(1, 1, 14, 7, "brassLo")
    c.hline(1, 14, 1, "brassHi")
    c.vent(2, 2, 13, 6, horizontal=True, dark_c="dark", hi_c="frameLo")
    # 中部：黄黑警示条
    c.hazard(2, 8, 13, 9)
    # 左下：高温三角警告牌（琥珀三角 + 黑色感叹号）
    c.px(4, 10, AMBER)
    c.px(3, 11, AMBER)
    c.px(5, 11, AMBER)
    c.px(4, 11, "dark")
    c.px(3, 12, AMBER)
    c.px(5, 12, AMBER)
    c.px(4, 12, "dark")
    c.px(2, 13, AMBER)
    c.px(3, 13, AMBER)
    c.px(4, 13, "dark")
    c.px(5, 13, AMBER)
    c.px(6, 13, AMBER)
    # 右下：红色警示牌（白感叹号）
    c.rect(9, 10, 13, 13, RED)
    c.hline(9, 13, 10, "#e46a52")
    c.vline(13, 10, 13, RED_D)
    c.px(11, 11, WHITE)
    c.px(11, 12, WHITE)
    c.px(11, 13, WHITE)


def _crystal_puller_bottom(c):
    c.chassis("crystal_puller_bottom")
    # 陶瓷绝缘环底座：同心圆（陶瓷外环 -> 铜线圈环 -> 深槽 -> 中心轴孔）
    cx = cy = 7.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 6.3:
                ul = (x + y) < 15
                if d > 5.4:
                    c.px(x, y, "#8f8a7c")
                elif d > 4.0:
                    c.px(x, y, "#eeeae0" if ul else "#d8d4c8")
                elif d > 2.9:
                    c.px(x, y, COPPER_HI if ul else COPPER_LO)
                elif d > 1.6:
                    c.px(x, y, "dark")
                else:
                    c.px(x, y, "#0c1014")
    # 中心轴孔里的籽晶轴端
    c.px(7, 7, "brassHi")
    c.px(8, 8, "brassLo")
    # 四角安装螺栓
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.px(x, y, "brassLo")


DESIGNS = {
    "arc_furnace": {
        "desc": "电弧炉：石墨电极电弧熔化硅料/金属",
        "front": _arc_furnace_front,
        "side": _arc_furnace_side,
        "top": _arc_furnace_top,
        "back": _arc_furnace_back,
        "bottom": _arc_furnace_bottom,
    },
    "zone_refiner": {
        "desc": "区域熔炼炉：移动加热环反复扫过硅锭分凝提纯",
        "front": _zone_refiner_front,
        "side": _zone_refiner_side,
        "top": _zone_refiner_top,
        "back": _zone_refiner_back,
        "bottom": _zone_refiner_bottom,
    },
    "crystal_puller": {
        "desc": "直拉单晶炉：籽晶浸入熔硅后旋转提拉生长单晶硅棒",
        "front": _crystal_puller_front,
        "side": _crystal_puller_side,
        "top": _crystal_puller_top,
        "back": _crystal_puller_back,
        "bottom": _crystal_puller_bottom,
    },
}
