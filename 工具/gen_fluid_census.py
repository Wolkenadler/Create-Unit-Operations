# -*- coding: utf-8 -*-
"""
工具/gen_fluid_census.py —— 《机械动力：工法》气体 / 液体普查 + HTML 贴图预览

只读：
  src/main/java/com/rog/unit_operations/fluid/ModFluids.java（人工核对过的注册表清单）
  src/main/resources/assets/unit_operations/textures/block/<id>_{still,flow}.png + .mcmeta
  src/main/resources/assets/unit_operations/models/item/<id>_bucket.json
  src/main/resources/assets/unit_operations/lang/zh_cn.json
  src/main/resources/data/unit_operations/recipe/*.json
只写：
  预览/流体普查/index.html

跑法： python 工具/gen_fluid_census.py
双跑逐字节一致：不读时间/随机/环境；输出仅由磁盘数据 + 固定字符串决定。
"""

import base64
import glob
import html
import io
import json
import math
import os
import re
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                   "unit_operations", "textures", "block")
ITEM_MODEL = os.path.join(ROOT, "src", "main", "resources", "assets",
                          "unit_operations", "models", "item")
LANG = os.path.join(ROOT, "src", "main", "resources", "assets",
                    "unit_operations", "lang", "zh_cn.json")
RECIPE = os.path.join(ROOT, "src", "main", "resources", "data",
                      "unit_operations", "recipe")
MODFLUIDS = os.path.join(ROOT, "src", "main", "java", "com", "rog",
                         "unit_operations", "fluid", "ModFluids.java")
OUT_DIR = os.path.join(ROOT, "预览", "流体普查")
OUT = os.path.join(OUT_DIR, "index.html")

# 混合气混色示例 —— 颜色直接读 ModFluids.GAS_COLORS（唯一真值源），不另立第二份色表。
GAS_LABEL = {"chlorine": "Cl₂ 氯", "hydrogen": "H₂ 氢", "oxygen": "O₂ 氧",
             "nitrogen": "N₂ 氮", "argon": "Ar 氩", "carbon_dioxide": "CO₂",
             "sulfur_dioxide": "SO₂", "sulfur_trioxide": "SO₃", "ammonia": "NH₃",
             "carbon_monoxide": "CO", "steam": "H₂O(g)", "nitric_oxide": "NO",
             "nitrogen_dioxide": "NO₂", "hydrogen_chloride": "HCl",
             "trichlorosilane": "SiHCl₃", "silane": "SiH₄", "ozone": "O₃",
             "hydrogen_sulfide": "H₂S"}

try:
    from PIL import Image
except Exception as exc:  # noqa: BLE001
    raise SystemExit("需要 PIL/Pillow：%s" % exc)

