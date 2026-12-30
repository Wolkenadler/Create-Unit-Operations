# -*- coding: utf-8 -*-
"""B 组 · 工艺后道 + 分选/磁压 10 台中控台逐像素贴图。

机器：inspect_station / mask_writer / sputter_station / pellicle_station /
die_attacher / wire_bonder / package_station / tester / sorting_table /
magnetic_press。每台五面（front/side/top/back/bottom）全部逐像素独立作画，
机壳/黄铜/屏幕用 palette token，玻璃内景/表盘/灯/矿石/线圈等用字面颜色。
"""
import math

from console_term_lib import *


# ── 本模块小工具 ────────────────────────────────────────────────────────────
def _pane(c, x0, y0, x1, y1, glass="#0c1014"):
    """1px 黄铜压边观察窗（内区比 win() 多一圈可用像素）；返回内区。"""
    c.frame(x0, y0, x1, y1, "brass")
    c.hline(x0, x1, y0, "brassHi")
    c.vline(x0, y0, y1, "brassHi")
    c.hline(x0, x1, y1, "brassLo")
    c.vline(x1, y0, y1, "brassLo")
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, glass)
    return (x0 + 1, y0 + 1, x1 - 1, y1 - 1)


def _pad(c, x, y, w, h, body="#262b30", hi="#4a545e", core="#39424c", dot=None):
    """方形橡胶垫脚。"""
    c.rect(x, y, x + w - 1, y + h - 1, "#12161a")
    c.rect(x + 1, y + 1, x + w - 2, y + h - 2, body)
    c.hline(x + 1, x + w - 2, y + 1, hi)
    c.vline(x + 1, y + 1, y + h - 2, hi)
    cx, cy = x + w // 2, y + h // 2
    if w >= 5 and h >= 5:
        c.rect(cx - 1, cy - 1, cx, cy, core)
    else:
        c.px(cx, cy, core)
    if dot:
        c.px(cx, cy, dot)


def _round_foot(c, cx, cy, r=1.6, rim="#3a424a", face="#1c2024",
                center=STEEL_HI):
    """圆形小脚/螺栓。"""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= r + 0.35:
                c.px(x, y, rim if d > r - 0.35 else face)
    c.px(cx, cy, center)


def _cable(c, pts, body="#181c20", hi="#3a424a", lo="#101316"):
    """2px 粗电缆：沿像素路径盖章。"""
    for (x, y) in pts:
        c.px(x, y, hi)
        c.px(x + 1, y, body)
        c.px(x, y + 1, body)
        c.px(x + 1, y + 1, lo)


def _fan(c, cx, cy, r, blades=5, bg="#151a1f", blade="#3f4852",
         hub="#8a929a"):
    """圆形风扇（环 + 弯叶片 + 轮毂）。"""
    span = 360.0 / blades
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= r + 0.15:
                if d > r - 0.55:
                    c.px(x, y, "frame" if (x - cx) + (y - cy) < -0.5
                         else "frameLo")
                elif d <= 0.85:
                    c.px(x, y, hub if (x - cx) + (y - cy) <= 0.5
                         else "#5a626c")
                elif d <= 1.25:
                    c.px(x, y, "#2a3036")
                else:
                    ang = math.degrees(math.atan2(y - cy, x - cx)) + d * 26.0
                    c.px(x, y, blade if (ang % span) < (span * 0.58) else bg)
    c.px(cx, cy, "#1a1e22")


def _target(c, tx, ty, cols, r=2.2):
    """溅射靶盘（3 色：亮面/主色/暗边）。"""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - tx, y - ty)
            if d <= r:
                if d > r - 0.55:
                    c.px(x, y, cols[2])
                else:
                    c.px(x, y, cols[0] if (x - tx) + (y - ty) <= 0 else cols[1])
    c.px(tx, ty, "#101418")


# ═══════════════════════════════════════════════════════════════════════════
# 1. inspect_station 检测站
# ═══════════════════════════════════════════════════════════════════════════
def _inspect_front(c):
    c.chassis("inspect_station_front")
    # 显微镜视野窗 (2,2)-(10,7)：内区 3..9 × 3..6
    c.frame(2, 2, 10, 7, "brass")
    c.hline(2, 10, 2, "brassHi")
    c.vline(2, 2, 7, "brassHi")
    c.hline(2, 10, 7, "brassLo")
    c.vline(10, 2, 7, "brassLo")
    c.rect(3, 3, 9, 6, "#0a1218")
    # 晶圆管芯网格
    for gx in (5, 8):
        c.vline(gx, 3, 6, "#1b3a44")
    c.hline(3, 9, 5, "#1b3a44")
    # 十字准星
    c.hline(3, 9, 4, GREEN)
    c.vline(6, 3, 6, GREEN)
    c.px(6, 4, WHITE)
    # 缺陷点
    c.px(8, 5, RED)
    c.px(8, 4, RED_D)
    # 绿色扫描线
    c.hline(3, 9, 6, "#7de890")
    c.px(3, 6, GREEN_D)
    c.px(9, 6, GREEN_D)
    # 视野角标
    c.px(3, 3, AMBER)
    c.px(9, 3, AMBER)
    # pass / fail 指示灯
    c.rect(11, 2, 13, 3, "dark")
    c.rect(11, 2, 12, 3, GREEN)
    c.px(11, 2, WHITE)
    c.rect(11, 5, 13, 6, "dark")
    c.rect(11, 5, 12, 6, RED)
    c.px(11, 5, "#e88a70")
    # 良品率 % 屏
    c.crt(2, 8, 14, 14)
    c.readout(3, 9, "98%", GREEN)


def _inspect_side(c):
    c.chassis("inspect_station_side")
    # 相机电缆航插（圆形插座）
    cx, cy = 5, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 3.7:
                if d > 2.9:
                    c.px(x, y, "brassHi" if dx + dy < -1.0 else
                         ("brassLo" if dx + dy > 1.0 else "brass"))
                elif d > 2.2:
                    c.px(x, y, "dark")
                else:
                    c.px(x, y, "#2a3036")
    # 插针
    for (px_, py_) in ((4, 7), (6, 7), (5, 9)):
        c.px(px_, py_, GOLD)
    c.px(5, 8, STEEL_HI)
    # 防折护套 + 粗电缆弯向右下
    c.rect(8, 6, 9, 8, "brass")
    c.px(8, 6, "brassHi")
    c.px(9, 8, "brassLo")
    _cable(c, [(10, 6), (11, 6), (11, 7), (12, 7), (12, 8), (12, 9),
               (13, 9), (13, 10), (13, 11)])
    # 相机在线灯
    c.rect(10, 2, 12, 4, "dark")
    c.rect(11, 3, 12, 4, GREEN)
    c.px(11, 3, WHITE)


def _inspect_top(c):
    c.chassis("inspect_station_top")
    # 显微镜筒（俯视）
    cx, cy = 7, 6
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 4.3:
                if d > 3.3:
                    c.px(x, y, "brassHi" if dx + dy < -1.2 else
                         ("brassLo" if dx + dy > 1.2 else "brass"))
                elif d > 2.4:
                    c.px(x, y, "#2a3036")
                else:
                    c.px(x, y, "#1e3a44" if d <= 1.2 else "#10161c")
    # 物镜反光
    c.px(6, 4, CYAN)
    c.px(7, 4, "#a0dce8")
    c.px(6, 5, "#2a7a88")
    c.px(7, 5, CYAN_D)
    c.px(7, 6, ARC)
    # 镜筒连接臂
    c.rect(11, 4, 12, 6, "brass")
    c.px(11, 4, "brassHi")
    c.px(12, 6, "brassLo")
    # 目镜
    ex, ey = 12, 9
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - ex, y - ey)
            dx, dy = x - ex, y - ey
            if d <= 2.3:
                if d > 1.6:
                    c.px(x, y, "brassHi" if dx + dy < -0.6 else
                         ("brassLo" if dx + dy > 0.6 else "brass"))
                else:
                    c.px(x, y, "#16222a")
    c.px(11, 8, CYAN)
    c.px(12, 8, ARC)
    c.px(11, 9, CYAN_D)
    # 调焦手轮
    cxd, cyd = 3, 12
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cxd, y - cyd)
            if d <= 1.75:
                c.px(x, y, "brassHi" if (x - cxd) + (y - cyd) < 0 else "brass")
    c.rect(2, 12, 4, 12, "brassLo")
    c.px(3, 12, "dark")
    # 载物台滑轨
    c.rect(6, 11, 8, 13, "frameLo")
    c.hline(6, 8, 11, "frameHi")


def _inspect_back(c):
    c.chassis("inspect_station_back")
    # 通风栅
    c.plate(2, 2, 13, 7, "dark", "frameLo")
    c.vent(3, 3, 12, 6, horizontal=True)
    # 序列号铭牌
    c.rect(3, 8, 12, 13, "brass")
    c.hline(3, 12, 8, "brassHi")
    c.hline(3, 12, 13, "brassLo")
    c.readout(4, 9, "SN", "#5a3e1a")
    c.px(3, 8, "brassLo")
    c.px(12, 8, "brassLo")


