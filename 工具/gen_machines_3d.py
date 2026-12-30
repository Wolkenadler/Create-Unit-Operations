# -*- coding: utf-8 -*-
"""机床 / 车床 —— 真·3D 预览（正交投影 + z-buffer）

渲染器用的是 `工具/pool_render.py` 的**副本**（`工具/machine_render.py`，
另一台 agent 的产物，只复制不改）。为什么要自己复制：UV 口径不同，见下。

## 🔴 本脚本与池子那套唯一的口径差别：UV

* 池子那份模型把 UV 直接写成**贴图像素**（0..60，贴图 64×64），渲染器也就按像素取样。
* 本工程**机床**那一族是 MC 标准口径：UV ∈ **0..16**（`FaceBakery.bakeVertex`
  逐字 `sprite.getU(blockFaceUV.getU(i) / 16.0F)`），贴图可以是 96×64 那种大图
  —— uv 0..16 铺满**整张 sprite**，面板表靠 uv 子矩形挑面板。
  ⇒ 送进渲染器之前必须换算：`u_px = uv * texW / 16`，`v_px = uv * texH / 16`。
  不换算的症状：96×64 的机壳贴图只取左上角 16×16 —— 整台机器糊成一块。

## 输出
`预览/机床3d/` 下的 PNG + `index.html`（贴图 base64 内嵌）。
"""

import base64
import io
import json
import math
import os
import sys
import zipfile

import numpy as np
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import machine_render as R  # noqa: E402

ROOT = os.path.dirname(HERE)
BB = os.path.join(ROOT, "工具", "bbmodel", "machines")
OUT = os.path.join(ROOT, "预览", "机床3d")
CREATE = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")
TIP = os.path.join(ROOT, "src", "main", "resources", "assets",
                   "unit_operations", "textures", "block")
os.makedirs(OUT, exist_ok=True)

CAMS = {"斜视32": dict(az=210.0, el=32.0), "俯视58": dict(az=210.0, el=58.0)}


# ═══════════════════════════════════════════════════════════════════════════
#  装载：把一份 bbmodel 变成 (textures, tris)
# ═══════════════════════════════════════════════════════════════════════════
def tex_px(path):
    im = Image.open(path).convert("RGBA")
    return im.size, R.to_tex(im)


def load_bbmodel(path, shift=(0, 0, 0)):
    """bbmodel -> (textures=[RGBA 数组], tris=[...])，UV 换算成贴图像素。"""
    doc = json.load(open(path, encoding="utf-8"))
    texs, sizes = [], []
    for t in doc["textures"]:
        raw = base64.b64decode(t["source"].split(",", 1)[1])
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        sizes.append(im.size)
        texs.append(R.to_tex(im))
    tris = []
    for e in doc["elements"]:
        frm = [e["from"][i] + shift[i] for i in range(3)]
        to = [e["to"][i] + shift[i] for i in range(3)]
        for face, spec in e["faces"].items():
            ti = spec["texture"]
            tw, th = sizes[ti]
            uv = [spec["uv"][0] * tw / 16.0, spec["uv"][1] * th / 16.0,
                  spec["uv"][2] * tw / 16.0, spec["uv"][3] * th / 16.0]
            for tri in R.model_tris([{"frm": frm, "to": to,
                                      "faces": {face: {"uv": uv, "texture": ti}}}],
                                    ):
                tris.append(tri)
    return texs, tris


def load_bbmodel_cells(path):
    """返回 {组名: (textures, tris)}，用于"逐格炸开"图。"""
    doc = json.load(open(path, encoding="utf-8"))
    texs, sizes = [], []
    for t in doc["textures"]:
        raw = base64.b64decode(t["source"].split(",", 1)[1])
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        sizes.append(im.size)
        texs.append(R.to_tex(im))
    by_uuid = {e["uuid"]: e for e in doc["elements"]}
    groups = {}
    for g in doc["outliner"]:
        els = []
        for c in g["children"]:
            if isinstance(c, dict):
                els += [by_uuid[u] for u in c["children"] if isinstance(u, str)]
            else:
                els.append(by_uuid[c])
        groups[g["name"]] = els
    return texs, sizes, groups


