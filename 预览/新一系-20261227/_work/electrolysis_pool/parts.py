# -*- coding: utf-8 -*-
"""electrolysis_pool 专属特殊件（新一系 · 第三轮修订 2026-12-27）。

3 件签名件（每件 4–5 盒、最短边 ≥ 2px）：
  epc 电解精炼槽 Electrolysis Cell   : 厚槽底 + 南北槽壁 + 液面 + 中央电极座（5 盒）
  eph 集气罩 Gas Collector Hood      : 宽裙边 + 方罩体 + 阶梯肩 + 窄颈口（4 盒）
  epr 整流柜 Rectifier Cabinet       : 撬座 + 柜体 + 面板 + 顶盖 + 侧散热片（5 盒）

第三轮口径：graphite 冷蓝灰 ramp + kit.iron 底纹（大色块），每面 3–5 色；
电解液用低饱和冷蓝（gblue k / m，不用高光 h）；铜只留整流柜表盘 2×2 指针一处（导流/测量功能）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit

PAL = kit.PAL
F, B2, RECT, G = kit.F, kit.B2, kit.RECT, kit.G
GBLUE = PAL["gblue"]

TM = kit.ramp_tm("graphite")
TM["L"] = GBLUE["k"]    # 低饱和冷蓝电解液（基色）
TM["q"] = GBLUE["m"]    # 深一档波纹
TM["c"] = PAL["copper"]["m"]   # 表盘细铜指针（仅 epr 正面 2×2）


# ── epc 电解精炼槽 ─────────────────────────────────────────────────────────
def _tex_cell(fin=None):
    out = {}

    # 北（连纹 x）：槽壁外侧 —— 槽底结构缝 + 两道竖向加强筋
    g = kit.iron()                      # k/l, m, h
    F(g, 0, 15, 11, 11, "d")
    F(g, 2, 3, 5, 10, "d")
    F(g, 12, 13, 5, 10, "d")
    out["north"] = kit._hx(g, TM)

    # 南（连纹 x）：正面槽壁 —— 大块内凹面板 + 槽沿高光
    g = kit.iron()
    F(g, 3, 12, 5, 10, "d")
    F(g, 0, 15, 12, 12, "h")
    out["south"] = kit._hx(g, TM)

    # 东（连纹 x）：端截面 —— 槽内液面 + 槽沿
    g = kit.iron(hi=False)              # k/l, m（2 色）
    F(g, 2, 13, 8, 12, "L")
    F(g, 2, 13, 8, 8, "q")
    out["east"] = kit._hx(g, TM)

    # 西（连纹 x）：端截面（第三轮重画，保留独立手绘）—— 上沿压条 + 低位液窗 + 刻度块
    g = kit.iron(hi=False)
    F(g, 0, 15, 4, 4, "m")
    F(g, 4, 11, 8, 12, "L")
    F(g, 4, 11, 8, 8, "q")
    F(g, 12, 13, 6, 9, "m")
    out["west"] = kit._hx(g, TM)

    # 顶（连纹 xy）：冷蓝液面 + 波纹块 + 中央电极座（6×6 座圈 + 4×4 电极口）
    g = G("L")
    B2(g, (2, 3), (3, 4), "q")
    B2(g, (11, 12), (10, 11), "q")
    B2(g, (12, 13), (3, 4), "q")
    B2(g, (2, 3), (10, 11), "q")
    F(g, 5, 10, 5, 10, "m")
    F(g, 6, 9, 6, 9, "h")
    out["up"] = kit._hx(g, TM)

    # 底：安装底面 —— 方形安装框 + 中央垫块（无黄铜）
    g = kit.iron()
    RECT(g, 2, 2, 13, 13, "d")
    F(g, 6, 9, 6, 9, "m")
    B2(g, (7, 8), (7, 8), "h")
    out["down"] = kit._hx(g, TM)
    return out


# ── eph 集气罩（宽裙边 → 方罩体 → 阶梯肩 → 窄颈口）──────────────────────────
def _tex_hood(fin=None):
    out = {}

    # 北：集气颈端面 + 罩裙北檐
    g = kit.iron()
    F(g, 5, 10, 3, 6, "d")
    F(g, 0, 15, 12, 12, "d")
    out["north"] = kit._hx(g, TM)

    # 南：罩体正面 —— 中段检修盖板 + 上段罩 + 裙檐
    g = kit.iron()
    F(g, 3, 12, 8, 11, "d")
    F(g, 5, 10, 4, 6, "d")
    F(g, 0, 15, 13, 13, "h")
    out["south"] = kit._hx(g, TM)

    # 东：阶梯侧面（横向折线）+ 取样短嘴
    g = kit.iron()
    F(g, 2, 13, 5, 6, "d")
    F(g, 13, 15, 7, 9, "m")
    F(g, 0, 15, 12, 12, "h")
    out["east"] = kit._hx(g, TM)

    # 西：三道竖向压筋 + 裙檐
    g = kit.iron()
    F(g, 3, 4, 5, 11, "d")
    F(g, 7, 8, 5, 11, "d")
    F(g, 11, 12, 5, 11, "d")
    F(g, 0, 15, 12, 12, "h")
    out["west"] = kit._hx(g, TM)

    # 顶：阶梯同心方环（裙边 → 罩体 → 肩 → 颈口）
    g = kit.iron(hi=False)
    F(g, 1, 14, 0, 15, "h")
    F(g, 3, 12, 2, 13, "m")
    F(g, 5, 10, 4, 11, "d")
    F(g, 7, 8, 6, 9, "e")
    out["up"] = kit._hx(g, TM)

    # 底：进气喇叭口（外沿 + 暗喉口）
    g = kit.iron(hi=False)
    F(g, 2, 13, 2, 13, "d")
    F(g, 5, 10, 5, 10, "e")
    out["down"] = kit._hx(g, TM)
    return out


# ── epr 整流柜（撬座 + 柜体 + 面板 + 顶盖 + 侧散热片）───────────────────────
def _tex_rect(fin=None):
    out = {}

    # 北（正面）：内凹面板 + 电流表盘（4×3）+ 2×2 铜指针
    g = kit.iron()
    F(g, 3, 12, 4, 11, "d")
    F(g, 5, 8, 6, 8, "h")
    B2(g, (6, 7), (6, 7), "c")
    out["north"] = kit._hx(g, TM)

    # 南（背面）：散热格栅（三道横向暗槽）
    g = kit.iron()
    F(g, 3, 12, 5, 6, "d")
    F(g, 3, 12, 8, 9, "d")
    F(g, 3, 12, 11, 12, "d")
    out["south"] = kit._hx(g, TM)

    # 东（内侧检修门）：门框 + 内凹门板
    g = kit.iron()
    RECT(g, 4, 5, 11, 10, "d")
    F(g, 6, 9, 7, 8, "m")
    out["east"] = kit._hx(g, TM)

    # 西（外侧散热面）：四片竖向散热片
    g = kit.iron(hi=False)
    F(g, 3, 4, 4, 12, "d")
    F(g, 6, 7, 4, 12, "d")
    F(g, 9, 10, 4, 12, "d")
    F(g, 12, 13, 4, 12, "d")
    out["west"] = kit._hx(g, TM)

    # 顶：风扇护网（方框 + 十字格栅）
    g = kit.iron(hi=False)
    RECT(g, 2, 2, 13, 13, "d")
    F(g, 7, 8, 3, 12, "d")
    F(g, 3, 12, 7, 8, "d")
    out["up"] = kit._hx(g, TM)

    # 底：撬座底面（四只地脚垫块 + 中央垫块）
    g = kit.iron()
    F(g, 2, 4, 2, 4, "d")
    F(g, 11, 13, 2, 4, "d")
    F(g, 2, 4, 11, 13, "d")
    F(g, 11, 13, 11, 13, "d")
    F(g, 6, 9, 6, 9, "d")
    out["down"] = kit._hx(g, TM)
    return out


SPECIAL = [
    dict(pid="ep_cell", token="epc", zh="电解精炼槽", en="Electrolysis Cell", facing="4",
         conn={"north": "x", "south": "x", "east": "x", "west": "x", "up": "xy"},
         border_pal="graphite",
         boxes=[
             (0, 4, 3, 16, 12, 13),
             (0, 0, 0, 16, 4, 16),
             (0, 4, 0, 16, 14, 3),
             (0, 4, 13, 16, 14, 16),
             (6, 12, 6, 10, 16, 10),
         ],
         desc="厚槽底 + 3px 南北槽壁（并排连纹成大池，东西端由相邻储液口/整流柜封口）+ 冷蓝电解液（液面 y=12、槽沿 y=14）+ 中央电极座柱（贯通到顶，石墨电极由此插入）。",
         tex=_tex_cell),
    dict(pid="ep_hood", token="eph", zh="集气罩", en="Gas Collector Hood", facing="4",
         conn={}, border_pal="graphite",
         boxes=[(0, 0, 0, 16, 4, 16),
                (2, 4, 2, 14, 10, 14),
                (4, 10, 4, 12, 13, 12),
                (5, 13, 5, 11, 16, 11)],
         desc="宽裙边 → 方罩体 → 阶梯肩 → 窄颈口的石墨集气罩：下口罩住槽面析出的气体，导气罩与西侧 GAS 标准气体口连通；全件石墨色大块，无金饰。",
         tex=_tex_hood),
    dict(pid="ep_rect", token="epr", zh="整流柜", en="Rectifier Cabinet", facing="4",
         conn={"north": "x", "south": "x", "east": "x", "west": "x"},
         border_pal="graphite",
         boxes=[
             (1, 3, 2, 15, 14, 14),
             (0, 0, 0, 16, 3, 16),
             (2, 14, 1, 14, 16, 13),
             (0, 4, 3, 1, 13, 13),
             (3, 4, 0, 13, 12, 2),
         ],
         desc="电解直流电源柜：撬座 + 内收柜体 + 前凸面板（电流表盘 + 2×2 铜指针）+ 顶盖 + 东侧散热片；叠放成单柱整流柜。",
         tex=_tex_rect),
]
