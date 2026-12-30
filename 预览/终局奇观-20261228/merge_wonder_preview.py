#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/终局奇观-20261228/merge_wonder_preview.py
把 6 台「终局奇观」（ROUND6~10 工业风主色 + 整机级稀疏焦点点缀 + 敦实底座 + 接口协调 + 连纹合并 + 邻接自动拼形基座）_work/<mid>/ 的产出合并成一份完全自包含的单文件 HTML 预览：
  预览/终局奇观-20261228/index.html
- 12 张渲染图以 data URI 内嵌（JPEG q86）；640 原图保持原尺寸，1280→1024，1600→1200
- 读取每台 animation.json 的 fx，在渲染图上按归一化矩形叠加 CSS 动画层（class="fx"）
- 页面级动画开关 + 尊重 prefers-reduced-motion；灯箱放大；总览缩略图复用内嵌图（不重复 data URI）
- 不改 _work/ 与 _shared/ 任何文件

跑法：python 预览/终局奇观-20261228/merge_wonder_preview.py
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
OUT_HTML = os.path.join(HERE, "index.html")

MIDS = [
    "aggregation_field",
    "molecular_reassembler",
    "void_distillation_tower",
    "bedrock_foundry",
    "spatial_compressor",
    "bedrock_forge",
]

ROLE_ZH = {
    "CONTROLLER": "中控台 K", "ITEM_IN": "物品进", "ITEM_OUT": "物品出",
    "FLUID_IN": "液体进", "FLUID_OUT": "液体出", "GAS": "气体口",
    "FE": "电力 FE", "STRESS": "应力输入",
}
ROLE_ORDER = ["CONTROLLER", "ITEM_IN", "ITEM_OUT", "FLUID_IN", "FLUID_OUT", "GAS", "FE", "STRESS"]

# 每台主题配色（来自各自 design.md 的配色章节 · ROUND6 工业风主色 + 稀疏焦点点缀）
THEME = {
    "aggregation_field": dict(acc="#3fe0e6", acc2="#ee9a3a", name="机床绿 · 电光青绕组环/场核点缀",
                              sw=["#3c6152", "#4c7865", "#3fe0e6", "#ee9a3a"]),
    "molecular_reassembler": dict(acc="#bd9cee", acc2="#d6a75c", name="搪瓷米白 · 铸铁灰 · 紫辉/星金点缀",
                                  sw=["#e7dcbd", "#736f5f", "#5a5f63", "#d6a75c"]),
    "void_distillation_tower": dict(acc="#4fd8e6", acc2="#ee8a3a", name="工业藏青 · 再沸器热橙 / 冷凝器冷青点缀",
                                    sw=["#31465c", "#405870", "#4fd8e6", "#ee8a3a"]),
    "bedrock_foundry": dict(acc="#eeb63c", acc2="#9a6fe6", name="耐火砖红 + 铸铁灰 · 熔池金橙/锭紫钢点缀",
                            sw=["#7d4032", "#9c5543", "#495057", "#eeb63c"]),
    "spatial_compressor": dict(acc="#2fd6c0", acc2="#8f4fd8", name="冷轧钢灰 · 场环青绿 / 注入器紫点缀",
                               sw=["#4e5963", "#85919b", "#2fd6c0", "#8f4fd8"]),
    "bedrock_forge": dict(acc="#ee8a2a", acc2="#4fc3e8", name="铸铁黑 · 炉火橙/淬火水蓝/装备靛蓝点缀",
                          sw=["#3b3530", "#6a6057", "#ee8a2a", "#4fc3e8"]),
}

