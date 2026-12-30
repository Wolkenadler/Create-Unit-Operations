# -*- coding: utf-8 -*-
"""
预览/木质研究桌-20261228/_work/texgen.py —— 朴素工作台（第三版）16×16 逐面像素贴图（确定性生成）。

口径：
  · 6 张方块面贴图（top / front / side_e / side_w / back / bottom）+ 3 张场景布景（工坊木板地 / 草皮 / 泥土）；
  · 每张 16×16 逐面手绘（不复制 / 不拉伸原版木板，不镜像 / 不跨件共用）；
  · 每面 3–7 色、逐通道 ≤238、0 个孤立像素（4 邻域里至少有一个同色邻居）；
  · 所有「研究 / 工作台」的细节都画在 2D 贴图里（台面：木板 + 锯口刀痕 + 铅笔线 + 摊开图纸 / 墨水瓶 / 笔 / 黄铜尺 / 锯与槌剪影；
    正面：厚台沿 + 抽屉 + 黄铜拉手；侧 / 背面：木纹 + 钉痕 + 挂钩剪影 + 黄铜标牌；底面：木板 + 腿根）。

用法： python texgen.py   （校验并写 textures.json，幂等）
"""
import base64
import json
import os
import struct
import sys
import zlib

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))

PALETTE = {
    # 木质（胡桃暖棕）
    "WOOD_S": ("#4e2e18", "木·最深（桌下暗部 / 板缝阴影）"),
    "WOOD_D": ("#6b4223", "木·深（板缝 / 边框阴影 / 钉痕）"),
    "WOOD_B": ("#8f5a30", "木·基色（台体主色）"),
    "WOOD_L": ("#ad7440", "木·亮（板面高光 / 倒角）"),
    "WOOD_H": ("#c48a50", "木·顶光（板条上棱）"),
    # 纸 / 墨 / 黄铜
    "PAPER": ("#e8dec0", "纸·基色（图纸 / 笔杆）"),
    "INK": ("#2c3a55", "墨·深蓝黑（字迹 / 墨水瓶 / 工具剪影）"),
    "BRASS": ("#d9b24c", "黄铜·基色（拉手 / 尺 / 瓶口 / 夹子）"),
    "BRASS_H": ("#ecd282", "黄铜·高光（拉手反光）"),
    # 场景（仅 3D 展台用，不属于方块本体）
    "G_B": ("#b89a6e", "场景·工坊地板木·基色"),
    "G_L": ("#d0b487", "场景·工坊地板木·亮"),
    "G_D": ("#967a52", "场景·工坊地板木·暗"),
    "G_S": ("#7a6040", "场景·工坊地板木·缝"),
    "GR": ("#5e9648", "场景·草皮·基色"),
    "GR_L": ("#78b05a", "场景·草皮·亮"),
    "GR_D": ("#48783a", "场景·草皮·暗"),
    "DIRT": ("#7c583c", "场景·泥土·基色"),
    "DIRT_L": ("#946c4c", "场景·泥土·亮"),
    "DIRT_D": ("#60442c", "场景·泥土·暗"),
}

CHAR = {
    "s": "WOOD_S", "d": "WOOD_D", "b": "WOOD_B", "l": "WOOD_L", "h": "WOOD_H",
    "P": "PAPER", "k": "INK",
    "r": "BRASS", "y": "BRASS_H",
    "o": "G_B", "O": "G_L", "q": "G_D", "Q": "G_S",
    "a": "GR", "A": "GR_L", "e": "GR_D",
    "t": "DIRT", "T": "DIRT_L", "u": "DIRT_D",
}


