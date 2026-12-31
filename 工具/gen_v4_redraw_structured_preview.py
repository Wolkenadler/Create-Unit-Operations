#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_redraw_structured_preview.py —— 第四代「贴图重画试验 3 · 规律版」（2 件：v4_cabinet / v4_roof_graphite）。

用户口径（2026-12-26 第三版定稿）：
  · v2 随机杂色簇「毫无规律」→ v3 换成**有规律的纹元/周期排布**：
      - 学习原版 iron_block.png：1px 深外框 + 内部横向 4 行一周期 [高光行 / 亮行 / 亮行 / 暗缝行]，
        高光行有**错位的横向高光段**（左 5–8 列，各行起点不同）→ 斜向金属反光；行右端降 1 档（左亮右暗）。
      - 学习原版 stone.png：色少才干净（4 档：主色≈45% / 次暗≈28% / 亮≈20% / 最暗≈6%，低对比团块）；
        奶油/暗钢定 4–5 档，石墨金属定 5–7 档（含 e 与黄铜 b）。
      - 学习 Create industrial_iron_block / andesite_casing：清晰框（mask 契约管）/ 面板分区 + 极低振幅颗粒；
        本版用「刷纹带」代替随机簇。
  · v4_cabinet（奶油柜体）：完全去掉黄色/黄铜（无把手、无铭牌、无 b）。
      side：奶油横向 4 行拉丝带（高光行 h 错位段 + 亮行 l + 暗缝行 d，右端 m 渐暗）+ 偏侧门缝 col11=e / col12=l（贯通 0..15）。
      up：同款拉丝带 + col9=e 连续细缝。
      down：暗钢横向 4 行拉丝带（无螺栓点）。
  · v4_roof_graphite（石墨屋面）：
      up：压型肋 4px 周期（固定列序：亮带 col0 h/H · 肋面 col1 l/h、col2 m · 暗带 col3 d）；
          肋面内沿 z 方向 2×2 错位高光段（每 4 行 2 行亮，相邻肋错开 2 行），跨块无缝（col15 d → col0 h/H）。
      side：石墨横向 4 行拉丝带 + 连续黄铜压条 row10=b + 钢线 row12=l / row13=d（沿用旧行位，贯通 0..15）。
      down：暗钢横向 4 行拉丝带（同柜体）。
  · 连纹 mask 契约同前：face(mask) mask 0..15；bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15；
      未连接边 = 1px 深描边（0..15 满画）+ 1px 高光/暗线；连接边无描边无高光；跨块结构行按 x0..x1 到边；
      mask==0 = 孤立基础面；16 个 mask 互不相同。

