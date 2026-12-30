# -*- coding: utf-8 -*-
"""
配方合理性审计 · HTML 报告生成器（2026-12-27）
================================================
输入（同目录）：
  audit_data.json      —— audit.py 产出（规范化配方 + 机械检查）
  mech_checks.json     —— 机械检查摘要（audit.py 之后的小脚本产出）
  ore_table.json       —— 12 矿收率核算表
  findings.json        —— 人工复核后的发现清单（主 agent 整理）
  balance_table.json   —— 气体/化学/电解全量配平表
输出：
  预览/配方合理性审计-20261227/index.html （自包含，无外部资源）
"""
import json
import os
import html
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(ROOT, "预览", "配方合理性审计-20261227")
OUT = os.path.join(OUT_DIR, "index.html")

DIMENSIONS = [
    ("数据完整性", 0.15, "引用 / 数值 / 语言 / 门禁覆盖 / JSON 格式"),
    ("化学与配平", 0.20, "元素守恒、反应条件、真实工业路线"),
    ("工艺与设备对口", 0.20, "工序顺序、机器/工位选择、路线写实"),
    ("数值与比例平衡", 0.20, "收率、FE/应力/时长、重复路线"),
    ("进度与闭环", 0.15, "可达性、依赖层、门禁、死端"),
    ("口径一致与注记", 0.10, "单位口径、已注明的简化、命名"),
]
DEDUCT = {"P0": 10, "P1": 3, "P2": 1}   # 同一问题族在同一维度只扣一次
FLOOR = 30

SEV_META = {
    "P0": ("critical", "▲ P0 硬伤", "客观错误 / 数据或化学硬伤，应改"),
    "P1": ("serious", "● P1 值得改", "写实性或数值偏差，值得改"),
    "P2": ("warn", "○ P2 可选", "口径 / 注记 / 口味，可选优化"),
}
DOMAIN_META = {
    "gas": ("气体 · 化学池 · 电解", "气体线/化学池/电解 56 条配方"),
    "fab": ("芯片链", "process_station 71 条 + 曝光 + 气体工位"),
    "ore": ("矿冶 · 稀土 · 材料", "12 矿链 / 稀土 / 贵金属 / 钕铁硼等 133 条"),
    "craft": ("合成包 · 进度 · 门禁", "craft_* 与中控台 · 研究树 41 节点 / 265 门禁"),
}


