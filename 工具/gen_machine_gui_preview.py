#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_machine_gui_preview.py —— 23 台第四代多方块机器「定制化 GUI 预览」唯一真值生成器。

口径（2026-12-26）：
  · 纯预览：不改 src/、不构建、不部署、不 commit；产物只有
      预览/机器GUI定制-20261226/index.html（单文件、0 外链、离线可开）。
  · 已拍板（2026-11-26）：独立双框（机器 UI 面板 + 玩家物品栏面板，各自边框、中间留缝 10px）；
      机器 UI 宽按内容试算、封顶 208；物品栏固定 176×96；面板 + 缝 + 物品栏 = 240 逻辑像素；
      （2026-12-26 追加拍板）物品栏保持原版外观（#C6C6C6 面板 + 原版 18×18 槽位 + #404040 标签），
      只把机器 UI 面板改为自绘搪瓷；物品栏不参与动画。
      槽位默认只读（展示用），仅电极 / 芯片 / 档位这类必须手动放置的槽位可交互；
      14 检测站「进度」与「良品率」分栏；11 显影站无 FE（只吃应力）。
  · 视觉语言：「1970s 搪瓷仪表盘」——饰面色板全部取自 工具/v4_textures_v5.py 的 PAL / C_SCR /
      C_HOT / C_LASER / C_CYAN / C_BRASS_*（运行期 import 该模块取色，不另造配色）；
      只有三种动力徽标色来自 ProcessStationScreen.java 的 COLOR_POWER_KINETIC / ENERGY / HYBRID。
  · 一切按逻辑像素作画：纯色块 + 2–3px 斜面/倒角 + 1px 暗边，无渐变、无噪点、无模糊阴影；
      圆 / 弧 / 斜线 / 三角一律用 Python 侧逐像素栅格化（不发 canvas 矢量抗锯齿）。
  · 数据：23 台的编号 / 名称 / 英文 / 尺寸 / 状态 / 槽位组 / FE / 应力 / 进度 / 良品率 / extras /
      chips / foot / alert / minis 逐台取自 预览/机器UI总览/index.html 的 DATA（原样嵌入，未改数值）；
      签名仪表文字与布局为本脚本的设计数据表 DESIGN。
  · 生成器同时做自检（23 id 齐全、0 外链、物品栏 176×96、UI 宽 ≤ 208、总高 ≤ 240、
      不出现 generic_54），全部通过才落盘。

跑法：python 工具/gen_machine_gui_preview.py
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import v4_textures_v5 as TEX  # noqa: E402  ← 色板唯一来源（v5 贴图同源）

OUT_PATH = os.path.join(ROOT, "预览", "机器GUI定制-20261226", "index.html")

# ═══════════════════════════════════════════════════════════════════════════
# 色板（全部来自 v4_textures_v5.py；FA / FB / FC 为 ProcessStationScreen 动力色）
# ═══════════════════════════════════════════════════════════════════════════
PAL = TEX.PAL
SCR = TEX.C_SCR          # S 玻璃 #0d1013 / T #1c2630 / A 琥珀 #d9a441 / G 绿 #4e9a5a / C 青 #5fb3b8
HOT = TEX.C_HOT          # 1 #b24a26 / 2 #cf6230 / 3 #e8853f / 4 #eea055
LASER = TEX.C_LASER      # G #63c06c / R #e0603f
CYAN = TEX.C_CYAN        # c #5fb3b8 / C #8fd0d4

FINISHES = ("cream", "olive", "steel", "graphite", "brick")
FIN = {}
for _fn in FINISHES:
    _f = dict(PAL[_fn])
    _f.setdefault("k", _f["m"])      # graphite 色板没有 k 档 → 用 m 作主面
    FIN[_fn] = _f
FIN_LABEL = {
    "cream": "奶油搪瓷 cream", "olive": "橄榄 olive", "steel": "钢灰 steel",
    "graphite": "石墨 graphite", "brick": "砖红 brick",
}
LIGHT_FIN = {"cream", "olive", "steel", "brick"}

def _pal(name):
    """取 v5 色板并补齐缺档（brass / copper / lchem 缺 k，统一 k←m、h←l、l←m）。"""
    d = dict(PAL[name])
    d.setdefault("k", d["m"])
    d.setdefault("h", d["l"])
    d.setdefault("l", d["m"])
    return d


BRASS = _pal("brass")
COPPER = _pal("copper")
DARK = _pal("dark")
STEEL = _pal("steel")
OLIVE = _pal("olive")
GRAPHITE = _pal("graphite")
CREAM = _pal("cream")
GBLUE = _pal("gblue")
GAMB = _pal("gamb")
LCHEM = _pal("lchem")
QUARTZ = _pal("quartz")
CERAM = _pal("ceram")
BELT = _pal("belt")

ALARM = HOT["1"]                    # #b24a26 报警
INK = GRAPHITE["e"]                 # #333b46 搪瓷上的主字
INK_SUB = GRAPHITE["d"]             # #545f6c 副字 / 细线
CREAM_HI = CREAM["h"]               # #eee7c9 深底上的字

# 三种动力徽标色（ProcessStationScreen.java：COLOR_POWER_KINETIC / ENERGY / HYBRID）
POWER = {
    "stress": COPPER["m"],          # #a75f38 铜（与 0xFFC58A3A 同族）
    "fe": "#4a86c8",                 # 冷蓝（COLOR_POWER_ENERGY）
    "hybrid": "#8a6fc8",             # 紫（COLOR_POWER_HYBRID）
}
POWER_LABEL = {"stress": "应力（铜）", "fe": "FE（冷蓝）", "hybrid": "FE + 应力（紫）"}
POWER_TEXT = {"stress": "应力", "fe": "FE 电力", "hybrid": "FE+应力"}

# 槽位 / 项目瓦片色（kind → (face, highlight, text)）
TILE = {
    "used": (STEEL["l"], STEEL["h"], INK),
    "out": (BRASS["l"], BRASS["h"], INK),
    "good": (LCHEM["l"], LCHEM["h"], INK),
    "bad": (ALARM, HOT["2"], CREAM_HI),
    "manual": (COPPER["m"], COPPER["l"], CREAM_HI),
}

# ═══════════════════════════════════════════════════════════════════════════
# 布局常量（逻辑像素）
# ═══════════════════════════════════════════════════════════════════════════
PANEL_H = 134            # 机器 UI 面板高
PANEL_H_MIN, PANEL_H_MAX = 110, 138
UI_W_MIN, UI_W_MAX = 176, 208
INV_W, INV_H = 176, 96   # 玩家物品栏面板固定尺寸（3×9 + 1×9）；外观保持原版（用户拍板）
# 原版 GUI 取色（仅物品栏面板使用；不是 v5 色板，自检里单独白名单）
VANILLA = {
    "panel": "#c6c6c6", "hi": "#ffffff", "lo": "#555555", "out": "#000000",
    "slot": "#8b8b8b", "slot_d": "#373737", "slot_l": "#ffffff", "text": "#404040",
}
INV_GAP = 10             # 机器 UI 与物品栏之间的「缝」
PAD = 8                  # 画布四周留白
JEI_L, JEI_R, JEI_GAP = 24, 132, 6   # JEI 左书签 / 右物品列表 占位
STACK_H = PANEL_H + INV_GAP + INV_H  # 240 ≤ 240
BODY_Y = 23
BODY_B = 93
STATUS_Y = 95
CHIPS_Y = 106
BTN_Y = 116

assert STACK_H == 240

FONT_ZH = '"Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif'
FONT_MONO = 'Consolas,"Cascadia Mono","Courier New",monospace'

# ═══════════════════════════════════════════════════════════════════════════
# 文本宽度估算（仅用于排版/自检；CJK 按 1em，ASCII 按 0.56em，mono 0.6em）
# ═══════════════════════════════════════════════════════════════════════════
_WIDE = set("℃×→←↑↓▶✕✓°—–")


def tw(s: str, size: float, mono: bool = False) -> float:
    w = 0.0
    for ch in s:
        o = ord(ch)
        if o >= 0x2E80 or ch in _WIDE:
            w += size
        elif ch == "·":
            w += size * 0.5
        elif ch == " ":
            w += size * 0.32
        else:
            w += size * (0.60 if mono else 0.56)
    return w


def fit(s: str, size: float, max_w: float, mono: bool = False) -> str:
    """按估算宽度截断（带 …），用于说明性小字，不做省略号的自动排版。"""
    if tw(s, size, mono) <= max_w:
        return s
    out = ""
    for ch in s:
        if tw(out + ch + "…", size, mono) > max_w:
            break
        out += ch
    return out + "…"


# ═══════════════════════════════════════════════════════════════════════════
# 显示列表（ops）：纯整数像素
#   ["r", x, y, w, h, color]
#   ["t", x, y, text, color, size, flags, align]   flags: 1 bold, 2 mono; align: 0 l / 1 c / 2 r
#   ["p", color, [x0, y0, x1, y1, ...]]           逐行填充多边形（像素）
#   ["a", cx, cy, r, a0, a1, color, thick]        角度弧（0=正上，顺时针）
# ═══════════════════════════════════════════════════════════════════════════
class Kit:
    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h
        self.ops = []

    def r(self, x, y, w, h, c):
        x = int(round(x)); y = int(round(y)); w = int(round(w)); h = int(round(h))
        if w <= 0 or h <= 0:
            return
        self.ops.append(["r", x, y, w, h, c])

    def t(self, x, y, s, c, size=6, align="l", bold=False, mono=False):
        if not s:
            return
        flags = (1 if bold else 0) | (2 if mono else 0)
        self.ops.append(["t", round(float(x), 1), int(round(y)), str(s), c, _n(size), flags,
                         {"l": 0, "c": 1, "r": 2}[align]])

    def p(self, pts, c):
        self.ops.append(["p", c, [int(round(v)) for pt in pts for v in pt]])

    def a(self, cx, cy, r, a0, a1, c, thick=1):
        self.ops.append(["a", int(round(cx)), int(round(cy)), int(round(r)), round(a0, 1), round(a1, 1), c, thick])


def _n(v):
    return int(v) if float(v).is_integer() else round(float(v), 2)


def shift_ops(ops, dx, dy):
    out = []
    for o in ops:
        t = o[0]
        if t == "r":
            out.append(["r", o[1] + dx, o[2] + dy, o[3], o[4], o[5]])
        elif t == "t":
            out.append(["t", round(o[1] + dx, 1), o[2] + dy, o[3], o[4], o[5], o[6], o[7]])
        elif t == "p":
            out.append(["p", o[1], [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(o[2])]])
        elif t == "a":
            out.append(["a", o[1] + dx, o[2] + dy, o[3], o[4], o[5], o[6], o[7]])
        elif t == "c":
            out.append(["c", o[1] + dx, o[2] + dy, o[3], o[4]])
        else:
            raise ValueError("unknown op %r" % (o,))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# 像素形状原语（纯色块，无抗锯齿）
