# -*- coding: utf-8 -*-
"""掩模直写 / 溅射镀膜 / 贴膜 三台中控台贴图（减法重绘：平涂大色块）。

  mask_writer      电子束直写光刻掩模
  sputter_station  溅射镀膜站
  pellicle_station 贴膜站

只用 console_term_lib 的简化元件 flat / simple_win / big_dial / simple_bar /
simple_vent / simple_stripes / simple_pipe_h / simple_pipe_v 与底层
rect / hline / vline / frame / box / px / fill。
每面 3–7 色：body + edge + brass + dark（edge/dark 在 neutral/steel 下同色）
再配 1–2 个literal 图案色。
"""
from console_term_lib import *


# ════════════════════════════════════════════════════════════════════════
# 1. mask_writer —— 电子束直写掩模站
# ════════════════════════════════════════════════════════════════════════
def _mask_writer_front(c):
    c.flat(border=True)
    # 左：大电子束柱窗
    c.simple_win(1, 1, 9, 10, rim="brass", cavity="dark")
    # 枪尖粗块
    c.rect(3, 2, 7, 3, "brass")
    # 3px 粗青白束流
    c.rect(4, 4, 6, 7, ARC)
    # 掩模方格大块（两块 3×2 金色版）
    c.rect(2, 8, 4, 9, GOLD)
    c.rect(6, 8, 8, 9, GOLD)
    # 右：黄黑大警示牌
    c.simple_stripes(10, 2, 14, 8, c1=AMBER, c2="dark", band=2)
    # 下：束流强度粗条
    c.simple_bar(1, 11, 14, 14, 0.62, ARC)


def _mask_writer_side(c):
    c.flat(border=True)
    # 3px 粗高压电缆竖线（黄铜）+ 3px 粗回路线（dark）
    c.simple_pipe_v(3, 1, 14, c="brass", w=3)
    c.simple_pipe_v(10, 1, 14, c="dark", w=3)
    # 电缆卡箍（2 行粗横块）
    c.rect(1, 4, 5, 5, "edge")
    c.rect(1, 10, 5, 11, "edge")
    # 高压警示条块
    c.simple_stripes(9, 11, 14, 13, c1=AMBER, c2="dark", band=2)


def _mask_writer_top(c):
    c.flat(border=True)
    # 大穹顶圆（黄铜外环 + 钢内冠）
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 8, y - 8)
            if d <= 5.4:
                c.px(x, y, "brass" if d > 4.4 else STEEL_HI)
    # 粗枪柱（3px 竖柱贯穿穹顶）
    c.simple_pipe_v(7, 1, 14, c="dark", w=3)
    # 枪柱中央黄铜箍块
    c.rect(5, 6, 10, 9, "brass")


def _mask_writer_back(c):
    c.flat(border=True)
    # 左：粗百叶
    c.simple_vent(2, 2, 8, 10, c="brass", gap=1)
    # 右：大开关块（暗底板 + 黄铜闸刀）
    c.rect(10, 2, 14, 9, "dark")
    c.rect(11, 3, 13, 4, "brass")
    c.rect(11, 4, 12, 8, "brass")
    # 下：黄铜铭牌条
    c.rect(3, 12, 12, 13, "brass")


def _mask_writer_bottom(c):
    c.flat(border=True)
    # 大陶瓷底座粗环（陶瓷色外环 + 暗内腔）
    for y in range(1, 14):
        for x in range(1, 15):
            d = math.hypot(x - 8, y - 6)
            if d <= 5.4:
                c.px(x, y, "#d0ccc0" if d > 3.6 else "dark")
    # 下：黄黑警示粗条
    c.simple_stripes(1, 12, 14, 14, c1=AMBER, c2="dark", band=2)


# ════════════════════════════════════════════════════════════════════════
# 2. sputter_station —— 溅射镀膜站
# ════════════════════════════════════════════════════════════════════════
def _sputter_front(c):
    c.flat(border=True)
    # 左：大圆形靶材窗
    c.simple_win(1, 1, 9, 10, rim="brass", cavity="dark")
    # 大圆靶：紫/青粗辉光环 + 暗靶芯
    for y in range(2, 10):
        for x in range(2, 9):
            d = math.hypot(x - 5, y - 5.5)
            if d <= 3.55:
                if d > 2.0:
                    c.px(x, y, VIOLET)
                elif d > 1.0:
                    c.px(x, y, CYAN)
                else:
                    c.px(x, y, "dark")
    # 右上：大真空表
    c.big_dial(11.8, 5, 2.8, 55, rim="brass", face="dark", needle=AMBER)
    # 下：沉积速率粗条
    c.simple_bar(1, 11, 14, 14, 0.55, CYAN)


def _sputter_side(c):
    c.flat(border=True)
    # 左：大氩气瓶（黄铜瓶身 + 暗箍带 + 瓶肩）
    c.rect(2, 3, 6, 12, "brass")
    c.rect(3, 1, 5, 2, "brass")
    c.rect(2, 7, 6, 8, "dark")
    # 右：大真空泵圆
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 10.5, y - 8.5)
            if d <= 3.65:
                c.px(x, y, "brass" if d > 2.5 else "dark")
    # 泵毂 2×2 黄铜
    c.rect(10, 8, 11, 9, "brass")