def _inspect_bottom(c):
    c.chassis("inspect_station_bottom")
    # 调焦齿条
    c.rect(2, 7, 13, 8, "brass")
    c.hline(2, 13, 7, "brassHi")
    c.hline(2, 13, 8, "brassLo")
    for x in range(2, 14, 2):
        c.px(x, 8, "dark")
    # 小齿轮
    gx, gy = 6, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - gx, y - gy)
            dx, dy = x - gx, y - gy
            if d <= 2.5:
                if d > 1.7:
                    c.px(x, y, "brassHi" if dx + dy < 0 else "brassLo")
                else:
                    c.px(x, y, "#2a3036")
    c.px(6, 8, STEEL_HI)
    # 四只减震泡沫脚
    for (fx, fy) in ((2, 2), (10, 2), (2, 10), (10, 10)):
        _pad(c, fx, fy, 4, 4, body="#2a3036", hi="#59636e",
             core="#3f8a58", dot=GREEN)


# ═══════════════════════════════════════════════════════════════════════════
# 2. mask_writer 电子束直写站
# ═══════════════════════════════════════════════════════════════════════════
def _mask_front(c):
    c.chassis("mask_writer_front")
    # 电子束柱窗 (2,2)-(8,10)：内区 x3..7, y3..9
    _pane(c, 2, 2, 8, 10, "#080d12")
    # 电子枪
    c.hline(4, 6, 3, STEEL_M)
    c.px(4, 3, STEEL_HI)
    c.px(5, 3, STEEL_HI)
    c.px(4, 4, STEEL_LO)
    c.px(5, 4, STEEL_M)
    c.px(6, 4, STEEL_LO)
    c.px(5, 5, ARC)
    # 竖直青白束流
    c.px(5, 6, WHITE)
    c.px(4, 6, CYAN_D)
    c.px(6, 6, CYAN_D)
    c.px(5, 7, WHITE)
    c.px(4, 7, "#12404a")
    c.px(6, 7, "#12404a")
    c.px(5, 8, ARC)
    c.px(4, 8, CYAN_D)
    c.px(6, 8, CYAN_D)
    # 掩模网格
    c.px(3, 9, "#3f6672")
    c.px(4, 9, "#243844")
    c.px(5, 9, WHITE)
    c.px(6, 9, ARC)
    c.px(7, 9, "#3f6672")
    # 束流表
    c.dial(11, 4, 2, 55, face="#10171d", rim="brass", needle=AMBER)
    # 高压警示三角
    c.px(11, 8, AMBER)
    c.px(10, 9, AMBER)
    c.px(11, 9, "#1c1c14")
    c.px(12, 9, AMBER)
    c.px(9, 10, AMBER)
    c.px(10, 10, AMBER)
    c.px(11, 10, "#1c1c14")
    c.px(12, 10, AMBER)
    c.px(13, 10, AMBER)
    # 状态灯
    c.leds(3, 12, [GREEN, CYAN, RED], block=1)
    # 高压警示条
    c.hazard(9, 12, 13, 13)


def _mask_top(c):
    c.chassis("mask_writer_top")
    # 高压穹顶 + 枪柱（俯视）
    cx, cy = 8, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 5.3:
                if d > 4.3:
                    c.px(x, y, "brassHi" if dx + dy < -1.5 else
                         ("brassLo" if dx + dy > 1.5 else "brass"))
                elif d > 3.6:
                    c.px(x, y, "#1e242a")
                elif d > 2.6:
                    c.px(x, y, "#7a838c" if dx + dy < -1 else
                         ("#444b54" if dx + dy > 1 else "#59616a"))
                elif d > 1.4:
                    c.px(x, y, "#3a424a")
                else:
                    c.px(x, y, "#c0c6cc" if dx + dy <= 0 else "#8a929a")
    # 穹顶高光
    c.px(6, 5, "#b0b8c0")
    c.px(7, 5, "#b0b8c0")
    c.px(5, 6, "#b0b8c0")
    # 法兰 8 颗螺栓
    for k in range(8):
        ang = math.radians(k * 45 + 22.5)
        bx = round(cx + math.cos(ang) * 4.85)
        by = round(cy + math.sin(ang) * 4.85)
        c.px(bx, by, STEEL_HI)
    # 枪柱中心
    c.px(8, 7, "#3a424a")
    c.px(8, 8, "#1c2228")
    c.px(8, 8, ARC)


def _mask_side(c):
    c.chassis("mask_writer_side")
    # 高压电缆格兰头
    cx, cy = 5, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 3.5:
                if d > 2.7:
                    c.px(x, y, "brassHi" if dx + dy < -0.8 else
                         ("brassLo" if dx + dy > 0.8 else "brass"))
                elif d > 1.9:
                    c.px(x, y, "#3a424a")
                else:
                    c.px(x, y, "#181c20")
    # 六角锁母
    for (px_, py_) in ((2, 8), (8, 8), (5, 5), (5, 11)):
        c.px(px_, py_, STEEL_HI)
    c.px(5, 8, "#0c0f12")
    # 粗高压电缆
    _cable(c, [(8, 7), (9, 7), (10, 7), (10, 8), (11, 8), (11, 9),
               (12, 9), (12, 10), (13, 10), (13, 11)])
    # 电缆警示环
    c.px(11, 8, AMBER)
    c.px(12, 10, AMBER)
    # 高压警示条 + 指示灯
    c.hazard(10, 2, 13, 3)
    c.rect(11, 4, 12, 5, "dark")
    c.px(11, 4, GREEN)


def _mask_back(c):
    c.chassis("mask_writer_back")
    # 通风栅
    c.plate(2, 2, 13, 6, "dark", "frameLo")
    c.vent(3, 3, 12, 5, horizontal=True)
    # 高压联锁开关面板
    c.plate(2, 8, 13, 13, "frameLo", "edge")
    c.hline(3, 12, 9, "frame")
    # 旋柄开关
    sx, sy = 5, 10.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - sx, y - sy)
            dx, dy = x - sx, y - sy
            if d <= 2.2:
                if d > 1.5:
                    c.px(x, y, "brassHi" if dx + dy < -0.5 else
                         ("brassLo" if dx + dy > 0.5 else "brass"))
                else:
                    c.px(x, y, "dark")
    c.line(5, 10, 7, 9, STEEL_HI)
    c.px(7, 9, AMBER)
    c.px(8, 9, AMBER)
    c.px(8, 10, AMBER)
    # 红色联锁锁死按钮
    c.rect(10, 10, 12, 12, RED)
    c.px(10, 10, "#e88a70")
    c.px(12, 12, RED_D)
    c.px(11, 11, "#e88a70")


def _mask_bottom(c):
    c.chassis("mask_writer_bottom")
    # 陶瓷绝缘底座（伞裙肋）
    c.rect(2, 2, 13, 10, "#565c62")
    c.rect(3, 3, 12, 9, "#c0c5ca")
    for y in (4, 6, 8):
        c.hline(3, 12, y, "#7e858c")
    for y in (3, 5, 7):
        c.hline(3, 12, y, "#d6dade")
    c.px(3, 3, STEEL_M)
    c.px(12, 3, STEEL_M)
    c.px(3, 9, STEEL_M)
    c.px(12, 9, STEEL_M)
    # 底部高压警示条
    c.hazard(2, 11, 13, 12)


# ═══════════════════════════════════════════════════════════════════════════
# 3. sputter_station 溅射镀膜站
# ═══════════════════════════════════════════════════════════════════════════
def _sputter_front(c):
    c.chassis("sputter_station_front")
    # 圆形靶材观察窗：圆心 (5,6)
    cx, cy = 5, 6
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 4.35:
                if d > 3.6:
                    c.px(x, y, "brassHi" if dx + dy < -1.2 else
                         ("brassLo" if dx + dy > 1.2 else "brass"))
                elif d > 2.9:
                    # 紫 / 青辉光环（内圈紫、外缘青）
                    c.px(x, y, CYAN_D if d > 3.25 else PLASMA)
                elif d > 2.25:
                    c.px(x, y, "#101820")
                elif d > 2.05:
                    c.px(x, y, STEEL_LO)
                elif d > 1.0:
                    c.px(x, y, STEEL_M)
                elif d > 0.65:
                    c.px(x, y, "#6a727a")
                else:
                    c.px(x, y, STEEL_HI)
    c.px(4, 5, "#b8c0c8")
    # 氩离子辉点
    for (px_, py_) in ((6, 3), (4, 3), (8, 5), (8, 7), (2, 5), (2, 7),
                       (4, 9), (6, 9)):
        c.px(px_, py_, ARC)
    # 两只小真空表
    c.dial(12, 4, 2, 40, face="#10171d", rim="brass", needle=AMBER)
    c.dial(12, 9, 2, 300, face="#10171d", rim="brass", needle=CYAN)
    # 氩气条
    c.bar(2, 11, 8, 13, 0.7, CYAN)
    # 氩气色标条
    c.rect(9, 12, 13, 13, CYAN_D)
    c.hline(9, 13, 12, "#8fdce8")