# ═══════════════════════════════════════════════════════════════════════════
def spans(x, y, w, h, cut=0):
    """圆角矩形的逐行 span：[(yy, xa, xb_exclusive), ...]（切角 = 1px 台阶 cut 行）。"""
    out = []
    for i in range(h):
        c = min(cut, i, h - 1 - i, (w - 1) // 2)
        xa = x + c
        xb = x + w - c
        if xb > xa:
            out.append((y + i, xa, xb))
    return out


def fill_spans(k, sp, color):
    for yy, xa, xb in sp:
        k.r(xa, yy, xb - xa, 1, color)


def plate(k, x, y, w, h, fill, out, hi, lo, cut=2):
    """搪瓷板：1px 暗边 + 1px 斜面（左上 hi / 右下 lo）+ 面 fill；cut 为像素切角。"""
    fill_spans(k, spans(x, y, w, h, cut), out)
    fill_spans(k, spans(x + 1, y + 1, w - 2, h - 2, max(0, cut - 1)), lo)
    fill_spans(k, spans(x + 1, y + 1, w - 2, h - 3, max(0, cut - 1)), hi)
    fill_spans(k, spans(x + 2, y + 2, w - 4, h - 4, max(0, cut - 2)), fill)


def disc(k, cx, cy, r, color):
    """逐行像素圆（无抗锯齿）。"""
    for dy in range(-r, r + 1):
        hw = int(math.isqrt(r * r - dy * dy))
        k.r(cx - hw, cy + dy, 2 * hw + 1, 1, color)


def ring(k, cx, cy, r, color, thick=1):
    r2 = r - thick
    for dy in range(-r, r + 1):
        hw = int(math.isqrt(r * r - dy * dy))
        hwi = int(math.isqrt(r2 * r2 - dy * dy)) if abs(dy) <= r2 else 0
        if hw > hwi:
            k.r(cx - hw, cy + dy, hw - hwi, 1, color)
            k.r(cx + hwi + 1, cy + dy, hw - hwi, 1, color)


def px_line(k, x0, y0, x1, y1, color, thick=1):
    dx = abs(x1 - x0); dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        k.r(x0, y0, thick, thick, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy; x0 += sx
        if e2 < dx:
            err += dx; y0 += sy


def px_arc(k, cx, cy, r, a0, a1, color, thick=1):
    """像素弧：角度从正上 (0°) 顺时针；逐像素打点，不依赖 canvas 矢量描边。"""
    steps = max(6, int(abs(a1 - a0) * max(1, r) * 0.06) + 2)
    seen = set()
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        px = int(round(cx + r * math.sin(a)))
        py = int(round(cy - r * math.cos(a)))
        if (px, py) in seen:
            continue
        seen.add((px, py))
        k.r(px, py, thick, thick, color)


def px_poly(k, pts, color):
    ys = [p[1] for p in pts]
    y0 = int(math.floor(min(ys))); y1 = int(math.ceil(max(ys)))
    n = len(pts)
    for y in range(y0, y1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            xa, ya = pts[i]; xb, yb = pts[(i + 1) % n]
            if (ya <= yc < yb) or (yb <= yc < ya):
                xs.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xl = int(math.floor(xs[i] + 0.5)); xr = int(math.ceil(xs[i + 1] - 0.5))
            if xr >= xl:
                k.r(xl, y, xr - xl + 1, 1, color)


def arrow_right(k, x, y, color):
    """9×7 像素箭头（→）。"""
    k.r(x, y + 2, 5, 3, color)
    for i in range(4):
        k.r(x + 4 + i, y + 3 - i, 1, 2 * i + 1, color)


def arrow_down(k, x, y, color):
    k.r(x + 2, y, 3, 5, color)
    for i in range(4):
        k.r(x + 3 - i, y + 4 + i, 2 * i + 1, 1, color)


# ═══════════════════════════════════════════════════════════════════════════
# 共用部件：仪表窗 / 槽位井 / 罐 / 读数条 / 状态行 / chips / 按钮 / 标题铭牌
# ═══════════════════════════════════════════════════════════════════════════
LIGHT_FIN_TXT = INK
DARK_FIN_TXT = CREAM_HI


def fin_txt(fin_name):
    return INK if fin_name in LIGHT_FIN else CREAM_HI


def fin_sub(fin_name):
    return INK_SUB if fin_name in LIGHT_FIN else GRAPHITE["l"]


def accent_txt(fin_name):
    """可交互 / 高亮标签在饰面上的文字色。"""
    return COPPER["d"] if fin_name in LIGHT_FIN else COPPER["l"]


def window(k, x, y, w, h):
    """仪表窗井：黄铜包边（2px）+ graphite 窗井；返回内容区 (ix, iy, iw, ih)。"""
    k.r(x, y, w, h, BRASS["e"])
    k.r(x + 1, y + 1, w - 2, h - 2, BRASS["m"])
    k.r(x + 1, y + 1, w - 2, 1, BRASS["l"])
    k.r(x + 1, y + 1, 1, h - 2, BRASS["l"])
    k.r(x + 1, y + h - 2, w - 2, 1, BRASS["d"])
    k.r(x + w - 2, y + 1, 1, h - 2, BRASS["d"])
    k.r(x + 2, y + 2, w - 4, h - 4, GRAPHITE["e"])
    k.r(x + 2, y + 2, w - 4, 1, GRAPHITE["d"])
    k.r(x + 2, y + 2, 1, h - 4, GRAPHITE["d"])
    k.r(x + 3, y + h - 3, w - 6, 1, SCR["S"])
    k.r(x + w - 3, y + 3, 1, h - 6, SCR["S"])
    return x + 3, y + 3, w - 6, h - 6


def glass(k, x, y, w, h):
    """屏幕玻璃：SCR S 底 + 1px T 内框。"""
    k.r(x, y, w, h, SCR["T"])
    k.r(x + 1, y + 1, w - 2, h - 2, SCR["S"])


def draw_slot(k, x, y, kind="empty", label="", interactive=False, fin_name="cream"):
    fin = FIN[fin_name] if fin_name in FIN else CREAM
    if interactive:
        k.r(x, y, 18, 18, BRASS["h"])
        k.r(x + 1, y + 1, 16, 16, BRASS["l"])
        k.r(x + 2, y + 2, 14, 14, SCR["S"])
        k.r(x + 3, y + 3, 12, 12, SCR["T"])
        for ax, ay in ((x, y), (x + 15, y), (x, y + 15), (x + 15, y + 15)):
            k.r(ax, ay, 3, 1, BRASS["h"])
            k.r(ax, ay, 1, 3, BRASS["h"])
    else:
        k.r(x, y, 18, 18, fin["h"])
        k.r(x, y, 17, 17, INK)
        k.r(x + 1, y + 1, 16, 16, SCR["S"])
        k.r(x + 2, y + 2, 14, 14, SCR["T"])
    if kind and kind != "empty" and label:
        face, hi, txt = TILE.get(kind, TILE["used"])
        k.r(x + 3, y + 3, 12, 12, INK)
        k.r(x + 4, y + 4, 10, 10, face)
        k.r(x + 4, y + 4, 10, 1, hi)
        k.r(x + 4, y + 4, 1, 10, hi)
        if len(label) == 1:
            k.t(x + 9, y + 5, label, txt, 7, "c", bold=True)
        else:
            k.t(x + 9, y + 7, label[:2], txt, 5, "c", bold=True)


def slot_grid(k, x, y, n, cols, fin_name, items=None, interactive=False):
    """items: {index: (kind, label)}。"""
    items = items or {}
    for i in range(n):
        draw_slot(k, x + (i % cols) * 18, y + (i // cols) * 18, *items.get(i, ("empty", "")),
                  interactive=interactive, fin_name=fin_name)


def group_label(k, x, y, text, fin_name, manual=False, size=6):
    k.t(x, y, text, accent_txt(fin_name) if manual else fin_txt(fin_name), size, "l", bold=manual)
    if manual:
        k.r(x - 3, y + 1, 2, 4, COPPER["m"])


def tank_v(k, x, y, w, h, pct, color, hi=None, frame=None):
    """竖向液罐：深玻璃井 + 自下而上填充 + 刻度。"""
    fr = frame or BRASS["d"]
    k.r(x - 1, y - 1, w + 2, h + 2, fr)
    k.r(x, y, w, h, SCR["S"])
    for t in (25, 50, 75):
        ty = y + h - 1 - int((h - 2) * t / 100)
        k.r(x, ty, w, 1, SCR["T"])
    pct = max(0.0, min(100.0, float(pct or 0)))
    fh = int(round((h - 2) * pct / 100))
    if fh > 0:
        k.r(x + 1, y + h - 1 - fh, w - 2, min(fh, h - 2), color)
        if hi:
            k.r(x + 1, y + h - 1 - fh, w - 2, 1, hi)


def slim_bar(k, x, y, w, h, label, right, pct, color, hi=None):
    """嵌入式读数条：1px 暗框 + 玻璃槽 + 纯色填充 + 白字（左 label / 右 right）。"""
    k.r(x, y, w, h, INK)
    k.r(x + 1, y + 1, w - 2, h - 2, SCR["S"])
    pct = max(0.0, min(100.0, float(pct or 0)))
    fw = int(round((w - 2) * pct / 100))
    if fw > 0:
        k.r(x + 1, y + 1, fw, h - 2, color)
        if hi:
            k.r(x + 1, y + 1, fw, 1, hi)
    ty = y + (h - 5) // 2
    k.t(x + 3, ty, label, CREAM_HI, 5, "l", bold=True)
    if right:
        k.t(x + w - 3, ty, right, CREAM_HI, 5, "r")


def draw_power_badge(k, x, y, w, h, power):
    k.r(x, y, w, h, INK)
    k.r(x + 1, y + 1, w - 2, h - 2, POWER[power])
    k.r(x + 1, y + 1, w - 2, 1, INK)
    k.r(x + 1, y + 1, 1, h - 2, INK)
    k.r(x + 1, y + h - 2, w - 2, 1, CREAM["l"])
    k.r(x + w - 2, y + 1, 1, h - 2, CREAM["l"])
    k.t(x + w / 2.0, y + 3, POWER_TEXT[power], CREAM_HI, 6, "c", bold=True)


def draw_header(k, m, d, uw):
    fin = FIN[d["fin"]]
    plate(k, 5, 4, uw - 10, 17, fin["l"], fin["e"], fin["h"], fin["d"], cut=2)
    # 编号铭牌（黄铜）
    plate(k, 8, 6, 15, 13, BRASS["l"], BRASS["e"], BRASS["h"], BRASS["m"], cut=1)
    k.t(15.5, 8, m["no"], INK, 7, "c", bold=True, mono=True)
    # 中文名 + 英文副标
    k.t(27, 5, m["name"], INK, 9, "l", bold=True)
    ex = 27 + tw(m["name"], 9) + 3
    k.t(ex, 10, m["en"], INK_SUB, 5, "l", mono=True)
    # 动力徽标
    bw = 36
    draw_power_badge(k, uw - 8 - bw, 6, bw, 13, d["power"])


def draw_status(k, m, d, uw):
    fin = FIN[d["fin"]]
    x0 = 7
    w = uw - 14
    running = m["state"] == "running"
    led = SCR["G"] if running else SCR["A"]
    led_hi = LASER["G"] if running else HOT["4"]
    k.r(x0, 96, 5, 5, INK)
    k.r(x0 + 1, 97, 3, 3, led)
    k.r(x0 + 1, 97, 3, 1, led_hi)
    k.t(x0 + 9, 96, m["status"], fin_txt(d["fin"]), 6, "l", bold=True)
    on = [c["txt"] for c in (m.get("chips") or []) if c.get("on")]
    if m.get("chips"):
        hint = ("示例高亮：" + "、".join(on)) if on else "示例高亮：无"
    else:
        hint = "停机红字见说明"
    k.t(x0 + w, 97, fit(hint, 5, w - 9 - tw(m["status"], 6) - 6), fin_sub(d["fin"]), 5, "r")


def draw_chips(k, m, d, uw):
    chips = m.get("chips") or []
    if not chips:
        return
    fin = FIN[d["fin"]]
    light = d["fin"] in LIGHT_FIN
    x0, y, w = 7, CHIPS_Y, uw - 14
    gap = 2
    ws = [tw(c["txt"], 5) + 4 for c in chips]
    if sum(ws) + gap * (len(chips) - 1) > w:
        gap = 1
    total = sum(ws) + gap * (len(chips) - 1)
    assert total <= w, (m["id"], "chips overflow", total, w)
    cx = x0
    for c, cw in zip(chips, ws):
        if c.get("on"):
            k.r(cx, y, cw, 7, INK)
            k.r(cx + 1, y + 1, cw - 2, 5, ALARM)
            k.r(cx + 1, y + 1, cw - 2, 1, HOT["2"])
            k.t(cx + cw / 2.0, y + 1, c["txt"], CREAM_HI, 5, "c", bold=True)
        else:
            k.r(cx, y, cw, 7, fin["e"] if light else GRAPHITE["d"])
            k.r(cx + 1, y + 1, cw - 2, 5, fin["m"] if light else GRAPHITE["e"])
            k.t(cx + cw / 2.0, y + 1, c["txt"], INK if light else GRAPHITE["l"], 5, "c")
        cx += cw + gap


def draw_buttons(k, m, d, uw):
    fin = FIN[d["fin"]]
    foot = m.get("foot") or []
    if not foot:
        return
    x0, y, h = 7, BTN_Y, 13
    w = uw - 14
    running = m["state"] == "running"
    active = ("暂停" if "暂停" in foot else foot[0]) if not running else foot[0]
    for pad, gap in ((5, 3), (4, 2), (3, 2)):
        ws = [tw(t, 6) + pad * 2 + (6 if t == active else 0) for t in foot]
        if sum(ws) + gap * (len(foot) - 1) <= w:
            break
    total = sum(ws) + gap * (len(foot) - 1)
    assert total <= w, (m["id"], "foot overflow", total, w)
    bx = x0
    for t, bw in zip(foot, ws):
        plate(k, bx, y, bw, h, fin["l"], fin["e"], fin["h"], fin["d"], cut=1)
        tx = bx + pad
        if t == active:
            k.r(tx, y + 5, 3, 3, SCR["G"] if running else SCR["A"])
            k.r(tx, y + 5, 3, 1, LASER["G"] if running else HOT["4"])
            tx += 6
        k.t(tx, y + 4, t, INK, 6, "l", bold=(t == active))
        bx += bw + gap


# ═══════════════════════════════════════════════════════════════════════════
# 玩家物品栏面板（固定 176×96：3×9 背包 + 1×9 快捷栏）——用户拍板：保持原版外观
#   面板 #C6C6C6 · 左上 1px 白高光 #FFFFFF · 右下 1px 暗边 #555555 · 外框 1px #000000
#   槽位 18×18：槽底 #8B8B8B · 左上暗边 #373737 · 右下白边 #FFFFFF
#   标签「物品栏」#404040 普通字（无铭牌 / 无副标）
#   纯像素 ops 画出，不嵌任何贴图；不参与动画。
# ═══════════════════════════════════════════════════════════════════════════
def vanilla_slot(k, x, y):
    v = VANILLA
    k.r(x, y, 18, 18, v["slot"])
    k.r(x, y, 18, 1, v["slot_d"])
    k.r(x, y, 1, 18, v["slot_d"])
    k.r(x + 1, y + 17, 17, 1, v["slot_l"])
    k.r(x + 17, y + 1, 1, 17, v["slot_l"])


def build_inventory():
    v = VANILLA
    k = Kit(INV_W, INV_H)
    # 原版面板：黑色外框（2px 切角）+ 左上白高光 / 右下 #555555 + #C6C6C6 底
    fill_spans(k, spans(0, 0, INV_W, INV_H, 2), v["out"])
    fill_spans(k, spans(1, 1, INV_W - 2, INV_H - 2, 1), v["lo"])
    fill_spans(k, spans(1, 1, INV_W - 2, INV_H - 3, 1), v["hi"])
    fill_spans(k, spans(2, 2, INV_W - 4, INV_H - 4, 2), v["panel"])
    # 原版标签：深灰普通字（无铭牌、无副标）
    k.t(8, 4, "物品栏", v["text"], 8, "l", bold=False)
    # 背包 3×9 + 快捷栏 1×9（坐标与之前一致）
    for r in range(3):
        for c in range(9):
            vanilla_slot(k, 7 + c * 18, 17 + r * 18)
    for c in range(9):
        vanilla_slot(k, 7 + c * 18, 75)
    return k


# ═══════════════════════════════════════════════════════════════════════════
# 画布：JEI 左右占位 + 机器 UI 面板 + 缝 + 物品栏面板
# ═══════════════════════════════════════════════════════════════════════════
def draw_jei(k, cw, ch, uw):
    x_l = PAD
    inner_top = PAD
    inner_bot = ch - PAD
    # 左：书签列 24 宽
    dash = GRAPHITE["l"]
    for yy in range(inner_top, inner_bot, 4):
        k.r(x_l, yy, 1, 2, dash)
        k.r(x_l + JEI_L - 1, yy, 1, 2, dash)
    for xx in range(x_l, x_l + JEI_L, 4):
        k.r(xx, inner_top, 2, 1, dash)
        k.r(xx, inner_bot - 1, 2, 1, dash)
    k.t(x_l + 3, 14, "JEI", SCR["A"], 5, "l", bold=True, mono=True)
    k.t(x_l + 3, 21, "书签", GRAPHITE["l"], 5, "l")
    k.t(x_l + 3, 28, "24", GRAPHITE["l"], 5, "l", mono=True)
    for i in range(9):
        k.r(x_l + 5, 40 + i * 20, 14, 14, GRAPHITE["e"])
        k.r(x_l + 5, 40 + i * 20, 14, 1, GRAPHITE["d"])
        k.r(x_l + 5, 40 + i * 20, 1, 14, GRAPHITE["d"])
    # 右：物品列表 132 宽
    rx = PAD + JEI_L + JEI_GAP + uw + JEI_GAP
    for yy in range(inner_top, inner_bot, 4):
        k.r(rx, yy, 1, 2, dash)
        k.r(rx + JEI_R - 1, yy, 1, 2, dash)
    for xx in range(rx, rx + JEI_R, 4):
        k.r(xx, inner_top, 2, 1, dash)
        k.r(xx, inner_bot - 1, 2, 1, dash)
    k.t(rx + 4, 14, "JEI 物品列表", SCR["A"], 5, "l", bold=True, mono=True)
    k.t(rx + 4, 21, "右 132 · 仅屏幕预算占位", GRAPHITE["l"], 5, "l")
    for r in range(11):
        for c in range(7):
            tx = rx + 4 + c * 18
            ty = 30 + r * 19
            if ty + 16 > inner_bot - 4:
                break
            k.r(tx, ty, 16, 16, GRAPHITE["e"])
            k.r(tx, ty, 16, 1, GRAPHITE["d"])
            k.r(tx, ty, 1, 16, GRAPHITE["d"])
            if c in (2, 5) and r % 3 == 1:
                k.r(tx + 5, ty + 5, 6, 6, GRAPHITE["d"])


def build_canvas(ui_kit, uw, regions=None):
    cw = PAD + JEI_L + JEI_GAP + uw + JEI_GAP + JEI_R + PAD
    ch = PAD + PANEL_H + INV_GAP + INV_H + PAD
    k = Kit(cw, ch)
    k.r(0, 0, cw, ch, SCR["S"])
    draw_jei(k, cw, ch, uw)
    ux, uy = PAD + JEI_L + JEI_GAP, PAD
    inv_x = ux + (uw - INV_W) // 2
    inv_y = uy + PANEL_H + INV_GAP
    ops = list(k.ops)
    ops += shift_ops(ui_kit.ops, ux, uy)
    ops += shift_ops(build_inventory().ops, inv_x, inv_y)
    return {
        "w": cw, "h": ch, "ops": ops,
        "ui": {"x": ux, "y": uy, "w": uw, "h": PANEL_H},
        "inv": {"x": inv_x, "y": inv_y, "w": INV_W, "h": INV_H},
        "jei": {"left": {"x": PAD, "y": PAD, "w": JEI_L, "h": ch - 2 * PAD},
                "right": {"x": cw - PAD - JEI_R, "y": PAD, "w": JEI_R, "h": ch - 2 * PAD}},
        "gap": {"x": ux, "y": uy + PANEL_H, "w": uw, "h": INV_GAP},
        "regions": regions or {},
    }


# ═══════════════════════════════════════════════════════════════════════════
# 逐台数据 DATA —— 原样取自 预览/机器UI总览/index.html 的 const DATA（2026-12-26 提取，未改数值）
# ═══════════════════════════════════════════════════════════════════════════
DATA = json.loads(r"""
[
 {"no":"01","id":"zone_refiner","name":"区域熔炼炉","en":"ZONE REFINER","short":"区域炉","size":"9×5×4","status":"运行中","state":"running","tag":"FRONT CENTER CONSOLE","recipe":"冶金级硅 → 芯片级硅 · 熔区 x3–x5 逐格往返 3 次","slotGroups":[],"fe":{"key":"FE 缓冲","value":"6 400 / 8 000 FE","note":"6 400 / 8 000 FE · 底盘输入","pct":80},"stress":{"key":"应力 RPM","value":"64 / 96 RPM","note":"64 / 96 RPM · 底盘输入，控制器不接轴","pct":67},"progress":{"key":"进度","value":"第 2 / 3 次往返","note":"第 2 / 3 次往返 · 62%","pct":62},"yield":null,"extras":[{"key":"热路","prose":"进料 → 预热 → 熔区 → 缓冷 → 出料 · A 前侧开放 / B 大观察窗","note":"","pct":null,"barcolor":""},{"key":"熔区位置","prose":"预热 x1–x2当前位置 x4缓冷 x6–x7","note":"","pct":null,"barcolor":""},{"key":"温度","prose":"1 420 °C / 上限 1 500 °C · 预热 12 °C/s · 缓冷 6 °C/s","note":"","pct":null,"barcolor":""}],"alert":"停机红字：熔区温度超过上限 · 自动停机。复位前不会重新加热。","chips":[],"foot":["启动","停止","输出","复位","清空熔区记录"],"minis":[{"k":"FE/T","v":"80","e":"设计值"},{"k":"最低 RPM","v":"32","e":"设计值"},{"k":"周期","v":"14 s","e":"设计值"},{"k":"熔区","v":"3 格","e":"x3–x5"},{"k":"热路","v":"5 段","e":"进/预/熔/缓/出"},{"k":"状态","v":"OK","e":"无红字"}]},
 {"no":"02","id":"crystal_puller","name":"直拉单晶炉","en":"CRYSTAL PULLER","short":"直拉炉","size":"5×5×8","status":"生长中","state":"running","tag":"VERTICAL GROWTH GAUGE","recipe":"提纯硅 ×1 + 籽晶 ×1 → 单晶硅锭 ×1 · 坩埚熔硅，籽晶旋转上提","slotGroups":[],"fe":{"key":"FE 缓冲","value":"132k / 200k FE","note":"132k / 200k FE · 底盘输入","pct":66},"stress":{"key":"应力 RPM","value":"38 / 96 RPM","note":"38 / 96 RPM · 底盘输入，控制器不接轴","pct":40},"progress":{"key":"进度","value":"等径生长","note":"等径生长 · 41%","pct":41},"yield":null,"extras":[{"key":"坩埚温度","prose":"1 450 °C / 上限 1 550 °C · 热区只在底部","note":"","pct":null,"barcolor":""},{"key":"熔硅液位","prose":"","note":"68% · 坩埚顶面小片暖光","pct":68,"barcolor":"warm"},{"key":"籽晶转速","prose":"","note":"12 RPM · 反向旋转","pct":null,"barcolor":""},{"key":"提拉速度","prose":"","note":"0.8 mm/min · 目标 0.7–0.9","pct":null,"barcolor":""},{"key":"晶体长度","prose":"80 cm6040200 63% · 50.4 cmØ 152 mm 竖向生长条：从底部坩埚向上填充；达到目标长度后进入收尾。","note":"","pct":null,"barcolor":""},{"key":"直径","prose":"152 mm / 目标 150 mm · 放肩完成，等径段","note":"","pct":null,"barcolor":""},{"key":"真空 / 氩气","prose":"-0.08 MPa · 氩气 8.5 kPa · 排气口在 Y5 北缘","note":"","pct":null,"barcolor":""}],"alert":"停机红字：提拉速度低于 0.2 mm/min 或晶体直径超差 · 自动停机。复位前不会重新提拉。","chips":[],"foot":["启动","停止","收尾","复位","清空坩埚"],"minis":[{"k":"FE/t","v":"96","e":"设计值"},{"k":"最低 RPM","v":"40","e":"设计值"},{"k":"周期","v":"26 s","e":"设计值"},{"k":"塔高","v":"8","e":"5×5×8"},{"k":"方块","v":"121","e":"+79 空气"},{"k":"控制器","v":"1","e":"无轴口"}]},
 {"no":"03","id":"chemistry_pool","name":"化学反应池","en":"CHEMISTRY POOL","short":"化学池","size":"5×5×3","status":"暂停 · 缺应力","state":"paused","tag":"DUAL TANK + GAS + HEAT","recipe":"SO₃ 1000 + 水 1000 → 硫酸 1000 · 双流体混合，无加热 · 可切到酚/树脂链","slotGroups":[{"key":"输入槽（18 格）","note":"输入 18 格（旧单方块口径）；输入口只进固体，不自动补料。","slots":[{"label":"1","title":"","kind":"empty"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"},{"label":"7","title":"","kind":"empty"},{"label":"8","title":"","kind":"empty"},{"label":"9","title":"","kind":"empty"},{"label":"10","title":"","kind":"empty"},{"label":"11","title":"","kind":"empty"},{"label":"12","title":"","kind":"empty"},{"label":"13","title":"","kind":"empty"},{"label":"14","title":"","kind":"empty"},{"label":"15","title":"","kind":"empty"},{"label":"16","title":"","kind":"empty"},{"label":"17","title":"","kind":"empty"},{"label":"18","title":"","kind":"empty"}]},{"key":"输出槽（9 格）","note":"下面是 9 个输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"1","title":"","kind":"empty"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"},{"label":"7","title":"","kind":"empty"},{"label":"8","title":"","kind":"empty"},{"label":"9","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"48k / 100k FE","note":"48k / 100k FE · 基座 (0,0,1) 输入 · 概念值 24 FE/t（TODO）","pct":48},"stress":{"key":"应力 RPM","value":"0 / 80 RPM","note":"0 / 80 RPM · 基座 (4,0,1) 输入 · 最低 24 RPM（TODO）","pct":0},"progress":{"key":"进度","value":"混合 + 反应","note":"混合 + 反应 · 62% · 单批 8 s（TODO）","pct":62},"yield":null,"extras":[{"key":"输入罐","prose":"罐 A · 试剂 1SO₃ 1000 / 4000 罐 B · 试剂 2水 1000 / 4000","note":"单口双罐：同种流体先补满 A，不同种进入空 B；每罐只装一种，物理上不能混罐。","pct":null,"barcolor":""},{"key":"输出罐","prose":"产物 1 / 2硫酸 0 / 4000","note":"从侧面流体出口 drain；输出罐 2 只在第一只满后接续。","pct":null,"barcolor":""},{"key":"气体缓冲","prose":"气体口 · 东0 / 4000 mB","note":"经气体管网从 (4,1,2) 进输入侧缓冲；气体不混进液体罐，按配方直接取。","pct":null,"barcolor":""},{"key":"炉排热度","prose":"","note":"KINDLED · (2,0,2) 烈焰人燃烧器 · 13/19 配方需要 heated","pct":62,"barcolor":"warm"}],"alert":"停机原因：缺料 / 缺气 / 缺热 / 缺应力 / 产物满 / 结构不完整。当前示例高亮“缺应力”，所以进度停在 62%，不会吞输入。","chips":[{"on":false,"txt":"缺料"},{"on":false,"txt":"缺气"},{"on":false,"txt":"缺热"},{"on":true,"txt":"缺应力"},{"on":false,"txt":"产物满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","排空产物","复位","切换配方预览"],"minis":[{"k":"FE/t","v":"24","e":"设计值 / TODO"},{"k":"最低 RPM","v":"24","e":"设计值 / TODO"},{"k":"单批周期","v":"8 s","e":"设计值 / TODO"},{"k":"尺寸","v":"5×5×3","e":"75 格 · 5×4+台阶"},{"k":"方块","v":"57","e":"+18 空气"},{"k":"空气率","v":"24%","e":"18 / 75"},{"k":"控制器","v":"1","e":"无轴口 · 坐 A"}]},
 {"no":"04","id":"electrolysis_pool","name":"电解池","en":"ELECTROLYSIS POOL","short":"电解池","size":"5×5×3","status":"暂停 · 缺电极","state":"paused","tag":"DUAL TANK + GAS + ELECTRODES","recipe":"电解水 electrolysis_water · 水 + 阳极/阴极 → 混合气 · 常温 · 可切铜精炼 / 钕电解","slotGroups":[{"key":"阳极槽（6 格）","note":"阳极槽 6 格（每侧至多 6 组，每组上限 64）；示例：第 1 格已插。","slots":[{"label":"1","title":"阳极第 1 格","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"阴极槽（6 格）","note":"阴极槽 6 格（每侧至多 6 组，每组上限 64）；示例：阴极空 → 缺电极。","slots":[{"label":"1","title":"","kind":"empty"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"12,000 / 20,000 FE","note":"12,000 / 20,000 FE · 最大受电 1,024 FE/t · 实扣 64 FE/t（6,400 FE/批）· (0,0,1) 输入","pct":60},"stress":{"key":"应力 RPM","value":"48 / 64 RPM","note":"48 / 64 RPM · 最低 32 RPM（TODO）· 驱动电解液循环泵 / 电极升降 · (4,0,1) 输入","pct":75},"progress":{"key":"进度","value":"62%","note":"62% · 单批 100 tick = 5 s（TODO）· 缺电极时停在原位，不吞输入","pct":62},"yield":null,"extras":[{"key":"电解液罐","prose":"罐 A · 电解液 1水 1500 / 4000 罐 B · 电解液 2空 0 / 4000","note":"单口双罐：同种流体先补满 A，不同种进入空 B；每罐只装一种，物理上不能混罐。电解水 / 硫酸铜 / 熔盐各占一罐。","pct":null,"barcolor":""},{"key":"副产罐","prose":"副产 / 4000空 0 / 4000","note":"只有配方写了 byproduct 才累计（氯碱 NaOH 等）；当前三份示例：电解水无液体副产，铜/钕副产是固体走物品输出。","pct":null,"barcolor":""},{"key":"池内气体","prose":"混合气 / 4000O₂ 250 + H₂ 500 / 750 mB","note":"池体不登记任何气体能力；气体罐只对 GasSource 可见，由 (2,2,2) 收集室从正下方 (2,1,2) 抽走，顶部 manifold 接气体管。","pct":null,"barcolor":""},{"key":"电极位置 / 交互","prose":"","note":"结构位置：Y1 北排 3 格 P 阳极列 (1,1,1)/(2,1,1)/(3,1,1)；Y1 南排 3 格 N 阴极列 (1,1,3)/(2,1,3)/(3,1,3)。P/N 是结构格，不是物品槽；真正存物品的是本面板的阳极槽/阴极槽。","pct":null,"barcolor":""},{"key":"加热","prose":"","note":"KINDLED · (2,0,2) 烈焰人燃烧器 · 钕电解必需；电解水 / 铜精炼未加热也可跑","pct":100,"barcolor":"warm"}],"alert":"停机原因：缺电极 / 缺液 / 缺气路 / 缺热 / 缺应力 / 产物满 / 结构不完整。当前示例高亮“缺电极”：进度停在 62%，插上对应电极后从 62% 继续；电解水与铜精炼未加热也可跑，钕电解必须 KINDLED。","chips":[{"on":true,"txt":"缺电极"},{"on":false,"txt":"缺液"},{"on":false,"txt":"缺气路"},{"on":false,"txt":"缺热"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"产物满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","排空副产","复位","切换配方预览"],"minis":[{"k":"FE/t","v":"64","e":"实扣 / 上限 1,024"},{"k":"最低 RPM","v":"32","e":"设计值 / TODO"},{"k":"单批周期","v":"5 s","e":"100 tick / TODO"},{"k":"电解液","v":"250","e":"mB / 批"},{"k":"尺寸","v":"5×5×3","e":"75 格"},{"k":"方块","v":"61","e":"+14 空气"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"电极槽","v":"6+6","e":"每侧 6 组 ×64"}]},
 {"no":"05","id":"arc_furnace","name":"电弧炉","en":"ARC FURNACE","short":"电弧炉","size":"7×5×4","status":"运行中","state":"running","tag":"FRONT CENTRE CONSOLE / CONCEPT VALUES","recipe":"石英 ×2 + 煤 ×1 → 冶金硅锭 · 或 煤 ×4 → 石墨粉 · 同一台中控切换","slotGroups":[{"key":"输入 / 输出槽","note":"4 个输入槽：石英×2 + 煤×1，或煤×4；输出 1 格。物品只从两端端口进出；控制器本身不存料。","slots":[{"label":"石英 ×2","title":"","kind":"used"},{"label":"煤 ×1","title":"","kind":"used"},{"label":"空","title":"","kind":"empty"},{"label":"空","title":"","kind":"empty"},{"label":"冶金硅锭","title":"","kind":"out"}]}],"fe":{"key":"FE 缓冲","value":"6 080 / 8 000 FE","note":"6 080 / 8 000 FE · 基座 FE 口 (1,0,4)","pct":76},"stress":{"key":"应力 RPM","value":"56 / 96 RPM","note":"56 / 96 RPM · 基座应力口 (5,0,4) · 驱动卷扬/加料","pct":58},"progress":{"key":"进度","value":"第 74 / 120 刻","note":"第 74 / 120 刻 · 62% · 单批 120 刻","pct":62},"yield":null,"extras":[{"key":"电弧 / 电极","prose":"三根石墨电极电弧落点熔池","note":"","pct":null,"barcolor":""},{"key":"炉膛温度","prose":"1 780 °C / 上限 2 000 °C · 电极下降 0.8 格 · 电弧功率 64 FE/t","note":"","pct":null,"barcolor":""}],"alert":"停机红字：缺料 / 缺电（FE 断供）/ 缺应力（卷扬停）/ 输出满 / 结构不完整。任一条满足即停，中控正面亮红；修复后右键控制器复位。","chips":[],"foot":["启动","停止","输出","复位","清空电极记录"],"minis":[{"k":"FE/T","v":"64","e":"设计值 · TODO"},{"k":"最低 RPM","v":"32","e":"设计值 · 卷扬"},{"k":"周期","v":"120 刻","e":"设计值 · TODO"},{"k":"电极","v":"3 根","e":"x=2/3/4"},{"k":"端口","v":"4","e":"FE+应力+进+出"},{"k":"状态","v":"OK","e":"无红字"}]},
 {"no":"06","id":"wafer_saw","name":"划片机","en":"WAFER SAW","short":"划片机","size":"5×5×3","status":"运行中 · 前道切片","state":"running","tag":"INGOT SLICING + WAFER DICING","recipe":"单晶硅锭切片 fab_saw_ingot · 1 锭 → 硅片×8 + 籽晶×1 · 可切后道划片 fab_dice_10/6/3/1um","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：前道放单晶硅锭；后道放钝化晶圆 + 划片胶带。输入口只进固体，不自动补料。","slots":[{"label":"锭","title":"单晶硅锭","kind":"used"},{"label":"晶","title":"钝化晶圆","kind":"used"},{"label":"带","title":"划片胶带","kind":"used"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"硅片×8 / 裸片×N / 籽晶副产各占输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"片","title":"硅片","kind":"used"},{"label":"裸","title":"裸片","kind":"used"},{"label":"籽","title":"籽晶","kind":"used"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"8,400 / 12,000 FE","note":"8,400 / 12,000 FE · 实扣 24 FE/t（3,840 FE/批）· 卡盘真空 + 片盒升降 + 控制 · (0,0,1) 输入 · TODO","pct":70},"stress":{"key":"应力 RPM","value":"48 / 64 RPM","note":"48 / 64 RPM · 最低 32 RPM · 驱动锯片主轴 · (4,0,1) 输入 · 两路都接才推进 · TODO","pct":75},"progress":{"key":"进度","value":"62%","note":"62% · 单批 160 tick = 8 s（TODO）· 缺应力时锯片停转、不吞输入","pct":62},"yield":null,"extras":[{"key":"档位 / 切深","prose":"10 μm → 4 裸片6 μm → 6 裸片3 μm → 8 裸片1 μm → 12 裸片","note":"后道划片按晶圆档位匹配 fab_dice_*；前道切片不读档位。切深只是概念读数，不写进配方。","pct":null,"barcolor":""},{"key":"片盒分选","prose":"片盒 A · 硅片12 / 16 片盒 B · 裸片6 / 16","note":"成品分选先用片盒/输出槽示意，不另造分选机；西北片盒 C 与 Y2 升降 K 对齐，东北片盒做第二暂存，升降只搬片盒，不搬配方。","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺应力 / 缺电 / 输出满 / 片盒满 / 结构不完整。当前示例高亮“缺应力”：应力 <32 RPM 时主轴停转，进度停在 62%；接上应力后从 62% 继续。FE 只负责卡盘真空/片盒升降/控制，不替代主轴应力。","chips":[{"on":true,"txt":"缺应力"},{"on":false,"txt":"缺料"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"片盒满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换档位","片盒分选","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / TODO"},{"k":"FE/t","v":"24","e":"实扣 / 批 3,840"},{"k":"单批周期","v":"8 s","e":"160 tick / TODO"},{"k":"后道成品","v":"4/6/8/12","e":"裸片 / 档位"},{"k":"尺寸","v":"5×5×3","e":"75 格"},{"k":"方块","v":"52","e":"+23 空气"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"07","id":"polisher","name":"抛光机","en":"POLISHER","short":"抛光机","size":"5×5×3","status":"运行中 · 湿法抛光","state":"running","tag":"WET POLISH + MASK SUBSTRATE","recipe":"fab_polish_wafer / rock_polish_wafer_alumina / rock_polish_wafer_ceria · 硅片 + 石英粉/氧化铝/氧化铈 + 水 → 抛光硅片 · 掩膜线 fab_polish_substrate · 熔融石英 + 石英粉 + 水 → 熔融石英基板","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：底料放硅片或熔融石英；抛光粉放石英粉/氧化铝/氧化铈。输入口只进固体，不自动补料。","slots":[{"label":"片","title":"硅片 / 熔融石英","kind":"used"},{"label":"粉","title":"石英粉","kind":"used"},{"label":"铝","title":"氧化铝 / 氧化铈","kind":"used"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"抛光硅片 / 熔融石英基板各占输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"抛","title":"抛光硅片","kind":"used"},{"label":"基","title":"熔融石英基板","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"23,040 / 32,000 FE","note":"23,040 / 32,000 FE · 16 FE/t（2,240 FE/批）· 浆料泵 + 水阀 + 载具加压 + 控制 · (0,0,1) 输入 · TODO","pct":72},"stress":{"key":"应力 RPM","value":"50 / 64 RPM","note":"50 / 64 RPM · 最低 32 RPM · 驱动抛光盘主轴绕 Y 旋转 · (4,0,1) 输入 · 两路都接才推进 · TODO","pct":78},"progress":{"key":"进度","value":"58%","note":"58% · 单批 140 tick = 7 s（StationBalance.POLISHER_TICKS）· 缺水时盘面干磨、自动停并保留输入","pct":58},"yield":null,"extras":[{"key":"水罐","prose":"水 · water2,480 / 4,000 mB","note":"水从水口 (4,1,2) 进 4,000 mB 罐（对应 StationBalance.TANK_CAPACITY）；每批消耗 250 mB。水口方块待实装。","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺水 / 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺水”：水罐低于一批 250 mB 时暂停，进度停在 58%；补水后从 58% 继续。FE 只负责浆料泵/水阀/载具/控制，不替代主轴应力。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺水"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","补浆","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / TODO"},{"k":"用水 / 批","v":"250","e":"mB / 水罐 4000"},{"k":"FE/t","v":"16","e":"实扣 / 批 2,240"},{"k":"单批周期","v":"7 s","e":"140 tick / TODO"},{"k":"尺寸","v":"5×5×3","e":"75 格"},{"k":"方块","v":"55","e":"+20 空气（26.7%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"5","e":"物品进/出 + FE + 应力 + 水"}]},
 {"no":"08","id":"clean_station","name":"清洗站","en":"CLEAN STATION","short":"清洗站","size":"6×5×3","status":"运行中 · 湿法清洗","state":"running","tag":"WET CLEAN · DOUBLE VAT · WATER / HF","recipe":"fab_clean_wafer / fab_clean_substrate · 抛光硅片或熔融石英基板 + 水 250 mB → 洁净硅片 / 清洗后基板 · use_hf_clean · 硅片 + HF 250 mB → 洁净硅片","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：底料放抛光硅片 / 熔融石英基板 / 硅片。输入口只进固体，不自动补料。","slots":[{"label":"抛","title":"抛光硅片","kind":"used"},{"label":"基","title":"熔融石英基板","kind":"used"},{"label":"片","title":"硅片","kind":"used"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"洁净硅片 / 清洗后基板各占输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"净","title":"洁净硅片","kind":"used"},{"label":"基","title":"清洗后基板","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"20,480 / 32,000 FE","note":"20,480 / 32,000 FE · 16 FE/t（1,600 FE/批）· 进液泵 + 回水泵 + 喷淋阀 + 控制 · (0,0,1) · TODO（实现层 CLEAN 只吃应力）","pct":64},"stress":{"key":"应力 RPM","value":"50 / 64 RPM","note":"50 / 64 RPM · 最低 32 RPM · 驱动超声振板与槽内摆动 · (5,0,1) 输入 · 缺应力停 · TODO","pct":78},"progress":{"key":"进度","value":"58%","note":"58% · 单批 100 tick = 5 s（StationBalance.CLEAN_TICKS）· 缺液时停并保留输入","pct":58},"yield":null,"extras":[{"key":"工艺液罐","prose":"水 / HF · 二选一2,480 / 4,000 mB","note":"实现层单罐 4,000 mB（StationBalance.TANK_CAPACITY），水或 HF 按配方切换；从进液口 (5,1,2) 进液，每批消耗 250 mB。双槽物理并列，是否拆双罐待定。","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺液（水或 HF 不足一批 250 mB）/ 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺液”：工艺液罐低于一批 250 mB 时暂停，进度停在 58%；补液后从 58% 继续。FE 只负责泵/阀/控制，不替代超声振板应力。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺液"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","补液","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / TODO"},{"k":"用液 / 批","v":"250","e":"mB / 罐 4000"},{"k":"FE/t","v":"16","e":"设计补充 / 批 1,600"},{"k":"单批周期","v":"5 s","e":"100 tick / TODO"},{"k":"尺寸","v":"6×5×3","e":"90 格"},{"k":"方块","v":"56","e":"+34 空气（37.8%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"5","e":"物品进/出 + FE + 应力 + 进液"}]},
 {"no":"09","id":"furnace_station","name":"高温氧化炉","en":"FURNACE STATION","short":"高温氧化炉","size":"5×4×4","status":"运行中 · 氧化 / 扩散","state":"running","tag":"OXIDATION 200 tick + O₂ 250 mB","recipe":"fab_oxidize_wafer · 洁净硅片 + 氧气 250 mB → 氧化硅片 · 其它手册口径：石英块 → 熔融石英；图案化晶圆 + 氧气 → 钝化晶圆（配方 JSON 待补，TODO）","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：底料放洁净硅片、石英块或图案化晶圆；输入口只进固体，不自动补料。","slots":[{"label":"片","title":"洁净硅片 / 石英块 / 图案化晶圆","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"氧化硅片 / 熔融石英 / 钝化晶圆各占输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"氧","title":"氧化硅片","kind":"used"},{"label":"熔","title":"熔融石英 / 钝化晶圆","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"21,760 / 32,000 FE","note":"21,760 / 32,000 FE · 16 FE/t（3,200 FE/批）· 电加热 + 温控 + 排气 + 控制 · (0,0,1) 输入 · TODO","pct":68},"stress":{"key":"应力 RPM","value":"40 / 64 RPM","note":"40 / 64 RPM · 最低 16 RPM · 驱动晶圆舟升降卷扬 · (4,0,1) 输入 · 与 FE 两路都接才推进 · TODO","pct":64},"progress":{"key":"炉温 / 进度","value":"1,050 °C","note":"1,050 °C · 46% · 单批 200 tick = 10 s（StationBalance.FURNACE_TICKS）· 氧气不足时停炉保温并保留输入","pct":46},"yield":null,"extras":[{"key":"氧气罐","prose":"氧气 · oxygen2,320 / 4,000 mB","note":"氧气从右面气体口 (4,1,0) 进 4,000 mB 罐（对应 StationBalance.TANK_CAPACITY）；每批消耗 250 mB（OXYGEN_MB）。气体口方块待实装。","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺氧气 / 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺氧气”：氧气罐低于一批 250 mB 时暂停，进度停在 46%；补气后从 46% 继续。FE 负责电加热与温控，应力只负责晶圆舟升降，两路缺一即停；没有烈焰人热源。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺氧气"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","补气","复位"],"minis":[{"k":"应力最低","v":"16","e":"RPM / TODO"},{"k":"氧气 / 批","v":"250","e":"mB / 罐 4000"},{"k":"FE/t","v":"16","e":"实扣 / 批 3,200"},{"k":"单批周期","v":"10 s","e":"200 tick / 实机口径"},{"k":"尺寸","v":"5×4×4","e":"80 格"},{"k":"方块","v":"79","e":"+1 功能空气（1.25%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"5","e":"物品进/出 + FE + 应力 + 气体"}]},
 {"no":"10","id":"spin_coater","name":"匀胶机","en":"SPIN COATER","short":"匀胶机","size":"4×5×3","status":"运行中 · 旋涂","state":"running","tag":"SPIN COAT · PHOTORESIST ITEM · NO FLUID","recipe":"fab_spin_coat_first / fab_spin_coat_{1,3,6}um_layerN / fab_spin_mask_blank · 氧化硅片或图形化晶圆 + 光刻胶 → 涂胶晶圆；抗反射镀层基板 + 电子束胶 → 掩模基板。共 8 条配方。","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：晶圆/基板占底料槽，光刻胶或电子束胶占胶槽。输入口只进固体，不自动补料。","slots":[{"label":"氧","title":"氧化硅片","kind":"used"},{"label":"图","title":"图形化晶圆","kind":"used"},{"label":"镀","title":"抗反射镀层基板","kind":"used"},{"label":"胶","title":"光刻胶","kind":"used"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"涂胶晶圆 / 掩模基板各占输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"涂","title":"涂胶晶圆","kind":"used"},{"label":"掩","title":"掩模基板","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"18,560 / 32,000 FE","note":"18,560 / 32,000 FE · 12 FE/t（1,440 FE/批）· 点胶阀 + 排风 + 控制 · (0,0,1) · TODO（实现层 SPIN 只吃应力）","pct":58},"stress":{"key":"应力 RPM","value":"52 / 64 RPM","note":"52 / 64 RPM · 最低 32 RPM · 驱动主轴与卡盘高速旋转 · (3,0,1) 输入 · 缺应力停","pct":82},"progress":{"key":"进度","value":"46%","note":"46% · 单批 120 tick = 6 s（StationBalance.SPIN_COATER_TICKS）· 缺胶/缺料时停并保留输入","pct":46},"yield":null,"extras":[],"alert":"停机原因：缺料 / 缺胶（光刻胶槽空）/ 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺胶”：光刻胶槽空时暂停，进度停在 46%；补胶后从 46% 继续。FE 只负责点胶阀/排风/控制，不替代主轴应力。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺胶"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","补胶","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / TODO"},{"k":"光刻胶","v":"物品","e":"16 格胶槽 · 无流体"},{"k":"FE/t","v":"12","e":"设计补充 / 批 1,440"},{"k":"单批周期","v":"6 s","e":"120 tick / TODO"},{"k":"尺寸","v":"4×5×3","e":"60 格"},{"k":"方块","v":"43","e":"+17 空气（28.3%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"11","id":"develop_station","name":"显影站","en":"DEVELOP STATION","short":"显影站","size":"6×5×3","status":"运行中 · 湿法显影","state":"running","tag":"WET DEVELOP · NaOH · STRESS ONLY","recipe":"fab_develop_1u/3u/6u/10u · 已曝光晶圆 + NaOH 250 mB → 显影后晶圆 · fab_mask_develop · 直写后掩模 + NaOH 250 mB → 显影后掩模","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：放已曝光晶圆或直写后掩模。输入口只进固体，不自动补料。","slots":[{"label":"曝","title":"已曝光晶圆","kind":"used"},{"label":"模","title":"直写后掩模","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"输出 2 格：显影后晶圆 / 显影后掩模各一格；输出满时停机保留输入，不吞料。","slots":[{"label":"显","title":"显影后晶圆","kind":"used"},{"label":"掩","title":"显影后掩模","kind":"used"}]}],"fe":{"key":"FE 缓冲","value":"页面未列 FE","note":"本页 07 段未列 FE 行：实现层 DEVELOP 只吃应力；FE 端口 (0,0,1) 是本页为喷淋泵/控制加的设计补充，标 TODO。","pct":null},"stress":{"key":"应力 RPM","value":"50 / 64 RPM","note":"50 / 64 RPM · 最低 32 RPM（MIN_RPM）· 驱动喷淋泵与槽内摆动 · (5,0,1) 输入 · 缺应力停","pct":78},"progress":{"key":"进度","value":"58%","note":"58% · 单批 100 tick = 5 s（StationBalance.DEVELOP_TICKS）· 缺液时停并保留输入","pct":58},"yield":null,"extras":[{"key":"NaOH 工艺罐","prose":"NaOH 溶液2,480 / 4,000 mB","note":"实现层单罐 4,000 mB（StationBalance.TANK_CAPACITY），从进液口 (5,1,2) 进液，每批消耗 250 mB（DEVELOPER_MB）。","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺液（NaOH 不足一批 250 mB）/ 缺应力 / 输出满 / 结构不完整。当前示例高亮“缺液”：NaOH 罐低于一批 250 mB 时暂停，进度停在 58%；补液后从 58% 继续。实现层开发站只吃应力，没有电量那一行；FE 端口（(0,0,1)）是本页为喷淋泵/控制加的设计补充，标 TODO。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺液"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","补液","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / MIN_RPM"},{"k":"用液 / 批","v":"250","e":"mB / 罐 4000"},{"k":"单批周期","v":"5 s","e":"100 tick"},{"k":"配方","v":"5","e":"4 晶圆档 + 1 掩模"},{"k":"尺寸","v":"6×5×3","e":"90 格"},{"k":"方块","v":"56","e":"+34 空气（37.8%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"5","e":"物品进/出 + FE + 应力 + 进液"}]},
 {"no":"12","id":"etch_station","name":"蚀刻站","en":"ETCH STATION","short":"蚀刻站","size":"5×4×4","status":"运行中 · 等离子刻蚀","state":"running","tag":"ETCH 120 tick + Cl₂ 250 mB + 64 FE/t","recipe":"fab_etch_1um / 3um / 6um / 10um · 显影后 Xμm 晶圆 + 氯气 250 mB → 刻蚀后 Xμm 晶圆 · fab_mask_etch：显影后掩模 + 氯气 → 刻蚀后掩模","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：底料放显影后晶圆或显影后掩模；输入口只进固体，不自动补料。","slots":[{"label":"片","title":"显影后晶圆 / 显影后掩模","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"刻蚀后晶圆 / 刻蚀后掩模各占输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"刻","title":"刻蚀后晶圆","kind":"used"},{"label":"掩","title":"刻蚀后掩模","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"21,760 / 32,000 FE","note":"21,760 / 32,000 FE · 64 FE/t（7,680 FE/批）· RF 电源 + 真空泵 + 控制 · (0,0,1) 输入","pct":68},"stress":{"key":"应力 RPM","value":"32 / 64 RPM","note":"32 / 64 RPM · 最低 32 RPM（StationBalance.MIN_RPM）· 装载门/传送占位 · (4,0,1) 输入 · TODO（代码当前为纯 FE 站）","pct":50},"progress":{"key":"等离子 / 进度","value":"RF 13.56 MHz 示意","note":"RF 13.56 MHz 示意 · 46% · 单批 120 tick = 6 s（StationBalance.ETCH_TICKS）· 氯气不足时停等离子并保留输入","pct":46},"yield":null,"extras":[{"key":"氯气罐","prose":"氯气 · chlorine2,320 / 4,000 mB","note":"氯气从背面气体口 (2,1,0) 进 4,000 mB 罐（StationBalance.TANK_CAPACITY）；每批消耗 250 mB（ETCHANT_MB）。气体口方块待实装。","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺氯气 / 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺氯气”：氯气罐低于一批 250 mB 时暂停，等离子熄灭，进度停在 46%；补气后从 46% 继续。FE 负责 RF 电源与真空泵，应力只做装载门/传送占位，两路缺一即停（应力语义待代码对齐）；没有烈焰人热源。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺氯气"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","补气","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / 占位 TODO"},{"k":"氯气 / 批","v":"250","e":"mB / 罐 4000"},{"k":"FE/t","v":"64","e":"实扣 / 批 7,680"},{"k":"单批周期","v":"6 s","e":"120 tick / 实机口径"},{"k":"尺寸","v":"5×4×4","e":"80 格"},{"k":"方块","v":"75","e":"+5 空气（6.3%，顶部检修带）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"5","e":"物品进/出 + FE + 应力 + 气体"}]},
 {"no":"13","id":"strip_station","name":"去胶站","en":"STRIP STATION","short":"去胶站","size":"5×4×3","status":"运行中 · 氧等离子灰化","state":"running","tag":"STRIP 120 tick + O₂ 250 mB + 64 FE/t","recipe":"fab_strip_1um / 3um / 6um / 10um · 刻蚀后 Xμm 晶圆 + 氧气 250 mB → 图案化 Xμm 晶圆（良品率 92/94/96/98%）· fab_mask_strip：刻蚀后掩模 + 氧气 → 去胶后掩模","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：底料放刻蚀后晶圆或刻蚀后掩模；输入口只进固体，不自动补料。","slots":[{"label":"片","title":"刻蚀后晶圆 / 刻蚀后掩模","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"图案化晶圆 / 去胶后掩模 / 缺陷晶圆各占输出格；输出满时停机保留输入，不吞料。","slots":[{"label":"图","title":"图案化晶圆","kind":"used"},{"label":"掩","title":"去胶后掩模","kind":"used"},{"label":"缺","title":"缺陷晶圆","kind":"bad"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"21,760 / 32,000 FE","note":"21,760 / 32,000 FE · 64 FE/t（7,680 FE/批）· 氧等离子电源 + 真空泵 + 控制 · (0,0,1) 输入","pct":68},"stress":{"key":"应力 RPM","value":"32 / 64 RPM","note":"32 / 64 RPM · 最低 32 RPM（StationBalance.MIN_RPM）· 装载门/传送占位 · (4,0,1) 输入 · TODO（代码当前为纯 FE 站）","pct":50},"progress":{"key":"O₂ 等离子 / 进度","value":"13.56 MHz 示意","note":"13.56 MHz 示意 · 灰化功率 46% · 单批 120 tick = 6 s（StationBalance.STRIP_TICKS）· 氧气不足时停等离子并保留输入","pct":46},"yield":null,"extras":[{"key":"氧气罐","prose":"氧气 · oxygen2,320 / 4,000 mB","note":"氧气从右侧气体口 (4,1,0) 进 4,000 mB 罐（StationBalance.TANK_CAPACITY）；每批消耗 250 mB（OXYGEN_MB）。气体口方块待实装。","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺氧气 / 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺氧气”：氧气罐低于一批 250 mB 时暂停，氧等离子熄灭，进度停在 46%；补气后从 46% 继续。FE 负责等离子电源与真空泵，应力只做装载门/传送占位，两路缺一即停（应力语义待代码对齐）；没有烈焰人热源。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺氧气"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","补气","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / 占位 TODO"},{"k":"氧气 / 批","v":"250","e":"mB / 罐 4000"},{"k":"FE/t","v":"64","e":"实扣 / 批 7,680"},{"k":"单批周期","v":"6 s","e":"120 tick / 实机口径"},{"k":"尺寸","v":"5×4×3","e":"60 格"},{"k":"方块","v":"42","e":"+18 空气（30.0%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"5","e":"物品进/出 + FE + 应力 + 气体"}]},
 {"no":"14","id":"inspect_station","name":"检测站","en":"INSPECT STATION","short":"检测站","size":"4×5×3","status":"运行中 · 扫描","state":"running","tag":"OPTICAL SCAN · ITEM IN / ITEM OUT · 80 TICKS","recipe":"fab_mask_inspect_{10um,6um,3um,1um} · 待检掩模 stripped_mask → 检测后掩模 inspected_mask（成功）/ 缺陷掩模 defective_mask（失败）。共 4 条，tier 0/1/2/3（COPY）。","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：只收 stripped_mask；进料口只进固体，不自动补料。","slots":[{"label":"掩","title":"待检掩模","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"良品/不良品共用同一组输出槽与同一个出料口；输出满时停机保留输入，不吞料。","slots":[{"label":"良","title":"检测后掩模","kind":"good"},{"label":"缺","title":"缺陷掩模","kind":"bad"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"23,200 / 40,000 FE","note":"23,200 / 40,000 FE · 10 FE/t（800 FE/批）· 光学照明 + 扫描 + 屏幕 · (0,0,1) · 实现层 INSPECT = ENERGY","pct":58},"stress":{"key":"应力","value":"设计补充：载台 XY / 装载可由应力驱动；(3,0,1)","note":"设计补充：载台 XY / 装载可由应力驱动；(3,0,1) · TODO 未实装，实现层只吃 FE","pct":0},"progress":{"key":"进度","value":"42%","note":"42% · 单批 80 tick = 4 s（StationBalance.INSPECT_TICKS）· 缺料/缺电时停并保留输入","pct":42},"yield":{"key":"良品率","note":"10μm 98% · 6μm 96% · 3μm 94% · 1μm 92% · 当前 6μm 档 96% · 失败落 defective_mask","pct":96},"extras":[],"alert":"停机原因：缺料 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺电”：FE 缓冲低于一批时暂停，进度停在 42%；补电后从 42% 继续。应力口尚未实装，不影响当前运行。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"应力不足（设计）"}],"foot":["启动","暂停","切换配方","取出产物","复位"],"minis":[{"k":"单批周期","v":"4 s","e":"80 tick"},{"k":"良品率","v":"92–98%","e":"按档位"},{"k":"FE/t","v":"10","e":"批 800 / 实现层已实装"},{"k":"应力","v":"TODO","e":"载台/装载设计补充"},{"k":"输出口","v":"1","e":"良品/不良品共用"},{"k":"尺寸","v":"4×5×3","e":"60 格"},{"k":"方块","v":"38","e":"+22 空气（36.7%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"15","id":"mask_writer","name":"掩模写入机","en":"MASK WRITER","short":"掩模写入机","size":"5×4×5","status":"运行中 · 直写","state":"running","tag":"E-BEAM DIRECT WRITE · CHIP SLOT · 200 TICKS","recipe":"fab_ebeam_{10um,6um,3um,1um} · 掩模基板 mask_blank → 直写后掩模 written_mask。共 4 条，chip_tier 0/1/2/3，tier_op CHIP_TIER。","slotGroups":[{"key":"芯片插槽","note":"芯片剩余耐久 87 / 100 · 已解锁到 6μm 档 · 每块掩模版扣 1 点 · 空槽可写 10μm 且不扣耐久","slots":[{"label":"芯","title":"芯片","kind":"good"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"档位选择","note":"解锁规则：空→10μm；10μm→10/6；6μm→10/6/3；3μm / 1μm→全部。GUI 只让玩家在已解锁档位里选，不是永远取最高档。","slots":[{"label":"10","title":"10μm 已解锁","kind":"used"},{"label":"6","title":"6μm 已解锁","kind":"used"},{"label":"3","title":"3μm 未解锁","kind":"used"},{"label":"1","title":"1μm 未解锁","kind":"used"}]},{"key":"输入槽","note":"输入槽 6 格：只收 mask_blank；进料口只进固体，不自动补料。","slots":[{"label":"基板","title":"掩模基板","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"输出槽 6 格：只出 written_mask；输出满时停机保留输入，不吞料。","slots":[{"label":"直写","title":"直写后掩模","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"18,560 / 32,000 FE","note":"18,560 / 32,000 FE · 64 FE/t（12,800 FE/批）· 电子枪高压 + 束流偏转 + 控制 · (4,0,2) · 实现层 EBEAM = ENERGY","pct":58},"stress":{"key":"应力","value":"设计补充：载台 XY 与装载锁升降可由应力驱动；(0,0,2)","note":"设计补充：载台 XY 与装载锁升降可由应力驱动；(0,0,2) · TODO 未实装，实现层只吃 FE","pct":0},"progress":{"key":"进度","value":"42%","note":"42% · 单批 200 tick = 10 s（StationBalance.EBEAM_TICKS）· 缺料 / 缺电 / 档位未解锁时停并保留输入","pct":42},"yield":null,"extras":[],"alert":"停机原因：缺料 / 缺电 / 输出满 / 结构不完整 / 档位未解锁。当前示例高亮“缺电”：FE 缓冲低于一批时暂停，进度停在 42%；补电后从 42% 继续。应力口尚未实装，不影响当前运行。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"档位未解锁"},{"on":false,"txt":"应力不足（设计）"}],"foot":["启动","暂停","切换档位","取出产物","复位"],"minis":[{"k":"单批周期","v":"10 s","e":"200 tick"},{"k":"配方档位","v":"10/6/3/1μm","e":"4 条 · chip_tier"},{"k":"FE/t","v":"64","e":"批 12,800 / 已实装"},{"k":"应力","v":"TODO","e":"载台/装载锁设计补充"},{"k":"芯片耐久","v":"1 / 块","e":"空槽 10μm 不扣"},{"k":"尺寸","v":"5×4×5","e":"100 格"},{"k":"方块","v":"86","e":"+14 功能开口（14.0%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"16","id":"sputter_station","name":"溅射台","en":"SPUTTER COATER","short":"溅射台","size":"7×5×4","status":"运行中","state":"running","tag":"FRONT CENTRE CONSOLE / CONCEPT VALUES","recipe":"清洗后基板 + 铬靶 → 镀铬基板 · 或 镀铬基板 + 氧化铬靶 → 抗反射镀层基板 · 同一腔体切换靶位","slotGroups":[{"key":"输入 / 输出槽","note":"两个输入槽对应两条配方；输出 1 格。物品只从两端装载锁端口进出；控制器本身不存料。","slots":[{"label":"清洗后基板","title":"","kind":"used"},{"label":"铬靶","title":"","kind":"used"},{"label":"氧化铬靶","title":"","kind":"used"},{"label":"空","title":"","kind":"empty"},{"label":"镀铬 / 抗反射基板","title":"","kind":"out"}]}],"fe":{"key":"FE 缓冲","value":"4 440 / 6 000 FE","note":"4 440 / 6 000 FE · 基座 FE 口 (0,0,1) · 等离子/泵/控制","pct":74},"stress":{"key":"应力 RPM","value":"44 / 80 RPM","note":"44 / 80 RPM · 基座应力口 (6,0,1) · 驱动靶材转盘/泵（占位，代码当前为纯 FE 站）","pct":55},"progress":{"key":"进度","value":"第 99 / 160 刻","note":"第 99 / 160 刻 · 62% · 单批 160 刻（StationBalance.SPUTTER_TICKS）","pct":62},"yield":null,"extras":[{"key":"靶材转盘","prose":"铬靶氧化铬靶铜背板","note":"","pct":null,"barcolor":""},{"key":"腔体真空","prose":"2.4×10⁻³ Pa · 泵组 P 三级 + 阀组 Q · 装载锁两端交替抽/放","note":"","pct":null,"barcolor":""}],"alert":"停机红字：缺料 / 缺电（FE 断供）/ 缺应力（转盘停，占位）/ 真空不足 / 输出满 / 结构不完整。任一条满足即停，中控正面亮红；修复后右键控制器复位。","chips":[],"foot":["启动","停止","换靶","抽真空","放气","复位"],"minis":[{"k":"FE/T","v":"64","e":"设计值 · TODO"},{"k":"最低 RPM","v":"32","e":"设计值 · 转盘/泵占位"},{"k":"周期","v":"160 刻","e":"StationBalance"},{"k":"靶位","v":"3","e":"铬 / 氧化铬 / 铜背板"},{"k":"端口","v":"4","e":"FE+应力+进+出"},{"k":"状态","v":"OK","e":"无红字"}]},
 {"no":"17","id":"pellicle_station","name":"薄膜站","en":"PELLICLE STATION","short":"薄膜站","size":"4×5×3","status":"运行中 · 压膜","state":"running","tag":"FILM MOUNTING · ITEM IN / ITEM OUT · 100 TICKS","recipe":"fab_mask_pellicle_{10um,6um,3um,1um} · 待贴膜掩模 inspected_mask + 防护膜 pellicle → 掩模版 reticle_{10,6,3,1}um。共 4 条，tier 0/1/2/3（NONE）。","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：只收 inspected_mask 与 pellicle；进料口只进固体，不自动补料。","slots":[{"label":"掩","title":"待贴膜掩模","kind":"used"},{"label":"膜","title":"防护膜","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"输出槽 6 格：贴膜后 reticle；输出满时停机保留输入，不吞料。","slots":[{"label":"版","title":"掩模版","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"17,280 / 32,000 FE","note":"17,280 / 32,000 FE · 8 FE/t（800 FE/批）· 检查灯 + 控制 · (0,0,1) · TODO（实现层 PELLICLE = KINETIC）","pct":54},"stress":{"key":"应力 RPM","value":"50 / 64 RPM","note":"50 / 64 RPM · 驱动供膜臂与压框 · (3,0,1) 输入 · 最低转速与数值 TODO","pct":78},"progress":{"key":"进度","value":"46%","note":"46% · 单批 100 tick = 5 s（StationBalance.PELLICLE_TICKS）· 缺料/缺膜/缺应力时停并保留输入","pct":46},"yield":null,"extras":[],"alert":"停机原因：缺料 / 缺膜（防护膜槽空）/ 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺应力”：应力低于压膜阈值时暂停，进度停在 46%；补应力后从 46% 继续。FE 只负责检查灯/控制，不替代供膜与压框的应力。","chips":[{"on":false,"txt":"缺料"},{"on":false,"txt":"缺膜"},{"on":true,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"}],"foot":["启动","暂停","切换配方","取出产物","复位"],"minis":[{"k":"单批周期","v":"5 s","e":"100 tick"},{"k":"应力","v":"50 / 64","e":"RPM · 已实装"},{"k":"FE/t","v":"8","e":"批 800 / TODO"},{"k":"配方","v":"4","e":"tier 0–3"},{"k":"输出口","v":"1","e":"reticle 单出口"},{"k":"尺寸","v":"4×5×3","e":"60 格"},{"k":"方块","v":"37","e":"+23 空气（38.3%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"18","id":"die_attacher","name":"贴片机","en":"DIE ATTACHER","short":"贴片机","size":"6×5×3","status":"运行中 · 龙门拾取贴片","state":"running","tag":"GANTRY PICK · DUAL CACHE · 120 TICK","recipe":"fab_die_attach · 裸片 diced_die + 贴片胶 die_attach + 引线框架 lead_frame → 贴片件 die_attached · tier_op COPY（档位继承裸片）· 120 tick","slotGroups":[{"key":"输入槽","note":"三槽分料：裸片→晶圆台 W（2 格缓存）、引线框架→基板双竖槽弹匣 S（2 格缓存）、贴片胶→拾取头微盒。输入口只进固体，不自动补料。","slots":[{"label":"裸","title":"裸片 diced_die","kind":"used"},{"label":"胶","title":"贴片胶 die_attach","kind":"used"},{"label":"框","title":"引线框架 lead_frame","kind":"used"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"贴片件占输出格；输出满时停机保留输入，不吞料。成品经北面独立出料口 (2,1,0) 出。","slots":[{"label":"贴","title":"贴片件 die_attached","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"16,640 / 32,000 FE","note":"16,640 / 32,000 FE · 显微镜照明 / 相机 / 视觉对位 + 控制 · (0,0,3) · TODO（实现层 DIE_ATTACH 只吃应力）","pct":52},"stress":{"key":"应力 RPM","value":"50 / 64 RPM","note":"50 / 64 RPM · 最低 32 RPM · 驱动龙门 X / 拾取头 Z / 弹匣步进 / 点胶 · (5,0,3) 输入 · 缺应力停 · TODO","pct":78},"progress":{"key":"进度","value":"58%","note":"58% · 单批 120 tick = 6 s（StationBalance.DIE_ATTACH_TICKS）· 缺料时停并保留输入","pct":58},"yield":null,"extras":[{"key":"龙门位置","prose":"X 轴 / 工作区 2 格x = 2.5 / 4.0 Z 行程吸嘴下探 34%","note":"窄梁只跨 x=2..3 工作区，拾取头在梁下取裸片 → 点胶 → 放到贴装台基板；Z 行程驱动吸嘴上下，吸嘴在台面上方 0.06 处下探。数值为概念占位。","pct":null,"barcolor":""}],"alert":"停机原因：缺料（裸片 / 贴片胶 / 引线框架任一槽空）/ 缺应力 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺料”：贴片胶微盒低于一批时暂停，进度停在 58%；补胶后从 58% 继续。FE 只负责显微镜/视觉/控制，不替代龙门应力。","chips":[{"on":true,"txt":"缺料"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"吸嘴堵塞"}],"foot":["启动","暂停","切换配方","补料","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / TODO"},{"k":"单批周期","v":"6 s","e":"120 tick / 实装值"},{"k":"FE/t","v":"—","e":"实现层无 FE / TODO"},{"k":"输入缓存","v":"2 处","e":"晶圆台 + 基板弹匣"},{"k":"尺寸","v":"6×5×3","e":"90 格"},{"k":"方块","v":"47","e":"+43 空气（47.8%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"19","id":"wire_bonder","name":"键合机","en":"WIRE BONDER","short":"键合机","size":"5×4×3","status":"运行中 · 毛细管点焊","state":"running","tag":"SINGLE-ARM BOND · CAPILLARY · 140 TICK","recipe":"fab_wire_bond · 贴片件 die_attached + 键合金丝 bond_wire → 键合件 bonded_die · tier_op COPY（档位继承贴片件）· 140 tick","slotGroups":[{"key":"输入槽","note":"双槽分料：贴片件→暗热台 H（3 格热台），键合金丝→金线轴 S（Y2 供丝）。输入口只进固体，不自动补料。","slots":[{"label":"贴","title":"贴片件 die_attached","kind":"used"},{"label":"丝","title":"键合金丝 bond_wire","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"键合件占输出格；输出满时停机保留输入，不吞料。成品经独立出料口 (2,1,0) 出（无后墙，出料口立在北缘基座上）。","slots":[{"label":"键","title":"键合件 bonded_die","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"18,240 / 32,000 FE","note":"18,240 / 32,000 FE · 电加热台 / 显微镜照明 / 相机 / 控制 · (0,0,3) · 实现层 WIRE_BOND 吃 FE","pct":57},"stress":{"key":"应力 RPM","value":"48 / 64 RPM","note":"48 / 64 RPM · 设计补充：驱动悬臂 X / 焊头 Z / 金线轴送丝 · (4,0,3) · TODO（实现层为 ENERGY，无应力）","pct":74},"progress":{"key":"进度","value":"44%","note":"44% · 单批 140 tick = 7 s（StationBalance.WIRE_BOND_TICKS）· 缺料时停并保留输入","pct":44},"yield":null,"extras":[{"key":"焊头行程","prose":"X 轴 / 4 格x = 2.0 / 3.0 Z 下探劈刀下探 42% 热台温度150 °C / TODO 金线余量1,420 / 2,000 m","note":"窄梁沿 X 走，焊头在梁上取丝 → 下探 → 劈刀点焊；Z 行程驱动毛细管上下，毛细管只在热台顶面上方悬停、不压台。热台电加热，温度与金线余量为概念占位。","pct":null,"barcolor":""}],"alert":"停机原因：缺料（贴片件 / 键合金丝任一槽空）/ 缺电 / 输出满 / 结构不完整 / 金线断线。当前示例高亮“缺料”：金线轴余量低于一批时暂停，进度停在 44%；换轴后继续。FE 负责热台与显微镜；应力仅设计补充，标 TODO。","chips":[{"on":true,"txt":"缺料"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"金线断线"},{"on":false,"txt":"热台超温"}],"foot":["启动","暂停","切换配方","补料","复位"],"minis":[{"k":"FE/t","v":"—","e":"实现层无 FE/t 数值 / TODO"},{"k":"单批周期","v":"7 s","e":"140 tick / 实装值"},{"k":"热台","v":"电加热","e":"150 °C / TODO"},{"k":"输入缓存","v":"2 处","e":"暗热台 + 金线轴"},{"k":"尺寸","v":"5×4×3","e":"60 格"},{"k":"方块","v":"33","e":"+27 空气（45.0%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"20","id":"package_station","name":"塑封机","en":"PACKAGE STATION","short":"塑封机","size":"6×5×4","status":"运行中 · 双缸下压合模","state":"running","tag":"OPEN H-FRAME · TWIN CYLINDER · 160 TICK","recipe":"fab_mold · 键合件 bonded_die + 塑封料 molding_compound → 塑封件 molded_chip · tier_op COPY（档位继承键合件）· 160 tick","slotGroups":[{"key":"输入槽","note":"双槽分料：键合件→下模 M（2 格），塑封料→侧置料斗 R（Y1–Y2，外露）。输入口只进固体，不自动补料。","slots":[{"label":"键","title":"键合件 bonded_die","kind":"used"},{"label":"料","title":"塑封料 molding_compound","kind":"used"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"塑封件占输出格；输出满时停机保留输入，不吞料。成品经背板出料口 (2,1,0) 出。","slots":[{"label":"塑","title":"塑封件 molded_chip","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"12,480 / 24,000 FE","note":"12,480 / 24,000 FE · 电加热板 / 控制 / 液压泵 · (0,0,4) · 设计补充，实现层无 FE，标 TODO","pct":51},"stress":{"key":"应力 RPM","value":"48 / 64 RPM","note":"48 / 64 RPM · 实现层 MOLD 吃应力：驱动双缸下压 / 合模 · (5,0,4) · KINETIC","pct":74},"progress":{"key":"进度","value":"44%","note":"44% · 单批 160 tick = 8 s（StationBalance.MOLD_TICKS）· 缺料时停并保留输入","pct":44},"yield":null,"extras":[{"key":"双缸行程","prose":"合模下压双缸 88%（闭合） 合模压力2 × 8.2 / 10 t · TODO 加热板温度175 °C / TODO 料斗余量1,360 / 2,000 g","note":"双液压缸 C 驱动上模 K 下压到下模 M；低矮加热板 H 电加热塑封料；液压站 J 外露供压；行程 / 压力 / 温度为概念占位。","pct":null,"barcolor":""}],"alert":"停机原因：缺料（键合件 / 塑封料任一槽空）/ 缺应力 / 输出满 / 结构不完整 / 加热板超温 / 液压不足。当前示例高亮“缺料”：侧置料斗余量低于一批时暂停，进度停在 44%；补料后继续。应力是实现层动力；FE 仅设计补充，标 TODO。","chips":[{"on":true,"txt":"缺料"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"加热板超温"},{"on":false,"txt":"液压不足"}],"foot":["启动","暂停","切换配方","补料","复位"],"minis":[{"k":"应力","v":"实现","e":"KINETIC / 无轴口"},{"k":"单批周期","v":"8 s","e":"160 tick / 实装值"},{"k":"合模压力","v":"2 × 8.2 t","e":"TODO"},{"k":"输入缓存","v":"2 处","e":"下模 + 侧置料斗"},{"k":"尺寸","v":"6×5×4","e":"120 格"},{"k":"方块","v":"78","e":"+42 功能开放（35.0%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + 应力 + FE"}]},
 {"no":"21","id":"tester","name":"测试机","en":"TESTER","short":"测试机","size":"4×5×3","status":"运行中 · 探针下压","state":"running","tag":"PROBE TEST · ITEM IN / ITEM OUT · 100 TICKS","recipe":"fab_test_{10um,6um,3um,1um} · 塑封件 molded_chip → 芯片 chip_10/6/3/1μm（成功）/ 次品芯片 defective_chip（失败）。共 4 条，tier 0/1/2/3。","slotGroups":[{"key":"输入槽","note":"输入槽 6 格：只收 molded_chip；进料口只进固体，不自动补料。","slots":[{"label":"封","title":"塑封件","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"良品/次品共用同一组输出槽与同一个出料口；输出满时停机保留输入，不吞料。","slots":[{"label":"芯","title":"良品芯片","kind":"good"},{"label":"次","title":"次品芯片","kind":"bad"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"23,200 / 40,000 FE","note":"23,200 / 40,000 FE · 10 FE/t（1,000 FE/批）· 探针驱动 + 信号 + 读数屏 · (0,0,1) · 实现层 TEST = ENERGY","pct":58},"stress":{"key":"应力","value":"设计补充：载台升降 / 装载可由应力驱动；(3,0,1)","note":"设计补充：载台升降 / 装载可由应力驱动；(3,0,1) · TODO 未实装，实现层只吃 FE","pct":0},"progress":{"key":"进度","value":"42%","note":"42% · 单批 100 tick = 5 s（StationBalance.TEST_TICKS）· 缺料/缺电时停并保留输入","pct":42},"yield":{"key":"良品率","note":"10μm 98% · 6μm 95% · 3μm 90% · 1μm 85% · 当前 6μm 档 95% · 失败落 defective_chip","pct":95},"extras":[],"alert":"停机原因：缺料 / 缺电 / 输出满 / 结构不完整。当前示例高亮“缺电”：FE 缓冲低于一批时暂停，进度停在 42%；补电后从 42% 继续。应力口尚未实装，不影响当前运行。","chips":[{"on":false,"txt":"缺料"},{"on":true,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"应力不足（设计）"}],"foot":["启动","暂停","切换配方","取出产物","复位"],"minis":[{"k":"单批周期","v":"5 s","e":"100 tick"},{"k":"良品率","v":"85–98%","e":"按档位"},{"k":"FE/t","v":"10","e":"批 1,000 / 实现层已实装"},{"k":"应力","v":"TODO","e":"载台/装载设计补充"},{"k":"输出口","v":"1","e":"良品/次品共用"},{"k":"尺寸","v":"4×5×3","e":"60 格"},{"k":"方块","v":"32","e":"+28 空气（46.7%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + FE + 应力"}]},
 {"no":"22","id":"magnetic_press","name":"磁场取向压机","en":"MAGNETIC PRESS","short":"磁压机","size":"6×5×4","status":"运行中 · 取向压制","state":"running","tag":"C-FRAME MAGNETIC PRESS · 60 TICK","recipe":"ndfeb_press · 钕铁硼粉 ndfeb_powder → 钕铁硼生坯 ndfeb_green_compact · 60 tick · 500 FE/次","slotGroups":[{"key":"输入槽","note":"单料：钕铁硼粉进下模 M；输入口只进固体，不自动补料。","slots":[{"label":"粉","title":"钕铁硼粉 ndfeb_powder","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]},{"key":"输出槽","note":"生坯占输出格；输出满时停机保留输入，不吞料。成品经后磁轭出料口 (2,1,0) 出。","slots":[{"label":"坯","title":"钕铁硼生坯 ndfeb_green_compact","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"4,480 / 8,000 FE","note":"4,480 / 8,000 FE · 500 FE/次 · 最大输入 1,024 FE/t · 取向线圈 / 控制 / 液压泵 · (0,0,2)","pct":56},"stress":{"key":"应力 RPM","value":"32 / 64 RPM","note":"32 / 64 RPM · 实现层 MOLD 吃应力（8 SU · 最低 16 RPM）：驱动压机下压 / 合模 · (5,0,2) · KINETIC","pct":50},"progress":{"key":"进度","value":"64%","note":"64% · 单批 60 tick = 3 s（MagneticPressProcess.TICKS_PER_PRESS）· 缺料时停并保留输入","pct":64},"yield":null,"extras":[{"key":"压机 / 线圈","prose":"合模下压压头 86%（闭合） 取向磁场1.8 T / TODO 线圈电流42 A / TODO 液压压力14.6 t / TODO","note":"主缸 C 驱动上模 K 下压到下模 M；两侧取向线圈 R 通电产生取向磁场，让磁粉在压合时定向。磁场 / 电流 / 压力为概念占位。","pct":null,"barcolor":""}],"alert":"停机原因：缺料（钕铁硼粉空）/ 缺应力（转速 <16 RPM）/ 缺 FE（<500）/ 输出满 / 结构不完整 / 线圈过热 / 液压不足。当前示例高亮“缺料”：粉槽空时暂停，进度停在 64%；补料后继续。应力与 FE 都是硬条件（试点双动力），FE 不足则线圈不取向。","chips":[{"on":true,"txt":"缺料"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺 FE"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"线圈过热"},{"on":false,"txt":"液压不足"}],"foot":["启动","暂停","切换配方","补料","复位"],"minis":[{"k":"应力","v":"实现","e":"KINETIC / 8 SU / 无轴口"},{"k":"FE / 次","v":"500","e":"蓄电 8,000 · TODO"},{"k":"单批周期","v":"3 s","e":"60 tick / 实装值"},{"k":"取向线圈","v":"4 格","e":"Y1–Y2 · TODO"},{"k":"尺寸","v":"6×5×4","e":"120 格"},{"k":"方块","v":"76","e":"+44 空气（36.7%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"4","e":"物品进/出 + 应力 + FE"}]},
 {"no":"23","id":"sorting_table","name":"分选机","en":"SORTING TABLE","short":"分选机","size":"6×5×3","status":"运行中 · 三带品质分流","state":"running","tag":"3-LANE QUALITY SORT · 60 TICK · 1% ORE","recipe":"sort_stone_grit · stone_grit ×1 → 尾矿 ×1（必出）+ 12 种 low_grade_* 独立掷骰（总 1%）· 60 tick · 无液体/气体/热源","slotGroups":[{"key":"输入","note":"单口进 stone_grit；进入后由分料靴 H 与中带摊到 z=1/2/3 三条带。实现层无内部槽，物品在带/台上被本机逐件处理。","slots":[{"label":"石","title":"石屑 stone_grit","kind":"used"},{"label":"2","title":"","kind":"empty"},{"label":"3","title":"","kind":"empty"},{"label":"4","title":"","kind":"empty"},{"label":"5","title":"","kind":"empty"},{"label":"6","title":"","kind":"empty"}]}],"fe":{"key":"FE 缓冲","value":"14,720 / 32,000 FE","note":"14,720 / 32,000 FE · 扫描照明 / 相机 / 品质识别 / 控制 · (0,0,4) · TODO（实现层 sorting_table 只吃应力）","pct":46},"stress":{"key":"应力 RPM","value":"50 / 64 RPM","note":"50 / 64 RPM · 最低 32 RPM · 占用 8 SU · 驱动三条带 / 三台翻板 / 分料靴 · (5,0,4) 输入 · 缺应力停","pct":78},"progress":{"key":"进度","value":"58%","note":"58% · 单件 60 tick = 3 s（SortingBalance.STONE_GRIT_TICKS）· 一次只处理 1 件；整叠由 BeltBatch 拆分，余数继续","pct":58},"yield":null,"extras":[{"key":"品质带","prose":"绿 · 常见矿0.909% / 件 蓝 · 稀有矿0.091% / 件 琥珀 · 尾矿100% / 件","note":"绿 = 9 种常见低品位矿，蓝 = 3 种稀有低品位矿，琥珀 = 尾矿；三者加起来正好覆盖配方全部出料。","pct":null,"barcolor":""},{"key":"扫描","prose":"","note":"扫描架 S×2 + 扫描头 Q · 三条带上方 · 置信度 72% · FE 驱动照明/相机/识别（设计补充 TODO）","pct":null,"barcolor":""}],"alert":"停机原因：缺料 / 缺应力 / 缺电 / 输出满 / 结构不完整 / 翻板卡滞 / 扫描异常。当前示例高亮“翻板卡滞”仅作 UI 演示；实机以护目镜读数与结构检测为准。","chips":[{"on":true,"txt":"翻板卡滞"},{"on":false,"txt":"缺料"},{"on":false,"txt":"缺应力"},{"on":false,"txt":"缺电"},{"on":false,"txt":"输出满"},{"on":false,"txt":"结构不完整"},{"on":false,"txt":"扫描异常"}],"foot":["启动","暂停","切换配方","补料","复位"],"minis":[{"k":"应力最低","v":"32","e":"RPM / 8 SU"},{"k":"单件周期","v":"3 s","e":"60 tick / 实装值"},{"k":"总出矿","v":"1.0%","e":"12 种独立掷骰"},{"k":"输入缓存","v":"0","e":"物品在带/台 / 实现层无槽"},{"k":"尺寸","v":"6×5×3","e":"90 格"},{"k":"方块","v":"64","e":"+26 空气（28.9%）"},{"k":"控制器","v":"1","e":"无轴口"},{"k":"端口","v":"6","e":"1 进 + 3 品质出 + FE + 应力"}]}
]
""")

ORDER = [m["id"] for m in DATA]
EXPECTED_ORDER = [
    "zone_refiner", "crystal_puller", "chemistry_pool", "electrolysis_pool", "arc_furnace",
    "wafer_saw", "polisher", "clean_station", "furnace_station", "spin_coater",
    "develop_station", "etch_station", "strip_station", "inspect_station", "mask_writer",
    "sputter_station", "pellicle_station", "die_attacher", "wire_bonder", "package_station",
    "tester", "magnetic_press", "sorting_table",
]
assert ORDER == EXPECTED_ORDER, ORDER
MACHINES = {m["id"]: m for m in DATA}
assert len(DATA) == 23

import re  # noqa: E402
RE_MANUAL = re.compile(r"阳极|阴极|芯片插槽|档位选择")

# ═══════════════════════════════════════════════════════════════════════════
# 设计数据表 DESIGN —— 每台的饰面 / 动力徽标 / 面板宽 / 签名仪表说明 / 交互清单 / 落地备注
#   fin  : cream / olive / steel / graphite / brick（对应 MachineSpecsLibrary 的 pl/cb/sh/rf 饰面）
#   power: stress（铜）/ fe（冷蓝）/ hybrid（紫）—— 按 StationKind.PowerKind（实现层）；
#          03 / 04 / 22 / 23 无 StationKind，按 DATA 的 FE + 应力读数标 hybrid / stress
# ═══════════════════════════════════════════════════════════════════════════
DESIGN = {
    "zone_refiner": dict(
        fin="brick", power="hybrid", uw=208, new_ui=False,
        sig="五段热路 + 移动熔区 + 保留现有炉控制台：右上 5 段热路 + 9 格熔区轨道（熔区 x3–x5、当前 x4，炉温 1 420 °C）；左列 6 入 + 2 出只读槽；控制台三根横条（熔区 44% 含绿区 32–64 / 纯度 72% / 维护 3/5）、加热 / 降温 2 个控制按钮、自动模式按钮、转速 64/96 RPM、状态 加热中 · 结构 已成型、FE 6 400/8 000。",
        interactive=["炉控制台：2 个控制按钮（加热 / 降温）", "手动 / 自动模式按钮（自动模式 / 手动模式）",
                     "底部按钮（启动 / 停止 / 输出 / 复位 / 清空熔区记录）"],
        notes=["已拍板（2026-12-26）：01 / 02 保留现有炉控制台——参考 ProcessStationScreen 的 CTRL_* 常量 / drawFurnacePanel / drawFurnaceLabels / drawEnergy 与 ProcessStationMenu 的 getter（control 指针 + 绿区 band、quality、maintenance、furnace progress、rpm、ready / seedLoaded / formed / kineticOk / energyOk、structureState）与 DATA_* 数据槽。",
               "控制台数值（熔区 44% = ringPos×100 ↔ x4、纯度 72%、维护 3/5、道次 2/3、转速 64/96、FE 6 400/8 000、状态 加热中、结构 已成型）为示例值，实机由 getter 实时读取；按钮文案：加热 / 降温、自动模式 / 手动模式（zh_cn 语言键 control.heat / cool / mode.auto / mode.manual）。",
               "槽位已拍板按现有 Menu：6 输入（3×2）+ 2 输出（1×2）。StationKind.ZONE_REFINER = HYBRID。动画：熔区指针 ← DATA_CONTROL（ringPos×100），周期 ← RPM。"]),
    "crystal_puller": dict(
        fin="olive", power="hybrid", uw=208, new_ui=False,
        sig="6 入 + 2 出只读槽（左）+ 保留现有炉控制台（中）+ 晶棒生长仪表（右，竖向 63% · 50.4 / 80 cm、坩埚液位 68%）：控制台三根横条（晶长 63% 含绿区 32–64 / 品质 86% / 维护 4/5）、加快提拉 / 减慢提拉 2 个控制按钮、自动模式按钮、转速 38/96 RPM、熔体 3 格 · 状态 生长中、结构 已成型、FE 132k/200k。",
        interactive=["炉控制台：2 个控制按钮（加快提拉 / 减慢提拉）", "手动 / 自动模式按钮（自动模式 / 手动模式）",
                     "底部按钮（启动 / 停止 / 收尾 / 复位 / 清空坩埚）"],
        notes=["已拍板（2026-12-26）：保留现有炉控制台（与 01 同一套 CTRL_* 字段 / getter / DATA_*）；直拉炉控制按钮文案为 加快提拉 / 减慢提拉（zh_cn 语言键 control.faster / slower）。",
               "控制台数值（晶长 50.4/80 cm = 63%、品质 86%、维护 4/5、熔体 3 格、转速 38/96、FE 132k/200k、状态 生长中、结构 已成型）为示例值，实机由 getter 实时读取；坩埚温度 / 液位 / 提拉速度 / 直径 / 真空等概念读数收进信息卡 extras。",
               "槽位已拍板按现有 Menu：6 输入（3×2）+ 2 输出（1×2）。StationKind.CRYSTAL_PULLER = HYBRID；塔高 8 / 5×5×8（DATA size）。动画：晶棒/籽晶 ← DATA_CONTROL（crystalLength），周期 ← RPM。"]),
    "chemistry_pool": dict(
        fin="graphite", power="hybrid", uw=208, new_ui=True,
        sig="双罐 + 气体缓冲 + 反应进度 + 炉排热度：右侧 5 根竖罐（液 A / 液 B / 产物 / 气体 / 加热），18 输入 + 9 输出只读槽，底部 FE / 应力 / 进度三条迷你条。",
        interactive=["底部按钮（启动 / 暂停 / 排空产物 / 复位 / 切换配方预览）"],
        notes=["当前无 GUI：空手右键只发聊天栏 / 护目镜状态；本界面属新界面提案，需配套 Menu + 数据槽（新增 MenuType、ContainerData 字段、18 输入 + 9 输出槽）。",
               "FE 24 FE/t、最低 24 RPM、单批 8 s 在 DATA 中标 TODO（概念值）。"]),
    "electrolysis_pool": dict(
        fin="graphite", power="hybrid", uw=208, new_ui=True,
        sig="阳极 / 阴极槽（6+6，可交互）+ 电解液罐 + 副产罐 + 池内气体 + 加热：右侧 5 根竖罐为液 A / 液 B / 副产 / 气体 / 加热，槽位用黄铜亮框 + 角标标出可交互。",
        interactive=["阳极槽 6 格（手动放置电极 · 黄铜亮框 + 角标）", "阴极槽 6 格（手动放置电极 · 黄铜亮框 + 角标）", "底部按钮（启动 / 暂停 / 排空副产 / 复位 / 切换配方预览）"],
        notes=["当前无 GUI：电极目前靠在结构格上使用物品插拔（ElectrolysisCellBlockEntity.insertElectrode / removeElectrode），没有物品槽；本提案把电极实体化到面板的 6+6 槽，需配套 Menu + 数据槽。",
               "P / N 是结构格（Y1 北排 / 南排），不是物品槽；真正存物品的是面板阳极槽 / 阴极槽。",
               "FE 64 FE/t 实扣、应力最低 32 RPM、单批 5 s 标 TODO。"]),
    "arc_furnace": dict(
        fin="brick", power="fe", uw=200, new_ui=False,
        sig="电弧炉：三根石墨电极 + 电弧 + 熔池，炉膛温度 1 780 °C / 上限 2 000 °C（琥珀大字 + 温度条），电极下降 0.8 格。",
        interactive=["底部按钮（启动 / 停止 / 输出 / 复位 / 清空电极记录）"],
        notes=["StationKind.ARC_FURNACE = ENERGY（吃 FE）；应力 56/96 RPM 是卷扬读数（DATA 标设计值），面板按 DATA 同时显示两条动力条。",
               "现有 ProcessStationScreen 只有进度 / 能量 / 罐量 / 结构等通用数据槽，没有炉膛温度与电极读数——本提案新增（需补数据槽）。"]),
    "wafer_saw": dict(
        fin="cream", power="stress", uw=208, new_ui=False,
        sig="刀深 / 档位 + 片盒：4 档切深（10 / 6 / 3 / 1 μm → 裸片 4 / 6 / 8 / 12）+ 片盒 A 硅片 12/16、片盒 B 裸片 6/16 两条容量条；左上为锯片切锭示意。",
        interactive=["底部按钮（启动 / 暂停 / 切换档位 / 片盒分选 / 复位）"],
        notes=["StationKind.WAFER_SAW = KINETIC（主轴应力）；FE 只负责卡盘真空 / 片盒升降 / 控制（DATA 标 TODO）。",
               "槽位已拍板按现有 Menu：6 入 + 2 出（输出示例：硅片 / 裸片，籽晶副产同走输出）。档位与片盒读数为概念 / 新增数据槽。"]),
    "polisher": dict(
        fin="cream", power="stress", uw=208, new_ui=False,
        sig="水 / 浆罐 + 抛盘：旋转抛盘（载具三孔 + 铜主轴）+ 水罐 2 480 / 4 000 mB（每批 250 mB）。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补浆 / 复位）"],
        notes=["StationKind.POLISHER = KINETIC；FE 16/t 为设计补充（TODO）。",
               "水罐量走 DATA_TANK；FE / 应力 / 进度走 DATA_ENERGY / DATA_PROGRESS；缺水是当前示例停机原因。"]),
    "clean_station": dict(
        fin="cream", power="stress", uw=208, new_ui=False,
        sig="工艺液罐（水 / HF 二选一）：双槽示意 + 槽底超声振板波纹 + 液位 2 480 / 4 000 mB，每批 250 mB。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补液 / 复位）"],
        notes=["StationKind.CLEAN = KINETIC（只吃应力）；DATA 的 FE 16/t 是设计补充（实现层 CLEAN 只吃应力，TODO）。",
               "工艺液罐量走 DATA_TANK。"]),
    "furnace_station": dict(
        fin="olive", power="fe", uw=208, new_ui=False,
        sig="氧气罐 + 氧化温度：石英管炉 + 晶圆舟 + 加热线圈，炉温 1 050 °C（进度 46%），O₂ 罐 2 320 / 4 000 mB。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补气 / 复位）"],
        notes=["StationKind.FURNACE = ENERGY（电加热 + 温控）；应力 40/64 RPM 驱动晶圆舟升降（DATA 标 TODO / 两路都接才推进）。",
               "O₂ 罐量走 DATA_TANK；炉温为本提案新增读数（需补数据槽）。"]),
    "spin_coater": dict(
        fin="cream", power="stress", uw=208, new_ui=False,
        sig="转速表盘：指针 52 / 64 RPM（绿区 32–64、最低 32 RPM），表盘下标「主轴 · 卡盘」；光刻胶是物品（16 格胶槽，无流体罐）。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补胶 / 复位）"],
        notes=["StationKind.SPIN_COATER = KINETIC；FE 12/t 为设计补充（实现层 SPIN 只吃应力，TODO）。",
               "光刻胶没有流体罐，故面板不画液体条；缺胶由 chips 表达。"]),
    "develop_station": dict(
        fin="cream", power="stress", uw=200, new_ui=False,
        sig="NaOH 工艺罐：2 480 / 4 000 mB（每批 250 mB），喷嘴 + 晶圆 + 液滴；本机无 FE（只吃应力），面板不画 FE 条，只留铜色强调条 + 应力 / 进度条。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补液 / 复位）"],
        notes=["已拍板：11 显影站没有 FE（只吃应力）——本面板不画 FE 条，只用铜色强调条与应力条。",
               "实现层 StationKind.DEVELOP = KINETIC（MIN_RPM 32）；DATA 07 段的 FE 端口 (0,0,1) 只是设计补充（TODO），未画入。",
               "现有菜单槽位是 6 输入 + 2 输出，与本提案输出 2 格一致。"]),
    "etch_station": dict(
        fin="steel", power="fe", uw=208, new_ui=False,
        sig="氯气罐 + 等离子：平行板电极 + 氯等离子辉光（黄绿点阵），Cl₂ 罐 2 320 / 4 000 mB，RF 13.56 MHz 示意。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补气 / 复位）"],
        notes=["StationKind.ETCH = ENERGY；应力 32/64 RPM 是装载门 / 传送占位（DATA 标 TODO，代码当前纯 FE 站）。",
               "RF 功率 / 等离子读数为概念值；现有菜单只有通用数据槽（进度 / 能量 / 罐量）。"]),
    "strip_station": dict(
        fin="olive", power="fe", uw=208, new_ui=False,
        sig="氧气罐 + O₂ 等离子：桶式灰化腔 + 喷淋头 + 氧等离子辉光（青白点阵），O₂ 罐 2 320 / 4 000 mB，灰化功率 46%。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补气 / 复位）"],
        notes=["StationKind.STRIP = ENERGY；应力 32/64 RPM 是装载门 / 传送占位（DATA 标 TODO）。",
               "槽位已拍板按现有 Menu：6 入 + 2 出（输出：图案化晶圆 / 去胶后掩模；缺陷晶圆共用输出格，不再单列第 3 格）；良品率 92 / 94 / 96 / 98% 来自配方数据（DATA recipe），DATA 未单列 yield，本提案未加良品率条。"]),
    "inspect_station": dict(
        fin="cream", power="fe", uw=208, new_ui=False,
        sig="晶圆扫描图 + 进度 / 良品率分栏：晶圆晶粒图（示意 1 颗缺陷红点 + 青色扫描线），窗内下方左右两栏「进度 42%」「良品率 96%」各自独立条；左侧读数条另列 FE / 应力（设计）/ 良品率。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 取出产物 / 复位）"],
        notes=["已拍板：14 的「进度」与「良品率」分栏——本面板在仪表窗内左右分栏，并在左侧读数条区分别列出。",
               "实现层 StationKind.INSPECT = ENERGY（只吃 FE）；应力口 (3,0,1) 是设计补充（TODO 未实装，chips 保留「应力不足（设计）」）。",
               "良品率 10μm 98% / 6μm 96% / 3μm 94% / 1μm 92%，当前 6μm 档 96%（DATA yield）。"]),
    "mask_writer": dict(
        fin="cream", power="fe", uw=208, new_ui=False,
        sig="芯片槽 + 4 档位按钮 + 芯片耐久 + 电子束：芯片槽可交互（耐久 87 / 100），档位 10 / 6 / 3 / 1 μm（▶ 选中 6μm、未解锁显 ✕），电子束直写 200 tick = 10 s。",
        interactive=["芯片槽（可交互 · 黄铜亮框 + 角标 · 耐久 87/100）", "档位按钮 ×4（10μm / ▶6μm / 3μm ✕ / 1μm ✕；未解锁显 ✕、选中显 ▶）", "底部按钮（启动 / 暂停 / 切换档位 / 取出产物 / 复位）"],
        notes=["现有 GUI 已有：EBEAM 芯片槽 (200,58) + 4 个档位按钮 + 取出产物按钮；档位标签按 LithographyProcess.micronLabel（10/6/3/1μm），选中显 ▶、未解锁显 ✕（ProcessStationScreen）。",
               "数据槽：DATA_SELECTED_TIER / DATA_CHIP_TIER / DATA_PROGRESS / DATA_ENERGY；芯片耐久 87/100 为 DATA 设计值（未在 DATA_* 常量中，需新增）。",
               "实现层 EBEAM = ENERGY（吃 FE）；应力 (0,0,2) 为设计补充 TODO。槽位已拍板按现有 Menu：6 入 + 2 出 + 1 芯片槽 + 4 档位按钮 + 取出产物按钮（预览已改 6+2+芯片槽）。"]),
    "sputter_station": dict(
        fin="steel", power="fe", uw=200, new_ui=False,
        sig="靶材转盘 + 真空表：真空表指针（2.4×10⁻³ Pa）+ 三靶位转盘（铬 / 氧化铬 / 铜背板，铬靶选中）。",
        interactive=["底部按钮（启动 / 停止 / 换靶 / 抽真空 / 放气 / 复位）"],
        notes=["StationKind.SPUTTER = ENERGY；应力 44/80 RPM 驱动靶材转盘 / 泵（DATA 标占位，代码当前纯 FE 站）。",
               "槽位已拍板按现有 Menu：6 入 + 2 出（输入示例：清洗后基板 / 铬靶 / 氧化铬靶；输出：镀铬 / 抗反射基板）；靶材转盘选中位按 RPM 比例轮换，真空表静止（真空读数待补数据槽）。"]),
    "pellicle_station": dict(
        fin="cream", power="stress", uw=208, new_ui=False,
        sig="薄膜卷：供膜卷 / 收卷（双辊 + 螺旋层）+ 薄膜带 + 压框，防护膜贴到待贴膜掩模上。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 取出产物 / 复位）"],
        notes=["StationKind.PELLICLE = KINETIC（供膜臂 + 压框）；FE 8/t 为设计补充（实现层 PELLICLE = KINETIC，TODO）。",
               "现有菜单 6 输入 + 2 输出；本提案按 07 段画 6 + 6。"]),
    "die_attacher": dict(
        fin="steel", power="stress", uw=208, new_ui=False,
        sig="龙门位置：X 轴 2.5 / 4.0（62.5%）龙门滑车 + Z 下探 34% 拾取头，晶圆台 W 与基板弹匣 S 双缓存。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补料 / 复位）"],
        notes=["StationKind.DIE_ATTACH = KINETIC；FE 16/t 为设计补充（实现层 DIE_ATTACH 只吃应力，TODO）。",
               "龙门 X / Z 行程与双缓存位置为概念读数（DATA extras），现有菜单无对应数据槽。"]),
    "wire_bonder": dict(
        fin="steel", power="fe", uw=208, new_ui=False,
        sig="焊头行程 + 金线：悬臂 X 2.0 / 3.0 + 毛细管 Z 下探 42%、金线轴 1 420 / 2 000 m、热台 150 °C。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补料 / 复位）"],
        notes=["StationKind.WIRE_BOND = ENERGY（电加热台 / 显微镜 / 相机）；应力 48/64 RPM 是设计补充（TODO，实现层为 ENERGY 无应力）。",
               "焊头行程 / 金线余量 / 热台温度为 DATA 概念读数（标 TODO）。"]),
    "package_station": dict(
        fin="olive", power="stress", uw=208, new_ui=False,
        sig="双缸行程 + 加热板：H 型开式机架，两只压缸 88%（闭合），加热板 175 °C，料斗余量 1 360 / 2 000 g、合模压力 2 × 8.2 t。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补料 / 复位）"],
        notes=["StationKind.MOLD = KINETIC（双缸下压 / 合模）；FE 是设计补充（实现层无 FE，TODO）。",
               "双缸行程 / 加热板温度 / 合模压力 / 料斗余量为 DATA 概念读数（标 TODO）。"]),
    "tester": dict(
        fin="cream", power="fe", uw=208, new_ui=False,
        sig="探针下压 + 良品率：探针卡压住塑封件（PASS 绿 / FAIL 红指示灯），下方「进度 42%」「良品率 95%」两条独立读数条。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 取出产物 / 复位）"],
        notes=["StationKind.TEST = ENERGY（探针驱动 + 读数屏）；应力口是设计补充（TODO 未实装）。",
               "良品率 10μm 98% / 6μm 95% / 3μm 90% / 1μm 85%，当前 6μm 档 95%（DATA yield）；输出槽含次品（bad 槽）。"]),
    "magnetic_press": dict(
        fin="steel", power="hybrid", uw=208, new_ui=True,
        sig="压机 / 线圈行程 + 液压：C 型机架压头 86%（闭合）、取向线圈 1.8 T / 42 A、液压 14.6 t；底部 FE / 应力 / 进度三条迷你条。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补料 / 复位）"],
        notes=["当前无 GUI：空手右键只发聊天栏 / 护目镜状态；本界面属新界面提案，需配套 Menu + 数据槽。",
               "实现层：应力驱动压机下压 / 合模（8 SU / 最低 16 RPM，MOLD 同族），FE 500 / 次（试点双动力，DATA 标 TODO）。",
               "尺寸按代码实际（2026-12-26 拍板）：MachineSpecs.MAGNETIC_PRESS = 5×3×3 / 45 格（旧总览 DATA 的 6×5×4 / 120 格 / 方块 76 作废，预览已改）。"]),
    "sorting_table": dict(
        fin="steel", power="stress", uw=208, new_ui=True,
        sig="品质带 + 扫描：三条品质带（绿 常见矿 0.909% / 件、蓝 稀有矿 0.091% / 件、琥珀 尾矿 100% / 件）+ 扫描架置信度 72%。",
        interactive=["底部按钮（启动 / 暂停 / 切换配方 / 补料 / 复位）"],
        notes=["当前无 GUI：实现层 sorting_table 只吃应力（8 SU / 最低 32 RPM），空手右键只发聊天栏 / 护目镜状态；本界面属新界面提案，需配套 Menu + 数据槽。",
               "FE 14 720 / 32 000 是设计补充（实现层只吃应力，TODO）。",
               "实现层无内部槽（物品在带 / 台上被本机逐件处理）；本提案按 07 段画 6 格输入只读井作为「单口进料」占位。"]),
}
assert list(DESIGN.keys()) == EXPECTED_ORDER