def _sputter_top(c):
    c.flat(border=True)
    # 大三靶转塔圆盘（黄铜外环 + 暗盘面）
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 8, y - 8)
            if d <= 5.85:
                c.px(x, y, "brass" if d > 4.6 else "dark")
    # 三个大靶块
    c.rect(7, 4, 9, 6, VIOLET)
    c.rect(3, 9, 5, 11, CYAN)
    c.rect(10, 9, 12, 11, AMBER)


def _sputter_back(c):
    c.flat(border=True)
    # 上：3px 粗真空管 + 法兰块
    c.simple_pipe_h(2, 1, 14, c="brass", w=3)
    c.rect(3, 1, 4, 5, "brass")
    c.rect(11, 1, 12, 5, "brass")
    # 下：粗百叶
    c.simple_vent(2, 7, 13, 13, c="dark", gap=1)


def _sputter_bottom(c):
    c.flat(border=True)
    # 上：泵体圆块（黄铜环 + 暗芯）
    for y in range(1, 14):
        for x in range(1, 15):
            d = math.hypot(x - 8, y - 5)
            if d <= 4.55:
                c.px(x, y, "brass" if d > 3.4 else "dark")
    # 下：两块大减震垫
    c.rect(2, 11, 6, 13, "dark")
    c.rect(9, 11, 13, 13, "dark")


# ════════════════════════════════════════════════════════════════════════
# 3. pellicle_station —— 贴膜站
# ════════════════════════════════════════════════════════════════════════
def _pellicle_front(c):
    c.flat(border=True)
    # 左：大双滚轮窗（两条 3px 粗滚轮 + 青色膜带大块）
    c.simple_win(1, 1, 9, 11, rim="brass", cavity="dark")
    c.simple_pipe_h(2, 2, 8, c="brass", w=3)     # 上滚轮 y2..4
    c.rect(2, 5, 8, 7, CYAN)                     # 膜带 y5..7
    c.simple_pipe_h(8, 2, 8, c="brass", w=3)     # 下滚轮 y8..10
    # 右：大张力表
    c.big_dial(11.5, 6, 2.9, 40, rim="brass", face="dark", needle=AMBER)


def _pellicle_side(c):
    c.flat(border=True)
    # 左：大膜卷圆（黄铜芯环 + 青色膜卷 + 暗轴心）
    for y in range(1, 15):
        for x in range(1, 15):
            d = math.hypot(x - 5, y - 6)
            if d <= 4.35:
                if d > 3.3:
                    c.px(x, y, "brass")
                elif d > 1.2:
                    c.px(x, y, CYAN)
                else:
                    c.px(x, y, "dark")
    # 粗导向臂（3px 横臂 + 末端夹块）
    c.simple_pipe_h(7, 9, 14, c="brass", w=3)
    c.rect(12, 4, 14, 6, "brass")


def _pellicle_top(c):
    c.flat(border=True)
    # 两个大膜卷圆（黄铜外环 + 青色卷面）
    for (cx, cy) in ((4, 8), (11, 8)):
        for y in range(1, 15):
            for x in range(1, 15):
                d = math.hypot(x - cx, y - cy)
                if d <= 3.55:
                    c.px(x, y, "brass" if d > 2.0 else CYAN)


def _pellicle_back(c):
    c.flat(border=True)
    # 左：大舱口块（黄铜框 + 暗舱门 + 粗把手）
    c.box(2, 2, 9, 11, "dark", "brass")
    c.rect(4, 7, 7, 8, "brass")
    # 右：粗百叶
    c.simple_vent(11, 2, 14, 11, c="dark", gap=1)


def _pellicle_bottom(c):
    c.flat(border=True)
    # 上：大接地排（黄铜粗排 + 暗端子块）
    c.simple_pipe_h(2, 1, 14, c="brass", w=3)
    c.rect(3, 2, 4, 5, "dark")
    c.rect(11, 2, 12, 5, "dark")
    # 下：两块大脚块
    c.rect(2, 10, 5, 13, "dark")
    c.rect(10, 10, 13, 13, "dark")


DESIGNS = {
    "mask_writer": {
        "desc": "电子束直写光刻掩模",
        "front": _mask_writer_front,
        "side": _mask_writer_side,
        "top": _mask_writer_top,
        "back": _mask_writer_back,
        "bottom": _mask_writer_bottom,
    },
    "sputter_station": {
        "desc": "氩离子轰击靶材溅射沉积薄膜",
        "front": _sputter_front,
        "side": _sputter_side,
        "top": _sputter_top,
        "back": _sputter_back,
        "bottom": _sputter_bottom,
    },
    "pellicle_station": {
        "desc": "把透明防尘膜张紧贴到掩模版表面",
        "front": _pellicle_front,
        "side": _pellicle_side,
        "top": _pellicle_top,
        "back": _pellicle_back,
        "bottom": _pellicle_bottom,
    },
}
