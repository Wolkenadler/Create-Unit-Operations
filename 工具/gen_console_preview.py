# -*- coding: utf-8 -*-
"""中控台（完整 16×16×16 方块）外观预览。

2026-11-26：用户要一块完整方块的新控制台，替换旧的拼盒控制器。
本脚本只生成预览，不写 mod 资源。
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
import machine_render as R  # noqa: E402

OUT = os.path.join(ROOT, "预览", "中控台-20261126")


def px(im, x, y, c):
    im.putpixel((x, y), c + (255,))


def _h(*parts):
    raw = "|".join(str(p) for p in parts).encode()
    n = 2166136261
    for b in raw:
        n = ((n ^ b) * 16777619) & 0xFFFFFFFF
    return n


def _clamp(v):
    return max(0, min(255, int(round(v))))


def _mul(c, f):
    return (_clamp(c[0] * f), _clamp(c[1] * f), _clamp(c[2] * f))


def _bevel(im, top=1.10, left=1.05, bottom=0.80, right=0.88):
    for x in range(16):
        px(im, x, 0, _mul(im.getpixel((x, 0))[:3], top))
        px(im, x, 15, _mul(im.getpixel((x, 15))[:3], bottom))
    for y in range(16):
        px(im, 0, y, _mul(im.getpixel((0, y))[:3], left))
        px(im, 15, y, _mul(im.getpixel((15, y))[:3], right))


def _metal(im, base, seed):
    for y in range(16):
        for x in range(16):
            f = 1.0 + (_h(seed, x // 5, y // 2) % 7 - 3) * 0.010
            px(im, x, y, _mul(base, f))


PALETTES = {
    # 与通用件同一套 neutral / clean / steel；屏幕始终深色。
    "neutral": dict(base=(64, 70, 76), frame=(111, 117, 125),
                    dark=(27, 31, 35), seam=(46, 51, 57),
                    accent=(200, 146, 74), screw=(150, 156, 164)),
    "clean": dict(base=(198, 204, 210), frame=(148, 156, 164),
                  dark=(70, 76, 84), seam=(168, 175, 182),
                  accent=(200, 146, 74), screw=(120, 128, 136)),
    "steel": dict(base=(46, 51, 57), frame=(96, 104, 112),
                  dark=(20, 24, 28), seam=(38, 43, 48),
                  accent=(188, 128, 64), screw=(132, 140, 148)),
}


def _screw(im, x, y, p):
    px(im, x, y, p["screw"])
    if x + 1 < 16:
        px(im, x + 1, y, _mul(p["screw"], 0.65))


def base_panel(im, p, seed=0):
    # 整面拉丝金属 + 倒角 + 四角铆钉；不再画十字缝。
    _metal(im, p["base"], seed)
    for x in range(16):
        px(im, x, 0, p["frame"])
        px(im, x, 15, p["dark"])
    for y in range(16):
        px(im, 0, y, p["frame"])
        px(im, 15, y, p["dark"])
    for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
        _screw(im, x, y, p)
    _bevel(im)


def front(p):
    im = Image.new("RGBA", (16, 16))
    base_panel(im, p, seed=11)
    # 屏幕凹槽：外圈深色，内屏近黑 + 扫描线
    for y in range(2, 10):
        for x in range(2, 14):
            px(im, x, y, p["dark"])
    for y in range(3, 9):
        for x in range(3, 13):
            px(im, x, y, (13, 17, 21))
    for y in range(4, 9, 2):
        for x in range(3, 13):
            px(im, x, y, (22, 28, 33))
    # 屏幕内容：两条状态条 + 一段折线
    for x in range(4, 8):
        px(im, x, 4, (53, 196, 106))
    for x in range(4, 7):
        px(im, x, 6, (63, 127, 217))
    wave = (0, -1, 0, 1, 0, -1, 0, 1, 0, -1)
    for i, x in enumerate(range(3, 13)):
        y = 7 + wave[i]
        px(im, x, y, (120, 132, 142))
        if 0 <= y + 1 < 16:
            px(im, x, y + 1, (58, 65, 72))
    # 黄铜压边 + 按钮凹槽
    for x in range(2, 14):
        px(im, x, 10, p["accent"])
    for x in range(2, 14):
        px(im, x, 11, p["dark"])
    for x in range(3, 13):
        px(im, x, 12, _mul(p["dark"], 0.85))
    for (x, c) in ((4, (53, 196, 106)), (6, (224, 178, 60)), (8, (217, 75, 75))):
        px(im, x, 12, c)
        px(im, x + 1, 12, _mul(c, 0.75))
    # 下方散热缝
    for x in range(3, 13, 2):
        px(im, x, 14, p["dark"])
    return im


def side(p):
    im = Image.new("RGBA", (16, 16))
    base_panel(im, p, seed=23)
    # 竖向散热片，间隔亮边
    for x in range(3, 14, 3):
        for y in range(3, 13):
            px(im, x, y, p["dark"])
        for y in range(3, 13):
            px(im, x + 1, y, p["frame"])
    # 黄铜横带 + 小警示牌
    for x in range(2, 14):
        px(im, x, 12, p["accent"])
    for x in range(3, 6):
        px(im, x, 2, p["accent"])
    return im


def top(p):
    im = Image.new("RGBA", (16, 16))
    base_panel(im, p, seed=37)
    # 顶部格栅：横条 + 一侧竖缝
    for y in range(3, 10, 2):
        for x in range(3, 13):
            px(im, x, y, p["dark"])
            px(im, x, y + 1, p["frame"])
    for x in range(10, 13):
        for y in range(3, 10):
            px(im, x, y, p["seam"])
    for x in range(2, 14):
        px(im, x, 11, p["accent"])
    return im


def b64(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode("ascii")


def render_cube(front_im, side_im, top_im, az=225.0, el=30.0, W=640):
    # 一个 16×16×16 立方体；六个面：front=south, side=east/west, top=up
    texs = []
    idx = {}
    for key, im in (("front", front_im), ("side", side_im), ("top", top_im)):
        idx[key] = len(texs)
        texs.append(R.to_tex(im))
    faces = {
        "south": idx["front"], "north": idx["side"],
        "east": idx["side"], "west": idx["side"],
        "up": idx["top"], "down": idx["side"],
    }
    faces_spec = {f: {"uv": (0.0, 0.0, 16.0, 16.0), "texture": t, "rotation": 0}
                  for f, t in faces.items()}
    tris = R.model_tris([{"frm": [0, 0, 0], "to": [16, 16, 16],
                           "faces": faces_spec}])
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(26, 28, 32),
                    center=(8.0, 8.0, 8.0), fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0),
                    margin=0.90)


def main():
    os.makedirs(OUT, exist_ok=True)
    cards = []
    sheet = Image.new("RGBA", (3 * 16 * 18 + 20, 3 * 16 * 18 + 20),
                      (26, 28, 32, 255))
    for row, (name, p) in enumerate(PALETTES.items()):
        f, sd, t = front(p), side(p), top(p)
        for face, im in (("front", f), ("side", sd), ("top", t)):
            im.save(os.path.join(OUT, "console_%s_%s.png" % (name, face)))
        # 20× 贴图 sheet（每行一个 palette：front / side / top）
        for col, im in enumerate((f, sd, t)):
            sheet.paste(im.resize((16 * 18, 16 * 18), Image.NEAREST),
                        (col * (16 * 18 + 10), row * (16 * 18 + 10)))
        v3 = render_cube(f, sd, t, 45.0, 30.0, 460)
        vf = render_cube(f, sd, t, 90.0, 8.0, 460)
        v3.save(os.path.join(OUT, "view_%s_3q.png" % name))
        vf.save(os.path.join(OUT, "view_%s_front.png" % name))
        use = {"neutral": "未成型 / 创造栏默认",
               "clean": "洁净工位（检测/显影/蚀刻…）",
               "steel": "重工业（炉/池/电弧…）"}[name]
        cards.append("""
        <section class="pal">
          <h2>%s</h2><p class="use">%s</p>
          <img class="hero" src="data:image/png;base64,%s">
          <img class="front" src="data:image/png;base64,%s">
        </section>""" % (name.upper(), use, b64(v3), b64(vf)))
    sheet.save(os.path.join(OUT, "palettes-x18.png"))
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>中控台外观 · 三色</title>
<style>
:root{--bg:#141518;--panel:#1d1f24;--line:#30343c;--tx:#e8eaee;--dim:#9aa3b0;--acc:#d9a441}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:30px 36px 12px;border-bottom:1px solid var(--line)}
h1{margin:0 0 8px;font-size:24px}p{margin:5px 0;color:var(--dim);max-width:1100px}
main{padding:22px 36px 48px}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.pal{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}
.pal h2{font-size:17px;margin:0 0 2px;color:var(--acc)}
.pal .use{font-size:12px;color:var(--dim);margin:0 0 10px}
.pal img{width:100%;border-radius:8px;background:#1a1c20;display:block}
.pal img.front{margin-top:8px}
.sheet{margin-top:20px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}
.sheet img{width:100%;image-rendering:pixelated;border-radius:8px}
.note{margin-top:18px;border:1px solid var(--line);border-radius:10px;padding:14px 16px;
background:var(--panel);color:var(--dim)}
code{color:var(--acc)}
</style>
<header>
<h1>中控台 · 完整方块 · 三套 palette</h1>
<p>颜色不再固定深灰：中控台跟通用件一样有 <b>neutral / clean / steel</b> 三套。
成型时跟着机器变——洁净工位用 CLEAN，炉/池/电弧用 STEEL，未成型/创造栏用 NEUTRAL。</p>
<p>屏幕始终深色，机柜、散热片、黄铜压边、铆钉随 palette 变，所以不会和机器主色打架。</p>
</header>
<main>
<div class="grid">{{CARDS}}</div>
<div class="sheet"><b>三套 palette × 三面 16×16（18×）</b><br>
<img src="data:image/png;base64,{{SHEET}}"></div>
<div class="note">
实装时：一块通用 <code>中控台</code> 方块 + <code>machine</code> 属性选机器 +
<b>palette</b> 属性选 neutral/clean/steel；蓝图设置 machine，成型时刷 palette。
23 个工艺核心保留；旧拼盒控制器从创造栏退场。
</div>
</main></html>"""
    html = html.replace("{{CARDS}}", "".join(cards)).replace("{{SHEET}}", b64(sheet))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
    print("wrote", os.path.join(OUT, "index.html"))


if __name__ == "__main__":
    main()