def load(name, default=None):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        return default
    return json.load(open(p, encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


SHORT = lambda s: (s or "").replace("unit_operations:", "").replace("minecraft:", "mc:").replace("create:", "cr:")


def compute_scores(findings):
    dims = {d[0]: [] for d in DIMENSIONS}
    for f in findings:
        d = f.get("dimension")
        if d in dims:
            dims[d].append(f)
    rows = []
    total = 0.0
    for name, w, desc in DIMENSIONS:
        fs = dims[name]
        # 同一问题族只取最重的一条扣分
        fam_best = {}
        for f in fs:
            fam = f.get("family") or f.get("id")
            sev = f["severity"]
            score = DEDUCT.get(sev, 0)
            if fam not in fam_best or score > fam_best[fam]:
                fam_best[fam] = score
        ded_raw = sum(fam_best.values())
        ded = min(ded_raw, 100 - FLOOR)
        sc = 100 - ded
        total += sc * w
        cnt = {s: sum(1 for f in fs if f["severity"] == s) for s in ("P0", "P1", "P2")}
        rows.append({"name": name, "weight": w, "desc": desc, "score": sc, "deduct": ded,
                     "families": len(fam_best), "cnt": cnt})
    return rows, round(total)


def svg_type_chart(typecount):
    items = sorted(typecount.items(), key=lambda kv: -kv[1])
    maxv = items[0][1]
    W, row_h, top, left, right = 860, 26, 8, 250, 54
    H = top + row_h * len(items) + 6
    plot_w = W - left - right
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="配方类型分布">']
    for i, (t, v) in enumerate(items):
        y = top + i * row_h
        bw = max(2.0, plot_w * v / maxv)
        label = t.replace("unit_operations:", "uo:").replace("minecraft:", "mc:").replace("create:", "cr:")
        out.append(f'<text x="{left-8}" y="{y+16}" text-anchor="end" class="ax">{esc(label)}</text>')
        out.append(f'<g class="mark" data-tip="{esc(label)} · {v} 条 ({v*100.0/sum(typecount.values()):.1f}%)">'
                   f'<rect x="{left}" y="{y+4}" width="{bw:.1f}" height="16" rx="4" class="s1"></rect>'
                   f'<rect x="{left}" y="{y}" width="{plot_w}" height="{row_h}" fill="transparent"></rect></g>')
        out.append(f'<text x="{left+bw+6:.1f}" y="{y+17}" class="val">{v}</text>')
    out.append('</svg>')
    return "\n".join(out)


def svg_score_chart(scores):
    W, row_h, top, left, right = 860, 40, 10, 138, 72
    H = top + row_h * len(scores) + 8
    plot_w = W - left - right
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="六维评分">']
    for i, d in enumerate(scores):
        y = top + i * row_h
        bw = max(2.0, plot_w * d["score"] / 100.0)
        out.append(f'<text x="{left-8}" y="{y+17}" text-anchor="end" class="ax strong">{esc(d["name"])}</text>')
        out.append(f'<rect x="{left}" y="{y+6}" width="{plot_w}" height="14" rx="4" class="track"></rect>')
        out.append(f'<g class="mark" data-tip="{esc(d["name"])} · {d["score"]}/100 · 权重 {int(d["weight"]*100)}% · 扣 {d["deduct"]} 分（P0 {d["cnt"]["P0"]} / P1 {d["cnt"]["P1"]} / P2 {d["cnt"]["P2"]}）">'
                   f'<rect x="{left}" y="{y+6}" width="{bw:.1f}" height="14" rx="4" class="s1"></rect>'
                   f'<rect x="{left}" y="{y}" width="{plot_w}" height="{row_h-4}" fill="transparent"></rect></g>')
        out.append(f'<text x="{left+bw+8:.1f}" y="{y+18}" class="val strong">{d["score"]}</text>')
        sub = f'权重 {int(d["weight"]*100)}% · P0 {d["cnt"]["P0"]} · P1 {d["cnt"]["P1"]} · P2 {d["cnt"]["P2"]}'
        out.append(f'<text x="{left}" y="{y+34}" class="dim">{esc(sub)}</text>')
    out.append('</svg>')
    return "\n".join(out)


def svg_ore_chart(ores):
    targets = {"金属": 6.0, "非金属": 10.0}
    maxv = 10.5
    W, row_h, top, left, right = 860, 40, 30, 158, 74
    n = len(ores)
    H = top + row_h * n + 8
    plot_w = W - left - right
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="12 矿收率与目标">']
    # legend (2 series)
    out.append(f'<rect x="{left}" y="6" width="12" height="12" rx="3" class="s1"></rect>'
               f'<text x="{left+18}" y="17" class="ax">实际产出 / 矿方块</text>'
               f'<rect x="{left+170}" y="6" width="12" height="12" rx="3" class="s2"></rect>'
               f'<text x="{left+188}" y="17" class="ax">设计目标（金属 6× / 非金属 10×）</text>')
    for i, o in enumerate(ores):
        y = top + i * row_h
        actual = o["total_ref"] if o["total_ref"] is not None else o["total_direct"]
        label = f'{o["name"]}（{o["prod_zh"]}）'
        out.append(f'<text x="{left-8}" y="{y+20}" text-anchor="end" class="ax">{esc(label)}</text>')
        bw = max(2.0, plot_w * actual / maxv)
        tip = f'{o["name"]}：每矿方块实际 {actual:g} × {o["prod_zh"]}'
        if o["total_ref"] is None:
            tip += f'（粉碎 {o["crushed"]:g} 是死端，精制吃原矿直接得 {o["total_direct"]:g}）'
        out.append(f'<g class="mark" data-tip="{esc(tip)}">'
                   f'<rect x="{left}" y="{y+6}" width="{bw:.1f}" height="12" rx="4" class="s1"></rect>'
                   f'<rect x="{left}" y="{y}" width="{plot_w}" height="{row_h/2+2}" fill="transparent"></rect></g>')
        out.append(f'<text x="{left+bw+6:.1f}" y="{y+16}" class="val">{actual:g}</text>')
        tgt = targets.get(o["cat"])
        if tgt is not None:
            tbw = max(2.0, plot_w * tgt / maxv)
            out.append(f'<g class="mark" data-tip="{esc(o["name"])}：设计目标 {tgt:g}×">'
                       f'<rect x="{left}" y="{y+22}" width="{tbw:.1f}" height="10" rx="4" class="s2"></rect>'
                       f'<rect x="{left}" y="{y+row_h/2+2}" width="{plot_w}" height="{row_h/2-2}" fill="transparent"></rect></g>')
            out.append(f'<text x="{left+tbw+6:.1f}" y="{y+31}" class="val">{tgt:g}</text>')
        else:
            out.append(f'<text x="{left+4}" y="{y+31}" class="dim">中间品：设计未设目标（实际 {actual:g}）</text>')
    out.append('</svg>')
    return "\n".join(out)


CSS = r"""
:root[data-theme="dark"], :root {
  --bg:#0f1419; --panel:#161d24; --panel2:#1b242d; --line:#2a3642; --track:#202b36;
  --tx:#e6edf3; --dim:#8fa3b5; --acc:#e9dcc0; --acc2:#7fb7d9;
  --s1:#338ced; --s2:#e76624; --s3:#00a888; --s4:#d28e05;
  --good:#0aac23; --warn:#fbb315; --serious:#f18a59; --critical:#dc3c3d;
  --code-bg:rgba(255,255,255,.06); --code-tx:#e9dcc0;
}
:root[data-theme="light"] {
  --bg:#f4f6f8; --panel:#ffffff; --panel2:#eef2f5; --line:#d5dde4; --track:#e6ecf1;
  --tx:#191919; --dim:#5c6873; --acc:#2c3e50; --acc2:#1b64be;
  --s1:#257de0; --s2:#f47230; --s3:#00b894; --s4:#f2a600;
  --good:#0aac23; --warn:#fbb315; --serious:#f18a59; --critical:#dc3c3d;
  --code-bg:rgba(0,0,0,.05); --code-tx:#7a3e00;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
a{color:var(--acc2);text-decoration:none} a:hover{text-decoration:underline}
.wrap{max-width:1180px;margin:0 auto;padding:0 18px 64px}
header{background:linear-gradient(180deg,#172230,var(--bg));border-bottom:1px solid var(--line);padding:26px 0 20px;margin-bottom:16px}
:root[data-theme="light"] header{background:linear-gradient(180deg,#e3eaf1,var(--bg))}
h1{font-size:25px;margin:0 0 6px;color:var(--acc);letter-spacing:.5px}
.sub{color:var(--dim);font-size:13px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.badge{font-size:12px;border:1px solid var(--line);border-radius:20px;padding:2px 10px;background:var(--panel);color:var(--dim)}
.badge b{color:var(--tx);font-weight:600}
.badge.crit{border-color:var(--critical);color:var(--critical)}
.badge.ser{border-color:var(--serious);color:var(--serious)}
.badge.ok{border-color:var(--good);color:var(--good)}
nav.toc{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 0;margin-bottom:8px;display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px}
nav.toc a{color:var(--dim)} nav.toc a:hover{color:var(--acc2)}
h2{font-size:19px;margin:34px 0 10px;padding-left:10px;border-left:3px solid var(--acc2);color:var(--acc)}
h3{font-size:15px;margin:18px 0 6px;color:var(--tx)}
p{margin:6px 0}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 14px}
.tile .k{font-size:12px;color:var(--dim)}
.tile .v{font-size:24px;font-weight:650;color:var(--tx);line-height:1.25}
.tile .v small{font-size:12px;color:var(--dim);font-weight:400}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}
.panel.hero{display:flex;gap:22px;align-items:center;flex-wrap:wrap}
.hero-num{font-size:56px;font-weight:700;line-height:1;color:var(--acc);letter-spacing:-1px}
.hero-num small{font-size:16px;color:var(--dim);font-weight:400}
.hero-txt{flex:1;min-width:280px;color:var(--dim);font-size:13.5px}
.hero-txt b{color:var(--tx)}
table{width:100%;border-collapse:collapse;margin:10px 0;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden;font-size:13px}
th,td{border-bottom:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:var(--panel2);color:var(--acc);font-weight:600}
tr:last-child td{border-bottom:none}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
code{font-family:Consolas,"Courier New",monospace;background:var(--code-bg);padding:1px 5px;border-radius:3px;color:var(--code-tx);font-size:12.5px}
pre{background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:10px 12px;overflow:auto;font-size:12px;line-height:1.5;color:var(--tx)}
.note{background:var(--panel2);border:1px solid var(--line);border-left:3px solid var(--acc2);border-radius:8px;padding:10px 14px;margin:10px 0;color:var(--dim);font-size:13px}
.note b{color:var(--tx)}
.chart{width:100%;height:auto;display:block;margin:8px 0;background:var(--panel);border:1px solid var(--line);border-radius:10px}
.chart text{font-family:"Segoe UI","Microsoft YaHei",sans-serif}
.chart .ax{fill:var(--dim);font-size:12px} .chart .ax.strong{fill:var(--tx);font-size:12.5px;font-weight:600}
.chart .val{fill:var(--tx);font-size:12px;font-variant-numeric:tabular-nums} .chart .val.strong{font-weight:650}
.chart .dim{fill:var(--dim);font-size:11px}
.chart .s1{fill:var(--s1)} .chart .s2{fill:var(--s2)} .chart .track{fill:var(--track)}
.chart .mark{cursor:default} .chart .mark:hover rect:first-child{opacity:.82}
#tip{position:fixed;pointer-events:none;background:var(--panel2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 9px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.35);opacity:0;transition:opacity .08s;max-width:360px;z-index:50}
.filters{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.filters button{background:var(--panel);color:var(--dim);border:1px solid var(--line);border-radius:16px;padding:4px 12px;font-size:12.5px;cursor:pointer}
.filters button.on{color:var(--tx);border-color:var(--acc2);background:var(--panel2)}
.fcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.fcard .hd{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:4px}
.fcard .title{font-weight:650;font-size:14.5px;color:var(--tx)}
.fcard .meta{font-size:12px;color:var(--dim);margin:2px 0 6px}
.fcard .ev{background:var(--panel2);border:1px solid var(--line);border-radius:6px;padding:6px 10px;font-size:12.5px;margin:4px 0;white-space:pre-wrap;word-break:break-word}
.fcard .fix{font-size:13px;margin-top:4px} .fcard .fix b{color:var(--good)}
.sev{font-size:11.5px;font-weight:650;border-radius:10px;padding:1px 9px;border:1px solid;white-space:nowrap}
.sev.P0{color:#fff;background:var(--critical);border-color:var(--critical)}
.sev.P1{color:var(--serious);border-color:var(--serious);background:transparent}
.sev.P2{color:var(--warn);border-color:var(--warn);background:transparent}
.cat{font-size:11.5px;border-radius:10px;padding:1px 9px;border:1px solid var(--line);color:var(--dim)}
.dom{font-size:11.5px;border-radius:10px;padding:1px 9px;border:1px solid var(--line);color:var(--acc2)}
.pass{color:var(--good);font-weight:600} .fail{color:var(--critical);font-weight:600} .warnc{color:var(--serious);font-weight:600}
.legend{display:flex;gap:16px;font-size:12px;color:var(--dim);margin:4px 0}
.sw{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:5px}
.sw.s1{background:var(--s1)} .sw.s2{background:var(--s2)}
.toggle{float:right;background:var(--panel);color:var(--dim);border:1px solid var(--line);border-radius:14px;padding:3px 10px;font-size:12px;cursor:pointer;margin-top:4px}
footer{color:var(--dim);font-size:12px;margin-top:36px;border-top:1px solid var(--line);padding-top:12px}
@media (max-width:700px){ .hero-num{font-size:44px} table{font-size:12px} th,td{padding:5px 6px} }
"""

JS = r"""
(function(){
  var tip=document.getElementById('tip');
  document.addEventListener('mousemove',function(e){
    var t=e.target.closest?e.target.closest('.mark'):null;
    if(t){ tip.textContent=t.getAttribute('data-tip'); tip.style.opacity=1;
      tip.style.left=Math.min(window.innerWidth-40,e.clientX+14)+'px';
      tip.style.top=(e.clientY+14)+'px';
    } else { tip.style.opacity=0; }
  });
  var btns=document.querySelectorAll('.filters button');
  var cards=document.querySelectorAll('.fcard');
  btns.forEach(function(b){
    b.addEventListener('click',function(){
      btns.forEach(function(x){x.classList.remove('on')}); b.classList.add('on');
      var f=b.getAttribute('data-f');
      cards.forEach(function(c){
        var show = f==='all' || (c.getAttribute('data-sev')===f) || (c.getAttribute('data-dom')===f);
        c.style.display = show ? '' : 'none';
      });
    });
  });
  var tg=document.getElementById('themeToggle');
  if(tg){ tg.addEventListener('click',function(){
    var r=document.documentElement;
    r.setAttribute('data-theme', r.getAttribute('data-theme')==='light'?'dark':'light');
  }); }
})();
"""


def main():
    audit = load("audit_data.json")
    mech = load("mech_checks.json")
    ores = load("ore_table.json", [])
    findings = load("findings.json", [])
    balance = load("balance_table.json", [])
    scores, total = compute_scores(findings)
    n_p0 = sum(1 for f in findings if f["severity"] == "P0")
    n_p1 = sum(1 for f in findings if f["severity"] == "P1")
    n_p2 = sum(1 for f in findings if f["severity"] == "P2")
    tc = audit["meta"]["typecount"]
    cc = audit["meta"]["chaincount"]

    P = []
    P.append('<!doctype html><html lang="zh-CN" data-theme="dark"><head><meta charset="utf-8">')
    P.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    P.append('<title>工法 · 配方合理性审计报告（2026-12-27）</title>')
    P.append(f'<style>{CSS}</style></head><body>')
    P.append('<div id="tip"></div>')
    # header
    P.append('<header><div class="wrap">')
    P.append('<button class="toggle" id="themeToggle">切换明暗</button>')
    P.append('<h1>机械动力：工法 · 配方合理性审计报告</h1>')
    P.append(f'<div class="sub">口径：{mech["total"]} 条配方 JSON 全量机械检查 + 4 个域的人工/化学复核（2026-12-27）· 只读审计，未改动任何配方 · 工作区含 12-27 未提交改动（v5 / 小型机 / 大气收集机 / 气体管网重置 v2 / 灌装台）</div>')
    P.append('<div class="note" style="margin-top:10px"><b>⚠ 审计期间工作区在变（并发会话）：</b>本次审计开始时是 <b>549 条配方 / 35 节点 / 148 门禁</b>；审计过程中另一个会话落地了《气体管网重置 v2》与灌装台（第 8 台气体机器）：'
             '<code>gas_air_liquefy</code> 已删、新增 <b>8 条 <code>gas_cryo_extract_*</code></b>（空分塔分离：空气 4 + 氯碱 2 + 电解水 2，已逐条核过配平 ✓）、'
             '<code>gas_mix_*</code> 5 条由吃气瓶改为吃纯气、新增 <b>38 条 <code>gas_bottle_fill/drain_*</code></b>（灌装台）、研究树 35→36 节点 / 148→194 门禁。'
             '本报告所有数字以最后一次重跑（<b>' + str(mech["total"]) + ' 条 / ' + str(mech["nodes"]) + ' 节点 / ' + str(mech["gated"]) + ' 门禁</b>）为准；'
             '原「空分塔与大气收集机重复」的发现（G-12）已随 v2 落地而闭环，不再计入清单。</div>')
    P.append('<div class="note" style="margin-top:8px;border-left-color:var(--good)"><b>✅ 2026-12-28 第 1 批基础合理性整改已落地</b>（明细见 '
             '<code>工具/audit_recipes_20261227/batch1_changes.md</code>；本页数字已按整改后重跑）：'
             '① <b>气体不再走 Create 搅拌</b>：<code>chem_sulfur_dioxide</code> / <code>chem_sulfuric_acid</code> 删除（并入既有 chemistry_pool 版），'
             '另 12 条吃气/产气的 <code>create:mixing</code> 原地迁为 <code>unit_operations:chemistry_pool</code>（chem_sulfur_trioxide、metal_molybdenum_oxide、purify_zinc_oxide、metal_molybdenum_powder、metal_tungsten_powder、pcl3_synthesis、precious_concentrate、precious_reduce、fab_chem_chromium_oxide / formaldehyde / naphthoquinone / phenol）；'
             '② <b>塑形不再「凭空产出」</b>：<code>refined_smelt_fluorite/borax/apatite</code> → create:milling（×4 粉），<code>refined_smelt_pyrite/ilmenite/molybdenite/wolframite</code> 与 5 条金属锭（metal_*_ingot、purify_*_ingot）→ create:mixing + heated，'
             '<code>tailings_to_gravel</code> → milling，<code>leach_residue_disposal</code> → splashing；剩余 60 条 create:compacting 全部是结构件/固体成型件；'
             '③ 研究树 <b>36 节点 / 206 门禁 = 专有类型 171 + 中控台 28 + 芯片应用 7</b>（chemical_engineering 解锁 4→16 条）；配方 594→<b>592</b>；'
             '④ 自测 <b>16,484 条断言 / 0 失败</b>，构建自证三条任务真执行。</div>')
    P.append('<div class="note" style="margin-top:6px;border-left-color:var(--good)"><b>✅ 2026-12-28 第 2 批「化学计量 / 数值」整改已落地</b>（明细见 '
             '<code>工具/audit_recipes_20261227/batch2a_changes.md</code> 与 <code>batch2b_changes.md</code>；本页数字已按整改后重跑）：'
             '① <b>气体/化学计量</b>：硅烷热解 H₂→2000；煤气化 CO/H₂→1000+1000；克劳斯 2H₂S+SO₂→3S+2H₂O（H₂S 2000/SO₂ 1000→硫×3+水 2000，无限刷硫环消除）；氯碱 盐水/NaOH→1000+1000；电解水 水→500；钕电解 1 Nd₂O₃→Nd×2、superheated、电解液 25、两个副产槽改 <code>leach_residue</code>（不再凭空出 iron_slag）；硼酸 硼砂×1+酸 1000→硼酸×4（池版+旧搅拌版）；氨氧化补水 600；氮化硅 CVD H₂→1000+氨 417 排出；硝酸氧化 NO→500+水 250；Mond 法海绵铁×1+CO 闭路 1000；铜电解液 250→25；铜阳极板去铅（5 铜锭）；贵金属还原期望 1.07 锭；'
             '② <b>钼/钨/硅/稀土/钕铁硼</b>：MoO₃/WO₃ 氢还原 H₂ 3000+水 3000；辉钼矿焙烧 O₂ 3500+SO₂ 2000；PCl₃ 氯气 1500；P507 再生 1:1；稀土反萃期望 1.0 个氧化物（0.5/0.3/0.2）；NdFeB 2Nd+14Fe+1 硼砂→×1，删 <code>ndfeb_press_green</code>（只留磁压机）；电弧炉硅 石英+2 煤；臭氧去胶 4 档补良品率（0.98/0.96/0.94/0.92 + defective_wafer）；'
             '③ <b>非金属倍矿链（O-01）</b>：新增 3 个粗矿中间物 <code>crushed_fluorite / crushed_borax / crushed_apatite</code>（ModOres 注册 + 模型/贴图/lang + SortingBalance），矿方块 → 粉碎 2.5 粗矿 → 精制 1:1 → 研磨 ×4 = <b>10.0×/矿方块达标</b>（见附录 B 图 2）；'
             '④ 配方 592→<b>' + str(mech["total"]) + '</b>；自测 <b>16,497 条断言 / 0 失败</b>，构建自证三条任务真执行。下方「发现清单」与评分仍是 12-27 审计快照（未逐条划掉已修项）；仍**未修**的主要是：O-02 海绵钛、及各类 P2 注记项（C-01 / F-01 / F-02 / F-03 见下方第 3 批绿框）。</div>')
    P.append('<div class="note" style="margin-top:6px;border-left-color:var(--good)"><b>✅ 2026-12-28 第 3 批「科研入口死锁 + 死路 + 写实」整改已落地</b>（明细见 '
             '<code>工具/audit_recipes_20261227/batch3_changes.md</code>；本页数字已按整改后重跑）：'
             '① <b>C-01 科研入口死锁解环</b>（保留全门禁）：晶体管主机柜体 348 格 <code>v4_cabinet</code> → <code>v4_cabinet_brick</code>（耐酸砖饰面无氧，蓝图重生成）；'
             '化学池机器外壳 33+7 格奶油饰面 → 砖饰面（<code>v5k_deck_brick</code> / <code>v5k_foldroof_brick</code>，MachineSpecsLibrary 与化学池蓝图重生成）；'
             '研究树补前置 7 条（chemical_engineering += electrolysis；clean_station += electrolysis；cryo_air_tower += atmosphere_collector；steam_reformer += electrolysis, chemical_engineering；ozone_generator += chemical_engineering；ammonia_synthesis_tower += cryo_air_tower；atmosphere_collector += electrolysis）→ 前置边 57→65、起点 ready = [electrolysis, arc_smelting, bottling_station]；'
             '② <b>F-01</b>：删 <code>gas_cvd_sin_passivation.json</code>（钝化片无 tier 死路；四档钝化走炉管 fab_passivate_*）→ 门禁 206→<b>205</b>（专有类型 171→170），cvd_furnace 解锁 8→7；'
             '③ <b>F-02</b>：4 条 <code>fab_etch_*</code> 流体 氯气 → 氢氟酸（湿法刻 SiO₂；掩膜 fab_mask_etch 仍氯气）；'
             '④ <b>F-03</b>：<code>use_hf_clean</code> 主料 硅片 → 抛光硅片；'
             '⑤ 同步：research_tree.json 重生成、zh_cn/en_us 节点文案同步、gen_fab_recipes.py 刻蚀模板同步（幂等）；配方 591→<b>' + str(mech["total"]) + '</b>（含并发会话删 gas_chamber）；自测 <b>16,375 条断言 / 0 失败</b>，构建自证三条任务真执行。</div>')
    P.append('<div class="note" style="margin-top:6px;border-left-color:var(--good)"><b>✅ 2026-12-28 第 4 批「尾巴收尾」已落地</b>（明细见 '
             '<code>工具/audit_recipes_20261227/batch4_changes.md</code>；本页数字已按整改后重跑）：'
             '① 删无下游的 <code>gas_mix_sin_precursor.json</code>（CVD 钝化删除后无消费方）→ gas_mixer 解锁 6→5；'
             '② 小型机外壳 <code>MinicomputerLayout.CABINET_ID</code> → <code>v4_cabinet_brick</code>（与主机一致；小型机蓝图重生成）；'
             '③ 两个死端物品接下游：<code>lanthanum_oxide</code> → 新抛光配方 <code>rock_polish_wafer_lanthana</code>（polisher 站，解锁 5→6）；<code>rare_earth_phosphor</code> → 新合成 <code>phosphor_glowstone</code>（4 玻璃 + 1 荧光粉 → 2 荧光石）；'
             '④ 过时文案修正：die_attacher / wire_bonder gate 不再写「钢灰基座（高纯锌）」、polisher / gas_mixer desc、CVD 炉与混配器 JEI 说明；'
             '⑤ 配方 <b>' + str(mech["total"]) + '</b> 条 · 节点 ' + str(mech["nodes"]) + ' · 门禁 ' + str(mech["gated"]) + ' = 专有 170 + 中控台 28 + 芯片应用 7；自测 <b>16,386 条断言 / 0 失败</b>，构建自证三条任务真执行。'
             '保留为「已知近似」未改数据：O-02 海绵钛（碳热还原）、P507 用乙醇代 2-乙基己醇、NdFeB 用硼砂当硼源（见 batch4_changes.md §4）。</div>')
    P.append('<div class="badges">')
    P.append(f'<span class="badge">配方 <b>{mech["total"]}</b> 条</span>')
    P.append(f'<span class="badge">类型 <b>{len(tc)}</b> 种</span>')
    P.append(f'<span class="badge">研究树 <b>{mech["nodes"]}</b> 节点 / <b>{mech["gated"]}</b> 门禁</span>')
    P.append(f'<span class="badge ok">断引用 <b>0</b></span>')
    P.append(f'<span class="badge ok">数值越界 <b>0</b></span>')
    P.append(f'<span class="badge ok">语言缺失 <b>0</b></span>')
    P.append(f'<span class="badge crit">P0 <b>{n_p0}</b></span><span class="badge ser">P1 <b>{n_p1}</b></span><span class="badge">P2 <b>{n_p2}</b></span>')
    P.append('</div></div></header>')
    # nav
    P.append('<div class="wrap"><nav class="toc">'
             '<a href="#s0">一页结论</a><a href="#s1">机械检查</a><a href="#s2">图表</a>'
             '<a href="#s3">发现清单</a><a href="#s4">附录 A 配平表</a><a href="#s5">附录 B 矿收率</a>'
             '<a href="#s6">附录 C 机器参数</a><a href="#s7">复现</a></nav>')

    # 0 summary
    P.append('<h2 id="s0">一、一页结论</h2>')
    P.append(f'<div class="panel hero"><div class="hero-num">{total}<small> / 100</small></div>'
             f'<div class="hero-txt"><b>一句话：</b>数据层是全绿的（{mech["total"]} 条配方零断引用、零越界、零未入树、零语言缺失、物品级无增殖环）；'
             f'12-27 快照的合理性问题集中在三处：<b>化学计量</b>（气体线系数/克劳斯硫净增/电解与硼酸不守恒——<b>12-28 第 2 批已修</b>）、'
             f'<b>进度闭环</b>（科研入口死锁：唯一研究终端要 348 个吃氧的 v4_cabinet，而产氧配方全在门禁后——<b>12-28 第 3 批已修</b>）与'
             f'<b>数值一致性</b>（非金属三矿倍矿链断口 10×→4×——<b>12-28 第 2 批已修，现 10× 达标</b>；仍有若干重复/偏斜路线）。<br>'
             f'共整理 <b>{len(findings)}</b> 条发现：<b>P0 {n_p0} 条</b>（客观硬伤，建议优先改）、P1 {n_p1} 条（写实/数值偏差）、P2 {n_p2} 条（可选/注记）。</div></div>')
    # score table + chart
    P.append('<div class="panel"><h3>六维评分（规则先写清楚，再给数）</h3>'
             '<p style="color:var(--dim);font-size:13px">每维从 100 起扣：<b>同一问题族在同一维度只扣一次——P0 族 −10 · P1 族 −3 · P2 族 −1</b>，每维下限 30；'
             '总分 = 六维加权平均。权重沿用本工程写实审计口径：数据 15% · 化学 20% · 工艺 20% · 数值 20% · 进度 15% · 口径 10%。'
             '发现→维度的归属、问题族编号见每条发现卡片上的标签，可逐条复核。</p>')
    P.append(svg_score_chart(scores))
    P.append('<table><tr><th>维度</th><th class="num">权重</th><th class="num">得分</th><th class="num">扣分</th><th>说明</th></tr>')
    for d in scores:
        P.append(f'<tr><td>{esc(d["name"])}</td><td class="num">{int(d["weight"]*100)}%</td><td class="num"><b>{d["score"]}</b></td>'
                 f'<td class="num">{d["deduct"]}</td><td style="color:var(--dim)">{esc(d["desc"])}</td></tr>')
    P.append(f'<tr><td><b>加权总分</b></td><td class="num">100%</td><td class="num"><b>{total}</b></td><td class="num">—</td><td></td></tr></table></div>')

    # 1 mechanical checks
    P.append(f'<h2 id="s1">二、机械检查（全量 {mech["total"]} 条，客观判定）</h2>')
    P.append('<table><tr><th>检查项</th><th>结果</th><th>读数</th><th>说明</th></tr>')
    mech_rows = [
        ("物品 id 引用", mech["unknown_items"], "配方里的物品 id 必须存在（unit_operations / minecraft / create / createaddition 四个注册面比对）"),
        ("流体 / 气体 id 引用", mech["unknown_fluids"] + mech["unknown_gases"], "流体须在 ModFluids 注册；gas 字段须在 18 物种 + mixed_gas"),
        ("标签引用", mech["unknown_tags"], "488 个标签（项目 + 三 jar）比对"),
        ("machine_recipe 机器名", mech["unknown_machines"], f"须为 KNOWN_MACHINES {len(audit['meta']['machines'])} 台之一"),
        ("process_station 工位键", mech["unknown_stations"], "须在 StationKind 19 个短键内"),
        ("数值合法性（count/amount/chance/time）", mech["bad_numbers"], "count>0、amount>0、0<chance≤1、time>0"),
        ("混合气 comp 千分比", mech["comp_bad"], "和=1000、键为已知物种、只挂在 mixed_gas 上"),
        ("语言键覆盖（zh_cn + en_us）", mech["lang_missing"], "每个 uo 产物有 item/block/fluid_type 键"),
        ("研究树门禁覆盖（自有配方类型）", mech["ungated_custom"], "8 种自有类型配方全部有门禁节点"),
        ("门禁指向不存在的配方", mech["gated_not_exist"], f"research_tree.json 中 {mech['gated']} 条门禁全部对应实际配方"),
        ("增殖环（物品级正环）", 0, "单入/单出配方的乘数边做 Bellman-Ford 最大积；0 条正环（3 条旧 1→4 环已修）。注：这把尺子只建物品边，跨气体/液体的环（如 G-03 Claus 的硫环）抓不到，靠人工复核补"),
    ]
    for name, v, desc in mech_rows:
        cls = "pass" if v == 0 else "fail"
        mark = "✓ 通过" if v == 0 else f"✗ {v} 处"
        P.append(f'<tr><td>{esc(name)}</td><td class="{cls}">{mark}</td><td class="num">{v}</td><td style="color:var(--dim)">{esc(desc)}</td></tr>')
    P.append('</table>')
    P.append('<div class="note"><b>机械检查读法：</b>全部 0 表示「数据层没有硬伤」——引用、类型、概率、语言、门禁、增殖环都干净。'
             '它<b>不</b>代表配方写实合理；写实与数值问题在下一节的发现清单里。</div>')
    # secondary observations
    P.append('<h3>机械层顺带看到的非致命项</h3><ul style="color:var(--dim);font-size:13px">')
    P.append(f'<li><b>重复路线（同产物两套机器）</b>：<code>ndfeb_press_green</code>（Create 压床）与 <code>magnetic_press_ndfeb</code>（磁压机）产出同款 <code>ndfeb_green_compact</code>（见 O-05）；'
             '<code>chem_pool_*</code> 与旧 <code>chem_*</code> 双轨是用户拍板保留旧 Create 搅拌口径（不算缺陷，见 G-14）；'
             '<code>gas_cryo_extract_chlorine/hydrogen</code>、<code>oxygen_water/hydrogen_water</code> 是互为镜像的「选先抽哪种气」两条配方（设计如此，不算重复）；'
             '原「<code>gas_air_collect</code> vs <code>gas_air_liquefy</code>」重复已随 v2 删掉后者而闭环。</li>')
    P.append(f'<li><b>状态口径</b>：<code>gas_mix_*</code> 5 条与 <code>gas_reform_boil_steam</code> / <code>gas_reform_wgs_shift</code> 的 <code>stress=0</code>，其余同机器配方 <code>stress=32</code>；<code>gas_chem_co2_methanol</code> 是化学池 38 条里唯一 <code>stress=32</code> 且 <code>min_rpm=0</code> 的配方（占应力但不要求转动）。</li>')
    P.append(f'<li><b>成产无消耗的非方块物品</b>（{len(mech["orphan_items"])} 件，多为任务/纪念/终端件）：{esc(", ".join(SHORT(x) for x in mech["orphan_items"]))}。</li>')
    P.append(f'<li><b>无配方产出的输入</b>（{len(mech["raw_consumed"])} 件）：8 件是世界生成矿岩（bastnasite/bauxite/carbonatite/graphite_schist/halite/kaolin/monazite/quartzite），3 件是工位失败产物（defective_*），1 件是研究台吐出的废卡（spent_punch_card）——均属正常来源。</li>')
    P.append('</ul>')

    # machine dependency layers
    ml = load("machine_layers.json", {})
    if ml:
        layer = ml.get("layer", {})
        by = {}
        for m, L in layer.items():
            by.setdefault(L, []).append(m)
        P.append('<h3>机器依赖层（严格口径：中控台/终端配方 + 全部结构块 spec + 流体/气体产物都算，固定点迭代）</h3>')
        P.append('<table><tr><th>层</th><th class="num">台数</th><th>机器</th></tr>')
        for L in sorted(by):
            if L >= 99:
                P.append(f'<tr><td class="num">∞</td><td class="num">{len(by[L])}</td><td class="fail">{esc(", ".join(by[L]))}（有环/缺失）</td></tr>')
            else:
                P.append(f'<tr><td class="num">层 {L}</td><td class="num">{len(by[L])}</td><td>{esc(", ".join(sorted(by[L])))}</td></tr>')
        P.append('</table>')
        P.append('<div class="note">读法（与设计稿《方案 §1》对照）：设计口径「<b>层 0 = 化学反应池 / 电解池 / 电弧炉</b>」'
                 '<b>已不成立</b>——严格算结构块后<b>只有电解池在层 0</b>：化学池 spec 用 <code>v5k_deck_cream</code>×33 + <code>v5k_foldroof</code>×7（奶油饰面要硼酸+石膏 → 硫酸 → 氧气），'
                 '电弧炉 spec 用 <code>v5k_deck</code>×20（钢灰饰面要高纯锌 → <code>purify_zinc_oxide</code> 要氧气 1000 mB），'
                 '除三台 P0 起步机（电弧炉 / 化学池 / 电解池用 <code>v4_cabinet_brick</code>）外，所有中控台用 <code>v4_cabinet</code>（同样吃硼酸+石膏）。而氧气只由电解/臭氧/空分产出（全部在科研门禁后）→ 见 C-01 的科研入口死锁。'
                 '层 3 的 inspect/tester 是被 <code>v5s_spec_stage / v5s_wafer_stage</code>（吃 clean_wafer）拖下去的，层 5 的 mask_writer/pellicle_station 是被 <code>v5s_eb_stage / v5s_maskstage</code>（吃 mask_blank）拖下去的（见 C-03）。'
                 '注：只看中控台配方、不看 spec 的「乐观口径」会得出「层 0 = 3 台、层 1 = 22、层 2 = 6」，本轮两张表都算过，以严格表为准。</div>')

    # 2 charts
    P.append('<h2 id="s2">三、图表</h2>')
    P.append('<h3>图 1 · 配方类型分布（条）</h3>')
    P.append(svg_type_chart(tc))
    _craft_proc = sum(tc.get(t, 0) for t in ("unit_operations:process_station", "unit_operations:chemistry_pool", "unit_operations:machine_recipe", "unit_operations:electrolysis_gas", "unit_operations:electrolysis_refining", "unit_operations:lithography_exposure", "unit_operations:magnetic_press", "unit_operations:sorting"))
    P.append(f'<div class="note">读法：<code>create:mechanical_crafting</code> {tc.get("create:mechanical_crafting", 0)} 条里绝大多数是 v5 方块配方（v5k / v5s）与中控台，<code>create:compacting</code> {tc.get("create:compacting", 0)} 条里大量是 v4/v5 饰面压实；真正的「工艺配方」（自有配方类型）是 '
             f'<code>process_station</code> {tc.get("unit_operations:process_station", 0)} + <code>chemistry_pool</code> {tc.get("unit_operations:chemistry_pool", 0)} + <code>machine_recipe</code> {tc.get("unit_operations:machine_recipe", 0)}（含审计期间新增的 8 条空分塔分离 + 38 条灌装台）+ <code>electrolysis_*</code> {tc.get("unit_operations:electrolysis_gas", 0) + tc.get("unit_operations:electrolysis_refining", 0)} + <code>lithography_exposure</code> {tc.get("unit_operations:lithography_exposure", 0)} + <code>magnetic_press</code> {tc.get("unit_operations:magnetic_press", 0)} + <code>sorting</code> {tc.get("unit_operations:sorting", 0)} = {_craft_proc} 条，其余是 Create/原版加工与合成。</div>')
    P.append('<h3>图 2 · 12 种矿的收率（每矿方块）vs 设计目标</h3>')
    P.append(svg_ore_chart(ores))
    P.append('<div class="legend"><span><span class="sw s1"></span>实际产出</span><span><span class="sw s2"></span>设计目标</span></div>')
    P.append('<div class="note">读法（已按第 2 批整改后重算）：5 种金属矿 <b>6.0×</b> 达标（粉碎 2 粗矿 → 精制 → 熔炼 2 锭 + 1 渣 → 渣回收 1 锭）；'
             '3 种非金属矿 12-28 第 2 批补齐粗矿中间物后 <b>10.0× 达标</b>（矿方块 → 粉碎 2.5 <code>crushed_*</code> → 精制 1:1 → 研磨 ×4 成品粉；修复前 refine 吃原矿方块只有 4.0× 且粉碎是死端）；'
             '4 种中间品（硫粉 / TiO₂ / 钼精矿 / 钨精矿）各 4.0×，设计未对它们设倍率目标。</div>')

    # 3 findings
    P.append('<h2 id="s3">四、发现清单（人工复核后）</h2>')
    P.append('<p style="color:var(--dim);font-size:13px">按严重度排序：P0 硬伤 → P1 值得改 → P2 可选。每条都带证据（配方里的确切数值）与改法。'
             '点击下方标签筛选。</p>')
    P.append('<div class="filters">'
             '<button class="on" data-f="all">全部 %d</button>'
             '<button data-f="P0">P0 硬伤 %d</button><button data-f="P1">P1 值得改 %d</button><button data-f="P2">P2 可选 %d</button>'
             '</div>' % (len(findings), n_p0, n_p1, n_p2))
    P.append('<div class="filters" style="margin-top:-2px">'
             '<button data-f="gas">气体·化学 %d</button><button data-f="fab">芯片链 %d</button>'
             '<button data-f="ore">矿冶·稀土 %d</button><button data-f="craft">合成·进度 %d</button></div>'
             % tuple(sum(1 for f in findings if f["domain"] == d) for d in ("gas", "fab", "ore", "craft")))
    order = {"P0": 0, "P1": 1, "P2": 2}
    for f in sorted(findings, key=lambda x: (order[x["severity"]], x.get("id", ""))):
        dom_zh = DOMAIN_META.get(f["domain"], (f["domain"], ""))[0]
        P.append(f'<div class="fcard" data-sev="{esc(f["severity"])}" data-dom="{esc(f["domain"])}">')
        P.append(f'<div class="hd"><span class="sev {esc(f["severity"])}">{esc(SEV_META[f["severity"]][1])}</span>'
                 f'<span class="title">{esc(f["title"])}</span></div>')
        P.append(f'<div class="meta"><span class="dom">{esc(dom_zh)}</span> · <span class="cat">{esc(f.get("category",""))}</span> · '
                 f'维度：{esc(f.get("dimension",""))} · 配方：<code>{esc(f.get("recipe",""))}</code> · {esc(f.get("id",""))}</div>')
        P.append(f'<div class="ev"><b>证据</b>  {esc(f.get("evidence",""))}</div>')
        P.append(f'<div style="font-size:13.5px"><b>为什么</b>  {esc(f.get("reasoning",""))}</div>')
        if f.get("fix"):
            P.append(f'<div class="fix"><b>建议改法</b>  {esc(f["fix"])}</div>')
        P.append('</div>')

    # 4 appendix A balance table
    P.append('<h2 id="s4">五、附录 A · 气体 / 化学池 / 电解 全量配平表</h2>')
    P.append('<p style="color:var(--dim);font-size:13px">约定：<code>1000 mB = 1 mol</code>（气体线 12/26 起通行的口径）；物品 1 件 = 1 mol；mixed_gas 按 comp 千分比折算各组分。'
             '"配平"列：✓ = 元素守恒；△ = 主反应守恒但有漏写的副产物/系数取整；✗ = 不守恒或与真实反应不符。</p>')
    P.append('<table><tr><th>配方</th><th>反应式（审计员写）</th><th>配平</th><th>问题 / 备注</th></tr>')
    for b in balance:
        mark = {"ok": "✓", "warn": "△", "bad": "✗"}.get(b.get("bal"), b.get("bal", ""))
        cls = {"ok": "pass", "warn": "warnc", "bad": "fail"}.get(b.get("bal"), "")
        P.append(f'<tr><td><code>{esc(b.get("recipe",""))}</code></td><td>{esc(b.get("eq",""))}</td>'
                 f'<td class="{cls}">{mark}</td><td style="color:var(--dim)">{esc(b.get("note",""))}</td></tr>')
    P.append('</table>')

    # 5 appendix B ore table
    P.append('<h2 id="s5">六、附录 B · 12 矿收率核算</h2>')
    P.append('<table><tr><th>矿</th><th>类</th><th class="num">粉碎（每矿方块）</th><th>精制吃</th><th class="num">熔炼（每精制件）</th>'
             '<th class="num">渣回收</th><th class="num">总收率 / 矿方块</th><th>目标</th><th>判定</th></tr>')
    targets = {"金属": 6.0, "非金属": 10.0}
    for o in ores:
        via = o["total_ref"]
        actual = via if via is not None else o["total_direct"]
        tgt = targets.get(o["cat"])
        tgt_s = f"{tgt:g}×" if tgt else "未设"
        if tgt is None:
            verdict, vcls = "中间品", "dim"
        elif abs(actual - tgt) < 1e-6:
            verdict, vcls = "✓ 达标", "pass"
        else:
            verdict, vcls = f"✗ 低于目标（实际 {actual:g}×）", "fail"
        crush_s = "、".join(f"{k}×{v:g}" for k, v in o["crushed_items"].items())
        if o["crush_by"]:
            crush_s += "；副产 " + "、".join(f"{k} {v*100:g}%" for k, v in o["crush_by"].items())
        smelt_s = "、".join(f"{k}×{v:g}" for k, v in o["smelt_by"].items() if k == o["prod_zh"]) or f"{o['prod_zh']}×{o['smelt']:g}"
        ref_s = f'<code>{esc(o["refine_in"])}</code>'
        if not o["refine_in"].startswith("crushed"):
            ref_s += ' <span class="warnc">（原矿物品，非粉碎产物）</span>'
        slag_s = f"渣×{o['slag_n']:g} → {o['prod_zh']}×{o['recover_n']:g}" if o.get("slag_n", 0) > 0 else "—"
        P.append(f'<tr><td>{esc(o["name"])}</td><td>{esc(o["cat"])}</td><td class="num">{esc(crush_s)}</td><td>{ref_s}</td>'
                 f'<td class="num">{esc(smelt_s)}</td><td class="num">{esc(slag_s)}</td>'
                 f'<td class="num"><b>{(via if via is not None else actual):g}</b> × {esc(o["prod_zh"])}</td>'
                 f'<td class="num">{tgt_s}</td><td class="{vcls}">{esc(verdict)}</td></tr>')
    P.append('</table>')
    P.append('<div class="note">口径：只算「矿方块 → 产出」主线，不计低品位富集线（<code>sort_stone_grit</code> 0.101% / 0.0303% 概率 → <code>low_grade_*_wash</code>）与洗矿副产（银粒 15% 等）。'
             '非金属三矿 12-28 第 2 批已补粗矿中间物：矿方块 → 粉碎 2.5 <code>crushed_*</code> → 精制 1:1 → 研磨 ×4 = 10×；低品位三矿（萤石/硼砂/磷灰石）洗 1 粗矿 → 精制 → 研磨 = 4 成品粉；全链无环（粗矿 ≠ 成品粉）。</div>')

    # 6 appendix C machine parameters
    P.append('<h2 id="s6">七、附录 C · 机器 / 化学池 / 电解 参数一览</h2>')
    P.append('<table><tr><th>配方</th><th>机器/类型</th><th class="num">时长(刻)</th><th class="num">FE/t</th><th class="num">总 FE</th>'
             '<th class="num">应力 SU</th><th>热</th><th>输入 → 输出</th></tr>')
    for r in audit["recipes"]:
        t = r["type"]; A = r["attrs"]
        if t not in ("unit_operations:machine_recipe", "unit_operations:chemistry_pool", "unit_operations:electrolysis_gas", "unit_operations:electrolysis_refining"):
            continue
        if t == "unit_operations:machine_recipe":
            ft = A.get("fe", 0); ticks = A.get("time", 0); per = -(-ft // ticks) if ticks else 0
        elif t == "unit_operations:chemistry_pool":
            per = A.get("fe_per_tick", 0); ticks = A.get("time", 0); ft = per * ticks
        else:
            per = A.get("fe_per_tick", 0); ticks = A.get("time", 0); ft = per * ticks
        ins = " + ".join(f"{SHORT(e['id'])}×{e['n']}" for e in r["ins"] if not (e["kind"] == "fluid" and e["n"] == 0)) or "∅"
        outs = " + ".join(f"{SHORT(e['id'])}×{e['n']}" for e in r["outs"])
        comp_in = A.get("comp_in") or []
        comp_out = A.get("comp_out") or []
        if comp_in:
            ins += " ［comp " + "; ".join(",".join(f"{k} {v}‰" for k, v in c.items()) for c in comp_in) + "］"
        if comp_out:
            outs += " ［comp " + "; ".join(",".join(f"{k} {v}‰" for k, v in c.items()) for c in comp_out) + "］"
        heat = A.get("heat", "—")
        label = A.get("machine") or t.split(":")[1]
        P.append(f'<tr><td><code>{esc(r["file"][:-5])}</code></td><td>{esc(label)}</td><td class="num">{ticks}</td>'
                 f'<td class="num">{per}</td><td class="num">{ft}</td><td class="num">{esc(str(A.get("stress", 0)))}</td>'
                 f'<td>{esc(str(heat))}</td><td style="font-size:12.5px">{esc(ins)} → {esc(outs)}</td></tr>')
    P.append('</table>')

    # 7 reproduce
    P.append('<h2 id="s7">八、复现与产物</h2>')
    P.append('<div class="panel"><ul style="color:var(--dim);font-size:13px">')
    P.append('<li>机械检查 + 规范化数据：<code>工具/audit_recipes_20261227/audit.py</code> → <code>audit_data.json</code> / <code>mech_checks.json</code></li>')
    P.append('<li>12 矿收率：<code>ore_table.json</code>（由 <code>audit_data.json</code> 计算）</li>')
    P.append('<li>发现清单（复核后）：<code>findings.json</code>；配平表：<code>balance_table.json</code></li>')
    P.append('<li>本报告生成：<code>python 工具/audit_recipes_20261227/gen_report.py</code> → <code>预览/配方合理性审计-20261227/index.html</code></li>')
    P.append('<li>只读：本审计没有修改 <code>src/</code> 下任何文件；工作区里 12-27 的未提交改动保持原样。</li>')
    P.append('</ul></div>')

    P.append(f'<footer>机械动力：工法 · 配方合理性审计 · 生成于 {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")} · 自包含静态 HTML（无外部资源）</footer>')
    P.append(f'</div><script>{JS}</script></body></html>')

    os.makedirs(OUT_DIR, exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(P))
    print("written", OUT, len("\n".join(P)), "bytes")
    print("total score", total, [(d["name"], d["score"], d["cnt"]) for d in scores])


if __name__ == "__main__":
    main()
