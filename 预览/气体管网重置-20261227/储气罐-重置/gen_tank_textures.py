#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
储气罐 gas_tank · 新一系 V5 贴图生成器（第六版·最终版：Create 原版像素画法重画 + A · 老气体线暖钢灰 · 逐像素手绘 · 16×16 · 幂等）
================================================================================
用户口径（2026-12-27）：「外观贴图本身太丑了」→ 颜色（低饱和铁灰蓝）与 Create 式造型保留，**重画贴图**，
把像素画质量提到 Create 原版流体罐水平（只作画法参考，不拷贝/改色贴用）。

对照 Create `fluid_tank.png`（16×16 单侧面）的放大临摹分析（参考图 x8_fluid_tank.png）：
  · Create 单侧面 16×16 = 顶压边箍带 3 行（row0 上缘高光 + row1..2 横向圆柱渐变）+ row3 深凹槽线
                        + 桶身板面 8 行（row4 上缘高光倒角 + row5..11 横向圆柱渐变/竖板面）
                        + row12 深凹槽线 + 底压边箍带（row13 上缘 + row14 带面 + row15 底缘暗线）。
  · 干净大面：每块板从左到右 1–2 档明暗的柔和过渡（中间亮、两侧暗的「圆柱感」= 对称 2px 台阶渐变），
    没有 2×2 斑块噪点；结构线层次 = 外圈 1px 深描边 / 上棱亮边 / 凹槽线 / 板面倒角高光 / 底缘阴影。
  · 顶盖（fluid_tank_top.png）：外圈倒角沿 + 内嵌方框 + 四角铆点 + 中央 X 撑筋（细线）+ 斜向盘面。

最终版（2026-12-28 用户拍板「选 A 改为无窗方案」）：
  · 配色 = 候选 A · 老气体线暖钢灰（与旧 gas_pipe_C / gas_parts 同色板；6 档，暗 → 亮）：
        e #38352f | d #4a453e | m #a8a296 | k #beb8a8 | l #d8d2c2 | h #e6e1d3
  · 默认外观 = 无窗（plain / 关窗）：本文件仍产出 4 张 `_win` 贴图（window* 模型文件仍引用它们，将来开关窗可用），
    但默认不显示窗（Java 侧 window 初值改 false / 默认 SHAPE 改 PLAIN）。
  · 候选 B / C 仍留在 PALETTES 里，只在 preview_B/C.png 与 preview_colors.html 中演示，不落 textures/。

  侧面统一构图（`_side` / `_win` 共用同一套桶壁，10 张 16×16）：
    列渐变 PROFILE（2px 台阶，对称「圆柱」明暗）：e d | m m | k k | l l | l l | k k | m m | d e
    桶身行（body）：
      · 面板行 face(r)：PROFILE + 中央竖板面细微交替（col7/col8 每 2 行一块 l↔k 翻转，4 行周期 → 跨格无缝）
      · 上倒角高光行 BEVEL（single/top 的 row4）：e d | k k | l l | h h h h | l l | k k | d e
      · 下缘阴影行 SHADOW（single/bottom 的 row11）：e e | d d | m m | k k k k | m m | d d | e e
    顶箍（top/single，row0..3）：
      row0 上缘亮边 BEVEL；row1..2 带面 PROFILE + 两枚 2×2 立体铆钉（cols 2..3 / 12..13：
      [h h; h d] = 左上高光 + 左列亮 + 右下 1px 暗影，暗影像素落在凹槽线上）；row3 凹槽线 GROOVE
    底箍（bottom/single，row12..15）：
      row12 凹槽线 GROOVE；row13 上缘亮边 BEVEL + 铆钉上半；row14 带面 PROFILE + 铆钉下半；row15 底缘暗线 GROOVE
    窗（`_win` 的 row4..11 × cols 4..11 = 8×8，Create 同位置）：
      1px 亮框 l + 四角 L 形 2×2 立体铆钉 h + 6×6 磨砂玻璃（k 底 + 2px 斜向高光 h）→ 不透明、不是黑洞
    顶盖 `gas_tank_v5_top.png`：外圈 1px 倒角沿（北/西 h、南/东 d）+ 板面横向渐变（m/k）+ 1px 内嵌方框 d
      + 四角 2×2 立体铆钉（3 h + 框角 d 暗影像素）+ 中央 8×8 盘（m 底）+ 2px X 撑筋 l + 中心 2×2 凸点 h
    底面 `gas_tank_v5_bottom.png`：同顶盖但中央盘换成一道横向滑橇槽（row7 e / row8 d）
  · 每面 4–6 色、无孤立像素、亮部逐通道 ≤238。