def tris_of(els, sizes, shift=(0, 0, 0)):
    out = []
    for e in els:
        frm = [e["from"][i] + shift[i] for i in range(3)]
        to = [e["to"][i] + shift[i] for i in range(3)]
        for face, spec in e["faces"].items():
            ti = spec["texture"]
            tw, th = sizes[ti]
            uv = [spec["uv"][0] * tw / 16.0, spec["uv"][1] * th / 16.0,
                  spec["uv"][2] * tw / 16.0, spec["uv"][3] * th / 16.0]
            out += R.model_tris([{"frm": frm, "to": to,
                                  "faces": {face: {"uv": uv, "texture": ti}}}])
    return out


def bounds_of(tris):
    pts = np.array([p for t in tris for p in t["p"]])
    return pts.min(axis=0), pts.max(axis=0)


def shift_tris(tris, d):
    return [{"p": [[p[i] + d[i] for i in range(3)] for p in t["p"]],
             "uv": t["uv"], "shade": t["shade"], "tex": t["tex"]} for t in tris]


def retag(tris, off):
    return [dict(t, tex=t["tex"] + off) for t in tris]


# ═══════════════════════════════════════════════════════════════════════════
#  Create 原生机器（对照）：Mechanical Press
# ═══════════════════════════════════════════════════════════════════════════
def load_create_press():
    z = zipfile.ZipFile(CREATE)
    pieces = ["assets/create/models/block/mechanical_press/block.json",
              "assets/create/models/block/mechanical_press/head.json"]
    texs, idx, sizes = [], {}, []

    def slot(name):
        if name in idx:
            return idx[name]
        ns, _, rest = name.partition(":")
        raw = z.read("assets/%s/textures/%s.png" % (ns or "create", rest))
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        idx[name] = len(texs)
        sizes.append(im.size)
        texs.append(R.to_tex(im))
        return idx[name]

    tris = []
    for n in pieces:
        d = json.loads(z.read(n))
        table = d["textures"]
        for e in d["elements"]:
            frm, to = e["from"], e["to"]
            for face, spec in e["faces"].items():
                t = spec["texture"]
                seen = set()
                while isinstance(t, str) and t.startswith("#"):
                    if t[1:] in seen:
                        break
                    seen.add(t[1:])
                    t = table.get(t[1:])
                ti = slot(t)
                tw, th = sizes[ti]
                uvr = spec.get("uv", [0, 0, 16, 16])
                uv = [uvr[0] * tw / 16.0, uvr[1] * th / 16.0,
                      uvr[2] * tw / 16.0, uvr[3] * th / 16.0]
                tris += R.model_tris([{
                    "frm": frm, "to": to,
                    "faces": {face: {"uv": uv, "texture": ti,
                                     "rotation": spec.get("rotation", 0)}}}])
    return texs, tris


# ═══════════════════════════════════════════════════════════════════════════
#  渲染
# ═══════════════════════════════════════════════════════════════════════════
def render(texs, tris, cam, fit_box, W=640, ss=2, bg=(24, 22, 20), margin=0.88):
    fx0, fy0, fz0, fx1, fy1, fz1 = fit_box
    center = ((fx0 + fx1) / 2, (fy0 + fy1) / 2, (fz0 + fz1) / 2)
    return R.render(texs, tris, W=W, ss=ss, az=CAMS[cam]["az"], el=CAMS[cam]["el"],
                    bg=bg, center=center, fit=fit_box, margin=margin)


def bbox(tris, pad=0.5):
    lo, hi = bounds_of(tris)
    return (lo[0] - pad, lo[1] - pad, lo[2] - pad,
            hi[0] + pad, hi[1] + pad, hi[2] + pad)


def save(im, name, note=""):
    p = os.path.join(OUT, name)
    im.save(p)
    print("  %-38s %s %s" % (name, im.size, note))
    return name


imgs = []


