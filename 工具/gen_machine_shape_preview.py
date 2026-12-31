# -*- coding: utf-8 -*-
"""通用件（g01..g36）材质效果预览 —— 渲染真实 block 模型 + 新材质。

数据源（都已经落盘）：
  src/main/resources/assets/unit_operations/models/block/machine_gXX_<palette>.json
  src/main/resources/assets/unit_operations/textures/block/machine_gXX_<palette>_<key>.png

产物：预览/通用件材质-20261126/index.html（单文件、base64、0 外链）
      + 36 张 clean 缩略图 + 6 张三 palette 对照。

跑法：python 工具/gen_machine_shape_preview.py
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

import machine_render as R  # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")
OUT = os.path.join(ROOT, "预览", "通用件材质-20261126")
PALETTES = ("neutral", "clean", "steel")


def load_shapes():
    s = open(PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    d, _ = json.JSONDecoder().raw_decode(s[i:])
    return d["generic"]["shapes"]


def render_shape(shape_id, palette, W=300):
    model_path = os.path.join(ASSETS, "models", "block",
                              "machine_%s_%s.json" % (shape_id, palette))
    if not os.path.exists(model_path):
        return None
    model = json.load(open(model_path, encoding="utf-8"))
    # texture key -> index / image
    keys = []
    textures = []
    for name, path in model["textures"].items():
        if name == "particle":
            continue
        keys.append(name)
        png = os.path.join(ASSETS, "textures", "block",
                           "machine_%s_%s_%s.png" % (shape_id, palette, name))
        textures.append(R.to_tex(Image.open(png)))
    idx = {k: i for i, k in enumerate(keys)}
    elements = []
    for e in model["elements"]:
        faces = {}
        for face, spec in e["faces"].items():
            key = spec["texture"].lstrip("#")
            faces[face] = {"uv": (0.0, 0.0, 16.0, 16.0),
                           "texture": idx[key], "rotation": 0}
        elements.append({"frm": e["from"], "to": e["to"], "faces": faces})
    tris = R.model_tris(elements)
    return R.render(textures, tris, W=W, ss=2, az=225.0, el=34.0,
                    bg=(28, 30, 34), center=(8.0, 8.0, 8.0),
                    fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0), margin=0.90)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    shapes = load_shapes()
    os.makedirs(OUT, exist_ok=True)
    thumbs = {}
    for sh in shapes:
        sid = sh["id"]
        im = render_shape(sid, "clean", 300)
        if im is None:
            print("skip", sid)
            continue
        im.save(os.path.join(OUT, "%s_clean.png" % sid))
        thumbs[sid] = im
    # 三 palette 对照（取 6 件有代表性的）
    compare_ids = ["g01", "g03", "g05", "g17", "g22", "g33"]
    compare = {}
    for sid in compare_ids:
        row = []
        for p in PALETTES:
            im = render_shape(sid, p, 260)
            if im is not None:
                row.append((p, im))
        compare[sid] = row
    # 单页
    cards = []
    for sh in shapes:
        sid = sh["id"]
        if sid not in thumbs:
            continue
        cards.append(
            '<figure class="card"><img src="data:image/png;base64,%s" alt="%s">'
            '<figcaption><b>%s</b> %s<span>%s</span></figcaption></figure>'
            % (b64(thumbs[sid]), sid, sid.upper(), sh["name"], sh["role"]))
    cmp_html = []
    for sid in compare_ids:
        cells = "".join(
            '<div class="cmpcell"><img src="data:image/png;base64,%s"><span>%s</span></div>'
            % (b64(im), p) for p, im in compare[sid])
        cmp_html.append('<div class="cmprow"><h3>%s</h3>%s</div>' % (sid, cells))
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>通用件材质 — 2026-11-26</title>
<style>
:root{--bg:#141518;--panel:#1d1f24;--line:#30343c;--tx:#e8eaee;--dim:#9aa3b0;--acc:#d9a441}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.5 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:28px 32px 12px;border-bottom:1px solid var(--line)}
h1{margin:0 0 6px;font-size:24px;letter-spacing:.5px}
p{margin:4px 0;color:var(--dim);max-width:1100px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));
gap:14px;padding:22px 32px 36px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;
padding:10px;margin:0;display:flex;flex-direction:column;gap:8px}
.card img{width:100%;aspect-ratio:1;image-rendering:auto;border-radius:6px;
background:#202228}
figcaption{font-size:13px}.card span{display:block;color:var(--dim);font-size:12px}
.cmps{padding:0 32px 40px}.cmprow{margin:18px 0 0}
.cmprow h3{margin:0 0 8px;font-size:15px;color:var(--acc)}
.cmpcell{display:inline-block;text-align:center;margin-right:10px}
.cmpcell img{width:150px;border-radius:8px;background:#202228}
.cmpcell span{display:block;color:var(--dim);font-size:12px}
code{color:var(--acc)}
</style>
<header>
<h1>通用件材质 · 2026-11-26</h1>
<p>36 件通用形状按材质语义重绘：金属拉丝 / 白漆 / 黄铜 / 玻璃 / 耐火砖 / 石墨 /
橡胶垫 / 屏幕 / 液面 / 格栅 / 表盘 / 端口。生成器 <code>工具/gen_machine_shapes.py --tex-only</code>
是唯一写口；三个 palette（neutral / clean / steel）只做去饱和 / 冷灰重映射，不丢细节。</p>
<p>下图是从真实 block 模型 + 新材质直接渲染的 clean 版；页面底部是 6 件代表性的
neutral / clean / steel 对照。</p>
</header>
<main class="grid">{{CARDS}}</main>
<section class="cmps"><h3 style="color:#e8eaee;font-size:18px">三个 palette 对照</h3>{{CMP}}</section>
</html>"""
    html = html.replace("{{CARDS}}", "".join(cards)).replace("{{CMP}}", "".join(cmp_html))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", os.path.join(OUT, "index.html"), len(html), "bytes;",
          len(thumbs), "thumbs")


if __name__ == "__main__":
    main()