# 每台设计要点（从各自 design.md「为什么这么设计」提炼，3~5 条 · ROUND6）
POINTS = {
    "aggregation_field": [
        "<b>压力塔居中 + 四角线圈塔围合</b>：中央 3×3 竖向压力塔贯穿 9 格（砧座 → 3×3×4 聚合腔 → 上压头 → 承压冠梁 → 高压作动筒），四角 2×2 超导约束线圈塔提供约束场。",
        "<b>y=4 场约束环</b>：12 格墨绿专属场环梁 <code>fb</code> 在四塔顶场发射罩之间围成一圈，内缘贴住聚合腔，把四角塔与中央塔箍成一体。",
        "<b>ROUND6 配色：机床绿主壳 + 整机级稀疏焦点（外露面加权 4.2%）</b>：机床绿烤漆 7 档 + 2×2 底纹 / 倒角亮边 / 加强筋 / 钢螺栓；电光青只出现在四角 <code>co</code> 每段上绕组环一道 + <code>em</code>/<code>pc</code> 顶小场核，琥珀橙只留 <code>ar</code> 压模底缘窄环（0.07%）；其余 11 件零亮色、无 2×2 小灯。",
        "<b>缩形退台底座（加厚）</b>：y=0 从 46 → 70 格 = 中央十字阶梯厚台 <code>ap</code> 19 格 + 宽墩/切角墩座 <code>ft</code> 40 格 + IN/OUT 正后方 <code>dz:olive</code> 4 格托座 + 7 接口，保留切角与局部留缝，不是整面平铺；ROUND7 物品接口由普通全方块底座托住、与机座连成一体；ROUND8 基座 <code>ap/ft</code> 补 conn 连纹合并成整片（跨格底纹/台阶线连续），去掉每格重复的螺栓/铭牌/检修盖；ROUND10 <code>ap/ft</code> 改为「邻接自动拼形」（interior/edge/corner/strip/end/single 六形状按同件四邻自动选形并旋转：连片内部平接成连续台面，台阶/切角只在整片外缘与转角，孤立单格恢复原雕形；ROUND9 平顶方块已回退）。",
        "<b>密闭实心、无玻璃</b>：正面顶层中央 <code>af</code> 为实心高温承压检修面板（厚螺栓盖板 + 铜加热引线），基岩在密闭腔内凝聚。",
    ],
    "molecular_reassembler": [
        "<b>中轴七层「星辉祭坛」</b>：基座 <code>mcr</code> → 谐振腔 <code>mrc</code> → 十字场环 <code>mfr</code> → 激光发射头 <code>mlh</code> → 聚焦聚能头 <code>mrl</code>（最高）；四角励磁柱 <code>mfc</code> + 晶冠 <code>mct</code> 构成约束场四极。",
        "<b>15 件专属件撑起核心造型</b>：13 件核心件 + 中央阶梯台座 <code>mpl</code> 与切角墩座 <code>mfo</code>；通用件只剩双气罐、管段、母排、电机、仪表等功能结构。",
        "<b>ROUND6 配色：搪瓷米白 + 铸铁灰主壳 + 焦点点缀（外露面加权 4.0%）</b>：主壳 raw 91.2%（瓷白 53.7% + 铸铁灰 37.5%）全走釉面/铸灰材质层次；星辉紫只在 <code>mfr</code> 场槽 + 四角 <code>mfc</code> 芯柱 / <code>mct</code> 晶柱，星金只在 <code>mrc</code> 赤道环带，冷青/星洋红各只留 4px 小点；其余 11 件零亮色。",
        "<b>缩形退台底座（加厚）</b>：y=0 从 41 → 61 格 = <code>mpl</code> 19 + <code>mfo</code> 12 + 瓷白桥道 <code>dz:porcelain</code> 24 + 6 端口，保留 20 格留缝成檐下阴影；ROUND7 在 IN/OUT 内侧各补 2 格瓷白全方块，前沿连成瓷白底座带；ROUND8 基座 <code>mpl/mfo</code> 补 conn 连纹合并成整片，<code>mrc/mcr</code> 去每格重复槽板/铆钉；ROUND10 <code>mpl/mfo</code> 改为「邻接自动拼形」（六形状自动选形+旋转：<code>mpl</code> 连片拼成带外缘台阶的十字大台座，12 座 <code>mfo</code> 互不相邻仍保留切角墩座雕形；ROUND9 平顶方块已回退）。",
        "<b>端口与设备一一对应</b>：FE → 电容柜 + 母排，STRESS → 电机 → 调谐器 → 传动轴，GAS → 配气歧管 → 双气罐，IN/OUT 上方各一只样品气闸舱。",
    ],
    "void_distillation_tower": [
        "<b>四段式高塔剪影（7×7×13）</b>：阶梯台座 → 5×5 再沸器/塔釜 → 七层 3×3 塔板柱 → 宽幅 5×5 冷凝器领圈 → 回流分配器/回流罐 → 塔顶帽 + 中央放空呼吸帽。",
        "<b>工艺语义自下而上</b>：热橙加热夹套带 + 燃烧火口 = 再沸器 <code>rb</code>（<code>fs</code> 小加热带）；冷青翅片带 = 冷凝器领圈 <code>cd</code>；品红只留塔顶 <code>vt</code> 2×2 气芯。",
        "<b>ROUND6 配色：工业藏青主壳 + 焦点点缀（外露面加权 3.2%）</b>：7 档藏青 + 骨白法兰棱（raw 82.4% + 14.5%，2×2 底纹 / 面板缝 / 加强箍）；热橙只在 <code>rb</code> 夹套带/火口 + <code>fs</code>，冷青只在 <code>cd</code> 4px 翅片带，品红仅在 <code>vt</code> 2×2；其余 11 件零亮色。",
        "<b>缩形退台底座（加厚，0 格 dz）</b>：y=0 从 24 → 42 格 = <code>vd_plinth</code> 25（5×5 承台补满 + 四翼）+ <code>vd_foot</code> 6 + 普通底座 <code>dz:steel</code> 4 格（IN/OUT 正后方 2 + 终端 K 左右两侧 (2,0,6)/(4,0,6) 2，前排连成一排）+ 7 端口，留 7 格缝；ROUND8 <code>pd/ft</code> 连纹合并，塔身 bs/tc/mn/cd/rf/vh/rp 去每格重复卡箍/盖板/铭牌；ROUND10 <code>pd/ft</code> 改为「邻接自动拼形」（六形状自动选形+旋转：<code>pd</code> 连片大台座内部平接、4px 低台边只在整片外缘与转角，孤立 <code>ft</code> 保留切角墩座雕形；ROUND9 平顶方块已回退；ROUND11 西侧进料立管 <code>rp</code> 改干净连续立管（去每格重复法兰箍/东支管短桩），顶部 (0,6,3) 新增专属件 <code>re</code> 进料弯头/回接段（底法兰 + 弯头体 + 东法兰盘）自然接回 <code>fs</code> 预热段与塔身）。",
        "<b>无观察窗</b>：塔板视镜位为实心人孔盖板段 <code>mn</code>；表盘、液位牌、放空帽顶口全部实心。",
    ],
    "bedrock_foundry": [
        "<b>13 格长熔铸线</b>：西端感应加热 + 耐火砖炉膛/烟囱 → 中部浸渍腔 + 双馏分储罐 + 真空锁 → 高架熔液流槽 → 浇注口 → 锭模盘 → 东端滚筒冷床，高度 6→2 逐级跌落。",
        "<b>熔池 / 流槽 / 浇口 / 热模整面外露于顶面</b>：26° 俯视即可看到熔池、熔液流道、浇包口与满模熔液，不依赖透明窗。",
        "<b>ROUND6 配色：耐火砖红 + 铸铁灰主壳 + 焦点点缀（外露面加权 3.5%）</b>：耐火砖红 56.0% + 铸铁灰 29.8%（错缝砖砌 / 砂铸底纹）；熔融金橙只在熔池/炉门/流槽/浇口/热模（<code>mh/th/ln/ps/pm/fc</code>），紫钢只在锭模里的锭（<code>mt</code> 8×8 / <code>rt</code> 6×6 + 侧面），星紫/息青仅 <code>dt</code> 液位计 2×2。",
        "<b>配色分区对应工艺分区</b>：熔炼/浸渍/浇注段低饱和耐火砖红，模铸/冷床段铸铁灰。",
        "<b>缩形退台底座（加厚）</b>：y=0 从 21 → 40 格 = 3 段条形承台 <code>bf_plinth</code> 18 + 墩座 <code>bf_foot</code> 10 + 接口托座 <code>dz:brick</code> 5 格 + 7 接口，仍留缝退台；ROUND8 <code>pl/ft</code> 及 fs/ic 连纹合并，炉膛/烟囱/腔体去每格重复螺栓/夹件；ROUND10 <code>bf_plinth/bf_foot</code> 改为「邻接自动拼形」（六形状自动选形+旋转：砖台连片内部平接、4px 退台与转角包角只在整片外缘，孤立铁墩保留切角雕形；ROUND9 平顶方块已回退）；无观察窗。",
    ],
    "spatial_compressor": [
        "<b>空间压缩 = 腔体 + 折叠环 + 冲头</b>：中央 3×3 四层压缩腔塔，上下两道 5×5 折叠场环，四角场环立柱连成方笼，塔顶为阶梯顶盖 + 压缩冲头 + 场聚焦冠。",
        "<b>四级退台体量（11×9×7）</b>：八角台阶机座 → 5×5 方笼 → 3×3 顶盖 → 1×1 顶冠；四角厂房立柱 <code>kj:porcelain</code> 与场环立柱 <code>sc_pylon</code> 形成内外两层竖向节奏。",
        "<b>ROUND6 配色：冷轧钢灰主壳 + 焦点点缀（外露面加权 3.9%）</b>：7 档冷轧钢灰 + 2×2 斜纹 / 镀锌底纹 / 折边 / 螺栓占外露 79.2%；青绿只在折叠场环 <code>sc_ring</code> 槽 + 顶 <code>sc_crown</code> 发射环，虚空紫仅 <code>sc_inject</code> 注入器；其余 12 件 0 青绿 / 0 紫，状态灯仅 <code>sc_hatch</code> 2×2。",
        "<b>缩形退台底座（加厚，0 格 dz）</b>：y=0 从 46 → 73 格 = 八角阶梯台座 <code>sc_plinth</code> 53（外圈加宽）+ L 形切角墩 <code>sc_foot</code> 12 + 前沿角 <code>dz:steel</code> 2 格 + 6 端口，保留切角与留缝；ROUND8 <code>sc_plinth/sc_foot/sc_field</code> 连纹重画，sc_wall/sc_ring/sc_dock/sc_pylon 去每格重复结构；ROUND10 <code>sc_plinth/sc_foot</code> 改为「邻接自动拼形」（六形状自动选形+旋转：台座连片拼成连续水平大台面（interior 整格全方块），4px 深 / 10px 高低台边与凸角两级台阶只在整片外缘与转角；两条短轨自动拼成整条连续墩座，孤立墩座保留切角雕形；ROUND9 平顶方块已回退）。",
        "<b>实心功能面、无观察窗</b>：正面 y=3 重型压紧检修门 <code>sc_hatch</code>，背面 y=3 场能回流散热门 <code>sc_sink</code>；15 件专属件为核心造型。",
    ],
    "bedrock_forge": [
        "<b>先是「厅」，再是一台机器</b>：9×7×6 三轴分区——左后热区（锻炉/排烟罩/烟囱/巨风箱）、中央作业区（基岩砧座/重砧/锤架立柱/吊锤横梁/落锤）、右与前方库存展示区（料架/工装架/淬火槽/护甲陈列台）。",
        "<b>重砧 + 落锤居中</b>：5 宽砧座 + 两柱 3 格高 + 5 格工字横梁 + 居中悬吊落锤构成门式框架，立柱外移到 x=3/7 让主/背视图都看得到砧面坯料与锤头。",
        "<b>炉火口可见</b>：炉火口嵌于炉体正面中央，石拱炭火两视角可见；炉体 → 排烟罩 → 烟囱三段退台是全机最高轮廓锚点。",
        "<b>ROUND6 配色：铸铁黑主壳 + 焦点点缀（外露面加权 3.1%）</b>：8 档铸铁黑（砂铸底纹 + 锻打高光）raw 92.0%；熔火橙只在 <code>mo</code> 炭火 / <code>fh</code> 窄送风槽 / <code>an</code> 坯料余温，淬火水蓝仅 <code>qu</code> 液面/水线，电光靛蓝仅 <code>ar</code> 装备本体 + <code>an</code> 4px 印记；其余 10 件零亮色、全机无 2×2 小灯。",
        "<b>缩形退台底座（加厚，0 格 dz）</b>：y=0 从 33 → 52 格 = 台座 <code>bfg_dais</code> 23 + 墩座 <code>bfg_foot</code> 18 + 普通底座 <code>dz:steel</code> 6 格（IN/OUT 侧方台垫 4 + 终端 K 左右两侧 (3,0,6)/(5,0,6) 2 格，前沿连成 7 格钢台垫）+ 5 接口，留 11 格缝；ROUND8 <code>bfg_dais/bfg_foot</code> 连纹合并，炉体/烟罩/风箱/砧座/料架/工装架/淬火槽去每格重复小件；ROUND10 <code>bfg_dais/bfg_foot</code> 改为「邻接自动拼形」（六形状自动选形+旋转：台座/墩座连片内部平接、退台与转角只在整片外缘，孤立墩座保留切角雕形；ROUND9 平顶方块已回退，终端 K 两侧 <code>dz:steel</code> 保留）；无观察窗。",
    ],
}

