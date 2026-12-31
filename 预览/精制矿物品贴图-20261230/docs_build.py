# -*- coding: utf-8 -*-
"""index.html / design.md / report.json 构建（全部内容内嵌，无外链）。"""
import html as _html
import json
import os
import re

import art_define as AD

HERE = os.path.dirname(os.path.abspath(__file__))
SCH = "unit-operations/refined-ore-textures-preview/1"


def esc(s):
    return _html.escape(str(s), quote=True)


def _img(uri, key, cls, alt):
    return '<img class="px %s" src="%s" alt="%s">' % (cls, uri[key], esc(alt))


def _strips(uri, key, alt):
    def seq():
        return "".join(_img(uri, key, "px%d" % s, alt + " %d×" % s) for s in (1, 2, 3, 4))
    return ('<div class="striprow"><div class="strip dark"><span class="sl">深底</span>' + seq()
            + '</div><div class="strip light"><span class="sl">浅底</span>' + seq() + "</div></div>")


def _slot(uri, key, alt, count="64"):
    return ('<span class="slot">' + _img(uri, key, "px2", alt)
            + '<span class="count">%s</span></span>' % count)


def _palette_current(m):
    out = []
    for c in m["colors"]:
        out.append('<span class="switem"><span class="sw" style="background:%s"></span>'
                   '<span class="swmeta"><code>%s</code><br><span class="tiny">×%d</span></span></span>'
                   % (c["hex"], c["hex"], c["count"]))
    return '<div class="swatches">' + "".join(out) + "</div>"


def _palette_candidate(iid, ma, mb):
    out = []
    for tone, c in zip(AD.TONES, AD.PALETTES[iid]):
        na = ma["palette_usage"][tone]
        nb = mb["palette_usage"][tone]
        dim = " dim" if na == 0 and nb == 0 else ""
        out.append('<span class="switem%s"><span class="sw" style="background:%s"></span>'
                   '<span class="swmeta"><b>%s</b> <code>%s</code><br>'
                   '<span class="tiny">A×%d / B×%d</span></span></span>'
                   % (dim, AD.rgb_hex(c), esc(AD.TONE_ROLE[tone]), AD.rgb_hex(c), na, nb))
    return '<div class="swatches">' + "".join(out) + "</div>"


def _metric_table(mc, ma, mb):
    def row(label, fn):
        return "<tr><th>%s</th><td class='num'>%s</td><td class='num'>%s</td><td class='num'>%s</td></tr>" % (
            label, fn(mc), fn(ma), fn(mb))
    rows = [
        ("不透明像素", lambda m: "%d / 256" % m["opaque_pixels"]),
        ("覆盖率", lambda m: "%.1f%%" % m["coverage_pct"]),
        ("色数", lambda m: "%d" % m["unique_colors"]),
        ("近白像素（项目口径）", lambda m: "%d" % m["near_white"]),
        ("通道 ≥240 像素（更严）", lambda m: "%d" % m["channel_ge_240"]),
        ("iso 孤立像素率（同色 8 邻=0）", lambda m: "%.4f（%d px）" % (m["iso_rate"], m["iso_pixels"])),
        ("深色占比（lum &lt; 0.5）", lambda m: "%.1f%%" % (m["dark_ratio"] * 100)),
        ("亮度中位", lambda m: "%.3f" % m["lum_median"]),
        ("最亮通道 max(R,G,B)", lambda m: "%d" % m["max_channel"]),
        ("不透明掩码连通块（8 邻）", lambda m: "%d 块（%s px）" % (m["component_count"], "+".join(str(x) for x in m["components_8conn"]))),
        ("外形包围盒（px）", lambda m: "%d×%d" % (m["bbox_wh"][0], m["bbox_wh"][1])),
        ("alpha / 四角透明", lambda m: "仅 0/255 · 四角透明 ✓" if m["alpha_only_0_255"] and m["corners_transparent"] else "见读数"),
    ]
    body = "".join(row(label, fn) for label, fn in rows)
    return ('<table class="tbl"><thead><tr><th>指标</th><th style="text-align:right">当前</th>'
            '<th style="text-align:right">主推 A</th><th style="text-align:right">备选 B</th></tr></thead>'
            "<tbody>" + body + "</tbody></table>")


