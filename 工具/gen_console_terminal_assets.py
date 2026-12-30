#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工具/gen_console_terminal_assets.py —— 46 台中控台「按机器功能逐台独立」终端贴图/模型唯一生成器。

2026-12-30 用户要求：终端（中控台）贴图按机器功能重置，逐像素绘制（不复制拉伸），
46 台机器同步设计，先出 HTML 预览，再幂等落盘。

本脚本是 ``machine_console_*`` 全部 46 个方块的**唯一写出点**：
  · textures/block/console_term/<mid>_<palette>_<face>.png   46 × 3 × 5 = 690 张 16×16
  · models/block/machine_console_<mid>_<palette>.json         46 × 3 = 138 份整块 cube 模型
  · blockstates/machine_console_<mid>.json                    46 份（facing × palette = 12 变体；
                                                               全部指向 <mid>_clean —— 游戏内统一 clean 外观）
  · models/item/machine_console_<mid>.json                    46 份（parent = <mid>_clean）
  · loot_table 缺失时补（已有则不动）
  · 预览/终端贴图-20261230/index.html（每台卡片：五面放大 + 三 palette + 3D 等距）

逐台绘制函数在 工具/console_designs/ 下（按组拆分）：
  group_a_process_front.py  工艺前道 11 台
  group_b_process_back.py   工艺后道 + 分选/磁压 10 台
  group_c_gas.py            气体 8 台 + 板框压滤 1 台
  group_d_metallurgy.py     冶金 5 台 + 机床 2 台
  group_e_endgame.py        终局奇观 6 台 + 发电 3 台
公共画布/色板在 工具/console_term_lib.py；目录在 工具/console_term_catalog.py。

与旧生成器的边界：
  · gen_v4_blocks_assets.py 仍负责 v4 通用件与旧共享中控台模型/v4_console_* 贴图
    （被 chemistry_pool_terminal / electrolysis_pool_terminal 引用，保留不动）；
    本题的 machine_console_* 资产由本脚本独占。
  · gen_machine_console.py 已改为调用本脚本，不再覆盖 machine_console_* 资源。
  · 各机器专属旧生成器（endgame / machining / metallurgy / thermal / fuel_cell / solar）
    里的 blockstate/item 写出点已改为复用本脚本的命名（见各自文件注释）。

幂等：先在内存构建 {路径: bytes}，只写内容有变化的文件；连跑两次第二次 wrote 0。
跑法：python 工具/gen_console_terminal_assets.py            # 全量（落盘 + 预览）
      python 工具/gen_console_terminal_assets.py --preview  # 只出预览（不写 src）