# 39 个已注册流体（20 液体 + 19 气体；source 名；flowing_ 是自动配套，不单列）
# 液体（2026-12-29 起）贴图 = 原版水换色 32 帧动画 + .mcmeta；气体 = 16×16 静止无 .mcmeta。
FLUIDS = [
    # ── 液体（20）────────────────────────────────────────────────────────
    ("coolant", "liquid", True, "机床冷却液；桶装。"),
    ("copper_sulfate_solution", "liquid", True, "铜电解电解液；桶装。"),
    ("sodium_chloride_solution", "liquid", True, "氯碱进料（食盐水）；桶装。"),
    ("sodium_hydroxide_solution", "liquid", True, "氯碱副产碱液；桶装。"),
    ("sulfuric_acid", "liquid", True, "SO₃ + 水；桶装。"),
    ("hydrofluoric_acid", "liquid", True, "萤石 + 硫酸；桶装。"),
    ("phosphoric_acid", "liquid", True, "磷矿 + 硫酸；桶装。"),
    ("rare_earth_leachate", "liquid", True, "稀土浸出液；桶装；压滤机进料。"),
    ("rare_earth_filtrate", "liquid", True, "压滤滤液；桶装。"),
    ("rare_earth_purified", "liquid", True, "稀土净化液；桶装。"),
    ("molten_salt", "liquid", True, "熔盐；桶装；钕电解电解液。"),
    ("nitric_acid", "liquid", True, "硝酸液体；桶装。"),
    ("liquid_netherite", "liquid", True, "液态下界合金；桶装。"),
    ("bionic_dragon_breath", "liquid", True, "仿生龙息；桶装。"),
    ("void_star_distillate", "liquid", True, "虚空星馏分；桶装。"),
    ("void_breath_distillate", "liquid", True, "虚空息馏分；桶装。"),
    ("void_residue", "liquid", True, "虚空釜残；桶装。"),
    ("lithium_sulfate_solution", "liquid", True, "硫酸锂溶液；桶装。"),
    ("dimethyl_carbonate", "liquid", True, "碳酸二甲酯；桶装。"),
    ("battery_electrolyte", "liquid", True, "通用电解液；桶装。"),
    # ── 气体（19）────────────────────────────────────────────────────────
    ("chlorine", "gas", False, "氯气；气体管网，无桶。"),
    ("hydrogen", "gas", False, "氢气；气体管网，无桶。"),
    ("oxygen", "gas", False, "氧气；气体管网，无桶。"),
    ("sulfur_dioxide", "gas", False, "二氧化硫；气体管网，无桶。"),
    ("sulfur_trioxide", "gas", False, "三氧化硫；气体管网，无桶。"),
    ("mixed_gas", "gas", False, "混合气（成分挂 FluidStack 数据组件）；气体管网，无桶。"),
    ("nitrogen", "gas", False, "氮气；气体管网，无桶。"),
    ("argon", "gas", False, "氩气；气体管网，无桶。"),
    ("carbon_dioxide", "gas", False, "二氧化碳；气体管网，无桶。"),
    ("ammonia", "gas", False, "氨；气体管网，无桶。"),
    ("carbon_monoxide", "gas", False, "一氧化碳；气体管网，无桶。"),
    ("steam", "gas", False, "水蒸气；气体管网，无桶。"),
    ("nitric_oxide", "gas", False, "一氧化氮；气体管网，无桶。"),
    ("nitrogen_dioxide", "gas", False, "二氧化氮；气体管网，无桶。"),
    ("hydrogen_chloride", "gas", False, "氯化氢；气体管网，无桶。"),
    ("trichlorosilane", "gas", False, "三氯氢硅；气体管网，无桶。"),
    ("silane", "gas", False, "硅烷；气体管网，无桶。"),
    ("ozone", "gas", False, "臭氧；气体管网，无桶。"),
    ("hydrogen_sulfide", "gas", False, "硫化氢；气体管网，无桶。"),
]

# 只在 GasSpeciesRegistry 里、没有流体/贴图/工艺的气体物种（当前 0 个）。
SPECIES_ONLY = []

LANGD = json.load(io.open(LANG, encoding="utf-8"))
FLUID_IDS = {f[0] for f in FLUIDS}


def zh(key, fallback):
    return LANGD.get(key, fallback)


def b64(path):
    with io.open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")


def png_size(path):
    with io.open(path, "rb") as fh:
        fh.read(16)
        w, h = struct.unpack(">II", fh.read(8))
    return w, h


def mcmeta(path):
    p = path + ".mcmeta"
    if not os.path.exists(p):
        return 1, 1
    try:
        d = json.load(io.open(p, encoding="utf-8"))
        a = d.get("animation", {})
        return int(a.get("frametime", 1)), int(a.get("frames", 0) or 0)
    except Exception:  # noqa: BLE001
        return 1, 0


