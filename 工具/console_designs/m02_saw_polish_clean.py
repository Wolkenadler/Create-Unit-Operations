# -*- coding: utf-8 -*-
"""m02_saw_polish_clean.py —— 中控台终端贴图：wafer_saw / polisher / clean_station（3 台）。

每台 5 个面均由独立的逐像素绘制函数完成（16×16，x 0..15 左→右，y 0..15 上→下）：
  wafer_saw      圆锯片切片/划片机
  polisher       抛光机
  clean_station  清洗站
"""
import math

from console_term_lib import *


def _rubber_foot(c, x, y):
    """2×2 橡胶脚（左上角 x,y）。"""
    c.rect(x, y, x + 1, y + 1, "#26262a")
    c.px(x, y, "#44444a")


def _spring_foot(c, x, y):
    """3×3 减震弹簧脚：上压板 + 弹簧圈 + 下压板（左上角 x,y）。"""
    c.hline(x, x + 2, y, STEEL_M)
    c.px(x, y, STEEL_HI)
    c.px(x + 2, y, STEEL_HI)
    c.px(x, y + 1, "brass")
    c.px(x + 2, y + 1, "brass")
    c.px(x + 1, y + 1, "dark")
    c.hline(x, x + 2, y + 2, STEEL_LO)


# ══════════════════════════════════════════════════════════════════════════
# wafer_saw —— 圆锯片切片/划片机
# ══════════════════════════════════════════════════════════════════════════

def _wafer_saw_front(c):
    c.chassis("wafer_saw_front")
    # 圆锯护罩观察窗（黄铜压边）：内区 x3..7, y4..9
    c.win(1, 2, 9, 11)
    # 冷却液喷射线：自窗口上两角斜射向锯片
    c.px(3, 4, ARC); c.px(4, 4, CYAN)
    c.px(7, 4, ARC); c.px(6, 4, CYAN)
    # 圆锯片：顶齿 + 轮缘亮齿 + 锯身 + 黄铜轴心
    c.px(5, 4, STEEL_HI)
    c.px(4, 5, STEEL_HI); c.px(5, 5, STEEL_M); c.px(6, 5, STEEL_HI)
    c.px(3, 6, STEEL_HI); c.px(4, 6, STEEL_M); c.px(5, 6, "dark")
    c.px(6, 6, STEEL_M); c.px(7, 6, STEEL_HI)
    c.px(3, 7, STEEL_M); c.px(4, 7, STEEL_HI); c.px(5, 7, "brassHi")
    c.px(6, 7, STEEL_HI); c.px(7, 7, STEEL_M)
    c.px(3, 8, STEEL_HI); c.px(4, 8, STEEL_M); c.px(5, 8, "dark")
    c.px(6, 8, STEEL_M); c.px(7, 8, STEEL_HI)
    c.px(4, 9, STEEL_HI); c.px(5, 9, STEEL_M); c.px(6, 9, STEEL_HI)
    # 窗底两角积存的冷却液
    c.px(3, 9, CYAN_D); c.px(7, 9, CYAN_D)
    # 右：转速表 + 进给条 + 指示灯
    c.dial(12, 4, 2, 125, needle=AMBER)
    c.bar(10, 8, 14, 10, 0.66, CYAN)
    c.leds(11, 13, [GREEN, AMBER], block=1)
    # 窗下：识别色铭牌 + 进给微调旋钮
    c.tag(2, 12, 5, 13, CYAN, line="#9fe8f0")
    c.knob(7, 12, pointer=45)


def _wafer_saw_side(c):
    c.chassis("wafer_saw_side")
    # 6 片竖直散热鳍：暗凹槽底 + 6 片亮鳍
    c.box(1, 2, 14, 13, "dark", "frameLo")
    for fx in (2, 4, 6, 8, 10, 12):
        c.vline(fx, 3, 12, "bodyHi")
        c.px(fx, 12, "bodyLo")


