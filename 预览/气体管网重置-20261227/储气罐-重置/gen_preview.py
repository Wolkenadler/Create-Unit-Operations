#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
储气罐 gas_tank · 新一系 V5 预览生成器（第四版：Create 式储罐剪影 + 铁灰蓝（降饱和） · 幂等可重跑）
================================================================================
输入：同目录 textures/*.png（gen_tank_textures.py 产物）+ gen_models.py 的内存模型
输出（写回同目录）：
  · preview.png  —— PIL 真三维正交渲染拼板（z-buffer；UV 按原版 FaceInfo 逐面映射）：
        1×1×1 带窗 / 关窗 · 1×1×3 竖叠 · 2×2×2 带窗 / 关窗 / 俯视 · 3×3×2 带窗 / 关窗 + 贴图拼板
  · preview.html —— 自包含（内嵌 base64 贴图）：贴图拼板 + CSS 3D 的 1×1×1 / 2×2×2
        + SVG 竖向分段与开窗示意 + 结构/合并读法表 + 文件清单与自检
运行：python gen_preview.py
（只读引用 工具/machine_render.py 的 render()；不写 src/、不写其它目录）
"""
import base64
import io
import os
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import machine_render as R  # noqa: E402
import gen_models as GM  # noqa: E402
import gen_tank_textures as GT  # noqa: E402

TEX = os.path.join(HERE, "textures")


# 原版 FaceInfo.VertexInfo 的 4 个顶点（i=0..3 依次取 uv: (u1,v1),(u1,v2),(u2,v2),(u2,v1)）
def mc_corners(frm, to, face):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "north":
        return [(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)]
    if face == "south":
        return [(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)]
    if face == "west":
        return [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]
    if face == "east":
        return [(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)]
    if face == "up":
        return [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]
    return [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]


def _tex_path(ref):
    return os.path.join(TEX, ref.split(":block/")[1] + ".png")


def scene_tris(cells, models, tex_map=None):
    """cells: {(x,y,z): model_name}；models: {name: model dict}；tex_map: 贴图文件名 → PIL.Image（配色候选）。
    返回 (texs, tris)。"""
    texs, idx = [], {}

    def tid_of(path):
        name = os.path.basename(path)
        if name not in idx:
            idx[name] = len(texs)
            img = tex_map[name] if tex_map is not None else Image.open(path)
            texs.append(R.to_tex(img))
        return idx[name]

    tris = []
    for (cx, cy, cz), mname in sorted(cells.items()):
        m = models[mname]
        for e in m["elements"]:
            frm, to = e["from"], e["to"]
            for face, spec in e["faces"].items():
                u1, v1, u2, v2 = spec["uv"]
                uv = [(u1, v1), (u1, v2), (u2, v2), (u2, v1)]
                pts = [(p[0] + cx * 16.0, p[1] + cy * 16.0, p[2] + cz * 16.0)
                       for p in mc_corners(frm, to, face)]
                tex = tid_of(_tex_path(m["textures"][spec["texture"][1:]]))
                for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                    tris.append({"p": [pts[a], pts[b], pts[c]],
                                 "uv": [uv[a], uv[b], uv[c]],
                                 "shade": R.SHADE[face], "tex": tex})
    return texs, tris


def render_scene(cells, models, W=430, az=45.0, el=27.0, margin=0.86, bg=(38, 39, 42),
                 tex_map=None):
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    zs = [c[2] for c in cells]
    sx, sy, sz = max(xs) + 1, max(ys) + 1, max(zs) + 1
    texs, tris = scene_tris(cells, models, tex_map=tex_map)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=bg,
                    center=(sx * 8.0, sy * 8.0, sz * 8.0),
                    fit=(0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0),
                    margin=margin)


# ── 场景表（真游戏里 GasTankMerge / GasTankBlockEntity#rebuild 写出的方块状态）─────────────
def _cell_name(top, bottom, shape):
    return GM.model_name(GM.ROLE_FOR[(top, bottom)], shape)


def scene_single(shape):
    return {(0, 0, 0): _cell_name(True, True, shape)}


def scene_2x2x2(shape_of):
    """2×2×2 合并：控制器 = 最小角 (0,0,0)。shape_of(dx,dz) → 形状名。"""
    cells = {}
    for y in (0, 1):
        for x in (0, 1):
            for z in (0, 1):
                cells[(x, y, z)] = _cell_name(y == 1, y == 0, shape_of(x, z))
    return cells


def shape_2x2(dx, dz):
    return {(0, 0): "window_nw", (0, 1): "window_sw",
            (1, 0): "window_ne", (1, 1): "window_se"}[(dx, dz)]


def scene_1x3(plain=False):
    """1×1×3 竖叠：bottom + middle + top（默认无窗 plain；plain=False 时为带窗对比）。"""
    sh = "plain" if plain else "window"
    return {(0, 0, 0): _cell_name(False, True, sh),
            (0, 1, 0): _cell_name(False, False, sh),
            (0, 2, 0): _cell_name(True, False, sh)}


def shape_3x3(dx, dz):
    # GasTankMerge.shapeIndex(width=3): |dx-dz|==1 → WINDOW，否则 PLAIN
    return "window" if abs(dx - dz) == 1 else "plain"


def scene_3x2(shape_of):
    cells = {}
    for y in (0, 1):
        for x in range(3):
            for z in range(3):
                cells[(x, y, z)] = _cell_name(y == 1, y == 0, shape_of(x, z))
    return cells


def font(size, bold=False):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
              r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def tex_sheet(zoom=8, cols=5, bg=(38, 39, 42), label=True):
    names = sorted(f[:-4] for f in os.listdir(TEX) if f.endswith(".png"))
    cell_w = 16 * zoom + 12
    cell_h = 16 * zoom + (20 if label else 8)
    rows = (len(names) + cols - 1) // cols
    im = Image.new("RGB", (cols * cell_w + 12, rows * cell_h + 12), bg)
    d = ImageDraw.Draw(im)
    f = font(12)
    for i, n in enumerate(names):
        t = Image.open(os.path.join(TEX, n + ".png")).resize((16 * zoom, 16 * zoom), Image.NEAREST)
        x = 6 + (i % cols) * cell_w
        y = 6 + (i // cols) * cell_h
        im.paste(t, (x, y))
        if label:
            d.text((x, y + 16 * zoom + 2), n.replace("gas_tank_v5_", ""), fill=(215, 215, 210), font=f)
    return im


def build_preview_png(models):
    """最终版预览（A 暖钢灰 + 无窗默认）：6 格无窗主图 + 3 小图带窗对比 + 色阶条 + 贴图拼板。"""
    W = 430
    scenes = [
        ("1×1×1 单格 · 默认无窗 (single / plain)", scene_single("plain"), 45, 27),
        ("1×1×3 竖叠 · 无窗 (bottom+middle+top，plain)", scene_1x3(plain=True), 45, 24),
        ("2×2×2 合并大罐 · 无窗 (plain)", scene_2x2x2(lambda x, z: "plain"), 45, 26),
        ("2×2×2 俯视 · 平顶盖（4 块平盖拼合 · 无每格口）", scene_2x2x2(lambda x, z: "plain"), 45, 62),
        ("2×2×2 合并大罐 · 无窗 · 北/西视角", scene_2x2x2(lambda x, z: "plain"), 225, 26),
        ("3×3×2 合并大罐 · 无窗 (plain)", scene_3x2(lambda x, z: "plain"), 45, 26),
    ]
    imgs = [(t, render_scene(c, models, W=W, az=az, el=el)) for t, c, az, el in scenes]
    # 小图对比：带窗变体（window*，默认不显示，仅扳手开窗 / 将来开关窗用）
    WS = 280
    cmp_scenes = [
        ("1×1×1 带窗 (window)", scene_single("window"), 45, 27),
        ("2×2×2 带窗 (window_nw/ne/sw/se)", scene_2x2x2(shape_2x2), 45, 26),
        ("3×3×2 带窗 (边中格 window)", scene_3x2(shape_3x3), 45, 26),
    ]
    cmp_imgs = [(t, render_scene(c, models, W=WS, az=az, el=el, margin=0.88)) for t, c, az, el in cmp_scenes]
    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    title_h = 30
    pad = 10
    head_h = 78
    cmp_head = 34
    cmp_title_h = 24
    cmp_h = cmp_title_h + WS + 6
    sheet_w = cols * (W + pad) + pad
    sheet = tex_sheet(zoom=8, cols=5)
    total_h = head_h + rows * (W + title_h + pad) + cmp_head + cmp_h + pad + 30 + sheet.size[1] + pad
    out = Image.new("RGB", (sheet_w, total_h), (26, 27, 30))
    d = ImageDraw.Draw(out)
    ft = font(18, bold=True)
    fs = font(13)
    d.text((pad + 4, 8), "储气罐 gas_tank · 最终版：A · 老气体线暖钢灰 + 无窗（plain）默认外观",
           fill=(240, 240, 234), font=ft)
    d.text((pad + 4, 34), "造型/模型/贴图构图不变，仅换 6 档色值（e→h 由暗到亮）；默认无窗（plain / 关窗）· 每面 5–6 色 · 无孤立像素 · 亮部 ≤238",
           fill=(190, 194, 200), font=fs)
    swatch_strip(GT.PALETTES["A"], pad + 4, 52, d, font(11), w=130, h=20)
    for i, (title, im) in enumerate(imgs):
        cx = pad + (i % cols) * (W + pad)
        cy = head_h + (i // cols) * (W + title_h + pad)
        d.text((cx + 4, cy + 4), title, fill=(232, 232, 226), font=font(16, bold=True))
        out.paste(im, (cx, cy + title_h))
    yc = head_h + rows * (W + title_h + pad)
    d.text((pad + 4, yc + 4), "对比：带窗变体 window*（模型/贴图保留；默认不显示，仅扳手开窗 / 将来开关窗用）",
           fill=(214, 208, 190), font=font(14, bold=True))
    for i, (title, im) in enumerate(cmp_imgs):
        cx = pad + 4 + i * (WS + 12)
        cy = yc + cmp_head
        d.text((cx + 4, cy + 2), title, fill=(200, 200, 194), font=font(12, bold=True))
        out.paste(im, (cx, cy + cmp_title_h - 4))
    y0 = yc + cmp_head + cmp_h + pad + 6
    d.text((pad + 4, y0), "贴图拼板（10 张 16×16 · 8× 最近邻放大 · 逐像素手绘 · 含 4 张 _win 备用）",
           fill=(232, 232, 226), font=font(16, bold=True))
    out.paste(sheet, (pad, y0 + 26))
    return out

# ═══════════════════════════════════════════════════════════════════════════
# preview.html（自包含：base64 贴图 + CSS 3D 方块 + SVG 示意）
# ═══════════════════════════════════════════════════════════════════════════
def b64(name):
    with open(os.path.join(TEX, name), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def build_html(models):
    names = sorted(f[:-4] for f in os.listdir(TEX) if f.endswith(".png"))
    data = {n: b64(n + ".png") for n in names}
    grids = GT.build()
    audit = []
    for n in names:
        a = GT.audit(n, grids[n])
        audit.append((n, a["colors"], a["maxch"]))

    def usage(n):
        s = n.replace("gas_tank_v5_", "")
        if s.endswith("_side") or s.endswith("_win"):
            vert, kind = s.rsplit("_", 1)
            zh = {"single": "单格 single（top+bottom：盖箍4 + 桶身8 + 底箍4）",
                  "top": "竖叠最上 top（桶身12 + 盖箍4）",
                  "middle": "竖叠中段 middle（桶身16）",
                  "bottom": "竖叠最下 bottom（底箍4 + 桶身12）"}[vert]
            kz = "统一桶壁（plain 四面共用：圆柱渐变 + 上下压边箍 + 立体铆钉 + 凹槽线）" if kind == "side" else "开窗面：8×8 亮框磨砂玻璃窗（四角立体铆钉 + 斜向高光）"
            return zh + " · " + kz
        return {
            "gas_tank_v5_top": "顶盖面（lid up）：倒角沿 + 横向渐变板面 + 内嵌方框 + 四角立体铆钉 + 中央 8×8 盘 2px X 撑筋 + 中心凸点（无每格气体口）",
            "gas_tank_v5_bottom": "底面（base down）：倒角沿 + 渐变板面 + 内嵌方框 + 四角立体铆钉 + 中央盘一道横向滑橇槽",
        }[n]

    cards = []
    for n, colors, maxch in audit:
        cards.append(
            '<figure class="tx"><img src="%s" width="128" height="128" alt="%s">'
            '<figcaption><b>%s</b><br><span>%s</span><br><em>%d 色 · 亮部峰值 %d</em></figcaption></figure>'
            % (data[n], n, n, usage(n), colors, maxch))

    def cube(imgs, size=150, cls="cube"):
        return (
            '<div class="stage"><div class="%s" style="--s:%dpx">'
            '<div class="f fr" style="background-image:url(%s)"></div>'
            '<div class="f bk" style="background-image:url(%s)"></div>'
            '<div class="f rt" style="background-image:url(%s)"></div>'
            '<div class="f lf" style="background-image:url(%s)"></div>'
            '<div class="f tp" style="background-image:url(%s)"></div>'
            '<div class="f bt" style="background-image:url(%s)"></div>'
            '</div></div>' % (cls, size, imgs["fr"], imgs["bk"], imgs["rt"], imgs["lf"],
                              imgs["tp"], imgs["bt"])
        )

    def single_cube(vertical, window=False, size=150):
        k = "win" if window else "side"
        return cube({
            "fr": data["gas_tank_v5_%s_%s" % (vertical, k)],
            "bk": data["gas_tank_v5_%s_%s" % (vertical, k)],
            "rt": data["gas_tank_v5_%s_%s" % (vertical, k)],
            "lf": data["gas_tank_v5_%s_%s" % (vertical, k)],
            "tp": data["gas_tank_v5_top"], "bt": data["gas_tank_v5_bottom"],
        }, size=size)

    def big_cube(suffix_top, suffix_bot, window=False, size=200):
        # 2×2×2：每个侧面 2×2 贴图（上排 = top 段，下排 = bottom 段；横向同图 = 跨格连纹）
        k = "win" if window else "side"
        faces = []
        for cls in ("fr", "bk", "rt", "lf"):
            t = data["gas_tank_v5_%s_%s" % (suffix_top, k)]
            b = data["gas_tank_v5_%s_%s" % (suffix_bot, k)]
            bg = "background-image:url(%s),url(%s),url(%s),url(%s);background-size:50%% 50%%;background-position:0 0,100%% 0,0 100%%,100%% 100%%" % (t, t, b, b)
            faces.append('<div class="f %s" style="%s"></div>' % (cls, bg))
        t = data["gas_tank_v5_top"]
        bg = "background-image:url(%s),url(%s),url(%s),url(%s);background-size:50%% 50%%;background-position:0 0,100%% 0,0 100%%,100%% 100%%" % (t, t, t, t)
        faces.append('<div class="f tp" style="%s"></div>' % bg)
        t = data["gas_tank_v5_bottom"]
        bg = "background-image:url(%s),url(%s),url(%s),url(%s);background-size:50%% 50%%;background-position:0 0,100%% 0,0 100%%,100%% 100%%" % (t, t, t, t)
        faces.append('<div class="f bt" style="%s"></div>' % bg)
        return ('<div class="stage"><div class="cube big" style="--s:%dpx">%s</div></div>'
                % (size, "".join(faces)))

    svg_stack = """
<svg viewBox="0 0 560 250" class="dia" xmlns="http://www.w3.org/2000/svg">
  <style>.t{font:12px 'Microsoft YaHei',sans-serif;fill:#dbe4ec}.h{font:bold 13px 'Microsoft YaHei',sans-serif;fill:#eef4f9}.b{stroke:#16222e;stroke-width:1}</style>
  <text x="8" y="18" class="h">Create 式竖向节奏 4 / 8 / 4（同一张 16×16 侧面贴图按竖直段切）</text>
  <g transform="translate(40,34)">
    <rect x="0" y="0" width="64" height="16" fill="#d8d2c2" class="b"/><text x="74" y="12" class="t">lid 顶盖箍 row 0..3：row0 上缘亮边 + row1..2 带面渐变更 + 两枚 2×2 立体铆钉 + row3 凹槽线</text>
    <rect x="0" y="16" width="64" height="32" fill="#a8a296" class="b"/><text x="74" y="32" class="t">桶身板面 row 4..11（y 4..12）：横向圆柱渐变（对称 2px 台阶）+ 中央竖板面细微交替；</text><text x="74" y="48" class="t">row4 上倒角高光、row11 下缘阴影（贴着上下箍时）</text>
    <text x="74" y="68" class="t">窗（仅 window* 的开窗面）固定在此 8px 带内：cols 4..11 × row 4..11 = 8×8（1px 亮框 + 四角铆钉 + 6×6 磨砂玻璃）</text>
    <rect x="0" y="48" width="64" height="16" fill="#e6e1d3" class="b"/><text x="74" y="60" class="t">base 底座箍 row 12..15：row12 凹槽线 + row13..14 带面（含两枚 2×2 立体铆钉）+ row15 底缘暗线</text>
  </g>
  <g transform="translate(40,200)">
    <rect x="0" y="0" width="30" height="10" fill="#d8d2c2" class="b"/><text x="40" y="9" class="t">single：盖箍4 + 桶身8 + 底箍4</text>
    <rect x="190" y="0" width="30" height="10" fill="#d8d2c2" class="b"/><rect x="190" y="10" width="30" height="30" fill="#a8a296" class="b"/><text x="230" y="20" class="t">top：桶身12 + 盖箍4</text>
    <rect x="360" y="0" width="30" height="40" fill="#a8a296" class="b"/><text x="400" y="20" class="t">middle：桶身16（上下连纹）</text>
  </g>
</svg>"""

    svg_shapes = """
<svg viewBox="0 0 560 190" class="dia" xmlns="http://www.w3.org/2000/svg">
  <style>.t{font:12px 'Microsoft YaHei',sans-serif;fill:#dbe4ec}.h{font:bold 13px 'Microsoft YaHei',sans-serif;fill:#eef4f9}.p{fill:#a8a296;stroke:#38352f}.w{fill:#38352f;stroke:#d8d2c2}</style>
  <text x="8" y="18" class="h">开窗形状（备用：shape 属性 6 值不变；默认无窗 plain，带窗变体 window* 仍保留模型/贴图，将来开关窗可用；开窗面 = 8×8 亮框磨砂玻璃窗）</text>
  <g transform="translate(30,34)">
    <text x="0" y="0" class="t">1×1：shape=window（四侧都有窗）</text>
    <rect x="10" y="10" width="60" height="60" class="p"/><rect x="22" y="22" width="36" height="36" class="w"/>
    <text x="0" y="88" class="t">默认放置态</text>
  </g>
  <g transform="translate(210,34)">
    <text x="0" y="0" class="t">2×2：nw / ne / sw / se 只在两条外边开窗</text>
    <rect x="0" y="10" width="34" height="34" class="p"/><rect x="34" y="10" width="34" height="34" class="p"/>
    <rect x="0" y="44" width="34" height="34" class="p"/><rect x="34" y="44" width="34" height="34" class="p"/>
    <rect x="13" y="20" width="14" height="14" class="w"/><rect x="41" y="20" width="14" height="14" class="w"/>
    <rect x="13" y="54" width="14" height="14" class="w"/><rect x="41" y="54" width="14" height="14" class="w"/>
    <text x="0" y="96" class="t">每角格两条外边各 1 扇</text>
  </g>
  <g transform="translate(420,34)">
    <text x="0" y="0" class="t">3×3：|dx−dz|=1 边中格 window</text>
    <rect x="0" y="10" width="26" height="26" class="p"/><rect x="26" y="10" width="26" height="26" class="p"/><rect x="52" y="10" width="26" height="26" class="p"/>
    <rect x="0" y="36" width="26" height="26" class="p"/><rect x="26" y="36" width="26" height="26" class="p"/><rect x="52" y="36" width="26" height="26" class="p"/>
    <rect x="0" y="62" width="26" height="26" class="p"/><rect x="26" y="62" width="26" height="26" class="p"/><rect x="52" y="62" width="26" height="26" class="p"/>
    <rect x="32" y="17" width="14" height="14" class="w"/><rect x="32" y="69" width="14" height="14" class="w"/>
    <rect x="6" y="42" width="14" height="14" class="w"/><rect x="58" y="42" width="14" height="14" class="w"/>
    <text x="0" y="106" class="t">四格四面同模型</text>
  </g>
  <text x="30" y="176" class="t">横并：每格 16×16 满格贴面，无内缩缝 → 桶壁/压边箍带跨格连成整面整圈；竖叠：压边只在整罐最底/最顶各一道，桶身跨格连纹，窗按 16px 节距成列。</text>
</svg>"""

    html = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>储气罐 gas_tank · 最终版预览（A · 老气体线暖钢灰 + 无窗默认）</title>
<style>
:root{--bg:#141a21;--panel:#1d252f;--line:#31404f;--tx:#e3ebf2;--dim:#9fb2c4;--acc:#e6e1d3}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Microsoft YaHei",system-ui,sans-serif}
header{padding:22px 26px 10px;border-bottom:1px solid var(--line)}
h1{margin:0 0 6px;font-size:22px}
h2{margin:26px 0 10px;font-size:17px;color:#f0f5fa}
p{margin:6px 0;color:var(--dim)}
.wrap{padding:0 26px 40px;max-width:1360px;margin:0 auto}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.chip{display:inline-flex;align-items:center;gap:6px;padding:3px 9px;border:1px solid var(--line);border-radius:6px;background:var(--panel);font-size:12px}
.sw{width:14px;height:14px;border-radius:3px;border:1px solid #000}
.texgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}
.tx{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 10px 8px;display:flex;gap:10px;align-items:flex-start}
.tx img{image-rendering:pixelated;border-radius:4px;border:1px solid #000;flex:0 0 96px;width:96px;height:96px}
.tx figcaption{font-size:12px;color:var(--dim);line-height:1.45}
.tx figcaption b{color:var(--tx);font-size:11.5px;word-break:break-all}
.tx figcaption em{color:var(--acc);font-style:normal}
.cubes{display:flex;gap:34px;flex-wrap:wrap;align-items:flex-end;margin:8px 0 4px}
.cubewrap{text-align:center}
.cubewrap .cap{margin-top:8px;color:var(--dim);font-size:13px}
.stage{height:280px;width:280px;display:flex;align-items:center;justify-content:center;perspective:900px}
.cube{position:relative;width:var(--s);height:var(--s);transform-style:preserve-3d;transform:rotateX(-24deg) rotateY(-32deg);transition:transform .6s}
.cube:hover{transform:rotateX(-18deg) rotateY(-52deg)}
.cube .f{position:absolute;inset:0;background-size:100% 100%;image-rendering:pixelated;border:0;box-shadow:inset 0 0 0 1px rgba(0,0,0,.25)}
.cube .fr{transform:translateZ(calc(var(--s)/2))}
.cube .bk{transform:rotateY(180deg) translateZ(calc(var(--s)/2))}
.cube .rt{transform:rotateY(90deg) translateZ(calc(var(--s)/2))}
.cube .lf{transform:rotateY(-90deg) translateZ(calc(var(--s)/2))}
.cube .tp{transform:rotateX(90deg) translateZ(calc(var(--s)/2))}
.cube .bt{transform:rotateX(-90deg) translateZ(calc(var(--s)/2))}
.cube.big{--s:210px}
.dia{width:100%;max-width:860px;background:var(--panel);border:1px solid var(--line);border-radius:8px;margin:8px 0}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0 4px}
th,td{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
th{background:#25313e;color:#f0f5fa}
code{background:#25313e;padding:1px 5px;border-radius:4px;font-size:12px}
.small{font-size:12px;color:var(--dim)}
</style></head><body>
<header><div class="wrap" style="padding:0">
<h1>储气罐 <code>gas_tank</code> · 最终版：<b>A · 老气体线暖钢灰</b> + <b>无窗（plain）默认外观</b></h1>
<p>造型参照 Create <code>fluid_tank</code> 的 4 / 8 / 4 竖向节奏（4px 顶盖箍 / 8px 桶身带 / 4px 底座箍；带 X 撑筋的方盖），像素画法按 Create 原版 <code>fluid_tank.png</code> 的放大临摹重画（只作参考、未拷贝）。配色 = 用户选定的 <b>A · 老气体线暖钢灰</b>（旧 <code>gas_pipe_C</code>/<code>gas_parts</code> 同色板，6 档 e/d/m/k/l/h）。<b>默认无窗（plain / 关窗）</b>：罐体四面是完整桶壁板面（横向圆柱渐变 + 中央竖板面交替 + 上下压边箍 + 立体铆钉 + 凹槽线）；<code>window*</code> 带窗变体与 4 张 <code>_win</code> 贴图保留（将来开关窗仍可用），默认不显示。24 个模型沿用原 blockstate 的 24 个变体键（<code>bottom × shape × top</code>）；10 张 16×16 逐像素手绘贴图。</p>
<div class="chips">
<span class="chip"><i class="sw" style="background:#38352f"></i>深 e #38352f</span>
<span class="chip"><i class="sw" style="background:#4a453e"></i>暗 d #4a453e</span>
<span class="chip"><i class="sw" style="background:#a8a296"></i>主 m #a8a296</span>
<span class="chip"><i class="sw" style="background:#beb8a8"></i>中亮 k #beb8a8</span>
<span class="chip"><i class="sw" style="background:#d8d2c2"></i>亮 l #d8d2c2</span>
<span class="chip"><i class="sw" style="background:#e6e1d3"></i>高光 h #e6e1d3</span>
</div></div></header>
<div class="wrap">

<h2>1 · 1×1×1 单格（默认无窗 plain）</h2>
<p>默认外观 <code>bottom=true, top=true, shape=plain</code>：上下两圈 4px 压边箍（带两枚 2×2 立体铆钉 + 凹槽线），中间是 8px 完整桶身板面（横向圆柱渐变 + 中央竖板面交替 + 上倒角高光 / 下缘阴影）。<b>无窗</b>。右图为带窗变体 <code>window</code>（8×8 亮框磨砂玻璃窗）仅作对比，默认不显示（Java 侧 <code>window</code> 初值 true→false）。</p>
<div class="cubes">
  <div class="cubewrap">@@SINGLE2@@<div class="cap">single（plain · 默认无窗）</div></div>
  <div class="cubewrap">@@SINGLE1@@<div class="cap">single_window（带窗变体 · 默认不显示）</div></div>
</div>

<h2>2 · 2×2×2 合并大罐（同成分才合并；1..3 方形底 × 高 ≤32 格）</h2>
<p>每格仍是同一套单格模型（块状态只有 <code>top / bottom / shape</code>）：所有盒 16×16 满格 → 相邻格贴面齐平、无内缩缝，桶壁与压边箍带跨格连成整面整圈；压边只在整罐最底与最顶各一道；顶面 = 4 块平盖拼成 32×32 干净平盖（无每格气体口）。左=默认无窗（plain）；右=带窗变体 <code>window_nw/ne/sw/se</code>（仅对比，默认不显示）。</p>
<div class="cubes">
  <div class="cubewrap">@@BIG2@@<div class="cap">2×2×2 默认无窗（plain；跨格压边箍带 + 整张平盖）</div></div>
  <div class="cubewrap">@@BIG1@@<div class="cap">2×2×2 带窗变体（window_nw/ne/sw/se · 默认不显示）</div></div>
</div>

<h2>3 · 竖向分段与（备用）开窗示意（SVG）</h2>
@@SVG_STACK@@
@@SVG_SHAPES@@
<table>
<tr><th>部位</th><th>贴图 / 画面（逐像素手绘）</th><th>合并 / 连接时的外观处理</th></tr>
<tr><td>四面桶壁（统一）</td><td>列渐变 <code>e d | m m | k k | l l | l l | k k | m m | d e</code>（对称 2px 台阶「圆柱」明暗）+ 中央竖板面交替（col7/col8 每 2 行 l↔k 翻转，4 行周期）+ 上倒角高光行 BEVEL / 下缘阴影行 SHADOW（贴箍时）</td><td>横并：16px 满格同相位 → col15+col0 成 2px 深缝（桶板分节），渐变每格重复像一列列圆桶板；竖叠：板面行同相位连纹，整罐只在最底/最顶各一道压边箍</td></tr>
<tr><td>lid 顶盖箍（仅 top=true）</td><td>row0 上缘亮边 BEVEL + row1..2 带面渐变 + 两枚 2×2 立体铆钉（cols 2..3 / 12..13：[h h; h d]）+ row3 凹槽线 GROOVE；up 面 = 顶盖（见下）</td><td>16×16 满格 → 横并连成整圈厚钢箍</td></tr>
<tr><td>base 底座箍（仅 bottom=true）</td><td>row12 凹槽线 + row13..14 带面渐变（含两枚 2×2 立体铆钉）+ row15 底缘暗线；down 面 = 底面</td><td>16×16 满格 → 横并连成整圈底箍</td></tr>
<tr><td>桶身板面（body）</td><td>middle 16px 纯板面；single 8px（row4 倒角高光、row11 阴影）；bottom 12px（row11 阴影）；top 12px（row4 倒角高光）</td><td>竖叠：body 上下顶满 → 接缝空档 0；渐变与竖板面跨格连纹</td></tr>
<tr><td>窗（window* 开窗面）</td><td>8×8 居中（cols 4..11, row 4..11）：1px 亮框 l + 四角 L 形 2×2 立体铆钉 h + 6×6 磨砂玻璃（k 底 + 2px 斜向高光 h）</td><td><b>默认不显示</b>（Java <code>window</code> 初值改 false → 全 plain）；保留给将来开关窗；形状见 SVG</td></tr>
<tr><td>顶盖面（up，仅 top=true）</td><td>外圈 1px 倒角沿（北/西 h、南/东 d）+ 板面横向渐变 + 1px 内嵌方框 d + 四角 2×2 立体铆钉（3 h + 框角 d）+ 中央 8×8 盘 m 底 + 2px X 撑筋 l + 中心 2×2 凸点 h</td><td>无每格气体口；2×2 顶 = 4 块平盖拼成干净 32×32 平盖（方块六面都能接气，无需画口）</td></tr>
<tr><td>底面（down，仅 bottom=true）</td><td>同顶盖的倒角沿 + 渐变板面 + 内嵌方框 + 四角立体铆钉；中央 8×8 盘 m 底 + 一道横向滑橇槽（row7 e 槽底 / row8 d 槽壁）</td><td>落地段；底面本身也可接气体管（能力仍全六面）</td></tr>
</table>

<h2>4 · 贴图拼板（10 张 16×16，全部由 gen_tank_textures.py 逐像素生成）</h2>
<div class="texgrid">@@CARDS@@</div>

<h2>5 · 模型 / 文件清单（推荐接入方式）</h2>
<table>
<tr><th>资源</th><th>现状 → 重置后</th><th>说明</th></tr>
<tr><td><code>blockstates/gas_tank.json</code></td><td>不变（逐字节一致）</td><td>24 个变体键 <code>bottom=false/true,shape=…,top=false/true</code> 与模型名一一沿用</td></tr>
<tr><td><code>models/block/gas_tank_{single,bottom,middle,top}[_window[_nw/_ne/_sw/_se]].json</code></td><td>24 个旧模型 → 同名替换为新 V5 模型</td><td>每模型 1–3 个 16×16 满格整盒（共 48 element / 216 面）；<code>models/item/gas_tank.json</code> 不改（parent 到 single_window）</td></tr>
<tr><td><code>textures/block/gas_tank_t1.png</code></td><td>128×128 旧色块图集 → <b>弃用/删除</b></td><td>新模型不再引用它</td></tr>
<tr><td>新增贴图</td><td>10 张 <code>textures/block/gas_tank_v5_*.png</code>（A 暖钢灰）</td><td><code>…_{single,top,middle,bottom}_{side,win}.png</code> + <code>…_top.png</code> + <code>…_bottom.png</code>（<code>_win</code> 4 张保留，对应 window* 模型）</td></tr>
<tr><td>Java（无窗默认）</td><td>两处小改</td><td><code>GasTankBlockEntity</code> 的 <code>window</code> 初值 <code>true→false</code>；<code>GasTankBlock</code> 默认态 <code>SHAPE</code> 由 <code>WINDOW→PLAIN</code>（如适用）；其余逻辑不动</td></tr>
</table>
<p class="small">自检：贴图 10 张均 5–6 色 / 孤立像素 0 / 亮部 ≤ 230（≤238）；色阶 = A 暖钢灰 6 档（e #38352f · d #4a453e · m #a8a296 · k #beb8a8 · l #d8d2c2 · h #e6e1d3）；模型 24 个 48 element / 216 面：盒相交 0、同向共面 0、UV∈[0,16]、每盒 1–6 面、包围盒均为 (0,0,0)-(16,16,16)、竖直段盖板期望一致，<code>check_variant_continuity</code> / <code>check_model_solid</code> / <code>check_model_faces</code> 口径全绿；接入 Java：<code>GasTankBlockEntity.window</code> 初值 true→false、<code>GasTankBlock</code> 默认态 <code>SHAPE</code> WINDOW→PLAIN；模型/blockstate 不变。</p>
</div></body></html>"""

    html = html.replace("@@SINGLE1@@", single_cube("single", True))
    html = html.replace("@@SINGLE2@@", single_cube("single", False))
    html = html.replace("@@BIG1@@", big_cube("top", "bottom", True))
    html = html.replace("@@BIG2@@", big_cube("top", "bottom", False))
    html = html.replace("@@SVG_STACK@@", svg_stack)
    html = html.replace("@@SVG_SHAPES@@", svg_shapes)
    html = html.replace("@@CARDS@@", "".join(cards))
    return html


# ═══════════════════════════════════════════════════════════════════════════
# 配色候选（A / B / C）：只换 6 档色值，贴图构图 / 模型 / 文件名不变；不写 textures/
# ═══════════════════════════════════════════════════════════════════════════
def palette_images(hexmap):
    """按字符网格 + 候选色板在内存里重上色，返回 {文件名: PIL.Image}（10 张）。"""
    return {k + ".png": GT.grid_to_image(g, hexmap) for k, g in GT.build().items()}


def audit_palette(key, hexmap):
    rows = []
    for n, g in sorted(GT.build().items()):
        a = GT.audit(n, g, hexmap)
        assert 3 <= a["colors"] <= 6, (key, n, "色数", a["colors"])
        assert a["maxch"] <= 238, (key, n, "亮部", a["maxch"])
        assert not a["iso"], (key, n, "孤立像素", a["iso"])
        rows.append((n, a["colors"], a["maxch"]))
    return rows


def swatch_strip(hexmap, x, y, d, f, w=130, h=20):
    """在图上画 6 档色块 + 色值（e/d/m/k/l/h）。"""
    for i, k in enumerate(("e", "d", "m", "k", "l", "h")):
        col = GT.to_rgb(hexmap[k])
        xx = x + i * (w + 6)
        d.rectangle([xx, y, xx + w, y + h], fill=col, outline=(10, 10, 12))
        lum = 0.2126 * col[0] + 0.7152 * col[1] + 0.0722 * col[2]
        tc = (18, 18, 20) if lum > 130 else (236, 236, 230)
        d.text((xx + 5, y + 3), "%s %s" % (k, hexmap[k]), fill=tc, font=f)


def tex_sheet_map(tex_map, zoom=6, cols=5, bg=(38, 39, 42)):
    names = sorted(f[:-4] for f in tex_map)
    cell_w = 16 * zoom + 12
    cell_h = 16 * zoom + 20
    rows = (len(names) + cols - 1) // cols
    im = Image.new("RGB", (cols * cell_w + 12, rows * cell_h + 12), bg)
    d = ImageDraw.Draw(im)
    f = font(11)
    for i, n in enumerate(names):
        t = tex_map[n + ".png"].resize((16 * zoom, 16 * zoom), Image.NEAREST)
        x = 6 + (i % cols) * cell_w
        y = 6 + (i // cols) * cell_h
        im.paste(t, (x, y))
        d.text((x, y + 16 * zoom + 2), n.replace("gas_tank_v5_", ""), fill=(215, 215, 210), font=f)
    return im


def _cube_html(imgs, size=150, cls="cube"):
    return (
        '<div class="stage"><div class="%s" style="--s:%dpx">'
        '<div class="f fr" style="background-image:url(%s)"></div>'
        '<div class="f bk" style="background-image:url(%s)"></div>'
        '<div class="f rt" style="background-image:url(%s)"></div>'
        '<div class="f lf" style="background-image:url(%s)"></div>'
        '<div class="f tp" style="background-image:url(%s)"></div>'
        '<div class="f bt" style="background-image:url(%s)"></div>'
        '</div></div>' % (cls, size, imgs["fr"], imgs["bk"], imgs["rt"], imgs["lf"],
                          imgs["tp"], imgs["bt"])
    )


def build_candidate_png(models, key, hexmap, tex_map):
    """候选配色预览：6 格（单格带窗/关窗、2×2×2 带窗/关窗、3×3×2 带窗/关窗）+ 色阶条 + 贴图拼板。"""
    W = 430
    scenes = [
        ("1×1×1 单格 · 默认带窗 (single_window)", scene_single("window"), 45, 27),
        ("1×1×1 单格 · 关窗 (single / plain)", scene_single("plain"), 45, 27),
        ("2×2×2 合并大罐 · 带窗", scene_2x2x2(shape_2x2), 45, 26),
        ("2×2×2 合并大罐 · 关窗 (plain)", scene_2x2x2(lambda x, z: "plain"), 45, 26),
        ("3×3×2 合并大罐 · 带窗 (边中格 window)", scene_3x2(shape_3x3), 45, 26),
        ("3×3×2 合并大罐 · 关窗 (plain)", scene_3x2(lambda x, z: "plain"), 45, 26),
    ]
    imgs = [(t, render_scene(c, models, W=W, az=az, el=el, tex_map=tex_map)) for t, c, az, el in scenes]
    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    title_h = 30
    pad = 10
    head_h = 78
    sheet_w = cols * (W + pad) + pad
    sheet = tex_sheet_map(tex_map, zoom=6, cols=5)
    total_h = head_h + rows * (W + title_h + pad) + pad + 30 + sheet.size[1] + pad
    out = Image.new("RGB", (sheet_w, total_h), (26, 27, 30))
    d = ImageDraw.Draw(out)
    ft = font(18, bold=True)
    fs = font(13)
    d.text((pad + 4, 8), "储气罐 gas_tank · 配色候选 " + GT.PAL_INFO[key], fill=(240, 240, 234), font=ft)
    d.text((pad + 4, 34), "造型/模型/贴图构图不变，只换 6 档色值（e→h 由暗到亮）；每面 4–6 色 · 无孤立像素 · 亮部 ≤238",
           fill=(190, 194, 200), font=fs)
    swatch_strip(hexmap, pad + 4, 52, d, font(11), w=130, h=20)
    for i, (title, im) in enumerate(imgs):
        cx = pad + (i % cols) * (W + pad)
        cy = head_h + (i // cols) * (W + title_h + pad)
        d.text((cx + 4, cy + 4), title, fill=(232, 232, 226), font=font(16, bold=True))
        out.paste(im, (cx, cy + title_h))
    y0 = head_h + rows * (W + title_h + pad) + 6
    d.text((pad + 4, y0), "贴图拼板（10 张 16×16 · 6× 最近邻放大 · 逐像素手绘）",
           fill=(232, 232, 226), font=font(16, bold=True))
    out.paste(sheet, (pad, y0 + 26))
    return out


def _uri(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def build_colors_html(models):
    """preview_colors.html：A / B / C 三栏对比（色阶条 + 单格/2×2 大罐 CSS 立方体 + 贴图缩略）。"""
    cols_html = []
    for key in ("A", "B", "C"):
        hx = GT.PALETTES[key]
        tex = palette_images(hx)
        rows = audit_palette(key, hx)
        maxch = max(r[2] for r in rows)
        uris = {n: _uri(im) for n, im in tex.items()}
        chips = "".join(
            '<span class="chip"><i class="sw" style="background:%s"></i><b>%s</b> %s</span>'
            % (hx[k], k, hx[k]) for k in ("e", "d", "m", "k", "l", "h"))
        c1 = _cube_html({
            "fr": uris["gas_tank_v5_single_win.png"], "bk": uris["gas_tank_v5_single_win.png"],
            "rt": uris["gas_tank_v5_single_win.png"], "lf": uris["gas_tank_v5_single_win.png"],
            "tp": uris["gas_tank_v5_top.png"], "bt": uris["gas_tank_v5_bottom.png"],
        }, size=132)
        cc = _cube_html({
            "fr": uris["gas_tank_v5_single_side.png"], "bk": uris["gas_tank_v5_single_side.png"],
            "rt": uris["gas_tank_v5_single_side.png"], "lf": uris["gas_tank_v5_single_side.png"],
            "tp": uris["gas_tank_v5_top.png"], "bt": uris["gas_tank_v5_bottom.png"],
        }, size=132)

        def big(kind):
            faces = []
            for cls in ("fr", "bk", "rt", "lf"):
                t = uris["gas_tank_v5_top_%s.png" % kind]
                b = uris["gas_tank_v5_bottom_%s.png" % kind]
                bg = ("background-image:url(%s),url(%s),url(%s),url(%s);background-size:50%% 50%%;"
                      "background-position:0 0,100%% 0,0 100%%,100%% 100%%" % (t, t, b, b))
                faces.append('<div class="f %s" style="%s"></div>' % (cls, bg))
            t = uris["gas_tank_v5_top.png"]
            bg = ("background-image:url(%s),url(%s),url(%s),url(%s);background-size:50%% 50%%;"
                  "background-position:0 0,100%% 0,0 100%%,100%% 100%%" % (t, t, t, t))
            faces.append('<div class="f tp" style="%s"></div>' % bg)
            t = uris["gas_tank_v5_bottom.png"]
            bg = ("background-image:url(%s),url(%s),url(%s),url(%s);background-size:50%% 50%%;"
                  "background-position:0 0,100%% 0,0 100%%,100%% 100%%" % (t, t, t, t))
            faces.append('<div class="f bt" style="%s"></div>' % bg)
            return ('<div class="stage bigst"><div class="cube big" style="--s:150px">%s</div></div>'
                    % "".join(faces))

        thumbs = "".join(
            '<figure class="tt"><img src="%s" width="56" height="56" alt="%s"><figcaption>%s</figcaption></figure>'
            % (uris[n], n[:-4], n[:-4].replace("gas_tank_v5_", "")) for n in sorted(tex))
        cols_html.append("""
<section class="col">
  <h2>%s</h2>
  <div class="chips">%s</div>
  <p class="small">每面 %d–%d 色 · 孤立像素 0 · 亮部峰值 %d（≤238）</p>
  <div class="cubes">
    <div class="cubewrap">%s<div class="cap">1×1×1 带窗</div></div>
    <div class="cubewrap">%s<div class="cap">1×1×1 关窗</div></div>
  </div>
  <div class="cubes">
    <div class="cubewrap">%s<div class="cap">2×2×2 带窗</div></div>
    <div class="cubewrap">%s<div class="cap">2×2×2 关窗</div></div>
  </div>
  <div class="thumbs">%s</div>
</section>""" % (GT.PAL_INFO[key], chips, min(r[1] for r in rows), max(r[1] for r in rows),
               maxch, c1, cc, big("win"), big("side"), thumbs))

    html = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>储气罐 gas_tank · 配色候选 A / B / C</title>
<style>
:root{--bg:#14171b;--panel:#1c2126;--line:#30383f;--tx:#e4e9ee;--dim:#9aa7b3;--acc:#e6e1d3}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:13px/1.55 "Microsoft YaHei",system-ui,sans-serif}
header{padding:18px 24px 10px;border-bottom:1px solid var(--line)}
h1{margin:0 0 4px;font-size:20px}
h2{margin:4px 0 8px;font-size:17px;color:#f2f6f9}
p{margin:4px 0;color:var(--dim)}
.wrap{padding:0 20px 30px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:12px}
.col{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px}
.chips{display:flex;gap:5px;flex-wrap:wrap;margin:4px 0}
.chip{display:inline-flex;align-items:center;gap:4px;padding:2px 6px;border:1px solid var(--line);border-radius:5px;font-size:11px;background:#232a30}
.sw{width:11px;height:11px;border-radius:2px;border:1px solid #000}
.cubes{display:flex;gap:8px;justify-content:space-around;margin:4px 0}
.cubewrap{text-align:center}
.cubewrap .cap{margin-top:2px;color:var(--dim);font-size:11px}
.stage{height:132px;width:132px;display:flex;align-items:center;justify-content:center;perspective:700px}
.stage.bigst{height:150px;width:150px}
.cube{position:relative;width:var(--s);height:var(--s);transform-style:preserve-3d;transform:rotateX(-24deg) rotateY(-32deg)}
.cube .f{position:absolute;inset:0;background-size:100% 100%;image-rendering:pixelated;box-shadow:inset 0 0 0 1px rgba(0,0,0,.25)}
.cube .fr{transform:translateZ(calc(var(--s)/2))}
.cube .bk{transform:rotateY(180deg) translateZ(calc(var(--s)/2))}
.cube .rt{transform:rotateY(90deg) translateZ(calc(var(--s)/2))}
.cube .lf{transform:rotateY(-90deg) translateZ(calc(var(--s)/2))}
.cube .tp{transform:rotateX(90deg) translateZ(calc(var(--s)/2))}
.cube .bt{transform:rotateX(-90deg) translateZ(calc(var(--s)/2))}
.thumbs{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin-top:8px}
.tt{margin:0;text-align:center;font-size:10px;color:var(--dim)}
.tt img{image-rendering:pixelated;border:1px solid #000;border-radius:3px}
.small{font-size:11.5px;color:var(--dim)}
.note{font-size:12px;color:#c9d2da;margin-top:6px}
@media (max-width:1100px){.grid{grid-template-columns:1fr}}
</style></head><body>
<header><h1>储气罐 <code>gas_tank</code> · 配色候选 A / B / C（<b>已定稿：选 A · 老气体线暖钢灰 + 无窗默认外观</b>）</h1>
<p class="note"><b>已定稿</b>：用户拍板「选 A 改为无窗方案」→ <code>textures/</code> 已覆盖为 <b>A · 老气体线暖钢灰</b>，默认外观 = <b>无窗（plain）</b>（模型/blockstate 不变，window* 模型与 _win 贴图保留备用）。本页与 preview_A/B/C.png 保留作候选对照（三套均每面 5–6 色、孤立像素 0、亮部 ≤238）。默认最终预览见 <code>preview.png</code> / <code>preview.html</code>。</p></header>
<div class="wrap"><div class="grid">@@COLS@@</div></div></body></html>"""
    return html.replace("@@COLS@@", "".join(cols_html))


def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def write_bytes(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def main():
    models = {}
    for v in GM.VERTICALS:
        for sh in GM.SHAPES:
            models[GM.model_name(v, sh)] = GM.build_model(v, sh)

    im = build_preview_png(models)
    write_bytes(os.path.join(HERE, "preview.png"), _png_bytes(im))
    html = build_html(models)
    write_bytes(os.path.join(HERE, "preview.html"), html.encode("utf-8"))
    print("preview.png  %d×%d" % im.size)
    print("preview.html %d KB" % (os.path.getsize(os.path.join(HERE, "preview.html")) // 1024))

    # 配色候选 A / B / C（只写 preview_<K>.png 与 preview_colors.html，不写 textures/）
    for key in ("A", "B", "C"):
        hx = GT.PALETTES[key]
        rows = audit_palette(key, hx)
        tex_map = palette_images(hx)
        cim = build_candidate_png(models, key, hx, tex_map)
        write_bytes(os.path.join(HERE, "preview_%s.png" % key), _png_bytes(cim))
        print("preview_%s.png %d×%d  palette %s  colors=%d–%d maxch=%d" % (
            key, cim.size[0], cim.size[1],
            " ".join("%s %s" % (k, hx[k]) for k in ("e", "d", "m", "k", "l", "h")),
            min(r[1] for r in rows), max(r[1] for r in rows), max(r[2] for r in rows)))
    ch = build_colors_html(models)
    write_bytes(os.path.join(HERE, "preview_colors.html"), ch.encode("utf-8"))
    print("preview_colors.html %d KB" % (os.path.getsize(os.path.join(HERE, "preview_colors.html")) // 1024))


if __name__ == "__main__":
    main()
