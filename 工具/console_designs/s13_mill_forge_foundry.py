# -*- coding: utf-8 -*-
"""中控台贴图「做减法」重绘 —— s13：machine_tool / bedrock_forge / bedrock_foundry。

约束：每面 3–7 色；只用 token body/edge/brass/dark + 至多 2 个字面色；
无孤立像素；只用简化元件（flat / simple_win / big_dial / simple_bar /
simple_vent / simple_stripes / simple_pipe_h/v 与底层原语）。
"""
from console_term_lib import *

# 字面色（≤238）
OBS = "#3a2c52"    # 黑曜炉膛（深紫黑）
MELT = "#eab060"   # 熔流亮橙白
FIRE = "#a85a3c"   # 耐火砖


# ── machine_tool：铣床/工具机 ────────────────────────────────────────────────
def mt_front(c):
    c.flat(border=True, bevel=False)
    # 工作台窗（左）：粗铣刀盘 + 工件大块 + 切屑块
    c.simple_win(1, 2, 9, 13, rim="brass", cavity="dark")
    c.rect(3, 4, 6, 7, "brass")          # 粗铣刀盘 4×4
    c.rect(4, 5, 5, 6, "dark")           # 2×2 轴心
    c.rect(2, 9, 6, 11, STEEL_HI)        # 工件大块
    c.rect(7, 7, 8, 8, AMBER)            # 切屑块
    c.rect(7, 10, 8, 11, AMBER)          # 切屑块
    # 右侧大进给表 + 粗进给条
    c.big_dial(12, 6, 2.5, 55, rim="brass", face="dark", needle=AMBER)
    c.simple_bar(10, 10, 14, 13, 0.65, AMBER)


def mt_side(c):
    c.flat(border=True, bevel=False)
    # 大电机圆
    c.big_dial(6, 7, 3.5, 60, rim="brass", face="dark", needle=AMBER)
    # 皮带罩大块 + 3px 粗联接轴
    c.box(10, 2, 14, 12, "brass", "edge")
    c.simple_pipe_h(6, 9, 10, c="brass", w=3)


def mt_top(c):
    c.flat(border=True, bevel=False)
    # 大主轴箱
    c.box(1, 1, 8, 7, "brass", "edge")
    c.rect(4, 3, 5, 4, "dark")           # 2×2 主轴孔
    # 悬臂滑座
    c.box(10, 1, 14, 9, "body", "edge")
    # 粗悬臂（4px 粗）
    c.simple_pipe_h(4, 8, 14, c="brass", w=4)


def mt_back(c):
    c.flat(border=True, bevel=False)
    # 大电气箱门
    c.box(2, 2, 9, 13, "body", "edge")
    c.rect(7, 6, 8, 9, "brass")          # 门把手块
    c.rect(4, 4, 5, 5, AMBER)            # 2×2 指示灯块
    # 粗百叶
    c.simple_vent(11, 2, 14, 13, c="dark", gap=1)


def mt_bottom(c):
    c.flat(border=True, bevel=False)
    # 大接屑盘
    c.box(2, 2, 13, 9, "dark", "brass")
    c.rect(4, 4, 5, 5, AMBER)            # 切屑块
    c.rect(9, 6, 10, 7, AMBER)           # 切屑块
    # 调平脚块
    c.rect(2, 11, 5, 14, "brass")
    c.rect(10, 11, 13, 14, "brass")


# ── bedrock_forge：基岩锻炉 ──────────────────────────────────────────────────
def bf_front(c):
    c.flat(border=True, bevel=False)
    # 大锤砧窗（左）
    c.simple_win(1, 2, 9, 13, rim="brass", cavity="dark")
    c.rect(2, 3, 5, 5, STEEL_HI)         # 大锤头块
    c.rect(2, 9, 5, 11, ORANGE)          # 炽热坯料大块
    c.rect(6, 7, 7, 8, ORANGE)           # 火星块
    c.rect(7, 10, 8, 11, ORANGE)         # 火星块
    # 右侧大应变表
    c.big_dial(12, 5, 2.5, 30, rim="brass", face="dark", needle=ORANGE)
    # 大火口块
    c.box(10, 9, 14, 13, "dark", "brass")
    c.rect(11, 10, 12, 11, ORANGE)


def bf_side(c):
    c.flat(border=True, bevel=False)
    # 大风箱（大矩形 + 2px 粗褶块）
    c.box(1, 2, 8, 12, "body", "edge")
    c.rect(2, 5, 7, 6, "dark")
    c.rect(2, 8, 7, 9, "dark")
    # 粗风管 + 接口法兰
    c.simple_pipe_h(6, 10, 14, c=STEEL_HI, w=3)
    c.rect(8, 5, 9, 9, "brass")