def _wafer_saw_top(c):
    c.chassis("wafer_saw_top")
    # 顶部冷却液进口（黄铜口）
    c.rect(7, 2, 8, 3, "brass")
    c.px(7, 2, "brassHi")
    c.px(8, 3, "brassLo")
    # 圆锯护罩拱顶：阶梯收窄的黄铜弧壳
    for (y, xa, xb) in ((4, 5, 10), (5, 4, 11), (6, 3, 12), (7, 2, 13)):
        c.hline(xa, xb, y, "brass")
    c.hline(5, 10, 4, "brassHi")
    c.px(4, 5, "brassHi"); c.px(11, 5, "brassLo")
    c.px(3, 6, "brassHi"); c.px(12, 6, "brassLo")
    c.px(2, 7, "brassHi"); c.px(13, 7, "brassLo")
    # 护罩下方槽口：锯片顶齿 + 冷却液喷流 + 送进的晶圆
    c.rect(3, 8, 12, 11, "dark")
    c.px(7, 8, STEEL_HI); c.px(8, 8, STEEL_HI)
    c.px(5, 8, CYAN_D); c.px(10, 8, CYAN_D)
    c.px(6, 9, CYAN); c.px(7, 9, ARC); c.px(8, 9, ARC); c.px(9, 9, CYAN)
    c.hline(3, 12, 10, STEEL_M)
    c.px(3, 10, STEEL_HI); c.px(12, 10, STEEL_HI)
    c.px(5, 10, STEEL_HI); c.px(8, 10, STEEL_HI); c.px(11, 10, STEEL_HI)
    c.px(4, 11, STEEL_LO); c.px(11, 11, STEEL_LO)
    # 底部：两枚送料压辊 + 识别色铭牌
    c.knob(2, 12, pointer=90, base="brass")
    c.knob(11, 12, pointer=270, base="brass")
    c.tag(6, 12, 9, 13, CYAN, line="#9fe8f0")


def _wafer_saw_back(c):
    c.chassis("wafer_saw_back")
    # 冷却液箱：黄铜加注盖 + 箱体 + 液位观察
    c.rect(4, 1, 6, 1, "brass")
    c.px(4, 1, "brassHi")
    c.box(2, 2, 8, 10, "dark", "frameLo")
    c.rect(3, 6, 7, 9, CYAN_D)
    c.hline(3, 7, 6, CYAN)
    c.px(4, 8, CYAN); c.px(6, 9, ARC)
    # 冷却液管：右侧竖管 + 顶部横管接箱 + 阀门手轮
    c.pipe_v(11, 1, 14, "copper")
    c.pipe_h(3, 8, 13, "copper")
    c.knob(11, 6, pointer=90)
    # 箱底排放阀 + 液滴
    c.rect(4, 11, 6, 12, "brass")
    c.hline(4, 6, 11, "brassHi")
    c.hline(4, 6, 12, "brassLo")
    c.px(5, 13, CYAN); c.px(5, 14, CYAN_D)


def _wafer_saw_bottom(c):
    c.chassis("wafer_saw_bottom")
    # 接液盘：不锈钢浅盘 + 冷却液残液 + 排液塞
    c.box(3, 3, 12, 12, "#3e444a", "frame")
    c.hline(4, 11, 4, "#5a6068")
    c.rect(5, 8, 10, 10, CYAN_D)
    c.hline(5, 10, 8, CYAN)
    c.px(7, 9, ARC); c.px(9, 10, CYAN)
    c.rect(7, 5, 8, 6, "brass")
    c.px(7, 5, "brassHi"); c.px(8, 6, "brassLo")
    # 四角橡胶脚
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        _rubber_foot(c, x, y)


# ══════════════════════════════════════════════════════════════════════════
# polisher —— 抛光机
# ══════════════════════════════════════════════════════════════════════════

