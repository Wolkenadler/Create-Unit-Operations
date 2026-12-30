# -*- coding: utf-8 -*-
"""
工具/gen_pool3d.py —— 《机械动力：工法》化学反应池 / 电解池 · 真·池子建模总入口

产物（全部落在 工具/ 与 预览/池子3d/，**不碰 src/、不注册、不构建**）
  工具/bbmodel/chemistry/chemistry_pool.bbmodel      <- Blockbench 工程文件（贴图 base64 内嵌）
  工具/bbmodel/electrolysis/electrolysis_pool.bbmodel
  工具/bbmodel/*/chemistry_pool.png / electrolysis_pool.png      图集（64x64）
  预览/池子3d/_贴图_*.png            图集放大图
  预览/池子3d/_分区调试_*.png         分区调试图（半透明色块叠在成品上）
  预览/池子3d/S1..S5 各 2 视角渲染    真 3D（正交 + z-buffer）
  预览/池子3d/_对照_Create工作盆.png   与 Create 原版并排
  预览/池子3d/mc/unit_operations/...  MC 侧 block.json + blockstates + 贴图（本轮不注册）
  预览/池子3d/index.html              汇总

用法：cd 工具 && python gen_pool3d.py
"""

import os
import sys
import json
import zipfile
import base64
import io

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pool_lib as PL
import pool_render as PR
from PIL import Image, ImageDraw


def GP_font(size=15):
    return PL.GP.get_font(size)

OUT = os.path.join(ROOT, "预览", "池子3d")
BB = os.path.join(ROOT, "工具", "bbmodel")
JAR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")
MC = os.path.join(OUT, "mc", "unit_operations")

STYLES = [("S1", "1970s 主导：奶油机身 + 暖炭面板"),
          ("S2", "Create 主导：冷灰机身，1970s 只做点缀"),
          ("S3", "冷暖对分：上奶油 / 下暖炭"),
          ("S4", "橄榄绿面板 + 芥末黄第二点缀"),
          ("S5", "橙色面积放大（对照实验）")]
KINDS = [("chem", "chemistry_pool", "化学反应池"),
         ("elec", "electrolysis_pool", "电解池")]
PRIMARY = "S1"          # .bbmodel / MC 侧交付用这一档风格

VIEWS = [("斜视32", 210.0, 32.0), ("俯视58", 210.0, 58.0)]


# ----------------------------------------------------------------- 对照
def load_ref_basin():
    """从 Create jar 里取 basin_canal.bbmodel（Blockbench 亲手存的），
    只留盆体那 5 件，剔面后当渲染对照组。"""
    with zipfile.ZipFile(JAR) as z:
        raw = z.read("assets/create/models/block/basin/basin_canal.bbmodel")
    d = json.loads(raw.decode("utf-8"))
    used = []
    for e in d["elements"]:
        f, t = e["from"], e["to"]
        if min(f[1], t[1]) < 0:          # 负 y 的那一组是重复盆体，丢掉
            continue
        if e["name"] == "cube":          # 水渠那组丢掉，只留盆
            continue
        used.append({"name": e["name"], "frm": tuple(f), "to": tuple(t),
                     "faces": {k: (v["uv"], int(v["texture"] or 0), int(v.get("rotation", 0)))
                               for k, v in e["faces"].items()}})
    texs = []
    for t in d["textures"]:
        src = t["source"].split(",", 1)[1]
        im = Image.open(io.BytesIO(base64.b64decode(src))).convert("RGBA")
        texs.append(PR.to_tex(im))
    PL.resolve_faces(used)
    return used, texs, d


