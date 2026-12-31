#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_style_board.py —— 第四代「开宗立派」· 地基第 1 步：基础材质风格板。

背景：
  · 旧 36 通用件的 clean 贴图在 2026-11-26 由程序生成，实测 lumStd 2–11 / range 13–81，
    几乎没有明暗层次（无描边、无高光、无颗粒），和原版 / Create 的手绘像素画不融合。
  · 这一版把「贴图地基地」重做：10 种基础材质 × 3 个方向（A/Create 同风 · B/1970s 搪瓷 · C/洁净室），
    手绘 16×16 像素画（4–6 阶明暗 + 1px 深描边 + 1–2px 高光 + 成簇颗粒）。

只写（仅预览目录）：
  预览/第四代-材质风格板-20261224/_board.png        材质对照板（PNG）
  预览/第四代-材质风格板-20261224/index.html        HTML 对照页（base64 内嵌，0 外链）
  预览/第四代-材质风格板-20261224/_tex/*.png        每张 16×16 单图

跑法：python 工具/gen_style_board.py
"""
import base64
import io
import os
import sys
import zipfile

from PIL import Image, ImageDraw
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "预览", "第四代-材质风格板-20261224")
TEXDIR = os.path.join(OUT, "_tex")
CLEAN_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "block")
CREATE_JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")

W = H = 16


def _c(v):
    return max(0, min(238, int(round(v))))


def hexc(s):
    s = s.lstrip("#")
    return (_c(int(s[0:2], 16)), _c(int(s[2:4], 16)), _c(int(s[4:6], 16)))


def mix(a, b, t):
    return (_c(a[0] + (b[0] - a[0]) * t),
            _c(a[1] + (b[1] - a[1]) * t),
            _c(a[2] + (b[2] - a[2]) * t))


def mul(c, f):
    return (_c(c[0] * f), _c(c[1] * f), _c(c[2] * f))


def _h(seed, x, y):
    """确定性 0..1 哈希。"""
    v = (seed * 73856093) ^ (x * 19349663) ^ (y * 83492791)
    v = (v ^ (v >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((v ^ (v >> 16)) & 0xFFFF) / 65535.0


def blank(fill):
    return [[fill for _ in range(W)] for _ in range(H)]


def img_of(px):
    im = Image.new("RGB", (W, H), (0, 0, 0))
    for y in range(H):
        for x in range(W):
            im.putpixel((x, y), px[y][x])
    return im


def border_bevel(px, pal, top=True, left=True, bottom=True, right=True):
    """1px 深描边 + 内侧 1px 高光（上/左）/ 阴影（下/右）。"""
    e, L, d = pal["edge"], pal["light"], pal["dark"]
    for x in range(W):
        px[0][x] = e
        px[H - 1][x] = e
    for y in range(H):
        px[y][0] = e
        px[y][W - 1] = e
    if top:
        for x in range(1, W - 1):
            px[1][x] = L
    if left:
        for y in range(1, H - 1):
            px[y][1] = L
    if bottom:
        for x in range(1, W - 1):
            px[H - 2][x] = d
    if right:
        for y in range(1, H - 1):
            px[y][W - 2] = d


# ═══════════════════════════════════════════════════════════════════════════
# 各材质画法（16×16 像素画）
# ═══════════════════════════════════════════════════════════════════════════

def tex_metal(pal, seed=1, vertical=True):
    """拉丝金属：1px 描边 + 条纹明暗 + 高光/暗条 + 成簇颗粒。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            t = _h(seed, x if vertical else y, 0)
            if t > 0.72:
                px[y][x] = mix(m, L, 0.55)
            elif t < 0.22:
                px[y][x] = mix(m, d, 0.45)
            else:
                px[y][x] = m
    # 高光条 + 暗条（1px 宽、成段，不做成白块）
    for y in range(3, 11):
        if vertical:
            px[y][3] = mix(px[y][3], L, 0.75)
            px[y][4] = mix(hi, L, 0.30) if 4 <= y <= 7 else mix(px[y][4], L, 0.55)
            px[y][11] = mix(px[y][11], d, 0.70)
        else:
            px[3][y] = mix(px[3][y], L, 0.75)
            px[4][y] = mix(hi, L, 0.30) if 4 <= y <= 7 else mix(px[4][y], L, 0.55)
            px[11][y] = mix(px[11][y], d, 0.70)
    # 成簇颗粒（2×2）
    for (cx, cy) in ((10, 9), (6, 12), (11, 3)):
        for dy in (0, 1):
            for dx in (0, 1):
                if _h(seed + 7, cx + dx, cy + dy) > 0.35:
                    px[cy + dy][cx + dx] = mix(px[cy + dy][cx + dx], d, 0.5)
    border_bevel(px, pal)
    return px


def tex_painted(pal, seed=2, rivets=True):
    """搪瓷/漆面板：外框 + 内凹面板（上/左内阴影，下/右内高光）—— 不做随机颗粒。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    inner = mix(m, d, 0.10)
    for y in range(3, 13):
        for x in range(3, 13):
            px[y][x] = inner
    for x in range(3, 13):
        px[3][x] = mix(m, d, 0.42)
        px[12][x] = mix(m, L, 0.38)
    for y in range(3, 13):
        px[y][3] = mix(m, d, 0.42)
        px[y][12] = mix(m, L, 0.38)
    border_bevel(px, pal)
    return px


def tex_graphite(pal, seed=3):
    """石墨：深色块 + 片状晶粒（1~2px 成簇）+ 斜纹。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            px[y][x] = mix(m, d, 0.45 + 0.3 * _h(seed, x, y))
    # 鳞片晶粒：2×2 亮簇
    for (cx, cy) in ((4, 5), (9, 4), (7, 9), (11, 10), (5, 11)):
        for dy in (0, 1):
            for dx in (0, 1):
                if _h(seed + 3, cx + dx, cy + dy) > 0.25:
                    px[cy + dy][cx + dx] = mix(px[cy + dy][cx + dx], L, 0.85)
    for (x, y) in ((5, 6), (10, 5), (8, 10), (12, 11)):
        px[y][x] = mix(L, hi, 0.6)
    # 斜向暗纹
    for i in range(3, 12):
        if 2 <= i <= 13 and 2 <= i + 1 <= 13:
            px[i + 1][i] = mix(px[i + 1][i], d, 0.65)
    border_bevel(px, pal)
    return px


def tex_brick(pal, seed=4):
    """耐火砖：4 行错缝砖 + 1px 灰缝 + 每砖独立色阶 + 上左高光。"""
    px = blank(pal["edge"])
    mortar = pal["edge"]
    rows = [(0, 3, (0, 8)), (4, 7, (4, 12)), (8, 11, (0, 8)), (12, 15, (4, 12))]
    for ri, (y0, y1, xs) in enumerate(rows):
        # 竖向灰缝位
        cuts = [0] + list(xs) + [16]
        for bi in range(len(cuts) - 1):
            x0, x1 = cuts[bi], cuts[bi + 1]
            tone = 0.86 + 0.28 * _h(seed, ri, bi)
            base = mul(pal["mid"], tone)
            for y in range(y0, y1 + 1):
                for x in range(x0, x1):
                    if y == y1:
                        px[y][x] = mortar
                    elif x == 0 or (x in xs):
                        px[y][x] = mortar
                    else:
                        c = base
                        # 上左高光 / 下右暗边
                        if y == y0 and x not in xs:
                            c = mix(base, pal["light"], 0.55)
                        elif x == x0 + 1 and y > y0 and y < y1:
                            c = mix(base, pal["light"], 0.35)
                        elif y == y1 - 1 or x == x1 - 1:
                            c = mix(base, pal["dark"], 0.45)
                        # 颗粒
                        if _h(seed + bi, x, y) > 0.82:
                            c = mix(c, pal["light"], 0.30)
                        elif _h(seed + bi, x, y) < 0.14:
                            c = mix(c, pal["dark"], 0.35)
                        px[y][x] = c
    # 底行最后一行灰缝
    for x in range(W):
        px[H - 1][x] = mortar
    return px


def tex_glass(pal, seed=5):
    """蓝玻璃：1px 框 + 斜向反光条 + 2×2 闪点。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            v = (x + y) % 16
            if v in (5, 6):
                px[y][x] = mix(m, L, 0.75)
            elif v == 7:
                px[y][x] = mix(m, d, 0.35)
            elif v in (11, 12):
                px[y][x] = mix(m, hi, 0.45)
            else:
                px[y][x] = mix(m, d, 0.18 * _h(seed, x, y))
    for (x, y) in ((4, 4), (5, 4), (4, 5)):
        px[y][x] = hi
    for (x, y) in ((10, 10), (11, 10)):
        px[y][x] = mix(hi, L, 0.5)
    border_bevel(px, pal)
    return px


def tex_liquid(pal, seed=6):
    """液面：横向波纹亮带 + 暗带 + 闪点（可平铺、无描边）。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            wave = 2.0 * np.sin((x + y * 0.45) * 0.9 + seed)
            t = 0.5 + 0.35 * np.sin(y * 1.05 + 0.8 * np.sin(x * 0.55 + seed))
            if t > 0.55:
                c = mix(m, L, min(1.0, (t - 0.45) * 1.5))
            else:
                c = mix(m, d, min(1.0, (0.55 - t) * 1.5))
            if t > 0.92:
                c = mix(c, hi, 0.75)
            px[y][x] = c
    for (x, y) in ((3, 2), (4, 2), (11, 6), (12, 6), (6, 11), (7, 11), (13, 13)):
        px[y][x] = hi
    return px


def tex_quartz(pal, seed=7):
    """石英：晶面菱形格 + 斜向高光 + 描边。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            a = (x + y) % 8
            b = (x - y) % 8
            c = m
            if a < 2:
                c = mix(m, L, 0.75)
            elif a == 2:
                c = mix(m, d, 0.45)
            if b < 2:
                c = mix(c, L, 0.45)
            elif b == 2:
                c = mix(c, d, 0.30)
            px[y][x] = c
    for (x, y) in ((5, 4), (6, 4), (5, 5), (10, 9), (11, 9)):
        px[y][x] = hi
    border_bevel(px, pal)
    return px


def tex_copper(pal, seed=8):
    """铜：竖向槽条（每 4px 一条暗槽）+ 高光带 + 颗粒。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            if x % 4 == 0:
                px[y][x] = mix(d, pal["edge"], 0.35)
            elif x % 4 == 1:
                px[y][x] = mix(m, L, 0.55)
            elif x % 4 == 3:
                px[y][x] = mix(m, d, 0.35)
            else:
                px[y][x] = mix(m, d, 0.15 * _h(seed, x, y))
    # 中段一道亮带
    for x in range(1, W - 1):
        if x % 4 != 0:
            px[5][x] = mix(px[5][x], hi, 0.55)
    border_bevel(px, pal)
    return px


# ═══════════════════════════════════════════════════════════════════════════
# 10 种基础材质 × 3 个方向
# ═══════════════════════════════════════════════════════════════════════════
def P(edge, dark, mid, light, hi):
    return {"edge": hexc(edge), "dark": hexc(dark), "mid": hexc(mid),
            "light": hexc(light), "hi": hexc(hi)}


STYLES = {
    "A": ("A · Create 同风", "深描边 + 亮高光 + 饱和中调，最接近 Create 的机壳/机件"),
    "B": ("B · 1970s 搪瓷", "暖调奶油/焦橙/炭灰，搪瓷漆的烧橙不是荧光橙"),
    "C": ("C · 洁净室", "冷白/蓝灰/高对比，给芯片洁净工位用"),
}

MATERIALS = [
    # (key, 中文名, 现有 clean 贴图, Create 参照贴图, 画法, 三套 palette)
    ("paint", "白漆面板", "machine_g01_clean_i_white", None, "painted", {
        "A": P("#6b6558", "#a09a8b", "#d9d4c4", "#ede8d6", "#f4eedd"),
        "B": P("#5c5240", "#93896f", "#d3c8aa", "#e7dcbd", "#f0e7c9"),
        "C": P("#4d545e", "#8f99a4", "#d3dae1", "#e6edf3", "#f1f6fa"),
    }),
    ("steel", "拉丝钢", "machine_g16_clean_steel", "industrial_iron_block.png", "metal", {
        "A": P("#33373d", "#5a5f66", "#868c94", "#b1b8c0", "#d9e0e7"),
        "B": P("#2e312b", "#4f544b", "#7b8076", "#a3a89b", "#c9cdbd"),
        "C": P("#2f343b", "#555c65", "#858d97", "#b3bcc6", "#dbe3eb"),
    }),
    ("graphite", "石墨", "machine_g16_clean_graphite", "creative_casing.png", "graphite", {
        "A": P("#17191d", "#2a2d33", "#454952", "#626772", "#868c98"),
        "B": P("#16140f", "#28251f", "#403c35", "#5a544a", "#7a7264"),
        "C": P("#16191e", "#282d34", "#434953", "#606773", "#868e9c"),
    }),
    ("brass", "黄铜", "machine_g01_clean_i_brass", "brass_casing.png", "metal", {
        "A": P("#3f2c0c", "#7c5a15", "#b98f2a", "#e3bd55", "#f6e08c"),
        "B": P("#3a2910", "#75511e", "#ad7c32", "#d6a75c", "#ecc883"),
        "C": P("#3a2c10", "#725a1e", "#aa8a32", "#d3b65e", "#ecd88e"),
    }),
    ("brick", "耐火砖", "machine_g03_clean_firebrick", None, "brick", {
        "A": P("#2d1712", "#6b3524", "#9c4f35", "#bf6f4a", "#d98f65"),
        "B": P("#2a1812", "#633a26", "#8f5236", "#b06d4a", "#c98a62"),
        "C": P("#2a1511", "#5f3223", "#8a4a33", "#a96347", "#c27c5a"),
    }),
    ("glass", "蓝玻璃", "machine_g22_clean_blue_glass", None, "glass", {
        "A": P("#344c60", "#4c6f88", "#74a2c2", "#a8cfe6", "#d7eef9"),
        "B": P("#3a4a4c", "#55707a", "#7a9aa4", "#a8c4c8", "#d2e4e2"),
        "C": P("#2f4c66", "#467296", "#6fa6cf", "#a6d2ec", "#d6effa"),
    }),
    ("liquid", "药液/电解液", "machine_g34_clean_electrolyte", None, "liquid", {
        "A": P("#1c4a3e", "#2c6b5a", "#3f8f78", "#74bfa6", "#b0e4d2"),
        "B": P("#3a3d1c", "#5b5f2c", "#7d833c", "#a8ae5c", "#cfd486"),
        "C": P("#17414a", "#2a6e7d", "#3f97a8", "#74c0cd", "#b0e3ea"),
    }),
    ("alu", "铝", "machine_g02_clean_palu", "andesite_casing.png", "metal", {
        "A": P("#474d55", "#7d838c", "#adb3bb", "#d2d7de", "#eef2f6"),
        "B": P("#45433b", "#77746a", "#a7a497", "#cbc7b8", "#e6e2d2"),
        "C": P("#414a54", "#77818c", "#a9b3bf", "#cfd8e2", "#ebf1f7"),
    }),
    ("quartz", "石英", "machine_g24_clean_quartz_solid", None, "quartz", {
        "A": P("#4c6665", "#7fa9a6", "#a9d2cf", "#d2efec", "#effbf9"),
        "B": P("#5a5340", "#9c9478", "#c9c1a2", "#e5dcc0", "#f2ebd4"),
        "C": P("#48676b", "#7ca9ae", "#a7d2d6", "#d0eeee", "#ecfbfb"),
    }),
    ("copper", "铜", "machine_g33_clean_copper", "copper_casing.png", "copper", {
        "A": P("#42200d", "#7a3d1c", "#b3653a", "#dd8b57", "#f2b784"),
        "B": P("#3e1f0d", "#733d1e", "#a75f38", "#cf8353", "#e6a87a"),
        "C": P("#3d2212", "#743f23", "#a86840", "#cf8f62", "#e7b58c"),
    }),
]

DRAW = {
    "painted": lambda pal, seed: tex_painted(pal, seed),
    "metal": lambda pal, seed: tex_metal(pal, seed, vertical=True),
    "graphite": lambda pal, seed: tex_graphite(pal, seed),
    "brick": lambda pal, seed: tex_brick(pal, seed),
    "glass": lambda pal, seed: tex_glass(pal, seed),
    "liquid": lambda pal, seed: tex_liquid(pal, seed),
    "quartz": lambda pal, seed: tex_quartz(pal, seed),
    "copper": lambda pal, seed: tex_copper(pal, seed),
}


def metrics(im):
    a = np.asarray(im.convert("RGB")).astype(float)
    lum = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    uniq = len(set(map(tuple, a.reshape(-1, 3).astype(int))))
    return {"uniq": uniq, "std": round(float(lum.std()), 1),
            "range": round(float(lum.max() - lum.min()), 0),
            "dark": round(float((lum < 45).mean()) * 100, 1),
            "bright": round(float((lum > 190).mean()) * 100, 1)}


def up(im, k=8):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def b64png(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def read_create_tex(name):
    if not name:
        return None
    z = zipfile.ZipFile(CREATE_JAR)
    for n in z.namelist():
        if n == "assets/create/textures/block/" + name:
            im = Image.open(io.BytesIO(z.read(n))).convert("RGB")
            return im
    return None


CSS = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#d9a441}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.mat{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:14px 0;padding:12px 14px}
.mat h3{margin:0 0 8px;font-size:16px}
.mat h3 small{color:var(--dim);font-weight:400;font-size:12px;margin-left:8px}
.row{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;align-items:start}
.cell{background:#13161b;border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.cell .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.cell .lab b{color:var(--tx)}
.cell img.single{width:100%;max-width:176px;display:block;margin:0 auto;image-rendering:pixelated;border-radius:4px}
.cell .tile{height:96px;margin:6px auto 0;max-width:176px;border-radius:4px;border:1px solid var(--line);image-rendering:pixelated;background-repeat:repeat;background-size:32px 32px}
.cell .st{font-size:11px;color:var(--dim);margin-top:5px;word-break:break-all}
.cell.cur{border-style:dashed}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
@media(max-width:900px){.row{grid-template-columns:repeat(2,1fr)}}
"""


def main():
    os.makedirs(TEXDIR, exist_ok=True)
    mats = []
    # 生成三版
    for key, zh, clean_key, create_name, draw_key, pals in MATERIALS:
        item = {"key": key, "zh": zh, "styles": {}, "cur": None, "create": None}
        # 现有 clean
        cp = os.path.join(CLEAN_TEX, clean_key + ".png")
        if os.path.exists(cp):
            cur = Image.open(cp).convert("RGB")
            item["cur"] = cur
            item["cur_m"] = metrics(cur)
        # Create 参照
        ct = read_create_tex(create_name)
        item["create"] = ct
        if ct is not None:
            item["create_m"] = metrics(ct)
            item["create_name"] = create_name
        for si, (sk, (sname, sdesc)) in enumerate(STYLES.items()):
            pal = pals[sk]
            px = DRAW[draw_key](pal, seed=10 + si * 7 + sum(ord(c) for c in key) % 13)
            im = img_of(px)
            im.save(os.path.join(TEXDIR, "%s_%s.png" % (key, sk)))
            item["styles"][sk] = {"im": im, "m": metrics(im), "name": sname, "desc": sdesc}
        mats.append(item)
        # 打印指标
        print("%-9s cur std=%4.1f rng=%3.0f | A std=%4.1f rng=%3.0f | B std=%4.1f rng=%3.0f | C std=%4.1f rng=%3.0f"
              % (key,
                 item["cur_m"]["std"] if item["cur_m"] else -1,
                 item["cur_m"]["range"] if item["cur_m"] else -1,
                 item["styles"]["A"]["m"]["std"], item["styles"]["A"]["m"]["range"],
                 item["styles"]["B"]["m"]["std"], item["styles"]["B"]["m"]["range"],
                 item["styles"]["C"]["m"]["std"], item["styles"]["C"]["m"]["range"]))

    # ── HTML ──
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 材质风格板</title><style>%s</style></head><body>" % CSS)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代（新开一系）· 地基地材质风格板</h1>"
               "<div class='sub'>2026-12-24 · 只读预览（未动 src / 未构建） · 10 种基础材质 × 3 个方向（每版 16×16 手绘像素画）"
               " · 并排：Create 同类材质 / 现有 clean 贴图 / A · Create 同风 / B · 1970s 搪瓷 / C · 洁净室</div></div></header>")
    out.append("<div class='wrap'>")
    out.append("<h2>一、这轮要修的地基</h2><div class='principles'>"
               "<div class='pr'><b>旧 clean 贴图</b>：lumStd 2–11、range 13–81 —— 几乎没有明暗层次，"
               "没有描边/高光/颗粒，看起来像塑料平涂（不是 Create / 原版的像素画语言）。</div>"
               "<div class='pr'><b>新基线（候选）</b>：16×16 像素画，每种材质 4–6 阶明暗、"
               "1px 深色描边、1–2px 高光、成簇颗粒；目标 lumStd ≥ 20、range ≥ 100。</div>"
               "<div class='pr'><b>三个方向</b>：A = Create 同风（深描边 + 亮高光 + 饱和中调）；"
               "B = 1970s 搪瓷（暖调奶油/焦橙/炭灰）；C = 洁净室（冷白/蓝灰/高对比）。</div>"
               "</div>")
    # 材质卡
    out.append("<h2>二、逐材质对照（每张 8× 放大 + 2×2 平铺）</h2>")
    for item in mats:
        out.append("<div class='mat'><h3>%s <small>%s</small></h3><div class='row'>" % (item["zh"], item["key"]))
        # 现有 clean
        if item["cur"] is not None:
            m = item["cur_m"]
            out.append("<div class='cell cur'><div class='lab'><b>现有 clean</b></div>"
                       "<img class='single' src='data:image/png;base64,%s'>"
                       "<div class='tile' style='background-image:url(data:image/png;base64,%s)'></div>"
                       "<div class='st'>lumStd %.1f · range %.0f · 唯一色 %d</div></div>"
                       % (b64png(up(item["cur"])), b64png(item["cur"]), m["std"], m["range"], m["uniq"]))
        else:
            out.append("<div class='cell cur'><div class='lab'><b>现有 clean</b></div><div class='st'>（无）</div></div>")
        # Create 参照
        if item["create"] is not None:
            m = item["create_m"]
            ct = item["create"]
            out.append("<div class='cell'><div class='lab'><b>Create 参照</b> · %s</div>"
                       "<img class='single' src='data:image/png;base64,%s'>"
                       "<div class='st'>lumStd %.1f · range %.0f · 唯一色 %d</div></div>"
                       % (item["create_name"], b64png(up(ct)), m["std"], m["range"], m["uniq"]))
        else:
            out.append("<div class='cell'><div class='lab'><b>Create 参照</b></div><div class='st'>（无同类）</div></div>")
        # 三个方向
        for sk in ("A", "B", "C"):
            st = item["styles"][sk]
            m = st["m"]
            out.append("<div class='cell'><div class='lab'><b>%s</b></div>"
                       "<img class='single' src='data:image/png;base64,%s'>"
                       "<div class='tile' style='background-image:url(data:image/png;base64,%s)'></div>"
                       "<div class='st'>lumStd %.1f · range %.0f · 唯一色 %d</div></div>"
                       % (st["name"], b64png(up(st["im"])), b64png(st["im"]), m["std"], m["range"], m["uniq"]))
        out.append("</div></div>")
    out.append("<h2>三、方向说明</h2><div class='principles'>")
    for sk, (sname, sdesc) in STYLES.items():
        out.append("<div class='pr'><b>%s</b><br>%s</div>" % (sname, sdesc))
    out.append("</div></div></body></html>")
    html = "\n".join(out)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote html", len(html), "bytes")

    # ── PNG 对照板（一页看完）──
    cell = 176
    cols = 5
    rows = len(mats)
    sheet = Image.new("RGB", (cols * cell + 20, rows * (cell + 52) + 20), (16, 18, 22))
    d = ImageDraw.Draw(sheet)
    for r, item in enumerate(mats):
        y = 10 + r * (cell + 52)
        d.text((10, y), item["zh"] + "  (" + item["key"] + ")", fill=(230, 232, 236))
        yy = y + 18
        seq = [("cur", item["cur"]), ("create", item["create"])]
        for i, (tag, im) in enumerate(seq):
            x = 10 + i * cell
            if im is not None:
                sheet.paste(up(im, 8).resize((cell - 12, cell - 12), Image.NEAREST), (x + 6, yy))
            d.text((x + 6, yy + cell - 10), "现有clean" if tag == "cur" else "Create", fill=(160, 170, 182))
        for j, sk in enumerate(("A", "B", "C")):
            im = item["styles"][sk]["im"]
            x = 10 + (2 + j) * cell
            sheet.paste(up(im, 8).resize((cell - 12, cell - 12), Image.NEAREST), (x + 6, yy))
            d.text((x + 6, yy + cell - 10), "方案 " + sk, fill=(217, 164, 65))
    sheet.save(os.path.join(OUT, "_board.png"))
    print("wrote board png", sheet.size)


if __name__ == "__main__":
    main()
