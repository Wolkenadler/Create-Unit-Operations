# -*- coding: utf-8 -*-
"""thermal_power_unit 火力发电机组 专属特殊件（新一系 · 火力发电 2026-12-29）。

红砖 1970s 电站 12 件（全部 facing="4"，规范朝向 :N = 正面；布局用 :S/:E/:W/:N 朝向）：
  bpl 红砖基座（下石基 + 砖身 + 石压顶）
  bcr 红砖檐口（下砖牛腿 + 凹砖带 + 上石檐）
  bsh 锅炉壳（铆接红砖 + 钢箍 + 钢检修门）
  fbd 炉门（铸铁炉门/灰门 + 门框）
  thw 汽机间（红砖 + 高工业窗）
  gen 发电机（铜散热片 + 接线盒 + 铜排）
  chm 烟囱（简单实心圆筒 3D 拼形 + 熏黑砖）
  chc 烟囱帽（简单平圆盘盖 3D 拼形 + 圆形烟道口）
  swg 配电柜（电气控制柜）
  pip 管道（涂装母管 + 鞍座）
  rof 屋面（镀锌瓦楞 + 天窗）

配色：红砖主体 = 原版红砖（minecraft:block/bricks）配色 BRK（k=#9b5643 / l=#b1624d / m=#8b6e67 等）；烟囱专用熏黑砖 CHM；铸铁 CI(dark)，钢 ST(steel)，
紫铜 CO(copper)，黄铜 BA(brass)，晚霞橙 O=#c4602a，玻璃 GL(gblue)。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

PAL = kit.PAL
G, F, B2, RECT = kit.G, kit.F, kit.B2, kit.RECT

# ── 色板 ────────────────────────────────────────────────────────────────────
BRK = kit.ramp_tm("brick")
# 原版红砖（minecraft:block/bricks，1.21.1 资源 jar 提取，sha256 33f9411f…b169）精确像素色：
# 主砖 #9b5643 / 亮砖 #b1624d / 高光 #c66851 / 暗砖 #7c4536 / 最深 #733f31 / 灰缝 #a2867d·#8b6e67
BRK.update({"e": "#733f31", "d": "#7c4536", "m": "#a2867d", "k": "#9b5643",
            "l": "#b1624d", "h": "#c66851", "H": "#8b6e67"})
BR = dict(kit.ACC)
BR.update(BRK)
CI = kit.dark_tm()
ST = kit.ramp_tm("steel")
CO = kit.ramp_tm("copper")
BA = kit.ramp_tm("brass")
GL = kit.ramp_tm("gblue")
ORANGE = {"O": "#c4602a", "o": "#9d4b22"}
SOOT = {"s": "#3f241e"}
# 烟囱专用熏黑砖色（独立专属件：比红砖墙明显更暗的烟熏砖 + 热暗砖身）
CHM = {"e": "#4f2a21", "d": "#5b3126", "m": "#76605a", "k": "#6a3a2c",
       "l": "#7a4435", "h": "#844a39", "H": "#90513f"}


def T(base, **over):
    d = dict(base)
    d.update(over)
    return d


# ── 绘制原语 ────────────────────────────────────────────────────────────────
# 原版 minecraft:block/bricks 的 16×16 真实像素图案（从 1.21.1 资源 jar
# build/moddev/artifacts/neoforge-21.1.250-client-extra-aka-minecraft-resources.jar
# 的 assets/minecraft/textures/block/bricks.png 提取；sha256 33f9411f1cb233a2020df0cf3fda32c0f67a4b0fac3751bde2ba6f2fee81b169）。
# 像素按真实 RGB 分类：M=暖灰缝（r-g<42）；L=亮砖（亮度≥105）；A=主砖；D=暗砖。
_VBR_ROWS = (
    "LLAMLLLLLLAMLLLL",
    "AAAMDAAAAAAMDAAA",
    "DDDMDDAADDDMDADD",
    "MMMMMMMMMMMMMMMM",
    "LLLLALAMLLLLALAM",
    "DAAAAADMDAAAAADM",
    "DAADDDDMDDDAADDM",
    "MMMMMMMMMMMMMMMM",
    "LLAMLLLLALAMLLLL",
    "AAAMAAAAAADMAAAA",
    "DDDMDDAADDDMDAAA",
    "MMMMMMMMMMMMMMMM",
    "ALLLALAMLLLLALAM",
    "DAAAAAAMAAAAAADM",
    "DDDDDDDMDDDDDDDM",
    "MMMMMMMMMMMMMMMM",
)


def brick_fill(g, r0, r1, c0=0, c1=15, mortar="m", hi="l", a="k", b="k", off0=0, ox=0):
    """按原版 minecraft:block/bricks 的真实 16×16 像素图案填砖（16 周期，行列可偏移）：
    M 灰缝→mortar；L 亮砖→hi；A 主砖→a；D 暗砖→b。off0/ox = 行/列偏移（周期 16）。"""
    mp = {"M": mortar, "L": hi, "A": a, "D": b}
    for r in range(r0, r1 + 1):
        src = _VBR_ROWS[(r + off0) % 16]
        for c in range(c0, c1 + 1):
            g[r][c] = mp[src[(c + ox) % 16]]
    return g


def stone_fill(g, r0, r1, c0=0, c1=15, base="m", joint="e", hi="l", w=8, off0=0):
    """石砌块（大块石材 + 缝 + 顶棱高光）。"""
    for r in range(r0, r1 + 1):
        band = (r - r0) // 4
        ry = (r - r0) % 4
        shift = (w // 2) if band % 2 else 0
        for c in range(c0, c1 + 1):
            x = (c + shift + off0) % w
            if ry == 3 or x == w - 1:
                ch = joint
            elif ry == 0:
                ch = hi
            else:
                ch = base
            g[r][c] = ch
    return g


def edge_hi(g, r0, r1, c0, c1, ch="h"):
    """矩形边框高光。"""
    RECT(g, c0, r0, c1, r1, ch)
    return g


def studs(g, pts, cols, rows, ch="h"):
    """2×2 铆钉/螺栓块。"""
    for (c0, r0) in pts:
        B2(g, (c0, c0 + cols - 1), (r0, r0 + rows - 1), ch)
    return g


# ═══════════════════════════════════════════════════════════════════════════
# bw 红砖墙（1 盒整格，四面 xy 连纹）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_bw(_fin=None):
    out = {}

    # 北：原版红砖运行砌法（#9b5643 主砖 / #b1624d 上棱 / #8b6e67 灰缝）
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="k")
    out["north"] = kit._hx(g, BR)

    # 南：原版砌法，砖皮竖向错位 2px（周期 16）
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="k", off0=2)
    out["south"] = kit._hx(g, BR)

    # 东：隔块浅砖（b=l）
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="l")
    out["east"] = kit._hx(g, BR)

    # 西：隔块浅砖 + 砖皮错位 2px
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="l", off0=2)
    out["west"] = kit._hx(g, BR)

    # 顶：砖压顶（上沿熏黑 d 带 + 砖）
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="k")
    F(g, 0, 15, 0, 2, "d")
    F(g, 0, 15, 3, 3, "m")
    out["up"] = kit._hx(g, BR)

    # 底：暗基砖（d 底 / e 缝 / m 棱）
    g = brick_fill(G("d"), 0, 15, mortar="e", hi="m", a="d", b="d")
    out["down"] = kit._hx(g, BR)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# bpl 红砖基座（盒：满格石基 y0-3 / 内收 1px 砖身 y3-13 / 外挑石压顶 y13-16）
# 贴图按绝对坐标：row = 16 - y ⇒ 石压顶 0..2 / 砖身 3..12 / 石基脚 13..15
# 六面 xy 连纹（N/S/E/W 砖身与石带四向延续；顶面连续错缝铺石；无逐块边框/2×2 网格）
# ═══════════════════════════════════════════════════════════════════════════
# 邻接自动拼形（照 终局奇观 aggregation_field ap/ft 的 shape_boxes 六形状约定）：
# 内收砖身只在「外露边」（四邻无同件）内收 1px，连接边与邻块齐平无缝 → 整片基座的砖身连续成一体；
# 满格石基 (y0..3) 与外挑石压顶 (y13..16) 保持满格，阶梯轮廓只在整片基座外缘出现。
# 🔴 canonical = facing=north / shape_rot=0（与 SHAPE_MASKS 的「外露 N / N,E / N,S / N,E,S」同向，
#    不再按 facing 预旋）：渲染/碰撞统一按「世界外露 mask → shape_rot（世界朝向）」，模型另扣 facing
#    （模型预旋 (shape_rot - facing)，blockstate 再加 y=90*facing，总旋转恒为 shape_rot，任意朝向都成立）。
# ROUND15：与 12 件特殊基座统一口径（整片外露边收分、合并态中/底层跨格连续）：
# 顶层石压顶 y13..16 恒整格 16×16；中段砖身 y3..13 在外露边内缩 1px；石基脚 y0..3 在外露边内缩 2px；
# interior 满方块列；连接边齐 0/16。贴图绝对投影不变。
def _bpl_tier_shapes(tiers):
    EXP = {"interior": "", "edge": "N", "corner": "NE",
           "strip": "NS", "end": "NES", "single": "NESW"}

    def layer(ex, y0, y1, ins):
        if ins == 0:
            return (0, y0, 0, 16, y1, 16)
        x0 = ins if "W" in ex else 0
        x1 = 16 - ins if "E" in ex else 16
        z0 = ins if "N" in ex else 0
        z1 = 16 - ins if "S" in ex else 16
        return (x0, y0, z0, x1, y1, z1)

    out = {}
    for sh, ex in EXP.items():
        if not ex:
            out[sh] = [(0, 0, 0, 16, 16, 16)]
        else:
            out[sh] = [layer(ex, y0, y1, ins) for (y0, y1, ins) in tiers]
    return out


BPL_SHAPES = _bpl_tier_shapes([(0, 3, 2), (3, 13, 1), (13, 16, 0)])


def _tex_bpl(_fin=None):
    """阶梯基座（方向无关 2026-12-29）：满格石基 + 1px 内收红砖身 + 外挑石压顶。
    四侧同图且左右镜像对称（对称 2px 竖缝，砖皮错缝），顶/底 D4 对称铺石；
    只用 k/l/m 3 色（加 brick 边饰后 ≤7 色），16|16 跨块逐像素无缝。"""
    out = {}
    # 基座配色：在原版红砖色基础上整体略深一档（比机身红砖墙略深，仍是清晰砖红/暖灰缝石带）
    tm = T(BR, e="#66382c", d="#6f3d30", m="#91786f", k="#8b4d3c",
           l="#9f5745", h="#b25e49", H="#7d625b")

    # 四侧同图：石压顶（rows0..2）+ 红砖身（rows3..12）+ 石基脚（rows13..15）
    g = G("k")
    # 石压顶：row0 m / row1 k / row2 l（与底 row15 m / row14 k / row13 l 上下相接等色 ⇒ 16|16 无缝）
    # 竖缝 2px 对称 col3-4、col11-12
    F(g, 0, 15, 0, 0, "m")
    F(g, 0, 15, 1, 1, "k")
    F(g, 0, 15, 2, 2, "l")
    F(g, 3, 4, 1, 1, "m"); F(g, 11, 12, 1, 1, "m")
    # 红砖身：row3/7/11 通宽灰缝 + 两皮错缝砖（第 2 皮竖缝 7-8 / 15-0 跨格对称）
    F(g, 0, 15, 3, 3, "m")
    F(g, 0, 15, 4, 4, "l"); F(g, 0, 15, 5, 6, "k")
    F(g, 3, 4, 4, 6, "m"); F(g, 11, 12, 4, 6, "m")
    F(g, 0, 15, 7, 7, "m")
    F(g, 0, 15, 8, 8, "l"); F(g, 0, 15, 9, 10, "k")
    F(g, 7, 8, 8, 10, "m"); F(g, 15, 15, 8, 10, "m"); F(g, 0, 0, 8, 10, "m")
    F(g, 0, 15, 11, 11, "m")
    F(g, 0, 15, 12, 12, "k")
    F(g, 3, 4, 12, 12, "m"); F(g, 11, 12, 12, 12, "m")
    # 石基脚：row13 l / row14 k / row15 m；竖缝 2px 对称 col3-4、col11-12
    F(g, 0, 15, 13, 13, "l")
    F(g, 0, 15, 14, 14, "k")
    F(g, 0, 15, 15, 15, "m")
    F(g, 3, 4, 14, 14, "m"); F(g, 11, 12, 14, 14, "m")
    side = kit._hx(g, tm)
    for f in ("north", "south", "east", "west"):
        out[f] = [list(r) for r in side]

    # 顶：D4 对称铺石（2px 缝在与块边 0/15 与格心 7/8，6px 石板 + 1px 倒角亮线）
    g = G("k")
    for r in range(16):
        for c in range(16):
            if r in (0, 15, 7, 8) or c in (0, 15, 7, 8):
                ch = "m"
            elif r in (1, 6, 9, 14) or c in (1, 6, 9, 14):
                ch = "l"
            else:
                ch = "k"
            g[r][c] = ch
    out["up"] = kit._hx(g, tm)

    # 底：D4 暗石铺底（缝 k / 倒角亮线 l / 面 m）
    g = G("m")
    for r in range(16):
        for c in range(16):
            if r in (0, 15, 7, 8) or c in (0, 15, 7, 8):
                ch = "k"
            elif r in (1, 6, 9, 14) or c in (1, 6, 9, 14):
                ch = "l"
            else:
                ch = "m"
            g[r][c] = ch
    out["down"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# bcr 红砖檐口（盒：下牛腿 y0-6 / 凹砖带 y6-12 内收 1px / 上石檐 y12-16）
# 贴图：row0..3 上檐 / row4..9 凹带 / row10..15 下牛腿
# ═══════════════════════════════════════════════════════════════════════════
def _tex_bcr(_fin=None):
    out = {}

    # 北：上石檐(0..3 h/l) + 凹带砖(4..9) + 下牛腿砖齿(10..15 交替 d/m 托块)
    g = G("k")
    stone_fill(g, 0, 3, base="h", joint="m", hi="l", w=8)
    F(g, 0, 15, 3, 3, "d")
    brick_fill(g, 4, 9, mortar="m", hi="l", a="k", b="k")
    for c in range(0, 16, 4):
        F(g, c, c + 2, 10, 14, "d")
        F(g, c, c + 2, 15, 15, "m")
    out["north"] = kit._hx(g, BR)

    # 南：上檐 + 凹带 + 牛腿（托块位置偏移 2px，且砖体错色）
    g = G("k")
    stone_fill(g, 0, 3, base="h", joint="m", hi="l", w=8)
    F(g, 0, 15, 3, 3, "d")
    brick_fill(g, 4, 9, mortar="m", hi="l", a="k", b="l")
    for c in range(2, 16, 4):
        F(g, c, c + 1, 10, 14, "m")
        F(g, c, c + 1, 15, 15, "e")
    out["south"] = kit._hx(g, BR)

    # 东：上檐缺口 + 凹带 + 大托块（中央大托）
    g = G("k")
    stone_fill(g, 0, 3, base="h", joint="d", hi="l", w=8)
    brick_fill(g, 4, 9, mortar="m", hi="l", a="k", b="k")
    F(g, 4, 11, 10, 14, "d")
    F(g, 5, 10, 11, 13, "m")
    F(g, 0, 3, 10, 14, "d"); F(g, 12, 15, 10, 14, "d")
    out["east"] = kit._hx(g, BR)

    # 西：上檐 + 凹带砖 + 双托块
    g = G("k")
    stone_fill(g, 0, 3, base="h", joint="m", hi="l", w=4)
    brick_fill(g, 4, 9, mortar="m", hi="l", a="m", b="k")
    F(g, 1, 4, 10, 13, "d"); F(g, 11, 14, 10, 13, "d")
    F(g, 0, 15, 14, 15, "e")
    out["west"] = kit._hx(g, BR)

    # 顶：石檐顶面（h 板 + d 滴水槽框 + m 分缝）
    g = G("h")
    RECT(g, 1, 1, 14, 14, "l")
    RECT(g, 3, 3, 12, 12, "m")
    F(g, 4, 11, 4, 11, "h")
    F(g, 7, 8, 0, 15, "d")
    F(g, 0, 15, 7, 8, "d")
    out["up"] = kit._hx(g, BR)

    # 底：仰视檐底（d 底 + e 边 + m 托座）
    g = G("d")
    RECT(g, 0, 0, 15, 15, "e")
    F(g, 3, 12, 3, 12, "m")
    F(g, 5, 10, 5, 10, "d")
    F(g, 7, 8, 0, 15, "e")
    out["down"] = kit._hx(g, BR)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# bsh 锅炉壳（盒：下砖 y0-4 / 钢箍 y4-8 外凸 / 上砖+门 y8-16 / 钢检修门 z0-3）
# 北面：row0..3 上砖 / row4..7 检修门(5..11)+砖 / row8..11 钢箍 / row12..15 下砖
# ═══════════════════════════════════════════════════════════════════════════
def _tex_bsh(_fin=None):
    out = {}

    # 北：铆接红砖 + 钢箍带(8..11) + 钢检修门(rows4..7, cols5..11)
    g = G("k")
    brick_fill(g, 0, 3, mortar="m", hi="l", a="k", b="k")
    brick_fill(g, 4, 7, mortar="m", hi="l", a="k", b="k")
    brick_fill(g, 12, 15, mortar="m", hi="l", a="k", b="m")
    # 钢箍（ST: e 暗边 / h 亮 / k 面 / m 铆钉暗）
    F(g, 0, 15, 8, 11, "k")
    F(g, 0, 15, 8, 8, "h")
    F(g, 0, 15, 11, 11, "e")
    for c in range(1, 16, 4):
        B2(g, (c, c + 1), (9, 10), "m")
    # 检修门（钢门：h 框 / k 门板 / e 槽 / m 铰链）
    F(g, 5, 11, 4, 7, "h")
    F(g, 6, 10, 5, 6, "k")
    F(g, 6, 10, 6, 6, "e")
    B2(g, (6, 7), (4, 5), "m")
    # 先用钢色 tm 绘制门与箍：用独立字符映射
    g2 = G("k")
    brick_fill(g2, 0, 3, mortar="m", hi="l", a="k", b="k")
    brick_fill(g2, 4, 7, mortar="m", hi="l", a="l", b="k")
    brick_fill(g2, 12, 15, mortar="m", hi="l", a="k", b="m")
    out["north"] = kit._hx(g2, BR)

    # 因为钢箍/门需要钢色：重新用混合字符表（m/k/l/h/e 同时被砖和钢使用会冲突），
    # 这里给北面用专用字符：S=钢 e, A=钢 h, q=钢 k, w=钢 m, z=钢 d
    tm_n = T(BR, S="#4f544b", A="#c0c4b6", q="#989d90", w="#4f544b", z="#4f544b")
    h = G("k")
    brick_fill(h, 0, 3, mortar="m", hi="l", a="k", b="k")
    brick_fill(h, 4, 7, mortar="m", hi="l", a="k", b="k")
    brick_fill(h, 12, 15, mortar="m", hi="l", a="k", b="m")
    F(h, 0, 15, 8, 11, "q")
    F(h, 0, 15, 8, 8, "A")
    F(h, 0, 15, 11, 11, "S")
    for c in range(1, 16, 4):
        B2(h, (c, c + 1), (9, 10), "w")
    F(h, 5, 11, 4, 7, "A")
    F(h, 6, 10, 5, 6, "q")
    F(h, 6, 10, 6, 6, "S")
    B2(h, (6, 7), (4, 5), "w")
    out["north"] = kit._hx(h, tm_n)

    # 南：背侧砖 + 上下钢箍带 + 排气口（暗圆孔）
    hs = G("k")
    brick_fill(hs, 0, 7, mortar="m", hi="l", a="l", b="k")
    brick_fill(hs, 12, 15, mortar="m", hi="l", a="k", b="k")
    F(hs, 0, 15, 8, 11, "q")
    F(hs, 0, 15, 8, 8, "A")
    F(hs, 0, 15, 11, 11, "S")
    for c in (3, 7, 11):
        B2(hs, (c, c + 1), (9, 10), "w")
    # 排气短管（中央）
    F(hs, 6, 9, 0, 7, "z")
    F(hs, 7, 8, 1, 5, "S")
    out["south"] = kit._hx(hs, tm_n)

    # 东：砖体 + 钢箍（z 方向 2..14 → 采样 x2..13；整面画）+ 侧铆钉 + 门侧边
    he = G("k")
    brick_fill(he, 0, 15, mortar="m", hi="l", a="k", b="k")
    F(he, 2, 13, 8, 11, "q")
    F(he, 2, 13, 8, 8, "A")
    F(he, 2, 13, 11, 11, "S")
    for c in (3, 7, 11):
        B2(he, (c, c + 1), (9, 10), "w")
    F(he, 0, 1, 0, 15, "m"); F(he, 14, 15, 0, 15, "d")
    out["east"] = kit._hx(he, tm_n)

    # 西：砖体 + 钢箍 + 单根竖向取样管（铜色管）
    hw = G("k")
    brick_fill(hw, 0, 15, mortar="m", hi="l", a="m", b="k")
    F(hw, 2, 13, 8, 11, "q")
    F(hw, 2, 13, 8, 8, "A")
    F(hw, 2, 13, 11, 11, "S")
    for c in (4, 9):
        B2(hw, (c, c + 1), (9, 10), "w")
    F(hw, 0, 1, 0, 15, "d"); F(hw, 14, 15, 0, 15, "m")
    out["west"] = kit._hx(hw, tm_n)

    # 顶：砖顶圆盖（h 亮缘 + k 顶 + m 同心环 + e 中心气孔）
    ht = G("k")
    F(ht, 0, 15, 0, 1, "h"); F(ht, 0, 15, 14, 15, "d")
    F(ht, 0, 1, 0, 15, "h"); F(ht, 14, 15, 0, 15, "d")
    RECT(ht, 3, 3, 12, 12, "m")
    F(ht, 4, 11, 4, 11, "l")
    F(ht, 6, 9, 6, 9, "m")
    F(ht, 7, 8, 7, 8, "e")
    out["up"] = kit._hx(ht, BR)

    # 底：暗砖底 + 钢底箍
    hd = G("d")
    brick_fill(hd, 0, 15, mortar="e", hi="m", a="d", b="d")
    F(hd, 2, 13, 2, 13, "k")
    F(hd, 3, 12, 3, 12, "m")
    out["down"] = kit._hx(hd, BR)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# fbd 炉门（盒：门板 3..13/3..13/z0-2 + 上楣 2..14/1..3 + 下槛 2..14/13..15
#              + 左柱 0..3/3..13 + 右柱 13..16/3..13，全部 z0-3）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_fbd(_fin=None):
    out = {}
    tm = T(CI, O="#c4602a", s="#3f241e", B="#d6a75c", b="#d6a75c",
        d="#68727d", k="#68727d", l="#68727d", m="#68727d", e="#2b3138", h="#828d99")

    # 北：铸铁门框（h 亮边 / k 框面 / d 暗边 / e 螺栓）+ 门板（s 烟熏底 / m 炉栅 / h 把手 / O 余烬）
    g = G("d")
    F(g, 1, 14, 1, 14, "k")          # 门框面
    RECT(g, 1, 1, 14, 14, "h")
    RECT(g, 2, 2, 13, 13, "d")
    # 四角螺栓
    for (c0, r0) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "e")
    # 门板（3..12）
    RECT(g, 4, 4, 11, 11, "h")
    F(g, 5, 10, 5, 10, "s")
    # 炉栅横条 + 余烬
    for r in (6, 8, 10):
        F(g, 5, 10, r, r, "m")
    F(g, 5, 6, 5, 5, "O"); F(g, 9, 10, 5, 5, "O")
    F(g, 5, 6, 7, 7, "O"); F(g, 9, 10, 9, 9, "O")
    # 把手（右侧黄铜）
    F(g, 11, 12, 7, 8, "B")
    F(g, 11, 11, 6, 9, "b")
    out["north"] = kit._hx(g, tm)

    # 南：背面（朝向炉膛内部/砖面）—— 砖框 + 铸铁背板 + 铰链
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="k", b="k")
    RECT(g, 3, 3, 12, 12, "h")
    F(g, 4, 11, 4, 11, "s")
    F(g, 5, 10, 5, 10, "m")
    F(g, 1, 2, 5, 6, "h"); F(g, 1, 2, 9, 10, "h")
    out["south"] = kit._hx(g, T(BR, s="#3f241e"))

    # 东：侧边 —— 门框厚度 + 砖墙侧
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="k", b="m")
    F(g, 0, 15, 0, 2, "h")
    F(g, 0, 15, 3, 5, "k")
    F(g, 0, 15, 6, 6, "d")
    F(g, 0, 15, 13, 14, "k")
    B2(g, (4, 5), (4, 5), "e"); B2(g, (9, 10), (9, 10), "e")
    out["east"] = kit._hx(g, T(BR, s="#3f241e"))

    # 西：另一侧 —— 铰链耳座（铸铁块）+ 砖
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="m", b="k")
    F(g, 0, 15, 0, 2, "h")
    F(g, 0, 15, 6, 6, "d")
    F(g, 0, 15, 13, 14, "k")
    F(g, 0, 15, 3, 4, "d"); F(g, 0, 15, 9, 10, "d")
    out["west"] = kit._hx(g, T(BR, R="#7e3527"))

    # 顶：上楣顶面（铸铁 + 砖压边）
    g = G("k")
    F(g, 0, 15, 0, 1, "h")
    brick_fill(g, 2, 6, mortar="m", hi="l", a="k", b="k")
    F(g, 2, 13, 7, 11, "k")
    F(g, 3, 12, 7, 8, "h")
    F(g, 3, 12, 9, 10, "d")
    B2(g, (4, 5), (7, 8), "e"); B2(g, (10, 11), (7, 8), "e")
    F(g, 0, 15, 12, 15, "d")
    F(g, 0, 1, 7, 15, "m"); F(g, 14, 15, 7, 15, "m")
    out["up"] = kit._hx(g, BR)

    # 底：下槛底面（暗铸铁 + 落灰）
    g = G("d")
    brick_fill(g, 0, 15, mortar="e", hi="m", a="d", b="d")
    F(g, 3, 12, 3, 12, "k")
    F(g, 4, 11, 4, 11, "s")
    F(g, 6, 9, 6, 9, "e")
    out["down"] = kit._hx(g, T(BR, s="#3f241e"))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# thw 汽机间（盒：背板 0..16/z2-16 + 左右壁柱 0..4 / 12..16 + 窗楣 4..12/12..16
#              + 窗台 4..12/0..3，前面 z0-2 开高窗）
# 北面：窗洞 cols4..11 / rows4..12（= y3..12）露出背板高工业窗
# ═══════════════════════════════════════════════════════════════════════════
def _tex_thw(_fin=None):
    out = {}
    tm = T(BR, S="#4f544b", A="#c0c4b6", g="#417a98", G="#a8d2e2")
    # 北：砖墙 + 高工业窗（4..11 列 × rows4..12：玻璃 G/g 斜格 + 钢窗棂 A/S）
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="k", b="k")
    # 窗洞玻璃
    F(g, 4, 11, 4, 12, "g")
    # 玻璃反光斜条
    for r in range(5, 12):
        g[r][4 + (r - 4) % 8] = "G"
        g[r][4 + (r - 2) % 8] = "G"
    # 钢窗棂：外框 + 竖梃 + 横档
    RECT(g, 4, 4, 11, 12, "A")
    F(g, 7, 7, 5, 11, "S")
    F(g, 8, 8, 5, 11, "S")
    F(g, 5, 10, 7, 7, "S")
    F(g, 5, 10, 10, 10, "S")
    # 窗台石线
    F(g, 4, 11, 3, 3, "h")
    F(g, 3, 12, 2, 2, "m")
    out["north"] = kit._hx(g, tm)

    # 南：背立面红砖 + 通风百叶（中央）
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="k", b="m")
    F(g, 5, 10, 5, 10, "S")
    for r in (6, 8, 10):
        F(g, 6, 9, r, r, "q")
    F(g, 4, 11, 4, 4, "A"); F(g, 4, 11, 11, 11, "d")
    out["south"] = kit._hx(g, T(BR, S="#4f544b", A="#c0c4b6", q="#989d90"))

    # 东：砖侧 + 落水管（铜色竖管）
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="k", b="k")
    F(g, 10, 12, 0, 15, "C")
    F(g, 11, 11, 0, 15, "c")
    F(g, 9, 13, 3, 3, "d"); F(g, 9, 13, 11, 11, "d")
    out["east"] = kit._hx(g, T(BR, C="#cf8353", c="#a75f38"))

    # 西：砖侧 + 电缆槽（钢）
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="m", b="k")
    F(g, 2, 4, 0, 15, "S")
    F(g, 3, 3, 0, 15, "q")
    F(g, 1, 5, 4, 4, "d"); F(g, 1, 5, 11, 11, "d")
    out["west"] = kit._hx(g, T(BR, S="#4f544b", q="#989d90"))

    # 顶：砖顶 + 檐口压顶
    g = G("k")
    brick_fill(g, 2, 15, mortar="m", hi="l", a="k", b="k")
    F(g, 0, 15, 0, 1, "h")
    F(g, 0, 15, 2, 2, "d")
    F(g, 0, 1, 3, 15, "d"); F(g, 14, 15, 3, 15, "d")
    out["up"] = kit._hx(g, BR)

    # 底：暗砖底
    g = G("d")
    brick_fill(g, 0, 15, mortar="e", hi="m", a="d", b="d")
    F(g, 2, 13, 2, 13, "s")
    out["down"] = kit._hx(g, T(BR, s="#3f241e"))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# gen 发电机（盒：铁芯 4..12/2..14/z5-11 + 东西铜散热片 0..4 / 12..16/3..13
#              + 顶接线盒 5..11/14..16 + 前铜排盒 5..11/5..11/z0-5）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_gen(_fin=None):
    out = {}
    tm = T(BR, C="#cf8353", c="#a75f38", D="#733d1e", B="#d6a75c", b="#ad7c32",
            A="#75511e", K="#989d90", E="#4f544b", H="#c0c4b6", O="#c4602a")

    # 北：前铜排端子盒（cols5..10/rows5..10）+ 砖/铸铁背板
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="m", b="k")
    # 端子盒外框
    RECT(g, 4, 4, 11, 11, "B")
    F(g, 5, 10, 5, 10, "D")
    # 铜排三根（横）
    F(g, 5, 10, 6, 6, "C")
    F(g, 5, 10, 7, 7, "c")
    F(g, 5, 10, 9, 9, "C")
    F(g, 5, 10, 10, 10, "c")
    F(g, 5, 10, 8, 8, "D")
    # 黄铜接线柱
    for c0 in (5, 8):
        B2(g, (c0, c0 + 1), (5, 5), "B")
    # 侧散热片（cols0..3 / 12..15）露铜
    for c in (0, 2, 12, 14):
        F(g, c, c, 4, 11, "C")
    F(g, 1, 1, 4, 11, "D"); F(g, 13, 13, 4, 11, "D")
    out["north"] = kit._hx(g, tm)

    # 南：背面 —— 铸铁端盖 + 圆风扇罩 + 砖
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="k", b="k")
    RECT(g, 4, 4, 11, 11, "D")
    F(g, 5, 10, 5, 10, "B")
    F(g, 6, 9, 6, 9, "D")
    F(g, 7, 8, 7, 8, "H")
    F(g, 6, 9, 7, 8, "A")
    out["south"] = kit._hx(g, tm)

    # 东：铜散热片（竖条 C 片 / D 缝 / c 侧光 / E 端箍）
    g = G("D")
    for c in range(0, 16, 2):
        F(g, c, c, 3, 12, "C")
        F(g, c + 1, c + 1, 3, 12, "D")
    for c in range(1, 16, 4):
        F(g, c, c, 4, 11, "c")
    F(g, 0, 15, 0, 2, "E"); F(g, 0, 15, 2, 2, "H")
    F(g, 0, 15, 13, 15, "E"); F(g, 0, 15, 13, 13, "H")
    out["east"] = kit._hx(g, tm)

    # 西：铜散热片（横向翅片，区别于东）
    g = G("D")
    for r in range(0, 16, 2):
        F(g, 3, 12, r, r, "C")
        F(g, 3, 12, r + 1, r + 1, "c")
    F(g, 0, 2, 0, 15, "E"); F(g, 2, 2, 0, 15, "H")
    F(g, 13, 15, 0, 15, "E"); F(g, 13, 13, 0, 15, "H")
    out["west"] = kit._hx(g, tm)

    # 顶：接线盒顶（黄铜盖 + 螺栓 + 砖边）
    g = G("k")
    brick_fill(g, 0, 15, mortar="m", hi="l", a="m", b="k")
    RECT(g, 4, 4, 11, 11, "A")
    F(g, 5, 10, 5, 10, "B")
    F(g, 6, 9, 6, 9, "b")
    for (c0, r0) in ((5, 5), (9, 5), (5, 9), (9, 9)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "A")
    out["up"] = kit._hx(g, tm)

    # 底：底脚暗钢
    g = G("E")
    brick_fill(g, 0, 15, mortar="E", hi="K", a="E", b="E")
    RECT(g, 2, 2, 13, 13, "K")
    F(g, 4, 11, 4, 11, "E")
    F(g, 7, 8, 4, 11, "H")
    out["down"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# chm 专用烟囱筒身（简易圆筒 · 3D 拼形：2×2 断面 × 竖叠 → 圆筒）
#   corner = 5 盒阶梯圆角四分之一柱（满高 16px，半径约 14px、外缘距方块边界 2px，无中空/无薄壁/无箍带）；
#   canonical = facing=north / shape_rot=0：corner 外露 N+E，圆心在 canonical 西南角 (0,16)
#   （贴 W/S 连接边满格、NE 外角阶梯内收；沿对角线 u=x / v=16-z 镜像对称，4 块拼 2×2 时
#    每块圆心都落在 2×2 公共中心 → 对称圆筒、无风车偏斜）。
#   模型按 (shape_rot - facing) 预旋 + blockstate y=90*facing ⇒ 任意朝向/混放均拼成同一圆筒。
#   其余形状为 1–5 盒简单回退（同为 canonical 朝向）。竖叠无缝。
#   贴图：熏黑砖专用色 CHM（比红砖墙明显更暗）+ 轻微竖向烟熏 + 热暗砖身，16 周期 x/y 可平铺。
# ═══════════════════════════════════════════════════════════════════════════
CHM_SHAPES = {
    "interior": [(0, 0, 0, 16, 16, 16)],
    "edge": [(4, 0, 0, 12, 16, 16), (0, 0, 4, 4, 16, 16), (12, 0, 4, 16, 16, 16)],
    "corner": [(0, 0, 12, 14, 16, 16), (0, 0, 8, 12, 16, 12), (0, 0, 6, 10, 16, 8),
               (0, 0, 4, 8, 16, 6), (0, 0, 2, 4, 16, 4)],
    "strip": [(5, 0, 0, 11, 16, 16), (2, 0, 2, 5, 16, 14), (11, 0, 2, 14, 16, 14),
              (0, 0, 5, 2, 16, 11), (14, 0, 5, 16, 16, 11)],
    "end": [(0, 0, 0, 14, 16, 16), (14, 0, 2, 15, 16, 14), (15, 0, 5, 16, 16, 11)],
    "single": [(5, 0, 0, 11, 16, 16), (2, 0, 2, 5, 16, 14), (11, 0, 2, 14, 16, 14),
               (0, 0, 5, 2, 16, 11), (14, 0, 5, 16, 16, 11)],
}


def _tex_chm(shape=None):
    """专用烟囱贴图：深色熏黑砖（CHM：焦黑灰缝 + 暗砖身 + 热暗高光），简单干净。
    各形状共用同一套 16×16 面贴图（盒面按绝对坐标取子矩阵，竖叠 16 周期无缝）；
    六面 xy 连纹，边缘描边用砖色系 border_pal="brick"（无灰边）。"""
    out = {}

    def streak(g, c, r0=0, r1=15):
        F(g, c, c, r0, r1, "m")

    # 北：原版砖纹（熏黑映射）
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="m")
    streak(g, 10)
    out["north"] = kit._hx(g, CHM)

    # 南：砖皮错位 2px + 竖痕 col2
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="m", b="k", off0=2)
    streak(g, 2)
    out["south"] = kit._hx(g, CHM)

    # 东：砖皮错位 1px + 竖痕 col6/7 下半
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="k", off0=1)
    F(g, 6, 7, 6, 15, "m")
    out["east"] = kit._hx(g, CHM)

    # 西：砖皮错位 3px + 竖痕 col11 中段
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="l", off0=3)
    F(g, 11, 11, 4, 12, "m")
    out["west"] = kit._hx(g, CHM)

    # 顶：熏黑砖顶铺面（16 周期，x/z 可平铺）
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="m", b="k")
    F(g, 5, 6, 5, 6, "m")
    out["up"] = kit._hx(g, CHM)

    # 底：暗砖底（16 周期）
    g = brick_fill(G("m"), 0, 15, mortar="m", hi="l", a="k", b="m", off0=2)
    out["down"] = kit._hx(g, CHM)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# chc 烟囱帽（平圆盘帽 · 3D 拼形：5 盒阶梯圆盘、半径约 17px，比内收后的 chm 筒身（约 14px）大约 3px 成外挑盖沿；满高 16px；
#   顶面纯砖无孔；侧面顶部 3px 炭黑铸铁修边带；无石唇/钢颈/多级环）
#   canonical 同 chm：facing=north / shape_rot=0，corner 圆心在 (0,16)、对角线镜像对称，
#   4 块拼 2×2 成对称圆盘帽；其余形状简单回退。任意朝向/混放均成立。
# ═══════════════════════════════════════════════════════════════════════════
CHC_SHAPES = {
    "interior": [(0, 0, 0, 16, 16, 16)],
    "edge": [(4, 0, 0, 12, 16, 16), (0, 0, 4, 4, 16, 16), (12, 0, 4, 16, 16, 16)],
    "corner": [(0, 0, 8, 16, 16, 16), (0, 0, 6, 14, 16, 8), (0, 0, 4, 12, 16, 6),
               (0, 0, 2, 10, 16, 4), (0, 0, 0, 8, 16, 2)],
    "strip": [(4, 0, 0, 12, 16, 16), (1, 0, 1, 4, 16, 15), (12, 0, 1, 15, 16, 15),
              (0, 0, 4, 1, 16, 12), (15, 0, 4, 16, 16, 12)],
    "end": [(0, 0, 0, 14, 16, 16), (14, 0, 2, 15, 16, 14), (15, 0, 5, 16, 16, 11)],
    "single": [(4, 0, 0, 12, 16, 16), (1, 0, 1, 4, 16, 15), (12, 0, 1, 15, 16, 15),
               (0, 0, 4, 1, 16, 12), (15, 0, 4, 16, 16, 12)],
}

_CHC_CACHE = {}


def _tex_chc(shape=None):
    if shape is None:
        shape = "corner"
    if shape in _CHC_CACHE:
        return _CHC_CACHE[shape]
    out = {}
    # 烟囱帽专用：砖体用烟囱同套烟熏红砖（CHM）；顶部外缘一圈深色铸铁修边带（t/T 炭黑）
    tm = T(CHM, t="#2e2a28", T="#4a4542")

    def rim(g):
        # 侧面顶部 3px 深色铸铁修边带（rows 0..2 对应 y16 顶缘；简单一道，无多级装饰）
        F(g, 0, 15, 0, 0, "T")
        F(g, 0, 15, 1, 2, "t")

    # 侧面：烟熏红砖 + 顶部深色修边带；四向相位/错色区分
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="k")
    rim(g)
    out["north"] = kit._hx(g, tm)

    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="k", off0=2)
    rim(g)
    out["south"] = kit._hx(g, tm)

    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="l", b="k")
    rim(g)
    out["east"] = kit._hx(g, tm)

    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="l", b="k", off0=2)
    rim(g)
    out["west"] = kit._hx(g, tm)

    # 顶：纯砖铺面（无黑孔/无黑洞；与侧面错相位以通过 6 面不雷同审计）
    g = brick_fill(G("k"), 0, 15, mortar="m", hi="l", a="k", b="l", off0=1)
    out["up"] = kit._hx(g, tm)

    # 底：暗砖底（无孔）
    g = brick_fill(G("m"), 0, 15, mortar="m", hi="l", a="k", b="m", off0=2)
    out["down"] = kit._hx(g, tm)
    _CHC_CACHE[shape] = out
    return out


# ═══════════════════════════════════════════════════════════════════════════
# swg 配电柜（盒：底座 1..15/y0-3 + 柜体 2..14/y3-14/z2-14 + 门板 3..13/4..12/z0-2
#              + 顶盖 1..15/y14-16）
# 贴图：row0..1 顶盖 / row4..11 门板 / row13..15 底座
# ═══════════════════════════════════════════════════════════════════════════
def _tex_swg(_fin=None):
    out = {}
    tm = T(BR, S="#4f544b", A="#c0c4b6", q="#989d90", w="#8f9488", z="#5c6158",
            B="#d6a75c", b="#ad7c32", O="#c4602a")

    # 北：电气柜门（门板 rows4..12 cols3..13：仪表盘/断路器/指示灯/黄铜铭牌）
    g = G("q")
    # 柜体钢框
    F(g, 0, 15, 0, 15, "q")
    F(g, 0, 15, 0, 1, "A"); F(g, 0, 15, 15, 15, "S")
    F(g, 0, 1, 0, 15, "z"); F(g, 14, 15, 0, 15, "z")
    # 底座 rows13..15 砖
    brick_fill(g, 13, 15, mortar="m", hi="l", a="k", b="k")
    # 门板
    RECT(g, 3, 4, 12, 12, "S")
    F(g, 4, 11, 5, 11, "q")
    F(g, 4, 11, 5, 5, "A")
    # 上部仪表（2 个圆表：暗盘 + 黄铜圈）
    RECT(g, 4, 6, 6, 8, "B")
    F(g, 5, 5, 7, 7, "z")
    RECT(g, 9, 6, 11, 8, "B")
    F(g, 10, 10, 7, 7, "z")
    # 中部断路器排
    for c in (4, 6, 8, 10):
        F(g, c, c, 9, 10, "w")
        F(g, c, c, 9, 9, "A")
    # 指示灯（绿/橙/红 小方块 1 行）
    F(g, 4, 4, 11, 11, "G")
    F(g, 6, 6, 11, 11, "O")
    F(g, 8, 8, 11, 11, "R")
    F(g, 10, 11, 11, 11, "B")
    out["north"] = kit._hx(g, tm)

    # 南：柜背面（散热百叶 + 钢背板 + 砖底）
    g = G("q")
    F(g, 0, 15, 0, 15, "q")
    F(g, 0, 15, 0, 1, "A"); F(g, 0, 15, 15, 15, "S")
    F(g, 0, 1, 0, 15, "z"); F(g, 14, 15, 0, 15, "z")
    brick_fill(g, 13, 15, mortar="m", hi="l", a="k", b="k")
    for r in (3, 5, 7, 9, 11):
        F(g, 3, 12, r, r, "z")
        F(g, 3, 12, r + 1, r + 1, "w")
    out["south"] = kit._hx(g, tm)

    # 东：柜侧（钢 + 竖向走线槽 + 砖底）
    g = G("q")
    F(g, 0, 15, 0, 15, "q")
    F(g, 0, 15, 0, 1, "A"); F(g, 0, 15, 15, 15, "S")
    brick_fill(g, 13, 15, mortar="m", hi="l", a="k", b="m")
    F(g, 5, 10, 2, 12, "z")
    F(g, 6, 9, 3, 11, "w")
    F(g, 7, 8, 4, 10, "q")
    out["east"] = kit._hx(g, tm)

    # 西：柜侧（钢 + 双走线管铜色）
    g = G("q")
    F(g, 0, 15, 0, 15, "q")
    F(g, 0, 15, 0, 1, "A"); F(g, 0, 15, 15, 15, "S")
    brick_fill(g, 13, 15, mortar="m", hi="l", a="m", b="k")
    F(g, 4, 5, 2, 12, "w"); F(g, 10, 11, 2, 12, "w")
    F(g, 4, 4, 2, 12, "A"); F(g, 10, 10, 2, 12, "A")
    out["west"] = kit._hx(g, tm)

    # 顶：柜顶（钢盖 + 吊耳 + 砖缝边）
    g = G("q")
    RECT(g, 1, 1, 14, 14, "A")
    F(g, 2, 13, 2, 13, "q")
    F(g, 4, 11, 4, 11, "w")
    F(g, 5, 10, 5, 10, "q")
    B2(g, (2, 3), (12, 13), "z"); B2(g, (12, 13), (12, 13), "z")
    F(g, 7, 8, 2, 13, "A")
    out["up"] = kit._hx(g, tm)

    # 底：底座石底
    g = G("d")
    stone_fill(g, 0, 15, base="d", joint="e", hi="m", w=8)
    F(g, 3, 12, 3, 12, "m")
    F(g, 6, 9, 6, 9, "e")
    out["down"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# pip 涂装母管（盒：管身 0..16/4..12/z4-12 + 两鞍座 3..6 / 10..13, y1-4, z5-11）
# 北面：rows4..11 管身（横管沿 x）+ rows12..14 鞍脚
# ═══════════════════════════════════════════════════════════════════════════
def _tex_pip(_fin=None):
    out = {}
    tm = T(ST, O="#c4602a", o="#9d4b22", r="#9b5643", R="#7c4536", C="#cf8353", c="#a75f38")

    # 北：管身横管（钢灰 k/l/h/m 圆柱明暗 + 橙漆识别带 + 两端法兰 e）
    g = G("k")
    # 管身 rows4..11：上亮下暗的圆柱
    F(g, 0, 15, 4, 4, "h")
    F(g, 0, 15, 5, 8, "l")
    F(g, 0, 15, 9, 10, "k")
    F(g, 0, 15, 11, 11, "m")
    # 橙漆识别带（沿管长横向通长）
    F(g, 2, 13, 6, 7, "O")
    F(g, 2, 13, 7, 7, "o")
    # 法兰
    F(g, 0, 1, 4, 11, "m"); F(g, 14, 15, 4, 11, "m")
    F(g, 0, 0, 4, 11, "e"); F(g, 15, 15, 4, 11, "e")
    # 鞍脚（rows12..14, cols3..5 & 10..12）
    for c0 in (3, 10):
        F(g, c0, c0 + 2, 12, 14, "m")
        F(g, c0, c0 + 2, 12, 12, "l")
        F(g, c0 + 1, c0 + 1, 13, 14, "e")
    for r in range(16):
        for c in range(16):
            if g[r][c] == "k" and not (4 <= r <= 11 or 12 <= r <= 14):
                pass
    out["north"] = kit._hx(g, tm)

    # 南：背面（下半暗面 + 焊缝）
    g = G("k")
    F(g, 0, 15, 4, 4, "m")
    F(g, 0, 15, 5, 7, "k")
    F(g, 0, 15, 8, 11, "m")
    F(g, 2, 13, 5, 6, "O")
    F(g, 2, 13, 6, 6, "o")
    F(g, 0, 1, 4, 11, "m"); F(g, 14, 15, 4, 11, "m")
    F(g, 0, 0, 4, 11, "e"); F(g, 15, 15, 4, 11, "e")
    for c0 in (3, 10):
        F(g, c0, c0 + 2, 12, 14, "m")
        F(g, c0 + 1, c0 + 1, 13, 14, "e")
    out["south"] = kit._hx(g, tm)

    # 东：法兰端面（环：l 亮唇 / k 盘 / m 内圈 / e 管孔）
    g = G("m")
    RECT(g, 0, 0, 15, 15, "l")
    F(g, 1, 14, 1, 14, "k")
    F(g, 2, 13, 2, 13, "m")
    F(g, 4, 11, 4, 11, "k")
    F(g, 5, 10, 5, 10, "e")
    F(g, 6, 9, 6, 9, "h")
    for (c0, r0) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "h")
    out["east"] = kit._hx(g, tm)

    # 西：法兰端面（不同：带橙漆心环）
    g = G("m")
    RECT(g, 0, 0, 15, 15, "k")
    F(g, 1, 14, 1, 14, "l")
    F(g, 3, 12, 3, 12, "O")
    F(g, 5, 10, 5, 10, "o")
    F(g, 6, 9, 6, 9, "e")
    for (c0, r0) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "h")
    out["west"] = kit._hx(g, tm)

    # 顶：管顶（高光带 + 吊耳）
    g = G("l")
    F(g, 0, 15, 4, 5, "h")
    F(g, 0, 15, 10, 11, "m")
    F(g, 3, 5, 4, 11, "k"); F(g, 10, 12, 4, 11, "k")
    F(g, 7, 8, 4, 11, "m")
    F(g, 7, 8, 6, 9, "e")
    out["up"] = kit._hx(g, tm)

    # 底：管底 + 鞍脚底
    g = G("m")
    F(g, 0, 15, 4, 5, "k")
    F(g, 0, 15, 10, 11, "e")
    F(g, 3, 5, 12, 14, "k"); F(g, 10, 12, 12, 14, "k")
    F(g, 7, 8, 4, 11, "e")
    out["down"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# rof 屋面（盒：屋面板 0..16/y0-8 + 天窗基座 3..13/y8-12 + 天窗脊 5..11/y12-16）
# 贴图：row0..3 脊 / row4..7 基座 / row8..15 屋面板
# ═══════════════════════════════════════════════════════════════════════════
def _tex_rof(_fin=None):
    out = {}
    tm = T(ST, G="#a8d2e2", g="#417a98", O="#c4602a", o="#9d4b22",
            r="#9b5643", R="#7c4536", D="#733f31", M="#b1624d", C="#cf8353")

    # 北：屋面板檐口(rows8..15：波纹钢 3 色) + 砖基座(4..7 红) + 天窗脊(0..3 钢框玻璃)
    g = G("m")
    for c in range(16):
        ch = "h" if c % 4 == 0 else ("l" if c % 4 == 1 else "m")
        F(g, c, c, 8, 15, ch)
    F(g, 0, 15, 8, 8, "h")
    F(g, 0, 15, 4, 7, "R")
    F(g, 0, 15, 4, 4, "r")
    F(g, 0, 15, 7, 7, "r")
    F(g, 5, 10, 0, 3, "h")
    F(g, 6, 9, 1, 3, "g")
    F(g, 7, 8, 1, 3, "G")
    F(g, 5, 5, 0, 3, "h"); F(g, 10, 10, 0, 3, "h")
    out["north"] = kit._hx(g, tm)

    # 南：屋面板 + 红砖基座 + 橙漆脊天窗
    g = G("m")
    for c in range(16):
        ch = "l" if c % 4 in (0, 1) else "m"
        F(g, c, c, 8, 15, ch)
    F(g, 0, 15, 8, 8, "l")
    F(g, 0, 15, 4, 7, "r")
    F(g, 0, 15, 5, 6, "R")
    F(g, 5, 10, 0, 3, "O")
    F(g, 6, 9, 1, 3, "g")
    F(g, 7, 8, 1, 3, "G")
    out["south"] = kit._hx(g, tm)

    # 东：侧立面（波纹钢 + 红砖基座 + 天窗侧玻璃）
    g = G("m")
    for r in range(8, 16):
        ch = "l" if r == 8 else ("k" if r in (9, 10) else "m")
        F(g, 0, 15, r, r, ch)
    F(g, 0, 15, 4, 7, "R")
    F(g, 0, 15, 4, 4, "r")
    F(g, 0, 15, 0, 3, "l")
    F(g, 2, 13, 1, 2, "g")
    F(g, 7, 8, 0, 3, "G")
    out["east"] = kit._hx(g, tm)

    # 西：侧立面（带落水檐槽铜色）
    g = G("m")
    for r in range(8, 16):
        ch = "k" if r == 8 else "m"
        F(g, 0, 15, r, r, ch)
    F(g, 0, 15, 4, 7, "r")
    F(g, 0, 15, 5, 6, "R")
    F(g, 0, 15, 0, 3, "k")
    F(g, 3, 12, 1, 2, "g")
    F(g, 7, 8, 0, 3, "G")
    F(g, 0, 15, 5, 5, "C")
    out["west"] = kit._hx(g, tm)

    # 顶：屋面板顶（镀锌竖纹 + 基座钢圈 + 天窗玻璃）
    g = G("l")
    for c in range(16):
        ch = "h" if c % 4 == 0 else ("l" if c % 4 == 1 else ("k" if c % 4 == 2 else "m"))
        F(g, c, c, 0, 15, ch)
    RECT(g, 3, 3, 12, 12, "l")
    F(g, 4, 11, 4, 11, "k")
    RECT(g, 5, 5, 10, 10, "h")
    F(g, 6, 9, 6, 9, "g")
    F(g, 7, 8, 6, 9, "G")
    out["up"] = kit._hx(g, tm)

    # 底：屋面底（暗钢檩条）
    g = G("e")
    for c in range(0, 16, 4):
        F(g, c, c + 1, 0, 15, "k")
    F(g, 0, 15, 4, 4, "m"); F(g, 0, 15, 11, 11, "m")
    out["down"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# pil 角壁柱（盒：柱础 0..16/y0-3 + 柱身 1..15/y3-14 + 柱帽 0..16/y14-16）
# 贴图：row0..1 柱帽 / row2..12 柱身隅石 / row13..15 柱础
# ═══════════════════════════════════════════════════════════════════════════
def _tex_pil(_fin=None):
    out = {}
    tm = T(BR, S="#4f544b", A="#c0c4b6", q="#989d90", w="#8f9488")

    # 北：隅石（交替长短块：h/l 石 + d 缝）+ 砖缝
    g = G("k")
    stone_fill(g, 0, 1, base="h", joint="m", hi="l", w=8)
    g[1][7] = "d"
    brick_fill(g, 2, 12, mortar="m", hi="l", a="k", b="k")
    # 隅石长块（隔行）
    for r, (a0, a1) in ((2, (0, 7)), (5, (4, 15)), (8, (0, 9)), (11, (6, 15))):
        F(g, a0, a1, r, r + 1, "h")
        F(g, a0, a1, r + 1, r + 1, "l")
        F(g, a1, a1, r, r + 1, "d")
    stone_fill(g, 13, 15, base="d", joint="e", hi="m", w=8)
    out["north"] = kit._hx(g, tm)

    # 南：另一面隅石（错位）
    g = G("k")
    stone_fill(g, 0, 1, base="h", joint="m", hi="l", w=8)
    g[0][7] = "d"
    brick_fill(g, 2, 12, mortar="m", hi="l", a="l", b="k")
    for r, (a0, a1) in ((2, (6, 15)), (5, (0, 9)), (8, (4, 15)), (11, (0, 7))):
        F(g, a0, a1, r, r + 1, "h")
        F(g, a0, a0, r, r + 1, "d")
        F(g, a0, a1, r + 1, r + 1, "l")
    stone_fill(g, 13, 15, base="d", joint="m", hi="m", w=8)
    out["south"] = kit._hx(g, tm)

    # 东：砖身 + 隅石（窄）
    g = G("k")
    stone_fill(g, 0, 1, base="h", joint="m", hi="l", w=8)
    brick_fill(g, 2, 12, mortar="m", hi="l", a="k", b="k")
    F(g, 0, 4, 3, 4, "h"); F(g, 0, 4, 4, 4, "l")
    F(g, 10, 15, 6, 7, "h"); F(g, 10, 15, 7, 7, "l")
    F(g, 0, 6, 9, 10, "h"); F(g, 0, 6, 10, 10, "l")
    stone_fill(g, 13, 15, base="d", joint="e", hi="m", w=4)
    out["east"] = kit._hx(g, tm)

    # 西：砖身 + 隅石（另一组）
    g = G("k")
    stone_fill(g, 0, 1, base="h", joint="m", hi="l", w=8)
    brick_fill(g, 2, 12, mortar="m", hi="l", a="m", b="k")
    F(g, 11, 15, 2, 3, "h"); F(g, 11, 15, 3, 3, "l")
    F(g, 0, 5, 5, 6, "h"); F(g, 0, 5, 6, 6, "l")
    F(g, 9, 15, 8, 9, "h"); F(g, 9, 15, 9, 9, "l")
    F(g, 0, 3, 11, 12, "h")
    stone_fill(g, 13, 15, base="d", joint="m", hi="m", w=4)
    out["west"] = kit._hx(g, tm)

    # 顶：柱帽顶（石盖 + 十字分格）
    g = G("h")
    RECT(g, 0, 0, 15, 15, "m")
    F(g, 1, 14, 1, 14, "l")
    F(g, 7, 8, 0, 15, "d")
    F(g, 0, 15, 7, 8, "d")
    F(g, 3, 5, 3, 5, "h"); F(g, 10, 12, 10, 12, "h")
    out["up"] = kit._hx(g, tm)

    # 底：柱础底（暗石）
    g = G("d")
    stone_fill(g, 0, 15, base="d", joint="e", hi="m", w=8)
    F(g, 4, 11, 4, 11, "m")
    F(g, 6, 9, 6, 9, "e")
    out["down"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# rpl 平瓦楞屋面（盒：屋面板 0..16/y0-8 + 屋面通风帽 5..11/y8-12）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_rpl(_fin=None):
    out = {}
    tm = T(ST, O="#c4602a", o="#9d4b22", C="#cf8353", c="#a75f38", r="#9b5643")

    # 北：瓦楞檐口(rows8..15) + 通风帽(rows4..7, cols5..11) + 屋脊暗带(0..3)
    g = G("m")
    for c in range(16):
        ch = "h" if c % 4 == 0 else ("l" if c % 4 == 1 else ("k" if c % 4 == 2 else "m"))
        F(g, c, c, 8, 15, ch)
    F(g, 0, 15, 8, 8, "h")
    F(g, 0, 15, 0, 3, "e")
    F(g, 5, 11, 4, 7, "l")
    F(g, 6, 10, 5, 6, "k")
    F(g, 7, 9, 6, 6, "O")
    F(g, 7, 9, 5, 5, "o")
    out["north"] = kit._hx(g, tm)

    # 南：反向瓦楞 + 通风帽（橙漆带位置不同）
    g = G("m")
    for c in range(16):
        ch = "k" if c % 4 == 0 else ("m" if c % 4 in (1, 2) else "l")
        F(g, c, c, 8, 15, ch)
    F(g, 0, 15, 8, 8, "l")
    F(g, 0, 15, 0, 3, "e")
    F(g, 5, 11, 4, 7, "h")
    F(g, 6, 10, 5, 6, "l")
    F(g, 7, 9, 5, 5, "e")
    F(g, 7, 9, 6, 6, "k")
    out["south"] = kit._hx(g, tm)

    # 东：山墙檐口（水平瓦楞纹）+ 通风帽侧面 + 铜檐槽
    g = G("m")
    for r in range(8, 16):
        ch = "h" if r == 8 else ("l" if r in (9, 10) else ("k" if r == 11 else "m"))
        F(g, 0, 15, r, r, ch)
    for c in range(0, 16, 4):
        F(g, c, c, 9, 15, "k")
    F(g, 0, 15, 0, 3, "e")
    F(g, 5, 11, 4, 7, "l")
    F(g, 7, 9, 5, 6, "O")
    F(g, 0, 15, 14, 14, "C")
    out["east"] = kit._hx(g, tm)

    # 西：山墙檐口（另一种波纹）+ 通风帽侧面
    g = G("m")
    for r in range(8, 16):
        ch = "l" if r == 8 else ("h" if r in (9, 10) else ("k" if r == 11 else "m"))
        F(g, 0, 15, r, r, ch)
    for c in range(2, 16, 4):
        F(g, c, c, 9, 15, "k")
    F(g, 0, 15, 0, 3, "e")
    F(g, 5, 11, 4, 7, "k")
    F(g, 7, 9, 5, 6, "O")
    F(g, 0, 15, 14, 14, "c")
    out["west"] = kit._hx(g, tm)

    # 顶：瓦楞顶面 + 通风帽顶（圆帽 + 暗口）
    g = G("m")
    for c in range(16):
        ch = "h" if c % 4 == 0 else ("l" if c % 4 == 1 else ("k" if c % 4 == 2 else "m"))
        F(g, c, c, 0, 15, ch)
    F(g, 0, 15, 7, 7, "k")
    RECT(g, 5, 5, 10, 10, "k")
    F(g, 6, 9, 6, 9, "h")
    F(g, 7, 8, 7, 8, "e")
    out["up"] = kit._hx(g, tm)

    # 底：底面（暗檩条 + 支座）
    g = G("e")
    for c in range(0, 16, 4):
        F(g, c, c + 1, 0, 15, "k")
    F(g, 0, 15, 4, 4, "m"); F(g, 0, 15, 11, 11, "m")
    F(g, 5, 10, 5, 10, "k")
    F(g, 6, 9, 6, 9, "m")
    out["down"] = kit._hx(g, tm)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# SPECIAL 表
# ═══════════════════════════════════════════════════════════════════════════
SPECIAL = [
    dict(pid="tpu_brick_plinth", token="bpl", zh="红砖基座", en="Red-brick Station Plinth", facing="4",
         conn={"north": "xy", "south": "xy", "east": "xy", "west": "xy", "up": "xy", "down": "xy"},
         border_pal="brick",
         shape_boxes=BPL_SHAPES, boxes=BPL_SHAPES["single"],
         desc="ROUND15 统一口径：顶层 y13..16 整格满铺；砖身 y3..13 外露边内缩 1px；石基脚 y0..3 外露边内缩 2px（interior 满方块，连接边齐平）。厂房连续基座（阶梯 3D 大块 + 邻接自动拼形 + 连纹；配色比机身红砖墙略深一档）：满格石基（y0..3）+ 运行砌法红砖身（y3..13）+ 外挑石压顶（y13..16）；"
              "shape_boxes 六形状（interior/edge/corner/strip/end/single）让内收砖身只在整片基座外露边界内收 1px，"
              "连接边与邻块齐平无缝（相邻基座砖身连成一体，不再逐块独立柱）；四面与顶/底 xy 连纹、16 周期可平铺，顶面连续错缝铺石。",
         tex=_tex_bpl),
    dict(pid="tpu_brick_cornice", token="bcr", zh="红砖檐口", en="Red-brick Station Cornice", facing="4",
         conn={}, border_pal="brick",
         boxes=[(0, 0, 0, 16, 6, 16), (1, 6, 1, 15, 12, 15), (0, 12, 0, 16, 16, 16)],
         desc="屋面檐口：下砖牛腿带（交替托块）+ 内收砖带 + 外挑石檐；四面托块位置/砖色各不相同，顶面石檐滴水槽。",
         tex=_tex_bcr),
    dict(pid="tpu_boiler_shell", token="bsh", zh="锅炉壳", en="Boiler Shell Casing", facing="4",
         conn={}, border_pal="brick",
         boxes=[(3, 0, 3, 13, 4, 13), (2, 4, 2, 14, 8, 14), (3, 8, 3, 13, 16, 13), (5, 8, 0, 11, 12, 3)],
         desc="铆接红砖+钢箍锅炉壳体：下砖段 + 外凸钢箍带（铆钉）+ 上砖段 + 正面钢检修门；"
              "南面排气短管，东西侧钢箍+铆钉，顶面同心圆盖+气孔。",
         tex=_tex_bsh),
    dict(pid="tpu_firebox_door", token="fbd", zh="炉门", en="Cast-iron Firebox Door", facing="4",
         conn={}, border_pal="brick",
         boxes=[(3, 3, 0, 13, 13, 2), (2, 1, 0, 14, 3, 3), (2, 13, 0, 14, 15, 3),
                (0, 3, 0, 3, 13, 3), (13, 3, 0, 16, 13, 3)],
         desc="锅炉正面铸铁炉门/灰门：北面门框四角螺栓 + 炉栅门板（烟熏底 + 余烬 + 黄铜把手），"
              "背面砖框 + 背板 + 铰链，东/西侧门框厚度与铰链耳座，顶/底铸铁压边。",
         tex=_tex_fbd),
    dict(pid="tpu_turbine_hall", token="thw", zh="汽机间", en="Turbine Hall Wall with Window", facing="4",
         conn={}, border_pal="brick",
         boxes=[(0, 0, 2, 16, 16, 16), (0, 0, 0, 4, 16, 2), (12, 0, 0, 16, 16, 2),
                (4, 12, 0, 12, 16, 2), (4, 0, 0, 12, 3, 2)],
         desc="汽轮机间外墙：砖墙内凹一樘高工业窗（钢窗棂 + 斜格蓝玻璃 + 石窗台），左右砖壁柱/窗楣/窗台；"
              "南面砖背立面 + 通风百叶，东侧落水管，西侧电缆槽，顶面砖压顶。",
         tex=_tex_thw),
    dict(pid="tpu_generator", token="gen", zh="发电机", en="Copper-finned Generator", facing="4",
         conn={}, border_pal="brick",
         boxes=[(4, 2, 5, 12, 14, 11), (0, 3, 4, 4, 13, 12), (12, 3, 4, 16, 13, 12),
                (5, 14, 5, 11, 16, 11), (5, 5, 0, 11, 11, 5)],
         desc="汽轮发电机：铁芯 + 东西紫铜散热片（东面竖翅 / 西面横翅）+ 顶黄铜接线盒 + 前铜排端子盒（三根铜排 + 黄铜接线柱），"
              "南面铸铁风扇罩端盖；铜/黄铜/铸铁配色。",
         tex=_tex_gen),
    dict(pid="tpu_chimney", token="chm", zh="烟囱", en="Brick Chimney Shaft", facing="4",
         conn={}, border_pal="brick",
         shape_boxes=CHM_SHAPES, boxes=CHM_SHAPES["single"],
         desc="专用大烟囱筒身（简圆筒 · 3D 拼形，非整格方块）：corner 5 盒（满高 16px 的四分之一阶梯圆角柱，沿对角线镜像对称，外角 5 级小台阶 4/8/10/12/14px、半径约 14px、外缘距方块边界 2px（比旧版整体内收 2px），圆心在 canonical 西南角 (0,16)），"
              "机内 2×2 断面 × 6 层（y2..7）任意朝向自动拼成一根圆筒状实心砖烟囱；其余 5 形状各 1–5 盒简单回退。"
              "烟熏红砖专用色：比原版红砖墙深一档的烟熏砖红（主砖 #6a3a2c，清晰砖红偏暗 + 轻微烟熏，非近黑）；16 周期 x/y 无缝平铺。",
         tex=_tex_chm),
    dict(pid="tpu_chimney_cap", token="chc", zh="烟囱帽", en="Brick Chimney Crown", facing="4",
         conn={}, border_pal="brick",
         shape_boxes=CHC_SHAPES, boxes=CHC_SHAPES["single"],
         desc="烟囱顶部平圆盘帽（y8，3D 拼形）：corner 5 盒对角线镜像对称阶梯圆盘（满高 16px，半径约 17px 未改，比内收后的 chm 筒身约 14px 大约 3px → 平圆盘盖沿略外挑一圈），"
              "机内 2×2 任意朝向自动拼成圆形平盖；顶面为纯砖铺面（无黑洞/无烟道孔）；侧面顶部外缘一圈 3px 深色铸铁修边带（炭黑 t/T）；"
              "与烟囱同套烟熏红砖色（比原版红砖墙深一档），简单原版风格，无石唇/钢颈/多级装饰环。",
         tex=_tex_chc),
    dict(pid="tpu_switchgear", token="swg", zh="配电柜", en="Switchgear Cabinet", facing="4",
         conn={}, border_pal="brick",
         boxes=[(1, 0, 1, 15, 3, 15), (2, 3, 2, 14, 14, 14), (3, 4, 0, 13, 12, 2), (1, 14, 1, 15, 16, 15)],
         desc="电气控制柜：钢柜体 + 砖底座 + 顶盖；北面柜门（双黄铜圈仪表 + 断路器排 + 绿/橙/红指示灯），"
              "南面百叶散热，东西侧走线槽/双管，顶面钢盖吊耳。",
         tex=_tex_swg),
    dict(pid="tpu_pipe", token="pip", zh="涂装母管", en="Painted Header Pipe", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 4, 4, 16, 12, 12), (3, 1, 5, 6, 4, 11), (10, 1, 5, 13, 4, 11)],
         desc="架空涂装母管（沿局部 X 贯通）：镀锌钢横管 + 1970s 橙漆识别带 + 两端法兰盘 + 两个钢鞍座；"
              "东西端面为法兰环（西端带橙漆心环），顶/底为管顶高光与鞍脚。",
         tex=_tex_pip),
    dict(pid="tpu_roof", token="rof", zh="屋面", en="Galvanized Roof with Skylight", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 8, 16), (3, 8, 3, 13, 12, 13), (5, 12, 5, 11, 16, 11)],
         desc="红砖厂房屋面：镀锌瓦楞屋面板 + 砖天窗基座 + 玻璃天窗脊（钢框）；顶面瓦楞竖纹 + 天窗玻璃，"
              "四面分别带檐口波纹/橙漆脊/铜檐槽。",
         tex=_tex_rof),
    dict(pid="tpu_roof_plain", token="rpl", zh="瓦楞屋面", en="Galvanized Corrugated Roof", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 8, 16), (5, 8, 5, 11, 12, 11)],
         desc="镀锌瓦楞屋面板 + 屋面通风帽（橙漆带）；四面檐口波纹方向/铜檐槽各不相同，顶面瓦楞竖纹 + 圆通风帽，底面暗檩条。",
         tex=_tex_rpl),
]

if __name__ == "__main__":
    for p in SPECIAL:
        r = p["tex"](None)
        for f, gg in r.items():
            cols = {c for row in gg for c in row}
            print("%s/%s: colors=%d" % (p["pid"], f, len(cols)))
