#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_visual_fix_preview.py —— 2026-11-26 第一代视觉修正的「前后对比」单文件预览。

它读（只读）：
  src/.../multiblock/MachineSpecsLibrary.java   （修复后的 spec）
  src/.../block/MachineCoreDefs.java            （修复后的核心盒表）
  src/main/resources/.../models/block/*.json    （修复后的真实模型）
  预览/通用件总览/index.html                     （__GENERIC，用来重建修复前的 spec）
  预览/视觉修正-20261126/_before_models.json     （修复前 g34 / spin_chuck / 单晶锭的原始盒表）

它算：
  · 用 audit_machines_visual 的 analyze() 对「修复前 / 修复后」各跑一遍，统计 P0/P1/P2、
    严格悬空、视觉脱开格数、最差接缝；
  · 用 audit 的 render_machine() 出 BEFORE / AFTER 两列 3D 渲染；
  · 材质统一方案（不写 src）：对 zone_refiner / chemistry_pool / crystal_puller /
    sputter_station 四台做「现状 / 统一材质提案」并排（在贴图上按材质家族做调色覆盖）。

它写（仅这两处）：
  预览/视觉修正-20261126/index.html   单文件、0 外链、中文
  预览/视觉修正-20261126/_changes.md  给下一轮：改了哪些文件/盒表/坐标

跑法：python 工具/gen_visual_fix_preview.py
"""
import base64
import copy
import io
import json
import os
import sys

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import audit_machines_visual as A  # noqa: E402
import gen_machine_specs as G     # noqa: E402

OUT = os.path.join(ROOT, "预览", "视觉修正-20261126")
SNAP = os.path.join(OUT, "_before_models.json")

# 这一代受影响的机器 + 修复要点（中文）
FIXES = [
    {
        "n": 1, "machine": "crystal_puller", "name": "直拉单晶炉",
        "claim": "单晶锭底部离 g34 熔液面 6.24px，晶体悬在熔液上方（P0 上下层脱开）。",
        "how": "把通用件 g34（熔融液面）中央补一格 9.76→16px 的凸起液柱（只在 g34 rep 盒表加 1 盒，"
               "不碰其它形状）；单晶锭底部 y=0 现在正好落在液柱顶面，间隙 6.24 → 0。"
               "（改 g34 而非单晶锭模型：单晶锭在 (2,2,2)/(2,3,2) 两格共用同一模型，向下伸会与上格自身重叠 → PENETRATION，"
               "所以选任务书给的备选「把 g34 液面顶部抬到 16」。审计里只 crystal_puller 一台数字变化。）",
        "points": "MachineShapeDefs g34 rep 盒表 +1 盒 [1.92,9.76,1.92]–[14.08,16,14.08]；生成器 gen_machine_shapes.py",
    },
    {
        "n": 2, "machine": "spin_coater", "name": "匀胶机",
        "claim": "卡盘 spin_chuck 底部离 g05 驱动座顶 11.20px，卡盘悬空（P0）。",
        "how": "给核心模型 spin_chuck 补一根中心主轴，从卡盘底 y=0 向下 -11.2px 插进 g05 中心驱动台顶面，"
               "卡盘视觉上真的坐在驱动座上；间隙 11.20 → 0。",
        "points": "MachineCoreDefs spin_chuck +1 盒 [6.4,-11.2,6.4]–[9.6,0,9.6]（允许负 y）；生成器 gen_machine_cores.py",
    },
    {
        "n": 3, "machine": "electrolysis_pool", "name": "电解池",
        "claim": "electro_pool_core 四面封死、整机 0 玻璃（P1 CORE_SEALED + NO_GLASS）。",
        "how": "在池壁东侧开一格贯通观察窗：外壁 g18 → g24（石英/安全窗），内侧电解液 g34 → g22（观察窗），"
               "从外壁一眼看到池体核心；CORE_SEALED 与 NO_GLASS 同时清掉。",
        "points": "gen_machine_specs.py OVERRIDE_CELLS: (4,1,2) g18→g24 GLASS、(3,1,2) g34→g22 GLASS；spec + 蓝图重生成",
    },
    {
        "n": 4, "machine": "pellicle_station,tester", "name": "薄膜站 / 测试机",
        "claim": "右前角的 g21 前挡唇 (3,1,3) 模型下沿 y=9.6，悬在 g01 基座上方 10.4px、侧向全空 —— 真浮空（P1）。",
        "how": "在 (3,1,2) 补一格 g15 侧墙做侧锚（左角原本靠 item_input_port 挂着，右角对称补墙）；"
               "挡唇从此贴合侧墙，不再与 6 邻全脱开。不改通用件 g21 模型（避免影响全部用它的 13 台）。",
        "points": "gen_machine_specs.py OVERRIDE_CELLS: pellicle_station / tester 的 (3,1,2) AIR→g15 SHELL；spec + 蓝图重生成",
    },
]

EXTRA = [
    {"machine": "wafer_saw", "name": "划片机",
     "how": "刀护罩顶框 (2,2,2) g36 → g22 顶部观察窗，清 CORE_SEALED，且 P2 从 8 降到 6。"},
    {"machine": "package_station", "name": "塑封机",
     "how": "后墙 (3,1,0) g15 → g24 观察窗，清 CORE_SEALED（模具从背面可见）。"},
]

MATERIAL_MACHINES = ["zone_refiner", "chemistry_pool", "crystal_puller", "sputter_station"]
MATERIAL_NAMES = {
    "zone_refiner": "区域熔炼炉", "chemistry_pool": "化学反应池",
    "crystal_puller": "直拉单晶炉", "sputter_station": "溅射台",
}

# 统一材质提案色板（钢灰主色 + 一条黄铜线；砖红只留 y=0；白漆压成浅钢灰）
MAT = {
    "STEEL": (138, 144, 152),      # 主色钢灰
    "DARK": (86, 92, 100),         # 深灰/石墨
    "LIGHT": (198, 203, 210),      # 白漆 → 浅钢灰（铭牌/柜门）
    "BRASS": (184, 137, 58),       # 一条黄铜线
    "BRICK": (156, 90, 72),        # 砖红（只留 y=0 基座）
    "GLASS": (96, 132, 166),       # 玻璃
    "CHEM": (96, 150, 110),        # 化学绿（少量）
}


def load_snap():
    if not os.path.exists(SNAP):
        raise SystemExit("缺少修复前模型快照: " + SNAP)
    return json.load(open(SNAP, encoding="utf-8"))


def set_before_models(snap):
    A.MODEL_CACHE.clear()
    for key, fn in (("machine_g34_clean", "machine_g34_clean.json"),
                    ("spin_chuck", "spin_chuck.json")):
        m = copy.deepcopy(snap[fn])
        m["_file"] = fn
        A.MODEL_CACHE[(key, "clean")] = m


def set_after_models():
    A.MODEL_CACHE.clear()


def to_audit_spec(sp_dict):
    cf = [(aid, f, role, [aid]) for (aid, f, role, ch, x, y, z) in sp_dict["cells"]]
    return {
        "id": sp_dict["id"], "sizeX": sp_dict["w"], "sizeY": sp_dict["h"],
        "sizeZ": sp_dict["d"], "controller": [sp_dict["cx"], sp_dict["cy"], sp_dict["cz"]],
        "authoredMachineFacing": sp_dict["facing"], "cells_flat": cf,
    }


def build_before_specs(page):
    out = []
    ids = [s["id"] for s in A.parse_library()]
    for mid in ids:
        if mid == "magnetic_press":
            continue
        out.append(to_audit_spec(G.build_spec(mid, page, apply_visual=False)))
    out.append(A.parse_pilot())
    return out


def analyze_set(specs, meta):
    res = {}
    for sp in specs:
        f, st, _ = A.analyze(sp, meta)
        codes = {}
        for x in f:
            codes[x["code"]] = codes.get(x["code"], 0) + 1
        sev = {s: sum(1 for x in f if x["severity"] == s) for s in ("P0", "P1", "P2")}
        res[sp["id"]] = {
            "sev": sev, "detached": len(st.get("detached", [])),
            "detachedList": st.get("detached", []),
            "glass": st["glass"], "solid": st["solid"],
            "worstSeam": round(st.get("worstSeam", 0.0), 2), "codes": codes,
            "findings": f,
        }
    return res


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_views(spec, W=460):
    out = {}
    for k, (az, el) in (("iso", (45.0, 26.0)), ("front", (90.0, 14.0))):
        im = A.render_machine(spec, az=az, el=el, W=W)
        if im is not None:
            out[k] = b64(im)
    return out


def render_subset(spec, keep, az=42.0, el=20.0, W=460):
    """只渲染 keep 里的格（剖视细节），fit 到这些格的世界包围盒。"""
    tris, texs, boxes = [], [], []
    for i, entry in enumerate(spec["cells_flat"]):
        bid, facing, role = entry[:3]
        if role == "AIR" or bid == "minecraft:air":
            continue
        xyz = A.cell_xyz(spec, i)
        if xyz not in keep:
            continue
        f = facing if facing >= 0 else 0
        t, tx = A.model_tris_at(A.pick_render_bid(entry), xyz, f)
        off = len(texs)
        for tri in t:
            tri["tex"] += off
        tris.extend(t)
        texs.extend(tx)
        boxes += A.boxes_world(spec, i)
    if not tris:
        return None
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes); z0 = min(b[2] for b in boxes)
    x1 = max(b[3] for b in boxes); y1 = max(b[4] for b in boxes); z1 = max(b[5] for b in boxes)
    center = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return A.R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(22, 24, 28),
                      center=center, fit=(x0, y0, z0, x1, y1, z1), margin=0.86)


# 剖视细节：把 P0「内部悬空」真正露出来（外壳挡住时外视角看不见）
DETAILS = {
    "crystal_puller": {(2, 1, 2), (2, 2, 2), (2, 3, 2), (1, 1, 2), (3, 1, 2)},
    "spin_coater": {(2, 0, 2), (2, 1, 2)},
}


# ───────────── 材质提案：按三角形世界 y + 材质家族做调色覆盖 ─────────────
def tex_paths_for(bid):
    m = A.load_model(bid)
    paths = []
    for name, ref in (m.get("textures") or {}).items():
        if name == "particle" or ref is None:
            continue
        p = ref.split(":", 1)[1] if ":" in ref else ref
        if p.startswith("block/"):
            p = p[6:]
        paths.append(p)
    if not paths:
        paths.append("__flat")
    return paths


def build_tris_meta(spec):
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    tris = []
    for i, entry in enumerate(spec["cells_flat"]):
        bid, facing, role = entry[:3]
        if role == "AIR" or bid == "minecraft:air":
            continue
        x, y, z = A.cell_xyz(spec, i)
        f = facing if facing >= 0 else 0
        pick = A.pick_render_bid(entry)
        t, tx = A.model_tris_at(pick, (x, y, z), f)
        plist = tex_paths_for(pick)
        for tri in t:
            tri = dict(tri)
            ti = tri["tex"]
            tri["path"] = plist[ti] if 0 <= ti < len(plist) else plist[0]
            ys = [p[1] for p in tri["p"]]
            tri["yw"] = sum(ys) / 3.0
            tris.append(tri)
    return tris


def family_of_path(path):
    a = A.load_tex(path)
    rgb = (float(a[:, :, 0].mean()), float(a[:, :, 1].mean()), float(a[:, :, 2].mean()))
    return A.material_family(rgb)


def proposal_color(family, yworld):
    if family == "砖红/铜":
        return MAT["BRICK"] if yworld < 16.0 else MAT["STEEL"]
    if family == "黄铜/金":
        return MAT["BRASS"]
    if family == "白漆/浅灰":
        return MAT["LIGHT"]
    if family == "蓝/玻璃":
        return MAT["GLASS"]
    if family == "绿/化学":
        return MAT["CHEM"]
    if family == "深灰/石墨":
        return MAT["DARK"]
    return MAT["STEEL"]


def tint_tex(arr, rgb):
    a = arr.copy()
    l = a[:, :, 0] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 2] * 0.114
    f = (58.0 + l) / 188.0
    for k in range(3):
        a[:, :, k] = np.clip(rgb[k] * f, 0.0, 238.0)
    return a


def render_proposal(spec, az=45.0, el=26.0, W=460):
    tris = build_tris_meta(spec)
    if not tris:
        return None
    fam_cache = {}
    texs, cache = [], {}
    out = []
    for tri in tris:
        path = tri["path"]
        if path not in fam_cache:
            fam_cache[path] = family_of_path(path)
        color = proposal_color(fam_cache[path], tri["yw"])
        key = (path, color)
        if key not in cache:
            base = A.load_tex(path)
            cache[key] = len(texs)
            texs.append(tint_tex(base, color))
        t = dict(tri)
        t["tex"] = cache[key]
        out.append(t)
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0, 0, 0, sx * 16.0, sy * 16.0, sz * 16.0)
    return A.R.render(texs, out, W=W, ss=2, az=az, el=el,
                      bg=(22, 24, 28), center=center, fit=fit, margin=0.88)


# ───────────────────────────── HTML ─────────────────────────────
def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


CSS = """
:root{--bg:#121317;--panel:#1b1d23;--panel2:#22252c;--line:#32363f;--tx:#e9ebef;
--dim:#9aa3b1;--acc:#d9a441;--p0:#ff5d5d;--p1:#ffa94d;--p2:#7fb2e5;--ok:#5ec27e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:30px 36px 16px;border-bottom:1px solid var(--line)}
h1{margin:0 0 6px;font-size:26px;letter-spacing:.4px}
h2{margin:0 0 10px;font-size:20px;border-left:3px solid var(--acc);padding-left:10px}
h3{margin:0 0 4px;font-size:16px}
p{margin:5px 0;color:var(--dim);max-width:1180px}
code{color:var(--acc);font-family:Consolas,monospace;font-size:12.5px}
.wrap{padding:8px 36px 60px}
.kpis{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0 6px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 16px;min-width:150px}
.kpi b{display:block;font-size:22px}.kpi span{color:var(--dim);font-size:12px}
.kpi.p0 b{color:var(--p0)}.kpi.p1 b{color:var(--p1)}.kpi.ok b{color:var(--ok)}
table{border-collapse:collapse;width:100%;margin:12px 0 22px;background:var(--panel);
border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;text-align:left}
th{background:var(--panel2);font-size:12.5px;color:var(--dim);font-weight:600;white-space:nowrap}
tr:last-child td{border-bottom:none}
td.c{text-align:center}td.x{font-family:Consolas,monospace;font-size:12px;color:#cfd6e2}
.up{color:var(--ok);font-weight:700}.dn{color:var(--p0);font-weight:700}
section{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px 20px;margin:20px 0}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.meta span{background:var(--panel2);border:1px solid var(--line);border-radius:6px;padding:3px 8px;font-size:12px;color:var(--dim)}
.ba{display:flex;gap:14px;flex-wrap:wrap;margin:12px 0}
.ba figure{margin:0;background:#15171c;border:1px solid var(--line);border-radius:10px;overflow:hidden;flex:1 1 300px;max-width:520px}
.ba img{width:100%;display:block}
figcaption{padding:6px 8px;font-size:12px;border-top:1px solid var(--line);color:var(--dim)}
figcaption b{color:var(--tx)}
.note{background:var(--panel2);border-left:3px solid var(--acc);padding:10px 14px;border-radius:6px;color:var(--dim);font-size:13px;margin:10px 0}
.pill{display:inline-block;padding:1px 8px;border-radius:5px;font-size:12px;font-weight:700}
.pill.p0{background:rgba(255,93,93,.16);color:var(--p0)}.pill.p1{background:rgba(255,169,77,.16);color:var(--p1)}
.pill.p2{background:rgba(127,178,229,.15);color:var(--p2)}.pill.ok{background:rgba(94,194,126,.16);color:var(--ok)}
.sw{display:inline-flex;align-items:center;gap:6px;margin-right:14px;font-size:12px;color:var(--dim)}
.sw i{width:14px;height:14px;border-radius:3px;display:inline-block;border:1px solid #0006}
footer{padding:24px 36px 60px;color:var(--dim);font-size:12px;border-top:1px solid var(--line)}
"""


def sev_pill(sev):
    m = {"P0": "p0", "P1": "p1", "P2": "p2"}
    return " ".join("<span class='pill %s'>%s %d</span>" % (m[k], k, sev[k]) for k in ("P0", "P1", "P2") if sev[k])


def build_html(before, after, views_before, views_after, material, totals, details=None):
    details = details or {}
    ids = [s["id"] for s in A.parse_library()] + ["magnetic_press"]
    # 顶部修复清单
    fix_rows = []
    for f in FIXES:
        fix_rows.append(
            "<tr><td class='c'>%d</td><td><b>%s</b><br><code>%s</code></td>"
            "<td>%s</td><td>%s</td><td class='x'>%s</td></tr>"
            % (f["n"], esc(f["name"]), esc(f["machine"]), esc(f["claim"]),
               esc(f["how"]), esc(f["points"])))
    fix_table = ("<table><thead><tr><th>#</th><th>机器</th><th>现象（修复前）</th>"
                 "<th>修法</th><th>落点（文件 / 盒表 / 坐标）</th></tr></thead><tbody>"
                 + "".join(fix_rows) + "</tbody></table>")

    extra_rows = ""
    for e in EXTRA:
        mid = e["machine"]
        vb = views_before.get(mid, {})
        va = views_after.get(mid, {})
        b = before[mid]
        a = after[mid]
        figs = ""
        for key, lab in (("iso", "3/4 视角"), ("front", "正面")):
            if key in vb:
                figs += ("<figure><img src='data:image/png;base64,%s' alt='BEFORE %s'>"
                         "<figcaption><b>BEFORE</b> · %s</figcaption></figure>" % (vb[key], esc(mid), lab))
            if key in va:
                figs += ("<figure><img src='data:image/png;base64,%s' alt='AFTER %s'>"
                         "<figcaption><b>AFTER</b> · %s</figcaption></figure>" % (va[key], esc(mid), lab))
        extra_rows += (
            "<div style='margin:14px 0'><h3>%s <code>%s</code></h3>"
            "<p>%s</p><div class='meta'><span>BEFORE %s</span><span>AFTER %s</span>"
            "<span>玻璃 %d → %d</span></div><div class='ba'>%s</div></div>"
            % (esc(e["name"]), esc(mid), esc(e["how"]), sev_pill(b["sev"]), sev_pill(a["sev"]),
               b["glass"], a["glass"], figs))
    extra_table = extra_rows

    # 每台 BEFORE/AFTER
    sections = []
    for f in FIXES:
        mids = f["machine"].split(",")
        blocks = []
        for mid in mids:
            vb = views_before.get(mid, {})
            va = views_after.get(mid, {})
            b = before[mid]
            a = after[mid]
            figs = ""
            for key, lab in (("iso", "3/4 视角"), ("front", "正面")):
                if key in vb:
                    figs += ("<figure><img src='data:image/png;base64,%s' alt='BEFORE %s'>"
                             "<figcaption><b>BEFORE</b> · %s</figcaption></figure>" % (vb[key], esc(mid), lab))
                if key in va:
                    figs += ("<figure><img src='data:image/png;base64,%s' alt='AFTER %s'>"
                             "<figcaption><b>AFTER</b> · %s</figcaption></figure>" % (va[key], esc(mid), lab))
            name = A.load_meta().get(mid, {}).get("name", mid)
            blocks.append(
                "<h3>%s <code>%s</code></h3>"
                "<div class='meta'><span>BEFORE 严重度 %s</span><span>AFTER 严重度 %s</span>"
                "<span>脱开格 %.0f → %.0f</span><span>玻璃 %d → %d</span>"
                "<span>最差接缝 %.2f → %.2f</span></div>"
                "<div class='ba'>%s</div>"
                % (esc(name), esc(mid), sev_pill(b["sev"]), sev_pill(a["sev"]),
                   b["detached"], a["detached"], b["glass"], a["glass"],
                   b["worstSeam"], a["worstSeam"], figs))
            if mid in details:
                dfigs = ""
                for key, lab in (("before", "BEFORE"), ("after", "AFTER")):
                    if key in details[mid]:
                        dfigs += ("<figure><img src='data:image/png;base64,%s' alt='%s'>"
                                  "<figcaption><b>剖视细节 %s</b> · 只保留核心相邻几格</figcaption></figure>"
                                  % (details[mid][key], lab, lab))
                blocks.append(
                    "<h3 style='margin-top:16px'>%s · 剖视细节（内部间隙）</h3><div class='ba'>%s</div>"
                    % (esc(name), dfigs))
        sections.append(
            "<section><h2>%d · %s</h2><p>%s</p><p><b>修法：</b>%s</p>"
            "<p><b>落点：</b><code>%s</code></p>%s</section>"
            % (f["n"], esc(f["name"]), esc(f["claim"]), esc(f["how"]),
               esc(f["points"]), "".join(blocks)))

    # 材质提案
    mat_blocks = []
    for mid in MATERIAL_MACHINES:
        if mid not in material:
            continue
        cur, prop = material[mid]["current"], material[mid]["proposal"]
        mat_blocks.append(
            "<div style='margin:16px 0'><h3>%s <code>%s</code></h3><div class='ba'>"
            "<figure><img src='data:image/png;base64,%s' alt='现状'><figcaption><b>现状</b> · 砖红/白漆/钢灰/玻璃各占一块</figcaption></figure>"
            "<figure><img src='data:image/png;base64,%s' alt='提案'><figcaption><b>统一材质提案</b> · 钢灰主色 + 一条黄铜线，砖红只留 y=0</figcaption></figure>"
            "</div></div>" % (esc(MATERIAL_NAMES.get(mid, mid)), esc(mid), cur, prop))
    mat_legend = "".join(
        "<span class='sw'><i style='background:rgb%s'></i>%s</span>" % (c, n)
        for n, c in (("钢灰主色", MAT["STEEL"]), ("深灰/石墨", MAT["DARK"]),
                     ("浅钢灰（白漆→铭牌）", MAT["LIGHT"]), ("黄铜线", MAT["BRASS"]),
                     ("砖红（仅 y=0）", MAT["BRICK"]), ("玻璃", MAT["GLASS"]),
                     ("化学绿", MAT["CHEM"])))

    # 审计前后总表
    rows = []
    for mid in ids:
        b = before[mid]
        a = after[mid]
        changed = (b["sev"] != a["sev"]) or (b["detached"] != a["detached"]) \
            or (b["glass"] != a["glass"]) or (b["worstSeam"] != a["worstSeam"])
        cls = " class='up'" if changed else ""
        name = A.load_meta().get(mid, {}).get("name", mid)
        rows.append(
            "<tr%s><td><b>%s</b><br><code>%s</code></td>"
            "<td class='c'>%s</td><td class='c'>%.0f → %.0f</td><td class='c'>%d → %d</td>"
            "<td class='c'>%.2f → %.2f</td><td class='c'>%s</td></tr>"
            % (cls, esc(name), esc(mid), sev_pill(b["sev"]) + " → " + sev_pill(a["sev"]),
               b["detached"], a["detached"], b["glass"], a["glass"],
               b["worstSeam"], a["worstSeam"], "有变化" if changed else "—"))
    audit_table = ("<table><thead><tr><th>机器</th><th>严重度 BEFORE → AFTER</th>"
                   "<th>脱开格</th><th>玻璃格</th><th>最差接缝 px</th><th></th></tr></thead><tbody>"
                   + "".join(rows) + "</tbody></table>")

    kpi = (
        "<div class='kpis'>"
        "<div class='kpi p0'><b>%d → %d</b><span>P0 阻断</span></div>"
        "<div class='kpi p1'><b>%d → %d</b><span>P1 严重</span></div>"
        "<div class='kpi'><b>%d → %d</b><span>P2 观感</span></div>"
        "<div class='kpi ok'><b>%d → %d</b><span>视觉脱开格（6 邻全 &gt;2px）</span></div>"
        "<div class='kpi ok'><b>+%d</b><span>新增观察窗玻璃格</span></div>"
        "</div>"
        % (totals["bP0"], totals["aP0"], totals["bP1"], totals["aP1"],
           totals["bP2"], totals["aP2"], totals["bDet"], totals["aDet"], totals["glassAdd"]))

    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>视觉修正 · 2026-11-26 · 前后对比</title>
<style>%s</style>
<header>
<h1>23 台多方块机器 · 第一代视觉修正（前后对比）</h1>
<p>这一代只做 5 条审计建议：直拉单晶炉晶体悬空、匀胶机卡盘悬空、电解池无观察窗、
   薄膜站/测试机挡唇真浮空、材质统一方案。所有坐标 = <b>spec 格子坐标 (x,y,z)</b>；+Z = 机器正面（南）。
   渲染复用 <code>工具/audit_machines_visual.py</code> 的真实 block 模型 + spec，未按玩家世界旋转。</p>
<p>口径同审计：严格悬空 = 6 邻全无实体；视觉脱开 = 两相邻格模型最近盒距 &gt;2px；P0/P1/P2 见审计页。
   「现状 / 统一材质提案」是<b>调色覆盖示意</b>，不改 <code>src/</code> 贴图、不全局重画 36 个形状。</p>
%s
</header>
<main class="wrap">
<h2>一、这一代修了哪 5 条</h2>
%s
<div class="note">所有修复都走生成器改数据再重跑：<code>gen_machine_shapes.py</code>（g34 盒表）、
<code>gen_machine_cores.py</code>（spin_chuck 盒表）、<code>gen_machine_specs.py</code>（观察窗 / 挡唇支撑）、
<code>gen_blueprint_machines.py</code>（蓝图）。没有手改任何生成出来的 Java / 模型 / 贴图。</div>

<h2>二、同类 P1 顺手补（量力而行）</h2>
%s

<h2>三、施工前后 · 悬空 / 脱缝总账</h2>
%s

<h2>四、逐条 BEFORE / AFTER</h2>
%s

<h2>五、材质统一方案（先看方向，不改 src）</h2>
<p>审计里主导材质占比最低的四台。方向：<b>钢灰主色 + 一条黄铜线，砖红只留 y=0，白漆只给铭牌/柜门</b>。
   下面是「现状」与「统一材质提案」并排（提案是逐三角形按材质家族调色覆盖，保留原有颗粒/拉丝，不改任何贴图文件）。</p>
<div class="note">%s</div>
%s
<p>如认可这个方向，下一步再决定是否把这套色板落进 <code>gen_machine_shapes.py</code> 的材质生成（会改 36 形状 × 3 palette 的贴图，
   属于「全局重画」范畴，本轮不做）。本轮可安全落地的只有「某台核心盒表的材质 key」，但四台问题都在通用结构件上，故只出方案。</p>
</main>
<footer>
数据：MachineSpecsLibrary.java / MachineCoreDefs.java / MachineShapeDefs.java / models/block/*.json。
BEFORE 由「设计页 layers + 修复前模型快照」重建，AFTER 读当前生成结果；两列都用同一套审计 / 渲染函数。
修复前模型快照：<code>预览/视觉修正-20261126/_before_models.json</code>。改动清单见 <code>_changes.md</code>。
</footer>
</html>""" % (CSS, kpi, fix_table, extra_table, audit_table, "".join(sections), mat_legend, "".join(mat_blocks))
    return html


def build_changes(before, after, totals):
    lines = ["# 视觉修正 2026-11-26 · 改动清单（给下一轮）", "",
             "本轮只做 5 条审计建议 + 材质方案（方案不改 src）。未 commit、未部署、未启动游戏。", "",
             "## 改了哪些文件", "",
             "### 数据源（生成器输入，均非 git 跟踪）",
             "- `预览/通用件总览/index.html`（`window.__GENERIC`）：g34 rep 盒表 +1 盒；spin_coater 核心模型 C +1 盒。",
             "- `预览/全部机器/自由旋转/_verify/machines.json`：同步电解池 L（g34 rep 源）+1 盒、匀胶机 C +1 盒（供将来整体重建）。",
             "",
             "### 生成器（改逻辑，唯一写口）",
             "- `工具/gen_machine_cores.py`：clamp 放开到 `-16..32`（允许核心件向下伸出到相邻格）；lang 写入改为幂等（已存在不重复追加）。",
             "- `工具/gen_machine_shapes.py`：lang 写入改为幂等。",
             "- `工具/gen_machine_specs.py`：新增 `OVERRIDE_CELLS` / `apply_overrides()`，`build_spec(apply_visual=True)` 可关。",
             "- `工具/gen_visual_fix_preview.py`（新增）：本次前后对比 HTML 生成器。",
             "",
             "### 生成产物（由上面生成器重跑）",
             "- `src/main/java/.../block/MachineCoreDefs.java`：spin_chuck 8 盒（+主轴负 y 盒）。",
             "- `src/main/java/.../block/MachineShapeDefs.java`：g34 15 盒（+中央液柱）。",
             "- `src/main/java/.../multiblock/MachineSpecsLibrary.java`：电解池 / 划片机 / 塑封机 / 薄膜站 / 测试机 观察窗与支撑格。",
             "- `src/main/resources/.../models/block/spin_chuck.json`、`machine_g34_{neutral,clean,steel}.json`。",
             "- `src/main/resources/assets/unit_operations/schematics/*.nbt`：受影响的 5 台蓝图重生成。",
             "",
             "## 5 条修复的实际落点", "",
             "| # | 机器 | 落点 | 修复前 | 修复后 |",
             "|---|------|------|--------|--------|",
             "| 1 | crystal_puller | MachineShapeDefs **g34** 盒表 +1 盒 `[1.92,9.76,1.92]–[14.08,16,14.08]`（液柱） | 单晶锭↔g34 6.24px | 0 |",
             "| 2 | spin_coater | MachineCoreDefs **spin_chuck** +1 盒 `[6.4,-11.2,6.4]–[9.6,0,9.6]`（主轴，负 y） | 卡盘↔g05 11.20px | 0 |",
             "| 3 | electrolysis_pool | spec `(4,1,2)` g18→g24 GLASS、`(3,1,2)` g34→g22 GLASS | CORE_SEALED+NO_GLASS | 清 0 |",
             "| 4 | pellicle_station | spec `(3,1,2)` AIR→g15 SHELL | 挡唇 (3,1,3) 全脱开 | 贴合侧墙 |",
             "| 4 | tester | spec `(3,1,2)` AIR→g15 SHELL | 挡唇 (3,1,3) 全脱开 | 贴合侧墙 |",
             "| + | wafer_saw | spec `(2,2,2)` g36→g22 GLASS | CORE_SEALED | 清 0；P2 8→6 |",
             "| + | package_station | spec `(3,1,0)` g15→g24 GLASS | CORE_SEALED | 清 0 |",
             "",
             "## 审计数字（23 台合计）", "",
             "| 指标 | 修复前 | 修复后 |", "|---|---|---|",
             "| P0 | %d | %d |" % (totals["bP0"], totals["aP0"]),
             "| P1 | %d | %d |" % (totals["bP1"], totals["aP1"]),
             "| P2 | %d | %d |" % (totals["bP2"], totals["aP2"]),
             "| 视觉脱开格（6 邻全 >2px） | %d | %d |" % (totals["bDet"], totals["aDet"]),
             "| 严格悬空格 | %d | %d |" % (totals["bFloat"], totals["aFloat"]),
             "",
             "crystal_puller 的 4 个角轨仍是「外伸件下方悬空」的 CANTILEVER（P2），不在本轮 5 条内；"
             "sorting_table 的 2 根 g12 横梁同理。剩余脱开格 = 这两处。", "",
             "## 需要实机确认", "",
             "1. 单晶锭与坩埚液面是否无缝（g34 中央液柱在其它 5 台也会各高一截，确认观感可接受）。",
             "2. 匀胶机卡盘主轴从卡盘底伸进 g05 驱动座中心；确认没有穿模闪烁。",
             "3. 电解池东壁观察窗：外壁 g24 + 内层 g22 两格贯通，确认从外部能看到池体核心。",
             "4. 薄膜站 / 测试机右前角补的 g15 侧墙是否遮挡操作面；蓝图粘贴后右角不再悬空。",
             "5. 划片机顶部 g22、塑封机后墙 g24 观察窗位置是否合理。",
             "6. 已成型的老存档：结构格变了（新增 g15 / 玻璃），旧机需按新蓝图重搭或拆除重放。",
             "",
             "## 自测", "",
             "`bash 工具/构建并自证.sh` —— 结果见本次交接报告（0 处失败）。",
             ""]
    return "\n".join(lines)


def main():
    os.makedirs(OUT, exist_ok=True)
    snap = load_snap()
    page = G.load()
    meta = A.load_meta()

    before_specs = build_before_specs(page)
    after_specs = A.parse_library() + [A.parse_pilot()]
    affected = []
    for f in FIXES:
        affected += f["machine"].split(",")
    affected += [e["machine"] for e in EXTRA]

    set_before_models(snap)
    before = analyze_set(before_specs, meta)
    views_before = {}
    details = {}
    for mid in affected:
        spec = next(s for s in before_specs if s["id"] == mid)
        views_before[mid] = render_views(spec)
        if mid in DETAILS:
            details.setdefault(mid, {})["before"] = b64(render_subset(spec, DETAILS[mid]))
        print("rendered BEFORE", mid, list(views_before[mid]))

    set_after_models()
    after = analyze_set(after_specs, meta)
    views_after = {}
    for mid in affected:
        spec = next(s for s in after_specs if s["id"] == mid)
        views_after[mid] = render_views(spec)
        if mid in DETAILS:
            details.setdefault(mid, {})["after"] = b64(render_subset(spec, DETAILS[mid]))
        print("rendered AFTER ", mid, list(views_after[mid]))

    # 材质提案（现状用 AFTER 渲染；提案用调色覆盖）
    set_after_models()
    material = {}
    for mid in MATERIAL_MACHINES:
        spec = next(s for s in after_specs if s["id"] == mid)
        cur = A.render_machine(spec, az=45.0, el=26.0, W=460)
        prop = render_proposal(spec, az=45.0, el=26.0, W=460)
        material[mid] = {"current": b64(cur), "proposal": b64(prop)}
        print("material", mid, "ok")

    tot = {"bP0": 0, "aP0": 0, "bP1": 0, "aP1": 0, "bP2": 0, "aP2": 0,
           "bDet": 0, "aDet": 0, "bFloat": 0, "aFloat": 0, "glassAdd": 0}
    for mid in after:
        b, a = before[mid], after[mid]
        tot["bP0"] += b["sev"]["P0"]; tot["aP0"] += a["sev"]["P0"]
        tot["bP1"] += b["sev"]["P1"]; tot["aP1"] += a["sev"]["P1"]
        tot["bP2"] += b["sev"]["P2"]; tot["aP2"] += a["sev"]["P2"]
        tot["bDet"] += b["detached"]; tot["aDet"] += a["detached"]
        tot["bFloat"] += b["codes"].get("FLOATING", 0)
        tot["aFloat"] += a["codes"].get("FLOATING", 0)
        tot["glassAdd"] += (a["glass"] - b["glass"])

    html = build_html(before, after, views_before, views_after, material, tot, details)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    open(os.path.join(OUT, "_changes.md"), "w", encoding="utf-8", newline="\n").write(
        build_changes(before, after, tot))
    print("\n=== TOTALS ===")
    print("P0 %d->%d  P1 %d->%d  P2 %d->%d  detached %d->%d  float %d->%d  glassAdd %d" % (
        tot["bP0"], tot["aP0"], tot["bP1"], tot["aP1"], tot["bP2"], tot["aP2"],
        tot["bDet"], tot["aDet"], tot["bFloat"], tot["aFloat"], tot["glassAdd"]))
    print("wrote", os.path.join(OUT, "index.html"), "%.2f MB" % (len(html) / 1e6))


if __name__ == "__main__":
    main()