FX_BASE = {
    "glow": 2.6, "pulse": 2.0, "arc": 0.9, "beam": 1.8, "steam": 2.8, "bubble": 2.2,
    "ring": 2.0, "spin": 3.0, "spark": 1.6, "shimmer": 2.4, "flicker": 0.7,
}


def esc(s):
    return html.escape(str(s), quote=True)


def b64jpeg(path, max_w, quality=86):
    """PNG -> JPEG data URI；大图缩到 max_w 宽（保持正方形比例）。"""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True)
    return ("data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii"),
            im.width, im.height)


def norm_img_size(px):
    if px >= 1500:
        return 1200
    if px >= 1000:
        return 1024
    return px


def fx_html(fx_list):
    out = []
    for i, f in enumerate(fx_list):
        t = f.get("type", "glow")
        color = f.get("color", "#ffffff")
        op = float(f.get("opacity", 0.7))
        speed = max(float(f.get("speed", 1.0)), 0.15)
        dur = FX_BASE.get(t, 2.0) / speed
        dur = max(0.25, min(dur, 8.0))
        delay = (i * 0.37) % dur
        style = (
            "left:%.3f%%;top:%.3f%%;width:%.3f%%;height:%.3f%%;--c:%s;--op:%.2f;--dur:%.2fs;"
            "animation-delay:-%.2fs"
            % (f["x"] * 100, f["y"] * 100, f["w"] * 100, f["h"] * 100, color, op, dur, delay)
        )
        out.append(
            '<span class="fx fx-%s" data-type="%s" data-img="%s" style="%s" aria-hidden="true"></span>'
            % (esc(t), esc(t), esc(f.get("img", "main")), esc(style))
        )
    return "\n".join(out)


def short_desc(s, n=58):
    s = re.sub(r"\s+", "", s or "")
    return s if len(s) <= n else s[:n] + "…"


