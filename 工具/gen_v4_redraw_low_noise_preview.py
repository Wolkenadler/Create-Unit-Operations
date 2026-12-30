#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_redraw_low_noise_preview.py —— 第四代「贴图重画试验 2 · 低噪版」= 原版式杂色簇（mottled）2 件：
v4_cabinet（奶油柜体）/ v4_roof_graphite（石墨屋面）。

口径（2026-12-26 最终定稿；「低噪」= 原版石头 / 草顶那种相近色号、深浅像素成簇铺满，不是纯平涂）：
  · 基准面 = vanilla 石 / 草顶式杂色簇：每面 6–10 个相近色阶（e/a/d/s/m/l/h/H + 黄铜 b），
    用不规则 1–4px 簇 / 2–3px 短条铺满整面，低-中对比、无周期感、无孤立事件噪点（无掉漆/划痕/锈点/烟熏/钉头）。
  · 结构线照旧且干净连续：柜体 side = 偏侧门缝 col11=e + col12=l（上下贯通 0..15）+ 黄铜把手（x8..10, y7..10, 3×4）；
    cabinet up = col9=e 细缝（0..15 贯通）；roof side = 连续黄铜压条 row10 + 钢线 row12=l / row13=d（沿用旧行位，0..15 贯通）；
    roof up = 压型肋 4px 周期（亮 h/l/H · 面 s/m/l · 暗 a/d/s，肋面内有同族 mottled 变化），col15 暗带 → 下一块 col0 亮带无缝。
    底面 = 各自色族（暗钢）mottled + 2px d/e 边带（无螺栓小点）。
  · 连纹 mask 契约同上一版：face(mask) mask 0..15；bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15；
    未连接边 = 1px 深描边（0..15 满画）+ 1px 高光/暗线；连接边无描边无高光；
    跨块结构行（roof side rows 10/12/13）按 x0..x1 到边。mask==0 = 孤立基础面。
  · 参照：vanilla stone / grass_block_top / iron_block（neoforge-*-client-extra-aka-minecraft-resources.jar）；
    Create andesite/brass/copper_casing + industrial_iron_block（根目录 create jar）+ *_connected 图集仅展示。

