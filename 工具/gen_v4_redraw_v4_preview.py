#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_redraw_v4_preview.py —— 第四代「贴图重画试验 4 · 原版贴合」（2 件：v4_cabinet / v4_roof_graphite）。

用户口径（2026-12-26 第四版）：
  「奶油柜体只要旧版的黄色，不要那个把手了，这个方向还可以，可以再贴合原版纹理形式再优化一下」
  · 奶油柜体回归旧版暖黄奶油（gen_v4_parts_v2.PV2.CREAM 色系：e #5c5240 · d #93896f · m #d3c8aa ·
    l #e7dcbd · h #f0e7c9→贴图实压 #eee7c9），保持无黄铜 / 无把手 / 无任何 b。
    v3 的「有序拉丝带」方向保留，但按原版 iron_block / stone 把对比度调柔和：
      - 带间落差只 1 个中间色阶：高光段 h → 亮行 l → 暗缝行 m（#d3c8aa），不再掉到最暗的 d/e；
        右端渐暗 1 档 l→m；高光段内只亮 1 档（h vs l）。
      - 外框 e 选成「只比次暗再暗一档」的深黄棕：用旧 d #93896f 当 e；新增中间色 d #9f947b
        作底/右阴影线；旧 e #5c5240 太黑、取消（否则 m00 lumStd 顶到 49+）。
      - 色数 4–6、lumStd 25–40、亮度范围约 90–140。
  · 屋面石墨同样柔和一档：
      up：4px 肋固定列序 col0 h · col1 l · col2 m · col3 d，沿 z 的 2×2 错位高光段（col0→H，col1→h），
          col15=d → 下一块 col0=h/H 无缝（x 周期 8|16、y 周期 4|16）。
      side：石墨横向 4 行拉丝（高光 h / 亮行 l / 暗缝行 m / 右端 m）+ 黄铜压条 row10=b + 钢线 row12=l /
            row13=m（稍柔中间档，避免 2×2 大块）；rows 10/11/12/13 为 cont_rows（暗缝带跟黄铜条一起到边）。
      down：暗钢横向 4 行拉丝（亮行 l → 暗缝 m，暗缝行右端 1 档 k 暗端过渡），不再用近黑 e。
  · mask 契约照旧：face(mask) mask 0..15；bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15；
      未连接边 = 1px 深描边 e（0..15 满画）+ 1px 高光/暗线（上 h / 下 d / 左 l / 右 d）；连接边无描边无高光；
      cont_rows 按 x0..x1 到边；左高光线画到 row13（不压 (1,14)），去掉 m00 左下角孤立像素；
      mask==0 = 孤立基础面；16 个 mask 互不相同。