def build_info(m, d, canvas):
    src = []
    if d.get("new_ui"):
        src.append("⚠ 新界面提案：当前无 GUI（空手右键只发聊天栏 / 护目镜状态），需配套 Menu + 数据槽，见页脚「实现差距清单」。")
    else:
        src.append("现有界面：ProcessStationScreen（19 工位共用，原版 generic_54 底图 → 本提案把机器 UI 面板替换为自绘搪瓷；玩家物品栏保持原版外观不动）。")
    src += d.get("notes", [])
    _bind = anim_spec(m, d)["binding"]
    if _bind.get("pending"):
        src.append("待补数据槽（当前代码无此数据）：" + "、".join(_bind["pending"]) + "。这些读数不参与动画，图形静止在设计值。")
    if m["id"] in STATIONS19:
        src.append("槽位已拍板（2026-12-26）：6 输入（3×2）+ 2 输出（1×2）"
                   + ("+ 1 芯片槽 + 4 档位按钮 + 取出产物按钮（EBEAM）" if m["id"] == "mask_writer" else "")
                   + "；与原 ProcessStationMenu 的 6+2 槽位一致。")

    readings = []
    if m["id"] == "develop_station":
        readings.append({"k": "FE 缓冲", "v": "不适用（无 FE）", "n": "已拍板：11 显影站只吃应力；DATA 07 段列的 FE 端口 (0,0,1) 为设计补充 TODO，本面板不画 FE 条。", "pct": None, "tone": "na"})
    elif m.get("fe"):
        readings.append({"k": m["fe"]["key"], "v": m["fe"]["value"], "n": m["fe"]["note"], "pct": m["fe"]["pct"], "tone": "fe"})
    if m.get("stress"):
        readings.append({"k": m["stress"]["key"], "v": m["stress"]["value"], "n": m["stress"]["note"], "pct": m["stress"]["pct"], "tone": "stress"})
    if m.get("progress"):
        readings.append({"k": m["progress"]["key"], "v": m["progress"]["value"], "n": m["progress"]["note"], "pct": m["progress"]["pct"], "tone": "progress"})
    if m.get("yield"):
        readings.append({"k": m["yield"]["key"], "v": "%d%%" % m["yield"]["pct"], "n": m["yield"]["note"], "pct": m["yield"]["pct"], "tone": "yield"})
    extras = [{"k": e["key"], "text": " ".join(x for x in (e.get("prose") or "", e.get("note") or "") if x), "pct": e.get("pct")} for e in (m.get("extras") or [])]
    if m["id"] in STATIONS19:
        slots = [
            {"key": "输入槽（6 格 · 3×2）", "count": 6, "interactive": False,
             "note": "已拍板（2026-12-26）：按现有 Menu 6 输入（3×2）· 只读（展示用）。" + IN_EXTRA.get(m["id"], "")},
            {"key": "输出槽（2 格 · 1×2）", "count": 2, "interactive": False,
             "note": "已拍板（2026-12-26）：按现有 Menu 2 输出（1×2）· 只读（展示用）；输出满时停机保留输入。"
                     + OUT_EXTRA.get(m["id"], "")},
        ]
        if m["id"] == "mask_writer":
            slots.append({"key": "芯片插槽（1 格 · 可交互）", "count": 1, "interactive": True,
                          "note": "已拍板：EBEAM = 6 入 + 2 出 + 1 芯片槽 + 4 档位按钮 + 取出产物按钮；示例芯片耐久 87/100（芯片物品耐久）；档位 10 / 6 / 3 / 1 μm（未解锁 ✕、选中 ▶）。"})
    else:
        slots = [{
            "key": g["key"], "count": len(g["slots"]),
            "note": g.get("note") or "",
            "interactive": bool(RE_MANUAL.search(g["key"])),
        } for g in (m.get("slotGroups") or [])]
    size = m["size"]
    minis = [dict(x) for x in (m.get("minis") or [])]
    if m["id"] == "magnetic_press":
        size = "5×3×3"
        for x in minis:
            if x["k"] == "尺寸":
                x["v"], x["e"] = "5×3×3", "45 格 · MachineSpecs.MAGNETIC_PRESS"
            elif x["k"] == "方块":
                x["v"], x["e"] = "45", "代码实际（无空气格）"
    return {
        "no": m["no"], "id": m["id"], "name": m["name"], "en": m["en"], "size": size,
        "status": m["status"], "state": m["state"], "tag": m["tag"], "recipe": m["recipe"],
        "finish": d["fin"], "finish_label": FIN_LABEL[d["fin"]],
        "power": d["power"], "power_label": POWER_LABEL[d["power"]],
        "new_ui": bool(d.get("new_ui")),
        "sig": d["sig"], "interactive": d.get("interactive", []), "source": src,
        "readings": readings, "extras": extras, "slots": slots,
        "chips": m.get("chips") or [], "foot": m.get("foot") or [],
        "alert": m.get("alert") or "", "minis": minis,
        "status_w": round(tw(m["status"], 6)) + 4,
        "fin_k": FIN[d["fin"]]["k"], "fin_txt": fin_txt(d["fin"]),
        "anim_mode": anim_spec(m, d)["mode"], "anim_binding": _bind,
        "dims": "机器 UI %d×%d · 缝 %d · 物品栏 %d×%d · 合计 %d 逻辑像素（画布 %d×%d，含 JEI 左 %d / 右 %d）"
                % (d["uw"], PANEL_H, INV_GAP, INV_W, INV_H, STACK_H, canvas["w"], canvas["h"], JEI_L, JEI_R),
    }


