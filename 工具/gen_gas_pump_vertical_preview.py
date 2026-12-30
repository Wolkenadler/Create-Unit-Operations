# -*- coding: utf-8 -*-
"""
gen_gas_pump_vertical_preview.py -- 「气泵能竖着放」的并排对照预览（离线，只读 src 资产）。

为什么单独一份、而不是并回 gen_gas_pump.py：
  它渲的是 **src 里出货的那三份模型**（gas_pump_body[_vert] / gas_pump_wheel[_vert] /
  gas_pump_drive），**不是**预览树里的 pump_c/pump_r —— 这样「玩家装进游戏看到的东西」
  与这张图**同一份字节**（判据 check_gas_pump_arrow.py 另有一份像素级证）。

产物（预览/气体泵/）：
  竖直与水平对照.png      —— 横 / 竖 并排（机身 + 传动座 + 手轮）
  竖直-四朝向.png          —— 竖形态 facing=north/east/south/west（传动座绕一圈）
  单张 _v_horiz.png / _v_vert.png / _v_vert_e|s|w.png

用法（工程根目录）：python 工具/gen_gas_pump_vertical_preview.py
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np                                            # noqa: E402
from PIL import Image, ImageDraw                              # noqa: E402
import pool_render as PR                                      # noqa: E402
import pump_lib as P                                          # noqa: E402
import gen_pools as GP                                        # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODELS = os.path.join(ASSETS, "models", "block")
OUT = os.path.join(ROOT, "预览", "气体泵")
BG = (26, 24, 22)


def load_model(name):
    """读一份 MC 模型 → 渲染器要的 element 形态（frm/to + (uv, tex, rot)）。"""
    with open(os.path.join(MODELS, name + ".json"), encoding="utf-8") as fh:
        m = json.load(fh)
    els = []
    for e in m["elements"]:
        faces = {}
        for f, spec in e["faces"].items():
            faces[f] = (list(spec["uv"]), 0, int(spec.get("rotation", 0)))
        els.append({"name": e.get("name"), "frm": list(e["from"]), "to": list(e["to"]),
                    "faces": faces, "visible": faces})
    return els


def atlas():
    im = Image.open(os.path.join(ASSETS, "textures", "block", "gas_pump.png")).convert("RGBA")
    return np.asarray(im, dtype=np.float32)


def bbox(els):
    xs = [v for e in els for v in (e["frm"][0], e["to"][0])]
    ys = [v for e in els for v in (e["frm"][1], e["to"][1])]
    zs = [v for e in els for v in (e["frm"][2], e["to"][2])]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def trim(im, bg=(24, 22, 20), pad=12):
    a = np.asarray(im.convert("RGB")).astype(int)
    mask = np.any(np.abs(a - np.array(bg)) > 6, axis=2)
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return im
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(im.width, int(xs.max()) + pad + 1)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(im.height, int(ys.max()) + pad + 1)
    return im.crop((x0, y0, x1, y1))


def render(els, tex, W=480, az=228.0, el=32.0, fit=None):
    tris = PR.model_tris(els, tex_default=0)
    bb = fit or bbox(els)
    c = ((bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, (bb[2] + bb[5]) / 2)
    return trim(PR.render([tex], tris, W=W, ss=3, az=az, el=el, center=c, fit=bb,
                          margin=0.94))


def rot_y(els, turns):
    out = els
    for _ in range(turns % 4):
        out = P.rot_y(out, "R2")
    return out


def caption(d, xy, text, col=(240, 234, 224, 255), size=16):
    d.text(xy, text, fill=col, font=GP.get_font(size))


def sheet(rows, labels, title, path):
    PAD, CAPH = 14, 34
    row_h = max(im.height for r in rows for im in r)
    W = PAD + sum(im.width + PAD for im in rows[0])
    H = PAD + CAPH + len(rows) * (row_h + 26 + PAD)
    im = Image.new("RGBA", (W, H), (0x1A, 0x18, 0x16, 255))
    d = ImageDraw.Draw(im)
    caption(d, (PAD, PAD), title, size=20)
    y = PAD + CAPH
    for row, lab in zip(rows, labels):
        x = PAD
        for one in row:
            im.alpha_composite(one.convert("RGBA"), (x, y))
            x += one.width + PAD
        caption(d, (PAD + 2, y + row_h + 6), lab, col=(190, 182, 172, 255), size=14)
        y += row_h + 26 + PAD
    im.save(path)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    tex = atlas()
    body, bv = load_model("gas_pump_body"), load_model("gas_pump_body_vert")
    drive = load_model("gas_pump_drive")
    wheel, wv = load_model("gas_pump_wheel"), load_model("gas_pump_wheel_vert")

    horiz = body + drive + wheel
    vert = bv + drive + wv

    h = render(horiz, tex, W=560, az=222.0, el=42.0)
    v = render(vert, tex, W=560, az=222.0, el=42.0)
    h.save(os.path.join(OUT, "_v_horiz.png"))
    v.save(os.path.join(OUT, "_v_vert.png"))
    sheet([[h, v]], ["横放（老形态：气缸水平）", "竖放（axis_along_first=true：气缸竖直 · 下进上出）"],
          "往复气泵 · 竖起来（同一相机、同一份出货模型）",
          os.path.join(OUT, "竖直与水平对照.png"))

    cols, labs = [], []
    for name, turns in (("north", 0), ("east", 1), ("south", 2), ("west", 3)):
        els = rot_y(vert, turns)
        one = render(els, tex, W=330, az=228.0, el=20.0)
        one.save(os.path.join(OUT, "_v_vert_%s.png" % name))
        cols.append(one)
        labs.append("facing=%s" % name)
    sheet([cols], [" · ".join(labs) + "（顶面恒是出气口 · 传动座 + 手轮随 facing 绕竖轴一起转）"],
          "竖形态 · 四个朝向（facing 一转，传动座换面、气缸恒竖）",
          os.path.join(OUT, "竖直-四朝向.png"))
    print("wrote %s" % OUT)


if __name__ == "__main__":
    main()