def _sputter_top(c):
    c.chassis("sputter_station_top")
    # 三靶转塔底盘
    cx, cy = 8, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 6.0:
                if d > 5.15:
                    c.px(x, y, "brassHi" if dx + dy < -1.6 else
                         ("brassLo" if dx + dy > 1.6 else "brass"))
                else:
                    c.px(x, y, "#343b42" if d > 2.0 else "#2c3238")
    # 三个靶盘
    _target(c, 8, 4, (COPPER_HI, COPPER, COPPER_LO))          # 铜靶
    _target(c, 5, 10, ("#b0b8c0", STEEL_M, STEEL_LO))          # 钢/钛靶
    _target(c, 11, 10, (PLASMA, VIOLET, "#5a4a8a"))            # 介质靶
    # 中心轮毂
    c.rect(7, 7, 8, 8, "brass")
    c.px(7, 7, "brassHi")
    c.px(8, 8, "dark")
    # 转塔分度标记
    for (mx, my) in ((12, 5), (3, 5), (8, 13)):
        c.px(mx, my, AMBER)


def _sputter_side(c):
    c.chassis("sputter_station_side")
    # 氩气瓶（左）
    c.px(4, 2, "brassHi")
    c.px(4, 3, "brass")
    c.rect(3, 3, 5, 3, "#5f8ec0")
    c.rect(2, 4, 6, 11, "#4a7aa8")
    c.vline(2, 4, 11, "#5f8ec0")
    c.vline(3, 4, 11, "#7aa8d4")
    c.vline(6, 4, 11, "#2f5278")
    # 瓶身标签带
    c.rect(2, 7, 6, 9, "#c0ccd4")
    c.hline(2, 6, 8, CYAN_D)
    c.px(3, 7, "#6a7a86")
    # 瓶底
    c.rect(2, 12, 6, 12, "#2a3036")
    # 真空泵：进气立管
    c.pipe_v(10, 3, 6, "steel")
    # 真空泵机身
    c.rect(8, 7, 13, 13, "#3a4148")
    c.frame(8, 7, 13, 13, "#161a1e")
    c.hline(9, 12, 8, "#5f6973")
    # 泵盖
    pcx, pcy = 11, 10
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - pcx, y - pcy)
            dx, dy = x - pcx, y - pcy
            if d <= 2.05:
                if d > 1.5:
                    c.px(x, y, "#8a929a")
                else:
                    c.px(x, y, "#161a1e")
    c.px(10, 10, "#5a626c")
    c.px(12, 10, "#5a626c")
    c.px(11, 9, "#5a626c")
    c.px(11, 11, "#5a626c")
    c.px(11, 10, STEEL_HI)
    # 泵开关灯
    c.px(9, 12, GREEN)


def _sputter_back(c):
    c.chassis("sputter_station_back")
    # 水平真空管道
    c.pipe_h(3, 2, 13, "steel")
    # 法兰
    for fx in (4, 11):
        c.rect(fx, 2, fx + 1, 6, STEEL_M)
        c.hline(fx, fx + 1, 2, STEEL_HI)
        c.hline(fx, fx + 1, 6, STEEL_LO)
        c.px(fx, 4, "dark")
        c.px(fx + 1, 4, "dark")
    # 通风栅（左下）
    c.plate(2, 8, 8, 13, "dark", "frameLo")
    c.vent(3, 9, 7, 12, horizontal=True)
    # 手轮阀（右下）
    vx, vy = 11, 10
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - vx, y - vy)
            dx, dy = x - vx, y - vy
            if d <= 2.55:
                if d > 1.75:
                    c.px(x, y, "brassHi" if dx + dy < -0.6 else
                         ("brassLo" if dx + dy > 0.6 else "brass"))
                else:
                    c.px(x, y, "#1c2228")
    c.hline(9, 13, 10, RED)
    c.vline(11, 8, 12, RED)
    c.px(11, 10, "brassHi")


def _sputter_bottom(c):
    c.chassis("sputter_station_bottom")
    # 泵体底板
    c.plate(3, 4, 12, 11, "#3a4148", "#14181c")
    c.hline(4, 11, 5, "#5a626c")
    c.vline(4, 5, 10, "#5a626c")
    # 地脚螺栓
    for (bx, by) in ((5, 6), (10, 6), (5, 9), (10, 9)):
        c.rect(bx - 1, by - 1, bx + 1, by + 1, "#20262c")
        c.px(bx, by, STEEL_HI)
        c.px(bx - 1, by - 1, "#6a727a")
    # 中心放油塞
    dpx, dpy = 8, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - dpx, y - dpy)
            dx, dy = x - dpx, y - dpy
            if d <= 2.05:
                if d > 1.4:
                    c.px(x, y, "brassHi" if dx + dy < -0.5 else "brassLo")
                else:
                    c.px(x, y, "#20262c")
    c.px(8, 8, STEEL_HI)
    # 四角减震垫
    for (fx, fy) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        _pad(c, fx, fy, 3, 3, body="#2a3036", hi="#4a545e", core="#3f8a58")


# ═══════════════════════════════════════════════════════════════════════════
# 4. pellicle_station 贴膜站
# ═══════════════════════════════════════════════════════════════════════════
def _pellicle_front(c):
    c.chassis("pellicle_station_front")
    # 双滚轮贴膜窗 (2,2)-(13,8)：内区 x3..12, y3..7
    _pane(c, 2, 2, 13, 8, "#0a1016")
    # 上滚轮
    for x in range(3, 13):
        body = 4 <= x <= 11
        c.px(x, 3, STEEL_HI if body else "brassHi")
        c.px(x, 4, STEEL_M if body else "brass")
    # 透明膜带 + 青色反光
    for x in range(3, 13):
        c.px(x, 5, "#a8e4ec")
    c.px(3, 5, CYAN_D)
    c.px(12, 5, CYAN_D)
    c.px(4, 5, "#d0e4e8")
    c.px(5, 5, WHITE)
    c.px(8, 5, WHITE)
    c.px(9, 5, "#d0e4e8")
    # 下滚轮
    for x in range(3, 13):
        body = 4 <= x <= 11
        c.px(x, 6, "#b0b8c0" if body else "brassHi")
        c.px(x, 7, "#6a7078" if body else "brassLo")
    # 张力表
    c.dial(4, 11, 2, 35, face="#10171d", rim="brass", needle=AMBER)
    # 膜带条
    c.bar(8, 10, 13, 12, 0.7, CYAN)
    # 膜带色标条
    c.rect(8, 13, 13, 13, CYAN_D)


def _pellicle_top(c):
    c.chassis("pellicle_station_top")
    # 双膜卷（左：新膜卷；右：卷取卷）
    for (cx, cy, film, ring) in ((4, 7, "#a8e4ec", "#4fa8b8"),
                                 (11, 7, "#8fd4de", "#3f8f9e")):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                dx, dy = x - cx, y - cy
                if d <= 3.55:
                    if d > 3.0:
                        c.px(x, y, "brassHi" if dx + dy < -0.8 else
                             ("brassLo" if dx + dy > 0.8 else "brass"))
                    elif d > 1.25:
                        c.px(x, y, ring if 2.1 < d <= 2.5 else film)
                    else:
                        c.px(x, y, "#20262c" if d > 0.55 else "#3a424a")
        # 卷芯高光
        c.px(cx - 2, cy - 2, "#d0e8ec")
    # 两卷之间的膜带
    c.hline(7, 8, 9, "#bfe8ee")
    c.rect(7, 10, 8, 11, "#a8e4ec")
    c.px(7, 11, CYAN_D)
    c.px(8, 11, "#6cc0cf")


def _pellicle_side(c):
    c.chassis("pellicle_station_side")
    # 大膜卷
    cx, cy = 6, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 4.7:
                if d > 4.0:
                    c.px(x, y, "brassHi" if dx + dy < -1.2 else
                         ("brassLo" if dx + dy > 1.2 else "brass"))
                elif d > 1.9:
                    c.px(x, y, "#4fa8b8" if 3.0 < d <= 3.3 else "#a8e4ec")
                elif d > 1.1:
                    c.px(x, y, "brass" if dx + dy > 0 else "brassHi")
                else:
                    c.px(x, y, "#181c20")
    # 膜卷高光
    c.px(3, 5, "#d0e8ec")
    c.px(4, 4, "#d0e8ec")
    c.px(3, 6, "#6cc0cf")
    # 导向臂
    c.rect(10, 4, 13, 5, "brass")
    c.hline(10, 13, 4, "brassHi")
    c.hline(10, 13, 5, "brassLo")
    # 导向辊
    gx, gy = 12, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - gx, y - gy)
            dx, dy = x - gx, y - gy
            if d <= 2.15:
                if d > 1.5:
                    c.px(x, y, "brassHi" if dx + dy < -0.5 else "brassLo")
                else:
                    c.px(x, y, "#3a424a")
    c.px(12, 8, STEEL_HI)
    # 垂下的膜带
    for y in range(11, 14):
        c.px(11, y, "#a8e4ec")
        c.px(12, y, "#8fd4de")
        c.px(13, y, "#4fa8b8")