# ----------------------------------------------------------------- 主
def main():
    os.makedirs(OUT, exist_ok=True)
    data = {"generator": "工具/gen_pool3d.py", "styles": [s[0] for s in STYLES],
            "pools": [], "renders": []}

    # ---- 对照：Create 工作盆
    ref_els, ref_texs, ref_raw = load_ref_basin()
    ref_tris = PR.model_tris(ref_els)
    for vn, az, el in VIEWS:
        im = PR.render(ref_texs, ref_tris, az=az, el=el)
        im.save(os.path.join(OUT, "_对照_Create盆_%s.png" % vn))
    print("对照 Create 盆：%d 件，%d 三角" % (len(ref_els), len(ref_tris)))

    render_index = []      # (标签, 文件名, 分组)

    for kind, fname, cn in KINDS:
        els, groups = PL.assemble(kind)
        ntri = len(PR.model_tris(els))
        print("== %s  %d 件 / %d 三角 / 面 %d"
              % (cn, len(els), ntri, sum(len(e["visible"]) for e in els)))
        pool = {"kind": kind, "name": fname, "cn": cn, "elements": len(els),
                "tris": ntri, "faces": sum(len(e["visible"]) for e in els),
                "groups": [g for g, _ in [(g, c) for g, c, _ in groups]],
                "styles": []}
        pack = {"vertex": [], "normal": [], "uv": [], "texture": []}

        for skey, snote in STYLES:
            atlas, used, s = PL.build_atlas(kind, skey)
            m = PL.metrics(atlas, used)
            pool["styles"].append(dict(style=skey, note=snote, metrics=m))
            tex = [PR.to_tex(atlas)]
            tris = PR.model_tris(els)
            for vn, az, el in VIEWS:
                im = PR.render(tex, tris, az=az, el=el)
                fn = "%s_%s_%s.png" % (fname, skey, vn)
                im.save(os.path.join(OUT, fn))
                render_index.append((cn, skey, vn, fn))
            print("   %s iso=%.4f 用色=%d 暗占比=%.3f" % (skey, m["iso"], m["unique"], m["dark"]))
            if skey == PRIMARY:
                primary_atlas, primary_used = atlas, used

        # ---- 分区调试图 + 图集放大图
        dbg = PL.debug_map(primary_atlas, primary_used,
                           "%s %s  —— 64x64 图集 与 tile 分区" % (cn, PRIMARY))
        dbg.save(os.path.join(OUT, "_分区调试_%s.png" % fname))
        primary_atlas.resize((PL.ATLAS * 8, PL.ATLAS * 8), Image.NEAREST).save(
            os.path.join(OUT, "_贴图_%s.png" % fname))

        # ---- .bbmodel（贴图 base64 内嵌）
        png = PL.png_bytes(primary_atlas)
        bb = PL.build_bbmodel(els, groups, fname + ".png", png)
        bdir = os.path.join(BB, "chemistry" if kind == "chem" else "electrolysis")
        os.makedirs(bdir, exist_ok=True)
        with open(os.path.join(bdir, fname + ".bbmodel"), "w", encoding="utf-8", newline="\n") as fp:
            json.dump(bb, fp, ensure_ascii=False, indent=1)
        with open(os.path.join(bdir, fname + ".png"), "wb") as fp:
            fp.write(png)

        # ---- MC 侧
        ref = "unit_operations:block/" + fname
        mc_model = PL.build_mc_model(els, groups, ref)
        with open(os.path.join(MC, "models", "block", fname + ".json"), "w",
                  encoding="utf-8", newline="\n") as fp:
            json.dump(mc_model, fp, ensure_ascii=False, indent=2)
        with open(os.path.join(MC, "blockstates", fname + ".json"), "w",
                  encoding="utf-8", newline="\n") as fp:
            json.dump(PL.build_blockstate(ref), fp, ensure_ascii=False, indent=2)
        with open(os.path.join(MC, "textures", "block", fname + ".png"), "wb") as fp:
            fp.write(png)

        data["pools"].append(pool)

    # ---- 并排对照大图（总纲 §六 的验收判据）
    f = GP_font()
    for vn, _, _ in VIEWS:
        row = [("_对照_Create盆_%s.png" % vn, "Create 工作盆（原版）"),
               ("chemistry_pool_S1_%s.png" % vn, "化学反应池 S1"),
               ("electrolysis_pool_S1_%s.png" % vn, "电解池 S1")]
        sheet = Image.new("RGBA", (3 * 512 + 4 * 14, 512 + 52), (0x1A, 0x18, 0x16, 255))
        d = ImageDraw.Draw(sheet)
        for i, (fn, cap) in enumerate(row):
            p = os.path.join(OUT, fn)
            if os.path.exists(p):
                sheet.alpha_composite(Image.open(p).convert("RGBA"), (14 + i * (512 + 14), 14))
            d.text((14 + i * (512 + 14) + 4, 512 + 24), cap, fill=(235, 230, 220, 255), font=f)
        sheet.save(os.path.join(OUT, "_对照_并排_%s.png" % vn))
    data["renders"] = [dict(pool=p, style=s, view=v, file=f) for p, s, v, f in render_index]
    with open(os.path.join(OUT, "_数据.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=1)

    write_html(render_index)
    print("\n产物 -> 预览/池子3d/ 与 工具/bbmodel/")
    return data


# ----------------------------------------------------------------- HTML
def write_html(render_index):
    def b64(path):
        with open(path, "rb") as fp:
            return base64.b64encode(fp.read()).decode("ascii")

    def img(path, cap, cls=""):
        p = os.path.join(OUT, path)
        if not os.path.exists(p):
            return ""
        return ('<figure class="%s"><img src="data:image/png;base64,%s" alt="%s">'
                '<figcaption>%s</figcaption></figure>' % (cls, b64(p), cap, cap))

    parts = []
    parts.append("""<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>机械动力：工法 · 池子 3D</title><style>
:root{--bg:#1b1917;--fg:#e9e4da;--dim:#a49b8c;--line:#3a3631;--acc:#c4602a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:28px 32px 12px}h1{margin:0 0 6px;font-size:22px}
h2{margin:34px 32px 8px;font-size:16px;color:var(--acc);border-left:3px solid var(--acc);padding-left:10px}
p.note{margin:4px 32px 14px;color:var(--dim);max-width:1100px}
.grid{display:flex;flex-wrap:wrap;gap:14px;padding:0 32px 10px}
figure{margin:0;background:#242220;border:1px solid var(--line);border-radius:6px;padding:8px}
figure img{display:block;width:256px;height:256px;image-rendering:pixelated;background:#000;border-radius:3px}
figure.wide img{width:320px;height:320px}
figcaption{margin-top:6px;font-size:12px;color:var(--dim);text-align:center}
code{background:#2a2724;padding:1px 5px;border-radius:3px;color:#e0b48a}
.badge{display:inline-block;background:#2f2b27;border:1px solid var(--line);
border-radius:10px;padding:1px 8px;font-size:12px;color:var(--dim);margin-left:6px}
</style></head><body>
<header><h1>化学反应池 / 电解池 · 真·池子模型</h1>
<p class="note">四壁 + 池底 + 池口沿，<b>开口朝上</b>；渲染用正交投影 + z-buffer（不是画家算法近似），
所以能从斜上方看进内腔、看见池壁内侧和池底。几何做法与本机 <code>libs/create-1.21.1-6.0.10.jar</code> 里
<code>assets/create/models/block/basin/basin_canal.bbmodel</code>（Blockbench 亲手存的工程文件）一致。</p></header>""")

    parts.append('<h2>① 与 Create 工作盆并排对照<span class="badge">同一相机、同一比例</span></h2>')
    parts.append('<p class="note">左边是 Create 原版工作盆（用它的 bbmodel 真几何 + 它自己的贴图渲的），'
                 '中间化学反应池，右边电解池。看内腔、看池壁厚度、看池口沿。</p><div class="grid">')
    parts.append(img("_对照_Create盆_斜视32.png", "Create 工作盆 · 斜视32°"))
    parts.append(img("chemistry_pool_S1_斜视32.png", "化学反应池 S1 · 斜视32°"))
    parts.append(img("electrolysis_pool_S1_斜视32.png", "电解池 S1 · 斜视32°"))
    parts.append("</div><div class='grid'>")
    parts.append(img("_对照_Create盆_俯视58.png", "Create 工作盆 · 俯视58°"))
    parts.append(img("chemistry_pool_S1_俯视58.png", "化学反应池 S1 · 俯视58°"))
    parts.append(img("electrolysis_pool_S1_俯视58.png", "电解池 S1 · 俯视58°"))
    parts.append("</div>")

    for kind, fname, cn in KINDS:
        parts.append('<h2>%s · 色调变体 S1~S5<span class="badge">在真模型上换色</span></h2>'
                     % ("② " + cn if kind == "chem" else "③ " + cn))
        extra = ("化学池的分件：加料口（真·方管，从上能看穿）+ 搅拌轴接口（跨池桥架 / 轴座 / 搅拌轴 / 桨叶）。"
                 if kind == "chem" else
                 "电解池的分件：两端铜母排 + 4 只陶瓷绝缘子 + 4 个接线端子（创想附加 FE 接口）+ 1px 安全红灯。")
        parts.append('<p class="note">%s</p>' % extra)
        for skey, snote in STYLES:
            parts.append('<h3 style="margin:18px 32px 6px;font-size:14px;color:#cfc6b8">%s &nbsp;%s</h3>' % (skey, snote))
            parts.append('<div class="grid">')
            for vn, _, _ in VIEWS:
                parts.append(img("%s_%s_%s.png" % (fname, skey, vn), "%s %s · %s" % (skey, cn, vn)))
            parts.append("</div>")

    parts.append('<h2>④ 贴图图集 与 分区调试</h2>')
    parts.append('<p class="note">图集 64x64（上一轮是 32x32，只够覆盖 Create 盆那 5 个区；'
                 '新几何的 UV 分区更大，所以扩到 64x64）。1 texel = 1 模型像素。'
                 '半透明色块叠在成品上，一眼看出哪块 tile 画在哪。</p><div class="grid">')
    for kind, fname, cn in KINDS:
        parts.append(img("_分区调试_%s.png" % fname, "%s · 分区调试" % cn))
        parts.append(img("_贴图_%s.png" % fname, "%s · 图集 ×8" % cn))
    parts.append("</div>")

    parts.append("""<h2>⑤ 交付文件</h2>
<p class="note">
<code>工具/bbmodel/chemistry/chemistry_pool.bbmodel</code> ·
<code>工具/bbmodel/electrolysis/electrolysis_pool.bbmodel</code>
（Blockbench 工程文件，贴图 base64 内嵌，可直接拖进 Blockbench 打开）<br>
<code>预览/池子3d/mc/unit_operations/</code> —— MC 侧 models/block + blockstates + textures（本轮不注册、不构建）<br>
<code>工具/pool_lib.py</code>（几何 + 图集）· <code>工具/pool_render.py</code>（3D 渲染）· <code>工具/gen_pool3d.py</code>（总入口）
</p></body></html>""")

    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(parts))


if __name__ == "__main__":
    main()
