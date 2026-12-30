# -*- coding: utf-8 -*-
"""高温炉 / 旋涂涂胶站 / 显影站 —— 中控台 5 面逐像素贴图（16×16）。"""
import math
from console_term_lib import *

# ──────────────────────────────────────────────────────────────────────────
# 1. furnace_station  石英管高温扩散/氧化/退火炉
# ──────────────────────────────────────────────────────────────────────────

def _furnace_station_front(c):
    c.chassis("furnace_station_front")
    # 左：炉温大表（指针打到高温区）
    c.dial(4, 5, 3, 320, needle=ORANGE)
    # 左：升温条
    c.bar(1, 10, 7, 12, 0.85, ORANGE)
    # 右：竖直炉膛辉光观察窗（3 宽 × 8 高内景：石英管 + 料舟 + 炽热）
    ix0, iy0, ix1, iy1 = c.win(8, 1, 14, 12)
    q = "#7fc8e0"  # 石英管壁
    for y in range(iy0, iy1 + 1):
        c.px(ix0, y, q)
        c.px(ix1, y, q)
    # 炉膛炽热柱
    c.px(ix0 + 1, iy0, ORANGE_D)
    c.px(ix0 + 1, iy0 + 1, GOLD)
    c.px(ix0 + 1, iy0 + 2, ORANGE)
    c.px(ix0 + 1, iy0 + 3, ORANGE)
    c.px(ix0 + 1, iy0 + 4, GOLD)
    c.px(ix0 + 1, iy0 + 5, ORANGE)
    c.px(ix0 + 1, iy0 + 6, ORANGE)
    c.px(ix0 + 1, iy0 + 7, ORANGE_D)
    # 炽热晶圆（y=5）与石英料舟（y=7~8）
    c.px(ix0, iy0 + 2, GOLD)
    c.px(ix0 + 1, iy0 + 2, WHITE)
    c.px(ix1, iy0 + 2, GOLD)
    c.px(ix0, iy0 + 4, STEEL_HI)
    c.px(ix1, iy0 + 4, STEEL_HI)
    c.px(ix0, iy0 + 5, STEEL_M)
    c.px(ix0 + 1, iy0 + 5, GOLD)
    c.px(ix1, iy0 + 5, STEEL_M)

    # 底部：超温红灯 + 黄铜铭牌
    c.rect(1, 13, 2, 14, RED)
    c.px(1, 13, "#e88a70")
    c.px(2, 14, RED_D)
    c.rect(4, 13, 13, 14, "brass")
    c.hline(4, 13, 13, "brassHi")
    c.hline(4, 13, 14, "brassLo")
    c.px(6, 14, "brassLo")
    c.px(8, 14, "brassLo")
    c.px(10, 14, "brassLo")


def _furnace_station_side(c):
    c.chassis("furnace_station_side")
    # 散热片组（竖向翅片）
    c.frame(2, 3, 9, 12, "edge")
    c.hline(2, 9, 3, "frameHi")
    c.hline(2, 9, 12, "frameLo")
    for x in range(3, 9):
        col = STEEL_HI if (x % 2 == 1) else STEEL_LO
        c.vline(x, 4, 11, col)
    # 热电偶：黄铜帽 + 保护套管 + 赤红热端
    c.rect(11, 1, 13, 2, "brass")
    c.px(11, 1, "brassHi")
    c.px(13, 2, "brassLo")
    c.vline(11, 3, 10, STEEL_LO)
    c.vline(12, 3, 10, STEEL_HI)
    c.vline(13, 3, 10, STEEL_M)
    c.rect(11, 11, 13, 12, RED)
    c.px(12, 11, ORANGE)
    c.px(12, 12, RED_D)


def _furnace_station_top(c):
    c.chassis("furnace_station_top")
    # 排烟百叶（上下两条）
    c.vent(3, 2, 12, 3, horizontal=True)
    c.vent(3, 12, 12, 13, horizontal=True)
    # 排烟帽（黄铜圆帽 + 烟道口 + 余烬）
    c.rect(4, 4, 11, 11, "brass")
    c.hline(4, 11, 4, "brassHi")
    c.vline(4, 4, 11, "brassHi")
    c.hline(4, 11, 11, "brassLo")
    c.vline(11, 4, 11, "brassLo")
    c.px(5, 5, "brassLo")
    c.px(10, 5, "brassLo")
    c.px(5, 10, "brassLo")
    c.px(10, 10, "brassLo")
    c.rect(6, 6, 9, 9, "dark")
    c.px(7, 7, AMBER)
    c.px(8, 7, ORANGE)
    c.px(7, 8, ORANGE_D)
    c.px(8, 8, ORANGE_D)


