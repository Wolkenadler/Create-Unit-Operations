#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_textures_v5_gallery.py —— 第四代 · 贴图 v5 全件画廊（39 件 × 6 面 + 26 连纹件平铺 + 组合场景）。

只读 src/main/resources/assets/unit_operations/textures/block/ 的 v4_* 基础贴图（234）与 v4c_* 连纹贴图（2208）；
只写预览目录（幂等）：
  预览/第四代-贴图v5-全件-20261226/index.html

内容：
  一、口径与数据（v5 规则 / 色板 / 断言摘要）
  二、多件组合场景（3D 渲染，读 src 真贴图）
  三、26 个连纹件的平铺图（up 面 4×4 顶 / 无 up 连纹面的 3×3 墙；按格内邻接取 mask）
  四、39 件 × 6 面放大 + 单块 3D 总览
跑法：python 工具/gen_v4_textures_v5_gallery.py
"""
import base64
import hashlib
import io
import json
import os
import sys

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

import numpy as np
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_blocks_assets as B        # noqa: E402
import gen_v4_conn_preview as CP        # noqa: E402
import v4_textures_v5 as V5             # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-贴图v5-全件-20261226")
TEXDIR = B.TEXDIR
LANG = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang", "zh_cn.json")
FACES = ("north", "south", "east", "west", "up", "down")
FACE_ZH = {"north": "北", "south": "南", "east": "东", "west": "西", "up": "顶", "down": "底"}
SCALE_FACE = 6
SCALE_TILE = 6


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def load_rgb(name):
    im = Image.open(os.path.join(TEXDIR, name + ".png")).convert("RGB")
    assert im.size == (16, 16), (name, im.size)
    return im


def face_img(bid, face):
    return load_rgb("%s_%s" % (bid, face)).resize((16 * SCALE_FACE, 16 * SCALE_FACE), Image.NEAREST)


def tiled_conn(bid, face, n):
    """n×n 平铺：每格 mask 按格内 4 邻接（内格 m15、边格、角格）→ 读 v4c_<short>_<face>_mNN。"""
    pid, _fin = CP.INFO[bid]
    short = bid[len("v4_"):]
    out = Image.new("RGB", (n * 16, n * 16))
    for gy in range(n):
        for gx in range(n):
            mask = 0
            if gy > 0:
                mask |= 1
            if gy < n - 1:
                mask |= 2
            if gx > 0:
                mask |= 4
            if gx < n - 1:
                mask |= 8
            if (pid, face) in V5.CONN_FACES:
                name = "v4c_%s_%s_m%02d" % (short, face, mask)
            else:
                name = "%s_%s" % (bid, face)
            out.paste(load_rgb(name), (gx * 16, gy * 16))
    return out.resize((n * 16 * SCALE_TILE, n * 16 * SCALE_TILE), Image.NEAREST)


def box(sx, sy, sz, fill):
    out = {}
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                bid = fill(x, y, z) if callable(fill) else fill
                if bid:
                    out[(x, y, z)] = bid
    return out


def make_scenes():
    S = []
    # 1) 四层叠：基座 + 柜体 + 重型壳 + 屋面（3 宽 × 2 深 × 4 高）
    def stack(x, y, z):
        return ["v4_plinth_graphite", "v4_cabinet_brick", "v4_shell_graphite", "v4_roof_graphite"][y]
    S.append({"key": "stack4", "title": "四层叠：石墨基座 + 砖砌柜体 + 石墨重型壳 + 石墨屋面盖（3×2×4）",
              "scene": box(3, 4, 2, stack), "az": 315.0, "el": 28.0, "pair": True,
              "desc": "由下到上：v4_plinth_graphite / v4_cabinet_brick / v4_shell_graphite / v4_roof_graphite；左=孤立（基础贴图），右=连纹（按邻格 mask）。"})
    # 2) 三色窗墙：蓝 / 黄光 / 石英（6 宽 × 2 高 × 1 深）
    def winwall(x, y, z):
        return ["v4_win_blue", "v4_win_blue", "v4_win_amber", "v4_win_amber", "v4_win_quartz", "v4_win_quartz"][x]
    S.append({"key": "winwall", "title": "三色窗墙：蓝玻璃 / 黄光 / 石英（6×2×1）",
              "scene": box(6, 2, 1, winwall), "az": 315.0, "el": 14.0, "pair": True,
              "desc": "左两列 v4_win_blue、中两列 v4_win_amber、右两列 v4_win_quartz；同 id 连纹、不同 id 不连（交界保留描边）。左=孤立，右=连纹。"})
    # 3) 基座台 + 功能件一排
    funcs = ["v4_stage", "v4_platter", "v4_hotplate", "v4_conveyor", "v4_tank", "v4_electrode",
             "v4_crucible", "v4_press_head", "v4_screen", "v4_busbar", "v4_grille"]
    S.append({"key": "funcs", "title": "基座台 + 功能件一排（11×2×1）",
              "scene": box(len(funcs), 2, 1, lambda x, y, z: "v4_plinth_brick" if y == 0 else funcs[x]),
              "az": 315.0, "el": 24.0, "pair": False,
              "desc": "下排 v4_plinth_brick 通长；上排：" + " · ".join(f[3:] for f in funcs) + "。（连纹视图）"})
    # 4) 八个功能头一排（带基座）
    heads = ["v4_head_blade", "v4_head_bond", "v4_head_carrier", "v4_head_scope", "v4_head_ebeam",
             "v4_head_probe", "v4_head_scan", "v4_head_target"]
    S.append({"key": "heads", "title": "八个功能头一排（8×2×1，带基座）",
              "scene": box(len(heads), 2, 1, lambda x, y, z: "v4_plinth" if y == 0 else heads[x]),
              "az": 315.0, "el": 24.0, "pair": False,
              "desc": "上排：" + " · ".join(f[3:] for f in heads) + "。（连纹视图）"})
    # 5) 立柱 + 横梁门架（4 宽 × 4 高 × 1 深）
    def gantry(x, y, z):
        if y == 0:
            return "v4_plinth_olive"
        if y in (1, 2) and x in (0, 3):
            return "v4_post"
        if y == 3:
            return "v4_beam"
        return None
    S.append({"key": "gantry", "title": "门架：军绿基座 + 立柱 + 横梁（4×4×1）",
              "scene": box(4, 4, 1, gantry), "az": 315.0, "el": 22.0, "pair": True,
              "desc": "底排 v4_plinth_olive；x=0,3 两层 v4_post；顶层 v4_beam。左=孤立，右=连纹。"})
    return S


def swatches(pal_name, pal):
    out = ["<div class='pal'><div class='pn'>%s（%d 色）</div><div class='sw'>" % (pal_name, len(pal))]
    for k, v in pal.items():
        out.append("<div class='c'><div class='chip' style='background:%s'></div>"
                   "<div class='k'>%s %s</div></div>" % (v, k, v))
    out.append("</div></div>")
    return "".join(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    zh = json.load(open(LANG, encoding="utf-8"))

    def zh_of(bid):
        return zh.get("block.unit_operations." + bid, bid)

    # 自检 + 统计（2026-12-26 修订：8 个功能头恢复原始设计，色数 5–9 单独统计；其余面 3–7 色）
    V5.self_check()
    col_min, col_max, maxch = 99, 0, 0
    head_cols = []
    for (_bid, pid, fin) in B.V4_BLOCKS:
        for f in FACES:
            grids = [V5.face(pid, fin, f, 0)]
            if (pid, f) in V5.CONN_FACES:
                grids = [V5.face(pid, fin, f, m) for m in range(16)]
            for g in grids:
                cols = {c for row in g for c in row}
                if pid in V5.HEAD_PIDS:
                    head_cols.append(len(cols))
                else:
                    col_min = min(col_min, len(cols))
                    col_max = max(col_max, len(cols))
                for row in g:
                    for c in row:
                        maxch = max(maxch, V5._rgb(c)[0], V5._rgb(c)[1], V5._rgb(c)[2])
    assert maxch <= 238
    print("v5 stats: non-head colors %d–%d; heads colors %d–%d; max channel %d"
          % (col_min, col_max, min(head_cols), max(head_cols), maxch))

    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--ok:#7fbf6e}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:14px 0 8px;font-size:15px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1560px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.scenes{display:grid;grid-template-columns:1fr;gap:12px}
.scard{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.scard .hd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line);font-size:14px}
.scard .bd{padding:10px 14px}
.scard .desc{color:var(--dim);font-size:12px;margin-top:6px}
.scard .pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.scard img{width:100%;display:block;border-radius:6px;background:#16181d}
.scard .lab{font-size:12px;color:var(--dim);margin-bottom:4px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:12px}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px}
.tile img{width:100%;max-width:384px;image-rendering:pixelated;display:block;border-radius:6px;background:#16181d;margin:0 auto}
.tile .t{font-size:13px;margin-bottom:2px}
.tile .t code{font-size:11px;color:var(--dim);margin-left:6px}
.tile .m{font-size:11px;color:var(--dim);margin-top:4px;text-align:center}
.blocks{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.bcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px}
.bcard .top{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:4px}
.bcard .top b{font-size:14px}
.bcard .top code{font-size:11px;color:var(--dim)}
.bcard .top .tag{margin-left:auto;font-size:11px;color:var(--acc)}
.bcard .iso{display:block;width:100%;max-width:300px;margin:0 auto 4px;border-radius:8px;background:#16181d}
.faces{display:grid;grid-template-columns:repeat(6,1fr);gap:4px}
.faces .f{text-align:center}
.faces img{width:100%;image-rendering:pixelated;display:block;border-radius:3px;border:1px solid var(--line);background:#16181d}
.faces .fl{font-size:10px;color:var(--dim);font-family:Consolas,monospace}
.pal{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:6px 0}
.pal .pn{font-family:Consolas,monospace;font-size:12px;color:var(--dim);margin-bottom:5px}
.sw{display:grid;grid-template-columns:repeat(auto-fill,minmax(90px,1fr));gap:6px}
.sw .c{text-align:center}
.sw .chip{height:26px;border-radius:5px;border:1px solid #0006}
.sw .k{font-size:10px;color:var(--dim);font-family:Consolas,monospace;margin-top:2px}
.gridp{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:10px}
@media(max-width:900px){.scard .pair{grid-template-columns:1fr}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 贴图 v5 全件画廊</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 贴图 v5 全件画廊（39 件 × 6 面 · 26 连纹件平铺 · 组合场景）</h1>"
               "<div class='sub'>2026-12-26（含同日修订）· 由 工具/gen_v4_textures_v5_gallery.py 生成 · 只读 src 真贴图（234 基础 + 2208 连纹）"
               " · v5 画风：有序周期纹（周期 4/8/16）· 跨块无缝 · 无孤立像素 · 亮部 ≤238 · 每面 ≤7 色"
               " · <b>修订</b>：玻璃重做（多层 45° 对角光泽 + 顶/底钢窗框）；8 个功能头恢复原始第四代独立设计（不合并）</div></div></header>")
    out.append("<div class='wrap'>")

    # 一、口径
    out.append("<h2>一、口径与数据</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>v5 规则（31 件结构/功能件；8 个功能头除外）</b>：同族 4–7 档色阶（暗冷亮暖）；有序周期纹，周期整除 16（4 / 8 / 16）；"
               "跨块无缝（块边界相邻差 == 块内同相位相邻差，无按块重置的亮段/暗柱/右端渐暗）；无 1px 孤立像素、无掉漆/划痕/锈点；亮部逐通道 ≤238；每面 ≤7 色。</div>"
               "<div class='pr'><b>原语</b>：水平拉丝带 <code>brushed_v5</code>（4 行周期 高光行 l+4px 斜向 h 段 / 亮行 / 次亮行 / 暗缝行，可转置为竖向拉丝）；"
               "竖向肋条 <code>ribs_v5</code>（roof 顶 + conveyor 顶）；砖砌 8×4 顺缝（横缝 y%4==3、竖缝隔皮错 4px）；"
               "玻璃 = 多层 45° 对角光泽 <code>GLASS_SEQ=hhllkkkkkmmllddd</code> 周期 16（主高光/次亮肩/宽中调/折射线/次高光/暗段）+ up/down 2px 钢窗框；同心方环 depth=min(x,y,15−x,15−y)。</div>"
               "<div class='pr'><b>饰面换色</b>：cream（旧暖黄奶油）/ olive（旧军绿系）/ steel（旧钢灰系）/ graphite（v5 石墨）/ brick（旧砖色系 + 拉丝明暗调制）；"
               "plinth 5 饰面、cabinet 3、shell 3、roof 3；底面一律暗钢拉丝；graphite 侧带黄铜条 row10 + 钢线 row12/13。</div>"
               "<div class='pr'><b>mask 契约（v5，含角规则）</b>：26 个连纹件 × 138 面 × 16 = 2208；未连接边 = 1px e 描边 + 1px 高光/暗线（端点按连接延伸，角上延伸到相邻已连接边）；"
               "连接边无描边无高光；<code>mask==0</code> == 基础贴图（单一来源 <code>工具/v4_textures_v5.py</code>）。</div>"
               f"<div class='pr'><b>自检</b>：234 基础面 + 2208 连纹 mask 全过：16×16、亮部最大通道 {maxch}（≤238）；非功能头面 色数 {col_min}–{col_max}、孤立像素 0、16 mask 互异；"
               "设计面跨块连续（边界差能在块内相邻差中找到同档；玻璃 16 周期对角：边界均差 == 块内均差）、拉丝面无竖线事件（每列 ≥3 色、最长同色竖段 ≤3）；"
               f"8 个功能头 = 恢复的原始第四代设计（色数 {min(head_cols)}–{max(head_cols)}，含原倒角/孔洞孤立像素，不套周期/无孤立约束，只查 16×16 与 ≤238）。</div>"
               "<div class='pr'><b>怎么读</b>：第二节 3D 组合场景（孤立 vs 连纹）；第三节 26 连纹件平铺（up 面 4×4 顶 / 无 up 连纹面的 3×3 墙，按格邻接取 mask）；"
               "第四节 39 件 × 6 面放大 + 单块 3D 总览（中文名取 <code>lang/zh_cn.json</code>）。修订对照见 预览/第四代-贴图v5-修订-20261226/。</div>"
               "</div>")
    out.append("<h3>色板（贴图色阶源）</h3><div class='gridp'>")
    for pn in ("cream", "olive", "steel", "graphite", "brick", "dark", "brass", "copper", "ceram", "gblue", "gamb", "quartz", "lchem", "belt"):
        out.append(swatches(pn, V5.PAL[pn]))
    out.append("</div>")

    # 二、组合场景
    out.append("<h2>二、多件组合场景（3D，读 src 真贴图）</h2>")
    scenes = make_scenes()
    out.append("<div class='scenes'>")
    for sc in scenes:
        if sc["pair"]:
            im_iso = CP.render_scene(sc["scene"], "iso", sc["az"], sc["el"])
            im_conn = CP.render_scene(sc["scene"], "conn", sc["az"], sc["el"])
            im_iso, im_conn = CP.crop_pair(im_iso, im_conn)
            body = ("<div class='pair'><div><div class='lab'>孤立（基础贴图）</div><img src='data:image/png;base64,%s'></div>"
                    "<div><div class='lab'>连纹（按邻格 mask）</div><img src='data:image/png;base64,%s'></div></div>"
                    % (b64(im_iso), b64(im_conn)))
        else:
            im_conn = CP.render_scene(sc["scene"], "conn", sc["az"], sc["el"])
            body = "<div class='lab'>连纹（按邻格 mask）</div><img src='data:image/png;base64,%s'>" % b64(im_conn)
        out.append("<div class='scard'><div class='hd'><b>%s</b></div><div class='bd'>%s<div class='desc'>%s</div></div></div>"
                   % (sc["title"], body, sc["desc"]))
        print("scene", sc["key"], "cells", len(sc["scene"]))
    out.append("</div>")

    # 三、26 连纹件平铺
    out.append("<h2>三、26 个连纹件的平铺图（按格内邻接取 mask；up 可连纹 → 4×4 顶，否则 3×3 墙）</h2>")
    conn_ids = [bid for (bid, pid, fin) in B.V4_BLOCKS
                if any((pid, f) in V5.CONN_FACES for f in FACES)]
    assert len(conn_ids) == 26
    out.append("<div class='tiles'>")
    for bid in conn_ids:
        pid, _fin = CP.INFO[bid]
        if (pid, "up") in V5.CONN_FACES:
            face, n = "up", 4
        else:
            face, n = "north", 3
        im = tiled_conn(bid, face, n)
        out.append("<div class='tile'><div class='t'><b>%s</b> <code>%s</code></div>"
                   "<img src='data:image/png;base64,%s'>"
                   "<div class='m'>%d×%d · %s 面 · %d×%d 格 mask 拼接（内格 m15）</div></div>"
                   % (zh_of(bid), bid, b64(im), n, n, face, n, n))
    out.append("</div>")

    # 四、39 件 × 6 面 + 单块 3D
    out.append("<h2>四、39 件 × 6 面（16×16 → 96px 放大）+ 单块 3D</h2>")
    out.append("<div class='blocks'>")
    for (bid, pid, fin) in B.V4_BLOCKS:
        iso = CP.render_scene({(0, 0, 0): bid}, "conn", 315.0, 30.0)
        faces_html = []
        tags = []
        for f in FACES:
            faces_html.append("<div class='f'><img src='data:image/png;base64,%s'><div class='fl'>%s</div></div>"
                              % (b64(face_img(bid, f)), FACE_ZH[f]))
            if (pid, f) in V5.CONN_FACES:
                tags.append(FACE_ZH[f])
        tag = ("连纹面 " + "/".join(tags)) if tags else "无连纹（单面）"
        out.append("<div class='bcard'><div class='top'><b>%s</b><code>%s</code><span class='tag'>%s</span></div>"
                   "<img class='iso' src='data:image/png;base64,%s'>"
                   "<div class='faces'>%s</div></div>"
                   % (zh_of(bid), bid, tag, b64(iso), "".join(faces_html)))
    out.append("</div>")
    out.append("</div></body></html>")

    html = "\n".join(out)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    h = hashlib.sha256(html.encode("utf-8")).hexdigest()
    print("wrote", os.path.join(OUT, "index.html"), len(html), "chars | imgs", html.count("data:image/png;base64,"),
          "| sha256", h)


if __name__ == "__main__":
    main()