def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self, w=16, h=16, fill=None):
        self.w, self.h = w, h
        self.px = [[fill] * w for _ in range(h)]

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = ch

    def rect(self, x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, ch)

    def frame(self, x0, y0, x1, y1, ch):
        for x in range(x0, x1 + 1):
            self.put(x, y0, ch); self.put(x, y1, ch)
        for y in range(y0, y1 + 1):
            self.put(x0, y, ch); self.put(x1, y, ch)

    def hline(self, y, x0, x1, ch):
        for x in range(x0, x1 + 1):
            self.put(x, y, ch)

    def vline(self, x, y0, y1, ch):
        for y in range(y0, y1 + 1):
            self.put(x, y, ch)

    def clean_isolated(self, max_pass=8):
        """把手绘叠加后留下的孤立像素并入 4 邻域里最多的颜色（确定性；同票按 上/左/右/下）。"""
        order = ((0, -1), (-1, 0), (1, 0), (0, 1))
        for _ in range(max_pass):
            changed = False
            snap = [row[:] for row in self.px]
            for y in range(self.h):
                for x in range(self.w):
                    ch = snap[y][x]
                    nb = []
                    for dx, dy in order:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.w and 0 <= ny < self.h:
                            nb.append(snap[ny][nx])
                    if ch in nb:
                        continue
                    best, best_n = None, -1
                    for c in nb:
                        n = nb.count(c)
                        if n > best_n:
                            best, best_n = c, n
                    if best is not None and best != ch:
                        self.px[y][x] = best
                        changed = True
            if not changed:
                return

    def rows(self):
        out = []
        for row in self.px:
            if any(c is None for c in row):
                raise ValueError("贴图有未填像素")
            out.append("".join(row))
        return out


# ── 共用木纹件 ──────────────────────────────────────────────────────────────
def planks(c, x0, y0, x1, y1, seams=(8, 4, 10, 6), light="l", base="b", seam="d", dash="b",
           top="h"):
    """4 行一条的错缝木板（跨块无缝板纹，非原版复制）：

        行 a   = 顶光 top     行 a+1 = 亮行（带 2px 基色短划）   行 a+2 = 基色（带 2px 顶光短划）
        行 a+3 = 板缝 seam；每条板一道 1px 竖缝（占 a..a+2 三行，接板缝行）。

    末尾不足 4 行的残带：≥2 行 = 亮行 + 缝行；=1 行 = 亮行。
    """
    band = 0
    y = y0
    while y <= y1:
        yb = min(y + 3, y1)
        c.hline(y, x0, x1, top)
        for yy in range(y + 1, yb):
            c.hline(yy, x0, x1, light if yy == y + 1 else base)
        if yb > y:
            c.hline(yb, x0, x1, seam)
        if y + 2 <= yb - 1:
            sx = x0 + 1 + (band * 2) % 3
            k = 0
            while sx + 2 <= x1 - 1:
                if k % 2 == 0:
                    c.put(sx, y + 1, base); c.put(sx + 1, y + 1, base)
                    c.put(sx, y + 2, top); c.put(sx + 1, y + 2, top)
                sx += 5
                k += 1
        if yb - y >= 2:
            vx = x0 + (seams[band % len(seams)] % max(1, x1 - x0))
            if x0 <= vx <= x1:
                for yy in range(y, yb):
                    c.put(vx, yy, seam)
        y = yb + 1
        band += 1
    c.clean_isolated()


def leg_strip(c, x0, x1, y0, y1, light="l", base="b", seam="d"):
    """腿立面：左亮 / 中基色 / 右暗，带 2 处 2px 竖向木纹暗划。"""
    c.vline(x0, y0, y1, light)
    if x1 - x0 >= 2:
        c.vline(x0 + 1, y0, y1, base)
        c.vline(x1, y0, y1, seam)
    else:
        c.vline(x1, y0, y1, base)
    if y1 - y0 >= 8:
        for yy in (y0 + 3, y0 + 8):
            if yy + 1 <= y1:
                c.put(x0 + 1, yy, seam); c.put(x0 + 1, yy + 1, seam)


# ── 方块 6 面（朴素工作台：细节全在 2D 贴图） ────────────────────────────────
def _plank_rows(c, seams, grain_l=((2, 9, 13), (3, 10), (1, 8, 12), (4, 11))):
    """4 条 4 行木板：h/l/b/d 四行 + 亮行 2px 基色短划 + 基行 2px 顶光短划 + 错缝竖缝。"""
    for i in range(4):
        y = i * 4
        c.hline(y, 0, 15, "h")
        c.hline(y + 1, 0, 15, "l")
        c.hline(y + 2, 0, 15, "b")
        c.hline(y + 3, 0, 15, "d")
        for x in grain_l[i]:
            if x + 1 <= 14:
                c.put(x, y + 1, "b"); c.put(x + 1, y + 1, "b")
        sx = 1 + i
        while sx + 2 <= 14:
            c.put(sx, y + 2, "h"); c.put(sx + 1, y + 2, "h")
            sx += 9
        vx = seams[i]
        for yy in range(y, y + 3):
            c.put(vx, yy, "d")