"""
import base64
import hashlib
import io
import json
import os
import sys

sys.dont_write_bytecode = True

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import console_term_catalog as CAT       # noqa: E402
import console_term_body as BODY         # noqa: E402
import console_term_lib as LIB           # noqa: E402
from console_designs import DESIGNS      # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")   # tex_name 自带 console_term/ 子目录
MODELDIR = os.path.join(ASSETS, "models", "block")
ITEMDIR = os.path.join(ASSETS, "models", "item")
BSDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
PREVIEW = os.path.join(ROOT, "预览", "终端贴图-20261230")

PALETTES = ("neutral", "clean", "steel")
FACINGS = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
FACE_KEYS = ("front", "side", "top", "back", "bottom")


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def model_name(mid, palette):
    return "machine_console_%s_%s" % (mid, palette)


def tex_name(mid, palette, face):
    return "console_term/%s_%s_%s" % (mid, palette, face)


def block_model(mid, palette):
    texs = {
        "particle": "unit_operations:block/" + tex_name(mid, palette, "front"),
        "north": "unit_operations:block/" + tex_name(mid, palette, "front"),
        "south": "unit_operations:block/" + tex_name(mid, palette, "back"),
        "east": "unit_operations:block/" + tex_name(mid, palette, "side"),
        "west": "unit_operations:block/" + tex_name(mid, palette, "side"),
        "up": "unit_operations:block/" + tex_name(mid, palette, "top"),
        "down": "unit_operations:block/" + tex_name(mid, palette, "bottom"),
    }
    faces = {f: {"uv": [0, 0, 16, 16], "texture": "#" + f}
             for f in ("north", "south", "east", "west", "up", "down")}
    return {
        "parent": "block/block",
        "textures": texs,
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
    }


def blockstate(mid):
    # 2026-12-30 用户要求：所有中控台游戏内统一使用 clean 版外观。
    # palette 属性仍保留 12 变体（存档/成型刷色逻辑不变），但所有 palette 都指向本台 clean 模型。
    variants = {}
    for facing, y in FACINGS:
        for pal in PALETTES:
            variants["facing=%s,palette=%s" % (facing, pal)] = {
                "model": "unit_operations:block/" + model_name(mid, "clean"),
                "y": y,
            }
    return {"variants": variants}


def item_model(mid):
    return {"parent": "unit_operations:block/" + model_name(mid, "clean")}


def loot_table(cid):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + cid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def preview_iso(front, side, top, back, bottom, W=240, az=45.0, el=30.0):
    import machine_render as R
    texs = []
    idx = {}

    def ti(im):
        k = id(im)
        if k not in idx:
            idx[k] = len(texs)
            texs.append(R.to_tex(im))
        return idx[k]

    faces = {
        "south": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(front), "rotation": 0},
        "north": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(back), "rotation": 0},
        "east": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(side), "rotation": 0},
        "west": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(side), "rotation": 0},
        "up": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(top), "rotation": 0},
        "down": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(bottom), "rotation": 0},
    }
    tris = R.model_tris([{"frm": [0, 0, 0], "to": [16, 16, 16], "faces": faces}])
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(20, 22, 26),
                    center=(8.0, 8.0, 8.0), fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0),
                    margin=0.86)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def build_assets():
    """构建全部资源 {路径: bytes}。缺失/多余的机器都断言。"""
    assert set(DESIGNS) == set(CAT.IDS), (
        "设计清单与目录不一致：缺 %s / 多 %s" % (
            sorted(set(CAT.IDS) - set(DESIGNS)), sorted(set(DESIGNS) - set(CAT.IDS))))
    files = {}
    # 每台机器单独校验设计 + 收集 PNG 用于唯一性检查
    sig_by_face = {f: {} for f in FACE_KEYS}
    for mid in CAT.IDS:
        design = DESIGNS[mid]
        # 2026-12-30：三档 palette 的机壳/边框色由该机器主体色派生（细节色不变）。
        LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0])
        LIB.validate_design(mid, design)
        for pal in PALETTES:
            for face in FACE_KEYS:
                im = LIB.render_face(design, face, pal, mid=mid)
                # 2026-12-30 最终口径：保留 m01–m15 老细节/做旧贴图（不删细节、不平涂），
                # 仅机壳主体底色按机器换色；只硬性要求通道 ≤238（lib clamp_hex / png 导出已保证）。
                px = [[im.getpixel((x, y)) for x in range(16)] for y in range(16)]
                assert max(v for row in px for c in row for v in c) <= LIB.MAXLUM, (
                    "%s_%s_%s 亮部超 238" % (mid, pal, face))
                raw = png_bytes(im)
                if pal == "neutral":
                    sig = hashlib.sha1(im.tobytes()).hexdigest()
                    if sig in sig_by_face[face]:
                        raise AssertionError(
                            "贴图重复：%s 与 %s 的 %s 面完全相同" % (
                                mid, sig_by_face[face][sig], face))
                    sig_by_face[face][sig] = mid
                files[os.path.join(TEXDIR, tex_name(mid, pal, face).replace("/", os.sep) + ".png")] = raw
            files[os.path.join(MODELDIR, model_name(mid, pal) + ".json")] = json_bytes(
                block_model(mid, pal))
        files[os.path.join(BSDIR, "machine_console_" + mid + ".json")] = json_bytes(
            blockstate(mid))
        files[os.path.join(ITEMDIR, "machine_console_" + mid + ".json")] = json_bytes(
            item_model(mid))
        cid = "machine_console_" + mid
        if not os.path.isfile(os.path.join(LOOTDIR, cid + ".json")):
            files[os.path.join(LOOTDIR, cid + ".json")] = json_bytes(loot_table(cid))
    return files


def write_files(files):
    wrote = 0
    unchanged = 0
    for path, data in sorted(files.items()):
        cur = None
        if os.path.isfile(path):
            with open(path, "rb") as f:
                cur = f.read()
        if cur == data:
            unchanged += 1
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        wrote += 1
    return wrote, unchanged


def write_preview():
    os.makedirs(PREVIEW, exist_ok=True)
    for mid in CAT.IDS:
        LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0])
    fmt = {
        "neutral": "未成型 / 创造栏默认（深蓝灰）",
        "clean": "洁净工位成型（暖搪瓷浅灰）",
        "steel": "重工业成型（枪钢）",
    }
    cards = []
    for idx, (mid, group, formed, desc, motif) in enumerate(CAT.CATALOG):
        cid = "machine_console_" + mid
        zh, en = CAT.names(cid)
        design = DESIGNS[mid]
        faces = {}
        for pal in PALETTES:
            faces[pal] = {f: LIB.render_face(design, f, pal, mid=mid) for f in FACE_KEYS}
        iso = {}
        for pal in PALETTES:
            f = faces[pal]
            iso[pal] = b64(preview_iso(f["front"], f["side"], f["top"],
                                       f["back"], f["bottom"], W=236))
        face_rows = []
        for pal in PALETTES:
            thumbs = []
            for f in FACE_KEYS:
                big = faces[pal][f].resize((16 * 7, 16 * 7), Image.NEAREST)
                thumbs.append(
                    "<div class='t'><img src='data:image/png;base64,%s'><div class='lab'>%s</div></div>"
                    % (b64(big), {"front": "正面 front", "side": "侧面 side", "top": "顶面 top",
                                  "back": "背面 back", "bottom": "底面 bottom"}[f]))
            face_rows.append(
                "<div class='palrow'><div class='palname pal-%s'><b>%s</b><span>%s</span></div>"
                "<div class='faces'>%s</div></div>"
                % (pal, pal, fmt[pal], "".join(thumbs)))
        cards.append("""