def _polisher_front(c):
    c.chassis("polisher_front")
    # 左：上下两只压力表（上表琥珀针、下表红针）
    c.dial(3, 4, 2, 55, needle=AMBER)
    c.dial(3, 9, 2, 210, needle=RED)
    # 右：抛光盘俯视观察窗（内区 x8..12, y3..9）
    c.win(6, 1, 14, 11)
    # 浆料环（琥珀色周缘）
    c.px(9, 4, AMBER_D); c.px(10, 4, AMBER); c.px(11, 4, AMBER_D)
    c.px(8, 5, AMBER); c.px(12, 5, AMBER_D)
    c.px(8, 6, AMBER_D); c.px(12, 6, AMBER)
    c.px(8, 7, AMBER); c.px(12, 7, AMBER_D)
    c.px(8, 8, AMBER_D); c.px(12, 8, AMBER)
    c.px(9, 9, AMBER); c.px(10, 9, AMBER_D); c.px(11, 9, AMBER)
    # 抛光盘面 + 旋转残影弧 + 黄铜轴心
    c.px(9, 5, STEEL_HI); c.px(10, 5, STEEL_M); c.px(11, 5, STEEL_HI)
    c.px(9, 6, STEEL_M); c.px(10, 6, STEEL_M); c.px(11, 6, STEEL_M)
    c.px(9, 7, STEEL_HI); c.px(10, 7, "brassHi"); c.px(11, 7, STEEL_M)
    c.px(9, 8, STEEL_M); c.px(10, 8, STEEL_HI); c.px(11, 8, STEEL_M)
    # 底部：压力旋钮 + 指示灯 + 识别色铭牌
    c.knob(2, 12, pointer=30)
    c.leds(6, 13, [GREEN, AMBER], block=1)
    c.tag(10, 12, 13, 13, AMBER, line="#9a6e1e")


def _polisher_top(c):
    c.chassis("polisher_top")
    # 左侧电机圆盖：黄铜外圈 + 钢盖面 + 轴心 + 四角螺孔
    cx, cy = 5, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 3.95:
                if d > 2.9:
                    s = (x - cx) + (y - cy)
                    c.px(x, y, "brassHi" if s <= -2 else ("brassLo" if s >= 2 else "brass"))
                else:
                    c.px(x, y, STEEL_M)
    c.px(cx, cy, "brassHi")
    c.px(cx - 1, cy, "brass"); c.px(cx + 1, cy, "brass")
    c.px(cx, cy - 1, "brass"); c.px(cx, cy + 1, "brass")
    for (vx, vy) in ((3, 6), (7, 6), (3, 10), (7, 10)):
        c.px(vx, vy, "dark")
    # 右侧浆料滴管：钢竖管 + 黄铜喷嘴 + 琥珀滴落 + 浆料洼
    c.pipe_v(11, 1, 6, "steel")
    c.rect(10, 7, 13, 8, "brass")
    c.hline(10, 13, 7, "brassHi")
    c.hline(10, 13, 8, "brassLo")
    c.px(12, 9, AMBER); c.px(12, 10, AMBER)
    c.rect(10, 11, 13, 12, AMBER_D)
    c.hline(11, 12, 11, AMBER)


def _polisher_side(c):
    c.chassis("polisher_side")
    # 浆料桶：钢桶身 + 受光/阴影 + 两道铜箍
    c.rect(3, 2, 11, 13, STEEL_M)
    c.hline(3, 11, 2, STEEL_HI)
    c.vline(3, 2, 13, STEEL_HI)
    c.vline(11, 2, 13, STEEL_LO)
    c.hline(3, 11, 13, STEEL_LO)
    c.hline(3, 11, 4, COPPER_HI); c.hline(3, 11, 5, COPPER)
    c.hline(3, 11, 10, COPPER_HI); c.hline(3, 11, 11, COPPER)
    # 琥珀浆料观察窗
    c.rect(5, 6, 9, 9, AMBER_D)
    c.hline(5, 9, 6, AMBER)
    c.px(6, 7, AMBER); c.px(8, 8, AMBER)
    # 桶嘴龙头 + 滴液
    c.rect(12, 7, 13, 8, "brass")
    c.px(12, 7, "brassHi")
    c.px(13, 9, AMBER); c.px(13, 10, AMBER_D)


