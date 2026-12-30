#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_redraw_v5_preview.py —— 第四代「贴图重画试验 5 · 多块无缝」（2 件：v4_cabinet / v4_roof_graphite）。

用户口径（2026-12-26 第五版）：
  「我说了，奶油柜体不要那个把手，只要奶白色的那些纹理。然后其他的纹理你不能只想着单个方块好看，
    要多个方块放在一起也好看」
  · 奶油柜体：v4 的 col11=e / col12=l 门缝竖线与 col9=e 顶盖细缝被当成「把手」——全部去掉；
    六面只有旧暖黄奶油色阶（#93896f/#9f947b/#d3c8aa/#ded3b5/#e7dcbd/#eee7c9）的水平拉丝/纹理，
    外框/描边只由 mask 契约提供；不许有任何竖直的线、缝、条、大件。
  · 多块无缝：
      - 去掉 v4 的「左起亮段 L=7/9/6/8」与「右端 4 列渐暗」（每块重置 → 拼墙时一格一格重复）；
      - 高光改成 16 周期斜向段：高光行 y%4==2 上，4px 宽、每 4 行右移 4px：
            ((x - 2 - 4 * ((y - 2) // 4)) % 16) < 4  → h
        x 周期 16、y 周期 4|16 → 斜向高光跨块连续；亮行 / 暗缝行整行统一亮度；
      - 4 行周期整体下移 2 行（顺序仍为 高光 → 亮 → 亮 → 暗缝）：
            y%4==2 高光行(l+h 斜段) · y%4==3 亮行 l · y%4==0 次亮行 (k 或 l) · y%4==1 暗缝行 m
        row15 (亮行 l) 与 row0 (次亮行 k/l) 相邻 → 竖向叠放零台阶；
      - 奶油 / 暗钢把第二个亮行做成中间档 k（#ded3b5 / #6f7a85）→ 4 行带 = h / l / k / m 三级柔和过渡，
        色数 6（e,d,m,k,l,h；m15 为 h,l,k,m 4 色），带间落差 ~7–8%；
      - 屋面 side：同款斜向高光拉丝带（无按块重置）+ 黄铜压条 row10=b + 暗缝带 row11=m + 钢线 row12=l / row13=m；
        cont_rows = (10,11,12,13) 按 x0..x1 到边；
      - 屋面 up：保持 v4 的 4px 肋 + 2×2 错位高光段（((y+2r)%4)<2，2r mod 4 周期 2 肋 = 8px，16 整除 → 跨块无缝）；
      - down：暗钢同款斜向高光拉丝带。
  · mask 契约：face(mask) mask 0..15；bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15；
      未连接边 = 1px e 描边（0..15 满画）+ 1px 高光/暗线（上 h / 下 d / 左 l / 右 d）；
      连接边 = 字面量原样；cont_rows 按 x0..x1 到边；
      角规则（v5 新增）：未连接边的高光/暗线延伸到相邻已连接边的 1px 角（row0/row15/col0/col15），
      只动角上 1px，避免半连接 mask 的角上孤立像素 → v5 全部 96 mask 孤立像素 0、1px 分量 0；
      mask==0 = 孤立基础面；16 个 mask 互不相同。

只写新预览目录（不改 src / 不动 trial1–4 目录与生成器 / 不构建 / 不部署 / 不 commit / 不写记忆）：
  预览/第四代-贴图重画试验5-多块-20261226/
    index.html
    _tex/new_<short>_<side|up|down>_mNN.png            （2 件 × 3 面 × 16 mask = 96 张，16×16）
    _views/tile4_*.png / wall3_*.png / stack24_*.png   （多块拼接展示：旧 / v4 / v5）
    _views/conn_<short>_{old,v4,v5}.png                （连纹：旧 / v4 / v5）
    _views/strip_<short>_<side|up>_{old,v4,v5}.png     （2×1 共边条文，三版）
    _create/*.png                                      （Create 参照：4 张 16×16 + 3 张 connected 图集）
    _vanilla/*.png                                     （原版 stone / grass_block_top / iron_block）
  对比只读：v4 图来自 预览/第四代-贴图重画试验4-原版贴合-20261226/_tex/；旧图/旧连纹来自 src + CONN。

跑法：python 工具/gen_v4_redraw_v5_preview.py
"""
import base64
import glob
import hashlib
import io
import os
import shutil
import sys
import zipfile

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

import numpy as np
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_machines_preview as M    # noqa: E402
import machine_render as R             # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-贴图重画试验5-多块-20261226")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")
CREATEDIR = os.path.join(OUT, "_create")
VANILLADIR = os.path.join(OUT, "_vanilla")
PREV4 = os.path.join(ROOT, "预览", "第四代-贴图重画试验4-原版贴合-20261226")
PREV4_TEX = os.path.join(PREV4, "_tex")
SRC_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
VANILLA_JAR = os.path.join(ROOT, "build", "moddev", "artifacts",
                           "neoforge-21.1.250-client-extra-aka-minecraft-resources.jar")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
BG = (24, 26, 30)

# ═══════════════════════════════════════════════════════════════════════════
# 色板（v5：旧版暖黄奶油 6 色 / 暗钢 6 色 / 石墨 7 色；亮部 ≤238）
# ═══════════════════════════════════════════════════════════════════════════
PAL_CREAM = {
    "e": "#93896f",   # 外框（仅 mask 契约）：深黄棕，只比 d 暗一档
    "d": "#9f947b",   # 底 / 右阴影线（仅 mask 契约）
    "m": "#d3c8aa",   # 旧 m：暗缝行（细暗行）
    "k": "#ded3b5",   # 新增 次亮行中间档（介于 m 与 l 之间，暖黄）
    "l": "#e7dcbd",   # 旧 l：亮行（主色）
    "h": "#eee7c9",   # 旧 h（#f0e7c9 压到 ≤238）：斜向高光段
}
PAL_GRAPHITE = {
    "e": "#333b46",   # 深描边：冷石墨
    "d": "#545f6c",   # 肋暗带 / 底右阴影线
    "m": "#687382",   # 肋面暗列 / 暗缝行 / 钢线暗线 row13
    "l": "#798695",   # 肋面 / 亮行 / 钢线亮线 row12
    "h": "#8997a6",   # 肋亮带 / 斜向高光段
    "H": "#98a5b3",   # 高光段核心（仅 roof up）
    "b": "#b9833a",   # 黄铜压条（仅屋面 side row10；柜体没有）
}
PAL_DARK = {
    "e": "#2b3138",   # 暗钢外框：比 d 暗一档，不再近黑
    "d": "#404751",   # 底 / 右阴影线
    "m": "#68727d",   # 暗缝行
    "k": "#6f7a85",   # 次亮行中间档
    "l": "#747f8a",   # 亮行（主色）
    "h": "#828d99",   # 斜向高光段
}
OLD_CREAM = {"e": "#5c5240", "d": "#93896f", "m": "#d3c8aa", "l": "#e7dcbd", "h": "#f0e7c9"}       # 旧版 PV2.CREAM（对照展示）
V4_CREAM = {"e": "#93896f", "d": "#9f947b", "m": "#d3c8aa", "l": "#e7dcbd", "h": "#eee7c9"}        # v4 奶油（对照展示）
ROLE_NAMES = {"e": "外框(仅描边)", "d": "底右阴影(仅描边)", "m": "暗缝行", "k": "次亮行中间档",
              "l": "亮行(主色)", "h": "斜向高光段", "H": "高光段核心", "b": "黄铜压条"}
PALETTES = {"PAL_CREAM": PAL_CREAM, "PAL_GRAPHITE": PAL_GRAPHITE, "PAL_DARK": PAL_DARK}
SWATCH_ORDER = ("e", "d", "m", "k", "l", "h", "H", "b")


# ═══════════════════════════════════════════════════════════════════════════
# v5 纹元构造（无随机；固定周期表；跨块无缝）
# ═══════════════════════════════════════════════════════════════════════════
def hi_dash(x, y):
    """斜向高光段（只对高光行 y%4==2 有效）：4px 宽、每 4 行右移 4px、16 周期。
       y=2  → x 2..5；y=6 → 6..9；y=10 → 10..13；y=14 → 14,15,0,1（跨块首尾成 4px 段）。
       x 周期 16、y 周期 16 → 四边跨块连续；边界 col15→col0 与 col7→col8 完全同相位。"""
    if y % 4 != 2:
        return False
    k = ((y - 2) // 4) % 4
    return ((x - 2 - 4 * k) % 16) < 4


def brushed_v5(bright2=None, overrides=None):
    """横向 4 行柔和拉丝带（v5：整行统一，无左起亮段、无右端渐暗、无竖线）：
         y%4==2 高光行：l + 斜向 h 段（hi_dash）
         y%4==3 亮行  ：l
         y%4==0 次亮行：bright2（k）或 l
         y%4==1 暗缝行：m
       顺序（从高光行读起）= 高光 → 亮 → 亮 → 暗缝；row15=l → row0=k/l 竖向无缝。
       overrides = {row: char} 整行覆盖（屋面 side 的 黄铜 / 暗缝带 / 钢线）。"""
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        t = y % 4
        for x in range(16):
            if t == 2:
                ch = "h" if hi_dash(x, y) else "l"
            elif t == 3:
                ch = "l"
            elif t == 0:
                ch = bright2 if bright2 else "l"
            else:
                ch = "m"
            g[y][x] = ch
    for (yy, ch) in (overrides or {}).items():
        for x in range(16):
            g[yy][x] = ch
    return ["".join(r) for r in g]


def make_roof_up():
    """屋面顶：压型肋 4px 周期（固定列序）+ 沿 z 的 2×2 错位高光段（同 v4）。
       col0 = h（高光段时 H）· col1 = l（高光段时 h）· col2 = m · col3 = d；
       ((y + 2*r) % 4) < 2 → col0/col1 各升 1 档（2r mod 4 周期 2 肋 = 8px，16 整除 → 跨块无缝）；
       col15=d → 下一块 col0=h/H。"""
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            r, c = x // 4, x % 4
            seg = c in (0, 1) and ((y + 2 * r) % 4) < 2
            if c == 0:
                ch = "H" if seg else "h"
            elif c == 1:
                ch = "h" if seg else "l"
            elif c == 2:
                ch = "m"
            else:
                ch = "d"
            g[y][x] = ch
    return ["".join(r) for r in g]


CABINET_ART = brushed_v5(bright2="k")
DARK_DOWN_ART = brushed_v5(bright2="k")
ROOF_SIDE_ART = brushed_v5(bright2=None, overrides={10: "b", 11: "m", 12: "l", 13: "m"})
ROOF_UP_ART = make_roof_up()


# 每件：blockid / short / 中文 / 主色板 / 三面定义
PIECES = [
    {
        "id": "v4_cabinet", "short": "cabinet", "zh": "奶油柜体", "pid": "cabinet", "fin": None,
        "main": "PAL_CREAM",
        "side": {"art": CABINET_ART, "pal": "PAL_CREAM", "cont_rows": (),
                 "desc": "旧暖黄奶油横向 4 行周期拉丝带：高光行（斜向 h 段，4px 宽 / 每 4 行右移 4px / 16 周期）→ 亮行 l → "
                         "次亮行 k → 暗缝行 m；整行统一亮/暗，无左起亮段、无右端渐暗、无任何竖线/门缝；x 周期 16、y 周期 4|16。"},
        "up": {"art": CABINET_ART, "pal": "PAL_CREAM", "cont_rows": (),
               "desc": "同侧拉丝带（同一张 CABINET_ART；去掉了 v4 的 col9=e 细缝）；纯水平拉丝 + 斜向高光。"},
        "down": {"art": DARK_DOWN_ART, "pal": "PAL_DARK", "cont_rows": (),
                 "desc": "暗钢同款横向 4 行拉丝带（h / l / k / m；斜向高光段跨块；无竖线）。"},
        "summary": "奶油搪瓷柜体（v5 多块无缝版）：六面只有旧暖黄奶油 / 暗钢的水平拉丝带；4 行带 h→l→k→m 三级柔和过渡；"
                   "斜向高光 16 周期跨块；无门缝、无细缝、无把手、无黄铜；row15 与 row0 相邻 → 竖向叠放无缝。",
    },
    {
        "id": "v4_roof_graphite", "short": "roof_graphite", "zh": "石墨屋面盖", "pid": "roof", "fin": "graphite",
        "main": "PAL_GRAPHITE",
        "side": {"art": ROOF_SIDE_ART, "pal": "PAL_GRAPHITE", "cont_rows": (10, 11, 12, 13),
                 "desc": "石墨横向 4 行拉丝带（同款斜向高光段；亮行 l ×2）+ 连续黄铜压条 row10=b + 暗缝带 row11=m + "
                         "钢线 row12=l / row13=m（柔中间档）；rows 10/11/12/13 为 cont_rows，按 x0..x1 到边；无按块重置。"},
        "up": {"art": ROOF_UP_ART, "pal": "PAL_GRAPHITE", "cont_rows": (),
               "desc": "压型肋 4px 周期（col0 h/H · col1 l/h · col2 m · col3 d）+ 沿 z 的 2×2 错位高光段"
                       "（((y+2r)%4)&lt;2 → col0=H、col1=h；2r mod 4 周期 2 肋 = 8px，16 整除）；col15=d → 下一块 col0=h/H 无缝。"},
        "down": {"art": DARK_DOWN_ART, "pal": "PAL_DARK", "cont_rows": (),
                 "desc": "暗钢同款横向 4 行拉丝带（同柜体 down；斜向高光）。"},
        "summary": "石墨压型钢板屋面（v5 多块无缝版）：up = 4px 肋 + 错位高光段（周期 8|16，4×4 平铺无竖缝/横缝）；"
                   "side = 斜向高光拉丝带 + 黄铜压条 row10 + 暗缝带 row11 + 钢线 row12/13；down = 暗钢斜向高光拉丝带。",
    },
]


# ═══════════════════════════════════════════════════════════════════════════
# 工具
# ═══════════════════════════════════════════════════════════════════════════
def hex_rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def rgb_hex(rgb):
    return "#%02x%02x%02x" % (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def lum_of(c):
    r, g, b = hex_rgb(c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def grid_to_im(g, clamp=None):
    im = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            r, gg, b = hex_rgb(g[y][x])
            if clamp is not None:
                r, gg, b = min(r, clamp), min(gg, clamp), min(b, clamp)
            im.putpixel((x, y), (r, gg, b))
    return im


def clamp_grid(g, lim=MAXLUM):
    out = []
    for row in g:
        nr = []
        for c in row:
            r, gg, b = hex_rgb(c)
            nr.append(rgb_hex((min(r, lim), min(gg, lim), min(b, lim))))
        out.append(nr)
    return out


def check_palette(name, pal, need, warm=False):
    assert set(pal) == set(need), (name, sorted(pal))
    for k, v in pal.items():
        assert len(v) == 7 and v[0] == "#", (name, k, v)
        assert max(hex_rgb(v)) <= MAXLUM, "%s[%s] 亮部 > %d" % (name, k, MAXLUM)
        if warm:
            r, g, b = hex_rgb(v)
            assert r > g > b, "%s[%s] 不是暖黄色调 (R>G>B): %s" % (name, k, v)


# ── v5 结构断言 ────────────────────────────────────────────────────────────
def expected_brushed(bright2=None, overrides=None):
    return brushed_v5(bright2=bright2, overrides=overrides)


def max_vertical_run(art):
    """每列最长连续同字符段（无竖线检查）。"""
    mr = 1
    for x in range(16):
        run = 1
        for y in range(1, 16):
            if art[y][x] == art[y - 1][x]:
                run += 1
                mr = max(mr, run)
            else:
                run = 1
    return mr


def validate_art(name, spec, pal):
    art = spec["art"]
    assert len(art) == 16, (name, len(art))
    for y, row in enumerate(art):
        assert len(row) == 16, (name, y, len(row), repr(row))
        for x, ch in enumerate(row):
            assert ch in pal, (name, y, x, ch)
    pid, key = name.split("/")
    if pid == "v4_cabinet":
        assert "b" not in pal and "b" not in "".join(art), "柜体不允许黄铜 b"
        assert "e" not in "".join(art) and "d" not in "".join(art), "柜体字符画不允许 e/d（外框/阴影只由 mask 描边提供）"
        # 无任何竖线/竖缝：每列最长同色段 ≤ 3，且每列至少 3 种字符
        assert max_vertical_run(art) <= 3, (name, "max vertical run", max_vertical_run(art))
        for x in range(16):
            col = "".join(art[y][x] for y in range(16))
            assert len(set(col)) >= 3, (name, "列 %d 太单调" % x, col)


def validate_structure(name, spec):
    art = spec["art"]
    pid, key = name.split("/")
    if pid == "v4_cabinet":
        exp = expected_brushed(bright2="k")
        assert art == exp, (name, "图案与 brushed_v5(bright2=k) 不一致")
    elif key == "side":
        exp = expected_brushed(bright2=None, overrides={10: "b", 11: "m", 12: "l", 13: "m"})
        assert art == exp, (name, "图案与屋面 side 预期不一致")
        assert all(art[10][x] == "b" for x in range(16))
        assert all(art[11][x] == "m" for x in range(16))
        assert all(art[12][x] == "l" for x in range(16))
        assert all(art[13][x] == "m" for x in range(16))
        assert max_vertical_run(art) <= 3, (name, "max vertical run", max_vertical_run(art))
    elif key == "up":
        exp = make_roof_up()
        assert art == exp, (name, "图案与 make_roof_up() 不一致")
        for y in range(16):
            for x in range(16):
                r, c = x // 4, x % 4
                seg = c in (0, 1) and ((y + 2 * r) % 4) < 2
                if c == 0:
                    assert art[y][x] == ("H" if seg else "h"), (name, x, y)
                elif c == 1:
                    assert art[y][x] == ("h" if seg else "l"), (name, x, y)
                elif c == 2:
                    assert art[y][x] == "m", (name, x, y)
                else:
                    assert art[y][x] == "d", (name, x, y)
            assert art[y][15] == "d" and art[y][0] in ("h", "H"), (name, "rib seam", y)
    else:  # roof down
        exp = expected_brushed(bright2="k")
        assert art == exp, (name, "图案与 brushed_v5(bright2=k) 不一致")


# ── mask 契约（v5：角规则 —— 未连接边的高光/暗线延伸到相邻已连接边的 1px 角）──
def border_mask(g, pal, mask):
    top_c = bool(mask & 1)
    bot_c = bool(mask & 2)
    lef_c = bool(mask & 4)
    rig_c = bool(mask & 8)
    xs0 = 0 if lef_c else 1
    xs1 = 15 if rig_c else 14
    if not top_c:                       # 上：1px e + 1px h（延伸到已连接的左右角）
        for x in range(16):
            g[0][x] = pal["e"]
        for x in range(xs0, xs1 + 1):
            g[1][x] = pal["h"]
    if not bot_c:                       # 下：1px e + 1px d
        for x in range(16):
            g[15][x] = pal["e"]
        for x in range(xs0, xs1 + 1):
            g[14][x] = pal["d"]
    if not lef_c:                       # 左：1px e + 1px l（上/下已连接时延伸到 row0 / row14）
        for y in range(16):
            g[y][0] = pal["e"]
        ly0 = 0 if top_c else 1
        ly1 = 15 if bot_c else 14
        for y in range(ly0, ly1):
            g[y][1] = pal["l"]
    if not rig_c:                       # 右：1px e + 1px d（上/下已连接时延伸到 row0 / row15）
        for y in range(16):
            g[y][15] = pal["e"]
        ry0 = 0 if top_c else 1
        ry1 = 16 if bot_c else 15
        for y in range(ry0, ry1):
            g[y][14] = pal["d"]


def make_face(art, pal, cont_rows=()):
    def face(mask):
        g = [[pal[ch] for ch in row] for row in art]
        border_mask(g, pal, mask)
        x0 = 0 if (mask & 4) else 1
        x1 = 15 if (mask & 8) else 14
        for r in cont_rows:
            for x in range(x0, x1 + 1):
                g[r][x] = pal[art[r][x]]
        return g
    return face


def validate_mask_contract(name, art, pal, face, cont_rows=(), max_colors=6):
    for mask in range(16):
        g = face(mask)
        if not (mask & 1):
            assert all(g[0][x] == pal["e"] for x in range(16)), (name, mask, "top outline")
            assert all(g[1][x] == pal["h"] for x in range(2, 14)), (name, mask, "top hi")
        if not (mask & 2):
            assert all(g[15][x] == pal["e"] for x in range(16)), (name, mask, "bottom outline")
            if 14 not in cont_rows:
                assert all(g[14][x] == pal["d"] for x in range(2, 14)), (name, mask, "bottom sh")
        if not (mask & 4):
            assert all(g[y][0] == pal["e"] for y in range(16)), (name, mask, "left outline")
            assert all(g[y][1] == pal["l"] for y in range(2, 14) if y not in cont_rows), (name, mask, "left hi")
        if not (mask & 8):
            assert all(g[y][15] == pal["e"] for y in range(16)), (name, mask, "right outline")
            assert all(g[y][14] == pal["d"] for y in range(1, 15) if y not in cont_rows), (name, mask, "right sh")
        if mask & 1:
            assert all(g[0][x] == pal[art[0][x]] for x in range(2, 14)), (name, mask, "top connected")
        if mask & 2:
            assert all(g[15][x] == pal[art[15][x]] for x in range(2, 14)), (name, mask, "bottom connected")
        if mask & 4:
            assert all(g[y][0] == pal[art[y][0]] for y in range(2, 14)), (name, mask, "left connected")
        if mask & 8:
            assert all(g[y][15] == pal[art[y][15]] for y in range(2, 14)), (name, mask, "right connected")
        x0 = 0 if (mask & 4) else 1
        x1 = 15 if (mask & 8) else 14
        for r in cont_rows:
            assert all(g[r][x] == pal[art[r][x]] for x in range(x0, x1 + 1)), (name, mask, "cont row", r)
        cols = {c for row in g for c in row}
        assert 4 <= len(cols) <= max_colors, (name, mask, "色数 %d" % len(cols), sorted(cols))
        for c in cols:
            assert max(hex_rgb(c)) <= MAXLUM, (name, mask, c)


# ═══════════════════════════════════════════════════════════════════════════
# 旧贴图 / v4 图 / 旧连纹
# ═══════════════════════════════════════════════════════════════════════════
def old_conn_grid(pid, fin, face, mask):
    fn = M.CONN.get((pid, face))
    g = fn(mask, fin) if fn is not None else M.finished_face(pid, fin, face)
    return clamp_grid(g, MAXLUM)


def old_base_img(piece, face):
    p = os.path.join(SRC_TEX, "%s_%s.png" % (piece["id"], face))
    assert os.path.exists(p), "缺旧贴图: " + p
    return Image.open(p).convert("RGB")


_P4CACHE = {}


def prev4_img(piece, face, mask=0):
    key = face if face in ("up", "down") else "side"
    p = os.path.join(PREV4_TEX, "new_%s_%s_m%02d.png" % (piece["short"], key, mask))
    assert os.path.exists(p), "缺 v4 贴图: " + p
    if p not in _P4CACHE:
        _P4CACHE[p] = Image.open(p).convert("RGB")
    return _P4CACHE[p]


def new_face_grid(piece, face, mask):
    key = face if face in ("up", "down") else "side"
    return piece["_fn"][key](mask)


def old_img(piece, face, mask):
    return grid_to_im(old_conn_grid(piece["pid"], piece["fin"], face, mask))


def v4_img(piece, face, mask):
    return prev4_img(piece, face, mask)


def v5_img(piece, face, mask):
    return grid_to_im(new_face_grid(piece, face, mask))


# ═══════════════════════════════════════════════════════════════════════════
# 参照提取：原版（neoforge resources jar）+ Create jar
# ═══════════════════════════════════════════════════════════════════════════
VANILLA_FILES = {
    "stone": "assets/minecraft/textures/block/stone.png",
    "grass_block_top": "assets/minecraft/textures/block/grass_block_top.png",
    "iron_block": "assets/minecraft/textures/block/iron_block.png",
}
CREATE_FILES = {
    "andesite_casing": "assets/create/textures/block/andesite_casing.png",
    "brass_casing": "assets/create/textures/block/brass_casing.png",
    "copper_casing": "assets/create/textures/block/copper_casing.png",
    "industrial_iron_block": "assets/create/textures/block/industrial_iron_block.png",
}
CREATE_FALLBACK = {
    "industrial_iron_block": ["assets/create/textures/block/creative_casing.png",
                              "assets/create/textures/block/railway_casing.png"],
}
CREATE_CONN_FILES = {
    "andesite_casing_connected": "assets/create/textures/block/andesite_casing_connected.png",
    "brass_casing_connected": "assets/create/textures/block/brass_casing_connected.png",
    "copper_casing_connected": "assets/create/textures/block/copper_casing_connected.png",
}


def find_create_jar():
    cands = sorted(glob.glob(os.path.join(ROOT, "* create-*.jar")))
    if not cands:
        cands = [p for p in glob.glob(os.path.join(ROOT, "*create-*.jar")) if "addition" not in os.path.basename(p)]
    assert cands, "找不到 Create jar"
    return cands[0]


def extract_refs():
    vanilla, create, create_conn = {}, {}, {}
    with zipfile.ZipFile(VANILLA_JAR) as z:
        names = set(z.namelist())
        for key, path in VANILLA_FILES.items():
            assert path in names, "原版 jar 缺: " + path
            im = Image.open(io.BytesIO(z.read(path))).convert("RGB")
            assert im.size == (16, 16), (path, im.size)
            im.save(os.path.join(VANILLADIR, key + ".png"), format="PNG")
            vanilla[key] = im
    cj = find_create_jar()
    with zipfile.ZipFile(cj) as z:
        names = set(z.namelist())
        for key, path in CREATE_FILES.items():
            if path not in names:
                for alt in CREATE_FALLBACK.get(key, []):
                    if alt in names:
                        path = alt
                        break
            assert path in names, "Create jar 缺: " + path
            im = Image.open(io.BytesIO(z.read(path))).convert("RGB")
            assert im.size == (16, 16), (path, im.size)
            im.save(os.path.join(CREATEDIR, key + ".png"), format="PNG")
            create[key] = im
        for key, path in CREATE_CONN_FILES.items():
            if path in names:
                im = Image.open(io.BytesIO(z.read(path))).convert("RGB")
                im.save(os.path.join(CREATEDIR, key + ".png"), format="PNG")
                create_conn[key] = im
    return vanilla, create, create_conn


# ═══════════════════════════════════════════════════════════════════════════
# 指标
# ═══════════════════════════════════════════════════════════════════════════
def lum_arr(im):
    a = np.asarray(im.convert("RGB"), dtype=np.float64)
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def all_metrics(im):
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    from collections import Counter
    cc = Counter(tuple(int(v) for v in px) for px in a.reshape(-1, 3))
    colors = len(cc)
    seen = np.zeros((16, 16), dtype=bool)
    one = 0
    for y0 in range(16):
        for x0 in range(16):
            if seen[y0, x0]:
                continue
            c = a[y0, x0]
            st = [(x0, y0)]
            seen[y0, x0] = True
            n = 0
            while st:
                x, y = st.pop()
                n += 1
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16 and not seen[ny, nx] and (a[ny, nx] == c).all():
                        seen[ny, nx] = True
                        st.append((nx, ny))
            if n == 1:
                one += n
    iso = 0
    for y in range(16):
        for x in range(16):
            c = a[y, x]
            same = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16 and (a[ny, nx] == c).all():
                    same = True
                    break
            if not same:
                iso += 1
    adj = (float(np.abs(np.diff(lum, axis=1)).mean()) + float(np.abs(np.diff(lum, axis=0)).mean())) / 2.0

    def ac(lag, axis):
        if axis == 0:
            x = lum[:, :-lag].ravel(); y = lum[:, lag:].ravel()
        else:
            x = lum[:-lag, :].ravel(); y = lum[lag:, :].ravel()
        if x.std() < 1e-9 or y.std() < 1e-9:
            return 1.0
        return float(np.corrcoef(x, y)[0, 1])

    def rep(lag, axis):
        if axis == 0:
            eq = (a[:, :-lag] == a[:, lag:]).all(axis=2)
        else:
            eq = (a[:-lag, :] == a[lag:, :]).all(axis=2)
        return float(eq.mean() * 100.0)

    lr = float((a == a[:, ::-1, :]).all(axis=2).mean())
    tb = float((a == a[::-1, :, :]).all(axis=2).mean())
    return {
        "colors": colors, "mean": float(lum.mean()), "std": float(lum.std()),
        "min": float(lum.min()), "max": float(lum.max()), "range": float(lum.max() - lum.min()),
        "one_px": one / 256.0 * 100.0, "iso_n": iso, "iso": iso / 256.0 * 100.0,
        "adj": adj, "ac_x4": ac(4, 0), "ac_x8": ac(8, 0), "ac_y4": ac(4, 1), "ac_y8": ac(8, 1),
        "rep_x4": rep(4, 0), "rep_x8": rep(8, 0), "rep_y4": rep(4, 1), "rep_y8": rep(8, 1),
        "lr": lr, "tb": tb,
    }


def dim_sim(im):
    a = np.asarray(im.convert("RGB"), dtype=np.float64)
    a = a * 0.4 + np.array([2.0, 4.0, 8.0])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def band_gap(im, bright_mod, seam_mod, structural=()):
    """横向 4 行拉丝带：亮行 vs 暗缝行 平均亮度差（用 m15 设计面）。"""
    L = lum_arr(im)
    bright = [y for y in range(16) if y % 4 in bright_mod and y not in structural]
    seam = [y for y in range(16) if y % 4 in seam_mod and y not in structural]
    b = float(L[bright, :].mean())
    s = float(L[seam, :].mean())
    return {"bright": b, "seam": s, "gap": (b - s) / b * 100.0}


def continuity(im):
    """跨块连续度：块内相邻列/行 |ΔL| 均值 vs 块边界（col15→col0 / row15→row0）|ΔL| 均值；
       另给屋面 up 肋边（x=3→4、7→8、11→12）同相位均差。"""
    L = lum_arr(im)
    ax = np.abs(np.diff(L, axis=1))
    ay = np.abs(np.diff(L, axis=0))
    bx = np.abs(L[:, 0] - L[:, 15])
    by = np.abs(L[0, :] - L[15, :])
    rib = (float(np.abs(L[:, 3] - L[:, 4]).mean()) + float(np.abs(L[:, 7] - L[:, 8]).mean())
           + float(np.abs(L[:, 11] - L[:, 12]).mean())) / 3.0
    return {"intra_x": float(ax.mean()), "intra_x_max": float(ax.max()), "bnd_x": float(bx.mean()),
            "intra_y": float(ay.mean()), "intra_y_max": float(ay.max()), "bnd_y": float(by.mean()),
            "rib_edge": rib}


# ═══════════════════════════════════════════════════════════════════════════
# 多块拼接图 & 连纹渲染
# ═══════════════════════════════════════════════════════════════════════════
def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def tile_im(im, nx, ny):
    out = Image.new("RGB", (nx * 16, ny * 16))
    for j in range(ny):
        for i in range(nx):
            out.paste(im, (i * 16, j * 16))
    return out


def mask_compose_img(n, face, img_fn, k):
    """n×n 格：每格 mask 按格内 4 邻接（内格 m15，边格部分连接，角格两向连接），贴 m15/边缘块按 mask。"""
    W = n * 16
    out = Image.new("RGB", (W, W))
    for gy in range(n):
        for gx in range(n):
            mask = 0
            if gy > 0:
                mask |= 1
            if gy < n - 1:
                mask |= 2
            if gx > 0:
                mask |= 4
            if gx < n - 1:
                mask |= 8
            out.paste(img_fn(face, mask), (gx * 16, gy * 16))
    return upscale(out, k)


NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def face_mask_at(x, y, z, face, occ):
    mask = 0
    for bit, (dx, dy, dz) in zip((1, 2, 4, 8), M.FACE_DIRS[face]):
        if (x + dx, y + dy, z + dz) in occ:
            mask |= bit
    return mask


def render_conn_scene(sx, sy, sz, img_fn, az=45.0, el=26.0, W=560):
    occ = {(x, y, z) for y in range(sy) for z in range(sz) for x in range(sx)}
    texs, tris, cache = [], [], {}
    for (x, y, z) in sorted(occ, key=lambda c: (c[1], c[2], c[0])):
        for face in FACES:
            n = NORMAL[face]
            if (x + n[0], y + n[1], z + n[2]) in occ:
                continue
            mask = face_mask_at(x, y, z, face, occ)
            key = (face, mask)
            if key not in cache:
                cache[key] = len(texs)
                texs.append(R.to_tex(img_fn(face, mask)))
            idx = cache[key]
            f = (x * 16.0, y * 16.0, z * 16.0)
            t = (x * 16.0 + 16.0, y * 16.0 + 16.0, z * 16.0 + 16.0)
            corners = R._corners(f, t, face)
            uvc = R._uv_corners((0.0, 0.0, 16.0, 16.0), 0)
            sh = R.SHADE[face]
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [corners[a], corners[b], corners[c]],
                             "uv": [uvc[a], uvc[b], uvc[c]], "shade": sh, "tex": idx})
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(22, 24, 28),
                    center=center, fit=fit, margin=0.88)


def strip_img(left_grid, right_grid, scale=8):
    im = Image.new("RGB", (32, 16))
    for (ox, g) in ((0, left_grid), (16, right_grid)):
        for y in range(16):
            for x in range(16):
                im.putpixel((ox + x, y), hex_rgb(g[y][x]))
    return im.resize((32 * scale, 16 * scale), Image.NEAREST)


def strip_img_imgs(left_im, right_im, scale=8):
    im = Image.new("RGB", (32, 16))
    im.paste(left_im, (0, 0))
    im.paste(right_im, (16, 0))
    return im.resize((32 * scale, 16 * scale), Image.NEAREST)


def img_b64(im, fmt="PNG", **kw):
    buf = io.BytesIO()
    im.save(buf, format=fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def swatches(pal, pal_name, note=""):
    n = sum(1 for k in SWATCH_ORDER if k in pal)
    out = ["<div class='pal'><div class='palname'>%s（%d 色）%s</div><div class='sw'>" % (pal_name, n, note)]
    for k in SWATCH_ORDER:
        if k not in pal:
            continue
        v = pal[k]
        out.append("<div class='c'><div class='chip' style='background:%s'></div>"
                   "<div class='rl'><b>%s</b> %s</div><div class='hx'>%s · L%d</div></div>"
                   % (v, k, ROLE_NAMES.get(k, k), v, round(lum_of(v))))
    out.append("</div></div>")
    return "".join(out)


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    os.makedirs(OUT, exist_ok=True)
    for d in (TEXDIR, VIEWDIR, CREATEDIR, VANILLADIR):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # 1) 色板 / 字符画 / 结构 / mask 契约校验
    check_palette("PAL_CREAM", PAL_CREAM, ("e", "d", "m", "k", "l", "h"), warm=True)
    check_palette("PAL_GRAPHITE", PAL_GRAPHITE, ("e", "d", "m", "l", "h", "H", "b"))
    check_palette("PAL_DARK", PAL_DARK, ("e", "d", "m", "k", "l", "h"))
    # 奶油色板：旧版暖黄奶油（m/l/h 旧值 + 新 k 次亮档），无黄铜
    assert PAL_CREAM["m"] == "#d3c8aa" and PAL_CREAM["l"] == "#e7dcbd" and PAL_CREAM["h"] == "#eee7c9"
    assert "b" not in PAL_CREAM
    for piece in PIECES:
        piece["_fn"] = {}
        for key in ("side", "up", "down"):
            spec = piece[key]
            pal = PALETTES[spec["pal"]]
            name = "%s/%s" % (piece["id"], key)
            validate_art(name, spec, pal)
            validate_structure(name, spec)
            piece["_fn"][key] = make_face(spec["art"], pal, spec["cont_rows"])
            validate_mask_contract(name, spec["art"], pal, piece["_fn"][key], spec["cont_rows"])
    print("v5 art / structure / mask-contract OK (cabinet vertical-line-free, brass-free)")

    # 2) 新贴图 mask 0..15 → _tex/new_<short>_<side|up|down>_mNN.png（96 张）
    new_mask_imgs, mask_files = {}, []
    for piece in PIECES:
        for key in ("side", "up", "down"):
            for mask in range(16):
                g = piece["_fn"][key](mask)
                im = grid_to_im(g)
                assert im.size == (16, 16)
                assert max(max(hex_rgb(c)) for row in g for c in row) <= MAXLUM, (piece["id"], key, mask, "通道 > 238")
                fn = "new_%s_%s_m%02d.png" % (piece["short"], key, mask)
                im.save(os.path.join(TEXDIR, fn), format="PNG")
                mask_files.append(fn)
                new_mask_imgs[(piece["id"], key, mask)] = im
            hs = {new_mask_imgs[(piece["id"], key, m)].tobytes() for m in range(16)}
            assert len(hs) == 16, (piece["id"], key, "mask 变体有重复")
            # 全 mask 断言：16×16、≤238、4–6 色、孤立像素 0、1px 分量 0
            for m in range(16):
                mm = all_metrics(new_mask_imgs[(piece["id"], key, m)])
                assert mm["max"] <= MAXLUM and 4 <= mm["colors"] <= 6, (piece["id"], key, m, mm["colors"], mm["max"])
                assert mm["iso_n"] == 0, (piece["id"], key, m, "iso", mm["iso_n"])
                assert mm["one_px"] == 0.0, (piece["id"], key, m, "one_px", mm["one_px"])
    assert len(mask_files) == 96
    print("saved mask textures:", len(mask_files), "| all 96 masks 16x16 / <=238 / 4-6 colors / iso=0 / 1px=0 OK")

    # 3) 参照提取 + 指标
    vanilla_imgs, create_imgs, create_conn = extract_refs()
    vanilla_m = {k: all_metrics(v) for k, v in vanilla_imgs.items()}
    create_m = {k: all_metrics(v) for k, v in create_imgs.items()}
    c3 = ["andesite_casing", "brass_casing", "copper_casing"]
    create_avg = {}
    for fld in ("colors", "mean", "std", "range", "one_px", "iso_n", "iso", "adj",
                "ac_x4", "ac_x8", "ac_y4", "ac_y8", "rep_x4", "rep_x8", "rep_y4", "rep_y8", "lr", "tb"):
        create_avg[fld] = sum(create_m[k][fld] for k in c3) / len(c3)
    for k, s in list(vanilla_m.items()) + list(create_m.items()):
        print("REF %-24s col %2d std %4.1f rng %3.0f-%-3.0f 1px %2.0f%% adj %4.1f | ac x4 %+.2f y4 %+.2f | rep x4 %2.0f y4 %2.0f"
              % (k, s["colors"], s["std"], s["min"], s["max"], s["one_px"], s["adj"],
                 s["ac_x4"], s["ac_y4"], s["rep_x4"], s["rep_y4"]))
    print("REF Create3-avg            col %4.1f std %4.1f rng %3.0f      1px %2.0f%% adj %4.1f | ac x4 %+.2f y4 %+.2f | rep x4 %2.0f y4 %2.0f"
          % (create_avg["colors"], create_avg["std"], create_avg["range"], create_avg["one_px"], create_avg["adj"],
             create_avg["ac_x4"], create_avg["ac_y4"], create_avg["rep_x4"], create_avg["rep_y4"]))

    # 4) 三版对照：旧（src）/ v4（trial4 _tex m00）/ v5（本脚本）；指标 + 断言
    metrics, comp_b64 = {}, {}
    for piece in PIECES:
        for face in FACES:
            key = face if face in ("up", "down") else "side"
            im_old = old_base_img(piece, face)
            im_v4 = prev4_img(piece, face, 0)
            im_v5 = grid_to_im(piece["_fn"][key](0))
            m_old, m_v4, m_v5 = all_metrics(im_old), all_metrics(im_v4), all_metrics(im_v5)
            metrics[(piece["id"], face)] = {"old": m_old, "v4": m_v4, "v5": m_v5}
            # ── v5 新面（m00）断言 ──
            assert im_v5.size == (16, 16)
            assert m_v5["max"] <= MAXLUM, (piece["id"], face, "max", m_v5["max"])
            assert 4 <= m_v5["colors"] <= 6, (piece["id"], face, "colors", m_v5["colors"])
            assert 25.0 <= m_v5["std"] <= 40.0, (piece["id"], face, "lumStd", m_v5["std"])
            assert 90.0 <= m_v5["range"] <= 140.0, (piece["id"], face, "range", m_v5["range"])
            assert m_v5["iso_n"] == 0, (piece["id"], face, "iso", m_v5["iso_n"])
            assert m_v5["one_px"] == 0.0, (piece["id"], face, "one_px", m_v5["one_px"])
            assert m_v5["adj"] <= 25.0, (piece["id"], face, "adj", m_v5["adj"])
            comp_b64[(piece["id"], face)] = {
                "old": img_b64(upscale(im_old, 8)),
                "v4": img_b64(upscale(im_v4, 8)),
                "v5": img_b64(upscale(im_v5, 8)),
                "v5_sim": img_b64(upscale(dim_sim(im_v5), 8)),
                "m15": img_b64(upscale(new_mask_imgs[(piece["id"], key, 15)], 8)),
            }
    for piece in PIECES:
        for key in ("side", "up", "down"):
            print("%-16s %-4s art colors=%d cont_rows=%s" % (piece["short"], key,
                                                              len(set("".join(piece[key]["art"]))), piece[key]["cont_rows"]))

    ref_b64 = {("vanilla/" + k): img_b64(upscale(v, 8)) for k, v in vanilla_imgs.items()}
    ref_b64.update({("create/" + k): img_b64(upscale(v, 8)) for k, v in create_imgs.items()})
    conn_b64 = {k: img_b64(v) for k, v in create_conn.items()}

    # 4b) 带间亮度差（m15）：v4 → v5
    band_rows = []
    for piece in PIECES:
        for key in ("side", "up", "down"):
            if piece["id"] == "v4_roof_graphite" and key == "up":
                continue
            v5im = new_mask_imgs[(piece["id"], key, 15)]
            v4im = prev4_img(piece, key, 15)
            st4 = (10, 12, 13) if (piece["id"] == "v4_roof_graphite" and key == "side") else ()
            st5 = (10, 11, 12, 13) if (piece["id"] == "v4_roof_graphite" and key == "side") else ()
            g4 = band_gap(v4im, (1, 2), (3,), st4)
            g5 = band_gap(v5im, (0, 3), (1,), st5)
            band_rows.append({"id": piece["id"], "key": key, "v4": g4, "v5": g5})
            print("BAND %-16s %-4s v4 bright %.1f seam %.1f gap %.1f%% | v5 bright %.1f seam %.1f gap %.1f%%"
                  % (piece["id"], key, g4["bright"], g4["seam"], g4["gap"], g5["bright"], g5["seam"], g5["gap"]))
            if key == "down":
                assert g5["gap"] <= 13.0, (piece["id"], key, g5["gap"])
            if piece["id"] == "v4_cabinet":
                assert g5["gap"] <= 12.0 and g4["gap"] <= 12.0, (piece["id"], key, g4["gap"], g5["gap"])

    # 4c) 跨块连续度（m15 单块）：旧 / v4 / v5 × 6 面
    CONT_FACES = [
        ("v4_cabinet", "north", "side", False),
        ("v4_cabinet", "up", "up", False),
        ("v4_cabinet", "down", "down", False),
        ("v4_roof_graphite", "north", "side", False),
        ("v4_roof_graphite", "up", "up", True),
        ("v4_roof_graphite", "down", "down", False),
    ]
    piece_by_id = {p["id"]: p for p in PIECES}
    cont_rows = []
    for (pid_block, face, key, is_rib) in CONT_FACES:
        piece = piece_by_id[pid_block]
        for ver in ("old", "v4", "v5"):
            if ver == "old":
                im = old_img(piece, face, 15)
            elif ver == "v4":
                im = prev4_img(piece, face, 15)
            else:
                im = grid_to_im(piece["_fn"][key](15))
            c = continuity(im)
            if is_rib:
                ok = abs(c["bnd_x"] - c["rib_edge"]) < 0.01 and c["bnd_y"] <= c["intra_y_max"] + 1e-6
                extra = "边界=肋边(同相位)"
            elif ver == "old":
                ok = c["bnd_x"] <= c["intra_x"] + 0.5 and c["bnd_y"] <= c["intra_y"] + 0.5
                extra = "平涂" if (c["intra_x"] == 0 and c["intra_y"] == 0) else "水平条纹"
            else:
                ok = c["bnd_x"] <= c["intra_x"] + 0.5 and c["bnd_y"] <= c["intra_y"] + 0.5
                extra = "无缝" if ok else "有台阶"
            cont_rows.append({"id": pid_block, "key": key, "face": face, "ver": ver, "is_rib": is_rib, "c": c, "ok": ok, "extra": extra})
            print("CONT %-6s %-16s %-4s intra_x %6.2f (max %5.1f) bnd_x %6.2f | intra_y %6.2f (max %5.1f) bnd_y %6.2f | rib %6.2f | %s"
                  % (ver, pid_block, key, c["intra_x"], c["intra_x_max"], c["bnd_x"], c["intra_y"], c["intra_y_max"], c["bnd_y"], c["rib_edge"], extra))
    # v5 连续度断言
    for r in cont_rows:
        if r["ver"] != "v5":
            continue
        c = r["c"]
        if r["is_rib"]:
            assert abs(c["bnd_x"] - c["rib_edge"]) < 0.01, ("roof up 肋边不连续", c)
            assert c["bnd_y"] <= c["intra_y_max"] + 1e-6, ("roof up 横缝", c)
        else:
            assert c["bnd_x"] <= 0.05, ("v5 跨块 x 台阶", r["id"], r["key"], c["bnd_x"])
            assert c["bnd_y"] <= c["intra_y"] + 0.5, ("v5 跨块 y 台阶", r["id"], r["key"], c["bnd_y"], c["intra_y"])
    # v4 确为台阶（证明指标有区分力）
    v4_side = [r for r in cont_rows if r["ver"] == "v4" and r["id"] == "v4_cabinet" and r["key"] == "side"][0]["c"]
    v5_side = [r for r in cont_rows if r["ver"] == "v5" and r["id"] == "v4_cabinet" and r["key"] == "side"][0]["c"]
    assert v4_side["bnd_x"] > v4_side["intra_x"] + 3.0, v4_side
    assert v5_side["bnd_x"] <= 0.05, v5_side
    v4_rside = [r for r in cont_rows if r["ver"] == "v4" and r["id"] == "v4_roof_graphite" and r["key"] == "side"][0]["c"]
    assert v4_rside["bnd_x"] > v4_rside["intra_x"] + 5.0, v4_rside

    # 5) 多块拼接展示图（放页面最前面）：平铺 4×4 + 3×3 mask 墙 / 4×4 mask 顶 + 竖向叠放
    SHOWS = [
        {"key": "tile4_cabinet_side", "pid": "v4_cabinet", "face": "north", "kind": "tile", "nx": 4, "ny": 4, "scale": 6,
         "title": "柜体 side · 4×4 平铺（m15，64×64→384）",
         "hint": "看：横向拉丝带跨块是否接得上、斜向高光段是否连成斜线、有没有每块重复的亮段 / 暗柱 / 竖缝"},
        {"key": "wall3_cabinet_side", "pid": "v4_cabinet", "face": "north", "kind": "mask", "n": 3, "scale": 8,
         "title": "柜体 side · 3×3 mask 墙（48×48→384；内格 m15、边格/角格按 mask）",
         "hint": "看：每格边缘的描边/高光是否连成一片；v4 的右端暗边+左起亮段在 3×3 里是一格一格的竖条"},
        {"key": "tile4_cabinet_up", "pid": "v4_cabinet", "face": "up", "kind": "tile", "nx": 4, "ny": 4, "scale": 6,
         "title": "柜体 up · 4×4 平铺（m15，64×64→384）",
         "hint": "看：去掉 col9 细缝后，顶面只剩奶黄水平拉丝 + 斜向高光，跨块无竖线"},
        {"key": "tile4_roof_side", "pid": "v4_roof_graphite", "face": "north", "kind": "tile", "nx": 4, "ny": 4, "scale": 6,
         "title": "屋面 side · 4×4 平铺（m15，64×64→384）",
         "hint": "看：黄铜压条 row10 + 暗缝带 row11 + 钢线 row12/13 是否横贯全墙；v4 的右端渐暗是否造成竖条"},
        {"key": "stack24_roof_side", "pid": "v4_roof_graphite", "face": "north", "kind": "tile", "nx": 4, "ny": 2, "scale": 6,
         "title": "屋面 side · 2 块高 × 4 块宽 叠放（m15，64×32→384×192）",
         "hint": "看：竖向两块叠放的 row15→row0 衔接（v5 row15=l 亮行 → row0=l 亮行，零台阶）"},
        {"key": "tile4_roof_up", "pid": "v4_roof_graphite", "face": "up", "kind": "tile", "nx": 4, "ny": 4, "scale": 6,
         "title": "屋面 up · 4×4 平铺（m15，64×64→384）",
         "hint": "看：4px 肋 + 2×2 错位高光段跨块是否无缝（((y+2r)%4)&lt;2，周期 8|16）；无竖缝/横缝"},
        {"key": "top4_roof_up", "pid": "v4_roof_graphite", "face": "up", "kind": "mask", "n": 4, "scale": 6,
         "title": "屋面 up · 4×4 mask 顶图（16 格；内 2×2 = m15，边/角格按 mask）",
         "hint": "看：屋面四周边缘块的描边/高光过渡；中间 m15 全连"},
        {"key": "tile4_down", "pid": "v4_cabinet", "face": "down", "kind": "tile", "nx": 4, "ny": 4, "scale": 6,
         "title": "暗钢 down · 4×4 平铺（m15；两件 down 相同，64×64→384）",
         "hint": "看：暗钢拉丝带 + 斜向高光跨块；去掉右端渐暗后不再一格一格"},
    ]
    shows = []
    for sh in SHOWS:
        piece = piece_by_id[sh["pid"]]
        face = sh["face"]
        imgs = {}
        for ver, fn in (("old", old_img), ("v4", v4_img), ("v5", v5_img)):
            if sh["kind"] == "tile":
                im = tile_im(fn(piece, face, 15), sh["nx"], sh["ny"])
                im = upscale(im, sh["scale"])
            else:
                im = mask_compose_img(sh["n"], face, lambda f, m, p=piece, g=fn: g(p, f, m), sh["scale"])
            fn_out = "%s_%s.png" % (sh["key"], ver)
            im.save(os.path.join(VIEWDIR, fn_out), format="PNG")
            imgs[ver] = img_b64(im)
        # 平铺重复检测：4×4 平铺 = 单块 np.tile（不含每块例外元素）
        if sh["kind"] == "tile":
            s15 = v5_img(piece, face, 15)
            t4 = tile_im(s15, 4, 4)
            a = np.asarray(t4)
            b = np.tile(np.asarray(s15), (4, 4, 1))
            assert np.array_equal(a, b), (sh["key"], "平铺不是纯周期重复")
        shows.append({"sh": sh, "imgs": imgs})
    print("showcase images:", len(shows) * 3)

    # 5b) 连纹演示（旧 / v4 / v5）+ 条文
    SCENES = [("v4_cabinet", "柜体 2×2×2", 2, 2, 2),
              ("v4_roof_graphite", "屋面 4×1×4", 4, 1, 4)]
    conn_result = {}
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        img_old = lambda face, mask, p=piece: old_img(p, face, mask)
        img_v4 = lambda face, mask, p=piece: v4_img(p, face, mask)
        img_v5 = lambda face, mask, p=piece: v5_img(p, face, mask)
        im_old = render_conn_scene(sx, sy, sz, img_old, az=45.0, el=26.0, W=560)
        im_v4c = render_conn_scene(sx, sy, sz, img_v4, az=45.0, el=26.0, W=560)
        im_v5c = render_conn_scene(sx, sy, sz, img_v5, az=45.0, el=26.0, W=560)
        im_old.save(os.path.join(VIEWDIR, "conn_%s_old.png" % piece["short"]))
        im_v4c.save(os.path.join(VIEWDIR, "conn_%s_v4.png" % piece["short"]))
        im_v5c.save(os.path.join(VIEWDIR, "conn_%s_v5.png" % piece["short"]))
        a = np.asarray(im_old.convert("RGB"), dtype=np.int16)
        b4 = np.asarray(im_v4c.convert("RGB"), dtype=np.int16)
        b5 = np.asarray(im_v5c.convert("RGB"), dtype=np.int16)
        diff_old = int((np.abs(a - b5).max(axis=2) > 8).sum())
        diff_v4 = int((np.abs(b4 - b5).max(axis=2) > 8).sum())
        assert diff_old > 500 and diff_v4 > 500, (pid_block, "连纹差异太小", diff_old, diff_v4)
        strips = {}
        faces_strip = [("side", "north")]
        if pid_block == "v4_roof_graphite":
            faces_strip.append(("up", "up"))
        for skey, face in faces_strip:
            s_old = strip_img(old_conn_grid(piece["pid"], piece["fin"], face, 8),
                              old_conn_grid(piece["pid"], piece["fin"], face, 4))
            s_v4 = strip_img_imgs(prev4_img(piece, face, 8), prev4_img(piece, face, 4))
            s_v5 = strip_img(new_face_grid(piece, face, 8), new_face_grid(piece, face, 4))
            s_old.save(os.path.join(VIEWDIR, "strip_%s_%s_old.png" % (piece["short"], skey)))
            s_v4.save(os.path.join(VIEWDIR, "strip_%s_%s_v4.png" % (piece["short"], skey)))
            s_v5.save(os.path.join(VIEWDIR, "strip_%s_%s_v5.png" % (piece["short"], skey)))
            gL = new_face_grid(piece, face, 8)
            gR = new_face_grid(piece, face, 4)
            pal = PALETTES[piece["main"]]
            eL = [gL[y][15] for y in range(1, 15)]
            eR = [gR[y][0] for y in range(1, 15)]
            assert not all(c == pal["e"] for c in eL), (pid_block, skey, "共边左列仍是描边")
            assert not all(c == pal["e"] for c in eR), (pid_block, skey, "共边右列仍是描边")
            if pid_block == "v4_cabinet" and skey == "side":
                # 共边整列一致（全部 16 行）→ 跨块无缝的强断言
                assert all(gL[y][15] == gR[y][0] for y in range(16)), "柜体 side 条文共边不同色"
            if pid_block == "v4_roof_graphite" and skey == "side":
                assert all(gL[y][15] == gR[y][0] for y in range(16)), "屋面 side 条文共边不同色"
                # 条文左右外缘仍是未连接边：左 tile col0=e、右 tile col15=e；黄铜压条在其余列贯通
                assert all(gL[10][x] == pal["b"] for x in range(1, 16)), "黄铜压条不连续 (左)"
                assert all(gR[10][x] == pal["b"] for x in range(0, 15)), "黄铜压条不连续 (右)"
                for rr in (11, 12, 13):
                    assert len(set(gL[rr][1:15]) | set(gR[rr][1:15])) == 1, ("屋面檐口结构行不连续", rr)
            if pid_block == "v4_roof_graphite" and skey == "up":
                assert all(gL[y][15] == pal["d"] for y in range(2, 14)), "屋面条文 col15 不是暗带"
                assert all(gR[y][0] in (pal["h"], pal["H"]) for y in range(2, 14)), "屋面条文 col0 不是亮带"
            strips[skey] = {"old": img_b64(s_old), "v4": img_b64(s_v4), "v5": img_b64(s_v5)}
        conn_result[pid_block] = {"label": label, "diff_old": diff_old, "diff_v4": diff_v4,
                                  "old": img_b64(im_old), "v4": img_b64(im_v4c), "v5": img_b64(im_v5c), "strips": strips}
        print("conn %-16s diff(old vs v5)=%d px  diff(v4 vs v5)=%d px" % (piece["short"], diff_old, diff_v4))

    # 6) 汇总（每件 6 面平均）
    piece_summary = {}
    for piece in PIECES:
        fs = [metrics[(piece["id"], f)] for f in FACES]
        avg = {}
        for tag in ("old", "v4", "v5"):
            avg[tag] = {fld: sum(x[tag][fld] for x in fs) / 6.0
                        for fld in ("colors", "std", "range", "one_px", "adj", "iso_n",
                                    "ac_x4", "ac_y4", "rep_x4", "rep_y4", "lr")}
        piece_summary[piece["id"]] = avg
        print("%-16s col %.1f/%.1f/%.1f | std %.1f/%.1f/%.1f | 1px %.0f/%.0f/%.0f%% | adj %.1f/%.1f/%.1f | ac x4 %+.2f/%+.2f/%+.2f y4 %+.2f/%+.2f/%+.2f | rep y4 %.0f/%.0f/%.0f"
              % (piece["short"],
                 avg["old"]["colors"], avg["v4"]["colors"], avg["v5"]["colors"],
                 avg["old"]["std"], avg["v4"]["std"], avg["v5"]["std"],
                 avg["old"]["one_px"], avg["v4"]["one_px"], avg["v5"]["one_px"],
                 avg["old"]["adj"], avg["v4"]["adj"], avg["v5"]["adj"],
                 avg["old"]["ac_x4"], avg["v4"]["ac_x4"], avg["v5"]["ac_x4"],
                 avg["old"]["ac_y4"], avg["v4"]["ac_y4"], avg["v5"]["ac_y4"],
                 avg["old"]["rep_y4"], avg["v4"]["rep_y4"], avg["v5"]["rep_y4"]))

    m15_metrics = [all_metrics(new_mask_imgs[(p["id"], k, 15)]) for p in PIECES for k in ("side", "up", "down")]
    m15_acx = (min(x["ac_x4"] for x in m15_metrics), max(x["ac_x4"] for x in m15_metrics))
    m15_acy = (min(x["ac_y4"] for x in m15_metrics), max(x["ac_y4"] for x in m15_metrics))
    m15_rep = (min(x["rep_y4"] for x in m15_metrics), max(x["rep_y4"] for x in m15_metrics))
    m15_std = (min(x["std"] for x in m15_metrics), max(x["std"] for x in m15_metrics))

    nm = [metrics[(p["id"], f)]["v5"] for p in PIECES for f in FACES]
    n4 = [metrics[(p["id"], f)]["v4"] for p in PIECES for f in FACES]
    vr = (min(n["std"] for n in nm), max(n["std"] for n in nm))
    vrr = (min(n["range"] for n in nm), max(n["range"] for n in nm))
    v4r = (min(n["std"] for n in n4), max(n["std"] for n in n4))
    v4rr = (min(n["range"] for n in n4), max(n["range"] for n in n4))
    max_ch_all = max(int(np.asarray(new_mask_imgs[(p["id"], k, m)]).max())
                     for p in PIECES for k in ("side", "up", "down") for m in range(16))
    max_iso_all = max(all_metrics(new_mask_imgs[(p["id"], k, m)])["iso_n"] for p in PIECES for k in ("side", "up", "down") for m in range(16))
    max_one_all = max(all_metrics(new_mask_imgs[(p["id"], k, m)])["one_px"] for p in PIECES for k in ("side", "up", "down") for m in range(16))

    def crow(pid_block, key, ver):
        for r in cont_rows:
            if r["id"] == pid_block and r["key"] == key and r["ver"] == ver:
                return r
        raise KeyError((pid_block, key, ver))

    c_cab_old = crow("v4_cabinet", "side", "old"); c_cab_v4 = crow("v4_cabinet", "side", "v4"); c_cab_v5 = crow("v4_cabinet", "side", "v5")
    c_cabup_v4 = crow("v4_cabinet", "up", "v4"); c_cabup_v5 = crow("v4_cabinet", "up", "v5")
    c_dk_v4 = crow("v4_cabinet", "down", "v4"); c_dk_v5 = crow("v4_cabinet", "down", "v5")
    c_rs_v4 = crow("v4_roof_graphite", "side", "v4"); c_rs_v5 = crow("v4_roof_graphite", "side", "v5")
    c_ru_old = crow("v4_roof_graphite", "up", "old"); c_ru_v4 = crow("v4_roof_graphite", "up", "v4"); c_ru_v5 = crow("v4_roof_graphite", "up", "v5")

    # 7) HTML
    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--ok:#7fbf6e;--bad:#d9774b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:14px 0 8px;font-size:16px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1560px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:16px 0;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:12px;padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.body{padding:10px 16px 14px}
.dimtxt{color:var(--dim);font-size:12px}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.pal{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:6px 0}
.palname{font-family:Consolas,monospace;font-size:12px;color:var(--dim);margin-bottom:5px}
.sw{display:grid;grid-template-columns:repeat(6,1fr);gap:6px}
.sw .c{text-align:center}
.sw .chip{height:30px;border-radius:5px;border:1px solid #0006}
.sw .rl{font-size:11px;color:var(--tx);margin-top:3px;line-height:1.3}
.sw .hx{font-size:10px;color:var(--dim);font-family:Consolas,monospace}
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:10px 14px}
.trio .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.trio img{width:100%;max-width:384px;image-rendering:pixelated;display:block;border-radius:6px;background:#16181d;margin:0 auto}
.trio .lab{font-size:12px;color:var(--dim);margin-bottom:5px;text-align:center}
.showcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:14px 0;overflow:hidden}
.showcard .hd{padding:10px 16px;background:var(--panel2);border-bottom:1px solid var(--line);display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.showcard .hd .hint{color:var(--dim);font-size:12px;margin-left:auto}
.facegrid{display:grid;grid-template-columns:74px repeat(5,1fr);gap:8px;align-items:center;padding:4px 0}
.facegrid .fh{font-family:Consolas,monospace;font-size:12px;color:var(--dim)}
.facegrid img{width:100%;max-width:118px;image-rendering:pixelated;display:block;border-radius:4px;background:#16181d;border:1px solid var(--line);margin:0 auto}
.facegrid .cl{font-size:11px;color:var(--dim);text-align:center;margin-bottom:2px}
.refs{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:10px}
.refs .r{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.refs img{width:100%;max-width:128px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px;background:#16181d;border:1px solid var(--line)}
.refs .lab{font-size:11px;color:var(--dim);margin-bottom:4px}
.refs .st{font-size:10px;color:var(--dim);font-family:Consolas,monospace;margin-top:4px;line-height:1.4}
.conn3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:10px 14px}
.conn3 .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.conn3 img{width:100%;display:block;border-radius:6px;background:#16181d}
.conn3 .lab{font-size:12px;color:var(--dim);margin-bottom:5px}
.strips{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:0 14px 12px}
.strips .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.strips img{width:100%;max-width:360px;image-rendering:pixelated;display:block;border-radius:4px;background:#16181d}
.strips .lab{font-size:12px;color:var(--dim);margin-bottom:5px}
.scroll{overflow-x:auto;margin:8px 0}
table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:5px 6px;text-align:left;vertical-align:top;font-size:11.5px}
th{background:var(--panel2);color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
td.num{font-family:Consolas,monospace;white-space:nowrap}
td.p{font-family:Consolas,monospace;font-size:10px;text-align:center;padding:4px 3px}
td.okc{color:var(--ok);font-weight:600}
td.badc{color:var(--bad);font-weight:600}
.thgrp{text-align:center;color:var(--tx);background:#232833}
.subth{text-align:center;font-size:10px;padding:3px 3px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.grid2{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.maskgrid{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;margin-top:6px}
.maskgrid .m{background:#14171c;border:1px solid var(--line);border-radius:6px;padding:4px;text-align:center}
.maskgrid img{width:100%;max-width:72px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:3px}
.maskgrid .lab{font-family:Consolas,monospace;font-size:10px;color:var(--dim);margin-top:2px}
details{background:#14171c;border:1px solid var(--line);border-radius:8px;margin:8px 14px 12px;padding:8px 12px}
summary{cursor:pointer;font-size:13px;color:var(--dim)}
pre.rowmap{font-family:Consolas,monospace;font-size:11px;line-height:1.35;color:#cfd6df;background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px 10px;overflow-x:auto;margin:6px 0}
@media(max-width:1200px){.facegrid{grid-template-columns:64px repeat(5,1fr)}.conn3,.strips,.trio{grid-template-columns:1fr}.grid3,.grid2{grid-template-columns:1fr}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 贴图重画试验 5 · 多块无缝</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 贴图重画试验 5（多块无缝 · 奶油柜体去竖线 + 跨块周期拉丝）</h1>"
               "<div class='sub'>2026-12-26 · 2 件：v4_cabinet 奶油柜体 / v4_roof_graphite 石墨屋面 · "
               "用户反馈「我说了，奶油柜体不要那个把手，只要奶白色的那些纹理。然后其他的纹理你不能只想着单个方块好看，要多个方块放在一起也好看」· "
               "v5：去掉柜体所有竖线/门缝/细缝；去掉左起亮段与右端渐暗，改为 16 周期斜向高光 + 整行统一亮/暗；4 行带 h→l→k→m；"
               "多块拼接放最前面（4×4 平铺 / 3×3 mask 墙 / 4×4 mask 顶 / 2 高叠放）· 只读预览（未动 src / 未构建）</div></div></header>")
    out.append("<div class='wrap'>")

    # ── 一、多块拼接（最前面）────────────────────────────────────────────
    out.append("<h2>一、多块拼接（放最前面）：4×4 平铺 · 3×3 mask 墙 · 4×4 mask 顶 · 2 高叠放 —— 旧 / v4 / v5</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>用户反馈（v4 → v5）</b>：① 奶油柜体「不要那个把手，只要奶白色的那些纹理」——v4 的 col11 门缝竖线 / col12 高光（被当成把手）与 up 的 col9 细缝全部去掉；"
               "② 「不能只想着单个方块好看，要多个方块放在一起也好看」——v4 每块重复的左起亮段（L=7/9/6/8）与右端 4 列渐暗在墙里一格一格露馅，v5 改成跨块无缝的周期图案。</div>"
               "<div class='pr'><b>v5 跨块公式（拉丝带全部统一）</b>：高光行 y%4==2 上，4px 宽、每 4 行右移 4px、16 周期："
               "<code>((x − 2 − 4·((y−2)//4)) mod 16) &lt; 4 → h</code>（y=2→x 2..5，y=6→6..9，y=10→10..13，y=14→14,15,0,1）；"
               "亮行 y%4==3 = l；次亮行 y%4==0 = k（奶油 / 暗钢；石墨 l）；暗缝行 y%4==1 = m。整行统一亮/暗，<b>没有左起亮段、没有右端渐暗</b>。</div>"
               "<div class='pr'><b>4 行周期整体下移 2 行</b>：顺序仍是「高光 → 亮 → 亮 → 暗缝」，但 row15 = 亮行 l、row0 = 次亮行 k/l → 竖向叠放时 row15→row0 不落在明暗交界上（v5 边界差 8.9 / 5.0 / 0.0，对应块内 y 均差 11.4 / 8.4 / 14.7）。</div>"
               "<div class='pr'><b>v4 的问题（露块根源）</b>：v4 亮段每块从 col0 起、到中途断掉；右端 4 列又统一压暗；于是块边界 col15→col0 出现台阶："
               f"柜体 side 边界 x 差 {c_cab_v4['c']['bnd_x']:.1f}（块内均差 {c_cab_v4['c']['intra_x']:.1f}）、屋面 side {c_rs_v4['c']['bnd_x']:.1f}（块内 {c_rs_v4['c']['intra_x']:.1f}）；"
               f"v5 对应 0.00（块内 {c_cab_v5['c']['intra_x']:.2f} / {c_rs_v5['c']['intra_x']:.2f}）。</div>"
               "<div class='pr'><b>屋面 up</b>：保持 v4 的 4px 肋 + 2×2 错位高光段（<code>((y+2r)%4)&lt;2</code> → col0=H、col1=h；2r mod 4 周期 2 肋 = 8px，16 整除）："
               f"4×4 平铺无竖缝/横缝——边界 col15→col0 差 {c_ru_v5['c']['bnd_x']:.2f} 与块内肋边（x=3→4 / 7→8 / 11→12）均差 {c_ru_v5['c']['rib_edge']:.2f} 完全相等。</div>"
               "<div class='pr'><b>屋面 side</b>：同款斜向高光拉丝带 + 黄铜压条 row10=b + 暗缝带 row11=m + 钢线 row12=l / row13=m（cont_rows 10..13 到边）；"
               f"边界 x 差 {c_rs_v5['c']['bnd_x']:.2f}（v4 {c_rs_v4['c']['bnd_x']:.1f}），边界 y 差 {c_rs_v5['c']['bnd_y']:.2f}（v4 {c_rs_v4['c']['bnd_y']:.1f}）。</div>"
               "<div class='pr'><b>怎么看这些图</b>：每行三列 = 旧（CONN 连纹面）/ v4（trial4 _tex）/ v5（本脚本）。平铺用 m15（四面全连、无描边）；"
               "mask 图按格内 4 邻接取 mask（内格 m15、边格六向、角格两向）。重点看有没有「格一格的亮段/暗柱」「竖向台阶」「竖缝/横缝」。</div>"
               "<div class='pr'><b>平铺重复检测</b>：三版的 4×4 平铺都是「单块 m15 的纯周期重复」（与 <code>np.tile(单块, 4×4)</code> 逐像素一致率 100%）——"
               "不靠「每块不同元素」；露不露块只由边界差决定（见第二节表：v4 有台阶，v5 无）。</div>"
               "</div>")
    for item in shows:
        sh = item["sh"]
        piece = piece_by_id[sh["pid"]]
        out.append("<div class='showcard'><div class='hd'><h3>%s</h3><span class='id'>%s</span><span class='hint'>%s</span></div>"
                   "<div class='trio'>"
                   "<div class='c'><div class='lab'>旧（CONN 连纹面 / 按 mask）</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>v4（原版贴合 · 有按块重置）</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>v5（多块无缝）</div><img src='data:image/png;base64,%s'></div>"
                   "</div></div>"
                   % (sh["title"], piece["id"], sh["hint"], item["imgs"]["old"], item["imgs"]["v4"], item["imgs"]["v5"]))

    # ── 二、拼接度量表 ────────────────────────────────────────────────────
    out.append("<h2>二、拼接度量表：跨块连续度（m15 单块，块内相邻差 vs 块边界差）+ 平铺重复检测</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>跨块连续度</b>：块内 x 均差 = 水平相邻像素（col x→x+1，x=0..14）|Δ亮度| 均值；"
               "<b>边界 x 差</b> = col15→下一块 col0 的 |Δ亮度| 均值（16 行）；y 同理（row15→row0）。"
               "「台阶差」= 边界 − 块内（正 = 边界比块内更陡 → 露台阶）。判定：边界 ≤ 块内 + 0.5 = 无缝；否则 = 有台阶。</div>"
               "<div class='pr'><b>屋面 up（肋）</b>：块边界 col15→col0 正好是 肋暗带 d → 下一肋亮带 h/H 的肋间过渡；"
               "所以与「同相位块内肋边」（x=3→4、7→8、11→12 的 |Δ| 均值）比较——相等即跨块无缝（周期 8|16）。</div>"
               "<div class='pr'><b>平铺重复检测（4×4 平铺 vs 单块）</b>：旧 / v4 / v5 的 4×4 平铺都与 <code>np.tile(单块 m15, 4×4)</code> 逐像素一致率 "
               "<b>100%</b>（纯周期重复，没有「每块不同元素」）；所以判「多块放一起好不好看」只看边界连续度与图案是否自带按块重置——上表已给出答案。</div>"
               "</div>")
    out.append("<div class='scroll'><table><thead><tr><th>件 · 面</th><th>版本</th>"
               "<th>块内 x 均差</th><th>边界 x 差<br>(col15→0)</th><th>x 台阶差</th><th>x 判定</th>"
               "<th>块内 y 均差</th><th>边界 y 差<br>(row15→0)</th><th>y 台阶差</th><th>y 判定</th><th>说明</th></tr></thead><tbody>")
    for r in cont_rows:
        c = r["c"]
        is_rib = r["is_rib"]
        if is_rib:
            xok = abs(c["bnd_x"] - c["rib_edge"]) < 0.01
            yok = c["bnd_y"] <= c["intra_y_max"] + 1e-6
            xjudge = "无缝" if xok else "有台阶"
            yjudge = "无缝" if yok else "有台阶"
            xstep = "肋边 %.2f" % c["rib_edge"]
            ystep = "max %.1f" % c["intra_y_max"]
            note = "边界 x 差 == 块内同相位肋边（肋暗带→下一肋亮带）"
        else:
            xok = r["ok"] if r["ver"] != "old" else True
            yok = r["ok"] if r["ver"] != "old" else True
            xjudge = "无缝" if xok else "有台阶"
            yjudge = "无缝" if yok else "有台阶"
            xstep = "%+.2f" % (c["bnd_x"] - c["intra_x"])
            ystep = "%+.2f" % (c["bnd_y"] - c["intra_y"])
            note = r["extra"]
        ver_label = {"old": "旧", "v4": "v4", "v5": "v5"}[r["ver"]]
        out.append("<tr><td>%s · %s</td><td class='num'>%s</td>"
                   "<td class='num'>%.2f</td><td class='num'>%.2f</td><td class='num'>%s</td><td class='%s'>%s</td>"
                   "<td class='num'>%.2f</td><td class='num'>%.2f</td><td class='num'>%s</td><td class='%s'>%s</td><td>%s</td></tr>"
                   % (piece_by_id[r["id"]]["short"], r["key"], ver_label,
                      c["intra_x"], c["bnd_x"], xstep, "okc" if xjudge == "无缝" else "badc", xjudge,
                      c["intra_y"], c["bnd_y"], ystep, "okc" if yjudge == "无缝" else "badc", yjudge, note))
    out.append("</tbody></table></div>")
    out.append("<div class='dimtxt' style='margin-top:6px'>注：旧 = CONN 连纹面（m15）：柜体 side/up/down 与屋面 side 为平涂/水平条纹（x 方向无变化 → 0/0；屋面 side y 方向是水平条纹）；"
               "旧 roof up = 均匀 4px 肋（边界差 = 同相位肋边 = 33.93）。v4 = trial4 的 m15（左边亮段 + 右端渐暗 → 边界台阶）；"
               "v5 = 本脚本 m15（斜向高光 + 整行统一 → 边界 x 差 0.00、y 差 ≤ 块内均差）。</div>")

    # ── 三、单块六面 ──────────────────────────────────────────────────────
    out.append("<h2>三、单块六面：旧(src) / v4 原版贴合 / v5 多块无缝 / v5 暗光 / v5 设计面 m15（8×）+ mask 变体</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>旧</b> = 当前 src 的 <code>v4_&lt;...&gt;_&lt;face&gt;.png</code>（旧版暖黄奶油）；"
               "<b>v4</b> = trial4 <code>_tex/new_&lt;short&gt;_&lt;side|up|down&gt;_m00.png</code>；"
               "<b>v5</b> = 本脚本 <code>face(mask=0)</code>（孤立基础面）。</div>"
               "<div class='pr'><b>暗光模拟（v5）</b>：亮度 ×0.4 + 冷色偏移（+2,+4,+8）。<b>m15 设计面</b>：四面全连（无 mask 描边）的字面量外观，最接近实际连纹后的观感。</div>"
               "<div class='pr'><b>面约定</b>：north / south / east / west 共用 side 函数；up / down 各自独立（六面表里四面侧面图像相同）。"
               "v5 的 side 与 up 同为 CABINET_ART（只有水平拉丝；无门缝 / 细缝）。</div>"
               "<div class='pr'><b>无竖线检查</b>：柜体三面字符画只含 h/l/k/m（无 e/d/b），每列最长同色竖段 ≤ 2 px，每列至少 3 种字符；"
               "m00 的 1px 外框/描边（e、h、l、d）全部来自 mask 契约，不在字符画里。</div>"
               "</div>")
    out.append("<h3>色板：v5 奶油 6 色（旧暖黄 m/l/h 原值 + 新 k 次亮中间档）+ 旧版 / v4 奶油对照；暗钢 6 色；石墨 7 色</h3>")
    out.append("<div class='grid2'>")
    out.append(swatches(PAL_CREAM, "PAL_CREAM（v5_cabinet · 旧暖黄奶油 · 无黄铜）", "　← m/l/h 旧值；k=新增次亮档；e/d 仅描边"))
    out.append(swatches(V4_CREAM, "v4 PAL_CREAM（对照 · 5 色，无 k；带门缝 col11/col12）", ""))
    out.append(swatches(OLD_CREAM, "旧版 PV2.CREAM（对照 · 仅展示；h 贴图实压 #eee7c9）", ""))
    out.append(swatches(PAL_DARK, "PAL_DARK（v5 暗钢：两件 down；h/l/k/m 拉丝 + e/d 描边）", ""))
    out.append(swatches(PAL_GRAPHITE, "PAL_GRAPHITE（v5_roof_graphite 主色板）", ""))
    out.append("<div></div>")
    out.append("</div>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>带间落差（m15 实测，亮行 vs 暗缝行）</b>：<br>"
               + "<br>".join("%s %s：v4 %.1f%% → <b>v5 %.1f%%</b>" % (piece_by_id[b["id"]]["short"], b["key"], b["v4"]["gap"], b["v5"]["gap"]) for b in band_rows)
               + "</div>"
               "<div class='pr'><b>色板级落差</b>：奶油 亮行→暗缝 v4 l→m 9.1% → v5 (l+k)/2→m <b>7.2%</b>（l 220 → k 211 → m 200 两级 ~4.5% 过渡）；"
               "暗钢 10.2% → <b>8.7%</b>；石墨 side 14.0% 不变（同 v4 色板；v4 m15 的 10.1% 是右端渐暗 m 拉低亮行均值所致，v5 整行统一后 m15 = 14.0%，仍低于外框级 16.1%）；"
               "高光 h vs l 奶油 +4.6% / 暗钢 +11.2% / 石墨 +12.7%；原版 iron_block 内部行均值 4.7%、外框列 193 vs 亮行 230 = 16.1%。</div>"
               "</div>")
    face_title = {"north": "north（正面）", "south": "south（背面）", "east": "east（侧面）", "west": "west（侧面）",
                  "up": "up（顶面）", "down": "down（底面）"}
    for piece in PIECES:
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s · 主色板 %s</span></div>" % (piece["zh"], piece["id"], piece["short"], piece["main"]))
        out.append("<div class='body'><div class='note'>%s</div>%s" % (piece["summary"], swatches(PALETTES[piece["main"]], piece["main"])))
        out.append("<div class='dimtxt' style='margin-top:4px'>side：%s<br>up：%s<br>down：%s</div></div>"
                   % (piece["side"]["desc"], piece["up"]["desc"], piece["down"]["desc"]))
        out.append("<div class='body' style='padding-top:0'>"
                   "<div class='facegrid'><div></div>"
                   "<div class='cl'>旧（src · 8×）</div>"
                   "<div class='cl'>v4 · 原版贴合</div>"
                   "<div class='cl'>v5 · 多块无缝</div>"
                   "<div class='cl'>v5 · 暗光模拟</div>"
                   "<div class='cl'>v5 · 设计面 m15</div></div>")
        for face in FACES:
            b = comp_b64[(piece["id"], face)]
            out.append("<div class='facegrid'><div class='fh'>%s</div>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'></div>"
                       % (face_title[face], b["old"], b["v4"], b["v5"], b["v5_sim"], b["m15"]))
        out.append("</div>")
        out.append("<details><summary>v5 连纹 mask 变体一览（%s：side / up / down × m00–m15；孤立像素 0、1px 0）</summary>" % piece["short"])
        for key in ("side", "up", "down"):
            out.append("<div class='dimtxt' style='margin-top:6px'><b>%s</b>　bit1=上 / bit2=下 / bit4=左 / bit8=右（1=连接）；m00 = 孤立基础面；m15 = 四面全连；"
                       "角规则：未连接边的高光/暗线延伸到相邻已连接边的 1px 角</div>" % key)
            out.append("<div class='maskgrid'>")
            for mask in range(16):
                im = upscale(new_mask_imgs[(piece["id"], key, mask)], 4)
                out.append("<div class='m'><img src='data:image/png;base64,%s'><div class='lab'>m%02d</div></div>"
                           % (img_b64(im), mask))
            out.append("</div>")
        out.append("</details></div>")

    # 参照栏
    out.append("<h3>原版参照栏（vanilla stone / grass_block_top / iron_block + Create casing）</h3>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>原版来源</b>：<code>build/moddev/artifacts/neoforge-21.1.250-client-extra-aka-minecraft-resources.jar</code> → "
               "<code>stone.png</code> / <code>grass_block_top.png</code> / <code>iron_block.png</code>（16×16，8×）。</div>"
               "<div class='pr'><b>Create 来源</b>：根目录 <code>[机械动力] create-1.21.1-6.0.10.jar</code> → "
               "<code>andesite_casing / brass_casing / copper_casing / industrial_iron_block</code> + <code>*_casing_connected</code> 128×128 图集（仅展示）。</div>"
               "<div class='pr'><b>怎么读参照</b>：原版 iron_block 是「1px 外框 + 行周期 高光/亮/暗缝 + 左起高光段」；v5 保留柔和落差（带间 7–14%，原版内部 4.7% / 外框 16.1%），"
               "但把「按块重置」的亮段/暗边换成跨块周期斜向高光，并把竖直门缝全部去掉。</div>"
               "</div>")
    out.append("<div class='refs'>")
    vlabels = {"stone": "vanilla · stone", "grass_block_top": "vanilla · grass_block_top", "iron_block": "vanilla · iron_block"}
    for k in ("stone", "grass_block_top", "iron_block"):
        s = vanilla_m[k]
        out.append("<div class='r'><div class='lab'>%s</div><img src='data:image/png;base64,%s'>"
                   "<div class='st'>色 %d · lumStd %.1f · 范围 %.0f<br>1px %.0f%% · 邻差 %.1f<br>ac x4 %+.2f / y4 %+.2f</div></div>"
                   % (vlabels[k], ref_b64["vanilla/" + k], s["colors"], s["std"], s["range"],
                      s["one_px"], s["adj"], s["ac_x4"], s["ac_y4"]))
    clabels = {"andesite_casing": "Create · andesite_casing", "brass_casing": "Create · brass_casing",
               "copper_casing": "Create · copper_casing", "industrial_iron_block": "Create · industrial_iron_block"}
    for k in ("andesite_casing", "brass_casing", "copper_casing", "industrial_iron_block"):
        s = create_m[k]
        out.append("<div class='r'><div class='lab'>%s</div><img src='data:image/png;base64,%s'>"
                   "<div class='st'>色 %d · lumStd %.1f · 范围 %.0f<br>1px %.0f%% · 邻差 %.1f<br>ac x4 %+.2f / y4 %+.2f</div></div>"
                   % (clabels[k], ref_b64["create/" + k], s["colors"], s["std"], s["range"],
                      s["one_px"], s["adj"], s["ac_x4"], s["ac_y4"]))
    for k, im in create_conn.items():
        out.append("<div class='r'><div class='lab'>Create · %s（128×128 图集）</div><img src='data:image/png;base64,%s'></div>"
                   % (k, conn_b64[k]))
    out.append("</div>")

    # ── 四、指标表 ────────────────────────────────────────────────────────
    out.append("<h2>四、指标统计表（旧 / v4 / v5 / Create 均值）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>指标</b>：色数（精确 RGB）；lumStd / 范围（Rec.709 亮度）；1px 占比 = 精确色 4 连通分量 size=1 的像素占比 %%；"
               "邻差 = 水平 + 垂直相邻像素 |Δ亮度| 均值；<b>自相关 x4 / y4</b> = 亮度在水平 / 垂直方向平移 4px 的 Pearson 相关系数；"
               "<b>同色重复 x4 / y4</b> = 同方向平移 4px 后 RGB 完全相同的像素占比 %%。</div>"
               "<div class='pr'><b>Create 3 张均值</b>（andesite / brass / copper）：色数 %.1f · lumStd %.1f · 范围 %.0f · 1px %.0f%% · 邻差 %.1f · ac x4 %+.2f / y4 %+.2f。"
               "vanilla stone：色 4 · lumStd %.1f · 范围 %.0f · 1px %.0f%% · 邻差 %.1f · ac x4 %+.2f / y4 %+.2f。vanilla iron_block：色 %d · lumStd %.1f · 范围 %.0f · 邻差 %.1f。</div>"
               "<div class='pr'><b>v5 新面（12 个 m00）</b>：色数全为 6 色；lumStd %.1f–%.1f（v4 为 %.1f–%.1f；目标 25–40）；"
               "范围 %.0f–%.0f（v4 为 %.0f–%.0f；目标约 90–140）；1px 占比 0%%；孤立像素 0 px；邻差 %.1f–%.1f（≤25）。</div>"
               "<div class='pr'><b>v5 设计面 m15</b>：色数 4–5；lumStd %.1f–%.1f；ac y4 %+.2f–%+.2f；同色重复 y4 %.0f–%.0f%%。"
               "（m15 无描边、只有 h/l/k/m 四色，最接近房间观感。）</div>"
               "</div>" % (
                   create_avg["colors"], create_avg["std"], create_avg["range"], create_avg["one_px"], create_avg["adj"],
                   create_avg["ac_x4"], create_avg["ac_y4"],
                   vanilla_m["stone"]["std"], vanilla_m["stone"]["range"], vanilla_m["stone"]["one_px"], vanilla_m["stone"]["adj"],
                   vanilla_m["stone"]["ac_x4"], vanilla_m["stone"]["ac_y4"],
                   vanilla_m["iron_block"]["colors"], vanilla_m["iron_block"]["std"], vanilla_m["iron_block"]["range"], vanilla_m["iron_block"]["adj"],
                   vr[0], vr[1], v4r[0], v4r[1], vrr[0], vrr[1], v4rr[0], v4rr[1],
                   min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   m15_std[0], m15_std[1], m15_acy[0], m15_acy[1], m15_rep[0], m15_rep[1]))
    out.append("<h3>逐件逐面（列：旧 / v4 原版贴合 / v5 多块无缝 / Create 均值）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th rowspan='2'>件</th><th rowspan='2'>面</th>")
    groups = [("色数", "colors", "%.0f"), ("lumStd", "std", "%.1f"), ("亮度范围", "range", "%.0f"),
              ("1px 占比 %", "one_px", "%.0f"), ("相邻明度差", "adj", "%.1f"),
              ("自相关 x4", "ac_x4", "%+.2f"), ("自相关 y4", "ac_y4", "%+.2f"),
              ("同色重复 x4 %", "rep_x4", "%.0f"), ("同色重复 y4 %", "rep_y4", "%.0f")]
    for grp, _fld, _fmt in groups:
        out.append("<th colspan='4' class='thgrp'>%s</th>" % grp)
    out.append("</tr><tr>")
    for _ in groups:
        out.append("<th class='subth'>旧</th><th class='subth'>v4</th><th class='subth'>v5</th><th class='subth'>Create</th>")
    out.append("</tr></thead><tbody>")
    for piece in PIECES:
        for face in FACES:
            mo = metrics[(piece["id"], face)]["old"]
            m4 = metrics[(piece["id"], face)]["v4"]
            m5 = metrics[(piece["id"], face)]["v5"]
            cells = []
            for grp, fld, fmt in groups:
                cv = create_avg[fld]
                cells.append("<td class='p'>%s</td><td class='p'>%s</td><td class='p'><b>%s</b></td>"
                             "<td class='p'>%s</td>" % (fmt % mo[fld], fmt % m4[fld], fmt % m5[fld], fmt % cv))
            out.append("<tr><td>%s</td><td class='num'>%s</td>%s</tr>" % (piece["short"], face, "".join(cells)))
    out.append("</tbody></table></div>")

    out.append("<h3>参照明细（Create 4 张 + Create 3 张均值 + vanilla 3 张）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th>参照</th><th>色数</th><th>L均值</th><th>lumStd</th><th>亮度范围</th>"
               "<th>1px %</th><th>相邻明度差</th><th>自相关 x4</th><th>自相关 y4</th><th>同色重复 x4 %</th><th>同色重复 y4 %</th>"
               "<th>对称 LR / TB %</th></tr></thead><tbody>")
    def ref_row(lab, s):
        return ("<tr><td>%s</td><td class='num'>%d</td><td class='num'>%.0f</td><td class='num'>%.1f</td>"
                "<td class='num'>%.0f–%.0f</td><td class='num'>%.0f</td><td class='num'>%.1f</td>"
                "<td class='num'>%+.2f</td><td class='num'>%+.2f</td><td class='num'>%.0f</td><td class='num'>%.0f</td>"
                "<td class='num'>%.0f / %.0f</td></tr>"
                % (lab, s["colors"], s["mean"], s["std"], s["min"], s["max"], s["one_px"], s["adj"],
                   s["ac_x4"], s["ac_y4"], s["rep_x4"], s["rep_y4"], s["lr"] * 100, s["tb"] * 100))
    for k in ("andesite_casing", "brass_casing", "copper_casing", "industrial_iron_block"):
        out.append(ref_row("Create · " + k, create_m[k]))
    av = dict(create_avg)
    out.append("<tr><td><b>Create 3 张均值</b>（andesite / brass / copper）</td>"
               "<td class='num'><b>%.1f</b></td><td class='num'><b>%.0f</b></td><td class='num'><b>%.1f</b></td>"
               "<td class='num'><b>%.0f</b></td><td class='num'><b>%.0f</b></td><td class='num'><b>%.1f</b></td>"
               "<td class='num'><b>%+.2f</b></td><td class='num'><b>%+.2f</b></td><td class='num'><b>%.0f</b></td>"
               "<td class='num'><b>%.0f</b></td><td class='num'><b>%.0f / %.0f</b></td></tr>"
               % (av["colors"], av["mean"], av["std"], av["range"], av["one_px"], av["adj"],
                  av["ac_x4"], av["ac_y4"], av["rep_x4"], av["rep_y4"], av["lr"] * 100, av["tb"] * 100))
    for k in ("stone", "grass_block_top", "iron_block"):
        out.append(ref_row("vanilla · " + k, vanilla_m[k]))
    out.append("</tbody></table></div>")
    out.append("<div class='dimtxt' style='margin-top:6px'>注：m00 含 mask 契约描边（1px e + 1px 高光/暗线）与角规则；m15 为无描边设计面。"
               "v5 去掉按块重置的亮段/暗边后，x 方向自相关略降（色差分布更均匀，属预期）；y 方向 4 行周期仍强（ac y4 见上表）。</div>")

    # ── 五、连纹演示 ──────────────────────────────────────────────────────
    out.append("<h2>五、连纹演示：旧连纹 / v4 连纹 / v5 连纹（柜体 2×2×2 · 屋面 4×1×4）+ 条文</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>场景</b>：柜体 2×2×2（8 格）、屋面 4×1×4（16 格）；每格每面按 6 邻同件置 mask（<code>M.FACE_DIRS</code>），邻格挡住的面剔除；同一镜头 <code>az 45° / el 26°</code>。</div>"
               "<div class='pr'><b>旧连纹</b> = 复用 <code>gen_v4_machines_preview.CONN</code>；<b>v4 连纹</b> = trial4 <code>_tex</code> 的 96 张 mask 贴图；<b>v5 连纹</b> = 本脚本 <code>face(mask)</code>。</div>"
               "<div class='pr'><b>条文</b>：左 tile mask 8（右连）、右 tile mask 4（左连）——柜体看 side：v5 共边 16 行全部同色（左 col15 == 右 col0，零台阶），"
               "无门缝/竖线；屋面看 side（黄铜 row10 / 暗缝带 row11 / 钢线 row12·13 连续 + 共边同色）与 up（col15=d → 下一块 col0=h/H 无缝）。</div>"
               "</div>")
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        cr = conn_result[pid_block]
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s</span></div>" % (piece["zh"], piece["id"], label))
        out.append("<div class='conn3'>"
                   "<div class='c'><div class='lab'>旧连纹（CONN 函数）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>v4 连纹（原版贴合）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>v5 连纹（多块无缝）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "</div>" % (label, cr["old"], label, cr["v4"], label, cr["v5"]))
        for skey, slab in (("side", "side 条文（左 mask 8 / 右 mask 4）"), ("up", "up 顶面条文（左 mask 8 / 右 mask 4 · 肋条无缝）")):
            if skey not in cr["strips"]:
                continue
            st = cr["strips"][skey]
            out.append("<div class='strips'>"
                       "<div class='c'><div class='lab'>旧 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "<div class='c'><div class='lab'>v4 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "<div class='c'><div class='lab'>v5 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "</div>" % (slab, st["old"], slab, st["v4"], slab, st["v5"]))
        out.append("<div class='body'><div class='dimtxt'>自动校验：旧连纹 vs v5 连纹渲染差异 <b>%d</b> 像素；v4 连纹 vs v5 连纹差异 <b>%d</b> 像素（均 &gt;500 通过）；"
                   "条文共边无描边（非整列 <code>e</code>）；柜体 side / 屋面 side 条文共边 16 行同色（左 col15 == 右 col0）；"
                   "屋面檐口黄铜压条 row10=b / 暗缝带 row11=m / 钢线 row12=l · row13=m 按 x0..x1 连续；屋面 up 肋条 col15=d → 下一块 col0=h/H 无缝（断言通过）。</div></div></div>"
                   % (cr["diff_old"], cr["diff_v4"]))

    # ── 六、校验断言 ──────────────────────────────────────────────────────
    out.append("<h2>六、校验断言</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>贴图</b>：96 张新 mask 贴图（2 件 × 3 面 × 16 mask）全部 16×16；全通道 ≤238（实际最大通道 %d）；"
               "所有 mask 色数 4–6；16 mask 输出互不相同；<b>全部 96 mask 孤立像素 0 px、1px 分量 0%%</b>（角规则生效）。</div>"
               "<div class='pr'><b>v5 新面（12 个 m00）断言</b>：色数全为 6（奶油色板无黄铜 b，全色 R&gt;G&gt;B 暖黄）；"
               "lumStd %.1f–%.1f（目标 25–40）；亮度范围 %.0f–%.0f（目标约 90–140）；1px 占比 0%%；邻差 %.1f–%.1f（≤25）；孤立像素 0 px；全通道 ≤238。</div>"
               "<div class='pr'><b>无竖线事件（柜体）</b>：柜体三面字符画只含 h/l/k/m（无 e/d/b，无门缝/细缝）；每列最长同色竖段 ≤ 2 px（≤3 阈值）；每列 ≥3 种字符；"
               "side 与 up 同一张 CABINET_ART（纯水平拉丝 + 斜向高光）；逐像素断言图案 == <code>brushed_v5(bright2='k')</code>。</div>"
               "<div class='pr'><b>跨块连续断言</b>：v5 全部拉丝带面 x 边界差 ≤ 0.05（实测全 0.00）且 y 边界差 ≤ 块内 y 均差 + 0.5；"
               "屋面 up 边界 x 差 == 块内同相位肋边均差（%.2f）、边界 y 差 ≤ 块内 y 最大差；平铺重复检测 4×4 == np.tile(单块) 100%%；"
               "对照：v4 柜体 side 边界 x 差 %.2f &gt; 块内 %.2f + 3、屋面 side 边界 x 差 %.2f &gt; 块内 %.2f + 5（指标有区分力）。</div>"
               "<div class='pr'><b>mask 契约 / 连纹 / 幂等</b>：12 面函数 × 16 mask 逐边断言通过（未连接边 e 描边 + h/l/d 高光暗线；连接边字面量原样；cont rows 按 x0/x1 到边；角规则只动 1px 角）；"
               "柜体 2×2×2 / 屋面 4×1×4 出图 旧 / v4 / v5 三版，旧 vs v5 差异 %d / %d 像素，v4 vs v5 差异 %d / %d 像素；条文共边 16 行同色；"
               "只写本预览目录；连续两次运行全目录 SHA-256 一致；不改 src / 不动 trial1–4 目录与生成器 / 不构建 / 不部署 / 不 commit。</div>"
               "</div>" % (
                   max_ch_all,
                   vr[0], vr[1], vrr[0], vrr[1],
                   min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   c_ru_v5["c"]["rib_edge"], c_cab_v4["c"]["bnd_x"], c_cab_v4["c"]["intra_x"],
                   c_rs_v4["c"]["bnd_x"], c_rs_v4["c"]["intra_x"],
                   conn_result["v4_cabinet"]["diff_old"], conn_result["v4_roof_graphite"]["diff_old"],
                   conn_result["v4_cabinet"]["diff_v4"], conn_result["v4_roof_graphite"]["diff_v4"]))
    out.append("</div></body></html>")

    html = "\n".join(out)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    # 8) manifest
    man = hashlib.sha256()
    for r, _ds, fs in sorted(os.walk(OUT)):
        for fn in sorted(fs):
            if fn == "index.html":
                continue
            p = os.path.join(r, fn)
            rel = os.path.relpath(p, OUT).replace("\\", "/")
            with open(p, "rb") as fh:
                man.update(rel.encode("utf-8") + b"\0" + fh.read())
    print("wrote html", len(html), "chars")
    print("mask textures:", len(mask_files), "| views:", len(os.listdir(VIEWDIR)),
          "| create:", len(create_imgs) + len(create_conn), "| vanilla:", len(vanilla_imgs))
    print("manifest sha256 (files excl index.html):", man.hexdigest())
    print("done:", OUT)


if __name__ == "__main__":
    main()
