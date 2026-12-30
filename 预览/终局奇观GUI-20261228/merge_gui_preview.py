#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/终局奇观GUI-20261228/merge_gui_preview.py
把 6 台「终局奇观」的 GUI 设计稿 _work/<mid>/panel.json 合并成单文件预览：
  预览/终局奇观GUI-20261228/index.html
- 单文件、0 外链、离线可开；canvas 逻辑像素显示列表（r/t/p/a ops）由页面 JS 按 1:1 绘制后按整数倍放大（pixelated）
- 6 台各一卡：总览缩略图 + 大面板（缩放 1.5×/2×/3×，可点开灯箱 4× 级）+ 设计说明（info / legend / notes / design.md 原文）
- 不改 _work/ 与 _shared/ 任何文件
跑法：python 预览/终局奇观GUI-20261228/merge_gui_preview.py
"""
import html
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_HTML = os.path.join(HERE, "index.html")

MIDS = [
    "aggregation_field",
    "molecular_reassembler",
    "void_distillation_tower",
    "bedrock_foundry",
    "spatial_compressor",
    "bedrock_forge",
]

FIN_ZH = {"cream": "搪瓷米白 · cream", "olive": "橄榄灰绿 · olive", "steel": "钢灰 · steel",
          "graphite": "石墨 / 铸铁黑 · graphite", "brick": "耐火砖红 · brick"}

CSS = r"""
:root{--bg:#0f1215;--bg2:#151a1f;--card:#181e24;--line:#2a323b;--ink:#e8e4d8;--dim:#9aa3ab;--acc:#d9a441;--acc2:#5fb3b8;--ok:#4e9a5a}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Microsoft YaHei","PingFang SC","Noto Sans SC",system-ui,sans-serif;line-height:1.55}
a{color:var(--acc)}
code{font-family:Consolas,"Cascadia Mono","Courier New",monospace;background:#11161a;border:1px solid var(--line);border-radius:3px;padding:0 4px;font-size:.92em}
header.hero{padding:34px 28px 22px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#14191e,#0f1215)}
.hero-in{max-width:1480px;margin:0 auto}
.kicker{font-family:Consolas,monospace;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin-bottom:8px}
h1{margin:0 0 8px;font-size:clamp(20px,2.4vw,28px);line-height:1.3}
.sub{color:var(--dim);font-size:13.5px;max-width:1100px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.badge{border:1px solid var(--line);background:#12171c;border-radius:999px;padding:3px 11px;font-size:12px;color:var(--dim)}
.badge.ok{border-color:#2f5a3a;color:#9fd3a8}
.badge.cy{border-color:#2a5560;color:#a5dde2}
nav.top{position:sticky;top:0;z-index:20;display:flex;flex-wrap:wrap;align-items:center;gap:4px 14px;padding:8px 20px;background:rgba(15,18,21,.94);border-bottom:1px solid var(--line);backdrop-filter:blur(6px)}
nav.top a{color:var(--dim);text-decoration:none;font-size:12.5px;padding:3px 2px}
nav.top a:hover{color:var(--ink)}
nav.top .brand{color:var(--ink);font-weight:700;margin-right:6px}
nav.top .sp{flex:1}
.zoom{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--dim)}
.zoom button,.tgl{border:1px solid var(--line);background:#12171c;color:var(--dim);border-radius:4px;padding:3px 9px;font-size:12px;cursor:pointer}
.zoom button.on{border-color:var(--acc);color:var(--acc);background:#1d1a12}
.tgl{border:1px solid var(--line);background:#12171c;color:var(--dim);border-radius:4px;padding:3px 9px;font-size:12px;cursor:pointer}
.tgl.on{border-color:#2f5a3a;color:#9fd3a8}
.tgl.run{border-color:#2f5a3a;color:#9fd3a8}
.tgl.stop{border-color:#5a4a2a;color:#d9a441}
.wrap{max-width:1800px;margin:0 auto;padding:26px 22px 60px}
h2.sec{font-size:19px;margin:34px 0 14px;border-left:3px solid var(--acc);padding-left:10px}
h2.sec small{font-size:12px;color:var(--dim);font-weight:400;margin-left:8px}
.grid6{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}
.thumb{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px;cursor:pointer;display:flex;gap:10px;align-items:center;text-decoration:none;color:inherit}
.thumb:hover{border-color:#3d4854}
.thumb canvas{width:250px;height:auto;image-rendering:pixelated;image-rendering:crisp-edges;background:#0d1013;border:1px solid #000;border-radius:2px;flex:0 0 auto}
.thumb .tm{min-width:0}
.thumb h3{margin:0;font-size:14.5px}
.thumb .en{font-family:Consolas,monospace;font-size:10.5px;color:var(--dim);letter-spacing:.04em}
.thumb p{margin:5px 0 0;font-size:11.5px;color:var(--dim)}
.chip{display:inline-block;border:1px solid var(--line);border-radius:3px;padding:0 5px;font-size:10.5px;color:var(--dim);margin:3px 3px 0 0}
.machine{background:var(--card);border:1px solid var(--line);border-radius:8px;margin-top:22px;padding:16px;scroll-margin-top:52px}
.mhead{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px;margin-bottom:10px}
.mhead h2{margin:0;font-size:19px}
.mhead .no{font-family:Consolas,monospace;color:var(--acc);font-size:13px}
.mhead .en{font-family:Consolas,monospace;font-size:11.5px;color:var(--dim);letter-spacing:.05em}
.mhead .meta{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap}
.mbody{display:grid;grid-template-columns:minmax(0,auto) minmax(320px,1fr);gap:20px;align-items:start}
@media(max-width:1560px){.mbody{grid-template-columns:1fr}}
.stage{background:#0d1013;border:1px solid #000;border-radius:4px;padding:14px;overflow:auto;max-width:100%}
.stage canvas{display:block;image-rendering:pixelated;image-rendering:crisp-edges;cursor:zoom-in}
.side{min-width:0}
.side h4{margin:10px 0 4px;font-size:12.5px;color:var(--acc);letter-spacing:.03em}
.side ul{margin:0;padding-left:18px;font-size:12.5px;color:#cfd4d8}
.side li{margin:2px 0}
.side table{border-collapse:collapse;font-size:12px;width:100%}
.side td{border-bottom:1px solid #222a32;padding:2px 4px;vertical-align:top}
.side td:first-child{color:var(--dim);white-space:nowrap;width:1%;padding-right:10px}
details.more{margin-top:12px}
details.more summary{cursor:pointer;color:var(--acc2);font-size:12.5px}
details.more pre{white-space:pre-wrap;background:#11161a;border:1px solid var(--line);border-radius:4px;padding:10px;font-size:11.5px;line-height:1.5;max-height:420px;overflow:auto}
footer{border-top:1px solid var(--line);color:var(--dim);font-size:11.5px;padding:14px 22px 26px;text-align:center}
#lb{position:fixed;inset:0;background:rgba(7,9,11,.94);display:none;z-index:100;align-items:center;justify-content:center;flex-direction:column;padding:22px}
#lb.on{display:flex}
#lb canvas{image-rendering:pixelated;image-rendering:crisp-edges;max-width:96vw;max-height:86vh;border:1px solid #333}
#lb-cap{color:var(--dim);font-size:12px;margin-top:8px}
#lb-close{position:absolute;top:10px;right:14px;background:#1a2026;color:#eee;border:1px solid var(--line);border-radius:4px;width:32px;height:32px;font-size:18px;cursor:pointer}
"""

JS = r"""
const FONT_ZH = '"Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif';
const FONT_MONO = 'Consolas,"Cascadia Mono","Courier New",monospace';
const COLORS = ['left','center','right'];
function paintOps(ctx, cv) {
  const ops = cv.ops;
  for (let i = 0; i < ops.length; i++) {
    const o = ops[i], t = o[0];
    if (t === 'r') {
      ctx.fillStyle = o[5];
      ctx.fillRect(o[1], o[2], o[3], o[4]);
    } else if (t === 't') {
      const f = o[6] | 0;
      ctx.font = ((f & 1) ? '700 ' : '400 ') + o[5] + 'px ' + ((f & 2) ? FONT_MONO : FONT_ZH);
      ctx.textAlign = COLORS[o[7] || 0] || 'left';
      ctx.textBaseline = 'top';
      ctx.fillStyle = o[4];
      ctx.fillText(o[3], o[1], o[2]);
    } else if (t === 'p') {
      const a = o[2];
      ctx.fillStyle = o[1];
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      for (let j = 2; j < a.length; j += 2) ctx.lineTo(a[j], a[j + 1]);
      ctx.closePath();
      ctx.fill();
    } else if (t === 'a') {
      ctx.strokeStyle = o[6];
      ctx.lineWidth = o[7] || 1;
      ctx.beginPath();
      ctx.arc(o[1] + 0.5, o[2] + 0.5, o[3], (o[4] - 90) * Math.PI / 180, (o[5] - 90) * Math.PI / 180);
      ctx.stroke();
    }
  }
}
function paintPanel(canvas, p, frameIdx) {
  canvas.width = p.canvas.w; canvas.height = p.canvas.h;
  const ctx = canvas.getContext('2d');
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, p.canvas.w, p.canvas.h);
  paintOps(ctx, p.canvas);
  if (p.anim && p.anim.state_ops) {
    const so = p.anim.state_ops[RUN_DEMO ? 'running' : 'stopped'] || [];
    if (so.length) paintOps(ctx, {ops: so});
  }
  if (RUN_DEMO && frameIdx !== null && p.anim && p.anim.frames_ops && p.anim.frames_ops.length) {
    const n = p.anim.frames_ops.length;
    const fr = p.anim.frames_ops[((frameIdx % n) + n) % n];
    paintOps(ctx, {ops: fr});
  }
}
let ZOOM = 3;
let ANIM_ON = !(typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
let RUN_DEMO = true;
const FPS = 8;
let animStart = 0, lastF = -1, rafId = 0, lbMid = null;
function applyZoom() {
  document.querySelectorAll('.stage canvas').forEach(c => {
    const cv = PANELS_BY_ID[c.dataset.mid].canvas;
    c.style.width = (cv.w * ZOOM) + 'px';
    c.style.height = (cv.h * ZOOM) + 'px';
  });
  document.querySelectorAll('.zoom button').forEach(b => b.classList.toggle('on', parseFloat(b.dataset.z) === ZOOM));
  try { localStorage.setItem('wonder_gui_zoom_v2', String(ZOOM)); } catch (e) {}
}
function paintAll(frameIdx) {
  document.querySelectorAll('canvas[data-role="main"]').forEach(c => paintPanel(c, PANELS_BY_ID[c.dataset.mid], frameIdx));
  if (lbMid) paintPanel(lbCanvas, PANELS_BY_ID[lbMid], frameIdx);
}
function loop(now) {
  if (!ANIM_ON || !RUN_DEMO) return;
  const f = Math.floor((now - animStart) / (1000 / FPS));
  if (f !== lastF) { lastF = f; paintAll(f); }
  rafId = requestAnimationFrame(loop);
}
function updateAnimBtn() {
  const b = document.getElementById('anim-toggle');
  if (!b) return;
  b.textContent = ANIM_ON ? '⏸ 动画：开（8fps）' : '▶ 动画：关（静止基线）';
  b.classList.toggle('on', ANIM_ON);
  b.title = ANIM_ON ? '动画总开关：开（8fps 阶梯逐帧循环）；点击暂停到静态基线' : '动画总开关：关（静态基线）；点击恢复 8fps 逐帧动画';
}
function updateRunBtn() {
  const b = document.getElementById('run-toggle');
  if (!b) return;
  b.textContent = RUN_DEMO ? '状态：运行中' : '状态：已停机';
  b.classList.toggle('run', RUN_DEMO);
  b.classList.toggle('stop', !RUN_DEMO);
  b.title = RUN_DEMO ? '演示状态：运行中（应用运行态状态补丁并播放机构动画）；点击切到已停机（冻结第 0 帧、显示停机原因红牌）' : '演示状态：已停机（冻结在静态基线帧，状态行琥珀 LED + 停机原因红牌）；点击切回运行中';
}
function restartAnim() {
  cancelAnimationFrame(rafId);
  if (ANIM_ON && RUN_DEMO) {
    animStart = performance.now(); lastF = -1;
    rafId = requestAnimationFrame(loop);
  } else {
    lastF = -1;
    paintAll(null);
  }
  updateAnimBtn();
  updateRunBtn();
}
const lb = document.getElementById('lb');
const lbCanvas = document.getElementById('lb-canvas');
const lbCap = document.getElementById('lb-cap');
function sizeLightbox(p) {
  const s = Math.max(1, Math.min(Math.floor((window.innerWidth - 60) / p.canvas.w), Math.floor((window.innerHeight - 110) / p.canvas.h), 4));
  lbCanvas.style.width = (p.canvas.w * s) + 'px';
  lbCanvas.style.height = (p.canvas.h * s) + 'px';
  return s;
}
function openLightbox(mid) {
  const p = PANELS_BY_ID[mid];
  lbMid = mid;
  const fr = (ANIM_ON && RUN_DEMO && lastF >= 0) ? lastF : null;
  paintPanel(lbCanvas, p, fr);
  const s = sizeLightbox(p);
  const an = p.anim ? (' · 动画 ' + p.anim.frames + ' 帧 @8fps（' + (RUN_DEMO ? '运行中' : '已停机·冻结') + '）') : '';
  lbCap.textContent = 'W' + p.no + ' · ' + p.zh + ' · ' + p.en + ' — ' + p.canvas.w + '×' + p.canvas.h + ' 逻辑像素 @ ' + s + '×' + an;
  lb.classList.add('on');
}
function closeLightbox() { lb.classList.remove('on'); lbMid = null; }
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('canvas[data-role="thumb"]').forEach(c => paintPanel(c, PANELS_BY_ID[c.dataset.mid], null));
  paintAll(null);
  try {
    const v = parseFloat(localStorage.getItem('wonder_gui_zoom_v2') || '');
    if ([2, 3, 4].includes(v)) ZOOM = v;
  } catch (e) {}
  applyZoom();
  updateAnimBtn();
  updateRunBtn();
  document.querySelectorAll('.zoom button').forEach(b => b.addEventListener('click', () => { ZOOM = parseFloat(b.dataset.z); applyZoom(); }));
  document.getElementById('anim-toggle').addEventListener('click', () => { ANIM_ON = !ANIM_ON; restartAnim(); });
  document.getElementById('run-toggle').addEventListener('click', () => { RUN_DEMO = !RUN_DEMO; restartAnim(); });
  document.querySelectorAll('canvas[data-role="main"]').forEach(c => c.addEventListener('click', () => openLightbox(c.dataset.mid)));
  document.getElementById('lb-close').addEventListener('click', closeLightbox);
  lb.addEventListener('click', (e) => { if (e.target === lb) closeLightbox(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeLightbox(); });
  if (ANIM_ON && RUN_DEMO) restartAnim();
});
"""


def esc(s):
    return html.escape(str(s), quote=True)


def load_panels():
    panels = []
    for mid in MIDS:
        d = os.path.join(HERE, "_work", mid)
        pj = json.load(open(os.path.join(d, "panel.json"), encoding="utf-8"))
        dp = os.path.join(d, "design.md")
        design = open(dp, encoding="utf-8").read() if os.path.isfile(dp) else ""
        pj["design_md"] = design
        panels.append(pj)
    panels.sort(key=lambda p: p.get("no", 99))
    return panels


def validate(panels):
    errs = []
    for p in panels:
        cv = p.get("canvas")
        if not cv or cv.get("w") != 392 or cv.get("h") != 256:
            errs.append("%s canvas 不是 392×256: %r" % (p.get("id"), cv and (cv.get("w"), cv.get("h"))))
        if p.get("uw", 999) > 208:
            errs.append("%s uw>208" % p.get("id"))
        for o in (cv or {}).get("ops", []):
            if o[0] not in ("r", "t", "p", "a"):
                errs.append("%s 非法 op %r" % (p.get("id"), o[0])); break
            if o[0] == "r" and (o[1] < 0 or o[2] < 0 or o[1] + o[3] > cv["w"] or o[2] + o[4] > cv["h"]):
                errs.append("%s 矩形越界 %r" % (p.get("id"), o)); break
        an = p.get("anim")
        if not an or an.get("fps") != 8 or not isinstance(an.get("frames"), int) or an["frames"] < 8:
            errs.append("%s 缺 anim / fps!=8 / frames 非法" % p.get("id"))
        else:
            fo = an.get("frames_ops") or []
            if len(fo) != an["frames"]:
                errs.append("%s anim.frames_ops 长度 %d != frames %d" % (p.get("id"), len(fo), an["frames"]))
            for fi, ops in enumerate(fo):
                if len(ops) > 600:
                    errs.append("%s anim f%d ops=%d > 600" % (p.get("id"), fi, len(ops)))
                for o in ops:
                    if o[0] not in ("r", "t", "p", "a"):
                        errs.append("%s anim f%d 非法 op %r" % (p.get("id"), fi, o[0])); break
                    if o[0] == "r" and (o[1] < 0 or o[2] < 0 or o[1] + o[3] > cv["w"] or o[2] + o[4] > cv["h"]):
                        errs.append("%s anim f%d 矩形越界 %r" % (p.get("id"), fi, o)); break
            so = an.get("state_ops")
            if not isinstance(so, dict) or "running" not in so or "stopped" not in so:
                errs.append("%s anim 缺 state_ops.running/stopped" % p.get("id"))
            else:
                for sk in ("running", "stopped"):
                    for o in so.get(sk) or []:
                        if o[0] not in ("r", "t", "p", "a"):
                            errs.append("%s state_ops.%s 非法 op %r" % (p.get("id"), sk, o[0])); break
                        if o[0] == "r" and (o[1] < 0 or o[2] < 0 or o[1] + o[3] > cv["w"] or o[2] + o[4] > cv["h"]):
                            errs.append("%s state_ops.%s 矩形越界 %r" % (p.get("id"), sk, o)); break
    return errs


def build():
    panels = load_panels()
    errs = validate(panels)
    assert not errs, errs
    total_ops = sum(len(p["canvas"]["ops"]) for p in panels)
    total_aframes = sum(int(p.get("anim", {}).get("frames", 0)) for p in panels)
    total_aops = sum(sum(len(fr) for fr in p.get("anim", {}).get("frames_ops", [])) for p in panels)
    payload = []
    for p in panels:
        q = dict(p)
        q.pop("design_md", None)
        payload.append(q)
    data_json = json.dumps({"panels": payload}, ensure_ascii=False, separators=(",", ":"))

    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>")
    A.append("<meta name='viewport' content='width=device-width,initial-scale=1'>")
    A.append("<title>机械动力：工法 · 终局奇观六机 · 定制化 GUI 设计稿（静态 + 8fps 动画）（2026-12-28）</title>")
    A.append("<style>%s</style></head><body>" % CSS)
    A.append("<header class='hero'><div class='hero-in'>")
    A.append("<div class='kicker'>Create : Engineering Works · Endgame Wonders · Custom Machine GUI Design Preview</div>")
    A.append("<h1>机械动力：工法 · 终局奇观六机 · 定制化 GUI 设计稿（静态 + 8fps 逐帧动画）</h1>")
    A.append("<div class='sub'>沿用「机器GUI定制-20261226 · 1970s 搪瓷仪表盘」口径：独立双框（机器面板 + 原版 176×96 玩家物品栏、中间 10px 缝）、"
             "机器面板宽 208 · 高 134（总栈高 240 + 上下 PAD 8 → 画布 392×256）、纯像素显示列表（直角矩形 + 像素字符，无渐变/无贴图/无外链）。"
             "每台按自己的配方、流体/气体、端口与工艺读数定制槽位、罐、读数条、停机 chips 与签名仪表窗。"
             "动画按既有口径：运行中才动、停机冻结第 0 帧——顶部「状态：运行中 / 已停机」切换运行/停机状态补丁（绿 LED 无停机红牌 ↔ 琥珀 LED + 停机原因红牌），只保留有工艺/机构意义的动画（纯氛围动效已删）。只读设计稿预览（未改 src / 未构建 / 未部署 / 未 commit）。</div>")
    A.append("<div class='badges'>"
             "<span class='badge ok'>完成 6 / 6 台</span>"
             "<span class='badge'>机器面板 W1~W6 · uw 208 · PANEL_H 134</span>"
             "<span class='badge'>画布 392×256（逻辑像素）</span>"
             "<span class='badge cy'>像素 ops 共 %d 条</span>"
             "<span class='badge cy'>逐帧动画 8fps · 6 台共 %d 帧（%d 条叠加 ops）· 运行/停机状态联动</span>"
             "<span class='badge'>物品栏 176×96 原版只读</span>"
             "<span class='badge ok'>单文件自包含 · 0 外链</span>"
             "</div></div></header>" % (total_ops, total_aframes, total_aops))

    nav = ["<nav class='top'><a class='brand' href='#top'>工法 · 终局奇观 GUI</a>",
           "<a href='#overview'>总览</a>"]
    for p in panels:
        nav.append("<a href='#m-%s'>W%s %s</a>" % (p["id"], p.get("no"), esc(p["zh"])))
    nav.append("<span class='sp'></span>")
    nav.append("<button class='tgl run' id='run-toggle' type='button'>状态：运行中</button>")
    nav.append("<button class='tgl' id='anim-toggle' type='button' aria-pressed='true'>⏸ 动画：开（8fps）</button>")
    nav.append("<span class='zoom'>面板缩放 "
               "<button type='button' data-z='2'>2×</button>"
               "<button type='button' data-z='3'>3×</button>"
               "<button type='button' data-z='4'>4×</button></span></nav>")
    A.append("".join(nav))

    A.append("<div class='wrap' id='top'>")
    A.append("<h2 class='sec' id='overview'>总览对比 <small>W1~W6 · 点击缩略图跳转到该机面板</small></h2>")
    A.append("<div class='grid6'>")
    for p in panels:
        A.append("<a class='thumb' href='#m-%s'><canvas data-role='thumb' data-mid='%s' width='%d' height='%d'></canvas>"
                 "<div class='tm'><h3>W%s · %s</h3><div class='en'>%s · %s</div>"
                 "<p>%s · %s</p><div>%s</div></div></a>"
                 % (p["id"], p["id"], p["canvas"]["w"], p["canvas"]["h"], p.get("no"), esc(p["zh"]),
                    esc(p.get("en", "")), esc(p["id"]), esc(p.get("uw")), esc(FIN_ZH.get(p.get("fin"), p.get("fin"))),
                    "".join("<span class='chip'>%s</span>" % esc(x) for x in p.get("legend", [])[:3])))
    A.append("</div>")

    for p in panels:
        A.append("<section class='machine' id='m-%s'>" % p["id"])
        A.append("<div class='mhead'><span class='no'>W%s</span><h2>%s</h2><span class='en'>%s · <code>%s</code></span>"
                 "<span class='meta'><span class='chip'>uw %s</span><span class='chip'>PANEL_H 134</span>"
                 "<span class='chip'>%s</span><span class='chip'>动力 %s</span><span class='chip'>canvas %d×%d</span>"
                 "<span class='chip'>ops %d</span>%s</span></div>"
                 % (p.get("no"), esc(p["zh"]), esc(p.get("en", "")), p["id"], esc(p.get("uw")),
                    esc(FIN_ZH.get(p.get("fin"), p.get("fin"))), esc(p.get("power", "")),
                    p["canvas"]["w"], p["canvas"]["h"], len(p["canvas"]["ops"]),
                    ("<span class='chip'>动画 %d 帧 @%dfps</span>" % (p["anim"]["frames"], p["anim"]["fps"])) if p.get("anim") else ""))
        A.append("<div class='mbody'><div class='stage'><canvas data-role='main' data-mid='%s' width='%d' height='%d'></canvas></div>"
                 % (p["id"], p["canvas"]["w"], p["canvas"]["h"]))
        A.append("<div class='side'>")
        if p.get("info"):
            A.append("<h4>区划与要素</h4><table>")
            for it in p["info"]:
                if isinstance(it, dict):
                    A.append("<tr><td>%s</td><td>%s</td></tr>" % (esc(it.get("label", "")), esc(it.get("text", ""))))
                else:
                    A.append("<tr><td colspan='2'>%s</td></tr>" % esc(it))
            A.append("</table>")
        if p.get("legend"):
            A.append("<h4>设计要点</h4><ul>")
            for it in p["legend"]:
                A.append("<li>%s</li>" % esc(it))
            A.append("</ul>")
        if p.get("anim"):
            an = p["anim"]
            A.append("<h4>动画（%d 帧 @ %d fps · %.1f s 无缝循环 · 运行中才动 / 停机冻结第 0 帧）</h4><ul>" % (an["frames"], an["fps"], an["frames"] / float(an["fps"])))
            if an.get("summary"):
                A.append("<li>%s</li>" % esc(an["summary"]))
            for it in an.get("binding", []):
                A.append("<li>%s</li>" % esc(it))
            A.append("</ul>")
            if an.get("static"):
                A.append("<h4>动画中保持静止</h4><ul>")
                for it in an["static"]:
                    A.append("<li>%s</li>" % esc(it))
                A.append("</ul>")
        if p.get("notes"):
            A.append("<h4>备注 / 示例读数</h4><ul>")
            for it in p["notes"]:
                A.append("<li>%s</li>" % esc(it))
            A.append("</ul>")
        A.append("</div></div>")
        if p.get("design_md"):
            A.append("<details class='more'><summary>design.md 原文（点击展开）</summary><pre>%s</pre></details>"
                     % esc(p["design_md"]))
        A.append("</section>")

    A.append("</div>")
    A.append("<footer>机械动力：工法 · 终局奇观六机 · 定制化 GUI 设计稿（静态 + 8fps 逐帧动画）（2026-12-28）· 由 "
             "<code>预览/终局奇观GUI-20261228/merge_gui_preview.py</code> 生成 · "
             "单文件自包含（内嵌像素 ops %d 条 · 逐帧动画 %d 帧 / %d 条叠加 ops · 0 外链）</footer>" % (total_ops, total_aframes, total_aops))
    A.append("<div id='lb' role='dialog' aria-modal='true' aria-label='放大预览'>"
             "<button id='lb-close' type='button' aria-label='关闭'>×</button>"
             "<canvas id='lb-canvas'></canvas><div id='lb-cap'></div></div>")
    A.append("<script>const DATA = %s;const PANELS_BY_ID = {};DATA.panels.forEach(p => PANELS_BY_ID[p.id] = p);%s</script>"
             % (data_json, JS))
    A.append("</body></html>")
    doc = "\n".join(A)
    # JSON in script may contain </script>? design.md removed from payload; ops/text unlikely. Guard:
    assert "</script>" not in data_json
    with open(OUT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)

    doc_nopre = re.sub(r"<pre>.*?</pre>", "", doc, flags=re.S)  # design.md 原文里的自检描述文字不计
    n_http = len(re.findall(r"https?://", doc_nopre))
    n_src = len(re.findall(r"<script[^>]+src=", doc_nopre))
    n_link = len(re.findall(r"<link\b", doc_nopre))
    n_asset = len(re.findall(r"url\(|@import|data:image|src=['\"]", doc_nopre))
    n_sections = len(re.findall(r"<section class='machine'", doc))
    n_thumb = len(re.findall(r"data-role='thumb'", doc))
    n_main = len(re.findall(r"data-role='main'", doc))
    size_b = os.path.getsize(OUT_HTML)
    print("OK -> %s" % OUT_HTML)
    print("bytes=%d (%.2f MB) panels=%d ops=%d thumbs=%d mains=%d http=%d script_src=%d link=%d"
          % (size_b, size_b / 1048576.0, len(panels), total_ops, n_thumb, n_main, n_http, n_src, n_link))
    assert n_http == 0 and n_src == 0 and n_link == 0 and n_asset == 0, "external reference found"
    assert n_sections == 6 and n_thumb == 6 and n_main == 6
    print("self-check passed; ids:", ", ".join(p["id"] for p in panels))


if __name__ == "__main__":
    build()