def main():
    print("bbmodel:", BB)
    print("输出:", OUT)

    mill_tex, mill = load_bbmodel(os.path.join(BB, "machine_tool", "_整台拼合.bbmodel"))
    lathe_tex, lathe = load_bbmodel(os.path.join(BB, "lathe", "_整台拼合.bbmodel"))
    press_tex, press = load_create_press()

    for label, texs, tris in [("铣床 machine_tool", mill_tex, mill),
                              ("车床 lathe", lathe_tex, lathe),
                              ("Create 压床", press_tex, press)]:
        lo, hi = bounds_of(tris)
        print("  %-24s tris=%5d bounds=%s..%s"
              % (label, len(tris), np.round(lo, 1), np.round(hi, 1)))

    # ---- ① 各自装满画面（看细节）
    for tag, texs, tris, fit in [
            ("铣床", mill_tex, mill, bbox(mill)),
            ("车床", lathe_tex, lathe, bbox(lathe)),
            ("Create压床", press_tex, press, bbox(press))]:
        for cam in CAMS:
            imgs.append((save(render(texs, tris, cam, fit),
                              "%s_%s.png" % (tag, cam)),
                         "%s · %s" % (tag, cam), "solo"))

    # ---- ② 同一相机、同一比例并排（诚实反映尺寸差）
    GAP = 12
    # 🔴 沿**相机的屏幕-右**方向排（不是沿世界 X/Z）：
    #    沿世界 X 或 Z 排，三件会沿**视线方向**错开 ⇒ 互相遮挡。
    #    沿屏幕右排 ⇒ 三件深度完全相同 ⇒ 一件也挡不住另一件。
    _, right_v, _ = R._basis(CAMS["斜视32"]["az"], CAMS["斜视32"]["el"])
    right_v = np.array(right_v, dtype=np.float64)

    def halfw(tris):
        pts = np.array([p for t in tris for p in t["p"]])
        s = pts @ right_v
        return (s.max() - s.min()) / 2.0

    cur, shifts = -halfw(press) - GAP / 2, []
    for tris in (press, mill, lathe):
        hw = halfw(tris)
        t = cur + hw
        lo_, hi_ = bounds_of(tris)
        c = np.array([(lo_[i] + hi_[i]) / 2 for i in range(3)])
        shifts.append(tuple(right_v * t - c))   # 屏幕右=t、屏幕竖直=0、深度=0
        cur = t + hw + GAP
    p_off, m_off, l_off = shifts
    nt = len(press_tex)
    combo = press_tex + list(mill_tex) + list(lathe_tex)
    combo_tris = (shift_tris(press, p_off)
                  + shift_tris(retag(mill, nt), m_off)
                  + shift_tris(retag(lathe, nt + len(mill_tex)), l_off))
    fit = bbox(combo_tris, 1.0)
    for cam in CAMS:
        imgs.append((save(render(combo, combo_tris, cam, fit, W=1000, margin=0.93),
                          "_对照_并排_%s.png" % cam),
                     "Create 压床 ｜ 铣床 ｜ 车床（同一相机、同一比例）", "compare"))

    # ---- ③ 逐格炸开（证明 12 格布局）
    for tag, path in [("铣床", os.path.join(BB, "machine_tool", "_整台拼合.bbmodel")),
                      ("车床", os.path.join(BB, "lathe", "_整台拼合.bbmodel"))]:
        texs, sizes, groups = load_bbmodel_cells(path)
        allt = []
        for g in groups:
            allt += tris_of(groups[g], sizes)
        lo, hi = bounds_of(allt)
        cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        tris = []
        k = 0.9
        for g, els in groups.items():
            pts = np.array([p for t in tris_of(els, sizes) for p in t["p"]])
            gc = pts.mean(axis=0)
            tris += tris_of(els, sizes,
                            shift=((gc[0] - cx) * k, 0.0, (gc[2] - cz) * k))
        fit = bbox(tris, 1.0)
        imgs.append((save(render(texs, tris, "斜视32", fit, W=820, margin=0.93),
                          "_%s_逐格炸开_斜视32.png" % tag),
                     "%s · 12 格沿水平方向炸开（0.9×）" % tag, "explode"))

    write_html()


