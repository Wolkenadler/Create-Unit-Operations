#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
30-C 低品位富集线 —— 单文件 HTML 预览生成器。

输出：预览/低品位富集/index.html
* 单文件：无外链、无脚本、无外部字体 / 图片（全部内联 CSS + SVG）。
* 双跑一致：内容只由固定常量决定，不写时间戳 / 随机数 / 绝对路径。
* 报告：文件大小与 SHA-256（打印到 stdout）。

用法：
    python 工具/gen_low_grade_preview.py
    python 工具/gen_low_grade_preview.py --check   # 只比较是否与磁盘一致
"""

import hashlib
import io
import os
import sys

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "预览", "低品位富集")
OUT = os.path.join(OUT_DIR, "index.html")

ORES = ["cassiterite", "galena", "fluorite", "pyrite",
        "borax", "apatite", "nickel", "wolframite",
        "ilmenite", "manganese", "cobalt", "molybdenite"]
ZH = {
    "cassiterite": "锡石", "galena": "方铅矿", "fluorite": "萤石",
    "pyrite": "硫铁矿", "borax": "硼砂", "apatite": "磷灰石",
    "nickel": "镍", "wolframite": "钨锰铁矿", "ilmenite": "钛铁矿",
    "manganese": "锰", "cobalt": "钴", "molybdenite": "辉钼矿",
}
PRODUCT = {
    "cassiterite": "crushed_cassiterite", "galena": "crushed_galena",
    "fluorite": "fluorite_dust", "pyrite": "crushed_pyrite",
    "borax": "borax_dust", "apatite": "phosphate_rock",
    "nickel": "crushed_nickel", "wolframite": "crushed_wolframite",
    "ilmenite": "crushed_ilmenite", "manganese": "crushed_manganese",
    "cobalt": "crushed_cobalt", "molybdenite": "crushed_molybdenite",
}
RARE = {"wolframite", "cobalt", "molybdenite"}
WEIGHT_COMMON = 10
WEIGHT_RARE = 3
WEIGHT_TOTAL = (len(ORES) - len(RARE)) * WEIGHT_COMMON + len(RARE) * WEIGHT_RARE
TOTAL = 0.01


def chance(ore):
    return TOTAL * (WEIGHT_RARE if ore in RARE else WEIGHT_COMMON) / WEIGHT_TOTAL


def pct(v, digits=4):
    return f"{v * 100.0:.{digits}f}%"


def rows():
    out = []
    for ore in ORES:
        weight = WEIGHT_RARE if ore in RARE else WEIGHT_COMMON
        out.append(
            "<tr>"
            f"<td><code>low_grade_{ore}</code></td>"
            f"<td>{ZH[ore]}</td>"
            f"<td class='num'>{weight}</td>"
            f"<td class='num'>{pct(chance(ore))}</td>"
            f"<td><code>{PRODUCT[ore]}</code></td>"
            "</tr>"
        )
    return "\n".join(out)


def ore_options():
    return "\n".join(
        f"<option value='{ore}'>{ZH[ore]}</option>" for ore in ORES)


HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>30-C 低品位富集线</title>
<style>
:root {
  --bg: #f2f0ea;
  --panel: #fbfaf6;
  --ink: #24221e;
  --muted: #6b665c;
  --line: #d8d3c7;
  --copper: #a26436;
  --green: #3d6b4d;
  --red: #8d3b32;
  --code: #efece4;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #161513;
    --panel: #1f1d19;
    --ink: #e9e4d9;
    --muted: #a49d90;
    --line: #3a352d;
    --copper: #d09155;
    --green: #7fbf94;
    --red: #e18d81;
    --code: #2a2721;
  }
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--bg); color: var(--ink); }
body {
  font-family: -apple-system, "Segoe UI", "Microsoft YaHei", "Noto Sans SC", sans-serif;
  line-height: 1.55;
  padding: 16px;
}
main { max-width: 980px; margin: 0 auto; }
header { margin-bottom: 18px; }
h1 { font-size: 22px; margin: 0 0 4px; letter-spacing: .3px; }
.sub { color: var(--muted); font-size: 13px; }
.panel {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 14px 16px;
  margin: 12px 0;
}
h2 { font-size: 15px; margin: 0 0 10px; color: var(--copper); }
p { margin: 8px 0; }
code {
  background: var(--code);
  border-radius: 3px;
  padding: 1px 4px;
  font-family: ui-monospace, Consolas, monospace;
  font-size: 12px;
}
.flow {
  display: flex; flex-wrap: wrap; gap: 6px; align-items: stretch;
}
.step {
  flex: 1 1 130px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 8px 10px;
  min-width: 120px;
}
.step b { display: block; font-size: 13px; }
.step small { color: var(--muted); }
.arrow { align-self: center; color: var(--muted); font-size: 18px; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
@media (max-width: 640px) { .grid { grid-template-columns: 1fr; } }
table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
th, td { text-align: left; padding: 5px 6px; border-bottom: 1px solid var(--line); }
th { color: var(--muted); font-weight: 600; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
.big { font-size: 21px; font-weight: 700; color: var(--copper); }
.tag {
  display: inline-block; border: 1px solid var(--line); border-radius: 999px;
  padding: 1px 8px; font-size: 12px; color: var(--muted); margin-right: 6px;
}
.ok { color: var(--green); }
.warn { color: var(--red); }
.machine { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
.machine svg { flex: 0 0 260px; max-width: 100%; height: auto; }
ul { margin: 6px 0 0 18px; padding: 0; }
li { margin: 4px 0; }
.mono { font-family: ui-monospace, Consolas, monospace; font-size: 12px; }
</style>
</head>
<body>
<main>
<header>
  <h1>30-C 低品位富集线</h1>
  <div class="sub">圆石无穷，矿却极稀 —— 用一条很贵、很绕的线，把「无限原料」换成一粒粒低品位矿。</div>
</header>

<section class="panel">
  <h2>一句话口径</h2>
  <p><span class="big">1%</span> —— 每分选 <b>1 个石屑</b>，<b>必定</b>得到 1 个尾矿，
     并有 <b>1%</b> 的总概率额外冒出一粒低品位矿（12 种分权）。平均约
     <b>100 个石屑才出 1 个低品位矿</b>，再折算到既有 3.5× 倍矿链，
     <b>1 个矿方块当量需要成百上千个圆石</b>。</p>
</section>

<section class="panel">
  <h2>完整流程</h2>
  <div class="flow">
    <div class="step"><b>刷石机</b><small>圆石 ∞</small></div>
    <div class="arrow">→</div>
    <div class="step"><b>烧成石头</b><small>原版熔炉</small></div>
    <div class="arrow">→</div>
    <div class="step"><b>create:crushing</b><small>石头 → 石屑</small></div>
    <div class="arrow">→</div>
    <div class="step"><b>分选摇床</b><small>应力 · 1 件/次</small></div>
    <div class="arrow">→</div>
    <div class="step"><b>create:splashing</b><small>低品位 + 水 → 既有粗矿</small></div>
    <div class="arrow">→</div>
    <div class="step"><b>既有倍矿链</b><small>refine_* / 熔炼 / 3.5×</small></div>
  </div>
</section>

<div class="grid">
  <section class="panel">
    <h2>分选摇床（独立第 20 类机器）</h2>
    <div class="machine">
      <svg viewBox="0 0 260 180" role="img" aria-label="分选摇床示意">
        <rect x="18" y="120" width="224" height="34" rx="4" fill="#4c473f"/>
        <rect x="18" y="120" width="224" height="6" rx="3" fill="#6b655a"/>
        <rect x="200" y="70" width="42" height="56" rx="4" fill="#3e3a33"/>
        <rect x="206" y="76" width="30" height="8" fill="#a26436"/>
        <rect x="40" y="82" width="12" height="40" rx="2" fill="#a26436"/>
        <rect x="172" y="82" width="12" height="40" rx="2" fill="#a26436"/>
        <rect x="54" y="86" width="116" height="10" rx="2" fill="#6f6a60" transform="rotate(-4 112 91)"/>
        <g stroke="#8c867a" stroke-width="1.3">
          <line x1="62" y1="88" x2="162" y2="88" transform="rotate(-4 112 91)"/>
          <line x1="62" y1="93" x2="162" y2="93" transform="rotate(-4 112 91)"/>
          <line x1="80" y1="85" x2="80" y2="96" transform="rotate(-4 112 91)"/>
          <line x1="116" y1="83" x2="116" y2="94" transform="rotate(-4 112 91)"/>
          <line x1="146" y1="85" x2="146" y2="96" transform="rotate(-4 112 91)"/>
        </g>
        <circle cx="221" cy="100" r="9" fill="none" stroke="#d09155" stroke-width="3"/>
        <circle cx="221" cy="100" r="2" fill="#d09155"/>
        <text x="24" y="174" font-size="10" fill="#8a8478">背面接 Create 轴 · 输入输出都在传送带 / 置物台</text>
      </svg>
      <div>
        <p><span class="tag">单方块</span><span class="tag">应力 8 SU</span><span class="tag">≥ 32 RPM</span></p>
        <p>Create 只有粉碎（碎），没有分选（按粒度 / 密度分开）。这台摇床补的就是那个缺口：
           筛床在运行时往返摇动，背面一根真实的 Create 传动轴。</p>
        <p class="mono">id: unit_operations:sorting_table</p>
        <p class="mono">recipe: unit_operations:sorting</p>
      </div>
    </div>
  </section>

  <section class="panel">
    <h2>怎么用 / 怎么被自动化</h2>
    <ul>
      <li><b>放进料</b>：把石屑放在<span class="mono">传送带</span>或<span class="mono">置物台</span>上，机器读正下方 1 / 2 格。</li>
      <li><b>接动力</b>：背面接 Create 轴；缺动力时物品被锁住等待，不会被白白放走。</li>
      <li><b>取产物</b>：尾矿 / 低品位矿直接回到带 / 台，下游漏斗、机械臂照常抽。</li>
      <li><b>看状态</b>：护目镜读转速 / 进度 / 总出矿概率；工作时有筛屑粒子与筛床动画。</li>
      <li><b>一次一件</b>：整叠会拆开逐件处理，余数留在带上继续。</li>
    </ul>
  </section>
</div>

<section class="panel">
  <h2>12 种低品位矿与收率</h2>
  <p>常见矿权重 10、稀有矿（钨 / 钴 / 辉钼）权重 3；总概率 1% 按权重分摊。
     概率是<b>每件独立</b>的，不是「按权重轮换出一种」。</p>
  <table>
    <thead>
      <tr>
        <th>物品</th><th>矿种</th><th class="num">权重</th>
        <th class="num">每件概率</th><th>提纯后（既有第一段产物）</th>
      </tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>
</section>

<div class="grid">
  <section class="panel">
    <h2>提纯：不新造第三套精炼层</h2>
    <p><code>low_grade_&lt;ore&gt;</code> + 水 → <code>create:splashing</code> →
       <b>既有</b>的 <code>crushed_*</code> / <code>*_dust</code> / <code>phosphate_rock</code>。</p>
    <p>之后完全走现有路线：<code>refine_*</code>、熔炼、3.5× 倍矿。12 条洗涤配方一一对应，
       没有新增「二次精炼」物品。</p>
  </section>

  <section class="panel">
    <h2>尾矿不是死端</h2>
    <p>尾矿比例极高，是这条线「贵」的一部分；但它必须有去处：</p>
    <p><code>tailings</code> + 加热 → <code>create:compacting</code> →
       <span class="mono">minecraft:gravel</span>（1:1）。</p>
    <p>也可以当建筑填料 —— 玩家不会因为「越自动化越亏」而堵住产线。</p>
  </section>
</div>

<section class="panel">
  <h2>为什么不让分选折进粉碎产物表</h2>
  <p>设计稿明确写过：把「分选」塞进 <code>create:crushing</code> 的产物表<b>是假的</b> ——
     粉碎和分选是两道不同的现实工序，而且无限圆石 + 直接出矿会让倍矿链失去意义。
     所以这里是一台独立的机器、独立的配方类型、独立的收率表。</p>
</section>

<section class="panel">
  <h2>实现状态</h2>
  <p><span class="ok">已实装</span>：分选机方块 / BE / 渲染器 / 配方类型 / JEI 分类 /
     14 件物品 / 12 条提纯配方 / 尾矿去处 / 护目镜读数 / 自测断言。</p>
  <p><span class="warn">未做</span>：磁选 / 浮选 / 多级摇床 —— 先让一条单级摇床跑通。</p>
  <p class="mono">stone_grit · low_grade_{cassiterite,…,molybdenite} · tailings</p>
</section>
</main>
</body>
</html>
"""


def build():
    return (HTML
            .replace("{rows}", rows())
            .replace("{cassiterite,…,molybdenite}", ORES[0] + "…" + ORES[-1]))


def main():
    check_only = "--check" in sys.argv
    text = build()
    data = text.encode("utf-8")
    old = None
    if os.path.isfile(OUT):
        old = io.open(OUT, "rb").read()
    if check_only:
        same = old == data
        print("preview:", "SAME" if same else "DIFF")
        print("size:", len(data), "sha256:", hashlib.sha256(data).hexdigest())
        return 0 if same else 1

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(data)
    print("wrote", os.path.relpath(OUT, ROOT))
    print("size:", len(data))
    print("sha256:", hashlib.sha256(data).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
