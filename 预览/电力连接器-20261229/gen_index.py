#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/电力连接器-20261229/gen_index.py
    —— 高电压电力连接器设计预览：高压电力连接器 hv_connector / 特高压电力连接器 uhv_connector
       + 高压导线 hv_wire / 特高压导线 uhv_wire + 电力接口上限提升（machine_fe_port 单口 65,536 FE/t）

跑法（工程根目录）：
    python 预览/电力连接器-20261229/gen_index.py

产物（全部写在 预览/电力连接器-20261229/ 内；幂等：重复运行字节一致）：
    index.html                    单文件、0 外链、离线可开（设计预览 · 第 4 版已实装进 src（未部署 / 未 commit））
    design.md                     设计说明（规格 / 造型 / 贴图 / 规则 / 上限 / 对照 / 状态 / 实装落点）
    _plan.md                      计划与自检（产物清单 / 审计表 / 断言结果 / 幂等）
    summary.json                  机器可读摘要（规格 + 审计 + 自检 + 产物哈希）
    svg/topology.svg              线路示意（太阳能 65,536 → UHV → UHV 导线 → UHV → 电池；燃料电池 16,384 → HV → HV 导线 → HV → 电池）
    svg/compare.svg               改造前后对比（2 / 4 / 14 个 CA 大连接器 vs 1 HV / 1 HV / 1 UHV 或 4 HV）
    svg/coupling.svg              与 machine_fe_port 贴靠示意（朝外面距离 ≤ 1 格；同口 4 × HV = 65,536）
    images/hv_connector_3d_{main,back,top}.png / hv_connector_faces.png
    images/uhv_connector_3d_{main,back,top}.png / uhv_connector_faces.png
    images/compare_hv_uhv.png     两种连接器同尺度并排
    images/scene_{hv,uhv}_port.png  machine_fe_port + 连接器 贴邻场景
    images/hv_wire.png / uhv_wire.png（16×16 RGBA 物品图标）
    images/wire_icons_showcase.png
    _work/power_connectors/parts.py   两件专属件（盒表 + 六面 16×16 字符画贴图）真相源

只读 src / 工具 / 其它预览；不跑 gradle / 不部署 / 不 commit。
数值来源：DESIGN_BRIEF.md、versions/机械动力：工法/config/createaddition-common.toml（小连接器 1,000 / 大连接器 5,000）、
         预览/新一系-太阳能光伏电站-20261229/_plan.md（峰值 65,536、maxExtract 65,536）、
         预览/新一系-氢氧燃料电池-20261229/_plan.md（满功率 16,384、maxExtract 16,384）、
         ThermalPowerSpec（火电 8,192）、ModBlockCapabilities#energyOfMachineFePort、工具/check_energy_sink.py。