def _pellicle_back(c):
    c.chassis("pellicle_station_back")
    # 通风栅
    c.plate(2, 2, 13, 6, "dark", "frameLo")
    c.vent(3, 3, 12, 5, horizontal=True)
    # 接膜舱口
    c.frame(3, 8, 12, 13, "frameLo")
    c.rect(4, 9, 11, 12, "bodyLo")
    # 舱口内透出的膜带
    c.rect(5, 9, 10, 10, "#0c1014")
    c.hline(5, 10, 9, "#a8e4ec")
    c.px(6, 10, "#6cc0cf")
    c.px(9, 10, "#6cc0cf")
    # 把手
    c.rect(6, 11, 9, 12, "brass")
    c.hline(6, 9, 11, "brassHi")
    c.hline(6, 9, 12, "brassLo")
    # 铰链
    c.rect(2, 9, 3, 10, "brass")
    c.px(2, 9, "brassHi")
    c.px(3, 10, "brassLo")
    c.rect(2, 11, 3, 12, "brass")
    c.px(2, 11, "brassHi")
    c.px(3, 12, "brassLo")


def _pellicle_bottom(c):
    c.chassis("pellicle_station_bottom")
    # 接地铜排
    c.hline(2, 13, 7, COPPER_HI)
    c.hline(2, 13, 8, COPPER_LO)
    c.px(8, 7, STEEL_HI)
    # 四只防静电脚（绿点接地）
    for (fx, fy) in ((2, 2), (10, 2), (2, 10), (10, 10)):
        _pad(c, fx, fy, 4, 4, body="#2a3036", hi="#59636e",
             core="#3f8a58", dot=GREEN)


# ═══════════════════════════════════════════════════════════════════════════
# 5. die_attacher 贴片机
# ═══════════════════════════════════════════════════════════════════════════
def _die_front(c):
    c.chassis("die_attacher_front")
    # 取放臂窗 (2,2)-(8,10)：内区 x3..7, y3..9
    _pane(c, 2, 2, 8, 10, "#0a1016")
    # 龙门滑座
    c.rect(4, 3, 7, 3, STEEL_M)
    c.px(4, 3, STEEL_HI)
    c.px(7, 3, STEEL_LO)
    # 取放臂
    c.px(5, 4, STEEL_M)
    c.px(6, 4, STEEL_HI)
    # 吸嘴夹头
    c.rect(5, 5, 7, 5, "brass")
    c.px(5, 5, "brassHi")
    c.px(7, 5, "brassLo")
    # 真空吸嘴
    c.px(6, 6, "brassLo")
    c.px(6, 6, ARC)
    # 晶粒（带金焊盘）
    c.px(5, 7, GOLD)
    c.px(6, 7, "#8a98a4")
    c.px(7, 7, GOLD)
    c.px(5, 8, "#2a3a48")
    c.px(6, 8, "#3a4e60")
    c.px(7, 8, "#2a3a48")
    # 引线框架
    c.hline(3, 7, 9, COPPER)
    c.px(3, 9, COPPER_HI)
    c.px(4, 9, COPPER_LO)
    c.px(6, 9, COPPER_LO)
    c.px(7, 9, COPPER_HI)
    # 对准十字屏
    c.crt(9, 2, 13, 6)
    c.vline(11, 3, 5, GREEN)
    c.hline(10, 12, 4, GREEN)
    c.px(11, 4, WHITE)
    c.px(10, 3, RED_D)
    c.px(12, 3, RED_D)
    c.px(10, 5, RED_D)
    c.px(12, 5, RED_D)
    # 状态灯
    c.leds(10, 8, [GREEN, AMBER], block=1)
    # 调节旋钮
    c.knob(10, 10, pointer=135)
    # 料盘条
    c.bar(2, 11, 8, 13, 0.6, AMBER)


def _die_top(c):
    c.chassis("die_attacher_top")
    # 两条 Y 导轨
    for rx in (2, 12):
        c.rect(rx, 2, rx + 1, 13, STEEL_M)
        c.vline(rx, 2, 13, STEEL_HI)
        c.vline(rx + 1, 2, 13, STEEL_LO)
        c.rect(rx, 2, rx + 1, 3, "brass")
        c.rect(rx, 12, rx + 1, 13, "brass")
        c.px(rx, 2, "brassHi")
        c.px(rx + 1, 13, "brassLo")
    # X 横梁
    c.hline(4, 11, 6, STEEL_HI)
    c.hline(4, 11, 7, STEEL_M)
    c.hline(4, 11, 8, STEEL_LO)
    # 梁端滑块
    c.rect(2, 5, 3, 9, "brass")
    c.vline(2, 5, 9, "brassHi")
    c.vline(3, 5, 9, "brassLo")
    c.rect(12, 5, 13, 9, "brass")
    c.vline(12, 5, 9, "brassHi")
    c.vline(13, 5, 9, "brassLo")
    # 贴装头滑车
    c.rect(6, 5, 9, 9, "brass")
    c.hline(6, 9, 5, "brassHi")
    c.vline(6, 5, 9, "brassHi")
    c.hline(6, 9, 9, "brassLo")
    c.vline(9, 5, 9, "brassLo")
    c.rect(7, 6, 8, 7, "#1c2228")
    c.px(7, 6, CYAN)
    c.px(8, 7, "#3a4248")
    # 吸嘴杆
    c.vline(7, 10, 11, STEEL_HI)
    c.vline(8, 10, 11, STEEL_LO)
    c.px(7, 12, "brassHi")
    c.px(8, 12, "brassLo")


def _die_side(c):
    c.chassis("die_attacher_side")
    # 工具挂架横杆
    c.rect(2, 3, 13, 4, "frameLo")
    c.hline(2, 13, 3, "frameHi")
    for hx in (3, 6, 8, 11):
        c.px(hx + 1, 4, "dark")
    # 吸嘴座
    c.rect(3, 5, 4, 7, "brass")
    c.px(3, 5, "brassHi")
    c.px(4, 7, "brassLo")
    c.rect(3, 8, 4, 9, "#b0b8c0")
    c.px(4, 9, "dark")
    # 镊子
    c.line(6, 5, 7, 10, STEEL_HI)
    c.line(7, 5, 6, 10, STEEL_M)
    c.px(6, 10, "dark")
    c.px(7, 10, "dark")
    # 螺丝刀
    c.rect(8, 5, 9, 7, ORANGE)
    c.px(9, 5, ORANGE_D)
    c.px(8, 7, ORANGE_D)
    c.px(9, 8, STEEL_HI)
    c.px(9, 9, STEEL_HI)
    c.px(9, 10, STEEL_M)
    c.px(9, 11, STEEL_LO)
    # 真空吸笔
    c.rect(11, 5, 12, 8, "#8a929a")
    c.vline(11, 5, 8, STEEL_HI)
    c.rect(11, 9, 12, 9, "brass")
    c.px(11, 9, "brassHi")
    c.px(11, 10, "brassLo")
    c.px(12, 10, "brassLo")
    c.px(11, 11, "dark")


def _die_back(c):
    c.chassis("die_attacher_back")
    # 拖链（U 形链节）
    def link(x, y, hi):
        c.rect(x, y, x + 1, y + 1, "#4a535d" if hi else "#2f363d")
        c.px(x, y, "#8a96a2" if hi else "#5a646e")
        c.px(x + 1, y, "#6a7480" if hi else "#424a53")

    for i, x in enumerate((2, 4, 6, 8, 10)):
        link(x, 3, i % 2 == 0)
    link(12, 4, True)
    link(12, 6, False)
    for i, x in enumerate((10, 8, 6, 4, 2)):
        link(x, 8, i % 2 == 0)
    link(2, 10, True)
    # 通风栅（右下）
    c.plate(7, 10, 13, 13, "dark", "frameLo")
    c.vent(8, 11, 12, 12, horizontal=True)


def _die_bottom(c):
    c.chassis("die_attacher_bottom")
    # 四只调平脚
    for (fx, fy) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        _round_foot(c, fx, fy, r=1.6)
    # 料盘槽
    c.plate(4, 2, 11, 13, "dark", "frameLo")
    c.rect(5, 3, 10, 12, "#3f4850")
    # 料盘里的 6 颗晶粒
    for dy in (4, 7, 10):
        for dx in (6, 9):
            c.px(dx, dy, "#8a98a4")
            c.px(dx + 1, dy, "#b0bcc8")
            c.px(dx, dy + 1, GOLD)
            c.px(dx + 1, dy + 1, "#9a7a3a")


