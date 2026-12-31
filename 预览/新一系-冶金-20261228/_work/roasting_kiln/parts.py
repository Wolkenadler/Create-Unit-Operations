# -*- coding: utf-8 -*-
"""roasting_kiln「焙烧回转窑 / Roasting Kiln」专属特殊件（2026-12-28 · 新一系）
  kb 回转筒体 / Rotary Shell  —— 卧式长筒：12px 八边形截面，沿 X 三格连纹成整段窑筒（石墨蓝灰）
  kr 滚圈     / Riding Ring   —— 套在窑筒两端的 16px 方形倒角钢滚圈（比筒身大一圈，落在托轮立柱上）
  kf 进料罩   / Feed Hood     —— 窑尾进料罩：罩壳 + 顶部进料口 + 端部清料门（料斗 ld 压在其上）
  kh 燃烧罩   / Burner Hood   —— 窑头燃烧罩：罩壳 + 端部燃烧器（火砖环 + 焰心）+ 侧面小观察口
配色：筒体/罩壳 = 石墨蓝灰 graphite；滚圈 = 钢灰 steel；热橙只作燃烧器焰心与侧面观察孔（2 号暗橙）；
      砖色只作燃烧器火砖环；无黄铜饰条。每面 3–5 色、大色块。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

PAL = kit.PAL
F, B2, RECT, G, iron = kit.F, kit.B2, kit.RECT, kit.G, kit.iron


# ═══════════════════════════════════════════════════════════════════════════
# kb 回转筒体：5 条 y 向台阶叠出 12px 八边形截面长筒（x 0..16 贯通）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_kb(_=None):
    tm = kit.ramp_tm("graphite")
    out = {}

    # 北（背侧 · 连纹 x）：顶部受光 h 带 + 腹部斑驳 + 底部 d 阴影带
    g = iron(hi=True)
    F(g, 0, 15, 2, 3, "h")
    F(g, 0, 15, 10, 10, "m")
    F(g, 0, 15, 11, 13, "d")
    out["north"] = kit._hx(g, tm)

    # 南（正面 · 连纹 x）：顶部 h 受光带 + 中段 2px 焊缝暗带 + 下腹 m 中间调 + 底部 d 阴影带
    g = iron(hi=True)
    F(g, 0, 15, 2, 3, "h")
    F(g, 0, 15, 7, 8, "d")
    F(g, 0, 15, 9, 10, "m")
    F(g, 0, 15, 11, 13, "d")
    out["south"] = kit._hx(g, tm)

    # 顶面（连纹 x）：北肩 m + 中央 4px h 高光冠 + 南肩 d 阴影
    g = iron(hi=True)
    F(g, 0, 15, 2, 3, "m")
    F(g, 0, 15, 6, 9, "h")
    F(g, 0, 15, 12, 13, "d")
    out["up"] = kit._hx(g, tm)

    # 底面（连纹 x）：背光面，暗带 + 斑驳
    g = iron(swap=True, hi=False)
    F(g, 0, 15, 2, 3, "d")
    F(g, 0, 15, 12, 13, "d")
    out["down"] = kit._hx(g, tm)

    # 东 / 西端面（夹在滚圈里，不可见；仍各自手绘）：筒节环缝面
    g = iron(hi=False)
    RECT(g, 3, 3, 12, 12, "d")
    F(g, 6, 9, 6, 9, "h")
    out["east"] = kit._hx(g, tm)

    g = iron(swap=True, hi=False)
    RECT(g, 2, 2, 13, 13, "d")
    F(g, 5, 10, 5, 10, "h")
    F(g, 7, 8, 4, 11, "d")
    F(g, 4, 11, 7, 8, "d")
    out["west"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# kr 滚圈：3 条 y 向台阶 = 16px 方形倒角钢箍（x 0..16 贯通）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_kr(_=None):
    tm = kit.ramp_tm("steel")
    out = {}

    # 南（正面）：上下唇亮暗 + 中央 2px 滚压缝
    g = iron(hi=True)
    F(g, 0, 15, 0, 1, "h")
    F(g, 0, 15, 14, 15, "d")
    F(g, 7, 8, 3, 12, "d")
    out["south"] = kit._hx(g, tm)

    # 北（背面）：上下唇 + 两道托轮接触暗带（左右两条 2px 竖带）
    g = iron(hi=True, swap=True)
    F(g, 0, 15, 0, 1, "h")
    F(g, 0, 15, 14, 15, "d")
    F(g, 3, 4, 4, 11, "d")
    F(g, 11, 12, 4, 11, "d")
    out["north"] = kit._hx(g, tm)

    # 顶面：前后倒角阴影 + 亮冠 + 中央 4×4 油堵
    g = iron(hi=True)
    F(g, 0, 15, 0, 1, "d")
    F(g, 0, 15, 2, 3, "h")
    F(g, 0, 15, 14, 15, "d")
    F(g, 6, 9, 6, 9, "d")
    out["up"] = kit._hx(g, tm)

    # 底面：与立柱顶法兰接触的鞍座暗块
    g = iron(swap=True, hi=False)
    F(g, 2, 13, 5, 10, "d")
    out["down"] = kit._hx(g, tm)

    # 东 / 西（贴邻筒体，不可见；各自手绘）：法兰端面
    g = iron(hi=False)
    RECT(g, 2, 2, 13, 13, "d")
    F(g, 6, 9, 6, 9, "h")
    out["east"] = kit._hx(g, tm)

    g = iron(swap=True, hi=False)
    F(g, 4, 11, 1, 2, "d")
    F(g, 4, 11, 13, 14, "d")
    F(g, 7, 8, 3, 12, "h")
    out["west"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# kf 进料罩（窑尾/西端）：罩壳 (2,0,2)-(16,12,14) + 罩顶 (1,12,1)-(15,16,15)
#                          + 西端清料门 (0,3,4)-(2,10,12)
# ═══════════════════════════════════════════════════════════════════════════
def _tex_kf(_=None):
    tm = kit.ramp_tm("graphite")
    out = {}

    # 南（正面）：罩檐亮唇 + 阴影线 + 大检修门（e 门框 + d 门板 + 2×2 把手）+ 底裙
    g = iron(hi=True)
    F(g, 0, 15, 0, 1, "h")
    F(g, 0, 15, 2, 2, "d")
    F(g, 0, 15, 13, 15, "d")
    F(g, 3, 12, 4, 11, "e")
    F(g, 4, 11, 5, 10, "d")
    F(g, 7, 8, 7, 8, "h")
    out["south"] = kit._hx(g, tm)

    # 北（背面）：罩檐 + 暗色出烟口方块
    g = iron(hi=True)
    F(g, 0, 15, 0, 1, "h")
    F(g, 0, 15, 2, 2, "d")
    F(g, 0, 15, 13, 15, "d")
    F(g, 4, 11, 4, 11, "d")
    F(g, 5, 10, 5, 10, "e")
    out["north"] = kit._hx(g, tm)

    # 顶面：罩顶板 + 进料口方环（料斗 ld 的喉口正压在中央）
    g = iron(hi=True)
    F(g, 1, 14, 1, 2, "h")
    F(g, 0, 15, 14, 15, "d")
    F(g, 4, 11, 4, 5, "d")
    F(g, 4, 11, 10, 11, "d")
    F(g, 4, 5, 6, 9, "d")
    F(g, 10, 11, 6, 9, "d")
    F(g, 6, 9, 6, 9, "e")
    out["up"] = kit._hx(g, tm)

    # 底面：安装底框（两道横梁 + 一道纵梁）
    g = iron(swap=True, hi=False)
    F(g, 0, 15, 3, 4, "d")
    F(g, 0, 15, 11, 12, "d")
    F(g, 7, 8, 0, 15, "d")
    out["down"] = kit._hx(g, tm)

    # 西（窑尾外端面）：罩檐 + 清料门（e 门框 + m 门板 + 2×2 把手）
    g = iron(hi=True)
    F(g, 1, 14, 0, 1, "h")
    F(g, 1, 14, 3, 3, "d")
    F(g, 4, 11, 6, 13, "e")
    F(g, 5, 10, 7, 12, "m")
    F(g, 7, 8, 9, 10, "h")
    out["west"] = kit._hx(g, tm)

    # 东（贴邻筒体，不可见）：端面环缝
    g = iron(hi=False)
    RECT(g, 3, 3, 12, 12, "d")
    F(g, 6, 9, 6, 9, "h")
    out["east"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# kh 燃烧罩（窑头/东端）：罩壳 (0,0,2)-(13,13,14) + 罩顶 (0,13,1)-(16,16,15)
#                          + 端部燃烧器 (13,0,3)-(16,13,13)
# ═══════════════════════════════════════════════════════════════════════════
def _tex_kh(_=None):
    tm = kit.ramp_tm("graphite")
    tm_b = kit.ramp_tm("graphite", **{"K": PAL["brick"]["m"]})   # 火砖环：#96583a 闷砖红（与暗橙焰心拉开）
    out = {}

    # 南（正面）：罩檐 + 底裙 + 侧面小观察口（d 凹框 + 2×3 暗橙焰缝）
    g = iron(hi=True)
    F(g, 0, 15, 0, 1, "h")
    F(g, 0, 15, 2, 2, "d")
    F(g, 0, 15, 13, 15, "d")
    F(g, 7, 12, 5, 9, "d")
    F(g, 9, 10, 6, 8, "2")
    out["south"] = kit._hx(g, tm)

    # 东（窑头外端面 · 燃烧器）：罩檐 + 燃烧器安装板 + 火砖方环 + 2×2 焰心
    g = iron(hi=False)
    F(g, 1, 14, 2, 2, "d")
    F(g, 3, 12, 3, 3, "d")
    F(g, 3, 12, 14, 15, "d")
    F(g, 4, 11, 4, 13, "d")
    F(g, 5, 10, 6, 11, "K")
    F(g, 6, 9, 7, 10, "d")
    F(g, 7, 8, 8, 9, "2")
    out["east"] = kit._hx(g, tm_b)

    # 北（背面）：罩檐 + 三片百叶暗槽 + 底裙
    g = iron(hi=True)
    F(g, 0, 15, 0, 1, "h")
    F(g, 0, 15, 2, 2, "d")
    F(g, 0, 15, 14, 15, "d")
    F(g, 3, 12, 4, 5, "e")
    F(g, 3, 12, 7, 8, "e")
    F(g, 3, 12, 10, 11, "e")
    out["north"] = kit._hx(g, tm)

    # 顶面：罩顶板 + 二次风口方环
    g = iron(hi=True)
    F(g, 0, 15, 1, 2, "h")
    F(g, 0, 15, 14, 15, "d")
    F(g, 4, 11, 4, 5, "d")
    F(g, 4, 11, 10, 11, "d")
    F(g, 4, 5, 6, 9, "d")
    F(g, 10, 11, 6, 9, "d")
    F(g, 6, 9, 6, 9, "e")
    out["up"] = kit._hx(g, tm)

    # 西（贴邻筒体，不可见）：端面端口
    g = iron(swap=True, hi=False)
    RECT(g, 3, 3, 12, 12, "d")
    F(g, 6, 9, 6, 9, "e")
    out["west"] = kit._hx(g, tm)

    # 底面：安装底框
    g = iron(hi=False)
    F(g, 0, 15, 3, 4, "d")
    F(g, 0, 15, 11, 12, "d")
    F(g, 4, 11, 6, 9, "d")
    out["down"] = kit._hx(g, tm)
    return out


SPECIAL = [
    dict(pid="kiln_shell", token="kb", zh="回转筒体", en="Rotary Shell", facing="4",
         conn={"north": "x", "south": "x", "up": "x", "down": "x"}, border_pal="graphite",
         boxes=[(0, 2, 5, 16, 4, 11), (0, 4, 3, 16, 6, 13), (0, 6, 2, 16, 10, 14),
                (0, 10, 3, 16, 12, 13), (0, 12, 5, 16, 14, 11)],
         desc="卧式回转窑筒：5 条 y 向台阶叠成 12px 八边形截面长筒，沿 X 三格连纹成整段筒身（石墨蓝灰）；"
              "北/南/顶/底四面连纹 x，顶部亮带 + 底部阴影带；南北面大色块。",
         tex=_tex_kb),
    dict(pid="riding_ring", token="kr", zh="滚圈", en="Riding Ring", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 2, 16, 3, 14), (0, 3, 0, 16, 13, 16), (0, 13, 2, 16, 16, 14)],
         desc="套在窑筒两端的钢制滚圈：3 条 y 向台阶组成的 16px 方形倒角钢箍（比 12px 筒身大一圈），"
              "下方坐在框架立柱托轮座上；正面中央 2px 滚压缝，背面两道托轮接触暗带。",
         tex=_tex_kr),
    dict(pid="feed_hood", token="kf", zh="进料罩", en="Feed Hood", facing="4",
         conn={}, border_pal="graphite",
         boxes=[(2, 0, 2, 16, 12, 14), (1, 12, 1, 15, 16, 15), (0, 3, 4, 2, 10, 12)],
         desc="窑尾（西端）进料罩：罩壳 + 外挑罩顶 + 顶部进料口方环（料斗 ld 压在其上）+ 西端外凸清料门；"
              "正面大检修门、背面出烟口、西端清料门各自手绘。",
         tex=_tex_kf),
    dict(pid="burner_hood", token="kh", zh="燃烧罩", en="Burner Hood", facing="4",
         conn={}, border_pal="graphite",
         boxes=[(0, 0, 2, 13, 13, 14), (0, 13, 1, 16, 16, 15), (13, 0, 3, 16, 13, 13)],
         desc="窑头（东端）燃烧罩：罩壳 + 外挑罩顶 + 东端外凸燃烧器（火砖方环 + 2×2 暗橙焰心）；"
              "正面（南）侧面小观察口（d 凹框 + 2×3 暗橙焰缝），背面三片百叶，顶面二次风口。",
         tex=_tex_kh),
]
