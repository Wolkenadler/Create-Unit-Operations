# -*- coding: utf-8 -*-
"""电弧炉专属特殊件（第三轮 · 原版方块感收敛）：hc 熔池炉膛 / eb 电极横梁 / tf 炉用变压器
每面 3–5 色、大色块；铜只留电极横梁上极小的汇流触头与顶面 2px 铜条，热橙只作熔池液面。"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

PAL = kit.PAL
F, B2, G = kit.F, kit.B2, kit.G


def _tg():
    # 石墨蓝灰：k 档压到 m，iron() 只给 {m, l} 两档柔和底纹
    return kit.ramp_tm("graphite", k=PAL["graphite"]["m"])


def _down_dark(kind):
    """底面安装面（自下而上视角：row = 15 - z）：铁块底纹 + 各自的手绘安装结构，不用横向通条。"""
    g = kit.iron(hi=False)
    if kind == "hc":
        # 熔池炉底：拼缝框 + 十字加强筋 + 四角地脚垫块 + 中心排渣孔
        kit.RECT(g, 2, 2, 13, 13, "d")
        F(g, 7, 8, 3, 12, "d")
        F(g, 3, 12, 7, 8, "d")
        for (c0, r0) in ((3, 3), (11, 3), (3, 11), (11, 11)):
            B2(g, (c0, c0 + 1), (r0, r0 + 1), "m")
        B2(g, (7, 8), (7, 8), "e")
    elif kind == "eb":
        # 电极横梁底：两道底翼缘（沿 X）+ 加劲肋 + 下夹头底板 + 夹口孔
        F(g, 0, 15, 4, 4, "d")
        F(g, 0, 15, 11, 11, "d")
        for c in (2, 3, 12, 13):
            F(g, c, c, 5, 10, "m")
        kit.RECT(g, 5, 5, 10, 10, "d")
        F(g, 6, 9, 6, 9, "m")
        B2(g, (7, 8), (7, 8), "e")
    else:
        # 变压器撬座底：底面外框 + 两道纵梁 + 中央横梁 + 东西吊装孔 + 底排油塞
        kit.RECT(g, 1, 1, 14, 14, "d")
        F(g, 2, 13, 3, 4, "m")
        F(g, 2, 13, 11, 12, "m")
        F(g, 7, 8, 5, 10, "d")
        B2(g, (4, 5), (6, 7), "l")
        B2(g, (10, 11), (6, 7), "l")
        B2(g, (7, 8), (7, 8), "e")
    return kit._hx(g, kit.dark_tm())


# ═══════════════════════════════════════════════════════════════════════════
# hc 熔池炉膛（Molten Hearth）：砖砌炉壁 + 敞口熔池，沿 X 三格连纹成三联炉膛
#   conn north/south/up = x，border_pal = brick → border 色 {e,h,d,l}；
#   砖面再加 1 色 k（砖主体），熔池面再加 1 色 2（暗橙硅液）。
# ═══════════════════════════════════════════════════════════════════════════
def _hc_tex(_=None):
    tm = kit.ramp_tm("brick")
    out = {}

    # ── 南 / 北（正面 / 背面炉壁 · 连纹 x）：大块砖 + 压檐 + 两道错缝 ──
    def wall(kind):
        g = G("k")                              # 砖主体
        F(g, 0, 15, 2, 3, "l")                  # 炉口压檐（亮砖带）
        F(g, 0, 15, 12, 13, "d")                # 基座裙边
        if kind == "south":
            F(g, 0, 15, 7, 7, "d")              # 中段灰缝
            F(g, 5, 5, 4, 6, "d")
            F(g, 9, 9, 8, 11, "d")
        else:
            F(g, 0, 15, 6, 6, "d")
            F(g, 4, 4, 4, 5, "d")
            F(g, 11, 11, 4, 5, "d")
            F(g, 8, 8, 7, 11, "d")
        return kit._hx(g, tm)

    out["south"] = wall("south")
    out["north"] = wall("north")

    # ── 顶面（连纹 x）：砖檐 + 敞口熔池（暗橙硅液 + 暗渣块）──
    g = G("2")                                  # 硅液
    # 池沿暗边（砖色 e）
    F(g, 0, 15, 2, 2, "e"); F(g, 0, 15, 13, 13, "e")
    F(g, 0, 2, 2, 13, "e"); F(g, 13, 15, 2, 13, "e")
    # 池内暗渣块（2×2 / 4×2 块，形成大色块）
    F(g, 4, 7, 4, 5, "e")
    F(g, 9, 11, 8, 9, "e")
    F(g, 5, 6, 10, 11, "e")
    out["up"] = kit._hx(g, tm)

    # ── 东 / 西端面（非连纹）：砖端 + 基座（两色差）──
    def end(kind):
        g = kit.iron(hi=False)                  # {k, l, m}
        F(g, 0, 15, 0, 0, "h")
        F(g, 0, 15, 1, 1, "l")
        F(g, 0, 15, 2, 2, "d")
        F(g, 0, 15, 11, 12, "d")
        if kind == "west":
            F(g, 6, 6, 3, 10, "d")
            B2(g, (3, 4), (4, 5), "l")
        else:
            F(g, 9, 9, 3, 10, "d")
            B2(g, (11, 12), (7, 8), "l")
        return kit._hx(g, tm)

    out["west"] = end("west")
    out["east"] = end("east")
    out["down"] = _down_dark("hc")
    return out


# ═══════════════════════════════════════════════════════════════════════════
# eb 电极横梁（Electrode Bridge）：钢箱梁 + 极小的铜汇流触头 / 顶面 2px 铜条，沿 X 连纹
#   conn north/south/up = x，border_pal = steel → border 色 {e,h,d,l}；内部只加 C（铜）。
# ═══════════════════════════════════════════════════════════════════════════
def _eb_tex(_=None):
    tm = kit.ramp_tm("steel")
    out = {}

    # ── 南（正面 · 连纹 x）：上翼缘亮带 + 梁腹 + 两道 2px 竖加劲肋 + 2×4 铜触头座 ──
    #    conn/border 只会覆写 cols 0,1,14,15 与 rows 0,1,14,15；特征全在 cols/rows 2..13 内。
    g = G("l")
    F(g, 0, 15, 2, 3, "h")                      # 上翼缘亮带（与 border 1px 合成 2px+）
    F(g, 0, 15, 11, 13, "d")                    # 下翼缘暗带
    F(g, 3, 4, 4, 10, "d")                      # 西加劲肋（2px 竖肋）
    F(g, 11, 12, 4, 10, "d")                    # 东加劲肋（2px 竖肋）
    F(g, 7, 8, 5, 8, "C")                       # 铜触头座（2×4）
    F(g, 5, 6, 6, 7, "h")                       # 西接线螺栓（2×2）
    F(g, 9, 10, 8, 9, "h")                      # 东接线螺栓（2×2，错位）
    out["south"] = kit._hx(g, tm)

    # ── 北（背面 · 连纹 x）：梁腹 + 走线槽（暗槽框 + 槽内暗孔）+ 两侧 2×2 绝缘子 ──
    g = G("l")
    F(g, 0, 15, 2, 3, "h")                      # 上翼缘亮带
    F(g, 0, 15, 11, 13, "d")                    # 下翼缘暗带
    F(g, 4, 11, 5, 9, "d")                      # 背面走线槽槽框（8×5 暗块）
    F(g, 6, 9, 6, 8, "e")                       # 槽内暗孔（4×3）
    F(g, 2, 3, 6, 7, "h")                       # 西绝缘子（2×2）
    F(g, 12, 13, 6, 7, "h")                     # 东绝缘子（2×2）
    out["north"] = kit._hx(g, tm)

    # ── 顶面（连纹 x）：梁顶大面 + 贯通 2px 铜排接触条 + 两道绝缘支座 + 吊装孔 ──
    g = G("l")
    F(g, 0, 15, 2, 2, "h")                      # 北沿亮边（与 border 1px 合成 2px）
    F(g, 0, 15, 5, 6, "d")                      # 铜排北侧沟
    F(g, 0, 15, 7, 8, "C")                      # 铜排接触条（2px 贯通）
    F(g, 0, 15, 9, 10, "d")                     # 铜排南侧沟
    F(g, 0, 15, 13, 13, "d")                    # 南沿暗边
    F(g, 3, 4, 5, 10, "h")                      # 西绝缘支座（2×6，骑压铜排）
    F(g, 11, 12, 5, 10, "h")                    # 东绝缘支座（2×6）
    F(g, 5, 6, 3, 4, "e")                       # 北侧吊装孔（2×2）
    F(g, 9, 10, 11, 12, "e")                    # 南侧吊装孔（2×2）
    out["up"] = kit._hx(g, tm)

    # ── 东 / 西端面（非连纹）：钢端板 + 螺栓 + 下夹头（两色块位置不同）──
    def end(kind):
        g = kit.iron(hi=False)                  # {k, l, m}
        F(g, 4, 11, 3, 3, "d")
        F(g, 4, 11, 11, 11, "d")
        F(g, 4, 4, 4, 10, "d")
        F(g, 11, 11, 4, 10, "d")
        if kind == "east":
            F(g, 5, 10, 5, 9, "l")
            B2(g, (7, 8), (6, 7), "d")
        else:
            F(g, 5, 10, 5, 9, "m")
            B2(g, (6, 7), (8, 9), "l")
            F(g, 2, 13, 12, 13, "d")
        return kit._hx(g, tm)

    out["east"] = end("east")
    out["west"] = end("west")
    out["down"] = _down_dark("eb")
    return out


# ═══════════════════════════════════════════════════════════════════════════
# tf 炉用变压器（Furnace Transformer）：油箱 + 散热片 + 三只瓷套管 + 撬座
#   无铜（套管用浅灰瓷），每面 3–5 色。
# ═══════════════════════════════════════════════════════════════════════════
def _tf_tex(_=None):
    tm = _tg()
    out = {}

    def bush(g, cols):
        # 瓷套管侧壁（rows 0..2）：浅瓷 + 暗裙边
        for (c0, c1) in cols:
            F(g, c0, c1, 0, 0, "h")
            F(g, c0, c1, 1, 1, "d")
            F(g, c0, c1, 2, 2, "h")

    def tank(g):
        F(g, 2, 13, 3, 3, "h")
        F(g, 2, 13, 12, 12, "d")
        F(g, 2, 2, 3, 12, "d")
        F(g, 13, 13, 3, 12, "d")

    def fins(g, c0):
        F(g, c0, c0, 5, 11, "d")
        F(g, c0 + 1, c0 + 1, 5, 11, "h")

    def skid(g):
        F(g, 1, 14, 13, 13, "m")
        F(g, 1, 14, 14, 15, "d")

    # ── 南（正面）：三只瓷套管 + 油箱面 + 钢铭牌 + 两侧散热片边 ──
    g = kit.iron(hi=False)
    bush(g, ((3, 4), (7, 8), (11, 12)))
    tank(g)
    fins(g, 0)
    fins(g, 13)
    skid(g)
    F(g, 5, 8, 5, 8, "m")                      # 铭牌
    F(g, 6, 7, 6, 7, "l")
    out["south"] = kit._hx(g, tm)

    # ── 北（背面）：百叶散热格栅 + 放油阀 ──
    g = kit.iron(hi=False)
    bush(g, ((3, 4), (7, 8), (11, 12)))
    tank(g)
    fins(g, 0)
    fins(g, 13)
    skid(g)
    F(g, 4, 11, 4, 11, "m")
    F(g, 5, 10, 6, 6, "d")
    F(g, 5, 10, 9, 9, "d")
    F(g, 9, 11, 11, 12, "h")                   # 放油阀把（小块）
    out["north"] = kit._hx(g, tm)

    # ── 东（侧面）：散热片外板（2px 竖片）──
    g = kit.iron(hi=False)
    bush(g, ((7, 8),))
    tank(g)
    skid(g)
    for c in range(4, 12, 2):
        F(g, c, c, 5, 11, "h")
        F(g, c + 1, c + 1, 5, 11, "d")
    out["east"] = kit._hx(g, tm)

    # ── 西（侧面）：散热片外板 + 油位计 ──
    g = kit.iron(hi=False)
    bush(g, ((6, 8),))
    tank(g)
    skid(g)
    for c in range(4, 12, 2):
        F(g, c, c, 5, 11, "d")
        F(g, c + 1, c + 1, 5, 11, "h")
    F(g, 6, 9, 5, 6, "m")
    F(g, 7, 8, 5, 6, "h")
    out["west"] = kit._hx(g, tm)

    # ── 顶面：箱盖 + 三只瓷套管顶 + 散热片顶 ──
    g = kit.iron(hi=False)
    F(g, 2, 13, 2, 2, "h")
    F(g, 2, 13, 13, 13, "d")
    F(g, 2, 2, 2, 13, "h")
    F(g, 13, 13, 2, 13, "d")
    F(g, 5, 10, 5, 10, "d")
    for (c0, c1) in ((3, 4), (7, 8), (11, 12)):
        F(g, c0, c1, 6, 8, "h")
        F(g, c0, c1, 7, 7, "d")
    out["up"] = kit._hx(g, tm)

    out["down"] = _down_dark("tf")
    return out


SPECIAL = [
    dict(pid="hearth", token="hc", zh="熔池炉膛", en="Molten Hearth", facing="4",
         conn={"up": "x", "north": "x", "south": "x"}, border_pal="brick",
         boxes=[(0, 0, 0, 16, 4, 16), (0, 4, 0, 16, 16, 2), (0, 4, 14, 16, 16, 16),
                (0, 4, 2, 2, 16, 14), (14, 4, 2, 16, 16, 14), (2, 4, 2, 14, 14, 14)],
         desc="砖砌炉壁 + 敞口熔池（暗橙硅液 + 暗渣块）：底板 + 2px 炉壁 + 池内熔体；沿 X 并排连纹成三联炉膛，每面 <=5 色、大块砖。",
         tex=_hc_tex),
    dict(pid="ebridge", token="eb", zh="电极横梁", en="Electrode Bridge", facing="4",
         conn={"north": "x", "south": "x", "up": "x"}, border_pal="steel",
         boxes=[(5, 0, 5, 11, 4, 11), (0, 4, 4, 16, 10, 12), (0, 10, 7, 16, 12, 9)],
         desc="压在三根石墨电极顶的钢箱梁：下夹头 + 贯通梁身 + 梁顶 2px 窄铜汇流压条；南面=上下翼缘 + 两道 2px 加劲肋 + 2×4 铜触头座，北面=走线槽 + 2×2 绝缘子，顶面=铜排接触条 + 两道绝缘支座 + 吊装孔；沿 X 连纹，每面 <=5 色。",
         tex=_eb_tex),
    dict(pid="xfmr", token="tf", zh="炉用变压器", en="Furnace Transformer", facing="4",
         conn={}, border_pal="graphite",
         boxes=[
             (2, 3, 2, 14, 13, 14),
             (1, 0, 1, 15, 3, 15),
             (0, 4, 4, 2, 11, 12),
             (14, 4, 4, 16, 11, 12),
             (3, 13, 6, 5, 16, 9),
             (7, 13, 6, 9, 16, 9),
             (11, 13, 6, 13, 16, 9),
         ],
         desc="电炉变压器：撬座 + 石墨油箱 + 东西两列散热片 + 顶面三只浅瓷套管；去铜，每面 3–4 色。",
         tex=_tf_tex),
]