def write_html():
    def uri(name):
        with open(os.path.join(OUT, name), "rb") as fh:
            return "data:image/png;base64," + base64.b64encode(fh.read()).decode()

    rows = [
        ("machine_tool_body.bbmodel", "block/machine_tool_body.json（composite）",
         "master 那一格（cell 0）。几何 = machine_tool_body_solid(64 件) + "
         "machine_tool_glass(1 件) = 65 件"),
        ("machine_tool_body_lit.bbmodel", "block/machine_tool_body_lit.json",
         "同上，通电：power 槽 = power_on + 灯面 neoforge_data.block_light=15"),
        ("machine_tool_part_1..11.bbmodel", "block/machine_tool_part_1..11.json",
         "11 个从方块；下标 = MachineLayout.MILL_OFFSETS 的格子号"),
        ("machine_tool_part_2_lit / _7_lit", "block/machine_tool_part_2_lit / _7_lit",
         "唯二会亮的从方块（MachineLayout.LAMP_CELLS[MILL] = {2,7}）"),
        ("_整台拼合.bbmodel", "（不挂在任何方块上）",
         "master + 11 个从方块按 MILL_OFFSETS×16 摆开 = 360 件；"
         "包络 x[-16,32] y[0,32] z[-16,16]"),
        ("_传动轴_BER旋转件.bbmodel", "block/machine_tool_shaft.json",
         "MachineShaftRenderer 画的旋转件，**不是**方块模型；包络 z[-16,20]"),
        ("lathe_body.bbmodel", "block/lathe_body.json（composite）",
         "master 那一格。几何 = lathe_body_solid(52) + lathe_glass(1) = 53 件"),
        ("lathe_body_lit.bbmodel", "block/lathe_body_lit.json", "同上，通电"),
        ("lathe_part_1..11.bbmodel", "block/lathe_part_1..11.json",
         "11 个从方块；下标 = MachineLayout.LATHE_OFFSETS 的格子号"),
        ("lathe_part_6_lit.bbmodel", "block/lathe_part_6_lit.json",
         "唯一会亮的从方块（LAMP_CELLS[LATHE] = {6}）"),
        ("_整台拼合.bbmodel", "（不挂在任何方块上）",
         "master + 11 个从方块 = 235 件；包络 x[0,44] y[0,32] z[0,32] "
         "（x 上端 44 > 32 ⇒ 单份 MC 模型装不下，必须一格一格放）"),
        ("_传动轴_BER旋转件.bbmodel", "block/lathe_shaft.json",
         "BER 旋转件；承插口探到 x = -4"),
    ]
    tr = "\n".join(
        "<tr><td><code>%s</code></td><td><code>%s</code></td><td>%s</td></tr>" % r
        for r in rows)

    offs = """
    <table>
      <tr><th>格</th><th>铣床 offset (dx,dy,dz)</th><th>车床 offset (dx,dy,dz)</th></tr>
      %s
    </table>""" % "\n".join(
        "<tr><td>cell %d</td><td>%s</td><td>%s</td></tr>" % (i, MILL[i], LATHE[i])
        for i in range(12))

    def figs_of(section):
        return "\n".join(
            '<figure class="%s"><img src="%s"><figcaption>%s</figcaption></figure>'
            % ("wide" if cls != "solo" else "", uri(n), cap)
            for n, cap, cls in imgs if cls == section)

    html = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>机械动力：工法 · 机床 3D</title><style>
