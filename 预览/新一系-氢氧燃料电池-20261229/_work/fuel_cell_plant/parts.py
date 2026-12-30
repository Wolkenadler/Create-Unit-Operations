# -*- coding: utf-8 -*-
"""fuel_cell_plant 氢氧燃料电池发电机组（重制 · 从 0 重新设计）专属特殊件（新一系 · 2026-12-29）。

5 件全新专属件（旧的 fcp_cell / fcp_recovery / fcp_control 与 9×6×5 版 5 件全部弃用，不复用盒表与贴图）：
  fs 燃料电池堆·下 Fuel Cell Stack (Lower) —— 底端板 + 叠片芯下段（钢拉杆夹持铜集流板 / 石墨双极板交替 13 层）
     + 东侧铜母排耳（对齐 mp 母排）+ 西侧冷却水接口短管
  fu 燃料电池堆·上 Fuel Cell Stack (Upper) —— 叠片芯上段 + 上端板 + 顶部正极汇流座 + 四角拉杆螺帽
  fh 增湿配气器 Gas Humidifier —— 配气基座 + 左 H₂ / 右 O₂ 双增湿筒 + 顶部平衡桥；
     正面双压力表（H₂ 青 / O₂ 蓝），背面双管法兰，东西两侧各一进气法兰，顶面双筒帽
  fw 气水分离器 Water Separator —— 裙座 + 筒体 + 封头 + 顶部放空管 + 东侧排水短管（接电堆西侧）；
     正面蓝青水位观察窗，背面散热肋 + 底部排水塞，西侧手轮阀
  fi 逆变控制柜 Inverter Cabinet —— 暖瓷柜体 + 正面凸出门板（蓝青显示屏 / 状态灯 / 百叶）+ 顶部风罩

朝向约定：五件均 facing="4"，布局用 :S（正面朝南）；贴图按绝对坐标投影（渲染器对特殊件不旋转贴图，只旋转盒体）。
色板：钢 steel / 石墨 graphite / 紫铜 copper / 暖瓷 porcelain / 蓝青玻璃 gblue + 氢青 T/t/i、氧蓝 o/O、琥珀 A。
每面 16×16 独立手绘、每面 3–7 色、无孤立像素、六面互不雷同。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

# ── 字符 → 颜色（统一字符表；每面实际用到的去重颜色 ≤7）────────────────────
HEX = {
    # 钢（v5 steel 色阶）
    "k": "#4f544b", "x": "#5c6158", "s": "#8f9488", "S": "#a3a89b", "H": "#b2b6a8",
    # 暖瓷（v5 porcelain 色阶）
    "p": "#9f947b", "P": "#d3c8aa", "Q": "#e7dcbd",
    # 石墨（v5 graphite 色阶）
    "g": "#333b46", "G": "#545f6c", "N": "#687382",
    # 紫铜（v5 copper 色阶）
    "b": "#3e1f0d", "c": "#733d1e", "C": "#cf8353", "V": "#e6a87a",
    # 蓝青玻璃（v5 gblue 色阶）
    "1": "#1a3c52", "2": "#2a5873", "3": "#417a98", "4": "#6fa6c0", "5": "#a8d2e2",
    # 识别色：氢 H₂ 青 / 氧 O₂ 蓝
    "t": "#2b7c79", "T": "#3fa7a3", "i": "#a9e6e8",
    "o": "#3a6ea5", "O": "#7fb8e8",
    # 琥珀
    "A": "#d9a441",
}


def mk(rows):
    """字符画 → 16×16 hex 网格（缺字/行长错当场 assert）。"""
    assert len(rows) == 16, ("rows", len(rows))
    out = []
    for i, row in enumerate(rows):
        assert len(row) == 16, ("row %d len %d != 16: %r" % (i, len(row), row))
        out.append([HEX[ch] for ch in row])
    return out


def blank(ch="s"):
    return [[ch] * 16 for _ in range(16)]


def rect(g, c0, r0, c1, r1, ch):
    """含端点矩形填充。"""
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            g[r][c] = ch
    return g


def disc(g, cx, cy, rad, ch):
    for r in range(16):
        for c in range(16):
            dx = (c + 0.5) - cx
            dy = (r + 0.5) - cy
            if dx * dx + dy * dy <= rad * rad:
                g[r][c] = ch
    return g


def ring(g, cx, cy, r0, r1, ch):
    for r in range(16):
        for c in range(16):
            dx = (c + 0.5) - cx
            dy = (r + 0.5) - cy
            d2 = dx * dx + dy * dy
            if r0 * r0 < d2 <= r1 * r1:
                g[r][c] = ch
    return g


def outline(g, ch, inset=0):
    """一圈边线（内缩 inset）。"""
    rect(g, inset, inset, 15 - inset, inset, ch)
    rect(g, inset, 15 - inset, 15 - inset, 15 - inset, ch)
    rect(g, inset, inset, inset, 15 - inset, ch)
    rect(g, 15 - inset, inset, 15 - inset, 15 - inset, ch)
    return g


def steel_base(hi="S"):
    """钢底板：中间调 s 为底，四角 + 边中 2×2 高光簇（无孤立像素）。"""
    g = blank("s")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13), (7, 1), (7, 13), (1, 7), (13, 7)):
        rect(g, c, r, c + 1, r + 1, hi)
    return g


# ═══════════════════════════════════════════════════════════════════════════
# fs / fu 燃料电池堆（下 / 上，2 格高塔）
#   fs: (0,0,0)-(16,2,16)    底端板（满宽）
#       (1,2,1)-(15,16,15)   叠片芯下段（四周内收 1px）
#       (15,9,5)-(16,12,11)  东侧铜母排耳
#       (0,5,6)-(1,11,10)    西侧冷却水接口短管
#   fu: (1,0,1)-(15,12,15)   叠片芯上段
#       (0,12,0)-(16,14,16)  上端板
#       (5,14,5)-(11,16,11)  顶部正极汇流座
#       (1,14,1)-(3,16,3) (13,14,1)-(15,16,3) (1,14,13)-(3,16,15) (13,14,13)-(15,16,15) 四角拉杆螺帽
# 叠片正面（南）：13 层交替（上段 r4..15 + 下段 r0..13）；东/西/北面按各自功能面绘制。
# ═══════════════════════════════════════════════════════════════════════════
_BAND_CU = "gSxCCCCCCCCCCSxg"
_BAND_CUD = "gSxccccccccccSxg"
_BAND_GR = "gSxGGGGGGGGGGSxg"
_BAND_GRD = "gSxggggggggggSxg"
_END_PLATE = "ssSSssssssssSSss"
_END_DARK = "xxxxxxxxxxxxxxxx"
_TOP_ROWS = [
    "sSSssCCCCCCssSSs",
    "ssSssCCCCCCsssSs",
    "ssSSsssSSsssSSss",
    _END_DARK,
]


def _bands(rows):
    """rows: 每行直接给字符串。"""
    return mk(rows)


def _tex_stack_lower(_fin=None):
    out = {}
    # 南（正面）：叠片芯下段（铜/石墨交替 7 层 + 两根钢拉杆）+ 底端板
    out["south"] = mk([
        _BAND_CU, _BAND_CUD, _BAND_GR, _BAND_GRD, _BAND_CU, _BAND_CUD, _BAND_GR,
        _BAND_GRD, _BAND_CU, _BAND_CUD, _BAND_GR, _BAND_GRD, _BAND_CU, _BAND_CUD,
        _END_PLATE, _END_DARK,
    ])

    # 北（背面）：钢端面 + 双气路入口法兰（左 H₂ 青 / 右 O₂ 蓝）+ 上端板
    g = blank("s")
    for cx, ringc, facec in ((4.5, "t", "T"), (11.5, "o", "O")):
        disc(g, cx, 6.5, 4.4, "x")
        disc(g, cx, 6.5, 3.2, ringc)
        disc(g, cx, 6.5, 1.5, facec)
    for (c, r) in ((1, 1), (12, 1), (1, 11), (12, 11)):
        rect(g, c, r, c + 1, r + 1, "S")
    # 上端板（row14 高光 + row15 暗边）
    rect(g, 0, 14, 15, 14, "s")
    rect(g, 2, 14, 3, 14, "S")
    rect(g, 7, 14, 8, 14, "S")
    rect(g, 12, 14, 13, 14, "S")
    rect(g, 0, 15, 15, 15, "x")
    out["north"] = mk(["".join(row) for row in g])

    # 东（+X）：叠片侧面 + 铜母排耳（cols 5..10 / rows 4..6）
    out["east"] = mk([
        _BAND_CU, _BAND_CUD, _BAND_GR, _BAND_GRD,
        "gSxCCcCCCCcCCSxg", "gSxcccCCCCcccSxg", "gSxCCcCCCCcCCSxg",
        _BAND_GRD, _BAND_CU, _BAND_CUD, _BAND_GR, _BAND_GRD, _BAND_CU, _BAND_CUD,
        _END_PLATE, _END_DARK,
    ])

    # 西（-X）：石墨叠片侧面 + 钢拉杆 + 圆形蓝青观察窗（cols 5..10 / rows 5..10）
    rows = [_BAND_GR if (r % 2 == 0) else _BAND_GRD for r in range(14)] + [_END_PLATE, _END_DARK]
    g = [list(row) for row in rows]
    for r in range(16):
        for c in range(16):
            dx = (c + 0.5) - 8.0
            dy = (r + 0.5) - 8.0
            d = math.sqrt(dx * dx + dy * dy)
            if d <= 3.4:
                g[r][c] = "x"
            if d <= 2.3:
                g[r][c] = "3"
    for (c, r) in ((6, 6), (7, 6), (6, 7)):
        g[r][c] = "5"
    rect(g, 6, 9, 9, 9, "5")
    out["west"] = mk(["".join(row) for row in g])

    # 上（+Y）：叠片芯顶视（被上段压住；石墨十字 + 钢螺栓）
    g = blank("G")
    outline(g, "g")
    rect(g, 7, 1, 8, 14, "g")
    rect(g, 1, 7, 14, 8, "g")
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    out["up"] = mk(["".join(row) for row in g])

    # 下（-Y）：底端板底面（垫板 + 四角螺栓 + 中央排水塞）
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    rect(g, 6, 2, 9, 13, "g")
    rect(g, 2, 6, 13, 9, "g")
    disc(g, 8.0, 8.0, 2.2, "g")
    disc(g, 8.0, 8.0, 1.6, "C")
    rect(g, 8, 8, 9, 9, "c")
    out["down"] = mk(["".join(row) for row in g])
    return out


def _tex_stack_upper(_fin=None):
    out = {}
    # 南（正面）：叠片芯上段 + 上端板 + 顶部正极汇流座 + 四角拉杆螺帽
    out["south"] = mk(_TOP_ROWS + [
        _BAND_CU, _BAND_CUD, _BAND_GR, _BAND_GRD, _BAND_CU, _BAND_CUD, _BAND_GR,
        _BAND_GRD, _BAND_CU, _BAND_CUD, _BAND_GR, _BAND_GRD,
    ])

    # 北（背面）：钢端面 + 顶部泄压口
    g = blank("s")
    for c in (1, 13):
        g[0][c] = "S"; g[0][c + 1] = "S"; g[1][c] = "s"; g[1][c + 1] = "S"
    for c in (2, 7, 12):
        g[2][c] = "S"; g[2][c + 1] = "S"
    for r in range(16):
        g[3][r] = "x"
    for (c, r) in ((1, 6), (13, 6)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 10.0, 3.4, "x")
    disc(g, 8.0, 10.0, 2.4, "3")
    disc(g, 8.0, 10.0, 1.2, "g")
    out["north"] = mk(["".join(row) for row in g])

    # 东（+X）：顶部铜极柱 + 上端板 + 正面铜夹具（cols 5..10 / rows 4..6）+ 叠片续段
    out["east"] = mk(_TOP_ROWS[:2] + [
        "ssSSssCCCCssSSss",
        "xxxxxcCCCCcxxxxx",
        "gSxCCcSSSScCCSxg",
        "gSxcccSSSScccSxg",
        "gSxCCcSSSScCCSxg",
        _BAND_GRD, _BAND_CU, _BAND_CUD, _BAND_GR, _BAND_GRD, _BAND_CU, _BAND_CUD,
        _END_PLATE, _END_DARK,
    ])

    # 西（-X）：石墨叠片续段（全石墨条带）
    out["west"] = mk(_TOP_ROWS + [
        _BAND_GR, _BAND_GRD, _BAND_GR, _BAND_GRD, _BAND_GR, _BAND_GRD,
        _BAND_GR, _BAND_GRD, _BAND_GR, _BAND_GRD, _BAND_GR, _BAND_GRD,
    ])

    # 上（+Y）：上端板顶面（钢 + 中央铜汇流座 + 四角螺帽 + 两排气小孔）
    g = blank("s")
    outline(g, "x")
    rect(g, 1, 1, 14, 14, "s")
    rect(g, 3, 3, 12, 12, "S")
    rect(g, 5, 5, 10, 10, "C")
    rect(g, 5, 5, 10, 5, "c")
    rect(g, 5, 10, 10, 10, "c")
    rect(g, 5, 5, 5, 10, "c")
    rect(g, 10, 5, 10, 10, "c")
    rect(g, 6, 6, 9, 9, "C")
    rect(g, 7, 7, 8, 8, "g")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "x")
    rect(g, 2, 7, 2, 8, "g")
    rect(g, 13, 7, 13, 8, "g")
    out["up"] = mk(["".join(row) for row in g])

    # 下（-Y）：叠片芯底面（被下段顶住；石墨十字 + 钢拉杆孔）
    g = blank("G")
    outline(g, "g")
    rect(g, 7, 1, 8, 14, "g")
    rect(g, 1, 7, 14, 8, "g")
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["down"] = mk(["".join(row) for row in g])
    return out


# ═══════════════════════════════════════════════════════════════════════════
# fh 增湿配气器 fcp_humidifier
#   (0,0,0)-(16,4,16)    配气基座（满 x/z）
#   (2,4,3)-(7,16,13)    西侧 H₂ 增湿筒
#   (9,4,3)-(14,16,13)   东侧 O₂ 增湿筒
#   (7,11,6)-(9,14,10)   双筒平衡桥
# ═══════════════════════════════════════════════════════════════════════════
def _tex_humidifier(_fin=None):
    out = {}

    # 南（正面）：左 O₂ 筒 / 右 H₂ 筒（cols 2..6 = O₂, 9..13 = H₂），各带圆形压力表
    g = blank("s")
    # 基座前沿
    rect(g, 0, 12, 15, 12, "s")
    rect(g, 0, 12, 1, 12, "S"); rect(g, 14, 12, 15, 12, "S")
    rect(g, 0, 13, 15, 13, "s")
    rect(g, 0, 14, 15, 14, "s")
    for c in (2, 6, 10, 14):
        g[14][c] = "x"; g[14][c - 1] = "x"
    rect(g, 0, 15, 15, 15, "x")
    # 平衡桥（cols 7..8 rows 2..4）
    rect(g, 7, 2, 8, 2, "S"); rect(g, 7, 3, 8, 4, "s")
    # 双筒
    for base, ringc, facec in ((2, "o", "O"), (9, "T", "i")):
        rect(g, base, 0, base + 4, 11, "s")
        rect(g, base, 0, base, 11, "x")
        rect(g, base + 4, 0, base + 4, 11, "x")
        rect(g, base, 0, base + 4, 0, "x")
        rect(g, base + 1, 0, base + 3, 0, "S")
        rect(g, base + 1, 1, base + 3, 1, "S")
        cx, cy = base + 2.5, 5.5
        disc(g, cx, cy, 3.2, "x")
        disc(g, cx, cy, 2.6, ringc)
        disc(g, cx, cy, 1.6, facec)
        g[4][base + 2] = "x"
        g[5][base + 2] = "x"
        rect(g, base + 1, 9, base + 3, 9, ringc)
        rect(g, base + 1, 10, base + 3, 10, facec)
    out["south"] = mk(["".join(row) for row in g])

    # 北（背面）：双筒进气百叶 + 基座背板
    g = blank("s")
    rect(g, 0, 12, 15, 12, "s")
    rect(g, 0, 12, 1, 12, "S"); rect(g, 14, 12, 15, 12, "S")
    rect(g, 0, 13, 15, 13, "s")
    rect(g, 0, 14, 15, 14, "x")
    for c in (3, 7, 11):
        g[14][c] = "s"; g[14][c + 1] = "s"
    rect(g, 0, 15, 15, 15, "x")
    rect(g, 7, 2, 8, 4, "s")
    g[2][7] = "S"; g[2][8] = "S"
    for base in (2, 9):
        rect(g, base, 0, base + 4, 11, "s")
        rect(g, base, 0, base, 11, "x")
        rect(g, base + 4, 0, base + 4, 11, "x")
        rect(g, base, 0, base + 4, 0, "x")
        for r in (3, 5, 7, 9):
            rect(g, base + 1, r, base + 3, r, "g")
        rect(g, base + 1, 1, base + 2, 1, "S")
        rect(g, base + 1, 10, base + 3, 11, "g")
    out["north"] = mk(["".join(row) for row in g])

    # 东（+X）：O₂ 筒东侧进气法兰 + 基座
    g = blank("s")
    rect(g, 0, 12, 15, 12, "S")
    rect(g, 0, 13, 15, 14, "s")
    for c in (2, 5, 8, 11, 14):
        g[14][c] = "x"; g[14][c - 1] = "x"
    rect(g, 0, 15, 15, 15, "x")
    rect(g, 3, 0, 12, 11, "s")
    rect(g, 3, 0, 3, 11, "x"); rect(g, 12, 0, 12, 11, "x")
    rect(g, 3, 0, 12, 0, "x")
    disc(g, 8.0, 5.5, 4.8, "x")
    disc(g, 8.0, 5.5, 3.6, "o")
    disc(g, 8.0, 5.5, 1.6, "g")
    rect(g, 4, 1, 5, 1, "S")
    rect(g, 10, 1, 11, 1, "S")
    out["east"] = mk(["".join(row) for row in g])

    # 西（-X）：H₂ 筒西侧进气法兰 + 基座
    g = blank("s")
    rect(g, 0, 12, 15, 12, "S")
    rect(g, 0, 13, 15, 14, "s")
    for c in (2, 5, 8, 11, 14):
        g[14][c] = "x"; g[14][c - 1] = "x"
    rect(g, 0, 15, 15, 15, "x")
    rect(g, 3, 0, 12, 11, "s")
    rect(g, 3, 0, 3, 11, "x"); rect(g, 12, 0, 12, 11, "x")
    rect(g, 3, 0, 12, 0, "x")
    disc(g, 8.0, 5.5, 4.8, "x")
    disc(g, 8.0, 5.5, 3.6, "T")
    disc(g, 8.0, 5.5, 1.6, "g")
    rect(g, 4, 1, 5, 1, "S")
    rect(g, 10, 1, 11, 1, "S")
    out["west"] = mk(["".join(row) for row in g])

    # 上（+Y）：基座顶面 + 双筒顶帽（H₂ 青 / O₂ 蓝）+ 平衡桥
    g = blank("s")
    outline(g, "x")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "S")
    rect(g, 7, 6, 8, 9, "S")
    disc(g, 4.5, 8.0, 4.4, "x")
    disc(g, 4.5, 8.0, 3.5, "T")
    disc(g, 4.5, 8.0, 1.7, "i")
    disc(g, 11.5, 8.0, 4.4, "x")
    disc(g, 11.5, 8.0, 3.5, "o")
    disc(g, 11.5, 8.0, 1.7, "O")
    out["up"] = mk(["".join(row) for row in g])

    # 下（-Y）：基座底面（石墨垫脚 + 两路配气入口标识）
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        rect(g, c, r, c + 1, r + 1, "g")
    for c, ch in ((4, "T"), (10, "o")):
        rect(g, c, 7, c + 1, 8, ch)
    out["down"] = mk(["".join(row) for row in g])
    return out


# ═══════════════════════════════════════════════════════════════════════════
# fw 气水分离器 fcp_separator
#   (5,0,5)-(11,2,11)    裙座
#   (2,2,2)-(14,12,14)   筒体
#   (4,12,4)-(12,15,12)  上封头
#   (7,15,7)-(9,16,9)    顶部放空短管
#   (14,5,6)-(16,11,10)  东侧接口短管（接电堆西侧）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_separator(_fin=None):
    out = {}

    # 南（正面）：蓝青水位观察窗 + 封头 + 放空管 + 裙座
    g = blank("s")
    rect(g, 2, 4, 13, 13, "s")
    rect(g, 2, 4, 2, 13, "x")
    rect(g, 4, 4, 11, 4, "x")
    rect(g, 13, 4, 13, 13, "x")
    rect(g, 5, 5, 10, 12, "x")
    rect(g, 6, 6, 9, 11, "3")
    g[6][6] = "5"; g[6][7] = "5"; g[7][6] = "5"
    rect(g, 6, 9, 9, 9, "5")
    rect(g, 6, 10, 9, 11, "4")
    rect(g, 4, 1, 11, 3, "s")
    rect(g, 5, 1, 10, 1, "S")
    for (c, r) in ((6, 2), (9, 2)):
        g[r][c] = "S"; g[r][c + 1] = "S"
    rect(g, 7, 0, 8, 0, "x")
    rect(g, 7, 1, 8, 1, "s")
    rect(g, 0, 5, 1, 10, "s")
    rect(g, 1, 5, 1, 10, "S")
    rect(g, 5, 14, 10, 14, "x")
    rect(g, 5, 15, 6, 15, "S")
    rect(g, 7, 15, 8, 15, "x")
    rect(g, 9, 15, 10, 15, "S")
    out["south"] = mk(["".join(row) for row in g])

    # 北（背面）：散热肋 + 底部铜排水塞
    g = blank("s")
    rect(g, 2, 4, 13, 13, "s")
    rect(g, 2, 4, 2, 13, "x")
    rect(g, 13, 4, 13, 13, "x")
    rect(g, 4, 4, 11, 4, "x")
    for r in (5, 7, 9):
        rect(g, 3, r, 12, r, "g")
    disc(g, 8.0, 12.0, 3.0, "x")
    disc(g, 8.0, 12.0, 1.9, "C")
    disc(g, 8.0, 12.0, 1.1, "c")
    rect(g, 4, 1, 11, 3, "s")
    rect(g, 5, 1, 10, 1, "S")
    for (c, r) in ((6, 2), (9, 2)):
        g[r][c] = "S"; g[r][c + 1] = "S"
    rect(g, 7, 0, 8, 0, "x")
    rect(g, 7, 1, 8, 1, "s")
    rect(g, 5, 14, 10, 14, "s")
    rect(g, 5, 15, 10, 15, "x")
    out["north"] = mk(["".join(row) for row in g])

    # 东（+X）：东接口法兰 + 筒体侧面 + 封头
    g = blank("s")
    rect(g, 2, 4, 13, 13, "S")
    rect(g, 2, 4, 2, 13, "x")
    rect(g, 13, 4, 13, 13, "x")
    rect(g, 4, 4, 11, 4, "x")
    disc(g, 8.0, 8.0, 3.4, "x")
    disc(g, 8.0, 8.0, 2.5, "s")
    disc(g, 8.0, 8.0, 1.2, "g")
    rect(g, 6, 5, 7, 5, "S"); rect(g, 9, 5, 9, 5, "S")
    rect(g, 4, 1, 11, 3, "s")
    rect(g, 5, 1, 10, 1, "S")
    rect(g, 7, 0, 8, 0, "x")
    rect(g, 7, 1, 8, 1, "s")
    rect(g, 5, 14, 10, 14, "s")
    rect(g, 5, 15, 10, 15, "x")
    out["east"] = mk(["".join(row) for row in g])

    # 西（-X）：紫铜手轮阀 + 筒体
    g = blank("s")
    rect(g, 2, 4, 13, 13, "S")
    rect(g, 2, 4, 2, 13, "x")
    rect(g, 13, 4, 13, 13, "x")
    rect(g, 4, 4, 11, 4, "x")
    disc(g, 8.0, 8.0, 3.8, "C")
    disc(g, 8.0, 8.0, 1.8, "x")
    disc(g, 8.0, 8.0, 1.1, "C")
    rect(g, 4, 1, 11, 3, "s")
    rect(g, 5, 1, 10, 1, "S")
    rect(g, 7, 0, 8, 0, "x")
    rect(g, 7, 1, 8, 1, "s")
    rect(g, 5, 14, 10, 14, "s")
    rect(g, 5, 15, 10, 15, "x")
    out["west"] = mk(["".join(row) for row in g])

    # 上（+Y）：俯视（筒体肩环 + 封头同心环 + 放空口）
    g = blank("s")
    rect(g, 2, 2, 13, 13, "s")
    outline(g, "x", 2)
    disc(g, 8.0, 8.0, 6.4, "x")
    disc(g, 8.0, 8.0, 5.0, "S")
    disc(g, 8.0, 8.0, 3.8, "x")
    disc(g, 8.0, 8.0, 2.6, "s")
    rect(g, 7, 7, 8, 8, "x")
    out["up"] = mk(["".join(row) for row in g])

    # 下（-Y）：底面（筒底环 + 裙座 + 中央排水塞）
    g = blank("x")
    rect(g, 2, 2, 13, 13, "s")
    outline(g, "x", 2)
    rect(g, 5, 5, 10, 10, "x")
    rect(g, 6, 6, 9, 9, "s")
    rect(g, 7, 7, 8, 8, "c")
    for (c, r) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        g[r][c] = "S"; g[r][c + 1] = "S"
    out["down"] = mk(["".join(row) for row in g])
    return out


# ═══════════════════════════════════════════════════════════════════════════
# fi 逆变控制柜 fcp_inverter
#   (0,0,0)-(16,14,15)   暖瓷柜体（满宽，z 到 15）
#   (2,2,15)-(14,12,16)  正面凸出门板
#   (3,14,3)-(13,16,13)  顶部风罩
# ═══════════════════════════════════════════════════════════════════════════
def _tex_inverter(_fin=None):
    out = {}

    # 南（正面）：顶部风罩百叶 + 暖瓷柜体 + 凸出门板（蓝青屏 / 状态灯 / 百叶 / 把手）
    out["south"] = mk([
        "PPPxxxxxxxxxxPPP",
        "PPPxxxxxxxxxxPPP",
        "QQQQQQQQQQQQQQQQ",
        "PPPPPPPPPPPPPPPP",
        "pPxxxxxxxxxxxxPp",
        "pPxQiiggggggxxPp",
        "pPxQgggTTgggxxPp",
        "pPxQgTTggTTgxxPp",
        "pPxQggggggggxxPp",
        "pPxQTTgiiTTTQxPp",
        "pPxQxxxxxxxxQxPp",
        "pPxQQQQQQQQQQxPp",
        "pPxQxxxxxxxxQxPp",
        "pPxxxxxxxxxxxxPp",
        "PPPPPPPPPPPPPPPP",
        "pppppppppppppppp",
    ])

    # 北（背面）：竖向散热槽 + 双铜电缆格兰头 + 顶部风罩
    g = blank("P")
    for c in range(3, 13):
        g[0][c] = "x"; g[1][c] = "x"
    for c in range(16):
        g[2][c] = "Q"
    for r in range(2, 16):
        g[r][0] = "p"; g[r][15] = "p"
    for r in range(5, 11):
        for c in (3, 5, 7, 9, 11, 13):
            g[r][c] = "x"
    rect(g, 2, 10, 6, 14, "x")
    rect(g, 3, 11, 5, 13, "C")
    rect(g, 9, 10, 13, 14, "x")
    rect(g, 10, 11, 12, 13, "C")
    out["north"] = mk(["".join(row) for row in g])

    # 东（+X）：侧面百叶 + 铜母排接线板 + 暖瓷侧板
    g = blank("P")
    for r in range(2, 16):
        g[r][1] = "p"; g[r][15] = "p"
    for c in range(1, 16):
        g[2][c] = "Q"
    for r in (5, 7, 9, 11):
        for c in range(3, 7):
            g[r][c] = "x"
    rect(g, 9, 5, 13, 11, "x")
    rect(g, 10, 6, 12, 10, "C")
    for r in (7, 9):
        for c in range(10, 13):
            g[r][c] = "c"
    out["east"] = mk(["".join(row) for row in g])

    # 西（-X）：侧面百叶 + 三付门铰链 + 琥珀警示牌
    g = blank("P")
    for r in range(2, 16):
        g[r][0] = "p"; g[r][15] = "p"
    for c in range(16):
        g[2][c] = "Q"
    for r in (5, 7, 9, 11):
        for c in range(2, 7):
            g[r][c] = "x"
    for r0 in (5, 8, 11):
        rect(g, 12, r0, 14, r0 + 1, "x")
    rect(g, 8, 6, 10, 10, "C")
    rect(g, 9, 7, 9, 9, "c")
    out["west"] = mk(["".join(row) for row in g])

    # 上（+Y）：暖瓷顶板 + 四角螺栓 + 风罩格栅
    g = blank("P")
    for r in range(16):
        g[r][0] = "p"; g[r][15] = "p"
    for c in range(16):
        g[0][c] = "p"; g[15][c] = "p"
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "p")
    rect(g, 3, 3, 12, 12, "x")
    for r in range(4, 12):
        for c in range(4, 12):
            g[r][c] = "s" if r % 2 == 0 else "x"
    out["up"] = mk(["".join(row) for row in g])

    # 下（-Y）：底面导轨 + 进线孔
    g = blank("p")
    for r in range(1, 16):
        for c in (1, 2, 13, 14):
            g[r][c] = "x"
    disc(g, 8.0, 8.0, 3.2, "x")
    disc(g, 8.0, 8.0, 2.0, "g")
    out["down"] = mk(["".join(row) for row in g])
    return out



# ═══════════════════════════════════════════════════════════════════════════
# 新件（2026-12-29 返工）：h2 / o2 / cf / tc（原有 fs/fu/fh/fw/fi 五件不动）
#   h2 fcp_h2_tank      H₂ 缓冲罐（立式圆筒 + 氢青带 + 正面压力表盒 + 顶出气口）
#   o2 fcp_o2_tank      O₂ 缓冲罐（台阶方筒 + 氧蓝带 + 正面压力表盘盒 + 东侧阀座 + 顶出气口）
#   cf fcp_cooling_fan  空冷散热风扇（正面圆形护罩 + 4 叶片 + 侧散热鳍片 + 顶出风筒）
#   tc fcp_tank_cap     储罐顶帽 / 放空罩（底法兰 + 阀颈 + 防雨帽檐 + 放空管口）
# ═══════════════════════════════════════════════════════════════════════════
def _clean(rows):
    """字符网格去孤立像素（4 邻无同色 → 取邻格多数色），再转 hex。"""
    g = [list(r) for r in rows]
    assert len(g) == 16 and all(len(r) == 16 for r in g), "16x16"
    for _ in range(10):
        iso = []
        for y in range(16):
            for x in range(16):
                c = g[y][x]
                if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] == c
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    iso.append((x, y))
        if not iso:
            break
        for (x, y) in iso:
            cnt = {}
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16:
                    cnt[g[ny][nx]] = cnt.get(g[ny][nx], 0) + 1
            if cnt:
                g[y][x] = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return mk(["".join(r) for r in g])


def _skirt(g, bolt_cols=(2, 5, 10, 13)):
    """满宽底座南/北面：顶沿高光 + 吊装孔（2px 暗块）。"""
    rect(g, 0, 13, 15, 13, "S")
    rect(g, 0, 14, 15, 14, "s")
    rect(g, 0, 15, 15, 15, "x")
    for c in bolt_cols:
        g[14][c] = "x"
        g[14][c + 1] = "x"


def _tex_h2_tank(_fin=None):
    out = {}
    # 南（正面）：立式圆筒 + 氢青识别带 + 正面压力表盒
    g = blank("s")
    _skirt(g)
    rect(g, 2, 3, 13, 12, "s")
    rect(g, 2, 3, 2, 12, "x")
    rect(g, 13, 3, 13, 12, "x")
    rect(g, 4, 3, 5, 12, "S")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 3, 4, 12, 6, "T")
    rect(g, 3, 4, 12, 4, "i")
    rect(g, 3, 6, 12, 6, "t")
    rect(g, 4, 5, 5, 5, "i")
    rect(g, 4, 1, 11, 2, "S")
    rect(g, 5, 1, 10, 1, "H")
    rect(g, 4, 2, 11, 2, "x")
    rect(g, 6, 0, 9, 0, "T")
    # 压力表盒 (5,5,14)-(11,10,16) 南面 cols 5..10 rows 6..10
    rect(g, 5, 6, 10, 10, "S")
    rect(g, 5, 6, 10, 6, "x")
    rect(g, 5, 10, 10, 10, "x")
    rect(g, 5, 6, 5, 10, "x")
    rect(g, 10, 6, 10, 10, "x")
    disc(g, 8.0, 8.5, 2.3, "x")
    disc(g, 8.0, 8.5, 1.6, "T")
    disc(g, 8.0, 8.5, 0.9, "i")
    g[8][8] = "x"
    g[7][8] = "x"
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：钢筒 + 低位氢青带 + 圆形补气法兰
    g = blank("s")
    _skirt(g)
    rect(g, 2, 3, 13, 12, "s")
    rect(g, 2, 3, 2, 12, "x")
    rect(g, 13, 3, 13, 12, "x")
    rect(g, 11, 3, 12, 12, "S")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 3, 9, 12, 11, "T")
    rect(g, 3, 9, 12, 9, "i")
    rect(g, 3, 11, 12, 11, "t")
    disc(g, 8.0, 6.5, 2.9, "x")
    disc(g, 8.0, 6.5, 2.1, "s")
    disc(g, 8.0, 6.5, 1.1, "g")
    rect(g, 4, 1, 11, 2, "S")
    rect(g, 4, 2, 11, 2, "x")
    rect(g, 6, 0, 9, 0, "T")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：筒体侧面 + 氢青带 + 紫铜安全阀接管
    g = blank("s")
    _skirt(g)
    rect(g, 2, 3, 13, 12, "s")
    rect(g, 2, 3, 2, 12, "x")
    rect(g, 13, 3, 13, 12, "x")
    rect(g, 4, 3, 5, 12, "S")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 3, 4, 12, 6, "T")
    rect(g, 3, 4, 12, 4, "i")
    rect(g, 3, 6, 12, 6, "t")
    rect(g, 5, 9, 10, 10, "C")
    rect(g, 6, 8, 9, 11, "C")
    rect(g, 7, 9, 8, 10, "x")
    rect(g, 4, 1, 11, 2, "S")
    rect(g, 4, 2, 11, 2, "x")
    rect(g, 6, 0, 9, 0, "T")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：筒体侧面 + 低位氢青带 + 紫铜放空手轮
    g = blank("s")
    _skirt(g)
    rect(g, 2, 3, 13, 12, "s")
    rect(g, 2, 3, 2, 12, "x")
    rect(g, 13, 3, 13, 12, "x")
    rect(g, 11, 3, 12, 12, "S")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 3, 9, 12, 11, "T")
    rect(g, 3, 9, 12, 9, "i")
    rect(g, 3, 11, 12, 11, "t")
    disc(g, 8.0, 5.5, 2.8, "x")
    disc(g, 8.0, 5.5, 2.0, "C")
    disc(g, 8.0, 5.5, 1.0, "x")
    rect(g, 4, 1, 11, 2, "S")
    rect(g, 4, 2, 11, 2, "x")
    rect(g, 6, 0, 9, 0, "T")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：同心肩环 + 氢青顶口 + 四角螺栓
    g = blank("s")
    outline(g, "x", 0)
    rect(g, 2, 2, 13, 13, "S")
    rect(g, 3, 3, 12, 12, "s")
    rect(g, 4, 4, 11, 11, "S")
    rect(g, 5, 5, 10, 10, "x")
    rect(g, 6, 6, 9, 9, "T")
    rect(g, 7, 7, 8, 8, "i")
    rect(g, 6, 6, 9, 6, "t")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：裙座底 + 四角地脚 + 中央排水塞
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.4, "g")
    disc(g, 8.0, 8.0, 1.4, "C")
    rect(g, 7, 7, 8, 8, "c")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_o2_tank(_fin=None):
    out = {}
    # 南（正面）：台阶方筒 + 氧蓝带 + 正面压力表盘盒
    g = blank("s")
    _skirt(g, (1, 4, 7, 10, 13))
    rect(g, 1, 8, 14, 12, "s")
    rect(g, 1, 8, 1, 12, "x")
    rect(g, 14, 8, 14, 12, "x")
    rect(g, 2, 9, 13, 11, "o")
    rect(g, 2, 9, 13, 9, "O")
    rect(g, 2, 11, 13, 11, "2")
    rect(g, 2, 4, 13, 7, "S")
    rect(g, 2, 4, 2, 7, "x")
    rect(g, 13, 4, 13, 7, "x")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 3, 1, 12, 3, "S")
    rect(g, 3, 3, 12, 3, "x")
    rect(g, 4, 1, 11, 1, "s")
    rect(g, 6, 0, 9, 0, "o")
    rect(g, 7, 0, 8, 0, "O")
    # 压力表盘盒 (4,5,15)-(12,10,16) 南面 cols 4..11 rows 6..10
    rect(g, 4, 6, 11, 10, "s")
    rect(g, 4, 6, 11, 6, "x")
    rect(g, 4, 6, 4, 10, "x")
    rect(g, 11, 6, 11, 10, "x")
    disc(g, 8.0, 8.5, 2.3, "x")
    disc(g, 8.0, 8.5, 1.6, "o")
    disc(g, 8.0, 8.5, 0.9, "O")
    g[7][8] = "x"
    g[8][8] = "x"
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：台阶方筒 + 蓝带 + 圆形补气法兰
    g = blank("s")
    _skirt(g, (1, 4, 7, 10, 13))
    rect(g, 1, 8, 14, 12, "s")
    rect(g, 1, 8, 1, 12, "x")
    rect(g, 14, 8, 14, 12, "x")
    rect(g, 2, 10, 13, 11, "o")
    rect(g, 1, 12, 14, 12, "x")
    rect(g, 2, 4, 13, 7, "S")
    rect(g, 2, 4, 2, 7, "x")
    rect(g, 13, 4, 13, 7, "x")
    rect(g, 2, 4, 13, 4, "x")
    disc(g, 8.0, 6.0, 2.0, "x")
    disc(g, 8.0, 6.0, 1.3, "o")
    disc(g, 8.0, 6.0, 0.6, "O")
    rect(g, 3, 1, 12, 3, "S")
    rect(g, 3, 3, 12, 3, "x")
    rect(g, 4, 1, 11, 1, "s")
    rect(g, 6, 0, 9, 0, "o")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：台阶侧面 + 东侧氧蓝阀座圆盘
    g = blank("s")
    _skirt(g, (1, 4, 7, 10, 13))
    rect(g, 1, 8, 14, 12, "s")
    rect(g, 1, 8, 1, 12, "x")
    rect(g, 14, 8, 14, 12, "x")
    rect(g, 2, 9, 13, 11, "o")
    rect(g, 2, 9, 13, 9, "O")
    rect(g, 2, 4, 13, 7, "S")
    rect(g, 2, 4, 2, 7, "x")
    rect(g, 13, 4, 13, 7, "x")
    rect(g, 2, 4, 13, 4, "x")
    # 东侧阀座 (15,4,5)-(16,8,11) 东面 cols 5..10 rows 8..11
    rect(g, 5, 8, 10, 11, "x")
    disc(g, 8.0, 10.0, 2.5, "o")
    disc(g, 8.0, 10.0, 1.3, "O")
    disc(g, 8.0, 10.0, 0.6, "2")
    rect(g, 3, 1, 12, 3, "S")
    rect(g, 3, 3, 12, 3, "x")
    rect(g, 4, 1, 11, 1, "s")
    rect(g, 6, 0, 9, 0, "o")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：台阶侧面 + 蓝带 + 方形人孔盖 + 琥珀警示牌
    g = blank("s")
    _skirt(g, (1, 4, 7, 10, 13))
    rect(g, 1, 8, 14, 12, "s")
    rect(g, 1, 8, 1, 12, "x")
    rect(g, 14, 8, 14, 12, "x")
    rect(g, 2, 9, 13, 11, "o")
    rect(g, 2, 11, 13, 11, "2")
    rect(g, 5, 8, 10, 11, "S")
    rect(g, 5, 8, 10, 8, "x")
    rect(g, 5, 11, 10, 11, "x")
    rect(g, 5, 8, 5, 11, "x")
    rect(g, 10, 8, 10, 11, "x")
    rect(g, 7, 9, 8, 10, "x")
    rect(g, 2, 4, 13, 7, "S")
    rect(g, 2, 4, 2, 7, "x")
    rect(g, 13, 4, 13, 7, "x")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 4, 5, 5, 6, "A")
    rect(g, 3, 1, 12, 3, "S")
    rect(g, 3, 3, 12, 3, "x")
    rect(g, 4, 1, 11, 1, "s")
    rect(g, 6, 0, 9, 0, "o")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：方肩环 + 氧蓝顶口 + 四角螺栓
    g = blank("s")
    outline(g, "x", 0)
    rect(g, 3, 3, 12, 12, "S")
    rect(g, 4, 4, 11, 11, "x")
    rect(g, 5, 5, 10, 10, "s")
    rect(g, 6, 6, 9, 9, "o")
    rect(g, 7, 7, 8, 8, "O")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：座板底 + 地脚螺栓 + 排水孔
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.4, "g")
    disc(g, 8.0, 8.0, 1.4, "o")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_cooling_fan(_fin=None):
    out = {}
    # 南（正面）：方框 + 圆形风扇护罩 + 4 叶片 + 紫铜轮毂 + 顶出风筒
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 3, 14, 12, "s")
    rect(g, 1, 3, 1, 12, "x")
    rect(g, 14, 3, 14, 12, "x")
    rect(g, 1, 3, 14, 3, "x")
    rect(g, 4, 0, 11, 3, "s")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 5, 1, 10, 2, "g")
    rect(g, 5, 3, 10, 3, "S")
    # 风扇护罩框 (2,4,15)-(14,12,16) 南面 cols 2..13 rows 4..11
    rect(g, 2, 4, 13, 11, "s")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 2, 11, 13, 11, "x")
    rect(g, 2, 4, 2, 11, "x")
    rect(g, 13, 4, 13, 11, "x")
    disc(g, 8.0, 8.0, 4.4, "x")
    disc(g, 8.0, 8.0, 3.8, "g")
    for r in range(4, 12):
        for c in range(2, 14):
            dx, dy = c + 0.5 - 8.0, r + 0.5 - 8.0
            d = math.sqrt(dx * dx + dy * dy)
            if 1.6 < d <= 3.7:
                ang = math.atan2(dy, dx)
                if ((ang + math.pi) / (math.pi / 2.0)) % 1.0 < 0.5:
                    g[r][c] = "S"
    disc(g, 8.0, 8.0, 1.7, "x")
    disc(g, 8.0, 8.0, 1.0, "C")
    for (c, r) in ((3, 5), (11, 5), (3, 10), (11, 10)):
        g[r][c] = "x"
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：散热槽 + 电机罩 + 紫铜电缆格兰头
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 3, 14, 12, "S")
    rect(g, 1, 3, 14, 3, "x")
    rect(g, 1, 3, 1, 12, "x")
    rect(g, 14, 3, 14, 12, "x")
    for r in (4, 6):
        rect(g, 3, r, 12, r, "x")
    rect(g, 3, 8, 12, 11, "g")
    rect(g, 4, 9, 11, 10, "S")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 5, 1, 10, 2, "g")
    rect(g, 7, 12, 8, 15, "C")
    rect(g, 6, 14, 9, 15, "c")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：竖向散热鳍片 + 侧面接管法兰
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 3, 14, 12, "s")
    rect(g, 1, 3, 14, 3, "x")
    rect(g, 1, 3, 1, 12, "x")
    rect(g, 14, 3, 14, 12, "x")
    for c in (4, 6, 8):
        rect(g, c, 4, c, 11, "x")
    disc(g, 11.5, 8.0, 2.6, "x")
    disc(g, 11.5, 8.0, 1.8, "S")
    disc(g, 11.5, 8.0, 0.9, "g")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 6, 1, 9, 2, "g")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：横向散热鳍片 + 紫铜弯管
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 3, 14, 12, "s")
    rect(g, 1, 3, 14, 3, "x")
    rect(g, 1, 3, 1, 12, "x")
    rect(g, 14, 3, 14, 12, "x")
    for r in (5, 7, 9):
        rect(g, 2, r, 13, r, "x")
    rect(g, 2, 10, 7, 11, "C")
    rect(g, 3, 11, 6, 11, "c")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 7, 1, 8, 2, "g")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：机壳顶板 + 出风筒格栅 + 四角螺栓
    g = blank("s")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    rect(g, 4, 4, 11, 11, "x")
    rect(g, 5, 5, 10, 10, "g")
    for r in (7, 9):
        rect(g, 6, r, 9, r, "S")
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底座底 + 地脚螺栓 + 排水孔
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.2, "g")
    rect(g, 7, 7, 8, 8, "x")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_tank_cap(_fin=None):
    out = {}
    # 南（正面）：底法兰 + 阀颈百叶 + 防雨帽檐（琥珀警示条）+ 放空管口
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 7, 11, 12, "s")
    rect(g, 4, 7, 4, 12, "x")
    rect(g, 11, 7, 11, 12, "x")
    rect(g, 6, 8, 9, 8, "g")
    rect(g, 6, 10, 9, 10, "g")
    rect(g, 2, 4, 13, 6, "S")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 2, 6, 13, 6, "x")
    rect(g, 4, 5, 6, 5, "A")
    rect(g, 9, 5, 11, 5, "A")
    rect(g, 5, 0, 10, 3, "s")
    rect(g, 5, 0, 10, 0, "x")
    rect(g, 5, 1, 10, 1, "S")
    rect(g, 7, 2, 8, 3, "g")
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：阀颈圆形泄压阀 + 帽檐 + 放空圆口
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 7, 11, 12, "S")
    rect(g, 4, 7, 4, 12, "x")
    rect(g, 11, 7, 11, 12, "x")
    disc(g, 8.0, 9.5, 2.4, "x")
    disc(g, 8.0, 9.5, 1.6, "S")
    disc(g, 8.0, 9.5, 0.8, "g")
    rect(g, 2, 4, 13, 6, "S")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 2, 6, 13, 6, "x")
    rect(g, 4, 5, 5, 5, "g")
    rect(g, 10, 5, 11, 5, "g")
    rect(g, 5, 0, 10, 3, "s")
    rect(g, 5, 0, 10, 0, "x")
    disc(g, 8.0, 2.0, 1.8, "g")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：侧面轮廓（竖肋 + 帽檐铆点）
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 7, 11, 12, "s")
    rect(g, 4, 7, 4, 12, "x")
    rect(g, 11, 7, 11, 12, "x")
    rect(g, 6, 8, 6, 12, "S")
    rect(g, 9, 8, 9, 12, "S")
    rect(g, 2, 4, 13, 6, "S")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 2, 6, 13, 6, "x")
    for c in (4, 7, 10):
        g[5][c] = "x"
        g[5][c + 1] = "x"
    rect(g, 5, 0, 10, 3, "s")
    rect(g, 5, 0, 10, 0, "x")
    rect(g, 5, 2, 10, 2, "S")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：侧面轮廓 + 紫铜放空旁路 + 琥珀小牌
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 7, 11, 12, "s")
    rect(g, 4, 7, 4, 12, "x")
    rect(g, 11, 7, 11, 12, "x")
    rect(g, 6, 8, 9, 9, "C")
    rect(g, 7, 10, 8, 12, "c")
    rect(g, 2, 4, 13, 6, "S")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 2, 6, 13, 6, "x")
    rect(g, 5, 5, 6, 5, "A")
    rect(g, 5, 0, 10, 3, "s")
    rect(g, 5, 0, 10, 0, "x")
    rect(g, 5, 2, 10, 2, "S")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：帽檐环 + 中央放空口 + 四角螺栓
    g = blank("s")
    outline(g, "x", 0)
    rect(g, 2, 2, 13, 13, "S")
    rect(g, 3, 3, 12, 12, "x")
    rect(g, 4, 4, 11, 11, "s")
    rect(g, 5, 5, 10, 10, "x")
    rect(g, 6, 6, 9, 9, "g")
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底法兰面 + 密封环 + 中央开口
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.8, "g")
    disc(g, 8.0, 8.0, 1.6, "x")
    out["down"] = _clean(["".join(r) for r in g])
    return out



# ═══════════════════════════════════════════════════════════════════════════
# 新件（2026-12-29 第 4 版）：rd / pr / ex / wt / dc / cp（每件只在布局用 1 格）
#   rd fcp_radiator     板式散热器 / 表冷器（芯体 + 两侧水室 + 顶出风筒，可托空冷风扇）
#   pr fcp_regulator    调压器 / 减压阀组（双膜头调压腔 + 顶阀杆 + 正面压力表）
#   ex fcp_exhaust      排气放空筒（满宽底法兰 + 百叶筒身 + 防雨裙 / 帽）
#   wt fcp_water_tank   副产水储罐（方罐 + 正面水位观察窗 + 顶部人孔 + 东侧出水口）
#   dc fcp_dc_box       直流汇流箱（柜体 + 凸出门板：断路器 / 铜汇流排 / 指示灯 + 顶走线罩）
#   cp fcp_compressor   氢气循环压缩机（电机筒 + 蜗壳压头 + 顶出气口 + 东出气嘴）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_radiator(_fin=None):
    out = {}
    # 南（正面）：密集水平翅片芯体 + 两侧水室 + 顶出风筒
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    # 芯体 cols 1..14 rows 3..12
    for r in range(3, 13):
        ch = "S" if (r % 2 == 1) else "x"
        rect(g, 1, r, 14, r, ch)
    rect(g, 1, 3, 1, 12, "x")
    rect(g, 14, 3, 14, 12, "x")
    for c in (4, 7, 10):
        rect(g, c, 3, c, 12, "g")
    # 两侧水室：col 0 = 东水室 / col 15 = 西水室
    for c in (0, 15):
        rect(g, c, 3, c, 11, "S")
        for r in (4, 8):
            g[r][c] = "x"
    # 顶出风筒 rows 0..2 cols 4..11
    rect(g, 4, 0, 11, 2, "s")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 5, 1, 10, 2, "g")
    rect(g, 7, 1, 8, 2, "S")
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：竖向翅片 + 紫铜集管 + 顶出风筒
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    for c in range(1, 15):
        ch = "S" if (c % 2 == 0) else "x"
        rect(g, c, 3, c, 12, ch)
    rect(g, 1, 3, 14, 4, "x")
    rect(g, 2, 6, 13, 7, "C")
    rect(g, 2, 7, 13, 7, "c")
    for c in (0, 15):
        rect(g, c, 3, c, 11, "S")
        for r in (5, 9):
            g[r][c] = "x"
    rect(g, 4, 0, 11, 2, "s")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 5, 1, 10, 2, "g")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：东水室端面 + 侧面接管法兰
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 2, 4, 13, 12, "s")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 2, 12, 13, 12, "x")
    rect(g, 2, 4, 2, 12, "x")
    rect(g, 13, 4, 13, 12, "x")
    rect(g, 4, 5, 4, 11, "S")
    disc(g, 9.5, 8.0, 2.6, "x")
    disc(g, 9.5, 8.0, 1.8, "S")
    disc(g, 9.5, 8.0, 0.9, "g")
    rect(g, 4, 0, 11, 3, "s")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 6, 1, 9, 2, "g")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：西水室端面 + 紫铜放水阀手轮
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 2, 4, 13, 12, "s")
    rect(g, 2, 4, 13, 4, "x")
    rect(g, 2, 12, 13, 12, "x")
    rect(g, 2, 4, 2, 12, "x")
    rect(g, 13, 4, 13, 12, "x")
    rect(g, 11, 5, 11, 11, "S")
    disc(g, 6.5, 8.0, 2.8, "x")
    disc(g, 6.5, 8.0, 2.0, "C")
    disc(g, 6.5, 8.0, 1.0, "x")
    rect(g, 4, 0, 11, 3, "s")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 7, 1, 8, 2, "g")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：芯体顶面 + 出风筒方口 + 四角螺栓
    g = blank("s")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for r in range(3, 13, 3):
        rect(g, 2, r, 13, r, "x")
    rect(g, 4, 4, 11, 11, "x")
    rect(g, 5, 5, 10, 10, "g")
    for r in (6, 8):
        rect(g, 6, r, 9, r, "S")
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底座底 + 地脚螺栓 + 中央排水孔
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.4, "g")
    rect(g, 7, 7, 8, 8, "x")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_regulator(_fin=None):
    out = {}
    # 南（正面）：双膜头调压腔（左右各一）+ 正面压力表 + 顶阀杆
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    # 双膜头 rows 3..8：东头 cols 1..6 / 西头 cols 9..14
    for cx in (4.0, 12.0):
        disc(g, cx, 6.0, 3.3, "x")
        disc(g, cx, 6.0, 2.6, "s")
        disc(g, cx, 6.0, 1.5, "S")
        disc(g, cx, 6.0, 0.7, "C")
    # 阀体 rows 9..12 cols 3..12
    rect(g, 3, 9, 12, 12, "S")
    rect(g, 3, 9, 3, 12, "x")
    rect(g, 12, 9, 12, 12, "x")
    rect(g, 3, 12, 12, 12, "x")
    g[10][4] = "g"
    g[11][4] = "g"
    g[10][11] = "g"
    g[11][11] = "g"
    # 正面压力表盘 box cols 5..10 rows 9..11
    rect(g, 5, 9, 10, 11, "x")
    disc(g, 8.0, 10.3, 1.6, "s")
    disc(g, 8.0, 10.3, 1.0, "C")
    g[9][8] = "x"
    rect(g, 6, 0, 9, 2, "s")
    rect(g, 6, 0, 9, 0, "x")
    rect(g, 7, 1, 8, 1, "S")
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：双膜头背壳（竖肋）+ 出口法兰 + 顶阀杆
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    for c0 in (1, 9):
        rect(g, c0, 3, c0 + 5, 8, "s")
        rect(g, c0, 3, c0, 8, "x")
        rect(g, c0 + 5, 3, c0 + 5, 8, "x")
        rect(g, c0, 3, c0 + 5, 3, "x")
        for cc in (c0 + 2, c0 + 3):
            rect(g, cc, 4, cc, 7, "S")
    rect(g, 3, 9, 12, 12, "S")
    rect(g, 3, 9, 3, 12, "x")
    rect(g, 12, 9, 12, 12, "x")
    disc(g, 8.0, 10.5, 2.3, "x")
    disc(g, 8.0, 10.5, 1.5, "s")
    disc(g, 8.0, 10.5, 0.7, "g")
    rect(g, 6, 0, 9, 2, "s")
    rect(g, 6, 0, 9, 0, "x")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：东膜头侧面 + 紫铜出口弯管
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 3, 11, 8, "s")
    rect(g, 4, 3, 11, 3, "x")
    rect(g, 4, 8, 11, 8, "x")
    rect(g, 4, 3, 4, 8, "x")
    rect(g, 11, 3, 11, 8, "x")
    disc(g, 8.0, 5.5, 2.0, "x")
    disc(g, 8.0, 5.5, 1.2, "S")
    g[5][8] = "x"
    rect(g, 5, 9, 10, 12, "s")
    rect(g, 5, 9, 10, 9, "x")
    rect(g, 5, 12, 10, 12, "x")
    rect(g, 6, 10, 9, 11, "C")
    rect(g, 7, 10, 8, 10, "c")
    rect(g, 6, 0, 9, 2, "s")
    rect(g, 6, 0, 9, 0, "x")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：西膜头侧面 + 紫铜手轮
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 3, 11, 8, "s")
    rect(g, 4, 3, 11, 3, "x")
    rect(g, 4, 8, 11, 8, "x")
    rect(g, 4, 3, 4, 8, "x")
    rect(g, 11, 3, 11, 8, "x")
    disc(g, 8.0, 5.5, 2.2, "x")
    disc(g, 8.0, 5.5, 1.4, "S")
    rect(g, 5, 9, 10, 12, "s")
    rect(g, 5, 9, 10, 9, "x")
    rect(g, 5, 12, 10, 12, "x")
    disc(g, 8.0, 10.5, 2.0, "C")
    disc(g, 8.0, 10.5, 1.0, "s")
    disc(g, 8.0, 10.5, 0.6, "x")
    rect(g, 6, 0, 9, 2, "s")
    rect(g, 6, 0, 9, 0, "x")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：双膜头圆顶 + 中央阀杆座 + 四角螺栓
    g = blank("s")
    outline(g, "x", 0)
    rect(g, 2, 2, 13, 13, "s")
    for cx in (4.5, 11.5):
        disc(g, cx, 8.0, 3.2, "x")
        disc(g, cx, 8.0, 2.4, "S")
        disc(g, cx, 8.0, 1.2, "s")
    rect(g, 6, 6, 9, 9, "x")
    rect(g, 7, 7, 8, 8, "C")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底法兰底 + 密封环 + 中央配气孔
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.8, "g")
    disc(g, 8.0, 8.0, 1.5, "x")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_exhaust(_fin=None):
    out = {}
    # 南（正面）：百叶筒身 + 防雨裙（琥珀警示条）+ 防雨帽
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 4, 11, 12, "s")
    rect(g, 4, 4, 4, 12, "x")
    rect(g, 11, 4, 11, 12, "x")
    rect(g, 4, 5, 11, 5, "S")
    rect(g, 4, 11, 11, 11, "S")
    for r in (6, 8, 10):
        rect(g, 6, r, 9, r, "g")
    rect(g, 2, 2, 13, 3, "S")
    rect(g, 2, 2, 13, 2, "x")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 4, 3, 6, 3, "A")
    rect(g, 9, 3, 11, 3, "A")
    rect(g, 3, 0, 12, 1, "S")
    rect(g, 3, 0, 12, 0, "x")
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：圆形泄压挡板 + 筒身箍 + 防雨帽
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 4, 11, 12, "S")
    rect(g, 4, 4, 4, 12, "x")
    rect(g, 11, 4, 11, 12, "x")
    rect(g, 4, 5, 11, 5, "x")
    disc(g, 8.0, 8.0, 2.8, "x")
    disc(g, 8.0, 8.0, 2.0, "s")
    disc(g, 8.0, 8.0, 1.0, "g")
    rect(g, 2, 2, 13, 3, "S")
    rect(g, 2, 2, 13, 2, "x")
    rect(g, 2, 3, 13, 3, "x")
    for c in (4, 9):
        g[2][c] = "x"
        g[2][c + 1] = "x"
    rect(g, 3, 0, 12, 1, "S")
    rect(g, 3, 0, 12, 0, "x")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：竖向百叶 + 筒箍
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 4, 11, 12, "s")
    rect(g, 4, 4, 4, 12, "x")
    rect(g, 11, 4, 11, 12, "x")
    rect(g, 4, 5, 11, 5, "S")
    rect(g, 4, 11, 11, 11, "S")
    for c in (6, 8):
        rect(g, c, 6, c, 10, "g")
    rect(g, 2, 2, 13, 3, "S")
    rect(g, 2, 2, 13, 2, "x")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 3, 0, 12, 1, "S")
    rect(g, 3, 0, 12, 0, "x")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：侧面取样口（紫铜）+ 焊缝
    g = blank("s")
    _skirt(g, (2, 5, 8, 11, 13))
    rect(g, 4, 4, 11, 12, "s")
    rect(g, 4, 4, 4, 12, "x")
    rect(g, 11, 4, 11, 12, "x")
    rect(g, 11, 5, 11, 11, "S")
    rect(g, 5, 6, 9, 7, "C")
    rect(g, 6, 7, 8, 7, "c")
    rect(g, 2, 2, 13, 3, "S")
    rect(g, 2, 2, 13, 2, "x")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 3, 0, 12, 1, "S")
    rect(g, 3, 0, 12, 0, "x")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：防雨帽顶 + 中央放空口 + 四角螺栓
    g = blank("s")
    outline(g, "x", 0)
    rect(g, 2, 2, 13, 13, "S")
    rect(g, 3, 3, 12, 12, "x")
    rect(g, 4, 4, 11, 11, "s")
    disc(g, 8.0, 8.0, 2.9, "x")
    disc(g, 8.0, 8.0, 1.9, "g")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底法兰底 + 气道开口
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 3.0, "g")
    disc(g, 8.0, 8.0, 1.8, "x")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_water_tank(_fin=None):
    out = {}
    # 南（正面）：方罐 + 蓝青水位观察窗（可见液面）+ 顶部人孔
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 2, 14, 12, "s")
    rect(g, 1, 2, 1, 12, "x")
    rect(g, 14, 2, 14, 12, "x")
    rect(g, 1, 2, 14, 2, "S")
    rect(g, 1, 12, 14, 12, "x")
    # 顶部人孔 rows 0..1 cols 4..11
    rect(g, 4, 0, 11, 1, "S")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 6, 1, 9, 1, "x")
    # 观察窗框 box cols 4..11 rows 4..10
    rect(g, 4, 4, 11, 10, "x")
    rect(g, 5, 5, 10, 9, "g")
    rect(g, 5, 7, 10, 9, "3")
    rect(g, 5, 7, 10, 7, "5")
    rect(g, 6, 8, 7, 8, "4")
    rect(g, 9, 8, 10, 9, "4")
    g[8][11] = "S"
    g[9][11] = "S"
    g[6][11] = "S"
    # 东侧出水短管南面 col 0 rows 5..10
    rect(g, 0, 5, 0, 10, "S")
    g[5][0] = "x"
    g[10][0] = "x"
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：爬梯 + 紫铜排水阀 + 琥珀警示牌
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 2, 14, 12, "s")
    rect(g, 1, 2, 1, 12, "x")
    rect(g, 14, 2, 14, 12, "x")
    rect(g, 1, 2, 14, 2, "S")
    rect(g, 1, 12, 14, 12, "x")
    rect(g, 4, 0, 11, 1, "S")
    rect(g, 4, 0, 11, 0, "x")
    for c in (7, 8):
        rect(g, c, 3, c, 11, "S")
    for r in (4, 6, 8, 10):
        rect(g, 7, r, 8, r, "x")
    rect(g, 4, 5, 5, 7, "A")
    disc(g, 4.0, 10.0, 1.9, "C")
    disc(g, 4.0, 10.0, 1.0, "x")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：侧面 + 东侧出水口法兰
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 2, 14, 12, "s")
    rect(g, 1, 2, 1, 12, "x")
    rect(g, 14, 2, 14, 12, "x")
    rect(g, 1, 2, 14, 2, "S")
    rect(g, 1, 12, 14, 12, "x")
    rect(g, 4, 0, 11, 1, "S")
    rect(g, 4, 0, 11, 0, "x")
    # 出水口 box cols 5..10 rows 5..10
    rect(g, 5, 5, 10, 10, "x")
    disc(g, 8.0, 8.0, 2.2, "C")
    disc(g, 8.0, 8.0, 1.2, "3")
    rect(g, 7, 7, 8, 8, "c")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：侧面 + 方形人孔盖 + 液位刻度
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 1, 2, 14, 12, "s")
    rect(g, 1, 2, 1, 12, "x")
    rect(g, 14, 2, 14, 12, "x")
    rect(g, 1, 2, 14, 2, "S")
    rect(g, 1, 12, 14, 12, "x")
    rect(g, 4, 0, 11, 1, "S")
    rect(g, 4, 0, 11, 0, "x")
    rect(g, 3, 4, 8, 9, "S")
    rect(g, 3, 4, 8, 4, "x")
    rect(g, 3, 9, 8, 9, "x")
    rect(g, 3, 4, 3, 9, "x")
    rect(g, 8, 4, 8, 9, "x")
    rect(g, 5, 6, 6, 7, "x")
    rect(g, 10, 5, 11, 8, "3")
    rect(g, 10, 5, 11, 5, "5")
    rect(g, 10, 8, 11, 8, "g")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：罐顶 + 人孔盖 + 四角螺栓
    g = blank("s")
    outline(g, "x", 0)
    rect(g, 2, 2, 13, 13, "S")
    rect(g, 3, 3, 12, 12, "s")
    rect(g, 4, 4, 11, 11, "x")
    rect(g, 5, 5, 10, 10, "g")
    for r in (6, 8):
        rect(g, 6, r, 9, r, "S")
    for (c, r) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底座底 + 地脚 + 排水塞
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.6, "g")
    disc(g, 8.0, 8.0, 1.5, "C")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_dc_box(_fin=None):
    out = {}
    # 南（正面）：柜体 + 凸出门板（断路器拨杆 / 铜汇流排 / 指示灯）+ 顶走线罩
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 3, 2, 12, 12, "s")
    rect(g, 3, 2, 12, 2, "x")
    rect(g, 3, 2, 3, 12, "x")
    rect(g, 12, 2, 12, 12, "x")
    # 顶部指示灯 row 3
    g[3][5] = "A"
    g[3][6] = "A"
    g[3][8] = "C"
    g[3][9] = "C"
    # 门板 rows 4..10 cols 3..12
    rect(g, 3, 4, 12, 10, "x")
    rect(g, 4, 5, 11, 9, "s")
    # 断路器拨杆 rows 5..6
    for c0 in (4, 6, 8, 10):
        rect(g, c0, 5, c0 + 1, 6, "g")
        g[5][c0] = "S"
        g[6][c0 + 1] = "S"
    # 铜汇流排 row 7
    rect(g, 4, 7, 11, 7, "C")
    rect(g, 5, 7, 6, 7, "c")
    rect(g, 9, 7, 10, 7, "c")
    # 标签 + 把手 rows 8..9
    rect(g, 5, 8, 9, 9, "x")
    rect(g, 4, 8, 4, 9, "C")
    rect(g, 11, 8, 11, 9, "x")
    # 顶走线罩 rows 0..1 cols 5..10
    rect(g, 5, 0, 10, 1, "s")
    rect(g, 5, 0, 10, 0, "x")
    rect(g, 7, 1, 8, 1, "g")
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：安装梁 + 竖向散热槽 + 紫铜电缆格兰头 + 警示牌
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 3, 2, 12, 12, "S")
    rect(g, 3, 2, 12, 2, "x")
    rect(g, 3, 2, 3, 12, "x")
    rect(g, 12, 2, 12, 12, "x")
    for c in (5, 7, 9):
        rect(g, c, 3, c, 7, "x")
    rect(g, 5, 3, 9, 4, "x")
    rect(g, 5, 8, 6, 9, "A")
    disc(g, 4.5, 10.5, 1.4, "C")
    disc(g, 8.0, 10.5, 1.4, "C")
    disc(g, 11.0, 10.5, 1.4, "c")
    rect(g, 5, 0, 10, 1, "s")
    rect(g, 5, 0, 10, 0, "x")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：侧面散热鳍 + 紫铜馈线管
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 3, 2, 12, 12, "s")
    rect(g, 3, 2, 12, 2, "x")
    rect(g, 3, 2, 3, 12, "x")
    rect(g, 12, 2, 12, 12, "x")
    for r in (4, 6, 8, 10):
        rect(g, 4, r, 7, r, "x")
    rect(g, 9, 4, 11, 10, "C")
    rect(g, 9, 5, 11, 5, "c")
    rect(g, 9, 9, 11, 9, "c")
    rect(g, 5, 0, 10, 1, "s")
    rect(g, 5, 0, 10, 0, "x")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：三付门铰链 + 接地铜排 + 琥珀警示牌
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 3, 2, 12, 12, "s")
    rect(g, 3, 2, 12, 2, "x")
    rect(g, 3, 2, 3, 12, "x")
    rect(g, 12, 2, 12, 12, "x")
    for r0 in (4, 7, 10):
        rect(g, 10, r0, 11, r0 + 1, "x")
    rect(g, 5, 5, 8, 8, "A")
    rect(g, 6, 6, 7, 7, "x")
    rect(g, 5, 10, 8, 11, "C")
    rect(g, 6, 10, 7, 11, "c")
    rect(g, 5, 0, 10, 1, "s")
    rect(g, 5, 0, 10, 0, "x")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：柜顶 + 走线罩方口 + 四角螺栓
    g = blank("s")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    rect(g, 4, 4, 11, 11, "x")
    rect(g, 5, 5, 10, 10, "g")
    for r in (7, 9):
        rect(g, 6, r, 9, r, "S")
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底座底 + 进线孔 + 地脚
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.4, "g")
    rect(g, 7, 7, 8, 8, "x")
    out["down"] = _clean(["".join(r) for r in g])
    return out


def _tex_compressor(_fin=None):
    out = {}
    # 南（正面）：西侧电机筒（冷却鳍 + 接线盒）+ 东侧蜗壳压头（圆端盖）+ 顶出气口
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    # 压头 cols 1..6 rows 3..12
    rect(g, 1, 3, 6, 12, "s")
    rect(g, 1, 3, 1, 12, "x")
    rect(g, 6, 3, 6, 12, "x")
    rect(g, 1, 3, 6, 3, "x")
    disc(g, 4.0, 8.0, 2.8, "x")
    disc(g, 4.0, 8.0, 2.0, "s")
    disc(g, 4.0, 8.0, 1.1, "C")
    disc(g, 4.0, 8.0, 0.6, "x")
    # 电机 cols 7..14 rows 5..12
    rect(g, 7, 5, 14, 12, "s")
    rect(g, 7, 5, 14, 5, "S")
    rect(g, 7, 12, 14, 12, "x")
    for c in (8, 10, 12, 14):
        rect(g, c, 6, c, 11, "x")
    rect(g, 9, 6, 11, 7, "g")
    g[6][10] = "A"
    # 顶出气口 rows 0..2 cols 5..10
    rect(g, 5, 0, 10, 2, "s")
    rect(g, 5, 0, 10, 0, "x")
    rect(g, 6, 1, 9, 2, "g")
    rect(g, 6, 2, 9, 2, "S")
    # 东侧出气嘴 col 0 rows 5..9
    rect(g, 0, 5, 0, 9, "S")
    g[5][0] = "x"
    g[9][0] = "x"
    out["south"] = _clean(["".join(r) for r in g])

    # 北（背面）：压头加强肋 + 电机风扇罩 + 顶部出气口
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 2, 3, 13, 12, "s")
    rect(g, 2, 3, 2, 12, "x")
    rect(g, 13, 3, 13, 12, "x")
    rect(g, 2, 3, 13, 3, "x")
    disc(g, 8.0, 8.0, 3.4, "x")
    disc(g, 8.0, 8.0, 2.6, "s")
    disc(g, 8.0, 8.0, 1.8, "g")
    rect(g, 7, 5, 8, 11, "S")
    rect(g, 5, 7, 10, 8, "S")
    for c in (4, 11):
        rect(g, c, 4, c, 11, "x")
    rect(g, 5, 0, 10, 2, "s")
    rect(g, 5, 0, 10, 0, "x")
    rect(g, 6, 1, 9, 2, "g")
    out["north"] = _clean(["".join(r) for r in g])

    # 东（+X）：蜗壳端盖圆盘 + 螺栓
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 2, 3, 13, 12, "s")
    rect(g, 2, 3, 13, 3, "x")
    rect(g, 2, 3, 2, 12, "x")
    rect(g, 13, 3, 13, 12, "x")
    disc(g, 8.0, 8.0, 4.2, "x")
    disc(g, 8.0, 8.0, 3.3, "s")
    disc(g, 8.0, 8.0, 2.2, "S")
    disc(g, 8.0, 8.0, 1.0, "C")
    for (c, r) in ((3, 4), (12, 4), (3, 11), (12, 11)):
        rect(g, c, r, c + 1, r + 1, "x")
    rect(g, 5, 0, 10, 2, "s")
    rect(g, 5, 0, 10, 0, "x")
    out["east"] = _clean(["".join(r) for r in g])

    # 西（-X）：电机尾罩格栅 + 螺栓
    g = blank("s")
    _skirt(g, (2, 5, 10, 13))
    rect(g, 3, 4, 12, 12, "s")
    rect(g, 3, 4, 12, 4, "x")
    rect(g, 3, 12, 12, 12, "x")
    rect(g, 3, 4, 3, 12, "x")
    rect(g, 12, 4, 12, 12, "x")
    disc(g, 8.0, 8.5, 2.8, "x")
    disc(g, 8.0, 8.5, 2.0, "g")
    rect(g, 7, 6, 8, 10, "S")
    rect(g, 6, 8, 9, 8, "S")
    rect(g, 5, 0, 10, 2, "s")
    rect(g, 5, 0, 10, 0, "x")
    out["west"] = _clean(["".join(r) for r in g])

    # 上（+Y）：压头顶 + 电机顶鳍 + 出气口 + 四角螺栓
    g = blank("s")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    disc(g, 4.5, 8.0, 2.6, "x")
    disc(g, 4.5, 8.0, 1.6, "S")
    for r in (4, 6, 8, 10):
        rect(g, 9, r, 13, r, "x")
    rect(g, 5, 5, 10, 10, "x")
    rect(g, 6, 6, 9, 9, "g")
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "x")
    out["up"] = _clean(["".join(r) for r in g])

    # 下（-Y）：底座底 + 地脚螺栓 + 中央放油孔
    g = blank("x")
    rect(g, 1, 1, 14, 14, "s")
    outline(g, "x", 1)
    for (c, r) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "S")
    disc(g, 8.0, 8.0, 2.4, "g")
    rect(g, 7, 7, 8, 8, "C")
    out["down"] = _clean(["".join(r) for r in g])
    return out


# ═══════════════════════════════════════════════════════════════════════════
# SPECIAL 表（先放两件；其余追加在下方）
# ═══════════════════════════════════════════════════════════════════════════
SPECIAL = [
    dict(pid="fcp_stack", token="fs", zh="燃料电池堆·下", en="Fuel Cell Stack (Lower)", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 2, 16), (1, 2, 1, 15, 16, 15), (15, 9, 5, 16, 12, 11), (0, 5, 6, 1, 11, 10)],
         desc="燃料电池堆下段：钢底端板 + 石墨/紫铜叠片芯（正面可见铜集流与石墨双极板交替 13 层、两侧钢拉杆）+ 东侧输出铜母排耳 + 西侧冷却水观察口。",
         tex=_tex_stack_lower),
    dict(pid="fcp_stack_top", token="fu", zh="燃料电池堆·上", en="Fuel Cell Stack (Upper)", facing="4",
         conn={}, border_pal="steel",
         boxes=[(1, 0, 1, 15, 12, 15), (0, 12, 0, 16, 14, 16), (5, 14, 5, 11, 16, 11),
                (1, 14, 1, 3, 16, 3), (13, 14, 1, 15, 16, 3), (1, 14, 13, 3, 16, 15), (13, 14, 13, 15, 16, 15)],
         desc="燃料电池堆上段：叠片芯上段 + 钢上端板 + 顶部铜正极汇流座 + 四角拉杆螺帽；北面泄压口，顶面铜极座与排气孔。",
         tex=_tex_stack_upper),
    dict(pid="fcp_humidifier", token="fh", zh="增湿配气器", en="Gas Humidifier & Regulator", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 4, 16), (2, 4, 3, 7, 16, 13), (9, 4, 3, 14, 16, 13), (7, 11, 6, 9, 14, 10)],
         desc="增湿配气器：钢配气基座 + 西 H₂ / 东 O₂ 双增湿筒（各带圆形压力表与指示条）+ 顶部平衡桥；东侧 O₂ 进气法兰、西侧 H₂ 进气法兰，顶面双筒帽。",
         tex=_tex_humidifier),
    dict(pid="fcp_separator", token="fw", zh="气水分离器", en="Water Separator", facing="4",
         conn={}, border_pal="steel",
         boxes=[(5, 0, 5, 11, 2, 11), (2, 2, 2, 14, 12, 14), (4, 12, 4, 12, 15, 12), (7, 15, 7, 9, 16, 9),
                (14, 5, 6, 16, 11, 10)],
         desc="气水分离器：裙座 + 圆柱筒体 + 上封头 + 顶部放空短管 + 东侧排水短管（接电堆西侧）；正面蓝青水位观察窗（可见液面），背面散热肋 + 紫铜排水塞，西侧紫铜手轮阀。",
         tex=_tex_separator),
    dict(pid="fcp_inverter", token="fi", zh="逆变控制柜", en="Inverter Cabinet", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 14, 15), (2, 2, 15, 14, 12, 16), (3, 14, 3, 13, 16, 13)],
         desc="逆变控制柜：暖瓷柜体 + 正面凸出门板（蓝青显示屏带波形、状态灯、百叶、把手）+ 顶部风罩格栅；背面竖向散热槽 + 双铜电缆格兰头，东侧铜母排接线板，西侧门铰链 + 琥珀警示牌。",
         tex=_tex_inverter),
    dict(pid="fcp_h2_tank", token="h2", zh="H₂ 缓冲罐", en="H₂ Buffer Tank", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (2, 3, 2, 14, 13, 14), (4, 13, 4, 12, 15, 12),
                (6, 15, 6, 10, 16, 10), (5, 5, 14, 11, 10, 16)],
         desc="H₂ 缓冲罐：满宽钢裙座 + 立式圆筒（氢青识别带、竖高光）+ 肩部封头 + 顶部出气短管 + 正面压力表盒；背面圆形补气法兰，东侧紫铜安全阀接管，西侧紫铜放空手轮。",
         tex=_tex_h2_tank),
    dict(pid="fcp_o2_tank", token="o2", zh="O₂ 缓冲罐", en="O₂ Buffer Tank", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (1, 3, 1, 15, 8, 15), (2, 8, 2, 14, 12, 14),
                (3, 12, 3, 13, 15, 13), (6, 15, 6, 10, 16, 10),
                (15, 4, 5, 16, 8, 11), (4, 5, 15, 12, 10, 16)],
         desc="O₂ 缓冲罐：满宽钢座板 + 两级台阶方筒（氧蓝识别带）+ 封头 + 顶部出气短管 + 正面压力表盘盒；东侧氧蓝阀座圆盘，西侧方形人孔盖 + 琥珀警示牌，背面补气法兰。",
         tex=_tex_o2_tank),
    dict(pid="fcp_cooling_fan", token="cf", zh="空冷散热风扇", en="Air Cooling Fan", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (1, 3, 1, 15, 13, 15), (2, 4, 15, 14, 12, 16), (4, 13, 4, 12, 16, 12)],
         desc="空冷散热风扇：满宽钢底座 + 机壳散热芯体 + 正面圆形风扇护罩（同心护圈 + 4 叶片 + 紫铜轮毂）+ 顶部出风筒；背面电机罩 + 紫铜电缆格兰头，东西侧面散热鳍片 + 接管，顶面格栅。",
         tex=_tex_cooling_fan),
    dict(pid="fcp_tank_cap", token="tc", zh="储罐顶帽", en="Tank Vent Cap", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (4, 3, 4, 12, 9, 12), (2, 9, 2, 14, 12, 14), (5, 12, 5, 11, 16, 11)],
         desc="储罐顶帽 / 放空罩：满宽底法兰 + 阀颈百叶 + 防雨帽檐（正面琥珀警示条）+ 放空短管；背面圆形泄压阀，东侧竖肋与帽檐铆点，西侧紫铜放空旁路，顶面中央放空口。",
         tex=_tex_tank_cap),
    dict(pid="fcp_radiator", token="rd", zh="板式散热器", en="Plate Fin Radiator", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (1, 3, 1, 15, 13, 15), (0, 3, 2, 1, 12, 14), (15, 3, 2, 16, 12, 14),
                (4, 13, 4, 12, 16, 12)],
         desc="板式散热器 / 表冷器：满宽钢底座 + 水平翅片芯体（正面密集翅片 + 竖向拉杆）+ 东 / 西两侧水室 + 顶部出风筒（贴 y=16，可托上层空冷风扇）；背面竖翅 + 紫铜集管，西侧紫铜放水手轮。",
         tex=_tex_radiator),
    dict(pid="fcp_regulator", token="pr", zh="调压器", en="Gas Pressure Regulator", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (3, 3, 5, 13, 7, 11), (1, 7, 4, 7, 13, 12), (9, 7, 4, 15, 13, 12),
                (6, 13, 6, 10, 16, 10), (5, 4, 11, 11, 7, 16)],
         desc="调压器 / 减压阀组：满宽底法兰 + 下阀体 + 东 / 西双膜头调压腔 + 顶部阀杆座（贴 y=16）+ 正面压力表盘；背面出口法兰，东侧紫铜出口弯管，西侧紫铜手轮。",
         tex=_tex_regulator),
    dict(pid="fcp_exhaust", token="ex", zh="排气放空筒", en="Exhaust Vent Stack", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (4, 3, 4, 12, 12, 12), (2, 12, 2, 14, 14, 14), (3, 14, 3, 13, 16, 13)],
         desc="排气放空筒：满宽底法兰 + 细高筒身（正面百叶、筒箍）+ 防雨裙（正面琥珀警示条）+ 防雨帽（贴 y=16）；背面圆形泄压挡板，西侧紫铜取样口，顶面中央放空口。",
         tex=_tex_exhaust),
    dict(pid="fcp_water_tank", token="wt", zh="副产水储罐", en="Product Water Tank", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (1, 3, 1, 15, 14, 15), (4, 14, 4, 12, 16, 12),
                (4, 5, 15, 12, 12, 16), (15, 5, 5, 16, 11, 11)],
         desc="副产水储罐：满宽钢底座 + 方罐体 + 顶部人孔（贴 y=16）+ 正面蓝青水位观察窗（可见液面与液位刻度）+ 东侧出水口法兰；背面爬梯 + 紫铜排水阀 + 琥珀警示牌，西侧人孔盖 + 液位标尺。",
         tex=_tex_water_tank),
    dict(pid="fcp_dc_box", token="dc", zh="直流汇流箱", en="DC Combiner Box", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (1, 3, 2, 15, 14, 13), (3, 5, 13, 13, 12, 16), (5, 14, 5, 11, 16, 11)],
         desc="直流汇流箱 / 配电箱：满宽钢底座 + 钢灰柜体 + 正面凸出门板（4 路断路器拨杆 + 紫铜汇流排 + 指示灯 / 标签 / 把手）+ 顶部走线罩；背面散热槽 + 三只紫铜电缆格兰头 + 琥珀警示牌，东侧散热鳍 + 紫铜馈线管，西侧门铰链 + 接地铜排。",
         tex=_tex_dc_box),
    dict(pid="fcp_compressor", token="cp", zh="氢气循环压缩机", en="H₂ Recirculation Compressor", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 3, 16), (1, 3, 3, 9, 11, 13), (9, 3, 2, 15, 13, 14), (5, 13, 6, 11, 16, 10),
                (15, 6, 6, 16, 11, 10)],
         desc="氢气循环压缩机：满宽钢底座 + 西侧电机筒（冷却鳍 + 接线盒）+ 东侧蜗壳压头（圆形端盖 + 紫铜轮毂）+ 顶部出气口（贴 y=16）+ 东侧出气嘴（接 H₂ 缓冲罐）；背面风扇罩 + 加强肋，西侧电机尾罩格栅。",
         tex=_tex_compressor),
]

if __name__ == "__main__":
    for p in SPECIAL:
        r = p["tex"](None)
        for f, gg in r.items():
            cols = {c for row in gg for c in row}
            print("%s/%s: colors=%d" % (p["pid"], f, len(cols)))