只写新预览目录（不改 src / 不动 trial1·trial2 目录与生成器 / 不构建 / 不部署 / 不 commit / 不写记忆）：
  预览/第四代-贴图重画试验3-规律-20261226/
    index.html
    _tex/new_<short>_<side|up|down>_mNN.png      （2 件 × 3 面 × 16 mask = 96 张，16×16）
    _views/conn_<short>_{old,new}.png            （旧连纹 vs v3 连纹）
    _views/strip_<short>_<side|up>_{old,new}.png （2×1 共边条文）
    _create/*.png                                 （Create 参照：4 张 16×16 + 3 张 connected 图集）
    _vanilla/*.png                                （原版 stone / grass_block_top / iron_block）
  对比用 v2 图只读自 预览/第四代-贴图重画试验2-低噪-20261226/_tex/new_*_m00.png；旧图只读自 src。

跑法：python 工具/gen_v4_redraw_structured_preview.py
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

import gen_v4_parts_v2 as PV2          # noqa: E402
import gen_v4_machines_preview as M    # noqa: E402
import machine_render as R             # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-贴图重画试验3-规律-20261226")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")
CREATEDIR = os.path.join(OUT, "_create")
VANILLADIR = os.path.join(OUT, "_vanilla")
PREV2 = os.path.join(ROOT, "预览", "第四代-贴图重画试验2-低噪-20261226")
PREV2_TEX = os.path.join(PREV2, "_tex")
SRC_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
VANILLA_JAR = os.path.join(ROOT, "build", "moddev", "artifacts",
                           "neoforge-21.1.250-client-extra-aka-minecraft-resources.jar")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
BG = (24, 26, 30)

# ═══════════════════════════════════════════════════════════════════════════
# 色板（同族相近色阶；暗部偏冷、亮部偏暖；亮部 ≤238）
#   奶油 5 档（e/d/m/l/h，无黄铜）；暗钢 5 档（e/d/m/l/h）；石墨金属 7 档（e/d/m/l/h/H + 黄铜 b）
# ═══════════════════════════════════════════════════════════════════════════
PAL_CREAM = {
    "e": "#5e5357",   # 深描边 / 门缝：冷紫棕
    "d": "#8f7c65",   # 暗缝行 / 暗部（暖棕）
    "m": "#bda985",   # 中调（右端渐暗 / 主色）
    "l": "#d5bf98",   # 亮行（主色）
    "h": "#e9d4a8",   # 高光行（暖奶油；最大通道 233）
}
PAL_GRAPHITE = {
    "e": "#1e222a",   # 深描边：冷蓝黑
    "d": "#343b46",   # 暗带 / 暗缝行
    "m": "#4a5360",   # 中调
    "l": "#65707e",   # 亮行 / 肋面
    "h": "#87919e",   # 高光行 / 肋亮带
    "H": "#b0b6b6",   # 最亮（错位高光段核心，偏暖钢亮）
    "b": "#b9833a",   # 黄铜压条（仅屋面檐口 row10；柜体没有）
}
PAL_DARK = {
    "e": "#171a20",
    "d": "#363d48",   # 暗缝行
    "m": "#4b5461",   # 中调（右端渐暗）
    "l": "#626e7c",   # 亮行
    "h": "#8c98a7",   # 高光行
}
ROLE_NAMES = {"e": "深描边", "d": "暗部/暗缝", "m": "中调", "l": "亮部", "h": "高光", "H": "最亮", "b": "黄铜"}
PALETTES = {"PAL_CREAM": PAL_CREAM, "PAL_GRAPHITE": PAL_GRAPHITE, "PAL_DARK": PAL_DARK}
SWATCH_ORDER = ("e", "d", "m", "l", "h", "H", "b")


# ═══════════════════════════════════════════════════════════════════════════
# v3 有序纹元构造（无随机；全部由固定周期表生成 16×16 字符画）
# ═══════════════════════════════════════════════════════════════════════════

def brushed_bands(Ls, bound, seam=None):
    """iron_block 式横向 4 行拉丝带：
       y%4==0 高光行：x < Ls[y//4] → h（错位高光段），其余 x<bound → l，右端 x>=bound → m（右端渐暗）
       y%4 in (1,2) 亮行：x<bound → l，右端 m
       y%4==3 暗缝行：整行 d
       seam = [(x, char), ...] 叠加门缝 / 细缝（连续竖线）。"""
    g = [["l"] * 16 for _ in range(16)]
    for y in range(16):
        t = y % 4
        if t == 0:
            L = Ls[y // 4]
            for x in range(16):
                g[y][x] = "h" if x < L else ("l" if x < bound else "m")
        elif t in (1, 2):
            for x in range(16):
                g[y][x] = "l" if x < bound else "m"
        else:
            for x in range(16):
                g[y][x] = "d"
    for (sx, sch) in (seam or []):
        for y in range(16):
            g[y][sx] = sch
    return ["".join(r) for r in g]


# ── 柜体 side：奶油横向 4 行拉丝带 + 门缝 col11=e / 高光 col12=l（贯通 0..15）──
CABINET_SIDE = brushed_bands((7, 9, 6, 8), 12, seam=[(11, "e"), (12, "l")])
# ── 柜体 up：奶油横向 4 行拉丝带 + col9=e 细缝（贯通 0..15）──────────────────
CABINET_UP = brushed_bands((8, 6, 9, 7), 12, seam=[(9, "e")])
# ── 暗钢底（两件共用）：横向 4 行拉丝带（右端 11 列起渐暗）───────────────────
DARK_DOWN = brushed_bands((5, 7, 6, 4), 11)


def make_roof_up():
    """屋面顶：压型肋 4px 周期（固定列序）+ 沿 z 的 2×2 错位高光段。
       列序：col0 = h（高光段时 H）· col1 = l（高光段时 h）· col2 = m · col3 = d。
       高光段：每 4 行亮 2 行，第 r 条肋整体错开 2*r 行（相邻肋错开 2 行）：
           ((y + 2*r) % 4) < 2  → col0/col1 各升 1 档。
       周期：x 8px（两肋）| 16，y 4 | 16 → 四边跨块无缝（col15=d → 下一块 col0=h/H）。"""
    shade = ["d", "m", "l", "h", "H"]      # 0..4
    base = [3, 2, 1, 0]                    # h, l, m, d
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            r, c = x // 4, x % 4
            lvl = base[c]
            if c in (0, 1) and ((y + 2 * r) % 4) < 2:
                lvl = min(4, lvl + 1)
            g[y][x] = shade[lvl]
    return ["".join(r) for r in g]


ROOF_UP = make_roof_up()
# ── 屋面檐口 side：石墨横向 4 行拉丝带 + 黄铜压条 row10 + 钢线 row12=l / row13=d ──
ROOF_SIDE = brushed_bands((6, 8, 5, 7), 11)
ROOF_SIDE = [list(r) for r in ROOF_SIDE]
for x in range(16):
    ROOF_SIDE[10][x] = "b"      # 连续黄铜压条（旧行位）
    ROOF_SIDE[12][x] = "l"      # 钢线亮线（旧行位）
    ROOF_SIDE[13][x] = "d"      # 钢线暗线（旧行位）
ROOF_SIDE = ["".join(r) for r in ROOF_SIDE]


# 每件：blockid / short / 中文 / 主色板 / 三面定义
#   face spec = {"art", "pal", "cont_rows", "seam_cols"（结构竖线检查）, "desc"}
PIECES = [
    {
        "id": "v4_cabinet", "short": "cabinet", "zh": "奶油柜体", "pid": "cabinet", "fin": None,
        "main": "PAL_CREAM", "aux": "PAL_DARK",
        "side": {"art": CABINET_SIDE, "pal": "PAL_CREAM", "cont_rows": (),
                 "desc": "奶油横向 4 行拉丝带（高光行 h 错位段 L=7/9/6/8 → 亮行 l ×2 → 暗缝行 d；右 4 列渐变 m）"
                         " + 偏侧门缝 col11=e / col12=l（连续贯通 0..15）；完全无黄铜。"},
        "up": {"art": CABINET_UP, "pal": "PAL_CREAM", "cont_rows": (),
               "desc": "奶油横向 4 行拉丝带（错位段 L=8/6/9/7）+ col9=e 连续细缝。"},
        "down": {"art": DARK_DOWN, "pal": "PAL_DARK", "cont_rows": (),
                 "desc": "暗钢横向 4 行拉丝带（错位高光段 L=5/7/6/4 + 亮行 l + 暗缝行 d；右端渐暗 m），无螺栓点。"},
        "summary": "奶油搪瓷柜体（v3 有序版 · 全去黄）：side = iron_block 式横向 4 行拉丝带 + 偏侧门缝（e/l 连续）；up = 同款拉丝带 + col9 细缝；"
                   "down = 暗钢横向 4 行拉丝带。零黄铜、零随机簇。",
    },
    {
        "id": "v4_roof_graphite", "short": "roof_graphite", "zh": "石墨屋面盖", "pid": "roof", "fin": "graphite",
        "main": "PAL_GRAPHITE", "aux": "PAL_DARK",
        "side": {"art": ROOF_SIDE, "pal": "PAL_GRAPHITE", "cont_rows": (10, 12, 13),
                 "desc": "石墨横向 4 行拉丝带（错位高光段 H/h + 亮行 l + 暗缝行 d）+ 连续黄铜压条 row10=b（1px）+ 钢线 row12=l / row13=d；"
                         "rows 10/12/13 按 x0..x1 到边（沿用旧行位）。"},
        "up": {"art": ROOF_UP, "pal": "PAL_GRAPHITE", "cont_rows": (),
               "desc": "压型肋 4px 周期（固定列序 col0 h/H · col1 l/h · col2 m · col3 d）+ 沿 z 的 2×2 错位高光段（每 4 行 2 行亮，肋间错开 2 行）；"
                       "col15=d → 下一块 col0=h/H，跨块无缝。"},
        "down": {"art": DARK_DOWN, "pal": "PAL_DARK", "cont_rows": (),
                 "desc": "暗钢横向 4 行拉丝带（同柜体），无螺栓点。"},
        "summary": "石墨压型钢板屋面（v3 有序版）：up = 4px 肋条 + 错位高光段；side = 横向 4 行拉丝带 + 黄铜压条 row10 + 钢线 row12/13；down = 暗钢拉丝带。",
    },
]


# ═══════════════════════════════════════════════════════════════════════════
# 工具
# ═══════════════════════════════════════════════════════════════════════════
def hex_rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def rgb_hex(rgb):
    return "#%02x%02x%02x" % (int(rgb[0]), int(rgb[1]), int(rgb[2]))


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


def check_palette(name, pal, need):
    assert set(pal) == set(need), (name, sorted(pal))
    for k, v in pal.items():
        assert len(v) == 7 and v[0] == "#", (name, k, v)
        assert max(hex_rgb(v)) <= MAXLUM, "%s[%s] 亮部 > %d" % (name, k, MAXLUM)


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


def validate_structure(name, spec):
    art = spec["art"]
    pid, key = name.split("/")
    # 通用：4 行拉丝带节奏（未叠结构线的列）
    if pid == "v4_cabinet" and key == "side":
        assert all(art[y][11] == "e" for y in range(16)), "门缝 col11 不连续"
        assert all(art[y][12] == "l" for y in range(16)), "高光 col12 不连续"
        assert "b" not in "".join(art), "柜体 side 不允许出现黄铜 b"
        for y in range(16):
            if y % 4 == 3:
                assert all(art[y][x] == "d" for x in range(16) if x not in (11, 12)), (name, y, "暗缝行")
            else:
                assert all(art[y][x] in "lhm" for x in range(16) if x not in (11, 12)), (name, y)
    if pid == "v4_cabinet" and key == "up":
        assert all(art[y][9] == "e" for y in range(16)), "顶盖缝 col9 不连续"
        assert "b" not in "".join(art), "柜体 up 不允许出现黄铜 b"
    if pid == "v4_cabinet" and key == "down":
        assert "b" not in "".join(art), "柜体 down 不允许出现黄铜 b"
    if key == "down":
        for y in range(16):
            if y % 4 == 3:
                assert all(art[y][x] == "d" for x in range(16)), (name, y, "暗缝行")
    if pid == "v4_roof_graphite" and key == "side":
        assert all(art[10][x] == "b" for x in range(16)), "黄铜压条 row10 不连续"
        assert all(art[12][x] == "l" for x in range(16)), "钢线 row12 不连续"
        assert all(art[13][x] == "d" for x in range(16)), "钢线 row13 不连续"
        for y in range(16):
            if y in (10, 11, 12, 13):
                continue
            if y % 4 == 3:
                assert all(art[y][x] == "d" for x in range(16)), (name, y, "暗缝行")
    if pid == "v4_roof_graphite" and key == "up":
        cry = set("hH"); face = set("lh"); pan = set("m"); dark = set("d")
        for y in range(16):
            for x in range(16):
                ch = art[y][x]
                c = x % 4
                if c == 0:
                    assert ch in cry, (name, x, y, ch)
                elif c == 1:
                    assert ch in face, (name, x, y, ch)
                elif c == 2:
                    assert ch in pan, (name, x, y, ch)
                else:
                    assert ch in dark, (name, x, y, ch)
            assert art[y][15] == "d" and art[y][0] in cry, (name, "rib seam", y)
        # 沿 z 的错位高光段：col0/col1 每 4 行亮 2 行，肋 r 错开 2*r
        for y in range(16):
            for x in range(16):
                r, c = x // 4, x % 4
                if c in (0, 1) and ((y + 2 * r) % 4) < 2:
                    assert art[y][x] in ("H", "h"), (name, x, y, "highlight seg")
                elif c in (0, 1):
                    assert art[y][x] in ("h", "l"), (name, x, y, "base")


# ── mask 契约（与 trial1/2 完全同一套）─────────────────────────────────────
def border_mask(g, pal, mask):
    if not (mask & 1):          # 上
        for x in range(16):
            g[0][x] = pal["e"]
        for x in range(1, 15):
            g[1][x] = pal["h"]
    if not (mask & 2):          # 下
        for x in range(16):
            g[15][x] = pal["e"]
        for x in range(1, 15):
            g[14][x] = pal["d"]
    if not (mask & 4):          # 左
        for y in range(16):
            g[y][0] = pal["e"]
        for y in range(1, 15):
            g[y][1] = pal["l"]
    if not (mask & 8):          # 右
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


def validate_mask_contract(name, art, pal, face, cont_rows=(), max_colors=7):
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
# 旧贴图 / v2 图 / 旧连纹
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
# 指标：色数 / 亮度 / 1px 占比 / 邻差 / 周期性（自相关 + 同色重复率）
# ═══════════════════════════════════════════════════════════════════════════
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


def render_conn_scene(sx, sy, sz, grid_fn, az=45.0, el=26.0, W=560):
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
                g = grid_fn(face, mask)
                cache[key] = len(texs)
                texs.append(R.to_tex(grid_to_im(g)))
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


def img_b64(im, fmt="PNG", **kw):
    buf = io.BytesIO()
    im.save(buf, format=fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def swatches(pal, pal_name):
    n = sum(1 for k in SWATCH_ORDER if k in pal)
    out = ["<div class='pal'><div class='palname'>%s（%d 色）</div><div class='sw'>" % (pal_name, n)]
    for k in SWATCH_ORDER:
        if k not in pal:
            continue
        v = pal[k]
        lum = 0.2126 * int(v[1:3], 16) + 0.7152 * int(v[3:5], 16) + 0.0722 * int(v[5:7], 16)
        out.append("<div class='c'><div class='chip' style='background:%s'></div>"
                   "<div class='rl'><b>%s</b> %s</div><div class='hx'>%s · L%d</div></div>"
                   % (v, k, ROLE_NAMES.get(k, k), v, round(lum)))
    out.append("</div></div>")
    return "".join(out)


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    os.makedirs(OUT, exist_ok=True)
    for d in (TEXDIR, VIEWDIR, CREATEDIR, VANNILLADIR if False else VANILLADIR):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # 1) 色板 / 字符画 / 结构 / mask 契约校验
    check_palette("PAL_CREAM", PAL_CREAM, ("e", "d", "m", "l", "h"))
    check_palette("PAL_GRAPHITE", PAL_GRAPHITE, ("e", "d", "m", "l", "h", "H", "b"))
    check_palette("PAL_DARK", PAL_DARK, ("e", "d", "m", "l", "h"))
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
    print("v3 art / structure / mask-contract OK (cabinet brass-free)")

    # 2) 新贴图 mask 0..15 → _tex/new_<short>_<side|up|down>_mNN.png（96 张）
    new_mask_imgs, mask_files = {}, []
    for piece in PIECES:
        for key in ("side", "up", "down"):
            for mask in range(16):
                g = piece["_fn"][key](mask)
                im = grid_to_im(g)
                assert im.size == (16, 16)
                fn = "new_%s_%s_m%02d.png" % (piece["short"], key, mask)
                im.save(os.path.join(TEXDIR, fn), format="PNG")
                mask_files.append(fn)
                new_mask_imgs[(piece["id"], key, mask)] = im
            hs = {new_mask_imgs[(piece["id"], key, m)].tobytes() for m in range(16)}
            assert len(hs) == 16, (piece["id"], key, "mask 变体有重复")
            # 全 mask 断言：16×16、≤238、4–7 色、孤立像素 ≤ 3
            for m in range(16):
                mm = all_metrics(new_mask_imgs[(piece["id"], key, m)])
                assert mm["max"] <= MAXLUM and 4 <= mm["colors"] <= 7, (piece["id"], key, m, mm["colors"], mm["max"])
                assert mm["iso_n"] <= 3, (piece["id"], key, m, "iso", mm["iso_n"])
    assert len(mask_files) == 96
    print("saved mask textures:", len(mask_files), "| all masks 16x16 / <=238 / 4-7 colors / iso<=3 OK")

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

    # 4) 三版对照：旧（src）/ v2（随机簇）/ v3（有序）；指标 + 断言
    metrics, comp_b64 = {}, {}
    for piece in PIECES:
        for face in FACES:
            key = face if face in ("up", "down") else "side"
            im_old = old_base_img(piece, face)
            im_v2 = prev2_img(piece, face)
            im_v3 = grid_to_im(piece["_fn"][key](0))
            m_old, m_v2, m_v3 = all_metrics(im_old), all_metrics(im_v2), all_metrics(im_v3)
            metrics[(piece["id"], face)] = {"old": m_old, "v2": m_v2, "v3": m_v3}
            # ── v3 新面（m00）断言 ──
            assert im_v3.size == (16, 16)
            assert m_v3["max"] <= MAXLUM, (piece["id"], face, "max", m_v3["max"])
            assert 4 <= m_v3["colors"] <= 7, (piece["id"], face, "colors", m_v3["colors"])
            assert 25.0 <= m_v3["std"] <= 50.0, (piece["id"], face, "lumStd", m_v3["std"])
            assert 100.0 <= m_v3["range"] <= 170.0, (piece["id"], face, "range", m_v3["range"])
            assert m_v3["iso_n"] <= 3, (piece["id"], face, "iso", m_v3["iso_n"])
            assert m_v3["adj"] <= 30.0, (piece["id"], face, "adj", m_v3["adj"])
            if piece["id"] == "v4_cabinet":
                assert m_v3["colors"] <= 5, (piece["id"], face, "cabinet colors", m_v3["colors"])
            comp_b64[(piece["id"], face)] = {
                "old": img_b64(upscale(im_old, 8)),
                "v2": img_b64(upscale(im_v2, 8)),
                "v3": img_b64(upscale(im_v3, 8)),
                "v3_sim": img_b64(upscale(dim_sim(im_v3), 8)),
                "m15": img_b64(upscale(new_mask_imgs[(piece["id"], key, 15)], 8)),
            }
    for piece in PIECES:
        for key in ("side", "up", "down"):
            print("%-16s %-4s art colors=%d cont_rows=%s" % (piece["short"], key,
                                                              len(set("".join(piece[key]["art"]))), piece[key]["cont_rows"]))

    ref_b64 = {("vanilla/" + k): img_b64(upscale(v, 8)) for k, v in vanilla_imgs.items()}
    ref_b64.update({("create/" + k): img_b64(upscale(v, 8)) for k, v in create_imgs.items()})
    conn_b64 = {k: img_b64(v) for k, v in create_conn.items()}

    # 5) 连纹演示（旧连纹 vs v3 连纹）+ 条文
    SCENES = [("v4_cabinet", "柜体 2×2×2", 2, 2, 2),
              ("v4_roof_graphite", "屋面 4×1×4", 4, 1, 4)]
    piece_by_id = {p["id"]: p for p in PIECES}
    conn_result = {}
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        old_fn = lambda face, mask, p=piece: old_conn_grid(p["pid"], p["fin"], face, mask)
        new_fn = lambda face, mask, p=piece: new_face_grid(p, face, mask)
        im_old = render_conn_scene(sx, sy, sz, old_fn, az=45.0, el=26.0, W=560)
        im_new = render_conn_scene(sx, sy, sz, new_fn, az=45.0, el=26.0, W=560)
        im_old.save(os.path.join(VIEWDIR, "conn_%s_old.png" % piece["short"]))
        im_new.save(os.path.join(VIEWDIR, "conn_%s_new.png" % piece["short"]))
        a = np.asarray(im_old.convert("RGB"), dtype=np.int16)
        b = np.asarray(im_new.convert("RGB"), dtype=np.int16)
        diff = int((np.abs(a - b).max(axis=2) > 8).sum())
        assert diff > 500, (pid_block, "旧连纹 vs 新连纹差异太小", diff)
        strips = {}
        faces_strip = [("side", "north")]
        if pid_block == "v4_roof_graphite":
            faces_strip.append(("up", "up"))
        for skey, face in faces_strip:
            s_old = strip_img(old_conn_grid(piece["pid"], piece["fin"], face, 8),
                              old_conn_grid(piece["pid"], piece["fin"], face, 4))
            s_new = strip_img(new_face_grid(piece, face, 8), new_face_grid(piece, face, 4))
            s_old.save(os.path.join(VIEWDIR, "strip_%s_%s_old.png" % (piece["short"], skey)))
            s_new.save(os.path.join(VIEWDIR, "strip_%s_%s_new.png" % (piece["short"], skey)))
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
                for rr in (10, 12, 13):
                    assert len(set(gL[rr][1:15]) | set(gR[rr][1:15])) == 1, "屋面檐口结构行不连续"
            strips[skey] = {"old": img_b64(s_old), "new": img_b64(s_new)}
        conn_result[pid_block] = {"label": label, "diff": diff,
                                  "old": img_b64(im_old), "new": img_b64(im_new), "strips": strips}
        print("conn %-16s diff=%d px" % (piece["short"], diff))

    # 6) 汇总（每件 6 面平均）
    piece_summary = {}
    for piece in PIECES:
        fs = [metrics[(piece["id"], f)] for f in FACES]
        avg = {}
        for tag in ("old", "v2", "v3"):
            avg[tag] = {fld: sum(x[tag][fld] for x in fs) / 6.0
                        for fld in ("colors", "std", "range", "one_px", "adj", "iso_n",
                                    "ac_x4", "ac_y4", "rep_x4", "rep_y4", "lr")}
        piece_summary[piece["id"]] = avg
        print("%-16s col %.1f/%.1f/%.1f | std %.1f/%.1f/%.1f | 1px %.0f/%.0f/%.0f%% | adj %.1f/%.1f/%.1f | ac x4 %+.2f/%+.2f/%+.2f y4 %+.2f/%+.2f/%+.2f | rep x4 %.0f/%.0f/%.0f y4 %.0f/%.0f/%.0f | LR %.0f/%.0f/%.0f%%"
              % (piece["short"],
                 avg["old"]["colors"], avg["v2"]["colors"], avg["v3"]["colors"],
                 avg["old"]["std"], avg["v2"]["std"], avg["v3"]["std"],
                 avg["old"]["one_px"], avg["v2"]["one_px"], avg["v3"]["one_px"],
                 avg["old"]["adj"], avg["v2"]["adj"], avg["v3"]["adj"],
                 avg["old"]["ac_x4"], avg["v2"]["ac_x4"], avg["v3"]["ac_x4"],
                 avg["old"]["ac_y4"], avg["v2"]["ac_y4"], avg["v3"]["ac_y4"],
                 avg["old"]["rep_x4"], avg["v2"]["rep_x4"], avg["v3"]["rep_x4"],
                 avg["old"]["rep_y4"], avg["v2"]["rep_y4"], avg["v3"]["rep_y4"],
                 avg["old"]["lr"] * 100, avg["v2"]["lr"] * 100, avg["v3"]["lr"] * 100))

    # v3 设计面 m15 周期指标（证明规律性；m00 带 mask 描边）
    m15_metrics = [all_metrics(new_mask_imgs[(p["id"], k, 15)]) for p in PIECES for k in ("side", "up", "down")]
    m15_acx = (min(x["ac_x4"] for x in m15_metrics), max(x["ac_x4"] for x in m15_metrics))
    m15_acy = (min(x["ac_y4"] for x in m15_metrics), max(x["ac_y4"] for x in m15_metrics))
    m15_rep = (min(x["rep_y4"] for x in m15_metrics), max(x["rep_y4"] for x in m15_metrics))
    m15_std = (min(x["std"] for x in m15_metrics), max(x["std"] for x in m15_metrics))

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
.sw{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}
.sw .c{text-align:center}
.sw .chip{height:30px;border-radius:5px;border:1px solid #0006}
.sw .rl{font-size:11px;color:var(--tx);margin-top:3px;line-height:1.3}
.sw .hx{font-size:10px;color:var(--dim);font-family:Consolas,monospace}
.facegrid{display:grid;grid-template-columns:70px repeat(5,1fr);gap:8px;align-items:center;padding:4px 0}
.facegrid .fh{font-family:Consolas,monospace;font-size:12px;color:var(--dim)}
.facegrid img{width:100%;max-width:128px;image-rendering:pixelated;display:block;border-radius:4px;background:#16181d;border:1px solid var(--line);margin:0 auto}
.facegrid .cl{font-size:11px;color:var(--dim);text-align:center;margin-bottom:2px}
.refs{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:10px}
.refs .r{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.refs img{width:100%;max-width:128px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px;background:#16181d;border:1px solid var(--line)}
.refs .lab{font-size:11px;color:var(--dim);margin-bottom:4px}
.refs .st{font-size:10px;color:var(--dim);font-family:Consolas,monospace;margin-top:4px;line-height:1.4}
.connpair{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px 14px}
.connpair .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.connpair img{width:100%;display:block;border-radius:6px;background:#16181d}
.connpair .lab{font-size:12px;color:var(--dim);margin-bottom:5px}
.strips{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:0 14px 12px}
.strips .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.strips img{width:100%;max-width:460px;image-rendering:pixelated;display:block;border-radius:4px;background:#16181d}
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
.maskgrid{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;margin-top:6px}
.maskgrid .m{background:#14171c;border:1px solid var(--line);border-radius:6px;padding:4px;text-align:center}
.maskgrid img{width:100%;max-width:72px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:3px}
.maskgrid .lab{font-family:Consolas,monospace;font-size:10px;color:var(--dim);margin-top:2px}
details{background:#14171c;border:1px solid var(--line);border-radius:8px;margin:8px 14px 12px;padding:8px 12px}
summary{cursor:pointer;font-size:13px;color:var(--dim)}
@media(max-width:1100px){.facegrid{grid-template-columns:60px repeat(5,1fr)}.connpair,.strips{grid-template-columns:1fr}.grid3{grid-template-columns:1fr}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 贴图重画试验 3 · 规律版</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 贴图重画试验 3（规律版 · iron_block 式拉丝 / 压型肋）</h1>"
               "<div class='sub'>2026-12-26 · 2 件：v4_cabinet 奶油柜体 / v4_roof_graphite 石墨屋面 · "
               "按原版 stone（色少/低对比）· iron_block（横向 4 行拉丝带 + 错位高光段 + 右端渐暗）· Create industrial_iron / andesite_casing 规则重画 · "
               "v4_cabinet 完全去掉黄铜 / 黄色 · 连纹 mask 契约 · 只读预览（未动 src / 未构建）</div></div></header>")
    out.append("<div class='wrap'>")

    # ── 一、口径 ──────────────────────────────────────────────────────────
    out.append("<h2>一、口径：v3 相对 v2 改了什么（随机簇 → 有序纹元/周期排布；柜体全去黄）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>v2 → v3</b>：v2 的随机 mottle 簇「毫无规律」→ v3 换成固定周期的纹元排布："
               "横向 4 行周期拉丝带（高光行 / 亮行 ×2 / 暗缝行）+ 高光行内的错位横向高光段 + 行右端降 1 档；"
               "屋面压型肋内用沿 z 的 2×2 错位高光段代替随机斑块。<b>v4_cabinet 全部去黄</b>：没有把手、铭牌、任何 b 色（v2 的 3×4 黄色块已删除）。</div>"
               "<div class='pr'><b>学原版 stone.png</b>：干净的关键是<b>色少</b>（原版 4 灰：#7f 46% / #74 28% / #8f 20% / #68 7%，lum 103–143，lumStd 11）。"
               "本版奶油 5 档（e/d/m/l/h）、暗钢 5 档、石墨金属 7 档（e/d/m/l/h/H + 黄铜 b），均为同族相近色阶（暗部偏冷、亮部偏暖）。</div>"
               "<div class='pr'><b>学原版 iron_block.png</b>：1px 深外框（未连接边由 mask 描边契约画）+ 内部横向 4 行周期 "
               "[高光行 / 亮行 / 亮行 / 暗缝行]；高光行有<b>错位横向高光段</b>（左 5–9 列，各行长度不同 → 斜向反光）；"
               "每行右端比左端暗 1 档（左亮右暗）。生成器对每一面逐像素断言该结构。</div>"
               "<div class='pr'><b>学 Create industrial_iron_block / andesite_casing</b>：industrial_iron = 深外框 + 横向拉丝 + 左右渐变（对应柜体/檐口/暗钢底）；"
               "andesite_casing = 清晰框 + 分区面板 + 极低振幅颗粒（本版用刷纹带代替颗粒）。参照栏并列展示原版与 Create。</div>"
               "<div class='pr'><b>柜体 side</b>：奶油横向 4 行拉丝带（高光段 L=7/9/6/8 + 亮行 l + 暗缝 d + 右端 m）+ 偏侧门缝 col11=e / 高光 col12=l（贯通 0..15）；"
               "<b>up</b>：同款拉丝带（L=8/6/9/7）+ col9=e 细缝；<b>down</b>：暗钢拉丝带（L=5/7/6/4），无螺栓点。</div>"
               "<div class='pr'><b>屋面 up</b>：压型肋 4px 周期（固定列序 col0 h/H · col1 l/h · col2 m · col3 d）+ 每 4 行亮 2 行的 2×2 错位高光段（第 r 条肋错开 2r 行）；"
               "跨块无缝（col15=d → 下一块 col0=h/H，x 周期 8 | 16、y 周期 4 | 16）。</div>"
               "<div class='pr'><b>屋面 side</b>：石墨横向 4 行拉丝带 + 连续黄铜压条 row10=b（1px，沿用旧行位；屋顶檐口设计的一部分，保留黄铜）"
               "+ 钢线 row12=l / row13=d（贯通 0..15）；rows 10/12/13 按 x0..x1 跨块延续。</div>"
               "<div class='pr'><b>mask 契约（照旧）</b>：<code>face(mask)</code> bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15；"
               "未连接边 = 1px 深描边（0..15 满画）+ 1px 高光/暗线（端点 <code>x0=0 if mask&amp;4 else 1</code> 等）；连接边无描边无高光；"
               "<code>mask==0</code> = 孤立基础面；16 个 mask 互不相同（<code>_tex/new_&lt;short&gt;_&lt;side|up|down&gt;_mNN.png</code>，96 张）。</div>"
               "</div>")
    out.append("<h3>色板（同族相近色阶；奶油 5 色 / 暗钢 5 色 / 石墨金属 7 色含黄铜 b）</h3><div class='grid3'>")
    out.append(swatches(PAL_CREAM, "PAL_CREAM（v4_cabinet 主色板 · 无黄铜）"))
    out.append(swatches(PAL_GRAPHITE, "PAL_GRAPHITE（v4_roof_graphite 主色板）"))
    out.append(swatches(PAL_DARK, "PAL_DARK（辅色板：两件底面暗钢）"))
    out.append("</div>")

    # ── 二、参照栏 ────────────────────────────────────────────────────────
    out.append("<h2>二、参照栏（原版 stone / grass_block_top / iron_block + Create casing）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>原版来源</b>：<code>build/moddev/artifacts/neoforge-21.1.250-client-extra-aka-minecraft-resources.jar</code> → "
               "<code>stone.png</code> / <code>grass_block_top.png</code> / <code>iron_block.png</code>（16×16，8×）。</div>"
               "<div class='pr'><b>Create 来源</b>：根目录 <code>[机械动力] create-1.21.1-6.0.10.jar</code> → "
               "<code>andesite_casing / brass_casing / copper_casing / industrial_iron_block</code>（16×16）+ "
               "<code>*_casing_connected</code> 128×128 图集（仅展示）。</div>"
               "<div class='pr'><b>怎么读参照</b>：iron_block 是 v3 的「规律」模板（横向 4 行拉丝 + 错位高光段 + 右暗）；"
               "stone 是「色少」模板（4 档低对比）；industrial_iron_block 是 Create 的横向拉丝钢；andesite_casing 是框/面板分区 + 极低颗粒。</div>"
               "</div>")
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
    out.append("<h2>三、逐件六面：旧(src) / v2 随机簇 / v3 有序 / 暗光模拟 / m15 设计面（8×）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>旧</b> = 当前 src 的 <code>v4_&lt;...&gt;_&lt;face&gt;.png</code>；"
               "<b>v2 随机簇</b> = <code>预览/第四代-贴图重画试验2-低噪-20261226/_tex/new_&lt;short&gt;_&lt;side|up|down&gt;_m00.png</code>；"
               "<b>v3 有序</b> = 本脚本 <code>face(mask=0)</code>（孤立基础面）。</div>"
               "<div class='pr'><b>暗光模拟（v3）</b>：亮度 ×0.4 + 冷色偏移（+2,+4,+8）。</div>"
               "<div class='pr'><b>m15 设计面</b>：四面全连（无 mask 描边）的字面量外观，最接近实际连纹后的房间观感；m00 多出的外圈描边/高光由 mask 契约产生。</div>"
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
                   "<div class='cl'>v2 · 随机簇（8×）</div>"
                   "<div class='cl'>v3 · 有序（8×）</div>"
                   "<div class='cl'>v3 · 暗光模拟</div>"
                   "<div class='cl'>v3 · 设计面 m15（无描边）</div></div>")
        for face in FACES:
            b = comp_b64[(piece["id"], face)]
            out.append("<div class='facegrid'><div class='fh'>%s</div>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'></div>"
                       % (face_title[face], b["old"], b["v2"], b["v3"], b["v3_sim"], b["m15"]))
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
    out.append("<h2>四、连纹演示：旧连纹 vs v3 连纹</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>场景</b>：柜体 2×2×2（8 格）、屋面 4×1×4（16 格）；每格每面按 6 邻同件置 mask（<code>M.FACE_DIRS</code>），邻格挡住的面剔除；同一镜头 <code>az 45° / el 26°</code>。</div>"
               "<div class='pr'><b>旧连纹</b> = 复用 <code>gen_v4_machines_preview.CONN</code>（<code>h_cab_side / h_rf_side / h_rf_top / plate_conn / dark_plate_conn</code>）；<b>v3 连纹</b> = 本脚本 <code>face(mask)</code>。</div>"
               "<div class='pr'><b>条文</b>：左 tile mask 8（右连）、右 tile mask 4（左连）——柜体看 side（门缝 e / 高光 l 连续、横向拉丝带跨块）；"
               "屋面看 side（拉丝带 + 黄铜压条 row10 + 钢线 row12/13 连续）与 up（4px 肋条 + 错位高光段，col15 暗带 → 下一块 col0 亮带无缝）。</div>"
               "</div>")
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        cr = conn_result[pid_block]
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s</span></div>" % (piece["zh"], piece["id"], label))
        out.append("<div class='connpair'>"
                   "<div class='c'><div class='lab'>旧连纹（CONN 函数）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>v3 连纹（face(mask) · 有序）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "</div>" % (label, cr["old"], label, cr["new"]))
        for skey, slab in (("side", "side 条文（左 mask 8 / 右 mask 4）"), ("up", "up 顶面条文（左 mask 8 / 右 mask 4 · 肋条无缝）")):
            if skey not in cr["strips"]:
                continue
            st = cr["strips"][skey]
            out.append("<div class='strips'>"
                       "<div class='c'><div class='lab'>旧 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "<div class='c'><div class='lab'>v3 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "</div>" % (slab, st["old"], slab, st["new"]))
        out.append("<div class='body'><div class='dimtxt'>自动校验：旧连纹 vs v3 连纹渲染差异 <b>%d</b> 像素（>500 通过）；"
                   "共边无描边（共边列非整列 <code>e</code>）；柜体门缝 col11=e / 高光 col12=l、顶盖缝 col9=e 连续；"
                   "屋面檐口黄铜压条 row10=b / 钢线 row12=l · row13=d 按 x0..x1 连续；屋面 up 肋条 col15=d → 下一块 col0=h/H 无缝（断言通过）。</div></div></div>"
                   % cr["diff"])

    # ── 五、指标表 ────────────────────────────────────────────────────────
    out.append("<h2>五、指标统计表（旧 / v2 / v3 / Create 均值；含周期性指标）</h2>")
    nm = [metrics[(p["id"], f)]["v3"] for p in PIECES for f in FACES]
    out.append("<div class='principles'>"
               "<div class='pr'><b>指标</b>：色数（精确 RGB）；lumStd / 范围（Rec.709 亮度）；1px 占比 = 精确色 4 连通分量 size=1 的像素占比 %%；"
               "邻差 = 水平 + 垂直相邻像素 |Δ亮度| 均值；<b>自相关 x4 / y4</b> = 亮度在水平 / 垂直方向平移 4px 的 Pearson 相关系数（越接近 1 越有 4px 周期规律）；"
               "<b>同色重复 x4 / y4</b> = 同方向平移 4px 后 RGB 完全相同的像素占比 %%。</div>"
               "<div class='pr'><b>Create 3 张均值（andesite / brass / copper）</b>：色数 %.1f · lumStd %.1f · 范围 %.0f · 1px %.0f%% · 邻差 %.1f · "
               "ac x4 %+.2f / y4 %+.2f · 重复 x4 %.0f%% / y4 %.0f%%。vanilla stone：色 4 · lumStd %.1f · 范围 %.0f · 1px %.0f%% · 邻差 %.1f · ac x4 %+.2f / y4 %+.2f。</div>"
               "<div class='pr'><b>v3 新面（12 个 m00）范围</b>：色数 %d–%d · lumStd %.1f–%.1f · 范围 %.0f–%.0f · 1px ≤%.0f%% · 邻差 %.1f–%.1f · "
               "孤立像素（4 邻全异）%d–%d px。v3 设计面 m15：lumStd %.1f–%.1f、ac y4 %+.2f–%+.2f、同色重复 y4 %.0f–%.0f%%。</div>"
               "<div class='pr'><b>要点（6 面平均）</b>：%s</div>"
               "</div>" % (
                   create_avg["colors"], create_avg["std"], create_avg["range"], create_avg["one_px"], create_avg["adj"],
                   create_avg["ac_x4"], create_avg["ac_y4"], create_avg["rep_x4"], create_avg["rep_y4"],
                   vanilla_m["stone"]["std"], vanilla_m["stone"]["range"], vanilla_m["stone"]["one_px"], vanilla_m["stone"]["adj"],
                   vanilla_m["stone"]["ac_x4"], vanilla_m["stone"]["ac_y4"],
                   min(m["colors"] for m in nm), max(m["colors"] for m in nm),
                   min(m["std"] for m in nm), max(m["std"] for m in nm),
                   min(m["range"] for m in nm), max(m["range"] for m in nm),
                   max(m["one_px"] for m in nm),
                   min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   min(m["iso_n"] for m in nm), max(m["iso_n"] for m in nm),
                   m15_std[0], m15_std[1], m15_acy[0], m15_acy[1], m15_rep[0], m15_rep[1],
                   "；".join("%s 色数 %.0f→%.0f→%.0f，lumStd %.1f→%.1f→%.1f，1px %.0f%%→%.0f%%→%.0f%%，邻差 %.1f→%.1f→%.1f，ac y4 %+.2f→%+.2f→%+.2f，同色重复 y4 %.0f%%→%.0f%%→%.0f%%"
                             % (piece_by_id[k]["short"],
                                v["old"]["colors"], v["v2"]["colors"], v["v3"]["colors"],
                                v["old"]["std"], v["v2"]["std"], v["v3"]["std"],
                                v["old"]["one_px"], v["v2"]["one_px"], v["v3"]["one_px"],
                                v["old"]["adj"], v["v2"]["adj"], v["v3"]["adj"],
                                v["old"]["ac_y4"], v["v2"]["ac_y4"], v["v3"]["ac_y4"],
                                v["old"]["rep_y4"], v["v2"]["rep_y4"], v["v3"]["rep_y4"])
                             for k, v in piece_summary.items())))

    out.append("<h3>逐件逐面（列：旧 / v2 随机簇 / v3 有序 / Create 均值）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th rowspan='2'>件</th><th rowspan='2'>面</th>")
    groups = [("色数", "colors", "%.0f"), ("lumStd", "std", "%.1f"), ("亮度范围", "range", "%.0f"),
              ("1px 占比 %", "one_px", "%.0f"), ("相邻明度差", "adj", "%.1f"),
              ("自相关 x4", "ac_x4", "%+.2f"), ("自相关 y4", "ac_y4", "%+.2f"),
              ("同色重复 x4 %", "rep_x4", "%.0f"), ("同色重复 y4 %", "rep_y4", "%.0f")]
    for grp, _fld, _fmt in groups:
        out.append("<th colspan='4' class='thgrp'>%s</th>" % grp)
    out.append("</tr><tr>")
    for _ in groups:
        out.append("<th class='subth'>旧</th><th class='subth'>v2</th><th class='subth'>v3</th><th class='subth'>Create</th>")
    out.append("</tr></thead><tbody>")
    for piece in PIECES:
        for face in FACES:
            mo = metrics[(piece["id"], face)]["old"]
            mv2 = metrics[(piece["id"], face)]["v2"]
            mv3 = metrics[(piece["id"], face)]["v3"]
            cells = []
            for grp, fld, fmt in groups:
                cv = create_avg[fld]
                cells.append("<td class='p'>%s</td><td class='p'>%s</td><td class='p'><b>%s</b></td>"
                             "<td class='p'>%s</td>" % (fmt % mo[fld], fmt % mv2[fld], fmt % mv3[fld], fmt % cv))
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
    out.append("<div class='dimtxt' style='margin-top:6px'>注：自相关 = 亮度沿水平（x）/ 垂直（y）平移 4px 的 Pearson 相关；同色重复 = 平移 4px 后 RGB 完全相同的像素占比。"
               "旧版是平涂+细框，自相关也高但色数低、纯色块大；v2 随机簇的自相关明显低；v3 用固定 4px 周期拉丝带 / 4px 肋条把自相关拉高，同时色数只有 4–7。"
               "m00 含 mask 契约描边；v3 设计面 m15（无描边）自相关 y4 0.97–1.00（屋面 up：x4 0.83 / x8 1.00 / y4 1.00）。</div>")

    # ── 六、校验断言 ──────────────────────────────────────────────────────
    out.append("<h2>六、校验断言</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>贴图</b>：96 张新 mask 贴图（2 件 × 3 面 × 16 mask）全部 16×16；全通道 ≤238（实际最大 %.0f）；"
               "所有 mask 色数 4–7；16 mask 输出互不相同；所有 mask 孤立像素（4 邻全异）≤3 px（实际最大 %d px，仅 isolated m00 出现 1 个边缘像素）。</div>"
               "<div class='pr'><b>v3 新面（12 个 m00）断言</b>：色数 %d–%d（柜体 ≤5，完全无黄铜 b）；lumStd %.1f–%.1f（目标 25–50）；亮度范围 %.0f–%.0f（目标 100–170）；"
               "1px 占比 %.0f–%.0f%%；相邻明度差 %.1f–%.1f（≤30）；孤立像素 ≤3 px。</div>"
               "<div class='pr'><b>结构断言</b>：柜体 side 门缝 col11=e / 高光 col12=l、顶盖缝 col9=e 上下贯通 0..15；"
               "柜体全件无 '<code>b</code>'（色板本身无黄铜）；每 4 行中 y%%4==3 为暗缝行 d；高光行错位段（L=7/9/6/8 等）；"
               "屋面 side row10=b / row12=l / row13=d 连续贯通；屋面 up 4px 肋固定列序 + 2×2 错位高光段 + col15=d → col0=h/H 无缝；"
               "全部由生成器逐像素断言。</div>"
               "<div class='pr'><b>mask 契约 / 连纹 / 幂等</b>：12 面函数 × 16 mask 逐边断言通过（未连接边 e 描边 + h/l/d 高光暗线；连接边字面量原样；cont rows 按 x0/x1 到边）；"
               "柜体 2×2×2 / 屋面 4×1×4 旧连纹 vs v3 连纹出图，差异 %d / %d 像素，条文共边非整列 e 描边；"
               "只写本预览目录；连续两次运行全目录 SHA-256 一致；不改 src / 不动 trial1·trial2 目录与生成器 / 不构建 / 不部署 / 不 commit。</div>"
               "</div>" % (
                   max(m["max"] for m in nm), max(m["iso_n"] for m in nm),
                   min(m["colors"] for m in nm), max(m["colors"] for m in nm),
                   min(m["std"] for m in nm), max(m["std"] for m in nm),
                   min(m["range"] for m in nm), max(m["range"] for m in nm),
                   min(m["one_px"] for m in nm), max(m["one_px"] for m in nm),
                   min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   conn_result["v4_cabinet"]["diff"], conn_result["v4_roof_graphite"]["diff"]))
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