CSS = r"""
:root{--bg:#0d1013;--panel:#16181c;--panel2:#1b1f24;--line:#2a323b;--line2:#39444f;
  --tx:#e9edf0;--dim:#93a0ad;--dim2:#6f7b88;--acc:#d9a441;--acc2:#6fb3c9;
  --mono:Consolas,"Cascadia Mono","Courier New",monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:radial-gradient(1100px 520px at 15% -5%,#1a2731 0,transparent 60%),
  radial-gradient(900px 520px at 95% 0%,#2a1f1a 0,transparent 58%),var(--bg);
  color:var(--tx);font:14px/1.7 "Segoe UI","Microsoft YaHei","PingFang SC",system-ui,sans-serif;
  overflow-x:hidden}
a{color:inherit}
code{font-family:var(--mono);font-size:.92em;color:#e9dcc0;background:rgba(255,255,255,.055);
  padding:1px 5px;border-radius:3px}

/* ── 页面级星点背景 ── */
body::before{content:"";position:fixed;inset:-40% 0 0 0;pointer-events:none;z-index:0;
  background-image:
    radial-gradient(1.2px 1.2px at 12% 18%,rgba(200,230,255,.42),transparent 100%),
    radial-gradient(1px 1px at 38% 62%,rgba(255,240,210,.32),transparent 100%),
    radial-gradient(1.4px 1.4px at 71% 31%,rgba(190,235,240,.34),transparent 100%),
    radial-gradient(1px 1px at 86% 77%,rgba(220,210,255,.30),transparent 100%),
    radial-gradient(1px 1px at 55% 8%,rgba(255,255,255,.26),transparent 100%);
  background-size:460px 410px,380px 520px,560px 470px,430px 390px,510px 560px;
  animation:bgDrift 90s linear infinite}
@keyframes bgDrift{to{background-position:460px 410px,-380px 520px,560px -470px,-430px 390px,510px -560px}}

header.hero,nav.top,.wrap,footer{position:relative;z-index:1}

/* ── 顶部 ── */
header.hero{padding:38px 32px 26px;border-bottom:1px solid var(--line);
  background:linear-gradient(180deg,rgba(22,28,34,.88),rgba(13,16,19,.35))}
.hero-in{max-width:1480px;margin:0 auto}
.kicker{font-size:12px;letter-spacing:.22em;color:var(--acc);text-transform:uppercase;margin-bottom:8px}
h1{margin:0 0 10px;font-size:clamp(22px,3vw,34px);line-height:1.25;letter-spacing:.01em;
  background:linear-gradient(92deg,#f2f5f7 0%,#a8dbe8 46%,#e8bc77 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--dim);font-size:13.5px;max-width:1180px}
.badges{margin-top:14px;display:flex;flex-wrap:wrap;gap:8px}
.badge{font-size:12px;border:1px solid var(--line2);border-radius:20px;padding:2px 11px;color:var(--acc);background:rgba(0,0,0,.2)}
.badge.ok{color:#86d497}
.badge.cy{color:var(--acc2)}

/* ── 吸顶导航 ── */
nav.top{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:2px;flex-wrap:wrap;
  padding:7px 22px;background:rgba(11,14,17,.9);border-bottom:1px solid var(--line);
  backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
nav.top .brand{font-weight:700;font-size:13px;color:var(--acc);margin-right:10px;white-space:nowrap;text-decoration:none}
nav.top a.nl{text-decoration:none;font-size:12.5px;padding:4px 9px;border-radius:5px;border:1px solid transparent;color:var(--dim);white-space:nowrap}
nav.top a.nl:hover{color:var(--tx);border-color:var(--line);background:var(--panel)}
nav.top a.nl.active{color:var(--tx);border-color:var(--line2);background:var(--panel2)}
nav.top .sp{flex:1}
button.tgl{cursor:pointer;font:inherit;font-size:12.5px;color:var(--tx);background:var(--panel2);
  border:1px solid var(--line2);border-radius:20px;padding:4px 12px;display:inline-flex;align-items:center;gap:7px}
button.tgl:hover{border-color:var(--acc)}
button.tgl .dot{width:8px;height:8px;border-radius:50%;background:#86d497;box-shadow:0 0 8px #86d497}
body.no-anim button.tgl .dot{background:#6f7b88;box-shadow:none}
body.no-anim button.tgl{color:var(--dim)}

.wrap{max-width:1480px;margin:0 auto;padding:0 22px 70px}
h2.sec{margin:38px 0 14px;font-size:20px;border-left:4px solid var(--acc);padding-left:11px;display:flex;align-items:baseline;gap:10px}
h2.sec small{font-size:12.5px;color:var(--dim);font-weight:400;letter-spacing:.04em}

/* ── 总览对比带 ── */
.ov{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.ov-card{display:flex;flex-direction:column;text-decoration:none;background:var(--panel);
  border:1px solid var(--line);border-radius:10px;overflow:hidden;transition:transform .2s,border-color .2s,box-shadow .2s}
.ov-card:hover{transform:translateY(-3px);border-color:var(--acc);box-shadow:0 10px 26px rgba(0,0,0,.45),0 0 0 1px var(--acc) inset}
.ov-thumb{aspect-ratio:1/1;background:#16181c;display:flex;align-items:center;justify-content:center;overflow:hidden}
.ov-thumb img{width:100%;height:100%;object-fit:cover;display:block}
.ov-info{padding:9px 12px 11px;border-top:1px solid var(--line)}
.ov-info b{display:block;font-size:14px}
.ov-info .en{display:block;font-size:11px;color:var(--dim);margin-bottom:5px}
.ov-info .row{display:flex;align-items:center;gap:8px;font-size:11.5px;color:var(--dim);flex-wrap:wrap}
.ov-info .sz{color:var(--acc);font-weight:700;font-family:var(--mono)}
.ov-info .dots{display:inline-flex;gap:3px}
.ov-info .dots i{width:8px;height:8px;border-radius:50%;display:block;border:1px solid rgba(255,255,255,.18)}

/* ── 机器大卡片 ── */
section.machine{margin-top:34px;scroll-margin-top:54px;border-radius:14px;overflow:hidden;
  background:var(--panel);border:1px solid var(--line);
  box-shadow:0 0 0 1px rgba(255,255,255,.01) inset,0 18px 48px rgba(0,0,0,.35)}
section.machine::before{content:"";display:block;height:2px;
  background:linear-gradient(90deg,var(--acc) 0%,var(--acc2) 35%,transparent 85%);opacity:.85}
.chead{display:flex;align-items:center;gap:16px;padding:16px 22px 13px;background:linear-gradient(180deg,var(--panel2),var(--panel));border-bottom:1px solid var(--line)}
.cnum{font:800 40px/1 var(--mono);color:var(--acc);opacity:.28;letter-spacing:-.03em}
.ctitle{flex:1;min-width:0}
.ctitle h2{margin:0;font-size:clamp(19px,2.2vw,25px);line-height:1.3}
.ctitle .cen{font-size:12.5px;color:var(--dim);margin-top:2px}
.ctitle .cen code{margin-left:4px}
.csize{text-align:right;white-space:nowrap;border:1px solid var(--line2);border-radius:9px;padding:6px 13px;background:rgba(0,0,0,.22)}
.csize b{display:block;font:700 19px/1.2 var(--mono);color:var(--acc)}
.csize span{font-size:10.5px;color:var(--dim);letter-spacing:.08em}
.themebar{display:flex;align-items:center;gap:9px;flex-wrap:wrap;padding:8px 22px;border-bottom:1px solid var(--line);background:rgba(0,0,0,.16);font-size:12px;color:var(--dim)}
.themebar b{color:var(--tx);font-weight:600}
.themebar .sw{display:inline-flex;gap:4px}
.themebar .sw i{width:13px;height:13px;border-radius:3px;display:block;border:1px solid rgba(255,255,255,.2)}
.pitch{padding:12px 22px;margin:0;border-bottom:1px solid var(--line);font-size:13.5px;color:#cfd8df;
  background:linear-gradient(90deg,color-mix(in srgb,var(--acc) 9%,transparent),transparent 55%)}
.pitch b{color:var(--acc)}

/* ── 渲染图舞台 + 动画层 ── */
.views{display:grid;grid-template-columns:1fr 1fr;background:#16181c;border-bottom:1px solid var(--line)}
.view{margin:0;padding:10px 12px 12px;min-width:0}
.view+.view{border-left:1px solid var(--line)}
.view figcaption{font-size:11.5px;color:var(--dim);margin:0 2px 7px;display:flex;justify-content:space-between;gap:8px}
.view figcaption b{color:var(--tx);font-weight:600}
.view figcaption .e{color:var(--dim2);font-family:var(--mono);font-size:10.5px}
.stage{position:relative;width:100%;border-radius:10px;overflow:hidden;background:#16181c;
  border:1px solid #232830;cursor:zoom-in;line-height:0}
.stage img{width:100%;height:auto;display:block;user-select:none;-webkit-user-drag:none}
.stage::after{content:"点击放大";position:absolute;right:8px;bottom:8px;z-index:6;font-size:11px;
  color:#dfe7ee;background:rgba(10,13,16,.72);border:1px solid var(--line2);border-radius:5px;
  padding:1px 7px;opacity:0;transition:opacity .2s;line-height:1.6;pointer-events:none}
.stage:hover::after{opacity:1}
.stage:hover{border-color:var(--line2)}

/* ── fx 动画层（容器与 img 同宽高） ── */
.fx{position:absolute;pointer-events:none;mix-blend-mode:screen;z-index:3;opacity:var(--op,.7);
  color:var(--c,#fff);animation-duration:var(--dur,2s);animation-timing-function:ease-in-out;
  animation-iteration-count:infinite;animation-fill-mode:both;transition:opacity .35s}
.fx-glow{background:radial-gradient(closest-side,currentColor 0%,transparent 100%);filter:blur(1.5px);animation-name:fxGlow}
@keyframes fxGlow{0%,100%{opacity:calc(var(--op,.7)*.32);transform:scale(.9)}50%{opacity:var(--op,.7);transform:scale(1.08)}}
.fx-pulse{background:radial-gradient(ellipse at center,currentColor 0%,transparent 78%);animation-name:fxPulse}
@keyframes fxPulse{0%,100%{opacity:calc(var(--op,.7)*.22);transform:scale(.87)}45%{opacity:var(--op,.7);transform:scale(1.06)}60%{opacity:calc(var(--op,.7)*.62);transform:scale(1.02)}}
.fx-shimmer{background:linear-gradient(105deg,transparent 30%,currentColor 48%,transparent 66%);
  background-size:260% 100%;background-repeat:no-repeat;filter:blur(.5px);
  animation-name:fxShimmer}
@keyframes fxShimmer{0%{background-position:0% 0;opacity:calc(var(--op,.7)*.15)}22%,72%{opacity:var(--op,.7)}100%{background-position:100% 0;opacity:calc(var(--op,.7)*.15)}}
.fx-steam{background:radial-gradient(ellipse at 50% 75%,currentColor 0%,transparent 62%);filter:blur(2px);animation-name:fxSteamA}
.fx-steam::before,.fx-steam::after{content:"";position:absolute;width:55%;height:55%;border-radius:50%;
  background:radial-gradient(circle,currentColor 0%,transparent 68%);filter:blur(2.5px);opacity:0;
  animation-duration:var(--dur,2.8s);animation-iteration-count:infinite;animation-timing-function:ease-out}
.fx-steam::before{left:16%;bottom:16%;animation-name:fxSteamB;animation-delay:calc(var(--dur,2.8s)*-.33)}
.fx-steam::after{left:46%;bottom:8%;width:46%;height:46%;animation-name:fxSteamC;animation-delay:calc(var(--dur,2.8s)*-.66)}
@keyframes fxSteamA{0%,100%{opacity:calc(var(--op,.6)*.32);transform:translateY(4%) scale(.95)}50%{opacity:var(--op,.6);transform:translateY(-6%) scale(1.06)}}
@keyframes fxSteamB{0%{opacity:0;transform:translate(0,10%) scale(.6)}30%{opacity:calc(var(--op,.6)*.85)}100%{opacity:0;transform:translate(-18%,-72%) scale(1.5)}}
@keyframes fxSteamC{0%{opacity:0;transform:translate(0,10%) scale(.55)}30%{opacity:calc(var(--op,.6)*.75)}100%{opacity:0;transform:translate(22%,-88%) scale(1.6)}}
.fx-flicker{background:radial-gradient(closest-side,currentColor 0%,transparent 78%);filter:blur(1.2px);
  animation-name:fxFlicker;animation-timing-function:linear}
@keyframes fxFlicker{0%{opacity:var(--op,.75);transform:scale(1) translateX(0)}
  12%{opacity:calc(var(--op,.75)*.45);transform:scale(.94) translateX(-1.5%)}
  23%{opacity:var(--op,.75);transform:scale(1.05) translateX(1%)}
  37%{opacity:calc(var(--op,.75)*.6);transform:scale(.97) translateX(-1%)}
  49%{opacity:calc(var(--op,.75)*.95);transform:scale(1.03) translateX(1.5%)}
  63%{opacity:calc(var(--op,.75)*.4);transform:scale(.92) translateX(0)}
  78%{opacity:var(--op,.75);transform:scale(1.04) translateX(-1%)}
  100%{opacity:var(--op,.75);transform:scale(1) translateX(0)}}
.fx-bubble{overflow:hidden;border-radius:6px}
.fx-bubble::before,.fx-bubble::after{content:"";position:absolute;inset:-30% 0 0 0;
  background-repeat:no-repeat;opacity:var(--op,.7);
  background-image:radial-gradient(circle,currentColor 0 12%,transparent 14%),
    radial-gradient(circle,currentColor 0 9%,transparent 11%),
    radial-gradient(circle,currentColor 0 14%,transparent 16%);
  background-size:12% 12%,9% 9%,14% 14%;background-position:18% 100%,52% 100%,80% 100%;
  animation-duration:var(--dur,2.2s);animation-iteration-count:infinite;animation-timing-function:linear}
.fx-bubble::before{animation-name:fxBubbleRise}
.fx-bubble::after{background-position:35% 100%,66% 100%,90% 100%;
  background-size:8% 8%,13% 13%,7% 7%;animation-name:fxBubbleRise;animation-delay:calc(var(--dur,2.2s)*-.5)}
@keyframes fxBubbleRise{0%{transform:translateY(28%);opacity:0}15%{opacity:var(--op,.7)}75%{opacity:calc(var(--op,.7)*.6)}100%{transform:translateY(-42%);opacity:0}}
.fx-ring{border:2px solid currentColor;border-radius:50%;
  background:radial-gradient(circle,transparent 52%,currentColor 72%,transparent 84%);
  filter:drop-shadow(0 0 3px currentColor);animation-name:fxRing;animation-timing-function:cubic-bezier(.2,.6,.4,1)}
@keyframes fxRing{0%{opacity:0;transform:scale(.25)}25%{opacity:var(--op,.7)}100%{opacity:0;transform:scale(1.18)}}
.fx-spin{border-radius:50%;background:conic-gradient(from 0deg,transparent 0 48%,currentColor 72%,transparent 86%);
  -webkit-mask:radial-gradient(circle,transparent 34%,#000 42%,#000 82%,transparent 92%);
  mask:radial-gradient(circle,transparent 34%,#000 42%,#000 82%,transparent 92%);
  filter:blur(.4px);animation-name:fxSpin;animation-timing-function:linear}
@keyframes fxSpin{0%{transform:rotate(0);opacity:var(--op,.7)}50%{opacity:calc(var(--op,.7)*.65)}100%{transform:rotate(360deg);opacity:var(--op,.7)}}
.fx-arc{border-radius:4px;filter:blur(.4px) drop-shadow(0 0 2px currentColor);
  background:linear-gradient(100deg,transparent 25%,currentColor 42%,transparent 46%,transparent 54%,currentColor 60%,transparent 76%);
  animation-name:fxArc;animation-timing-function:steps(2,end)}
@keyframes fxArc{0%{opacity:0;transform:translateX(-1px) scaleY(.9)}
  10%{opacity:var(--op,.8);transform:translateX(1px) scaleY(1.05)}
  20%{opacity:calc(var(--op,.8)*.3);transform:translateX(-1px)}
  35%{opacity:var(--op,.8);transform:translateX(1.5px) scaleY(.95)}
  50%{opacity:0;transform:translateX(0)}
  60%{opacity:calc(var(--op,.8)*.8);transform:translateX(-1.5px) scaleY(1.08)}
  75%{opacity:var(--op,.8);transform:translateX(1px)}85%,100%{opacity:0;transform:translateX(0)}}
.fx-beam{filter:blur(1px);
  background:linear-gradient(90deg,transparent 0%,currentColor 38%,currentColor 50%,currentColor 62%,transparent 100%);
  background-size:220% 100%;background-repeat:no-repeat;
  -webkit-mask-image:linear-gradient(to bottom,transparent,#000 25%,#000 75%,transparent);
  mask-image:linear-gradient(to bottom,transparent,#000 25%,#000 75%,transparent);
  animation-name:fxBeam;animation-timing-function:ease-in-out}
@keyframes fxBeam{0%,100%{background-position:0% 0;opacity:calc(var(--op,.6)*.25)}50%{background-position:100% 0;opacity:var(--op,.6)}}
.fx-spark::before,.fx-spark::after{content:"";position:absolute;width:9%;height:9%;border-radius:50%;
  background:radial-gradient(circle,currentColor 0 45%,transparent 70%);box-shadow:0 0 6px 1px currentColor;
  opacity:0;animation-duration:var(--dur,1.6s);animation-iteration-count:infinite;animation-timing-function:ease-out}
.fx-spark::before{left:20%;bottom:30%;animation-name:fxSparkA}
.fx-spark::after{left:65%;bottom:20%;animation-name:fxSparkB;animation-delay:calc(var(--dur,1.6s)*-.45)}
@keyframes fxSparkA{0%{opacity:0;transform:translate(0,0) scale(.4)}12%{opacity:var(--op,.85)}60%{opacity:calc(var(--op,.85)*.7);transform:translate(-40%,-60%) scale(1)}100%{opacity:0;transform:translate(-90%,-110%) scale(.3)}}
@keyframes fxSparkB{0%{opacity:0;transform:translate(0,0) scale(.4)}15%{opacity:var(--op,.85)}65%{opacity:calc(var(--op,.85)*.6);transform:translate(50%,-55%) scale(1)}100%{opacity:0;transform:translate(100%,-120%) scale(.3)}}

/* 动画关闭（按钮） */
body.no-anim .fx{opacity:0!important;animation:none!important}
body.no-anim .fx::before,body.no-anim .fx::after{animation:none!important;opacity:0!important}
body.no-anim::before{animation:none!important}
body.no-anim .stage::after{content:"点击放大（动画已关）"}

/* ── 卡片正文 ── */
.body{padding:14px 22px 20px}
.grid2{display:grid;grid-template-columns:1.15fr 1fr;gap:18px}
.box{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:12px 15px;min-width:0}
.box h4{margin:0 0 8px;font-size:13px;color:var(--acc);letter-spacing:.05em;font-weight:700}
.sig{margin:0 0 10px;font-size:13px;color:#cfd8df}
.pts{margin:0;padding:0;list-style:none;counter-reset:pt}
.pts li{counter-increment:pt;position:relative;padding:5px 0 5px 28px;font-size:13px;color:#d5dde4;border-top:1px dashed rgba(255,255,255,.07)}
.pts li:first-child{border-top:none}
.pts li::before{content:counter(pt);position:absolute;left:0;top:8px;width:18px;height:18px;border-radius:50%;
  font:700 11px/18px var(--mono);text-align:center;color:#0d1013;background:var(--acc)}
.pts li b{color:#f3f6f8}
.meta{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.pill{font-size:11.5px;border:1px solid var(--line2);border-radius:20px;padding:1px 9px;color:var(--dim);white-space:nowrap}
.pill b{color:var(--tx);font-weight:600}
.roles{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.role{display:inline-flex;align-items:baseline;gap:5px;font-size:11.5px;border-radius:6px;padding:2px 8px;
  border:1px solid var(--line2);background:rgba(0,0,0,.22);color:#d6dee5}
.role i{font-style:normal;font-family:var(--mono);font-size:10.5px;color:var(--dim)}
.role b{font-weight:600}
.role-ITEM_IN{border-color:#3c6b4a;color:#9fe0b0}
.role-ITEM_OUT{border-color:#6b5a2e;color:#ecd08a}
.role-FLUID_IN,.role-FLUID_OUT{border-color:#2f5a6c;color:#9cd4e8}
.role-GAS{border-color:#5a4a78;color:#c9b5ef}
.role-FE{border-color:#75622c;color:#f0d07a}
.role-STRESS{border-color:#75452c;color:#f0aa7a}
.role-CONTROLLER{border-color:#4a5561;color:#c9d3dc}
.pal{margin:0;font-size:12.5px;color:#c2ccd6;line-height:1.65}
.spec-head{display:flex;align-items:baseline;gap:10px;margin:16px 0 8px;font-size:13px;color:var(--acc);font-weight:700;letter-spacing:.05em}
.spec-head small{color:var(--dim);font-weight:400;letter-spacing:0}
.spgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(265px,1fr));gap:8px}
.sp{display:flex;gap:9px;align-items:flex-start;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:7px 10px;min-width:0}
.sp-tok{flex:0 0 auto;min-width:42px;text-align:center;font:700 12px/1.7 var(--mono);color:#0d1013;
  background:linear-gradient(180deg,var(--acc),var(--acc2));border-radius:5px;padding:1px 5px}
.sp-main{min-width:0;flex:1}
.sp-zh{font-size:13px;font-weight:600;color:#eef2f5;line-height:1.4}
.sp-en{font-weight:400;font-size:11px;color:var(--dim2);margin-left:5px}
.sp-pid{font:11px/1.5 var(--mono);color:var(--acc2)}
.sp-desc{font-size:11.5px;color:var(--dim);line-height:1.5;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
details.more{margin-top:14px;border-top:1px dashed var(--line);padding-top:8px;font-size:12px}
details.more summary{cursor:pointer;color:var(--dim);font-size:12.5px;user-select:none}
details.more summary:hover{color:var(--tx)}
details.more pre{margin:8px 0 0;background:#0c0f12;border:1px solid var(--line);border-radius:8px;
  padding:10px 12px;font:11px/1.45 var(--mono);color:#c3ced8;overflow:auto;max-height:360px;white-space:pre}
details.more p{margin:8px 0 0;color:var(--dim);font-size:12px}

footer{border-top:1px solid var(--line);padding:22px 32px 34px;color:var(--dim2);font-size:12px;text-align:center}

/* ── 灯箱 ── */
#lb{position:fixed;inset:0;z-index:60;display:none;align-items:center;justify-content:center;flex-direction:column;
  background:rgba(7,9,11,.93);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);padding:18px}
#lb.open{display:flex}
#lb-body{width:min(88vmin,1080px);max-width:96vw}
#lb-body .stage{cursor:default;width:100%;border-color:var(--line2);box-shadow:0 24px 80px rgba(0,0,0,.7)}
#lb-body .stage::after{content:none!important}
#lb-cap{margin-top:10px;color:var(--dim);font-size:13px;text-align:center;max-width:900px}
#lb-close{position:absolute;top:14px;right:18px;width:38px;height:38px;border-radius:50%;cursor:pointer;
  background:var(--panel2);border:1px solid var(--line2);color:var(--tx);font-size:19px;line-height:1}
#lb-close:hover{border-color:var(--acc);color:var(--acc)}
body.lb-open{overflow:hidden}

@media(max-width:1000px){
  .grid2{grid-template-columns:1fr}
  .views{grid-template-columns:1fr}
  .view+.view{border-left:none;border-top:1px solid var(--line)}
}
@media(max-width:640px){
  header.hero{padding:24px 15px 18px}
  .wrap{padding:0 12px 50px}
  nav.top{padding:6px 10px}
  nav.top a.nl{font-size:11.5px;padding:3px 7px}
  .chead{padding:12px 14px 10px;gap:10px}
  .cnum{font-size:28px}
  .csize b{font-size:15px}
  .themebar,.pitch,.body{padding-left:14px;padding-right:14px}
  .view{padding:8px}
  .spgrid{grid-template-columns:1fr}
  .ov{grid-template-columns:repeat(2,1fr)}
}

/* 减少动效：CSS 级兜底（即使按钮被切回开，也不动） */
@media (prefers-reduced-motion: reduce){
  html{scroll-behavior:auto}
  .fx,.fx::before,.fx::after{animation:none!important}
  .fx{opacity:0!important}
  body::before{animation:none!important}
  .ov-card{transition:none}
}
"""

