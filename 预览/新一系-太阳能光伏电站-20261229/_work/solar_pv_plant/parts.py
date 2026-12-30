# -*- coding: utf-8 -*-
"""solar_pv_plant 太阳能光伏电站 专属特殊件（新一系 · 2026-12-29 · 返工 v6：光敏传感器式下 1/4 薄板 + 通用全方块承托环 + 4 角柱）。

3 件全新专属件（全部 v5s_spv_* / pid spv_* / 全新盒表与每面 16×16 独立手绘贴图；承托环与柱脚底座都用 v5 通用件 dz）：
  pv 光伏板·标准段 PV Panel            —— 类原版光敏传感器的薄型平板，只占所在格下部 1/4（y=0..4，4px 高）：
      四边矮边框（全高 4px 的 1px 宽铝框环）+ 框内 1px 内底板 + 14×14 玻璃电池板（顶面 y=3，低于框顶 1px）。
      顶面整格 16×16 = 1px 铝框环 + 14×14 深蓝电池片 2×2 大格（棋盘格）+ 银栅线 + 斜向玻璃反光；
      N/E/S/W 侧面贴图只在下方 4 行（rows 12..15）画薄边（铝框 + 铜汇流 / 琥珀铭牌 / 警示条）；
      底面整格画背板（电池背面网格 + 背肋 + 接线盒 + 安装压块 + 铜电缆）。板底 y=0 直接贴 y=3 承托环顶面。
  pe 光伏板·汇流端 PV Panel (Junction End) —— 同形下 1/4 薄板，但顶面 2×2 窄大格电池片 + 东侧铜汇流排（cols 12..13）；
      侧面薄边画铜排引出 / 铜母排板（东侧面）+ 琥珀铭牌；底面背板 + 铜电缆。
  tr 高架支架 Elevated Trestle         —— 角柱（布局恰 4 根，落在 y=0 的 4 个柱脚格 dz:porcelain / K / FE / dz:porcelain 上）：
      底法兰（全格 16×16×2 底板）+ 四向斜撑 + 钢立柱 + 柱帽 + 顶托梁；y=0..16 贯通，顶托梁托住 y=3 承托环 dz:steel。
（东北 / 西北两个非接口柱脚都用普通地台 dz:porcelain（统一饰面）。）

朝向约定：三件均 facing="4"，按「南面 = 正面、东面 = +X」手绘；布局一律以 :N（facing 0 不旋转）摆放，
渲染器对特殊件按盒面矩形抠 UV（绝对面投影），因此贴图按整格 16×16 的立面 / 平面画。
色板：深蓝光伏玻璃 gblue（1/2/3/4/5）· 钢 / 铝框 steel（k/x/s/S/H）· 暖瓷 porcelain（p/P/Q）·
紫铜 copper（b/c/C/V）· 石墨 graphite（g/G/N）· 琥珀 A。每面 3–7 色、无孤立像素、亮部 ≤ 238、六面互不雷同。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

# ── 字符 → 颜色（统一字符表；每面实际用到的去重颜色 3–7）────────────────────
HEX = {
    # 深蓝光伏玻璃（v5 gblue 色阶，深 → 亮）
    "1": "#1a3c52", "2": "#2a5873", "3": "#417a98", "4": "#6fa6c0", "5": "#a8d2e2",
    # 钢 / 铝框（v5 steel 色阶）
    "k": "#4f544b", "x": "#5c6158", "s": "#8f9488", "S": "#a3a89b", "H": "#b2b6a8",
    # 暖瓷（v5 porcelain 色阶）
    "p": "#9f947b", "P": "#d3c8aa", "Q": "#e7dcbd",
    # 紫铜（v5 copper 色阶）
    "b": "#3e1f0d", "c": "#733d1e", "C": "#cf8353", "V": "#e6a87a",
    # 石墨 / 深色（v5 graphite 色阶）
    "g": "#333b46", "G": "#545f6c", "N": "#687382",
    # 琥珀（状态灯 / 警示牌）
    "A": "#d9a441",
}


def blank(ch="s"):
    return [[ch] * 16 for _ in range(16)]


def rect(g, c0, r0, c1, r1, ch):
    """含端点矩形填充（g[row][col]）。"""
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            g[r][c] = ch
    return g


def hline(g, r, c0, c1, ch):
    return rect(g, c0, r, c1, r, ch)


def vline(g, c, r0, r1, ch):
    return rect(g, c, r0, c, r1, ch)


def mk(rows):
    """字符画 → 16×16 网格（备查；零件贴图全部用代码生成，无大段字符画）。"""
    assert len(rows) == 16
    for i, row in enumerate(rows):
        assert len(row) == 16, (i, len(row), row)
    return [[HEX[ch] for ch in row] for row in rows]


def _fix_iso_any(g):
    """把被遮挡切剩的孤立像素并入邻居多数色（确定性：按 次数降序 / 字符升序）。"""
    for _ in range(8):
        bad = []
        for y in range(16):
            for x in range(16):
                c = g[y][x]
                if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] == c
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    bad.append((x, y))
        if not bad:
            break
        for (x, y) in bad:
            cnt = {}
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16:
                    cnt[g[ny][nx]] = cnt.get(g[ny][nx], 0) + 1
            if cnt:
                g[y][x] = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return g


def hexify(g):
    return [[HEX[ch] if len(ch) == 1 else ch for ch in row] for row in g]


def _fix_iso(g, to="4"):
    """把玻璃反光斜带切剩的孤立电池像素并入反光带（确定性：反复直到无孤立像素）。"""
    for _ in range(6):
        bad = []
        for y in range(16):
            for x in range(16):
                c = g[y][x]
                if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] == c
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    bad.append((x, y))
        if not bad:
            break
        for (x, y) in bad:
            g[y][x] = to
    return g


# ═══════════════════════════════════════════════════════════════════════════
# pv 光伏板·标准段 spv_panel（光敏传感器式：只占下部 1/4，y=0..4，4px 高）
#   (0, 0, 0)-(16, 4, 1)    北矮边框（全高 4px，1px 宽）
#   (0, 0,15)-(16, 4,16)    南矮边框
#   (0, 0, 1)-( 1, 4,15)    西矮边框
#   (15,0, 1)-(16, 4,15)    东矮边框
#   (1, 0, 1)-(15, 1,15)    内底板（1px，底面直接贴 y=3 承托环顶 y=16）
#   (1, 1, 1)-(15, 3,15)    玻璃电池板（14×14，顶面 y=3，低于框顶 1px）
# 顶面：外圈 1px 铝框环 + 内部 14×14 电池片 2×2 大格 + 银栅线 + 斜向玻璃反光；
# 侧面：仅 rows 12..15（4px 薄边）；底面：整格背板（背面网格 + 背肋 + 接线盒 + 压块 + 铜电缆）。
# ═══════════════════════════════════════════════════════════════════════════
def _tex_panel(_fin=None):
    out = {}

    # ── up：顶面（整格）—— 1px 铝框环 + 14×14 电池片 2×2 大格（棋盘格）+ 银栅线 + 斜向玻璃反光
    g = blank("1")
    hline(g, 1, 1, 14, "S"); hline(g, 8, 1, 14, "S")
    vline(g, 1, 1, 14, "S"); vline(g, 8, 1, 14, "S")
    for j in range(2):
        for i in range(2):
            r0 = 2 if j == 0 else 9
            c0 = 2 if i == 0 else 9
            for r in range(r0, r0 + 6):
                for c in range(c0, c0 + 6):
                    g[r][c] = "2" if (i + j) % 2 == 0 else "1"
    for r in range(1, 15):
        c0 = max(1, 13 - r)
        g[r][c0] = "4"; g[r][c0 + 1] = "4"
    rect(g, 8, 3, 9, 4, "5")
    rect(g, 3, 9, 4, 10, "5")
    hline(g, 0, 0, 15, "S"); hline(g, 15, 0, 15, "x")
    vline(g, 0, 0, 15, "S"); vline(g, 15, 0, 15, "x")
    out["up"] = _fix_iso(g)

    # ── south：南侧薄边（仅 rows 12..15）：铝框 + 铜汇流端子
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 7, 13, 8, 14, "C")
    hline(g, 15, 0, 15, "x")
    out["south"] = g

    # ── north：北侧薄边（仅 rows 12..15）：铝框 + 琥珀铭牌
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 5, 13, 8, 14, "A")
    hline(g, 15, 0, 15, "x")
    out["north"] = g

    # ── east：东侧薄边（仅 rows 12..15）：铝框 + 铜缆/汇流引出
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 4, 13, 8, 13, "C"); rect(g, 4, 14, 8, 14, "c")
    hline(g, 15, 0, 15, "x")
    out["east"] = g

    # ── west：西侧薄边（仅 rows 12..15）：铝框 + 接地铜钉
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 11, 13, 12, 14, "C")
    hline(g, 15, 0, 15, "x")
    out["west"] = g

    # ── down：底面（整格）—— 铝边 + 电池背面网格 + 背肋 + 接线盒 + 安装压块 + 铜电缆
    g = blank("g")
    for k in (4, 8, 12):
        hline(g, k, 1, 14, "G")
        vline(g, k, 1, 14, "G")
    hline(g, 0, 0, 15, "x"); hline(g, 15, 0, 15, "x")
    vline(g, 0, 0, 15, "x"); vline(g, 15, 0, 15, "x")
    rect(g, 2, 2, 3, 13, "s"); rect(g, 12, 2, 13, 13, "s")
    rect(g, 6, 6, 9, 9, "x")
    rect(g, 7, 7, 8, 8, "k")
    rect(g, 7, 7, 7, 8, "C")
    rect(g, 10, 7, 11, 9, "c"); rect(g, 10, 7, 11, 8, "C")
    out["down"] = _fix_iso_any(g)
    return {k: hexify(v) for k, v in out.items()}


# ═══════════════════════════════════════════════════════════════════════════
# pe 光伏板·汇流端 spv_panel_end（同形下 1/4 薄板 + 东侧铜汇流排）
# ═══════════════════════════════════════════════════════════════════════════
def _tex_panel_end(_fin=None):
    out = {}

    # ── up：1px 铝框环 + 2×2 窄大格电池片 + 东侧铜汇流排（cols 12..13）+ 铝边（col 14）
    g = blank("1")
    hline(g, 1, 1, 14, "S"); hline(g, 8, 1, 14, "S")
    vline(g, 1, 1, 14, "S"); vline(g, 4, 1, 14, "S"); vline(g, 8, 1, 14, "S")
    for j in range(2):
        r0 = 2 if j == 0 else 9
        for ci, (c0, c1) in enumerate(((2, 3), (5, 7), (9, 11))):
            for r in range(r0, r0 + 6):
                for c in range(c0, c1 + 1):
                    g[r][c] = "2" if (ci + j) % 2 == 0 else "1"
    vline(g, 12, 1, 14, "C"); vline(g, 13, 1, 14, "C")
    rect(g, 12, 4, 13, 5, "S"); rect(g, 12, 11, 13, 12, "S")
    vline(g, 14, 1, 14, "x")
    for r in range(1, 15):
        c0 = max(1, 10 - r)
        g[r][c0] = "4"; g[r][c0 + 1] = "4"
    rect(g, 3, 8, 4, 9, "5")
    hline(g, 0, 0, 15, "S"); hline(g, 15, 0, 15, "x")
    vline(g, 0, 0, 15, "S"); vline(g, 15, 0, 15, "x")
    out["up"] = _fix_iso(g)

    # ── south：南侧薄边 —— 铝框 + 铜汇流排引出（6×2）
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 6, 13, 10, 13, "C"); rect(g, 6, 14, 10, 14, "c")
    hline(g, 15, 0, 15, "x")
    out["south"] = g

    # ── north：北侧薄边 —— 铝框 + 铜端子 + 琥珀铭牌
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 6, 13, 8, 14, "C")
    rect(g, 11, 13, 12, 14, "A")
    hline(g, 15, 0, 15, "x")
    out["north"] = g

    # ── east：东侧薄边 —— 铝框 + 铜母排板（6×2）
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 4, 13, 9, 14, "c")
    rect(g, 6, 13, 7, 14, "C")
    hline(g, 15, 0, 15, "x")
    out["east"] = g

    # ── west：西侧薄边 —— 铝框 + 接地铜钉 + 琥珀警示
    g = blank("k")
    hline(g, 12, 0, 15, "S")
    rect(g, 0, 13, 15, 14, "s")
    vline(g, 0, 13, 14, "x"); vline(g, 15, 13, 14, "x")
    rect(g, 2, 13, 3, 14, "C")
    rect(g, 11, 13, 12, 14, "A")
    hline(g, 15, 0, 15, "x")
    out["west"] = g

    # ── down：底面（整格）—— 铝边 + 电池背面网格 + 背肋 + 接线盒 + 铜电缆
    g = blank("g")
    for k in (4, 8, 12):
        hline(g, k, 1, 14, "G")
        vline(g, k, 1, 14, "G")
    hline(g, 0, 0, 15, "x"); hline(g, 15, 0, 15, "x")
    vline(g, 0, 0, 15, "x"); vline(g, 15, 0, 15, "x")
    rect(g, 2, 2, 3, 13, "s"); rect(g, 12, 2, 13, 13, "s")
    rect(g, 6, 6, 9, 9, "x")
    rect(g, 7, 7, 8, 8, "k")
    rect(g, 7, 7, 7, 8, "c")
    rect(g, 10, 7, 11, 9, "c"); rect(g, 10, 7, 11, 8, "C")
    out["down"] = _fix_iso_any(g)
    return {k: hexify(v) for k, v in out.items()}


# ═══════════════════════════════════════════════════════════════════════════
# tr 高架支架 spv_trestle
#   (2, 0, 2)-(14, 2, 14)   底法兰（12×12×2）
#   (2, 2, 5)-( 5, 6,11)    西侧斜撑 / 柱脚加劲
#   (11,2, 5)-(14, 6,11)    东侧斜撑
#   (5, 2, 2)-(11, 6,  5)   南侧斜撑
#   (5, 2,11)-(11, 6, 14)   北侧斜撑
#   (5, 2, 5)-(11,12, 11)   钢立柱（6×10×6）
#   (3,12, 3)-(13,14, 13)   柱帽
#   (2,14, 2)-(14,16, 14)   顶托梁（12×12×2，托横梁柱顶垫）
#   立面（南 / 北 / 东 / 西）投影：顶托 rows0-1 cols2-14 · 柱帽 rows2-3 cols3-13 ·
#   立柱 rows4-13 cols5-11 · 斜撑 rows10-13 cols2-5 / 11-14 · 底法兰 rows14-15 cols2-14。
# ═══════════════════════════════════════════════════════════════════════════
def _trestle_elev():
    """立面底稿：支架的四个侧面共用同一投影区域（细节各面另画）。"""
    g = blank("k")
    rect(g, 2, 10, 14, 13, "s")          # 斜撑带
    rect(g, 5, 4, 11, 13, "s")           # 立柱
    rect(g, 2, 0, 14, 1, "S")            # 顶托梁
    hline(g, 1, 2, 14, "s")
    rect(g, 3, 2, 13, 3, "s")            # 柱帽
    hline(g, 2, 3, 13, "S")
    hline(g, 14, 0, 15, "S")             # 底法兰（全格 16×16 底板）
    hline(g, 15, 0, 15, "x")
    return g


def _tex_trestle(_fin=None):
    out = {}

    # ── south：南立面 —— 斜撑三角筋 + 立柱接地铜端 + 法兰螺栓
    g = _trestle_elev()
    for i in range(3):                   # 左侧斜撑对角筋（2px 宽）
        r = 11 + i
        c = 2 + i
        g[r][c] = "x"; g[r][c + 1] = "x"
    for i in range(3):                   # 右侧斜撑对角筋
        r = 11 + i
        c = 13 - i
        g[r][c] = "x"; g[r][c - 1] = "x"
    vline(g, 5, 4, 13, "x")              # 立柱左阴面
    vline(g, 10, 4, 13, "S")             # 立柱右亮棱
    rect(g, 6, 6, 7, 7, "C")             # 铜接地端子 2×2
    rect(g, 4, 15, 5, 15, "k"); rect(g, 10, 15, 11, 15, "k")
    rect(g, 4, 0, 5, 0, "x"); rect(g, 11, 0, 12, 0, "x")
    out["south"] = g

    # ── north：北立面 —— 爬梯横档 + 沿柱直流电缆
    g = _trestle_elev()
    vline(g, 5, 4, 13, "x")
    for r in (5, 7, 9):
        hline(g, r, 5, 11, "x")          # 检修横档
    rect(g, 7, 10, 8, 15, "c")           # 直流电缆
    rect(g, 7, 12, 8, 13, "C")           # 电缆卡
    rect(g, 4, 15, 6, 15, "k")
    out["north"] = g

    # ── east：东立面 —— 柱身铜排 + 斜撑铆点
    g = _trestle_elev()
    vline(g, 5, 4, 13, "x")
    rect(g, 9, 5, 10, 9, "C")            # 柱身铜排 2×5
    rect(g, 9, 8, 10, 9, "c")
    rect(g, 4, 11, 5, 12, "x"); rect(g, 10, 11, 11, 12, "x")
    rect(g, 4, 14, 5, 14, "k"); rect(g, 11, 14, 12, 14, "k")
    out["east"] = g

    # ── west：西立面 —— 琥珀警示牌 + 斜撑铆点
    g = _trestle_elev()
    vline(g, 5, 4, 13, "x")
    vline(g, 10, 4, 13, "S")
    rect(g, 6, 6, 9, 7, "A")             # 警示牌 4×2
    rect(g, 4, 11, 5, 12, "x"); rect(g, 10, 11, 11, 12, "x")
    rect(g, 4, 14, 5, 14, "k"); rect(g, 11, 14, 12, 14, "k")
    out["west"] = g

    # ── up：底板顶面（全格 16×16）—— 托板 + 四角螺栓 + 中心托槽 + 铜垫（顶托梁压在中心 2..14 区）
    g = blank("s")
    hline(g, 0, 0, 15, "S"); hline(g, 15, 0, 15, "x")
    vline(g, 0, 0, 15, "S"); vline(g, 15, 0, 15, "x")
    hline(g, 2, 2, 14, "S"); hline(g, 14, 2, 14, "x")
    vline(g, 2, 2, 14, "S"); vline(g, 14, 2, 14, "x")
    for (c, r) in ((4, 4), (12, 4), (4, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "x")
    rect(g, 7, 7, 9, 9, "x")             # 中心托槽 3×3
    rect(g, 7, 10, 8, 11, "C")           # 铜接地垫 2×2
    out["up"] = g

    # ── down：底法兰底面（全格 16×16）—— 锚板 + 锚栓孔
    g = blank("s")
    hline(g, 0, 0, 15, "x"); hline(g, 15, 0, 15, "x")
    vline(g, 0, 0, 15, "x"); vline(g, 15, 0, 15, "x")
    for (c, r) in ((4, 4), (12, 4), (4, 12), (12, 12)):
        rect(g, c, r, c + 1, r + 1, "k")
    rect(g, 7, 7, 9, 9, "k")
    rect(g, 4, 8, 5, 8, "S"); rect(g, 11, 8, 12, 8, "S")
    out["down"] = g
    return {k: hexify(v) for k, v in out.items()}


# ═══════════════════════════════════════════════════════════════════════════
# SPECIAL 表（3 件全新 v5s_spv_*）
# ═══════════════════════════════════════════════════════════════════════════
_PANEL_BOXES = [
    (0, 0, 0, 16, 4, 1),       # 北矮边框（全高 4px，1px 宽）
    (0, 0, 15, 16, 4, 16),     # 南矮边框
    (0, 0, 1, 1, 4, 15),       # 西矮边框
    (15, 0, 1, 16, 4, 15),     # 东矮边框
    (1, 0, 1, 15, 1, 15),      # 内底板（1px，底面贴 y=3 承托环顶）
    (1, 1, 1, 15, 3, 15),      # 玻璃电池板（14×14，顶面 y=3，低于框顶 1px）
]

SPECIAL = [
    dict(pid="spv_panel", token="pv", zh="光伏板·标准段", en="PV Panel", facing="4",
         conn={}, border_pal="steel", boxes=_PANEL_BOXES,
         desc="光伏板·标准段（类原版光敏传感器的薄型平板，只占所在格下部 1/4：y=0..4，4px 高）：四边矮边框（全高 4px 的 1px 宽铝框环）+ 框内 1px 内底板 + 14×14 玻璃电池板（顶面 y=3，低于框顶 1px）。顶面整格 16×16 = 1px 铝框环 + 14×14 深蓝电池片 2×2 大格（棋盘格）+ 银栅线 + 斜向玻璃反光；南 / 北 / 东 / 西侧面贴图只在下方 4 行画薄边（铝框 + 铜汇流端子 / 琥珀铭牌 / 铜缆引出 / 接地铜钉）；底面整格背板（电池背面网格 + 背肋 + 接线盒 + 安装压块 + 铜电缆）。板底 y=0 直接贴 y=3 承托环顶 y=16，不悬空。",
         tex=_tex_panel),
    dict(pid="spv_panel_end", token="pe", zh="光伏板·汇流端", en="PV Panel (Junction End)", facing="4",
         conn={}, border_pal="steel", boxes=_PANEL_BOXES,
         desc="光伏板·汇流端（每排东端，同形下 1/4 薄板）：四边矮边框 + 内底板 + 14×14 玻璃电池板；顶面是 2×2 窄大格电池片 + 东侧铜汇流排（cols 12..13）+ 压块；东侧面薄边画铜母排板（6×2）；南面铜汇流排引出、北面铜端子 + 琥珀铭牌、西面接地铜钉 + 琥珀警示；底面背板 + 铜电缆。",
         tex=_tex_panel_end),
    dict(pid="spv_trestle", token="tr", zh="高架支架", en="Elevated Trestle", facing="4",
         conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 2, 16), (2, 2, 5, 5, 6, 11), (11, 2, 5, 14, 6, 11),
                (5, 2, 2, 11, 6, 5), (5, 2, 11, 11, 6, 14),
                (5, 2, 5, 11, 12, 11), (3, 12, 3, 13, 14, 13), (2, 14, 2, 14, 16, 14)],
         desc="高架支架（角柱，布局恰 4 根四角柱）：底法兰（全格 16×16×2 底板，落在 y=0 柱脚格 dz / K / cb / FE 上）+ 四向斜撑 / 柱脚加劲 + 钢立柱 + 柱帽 + 顶托梁（12×12）；y=0..16 贯通，两层叠成带法兰箍节的立柱，托起 y=3 承托环（v5 通用件全方块 dz:steel）。南立面有斜撑三角筋与铜接地端子，北立面有检修横档与沿柱直流电缆，东 / 西立面各带柱身铜排 / 警示牌，顶面托板四角螺栓 + 中心托槽，底面锚板。",
         tex=_tex_trestle),
]

if __name__ == "__main__":
    for p in SPECIAL:
        r = p["tex"](None)
        for f, gg in r.items():
            cols = {c for row in gg for c in row}
            print("%s/%s: colors=%d" % (p["pid"], f, len(cols)))