def _polisher_back(c):
    c.chassis("polisher_back")
    # 上部散热栅（横百叶）
    c.box(2, 1, 13, 9, "dark", "frameLo")
    c.vent(3, 2, 12, 8, horizontal=True, dark_c="dark", hi_c="bodyHi")
    # 底部左侧电缆口：底座 + 黄铜格兰头 + 黑电缆伸出
    c.box(2, 10, 8, 14, "dark", "frameLo")
    c.rect(3, 11, 7, 12, "brass")
    c.hline(3, 7, 11, "brassHi")
    c.hline(3, 7, 12, "brassLo")
    c.rect(4, 13, 6, 14, "#1a1c20")
    c.px(4, 13, "#3a3e44")
    # 右下：识别色铭牌
    c.tag(10, 11, 13, 12, AMBER, line="#9a6e1e")


def _polisher_bottom(c):
    c.chassis("polisher_bottom")
    # 中央排液口：黄铜外环 + 暗环 + 黄铜堵头
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7, y - 7)
            if d <= 3.4:
                s = (x - 7) + (y - 7)
                if d > 2.3:
                    c.px(x, y, "brassHi" if s <= -1 else ("brassLo" if s >= 2 else "brass"))
                elif d > 1.4:
                    c.px(x, y, "#15181c")
                else:
                    c.px(x, y, "brass" if d > 0.5 else "brassHi")
    # 排液铜管向右引出 + 管口法兰
    c.pipe_h(9, 10, 13, "copper")
    c.vline(10, 8, 12, "brass")
    # 琥珀浆液残迹
    c.px(4, 8, AMBER_D); c.px(10, 5, AMBER_D); c.px(6, 11, AMBER_D)
    # 四角减震弹簧脚
    for (fx, fy) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        _spring_foot(c, fx, fy)


# ══════════════════════════════════════════════════════════════════════════
# clean_station —— 清洗站
# ══════════════════════════════════════════════════════════════════════════

def _clean_station_front(c):
    c.chassis("clean_station_front")
    # 大水槽观察窗（黄铜压边）：内区 x3..7, y4..10
    c.win(1, 2, 9, 12)
    c.px(3, 4, "#1e2a34")                                   # 玻璃反光
    c.px(3, 5, ARC); c.px(4, 5, CYAN); c.px(5, 5, ARC)
    c.px(6, 5, CYAN); c.px(7, 5, ARC)                       # 水面涟漪
    c.rect(3, 6, 7, 10, CYAN_D)                             # 水体
    # 浸没的晶圆：钢亮轮缘 + 紫/钢棋盘晶粒
    c.px(4, 7, STEEL_HI); c.px(5, 7, STEEL_HI); c.px(6, 7, STEEL_HI)
    c.px(3, 8, STEEL_HI); c.px(4, 8, PLASMA); c.px(5, 8, STEEL_HI)
    c.px(6, 8, PLASMA); c.px(7, 8, STEEL_HI)
    c.px(3, 9, STEEL_HI); c.px(4, 9, STEEL_HI); c.px(5, 9, PLASMA)
    c.px(6, 9, STEEL_HI); c.px(7, 9, STEEL_HI)
    c.px(4, 10, STEEL_HI); c.px(5, 10, STEEL_HI); c.px(6, 10, STEEL_HI)
    # 气泡
    c.px(6, 6, WHITE); c.px(3, 7, CYAN)
    c.px(3, 10, ARC); c.px(7, 10, CYAN)
    # 右：超声表 + 竖液位管
    c.dial(12, 4, 2, 100, needle=CYAN)
    c.vlevel(10, 7, 13, 14, 0.72, CYAN, hi=ARC)
    # 窗下：识别色铭牌
    c.tag(2, 13, 5, 14, CYAN, line="#9fe8f0")