JS = r"""
(function(){
  var reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var animOn = !reduce;
  var btn = document.getElementById('anim-toggle');
  var lab = document.getElementById('anim-label');
  function apply(){
    document.body.classList.toggle('no-anim', !animOn);
    if(lab) lab.textContent = animOn ? '动画：开' : '动画：关';
    if(btn) btn.setAttribute('aria-pressed', animOn ? 'true' : 'false');
  }
  apply();
  if(btn){
    btn.addEventListener('click', function(){ animOn = !animOn; apply(); });
  }
  /* 总览缩略图：克隆同一张内嵌图，不重复 data URI */
  document.querySelectorAll('[data-thumb]').forEach(function(el){
    var src = document.getElementById(el.getAttribute('data-thumb'));
    if(src){
      var im = src.cloneNode(false);
      im.removeAttribute('id');
      im.removeAttribute('loading');
      im.removeAttribute('decoding');
      el.appendChild(im);
    }
  });
  /* 灯箱 */
  var lb = document.getElementById('lb');
  var lbBody = document.getElementById('lb-body');
  var lbCap = document.getElementById('lb-cap');
  var lbClose = document.getElementById('lb-close');
  function openLb(st){
    lbBody.innerHTML = '';
    var c = st.cloneNode(true);
    c.style.cursor = 'default';
    lbBody.appendChild(c);
    lbCap.textContent = st.getAttribute('data-caption') || '';
    lb.classList.add('open');
    document.body.classList.add('lb-open');
  }
  function closeLb(){
    lb.classList.remove('open');
    document.body.classList.remove('lb-open');
    lbBody.innerHTML = '';
  }
  document.querySelectorAll('.stage').forEach(function(st){
    st.setAttribute('role','button');
    st.setAttribute('tabindex','0');
    st.addEventListener('click', function(){ openLb(st); });
    st.addEventListener('keydown', function(e){
      if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); openLb(st); }
    });
  });
  lb.addEventListener('click', function(e){ if(e.target === lb || e.target === lbBody || e.target === lbCap) closeLb(); });
  if(lbClose) lbClose.addEventListener('click', closeLb);
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape') closeLb(); });
  /* 导航高亮 */
  var links = Array.prototype.slice.call(document.querySelectorAll('nav.top a.nl[href^="#"]'));
  var map = {};
  links.forEach(function(a){ map[a.getAttribute('href').slice(1)] = a; });
  if('IntersectionObserver' in window){
    var io = new IntersectionObserver(function(ents){
      ents.forEach(function(en){
        if(en.isIntersecting){
          links.forEach(function(a){ a.classList.remove('active'); });
          var a = map[en.target.id];
          if(a) a.classList.add('active');
        }
      });
    }, {rootMargin:'-45% 0px -50% 0px', threshold:0});
    Object.keys(map).forEach(function(id){
      var el = document.getElementById(id);
      if(el) io.observe(el);
    });
  }
})();
"""


