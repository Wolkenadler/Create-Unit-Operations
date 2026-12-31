#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_materials.py —— 第四代「开宗立派」· B 方向（1970s 搪瓷）整套基础材质库。

输入：方向 B 已由用户 2026-12-24 拍板（材质风格板三选一 → B）。
产出（只写预览目录）：
  预览/第四代-材质库-B-20261224/index.html     总览（base64 内嵌，0 外链）
  预览/第四代-材质库-B-20261224/_board.png     一页对照板
  预览/第四代-材质库-B-20261224/_tex/<key>.png  每张 16×16 源图
  预览/第四代-材质库-B-20261224/_materials_b.json  机读材质表（下一步部件/模型生成器消费）

跑法：python 工具/gen_v4_materials.py
"""
import base64
import io
import json
import os
import sys

from PIL import Image, ImageDraw

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_style_board as SB  # noqa: E402

P = SB.P
W = H = 16


def _h(seed, x, y):
    return SB._h(seed, x, y)


def mix(a, b, t):
    return SB.mix(a, b, t)


def mul(c, f):
    return SB.mul(c, f)


def blank(fill):
    return SB.blank(fill)


# ═══════════════════════════════════════════════════════════════════════════
# 新增画法（B 方向）
# ═══════════════════════════════════════════════════════════════════════════

def tex_cast_iron(pal, seed=21):
    """铸铁：粗颗粒砂眼 + 1px 描边 + 上左内高光。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            t = _h(seed, x, y)
            if t > 0.78:
                px[y][x] = mix(m, L, 0.55)
            elif t < 0.24:
                px[y][x] = mix(m, d, 0.55)
            else:
                px[y][x] = mul(m, 0.94 + 0.12 * _h(seed + 1, x, y))
    # 砂眼：2×2 暗簇
    for (cx, cy) in ((4, 5), (10, 8), (6, 11), (11, 3)):
        for dy in (0, 1):
            for dx in (0, 1):
                if _h(seed + 2, cx + dx, cy + dy) > 0.3:
                    px[cy + dy][cx + dx] = mix(px[cy + dy][cx + dx], pal["edge"], 0.55)
    for (x, y) in ((7, 7), (8, 7)):
        px[y][x] = hi
    SB.border_bevel(px, pal)
    return px


def tex_ceramic(pal, seed=22):
    """陶瓷绝缘：象牙釉面 + 柔和弧面高光 + 描边。"""
    px = blank(pal["mid"])
    m, L, d, hi = pal["mid"], pal["light"], pal["dark"], pal["hi"]
    for y in range(H):
        for x in range(W):
            # 从左上到右下渐变（球面感）
            t = 1.0 - ((x + y) / 30.0)
            base = mix(m, L, max(0.0, t - 0.35) * 0.9) if t > 0.35 else mix(m, d, (0.35 - t) * 1.2)
            px[y][x] = base
    for (x, y) in ((4, 3), (5, 3), (4, 4), (5, 4)):
        px[y][x] = hi
    for (x, y) in ((11, 11), (11, 12), (10, 12)):
        px[y][x] = mix(d, pal["edge"], 0.35)
    SB.border_bevel(px, pal)
    return px


def tex_glass_amber(pal, seed=23):
    """琥珀/黄光玻璃：斜向反光 + 描边。"""
    return SB.tex_glass(pal, seed)


def tex_screen(pal, seed=24):
    """CRT 屏：深底 + 扫描线 + 琥珀/青色图形 + 斜向反光。"""
    px = blank(pal["dark"])
    e = pal["edge"]
    scan_a = pal["mid"]
    scan_b = pal["dark"]
    amber = pal["amber"]
    cyan = pal["cyan"]
    # 扫描线
    for y in range(H):
        for x in range(W):
            px[y][x] = scan_a if (y % 2 == 0) else scan_b
    # 显示内容：琥珀文字行 + 青色进度条
    for x in range(3, 9):
        px[4][x] = amber
        px[5][x] = amber
    for x in range(3, 12):
        px[7][x] = amber
    for x in range(3, 11):
        px[9][x] = cyan
    for x in range(3, 7):
        px[11][x] = amber
    # 反光
    for i in range(2, 7):
        if 2 <= i < H - 2:
            px[i][12 - i + 2] = mix(px[i][12 - i + 2], pal["hi"], 0.55)
    # 外框描边
    for x in range(W):
        px[0][x] = e
        px[H - 1][x] = e
    for y in range(H):
        px[y][0] = e
        px[y][W - 1] = e
    return px


