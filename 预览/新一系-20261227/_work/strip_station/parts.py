# -*- coding: utf-8 -*-
"""strip_station「去胶站 / Strip Station」专属特殊件（新一系 · 2026-12-27 · 第三轮：原版方块感收敛）

  hc  灰化腔筒 Asher Drum      —— 横卧暖瓷搪瓷鼓筒（连续八角筒身，沿 X 连纹拼成整只卧鼓）
  pv  等离子观察窗 Plasma Eye  —— 鼓筒前壁的圆形观察窗（钢压框 + 压暗的橙红等离子玻璃）
  om  氧气歧管 O2 Manifold     —— 鼓筒顶上的钢制氧气总管（沿 X 连纹成双格总管 + 阀体手轮）

  第三轮口径：每面 3–5 色、大色块 + 简单明暗。鼓筒连纹面只用暖瓷色阶（箍带=深暖瓷灰带，
  不再塞钢灰/黄铜，保证并缝后仍 ≤5 色）；端盖用钢色阶；观察窗等离子压暗为 hot 1→2 小块；
  歧管全钢（去掉铜口点缀与多余侧表/前后嘴），只留 鞍座+总管+阀体+手轮 4 盒。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit

PAL = kit.PAL
F, B2, RECT, G = kit.F, kit.B2, kit.RECT, kit.G
iron, _hx = kit.iron, kit._hx

# 暖瓷色阶 + 钢色阶（端盖用字母 t/u/s/q/r）
TM_HC = kit.ramp_tm("cream")
TM_HC.update({
    "t": PAL["steel"]["m"], "u": PAL["steel"]["l"], "s": PAL["steel"]["d"],
    "q": PAL["steel"]["e"], "r": PAL["steel"]["h"],
})

# 鼓筒箍带的世界 x 位置：局部 x=5..6。各面按 UV 映射摆放，使同一道箍带在
# 前/背/顶三面绕过同一圈（南面 col = 16-x → 10..11；北面/顶面 col = x → 5..6）。
_HC_STRAP_N = (5, 6)
_HC_STRAP_S = (10, 11)


def _hc_circ(g, cx, cy, r, ch, inner=0.0):
    for rr in range(16):
        for cc in range(16):
            d = math.hypot(cc + 0.5 - cx, rr + 0.5 - cy)
            if inner < d <= r:
                g[rr][cc] = ch
    return g


def _iron2(a="m", b="l", swap=False):
    """原版铁块式 2×2 小色阶（只用 2 个字符：a 基 / b 亮簇），跨块无缝。"""
    src = iron(swap=swap, hi=False)
    g = G(a)
    for r in range(16):
        for c in range(16):
            if src[r][c] in ("l", "k"):
                g[r][c] = b
    return g


# ── hc 灰化腔筒（暖瓷搪瓷鼓筒 · 连纹 north/south/up · 端盖钢色）────────────────
def _tex_hc(fin):
    tm = TM_HC
    out = {}

    # south（鼓筒前侧主面，连纹 xy）：暖瓷双色铁块底 + 深灰箍带 + 带扣压板 + 浅凹铭牌
    g = _iron2("m", "l")
    F(g, _HC_STRAP_S[0], _HC_STRAP_S[1], 0, 15, "d")          # 箍带（竖向 2px）
    F(g, _HC_STRAP_S[1] + 1, _HC_STRAP_S[1] + 1, 0, 15, "e")  # 箍带压影
    F(g, 8, 12, 7, 8, "h")                                    # 带扣压板
    F(g, 10, 11, 7, 8, "e")                                   # 带扣中心
    F(g, 3, 6, 5, 7, "d")                                     # 搪瓷铭牌（浅凹）
    out["south"] = _hx(g, tm)

    # north（背面，连纹 xy）：交错底 + 箍带 + 带扣 + 散热百叶
    g = _iron2("m", "l", swap=True)
    F(g, _HC_STRAP_N[0], _HC_STRAP_N[1], 0, 15, "d")
    F(g, _HC_STRAP_N[1] + 1, _HC_STRAP_N[1] + 1, 0, 15, "e")
    F(g, 4, 7, 9, 10, "h")                                    # 带扣
    F(g, 5, 6, 9, 10, "e")
    F(g, 9, 13, 5, 10, "d")                                   # 散热百叶底板
    F(g, 9, 13, 6, 6, "e"); F(g, 9, 13, 8, 8, "e"); F(g, 9, 13, 10, 10, "e")
    out["north"] = _hx(g, tm)

    # up（鼓筒顶面，连纹 xy）：箍带跨顶 + 顶置检修盖（带拉手）
    g = _iron2("m", "l")
    F(g, _HC_STRAP_N[0], _HC_STRAP_N[1], 0, 15, "d")
    F(g, _HC_STRAP_N[1] + 1, _HC_STRAP_N[1] + 1, 0, 15, "e")
    F(g, 9, 13, 5, 11, "d")                                   # 顶部检修盖（浅凹）
    F(g, 9, 13, 5, 5, "h")
    F(g, 10, 11, 8, 8, "e")                                   # 盖面拉手
    out["up"] = _hx(g, tm)

    # east（鼓筒东端盖 / 排气端）：钢色铁块底 + 圆形出口法兰 + 暗中心孔
    g = _iron2("t", "u")
    _hc_circ(g, 8.0, 8.0, 6.8, "s")
    _hc_circ(g, 8.0, 8.0, 5.6, "t")
    _hc_circ(g, 8.0, 8.0, 2.6, "s")
    _hc_circ(g, 8.0, 8.0, 1.2, "q")
    out["east"] = _hx(g, tm)

    # west（鼓筒西端盖 / 检修端）：钢色底 + 方形检修门 + 中心轴毂
    g = _iron2("t", "u", swap=True)
    F(g, 3, 12, 3, 12, "s")
    F(g, 4, 11, 4, 11, "t")
    _hc_circ(g, 8.0, 8.0, 2.5, "s")
    _hc_circ(g, 8.0, 8.0, 1.1, "q")
    out["west"] = _hx(g, tm)

    # down（底面，坐地台不可见）：暖瓷底 + 两道鞍座带 + 排液口
    g = _iron2("m", "l", swap=True)
    F(g, 3, 4, 0, 15, "d"); F(g, 11, 12, 0, 15, "d")
    F(g, 7, 8, 6, 9, "e")
    out["down"] = _hx(g, tm)
    return out


SPECIAL = [
    dict(pid="asher_drum", tex=_tex_hc, token="hc", zh="灰化腔筒", en="Asher Drum", facing="4",
         conn={"north": "xy", "south": "xy", "up": "xy"}, border_pal="cream",
         boxes=[(0, 3, 2, 16, 13, 14),      # 筒身芯（沿 X 贯通）
                (0, 13, 4, 16, 16, 12),     # 顶弧板（触 y+）
                (0, 0, 4, 16, 3, 12),       # 底弧板（触 y-）
                (0, 4, 14, 16, 12, 16),     # 前弧板（触 z+）
                (0, 4, 0, 16, 12, 2)],      # 后弧板（触 z-）
         desc="横卧暖瓷搪瓷鼓筒：连续八角形筒身（芯 + 顶/底/前/后弧板）沿 X 无缝贯通；连纹面只用暖瓷色阶双色铁块底 + 深灰箍带（同一道箍带绕过前/背/顶三面同一世界 x），正面带扣+铭牌、背面百叶、顶面检修盖；东端钢色圆形出口法兰，西端钢色方形检修门 + 轴毂。"),
]