def build():
    data = []
    total_fx = 0
    for mid in MIDS:
        d = os.path.join(HERE, "_work", mid)
        mj = json.load(open(os.path.join(d, "machine.json"), encoding="utf-8"))
        sj = json.load(open(os.path.join(d, "out", "summary.json"), encoding="utf-8"))
        aj = json.load(open(os.path.join(d, "animation.json"), encoding="utf-8"))
        design = ""
        dp = os.path.join(d, "design.md")
        if os.path.isfile(dp):
            design = open(dp, encoding="utf-8").read()
        fx = aj.get("fx", [])
        total_fx += len(fx)

        views = {}
        for k in ("main", "back"):
            vp = os.path.join(d, "out", "%s_%s.png" % (mid, k))
            if os.path.isfile(vp):
                from PIL import Image
                with Image.open(vp) as im:
                    w = im.width
                views[k] = b64jpeg(vp, norm_img_size(w), quality=86)
            else:
                views[k] = ("", 0, 0)
        data.append(dict(mid=mid, mj=mj, sj=sj, fx=fx, views=views, design=design))

    total_special = sum(len(x["sj"].get("special_parts", [])) for x in data)
    total_solid = sum(x["sj"].get("stats", {}).get("n_solid", 0) for x in data)
    total_boxes = sum(x["sj"].get("stats", {}).get("n_boxes", 0) for x in data)
    total_views = sum(1 for x in data for k in ("main", "back") if x["views"].get(k))

    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>")
    A.append("<meta name='viewport' content='width=device-width,initial-scale=1'>")
    A.append("<title>机械动力：工法 · 终局奇观六机 · ROUND10 工业风 + 稀疏焦点点缀 + 邻接自动拼形基座（2026-12-28）</title>")
    A.append("<style>%s</style></head><body>" % CSS)

    # ── Hero ──
    A.append("<header class='hero'><div class='hero-in'>")
    A.append("<div class='kicker'>Create : Engineering Works · Endgame Wonders · Round 10 · Industrial Shell + Focal Accents + Neighbor-Merged Shaped Base</div>")
    A.append("<h1>机械动力：工法 · 终局奇观六机 · ROUND10 工业风 + 稀疏焦点点缀 + 邻接自动拼形基座（2026-12-28）</h1>")
    A.append("<div class='sub'>六台终局奇观机器的只读预览（ROUND6/7：主壳低饱和工业风——机床绿 / 搪瓷米白+铸铁灰 / 工业藏青 / 耐火砖红+铸铁灰 / 冷轧钢灰 / 铸铁黑；大胆点缀色收为整机级 1~2 个焦点区，整机外露面加权仅 3.0~4.2%；y=0 退台分段底座加厚到 40~73 格，IN/OUT 端口后方/侧方补普通全方块底座托座；ROUND8 基座带 conn 连纹合并成整片、多格件去掉每格重复的螺栓/铭牌/卡箍等细节；ROUND10 特殊基座件改为「邻接自动拼形」（按同种件四邻自动选 interior/edge/corner/strip/end/single 六形状并旋转：连片内部平接成整片台面，台阶/切角只在整片外缘与转角，孤立单格保留原雕形），锻造台终端 K 左右两侧补普通全方块）：每台由 <code>machine.json</code> + <code>parts.py</code> + "
             "<code>animation.json</code> 驱动渲染，页面内嵌全部 12 张主/背视图，并按 <code>animation.json</code> 的归一化矩形叠加 CSS 动效层。"
             "只读预览（未改 src / 未构建 / 未部署 / 未 commit）。</div>")
    A.append("<div class='badges'>"
             "<span class='badge ok'>完成 6 / 6 台</span>"
             "<span class='badge'>内嵌渲染图 %d 张</span>"
             "<span class='badge cy'>专属特殊件 %d 件</span>"
             "<span class='badge'>动画层 fx %d 个</span>"
             "<span class='badge'>总非空气格 %d · 模型盒子 %d</span>"
             "<span class='badge ok'>单文件自包含 · 0 外链</span>"
             "</div></div></header>" % (total_views, total_special, total_fx, total_solid, total_boxes))

    # ── Nav ──
    nav = ["<nav class='top'><a class='brand' href='#top'>工法 · 终局奇观</a>",
           "<a class='nl' href='#overview'>总览</a>"]
    for i, x in enumerate(data):
        nav.append("<a class='nl' href='#m-%s'>%02d %s</a>" % (x["mid"], i + 1, esc(x["mj"]["zh"])))
    nav.append("<span class='sp'></span>")
    nav.append("<button class='tgl' id='anim-toggle' type='button' aria-pressed='true' title='页面级动画开关（fx 动效层与星点背景）'>"
               "<span class='dot'></span><span id='anim-label'>动画：开</span></button></nav>")
    A.append("".join(nav))

    A.append("<div class='wrap'>")

    # ── 总览对比带 ──
    A.append("<h2 class='sec' id='overview'>总览对比 <small>6 台 · 点击卡片跳转</small></h2>")
    A.append("<div class='ov'>")
    for i, x in enumerate(data):
        mj, sj = x["mj"], x["sj"]
        st = sj.get("stats", {})
        size = st.get("size", [0, 0, 0])  # [sx, sy, sz] -> 展示 x×z×y
        th = THEME[x["mid"]]
        sps = sj.get("special_parts", [])
        sw = "".join("<i style='background:%s' title='%s'></i>" % (c, c) for c in th["sw"])
        A.append(
            "<a class='ov-card' href='#m-%s' style='--acc:%s;--acc2:%s'>"
            "<div class='ov-thumb' data-thumb='img-%s-main'></div>"
            "<div class='ov-info'><b>%s</b><span class='en'>%s</span>"
            "<div class='row'><span class='sz'>%d×%d×%d</span>"
            "<span>专属件 %d</span><span>fx %d</span>"
            "<span class='dots'>%s</span></div></div></a>"
            % (x["mid"], th["acc"], th["acc2"], x["mid"], esc(mj["zh"]), esc(mj["en"]),
               size[0], size[2], size[1], len(sps), len(x["fx"]), sw)
        )
    A.append("</div>")

    # ── 每台机器大卡片 ──
    for i, x in enumerate(data):
        mid, mj, sj, fx = x["mid"], x["mj"], x["sj"], x["fx"]
        st = sj.get("stats", {})
        size = st.get("size", [0, 0, 0])
        roles = st.get("roles", {})
        sps = sj.get("special_parts", [])
        th = THEME[mid]
        zh = mj["zh"]
        fx_main = [f for f in fx if f.get("img", "main") == "main"]
        fx_back = [f for f in fx if f.get("img") == "back"]

        A.append("<section class='machine' id='m-%s' data-mid='%s' style='--acc:%s;--acc2:%s'>"
                 % (mid, mid, th["acc"], th["acc2"]))
        # 卡片头
        A.append("<div class='chead'><div class='cnum'>%02d</div>"
                 "<div class='ctitle'><h2>%s</h2><div class='cen'>%s · <code>%s</code></div></div>"
                 "<div class='csize'><b>%d×%d×%d</b><span>x × z × y</span></div></div>"
                 % (i + 1, esc(zh), esc(mj.get("en", "")), esc(mid), size[0], size[2], size[1]))
        sw = "".join("<i style='background:%s' title='%s'></i>" % (c, c) for c in th["sw"])
        A.append("<div class='themebar'><b>主题配色</b><span>%s</span><span class='sw'>%s</span>"
                 "<span>· 尺寸 x×z×y <b>%d×%d×%d</b>（<code>stats.size</code>=[%d,%d,%d] 为 x,y,z）</span>"
                 "<span>· 动画层 <b>%d</b> 个</span></div>"
                 % (esc(th["name"]), sw, size[0], size[2], size[1], size[0], size[1], size[2], len(fx)))
        A.append("<p class='pitch'><b>定位</b>　%s</p>" % esc(mj.get("pitch", "")))

        # 渲染图（main / back）
        A.append("<div class='views'>")
        for k, lab_b, lab_e, fxs in (
            ("main", "主视图", "前右 3/4 · az=45° el=26°", fx_main),
            ("back", "背视图", "后左 3/4 · az=135° el=22°", fx_back),
        ):
            uri, iw, ih = x["views"].get(k, ("", 0, 0))
            cap = "%s · %s（%s）· fx %d" % (zh, lab_b, lab_e, len(fxs))
            A.append("<figure class='view'><figcaption><span><b>%s</b>　%s</span><span class='e'>fx × %d</span></figcaption>"
                     % (lab_b, lab_e, len(fxs)))
            if uri:
                A.append("<div class='stage' data-caption='%s'>" % esc(cap))
                A.append("<img id='img-%s-%s' src='%s' alt='%s %s' width='%d' height='%d'>"
                         % (mid, k, uri, esc(zh), lab_b, iw, ih))
                A.append(fx_html(fxs))
                A.append("</div>")
            else:
                A.append("<div class='ph'>缺图：%s %s</div>" % (esc(mid), lab_b))
            A.append("</figure>")
        A.append("</div>")

        # 正文
        A.append("<div class='body'>")
        A.append("<div class='grid2'>")
        # 左：签名 + 设计要点
        A.append("<div class='box'><h4>核心设计要点</h4>")
        if mj.get("signature"):
            A.append("<p class='sig'><b>签名剪影：</b>%s</p>" % esc(mj["signature"]))
        A.append("<ol class='pts'>")
        for p in POINTS[mid]:
            A.append("<li>%s</li>" % p)
        A.append("</ol></div>")

        # 右：规格 / 端口 / 配色
        A.append("<div class='box'><h4>规格 · 端口 · 配色</h4>")
        A.append("<div class='meta'>"
                 "<span class='pill'>尺寸 <b>%d×%d×%d</b></span>"
                 "<span class='pill'>非空气 <b>%d</b> 格</span>"
                 "<span class='pill'>模型盒 <b>%d</b></span>"
                 "<span class='pill'>几何分量 <b>%s</b>（悬空 %s）</span>"
                 "<span class='pill'>专属件 <b>%d</b></span>"
                 "<span class='pill'>fx <b>%d</b></span>"
                 "</div>"
                 % (size[0], size[2], size[1], st.get("n_solid", 0), st.get("n_boxes", 0),
                    st.get("n_geo_components", "—"), st.get("n_geo_floating", 0), len(sps), len(fx)))
        rl = []
        for r in ROLE_ORDER:
            if r in roles:
                coords = " ".join("(%d,%d,%d)" % tuple(p) for p in roles[r])
                rl.append("<span class='role role-%s'><b>%s</b><i>%s</i></span>"
                          % (r, esc(ROLE_ZH.get(r, r)), coords))
        A.append("<div class='roles'>%s</div>" % "".join(rl))
        A.append("<div class='spec-head' style='margin-top:4px'>配色说明</div>")
        A.append("<p class='pal'>%s</p>" % esc(mj.get("palette", "")))
        A.append("</div>")
        A.append("</div>")  # grid2

        # 专属件
        A.append("<div class='spec-head'>专属特殊件 <small>%d 件 · token / 中文名 / 英文名 / id / 用途</small></div>" % len(sps))
        A.append("<div class='spgrid'>")
        for sp in sps:
            desc = sp.get("desc", "") or ""
            A.append("<div class='sp' title='%s'><span class='sp-tok'>%s</span><div class='sp-main'>"
                     "<div class='sp-zh'>%s<span class='sp-en'>%s</span></div>"
                     "<div class='sp-pid'>%s</div><div class='sp-desc'>%s</div></div></div>"
                     % (esc(desc), esc(sp.get("token", "")), esc(sp.get("zh", "")), esc(sp.get("en", "")),
                        esc(sp.get("pid", "")), esc(short_desc(desc, 62))))
        A.append("</div>")

        # 折叠：层图 layout / notes
        if mj.get("layout"):
            A.append("<details class='more'><summary>层图 layout（点击展开）</summary><pre>%s</pre></details>"
                     % esc(mj["layout"]))
        if mj.get("notes"):
            A.append("<details class='more'><summary>备注 notes（点阵布局 / 端口距离）</summary><p>%s</p></details>"
                     % esc(mj["notes"]))
        if x["design"]:
            A.append("<details class='more'><summary>design.md 原文（点击展开）</summary><pre>%s</pre></details>"
                     % esc(x["design"]))
        A.append("</div></section>")

    A.append("</div>")  # wrap
    A.append("<footer>机械动力：工法 · 终局奇观六机 · ROUND10 工业风 + 稀疏焦点点缀 + 邻接自动拼形基座（2026-12-28）· 由 "
             "<code>预览/终局奇观-20261228/merge_wonder_preview.py</code> 生成 · "
             "单文件自包含（内嵌 JPEG %d 张 · 动画层 %d 个 · 0 外链）</footer>" % (total_views, total_fx))

    # 灯箱
    A.append("<div id='lb' role='dialog' aria-modal='true' aria-label='放大预览'>"
             "<button id='lb-close' type='button' aria-label='关闭'>×</button>"
             "<div id='lb-body'></div><div id='lb-cap'></div></div>")
    A.append("<script>%s</script>" % JS)
    A.append("</body></html>")

    doc = "\n".join(A)
    with open(OUT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)

    # ── 自检 ──
    n_fx = len(re.findall(r'class="fx fx-', doc))
    n_fx_attr = len(re.findall(r'data-type="', doc))
    n_img = len(re.findall(r"data:image/", doc))
    n_http = len(re.findall(r"https?://", doc))
    n_src = len(re.findall(r"<script[^>]+src=", doc))
    n_link = len(re.findall(r"<link\b", doc))
    n_import = len(re.findall(r"@import|url\(", doc))
    mids_ok = [m for m in MIDS if ("id='m-%s'" % m) in doc]
    size_b = os.path.getsize(OUT_HTML)
    print("OK -> %s" % OUT_HTML)
    print("bytes=%d (%.2f MB)  fx_in_html=%d (json=%d)  fx_attr=%d  data_uri=%d  machines=%d  http=%d  script_src=%d  link=%d  css_url=%d"
          % (size_b, size_b / 1048576.0, n_fx, total_fx, n_fx_attr, n_img, len(mids_ok), n_http, n_src, n_link, n_import))
    assert n_fx == total_fx, "fx count mismatch"
    assert n_img == 12, "embedded image count != 12"
    assert n_http == 0 and n_src == 0 and n_link == 0 and n_import == 0, "external reference found"
    assert len(mids_ok) == 6, "missing machine cards"
    print("self-check passed; ids:", ", ".join(mids_ok))


if __name__ == "__main__":
    build()