CSS = r"""
:root{
  --bg:#f4f2ed;--panel:#ffffff;--ink:#1c1d21;--soft:#666970;--line:#d9d5cb;
  --accent:#b06018;--accent-bg:#fff6e8;--ok:#347648;--hold:#4a6080;--hold-bg:#eef3f9;
  --red:#a3402f;--red-bg:#fbf0ec;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);color:var(--ink);
  font-family:"Microsoft YaHei","PingFang SC","Noto Sans SC",system-ui,sans-serif;line-height:1.7;font-size:14px}
.wrap{max-width:1240px;margin:0 auto;padding:28px 20px 64px}
a{color:var(--hold);text-decoration:none}
a:hover{text-decoration:underline}
.eyebrow{font-size:12px;letter-spacing:.14em;color:var(--accent);font-weight:700;margin-bottom:4px}
h1{font-size:26px;margin:0 0 6px;letter-spacing:.3px}
h2{font-size:20px;margin:38px 0 12px;padding-bottom:6px;border-bottom:2px solid var(--line)}
h3{font-size:16px;margin:0}
h4{font-size:14px;margin:14px 0 6px}
code{font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;font-size:12px;background:#efede7;padding:1px 5px;border-radius:4px}
pre{background:#23262c;color:#e9e7e1;padding:12px 14px;border-radius:8px;overflow:auto;font-size:12px;line-height:1.55}
pre code{background:transparent;color:inherit;padding:0}
.sub{color:var(--soft);margin:0 0 12px}
.banner{background:var(--accent-bg);border:1px solid #e2c48a;border-left:5px solid var(--accent);border-radius:8px;padding:12px 16px;margin:14px 0 18px}
.banner b{color:var(--accent)}
.banner.blue{background:var(--hold-bg);border-color:#b9d0e8;border-left-color:var(--hold)}
.banner.blue b{color:var(--hold)}
.banner.red{background:var(--red-bg);border-color:#e5bfb5;border-left-color:var(--red)}
.banner.red b{color:var(--red)}
nav.anchors{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 6px}
nav.anchors a{font-size:12.5px;padding:3px 10px;border:1px solid var(--line);border-radius:99px;background:#fff;color:var(--ink)}
nav.anchors a:hover{border-color:var(--accent);color:var(--accent);text-decoration:none}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:12px 0 8px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.stat .n{font-size:21px;font-weight:700}
.stat .l{color:var(--soft);font-size:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:14px 0}
.card.cur{border-left:4px solid var(--red)}
.card.cand{border-left:4px solid var(--accent)}
.card h3 code{font-size:11.5px;font-weight:400;margin-left:4px}
.itemhead{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.badge{display:inline-block;font-size:11px;padding:2px 9px;border-radius:99px;border:1px solid transparent;white-space:nowrap}
.badge.curr{background:var(--red-bg);color:var(--red);border-color:#e5bfb5}
.badge.a{background:var(--accent-bg);color:var(--accent);border-color:#e6c3a0}
.badge.b{background:var(--hold-bg);color:var(--hold);border-color:#bccde0}
.badge.ok{background:#e9f3ec;color:var(--ok);border-color:#b9d6c2}
.badge.warn{background:#fdf0e2;color:var(--accent);border-color:#e6c3a0}
.hue{display:inline-block;font-size:12px;padding:1px 10px;border-radius:99px;border:1px solid}
.viewrow{display:flex;gap:16px;flex-wrap:wrap;align-items:flex-end}
.viewcap{font-size:11.5px;color:var(--soft);margin-bottom:4px}
.tilebox{flex:0 0 auto}
.checker{display:inline-block;line-height:0;border:1px solid #b5b0a3;border-radius:5px;background:repeating-conic-gradient(#d0d0ca 0% 25%,#bcbcb5 0% 50%) 0 0 / 32px 32px;overflow:hidden;vertical-align:middle}
.checker.s8{background-size:16px 16px}
.checker.big{width:256px;max-width:100%}
.checker.big img{width:100%;height:auto;aspect-ratio:1/1;display:block}
.checker.small{width:128px}
.checker.small img{width:128px;height:128px;display:block}
.panel{display:inline-flex;align-items:center;justify-content:center;border-radius:6px;border:1px solid #3a3d44;line-height:0}
.panel.dark{background:#24272d}
.panel.light{background:#d8d8d2;border-color:#b8b4a8}
img.px{display:inline-block;vertical-align:middle;image-rendering:pixelated}
.px1{width:16px;height:16px}.px2{width:32px;height:32px}.px3{width:48px;height:48px}
.px4{width:64px;height:64px}.px8{width:128px;height:128px}.px16{width:256px;height:256px}
.striprow{display:flex;flex-direction:column;gap:5px}
.strip{display:flex;align-items:center;gap:4px;padding:3px 6px;border-radius:6px;line-height:1}
.strip.dark{background:#24272d;color:#c8cbd2}
.strip.light{background:#d8d8d2;color:#46484d}
.strip .sl{font-size:11px;min-width:26px}
.slot{position:relative;display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;background:#8b8b8b;border:2px solid;border-color:#373737 #ffffff #ffffff #373737;vertical-align:middle}
.slot .count{position:absolute;right:-2px;bottom:-6px;font-size:13px;font-weight:700;color:#fff;text-shadow:2px 2px 0 #3f3f3f;line-height:1}
.tiny{font-size:11.5px;color:var(--soft);line-height:1.55}
.metaline{margin:10px 0 4px;font-size:12.5px;color:var(--soft)}
.problem{margin:6px 0 0;color:var(--red);font-size:12.5px}
.compare3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:8px 0 4px}
.compare2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:8px 0 4px}
.col{background:#faf9f6;border:1px solid var(--line);border-radius:10px;padding:10px;min-width:0}
.col.a{background:#fffaf2;border-color:#e7cfae}
.col.b{background:#f5f8fc;border-color:#c9d7e6}
.colhead{font-size:12.5px;font-weight:700;margin-bottom:6px}
.col.cur .colhead{color:var(--red)}.col.a .colhead{color:var(--accent)}.col.b .colhead{color:var(--hold)}
.subviews{margin-top:8px;display:flex;gap:8px;align-items:flex-start;flex-wrap:wrap}
.rightstack{display:flex;flex-direction:column;gap:6px}
.slotline{display:flex;align-items:center;gap:8px;margin-top:2px}
.details2{display:grid;grid-template-columns:1.05fr 1fr;gap:16px;margin:12px 0 4px}
.subhead{font-size:12px;color:var(--soft);font-weight:700;margin:2px 0 6px}
.swatches{display:flex;flex-wrap:wrap;gap:7px 10px}
.switem{display:inline-flex;align-items:center;gap:6px;font-size:11.5px}
.switem.dim{opacity:.42}
.sw{display:inline-block;width:18px;height:18px;border-radius:4px;border:1px solid rgba(0,0,0,.28);flex:0 0 auto}
.swmeta{line-height:1.35}
.swmeta code{font-size:10.5px;padding:0 3px}
table.tbl{width:100%;border-collapse:collapse;font-size:12px}
table.tbl th,table.tbl td{border-bottom:1px solid var(--line);padding:5px 6px;text-align:left;vertical-align:top}
table.tbl th{color:var(--soft);font-weight:700;background:#faf9f6}
table.tbl td.num{text-align:right;font-variant-numeric:tabular-nums}
.why{margin:8px 0 0;padding-left:18px}
.why li{margin:3px 0}
.listtight{margin:4px 0 0;padding-left:20px}
.listtight li{margin:4px 0}
details{margin:10px 0 0}
summary{cursor:pointer;color:var(--hold);font-size:12.5px}
.two{display:grid;grid-template-columns:1.08fr .92fr;gap:18px;align-items:start}
.minigrid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.minicell{background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.minicell .tiny{display:block;margin-top:4px}
.mono{font-family:Consolas,"Cascadia Mono",ui-monospace,monospace;font-size:11.5px;word-break:break-all}
footer.foot{margin-top:34px;padding-top:12px;border-top:2px solid var(--line);color:var(--soft);font-size:12px}
.decide li{margin:8px 0}
@media (max-width:960px){.compare3,.compare2{grid-template-columns:1fr}.two,.details2{grid-template-columns:1fr}.minigrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""

CODE_SNIPPET = '''_REFINED_ANCHORS = ((1, 2), (9, 2), (4, 9), (11, 8))


def make_refined_chunk(pal, seed, style):
    """棱角精制矿块：4 个块，形状组合 / 抖动 / 色板逐件不同。"""
    im = _blank()
    for i, (ax, ay) in enumerate(_REFINED_ANCHORS):
        cells = _REFINED_FACETS[(style + i) % len(_REFINED_FACETS)]
        dx = int(F._p_hash(i, 71, seed) * 2)
        dy = int(F._p_hash(i, 73, seed) * 2)
        for x, y, tone in cells:
            _put(im, ax + dx + x, ay + dy + y, pal[tone])
    return im


# _REFINED_FACETS 共 6 个模板，每个 6~9 像素（2×3 / 3×3 / 4×2），
# tone 只用 2/3/4/5；例如其中一个：
# [(0, 0, 4), (1, 0, 4),
#  (0, 1, 3), (1, 1, 3),
#  (0, 2, 2), (1, 2, 2)]
# REFINED_PAL 为 6 阶；最深两阶（0/1）在此函数中从不使用。'''


def _cur_problem(m):
    return ("问题：4 个固定锚点（(1,2)/(9,2)/(4,9)/(11,8) + 0~1px 抖动）各画一个 2×3~4×2 的小色块，"
            "共 %d 像素（占 16×16 画布 %s%%）、仅 %d 色；最深两阶从不上场、没有暗轮廓，"
            "四块彼此不相连——16×16 下读成 4 撮细小碎屑/粉末，而不是「精制矿块」。"
            % (m["opaque_pixels"], m["coverage_pct"], m["unique_colors"]))


def build_html(data):
    uri = data["uri"]
    current = data["current"]
    candidates = data["candidates"]
    optional = data["optional"]
    powder = data["powder"]
    checks = data["checks"]
    ids = list(candidates.keys())
    mc_all = [current[i]["metrics"] for i in ids]
    ma_all = [candidates[i]["A"]["metrics"] for i in ids]
    mb_all = [candidates[i]["B"]["metrics"] for i in ids]
    cur_px_min, cur_px_max = min(m["opaque_pixels"] for m in mc_all), max(m["opaque_pixels"] for m in mc_all)
    a_px_min, a_px_max = min(m["opaque_pixels"] for m in ma_all), max(m["opaque_pixels"] for m in ma_all)
    b_px_min, b_px_max = min(m["opaque_pixels"] for m in mb_all), max(m["opaque_pixels"] for m in mb_all)

    P = []
    P.append('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
             '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
             '<title>精制矿物品贴图重画预览 · 6 件「像粉末」→ 精制矿块（2026-12-30）</title>\n'
             '<style>' + CSS + '</style>\n</head>\n<body>\n<div class="wrap">\n')

    # ── Header ────────────────────────────────────────────────────────────
    P.append('<header>\n<div class="eyebrow">机械动力：工法 · 美术预览 · 物品贴图</div>\n')
    P.append('<h1>精制矿物品贴图重画：6 件「像粉末」→ 精制矿块</h1>\n')
    P.append('<p class="sub">对应物品：精制镍矿、精制钨锰铁矿、精制钛铁矿、精制锰矿、精制钴矿、精制辉钼矿'
             '（<code>refined_nickel / refined_wolframite / refined_ilmenite / refined_manganese / '
             'refined_cobalt / refined_molybdenite</code>）· 2026-12-30</p>\n')
    P.append('<div class="banner"><b>预览 / 待确认，未实装。</b> 本页只展示重画候选与依据：'
             '<b>未改</b> <code>src/</code>、<b>未改</b> <code>工具/gen_ore_samples.py</code>、'
             '<b>未覆盖</b> <code>预览/矿石-资产/</code> 旧预览、<b>未运行</b>生成器、<b>未构建/部署</b>。'
             '确认后按「五、实装方案与影响」落地。</div>\n')
    nav_items = [("summary", "结论速览"), ("root-cause", "一、根因"), ("current", "二、当前 6 件"),
                 ("candidates", "三、重画候选"), ("related", "四、同类提醒"), ("plan", "五、实装方案"),
                 ("decide", "六、待拍板"), ("files", "文件与自检")]
    P.append('<nav class="anchors">' + "".join('<a href="#%s">%s</a>' % (a, esc(t)) for a, t in nav_items) + '</nav>\n')
    P.append('</header>\n')

    # ── 结论速览 ─────────────────────────────────────────────────────────
    P.append('<h2 id="summary">结论速览</h2>\n<div class="stats">\n')
    stats = [
        ("6 / 6", "件点名矿全部有主推 A（另各 1 张备选 B）"),
        ("%d–%d → %d–%d" % (cur_px_min, cur_px_max, a_px_min, a_px_max), "不透明像素：现状 → 主推 A"),
        ("4 → 5–8", "色数：现状 → 主推 A"),
        ("0 / 0", "近白 / 孤立像素（12 张主候选全部）"),
        ("2 件待拍板", "锡石、方铅矿同属旧碎粒模板"),
        ("4 件不动", "粉状设计：萤石 / 黄铁矿 / 硼砂 / 磷灰石"),
    ]
    for n, l in stats:
        P.append('<div class="stat"><div class="n">%s</div><div class="l">%s</div></div>\n' % (esc(n), esc(l)))
    P.append('</div>\n')
    P.append('<div class="card"><p style="margin:0"><b>一分钟看懂根因：</b>不是材质或颜色写错，而是<strong>形状逻辑</strong>——'
             '<code>make_refined_chunk</code> 在 4 个固定锚点各画一个 2×3~4×2 的小色块（仅 4 色、无暗轮廓、四块互不相连）。'
             '16×16 下眼睛看到的是 4 撮细小碎屑，正是粉状图标的读感。重画候选把 6 件改成整块精矿：'
             '主块宽 10–13 px，1px 暗轮廓 + 成片亮面/暗面 + 每矿独立的强调色高光带/脉带/层理。'
             '全部候选 16×16 RGBA、alpha 仅 0/255、近白 0、孤立像素 0。</p></div>\n')
    P.append('<figure style="margin:12px 0 10px"><img src="' + uri["sheet"] + '" alt="当前 vs 主推 A vs 备选 B 总览（16× 放大）" '
             'style="width:100%;height:auto;border:1px solid var(--line);border-radius:10px;background:#f4f2ed">'
             '<figcaption class="tiny" style="margin-top:6px">总览图 <code>contact_sheet.png</code>（同一张也单独保存在本目录）：'
             '左列当前旧碎粒模板，中列主推 A，右列备选 B，最右为真尺寸 1×–4× 与物品栏槽位模拟。</figcaption></figure>\n')

    # ── 一、根因 ─────────────────────────────────────────────────────────
    P.append('<h2 id="root-cause">一、为什么这 6 件看起来像粉末？</h2>\n')
    P.append('<div class="card"><div class="two"><div>\n')
    P.append('<h3>生成器形状逻辑（<code>工具/gen_ore_samples.py</code> · 30-B2 精制矿段 L1353–1481）</h3>\n')
    P.append('<ul class="listtight">'
             '<li><b>12 件分两路</b>：<code>REFINED_POWDER</code> 4 件（萤石 / 黄铁矿 / 硼砂 / 磷灰石）'
             '<b>设计上就是粉</b>，走 <code>make_refined_powder</code>（2026-12-30 已改用原版红石粉 88px 轮廓模板重着色）；'
             '其余 <b>8 件</b>——用户点名的 6 件 + <code>refined_cassiterite</code> 锡石 + <code>refined_galena</code> 方铅矿——'
             '走 <code>make_refined_chunk</code>，本意是「棱角块状」。</li>'
             '<li><b>4 个固定锚点</b>：<code>_REFINED_ANCHORS = ((1,2),(9,2),(4,9),(11,8))</code>，每个锚点按 seed 抖动 0~1px；'
             '每件从 6 个 <code>_REFINED_FACETS</code> 模板里取 4 个形状轮流画。</li>'
             '<li><b>每粒只有 6–9 像素</b>：模板尺寸 2×3 / 3×3 / 4×2；每件总不透明像素仅 29–33 / 256（11.3–12.9%），'
             '4 色，4 个互不相连的 8 邻连通块。</li>'
             '<li><b>没有暗轮廓</b>：色阶只用 <code>REFINED_PAL</code> 第 2–5 阶（中间调→高光），最深两阶（0/1）从不上场；'
             '小块边缘直接接透明。</li>'
             '<li><b>没有「面」</b>：每个小方格只有 2–3 行横条明暗；没有整块受光面、没有成片高光/转折面，'
             '「棱角」在 16×16 下融成 3×3 色块。</li></ul>\n')
    P.append('</div><div>\n')
    P.append('<h3>视觉读感：四个「像粉」的原因</h3>\n')
    P.append('<ul class="listtight">'
             '<li><b>太小</b>：单粒 2×3~4×2 px（面积 6–9 像素），只占画布宽度的 1/8~1/4；16×16 物品栏里是 4 个针尖大的点。</li>'
             '<li><b>太散</b>：4 个锚点两两间隔 4–6 px 透明，轮廓互不相连——「几撮」而非「一块」。</li>'
             '<li><b>没轮廓</b>：4 个色阶都是中间调，没有深色暗边把矿块「框」出来，缩小后直接糊成颗粒。</li>'
             '<li><b>没体量</b>：没有大亮面 + 大暗面的转折，也没有成片高光；「碎屑/颗粒堆」的观感与 4 件真·粉状'
             '（红石粉轮廓：一整堆 88 px 粉体）撞车 → 被读成粉末。</li></ul>\n')
    P.append('<p class="tiny" style="margin-top:8px">结论：这 8 件需要的是<b>整块化</b>（放大主块、合并成 2 块以内、'
             '补暗轮廓与大面积明暗），而不是换色或加噪点。</p>\n')
    P.append('</div></div>\n')
    P.append('<details><summary>查看当前 <code>make_refined_chunk</code> 原代码（只读摘录，L1447–1459）与形状要点</summary>'
             '<pre><code>' + esc(CODE_SNIPPET) + '</code></pre></details>\n</div>\n')

    # 现状读数表
    P.append('<div class="card"><h3>现状读数（只读实测 6 件；src 与 预览/矿石-资产/item 逐字节一致）</h3>\n')
    P.append('<table class="tbl"><thead><tr><th>物品</th><th>id</th><th style="text-align:right">不透明/256</th>'
             '<th style="text-align:right">覆盖率</th><th style="text-align:right">色数</th>'
             '<th style="text-align:right">分散碎粒</th><th>暗轮廓</th><th style="text-align:right">近白</th>'
             '<th style="text-align:right">iso</th><th>读感</th></tr></thead><tbody>\n')
    for iid in ids:
        c = current[iid]
        m = c["metrics"]
        P.append('<tr><td>%s</td><td><code>%s</code></td><td class="num">%d</td><td class="num">%.1f%%</td>'
                 '<td class="num">%d</td><td class="num">%d 个</td><td>无</td><td class="num">%d</td>'
                 '<td class="num">%.2f</td><td>4 撮碎屑 / 像粉</td></tr>\n'
                 % (esc(c["item"]["zh"]), iid, m["opaque_pixels"], m["coverage_pct"], m["unique_colors"],
                    m["component_count"], m["near_white"], m["iso_rate"]))
    P.append('</tbody></table>\n<p class="tiny">说明：现状 iso=0 并不代表好看——4 个小方块内部同色成对，所以孤立率是 0；'
             '问题在于体量（29–33 px）、分散（4 块）、无暗轮廓（只用中间 4 阶）。</p></div>\n')

    # ── 二、当前 6 件 ─────────────────────────────────────────────────────
    P.append('<h2 id="current">二、当前 6 件（16× 放大 / 8× 深底 / 8× 浅底 / 物品栏槽位与 1× 原尺寸）</h2>\n')
    P.append('<div class="banner red"><b>现状问题（读图前先看）：</b>每件 = 4 个锚点 × 一个 2×3~4×2 小方格；'
             '不透明 29–33 / 256、4 色、无暗轮廓、4 个分散碎块。在原尺寸 1× 下已经是四个小点，'
             '与「精制矿块」的预期不符，观感接近粉末/碎屑。</div>\n')
    for iid in ids:
        c = current[iid]
        item = c["item"]
        m = c["metrics"]
        key = "cur_" + iid
        P.append('<article class="card cur" id="cur-%s">\n' % iid)
        P.append('<div class="itemhead"><h3>%s<code>%s</code></h3>'
                 '<span class="badge curr">现状 · 旧碎粒模板</span>'
                 '<span class="hue" style="background:%s;color:%s;border-color:%s">%s</span>'
                 '<span class="tiny">%s · 2026-11-23 旧图</span></div>\n'
                 % (esc(item["zh"]), iid, item["hue_bg"], item["hue_fg"], item["hue_fg"], esc(item["hue"]),
                    esc(item["en"])))
        P.append('<div class="viewrow">\n')
        P.append('<div class="tilebox"><div class="viewcap">16× 放大 · 棋盘底（256px）</div>'
                 '<div class="checker big">' + _img(uri, key, "", "当前 " + iid + " 16×") + '</div></div>\n')
        P.append('<div class="tilebox"><div class="viewcap">8× 放大 · 深底（128px）</div>'
                 '<div class="panel dark">' + _img(uri, key, "px8", "当前 " + iid + " 8× 深底") + '</div></div>\n')
        P.append('<div class="tilebox"><div class="viewcap">8× 放大 · 浅底（128px）</div>'
                 '<div class="panel light">' + _img(uri, key, "px8", "当前 " + iid + " 8× 浅底") + '</div></div>\n')
        P.append('<div class="tilebox"><div class="viewcap">物品栏槽位模拟（GUI 2×）+ 堆叠数 64</div>'
                 '<div class="slotline">' + _slot(uri, key, "当前 " + iid + " 槽位") +
                 '<span class="tiny">槽位 38px · 图标 32px（2× 示意）<br>右下角堆叠数 64</span></div>'
                 '<div class="tiny" style="margin-top:8px">原尺寸 1×（16×16）：'
                 + _img(uri, key, "px1", "当前 " + iid + " 1×") + '</div></div>\n')
        P.append('</div>\n')
        P.append('<div class="metaline">不透明 %d/256（%.1f%%）· 色数 %d · 不透明掩码 %d 块（%s px）· '
                 '暗轮廓 无 · 近白 %d · iso %.4f</div>\n'
                 % (m["opaque_pixels"], m["coverage_pct"], m["unique_colors"], m["component_count"],
                    "+".join(str(x) for x in m["components_8conn"]), m["near_white"], m["iso_rate"]))
        P.append('<div class="subhead" style="margin-top:8px">当前实际用色（由 PNG 读取，暗 → 亮）</div>\n')
        P.append(_palette_current(m) + "\n")
        P.append('<p class="problem">' + esc(_cur_problem(m)) + '</p>\n')
        P.append('</article>\n')

    # ── 三、重画候选 ──────────────────────────────────────────────────────
    P.append('<h2 id="candidates">三、重画候选：主推 A（精矿块 + 伴粒）与备选 B（整块 / 层理）</h2>\n')
    P.append('<div class="card"><div class="two"><div>'
             '<h3>主推 A · 精矿块 + 伴粒</h3><p style="margin:4px 0 0">'
             '主块（10–13 px 宽）+ 一颗 5–6 px 的伴粒，前后叠压成 1 个相连轮廓；1px 暗轮廓，大片亮面 + 暗面 + 深色底边，'
             '再加每矿独立的强调色：镍=青绿高光带，钨锰铁=琥珀高光带，钛铁=冰灰高光带，锰=哑光低彩度，钴=斜向玫瑰脉带，'
             '辉钼矿=两层错位叠板 + 银蓝高光带。<b>6 件全部采用 A 作为默认主推。</b></p></div><div>'
             '<h3>备选 B · 整块 / 层理</h3><p style="margin:4px 0 0">'
             '去掉伴粒的整块晶面版（1 块），轮廓更简洁；钴保留缺口 + 玫瑰脉带，锰保持哑光，辉钼矿改为块内两条水平层理带。'
             '若您觉得「伴粒」仍有碎粒感，或更想要单个规整矿块，可选 B（可整体或逐件混搭）。</p></div></div>'
             '<ul class="listtight" style="margin-top:10px">'
             '<li><b>共同约束</b>：16×16 RGBA；alpha 仅 0/255；四角透明；项目口径近白 0（通道 ≥240 也为 0）；孤立像素 iso 0；'
             '色数 5–8（现状 4）；最亮通道 ≤236；不照抄 <code>refined_pyrite</code> 的红石粉轮廓；不与现有 51 张物品图标（<code>预览/矿石-资产/item</code> 全部 PNG）像素 md5 重复。</li>'
             '<li><b>风格协调</b>：沿用 2026-12-30 金属类物品预览的「暗描边 + 平涂亮面 + 1px 硬分面」语言（同款深色轮廓、平涂亮面、'
             '强调亮点），颜色与各矿现有色系 / 金属粒同族（镍灰绿、钨锰铁深棕、钛铁冷钢灰、锰暗灰褐、钴玫瑰灰、辉钼矿蓝灰）。</li>'
             '<li><b>文件</b>：每件 2 张 16×16 原图在 <code>candidates/refined_&lt;矿&gt;_A.png</code>（主推）与 '
             '<code>_B.png</code>（备选）；总览见 <code>contact_sheet.png</code>。</li></ul></div>\n')
    for iid in ids:
        item = candidates[iid]["item"]
        cur = current[iid]
        mc = cur["metrics"]
        A = candidates[iid]["A"]
        B = candidates[iid]["B"]
        ma, mb = A["metrics"], B["metrics"]
        P.append('<article class="card cand" id="cand-%s">\n' % iid)
        P.append('<div class="itemhead"><h3>%s<code>%s</code></h3>'
                 '<span class="badge a">主推 A · 精矿块 + 伴粒</span><span class="badge b">备选 B · 整块 / 层理</span>'
                 '<span class="hue" style="background:%s;color:%s;border-color:%s">%s</span>'
                 '<span class="tiny">%s</span></div>\n'
                 % (esc(item["zh"]), iid, item["hue_bg"], item["hue_fg"], item["hue_fg"], esc(item["hue"]),
                    esc(item["tag"])))
        P.append('<div class="compare3">\n')
        # 当前列
        P.append('<div class="col cur"><div class="colhead">当前 · 旧碎粒模板</div>'
                 '<div class="checker big">' + _img(uri, "cur_" + iid, "", "当前 " + iid + " 16×") + '</div>'
                 '<div class="subviews"><div><div class="tiny">8×</div><div class="checker small">'
                 + _img(uri, "cur_" + iid, "", "当前 " + iid + " 8×") + '</div></div>'
                 '<div class="rightstack">' + _strips(uri, "cur_" + iid, "当前 " + iid)
                 + '<div class="slotline">' + _slot(uri, "cur_" + iid, "当前 " + iid + " 槽位")
                 + '<span class="tiny">槽位 64</span></div></div></div>'
                 '<p class="problem" style="margin-top:8px">不透明 %d/256 · %d 色 · %d 个分散碎粒（%s px）· 无暗轮廓</p></div>\n'
                 % (mc["opaque_pixels"], mc["unique_colors"], mc["component_count"],
                    "+".join(str(x) for x in mc["components_8conn"])))
        # A / B 列
        for style, keyprefix, cls, colhead, ent, m, feature in (
                ("A", "A_", "a", "主推 A · 精矿块 + 伴粒", A, ma, item["feature_A"]),
                ("B", "B_", "b", "备选 B · 整块 / 层理", B, mb, item["feature_B"])):
            key = keyprefix + iid
            P.append('<div class="col %s"><div class="colhead">%s</div>'
                     '<div class="checker big">' % (cls, esc(colhead))
                     + _img(uri, key, "", style + " " + iid + " 16×") + '</div>'
                     '<div class="subviews"><div><div class="tiny">8×</div><div class="checker small s8">'
                     + _img(uri, key, "", style + " " + iid + " 8×") + '</div></div>'
                     '<div class="rightstack">' + _strips(uri, key, style + " " + iid)
                     + '<div class="slotline">' + _slot(uri, key, style + " " + iid + " 槽位")
                     + '<span class="tiny">槽位 64</span></div></div></div>'
                     '<p class="tiny" style="margin:8px 0 0">%s</p></div>\n' % esc(feature))
        P.append('</div>\n')
        P.append('<div class="details2"><div><div class="subhead">8 阶色板（暗 → 亮；标注 A / B 用量）</div>'
                 + _palette_candidate(iid, ma, mb) + '</div>'
                 '<div><div class="subhead">指标对照（项目同口径）</div>' + _metric_table(mc, ma, mb) + '</div></div>\n')
        P.append('<ul class="why"><li><b>A 主推：</b>%s</li><li><b>B 备选：</b>%s</li>'
                 '<li><b>交付文件：</b><code>%s</code>（%d B，md5 <code>%s…</code>） · <code>%s</code>（%d B，md5 <code>%s…</code>）</li></ul>\n'
                 % (esc(item["why_A"]), esc(item["why_B"]), esc(A["file"]), A["bytes"], A["md5"][:10],
                    esc(B["file"]), B["bytes"], B["md5"][:10]))
        P.append('</article>\n')

    # ── 四、同类提醒 ──────────────────────────────────────────────────────
    P.append('<h2 id="related">四、同类提醒：4 件粉状保持不动，另 2 件同一旧模板待拍板</h2>\n')
    P.append('<div class="card"><h3>4 件粉状设计（保持不动；本次不改）</h3>'
             '<p class="tiny" style="margin:4px 0 10px">这 4 件本意就是粉：<code>make_refined_powder</code> 直接用原版红石粉 88px 轮廓模板重新着色，'
             '2026-12-30 已更新（不透明 88 px、6 色）。它们不属于「像粉末」的 bug；请保留。</p><div class="minigrid">\n')
    for iid in powder.keys():
        p = powder[iid]
        m = p["metrics"]
        P.append('<div class="minicell"><div class="checker small s8">' + _img(uri, "pow_" + iid, "", p["zh"] + " 8×")
                 + '</div><b>%s</b><div class="tiny"><code>%s</code><br>粉状设计 · %d px · %d 色<br>红石粉轮廓 · 12/30 更新</div></div>\n'
                 % (esc(p["zh"]), iid, m["opaque_pixels"], m["unique_colors"]))
    P.append('</div></div>\n')

    P.append('<div class="card" style="border-left:4px solid var(--hold)"><div class="itemhead">'
             '<h3>另 2 件同一旧碎粒模板（默认候选不含；待拍板是否一起改）</h3>'
             '<span class="badge warn">待拍板 · 未纳入默认候选</span></div>\n')
    P.append('<p class="tiny" style="margin:2px 0 10px"><code>refined_cassiterite</code>（精制锡石，棕褐）与 '
             '<code>refined_galena</code>（精制方铅矿，蓝灰）与点名 6 件共用同一个 <code>make_refined_chunk</code> 旧碎粒模板，'
             '建议一起改；因为用户只点名 6 件，默认候选与 <code>candidates/</code> <b>不含</b>它们。'
             '下面给的是 <b>A 风格待拍板示意</b>（<code>pending_optional/</code>，非默认候选）。若拍板一起改，预期变动 <b>19 个文件</b>'
             '（8 src 贴图 + 8 预览 item + <code>ore-refined-12x8.png</code> + <code>report.md</code> + <code>manifest.json</code>）。</p>\n')
    P.append('<div class="compare2">\n')
    for iid in optional.keys():
        o = optional[iid]["item"]
        oc = optional[iid]["current"]
        sm = optional[iid]["sample_A"]
        cm, mm = oc["metrics"], sm["metrics"]
        P.append('<div class="col cur"><div class="colhead">%s <code>%s</code> · %s · 当前（旧碎粒模板）</div>'
                 '<div class="subviews"><div><div class="checker big">' % (esc(o["zh"]), iid, esc(o["hue"]))
                 + _img(uri, "cur_opt_" + iid, "", o["zh"] + " 当前 16×") + '</div></div>'
                 '<div class="rightstack"><div><div class="tiny">8×</div><div class="checker small s8">'
                 + _img(uri, "cur_opt_" + iid, "", o["zh"] + " 当前 8×") + '</div></div>'
                 + _strips(uri, "cur_opt_" + iid, o["zh"] + " 当前")
                 + '<div class="slotline">' + _slot(uri, "cur_opt_" + iid, o["zh"] + " 当前槽位")
                 + '<span class="tiny">槽位 64</span></div></div></div>'
                 '<p class="problem" style="margin-top:8px">不透明 %d/256 · %d 色 · %d 个分散碎粒 · 无暗轮廓</p></div>\n'
                 % (cm["opaque_pixels"], cm["unique_colors"], cm["component_count"]))
        P.append('<div class="col a"><div class="colhead">%s <code>%s</code> · 待拍板示意 A（非默认候选）</div>'
                 '<div class="subviews"><div><div class="checker big">' % (esc(o["zh"]), iid)
                 + _img(uri, "opt_" + iid, "", o["zh"] + " 待拍板示意 16×") + '</div></div>'
                 '<div class="rightstack"><div><div class="tiny">8×</div><div class="checker small s8">'
                 + _img(uri, "opt_" + iid, "", o["zh"] + " 待拍板示意 8×") + '</div></div>'
                 + _strips(uri, "opt_" + iid, o["zh"] + " 待拍板示意")
                 + '<div class="slotline">' + _slot(uri, "opt_" + iid, o["zh"] + " 示意槽位")
                 + '<span class="tiny">槽位 64</span></div></div></div>'
                 '<p class="tiny" style="margin:8px 0 0">%s</p>'
                 '<p class="tiny">示意读数：不透明 %d/256（%.1f%%）· %d 色 · 近白 %d · iso %.4f · 最亮通道 %d · 文件 <code>%s</code></p></div>\n'
                 % (esc(o["feature_A"]), mm["opaque_pixels"], mm["coverage_pct"], mm["unique_colors"],
                    mm["near_white"], mm["iso_rate"], mm["max_channel"], esc(sm["file"])))
    P.append('</div>\n')
    P.append('<p class="tiny" style="margin-top:8px">补充：<code>refined_spodumene</code>（精制锂辉石）不在 <code>REFINED_ORDER</code> 这 12 件内，'
             '由电池材料生成器 <code>gen_battery_materials_assets.py</code> 单独管理，本方案不涉及；'
             '<code>refined_pyrite</code> 属于 4 件粉状设计（红石粉轮廓），不在重画范围。</p></div>\n')

    # ── 五、实装方案与影响 ────────────────────────────────────────────────
    P.append('<h2 id="plan">五、实装方案与影响（确认后才执行；本页未实装）</h2>\n')
    P.append('<div class="card"><h3>实装步骤</h3><ol class="listtight">'
             '<li><b>冻结基线</b>：实装前重新记录 <code>工具/gen_ore_samples.py</code>、12 张 <code>refined_*.png</code>、'
             '<code>refined_*.json</code> 与 <code>预览/矿石-资产/</code> 的 md5（本目录 <code>baseline_md5.json</code> 是本次预览前快照，122 个受保护文件）；'
             '先确认没有并发会话改同一生成器/贴图，避免覆盖。</li>'
             '<li><b>只改 <code>工具/gen_ore_samples.py</code></b>：按拍板结果（全部 A/B 或逐件；是否含锡石/方铅矿）'
             '把选中的 8 阶色板与像素布局并入精制矿段（可直接取本目录 <code>art_define.py</code> 的 <code>PALETTES / A_RUNS / B_RUNS / OPTIONAL_RUNS</code> + '
             '<code>make_candidate</code>），<code>REFINED_BUILDERS</code> 让点名块状件改调新绘制函数；'
             '<code>REFINED_POWDER</code> 4 件与 <code>make_refined_powder</code> 保持不动；旧的 <code>make_refined_chunk</code> 在确认不再被调用后可删或留作历史。</li>'
             '<li><b>先校验后落盘</b>：12 件全部按 <code>validate_refined_items</code> 口径检查（16×16、近白 0、iso ≤ 0.0664、色数 ≥4；'
             '生成器自身还会检查其管理的 41 件物品图标间 md5 不重复；本预览另外与 <code>预览/矿石-资产/item</code> 现有 51 张全部像素 md5 比对，无重复）；'
             '本候选 iso 均为 0、色数 5–8，校验可直接沿用，不需放宽阈值。</li>'
             '<li><b>运行 <code>python 工具/gen_ore_samples.py</code></b>：它同时写 <code>预览/矿石-资产/</code>（80 个清单内文件 + manifest）与 '
             '75 个 src 文件（14 张方块贴图、41 张物品贴图、14 个 item 模型 = 12 精制矿 + 2 稀土、6 个稀土方块/掉落 JSON = 2 blockstate + 2 方块模型 + 2 掉落表）。'
             '所有写入走 <code>_write_bytes_if_changed</code>：<b>只改 6 件</b>时预期仅 15 个文件变化（6 src + 6 预览 item + '
             '<code>ore-refined-12x8.png</code> + <code>report.md</code> + <code>manifest.json</code>）；'
             '<b>一起改 8 件</b>时预期 19 个。其余文件必须逐字节不变（含 4 件粉状精制矿、29 件 O1 产物、14 张方块贴图、12 个精制矿模型 JSON、其它旧证据图）。</li>'
             '<li><b>幂等复跑</b>：同命令再跑一次，应打印「幂等：与上次 manifest 的 155 个 md5 逐字节一致」，且无文件变化；'
             '再用 md5 快照对比确认「仅预期文件变化」，<code>git status --short</code> 只出现预期路径（不 add/commit，除非另行授权）。</li>'
             '<li><b>构建自证</b>：按项目规程运行 <code>bash 工具/构建并自证.sh</code>（离线 clean build + selftest 0 失败）；'
             '本预览阶段未运行生成器/构建/部署，不能把预览说成已实机。</li></ol>\n')
    P.append('<h4>写盘范围与预期变化</h4>\n<table class="tbl"><thead><tr><th>写口</th><th>内容</th>'
             '<th>只改 6 件</th><th>一起改 8 件</th></tr></thead><tbody>'
             '<tr><td><code>src/.../textures/item/refined_*.png</code></td><td>12 张精制矿物品贴图</td>'
             '<td>6 张变化（剩余 6 张不变，含 4 张粉状）</td><td>8 张变化（4 张粉状不变）</td></tr>'
             '<tr><td><code>src/.../models/item/refined_*.json</code></td><td>12 个 item/generated 模型</td>'
             '<td>0 变化（内容相同，跳过）</td><td>0 变化</td></tr>'
             '<tr><td>其它 src：14 张方块贴图、29 张 O1 物品贴图、2 个稀土物品模型、2 个 blockstate、2 个方块模型、2 个掉落表</td>'
             '<td>共 51 个 src 文件，同由生成器写</td><td>0 变化</td><td>0 变化</td></tr>'
             '<tr><td><code>预览/矿石-资产/item/refined_*.png</code></td><td>12 张精制矿预览图（与 src 逐字节相同）</td>'
             '<td>6 张变化</td><td>8 张变化</td></tr>'
             '<tr><td><code>预览/矿石-资产/ore-refined-12x8.png</code></td><td>12 件 8× 并排证据图</td>'
             '<td>变化</td><td>变化</td></tr>'
             '<tr><td><code>预览/矿石-资产/report.md</code>、<code>manifest.json</code></td><td>报告（含精制矿表）与 md5 清单</td>'
             '<td>各 1 个变化</td><td>各 1 个变化</td></tr>'
             '<tr><td>其它 <code>预览/矿石-资产/</code> 文件（A/B 历史块 12、C 块 14、29 件产物图标、其它证据图等）</td>'
             '<td>由生成器同源重绘预览（<code>_write_bytes_if_changed</code>）</td><td>0 变化</td><td>0 变化</td></tr>'
             '<tr><td><b>合计预期变化</b></td><td>—</td><td><b>15 个文件</b></td><td><b>19 个文件</b></td></tr>'
             '</tbody></table>\n')
    P.append('<p class="tiny" style="margin-top:8px">旧 manifest 共 155 条：预览 80 条（41 item + 39 其它，含 report.md）+ src 75 条'
             '（14 block 贴图 + 41 item 贴图 + 14 item 模型 = 12 精制矿 + 2 稀土 + 6 个稀土方块/掉落 JSON）。'
             '写盘清单来自只读核对生成器源码 L2287–2376 与旧 manifest。</p>\n')
    P.append('<h4>自测（selftest）与其它生成器只读确认</h4><ul class="listtight">'
             '<li><code>UnitOperationsSelfTest.java</code> L13630–13631 只断言「12 张精制矿图标齐全（texCount == 12）」'
             '与「12 个精制矿 item 模型齐全（modelCount == 12）」——<b>没有</b>对精制矿 PNG 像素/哈希/预览证据图的断言。'
             '本方案不改数量、模型、注册、配方与计数 → 无需改 selftest。</li>'
             '<li><code>工具/</code> 只读 grep：<code>refined_*.png</code> 这 12 个 id 仅 <code>gen_ore_samples.py</code> 写入；'
             '无 <code>check_*.py</code> 断言精制矿像素或旧证据图。<code>refined_spodumene</code> 归 <code>gen_battery_materials_assets.py</code>，不在此列。</li>'
             '<li>本次已核对 6 件现状：<code>src</code> 与 <code>预览/矿石-资产/item</code> 逐字节一致，旧 manifest 中 12 件精制矿 md5 与磁盘一致'
             '（<code>%s</code>）。</li>'
             '<li><b>仍需注意</b>：新图最亮通道最大 236（辉钼矿）、近白 0、iso 0、色数 5–8、像素 md5 与现有 51 张物品图标无重复——已在本页脚本自检；'
             '实装后仍以生成器自身校验 + 构建自证为准。</li></ul>\n'
             % ("全部一致" if data["manifest_ok"] else "存在不一致，需先查")) 
    P.append('<h4>现状基线 md5（实装前只读记录）</h4>\n<table class="tbl"><thead><tr><th>物品</th><th>id</th>'
             '<th>src md5</th><th>字节</th><th>mtime</th></tr></thead><tbody>\n')
    for iid in ids:
        c = current[iid]
        P.append('<tr><td>%s</td><td><code>%s</code></td><td class="mono">%s</td><td class="num">%d</td><td>%s</td></tr>\n'
                 % (esc(c["item"]["zh"]), iid, c["md5"], c["bytes"], c["mtime"]))
    P.append('</tbody></table>\n')
    P.append('<p class="tiny">生成器 <code>gen_ore_samples.py</code> md5：<code>%s</code>。'
             '这 6 张 2026-11-23 旧图与 4 张 2026-12-30 粉状图、<code>refined_spodumene</code> 分属不同批次，实装时不要混改。</p></div>\n'
             % data["gen_md5"])

    # ── 六、待拍板 ────────────────────────────────────────────────────────
    P.append('<h2 id="decide">六、待拍板（请直接回复选项）</h2>\n')
    P.append('<div class="card"><ol class="listtight decide">'
             '<li><b>6 件主推风格</b>：默认全部 <b>A</b>（主块 + 伴粒）；也可以全部 <b>B</b>（整块），或逐件混搭（如「镍 B，其余 A」）。'
             '请点名；若没有特别偏好，建议先按 6 件全 A 实装看效果，单件不满再换 B。</li>'
             '<li><b>是否一起改另 2 件</b>：<code>refined_cassiterite</code>（精制锡石，棕褐）与 <code>refined_galena</code>（精制方铅矿，蓝灰）'
             '同属旧碎粒模板，建议一起改；本页只在 <code>pending_optional/</code> 给了 A 风格示意，默认<b>不动</b>。请回复「一起改 8 件」或「只改 6 件」。</li>'
             '<li><b>4 件粉状</b>：<code>refined_fluorite / refined_pyrite / refined_borax / refined_apatite</code> 保持红石粉轮廓（12/30 更新）？'
             '默认保持不动。</li>'
             '<li><b>色板微调</b>：本页色板已按「镍灰绿、钨锰铁深棕、钛铁冷钢灰、锰暗灰褐、钴玫瑰灰、辉钼矿蓝灰」配好；'
             '如需更亮/更暗/更偏某色（例如钴更灰一点、辉钼矿更蓝一点、锰更黑一点），可先实装此版再按件微调，也可现在指定。</li>'
             '<li><b>实装范围与验证</b>：确认只替换贴图（模型/注册/配方/计数不变），并保留本次预览目录；'
             '实装时按「五」执行 md5 基线 → 改生成器 → 重跑 → 仅预期文件变化 → 幂等复跑 → <code>bash 工具/构建并自证.sh</code>。</li>'
             '</ol><p class="tiny" style="margin-top:8px">示例回复：「按主推 A 实装 6 件」「8 件一起改，全部 A」「只改 6 件，镍和钛铁用 B，其余 A」。</p></div>\n')

    # ── 文件与自检 ────────────────────────────────────────────────────────
    P.append('<h2 id="files">文件与自检</h2>\n<div class="card">')
    P.append('<ul class="listtight">'
             '<li><code>index.html</code>：本页（单文件离线：所有图片以 data URI 内嵌，无外链/无脚本/无外部字体）。</li>'
             '<li><code>candidates/</code>：12 张 16×16 RGBA 候选（6 件 × A 主推 + B 备选）。</li>'
             '<li><code>pending_optional/</code>：锡石、方铅矿的当前图与 A 风格待拍板示意（各 2 张，非默认候选）。</li>'
             '<li><code>current/</code>：当前 6 件原图拷贝（与 <code>预览/矿石-资产/item</code> 逐字节一致）。</li>'
             '<li><code>contact_sheet.png</code>：当前 vs A vs B 总览（16× 放大 = 每格 256px，含真尺寸 1×–4× 与槽位）。</li>'
             '<li><code>design.md</code> / <code>report.json</code>：设计说明、指标与机器可读报告；'
             '<code>build_preview.py / art_define.py / sheet_build.py / docs_build.py / selfcheck.py</code>：预览目录内的独立脚本；'
             '<code>baseline_md5.json</code>：预览前 122 个受保护文件的 md5 快照。</li></ul>')
    P.append('<p class="tiny">自检摘要：候选自检 <b>%s</b>；不透明/色数见各件；'
             '主 6 件 12 张候选 + 2 张示意全部 16×16、alpha 仅 0/255、四角透明、近白 0、通道 ≥240 为 0、iso 0、色数 5–8、最亮通道 ≤236；'
             '与现有 51 张物品图标（<code>预览/矿石-资产/item</code> 全部 PNG，像素 md5）无重复；src 与旧预览一致：%s；旧 manifest 与磁盘一致：%s。'
             'HTML 自检由 <code>selfcheck.py</code> 复核（外链 0、脚本 0、内嵌 PNG 数 ≥ 20）。</p>' % (
                 "通过" if checks["all_candidates_ok"] else "失败",
                 "是" if checks["src_equals_old_preview_for_current_6"] else "否",
                 "是" if data["manifest_ok"] else "否"))
    P.append('</div>\n')

    P.append('<footer class="foot"><p><b>机械动力：工法 · 精制矿物品贴图重画预览</b>（%s 生成）· '
             '状态：预览 / 待确认，未实装 · 新目录仅 <code>预览/精制矿物品贴图-20261230/</code>。'
             '本页不自动打开浏览器、不写 memory、不 commit；确认后另行实装。</p></footer>\n' % data["generated_at"])
    P.append('</div>\n</body>\n</html>\n')

    text = "".join(P)
    low = text.lower()
    # 离线硬自检：无外链、无脚本、无外部资源
    for bad_tok in ("http://", "https://", "<link", "<script", "@import", "url(", "src=\"//", "href=\"//"):
        assert bad_tok not in low, "HTML 出现外部资源标记：%r" % bad_tok
    n_embed = text.count("data:image/png;base64,")
    assert n_embed >= 30, "内嵌 PNG 数量异常：%d" % n_embed
    return text


def build_design_md(data):
    current = data["current"]
    candidates = data["candidates"]
    optional = data["optional"]
    powder = data["powder"]
    checks = data["checks"]
    ids = list(candidates.keys())
    L = []
    L.append("# 精制矿物品贴图重画 · 预览设计说明（2026-12-30）")
    L.append("")
    L.append("> **状态：预览 / 待确认，未实装。** 本目录只做贴图方案预览：未改 `src/`、未改 `工具/gen_ore_samples.py`、"
             "未覆盖 `预览/矿石-资产/`、未运行生成器、未构建/部署、未 commit、未写 memory。")
    L.append("")
    L.append("对应 6 件：`refined_nickel`（精制镍矿）、`refined_wolframite`（精制钨锰铁矿）、`refined_ilmenite`（精制钛铁矿）、"
             "`refined_manganese`（精制锰矿）、`refined_cobalt`（精制钴矿）、`refined_molybdenite`（精制辉钼矿）。")
    L.append("")
    L.append("## 一、根因：为什么像粉末")
    L.append("")
    L.append("- **12 件分两路**：`REFINED_POWDER` 4 件（萤石/黄铁矿/硼砂/磷灰石）**设计上就是粉**，走 `make_refined_powder`（2026-12-30 已改用原版红石粉 88px 轮廓模板重着色）；其余 **8 件**（点名 6 件 + `refined_cassiterite` 锡石 + `refined_galena` 方铅矿）走 `make_refined_chunk`，本意是「棱角块状」。")
    L.append("- **生成器形状逻辑**（`工具/gen_ore_samples.py` L1415–1481）：4 个固定锚点 `_REFINED_ANCHORS = ((1,2),(9,2),(4,9),(11,8))`，每点按 seed 抖动 0~1px；每件从 6 个 `_REFINED_FACETS` 模板（2×3 / 3×3 / 4×2，**每粒仅 6–9 像素**）取 4 个画。只用 `REFINED_PAL` 第 2–5 阶（中间调→高光），**最深两阶不用（无暗轮廓）**。")
    L.append("- **实测现状（6 件，只读）**：不透明 **29–33 / 256**（11.3–12.9%）、**4 色**、**4 个互不相连的碎块**、近白 0、iso 0（4 个小方块内部同色成对）。")
    L.append("- **视觉读感**：① 太小（单粒 2×3~4×2，只占画布宽 1/8~1/4）；② 太散（锚点间 4–6px 透明，轮廓不连）；③ 没暗轮廓（4 色全是中间调，边缘直接接透明）；④ 没有大亮面/大暗面/成片高光，只有 2–3 行横条明暗 → 在 16×16 下是 4 撮小碎屑，与 4 件真·粉状（红石粉大粉堆 88 px）的颗粒观感撞车，于是被读成粉末。")
    L.append("- **结论**：需要「整块化」——放大主块、合并为 2 块以内、补 1px 暗轮廓与成片明暗/高光；不是加噪点或换色能解决。")
    L.append("")
    L.append("### 现状读数表（6 件）")
    L.append("")
    L.append("| 物品 | id | 不透明/256 | 覆盖率 | 色数 | 分散碎粒 | 暗轮廓 | 近白 | iso |")
    L.append("|---|---|---:|---:|---:|---:|---|---:|---:|")
    for iid in ids:
        c = current[iid]; m = c["metrics"]
        L.append("| %s | `%s` | %d | %.1f%% | %d | %d | 无 | %d | %.2f |" % (
            c["item"]["zh"], iid, m["opaque_pixels"], m["coverage_pct"], m["unique_colors"],
            m["component_count"], m["near_white"], m["iso_rate"]))
    L.append("")
    L.append("## 二、重画候选总览")
    L.append("")
    L.append("- **主推 A「精矿块 + 伴粒」**：主块 10–13 px 宽 + 5–6 px 伴粒，前后叠压；1px 暗轮廓 + 大片亮面 + 暗面 + 深色底边 + 每矿独立强调色。6 件全部有 A。")
    L.append("- **备选 B「整块 / 层理」**：去掉伴粒的整块晶面版（1 块）；钴保留缺口 + 玫瑰脉带，锰保持哑光，辉钼矿改为块内两条水平层理带。6 件全部有 B。")
    L.append("- **共同约束**：16×16 RGBA、alpha 仅 0/255、四角透明、近白 0、通道 ≥240 为 0、iso 0、色数 5–8、最亮通道 ≤236、不与现有 51 张物品图标（`预览/矿石-资产/item` 全部 PNG）像素 md5 重复、不照抄 `refined_pyrite` 红石粉轮廓。")
    L.append("- **文件**：`candidates/<id>_A.png`（主推）与 `candidates/<id>_B.png`（备选）。")
    L.append("")
    L.append("| 物品 | id | 色相/辨识特征 | 主推 A 像素 | A 色数 | A 文件 | 备选 B 像素 | B 色数 | B 文件 |")
    L.append("|---|---|---|---:|---:|---|---:|---:|---|")
    for iid in ids:
        it = candidates[iid]["item"]; ma = candidates[iid]["A"]["metrics"]; mb = candidates[iid]["B"]["metrics"]
        L.append("| %s | `%s` | %s；%s | %d | %d | `%s` | %d | %d | `%s` |" % (
            it["zh"], iid, it["hue"], it["tag"], ma["opaque_pixels"], ma["unique_colors"],
            candidates[iid]["A"]["file"], mb["opaque_pixels"], mb["unique_colors"], candidates[iid]["B"]["file"]))
    L.append("")
    L.append("## 三、逐件设计要点与色板")
    L.append("")
    for iid in ids:
        it = candidates[iid]["item"]
        ma = candidates[iid]["A"]["metrics"]; mb = candidates[iid]["B"]["metrics"]
        mc = current[iid]["metrics"]
        L.append("### %s · `%s`（%s）" % (it["zh"], iid, it["hue"]))
        L.append("")
        L.append("- **主推 A**：%s %s" % (it["feature_A"], it["why_A"]))
        L.append("- **备选 B**：%s %s" % (it["feature_B"], it["why_B"]))
        L.append("- **指标**：当前 %d px / %d 色 / %d 个碎块；主推 A %d px / %d 色 / 近白 %d / iso %.4f / 最亮通道 %d；备选 B %d px / %d 色 / 近白 %d / iso %.4f / 最亮通道 %d。"
                 % (mc["opaque_pixels"], mc["unique_colors"], mc["component_count"],
                    ma["opaque_pixels"], ma["unique_colors"], ma["near_white"], ma["iso_rate"], ma["max_channel"],
                    mb["opaque_pixels"], mb["unique_colors"], mb["near_white"], mb["iso_rate"], mb["max_channel"]))
        sw = []
        for tone, c in zip(AD.TONES, AD.PALETTES[iid]):
            sw.append("%s `%s` %s（A×%d / B×%d）" % (tone, AD.rgb_hex(c), AD.TONE_ROLE[tone],
                                                   ma["palette_usage"][tone], mb["palette_usage"][tone]))
        L.append("- **8 阶色板（暗 → 亮）**：" + "；".join(sw))
        L.append("")
    L.append("## 四、同类提醒")
    L.append("")
    L.append("### 4 件粉状（保持不动）")
    L.append("")
    L.append("| 物品 | id | 不透明/256 | 色数 | 口径 |")
    L.append("|---|---|---:|---:|---|")
    for iid in powder.keys():
        p = powder[iid]; m = p["metrics"]
        L.append("| %s | `%s` | %d | %d | 粉状设计，红石粉 88px 轮廓，2026-12-30 更新；本次不改 |" % (
            p["zh"], iid, m["opaque_pixels"], m["unique_colors"]))
    L.append("")
    L.append("### 另 2 件同一旧碎粒模板（待拍板，默认不动）")
    L.append("")
    L.append("`refined_cassiterite`（精制锡石，棕褐）与 `refined_galena`（精制方铅矿，蓝灰）与点名 6 件共用 `make_refined_chunk`。"
             "建议一起改；因用户只点名 6 件，默认候选不含它们。`pending_optional/` 给 A 风格待拍板示意（非默认候选）：")
    L.append("")
    L.append("| 物品 | id | 当前像素/色/碎块 | 待拍板示意 A 像素/色/近白/iso/最亮通道 | 示意 md5 |")
    L.append("|---|---|---|---|---|")
    for iid in optional.keys():
        it = optional[iid]["item"]; cm = optional[iid]["current"]["metrics"]; sm = optional[iid]["sample_A"]["metrics"]
        L.append("| %s | `%s` | %d / %d / %d | %d / %d / %d / %.4f / %d | `%s` |" % (
            it["zh"], iid, cm["opaque_pixels"], cm["unique_colors"], cm["component_count"],
            sm["opaque_pixels"], sm["unique_colors"], sm["near_white"], sm["iso_rate"], sm["max_channel"],
            optional[iid]["sample_A"]["md5"]))
    L.append("")
    L.append("补充：`refined_spodumene` 不在 `REFINED_ORDER` 12 件内（由 `gen_battery_materials_assets.py` 管理），本方案不涉及。")
    L.append("")
    L.append("## 五、实装方案与影响（确认后执行）")
    L.append("")
    L.append("1. **冻结基线**：实装前重取 `工具/gen_ore_samples.py`、`refined_*.png`、`refined_*.json`、`预览/矿石-资产/` 的 md5（本目录 `baseline_md5.json` 为本次预览前快照，122 个受保护文件）；确认无并发会话改同一生成器/贴图。")
    L.append("2. **只改 `工具/gen_ore_samples.py`**：并入拍板选中的色板与像素布局（可直接用本目录 `art_define.py` 的 `PALETTES / A_RUNS / B_RUNS / OPTIONAL_RUNS` 与 `make_candidate`），`REFINED_BUILDERS` 对点名块状件改调新函数；`REFINED_POWDER` 4 件与 `make_refined_powder` 不动；旧 `make_refined_chunk` 确认无调用后可删或留作历史。")
    L.append("3. **先校验**：`validate_refined_items` 口径（16×16、近白 0、iso ≤0.0664、色数 ≥4、物品图标 md5 不重复）可直接沿用；本候选 iso=0、色数 5–8。")
    L.append("4. **运行 `python 工具/gen_ore_samples.py`**：同时写 `预览/矿石-资产/`（80 个清单内文件 + manifest）与 75 个 src 文件（14 方块贴图 + 41 物品贴图 + 14 item 模型 = 12 精制矿 + 2 稀土 + 6 个稀土方块/掉落 JSON）；所有写入走 `_write_bytes_if_changed`。**只改 6 件预期变化 15 个文件**：6 张 src item PNG + 6 张预览 item PNG + `ore-refined-12x8.png` + `report.md` + `manifest.json`；**一起改 8 件预期 19 个文件**。其余文件（4 件粉状、29 件 O1 产物、14 张方块贴图、12 个精制矿模型 JSON、其它证据图等）必须逐字节不变。")
    L.append("5. **幂等复跑**：同命令再跑一次，应打印「幂等：与上次 manifest 的 155 个 md5 逐字节一致」；md5 快照对比「仅预期文件变化」；`git status --short` 只出现预期路径（不自动 add/commit）。")
    L.append("6. **构建自证**：实装段运行 `bash 工具/构建并自证.sh`（离线 clean build + selftest 0 失败）；本预览阶段未运行生成器/构建/部署。")
    L.append("")
    L.append("### 写盘范围")
    L.append("")
    L.append("- `src/.../textures/item/refined_*.png`：12 张精制矿物品贴图（6 或 8 张变化）。")
    L.append("- `src/.../models/item/refined_*.json`：12 个 `item/generated` 模型（内容不变，跳过）。")
    L.append("- 其它 src（生成器同时写，共 51 个）：14 张方块贴图（O1 12 + 稀土 2）、29 张 O1 物品贴图、2 个稀土物品模型、2 个 blockstate、2 个方块模型、2 个掉落表 → 0 变化。")
    L.append("- `预览/矿石-资产/`：`item/refined_*.png`（6 或 8 张变化）、`ore-refined-12x8.png`、`report.md`、`manifest.json` 变化；其它预览文件（A/B 块、C 块、29 件产物图标、其它证据图）0 变化。")
    L.append("- **不改**：物品模型/注册/配方/计数/lang/掉落/Java。")
    L.append("")
    L.append("### selftest 与其它脚本只读确认")
    L.append("")
    L.append("- `UnitOperationsSelfTest.java` L13630–13631 只断言「12 张精制矿图标齐全（texCount == 12）」与「12 个精制矿 item 模型齐全（modelCount == 12）」——无像素/哈希/预览断言 → 无需改 selftest。")
    L.append("- `工具/` 只读 grep：这 12 个 id 的 PNG 只由 `gen_ore_samples.py` 写入；无 `check_*.py` 断言精制矿像素或旧证据图；`refined_spodumene` 归电池材料生成器。")
    L.append("- 只读核对：6 件现状 src 与旧预览 item 逐字节一致，旧 manifest 中精制矿 md5 一致：%s。" % ("全部一致" if data["manifest_ok"] else "有不一致，需先查"))
    L.append("- 生成器当前 md5：`%s`。" % data["gen_md5"])
    L.append("")
    L.append("### 现状基线 md5（6 件）")
    L.append("")
    L.append("| 物品 | id | src md5 | 字节 | mtime |")
    L.append("|---|---|---|---:|---|")
    for iid in ids:
        c = current[iid]
        L.append("| %s | `%s` | `%s` | %d | %s |" % (c["item"]["zh"], iid, c["md5"], c["bytes"], c["mtime"]))
    L.append("")
    L.append("## 六、待拍板")
    L.append("")
    L.append("1. **6 件主推风格**：默认全部 A（主块+伴粒）；也可全部 B（整块）或逐件混搭。")
    L.append("2. **是否一起改另 2 件**：`refined_cassiterite`、`refined_galena` 同属旧碎粒模板，建议一起改；默认不动，仅 `pending_optional/` 给 A 风格示意。")
    L.append("3. **4 件粉状**（`refined_fluorite/pyrite/borax/apatite`）保持现状（红石粉轮廓）？默认保持。")
    L.append("4. **色板微调**：如需某件更亮/更暗/更偏某色，可先实装此版再按件微调，也可现在指定。")
    L.append("5. **实装范围与验证**：确认后只改贴图链并按「五」流程实装 + 构建自证。")
    L.append("")
    L.append("## 七、自检结果")
    L.append("")
    L.append("- 主 6 件 12 张候选 + 2 张待拍板示意：全部 16×16 RGBA、alpha 仅 0/255、四角透明、近白 0、通道 ≥240 为 0、iso 0、色数 5–8、最亮通道 ≤236。")
    L.append("- 与现有 %d 张物品图标像素 md5 无重复（%s）；新候选之间像素 md5 无重复（%s）。" % (
        checks["existing_item_icons_checked"],
        "通过" if not checks["duplicate_pixel_md5_with_existing_item_icons"] else "有重复",
        "通过" if not checks["duplicate_pixel_md5_among_new"] else "有重复"))
    L.append("- `index.html`：单文件离线，全部图片为 `data:image/png;base64,` 内嵌，无外链/无脚本/无外部字体（`selfcheck.py` 复核）。")
    L.append("- 新目录外无写入：受保护文件 md5 与 `baseline_md5.json` 一致（`selfcheck.py` 复核）；不自动开浏览器、不 commit、不写 memory。")
    L.append("")
    L.append("## 八、文件清单")
    L.append("")
    L.append("- `index.html`（离线预览页）· `contact_sheet.png`（16× 总览）· `design.md`（本文件）· `report.json`（机器可读报告）")
    L.append("- `candidates/`：6 件 ×（`_A.png` 主推 + `_B.png` 备选）= 12 张 16×16 PNG")
    L.append("- `pending_optional/`：`refined_cassiterite_current.png`、`refined_cassiterite_A_sample.png`、`refined_galena_current.png`、`refined_galena_A_sample.png`")
    L.append("- `current/`：当前 6 件原图拷贝")
    L.append("- 脚本/快照：`build_preview.py`、`art_define.py`、`sheet_build.py`、`docs_build.py`、`selfcheck.py`、`baseline_md5.json`")
    L.append("")
    return "\n".join(L) + "\n"


def _metrics_export(m):
    keep = ("size", "opaque_pixels", "coverage", "coverage_pct", "unique_colors", "colors", "alpha_values",
            "alpha_only_0_255", "corners_transparent", "near_white", "channel_ge_240", "iso_pixels", "iso_rate",
            "dark_ratio", "lum_median", "lum_min", "lum_max", "max_channel", "components_8conn",
            "component_count", "bbox", "bbox_wh", "palette_usage", "used_tones")
    return {k: m[k] for k in keep if k in m}


def _palette_export(iid):
    return [{"tone": t, "role": AD.TONE_ROLE[t], "rgb": list(c), "hex": AD.rgb_hex(c)}
            for t, c in zip(AD.TONES, AD.PALETTES[iid])]


def build_report_json(data):
    current = data["current"]
    candidates = data["candidates"]
    optional = data["optional"]
    powder = data["powder"]
    ids = list(candidates.keys())
    rep = {
        "schema": SCH,
        "generated_at": data["generated_at"],
        "status": "preview_pending_user_confirmation_not_implemented",
        "status_zh": "预览/待确认，未实装",
        "declaration": {
            "src_modified": False,
            "tool_generator_modified": False,
            "old_preview_overwritten": False,
            "generator_run": False,
            "build_or_deploy_run": False,
            "browser_opened": False,
            "memory_written": False,
            "commit_made": False,
            "write_scope": "预览/精制矿物品贴图-20261230/（仅此新目录）",
            "gen_ore_samples_md5": data["gen_md5"],
            "protected_baseline": "baseline_md5.json（122 个受保护文件，预览前快照）",
        },
        "items": [{"id": it["id"], "zh": it["zh"], "en": it["en"], "hue": it["hue"], "tag": it["tag"]}
                  for it in AD.ITEMS],
        "root_cause": {
            "summary": "12 件精制矿中 4 件（萤石/黄铁矿/硼砂/磷灰石）设计为粉（红石粉模板）；其余 8 件（点名 6 件 + 锡石 + 方铅矿）走 make_refined_chunk：4 个固定锚点各画 2×3~4×2 小碎块，仅 4 色、无暗轮廓、互不相连，16×16 下读成 4 撮碎屑/粉末。",
            "code_refs": [
                {"file": "工具/gen_ore_samples.py", "lines": "L1363-1368", "what": "REFINED_ORDER：12 件精制矿"},
                {"file": "工具/gen_ore_samples.py", "lines": "L1371-1397", "what": "REFINED_PAL：12 件 6 阶色板"},
                {"file": "工具/gen_ore_samples.py", "lines": "L1399-1401", "what": "REFINED_POWDER：4 件粉状（设计如此）"},
                {"file": "工具/gen_ore_samples.py", "lines": "L1415-1447", "what": "_REFINED_FACETS：6 个 2×3~4×2、6–9 像素小碎块模板；_REFINED_ANCHORS：4 个固定锚点"},
                {"file": "工具/gen_ore_samples.py", "lines": "L1450-1459", "what": "make_refined_chunk：4 锚点各画一块，0~1px 抖动，只用色阶 2–5"},
                {"file": "工具/gen_ore_samples.py", "lines": "L1462-1481", "what": "make_refined_powder（红石粉模板）与 REFINED_BUILDERS 分派"},
            ],
            "current_numbers": {
                "chunks_per_item": 4, "facet_pixels_min": 6, "facet_pixels_max": 9,
                "opaque_pixels_min": min(current[i]["metrics"]["opaque_pixels"] for i in ids),
                "opaque_pixels_max": max(current[i]["metrics"]["opaque_pixels"] for i in ids),
                "unique_colors": 4, "connected_components": 4,
                "outline_tones_used": "palette 2–5（0/1 暗轮廓/深暗从不上场）",
            },
            "visual_reading": [
                "太小：单粒 2×3~4×2 px，只占画布宽 1/8~1/4",
                "太散：4 锚点相隔透明，轮廓互不相连",
                "没轮廓：4 色全是中间调，无深色暗边",
                "没体量：只有 2–3 行横条明暗，无大亮面/大暗面/成片高光 → 4 撮碎屑，与粉状读感撞车",
            ],
        },
        "current_6": {
            iid: {
                "zh": current[iid]["item"]["zh"], "en": current[iid]["item"]["en"], "hue": current[iid]["item"]["hue"],
                "file": current[iid]["file"],
                "old_preview_file": current[iid]["old_preview_file"],
                "src_file": current[iid]["src_file"],
                "md5": current[iid]["md5"], "bytes": current[iid]["bytes"],
                "mtime": current[iid]["mtime"], "src_equals_old_preview": current[iid]["src_equals_preview"],
                "metrics": _metrics_export(current[iid]["metrics"]),
            } for iid in ids
        },
        "powder_reference_4": {
            iid: {
                "zh": powder[iid]["zh"], "file": powder[iid]["file"], "src_file": powder[iid]["src_file"],
                "md5": powder[iid]["md5"], "bytes": powder[iid]["bytes"], "mtime": powder[iid]["mtime"],
                "keep_unchanged": True,
                "note": "粉状设计（原版红石粉 88px 轮廓模板，2026-12-30 更新）；本次不改",
                "metrics": _metrics_export(powder[iid]["metrics"]),
            } for iid in powder.keys()
        },
        "palettes": {iid: _palette_export(iid) for iid in ids + list(optional.keys())},
        "candidates": {
            iid: {
                "zh": candidates[iid]["item"]["zh"], "en": candidates[iid]["item"]["en"],
                "hue": candidates[iid]["item"]["hue"], "tag": candidates[iid]["item"]["tag"],
                "recommended_style": "A",
                "main": {
                    "style": "A", "label": candidates[iid]["A"]["label"], "file": candidates[iid]["A"]["file"],
                    "bytes": candidates[iid]["A"]["bytes"], "md5": candidates[iid]["A"]["md5"],
                    "md5_pixels": candidates[iid]["A"]["md5_pixels"],
                    "despeckle_changes": candidates[iid]["A"]["despeckle_changes"],
                    "feature": candidates[iid]["item"]["feature_A"], "why": candidates[iid]["item"]["why_A"],
                    "metrics": _metrics_export(candidates[iid]["A"]["metrics"]),
                },
                "alt": {
                    "style": "B", "label": candidates[iid]["B"]["label"], "file": candidates[iid]["B"]["file"],
                    "bytes": candidates[iid]["B"]["bytes"], "md5": candidates[iid]["B"]["md5"],
                    "md5_pixels": candidates[iid]["B"]["md5_pixels"],
                    "despeckle_changes": candidates[iid]["B"]["despeckle_changes"],
                    "feature": candidates[iid]["item"]["feature_B"], "why": candidates[iid]["item"]["why_B"],
                    "metrics": _metrics_export(candidates[iid]["B"]["metrics"]),
                },
            } for iid in ids
        },
        "pending_optional": {
            iid: {
                "zh": optional[iid]["item"]["zh"], "en": optional[iid]["item"]["en"],
                "hue": optional[iid]["item"]["hue"], "tag": optional[iid]["item"]["tag"],
                "included_in_default_candidates": False,
                "note": "与主 6 件同一旧碎粒模板；未纳入 candidates/；是否一起改待用户拍板",
                "current": {
                    "file": optional[iid]["current"]["file"],
                    "old_preview_file": optional[iid]["current"]["old_preview_file"],
                    "src_file": optional[iid]["current"]["src_file"],
                    "md5": optional[iid]["current"]["md5"], "bytes": optional[iid]["current"]["bytes"],
                    "metrics": _metrics_export(optional[iid]["current"]["metrics"]),
                },
                "sample_A": {
                    "style": "A", "label": optional[iid]["sample_A"]["label"],
                    "file": optional[iid]["sample_A"]["file"], "bytes": optional[iid]["sample_A"]["bytes"],
                    "md5": optional[iid]["sample_A"]["md5"],
                    "md5_pixels": optional[iid]["sample_A"]["md5_pixels"],
                    "despeckle_changes": optional[iid]["sample_A"]["despeckle_changes"],
                    "feature": optional[iid]["item"]["feature_A"],
                    "metrics": _metrics_export(optional[iid]["sample_A"]["metrics"]),
                },
            } for iid in optional.keys()
        },
        "checks": dict(data["checks"], manifest_ok=data["manifest_ok"],
                       manifest_counts=data["manifest_counts"],
                       selftest_refs=data["selftest_refs"],
                       contact_sheet={"file": "contact_sheet.png", "bytes": data["sheet_bytes"],
                                      "md5": data["sheet_md5"], **data["sheet_stats"]}),
        "implementation_plan": {
            "default_scope_if_user_chooses_main_6": {
                "edit_generator": "工具/gen_ore_samples.py（仅精制矿段的色板/块状绘制函数/REFINED_BUILDERS；REFINED_POWDER 与 make_refined_powder 不动）",
                "run": "python 工具/gen_ore_samples.py",
                "expected_changed_files": {
                    "count": 15,
                    "list": [
                        "src/main/resources/assets/unit_operations/textures/item/refined_<6 ids>.png（6）",
                        "预览/矿石-资产/item/refined_<6 ids>.png（6）",
                        "预览/矿石-资产/ore-refined-12x8.png",
                        "预览/矿石-资产/report.md",
                        "预览/矿石-资产/manifest.json",
                    ],
                    "must_not_change": "其余 121 个旧 manifest 条目对应文件逐字节不变（含 4 件粉状 refined、12 个精制矿 item 模型 JSON、29 件 O1 产物、14 张方块贴图、其它旧证据图）",
                },
            },
            "scope_if_including_cassiterite_and_galena": {
                "expected_changed_files_count": 19,
                "list": [
                    "src/.../textures/item/refined_<8 ids>.png（8）",
                    "预览/矿石-资产/item/refined_<8 ids>.png（8）",
                    "预览/矿石-资产/ore-refined-12x8.png",
                    "预览/矿石-资产/report.md",
                    "预览/矿石-资产/manifest.json",
                ],
            },
            "invariants": ["物品模型/注册/配方/计数不变", "物品模型 JSON 内容不变（_write_bytes_if_changed 跳过）", "4 件粉状精制矿不变"],
            "verification": [
                "实装前重取受保护文件 md5 基线并对比（参考 baseline_md5.json）",
                "生成器校验 validate_refined_items：16×16、近白 0、iso ≤0.0664（候选为 0）、色数 ≥4、与检查目录现有 51 张物品图标像素 md5 不重复",
                "重跑两次幂等：第二次打印「幂等：与上次 manifest 的 155 个 md5 逐字节一致」",
                "md5 快照对比只允许预期文件变化；git status --short 只出现预期路径",
                "bash 工具/构建并自证.sh：clean build 真执行 + unitOperationsSelfTest 0 处失败",
            ],
            "selftest_read_only_findings": data["selftest_refs"],
            "notes": [
                "生成器无 --preview 参数：一旦运行会写 src 与旧预览；本预览阶段未运行",
                "并发会话风险：运行前快照 md5；若发现非预期变化先停下核对，不覆盖",
                "refined_spodumene 由 gen_battery_materials_assets.py 管理，不在此 12 件内",
            ],
        },
        "decisions_needed": [
            "6 件主推风格：全部 A（默认）？全部 B？或逐件混搭？",
            "是否一起改 refined_cassiterite（精制锡石）与 refined_galena（精制方铅矿）？（默认不动；pending_optional/ 有 A 风格示意）",
            "refined_fluorite / refined_pyrite / refined_borax / refined_apatite 4 件粉状保持现状？（默认保持）",
            "色板是否需要微调（亮度/色相偏移）？",
            "确认后按本报告 implementation_plan 实装并运行构建自证",
        ],
        "deliverables": {
            "dir": "预览/精制矿物品贴图-20261230/",
            "index_html": "index.html（单文件离线，图片全为 data URI）",
            "contact_sheet": "contact_sheet.png",
            "design": "design.md",
            "report": "report.json",
            "candidates": ["candidates/%s_%s.png" % (i, s) for i in ids for s in ("A", "B")],
            "pending_optional": ["pending_optional/%s_current.png" % i for i in optional.keys()]
                                + ["pending_optional/%s_A_sample.png" % i for i in optional.keys()],
            "current_copies": ["current/%s.png" % i for i in ids],
            "scripts": ["build_preview.py", "art_define.py", "sheet_build.py", "docs_build.py", "selfcheck.py"],
            "baseline_snapshot": "baseline_md5.json",
            "offline_html": {"embedded_images": True, "external_links": 0, "external_scripts": 0, "external_fonts": 0},
        },
    }
    return rep