def tex_dial(pal, seed=25):
    """表盘：奶油盘面 + 刻度 + 红针 + 黄铜轴心。"""
    px = blank(pal["mid"])
    face, dark, red, brass, hi = pal["mid"], pal["dark"], pal["red"], pal["brass"], pal["hi"]
    for y in range(H):
        for x in range(W):
            # 圆盘：中心 (8,8)，半径 ~6.3
            dx, dy = x - 7.5, y - 7.5
            r = (dx * dx + dy * dy) ** 0.5
            if r <= 6.2:
                px[y][x] = mix(face, hi, max(0.0, 1.0 - r / 6.2) * 0.5)
            else:
                px[y][x] = pal["edge"] if r > 6.8 else dark
    # 刻度：12/3/6/9 点
    for (x, y) in ((7, 2), (8, 2), (12, 7), (12, 8), (7, 13), (8, 13), (2, 7), (2, 8)):
        px[y][x] = dark
    # 指针（指向右上）
    for i in range(2, 6):
        px[7 - i][7 + i] = red
    px[7][8] = brass
    px[8][8] = brass
    px[7][7] = hi
    return px


def tex_vent(pal, seed=26):
    """通风栅：横向百叶条 + 深孔。"""
    px = blank(pal["dark"])
    slat, hi, edge, gap = pal["mid"], pal["light"], pal["edge"], pal["edge"]
    for y in range(H):
        for x in range(W):
            k = y % 4
            if k == 0:
                px[y][x] = gap
            elif k == 1:
                px[y][x] = mix(slat, hi, 0.45)
            elif k == 2:
                px[y][x] = slat
            else:
                px[y][x] = mix(slat, edge, 0.55)
    for x in range(W):
        px[0][x] = edge
        px[H - 1][x] = edge
    for y in range(H):
        px[y][0] = edge
        px[y][W - 1] = edge
    return px


def tex_indicator(pal, seed=27):
    """指示灯条：绿 / 琥珀 / 红 三灯 + 深色灯座。"""
    px = blank(pal["body"])
    e = pal["edge"]
    for y in range(H):
        for x in range(W):
            if 3 <= y <= 12 and 2 <= x <= 13 and (y in (3, 12) or x in (2, 13)):
                px[y][x] = e
            elif 4 <= y <= 11 and 3 <= x <= 12:
                px[y][x] = pal["dark"]
    lights = [(4, 6, pal["green"]), (7, 6, pal["amber"]), (11, 6, pal["red"])]
    for (x0, y0, c) in lights:
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (2, 1)):
            pass
    # 三个圆角灯：各占 3×4
    for (x0, c) in ((3, pal["green"]), (6, pal["amber"]), (10, pal["red"])):
        for dy in range(4, 12):
            for dx in range(3):
                if dx == 1 or dy in (6, 7, 8, 9):
                    px[dy][x0 + dx] = mix(c, pal["hi"], 0.55 if (dx == 1 and dy in (6, 7)) else 0.0)
    SB.border_bevel(px, {**pal, "dark": pal["dark"], "light": pal["mid"], "hi": pal["hi"]})
    return px


def tex_gasket(pal, seed=28):
    """橡胶密封条 / 垫：暖黑 + 斜向纹。"""
    px = blank(pal["mid"])
    m, L, d = pal["mid"], pal["light"], pal["dark"]
    for y in range(H):
        for x in range(W):
            v = (x + y) % 4
            if v == 0:
                px[y][x] = mix(m, d, 0.6)
            elif v == 1:
                px[y][x] = mix(m, L, 0.35)
            else:
                px[y][x] = m
    SB.border_bevel(px, pal)
    return px


def tex_belt(pal, seed=29):
    """传送皮带：深橡胶 + 横向齿纹。"""
    px = blank(pal["mid"])
    m, L, d = pal["mid"], pal["light"], pal["dark"]
    for y in range(H):
        for x in range(W):
            k = y % 4
            if k == 0:
                px[y][x] = mix(m, d, 0.55)
            elif k == 1:
                px[y][x] = mix(m, L, 0.45)
            else:
                px[y][x] = m
    SB.border_bevel(px, pal)
    return px