def _furnace_station_back(c):
    c.chassis("furnace_station_back")
    # 通风栅（左侧）
    c.box(1, 2, 7, 9, "dark", "frameLo")
    c.vent(2, 3, 6, 8, horizontal=True, dark_c="dark", hi_c="seam")
    # 底部警示条
    c.hazard(2, 11, 6, 12)
    # 电源电缆口（右上）+ 粗铜缆向下
    c.box(9, 2, 14, 7, "frameLo", "edge")
    c.rect(10, 3, 13, 6, "brass")
    c.hline(10, 13, 3, "brassHi")
    c.hline(10, 13, 6, "brassLo")
    c.rect(11, 4, 12, 5, "dark")
    c.px(11, 4, COPPER_HI)
    c.px(12, 5, COPPER_LO)
    c.pipe_v(11, 6, 13, "copper")


def _furnace_station_bottom(c):
    c.chassis("furnace_station_bottom")
    # 陶瓷隔热板（浅色砖 + 砖缝 + 烘烤痕）
    c.box(4, 4, 11, 11, "#d4ccb8", "#8a8270")
    c.vline(7, 5, 10, "#b0a890")
    c.hline(5, 10, 7, "#b0a890")
    c.px(8, 8, ORANGE_D)
    c.px(9, 9, ORANGE_D)
    c.px(8, 9, "#b87840")
    c.px(5, 5, "#e8e0cc")
    # 四角支脚（橡胶/石墨垫）
    for (fx, fy) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")
        c.px(fx, fy, "frameLo")


# ──────────────────────────────────────────────────────────────────────────
# 2. spin_coater  旋涂涂胶站（光刻胶匀胶）
# ──────────────────────────────────────────────────────────────────────────

def _spin_coater_front(c):
    c.chassis("spin_coater_front")
    # 左：旋涂卡盘观察窗（放射状残影 + 胶滴）
    ix0, iy0, ix1, iy1 = c.win(1, 1, 9, 12)
    WAF, WD = "#a8b4c4", "#6e7a8a"
    LIQ, LIQ_HI, SPIN = "#c8b0e8", "#d4c8ec", "#b08ae8"
    # y0 (y=3): 旋转残影弧
    c.px(ix0 + 1, iy0, SPIN)
    c.px(ix0 + 2, iy0, VIOLET)
    c.px(ix0 + 3, iy0, SPIN)
    # y1 (y=4): 晶圆上缘
    c.px(ix0 + 1, iy0 + 1, WAF)
    c.px(ix0 + 2, iy0 + 1, "#c0ccd8")
    c.px(ix0 + 3, iy0 + 1, WAF)
    # y2 (y=5): 放射条 + 胶面
    c.px(ix0, iy0 + 2, VIOLET)
    c.px(ix0 + 1, iy0 + 2, WD)
    c.px(ix0 + 2, iy0 + 2, LIQ)
    c.px(ix0 + 3, iy0 + 2, WD)
    c.px(ix0 + 4, iy0 + 2, VIOLET)
    # y3 (y=6): 赤道放射 + 中央胶滴
    c.px(ix0, iy0 + 3, SPIN)
    c.px(ix0 + 1, iy0 + 3, VIOLET)
    c.px(ix0 + 2, iy0 + 3, LIQ_HI)
    c.px(ix0 + 3, iy0 + 3, VIOLET)
    c.px(ix0 + 4, iy0 + 3, SPIN)
    # y4 (y=7)
    c.px(ix0, iy0 + 4, VIOLET)
    c.px(ix0 + 1, iy0 + 4, WD)
    c.px(ix0 + 2, iy0 + 4, LIQ)
    c.px(ix0 + 3, iy0 + 4, WD)
    c.px(ix0 + 4, iy0 + 4, VIOLET)
    # y5 (y=8): 晶圆下缘
    c.px(ix0 + 1, iy0 + 5, WAF)
    c.px(ix0 + 2, iy0 + 5, "#c0ccd8")
    c.px(ix0 + 3, iy0 + 5, WAF)
    # y6 (y=9)
    c.px(ix0 + 1, iy0 + 6, SPIN)
    c.px(ix0 + 2, iy0 + 6, VIOLET)
    c.px(ix0 + 3, iy0 + 6, SPIN)
    # y7 (y=10): 下沿滴落胶痕
    c.px(ix0 + 2, iy0 + 7, "#6a4ab0")

    # 右：转速表
    c.dial(12, 3, 2, 130, needle=CYAN)
    # 右：膜厚条
    c.bar(10, 6, 14, 8, 0.7, VIOLET)
    # 右：光刻胶液位瓶（紫液）
    c.rect(10, 9, 13, 9, "brass")
    c.px(10, 9, "brassHi")
    c.px(13, 9, "brassLo")
    c.px(11, 9, "brassLo")
    c.vlevel(10, 10, 13, 13, 0.65, VIOLET, hi="#d4c8ec")