def tex_bench_top():
    """台面俯视（16×16，7 色：木 h/l/b/d + 纸 P + 墨 k + 黄铜 r）—— 干净版。

    布局（图像上方 = 方块正面 / 抽屉侧）：上左 = 摊开的图纸（黄铜夹 + 标题 + 2×2 示意图 + 底线）；
    上右 = 墨水瓶（铜口 + 墨身）；中右 = 笔（黄铜尖 + 墨色杆）；右下 = 手锯剪影（锯柄 3×2 + 锯片 2×4）；
    下左 = 黄铜尺条（10px 贴底边）；其余：4 条错缝木板 + 2px 顺纹 + 3 处克制的锯口 + 2 处铅笔痕。
    """
    c = Canvas(fill="b")
    _plank_rows(c, seams=(11, 4, 12, 6))
    # 锯口 / 刀痕（克制的 3 对 2px）
    for (x, y) in ((11, 0), (2, 10), (7, 12)):
        c.put(x, y, "d"); c.put(x + 1, y, "d")
    # 铅笔记号（1 个 2×2 角标）
    c.rect(9, 7, 10, 8, "k")
    # 摊开的图纸（x1..7, y2..8）：纸底 + 黄铜夹 + 标题行 + 2×2 示意图 + 2 行字迹 + 底线
    c.rect(1, 2, 7, 8, "P")
    c.rect(1, 1, 2, 2, "r")
    c.hline(3, 2, 6, "k")
    c.rect(2, 5, 3, 6, "k")
    c.hline(5, 5, 6, "k")
    c.hline(7, 2, 6, "k")
    # 墨水瓶（右上 x12..13：铜口 1 行 + 墨身 2×2）
    c.hline(2, 12, 13, "r")
    c.rect(12, 3, 13, 4, "k")
    # 笔（y10：黄铜尖 2px + 墨杆 3px）
    c.hline(10, 9, 10, "r")
    c.hline(10, 11, 13, "k")
    # 手锯剪影（右下：锯柄 3×2 + 锯片 2×4）
    c.rect(12, 9, 14, 10, "k")
    c.rect(13, 11, 14, 14, "k")
    # 黄铜尺条（贴底边：10px + 底行板缝当影线）
    c.hline(14, 1, 10, "r")
    c.clean_isolated()
    return c.rows()


def _drawer_frame(c, x0, y0, x1, y1):
    """抽屉面板：外围 2px 深框（已由 fill=d 提供）+ 内部亮面 + 2px 木纹；返回内部区域供画拉手。"""
    c.rect(x0, y0, x1, y1, "d")
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, "l")


def _sides_top_band(c, b_left, d_left, chip=None):
    """四个侧面的厚台沿（行 0..3）：顶光 / 亮 + 2px 木纹 / 基 + 2px 暗纹 / 阴影。"""
    c.hline(0, 0, 15, "h")
    c.hline(1, 0, 15, "l")
    for x in b_left:
        c.put(x, 1, "b"); c.put(x + 1, 1, "b")
    c.hline(2, 0, 15, "b")
    for x in d_left:
        c.put(x, 2, "d"); c.put(x + 1, 2, "d")
    c.hline(3, 0, 15, "d")
    if chip:
        c.rect(chip[0], chip[1], chip[0] + 1, chip[1] + 1, "s")


def _strip_bottom(c, y0):
    """底部（y0..15）画「两角桌腿 + 中间暗部」：cols 0..2 / 13..15 深色腿，cols 3..12 最深暗部。"""
    c.rect(0, y0, 2, 15, "d")
    c.rect(13, y0, 15, 15, "d")
    c.rect(3, y0, 12, 15, "s")


def tex_bench_north():
    """北面 / 正面（抽屉面 ①）：厚台沿 4 行 + 单抽屉（列 2..13 行 5..11，4×2 黄铜拉手居中）+ 底部两角腿 / 暗部（7 色）。"""
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(3, 10), d_left=(6, 12), chip=(8, 2))
    c.rect(0, 4, 15, 12, "d")
    _drawer_frame(c, 1, 4, 14, 12)
    # 抽屉木纹（2px 基色短划）
    for (x, y) in ((3, 6), (10, 6), (3, 10), (10, 10)):
        c.put(x, y, "b"); c.put(x + 1, y, "b")
    # 黄铜拉手 4×2（行 8..9，列 6..9：上基色下高光）
    c.hline(8, 6, 9, "r")
    c.hline(9, 6, 9, "y")
    _strip_bottom(c, 13)
    c.clean_isolated()
    return c.rows()