只写预览目录（幂等；不碰 src / 上一版试验板与生成器 / 不构建 / 不部署 / 不 commit / 不写记忆）：
  预览/第四代-贴图重画试验2-低噪-20261226/
    index.html
    _tex/new_<short>_<side|up|down>_mNN.png        （2 件 × 3 面函数 × 16 mask = 96 张，16×16）
    _views/conn_<short>_{old,new}.png              （旧连纹 vs 本次低噪连纹）
    _views/strip_<short>_<side|up>_{old,new}.png   （2×1 共边条文）
    _create/*.png                                   （Create 参照：16×16 + *_connected 128×128）
    _vanilla/*.png                                  （原版参照：stone / grass_block_top / iron_block）

跑法：python 工具/gen_v4_redraw_low_noise_preview.py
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

OUT = os.path.join(ROOT, "预览", "第四代-贴图重画试验2-低噪-20261226")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")
CREATEDIR = os.path.join(OUT, "_create")
VANILLADIR = os.path.join(OUT, "_vanilla")
PREV = os.path.join(ROOT, "预览", "第四代-贴图重画试验-20261226")
PREV_TEX = os.path.join(PREV, "_tex")
SRC_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
VANILLA_JAR = os.path.join(ROOT, "build", "moddev", "artifacts",
                           "neoforge-21.1.250-client-extra-aka-minecraft-resources.jar")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
BG = (24, 26, 30)

# ═══════════════════════════════════════════════════════════════════════════
# 色板：同族相近色阶 + 暗部偏冷/偏紫、亮部偏暖（7 个 mottled 色阶 + 描边 e + 黄铜 b）
#   mottle 字符（暗 → 亮）：a d s m l h H
# ═══════════════════════════════════════════════════════════════════════════
PAL_CREAM = {          # v4_cabinet 主色板（9 色；7 档 mottle + 描边 + 黄铜）
    "e": "#5a4f52",   # 深描边：冷紫棕
    "a": "#857258",   # mottle 最深
    "d": "#93806a",
    "s": "#a69276",
    "m": "#b7a384",
    "l": "#cbb795",
    "h": "#dac69a",
    "H": "#e8d4a6",   # mottle 最亮（暖奶油）
    "b": "#b9833a",   # 黄铜
}
PAL_GRAPHITE = {       # v4_roof_graphite 主色板（9 色）
    "e": "#1c2028",   # 深描边：冷蓝黑
    "a": "#2d323c",
    "d": "#373d48",
    "s": "#434a56",
    "m": "#505866",
    "l": "#68727e",
    "h": "#8c96a2",
    "H": "#c0c3be",   # 最亮（偏暖钢亮）
    "b": "#b9833a",   # 黄铜压条
}
PAL_DARK = {           # 辅色板：暗钢底面（8 色）
    "e": "#14161b",
    "a": "#1b1e25",
    "d": "#252a32",
    "s": "#313742",
    "m": "#3d4450",
    "l": "#4e5765",
    "h": "#727e8d",
    "H": "#a8b3c0",
}
ROLE_NAMES = {"e": "深描边", "a": "最深", "d": "暗", "s": "中暗", "m": "中",
              "l": "亮", "h": "高光", "H": "最亮", "b": "黄铜"}
SWATCH_ORDER = ("e", "a", "d", "s", "m", "l", "h", "H", "b")
PALETTES = {"PAL_CREAM": PAL_CREAM, "PAL_GRAPHITE": PAL_GRAPHITE, "PAL_DARK": PAL_DARK}
MOTTLE = "adsmlhH"


# ═══════════════════════════════════════════════════════════════════════════
# 16×16 字面量字符画（杂色簇基准面；结构线/大件在字面量之上按固定坐标叠加）
#   字符：a d s m l h H = 同族 7 个相近色阶；e = 描边/门缝；b = 黄铜（仅把手 / 屋面压条）
# ═══════════════════════════════════════════════════════════════════════════

# ── v4_cabinet · side：奶油 mottled 基准面（seed 46）────────────────────────
CABINET_SIDE_FIELD = [
    "dmsslHHmhhmmmmmm",
    "sslsslmmmmmsshms",
    "smmdsdsmlllmhHHs",
    "mlsssdllhhlhhlHs",
    "smlldsmlllllsslm",
    "sslsddmhmlslmmms",
    "dmmdamlmlssmlmmm",
    "msssmlsllhlllmsm",
    "sssshmsmmlhmmlmm",
    "smmhHhlmlllslHlm",
    "hmmhsmmlmhhmmhhm",
    "lmdmsssmmmmmmlms",
    "hldmmmmslhHHmsmm",
    "msmsdsllmlllmslm",
    "msmlmslhlhhmddmm",
    "msmmmssslsssmmsm",
]
# ── v4_cabinet · up：奶油 mottled 基准面（seed 52）─────────────────────────
CABINET_UP_FIELD = [
    "mmhlmlddslhhHmss",
    "lmlllmdsmdmhhlmd",
    "msmmddssddllmmmm",
    "smslmsdshlhlhmms",
    "mmddmsmhHmlmhhlm",
    "lslmslmhhhmssmms",
    "lsmllmmllmmlsmsd",
    "lmlmlllmhllmldss",
    "mlmmmmmlmmsmmsms",
    "lllHlmhmmsmmmlmm",
    "mhshhllsdddssdmh",
    "hmssmmdsaslmsmll",
    "lmllslmlmlmmsmml",
    "mmlsshsssdsdshmm",
    "lhldmlmsmssmhhlm",
    "smssssmdmssmhhhs",
]
# ── v4_roof_graphite · side：石墨 mottled 基准面（seed 47）──────────────────
ROOF_SIDE_FIELD = [
    "lhhslhmllllmhhss",
    "mshslhlhhhlssssd",
    "sshshhhhmlsmslss",
    "smlmlHhhmsddslml",
    "lsmlmmshmdsmmmss",
    "mmmlssssmmsmdmhh",
    "smllmmsmlmlmdlhH",
    "dsdmsmmdsmhHsmlh",
    "llmmmsdlmslHhmsm",
    "mlllmsmlmddssmsm",
    "sdsdmmmlmdadslsd",
    "smlmmmmhhdadmmms",
    "mmmsmssmhhmmslhm",
    "sslmllhlslldsmmm",
    "mmlsmlmmsldasmsd",
    "sssmlmsmllsdsmll",
]
# ── v4_roof_graphite · up：压型肋 mottled（4px 周期：亮带 col0 {l,h,H} / 肋面 col1,2 {s,m,l} / 暗带 col3 {a,d,s}）──
ROOF_UP_ART = [
    "hmldhmmalmlsHmla",
    "hmldhmlahsmshmma",
    "hsldlsmalssdhmld",
    "lmldhsmahmldhmsa",
    "hmlahsmsHmldhmld",
    "hssdlmlshmlalmla",
    "hssdhmsdhmsdlmla",
    "hmldhmldhmldhssa",
    "hmldhmldhmmdhsla",
    "hmmshmldhssdhmsd",
    "hmsshmlalslalsms",
    "hmmahmsalssdlmsd",
    "hmmdlmsdhmsdlmsd",
    "hmlalmsalssalmmd",
    "hmsahmlahsmdhmsd",
    "lmlalssahsldhmla",
]
# ── 暗钢底面：mottled 基准面（seed 54）+ 2px d/e 边带（在下面叠加）──────────
DARK_DOWN_FIELD = [
    "dlhhllHHlmsmmmsl",
    "adlmmmmmllsmsssl",
    "aamlmmllmmsmlsml",
    "dlmsmllssllsllml",
    "llslshldslssssml",
    "mddlmmsdlHmmhmlm",
    "mslmlssmmhlHHmms",
    "lsssmsdlmhhllmlm",
    "ssmmslsmdddslsll",
    "mlsmlmsllmssmmls",
    "msmmsmdlmmmssdsd",
    "Hhhssddllmmsmmsl",
    "Hlmsdllsslmdslmh",
    "Hlssmmlsdslssllh",
    "llhldshlmlsadhhh",
    "msmsdlhlddaaalhl",
]


def with_overlay(rows, cells):
    g = [list(r) for r in rows]
    for (x, y, ch) in cells:
        g[y][x] = ch
    return ["".join(r) for r in g]


# ── 叠加结构线 / 大件 ──────────────────────────────────────────────────────
# 柜体 side：门缝 col11 = e、门边高光 col12 = l（上下贯通 0..15）+ 黄铜把手（x8..10, y7..10, 3×4）
_SEAM_SIDE = [(11, y, "e") for y in range(16)] + [(12, y, "l") for y in range(16)]
_HANDLE = [(8, 7, "e"), (9, 7, "b"), (10, 7, "b"),
           (8, 8, "e"), (9, 8, "b"), (10, 8, "b"),
           (8, 9, "e"), (9, 9, "b"), (10, 9, "b"),
           (8, 10, "d"), (9, 10, "d"), (10, 10, "d")]
CABINET_SIDE = with_overlay(CABINET_SIDE_FIELD, _SEAM_SIDE + _HANDLE)
# 柜体 up：col9 = e 细缝（贯通 0..15）
CABINET_UP = with_overlay(CABINET_UP_FIELD, [(9, y, "e") for y in range(16)])
# 屋面 side：连续黄铜压条 row10 = b（贯通 0..15）+ 钢线 row12 = l + row13 = d（沿用旧行位）
ROOF_SIDE = with_overlay(ROOF_SIDE_FIELD,
                         [(x, 10, "b") for x in range(16)] +
                         [(x, 12, "l") for x in range(16)] +
                         [(x, 13, "d") for x in range(16)])
# 底面（两件共用）：2px d/e 边带（外圈 d，内圈 e；与 mask 描边 e / 高光 h,l,d 颜色错开，16 态互不相同）
_RING = ([(x, 0, "d") for x in range(16)] + [(x, 15, "d") for x in range(16)] +
         [(0, y, "d") for y in range(16)] + [(15, y, "d") for y in range(16)] +
         [(x, 1, "e") for x in range(1, 15)] + [(x, 14, "e") for x in range(1, 15)] +
         [(1, y, "e") for y in range(1, 15)] + [(14, y, "e") for y in range(1, 15)])
DARK_DOWN = with_overlay(DARK_DOWN_FIELD, _RING)


# 每件：blockid / short / 中文 / 主色板 / 三面定义
#   face spec = {"art": 16×16 字符画, "pal": 色板名, "cont_rows": 跨块结构行,
#                "events": [(名称, x, y, w, h)]（≥3×3，每面 ≤1）, "brass_rows": 黄铜结构行}
PIECES = [
    {
        "id": "v4_cabinet", "short": "cabinet", "zh": "奶油柜体", "pid": "cabinet", "fin": None,
        "main": "PAL_CREAM", "aux": "PAL_DARK",
        "side": {"art": CABINET_SIDE, "pal": "PAL_CREAM", "cont_rows": (),
                 "events": [("黄铜把手", 8, 7, 3, 4)], "brass_rows": ()},
        "up": {"art": CABINET_UP, "pal": "PAL_CREAM", "cont_rows": (),
               "events": [], "brass_rows": ()},
        "down": {"art": DARK_DOWN, "pal": "PAL_DARK", "cont_rows": (),
                 "events": [], "brass_rows": ()},
        "desc": "奶油搪瓷柜体（原版式杂色簇）。side：7 档奶油相近色铺成 mottled 簇（1–4px 簇 / 2–3px 短条，无周期、无孤立事件），"
                "叠加偏侧门缝 col11=e + 高光 col12=l（连续贯通 0..15）与唯一大件黄铜把手（x8..10, y7..10, 3×4：e 边 / b 亮面 / d 底影）。"
                "up：奶油 mottled + col9=e 连续细缝。down：暗钢 mottled + 2px d/e 边带（无螺栓小点）。",
    },
    {
        "id": "v4_roof_graphite", "short": "roof_graphite", "zh": "石墨屋面盖", "pid": "roof", "fin": "graphite",
        "main": "PAL_GRAPHITE", "aux": "PAL_DARK",
        "side": {"art": ROOF_SIDE, "pal": "PAL_GRAPHITE", "cont_rows": (10, 12, 13),
                 "events": [], "brass_rows": (10,)},
        "up": {"art": ROOF_UP_ART, "pal": "PAL_GRAPHITE", "cont_rows": (),
               "events": [], "brass_rows": ()},
        "down": {"art": DARK_DOWN, "pal": "PAL_DARK", "cont_rows": (),
                 "events": [], "brass_rows": ()},
        "desc": "石墨压型钢板屋面（原版式杂色簇 + 金属深浅起伏）。up：压型肋 4px 周期（亮带 cols 0/4/8/12 取 l/h/H，肋面 cols 1/2 取 s/m/l，暗带 cols 3/7/11/15 取 a/d/s），"
                "肋面内有同族 mottled 簇变化；全程连续跨块无缝（col15 暗带 → 下一块 col0 亮带）。side：石墨 mottled 檐口 + 连续黄铜压条 row10 + 钢线 row12=l / row13=d（沿用旧行位，贯通 0..15）。"
                "down：暗钢 mottled + 2px d/e 边带（无螺栓小点）。",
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
    events = spec["events"]
    brass_rows = spec["brass_rows"]
    assert len(art) == 16, (name, len(art))
    for y, row in enumerate(art):
        assert len(row) == 16, (name, y, len(row), repr(row))
        for x, ch in enumerate(row):
            assert ch in pal, (name, y, x, ch)
            if ch == "b":
                in_ev = any(ex <= x < ex + ew and ey <= y < ey + eh for (_n, ex, ey, ew, eh) in events)
                assert in_ev or y in brass_rows, "%s 黄铜 b 落在事件/压条之外 (x=%d, y=%d)" % (name, x, y)
    assert len(events) <= 1, (name, "每面大件 > 1", events)
    for (en, ex, ey, ew, eh) in events:
        assert ew >= 3 and eh >= 3, (name, en, ew, eh)
        assert 2 <= ex and ex + ew <= 14 and 2 <= ey and ey + eh <= 14, (name, en, "事件贴边")


def validate_structure(name, spec):
    """结构线 / 大件 / 无缝肋的像素级断言（基于字面量）。"""
    art = spec["art"]
    pid = name.split("/")[0]
    key = name.split("/")[1]
    if pid == "v4_cabinet" and key == "side":
        assert all(art[y][11] == "e" for y in range(16)), "门缝 col11 不连续"
        assert all(art[y][12] == "l" for y in range(16)), "高光 col12 不连续"
        # 把手 3×4：b 亮面（cols 9..10, rows 7..9） + e 左边 + d 底影
        for y in range(7, 10):
            assert art[y][8] == "e" and art[y][9] == "b" and art[y][10] == "b"
        assert art[10][7] != "b" and all(art[10][x] == "d" for x in (8, 9, 10))
    if pid == "v4_cabinet" and key == "up":
        assert all(art[y][9] == "e" for y in range(16)), "顶盖缝 col9 不连续"
    if pid == "v4_roof_graphite" and key == "side":
        assert all(art[10][x] == "b" for x in range(16)), "黄铜压条 row10 不连续"
        assert all(art[12][x] == "l" for x in range(16)), "钢线 row12 不连续"
        assert all(art[13][x] == "d" for x in range(16)), "钢线 row13 不连续"
    if pid == "v4_roof_graphite" and key == "up":
        cry = set("lhH")
        face = set("sml")
        shd = set("ads")
        for y in range(16):
            for x in range(16):
                ch = art[y][x]
                b = x % 4
                if b == 0:
                    assert ch in cry, (name, x, y, ch)
                elif b in (1, 2):
                    assert ch in face, (name, x, y, ch)
                else:
                    assert ch in shd, (name, x, y, ch)
            # 跨块无缝：col15（暗带）→ 下一块 col0（亮带）
            assert art[y][15] in shd and art[y][0] in cry, (name, "rib seam", y)
    if key == "down":
        assert all(art[0][x] == "d" and art[15][x] == "d" for x in range(16))
        assert all(art[y][0] == "d" and art[y][15] == "d" for y in range(16))
        assert all(art[1][x] == "e" and art[14][x] == "e" for x in range(1, 15))
        assert all(art[y][1] == "e" and art[y][14] == "e" for y in range(1, 15))


# ── mask 契约（与上一版同一套）─────────────────────────────────────────────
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


def validate_mask_contract(name, art, pal, face, cont_rows=(), max_colors=10):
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
        assert 2 <= len(cols) <= max_colors, (name, mask, "色数 %d" % len(cols), sorted(cols))
        for c in cols:
            assert max(hex_rgb(c)) <= MAXLUM, (name, mask, c)


# ═══════════════════════════════════════════════════════════════════════════
# 旧贴图 / 上一版 / 旧连纹
# ═══════════════════════════════════════════════════════════════════════════
def old_conn_grid(pid, fin, face, mask):
    fn = M.CONN.get((pid, face))
    g = fn(mask, fin) if fn is not None else M.finished_face(pid, fin, face)
    return clamp_grid(g, MAXLUM)


def old_base_img(piece, face):
    p = os.path.join(SRC_TEX, "%s_%s.png" % (piece["id"], face))
    assert os.path.exists(p), "缺旧贴图: " + p
    return Image.open(p).convert("RGB")


def prev_noisy_img(piece, face):
    key = face if face in ("up", "down") else "side"
    p = os.path.join(PREV_TEX, "new_%s_%s_m00.png" % (piece["short"], key))
    assert os.path.exists(p), "缺上一版噪点贴图: " + p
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
# 指标：色数 / 亮度 / 1px 占比 / 簇大小分布 / 相邻明度差 / 纯 2×2
# ═══════════════════════════════════════════════════════════════════════════
def all_metrics(im):
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    # 色数 + 最大单色占比
    from collections import Counter
    cc = Counter(tuple(int(v) for v in px) for px in a.reshape(-1, 3))
    colors = len(cc)
    maxshare = max(cc.values()) / 256.0
    # 精确色 4 连通分量：簇大小分布（像素占比 %）
    seen = np.zeros((16, 16), dtype=bool)
    size_px = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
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
            size_px[min(n, 5)] += n
    dist = [size_px[k] / 256.0 * 100.0 for k in (1, 2, 3, 4, 5)]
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
    # 相邻明度差均值（水平 + 垂直）
    adj = (float(np.abs(np.diff(lum, axis=1)).mean()) + float(np.abs(np.diff(lum, axis=0)).mean())) / 2.0
    # 纯 2×2 块占比（全部 225 个 2×2 窗口里四格同色的比例 %）
    pure = 0
    for y in range(15):
        for x in range(15):
            c = a[y, x]
            if (a[y, x + 1] == c).all() and (a[y + 1, x] == c).all() and (a[y + 1, x + 1] == c).all():
                pure += 1
    # 对称率
    lr = float((a == a[:, ::-1, :]).all(axis=2).mean())
    tb = float((a == a[::-1, :, :]).all(axis=2).mean())
    return {
        "colors": colors, "mean": float(lum.mean()), "std": float(lum.std()),
        "min": float(lum.min()), "max": float(lum.max()), "range": float(lum.max() - lum.min()),
        "one_px": dist[0], "s1": dist[0], "s2": dist[1], "s3": dist[2], "s4": dist[3], "s5": dist[4],
        "iso": iso / 256.0 * 100.0, "iso_n": iso, "adj": adj, "pure2": pure / 225.0 * 100.0,
        "maxshare": maxshare * 100.0, "lr": lr, "tb": tb,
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


def fmt3(a, b, c, f="%.1f"):
    return (f + " / " + f + " / <b>" + f + "</b>") % (a, b, c)


def m5(m, pct=False):
    vals = (m["s1"], m["s2"], m["s3"], m["s4"], m["s5"])
    if pct:
        return " / ".join("%.0f" % v for v in vals)
    return " / ".join("%.0f" % v for v in vals)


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
    check_palette("PAL_CREAM", PAL_CREAM, ("e", "a", "d", "s", "m", "l", "h", "H", "b"))
    check_palette("PAL_GRAPHITE", PAL_GRAPHITE, ("e", "a", "d", "s", "m", "l", "h", "H", "b"))
    check_palette("PAL_DARK", PAL_DARK, ("e", "a", "d", "s", "m", "l", "h", "H"))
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
    print("art / structure / mask-contract OK")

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
    assert len(mask_files) == 96
    print("saved mask textures:", len(mask_files))

    # 3) 参照提取 + 指标
    vanilla_imgs, create_imgs, create_conn = extract_refs()
    vanilla_m = {k: all_metrics(v) for k, v in vanilla_imgs.items()}
    create_m = {k: all_metrics(v) for k, v in create_imgs.items()}
    # Create casing 均值（2–3 张：andesite / brass / copper）
    c3 = ["andesite_casing", "brass_casing", "copper_casing"]
    create_avg = {}
    for fld in ("colors", "mean", "std", "range", "one_px", "s1", "s2", "s3", "s4", "s5",
                "iso", "iso_n", "adj", "pure2", "maxshare", "lr", "tb"):
        create_avg[fld] = sum(create_m[k][fld] for k in c3) / len(c3)
    for k, s in list(vanilla_m.items()) + list(create_m.items()):
        print("REF %-22s colors %2d std %.1f range %.0f-%.0f one_px %.0f%% adj %.1f pure2 %.1f%%"
              % (k, s["colors"], s["std"], s["min"], s["max"], s["one_px"], s["adj"], s["pure2"]))
    print("REF Create 3-avg          colors %.1f std %.1f range %.0f one_px %.0f%% adj %.1f pure2 %.1f%%"
          % (create_avg["colors"], create_avg["std"], create_avg["range"], create_avg["one_px"],
             create_avg["adj"], create_avg["pure2"]))

    # 4) 三版对照：旧（src）/ 上一版噪点 / 本次低噪；指标 + 断言
    metrics, comp_b64 = {}, {}
    for piece in PIECES:
        for face in FACES:
            key = face if face in ("up", "down") else "side"
            im_old = old_base_img(piece, face)
            im_prev = prev_noisy_img(piece, face)
            im_new = grid_to_im(piece["_fn"][key](0))
            m_old, m_prev, m_new = all_metrics(im_old), all_metrics(im_prev), all_metrics(im_new)
            metrics[(piece["id"], face)] = {"old": m_old, "prev": m_prev, "new": m_new}
            # ── 新面断言（低噪 / 杂色簇口径）──
            assert im_new.size == (16, 16)
            assert m_new["max"] <= MAXLUM, (piece["id"], face, "max", m_new["max"])
            assert 6 <= m_new["colors"] <= 10, (piece["id"], face, "colors", m_new["colors"])
            assert 25.0 <= m_new["std"] <= 60.0, (piece["id"], face, "lumStd", m_new["std"])
            assert 80.0 <= m_new["range"] <= 190.0, (piece["id"], face, "range", m_new["range"])
            assert m_new["adj"] <= 30.0, (piece["id"], face, "adj", m_new["adj"])
            assert m_new["pure2"] <= 9.0, (piece["id"], face, "pure2", m_new["pure2"])
            assert m_new["one_px"] <= 40.0, (piece["id"], face, "one_px", m_new["one_px"])
            assert m_new["iso"] <= 35.0, (piece["id"], face, "iso", m_new["iso"])
            assert m_new["maxshare"] <= 50.0, (piece["id"], face, "maxshare", m_new["maxshare"])
            comp_b64[(piece["id"], face)] = {
                "old": img_b64(upscale(im_old, 8)),
                "prev": img_b64(upscale(im_prev, 8)),
                "new": img_b64(upscale(im_new, 8)),
                "new_sim": img_b64(upscale(dim_sim(im_new), 8)),
                "m15": img_b64(upscale(new_mask_imgs[(piece["id"], key, 15)], 8)),
            }
    # 全部 96 mask：16×16、≤238、色数 ≤10、纯2×2 很低
    for (pid, key, mask), im in new_mask_imgs.items():
        m = all_metrics(im)
        assert m["max"] <= MAXLUM and 2 <= m["colors"] <= 10, (pid, key, mask, m["colors"], m["max"])
        assert m["pure2"] <= 12.0, (pid, key, mask, "pure2", m["pure2"])
    for piece in PIECES:
        for key in ("side", "up", "down"):
            spec = piece[key]
            print("%-16s %-4s events=%d  art colors=%d  cont_rows=%s"
                  % (piece["short"], key, len(spec["events"]), len(set("".join(spec["art"]))), spec["cont_rows"]))

    ref_b64 = {("vanilla/" + k): img_b64(upscale(v, 8)) for k, v in vanilla_imgs.items()}
    ref_b64.update({("create/" + k): img_b64(upscale(v, 8)) for k, v in create_imgs.items()})
    conn_b64 = {k: img_b64(v) for k, v in create_conn.items()}

    # 5) 连纹演示（旧连纹 vs 本次低噪连纹）+ 条文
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
            strips[skey] = {"old": img_b64(s_old), "new": img_b64(s_new)}
        conn_result[pid_block] = {"label": label, "diff": diff,
                                  "old": img_b64(im_old), "new": img_b64(im_new), "strips": strips}
        print("conn %-16s diff=%d px" % (piece["short"], diff))

    # 6) 汇总（每件 6 面平均）
    piece_summary = {}
    for piece in PIECES:
        fs = [metrics[(piece["id"], f)] for f in FACES]
        avg = {}
        for tag in ("old", "prev", "new"):
            avg[tag] = {fld: sum(x[tag][fld] for x in fs) / 6.0
                        for fld in ("colors", "std", "range", "one_px", "adj", "pure2", "iso", "lr", "tb")}
        piece_summary[piece["id"]] = avg
        print("%-16s colors %.1f/%.1f/%.1f | std %.1f/%.1f/%.1f | 1px %.0f/%.0f/%.0f%% | adj %.1f/%.1f/%.1f | pure2 %.1f/%.1f/%.1f%% | LR %.0f/%.0f/%.0f%%"
              % (piece["short"], avg["old"]["colors"], avg["prev"]["colors"], avg["new"]["colors"],
                 avg["old"]["std"], avg["prev"]["std"], avg["new"]["std"],
                 avg["old"]["one_px"], avg["prev"]["one_px"], avg["new"]["one_px"],
                 avg["old"]["adj"], avg["prev"]["adj"], avg["new"]["adj"],
                 avg["old"]["pure2"], avg["prev"]["pure2"], avg["new"]["pure2"],
                 avg["old"]["lr"] * 100, avg["prev"]["lr"] * 100, avg["new"]["lr"] * 100))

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
               "<title>工法 · 第四代 · 贴图重画试验 2 · 低噪（原版式杂色簇）</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 贴图重画试验 2（低噪版 = 原版式杂色簇）</h1>"
               "<div class='sub'>2026-12-26 · 2 件：v4_cabinet 奶油柜体 / v4_roof_graphite 石墨屋面 · "
               "「低噪」实际做成的是原版石 / 草顶那种相近色号、深浅像素成簇铺满的 mottled 质感，而不是纯平涂 · "
               "结构线 + 黄铜把手 / 压型肋 / 黄铜压条照旧 · 连纹 mask 契约 · 只读预览（未动 src / 未构建）</div></div></header>")
    out.append("<div class='wrap'>")

    # ── 一、口径 ──────────────────────────────────────────────────────────
    out.append("<h2>一、口径：原版式杂色簇（mottled）——「低噪」不是平涂</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>基准面 = vanilla 石 / 草顶式杂色簇</b>：每件 8–9 色 Palette（每面实际 7–9 色，6–10 内）；奶油：e + 7 档 mottle + 黄铜 b；"
               "石墨：e + 7 档 mottle + 黄铜 b；暗钢底：e + 7 档），用不规则 1–4px 簇 / 2–3px 短条 / 小斑块铺满整面，"
               "深浅交错、低-中对比、无规则周期；不出现大块纯色平涂。</div>"
               "<div class='pr'><b>去掉了什么</b>：上一版试验（<code>第四代-贴图重画试验-20261226</code>）里的掉漆块、划痕、钉头 / 铆钉、锈点、烟熏、"
               "门锁 / 铭牌、板缝断口、肋条断口 / 磨损斑全部删除；本版没有任何手绘「事件噪点」，也没有任何孤立 1px 点缀（黄铜 b 只出现在柜体把手与屋面压条两处结构/大件）。</div>"
               "<div class='pr'><b>结构线与大件照旧</b>：柜体 side = 偏侧门缝 col11=e + 高光 col12=l（上下贯通 0..15）+ 唯一大件黄铜把手（x8..10, y7..10, 3×4）；"
               "cabinet up = col9=e 连续细缝；roof up = 压型肋 4px 周期（亮带 cols 0/4/8/12 ∈ {l,h,H}，肋面 cols 1/2 ∈ {s,m,l}，暗带 cols 3/7/11/15 ∈ {a,d,s}，肋面内有同族 mottled 起伏），"
               "col15 暗带 → 下一块 col0 亮带，全程连续跨块无缝；roof side = 连续黄铜压条 row10 + 钢线 row12=l / row13=d（沿用旧行位，贯通 0..15）。</div>"
               "<div class='pr'><b>顶 / 底面</b>：cabinet up 用奶油 mottled + 缝；两件底面用暗钢 mottled + 2px d/e 边带（无螺栓小点、无纯色大平涂）。</div>"
               "<div class='pr'><b>连纹 mask 契约（与上一版同一套）</b>：<code>face(mask)</code>，bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15（1=连接）；"
               "未连接边 = 1px 深描边（0..15 满画）+ 1px 高光/暗线（<code>x0=0 if mask&amp;4 else 1</code>、<code>x1=15 if mask&amp;8 else 14</code>、<code>y0/y1</code> 同理）；"
               "连接边无描边无高光；跨块结构行（roof side rows 10/12/13）按 <code>x0..x1</code> 到边。<code>mask==0</code> = 孤立基础面；<code>mask 0..15</code> = 16 张变体"
               "（2 件 × 3 面 × 16 = 96 张，<code>_tex/new_&lt;short&gt;_&lt;side|up|down&gt;_mNN.png</code>）。</div>"
               "<div class='pr'><b>指标口径（新）</b>：色数（精确 RGB）；lumStd / 范围（Rec.709 亮度）；"
               "<b>1px 像素占比</b> = 精确色 4 连通分量里 size=1 的像素占全图 %；<b>簇大小分布</b> = size 1 / 2 / 3 / 4 / 5+ 分量的像素占比 %；"
               "<b>相邻明度差</b> = 水平 + 垂直相邻像素 |Δ亮度| 均值；<b>纯 2×2</b> = 225 个 2×2 窗口中四格同色的比例 %；对称率仅供参考。</div>"
               "</div>")
    out.append("<h3>色板（同族相近色阶；mottle 暗 → 亮：a d s m l h H）</h3><div class='grid3'>")
    out.append(swatches(PAL_CREAM, "PAL_CREAM（v4_cabinet 主色板）"))
    out.append(swatches(PAL_GRAPHITE, "PAL_GRAPHITE（v4_roof_graphite 主色板）"))
    out.append(swatches(PAL_DARK, "PAL_DARK（辅色板：两件底面暗钢 mottled）"))
    out.append("</div>")

    # ── 二、逐件六面 + 参照栏 ─────────────────────────────────────────────
    out.append("<h2>二、参照栏（原版石 / 草顶 / 铁块 + Create casing）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>原版来源</b>：<code>build/moddev/artifacts/neoforge-21.1.250-client-extra-aka-minecraft-resources.jar</code> → "
               "<code>stone.png</code> / <code>grass_block_top.png</code> / <code>iron_block.png</code>（16×16，8× 放大）。</div>"
               "<div class='pr'><b>Create 来源</b>：根目录 <code>[机械动力] create-1.21.1-6.0.10.jar</code> → "
               "<code>andesite_casing / brass_casing / copper_casing / industrial_iron_block</code>（16×16，统计用）+ "
               "<code>*_casing_connected</code> 128×128 图集（仅展示连纹做法）。</div>"
               "<div class='pr'><b>为什么是它们</b>：用户要的是「像原版大多数方块那样，改几个小色号，深浅不一的颜色像素成簇铺满」——"
               "石 / 草顶是原版杂色簇的基准，Create casing 是同类「相近色号 + 细碎起伏」的金属参照；本版两张主面都按这个方向重画。</div>"
               "</div>")
    out.append("<div class='bigimg'><div class='lab'>原版参照（8×）</div><div class='refs'>")
    vlabels = {"stone": "vanilla · stone", "grass_block_top": "vanilla · grass_block_top", "iron_block": "vanilla · iron_block"}
    for k in ("stone", "grass_block_top", "iron_block"):
        s = vanilla_m[k]
        out.append("<div class='r'><div class='lab'>%s</div><img src='data:image/png;base64,%s'>"
                   "<div class='st'>色 %d · lumStd %.1f · 范围 %.0f<br>1px %.0f%% · 邻差 %.1f · 纯2×2 %.1f%%</div></div>"
                   % (vlabels[k], ref_b64["vanilla/" + k], s["colors"], s["std"], s["range"],
                      s["one_px"], s["adj"], s["pure2"]))
    out.append("</div></div>")
    out.append("<div class='bigimg'><div class='lab'>Create 参照（16×16 8×；connected 图集仅展示）</div><div class='refs'>")
    clabels = {"andesite_casing": "Create · andesite_casing", "brass_casing": "Create · brass_casing",
               "copper_casing": "Create · copper_casing", "industrial_iron_block": "Create · industrial_iron_block"}
    for k in ("andesite_casing", "brass_casing", "copper_casing", "industrial_iron_block"):
        s = create_m[k]
        out.append("<div class='r'><div class='lab'>%s</div><img src='data:image/png;base64,%s'>"
                   "<div class='st'>色 %d · lumStd %.1f · 范围 %.0f<br>1px %.0f%% · 邻差 %.1f · 纯2×2 %.1f%%</div></div>"
                   % (clabels[k], ref_b64["create/" + k], s["colors"], s["std"], s["range"],
                      s["one_px"], s["adj"], s["pure2"]))
    for k, im in create_conn.items():
        out.append("<div class='r'><div class='lab'>Create · %s（128×128 图集）</div><img src='data:image/png;base64,%s'></div>"
                   % (k, conn_b64[k]))
    out.append("</div></div>")

    out.append("<h2>三、逐件六面：旧 vs 上一版噪点 vs 本次低噪（8× 最近邻）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>旧</b> = 当前 src 的 <code>v4_&lt;...&gt;_&lt;face&gt;.png</code>；"
               "<b>上一版噪点</b> = <code>预览/第四代-贴图重画试验-20261226/_tex/new_&lt;short&gt;_&lt;side|up|down&gt;_m00.png</code>；"
               "<b>本次低噪</b> = 本脚本 <code>face(mask=0)</code>（孤立基础面）。</div>"
               "<div class='pr'><b>暗光模拟（新）</b>：亮度 ×0.4 + 冷色偏移（+2,+4,+8）。</div>"
               "<div class='pr'><b>设计面 m15</b>：四面全连（无描边）的字面量外观；孤立 m00 多出的外圈深描边 + 高光/暗线是 mask 契约要求的。</div>"
               "<div class='pr'><b>面约定</b>：north / south / east / west 共用同一 side 函数；up / down 各自独立（六面表里四面侧面图像相同）。</div>"
               "</div>")
    face_title = {"north": "north（正面）", "south": "south（背面）", "east": "east（侧面）", "west": "west（侧面）",
                  "up": "up（顶面）", "down": "down（底面）"}
    for piece in PIECES:
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s · 主色板 %s</span></div>" % (piece["zh"], piece["id"], piece["short"], piece["main"]))
        out.append("<div class='body'><div class='note'>%s</div>%s</div>"
                   % (piece["desc"], swatches(PALETTES[piece["main"]], piece["main"])))
        out.append("<div class='body' style='padding-top:0'>"
                   "<div class='facegrid'><div></div>"
                   "<div class='cl'>旧（src · 8×）</div>"
                   "<div class='cl'>上一版 · 噪点版（8×）</div>"
                   "<div class='cl'>本次 · 低噪 m00（8×）</div>"
                   "<div class='cl'>本次 · 暗光模拟</div>"
                   "<div class='cl'>本次 · 设计面 m15（无描边）</div></div>")
        for face in FACES:
            b = comp_b64[(piece["id"], face)]
            out.append("<div class='facegrid'><div class='fh'>%s</div>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'></div>"
                       % (face_title[face], b["old"], b["prev"], b["new"], b["new_sim"], b["m15"]))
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
    out.append("<h2>四、连纹演示：旧连纹 vs 本次低噪连纹</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>场景</b>：柜体 2×2×2（8 格）、屋面 4×1×4（16 格）；每格每面按 6 邻同件置 mask（<code>M.FACE_DIRS</code>），邻格挡住的面剔除；同一镜头 <code>az 45° / el 26°</code>。</div>"
               "<div class='pr'><b>旧连纹</b> = 复用 <code>gen_v4_machines_preview.CONN</code>（<code>h_cab_side / h_rf_side / h_rf_top / plate_conn / dark_plate_conn</code>）；<b>新连纹</b> = 本脚本 <code>face(mask)</code>。</div>"
               "<div class='pr'><b>条文</b>：左 tile mask 8（右连）、右 tile mask 4（左连）——柜体看 side 门缝 / 高光线；屋面看 side 檐口（黄铜条 row10 + 钢线 row12/13 连续）与 up 顶面（肋条 col15 暗带 → 下一块 col0 亮带无缝）。</div>"
               "</div>")
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        cr = conn_result[pid_block]
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s</span></div>" % (piece["zh"], piece["id"], label))
        out.append("<div class='connpair'>"
                   "<div class='c'><div class='lab'>旧连纹（CONN 函数）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>本次低噪连纹（face(mask)）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "</div>" % (label, cr["old"], label, cr["new"]))
        for skey, slab in (("side", "side 条文（左 mask 8 / 右 mask 4）"), ("up", "up 顶面条文（左 mask 8 / 右 mask 4 · 肋条无缝）")):
            if skey not in cr["strips"]:
                continue
            st = cr["strips"][skey]
            out.append("<div class='strips'>"
                       "<div class='c'><div class='lab'>旧 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "<div class='c'><div class='lab'>新 · %s</div><img src='data:image/png;base64,%s'></div>"
                       "</div>" % (slab, st["old"], slab, st["new"]))
        out.append("<div class='body'><div class='dimtxt'>自动校验：旧连纹 vs 新连纹渲染差异 <b>%d</b> 像素（>500 通过）；"
                   "共边无描边（共边列非整列 <code>e</code>）；门缝 / 高光线 / 黄铜条 / 钢线 / 肋条连续贯通（结构线断言通过）；"
                   "屋面 up 肋条 col15 暗带 → 下一块 col0 亮带无缝。</div></div></div>" % cr["diff"])

    # ── 五、统计表 ────────────────────────────────────────────────────────
    out.append("<h2>五、噪点 / 杂色簇指标统计表</h2>")
    nm = [metrics[(p["id"], f)]["new"] for p in PIECES for f in FACES]
    om = [metrics[(p["id"], f)]["old"] for p in PIECES for f in FACES]
    pm = [metrics[(p["id"], f)]["prev"] for p in PIECES for f in FACES]
    out.append("<div class='principles'>"
               "<div class='pr'><b>Create casing 参照均值（andesite / brass / copper）</b>：色数 %.1f · lumStd %.1f · 范围 %.0f · 1px 占比 %.0f%% · 邻差 %.1f · 纯2×2 %.1f%%；"
               "vanilla stone：色数 %d · lumStd %.1f · 范围 %.0f · 1px 占比 %.0f%% · 邻差 %.1f · 纯2×2 %.1f%%。</div>"
               "<div class='pr'><b>本次低噪（12 个新面 m00 范围）</b>：色数 %d–%d · lumStd %.1f–%.1f · 范围 %.0f–%.0f · 1px 占比 %.0f–%.0f%% · 邻差 %.1f–%.1f · 纯2×2 %.1f–%.1f%%。</div>"
               "<div class='pr'><b>要点（每件 6 面平均）</b>：%s</div>"
               "</div>" % (
                   create_avg["colors"], create_avg["std"], create_avg["range"], create_avg["one_px"], create_avg["adj"], create_avg["pure2"],
                   vanilla_m["stone"]["colors"], vanilla_m["stone"]["std"], vanilla_m["stone"]["range"], vanilla_m["stone"]["one_px"], vanilla_m["stone"]["adj"], vanilla_m["stone"]["pure2"],
                   min(m["colors"] for m in nm), max(m["colors"] for m in nm),
                   min(m["std"] for m in nm), max(m["std"] for m in nm),
                   min(m["range"] for m in nm), max(m["range"] for m in nm),
                   min(m["one_px"] for m in nm), max(m["one_px"] for m in nm),
                   min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   min(m["pure2"] for m in nm), max(m["pure2"] for m in nm),
                   "；".join("%s 色数 %.0f→%.0f→%.0f，lumStd %.1f→%.1f→%.1f，1px %.0f%%→%.0f%%→%.0f%%，邻差 %.1f→%.1f→%.1f，纯2×2 %.1f%%→%.1f%%→%.1f%%，对称 LR %.0f%%→%.0f%%→%.0f%%"
                             % (piece_by_id[k]["short"],
                                v["old"]["colors"], v["prev"]["colors"], v["new"]["colors"],
                                v["old"]["std"], v["prev"]["std"], v["new"]["std"],
                                v["old"]["one_px"], v["prev"]["one_px"], v["new"]["one_px"],
                                v["old"]["adj"], v["prev"]["adj"], v["new"]["adj"],
                                v["old"]["pure2"], v["prev"]["pure2"], v["new"]["pure2"],
                                v["old"]["lr"] * 100, v["prev"]["lr"] * 100, v["new"]["lr"] * 100)
                             for k, v in piece_summary.items())))

    # 表 1：逐件逐面 —— 列：旧 / 上一版 / 本次 / Create 均值 / 石头
    out.append("<h3>逐件逐面（列：旧 / 上一版 / 本次低噪 / Create casing 均值 / vanilla stone）</h3>")
    out.append("<div class='scroll'><table><thead><tr>"
               "<th rowspan='2'>件</th><th rowspan='2'>面</th>")
    for grp in ("色数", "lumStd", "亮度范围", "1px 像素占比 %", "相邻明度差"):
        out.append("<th colspan='5' class='thgrp'>%s</th>" % grp)
    out.append("<th colspan='5' class='thgrp'>簇大小分布 · 本次（1 / 2 / 3 / 4 / 5+）%</th>"
               "<th colspan='3' class='thgrp'>对称 LR %</th></tr><tr>")
    for _ in range(5):
        out.append("<th class='subth'>旧</th><th class='subth'>上版</th><th class='subth'>本次</th>"
                   "<th class='subth'>Create</th><th class='subth'>石头</th>")
    out.append("<th class='subth'>1px</th><th class='subth'>2px</th><th class='subth'>3px</th><th class='subth'>4px</th><th class='subth'>5+</th>"
               "<th class='subth'>旧</th><th class='subth'>上版</th><th class='subth'>本次</th></tr></thead><tbody>")
    st = vanilla_m["stone"]
    for piece in PIECES:
        for face in FACES:
            mo = metrics[(piece["id"], face)]["old"]
            mp = metrics[(piece["id"], face)]["prev"]
            mn = metrics[(piece["id"], face)]["new"]
            cells = []
            for fld, fmt in (("colors", "%.0f"), ("std", "%.1f"), ("range", "%.0f"), ("one_px", "%.0f"), ("adj", "%.1f")):
                cells.append("<td class='p'>%s</td><td class='p'>%s</td><td class='p'><b>%s</b></td>"
                             "<td class='p'>%.1f</td><td class='p'>%.1f</td>"
                             % (fmt % mo[fld], fmt % mp[fld], fmt % mn[fld], create_avg[fld], st[fld]))
            p = m5(mn)
            out.append("<tr><td>%s</td><td class='num'>%s</td>%s<td class='p'>%s</td>"
                       "<td class='p'>%.0f</td><td class='p'>%.0f</td><td class='p'><b>%.0f</b></td></tr>"
                       % (piece["short"], face, "".join(cells), p,
                          mo["lr"] * 100, mp["lr"] * 100, mn["lr"] * 100))
    out.append("</tbody></table></div>")

    # 表 2：参照明细
    out.append("<h3>参照明细（Create 4 张 + Create 3 张均值 + vanilla 3 张）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th>参照</th><th>色数</th><th>L均值</th><th>lumStd</th><th>亮度范围</th>"
               "<th>1px %</th><th>簇分布 1 / 2 / 3 / 4 / 5+ %</th><th>相邻明度差</th><th>纯2×2 %</th><th>对称 LR / TB %</th></tr></thead><tbody>")
    def ref_row(lab, s):
        return ("<tr><td>%s</td><td class='num'>%d</td><td class='num'>%.0f</td><td class='num'>%.1f</td>"
                "<td class='num'>%.0f–%.0f</td><td class='num'>%.0f</td><td class='num'>%s</td>"
                "<td class='num'>%.1f</td><td class='num'>%.1f</td><td class='num'>%.0f / %.0f</td></tr>"
                % (lab, s["colors"], s["mean"], s["std"], s["min"], s["max"], s["one_px"], m5(s),
                   s["adj"], s["pure2"], s["lr"] * 100, s["tb"] * 100))
    for k in ("andesite_casing", "brass_casing", "copper_casing", "industrial_iron_block"):
        out.append(ref_row("Create · " + k, create_m[k]))
    av = dict(create_avg)
    out.append("<tr><td><b>Create 3 张均值</b>（andesite / brass / copper）</td>"
               "<td class='num'><b>%.1f</b></td><td class='num'><b>%.0f</b></td><td class='num'><b>%.1f</b></td>"
               "<td class='num'><b>%.0f</b></td><td class='num'><b>%.0f</b></td><td class='num'><b>%s</b></td>"
               "<td class='num'><b>%.1f</b></td><td class='num'><b>%.1f</b></td><td class='num'><b>%.0f / %.0f</b></td></tr>"
               % (av["colors"], av["mean"], av["std"], av["range"], av["one_px"], m5(av),
                  av["adj"], av["pure2"], av["lr"] * 100, av["tb"] * 100))
    for k in ("stone", "grass_block_top", "iron_block"):
        out.append(ref_row("vanilla · " + k, vanilla_m[k]))
    out.append("</tbody></table></div>")
    m15m = [all_metrics(new_mask_imgs[(p["id"], k, 15)]) for p in PIECES for k in ("side", "up", "down")]
    m15_one = (min(x["one_px"] for x in m15m), max(x["one_px"] for x in m15m))
    m15_14 = (min(x["s1"] + x["s2"] + x["s3"] + x["s4"] for x in m15m),
              max(x["s1"] + x["s2"] + x["s3"] + x["s4"] for x in m15m))
    m15_5 = (min(x["s5"] for x in m15m), max(x["s5"] for x in m15m))
    m15_pure = (min(x["pure2"] for x in m15m), max(x["pure2"] for x in m15m))
    out.append("<div class='dimtxt' style='margin-top:6px'>注：簇分布 = 精确色 4 连通分量按像素数归入 1 / 2 / 3 / 4 / 5+ 的像素占比（%）；"
               "「纯2×2」= 225 个 2×2 窗口里四格同色的比例（%），越低越不像大块纯色；"
               "「相邻明度差」= 水平 + 垂直相邻像素 Rec.709 亮度差的均值（越低越柔和）。</div>")
    out.append("<div class='dimtxt' style='margin-top:4px'><b>设计面 m15（无 mask 描边）对照</b>："
               "本次 6 个面函数 1px 像素占比 %.0f–%.0f%%、簇 1–4px 像素合计 %.0f–%.0f%%、5+ 占 %.0f–%.0f%%、纯 2×2 %.1f–%.1f%%；"
               "Create casing 3 张均值 1px 占比 %.0f%%、簇 1–4px 合计 %.0f%%、5+ 占 %.0f%%（andesite %.0f%% / brass %.0f%% / copper %.0f%%）；"
               "m00 表里 s5 偏高主要来自 mask 契约的 1px 描边 + 高光/暗线连成整圈，不是基准面本身的大块纯色。</div>"
               % (m15_one[0], m15_one[1], m15_14[0], m15_14[1], m15_5[0], m15_5[1], m15_pure[0], m15_pure[1],
                  create_avg["one_px"], 100.0 - create_avg["s5"], create_avg["s5"],
                  100.0 - create_m["andesite_casing"]["s5"], 100.0 - create_m["brass_casing"]["s5"],
                  100.0 - create_m["copper_casing"]["s5"]))

    # ── 六、校验断言 ──────────────────────────────────────────────────────
    out.append("<h2>六、校验断言</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>贴图</b>：96 张新 mask 贴图（2 件 × 3 面 × 16 mask）全部 16×16；全通道 ≤238（实际贴图最大 %.0f）；"
               "16 mask 输出互不相同；所有 mask 色数 ≤%d、纯 2×2 ≤%.1f%%。</div>"
               "<div class='pr'><b>12 个新面（m00）断言</b>：色数 %d–%d（6–10）；lumStd %.1f–%.1f（目标 30–60）；亮度范围 %.0f–%.0f（80–190）；"
               "1px 像素占比 %.0f–%.0f%%（≤40）；相邻明度差 %.1f–%.1f（≤30）；纯 2×2 %.1f–%.1f%%（≤9）；"
               "最大单色占比 %.1f–%.1f%%（≤50，证明不是大平涂）；孤立像素占比 %.0f–%.0f%%（≤35，非 salt-and-pepper）。</div>"
               "<div class='pr'><b>结构 / 大件</b>：每面大件 ≤1 且 ≥3×3（仅柜体 side 黄铜把手 3×4，其余 0 事件）；"
               "黄铜 b 只出现在把手与屋面压条 row10；柜体门缝 col11 / 高光 col12、顶盖缝 col9、屋面 rows 10/12/13 连续贯通；"
               "屋面 up 肋条 4px 周期带与 col15 暗带 → col0 亮带无缝断言通过。</div>"
               "<div class='pr'><b>mask 契约 / 连纹 / 幂等</b>：12 面 × 16 mask 逐边断言通过（未连接边 e 描边 + h/l/d 高光暗线；连接边字面量原样；cont rows 按 x0/x1 到边）；"
               "柜体 2×2×2 / 屋面 4×1×4 旧连纹 vs 新连纹出图，差异 %d / %d 像素，条文共边非整列 e 描边；"
               "只写本预览目录；连续两次运行全目录 SHA-256 一致；不改 src / 上一版试验板与生成器 / 不构建 / 不部署 / 不 commit。</div>"
               "</div>" % (
                   max(m["max"] for m in nm), max(m["colors"] for m in nm),
                   max(all_metrics(im)["pure2"] for im in new_mask_imgs.values()),
                   min(m["colors"] for m in nm), max(m["colors"] for m in nm),
                   min(m["std"] for m in nm), max(m["std"] for m in nm),
                   min(m["range"] for m in nm), max(m["range"] for m in nm),
                   min(m["one_px"] for m in nm), max(m["one_px"] for m in nm),
                   min(m["adj"] for m in nm), max(m["adj"] for m in nm),
                   min(m["pure2"] for m in nm), max(m["pure2"] for m in nm),
                   min(m["maxshare"] for m in nm), max(m["maxshare"] for m in nm),
                   min(m["iso"] for m in nm), max(m["iso"] for m in nm),
                   conn_result["v4_cabinet"]["diff"], conn_result["v4_roof_graphite"]["diff"]))
    out.append("</div></body></html>")

    html = "\n".join(out)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    # 8) manifest（幂等对照用）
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
