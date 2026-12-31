# -*- coding: utf-8 -*-
"""核心 / 控制器对比预览（2026-11-26）。

回答一个问题：现在一台机器是「核心 + 控制器」两个方块，
如果只保留控制器，会变成什么样？

输出：预览/核心控制器对比/index.html（单文件、base64、0 外链）
跑法：python 工具/gen_core_controller_compare.py
"""
import base64
import io
import json
import os
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import machine_render as R  # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")
OUT = os.path.join(ROOT, "预览", "核心控制器对比")

# 代表机器：核心 / 控制器都有明显外观差异
REPS = ["inspect_station", "chemistry_pool", "package_station",
        "sorting_table", "magnetic_press"]


def load_data():
    s = open(PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    d, _ = json.JSONDecoder().raw_decode(s[i:])
    rows = []
    for mid in d["order"]:
        pm = d["generic"]["perMachine"][mid]
        rows.append(dict(
            id=mid,
            name=d["machines"][mid]["name"],
            ctrl=pm["controllerPart"]["id"].split(":")[-1],
            core=pm["corePart"]["id"].split(":")[-1],
        ))
    return rows


def render_model(block_id, W=300):
    path = os.path.join(ASSETS, "models", "block", block_id + ".json")
    if not os.path.exists(path):
        return None
    model = json.load(open(path, encoding="utf-8"))
    keys, textures = [], []
    for name, ref in model["textures"].items():
        if name == "particle":
            continue
        rel = ref.split(":")[-1]
        png = os.path.join(ASSETS, "textures", rel + ".png")
        if not os.path.exists(png):
            continue
        keys.append(name)
        textures.append(R.to_tex(Image.open(png)))
    if not textures:
        return None
    idx = {k: i for i, k in enumerate(keys)}
    elements = []
    for e in model.get("elements", []):
        faces = {}
        for face, spec in e["faces"].items():
            key = spec["texture"].lstrip("#")
            if key not in idx:
                continue
            faces[face] = {"uv": (0.0, 0.0, 16.0, 16.0),
                           "texture": idx[key], "rotation": 0}
        if faces:
            elements.append({"frm": e["from"], "to": e["to"], "faces": faces})
    if not elements:
        return None
    tris = R.model_tris(elements)
    return R.render(textures, tris, W=W, ss=2, az=225.0, el=32.0,
                    bg=(28, 30, 34), center=(8.0, 8.0, 8.0),
                    fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0), margin=0.90)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def img_html(im, label, cls=""):
    if im is None:
        return '<div class="missing">没有模型</div>'
    return ('<figure class="%s"><img src="data:image/png;base64,%s">'
            '<figcaption>%s</figcaption></figure>' % (cls, b64(im), label))


def main():
    rows = load_data()
    os.makedirs(OUT, exist_ok=True)
    reps = {}
    for mid in REPS:
        row = next(r for r in rows if r["id"] == mid)
        ctrl = render_model(row["ctrl"])
        core = render_model(row["core"])
        reps[mid] = (row, ctrl, core)
        if ctrl:
            ctrl.save(os.path.join(OUT, mid + "_controller.png"))
        if core:
            core.save(os.path.join(OUT, mid + "_core.png"))

    rep_blocks = []
    for mid in REPS:
        row, ctrl, core = reps[mid]
        rep_blocks.append("""
        <h2 class="machine">%s</h2>
        <div class="three">
          <div class="col"><h3>现状：两个方块</h3>
            <div class="two">%s%s</div>
            <p>核心 = 结构必需格，没 UI；控制器 = 真正的 BE/UI。</p>
          </div>
          <div class="col"><h3>方案 A：只留控制器（原模型）</h3>
            %s
            <p>删掉核心；控制器保持现在的模型和 UI。核心的造型消失。</p>
          </div>
          <div class="col"><h3>方案 B：只留控制器（用核心模型）</h3>
            %s
            <p>删掉核心；控制器方块改用核心的模型/贴图，UI 和逻辑仍在控制器那一格。</p>
          </div>
        </div>""" % (
            row["name"],
            img_html(core, "核心：" + row["core"]),
            img_html(ctrl, "控制器：" + row["ctrl"]),
            img_html(ctrl, "控制器：" + row["ctrl"]),
            img_html(core, "控制器改用：" + row["core"]),
        ))

    table_rows = "".join(
        "<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>"
        % (r["name"], r["ctrl"], r["core"],
           "核心装饰 + 控制器 UI" if r["id"] not in ("magnetic_press",) else "磁压机 pilot")
        for r in rows)

    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>核心 / 控制器对比</title>
<style>
:root{--bg:#141518;--panel:#1d1f24;--line:#30343c;--tx:#e8eaee;--dim:#9aa3b0;--acc:#d9a441}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:28px 34px 12px;border-bottom:1px solid var(--line)}
h1{margin:0 0 8px;font-size:24px}p{margin:5px 0;color:var(--dim);max-width:1150px}
main{padding:20px 34px 50px}h2.machine{font-size:20px;color:var(--acc);margin:30px 0 12px}
.three{display:grid;grid-template-columns:1.15fr 1fr 1fr;gap:14px}
.col{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}
.col h3{font-size:15px;margin:0 0 8px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:8px}
figure{margin:0}figure img{width:100%;border-radius:8px;background:#1a1c20}
figcaption{font-size:11px;color:var(--dim);word-break:break-all}
.col p{font-size:12px;color:var(--dim);margin:8px 0 0}
.missing{padding:24px;text-align:center;color:var(--dim);border:1px dashed var(--line);border-radius:8px}
table{width:100%;border-collapse:collapse;margin-top:18px;background:var(--panel);
border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{padding:8px 12px;border-bottom:1px solid var(--line);text-align:left;font-size:13px}
th{color:var(--acc);background:#181a1f}
.note{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:var(--panel);
color:var(--dim);margin:18px 0;max-width:1150px}
.note b{color:var(--tx)}
</style>
<header>
<h1>核心 vs 控制器：现在是两个方块</h1>
<p>你的想法是「核心就是控制器，一个东西，右键有 UI」。当前实现不是这样：
<b>23 个核心</b>是新加的结构方块，没有 BE、没有 UI；<b>23 个控制器</b>才是真正带 BE、带界面的机器方块。</p>
<p>下面用 5 台代表机器对比：现状 / 方案 A（只留控制器，原模型）/ 方案 B（只留控制器，用核心模型）。</p>
</header>
<main>
{{REPS}}
<div class="note">
<b>如果只保留控制器，实际要动什么：</b>
<ul>
<li>删掉 23 个核心方块（注册 / 资源 / 创造栏 / spec 里的 CORE 格）；</li>
<li>21 张 spec 蓝图要重新生成（CORE 格改成结构件或空气）；两台竖炉的旧蓝图不受影响；</li>
<li>方案 A：控制器模型/UI 不动，改动小，核心造型消失；</li>
<li>方案 B：控制器方块改用核心模型/贴图，改动大（blockstate / 模型 / 掉落 / 语言 / 可能的 id 迁移）；</li>
<li>测试阶段没有存档包袱，两种都能做。</li>
</ul>
</div>
<h2 class="machine">23 台一览</h2>
<table><tr><th>机器</th><th>控制器</th><th>核心</th><th>当前交互</th></tr>
{{TABLE}}
</table>
</main></html>"""
    html = html.replace("{{REPS}}", "".join(rep_blocks)).replace("{{TABLE}}", table_rows)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", os.path.join(OUT, "index.html"), len(html), "bytes")


if __name__ == "__main__":
    main()