输出（同目录 textures/，10 张 16×16 PNG；自动清理本生成器名下不再产出的 gas_tank_v5_*.png）：
  gas_tank_v5_{single,top,middle,bottom}_side.png / _win.png    gas_tank_v5_top.png / _bottom.png
运行：python gen_tank_textures.py
"""
import os
import sys

sys.dont_write_bytecode = True

from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "textures")

# ═══════════════════════════════════════════════════════════════════════════
# A · 老气体线暖钢灰 6 档（最终版，main() 写进 textures/；亮部峰值 #e6e1d3 = 230 ≤ 238）
# ═══════════════════════════════════════════════════════════════════════════
HEX = {
    "e": "#38352f",   # 深：外圈描边 / 凹槽 / 最深阴影
    "d": "#4a453e",   # 暗：暗影 / 铆钉右下 / 暗部（旧气体线「阴」）
    "m": "#a8a296",   # 主：桶身大面（旧气体线「主」）
    "k": "#beb8a8",   # 中亮：圆柱渐变中段 / 窗玻璃底
    "l": "#d8d2c2",   # 亮：圆柱渐变中心 / 亮框 / X 撑筋（旧气体线「亮」）
    "h": "#e6e1d3",   # 高光：上棱亮边 / 铆钉 / 斜向反光（旧气体线「高光」）
}

# 配色候选（6 档 e/d/m/k/l/h 明→亮；只换色值，贴图构图/模型不变）
PALETTES = {
    "cur": HEX,
    "A": {  # A · 老气体线暖钢灰（旧 gas_pipe_C / gas_parts 同色板：暗 #38352f / 阴 #4a453e / 主 #a8a296 / 亮 #d8d2c2 / 高光 #e6e1d3 + 中间亮档）
        "e": "#38352f", "d": "#4a453e", "m": "#a8a296",
        "k": "#beb8a8", "l": "#d8d2c2", "h": "#e6e1d3",
    },
    "B": {  # B · 中性冷钢灰（Create 流体罐那种银灰、无蓝调）
        "e": "#3f4346", "d": "#555a5e", "m": "#7b8084",
        "k": "#8c9194", "l": "#9da2a5", "h": "#bfc3c5",
    },
    "C": {  # C · 深石墨灰（更深更沉）
        "e": "#23282d", "d": "#323940", "m": "#49525a",
        "k": "#58616a", "l": "#666f77", "h": "#8a949c",
    },
}
PAL_INFO = {
    "cur": "最终版：A · 老气体线暖钢灰（无窗默认）",
    "A": "A · 老气体线暖钢灰",
    "B": "B · 中性冷钢灰",
    "C": "C · 深石墨灰",
}

STATE = {  # vertical -> (top, bottom)
    "single": (True, True),
    "top": (True, False),
    "middle": (False, False),
    "bottom": (False, True),
}
VERTICALS = ("single", "top", "middle", "bottom")

# 列渐变（16 列）：e d | m m | k k | l l | l l | k k | m m | d e
PROFILE = ["e", "d", "m", "m", "k", "k", "l", "l", "l", "l", "k", "k", "m", "m", "d", "e"]
BEVEL = ["e", "d", "k", "k", "l", "l", "h", "h", "h", "h", "l", "l", "k", "k", "d", "e"]
SHADOW = ["e", "e", "d", "d", "m", "m", "k", "k", "k", "k", "m", "m", "d", "d", "e", "e"]
GROOVE = ["e"] + ["d"] * 14 + ["e"]


def F(g, c0, c1, r0, r1, ch):
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            g[r][c] = ch
    return g


def face_row(r):
    """面板行：对称圆柱渐变 + 中央竖板面细微交替（col7/col8 每 2 行翻转一次，4 行周期）。"""
    row = list(PROFILE)
    if (r // 2) % 2 == 0:
        row[7], row[8] = "k", "l"
    else:
        row[7], row[8] = "l", "k"
    return row


def fix_iso(g):
    """把孤立像素（4 邻全异色）改成四邻里出现最多的颜色（kit._fix_iso_hex 同口径）。"""
    g = [list(r) for r in g]
    for _ in range(8):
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
    return g


# ═══════════════════════════════════════════════════════════════════════════
# 侧面：Create 式「顶压边箍 / 桶身板面 / 底压边箍」（四面统一）
# ═══════════════════════════════════════════════════════════════════════════
def draw_body(g, r0, r1, bevel_row=None, shadow_row=None):
    for r in range(r0, r1 + 1):
        if r == bevel_row:
            g[r] = list(BEVEL)
        elif r == shadow_row:
            g[r] = list(SHADOW)
        else:
            g[r] = face_row(r)


def draw_lid_band(g):
    """顶压边箍 row 0..3：上缘亮边 + 两行带面（含两枚 2×2 立体铆钉）+ 凹槽线。"""
    g[0] = list(BEVEL)
    g[1] = list(PROFILE)
    g[2] = list(PROFILE)
    for c0 in (2, 12):             # 2×2 立体铆钉 [h h; h d]：左上高光 + 左列亮 + 右下 1px 暗影
        g[1][c0], g[1][c0 + 1] = "h", "h"
        g[2][c0], g[2][c0 + 1] = "h", "d"
    g[3] = list(GROOVE)


def draw_base_band(g):
    """底压边箍 row 12..15：凹槽线 + 上缘亮边/带面（含两枚 2×2 立体铆钉）+ 底缘暗线。"""
    g[12] = list(GROOVE)
    g[13] = list(BEVEL)
    g[14] = list(PROFILE)
    for c0 in (2, 12):
        g[13][c0], g[13][c0 + 1] = "h", "h"
        g[14][c0], g[14][c0 + 1] = "h", "d"
    g[15] = list(GROOVE)


def draw_window(g):
    """Create 式 8×8 居中窗（cols 4..11, rows 4..11）：1px 亮框 + 四角 L 形 2×2 铆钉 + 6×6 磨砂玻璃。"""
    # 1px 亮框
    F(g, 4, 11, 4, 4, "l")
    F(g, 4, 11, 11, 11, "l")
    F(g, 4, 4, 5, 10, "l")
    F(g, 11, 11, 5, 10, "l")
    # 四角 L 形 2×2 立体铆钉（角点 + 沿框各伸出 1px）
    for (r, c, dr, dc) in ((4, 4, 1, 1), (4, 11, 1, -1), (11, 4, -1, 1), (11, 11, -1, -1)):
        g[r][c] = "h"
        g[r][c + dc] = "h"
        g[r + dr][c] = "h"
    # 6×6 磨砂玻璃：k 底 + 2px 斜向高光带 h（左下 → 右上）
    for i in range(6):
        for j in range(6):
            g[5 + i][5 + j] = "h" if (i + j) in (4, 5) else "k"


def side_grid(vertical, window=False):
    top, bottom = STATE[vertical]
    g = [list(PROFILE) for _ in range(16)]
    r_body_lo = 4 if top else 0
    r_body_hi = 12 if bottom else 16
    draw_body(g, r_body_lo, r_body_hi - 1,
              bevel_row=(4 if top else None),
              shadow_row=(11 if bottom else None))
    if top:
        draw_lid_band(g)
    if bottom:
        draw_base_band(g)
    if window:
        draw_window(g)
    return fix_iso(g)


# ═══════════════════════════════════════════════════════════════════════════
# 顶盖 / 底面：倒角沿 + 板面横向渐变 + 内嵌方框 + 四角立体铆钉 + 中央 8×8 盘
# ═══════════════════════════════════════════════════════════════════════════
TOP_PROFILE = ["d", "m", "m", "k", "k", "k", "k", "k", "k", "k", "k", "m", "m", "d"]  # cols 1..14


def _plate_base():
    g = [[None] * 16 for _ in range(16)]
    F(g, 0, 15, 0, 0, "h")            # 北沿高光
    F(g, 0, 0, 1, 15, "h")            # 西沿高光
    F(g, 0, 15, 15, 15, "d")          # 南沿暗边
    F(g, 15, 15, 1, 14, "d")          # 东沿暗边
    for r in range(1, 15):            # 板面：横向渐变
        for i, ch in enumerate(TOP_PROFILE):
            g[r][1 + i] = ch
    # 1px 内嵌方框（RECT 3..12）
    F(g, 3, 12, 3, 3, "d")
    F(g, 3, 12, 12, 12, "d")
    F(g, 3, 3, 4, 11, "d")
    F(g, 12, 12, 4, 11, "d")
    # 四角 2×2 立体铆钉：3 格 h + 框角 1 格 d（暗影落在方框上）
    # 左上 (3,3) 铆钉：h 在 (2,2)(2,3)(3,2)，d 在 (3,3)
    g[2][2] = g[2][3] = g[3][2] = "h"
    # 右上 (3,12) 铆钉：h 在 (2,12)(2,13)(3,13)，d 在 (3,12)
    g[2][12] = g[2][13] = g[3][13] = "h"
    # 左下 (12,3) 铆钉：h 在 (13,2)(13,3)(12,2)，d 在 (12,3)
    g[13][2] = g[13][3] = g[12][2] = "h"
    # 右下 (12,12) 铆钉：h 在 (13,12)(13,13)(12,13)，d 在 (12,12)
    g[13][12] = g[13][13] = g[12][13] = "h"
    return g


def top_grid():
    g = _plate_base()
    # 中央 8×8 盘（rows 4..11, cols 4..11）：m 底（比外板 k 暗一档 = 内嵌）
    F(g, 4, 11, 4, 11, "m")
    # 2px X 撑筋（l 阶梯带：主对角 i-j∈{0,1}，副对角 i+j∈{6,7}）
    for i in range(8):
        for j in range(8):
            if (i - j) in (0, 1) or (i + j) in (6, 7):
                g[4 + i][4 + j] = "l"
    # 中心 2×2 凸点（h）
    F(g, 7, 8, 7, 8, "h")
    return fix_iso(g)


def bottom_grid():
    g = _plate_base()
    # 中央 8×8 盘：m 底 + 一道横向滑橇槽（row7 e 槽底 / row8 d 槽壁）
    F(g, 4, 11, 4, 11, "m")
    F(g, 5, 10, 7, 7, "e")
    F(g, 5, 10, 8, 8, "d")
    return fix_iso(g)


# ═══════════════════════════════════════════════════════════════════════════
# 审计（4–6 色 / 无孤立像素 / 亮部 ≤238）
# ═══════════════════════════════════════════════════════════════════════════
def to_rgb(hexstr):
    return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))


def audit(name, g, hexmap=None):
    hx = HEX if hexmap is None else hexmap
    assert len(g) == 16 and all(len(r) == 16 for r in g), (name, "不是 16×16")
    cols = set()
    maxch = 0
    for row in g:
        for ch in row:
            assert ch in hx, (name, "未知字符", ch)
            rgb = to_rgb(hx[ch])
            cols.add(rgb)
            maxch = max(maxch, *rgb)
    iso = []
    for y in range(16):
        for x in range(16):
            c = g[y][x]
            if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] == c
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                iso.append((x, y))
    return {"name": name, "colors": len(cols), "maxch": maxch, "iso": iso}


def build():
    """返回 {文件名(不含 .png): 字符网格}（共 10 张）。"""
    out = {}
    for v in VERTICALS:
        out["gas_tank_v5_%s_side" % v] = side_grid(v, window=False)
        out["gas_tank_v5_%s_win" % v] = side_grid(v, window=True)
    out["gas_tank_v5_top"] = top_grid()
    out["gas_tank_v5_bottom"] = bottom_grid()
    return out


def grid_to_image(g, hexmap=None):
    hx = HEX if hexmap is None else hexmap
    im = Image.new("RGB", (16, 16))
    for r in range(16):
        for c in range(16):
            im.putpixel((c, r), to_rgb(hx[g[r][c]]))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    grids = build()
    assert {k: ["".join(r) for r in v] for k, v in grids.items()} == \
           {k: ["".join(r) for r in v] for k, v in build().items()}
    want = {k + ".png" for k in grids}
    for fn in os.listdir(OUT):
        if fn.startswith("gas_tank_v5_") and fn.endswith(".png") and fn not in want:
            os.remove(os.path.join(OUT, fn))
    report = []
    for name in sorted(grids):
        g = grids[name]
        a = audit(name, g)
        assert 3 <= a["colors"] <= 6, (name, "色数", a["colors"])
        assert a["maxch"] <= 238, (name, "亮部", a["maxch"])
        assert not a["iso"], (name, "孤立像素", a["iso"])
        report.append(a)
        path = os.path.join(OUT, name + ".png")
        im = grid_to_image(g)
        tmp = path + ".tmp"
        im.save(tmp, format="PNG")
        same = False
        if os.path.exists(path):
            with open(path, "rb") as f1:
                old = f1.read()
            with open(tmp, "rb") as f2:
                new = f2.read()
            same = old == new
        if same:
            os.remove(tmp)
            continue
        os.replace(tmp, path)
    print("gas_tank V5 (Create-style redraw, steel-grey-blue) textures -> %s (%d PNG)" % (OUT, len(grids)))
    for a in report:
        print("  %-34s colors=%d maxch=%3d iso=0" % (a["name"], a["colors"], a["maxch"]))


if __name__ == "__main__":
    main()