:root{--bg:#1b1917;--fg:#e9e4da;--dim:#a49b8c;--line:#3a3631;--acc:#c4602a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:28px 32px 6px}h1{margin:0 0 6px;font-size:22px}
h2{margin:34px 32px 8px;font-size:16px;color:var(--acc);border-left:3px solid var(--acc);padding-left:10px}
p.note{margin:4px 32px 14px;color:var(--dim);max-width:1150px}
.grid{display:flex;flex-wrap:wrap;gap:14px;padding:0 32px 10px}
figure{margin:0;background:#242220;border:1px solid var(--line);border-radius:6px;padding:8px}
figure img{display:block;width:320px;height:320px;image-rendering:pixelated;background:#000;border-radius:3px}
figure.wide img{width:560px;height:auto}
figcaption{margin-top:6px;font-size:12px;color:var(--dim);text-align:center}
code{background:#2a2724;padding:1px 5px;border-radius:3px;color:#e0b48a}
table{border-collapse:collapse;margin:0 32px 20px;font-size:13px}
th,td{border:1px solid var(--line);padding:4px 10px;text-align:left}
th{background:#2a2724;color:var(--acc)}
.badge{display:inline-block;background:#2f2b27;border:1px solid var(--line);
border-radius:10px;padding:1px 8px;font-size:12px;color:var(--dim);margin-left:6px}
</style></head><body>
<header><h1>机床 / 车床 · 真 3D 预览</h1>
<p class="note">正交投影 + <b>逐像素 z-buffer</b>（不是画家算法近似），直面的是
<code>工具/bbmodel/machines/**/_整台拼合.bbmodel</code> 里那份真几何 ——
预览与交付的 .bbmodel <b>同一份数据</b>。相机 <code>az=210°, el=32°</code>：
机床正面（-Z，刀杆/切削区那一侧）朝向观察者。
UV 换算成贴图像素后再取样（机床那一族 UV ∈ 0..16，见
<code>FaceBakery.bakeVertex</code> 的 <code>getU(uv/16)</code>），
所以 96×64 的面板贴图取的是正确的那一块，不是左上角 16×16。</p></header>

<h2>① 与 Create 原生机器并排<span class="badge">同一相机、同一比例</span></h2>
<p class="note">§六 的验收判据：把本 mod 的方块和 Create 的原生方块并排摆着，
<b>不该有一眼看出「这不是一个 mod 的」的地方</b>。这里左边是 Create 原版
<b>Mechanical Press（压床）</b>（用 jar 里 <code>mechanical_press/block.json</code> +
<code>head.json</code> 的真几何 + 它自己的贴图渲的），中间铣床，右边车床。
<b>同一比例</b>——所以尺寸差是诚实的：一台机床占 12 格。</p>
<div class="grid">
%s
</div>

<h2>② 逐格炸开<span class="badge">12 格布局</span></h2>
<p class="note">沿水平方向把 12 格拉开 0.9 倍，用来看清
<code>MachineLayout</code> 的 12 格到底怎么拼 —— 每格都是一个独立的方块模型，
游戏里 blockstate 只画自己那一格。</p>
<div class="grid">
%s
</div>

<h2>③ 各自装满画面<span class="badge">看细节</span></h2>
<div class="grid">
%s
</div>

<h2>④ .bbmodel ↔ 游戏模型 ↔ 机器上的位置<span class="badge">对照表</span></h2>
<table><tr><th>.bbmodel</th><th>游戏模型</th><th>在机器上的位置</th></tr>
%s
</table>
<p class="note">格子号 ↔ 偏移（MachineLayout，单位=格；×16 = 像素）：</p>%s

<p class="note">⚠️ 交付的 .bbmodel 里 <code>parent</code> 写的是 <code>block/block</code>
（与 Blockbench 亲手存的 <code>create:basin_canal.bbmodel</code>、以及本工程
<code>chemistry_pool.bbmodel</code> 一致）；游戏里真实的父模型是
<code>minecraft:block/orientable_with_bottom</code> —— 它只提供贴图槽映射，
不提供任何 elements（子模型自己定义了 elements，父模型那部分会被整段忽略），
所以几何上一句都不少。回灌游戏时记得把这一个字段改回去。</p>
</body></html>""" % (figs_of("compare"), figs_of("explode"),
                    figs_of("solo"), tr, offs)

    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    print("  index.html 写好了")


# 🔴 逐字抄自 src/.../block/MachineLayout.java（只读）。
#    🔸 2026-10-04 那天曾同步成"锚点在最前排"的版本，当天随「锚点挪回后排」撤回 —— 现在就是原样。
MILL = [(-0, 0, 0), (-1, 0, -1), (0, 0, -1), (1, 0, -1), (-1, 0, 0), (1, 0, 0),
        (-1, 1, -1), (0, 1, -1), (1, 1, -1), (-1, 1, 0), (0, 1, 0), (1, 1, 0)]
LATHE = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 0, 1), (1, 0, 1), (2, 0, 1),
         (0, 1, 0), (1, 1, 0), (2, 1, 0), (0, 1, 1), (1, 1, 1), (2, 1, 1)]

if __name__ == "__main__":
    main()
