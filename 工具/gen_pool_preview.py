# -*- coding: utf-8 -*-
"""
工具/gen_pool_preview.py —— 生成「预览/池子/index.html」预览台。

单文件、PNG 全部 base64 内联、不引任何外部 CDN、可离线双击打开。
读 预览/池子/*.png（由 工具/gen_pools.py 产出）+ _数据.json。
"""

import os
import io
import sys
import json
import base64
import datetime

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_pools as gp                                    # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = os.path.join(gp.ROOT, "预览", "池子")
HTML = os.path.join(OUT, "index.html")


def b64(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def b64f(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


FACES = [("up", "顶"), ("down", "底"), ("north", "北"),
         ("south", "南"), ("east", "东"), ("west", "西")]


def main():
    with open(os.path.join(OUT, "_数据.json"), encoding="utf-8") as f:
        data = json.load(f)

    css_imgs = {}          # class 名 -> data uri（每个唯一图只内联一次）
    html = []

    def cls(name, im):
        css_imgs[name] = b64(im)
        return name

    def cls_from_file(name, path):
        css_imgs[name] = b64f(path)
        return name

    # ---------- 对照组 ----------
    basin = gp.load_create("basin")
    iron = gp.load_create("industrial_iron_block")
    bfv = gp.face_views(basin)
    for f, _ in FACES:
        cls("b-" + f, bfv[f])
    cls("b-atlas", basin)
    cls("b-iron", iron)
    base = data["baseline"]

    # ---------- 各变体 ----------
    variants = []
    for v in data["variants"]:
        vid = v["id"]
        atlas = Image.open(os.path.join(OUT, "%s_32.png" % vid)).convert("RGBA")
        fv = gp.face_views(atlas)
        for f, _ in FACES:
            cls("f-%s-%s" % (vid, f), fv[f])
        cls("a-%s" % vid, atlas)
        cls_from_file("d-%s" % vid, os.path.join(OUT, "%s_分区标注.png" % vid))
        variants.append(dict(v, atlas_cls="a-%s" % vid, dbg_cls="d-%s" % vid))

    css = []
    css.append("""
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:#141312;color:#e9e5dd;transition:background .15s,color .15s;
  font:13px/1.65 "Segoe UI","Microsoft YaHei",system-ui,-apple-system,sans-serif}
body.light{background:#f5f3ed;color:#2b2824}
a{color:#c4602a}
.wrap{max-width:1780px;margin:0 auto;padding:26px 26px 90px}
h1{font-size:22px;margin:0 0 6px;letter-spacing:.5px}
h2{font-size:17px;margin:52px 0 14px;padding-bottom:8px;border-bottom:1px solid #3a3631;
  letter-spacing:.5px}
body.light h2{border-bottom-color:#d8d3c6}
h3{font-size:15px;margin:0 0 2px}
.sub{color:#a49e93;font-size:12.5px;margin:0}
body.light .sub{color:#6d675d}
.mono{font-family:ui-monospace,Consolas,"Courier New",monospace;font-size:12px}
.px{image-rendering:pixelated;image-rendering:-moz-crisp-edges;image-rendering:crisp-edges;
  display:block;background-size:100% 100%;background-repeat:no-repeat}
.card{background:#1c1a18;border:1px solid #302c28;border-radius:8px;padding:14px 16px}
body.light .card{background:#fff;border-color:#ddd8cc}
.row{display:flex;flex-wrap:wrap;gap:18px;align-items:flex-start}
.panel{border:1px dashed #3a352f;border-radius:8px;padding:12px 14px;background:rgba(255,255,255,.012);
  flex:0 0 auto}
body.light .panel{border-color:#ddd8cc;background:rgba(0,0,0,.012)}
.panel>.cap{font-size:12px;color:#a49e93;margin-bottom:9px;letter-spacing:.4px}
body.light .panel>.cap{color:#6d675d}
/* 对照棋盘：深色底给透明区看轮廓 */
.chk{background-image:linear-gradient(45deg,#2b2926 25%,transparent 25%),
  linear-gradient(-45deg,#2b2926 25%,transparent 25%),
  linear-gradient(45deg,transparent 75%,#2b2926 75%),
  linear-gradient(-45deg,transparent 75%,#2b2926 75%);
  background-size:16px 16px;background-position:0 0,0 8px,8px -8px,-8px 0;background-color:#232120}
body.light .chk{background-image:linear-gradient(45deg,#dcd7cb 25%,transparent 25%),
  linear-gradient(-45deg,#dcd7cb 25%,transparent 25%),
  linear-gradient(45deg,transparent 75%,#dcd7cb 75%),
  linear-gradient(-45deg,transparent 75%,#dcd7cb 75%);background-color:#eae7df}
.facegrid{display:flex;gap:10px;flex-wrap:wrap}
.facecell{text-align:center;flex:0 0 auto}
.facecell .lab{font-size:11px;color:#a49e93;margin-top:4px}
.facecell .dim{font-size:10.5px;color:#7a7469}
body.light .facecell .lab{color:#6d675d}
body.light .facecell .dim{color:#8d877b}
/* 等轴假 3D：2D matrix 拼三个面，不用 3D 库 */
.iso{position:relative;width:166px;height:192px;margin:2px auto 0}
.iso i{position:absolute;left:0;top:0;width:96px;height:96px;display:block;
  transform-origin:0 0;background-size:100% 100%;image-rendering:pixelated}
.iso .t{transform:matrix(.866,.5,-.866,.5,83.136,0)}
.iso .l{transform:matrix(.866,.5,0,1,0,48)}
.iso .r{transform:matrix(.866,-.5,0,1,83.136,96)}
table.metrics{border-collapse:collapse;font-size:12px}
table.metrics td,table.metrics th{padding:4px 10px 4px 0;text-align:left;white-space:nowrap}
table.metrics th{color:#a49e93;font-weight:600}
body.light table.metrics th{color:#6d675d}
.ok{color:#7fae4e;font-weight:600}
.bad{color:#d05a45;font-weight:600}
.btns{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}
button{background:#26231f;color:#e9e5dd;border:1px solid #3d3833;border-radius:6px;
  padding:6px 13px;font:inherit;font-size:12.5px;cursor:pointer}
button:hover{border-color:#c4602a}
button[aria-pressed="true"]{background:#c4602a;border-color:#c4602a;color:#fff}
body.light button{background:#fff;color:#2b2824;border-color:#d8d3c6}
body.light button[aria-pressed="true"]{background:#c4602a;color:#fff}
details{margin-top:14px}
summary{cursor:pointer;font-size:12.5px;color:#a49e93;outline:none}
body.light summary{color:#6d675d}
.note{font-size:12px;color:#948e83;margin-top:8px}
body.light .note{color:#6d675d}
.big{font-size:20px;font-weight:700;letter-spacing:.4px}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:10px;
  border:1px solid #4a443d;color:#bdb6a3;margin-left:7px;vertical-align:1px}
body.light .tag{border-color:#d8d3c6;color:#6d675d}
.vhead{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.hidden{display:none!important}
footer{margin-top:60px;padding-top:20px;border-top:1px solid #3a3631;font-size:12.5px;color:#a49e93}
body.light footer{border-top-color:#d8d3c6;color:#6d675d}
footer code{background:rgba(255,255,255,.06);padding:1px 5px;border-radius:4px}
body.light footer code{background:rgba(0,0,0,.06)}
""")

    # 每种唯一图一条 CSS 背景规则
    for name, uri in css_imgs.items():
        css.append(".bg-%s{background-image:url(%s)}" % (name, uri))

    # ---------------------------------------------------------------- 页头
    html.append("""
<div class="wrap">
<h1>化学反应池 / 电解池 · 贴图预览台</h1>
<p class="sub">一个 32×32 图集，切成 A~E 五段 UV 分区，直接套 Create 工作盆
  <span class="mono">basin/block.json</span> 的 UV —— 两个池子共用机身语言，只换顶部机构。</p>
<p class="sub mono">生成时间 %s　·　生成器 工具/gen_pools.py + 工具/gen_pool_preview.py</p>
<div class="btns">
  <button id="theme" aria-pressed="false">切换浅色背景</button>
  <button id="f-all" aria-pressed="true">全部</button>
  <button id="f-react" aria-pressed="false">只看化学反应池</button>
  <button id="f-electro" aria-pressed="false">只看电解池</button>
</div>
""" % data["generated"])

    # ---------------------------------------------------------------- 对照组
    html.append('<h2>0 · 对照组：Create 原版（色彩 / 密度基准）</h2>')
    html.append('<div class="row">')
    html.append('<div class="panel"><div class="cap">create:block/basin　'
                '<span class="mono">1:1 实际像素 32×32</span>　显示 512px（16×）</div>'
                '<div class="chk" style="width:512px;height:512px">'
                '<div class="px bg-b-atlas" style="width:512px;height:512px"></div></div></div>')
    html.append('<div class="panel"><div class="cap">create:block/industrial_iron_block　'
                '<span class="mono">1:1 实际像素 16×16</span>　显示 512px（16×，与左同缩放）</div>'
                '<div class="chk" style="width:512px;height:512px">'
                '<div class="px bg-b-iron" style="width:512px;height:512px"></div></div></div>')
    html.append('</div>')

    # basin 按同一套 UV 分区拼出来的「盆」
    html.append('<h3 style="margin:26px 0 4px">Create 工作盆 · 按同一套 UV 分区拼出来的「盆」</h3>')
    html.append('<p class="sub">下面这些图不是 Create 的模型渲染图，是拿 <span class="mono">basin.png</span> '
                '按 A~E 分区 + 模型里的 rotation 拼出来的平面示意图。我们池子的六面图用的是同一段代码，'
                '所以可以直接并排比密度和色阶。</p>')
    html.append('<div class="row" style="margin-top:12px">')
    for f, lab in FACES:
        html.append('<div class="facecell"><div class="chk">'
                    '<div class="px bg-b-%s" style="width:128px;height:128px"></div></div>'
                    '<div class="lab">%s</div><div class="dim">8×8 texel</div></div>' % (f, lab))
    html.append('<div class="facecell"><div class="cap" style="margin-bottom:6px">&nbsp;</div>'
                '<div class="iso"><i class="bg-b-up t"></i><i class="bg-b-north l"></i>'
                '<i class="bg-b-north r"></i></div><div class="lab">等轴（CSS）</div></div>')
    html.append('</div>')
    html.append('<div class="note">注意：顶和底看起来一样 —— 这是模型本身的结论，不是拼错了。'
                '<span class="mono">Basin.up</span> 和 <span class="mono">Basin.down</span> '
                '引用的是同一段 UV（<span class="mono">[0,8,8,16]</span>），'
                '<span class="mono">Interior.up</span> 与 <span class="mono">Base.down</span> '
                '也共用 D 区，所以 uv-identical。</div>')
    html.append('<div class="panel" style="margin-top:14px"><div class="cap">Create 原版基准指标</div>'
                '<table class="metrics">'
                '<tr><th>贴图</th><th>孤立像素率</th><th>用色数</th><th>暗占比</th><th>亮度中位</th></tr>'
                '<tr><td>basin.png</td><td class="mono">%.4f</td><td class="mono">%d</td>'
                '<td class="mono">%.3f</td><td class="mono">%.3f</td></tr>'
                '<tr><td>industrial_iron_block.png</td><td class="mono">%.4f</td>'
                '<td class="mono">%d</td><td class="mono">%.3f</td><td class="mono">%.3f</td></tr>'
                '</table></div>'
                % (base["basin"]["iso"], base["basin"]["unique"], base["basin"]["dark"],
                   base["basin"]["lum_med"], base["iron"]["iso"], base["iron"]["unique"],
                   base["iron"]["dark"], base["iron"]["lum_med"]))

    # ---------------------------------------------------------------- 分区说明
    html.append('<h2>AB · UV 分区表（看下面的池子之前先看一眼这张）</h2>')
    html.append('<div class="row">')
    html.append('<div class="panel"><div class="cap">R1 分区调试图（8×，含图例）—— '
                '半透明色块 = 该分区实际覆盖范围</div>'
                '<div style="max-width:560px"><img class="px" style="width:100%%" '
                'src="%s" alt="分区调试图"></div></div>' % b64f(os.path.join(OUT, "R1_分区调试.png")))
    html.append('<div class="panel"><div class="cap">分区几何（左闭右开，单位 = 贴图像素）</div>'
                '<table class="metrics"><tr><th>分区</th><th>画布坐标</th><th>尺寸</th>'
                '<th>用途</th><th>模型里的 rotation</th></tr>')
    rot = {"A": "无（四面共用同一 UV）", "B": "无（up / down 共用同一 UV）",
           "C": "180°", "D": "90°（Interior.up）与 无（Base.down）共用 → 必须 90° 旋转对称",
           "E": "无"}
    for k in "ABCDE":
        x0, y0, x1, y1 = data["regions"][k]
        html.append('<tr><td><b>%s</b> %s</td><td class="mono">(%d,%d)-(%d,%d)</td>'
                    '<td class="mono">%d × %d</td><td>%s</td><td>%s</td></tr>'
                    % (k, gp.REGION_NAME[k], x0, y0, x1, y1, x1 - x0, y1 - y0,
                       {"A": "外壳四个外侧面", "B": "池口沿 &amp; 池底",
                        "C": "池内壁（能看见液位线）", "D": "池内底 + 底座底",
                        "E": "底座一圈法兰"}[k], rot[k]))
    html.append('</table>')
    html.append('<div class="note">A + E 在画布上纵向相邻，拼起来正好是一整个方块正侧面 —— '
                '这是 Create 自己的排版，说明 A/E 的 2:1 texel 密度是统一设计过的。</div>')
    html.append('</div></div>')

    # ---------------------------------------------------------------- 变体
    for v in variants:
        vid = v["id"]
        m = v["metrics"]
        kind = v["kind"]
        ok_iso = m["iso"] <= 0.0664
        ok_col = 7 <= m["unique"] <= 42
        html.append('<section class="variant" data-kind="%s">' % kind)
        html.append('<h2><span class="big">%s</span> · %s<span class="tag">%s</span>'
                    '<span class="tag">%s</span></h2>' % (vid, v["pool"], v["style"], v["note"]))
        html.append('<p class="sub mono">1:1 实际像素：图集 32×32　·　拆出来的每一面 8×8 texel'
                    '（= 模型 16×16 像素，1 texel = 2 模型单位）　·　'
                    '本页所有贴图按 16× 显示</p>')
        html.append('<div class="row">')

        # 1) 六面分解
        html.append('<div class="panel"><div class="cap">① 六面分解　每格 8×8 texel，'
                    '显示 128px（16×）</div><div class="facegrid">')
        for f, lab in FACES:
            html.append('<div class="facecell"><div class="chk">'
                        '<div class="px bg-f-%s-%s" style="width:128px;height:128px"></div></div>'
                        '<div class="lab">%s</div><div class="dim">8×8</div></div>' % (vid, f, lab))
        html.append('</div>')
        html.append('<div class="note">四侧面（北/南/东/西）完全相同 —— 这是 Create 工作盆模型自己'
                    '把四个侧面共用 A 区，我们照做。分区之间没有互相拉伸/裁剪：'
                    'A/B/C/D/E 各自按原生尺寸单独画的。</div></div>')

        # 2) 3×3 平铺
        html.append('<div class="panel"><div class="cap">② 3×3 平铺（看接缝）　'
                    '外壳侧面 ×9</div><div style="width:384px;height:384px;overflow:hidden">'
                    '<div style="display:grid;grid-template-columns:repeat(3,128px);'
                    'grid-template-rows:repeat(3,128px)">')
        for _ in range(9):
            html.append('<div class="px bg-f-%s-north" style="width:128px;height:128px"></div>' % vid)
        html.append('</div></div><div class="note">平铺看的是「像不像一块连续材质」：'
                    '分缝能不能对上、色阶有没有跳。</div></div>')

        # 3) 等轴 + 与 basin 并排
        html.append('<div class="panel"><div class="cap">③ CSS 等轴假 3D（transform matrix，无 3D 库）</div>'
                    '<div class="iso"><i class="bg-f-%s-up t"></i>'
                    '<i class="bg-f-%s-north l"></i><i class="bg-f-%s-north r"></i></div>'
                    '<div class="note" style="text-align:center">顶面 = up 视图　左右 = 侧面视图</div></div>'
                    % (vid, vid, vid))

        # 4) 与 Create 盆并排
        html.append('<div class="panel"><div class="cap">④ 与 Create 工作盆并排（同一套 UV 分区渲染）'
                    '</div><div class="row" style="gap:14px">')
        html.append('<div class="facecell"><div class="chk">'
                    '<div class="px bg-f-%s-north" style="width:128px;height:128px"></div></div>'
                    '<div class="lab">%s 侧面</div><div class="dim">%s</div></div>' % (vid, vid, v["style"]))
        html.append('<div class="facecell"><div class="chk">'
                    '<div class="px bg-b-north" style="width:128px;height:128px"></div></div>'
                    '<div class="lab">Create basin 侧面</div><div class="dim">基准</div></div>')
        html.append('<div class="facecell"><div class="chk">'
                    '<div class="px bg-f-%s-up" style="width:128px;height:128px"></div></div>'
                    '<div class="lab">%s 顶面</div><div class="dim">8×8</div></div>' % (vid, vid))
        html.append('<div class="facecell"><div class="chk">'
                    '<div class="px bg-b-up" style="width:128px;height:128px"></div></div>'
                    '<div class="lab">Create basin 顶面</div><div class="dim">8×8</div></div>')
        html.append('</div><div class="note">只看「分量感」：色阶档数、分缝粒度、'
                    '暗部占比是不是一个族。</div></div>')

        # 5) 指标
        html.append('<div class="panel" style="width:552px">'
                    '<div class="cap">⑤ 量化指标（在 A~E 五段分区内、只统计不透明 texel）</div>'
                    '<table class="metrics">'
                    '<tr><th>孤立像素率</th><td class="mono">%.4f</td>'
                    '<td class="%s">%s（≤ 0.0664）</td></tr>'
                    '<tr><th>用色数</th><td class="mono">%d</td>'
                    '<td class="%s">%s（目标 7~42）</td></tr>'
                    '<tr><th>整体暗占比</th><td class="mono">%.3f</td>'
                    '<td class="note" style="margin:0">亮度 &lt; 0.5 的占比</td></tr>'
                    '<tr><th>亮度中位</th><td class="mono">%.3f</td>'
                    '<td class="note" style="margin:0">Create basin = %.3f</td></tr>'
                    '<tr><th>不透明 texel</th><td class="mono">%d</td>'
                    '<td class="note" style="margin:0">A~E 合计 204 格</td></tr>'
                    '</table>'
                    % (m["iso"], "ok" if ok_iso else "bad", "通过" if ok_iso else "超标",
                       m["unique"], "ok" if ok_col else "bad", "在区间" if ok_col else "出区间",
                       m["dark"], m["lum_med"], base["basin"]["lum_med"], m["opaque"]))
        html.append('<div class="cap" style="margin-top:14px">截图标注：32×32 图集 + A~E 分区覆盖'
                    '（4×，128px）</div><div class="chk" style="display:inline-block">'
                    '<div class="px bg-d-%s" style="width:128px;height:128px"></div></div>' % vid)
        html.append('<div class="cap" style="margin-top:14px">完整图集 32×32，显示 512px（16×）'
                    '</div><div class="chk" style="display:inline-block;max-width:100%%">'
                    '<div class="px bg-a-%s" style="width:512px;height:512px"></div></div>' % vid)
        html.append('</div>')

        html.append('</div>')
        html.append('<details><summary>展开 %s 的分区调试图（8×，含图例）</summary>'
                    '<div style="max-width:620px;margin-top:10px"><img class="px" '
                    'style="width:100%%" src="%s" alt="%s 分区调试"></div></details>'
                    % (vid, b64f(os.path.join(OUT, "%s_分区调试.png" % vid)), vid))
        html.append('</section>')

    # ---------------------------------------------------------------- 页脚
    html.append("""
<footer>
<h3 style="margin-bottom:8px">判据口径</h3>
<p><b>孤立像素率 ≤ 0.0664</b> —— 8 邻域内没有任何同色邻居的 texel 占比。⚠️
<b>这条判据只对方块类贴图（block 贴图）成立</b>，不适用于物品图标、GUI、粒子、动画帧 ——
那些本来就需要单像素高光/描边，会天然超标。<br>
本表的口径更严一点：邻域<b>不跨分区</b>（A 区的像素不把 B 区的像素当邻居），
因为 A/B/C/D/E 是方块上互不相连的五个面。这个口径下 Create 自己的
<span class="mono">basin.png</span> 是 <span class="mono">0.2255</span>（它的贴图本身是高频噪点），
所以这条不是「比 Create 好」，是「别出 AI 味的孤立噪点」。</p>
<p><b>用色数 7~42</b> —— 只数不透明 texel 的 distinct RGB。原版 MC 一个色系常 4~8 色，
Create 的 12 张贴图中位是 17。<br>
<b>整体暗占比</b> —— 相对亮度 <code>0.299R+0.587G+0.114B</code> 小于 0.5 的占比。</p>
<p style="color:#c4602a"><b>需要说明的一处对不上：</b>任务书给的「Create 中位 0.27」我在
<span class="mono">basin.png</span> 上复现不出来 —— 它实测是 <b>1.000</b>
（整张图的所有 texel 亮度都 &lt; 0.5，最亮只有 0.448，中位 0.310）。
所以 0.27 要么来自另外那 12 张贴图，要么用的是别的口径（比如中位亮度）。
表里我把【暗占比】和【亮度中位】两个数都打出来，并附上 basin 的基准值，
按哪个口径比都能对上号。本轮的池子因为要 1970s 奶油机身，暗占比天然比 Create 低。</p>
<p><b>尺寸口径</b> —— 图集 <b>32×32</b>；拆出来的每一面是 <b>8×8 texel</b>，
对应模型里 <b>16×16 模型像素</b>（1 texel = 2 模型单位，全脸统一）。
A~E 五段分区合计 204 个不透明 texel，剩下的是图集未使用区（透明）。</p>
<p class="note">本页单文件、PNG 全部 base64 内联、不引任何外部 CDN，可离线双击打开。</p>
</footer>
</div>
<script>
(function(){
  var b=document.body, t=document.getElementById('theme');
  t.onclick=function(){ b.classList.toggle('light');
    t.setAttribute('aria-pressed', b.classList.contains('light')); };
  var f=document.getElementById('f-all'), r=document.getElementById('f-react'),
      e=document.getElementById('f-electro');
  function setF(k){
    f.setAttribute('aria-pressed', k==='all');
    r.setAttribute('aria-pressed', k==='react');
    e.setAttribute('aria-pressed', k==='electro');
    document.querySelectorAll('section.variant').forEach(function(s){
      s.classList.toggle('hidden', k!=='all' && s.dataset.kind!==k);
    });
  }
  f.onclick=function(){setF('all')}; r.onclick=function(){setF('react')};
  e.onclick=function(){setF('electro')};
})();
</script>
</body></html>
""")

    with open(HTML, "w", encoding="utf-8", newline="\n") as fp:
        fp.write("<!doctype html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
                 "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
                 "<title>池子贴图预览台 · 机械动力：工法</title>\n<style>\n"
                 + "\n".join(css) + "\n</style>\n</head>\n<body>\n"
                 + "\n".join(html))

    print("预览台 -> %s  (%.1f KB)" % (HTML, os.path.getsize(HTML) / 1024.0))


if __name__ == "__main__":
    main()