def _spin_coater_side(c):
    c.chassis("spin_coater_side")
    # 紫色光刻胶罐
    c.box(3, 2, 11, 12, "frameLo", "edge")
    c.rect(4, 3, 10, 11, "#160e26")
    c.rect(4, 6, 10, 11, VIOLET)
    c.hline(4, 10, 6, "#c8b0e8")
    c.px(5, 6, "#d4c8ec")
    c.px(8, 6, "#d4c8ec")
    c.hline(4, 10, 11, "#6a4ab0")
    c.px(6, 8, "#b08ae8")
    c.px(7, 9, "#8a6ac8")
    # 钢箍
    c.hline(3, 11, 4, STEEL_M)
    c.px(3, 4, STEEL_HI)
    # 顶部加注口 + 底部出料管
    c.rect(6, 1, 8, 1, "brass")
    c.px(6, 1, "brassHi")
    c.px(8, 1, "brassLo")
    c.pipe_v(6, 13, 14, "steel")


def _spin_coater_top(c):
    c.chassis("spin_coater_top")
    # 旋涂电机（俯视圆盘 + 散热槽 + 黄铜轴）
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 5, y - 9)
            if d <= 3.25:
                c.px(x, y, STEEL_HI if d > 2.3 else STEEL_M)
    for (sx, sy) in ((3, 9), (7, 9), (5, 7), (5, 11)):
        c.px(sx, sy, "dark")
    c.px(5, 8, "brass")
    c.px(5, 9, "brassHi")
    c.px(5, 10, "brassLo")
    # 滴胶臂（横向悬臂 + 枢轴旋钮 + 喷嘴 + 胶滴）
    c.hline(4, 13, 2, STEEL_HI)
    c.hline(4, 13, 3, STEEL_M)
    c.knob(12, 3, pointer=270)
    c.px(5, 4, "brassLo")
    c.px(5, 5, "brass")
    c.px(5, 6, "#c8b0e8")
    # 电机电缆
    c.pipe_h(11, 8, 13, "copper")


def _spin_coater_back(c):
    c.chassis("spin_coater_back")
    # 通风栅（左上）
    c.box(1, 2, 7, 8, "dark", "frameLo")
    c.vent(2, 3, 6, 7, horizontal=True, dark_c="dark", hi_c="seam")
    # 第二通风栅（左下）
    c.box(1, 10, 6, 13, "dark", "frameLo")
    c.vent(2, 11, 5, 12, horizontal=True, dark_c="dark", hi_c="seam")
    # 排液口：黄铜法兰 + 钢管 + 红色手柄 + 滴液
    c.rect(10, 2, 13, 3, "brass")
    c.hline(10, 13, 2, "brassHi")
    c.hline(10, 13, 3, "brassLo")
    c.pipe_v(10, 4, 13, "steel")
    c.hline(9, 13, 7, "brass")
    c.px(13, 6, RED)
    c.px(13, 7, RED)
    c.px(11, 14, VIOLET)
    c.px(10, 14, "#6a4ab0")
    c.px(12, 14, "#6a4ab0")


