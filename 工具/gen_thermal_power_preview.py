#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_thermal_power_preview.py —— 火力发电机组（thermal_power_unit）整套美术/规格预览（2026-12-29）。

产物（都在 预览/火力发电-20261229/；单文件离线 HTML，图片全部内嵌 base64）：
  index.html
  preview_thermal_power_unit_main.png       前右 3/4（az=45  el=26）
  preview_thermal_power_unit_front_left.png 前左 3/4（az=-45 el=22）
  preview_thermal_power_unit_back.png       后左 3/4（az=135 el=22）
  preview_thermal_power_unit_back_right.png 后右 3/4（az=225 el=22）
  preview_v5s_parts.png                    12 件专属件 × 6 面贴图 + 2×2 平铺
  preview_machine_console_thermal_power_unit.png  中控台（复用现有控制台模型贴图）

不改 预览/火力发电-20261229/设计.md；不运行 gradle。
"""
import base64
import html
import io
import json
import math
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SUITE = os.path.join(ROOT, "预览", "新一系-火力发电-20261229")
WORK = os.path.join(SUITE, "_work", "thermal_power_unit")
OUT = os.path.join(ROOT, "预览", "火力发电-20261229")
TEXDIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations",
                      "textures", "block")

for p in (os.path.join(SUITE, "_shared"), HERE, WORK):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import kit  # noqa: E402
import render as RD  # noqa: E402
import parts as TP  # noqa: E402
import gen_thermal_power_assets as GA  # noqa: E402


def _font(size=14):
    for cand in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc",
                 r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.isfile(cand):
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_S = _font(12)
FONT_M = _font(15)
FONT_L = _font(20)


def hex_to_im(g, scale=4):
    arr = np.zeros((16, 16, 3), dtype=np.uint8)
    for y in range(16):
        for x in range(16):
            c = g[y][x]
            arr[y, x] = (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))
    return Image.fromarray(arr, "RGB").resize((16 * scale, 16 * scale), Image.NEAREST)


def png_b64(im, fmt="PNG"):
    buf = io.BytesIO()
    im.save(buf, format=fmt)
    return "data:image/%s;base64,%s" % (fmt.lower(), base64.b64encode(buf.getvalue()).decode("ascii"))


def save_png(im, name):
    path = os.path.join(OUT, name)
    im.save(path)
    return path


def label(d, xy, text, font=FONT_S, fill=(232, 226, 210)):
    d.text(xy, text, font=font, fill=fill)


# ═══════════════════════════════════════════════════════════════════════════
# 1. 机器渲染（套件 render.py）
# ═══════════════════════════════════════════════════════════════════════════
def render_machine():
    mj = json.load(open(os.path.join(WORK, "machine.json"), encoding="utf-8"))
    SP = RD.load_special("thermal_power_unit")
    errs, cells, report = RD.validate(mj, SP)
    if errs:
        raise SystemExit("机器校验失败: %s" % errs[:3])
    st = report["stats"]
    sx, sy, sz = st["size"]
    views = [
        ("main", "前右 3/4（az=45° el=26°：正面 + 东侧发电机）", 45.0, 26.0),
        ("front_left", "前左 3/4（az=135° el=22°：正面锅炉房 + 西端烟囱）", 135.0, 22.0),
        ("back", "背面 3/4（az=-45° el=22°：北立面 + 东侧）", -45.0, 22.0),
        ("back_right", "背面 3/4（az=225° el=22°：北立面 + 西端烟囱）", 225.0, 22.0),
    ]
    out = []
    for key, zh, az, el in views:
        im = RD.render_cells(cells, SP, (sx, sy, sz), az=az, el=el, W=820)
        fn = "preview_thermal_power_unit_%s.png" % key
        save_png(im, fn)
        out.append((key, zh, fn, im))
    return out, st, mj, SP


# ═══════════════════════════════════════════════════════════════════════════
# 2. 专属件贴图联络表
# ═══════════════════════════════════════════════════════════════════════════
FACES = ("north", "south", "east", "west", "up", "down")
FACE_ZH = {"north": "北/正面", "south": "南/背面", "east": "东", "west": "西", "up": "顶", "down": "底"}


def _conn_kind(p, face):
    c = p["conn"].get(face)
    return c


def _patch_mask(r, c, rows, cols, conn):
    """2D 拼接小块在 (r,c) 位置的连接 mask（bit: 上1 下2 左4 右8，与 V5.border_mask 一致）。"""
    m = 0
    if r > 0:
        m |= 1
    if r < rows - 1:
        m |= 2
    if c > 0:
        m |= 4
    if c < cols - 1:
        m |= 8
    if conn != "xy":
        m &= 12
    return m


def _conn_swatch(p, face):
    """连纹面的「已合并」外观：mask=0xF（全边连通，无边框描边）。"""
    conn = _conn_kind(p, face)
    return RD.sp_face(p, face, 0xF if conn == "xy" else 0xC)


def _conn_patch(p, face, rows, cols, px):
    """rows×cols 连纹拼接示意（每格按邻接 mask 取贴图，内部接缝无边框）。"""
    conn = _conn_kind(p, face)
    im = Image.new("RGB", (cols * px, rows * px), (20, 23, 26))
    for r in range(rows):
        for c in range(cols):
            g = RD.sp_face(p, face, _patch_mask(r, c, rows, cols, conn))
            im.paste(hex_to_im(g, px // 16), (c * px, r * px))
    return im


def parts_sheet():
    parts = TP.SPECIAL
    scale = 4
    s = 16 * scale
    gap = 8
    lab_w = 300
    cols = 7
    W = lab_w + cols * (s + gap) + gap
    row_h = s + 26
    H = 52 + len(parts) * row_h + 10
    im = Image.new("RGB", (W, H), (20, 23, 26))
    d = ImageDraw.Draw(im)
    label(d, (12, 10), "火力发电机组专属件（v5s_tpu_*，12 件）：每件 6 面独立手绘 16×16 + 连纹 2×2 拼接示意", FONT_M, (240, 196, 92))
    heads = ["北/正面", "南/背面", "东", "西", "顶", "底", "2×2 拼接"]
    for ci, h in enumerate(heads):
        label(d, (lab_w + ci * (s + gap) + gap, 28), h, FONT_S, (150, 170, 185))
    for ri, p in enumerate(parts):
        y = 52 + ri * row_h
        raw = p["tex"](None)
        label(d, (12, y + 6), "%s  v5s_%s" % (p["token"], p["pid"]), FONT_M, (235, 225, 205))
        label(d, (12, y + 28), p["zh"] + " / " + p["en"], FONT_S, (150, 170, 185))
        for ci, f in enumerate(FACES):
            # 连纹面展示「与邻块合并后」的样子（mask=0xF，去边框）；非连纹面保持 base 外观
            g = _conn_swatch(p, f) if f in p["conn"] else raw[f]
            tile = hex_to_im(g, scale)
            x = lab_w + ci * (s + gap) + gap
            im.paste(tile, (x, y))
        # 2×2 拼接：连纹面按邻接 mask 真正拼成一块（内部无描边）
        if "north" in p["conn"]:
            tile = _conn_patch(p, "north", 2, 2, s // 2)
        else:
            g = raw["north"]
            t = hex_to_im(g, 2)
            tile = Image.new("RGB", (s, s), (0, 0, 0))
            tile.paste(t, (0, 0)); tile.paste(t, (16, 0))
            tile.paste(t, (0, 16)); tile.paste(t, (16, 16))
        im.paste(tile, (lab_w + 6 * (s + gap) + gap, y))
    save_png(im, "preview_v5s_parts.png")
    return im, parts, scale


def merge_sheet():
    """连纹拼接示意：bpl 阶梯基座（顶面 2×2 + 南立面 3×1）+ chm 专用烟囱筒身（北立面 2×3 + 顶面 2×2）。"""
    P = {p["token"]: p for p in TP.SPECIAL}
    px = 80
    im = Image.new("RGB", (860, 356), (20, 23, 26))
    d = ImageDraw.Draw(im)
    label(d, (12, 10), "连纹拼接示意：bpl 红砖基座（阶梯 3D 大块）+ chm 专用烟囱筒身（烟熏红砖，2×2 断面 × 3 层）", FONT_M, (240, 196, 92))
    x = 20
    label(d, (x, 40), "bpl 顶面 2×2（无缝铺石）", FONT_S, (150, 170, 185))
    im.paste(_conn_patch(P["bpl"], "up", 2, 2, px), (x, 60))
    x += 2 * px + 28
    label(d, (x, 40), "bpl 南立面 3×1（石压顶/砖身/石基脚）", FONT_S, (150, 170, 185))
    im.paste(_conn_patch(P["bpl"], "south", 1, 3, px), (x, 60))
    label(d, (x, 60 + px + 10), "底 3 盒：满格石基 + 内收 1px 砖身 + 外挑石压顶", FONT_S, (190, 180, 160))
    label(d, (x, 60 + px + 30), "四面 + 顶底 xy 连纹 ⇒ 整片 13×6 基座读作一块", FONT_S, (190, 180, 160))
    x += 3 * px + 28
    label(d, (x, 40), "chm 北立面 2×3（2×2 断面竖叠）", FONT_S, (150, 170, 185))
    im.paste(_conn_patch(P["chm"], "north", 3, 2, px), (x, 60))
    x += 2 * px + 28
    label(d, (x, 40), "chm 顶面 2×2", FONT_S, (150, 170, 185))
    im.paste(_conn_patch(P["chm"], "up", 2, 2, px), (x, 60))
    label(d, (x, 60 + 2 * px + 12), "熏黑砖专用色 + 烟熏竖痕", FONT_S, (190, 180, 160))
    label(d, (x, 60 + 2 * px + 32), "比原版红砖墙深一档的烟熏红砖，无逐块横带", FONT_S, (190, 180, 160))
    save_png(im, "preview_v5s_merge.png")
    return im


# ═══════════════════════════════════════════════════════════════════════════
# 3. 非 v5 方块贴图合成图
# ═══════════════════════════════════════════════════════════════════════════
def block_sheet(title, items, name, scale=8):
    s = 16 * scale
    gap = 14
    W = gap + len(items) * (s + gap)
    H = 46 + s + 46
    im = Image.new("RGB", (W, H), (20, 23, 26))
    d = ImageDraw.Draw(im)
    label(d, (12, 10), title, FONT_M, (240, 196, 92))
    for i, (label_txt, g) in enumerate(items):
        x = gap + i * (s + gap)
        tile = hex_to_im(g, scale)
        im.paste(tile, (x, 40))
        d.rectangle([x - 1, 39, x + s, 40 + s], outline=(60, 70, 78))
        label(d, (x, 40 + s + 6), label_txt, FONT_S, (215, 208, 192))
    save_png(im, name)
    return im


def blocks_sheets():
    out = {}
    # 中控台：复用既有 machine_console_{neutral,clean,steel} 模型贴图
    def load_tex(n):
        im = Image.open(os.path.join(TEXDIR, n + ".png")).convert("RGB")
        if im.size != (16, 16):
            im = im.resize((16, 16), Image.NEAREST)
        arr = np.array(im)
        return [[("#%02x%02x%02x" % tuple(arr[y, x])) for x in range(16)] for y in range(16)]

    items = [
        ("north 正面（屏幕）", load_tex("v4_console_front")),
        ("south 背面", load_tex("v4_console_back")),
        ("east 侧面", load_tex("v4_console_side")),
        ("west 侧面", load_tex("v4_console_side")),
        ("up 顶", load_tex("v4_console_top")),
        ("down 底", load_tex("v4_console_bottom")),
    ]
    out["machine_console_thermal_power_unit"] = block_sheet(
        "machine_console_thermal_power_unit 火力发电机组中控台（复用现有控制台模型，4 朝向 × 3 材质 = 12 变体）",
        items, "preview_machine_console_thermal_power_unit.png")
    return out


# ═══════════════════════════════════════════════════════════════════════════
# 4. 燃料 → 发电量函数表（设计定稿 §3）
# ═══════════════════════════════════════════════════════════════════════════
BASE = 64000           # 2026-12-29 用户裁定 ×4：16000 → 64000（电池大幅上调，火电加强）
EXP = 1.2
S_FIXED = 128          # 固定并炉倍率（2026-12-29 用户裁定：取消燃烧室拓建）
P_MAX = 8192           # 额定输出上限 ×4：2048 → 8192 FE/t


def jround(x):
    """Java Math.round(double) 口径：floor(x + 0.5)（与 Python 银行家舍入不同）。"""
    return int(math.floor(x + 0.5))


def energy(b):
    return jround(BASE * (b / 1600.0) ** EXP)


def calc(b, n=None):
    e = energy(b)
    s = S_FIXED
    d = max(1, jround(b / float(s)))
    p = jround(e / float(d))
    if p > P_MAX:
        d = int(math.ceil(e / float(P_MAX)))
        p = jround(e / float(d))
    return e, d, p


def fuel_rows():
    fuels = [("煤炭", "minecraft:coal", 1600),
             ("煤炭块", "minecraft:coal_block", 16000),
             ("岩浆（1000 mB）", "minecraft:lava", 20000),
             ("竹子", "minecraft:bamboo", 50),
             ("木棍 / 树苗", "minecraft:stick / sapling", 100),
             ("木板", "minecraft:planks", 300),
             ("木船", "minecraft:boat", 1200),
             ("烈焰棒", "minecraft:blaze_rod", 2400),
             ("干海带块", "minecraft:dried_kelp_block", 4000)]
    rows = []
    for zh, fid, b in fuels:
        e = energy(b)
        _e, d, p = calc(b)
        rows.append((zh, fid, b, e, p, d))
    return rows


# ═══════════════════════════════════════════════════════════════════════════
# 5. HTML
# ═══════════════════════════════════════════════════════════════════════════
CSS = """
:root{--bg:#12100d;--panel:#1c1814;--panel2:#252019;--line:#3a3026;--tx:#f0e7d4;--dim:#b3a48c;
--brick:#a34a33;--brick2:#9b5643;--orange:#c4602a;--brass:#d6a75c;--cream:#e9dcc0;--teal:#6fb3c9}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.7 "Microsoft YaHei","Segoe UI",sans-serif}
header{padding:34px 32px 26px;background:linear-gradient(135deg,#3a1812 0%,#1c1814 55%,#12100d 100%);border-bottom:3px solid var(--brick2)}
h1{margin:0 0 8px;font-size:28px;letter-spacing:.04em}
h2{margin:38px 0 14px;font-size:20px;border-left:5px solid var(--orange);padding-left:12px}
h3{margin:18px 0 8px;font-size:16px;color:var(--brass)}
.sub{color:var(--dim);max-width:1150px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.badge{font-size:12px;border:1px solid var(--line);border-radius:18px;padding:3px 12px;color:var(--brass);background:#1c1814}
.badge.ok{color:#8fd08a;border-color:#38543a}
.wrap{max-width:1480px;margin:0 auto;padding:0 24px 80px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
@media(max-width:900px){.grid2,.grid3{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px;overflow:hidden}
.card img{width:100%;display:block;border-radius:6px;background:#0d0c0a}
.cap{font-size:12px;color:var(--dim);margin-top:6px}
table{border-collapse:collapse;width:100%;margin:8px 0;font-size:13px;background:var(--panel)}
th,td{border:1px solid var(--line);padding:6px 10px;text-align:left}
th{background:var(--panel2);color:var(--brass)}
td.num{text-align:right;font-variant-numeric:tabular-nums}
code{background:#2a2119;color:var(--cream);padding:1px 6px;border-radius:4px;font-family:Consolas,monospace}
pre{background:#0d0c0a;border:1px solid var(--line);border-radius:8px;padding:12px;overflow:auto;font-size:12px;line-height:1.45;color:#e6dcc8}
.pill{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:14px;padding:2px 10px;margin:2px 4px 2px 0;color:var(--dim);background:#1c1814}
.pill b{color:var(--tx)}
.note{background:#241a14;border:1px solid #5a3a22;border-radius:8px;padding:10px 14px;color:#f0c9a2;margin:10px 0}
.hero{display:grid;grid-template-columns:1.4fr 1fr;gap:16px}
@media(max-width:1000px){.hero{grid-template-columns:1fr}}
.ports td:first-child{font-weight:700;color:var(--brass)}
.small{font-size:12px;color:var(--dim)}
img.zoom{image-rendering:pixelated}
footer{margin-top:40px;color:var(--dim);font-size:12px;border-top:1px solid var(--line);padding-top:14px}
h2.fixhead{margin-top:30px;border-left:5px solid var(--brick2);background:linear-gradient(90deg,#2a1611 0%,#1c1814 55%,transparent 100%);padding:8px 12px;border-radius:0 8px 8px 0}
.fixlead{color:var(--cream);background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:12px 0 4px}
.fixcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:16px 0}
.fixcard h3{margin:0 0 10px;font-size:17px;color:var(--brass)}
.ba{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:8px 0 6px}
@media(max-width:900px){.ba{grid-template-columns:1fr}}
.ba .box{border:1px solid var(--line);border-radius:8px;padding:10px 12px;background:var(--panel2)}
.ba .box h4{margin:0 0 6px;font-size:13px;letter-spacing:.06em}
.ba .box p{margin:0;color:var(--cream)}
.ba .before{border-left:4px solid #8a4a3a}
.ba .before h4{color:#e08a6a}
.ba .after{border-left:4px solid #4f7a4a}
.ba .after h4{color:#8fd08a}
.why{color:var(--dim);margin:8px 0 4px}
.why b{color:var(--brass)}
.tag{display:inline-block;font-size:11px;font-weight:700;border-radius:4px;padding:1px 7px;margin-left:6px;vertical-align:2px;letter-spacing:0}
.tag.fixed{background:#223d20;color:#8fd08a;border:1px solid #38543a}
.tag.todo{background:#472812;color:#f0c9a2;border:1px solid #7a4a22}
.fixlist{list-style:none;padding:0;margin:8px 0 0}
.fixlist li{border-top:1px solid var(--line);padding:9px 0}
.fixlist li:first-child{border-top:0}
.fixlist .q{color:var(--cream);font-weight:700}
.fixlist .q .pri{display:inline-block;min-width:26px;font-size:11px;color:var(--brass);border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-right:6px;text-align:center}
.fixlist .a{color:var(--dim)}
.fixlist .a b{color:#8fd08a}
.fixlist.todo .q{color:#f0c9a2}
.fixlist.todo .a b{color:#f0c9a2}
svg.diagram{width:100%;height:auto;display:block;background:#0d0c0a;border:1px solid var(--line);border-radius:8px;margin:10px 0 6px}
.statuscard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}
.statuscard ul{padding-left:18px;margin:6px 0;color:var(--cream)}
.statuscard li{margin:3px 0}
"""


def _svg_chimney():
    """内置示意图：2×2 烟囱拼形「修前（风车/空洞）vs 修后（对称圆）」。纯内联 SVG。"""
    return (
        "<svg class='diagram' viewBox='0 0 900 350' role='img' aria-label='烟囱 2×2 拼形修前 vs 修后' "
        "xmlns='http://www.w3.org/2000/svg' font-family='Microsoft YaHei,Segoe UI,sans-serif'>"
        "<rect width='900' height='350' fill='#0d0c0a'/>"
        # ── 左：修前 ──
        "<rect x='12' y='12' width='430' height='326' rx='10' fill='#1c1814' stroke='#3a3026'/>"
        "<text x='28' y='40' fill='#e08a6a' font-size='17' font-weight='700'>修前</text>"
        "<text x='28' y='63' fill='#b3a48c' font-size='12.5'>蓝图桌一转 / 朝东 · 西 · 北随手放：四个 1/4 圆各指错角</text>"
        "<g fill='none' stroke='#3a3026' stroke-width='1.5' stroke-dasharray='5 4'>"
        "<rect x='127' y='80' width='100' height='100'/><rect x='227' y='80' width='100' height='100'/>"
        "<rect x='127' y='180' width='100' height='100'/><rect x='227' y='180' width='100' height='100'/></g>"
        # 风车：四块四分之一圆各自落在错角（外边上）
        "<path d='M143,80 A84,84 0 0 0 227,164 L227,80 Z' fill='#a34a33' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<path d='M327,96 A84,84 0 0 0 243,180 L327,180 Z' fill='#96422f' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<path d='M311,280 A84,84 0 0 0 227,196 L227,280 Z' fill='#8b3c2b' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<path d='M127,264 A84,84 0 0 0 211,180 L127,180 Z' fill='#a34a33' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<circle cx='227' cy='180' r='13' fill='none' stroke='#c4602a' stroke-width='2' stroke-dasharray='4 4'/>"
        "<text x='28' y='304' fill='#e08a6a' font-size='14' font-weight='700'>拼成「风车」：四块各转各的，中间漏空</text>"
        "<text x='28' y='324' fill='#b3a48c' font-size='11.5'>以前只有朝南（蓝图原朝向）勉强凑合；角的阶梯左右不对称，朝南也是歪圆</text>"
        # ── 右：修后 ──
        "<rect x='458' y='12' width='430' height='326' rx='10' fill='#1c1814' stroke='#3a3026'/>"
        "<text x='474' y='40' fill='#8fd08a' font-size='17' font-weight='700'>修后</text>"
        "<text x='474' y='63' fill='#b3a48c' font-size='12.5'>N / E / S / W 随便放、甚至混着放：都是同一个对称圆</text>"
        "<g fill='none' stroke='#3a3026' stroke-width='1.5' stroke-dasharray='5 4'>"
        "<rect x='573' y='80' width='100' height='100'/><rect x='673' y='80' width='100' height='100'/>"
        "<rect x='573' y='180' width='100' height='100'/><rect x='673' y='180' width='100' height='100'/></g>"
        # 对称圆：四块四分之一圆都朝 2×2 的中心（半径 88/100 ≈ 14px，外缘距方块边界 2px）
        "<path d='M585,180 A88,88 0 0 1 673,92 L673,180 Z' fill='#a34a33' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<path d='M673,92 A88,88 0 0 1 761,180 L673,180 Z' fill='#96422f' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<path d='M585,180 A88,88 0 0 0 673,268 L673,180 Z' fill='#8b3c2b' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<path d='M673,268 A88,88 0 0 0 761,180 L673,180 Z' fill='#a34a33' stroke='#6a3a2c' stroke-width='1.5'/>"
        "<text x='474' y='304' fill='#8fd08a' font-size='14' font-weight='700'>四块拼成一个对称圆筒（半径约 14px）</text>"
        "<text x='474' y='324' fill='#b3a48c' font-size='11.5'>烟囱帽约 17px 未改（盖沿相对筒身外挑约 3px）；底座 13×6 四向逐像素核对「只有外露边内收 1px」</text>"
        "</svg>"
    )


def _svg_bricks(x0, y0, w=200, h=100):
    """两块相邻砖面（连续砖缝）：x0 起宽 w、y0 起高 h。"""
    s = ["<rect x='%d' y='%d' width='%d' height='%d' fill='#a34a33'/>" % (x0, y0, w, h)]
    lines = []
    for dy in (25, 50, 75):
        lines.append("<line x1='%d' y1='%d' x2='%d' y2='%d'/>" % (x0, y0 + dy, x0 + w, y0 + dy))
    for a, b, offs in ((0, 25, (40, 100, 160)), (25, 50, (15, 70, 125, 180)),
                       (50, 75, (40, 100, 160)), (75, 100, (15, 70, 125, 180))):
        for ox in offs:
            if ox < w:
                lines.append("<line x1='%d' y1='%d' x2='%d' y2='%d'/>" % (
                    x0 + ox, y0 + a, x0 + ox, y0 + b))
    s.append("<g stroke='#5a2f24' stroke-width='2'>" + "".join(lines) + "</g>")
    return "".join(s)


def _svg_conn():
    """内置示意图：连纹方向「修前（接缝画到对面西边）vs 修后（画在东边连上邻居）」。纯内联 SVG。"""
    def panel(px, x0, title, title_col, sub, connected, west_border, join_col, cap1, cap2, small):
        out = [
            "<rect x='%d' y='12' width='430' height='276' rx='10' fill='#1c1814' stroke='#3a3026'/>" % px,
            "<text x='%d' y='40' fill='%s' font-size='16' font-weight='700'>%s</text>" % (px + 16, title_col, title),
            "<text x='%d' y='62' fill='#b3a48c' font-size='12.5'>%s</text>" % (px + 16, sub),
            # 西边空格（没邻居）
            "<rect x='%d' y='78' width='100' height='100' fill='#14110e' stroke='#3a3026' stroke-width='1.5' stroke-dasharray='5 4'/>" % (x0 - 100),
            "<text x='%d' y='133' text-anchor='middle' fill='#6b5f50' font-size='13'>空</text>" % (x0 - 50),
            _svg_bricks(x0, 78),
            # 本方块 + 东邻居 轮廓
            "<rect x='%d' y='78' width='100' height='100' fill='none' stroke='#6a5a48' stroke-width='1.5'/>" % x0,
            "<rect x='%d' y='78' width='100' height='100' fill='none' stroke='#6a5a48' stroke-width='1.5'/>" % (x0 + 100),
        ]
        if west_border:
            out.append("<rect x='%d' y='78' width='8' height='100' fill='#2e1a12'/>" % x0)
        if not connected:
            # 断开：两块之间一道深色边，连纹却落到了对面（西）边
            out.append("<rect x='%d' y='78' width='8' height='100' fill='#2e1a12'/>" % (x0 + 96))
            out.append("<line x1='%d' y1='72' x2='%d' y2='184' stroke='#c4602a' stroke-width='3' stroke-dasharray='5 4'/>" % (x0, x0))
        else:
            # 连上：接缝就在东边（挨着邻居）
            out.append("<line x1='%d' y1='72' x2='%d' y2='184' stroke='#8fd08a' stroke-width='3' stroke-dasharray='5 4'/>" % (x0 + 100, x0 + 100))
        out += [
            "<text x='%d' y='196' text-anchor='middle' fill='#b3a48c' font-size='11.5'>西·没邻居</text>" % (x0 - 50),
            "<text x='%d' y='196' text-anchor='middle' fill='#b3a48c' font-size='11.5'>本方块</text>" % (x0 + 50),
            "<text x='%d' y='196' text-anchor='middle' fill='#b3a48c' font-size='11.5'>东·同款邻居</text>" % (x0 + 150),
            "<text x='%d' y='222' fill='%s' font-size='12.5' font-weight='700'>%s</text>" % (px + 16, join_col, cap1),
            "<text x='%d' y='246' fill='#b3a48c' font-size='12'>%s</text>" % (px + 16, cap2),
            "<text x='%d' y='270' fill='#8a7d68' font-size='11'>%s</text>" % (px + 16, small),
        ]
        return "".join(out)

    return (
        "<svg class='diagram' viewBox='0 0 900 300' role='img' aria-label='连纹方向修前 vs 修后' "
        "xmlns='http://www.w3.org/2000/svg' font-family='Microsoft YaHei,Segoe UI,sans-serif'>"
        "<rect width='900' height='300' fill='#0d0c0a'/>"
        + panel(12, 177, "修前（北面 / 南面贴图左右镜像）", "#e08a6a",
                "东边有同款邻居：连纹接缝却画在西边（对面）", False, False, "#e08a6a",
                "✗ 东边有邻居，接缝却画在西边（对面）",
                "→ 结果东边反而断开留缝，西边白白连向空气",
                "所有 v5 方块的北/南面都受影响；东/西/顶/底本来就对")
        + panel(458, 623, "修后（北/南面贴图坐标左右反写）", "#8fd08a",
                "同样东边有邻居：砖缝顺着连到东边", True, True, "#8fd08a",
                "✓ 接缝就画在东边，和邻居连成一体",
                "→ 砖缝跨过方块边界连续过去；西边外边正常收口",
                "273 件 / 39,728 个状态逐态核对：修前 18,560 错，修后 0")
        + "</svg>"
    )


def _fixes_section():
    """2026-12-29 修复速览（人话版）。返回 HTML 片段列表；纯静态、幂等。"""
    F = []
    F.append("<h2 class='fixhead' id='fixes-20261229'>本次修复 · 修了什么、发现了什么问题（2026-12-29）</h2>")
    F.append("<div class='fixlead'>这一节写给玩家和服主：上一轮修火力发电机组时，顺手发现并修好了一批"
             "「看着能用、方向一换就露馅」的问题，也有审查出来的实际毛病。每条都是"
             "<b>以前怎样 → 现在怎样</b>，技术原因用一两句话带过；<span class='tag todo'>待确认</span> 的条目是还没改、等你拍板的，不算已修。</div>")

    # ── 1 / 烟囱与拼形 ─────────────────────────────────────────────────────
    F.append("<div class='fixcard'>"
             "<h3>1 · 烟囱、烟囱帽、红砖基座：换个朝向就拼不起来 <span class='tag fixed'>已修</span></h3>"
             "<div class='ba'>"
             "<div class='box before'><h4>以前</h4><p>烟囱和底座拼形只有蓝图原朝向（朝南）看起来正常。"
             "用 Create 蓝图桌把整张蓝图一转，或者自己一格一格放着朝东/西/北时，2×2 烟囱的四块四分之一圆"
             "各指各的错角（拼成风车 / 中间空洞）；底座该内收的外露边反而齐平、该齐平的连接边反而内收，接缝就裂开了。</p></div>"
             "<div class='box after'><h4>现在</h4><p>四个朝向（N / E / S / W）随便放、甚至混着放，都能拼成同一个对称圆。"
             "烟囱角重画成左右镜像对称的四分之一圆（筒身往里收 2px：半径约 14px；烟囱帽约 17px 未改、盖沿外挑约 3px）；"
             "底座 13×6 整片按四个朝向逐像素核对过「只有外露边内收 1px」。顺带修好了旧的 12 件终局拼形件"
             "（比如 <code>vd_foot</code> 朝东/西/南时同样错位）。</p></div></div>"
             "<p class='why'><b>为什么：</b>形状本来是「按方块朝向预旋过一遍」的，拼形旋转又按世界方向算了一遍 —— "
             "等于转了两遍，只有朝南时两遍刚好抵消；另外烟囱角的阶梯本来左右就不对称，所以朝南拼出来也是歪的「风车圆」。"
             "现在形状统一只按世界方向算，模型自己扣掉方块朝向。</p>"
             + _svg_chimney() +
             "<div class='cap'>图 1：2×2 烟囱断面对比 —— 修前四块四分之一圆各指错角（风车 + 中间空洞），修后四块拼成一个对称圆筒；朝向随便放都一样。</div>"
             "<p class='small'>细节：修后 <code>gen_v5_shapes</code> 只按世界方向取四分之一圆 / <code>shape_boxes</code>，"
             "模型按 facing 反向旋转；独立自测核对 2×2 烟囱外露 mask {9,3,12,6} 全为 corner、对角 rot 差 2、四角顺时针依次 +1，"
             "底座 mask=1（edge）仅北 z0 内收 1px、mask=3（corner）北 z0 + 东 x1 各内收 1px。</p>"
             "</div>")

    # ── 2 / 连纹方向 ───────────────────────────────────────────────────────
    F.append("<div class='fixcard'>"
             "<h3>2 · 很多方块的「纹理合并」（连纹）方向反了 <span class='tag fixed'>已修</span></h3>"
             "<div class='ba'>"
             "<div class='box before'><h4>以前</h4><p>游戏里所有 v5 方块的北面 / 南面贴图都是左右镜像的。"
             "125 件会连纹的方块（273 件 v5 方块里的 108 件带朝向连纹 + 13 件拼形 + 5 件折板顶）连纹贴到了对面边 —— "
             "东边有邻居，接缝却画在西边。</p></div>"
             "<div class='box after'><h4>现在</h4><p>北 / 南面贴图坐标左右反写，重新生成了 4038 个 v5 模型。"
             "新增独立校验脚本，照 Minecraft 真实的顶点顺序逐个状态核对全部 273 件 / 39,728 个状态："
             "修前 18,560 个状态错、125 件坏，修后 <b>0 / 0</b>（脚本还带「故意注入错误必须报红」的自证）。</p></div></div>"
             "<p class='why'><b>为什么：</b>Minecraft 里北面 / 南面贴图的「左右」和预览工具是反的，"
             "生成器把预览的贴图坐标原样写进模型，没做抵消。</p>"
             + _svg_conn() +
             "<div class='cap'>图 2：东侧有同款邻居时 —— 修前接缝画到对面西边（东边邻居反而断开），修后接缝画在东边、砖缝跨边界连续。</div>"
             "<p class='small'>备注：v4 的 26 件连纹一直是对的（本来就是 MC 口径），不受这次影响；"
             "校验脚本 <code>工具/check_v5_conn_facing.py</code> 不复用生成器的 mask 算术，而是按 Minecraft 1.21.1 FaceBakery 逐顶点模拟。</p>"
             "</div>")

    # ── 3 / 智能气体管道 ───────────────────────────────────────────────────
    F.append("<div class='fixcard'>"
             "<h3>3 · 智能气体管道以前只有一根直管模型 <span class='tag fixed'>已修</span></h3>"
             "<div class='ba'>"
             "<div class='box before'><h4>以前</h4><p><code>gas_smart_pipe</code> 只有「轴 x / y / z」6 个状态，"
             "套同一个直管模型：不随连接方向长臂、不封口、也没有孤立朝向。</p></div>"
             "<div class='box after'><h4>现在</h4><p>和普通气体管同款的六向连接臂 + 死端法兰 + 孤立态"
             "（放置时开口对人，<code>iso_x</code>）+ 旋转 / 镜像 + 扳手翻转。23 条选择器、16 个模型、"
             "140 个可达状态逐态审计 0 问题；4 张贴图 md5 与改前完全一致（只改建模，没动美术）；"
             "连接 / 共面 / 跨格接缝校验全过；选气 GUI 19 档功能不变。</p></div></div>"
             "</div>")

    # ── 4 / 火力发电机审查发现 ─────────────────────────────────────────────
    F.append("<div class='fixcard'>"
             "<h3>4 · 火力发电机审查发现了什么、怎么修的 <span class='tag fixed'>已修</span></h3>"
             "<ul class='fixlist'>"
             "<li><div class='q'><span class='pri'>P1</span>生存模式拿镐挖结构件不掉落</div>"
             "<div class='a'>12 个 <code>v5s_tpu_*</code> 结构件没进镐的挖掘标签，而方块要求「正确工具才掉落」"
             "⇒ 拆一块少一块、蓝图 190 格回收不了。<b>现在：</b>12 件都加进标签，并交给生成器 "
             "<code>gen_thermal_power_assets.py</code> 维护，重跑不会漏。</div></li>"
             "<li><div class='q'>界面文字全写死中文</div>"
             "<div class='a'>英文客户端打开全是中文。<b>现在：</b>改成语言键，中英各新增 36 条键"
             "（护目镜、状态提示一起）。</div></li>"
             "<li><div class='q'>岩浆桶用完后空桶卡住唯一进料口</div>"
             "<div class='a'>机器物品口只进不出，空桶留在燃料槽里，漏斗再也塞不进新燃料。"
             "<b>现在：</b>剩余物（空桶等）直接弹出机器外，不再占燃料槽。</div></li>"
             "<li><div class='q'>畸形液体燃料配方会让机器报错</div>"
             "<div class='a'>别的模组 / 数据包塞进没有流体配料的 <code>liquid_burning</code> 配方会抛异常。"
             "<b>现在：</b>先判空，坏配方直接跳过。</div></li>"
             "<li><div class='q'>跨区块拆结构还能继续烧</div>"
             "<div class='a'>远处结构所在区块没加载时，成型状态没被清掉，机器照烧。"
             "<b>现在：</b>区块没加载就清成型态，必须「校验过且成型」才烧料发电。</div></li>"
             "<li><div class='q'>同步 / 小毛病</div>"
             "<div class='a'>起烧那一瞬间的数值最多晚 1 秒才同步给护目镜 / 界面、外部抽电最多晚 1 秒落盘、"
             "几个死字段和过期注释。<b>现在：</b>已修 / 已清。</div></li>"
             "</ul>"
             "<h3 style='margin-top:16px'>还没改的（待拍板，不算已修） <span class='tag todo'>待确认</span></h3>"
             "<ul class='fixlist todo'>"
             "<li><div class='q'>设计.md 还是旧稿</div>"
             "<div class='a'>写着燃烧室、<code>S=16×N</code>、<code>machine_power_out_port</code>、14 件结构件、13×8×6 等；"
             "实现是取消燃烧室 / 固定 S=128 / 复用 <code>machine_fe_port</code> / 12 件 / 13×9×6。"
             "<b>待确认：</b>以哪边为准、设计稿何时更新。</div></li>"
             "<li><div class='q'>中控台配方研究前置（rank3）与设计「低门禁」不一致</div>"
             "<div class='a'><b>待确认：</b>是降门禁还是改设计。</div></li>"
             "<li><div class='q'>手册 / JEI 写「液体燃料每次 1000 mB」</div>"
             "<div class='a'>实际按配方量缩放。<b>待确认：</b>改文案还是改行为。</div></li>"
             "</ul>"
             "</div>")

    # ── 5 / 当前状态 ───────────────────────────────────────────────────────
    F.append("<div class='fixcard'>"
             "<h3>5 · 当前状态（截至 2026-12-29）</h3>"
             "<div class='statuscard' style='margin:6px 0 0'>"
             "<ul>"
             "<li><b>构建通过：</b><code>bash 工具/构建并自证.sh</code> 通过，自测 <b>15,785 条断言 / 0 失败</b>"
             "（新增第 168 组 29 条：pickaxe、i18n、连纹方向、拼形 facing 无关性 / 2×2 烟囱 / 底座内收、各修复源码钉；"
             "模型总数校准 7161 → 6712）。</li>"
             "<li><b>新 jar：</b><code>build/libs/unit_operations-1.0.0.jar</code>，md5 "
             "<code>c77efd716ae63a97f74ea7b3c9e208bb</code>。<b>还没部署</b>（游戏内仍是 09:30 那版旧 jar），"
             "<b>还没实机进游戏看</b>；本页预览图已按修复后重新生成。</li>"
             "<li><b>离线校验全过：</b><code>check_v5_conn_facing</code> 273 件 / 39,728 状态 0 违规；"
             "<code>check_gas_pipe_uv</code> / <code>check_gas_pipe_zfight</code> / <code>check_gas_smart_pipe_filter</code> 7/7 / "
             "<code>check_gas_isolation</code> 17/17 / <code>check_blockstates</code> 468 / "
             "<code>check_model_faces</code> / <code>check_model_uv</code> 6712 模型 / <code>check_lang_keys</code> 全过。</li>"
             "</ul></div></div>")
    return F


def build_html(views, st, mj, parts_sheet_im, parts, sheets, merge_sheet_im):
    zh = html.escape(mj["zh"])
    H = []
    H.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>火力发电机组 thermal_power_unit · 美术与规格预览</title>"
             "<style>%s</style></head><body>" % CSS)
    H.append("<header><div class='wrap'><h1>火力发电机组 <span style='color:var(--brass)'>thermal_power_unit</span></h1>"
             "<div class='sub'>红砖 1970s 卧式火电站 · 13×9×6（x0..12 / y0..8 / z0..5）· 锅炉 + 汽轮机 + 发电机 + 大烟囱 · "
             "固定并炉倍率 <b>S = 128</b> · 额定上限 <b>8192 FE/t</b>（无燃烧室拓建）</div>"
             "<div class='badges'>"
             "<span class='badge ok'>校验通过 13×9×6 · 非空气 %d/702</span>"
             "<span class='badge'>专属件 12 件（v5s_tpu_*）· 机身=原版 minecraft:bricks</span>"
             "<span class='badge'>模型盒子 %d</span>"
             "<span class='badge'>接口 4（CONTROLLER / ITEM_IN / FLUID_IN / FE）</span>"
             "<span class='badge'>无 STRESS / 无 GAS</span>"
             "<span class='badge ok'>2026-12-29 修复：烟囱拼形 · 连纹方向 · 智能气管 · 火电审查 → 见下方新章节</span>"
             "</div></div></header><div class='wrap'>" % (st["n_solid"], st["n_boxes"]))

    # 新增：本次修复速览（放在页首、原有章节之前；锚点 #fixes-20261229）
    H.extend(_fixes_section())

    # 一、机器外观
    H.append("<h2>一、机器外观（13×9×6 卧式红砖电站）</h2>")
    H.append("<div class='hero'>")
    main = views[0]
    H.append("<div class='card'><img src='%s' alt='前右 3/4'><div class='cap'>%s</div></div>" % (
        png_b64(main[3], "JPEG"), html.escape(main[1])))
    H.append("<div><div class='card'><img src='%s' alt='前左 3/4'><div class='cap'>%s</div></div></div>" % (
        png_b64(views[1][3], "JPEG"), html.escape(views[1][1])))
    H.append("</div>")
    H.append("<div class='grid3' style='margin-top:14px'>")
    for v in (views[2], views[3]):
        H.append("<div class='card'><img src='%s' alt='%s'><div class='cap'>%s</div></div>" % (
            png_b64(v[3], "JPEG"), html.escape(v[1]), html.escape(v[1])))
    H.append("<div class='card' style='padding:16px'><h3 style='margin-top:0'>看点</h3>"
             "<ul style='padding-left:18px;margin:0;color:var(--cream)'>"
             "<li><b>卧式长条</b>：机身长 13 格、含基座高 5 格（长 ≥ 2×高），贴地稳重。</li>"
             "<li><b>简易圆筒烟囱</b>：西端 x0..1 / z0..1，chm 每个角 5 盒阶梯圆角（满高 16px，外角 5 级小台阶 4/8/10/12/14px，半径约 14px、外缘距方块边界 2px），"
             "2×2 断面自动拼成圆筒状实心烟囱（y2..7 共 6 层，贯穿屋面直上）；"
             "y8 顶部 chc 为平圆盘帽（4 盒阶梯圆盘，半径约 17px 未改，比内收后的筒身约 14px 大约 3px → 平圆盘盖沿外挑一圈），"
             "顶面为纯砖铺面（无黑洞/无烟道孔），侧面顶部外缘一圈 3px 深色铸铁修边带；"
             "颜色为比原版红砖墙深一档的烟熏红砖（主砖 #6a3a2c，清晰砖红偏暗，非近黑），无石唇/钢颈/多级装饰环。</li>"
             "<li><b>工艺流</b>：红砖锅炉房（两扇铸铁炉门 + 铆接锅炉壳）→ 高窗汽机间（橙漆母管）→ 铜翅片发电机 + 配电柜。</li>"
             "<li><b>连续基座 + 圆筒烟囱</b>：y=0 基座保持 shape_boxes 六形状邻接自动拼形（interior/edge/corner/strip/end/single）："
             "满格石基 + 外挑石压顶 + 砖身；内收 1px 的砖身只在整片基座的外露边界内收，连接边与邻块齐平无缝（相邻基座砖身连成一体）；"
             "y=0 西端 x0..1,z0..1 仍为基座 bpl:S（烟囱从 y=2 起）。"
             "y=1 整层为原版红砖/机能件：烟囱正下方 x0..1,z0..1 与西翼 x0..1,z2..5 均为原版 minecraft:bricks。"
             "烟囱 chm y2..7（6 层）+ y8 平圆盘帽 chc，尺寸 13×9×6（非空气 382 / 702）。</li>"
             "<li><b>屋面</b>：红砖檐口 + 镀锌瓦楞屋面（中央玻璃天窗 + 通风帽）。</li>"
             "<li><b>机身 = 原版红砖方块</b>：墙体格直接使用原版方块 <code>minecraft:bricks</code>（布局 token <code>VB</code>，"
             "spec acceptedIds = <code>minecraft:bricks</code>，蓝图即原版红砖；预览直接绘制原版 <code>minecraft:block/bricks</code> 贴图）；"
             "基座砖身/檐口等专属件砖体使用同一原版 bricks 真实像素图案派生（无灰边/石墨灰框；基座整体配色比机身红砖墙略深一档）；"
             "烟囱 + 烟囱帽为专属 3D 拼形烟熏红砖块（接近原版红砖、仅轻微变暗）。铸铁/镀锌钢仅用于屋面、炉门、母管、发电机翅片、配电柜等金属件。</li>"
             "</ul></div>")
    H.append("</div>")

    # 二、端口表
    roles = st["roles"]
    H.append("<h2>二、布局与端口（authored 坐标：x 西→东 / y 下→上 / z 北→南，正面朝南）</h2>")
    H.append("<div class='grid2'><div><table class='ports'><tr><th>角色</th><th>坐标 (x,y,z)</th><th>facing</th><th>方块 / 说明</th></tr>")
    port_info = {
        "CONTROLLER": ("南 S", "machine_console_thermal_power_unit（正面居中，y=1 南立面 (8,1,5)）"),
        "ITEM_IN": ("南 S", "item_input_port（物品燃料投入，外侧 3 格净空）"),
        "FLUID_IN": ("西 W", "machine_fluid_port（单一流体口：水 / 液体燃料由 BE 分流）"),
        "FE": ("东 E", "machine_fe_port（既有蓝色 FE 端口，出电 8192 FE/t）"),
    }
    order = ["CONTROLLER", "ITEM_IN", "FLUID_IN", "FE"]
    for r in order:
        pos = roles.get(r, [[0, 0, 0]])[0]
        face, desc = port_info[r]
        H.append("<tr><td>%s</td><td>(%d, %d, %d)</td><td>%s</td><td>%s</td></tr>" % (
            r, pos[0], pos[1], pos[2], face, html.escape(desc)))
    H.append("</table>"
             "<div class='note'>四个接口两两曼哈顿距离均 ≥ 4（<b>无相邻</b>）；FE 输出端子位于东侧发电机脚下，"
             "仅朝外面暴露输出储能。</div>"
             "<div class='small'>无 STRESS、无 GAS 端口；无燃烧室拓建（燃烧室已取消）。</div></div>")
    H.append("<div class='card'><h3 style='margin-top:0'>层图 layout（y=0..7）</h3><pre>%s</pre></div></div>" % html.escape(mj["layout"]))

    # 三、专属件贴图
    H.append("<h2>三、专属件贴图（12 件 v5s_tpu_*，每件 6 面独立手绘 16×16）</h2>")
    H.append("<div class='card'><img class='zoom' src='%s' alt='v5s parts'><div class='cap'>"
             "每行一件：北/南/东/西/顶/底 六面 + 2×2 拼接；连纹面（<code>bpl</code> 六面、<code>chm</code> 六面）"
             "按「与邻块合并后」外观展示（mask=0xF 去边框，2×2 拼接内部无缝）。</div></div>" % png_b64(parts_sheet_im, "PNG"))
    H.append("<div class='card'><img class='zoom' src='%s' alt='v5s merge'><div class='cap'>"
             "<b>连纹拼接示意</b>：<code>bpl</code> 阶梯基座（满格石基 + 内收 1px 砖身 + 外挑石压顶）顶面 2×2 + 南立面 3×1 均无接缝边框，"
             "整片 y=0 基座读作一块（shape_boxes 自动拼形让内收砖身在连接边齐平连续）；"
             "<code>chm</code> 专用熏黑砖烟囱 2×2 断面竖叠 3 层为无缝连续圆筒（3D 切角圆筒形状见上方机器渲染）。</div></div>"
             % png_b64(merge_sheet_im, "PNG"))
    H.append("<table><tr><th>token</th><th>方块 id</th><th>中文 / 英文</th><th>盒数</th><th>说明</th></tr>")
    for p in parts:
        H.append("<tr><td><code>%s</code></td><td><code>v5s_%s</code></td><td>%s / %s</td><td class='num'>%d</td><td>%s</td></tr>" % (
            html.escape(p["token"]), html.escape(p["pid"]), html.escape(p["zh"]),
            html.escape(p["en"]), len(p["boxes"]), html.escape(p["desc"])))
    H.append("</table>")

    # 四、非 v5 方块贴图
    H.append("<h2>四、非 v5 方块资源</h2>")
    H.append("<div class='grid2'>")
    for key, title, cap in (
            ("machine_console_thermal_power_unit", "machine_console_thermal_power_unit 中控台",
             "4 朝向 × 3 palette（neutral / clean / steel）= 12 变体，复用既有控制台模型 machine_console_{neutral,clean,steel}。"),):
        H.append("<div class='card'><img class='zoom' src='%s' alt='%s'><div class='cap'><b>%s</b><br>%s</div></div>" % (
            png_b64(sheets[key], "PNG"), html.escape(title), html.escape(title), html.escape(cap)))
    H.append("</div>")

    # 五、水规则（固定并炉倍率，无燃烧室）
    H.append("<h2>五、水规则（蒸汽循环，简化） · 固定并炉倍率 S = 128</h2>")
    H.append("<div class='grid2'>"
             "<div class='card'><h3 style='margin-top:0'>并炉倍率（固定）</h3>"
             "<ul style='padding-left:18px'>"
             "<li>2026-12-29 用户裁定：<b>取消燃烧室拓建</b>（combustion_chamber 方块已删除）。</li>"
             "<li>并炉倍率固定 <code>S = 128</code>，不再随任何外接方块变化。</li>"
             "<li>无需外接燃烧室即可运行；核心结构 382 非空气格保持不变。</li>"
             "</ul></div>"
             "<div class='card'><h3 style='margin-top:0'>水（蒸汽循环，简化）</h3>"
             "<ul style='padding-left:18px'>"
             "<li>水输入口进蓄水罐（<b>4000 mB</b>，只认 <code>minecraft:water</code>）。</li>"
             "<li>每份燃料起烧时扣 <code>ceil(b / 8) mB</code>：煤 200 mB、煤炭块 2000 mB、岩浆 2500 mB。</li>"
             "<li>水不足 ⇒ 状态「缺水」，<b>冻结不扣料不耗燃料</b>。</li>"
             "<li>不建模凝结水回收/蒸汽管网（内部汽轮机）。</li>"
             "</ul></div></div>")

    # 六、燃料 → FE 函数表（固定 S = 128）
    rows = fuel_rows()
    H.append("<h2>六、燃料 → 发电量函数（固定 S = 128 · P_MAX = 8192 FE/t）</h2>")
    H.append("<pre>E(b) = round( 64000 × (b / 1600)^1.2 )      // 每份燃料总电量 FE\n"
             "S    = 128                                  // 固定并炉倍率（无燃烧室）\n"
             "d    = max(1, round(b / S))                 // 燃烧刻数\n"
             "P    = E / d                               // 输出功率 FE/t\n"
             "若 P &gt; 8192：d = ceil(E / 8192)，P = E / d  // 额定上限 8192 FE/t，总电量 E 不变</pre>")
    H.append("<table><tr><th>燃料</th><th>b（燃烧刻）</th><th>E（总 FE）</th><th>FE/t @ 刻数（S=128）</th></tr>")
    for zh, fid, b, e, p, d in rows:
        style = " style='color:var(--orange);font-weight:700'" if p >= P_MAX else ""
        H.append("<tr><td>%s <span class='small'><code>%s</code></span></td><td class='num'>%d</td><td class='num'>%d</td>"
                 "<td class='num'%s>%d @ %d</td></tr>"
                 % (html.escape(zh), html.escape(fid), b, e, style, p, d))
    H.append("</table>")
    H.append("<div class='note'>示例对照（S=128 固定）：煤 <b>4923 FE/t</b>（d=13）；煤炭块 <b>8115 FE/t</b>（d=125）；"
             "岩浆 <b>8184 FE/t</b>（d=162，额定封顶 8192）；竹子 1000；木棍/树苗 2297；木板 4293；木船 5035；烈焰棒 5479；干海带块 6201。"
             "物品/液体燃料同一函数：岩浆桶（物品）与 1000 mB 岩浆（液体）都是 b=20000 → E=1,325,782 FE。</div>")

    # 七、文件与校验
    H.append("<h2>七、生成器与离线校验</h2>")
    H.append("<table><tr><th>脚本</th><th>产物</th></tr>"
             "<tr><td><code>工具/gen_v5_shapes.py</code></td><td>block/V5Shapes.java（273 id / 1296 盒）</td></tr>"
             "<tr><td><code>工具/gen_v5_blocks_assets.py</code></td><td>v5s_tpu_* 贴图/模型/blockstate/掉落/lang（273 块）</td></tr>"
             "<tr><td><code>工具/gen_v5_recipes.py</code></td><td>craft_v5s_tpu_*.json（273 条配方）</td></tr>"
             "<tr><td><code>工具/gen_thermal_power_assets.py</code></td><td>machine_console_thermal_power_unit 资源（燃烧室/输出端子已删除并清理）</td></tr>"
             "<tr><td><code>工具/gen_thermal_power_spec.py</code></td><td>multiblock/ThermalPowerSpec.java</td></tr>"
             "<tr><td><code>工具/gen_blueprint_gas.py</code></td><td>schematics/火力发电机组蓝图.nbt（13×9×6，382 格）</td></tr>"
             "<tr><td><code>工具/gen_thermal_power_preview.py</code></td><td>本页与 预览/火力发电-20261229/*.png</td></tr>"
             "</table>"
             "<p class='small'>设计定稿：<code>预览/火力发电-20261229/设计.md</code> · 套件设计说明与层图："
             "<code>预览/新一系-火力发电-20261229/index.html</code></p>")
    H.append("<footer>机械动力：工法 · 火力发电机组 美术/规格预览（2026-12-29 生成）· 图片全部内嵌，离线可开</footer>")
    H.append("</div></body></html>")
    path = os.path.join(OUT, "index.html")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(H))
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    for stale in ("preview_combustion_chamber.png", "preview_machine_power_out_port.png"):
        sp = os.path.join(OUT, stale)
        if os.path.isfile(sp):
            os.remove(sp)
    views, st, mj, SP = render_machine()
    sheet_im, parts, _ = parts_sheet()
    merge_im = merge_sheet()
    sheets = blocks_sheets()
    html_path = build_html(views, st, mj, sheet_im, parts, sheets, merge_im)
    print("OK ->", os.path.relpath(html_path, ROOT))
    for key, zh, fn, im in views:
        print("  ", fn, im.size)
    print("   preview_v5s_parts.png", sheet_im.size)
    print("   preview_v5s_merge.png", merge_im.size)
    for k, im in sheets.items():
        print("   preview_%s.png" % k, im.size)


if __name__ == "__main__":
    main()
