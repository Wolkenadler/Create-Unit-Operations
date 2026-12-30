#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 36 件通用形状（g01..g36）的 Java 数据表 + 方块资源。

数据源：预览/通用件总览/index.html 的 window.__GENERIC.generic.shapes
（每件含 role / 中文名 / rep.boxes 盒表 / rep.palette 材质色）。
本脚本只读数据源，不改预览页。

产出：
  src/main/java/com/rog/unit_operations/block/MachineShapeDefs.java
  src/main/resources/assets/unit_operations/blockstates/machine_gXX.json
  src/main/resources/assets/unit_operations/models/block/machine_gXX_<palette>.json
  src/main/resources/assets/unit_operations/models/item/machine_gXX.json
  src/main/resources/assets/unit_operations/textures/block/machine_gXX_<palette>_<key>.png
  src/main/resources/data/unit_operations/loot_table/blocks/machine_gXX.json

palette：clean = 预览页原色；neutral = 去饱和浅灰；steel = 冷灰钢色。
盒坐标：预览页 0..1 → 方块模型 0..16（clamp，零体积盒跳过）。
"""
import hashlib
import json
import math
import os
import re
import sys
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block", "MachineShapeDefs.java")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
PALETTES = ("neutral", "clean", "steel")


def load_generic():
    s = open(PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    d, _ = json.JSONDecoder().raw_decode(s[i:])
    return d["generic"]


def clamp(v, lo=0.0, hi=16.0):
    return max(lo, min(hi, v))


def rgb(hexs):
    hexs = hexs.lstrip("#")
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


# ═══════════════════════════════════════════════════════════════════════════
# 通用件材质贴图
# ---------------------------------------------------------------------------
# 🔴 2026-11-26 用户口径：「优化一下机器搭建的通用件」= 贴图 / 观感。
#    旧版是 2×2 棋盘 + 7 级噪点的纯色占位；本版按 **材质语义**（key 后缀）
#    生成 16×16 的连续色阶材质：金属拉丝 / 白漆 / 黄铜 / 玻璃 / 耐火砖 /
#    石墨 / 橡胶垫 / 屏幕 / 液面 / 格栅 / 表盘 / 端口 …
#
# 三条硬约束：
#   1. 生成器是唯一写口；不要手改 PNG。
#   2. 不画「莫名其妙的白线」：所有高光都叠加在基色上并夹到 ≤238，
#      不做 1px 纯白描边（继承芯片产业贴图清洗的判据）。
#   3. 同一 key 在不同形状上使用不同 seed ⇒ 颗粒/拉丝不逐像素复制；
#      同一形状的三个 palette 只做去饱和 / 冷灰重映射，保留材质细节。
# ═══════════════════════════════════════════════════════════════════════════

MAX_CHANNEL = 238
NEUTRAL_LUMA = 140.0
STEEL_LUMA = 138.0


def _c(v):
    return max(0, min(MAX_CHANNEL, int(round(v))))


def _mul(color, f):
    return (_c(color[0] * f), _c(color[1] * f), _c(color[2] * f))


def _mix(a, b, t):
    return (_c(a[0] * (1 - t) + b[0] * t),
            _c(a[1] * (1 - t) + b[1] * t),
            _c(a[2] * (1 - t) + b[2] * t))


def _h(*parts):
    """确定性哈希（跨进程一致，不用 random）。"""
    raw = "|".join(str(p) for p in parts).encode("utf-8")
    return int.from_bytes(hashlib.blake2b(raw, digest_size=4).digest(), "big")


def _blank(color):
    return [[color for _ in range(16)] for _ in range(16)]


def _bevel(px, top=1.055, left=1.035, bottom=0.90, right=0.945):
    """给 16×16 面加一圈很轻的倒角（上/左提亮，下/右压暗），不画纯白线。"""
    for x in range(16):
        px[0][x] = _mul(px[0][x], top)
        px[15][x] = _mul(px[15][x], bottom)
    for y in range(16):
        px[y][0] = _mul(px[y][0], left)
        px[y][15] = _mul(px[y][15], right)


def _rivet(px, x, y, base):
    px[y][x] = _mul(base, 1.22)
    if y + 1 < 16:
        px[y + 1][x] = _mul(base, 0.70)


# ── 各材质画法 ─────────────────────────────────────────────────────────────

def _stone(base, seed):
    """抛光石材（polished_blackstone）：深色、低反差、细抛光纹，无铆钉。"""
    base = _mix(base, (18, 18, 20), 0.28)
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 1.0 + ((_h(seed, "stone", x, y) % 7) - 3) * 0.006
            if y % 4 == 0:
                f += 0.02
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.04, left=1.025, bottom=0.92, right=0.96)
    return px


def _metal(base, seed, warm=False, plate=False):
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 1.0 + (7.5 - y) * 0.007
            # 横向拉丝：每 2 行一条，长度 4~6 px
            f += ((_h(seed, "brush", y // 2, x // 5) % 7) - 3) * 0.0035
            if warm:
                f += ((_h(seed, "warm", x // 4, y // 4) % 5) - 2) * 0.003
            px[y][x] = _mul(base, f)
    if plate:
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            _rivet(px, x, y, base)
    _bevel(px)
    return px


def _paint(base, seed, strong=False):
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 1.0 + ((_h(seed, "paint", x, y) % 5) - 2) * 0.004
            if strong:
                f += (7.5 - y) * 0.004
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.045, left=1.03, bottom=0.90, right=0.945)
    return px


def _glass(base, seed):
    # 玻璃/云母：更浅的底 + 对角高光带；不做成纯白。
    base = _mix(base, (198, 216, 226), 0.22)
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            band = (x + y * 2 + seed) % 13
            f = 1.0 + (0.09 if band < 2 else 0.0)
            f += ((_h(seed, "glass", x, y) % 5) - 2) * 0.003
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.06, left=1.03, bottom=0.90, right=0.95)
    return px


def _gasket(base, seed):
    base = _mix(base, (18, 22, 24), 0.30)
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 1.0 + ((_h(seed, "rub", x, y) % 9) - 4) * 0.006
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.03, left=1.02, bottom=0.90, right=0.95)
    return px


def _brick(base, seed):
    mortar = _mul(base, 0.52)
    px = _blank(base)
    for y in range(16):
        course = y // 4
        offset = 0 if course % 2 == 0 else 4
        for x in range(16):
            if y % 4 == 3 or (x + offset) % 8 == 0:
                px[y][x] = mortar
            else:
                f = 1.0 + ((_h(seed, "brick", x // 1, y // 4) % 7) - 3) * 0.008
                px[y][x] = _mul(base, f)
    _bevel(px, top=1.02, left=1.015, bottom=0.92, right=0.96)
    return px


def _ceramic(base, seed):
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            h = _h(seed, "cer", x, y) % 19
            f = 1.0 + ((h % 5) - 2) * 0.004
            if h == 0:
                f += 0.08
            elif h == 1:
                f -= 0.06
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.05, left=1.03, bottom=0.91, right=0.95)
    return px


def _graphite(base, seed):
    base = _mix(base, (16, 18, 20), 0.22)
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            h = _h(seed, "gra", x, y) % 23
            f = 1.0 + ((h % 7) - 3) * 0.005
            if h == 0:
                f += 0.10
            # 左上到右下的极弱光泽
            f += max(0.0, (10 - abs((x - y) - 3))) * 0.002
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.02, left=1.015, bottom=0.92, right=0.96)
    return px


def _screen(base, seed):
    base = _mix(base, (8, 12, 16), 0.72)
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 1.0 + ((_h(seed, "scr", x, y) % 3) - 1) * 0.003
            if y % 2 == 0:
                f += 0.035  # 扫描线
            if 4 <= x <= 11 and 5 <= y <= 10:
                f += 0.05   # 中央显示区
            px[y][x] = _mul(base, f)
    # 三颗指示灯（低饱和，避免纯白）
    for i, (x, y) in enumerate(((3, 3), (12, 3), (3, 12))):
        col = ((60, 190, 95), (210, 160, 55), (70, 140, 220))[i]
        px[y][x] = _mix(px[y][x], col, 0.75)
    _bevel(px, top=1.03, left=1.02, bottom=0.90, right=0.95)
    return px


def _liquid(base, seed):
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            wave = math.sin((x + seed * 0.7) * 0.9 + y * 0.35) * 0.025
            f = 1.0 + wave + (0.06 if y <= 1 else 0.0) - y * 0.003
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.04, left=1.02, bottom=0.90, right=0.95)
    return px


def _vent(base, seed):
    px = _metal(base, seed)
    slot = _mul(base, 0.42)
    for y in range(3, 14):
        for x in range(2, 14, 4):
            px[y][x] = slot
            px[y][x + 1] = _mul(slot, 0.82)
    _bevel(px, top=1.02, left=1.015, bottom=0.88, right=0.94)
    return px


def _gauge(base, seed):
    px = _blank(_mix(base, (10, 13, 16), 0.72))
    cx = cy = 8
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if 5.0 <= d <= 6.4:
                px[y][x] = _mix(px[y][x], base, 0.75)
            elif d <= 2.2:
                px[y][x] = _mix(px[y][x], base, 0.35)
    # 刻度
    for (dx, dy) in ((0, -5), (5, 0), (0, 5), (-5, 0)):
        px[cy + dy][cx + dx] = _mul(base, 1.15)
    # 指针
    for i in range(1, 5):
        px[cy - i][cx + i // 2] = _mul(base, 1.25)
    _bevel(px, top=1.02, left=1.015, bottom=0.90, right=0.95)
    return px


def _belt(base, seed):
    base = _mix(base, (20, 22, 24), 0.55)
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 0.94 if y % 3 == 0 else 1.0
            f += ((_h(seed, "belt", x, y) % 5) - 2) * 0.004
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.02, left=1.01, bottom=0.90, right=0.95)
    return px


def _blade(base, seed):
    px = _metal(base, seed)
    dark = _mul(base, 0.55)
    for x in range(16):
        if x % 4 < 2:
            px[14][x] = dark
            px[15][x] = _mul(dark, 0.8)
    _bevel(px, top=1.04, left=1.02, bottom=0.92, right=0.95)
    return px


def _stain(base, seed):
    px = _paint(base, seed)
    for x in range(16):
        start = 3 + (_h(seed, "stain", x) % 6)
        for y in range(start, 16):
            px[y][x] = _mul(px[y][x], 0.86)
    return px


def _port(base, seed):
    # 端口面：深色底板 + 基色环 + 中心孔 + 四颗螺栓。
    dark = _mix(base, (16, 19, 22), 0.68)
    px = _blank(dark)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.2 <= d <= 6.2:
                px[y][x] = _mix(px[y][x], base, 0.85)
            elif d <= 2.4:
                px[y][x] = _mix(px[y][x], (12, 14, 16), 0.65)
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        px[y][x] = _mul(base, 1.05)
    _bevel(px, top=1.02, left=1.015, bottom=0.88, right=0.94)
    return px


def _coil(base, seed):
    px = _metal(base, seed, warm=True)
    line = _mul(base, 0.72)
    for y in range(2, 15, 3):
        for x in range(2, 14):
            px[y][x] = _mix(px[y][x], line, 0.55)
    return px


def _concentric(base, seed):
    px = _metal(base, seed)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if int(d) % 3 == 0:
                px[y][x] = _mul(px[y][x], 0.93)
    return px


def _iridescent(base, seed):
    px = _metal(base, seed)
    comp = (base[2], base[0], base[1])  # 冷/暖互换的近似补色
    for y in range(16):
        for x in range(16):
            band = (x + y) % 9
            if band < 2:
                px[y][x] = _mix(px[y][x], comp, 0.16)
            elif band > 6:
                px[y][x] = _mix(px[y][x], (200, 210, 220), 0.06)
    return px


def _heat(base, seed):
    px = _blank(base)
    hot = _mix(base, (240, 150, 60), 0.55)
    for y in range(16):
        for x in range(16):
            t = (15 - y) / 15.0
            f = 1.0 + t * 0.35 + ((_h(seed, "heat", x, y) % 5) - 2) * 0.004
            px[y][x] = _mul(_mix(base, hot, t * 0.55), f)
    _bevel(px, top=1.03, left=1.02, bottom=0.90, right=0.95)
    return px


def _wood(base, seed):
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 1.0 + math.sin(y * 0.9 + (_h(seed, "wood", x // 3) % 5)) * 0.035
            f += ((_h(seed, "w", x, y) % 5) - 2) * 0.004
            px[y][x] = _mul(base, f)
    _bevel(px, top=1.03, left=1.02, bottom=0.90, right=0.95)
    return px


def _door(base, seed):
    px = _paint(base, seed)
    for y in range(3, 13):
        for x in range(3, 13):
            px[y][x] = _mul(px[y][x], 0.93)
    # 把手（暗槽里的浅色短条，不画纯白）
    for y in range(6, 9):
        px[y][11] = _mul(base, 1.20)
    _bevel(px, top=1.03, left=1.02, bottom=0.90, right=0.95)
    return px


def _fins(base, seed):
    px = _metal(base, seed)
    for x in range(2, 14, 3):
        for y in range(2, 14):
            px[y][x] = _mul(px[y][x], 0.82)
    return px


def _soot(base, seed):
    px = _metal(base, seed)
    for y in range(16):
        for x in range(16):
            h = _h(seed, "soot", x, y) % 13
            if h == 0:
                px[y][x] = _mul(px[y][x], 0.72)
    return px


def _slag(base, seed):
    base = _mix(base, (24, 20, 18), 0.45)
    px = _blank(base)
    for y in range(16):
        for x in range(16):
            f = 1.0 + ((_h(seed, "slag", x, y) % 9) - 4) * 0.008
            px[y][x] = _mul(base, f)
    # 橙色裂纹（低亮度，不刺眼）
    for i in range(3):
        x = (_h(seed, "crack", i) % 12) + 2
        y = (_h(seed, "crack2", i) % 12) + 2
        for j in range(3):
            if 0 <= y + j < 16:
                px[y + j][x] = _mix(px[y + j][x], (200, 95, 35), 0.5)
    return px


def _style_for(key):
    k = key.lower()
    if k.startswith("port_") or k in ("port_item", "port_fluid", "port_gas"):
        return "port"
    if "polished" in k and "stone" in k:
        return "stone"
    if "gauge" in k:
        return "gauge"
    if "screen" in k or k == "controller" or k == "pdark" or k == "dgy_bench":
        return "screen"
    if "glass" in k or "mica" in k or "window" in k or "acrylic" in k or k == "dgy_acr":
        return "glass"
    if "brick" in k:
        return "brick"
    if "gasket" in k:
        return "gasket"
    if "graphite" in k or "carbon" in k:
        return "graphite"
    if "soot" in k:
        return "soot"
    if any(s in k for s in ("grate", "vent", "grille", "drain", "exhaust", "hood")):
        return "vent"
    if "belt" in k or "cleat" in k:
        return "belt"
    if "blade" in k or ("saw" in k and "stain" not in k and "gauge" not in k):
        return "blade"
    if k.endswith("stain") or "grime" in k:
        return "stain"
    if "stainless" in k:
        return "metal"
    if "slag" in k or "pit" in k:
        return "slag"
    if any(s in k for s in ("electrolyte", "liquor", "molten",
                            "coolant", "mist", "naoh", "arc_glow", "heat")):
        return "heat" if "heat" in k or "arc" in k else "liquid"
    if "ceramic" in k or "calcite" in k or "quartz_solid" in k or "ivory" in k:
        return "ceramic"
    if "wafer" in k or "silicon" in k or "pscan" in k:
        return "iridescent"
    if "chuck" in k or "stage" in k or "optics" in k:
        return "concentric"
    if "coil" in k or k.startswith("m"):
        return "coil"
    if "brass" in k or "copper" in k:
        return "metal_warm"
    if "fins" in k or "rectifier" in k:
        return "fins"
    if "door" in k:
        return "door"
    if "wood" in k or "bench" in k:
        return "wood"
    if any(s in k for s in ("plate", "cast", "palu", "psteel", "hopper", "iron")):
        return "metal_plate"
    if any(s in k for s in ("alu", "stainless", "steel", "beam", "rail")):
        return "metal"
    if "enamel" in k:
        return "paint_strong"
    # 白 / 蓝 / 绿 / 红 / 琥珀等漆面
    if any(s in k for s in ("white", "blue", "green", "red", "amber", "paint",
                            "ivory", "pbelt")):
        return "paint"
    return "metal"


def _draw(style, base, seed):
    if style == "port":
        return _port(base, seed)
    if style == "stone":
        return _stone(base, seed)
    if style == "metal_plate":
        return _metal(base, seed, plate=True)
    if style == "gauge":
        return _gauge(base, seed)
    if style == "screen":
        return _screen(base, seed)
    if style == "glass":
        return _glass(base, seed)
    if style == "brick":
        return _brick(base, seed)
    if style == "gasket":
        return _gasket(base, seed)
    if style == "graphite":
        return _graphite(base, seed)
    if style == "vent":
        return _vent(base, seed)
    if style == "belt":
        return _belt(base, seed)
    if style == "blade":
        return _blade(base, seed)
    if style == "stain":
        return _stain(base, seed)
    if style == "liquid":
        return _liquid(base, seed)
    if style == "heat":
        return _heat(base, seed)
    if style == "ceramic":
        return _ceramic(base, seed)
    if style == "coil":
        return _coil(base, seed)
    if style == "metal_warm":
        return _metal(base, seed, warm=True, plate=True)
    if style == "iridescent":
        return _iridescent(base, seed)
    if style == "concentric":
        return _concentric(base, seed)
    if style == "door":
        return _door(base, seed)
    if style == "wood":
        return _wood(base, seed)
    if style == "fins":
        return _fins(base, seed)
    if style == "soot":
        return _soot(base, seed)
    if style == "slag":
        return _slag(base, seed)
    if style == "paint_strong":
        return _paint(base, seed, strong=True)
    if style == "paint":
        return _paint(base, seed)
    return _metal(base, seed, plate=False)


def _recolor(px, palette):
    """clean 保留原色；neutral 浅灰；steel 冷灰——都保留材质明暗。"""
    if palette == "clean":
        return px
    out = _blank((0, 0, 0))
    for y in range(16):
        for x in range(16):
            r, g, b = px[y][x]
            l = 0.299 * r + 0.587 * g + 0.114 * b
            if palette == "neutral":
                v = NEUTRAL_LUMA + (l - NEUTRAL_LUMA) * 0.46
                out[y][x] = (_c(v), _c(v), _c(v))
            else:
                v = STEEL_LUMA + (l - STEEL_LUMA) * 0.52
                out[y][x] = (_c(v * 0.93), _c(v * 0.99), _c(v * 1.04))
    return out


def make_texture(path, key, base_hex, palette, seed):
    """按材质语义生成一张 16×16 通用件贴图（生成器是唯一写口）。"""
    base = rgb(base_hex)
    style = _style_for(key)
    px = _draw(style, base, seed)
    px = _recolor(px, palette)
    im = Image.new("RGBA", (16, 16))
    p = im.load()
    for y in range(16):
        for x in range(16):
            r, g, b = px[y][x]
            p[x, y] = (r, g, b, 255)
    im.save(path)


def box_java(b):
    x0, y0, z0, x1, y1, z1 = b["b"]
    return "new Box(%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,\"%s\")" % (
        x0, y0, z0, x1, y1, z1, b["tex"])


def write_java(shapes):
    lines = []
    lines.append("/*")
    lines.append(" * Unit Operations -- 机械动力：工法")
    lines.append(" * Copyright (c) 2026 Wolkenadler. All Rights Reserved.")
    lines.append(" * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。")
    lines.append(" */")
    lines.append("")
    lines.append("package com.rog.unit_operations.block;")
    lines.append("")
    lines.append("import java.util.LinkedHashMap;")
    lines.append("import java.util.Map;")
    lines.append("")
    lines.append("import net.minecraft.world.level.block.Block;")
    lines.append("import net.minecraft.world.phys.shapes.Shapes;")
    lines.append("import net.minecraft.world.phys.shapes.VoxelShape;")
    lines.append("")
    lines.append("/**")
    lines.append(" * <b>36 件通用形状的盒表（g01..g36）</b> —— 由 {@code 工具/gen_machine_shapes.py} 从")
    lines.append(" * {@code 预览/通用件总览} 的 {@code window.__GENERIC.generic.shapes} 生成，<b>不要手改</b>。")
    lines.append(" *")
    lines.append(" * <p>坐标是 authored 0..16 方块像素（预览页 0..1 × 16）；每盒一个材质 key。")
    lines.append(" * 盒组与现有 {@link StructureShapes} 无关 —— 36 件是新通用件，现有 30 件结构件不动。")
    lines.append(" * 朝向旋转复用 {@link StructureShapes#rotateXZ(double, double, int)}。")
    lines.append(" */")
    lines.append("public final class MachineShapeDefs {")
    lines.append("")
    lines.append("    /** 一个 authored 盒 + 材质 key。 */")
    lines.append("    public record Box(double x0, double y0, double z0,")
    lines.append("                      double x1, double y1, double z1, String tex) {")
    lines.append("    }")
    lines.append("")
    lines.append("    /** 一件通用形状。 */")
    lines.append("    public record Def(String id, String name, String role, Box[] boxes) {")
    lines.append("        public Def {")
    lines.append("            if (id == null || id.isEmpty()) {")
    lines.append("                throw new IllegalArgumentException(\"MachineShapeDefs.Def.id 不能为空\");")
    lines.append("            }")
    lines.append("            if (boxes == null || boxes.length == 0) {")
    lines.append("                throw new IllegalArgumentException(\"MachineShapeDefs.Def.boxes 不能为空: \" + id);")
    lines.append("            }")
    lines.append("            boxes = boxes.clone();")
    lines.append("        }")
    lines.append("    }")
    lines.append("")
    lines.append("    /** 形状总数。 */")
    lines.append("    public static final int COUNT = %d;" % len(shapes))
    lines.append("")
    lines.append("    /** 最大盒数。 */")
    lines.append("    public static final int MAX_BOXES = %d;" % max(len(x["rep"]["boxes"]) for x in shapes))
    lines.append("")
    lines.append("    /** 全部形状（顺序 = 预览页 g01..g36）。 */")
    lines.append("    public static final Def[] ALL = {")
    for x in shapes:
        boxes = ", ".join(box_java(b) for b in x["rep"]["boxes"])
        lines.append('        new Def("%s", "%s", "%s", new Box[]{%s}),' % (
            x["id"], x["name"].replace('"', '\\"'), x["role"], boxes))
    lines.append("    };")
    lines.append("")
    lines.append("    private static final Map<String, Integer> INDEX = new LinkedHashMap<>();")
    lines.append("    private static final VoxelShape[][] CACHE = new VoxelShape[COUNT][4];")
    lines.append("")
    lines.append("    static {")
    lines.append("        for (int i = 0; i < ALL.length; i++) {")
    lines.append("            INDEX.put(ALL[i].id(), i);")
    lines.append("        }")
    lines.append("    }")
    lines.append("")
    lines.append("    private MachineShapeDefs() {")
    lines.append("    }")
    lines.append("")
    lines.append("    /** @return 形状数 */")
    lines.append("    public static int size() {")
    lines.append("        return ALL.length;")
    lines.append("    }")
    lines.append("")
    lines.append("    /** @return id（g01..g36）→ 下标；不认识抛 */")
    lines.append("    public static int indexOf(String id) {")
    lines.append("        Integer i = id == null ? null : INDEX.get(id);")
    lines.append("        if (i == null) {")
    lines.append("            throw new IllegalArgumentException(\"未知的通用形状 id: \" + id);")
    lines.append("        }")
    lines.append("        return i;")
    lines.append("    }")
    lines.append("")
    lines.append("    /** @return 某形状的 authored 盒数 */")
    lines.append("    public static int boxCount(int index) {")
    lines.append("        return ALL[index].boxes().length;")
    lines.append("    }")
    lines.append("")
    lines.append("    /**")
    lines.append("     * 该形状在某一朝向下的盒组（方块像素 0..16）。")
    lines.append("     * <p>旋转算法逐字复用 {@link StructureShapes#rotateXZ(double, double, int)}。")
    lines.append("     */")
    lines.append("    public static double[][] boxesPx(int index, int facing) {")
    lines.append("        if (index < 0 || index >= ALL.length) {")
    lines.append("            throw new IllegalArgumentException(\"通用形状下标越界: \" + index);")
    lines.append("        }")
    lines.append("        if (facing < 0 || facing >= 4) {")
    lines.append("            throw new IllegalArgumentException(\"未知水平朝向: \" + facing);")
    lines.append("        }")
    lines.append("        Box[] src = ALL[index].boxes();")
    lines.append("        double[][] out = new double[src.length][];")
    lines.append("        for (int i = 0; i < src.length; i++) {")
    lines.append("            Box b = src[i];")
    lines.append("            double loX = Double.POSITIVE_INFINITY;")
    lines.append("            double hiX = Double.NEGATIVE_INFINITY;")
    lines.append("            double loZ = Double.POSITIVE_INFINITY;")
    lines.append("            double hiZ = Double.NEGATIVE_INFINITY;")
    lines.append("            for (double x : new double[]{b.x0() * 16, b.x1() * 16}) {")
    lines.append("                for (double z : new double[]{b.z0() * 16, b.z1() * 16}) {")
    lines.append("                    double[] r = StructureShapes.rotateXZ(x, z, facing);")
    lines.append("                    loX = Math.min(loX, r[0]);")
    lines.append("                    hiX = Math.max(hiX, r[0]);")
    lines.append("                    loZ = Math.min(loZ, r[1]);")
    lines.append("                    hiZ = Math.max(hiZ, r[1]);")
    lines.append("                }")
    lines.append("            }")
    lines.append("            out[i] = new double[]{loX, b.y0() * 16, loZ, hiX, b.y1() * 16, hiZ};")
    lines.append("        }")
    lines.append("        return out;")
    lines.append("    }")
    lines.append("")
    lines.append("    /** 该形状在某一朝向下的 {@link VoxelShape}（懒加载缓存）。 */")
    lines.append("    public static VoxelShape shape(int index, int facing) {")
    lines.append("        VoxelShape cached = CACHE[index][facing];")
    lines.append("        if (cached != null) {")
    lines.append("            return cached;")
    lines.append("        }")
    lines.append("        VoxelShape shape = Shapes.empty();")
    lines.append("        for (double[] b : boxesPx(index, facing)) {")
    lines.append("            shape = Shapes.or(shape, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));")
    lines.append("        }")
    lines.append("        CACHE[index][facing] = shape;")
    lines.append("        return shape;")
    lines.append("    }")
    lines.append("}")
    os.makedirs(os.path.dirname(JAVA), exist_ok=True)
    open(JAVA, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


def write_assets(shapes):
    for d in (os.path.join(ASSETS, "blockstates"),
              os.path.join(ASSETS, "models", "block"),
              os.path.join(ASSETS, "models", "item"),
              os.path.join(ASSETS, "textures", "block"),
              os.path.join(DATA, "loot_table", "blocks")):
        os.makedirs(d, exist_ok=True)
    total_tex = 0
    for x in shapes:
        sid = x["id"]
        boxes = x["rep"]["boxes"]
        palette = x["rep"]["palette"]
        keys = sorted({b["tex"] for b in boxes})
        # 方块状态：4 facing × 3 palette
        variants = {}
        for p in PALETTES:
            for f, deg in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
                variants["facing=%s,palette=%s" % (f, p)] = {
                    "model": "unit_operations:block/machine_%s_%s" % (sid, p),
                    "y": deg,
                }
        json.dump({"variants": variants}, open(os.path.join(ASSETS, "blockstates", "machine_%s.json" % sid), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        # 模型：每 palette 一份
        for p in PALETTES:
            texmap = {"particle": "unit_operations:block/machine_%s_%s_%s" % (sid, p, keys[0])}
            for k in keys:
                texmap[k] = "unit_operations:block/machine_%s_%s_%s" % (sid, p, k)
            elements = []
            for b in boxes:
                x0, y0, z0, x1, y1, z1 = [clamp(round(v * 16.0, 2)) for v in b["b"]]
                if abs(x0 - x1) < 0.01 or abs(y0 - y1) < 0.01 or abs(z0 - z1) < 0.01:
                    continue
                faces = {face: {"texture": "#" + b["tex"]} for face in
                         ("down", "up", "north", "south", "west", "east")}
                elements.append({"from": [x0, y0, z0], "to": [x1, y1, z1], "faces": faces})
            model = {"parent": "block/block", "textures": texmap, "elements": elements}
            json.dump(model, open(os.path.join(ASSETS, "models", "block", "machine_%s_%s.json" % (sid, p)), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            # 贴图
            for k in keys:
                # 🔴 seed 含 shape id + key ⇒ 同一材质在不同形状上的颗粒/拉丝不逐像素复制；
                #    同一形状三个 palette 共用同一 seed（只做去饱和 / 冷灰重映射）。
                seed = _h(sid, k) & 0xFFFF
                make_texture(os.path.join(ASSETS, "textures", "block", "machine_%s_%s_%s.png" % (sid, p, k)),
                             k, palette.get(k, "#888888"), p, seed)
                total_tex += 1
        # 物品模型
        json.dump({"parent": "unit_operations:block/machine_%s_neutral" % sid},
                  open(os.path.join(ASSETS, "models", "item", "machine_%s.json" % sid), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        # 掉落
        loot = {
            "type": "minecraft:block",
            "pools": [{
                "rolls": 1, "bonus_rolls": 0,
                "entries": [{"type": "minecraft:item", "name": "unit_operations:machine_%s" % sid}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }],
        }
        json.dump(loot, open(os.path.join(DATA, "loot_table", "blocks", "machine_%s.json" % sid), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return total_tex


def patch_lang(shapes):
    zh = os.path.join(ASSETS, "lang", "zh_cn.json")
    en = os.path.join(ASSETS, "lang", "en_us.json")
    for path, is_zh in ((zh, True), (en, False)):
        s = open(path, encoding="utf-8").read()
        add = []
        for x in shapes:
            sid = x["id"]
            name = x["name"] if is_zh else ("Machine Shape %s" % sid.upper())
            for pref in ("block", "item"):
                key = '%s.unit_operations.machine_%s' % (pref, sid)
                # 幂等：已存在就不重复追加（旧版重跑会翻倍出重复键）。
                if '"%s"' % key in s:
                    continue
                add.append('  "%s": "%s",' % (key, name))
        if not add:
            continue
        # 插到最后一个 } 前，去掉末尾逗号问题
        idx = s.rstrip().rfind("}")
        prefix = s[:idx].rstrip()
        if not prefix.endswith(","):
            prefix += ","
        s = prefix + "\n" + "\n".join(add).rstrip(",") + "\n" + s[idx:]
        open(path, "w", encoding="utf-8", newline="\n").write(s)


def write_textures(shapes):
    """只重写 561 张 16×16 通用件材质（不动 Java / 模型 / blockstate / lang）。"""
    os.makedirs(os.path.join(ASSETS, "textures", "block"), exist_ok=True)
    total = 0
    for x in shapes:
        sid = x["id"]
        palette = x["rep"]["palette"]
        keys = sorted({b["tex"] for b in x["rep"]["boxes"]})
        for p in PALETTES:
            for k in keys:
                seed = _h(sid, k) & 0xFFFF
                make_texture(os.path.join(ASSETS, "textures", "block",
                                          "machine_%s_%s_%s.png" % (sid, p, k)),
                             k, palette.get(k, "#888888"), p, seed)
                total += 1
    return total


def check_textures(shapes):
    """校验：逐件逐 palette 逐 key 都存在、16×16、无近白像素（≥245）。"""
    bad = []
    near_white = []
    for x in shapes:
        sid = x["id"]
        palette = x["rep"]["palette"]
        keys = sorted({b["tex"] for b in x["rep"]["boxes"]})
        for p in PALETTES:
            for k in keys:
                path = os.path.join(ASSETS, "textures", "block",
                                    "machine_%s_%s_%s.png" % (sid, p, k))
                if not os.path.exists(path):
                    bad.append(("missing", sid, p, k))
                    continue
                im = Image.open(path).convert("RGBA")
                if im.size != (16, 16):
                    bad.append(("size", sid, p, k, im.size))
                    continue
                nw = sum(1 for (r, g, b, a) in im.getdata()
                         if min(r, g, b) >= 245)
                if nw:
                    near_white.append((sid, p, k, nw))
    for item in bad[:20]:
        print("🔴", item)
    for item in near_white[:20]:
        print("🔴 近白像素", item)
    print("check: %d 张缺失/尺寸错，%d 张含近白像素" % (len(bad), len(near_white)))
    return not bad and not near_white


def main():
    tex_only = "--tex-only" in sys.argv[1:]
    check = "--check" in sys.argv[1:]
    g = load_generic()
    shapes = g["shapes"]
    if check:
        ok = check_textures(shapes)
        sys.exit(0 if ok else 1)
    if tex_only:
        n = write_textures(shapes)
        print("tex-only: %d 张材质" % n)
        return
    write_java(shapes)
    n = write_assets(shapes)
    patch_lang(shapes)
    print("shapes=%d textures=%d" % (len(shapes), n))
    check_textures(shapes)


if __name__ == "__main__":
    main()
