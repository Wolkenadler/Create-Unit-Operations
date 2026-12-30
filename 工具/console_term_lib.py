# -*- coding: utf-8 -*-
"""终端（中控台）贴图共享像素画脚手架 —— 2026-12-30。

46 台机器各自的 machine_console_<machine> 贴图由 工具/console_designs/*.py
里的逐像素绘制函数产出，本文件提供统一的 16×16 画布、三档 palette 色板与
基础元件（机壳/斜角/铆钉/屏幕/表盘/视窗/散热栅/旋钮/灯/读数/管道/危险条…）。

约定
----
* 画布 ``Canvas`` 的每个像素存的是**颜色记号**（token）或字面 ``#rrggbb``：
    body / bodyHi / bodyLo / edge          —— 机壳（随 palette 变）
    frame / frameHi / frameLo / seam       —— 面板边框 / 缝隙（随 palette 变）
    rivet                                  —— 铆钉（随 palette 变）
    brass / brassHi / brassLo              —— 黄铜压边/饰件（三档一致）
    dark / screen / screenHi               —— 凹槽/屏幕底（三档一致，始终深色）
  三档 palette：neutral（未成型深蓝灰）/ clean（洁净搪瓷浅灰）/ steel（重工业枪钢）。
* 图案（玻璃内景、表盘指针、指示灯、液体、电弧…）用字面颜色，不随 palette 变。
* 输出 PNG 时所有通道 clamp 到 ≤238（与 v4 材质审计一致）。
* 每台机器必须自己调用 canvas 原语逐像素画 5 个面；禁止把同一张图复制拉伸到多面。
"""
import math

MAXLUM = 238
FACES = ("front", "side", "top", "back", "bottom")

# ── 三档 palette（token -> #rrggbb）─────────────────────────────────────────
PALETTES = {
    "neutral": {
        "body": "#40464c", "bodyHi": "#565d65", "bodyLo": "#2e3338",
        "edge": "#1b1f23",
        "frame": "#6f757d", "frameHi": "#8a919a", "frameLo": "#4a5058",
        "seam": "#2e3339", "rivet": "#969ca4",
        "brass": "#c8924a", "brassHi": "#e0b06a", "brassLo": "#8a5f2a",
        "dark": "#1b1f23", "screen": "#0d1115", "screenHi": "#16202a",
    },
    "clean": {
        "body": "#c6ccd2", "bodyHi": "#e0e5ea", "bodyLo": "#9aa2aa",
        "edge": "#5e666e",
        "frame": "#949ca4", "frameHi": "#b0b8c0", "frameLo": "#6e7680",
        "seam": "#a8afb6", "rivet": "#b8c0c8",
        "brass": "#c8924a", "brassHi": "#e0b06a", "brassLo": "#8a5f2a",
        "dark": "#262b31", "screen": "#0d1115", "screenHi": "#16202a",
    },
    "steel": {
        "body": "#2e3339", "bodyHi": "#424952", "bodyLo": "#202428",
        "edge": "#101316",
        "frame": "#606870", "frameHi": "#7c858e", "frameLo": "#3e444c",
        "seam": "#262b30", "rivet": "#848c94",
        "brass": "#c8924a", "brassHi": "#e0b06a", "brassLo": "#8a5f2a",
        "dark": "#101316", "screen": "#0d1115", "screenHi": "#16202a",
    },
}

TOKENS = set(PALETTES["neutral"].keys())

# ── 每台机器主体色（2026-12-30 追加）───────────────────────────────────────
# 三档 palette 的机壳/边框系（body/bodyHi/bodyLo/edge/frame/frameHi/frameLo/
# seam/rivet）由该机主体色派生：neutral 深一档 / clean 更亮更净 / steel 冷调钢化。
# 细节色（brass/brassHi/brassLo/dark/screen/screenHi）沿用原三档，保持细节不动。
MACHINE_PALETTES = {}
MACHINE_BODY_HEX = {}


def _hex_rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(MAXLUM, int(round(v)))) for v in rgb)


def _mul(rgb, f):
    return tuple(v * f for v in rgb)


def _mix(a, b, t):
    return tuple(a[i] * (1.0 - t) + b[i] * t for i in range(3))


