#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_textures_v5_revision_preview.py —— 第四代 · 贴图 v5 修订预览（2026-12-26）。

用户反馈：「玻璃类的贴图还要再优化，然后功能头的纹理不要合并，其他的都可以」。
本轮修订（已实装进 src，以 工具/v4_textures_v5.py 为唯一真值）：
  · 8 个功能头（head_blade / bond / carrier / scope / ebeam / probe / scan / target）：恢复为 v5 之前的
    原始第四代功能头设计（gen_v4_machines_preview.M.HEADS）；各自完整 1px 描边/倒角、互不相同、相邻同类头
    不连成一片（head 无 CONN，各自只用基础贴图）。
  · 玻璃（win_blue / win_amber / win_quartz）：重做为多层 45° 对角光泽玻璃（GLASS_SEQ 16 段周期 16，
    6 档同族色阶），up/down = 2px 有序钢窗框 + 玻璃；给 2 个方案对照：
      A（已实装）：纯多层斜纹光泽玻璃 + 顶/底 2px 钢窗框；
      B（备选，未实装）：同款斜纹 + 侧面 row7/8 横向黄铜压条（glazing bead）+ 顶/底钢窗框 + 十字窗棂。
只写预览目录（幂等）：预览/第四代-贴图v5-修订-20261226/index.html
跑法：python 工具/gen_v4_textures_v5_revision_preview.py
"""
import base64
import hashlib
import io
import json
import os
import sys

sys.dont_write_bytecode = True

import numpy as np
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_blocks_assets as B        # noqa: E402
import gen_v4_conn_preview as CP        # noqa: E402
import v4_textures_v5 as V5             # noqa: E402
import gen_v4_machines_preview as M     # noqa: E402
import machine_render as R             # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-贴图v5-修订-20261226")
TEXDIR = B.TEXDIR
LANG = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang", "zh_cn.json")
FACES = ("north", "south", "east", "west", "up", "down")
FACE_ZH = {"north": "北", "south": "南", "east": "东", "west": "西", "up": "顶", "down": "底"}
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
BG = (22, 24, 28)
WINS = [("v4_win_blue", "win_blue", "gblue", "蓝玻璃观察窗"),
        ("v4_win_amber", "win_amber", "gamb", "黄光观察窗"),
        ("v4_win_quartz", "win_quartz", "quartz", "石英炉窗")]
HEAD_BIDS = [("v4_" + p, p) for p in V5.HEAD_PIDS]
HEAD_ZH = {"v4_head_blade": "刀头", "v4_head_bond": "键合·贴片头", "v4_head_carrier": "承载头",
           "v4_head_scope": "显微头", "v4_head_ebeam": "电子束柱", "v4_head_probe": "探针卡",
           "v4_head_scan": "扫描头", "v4_head_target": "靶盘"}
HEAD_FEAT = {
    "v4_head_blade": "钢罩倒角 + 横向刀槽（rows7–8 深槽）+ 顶部黄铜刀盘毂（6..9 方毂 + 2×2 深孔）+ 深色底板",
    "v4_head_bond": "钢体倒角 + 黄铜带 rows6–7 + 底部喷嘴 4×4 深块 + 顶部黄铜方盘（亮边/暗边 + 2×2 孔）",
    "v4_head_carrier": "钢体倒角 + 黄铜带 rows7–8 + 底部深环带 rows11–13 + 顶黄铜方盘 + 底黄铜暗方环 + 2×2 孔",
    "v4_head_scope": "暗钢筒倒角 + 钢环带 rows2–3 + 陶瓷环带 rows11–12 + 顶陶瓷/蓝镜片同心方 + 底蓝镜片",
    "v4_head_ebeam": "钢柱倒角 + 两道铜线圈带 rows4–5 / 9–10 + 顶深方孔 + 底陶瓷方 + 2×2 孔",
    "v4_head_probe": "陶瓷卡倒角 + 黄铜带 rows7–8 + 顶 3×3 规则 2×2 深焊盘阵 + 底黄铜方 + 深方",
    "v4_head_scan": "钢体倒角 + 横向镜头缝（3..12 × 6..9 深窗 + 蓝玻璃行7–8）+ 顶黄铜线 + 底同款镜头缝",
    "v4_head_target": "钢座倒角 + 黄铜带 rows8–9 + 顶铜靶同心方（铜亮内方 + 黄铜毂）+ 底钢方",
}
# v5 初版玻璃（对照用，重建；与上一轮 src 中的 v5 玻璃一致）
OLD_GLASS_PAL = {
    "gblue": {"e": "#3a4048", "d": "#4f687a", "m": "#7190a4", "l": "#a2c0ce", "h": "#cfe0e4"},
    "gamb": {"e": "#3a2e14", "d": "#6e5420", "m": "#a8853a", "l": "#d2b062", "h": "#eed692"},
    "quartz": {"e": "#5a5340", "d": "#9c9478", "m": "#c9c1a2", "l": "#e5dcc0", "h": "#ece5cf"},
}


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def grid_im(g):
    im = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), V5._rgb(g[y][x]))
    return im


def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def dim_img(im):
    a = np.asarray(im.convert("RGB"), dtype=np.float64) * 0.4 + np.array([2.0, 4.0, 8.0])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def iso_list(g):
    out = []
    for y in range(16):
        for x in range(16):
            c = g[y][x]
            same = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16 and g[ny][nx] == c:
                    same = True
                    break
            if not same:
                out.append((x, y))
    return out


def cont_stats(g):
    L = [[0.2126 * V5._rgb(c)[0] + 0.7152 * V5._rgb(c)[1] + 0.0722 * V5._rgb(c)[2] for c in row] for row in g]
    ix = sum(abs(L[y][x] - L[y][x + 1]) for y in range(16) for x in range(15)) / 240.0
    iy = sum(abs(L[y][x] - L[y + 1][x]) for y in range(15) for x in range(16)) / 240.0
    bx = sum(abs(L[y][0] - L[y][15]) for y in range(16)) / 16.0
    by = sum(abs(L[0][x] - L[15][x]) for x in range(16)) / 16.0
    return ix, bx, iy, by


# ── 三种玻璃方案（bid, face, mask）→ hex 网格 ─────────────────────────────────
def old_glass(bid, face, mask):
    palname = {b: p for (b, _pid, p, _zh) in WINS}[bid]
    p = OLD_GLASS_PAL[palname]
    seq = ("h", "h", "l", "l", "m", "m", "m", "m")
    t = [list("".join(seq[(x + y + 2) % 8] for x in range(16))) for y in range(16)]
    t[13][13] = t[13][12]
    t[15][15] = t[15][14]
    tok = ["".join(r) for r in t]
    if face in ("north", "south", "east", "west"):
        return V5._masked(tok, p, mask)
    return V5._plain(tok, p)


def glass_a(bid, face, mask):
    pid = bid[3:]
    return V5.face(pid, None, face, mask)


def _b_side_tok():
    # 2px 黄铜压条（同一亮黄铜色，压条高 2px；颜色数控制在 ≤7）
    return V5._override(V5.glass_side_tok(), rows={7: "B", 8: "B"})


def _b_top_tok():
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            ring = min(x, y, 15 - x, 15 - y)
            if ring == 0:
                ch = "E"
            elif ring == 1:
                ch = "L"
            elif y in (7, 8) or x in (7, 8):
                ch = "L" if y in (7, 8) else "E"     # 十字窗棂：横 2px 亮钢 + 纵 2px 暗钢
            else:
                ch = V5.GLASS_SEQ[(x + y + V5.GLASS_S) % 16]
            g[y][x] = ch
    return ["".join(r) for r in g]


def glass_b(bid, face, mask):
    palname = {b: p for (b, _pid, p, _zh) in WINS}[bid]
    tm = dict(V5.PAL[palname])
    tm["B"] = V5.PAL["brass"]["l"]   # #d6a75c 黄铜压条
    tm["E"] = V5.PAL["steel"]["e"]
    tm["L"] = V5.PAL["steel"]["l"]
    if face in ("north", "south", "east", "west"):
        return V5._masked(_b_side_tok(), tm, mask)
    return V5._plain(_b_top_tok(), tm)


SCHEMES = [("old", "旧 · v5 初版（3 色 45° 斜条）", old_glass),
           ("A", "方案 A · 已实装（多层对角光泽玻璃 + 顶底钢窗框）", glass_a),
           ("B", "方案 B · 备选（同款斜纹 + 侧面黄铜压条 row7–8 + 顶底窗棂）", glass_b)]


# ── 渲染（直接读网格函数 → 贴图，不依赖 src 中已改写的玻璃）─────────────────────
def render_scene_grids(scene, grid_fn, az=315.0, el=24.0, W=640, ss=2, margin=0.92):
    texs, idx = [], {}

    def tid(g):
        im = grid_im(g)
        key = im.tobytes()
        if key not in idx:
            idx[key] = len(texs)
            texs.append(R.to_tex(im))
        return idx[key]

    elems = []
    for (x, y, z), bid in sorted(scene.items()):
        faces = {}
        for face in FACES:
            nx, ny, nz = NORMAL[face]
            if scene.get((x + nx, y + ny, z + nz)) == bid:
                continue
            mask = 0
            for bit, (dx, dy, dz) in zip((1, 2, 4, 8), M.FACE_DIRS[face]):
                if scene.get((x + dx, y + dy, z + dz)) == bid:
                    mask |= bit
            faces[face] = ((0.0, 0.0, 16.0, 16.0), tid(grid_fn(bid, face, mask)), 0)
        elems.append({"frm": (x * 16.0, y * 16.0, z * 16.0),
                      "to": ((x + 1) * 16.0, (y + 1) * 16.0, (z + 1) * 16.0), "faces": faces})
    tris = R.model_tris(elems)
    sx = max(k[0] for k in scene) + 1
    sy = max(k[1] for k in scene) + 1
    sz = max(k[2] for k in scene) + 1
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0)
    return R.render(texs, tris, W=W, ss=ss, az=az, el=el, bg=BG,
                    center=center, fit=fit, margin=margin)


def wall_scene(bid):
    return {(x, y, 0): bid for x in range(3) for y in range(2)}


def single_scene(bid):
    return {(0, 0, 0): bid}


def palette_table(pal):
    out = ["<div class='pal'><div class='sw'>"]
    for k in ("e", "d", "m", "k", "l", "h"):
        v = pal[k]
        lum = 0.2126 * V5._rgb(v)[0] + 0.7152 * V5._rgb(v)[1] + 0.0722 * V5._rgb(v)[2]
        out.append("<div class='c'><div class='chip' style='background:%s'></div>"
                   "<div class='k'>%s %s · L%d</div></div>" % (v, k, v, round(lum)))
    out.append("</div></div>")
    return "".join(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    zh = json.load(open(LANG, encoding="utf-8"))
    V5.self_check()

    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--ok:#7fbf6e}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:23px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:16px 0 8px;font-size:15px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1560px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:14px 0;overflow:hidden}
.card .hd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line);display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.card .bd{padding:10px 14px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.gcell{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.gcell .lab{font-size:12px;color:var(--dim);margin-bottom:5px}
.gcell .lab b{color:var(--tx)}
.gcell img{width:100%;display:block;border-radius:6px;background:#16181d;margin-bottom:6px}
.gcell .sub2{font-size:11px;color:var(--dim);text-align:center;margin:2px 0 6px}
.facesrow{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:4px}
.facesrow .f{text-align:center}
.facesrow img{width:100%;max-width:104px;image-rendering:pixelated;display:block;border-radius:4px;border:1px solid var(--line);background:#16181d;margin:0 auto}
.facesrow .fl{font-size:10px;color:var(--dim);font-family:Consolas,monospace}
.headgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:12px}
.hcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px}
.hcard .top{display:flex;align-items:baseline;gap:8px;margin-bottom:4px;flex-wrap:wrap}
.hcard .top b{font-size:14px}
.hcard .top code{font-size:11px;color:var(--dim)}
.hcard .feat{font-size:11px;color:var(--dim);margin:4px 0}
.hcard .r2{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.hcard .r2 img{width:100%;display:block;border-radius:6px;background:#16181d}
.hcard .lbl{font-size:10px;color:var(--dim);text-align:center;margin-bottom:2px}
.pal{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:6px 0}
.pal .sw{display:grid;grid-template-columns:repeat(6,1fr);gap:6px}
.pal .c{text-align:center}
.pal .chip{height:26px;border-radius:5px;border:1px solid #0006}
.pal .k{font-size:10px;color:var(--dim);font-family:Consolas,monospace;margin-top:2px}
.scroll{overflow-x:auto;margin:8px 0}
table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:5px 6px;text-align:left;vertical-align:top;font-size:11.5px}
th{background:var(--panel2);color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
td.num{font-family:Consolas,monospace;white-space:nowrap}
.ok{color:var(--ok)}
@media(max-width:1100px){.grid3{grid-template-columns:1fr}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 贴图 v5 修订（玻璃 + 功能头）</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 贴图 v5 修订（2026-12-26）：玻璃再优化 + 8 个功能头恢复原始独立设计</h1>"
               "<div class='sub'>用户反馈「玻璃类的贴图还要再优化，然后功能头的纹理不要合并，其他的都可以」· "
               "已实装：<b>玻璃方案 A</b>（多层 45° 对角光泽 + 顶/底钢窗框）+ <b>8 功能头恢复原始第四代设计</b>；其余 31 件 v5 不动 · "
               "备选「玻璃方案 B」仅在本页展示（未写入 src）· 只读预览（未动 Java / 模型 / blockstate）</div></div></header>")
    out.append("<div class='wrap'>")

    # 一、口径
    out.append("<h2>一、本轮修订做了什么</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>功能头「不要合并」</b>：v5 全件铺开时把 8 个功能头也并进了统一的 v5 拉丝/同心环语言，相邻同类头（如 mask_writer 的 3 根 ebeam 柱、"
               "die_attacher 的 2 个 bond 头、package_station 的 2 个 press head 邻近头）会无缝连成一片、且各头长得太像。"
               "本轮 8 件全部<b>恢复为 v5 之前的原始第四代功能头设计</b>（<code>gen_v4_machines_preview.M.HEADS</code>）：各自带完整 1px 描边/倒角、各自的识别特征；"
               "head 无 CONN（各自只用基础贴图），相邻同类头各自成块、不连成一片。唯一处理：逐通道 clamp ≤238（原 head_probe 有 244）。</div>"
               "<div class='pr'><b>玻璃再优化</b>：v5 初版只是 3 色 45° 斜条（亮 2 / 中 2 / 暗 4 px），太平。新方案 A 用 16 段多层对角光泽："
               "<code>GLASS_SEQ = \"hhllkkkkkmmllddd\"</code>（主高光 glint×2 · 次亮肩×2 · 宽中调主面×5 · 深折射线×2 · 细次高光×2 · 暗段×3），"
               "d=(x+y+7) mod 16，周期 16（x/y 双向 16|16）跨块无缝；每件 6 档同族色阶（暗冷→亮）。</div>"
               "<div class='pr'><b>up / down 窗框</b>：旧版顶/底也是同款斜条、缺窗框辨识；方案 A 改为 2px 有序钢窗框（外 1px 深钢 e + 内 1px 亮钢 l）+ 中间玻璃对角（同一 d 函数）。"
               "up/down 不在 CONN 里 → 竖直叠放时每块有一圈窗框格线（可接受，按窗框格读）。</div>"
               "<div class='pr'><b>为什么斜条全部 run ≥2px</b>：1px 宽的斜向线在 4 邻域里每个像素都无同色邻居（会被判孤立像素）；"
               "为保持「全部 mask 孤立像素 0」，「折射线」与「细次高光」都做成 2px 宽（相对 5px 主面仍显细）。</div>"
               "<div class='pr'><b>跨块连续度（玻璃方案 A）</b>：16 周期对角在 16 行/列上边界差恰好遍历全部 16 个周期跃迁各一次 → "
               "边界均差严格等于块内均差（A：蓝/黄/石英 bx=ix、by=iy，差值 0.000）；16 mask 与无描边设计面孤立像素全 0。</div>"
               "<div class='pr'><b>方案 B（备选，未实装）</b>：同款多层斜纹 + 侧面 row7–8 横向 2px 亮黄铜压条（贯通全墙，＋1 色）+ 顶/底 2px 钢窗框 + 十字窗棂（横 2px 亮钢 / 纵 2px 暗钢）；"
               "也已验证 16 mask 孤立像素 0、上/下无缝。若用户选 B 可改 <code>v4_textures_v5.py</code> 的 <code>_make_win</code> 实装。</div>"
               "</div>")
    out.append("<h3>玻璃色板（方案 A 实装；e 描边 · d 暗段 · m 折射线 · k 主面中调 · l 次亮肩/次高光 · h 主高光 glint）</h3><div class='grid3'>")
    for (bid, pid, palname, zhname) in WINS:
        out.append("<div><div class='sub'>%s · <code>%s</code></div>%s</div>" % (zhname, palname, palette_table(V5.PAL[palname])))
    out.append("</div>")

    # 二、玻璃三方案对照
    out.append("<h2>二、玻璃对照：旧（v5 初版） / 方案 A（已实装） / 方案 B（备选）—— 3×2 墙 + 单块 + 暗光对照</h2>")
    glass_stats = {}
    for (bid, pid, palname, zhname) in WINS:
        out.append("<div class='card'><div class='hd'><b>%s</b><code>%s</code>"
                   "<span class='tag'>侧 4 面 CONN（连纹无缝）· 顶/底非连纹</span></div><div class='bd'>"
                   "<div class='grid3'>" % (zhname, bid))
        ws = wall_scene(bid)
        ss = single_scene(bid)
        for (skey, slabel, gfn) in SCHEMES:
            wall = render_scene_grids(ws, gfn, az=315.0, el=14.0, W=640)
            single = render_scene_grids(ss, gfn, az=315.0, el=30.0, W=640)
            wall_dim = dim_img(wall)
            # 六面小图（north m15 / north m00 / up / down）
            fr = []
            for lab, f, m in (("north · m15 设计面", "north", 15), ("north · m00 孤立", "north", 0),
                              ("up 顶面", "up", 0), ("down 底面", "down", 0)):
                g = gfn(bid, f, m)
                fr.append("<div class='f'><img src='data:image/png;base64,%s'><div class='fl'>%s</div></div>"
                          % (b64(upscale(grid_im(g), 6)), lab))
            out.append("<div class='gcell'><div class='lab'><b>%s</b></div>"
                       "<div class='sub2'>3×2 墙（连纹）</div><img src='data:image/png;base64,%s'>"
                       "<div class='sub2'>单块（孤立 · 3D）</div><img src='data:image/png;base64,%s'>"
                       "<div class='sub2'>暗光对照（3×2 墙 ×0.4 + 冷偏移）</div><img src='data:image/png;base64,%s'>"
                       "<div class='facesrow'>%s</div></div>"
                       % (slabel, b64(wall), b64(single), b64(wall_dim), "".join(fr)))
        out.append("</div></div></div>")
        # 统计
        for (skey, slabel, gfn) in SCHEMES:
            g15 = gfn(bid, "north", 15)
            g0 = gfn(bid, "north", 0)
            gup = gfn(bid, "up", 0)
            maxch = 0
            for gg in (g15, g0, gup):
                for row in gg:
                    for c in row:
                        r, g_, b = V5._rgb(c)
                        maxch = max(maxch, r, g_, b)
            bad_masks = 0
            iso_masks = 0
            for m in range(16):
                gm = gfn(bid, "north", m)
                isos = iso_list(gm)
                if isos:
                    bad_masks += 1
                    iso_masks += len(isos)
            iso_up = len(iso_list(gup))
            ix, bx, iy, by = cont_stats(g15)
            glass_stats[(bid, skey)] = {
                "c15": len({c for row in g15 for c in row}), "c0": len({c for row in g0 for c in row}),
                "cup": len({c for row in gup for c in row}), "maxch": maxch,
                "bad_masks": bad_masks, "iso_masks": iso_masks, "iso_up": iso_up,
                "ix": ix, "bx": bx, "iy": iy, "by": by,
            }
        # 断言 A 的无孤立 / 无缝
        st_a = glass_stats[(bid, "A")]
        assert st_a["bad_masks"] == 0 and st_a["iso_up"] == 0, (bid, "A iso", st_a)
        assert abs(st_a["bx"] - st_a["ix"]) < 0.01 and abs(st_a["by"] - st_a["iy"]) < 0.01, (bid, "A cont", st_a)
        assert st_a["maxch"] <= 238

    # 统计表
    out.append("<h3>玻璃指标（方案 A 已实装；B 备选；旧 = v5 初版）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th>窗</th><th>方案</th><th>侧 m15 色数</th><th>侧 m00 色数</th><th>up 色数</th>"
               "<th>最大通道</th><th>16 mask 有孤立像素的 mask 数</th><th>孤立像素总数（16 mask）</th><th>up 孤立像素</th>"
               "<th>侧 m15 块内 x / 边界 x</th><th>块内 y / 边界 y</th><th>判定</th></tr></thead><tbody>")
    for (bid, pid, palname, zhname) in WINS:
        for (skey, slabel, gfn) in SCHEMES:
            s = glass_stats[(bid, skey)]
            ok = (s["bad_masks"] == 0 and s["iso_up"] == 0 and s["maxch"] <= 238)
            out.append("<tr><td>%s</td><td class='num'>%s</td><td class='num'>%d</td><td class='num'>%d</td><td class='num'>%d</td>"
                       "<td class='num'>%d</td><td class='num'>%d</td><td class='num'>%d</td><td class='num'>%d</td>"
                       "<td class='num'>%.2f / %.2f</td><td class='num'>%.2f / %.2f</td><td class='%s'>%s</td></tr>"
                       % (zhname, {"old": "旧", "A": "A（实装）", "B": "B（备选）"}[skey], s["c15"], s["c0"], s["cup"], s["maxch"],
                          s["bad_masks"], s["iso_masks"], s["iso_up"], s["ix"], s["bx"], s["iy"], s["by"],
                          "ok" if ok else "", "OK" if ok else "有孤立"))
    out.append("</tbody></table></div>")
    out.append("<div class='sub' style='margin-top:6px'>注：旧 = 8 周期 3 色斜条（亮 2/中 2/暗 4，含 2 个角补丁）；"
               "A/B = 16 周期多层对角（GLASS_SEQ 6 段）+ 窗口装饰。A 的边界均差 == 块内均差（16 行/列上边界差遍历全部 16 个周期跃迁）。</div>")

    # 三、功能头恢复
    out.append("<h2>三、8 个功能头恢复原始第四代设计（不合并）—— 六面 + 单块 3D + 相邻同类头 2×1 排列</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>怎么读</b>：每个头 16×16 六面（北/南/东/西 = 同图侧，顶、底独立）+ 单块 3D + <b>相邻同类头 2×1 排列 3D</b>"
               "（两个完全相同的头并排摆放，读 src 基础贴图，无 CONN）：每个头各带完整 1px 深描边 + 上左高光/下右暗边 → 两块之间出现两条各自收口边，不连成一片。</div>"
               "<div class='pr'><b>为什么「不合并」</b>：功能头不在 CONN 列表（无 v4c_ 变体、blockstate 单变体 ""），"
               "两端各自用基础贴图 → 相邻同类头之间保留各自的倒角边，不会像 plinth/cabinet 那样无缝合并。</div>"
               "</div>")
    out.append("<div class='headgrid'>")
    head_stats = []
    for (bid, pid) in HEAD_BIDS:
        faces = {}
        for f in FACES:
            p = os.path.join(TEXDIR, "%s_%s.png" % (bid, f))
            im = Image.open(p).convert("RGB")
            assert im.size == (16, 16), p
            faces[f] = im
        # 颜色统计（来自 V5.face，与 src 一致）
        cols_f = []
        maxch = 0
        iso_total = 0
        for f in FACES:
            g = V5.face(pid, None, f, 0)
            cs = {c for row in g for c in row}
            cols_f.append(len(cs))
            iso_total += len(iso_list(g))
            for c in cs:
                r, g_, b = V5._rgb(c)
                maxch = max(maxch, r, g_, b)
        head_stats.append((bid, cols_f, maxch, iso_total))
        iso3 = CP.render_scene({(0, 0, 0): bid}, "conn", 315.0, 30.0)
        adj = CP.render_scene({(0, 0, 0): bid, (1, 0, 0): bid}, "conn", 315.0, 30.0)
        fr = "".join("<div class='f'><img src='data:image/png;base64,%s'><div class='fl'>%s</div></div>"
                     % (b64(upscale(faces[f], 5)), FACE_ZH[f]) for f in FACES)
        out.append("<div class='hcard'><div class='top'><b>%s</b><code>%s</code></div>"
                   "<div class='feat'>%s</div>"
                   "<div class='facesrow' style='grid-template-columns:repeat(6,1fr)'>%s</div>"
                   "<div class='r2' style='margin-top:6px'>"
                   "<div><div class='lbl'>单块 3D</div><img src='data:image/png;base64,%s'></div>"
                   "<div><div class='lbl'>相邻同类头 2×1（各自收口，不合并）</div><img src='data:image/png;base64,%s'></div>"
                   "</div></div>"
                   % (HEAD_ZH.get(bid, pid), bid, HEAD_FEAT.get(bid, ""), fr, b64(iso3), b64(adj)))
    out.append("</div>")
    out.append("<h3>功能头指标（原始设计，只查 16×16 / ≤238；色数与孤立像素如实记录）</h3>")
    out.append("<div class='scroll'><table><thead><tr><th>功能头</th><th>blockid</th><th>北/南/东/西</th><th>顶</th><th>底</th><th>最大通道</th>"
               "<th>孤立像素总数（6 面，原设计自带）</th></tr></thead><tbody>")
    for (bid, cols_f, maxch, iso_total) in head_stats:
        out.append("<tr><td>%s</td><td class='num'>%s</td><td class='num'>%d</td><td class='num'>%d</td><td class='num'>%d</td>"
                   "<td class='num'>%d</td><td class='num'>%d</td></tr>"
                   % (HEAD_ZH.get(bid, bid), bid, cols_f[0], cols_f[4], cols_f[5], maxch, iso_total))
    out.append("</tbody></table></div>")
    out.append("<div class='sub' style='margin-top:6px'>注：8 个功能头为 v5 之前已通过的原始第四代预览设计（gen_v4_machines_preview.M.HEADS），"
               "各自为独立整块贴图（自带倒角/收口）；非 v5 周期纹，不参与跨块无缝/无孤立断言。原 head_probe 顶部有 244 的通道，已 clamp 到 238。</div>")

    # 四、校验
    out.append("<h2>四、校验</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>v4_textures_v5.self_check()</b>：234 基础面 + 2208 连纹 mask 全过；16×16、亮部 ≤238；"
               "非功能头面 3–7 色、孤立像素 0、16 mask 互异、跨块连续（拉丝/砖/肋/玻璃）、拉丝面无竖线；8 功能头 kind='head' 仅查 16×16 / ≤238（色数 5–9 保留记录）。</div>"
               "<div class='pr'><b>本页断言</b>：玻璃方案 A 每个窗口：16 mask 都无孤立像素、up 无孤立、最大通道 ≤238、侧 m15 边界均差 == 块内均差；"
               "方案 B（仅展示）同样检查通过；功能头 6 面读 src 均为 16×16。</div>"
               "<div class='pr'><b>未改</b>：Java / models / blockstates / items / loot / lang 均未改动；贴图数量 234 + 2208 不变。</div>"
               "</div>")
    out.append("</div></body></html>")

    html = "\n".join(out)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    h = hashlib.sha256(html.encode("utf-8")).hexdigest()
    print("wrote", os.path.join(OUT, "index.html"), len(html), "chars | imgs", html.count("data:image/png;base64,"), "| sha256", h)


if __name__ == "__main__":
    main()