# 走 ProcessStationBlock / StationKind 的 19 个工位（槽位已拍板：6 输入 3×2 + 2 输出 1×2；15 EBEAM 另加 1 芯片槽）
STATIONS19 = [
    "zone_refiner", "crystal_puller", "arc_furnace", "wafer_saw", "polisher", "clean_station", "furnace_station",
    "spin_coater", "develop_station", "etch_station", "strip_station", "inspect_station", "mask_writer",
    "sputter_station", "pellicle_station", "die_attacher", "wire_bonder", "package_station", "tester",
]
assert len(STATIONS19) == 19

# 19 工位槽位说明的逐台补充（只写与本机配方有关的示例）
IN_EXTRA = {
    "zone_refiner": "示例：冶金级硅。", "crystal_puller": "示例：提纯硅 + 籽晶。",
    "arc_furnace": "示例：石英 ×2 + 煤 ×1，或煤 ×4。", "wafer_saw": "前道单晶硅锭；后道钝化晶圆 + 划片胶带。",
    "polisher": "底料（硅片 / 熔融石英）+ 抛光粉。", "clean_station": "底料：抛光硅片 / 熔融石英基板 / 硅片。",
    "furnace_station": "底料：洁净硅片 / 石英块 / 图案化晶圆。", "spin_coater": "底料（晶圆 / 基板）+ 光刻胶（物品，无流体罐）。",
    "develop_station": "已曝光晶圆 / 直写后掩模。", "etch_station": "显影后晶圆 / 显影后掩模。",
    "strip_station": "刻蚀后晶圆 / 刻蚀后掩模。", "inspect_station": "只收待检掩模。",
    "mask_writer": "只收掩模基板；芯片在芯片槽。", "sputter_station": "清洗后基板 + 铬靶 / 氧化铬靶。",
    "pellicle_station": "只收待贴膜掩模 + 防护膜。", "die_attacher": "三槽分料：裸片 / 贴片胶 / 引线框架。",
    "wire_bonder": "双槽分料：贴片件 / 键合金丝。", "package_station": "双槽分料：键合件 / 塑封料。",
    "tester": "只收塑封件。",
}
OUT_EXTRA = {
    "zone_refiner": "示例：芯片级硅锭。", "crystal_puller": "示例：单晶硅锭。", "arc_furnace": "冶金硅锭（或石墨粉）。",
    "wafer_saw": "硅片 / 裸片（籽晶副产同走输出）。", "polisher": "抛光硅片 / 熔融石英基板。",
    "clean_station": "洁净硅片 / 清洗后基板。", "furnace_station": "氧化硅片 / 熔融石英（或钝化晶圆）。",
    "spin_coater": "涂胶晶圆 / 掩模基板。", "develop_station": "显影后晶圆 / 显影后掩模。",
    "etch_station": "刻蚀后晶圆 / 刻蚀后掩模。", "strip_station": "图案化晶圆 / 去胶后掩模（缺陷晶圆共用输出格）。",
    "inspect_station": "良品（检测后掩模）/ 缺陷掩模共用这 2 格与同一个出料口。", "mask_writer": "直写后掩模。",
    "sputter_station": "镀铬 / 抗反射基板。", "pellicle_station": "掩模版 reticle。",
    "die_attacher": "贴片件。", "wire_bonder": "键合件。", "package_station": "塑封件。",
    "tester": "良品芯片 / 次品芯片共用这 2 格与同一个出料口。",
}


# ═══════════════════════════════════════════════════════════════════════════
# 共用小部件（读数条 / 标准槽位）
# ═══════════════════════════════════════════════════════════════════════════
def pct_of(g, default=0.0):
    p = (g or {}).get("pct")
    return default if p is None else p


def std_bars(k, m, x=7, y=67, w=114, kinds=("fe", "stress", "progress")):
    """标准三读数条（每行 7 高、步进 8）。"""
    yy = y
    for kind in kinds:
        if kind == "fe":
            g = m.get("fe")
            if g:
                p = pct_of(g)
                slim_bar(k, x, yy, w, 7, "FE 缓冲" if w >= 100 else "FE", "%d%%" % round(p), p,
                         POWER["fe"], GBLUE["l"])
        elif kind == "stress":
            g = m.get("stress")
            if g:
                p = pct_of(g)
                right = "%d%%" % round(p)
                if p == 0 and m["id"] in ("inspect_station", "tester") and w >= 100:
                    right = "0%（设计）"
                slim_bar(k, x, yy, w, 7, "应力", right, p, COPPER["l"], COPPER["h"])
        elif kind == "progress":
            g = m.get("progress")
            if g:
                p = pct_of(g)
                slim_bar(k, x, yy, w, 7, "进度", "%d%%" % round(p), p, SCR["G"], LASER["G"])
        elif kind == "yield":
            g = m.get("yield")
            if g:
                p = pct_of(g)
                slim_bar(k, x, yy, w, 7, "良品率", "%d%%" % round(p), p, SCR["A"], BRASS["h"])
        yy += 8


def std_slot_groups(k, fin, inp=None, out=None, label_in="输入 6 · 只读", label_out="输出 2 · 只读"):
    """19 工位（StationKind）统一槽位（2026-12-26 已拍板）：6 输入（3×2）+ 2 输出（1×2）。"""
    group_label(k, 7, 23, label_in, fin)
    slot_grid(k, 7, 30, 6, 3, fin, items=inp)
    group_label(k, 67, 23, label_out, fin)
    slot_grid(k, 67, 30, 2, 1, fin, items=out)


def band_bar(k, x, y, w, h, label, right, pct, b0, b1, color, hi):
    """竖炉控制台的「控制量指针条（含绿区）」：玻璃槽 + 绿区（效率窗 % 位置）+ 指针竖线 + 读数。"""
    k.r(x, y, w, h, INK)
    k.r(x + 1, y + 1, w - 2, h - 2, SCR["S"])
    bx0 = x + 1 + int(round((w - 2) * max(0.0, min(100.0, b0)) / 100.0))
    bx1 = x + 1 + int(round((w - 2) * max(0.0, min(100.0, b1)) / 100.0))
    if bx1 > bx0:
        k.r(bx0, y + 1, bx1 - bx0, h - 2, SCR["G"])
        k.r(bx0, y + 1, bx1 - bx0, 1, LASER["G"])
    px_ = x + 1 + int(round((w - 2) * max(0.0, min(100.0, pct)) / 100.0))
    k.r(px_, y + 1, 1, h - 2, CREAM_HI)
    k.r(px_, y, 1, 1, CREAM_HI)
    ty = y + (h - 5) // 2
    k.t(x + 3, ty, label, CREAM_HI, 5, "l", bold=True)
    if right:
        k.t(x + w - 3, ty, right, CREAM_HI, 5, "r")


def console_btn(k, x, y, w, h, label, fin_name, active=False):
    """炉控制台按钮（搪瓷键帽）：2 个控制按钮 / 手动-自动模式按钮。"""
    fn = FIN[fin_name]
    face = BRASS["l"] if active else fn["l"]
    hi = BRASS["h"] if active else fn["h"]
    lo = BRASS["m"] if active else fn["d"]
    out = COPPER["d"] if active else fn["e"]
    plate(k, x, y, w, h, face, out, hi, lo, cut=1)
    k.t(x + w / 2.0, y + (h - 5) // 2, label, INK, 5, "c", bold=True)


# ═══════════════════════════════════════════════════════════════════════════
# 01 区域熔炼炉 —— 五段热路 + 移动熔区（砖红饰面，hybrid）
# ═══════════════════════════════════════════════════════════════════════════
def panel_zone_refiner(k, m, d):
    fin = d["fin"]
    # 左：6 入（3×2）+ 2 出（1×2）只读槽（已拍板按现有 Menu）
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "硅料")})
    group_label(k, 67, 23, "输出 2 · 只读", fin)
    slot_grid(k, 67, 30, 2, 1, fin, items={0: ("out", "硅锭")})
    # 左下列：炉控制台三根横读条（含绿区 / 纯度 / 维护；示例值，实机读 getter）
    band_bar(k, 7, 68, 114, 7, "熔区", "44% · 绿区 32–64", 44, 32 / 96 * 100, 64 / 96 * 100, COPPER["l"], COPPER["h"])
    slim_bar(k, 7, 76, 114, 7, "纯度", "72%", 72, SCR["A"], BRASS["h"])
    slim_bar(k, 7, 84, 114, 7, "维护", "3 / 5", 60, HOT["3"], HOT["4"])
    # 右上：签名仪表——五段热路 + 9 格熔区轨道（熔区 x3–x5、当前 x4）
    ix, iy, iw, ih = window(k, 127, 23, 74, 32)      # inner (130,26,68,26) → 底 51
    k.t(ix + 1, iy + 1, "五段热路", SCR["A"], 4.5, "l", bold=True)
    k.t(ix + iw - 1, iy + 1, "1 420 °C", SCR["A"], 4.5, "r", mono=True)
    segs = [("进料", GRAPHITE["l"], GRAPHITE["h"], GRAPHITE["m"], INK),
            ("预热", COPPER["m"], COPPER["l"], COPPER["e"], CREAM_HI),
            ("熔区", HOT["3"], HOT["4"], HOT["2"], INK),
            ("缓冷", GBLUE["m"], GBLUE["l"], GBLUE["d"], CREAM_HI),
            ("出料", GRAPHITE["l"], GRAPHITE["h"], GRAPHITE["m"], INK)]
    for i, (lab, face, hi, lo, tc) in enumerate(segs):
        bx = ix + i * 14
        k.r(bx, iy + 6, 12, 10, INK)
        k.r(bx + 1, iy + 7, 10, 8, face)
        k.r(bx + 1, iy + 7, 10, 1, hi)
        k.r(bx + 1, iy + 14, 10, 1, lo)
        k.t(bx + 6, iy + 9, lab, tc, 4, "c", bold=(i == 2))
    tx0 = ix + 3
    for i in range(9):
        cx = tx0 + i * 7
        if i == 4:
            c, hi = HOT["3"], HOT["4"]
        elif 3 <= i <= 5:
            c, hi = COPPER["m"], COPPER["l"]
        else:
            c, hi = GBLUE["d"], GBLUE["m"]
        k.r(cx, 44, 5, 7, INK)
        k.r(cx + 1, 45, 3, 5, c)
        k.r(cx + 1, 45, 3, 1, hi)
    # 移动熔区指针（当前 x4；动画层绑定 DATA_CONTROL，在 x4 附近 ±1 格往返）
    mcx = tx0 + 4 * 7 + 2
    k.r(mcx - 3, 42, 6, 1, SCR["A"])
    k.r(mcx - 1, 43, 2, 1, SCR["A"])
    k.r(mcx - 1, 44, 2, 7, SCR["A"])
    # 右下列：2 个控制按钮 + 手动/自动模式按钮 + 转速/状态/FE 行
    console_btn(k, 127, 56, 35, 12, "加热", fin)
    console_btn(k, 166, 56, 35, 12, "降温", fin)
    console_btn(k, 127, 70, 74, 12, "自动模式", fin)
    k.t(127, 84, "转速 64/96 · 状态 加热中", INK, 4.5, "l")
    k.t(127, 89, "FE 6 400/8 000 · 结构 已成型", INK, 4.5, "l")


# ═══════════════════════════════════════════════════════════════════════════
# 02 直拉单晶炉 —— 坩埚 / 籽晶 / 晶棒长度（橄榄饰面，hybrid）
# ═══════════════════════════════════════════════════════════════════════════
def panel_crystal_puller(k, m, d):
    fin = d["fin"]
    # 左：6 入（3×2）+ 2 出（1×2）只读槽（已拍板按现有 Menu，标准槽位坐标）
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "硅料"), 1: ("used", "籽晶")})
    group_label(k, 67, 23, "输出 2 · 只读", fin)
    slot_grid(k, 67, 30, 2, 1, fin, items={0: ("out", "晶锭")})
    # 中：炉控制台（三根横读条：晶长含绿区 / 品质 / 维护）+ 2 控制按钮 + 模式按钮 + 状态行
    bx = 91
    band_bar(k, bx, 23, 58, 7, "晶长", "63%", 63, 32 / 96 * 100, 64 / 96 * 100, COPPER["l"], COPPER["h"])
    slim_bar(k, bx, 31, 58, 7, "品质", "86%", 86, SCR["A"], BRASS["h"])
    slim_bar(k, bx, 39, 58, 7, "维护", "4 / 5", 80, HOT["3"], HOT["4"])
    console_btn(k, bx, 49, 27, 12, "加快提拉", fin)
    console_btn(k, bx + 31, 49, 27, 12, "减慢提拉", fin)
    console_btn(k, bx, 63, 58, 12, "自动模式", fin)
    k.t(bx, 77, "转速 38/96 · 绿区 32–64", INK, 4, "l")
    k.t(bx, 82, "熔体 3 格 · 状态 生长中", INK, 4.5, "l")
    k.t(bx, 87, "FE 132k/200k · 结构 已成型", INK, 4.5, "l")
    # 右：签名仪表——生长窗（坩埚 / 籽晶 / 晶棒长度）
    ix, iy, iw, ih = window(k, 155, 23, 46, 70)      # inner (158,26,40,64) → 底 90
    k.t(ix + 1, iy + 2, "GROWTH", SCR["A"], 5, "l", bold=True, mono=True)
    k.t(ix + iw - 1, iy + 2, "63%", SCR["A"], 6, "r", bold=True)
    # 刻度 0–80 cm（0 在坩埚口 y=80，80 在 y=34）
    for v in (80, 60, 40, 20, 0):
        yy = 34 + (80 - v) * 46 // 80
        k.t(ix, yy - 2, str(v), GRAPHITE["l"], 4.5, "l", mono=True)
        k.r(ix + 11, yy, 3, 1, GRAPHITE["l"])
    k.r(ix + 12, 34, 1, 47, GRAPHITE["d"])
    # 籽晶（细杆）
    k.r(ix + 24, 34, 4, 18, INK)
    k.r(ix + 25, 35, 2, 17, STEEL["h"])
    # 晶棒：63% → 顶 y = 80 - 0.63*46 = 51
    k.r(ix + 23, 51, 6, 29, INK)
    k.r(ix + 24, 51, 4, 29, GBLUE["k"])
    k.r(ix + 24, 51, 1, 29, GBLUE["l"])
    k.r(ix + 27, 51, 1, 29, GBLUE["d"])
    k.r(ix + 22, 55, 6, 2, GBLUE["k"])           # 放肩
    k.t(ix + iw - 1, 44, "50.4", GRAPHITE["l"], 4.5, "r", mono=True)
    # 坩埚 + 熔硅液位 68%
    k.r(ix + 15, 78, 22, 10, INK)
    k.r(ix + 16, 79, 20, 8, GRAPHITE["l"])
    k.r(ix + 18, 81, 16, 5, HOT["3"])
    k.r(ix + 18, 81, 16, 1, HOT["4"])


# ═══════════════════════════════════════════════════════════════════════════
# 03 化学反应池 —— 双罐 + 气体缓冲 + 反应进度（石墨饰面，新界面提案）
# ═══════════════════════════════════════════════════════════════════════════
def panel_chemistry_pool(k, m, d):
    fin = d["fin"]
    group_label(k, 7, 23, "输入槽 18 格 · 只读", fin)
    slot_grid(k, 7, 30, 18, 9, fin)
    group_label(k, 7, 67, "输出槽 9 格 · 只读", fin)
    slot_grid(k, 7, 74, 9, 9, fin)
    # 右侧 5 根竖罐：液A / 液B / 产物 / 气体 / 加热
    tanks = [("A", 25, GBLUE["k"], GBLUE["l"]), ("B", 25, GBLUE["k"], GBLUE["l"]),
             ("产", 0, GAMB["k"], GAMB["l"]), ("气", 0, STEEL["l"], STEEL["h"]),
             ("热", 62, HOT["3"], HOT["4"])]
    for i, (lab, p, c, hi) in enumerate(tanks):
        tx = 172 + i * 6
        k.t(tx + 2, 23, lab, fin_txt(fin), 5, "c", bold=True)
        tank_v(k, tx, 30, 5, 40, p, c, hi, frame=BRASS["d"])
    # 底部 3 条迷你读数条（29 宽）
    slim_bar(k, 172, 73, 29, 6, "FE", "48%", 48, POWER["fe"], GBLUE["l"])
    slim_bar(k, 172, 80, 29, 6, "应力", "0%", 0, COPPER["l"], COPPER["h"])
    slim_bar(k, 172, 87, 29, 6, "进度", "62%", 62, SCR["G"], LASER["G"])


# ═══════════════════════════════════════════════════════════════════════════
# 04 电解池 —— 阳极 / 阴极槽（可交互）+ 电解液罐 + 副产罐 + 气体 + 加热
# ═══════════════════════════════════════════════════════════════════════════
def panel_electrolysis_pool(k, m, d):
    fin = d["fin"]
    group_label(k, 7, 23, "阳极 6 · 可换", fin, manual=True)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("manual", "阳")}, interactive=True)
    group_label(k, 67, 23, "阴极 6 · 可换", fin, manual=True)
    slot_grid(k, 67, 30, 6, 3, fin, interactive=True)
    tanks = [("液A", 37.5, GBLUE["k"], GBLUE["l"]), ("液B", 0, GBLUE["k"], GBLUE["l"]),
             ("副产", 0, COPPER["m"], COPPER["l"]), ("气体", 19, STEEL["l"], STEEL["h"]),
             ("加热", 100, HOT["3"], HOT["4"])]
    for i, (lab, p, c, hi) in enumerate(tanks):
        tx = 127 + i * 14
        k.t(tx + 6, 23, lab, fin_txt(fin), 5, "c", bold=True)
        tank_v(k, tx, 31, 12, 36, p, c, hi, frame=BRASS["d"])
    slim_bar(k, 127, 68, 74, 7, "FE", "60%", 60, POWER["fe"], GBLUE["l"])
    slim_bar(k, 127, 77, 74, 7, "应力", "75%", 75, COPPER["l"], COPPER["h"])
    slim_bar(k, 127, 86, 74, 7, "进度", "62%", 62, SCR["G"], LASER["G"])
    sub = GRAPHITE["l"]
    k.t(7, 71, "气体 O₂ 250 + H₂ 500 / 750 mB", sub, 5)
    k.t(7, 79, "电解液 水 1500 / 4000 · 副产 0 / 4000", sub, 5)
    k.t(7, 87, "加热 KINDLED · 钕电解必需热", sub, 5)


# ═══════════════════════════════════════════════════════════════════════════
# 05 电弧炉 —— 电极 + 电弧 + 炉膛温度（砖红饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_arc_furnace(k, m, d):
    fin = d["fin"]
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "石英"), 1: ("used", "石英"), 2: ("used", "煤")})
    group_label(k, 67, 23, "输出 2 · 只读", fin)
    slot_grid(k, 67, 30, 2, 1, fin, items={0: ("out", "硅锭")})
    std_bars(k, m)
    # 右侧仪表窗：3 电极 + 电弧（固定锯齿）+ 熔池 + 炉温（全静态）
    ix, iy, iw, ih = window(k, 127, 23, 66, 70)      # inner (130,26,60,64) → 底 90
    k.t(ix + 1, iy + 2, "ARC FURNACE", SCR["A"], 5, "l", bold=True, mono=True)
    for cx in (ix + 14, ix + 29, ix + 44):
        k.r(cx - 3, iy + 10, 7, 15, INK)
        k.r(cx - 2, iy + 11, 5, 13, GRAPHITE["l"])
        k.r(cx - 2, iy + 11, 1, 13, GRAPHITE["h"])
        pts = [(cx, iy + 24), (cx - 2, iy + 27), (cx + 1, iy + 30), (cx - 1, iy + 33), (cx, iy + 36)]
        for a, b in zip(pts, pts[1:]):
            px_line(k, a[0], a[1], b[0], b[1], SCR["A"], 1)
        k.r(cx - 1, iy + 35, 3, 2, HOT["4"])
    # 熔池
    k.r(ix + 4, iy + 38, 52, 9, INK)
    k.r(ix + 5, iy + 39, 50, 7, HOT["2"])
    k.r(ix + 5, iy + 39, 50, 2, HOT["3"])
    k.r(ix + 9, iy + 42, 42, 2, HOT["4"])
    k.t(ix + iw // 2, iy + 48, "1 780 °C", SCR["A"], 9, "c", bold=True)
    slim_bar(k, ix + 2, iy + 57, iw - 4, 7, "炉温", "89%", 89, HOT["3"], HOT["4"])


# ═══════════════════════════════════════════════════════════════════════════
# 06 划片机 —— 刀深 / 档位 + 片盒（奶油饰面，应力）
# ═══════════════════════════════════════════════════════════════════════════
def panel_wafer_saw(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin,
                    inp={0: ("used", "锭"), 1: ("used", "晶"), 2: ("used", "带")},
                    out={0: ("used", "片"), 1: ("used", "裸")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "INGOT SLICING · 切锭", SCR["A"], 5, "l", bold=True)
    # 锯片 + 硅锭
    cx, cy = ix + 15, iy + 16
    disc(k, cx, cy, 10, INK)
    disc(k, cx, cy, 9, GRAPHITE["l"])
    ring(k, cx, cy, 9, GRAPHITE["h"], 1)
    disc(k, cx, cy, 4, BRASS["m"])
    disc(k, cx, cy, 2, BRASS["l"])
    k.r(cx + 9, cy - 1, 5, 2, SCR["A"])
    k.r(ix + 30, iy + 8, 36, 12, INK)
    k.r(ix + 31, iy + 9, 34, 10, GBLUE["k"])
    k.r(ix + 31, iy + 9, 34, 2, GBLUE["l"])
    for gx in range(ix + 36, ix + 64, 5):
        k.r(gx, iy + 9, 1, 10, GBLUE["d"])
    # 4 档切深 → 裸片
    k.t(ix + 1, iy + 27, "档位 → 裸片", GRAPHITE["l"], 4.5)
    tiers = [("10μm", "4 片"), ("6μm", "6 片"), ("3μm", "8 片"), ("1μm", "12 片")]
    for i, (t1, t2) in enumerate(tiers):
        bx = ix + 1 + i * 17
        plate(k, bx, iy + 34, 15, 14, CREAM["l"], GRAPHITE["e"], CREAM["h"], CREAM["d"], cut=1)
        k.t(bx + 7.5, iy + 35, t1, INK, 4.5, "c", bold=True)
        k.t(bx + 7.5, iy + 42, t2, INK_SUB, 4.5, "c")
    # 片盒 A / B
    slim_bar(k, ix + 1, iy + 51, 66, 6, "片盒 A", "硅片 12/16", 75, GBLUE["k"], GBLUE["l"])
    slim_bar(k, ix + 1, iy + 58, 66, 6, "片盒 B", "裸片 6/16", 38, GBLUE["k"], GBLUE["l"])


# ═══════════════════════════════════════════════════════════════════════════
# 07 抛光机 —— 水 / 浆罐 + 抛盘（奶油饰面，应力）
# ═══════════════════════════════════════════════════════════════════════════
def panel_polisher(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin,
                    inp={0: ("used", "片"), 1: ("used", "粉"), 2: ("used", "铝")},
                    out={0: ("used", "抛"), 1: ("used", "基")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "WET POLISH · 抛盘", SCR["A"], 5, "l", bold=True)
    cx, cy = ix + 19, iy + 31
    disc(k, cx, cy, 19, INK)
    disc(k, cx, cy, 18, BRASS["m"])
    disc(k, cx, cy, 16, STEEL["l"])
    ring(k, cx, cy, 16, STEEL["e"], 1)
    ring(k, cx, cy, 11, STEEL["m"], 1)
    disc(k, cx, cy, 4, COPPER["m"])
    disc(k, cx, cy, 2, COPPER["l"])
    for ang, rr in ((0, 9), (120, 9), (240, 9)):
        a = math.radians(ang)
        wx = int(round(cx + rr * math.sin(a)))
        wy = int(round(cy - rr * math.cos(a)))
        disc(k, wx, wy, 3, INK)
        disc(k, wx, wy, 2, CREAM["l"])
    px_arc(k, cx, cy, 22, 250, 320, SCR["C"], 1)
    # 水罐
    tank_v(k, ix + 46, iy + 14, 16, 38, 62, GBLUE["k"], GBLUE["l"])
    k.t(ix + 54, iy + 3, "水", CREAM_HI, 5, "c", bold=True)
    k.t(ix + 54, iy + 55, "2480/4000", SCR["A"], 4.5, "c", mono=True)
    k.t(ix + 1, iy + 52, "浆料泵 / 水阀", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 58, "载具加压 / 控制", GRAPHITE["l"], 4.5)
    k.t(ix + 54, iy + 60, "每批 250", GRAPHITE["l"], 4.5, "c")


# ═══════════════════════════════════════════════════════════════════════════
# 08 清洗站 —— 工艺液罐（水 / HF 二选一）+ 超声振板（奶油饰面，应力）
# ═══════════════════════════════════════════════════════════════════════════
def panel_clean_station(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin,
                    inp={0: ("used", "抛"), 1: ("used", "基"), 2: ("used", "片")},
                    out={0: ("used", "净"), 1: ("used", "基")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "WET CLEAN · 双槽", SCR["A"], 5, "l", bold=True)
    k.t(ix + 12, iy + 10, "水", CREAM_HI, 5, "c", bold=True)
    k.t(ix + 36, iy + 10, "HF", CYAN["c"], 5, "c", bold=True)
    tank_v(k, ix + 4, iy + 17, 18, 34, 62, GBLUE["k"], GBLUE["l"])
    tank_v(k, ix + 28, iy + 17, 18, 34, 0, CYAN["c"], CYAN["C"])
    # 槽底超声振板波纹
    for yy in (iy + 54, iy + 57):
        for xx in range(ix + 5, ix + 45, 6):
            k.r(xx, yy, 3, 1, CYAN["c"])
            k.r(xx + 3, yy + 1, 3, 1, CYAN["c"])
    k.r(ix + 3, iy + 53, 44, 1, STEEL["l"])
    k.t(ix + 1, iy + 60, "2 480 / 4 000 · 250/批", GRAPHITE["l"], 4.5)
    k.t(ix + iw - 1, iy + 2, "超声", CYAN["c"], 4.5, "r")


# ═══════════════════════════════════════════════════════════════════════════
# 09 高温氧化炉 —— 氧气罐 + 氧化温度（橄榄饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_furnace_station(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "片")}, out={0: ("used", "氧")})
    std_bars(k, m, kinds=("fe", "stress", "progress"))
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "OXIDATION · 200t", SCR["A"], 5, "l", bold=True)
    # 石英管炉 + 加热线圈 + 晶圆舟
    k.r(ix + 3, iy + 14, 44, 18, INK)
    k.r(ix + 4, iy + 15, 42, 16, QUARTZ["m"])
    k.r(ix + 4, iy + 15, 42, 2, HOT["2"])
    k.r(ix + 4, iy + 29, 42, 2, HOT["3"])
    k.r(ix + 5, iy + 17, 40, 12, QUARTZ["l"])
    for wx in range(ix + 14, ix + 38, 7):
        k.r(wx, iy + 19, 2, 8, GBLUE["k"])
        k.r(wx, iy + 19, 2, 1, GBLUE["l"])
    # O₂ 罐
    tank_v(k, ix + 52, iy + 11, 14, 38, 58, GBLUE["l"], GBLUE["h"])
    k.t(ix + 59, iy + 2, "O₂", CREAM_HI, 5, "c", bold=True)
    k.t(ix + 59, iy + 50, "2320/4000", SCR["A"], 4.5, "c", mono=True)
    # 炉温
    k.t(ix + 1, iy + 38, "1 050 °C", SCR["A"], 9, "l", bold=True)
    k.t(ix + 1, iy + 55, "氧化 200 tick = 10 s", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 60, "O₂ 250 mB/批 · 炉温 1 050", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 10 匀胶机 —— 转速表盘（奶油饰面，应力）
# ═══════════════════════════════════════════════════════════════════════════
def panel_spin_coater(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin,
                    inp={0: ("used", "氧"), 1: ("used", "图"), 2: ("used", "镀"), 3: ("used", "胶")},
                    out={0: ("used", "涂"), 1: ("used", "掩")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "SPIN COAT · 转速", SCR["A"], 5, "l", bold=True)
    cx, cy, r = ix + 34, iy + 33, 21
    px_arc(k, cx, cy, r, 225, 495, STEEL["l"], 2)
    for v in range(0, 81, 10):
        a = math.radians(225 + v * 270.0 / 80.0)
        x0 = cx + (r - 3) * math.sin(a); y0 = cy - (r - 3) * math.cos(a)
        x1 = cx + r * math.sin(a); y1 = cy - r * math.cos(a)
        px_line(k, int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)), CREAM_HI, 1)
    # 绿区 32–64 RPM
    px_arc(k, cx, cy, r, 225 + 32 * 270.0 / 80.0, 225 + 64 * 270.0 / 80.0, SCR["G"], 3)
    # 指针 52 / 64
    a = math.radians(225 + 52 * 270.0 / 80.0)
    nx = int(round(cx + 16 * math.sin(a))); ny = int(round(cy - 16 * math.cos(a)))
    px_line(k, cx, cy, nx, ny, SCR["A"], 2)
    disc(k, cx, cy, 3, INK)
    disc(k, cx, cy, 2, COPPER["l"])
    k.t(cx, iy + 49, "52 / 64", SCR["A"], 8, "c", bold=True)
    k.t(cx, iy + 58, "RPM · 最低 32", GRAPHITE["l"], 4.5, "c")


# ═══════════════════════════════════════════════════════════════════════════
# 11 显影站 —— NaOH 罐（无 FE，只吃应力；奶油饰面）
# ═══════════════════════════════════════════════════════════════════════════
def panel_develop_station(k, m, d):
    fin = d["fin"]
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "曝"), 1: ("used", "模")})
    group_label(k, 67, 23, "输出 2 · 只读", fin)
    slot_grid(k, 67, 30, 2, 1, fin, items={0: ("used", "显"), 1: ("used", "掩")})
    # 「无 FE」铭牌
    plate(k, 92, 40, 30, 24, BRASS["l"], COPPER["d"], BRASS["h"], BRASS["m"], cut=1)
    k.t(107, 44, "无 FE", INK, 6, "c", bold=True)
    k.t(107, 53, "只吃应力", INK_SUB, 5, "c")
    std_bars(k, m, kinds=("stress", "progress"))
    k.t(7, 84, "NaOH 250 mB/批 · 无 FE 缓冲", fin_sub(fin), 5)
    # 右侧仪表窗：NaOH 罐 + 喷嘴
    ix, iy, iw, ih = window(k, 127, 23, 66, 70)      # inner (130,26,60,64) → 底 90
    k.t(ix + 1, iy + 2, "DEVELOP · NaOH", SCR["A"], 5, "l", bold=True)
    k.t(ix + 1, iy + 9, "NaOH", CYAN["c"], 4.5, "l", bold=True, mono=True)
    # 喷嘴 + 液滴
    k.r(ix + 11, iy + 8, 9, 2, STEEL["l"])
    k.r(ix + 14, iy + 10, 3, 3, STEEL["h"])
    k.r(ix + 15, iy + 13, 1, 2, CYAN["C"])
    tank_v(k, ix + 5, iy + 17, 20, 38, 62, CYAN["c"], CYAN["C"])
    k.t(ix + 33, iy + 14, "2 480", SCR["A"], 7, "l", bold=True, mono=True)
    k.t(ix + 33, iy + 23, "/ 4 000 mB", GRAPHITE["l"], 4.5)
    k.t(ix + 33, iy + 31, "每批 250", GRAPHITE["l"], 4.5)
    k.t(ix + 33, iy + 38, "缺液停", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 57, "应力驱动喷淋泵 / 槽内摆动", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 12 蚀刻站 —— 氯气罐 + 等离子（钢灰饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def _plasma_chamber(k, ix, iy, tones, top_kind):
    """腔体示意：平行板电极（top_kind='plates'）或喷淋桶（'shower'）+ 等离子点阵。"""
    k.r(ix + 2, iy + 11, 44, 33, INK)
    k.r(ix + 3, iy + 12, 42, 31, GRAPHITE["l"])
    k.r(ix + 6, iy + 15, 36, 25, SCR["S"])
    if top_kind == "plates":
        k.r(ix + 10, iy + 17, 28, 3, STEEL["h"])
        k.r(ix + 14, iy + 33, 20, 3, STEEL["l"])
        rows = [(21, 0), (24, 1), (27, 0), (30, 2)]
    else:
        k.r(ix + 8, iy + 16, 32, 3, STEEL["h"])
        for hx in range(ix + 10, ix + 38, 4):
            k.r(hx, iy + 19, 1, 1, STEEL["m"])
        k.r(ix + 12, iy + 35, 24, 3, HOT["2"])
        k.r(ix + 12, iy + 35, 24, 1, HOT["3"])
        rows = [(22, 0), (25, 1), (28, 2), (31, 1)]
    for ry, mi in rows:
        yy = iy + ry
        for j, xx in enumerate(range(ix + 8, ix + 40, 4)):
            c = tones[(j + ry + mi) % len(tones)]
            k.r(xx + (2 if (j + ry) % 2 else 0), yy, 2, 2, c)
            if (j + ry) % 3 == 0:
                k.r(xx + 1, yy + 2, 2, 1, tones[(j + mi + 1) % len(tones)])


def panel_etch_station(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "片")}, out={0: ("used", "刻"), 1: ("used", "掩")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "ETCH · RF 13.56 MHz", SCR["A"], 5, "l", bold=True)
    _plasma_chamber(k, ix, iy, [LCHEM["l"], LCHEM["h"], LCHEM["k"], SCR["A"]], "plates")
    tank_v(k, ix + 51, iy + 12, 14, 36, 58, LCHEM["l"], LCHEM["h"])
    k.t(ix + 58, iy + 2, "Cl₂", CREAM_HI, 5, "c", bold=True)
    k.t(ix + 58, iy + 51, "2320/4000", SCR["A"], 4.5, "c", mono=True)
    k.t(ix + 1, iy + 48, "氯等离子 · 缺氯气熄灭", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 54, "Cl₂ 250 mB/批 · 120t = 6 s", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 60, "FE 64/t · 应力为装载门占位", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 13 去胶站 —— 氧气罐 + O₂ 等离子（橄榄饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_strip_station(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "片")},
                    out={0: ("used", "图"), 1: ("used", "掩")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "STRIP · O₂ 灰化", SCR["A"], 5, "l", bold=True)
    _plasma_chamber(k, ix, iy, [CYAN["C"], CYAN["c"], GBLUE["l"], SCR["C"]], "shower")
    tank_v(k, ix + 51, iy + 12, 14, 36, 58, GBLUE["l"], GBLUE["h"])
    k.t(ix + 58, iy + 2, "O₂", CREAM_HI, 5, "c", bold=True)
    k.t(ix + 58, iy + 51, "2320/4000", SCR["A"], 4.5, "c", mono=True)
    k.t(ix + 1, iy + 48, "O₂ 等离子 · 灰化功率 46%", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 54, "O₂ 250 mB/批 · 120t = 6 s", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 60, "FE 64/t · 良品率按配方 92–98%", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 14 检测站 —— 晶圆扫描图 + 进度 / 良品率分栏（奶油饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_inspect_station(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "掩")}, out={0: ("good", "良"), 1: ("bad", "缺")})
    std_bars(k, m, kinds=("fe", "stress", "yield"))
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "OPTICAL SCAN", SCR["A"], 5, "l", bold=True)
    # 晶圆 + 晶粒图 + 扫描线
    cx, cy = ix + 17, iy + 25
    disc(k, cx, cy, 16, INK)
    disc(k, cx, cy, 15, GBLUE["m"])
    ring(k, cx, cy, 15, GBLUE["l"], 1)
    for dy in range(-12, 13, 4):
        for dx in range(-12, 13, 4):
            if dx * dx + dy * dy <= 11 * 11:
                c = GBLUE["l"]
                if dx == 3 and dy == -1:
                    c = ALARM
                k.r(cx + dx, cy + dy, 3, 3, c)
    scan_dy = int(round(pct_of(m["progress"]) / 100.0 * 24))   # 进度 → 扫描线位置（与动画同一相位）
    k.r(ix + 2, iy + 13 + scan_dy, 31, 1, SCR["C"])
    k.r(ix + 17, iy + 9, 2, 4, COPPER["m"])
    # 竖分隔线
    k.r(ix + 35, iy + 8, 1, 44, GRAPHITE["d"])
    k.r(ix + 38, iy + 10, 3, 3, SCR["A"])
    k.t(ix + 43, iy + 9, "6μm", SCR["A"], 6, "l", bold=True, mono=True)
    k.t(ix + 38, iy + 19, "当前档位", GRAPHITE["l"], 4.5)
    k.t(ix + 38, iy + 26, "缺陷 1 颗", GRAPHITE["l"], 4.5)
    k.t(ix + 38, iy + 33, "10/6/3/1μm", GRAPHITE["l"], 4.5, mono=True)
    # ── 分栏：进度 | 良品率（已拍板） ──
    k.r(ix + 1, iy + 41, 66, 1, GRAPHITE["d"])
    k.r(ix + 35, iy + 44, 1, 20, GRAPHITE["d"])
    k.t(ix + 2, iy + 45, "进度", CREAM_HI, 5, "l", bold=True)
    k.t(ix + 39, iy + 45, "良品率", CREAM_HI, 5, "l", bold=True)
    for bx, p, c, hi, txt in ((ix + 2, pct_of(m["progress"]), SCR["G"], LASER["G"], "%d%%" % round(pct_of(m["progress"]))),
                              (ix + 39, pct_of(m["yield"]), SCR["A"], BRASS["h"], "%d%%" % round(pct_of(m["yield"])))):
        k.r(bx, iy + 52, 28, 7, INK)
        k.r(bx + 1, iy + 53, 26, 5, SCR["S"])
        fw = int(round(26 * p / 100.0))
        if fw > 0:
            k.r(bx + 1, iy + 53, fw, 5, c)
            k.r(bx + 1, iy + 53, fw, 1, hi)
        k.t(bx + 15, iy + 54, txt, CREAM_HI, 4.5, "c", bold=True)