def _uniq(rgb, used):
    """确保派生色与已用色不同（通道内微调 ≤238），避免色数塌缩。"""
    c = [max(0, min(MAXLUM, int(round(v)))) for v in rgb]
    tries = 0
    while tuple(c) in used and tries < 40:
        c[tries % 3] = max(0, min(MAXLUM, c[tries % 3] + (3 if (tries // 3) % 2 == 0 else -3)))
        tries += 1
    used.add(tuple(c))
    return "#%02x%02x%02x" % tuple(c)


def build_machine_palettes(body_hex):
    """由机器主体色派生 neutral（深一档）/ clean（更亮更净）/ steel（冷调钢化）三档。"""
    m = _hex_rgb(body_hex)
    l = 0.30 * m[0] + 0.59 * m[1] + 0.11 * m[2]
    out = {}
    specs = {
        "neutral": {
            "body": _mul(m, 0.82), "bodyHi": _mul(m, 1.03), "bodyLo": _mul(m, 0.62),
            "edge": _mul(m, 0.42), "frame": _mul(m, 0.95), "frameHi": _mul(m, 1.14),
            "frameLo": _mul(m, 0.66), "seam": _mul(m, 0.58), "rivet": _mul(m, 1.20),
        },
        "clean": {
            "body": _mix(m, (240, 240, 236), 0.55),
            "bodyHi": _mix(_mix(m, (240, 240, 236), 0.55), (248, 248, 246), 0.55),
            "bodyLo": _mix(m, (186, 186, 182), 0.35),
            "edge": _mul(m, 0.60),
            "frame": _mix(m, (232, 232, 228), 0.40),
            "frameHi": _mix(m, (246, 246, 243), 0.65),
            "frameLo": _mul(m, 0.90),
            "seam": _mix(m, (212, 212, 208), 0.28),
            "rivet": _mix(m, (250, 250, 248), 0.86),
        },
        "steel": {
            "body": _mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30),
            "bodyHi": _mix(_mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 1.28),
                           (200, 208, 216), 0.35),
            "bodyLo": _mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 0.66),
            "edge": _mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 0.40),
            "frame": _mix(_mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 1.12),
                          (150, 158, 166), 0.25),
            "frameHi": _mix(_mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 1.35),
                            (200, 208, 216), 0.35),
            "frameLo": _mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 0.72),
            "seam": _mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 0.55),
            "rivet": _mix(_mul(_mix((l * 0.62 + 18, l * 0.68 + 22, l * 0.76 + 26), m, 0.30), 1.45),
                          (220, 226, 232), 0.45),
        },
    }
    for pal in ("neutral", "clean", "steel"):
        p = dict(PALETTES[pal])          # brass/dark/screen 等细节色沿用原三档
        used = set()
        for k in ("dark", "screen", "screenHi", "brass", "brassHi", "brassLo"):
            used.add(clamp_hex(p[k]))
        for k in ("body", "bodyHi", "bodyLo", "edge", "frame", "frameHi",
                  "frameLo", "seam", "rivet"):
            p[k] = _uniq(specs[pal][k], used)
        out[pal] = p
    return out


def set_machine_body(mid, body_hex):
    MACHINE_BODY_HEX[mid] = body_hex
    MACHINE_PALETTES[mid] = build_machine_palettes(body_hex)


def get_palette(palette, mid=None):
    if mid is not None and mid in MACHINE_PALETTES:
        return MACHINE_PALETTES[mid][palette]
    return PALETTES[palette]

# ── 常用字面颜色（图案/指示）────────────────────────────────────────────────
GREEN = "#3fc46a"
GREEN_D = "#1e7a3e"
AMBER = "#e0aa38"
AMBER_D = "#9a6e1e"
RED = "#d94a32"
RED_D = "#8e2a1c"
CYAN = "#4fc8d8"
CYAN_D = "#237a88"
BLUE = "#4a8fd9"
ORANGE = "#e0873c"
ORANGE_D = "#a04f1e"
VIOLET = "#9a7be0"
GOLD = "#e8c45a"
WHITE = "#e0e4e8"
CHLORINE = "#c8d85a"
COPPER_HI, COPPER, COPPER_LO = "#e0a060", "#c8773a", "#7a4420"
STEEL_HI, STEEL_M, STEEL_LO = "#b0b8c0", "#8a929a", "#5a6068"
PLASMA = "#b48cf0"
ARC = "#7fe0ff"