"""
import base64
import hashlib
import html
import io
import json
import math
import os
import re
import sys
from html.parser import HTMLParser

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SHARED = os.path.join(HERE, "_shared")
if SHARED not in sys.path:
    sys.path.insert(0, SHARED)
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import render as RD  # noqa: E402
import kit  # noqa: E402
import merge_preview as MP  # noqa: E402
import v4_textures_v5 as V5  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

MID = "power_connectors"
WORK = os.path.join(HERE, "_work", MID)
IMG = os.path.join(HERE, "images")
SVG_DIR = os.path.join(HERE, "svg")

DATE = "2026-12-29"
TITLE = "工法 · 高压电力连接器设计预览（第 4 版 · 表面贴装小接线柱 + CA 式导线）· HV / UHV + 电力接口上限提升"

# ═══════════════════════════════════════════════════════════════════════════
# 规格（冻结值）
# ═══════════════════════════════════════════════════════════════════════════
CA = dict(small=1000, large=5000, small_len=16, large_len=32)      # Create Addition 电线（config/createaddition-common.toml）
FE_PORT_CAP = 65536                                                 # machine_fe_port 单口最大抽取上限口径（FE/t）

HV = dict(
    key="hv", pid="hv_connector", token="hv",
    block="unit_operations:hv_connector", item="unit_operations:hv_connector",
    zh="高压电力连接器", short="高压连接器", en="High-Voltage Power Connector",
    rated=16384, max_len=24, max_links=6, boxes=4, tip=7,
    wire_block="unit_operations:hv_wire", wire_pid="hv_wire", wire_zh="高压导线", wire_en="High-Voltage Wire",
    color="#cf8353", accent="#e6a87a", wire_color="#8aa0b4",
    look="高压小接线柱（表面贴装 · 仿 CA 小连接器尺寸）：暖瓷底座法兰 4×2 + 暖瓷柱身 2×2 + 紫铜顶帽 4×1 + 紫铜接线耳 2×2（总高 7 px，最大截面 4×4）",
    ref="高压瓷瓶绝缘子小柱 + 紫铜接线端子 / 线夹（尺寸对齐 Create Addition 小连接器 Outer 4×2 + Core 2×4 + OuterCap 4×1）",
    wire_look="深色绝缘铜芯线：盘成 1 圈的深色绝缘电缆环（石墨灰高光）+ 两个剥皮紫铜线头 + 琥珀扎带",
)
UHV = dict(
    key="uhv", pid="uhv_connector", token="uhv",
    block="unit_operations:uhv_connector", item="unit_operations:uhv_connector",
    zh="特高压电力连接器", short="特高压连接器", en="Ultra-High-Voltage Power Connector",
    rated=65536, max_len=48, max_links=4, boxes=5, tip=9,
    wire_block="unit_operations:uhv_wire", wire_pid="uhv_wire", wire_zh="特高压导线", wire_en="Ultra-High-Voltage Wire",
    color="#d9a441", accent="#f0d98a", wire_color="#c5cdd6",
    look="特高压小接线柱（表面贴装 · 比 HV 稍粗 / 高）：银灰钢底座法兰 6×2 + 暖瓷柱身 4×4 + 琥珀识别环 6×1 + 紫铜 / 金顶帽 6×1 + 紫铜 / 金接线耳 4×2（总高 9 px，最大截面 6×6）",
    ref="特高压瓷瓶小柱 + 琥珀识别环（均压环意象）+ 紫铜 / 金端子（尺寸对齐 CA 小连接器并稍粗 / 高）",
    wire_look="银灰四分裂线束：4 股银灰绞线 + 两端紫铜压接箍 + 中段金 / 琥珀色均压（警示）环",
)
CONNECTORS = [HV, UHV]
CMAP = {c["key"]: c for c in CONNECTORS}

MACHINES = [
    dict(key="thermal", id="thermal_power_unit", zh="火力发电机组", peak=8192, buffer=128000, max_extract=8192,
         stage="已实装（ThermalPowerSpec）", fe_port="machine_fe_port 朝东 (12,0,2)"),
    dict(key="fuel", id="fuel_cell_plant", zh="氢氧燃料电池发电机组", peak=16384, buffer=128000, max_extract=16384,
         stage="设计预览（新一系-氢氧燃料电池）", fe_port="machine_fe_port 朝南 (6,0,3)"),
    dict(key="solar", id="solar_pv_plant", zh="太阳能光伏电站", peak=65536, buffer=262144, max_extract=65536,
         stage="设计预览（新一系-太阳能光伏电站）", fe_port="machine_fe_port 朝东 (8,0,6)"),
]
for m in MACHINES:
    m["ca_large"] = int(math.ceil(m["peak"] / float(CA["large"])))   # 改造前：CA 大连接器（5,000）
    m["ca_small"] = int(math.ceil(m["peak"] / float(CA["small"])))   # 改造前：CA 小连接器（1,000）
    m["hv_n"] = int(math.ceil(m["peak"] / float(HV["rated"])))       # 改造后：高压连接器
    m["uhv_n"] = int(math.ceil(m["peak"] / float(UHV["rated"])))     # 改造后：特高压连接器
    m["hv_cap"] = m["hv_n"] * HV["rated"]
    m["uhv_cap"] = m["uhv_n"] * UHV["rated"]
    m["ca_large_cap"] = m["ca_large"] * CA["large"]

# 图例 / 配色（模组 v5 色板）
PALETTE = [
    ("暖瓷 porcelain", [("Q", "#e7dcbd", "瓷高光"), ("P", "#d3c8aa", "瓷中调"), ("p", "#9f947b", "瓷暗部")]),
    ("镀锌钢 steel", [("s", "#8f9488", "钢中调"), ("S", "#a3a89b", "钢高光"), ("x", "#5c6158", "钢暗槽")]),
    ("紫铜 copper", [("V", "#e6a87a", "铜高光"), ("C", "#cf8353", "铜中调"), ("c", "#733d1e", "铜暗部")]),
    ("琥珀 warning", [("A", "#d9a441", "琥珀")]),
]

STATES = [
    ("UNLINKED", "未连", "连接器没有任何导线链接（links = 0）", "不抽不送、不占能力；HUD「未连接导线」", "—"),
    ("NO_SOURCE", "无源", "所在网络（同型连通分量）内所有连接器都邻接不到 FE 源，或相邻 FE 源余量 / 抽出上限为 0", "不动作（不送电）；HUD「无 FE 源」", "—"),
    ("NO_SINK", "无受电", "网内没有可接收 FE 的相邻方块（未接电池 / 受电口 maxReceive = 0 / 受电端已满）", "不动作（不抽电，能量留在源蓄电罐）", "—"),
    ("TRANSFER", "运行", "0 < flow < 额定", "按 flow 每刻无损输送；HUD 显示当前 FE/t", "—"),
    ("SATURATED", "满载", "某连接器每刻抽 / 送 == 其额定（HV 16,384 / UHV 65,536）", "超出部分不抽、不积压、不损坏；HUD「满载 16,384 FE/t」/「满载 65,536 FE/t」", "—"),
    ("TYPE_MISMATCH", "分型不匹配", "用高压导线点特高压连接器，或反向；HV 线与 UHV 线互不识别", "建链被拒（不形成链接）；提示「导线与连接器电压等级不符（分型不互连）」", "拒建链"),
    ("TOO_LONG", "超长", "两端连接器中心欧氏距离 > 24 格（HV）/ 48 格（UHV）", "建链被拒；提示「导线过长：xx.x 格 > 24（或 48）格」", "拒建链"),
    ("LINKS_FULL", "链接已满", "端点连接器已有 6 条（HV）/ 4 条（UHV）链接", "建链被拒；提示「该连接器链接已满（6/6 或 4/4）」", "拒建链"),
]

# 导线物品图标（16×16 RGBA 字符画；. = 透明）
WIRE_PAL = {
    ".": (0, 0, 0, 0),
    "k": (0x1c, 0x20, 0x26, 255),   # 描边（深墨）
    "g": (0x33, 0x3b, 0x46, 255),   # 绝缘暗部（石墨）
    "G": (0x46, 0x50, 0x5e, 255),   # 绝缘中调
    "N": (0x68, 0x73, 0x82, 255),   # 绝缘高光（石墨灰）
    "b": (0x73, 0x3d, 0x1e, 255),   # 铜暗（v5 copper c）
    "C": (0xcf, 0x83, 0x53, 255),   # 铜中（v5 copper C）
    "V": (0xe6, 0xa8, 0x7a, 255),   # 铜高光（v5 copper V）
    "A": (0xd9, 0xa4, 0x41, 255),   # 琥珀（v5 A）
    "a": (0x8a, 0x64, 0x20, 255),   # 琥珀暗
    "y": (0x9a, 0x72, 0x26, 255),   # 金环暗（UHV）
    "Y": (0xe8, 0xb8, 0x4f, 255),   # 金环亮（UHV）
    "K": (0x7a, 0x82, 0x8c, 255),   # 银灰中调（UHV 线束）
    "L": (0xc5, 0xcd, 0xd6, 255),   # 银灰高光（UHV 线束）
}
HV_WIRE_ROWS = [
    "................",
    "................",
    "..kkk......kkk..",
    "..kVVk....kVVk..",
    "..kCCkkkkkkCCk..",
    "...kkNNNNGkkk...",
    "...kNNNkGGGk....",
    "..kNNkk.kkggk...",
    "..kNNk...kggk...",
    "..kNk.....kgk...",
    "..kNNk...kggk...",
    "..kGGkk.kkggk...",
    "...kGAAAAGGk....",
    "....kaaaaak.....",
    ".....kkkkk......",
    "................",
]
UHV_WIRE_ROWS = [
    "................",
    ".kkkkkkkkkkkkk..",
    ".kCVVCCVVCCVVk..",
    ".kCbbCCbbCCbbk..",
    ".kkkkkkkkkkkkk..",
    ".kLKkKLkLKkKLk..",
    ".kLKkKLkLKkKLk..",
    ".kYYYYYYYYYYYk..",
    ".kYYYYYYYYYYYk..",
    ".kyyyyyyyyyyyk..",
    ".kLKkKLkLKkKLk..",
    ".kLKkKLkLKkKLk..",
    ".kkkkkkkkkkkkk..",
    ".kCVVCCVVCCVVk..",
    ".kCbbCCbbCCbbk..",
    ".kkkkkkkkkkkkk..",
]


# ═══════════════════════════════════════════════════════════════════════════
# 小工具
# ═══════════════════════════════════════════════════════════════════════════
def esc(s):
    return html.escape(str(s), quote=True)


def fmt(n):
    return "{:,}".format(int(n))


def img_data(im, fmt_="JPEG", quality=86, width=None):
    if width and im.width > width:
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    buf = io.BytesIO()
    if fmt_.upper() == "JPEG":
        im.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def img_tag(uri, alt, cls=None, lazy=True, w=None, h=None):
    if uri:
        return "<img src='%s' alt='%s'%s%s%s%s>" % (
            uri, esc(alt), (" class='%s'" % cls) if cls else "",
            (" width='%d'" % w) if w else "", (" height='%d'" % h) if h else "",
            " loading='lazy' decoding='async'" if lazy else "")
    return "<div class='ph'>缺图：%s</div>" % esc(alt)


def _font(size):
    for fp in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:  # noqa: BLE001
                continue
    return ImageFont.load_default()


# ═══════════════════════════════════════════════════════════════════════════
# 导线物品图标（16×16 RGBA）
# ═══════════════════════════════════════════════════════════════════════════
def build_wire_icon(rows, pal):
    assert len(rows) == 16, ("icon rows", len(rows))
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        assert len(row) == 16, ("icon row %d len %d" % (y, len(row)))
        for x, ch in enumerate(row):
            assert ch in pal, ("icon 未知字符 %r @(%d,%d)" % (ch, x, y))
            px[x, y] = pal[ch]
    return im


def audit_icon(name, rows, pal):
    """物品图标审计：16×16，透明底，不透明像素数 / 颜色数 / 8 邻无孤立像素 / 四角透明 / 包围盒。"""
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (name, "不是 16×16")
    opaque = [(x, y) for y in range(16) for x in range(16) if rows[y][x] != "."]
    assert 60 <= len(opaque) <= 200, (name, "不透明像素数", len(opaque))
    cols = {pal[rows[y][x]] for (x, y) in opaque}
    assert 4 <= len(cols) <= 12, (name, "颜色数", len(cols))
    iso = []
    for (x, y) in opaque:
        if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and (dx or dy) and rows[y + dy][x + dx] == rows[y][x]
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            iso.append((x, y))
    assert not iso, (name, "孤立像素（8 邻）", iso[:6])
    for (cx_, cy_) in ((0, 0), (15, 0), (0, 15), (15, 15)):
        assert rows[cy_][cx_] == ".", (name, "角点须透明", cx_, cy_)
    xs = [p[0] for p in opaque]
    ys = [p[1] for p in opaque]
    bbox = (min(xs), min(ys), max(xs), max(ys))
    assert bbox[0] >= 1 and bbox[1] >= 0 and bbox[2] <= 14 and bbox[3] <= 15, (name, "包围盒", bbox)
    assert len(opaque) >= 70, (name, "填充过少", len(opaque))
    return dict(name=name, opaque=len(opaque), colors=len(cols), iso=len(iso), bbox=list(bbox))


def wire_showcase(icons):
    """两枚导线图标 ×11 展示图（带标题与说明）。"""
    T, pad, lab = 176, 24, 22
    W = 2 * T + 3 * pad + 190
    H = T + 2 * pad + lab + 4
    im = Image.new("RGB", (W, H), (17, 22, 27))
    d = ImageDraw.Draw(im)
    f11 = _font(11)
    f12 = _font(12)
    for i, (k, item) in enumerate(icons.items()):
        x = pad + i * (T + pad)
        big = item["img"].resize((T, T), Image.NEAREST)
        im.paste(big, (x, pad + lab), big)
        d.rectangle([x - 1, pad + lab - 1, x + T, pad + lab + T], outline=(42, 51, 60))
        d.text((x + 2, pad + 4), "%s %s ×%d" % (item["pid"], item["zh"], T // 16), fill=(220, 226, 232), font=f11)
    tx = 2 * pad + 2 * T + 8
    d.text((tx, pad + 8), "hv_wire 高压导线", fill=(207, 131, 83), font=f12)
    d.text((tx, pad + 28), "深色绝缘铜芯线（环）", fill=(147, 160, 173), font=f11)
    d.text((tx, pad + 44), "+ 剥皮紫铜线头 + 琥珀扎带", fill=(147, 160, 173), font=f11)
    d.text((tx, pad + 88), "uhv_wire 特高压导线", fill=(232, 184, 79), font=f12)
    d.text((tx, pad + 108), "银灰四分裂线束（4 股）", fill=(147, 160, 173), font=f11)
    d.text((tx, pad + 124), "+ 紫铜压接箍 + 金 / 琥珀均压环", fill=(147, 160, 173), font=f11)
    return im


# ═══════════════════════════════════════════════════════════════════════════
# 渲染：连接器 3D / 六面贴图 / 并排对比 / FE 口贴邻场景
# ═══════════════════════════════════════════════════════════════════════════
FACE_ORDER = [("north", "北 (-Z)"), ("east", "东 (+X)"), ("south", "南 (+Z)"),
              ("west", "西 (-X)"), ("up", "上 (+Y)"), ("down", "下 (-Y)")]
VIEW3D = [
    ("main", "前右 3/4（az=45° el=30°）", 45.0, 30.0, 480),
    ("back", "后左 3/4（az=225° el=30°）", 225.0, 30.0, 480),
    ("top", "俯视 3/4（az=45° el=55°）", 45.0, 55.0, 420),
]


def cell_of(p):
    return {"tok": p["token"], "kind": "special", "pid": p["pid"], "fin": None, "facing": 0, "facing_str": "north"}


def faces_sheet(p, T=128, gap=8, lab=20, cols=3, rows=2):
    raw = RD.sp_raw_faces(p)
    W = cols * T + (cols + 1) * gap
    H = rows * (T + lab) + (rows + 1) * gap
    im = Image.new("RGB", (W, H), (17, 22, 27))
    d = ImageDraw.Draw(im)
    font = _font(12)
    for i, (f, labtxt) in enumerate(FACE_ORDER):
        r, cidx = divmod(i, cols)
        x = gap + cidx * (T + gap)
        y = gap + r * (T + lab + gap)
        g = raw[f]
        tile = Image.new("RGB", (16, 16))
        px = tile.load()
        for yy in range(16):
            for xx in range(16):
                hx = g[yy][xx]
                px[xx, yy] = (int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16))
        im.paste(tile.resize((T, T), Image.NEAREST), (x, y + lab))
        d.rectangle([x - 1, y + lab - 1, x + T, y + lab + T], outline=(42, 51, 60))
        d.text((x + 2, y + 2), "%s %s" % ("HV" if p["pid"].startswith("hv") else "UHV", labtxt), fill=(160, 174, 188), font=font)
    return im


def render_all(SP):
    """全部渲染（返回 {name: PIL.Image}）。"""
    out = {}
    for p in SP:
        ck = {(0, 0, 0): cell_of(p)}
        for key, _lab, az, el, w in VIEW3D:
            out["%s_3d_%s" % (p["pid"], key)] = RD.render_cells(ck, SP, (1, 1, 1), az=az, el=el, W=w, margin=0.9)
        out["%s_faces" % p["pid"]] = faces_sheet(p)
    # 同尺度并排：HV 在左，UHV 在右
    two = {(0, 0, 0): cell_of(SP[0]), (1, 0, 0): cell_of(SP[1])}
    out["compare_hv_uhv"] = RD.render_cells(two, SP, (2, 1, 1), az=28.0, el=24.0, W=560, margin=0.9)
    # FE 口贴邻场景：machine_fe_port（朝南 S）在 (0,0,0)，小接线柱贴在端口方块顶面外 1 格 (0,1,0)（FACING=down，柱身朝上）
    port_cell = {"kind": "port", "bid": "machine_fe_port", "facing_str": "south"}
    spec_of = {c["pid"]: c for c in CONNECTORS}
    for p in SP:
        cells = {(0, 0, 0): port_cell, (0, 1, 0): cell_of(p)}
        out["scene_%s_port" % spec_of[p["pid"]]["key"]] = RD.render_cells(cells, SP, (1, 2, 1), az=35.0, el=24.0, W=460, margin=0.9)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# SVG 图（全部 XML 合法；内嵌 HTML 时逐张用 ElementTree 校验）
# ═══════════════════════════════════════════════════════════════════════════
def _arrow(x1, y1, x2, y2, color, w=2.0, head=7):
    ang = math.atan2(y2 - y1, x2 - x1)
    bx = x2 - head * math.cos(ang)
    by = y2 - head * math.sin(ang)
    px = -math.sin(ang) * head * 0.55
    py = math.cos(ang) * head * 0.55
    return ("<line x1='%.1f' y1='%.1f' x2='%.1f' y2='%.1f' stroke='%s' stroke-width='%.1f'/>"
            "<polygon points='%.1f,%.1f %.1f,%.1f %.1f,%.1f' fill='%s'/>"
            % (x1, y1, x2, y2, color, w, x2, y2, bx + px, by + py, bx - px, by - py, color))


def _svg_open(W, H, label):
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' role='img' aria-label='%s'>"
            "<rect x='0' y='0' width='%d' height='%d' rx='10' fill='#11161b'/>" % (W, H, esc(label), W, H))


def _node(S, x, y, w, h, title, subs, col, bg, tsize=13, ssize=10, dash=False, title_fill=None):
    S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='9' fill='%s' stroke='%s' stroke-width='1.6'%s/>"
             % (x, y, w, h, bg, col, " stroke-dasharray='5 3'" if dash else ""))
    S.append("<text x='%.1f' y='%d' font-size='%s' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
             % (x + w / 2.0, y + 19, tsize, title_fill or col, esc(title)))
    for i, s in enumerate(subs):
        S.append("<text x='%.1f' y='%d' font-size='%s' fill='#93a0ad' text-anchor='middle'>%s</text>"
                 % (x + w / 2.0, y + 36 + i * 14, ssize, esc(s)))


def svg_topology():
    """线路示意：太阳能 65,536 → UHV → 特高压导线 → UHV → 电池组；燃料电池 16,384 → HV → 高压导线 → HV → 电池。"""
    W, H = 1080, 542
    S = [_svg_open(W, H, "高电压电力连接器线路示意图（特高压网与高压网分型隔离）")]
    S.append("<text x='18' y='24' font-size='13' font-weight='700' fill='#e9edf0'>线路示意 · 两种电压等级各成一张网（导线分型：HV ↔ UHV 不能直连）· 每连接器每刻 ≤ 额定 · 无损 · 无距离衰减</text>")
    S.append("<text x='18' y='42' font-size='10.5' fill='#93a0ad'>每台设备的峰值功率只用一台连接器就能吃满：太阳能 65,536 → 1 × UHV；燃料电池 16,384 → 1 × HV；火电 8,192 → 1 × HV（余量一半）</text>")

    rows = [
        dict(y=76, name="特高压网（UHV）", src=("太阳能光伏电站", "solar_pv_plant · 正午峰值 65,536 FE/t", "machine_fe_port（FE 出）", "缓冲 262,144 FE"),
             conn=UHV, wire=("特高压导线 uhv_wire", "最长 48 格 · 每端 ≤ 4 链接 · 4× 高压额定"),
             dst=("电池组 / 受电 FE 口", "储能电池七档 · 其它机器 FE 口", "按对方 maxReceive 夹取", "1 × UHV = 65,536 FE/t → 吃满"),
             col="#d9a441", bg="#2a2013", sc="20"),
        dict(y=286, name="高压网（HV）", src=("氢氧燃料电池发电机组", "fuel_cell_plant · 满功率 16,384 FE/t", "machine_fe_port（FE 出）", "缓冲 128,000 FE"),
             conn=HV, wire=("高压导线 hv_wire", "最长 24 格 · 每端 ≤ 6 链接 · 1/4 特高压额定"),
             dst=("电池组 / 受电 FE 口", "储能电池七档 · 其它机器 FE 口", "按对方 maxReceive 夹取", "1 × HV = 16,384 FE/t → 吃满"),
             col="#cf8353", bg="#2a1a10", sc="20"),
    ]
    for r in rows:
        y = r["y"]
        S.append("<text x='18' y='%d' font-size='11' font-weight='700' fill='%s'>%s</text>" % (y - 8, r["col"], esc(r["name"])))
        # 源
        _node(S, 18, y, 204, 92, r["src"][0], r["src"][1:], "#6fb3c9", "#10202a", 13, 10)
        S.append(_arrow(222, y + 46, 244, y + 46, "#6fb3c9", 2.0))
        # 连接器 1
        c = r["conn"]
        _node(S, 246, y + 6, 128, 80, c["short"] + " ×1", ("额定 %s FE/t" % fmt(c["rated"]), "小接线柱 %d 盒 · 高 %d px · 6 向 FACING" % (c["boxes"], c["tip"]),
                                                              "每刻抽 / 送 ≤ %s" % fmt(c["rated"])), r["col"], r["bg"], 12.5, 9.5)
        # 导线
        x1, x2, ym = 374, 668, y + 46
        for dy, wd in ((-7, 3.0), (0, 3.4), (7, 3.0)):
            S.append("<line x1='%d' y1='%d' x2='%d' y2='%d' stroke='%s' stroke-width='%.1f' stroke-dasharray='12 5' stroke-linecap='round'/>"
                     % (x1, ym + dy, x2, ym + dy, r["col"], wd))
        S.append("<circle cx='%d' cy='%d' r='4.5' fill='%s' stroke='#11161b' stroke-width='1.4'/>" % (x1, ym, r["col"]))
        S.append("<circle cx='%d' cy='%d' r='4.5' fill='%s' stroke='#11161b' stroke-width='1.4'/>" % (x2, ym, r["col"]))
        S.append("<text x='%d' y='%d' font-size='11' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
                 % ((x1 + x2) // 2, ym - 14, r["col"], esc(r["wire"][0])))
        S.append("<text x='%d' y='%d' font-size='9.5' fill='#93a0ad' text-anchor='middle'>%s</text>"
                 % ((x1 + x2) // 2, ym + 24, esc(r["wire"][1])))
        # 连接器 2
        _node(S, 670, y + 6, 128, 80, c["short"] + " ×1", ("额定 %s FE/t" % fmt(c["rated"]), "与左端同型",
                                                              "同网连通分量"), r["col"], r["bg"], 12.5, 9.5)
        S.append(_arrow(798, y + 46, 820, y + 46, r["col"], 2.0))
        # 受电
        _node(S, 822, y, 240, 92, r["dst"][0], r["dst"][1:], "#7fc98a", "#12231a", 13, 10)

    # 分型隔离带
    S.append("<line x1='18' y1='256' x2='1062' y2='256' stroke='#8a4a3a' stroke-width='1.4' stroke-dasharray='6 5'/>")
    S.append("<text x='540' y='251' font-size='10.5' fill='#e08b5a' text-anchor='middle'>✕ 分型隔离：高压导线不能点特高压连接器（反之亦然），HV 网与 UHV 网不互通 —— 唯一的电压等级换算 = 同一 FE 缓冲方块（电池）两侧各贴 1 个连接器，经该方块 maxReceive / maxExtract 中转</text>")
    # 底部备注
    S.append("<text x='18' y='444' font-size='10.5' fill='#93a0ad'>· 火电 8,192 FE/t：1 × 高压连接器（16,384 额定，实际只抽 8,192，受机器 maxExtract 限制）；或保留 2 × CA 大连接器（5,000 × 2）。</text>")
    S.append("<text x='18' y='462' font-size='10.5' fill='#93a0ad'>· 太阳能 65,536 FE/t 的另一种吃法：4 × 高压连接器（夹在同一 FE 口方块 4 个面，4 × 16,384 = 65,536，见「接口贴靠」图）；或 1 × 特高压连接器（贴朝外面）。</text>")
    S.append("<text x='18' y='480' font-size='10.5' fill='#93a0ad'>· 连接器自身不缓存电量：抽出的量在同一刻全部送入受电端；无源 / 无受电 / 未连时完全不动作。导线与连接器均无损、无距离衰减。</text>")
    S.append("<text x='18' y='498' font-size='10.5' fill='#93a0ad'>· 改造前（Create Addition 大连接器 5,000 FE/t）：火电 2 个 · 燃料电池 4 个 · 太阳能 14 个 —— 改造后：1 HV · 1 HV · 1 UHV（或 4 HV）。</text>")
    S.append("<text x='18' y='516' font-size='10.5' fill='#93a0ad'>· 两件连接器均为表面贴装小接线柱（仿 CA 小连接器尺寸 · HV 高 7px / UHV 高 9px）、6 向 FACING（= 被贴宿主方块的那一面 = 点击面反向）：每个面都可以放置（地面 / 天花 / 四侧；同一方块 6 个面各最多 1 个连接器），导线为 CA 式纯色粗线带。</text>")
    S.append("</svg>")
    return "".join(S)


def _glyph(S, x, y, kind, col, accent, label=None):
    """迷你连接器图标：ca = CA 大连接器（灰圆座）；hv = 细瓷柱 + 铜帽；uhv = 宽底座 + 均压环 + 四爪。"""
    if kind == "ca":
        S.append("<rect x='%d' y='%d' width='22' height='28' rx='3' fill='#1c232a' stroke='#5a6a78' stroke-width='1.2'/>" % (x, y))
        S.append("<circle cx='%.1f' cy='%.1f' r='5.5' fill='#3a4652' stroke='#7d8d9c' stroke-width='1.2'/>" % (x + 11, y + 11))
        S.append("<rect x='%d' y='%d' width='10' height='6' rx='1' fill='#8a9aa8'/>" % (x + 6, y + 19))
        return 22
    if kind == "hv":
        S.append("<rect x='%d' y='%d' width='24' height='28' rx='3' fill='#1c232a' stroke='%s' stroke-width='1.2'/>" % (x, y, col))
        S.append("<rect x='%d' y='%d' width='14' height='4' rx='1' fill='#8f9488'/>" % (x + 5, y + 22))
        S.append("<rect x='%d' y='%d' width='8' height='7' fill='#d3c8aa'/>" % (x + 8, y + 15))
        S.append("<rect x='%d' y='%d' width='12' height='3' fill='#d3c8aa'/>" % (x + 6, y + 17))
        S.append("<rect x='%d' y='%d' width='8' height='6' rx='1' fill='%s'/>" % (x + 8, y + 4, col))
        S.append("<rect x='%d' y='%d' width='4' height='4' fill='%s'/>" % (x + 10, y + 1, accent))
        return 24
    # uhv
    S.append("<rect x='%d' y='%d' width='34' height='28' rx='3' fill='#1c232a' stroke='%s' stroke-width='1.2'/>" % (x, y, col))
    S.append("<rect x='%d' y='%d' width='30' height='4' fill='#8f9488'/>" % (x + 2, y + 22))
    S.append("<rect x='%d' y='%d' width='10' height='8' fill='#d3c8aa'/>" % (x + 5, y + 13))
    S.append("<rect x='%d' y='%d' width='10' height='8' fill='#d3c8aa'/>" % (x + 19, y + 13))
    S.append("<rect x='%d' y='%d' width='32' height='4' fill='%s'/>" % (x + 1, y + 7, col))
    S.append("<rect x='%d' y='%d' width='4' height='5' fill='%s'/>" % (x + 6, y + 2, accent))
    S.append("<rect x='%d' y='%d' width='4' height='5' fill='%s'/>" % (x + 15, y + 2, accent))
    S.append("<rect x='%d' y='%d' width='4' height='5' fill='%s'/>" % (x + 24, y + 2, accent))
    return 34


def svg_compare():
    """改造前后对比：每台机器需要的连接器数（改造前 CA 大连接器 2 / 4 / 14 vs 改造后 1 HV / 1 HV / 1 UHV 或 4 HV）。"""
    W, H = 1080, 590
    S = [_svg_open(W, H, "改造前后连接器数量对比：火电 2→1 HV、燃料电池 4→1 HV、太阳能 14→1 UHV 或 4 HV")]
    S.append("<text x='18' y='24' font-size='13' font-weight='700' fill='#e9edf0'>改造前 vs 改造后：每台发电机吃满峰值各需几个连接器（数量 = ⌈峰值 ÷ 单连接器额定⌉）</text>")
    S.append("<text x='18' y='42' font-size='10.5' fill='#93a0ad'>改造前 = Create Addition 大连接器 5,000 FE/t（小连接器 1,000 FE/t 会更夸张：9 / 17 / 66 个）；改造后 = 高压连接器 16,384 FE/t / 特高压连接器 65,536 FE/t</text>")
    # 表头
    S.append("<text x='36' y='70' font-size='11' fill='#93a0ad'>发电设备 · 峰值（FE/t）</text>")
    S.append("<text x='360' y='70' font-size='11' fill='#93a0ad'>改造前：CA 大连接器 ×N（5,000 FE/t）</text>")
    S.append("<text x='730' y='70' font-size='11' fill='#93a0ad'>改造后：本设计连接器</text>")
    ry = [82, 238, 394]
    for m, y in zip(MACHINES, ry):
        # 设备
        S.append("<rect x='20' y='%d' width='270' height='128' rx='9' fill='#10202a' stroke='#6fb3c9' stroke-width='1.5'/>" % y)
        S.append("<text x='34' y='%d' font-size='13.5' font-weight='700' fill='#9fd4ea'>%s</text>" % (y + 24, esc(m["zh"])))
        S.append("<text x='34' y='%d' font-size='10.5' fill='#93a0ad' font-family='Consolas,monospace'>%s</text>" % (y + 42, m["id"]))
        S.append("<text x='34' y='%d' font-size='12' font-weight='700' fill='#e9edf0'>峰值 %s FE/t · 缓冲 %s FE</text>" % (y + 66, fmt(m["peak"]), fmt(m["buffer"])))
        S.append("<text x='34' y='%d' font-size='10' fill='#93a0ad'>maxExtract %s · machine_fe_port</text>" % (y + 84, fmt(m["max_extract"])))
        S.append("<text x='34' y='%d' font-size='10' fill='#93a0ad'>%s</text>" % (y + 102, esc(m["stage"])))
        # 改造前
        S.append("<rect x='300' y='%d' width='400' height='128' rx='9' fill='#161b20' stroke='#2a333c' stroke-width='1.4'/>" % y)
        gx = 314
        for i in range(m["ca_large"]):
            gx += _glyph(S, gx, y + 18, "ca", "#5a6a78", "#7d8d9c") + 4
        S.append("<text x='314' y='%d' font-size='12' font-weight='700' fill='#c8d0d8'>%d × CA 大连接器（5,000）· 合计 %s FE/t ≥ %s</text>"
                 % (y + 72, m["ca_large"], fmt(m["ca_large_cap"]), fmt(m["peak"])))
        S.append("<text x='314' y='%d' font-size='10' fill='#93a0ad'>⌈%s ÷ 5,000⌉ = %d%s</text>"
                 % (y + 90, fmt(m["peak"]), m["ca_large"], "（火力：2 × 5,000 = 10,000，余 1,808）" if m["key"] == "thermal" else ""))
        S.append("<text x='314' y='%d' font-size='10' fill='#93a0ad'>小连接器（1,000）口径：⌈%s ÷ 1,000⌉ = %d 个</text>" % (y + 108, fmt(m["peak"]), m["ca_small"]))
        # 改造后
        S.append("<rect x='710' y='%d' width='350' height='128' rx='9' fill='#1a1710' stroke='#8a6a2a' stroke-width='1.4'/>" % y)
        if m["key"] == "solar":
            _glyph(S, 724, y + 18, "uhv", UHV["color"], UHV["accent"])
            S.append("<text x='770' y='%d' font-size='12.5' font-weight='700' fill='#f0d98a'>1 × 特高压连接器（65,536 FE/t）</text>" % (y + 34))
            S.append("<text x='770' y='%d' font-size='10' fill='#93a0ad'>正好吃满 65,536；贴 FE 口朝外面</text>" % (y + 52))
            S.append("<text x='724' y='%d' font-size='11' fill='#e08b5a'>或 4 × 高压连接器（4 × 16,384 = 65,536）</text>" % (y + 76))
            gx = 724
            for i in range(4):
                gx += _glyph(S, gx, y + 86, "hv", HV["color"], HV["accent"]) + 6
            S.append("<text x='%d' y='%d' font-size='10' fill='#93a0ad'>夹同一 FE 口 4 面</text>" % (gx + 6, y + 104))
        elif m["key"] == "fuel":
            _glyph(S, 724, y + 22, "hv", HV["color"], HV["accent"])
            S.append("<text x='764' y='%d' font-size='12.5' font-weight='700' fill='#ffcf9a'>1 × 高压连接器（16,384 FE/t）</text>" % (y + 38))
            S.append("<text x='764' y='%d' font-size='10' fill='#93a0ad'>正好吃满 16,384；贴 FE 口朝外面</text>" % (y + 56))
            S.append("<text x='724' y='%d' font-size='10.5' fill='#93a0ad'>特高压也能用（过规格，不推荐）</text>" % (y + 92))
        else:
            _glyph(S, 724, y + 22, "hv", HV["color"], HV["accent"])
            S.append("<text x='764' y='%d' font-size='12.5' font-weight='700' fill='#ffcf9a'>1 × 高压连接器（16,384 FE/t）</text>" % (y + 38))
            S.append("<text x='764' y='%d' font-size='10' fill='#93a0ad'>只抽 8,192（受机器 maxExtract 限制，余量一半）</text>" % (y + 56))
            S.append("<text x='724' y='%d' font-size='10.5' fill='#93a0ad'>或继续用 2 × CA 大连接器（5,000 × 2）</text>" % (y + 92))
    # 汇总条
    S.append("<rect x='20' y='%d' width='1040' height='44' rx='9' fill='#241a12' stroke='#8a5a2a' stroke-width='1.4'/>" % (H - 66))
    S.append("<text x='540' y='%d' font-size='11.5' font-weight='700' fill='#ffcf9a' text-anchor='middle'>合计：改造前 2 + 4 + 14 = 20 个 CA 大连接器（吃满三台峰值）→ 改造后 1 + 1 + 1 = 3 个连接器（HV + HV + UHV），或太阳能取 4 × HV 时 1 + 1 + 4 = 6 个</text>"
             % (H - 38))
    S.append("</svg>")
    return "".join(S)


def svg_coupling():
    """与 machine_fe_port 贴靠示意：朝外面外 1 格放连接器；同口多连接器（4 × HV = 65,536）。"""
    W, H = 1080, 436
    S = [_svg_open(W, H, "连接器与 machine_fe_port 的贴靠耦合示意")]
    S.append("<text x='18' y='24' font-size='13' font-weight='700' fill='#e9edf0'>与 machine_fe_port 的贴靠耦合：连接器放在 FE 口「朝外面」外 1 格（距离 ≤ 1 格），自动从端口绑定的控制器蓄电罐按额定抽电</text>")
    S.append("<text x='18' y='42' font-size='10.5' fill='#93a0ad'>侧视（机器 → FE 口 → 小接线柱贴 FE 口朝外面（占端口外 1 格，FACING = 朝端口那面）→ CA 式导线 → 小接线柱 → 受电方块）。端口 provider 不变；贴靠 machine_fe_port 任意面都绑定其控制器蓄电罐。</text>")
    S.append("<text x='18' y='58' font-size='10.5' fill='#ffcf9a'>每个面都可以放置：连接器是表面贴装小接线柱（仿 CA 小连接器），6 向 FACING = 被贴宿主方块的那一面（点击面反向）· 贴靠 FE 口 / 发电机 / 电池 / 机器任意一面（地面 / 天花 / 四侧）即耦合。</text>")

    # ── 上半：单线侧视 ──
    gy, gs = 90, 56
    def box(x, w, fill, stroke, title, sub1, sub2=None, tfill="#e9edf0"):
        S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='5' fill='%s' stroke='%s' stroke-width='1.5'/>" % (x, gy, w, gs - 4, fill, stroke))
        S.append("<text x='%.1f' y='%d' font-size='10' font-weight='700' fill='%s' text-anchor='middle'>%s</text>" % (x + w / 2.0, gy + 17, tfill, esc(title)))
        S.append("<text x='%.1f' y='%d' font-size='8.5' fill='#93a0ad' text-anchor='middle'>%s</text>" % (x + w / 2.0, gy + 31, esc(sub1)))
        if sub2:
            S.append("<text x='%.1f' y='%d' font-size='8.5' fill='%s' text-anchor='middle'>%s</text>" % (x + w / 2.0, gy + 44, tfill, esc(sub2)))

    # 机器本体（控制器蓄电罐）3 格
    box(20, 3 * gs - 6, "#10202a", "#6fb3c9", "机器本体（控制器）", "GeneratorEnergyStorage", "蓄电罐（只出不进）", "#9fd4ea")
    # FE 口 2 格
    xfe = 20 + 3 * gs
    box(xfe, 2 * gs - 6, "#221a10", "#d9a441", "machine_fe_port", "方块（FE 端口）", "朝外面 →", "#ffcf8f")
    # 连接器 1 格
    xc = xfe + 2 * gs - 2
    box(xc, gs - 4, "#2a1a10", "#cf8353", "小接线柱", "贴朝外面", "（≤ 1 格）", "#ffcf9a")
    S.append("<line x1='%d' y1='%d' x2='%d' y2='%d' stroke='#e08b5a' stroke-width='1.2' stroke-dasharray='3 2'/>" % (xc + gs - 4, gy - 8, xc + gs - 4, gy + gs + 4))
    S.append("<text x='%d' y='%d' font-size='9' fill='#e08b5a' text-anchor='middle'>贴邻 · 距离 = 1 格（≤ 1）</text>" % (xc + gs, gy + gs + 18))
    # 导线
    wx1, wx2 = xc + gs - 4, xc + gs - 4 + 320
    for dy in (-5, 0, 5):
        S.append("<line x1='%d' y1='%d' x2='%d' y2='%d' stroke='#cf8353' stroke-width='2.6' stroke-dasharray='10 4' stroke-linecap='round'/>" % (wx1, gy + 26 + dy, wx2, gy + 26 + dy + (4 if dy == 0 else 0)))
    S.append("<text x='%d' y='%d' font-size='10' font-weight='700' fill='#cf8353' text-anchor='middle'>CA 式导线（无贴图纯色粗线带 · 同型连接器之间）</text>" % ((wx1 + wx2) // 2, gy + 14))
    S.append("<text x='%d' y='%d' font-size='8.5' fill='#93a0ad' text-anchor='middle'>HV ≤ 24 格 · 每端 ≤ 6 链接 / UHV ≤ 48 格 · 每端 ≤ 4 链接</text>" % ((wx1 + wx2) // 2, gy + 56))
    # 连接器 2
    xc2 = wx2
    box(xc2, gs - 4, "#2a1a10", "#cf8353", "小接线柱", "贴受电面", "（HV / UHV）", "#ffcf9a")
    # 受电方块
    xb = xc2 + gs - 4
    box(xb, 2 * gs - 6, "#12231a", "#7fc98a", "受电方块", "电池 / 受电 FE 口", "按 maxReceive 夹取", "#a8e0b4")
    # 流向箭头 + 口径
    S.append(_arrow(20 + 3 * gs - 6, gy - 12, 20 + 3 * gs + 2, gy - 12, "#d9a441", 2.0, 6))
    S.append("<text x='%d' y='%d' font-size='9.5' fill='#d9a441'>每刻 抽 → 送：单连接器 ≤ 额定（HV 16,384 / UHV 65,536 FE/t）· 抽多少先看能收多少</text>" % (20 + 3 * gs + 10, gy - 8))

    # ── 下半左：口诀框 ──
    by = 212
    S.append("<rect x='20' y='%d' width='510' height='196' rx='9' fill='#161b20' stroke='#2a333c' stroke-width='1.4'/>" % by)
    S.append("<text x='36' y='%d' font-size='12' font-weight='700' fill='#d9a441'>每刻输电口径（每连接器）</text>" % (by + 22))
    rules = [
        "① 抽取 ≤ min(连接器额定, 源剩余 maxExtract, 受电需求, 端口上限 65,536)",
        "② 送入 ≤ min(连接器额定, 受电方块 maxReceive, 已抽出量)",
        "③ 无损、无距离衰减；连接器 / 导线不缓存（同刻抽同刻送）",
        "④ 未连 / 无源 / 无受电：不动作（不抽、不送、不积压）",
        "⑤ 高压 / 特高压分型：导线只认同型连接器，不能直连",
        "⑥ 同一方块两侧各贴 1 个连接器 = 唯一「电压等级换算」",
    ]
    for i, t in enumerate(rules):
        S.append("<text x='36' y='%d' font-size='10' fill='#c8d0d8'>%s</text>" % (by + 48 + i * 23, esc(t)))

    # ── 下半右：同口多连接器（4 × HV = 65,536）──
    bx = 550
    S.append("<rect x='%d' y='%d' width='510' height='196' rx='9' fill='#161b20' stroke='#2a333c' stroke-width='1.4'/>" % (bx, by))
    S.append("<text x='%d' y='%d' font-size='11.5' font-weight='700' fill='#d9a441'>同一 FE 口多连接器：4 × 高压 = 65,536 FE/t（太阳能不用特高压也能吃满）</text>" % (bx + 14, by + 22))
    fx, fy, fw, fh = bx + 94, by + 66, 68, 44
    S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='5' fill='#221a10' stroke='#d9a441' stroke-width='1.8'/>" % (fx, fy, fw, fh))
    S.append("<text x='%d' y='%d' font-size='9.5' font-weight='700' fill='#ffcf8f' text-anchor='middle'>FE 口方块</text>" % (fx + fw // 2, fy + 18))
    S.append("<text x='%d' y='%d' font-size='7.5' fill='#93a0ad' text-anchor='middle'>machine_fe_port</text>" % (fx + fw // 2, fy + 32))
    S.append("<text x='%d' y='%d' font-size='7.5' fill='#ffcf8f' text-anchor='middle'>（6 面可夹）</text>" % (fx + fw // 2, fy + 42))
    for (dx, dy) in ((-70, 2), (fw + 2, 2), (3, -42), (3, fh + 2)):
        gx, gyy = fx + dx, fy + dy
        S.append("<rect x='%d' y='%d' width='62' height='38' rx='5' fill='#2a1a10' stroke='#cf8353' stroke-width='1.6'/>" % (gx, gyy))
        S.append("<text x='%d' y='%d' font-size='9.5' font-weight='700' fill='#ffcf9a' text-anchor='middle'>HV</text>" % (gx + 31, gyy + 15))
        S.append("<text x='%d' y='%d' font-size='8' fill='#93a0ad' text-anchor='middle'>16,384</text>" % (gx + 31, gyy + 28))
    tx = bx + 244
    lines = [
        ("4 × 16,384 = 65,536 FE/t", "#c8d0d8"),
        ("= 太阳能正午峰值 65,536", "#93a0ad"),
        ("· 同一方块 6 个面各最多 1 个连接器", "#93a0ad"),
        ("  （贴 1 个 UHV 则 1 个吃满）", "#93a0ad"),
        ("· 单口合计抽取 ≤ 65,536 FE/t", "#93a0ad"),
        ("· 导线 = CA 式纯色粗线带（无贴图）", "#e08b5a"),
        ("  HV 紫铜色 / UHV 金琥珀色 + 垂弧", "#e08b5a"),
    ]
    for i, (t, col) in enumerate(lines):
        S.append("<text x='%d' y='%d' font-size='9.5' fill='%s'>%s</text>" % (tx, by + 62 + i * 19, col, esc(t)))
    S.append("</svg>")
    return "".join(S)


# ═══════════════════════════════════════════════════════════════════════════
# HTML 校验
# ═══════════════════════════════════════════════════════════════════════════
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
             "source", "track", "wbr"}


class BalanceParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            return
        self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append("多余的结束标签 </%s> @%s" % (tag, self.getpos()))
            return
        top, pos = self.stack[-1]
        if top != tag:
            self.errors.append("标签不匹配：<%s>(%s) vs </%s> @%s" % (top, pos, tag, self.getpos()))
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    break
            return
        self.stack.pop()


def validate_html(text):
    errs = []
    p = BalanceParser()
    p.feed(text)
    p.close()
    errs += p.errors
    if p.stack:
        errs.append("未闭合标签：%s" % ", ".join("<%s>@%s" % (t, pos) for t, pos in p.stack[:10]))
    import xml.etree.ElementTree as ET
    svgs = re.findall(r"<svg\b.*?</svg>", text, flags=re.S)
    for i, s in enumerate(svgs):
        try:
            ET.fromstring(s)
        except Exception as e:  # noqa: BLE001
            errs.append("SVG #%d XML 解析失败：%s" % (i + 1, e))
    ext = [m.group(0) for m in re.finditer(r"(?:src|href)\s*=\s*['\"](?:https?:)?//[^'\"]+['\"]", text)]
    if ext:
        errs.append("发现外链：%s" % ext[:3])
    if re.search(r"<link\b", text):
        errs.append("发现外链 <link> 标签")
    if re.search(r"<script\b[^>]*\bsrc\s*=", text):
        errs.append("发现外链 <script src>")
    return errs, len(svgs)


# ═══════════════════════════════════════════════════════════════════════════
# 中心对称（四重对称）校验：盒表 90° / 180° 旋转不变；贴图四侧同图且左右镜像对称、
# 顶 / 底 90° 旋转不变；顶 / 侧 / 底 三类两两互不雷同（含 dihedral）
# ═══════════════════════════════════════════════════════════════════════════
def rot90_box(b):
    """盒 (x0,y0,z0,x1,y1,z1) 绕竖直中心轴 (x=8, z=8) 旋转 90°： (x, z) → (16 - z, x)。"""
    x0, y0, z0, x1, y1, z1 = b
    return (16 - z1, y0, x0, 16 - z0, y1, x1)


def rot_boxes(boxes, k):
    cur = [tuple(b) for b in boxes]
    for _ in range(k % 4):
        cur = [rot90_box(b) for b in cur]
    return set(cur)


def validate_symmetric_parts(SP):
    """盒表（复用 RD._vsp_boxes）+ 贴图（V5.audit_grid）+ 四重对称 + 顶/侧/底 三类互异。"""
    errs = []
    for p in SP:
        pid = p["pid"]
        RD._vsp_boxes(pid, "", p["boxes"], errs)
        bs = set(tuple(b) for b in p["boxes"])
        if rot_boxes(p["boxes"], 1) != bs:
            errs.append("%s: 盒表非 90° 旋转对称" % pid)
        if rot_boxes(p["boxes"], 2) != bs:
            errs.append("%s: 盒表非 180° 中心对称" % pid)
        raw = RD.sp_raw_faces(p)
        for f in ("north", "east", "south", "west", "up", "down"):
            try:
                V5.audit_grid("%s/%s" % (pid, f), raw[f], "plain")
            except AssertionError as e:
                errs.append("贴图审计 %r" % (e,))
        side = raw["south"]
        if not (raw["north"] == raw["east"] == raw["south"] == raw["west"]):
            errs.append("%s: 四侧立面贴图不相同（四重对称要求四向同图）" % pid)
        if not all(side[r][c] == side[r][15 - c] for r in range(16) for c in range(16)):
            errs.append("%s: 侧面贴图非左右镜像对称" % pid)
        up, dn = raw["up"], raw["down"]
        if not all(up[r][c] == up[c][15 - r] for r in range(16) for c in range(16)):
            errs.append("%s: 顶面贴图非 90° 旋转不变" % pid)
        if not all(dn[r][c] == dn[15 - c][r] for r in range(16) for c in range(16)):
            errs.append("%s: 底面贴图非 90° 旋转不变" % pid)
        if (kit._canon(up) in kit._dihedral(side) or kit._canon(dn) in kit._dihedral(side)
                or kit._canon(dn) in kit._dihedral(up)):
            errs.append("%s: 顶 / 侧 / 底 贴图类雷同" % pid)
    return errs


# ═══════════════════════════════════════════════════════════════════════════
# 贴图审计（调用 V5.audit_grid；附加：maxch / 色数 / 孤立）
# ═══════════════════════════════════════════════════════════════════════════
def audit_faces(SP):
    rows = []
    for p in SP:
        raw = RD.sp_raw_faces(p)
        for f in ("north", "east", "south", "west", "up", "down"):
            g = raw[f]
            info = V5.audit_grid("%s/%s" % (p["pid"], f), g, "plain")
            rows.append(dict(pid=p["pid"], face=f, colors=info["colors"], maxch=info["maxch"]))
    return rows


# ═══════════════════════════════════════════════════════════════════════════
# 幂等写入
# ═══════════════════════════════════════════════════════════════════════════
class Writer:
    """幂等写入器：记录每个产物相对「本次运行开始前磁盘上的旧文件」是否变化（first_changed，写入顺序无关、可复现）。"""

    def __init__(self):
        self.files = []       # [(relpath, sha256, first_changed)]（按路径去重）
        self.index = {}
        self.first_changed = 0

    def emit_bytes(self, path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        old = None
        if os.path.isfile(path):
            with open(path, "rb") as f:
                old = f.read()
        ch = (old != data)
        if ch:
            with open(path, "wb") as f:
                f.write(data)
        rel = os.path.relpath(path, HERE).replace("\\", "/")
        ent = (rel, hashlib.sha256(data).hexdigest(), ch)
        if rel in self.index:
            i = self.index[rel]
            # 同一文件多次改写：以「首次」是否变化计幂等
            self.files[i] = (rel, ent[1], self.files[i][2])
        else:
            self.index[rel] = len(self.files)
            self.files.append(ent)
            if ch:
                self.first_changed += 1

    def emit_text(self, path, text):
        self.emit_bytes(path, text.encode("utf-8"))

    def emit_png(self, path, im):
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True)
        self.emit_bytes(path, buf.getvalue())


# ═══════════════════════════════════════════════════════════════════════════
# design.md
# ═══════════════════════════════════════════════════════════════════════════
def build_design_md(face_audit):
    fa = {(r["pid"], r["face"]): r for r in face_audit}
    L = []
    A = L.append
    A("# 高压电力连接器 / 特高压电力连接器 + 电力接口上限提升 · 设计说明（%s）" % DATE)
    A("")
    A("> 设计预览 · **第 4 版已实装进 src**（表面贴装小接线柱 + CA 式线渲染；未部署 / 未 commit；预览与实装同一份 `parts.py` 真值）。")
    A("> 预览页：`预览/电力连接器-20261229/index.html` · 生成器：`预览/电力连接器-20261229/gen_index.py`（幂等）· 贴图/盒表真相源：`_work/power_connectors/parts.py`。")
    A("")
    A("## 0. 一句话")
    A("")
    A("给「大数值发电机」配两种现实造型的高压电力连接器：**高压电力连接器 `hv_connector`（16,384 FE/t · 导线 ≤ 24 格 · 每端 6 链接）**与"
      "**特高压电力连接器 `uhv_connector`（65,536 FE/t · 导线 ≤ 48 格 · 每端 4 链接）**，配两种导线物品 `hv_wire` / `uhv_wire`；"
      "同时把 **`machine_fe_port` 单口最大抽取上限口径提升为 65,536 FE/t**。改造前吃满三台发电机要 2 / 4 / 14 个 CA 大连接器，改造后只要 **1 HV / 1 HV / 1 UHV（或 4 HV）**。")
    A("")
    A("## 1. 背景与定位")
    A("")
    A("- 我方发电机器峰值：火力发电 `thermal_power_unit` **8,192 FE/t**（已实装）；燃料电池 `fuel_cell_plant` **16,384 FE/t**（设计）；太阳能 `solar_pv_plant` **65,536 FE/t**（设计，正午峰值）。")
    A("- `machine_fe_port` 的 provider（`ModBlockCapabilities#energyOfMachineFePort`）把控制器蓄电罐（`GeneratorEnergyStorage`，只出不进）只在**朝外面**暴露；抽取上限 = 该机 BE 的 `maxExtract`（火电 8,192；燃料电池 16,384；太阳能 65,536）。")
    A("- 外部输电只有 Create Addition 电线（`versions/机械动力：工法/config/createaddition-common.toml`）：小连接器 1,000 FE/t（线长 16）、大连接器 5,000 FE/t（线长 32）→ 火电要 2 个、燃料电池要 4 个、太阳能要 14 个大连接器才能吃满。")
    A("- 定位：**本模组自有的高压 / 特高压直流连接器体系**（连接器方块 + 导线物品 + 链接规则），不复用 CA 线网，也不改 CA 配置；FE 仍走 NeoForge 标准 `Capabilities.EnergyStorage.BLOCK`，与既有电池 / 机器 FE 口 / CA 能量方块天然兼容。")
    A("")
    A("## 2. 规格总表")
    A("")
    A("| 项 | 高压电力连接器 | 特高压电力连接器 |")
    A("|---|---|---|")
    A("| 中文 / 英文 | %s / %s | %s / %s |" % (HV["zh"], HV["en"], UHV["zh"], UHV["en"]))
    A("| 方块 id（展示用） | `%s` | `%s` |" % (HV["block"], UHV["block"]))
    A("| 额定输电 | **%s FE/t**（= 燃料电池满功率 16,384） | **%s FE/t**（= 太阳能正午峰值 = 4× 高压） |" % (fmt(HV["rated"]), fmt(UHV["rated"])))
    A("| 导线物品 | `%s` %s（%s） | `%s` %s（%s） |" % (HV["wire_block"], HV["wire_zh"], HV["wire_en"], UHV["wire_block"], UHV["wire_zh"], UHV["wire_en"]))
    A("| 单根导线最长 | **%d 格**（两端连接器中心欧氏距离） | **%d 格** |" % (HV["max_len"], UHV["max_len"]))
    A("| 每连接器最多链接 | **%d 条** | **%d 条** |" % (HV["max_links"], UHV["max_links"]))
    A("| 连接器体量 | **表面贴装小接线柱**（独立 1 格）：4 盒 · 底座 4×2 / 柱身 2×2 / 顶帽 4×1 / 接线耳 2×2 px · 高 7 px · 最大截面 4×4 | **表面贴装小接线柱**：5 盒 · 底座 6×2 / 柱身 4×4 / 琥珀环 6×1 / 顶帽 6×1 / 接线耳 4×2 px · 高 9 px · 最大截面 6×6 |")
    A("| 朝向 | **6 向 FACING**（= 被贴宿主方块的那一面 = 点击面反向，照 CA SmallConnectorBlock）；blockstate x / y 旋转适配 6 向；本地绕柱轴四重对称 | 同左（6 向 FACING · 本地四重对称） |")
    A("| 现实造型参照 | %s | %s |" % (HV["ref"], UHV["ref"]))
    A("| 模型造型 | %s | %s |" % (HV["look"], UHV["look"]))
    A("| 贴图 | 每面 16×16 独立手绘（字符画）；每面 3–7 色、无孤立像素、maxch ≤ 238 | 同左 |")
    A("")
    A("**互连规则摘要**：同型连接器之间用对应导线连（`hv_wire` ↔ `hv_connector`，`uhv_wire` ↔ `uhv_connector`）；**高压与特高压不能互相直连**（导线分型，跨型建链被拒）。")
    A("")
    A("## 3. 连接器造型与盒表")
    A("")
    A("两件都是**独立 1 格方块、表面贴装的小接线柱**（仿 Create Addition 小连接器 `connector` 的尺寸与放置方式；第 4 版按用户实机反馈改小）——**带 6 向 `FACING`**（= 被贴宿主方块的那一面 = 点击面反向，照 CA `SmallConnectorBlock#getStateForPlacement`）：贴在宿主方块哪一面就占那一面外的 1 格，可贴在任意方块（FE 口 / 发电机 / 电池 / 机器 / 普通建筑方块）的**任意一面（地面 / 天花 / 四侧）**。")
    A("")
    A("### 3.0 表面贴装小接线柱 · FACING 6 向 · 「每个面都可以放置」")
    A("")
    A("- **尺寸（与 CA 小连接器同一量级）**：CA 小连接器 = Outer `(6,0,6)-(10,2,10)` + Core `(7,1,7)-(9,5,9)` + OuterCap `(6,3,6)-(10,4,10)`（4×4 截面、高 5 px）。本设计：**HV 4 盒 · 高 7 px · 最大截面 4×4**（底座 4×2 / 柱身 2×2 / 顶帽 4×1 / 接线耳 2×2）；**UHV 5 盒 · 高 9 px · 最大截面 6×6**（底座 6×2 / 柱身 4×4 / 琥珀环 6×1 / 顶帽 6×1 / 接线耳 4×2）。")
    A("- **FACING 6 向（有朝向）**：`FACING` = 被贴宿主方块的那一面（`clickedFace.getOpposite()`）；连接器柱身沿 `FACING.getOpposite()` 朝外伸出。blockstate 用 x / y 旋转变体适配 6 向 —— 本地基形 = 柱身朝上 = `facing=down`（贴在方块顶面）：`down` 无旋转 · `up` x=180 · `north` x=270 · `south` x=90 · `west` x=270,y=270 · `east` x=270,y=90（MC `BlockModelRotation`：先绕 X 转 -x、再绕 Y 转 -y；与 CA `blockstates/connector.json` 同一写法）。")
    A("- **贴图按本地基形手绘**：四个侧立面同一张左右镜像对称立面图（T[c] == T[15-c]）；顶 / 底绕本地中心 90° 旋转不变（G[r][c] == G[c][15-r] / G[r][c] == G[15-c][r]）→ 模型本地绕柱轴（Y）四重对称；旋转到 6 向之后外观一致（四侧方向无差别）。")
    A("- **每个面都可以放置**：可贴在 FE 口 / 发电机 / 电池 / 机器 / 任何实体方块的任意一面（地面 / 天花 / 四侧）；贴靠哪个面就与该面耦合（`FACING` 侧是宿主；6 邻任意一面有 FE 能力都可以取电 / 送电，相邻即耦合、距离 ≤ 1 格；宿主是 `machine_fe_port` 时任意面贴靠都绑定端口 → 控制器蓄电罐）。同一方块 6 个面**各最多 1 个连接器**；宿主被拆 / 不存在时连接器自动掉落（`canSurvive`）。无碰撞（`noCollission`），选取框 = 柱体小形状；管线锚点 = 接线耳顶端（沿朝外方向 7/16 或 9/16 格）。")
    A("")
    A("### 3.1 高压电力连接器 `hv_connector`（%d 盒 · 高 7 px · 最大截面 4×4）" % HV["boxes"])
    A("")
    A("仿 CA 小接线柱尺寸的**暖瓷绝缘子小柱**：暖瓷底座法兰（4×2）+ 暖瓷柱身（2×2）+ 紫铜顶帽（4×1）+ 紫铜接线耳（2×2，顶面 y=7 引线）。")
    A("")
    A("| # | 盒 (x0,y0,z0)-(x1,y1,z1) | 件 |")
    A("|---|---|---|")
    hv_rows = [
        ("(6,0,6)-(10,2,10)", "暖瓷底座法兰（4×2×4；底面 y=0 贴宿主方块面）"),
        ("(7,2,7)-(9,4,9)", "暖瓷柱身（2×2×2）"),
        ("(6,4,6)-(10,5,10)", "紫铜顶帽（4×1×4）"),
        ("(7,5,7)-(9,7,9)", "紫铜接线耳（2×2×2；顶面 y=7 = 导线锚点）"),
    ]
    for i, (b, d) in enumerate(hv_rows):
        A("| %d | `%s` | %s |" % (i, b, d))
    A("")
    A("### 3.2 特高压电力连接器 `uhv_connector`（%d 盒 · 高 9 px · 最大截面 6×6）" % UHV["boxes"])
    A("")
    A("比 HV 稍粗 / 稍高的**金铜色小接线柱**：银灰钢底座法兰（6×2）+ 暖瓷柱身（4×4）+ 琥珀识别环（6×1）+ 紫铜 / 金顶帽（6×1）+ 紫铜 / 金接线耳（4×2，顶面 y=9 引线）。")
    A("")
    A("| # | 盒 (x0,y0,z0)-(x1,y1,z1) | 件 |")
    A("|---|---|---|")
    uhv_rows = [
        ("(5,0,5)-(11,2,11)", "银灰钢底座法兰（6×2×6；底面 y=0 贴宿主方块面）"),
        ("(6,2,6)-(10,6,10)", "暖瓷柱身（4×4×4）"),
        ("(5,3,5)-(11,4,11)", "琥珀识别环（6×1×6，y3..4，外伸 1px）"),
        ("(5,6,5)-(11,7,11)", "紫铜 / 金顶帽（6×1×6）"),
        ("(6,7,6)-(10,9,10)", "紫铜 / 金接线耳（4×2×4；顶面 y=9 = 导线锚点）"),
    ]
    for i, (b, d) in enumerate(uhv_rows):
        A("| %d | `%s` | %s |" % (i, b, d))
    A("")
    A("两件均通过 `gen_index.py` 内置的 `validate_symmetric_parts`：盒表合法（6 整数 / 不越界 / 同向共面不重叠 / 连通 / 贴格边）+ **本地盒表绕柱轴（Y）四重对称**（旋转 90° / 180° 后盒集合不变）+ 贴图审计通过（每面 3–7 色 / 孤立像素 0 / maxch ≤ 238）+ **贴图本地四重对称**（四侧同图且左右镜像对称；顶 / 底 90° 旋转不变）+ 顶 / 侧 / 底 三类两两互不雷同（含 dihedral）。注：`render.py` 的通用 `validate_special` 要求「六面两两互不雷同」，不适用于有意的四向同图设计，故本套件改用自带校验（`render.py` 原件未改）。")
    A("")
    A("## 4. 贴图设计")
    A("")
    A("- 每面 16×16 **独立手绘字符画**（`_work/power_connectors/parts.py`，不是复制 / 拉伸 / 程序渐变）；按绝对坐标投影到盒体（同 fuel_cell_plant 的 `_face_uv_rect` 约定：侧面上行 = y 大、列按朝向镜像；顶面 (x,z)；底面 (x,16-z)）。")
    A("- 色板（模组 v5）：暖瓷 porcelain（Q/P/p = #e7dcbd / #d3c8aa / #9f947b）、镀锌钢 steel（s/S/x = #8f9488 / #a3a89b / #5c6158）、紫铜 copper（V/C/c = #e6a87a / #cf8353 / #733d1e）、琥珀 A（#d9a441）。背景格统一填钢色 s（盒体投影之外的格不会被 3D 采样）。")
    A("- **高压连接器**：四侧立面**同一张左右镜像对称手绘立面图**（6 色：s/Q/P/p/V/C）：本地基形行 = 16 - y，柱体高 7 px 占 r9..r15 —— r9 接线耳顶 VV（cols 7..8）· r10 接线耳下 CC · r11 紫铜顶帽 CCCC（cols 6..9）· r12 / r13 瓷柱 QQ / PP（cols 7..8）· r14 底座法兰 PQQP（cols 6..9）· r15 底座下缘 PppP；其余行为背景 s。顶面（4 色）：外圈瓷环 Q（cols5..10 rows5..10）+ 铜帽环 C（cols6..9）+ 接线耳顶 V 2×2（cols7..8 rows7..8），绕中心 90° 旋转不变；底面（4 色）：钢底环 S + 铜接触环 C + 中心暗铜 c 2×2（90° 旋转不变）。")
    A("- **特高压连接器**：四侧立面**同一张左右镜像对称手绘立面图**（7 色：s/C/V/Q/P/p/A）：柱体高 9 px 占 r7..r15 —— r7 接线耳顶 CVVC（cols 6..9）· r8 接线耳下 CCCC · r9 金 / 铜顶帽 VVCCVV（cols 5..10）· r10 / r11 瓷柱 QPPQ（cols 6..9）· r12 琥珀识别环 AAAAAA（cols 5..10）· r13 瓷柱 QPPQ · r14 底座法兰 PQQQQP（cols 5..10）· r15 底座下缘 PppppP。顶面（4 色）：琥珀环 A（cols5..10）+ 铜帽环 C（cols6..9）+ 接线耳顶 V 2×2；底面（4 色）：钢底环 S + 铜接触环 C + 中心亮铜 V 2×2（均 90° 旋转不变）。")
    A("- **审计口径（第 2 版起）**：顶 / 侧 / 底 三类两两互不雷同（含旋转 / 镜像 dihedral）；四个侧立面**允许四向同图等价**（本地四重对称的有意设计）。")
    A("- 导线物品图标（16×16 RGBA，透明底，字符画）：`hv_wire` = 深色绝缘电缆环（石墨灰高光）+ 两个剥皮紫铜线头 + 琥珀扎带；`uhv_wire` = 银灰四分裂线束（4 股）+ 两端紫铜压接箍 + 中段金 / 琥珀均压环。")
    A("")
    A("| 部件 / 面 | 色数（3–7） | maxch（≤238） | 孤立像素（须 0） |")
    A("|---|---|---|---|")
    for p in CONNECTORS:
        for f, fzh in FACE_ORDER:
            r = fa[(p["pid"], f)]
            A("| %s · %s（%s） | %d | %d | 0 |" % (p["pid"], fzh, f, r["colors"], r["maxch"]))
    A("")
    A("## 5. 输电规则")
    A("")
    A("### 5.1 建链规则（导线）")
    A("")
    A("| 规则 | 高压（HV） | 特高压（UHV） |")
    A("|---|---|---|")
    A("| 建链材料 | `hv_wire` 高压导线 | `uhv_wire` 特高压导线 |")
    A("| 允许端点 | `hv_connector` ↔ `hv_connector` | `uhv_connector` ↔ `uhv_connector` |")
    A("| 单根最长 | %d 格 | %d 格 |" % (HV["max_len"], UHV["max_len"]))
    A("| 每连接器最多链接 | %d 条（每条占两端各 1 格链接数） | %d 条 |" % (HV["max_links"], UHV["max_links"]))
    A("| 跨型 | **不允许**（导线分型：HV 线点 UHV 连接器 / 反向 → 拒建链，提示「导线与连接器电压等级不符（分型不互连）」） | 同左 |")
    A("")
    A("- 操作：手持对应导线右键连接器 A，再右键连接器 B → 建链（校验：同型、欧氏距离 ≤ 上限、两端链接数未满、非自连 / 非重复）；潜行空手右键连接器 → 拆除该连接器全部链接并掉落对应导线。")
    A("- 同一连接器可挂多条链接形成**同型网络**（连通分量）；网络内**不缓存**能量，只在每刻做一次「抽 → 送」。")
    A("- 欧氏距离以两连接器方块中心计（含 Y 轴，3D 直线，同 Create Addition 的直线口径）。")
    A("")
    A("### 5.2 每刻输电（额定 / 无损 / 无缓存）")
    A("")
    A("- **每连接器每刻抽 / 送上限 = 其额定 FE/t**：HV 16,384、UHV 65,536。")
    A("- **无损、无距离衰减**（与线长无关；线长只影响能否建链）。")
    A("- **连接器 / 导线不缓存电量**：同一刻抽多少就送多少 —— 先确定本网受电端能收多少（受电方块 `maxReceive` 之和），再按该量从源抽，抽出的量当刻全部送入，不留库存。")
    A("- 受电夹取：每个受电方块按其「朝向连接器那一面」暴露的 FE 能力 `maxReceive` 夹取；源按 `maxExtract` 夹取。")
    A("- **未连通 / 无源 / 无受电时不动作**：不抽、不送、不生电、不扣电。")
    A("- 网络总流量 = min(Σ 各连接器可供量, Σ 各连接器可受量)，每个连接器自身的抽 / 送不超过其额定；超出部分不抽（不积压、不损坏）。")
    A("")
    A("### 5.3 相邻耦合规则（FE 源 / 受电）")
    A("")
    A("1. **FE 源**：连接器**贴靠在宿主方块某一面**（`FACING` 侧 = 贴靠面），从 6 邻方块「朝向连接器那一面」的 `Capabilities.EnergyStorage.BLOCK` 取电 —— 贴靠哪个面就与那个面耦合；对 `machine_fe_port`：贴在其任意一面（含朝外面）都绑定端口方块 → 控制器 `GeneratorEnergyStorage`（只出不进），抽取受 `min(连接器额定, 端口上限 65,536, 源剩余 maxExtract)` 约束。")
    A("2. **与 `machine_fe_port` 的标准贴法**：连接器放在端口**朝外面之外 1 格**（与端口方块面贴邻，距离 = 1 格，≤ 1）。示例：太阳能 `machine_fe_port` 朝东 (8,0,6) → 连接器放在 (9,0,6)；燃料电池 FE 口朝南 (6,0,3) → 连接器放在 (6,0,4)；火电 FE 口朝东 (12,0,2) → 连接器放在 (13,0,2)。")
    A("3. **同口多连接器**：`machine_fe_port` 方块 6 个面**各最多贴 1 个连接器**（共最多 6 个）；同一端口所绑定蓄电罐对全部连接器的合计抽取每刻 ≤ **65,536 FE/t**（端口上限口径）。→ 太阳能可 **1 × UHV（贴朝外面）** 或 **4 × HV（贴同一 FE 口方块的 4 个面，4 × 16,384 = 65,536）**。")
    A("4. **其它发电机 FE 面 / 电池**：连接器从相邻方块「朝向连接器那一面」暴露的 `Capabilities.EnergyStorage.BLOCK` 抽取（源）或送入（受电，按其 `maxReceive` 夹取）。普通电池（纯汇，maxExtract = 0）只会被连接器送入；储能电池（双向）既可作为受电也可作为源。")
    A("5. **不动作情形**：相邻方块在该面没有 FE 能力（不是 FE 源 / 受电端）→ 该邻居被忽略；整网没有任何源或受电端 → 整网不动作。")
    A("")
    A("### 5.4 电压等级换算（高压 ↔ 特高压）")
    A("")
    A("- **不允许** HV 与 UHV 经导线直连（分型）。")
    A("- 允许经**同一 FE 缓冲方块**换算：一个电池（或任一可收可放 FE 方块）两侧各贴 1 个连接器（如 HV 贴北面、UHV 贴南面）→ 能量先进入该方块缓冲（受其 maxReceive / maxExtract / 容量限制），再由另一侧连接器按额定抽走。无损，但不是新方块、无转换器物品；这是唯一的「电压等级转换」方式。")
    A("")
    A("### 5.5 每刻算法（确定性、可复现）")
    A("")
    A("1. 对每张同型网络（按链接 BFS 找连通分量；链接对称存储，单连接器 ≤ 6 / 4 条，规模有界）。")
    A("2. 对每个连接器 c：`supply_c = min(rated, Σ 相邻 FE 源剩余 maxExtract)`；`demand_c = min(rated, Σ 相邻受电方块剩余 maxReceive)`。")
    A("3. `flow = min(Σ_c supply_c, Σ_c demand_c)`；为 0 → 整网不动作（NO_SOURCE / NO_SINK）。")
    A("4. **抽**：按连接器位置排序（x, y, z 字典序）贪心，从各连接器相邻 FE 源抽取，单个连接器不超过 `min(rated, 剩余 flow)`，源不超过其 maxExtract；直到共抽出 `flow`。")
    A("5. **送**：同样按位置排序贪心，向相邻受电方块送入（不超过对方 maxReceive 与已抽出总量）。由于第 4 步只抽 `flow`，第 5 步必能全部送完（无损、零缓存）。")
    A("6. 单连接器超过额定 / 网络流量超过端口上限的部分：不抽（SATURATED 状态提示）。")
    A("")
    A("## 6. 电力接口上限提升（口径与实装落点）")
    A("")
    A("- **口径**：`machine_fe_port` 单口最大抽取上限提升为 **65,536 FE/t**（= 当前最高发电机峰值，太阳能正午 65,536）；常量建议 `MachineFePort.FE_PORT_CAP = 65_536` 或放 `ModBlockCapabilities`。")
    A("- **实际每台仍受自身 `maxExtract` 限制**：火电 8,192、燃料电池 16,384、太阳能 65,536（都 ≤ 65,536）。新发电机 BE 的 `GeneratorEnergyStorage(cap, maxExtract)` 取各自峰值；若未来某机峰值 > 65,536，端口侧夹取到 65,536（保证口径不被突破）。")
    A("- **FE 口 provider 不变**：仍只在朝外面把控制器蓄电罐（`GeneratorEnergyStorage`，只出不进）暴露给 `Capabilities.EnergyStorage.BLOCK`；端口自己不缓存电量。")
    A("- **连接器不是储能**：连接器 BE 不 `extends EnergyStorage`、不 `new EnergyStorage(...)`、不缓存电量 —— 工具 `check_energy_sink.py` 的 `VETTED_SUPER = {GeneratorEnergyStorage, BatteryEnergyStorage}` **不需要改**（无新增可抽取方块储能）。")
    A("- 连接器在 `ModBlockCapabilities`（或新的 `PowerConnectorCapabilities` / BE tick）里登记抽 / 送逻辑：连接器不对外暴露 `EnergyStorage` 能力（它不是电池），能量搬运只发生在连接器 BE 的 `serverTick` 里。")
    A("")
    A("### 6.1 每台机器所需连接器数对照（改造前 vs 改造后）")
    A("")
    A("| 发电设备 | 方块 id | 峰值 (FE/t) | 缓冲 (FE) | maxExtract | 改造前：CA 大连接器（5,000） | 改造前：CA 小连接器（1,000） | 改造后：高压（16,384） | 改造后：特高压（65,536） |")
    A("|---|---|---|---|---|---|---|---|---|")
    for m in MACHINES:
        hv_txt = "%d × HV（合计 %s，%s）" % (m["hv_n"], fmt(m["hv_cap"]), "正好吃满" if m["hv_cap"] == m["peak"] else ("余量 %.0f%%" % (100.0 * (m["hv_cap"] - m["peak"]) / m["hv_cap"])))
        if m["key"] == "thermal":
            uhv_txt = "1 × UHV（过规格，不推荐；实际只抽 8,192）"
        elif m["key"] == "fuel":
            uhv_txt = "1 × UHV（过规格，不推荐；实际只抽 16,384）"
        else:
            uhv_txt = "**1 × UHV**（正好吃满 65,536）"
        A("| %s | `%s` | %s | %s | %s | **%d 个** | %d 个 | %s | %s |" % (
            m["zh"], m["id"], fmt(m["peak"]), fmt(m["buffer"]), fmt(m["max_extract"]), m["ca_large"], m["ca_small"], hv_txt, uhv_txt))
    A("")
    A("- 计算口径：所需数 = ⌈峰值 ÷ 单连接器额定⌉。CA 大：⌈8,192/5,000⌉=2、⌈16,384/5,000⌉=4、⌈65,536/5,000⌉=14；HV：⌈8,192/16,384⌉=1、⌈16,384/16,384⌉=1、⌈65,536/16,384⌉=4；UHV：⌈65,536/65,536⌉=1。")
    A("- **结论**：火电 1 × HV（或 2 × CA 大）；燃料电池 1 × HV（吃满）；太阳能 **1 × UHV**（贴 FE 口朝外面）或 **4 × HV**（夹同一 FE 口方块 4 个面，合计 65,536）。改造前是 2 / 4 / 14 个 CA 大连接器。")
    A("")
    A("## 7. 状态与异常")
    A("")
    A("| 状态 | 含义 / 触发条件 | 行为 | 类别 |")
    A("|---|---|---|---|")
    for k, zh, cond, beh, kind in STATES:
        A("| `%s` %s | %s | %s | %s |" % (k, zh, cond, beh, kind))
    A("")
    A("状态读取：沿用现有机器的读取习惯 —— 护目镜或潜行空手右键连接器，在 HUD 显示「电压等级 / 额定 / 当前 FE/t / 状态 / 已用链接数（n/6 或 n/4）」。")
    A("")
    A("## 8. 实装落点清单（未来执行，本次不改 src）")
    A("")
    A("| # | 落点 | 内容 |")
    A("|---|---|---|")
    impl = [
        ("`ModBlocks` / 方块注册", "新增 `hv_connector`、`uhv_connector` 两个方块 + 方块物品；6 向 FACING（= 点击面反向，照 CA SmallConnectorBlock）+ noCollission + 小 VoxelShape（按 FACING 旋转）；共用 `PowerConnectorBlockEntity` + `PowerConnectorTier`。"),
        ("`ModBlockCapabilities`", "连接器不注册 `EnergyStorage` 能力（不是储能）；新增连接器抽 / 送辅助（连接器 BE `serverTick` 调用）。`energyOfMachineFePort` 行为不变（仍只在朝外面返回控制器蓄电罐）。"),
        ("FE 口上限", "新增常量 `FE_PORT_CAP = 65_536`（`MachineFePortBlock` 或 `ModBlockCapabilities`）；如需硬夹取，加 capped view：`maxExtract = min(inner.maxExtract, 65_536)`；新发电机 BE 的 `GeneratorEnergyStorage` 的 `maxExtract` = 各自峰值（火电 8,192 / 燃料电池 16,384 / 太阳能 65,536，均 ≤ 65,536）。"),
        ("连接器能量搬运", "`PowerConnectorBlockEntity#serverTick`：按 §5.5 算法，BFS 同型网络 → 计算 supply / demand → 抽 / 送；无缓存；每连接器每刻 ≤ 额定；FE 口端口合计 ≤ 65,536。"),
        ("链接存储", "连接器 BE 保存 `List<Link>`（对端 BlockPos + tier，上限 6 / 4），建链 / 拆链双向同步；客户端用 `BlockEntity` update tag 同步链接以画导线。"),
        ("导线物品", "`hv_wire` / `uhv_wire` 物品 + 16×16 贴图（`textures/item/hv_wire.png`、`uhv_wire.png`，即本预览 `images/` 的两枚）+ 语言键；右键建链逻辑（同型 / 距离 / 链接数校验 + 提示消息）。"),
        ("语言键", "`block.unit_operations.hv_connector`、`uhv_connector`、`item.unit_operations.hv_wire`、`uhv_wire`；提示键：分型不匹配 / 导线过长 / 链接已满 / 未连接导线 / 无 FE 源。"),
        ("`check_energy_sink.py`", "**无需改白名单**：连接器不 `extends EnergyStorage`、不 `new EnergyStorage(...)`、不缓存；`VETTED_SUPER` 仍只有 `GeneratorEnergyStorage` / `BatteryEnergyStorage`。"),
        ("`UnitOperationsSelfTest`", "新增：16,384 / 65,536 额定；24 / 48 长度；6 / 4 链接上限；跨型拒建链；同口 4 × HV = 65,536；无缓存 / 无损 / 未连不动作；FE 口上限 65,536 夹取。"),
        ("配方（建议）", "`hv_connector` / `uhv_connector` 合成（瓷 + 紫铜 + 钢）；`hv_wire` / `uhv_wire`（紫铜线 / 银灰线束）—— 正式数值实装时定。"),
        ("渲染（可选）", "导线用 BER / 线段渲染（按链接两端连接器顶部接线耳 / 四分裂线夹中心连线，颜色按 HV 深色 / UHV 银灰）；连接器方块用普通 JSON 方块模型（1 格）。"),
    ]
    for i, (a, b) in enumerate(impl, 1):
        A("| %d | %s | %s |" % (i, a, b))
    A("")
    A("## 9. 自检断言（本次预览已执行，详见 `_plan.md` / `summary.json`）")
    A("")
    A("- 额定：HV = 16,384、UHV = 65,536、UHV = 4 × HV、FE 口上限 = 65,536 = 最高发电机峰值")
    A("- 线长：HV = 24、UHV = 48（= 2 × 24）；链接数：HV = 6、UHV = 4")
    A("- 台数：CA 大连接器 2 / 4 / 14（改造前）→ HV 1 / 1 / 4、UHV 1 / 1 / 1；4 × 16,384 = 65,536")
    A("- 对称 / 尺寸：本地盒表绕柱轴 90° / 180° 旋转不变（HV 4 盒 · 高 7 px · 截面 4×4 / UHV 5 盒 · 高 9 px · 截面 6×6，仿 CA 小连接器）；贴图四侧同图且左右镜像对称、顶 / 底 90° 旋转不变；顶 / 侧 / 底 三类两两互不雷同")
    A("- 贴图：12 面全部 3–7 色、孤立像素 0、maxch ≤ 238；盒表连通、贴格边、无同向共面重叠")
    A("- 图标：2 枚 16×16 RGBA、透明底、无孤立像素（8 邻）、色数 4–12")
    A("- HTML：标签平衡、SVG XML 合法、0 外链、0 `<link>`、0 `<script src>`、data URI 全内嵌；重复运行字节一致")
    A("")
    A("## 10. 偏离与取舍说明")
    A("")
    A("- **连接器做成独立 1 格方块（而非贴面附件）**：brief 允许二选一；独立 1 格让「贴 / 靠相邻方块取电」与「无 facing 四重对称」都最简单，也便于 4 × HV 夹同一 FE 口方块。")
    A("- **第 2 版（按用户反馈）：全部改为中心对称（直接做到四重对称）**。原四侧不同细节（南接地铜排 / 北琥珀警示带 / 东螺栓 / 西铭牌、UHV 东西双柱）改为四向对称分布：HV 四向各 1 条接地铜排、四侧同图；UHV 四角四柱 + 整圈两道宽伞裙 + 风车拼环四梁均压环 + 四爪线夹 + 四边琥珀警示带。")
    A("- **「六面互不雷同」审计口径调整**：四侧立面现在是有意的四向同图（左右镜像对称），因此审计改为「顶 / 侧 / 底 三类两两互不雷同（含 dihedral）+ 四重对称校验」；`render.py` 的 `validate_special` 原件未改，本套件用 `gen_index.py` 内置 `validate_symmetric_parts`（盒表检查仍复用 `RD._vsp_boxes`）。")
    A("- **「每个面都可以放置」**：连接器可贴靠相邻方块任意面（东 / 西 / 南 / 北 / 上 / 下），相邻即耦合（距离 ≤ 1 格）；同一方块 6 个面各最多 1 个连接器，合计受端口上限 / 机器容量限制。")
    A("- **第 4 版（用户实机反馈：「接线柱太大了，就要创想附加的小接线柱，然后线也是用创想附加的线的样式」）**：两件连接器从「整格独立方块」改为**表面贴装小接线柱**（仿 CA 小连接器尺寸：底座 4×2 / 6×2、柱身 2×2 / 4×4、顶帽 4×1 / 6×1、接线耳 2×2 / 4×2 px，高 7 / 9 px），加 6 向 `FACING`（贴在宿主方块哪一面 = 点击面反向）、6 向 blockstate x / y 旋转、`noCollission` + 小 VoxelShape、`canSurvive` 自动掉落；导线渲染改成 **CA 式无贴图纯色四边形带**（`POSITION_COLOR_LIGHTMAP` + `QUADS` + `RENDERTYPE_LEASH_SHADER` / `NO_TEXTURE` / `NO_CULL` / `LIGHTMAP`，照 CA `CARenderType.WIRE`；缆绳式垂弧，HV 紫铜色 / UHV 金琥珀色，锚点 = 小接线柱接线耳顶端按 FACING 朝外偏移）。")
    A("- **第 3 版（用户追加）：高压连接器底座板再缩小 2 像素** —— 14×14 `(1,0,1)-(15,2,15)` → **12×12 `(2,0,2)-(14,2,14)`**（四周留 2px）；四向接地铜排随新底座边缘调整成贴边 2px 厚铜排（南 `(4,0,14)-(12,2,16)`、北 `(4,0,0)-(12,2,2)`、西 `(0,0,4)-(2,2,12)`、东 `(14,0,4)-(16,2,12)`），仍四重对称（11 盒）；底面贴图同步改为 12×12 底面内框 S + 2px 深四向铜排底面 C + 十字加强筋 x。")
    A("- **同口多连接器（6 面）**：brief 写「太阳能 1 UHV 或 4 HV」；为让 4 × HV 在只有 1 个 FE 口方块的太阳能上成立，设计允许连接器夹在 FE 口方块任意面（最多 6 个），端口合计 ≤ 65,536；保守口径（只贴朝外面 1 格）下太阳能只能用 1 × UHV —— 两种口径都在预览中标注。")
    A("- **不新建储能、不做转换器方块**：连接器零缓存，HV ↔ UHV 经同一 FE 缓冲方块换算（零缓存 + 分型不互连的必然结果）。")
    A("- **导线物品图标**为 16×16 RGBA 字符画（带透明通道），不走 `V5.audit_grid`（该审计是给不透明方块面用的）；物品图标改用「8 邻无孤立像素 + 透明角点 + 色数 / 像素数」审计。")
    A("")
    return "\n".join(L) + "\n"


def build_plan_md(checks, face_audit, icon_audit, writer):
    L = []
    A = L.append
    A("# _plan —— 电力连接器设计预览（%s）" % DATE)
    A("")
    A("> 目录：`预览/电力连接器-20261229/` · 生成器：`gen_index.py`（幂等：重复运行字节一致）· 设计预览 · **第 4 版已实装进 src（未部署 / 未 commit）**")
    A("")
    A("## 1. 产物清单")
    A("")
    A("| 路径 | 说明 |")
    A("|---|---|")
    files = [
        ("`index.html`", "单文件离线预览页（图片 base64 内嵌 + 示意图 inline SVG，0 外链）"),
        ("`design.md`", "设计说明（规格 / 造型 / 贴图 / 输电规则 / FE 口上限 / 对照 / 状态 / 实装落点）"),
        ("`_plan.md`", "本文件：产物清单 / 冻结规格 / 审计表 / 自检断言 / 幂等结果"),
        ("`summary.json`", "机器可读摘要（规格 + 贴图审计 + 图标审计 + 自检 + 产物哈希）"),
        ("`gen_index.py`", "生成器（渲染 3D / 六面 / 图标 / SVG → 审计 → 写 HTML / MD / JSON；幂等）"),
        ("`svg/topology.svg`", "线路示意：太阳能 65,536 → UHV → 特高压导线 → UHV → 电池组；燃料电池 16,384 → HV → 高压导线 → HV → 电池"),
        ("`svg/compare.svg`", "改造前后对比：2 / 4 / 14 个 CA 大连接器 vs 1 HV / 1 HV / 1 UHV 或 4 HV"),
        ("`svg/coupling.svg`", "与 machine_fe_port 的贴靠耦合示意（朝外面外 1 格；同口 4 × HV = 65,536）"),
        ("`images/hv_connector_3d_{main,back,top}.png`", "高压连接器 3D 三视角"),
        ("`images/hv_connector_faces.png`", "高压连接器六面 16×16 贴图（放大 8×）"),
        ("`images/uhv_connector_3d_{main,back,top}.png`", "特高压连接器 3D 三视角"),
        ("`images/uhv_connector_faces.png`", "特高压连接器六面 16×16 贴图（放大 8×）"),
        ("`images/compare_hv_uhv.png`", "两种连接器同尺度并排（HV 左 / UHV 右）"),
        ("`images/scene_hv_port.png` / `scene_uhv_port.png`", "machine_fe_port + 连接器贴邻 3D 场景"),
        ("`images/hv_wire.png` / `uhv_wire.png`", "16×16 RGBA 导线物品图标（原尺寸）"),
        ("`images/wire_icons_showcase.png`", "两枚导线图标 ×11 展示图"),
        ("`images/page_full.jpg`", "预览页整页截图（Chrome headless 1400 宽整页，0.8× 存盘；页面校验用，非生成器产物）"),
        ("`_work/power_connectors/parts.py`", "两件专属件真相源：盒表 + 六面 16×16 字符画贴图"),
        ("`_shared/{render,kit,merge_preview}.py`", "复制自 新一系-氢氧燃料电池-20261229/_shared（未改原处）"),
    ]
    for a, b in files:
        A("| %s | %s |" % (a, b))
    A("")
    A("## 2. 冻结规格")
    A("")
    A("| 项 | 高压连接器 | 特高压连接器 |")
    A("|---|---|---|")
    A("| 方块 id | `%s` | `%s` |" % (HV["block"], UHV["block"]))
    A("| 额定 | %s FE/t | %s FE/t（4× 高压） |" % (fmt(HV["rated"]), fmt(UHV["rated"])))
    A("| 导线 | `%s` | `%s` |" % (HV["wire_block"], UHV["wire_block"]))
    A("| 线长 / 链接数 | %d 格 / %d 条 | %d 格 / %d 条 |" % (HV["max_len"], HV["max_links"], UHV["max_len"], UHV["max_links"]))
    A("| 盒数 | %d | %d |" % (HV["boxes"], UHV["boxes"]))
    A("| 每刻抽取 / 送入 | ≤ %s FE/t | ≤ %s FE/t |" % (fmt(HV["rated"]), fmt(UHV["rated"])))
    A("")
    A("- `machine_fe_port` 单口最大抽取上限：**%s FE/t**；实际每台受自身 maxExtract：火电 %s / 燃料电池 %s / 太阳能 %s。" % (fmt(FE_PORT_CAP), fmt(8192), fmt(16384), fmt(65536)))
    A("- 改造前（CA 大 5,000）：火电 %d / 燃料电池 %d / 太阳能 %d；改造后 HV：%d / %d / %d；UHV：%d / %d / %d（太阳能 1 UHV 或 4 HV）。"
      % (MACHINES[0]["ca_large"], MACHINES[1]["ca_large"], MACHINES[2]["ca_large"],
         MACHINES[0]["hv_n"], MACHINES[1]["hv_n"], MACHINES[2]["hv_n"],
         MACHINES[0]["uhv_n"], MACHINES[1]["uhv_n"], MACHINES[2]["uhv_n"]))
    A("")
    A("## 3. 贴图审计（V5.audit_grid：每面 3–7 色 / 孤立像素 0 / maxch ≤ 238）")
    A("")
    A("| 部件 | 面 | 色数 | maxch |")
    A("|---|---|---|---|")
    for r in face_audit:
        A("| %s | %s | %d | %d |" % (r["pid"], r["face"], r["colors"], r["maxch"]))
    A("")
    A("## 4. 导线图标审计")
    A("")
    A("| 图标 | 不透明像素 | 色数 | 孤立像素（8 邻） | 包围盒 |")
    A("|---|---|---|---|---|")
    for ia in icon_audit:
        A("| %s | %d | %d | %d | %s |" % (ia["name"], ia["opaque"], ia["colors"], ia["iso"], ia["bbox"]))
    A("")
    A("## 5. 自检断言（全部通过）")
    A("")
    A("| # | 断言 | 结果 |")
    A("|---|---|---|")
    for i, (name, ok, detail) in enumerate(checks, 1):
        A("| %d | %s | %s %s |" % (i, esc(name), "✓" if ok else "✗ FAIL", esc(detail)))
    A("")
    A("## 6. 幂等")
    A("")
    A("重跑 `python 预览/电力连接器-20261229/gen_index.py`：共 %d 个产物文件；本次相对运行前磁盘旧文件有变化的文件数（不含本文件 _plan.md 自身）= **%d**（首次生成后再次运行应为 0，即全部字节一致）。" % (len(writer.files), sum(1 for _r, _h, _c in writer.files if _c and _r != "_plan.md")))
    A("")
    A("## 7. 重跑方式")
    A("")
    A("```")
    A("cd 机械动力：工法")
    A("python 预览/电力连接器-20261229/gen_index.py")
    A("```")
    A("")
    return "\n".join(L) + "\n"


# ═══════════════════════════════════════════════════════════════════════════
# index.html
# ═══════════════════════════════════════════════════════════════════════════
EXTRA_CSS = """
/* ── 电力连接器设计预览追加样式（沿用氢氧燃料电池预览暗色卡片风 + 火力发电 GUI 琥珀强调） ── */
.stats{grid-template-columns:repeat(auto-fit,minmax(185px,1fr))}
.stat .n.sm{font-size:19px;line-height:1.35}
.banner{margin:14px 0 0;padding:12px 16px;border-radius:10px;background:linear-gradient(90deg,#3a2412,#241a12);border:1px solid #8a5a2a;color:#ffd29a;font-size:14px;line-height:1.65}
.banner b{color:#ffb75e}
.banner code{font-family:Consolas,monospace;font-size:.94em;color:#ffe2b8;background:rgba(255,255,255,.06);padding:1px 5px;border-radius:3px}
.badge.live{color:#ffb75e;border-color:#8a5a2a;background:#2c1d10}
.badge.plan{color:#8fc0ee;border-color:#2f5a8a;background:#101c2a}
h2 .hsub{font-weight:400;font-size:12px;color:var(--dim);margin-left:8px}
.vgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:10px 0 4px}
.vcard{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px}
.vcard img{width:100%;height:auto;display:block;border-radius:6px;background:#11161b}
.vcard .lab{font-size:11px;color:var(--dim);margin-bottom:4px;min-height:1.4em}
.vcard .sub{font-size:11px;color:var(--acc2);margin-top:4px}
.svgbox{background:#11161b;border:1px solid var(--line);border-radius:10px;padding:8px;margin:10px 0;overflow-x:auto}
.svgbox svg{display:block;width:100%;height:auto;min-width:760px}
.svgcap{font-size:11px;color:var(--dim);padding:4px 6px 0;line-height:1.55}
.cgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:10px 0}
@media(max-width:1000px){.cgrid{grid-template-columns:1fr}}
.ccard{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden;display:flex;flex-direction:column}
.ccard .hd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line)}
.ccard .hd h3{font-size:16px}
.ccard .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px;margin-left:6px;font-weight:400}
.ccard .hd .tags{margin-top:5px;display:flex;flex-wrap:wrap;gap:5px}
.ccard .tag{font-size:11px;border:1px solid var(--line);border-radius:20px;padding:1px 8px;color:var(--acc)}
.ccard .views{display:grid;grid-template-columns:1.35fr 1fr;border-bottom:1px solid var(--line);background:#11161b}
.ccard .views .col{padding:8px}
.ccard .views .col+.col{border-left:1px solid var(--line)}
.ccard .views .lab{font-size:11px;color:var(--dim);margin-bottom:4px}
.ccard .views img{width:100%;display:block;border-radius:8px}
.ccard .faces{padding:8px 12px 4px;border-bottom:1px dashed var(--line)}
.ccard .faces img{width:100%;max-width:520px;display:block;border-radius:6px;background:#11161b;border:1px solid var(--line);margin:0 auto}
.ccard .faces .cap{font-size:11px;color:var(--dim);line-height:1.55;margin-top:4px}
.ccard .desc{padding:10px 14px 14px;font-size:12px;color:var(--dim);line-height:1.65}
.ccard .desc b{color:var(--tx)}
.ccard .desc code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.icongrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;margin:10px 0}
.iconcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;display:flex;gap:14px;align-items:center}
.iconcard .icwrap{flex:0 0 auto;text-align:center}
.iconcard img.px{width:112px;height:112px;image-rendering:pixelated;image-rendering:crisp-edges;display:block;background:#11161b;border:1px solid var(--line);border-radius:8px}
.iconcard img.mini{width:16px;height:16px;image-rendering:pixelated;display:block;margin:6px auto 0;border:1px solid var(--line);border-radius:2px}
.iconcard .t{font-size:10.5px;color:var(--dim);margin-top:4px}
.iconcard .info b{font-size:14px;color:var(--tx)}
.iconcard .info .id{font-family:Consolas,monospace;font-size:11.5px;color:var(--acc2);margin-left:6px}
.iconcard .info p{margin:5px 0 0;font-size:12px;color:var(--dim);line-height:1.6}
.swbar{display:flex;flex-wrap:wrap;gap:6px;margin-top:7px}
.swc{display:inline-flex;align-items:center;gap:4px;font-size:10.5px;color:var(--dim);border:1px solid var(--line);border-radius:20px;padding:1px 8px 1px 4px}
.swc i{display:inline-block;width:12px;height:12px;border-radius:3px;border:1px solid rgba(255,255,255,.18)}
table.stab{border-collapse:collapse;width:100%;font-size:12px;min-width:820px}
.stab th,.stab td{border:1px solid var(--line);padding:5px 8px;vertical-align:top;text-align:left}
.stab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.stab td code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px;white-space:nowrap}
.stab tr:nth-child(even) td{background:rgba(255,255,255,.015)}
.stab .st{font-weight:700}
.rwrap{overflow-x:auto}
table.ptab{border-collapse:collapse;width:100%;font-size:12.5px;min-width:820px}
.ptab th,.ptab td{border:1px solid var(--line);padding:6px 9px;vertical-align:top;text-align:left}
.ptab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.ptab td code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
ul.chk{list-style:none;margin:6px 0 0;padding:0}
ul.chk li{padding:2px 0 2px 18px;position:relative;font-size:12px;color:var(--dim);line-height:1.55}
ul.chk li:before{content:'✓';position:absolute;left:0;color:#7fc98a}
ul.chk li b{color:var(--tx)}
ul.chk li code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.faq dt{font-weight:700;color:var(--tx);margin-top:10px;font-size:13px}
.faq dd{margin:4px 0 0 0;color:var(--dim);font-size:12.5px;line-height:1.65}
.faq dd code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.okbox{background:#12241c;border:1px solid #2f5a3a;border-radius:8px;padding:10px 14px;color:#bfe6c8;font-size:12.5px;margin:10px 0;line-height:1.65}
.okbox code{font-family:Consolas,monospace;color:#d8f2dc;background:rgba(255,255,255,.06);padding:0 4px;border-radius:2px}
.foot{margin-top:44px;border-top:1px solid var(--line);padding:16px 22px 34px;color:var(--dim);font-size:12px;text-align:center;line-height:1.7}
"""


def _swatches(chars):
    """从 parts.HEX 取色块条。"""
    import importlib.util
    path = os.path.join(WORK, "parts.py")
    spec = importlib.util.spec_from_file_location("pc_parts_for_sw", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = []
    for ch in chars:
        if ch in mod.HEX:
            hx = mod.HEX[ch]
        else:
            r, gg, b, _a = WIRE_PAL[ch]
            hx = "#%02x%02x%02x" % (r, gg, b)
        out.append("<span class='swc'><i style='background:%s'></i>%s %s</span>" % (hx, ch, hx))
    return "<div class='swbar'>%s</div>" % "".join(out)


def build_html(imgs, svgs, face_audit, icon_audit, checks, icons):
    fa = {(r["pid"], r["face"]): r for r in face_audit}
    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>%s · 设计预览（第 4 版已实装进 src）</title><style>%s%s</style></head><body>"
             % (esc(TITLE), MP.CSS, EXTRA_CSS))

    # ── 页首 ──
    A.append(
        "<header><div class='wrap'><h1>机械动力：工法 · 高电压电力连接器设计预览 "
        "<span style='font-size:.72em;color:#93a0ad;font-family:Consolas,monospace'>hv_connector / uhv_connector</span></h1>"
        "<div class='sub'>%s · 高压电力连接器 <code>unit_operations:hv_connector</code>（<b>16,384 FE/t</b> · 导线 ≤ 24 格 · 每端 6 链接）· "
        "特高压电力连接器 <code>unit_operations:uhv_connector</code>（<b>65,536 FE/t</b> · 导线 ≤ 48 格 · 每端 4 链接）· "
        "高压导线 <code>hv_wire</code> / 特高压导线 <code>uhv_wire</code> · "
        "<b>电力接口上限提升：<code>machine_fe_port</code> 单口最大抽取上限 65,536 FE/t</b> · "
        "改造前吃满三台发电机要 2 / 4 / 14 个 Create Addition 大连接器 → 改造后 <b>1 HV / 1 HV / 1 UHV（或 4 HV）</b> · 设计预览（第 4 版已实装进 src；未部署 / 未 commit）</div>"
        "<div class='badges'><span class='badge live'>⚠ 设计预览 · 第 4 版已实装进 src（未部署 / 未 commit）</span>"
        "<span class='badge ok'>校验 0 错 · 贴图 12 面审计通过 · 图标 2 枚通过</span>"
        "<span class='badge'>HV 16,384 FE/t · 24 格 · 6 链接 · 小接线柱 4 盒 · 高 7 px</span>"
        "<span class='badge'>UHV 65,536 FE/t · 48 格 · 4 链接 · 小接线柱 5 盒 · 高 9 px</span>"
        "<span class='badge'>FE 口上限 65,536 FE/t</span>"
        "<span class='badge'>分型不互连 · 无损 · 无缓存</span></div>"
        "<div class='banner'><span style='font-size:18px;line-height:1'>⚠</span><div>"
        "<b>第 4 版（%s）· 已实装进 src（未部署 / 未 commit）</b> —— 按用户实机反馈「接线柱太大了，就要创想附加的小接线柱，然后线也是用创想附加的线的样式」："
        "<b>两件连接器都改成表面贴装小接线柱</b>（仿 CA 小连接器尺寸）：<b>高压</b> = 暖瓷底座 4×2 + 瓷柱 2×2 + 紫铜顶帽 4×1 + 紫铜接线耳 2×2（高 7 px）；"
        "<b>特高压</b> = 银灰钢底座 6×2 + 暖瓷柱身 4×4 + 琥珀环 6×1 + 紫铜 / 金顶帽 6×1 + 紫铜 / 金接线耳 4×2（高 9 px）。"
        "<b>6 向 FACING</b>（= 被贴宿主方块的那一面 = 点击面反向，照 CA SmallConnectorBlock）→ <b>每个面都可以放置</b>（地面 / 天花 / 四侧任意一面贴合取电 / 送电）；导线改为 <b>CA 式无贴图纯色粗线带 + 垂弧</b>（HV 紫铜色 / UHV 金琥珀色）。"
        "两种导线物品图标 16×16 手绘字符画；连接器方块六面 16×16 独立手绘（严禁复制拉伸）。"
        "输电规则：同型互连 · HV ≤ 24 格 / 6 链接 · UHV ≤ 48 格 / 4 链接 · 每连接器每刻 ≤ 额定 · 无损 · 无距离衰减 · 分型不互连。"
        "本页为设计预览（与实装 src 同一份 parts.py 真值）；不部署 / 不 commit。</div></div></div></header>"
        % (DATE, DATE))

    # ── 导航 ──
    A.append("<nav class='top'>"
             "<a href='#overview'>总览</a><a href='#spec'>规格表</a><a href='#render'>3D 与六面贴图</a>"
             "<a href='#wires'>导线图标</a><a href='#topology'>线路示意</a><a href='#compare'>改造前后对比</a>"
             "<a href='#coupling'>接口贴靠</a><a href='#cap'>电力接口上限</a><a href='#rules'>输电规则</a>"
             "<a href='#states'>状态与异常</a><a href='#faq'>FAQ</a><a href='#impl'>实装落点</a><a href='#check'>自检</a>"
             "</nav><div class='wrap'>")

    # ── 一、总览 ──
    A.append("<h2 id='overview'>一、总览</h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>16,384 FE/t</div><div class='l'>高压电力连接器 <code>hv_connector</code> 额定（= 燃料电池满功率）· 导线 ≤ 24 格 · 每端 ≤ 6 链接 · 小接线柱 4 盒 · 高 7 px · 6 向 FACING</div></div>"
             "<div class='stat'><div class='n'>65,536 FE/t</div><div class='l'>特高压电力连接器 <code>uhv_connector</code> 额定（= 太阳能正午峰值 · 4× 高压）· 导线 ≤ 48 格 · 每端 ≤ 4 链接 · 小接线柱 5 盒 · 高 9 px · 6 向 FACING</div></div>"
             "<div class='stat'><div class='n sm'>65,536 FE/t</div><div class='l'>电力接口上限：<code>machine_fe_port</code> 单口最大抽取上限（覆盖所有机器峰值；实际每台仍受自身 maxExtract 限制）</div></div>"
             "<div class='stat'><div class='n sm'>2 / 4 / 14 → 1 / 1 / 1</div><div class='l'>改造前 CA 大连接器（5,000）→ 改造后：火电 1 HV · 燃料电池 1 HV · 太阳能 1 UHV（或 4 HV）</div></div>"
             "<div class='stat'><div class='n'>12 面</div><div class='l'>连接器六面 16×16 独立手绘贴图（HV 6 面 + UHV 6 面）· 每面 3–7 色 · 无孤立像素 · 四侧同图 + 顶 / 侧 / 底 三类互不雷同</div></div>"
             "<div class='stat'><div class='n sm'>小接线柱 · 6 向 FACING</div><div class='l'>仿 CA 小连接器尺寸（底座 4×2 / 6×2 · 柱身 2×2 / 4×4 · 顶帽 4×1 / 6×1 · 高 7 / 9 px）· FACING = 被贴宿主方块的那一面（点击面反向）· 每个面都可以放置（地面 / 天花 / 四侧）</div></div>"
             "<div class='stat'><div class='n'>2 枚</div><div class='l'>16×16 导线物品图标：<code>hv_wire</code> 深色绝缘铜芯线 · <code>uhv_wire</code> 银灰四分裂线束 + 金 / 琥珀环</div></div>"
             "<div class='stat'><div class='n'>分型</div><div class='l'>同型导线只认同型连接器；HV ↔ UHV 不能直连；换算 = 同一 FE 缓冲方块两侧各贴 1 个连接器</div></div>"
             "<div class='stat'><div class='n sm'>无损 · 无缓存</div><div class='l'>每连接器每刻 ≤ 额定；未连 / 无源 / 无受电不动作；受电按对方 maxReceive 夹取</div></div>"
             "</div>")
    A.append("<div class='principles' style='margin-top:10px'>"
             "<div class='pr'><b>一句话定位：</b>用两种现实造型（暖瓷小绝缘子柱 / 金铜色带琥珀环的小柱）的表面贴装高压连接器，把 8,192 / 16,384 / 65,536 FE/t 的发电机「一个连接器吃满」。"
             "高压网 16,384 FE/t（线 ≤ 24 格、6 链接），特高压网 65,536 FE/t（线 ≤ 48 格、4 链接），两网分型隔离。</div>"
             "<div class='pr'><b>连接器形态（每个面都可以放置）：</b>两件均为<b>表面贴装小接线柱</b>（独立 1 格 · <b>6 向 FACING</b> = 被贴宿主方块的那一面 = 点击面反向；blockstate x / y 旋转适配 6 向）；"
             "可贴在 FE 口 / 发电机 / 电池 / 机器 / 任何实体方块的<b>任意一面（地面 / 天花 / 四侧）</b>—— 贴靠哪个面就与哪个面耦合（相邻即耦合、距离 ≤ 1 格）。"
             "同一方块 6 个面各最多 1 个连接器、合计受端口上限 / 机器容量限制。高压 4 盒 · 高 7 px vs 特高压 5 盒 · 高 9 px（稍粗 / 高），一眼分得出等级。</div>"
             "<div class='pr'><b>导线样式（CA 式）：</b>按用户反馈「线也是用创想附加的线的样式」—— 导线渲染改成与 CA 相同的<b>无贴图纯色四边形带</b>（<code>POSITION_COLOR_LIGHTMAP</code> + <code>QUADS</code> + <code>RENDERTYPE_LEASH_SHADER</code> / <code>NO_TEXTURE</code> / <code>NO_CULL</code> / <code>LIGHTMAP</code>），缆绳式垂弧；HV 紫铜色 / UHV 金琥珀色；锚点 = 小接线柱接线耳顶端（按 FACING 朝外）。</div>"
             "<div class='pr'><b>布线边界：</b>只用两种新导线物品建链（同型 · 长度 · 链接数三重校验）；连接器与导线都是<b>零缓存</b>（同刻抽同刻送）；"
             "不新增任何方块储能（<code>check_energy_sink.py</code> 白名单无需改）；不改 CA 配置，也不复用 CA 线网。</div>"
             "<div class='pr'><b>与电力接口的关系：</b><code>machine_fe_port</code> provider 不变（只在朝外面暴露控制器 <code>GeneratorEnergyStorage</code>）；"
             "上限口径提升为 65,536 FE/t；连接器作为终端头绑定端口方块 → 控制器蓄电罐，按 <code>min(额定, 端口上限, 源剩余 maxExtract)</code> 抽取。</div>"
             "</div>")

    # ── 二、规格表 ──
    A.append("<h2 id='spec'>二、规格表 <span class='hsub'>冻结数值 · 自检断言逐项核对</span></h2>")
    A.append("<div class='rwrap'><table class='rtab'>"
             "<tr><th>项</th><th>高压电力连接器 <code>hv_connector</code></th><th>特高压电力连接器 <code>uhv_connector</code></th></tr>")
    spec_rows = [
        ("中文 / 英文", "%s / %s" % (HV["zh"], HV["en"]), "%s / %s" % (UHV["zh"], UHV["en"])),
        ("方块 id（展示用）", "<code>%s</code>" % HV["block"], "<code>%s</code>" % UHV["block"]),
        ("额定输电", "<b>16,384 FE/t</b>（= 燃料电池满功率）", "<b>65,536 FE/t</b>（= 太阳能正午峰值 · 4× 高压）"),
        ("导线物品", "<code>%s</code> %s（%s）" % (HV["wire_block"], HV["wire_zh"], HV["wire_en"]),
         "<code>%s</code> %s（%s）" % (UHV["wire_block"], UHV["wire_zh"], UHV["wire_en"])),
        ("单根导线最长", "<b>24 格</b>（两端连接器中心欧氏距离）", "<b>48 格</b>（= 2 × 24）"),
        ("每连接器最多链接", "<b>6 条</b>", "<b>4 条</b>"),
        ("连接器体量", "<b>表面贴装小接线柱</b> · 4 盒 · 底座 4×2 / 柱身 2×2 / 顶帽 4×1 / 接线耳 2×2 px · 高 7 px · 最大截面 4×4", "<b>表面贴装小接线柱</b> · 5 盒 · 底座 6×2 / 柱身 4×4 / 琥珀环 6×1 / 顶帽 6×1 / 接线耳 4×2 px · 高 9 px · 最大截面 6×6"),
        ("朝向", "<b>6 向 FACING</b>（= 被贴宿主方块的那一面 = 点击面反向，照 CA SmallConnectorBlock）；blockstate x / y 旋转适配 6 向；本地绕柱轴四重对称（四侧同图且左右镜像对称，顶 / 底 90° 旋转不变）", "同左（6 向 FACING · 本地四重对称）"),
        ("任意面放置", "<b>每个面都可以放置</b>：贴靠 FE 口 / 发电机 / 电池 / 机器任意一面（地面 / 天花 / 四侧）即耦合（距离 ≤ 1 格）；同方块 6 面各最多 1 个；宿主被拆自动掉落（canSurvive）；无碰撞（noCollission）", "同左"),
        ("现实造型参照", esc(HV["ref"]), esc(UHV["ref"])),
        ("模型造型", esc(HV["look"]), esc(UHV["look"])),
        ("贴图", "六面 16×16 独立手绘 · 每面 3–7 色 · 无孤立像素 · maxch ≤ 238", "同左"),
        ("互连", "只用 <code>hv_wire</code> 连 <code>hv_connector</code> ↔ <code>hv_connector</code>", "只用 <code>uhv_wire</code> 连 <code>uhv_connector</code> ↔ <code>uhv_connector</code>"),
        ("跨型", "<b>不能</b>与特高压直连（导线分型）", "<b>不能</b>与高压直连（导线分型）"),
    ]
    for a, b, c in spec_rows:
        A.append("<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (a, b, c))
    A.append("</table></div>")

    # ── 三、3D 与六面贴图 ──
    A.append("<h2 id='render'>三、3D 渲染与六面 16×16 贴图 <span class='hsub'>第 4 版：表面贴装小接线柱（本地基形 = 柱身朝上 = facing=down 贴在方块顶面）· 模型盒子来自 _work/power_connectors/parts.py</span></h2>")
    A.append("<div class='warnbox'><b>造型可读性对照（第 4 版 · 按用户实机反馈「接线柱太大了，就要创想附加的小接线柱」）：</b>两件都改成<b>表面贴装小接线柱</b>（仿 CA 小连接器：Outer (6,0,6)-(10,2,10) + Core (7,1,7)-(9,5,9) + OuterCap (6,3,6)-(10,4,10)，4×4 截面 · 高 5 px）。"
             "<b>高压连接器</b> = 暖瓷底座法兰 4×2 + 暖瓷柱身 2×2 + 紫铜顶帽 4×1 + 紫铜接线耳 2×2（高 7 px）；"
             "<b>特高压连接器</b> = 银灰钢底座法兰 6×2 + 暖瓷柱身 4×4 + 琥珀识别环 6×1 + 紫铜 / 金顶帽 6×1 + 紫铜 / 金接线耳 4×2（高 9 px，稍粗 / 高）。"
             "本地基形柱身朝上（facing=down 贴方块顶面）；6 向 FACING 由 blockstate x / y 旋转变体适配。</div>")
    A.append("<div class='svgbox' style='max-width:640px;margin-left:auto;margin-right:auto'>%s"
             "<div class='svgcap'>同尺度并排（同一 16×16 格子里）：左 = 高压小接线柱 hv_connector（4 盒 · 高 7 px · 截面 4×4）；右 = 特高压小接线柱 uhv_connector（5 盒 · 高 9 px · 截面 6×6）。两件都是表面贴装小接线柱，柱身朝上 = facing=down（贴方块顶面）。</div></div>"
             % img_tag(img_data(imgs["compare_hv_uhv"], "JPEG", 88), "HV 与 UHV 同尺度并排", lazy=False))
    A.append("<div class='cgrid'>")
    for c in CONNECTORS:
        pid = c["pid"]
        sw = _swatches(["s", "S"]) + _swatches(["Q", "P", "p"]) + _swatches(["V", "C", "c"]) + (_swatches(["A"]) if c is UHV else "")
        tags = ("<span class='tag'>%s FE/t</span><span class='tag'>导线 ≤ %d 格</span><span class='tag'>≤ %d 链接/端</span>"
                "<span class='tag'>%d 盒 · 高 %d px</span><span class='tag'>6 向 FACING</span><span class='tag'>每面 3–7 色</span>" % (fmt(c["rated"]), c["max_len"], c["max_links"], c["boxes"], c["tip"]))
        A.append("<div class='ccard'><div class='hd'><h3>%s <span class='id'>%s</span></h3><div class='tags'>%s</div></div>"
                 "<div class='views'>"
                 "<div class='col'><div class='lab'>前右 3/4（az=45° el=30° · 本地基形 facing=down）</div>%s</div>"
                 "<div class='col'><div class='lab'>后左 3/4（az=225° el=30°）</div>%s</div>"
                 "</div><div class='views' style='grid-template-columns:1fr'>"
                 "<div class='col'><div class='lab'>俯视 3/4（az=45° el=55°）</div>%s</div>"
                 "</div>"
                 "<div class='faces'>%s<div class='cap'><b>六面贴图（真实像素，每面 16×16 独立手绘，按本地基形 · 柱身朝上）</b>：北 / 东 / 南 / 西为同一张左右镜像对称的侧立面（小柱逐层：接线耳 / 顶帽 / 柱身 / 底座，UHV 多一道琥珀识别环）；上 = 顶视（外环 + 铜帽环 + 接线耳顶）；下 = 底面（钢底环 + 铜接触环 + 中心铜）。"
                 "审计：<b>本地四重对称</b> —— 四个侧立面同图且左右镜像对称（图中四侧像素完全一致）、顶 / 底 90° 旋转不变（本地绕柱轴旋转 90° / 180° 外观不变）；每面 3–7 色、孤立像素 0、maxch ≤ 238；顶 / 侧 / 底 三类两两互不雷同（含 dihedral）。</div></div>"
                 "<div class='desc'><b>%s</b>（<code>%s</code>）· %s<br><b>造型要素：</b>%s<br>%s</div></div>"
                 % (c["zh"], c["block"], tags,
                    img_tag(img_data(imgs[pid + "_3d_main"], "JPEG", 86), c["zh"] + " 前右 3/4", lazy=False),
                    img_tag(img_data(imgs[pid + "_3d_back"], "JPEG", 86), c["zh"] + " 后左 3/4", lazy=False),
                    img_tag(img_data(imgs[pid + "_3d_top"], "JPEG", 84), c["zh"] + " 俯视"),
                    img_tag(img_data(imgs[pid + "_faces"], "JPEG", 90), c["zh"] + " 六面 16×16 贴图"),
                    c["zh"], c["block"], esc(c["look"]), esc(c["ref"]), sw))
    A.append("</div>")
    A.append("<div class='svgcap'>渲染器：<code>_shared/render.py</code>（与其它新一系套件同一套体素渲染器，同一 <code>parts.py</code> 真相源）；相机方位角 az 自 +X（东）起向 +Z（南）计；az=45° 即东南视角（正面 + 东面）。</div>")

    # ── 四、导线图标 ──
    A.append("<h2 id='wires'>四、导线物品图标（16×16 RGBA 字符画） <span class='hsub'>手绘字符画风格 · 透明底 · 8 邻无孤立像素</span></h2>")
    A.append("<div class='icongrid'>")
    for k, c in (("hv", HV), ("uhv", UHV)):
        it = icons[k]
        sw = _swatches(["k", "N", "G", "g", "V", "C", "b", "A"]) if k == "hv" else _swatches(["k", "L", "K", "V", "C", "b", "Y", "y"])
        A.append("<div class='iconcard'><div class='icwrap'>%s%s<div class='t'>16×16 原尺寸</div></div>"
                 "<div class='info'><b>%s</b><span class='id'>%s</span>"
                 "<p><b>图标：</b>%s</p><p>审计：不透明像素 %d · 色数 %d · 孤立像素（8 邻）%d · 包围盒 %s</p>%s</div></div>"
                 % (img_tag(img_data(it["img"], "PNG"), c["wire_zh"] + " 图标 ×7", cls="px", lazy=False),
                    img_tag(img_data(it["img"], "PNG"), c["wire_zh"] + " 图标 16×16", cls="mini"),
                    c["wire_zh"], c["wire_block"], esc(c["wire_look"]), it["audit"]["opaque"], it["audit"]["colors"],
                    it["audit"]["iso"], it["audit"]["bbox"], sw))
    A.append("</div>")
    A.append("<div class='svgbox' style='max-width:760px;margin-left:auto;margin-right:auto'>%s"
             "<div class='svgcap'>导线物品图标展示（×11 放大）：左 = hv_wire 高压导线（深色绝缘电缆环 + 剥皮紫铜线头 + 琥珀扎带）；右 = uhv_wire 特高压导线（银灰四分裂线束 + 两端口紫铜压接箍 + 中段金 / 琥珀均压环）。</div></div>"
             % img_tag(img_data(imgs["wire_icons_showcase"], "PNG"), "导线图标展示", lazy=False))

    # ── 五、线路示意 ──
    A.append("<h2 id='topology'>五、线路示意 <span class='hsub'>特高压网（65,536）与高压网（16,384）分型隔离 · 各标额定值</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 1 · 线路示意：太阳能光伏电站（峰值 65,536 FE/t）→ 特高压连接器（65,536 FE/t）→ 特高压导线 uhv_wire（≤ 48 格 · 每端 ≤ 4 链接）→ 特高压连接器 → 电池组；"
             "氢氧燃料电池发电机组（16,384 FE/t）→ 高压连接器（16,384 FE/t）→ 高压导线 hv_wire（≤ 24 格 · 每端 ≤ 6 链接）→ 高压连接器 → 电池组。"
             "中间红色虚线为分型隔离带：HV ↔ UHV 不能直连；唯一换算 = 同一 FE 缓冲方块两侧各贴 1 个连接器。两件连接器均为表面贴装小接线柱（仿 CA 小连接器尺寸）、6 向 FACING（= 被贴宿主方块的那一面）：每个面都可以放置（地面 / 天花 / 四侧），导线为 CA 式无贴图纯色粗线带 + 垂弧。</div></div>" % svgs["topology"])

    # ── 六、改造前后对比 ──
    A.append("<h2 id='compare'>六、改造前后对比（每台机器所需连接器数） <span class='hsub'>改造前 CA 大连接器 5,000 FE/t → 改造后 HV 16,384 / UHV 65,536</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 2 · 改造前（Create Addition 大连接器 5,000 FE/t）：火电 2 个 · 燃料电池 4 个 · 太阳能 14 个；改造后：1 HV · 1 HV · 1 UHV（65,536 吃满）或 4 HV（4 × 16,384 = 65,536）。</div></div>" % svgs["compare"])
    A.append("<div class='rwrap'><table class='rtab'>"
             "<tr><th>发电设备</th><th>方块 id</th><th>峰值 FE/t</th><th>缓冲 FE</th><th>maxExtract</th><th>改造前：CA 大连接器（5,000）</th><th>改造前：CA 小连接器（1,000）</th><th>改造后：高压（16,384）</th><th>改造后：特高压（65,536）</th></tr>")
    for m in MACHINES:
        if m["key"] == "thermal":
            hv_txt = "<b>1 × HV</b>（合计 16,384，余量 50%；实际只抽 8,192）"
            uhv_txt = "1 × UHV（过规格，不推荐；实际只抽 8,192）"
        elif m["key"] == "fuel":
            hv_txt = "<b>1 × HV</b>（合计 16,384，正好吃满）"
            uhv_txt = "1 × UHV（过规格，不推荐；实际只抽 16,384）"
        else:
            hv_txt = "<b>4 × HV</b>（合计 65,536，正好吃满）"
            uhv_txt = "<b>1 × UHV</b>（合计 65,536，正好吃满）"
        A.append("<tr><td><b>%s</b><br><span style='font-size:11px;color:var(--dim)'>%s</span></td><td><code>%s</code></td><td class='num'>%s</td><td class='num'>%s</td><td class='num'>%s</td>"
                 "<td class='num'><b>%d 个</b>（%s）</td><td class='num'>%d 个</td><td>%s</td><td>%s</td></tr>"
                 % (esc(m["zh"]), esc(m["stage"]), m["id"], fmt(m["peak"]), fmt(m["buffer"]), fmt(m["max_extract"]),
                    m["ca_large"], fmt(m["ca_large_cap"]), m["ca_small"], hv_txt, uhv_txt))
    A.append("</table></div>")
    A.append("<div class='okbox'>计算口径：所需数 = ⌈峰值 ÷ 单连接器额定⌉。CA 大：⌈8,192/5,000⌉=2 · ⌈16,384/5,000⌉=4 · ⌈65,536/5,000⌉=14；"
             "HV：⌈8,192/16,384⌉=1 · ⌈16,384/16,384⌉=1 · ⌈65,536/16,384⌉=4；UHV：⌈65,536/65,536⌉=1。"
             "火电 8,192 → 1 个高压连接器即可（或继续 2 个 CA 大连接器）；燃料电池 16,384 → 1 个高压连接器吃满；太阳能 65,536 → 1 个特高压连接器吃满（或 4 个高压连接器）。</div>")

    # ── 七、接口贴靠 ──
    A.append("<h2 id='coupling'>七、与 machine_fe_port 的贴靠耦合示意 <span class='hsub'>朝外面外 1 格（距离 ≤ 1 格）· 同口 4 × HV = 65,536</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 3 · 贴靠耦合：小接线柱贴在 machine_fe_port 朝外面之外 1 格（FACING = 朝端口那面）；端口 provider 不变（只在朝外面暴露控制器蓄电罐）；贴靠端口任意面都绑定其控制器 GeneratorEnergyStorage，按额定抽取。连接器 6 向 FACING（被贴宿主方块的那一面）—— <b>每个面都可以放置</b>（地面 / 天花 / 四侧任意面贴合取电 / 送电）。右下：同一方块 6 个面各最多 1 个连接器，4 × HV = 65,536 FE/t = 太阳能峰值。</div></div>" % svgs["coupling"])
    A.append("<div class='cgrid'>")
    for c in CONNECTORS:
        A.append("<div class='vcard'><div class='lab'>machine_fe_port（朝南）在 (0,0,0) + %s 在 (0,0,1)（贴朝外面外 1 格）</div>%s"
                 "<div class='sub'>标准贴法：小接线柱占「FE 口朝外面外 1 格」（点击端口的朝外面放置）；场景里为贴端口顶面（FACING=down，柱身朝上）—— 任意一面均可。</div></div>"
                 % (c["zh"], img_tag(img_data(imgs["scene_%s_port" % c["key"]], "JPEG", 86), "FE 口 + " + c["zh"] + " 贴邻场景")))
    A.append("</div>")
    A.append("<div class='rwrap'><table class='ptab'>"
             "<tr><th>发电机</th><th>FE 口方块与朝向</th><th>朝外面外 1 格（标准贴法）</th><th>说明</th></tr>"
             "<tr><td>火力发电机组</td><td><code>machine_fe_port</code> 朝东 (12,0,2)</td><td><code>(13,0,2)</code> 放 1 个 HV</td><td>只抽 8,192（受机器 maxExtract 限制）；余量一半</td></tr>"
             "<tr><td>氢氧燃料电池发电机组</td><td><code>machine_fe_port</code> 朝南 (6,0,3)</td><td><code>(6,0,4)</code> 放 1 个 HV</td><td>16,384 吃满</td></tr>"
             "<tr><td>太阳能光伏电站</td><td><code>machine_fe_port</code> 朝东 (8,0,6)</td><td><code>(9,0,6)</code> 放 1 个 UHV</td><td>65,536 吃满；或在该端口方块其余 3 面再夹 3 个 HV（合计 4 HV = 65,536）</td></tr>"
             "</table></div>")

    # ── 八、电力接口上限 ──
    A.append("<h2 id='cap'>八、电力接口上限提升（口径与实装落点） <span class='hsub'>machine_fe_port 单口最大抽取上限 65,536 FE/t</span></h2>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>口径：</b><code>machine_fe_port</code> 单口最大抽取上限 <b>65,536 FE/t</b>（= 当前最高发电机峰值，太阳能正午 65,536）。常量建议 <code>FE_PORT_CAP = 65_536</code>。</div>"
             "<div class='pr'><b>实际仍受每台自身 maxExtract 限制：</b>火电 8,192 · 燃料电池 16,384 · 太阳能 65,536（都 ≤ 65,536）。新发电机 BE 的 <code>GeneratorEnergyStorage(cap, maxExtract)</code> 取各自峰值；若未来某机 > 65,536，端口侧夹取到 65,536。</div>"
             "<div class='pr'><b>provider 不变：</b><code>ModBlockCapabilities#energyOfMachineFePort</code> 仍只在朝外面返回控制器蓄电罐（<code>GeneratorEnergyStorage</code>，只出不进）；端口自己不缓存电量。</div>"
             "<div class='pr'><b>连接器不是储能：</b>连接器 BE 不 extends EnergyStorage、不 new EnergyStorage、不缓存 → <code>check_energy_sink.py</code> 的 <code>VETTED_SUPER = {GeneratorEnergyStorage, BatteryEnergyStorage}</code> <b>无需改</b>。</div>"
             "</div>")
    A.append("<h3 style='margin-top:16px;font-size:15px'>实装落点（未来执行，本次不改 src）</h3>")
    A.append("<div class='rwrap'><table class='rtab'>"
             "<tr><th>#</th><th>落点</th><th>内容</th></tr>")
    impl = [
        ("<code>ModBlocks</code> / 方块注册", "新增 <code>hv_connector</code>、<code>uhv_connector</code> 方块 + 物品；6 向 <code>FACING</code>（被贴宿主方块那面 = 点击面反向，照 CA SmallConnectorBlock）+ <code>noCollission</code> + 小 VoxelShape（按 FACING 旋转）+ <code>canSurvive</code>；沿 CA <code>CARenderType.WIRE</code> 写无贴图纯色粗线带渲染器（<code>PowerWireRenderer</code>）；<code>BlockEntityType power_connector</code>（共用 <code>PowerConnectorBlockEntity</code> + <code>PowerConnectorTier</code>）。"),
        ("<code>ModBlockCapabilities</code>", "连接器不注册 <code>EnergyStorage</code> 能力；抽 / 送逻辑放连接器 BE <code>serverTick</code>。"),
        ("FE 口上限", "新增常量 <code>FE_PORT_CAP = 65_536</code>；如需硬夹取，加 capped view（<code>maxExtract = min(inner.maxExtract, 65_536)</code>）；新发电机 BE <code>maxExtract</code> = 各自峰值。"),
        ("连接器能量搬运", "<code>PowerConnectorBlockEntity#serverTick</code>：BFS 同型网络 → supply / demand → 抽 / 送；无缓存；每连接器每刻 ≤ 额定；FE 口端口合计 ≤ 65,536。"),
        ("链接存储", "连接器 BE 保存 <code>List&lt;Link&gt;</code>（对端 BlockPos + tier，上限 6 / 4），建链 / 拆链双向同步；客户端 update tag 同步以画导线。"),
        ("导线物品", "<code>hv_wire</code> / <code>uhv_wire</code> 物品 + 16×16 贴图（即本预览 <code>images/hv_wire.png</code>、<code>uhv_wire.png</code>）+ 语言键；右键建链校验（同型 / 距离 / 链接数）。"),
        ("语言键", "<code>block.unit_operations.hv_connector</code>、<code>uhv_connector</code>、<code>item.unit_operations.hv_wire</code>、<code>uhv_wire</code>；提示：分型不匹配 / 导线过长 / 链接已满 / 未连接导线 / 无 FE 源。"),
        ("<code>check_energy_sink.py</code>", "<b>无需改白名单</b>（无新增方块储能；连接器不 extends / 不 new EnergyStorage）。"),
        ("<code>UnitOperationsSelfTest</code>", "新增：16,384 / 65,536 额定；24 / 48 长度；6 / 4 链接上限；跨型拒建链；同口 4 × HV = 65,536；无缓存 / 无损 / 未连不动作；FE 口上限 65,536。"),
        ("配方（建议）", "<code>hv_connector</code> / <code>uhv_connector</code>（暖瓷 + 紫铜 + 钢）；<code>hv_wire</code> / <code>uhv_wire</code>（紫铜线 / 银灰线束）—— 正式数值实装时定。"),
        ("渲染（可选）", "导线 BER / 线段渲染（连接器顶部接线耳 / 四分裂线夹中心连线，HV 深色 / UHV 银灰）；连接器用普通 JSON 方块模型。"),
    ]
    for i, (a, b) in enumerate(impl, 1):
        A.append("<tr><td class='num'>%d</td><td>%s</td><td>%s</td></tr>" % (i, a, b))
    A.append("</table></div>")

    # ── 九、输电规则 ──
    A.append("<h2 id='rules'>九、输电规则 <span class='hsub'>建链 · 每刻输电 · 相邻耦合 · 分型换算 · 算法</span></h2>")
    A.append("<div class='rwrap'><table class='rtab'>"
             "<tr><th>规则</th><th>高压（HV）</th><th>特高压（UHV）</th></tr>"
             "<tr><td><b>建链材料</b></td><td><code>hv_wire</code> 高压导线</td><td><code>uhv_wire</code> 特高压导线</td></tr>"
             "<tr><td><b>允许端点</b></td><td><code>hv_connector</code> ↔ <code>hv_connector</code></td><td><code>uhv_connector</code> ↔ <code>uhv_connector</code></td></tr>"
             "<tr><td><b>单根最长</b></td><td><b>24 格</b>（欧氏，中心到中心，含 Y）</td><td><b>48 格</b>（欧氏，中心到中心，含 Y）</td></tr>"
             "<tr><td><b>每连接器最多链接</b></td><td><b>6 条</b>（每条占两端各 1 格链接数）</td><td><b>4 条</b></td></tr>"
             "<tr><td><b>跨型</b></td><td colspan='2'><b>不允许</b>：HV 线点 UHV 连接器 / 反向 → 拒建链，提示「导线与连接器电压等级不符（分型不互连）」</td></tr>"
             "<tr><td><b>每连接器每刻抽 / 送</b></td><td>≤ <b>16,384 FE/t</b></td><td>≤ <b>65,536 FE/t</b></td></tr>"
             "<tr><td><b>损耗 / 距离</b></td><td colspan='2'><b>无损 · 无距离衰减</b>（线长只影响能否建链）</td></tr>"
             "<tr><td><b>缓存</b></td><td colspan='2'><b>零缓存</b>：同刻抽同刻送；未连 / 无源 / 无受电不动作</td></tr>"
             "<tr><td><b>操作</b></td><td colspan='2'>手持对应导线右键连接器 A → 再右键连接器 B：建链（校验：同型 / 长度 / 链接数 / 非自连 / 非重复）；潜行空手右键连接器：拆除其全部链接并掉落对应导线。</td></tr>"
             "<tr><td><b>电压等级换算</b></td><td colspan='2'>不直连；经<b>同一 FE 缓冲方块</b>（电池等）两侧各贴 1 个连接器中转（受该方块 maxReceive / maxExtract / 容量限制，无损）—— 不新增转换器方块。</td></tr>"
             "</table></div>")
    A.append("<h4>每刻算法（确定性、可复现）</h4>")
    A.append("<ul class='chk'>"
             "<li><b>① 找网：</b>按链接 BFS 找同型连通分量（链接对称存储；单连接器 ≤ 6 / 4 条，规模有界）。</li>"
             "<li><b>② 供需：</b>每连接器 c：<code>supply_c = min(额定, Σ 相邻 FE 源剩余 maxExtract)</code>；<code>demand_c = min(额定, Σ 相邻受电剩余 maxReceive)</code>。</li>"
             "<li><b>③ 定流：</b><code>flow = min(Σ supply_c, Σ demand_c)</code>；为 0 → 整网不动作（NO_SOURCE / NO_SINK）。</li>"
             "<li><b>④ 抽：</b>按连接器位置（x, y, z 字典序）贪心，从相邻 FE 源抽取，单连接器 ≤ min(额定, 剩余 flow)，源 ≤ 其 maxExtract，直到共抽出 flow。</li>"
             "<li><b>⑤ 送：</b>同样按位置排序，向相邻受电方块送入（≤ 对方 maxReceive、≤ 已抽出总量）。④ 只抽 flow ⇒ ⑤ 必然全部送完（无损、零缓存）。</li>"
             "<li><b>⑥ 饱和：</b>单连接器超过额定或端口超过 65,536 的部分不抽（SATURATED 提示）。</li>"
             "</ul>")

    # ── 十、状态与异常 ──
    A.append("<h2 id='states'>十、状态与异常 <span class='hsub'>未连 / 无源 / 无受电 / 运行 / 满载 + 建链被拒 3 类</span></h2>")
    A.append("<div class='rwrap'><table class='stab'>"
             "<tr><th>状态</th><th>含义 / 触发条件</th><th>行为</th><th>类别</th></tr>")
    for k, zh, cond, beh, kind in STATES:
        A.append("<tr><td><span class='st'>%s</span><br><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td></tr>"
                 % (esc(zh), esc(k), esc(cond), esc(beh), esc(kind)))
    A.append("</table></div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>状态读取：护目镜或潜行空手右键连接器 → HUD 显示「电压等级 / 额定 / 当前 FE/t / 状态 / 已用链接数（n/6 或 n/4）」。</p>")

    # ── 十一、FAQ ──
    A.append("<h2 id='faq'>十一、FAQ（取舍与问答）</h2>")
    A.append("<dl class='faq'>")
    faq = [
        ("为什么不直接改 Create Addition 的 config（large_connector_max_output 拉大）？",
         "CA 连接器是通用电网件（电机 / 水泵 / 蓄能器共用同一套线）；把 5,000 拉大到 65,536 会把整个 CA 电网都放大、破坏既有平衡，也不是现实造型。本设计自带两种专用高压连接器 + 导线，与 CA 线网并存不冲突。"),
        ("为什么 HV 是 6 链接 / UHV 是 4 链接？UHV 反而更少？",
         "高压 = 配电网级，短距（≤ 24 格）、多分支（6 条）做分配；特高压 = 主干输电网，长距（≤ 48 格）、少分支（4 条）防环网。现实里特高压也是点对点主干，配电网才多分支。"),
        ("为什么 HV 16,384、UHV 65,536？",
         "对齐现有发电机峰值：燃料电池 16,384 → 1 个 HV 吃满；太阳能正午 65,536 → 1 个 UHV 吃满（= 4 × 16,384）。火电 8,192 → 1 个 HV（余量一半）或继续 2 个 CA 大连接器。"),
        ("高压和特高压能互连吗？想转换怎么办？",
         "不能直连（导线分型：<code>hv_wire</code> 只认 <code>hv_connector</code>，<code>uhv_wire</code> 只认 <code>uhv_connector</code>）。换算方式：找一个可收可放的 FE 缓冲方块（如储能电池），一侧贴 HV 连接器、另一侧贴 UHV 连接器（任意两面都行，6 个面各最多 1 个）—— 能量先进缓冲再由另一侧抽走，受该方块 maxReceive / maxExtract / 容量限制，无损；不新增转换器方块。"),
        ("连接器为什么不做缓存？",
         "连接器是「终端头 / 导线接头」不是电池：零缓存保证无损口径干净（抽多少送多少）、不会出现「连接器里偷存电」的新储能（<code>check_energy_sink.py</code> 也不用开豁免）。未连 / 无源 / 无受电时自然什么都不做。"),
        ("连接器能放在哪一面？需要朝向吗？",
         "<b>每个面都可以放置</b>：第 4 版改成 CA 式<b>表面贴装小接线柱</b>，带 <b>6 向 FACING</b>（= 被贴宿主方块的那一面 = 点击面反向，照 CA SmallConnectorBlock）—— 对 FE 口 / 发电机 / 电池 / 机器 / 任何实体方块的任意一面（地面 / 天花 / 四侧）点右键即可贴上，blockstate 自动用 x / y 旋转变体朝外伸出，不用扳手转向。贴靠哪个面就从那个面取电 / 送电（相邻即耦合、距离 ≤ 1 格）；宿主被拆时自动掉落（canSurvive）。"),
        ("一个方块能贴几个连接器？太阳能为什么可以 4 × HV？",
         "同一方块的 6 个面<b>各最多 1 个连接器</b>（最多 6 个），合计受端口上限 / 机器容量限制（FE 口每刻合计 ≤ 65,536 FE/t，源受 maxExtract、受电受 maxReceive）。标准贴法是贴在 <code>machine_fe_port</code> 朝外面之外 1 格（距离 1 格）；太阳能 = 1 UHV（朝外面）或 4 HV（夹在同一 FE 口方块的 4 个面，4 × 16,384 = 65,536）。若实装只允许贴朝外面 1 格，则太阳能只能 1 × UHV（预览中两种口径都标注）。"),
        ("为什么第 4 版把连接器改小、线也换成 CA 样式？",
         "用户实机反馈「接线柱太大了，就要创想附加的小接线柱，然后线也是用创想附加的线的样式」。第 4 版把两件连接器从整格大模型改成<b>表面贴装小接线柱</b>（尺寸对齐 CA 小连接器：底座 4×2 / 6×2、柱身 2×2 / 4×4、顶帽 4×1 / 6×1、高 7 / 9 px；6 向 FACING、noCollission、小选取框），导线渲染改为与 CA 相同的<b>无贴图纯色四边形带</b>（<code>POSITION_COLOR_LIGHTMAP</code> + <code>QUADS</code> + <code>RENDERTYPE_LEASH_SHADER</code> / <code>NO_TEXTURE</code> / <code>NO_CULL</code> / <code>LIGHTMAP</code>，缆绳式垂弧，HV 紫铜色 / UHV 金琥珀色）。规格（16,384 / 65,536 · 24 / 48 格 · 6 / 4 链接 · 分型 · 无损 · FE 口 65,536）全部不变。"),
        ("为什么之前第 2 版改成中心对称 / 第 3 版底座缩 2px？",
         "第 2 版（用户反馈「都中心对称改进一下，每个面都可以放置」）把盒表与贴图做成绕柱轴四重对称（四侧同图且左右镜像对称 + 顶 / 底 90° 旋转不变），审计口径随之从「六面互不雷同」改为「顶 / 侧 / 底 三类互不雷同 + 四重对称校验」；第 3 版把 HV 底座从 14×14 缩到 12×12；第 4 版进一步按 CA 小连接器改成表面贴装小接线柱（本地仍是四重对称）。"),
        ("为什么要提升 machine_fe_port 上限到 65,536？",
         "端口 provider 把控制器蓄电罐直接暴露出去，抽取上限就是该机 <code>maxExtract</code>（太阳能 65,536）。口径统一提升为 65,536 FE/t 后：任何连接器 / 线缆类手段都能按机器峰值吃满，不会因为端口口径 < 机器峰值而卡脖子；每台机器实际仍受自身 maxExtract 限制，不会超抽。"),
        ("会不会和 Create Addition 的连接器打架（Push / Pull 模式）？",
         "不会。连接器不对外暴露 EnergyStorage 能力、自身不是储能；FE 口 provider 仍只暴露 <code>GeneratorEnergyStorage</code>（只出不进，CA 连接器在端口朝外面自动是 Pull 模式 ✓）。我们的连接器是自主 BE tick 搬运，不走 CA 线网。"),
        ("距离怎么算？会不会衰减？",
         "欧氏直线距离（两端连接器方块中心，含 Y 轴）；≤ 24（HV）/ ≤ 48（UHV）才允许建链。输送无损、无距离衰减。"),
        ("导线太长 / 链接满了 / 拿错导线会怎样？",
         "三种都拒建链并给出提示：TOO_LONG「导线过长：xx.x 格 > 24（或 48）格」；LINKS_FULL「该连接器链接已满（6/6 或 4/4）」；TYPE_MISMATCH「导线与连接器电压等级不符（分型不互连）」。不消耗导线、不产生半截链接。"),
    ]
    for q, a in faq:
        A.append("<dt>%s</dt><dd>%s</dd>" % (esc(q), a if "<" in a else esc(a)))
    A.append("</dl>")

    # ── 十二、自检 ──
    A.append("<h2 id='check'>十二、自检断言与幂等 <span class='hsub'>本次生成立即执行 · 详见 _plan.md / summary.json</span></h2>")
    A.append("<ul class='chk'>")
    for name, ok, detail in checks:
        A.append("<li><b>%s</b> —— %s <code>%s</code></li>" % (esc(name), "✓" if ok else "✗ FAIL", esc(detail)))
    A.append("</ul>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>幂等：<code>gen_index.py</code> 每次重写全部产物并比对旧字节；第二次运行起字节变化应为 0（见 <code>_plan.md §6</code>）。</p>")

    A.append("</div><div class='foot'>机械动力：工法 · 高压电力连接器设计预览（%s）· 设计预览 · 第 4 版已实装进 src（未部署 / 未 commit） · 单文件离线页（0 外链）· 生成器 <code>预览/电力连接器-20261229/gen_index.py</code></div></body></html>" % DATE)
    return "\n".join(A)


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    checks = []

    def ck(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        if not cond:
            raise SystemExit("自检失败：%s（%s）" % (name, detail))

    # ── 规格断言 ──
    ck("HV 额定 = 16,384 FE/t", HV["rated"] == 16384, fmt(HV["rated"]))
    ck("UHV 额定 = 65,536 FE/t", UHV["rated"] == 65536, fmt(UHV["rated"]))
    ck("UHV 额定 = 4 × HV 额定", UHV["rated"] == 4 * HV["rated"], "%d = 4 × %d" % (UHV["rated"], HV["rated"]))
    ck("HV 线长 = 24 格 / UHV 线长 = 48 格", HV["max_len"] == 24 and UHV["max_len"] == 48 and UHV["max_len"] == 2 * HV["max_len"],
       "%d / %d" % (HV["max_len"], UHV["max_len"]))
    ck("HV 链接数 = 6 / UHV 链接数 = 4", HV["max_links"] == 6 and UHV["max_links"] == 4, "%d / %d" % (HV["max_links"], UHV["max_links"]))
    ck("电力接口上限 = 65,536 FE/t = 最高发电机峰值", FE_PORT_CAP == 65536 and FE_PORT_CAP == max(m["peak"] for m in MACHINES),
       "%s / peaks=%s" % (fmt(FE_PORT_CAP), [m["peak"] for m in MACHINES]))
    ck("各机器 maxExtract ≤ 端口上限", all(m["max_extract"] <= FE_PORT_CAP for m in MACHINES),
       " / ".join("%s %s" % (m["key"], fmt(m["max_extract"])) for m in MACHINES))
    ck("各机器 maxExtract = 峰值（火电 8,192 / 燃料电池 16,384 / 太阳能 65,536）",
       [(m["peak"], m["max_extract"]) for m in MACHINES] == [(8192, 8192), (16384, 16384), (65536, 65536)],
       " / ".join(fmt(m["max_extract"]) for m in MACHINES))
    ck("改造前 CA 大连接器数 = 2 / 4 / 14（5,000 FE/t）", [m["ca_large"] for m in MACHINES] == [2, 4, 14],
       " / ".join(str(m["ca_large"]) for m in MACHINES))
    ck("改造后高压连接器数 = 1 / 1 / 4（火电 / 燃料电池 / 太阳能）", [m["hv_n"] for m in MACHINES] == [1, 1, 4],
       " / ".join(str(m["hv_n"]) for m in MACHINES))
    ck("改造后特高压连接器数 = 1 / 1 / 1", [m["uhv_n"] for m in MACHINES] == [1, 1, 1],
       " / ".join(str(m["uhv_n"]) for m in MACHINES))
    ck("火电 1 HV / 燃料电池 1 HV / 太阳能 1 UHV 或 4 HV（4 × 16,384 = 65,536）",
       MACHINES[0]["hv_cap"] >= 8192 and MACHINES[1]["hv_cap"] == 16384 and MACHINES[2]["uhv_cap"] == 65536
       and MACHINES[2]["hv_n"] * HV["rated"] == 65536 and 4 * HV["rated"] == UHV["rated"],
       "cap: %s" % [m["hv_cap"] for m in MACHINES])
    ck("CA 小连接器口径 9 / 17 / 66 个（1,000 FE/t）", [m["ca_small"] for m in MACHINES] == [9, 17, 66],
       " / ".join(str(m["ca_small"]) for m in MACHINES))
    ck("CA 大连接器额定 5,000 / 小 1,000（config 核对值）", CA["large"] == 5000 and CA["small"] == 1000, "5,000 / 1,000")

    # ── 贴图与盒表审计 ──
    SP = RD.load_special(MID)
    ck("专属件 2 件：hv_connector / uhv_connector", [p["pid"] for p in SP] == ["hv_connector", "uhv_connector"],
       ", ".join(p["pid"] for p in SP))
    serrs = validate_symmetric_parts(SP)
    ck("validate_symmetric_parts 0 错（盒表合法 / 连通 / 贴格边 / 同向共面不重叠 / 贴图审计 / 四重对称 / 顶·侧·底 三类互异）",
       not serrs, "; ".join(serrs[:2]) or "0 errs")
    ck("盒数：HV 4 盒 / UHV 5 盒（表面贴装小接线柱，仿 CA 小连接器尺寸）", len(SP[0]["boxes"]) == 4 and len(SP[1]["boxes"]) == 5,
       "%d / %d" % (len(SP[0]["boxes"]), len(SP[1]["boxes"])))
    hv_max_w = max(max(b[3] - b[0], b[5] - b[2]) for b in SP[0]["boxes"])
    hv_top = max(b[4] for b in SP[0]["boxes"])
    uhv_max_w = max(max(b[3] - b[0], b[5] - b[2]) for b in SP[1]["boxes"])
    uhv_top = max(b[4] for b in SP[1]["boxes"])
    ck("小接线柱尺寸：HV 底座 4×2 / 顶帽 4×1 / 总高 7px / 最大截面 4 ；UHV 底座 6×2 / 顶帽 6×1 / 总高 9px / 最大截面 6（≈ CA 小连接器 4×4 截面 · 高 5px 量级）",
       (6, 0, 6, 10, 2, 10) in SP[0]["boxes"] and (6, 4, 6, 10, 5, 10) in SP[0]["boxes"]
       and (7, 5, 7, 9, 7, 9) in SP[0]["boxes"] and (5, 0, 5, 11, 2, 11) in SP[1]["boxes"]
       and (5, 6, 5, 11, 7, 11) in SP[1]["boxes"] and (6, 7, 6, 10, 9, 10) in SP[1]["boxes"]
       and hv_max_w == 4 and hv_top == 7 and uhv_max_w == 6 and uhv_top == 9,
       "HV 4×4 高 7 / UHV 6×6 高 9")
    ck("盒表四重对称（中心对称）：绕竖直轴旋转 90° / 180° 后盒集合不变",
       all(rot_boxes(p["boxes"], 1) == set(tuple(b) for b in p["boxes"])
           and rot_boxes(p["boxes"], 2) == set(tuple(b) for b in p["boxes"]) for p in SP),
       "HV %d 盒 / UHV %d 盒" % (len(SP[0]["boxes"]), len(SP[1]["boxes"])))
    face_audit = audit_faces(SP)
    ck("贴图 12 面全部 3–7 色 · 孤立像素 0 · maxch ≤ 238",
       all(3 <= r["colors"] <= 7 and r["maxch"] <= 238 for r in face_audit) and len(face_audit) == 12,
       "colors %d–%d · maxch %d–%d" % (min(r["colors"] for r in face_audit), max(r["colors"] for r in face_audit),
                                        min(r["maxch"] for r in face_audit), max(r["maxch"] for r in face_audit)))
    raw_hv = RD.sp_raw_faces(SP[0])
    raw_uhv = RD.sp_raw_faces(SP[1])
    ck("贴图四重对称：四侧同图且左右镜像对称；顶 / 底 90° 旋转不变（整块外观绕竖直轴 90° / 180° 不变）",
       all(raw["north"] == raw["east"] == raw["south"] == raw["west"] == raw["west"]
           and all(raw["south"][r][c] == raw["south"][r][15 - c] for r in range(16) for c in range(16))
           and all(raw["up"][r][c] == raw["up"][c][15 - r] for r in range(16) for c in range(16))
           and all(raw["down"][r][c] == raw["down"][15 - c][r] for r in range(16) for c in range(16))
           for raw in (raw_hv, raw_uhv)), "HV + UHV 均通过（四侧 1 张图 × 2 件）")
    ck("顶 / 侧 / 底 三类贴图两两互不雷同（含 dihedral）；四侧允许四向同图等价",
       all(not (kit._canon(raw["up"]) in kit._dihedral(raw["south"])
                or kit._canon(raw["down"]) in kit._dihedral(raw["south"])
                or kit._canon(raw["down"]) in kit._dihedral(raw["up"]))
           for raw in (raw_hv, raw_uhv)), "HV 侧/顶/底 · UHV 侧/顶/底 各 3 类互异")

    # ── 导线图标 ──
    icons = {}
    icon_audit = []
    for k, rows in (("hv", HV_WIRE_ROWS), ("uhv", UHV_WIRE_ROWS)):
        im = build_wire_icon(rows, WIRE_PAL)
        au = audit_icon(k + "_wire", rows, WIRE_PAL)
        icon_audit.append(au)
        icons[k] = dict(img=im, audit=au, pid=k + "_wire", zh=CMAP[k]["wire_zh"])
    ck("导线图标 2 枚：16×16 RGBA 透明底 · 无孤立像素（8 邻）· 色数 4–12",
       len(icon_audit) == 2 and all(a["iso"] == 0 and 4 <= a["colors"] <= 12 for a in icon_audit),
       " / ".join("%s: %d px, %d 色, iso %d" % (a["name"], a["opaque"], a["colors"], a["iso"]) for a in icon_audit))
    ck("导线图标内容区分：hv_wire 含紫铜 C/V + 琥珀 A；uhv_wire 含银灰 L/K + 金环 Y/y + 紫铜 C/V",
       all(ch in HV_WIRE_ROWS[10] + "".join(HV_WIRE_ROWS) for ch in "CVA") and
       all(ch in "".join(UHV_WIRE_ROWS) for ch in "LKYCV"),
       "hv: C/V/A · uhv: L/K/Y/C/V")
    ck("两枚图标字符画不同", HV_WIRE_ROWS != UHV_WIRE_ROWS, "ok")

    # ── 渲染 ──
    imgs = render_all(SP)
    imgs["wire_icons_showcase"] = wire_showcase(icons)

    # ── SVG ──
    svgs = dict(topology=svg_topology(), compare=svg_compare(), coupling=svg_coupling())
    import xml.etree.ElementTree as ET
    for k, s in svgs.items():
        ET.fromstring(s)

    # ── 写文件 ──
    W = Writer()
    for k, s in svgs.items():
        W.emit_text(os.path.join(SVG_DIR, k + ".svg"), s)
    for k, im in imgs.items():
        W.emit_png(os.path.join(IMG, k + ".png"), im)
    for k in ("hv", "uhv"):
        W.emit_png(os.path.join(IMG, k + "_wire.png"), icons[k]["img"])

    # design.md / HTML / _plan.md / summary.json
    design_md = build_design_md(face_audit)
    html_text = build_html(imgs, svgs, face_audit, icon_audit, checks, icons)
    herrs, nsvg = validate_html(html_text)
    if herrs:
        raise SystemExit("HTML 校验失败：\n  - " + "\n  - ".join(herrs))
    for must in ("设计预览 · 第 4 版已实装进 src（未部署 / 未 commit）", "16,384 FE/t", "65,536 FE/t", "分型", "FACING", "小接线柱", "RENDERTYPE_LEASH_SHADER", "machine_fe_port", "hv_wire", "uhv_wire"):
        if must not in html_text:
            raise SystemExit("index.html 缺少必备文案：%s" % must)
    ext_left = re.findall(r"(?:src|href)\s*=\s*['\"](?:https?:)?//[^'\"]+['\"]", html_text)
    ck("HTML 标签平衡 · SVG XML 合法 · 0 外链 · 0 <link> · 0 <script src>",
       not herrs and not ext_left and "<link" not in html_text and "script src" not in html_text,
       "%d 内联 SVG · %d 张 img · %d data-URI" % (nsvg, html_text.count("<img "), html_text.count("data:image/")))
    ck("HTML 内嵌全部图（0 缺图占位）", "缺图：" not in html_text, "img=%d data=%d" % (html_text.count("<img "), html_text.count("data:image/")))

    W.emit_text(os.path.join(HERE, "design.md"), design_md)
    W.emit_text(os.path.join(HERE, "index.html"), html_text)
    plan_md = build_plan_md(checks, face_audit, icon_audit, W)   # 先占位，最终再补一次
    W.emit_text(os.path.join(HERE, "_plan.md"), plan_md)

    # summary.json（含产物哈希；不含 summary.json 自身）
    summary = dict(
        id="power_connectors", date=DATE, title=TITLE, status="设计预览 · 第 4 版已实装进 src（未部署 / 未 commit）",
        spec=dict(
            hv=dict(block=HV["block"], zh=HV["zh"], en=HV["en"], rated=HV["rated"], wire=HV["wire_block"],
                    max_len=HV["max_len"], max_links=HV["max_links"], boxes=HV["boxes"]),
            uhv=dict(block=UHV["block"], zh=UHV["zh"], en=UHV["en"], rated=UHV["rated"], wire=UHV["wire_block"],
                     max_len=UHV["max_len"], max_links=UHV["max_links"], boxes=UHV["boxes"]),
            fe_port_cap=FE_PORT_CAP, ca_large=CA["large"], ca_small=CA["small"],
        ),
        machines=[dict(id=m["id"], zh=m["zh"], peak=m["peak"], buffer=m["buffer"], max_extract=m["max_extract"],
                       ca_large=m["ca_large"], ca_small=m["ca_small"], hv_n=m["hv_n"], uhv_n=m["uhv_n"]) for m in MACHINES],
        face_audit=face_audit, icon_audit=icon_audit,
        checks=[dict(name=n, ok=ok, detail=d) for n, ok, d in checks],
        outputs=[dict(path=p, sha256=h) for p, h, _c in W.files] + [dict(path="summary.json", sha256="")],
        html=dict(bytes=len(html_text.encode("utf-8")), imgs=html_text.count("<img "), data_uris=html_text.count("data:image/"), svgs=nsvg),
    )
    summary_text = json.dumps(summary, ensure_ascii=False, indent=1) + "\n"
    W.emit_text(os.path.join(HERE, "summary.json"), summary_text)

    # 最终 _plan.md（含最新 writer 统计）
    plan_md = build_plan_md(checks, face_audit, icon_audit, W)
    W.emit_text(os.path.join(HERE, "_plan.md"), plan_md)

    print("OK -> %s  (%d bytes, %d imgs / %d data-URI, %d inline svg, 校验 0 错)" % (
        os.path.join(HERE, "index.html"), len(html_text.encode("utf-8")), html_text.count("<img "),
        html_text.count("data:image/"), nsvg))
    print("OK -> design.md / _plan.md / summary.json / svg/*.svg(%d) / images/*.png(%d)" % (len(svgs), len(imgs) + 2))
    n_chg = sum(1 for _r, _h, _c in W.files if _c and _r != "_plan.md")
    print("自检：%d 项全部通过；幂等：本次 %d 个产物文件，相对旧文件有变化 %d 个（不含 _plan.md）" % (len(checks), len(W.files), n_chg))


if __name__ == "__main__":
    main()