def _spin_coater_bottom(c):
    c.chassis("spin_coater_bottom")
    # 接液盘（边框 + 盘底 + 紫色残胶飞溅）
    c.box(2, 4, 13, 11, "frame", "edge")
    c.rect(3, 5, 12, 10, "dark")
    c.rect(4, 6, 11, 9, "#1c1430")
    c.px(6, 7, "#6a4ab0")
    c.px(9, 8, "#6a4ab0")
    c.px(7, 9, "#6a4ab0")
    c.px(10, 6, "#6a4ab0")
    c.px(5, 8, VIOLET)
    c.px(8, 7, VIOLET)
    # 四角橡胶吸盘脚
    for (fx, fy) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(fx, fy, fx + 2, fy + 2, "dark")
        c.px(fx + 1, fy + 1, "frameLo")
        c.px(fx, fy, "edge")


# ──────────────────────────────────────────────────────────────────────────
# 3. develop_station  显影站（显影液槽）
# ──────────────────────────────────────────────────────────────────────────

def _develop_station_front(c):
    c.chassis("develop_station_front")
    # 左：绿色显影液槽观察窗（晶圆 + 气泡）
    ix0, iy0, ix1, iy1 = c.win(1, 2, 7, 10)
    c.rect(ix0, iy0, ix1, iy1, "#1e7a3e")
    c.hline(ix0, ix1, iy0, "#2ea050")
    c.px(ix0, iy0, "#8ae8a8")
    c.px(ix1, iy0, "#8ae8a8")
    # 浸没晶圆（菱形盘面）
    c.px(ix0 + 1, iy0 + 1, "#a8b4c0")
    c.px(ix1, iy0 + 1, "#8ae8a8")
    c.px(ix0, iy0 + 2, "#a8b4c0")
    c.px(ix0 + 1, iy0 + 2, "#c8d2dc")
    c.px(ix0 + 2, iy0 + 2, "#a8b4c0")
    c.px(ix0 + 1, iy0 + 3, "#b8c4d0")
    c.px(ix0, iy0 + 3, "#8ae8a8")
    c.px(ix0, iy0 + 4, "#14522a")
    c.px(ix0 + 1, iy0 + 4, "#14522a")
    c.px(ix0 + 2, iy0 + 4, "#8ae8a8")
    # 左：时间条
    c.bar(1, 11, 8, 13, 0.6, GREEN)
    # 右：浓度 % 屏（CRT，显示 "6%"）
    c.crt(8, 1, 15, 7)
    c.readout(9, 2, "6", GREEN)
    c.readout(12, 2, "%", GREEN)
    # 右下：浓度柱 + 液位管
    c.bar(8, 8, 11, 11, 0.8, GREEN)
    c.vlevel(12, 8, 14, 13, 0.7, GREEN, hi="#8ae8a8")


def _develop_station_side(c):
    c.chassis("develop_station_side")
    # 绿色药液桶
    c.rect(3, 2, 11, 12, "#1e7a3e")
    c.frame(3, 2, 11, 12, "edge")
    c.vline(3, 3, 11, "#2ea050")
    c.px(4, 2, "#2ea050")
    c.vline(11, 3, 11, "#14522a")
    c.hline(3, 11, 12, "#14522a")
    # 钢箍
    c.hline(3, 11, 4, STEEL_M)
    c.hline(3, 11, 11, STEEL_M)
    # 白色标签（绿色顶带 + 刻字）
    c.rect(5, 5, 9, 8, "#d8dce0")
    c.hline(5, 9, 5, "#1e7a3e")
    c.px(6, 6, "#3a4046")
    c.px(7, 6, "#3a4046")
    c.px(8, 6, "#3a4046")
    c.px(6, 7, "#3a4046")
    c.px(8, 7, "#3a4046")
    c.hline(6, 8, 8, "#3a4046")
    # 顶部桶塞 + 侧下方出液阀管
    c.rect(6, 1, 8, 1, "brass")
    c.px(6, 1, "brassHi")
    c.px(8, 1, "brassLo")
    c.pipe_v(12, 9, 11, "steel")
    c.px(13, 12, GREEN)
    c.px(13, 13, "#14522a")


