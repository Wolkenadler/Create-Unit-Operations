#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_console_preview.py —— 第四代「开宗立派」· 统一中控台预览（B 方向 · 1970s 搪瓷）。

统一中控台 = 所有机器共用的同一块 16×16×16 完整方块（4 向放置由 FACING 旋转，正面朝南）。
外观：搪瓷奶油白机壳 + 炭黑 CRT 屏（琥珀字）+ 黄铜压边 + 双旋钮 + 绿/琥珀/红三灯 + 百叶散热 + 铆钉。
配色/质感全部来自第四代 B 材质库（工具/gen_v4_materials.py）。

只写预览目录：
  预览/第四代-统一中控台-20261224/index.html
  预览/第四代-统一中控台-20261224/_tex/{front,side,top,back,bottom}.png
  预览/第四代-统一中控台-20261224/_views/*.png

跑法：python 工具/gen_v4_console_preview.py
"""
import base64
import io
import os
import sys

from PIL import Image, ImageDraw

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import machine_render as R       # noqa: E402
import gen_style_board as SB     # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-统一中控台-20261224")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")
MATDIR = os.path.join(ROOT, "预览", "第四代-材质库-B-20261224", "_tex")

# ── B 方向色板 ──────────────────────────────────────────────────────────────
C_E = "#4a4132"      # 搪瓷外壳深描边
C_DK = "#93896f"
C_MID = "#d3c8aa"
C_LT = "#e7dcbd"
C_HI = "#f0e7c9"
OL_E, OL_D, OL_M, OL_L, OL_H = "#2a2d27", "#4c5149", "#6e7366", "#939787", "#b9bca8"
CH_E, CH_D, CH_M, CH_L = "#1c1a17", "#322f2a", "#48443d", "#615c53"
BR_E, BR_D, BR_M, BR_L, BR_H = "#3a2910", "#75511e", "#ad7c32", "#d6a75c", "#ecc883"
ORG, ORG_D = "#c4602a", "#96481e"
SCR_E, SCR_D, SCR_M = "#0d1013", "#141a20", "#1c2630"
AMB, CYN, GRN, RED = "#d9a441", "#5fb3b8", "#4e9a5a", "#c04a2c"
ST_E, ST_D, ST_M, ST_L, ST_H = "#17181a", "#34363a", "#4c5054", "#6d7278", "#949aa2"


def _h(seed, x, y):
    return SB._h(seed, x, y)


def grid(fill):
    return [[fill for _ in range(16)] for _ in range(16)]


def to_im(g):
    im = Image.new("RGB", (16, 16), (0, 0, 0))
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), SB.hexc(g[y][x]))
    return im


def _grain(g, seed, x0=2, x1=14, y0=2, y1=14, lt=None, dk=None):
    for y in range(y0, y1):
        for x in range(x0, x1):
            t = _h(seed, x, y)
            if t > 0.82 and lt:
                g[y][x] = lt
            elif t < 0.14 and dk:
                g[y][x] = dk


def _bevel_border(g, edge, hi, lt, dk):
    for x in range(16):
        g[0][x] = edge
        g[15][x] = edge
    for y in range(16):
        g[y][0] = edge
        g[y][15] = edge
    for x in range(1, 15):
        g[1][x] = hi
        g[14][x] = dk
    for y in range(1, 15):
        g[y][1] = lt
        g[y][14] = dk


def _rivet(g, x, y, light, dark):
    g[y][x] = dark
    if y + 1 < 16:
        g[y + 1][x] = light


def face_front():
    """正面：CRT 屏（琥珀字）+ 黄铜压边 + 双旋钮 + 三色指示灯 + 底部散槽。干净平涂，不做随机颗粒。"""
    g = grid(C_MID)
    _bevel_border(g, C_E, C_HI, C_LT, C_DK)

    # 屏幕凹槽边框（炭黑）
    for x in range(2, 14):
        g[2][x] = CH_D
        g[8][x] = CH_D
    for y in range(2, 9):
        g[y][2] = CH_D
        g[y][13] = CH_D
    # 屏幕底
    for y in range(3, 8):
        for x in range(3, 13):
            g[y][x] = SCR_E
    # 屏幕内容：三行干净读数
    for x in range(4, 7):
        g[3][x] = AMB
    for x in range(4, 6):
        g[5][x] = GRN
    for x in range(8, 12):
        g[5][x] = CYN
    for x in range(4, 10):
        g[6][x] = AMB

    # 黄铜压边
    for x in range(2, 14):
        g[9][x] = BR_M
    g[9][2] = g[9][3] = BR_H
    g[9][12] = g[9][13] = BR_D

    # 双旋钮（3×3 圆钮：角留面板色，边黄铜，中心炭黑）
    def knob(x0, y0):
        for dy in range(3):
            for dx in range(3):
                if dx in (0, 2) and dy in (0, 2):
                    g[y0 + dy][x0 + dx] = C_MID
                elif dx == 1 and dy == 1:
                    g[y0 + dy][x0 + dx] = CH_E
                elif dx == 0 or dy == 0:
                    g[y0 + dy][x0 + dx] = BR_L
                else:
                    g[y0 + dy][x0 + dx] = BR_D
    knob(2, 10)
    knob(5, 10)

    # 三色指示灯（绿 / 琥珀 / 红）嵌在炭黑座里
    for y in range(10, 13):
        for x in range(9, 14):
            g[y][x] = CH_D
    g[11][10] = GRN
    g[11][11] = AMB
    g[11][12] = RED

    # 底部散热槽（4 个 2px 槽）
    for x0 in (2, 5, 8, 11):
        g[13][x0] = CH_D
        g[13][x0 + 1] = CH_D
    return g


def face_side():
    """侧面：三条竖向散热槽 + 黄铜横带 + 底部散槽。"""
    g = grid(C_MID)
    _bevel_border(g, C_E, C_HI, C_LT, C_DK)
    for x0 in (3, 7, 11):
        for y in range(2, 11):
            g[y][x0] = CH_D
            g[y][x0 + 1] = CH_M
    for x in range(2, 14):
        g[11][x] = BR_M
    g[11][2] = g[11][3] = BR_H
    g[11][12] = g[11][13] = BR_D
    for x0 in (2, 5, 8, 11):
        g[13][x0] = CH_D
        g[13][x0 + 1] = CH_D
    return g


def face_top():
    """顶面：三条横向百叶进风 + 黄铜线。"""
    g = grid(C_MID)
    _bevel_border(g, C_E, C_HI, C_LT, C_DK)
    for y0 in (2, 5, 8):
        for y in (y0, y0 + 1):
            for x in range(3, 13):
                g[y][x] = CH_D
    for x in range(2, 14):
        g[11][x] = BR_M
    g[11][2] = g[11][3] = BR_H
    g[11][12] = g[11][13] = BR_D
    return g


def face_back():
    """背面：进风栅 + 黄铜铭牌 + 电缆口 + 烧橙警示标。"""
    g = grid(C_MID)
    _bevel_border(g, C_E, C_HI, C_LT, C_DK)
    for y0 in (2, 5):
        for y in (y0, y0 + 1):
            for x in range(3, 13):
                g[y][x] = CH_D
    # 黄铜铭牌
    for x in range(2, 8):
        g[8][x] = BR_H
        g[9][x] = BR_M
    # 电缆口
    for y in range(8, 12):
        for x in range(10, 14):
            g[y][x] = CH_D
    for y in (9, 10):
        for x in (11, 12):
            g[y][x] = CH_E
    # 烧橙警示标
    for y in range(11, 14):
        for x in range(2, 5):
            g[y][x] = ORG
    for x in range(2, 5):
        g[11][x] = ORG_D
    g[12][3] = C_HI
    return g


def face_bottom():
    """底面：发黑钢底板 + 四角螺栓。"""
    g = grid(ST_M)
    for x in range(16):
        g[0][x] = ST_E
        g[15][x] = ST_E
    for y in range(16):
        g[y][0] = ST_E
        g[y][15] = ST_E
    for x in range(1, 15):
        g[1][x] = ST_L
        g[14][x] = ST_D
    for y in range(1, 15):
        g[y][1] = ST_L
        g[y][14] = ST_D
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        g[y][x] = ST_H
        g[y][x + 1] = ST_E
        g[y + 1][x] = ST_L
    return g


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_scene(cubes, W=540, az=45.0, el=30.0, center=None, fit=None, margin=0.88):
    """cubes: [((x0,y0,z0),(x1,y1,z1), {face: Image})] -> PIL Image"""
    texs = []
    idx = {}

    def ti(im):
        k = id(im)
        if k not in idx:
            idx[k] = len(texs)
            texs.append(R.to_tex(im))
        return idx[k]

    elements = []
    for item in cubes:
        if len(item) == 3:
            frm, to, faces = item
        else:
            (frm, to), faces = item
        fs = {}
        for f, im in faces.items():
            fs[f] = {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(im), "rotation": 0}
        elements.append({"frm": list(frm), "to": list(to), "faces": fs})
    tris = R.model_tris(elements)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(24, 26, 30),
                    center=center, fit=fit, margin=margin)


def cube(cf, cs, ct, cb, cd):
    return {"south": cf, "north": cb, "east": cs, "west": cs, "up": ct, "down": cd}


def load_mat(name):
    return Image.open(os.path.join(MATDIR, name + ".png")).convert("RGB")


def main():
    os.makedirs(TEXDIR, exist_ok=True)
    os.makedirs(VIEWDIR, exist_ok=True)

    fg, sg, tg, bg_, dg = face_front(), face_side(), face_top(), face_back(), face_bottom()
    f, s, t, bk, bt = to_im(fg), to_im(sg), to_im(tg), to_im(bg_), to_im(dg)
    for n, im in (("front", f), ("side", s), ("top", t), ("back", bk), ("bottom", bt)):
        im.save(os.path.join(TEXDIR, n + ".png"))

    faces = cube(f, s, t, bk, bt)
    views = {}
    views["iso"] = render_scene([((0, 0, 0), (16, 16, 16), faces)], W=560, az=45.0, el=30.0,
                                center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16))
    views["front"] = render_scene([((0, 0, 0), (16, 16, 16), faces)], W=420, az=90.0, el=8.0,
                                  center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16))
    views["side"] = render_scene([((0, 0, 0), (16, 16, 16), faces)], W=420, az=0.0, el=8.0,
                                 center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16))
    views["back"] = render_scene([((0, 0, 0), (16, 16, 16), faces)], W=420, az=270.0, el=8.0,
                                 center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16))
    views["top"] = render_scene([((0, 0, 0), (16, 16, 16), faces)], W=420, az=45.0, el=62.0,
                                center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16))
    for k, im in views.items():
        im.save(os.path.join(VIEWDIR, k + ".png"))

    # ── 上下文：和 B 材质机壳摆在一起 ──
    cream = load_mat("enamel_cream")
    olive = load_mat("enamel_olive")
    steel = load_mat("steel")
    plain = lambda im: cube(im, im, im, im, im)
    cubes = [
        # 底排：拉丝钢基座 ×3
        (((0, 0, 0), (16, 16, 16)), plain(steel)),
        (((16, 0, 0), (32, 16, 16)), plain(steel)),
        (((32, 0, 0), (48, 16, 16)), plain(steel)),
        # 上排：搪瓷奶油白 | 统一中控台 | 军绿搪瓷
        (((0, 16, 0), (16, 32, 16)), plain(cream)),
        (((16, 16, 0), (32, 32, 16)), faces),
        (((32, 16, 0), (48, 32, 16)), plain(olive)),
    ]
    ctx = render_scene(cubes, W=620, az=45.0, el=26.0, center=(24, 16, 8),
                       fit=(0, 0, 0, 48, 32, 16))
    ctx.save(os.path.join(VIEWDIR, "context.png"))

    # ── HTML ──
    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1480px;margin:0 auto;padding:0 20px 60px}
.hero{display:grid;grid-template-columns:1.2fr 1fr;gap:14px}
.box{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px}
.box img{width:100%;display:block;border-radius:8px;background:#181b20}
.box .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.small{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:10px}
.small img{width:100%;display:block;border-radius:8px;background:#181b20}
.small .lab{font-size:12px;color:var(--dim);margin-bottom:4px}
.tex{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.tex .t{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.tex img{width:100%;max-width:180px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px}
.tex .lab{font-size:12px;color:var(--dim);margin-top:4px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
@media(max-width:820px){.hero{grid-template-columns:1fr}.tex{grid-template-columns:repeat(2,1fr)}.small{grid-template-columns:repeat(2,1fr)}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 统一中控台（B · 1970s 搪瓷）</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代（新开一系）· 统一中控台</h1>"
               "<div class='sub'>2026-12-24 · B 方向（1970s 搪瓷）· 16×16×16 完整方块 · 所有机器共用同一块中控台 · "
               "4 向放置由 FACING 旋转（正面朝南）· 只读预览（未动 src / 未构建）</div></div></header>")
    out.append("<div class='wrap'>")
    out.append("<h2>一、立体 / 立面</h2>")
    out.append("<div class='hero'>"
               "<div class='box'><div class='lab'>立体（3/4 视角 · 正面朝南）</div><img src='data:image/png;base64,%s'></div>"
               "<div class='box'><div class='lab'>摆进机器里：拉丝钢基座 + [搪瓷奶油白 | 统一中控台 | 军绿搪瓷]</div>"
               "<img src='data:image/png;base64,%s'></div></div>"
               % (b64(views["iso"]), b64(ctx)))
    out.append("<div class='small'>")
    for k, lab in (("front", "正面 / 屏幕"), ("side", "侧面 / 散热片"), ("back", "背面 / 铭牌 + 电缆口"), ("top", "顶面 / 百叶")):
        out.append("<div><div class='lab'>%s</div><img src='data:image/png;base64,%s'></div>" % (lab, b64(views[k])))
    out.append("</div>")
    out.append("<h2>二、五面 16×16 贴图（12× 放大）</h2><div class='tex'>")
    for k, im, lab in (("front", f, "正面 front"), ("side", s, "侧面 side"), ("top", t, "顶面 top"),
                       ("back", bk, "背面 back"), ("bottom", bt, "底面 bottom")):
        big = im.resize((16 * 12, 16 * 12), Image.NEAREST)
        out.append("<div class='t'><img src='data:image/png;base64,%s'><div class='lab'>%s</div></div>" % (b64(big), lab))
    out.append("</div>")
    out.append("<h2>三、设计口径</h2><div class='principles'>"
               "<div class='pr'><b>一台共用一块</b>：23 台机器用同一块中控台方块（不再一机一模）；正面朝南，FACING 四向旋转。</div>"
               "<div class='pr'><b>外观元素</b>：搪瓷奶油白机壳 + 炭黑 CRT 屏（琥珀字 / 绿青条）+ 黄铜压边 + 双黄铜旋钮 + 绿/琥珀/红三灯 + 百叶散热 + 四角铆钉。</div>"
               "<div class='pr'><b>材质全部来自 B 材质库</b>：搪瓷奶油白 · 发黑钢 · 黄铜 · 烧橙警示；16×16 像素画，带描边/高光/颗粒。</div>"
               "<div class='pr'><b>统一但不抢戏</b>：奶油白外壳和所有 B 机器（奶油 / 军绿 / 钢）都同族；屏幕永远最暗，一眼能找到控制面。</div>"
               "</div>")
    out.append("</div></body></html>")
    html = "\n".join(out)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", os.path.join(OUT, "index.html"), len(html), "bytes")
    print("views:", {k: v.size for k, v in views.items()})


if __name__ == "__main__":
    main()