# ═══════════════════════════════════════════════════════════════════════════
# 6. wire_bonder 键合机
# ═══════════════════════════════════════════════════════════════════════════
def _wire_front(c):
    c.chassis("wire_bonder_front")
    # 键合窗 (2,2)-(8,10)：内区 x3..7, y3..9
    _pane(c, 2, 2, 8, 10, "#0a1016")
    # 劈刀夹头
    c.rect(3, 3, 5, 3, STEEL_M)
    c.px(3, 3, STEEL_HI)
    c.px(5, 3, STEEL_LO)
    # 劈刀
    c.px(4, 4, STEEL_HI)
    c.px(4, 5, "brass")
    # 第一焊点金球
    c.px(4, 6, GOLD)
    c.px(5, 6, "#c8a040")
    # 金线弧
    for (x, y) in ((5, 5), (6, 5), (6, 4), (7, 4), (7, 5), (7, 6),
                   (7, 7), (7, 8)):
        c.px(x, y, GOLD)
    c.px(6, 4, "#e8d488")
    # 芯片与焊盘
    c.rect(3, 8, 5, 8, "#2e4254")
    c.px(4, 8, GOLD)
    c.px(7, 8, GOLD)
    # 引线框架
    c.hline(3, 7, 9, COPPER)
    c.px(3, 9, COPPER_HI)
    c.px(7, 9, COPPER_HI)
    # 超声功率表
    c.dial(11, 4, 2, 110, face="#10171d", rim="brass", needle=AMBER)
    # 状态灯
    c.leds(10, 8, [GREEN, AMBER], block=1)
    # 旋钮
    c.knob(10, 10, pointer=60)
    # 线轴条
    c.bar(2, 11, 8, 13, 0.6, GOLD)


def _wire_top(c):
    c.chassis("wire_bonder_top")
    # 双金线轴（俯视）
    for (cx, cy, mark) in ((4, 6, "#c8a040"), (11, 6, "#b08a30")):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                dx, dy = x - cx, y - cy
                if d <= 3.4:
                    if d > 2.75:
                        c.px(x, y, "brassHi" if dx + dy < -0.8 else
                             ("brassLo" if dx + dy > 0.8 else "brass"))
                    elif d > 1.25:
                        c.px(x, y, mark if (1.9 < d <= 2.2 or d <= 1.55)
                             else GOLD)
                    else:
                        c.px(x, y, "#20262c" if d > 0.55 else "#3a4248")
    # 金线导向
    c.px(6, 9, GOLD)
    c.px(9, 9, GOLD)
    # 键合头
    c.rect(6, 10, 9, 12, "#4a525c")
    c.hline(6, 9, 10, "#7a838c")
    c.vline(6, 10, 12, "#7a838c")
    c.hline(6, 9, 12, "#2a3036")
    c.rect(7, 11, 8, 11, "brass")
    c.px(7, 11, "brassHi")
    c.px(8, 11, "brassLo")
    # 劈刀尖
    c.px(7, 13, "brassHi")
    c.px(8, 13, "brassLo")


def _wire_side(c):
    c.chassis("wire_bonder_side")
    # 大金线卷
    cx, cy = 7, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 5.0:
                if d > 4.3:
                    c.px(x, y, "brassHi" if dx + dy < -1.4 else
                         ("brassLo" if dx + dy > 1.4 else "brass"))
                elif d > 2.35:
                    c.px(x, y, "#b08a30" if (3.4 < d <= 3.75 or
                                             2.7 < d <= 3.0) else GOLD)
                elif d > 1.55:
                    c.px(x, y, "brass" if dx + dy > 0 else "brassHi")
                else:
                    c.px(x, y, "#1c2024" if d > 0.6 else "#4a525c")
    # 轮辐孔
    for ang in (30, 150, 270):
        hx = round(cx + math.cos(math.radians(ang)) * 1.95)
        hy = round(cy + math.sin(math.radians(ang)) * 1.95)
        c.px(hx, hy, "#1c2024")
    # 导线孔
    c.rect(13, 8, 14, 9, "brass")
    c.px(13, 8, "brassHi")
    c.px(14, 9, "brassLo")
    c.px(14, 8, "dark")
    # 出线
    c.line(12, 10, 14, 12, GOLD)
    c.px(14, 13, GOLD)


def _wire_back(c):
    c.chassis("wire_bonder_back")
    # 通风栅
    c.plate(2, 2, 13, 6, "dark", "frameLo")
    c.vent(3, 3, 12, 5, horizontal=True)
    # 黄铜铭牌：AU（金）
    c.rect(3, 8, 12, 13, "brass")
    c.hline(3, 12, 8, "brassHi")
    c.hline(3, 12, 13, "brassLo")
    c.readout(5, 9, "AU", "#5a3e1a")
    c.px(4, 12, "#6a4a20")
    c.px(11, 12, "#6a4a20")


def _wire_bottom(c):
    c.chassis("wire_bonder_bottom")
    # 加热台
    c.rect(3, 3, 12, 10, "#2f353c")
    c.frame(3, 3, 12, 10, "#14181c")
    c.rect(4, 4, 11, 9, "#4a525c")
    # 蛇形加热丝
    c.hline(5, 10, 5, ORANGE)
    c.px(10, 6, ORANGE)
    c.hline(5, 10, 7, "#e0873c")
    c.px(5, 8, ORANGE)
    c.hline(5, 10, 9, "#e0873c")
    c.px(8, 5, GOLD)
    c.px(7, 7, GOLD)
    # 下缘散热鳍片
    c.hline(4, 11, 11, "#4a525c")
    c.hline(4, 11, 12, "#252a30")
    c.hline(4, 11, 13, "#4a525c")
    # 四只陶瓷隔热脚
    for (fx, fy) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        _round_foot(c, fx, fy, r=1.6, rim="#8e959c", face="#c8beb0",
                    center="#3a3f46")


# ═══════════════════════════════════════════════════════════════════════════
# 7. package_station 塑封机
# ═══════════════════════════════════════════════════════════════════════════
def _package_front(c):
    c.chassis("package_station_front")
    # 左：合模压力大表
    c.dial(4, 5, 3.0, 115, face="#10171d", rim="brass", needle=RED)
    # 料筒温度条
    c.bar(2, 9, 7, 11, 0.75, ORANGE)
    # 状态灯
    c.leds(3, 13, [GREEN, AMBER], block=1)
    # 右：模具观察窗 (7,2)-(13,11)：内区 x8..12, y3..10
    _pane(c, 7, 2, 13, 11, "#0a1016")
    # 上压头 / 上模
    c.hline(8, 12, 3, STEEL_HI)
    c.px(8, 4, STEEL_M)
    c.px(9, 4, STEEL_M)
    c.px(10, 4, "#1a1e22")
    c.px(11, 4, STEEL_M)
    c.px(12, 4, STEEL_M)
    c.px(8, 5, STEEL_M)
    c.px(9, 5, "#1a1e22")
    c.px(10, 5, "#1a1e22")
    c.px(11, 5, "#1a1e22")
    c.px(12, 5, STEEL_M)
    # 引线框架 + 芯片
    c.px(8, 6, COPPER_HI)
    c.px(9, 6, COPPER)
    c.px(10, 6, GOLD)
    c.px(11, 6, COPPER)
    c.px(12, 6, COPPER_HI)
    # 下模腔内的环氧塑封料
    c.px(8, 7, STEEL_M)
    c.px(9, 7, "#2a2f38")
    c.px(10, 7, "#3f4654")
    c.px(11, 7, "#2a2f38")
    c.px(12, 7, STEEL_M)
    c.px(8, 8, STEEL_M)
    c.px(9, 8, "#2a2f38")
    c.px(10, 8, "#2a2f38")
    c.px(11, 8, "#2a2f38")
    c.px(12, 8, STEEL_M)
    # 下模 / 下压台
    c.hline(8, 12, 9, STEEL_M)
    c.hline(8, 12, 10, STEEL_LO)
    # 塑封料色标条（环氧黑 + 金引脚）
    c.rect(8, 12, 13, 13, "#33261f")
    c.hline(8, 13, 12, "#7a5a3a")
    c.px(9, 13, GOLD)
    c.px(11, 13, GOLD)
    c.px(13, 13, GOLD)


def _package_top(c):
    c.chassis("package_station_top")
    # 四根立柱
    for (px_, py_) in ((3, 3), (10, 3), (3, 10), (10, 10)):
        c.rect(px_, py_, px_ + 2, py_ + 2, "#5a626c")
        c.hline(px_, px_ + 2, py_, STEEL_HI)
        c.vline(px_, py_, py_ + 2, STEEL_HI)
        c.hline(px_, px_ + 2, py_ + 2, "#2f353c")
        c.vline(px_ + 2, py_, py_ + 2, "#2f353c")
        c.px(px_ + 1, py_ + 1, "#1a1e22")
    # 活动横梁
    c.rect(2, 6, 13, 9, "#3f4750")
    c.hline(2, 13, 6, "#7a838c")
    c.hline(2, 13, 9, "#242b32")
    c.hline(4, 11, 7, "#4a535d")
    # 中央油缸压头
    cx, cy = 8, 7
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 2.5:
                if d > 1.75:
                    c.px(x, y, "brassHi" if dx + dy < -0.5 else
                         ("brassLo" if dx + dy > 0.5 else "brass"))
                elif d > 1.1:
                    c.px(x, y, "#181c20")
                else:
                    c.px(x, y, "#8a929a" if dx + dy <= 0 else "#5a626c")
    c.px(8, 7, STEEL_HI)