def tex_stripe(pal, seed=30):
    """危险条纹：黄黑斜条。"""
    px = blank(pal["mid"])
    for y in range(H):
        for x in range(W):
            if ((x + y) // 2) % 2 == 0:
                px[y][x] = pal["mid"]
            else:
                px[y][x] = pal["edge"]
    SB.border_bevel(px, pal)
    return px


# ═══════════════════════════════════════════════════════════════════════════
# B 方向材质表（1970s 搪瓷）
# ═══════════════════════════════════════════════════════════════════════════
# (key, 中文名, 类别, 说明, 画法, palette)
MATERIALS_B = [
    # ── 外壳 / 结构 ──
    ("enamel_cream", "搪瓷奶油白", "外壳", "主面板/柜体（暖奶油 + 炭边）", "painted",
     P("#5c5240", "#93896f", "#d3c8aa", "#e7dcbd", "#f0e7c9")),
    ("enamel_olive", "军绿搪瓷", "外壳", "1970s 机器灰绿（炉体/重型机身）", "painted",
     P("#2a2d27", "#4c5149", "#6e7366", "#939787", "#b9bca8")),
    ("steel", "拉丝钢", "金属", "立柱/框架/机架", "metal",
     P("#2e312b", "#4f544b", "#7b8076", "#a3a89b", "#c9cdbd")),
    ("steel_dark", "发黑钢", "金属", "炉壳/腔体/重型件", "metal",
     P("#17181a", "#34363a", "#4c5054", "#6d7278", "#949aa2")),
    ("stainless", "不锈钢", "金属", "洁净台面/湿台", "metal",
     P("#555652", "#8f9088", "#bcbdb2", "#dcdccf", "#f0efe2")),
    ("cast_iron", "铸铁", "金属", "基座/炉排/重型承重", "cast_iron",
     P("#1c1a17", "#3a3631", "#55504a", "#736d64", "#928b80")),
    ("brass", "黄铜", "金属", "阀门/表圈/细线", "metal",
     P("#3a2910", "#75511e", "#ad7c32", "#d6a75c", "#ecc883")),
    ("copper", "铜", "金属", "母线/电极/管路", "copper",
     P("#3e1f0d", "#733d1e", "#a75f38", "#cf8353", "#e6a87a")),
    ("alu", "铝", "金属", "后道/轻质机架", "metal",
     P("#45433b", "#77746a", "#a7a497", "#cbc7b8", "#e6e2d2")),
    ("brick", "耐火砖", "炉窑", "熔炉/池壁", "brick",
     P("#2a1812", "#633a26", "#8f5236", "#b06d4a", "#c98a62")),
    ("graphite", "石墨", "炉窑", "坩埚/电极/炉膛", "graphite",
     P("#16140f", "#28251f", "#403c35", "#665f52", "#928a78")),
    ("ceramic", "陶瓷绝缘", "炉窑", "绝缘子/耐热衬", "ceramic",
     P("#5c5442", "#a79e82", "#d6ccb0", "#ebe2c8", "#f4ecd6")),
    # ── 玻璃 / 观察 ──
    ("glass_blue", "蓝玻璃", "玻璃", "观察窗", "glass",
     P("#3a4048", "#4f687a", "#7190a4", "#a2c0ce", "#cfe0e4")),
    ("glass_amber", "琥珀/黄光玻璃", "玻璃", "黄光窗/高温窗", "glass_amber",
     P("#3a2e14", "#6e5420", "#a8853a", "#d2b062", "#eed692")),
    ("quartz", "石英", "玻璃", "炉窗/石英管", "quartz",
     P("#5a5340", "#9c9478", "#c9c1a2", "#e5dcc0", "#f2ebd4")),
    # ── 液体 ──
    ("liquid_chem", "药液（橄榄绿）", "液体", "化学池反应液", "liquid",
     P("#3a3d1c", "#5b5f2c", "#7d833c", "#a8ae5c", "#cfd486")),
    ("liquid_electro", "电解液（青）", "液体", "电解槽电解液", "liquid",
     P("#1b3d40", "#2e6468", "#43898c", "#7ab8b6", "#b4dcd8")),
    ("liquid_water", "水（冷蓝）", "液体", "湿台/水槽", "liquid",
     P("#1c3648", "#2f5a76", "#447f9f", "#7ab0c6", "#b4d8e2")),
    # ── 功能件 ──
    ("screen", "CRT 屏", "功能", "中控/终端屏幕（深底+琥珀字）", "screen",
     {"edge": SB.hexc("#0d0f10"), "dark": SB.hexc("#1c2326"), "mid": SB.hexc("#2c383c"),
      "light": SB.hexc("#556a6e"), "hi": SB.hexc("#a9c4c0"),
      "amber": SB.hexc("#d9a441"), "cyan": SB.hexc("#5fb3b8")}),
    ("dial", "表盘", "功能", "压力/温度/电压表", "dial",
     {"edge": SB.hexc("#1a1713"), "dark": SB.hexc("#3a342b"), "mid": SB.hexc("#d6ccb0"),
      "light": SB.hexc("#e7dcbd"), "hi": SB.hexc("#f2e8cc"),
      "red": SB.hexc("#b5432a"), "brass": SB.hexc("#b8863a")}),
    ("vent", "通风栅", "功能", "排风/百叶", "vent",
     P("#2a2823", "#4a463f", "#6d6a60", "#9a978a", "#c9c6b8")),
    ("indicator", "指示灯条", "功能", "绿/琥珀/红三灯", "indicator",
     {"edge": SB.hexc("#141210"), "dark": SB.hexc("#2a2723"), "mid": SB.hexc("#4a463f"),
      "light": SB.hexc("#6d6a60"), "hi": SB.hexc("#f0e7c9"), "body": SB.hexc("#3a3631"),
      "green": SB.hexc("#4e9a5a"), "amber": SB.hexc("#d9a441"), "red": SB.hexc("#c04a2c")}),
    ("gasket", "密封条/橡胶", "功能", "垫圈/密封/护边", "gasket",
     P("#0f0e0d", "#25221f", "#3a3631", "#6b665c", "#a39d8f")),
    ("belt", "皮带", "功能", "传送带/皮带面", "belt",
     P("#161513", "#26231f", "#3e3a34", "#6d6a60", "#9a968a")),
    ("stripe", "危险条纹", "功能", "黄黑斜条警示", "stripe",
     P("#2a2410", "#4a3d14", "#b8862a", "#d6a23a", "#ecc665")),
]

DRAW = {
    "painted": lambda pal, seed: SB.tex_painted(pal, seed),
    "metal": lambda pal, seed: SB.tex_metal(pal, seed, vertical=True),
    "graphite": lambda pal, seed: SB.tex_graphite(pal, seed),
    "brick": lambda pal, seed: SB.tex_brick(pal, seed),
    "glass": lambda pal, seed: SB.tex_glass(pal, seed),
    "glass_amber": lambda pal, seed: tex_glass_amber(pal, seed),
    "liquid": lambda pal, seed: SB.tex_liquid(pal, seed),
    "quartz": lambda pal, seed: SB.tex_quartz(pal, seed),
    "copper": lambda pal, seed: SB.tex_copper(pal, seed),
    "cast_iron": lambda pal, seed: tex_cast_iron(pal, seed),
    "ceramic": lambda pal, seed: tex_ceramic(pal, seed),
    "screen": lambda pal, seed: tex_screen(pal, seed),
    "dial": lambda pal, seed: tex_dial(pal, seed),
    "vent": lambda pal, seed: tex_vent(pal, seed),
    "indicator": lambda pal, seed: tex_indicator(pal, seed),
    "gasket": lambda pal, seed: tex_gasket(pal, seed),
    "belt": lambda pal, seed: tex_belt(pal, seed),
    "stripe": lambda pal, seed: tex_stripe(pal, seed),
}

OUT = os.path.join(ROOT, "预览", "第四代-材质库-B-20261224")
TEXDIR = os.path.join(OUT, "_tex")

CSS = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px}
.card .top{display:flex;align-items:baseline;gap:8px;margin-bottom:6px}
.card .top b{font-size:15px}
.card .top code{font-size:11px;color:var(--dim)}
.card .top .cat{margin-left:auto;font-size:11px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:0 8px}
.card img.single{width:100%;max-width:160px;display:block;margin:0 auto;image-rendering:pixelated;border-radius:4px}
.card .tile{height:84px;margin:6px auto 0;border-radius:4px;border:1px solid var(--line);background-repeat:repeat;background-size:32px 32px}
.card .desc{font-size:12px;color:var(--dim);margin-top:6px}
.card .st{font-size:11px;color:var(--dim);margin-top:3px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
.swatches{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.sw{font-size:11px;padding:2px 8px;border-radius:4px;border:1px solid var(--line);background:#14171c}
"""


def main():
    os.makedirs(TEXDIR, exist_ok=True)
    data = []
    imgs = []
    for i, (key, zh, cat, desc, draw_key, pal) in enumerate(MATERIALS_B):
        seed = 100 + i * 13
        px = DRAW[draw_key](pal, seed)
        im = SB.img_of(px)
        im.save(os.path.join(TEXDIR, key + ".png"))
        m = SB.metrics(im)
        imgs.append((key, zh, cat, desc, im, m))
        data.append({
            "key": key, "zh": zh, "cat": cat, "desc": desc, "draw": draw_key,
            "palette": {k: "#%02x%02x%02x" % v for k, v in pal.items()},
            "metrics": m, "file": "assets/unit_operations/textures/block/v4_%s.png" % key,
        })
        print("%-14s %-10s std=%4.1f rng=%3.0f uniq=%3d" % (key, cat, m["std"], m["range"], m["uniq"]))

    # ── JSON（给下一步部件/模型生成器消费）──
    json.dump({"direction": "B", "name": "1970s 搪瓷", "generated": "2026-12-24",
               "materials": data},
              open(os.path.join(OUT, "_materials_b.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # ── HTML ──
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · B 材质库（1970s 搪瓷）</title><style>%s</style></head><body>" % CSS)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代（新开一系）· 基础材质库 · 方向 B（1970s 搪瓷）</h1>"
               "<div class='sub'>2026-12-24 · 只读预览（未动 src / 未构建） · %d 张 16×16 手绘像素画 · "
               "每张 8× 放大 + 2×2 平铺 · 源图在 _tex/ · 机读表 _materials_b.json</div></div></header>"
               % len(imgs))
    out.append("<div class='wrap'>")
    out.append("<h2>一、方向口径（已拍板 = B）</h2><div class='principles'>"
               "<div class='pr'><b>底层逻辑不变</b>：机械动力 + 1970s 工业风。暖调：奶油/米灰、焦橙/烧橙（不是荧光橙）、炭黑、军绿灰。</div>"
               "<div class='pr'><b>像素画基线</b>：16×16，每种材质 4–6 阶明暗 + 1px 深描边 + 1–2px 高光 + 成簇颗粒；"
               "亮部夹到 ≤238，不做纯白描边。</div>"
               "<div class='pr'><b>配色锚点</b>：暖炭 #26231F · 米灰 #A8A292 · 烧橙 #C4602A / #96481E · 军绿灰 #656965 · 黄铜 #B8863A。</div>"
               "</div>")
    out.append("<h2>二、整套材质（%d 张）</h2><div class='grid'>" % len(imgs))
    for key, zh, cat, desc, im, m in imgs:
        b = SB.b64png(SB.up(im))
        out.append("<div class='card'><div class='top'><b>%s</b><code>v4_%s</code><span class='cat'>%s</span></div>"
                   "<img class='single' src='data:image/png;base64,%s'>"
                   "<div class='tile' style='background-image:url(data:image/png;base64,%s)'></div>"
                   "<div class='desc'>%s</div><div class='st'>lumStd %.1f · range %.0f · 唯一色 %d</div></div>"
                   % (zh, key, cat, b, SB.b64png(im), desc, m["std"], m["range"], m["uniq"]))
    out.append("</div>")
    out.append("<h2>三、下一步</h2><div class='principles'>"
               "<div class='pr'><b>第二步（本页）</b>：B 方向整套基础材质 → 完成。</div>"
               "<div class='pr'><b>第三步</b>：通用件瘦身重做模型（18–24 件，带内凹/压边/贴图集 UV 分区），全部用本套材质。</div>"
               "<div class='pr'><b>第四步</b>：23 核心 + 23 中控台独立模型（把「一台一形」的签名放回来）。</div>"
               "<div class='pr'><b>第五步</b>：逐台机器按新宗重排 + 审计 + 实机。</div>"
               "</div></div></body></html>")
    html = "\n".join(out)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote html", len(html))

    # ── PNG 一页板 ──
    cols = 5
    cell = 150
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell + 16, rows * (cell + 26) + 16), (16, 18, 22))
    d = ImageDraw.Draw(sheet)
    for i, (key, zh, cat, desc, im, m) in enumerate(imgs):
        x = 8 + (i % cols) * cell
        y = 8 + (i // cols) * (cell + 26)
        sheet.paste(SB.up(im, 8).resize((cell - 16, cell - 16), Image.NEAREST), (x + 8, y))
        d.text((x + 8, y + cell - 12), "%s  %s" % (key, cat), fill=(217, 164, 65))
    sheet.save(os.path.join(OUT, "_board.png"))
    print("wrote board", sheet.size)


if __name__ == "__main__":
    main()
