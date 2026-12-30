# -*- coding: utf-8 -*-
"""深冷空分塔 cryo_air_tower · 专属特殊件（4 件）
  cbd 冷箱检修门   —— 暖瓷搪瓷厚门 + 钢框 + 横向把手 + 合页（嵌在冷箱南墙）
  cbe 冷箱包角     —— 暖瓷搪瓷 L 形包角立柱（两向外板 + 内凹板），封冷箱四个转角
  fex 翅片换热器   —— 风冷翅片管排（石墨框 + 细铜管），冷箱右前立式换热排
  dcl 精馏塔节     —— 带法兰的粗短塔节（钢灰筒身竖棱 + 人孔盖），叠在冷箱顶
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit

PAL = kit.PAL
F, B2, RECT, G = kit.F, kit.B2, kit.RECT, kit.G


def _clusters(g, hi="l", mid="m", lo=None):
    """原版铁块式 2×2 小簇底纹（无 k，便于 +border h 仍 ≤5 色）。lo=None 时只留稀疏亮簇。"""
    for r in range(16):
        for c in range(16):
            t = ((r // 2) + (c // 2)) % 4
            if t == 0:
                g[r][c] = hi
            elif lo is not None and t == 2:
                g[r][c] = lo
            else:
                g[r][c] = mid
    return g


# ═══════════════════════════════════════════════════════════════════════════
# cbd 冷箱检修门（facing 4 · 外层 = 局部北面）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_cbd(fin):
    tm = kit.ramp_tm("cream")
    out = {}

    # 北（正面）：3px 门框倒角 + 内凹门板（铁块小簇底纹）+ 横向把手 + 两片合页
    g = G("k")
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 1, 1, "l"); F(g, 0, 15, 2, 2, "m")
    F(g, 0, 15, 13, 13, "m"); F(g, 0, 15, 14, 14, "d"); F(g, 0, 15, 15, 15, "e")
    F(g, 0, 0, 3, 12, "e"); F(g, 1, 1, 3, 12, "l"); F(g, 2, 2, 3, 12, "m")
    F(g, 13, 13, 3, 12, "m"); F(g, 14, 14, 3, 12, "d"); F(g, 15, 15, 3, 12, "e")
    ir = kit.iron(hi=False)
    for r in range(3, 13):
        for c in range(3, 13):
            g[r][c] = ir[r][c]
    # 内凹投影：上/左 暗边，下/右 亮边
    F(g, 3, 12, 3, 3, "d"); F(g, 3, 3, 3, 12, "d")
    F(g, 3, 12, 12, 12, "l"); F(g, 12, 12, 3, 12, "l")
    # 横向把手杆
    F(g, 5, 10, 8, 8, "l"); F(g, 5, 10, 9, 9, "d")
    # 左框两片合页
    F(g, 1, 2, 4, 5, "d"); F(g, 1, 2, 10, 11, "d")
    out["north"] = kit._hx(g, tm)

    # 南（门内侧/背面）：平板 + 边框 + 十字加强筋
    g = kit.iron(hi=False)
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 15, 15, "e")
    F(g, 0, 0, 0, 15, "e"); F(g, 15, 15, 0, 15, "e")
    F(g, 1, 14, 1, 1, "d"); F(g, 1, 1, 1, 14, "d")
    F(g, 7, 7, 2, 13, "l"); F(g, 8, 8, 2, 13, "d")
    F(g, 2, 13, 7, 7, "l"); F(g, 2, 13, 8, 8, "d")
    out["south"] = kit._hx(g, tm)

    # 东（侧面 · 合页侧）：门板厚边 + 两片合页筒
    g = kit.iron(hi=False)
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 15, 15, "e")
    F(g, 3, 8, 4, 6, "d"); F(g, 3, 8, 4, 4, "l")
    F(g, 3, 8, 10, 12, "d"); F(g, 3, 8, 10, 10, "l")
    out["east"] = kit._hx(g, tm)

    # 西（侧面 · 锁扣侧）：门板厚边 + 锁舌孔
    g = kit.iron(hi=False)
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 15, 15, "e")
    F(g, 10, 13, 6, 9, "d")
    F(g, 11, 12, 7, 8, "e")
    out["west"] = kit._hx(g, tm)

    # 顶边：滴水檐线 + 两颗固定螺钉
    g = kit.iron(hi=False)
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 1, 1, "l")
    F(g, 0, 15, 3, 3, "d")
    F(g, 3, 4, 8, 9, "d"); F(g, 11, 12, 8, 9, "d")
    out["up"] = kit._hx(g, tm)

    # 底边（门槛）：耐磨压条 + 两颗地脚栓
    g = kit.iron(hi=False)
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 15, 15, "e")
    F(g, 0, 15, 6, 6, "d"); F(g, 0, 15, 7, 7, "l"); F(g, 0, 15, 8, 8, "d")
    F(g, 4, 5, 11, 12, "e"); F(g, 10, 11, 11, 12, "e")
    out["down"] = kit._hx(g, tm)

    return out


CBD = dict(
    pid="cbd", token="cbd", zh="冷箱检修门", en="Cold Box Access Door", facing="4",
    conn={}, border_pal="cream",
    boxes=[(0, 0, 0, 16, 3, 5), (0, 13, 0, 16, 16, 5), (0, 3, 0, 3, 13, 5), (13, 3, 0, 16, 13, 5),
           (3, 3, 1, 13, 13, 4)],
    desc="厚边暖瓷搪瓷门框（与外墙面齐平、5px 厚）+ 内凹门板 + 横向把手 + 两片合页；嵌在冷箱正面，检修冷箱内换热器与精馏塔节。",
    tex=_tex_cbd,
)


# ═══════════════════════════════════════════════════════════════════════════
# cbe 冷箱包角（facing 4 · 局部北面 + 局部东面 = 两向外板，其余 = 内侧面）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_cbe(fin):
    tm = kit.ramp_tm("cream")
    out = {}

    # 北（外板 A，主面）：稀疏亮簇底纹 + 上下压条 + 右侧包角竖条
    g = _clusters(G("m"))
    F(g, 0, 15, 0, 0, "l"); F(g, 0, 15, 1, 1, "l"); F(g, 0, 15, 2, 2, "d")
    F(g, 0, 15, 13, 13, "d"); F(g, 0, 15, 15, 15, "e")
    F(g, 13, 13, 0, 15, "l"); F(g, 14, 14, 0, 15, "d"); F(g, 15, 15, 0, 15, "e")
    out["north"] = kit._hx(g, tm)

    # 东（外板 B，次面）：稀疏亮簇底纹 + 上下压条 + 中央竖缝
    g = _clusters(G("m"))
    F(g, 0, 15, 0, 0, "l"); F(g, 0, 15, 1, 1, "l"); F(g, 0, 15, 2, 2, "d")
    F(g, 0, 15, 13, 13, "d"); F(g, 0, 15, 15, 15, "e")
    F(g, 7, 8, 2, 13, "d")
    out["east"] = kit._hx(g, tm)

    # 南（内侧面）：小簇 + 方形接线盒印
    g = _clusters(G("m"))
    RECT(g, 4, 4, 11, 11, "d")
    F(g, 5, 10, 5, 10, "m")
    F(g, 7, 8, 7, 8, "e")
    out["south"] = kit._hx(g, tm)

    # 西（内侧面）：小簇 + 十字加强筋
    g = _clusters(G("m"))
    F(g, 0, 15, 7, 8, "d"); F(g, 7, 8, 0, 15, "d")
    out["west"] = kit._hx(g, tm)

    # 顶（包角顶盖）：小簇 + 内嵌方盖 + 中心螺栓
    g = _clusters(G("m"))
    RECT(g, 2, 2, 13, 13, "e")
    F(g, 4, 11, 4, 11, "m")
    F(g, 7, 8, 7, 8, "e")
    out["up"] = kit._hx(g, tm)

    # 底（包角底脚）：小簇 + 两条槽口
    g = _clusters(G("m"))
    F(g, 0, 15, 4, 5, "d"); F(g, 0, 15, 10, 11, "d")
    F(g, 0, 15, 15, 15, "e")
    out["down"] = kit._hx(g, tm)

    return out


CBE = dict(
    pid="cbe", token="cbe", zh="冷箱包角", en="Cold Box Corner Post", facing="4",
    conn={"north": "xy", "east": "xy"}, border_pal="cream",
    boxes=[(0, 0, 0, 13, 3, 3), (0, 13, 0, 13, 16, 3), (0, 3, 1, 13, 13, 3), (13, 0, 0, 16, 16, 16)],
    desc="L 形暖瓷搪瓷包角立柱：两向外板（局部北 3px + 局部东 3px）+ 内凹板；四个转角各放 1 格（按朝向转向），封住冷箱保温板转角接缝。",
    tex=_tex_cbe,
)


# ═══════════════════════════════════════════════════════════════════════════
# fex 翅片换热器（facing 4 · 局部北面 = 翅片主面；本机朝东，2×2 拼成 32×32 换热排）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_fex(fin):
    tm = kit.ramp_tm("graphite")
    out = {}
    SLATS = ((3, 5), (8, 10), (13, 15))   # 三片 3px 翅片（纹理行段，顶 → 底）
    GAPS = ((0, 2), (6, 7), (11, 12))     # 翅片间深槽（后面板可见）

    # 北（主翅片面，朝东）：横向翅片 + 三组竖向铜管 + 竖向分隔缝 + 深槽
    g = G("e")
    for (r0, r1) in GAPS:
        for r in range(r0, r1 + 1):
            F(g, 0, 15, r, r, "d" if r == r1 else "e")
    for (r0, r1) in SLATS:
        for r in range(r0, r1 + 1):
            F(g, 0, 15, r, r, "d" if r == r1 else "l")
        for c0 in (2, 7, 12):
            F(g, c0, c0 + 1, r0, r1, "c")
        F(g, 5, 5, r0, r1, "e"); F(g, 10, 10, r0, r1, "e")
    out["north"] = kit._hx(g, tm)

    # 东（翅片排端面，朝南）：左侧背板边梁 + 右侧翅片端缘 + 铜管回弯
    g = G("e")
    for r in range(16):
        g[r][0] = "e"; g[r][1] = "l"; g[r][2] = "l"
        g[r][3] = "d"; g[r][4] = "d"; g[r][5] = "e"
    for (r0, r1) in GAPS:
        F(g, 6, 15, r1, r1, "d")
    for (r0, r1) in SLATS:
        for r in range(r0, r1 + 1):
            F(g, 6, 15, r, r, "d" if r == r1 else "l")
        F(g, 6, 7, r0, r1, "c")
        F(g, 9, 9, r0, r1, "e"); F(g, 13, 13, r0, r1, "e")
        F(g, 11, 11, r0, r1, "d")
    out["east"] = kit._hx(g, tm)

    # 南（背板背面，朝西）：铁块小簇 + 两道横向加强筋
    g = _clusters(G("m"))
    F(g, 0, 15, 5, 5, "l"); F(g, 0, 15, 6, 6, "d")
    F(g, 0, 15, 10, 10, "l"); F(g, 0, 15, 11, 11, "d")
    out["south"] = kit._hx(g, tm)

    # 西（背侧，朝北）：背板边梁在右 + 翅片端缘在左（无铜管，与东面不同）
    g = G("e")
    for r in range(16):
        g[r][10] = "e"; g[r][11] = "l"; g[r][12] = "m"
        g[r][13] = "m"; g[r][14] = "d"; g[r][15] = "e"
    for (r0, r1) in GAPS:
        F(g, 0, 9, r1, r1, "d")
    for (r0, r1) in SLATS:
        for r in range(r0, r1 + 1):
            F(g, 0, 9, r, r, "d" if r == r1 else "l")
        F(g, 3, 3, r0, r1, "e"); F(g, 7, 7, r0, r1, "e")
        F(g, 5, 5, r0, r1, "d")
        F(g, 1, 1, r0 + 1, r0 + 1, "d"); F(g, 9, 9, r0 + 1, r0 + 1, "d")
    out["west"] = kit._hx(g, tm)

    # 顶（顶面）：翅片顶 + 三根铜管 + 后缘深槽
    g = G("e")
    for r in range(10):
        for c in range(16):
            g[r][c] = "l" if ((r // 2) + (c // 2)) % 3 == 0 else "d"
    for c in (2, 7, 12):
        F(g, c, c, 0, 9, "c")
    F(g, 0, 15, 10, 10, "d")
    F(g, 0, 15, 12, 12, "d")
    F(g, 0, 15, 15, 15, "d")
    out["up"] = kit._hx(g, tm)

    # 底（底面）：槽钢底板 + 肋条 + 排水槽
    g = G("e")
    for r in range(16):
        for c in range(16):
            if c % 4 == 0:
                g[r][c] = "d"
            elif c % 4 == 2 and r % 4 == 0:
                g[r][c] = "d"
    F(g, 5, 10, 6, 10, "m")
    F(g, 7, 8, 8, 8, "d")
    out["down"] = kit._hx(g, tm)

    return out


FEX = dict(
    pid="fex", token="fex", zh="翅片换热器", en="Finned Cooler Bank", facing="4",
    conn={"north": "xy", "south": "xy", "east": "xy", "west": "xy", "up": "x"},
    border_pal="graphite",
    boxes=[(0, 0, 10, 16, 16, 16), (0, 0, 0, 16, 3, 10), (0, 5, 0, 16, 8, 10), (0, 10, 0, 16, 13, 10)],
    desc="风冷翅片管排：背板 + 三片横向翅片（3px 厚）+ 竖向细铜管；2×2 拼成 32×32 立式换热排，接在压缩机之后给压缩空气降温。",
    tex=_tex_fex,
)


# ═══════════════════════════════════════════════════════════════════════════
# dcl 精馏塔节（无朝向 · 2×2 拼成粗短塔节，2 层叠成带中法兰的塔段）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_dcl(fin):
    tm = kit.ramp_tm("steel")
    out = {}
    pat = ("l", "m", "m", "d")

    def flutes(g, r0, r1, phase=0):
        for c in range(16):
            F(g, c, c, r0, r1, pat[(c + phase) % 4])

    def top_flange(g, bolted=False):
        F(g, 0, 15, 0, 0, "l"); F(g, 0, 15, 1, 1, "m")
        F(g, 0, 15, 2, 2, "m" if bolted else "d"); F(g, 0, 15, 3, 3, "e")
        if bolted:
            F(g, 3, 4, 1, 2, "d"); F(g, 10, 11, 1, 2, "d")

    def bot_flange(g, bolted=False):
        F(g, 0, 15, 12, 12, "l"); F(g, 0, 15, 13, 13, "m")
        F(g, 0, 15, 14, 14, "m" if bolted else "d"); F(g, 0, 15, 15, 15, "e")
        if bolted:
            F(g, 3, 4, 13, 14, "d"); F(g, 10, 11, 13, 14, "d")

    # 北：法兰带螺栓 + 筒身竖棱 + 环焊线
    g = G("m")
    top_flange(g, bolted=True)
    flutes(g, 4, 11, 0)
    F(g, 0, 15, 7, 7, "e")
    bot_flange(g, bolted=True)
    out["north"] = kit._hx(g, tm)

    # 南：筒身竖棱 + 人孔盖板（左铰链）
    g = G("m")
    top_flange(g, bolted=False)
    flutes(g, 4, 11, 1)
    RECT(g, 4, 5, 11, 10, "e")
    F(g, 5, 10, 6, 9, "m")
    F(g, 6, 9, 7, 8, "l")
    F(g, 5, 5, 7, 8, "d")
    bot_flange(g, bolted=False)
    out["south"] = kit._hx(g, tm)

    # 东：筒身竖棱 + 中段双环箍带
    g = G("m")
    top_flange(g, bolted=False)
    flutes(g, 4, 11, 0)
    F(g, 0, 15, 6, 6, "l"); F(g, 0, 15, 7, 7, "e"); F(g, 0, 15, 8, 8, "d")
    bot_flange(g, bolted=False)
    out["east"] = kit._hx(g, tm)

    # 西：筒身竖棱 + 铭牌/接线牌
    g = G("m")
    top_flange(g, bolted=False)
    flutes(g, 4, 11, 2)
    RECT(g, 5, 5, 10, 7, "e")
    F(g, 6, 9, 6, 6, "l")
    bot_flange(g, bolted=False)
    out["west"] = kit._hx(g, tm)

    # 顶：螺柱盖板（2×2 连成整块 32×32 塔顶法兰：细簇底纹 + 十字压缝 + 四角螺栓）
    g = G("m")
    for r in range(16):
        for c in range(16):
            g[r][c] = "l" if ((r // 2) + (c // 2)) % 4 == 0 else "m"
    F(g, 0, 15, 7, 8, "d"); F(g, 7, 8, 0, 15, "d")
    for (c0, r0) in ((3, 3), (11, 3), (3, 11), (11, 11)):
        F(g, c0, c0 + 1, r0, r0 + 1, "e")
    out["up"] = kit._hx(g, tm)

    # 底：塔节底法兰背面
    g = G("e")
    RECT(g, 3, 3, 12, 12, "d")
    F(g, 5, 10, 5, 10, "m")
    F(g, 7, 8, 7, 8, "d")
    out["down"] = kit._hx(g, tm)

    return out


DCL = dict(
    pid="dcl", token="dcl", zh="精馏塔节", en="Distillation Column Section", facing="4",
    conn={"north": "xy", "south": "xy", "east": "xy", "west": "xy", "up": "xy"},
    border_pal="steel",
    boxes=[(1, 0, 1, 15, 4, 15), (2, 4, 2, 14, 12, 14), (1, 12, 1, 15, 16, 15)],
    desc="粗短法兰塔节：上下法兰盘（4px）+ 内收筒身（竖棱、人孔盖、环箍带）；2×2 拼成 32×32 塔节、再竖叠 2 层成带中法兰的塔段，立在冷箱顶。",
    tex=_tex_dcl,
)

SPECIAL = [CBD, CBE, FEX, DCL]