def _package_side(c):
    c.chassis("package_station_side")
    # 树脂料斗（倒梯形）
    walls = [(2, 9), (2, 9), (3, 8), (4, 7), (5, 6)]
    pellets = {
        (4, 3): "#a07a4a", (5, 3): "#7a5a3a", (7, 3): "#a07a4a",
        (8, 3): "#7a5a3a", (3, 4): "#7a5a3a", (5, 4): "#b89060",
        (6, 4): "#7a5a3a", (7, 4): "#a07a4a", (4, 5): "#7a5a3a",
        (6, 5): "#a07a4a", (5, 6): "#7a5a3a",
    }
    for i, (x0, x1) in enumerate(walls):
        y = 2 + i
        c.hline(x0, x1, y, "#3a2e24")
        c.px(x0, y, "#a8b4c0")
        c.px(x1, y, "#3a424a")
        if x1 - x0 > 1:
            c.px(x0 + 1, y, "#78848f")
            c.px(x1 - 1, y, "#5a646e")
    for (rx, ry), rc in pellets.items():
        c.px(rx, ry, rc)
    # 料斗口加热圈
    c.rect(5, 7, 6, 8, "brass")
    c.px(5, 7, "brassHi")
    c.px(6, 8, "brassLo")
    c.px(5, 9, "dark")
    c.px(6, 9, "dark")
    # 注塑料筒（带加热圈）
    c.pipe_h(10, 2, 13, "steel")
    for bx in (4, 8, 12):
        c.vline(bx, 10, 12, COPPER)
        c.px(bx, 10, COPPER_HI)
    c.px(2, 11, "brassHi")
    # 右上压力表
    c.dial(12, 5, 2, 80, face="#10171d", rim="brass", needle=AMBER)


def _package_back(c):
    c.chassis("package_station_back")
    # 液压站大型散热栅
    c.plate(2, 2, 13, 8, "dark", "frameLo")
    c.vent(3, 3, 12, 7, horizontal=True)
    # 两只冷却风扇
    for (fx, fy) in ((5, 5), (10, 5)):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - fx, y - fy)
                dx, dy = x - fx, y - fy
                if d <= 2.3:
                    if d > 1.9:
                        c.px(x, y, "#5a636c")
                    elif d > 0.6:
                        ang = math.degrees(math.atan2(y - fy, x - fx)) + d * 55.0
                        c.px(x, y, "#2a3036" if (ang % 90) < 42 else "#4a535c")
                    else:
                        c.px(x, y, "#8a929a")
    # 液压油箱 + 油位视镜
    c.rect(2, 10, 7, 13, "dark")
    c.frame(2, 10, 7, 13, "frameLo")
    c.rect(3, 11, 6, 12, AMBER)
    c.hline(3, 6, 11, "#e8c45a")
    c.px(5, 12, "#9a6e1e")
    # 两根回油管
    c.pipe_v(9, 10, 13, "steel")
    c.pipe_v(12, 10, 13, "steel")


def _package_bottom(c):
    c.chassis("package_station_bottom")
    # 重型底板
    c.rect(2, 2, 13, 13, "#2c333b")
    c.frame(2, 2, 13, 13, "#101418")
    c.hline(3, 12, 3, "#4a535d")
    c.vline(3, 3, 12, "#4a535d")
    c.hline(3, 12, 12, "#1a2026")
    c.vline(12, 3, 12, "#1a2026")
    # X 形加强筋
    c.line(4, 4, 11, 11, "#181d22")
    c.line(11, 4, 4, 11, "#181d22")
    # 四只大锚栓
    for (bx, by) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.rect(bx - 1, by - 1, bx + 1, by + 1, "#5a636d")
        c.hline(bx - 1, bx + 1, by - 1, STEEL_HI)
        c.vline(bx - 1, by - 1, by + 1, STEEL_HI)
        c.px(bx, by, "#161a1e")
    # 中心大螺母
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 8)
            dx, dy = x - 8, y - 8
            if d <= 2.65:
                if d > 1.3:
                    c.px(x, y, "brassHi" if dx + dy < -0.6 else
                         ("brassLo" if dx + dy > 0.6 else "brass"))
                else:
                    c.px(x, y, "#2a3036")
    c.px(8, 8, "dark")


# ═══════════════════════════════════════════════════════════════════════════
# 8. tester 测试机
# ═══════════════════════════════════════════════════════════════════════════
def _tester_front(c):
    c.chassis("tester_front")
    # 良品率 % 屏（上）
    c.crt(1, 1, 13, 7)
    c.readout(2, 2, "98%", GREEN)
    # 探针卡窗 (2,8)-(7,13)：内区 x3..6, y9..12
    _pane(c, 2, 8, 7, 13, "#0a1016")
    # 探针卡 PCB
    c.hline(3, 6, 9, "#2f6e44")
    c.px(3, 9, "#3f8a58")
    c.px(4, 9, GOLD)
    c.px(5, 9, GOLD)
    # 探针针阵
    c.px(4, 10, STEEL_HI)
    c.px(5, 10, STEEL_HI)
    c.px(3, 11, STEEL_HI)
    c.px(4, 11, STEEL_M)
    c.px(5, 11, STEEL_M)
    c.px(6, 11, STEEL_HI)
    # 焊盘 + 接触闪光
    c.hline(3, 6, 12, "#2a3a48")
    c.px(3, 12, GOLD)
    c.px(4, 12, ARC)
    c.px(5, 12, ARC)
    c.px(6, 12, GOLD)
    # pass / fail 灯
    c.rect(8, 8, 13, 8, "dark")
    c.px(9, 8, GREEN)
    c.px(10, 8, GREEN)
    c.px(9, 8, WHITE)
    c.px(12, 8, RED)
    c.px(13, 8, RED)
    c.px(12, 8, "#e88a70")
    # 电压表
    c.dial(11, 11, 2, 65, face="#10171d", rim="brass", needle=AMBER)


def _tester_top(c):
    c.chassis("tester_top")
    # 探针龙门导轨（倒 U 形）
    c.rect(2, 2, 13, 3, "#4a525c")
    c.hline(2, 13, 2, "#7a838c")
    c.hline(2, 13, 3, "#28303a")
    c.rect(2, 4, 3, 13, "#4a525c")
    c.vline(2, 4, 13, "#7a838c")
    c.vline(3, 4, 13, "#28303a")
    c.rect(12, 4, 13, 13, "#4a525c")
    c.vline(12, 4, 13, "#7a838c")
    c.vline(13, 4, 13, "#28303a")
    # 吊杆
    c.px(6, 4, "brassHi")
    c.px(9, 4, "brassHi")
    # 探针卡 PCB
    c.rect(4, 5, 11, 9, "#2f6e44")
    c.px(4, 5, "#1e4a2e")
    c.px(11, 5, "#1e4a2e")
    c.px(4, 9, "#1e4a2e")
    c.px(11, 9, "#1e4a2e")
    c.hline(5, 10, 5, "#245a36")
    for x in (5, 7, 9):
        c.px(x, 5, GOLD)
    # 针阵环
    for (x, y) in ((6, 6), (7, 6), (8, 6), (9, 6), (6, 7), (9, 7),
                   (6, 8), (9, 8), (6, 9), (7, 9), (8, 9), (9, 9)):
        c.px(x, y, STEEL_HI)
    # 中心焊盘 + 接触闪光
    c.px(7, 7, WHITE)
    c.px(8, 7, GOLD)
    c.px(7, 8, GOLD)
    c.px(8, 8, GOLD)
    # 下方载台
    c.rect(5, 10, 10, 12, "#262c32")
    c.frame(5, 10, 10, 12, "frameLo")
    c.hline(6, 9, 11, "#5a636c")
    c.px(7, 11, GOLD)
    c.px(8, 11, GOLD)


def _tester_side(c):
    c.chassis("tester_side")
    # 测试插座
    c.rect(2, 3, 8, 11, "#20262c")
    c.frame(2, 3, 8, 11, "#0e1114")
    c.rect(3, 4, 7, 10, "#2c333b")
    c.hline(3, 7, 4, "#49535c")
    c.px(3, 4, AMBER)
    # 针孔 / 镀金探针座
    for py_ in (5, 7, 9):
        for px_ in (4, 6):
            c.px(px_, py_, "#0c0f12")
            c.px(px_, py_, GOLD)
            c.px(px_ + 1, py_, "#0c0f12")
    # 插座侧面锁扣
    c.rect(8, 4, 9, 5, "brass")
    c.px(8, 4, "brassHi")
    c.px(9, 5, "brassLo")
    # 排线（四芯，红线为 1 脚）
    cols = (RED, "#c8ccd0", "#9aa2aa", "#6a727a")
    for i, col in enumerate(cols):
        c.line(9, 4 + i, 12, 7 + i, col)
    # 排线插头
    c.rect(11, 10, 14, 13, "#20262c")
    c.frame(11, 10, 14, 13, "#0e1114")
    c.px(12, 11, GOLD)
    c.px(13, 11, GOLD)
    c.hline(12, 13, 12, "#3a4148")


def _tester_back(c):
    c.chassis("tester_back")
    # 大排风扇
    _fan(c, 5, 7, 4.4, blades=5)
    # 右侧通风栅
    c.plate(10, 2, 13, 12, "dark", "frameLo")
    c.vent(11, 3, 12, 11, horizontal=True)
    # 风扇定位角标
    c.px(9, 3, STEEL_HI)
    c.px(9, 11, STEEL_HI)