只写新预览目录（不改 src / 不动 trial1·trial2·trial3 目录与生成器 / 不构建 / 不部署 / 不 commit / 不写记忆）：
  预览/第四代-贴图重画试验4-原版贴合-20261226/
    index.html
    _tex/new_<short>_<side|up|down>_mNN.png        （2 件 × 3 面 × 16 mask = 96 张，16×16）
    _views/conn_<short>_{old,v3,v4}.png             （旧连纹 / v3 连纹 / v4 连纹）
    _views/strip_<short>_<side|up>_{old,v3,v4}.png  （2×1 共边条文，三版）
    _create/*.png                                   （Create 参照：4 张 16×16 + 3 张 connected 图集）
    _vanilla/*.png                                  （原版 stone / grass_block_top / iron_block）
  对比用 v2 图只读自 预览/第四代-贴图重画试验2-低噪-20261226/_tex/；
  v3 图只读自 预览/第四代-贴图重画试验3-规律-20261226/_tex/；旧图只读自 src。

跑法：python 工具/gen_v4_redraw_v4_preview.py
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

import gen_v4_redraw_structured_preview as V3   # noqa: E402  （只读色板 / 常量，import 不触发 main）
import gen_v4_machines_preview as M             # noqa: E402
import machine_render as R                      # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-贴图重画试验4-原版贴合-20261226")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")
CREATEDIR = os.path.join(OUT, "_create")
VANILLADIR = os.path.join(OUT, "_vanilla")
PREV2 = os.path.join(ROOT, "预览", "第四代-贴图重画试验2-低噪-20261226")
PREV2_TEX = os.path.join(PREV2, "_tex")
PREV3 = os.path.join(ROOT, "预览", "第四代-贴图重画试验3-规律-20261226")
PREV3_TEX = os.path.join(PREV3, "_tex")
SRC_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
VANILLA_JAR = os.path.join(ROOT, "build", "moddev", "artifacts",
                           "neoforge-21.1.250-client-extra-aka-minecraft-resources.jar")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
BG = (24, 26, 30)

# ═══════════════════════════════════════════════════════════════════════════
# 色板（v4：旧版暖黄奶油 + 柔和 iron_block 梯度；亮部 ≤238）
# ═══════════════════════════════════════════════════════════════════════════
PAL_CREAM = {
    "e": "#93896f",   # 外框 / 门缝：旧 d 升为 e（深黄棕，只比 d 暗一档）
    "d": "#9f947b",   # 底 / 右阴影线：新增中间色阶（介于旧 d 与 m 之间，暖黄）
    "m": "#d3c8aa",   # 旧 m：暗缝行 / 右端渐暗（细暗行）
    "l": "#e7dcbd",   # 旧 l：亮行（主色）/ 左高光线 / 门缝高光线
    "h": "#eee7c9",   # 旧 h（#f0e7c9 压到 ≤238）：高光段 / 上高光线
}
PAL_GRAPHITE = {
    "e": "#333b46",   # 深描边：冷石墨（比 d 暗一档）
    "d": "#545f6c",   # 肋暗带 / 底右阴影线
    "m": "#687382",   # 肋面暗列 / 暗缝行 / 右端渐暗
    "l": "#798695",   # 肋面 / 亮行
    "h": "#8997a6",   # 肋亮带 / 高光段
    "H": "#98a5b3",   # 高光段核心（仅 roof up）
    "b": "#b9833a",   # 黄铜压条（仅屋面檐口 row10；柜体没有）
}
PAL_DARK = {
    "e": "#2b3138",   # 暗钢外框：比 d 暗一档，不再近黑
    "d": "#404751",   # 底 / 右阴影线
    "k": "#58626d",   # 暗端过渡：暗缝行右端 1 档
    "m": "#68727d",   # 暗缝行 / 右端渐暗
    "l": "#747f8a",   # 亮行（主色）
    "h": "#828d99",   # 高光段
}
OLD_CREAM = {"e": "#5c5240", "d": "#93896f", "m": "#d3c8aa", "l": "#e7dcbd", "h": "#f0e7c9"}  # PV2.CREAM（对照展示；旧贴图 h 实压 #eee7c9）
ROLE_NAMES = {"e": "外框/门缝", "d": "底右阴影", "k": "暗端过渡", "m": "暗缝行/右端", "l": "亮行(主色)",
              "h": "高光段", "H": "高光核心", "b": "黄铜压条"}
PALETTES = {"PAL_CREAM": PAL_CREAM, "PAL_GRAPHITE": PAL_GRAPHITE, "PAL_DARK": PAL_DARK}
SWATCH_ORDER = ("e", "d", "k", "m", "l", "h", "H", "b")


# ═══════════════════════════════════════════════════════════════════════════
# v4 纹元构造（无随机；固定周期表生成 16×16 字符画）
# ═══════════════════════════════════════════════════════════════════════════

def brushed_bands(Ls, bound, seam_row="m", seam=None, fade="m", seam_fade=None):
    """iron_block 式横向 4 行柔和拉丝带：
       y%4==0 高光行：x < Ls[y//4] → h（错位高光段，只亮 1 档），其余 x<bound → l，右端 x>=bound → m
       y%4 in (1,2) 亮行：x<bound → l，右端 m
       y%4==3 暗缝行：x<bound → m（只比 l 暗 1 档）；x>=bound 且给了 seam_fade → seam_fade（暗端过渡）
       seam = [(x, char), ...] 叠加门缝 / 细缝（连续竖线）。"""
    g = [["l"] * 16 for _ in range(16)]
    for y in range(16):
        t = y % 4
        if t == 0:
            L = Ls[y // 4]
            for x in range(16):
                g[y][x] = "h" if x < L else ("l" if x < bound else fade)
        elif t in (1, 2):
            for x in range(16):
                g[y][x] = "l" if x < bound else fade
        else:
            for x in range(16):
                g[y][x] = seam_row if (x < bound or seam_fade is None) else seam_fade
    for (sx, sch) in (seam or []):
        for y in range(16):
            g[y][sx] = sch
    return ["".join(r) for r in g]


# ── 柜体 side：旧暖黄奶油 + 横向 4 行柔和拉丝带 + 门缝 col11=e / 高光 col12=l（贯通 0..15）──
CABINET_SIDE = brushed_bands((7, 9, 6, 8), 12, seam=[(11, "e"), (12, "l")])
# ── 柜体 up：同款拉丝带 + col9=e 细缝（贯通 0..15）──────────────────────────
CABINET_UP = brushed_bands((8, 6, 9, 7), 12, seam=[(9, "e")])
# ── 暗钢底（两件共用）：柔和拉丝带（右端 11 列起渐暗；暗缝行右端 1 档 k 暗端过渡）────────
DARK_DOWN = brushed_bands((5, 7, 6, 4), 11, seam_fade="k")


def make_roof_up():
    """屋面顶：压型肋 4px 周期（固定列序）+ 沿 z 的 2×2 错位高光段。
       列序：col0 = h（高光段时 H）· col1 = l（高光段时 h）· col2 = m · col3 = d。
       高光段：((y + 2*r) % 4) < 2 → col0/col1 各升 1 档（第 r 条肋错开 2r 行，相邻肋错开 2 行）。
       周期：x 8px（两肋）| 16，y 4 | 16 → 四边跨块无缝（col15=d → 下一块 col0=h/H）。"""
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


ROOF_UP = make_roof_up()
# ── 屋面檐口 side：石墨柔和拉丝带 + 黄铜压条 row10=b + 钢线 row12=l / row13=m（稍柔中间档）──
ROOF_SIDE = [list(r) for r in brushed_bands((6, 8, 5, 7), 11)]
for x in range(16):
    ROOF_SIDE[10][x] = "b"      # 连续黄铜压条（旧行位）
    ROOF_SIDE[12][x] = "l"      # 钢线亮线（旧行位）
    ROOF_SIDE[13][x] = "m"      # 钢线暗线 → 稍柔中间档 m
ROOF_SIDE = ["".join(r) for r in ROOF_SIDE]


# 每件：blockid / short / 中文 / 主色板 / 三面定义
#   face spec = {"art", "pal", "cont_rows", "desc"}
PIECES = [
    {
        "id": "v4_cabinet", "short": "cabinet", "zh": "奶油柜体", "pid": "cabinet", "fin": None,
        "main": "PAL_CREAM", "aux": "PAL_DARK",
        "side": {"art": CABINET_SIDE, "pal": "PAL_CREAM", "cont_rows": (),
                 "desc": "旧版暖黄奶油（m/l/h 原值）+ 柔和横向 4 行拉丝带：高光行 h 错位段 L=7/9/6/8 → 亮行 l ×2 → 暗缝行 m"
                         "（只低 1 档，-9.1%）；右 4 列渐暗 l→m；偏侧门缝 col11=e / col12=l（连续贯通 0..15）；无黄铜、无把手。"},
        "up": {"art": CABINET_UP, "pal": "PAL_CREAM", "cont_rows": (),
               "desc": "旧版暖黄奶油 + 柔和横向 4 行拉丝带（错位段 L=8/6/9/7）+ col9=e 连续细缝；无黄铜。"},
        "down": {"art": DARK_DOWN, "pal": "PAL_DARK", "cont_rows": (),
                 "desc": "暗钢柔和横向 4 行拉丝带（高光段 L=5/7/6/4 + 亮行 l + 暗缝行 m → 右端 1 档 k；右端渐暗 m）；"
                         "外框 e 比 d 暗一档，不再近黑；无螺栓点。"},
        "summary": "奶油搪瓷柜体（v4 原版贴合版）：色板回到旧版暖黄奶油（#d3c8aa / #e7dcbd / #eee7c9 原值），"
                   "side = 柔和 4 行拉丝带（带间只差 1 个中间色阶）+ 偏侧门缝；up = 同款拉丝 + col9 细缝；down = 柔和暗钢拉丝带。"
                   "零黄铜、零把手、零随机簇。",
    },
    {
        "id": "v4_roof_graphite", "short": "roof_graphite", "zh": "石墨屋面盖", "pid": "roof", "fin": "graphite",
        "main": "PAL_GRAPHITE", "aux": "PAL_DARK",
        "side": {"art": ROOF_SIDE, "pal": "PAL_GRAPHITE", "cont_rows": (10, 11, 12, 13),
                 "desc": "石墨柔和横向 4 行拉丝带（高光段 h + 亮行 l + 暗缝行 m；右 5 列渐暗 m）+ 连续黄铜压条 row10=b（1px）+ "
                         "钢线 row12=l / row13=m（稍柔中间档，避免 2×2 大块）；rows 10/11/12/13 按 x0..x1 到边。"},
        "up": {"art": ROOF_UP, "pal": "PAL_GRAPHITE", "cont_rows": (),
               "desc": "压型肋 4px 周期（固定列序 col0 h/H · col1 l/h · col2 m · col3 d）+ 沿 z 的 2×2 错位高光段"
                       "（每 4 行亮 2 行，肋间错开 2 行；核心 H 只亮 1 档）；列落差比 v3 柔和一档；col15=d → 下一块 col0=h/H 无缝。"},
        "down": {"art": DARK_DOWN, "pal": "PAL_DARK", "cont_rows": (),
                 "desc": "暗钢柔和横向 4 行拉丝带（同柜体），无螺栓点。"},
        "summary": "石墨压型钢板屋面（v4 原版贴合版）：up = 4px 肋条 + 错位高光段（对比柔和一档）；"
                   "side = 柔和拉丝带 + 黄铜压条 row10 + 钢线 row12=l / row13=m；down = 暗钢柔和拉丝带。",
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


# ── v4 结构断言 ────────────────────────────────────────────────────────────
def check_brushed(name, art, Ls, bound, seam_cols=(), seam_fade=None, skip_rows=()):
    for y in range(16):
        if y in skip_rows:
            continue
        t = y % 4
        for x in range(16):
            if x in seam_cols:
                continue
            if t == 3:
                exp = "m" if (x < bound or seam_fade is None) else seam_fade
            elif t == 0:
                exp = "h" if x < Ls[y // 4] else ("l" if x < bound else "m")
            else:
                exp = "l" if x < bound else "m"
            assert art[y][x] == exp, (name, "y=%d x=%d" % (y, x), art[y][x], "期望", exp)


def validate_art(name, spec, pal):
    art = spec["art"]
    assert len(art) == 16, (name, len(art))
    for y, row in enumerate(art):
        assert len(row) == 16, (name, y, len(row), repr(row))
        for x, ch in enumerate(row):
            assert ch in pal, (name, y, x, ch)
    # 柜体完全无黄铜
    if name.startswith("v4_cabinet"):
        assert "b" not in pal, "柜体色板不允许黄铜 b"
        assert "b" not in "".join(art), "柜体字符画不允许黄铜 b"


def validate_structure(name, spec):
    art = spec["art"]
    pid, key = name.split("/")
    if pid == "v4_cabinet":
        assert "b" not in "".join(art), "柜体不允许出现黄铜 b"
        if key == "side":
            assert all(art[y][11] == "e" for y in range(16)), "门缝 col11 不连续"
            assert all(art[y][12] == "l" for y in range(16)), "高光 col12 不连续"
            check_brushed(name, art, (7, 9, 6, 8), 12, seam_cols=(11, 12))
        elif key == "up":
            assert all(art[y][9] == "e" for y in range(16)), "顶盖缝 col9 不连续"
            check_brushed(name, art, (8, 6, 9, 7), 12, seam_cols=(9,))
        else:
            check_brushed(name, art, (5, 7, 6, 4), 11, seam_fade="k")
    else:
        if key == "side":
            assert all(art[10][x] == "b" for x in range(16)), "黄铜压条 row10 不连续"
            assert all(art[12][x] == "l" for x in range(16)), "钢线 row12 不连续"
            assert all(art[13][x] == "m" for x in range(16)), "钢线 row13 不是柔中间档 m"
            check_brushed(name, art, (6, 8, 5, 7), 11, skip_rows=(10, 12, 13))
        elif key == "up":
            for y in range(16):
                for x in range(16):
                    r, c = x // 4, x % 4
                    seg = c in (0, 1) and ((y + 2 * r) % 4) < 2
                    if c == 0:
                        exp = "H" if seg else "h"
                    elif c == 1:
                        exp = "h" if seg else "l"
                    elif c == 2:
                        exp = "m"
                    else:
                        exp = "d"
                    assert art[y][x] == exp, (name, x, y, art[y][x], "期望", exp)
                assert art[y][15] == "d" and art[y][0] in ("h", "H"), (name, "rib seam", y)
        else:
            check_brushed(name, art, (5, 7, 6, 4), 11, seam_fade="k")


# ── mask 契约（与 trial1/2/3 同一套；左高光线到 row13，不压 (1,14)）──────────
def border_mask(g, pal, mask):
    if not (mask & 1):          # 上：1px e + 1px h
        for x in range(16):
            g[0][x] = pal["e"]
        for x in range(1, 15):
            g[1][x] = pal["h"]
    if not (mask & 2):          # 下：1px e + 1px d
        for x in range(16):
            g[15][x] = pal["e"]
        for x in range(1, 15):
            g[14][x] = pal["d"]
    if not (mask & 4):          # 左：1px e + 1px l（y=1..13，不压 (1,14) 底阴影像素）
        for y in range(16):
            g[y][0] = pal["e"]
        for y in range(1, 14):
            g[y][1] = pal["l"]
    if not (mask & 8):          # 右：1px e + 1px d
        for y in range(16):
            g[y][15] = pal["e"]
        for y in range(1, 15):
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
# 旧贴图 / v2 图 / v3 图 / 旧连纹
# ═══════════════════════════════════════════════════════════════════════════
def old_conn_grid(pid, fin, face, mask):
    fn = M.CONN.get((pid, face))
    g = fn(mask, fin) if fn is not None else M.finished_face(pid, fin, face)
    return clamp_grid(g, MAXLUM)


def old_base_img(piece, face):
    p = os.path.join(SRC_TEX, "%s_%s.png" % (piece["id"], face))
    assert os.path.exists(p), "缺旧贴图: " + p
    return Image.open(p).convert("RGB")


def prev2_img(piece, face):
    key = face if face in ("up", "down") else "side"
    p = os.path.join(PREV2_TEX, "new_%s_%s_m00.png" % (piece["short"], key))
    assert os.path.exists(p), "缺 v2 贴图: " + p
    return Image.open(p).convert("RGB")


_P3CACHE = {}


def prev3_img(piece, face, mask=0):
    key = face if face in ("up", "down") else "side"
    p = os.path.join(PREV3_TEX, "new_%s_%s_m%02d.png" % (piece["short"], key, mask))
    assert os.path.exists(p), "缺 v3 贴图: " + p
    if p not in _P3CACHE:
        _P3CACHE[p] = Image.open(p).convert("RGB")
    return _P3CACHE[p]


def new_face_grid(piece, face, mask):
    key = face if face in ("up", "down") else "side"
    return piece["_fn"][key](mask)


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
# 指标：色数 / 亮度 / 1px 占比 / 邻差 / 周期性（自相关 + 同色重复率）+ 带间亮度差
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
    # 精确色 4 连通分量：1px 像素占比（size=1 的像素数 / 256）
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
    # 孤立像素（4 邻全异色）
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


def band_gap(im, structural=()):
    """横向 4 行拉丝带：暗缝行（y%4==3）vs 亮行（y%4 in (1,2)）的平均亮度差。
       用 m15 设计面（无 mask 描边）计算；structural = 被结构线整行覆盖、不参与统计的行。"""
    L = lum_arr(im)
    bright_rows = [y for y in range(16) if y % 4 in (1, 2) and y not in structural]
    seam_rows = [y for y in range(16) if y % 4 == 3 and y not in structural]
    b = float(L[bright_rows, :].mean())
    s = float(L[seam_rows, :].mean())
    return {"bright": b, "seam": s, "gap": (b - s) / b * 100.0,
            "bright_rows": bright_rows, "seam_rows": seam_rows}


def rib_stats(im):
    """屋面顶肋条：4 列（x%4==0..3）平均亮度；错位高光段（col0/col1 升档格）vs 同列普通格。"""
    L = lum_arr(im)
    cols = [float(L[:, c::4].mean()) for c in range(4)]
    yy, xx = np.indices((16, 16))
    cmod = xx % 4
    ridx = xx // 4
    seg = ((yy + 2 * ridx) % 4 < 2) & (cmod < 2)
    base = (cmod < 2) & ~seg
    hi = float(L[seg].mean())
    ba = float(L[base].mean())
    return {"cols": cols, "col0_col3": (cols[0] - cols[3]) / cols[0] * 100.0,
            "seg_gain": (hi - ba) / ba * 100.0, "hi": hi, "base": ba}


def iron_block_stats(im):
    """原版 iron_block.png 行亮度分析：内部行（cols 1..14）按行均值/最大值分 高光 / 亮 / 暗缝。"""
    L = lum_arr(im)
    interior = L[:, 1:15]
    rowmean = interior.mean(axis=1)
    hi_rows = [y for y in range(1, 15) if interior[y].max() >= 240]
    seam_rows = [y for y in range(1, 15) if rowmean[y] < 225]
    bright_rows = [y for y in range(1, 15) if y not in hi_rows and y not in seam_rows]
    b = float(interior[bright_rows].mean())
    s = float(interior[seam_rows].mean())
    h = float(interior[hi_rows].mean())
    frame = np.concatenate([L[0, :], L[15, :], L[1:15, 0], L[1:15, 15]])
    hi_core = float(max(interior[y].max() for y in hi_rows))
    return {"hi_rows": hi_rows, "seam_rows": seam_rows, "bright_rows": bright_rows,
            "bright": b, "seam": s, "hi": h, "gap": (b - s) / b * 100.0,
            "hi_gain": (h - b) / b * 100.0, "hi_core": hi_core,
            "frame": float(frame.mean()), "frame_min": float(frame.min()), "frame_max": float(frame.max()),
            "frame_gap": (b - float(frame.mean())) / b * 100.0,
            "frame_core_gap": (b - 193.0) / b * 100.0}


# ═══════════════════════════════════════════════════════════════════════════
# 连纹场景渲染
# ═══════════════════════════════════════════════════════════════════════════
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


def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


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
    check_palette("PAL_CREAM", PAL_CREAM, ("e", "d", "m", "l", "h"), warm=True)
    check_palette("PAL_GRAPHITE", PAL_GRAPHITE, ("e", "d", "m", "l", "h", "H", "b"))
    check_palette("PAL_DARK", PAL_DARK, ("e", "d", "k", "m", "l", "h"))
    # 奶油色板必须是旧版暖黄奶油：m/l/h 原值保留，无 b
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
    print("v4 art / structure / mask-contract OK (cream = old warm yellow, brass-free)")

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
            # 全 mask 断言：16×16、≤238、4–6 色、孤立像素 ≤ 3
            for m in range(16):
                mm = all_metrics(new_mask_imgs[(piece["id"], key, m)])
                assert mm["max"] <= MAXLUM and 4 <= mm["colors"] <= 6, (piece["id"], key, m, mm["colors"], mm["max"])
                assert mm["iso_n"] <= 3, (piece["id"], key, m, "iso", mm["iso_n"])
            # m00 孤立面 & m15 设计面：0 孤立像素、0 个 1px 分量
            for m in (0, 15):
                mm = all_metrics(new_mask_imgs[(piece["id"], key, m)])
                assert mm["iso_n"] == 0, (piece["id"], key, m, "iso", mm["iso_n"])
                assert mm["one_px"] == 0.0, (piece["id"], key, m, "one_px", mm["one_px"])
    assert len(mask_files) == 96
    print("saved mask textures:", len(mask_files), "| all masks 16x16 / <=238 / 4-6 colors / iso<=3 OK")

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
    iron = iron_block_stats(vanilla_imgs["iron_block"])
    print("iron_block rows: hi %s bright %s seam %s | bright %.1f seam %.1f gap %.1f%% | frame %.1f (frame gap %.1f%%, 193->%.1f%%) | hi core %.0f (+%.1f%%)"
          % (iron["hi_rows"], iron["bright_rows"], iron["seam_rows"], iron["bright"], iron["seam"], iron["gap"],
             iron["frame"], iron["frame_gap"], iron["frame_core_gap"], iron["hi_core"], (iron["hi_core"] - iron["bright"]) / iron["bright"] * 100.0))

    # 4) 四版对照：旧（src）/ v2（随机簇）/ v3（有序）/ v4（原版贴合）；指标 + 断言
    metrics, comp_b64 = {}, {}
    for piece in PIECES:
        for face in FACES:
            key = face if face in ("up", "down") else "side"
            im_old = old_base_img(piece, face)
            im_v2 = prev2_img(piece, face)
            im_v3 = prev3_img(piece, face, 0)
            im_v4 = grid_to_im(piece["_fn"][key](0))
            m_old, m_v2, m_v3, m_v4 = all_metrics(im_old), all_metrics(im_v2), all_metrics(im_v3), all_metrics(im_v4)
            metrics[(piece["id"], face)] = {"old": m_old, "v2": m_v2, "v3": m_v3, "v4": m_v4}
            # ── v4 新面（m00）断言 ──
            assert im_v4.size == (16, 16)
            assert m_v4["max"] <= MAXLUM, (piece["id"], face, "max", m_v4["max"])
            assert 4 <= m_v4["colors"] <= 6, (piece["id"], face, "colors", m_v4["colors"])
            assert 25.0 <= m_v4["std"] <= 40.0, (piece["id"], face, "lumStd", m_v4["std"])
            assert 90.0 <= m_v4["range"] <= 140.0, (piece["id"], face, "range", m_v4["range"])
            assert m_v4["iso_n"] == 0, (piece["id"], face, "iso", m_v4["iso_n"])
            assert m_v4["one_px"] == 0.0, (piece["id"], face, "one_px", m_v4["one_px"])
            assert m_v4["adj"] <= 25.0, (piece["id"], face, "adj", m_v4["adj"])
            if piece["id"] == "v4_cabinet":
                assert m_v4["colors"] <= 5 or key == "down", (piece["id"], face, "cabinet colors", m_v4["colors"])
            if piece["id"] == "v4_cabinet" and key in ("side", "up"):
                assert m_v4["colors"] == 5
            comp_b64[(piece["id"], face)] = {
                "old": img_b64(upscale(im_old, 8)),
                "v2": img_b64(upscale(im_v2, 8)),
                "v3": img_b64(upscale(im_v3, 8)),
                "v4": img_b64(upscale(im_v4, 8)),
                "v4_sim": img_b64(upscale(dim_sim(im_v4), 8)),
                "m15": img_b64(upscale(new_mask_imgs[(piece["id"], key, 15)], 8)),
            }
    for piece in PIECES:
        for key in ("side", "up", "down"):
            print("%-16s %-4s art colors=%d cont_rows=%s"
                  % (piece["short"], key, len(set("".join(piece[key]["art"]))), piece[key]["cont_rows"]))

    ref_b64 = {("vanilla/" + k): img_b64(upscale(v, 8)) for k, v in vanilla_imgs.items()}
    ref_b64.update({("create/" + k): img_b64(upscale(v, 8)) for k, v in create_imgs.items()})
    conn_b64 = {k: img_b64(v) for k, v in create_conn.items()}

    # 4b) 带间亮度差（暗缝行 vs 亮行）/ 肋条对比：v3 vs v4（用 m15 设计面）
    band_rows = []
    for piece in PIECES:
        for key in ("side", "up", "down"):
            v4im = new_mask_imgs[(piece["id"], key, 15)]
            v3im = prev3_img(piece, key, 15)
            if piece["id"] == "v4_roof_graphite" and key == "up":
                r4 = rib_stats(v4im)
                r3 = rib_stats(v3im)
                assert r4["col0_col3"] < r3["col0_col3"], ("roof up 肋对比未减弱", r4, r3)
                assert r4["seg_gain"] < r3["seg_gain"], ("roof up 高光段未减弱", r4, r3)
                band_rows.append({"id": piece["id"], "key": key, "kind": "rib", "v4": r4, "v3": r3})
                continue
            structural = (10, 12, 13) if (piece["id"] == "v4_roof_graphite" and key == "side") else ()
            g4 = band_gap(v4im, structural)
            g3 = band_gap(v3im, structural)
            assert g4["gap"] < g3["gap"], (piece["id"], key, "带间落差未减弱", g4, g3)
            # v4 目标：奶油 ≤12%、屋面侧 ≤16%、暗钢 ≤13%（v3 为 29–43%）
            if piece["id"] == "v4_cabinet" and key in ("side", "up"):
                assert g4["gap"] <= 12.0, (piece["id"], key, "cream gap", g4["gap"])
            if piece["id"] == "v4_roof_graphite" and key == "side":
                assert g4["gap"] <= 16.0, (piece["id"], key, "roof side gap", g4["gap"])
            if key == "down":
                assert g4["gap"] <= 13.0, (piece["id"], key, "dark gap", g4["gap"])
            band_rows.append({"id": piece["id"], "key": key, "kind": "band", "v4": g4, "v3": g3})
    for br in band_rows:
        if br["kind"] == "band":
            print("BAND %-16s %-4s v4 bright %.1f seam %.1f gap %.1f%% | v3 gap %.1f%%"
                  % (br["id"], br["key"], br["v4"]["bright"], br["v4"]["seam"], br["v4"]["gap"], br["v3"]["gap"]))
        else:
            print("RIB  %-16s %-4s v4 cols %s col0->col3 %.1f%% seg +%.1f%% | v3 col0->col3 %.1f%% seg +%.1f%%"
                  % (br["id"], br["key"], [round(x, 1) for x in br["v4"]["cols"]], br["v4"]["col0_col3"], br["v4"]["seg_gain"],
                     br["v3"]["col0_col3"], br["v3"]["seg_gain"]))

    # 4c) 色阶落差（色板级）：v3 → v4 → iron_block
    def step_rows():
        rows = []
        for label, p3, p4, kind in (
            ("奶油（柜体 side/up）", V3.PAL_CREAM, PAL_CREAM, "band"),
            ("石墨（屋面 side）", V3.PAL_GRAPHITE, PAL_GRAPHITE, "band"),
            ("暗钢（down）", V3.PAL_DARK, PAL_DARK, "band"),
        ):
            if kind == "band":
                l3, s3 = lum_of(p3["l"]), lum_of(p3["d"])
                l4, s4 = lum_of(p4["l"]), lum_of(p4["m"])
                h3, h4 = lum_of(p3["h"]), lum_of(p4["h"])
                e3 = (l3 - lum_of(p3["e"])) / l3 * 100.0
                e4 = (l4 - lum_of(p4["e"])) / l4 * 100.0
                rows.append({"label": label, "band3": (l3 - s3) / l3 * 100.0, "band4": (l4 - s4) / l4 * 100.0,
                             "hi3": (h3 - l3) / l3 * 100.0, "hi4": (h4 - l4) / l4 * 100.0,
                             "e3": e3, "e4": e4,
                             "mid3": "%s→%s" % (p3["l"], p3["d"]), "mid4": "%s→%s" % (p4["l"], p4["m"])})
        # 石墨肋
        g3, g4 = V3.PAL_GRAPHITE, PAL_GRAPHITE
        rows.append({"label": "石墨肋条（roof up）",
                     "rib3": (lum_of(g3["h"]) - lum_of(g3["d"])) / lum_of(g3["h"]) * 100.0,
                     "rib4": (lum_of(g4["h"]) - lum_of(g4["d"])) / lum_of(g4["h"]) * 100.0,
                     "seg3": (lum_of(g3["H"]) - lum_of(g3["h"])) / lum_of(g3["h"]) * 100.0,
                     "seg4": (lum_of(g4["H"]) - lum_of(g4["h"])) / lum_of(g4["h"]) * 100.0})
        return rows
    step_tbl = step_rows()
    for r in step_tbl:
        if "band3" in r:
            print("STEP %-20s band %.1f%% -> %.1f%% | hi +%.1f%% -> +%.1f%% | e below l %.1f%% -> %.1f%%"
                  % (r["label"], r["band3"], r["band4"], r["hi3"], r["hi4"], r["e3"], r["e4"]))
        else:
            print("STEP %-20s rib h->d %.1f%% -> %.1f%% | seg +%.1f%% -> +%.1f%%"
                  % (r["label"], r["rib3"], r["rib4"], r["seg3"], r["seg4"]))

    # 5) 连纹演示（旧 / v3 / v4）+ 条文
    SCENES = [("v4_cabinet", "柜体 2×2×2", 2, 2, 2),
              ("v4_roof_graphite", "屋面 4×1×4", 4, 1, 4)]
    piece_by_id = {p["id"]: p for p in PIECES}
    conn_result = {}
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        img_old = lambda face, mask, p=piece: grid_to_im(old_conn_grid(p["pid"], p["fin"], face, mask), MAXLUM)
        img_v3 = lambda face, mask, p=piece: prev3_img(p, face, mask)
        img_v4 = lambda face, mask, p=piece: grid_to_im(new_face_grid(p, face, mask))
        im_old = render_conn_scene(sx, sy, sz, img_old, az=45.0, el=26.0, W=560)
        im_v3c = render_conn_scene(sx, sy, sz, img_v3, az=45.0, el=26.0, W=560)
        im_v4c = render_conn_scene(sx, sy, sz, img_v4, az=45.0, el=26.0, W=560)
        im_old.save(os.path.join(VIEWDIR, "conn_%s_old.png" % piece["short"]))
        im_v3c.save(os.path.join(VIEWDIR, "conn_%s_v3.png" % piece["short"]))
        im_v4c.save(os.path.join(VIEWDIR, "conn_%s_v4.png" % piece["short"]))
        a = np.asarray(im_old.convert("RGB"), dtype=np.int16)
        b3 = np.asarray(im_v3c.convert("RGB"), dtype=np.int16)
        b4 = np.asarray(im_v4c.convert("RGB"), dtype=np.int16)
        diff_old = int((np.abs(a - b4).max(axis=2) > 8).sum())
        diff_v3 = int((np.abs(b3 - b4).max(axis=2) > 8).sum())
        assert diff_old > 500 and diff_v3 > 500, (pid_block, "连纹差异太小", diff_old, diff_v3)
        strips = {}
        faces_strip = [("side", "north")]
        if pid_block == "v4_roof_graphite":
            faces_strip.append(("up", "up"))
        for skey, face in faces_strip:
            s_old = strip_img(old_conn_grid(piece["pid"], piece["fin"], face, 8),
                              old_conn_grid(piece["pid"], piece["fin"], face, 4))
            s_v3 = strip_img_imgs(prev3_img(piece, face, 8), prev3_img(piece, face, 4))
            s_v4 = strip_img(new_face_grid(piece, face, 8), new_face_grid(piece, face, 4))
            s_old.save(os.path.join(VIEWDIR, "strip_%s_%s_old.png" % (piece["short"], skey)))
            s_v3.save(os.path.join(VIEWDIR, "strip_%s_%s_v3.png" % (piece["short"], skey)))
            s_v4.save(os.path.join(VIEWDIR, "strip_%s_%s_v4.png" % (piece["short"], skey)))
            gL = new_face_grid(piece, face, 8)
            gR = new_face_grid(piece, face, 4)
            pal = PALETTES[piece["main"]]
            eL = [gL[y][15] for y in range(1, 15)]
            eR = [gR[y][0] for y in range(1, 15)]
            assert not all(c == pal["e"] for c in eL), (pid_block, skey, "共边左列仍是描边")
            assert not all(c == pal["e"] for c in eR), (pid_block, skey, "共边右列仍是描边")
            if pid_block == "v4_roof_graphite" and skey == "up":
                # 跨块无缝：左 tile col15 = 暗带 d，右 tile col0 = 亮带 h/H（肋条接得上）
                assert all(gL[y][15] == pal["d"] for y in range(1, 15)), "屋面条文 col15 不是暗带"
                assert all(gR[y][0] in (pal["h"], pal["H"]) for y in range(1, 15)), "屋面条文 col0 不是亮带"
            if pid_block == "v4_roof_graphite" and skey == "side":
                for rr in (10, 11, 12, 13):
                    assert len(set(gL[rr][1:15]) | set(gR[rr][1:15])) == 1, ("屋面檐口结构行/暗缝带不连续", rr)
            if pid_block == "v4_cabinet" and skey == "side":
                # 门缝 e / 高光 l 在条文里连续（row2..13；row0/1/14/15 是未连接上下缘的 1px 描边/高光/阴影线）
                assert all(gL[y][11] == pal["e"] and gR[y][11] == pal["e"] for y in range(2, 14)), "门缝不连续"
                assert all(gL[y][12] == pal["l"] and gR[y][12] == pal["l"] for y in range(2, 14)), "门缝高光不连续"
            strips[skey] = {"old": img_b64(s_old), "v3": img_b64(s_v3), "v4": img_b64(s_v4)}
        conn_result[pid_block] = {"label": label, "diff_old": diff_old, "diff_v3": diff_v3,
                                  "old": img_b64(im_old), "v3": img_b64(im_v3c), "v4": img_b64(im_v4c), "strips": strips}
        print("conn %-16s diff(old vs v4)=%d px  diff(v3 vs v4)=%d px" % (piece["short"], diff_old, diff_v3))

    # 6) 汇总（每件 6 面平均）
    piece_summary = {}
    for piece in PIECES:
        fs = [metrics[(piece["id"], f)] for f in FACES]
        avg = {}
        for tag in ("old", "v2", "v3", "v4"):
            avg[tag] = {fld: sum(x[tag][fld] for x in fs) / 6.0
                        for fld in ("colors", "std", "range", "one_px", "adj", "iso_n",
                                    "ac_x4", "ac_y4", "rep_x4", "rep_y4", "lr")}
        piece_summary[piece["id"]] = avg
        print("%-16s col %.1f/%.1f/%.1f/%.1f | std %.1f/%.1f/%.1f/%.1f | 1px %.0f/%.0f/%.0f/%.0f%% | adj %.1f/%.1f/%.1f/%.1f | ac x4 %+.2f/%+.2f/%+.2f/%+.2f y4 %+.2f/%+.2f/%+.2f/%+.2f | rep y4 %.0f/%.0f/%.0f/%.0f"
              % (piece["short"],
                 avg["old"]["colors"], avg["v2"]["colors"], avg["v3"]["colors"], avg["v4"]["colors"],
                 avg["old"]["std"], avg["v2"]["std"], avg["v3"]["std"], avg["v4"]["std"],
                 avg["old"]["one_px"], avg["v2"]["one_px"], avg["v3"]["one_px"], avg["v4"]["one_px"],
                 avg["old"]["adj"], avg["v2"]["adj"], avg["v3"]["adj"], avg["v4"]["adj"],
                 avg["old"]["ac_x4"], avg["v2"]["ac_x4"], avg["v3"]["ac_x4"], avg["v4"]["ac_x4"],
                 avg["old"]["ac_y4"], avg["v2"]["ac_y4"], avg["v3"]["ac_y4"], avg["v4"]["ac_y4"],
                 avg["old"]["rep_y4"], avg["v2"]["rep_y4"], avg["v3"]["rep_y4"], avg["v4"]["rep_y4"]))

    # v4 设计面 m15 周期指标
    m15_metrics = [all_metrics(new_mask_imgs[(p["id"], k, 15)]) for p in PIECES for k in ("side", "up", "down")]
    m15_acx = (min(x["ac_x4"] for x in m15_metrics), max(x["ac_x4"] for x in m15_metrics))
    m15_acy = (min(x["ac_y4"] for x in m15_metrics), max(x["ac_y4"] for x in m15_metrics))
    m15_rep = (min(x["rep_y4"] for x in m15_metrics), max(x["rep_y4"] for x in m15_metrics))
    m15_std = (min(x["std"] for x in m15_metrics), max(x["std"] for x in m15_metrics))

    # v4 m00 范围
    nm = [metrics[(p["id"], f)]["v4"] for p in PIECES for f in FACES]
    n3 = [metrics[(p["id"], f)]["v3"] for p in PIECES for f in FACES]
    max_iso_all = max(all_metrics(new_mask_imgs[(p["id"], k, m)])["iso_n"] for p in PIECES for k in ("side", "up", "down") for m in range(16))
    max_col_all = max(all_metrics(new_mask_imgs[(p["id"], k, m)])["max"] for p in PIECES for k in ("side", "up", "down") for m in range(16))
    max_one_all = max(all_metrics(new_mask_imgs[(p["id"], k, m)])["one_px"] for p in PIECES for k in ("side", "up", "down") for m in range(16))
    max_ch_all = max(int(np.asarray(new_mask_imgs[(p["id"], k, m)]).max())
                     for p in PIECES for k in ("side", "up", "down") for m in range(16))

    # 7) HTML
    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--ok:#7fbf6e}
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
.facegrid{display:grid;grid-template-columns:74px repeat(6,1fr);gap:8px;align-items:center;padding:4px 0}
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
.ok{color:var(--ok)}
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
@media(max-width:1200px){.facegrid{grid-template-columns:64px repeat(6,1fr)}.conn3,.strips{grid-template-columns:1fr}.grid3,.grid2{grid-template-columns:1fr}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 贴图重画试验 4 · 原版贴合</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 贴图重画试验 4（原版贴合 · 旧版暖黄奶油 + 柔和 iron_block 式拉丝）</h1>"
               "<div class='sub'>2026-12-26 · 2 件：v4_cabinet 奶油柜体 / v4_roof_graphite 石墨屋面 · "
               "用户口径「奶油柜体只要旧版的黄色，不要那个把手了，这个方向还可以，可以再贴合原版纹理形式再优化一下」· "
               "v3 有序方向保留，按原版 iron_block / stone 调柔和：奶油回归旧版暖黄奶油、带间只差 1 个中间色阶、外框只暗一档 · "
               "连纹 mask 契约照旧 · 只读预览（未动 src / 未构建）</div></div></header>")
    out.append("<div class='wrap'>")

    # ── 一、口径 ──────────────────────────────────────────────────────────
    vr = (min(n["std"] for n in nm), max(n["std"] for n in nm))
    vrr = (min(n["range"] for n in nm), max(n["range"] for n in nm))
    v3r = (min(n["std"] for n in n3), max(n["std"] for n in n3))
    v3rr = (min(n["range"] for n in n3), max(n["range"] for n in n3))
    out.append("<h2>一、口径：v4 相对 v3 改了什么（回归旧版暖黄奶油 + 按原版 iron_block / stone 调柔和）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>用户反馈（v3 → v4）</b>：v3 的「有序拉丝」方向保留，但 ① 奶油柜体<b>换回旧版暖黄奶油</b>（PV2.CREAM 色系），不要把手、不要任何黄铜/黄色块；"
               "② 对比度再贴合原版纹理形式：v3 的暗缝行比亮行暗 30–43%，像木板条；原版 iron_block 的暗缝只暗 4.7%（行均值；外框列 193 vs 亮行 230 = 16.1%），高光只亮 5.2%。</div>"
               "<div class='pr'><b>奶油色板回归旧黄</b>：旧版 PV2.CREAM = e #5c5240 · d #93896f · m #d3c8aa · l #e7dcbd · h #f0e7c9（贴图里 h 实压 #eee7c9）。"
               "v4 奶油：<b>m #d3c8aa / l #e7dcbd / h #eee7c9 原值保留</b>（暖黄主色）；旧 d #93896f 升为 e（外框/门缝，深黄棕、只比 d 暗一档）；"
               "新增中间色阶 d #9f947b 作底/右阴影线；旧 e #5c5240 太黑、取消（沿用旧 d/e 配色时 m00 lumStd 实测约 60，远超 40 上限）。全部色值 R&gt;G&gt;B 暖黄调，无黄铜 <code>b</code>。</div>"
               "<div class='pr'><b>带间只差 1 个中间色阶</b>：高光段 h → 亮行 l → 暗缝行 m（#d3c8aa）→ 右端渐暗 1 档 l→m；"
               "高光段内只亮 1 档（h vs l，+4.6%）；暗缝行只比亮行低 9.1%（v3 是 34.5%）。横向带读作金属拉丝反光，不是木板缝。</div>"
               "<div class='pr'><b>外框只暗一档</b>：未连接边 1px <code>e</code> + 1px 高光/暗线（mask 契约）；"
               "奶油 e #93896f 与 d #9f947b 只差 1 档（ΔL≈11，相对 d 约 7.6%），不再用近黑 #5c5240；暗钢 e #2b3138 也不再是 v3 的 #171a20。</div>"
               "<div class='pr'><b>stone 的教训</b>：色数压到 4–6；v4 的 12 个 m00 面 lumStd "
               f"{vr[0]:.1f}–{vr[1]:.1f}（v3 {v3r[0]:.1f}–{v3r[1]:.1f}）、亮度范围 {vrr[0]:.0f}–{vrr[1]:.0f}（v3 {v3rr[0]:.0f}–{v3rr[1]:.0f}）；"
               "目标 25–40 / 约 90–140，向 Create casing 均值 38 / iron_block 18 之间靠。</div>"
               "<div class='pr'><b>v4_cabinet 三面</b>：side = 旧黄奶油 + 柔和 4 行拉丝带（L=7/9/6/8）+ 偏侧门缝 col11=e / col12=l（贯通 0..15）；"
               "up = 同款（L=8/6/9/7）+ col9=e 细缝；down = 柔和暗钢拉丝带（L=5/7/6/4，右端 11 列起渐暗，暗缝行右端 1 档 k）；无黄铜、无把手。</div>"
               "<div class='pr'><b>屋面 up</b>：4px 肋固定列序 col0 h/H · col1 l/h · col2 m · col3 d + 2×2 错位高光段（每 4 行亮 2 行，肋间错开 2 行）；"
               "列落差 11–18%（v3 23–29%）；<b>col15=d → 下一块 col0=h/H 无缝</b>（x 周期 8 | 16、y 周期 4 | 16）。</div>"
               "<div class='pr'><b>屋面 side / down</b>：side = 石墨柔和拉丝带（L=6/8/5/7）+ 黄铜压条 row10=b + 钢线 row12=l / row13=<b>m</b>（稍柔中间档，避免 2×2 大块）；"
               "rows 10/11/12/13 为 cont_rows（把 row11 暗缝带跟黄铜条一起到边，消除 m00 右缘孤立像素）；down = 暗钢柔和拉丝带。</div>"
               "<div class='pr'><b>mask 契约（照旧）</b>：<code>face(mask)</code> bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15；"
               "未连接边 = 1px e 描边（0..15 满画）+ 1px 高光/暗线（上 h / 下 d / 左 l / 右 d）；连接边无描边无高光；cont_rows 按 x0..x1 到边；"
               "微调：左高光线画到 row13（不压 (1,14)），去掉 m00 左下角孤立像素；<code>mask==0</code> 孤立基础面；16 mask 互异（96 张 <code>_tex</code>）。</div>"
               "</div>")
    out.append("<h3>色板（v4 三块色板 + 旧版奶油 / v3 奶油对照；奶油必须看得出来是旧版暖黄）</h3>")
    out.append("<div class='grid2'>")
    out.append(swatches(PAL_CREAM, "PAL_CREAM（v4_cabinet 主色板 · 旧版暖黄奶油 · 无黄铜）",
                        "　← 旧黄回归：m/l/h 为旧值，e=旧 d，d=新增中间档"))
    out.append(swatches(OLD_CREAM, "旧版 PV2.CREAM（对照 · 仅展示，h 贴图实压 #eee7c9）", ""))
    out.append("</div><div class='grid2'>")
    out.append(swatches(PAL_GRAPHITE, "PAL_GRAPHITE（v4_roof_graphite 主色板）", ""))
    out.append(swatches(PAL_DARK, "PAL_DARK（辅色板：两件底面暗钢）", ""))
    out.append("</div><div class='grid2'>")
    out.append(swatches(V3.PAL_CREAM, "v3 PAL_CREAM（对照 · 灰粉调，已弃用）", ""))
    out.append("<div></div>")
    out.append("</div>")

    # ── 二、参照栏 ────────────────────────────────────────────────────────
    out.append("<h2>二、参照栏（原版 stone / grass_block_top / iron_block + Create casing）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>原版来源</b>：<code>build/moddev/artifacts/neoforge-21.1.250-client-extra-aka-minecraft-resources.jar</code> → "
               "<code>stone.png</code> / <code>grass_block_top.png</code> / <code>iron_block.png</code>（16×16，8×）。</div>"
               "<div class='pr'><b>Create 来源</b>：根目录 <code>[机械动力] create-1.21.1-6.0.10.jar</code> → "
               "<code>andesite_casing / brass_casing / copper_casing / industrial_iron_block</code>（16×16）+ "
               "<code>*_casing_connected</code> 128×128 图集（仅展示）。</div>"
               "<div class='pr'><b>怎么读参照</b>：iron_block = 1px 外框 + 内部 [高光行 / 亮行 / 暗缝行] 周期 + 左起错位高光段 + 右端渐暗，"
               "关键是<b>低对比</b>；stone = 色少（4 档低对比）；industrial_iron_block = 横向拉丝钢；andesite_casing = 框/面板分区 + 极低颗粒。</div>"
               "</div>")
    # iron_block 行亮度分析
    ir_lines = []
    ir_lines.append("原版 iron_block.png 行亮度（Rec.709，16 列平均 / 内 14 列平均）：")
    L_ir = lum_arr(vanilla_imgs["iron_block"])
    for y in range(16):
        tag = "外框"
        if y in iron["hi_rows"]:
            tag = "高光行"
        elif y in iron["bright_rows"]:
            tag = "亮行  "
        elif y in iron["seam_rows"]:
            tag = "暗缝行"
        ir_lines.append("  row %2d  all16 %5.1f  inner14 %5.1f  min %3.0f max %3.0f   %s"
                        % (y, L_ir[y, :].mean(), L_ir[y, 1:15].mean(), L_ir[y, 1:15].min(), L_ir[y, 1:15].max(), tag))
    ir_lines.append("  分类：高光行 %s / 亮行 %s / 暗缝行 %s（rows 1..14 为 3 行一周期；row0/row15 为上下外框）"
                    % (iron["hi_rows"], iron["bright_rows"], iron["seam_rows"]))
    ir_lines.append("  内部均值：亮行 %.1f → 暗缝行 %.1f = 暗 %.1f%%；高光行均值 %.1f（+%.1f%%），高光核心 %.0f（+%.1f%% vs 亮行）"
                    % (iron["bright"], iron["seam"], iron["gap"], iron["hi"], iron["hi_gain"], iron["hi_core"],
                       (iron["hi_core"] - iron["bright"]) / iron["bright"] * 100.0))
    ir_lines.append("  外框（row0/15 + col0/15）均值 %.1f（%.0f–%.0f）vs 亮行 %.1f = 暗 %.1f%%；外框列主色 193 vs 亮行 230 = 暗 %.1f%%（即口径里的 ~16%%）"
                    % (iron["frame"], iron["frame_min"], iron["frame_max"], iron["bright"], iron["frame_gap"], iron["frame_core_gap"]))
    out.append("<pre class='rowmap'>" + "\n".join(ir_lines) + "</pre>")
    out.append("<div class='bigimg'><div class='lab'>原版参照（8×）</div><div class='refs'>")
    vlabels = {"stone": "vanilla · stone", "grass_block_top": "vanilla · grass_block_top", "iron_block": "vanilla · iron_block"}
    for k in ("stone", "grass_block_top", "iron_block"):
        s = vanilla_m[k]
        out.append("<div class='r'><div class='lab'>%s</div><img src='data:image/png;base64,%s'>"
                   "<div class='st'>色 %d · lumStd %.1f · 范围 %.0f<br>1px %.0f%% · 邻差 %.1f<br>ac x4 %+.2f / y4 %+.2f</div></div>"
                   % (vlabels[k], ref_b64["vanilla/" + k], s["colors"], s["std"], s["range"],
                      s["one_px"], s["adj"], s["ac_x4"], s["ac_y4"]))
    out.append("</div></div>")
    out.append("<div class='bigimg'><div class='lab'>Create 参照（16×16 8×；connected 图集仅展示）</div><div class='refs'>")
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
    out.append("</div></div>")

    # ── 三、逐件六面 ──────────────────────────────────────────────────────
    out.append("<h2>三、逐件六面：旧(src) / v2 随机簇 / v3 有序 / v4 原版贴合 / v4 暗光 / v4 设计面 m15（8×）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>旧</b> = 当前 src 的 <code>v4_&lt;...&gt;_&lt;face&gt;.png</code>（旧版暖黄奶油）；"
               "<b>v2</b> = trial2 <code>_tex/new_&lt;short&gt;_&lt;side|up|down&gt;_m00.png</code>；"
               "<b>v3</b> = trial3 <code>_tex/new_..._m00.png</code>；"
               "<b>v4</b> = 本脚本 <code>face(mask=0)</code>（孤立基础面）。</div>"
               "<div class='pr'><b>暗光模拟（v4）</b>：亮度 ×0.4 + 冷色偏移（+2,+4,+8）。<b>m15 设计面</b>：四面全连（无 mask 描边）的字面量外观，最接近实际连纹后的房间观感。</div>"
               "<div class='pr'><b>面约定</b>：north / south / east / west 共用 side 函数；up / down 各自独立（六面表里四面侧面图像相同）。</div>"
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
                   "<div class='cl'>v2 · 随机簇</div>"
                   "<div class='cl'>v3 · 有序</div>"
                   "<div class='cl'>v4 · 原版贴合</div>"
                   "<div class='cl'>v4 · 暗光模拟</div>"
                   "<div class='cl'>v4 · 设计面 m15</div></div>")
        for face in FACES:
            b = comp_b64[(piece["id"], face)]
            out.append("<div class='facegrid'><div class='fh'>%s</div>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'></div>"
                       % (face_title[face], b["old"], b["v2"], b["v3"], b["v4"], b["v4_sim"], b["m15"]))
        out.append("</div>")
        out.append("<details><summary>连纹 mask 变体一览（%s：side / up / down × m00–m15）</summary>" % piece["short"])
        for key in ("side", "up", "down"):
            out.append("<div class='dimtxt' style='margin-top:6px'><b>%s</b>　bit1=上 / bit2=下 / bit4=左 / bit8=右（1=连接）；m00 = 孤立基础面；m15 = 四面全连</div>" % key)
            out.append("<div class='maskgrid'>")
            for mask in range(16):
                im = upscale(new_mask_imgs[(piece["id"], key, mask)], 4)
                out.append("<div class='m'><img src='data:image/png;base64,%s'><div class='lab'>m%02d</div></div>"
                           % (img_b64(im), mask))
            out.append("</div>")
        out.append("</details></div>")

    # ── 四、连纹演示 ──────────────────────────────────────────────────────
    out.append("<h2>四、连纹演示：旧连纹 / v3 连纹 / v4 连纹</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>场景</b>：柜体 2×2×2（8 格）、屋面 4×1×4（16 格）；每格每面按 6 邻同件置 mask（<code>M.FACE_DIRS</code>），邻格挡住的面剔除；同一镜头 <code>az 45° / el 26°</code>。</div>"
               "<div class='pr'><b>旧连纹</b> = 复用 <code>gen_v4_machines_preview.CONN</code>；<b>v3 连纹</b> = trial3 <code>_tex</code> 的 96 张 mask 贴图；<b>v4 连纹</b> = 本脚本 <code>face(mask)</code>。</div>"
               "<div class='pr'><b>条文</b>：左 tile mask 8（右连）、右 tile mask 4（左连）——柜体看 side（门缝 e / 高光 l 连续、拉丝带跨块）；"
               "屋面看 side（拉丝带 + 黄铜压条 row10 + 暗缝带 row11 + 钢线 row12=l / row13=m 连续）与 up（4px 肋条 + 错位高光段，col15 暗带 → 下一块 col0 亮带无缝）。</div>"
               "</div>")
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        cr = conn_result[pid_block]
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s</span></div>" % (piece["zh"], piece["id"], label))
        out.append("<div class='conn3'>"
                   "<div class='c'><div class='lab'>旧连纹（CONN 函数）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>v3 连纹（有序）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>v4 连纹（原版贴合）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "</div>" % (label, cr["old"], label, cr["v3"], label, cr["v4"]))
        for skey, slab in (("side", "side 条文（左 mask 8 / 右 mask 4）"), ("up", "up 顶面条文（左 mask 8 / 右 mask 4 · 肋条无缝）")):
            if skey not in cr["strips"]:
                continue
            st = cr["strips"][skey]
            out.append("<div class='strips'>"
                       "<div class='c'><div class='lab'>旧 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "<div class='c'><div class='lab'>v3 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "<div class='c'><div class='lab'>v4 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "</div>" % (slab, st["old"], slab, st["v3"], slab, st["v4"]))
        out.append("<div class='body'><div class='dimtxt'>自动校验：旧连纹 vs v4 连纹渲染差异 <b>%d</b> 像素；v3 连纹 vs v4 连纹差异 <b>%d</b> 像素（均 &gt;500 通过）；"
                   "共边无描边（共边列非整列 <code>e</code>）；柜体门缝 col11=e / 高光 col12=l 条文连续；"
                   "屋面檐口黄铜压条 row10=b / 暗缝带 row11=m / 钢线 row12=l · row13=m 按 x0..x1 连续；屋面 up 肋条 col15=d → 下一块 col0=h/H 无缝（断言通过）。</div></div></div>"
                   % (cr["diff_old"], cr["diff_v3"]))

    # ── 五、指标表 ────────────────────────────────────────────────────────
    out.append("<h2>五、指标统计表（旧 / v2 / v3 / v4 / Create 均值；含周期性指标与带间亮度差）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>指标</b>：色数（精确 RGB）；lumStd / 范围（Rec.709 亮度）；1px 占比 = 精确色 4 连通分量 size=1 的像素占比 %%；"
               "邻差 = 水平 + 垂直相邻像素 |Δ亮度| 均值；<b>自相关 x4 / y4</b> = 亮度在水平 / 垂直方向平移 4px 的 Pearson 相关系数；"
               "<b>同色重复 x4 / y4</b> = 同方向平移 4px 后 RGB 完全相同的像素占比 %%。</div>"
               "<div class='pr'><b>Create 3 张均值（andesite / brass / copper）</b>：色数 %.1f · lumStd %.1f · 范围 %.0f · 1px %.0f%% · 邻差 %.1f · "
               "ac x4 %+.2f / y4 %+.2f · 重复 x4 %.0f%% / y4 %.0f%%。vanilla stone：色 4 · lumStd %.1f · 范围 %.0f · 1px %.0f%% · 邻差 %.1f · ac x4 %+.2f / y4 %+.2f。"
               "vanilla iron_block：色 %d · lumStd %.1f · 范围 %.0f · 邻差 %.1f。</div>"
               "<div class='pr'><b>v3 → v4 新面（12 个 m00）</b>：色数 %d–%d → %d–%d；lumStd %s → %s；范围 %s → %s；"
               "1px 占比最大 %.0f%% → %.0f%%（12 个 m00 全 0）；孤立像素 12 个 m00 全 0 px；邻差 %.1f–%.1f → %.1f–%.1f。</div>"
               "<div class='pr'><b>v4 设计面 m15</b>：lumStd %.1f–%.1f；ac y4 %+.2f–%+.2f；同色重复 y4 %.0f–%.0f%%。"
               "<b>带间亮度差（暗缝行 vs 亮行，m15）</b>：奶油侧 %.1f%% / 顶 %.1f%%（v3 %.1f%% / %.1f%%）；石墨侧 %.1f%%（v3 %.1f%%）；"
               "暗钢 %.1f%%（v3 %.1f%%）；原版 iron_block 内部行均值 4.7%%（外框列 193 vs 亮行 230 = 16.1%%）。</div>"
               "</div>" % (
                   create_avg["colors"], create_avg["std"], create_avg["range"], create_avg["one_px"], create_avg["adj"],
                   create_avg["ac_x4"], create_avg["ac_y4"], create_avg["rep_x4"], create_avg["rep_y4"],
                   vanilla_m["stone"]["std"], vanilla_m["stone"]["range"], vanilla_m["stone"]["one_px"], vanilla_m["stone"]["adj"],
                   vanilla_m["stone"]["ac_x4"], vanilla_m["stone"]["ac_y4"],
                   vanilla_m["iron_block"]["colors"], vanilla_m["iron_block"]["std"], vanilla_m["iron_block"]["range"], vanilla_m["iron_block"]["adj"],
                   min(m["colors"] for m in n3), max(m["colors"] for m in n3), min(m["colors"] for m in nm), max(m["colors"] for m in nm),
                   "%.1f–%.1f" % (v3r[0], v3r[1]), "%.1f–%.1f" % vr,
                   "%.0f–%.0f" % v3rr, "%.0f–%.0f" % vrr,
                   max(m["one_px"] for m in n3), max(m["one_px"] for m in nm),
                   min(m["adj"] for m in n3), max(m["adj"] for m in n3), min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   m15_std[0], m15_std[1], m15_acy[0], m15_acy[1], m15_rep[0], m15_rep[1],
                   band_rows[0]["v4"]["gap"], band_rows[1]["v4"]["gap"], band_rows[0]["v3"]["gap"], band_rows[1]["v3"]["gap"],
                   band_rows[3]["v4"]["gap"], band_rows[3]["v3"]["gap"],
                   band_rows[2]["v4"]["gap"], band_rows[2]["v3"]["gap"]))

    out.append("<h3>逐件逐面（列：旧 / v2 随机簇 / v3 有序 / v4 原版贴合 / Create 均值）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th rowspan='2'>件</th><th rowspan='2'>面</th>")
    groups = [("色数", "colors", "%.0f"), ("lumStd", "std", "%.1f"), ("亮度范围", "range", "%.0f"),
              ("1px 占比 %", "one_px", "%.0f"), ("相邻明度差", "adj", "%.1f"),
              ("自相关 x4", "ac_x4", "%+.2f"), ("自相关 y4", "ac_y4", "%+.2f"),
              ("同色重复 x4 %", "rep_x4", "%.0f"), ("同色重复 y4 %", "rep_y4", "%.0f")]
    for grp, _fld, _fmt in groups:
        out.append("<th colspan='5' class='thgrp'>%s</th>" % grp)
    out.append("</tr><tr>")
    for _ in groups:
        out.append("<th class='subth'>旧</th><th class='subth'>v2</th><th class='subth'>v3</th><th class='subth'>v4</th><th class='subth'>Create</th>")
    out.append("</tr></thead><tbody>")
    for piece in PIECES:
        for face in FACES:
            mo = metrics[(piece["id"], face)]["old"]
            mv2 = metrics[(piece["id"], face)]["v2"]
            mv3 = metrics[(piece["id"], face)]["v3"]
            mv4 = metrics[(piece["id"], face)]["v4"]
            cells = []
            for grp, fld, fmt in groups:
                cv = create_avg[fld]
                cells.append("<td class='p'>%s</td><td class='p'>%s</td><td class='p'>%s</td><td class='p'><b>%s</b></td>"
                             "<td class='p'>%s</td>" % (fmt % mo[fld], fmt % mv2[fld], fmt % mv3[fld], fmt % mv4[fld], fmt % cv))
            out.append("<tr><td>%s</td><td class='num'>%s</td>%s</tr>" % (piece["short"], face, "".join(cells)))
    out.append("</tbody></table></div>")

    # 5b) 带间亮度差 / 肋条对比表
    out.append("<h3>相邻带亮度差：暗缝行 vs 亮行（m15 设计面）+ 屋面肋列对比</h3>")
    out.append("<div class='scroll'><table><thead><tr><th>件 / 面</th><th>类型</th><th>v4 亮行均值</th><th>v4 暗缝行均值</th>"
               "<th>v4 带间差 %</th><th>v3 带间差 %</th><th>原版 iron_block 参照</th></tr></thead><tbody>")
    for br in band_rows:
        p = piece_by_id[br["id"]]
        if br["kind"] == "band":
            ref = ("行均值 亮 %.1f / 缝 %.1f → <b>%.1f%%</b>；外框均值 %.1f vs 亮行 → %.1f%%（外框列 193 vs 230 = %.1f%%）"
                   % (iron["bright"], iron["seam"], iron["gap"], iron["frame"], iron["frame_gap"], iron["frame_core_gap"]))
            out.append("<tr><td>%s · %s</td><td class='num'>横向 4 行带</td><td class='num'>%.1f</td><td class='num'>%.1f</td>"
                       "<td class='num'><b>%.1f</b></td><td class='num'>%.1f</td><td>%s</td></tr>"
                       % (p["short"], br["key"], br["v4"]["bright"], br["v4"]["seam"], br["v4"]["gap"], br["v3"]["gap"], ref))
        else:
            r4, r3 = br["v4"], br["v3"]
            out.append("<tr><td>%s · %s</td><td class='num'>4px 肋列</td>"
                       "<td class='num' colspan='2'>v4 列均值 %s</td>"
                       "<td class='num'>col0→col3 <b>%.1f%%</b><br>高光段 +%.1f%%</td>"
                       "<td class='num'>col0→col3 %.1f%%<br>高光段 +%.1f%%</td>"
                       "<td>iron_block：高光行 +%.1f%%（核心 +%.1f%%）</td></tr>"
                       % (p["short"], br["key"], " / ".join("%.1f" % x for x in r4["cols"]),
                          r4["col0_col3"], r4["seg_gain"], r3["col0_col3"], r3["seg_gain"],
                          iron["hi_gain"], (iron["hi_core"] - iron["bright"]) / iron["bright"] * 100.0))
    out.append("</tbody></table></div>")

    # 5c) 色阶落差（色板级）
    out.append("<h3>色阶落差对照（色板级：v3 → v4 → iron_block）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th>色板</th><th>亮行 → 暗缝/暗列</th><th>高光 → 亮行</th><th>外框 e 相对亮行</th></tr></thead><tbody>")
    for r in step_tbl:
        if "band3" in r:
            out.append("<tr><td>%s</td><td class='num'>v3 %s → <b>%.1f%%</b>；v4 %s → <b>%.1f%%</b></td>"
                       "<td class='num'>v3 +%.1f%% → v4 <b>+%.1f%%</b></td>"
                       "<td class='num'>v3 低 %.1f%% → v4 <b>低 %.1f%%</b></td></tr>"
                       % (r["label"], r["mid3"], r["band3"], r["mid4"], r["band4"], r["hi3"], r["hi4"], r["e3"], r["e4"]))
        else:
            out.append("<tr><td>%s</td><td class='num'>肋 col0→col3：v3 %.1f%% → <b>%.1f%%</b></td>"
                       "<td class='num'>高光段：v3 +%.1f%% → <b>+%.1f%%</b></td>"
                       "<td class='num'>iron_block：内部行 暗 %.1f%%、高光核心 +%.1f%%、外框 低 %.1f%%</td></tr>"
                       % (r["label"], r["rib3"], r["rib4"], r["seg3"], r["seg4"], iron["gap"],
                          (iron["hi_core"] - iron["bright"]) / iron["bright"] * 100.0, iron["frame_core_gap"]))
    out.append("</tbody></table></div>")
    out.append("<div class='dimtxt' style='margin-top:6px'>注：带间亮度差 = 亮行（y%4∈{1,2}）与暗缝行（y%4==3）像素平均亮度之差 ÷ 亮行平均亮度，取 m15 设计面（无 mask 描边），"
               "屋面 side 跳过被结构线覆盖的 rows 10/12/13。原版 iron_block 实测：内部亮行 230.0 → 暗缝行 219.3（<b>4.7%</b>），高光核心 242（比亮行 +5.2%）；"
               "口径里的「~16%」对应 1px 外框列 193 对亮行 230（16.1%，外框均值 190.9 → 17.0%）。"
               "v4 的带间差 9.1% / 13.6% 正好落在「原版内部行 4.7%」与「原版外框 16–17%」之间；v3 是 29.7–42.7%，所以像木板缝。</div>")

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
    out.append("<div class='dimtxt' style='margin-top:6px'>注：自相关 = 亮度沿水平（x）/ 垂直（y）平移 4px 的 Pearson 相关；同色重复 = 平移 4px 后 RGB 完全相同的像素占比。"
               "v3 用固定 4px 周期拉丝带 / 4px 肋条把自相关拉高；v4 保留同一套周期，只把色阶间距压小（自相关略降属预期：色差变小 → 相关性略弱）。"
               "m00 含 mask 契约描边；m15 为无描边设计面。</div>")

    # ── 六、校验断言 ──────────────────────────────────────────────────────
    out.append("<h2>六、校验断言</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>贴图</b>：96 张新 mask 贴图（2 件 × 3 面 × 16 mask）全部 16×16；全通道 ≤238（实际最大通道 %d）；"
               "所有 mask 色数 4–6；16 mask 输出互不相同；所有 mask 孤立像素（4 邻全异）≤3 px（实际最大 %d px；12 个 m00 与 12 个 m15 全为 0；"
               "非零只出现在屋面 up 半连接 mask 的角上，肋条边缘列与 mask 描边线相接所致，同 v3）；1px 分量占比最大 %.1f%%（v4 的 m00/m15 全为 0）。</div>"
               "<div class='pr'><b>v4 新面（12 个 m00）断言</b>：色数 %d–%d（奶油 side/up 恰为 5 色，柜体全件无黄铜 b、色值全 R&gt;G&gt;B 暖黄）；"
               "lumStd %.1f–%.1f（目标 25–40）；亮度范围 %.0f–%.0f（目标约 90–140）；1px 占比 %.0f%%；邻差 %.1f–%.1f（≤25）；孤立像素 0 px；全通道 ≤238。</div>"
               "<div class='pr'><b>结构断言</b>：柜体 side 门缝 col11=e / 高光 col12=l、顶盖缝 col9=e 上下贯通 0..15；"
               "每 4 行拉丝带：亮行 l、暗缝行 m（只低 1 档）、高光行错位段 h（L=7/9/6/8 等）、右端 1 档 m；"
               "屋面 side row10=b / row12=l / row13=m 连续贯通；屋面 up 4px 肋固定列序（col0 h/H · col1 l/h · col2 m · col3 d）+ 2×2 错位高光段 + col15=d → col0=h/H 无缝；"
               "暗钢 down 暗缝行右端 1 档 k；全部逐像素断言通过。</div>"
               "<div class='pr'><b>带间亮度差断言</b>：v4 &lt; v3（全部拉丝带面）；奶油 side/up ≤12%%；屋面侧 ≤16%%；暗钢 ≤13%%；屋面 up 肋列对比与高光段对比均 &lt; v3；"
               "奶油色板 m/l/h 锁定旧值 #d3c8aa / #e7dcbd / #eee7c9 且无 b。</div>"
               "<div class='pr'><b>mask 契约 / 连纹 / 幂等</b>：12 面函数 × 16 mask 逐边断言通过（未连接边 e 描边 + h/l/d 高光暗线；连接边字面量原样；cont rows 按 x0/x1 到边）；"
               "柜体 2×2×2 / 屋面 4×1×4 出图 旧 / v3 / v4 三版，旧 vs v4 差异 %d / %d 像素，v3 vs v4 差异 %d / %d 像素；条文共边非整列 e 描边；"
               "只写本预览目录；连续两次运行全目录 SHA-256 一致；不改 src / 不动 trial1·trial2·trial3 目录与生成器 / 不构建 / 不部署 / 不 commit。</div>"
               "</div>" % (
                   max_ch_all, max_iso_all, max_one_all,
                   min(m["colors"] for m in nm), max(m["colors"] for m in nm),
                   vr[0], vr[1], vrr[0], vrr[1],
                   max(m["one_px"] for m in nm),
                   min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   conn_result["v4_cabinet"]["diff_old"], conn_result["v4_roof_graphite"]["diff_old"],
                   conn_result["v4_cabinet"]["diff_v3"], conn_result["v4_roof_graphite"]["diff_v3"]))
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