def tex_bench_south():
    """南面 / 背面（抽屉面 ②）：同款厚台沿 + 上下两层窄抽屉（各 4 行，2×2 黄铜拉手）+ 底部两角腿 / 暗部（7 色）。"""
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(5,), d_left=(9,), chip=None)
    c.rect(0, 4, 15, 11, "d")
    # 上层抽屉（行 4..7）
    _drawer_frame(c, 1, 4, 14, 7)
    c.hline(5, 6, 7, "r"); c.hline(6, 6, 7, "y")
    # 下层抽屉（行 8..11）
    _drawer_frame(c, 1, 8, 14, 11)
    c.hline(9, 8, 9, "r"); c.hline(10, 8, 9, "y")
    # 木纹（2px）
    c.hline(5, 3, 4, "b"); c.hline(5, 10, 11, "b")
    c.hline(9, 3, 4, "b"); c.hline(9, 11, 12, "b")
    _strip_bottom(c, 12)
    c.clean_isolated()
    return c.rows()


def tex_bench_east():
    """东面（抽屉面 ③）：同款厚台沿 + 单抽屉（拉手偏上 4×2 + 2×2 黄铜锁牌）+ 底部两角腿 / 暗部（7 色）。"""
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(4,), d_left=(11,), chip=None)
    c.rect(0, 4, 15, 12, "d")
    _drawer_frame(c, 1, 4, 14, 12)
    # 竖向 2px 木纹
    for x in (4, 11):
        c.vline(x, 6, 7, "b")
        c.vline(x, 10, 11, "b")
    # 黄铜拉手 4×2（行 6..7，列 6..9）
    c.hline(6, 6, 9, "r")
    c.hline(7, 6, 9, "y")
    # 黄铜锁牌 2×2（行 10..11，列 7..8）
    c.rect(7, 10, 8, 11, "r")
    _strip_bottom(c, 13)
    c.clean_isolated()
    return c.rows()


def tex_bench_west():
    """西面（抽屉面 ④）：同款厚台沿 + 单抽屉（拉手偏左 4×2）+ 底部横档（亮 / 影 2 行）+ 两角腿 / 暗部（7 色）。"""
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(8,), d_left=(2,), chip=None)
    c.rect(0, 4, 15, 11, "d")
    _drawer_frame(c, 1, 4, 14, 11)
    c.hline(6, 3, 4, "b"); c.hline(6, 11, 12, "b")
    c.hline(9, 4, 5, "b"); c.hline(9, 10, 11, "b")
    # 黄铜拉手 4×2（行 7..8，列 4..7：偏左）
    c.hline(7, 4, 7, "r")
    c.hline(8, 4, 7, "y")
    # 底部横档（行 12..13）：亮 / 影；木纹短划
    c.hline(12, 0, 15, "l")
    c.hline(12, 5, 6, "b"); c.hline(12, 11, 12, "b")
    c.hline(13, 0, 15, "d")
    _strip_bottom(c, 14)
    c.clean_isolated()
    return c.rows()


def tex_bench_bottom():
    """底面俯视：4 行错缝木板（亮 / 基 / 缝 + 2px 亮划 + 错缝）+ 四角 3×3 腿根（3 色）。"""
    c = Canvas(fill="b")
    planks(c, 0, 0, 15, 15, seams=(10, 5, 12, 6), light="l", base="b", seam="d", dash="l", top="l")
    for (x, y) in ((0, 0), (13, 0), (0, 13), (13, 13)):
        c.rect(x, y, x + 2, y + 2, "d")
    return c.rows()


# ── 场景（3D 展台地板 / 草皮 / 泥土；不属于方块本体） ────────────────────────
def tex_g_planks():
    c = Canvas(fill="o")
    planks(c, 0, 0, 15, 15, seams=(9, 4, 12, 6), light="O", base="o", seam="Q", dash="o", top="O")
    return c.rows()


def _clusters(c, base, grid):
    c.rect(0, 0, 15, 15, base)
    for gy, row in enumerate(grid):
        for gx, ch in enumerate(row):
            if ch != base:
                c.rect(gx * 2, gy * 2, gx * 2 + 1, gy * 2 + 1, ch)


def tex_g_grass():
    c = Canvas()
    _clusters(c, "a", [
        "aAaaeaaA", "aaeaaAae", "AaaeAaae", "aaaeeaAa",
        "eAaaaaeA", "aeAaeaaa", "aaeAaAaa", "AaaaaaeA",
    ])
    return c.rows()