def bf_top(c):
    c.flat(border=True, bevel=False)
    # 两条粗导轨（3px 宽）
    c.rect(1, 1, 3, 14, "brass")
    c.rect(12, 1, 14, 14, "brass")
    # 大锤头（带 1px 描边）
    c.frame(4, 1, 11, 6, "edge")
    c.rect(5, 2, 10, 5, STEEL_HI)
    c.rect(7, 3, 8, 4, "dark")


def bf_back(c):
    c.flat(border=True, bevel=False)
    # 大风机圆
    c.big_dial(5, 8, 4.0, 45, rim="brass", face="dark", needle=ORANGE)
    # 粗烟囱
    c.rect(11, 1, 14, 14, "brass")
    c.rect(12, 2, 13, 3, "dark")


def bf_bottom(c):
    c.flat(border=True, bevel=False)
    # 4 锚栓（2×2）
    c.rect(1, 1, 2, 2, "dark")
    c.rect(13, 1, 14, 2, "dark")
    c.rect(1, 13, 2, 14, "dark")
    c.rect(13, 13, 14, 14, "dark")
    # 大铁砧底座块
    c.rect(3, 3, 12, 12, "brass")


# ── bedrock_foundry：基岩熔铸炉 ──────────────────────────────────────────────
def bd_front(c):
    c.flat(border=True, bevel=False)
    # 大熔流窗（左）：黑曜炉膛 + 3px 粗亮橙白熔流
    c.simple_win(1, 2, 9, 13, rim="brass", cavity="dark")
    c.rect(2, 3, 5, 12, OBS)
    c.rect(6, 3, 8, 12, MELT)
    # 右侧大超高温表
    c.big_dial(12, 5, 2.5, 50, rim="brass", face="dark", needle=MELT)
    # 浇口块
    c.box(10, 9, 14, 13, "brass", "edge")
    c.rect(11, 10, 12, 11, MELT)


def bd_side(c):
    c.flat(border=True, bevel=False)
    # 大冷却水管回路（3px 粗管闭环）
    c.simple_pipe_h(1, 1, 14, c=CYAN, w=3)
    c.simple_pipe_v(1, 1, 14, c=CYAN, w=3)
    c.simple_pipe_h(12, 1, 14, c=CYAN, w=3)
    c.simple_pipe_v(12, 1, 14, c=CYAN, w=3)
    # 阀室凹腔 + 大阀轮圆
    c.rect(4, 4, 11, 11, "dark")
    c.big_dial(7.5, 7.5, 3.2, 45, rim="brass", face="dark", needle=AMBER)


def bd_top(c):
    c.flat(border=True, bevel=False)
    # 大方形加料斗（2px 厚黄铜口沿 + 大料块）
    c.rect(2, 2, 13, 13, "brass")
    c.rect(4, 4, 11, 11, "dark")
    c.rect(7, 7, 8, 8, ORANGE)


def bd_back(c):
    c.flat(border=True, bevel=False)
    # 大排烟囱
    c.rect(2, 1, 6, 13, "edge")
    c.rect(1, 1, 7, 2, "brass")          # 烟囱帽沿
    c.rect(3, 5, 5, 6, "dark")           # 烟口深色块
    # 粗百叶
    c.simple_vent(8, 2, 14, 13, c="dark", gap=1)


def bd_bottom(c):
    c.flat(border=True, bevel=False)
    # 大耐火块（带深色砖缝）
    c.box(1, 2, 7, 13, FIRE, "edge")
    c.rect(2, 7, 6, 8, "dark")
    # 地坑圆
    c.big_dial(11.5, 7.5, 3.0, 0, rim="brass", face="dark", needle="dark")


DESIGNS = {
    "machine_tool": {
        "desc": "铣床/工具机中控台：前铣刀工作台窗+进给表，侧电机圆+皮带罩，顶主轴箱+悬臂，后电气箱门+百叶，底接屑盘+调平脚。",
        "front": mt_front,
        "side": mt_side,
        "top": mt_top,
        "back": mt_back,
        "bottom": mt_bottom,
    },
    "bedrock_forge": {
        "desc": "基岩锻炉中控台：前锤砧窗+火口，侧风箱+风管，顶锤头+双导轨，后风机圆+烟囱，底铁砧底座+4锚栓。",
        "front": bf_front,
        "side": bf_side,
        "top": bf_top,
        "back": bf_back,
        "bottom": bf_bottom,
    },
    "bedrock_foundry": {
        "desc": "基岩熔铸炉中控台：前熔流窗+超高温表，侧冷却水管回路+阀轮，顶方形加料斗，后排烟囱+百叶，底耐火块+地坑圆。",
        "front": bd_front,
        "side": bd_side,
        "top": bd_top,
        "back": bd_back,
        "bottom": bd_bottom,
    },
}