def _tester_bottom(c):
    c.chassis("tester_bottom")
    # 中心气泡水平仪
    cx, cy = 8, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 3.45:
                if d > 2.75:
                    c.px(x, y, "brassHi" if dx + dy < -0.8 else
                         ("brassLo" if dx + dy > 0.8 else "brass"))
                else:
                    c.px(x, y, "#2f8a4c" if d > 0.7 else "#3fc46a")
    # 刻线
    c.px(8, 5, "#8fe0a0")
    c.px(8, 11, "#8fe0a0")
    c.px(5, 8, "#8fe0a0")
    c.px(11, 8, "#8fe0a0")
    # 气泡
    c.rect(7, 7, 8, 8, WHITE)
    c.px(7, 7, "#d8eadc")
    # 四只精密调平脚
    for (fx, fy) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - fx, y - fy)
                dx, dy = x - fx, y - fy
                if d <= 2.15:
                    if d > 1.55:
                        c.px(x, y, "brassHi" if dx + dy < -0.5 else
                             ("brassLo" if dx + dy > 0.5 else "brass"))
                    elif d > 1.0:
                        c.px(x, y, "#4a525c")
                    else:
                        c.px(x, y, "#1c2024")
        c.px(fx, fy, STEEL_HI)


# ═══════════════════════════════════════════════════════════════════════════
# 9. sorting_table 分选摇床
# ═══════════════════════════════════════════════════════════════════════════
def _sorting_front(c):
    c.chassis("sorting_table_front")
    # 倾斜筛网窗 (2,2)-(8,10)：内区 x3..7, y3..9
    _pane(c, 2, 2, 8, 10, "#15120e")
    # 菱形筛网
    for y in range(3, 10):
        for x in range(3, 8):
            if (x + y) % 3 == 0 or (x - y) % 3 == 0:
                c.px(x, y, "#4a4638")
    # 大粒径矿石（左上）
    c.px(3, 3, "#a0a8b0")
    c.px(4, 3, "#c0c6cc")
    c.px(3, 4, "#6a727a")
    c.px(4, 4, "#8a8f96")
    c.px(4, 5, "#6a727a")
    # 中粒径矿石
    c.px(6, 4, "#c0a468")
    c.px(7, 4, "#a08a5a")
    c.px(6, 5, "#7a6538")
    c.px(7, 5, "#a08a5a")
    # 小粒径矿粒
    c.px(5, 7, GOLD)
    c.px(7, 7, COPPER_HI)
    c.px(5, 8, "#8a8f96")
    c.px(7, 8, GOLD)
    # 振动波纹（黄黑折线）
    for (x, y) in ((3, 9), (5, 9), (7, 9), (4, 8), (6, 8)):
        c.px(x, y, AMBER)
    # 品位表
    c.dial(11, 4, 2, 50, face="#10171d", rim="brass", needle=AMBER)
    # 品位条
    c.bar(9, 8, 13, 10, 0.7, GOLD)
    # 调节旋钮
    c.knob(10, 11, pointer=45)
    # 给料条
    c.bar(2, 11, 8, 13, 0.6, ORANGE)


def _sorting_top(c):
    c.chassis("sorting_table_top")
    # 筛床
    c.rect(2, 2, 9, 13, "#2a241c")
    c.frame(2, 2, 9, 13, "#5a5344")
    c.hline(3, 8, 2, "#7a7058")
    for y in range(3, 13):
        for x in range(3, 9):
            if (x + y) % 2 == 0:
                c.px(x, y, "#5c5644")
    # 横向来复条
    for ry in (6, 10):
        c.hline(3, 8, ry, "#8a6a36")
        c.px(3, ry + 1, "#6a5230")
    # 筛面矿石
    c.px(4, 3, "#a0a8b0")
    c.px(5, 3, "#c0c6cc")
    c.px(4, 4, "#6a727a")
    c.px(5, 4, "#8a8f96")
    c.px(6, 7, "#c0a468")
    c.px(7, 7, "#7a6538")
    c.px(6, 8, "#a08a5a")
    c.px(7, 8, "#7a6538")
    c.px(7, 4, GOLD)
    c.px(4, 8, COPPER_HI)
    c.px(4, 11, GOLD)
    c.px(6, 11, "#8a8f96")
    c.px(8, 12, COPPER_HI)
    # 偏心轮
    wx, wy = 12, 7
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - wx, y - wy)
            dx, dy = x - wx, y - wy
            if d <= 2.65:
                if d > 2.05:
                    c.px(x, y, "brassHi" if dx + dy < -0.6 else
                         ("brassLo" if dx + dy > 0.6 else "brass"))
                else:
                    c.px(x, y, "#4a525c")
    # 偏心配重块
    c.rect(11, 6, 12, 7, GOLD)
    c.px(12, 7, "#9a6e1e")
    c.px(11, 6, "#e8d488")
    # 连杆
    c.line(10, 8, 9, 9, "#6a727a")
    # 轴承座
    c.rect(10, 11, 13, 13, "#4a525c")
    c.frame(10, 11, 13, 13, "frameLo")
    c.px(11, 12, STEEL_HI)
    c.px(12, 12, "#1c2024")


def _sorting_side(c):
    c.chassis("sorting_table_side")
    # 出料皮带
    c.rect(2, 6, 13, 10, "#23262a")
    c.hline(2, 13, 6, "#3f444a")
    c.hline(2, 13, 10, "#121418")
    for x in range(4, 13, 2):
        c.vline(x, 7, 9, "#343a40")
    # 双滚筒
    for (rx, ry) in ((3, 8), (12, 8)):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - rx, y - ry)
                dx, dy = x - rx, y - ry
                if d <= 2.55:
                    if d > 1.95:
                        c.px(x, y, "brassHi" if dx + dy < -0.6 else
                             ("brassLo" if dx + dy > 0.6 else "brass"))
                    else:
                        c.px(x, y, "#3a424a" if (dx == 0 or dy == 0)
                             else "#1c2024")
        c.px(rx, ry, STEEL_HI)
    # 带面上的矿石
    c.rect(6, 7, 7, 8, "#8a8f96")
    c.px(6, 7, "#b4bcc4")
    c.px(7, 8, "#5a6068")
    c.px(9, 8, GOLD)
    c.px(10, 7, COPPER_HI)


def _sorting_back(c):
    c.chassis("sorting_table_back")
    # 振动电机（圆形偏心块）
    cx, cy = 4, 7
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 3.9:
                if d > 3.2:
                    c.px(x, y, "brassHi" if dx + dy < -0.8 else
                         ("brassLo" if dx + dy > 0.8 else "brass"))
                elif d > 1.15:
                    c.px(x, y, GOLD if (dx - dy) > -0.5 else "#3f4852")
                else:
                    c.px(x, y, "#1c2024" if d > 0.55 else STEEL_HI)
    # 电机底座螺栓
    for (bx, by) in ((2, 3), (6, 3), (2, 11)):
        c.px(bx, by, STEEL_HI)
    # 右侧通风栅
    c.rect(9, 2, 13, 12, "dark")
    c.frame(9, 2, 13, 12, "frameLo")
    c.vent(10, 3, 12, 11, horizontal=True)


def _sorting_bottom(c):
    c.chassis("sorting_table_bottom")
    # 四只螺旋弹簧支座
    for (sx, sy) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        for i, dy in enumerate((-2, -1, 0, 1, 2)):
            if i % 2 == 0:
                c.hline(sx - 2, sx + 2, sy + dy,
                        STEEL_HI if i < 2 else STEEL_M)
                c.px(sx - 2, sy + dy, STEEL_LO)
                c.px(sx + 2, sy + dy, STEEL_LO)
            else:
                c.hline(sx - 1, sx + 1, sy + dy, STEEL_LO)
        c.px(sx, sy, "#1c2024")
    # 中心减震器
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 8)
            dx, dy = x - 8, y - 8
            if d <= 2.4:
                if d > 1.6:
                    c.px(x, y, COPPER_HI if dx + dy < -0.5 else
                         (COPPER_LO if dx + dy > 0.5 else COPPER))
                else:
                    c.px(x, y, "#1c2024")
    c.px(8, 8, ORANGE)