# 3×5 微型字体（读数/铭牌用）
_FONT = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
    "A": ("111", "101", "111", "101", "101"),
    "C": ("111", "100", "100", "100", "111"),
    "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "F": ("111", "100", "110", "100", "100"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "L": ("100", "100", "100", "100", "111"),
    "N": ("111", "101", "101", "101", "101"),
    "O": ("111", "101", "101", "101", "111"),
    "P": ("111", "101", "111", "100", "100"),
    "R": ("111", "101", "110", "101", "101"),
    "S": ("111", "100", "111", "001", "111"),
    "T": ("111", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "111"),
    "V": ("101", "101", "101", "101", "010"),
    "X": ("101", "101", "010", "101", "101"),
    "Z": ("111", "001", "010", "100", "111"),
    "-": ("000", "000", "111", "000", "000"),
    ".": ("000", "000", "000", "000", "010"),
    "%": ("101", "001", "010", "100", "101"),
    " ": ("000", "000", "000", "000", "000"),
}


def _h(seed, x, y):
    raw = ("%s|%d|%d" % (seed, x, y)).encode()
    n = 2166136261
    for b in raw:
        n = ((n ^ b) * 16777619) & 0xFFFFFFFF
    return (n % 1000) / 1000.0


def clamp_hex(c):
    """#rrggbb -> (r,g,b)，逐通道 ≤238。"""
    assert isinstance(c, str) and len(c) == 7 and c[0] == "#", c
    return tuple(min(MAXLUM, int(c[i:i + 2], 16)) for i in (1, 3, 5))


def resolve(token_or_hex, palette, mid=None):
    if token_or_hex in TOKENS:
        return get_palette(palette, mid)[token_or_hex]
    return token_or_hex


