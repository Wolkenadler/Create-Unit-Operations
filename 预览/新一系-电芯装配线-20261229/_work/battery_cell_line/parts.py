# -*- coding: utf-8 -*-
"""battery_cell_line 电芯装配线 专属特殊件（新一系 · 电芯装配线 2026-12-29）。

4 件签名件（暖瓷白 + 钢灰 + 铜色 / 蓝青识别带，与 v5 暖瓷线同族；每面独立手绘、每面 ≤7 色）：
  oh 涂布烘道罩 Coating Oven Hood —— 长罩体 + 顶部排气集气罩与排气短筒（3 盒）；正面暗烘道口 + 蓝青加热丝
  cl 辊压机 Calender Roll Stand —— 底座 + 上下两根圆辊 + 顶梁（4 盒）；东西端面圆形铜轴心
  wn 卷绕头 Winder Head —— 背板 + 主轴臂 + 铜色卷盘（3 盒）；正面同心卷盘 + 极片舌带
  fh 注液头 Electrolyte Fill Head —— 顶歧管 + 颈管 + 喷嘴 + 滴嘴（4 盒）；蓝青电解液管 + 滴嘴

朝向约定：四件均 facing="4"，规范朝向 :N（正面朝南 = 局部 +Z / south，纹理按绝对坐标投影）。
色板：porcelain / steel / copper / gblue（+ 自定义蓝青 teal 识别带 T/t）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

PAL = kit.PAL
G, F, B2, RECT = kit.G, kit.F, kit.B2, kit.RECT
iron, _hx, ramp_tm = kit.iron, kit._hx, kit.ramp_tm

PO = ramp_tm("porcelain")
ST = ramp_tm("steel")
CO = ramp_tm("copper")

TEAL = {"T": "#3fa7a3", "t": "#2b7c79"}

# 混合色表（底纹 k/l/m 来自各自主色阶；细节只用 2–4 个强调字符，保证每面 ≤7 色）
TM_PO = dict(PO)
TM_PO.update({"p": ST["e"], "q": ST["d"], "r": ST["m"], "s": ST["k"], "w": ST["l"],
              "x": ST["h"], "y": ST["H"]})
TM_PO.update({"c": CO["d"], "C": CO["l"], "D": CO["m"], "h": CO["h"], "H": CO["h"]})
TM_PO.update(TEAL)

TM_ST = dict(ST)
TM_ST.update({"p": ST["e"], "q": ST["d"], "r": ST["m"], "s": ST["k"], "w": ST["l"],
              "x": ST["h"], "y": ST["H"]})
TM_ST.update({"c": CO["d"], "C": CO["l"], "D": CO["m"], "h": CO["h"], "H": CO["h"]})
TM_ST.update(TEAL)

TM_CO = dict(CO)
TM_CO.update({"p": ST["e"], "q": ST["d"], "r": ST["m"], "s": ST["k"], "w": ST["l"],
              "x": ST["h"], "y": ST["H"], "k": CO["m"], "l": CO["l"], "m": CO["d"],
              "d": CO["e"], "e": CO["d"], "h": CO["h"], "H": CO["h"],
              "c": CO["d"], "C": CO["l"], "D": CO["m"]})
TM_CO.update(TEAL)


def frame(g):
    """外框（只用底纹色阶 m/k，不引入新色）。"""
    RECT(g, 0, 0, 15, 15, "m")
    RECT(g, 1, 1, 14, 14, "k")
    return g


# ═══════════════════════════════════════════════════════════════════════════
# oh 涂布烘道罩（3 盒）
#   (0,0,0)-(16,11,16)  罩体（满格贴底/左右/前后）
#   (2,11,2)-(14,14,14) 顶部排气集气罩
#   (5,14,5)-(11,16,11) 排气短筒（贴顶 y=16）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_oh(_fin=None):
    out = {}

    # 北（背面）：排气格栅 + 铜加热带 + 蓝青加热管
    g = iron(hi=False)
    frame(g)
    for r in (3, 5, 7):
        F(g, 3, 12, r, r, "q")
        F(g, 3, 12, r + 1, r + 1, "w")
        for c in range(3, 13, 2):
            F(g, c, c, r, r, "k")
    F(g, 2, 13, 10, 11, "w")
    F(g, 2, 13, 12, 12, "D")
    F(g, 2, 13, 9, 9, "T")
    out["north"] = _hx(g, TM_PO)

    # 南（正面）：暗烘道口 + 蓝青加热丝 + 铜热风条
    g = iron(hi=False)
    frame(g)
    RECT(g, 3, 9, 12, 14, "w")
    F(g, 3, 12, 9, 9, "q")
    F(g, 4, 11, 10, 10, "T")
    F(g, 4, 11, 12, 12, "T")
    F(g, 3, 12, 13, 13, "q")
    F(g, 4, 11, 5, 5, "D")
    F(g, 2, 13, 6, 7, "T")
    F(g, 2, 13, 7, 7, "q")
    out["south"] = _hx(g, TM_PO)

    # 东：暖瓷侧板 + 钢竖缝 + 铜热风管（竖）
    g = iron(hi=False)
    frame(g)
    F(g, 7, 7, 2, 13, "w")
    F(g, 8, 8, 2, 13, "q")
    F(g, 11, 12, 2, 13, "C")
    F(g, 13, 13, 2, 13, "D")
    for r in (3, 7, 11):
        B2(g, (3, 4), (r, r + 1), "q")
    out["east"] = _hx(g, TM_PO)

    # 西：暖瓷侧板 + 蓝青液位观察条 + 检修百叶
    g = iron(hi=False)
    frame(g)
    F(g, 3, 5, 3, 12, "t")
    F(g, 4, 5, 4, 11, "T")
    F(g, 3, 3, 3, 12, "w")
    for r in (3, 5, 7, 9):
        F(g, 9, 13, r, r, "q")
        F(g, 9, 13, r + 1, r + 1, "w")
    out["west"] = _hx(g, TM_PO)

    # 顶：钢排气格栅 + 铜边条
    g = iron(hi=False)
    frame(g)
    RECT(g, 2, 2, 13, 13, "w")
    for r in range(2, 14, 3):
        F(g, 2, 13, r, r, "q")
        for c in range(2, 14, 2):
            F(g, c, c + 1, r, r, "q")
    F(g, 0, 15, 0, 0, "D")
    F(g, 0, 15, 15, 15, "D")
    F(g, 7, 8, 0, 15, "w")
    out["up"] = _hx(g, TM_PO)

    # 底：暗烘道底面 + 蓝青加热管 + 钢托梁
    g = iron(hi=False)
    frame(g)
    F(g, 3, 12, 4, 5, "w")
    F(g, 3, 12, 4, 4, "T")
    F(g, 3, 12, 10, 11, "w")
    F(g, 3, 12, 10, 10, "T")
    for c in (2, 13):
        F(g, c, c, 2, 13, "q")
    out["down"] = _hx(g, TM_PO)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# cl 辊压机（4 盒）
#   (0,0,0)-(16,4,16)    底座
#   (0,4,4)-(16,9,12)    下辊（沿 X 贯通）
#   (0,9,4)-(16,14,12)   上辊（沿 X 贯通）
#   (0,14,0)-(16,16,16)  顶梁
# ═══════════════════════════════════════════════════════════════════════════
def _tex_cl(_fin=None):
    out = {}

    def roll_side(upper):
        g = iron(hi=False)
        frame(g)
        F(g, 2, 13, 12, 13, "p")
        F(g, 2, 13, 14, 14, "q")
        for c in (2, 5, 8, 11, 13):
            F(g, c, c, 13, 13, "w")
        F(g, 0, 15, 0, 0, "w")
        r0, r1 = (7, 11) if not upper else (2, 6)
        for r in range(r0, r1 + 1):
            t = r - r0
            n = r1 - r0
            if t == 0:
                ch = "w"
            elif t <= n // 2:
                ch = "s"
            elif t < n:
                ch = "q"
            else:
                ch = "p"
            F(g, 0, 15, r, r, ch)
        F(g, 0, 1, r0 + 1, r1 - 1, "D")
        F(g, 0, 0, r0 + 2, r1 - 2, "C")
        F(g, 14, 15, r0 + 1, r1 - 1, "D")
        F(g, 15, 15, r0 + 2, r1 - 2, "C")
        for c in (4, 8, 12):
            F(g, c, c, r0 + 1, r1 - 1, "p")
        return g

    out["north"] = _hx(roll_side(False), TM_ST)
    out["south"] = _hx(roll_side(True), TM_ST)

    # 东：两辊圆形端面（铜轴心 + 钢辊环）
    g = iron(hi=False)
    frame(g)
    F(g, 0, 15, 0, 0, "w")
    F(g, 0, 15, 15, 15, "p")
    for cy in (9, 4):
        for r in range(cy - 3, cy + 3):
            for c in range(5, 12):
                dx, dy = c - 8, r - cy
                d2 = dx * dx + dy * dy
                if d2 <= 10:
                    g[r][c] = "C" if d2 <= 2 else ("D" if d2 <= 5 else ("s" if dx < 0 else "q"))
    B2(g, (10, 11), (1, 2), "w")
    out["east"] = _hx(g, TM_ST)

    # 西：另一侧圆形端面（反向受光 + 铜轴心键槽）
    g = iron(hi=False)
    frame(g)
    F(g, 0, 15, 0, 0, "w")
    F(g, 0, 15, 15, 15, "p")
    for cy in (9, 4):
        for r in range(cy - 3, cy + 3):
            for c in range(5, 12):
                dx, dy = c - 8, r - cy
                d2 = dx * dx + dy * dy
                if d2 <= 10:
                    g[r][c] = "C" if d2 <= 2 else ("D" if d2 <= 5 else ("s" if dx > 0 else "q"))
    F(g, 7, 9, 8, 9, "C")
    F(g, 8, 8, 7, 10, "D")
    out["west"] = _hx(g, TM_ST)

    # 顶：顶梁钢面 + 中央铜调节手轮
    g = iron(hi=False)
    frame(g)
    RECT(g, 4, 4, 11, 11, "q")
    F(g, 5, 10, 5, 10, "w")
    RECT(g, 4, 4, 11, 11, "D")
    F(g, 7, 8, 5, 10, "C")
    F(g, 5, 10, 7, 8, "C")
    F(g, 7, 8, 7, 8, "D")
    for c in (2, 13):
        B2(g, (c, c), (2, 3), "w")
        B2(g, (c, c), (12, 13), "w")
    out["up"] = _hx(g, TM_ST)

    # 底：底座底面（安装螺栓 + 排线槽）
    g = iron(hi=False)
    frame(g)
    F(g, 3, 12, 6, 9, "w")
    F(g, 4, 11, 7, 8, "q")
    for (c, r) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        B2(g, (c, c + 1 if c < 8 else c - 1), (r, r + 1 if r < 8 else r - 1), "w")
    out["down"] = _hx(g, TM_ST)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# wn 卷绕头（3 盒）
#   (0,0,0)-(16,16,4)    背板（贴底/左右/顶/后）
#   (3,3,4)-(13,13,10)   主轴臂
#   (1,1,10)-(15,15,16)  铜色卷盘（正面朝南 z=16）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_wn(_fin=None):
    out = {}

    # 北（背板）：暖瓷 + 钢框 + 铜电缆接口
    g = iron(hi=False)
    frame(g)
    RECT(g, 5, 5, 10, 10, "q")
    F(g, 6, 9, 6, 9, "w")
    F(g, 7, 8, 7, 8, "D")
    F(g, 3, 12, 2, 2, "q")
    for c in (3, 12):
        F(g, c, c, 3, 12, "q")
    out["north"] = _hx(g, TM_PO)

    # 南（卷盘正面）：铜色同心卷盘 + 蓝青极片舌带 + 中心轴头
    g = iron(hi=False)
    frame(g)
    RECT(g, 2, 2, 13, 13, "k")
    F(g, 2, 13, 2, 2, "l")
    F(g, 2, 13, 3, 3, "m")
    for r in range(4, 12):
        for c in range(4, 12):
            dx, dy = c - 7.5, r - 7.5
            d = abs(dx) + abs(dy)
            if d < 2.0:
                g[r][c] = "m"
            elif d < 4.0:
                g[r][c] = "l" if (int(dx) + int(dy)) % 2 == 0 else "k"
            elif d < 6.0:
                g[r][c] = "k" if (int(dx) - int(dy)) % 2 == 0 else "m"
            else:
                g[r][c] = "m"
    F(g, 10, 13, 5, 6, "T")
    F(g, 11, 13, 6, 6, "w")
    B2(g, (7, 8), (6, 9), "l")
    B2(g, (7, 8), (7, 8), "k")
    out["south"] = _hx(g, TM_CO)

    # 东（侧视）：背板 + 主轴臂 + 卷盘侧面 + 极片舌带
    ge = iron(hi=False)
    frame(ge)
    F(ge, 0, 3, 2, 13, "q")
    F(ge, 0, 0, 2, 13, "w")
    F(ge, 4, 9, 5, 10, "q")
    F(ge, 4, 9, 5, 5, "w")
    F(ge, 4, 9, 10, 10, "w")
    F(ge, 10, 15, 2, 13, "D")
    F(ge, 10, 10, 2, 13, "w")
    F(ge, 15, 15, 2, 13, "q")
    F(ge, 11, 14, 5, 6, "T")
    F(ge, 11, 14, 6, 6, "T")
    out["east"] = _hx(ge, TM_PO)

    # 西（侧视，独立构图）：钢安装支架 + 铜驱动带 + 蓝青检修窗
    gw = iron(hi=False)
    frame(gw)
    F(gw, 12, 15, 2, 13, "q")
    F(gw, 15, 15, 2, 13, "p")
    F(gw, 6, 11, 5, 10, "q")
    F(gw, 6, 11, 5, 5, "p")
    F(gw, 6, 11, 10, 10, "w")
    F(gw, 0, 5, 2, 13, "q")
    F(gw, 5, 5, 2, 13, "w")
    F(gw, 0, 0, 2, 13, "w")
    F(gw, 2, 4, 6, 9, "T")
    F(gw, 3, 3, 7, 8, "T")
    out["west"] = _hx(gw, TM_PO)

    # 顶：背板顶沿 + 轴臂顶 + 卷盘顶弧
    g = iron(hi=False)
    frame(g)
    F(g, 0, 3, 2, 13, "q")
    F(g, 4, 9, 6, 9, "w")
    F(g, 10, 15, 1, 14, "D")
    F(g, 10, 15, 1, 1, "w")
    F(g, 10, 15, 14, 14, "q")
    F(g, 11, 14, 7, 8, "D")
    out["up"] = _hx(g, TM_PO)

    # 底：背板底沿 + 轴臂底 + 卷盘底弧
    g = iron(hi=False)
    frame(g)
    F(g, 0, 3, 2, 13, "q")
    F(g, 4, 9, 6, 9, "w")
    F(g, 10, 15, 1, 14, "D")
    F(g, 10, 15, 1, 1, "w")
    F(g, 10, 15, 14, 14, "q")
    for c in (2, 5, 8, 11, 14):
        F(g, c, c, 6, 9, "q")
    out["down"] = _hx(g, TM_PO)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# fh 注液头（4 盒）
#   (1,12,2)-(15,16,14)  顶歧管（贴顶 y=16）
#   (4,6,5)-(12,12,11)   颈管
#   (6,2,6)-(10,6,10)    喷嘴（收口）
#   (7,0,7)-(9,2,9)      滴嘴（贴底 y=0）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_fh(_fin=None):
    out = {}

    def front(back=False):
        g = iron(hi=False)
        frame(g)
        F(g, 1, 14, 0, 3, "w")
        F(g, 1, 14, 0, 0, "q")
        F(g, 3, 12, 1, 2, "T" if not back else "t")
        F(g, 3, 12, 2, 2, "q")
        for c in (2, 13):
            B2(g, (c, c), (2, 3), "w")
        F(g, 4, 11, 4, 9, "w")
        F(g, 4, 11, 9, 9, "q")
        F(g, 6, 9, 5, 8, "T" if not back else "t")
        F(g, 7, 8, 5, 8, "T" if not back else "t")
        for i, r in enumerate(range(10, 14)):
            c0 = 6 + (i // 2)
            c1 = 9 - (i // 2)
            F(g, c0, c1, r, r, "T" if i < 2 else "t")
        F(g, 5, 10, 10, 10, "q")
        F(g, 5, 10, 13, 13, "q")
        F(g, 7, 8, 14, 15, "T")
        F(g, 7, 7, 15, 15, "t")
        return g

    out["north"] = _hx(front(True), TM_PO)
    out["south"] = _hx(front(False), TM_PO)

    # 东（独立构图）：铜进液弯头 + 蓝青喷嘴
    ge = iron(hi=False)
    frame(ge)
    F(ge, 2, 13, 0, 3, "w")
    F(ge, 2, 13, 0, 0, "D")
    F(ge, 4, 7, 1, 2, "D")
    F(ge, 4, 4, 1, 2, "C")
    F(ge, 5, 10, 4, 9, "w")
    F(ge, 5, 10, 9, 9, "D")
    F(ge, 7, 8, 5, 8, "D")
    F(ge, 6, 9, 10, 11, "T")
    F(ge, 7, 8, 12, 15, "T")
    out["east"] = _hx(ge, TM_PO)

    # 西（独立构图）：钢安装支架 + 蓝青喷嘴
    gw = iron(hi=False)
    frame(gw)
    F(gw, 2, 13, 0, 3, "w")
    F(gw, 2, 13, 0, 0, "q")
    F(gw, 2, 4, 4, 9, "w")
    F(gw, 3, 3, 5, 8, "q")
    F(gw, 5, 10, 4, 9, "q")
    F(gw, 5, 10, 9, 9, "w")
    F(gw, 8, 9, 5, 8, "w")
    F(gw, 6, 9, 10, 11, "T")
    F(gw, 7, 8, 12, 15, "T")
    out["west"] = _hx(gw, TM_PO)

    # 顶：歧管顶面（钢盖 + 进液口 + 螺栓）
    g = iron(hi=False)
    frame(g)
    F(g, 2, 13, 2, 13, "w")
    RECT(g, 5, 5, 10, 10, "q")
    F(g, 6, 9, 6, 9, "T")
    F(g, 7, 8, 7, 8, "D")
    for (c, r) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        B2(g, (c, c), (r, r), "w")
    F(g, 0, 15, 0, 0, "D")
    out["up"] = _hx(g, TM_PO)

    # 底：滴嘴底面（蓝青滴孔 + 钢托）
    g = iron(hi=False)
    frame(g)
    F(g, 5, 10, 5, 10, "q")
    F(g, 6, 9, 6, 9, "T")
    F(g, 7, 8, 7, 8, "w")
    out["down"] = _hx(g, TM_PO)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# SPECIAL 表
# ═══════════════════════════════════════════════════════════════════════════
SPECIAL = [
    dict(pid="bcl_oven_hood", token="oh", zh="涂布烘道罩", en="Coating Oven Hood", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 11, 16), (2, 11, 2, 14, 14, 14), (5, 14, 5, 11, 16, 11)],
         desc="涂布烘道罩：暖瓷长罩体 + 顶部排气集气罩与排气短筒；"
              "正面暗烘道口 + 蓝青加热丝 + 铜热风条，背面排气格栅，东西侧铜热风管 / 蓝青液位条，"
              "顶面钢排气格栅 + 铜边条，底面两条蓝青加热管。",
         tex=_tex_oh),
    dict(pid="bcl_calender", token="cl", zh="辊压机", en="Calender Roll Stand", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 4, 16), (0, 4, 4, 16, 9, 12), (0, 9, 4, 16, 14, 12),
                (0, 14, 0, 16, 16, 16)],
         desc="辊压机：底座 + 上下两根沿 X 贯通的钢辊 + 顶梁；南北面为两根圆辊的水平圆柱明暗 + 铜轴心端头，"
              "东西端面为圆形辊端（钢辊环 + 铜轴心 + 键槽），顶面中央铜调节手轮，底面安装螺栓。",
         tex=_tex_cl),
    dict(pid="bcl_winder", token="wn", zh="卷绕头", en="Winder Head", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 16, 4), (3, 3, 4, 13, 13, 10), (1, 1, 10, 15, 15, 16)],
         desc="卷绕头：暖瓷背板 + 钢主轴臂 + 正面铜色卷盘；背面铜电缆接口，"
              "正面同心卷绕层（铜/暗铜交替）+ 蓝青极片舌带 + 中心轴头，东西侧视背板/轴臂/卷盘，顶底铜盘弧边。",
         tex=_tex_wn),
    dict(pid="bcl_fill_head", token="fh", zh="注液头", en="Electrolyte Fill Head", facing="4",
         conn={}, border_pal="steel",
         boxes=[(1, 12, 2, 15, 16, 14), (4, 6, 5, 12, 12, 11), (6, 2, 6, 10, 6, 10),
                (7, 0, 7, 9, 2, 9)],
         desc="注液头：顶歧管 + 颈管 + 收口喷嘴 + 滴嘴；暖瓷 + 钢灰框 + 蓝青电解液管/滴嘴，"
              "顶面钢盖进液口 + 螺栓，东侧铜进液弯头，底面蓝青滴孔。",
         tex=_tex_fh),
]

if __name__ == "__main__":
    for p in SPECIAL:
        r = p["tex"](None)
        for f, gg in r.items():
            cols = {c for row in gg for c in row}
            print("%s/%s: colors=%d" % (p["pid"], f, len(cols)))