def _clean_station_top(c):
    c.chassis("clean_station_top")
    # 顶部进水铜总管 + 底部出水铜总管
    c.pipe_h(3, 3, 12, "copper")
    c.pipe_h(11, 3, 12, "copper")
    # 两滤罐之间的钢连接管
    c.pipe_h(7, 6, 9, "steel")
    # 双滤罐：黄铜箍外圈 + 钢盖 + 中心螺栓 + 四角透水孔
    for cx in (4, 11):
        cy = 8
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                if d <= 2.45:
                    if d > 1.85:
                        s = (x - cx) + (y - cy)
                        c.px(x, y, "brassHi" if s <= -1 else ("brassLo" if s >= 2 else "brass"))
                    else:
                        c.px(x, y, STEEL_M)
        c.px(cx, cy, "brassHi")
        for (dx, dy) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            c.px(cx + dx, cy + dy, "dark")


def _clean_station_side(c):
    c.chassis("clean_station_side")
    # 横向蓝色水管 + 两端黄铜法兰
    c.pipe_h(5, 1, 14, "blue")
    c.vline(2, 4, 8, "brass")
    c.px(2, 4, "brassHi"); c.px(2, 8, "brassLo")
    c.vline(13, 4, 8, "brass")
    c.px(13, 4, "brassHi"); c.px(13, 8, "brassLo")
    # 黄铜水阀手轮：外圈 + 十字轮辐 + 轴心
    cx, cy = 7, 6
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 3.4:
                if d > 2.4:
                    s = (x - cx) + (y - cy)
                    c.px(x, y, "brassHi" if s <= -2 else ("brassLo" if s >= 2 else "brass"))
                elif x == cx or y == cy:
                    c.px(x, y, "brass")
    c.px(cx, cy, "brassHi")
    # 管下手轮下方 H2O 标识
    c.readout(2, 10, "H2O", CYAN)


def _clean_station_back(c):
    c.chassis("clean_station_back")
    # 进水管（蓝，左）与出水管（铜，右）+ 手轮阀
    c.pipe_v(2, 1, 11, "blue")
    c.pipe_v(11, 1, 11, "copper")
    c.knob(2, 5, pointer=90)
    c.knob(11, 5, pointer=0)
    # 中部超声/压力表
    c.dial(7, 4, 2, 135, needle=CYAN)
    # 表下排放阀 + 水滴
    c.rect(6, 8, 8, 9, "brass")
    c.hline(6, 8, 8, "brassHi")
    c.hline(6, 8, 9, "brassLo")
    c.px(7, 10, CYAN); c.px(7, 11, CYAN_D)
    # 底部连通总管（钢）
    c.pipe_h(12, 2, 13, "steel")


def _clean_station_bottom(c):
    c.chassis("clean_station_bottom")
    # 不锈钢漏水栅：钢框 + 横向栅条 + 栅缝里反出的水光
    c.box(2, 2, 13, 13, "dark", STEEL_M)
    for y in (4, 7, 10):
        c.hline(3, 12, y, STEEL_HI)
        c.hline(3, 12, y + 1, STEEL_LO)
    c.px(4, 3, CYAN); c.px(9, 3, CYAN_D)
    c.px(5, 6, CYAN); c.px(10, 6, ARC)
    c.px(4, 9, CYAN_D); c.px(8, 9, CYAN)
    c.px(6, 12, CYAN); c.px(11, 12, CYAN_D)
    c.px(2, 2, STEEL_HI); c.px(13, 2, STEEL_HI)
    c.px(2, 13, STEEL_HI); c.px(13, 13, STEEL_HI)


DESIGNS = {
    "wafer_saw": {
        "desc": "圆锯片切片/划片",
        "front": _wafer_saw_front,
        "side": _wafer_saw_side,
        "top": _wafer_saw_top,
        "back": _wafer_saw_back,
        "bottom": _wafer_saw_bottom,
    },
    "polisher": {
        "desc": "抛光机",
        "front": _polisher_front,
        "side": _polisher_side,
        "top": _polisher_top,
        "back": _polisher_back,
        "bottom": _polisher_bottom,
    },
    "clean_station": {
        "desc": "清洗站",
        "front": _clean_station_front,
        "side": _clean_station_side,
        "top": _clean_station_top,
        "back": _clean_station_back,
        "bottom": _clean_station_bottom,
    },
}