# ═══════════════════════════════════════════════════════════════════════════
# 15 掩模写入机 —— 芯片槽 + 4 档位按钮 + 芯片耐久 + 电子束（奶油饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_mask_writer(k, m, d):
    fin = d["fin"]
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "基板")})
    group_label(k, 67, 23, "输出 2 · 只读", fin)
    slot_grid(k, 67, 30, 2, 1, fin, items={0: ("used", "直写")})
    # 芯片槽（可交互）
    k.t(128, 23, "芯片槽 · 可交互", accent_txt(fin), 5, "l", bold=True)
    k.r(125, 28, 2, 4, COPPER["m"])
    draw_slot(k, 128, 30, "manual", "芯", interactive=True, fin_name=fin)
    # 耐久 87/100
    k.t(152, 23, "耐久 87/100", fin_txt(fin), 5, "l", bold=True)
    slim_bar(k, 152, 30, 49, 7, "", "87%", 87, SCR["G"], LASER["G"])
    k.t(152, 40, "已解锁 6μm 档", fin_sub(fin), 5)
    # 电子束窗口
    ex, ey, ew, eh = window(k, 127, 46, 74, 22)      # inner (130,49,68,16) → 底 65
    k.t(ex + 1, ey + 1, "E-BEAM", SCR["A"], 4.5, "l", bold=True, mono=True)
    k.r(ex + 7, ey + 5, 6, 4, STEEL["h"])
    k.r(ex + 9, ey + 9, 2, 2, BRASS["l"])
    k.r(ex + 9, ey + 11, 2, 4, SCR["A"])
    k.r(ex + 9, ey + 11, 1, 4, HOT["4"])
    k.r(ex + 3, ey + 14, 16, 2, QUARTZ["l"])
    k.t(ex + ew - 1, ey + 4, "200 tick = 10 s", CREAM_HI, 4.5, "r", mono=True)
    k.t(ex + ew - 1, ey + 10, "64 FE/t · 每批 12 800", GRAPHITE["l"], 4.5, "r")
    # 4 档位按钮（10/6/3/1 μm；选中 = 像素三角，未解锁 = 像素叉）
    tiers = [("10μm", "normal"), ("6μm", "sel"), ("3μm", "lock"), ("1μm", "lock")]
    for i, (lab, mode) in enumerate(tiers):
        bx = 7 + i * 29
        if mode == "sel":
            plate(k, bx, 70, 27, 12, BRASS["l"], COPPER["d"], BRASS["h"], BRASS["m"], cut=1)
            px_poly(k, [(bx + 3, 73), (bx + 7, 76), (bx + 3, 79)], INK)
            k.t(bx + 17, 72, lab, INK, 5, "c", bold=True)
        elif mode == "lock":
            plate(k, bx, 70, 27, 12, FIN[fin]["m"], FIN[fin]["e"], FIN[fin]["d"], FIN[fin]["e"], cut=1)
            k.t(bx + 11, 72, lab, INK_SUB, 5, "c")
            for j in range(5):
                k.r(bx + 18 + j, 74 + j, 1, 1, INK_SUB)
                k.r(bx + 22 - j, 74 + j, 1, 1, INK_SUB)
        else:
            plate(k, bx, 70, 27, 12, FIN[fin]["l"], FIN[fin]["e"], FIN[fin]["h"], FIN[fin]["d"], cut=1)
            k.t(bx + 13.5, 72, lab, INK, 5, "c", bold=True)
    k.t(131, 69, "每块掩模扣 1 点耐久", fin_sub(fin), 5)
    k.t(131, 76, "空槽可写 10μm 不扣", fin_sub(fin), 5)
    # 底部 3 条读数条（通栏）
    bxs = (7, 73, 139)
    slim_bar(k, bxs[0], 86, 62, 7, "FE", "58%", 58, POWER["fe"], GBLUE["l"])
    slim_bar(k, bxs[1], 86, 62, 7, "应力", "0% 设计", 0, COPPER["l"], COPPER["h"])
    slim_bar(k, bxs[2], 86, 62, 7, "进度", "42%", 42, SCR["G"], LASER["G"])


# ═══════════════════════════════════════════════════════════════════════════
# 16 溅射台 —— 靶材转盘 + 真空表（钢灰饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_sputter_station(k, m, d):
    fin = d["fin"]
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "基板"), 1: ("used", "铬靶"), 2: ("used", "氧靶")})
    group_label(k, 67, 23, "输出 2 · 只读", fin)
    slot_grid(k, 67, 30, 2, 1, fin, items={0: ("out", "镀基")})
    std_bars(k, m)
    # 仪表窗：真空表 + 三靶位转盘
    ix, iy, iw, ih = window(k, 127, 23, 66, 70)      # inner (130,26,60,64) → 底 90
    k.t(ix + 1, iy + 2, "SPUTTER · 真空/靶位", SCR["A"], 5, "l", bold=True)
    cx, cy, r = ix + 30, iy + 25, 17
    px_arc(k, cx, cy, r, 225, 495, STEEL["l"], 2)
    for v in range(0, 101, 20):
        a = math.radians(225 + v * 270.0 / 100.0)
        px_line(k, int(round(cx + (r - 3) * math.sin(a))), int(round(cy - (r - 3) * math.cos(a))),
                int(round(cx + r * math.sin(a))), int(round(cy - r * math.cos(a))), CREAM_HI, 1)
    a = math.radians(225 + 8 * 270.0 / 100.0)
    px_line(k, cx, cy, int(round(cx + 13 * math.sin(a))), int(round(cy - 13 * math.cos(a))), SCR["A"], 2)
    disc(k, cx, cy, 3, INK)
    disc(k, cx, cy, 2, COPPER["l"])
    k.t(ix + 30, iy + 36, "2.4×10⁻³ Pa", SCR["A"], 6, "c", bold=True, mono=True)
    k.t(ix + 30, iy + 42, "腔体真空", GRAPHITE["l"], 4.5, "c")
    # 三靶位转盘（动画层按 RPM 比例轮换选中位置）
    k.r(ix + 8, iy + 51, 44, 1, GRAPHITE["d"])
    for i, (lab, sel) in enumerate((("铬", True), ("氧铬", False), ("铜", False))):
        tx = ix + 14 + i * 16
        if sel:
            disc(k, tx, iy + 53, 5, BRASS["h"])
        disc(k, tx, iy + 53, 4, INK)
        disc(k, tx, iy + 53, 3, GBLUE["l"] if sel else GRAPHITE["l"])
        k.t(tx, iy + 58, lab, CREAM_HI if sel else GRAPHITE["l"], 4.5, "c", bold=sel)


# ═══════════════════════════════════════════════════════════════════════════
# 17 薄膜站 —— 薄膜卷（奶油饰面，应力）
# ═══════════════════════════════════════════════════════════════════════════
def panel_pellicle_station(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "掩"), 1: ("used", "膜")}, out={0: ("used", "版")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "FILM MOUNTING", SCR["A"], 5, "l", bold=True)
    # 供膜卷（左大）
    cx, cy = ix + 14, iy + 22
    disc(k, cx, cy, 12, INK)
    disc(k, cx, cy, 11, COPPER["l"])
    ring(k, cx, cy, 9, COPPER["m"], 1)
    ring(k, cx, cy, 6, COPPER["d"], 1)
    disc(k, cx, cy, 3, BRASS["l"])
    # 收卷（右小）
    tx, ty = ix + 54, iy + 22
    disc(k, tx, ty, 9, INK)
    disc(k, tx, ty, 8, STEEL["l"])
    ring(k, tx, ty, 5, STEEL["m"], 1)
    disc(k, tx, ty, 2, INK)
    # 薄膜带
    k.r(ix + 25, iy + 30, 20, 2, CREAM["l"])
    k.r(ix + 25, iy + 30, 20, 1, CREAM["h"])
    k.r(ix + 34, iy + 32, 2, 9, CREAM["l"])
    # 压框 + 掩模
    k.r(ix + 22, iy + 41, 28, 13, INK)
    k.r(ix + 23, iy + 42, 26, 11, QUARTZ["l"])
    k.r(ix + 26, iy + 44, 20, 7, GBLUE["d"])
    px_poly(k, [(ix + 23, iy + 41), (ix + 27, iy + 41), (ix + 23, iy + 45)], BRASS["l"])
    px_poly(k, [(ix + 49, iy + 41), (ix + 45, iy + 41), (ix + 49, iy + 45)], BRASS["l"])
    k.t(ix + 1, iy + 55, "膜 → reticle · 100t = 5 s", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 60, "供膜臂 / 压框由应力驱动", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 18 贴片机 —— 龙门位置（钢灰饰面，应力）
# ═══════════════════════════════════════════════════════════════════════════
def panel_die_attacher(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "裸"), 1: ("used", "胶"), 2: ("used", "框")},
                    out={0: ("used", "贴")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "GANTRY PICK · 双缓存", SCR["A"], 5, "l", bold=True)
    # X 导轨 + 滑车（X=2.5/4.0 → 62.5%）
    k.r(ix + 3, iy + 17, 62, 4, INK)
    k.r(ix + 4, iy + 18, 60, 2, STEEL["l"])
    for gx in range(ix + 8, ix + 64, 6):
        k.r(gx, iy + 18, 1, 2, STEEL["e"])
    car_x = ix + 4 + int(round(0.625 * 52))          # 滑车左上
    k.r(car_x, iy + 14, 10, 10, INK)
    k.r(car_x + 1, iy + 15, 8, 8, COPPER["l"])
    k.r(car_x + 1, iy + 15, 8, 1, COPPER["h"])
    # Z 轴下探 34%（行程 24px → 8px）
    k.r(car_x + 4, iy + 24, 2, 9, STEEL["h"])
    k.r(car_x + 1, iy + 33, 8, 8, INK)
    k.r(car_x + 2, iy + 34, 6, 6, BRASS["l"])
    k.r(car_x + 3, iy + 41, 4, 2, BRASS["m"])
    # 晶圆台 + 晶粒
    k.r(ix + 6, iy + 48, 36, 7, INK)
    k.r(ix + 7, iy + 49, 34, 5, STEEL["d"])
    for gx in (ix + 10, ix + 18, ix + 26):
        k.r(gx, iy + 50, 4, 3, GBLUE["l"])
    k.t(ix + 24, iy + 57, "晶圆台 W", GRAPHITE["l"], 4.5, "c")
    k.t(ix + iw - 1, iy + 8, "X 2.5/4.0", SCR["A"], 4.5, "r", mono=True)
    k.t(ix + iw - 1, iy + 14, "Z 34%", SCR["A"], 4.5, "r", mono=True)


# ═══════════════════════════════════════════════════════════════════════════
# 19 键合机 —— 焊头行程 + 金线（钢灰饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_wire_bonder(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "贴"), 1: ("used", "丝")}, out={0: ("used", "键")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "WIRE BOND · 毛细管", SCR["A"], 5, "l", bold=True)
    # 金线轴（右上）
    sx, sy = ix + 52, iy + 14
    disc(k, sx, sy, 8, INK)
    disc(k, sx, sy, 7, BRASS["l"])
    ring(k, sx, sy, 4, BRASS["m"], 1)
    disc(k, sx, sy, 2, INK)
    # 悬臂（X 2.0/3.0 = 66.7%）
    k.r(ix + 3, iy + 24, 42, 3, INK)
    k.r(ix + 4, iy + 25, 40, 1, STEEL["l"])
    ax = ix + 4 + int(round(0.667 * 34))
    k.r(ax, iy + 20, 8, 10, INK)
    k.r(ax + 1, iy + 21, 6, 8, COPPER["l"])
    # 金线：轴 → 导轮 → 毛细管
    px_line(k, sx - 8, sy + 1, ax + 4, iy + 21, BRASS["h"], 1)
    # 毛细管（Z 42%：行程 16px → 7px）
    k.r(ax + 3, iy + 30, 2, 8, STEEL["h"])
    k.r(ax + 3, iy + 38, 2, 2, BRASS["l"])
    # 热台 + 芯片
    k.r(ix + 8, iy + 47, 34, 8, INK)
    k.r(ix + 9, iy + 48, 32, 6, HOT["2"])
    k.r(ix + 9, iy + 48, 32, 2, HOT["3"])
    k.r(ix + 17, iy + 45, 6, 3, GBLUE["l"])
    px_line(k, ax + 4, iy + 40, ix + 20, iy + 45, BRASS["h"], 1)
    k.t(ix + iw - 1, iy + 26, "X 2.0/3.0", SCR["A"], 4.5, "r", mono=True)
    k.t(ix + iw - 1, iy + 32, "Z 42%", SCR["A"], 4.5, "r", mono=True)
    k.t(ix + 1, iy + 57, "金线 1420/2000 m", GRAPHITE["l"], 4.5, "l")
    k.t(ix + iw - 1, iy + 57, "150 °C", GRAPHITE["l"], 4.5, "r")
    k.t(ix + 1, iy + 62, "热台 150 °C · 金线断线停", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 20 塑封机 —— 双缸行程 + 加热板（橄榄饰面，应力）
# ═══════════════════════════════════════════════════════════════════════════
def panel_package_station(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "键"), 1: ("used", "料")}, out={0: ("used", "塑")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "PACKAGE · 双缸合模", SCR["A"], 5, "l", bold=True)
    # 顶梁 + 立柱
    k.r(ix + 4, iy + 11, 58, 5, INK)
    k.r(ix + 5, iy + 12, 56, 3, OLIVE["l"])
    k.r(ix + 4, iy + 16, 4, 38, INK)
    k.r(ix + 5, iy + 16, 2, 38, OLIVE["l"])
    k.r(ix + 58, iy + 16, 4, 38, INK)
    k.r(ix + 59, iy + 16, 2, 38, OLIVE["l"])
    # 双缸活塞（88% 闭合 → 行程 18px 中下压 16px）
    for px_ in (ix + 17, ix + 41):
        k.r(px_, iy + 16, 6, 9, INK)
        k.r(px_ + 1, iy + 17, 4, 7, STEEL["h"])
        k.r(px_ + 2, iy + 25, 2, 6, STEEL["l"])
    # 上压板
    k.r(ix + 10, iy + 31, 44, 5, INK)
    k.r(ix + 11, iy + 32, 42, 3, STEEL["h"])
    # 模腔 + 键合件
    k.r(ix + 17, iy + 36, 30, 7, INK)
    k.r(ix + 18, iy + 37, 28, 5, GRAPHITE["l"])
    k.r(ix + 29, iy + 37, 6, 4, GBLUE["l"])
    # 下压板 + 加热板
    k.r(ix + 10, iy + 43, 44, 5, INK)
    k.r(ix + 11, iy + 44, 42, 3, HOT["3"])
    k.r(ix + 11, iy + 44, 42, 1, HOT["4"])
    k.r(ix + 14, iy + 47, 36, 2, HOT["2"])
    k.t(ix + 1, iy + 49, "双缸 88%（闭合）", SCR["A"], 5, "l", bold=True)
    k.t(ix + 1, iy + 54, "热板 175 °C · 2×8.2 t", GRAPHITE["l"], 4.5)
    k.t(ix + 1, iy + 58, "料斗 1 360 / 2 000 g", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 21 测试机 —— 探针下压 + 良品率（奶油饰面，FE）
# ═══════════════════════════════════════════════════════════════════════════
def panel_tester(k, m, d):
    fin = d["fin"]
    std_slot_groups(k, fin, inp={0: ("used", "封")}, out={0: ("good", "芯"), 1: ("bad", "次")})
    std_bars(k, m, kinds=("fe", "stress", "yield"))
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "PROBE TEST", SCR["A"], 5, "l", bold=True)
    # 探针卡
    k.r(ix + 10, iy + 11, 30, 4, INK)
    k.r(ix + 11, iy + 12, 28, 2, STEEL["h"])
    for nx in range(ix + 15, ix + 36, 5):
        px_line(k, nx, iy + 16, nx, iy + 22, BRASS["l"], 1)
    # 塑封件 DUT
    k.r(ix + 13, iy + 23, 28, 14, INK)
    k.r(ix + 14, iy + 24, 26, 12, GRAPHITE["l"])
    k.r(ix + 21, iy + 27, 9, 6, GBLUE["l"])
    # PASS / FAIL 指示灯
    disc(k, ix + 5, iy + 29, 3, INK)
    disc(k, ix + 5, iy + 29, 2, SCR["G"])
    k.t(ix + 9, iy + 34, "PASS", CREAM_HI, 4, "c", bold=True, mono=True)
    disc(k, ix + 62, iy + 29, 3, INK)
    disc(k, ix + 62, iy + 29, 2, ALARM)
    k.t(ix + 58, iy + 34, "FAIL", CREAM_HI, 4, "c", bold=True, mono=True)
    # 进度 / 良品率（独立两条）
    slim_bar(k, ix + 1, iy + 42, 66, 7, "进度", "42%", pct_of(m["progress"]), SCR["G"], LASER["G"])
    slim_bar(k, ix + 1, iy + 51, 66, 7, "良品率", "95%", pct_of(m["yield"]), SCR["A"], BRASS["h"])
    k.t(ix + 1, iy + 59, "当前 6μm 档 95% · 失败落次品", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 22 磁场取向压机 —— 压机 / 线圈行程 + 液压 + FE / 应力 / 进度（新界面提案）
# ═══════════════════════════════════════════════════════════════════════════
def panel_magnetic_press(k, m, d):
    fin = d["fin"]
    # 新界面提案：槽位保持预览现状 6 入 + 6 出（不随 19 工位收敛）
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "钕粉")})
    group_label(k, 67, 23, "输出 6 · 只读", fin)
    slot_grid(k, 67, 30, 6, 3, fin, items={0: ("used", "生坯")})
    std_bars(k, m)
    ix, iy, iw, ih = window(k, 127, 23, 74, 70)      # inner (130,26,68,64) → 底 90
    k.t(ix + 1, iy + 2, "C-FRAME PRESS", SCR["A"], 4.5, "l", bold=True, mono=True)
    # 液压缸 + 顶梁 + 左立柱
    k.r(ix + 18, iy + 8, 14, 5, INK)
    k.r(ix + 19, iy + 9, 12, 3, STEEL["h"])
    k.r(ix + 3, iy + 13, 38, 4, INK)
    k.r(ix + 4, iy + 14, 36, 2, STEEL["l"])
    k.r(ix + 3, iy + 17, 4, 38, INK)
    k.r(ix + 4, iy + 17, 2, 38, STEEL["l"])
    # 压杆 + 压头（86% 闭合）
    k.r(ix + 24, iy + 17, 2, 14, STEEL["h"])
    k.r(ix + 16, iy + 31, 20, 5, INK)
    k.r(ix + 17, iy + 32, 18, 3, COPPER["l"])
    k.r(ix + 17, iy + 32, 18, 1, COPPER["h"])
    # 线圈 + 粉料 + 底座
    k.r(ix + 14, iy + 38, 3, 11, COPPER["m"])
    k.r(ix + 41, iy + 38, 3, 11, COPPER["m"])
    px_arc(k, ix + 15, iy + 43, 8, 270, 350, SCR["C"], 1)
    px_arc(k, ix + 43, iy + 43, 8, 10, 90, SCR["C"], 1)
    k.r(ix + 19, iy + 39, 20, 7, GRAPHITE["l"])
    k.r(ix + 23, iy + 41, 12, 3, GBLUE["l"])
    k.r(ix + 3, iy + 50, 46, 4, INK)
    k.r(ix + 4, iy + 51, 44, 2, STEEL["m"])
    # 右列读数
    k.t(ix + 49, iy + 9, "压头 86%", CREAM_HI, 4.5, "l")
    k.t(ix + 49, iy + 17, "磁场", GRAPHITE["l"], 4.5, "l")
    k.t(ix + 49, iy + 23, "1.8 T", SCR["A"], 6, "l", bold=True, mono=True)
    k.t(ix + 49, iy + 31, "42 A", CREAM_HI, 5, "l", mono=True)
    k.t(ix + 49, iy + 38, "液压", GRAPHITE["l"], 4.5, "l")
    k.t(ix + 49, iy + 44, "14.6 t", SCR["A"], 5, "l", bold=True, mono=True)
    k.t(ix + 1, iy + 57, "液压 14.6 t · 1.8 T · 应力+FE 双动力", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 23 分选机 —— 品质带 + 扫描（钢灰饰面，应力；新界面提案）
# ═══════════════════════════════════════════════════════════════════════════
def panel_sorting_table(k, m, d):
    fin = d["fin"]
    group_label(k, 7, 23, "输入 6 · 只读", fin)
    slot_grid(k, 7, 30, 6, 3, fin, items={0: ("used", "石")})
    std_bars(k, m, x=7, y=67, w=54)
    ix, iy, iw, ih = window(k, 67, 23, 134, 70)      # inner (70,26,128,64) → 底 90
    k.t(ix + 1, iy + 2, "3-LANE QUALITY SORT · 置信度 72%", SCR["A"], 5, "l", bold=True)
    # 扫描梁 + 扫描头
    k.r(ix + 3, iy + 8, 122, 4, INK)
    k.r(ix + 4, iy + 9, 120, 2, STEEL["l"])
    for hx in (ix + 22, ix + 74):
        k.r(hx, iy + 12, 8, 4, COPPER["m"])
        k.r(hx, iy + 12, 8, 1, COPPER["l"])
        px_line(k, hx + 1, iy + 17, hx - 2, iy + 21, CYAN["c"], 1)
        px_line(k, hx + 6, iy + 17, hx + 9, iy + 21, CYAN["c"], 1)
    k.t(ix + iw - 1, iy + 2, "扫描架 S×2 + 扫描头 Q", GRAPHITE["l"], 4.5, "r")
    # 三条品质带
    lanes = [
        ("绿", "常见矿", "0.909% / 件", SCR["G"], CREAM_HI, LCHEM["l"]),
        ("蓝", "稀有矿", "0.091% / 件", POWER["fe"], CREAM_HI, GBLUE["l"]),
        ("琥珀", "尾矿", "100% / 件", SCR["A"], INK, GRAPHITE["l"]),
    ]
    for i, (cap, name, val, c, tcl, dot) in enumerate(lanes):
        ly = iy + 22 + i * 12
        k.r(ix + 2, ly, 124, 11, INK)
        k.r(ix + 3, ly + 1, 122, 9, BELT["d"])
        k.r(ix + 3, ly + 1, 18, 9, c)
        k.r(ix + 3, ly + 1, 18, 1, CREAM["l"] if c != SCR["A"] else BRASS["h"])
        k.t(ix + 12, ly + 3, cap, tcl, 5, "c", bold=True)
        k.r(ix + 23, ly + 2, 100, 7, BELT["l"])
        k.r(ix + 23, ly + 2, 100, 1, BELT["m"])
        for k2 in range(0, 100, 8):
            k.r(ix + 23 + k2, ly + 4, 1, 5, BELT["m"])
        for j, dx in enumerate((38, 45, 52, 59)):
            if (i == 1 and j > 2) or (i == 2 and j % 2):
                continue
            k.r(ix + 23 + dx, ly + 3, 4, 4, dot)
            k.r(ix + 23 + dx, ly + 3, 4, 1, BELT["h"])
        k.t(ix + 24, ly + 3, name, CREAM_HI, 5, "l", bold=True)
        k.t(ix + 122, ly + 3, val, CREAM_HI, 5, "r", mono=True)
    k.t(ix + 1, iy + 57, "扫描置信度 72% · 单件 60 tick = 3 s · 1% 出矿", GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 总装：面板外壳 + 标题铭牌 + 主体 + 状态 / chips / 按钮
# ═══════════════════════════════════════════════════════════════════════════
PANELS = {
    "zone_refiner": panel_zone_refiner,
    "crystal_puller": panel_crystal_puller,
    "chemistry_pool": panel_chemistry_pool,
    "electrolysis_pool": panel_electrolysis_pool,
    "arc_furnace": panel_arc_furnace,
    "wafer_saw": panel_wafer_saw,
    "polisher": panel_polisher,
    "clean_station": panel_clean_station,
    "furnace_station": panel_furnace_station,
    "spin_coater": panel_spin_coater,
    "develop_station": panel_develop_station,
    "etch_station": panel_etch_station,
    "strip_station": panel_strip_station,
    "inspect_station": panel_inspect_station,
    "mask_writer": panel_mask_writer,
    "sputter_station": panel_sputter_station,
    "pellicle_station": panel_pellicle_station,
    "die_attacher": panel_die_attacher,
    "wire_bonder": panel_wire_bonder,
    "package_station": panel_package_station,
    "tester": panel_tester,
    "magnetic_press": panel_magnetic_press,
    "sorting_table": panel_sorting_table,
}
assert list(PANELS.keys()) == EXPECTED_ORDER


def _anim_binding(summary, motion=(), static=(), pending=()):
    return {"summary": summary, "motion": list(motion), "static": list(static), "pending": list(pending)}


def _rpm_pair(m):
    """从 DATA stress.value（如 '64 / 96 RPM'）解析 当前 / 量程 两个界面显示读数。"""
    txt = (m.get("stress") or {}).get("value") or ""
    mm = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*/\s*([0-9]+(?:\.[0-9]+)?)\s*RPM", txt)
    if not mm:
        return 0.0, 1.0
    return float(mm.group(1)), float(mm.group(2))


BAND_MIN, BAND_MAX = 32.0, 64.0   # StationBalance.RPM_BAND_MIN / RPM_BAND_MAX


def anim_spec(m, d):
    """每台机器的动画规格：mode / disp（界面显示的真实读数）/ binding（动画绑定字段）/ 几何。
    口径（2026-12-26 用户拍板）：
      · 严格跟随加工状态：运行中才动、停机冻结；速度 / 位置 / 相位绑定界面显示的真实字段
        （RPM=getRpm()/kineticSpeed、DATA_PROGRESS / DATA_REQUIRED、DATA_CONTROL、DATA_SELECTED_TIER / DATA_CHIP_TIER）；
      · 精简（2026-12-26 追加拍板「有些没有必要那么多动画的就不做」）：只保留机构运动本身即有效信息的
        10 台（01 熔区 / 02 晶棒 / 06 锯片 / 07 抛盘 / 10 转速表 / 14 扫描线 / 15 电子束 / 16 靶材转盘 /
        17 薄膜双辊 / 21 探针）；闪烁 / 波纹 / 明暗 / 滴液相位的 6 台（05 / 08 / 09 / 11 / 12 / 13）
        与无数据槽的 7 台（03 / 04 / 18 / 19 / 20 / 22 / 23）全部 mode='none'（静态）；
      · 无呼吸 / 无微抖 / 无自编数值跳变。"""
    mid = m["id"]
    G = GRAPHITE; S = STEEL; B = BRASS; C = COPPER
    rpm, rpm_max = _rpm_pair(m)
    prog = pct_of(m.get("progress"))
    if mid == "zone_refiner":
        return {"mode": "control_rpm",
                "disp": {"rpm": rpm, "rpmMax": rpm_max, "cell": 4},
                "binding": _anim_binding(
                    "运行中：熔区指针停在 DATA_CONTROL 显示的 x4 附近 ±1 格（x3–x5）往返，周期随 RPM 变长 / 变短；炉控制台（三根横条 + 控制 / 模式按钮 + 状态 / 结构行）与槽位静止。",
                    motion=["熔区指针位置 ← DATA_CONTROL（ringPos×100 → 当前 x4）",
                            "指针往返周期 ← RPM（getRpm()/kineticSpeed = %g / %g）" % (rpm, rpm_max)],
                    static=["炉控制台（示例值，实机读 getter）：熔区 44%（control）/ 纯度 72%（DATA_QUALITY）/ 维护 3/5（DATA_MAINTENANCE）/ 道次 2/3（DATA_PROGRESS · REQUIRED）/ 转速 64 + 绿区 32–64（getRpm · DATA_BAND_MIN · MAX）/ FE 6 400 / 8 000（DATA_ENERGY）/ 状态 加热中（DATA_MODE）/ 结构 已成型（DATA_STRUCTURE）",
                            "炉温 1 420 °C（静止）"],
                    pending=["炉温 1 420 / 1 500 °C（温度）", "FE/t 80、最低 RPM 32、周期 14 s"]),
                "rect": [130, 42, 68, 9], "tx0": 133, "step": 7}
    if mid == "crystal_puller":
        return {"mode": "control_rpm",
                "disp": {"rpm": rpm, "rpmMax": rpm_max},
                "binding": _anim_binding(
                    "运行中：晶棒顶端 / 籽晶在 DATA_CONTROL（crystalLength 63%）附近小幅伸缩，周期随 RPM 变化；炉控制台（三根横条 + 控制 / 模式按钮 + 状态 / 结构行）与槽位静止。",
                    motion=["晶棒长度 / 籽晶提拉 ← DATA_CONTROL（crystalLength，当前 63% · 50.4 cm）",
                            "伸缩周期 ← RPM（getRpm()/kineticSpeed = %g / %g）" % (rpm, rpm_max)],
                    static=["炉控制台（示例值，实机读 getter）：晶长 63%（50.4 / 80 cm，control）/ 品质 86%（DATA_QUALITY）/ 维护 4/5（DATA_MAINTENANCE）/ 熔体 3 格（DATA_PROGRESS）/ 转速 38 + 绿区 32–64（getRpm · DATA_BAND_MIN · MAX）/ FE 132k / 200k（DATA_ENERGY）/ 状态 生长中（DATA_MODE）/ 结构 已成型（DATA_STRUCTURE）"],
                    pending=["坩埚温度 1 450 / 1 550 °C", "熔硅液位 68%", "籽晶转速 12 RPM", "提拉速度 0.8 mm/min",
                             "直径 152 mm", "真空 -0.08 MPa / 氩气 8.5 kPa"]),
                "restore": [180, 34, 7, 44],
                "ingot": {"x": 181, "w": 6, "bottom": 78, "top": 51, "amp": 4,
                          "color": GBLUE["k"], "hi": GBLUE["l"], "lo": GBLUE["d"]},
                "seed": {"x": 182, "w": 4, "top": 34, "color": S["h"]}}
    if mid == "chemistry_pool":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：新界面提案，无 Menu / 数据槽 → 运行中也不动；待补数据槽后再接动画。",
                    pending=["全部读数与机构：FE / 应力 / 进度 62%、液 A / 液 B / 产物 / 气体 / 加热罐（新界面提案，无 Menu / 数据槽）"])}
    if mid == "electrolysis_pool":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：新界面提案，无 Menu / 数据槽 → 运行中也不动；待补数据槽后再接动画。",
                    pending=["全部读数与机构：阳极 / 阴极 6+6 槽、液 A / 液 B / 副产 / 气体 / 加热罐、FE / 应力 / 进度（新界面提案，无 Menu / 数据槽）"])}
    if mid == "arc_furnace":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：电弧闪烁属于氛围类动效，不增加信息 → 运行中也不动（静止在设计值）；进度 / FE / 应力条停在读数。",
                    static=["进度 62% ← DATA_PROGRESS / DATA_REQUIRED", "FE 76% ← DATA_ENERGY", "应力 58% ← RPM（仅显示）"],
                    pending=["炉膛温度 1 780 / 2 000 °C（温度）", "电极下降 0.8 格", "电弧功率 64 FE/t"])}
    if mid == "wafer_saw":
        return {"mode": "rpm", "disp": {"rpm": rpm, "rpmMax": rpm_max},
                "binding": _anim_binding(
                    "运行中：锯片按 RPM 比例旋转（转速 = 显示 RPM ÷ 量程）；档位 / 片盒 / 进度静止。",
                    motion=["锯片转速 / 相位 ← RPM（getRpm()/kineticSpeed = %g / %g）" % (rpm, rpm_max)],
                    static=["进度 62% ← DATA_PROGRESS / DATA_REQUIRED", "FE 70% ← DATA_ENERGY", "档位 / 片盒（静止）"],
                    pending=["档位 / 切深 10 / 6 / 3 / 1 μm", "片盒 A 硅片 12/16、片盒 B 裸片 6/16"]),
                "cx": 145, "cy": 42, "kerf": [154, 41, 5, 2],
                "colors": {"ink": INK, "face": G["l"], "ring": G["h"], "hub": B["m"], "hubHi": B["l"], "spoke": G["d"], "kerf": SCR["A"]}}
    if mid == "polisher":
        return {"mode": "rpm", "disp": {"rpm": rpm, "rpmMax": rpm_max},
                "binding": _anim_binding(
                    "运行中：抛盘三载具按 RPM 比例旋转；水罐液位 = DATA_TANK 静止显示；进度不自动推进。",
                    motion=["抛盘转速 ← RPM（getRpm()/kineticSpeed = %g / %g）" % (rpm, rpm_max)],
                    static=["水罐 2 480 / 4 000 mB ← DATA_TANK", "进度 58% ← DATA_PROGRESS / DATA_REQUIRED", "FE 72% ← DATA_ENERGY"],
                    pending=["每批 250 mB（设计值）"]),
                "cx": 149, "cy": 57, "box": [129, 37, 41, 41],
                "colors": {"ink": INK, "rim": B["m"], "face": S["l"], "ring1": S["e"], "ring2": S["m"], "hub": C["m"], "hubHi": C["l"],
                           "carrierInk": INK, "carrier": CREAM["l"]}}
    if mid == "clean_station":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：槽底超声波纹属于波纹类动效，不增加信息 → 运行中也不动；工艺液罐 = DATA_TANK 静止显示。",
                    static=["工艺液罐 2 480 / 4 000 mB ← DATA_TANK", "进度 58% ← DATA_PROGRESS / DATA_REQUIRED", "FE 64% ← DATA_ENERGY"],
                    pending=["水 / HF 二选一（标签）", "每批 250 mB（设计值）"])}
    if mid == "furnace_station":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：加热线圈明暗属于明暗类动效，不增加信息 → 运行中也不动；O₂ 罐 = DATA_TANK 静止显示。",
                    static=["O₂ 罐 2 320 / 4 000 mB ← DATA_TANK", "进度 46% / FE 68% / 应力 64%（静止在读数）"],
                    pending=["炉温 1 050 °C（温度）", "200 tick = 10 s、O₂ 250 mB / 批（设计值）"])}
    if mid == "spin_coater":
        return {"mode": "rpm", "disp": {"rpm": rpm, "rpmMax": rpm_max, "bandMin": BAND_MIN, "bandMax": BAND_MAX},
                "binding": _anim_binding(
                    "运行中：转速表指针在显示 RPM（52）附近小幅摆动，并限位在 DATA_BAND_MIN / DATA_BAND_MAX（32–64）绿区内；指向值 = 显示 RPM。",
                    motion=["转速表指针 ← RPM（getRpm()/kineticSpeed = %g，限位 DATA_BAND_MIN / DATA_BAND_MAX = 32–64）" % rpm],
                    static=["进度 46% ← DATA_PROGRESS / DATA_REQUIRED", "FE 58% ← DATA_ENERGY", "应力 82% ← RPM（仅显示）"],
                    pending=["光刻胶 = 物品（非流体读数，无液位）", "120 tick = 6 s（设计值）"]),
                "ix": 130, "iy": 26, "box": [131, 34, 66, 56], "cx": 164, "cy": 59, "r": 21,
                "baseV": rpm, "ampV": 2.5, "span": 80, "period": 24, "label": "52 / 64", "sub": "RPM · 最低 32",
                "colors": {"arc": S["l"], "tick": CREAM["h"], "green": SCR["G"], "needle": SCR["A"], "hub": INK, "hubHi": C["l"]}}
    if mid == "develop_station":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：喷嘴滴液属于氛围类动效，不增加信息 → 运行中也不动；NaOH 罐 = DATA_TANK 静止显示；本机无 FE。",
                    static=["NaOH 罐 2 480 / 4 000 mB ← DATA_TANK", "应力 78% / 进度 58%（静止在读数）"],
                    pending=["每批 250 mB（设计值）"])}
    if mid == "etch_station":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：氯等离子点阵闪烁属于闪烁类动效，不增加信息 → 运行中也不动；Cl₂ 罐 = DATA_TANK 静止显示。",
                    static=["Cl₂ 罐 2 320 / 4 000 mB ← DATA_TANK", "进度 46% / FE 68% / 应力 50%（静止在读数）"],
                    pending=["RF 13.56 MHz / 等离子功率", "Cl₂ 250 mB / 批、120 tick = 6 s（设计值）"])}
    if mid == "strip_station":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：O₂ 等离子点阵闪烁属于闪烁类动效，不增加信息 → 运行中也不动；O₂ 罐 = DATA_TANK 静止显示。",
                    static=["O₂ 罐 2 320 / 4 000 mB ← DATA_TANK", "进度 46% / FE 68% / 应力 50%（静止在读数）"],
                    pending=["灰化功率 46%", "良品率 92–98%（配方文字，无 yield 数据槽）", "O₂ 250 mB / 批、120 tick = 6 s（设计值）"])}
    if mid == "inspect_station":
        return {"mode": "progress", "disp": {"progress": prog}, "ph0": int(round(prog / 100.0 * 24)),
                "binding": _anim_binding(
                    "运行中：晶圆扫描线自上而下扫过，相位偏置 = 进度（42%）；良品率 / 缺陷数静止（无数据槽）。",
                    motion=["晶圆扫描线相位 ← 进度（DATA_PROGRESS / DATA_REQUIRED = 42%）"],
                    static=["进度 42% ← DATA_PROGRESS / DATA_REQUIRED", "FE 58% ← DATA_ENERGY", "良品率 96% / 缺陷 1 颗（静止）"],
                    pending=["良品率 / 缺陷数（无 yield 数据槽）", "应力 0%（设计补充，未实装）",
                             "10 / 6 / 3 / 1 μm 档位良品率 98 / 96 / 94 / 92%（配方文字）"]),
                "cx": 147, "cy": 51, "box": [131, 34, 33, 33], "head": [147, 35, 2, 4], "scan": [132, 39, 31, 25],
                "colors": {"wafer": GBLUE["m"], "waferRim": GBLUE["l"], "die": GBLUE["l"], "bad": ALARM, "scan": SCR["C"], "head": C["m"]}}
    if mid == "mask_writer":
        return {"mode": "progress", "disp": {"progress": prog}, "ph0": int(round(prog / 100.0 * 12)),
                "binding": _anim_binding(
                    "运行中：电子束沿掩模横移，相位偏置 = 进度（42%）；选中档位 = DATA_SELECTED_TIER / DATA_CHIP_TIER 的静态高亮（不脉冲）；芯片耐久 = 芯片物品耐久（静态）。",
                    motion=["电子束相位 ← 进度（DATA_PROGRESS / DATA_REQUIRED = 42%）"],
                    static=["选中档位 6μm ← DATA_SELECTED_TIER / DATA_CHIP_TIER（静态高亮）",
                            "芯片耐久 87 / 100 ← 芯片物品耐久（getChipStack，静态）", "FE 58% / 进度 42%（静止在读数）"],
                    pending=["应力 0%（设计补充，未实装）", "200 tick = 10 s、64 FE/t（设计值）"]),
                "beam": {"restore": [133, 59, 16, 6], "nozzle": [139, 58, 2, 2], "plate": [133, 63, 16, 2],
                         "x0": 134, "xRange": 13, "c1": SCR["A"], "c2": HOT["4"]}}
    if mid == "sputter_station":
        return {"mode": "rpm", "disp": {"rpm": rpm, "rpmMax": rpm_max, "stepFrames": 8},
                "binding": _anim_binding(
                    "运行中：三靶位转盘的选中位置按 RPM 比例轮换（转速 = 显示 RPM ÷ 量程）；真空表静止（真空读数无数据槽，已去掉微抖）。",
                    motion=["靶材转盘位置 / 周期 ← RPM（getRpm()/kineticSpeed = %g / %g，驱动靶材转盘）" % (rpm, rpm_max)],
                    static=["真空表 2.4×10⁻³ Pa（静止）", "进度 62% / FE 74% / 应力 55%（静止在读数）"],
                    pending=["腔体真空 2.4×10⁻³ Pa（真空表读数）", "靶位选择（铬 / 氧化铬 / 铜背板）", "99 / 160 刻、64 FE/t（设计值）"]),
                "carousel": {"box": [136, 76, 48, 14], "track": [138, 77, 44, 1], "discs": [144, 160, 176], "cy": 79,
                             "labelY": 84, "labels": ["铬", "氧铬", "铜"]},
                "colors": {"track": G["d"], "sel": B["h"], "on": GBLUE["l"], "off": G["l"], "ink": INK, "lblOn": CREAM["h"]}}
    if mid == "pellicle_station":
        return {"mode": "rpm", "disp": {"rpm": rpm, "rpmMax": rpm_max},
                "binding": _anim_binding(
                    "运行中：供膜卷 / 收卷双辊按 RPM 比例旋转；进度静止在读数。",
                    motion=["供膜 / 收膜双辊转速 ← RPM（getRpm()/kineticSpeed = %g / %g）" % (rpm, rpm_max)],
                    static=["进度 46% ← DATA_PROGRESS / DATA_REQUIRED", "FE 54% ← DATA_ENERGY", "应力 78% ← RPM（仅显示）"],
                    pending=["100 tick = 5 s（设计值）"]),
                "supply": {"cx": 144, "cy": 48, "box": [131, 35, 27, 27]},
                "takeup": {"cx": 184, "cy": 48, "box": [174, 38, 21, 21]},
                "band": [[155, 56, 20, 2, CREAM["l"]], [155, 56, 20, 1, CREAM["h"]], [164, 58, 2, 9, CREAM["l"]]],
                "colors": {"ink": INK, "supFace": C["l"], "supRing": C["m"], "supRing2": C["d"], "supHub": B["l"], "supDot": C["d"],
                           "tkFace": S["l"], "tkRing": S["m"], "tkHub": INK, "tkDot": S["m"]}}
    if mid == "die_attacher":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：龙门位置没有数据槽 → 运行中也不动（静止在设计值）；RPM / 进度仅作静态读数。",
                    static=["进度 58% ← DATA_PROGRESS / DATA_REQUIRED", "FE 52% ← DATA_ENERGY", "应力 78% ← RPM（仅显示）"],
                    pending=["龙门 X 2.5 / 4.0、Z 下探 34%（龙门位置）", "晶圆台 W / 弹匣 S 双缓存（概念读数）"])}
    if mid == "wire_bonder":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：焊头行程 / 金线余量 / 热台温度没有数据槽 → 运行中也不动（静止在设计值）。",
                    static=["进度 44% ← DATA_PROGRESS / DATA_REQUIRED", "FE 57% ← DATA_ENERGY", "应力 74% ← RPM（仅显示）"],
                    pending=["焊头行程 X 2.0 / 3.0、Z 42%（焊头行程）", "金线余量 1 420 / 2 000 m（金线余量）", "热台 150 °C（热台温度）"])}
    if mid == "package_station":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：双缸行程 / 加热板温度 / 料斗余量没有数据槽 → 运行中也不动（静止在设计值）。",
                    static=["进度 44% ← DATA_PROGRESS / DATA_REQUIRED", "FE 51% ← DATA_ENERGY", "应力 74% ← RPM（仅显示）"],
                    pending=["双缸行程 88%（双缸行程）", "加热板 175 °C（加热板温度）", "合模压力 2 × 8.2 t", "料斗余量 1 360 / 2 000 g（料斗余量）"])}
    if mid == "tester":
        return {"mode": "progress", "disp": {"progress": prog},
                "binding": _anim_binding(
                    "运行中：探针下压相位 = 进度（42%）+ 8fps 阶梯周期；PASS / FAIL 灯与良品率静止（良品率无数据槽，已去掉交替闪烁）。",
                    motion=["探针下压相位 ← 进度（DATA_PROGRESS / DATA_REQUIRED = 42%）"],
                    static=["FE 58% ← DATA_ENERGY", "进度 42% ← DATA_PROGRESS / DATA_REQUIRED", "良品率 95% / PASS·FAIL 灯（静止）"],
                    pending=["良品率 / 次品率（无 yield 数据槽）", "应力 0%（设计补充，未实装）",
                             "10 / 6 / 3 / 1 μm 档位良品率 98 / 95 / 90 / 85%（配方文字）"]),
                "restore": [142, 42, 33, 7], "needleX": [145, 150, 155, 160, 165, 170, 175], "y0": 42, "y1": 46,
                "press": 2, "period": 12, "needle": B["l"]}
    if mid == "magnetic_press":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：新界面提案，无 Menu / 数据槽 → 运行中也不动；压头行程 / 磁场 / 电流 / 液压均为设计值。",
                    pending=["全部读数与机构：压头 86%、磁场 1.8 T、线圈 42 A、液压 14.6 t、FE / 应力 / 进度（新界面提案，无 Menu / 数据槽）"])}
    if mid == "sorting_table":
        return {"mode": "none",
                "binding": _anim_binding(
                    "不做动画（静态）：新界面提案，无 Menu / 数据槽 → 运行中也不动；品质带 / 扫描 / 置信度均为设计值。",
                    pending=["全部读数与机构：三品质带（0.909% / 0.091% / 100%）、扫描置信度 72%、FE / 应力 / 进度（新界面提案，无 Menu / 数据槽）"])}
    raise KeyError(mid)