def tex_stats(path):
    """第一帧的唯一色 / 近白 / alpha；返回 dict。"""
    im = Image.open(path).convert("RGBA")
    frame = im.crop((0, 0, 16, 16))
    px = list(frame.getdata())
    opaque = [p for p in px if p[3] > 0]
    uniq = len(set(opaque))
    near_white = sum(1 for p in opaque
                     if p[0] > 216 and p[1] > 216 and p[2] > 216)
    if opaque:
        r = sum(p[0] for p in opaque) // len(opaque)
        g = sum(p[1] for p in opaque) // len(opaque)
        b = sum(p[2] for p in opaque) // len(opaque)
        a = sum(p[3] for p in opaque) // len(opaque)
        dom = "#%02x%02x%02x" % (r, g, b)
    else:
        dom, a = "#000000", 0
    return {"uniq": uniq, "near_white": near_white, "alpha": a, "dom": dom}


def bucket_exists(fid):
    short = fid.split(":")[-1]
    return os.path.exists(os.path.join(ITEM_MODEL, short + "_bucket.json"))


def scan_recipes(fid):
    """返回 (输入引用, 输出引用, 配方名列表)。按 JSON 文本精确匹配 fluid id。"""
    q = '"unit_operations:%s"' % fid
    ins, outs, names = 0, 0, []
    for p in sorted(glob.glob(os.path.join(RECIPE, "*.json"))):
        raw = io.open(p, encoding="utf-8").read()
        stem = os.path.splitext(os.path.basename(p))[0]
        # 混合气不是任何 JSON 的 result：电解池在代码里把阳极/阴极气合成
        # mixed_gas（带成分组件）。这里把「同时有 anode_gas/cathode_gas 的
        # electrolysis_gas 配方」列为它的代码产出。
        if fid == "mixed_gas":
            if '"anode_gas"' in raw and '"cathode_gas"' in raw:
                names.append(stem)
                outs += 1
            continue
        if q not in raw:
            continue
        names.append(stem)
        # 输入：fluid 字段 / 电解液
        if re.search(r'"fluid"\s*:\s*' + re.escape(q), raw):
            ins += 1
        if re.search(r'"electrolyte"\s*:\s*\{[^}]*' + re.escape(q), raw, re.S):
            ins += 1
        # 输出：anode_gas / cathode_gas 是电解产气的「产物组分」（不是输入）
        if re.search(r'"(anode_gas|cathode_gas)"\s*:\s*' + re.escape(q), raw):
            outs += 1
        # 输出：电解产气的副产液（如氯碱的 NaOH 溶液）
        if re.search(r'"byproduct"\s*:\s*' + re.escape(q), raw):
            outs += 1
        # 输出：results/result 里 id 等于流体 id（且通常带 amount）
        if re.search(r'"id"\s*:\s*' + re.escape(q) + r'\s*,\s*"amount"', raw):
            outs += 1
    return ins, outs, names