# ═══════════════════════════════════════════════════════════════════════════
# 10. magnetic_press 磁场取向压机
# ═══════════════════════════════════════════════════════════════════════════
def _magnetic_front(c):
    c.chassis("magnetic_press_front")
    # 磁感线窗 (2,2)-(8,10)：内区 x3..7, y3..9
    _pane(c, 2, 2, 8, 10, "#081018")
    # 样品（钢坯，居中 3×2）
    c.px(4, 6, STEEL_M)
    c.px(5, 6, STEEL_HI)
    c.px(6, 6, STEEL_M)
    c.px(4, 7, STEEL_LO)
    c.px(5, 7, STEEL_M)
    c.px(6, 7, STEEL_LO)
    # 青色磁感线环路
    for (x, y) in ((4, 3), (5, 3), (6, 3), (3, 4), (7, 4), (3, 5),
                   (3, 6), (3, 7), (3, 8), (7, 5), (7, 6), (7, 7),
                   (7, 8), (4, 9), (6, 9)):
        c.px(x, y, CYAN)
    c.px(5, 3, "#a0dce8")
    c.px(3, 6, "#a0dce8")
    c.px(7, 6, "#a0dce8")
    # 取向箭头（琥珀，指向样品）
    c.hline(4, 6, 8, AMBER)
    c.px(5, 9, AMBER)
    # 线圈电流表
    c.dial(11, 4, 2, 80, face="#10171d", rim="brass", needle=RED)
    # 合模压力条
    c.bar(9, 9, 13, 11, 0.75, ORANGE)
    # 磁极色标条
    c.rect(9, 12, 13, 13, CYAN_D)
    c.hline(9, 13, 12, "#7fd0de")
    # 状态灯 + 铜质小铭牌
    c.leds(3, 12, [GREEN, AMBER], block=1)
    c.rect(7, 12, 8, 13, "brass")
    c.px(7, 12, "brassHi")
    c.px(8, 13, "brassLo")


def _magnetic_top(c):
    c.chassis("magnetic_press_top")
    # 铜线圈环 + 压头
    cx, cy = 8, 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            dx, dy = x - cx, y - cy
            if d <= 5.8:
                if d > 5.2:
                    c.px(x, y, COPPER_LO)
                elif d > 2.9:
                    ring = int(d)
                    if ring in (4, 5) and (x + y) % 2 == 0:
                        c.px(x, y, COPPER_HI if dx + dy < 0 else COPPER)
                    elif ring == 3:
                        c.px(x, y, COPPER_HI if dx + dy < -2 else COPPER)
                    else:
                        c.px(x, y, COPPER_LO if (x + y) % 3 == 0 else COPPER)
                elif d > 2.35:
                    c.px(x, y, "#1c2228")
                else:
                    if d > 1.75:
                        c.px(x, y, "#5a626c")
                    elif d > 0.9:
                        c.px(x, y, "#8a929a" if dx + dy < 0 else "#5a626c")
                    else:
                        c.px(x, y, "#2a3036")
    # 压头十字槽
    c.hline(7, 9, 8, "#2a3036")
    c.vline(8, 7, 9, "#2a3036")
    c.px(8, 8, STEEL_HI)
    # 线圈分度螺栓
    for k in range(4):
        ang = math.radians(k * 90 + 45)
        c.px(round(cx + math.cos(ang) * 4.6),
             round(cy + math.sin(ang) * 4.6), "#e8c45a")


def _magnetic_side(c):
    c.chassis("magnetic_press_side")
    # 上铜母排
    c.hline(2, 13, 3, COPPER_HI)
    c.hline(2, 13, 4, COPPER)
    # 下铜母排
    c.hline(2, 13, 6, COPPER)
    c.hline(2, 13, 7, COPPER_LO)
    # 绝缘支柱
    for ix in (5, 10):
        c.rect(ix, 5, ix + 1, 5, "#2a3036")
        c.px(ix, 5, "#5a626c")
    # 三只电容器
    for capx in (2, 6, 10):
        c.rect(capx, 9, capx + 2, 13, "#3f5f8f")
        c.vline(capx, 9, 13, "#6a8ac0")
        c.vline(capx + 2, 9, 13, "#263d5c")
        c.hline(capx, capx + 2, 9, "#5a7aac")
        c.hline(capx, capx + 2, 11, "#2a4468")
        c.px(capx, 11, "#c8d0d8")
        # 顶盖 + 接线端子
        c.hline(capx, capx + 2, 8, "#2a3036")
        c.px(capx, 8, GOLD)
        c.px(capx + 2, 8, GOLD)
    # 右侧接线柱
    c.rect(13, 9, 13, 12, "#2a3036")
    c.px(13, 9, GOLD)
    c.px(13, 12, STEEL_HI)


def _magnetic_back(c):
    c.chassis("magnetic_press_back")
    # 整流器散热片（左上）
    c.plate(2, 2, 9, 7, "dark", "frameLo")
    for i, x in enumerate(range(3, 9)):
        c.vline(x, 3, 6, STEEL_HI if i % 2 == 0 else "#3a424a")
        c.px(x, 3, "#b0b8c0" if i % 2 == 0 else "#4a535c")
    # 整流器箱体
    c.rect(2, 8, 8, 13, "#2c343c")
    c.frame(2, 8, 8, 13, "#101418")
    c.hline(3, 7, 9, "#4a535d")
    # 二极管符号 ▶|
    for (x, y) in ((4, 10), (4, 11), (4, 12), (5, 11), (6, 11)):
        c.px(x, y, AMBER)
    c.vline(7, 10, 12, AMBER)
    # 冷却风扇（右侧）
    _fan(c, 11, 7, 2.5, blades=4)
    # 散热栅（右下）
    c.vent(9, 11, 13, 13, horizontal=True)


def _magnetic_bottom(c):
    c.chassis("magnetic_press_bottom")
    # 重型底板
    c.rect(2, 2, 13, 13, "#2c333b")
    c.frame(2, 2, 13, 13, "#0e1216")
    c.hline(3, 12, 3, "#4c5660")
    c.vline(3, 3, 12, "#4c5660")
    c.hline(3, 12, 12, "#181d23")
    c.vline(12, 3, 12, "#181d23")
    # 接地铜带（十字引向四边）
    c.hline(2, 4, 8, COPPER)
    c.hline(11, 13, 8, COPPER)
    c.vline(8, 2, 4, COPPER)
    c.vline(8, 11, 13, COPPER)
    # 四角大锚栓
    for (bx, by) in ((4, 4), (11, 4), (4, 11), (11, 11)):
        c.rect(bx - 1, by - 1, bx + 1, by + 1, "#4a535d")
        c.px(bx - 1, by - 1, STEEL_HI)
        c.px(bx, by - 1, STEEL_HI)
        c.px(bx + 1, by + 1, "#1a1f24")
        c.px(bx, by, "#161a1e")
    # 中心接地盘
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 8)
            dx, dy = x - 8, y - 8
            if d <= 3.15:
                if d > 2.55:
                    c.px(x, y, COPPER_HI if dx + dy < 0 else COPPER_LO)
                else:
                    c.px(x, y, "#151a1f")
    # 接地符号
    c.px(8, 6, AMBER)
    c.hline(6, 10, 7, AMBER)
    c.hline(7, 9, 8, AMBER)
    c.px(8, 9, AMBER)


# ═══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "inspect_station": {
        "desc": "显微镜逐片检查晶圆图形缺陷并统计良品率。",
        "front": _inspect_front, "side": _inspect_side, "top": _inspect_top,
        "back": _inspect_back, "bottom": _inspect_bottom,
    },
    "mask_writer": {
        "desc": "聚焦电子束直写光刻掩模版。",
        "front": _mask_front, "side": _mask_side, "top": _mask_top,
        "back": _mask_back, "bottom": _mask_bottom,
    },
    "sputter_station": {
        "desc": "氩离子轰击靶材，把金属/介质薄膜溅射沉积到晶圆。",
        "front": _sputter_front, "side": _sputter_side, "top": _sputter_top,
        "back": _sputter_back, "bottom": _sputter_bottom,
    },
    "pellicle_station": {
        "desc": "把透明防尘膜张紧贴到掩模版表面。",
        "front": _pellicle_front, "side": _pellicle_side,
        "top": _pellicle_top, "back": _pellicle_back,
        "bottom": _pellicle_bottom,
    },
    "die_attacher": {
        "desc": "真空吸嘴从晶圆拾取晶粒并贴装到引线框架。",
        "front": _die_front, "side": _die_side, "top": _die_top,
        "back": _die_back, "bottom": _die_bottom,
    },
    "wire_bonder": {
        "desc": "劈刀引金线/铜线把芯片焊盘键合到引脚框架。",
        "front": _wire_front, "side": _wire_side, "top": _wire_top,
        "back": _wire_back, "bottom": _wire_bottom,
    },
    "package_station": {
        "desc": "环氧塑封料在模具内压注包封芯片。",
        "front": _package_front, "side": _package_side, "top": _package_top,
        "back": _package_back, "bottom": _package_bottom,
    },
    "tester": {
        "desc": "探针卡压接焊盘做电性测试，分选良品与不良品。",
        "front": _tester_front, "side": _tester_side, "top": _tester_top,
        "back": _tester_back, "bottom": _tester_bottom,
    },
    "sorting_table": {
        "desc": "倾斜振动筛床按粒度/品位分选破碎矿石。",
        "front": _sorting_front, "side": _sorting_side,
        "top": _sorting_top, "back": _sorting_back,
        "bottom": _sorting_bottom,
    },
    "magnetic_press": {
        "desc": "在强磁场中压制成型磁性坯件，使磁畴取向。",
        "front": _magnetic_front, "side": _magnetic_side,
        "top": _magnetic_top, "back": _magnetic_back,
        "bottom": _magnetic_bottom,
    },
}