<section class="card" id="m-%(mid)s">
  <div class="chead">
    <div class="ctitle"><h2>%(zh)s</h2><div class="en">%(en)s</div></div>
    <div class="badges"><span class="badge grp">%(group)s</span>
      <span class="badge formed">成型 %(formed)s</span>
      <span class="badge body">主体 <i class="chip" style="background:%(bodyhex)s"></i>%(bodyhex)s</span>
      <code>%(cid)s</code></div>
  </div>
  <p class="desc">%(desc)s</p>
  <p class="motif">贴图要素：%(motif)s</p>
  <div class="body">
    <div class="isos">
      %(isos)s
    </div>
    <div class="facecols">%(face_rows)s</div>
  </div>
</section>""" % dict(
            mid=mid, zh=zh, en=en, group=group, formed=formed, cid=cid,
            desc=desc, motif=motif,
            bodyhex=BODY.BODY_COLORS[mid][0],
            isos="".join(
                "<div class='iso'><img src='data:image/png;base64,%s'><div class='lab'>3D 等距 · %s</div></div>"
                % (iso[p], p) for p in PALETTES),
            face_rows="".join(face_rows)))

    toc = []
    last_group = None
    for mid, group, formed, _desc, _motif in CAT.CATALOG:
        if group != last_group:
            toc.append("<div class='tocgrp'>%s</div>" % group)
            last_group = group
        zh, _en = CAT.names("machine_console_" + mid)
        toc.append("<a href='#m-%s'>%s</a>" % (mid, zh.replace("中控台", "")))

    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--gold:#d9a441}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 8px;font-size:24px}
.wrap{max-width:1480px;margin:0 auto;padding:0 20px 60px}
.sub{color:var(--dim);font-size:13px}
nav.toc{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;padding:12px 0 18px;border-bottom:1px solid var(--line);margin-bottom:18px}
nav.toc a{color:var(--dim);text-decoration:none;font-size:12px;padding:2px 6px;border-radius:5px;background:var(--panel)}
nav.toc a:hover{color:var(--tx);background:var(--panel2)}
.tocgrp{color:var(--gold);font-size:12px;font-weight:700;margin-left:6px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 18px;scroll-margin-top:12px}
.chead{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;flex-wrap:wrap}
h2{margin:0;font-size:19px}
.en{color:var(--dim);font-size:12px}
.badges{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.badge{font-size:12px;padding:2px 8px;border-radius:20px;border:1px solid var(--line);background:var(--panel2)}
.badge.grp{color:#9fd0ff}.badge.formed{color:var(--gold)}
.badge.body{color:var(--dim)}.chip{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px;vertical-align:middle;border:1px solid #0006}
code{color:var(--acc);font-size:12px}
.desc{margin:8px 0 2px}
.motif{margin:0 0 10px;color:var(--dim);font-size:12.5px}
.body{display:grid;grid-template-columns:270px 1fr;gap:14px}
.isos{display:flex;flex-direction:column;gap:8px}
.iso img{width:100%;display:block;border-radius:8px;background:#14161a}
.lab{font-size:11px;color:var(--dim);margin-top:2px;text-align:center}
.palrow{display:flex;gap:10px;align-items:center;margin-bottom:8px;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:6px 8px}
.palname{width:116px;flex:none;font-size:11.5px;line-height:1.35}
.palname span{display:block;color:var(--dim);font-size:10.5px}
.pal-neutral b{color:#9aa3ad}.pal-clean b{color:#e0e5ea}.pal-steel b{color:#8a919a}
.faces{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;flex:1}
.t{text-align:center}
.t img{width:100%;max-width:112px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px;border:1px solid var(--line)}
@media(max-width:980px){.body{grid-template-columns:1fr}.isos{flex-direction:row}.faces{grid-template-columns:repeat(5,1fr)}}
"""
    html = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>工法 · 终端贴图重置（46 台中控台按功能独立绘制）</title><style>%s</style></head><body>