def tex_g_dirt():
    c = Canvas()
    _clusters(c, "t", [
        "tTtttuTt", "ttutttTt", "TttTttut", "tttuTttt",
        "tTtttutT", "utTttttu", "tttutTtt", "TttttutT",
    ])
    return c.rows()


TEXTURES = [
    ("bench_top", "bench", "台面俯视（错缝木板 + 图纸 / 墨水瓶 / 笔 / 黄铜尺 / 手锯剪影 + 锯口 + 铅笔痕）", tex_bench_top),
    ("bench_north", "bench", "北面 / 正面（厚台沿 + 单抽屉 + 4×2 黄铜拉手 + 底部两角腿 / 暗部）", tex_bench_north),
    ("bench_east", "bench", "东面（厚台沿 + 单抽屉：拉手偏上 + 2×2 黄铜锁牌 + 底部两角腿 / 暗部）", tex_bench_east),
    ("bench_south", "bench", "南面 / 背面（厚台沿 + 上下两层窄抽屉 + 2×2 黄铜拉手 + 底部两角腿 / 暗部）", tex_bench_south),
    ("bench_west", "bench", "西面（厚台沿 + 单抽屉：拉手偏左 + 底部横档 + 两角腿 / 暗部）", tex_bench_west),
    ("bench_bottom", "bench", "底面（错缝木板 + 四角腿根）", tex_bench_bottom),
    ("g_planks", "scene", "工坊地板（场景布景）", tex_g_planks),
    ("g_grass", "scene", "草皮（场景布景）", tex_g_grass),
    ("g_dirt", "scene", "泥土（场景布景）", tex_g_dirt),
]


def png_b64(rows):
    h, w = len(rows), len(rows[0])
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for ch in row:
            r, g, b = hex_rgb(PALETTE[CHAR[ch]][0])
            raw += bytes((r, g, b, 255))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return base64.b64encode(png).decode("ascii")


def validate(name, rows):
    if len(rows) != 16 or any(len(r) != 16 for r in rows):
        raise ValueError("%s 不是 16×16" % name)
    used = sorted(set("".join(rows)))
    for ch in used:
        if ch not in CHAR:
            raise ValueError("%s 未定义字符 %r" % (name, ch))
    max_ch = 0
    for ch in used:
        r, g, b = hex_rgb(PALETTE[CHAR[ch]][0])
        max_ch = max(max_ch, r, g, b)
    isolated, iso_list = 0, []
    for y in range(16):
        for x in range(16):
            ch = rows[y][x]
            ok = any(0 <= x + dx < 16 and 0 <= y + dy < 16 and rows[y + dy][x + dx] == ch
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if not ok:
                isolated += 1
                iso_list.append((x, y, ch))
    return {"name": name, "colors": len(used), "max_ch": max_ch, "isolated": isolated,
            "isolated_px": iso_list, "chars": used,
            "palette": sorted({CHAR[c] for c in used}), "rows": rows}


def build(strict=True):
    out = {}
    for name, kind, title, fn in TEXTURES:
        rows = fn()
        v = validate(name, rows)
        v["kind"] = kind
        v["title"] = title
        if strict:
            if not (3 <= v["colors"] <= 7):
                raise SystemExit("[texgen] %s 色数 %d 不在 3..7：%s" % (name, v["colors"], v["chars"]))
            if v["max_ch"] > 238:
                raise SystemExit("[texgen] %s 通道最大值 %d > 238" % (name, v["max_ch"]))
            if v["isolated"] != 0:
                raise SystemExit("[texgen] %s 有孤立像素：%s" % (name, v["isolated_px"][:12]))
        v["png"] = png_b64(rows)
        out[name] = v
    return out


def main():
    tex = build()
    data = {
        "palette": {k: {"hex": v[0], "note": v[1]} for k, v in PALETTE.items()},
        "textures": {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in tex.items()},
    }
    p = os.path.join(HERE, "textures.json")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("%-16s %-6s %-5s %3s %4s %4s  %s" % ("texture", "kind", "colors", "max", "iso", "px", "palette"))
    for k, v in tex.items():
        print("%-16s %-6s %-5d %3d %4d %4d  %s" % (k, v["kind"], v["colors"], v["max_ch"],
                                                   v["isolated"], 256, ",".join(v["palette"])))
    print("[texgen] wrote %s (%d textures)" % (p, len(tex)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