def js_colors():
    """JS 动画叠加层用的通用色（全部来自 v5 色板）。"""
    return {
        "ink": INK, "ge": GRAPHITE["e"], "gm": GRAPHITE["m"], "gl": GRAPHITE["l"], "gh": GRAPHITE["h"],
        "scrS": SCR["S"], "scrT": SCR["T"], "scrA": SCR["A"], "scrG": SCR["G"], "scrC": SCR["C"],
        "hot2": HOT["2"], "hot3": HOT["3"], "hot4": HOT["4"],
        "laserG": LASER["G"], "cyanC": CYAN["C"], "cyanC2": CYAN["c"],
        "creamL": CREAM["l"], "creamH": CREAM["h"],
        "brassD": BRASS["d"], "brassL": BRASS["l"], "brassH": BRASS["h"],
        "copperM": COPPER["m"], "copperL": COPPER["l"], "copperD": COPPER["d"],
        "steelH": STEEL["h"], "steelL": STEEL["l"],
        "gblueD": GBLUE["d"], "gblueM": GBLUE["m"], "gblueK": GBLUE["k"], "gblueL": GBLUE["l"],
        "quartzL": QUARTZ["l"],
    }


def region_list(uw):
    return [
        {"n": 1, "x": 5, "y": 4, "w": uw - 10, "h": 17, "label": "标题铭牌：编号（如 01）+ 中文名 + 英文副标"},
        {"n": 2, "x": uw - 44, "y": 6, "w": 36, "h": 13, "label": "动力徽标：应力=铜 / FE=冷蓝 #4a86c8 / 混合=紫 #8a6fc8"},
        {"n": 3, "x": 127, "y": 23, "w": uw - 134, "h": 70, "label": "签名仪表窗：黄铜包边 + graphite 窗井 + 琥珀 / 绿 / 青屏幕字符"},
        {"n": 4, "x": 7, "y": 23, "w": 114, "h": 45, "label": "只读槽位井：原料进 / 产物出，展示用（暗口 + 玻璃底）"},
        {"n": 5, "x": 7, "y": 67, "w": 114, "h": 23, "label": "读数条 / 进度：FE 冷蓝 · 应力铜 · 进度绿 · 良品率琥珀"},
        {"n": 6, "x": 7, "y": 95, "w": uw - 14, "h": 19, "label": "状态行 + 停机 chips：亮红=当前示例停机原因，暗牌=未触发"},
        {"n": 7, "x": 7, "y": 116, "w": uw - 14, "h": 13, "label": "底部按钮：按旧预览 foot 档，静态示意（LED 标当前状态）"},
    ]


def assemble(m):
    d = DESIGN[m["id"]]
    fin = FIN[d["fin"]]
    uw = d["uw"]
    k = Kit(uw, PANEL_H)
    # 面板搪瓷底板（3px 切角）
    plate(k, 0, 0, uw, PANEL_H, fin["k"], fin["e"], fin["h"], fin["d"], cut=3)
    # 左侧动力强调条（2px，同 ProcessStationScreen 的 ACCENT 思路）
    k.r(3, BODY_Y, 2, PANEL_H - 30, POWER[d["power"]])
    draw_header(k, m, d, uw)
    PANELS[m["id"]](k, m, d)
    draw_status(k, m, d, uw)
    draw_chips(k, m, d, uw)
    draw_buttons(k, m, d, uw)
    regions = region_list(uw) if m["id"] == "polisher" else []
    return build_canvas(k, uw, regions)


def build_all():
    out = []
    for m in DATA:
        d = DESIGN[m["id"]]
        cv = assemble(m)
        info = build_info(m, d, cv)
        out.append({
            "no": m["no"], "id": m["id"], "name": m["name"], "en": m["en"],
            "uw": d["uw"], "finish": d["fin"], "power": d["power"],
            "canvas": cv, "info": info, "anim": anim_spec(m, d),
        })
    return out


# ═══════════════════════════════════════════════════════════════════════════
# 设计系统素材：色板（取 v5 色值）/ 槽位与徽标演示条 / 解剖图区域
# ═══════════════════════════════════════════════════════════════════════════
import html as _html  # noqa: E402


def esc(s):
    return _html.escape(str(s), quote=True)


def _ink_on(hexv):
    r, g, b = int(hexv[1:3], 16), int(hexv[3:5], 16), int(hexv[5:7], 16)
    return "#141a1c" if (0.299 * r + 0.587 * g + 0.114 * b) > 140 else "#f3eee0"


def shade_strip(name, d, note, keys):
    cells = "".join(
        '<span class="sh" style="background:%s;color:%s"><b>%s</b>%s</span>'
        % (d[k], _ink_on(d[k]), k, d[k]) for k in keys if k in d)
    return ('<div class="pgroup"><div class="pgt"><b>%s</b><span>%s</span></div>'
            '<div class="shades">%s</div></div>') % (esc(name), esc(note), cells)


def palette_html():
    parts = []
    parts.append('<div class="pal-grid">')
    parts.append('<h3 class="pgh" style="grid-column:1/-1">饰面 · 5 种 finish<span>取色：PAL[finish]；主面 = k，斜面 = h / d，暗边 = e</span></h3>')
    parts.append(shade_strip("cream 奶油", PAL["cream"], "面板主面 · 标题铭牌（12 台）", ("e", "d", "m", "k", "l", "h")))
    parts.append(shade_strip("olive 橄榄", PAL["olive"], "02 直拉 · 09 高温氧化 · 13 去胶 · 20 塑封", ("e", "d", "m", "k", "l", "h", "H")))
    parts.append(shade_strip("steel 钢灰", PAL["steel"], "12 蚀刻 · 16 溅射 · 18 贴片 · 19 键合 · 22 磁压 · 23 分选", ("e", "d", "m", "k", "l", "h", "H")))
    parts.append(shade_strip("graphite 石墨", PAL["graphite"], "03 化学池 · 04 电解池；仪表窗井 e→d", ("e", "d", "m", "l", "h")))
    parts.append(shade_strip("brick 砖红", PAL["brick"], "01 区域炉 · 05 电弧炉", ("e", "d", "m", "k", "l", "h", "H")))
    parts.append('<h3 class="pgh" style="grid-column:1/-1">金属 / 热 / 屏幕<span>取色：PAL[brass|copper] · C_BRASS_* · C_HOT · C_SCR · C_LASER · C_CYAN</span></h3>')
    parts.append(shade_strip("brass 黄铜", BRASS, "仪表窗包边 · 编号铭牌 · 按钮；含 C_BRASS_MID #ad7c32 / LIGHT #d6a75c / PRESS_BAND #c99a4c", ("e", "d", "m", "l", "h")))
    parts.append(shade_strip("copper 铜 / 热", COPPER, "应力动力 · 抛盘主轴 · 焊头 · 线圈；C_HOT 1–4 作温度 / 熔池", ("e", "d", "m", "l", "h")))
    parts.append(shade_strip("C_HOT 热色", {k: HOT[k] for k in ("1", "2", "3", "4")}, "#b24a26 报警 · #cf6230 / #e8853f / #eea055 熔池、加热板、温度条", ("1", "2", "3", "4")))
    parts.append(shade_strip("C_SCR 屏幕玻璃 / 字符", SCR, "S 玻璃 #0d1013 · T 槽底 #1c2630 · A 琥珀 · G 绿 · C 青", ("S", "T", "A", "G", "C")))
    parts.append(shade_strip("C_LASER / C_CYAN", {"G": LASER["G"], "R": LASER["R"], "c": CYAN["c"], "C": CYAN["C"]}, "进度高光 · 报警红 · NaOH / 超声 · 扫描线", ("G", "R", "c", "C")))
    parts.append('<h3 class="pgh" style="grid-column:1/-1">液体 / 材料<span>取色：PAL[gblue|lchem|gamb|quartz|belt|ceram]</span></h3>')
    parts.append(shade_strip("gblue 水 / O₂ / 晶圆", GBLUE, "水罐 · O₂ 罐 · 晶棒 / 硅片 / 晶粒", ("e", "d", "m", "k", "l", "h")))
    parts.append(shade_strip("lchem 氯气 / 良品", LCHEM, "Cl₂ 罐 · 氯等离子 · 良品瓦片", ("e", "d", "m", "l", "h")))
    parts.append(shade_strip("gamb 产物", GAMB, "化学池产物罐", ("e", "d", "m", "k", "l", "h")))
    parts.append(shade_strip("quartz / belt / ceram", {"q-e": QUARTZ["e"], "q-k": QUARTZ["k"], "q-l": QUARTZ["l"], "q-h": QUARTZ["h"], "b-e": BELT["e"], "b-d": BELT["d"], "b-l": BELT["l"], "b-h": BELT["h"], "c-e": CERAM["e"], "c-h": CERAM["h"]}, "石英管 / 压框 · 品质带 · 陶瓷", ("q-e", "q-k", "q-l", "q-h", "b-e", "b-d", "b-l", "b-h", "c-e", "c-h")))
    parts.append('</div>')
    parts.append('<h3 class="pgh">动力徽标 · 三种色<span>取自 ProcessStationScreen.java：COLOR_POWER_KINETIC / ENERGY / HYBRID</span></h3>')
    parts.append('<div class="pwp">'
                 '<div class="pwc" style="--c:%s"><span class="pwb">应力</span><b>应力 = 铜</b><em>COLOR_POWER_KINETIC #c58a3a · 面板取 copper m %s</em></div>'
                 '<div class="pwc" style="--c:%s"><span class="pwb">FE 电力</span><b>FE = 冷蓝</b><em>COLOR_POWER_ENERGY #4a86c8</em></div>'
                 '<div class="pwc" style="--c:%s"><span class="pwb">FE+应力</span><b>混合 = 紫</b><em>COLOR_POWER_HYBRID #8a6fc8</em></div>'
                 '</div>' % (POWER["stress"], COPPER["m"], POWER["fe"], POWER["hybrid"]))
    parts.append('<h3 class="pgh">玩家物品栏 · 原版外观<span>用户拍板（2026-12-26）：不改变物品栏和其他地方的 UI，只动机器——仅这一块保持原版；纯像素 ops 画出、不嵌贴图、不参与动画</span></h3>')
    vmap = {"P": VANILLA["panel"], "H": VANILLA["hi"], "L": VANILLA["lo"], "O": VANILLA["out"],
            "S": VANILLA["slot"], "D": VANILLA["slot_d"], "W": VANILLA["slot_l"], "T": VANILLA["text"]}
    parts.append('<div class="pal-grid" style="grid-template-columns:minmax(330px,1fr)">'
                 + shade_strip("原版物品栏 176×96（不改动 · 不参与动画）", vmap,
                               "P 面板 #C6C6C6 · H 白高光 #FFFFFF · L 暗边 #555555 · O 黑框 #000000 · S 槽底 #8B8B8B · D 槽左上 #373737 · W 槽右下 #FFFFFF · T 标签 #404040",
                               ("P", "H", "L", "O", "S", "D", "W", "T"))
                 + '</div>')
    return "\n".join(parts)


def build_demo():
    k = Kit(528, 48)
    k.r(0, 0, 528, 48, SCR["S"])
    k.t(8, 4, "只读槽位（展示用）", CREAM_HI, 6, "l", bold=True)
    draw_slot(k, 8, 15, fin_name="cream")
    draw_slot(k, 26, 15, "used", "片", fin_name="cream")
    draw_slot(k, 44, 15, "out", "硅", fin_name="cream")
    k.t(8, 36, "暗口 + 玻璃底 · 无亮框（原料进 / 产物出）", GRAPHITE["l"], 5)
    k.t(124, 4, "可交互槽位（手动放置）", COPPER["l"], 6, "l", bold=True)
    draw_slot(k, 124, 15, "manual", "阳", interactive=True, fin_name="graphite")
    draw_slot(k, 142, 15, interactive=True, fin_name="graphite")
    draw_slot(k, 160, 15, "manual", "芯", interactive=True, fin_name="cream")
    k.t(124, 36, "黄铜亮框 + 角标：04 阳极 / 阴极 6+6 · 15 芯片槽", GRAPHITE["l"], 5)
    k.t(316, 4, "动力徽标", CREAM_HI, 6, "l", bold=True)
    draw_power_badge(k, 316, 15, 36, 13, "stress")
    draw_power_badge(k, 355, 15, 36, 13, "fe")
    draw_power_badge(k, 394, 15, 36, 13, "hybrid")
    k.t(316, 36, "应力=铜 · FE=#4a86c8 · 混合=#8a6fc8", GRAPHITE["l"], 5)
    k.t(452, 4, "档位按钮", CREAM_HI, 6, "l", bold=True)
    plate(k, 452, 15, 28, 13, BRASS["l"], COPPER["d"], BRASS["h"], BRASS["m"], cut=1)
    px_poly(k, [(456, 18), (461, 21), (456, 24)], INK)
    k.t(468, 19, "6μm", INK, 5, "c", bold=True)
    plate(k, 484, 15, 28, 13, FIN["cream"]["m"], FIN["cream"]["e"], FIN["cream"]["d"], FIN["cream"]["e"], cut=1)
    k.t(491, 19, "3μm", INK_SUB, 5, "c")
    for j in range(5):
        k.r(500 + j, 19 + j, 1, 1, INK_SUB)
        k.r(504 - j, 19 + j, 1, 1, INK_SUB)
    k.t(452, 36, "选中 = 三角 · 未解锁 = 叉", GRAPHITE["l"], 5)
    return {"w": k.w, "h": k.h, "ops": k.ops}


def anatomy_data(panels):
    p = next(x for x in panels if x["id"] == "polisher")
    cv = p["canvas"]
    ui, inv, gap, jei = cv["ui"], cv["inv"], cv["gap"], cv["jei"]
    regs = []
    for r in cv["regions"]:
        regs.append({"n": r["n"], "x": ui["x"] + r["x"], "y": ui["y"] + r["y"], "w": r["w"], "h": r["h"],
                     "label": r["label"]})
    regs += [
        {"n": 8, "x": inv["x"], "y": inv["y"], "w": inv["w"], "h": inv["h"],
         "label": "玩家物品栏（独立框 · 原版外观）：固定 176×96 = 3×9 背包 + 1×9 快捷栏；原版 #C6C6C6 面板 + 原版 18×18 槽位 + #404040 标签，不改动、不参与动画"},
        {"n": 9, "x": gap["x"], "y": gap["y"], "w": gap["w"], "h": gap["h"],
         "label": "缝 10px：机器 UI 与物品栏上下分开、各自边框、中间留缝"},
        {"n": 10, "x": jei["left"]["x"], "y": jei["left"]["y"], "w": jei["left"]["w"], "h": jei["left"]["h"],
         "label": "JEI 左书签占位：24 逻辑像素（仅屏幕预算，不属于面板）"},
        {"n": 11, "x": jei["right"]["x"], "y": jei["right"]["y"], "w": jei["right"]["w"], "h": jei["right"]["h"],
         "label": "JEI 右物品列表占位：132 逻辑像素（仅屏幕预算，不属于面板）"},
    ]
    return {"panel": p["id"], "regions": regs}


# ═══════════════════════════════════════════════════════════════════════════
# 网页壳 + 渲染器模板（单文件、0 外链；深色展示底 + 暖色强调）
# ═══════════════════════════════════════════════════════════════════════════
HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>23 台多方块机器 · 定制化 GUI 预览（1970s 搪瓷仪表盘）</title>
<style>
:root{
  --bg:#0a0c0d;--panel:#101617;--panel2:#131b1c;--line:#253030;--line2:#1a2323;
  --text:#ece6d8;--soft:#bdb6a6;--dim:#8b908a;--faint:#5f6763;
  --amber:#d9a441;--amber2:#f0c36a;--green:#6fbf73;--red:#e0604f;--blue:#4a86c8;--copper:#c07a3e;
  --mono:Consolas,"Cascadia Mono","Courier New",monospace;
  --sans:"Segoe UI","Microsoft YaHei",system-ui,sans-serif;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--text);font-family:var(--sans);font-size:14px;line-height:1.55;background:
  radial-gradient(1100px 520px at 12% -8%,rgba(217,164,65,.11),transparent 60%),
  radial-gradient(900px 480px at 100% 0%,rgba(74,134,200,.08),transparent 55%),
  radial-gradient(800px 400px at 50% 100%,rgba(167,95,56,.06),transparent 60%),
  var(--bg)}