def _develop_station_top(c):
    c.chassis("develop_station_top")
    # 左槽（亮绿新液）
    c.box(1, 2, 7, 8, "frameLo", "edge")
    c.rect(2, 3, 6, 7, "#1e7a3e")
    c.px(3, 4, "#8ae8a8")
    c.px(5, 6, "#8ae8a8")
    c.px(2, 3, "#2ea050")
    c.px(6, 7, "#14522a")
    # 右槽（深绿旧液）
    c.box(8, 2, 14, 8, "frameLo", "edge")
    c.rect(9, 3, 13, 7, "#14522a")
    c.px(10, 4, "#2ea050")
    c.px(12, 6, "#8ae8a8")
    c.px(11, 5, "#8ae8a8")
    c.px(13, 3, "#2ea050")
    c.px(9, 7, "#1e7a3e")
    # 底部搅拌器（电机盒 + 轴 + 双叶桨）
    c.box(5, 9, 10, 10, "frameLo", "edge")
    c.px(7, 11, "brass")
    c.px(8, 11, "brassLo")
    c.hline(6, 9, 12, STEEL_HI)
    c.px(7, 12, "brassHi")
    c.px(8, 12, "brass")
    c.hline(6, 9, 13, STEEL_LO)


def _develop_station_back(c):
    c.chassis("develop_station_back")
    # 排液管（左侧钢管 + 法兰卡箍 + 底部滴液）
    c.pipe_v(2, 4, 13, "steel")
    c.hline(1, 5, 6, "frameHi")
    c.hline(1, 5, 7, "frameLo")
    c.px(3, 14, GREEN)
    c.px(2, 14, "#14522a")
    c.px(4, 14, "#14522a")
    # 红色手轮阀
    c.knob(5, 8, pointer=0, base=RED)
    # 排气栅（右上 + 右下）
    c.box(9, 2, 14, 7, "dark", "frameLo")
    c.vent(10, 3, 13, 6, horizontal=True, dark_c="dark", hi_c="seam")
    c.box(9, 9, 14, 12, "dark", "frameLo")
    c.vent(10, 10, 13, 11, horizontal=True, dark_c="dark", hi_c="seam")
    # 底部警示条
    c.hazard(9, 13, 14, 14)


def _develop_station_bottom(c):
    c.chassis("develop_station_bottom")
    # 格栅（暗底 + 钢条）
    c.rect(2, 2, 13, 12, "dark")
    c.frame(2, 2, 13, 12, "frameLo")
    for x in (3, 5, 7, 9, 11):
        c.vline(x, 3, 11, STEEL_M)
    c.hline(3, 12, 3, STEEL_M)
    c.hline(3, 12, 11, STEEL_M)
    # 中心排液口（集液盘 + 绿液残液 + 深孔）
    c.box(5, 6, 10, 10, "frame", "edge")
    c.rect(6, 7, 9, 9, "#0c1014")
    c.px(6, 7, "#1e7a3e")
    c.px(7, 7, "#2ea050")
    c.px(8, 7, "#1e7a3e")
    c.px(9, 7, "#14522a")
    c.px(6, 8, "#1e7a3e")
    c.px(9, 8, "#1e7a3e")
    c.px(6, 9, "#14522a")
    c.px(7, 9, "#1e7a3e")
    c.px(8, 9, "#14522a")
    c.px(9, 9, "#14522a")


DESIGNS = {
    "furnace_station": {
        "desc": "石英管高温扩散/氧化/退火炉",
        "front": _furnace_station_front,
        "side": _furnace_station_side,
        "top": _furnace_station_top,
        "back": _furnace_station_back,
        "bottom": _furnace_station_bottom,
    },
    "spin_coater": {
        "desc": "旋涂涂胶站（光刻胶匀胶）",
        "front": _spin_coater_front,
        "side": _spin_coater_side,
        "top": _spin_coater_top,
        "back": _spin_coater_back,
        "bottom": _spin_coater_bottom,
    },
    "develop_station": {
        "desc": "显影站（显影液槽）",
        "front": _develop_station_front,
        "side": _develop_station_side,
        "top": _develop_station_top,
        "back": _develop_station_back,
        "bottom": _develop_station_bottom,
    },
}