class Canvas:
    """16×16 像素画布；像素值 = 颜色记号或 #rrggbb。"""

    def __init__(self, fill="body"):
        self.g = [[fill for _ in range(16)] for _ in range(16)]

    # ── 基础 ──
    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < 16 and 0 <= y < 16:
            self.g[y][x] = c

    def get(self, x, y):
        return self.g[y][x]

    def fill(self, c):
        for y in range(16):
            for x in range(16):
                self.g[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.px(x, y, c)

    def hline(self, x0, x1, y, c):
        for x in range(int(x0), int(x1) + 1):
            self.px(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(int(y0), int(y1) + 1):
            self.px(x, y, c)

    def frame(self, x0, y0, x1, y1, c):
        self.hline(x0, x1, y0, c)
        self.hline(x0, x1, y1, c)
        self.vline(x0, y0, y1, c)
        self.vline(x1, y0, y1, c)

    def box(self, x0, y0, x1, y1, fill_c, border_c=None):
        if border_c is not None:
            self.frame(x0, y0, x1, y1, border_c)
        self.rect(x0 + (border_c is not None), y0 + (border_c is not None),
                  x1 - (border_c is not None), y1 - (border_c is not None), fill_c)

    def line(self, x0, y0, x1, y1, c):
        """Bresenham 直线（含端点）。"""
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    # ── 机壳 ──
    def brushed(self, seed="m", lt="bodyHi", dk="bodyLo", hi=0.78, lo=0.16):
        """拉丝金属颗粒：确定性、稀疏。"""
        for y in range(1, 15):
            for x in range(1, 15):
                t = _h(seed, x // 2, y)
                if t > hi:
                    self.g[y][x] = lt
                elif t < lo:
                    self.g[y][x] = dk

    def chassis(self, seed="chassis", rivets=True, bevel=True, border=True,
                brush=True):
        """标准搪瓷/金属机壳：body 底 + 拉丝 + 1px 描边 + 内斜角 + 四角铆钉。"""
        self.fill("body")
        if brush:
            self.brushed(seed)
        if border:
            for i in range(16):
                self.px(i, 0, "edge")
                self.px(i, 15, "edge")
                self.px(0, i, "edge")
                self.px(15, i, "edge")
        if bevel:
            self.hline(1, 14, 1, "bodyHi")
            self.vline(1, 1, 14, "bodyHi")
            self.hline(1, 14, 14, "bodyLo")
            self.vline(14, 1, 14, "bodyLo")
        if rivets:
            for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
                self.rivet(x, y)

    def rivet(self, x, y):
        self.px(x, y, "rivet")
        self.px(x + 1, y, "frameLo")

    # ── 面板 / 视窗 / 屏幕 ──
    def plate(self, x0, y0, x1, y1, fill_c="dark", border_c="edge"):
        self.box(x0, y0, x1, y1, fill_c, border_c)

    def win(self, x0, y0, x1, y1, rim="brass", gasket="dark", glass="#0c1014"):
        """带黄铜压边 + 炭黑密封圈的观察窗；返回可绘制内景的 (ix0,iy0,ix1,iy1)。"""
        self.frame(x0, y0, x1, y1, rim)
        # 压边高光/暗边
        self.hline(x0, x1, y0, "brassHi")
        self.vline(x0, y0, y1, "brassHi")
        self.hline(x0, x1, y1, "brassLo")
        self.vline(x1, y0, y1, "brassLo")
        self.frame(x0 + 1, y0 + 1, x1 - 1, y1 - 1, gasket)
        self.rect(x0 + 2, y0 + 2, x1 - 2, y1 - 2, glass)
        return (x0 + 2, y0 + 2, x1 - 2, y1 - 2)

    def crt(self, x0, y0, x1, y1, scan=True):
        """炭黑 CRT 屏（无黄铜边）；返回内区。"""
        self.frame(x0, y0, x1, y1, "frameLo")
        self.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, "screen")
        if scan:
            for y in range(y0 + 2, y1 - 1, 2):
                self.hline(x0 + 1, x1 - 1, y, "screenHi")
        return (x0 + 1, y0 + 1, x1 - 1, y1 - 1)

    def readout(self, x, y, text, color=AMBER):
        """3×5 像素字体；返回结束 x。"""
        cx = int(x)
        for ch in text.upper():
            gl = _FONT.get(ch, _FONT[" "])
            for gy, row in enumerate(gl):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        self.px(cx + gx, y + gy, color)
            cx += 4
        return cx

    # ── 仪表 / 控件 ──
    def dial(self, cx, cy, r, angle, face="#10171d", rim="brass",
             needle=AMBER, ticks="#5b6570"):
        """圆形表盘：rim 外圈、face 表底、四向刻度、从中心指向 angle 度的指针（0=上，顺时针）。"""
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                if d <= r + 0.35:
                    self.px(x, y, rim if d > r - 0.75 else face)
        # 四向刻度
        for (dx, dy) in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            self.px(cx + dx * max(1, int(r) - 1), cy + dy * max(1, int(r) - 1), ticks)
        rad = math.radians(angle)
        ln = max(1.0, r - 0.8)
        nx = cx + math.sin(rad) * ln
        ny = cy - math.cos(rad) * ln
        self.line(cx, cy, round(nx), round(ny), needle)
        self.px(cx, cy, rim if rim != "brass" else "brassHi")

    def knob(self, x, y, pointer=45, base="brass", pointer_c="dark"):
        """3×3 旋钮（左上角 x,y）：高光左上、暗右下、中心指针。"""
        hi = base + "Hi" if (base + "Hi") in TOKENS else base
        lo = base + "Lo" if (base + "Lo") in TOKENS else base
        self.rect(x, y, x + 2, y + 2, base)
        self.px(x, y, hi)
        self.px(x + 1, y, hi)
        self.px(x, y + 1, hi)
        self.px(x + 2, y + 2, lo)
        self.px(x + 2, y + 1, lo)
        self.px(x + 1, y + 2, lo)
        self.px(x + 1, y + 1, pointer_c)
        rad = math.radians(pointer)
        self.px(round(x + 1 + math.sin(rad)), round(y + 1 - math.cos(rad)), pointer_c)

    def leds(self, x, y, colors, block=2):
        """指示灯排：每个灯 2×2（block=2）或 1×1（block=1），外加深色灯座。"""
        n = len(colors)
        self.rect(x - 1, y - 1, x + n * (block + 1) - 1, y + block, "dark")
        for i, c in enumerate(colors):
            bx = x + i * (block + 1)
            if block == 2:
                self.rect(bx, y, bx + 1, y + 1, c)
                self.px(bx, y, WHITE)
            else:
                self.px(bx, y, c)

    def bar(self, x0, y0, x1, y1, frac, accent, back="dark", border="edge"):
        """水平进度/液位条。"""
        self.box(x0, y0, x1, y1, back, border)
        w = x1 - x0 - 1
        n = max(0, min(w, int(round(w * max(0.0, min(1.0, frac))))))
        for i in range(n):
            self.vline(x0 + 1 + i, y0 + 1, y1 - 1, accent)

    def vlevel(self, x0, y0, x1, y1, frac, liquid, hi=None, back="#0c1014"):
        """竖液位管：液体自下而上填充。"""
        self.box(x0, y0, x1, y1, back, "frameLo")
        h = y1 - y0 - 1
        n = max(0, min(h, int(round(h * max(0.0, min(1.0, frac))))))
        for i in range(n):
            y = y1 - 1 - i
            self.hline(x0 + 1, x1 - 1, y, liquid)
            if hi and i == n - 1:
                self.hline(x0 + 1, x1 - 1, y, hi)

    # ── 散热 / 管道 / 危险条 ──
    def vent(self, x0, y0, x1, y1, horizontal=True, dark_c="dark", hi_c="seam"):
        if horizontal:
            for y in range(y0, y1 + 1):
                self.hline(x0, x1, y, dark_c if (y - y0) % 2 == 0 else hi_c)
        else:
            for x in range(x0, x1 + 1):
                self.vline(x, y0, y1, dark_c if (x - x0) % 2 == 0 else hi_c)

    def pipe_h(self, y, x0, x1, mat="copper"):
        """水平管道（3px 粗：y 高光 / y+1 主体 / y+2 暗边）。"""
        hi, mid, lo = _MATS[mat]
        self.hline(x0, x1, y, hi)
        self.hline(x0, x1, y + 1, mid)
        self.hline(x0, x1, y + 2, lo)

    def pipe_v(self, x, y0, y1, mat="copper"):
        """竖直管道（3px 粗：x 高光 / x+1 主体 / x+2 暗边）。"""
        hi, mid, lo = _MATS[mat]
        self.vline(x, y0, y1, hi)
        self.vline(x + 1, y0, y1, mid)
        self.vline(x + 2, y0, y1, lo)

    def hazard(self, x0, y0, x1, y1):
        """黄黑斜纹警示条。"""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, AMBER if ((x + y) % 4) < 2 else "dark")

    def tag(self, x0, y0, x1, y1, color, line=None):
        """铭牌色条（机器识别色）；可带浅色刻线。"""
        self.rect(x0, y0, x1, y1, color)
        self.hline(x0, x1, y0, WHITE)
        self.hline(x0, x1, y1, color)
        if line:
            self.hline(x0 + 1, max(x0 + 1, x1 - 1), y0 + 1, line)

    # ── 简化版（2026-12-30 减法重绘）──────────────────────────────────────
    # 约束：每面 3–7 色、无孤立像素（4 邻至少一个同色）、通道 ≤238。
    # 建议只用 body + edge 打底（平涂无噪点），再加 brass / dark 与 1–2 个字面色。
    def flat(self, border=True, bevel=False):
        """平涂机壳：body 底 + 1px edge 描边（可选 bodyHi 顶/左亮边）。无噪点/无铆钉。"""
        self.fill("body")
        if border:
            self.frame(0, 0, 15, 15, "edge")
        if bevel:
            self.hline(1, 14, 1, "bodyHi")
            self.vline(1, 1, 14, "bodyHi")

    def simple_win(self, x0, y0, x1, y1, rim="brass", cavity="dark"):
        """大观察窗（减法版）：1px 单色外框 + 单色内腔；返回内区 (x0+1..x1-1)。"""
        self.frame(x0, y0, x1, y1, rim)
        self.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, cavity)
        return (x0 + 1, y0 + 1, x1 - 1, y1 - 1)

    def big_dial(self, cx, cy, r, angle, rim="brass", face="dark", needle=AMBER,
                 needle_w=2):
        """大表盘（减法版）：单色外圈 + 单色表底 + 2px 粗指针（无刻度/无小字）。"""
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                if d <= r + 0.35:
                    self.px(x, y, rim if d > r - 0.8 else face)
        rad = math.radians(angle)
        ln = max(1.5, r - 1.2)
        steps = int(ln * 2) + 1
        for i in range(steps + 1):
            t = ln * i / steps
            nx = cx + math.sin(rad) * t
            ny = cy - math.cos(rad) * t
            for dy in range(needle_w):
                for dx in range(needle_w):
                    self.px(int(round(nx)) + dx, int(round(ny)) + dy, needle)
        # 中心 2×2 轮毂同指针色（保证连通、不孤立）
        self.rect(int(round(cx)), int(round(cy)), int(round(cx)) + 1,
                  int(round(cy)) + 1, needle)

    def simple_bar(self, x0, y0, x1, y1, frac, fill_c, back_c="dark",
                   border_c="edge"):
        """粗进度条（减法版）：1px 外框 + 整块填充，无逐格刻度。"""
        self.frame(x0, y0, x1, y1, border_c)
        self.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, back_c)
        w = x1 - x0 - 1
        n = max(0, min(w, int(round(w * max(0.0, min(1.0, frac))))))
        if n > 0:
            self.rect(x0 + 1, y0 + 1, x0 + n, y1 - 1, fill_c)

    def simple_vent(self, x0, y0, x1, y1, c="edge", gap=1):
        """粗百叶（减法版）：横条 2px + gap 行背景，避开 1px 碎线/孤立像素。"""
        y = y0
        while y <= y1:
            for dy in range(2):
                if y + dy <= y1:
                    self.hline(x0, x1, y + dy, c)
            y += 2 + gap

    def simple_stripes(self, x0, y0, x1, y1, c1=AMBER, c2="dark", band=2):
        """水平粗警示条（band 行 c1 / band 行 c2），避免斜纹产生孤立像素。"""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, c1 if ((y - y0) // band) % 2 == 0 else c2)

    def simple_pipe_h(self, y, x0, x1, c="brass", w=3):
        """粗水平管：w 行同色整块（无高光/阴影分层，省颜色）。"""
        self.rect(x0, y, x1, y + w - 1, c)

    def simple_pipe_v(self, x, y0, y1, c="brass", w=3):
        """粗竖直管：w 列同色整块。"""
        self.rect(x, y0, x + w - 1, y1, c)

    # ── 导出 ──
    def rgb_grid(self, palette, mid=None):
        out = []
        for row in self.g:
            out.append([clamp_hex(resolve(c, palette, mid=mid)) for c in row])
        return out

    def validate(self):
        assert len(self.g) == 16 and all(len(r) == 16 for r in self.g)
        for row in self.g:
            for c in row:
                assert c in TOKENS or (isinstance(c, str) and len(c) == 7 and c[0] == "#"), c


def audit_rgb_grid(grid, label="?"):
    """减法审计：3–7 色 / 无孤立像素（4 邻至少一同色）/ 通道 ≤238。返回 (色数, 孤立数, 最大通道)。"""
    colors = {}
    maxch = 0
    for row in grid:
        for c in row:
            maxch = max(maxch, c[0], c[1], c[2])
            colors[c] = colors.get(c, 0) + 1
    assert maxch <= MAXLUM, (label, "亮部", maxch)
    iso = []
    for y in range(16):
        for x in range(16):
            c = grid[y][x]
            ok = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16 and grid[ny][nx] == c:
                    ok = True
                    break
            if not ok:
                iso.append((x, y))
    assert 3 <= len(colors) <= 7, (label, "色数 %d 不在 3..7" % len(colors),
                                   sorted(colors))
    assert not iso, (label, "孤立像素", iso[:6], len(iso))
    return len(colors), len(iso), maxch


_MATS = {
    "copper": (COPPER_HI, COPPER, COPPER_LO),
    "steel": (STEEL_HI, STEEL_M, STEEL_LO),
    "brass": ("#e0b06a", "#c8924a", "#8a5f2a"),
    "red": ("#e06a50", "#c04a32", "#7a2a1c"),
    "blue": ("#6aace8", "#4a8fd9", "#235a8e"),
}


def render_face(design, face, palette, mid=None):
    """返回 16×16 RGB 的 PIL.Image；mid 给定时用该机器主体色派生的三档 palette。"""
    from PIL import Image
    c = Canvas()
    fn = design[face]
    fn(c)
    c.validate()
    im = Image.new("RGB", (16, 16), (0, 0, 0))
    grid = c.rgb_grid(palette, mid=mid)
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), grid[y][x])
    return im


def validate_design(mid, design):
    for face in FACES:
        assert callable(design.get(face)), "%s 缺 %s 绘制函数" % (mid, face)
        for pal in PALETTES:
            render_face(design, face, pal, mid=mid)
    assert isinstance(design.get("desc"), str) and design["desc"].strip(), "%s 缺 desc" % mid