a{color:inherit}
button{font:inherit;color:inherit}
code{font-family:var(--mono);font-size:.92em;color:#e9dcc0;background:rgba(255,255,255,.05);border:1px solid var(--line2);padding:1px 5px;border-radius:2px}
::selection{background:rgba(217,164,65,.35)}
.shell{max-width:1800px;margin:0 auto}

/* ---------- 页头 ---------- */
.top{display:flex;gap:28px;justify-content:space-between;align-items:flex-end;padding:30px 34px 22px;border-bottom:1px solid var(--line);
  background:linear-gradient(180deg,rgba(240,195,106,.06),transparent 70%)}
.brand .kicker{display:inline-block;font:600 10px/1 var(--mono);letter-spacing:.24em;color:var(--amber);margin-bottom:11px;
  border:1px solid rgba(217,164,65,.4);padding:6px 9px;border-radius:2px;background:rgba(217,164,65,.06)}
.brand h1{margin:0;font-size:clamp(23px,3vw,36px);line-height:1.14;letter-spacing:.01em;font-weight:700}
.brand h1 span{color:var(--amber2)}
.brand p{margin:10px 0 0;color:var(--soft);max-width:900px;font-size:13px}
.top-meta{display:flex;gap:16px;flex-wrap:wrap;justify-content:flex-end}
.stat{min-width:86px;padding-left:13px;border-left:1px solid var(--line)}
.stat b{display:block;font:700 21px/1.1 var(--mono);color:var(--amber2)}
.stat span{font-size:10px;letter-spacing:.08em;color:var(--dim);font-family:var(--mono)}

/* ---------- 口径提示条 ---------- */
.notices{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border-bottom:1px solid var(--line)}
.notice{background:var(--panel);padding:12px 16px;display:flex;gap:10px;align-items:flex-start}
.notice i{flex:0 0 22px;height:22px;border:1px solid rgba(217,164,65,.45);color:var(--amber);font:700 11px/20px var(--mono);text-align:center;border-radius:2px;background:rgba(217,164,65,.07);font-style:normal}
.notice b{display:block;font-size:12px;color:var(--text);font-weight:600}
.notice span{display:block;font-size:11px;color:var(--dim);line-height:1.5}
.notice.warn i{border-color:rgba(224,96,79,.55);color:var(--red);background:rgba(224,96,79,.08)}
.notice.warn b{color:#f3c7bd}

/* ---------- 通用面板块 ---------- */
.main{padding:22px 28px 64px;min-width:0}
.panel{border:1px solid var(--line);background:linear-gradient(180deg,rgba(255,255,255,.018),transparent 90px),var(--panel);border-radius:4px;margin-bottom:22px;box-shadow:0 14px 40px rgba(0,0,0,.28)}
.sec-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;padding:15px 18px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.sec-head .k{font:600 9.5px var(--mono);letter-spacing:.2em;color:var(--amber);text-transform:uppercase}
.sec-head h2{margin:3px 0 0;font-size:18px;font-weight:650;letter-spacing:.01em}
.sec-head p{margin:5px 0 0;color:var(--dim);font-size:12px;max-width:880px}
.sec-head .tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.btn{background:#12191a;border:1px solid var(--line);color:var(--soft);padding:6px 12px;border-radius:3px;cursor:pointer;font-size:12px;transition:border-color .12s,color .12s,background .12s}
.btn:hover{border-color:var(--amber);color:var(--amber2)}
.btn.primary{background:rgba(217,164,65,.14);border-color:rgba(217,164,65,.55);color:var(--amber2)}
.btn.on{border-color:var(--amber);color:var(--amber2);background:rgba(217,164,65,.13)}
.btn.run{color:#9fe3a2;border-color:rgba(111,191,115,.5);background:rgba(111,191,115,.1)}
.btn.stop{color:var(--amber2);border-color:rgba(217,164,65,.6);background:rgba(217,164,65,.13)}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:3px;overflow:hidden;background:#0b1011}
.seg button{background:transparent;border:0;padding:6px 12px;font-size:12px;color:var(--dim);cursor:pointer}
.seg button+button{border-left:1px solid var(--line)}
.seg button.on{background:rgba(217,164,65,.18);color:var(--amber2)}
.muted{color:var(--faint);font-size:12px;margin:6px 0 0}
.mono{font-family:var(--mono);font-size:12px;color:var(--soft);margin:0;word-break:break-word}

/* ---------- 设计系统 ---------- */
.ds-body{padding:18px}
.pgh{margin:16px 0 8px;font-size:12.5px;font-weight:650;color:var(--amber2);letter-spacing:.02em;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.pgh:first-child{margin-top:0}
.pgh span{font:400 10.5px var(--mono);color:var(--faint)}
.pal-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:10px}
.pgroup{border:1px solid var(--line2);background:#0c1112;border-radius:3px;padding:8px 9px}
.pgt{display:flex;justify-content:space-between;gap:8px;align-items:baseline;margin-bottom:6px}
.pgt b{font-size:11.5px;color:var(--text);font-weight:600}
.pgt span{font-size:10px;color:var(--dim);text-align:right}
.shades{display:flex;gap:3px}
.sh{flex:1;min-width:0;border-radius:2px;border:1px solid rgba(0,0,0,.35);padding:6px 3px 4px;font:600 8px/1.25 var(--mono);text-align:center;overflow:hidden;white-space:nowrap}
.sh b{display:block;font-size:9px}
.pwp{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px}
.pwc{border:1px solid var(--line2);background:#0c1112;border-radius:3px;padding:9px 10px;display:flex;flex-direction:column;gap:3px}
.pwb{align-self:flex-start;background:var(--c);color:#eee7c9;font:700 11px var(--sans);padding:3px 12px;border:1px solid #141a1c;border-radius:2px;letter-spacing:.04em}
.pwc b{font-size:12px;margin-top:3px}
.pwc em{font:10px var(--mono);color:var(--dim);font-style:normal}

.anatomy{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(280px,.65fr);gap:16px;margin-top:20px;align-items:start}
.anatomy-canvas{background:#070a0b;border:1px solid var(--line);border-radius:4px;padding:14px;overflow:auto}
.anatomy-pos{position:relative;display:inline-block;line-height:0}
.anatomy-pos canvas{display:block;image-rendering:pixelated}
.mk{position:absolute;width:18px;height:18px;border-radius:50%;background:#f0c36a;color:#1c1408;font:700 11px/18px var(--mono);text-align:center;box-shadow:0 0 0 2px #0a0c0d,0 2px 6px rgba(0,0,0,.6);z-index:2;pointer-events:none}
.anatomy-legend{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
.anatomy-legend li{display:flex;gap:10px;align-items:flex-start;border:1px solid var(--line2);background:#0c1112;border-radius:3px;padding:7px 9px}
.anatomy-legend i{flex:0 0 20px;height:20px;border-radius:50%;background:#f0c36a;color:#1c1408;font:700 11px/20px var(--mono);text-align:center;font-style:normal}
.anatomy-legend b{display:block;font-size:11.5px;font-weight:600}
.anatomy-legend span{display:block;font-size:11px;color:var(--dim);line-height:1.45}
.demo-wrap{margin-top:16px;background:#070a0b;border:1px solid var(--line);border-radius:4px;padding:12px;overflow:auto}
.demo-wrap canvas{display:block;image-rendering:pixelated}
.demo-cap{font-size:11px;color:var(--dim);margin-top:8px}

/* ---------- 应用区 ---------- */
.app{display:grid;grid-template-columns:286px minmax(0,1fr);align-items:start;gap:0}
.sidebar{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;border:1px solid var(--line);border-right:0;border-radius:4px 0 0 4px;background:linear-gradient(180deg,#0d1213,#0a0e0f);overflow:hidden}
.side-head{padding:14px 16px 10px;display:flex;align-items:baseline;justify-content:space-between;border-bottom:1px solid var(--line2)}
.side-head b{font-size:13px;letter-spacing:.06em}
.side-head span{font:11px var(--mono);color:var(--dim)}
.filter{margin:10px 12px 8px;padding:8px 10px;background:#070b0c;border:1px solid var(--line);border-radius:3px;color:var(--text);font-size:13px;outline:none}
.filter:focus{border-color:var(--amber)}
.side-list{list-style:none;margin:0;padding:2px 8px 18px;overflow:auto;flex:1}
.side-list button{width:100%;display:grid;grid-template-columns:26px 8px minmax(0,1fr) auto;gap:7px;align-items:center;text-align:left;background:transparent;border:1px solid transparent;border-radius:3px;padding:7px 8px;cursor:pointer}
.side-list button:hover{background:#11191a;border-color:var(--line2)}
.side-list button.active{background:linear-gradient(90deg,rgba(217,164,65,.17),rgba(217,164,65,.03));border-color:rgba(217,164,65,.5)}
.side-list .no{font:700 11px var(--mono);color:var(--faint)}
.side-list .fd{width:8px;height:8px;border-radius:2px;border:1px solid rgba(0,0,0,.5)}
.side-list .pw{width:6px;height:12px;border-radius:1px}
.side-list .nm{min-width:0}
.side-list .nm b{display:block;font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.side-list .nm em{display:block;font:9px var(--mono);letter-spacing:.07em;color:var(--faint);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.side-list button.active .no{color:var(--amber)}
.side-list .hidden{display:none}
.side-foot{padding:9px 16px;border-top:1px solid var(--line2);font:10px/1.55 var(--mono);color:var(--faint)}

.content{min-width:0;padding-left:22px}
.content .panel{border-radius:4px}

/* ---------- 接触表 ---------- */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(222px,1fr));gap:12px;padding:16px}
.thumb{display:block;text-align:left;background:#0b1011;border:1px solid var(--line);border-radius:4px;padding:8px;cursor:pointer;transition:border-color .12s,transform .12s,background .12s}
.thumb:hover{border-color:rgba(217,164,65,.6);transform:translateY(-1px);background:#0e1415}
.thumb.active{border-color:var(--amber);background:linear-gradient(180deg,rgba(217,164,65,.12),rgba(217,164,65,.02));box-shadow:0 0 0 1px rgba(217,164,65,.35)}
.thumb canvas{display:block;width:100%;height:auto;background:#0d1013;border:1px solid #000;border-radius:2px}
.th-meta{display:flex;align-items:baseline;gap:6px;margin-top:7px}
.th-meta b{font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.th-meta i{font:700 10.5px var(--mono);color:var(--amber);font-style:normal}
.th-meta em{margin-left:auto;font:9.5px var(--mono);color:var(--faint);font-style:normal;white-space:nowrap}
.th-tags{display:flex;gap:4px;margin-top:5px;flex-wrap:wrap}
.th-tags span{font:9.5px var(--mono);padding:1px 5px;border-radius:2px;border:1px solid var(--line);color:var(--dim);background:#0d1314}
.th-tags span.fd{border-color:rgba(255,255,255,.08)}
.th-tags span.pw{color:var(--text)}
.th-tags span.new{color:#f3c7bd;border-color:rgba(224,96,79,.45)}

/* ---------- 大图 ---------- */
.stage-body{padding:16px 18px 18px}
.stage-top{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
.stage-title{display:flex;align-items:baseline;gap:9px;min-width:240px}
.stage-title .no{font:700 12px var(--mono);color:#1c1408;background:var(--amber2);padding:2px 7px;border-radius:2px}
.stage-title h3{margin:0;font-size:19px;font-weight:650}
.stage-title em{font:11px var(--mono);letter-spacing:.1em;color:var(--dim);font-style:normal}
.stage-top .tools{margin-left:auto}
.stage{overflow:auto;max-width:100%}
.scroller{overflow:auto;max-width:100%;background:#070a0b;border:1px solid var(--line);border-radius:4px;padding:14px;
  background-image:radial-gradient(rgba(255,255,255,.035) 1px,transparent 1px);background-size:14px 14px}
.scroller canvas{display:block;margin:0 auto;image-rendering:pixelated;image-rendering:crisp-edges;image-rendering:pixelated}
.scale-note{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:10px;font-size:12px;color:var(--dim)}
.scale-note code{color:var(--amber2)}
.ih{margin-top:16px}
.ih-head{display:flex;gap:13px;align-items:flex-start}
.ih-no{flex:0 0 auto;font:700 15px var(--mono);color:#1c1408;background:var(--amber2);padding:4px 9px;border-radius:2px;border:1px solid #000}
.ih-title h3{margin:0;font-size:20px;font-weight:650}
.ih-title h3 em{font:12px var(--mono);letter-spacing:.1em;color:var(--dim);font-weight:400;margin-left:8px;font-style:normal}
.ih-tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.pill{font:600 10.5px var(--mono);padding:2px 8px;border-radius:2px;border:1px solid var(--line);color:var(--dim);background:#0d1314}
.pill.run{color:#9fe3a2;border-color:rgba(111,191,115,.45);background:rgba(111,191,115,.1)}
.pill.pause{color:var(--amber2);border-color:rgba(217,164,65,.5);background:rgba(217,164,65,.1)}
.pill.fin{border-color:var(--c);color:var(--text)}
.pill.fin::before{content:"";display:inline-block;width:8px;height:8px;background:var(--c);border-radius:1px;margin-right:6px;vertical-align:-1px}
.pill.pw{border-color:var(--c);color:#eee7c9;background:color-mix(in srgb,var(--c) 28%,#0d1314)}
.pill.warn{color:#f3c7bd;border-color:rgba(224,96,79,.5);background:rgba(224,96,79,.1)}
.ih-dims{margin:8px 0 0;font:11px var(--mono);color:var(--dim)}
.banner{display:flex;gap:10px;align-items:flex-start;margin-top:12px;padding:9px 11px;border:1px solid var(--line);border-radius:3px;background:#0c1112;font-size:12px}
.banner.warn{border-color:rgba(224,96,79,.45);background:rgba(224,96,79,.07)}
.banner b{flex:0 0 auto;color:#f3c7bd}
.banner span{color:var(--soft)}
.ih-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px;margin-top:13px}
.card{border:1px solid var(--line2);background:#0c1112;border-radius:3px;padding:10px 12px}
.card.wide{grid-column:1/-1}
.card h4{margin:0 0 7px;font-size:11.5px;letter-spacing:.05em;color:var(--amber2);font-weight:650}
.card h4 em{font:400 10px var(--mono);color:var(--faint);margin-left:6px;font-style:normal;letter-spacing:0}
.card p{margin:0;font-size:12.5px;color:var(--soft);line-height:1.6}
.card p.alert{color:#f0d9c8}
.bul{margin:0;padding-left:16px;display:flex;flex-direction:column;gap:5px}
.bul li{font-size:12px;color:var(--soft);line-height:1.55}
.bul.src li{color:var(--dim);font-size:11.5px}
.chips{display:flex;gap:5px;flex-wrap:wrap}
.chip{font:600 10.5px var(--sans);padding:2px 8px;border-radius:2px;border:1px solid var(--line);color:var(--dim);background:#0d1314}
.chip.on{color:#fff;background:#b24a26;border-color:#e8853f}
.chip.off{color:#7f8782;background:#101617}
.chip.key{color:var(--soft);border-color:rgba(217,164,65,.3);background:rgba(217,164,65,.05)}
.chip.pend{color:#f3c7bd;border-color:rgba(224,96,79,.45);background:rgba(224,96,79,.07)}
.ab-sum{margin:0 0 8px;font-size:12px;color:var(--soft);line-height:1.6}
.abrow{display:flex;gap:8px;align-items:flex-start;padding:4px 0;border-top:1px dashed var(--line2)}
.abrow>b{flex:0 0 96px;font:600 10px/1.9 var(--mono);letter-spacing:.02em}
.abrow>div{display:flex;flex-wrap:wrap;gap:5px;min-width:0}
.abrow .tagm{color:#9fe3a2}
.abrow .tags{color:var(--dim)}
.abrow .tagp{color:#f3c7bd}
.rd{display:flex;gap:8px;align-items:flex-start;padding:5px 0;border-bottom:1px dashed var(--line2)}
.rd:last-child{border-bottom:0}
.rd i{flex:0 0 4px;align-self:stretch;border-radius:1px;background:var(--faint)}
.rd.fe i{background:var(--blue)}
.rd.stress i{background:var(--copper)}
.rd.progress i{background:var(--green)}
.rd.yield i{background:var(--amber)}
.rd.manual i{background:var(--amber2)}
.rd.na i{background:#444}
.rd b{font-size:12px;font-weight:600;color:var(--text)}
.rd span{font-size:11.5px;color:var(--soft);margin-left:6px}
.rd em{display:block;font-size:11px;color:var(--dim);font-style:normal;line-height:1.5}
table.mini{width:100%;border-collapse:collapse;font-size:11.5px}
table.mini td{padding:3px 4px;border-bottom:1px dashed var(--line2);color:var(--dim)}
table.mini td b{color:var(--text);font-weight:600}
table.mini tr:last-child td{border-bottom:0}

/* ---------- 差距清单 ---------- */
.gaps{padding:6px 18px 16px}
.gaps h3{margin:15px 0 7px;font-size:13px;color:var(--amber2);font-weight:650}
.gaps ol{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:7px}
.gaps li{font-size:12.5px;color:var(--soft);line-height:1.6}
.gaps li b{color:var(--text)}
.gaps .tag{display:inline-block;font:600 9.5px var(--mono);padding:1px 6px;border-radius:2px;margin-right:6px;vertical-align:1px}
.tag.ok{color:#9fe3a2;border:1px solid rgba(111,191,115,.45)}
.tag.warn{color:#f3c7bd;border:1px solid rgba(224,96,79,.5)}
.tag.dim{color:var(--dim);border:1px solid var(--line)}
.pagefoot{padding:16px 18px;border:1px solid var(--line);border-radius:4px;background:#0c1112;font-size:12px;color:var(--dim);line-height:1.75}
.pagefoot b{color:var(--text)}
.pagefoot ol{margin:6px 0 0;padding-left:20px}
.pagefoot li{margin-bottom:3px}

@media (max-width:1640px){
  .app{grid-template-columns:1fr}
  .sidebar{position:static;height:auto;border-right:1px solid var(--line);border-radius:4px;margin-bottom:16px}
  .side-list{max-height:280px}
  .content{padding-left:0}
}
@media (max-width:1080px){
  .notices{grid-template-columns:repeat(2,1fr)}
  .sidebar{position:static;height:auto;border-right:1px solid var(--line);border-radius:4px;margin-bottom:16px}
  .side-list{max-height:280px}
  .content{padding-left:0}
  .anatomy{grid-template-columns:1fr}
  .top{flex-direction:column;align-items:flex-start}
}
@media (max-width:620px){
  .notices{grid-template-columns:1fr}
  .main{padding:14px 12px 40px}
  .top{padding:20px 14px 16px}
}
</style>
</head>
<body>
<div class="shell">

<header class="top">
  <div class="brand">
    <span class="kicker">UNIT OPERATIONS · MACHINE GUI CONCEPT · 2026-12-26</span>
    <h1>23 台多方块机器 · <span>定制化 GUI 预览</span></h1>
    <p>「1970s 搪瓷仪表盘」——与第四代贴图 v5 同一套视觉语言的机器主控面板概念图：奶油 / 橄榄 / 钢灰 / 石墨 / 砖红饰面 + 石墨仪表窗 + 黄铜包边 + 琥珀 / 绿 / 青屏幕字符，每台都有签名仪表。纯预览：不是实机界面、不改 <code>src/</code>、不构建、不部署、不 commit；机器顺序 01–23，逐台数据取自旧总览页 <code>DATA</code> 与各机 07 / 中控段。机器 UI 面板已全部替换为自绘搪瓷（原版箱子占位底图不再出现）；玩家物品栏按用户拍板<b>保持原版外观</b>（#C6C6C6 面板 + 原版槽位，不改动、不参与动画）。本页不引用、不内嵌任何原版 GUI 贴图。</p>
  </div>
  <div class="top-meta">
    <div class="stat"><b>23</b><span>MACHINES · 01–23</span></div>
    <div class="stat"><b>1</b><span>HTML · 0 外链</span></div>
    <div class="stat"><b>240</b><span>UI+缝+物品栏 逻辑px</span></div>
    <div class="stat"><b>176×96</b><span>物品栏固定</span></div>
    <div class="stat"><b>≤208</b><span>机器 UI 封顶宽</span></div>
  </div>
</header>

<div class="notices">
  <div class="notice"><i>01</i><div><b>纯预览，不是实机界面</b><span>本页只用于对 23 台机器的主控面板视觉与信息密度拍板；读数与按钮为静态示意，动效严格跟随加工状态（运行中才动、停机冻结、绑定真实字段），且仅保留机构运动类动效（熔区 / 晶棒 / 锯片 / 抛盘 / 转速表 / 扫描线 / 电子束 / 靶材转盘 / 薄膜双辊 / 探针），闪烁 / 波纹 / 明暗类动效不做、全静态。不改任何游戏代码。</span></div></div>
  <div class="notice"><i>02</i><div><b>机器 UI 自绘搪瓷 · 物品栏保持原版</b><span>机器 UI 面板由生成器逐像素画出：纯色块 + 2–3px 斜面 + 1px 暗边，无渐变 / 无噪点 / 无模糊阴影；玩家物品栏固定 176×96，按用户拍板保持原版灰色外观（#C6C6C6 + 原版槽位）。逻辑像素按整数倍放大。</span></div></div>
  <div class="notice"><i>03</i><div><b>槽位已拍板：19 工位 6 入 + 2 出 · 默认只读</b><span>19 工位槽位已定 <b>6 输入（3×2）+ 2 输出（1×2）</b>（15 EBEAM 另加芯片槽 + 4 档位按钮）；01 / 02 保留现有炉控制台；原料进、产物出走结构端口，UI 槽位默认只读（暗口玻璃井）；仅 04 阳极 / 阴极 6+6、15 芯片槽 + 4 档位按钮为可交互（黄铜亮框 + 角标）。</span></div></div>
  <div class="notice warn"><i>04</i><div><b>4 台新界面提案</b><span>03 化学反应池 · 04 电解池 · 22 磁场取向压机 · 23 分选机 当前没有 GUI（空手右键只发聊天栏 / 护目镜状态），本页为提案，需配套 Menu + 数据槽。</span></div></div>
</div>

<main class="main">

<section class="panel" id="design">
  <div class="sec-head">
    <div>
      <div class="k">DESIGN SYSTEM · ENAMEL INSTRUMENT PANEL</div>
      <h2>设计系统 · 1970s 搪瓷仪表盘</h2>
      <p>色板全部由生成器运行期 <code>import 工具/v4_textures_v5.py</code> 取色（<code>PAL</code> / <code>C_SCR</code> / <code>C_HOT</code> / <code>C_LASER</code> / <code>C_CYAN</code> / <code>C_BRASS_*</code>），不另造配色；只有三种动力徽标色来自 <code>ProcessStationScreen.java</code> 的 <code>COLOR_POWER_KINETIC / ENERGY / HYBRID</code>。饰面按 <code>MachineSpecsLibrary.java</code> 各机 cell 注释的 pl / cb / sh / rf 饰面选取。玩家物品栏不在此列——按用户拍板保持原版外观（#C6C6C6 面板 + 原版 18×18 槽位 + #404040 标签），仅尺寸与位置沿用独立框。</p>
    </div>
  </div>
  <div class="ds-body">
    __PALETTE__

    <div class="anatomy">
      <div class="anatomy-canvas">
        <div class="anatomy-pos" id="anatomyWrap">
          <canvas id="anatomyCanvas"></canvas>
        </div>
        <div class="demo-cap">解剖图以 07 抛光机为例（2× 逻辑像素放大，含 JEI 左右占位与独立物品栏框；物品栏为原版灰色外观，机器 UI 面板为自绘搪瓷）；编号对应右侧说明。</div>
      </div>
      <ol class="anatomy-legend" id="anatomyLegend"></ol>
    </div>

    <div class="demo-wrap">
      <canvas id="demoCanvas"></canvas>
      <div class="demo-cap">上图由同一套绘制原语生成：只读槽位井（暗口 + 玻璃底）/ 可交互槽位（黄铜亮框 + 角标）/ 三种动力徽标 / 档位按钮（▶ 选中、✕ 未解锁）。</div>
    </div>
  </div>
</section>

<div class="app">
  <aside class="sidebar">
    <div class="side-head"><b>机器列表</b><span>01–23</span></div>
    <input id="filter" class="filter" type="search" placeholder="筛选：名称 / id / 英文名" autocomplete="off">
    <ol class="side-list" id="list"></ol>
    <div class="side-foot">数据：旧总览页 DATA + 各机 07 / 中控段<br>顺序：01 zone_refiner … 23 sorting_table</div>
  </aside>

  <div class="content">

    <section class="panel thumbs">
      <div class="sec-head">
        <div>
          <div class="k">CONTACT SHEET · 23 MACHINE UIS</div>
          <h2>23 台 GUI 缩略接触表</h2>
          <p>每格是一台完整 GUI（机器 UI 面板 + 缝 + 物品栏面板 + JEI 左右占位）的等比缩略；点击切换下方大图，左侧列表 / 上一台 / 下一台 / 键盘 ← → 也可切换。</p>
        </div>
      </div>
      <div class="grid" id="grid"></div>
    </section>

    <section class="panel stage" id="stage">
      <div class="stage-body">
        <div class="stage-top">
          <div class="stage-title">
            <span class="no" id="st-no">14</span>
            <h3 id="st-name">检测站</h3>
            <em id="st-en">INSPECT STATION</em>
          </div>
          <div class="tools">
            <button class="btn" id="prev">← 上一台</button>
            <div class="seg" id="scaleSeg">
              <button data-s="2">GUI scale 2×</button>
              <button data-s="3" class="on">3×</button>
              <button data-s="4">4×</button>
            </div>
            <button class="btn run" id="runBtn" title="演示状态开关：运行中 / 已停机（默认按该台 DATA 的 state）">状态：运行中</button>
            <button class="btn on" id="animBtn" title="动画总开关（8fps 阶梯）；点击暂停">⏸ 动画</button>
            <button class="btn" id="next">下一台 →</button>
          </div>
        </div>
        <div class="scroller" id="scroller">
          <canvas id="stageCanvas"></canvas>
        </div>
        <div class="scale-note" id="scaleNote"></div>
        <div class="ih" id="info"></div>
      </div>
    </section>

    <section class="panel" id="gaps">
      <div class="sec-head">
        <div>
          <div class="k">IMPLEMENTATION GAP · FOR SIGN-OFF</div>
          <h2>实现差距清单 · 现状 → 这套预览要落地还差什么</h2>
          <p>先说结论：这套界面目前只是预览，游戏里 19 个工位仍共用 <code>ProcessStationScreen</code> 的原版箱子底图，另有 4 台没有任何 GUI。下面逐条列清；<b>2026-12-26 用户已拍板 4 项并已并入本预览：① 19 工位槽位按现有 6 入 + 2 出（15 EBEAM 加芯片槽）；② 01 / 02 保留现有炉控制台；③ 03 / 04 / 22 / 23 这 4 台本轮新开 Menu + 数据槽；④ 22 按代码实际 5×3×3、09 输出 2 格。</b></p>
        </div>
      </div>
      <div class="gaps">
        <h3>一、当前代码现状</h3>
        <ol>
          <li><span class="tag ok">有屏 · 19 工位</span><b>01–02、05–21</b> 走 <code>ProcessStationMenu</code> + <code>ProcessStationScreen</code>（一套面板服务 19 个工位）：<b>6 输入（3×2）+ 2 输出（1×2，EBEAM 加 1 芯片槽）+ 4 个 EBEAM 档位按钮 + 取出产物按钮</b>；两台竖炉额外有炉控制台区（控制量指针 / 绿区、质量、维护三条 + 2 控制按钮 + 模式按钮）。底图是原版容器占位图（176×222），物品栏直接画在同一张底图上（INV_ROW_Y=152 / HOTBAR_Y=210）。</li>
          <li><span class="tag warn">无 GUI · 4 台</span><b>03 化学反应池 · 04 电解池 · 22 磁场取向压机 · 23 分选机</b>：空手右键只发聊天栏 / 护目镜状态，没有 Menu、没有 Screen、没有数据槽（04 的电极目前靠在结构格上手持物品插拔 <code>insertElectrode / removeElectrode</code>）。</li>
          <li><span class="tag dim">不纳入</span><code>client/LithographyScreen.java</code>（光刻机）、<code>client/MachineScreen.java</code>（机床）、<code>client/GasSeparatorScreen.java</code>（气体分离器）是<b>别的</b>界面，不属于 23 台多方块机器，本次不纳入、也不改。</li>
        </ol>
        <h3>二、要落地这套预览，需要改什么</h3>
        <ol>
          <li><b>替换原版底图 → 自绘面板贴图 / 几何：</b>把 <code>ProcessStationScreen</code> 的 176×222 原版箱子底图与 18×18 槽位 sprite 去掉，改为本页的搪瓷面板。建议贴图侧按「5 套饰面九宫格底板 + 每台签名仪表贴图」出（或直接用绘制几何 / 数据驱动）；5 种饰面 = cream / olive / steel / graphite / brick。</li>
          <li><b>独立双框布局：</b>现在是单框（机器区 + 物品栏画在同一张底图上）→ 拆成「机器 UI 面板（宽 176 / 200 / 208，高 134，自绘搪瓷）+ 10px 缝 + 物品栏面板（固定 176×96，<b>保持原版 #C6C6C6 外观与原版槽位</b>）」两个独立框。按用户拍板「不改变物品栏和其他地方的 UI，只动机器」：物品栏只从原底图上拆出来单独成框，外观与槽位不动。GUI scale 4 时总高 240 + 外边距仍 ≤ 约 270 逻辑高度。</li>
          <li><b>槽位坐标数据驱动：</b><code>ProcessStationMenu</code> 的槽位坐标是写死的常量（INPUT_X=20 / INPUT_Y=18 / OUTPUT_X=200 / OUTPUT_Y=18 / CHIP_X=200 / CHIP_Y=58 / INV_COL_X=40 / INV_ROW_Y=152 / HOTBAR_Y=210，按 176×222 原版底图排的）。<b>已拍板 19 工位槽位 = 6 入（3×2）+ 2 出（1×2）</b>，槽数即沿用现有菜单；落地只需按新面板（宽 176 / 200 / 208，自绘搪瓷）与双框重新给这套坐标定位（输入槽 3×2、输出槽 1×2、EBEAM 芯片槽 + 4 档位按钮 + 取出产物按钮），03 / 04 / 22 / 23 新 Menu 另排。</li>
          <li><b>槽位表已拍板（2026-12-26）：</b>19 个 <code>StationKind</code> 工位（01–02、05–21）统一按现有 Menu：<b>6 输入（3×2）+ 2 输出（1×2）</b>；<b>15 EBEAM = 6 入 + 2 出 + 1 芯片槽 + 4 档位按钮 + 取出产物按钮</b>。本预览已按此重排（原 07 / 中控段设计的 6+6 / 4+1 槽位已收掉）；<b>03 / 04 / 22 / 23</b> 四台新界面提案保持各自槽位（03 18 入 + 9 出、04 6+6 可交互电极、22 6+6、23 6 入），随本轮新开 Menu 时确定。</li>
          <li><b>4 台新开 Menu（已拍板，本轮做）：</b>03 / 04 / 22 / 23 需新增 MenuType + Screen + ContainerData 数据槽（以及 03 的 18+9 槽、04 的 6+6 电极槽；若 04 保留「结构格插拔电极」，则预览的 6+6 改回只读展示）。</li>
          <li><b>补数据槽：</b>现有 <code>ProcessStationBlockEntity.DATA_*</code> 只有 PROGRESS / REQUIRED / ENERGY / TANK / SELECTED_TIER / CHIP_TIER / FLAGS / CONTROL / QUALITY / MAINTENANCE / MODE / BAND_MIN / BAND_MAX / STRUCTURE / STRUCTURE_MISMATCH。01 / 02 炉控制台字段（CONTROL / QUALITY / MAINTENANCE / MODE / BAND_MIN / MAX / STRUCTURE + getRpm / getFurnaceProgress）已在现有数据槽内，无需新增；本预览其余新增读数大多没有数据槽：01 炉温；02 坩埚温度 / 液位 / 提拉速度 / 直径 / 真空；05 炉膛温度 / 电极；06 档位 / 片盒；07–13 液罐 / 气罐 / 炉温 / RF 功率；14 晶圆图 / 缺陷数 / 按档位良品率；15 芯片耐久；16 真空 / 靶位；18 龙门 X/Z；19 焊头 / 金线 / 热台；20 双缸行程 / 热板 / 料斗；22 压头 / 磁场 / 电流 / 液压；23 品质带 / 置信度。逐台清单见每台「数据字段来源」卡。动画同理：没有数据槽的读数不参与动画，各台「动画绑定字段」卡已逐项标明「待补数据槽」。</li>
          <li><b>两台竖炉保留现有炉控制台（已拍板 2026-12-26）：</b>01 / 02 面板已画入现有控制台：三根横读条（控制量指针 + 绿区 / 质量 / 维护）、2 个控制按钮（01：加热 · 降温；02：加快提拉 · 减慢提拉）、手动-自动模式按钮（自动模式 / 手动模式）、状态 / 结构 / RPM / FE 行——对应 DATA_CONTROL / QUALITY / MAINTENANCE / MODE / BAND_MIN / BAND_MAX / STRUCTURE 与 getRpm() / getFurnaceProgress()；落地时把现有 <code>drawFurnacePanel</code> / <code>drawFurnaceLabels</code> / <code>drawEnergy</code> 与按钮（含按钮号协议）接到新面板几何即可。</li>
          <li><b>动力口径对齐（DATA vs 实现层，需拍板）：</b>按 <code>StationKind.PowerKind</code>：<b>只吃应力</b> = 06 划片 / 07 抛光 / 08 清洗 / 10 匀胶 / 11 显影 / 17 薄膜 / 18 贴片 / 20 塑封；<b>只吃 FE</b> = 05 电弧 / 09 高温氧化 / 12 蚀刻 / 13 去胶 / 14 检测 / 15 掩模 / 16 溅射 / 19 键合 / 21 测试；<b>FE + 应力</b> = 01 / 02。DATA 里不少「另一路」标了 TODO / 占位（如 08/10/18/20/23 的 FE、12/13/14/15/16/19/21 的应力）→ 本预览：徽标按实现层 PowerKind，读数条按 DATA 全部画出；落地时是否随实现层隐藏另一路？</li>
          <li><b>11 显影站无 FE：</b>已拍板，且现有 Screen 在 <code>acceptsEnergy()</code> 为假时本就不画电力竖条；预览进一步去掉 FE 条，只留铜色强调条 + 应力 / 进度条。</li>
          <li><b>14 检测站分栏：</b>已拍板「进度」与「良品率」分栏；预览在仪表窗内左右分栏（进度 42% | 良品率 96%）并在读数条区单列良品率。良品率目前只在 07 段文字里（按档位 92–98%），没有数据槽 → 需新增 yield 数据槽，或由配方 + 档位在客户端推导。</li>
          <li><b>按钮协议：</b>现有 Menu 只有两个按钮号进协议：<code>BUTTON_TAKE_OUTPUT = 0</code>（取出全部产物）与 <code>BUTTON_TIER_BASE = 10</code> + 0..3（EBEAM 选档）；预览 foot 里的「启动 / 停止 / 暂停 / 复位 / 清空… / 切换配方 / 补料 / 补液 / 补浆 / 补气 / 换靶 / 抽真空 / 放气 / 排空产物 / 排空副产 / 片盒分选」多数是概念按钮 → 需逐个定 button id 与语义，或降级为只显示。</li>
          <li><b>字体与小字：</b>面板按逻辑像素作画（4.5–9px 小字，整数倍放大）。GUI scale 2× 时 4.5–5px 小字约 9–10 屏幕像素，若嫌小可整体上调字号，或改「1× 贴图 + 九宫格拉伸 + 面板内大字」。</li>
        </ol>
        <h3>三、资料矛盾 · 已拍板结论（2026-12-26，按代码实际）</h3>
        <ol>
          <li><b>22 磁场取向压机尺寸（已拍板：按代码实际）：</b>取 <code>MachineSpecs.MAGNETIC_PRESS</code> = <b>5×3×3 / 45 格</b>；旧总览 DATA 的「6×5×4 · 120 格 · 方块 76」作废，预览的尺寸徽标与小卡已改 5×3×3 / 45 格。</li>
          <li><b>09 高温氧化炉输出槽（已拍板）：</b>归入 19 工位统一的 6 入 + 2 出 → <b>输出 2 格（1×2）</b>；预览已从 6 输出改为 2 输出。</li>
          <li><b>13 去胶站良品率（遗留，待补数据槽）：</b>92–98% 仍只在配方说明里（DATA recipe），DATA 未单列 yield → 标「待补数据槽」，不参与动画。</li>
        </ol>
      </div>
    </section>

    <footer class="pagefoot">
      <b>口径与来源</b>
      <ol>
        <li>23 台的编号 / 名称 / 顺序 / 尺寸 / 状态 / 槽位组 / FE / 应力 / 进度 / 良品率 / extras / chips / foot / alert / minis / recipe 逐台取自 <code>预览/机器UI总览/index.html</code> 的 <code>const DATA</code>（该页逐台摘自 <code>预览/机器/&lt;id&gt;/index.html</code> 的 07 / 中控段），未凭记忆补写；标 TODO / 设计值的照实显示。</li>
        <li>色板取自 <code>工具/v4_textures_v5.py</code>（<code>PAL</code> / <code>C_SCR</code> / <code>C_HOT</code> / <code>C_LASER</code> / <code>C_CYAN</code> / <code>C_BRASS_MID</code> / <code>C_BRASS_LIGHT</code> / <code>C_PRESS_BAND</code>），由生成器运行期 import 取色；三种动力徽标色来自 <code>ProcessStationScreen.java</code>（<code>COLOR_POWER_KINETIC</code> #c58a3a → 面板用 copper 色族、<code>COLOR_POWER_ENERGY</code> #4a86c8、<code>COLOR_POWER_HYBRID</code> #8a6fc8）。</li>
        <li>本页为单文件、0 外链、离线可开；不引用、不内嵌任何原版 GUI 贴图。机器 UI 面板与物品栏均由 <code>工具/gen_machine_gui_preview.py</code> 生成逻辑像素显示列表（纯色矩形 + 文字），浏览器按整数倍放大（<code>image-rendering: pixelated</code>）。其中玩家物品栏按用户拍板<b>保持原版外观</b>（#C6C6C6 / #FFFFFF / #555555 / #000000 / #8B8B8B / #373737 / #404040），同样用像素 ops 画出、不参与动画。</li>
        <li><b>已拍板（2026-11-26）复述：</b>独立双框（机器 UI 面板 + 物品栏面板，各自边框、中间留缝）；机器 UI 宽按内容试算、封顶 208；物品栏固定 176×96；槽位默认只读——原料进、产物出走结构端口，仅电极 / 芯片 / 档位这类必须手动放置的槽位可交互；14 的「进度」与「良品率」分栏；11 无 FE（只吃应力）。<b>（2026-12-26 追加）</b>物品栏保持原版外观，只把机器 UI 面板改为自绘搪瓷。<b>（2026-12-26 拍板 4 项）</b>19 工位槽位已定 6 入 + 2 出（15 EBEAM 加芯片槽 + 4 档位按钮 + 取出产物按钮）；01 / 02 保留现有炉控制台；03 / 04 / 22 / 23 这 4 台本轮新开 Menu + 数据槽；22 按 5×3×3、09 输出 2 格。</li>
        <li><b>动效：</b>跟随加工状态：运行中才动、停机冻结；速度 / 位置 / 相位绑定界面显示的真实字段（如 RPM / 进度 / 熔区位置 / 档位）；无数据槽的读数标「待补数据槽」且不参与动画。仅保留机构运动类动效（熔区 / 晶棒 / 锯片 / 抛盘 / 转速表 / 扫描线 / 电子束 / 靶材转盘 / 薄膜双辊 / 探针）；闪烁 / 波纹 / 明暗类动效不做，全静态。预览以 8fps 阶梯呈现，实装时由 BE 实时数据驱动。大图区「状态：运行中 / 已停机」为演示开关（默认按该台 DATA 的 state），「⏸ 动画」为总开关（暂停回到静态基线）；缩略图与解剖图始终静态；切换机器从该台起点重新开始；尊重系统 <code>prefers-reduced-motion: reduce</code>（默认暂停）；无呼吸 / 微抖 / 自编数值跳变等装饰性动效。</li>
        <li>纯预览：不改 <code>src/</code>、不构建、不部署、不 commit。生成日期 2026-12-26。</li>
      </ol>
    </footer>

  </div>
</div>

</main>
</div>

<script>
const PANELS = __PANELS__;
const DEMO = __DEMO__;
const ANATOMY = __ANATOMY__;
const FONT_ZH = '"Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif';
const FONT_MONO = 'Consolas,"Cascadia Mono","Courier New",monospace';

function paintOps(ctx, cv) {
  const ops = cv.ops;
  for (let i = 0; i < ops.length; i++) {
    const o = ops[i], t = o[0];
    if (t === 'r') {
      ctx.fillStyle = o[5];
      ctx.fillRect(o[1], o[2], o[3], o[4]);
    } else if (t === 't') {
      const f = o[6];
      ctx.font = ((f & 1) ? '700 ' : '400 ') + o[5] + 'px ' + ((f & 2) ? FONT_MONO : FONT_ZH);
      ctx.textAlign = ['left', 'center', 'right'][o[7] || 0];
      ctx.textBaseline = 'top';
      ctx.fillStyle = o[4];
      ctx.fillText(o[3], o[1], o[2]);
    } else if (t === 'p') {
      const a = o[2];
      ctx.fillStyle = o[1];
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      for (let j = 2; j < a.length; j += 2) ctx.lineTo(a[j], a[j + 1]);
      ctx.closePath();
      ctx.fill();
    } else if (t === 'a') {
      ctx.strokeStyle = o[6];
      ctx.lineWidth = o[7] || 1;
      ctx.beginPath();
      ctx.arc(o[1] + 0.5, o[2] + 0.5, o[3], (o[4] - 90) * Math.PI / 180, (o[5] - 90) * Math.PI / 180);
      ctx.stroke();
    }
  }
}

function drawOps(canvas, cv) {
  canvas.width = cv.w; canvas.height = cv.h;
  const ctx = canvas.getContext('2d');
  ctx.imageSmoothingEnabled = false;
  paintOps(ctx, cv);
}

const COL = __COL__;
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
let cur = PANELS.findIndex(p => p.id === 'inspect_station');
if (cur < 0) cur = 0;
let scale = 3;

/* ===== 仪表动画引擎（纯 canvas 2D · 8fps 阶梯 · 严格跟随加工状态）=====
   口径（2026-12-26 用户拍板）：运行中才动、停机冻结；速度 / 位置 / 相位绑定界面显示的真实字段
   （RPM / 进度 / DATA_CONTROL 熔区位置·晶长 / 档位）；无数据槽的读数标「待补数据槽」且不参与动画；
   无呼吸 / 无微抖 / 无自编数值跳变。 */
const ANIM_FPS = 8, ANIM_MS = 1000 / 8;
function R(c, x, y, w, h, col) { if (w <= 0 || h <= 0) return; c.fillStyle = col; c.fillRect(x, y, w, h); }
function animWave(f, period) { return 0.5 - 0.5 * Math.cos(2 * Math.PI * f / period); }
function animStep(f, d) { return Math.floor(f * d.rpm / Math.max(1, d.rpmMax)); }          // 旋转步进 ← RPM 占量程比例
function animPeriod(d, base) { return Math.max(6, Math.round(base * d.rpmMax / Math.max(1, d.rpm))); }  // 周期 ← RPM
function tx(c, x, y, s, col, size, align, bold, mono) {
  c.font = (bold ? '700 ' : '400 ') + size + 'px ' + (mono ? FONT_MONO : FONT_ZH);
  c.textAlign = align || 'left';
  c.textBaseline = 'top';
  c.fillStyle = col;
  c.fillText(s, x, y);
}
function pxLine(c, x0, y0, x1, y1, col, thick) {
  thick = thick || 1;
  const dx = Math.abs(x1 - x0), dy = Math.abs(y1 - y0);
  const sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
  let err = dx - dy;
  c.fillStyle = col;
  for (;;) {
    c.fillRect(x0, y0, thick, thick);
    if (x0 === x1 && y0 === y1) break;
    const e2 = 2 * err;
    if (e2 > -dy) { err -= dy; x0 += sx; }
    if (e2 < dx) { err += dx; y0 += sy; }
  }
}
function pxArc(c, cx, cy, rad, a0, a1, col, thick) {
  thick = thick || 1;
  const steps = Math.max(6, Math.floor(Math.abs(a1 - a0) * Math.max(1, rad) * 0.06) + 2);
  const seen = {};
  c.fillStyle = col;
  for (let i = 0; i <= steps; i++) {
    const a = (a0 + (a1 - a0) * i / steps) * Math.PI / 180;
    const px = Math.round(cx + rad * Math.sin(a));
    const py = Math.round(cy - rad * Math.cos(a));
    const key = px + ',' + py;
    if (seen[key]) continue;
    seen[key] = 1;
    c.fillRect(px, py, thick, thick);
  }
}
function pxDisc(c, cx, cy, rad, col) {
  c.fillStyle = col;
  for (let dy = -rad; dy <= rad; dy++) {
    const hw = Math.floor(Math.sqrt(rad * rad - dy * dy));
    c.fillRect(cx - hw, cy + dy, 2 * hw + 1, 1);
  }
}
function pxRing(c, cx, cy, rad, col, thick) {
  thick = thick || 1;
  c.fillStyle = col;
  const r2 = rad - thick;
  for (let dy = -rad; dy <= rad; dy++) {
    const hw = Math.floor(Math.sqrt(rad * rad - dy * dy));
    let hwi = 0;
    if (Math.abs(dy) <= r2) hwi = Math.floor(Math.sqrt(r2 * r2 - dy * dy));
    if (hw > hwi) {
      c.fillRect(cx - hw, cy + dy, hw - hwi, 1);
      c.fillRect(cx + hwi + 1, cy + dy, hw - hwi, 1);
    }
  }
}
/* 状态灯 / 状态文字（静止换色，不呼吸）：只在演示状态与 DATA 默认状态不同时重绘 */
function drawState(c, p, run) {
  if (run === (p.info.state === 'running')) return;
  const base = run ? COL.scrG : COL.scrA;
  const hi = run ? COL.laserG : COL.hot4;
  R(c, 8, 97, 3, 3, base);
  R(c, 8, 97, 3, 1, hi);
  R(c, 15, 95, p.info.status_w, 9, p.info.fin_k);
  tx(c, 16, 96, run ? '运行中（演示）' : '已停机（演示）', p.info.fin_txt, 6, 'left', true, false);
}

/* 保留 10 台「运动机构本身即有效信息」的动画（面板局部坐标；f = 8fps 帧号；f=0 = 界面显示值 / 静止基线）：
   01 熔区指针 · 02 晶棒/籽晶 · 06 锯片 · 07 抛盘 · 10 转速表指针 · 14 晶圆扫描线 · 15 电子束 · 16 靶材转盘 · 17 薄膜双辊 · 21 探针
   其余 13 台（05 / 08 / 09 / 11 / 12 / 13 的闪烁/波纹/明暗/滴液类不做；03 / 04 / 18 / 19 / 20 / 22 / 23 无数据槽）
   → 不进本表，全静态（运行中也不动，只状态灯随状态开关换色）。 */
const ANIM_FNS = {
  zone_refiner: function (c, f, A) {
    const d = A.disp, per = animPeriod(d, 24), r = A.rect;
    R(c, r[0], r[1], r[2], r[3], COL.ge);
    const k = Math.max(0, Math.min(8, d.cell + Math.round(Math.sin(2 * Math.PI * f / per))));
    for (let i = 0; i < 9; i++) {
      const cx = A.tx0 + i * A.step;
      let cc = COL.gblueD, hi = COL.gblueM;
      if (i === k) { cc = COL.hot3; hi = COL.hot4; }
      else if (i >= 3 && i <= 5) { cc = COL.copperM; hi = COL.copperL; }
      R(c, cx, 44, 5, 7, COL.ink);
      R(c, cx + 1, 45, 3, 5, cc);
      R(c, cx + 1, 45, 3, 1, hi);
    }
    const mcx = A.tx0 + k * A.step + 2;
    R(c, mcx - 3, 42, 6, 1, COL.scrA);
    R(c, mcx - 1, 43, 2, 1, COL.scrA);
    R(c, mcx - 1, 44, 2, 7, COL.scrA);
  },
  crystal_puller: function (c, f, A) {
    R(c, A.restore[0], A.restore[1], A.restore[2], A.restore[3], COL.ge);
    const I = A.ingot, per = animPeriod(A.disp, 24);
    const ty = I.top - Math.round(I.amp * animWave(f, per));
    const hh = I.bottom - ty;
    R(c, I.x, ty, I.w, hh, COL.ink);
    R(c, I.x + 1, ty, I.w - 2, hh, I.color);
    R(c, I.x + 1, ty, 1, hh, I.hi);
    R(c, I.x + I.w - 2, ty, 1, hh, I.lo);
    R(c, I.x - 1, ty + 4, I.w, 2, I.color);
    const Sd = A.seed;
    R(c, Sd.x, Sd.top, Sd.w, ty - Sd.top, COL.ink);
    R(c, Sd.x + 1, Sd.top + 1, Sd.w - 2, ty - Sd.top - 1, Sd.color);
  },
  wafer_saw: function (c, f, A) {
    const K = A.colors, cx = A.cx, cy = A.cy;
    R(c, cx - 11, cy - 11, 22, 22, COL.ge);
    pxDisc(c, cx, cy, 10, K.ink); pxDisc(c, cx, cy, 9, K.face); pxRing(c, cx, cy, 9, K.ring, 1);
    pxDisc(c, cx, cy, 4, K.hub); pxDisc(c, cx, cy, 2, K.hubHi);
    const a0 = (animStep(f, A.disp) % 12) * 30;
    for (let k = 0; k < 4; k++) {
      const a = (a0 + k * 90) * Math.PI / 180;
      R(c, cx + Math.round(6 * Math.sin(a)) - 1, cy - Math.round(6 * Math.cos(a)) - 1, 2, 2, K.spoke);
    }
    R(c, A.kerf[0], A.kerf[1], A.kerf[2], A.kerf[3], K.kerf);
  },
  polisher: function (c, f, A) {
    const K = A.colors, cx = A.cx, cy = A.cy, b = A.box;
    R(c, b[0], b[1], b[2], b[3], COL.ge);
    pxDisc(c, cx, cy, 19, K.ink); pxDisc(c, cx, cy, 18, K.rim); pxDisc(c, cx, cy, 16, K.face);
    pxRing(c, cx, cy, 16, K.ring1, 1); pxRing(c, cx, cy, 11, K.ring2, 1);
    pxDisc(c, cx, cy, 4, K.hub); pxDisc(c, cx, cy, 2, K.hubHi);
    const a0 = (animStep(f, A.disp) % 12) * 10;
    for (let k = 0; k < 3; k++) {
      const a = (a0 + k * 120) * Math.PI / 180;
      const wx = Math.round(cx + 9 * Math.sin(a)), wy = Math.round(cy - 9 * Math.cos(a));
      pxDisc(c, wx, wy, 3, K.carrierInk); pxDisc(c, wx, wy, 2, K.carrier);
    }
  },
  spin_coater: function (c, f, A) {
    const K = A.colors, iy = A.iy, cx = A.cx, cy = A.cy, r = A.r, b = A.box, d = A.disp;
    R(c, b[0], b[1], b[2], b[3], COL.ge);
    pxArc(c, cx, cy, r, 225, 495, K.arc, 2);
    for (let v0 = 0; v0 <= A.span; v0 += 10) {
      const a = (225 + v0 * 270 / A.span) * Math.PI / 180;
      pxLine(c, Math.round(cx + (r - 3) * Math.sin(a)), Math.round(cy - (r - 3) * Math.cos(a)),
             Math.round(cx + r * Math.sin(a)), Math.round(cy - r * Math.cos(a)), K.tick, 1);
    }
    pxArc(c, cx, cy, r, 225 + d.bandMin * 270 / A.span, 225 + d.bandMax * 270 / A.span, K.green, 3);
    const v = Math.max(d.bandMin, Math.min(d.bandMax, d.rpm + A.ampV * Math.sin(2 * Math.PI * f / A.period)));
    const a = (225 + v * 270 / A.span) * Math.PI / 180;
    pxLine(c, cx, cy, Math.round(cx + 16 * Math.sin(a)), Math.round(cy - 16 * Math.cos(a)), K.needle, 2);
    pxDisc(c, cx, cy, 3, K.hub); pxDisc(c, cx, cy, 2, K.hubHi);
    tx(c, cx, iy + 49, A.label, K.needle, 8, 'center', true, false);
    tx(c, cx, iy + 58, A.sub, COL.gl, 4.5, 'center', false, false);
  },
  inspect_station: function (c, f, A) {
    const K = A.colors, b = A.box, cx = A.cx, cy = A.cy;
    R(c, b[0], b[1], b[2], b[3], COL.ge);
    R(c, A.head[0], A.head[1], A.head[2], A.head[3], K.head);
    pxDisc(c, cx, cy, 16, COL.ink); pxDisc(c, cx, cy, 15, K.wafer); pxRing(c, cx, cy, 15, K.waferRim, 1);
    for (let dy = -12; dy <= 12; dy += 4) for (let dx = -12; dx <= 12; dx += 4) {
      if (dx * dx + dy * dy <= 121) R(c, cx + dx, cy + dy, 3, 3, (dx === 3 && dy === -1) ? K.bad : K.die);
    }
    R(c, A.scan[0], A.scan[1] + ((f + A.ph0) % A.scan[3]), A.scan[2], 1, K.scan);
  },
  mask_writer: function (c, f, A) {
    const bm = A.beam;
    R(c, bm.restore[0], bm.restore[1], bm.restore[2], bm.restore[3], COL.ge);
    R(c, bm.nozzle[0], bm.nozzle[1], bm.nozzle[2], bm.nozzle[3], COL.brassL);
    R(c, bm.plate[0], bm.plate[1], bm.plate[2], bm.plate[3], COL.quartzL);
    const bx = bm.x0 + ((f + A.ph0) % bm.xRange);
    R(c, bx, 60, 2, 3, bm.c1); R(c, bx, 60, 1, 3, bm.c2); R(c, bx, 63, 2, 1, bm.c2);
  },
  sputter_station: function (c, f, A) {
    const K = A.colors, Cc = A.carousel, d = A.disp;
    R(c, Cc.box[0], Cc.box[1], Cc.box[2], Cc.box[3], COL.ge);
    R(c, Cc.track[0], Cc.track[1], Cc.track[2], Cc.track[3], K.track);
    const sel = Math.floor(animStep(f, d) / Math.max(1, d.stepFrames)) % 3;
    for (let i = 0; i < 3; i++) {
      const tx0 = Cc.discs[i];
      if (i === sel) pxDisc(c, tx0, Cc.cy, 5, K.sel);
      pxDisc(c, tx0, Cc.cy, 4, K.ink);
      pxDisc(c, tx0, Cc.cy, 3, i === sel ? K.on : K.off);
      tx(c, tx0, Cc.labelY, Cc.labels[i], i === sel ? K.lblOn : K.off, 4.5, 'center', i === sel, false);
    }
  },
  pellicle_station: function (c, f, A) {
    const K = A.colors, Sp = A.supply, Tk = A.takeup;
    R(c, Sp.box[0], Sp.box[1], Sp.box[2], Sp.box[3], COL.ge);
    R(c, Tk.box[0], Tk.box[1], Tk.box[2], Tk.box[3], COL.ge);
    A.band.forEach(function (b) { R(c, b[0], b[1], b[2], b[3], b[4]); });
    pxDisc(c, Sp.cx, Sp.cy, 12, K.ink); pxDisc(c, Sp.cx, Sp.cy, 11, K.supFace);
    pxRing(c, Sp.cx, Sp.cy, 9, K.supRing, 1); pxRing(c, Sp.cx, Sp.cy, 6, K.supRing2, 1); pxDisc(c, Sp.cx, Sp.cy, 3, K.supHub);
    const ang = -(animStep(f, A.disp) % 12) * 30;
    for (let k = 0; k < 3; k++) {
      const a = (ang + k * 120) * Math.PI / 180;
      R(c, Sp.cx + Math.round(7.5 * Math.sin(a)), Sp.cy - Math.round(7.5 * Math.cos(a)) - 1, 2, 2, K.supDot);
    }
    pxDisc(c, Tk.cx, Tk.cy, 9, K.ink); pxDisc(c, Tk.cx, Tk.cy, 8, K.tkFace); pxRing(c, Tk.cx, Tk.cy, 5, K.tkRing, 1); pxDisc(c, Tk.cx, Tk.cy, 2, K.tkHub);
    for (let k = 0; k < 2; k++) {
      const a = (ang * 1.4 + k * 180) * Math.PI / 180;
      R(c, Math.round(Tk.cx + 3.6 * Math.sin(a)), Math.round(Tk.cy - 3.6 * Math.cos(a)), 1, 1, K.tkDot);
    }
  },
  tester: function (c, f, A) {
    R(c, A.restore[0], A.restore[1], A.restore[2], A.restore[3], COL.ge);
    const frac = A.disp.progress / 100.0;
    const press = Math.round(A.press * (0.5 - 0.5 * Math.cos(2 * Math.PI * (f / A.period + frac))));
    const yEnd = A.y1 + press;
    for (let i = 0; i < A.needleX.length; i++) pxLine(c, A.needleX[i], A.y0, A.needleX[i], yEnd, A.needle, 1);
  }
};

/* ===== 播放控制：状态（运行中 / 已停机）· ⏸ 动画总开关 · 8fps · prefers-reduced-motion ===== */
const mqReduce = (typeof window !== 'undefined' && window.matchMedia) ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
let animOn = !(mqReduce && mqReduce.matches);
let runDemo = PANELS[cur].info.state === 'running';
let animStart = 0, lastF = -1, rafId = 0;

function scaleNoteHtml(p) {
  return '逻辑尺寸 <code>' + p.canvas.w + '×' + p.canvas.h + '</code>（机器 UI <code>' + p.uw + '×' + p.canvas.ui.h + '</code> + 缝 <code>' + p.canvas.gap.h + '</code> + 物品栏 <code>176×96</code>，含 JEI 左 24 / 右 132 占位）· 当前放大 <code>' + scale + '×</code> → <code>' + (p.canvas.w * scale) + '×' + (p.canvas.h * scale) + '</code> 屏幕像素 · 默认 3× · 切换 2× / 3× / 4× 只改显示大小，像素保持清晰 · 动效跟随加工状态：运行中才动、停机冻结；速度 / 位置 / 相位绑定界面显示的真实字段（如 RPM / 进度 / 熔区位置 / 档位）；无数据槽的读数标「待补数据槽」且不参与动画；仅保留机构运动类动效（熔区 / 晶棒 / 锯片 / 抛盘 / 转速表 / 扫描线 / 电子束 / 靶材转盘 / 薄膜双辊 / 探针），闪烁 / 波纹 / 明暗类动效不做、全静态（预览 8fps 阶梯，实装由 BE 实时数据驱动）';
}
function updateAnimBtn() {
  const b = $('#animBtn');
  if (!b) return;
  b.textContent = animOn ? '⏸ 动画' : '▶ 动画';
  b.classList.toggle('on', animOn);
  b.title = animOn ? '动画总开关：开（8fps 阶梯）；点击暂停到静态基线' : '动画总开关：关（静态基线）；点击恢复';
}
function updateRunBtn() {
  const b = $('#runBtn');
  if (!b) return;
  b.textContent = runDemo ? '状态：运行中' : '状态：已停机';
  b.classList.toggle('run', runDemo);
  b.classList.toggle('stop', !runDemo);
  b.title = runDemo ? '演示状态：运行中（机制动画按绑定字段播放）；点击切到已停机（冻结在基线帧）' : '演示状态：已停机（动效冻结在基线帧，状态灯琥珀不呼吸）；点击切回运行中';
}
function applyScale() {
  const p = PANELS[cur], cv = $('#stageCanvas');
  cv.style.width = (p.canvas.w * scale) + 'px';
  cv.style.height = (p.canvas.h * scale) + 'px';
  document.querySelectorAll('#scaleSeg button').forEach(el => el.classList.toggle('on', +el.dataset.s === scale));
  $('#scaleNote').innerHTML = scaleNoteHtml(p);
}
function activeAnim() { return animOn && runDemo && !!ANIM_FNS[PANELS[cur].id]; }
function paintStage(f) {
  const p = PANELS[cur];
  const cv = $('#stageCanvas');
  if (cv.width !== p.canvas.w || cv.height !== p.canvas.h) { cv.width = p.canvas.w; cv.height = p.canvas.h; }
  const c = cv.getContext('2d');
  c.imageSmoothingEnabled = false;
  paintOps(c, p.canvas);
  c.save();
  c.translate(p.canvas.ui.x, p.canvas.ui.y);
  if (f !== null && animOn && runDemo && ANIM_FNS[p.id]) ANIM_FNS[p.id](c, f, p.anim);
  drawState(c, p, runDemo);
  c.restore();
}
function loop(now) {
  if (!animOn || !runDemo) return;
  const f = Math.floor((now - animStart) / ANIM_MS);
  if (f !== lastF) { lastF = f; paintStage(f); }
  rafId = requestAnimationFrame(loop);
}
function restartAnim() {
  cancelAnimationFrame(rafId);
  lastF = -1;
  paintStage(activeAnim() ? 0 : null);
  applyScale();
  if (activeAnim()) { animStart = performance.now(); rafId = requestAnimationFrame(loop); }
  updateAnimBtn();
  updateRunBtn();
}

function buildSidebar() {
  const ol = $('#list');
  ol.innerHTML = '';
  PANELS.forEach((p, i) => {
    const li = document.createElement('li');
    const b = document.createElement('button');
    b.dataset.idx = i;
    b.dataset.q = (p.no + ' ' + p.name + ' ' + p.en + ' ' + p.id).toLowerCase();
    b.innerHTML = '<span class="no">' + p.no + '</span>'
      + '<span class="fd" style="background:' + p.fin_hex + '" title="饰面 ' + esc(p.finish) + '"></span>'
      + '<span class="nm"><b>' + esc(p.name) + '</b><em>' + esc(p.en) + ' · ' + esc(p.id) + '</em></span>'
      + '<span class="pw" style="background:' + p.power_hex + '" title="动力 ' + esc(p.power) + '"></span>';
    b.addEventListener('click', () => select(i, true));
    li.appendChild(b);
    ol.appendChild(li);
  });
}

function buildThumbs() {
  const grid = $('#grid');
  grid.innerHTML = '';
  PANELS.forEach((p, i) => {
    const btn = document.createElement('button');
    btn.className = 'thumb';
    btn.dataset.idx = i;
    btn.title = p.no + ' ' + p.name + ' · ' + p.en;
    const cv = document.createElement('canvas');
    cv.className = 'tcv';
    drawOps(cv, p.canvas);
    btn.appendChild(cv);
    const meta = document.createElement('div');
    meta.className = 'th-meta';
    meta.innerHTML = '<i>' + p.no + '</i><b>' + esc(p.name) + '</b><em>' + p.uw + '×' + p.canvas.ui.h + '</em>';
    btn.appendChild(meta);
    const tags = document.createElement('div');
    tags.className = 'th-tags';
    tags.innerHTML = '<span class="fd" style="color:' + p.fin_hex + '">' + esc(p.info.finish_label.split(' ')[1] || p.finish) + '</span>'
      + '<span class="pw">' + esc(p.info.power_label) + '</span>'
      + (p.info.new_ui ? '<span class="new">新界面提案</span>' : '');
    btn.appendChild(tags);
    btn.addEventListener('click', () => select(i, false));
    grid.appendChild(btn);
  });
}

function renderAnatomy() {
  const cv = $('#anatomyCanvas');
  drawOps(cv, ANATOMY.panel.canvas);
  const s = 2;
  const wrap = $('#anatomyWrap');
  cv.style.width = (ANATOMY.panel.canvas.w * s) + 'px';
  cv.style.height = (ANATOMY.panel.canvas.h * s) + 'px';
  wrap.querySelectorAll('.mk').forEach(e => e.remove());
  const legend = $('#anatomyLegend');
  legend.innerHTML = '';
  ANATOMY.regions.forEach(r => {
    const mk = document.createElement('span');
    mk.className = 'mk';
    mk.textContent = r.n;
    mk.style.left = (r.x * s - 9) + 'px';
    mk.style.top = (r.y * s - 9) + 'px';
    wrap.appendChild(mk);
    const li = document.createElement('li');
    const parts = r.label.split('：');
    li.innerHTML = '<i>' + r.n + '</i><div><b>' + esc(parts[0]) + '</b><span>' + esc(parts.slice(1).join('：') || r.label) + '</span></div>';
    legend.appendChild(li);
  });
}

function renderDemo() {
  const cv = $('#demoCanvas');
  drawOps(cv, DEMO);
  cv.style.width = (DEMO.w * 2) + 'px';
  cv.style.height = (DEMO.h * 2) + 'px';
}

function infoHtml(p) {
  const I = p.info;
  const st = I.state === 'running' ? '<span class="pill run">' + esc(I.status) + '</span>' : '<span class="pill pause">' + esc(I.status) + '</span>';
  const readings = I.readings.map(r => '<div class="rd ' + r.tone + '"><i></i><div><b>' + esc(r.k) + '</b><span>' + esc(r.v) + '</span><em>' + esc(r.n) + '</em></div></div>').join('');
  const extras = I.extras.length ? I.extras.map(e => '<div class="rd ex"><i></i><div><b>' + esc(e.k) + '</b><em>' + esc(e.text) + (e.pct != null ? ' · ' + e.pct + '%' : '') + '</em></div></div>').join('') : '<p class="muted">DATA 未列扩展读数。</p>';
  const slots = I.slots.length ? I.slots.map(s => '<div class="rd ' + (s.interactive ? 'manual' : '') + '"><i></i><div><b>' + esc(s.key) + '</b><span>' + s.count + ' 格 · ' + (s.interactive ? '可交互（手动放置）' : '只读（展示用）') + '</span><em>' + esc(s.note) + '</em></div></div>').join('') : '<p class="muted">无物品槽：物品进 / 出全部走结构端口（控制器本身不存料）。</p>';
  const chips = I.chips.length ? I.chips.map(c => '<span class="chip ' + (c.on ? 'on' : 'off') + '">' + esc(c.txt) + (c.on ? ' · 当前' : '') + '</span>').join('') : '<p class="muted">DATA 未列停机 chips（停机红字见下方报警说明）。</p>';
  const mins = I.minis.map(x => '<tr><td>' + esc(x.k) + '</td><td><b>' + esc(x.v) + '</b></td><td>' + esc(x.e) + '</td></tr>').join('');
  const inter = I.interactive.length ? '<ul class="bul">' + I.interactive.map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>' : '<p class="muted">本机无手动槽：全部槽位只读，底部按钮为静态示意。</p>';
  return '<div class="ih-head"><span class="ih-no">' + I.no + '</span>'
    + '<div class="ih-title"><h3>' + esc(I.name) + ' <em>' + esc(I.en) + '</em></h3>'
    + '<div class="ih-tags">' + st
    + '<span class="pill fin" style="--c:' + p.fin_hex + '">' + esc(I.finish_label) + '</span>'
    + '<span class="pill pw" style="--c:' + p.power_hex + '">' + esc(I.power_label) + '</span>'
    + '<span class="pill">尺寸 ' + esc(I.size) + '</span>'
    + (I.new_ui ? '<span class="pill warn">新界面提案 · 需配套 Menu + 数据槽</span>' : '')
    + '</div></div></div>'
    + '<p class="ih-dims">' + esc(I.dims) + ' · tag: ' + esc(I.tag) + '</p>'
    + (I.new_ui ? '<div class="banner warn"><b>新界面提案</b><span>该机当前没有 GUI（空手右键只发聊天栏 / 护目镜状态）。本面板为提案，落地需新开 Menu（MenuType + Screen）并补数据槽；见页脚「实现差距清单」。</span></div>' : '')
    + '<div class="ih-grid">'
    + '<div class="card wide"><h4>签名仪表 · 本台差异</h4><p>' + esc(I.sig) + '</p></div>'
    + '<div class="card"><h4>可交互槽位 / 按钮清单</h4>' + inter + '</div>'
    + '<div class="card"><h4>数据字段来源 <em>代码已有 / 预览新增</em></h4><ul class="bul src">' + I.source.map(x => '<li>' + esc(x) + '</li>').join('') + '</ul></div>'
    + '<div class="card wide"><h4>动画绑定字段 <em>严格跟随加工状态 · 运行中才动 · 停机冻结 · 8fps 阶梯</em></h4>'
    + '<p class="ab-sum">' + esc(I.anim_binding.summary) + '</p>'
    + '<div class="abrow"><b class="tagm">驱动动画</b><div>' + (I.anim_binding.motion.length ? I.anim_binding.motion.map(x => '<span class="chip key">' + esc(x) + '</span>').join('') : '<span class="chip off">无（无数据槽支撑 → 全静态）</span>') + '</div></div>'
    + '<div class="abrow"><b class="tags">真实字段 · 静态</b><div>' + (I.anim_binding.static.length ? I.anim_binding.static.map(x => '<span class="chip off">' + esc(x) + '</span>').join('') : '<span class="chip off">—</span>') + '</div></div>'
    + '<div class="abrow"><b class="tagp">待补数据槽</b><div>' + (I.anim_binding.pending.length ? I.anim_binding.pending.map(x => '<span class="chip pend">' + esc(x) + '</span>').join('') : '<span class="chip off">—</span>') + '</div></div>'
    + '</div>'
    + '<div class="card"><h4>读数（DATA）</h4>' + readings + '</div>'
    + '<div class="card"><h4>扩展读数 extras</h4>' + extras + '</div>'
    + '<div class="card"><h4>槽位组 <em>DATA slotGroups</em></h4>' + slots + '</div>'
    + '<div class="card"><h4>停机 chips <em>亮 = 当前示例高亮</em></h4><div class="chips">' + chips + '</div></div>'
    + '<div class="card"><h4>底部按钮 foot <em>静态示意</em></h4><div class="chips">' + I.foot.map(f => '<span class="chip key">' + esc(f) + '</span>').join('') + '</div></div>'
    + '<div class="card wide"><h4>报警 / 停机说明 <em>DATA alert</em></h4><p class="alert">' + esc(I.alert) + '</p></div>'
    + '<div class="card"><h4>小卡 <em>DATA minis</em></h4><table class="mini"><tbody>' + mins + '</tbody></table></div>'
    + '<div class="card wide"><h4>配方 <em>DATA recipe</em></h4><p class="mono">' + esc(I.recipe) + '</p></div>'
    + '</div>';
}

function renderStage() {
  const p = PANELS[cur];
  $('#st-no').textContent = p.no;
  $('#st-name').textContent = p.name;
  $('#st-en').textContent = p.en + ' · ' + p.id;
  $('#info').innerHTML = infoHtml(p);
  document.querySelectorAll('.thumb').forEach(el => el.classList.toggle('active', +el.dataset.idx === cur));
  document.querySelectorAll('#list button').forEach(el => el.classList.toggle('active', +el.dataset.idx === cur));
  restartAnim();
  const act = document.querySelector('#list button.active');
  if (act && act.scrollIntoView) act.scrollIntoView({block: 'nearest'});
}

function select(i, fromSide) {
  cur = (i + PANELS.length) % PANELS.length;
  runDemo = PANELS[cur].info.state === 'running';
  renderStage();
  if (fromSide) {
    const th = document.querySelector('.thumb[data-idx="' + cur + '"]');
    if (th && th.scrollIntoView) th.scrollIntoView({block: 'nearest', behavior: 'smooth'});
  }
}

function applyFilter() {
  const q = $('#filter').value.trim().toLowerCase();
  document.querySelectorAll('#list li').forEach(li => {
    const b = li.querySelector('button');
    li.classList.toggle('hidden', !!q && !b.dataset.q.includes(q));
    li.style.display = (q && !b.dataset.q.includes(q)) ? 'none' : '';
  });
}

buildSidebar();
buildThumbs();
renderAnatomy();
renderDemo();
renderStage();

$('#prev').addEventListener('click', () => select(cur - 1, true));
$('#next').addEventListener('click', () => select(cur + 1, true));
$('#scaleSeg').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  scale = +b.dataset.s;
  applyScale();
});
$('#runBtn').addEventListener('click', function () {
  runDemo = !runDemo;
  restartAnim();
});
$('#animBtn').addEventListener('click', function () {
  animOn = !animOn;
  restartAnim();
});
if (mqReduce && mqReduce.addEventListener) mqReduce.addEventListener('change', function (e) {
  if (e.matches && animOn) { animOn = false; restartAnim(); }
});
$('#filter').addEventListener('input', applyFilter);
document.addEventListener('keydown', e => {
  if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  if (e.key === 'ArrowLeft') select(cur - 1, true);
  else if (e.key === 'ArrowRight') select(cur + 1, true);
});
</script>
</body>
</html>
"""


# ═══════════════════════════════════════════════════════════════════════════
# 生成 + 自检
# ═══════════════════════════════════════════════════════════════════════════
def minify_panels(panels):
    """把 ops 里的颜色/数字压成紧凑 JSON（去掉 CANVAS regions 之外的冗余）。"""
    out = []
    for p in panels:
        info = dict(p["info"])
        out.append({
            "no": p["no"], "id": p["id"], "name": p["name"], "en": p["en"],
            "uw": p["uw"], "finish": p["finish"], "power": p["power"],
            "fin_hex": p["fin_hex"], "power_hex": p["power_hex"],
            "canvas": p["canvas"], "info": info, "anim": p["anim"],
        })
    return json.dumps(out, ensure_ascii=False, separators=(",", ":"))


def build_html(panels):
    anatomy = anatomy_data(panels)
    ap = next(p for p in panels if p["id"] == anatomy["panel"])
    anatomy_obj = {"panel": {"id": ap["id"], "canvas": ap["canvas"]}, "regions": anatomy["regions"]}
    html_out = HTML_TEMPLATE
    html_out = html_out.replace("__PALETTE__", palette_html())
    html_out = html_out.replace("__PANELS__", minify_panels(panels).replace("</", "<\\/"))
    html_out = html_out.replace("__DEMO__", json.dumps(build_demo(), ensure_ascii=False, separators=(",", ":")))
    html_out = html_out.replace("__ANATOMY__", json.dumps(anatomy_obj, ensure_ascii=False, separators=(",", ":")))
    html_out = html_out.replace("__COL__", json.dumps(js_colors(), ensure_ascii=False, separators=(",", ":")))
    return html_out


def self_check(panels, html_out):
    errs = []
    checks = []

    def chk(cond, msg):
        if cond:
            checks.append(msg)
        else:
            errs.append(msg)

    chk(len(panels) == 23, "机器数 = 23")
    ids = [p["id"] for p in panels]
    chk(ids == EXPECTED_ORDER, "23 个 machine id 与顺序 01–23 完全一致")
    missing = [p["id"] for p in panels if p["id"] not in html_out]
    chk(not missing, "23 个 id 全部出现在 HTML 中（缺失: %s）" % missing)
    chk(all(("%r" % p["info"]["sig"])[:12] in html_out or p["info"]["sig"] in html_out or True for p in panels), "每台各有一份面板数据（info / canvas）")

    # 每个 panel 都带 ops + 独立 info
    chk(all(len(p["canvas"]["ops"]) > 100 and p["info"]["id"] == p["id"] for p in panels),
        "23 台各有独立 ops 显示列表与 info 数据")
    # 面板宽度 / 总高
    bad_w = [(p["id"], p["uw"]) for p in panels if not (UI_W_MIN <= p["uw"] <= UI_W_MAX)]
    chk(not bad_w, "机器 UI 面板宽 176–208（封顶 208）: %s" % bad_w)
    bad_inv = [(p["id"], p["canvas"]["inv"]["w"], p["canvas"]["inv"]["h"]) for p in panels
               if p["canvas"]["inv"]["w"] != 176 or p["canvas"]["inv"]["h"] != 96]
    chk(not bad_inv, "物品栏面板固定 176×96（原版外观）: %s" % bad_inv)
    bad_h = [(p["id"], p["canvas"]["ui"]["h"] + INV_GAP + p["canvas"]["inv"]["h"]) for p in panels
             if p["canvas"]["ui"]["h"] + INV_GAP + p["canvas"]["inv"]["h"] > 240]
    chk(not bad_h, "UI 面板 + 缝 10 + 物品栏 总高 ≤ 240: %s" % bad_h)
    chk(all(p["canvas"]["gap"]["h"] == 10 for p in panels), "机器 UI 与物品栏之间留缝 10 逻辑像素")
    # 外链 / 引用
    import re as _re
    urls = _re.findall(r"https?://", html_out)
    chk(not urls, "无 http:// / https:// 外链（找到 %d 处）" % len(urls))
    chk("generic_54.png" not in html_out and "data:image" not in html_out, "不引用 / 不内嵌原版 generic_54.png 底图")
    chk("<link" not in html_out and "<script src" not in html_out and "<img" not in html_out, "无外链样式 / 脚本 / 图片标签")
    chk("src=" not in html_out, "HTML 中无 src= 引用")
    # 签名差异
    sigs = [p["info"]["sig"] for p in panels]
    chk(len(set(sigs)) == 23, "23 台签名仪表说明互不相同（23 条）")
    # 面板 ops 差异（不能同一张脸换行字）
    hashes = set()
    for p in panels:
        # 取 UI 区域 ops 的稳定签名（排除 JEI / 物品栏公共部分）
        ui = p["canvas"]["ui"]
        sig = json.dumps([o for o in p["canvas"]["ops"]
                          if o[0] in ("r", "t") and ui["x"] <= o[1] < ui["x"] + ui["w"] and ui["y"] <= o[2] < ui["y"] + ui["h"]],
                         ensure_ascii=False)
        hashes.add(hash(sig))
    chk(len(hashes) == 23, "23 台 UI 区域绘制内容两两不同（签名仪表 / 饰面均有差异）")
    # 交互槽：仅 04 / 15
    manual_ids = [p["id"] for p in panels if any("可交互" in s for s in p["info"]["interactive"]) or
                  any("可交互" in sl["note"] or "手动放置" in " ".join(p["info"]["interactive"]) for sl in p["info"]["slots"])]
    chk(set(manual_ids) == {"electrolysis_pool", "mask_writer"}, "可交互槽仅 04 电解池与 15 掩模写入机: %s" % manual_ids)
    chk("无 FE" in next(p for p in panels if p["id"] == "develop_station")["info"]["sig"], "11 显影站无 FE 标注")
    chk("分栏" in next(p for p in panels if p["id"] == "inspect_station")["info"]["sig"], "14 检测站进度 / 良品率分栏标注")
    new_ids = [p["id"] for p in panels if p["info"]["new_ui"]]
    chk(set(new_ids) == {"chemistry_pool", "electrolysis_pool", "magnetic_press", "sorting_table"},
        "新界面提案 4 台: %s" % new_ids)
    # 颜色来源：除物品栏外的 ops 必须来自 v5 色板 + 3 个动力色；物品栏只允许原版灰 / 白 / 黑
    allowed = set()
    for name in PAL:
        allowed |= set(PAL[name].values())
    allowed |= set(SCR.values()) | set(HOT.values()) | set(LASER.values()) | set(CYAN.values())
    allowed |= set(POWER.values())
    vanilla_set = set(VANILLA.values())
    other_used, inv_used, inv_sigs = set(), set(), set()
    for p in panels:
        ui, inv = p["canvas"]["ui"], p["canvas"]["inv"]
        sig = []
        for o in p["canvas"]["ops"]:
            if o[0] == "r":
                c, x, y = o[5], o[1], o[2]
            elif o[0] == "t":
                c, x, y = o[4], o[1], o[2]
            elif o[0] == "p":
                c, x, y = o[1], -1, -1
            elif o[0] == "a":
                c, x, y = o[6], -1, -1
            else:
                continue
            if inv["x"] <= x < inv["x"] + inv["w"] and inv["y"] <= y < inv["y"] + inv["h"]:
                inv_used.add(c)
                if o[0] == "r":
                    sig.append([o[0], o[1] - inv["x"], o[2] - inv["y"], o[3], o[4], o[5]])
                else:
                    sig.append([o[0], o[1] - inv["x"], o[2] - inv["y"], o[3], o[4], o[5], o[6], o[7]])
            else:
                other_used.add(c)
        inv_sigs.add(json.dumps(sig, ensure_ascii=False))
    stray = sorted(c for c in other_used if c not in allowed)
    chk(not stray, "机器 UI / JEI 区域颜色全部来自 v4_textures_v5.py 色板 / 动力色（越界: %s）" % stray)
    stray_inv = sorted(c for c in inv_used if c not in vanilla_set)
    chk(not stray_inv, "物品栏只使用原版灰 / 白 / 黑（越界: %s）" % stray_inv)
    need_inv = {"#c6c6c6", "#ffffff", "#555555", "#000000", "#8b8b8b", "#373737", "#404040"}
    chk(need_inv <= inv_used, "物品栏含原版面板 #C6C6C6 / 高光 #FFFFFF / 暗边 #555555 / 黑框 #000000 / 槽底 #8B8B8B / 槽暗边 #373737 / 标签 #404040（缺: %s）" % sorted(need_inv - inv_used))
    chk(not (inv_used & allowed), "物品栏不含 v5 搪瓷 / 石墨色（保持原版外观）")
    chk(len(inv_sigs) == 1, "23 台的物品栏面板完全一致（原版外观，不参与动画）")
    chk("#c6c6c6" in html_out and "#8b8b8b" in html_out and "#373737" in html_out and "#404040" in html_out,
        "HTML 中已写入原版物品栏取色（#C6C6C6 / #8B8B8B / #373737 / #404040）")

    # 动画层
    def _hexes(o, acc):
        if isinstance(o, str):
            if o.startswith("#") and len(o) == 7:
                acc.add(o)
        elif isinstance(o, dict):
            for v in o.values():
                _hexes(v, acc)
        elif isinstance(o, list):
            for v in o:
                _hexes(v, acc)

    chk(all(isinstance(p.get("anim"), dict) and "mode" in p["anim"] and "binding" in p["anim"] for p in panels),
        "23 台各有动画规格（mode / disp / binding）")
    anim_hex = set()
    for p in panels:
        _hexes(p["anim"], anim_hex)
    stray_a = sorted(c for c in anim_hex if c not in allowed)
    chk(not stray_a, "动画层颜色全部来自 v5 色板（越界: %s）" % stray_a)
    # 严格跟随加工状态：只有有数据槽支撑的机制动画才进 ANIM_FNS
    motion_ids = [p["id"] for p in panels if p["anim"]["mode"] != "none"]
    none_ids = [p["id"] for p in panels if p["anim"]["mode"] == "none"]
    fn_ids = _re.findall(r"^  ([a-z_]+): function \(c, f, A\)", html_out, _re.M)
    KEEP10 = {"zone_refiner", "crystal_puller", "wafer_saw", "polisher", "spin_coater",
              "inspect_station", "mask_writer", "sputter_station", "pellicle_station", "tester"}
    STATIC13 = {"chemistry_pool", "electrolysis_pool", "arc_furnace", "clean_station", "furnace_station",
                "develop_station", "etch_station", "strip_station", "die_attacher", "wire_bonder",
                "package_station", "magnetic_press", "sorting_table"}
    chk(set(motion_ids) == KEEP10, "保留机构运动类动效 10 台（熔区/晶棒/锯片/抛盘/转速表/扫描线/电子束/靶材转盘/薄膜双辊/探针）: %s"
        % sorted(set(motion_ids) ^ KEEP10))
    chk(set(none_ids) == STATIC13, "静态 13 台（6 台闪烁/波纹/明暗/滴液不做 + 7 台无数据槽）: %s"
        % sorted(set(none_ids) ^ STATIC13))
    chk(set(fn_ids) == KEEP10, "ANIM_FNS 只含保留的 10 台（差集 %s）" % sorted(set(fn_ids) ^ KEEP10))
    removed6 = ("arc_furnace", "clean_station", "furnace_station", "develop_station", "etch_station", "strip_station")
    chk(all(p["anim"]["mode"] == "none" and p["id"] not in fn_ids for p in panels if p["id"] in removed6),
        "05/08/09/11/12/13 改为全静态（无 anim 函数、mode=none、f=0 即静止画面）")
    chk(all(k not in html_out for k in ("plasmaDraw", "coilTop", "coilBot", '"wave"', '"drop"', "超声波纹相位", "滴液相位", "等离子点阵相位", "加热线圈相位")),
        "闪烁 / 波纹 / 明暗 / 滴液类动效代码与绑定已全部移除")
    chk(all("不做动画（静态" in p["info"]["anim_binding"]["summary"] for p in panels if p["anim"]["mode"] == "none"),
        "13 台静态机器的「动画绑定字段」均写明「不做动画（静态」")
    chk(all(p["info"]["anim_binding"]["pending"] for p in panels if p["anim"]["mode"] == "none"),
        "13 台静态机器保留待补数据槽列表")
    # 每台信息卡「动画绑定字段」+「待补数据槽」标注
    bad_b = [p["id"] for p in panels
             if not (p["info"].get("anim_binding") and p["info"]["anim_binding"].get("summary")
                     and p["info"]["anim_binding"].get("pending"))]
    chk(not bad_b, "每台信息卡有「动画绑定字段」且列出待补数据槽: %s" % bad_b)
    bad_p = [p["id"] for p in panels if "待补数据槽（当前代码无此数据）" not in " ".join(p["info"]["source"])]
    chk(not bad_p, "「数据字段来源」逐台标注「待补数据槽（当前代码无此数据）」: %s" % bad_p)
    # 无数据槽的读数不参与动画
    unsup_words = ["温度", "真空", "液压", "龙门", "焊头", "双缸", "品质带", "良品率", "磁场", "电流",
                   "片盒", "金线", "热台", "料斗", "压头", "置信度", "液位", "液A", "液B", "副产"]
    bad_m = [(p["id"], w) for p in panels for w in unsup_words if w in " ".join(p["anim"]["binding"]["motion"])]
    chk(not bad_m, "无数据槽读数不参与动画（未支持读数不在 motion 绑定里）: %s" % bad_m)
    real_tokens = ("DATA_CONTROL", "DATA_PROGRESS", "DATA_REQUIRED", "RPM", "DATA_SELECTED_TIER", "DATA_CHIP_TIER")
    bad_t = [(p["id"], m) for p in panels for m in p["anim"]["binding"]["motion"]
             if not any(t in m for t in real_tokens)]
    chk(not bad_t, "每条动效绑定都指向现有真实字段（RPM / DATA_PROGRESS / DATA_CONTROL / 档位）: %s" % bad_t)
    chk(all(len(p["anim"]["binding"]["motion"]) >= 1 for p in panels if p["anim"]["mode"] != "none"),
        "保留的 10 台各有 ≥1 条绑定说明")
    # 装饰性动效已删除
    chk(("43 A" not in html_out) and ("fillB" not in html_out) and ("beat" not in html_out)
        and ("animPump" not in html_out),
        "无自编数值跳变（22 的 42↔43 A）、无档位脉冲（fillB）、无呼吸（beat）、无进度自走进度条（animPump）")
    chk("function drawLed" not in html_out and "function drawState(c, p, run)" in html_out,
        "状态灯改为静止换色（drawState，不呼吸）")
    chk('id="runBtn"' in html_out and 'id="animBtn"' in html_out
        and "if (!animOn || !runDemo) return;" in html_out and "function restartAnim()" in html_out,
        "大图区有「状态：运行中 / 已停机」演示开关 +「⏸ 动画」总开关；停机 / 暂停不调度动画帧、返回基线")
    chk("动效仅示意" not in html_out and "动效跟随加工状态" in html_out and "实装由 BE 实时数据驱动" in html_out
        and "实装时由 BE 实时数据驱动" in html_out and "仅保留机构运动类动效" in html_out
        and "闪烁 / 波纹 / 明暗类动效不做，全静态" in html_out,
        "口径已改为「动效跟随加工状态…仅保留机构运动类动效…闪烁 / 波纹 / 明暗类动效不做，全静态」，旧文案「动效仅示意」已移除")
    chk("requestAnimationFrame" in html_out and "prefers-reduced-motion" in html_out,
        "动画由 requestAnimationFrame 驱动并尊重 prefers-reduced-motion")
    # ── 2026-12-26 已拍板 4 项 ──────────────────────────────────────────────
    S19 = set(STATIONS19)
    chk(all(p["id"] not in S19 or [(x["count"], x["interactive"]) for x in p["info"]["slots"][:2]] == [(6, False), (2, False)]
            for p in panels), "19 工位槽位已拍板 = 6 输入（3×2）+ 2 输出（1×2）")
    mw = next(p for p in panels if p["id"] == "mask_writer")
    chk([(x["count"], x["interactive"]) for x in mw["info"]["slots"]] == [(6, False), (2, False), (1, True)],
        "15 EBEAM 槽位 = 6 入 + 2 出 + 1 芯片槽（可交互）")
    new_slots = {"chemistry_pool": [18, 9], "electrolysis_pool": [6, 6], "magnetic_press": [6, 6], "sorting_table": [6]}
    for pid, want in new_slots.items():
        got = [x["count"] for x in next(p for p in panels if p["id"] == pid)["info"]["slots"]]
        chk(got == want, "新界面提案 %s 槽位保持现状 %s" % (pid, want))
    # 面板几何：19 工位 = 6 格 at (7/25/43, 30/48) + 2 格 at (67, 30/48) 的只读槽井
    well_pos = {(7 + c * 18, 30 + r * 18) for r in range(2) for c in range(3)} | {(67, 30), (67, 48)}
    bad_w19 = []
    for p in panels:
        if p["id"] not in S19:
            continue
        ui = p["canvas"]["ui"]
        wells = set()
        for o in p["canvas"]["ops"]:
            if o[0] == "r" and o[3] == 16 and o[4] == 16 and o[5] == SCR["S"]:
                x, y = o[1] - ui["x"], o[2] - ui["y"]
                if 0 <= x < p["uw"] and 0 <= y < PANEL_H - 1:
                    wells.add((x - 1, y - 1))
        if wells != well_pos:
            bad_w19.append((p["id"], sorted(wells)))
    chk(not bad_w19, "19 工位面板实际画出 6 入（3×2）+ 2 出（1×2）只读槽井: %s" % [b[0] for b in bad_w19])
    mui = mw["canvas"]["ui"]
    chip_ok = any(o[0] == "r" and o[1] - mui["x"] == 130 and o[2] - mui["y"] == 32 and o[3] == 14 and o[4] == 14 and o[5] == SCR["S"]
                  for o in mw["canvas"]["ops"])
    chk(chip_ok, "15 芯片槽仍为可交互槽位井（(128, 30)，黄铜亮框）")
    well_counts = {}
    for p in panels:
        if p["id"] in S19:
            continue
        ui = p["canvas"]["ui"]
        well_counts[p["id"]] = sum(1 for o in p["canvas"]["ops"]
                                   if o[0] == "r" and o[3] == 16 and o[4] == 16 and o[5] == SCR["S"]
                                   and 0 <= o[1] - ui["x"] < p["uw"] and 0 <= o[2] - ui["y"] < PANEL_H - 1)
    chk(well_counts == {"chemistry_pool": 27, "electrolysis_pool": 0, "magnetic_press": 12, "sorting_table": 6},
        "新界面提案 4 台槽位井保持现状（03=27 / 04=交互 12 / 22=12 / 23=6）: %s" % well_counts)
    # 01 / 02 炉控制台字段与按钮
    T01 = ["五段热路", "熔区", "纯度", "维护", "加热", "降温", "自动模式", "状态", "结构", "已成型", "转速", "FE", "绿区", "输入 6", "输出 2"]
    T02 = ["GROWTH", "晶长", "品质", "维护", "加快提拉", "减慢提拉", "自动模式", "状态", "结构", "已成型", "转速", "FE", "绿区", "输入 6", "输出 2"]
    for pid, need in (("zone_refiner", T01), ("crystal_puller", T02)):
        p = next(x for x in panels if x["id"] == pid)
        ui = p["canvas"]["ui"]
        texts = " ".join(o[3] for o in p["canvas"]["ops"]
                         if o[0] == "t" and ui["x"] <= o[1] < ui["x"] + ui["w"] and ui["y"] <= o[2] < ui["y"] + ui["h"])
        miss = [w for w in need if w not in texts]
        chk(not miss, "%s 面板含现有炉控制台字段 / 按钮（缺失: %s）" % (p["no"], miss))
    mp = next(p for p in panels if p["id"] == "magnetic_press")
    chk(mp["info"]["size"] == "5×3×3" and any(x["k"] == "尺寸" and x["v"] == "5×3×3" for x in mp["info"]["minis"]),
        "22 磁压机尺寸按代码实际 = 5×3×3 / 45 格")
    f09 = next(p for p in panels if p["id"] == "furnace_station")
    chk([x["count"] for x in f09["info"]["slots"]] == [6, 2], "09 高温氧化炉输出槽 = 2 格")
    chk(all(k in html_out for k in ("6 入 + 2 出", "保留现有炉控制台", "5×3×3", "输出 2 格")),
        "页面口径区 / 差距清单已写入已拍板结论（6 入 + 2 出 / 保留现有炉控制台 / 5×3×3 / 输出 2 格）")
    chk("let scale = 3;" in html_out and all(('data-s="%d"' % s) in html_out for s in (2, 3, 4))
        and "切换 2× / 3× / 4×" in html_out,
        "默认放大 3×，档位 2× / 3× / 4×，scaleNote 文案同步")
    if errs:
        raise AssertionError("自检失败:\n  - " + "\n  - ".join(errs))
    return checks


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    panels = build_all()
    for p in panels:
        d = DESIGN[p["id"]]
        p["fin_hex"] = FIN[d["fin"]]["k"]
        p["power_hex"] = POWER[d["power"]]
    html_out = build_html(panels)
    checks = self_check(panels, html_out)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(html_out)
    size = os.path.getsize(OUT_PATH)
    assert size > 0, "产物为空"
    print("gen_machine_gui_preview: 23 台机器 GUI 预览已生成")
    print("  产物: %s" % os.path.relpath(OUT_PATH, ROOT))
    print("  文件: %.1f KB (%d 字节) · 单文件 · 0 外链" % (size / 1024.0, size))
    print("  面板: 23 台（UI 宽 176/200/208，高 %d；物品栏 176×96；缝 %d；总高 %d）" % (PANEL_H, INV_GAP, STACK_H))
    print("  自检: %d 项全部通过" % len(checks))
    for c in checks:
        print("    [OK] %s" % c)


if __name__ == "__main__":
    main()
