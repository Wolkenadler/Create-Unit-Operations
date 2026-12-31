#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_parts.py —— 第四代「开宗立派」· 通用件瘦身重做（24 件）。

口径：
  · 旧 36 件共享通用件 → 新 24 件（结构 8 / 窗 3 / 通风 2 / 功能 11）。
  · 每件都是完整部件（带基座、压边、内凹面板、黄铜嵌线等），不是一层盒子的平立方体。
  · 材质全部来自第四代 B 材质库（预览/第四代-材质库-B-20261224/_tex/*.png）。
  · 结构件带「饰面」变体：奶油搪瓷 / 军绿搪瓷 / 拉丝钢 / 耐火砖 / 石墨（同一模型换机身材质）。

只写预览目录：
  预览/第四代-通用件-20261224/index.html
  预览/第四代-通用件-20261224/_views/*.png

跑法：python 工具/gen_v4_parts.py
"""
import base64
import io
import os
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import machine_render as R  # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-通用件-20261224")
VIEWDIR = os.path.join(OUT, "_views")
MATDIR = os.path.join(ROOT, "预览", "第四代-材质库-B-20261224", "_tex")

FINISHES = {
    "cream": ("奶油搪瓷", "enamel_cream"),
    "olive": ("军绿搪瓷", "enamel_olive"),
    "steel": ("拉丝钢", "steel"),
    "brick": ("耐火砖", "brick"),
    "graphite": ("石墨", "graphite"),
}
DEFAULT_FINISH = "cream"

_MAT_CACHE = {}


def load_mat(key):
    if key not in _MAT_CACHE:
        p = os.path.join(MATDIR, key + ".png")
        im = Image.open(p).convert("RGB")
        _MAT_CACHE[key] = R.to_tex(im)
    return _MAT_CACHE[key]


def resolve(mat, finish):
    if mat == "@body":
        return FINISHES[finish][1]
    if mat == "@liquid":
        return {"cream": "liquid_chem", "olive": "liquid_chem", "steel": "liquid_electro",
                "brick": "liquid_chem", "graphite": "liquid_electro"}[finish]
    return mat


def render_boxes(boxes, finish=DEFAULT_FINISH, W=300, az=45.0, el=28.0, bg=(24, 26, 30)):
    texs = []
    idx = {}

    def ti(key):
        if key not in idx:
            idx[key] = len(texs)
            texs.append(load_mat(key))
        return idx[key]

    elements = []
    for (x0, y0, z0, x1, y1, z1, mat) in boxes:
        mk = resolve(mat, finish)
        t = ti(mk)
        faces = {f: {"uv": (0.0, 0.0, 16.0, 16.0), "texture": t, "rotation": 0}
                 for f in ("north", "south", "east", "west", "up", "down")}
        elements.append({"frm": [x0, y0, z0], "to": [x1, y1, z1], "faces": faces})
    tris = R.model_tris(elements)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=bg,
                    center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16), margin=0.90)


# ═══════════════════════════════════════════════════════════════════════════
# 24 件： (id, 中文名, 类别, 说明, boxes)
# box = (x0,y0,z0,x1,y1,z1, mat)；mat 可用 "@body"（跟饰面走）或固定材质 key
# ═══════════════════════════════════════════════════════════════════════════
PARTS = [
    # ── 结构 8 ──
    ("plinth", "基座", "结构", "底脚踢边 + 搪瓷机身 + 钢顶台 + 正面黄铜嵌线", [
        (0, 0, 0, 16, 1.6, 16, "gasket"),
        (0.4, 1.6, 0.4, 15.6, 13.6, 15.6, "@body"),
        (0, 13.6, 0, 16, 15.4, 16, "steel"),
        (0.4, 15.4, 0.4, 15.6, 16, 15.6, "@body"),
        (0.4, 9.4, 15.6, 15.6, 10.2, 15.85, "brass"),
    ]),
    ("cabinet", "柜体 / 墙板", "结构", "整块墙板/柜体（内凹面板在贴图里）", [
        (0, 0, 0, 16, 1.2, 16, "gasket"),
        (0.5, 1.2, 0.5, 15.5, 15.4, 15.5, "@body"),
        (0, 15.4, 0, 16, 16, 16, "steel"),
    ]),
    ("shell", "重型壳（炉壳 / 腔壁）", "结构", "带腰部加强带的厚壳，四角黄铜铆接", [
        (0, 0, 0, 16, 2.0, 16, "steel_dark"),
        (0.3, 2.0, 0.3, 15.7, 15.4, 15.7, "@body"),
        (0.2, 7.4, 0.2, 15.8, 8.6, 15.8, "steel_dark"),
        (0, 15.4, 0, 16, 16, 16, "steel_dark"),
        (1.2, 7.6, 15.8, 2.6, 8.4, 16, "brass"),
        (13.4, 7.6, 15.8, 14.8, 8.4, 16, "brass"),
        (1.2, 7.6, 0, 2.6, 8.4, 0.2, "brass"),
        (13.4, 7.6, 0, 14.8, 8.4, 0.2, "brass"),
    ]),
    ("roof", "屋面盖", "结构", "钢唇 + 搪瓷壳 + 顶盖 + 顶凸台", [
        (0, 0, 0, 16, 1.6, 16, "steel_dark"),
        (0.8, 1.6, 0.8, 15.2, 12.2, 15.2, "@body"),
        (0, 12.2, 0, 16, 15.2, 16, "steel"),
        (1.8, 15.2, 1.8, 14.2, 16, 14.2, "steel_dark"),
    ]),
    ("post", "立柱", "结构", "鋼脚 + 搪瓷柱身 + 柱头", [
        (1.6, 0, 1.6, 14.4, 2.0, 14.4, "steel_dark"),
        (4.6, 2.0, 4.6, 11.4, 13.8, 11.4, "@body"),
        (3.0, 13.8, 3.0, 13.0, 15.8, 13.0, "steel"),
        (4.6, 15.8, 4.6, 11.4, 16, 11.4, "steel_dark"),
    ]),
    ("beam", "龙门横梁", "结构", "上下弦 + 腹板 + 黄铜线 + 两端滑座托架", [
        (0, 0, 4.8, 16, 2.8, 11.2, "steel_dark"),
        (0, 2.8, 6.4, 16, 9.6, 9.6, "@body"),
        (0, 9.6, 4.8, 16, 14.4, 11.2, "@body"),
        (0, 13.2, 5.8, 16, 14.4, 10.2, "steel_dark"),
        (0, 10.6, 11.2, 16, 11.2, 11.45, "brass"),
        (4.0, 10.4, 0, 12.0, 14.4, 4.8, "steel"),
        (4.0, 10.4, 11.2, 12.0, 14.4, 16.0, "steel"),
    ]),
    ("step", "前台阶", "结构", "矮台（前沿踏步）+ 钢踏面 + 黄铜嵌线", [
        (0, 0, 0, 16, 1.2, 16, "gasket"),
        (0.4, 1.2, 0.4, 15.6, 6.4, 15.6, "@body"),
        (0, 6.4, 0, 16, 7.8, 16, "steel"),
        (0.4, 5.4, 15.6, 15.6, 6.0, 15.8, "brass"),
    ]),
    ("door", "检修 / 装载门", "结构", "门板 + 铰链 + 黄铜把手 + 观察小窗 + 百叶", [
        (0.4, 0.4, 0.4, 15.6, 15.6, 15.2, "@body"),
        (0.4, 1.6, 15.2, 1.6, 14.4, 15.5, "steel_dark"),
        (0.4, 6.8, 15.2, 1.6, 9.2, 15.5, "steel_dark"),
        (12.6, 7.2, 15.2, 13.8, 8.8, 15.9, "brass"),
        (4.6, 9.6, 15.2, 9.8, 12.8, 15.45, "glass_blue"),
        (3.8, 3.2, 15.2, 12.2, 4.8, 15.45, "vent"),
    ]),
    # ── 窗 3 ──
    ("win_blue", "蓝玻璃观察窗", "窗", "钢框 + 蓝玻璃", "WIN:glass_blue"),
    ("win_amber", "黄光观察窗", "窗", "钢框 + 琥珀/黄光玻璃", "WIN:glass_amber"),
    ("win_quartz", "石英炉窗", "窗", "钢框 + 石英玻璃（炉/高温）", "WIN:quartz"),
    # ── 通风 2 ──
    ("vent", "排气罩", "通风", "底座 + 罩体 + 钢领口 + 顶盖", [
        (0, 0, 0, 16, 1.6, 16, "steel_dark"),
        (2.8, 1.6, 2.8, 13.2, 12.4, 13.2, "@body"),
        (2.0, 12.4, 2.0, 14.0, 14.2, 14.0, "steel_dark"),
        (3.0, 14.2, 3.0, 13.0, 15.4, 13.0, "steel"),
        (3.8, 15.4, 3.8, 12.2, 16, 12.2, "steel_dark"),
    ]),
    ("grille", "通风栅", "通风", "钢框 + 百叶格栅面板", [
        (0, 0, 0, 16, 2.0, 16, "steel_dark"),
        (0, 14.0, 0, 16, 16, 16, "steel_dark"),
        (0, 2.0, 0, 2.0, 14.0, 16, "steel_dark"),
        (14.0, 2.0, 0, 16, 14.0, 16, "steel_dark"),
        (2.0, 2.0, 1.2, 14.0, 14.0, 14.8, "vent"),
    ]),
    # ── 功能 11 ──
    ("stage", "电动载台（卡盘）", "功能", "钢座 + 立柱 + 陶瓷卡盘 + 晶圆", [
        (1.6, 0, 1.6, 14.4, 4.4, 14.4, "steel_dark"),
        (4.8, 4.4, 4.8, 11.2, 12.4, 11.2, "steel"),
        (2.4, 12.4, 2.4, 13.6, 14.8, 13.6, "ceramic"),
        (3.8, 14.8, 3.8, 12.2, 15.8, 12.2, "glass_blue"),
    ]),
    ("platter", "转盘 / 抛光盘", "功能", "铸铁座 + 钢环 + 抛光垫 + 黄铜轴心", [
        (1.2, 0, 1.2, 14.8, 3.2, 14.8, "cast_iron"),
        (1.8, 3.2, 1.8, 14.2, 4.0, 14.2, "steel"),
        (2.2, 4.0, 2.2, 13.8, 8.0, 13.8, "steel_dark"),
        (6.6, 8.0, 6.6, 9.4, 9.2, 9.4, "brass"),
    ]),
    ("hotplate", "热台", "功能", "钢座 + 铸铁加热块 + 不锈钢台面", [
        (1.2, 0, 1.2, 14.8, 3.2, 14.8, "steel_dark"),
        (2.0, 3.2, 2.0, 14.0, 11.0, 14.0, "cast_iron"),
        (2.6, 11.0, 2.6, 13.4, 12.4, 13.4, "stainless"),
    ]),
    ("conveyor", "传送带", "功能", "钢床 + 皮带 + 两侧高护栏 + 黄铜线", [
        (0, 0, 0, 16, 3.6, 16, "steel_dark"),
        (1.0, 3.6, 1.6, 15.0, 7.2, 14.4, "belt"),
        (0, 3.6, 1.6, 1.0, 7.2, 14.4, "steel"),
        (15.0, 3.6, 1.6, 16, 7.2, 14.4, "steel"),
        (0, 7.2, 0, 16, 16, 1.6, "steel"),
        (0, 7.2, 14.4, 16, 16, 16, "steel"),
        (0, 10.0, 0.3, 16, 10.8, 1.3, "brass"),
        (0, 10.0, 14.7, 16, 10.8, 15.7, "brass"),
    ]),
    ("tank", "反应槽 / 电解液槽", "功能", "石墨槽壁 + 黄铜槽沿 + 液面（药液/电解液/水可换）", [
        (0, 0, 0, 16, 3.2, 16, "graphite"),
        (0, 3.2, 0, 16, 10.4, 1.6, "graphite"),
        (0, 3.2, 14.4, 16, 10.4, 16, "graphite"),
        (0, 3.2, 1.6, 1.6, 10.4, 14.4, "graphite"),
        (14.4, 3.2, 1.6, 16, 10.4, 14.4, "graphite"),
        (0, 10.4, 0, 16, 11.0, 1.6, "brass"),
        (0, 10.4, 14.4, 16, 11.0, 16, "brass"),
        (0, 10.4, 1.6, 1.6, 11.0, 14.4, "brass"),
        (14.4, 10.4, 1.6, 16, 11.0, 14.4, "brass"),
        (1.6, 5.6, 1.6, 14.4, 8.6, 14.4, "@liquid"),
    ]),
    ("electrode", "石墨电极", "功能", "石墨极板 + 铜排 + 铜接头", [
        (0, 0, 2.4, 16, 3.2, 13.6, "graphite"),
        (4.8, 3.2, 2.4, 11.2, 14.4, 13.6, "graphite"),
        (5.6, 14.4, 3.2, 10.4, 16, 12.8, "graphite"),
        (3.6, 10.4, 13.6, 12.4, 12.0, 15.6, "copper"),
        (4.8, 5.2, 13.4, 11.2, 9.2, 14.0, "copper"),
    ]),
    ("crucible", "坩埚", "功能", "石墨坩埚 + 熔体 + 黄铜箍", [
        (1.6, 0, 1.6, 14.4, 13.4, 14.4, "graphite"),
        (3.2, 13.4, 3.2, 12.8, 14.6, 12.8, "copper"),
        (1.6, 14.6, 1.6, 14.4, 16, 14.4, "graphite"),
        (4.0, 4.6, 14.4, 12.0, 5.8, 15.0, "brass"),
    ]),
    ("press_head", "压机头 / 上模", "功能", "模具板 + 托板 + 缸体 + 黄铜带 + 顶盖", [
        (0.6, 0, 0.6, 15.4, 5.6, 15.4, "steel_dark"),
        (0.2, 5.6, 0.2, 15.8, 8.8, 15.8, "steel"),
        (2.4, 8.8, 2.4, 13.6, 13.6, 13.6, "@body"),
        (3.2, 13.6, 3.2, 12.8, 16, 12.8, "steel_dark"),
        (2.2, 10.6, 2.2, 13.8, 11.4, 13.8, "brass"),
    ]),
    ("screen", "控制屏面板", "功能", "搪瓷面板 + 炭黑框 + CRT 屏 + 黄铜线", [
        (0.4, 0.4, 0.4, 15.6, 15.6, 15.2, "@body"),
        (1.4, 2.2, 15.2, 14.6, 13.2, 15.4, "steel_dark"),
        (2.2, 3.0, 15.4, 13.8, 12.4, 15.7, "screen"),
        (0.4, 13.6, 15.2, 15.6, 14.2, 15.55, "brass"),
    ]),
    ("guard", "玻璃护罩", "功能", "四角钢柱 + 安全玻璃", [
        (0, 0, 0, 2.0, 16, 2.0, "steel_dark"),
        (14.0, 0, 0, 16, 16, 2.0, "steel_dark"),
        (0, 0, 14.0, 2.0, 16, 16, "steel_dark"),
        (14.0, 0, 14.0, 16, 16, 16, "steel_dark"),
        (1.4, 1.4, 1.4, 14.6, 14.6, 14.6, "glass_blue"),
    ]),
    ("busbar", "母排 / 管路", "功能", "铜母排 + 两端钢法兰", [
        (0, 5.2, 5.2, 16, 10.8, 10.8, "copper"),
        (0, 4.2, 4.2, 1.8, 11.8, 11.8, "steel_dark"),
        (14.2, 4.2, 4.2, 16, 11.8, 11.8, "steel_dark"),
    ]),
]

WIN_BOXES = [
    (0, 13.6, 0, 16, 16, 16, "steel_dark"),
    (0, 0, 0, 16, 2.4, 16, "steel_dark"),
    (0, 2.4, 0, 2.4, 13.6, 16, "steel_dark"),
    (13.6, 2.4, 0, 16, 13.6, 16, "steel_dark"),
]


def boxes_of(part):
    if isinstance(part[4], str) and part[4].startswith("WIN:"):
        glass = part[4].split(":", 1)[1]
        return WIN_BOXES + [(2.4, 2.4, 2.4, 13.6, 13.6, 13.6, glass)]
    return part[4]


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    os.makedirs(VIEWDIR, exist_ok=True)
    cards = []
    for (pid, zh, cat, desc, extra) in PARTS:
        boxes = boxes_of((pid, zh, cat, desc, extra))
        finish = "graphite" if pid in ("tank", "electrode", "crucible") else DEFAULT_FINISH
        im = render_boxes(boxes, finish=finish, W=300, az=45.0, el=28.0)
        im.save(os.path.join(VIEWDIR, pid + ".png"))
        cards.append("<div class='card'><div class='top'><b>%s</b><code>%s</code><span class='cat'>%s</span></div>"
                     "<img src='data:image/png;base64,%s'>"
                     "<div class='desc'>%s</div>"
                     "<div class='st'>%d 盒 · 默认饰面：%s</div></div>"
                     % (zh, pid, cat, b64(im), desc, len(boxes), FINISHES[finish][0]))
        print("%-12s %-2s boxes=%2d" % (pid, cat, len(boxes)))

    # 饰面变体示例（柜体 + 重型壳 + 屋面）
    fcards = []
    for fid in ("cabinet", "shell", "roof"):
        part = next(p for p in PARTS if p[0] == fid)
        boxes = boxes_of(part)
        row = []
        for fk, (fzh, _m) in FINISHES.items():
            im = render_boxes(boxes, finish=fk, W=210, az=45.0, el=28.0)
            row.append("<div class='v'><img src='data:image/png;base64,%s'><div class='vl'>%s</div></div>" % (b64(im), fzh))
        fcards.append("<div class='fblock'><h3>%s <code>%s</code></h3><div class='frow'>%s</div></div>"
                      % (part[1], fid, "".join(row)))

    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0 0 6px;font-size:15px}
h3 code{color:var(--dim);font-weight:400;font-size:12px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px}
.card .top{display:flex;align-items:baseline;gap:8px;margin-bottom:4px;flex-wrap:wrap}
.card .top b{font-size:15px}
.card .top code{font-size:11px;color:var(--dim)}
.card .top .cat{margin-left:auto;font-size:11px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:0 8px}
.card img{width:100%;display:block;border-radius:8px;background:#181b20}
.card .desc{font-size:12px;color:var(--dim);margin-top:6px}
.card .st{font-size:11px;color:var(--dim);margin-top:2px}
.fblock{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:10px 0}
.frow{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}
.frow .v img{width:100%;display:block;border-radius:8px;background:#181b20}
.frow .vl{font-size:12px;color:var(--dim);text-align:center;margin-top:2px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
@media(max-width:820px){.frow{grid-template-columns:repeat(2,1fr)}}
"""
    out = ["<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           "<title>工法 · 第四代 · 通用件（24 件）</title><style>%s</style></head><body>" % css,
           "<header><div class='wrap'><h1>机械动力：工法 · 第四代（新开一系）· 通用件重做（%d 件）</h1>"
           "<div class='sub'>2026-12-24 · B 方向（1970s 搪瓷）· 旧 36 件 → 新 %d 件 · 件件是完整部件（基座/压边/内凹/黄铜嵌线）"
           " · 结构件带 5 种饰面 · 只读预览（未动 src / 未构建）</div></div></header>" % (len(PARTS), len(PARTS)),
           "<div class='wrap'>",
           "<h2>一、为什么是 24 件</h2><div class='principles'>"
           "<div class='pr'><b>旧 36 件</b>：g01..g36 里大量是「一层盒子的平立方体」（基座/墙/窗/屋面/笼子/栏杆），"
           "真正有形体辨识度的只有转盘/热台/传送带几件 → 排列组合同质。</div>"
           "<div class='pr'><b>新 24 件</b>：结构 8 + 窗 3 + 通风 2 + 功能 11。每件都带基座、压边、内凹、黄铜线等部件感；"
           "废件（薄网格/顶轨/空笼/罩笼/探针塔）全部不设。</div>"
           "<div class='pr'><b>一件多变</b>：结构件同一模型可换 5 种饰面（奶油搪瓷 / 军绿搪瓷 / 拉丝钢 / 耐火砖 / 石墨），"
           "不需要按材质复制方块 → 物品数可控。</div>"
           "<div class='pr'><b>材质来源</b>：全部取第四代 B 材质库（预览/第四代-材质库-B-20261224/_tex）。"
           "统一中控台 = 单独一件公用方块（见 预览/第四代-统一中控台-20261224）。</div>"
           "</div>",
           "<h2>二、24 件通用件</h2><div class='grid'>%s</div>" % "".join(cards),
           "<h2>三、饰面变体（同一模型 × 5 种机身材质）</h2>%s" % "".join(fcards),
           "<h2>四、下一步</h2><div class='principles'>"
           "<div class='pr'><b>第四步</b>：23 个工艺核心（一台一个专属模型）——把「一台一形」的签名补回来。</div>"
           "<div class='pr'><b>第五步</b>：逐台机器用新通用件 + 新核心 + 统一中控台重排 / 审计 / 实机。</div>"
           "</div></div></body></html>"]
    html = "\n".join(out)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", os.path.join(OUT, "index.html"), len(html), "bytes")


if __name__ == "__main__":
    main()