def anim_html(path, label):
    """垂直帧条 -> 8x 缩放动画（帧尺寸按图宽：16=still/气体，32=flow）。"""
    w, h = png_size(path)
    fs = w if w in (16, 32) and h % w == 0 else 16
    frames = max(1, h // fs)
    frametime, override = mcmeta(path)
    if override:
        frames = override
    size = fs * 8
    strip_h = fs * frames * 8
    if frames > 1:
        dur = frames * frametime / 20.0
        style = (
            "background-image:url('%s');"
            "background-size:%dpx %dpx;"
            "width:%dpx;height:%dpx;"
            "--strip:-%dpx;--dur:%.3fs;--steps:%d;"
            % (b64(path), size, strip_h, size, size, strip_h, dur, frames)
        )
        cls = "anim"
    else:
        style = ("background-image:url('%s');background-size:%dpx %dpx;"
                 "width:%dpx;height:%dpx;" % (b64(path), size, size, size, size))
        cls = ""
    return ('<div class="texwrap"><div class="tex %s" style="%s"></div>'
            '<span>%s · %d帧</span></div>' % (cls, style, label, frames))


def fluid_card(f):
    fid, kind, bucket_flag, note = f
    short = fid
    still = os.path.join(TEX, short + "_still.png")
    flow = os.path.join(TEX, short + "_flow.png")
    name = zh("fluid_type.unit_operations." + short, short)
    st = tex_stats(still) if os.path.exists(still) else None
    ins, outs, names = scan_recipes(fid)
    has_bucket = bucket_flag and bucket_exists(fid)
    kind_cn = "气体" if kind == "gas" else "液体"
    kind_cls = "k-gas" if kind == "gas" else "k-liq"
    bucket_html = (
        '<span class="bucket yes"><svg viewBox="0 0 20 20"><path d="M4 5h12l-1.4 10.5a2 2 0 0 1-2 1.5H7.4a2 2 0 0 1-2-1.5z" fill="%s"/><rect x="3" y="3.5" width="14" height="2.2" fill="#8a8a8a"/></svg>原版铁桶</span>'
        % (st["dom"] if st else "#888")
        if has_bucket else
        '<span class="bucket no">无桶 · 气体管网</span>'
    )
    stats_html = ""
    if st:
        stats_html = ("唯一色 %d · 近白 %d · alpha %d · 主色 "
                      "<i style=\"background:%s\"></i>" % (st["uniq"], st["near_white"], st["alpha"], st["dom"]))
    refs = "输入 %d / 输出 %d" % (ins, outs)
    ref_list = "、".join(names[:6]) + ("…" if len(names) > 6 else "") if names else "无配方引用"
    return """
<article class="card %s" data-kind="%s" data-id="%s">
  <header><h2>%s</h2><code>unit_operations:%s</code>
    <span class="badge %s">%s</span>%s</header>
  <div class="texrow">%s%s</div>
  <div class="meta">%s</div>
  <div class="refs"><b>配方引用</b> %s<br><span>%s</span></div>
  <p class="note">%s</p>
</article>""" % (
        kind, kind, html.escape(fid), html.escape(name), html.escape(fid),
        kind_cls, kind_cn, bucket_html,
        anim_html(still, "still") if os.path.exists(still) else '<div class="missing">缺 still 贴图</div>',
        anim_html(flow, "flow") if os.path.exists(flow) else '<div class="missing">缺 flow 贴图</div>',
        stats_html, refs, html.escape(ref_list), html.escape(note))


def species_card(sid, name, note):
    return """
<article class="card species" data-kind="species" data-id="%s">
  <header><h2>%s</h2><code>unit_operations:%s</code>
    <span class="badge k-species">仅气体物种</span></header>
  <div class="missing big">无流体 / 无贴图 / 无桶</div>
  <p class="note">%s</p>
</article>""" % (html.escape(sid), html.escape(name), html.escape(sid), html.escape(note))


def parse_gas_colors():
    """ModFluids.GAS_COLORS → {gasId(短名): (r,g,b)}。只读源码（COLOR_* 常量 + 字面量）。"""
    src = io.open(MODFLUIDS, encoding="utf-8").read()
    consts = {}
    for m in re.finditer(r"static\s+final\s+int\s+(COLOR_\w+)\s*=\s*(0x[0-9A-Fa-f]{6})\s*;", src):
        consts[m.group(1)] = int(m.group(2), 16)
    block = re.search(r"GAS_COLORS\s*=\s*Map\.ofEntries\((.*?)\);", src, flags=re.S)
    if not block:
        raise SystemExit("ModFluids.GAS_COLORS (Map.ofEntries) 没找到")
    out = {}
    for m in re.finditer(r"(\w+)\.getId\(\)\s*,\s*(COLOR_\w+|0x[0-9A-Fa-f]{6})", block.group(1)):
        gid = m.group(1).lower()
        v = consts[m.group(2)] if m.group(2) in consts else int(m.group(2), 16)
        out[gid] = ((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF)
    if len(out) != 18:
        raise SystemExit("GAS_COLORS 期望 18 项，解析到 %d 项" % len(out))
    return out


TRACE_FLOOR_PERMILLE = 20
CHROMA_FLOOR = 24
CHROMA_MIN_SPAN = 3


def blended_of(comps, colors):
    """按量加权 sRGB 平均 + 痕量线 20‰ + 色度保底 24（镜像 ModFluids.blendedCompositionColor）。

    整数四舍五入照 Java Math.round（半值向上：floor(x+0.5)），不是 Python round()。
    无已知组分 ⇒ None（调用方回退中性灰 0xBEBEBE）。
    """
    items = [(g, p) for g, p in comps.items() if p > 0 and g in colors]
    if not items:
        return None
    kept = [(g, p) for g, p in items if p >= TRACE_FLOOR_PERMILLE]
    if not kept:
        kept = items
    total = sum(p for _, p in kept)
    r, g, b = [(sum(colors[g][i] * p for g, p in kept) + total // 2) // total
               for i in range(3)]
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if CHROMA_MIN_SPAN <= d < CHROMA_FLOOR:
        mid2 = mx + mn
        out = []
        for v in (r, g, b):
            nv = int(math.floor((mid2 + (2 * v - mid2) * float(CHROMA_FLOOR) / d) / 2.0 + 0.5))
            out.append(max(0, min(255, nv)))
        r, g, b = out
    return (r, g, b)


def _hex(rgb):
    return "#%02x%02x%02x" % (rgb[0], rgb[1], rgb[2])


def tinted_sample_rgb(frame, rgb, scale=6):
    """中性灰贴图 × tint 逐像素相乘 → 放大的 data URI（离线内嵌）。"""
    tinted = Image.new("RGBA", frame.size)
    sp, tp = frame.load(), tinted.load()
    for y in range(frame.height):
        for x in range(frame.width):
            r, g, b, a = sp[x, y]
            tp[x, y] = (r * rgb[0] // 255, g * rgb[1] // 255, b * rgb[2] // 255, a)
    big = tinted.resize((frame.width * scale, frame.height * scale), Image.NEAREST)
    bio = io.BytesIO()
    big.save(bio, format="PNG")
    return "data:image/png;base64," + base64.b64encode(bio.getvalue()).decode("ascii")


def mixed_gas_section():
    """「混合气颜色 = 按量加权混色」小节：色片 + 中性贴图×tint 的成品示例。"""
    colors = parse_gas_colors()
    still = os.path.join(TEX, "mixed_gas_still.png")
    frame = Image.open(still).convert("RGBA").crop((0, 0, 16, 16)) if os.path.exists(still) else None
    examples = [
        ("空气（N₂ 780 / O₂ 210 / Ar 9 / CO₂ 1）",
         {"nitrogen": 780, "oxygen": 210, "argon": 9, "carbon_dioxide": 1}),
        ("Cl₂ + H₂（氯碱混合气）", {"chlorine": 500, "hydrogen": 500}),
        ("电解水（H₂ 667 / O₂ 333）", {"hydrogen": 667, "oxygen": 333}),
        ("合成气（CO 333 / H₂ 667）", {"carbon_monoxide": 333, "hydrogen": 667}),
        ("SiH₄ + O₂（SiO₂ 前驱 500 / 500）", {"silane": 500, "oxygen": 500}),
        ("CO₂ + H₂（甲醇原料 250 / 750）", {"carbon_dioxide": 250, "hydrogen": 750}),
        ("无成分 / 全未知（回退）", {}),
    ]
    cards = []
    for title, comps in examples:
        chips = []
        for gid, pm in comps.items():
            rgb = colors.get(gid, (190, 190, 190))
            chips.append('<span class="comp"><i style="background:%s"></i>%s %d‰</span>'
                         % (_hex(rgb), html.escape(GAS_LABEL.get(gid, gid)), pm))
        mixed = blended_of(comps, colors)
        rgb = mixed if mixed is not None else (0xBE, 0xBE, 0xBE)
        sample = (tinted_sample_rgb(frame, rgb) if frame is not None else "")
        sample_html = ('<div class="tintsample" style="background-image:url(\'%s\')"></div>'
                       % sample) if sample else '<div class="missing">缺 mixed_gas 贴图</div>'
        cards.append("""
<article class="mixcard">
  <header><h3>%s</h3><span class="badge k-gas">混合气 tint</span></header>
  <div class="complist">%s</div>
  <div class="result">
    <div class="swatch" style="background:%s"></div>
    <div class="reslabel">按量加权混色 → <b>%s</b> %s<br>
      <em>痕量线 20‰ · 色度保底 24（d&lt;3 真中性不动）</em></div>
    %s
  </div>
</article>""" % (html.escape(title), "".join(chips), _hex(rgb),
                  "中性灰（回退）" if mixed is None else "混合色",
                  "(%s)" % _hex(rgb), sample_html))
    return """
<div class="mixsec">
<h2>混合气颜色 · 按量加权混色</h2>
<p class="mixnote">混合气只有<b>一张中性灰阶贴图</b>，颜色在客户端按
<span class="mono">FluidStack</span> 的成分现算：只取已知且 <b>≥ 20‰</b> 的组分
（都不够量则退回全部已知项），按 permille <b>加权 sRGB 平均</b>，再对
<b>max−min ∈ [3, 24)</b> 的淡色以中点为轴拉直到 24（d&lt;3 视为真中性不动）
（<span class="mono">ModFluids.tintColorFor</span>，纯气颜色烤在 PNG 里、不 tint）。
无成分 / 全未知回退<b>中性灰 0xBEBEBE</b>。下面每张示例右侧是把该 tint 乘到中性贴图上的实际观感。</p>
%s
<p class="abandon">⚠️ <b>混合溶液（mixed_solution）已放弃</b>：不注册新流体、不做混合管 / 混合工作盆、
<b>不 mixin</b> Create 的流体网络或工作盆。以后有特别需求再单开。</p>
</div>""" % "\n".join(cards)



def build():
    gas_n = sum(1 for f in FLUIDS if f[1] == "gas")
    liq_n = sum(1 for f in FLUIDS if f[1] == "liquid")
    bucket_n = sum(1 for f in FLUIDS if f[1] == "liquid" and bucket_exists(f[0]))
    tex_n = sum(1 for f in FLUIDS
                for suffix in ("_still.png", "_flow.png")
                if os.path.exists(os.path.join(TEX, f[0] + suffix)))
    cards = "\n".join(fluid_card(f) for f in FLUIDS)
    species = "\n".join(species_card(*s) for s in SPECIES_ONLY)
    mixed = mixed_gas_section()
    table_rows = []
    for f in FLUIDS:
        fid, kind, bucket_flag, note = f
        name = zh("fluid_type.unit_operations." + fid, fid)
        ins, outs, names = scan_recipes(fid)
        table_rows.append(
            "<tr><td><code>unit_operations:%s</code></td><td>%s</td><td>%s</td><td>%s</td>"
            "<td>%d / %d</td><td>%s</td></tr>" % (
                html.escape(fid), html.escape(name),
                "气体" if kind == "gas" else "液体",
                "原版铁桶" if bucket_flag and bucket_exists(fid) else "无桶",
                ins, outs, html.escape("、".join(names[:3]))))
    for sid, name, note in SPECIES_ONLY:
        table_rows.append(
            "<tr class=\"dim\"><td><code>unit_operations:%s</code></td><td>%s</td>"
            "<td>仅物种</td><td>—</td><td>0 / 0</td><td>%s</td></tr>" % (
                html.escape(sid), html.escape(name), html.escape(note)))

    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>工法 · 气体与液体普查</title>
<style>
:root{--bg:#1b1917;--panel:#242220;--panel2:#2a2724;--fg:#e9e4da;--dim:#a49b8c;
--line:#3a3631;--acc:#c4602a;--gas:#7fb3c8;--liq:#c9a24d;--sp:#8b7bb0}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:14px/1.55 "Segoe UI","Microsoft YaHei",system-ui,sans-serif}
header.top{padding:28px 32px 18px;border-bottom:1px solid var(--line);
background:linear-gradient(180deg,#26221f,#1b1917)}
h1{margin:0 0 4px;font-size:24px;letter-spacing:.5px}
.sub{color:var(--dim)} .chips{margin-top:12px;display:flex;flex-wrap:wrap;gap:8px}
.chip{background:var(--panel2);border:1px solid var(--line);border-radius:20px;
padding:3px 10px;font-size:12px;color:var(--dim)}
.chip b{color:var(--fg)}
.bar{display:flex;gap:8px;padding:14px 32px;border-bottom:1px solid var(--line);
position:sticky;top:0;background:rgba(27,25,23,.96);backdrop-filter:blur(6px);z-index:5}
.bar button{background:var(--panel);border:1px solid var(--line);color:var(--dim);
border-radius:6px;padding:6px 12px;cursor:pointer;font:inherit}
.bar button.on{border-color:var(--acc);color:var(--fg)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));
gap:16px;padding:20px 32px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:8px;
padding:12px 14px;display:flex;flex-direction:column;gap:10px}
.card.gas{border-top:3px solid var(--gas)} .card.liquid{border-top:3px solid var(--liq)}
.card.species{border-top:3px solid var(--sp);opacity:.85}
.card header{display:flex;flex-wrap:wrap;gap:6px;align-items:baseline}
.card h2{font-size:16px;margin:0;color:var(--acc)}
.card code{font-size:11px;color:var(--dim)}
.badge{font-size:11px;border-radius:10px;padding:1px 8px;border:1px solid var(--line)}
.k-gas{color:var(--gas);border-color:var(--gas)} .k-liq{color:var(--liq);border-color:var(--liq)}
.k-species{color:var(--sp);border-color:var(--sp)}
.bucket{font-size:11px;margin-left:auto;display:flex;align-items:center;gap:5px}
.bucket svg{width:16px;height:16px}.bucket.no{color:var(--dim)}
.texrow{display:flex;gap:12px;flex-wrap:wrap}
.texwrap{display:flex;flex-direction:column;gap:3px;font-size:11px;color:var(--dim)}
.tex{background-color:#0f0e0d;border:1px solid var(--line);border-radius:4px;
image-rendering:pixelated;background-repeat:repeat-y;
background-image:linear-gradient(45deg,#151412 25%%,transparent 25%%),
linear-gradient(-45deg,#151412 25%%,transparent 25%%),
linear-gradient(45deg,transparent 75%%,#151412 75%%),
linear-gradient(-45deg,transparent 75%%,#151412 75%%);
background-size:16px 16px;background-position:0 0,0 8px,8px -8px,-8px 0}
.tex.anim{animation:f var(--dur) steps(var(--steps)) infinite}
@keyframes f{from{background-position-y:0}to{background-position-y:var(--strip)}}
.meta{font-size:12px;color:var(--dim)}
.meta i{display:inline-block;width:10px;height:10px;border:1px solid var(--line);
border-radius:2px;vertical-align:-1px}
.refs{font-size:12px;color:var(--dim)}.refs b{color:var(--fg)}
.note{font-size:12px;color:var(--dim);margin:0;border-top:1px dashed var(--line);padding-top:8px}
.missing{font-size:12px;color:#8a6a5a;border:1px dashed var(--line);border-radius:4px;
padding:16px;text-align:center}.missing.big{padding:30px}
.wrap{padding:0 32px 30px}.tablewrap{overflow:auto;border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%%;font-size:12px}
th,td{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
th{background:var(--panel2);color:var(--acc);position:sticky;top:0}
tr.dim td{color:var(--dim)}
footer{padding:16px 32px 40px;color:var(--dim);font-size:12px;border-top:1px solid var(--line)}
.mixsec{padding:20px 32px;border-top:1px solid var(--line)}
.mixsec h2{font-size:18px;color:var(--acc);margin:0 0 6px}
.mixnote{color:var(--dim);font-size:12px;max-width:960px;margin:0 0 14px}
.mixnote .mono{font-family:Consolas,monospace;color:var(--fg)}
.abandon{font-size:12px;color:#c9a07a;border-top:1px dashed var(--line);padding-top:8px;margin-top:14px;max-width:960px}
.mixcard{display:inline-block;vertical-align:top;width:420px;max-width:100%%;margin:0 14px 14px 0;
background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.mixcard header{display:flex;gap:8px;align-items:baseline;margin-bottom:8px}
.mixcard h3{font-size:14px;margin:0;color:var(--acc)}
.complist{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.comp{font-size:12px;color:var(--dim);display:flex;align-items:center;gap:5px}
.comp i{width:12px;height:12px;border-radius:2px;border:1px solid var(--line);display:inline-block}
.comp em{color:var(--fg);font-style:normal}
.result{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.swatch{width:28px;height:28px;border-radius:4px;border:1px solid var(--line)}
.reslabel{font-size:12px;color:var(--dim)}
.reslabel b{color:var(--fg)}
.reslabel em{font-style:normal;color:#8a8578}
.tintsample{width:96px;height:96px;border:1px solid var(--line);border-radius:4px;
image-rendering:pixelated;background-repeat:repeat;background-size:96px 96px}
@media(max-width:600px){header.top,.bar,.grid,.wrap,footer{padding-left:16px;padding-right:16px}
.grid{grid-template-columns:1fr}}
</style></head><body>
<header class="top">
<h1>工法 · 气体与液体普查</h1>
<div class="sub">当前 jar 的流体注册表 / 贴图 / 桶 / 配方引用。**液体 = 原版水换色 32 帧动画 + .mcmeta（still 16×512 / flow 32×1024）；气体 = 16×16 静止单帧、无 .mcmeta**。数据快照：生成时磁盘。</div>
<div class="chips">
<span class="chip">流体 <b>%d</b></span><span class="chip">气体 <b>%d</b></span>
<span class="chip">液体 <b>%d</b></span><span class="chip">原版铁桶 <b>%d</b></span>
<span class="chip">still/flow 贴图 <b>%d</b> 张</span>
<span class="chip">仅气体物种 <b>%d</b></span>
<span class="chip">液体：水换色 32 帧动画 · 气体：16×16 静止</span>
</div></header>
<div class="bar">
<button data-f="all" class="on">全部</button><button data-f="gas">气体</button>
<button data-f="liquid">液体</button><button data-f="species">仅气体物种</button>
</div>
<div class="grid" id="grid">%s
%s</div>
%s
<div class="wrap"><h2 style="font-size:16px;color:var(--acc)">总表</h2>
<div class="tablewrap"><table><thead><tr><th>id</th><th>中文名</th><th>类型</th>
<th>容器</th><th>配方 输入/输出</th><th>引用配方</th></tr></thead><tbody>
%s</tbody></table></div></div>
<footer>生成器：工具/gen_fluid_census.py · 只读 ModFluids 清单 / textures/block / recipe JSON / lang；双跑逐字节一致。
气体走自建气体管网（GasHandlers.GAS_HANDLER），Create 流体管不认；液体走 Create 流体管 + 原版铁桶。仅气体物种只在热力学/大气组成里，无流体/贴图/工艺。</footer>
<script>
const cards=[...document.querySelectorAll('.card')];
document.querySelectorAll('.bar button').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('.bar button').forEach(x=>x.classList.remove('on'));
 b.classList.add('on');const f=b.dataset.f;
 cards.forEach(c=>c.style.display=(f==='all'||c.dataset.kind===f)?'':'none');
});
</script></body></html>""" % (len(FLUIDS), gas_n, liq_n, bucket_n, tex_n,
                              len(SPECIES_ONLY), cards, species, mixed, "\n".join(table_rows))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    html_text = build()
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html_text)
    print("OK -> %s" % OUT)
    print("size: %d B" % len(html_text.encode("utf-8")))
    print("fluids: %d（gas %d / liquid %d）；species-only %d" % (
        len(FLUIDS), sum(1 for f in FLUIDS if f[1] == "gas"),
        sum(1 for f in FLUIDS if f[1] == "liquid"), len(SPECIES_ONLY)))


if __name__ == "__main__":
    main()