<header><div class="wrap"><h1>机械动力：工法 · 终端（中控台）贴图按机器功能重置</h1>
<div class="sub">2026-12-30 终端贴图重置（保留做旧细节版 + 主体色随机器）· 46 台 machine_console_* 沿用 m01–m15 逐台独立绘制的做旧/细节贴图（观察窗内景、表盘、读数、指示灯、管道、铆钉、做旧颗粒等细节全部保留）·
仅机壳/边框/底座/接缝/铆钉等主体底色换成本机真实主体色；三档 palette = 该主体色的 neutral 深一档 / clean 更亮更净 / steel 冷调钢化，细节原子面色不变</div></div></header>
<div class="wrap">
<nav class="toc">%s</nav>
<p class="sub">每张卡片：三档 palette 的 3D 等距渲染 + 三档 palette 各自的 front/side/top/back/bottom 16×16 贴图（nearest 7× 放大）。
机壳主体底色按机器主材取自预览采样 / machine.json 主饰面；做旧/细节像素与原有细节色保持 m01–m15 原样。</p>
%s
</div></body></html>""" % (css, "".join(toc), "".join(cards))
    path = os.path.join(PREVIEW, "index.html")
    text = html.encode("utf-8")
    cur = open(path, "rb").read() if os.path.isfile(path) else None
    if cur != text:
        open(path, "wb").write(text)
    print("preview:", path, "%.1f KB" % (len(text) / 1024.0), "(changed)" if cur != text else "(unchanged)")


def main():
    preview_only = "--preview" in sys.argv
    if not preview_only:
        files = build_assets()
        wrote, unchanged = write_files(files)
        print("console terminal assets: %d files total, wrote %d, unchanged %d"
              % (len(files), wrote, unchanged))
    if "--no-preview" not in sys.argv:
        write_preview()


if __name__ == "__main__":
    main()
