#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/第四代-重做-20261227/_shared/merge_preview.py —— 把 23 台机器的 _work/<mid>/ 产出合并成一份单文件 HTML 预览 + 总 _plan.md。

跑法（工程根目录）：python 预览/第四代-重做-20261227/_shared/merge_preview.py
产物：
  预览/第四代-重做-20261227/index.html   （单文件、0 外链、离线可开）
  预览/第四代-重做-20261227/_plan.md     （总层图 + 设计说明）
"""
import base64
import html
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_ROOT = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (HERE, os.path.join(ROOT, "工具")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kit  # noqa: E402

MIDS = [
    "zone_refiner", "crystal_puller", "chemistry_pool", "electrolysis_pool", "arc_furnace",
    "wafer_saw", "polisher", "clean_station", "furnace_station", "spin_coater",
    "develop_station", "etch_station", "strip_station", "inspect_station", "mask_writer",
    "sputter_station", "pellicle_station", "die_attacher", "wire_bonder", "package_station",
    "tester", "sorting_table", "magnetic_press",
]

FAMILY = {
    "zone_refiner": "熔炉族", "crystal_puller": "熔炉族", "arc_furnace": "熔炉族", "furnace_station": "熔炉族",
    "chemistry_pool": "池族", "electrolysis_pool": "池族",
    "etch_station": "腔体族", "strip_station": "腔体族", "sputter_station": "腔体族",
    "clean_station": "湿法/前道族", "develop_station": "湿法/前道族", "spin_coater": "湿法/前道族", "polisher": "湿法/前道族",
    "inspect_station": "检测/测试族", "tester": "检测/测试族", "sorting_table": "检测/测试族",
    "die_attacher": "后道族", "wire_bonder": "后道族", "package_station": "后道族",
    "wafer_saw": "独立工位", "mask_writer": "独立工位", "pellicle_station": "独立工位", "magnetic_press": "独立工位",
}

ROLE_ZH = {"CONTROLLER": "中控台 K", "FE": "FE", "STRESS": "应力", "ITEM_IN": "物品进", "ITEM_OUT": "物品出",
           "FLUID_IN": "液体进", "FLUID_OUT": "液体出", "GAS": "气体口", "HEAT": "热源格", "GAS_CHAMBER": "气体收集室"}


def b64jpeg(path, quality=85):
    """把 640×640 渲染图（PNG）转成 JPEG(q=85) 内嵌 data URI：体积约为 PNG 的 1/3~1/4，观感几乎无差。"""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def img_tag(uri, alt, cls=None, lazy=True):
    """有图 → <img>；缺图 → 明确占位框（不产生坏图）。"""
    if uri:
        return "<img src='%s' alt='%s'%s%s>" % (
            uri, html.escape(alt, quote=True),
            (" class='%s'" % cls) if cls else "",
            " loading='lazy' decoding='async'" if lazy else "")
    return "<div class='ph'>缺图：%s</div>" % html.escape(alt)


def md_to_html(text):
    """极简 markdown → HTML：标题 / 无序列表 / 有序列表 / 粗体 / 行内代码 / 代码块 / 表格 / 段落。"""
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    i = 0
    in_code = False
    code_buf = []
    list_tag = None
    table_buf = []
    para = []

    def flush_para():
        if para:
            out.append("<p>%s</p>" % inline(" ".join(para)))
            para.clear()

    def flush_list():
        nonlocal list_tag
        if list_tag:
            out.append("</%s>" % list_tag)
            list_tag = None

    def flush_table():
        if table_buf:
            rows = [r for r in table_buf if not re.match(r"^\s*\|?\s*:?-{2,}", r)]
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            t = ["<table>"]
            for ri, row in enumerate(cells):
                tag = "th" if ri == 0 else "td"
                t.append("<tr>" + "".join("<%s>%s</%s>" % (tag, inline(c), tag) for c in row) + "</tr>")
            t.append("</table>")
            out.append("\n".join(t))
            table_buf.clear()

    def inline(s):
        s = html.escape(s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        return s

    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith("```"):
            flush_para(); flush_list(); flush_table()
            if not in_code:
                in_code = True; code_buf = []
            else:
                in_code = False
                out.append("<pre>%s</pre>" % html.escape("\n".join(code_buf)))
            i += 1
            continue
        if in_code:
            code_buf.append(ln)
            i += 1
            continue
        if ln.strip().startswith("|") and ln.count("|") >= 2:
            flush_para(); flush_list()
            table_buf.append(ln)
            i += 1
            continue
        else:
            flush_table()
        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            flush_para(); flush_list()
            lv = min(len(m.group(1)) + 1, 5)
            out.append("<h%d>%s</h%d>" % (lv, inline(m.group(2)), lv))
            i += 1
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", ln)
        if m:
            flush_para()
            if list_tag != "ul":
                flush_list(); out.append("<ul>"); list_tag = "ul"
            out.append("<li>%s</li>" % inline(m.group(1)))
            i += 1
            continue
        m = re.match(r"^\s*\d+[.)]\s+(.*)$", ln)
        if m:
            flush_para()
            if list_tag != "ol":
                flush_list(); out.append("<ol>"); list_tag = "ol"
            out.append("<li>%s</li>" % inline(m.group(1)))
            i += 1
            continue
        if not ln.strip():
            flush_para(); flush_list()
            i += 1
            continue
        para.append(ln.strip())
        i += 1
    flush_para(); flush_list(); flush_table()
    return "\n".join(out)


def kit_gallery():
    """32 件新通用件 v3 单件渲染图。"""
    import render as RD
    cards = []
    for p in kit.PARTS:
        pid = p["pid"]
        fin = p["base_fin"]
        c = {"tok": p["token"], "kind": "kit", "pid": pid, "fin": fin, "facing": 0}
        try:
            im = RD.render_cells({(0, 0, 0): c}, [], (1, 1, 1), az=45.0, el=26.0, W=168, margin=0.92)
            buf = io.BytesIO()
            im.convert("RGB").save(buf, "JPEG", quality=85, optimize=True)
            uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception as e:  # noqa: BLE001
            uri = ""
            print("gallery fail", pid, e)
        conn = "、".join("%s(%s)" % (k[0].upper(), v) for k, v in p["conn"].items()) or "—"
        tokens = p["token"]
        if p["fins"]:
            tokens += " · 饰面 " + "/".join(kit.FINISHES)
        if p["facing"] == "4":
            tokens += " · 4 向"
        cards.append(
            "<div class='kc'>%s<div class='kn'><b>%s</b> <code>%s</code><span>%s</span></div>"
            "<div class='kd'>%s</div><div class='km'>%d 盒 · 连纹 %s</div></div>"
            % (img_tag(uri, p["zh"] + " " + p["token"]), html.escape(p["zh"]), html.escape(p["token"]),
               html.escape(p["en"]), html.escape(p["desc"]), len(p["boxes"]), html.escape(conn)))
    return "\n".join(cards)


CSS = """
:root{--bg:#0e1114;--panel:#161b20;--panel2:#1c232a;--line:#2a333c;--tx:#e9edf0;--dim:#93a0ad;--acc:#d9a441;--acc2:#6fb3c9}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
a{color:inherit}
header{padding:30px 32px 22px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#141a20,#0e1114)}
h1{margin:0 0 8px;font-size:25px}
.sub{color:var(--dim);font-size:13px;max-width:1200px}
.badges{margin-top:12px;display:flex;flex-wrap:wrap;gap:8px}
.badge{font-size:12px;border:1px solid var(--line);border-radius:20px;padding:2px 10px;color:var(--acc)}
.badge.ok{color:#7fc98a}
.badge.warn{color:#e08b5a}
nav.top{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:2px;padding:8px 24px;background:rgba(14,17,20,.94);border-bottom:1px solid var(--line);backdrop-filter:blur(6px)}
nav.top a{text-decoration:none;font-size:12px;padding:4px 9px;border-radius:4px;border:1px solid transparent;color:var(--dim)}
nav.top a:hover{color:var(--tx);border-color:var(--line);background:var(--panel)}
.wrap{max-width:1540px;margin:0 auto;padding:0 22px 70px}
h2{margin:34px 0 12px;font-size:19px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0;font-size:18px}
h4{margin:14px 0 6px;font-size:14px;color:var(--acc)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:12px 0 6px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.stat .n{font-size:24px;font-weight:700;color:var(--acc)}
.stat .l{font-size:12px;color:var(--dim)}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
.fam{margin:22px 0 6px;font-size:13px;color:var(--acc2);letter-spacing:.06em}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:1100px){.cards{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden;display:flex;flex-direction:column}
.card .hd{padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line)}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{float:right;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.card .pitch{color:var(--dim);font-size:13px;margin-top:3px}
.views{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--line);background:#11161b}
.views .col{padding:8px}
.views .col+.col{border-left:1px solid var(--line)}
.views .lab{font-size:11px;color:var(--dim);margin-bottom:4px}
.views img{width:100%;display:block;border-radius:8px}
.body{padding:10px 16px 16px}
.body .md{font-size:13px}
.body .md h2,.body .md h3,.body .md h4{margin:10px 0 4px;border-left:none;padding-left:0;font-size:13px;color:var(--acc)}
.body .md p{margin:4px 0}
.body .md ul,.body .md ol{margin:4px 0 4px 18px;padding:0}
.body .md pre{background:#0d1114;border:1px solid var(--line);border-radius:6px;padding:8px;font-size:11px;overflow:auto;line-height:1.35;max-height:300px}
.body .md code{font-family:Consolas,monospace;font-size:.92em;color:#e9dcc0;background:rgba(255,255,255,.05);padding:1px 5px;border-radius:2px}
.body .md table{border-collapse:collapse;margin:6px 0;font-size:12px}
.body .md td,.body .md th{border:1px solid var(--line);padding:2px 7px}
.meta{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 8px}
.pill{font-size:11px;border:1px solid var(--line);border-radius:20px;padding:1px 8px;color:var(--dim)}
.pill b{color:var(--tx);font-weight:600}
details{border-top:1px dashed var(--line);padding:6px 0;font-size:12px}
details summary{cursor:pointer;color:var(--dim)}
details pre{background:#0d1114;border:1px solid var(--line);border-radius:6px;padding:8px;overflow:auto;font-size:11px;line-height:1.3}
.kgal{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}
.kc{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px;display:flex;flex-direction:column;gap:4px}
.kc img{width:100%;height:auto;display:block;background:#11161b;border-radius:6px}
.kn{font-size:12px;overflow-wrap:anywhere}
.kn code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.kn span{display:block;color:var(--dim);font-size:11px}
.kd{font-size:11px;color:var(--dim);line-height:1.45;overflow-wrap:anywhere}
.km{font-size:11px;color:var(--acc2);overflow-wrap:anywhere}
.warnbox{background:#2a1f16;border:1px solid #5a3a22;color:#e8b48a;border-radius:8px;padding:10px 14px;margin:10px 0}
.ph{display:flex;align-items:center;justify-content:center;min-height:120px;background:#11161b;border:1px dashed var(--line);border-radius:6px;color:var(--dim);font-size:12px;padding:8px;text-align:center}
.card .hd,.card .body,.card .pitch,.card p{overflow-wrap:anywhere}
.views .col{min-width:0}
.views img{height:auto}
.body .md h5{margin:8px 0 3px;font-size:13px;color:var(--acc)}
h2[id],div.fam[id]{scroll-margin-top:56px}
nav.top .sep{width:1px;background:var(--line);margin:2px 6px}
nav.top a.grp{color:var(--acc2)}
details{max-width:100%}
details pre{max-width:100%}
@media(max-width:720px){
  header{padding:20px 14px 16px}
  h1{font-size:20px}
  .wrap{padding:0 12px 52px}
  nav.top{padding:6px 10px;gap:2px}
  nav.top a{font-size:11px;padding:3px 7px}
  .cards{grid-template-columns:1fr}
  .kgal{grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}
}
@media(max-width:460px){
  .views{grid-template-columns:1fr}
  .views .col+.col{border-left:none;border-top:1px solid var(--line)}
  .principles{grid-template-columns:1fr}
}
"""


def build():
    entries = []
    missing = []
    for mid in MIDS:
        d = os.path.join(OUT_ROOT, "_work", mid)
        sj = os.path.join(d, "out", "summary.json")
        if not os.path.isfile(sj) or not json.load(open(sj, encoding="utf-8")).get("ok"):
            missing.append(mid)
            entries.append((mid, None))
            continue
        s = json.load(open(sj, encoding="utf-8"))
        design = ""
        dp = os.path.join(d, "design.md")
        if os.path.isfile(dp):
            design = open(dp, encoding="utf-8").read()
        views = {}
        for k in ("main", "back"):
            vp = os.path.join(d, "out", "%s_%s.png" % (mid, k))
            if os.path.isfile(vp):
                views[k] = b64jpeg(vp, quality=85)
        entries.append((mid, dict(s=s, design=design, views=views)))

    ok_entries = [(m, e) for m, e in entries if e]
    total_special = sum(len(e["s"].get("special_parts", [])) for _, e in ok_entries)
    total_boxes = sum(e["s"].get("stats", {}).get("n_boxes", 0) for _, e in ok_entries)
    total_solid = sum(e["s"].get("stats", {}).get("n_solid", 0) for _, e in ok_entries)
    pid_usage = {}
    for _, e in ok_entries:
        for pid, n in e["s"].get("stats", {}).get("pid_cnt", {}).items():
            if pid in kit.PART:
                pid_usage[pid] = pid_usage.get(pid, 0) + n
    special_usage = {}
    for _, e in ok_entries:
        for sp in e["s"].get("special_parts", []):
            special_usage[sp["zh"] or sp["pid"]] = special_usage.get(sp["zh"] or sp["pid"], 0) + 1

    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>工法 · 新一系 · 23 台机器</title><style>%s</style></head><body>" % CSS)
    A.append("<header><div class='wrap'><h1>机械动力：工法 · 新一系（全新通用机件 25 件 + 专属特殊件 · 每台一个子 agent 从 0 重新设计）</h1>"
             "<div class='sub'>2026-12-27 · 23 台（22 台库机 + 磁场取向压机）· 完全脱离旧框架（旧 v4 / v4g / 上一轮 v3 全部不用）→ "
             "<b>全新的通用机件 25 件（机架/开孔/容器/管路仪控/驱动运动/热电母排/台面界面，全新件类·命名·token·造型·贴图，自带连纹）</b> + 每台 2–6 件专属特殊部件；"
             "尺寸/布局/端口完全自由；只读预览（未改 src / 未构建 / 未部署 / 未 commit）</div>"
             "<div class='badges'><span class='badge ok'>完成 %d / 23 台</span>"
             "<span class='badge'>新通用机件 25 件</span>"
             "<span class='badge'>专属特殊件 %d 件</span>"
             "<span class='badge'>总非空气格 %d · 模型盒子 %d</span>"
             "<span class='badge warn'>每件每面 16×16 独立手绘 · 连纹 16 mask 全审 · 无悬空校验</span></div></div></header>"
             % (len(ok_entries), total_special, total_solid, total_boxes))
    fams = []
    for mid in MIDS:
        f = FAMILY[mid]
        if f not in fams:
            fams.append(f)
    nav_links = ["<a href='#rules'>口径</a>", "<a href='#kit'>新通用机件图鉴</a>", "<a href='#machines'>23 台机器</a>",
                 "<span class='sep'></span>"]
    for fi, fam in enumerate(fams):
        nav_links.append("<a class='grp' href='#fam-%d'>%s</a>" % (fi, html.escape(fam)))
    A.append("<nav class='top'>%s</nav><div class='wrap'>" % "".join(nav_links))

    A.append("<h2 id='rules'>一、这一版的口径</h2>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>不是整块方块堆</b>：每格是 3–7 个轴对齐子盒子组成的造型件（有凹凸、剪影、读得出功能），不再用 16³ 整块拼。</div>"
             "<div class='pr'><b>新通用机件 25 件</b>：6 件可换饰面（porcelain/olive/steel/graphite/brick）+ 19 件固定材质；没有通用功能头（工作头一律专属件）；"
             "每台可叠加自己的专属特殊部件，控制零件总数不爆炸。</div>"
             "<div class='pr'><b>贴图从设计之初就合并连纹</b>：相邻同 id 自动并纹去描边（像 Create 机壳）；主外露面 16|16 平铺无缝；"
             "底纹 = 原版铁块式小色阶（2×2 明暗簇），无孤立噪点、拼接不突兀。</div>"
             "<div class='pr'><b>每面精心手绘</b>：每件 × 每饰面 × 6 面独立设计，不复制 / 不拉伸 / 不镜像 / 不跨件共用（校验器强制六面互不雷同）。</div>"
             "<div class='pr'><b>不悬空</b>：方块层 6 邻连地单连通；建模层所有盒子面贴面/重叠连到触地盒（悬空 0）。</div>"
             "<div class='pr'><b>游戏性优先</b>：无意义观察窗直接放弃（只保留真有东西要看的腔体/炉膛/池子窗）；"
             "第一层 y=0 前沿一排 物品进 · K · 物品出（外侧净空）；FE/应力/气/液口 y≥1 侧墙。</div>"
             "</div>")

    A.append("<h2 id='kit'>二、新通用机件图鉴（%d 件 · 单件渲染）</h2>" % len(kit.PARTS))
    A.append("<div class='kgal'>%s</div>" % kit_gallery())

    A.append("<h2 id='machines'>三、23 台机器</h2>")
    if missing:
        A.append("<div class='warnbox'>尚未完成：%s</div>" % "、".join(missing))
    for fi, fam in enumerate(fams):
        fam_mids = [m for m in MIDS if FAMILY[m] == fam]
        fam_done = sum(1 for m in fam_mids if any(x == m and e for x, e in entries))
        A.append("<div class='fam' id='fam-%d'>%s · %d 台（完成 %d）· %s</div>" % (fi, html.escape(fam), len(fam_mids), fam_done, " / ".join(fam_mids)))
        A.append("<div class='cards'>")
        for mid in fam_mids:
            ent = next((e for m, e in entries if m == mid), None)
            if not ent:
                A.append("<div class='card'><div class='hd'><h3>%s</h3><div class='id'>%s · 待完成</div></div>"
                         "<div class='views'><div class='col'><div class='lab'>前右 3/4</div><div class='ph'>缺图：%s 尚未渲染</div></div>"
                         "<div class='col'><div class='lab'>后左 3/4</div><div class='ph'>缺图：%s 尚未渲染</div></div></div></div>"
                         % (mid, mid, mid, mid))
                continue
            s = ent["s"]
            st = s.get("stats", {})
            size = st.get("size", [0, 0, 0])
            roles = []
            for r in ("CONTROLLER",) + ("FE", "STRESS", "ITEM_IN", "ITEM_OUT", "FLUID_IN", "FLUID_OUT", "GAS", "HEAT", "GAS_CHAMBER"):
                if r in st.get("roles", {}):
                    roles.append("<span class='pill'><b>%s</b> %s</span>" % (ROLE_ZH.get(r, r), " ".join("(%d,%d,%d)" % tuple(p) for p in st["roles"][r])))
            sps = s.get("special_parts", [])
            sp_html = "、".join("%s<code>%s</code>" % (html.escape(x["zh"]), html.escape(x["token"])) for x in sps) or "（纯通用件组合）"
            usage = s.get("stats", {}).get("pid_cnt", {})
            use_zh = []
            for pid, n in sorted(usage.items(), key=lambda kv: -kv[1]):
                if pid in kit.PART:
                    use_zh.append("%s×%d" % (kit.PART[pid]["zh"], n))
                else:
                    sp = next((x for x in sps if x["pid"] == pid), None)
                    use_zh.append("%s×%d" % (sp["zh"] if sp and sp["zh"] else pid, n))
            A.append("<div class='card'>")
            A.append("<div class='hd'><span class='tag'>%s</span><h3>%s <span class='id'>%s / %s</span></h3>"
                     "<div class='pitch'>%s</div></div>"
                     % (html.escape(FAMILY[mid]), html.escape(s.get("zh", mid)), html.escape(mid),
                        html.escape(s.get("en", "")), html.escape(s.get("pitch", ""))))
            zh = s.get("zh", mid)
            A.append("<div class='views'>")
            A.append("<div class='col'><div class='lab'>前右 3/4（az=45° el=26°）</div>%s</div>"
                     % img_tag(ent["views"].get("main", ""), "%s 前右 3/4 视图" % zh))
            A.append("<div class='col'><div class='lab'>后左 3/4（az=135° el=22°）</div>%s</div>"
                     % img_tag(ent["views"].get("back", ""), "%s 后左 3/4 视图" % zh))
            A.append("</div>")
            A.append("<div class='body'>")
            A.append("<div class='meta'><span class='pill'>尺寸 <b>%d×%d×%d</b></span><span class='pill'>非空气 <b>%d</b> 格</span>"
                     "<span class='pill'>模型盒子 <b>%d</b></span><span class='pill'>专属特殊件 <b>%d</b></span></div>"
                     % (size[0], size[1], size[2], st.get("n_solid", 0), st.get("n_boxes", 0), len(sps)))
            if s.get("signature"):
                A.append("<p><b>签名：</b>%s</p>" % html.escape(s["signature"]))
            if s.get("palette"):
                A.append("<p><b>主色：</b>%s</p>" % html.escape(s["palette"]))
            A.append("<p><b>特殊件：</b>%s</p>" % sp_html)
            A.append("<p><b>用件：</b>%s</p>" % html.escape("、".join(use_zh)))
            A.append("<div class='meta'>%s</div>" % "".join(roles))
            if ent["design"]:
                A.append("<div class='md'>%s</div>" % md_to_html(ent["design"]))
            if s.get("layout"):
                A.append("<details><summary>层图 layout（展开）</summary><pre>%s</pre></details>" % html.escape(s["layout"]))
            A.append("</div></div>")
        A.append("</div>")
    A.append("</div>")
    A.append("<script>document.querySelectorAll('nav.top a').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();document.querySelector(a.getAttribute('href')).scrollIntoView({behavior:'smooth'});}));</script>")
    A.append("</body></html>")
    out_html = os.path.join(OUT_ROOT, "index.html")
    open(out_html, "w", encoding="utf-8", newline="\n").write("\n".join(A))

    # ── 总 _plan.md ─────────────────────────────────────────────────────────
    P = []
    P.append("# 第四代机器重做 · 总层图与设计说明（2026-12-27）\n")
    P.append("> 23 台（22 库机 + 磁压机）· 新通用件 v3（24 造型件 + 8 功能头）+ 专属特殊件 · 尺寸/布局/端口完全自由 · 只设计 + 预览\n")
    P.append("> 预览：`预览/第四代-重做-20261227/index.html` · 生成器：`_shared/merge_preview.py`\n")
    P.append("\n## 新通用件 v3（%d 件）\n" % len(kit.PARTS))
    P.append("| token | 名称 | 朝向 | 饰面 | 连纹 | 盒子 | 用途 |\n|---|---|---|---|---|---|---|")
    for p in kit.PARTS:
        conn = "、".join("%s(%s)" % (k[0].upper(), v) for k, v in p["conn"].items()) or "—"
        boxes = " ".join("(%d,%d,%d)-(%d,%d,%d)" % b for b in p["boxes"])
        P.append("| `%s` | %s / %s | %s | %s | %s | %d 盒: %s | %s |" % (
            p["token"], p["zh"], p["en"], p["facing"],
            ("5 种，默认 %s" % p["base_fin"]) if p["fins"] else p["base_fin"], conn,
            len(p["boxes"]), boxes, p["desc"]))
    P.append("")
    for mid in MIDS:
        P.append("\n---\n\n## %s\n" % mid)
        ent = next((e for m, e in entries if m == mid), None)
        if not ent:
            P.append("（待完成）\n")
            continue
        s = ent["s"]
        st = s.get("stats", {})
        size = st.get("size", [0, 0, 0])
        P.append("- 中文名：%s · 英文：%s · 族：%s\n" % (s.get("zh"), s.get("en"), FAMILY[mid]))
        P.append("- 尺寸：%d×%d×%d（宽×高×深）· 非空气 %d 格 · 模型盒子 %d · 几何分量 %d（悬空 0）\n"
                 % (size[0], size[1], size[2], st.get("n_solid", 0), st.get("n_boxes", 0), st.get("n_geo_components", 0)))
        for r, ps in st.get("roles", {}).items():
            P.append("- %s：%s\n" % (ROLE_ZH.get(r, r), " ".join("(%d,%d,%d)" % tuple(p) for p in ps)))
        if s.get("special_parts"):
            P.append("- 专属特殊件：\n")
            for x in s["special_parts"]:
                P.append("  - `%s` %s（token `%s`，%d 盒）：%s\n" % (x["pid"], x["zh"], x["token"], len(x["boxes"]), x.get("desc", "")))
        P.append("\n### 层图\n\n```\n%s\n```\n" % s.get("layout", ""))
        if ent["design"]:
            P.append("\n### 设计说明（design.md）\n\n%s\n" % ent["design"])
    open(os.path.join(OUT_ROOT, "_plan.md"), "w", encoding="utf-8", newline="\n").write("\n".join(P))
    print("OK -> index.html (%d/23 done, special=%d) / _plan.md" % (len(ok_entries), total_special))
    if missing:
        print("missing:", ", ".join(missing))


if __name__ == "__main__":
    build()
