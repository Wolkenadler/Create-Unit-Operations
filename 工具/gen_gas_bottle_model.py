#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_gas_bottle_model.py —— 气瓶【方块 3D 模型】精修（**只出预览，默认不落盘**）
================================================================================

背景（用户原话，2026-10-04）
---------------------------
> 「**气瓶没有 3d 模型，你这是粗模，精修一下**」

一手核实：`models/block/gas_bottle_block.json` 现在是 **1 个 element 的方盒**
`[4,0,4]-[12,15,12]`，六面全糊同一张 `gas_bottle_b2.png` —— 那张贴图其实是一张
**正面视图**（16x16 里画着瓶颈 6px / 瓶身 8px / 中间一道 2px 的窗口），
糊到方盒上就成了"贴了一张画的盒子"。

做法（为什么是这一套）
----------------------
* 贴图**不重画**：那张 16x16 已经是一张**分区清楚的图集**
  （瓶颈/黄铜阀/奶油肩圈/瓶身/窗口/底座带），本脚本只**重新分配它的 UV 区域**到真几何上。
  调色板实测全部是本工程的声明锚点（`#F2EEE3 #E6E1D3 #D5CFBE #BDB6A3 #A29A86
  #D8D2C2 #A8A292 #7C7768 #3A3631` + 黄铜 `#C9A24A/#96742C`），**没有新色**。
* 几何沿用本工程既有的"**切角方 → 读作圆**"手法（`gas_lib._oct` 同款）：
  8 棱柱 = 1 个中心盒 + 4 个切角盒。**不用旋转元素**（UV/碰撞都好处理）。
* 现实参照 = **钢瓶**：底圈 → 瓶身 → 肩 → 颈 → 阀 → **顶部护圈/提手**。

两个形态候选
------------
* **A「直筒 + 顶护圈」** —— 贴近现在的剪影，最保守。
* **B「圆肩 + 提手」** —— 更瘦高、肩部两级收、顶部换成横提手（更"工业钢瓶"）。

用法
----
    python 工具/gen_gas_bottle_model.py             # 生成预览到 预览/气瓶/
    python 工具/gen_gas_bottle_model.py --check     # 只打印将写出的模型/校验，不落预览
    python 工具/gen_gas_bottle_model.py --selftest  # 注入自证（不写任何文件）
    python 工具/gen_gas_bottle_model.py --land A    # 🔴 把候选 A 落进 src（默认关）

退出码：0 正常；1 判据不过；2 参数/环境错误。
"""

import argparse
import io
import json
import os
import shutil
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import numpy as np                       # noqa: E402
import machine_render as MR              # noqa: E402
import pool_lib as PL                    # noqa: E402  (prune_zero_face_elements)

NS = "unit_operations"
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", NS)
OUT = os.path.join(ROOT, "预览", "气瓶")
TEX_BLOCK = os.path.join(ASSETS, "textures", "block", "gas_bottle_b2.png")
TEX_REF = NS + ":block/gas_bottle_b2"
# 🔴 窗贴片用的**白色遮罩**（16x16，窗那一块纯白）——复用物品态已有的那张，
#    不新增资产。ItemColors 只能染**带 tintindex 的独立面**，而窗现在是瓶身
#    贴图的一部分、没有独立面 ⇒ 必须补这层贴片，否则"物品也 3D"必丢自动上色。
TEX_WIN_REF = NS + ":item/gas_bottle_b2_win"
WIN_TEX = os.path.join(ASSETS, "textures", "item", "gas_bottle_b2_win.png")

FACES = ("north", "east", "south", "west", "up", "down")


# ───────────────────────────────────────────────────────────── UV 区域（读自那张 16x16）
# (u1, v1, u2, v2)，v 从上往下（MC 口径）
UV = {
    "foot":     (4, 14, 12, 16),   # 底座带（#D8D2C2 / #7C7768）
    "body":     (4, 6, 12, 14),    # 瓶身 8x8：左高光 F / 顶底 G / 右阴影 H,I **含窗口 J**
    "body_pln": (8, 6, 12, 14),    # 瓶身无窗的右半 —— 给 4 个切角面，避免窗口绕一圈
    "shoulder": (4, 5, 12, 6),     # 肩圈（#F2EEE3 奶油横带）
    "neck":     (4, 14, 12, 15),   # 颈（暖钢 #D8D2C2）
    "valve":    (5, 1, 11, 5),     # 黄铜阀（#C9A24A/#96742C）
    "collar":   (4, 14, 12, 15),   # 护圈/提手（同颈的暖钢）
    "dark":     (4, 15, 12, 16),   # 最暗那圈（#7C7768）
}


def E(name, frm, to, tile, face_tiles=None, group=None):
    """造一个本工程格式的 element：`visible[face] = (tile, rect, rot)`。

    `face_tiles` 里给的槽位用它自己的 uv 键，其余面用 `tile`。
    上下端面若被别的件盖住可以传 `("none",)` 表示"这面不画"（本脚本不用：
    0 面的 element 会让整个模型不加载，见 check_model_faces.py）。
    """
    ft = dict(face_tiles or {})
    vis = {}
    for f in FACES:
        key = ft.get(f, tile)
        vis[f] = (key, UV[key], 0)
    return dict(name=name, group=group or "bottle", frm=tuple(float(v) for v in frm),
                to=tuple(float(v) for v in to), visible=vis)


def oct_prism(prefix, y0, y1, r, cut, tile, corner_tile, group=None, cx=8.0, cz=8.0):
    """8 棱柱：中心方 + 4 条边 + **4 个角块**。

    只用轴对齐盒做不出 45° 面 ⇒ 本工程既有手法（`gas_lib._oct`）是**把四个角切掉**，
    但那会在轮廓上留出**可见的缺口**。这里把角补成**两级台阶**（角块比边窄一档），
    轮廓读作"削角"，缺口也基本封上。
    🔴 四个正面（n/s/w/e）各**一整块**拿完整 body UV —— 不要把一整个 rect 重复贴到
    共面的多块上（第一版就是这么错的：正面出现 3 条重复的窗口带）。
    """
    a, b = cx - r, cx + r
    d, e = cz - r, cz + r
    out = [
        E(prefix + ".c", (a + cut, y0, d + cut), (b - cut, y1, e - cut),
          corner_tile, {"up": corner_tile, "down": corner_tile}, group=group),
        # ── 四个正面：整块拿 body（含窗口）
        E(prefix + ".n", (a + cut, y0, d), (b - cut, y1, d + cut),
          tile, {"up": corner_tile, "down": corner_tile}, group=group),
        E(prefix + ".s", (a + cut, y0, e - cut), (b - cut, y1, e),
          tile, {"up": corner_tile, "down": corner_tile}, group=group),
        E(prefix + ".w", (a, y0, d + cut), (a + cut, y1, e - cut),
          tile, {"up": corner_tile, "down": corner_tile}, group=group),
        E(prefix + ".e", (b - cut, y0, d + cut), (b, y1, e - cut),
          tile, {"up": corner_tile, "down": corner_tile}, group=group),
    ]
    # 角块**不加**：轴对齐盒做出来的"角块"会外凸成鳍，反而更不像圆——
    # 只把切角留小（cut 小），缺口在 16px 下读作削角。
    return out


def window_patches(els_before, thickness=0.004):
    """在**瓶身四个正面**各贴一块薄片，面朝外那一面带 `tintindex: 0`。

    厚度取 `thickness=0.004`，单位是**模型元素坐标的单位 = 像素**（1 方块 = 16 像素）
    ⇒ 即 **0.00025 方块**。🔴 2026-10-05 订正：这里原来写「0.004 **方块单位**（≈0.064 px）」
    —— 把模型坐标当方块用了，与本轮那条真事故（`GasBottleRenderer` 漏 ÷16、
    气色窗被画到天上）是**同一个口误**。数值本身一直是对的（写进 JSON 的就是像素），
    只有注释漂了。
    * 这个厚度够躲开共面 z-fighting：薄片外表面在 `3.596 px`，瓶身正面在 `3.6 px`，
      差 `0.004 px`；薄片**内**表面与瓶身正面共面，但那个面朝 +Z、从外面看是背面
      ⇒ 被背面剔除，不会真的打起来；
    * 也**小到不影响模型占地**（`check_bottle_shape.py` 容差 0.05 ⇒ 形状仍判为一致）。

    玻璃片盖的正是贴图里那道窗（u6..8 × v7..13）映射到**瓶子那一段**的位置
    （本文件全程用像素口径）—— 与 `GasBottleRenderer` 里那几个常量同源
    （那边也是像素，只是**写顶点前必须 ÷16**，见该类 javadoc 的「单位」一节）。
    """
    xs = [c for e in els_before for c in (e["frm"][0], e["to"][0])]
    zs = [c for e in els_before for c in (e["frm"][2], e["to"][2])]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    # 瓶身段（与 geom_A 的 body 一致）：y 1.0..10.4，半径 4.4
    bx0, bx1, bz0, bz1 = 8 - 4.4, 8 + 4.4, 8 - 4.4, 8 + 4.4
    by0, by1 = 1.0, 10.4
    u0, u1 = 0.25, 0.75          # 窗在 body 贴图里的横向占比
    v0, v1 = 0.125, 0.875        # 纵向（自上而下）
    wx0 = bx0 + (bx1 - bx0) * u0
    wx1 = bx0 + (bx1 - bx0) * u1
    wz0 = bz0 + (bz1 - bz0) * u0
    wz1 = bz0 + (bz1 - bz0) * u1
    wyT = by1 - (by1 - by0) * v0
    wyB = by1 - (by1 - by0) * v1
    t = thickness
    out = []
    # 面朝外的那个面标 tintindex=0；其余面用同一张遮罩（反正被瓶身挡住）
    specs = (
        ("win.n", (wx0, wyB, bz0 - t), (wx1, wyT, bz0), "north"),
        ("win.s", (wx0, wyB, bz1), (wx1, wyT, bz1 + t), "south"),
        ("win.w", (bx0 - t, wyB, wz0), (bx0, wyT, wz1), "west"),
        ("win.e", (bx1, wyB, wz0), (bx1 + t, wyT, wz1), "east"),
    )
    for nm, frm, to, face in specs:
        vis = {f: ("TINTWIN", (6.0, 7.0, 8.0, 13.0), 0) for f in FACES}
        out.append(dict(name=nm, group="bottle", frm=tuple(float(v) for v in frm),
                        to=tuple(float(v) for v in to), visible=vis, tint_face=face))
    _ = (x0, x1, z0, z1)
    return out


def box(prefix, frm, to, tile, face_tiles=None, group=None):
    return [E(prefix, frm, to, tile, face_tiles, group=group)]


# ───────────────────────────────────────────────────────────────────── 几何
def _ring(prefix, y0, y1, r, t, tile, top_tile=None, cx=8.0, cz=8.0):
    """方环：4 根条围成一圈，**中间是空的**（钢瓶护圈 / 顶口都用它）。"""
    a, b = cx - r, cx + r
    d, e = cz - r, cz + r
    tt = top_tile or tile
    return [
        E(prefix + ".n", (a, y0, d), (b, y1, d + t), tile, {"up": tt, "down": tt}),
        E(prefix + ".s", (a, y0, e - t), (b, y1, e), tile, {"up": tt, "down": tt}),
        E(prefix + ".w", (a, y0, d + t), (a + t, y1, e - t), tile, {"up": tt, "down": tt}),
        E(prefix + ".e", (b - t, y0, d + t), (b, y1, e - t), tile, {"up": tt, "down": tt}),
    ]


def geom_A():
    """候选 A「直筒 + 顶护圈」：底圈 → 直筒瓶身 → 肩圈 → 颈 → 黄铜阀 → 开口护圈。

    切角面走 `dark`（`#7C7768`）—— 45° 的面本来就该比正面暗，否则轮廓糊成一个亮块。
    """
    els = []
    els += oct_prism("foot", 0.0, 1.0, 4.4, 1.1, "foot", "dark")
    els += oct_prism("body", 1.0, 10.4, 4.4, 1.1, "body", "dark")
    els += oct_prism("shoulder", 10.4, 11.8, 3.2, 0.9, "shoulder", "dark")
    els += box("neck", (7.0, 11.8, 7.0), (9.0, 13.6, 9.0), "neck")
    els += box("valve", (7.2, 13.6, 7.2), (8.8, 14.8, 8.8), "valve")
    els += _ring("collar", 13.0, 15.6, 2.6, 0.9, "collar", top_tile="neck")
    _ = NM_B
    return els


def geom_B():
    """候选 B「圆肩 + 提手」：更瘦高；肩分两级；顶部换成横提手（两根立柱 + 一根横梁）。"""
    els = []
    els += oct_prism("foot", 0.0, 0.9, 4.1, 1.0, "foot", "dark")
    els += oct_prism("body", 0.9, 9.8, 4.1, 1.0, "body", "dark")
    els += oct_prism("s1", 9.8, 11.0, 3.2, 0.8, "shoulder", "dark")   # 肩 第一级
    els += oct_prism("s2", 11.0, 12.1, 2.2, 0.6, "shoulder", "dark")   # 肩 第二级
    els += box("neck", (7.0, 12.1, 7.0), (9.0, 14.0, 9.0), "neck")
    els += box("valve", (7.3, 14.0, 7.3), (8.7, 15.0, 8.7), "valve")
    # 提手：两根立柱（在阀两侧）+ 一根横梁
    els += box("handle.w", (4.9, 12.1, 7.1), (6.3, 15.4, 8.9), "collar")
    els += box("handle.e", (9.7, 12.1, 7.1), (11.1, 15.4, 8.9), "collar")
    els += box("handle.top", (4.9, 15.4, 6.7), (11.1, 16.0, 9.3), "collar",
               {"down": "neck", "up": "neck"})
    return els


NM_B = "handle"


GEOMS = {"A": (geom_A, "直筒 + 顶护圈（保守，贴近现有剪影）"),
         "B": (geom_B, "圆肩 + 提手（更瘦高，更工业钢瓶）")}


# ───────────────────────────────────────────────────────────────────── 写出
def to_mc_model(els):
    """本工程 element（visible 三元组，uv 已在 0..16）-> MC block model dict。

    🔴 不走 `pool_lib.build_mc_model`：那支按 `ATLAS=64` 做 `uv*16/64` 换算，
    而本脚本的 UV 直接读自一张 16x16 贴图、**已经在 0..16**，再除一次就错了。
    """
    out = []
    for e in els:
        f = {}
        tint_face = e.get("tint_face")
        for face, (tile, rect, rot) in e["visible"].items():
            d = {"uv": [round(float(v), 4) for v in rect],
                 "texture": "#1" if tile == "TINTWIN" else "#0"}
            if face == tint_face:
                # 🔴 只有带 tintindex 的面才会被 ItemColors 染色 ——
                #    去掉它 = "物品也 3D" 但看不出装了什么（本判据的注入点）。
                d["tintindex"] = 0
            if rot:
                d["rotation"] = rot
            f[face] = d
        out.append({"name": e["name"],
                    "from": [round(float(v), 4) for v in e["frm"]],
                    "to": [round(float(v), 4) for v in e["to"]],
                    "faces": f})
    return {"credit": "Made with Blockbench", "parent": "block/block",
            "textures": {"0": TEX_REF, "1": TEX_WIN_REF, "particle": TEX_REF},
            "elements": out}


def item_model(model_ref, gui_scale=0.625):
    """3D 物品模型 = 直接引用方块模型 + display 变换（原版方块物品的标准做法）。"""
    return {
        "parent": model_ref,
        "display": {
            "gui": {"rotation": [30, 225, 0], "translation": [0, 0, 0],
                    "scale": [gui_scale, gui_scale, gui_scale]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0],
                       "scale": [0.25, 0.25, 0.25]},
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0],
                      "scale": [0.5, 0.5, 0.5]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0],
                                      "scale": [0.375, 0.375, 0.375]},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0],
                                      "scale": [0.4, 0.4, 0.4]},
            "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 0, 0],
                                     "scale": [0.4, 0.4, 0.4]},
        },
    }


def _bbox(els):
    xs = [c for e in els for c in (e["frm"][0], e["to"][0])]
    ys = [c for e in els for c in (e["frm"][1], e["to"][1])]
    zs = [c for e in els for c in (e["frm"][2], e["to"][2])]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def render_one(els, tex, w, az, el):
    tris = MR.model_tris(els, tex_default=0)
    x0, y0, z0, x1, y1, z1 = _bbox(els)
    return MR.render([tex], tris, W=w, ss=2, az=az, el=el,
                     center=((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0),
                     fit=(x0, y0, z0, x1, y1, z1), margin=0.94)


def sheet(rows, out_png, title, tile=240, pad=14, label_w=250, resample=None):
    from PIL import Image, ImageDraw, ImageFont
    F = "C:/Windows/Fonts/msyh.ttc"
    try:
        f_t = ImageFont.truetype(F, 28)
        f_r = ImageFont.truetype(F, 19)
        f_s = ImageFont.truetype(F, 15)
    except OSError:                                          # pragma: no cover
        f_t = f_r = f_s = ImageFont.load_default()
    ncol = max(len(r[1]) for r in rows)
    from PIL import ImageFont
    _ft = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 28)
    tw = _ft.getlength(title) + 40
    W = max(label_w + ncol * (tile + pad) + pad, int(tw))
    H = 76 + len(rows) * (tile + 34) + pad
    im = Image.new("RGB", (W, H), (24, 22, 20))
    dr = ImageDraw.Draw(im)
    dr.text((20, 16), title, font=f_t, fill=(245, 238, 220))
    y = 76
    for lab, imgs, sub in rows:
        dr.text((20, y + 90), lab, font=f_r, fill=(238, 232, 216))
        dr.text((20, y + 116), sub, font=f_s, fill=(150, 146, 134))
        for i, img in enumerate(imgs):
            x = label_w + i * (tile + pad)
            dr.rectangle([x - 6, y - 6, x + tile + 5, y + tile + 5], fill=(198, 198, 198))
            rs = resample if resample is not None else Image.LANCZOS
            im.paste(img.resize((tile, tile), rs), (x, y))
        y += tile + 34
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    return out_png




# ───────────────────────────────────────────── 装气预览（方块 4 向 × 气体 / 物品 GUI+手持）
# 气体代表色：与 `ModFluids.COLOR_*` / 各 `*_still.png` 主色一致（实测）
GAS_COLORS = {"empty": None, "chlorine": (0x87, 0x91, 0x5D),
              "hydrogen": (0xBA, 0xC3, 0xC4), "oxygen": (0x91, 0x9B, 0xAB)}
GAS_CN = {"empty": "空瓶（未装）", "chlorine": "装氯气", "hydrogen": "装氢气",
          "oxygen": "装氧气"}
WIN = (6, 7, 8, 13)   # 瓶身那道窗在贴图上的矩形（实测：J = #3A3631，u6..8 v7..13）


def gas_texture(base_im, colour):
    """把窗那一块换成该气体的代表色 —— 等价于 BER 在窗口上画一层 tint 过的面。"""
    im = base_im.copy()
    if colour is None:
        return im
    px = im.load()
    u0, v0, u1, v1 = WIN
    for y in range(v0, v1):
        for x in range(u0, u1):
            if px[x, y][3] > 0:
                px[x, y] = (colour[0], colour[1], colour[2], 255)
    return im


def preview_gases(els, base_im, out_dir):
    from PIL import Image
    rows = []
    for g in ("empty", "chlorine", "hydrogen", "oxygen"):
        tex = MR.to_tex(gas_texture(base_im, GAS_COLORS[g]))
        imgs = [render_one(els, tex, 300, az, 22) for az in (0, 90, 180, 270)]
        rows.append((GAS_CN[g], imgs,
                     "四个朝向 · 窗色 = %s" % ("贴图原色（深灰）" if GAS_COLORS[g] is None
                                              else "#%02X%02X%02X" % GAS_COLORS[g])))
    p = os.path.join(out_dir, "_气瓶方块_四朝向_空瓶_装氯_装氢_装氧.png")
    sheet(rows, p, "气瓶方块 · 四个朝向 × 装了什么气（窗色由罐里的流体决定）",
          tile=220, pad=12, label_w=210)
    print("[写盘] %s" % os.path.relpath(p, ROOT))

    # 物品态：GUI / 手持（第三人称 / 第一人称）
    tex_c = MR.to_tex(gas_texture(base_im, GAS_COLORS["chlorine"]))
    tex_h = MR.to_tex(gas_texture(base_im, GAS_COLORS["hydrogen"]))
    tex_e = MR.to_tex(base_im)
    r2 = []
    for g, tex in (("empty", tex_e), ("chlorine", tex_c), ("hydrogen", tex_h)):
        gui = render_one(els, tex, 300, 225, 25)
        held = render_one(els, tex, 300, 205, 12)
        r2.append((GAS_CN[g], [gui, held], "左：GUI 图标视角　右：手持视角（近似第三人称）"))
    p2 = os.path.join(out_dir, "_气瓶物品态3D_GUI_手持_空瓶_装氯_装氢.png")
    sheet(r2, p2, "气瓶物品态（3D 模型）· GUI 图标 vs 手持 · 装不同气",
          tile=280, pad=14, label_w=220)
    print("[写盘] %s" % os.path.relpath(p2, ROOT))




def load_landed_model(path, gas_im):
    """把**已落盘的** MC 模型 JSON 转成渲染器吃的 element 列表。

    贴图按槽位给索引：`#0` = 瓶身（不染）、`#1` = 窗遮罩（**换成该气体的颜色**）
    —— 这正是运行时 BER / ItemColors 干的事，离线等价位。
    """
    from PIL import Image
    d = json.load(open(path, encoding="utf-8"))
    keys = list(d.get("textures", {}).keys())
    win_key = next((k for k in keys if "win" in str(d["textures"][k])), None)
    els = []
    for e in d.get("elements") or []:
        vis = {}
        for f, spec in (e.get("faces") or {}).items():
            tex = spec.get("texture", "#0")
            idx = 1 if (win_key is not None and tex == "#" + win_key) else 0
            vis[f] = {"uv": spec["uv"], "texture": idx,
                      "rotation": spec.get("rotation", 0)}
        els.append({"name": e.get("name", "?"), "frm": tuple(e["from"]),
                    "to": tuple(e["to"]), "visible": vis})
    return els, gas_im


# ───────────────────────────────────────────────────────────────────── 自证
def selftest():
    """注入自证：把任一 element 的 visible 清空 ⇒ check_model_faces 必须红。"""
    import subprocess
    ok = True
    tmp = os.path.join(ROOT, "预览", "气瓶", "_selftest")
    shutil.rmtree(tmp, ignore_errors=True)
    root = os.path.join(tmp, NS)
    os.makedirs(os.path.join(root, "models", "block"))
    try:
        mc = to_mc_model(geom_A())
        good = os.path.join(root, "models", "block", "good.json")
        with open(good, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(mc, fh)
        bad_mc = json.loads(json.dumps(mc))
        bad_mc["elements"][0]["faces"] = {}
        bad = os.path.join(root, "models", "block", "bad.json")
        with open(bad, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(bad_mc, fh)
        # 也把 UV 越界注入一份
        uv_mc = json.loads(json.dumps(mc))
        uv_mc["elements"][0]["faces"]["up"]["uv"] = [0, 0, 99, 16]
        uvp = os.path.join(root, "models", "block", "baduv.json")
        with open(uvp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(uv_mc, fh)

        def run_faces():
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_model_faces.py"),
                                "--root", root], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            return r.returncode, r.stdout

        def run_uv():
            """⚠️ `check_model_uv.py` **没有 `--root`** —— 它的扫描根是模块级
            `ROOT`/`MODELS_DIR`。直接带 `--root` 跑会**静默扫 src**（射程外假绿，
            正是记忆 `mc-judge-fake-green-forms` 形态①）。这里走**薄封装**：
            import 后只改那两个全局，复用它原本的检查逻辑。"""
            import io as _io
            import contextlib
            import importlib
            sys.path.insert(0, HERE)
            cmu = importlib.import_module("check_model_uv")
            cmu.ROOT = ROOT      # 贴图解析按 ROOT 走 ⇒ 指真工程根
            cmu.MODELS_DIR = os.path.join(root, "models")
            buf = _io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cmu.main()
            return rc, buf.getvalue()

        def run_solid(paths):
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_model_solid.py")]
                               + paths, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            return r.returncode, r.stdout

        rc, out = run_faces()
        good_ = rc == 1 and "bad.json" in out
        ok &= good_
        print("  check_model_faces  零面注入 期望 red(rc=1) 实得 rc=%d %s"
              % (rc, "OK" if good_ else "★不符"))

        rc2, out2 = run_uv()
        good2 = rc2 == 1 and "baduv" in out2
        ok &= good2
        print("  check_model_uv     UV越界注入 期望 red(rc=1) 实得 rc=%d %s"
              % (rc2, "OK" if good2 else "★不符"))

        # 对照：只放干净模型时必须绿
        os.remove(bad)
        os.remove(uvp)
        rc3, _ = run_faces()
        rc4, _ = run_uv()
        nc, nout = run_solid([good])
        good3 = rc3 == 0 and rc4 == 0 and nc == 0
        ok &= good3
        print("  干净模型对照       期望 green(0,0,0) 实得 rc=%d,%d,%d %s"
              % (rc3, rc4, nc, "OK" if good3 else "★不符"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[自证%s] 零面 element / UV 越界 都能被点亮；干净模型不误报。" % ("通过" if ok else "★失败"))
    return ok


# ───────────────────────────────────────────────────────────────────── 主流程
def main():
    ap = argparse.ArgumentParser(description="气瓶方块 3D 模型精修（只出预览）")
    ap.add_argument("--check", action="store_true", help="只打印，不写预览")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--from-src", action="store_true",
                    help="用**已落盘的** src 模型渲最终窗色图（不是内存里的候选）")
    ap.add_argument("--preview-gas", action="store_true",
                    help="另出：方块四朝向 × 装不同气 + 物品 GUI/手持 的预览")
    ap.add_argument("--land", choices=("A", "B"), default=None,
                    help="🔴 把该候选写进 src（默认关；先看预览）")
    args = ap.parse_args()

    if args.selftest:
        print("注入自证（临时目录，不写 src）：")
        return 0 if selftest() else 1

    if not os.path.isfile(TEX_BLOCK):
        print("[错误] 找不到贴图 %s" % TEX_BLOCK)
        return 2

    from PIL import Image
    tex = MR.to_tex(Image.open(TEX_BLOCK))

    print("气瓶方块 3D 模型精修 · 贴图 = %s（16x16，只重排 UV，不重画）"
          % os.path.relpath(TEX_BLOCK, ROOT))
    built = {}
    for tag, (fn, desc) in GEOMS.items():
        els = fn()
        els = els + window_patches(els)
        mc = to_mc_model(els)
        n, _ = PL.prune_zero_face_elements(mc)
        n_empty = sum(1 for e in mc["elements"] if not e["faces"])
        maxuv = max((max(f["uv"]) for e in mc["elements"] for f in e["faces"].values()),
                    default=0)
        xs = [c for e in mc["elements"] for c in (e["from"][0], e["to"][0])]
        zs = [c for e in mc["elements"] for c in (e["from"][2], e["to"][2])]
        ys = [c for e in mc["elements"] for c in (e["from"][1], e["to"][1])]
        print("  候选 %s：%2d element  零面=%d  最大 UV %.1f  占地 x[%.1f,%.1f] z[%.1f,%.1f] y[%.1f,%.1f]"
              % (tag, len(mc["elements"]), n_empty, maxuv, min(xs), max(xs),
                 min(zs), max(zs), min(ys), max(ys)))
        built[tag] = (els, mc, desc)

    if args.check:
        print("\n[--check] 未写任何文件。")
        return 0

    if args.from_src:
        from PIL import Image as _I
        landed = os.path.join(ASSETS, "models", "block", "gas_bottle_block.json")
        base_im = _I.open(TEX_BLOCK).convert("RGBA")
        rows = []
        for g, cn in (("empty", "空瓶"), ("chlorine", "氯气"), ("hydrogen", "氢气"),
                      ("oxygen", "氧气")):
            gm = gas_texture(base_im, GAS_COLORS[g])
            win = _I.open(WIN_TEX).convert("RGBA") if os.path.isfile(WIN_TEX) else None
            wimg = (gas_texture(win, GAS_COLORS[g]) if win is not None else gm)
            els, _ = load_landed_model(landed, gm)
            texs = [MR.to_tex(gm), MR.to_tex(wimg)]
            imgs = []
            for az in (0, 90, 180, 270):
                tris = MR.model_tris(els, tex_default=0)
                x0, y0, z0, x1, y1, z1 = _bbox(els)
                imgs.append(MR.render(texs, tris, W=300, ss=2, az=az, el=22,
                                      center=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                                      fit=(x0, y0, z0, x1, y1, z1), margin=0.94))
            rows.append((cn, imgs, "窗色 = %s" % ("贴图原色" if GAS_COLORS[g] is None
                                                 else "#%02X%02X%02X" % GAS_COLORS[g])))
        p3 = os.path.join(OUT, "_最终_用落盘真模型渲_四朝向_空_氯_氢_氧.png")
        sheet(rows, p3, "气瓶方块（src 已落盘的真模型）· 四朝向 × 装什么气",
              tile=220, pad=12, label_w=180)
        print("[写盘] %s（模型 md5 %s）" % (
            os.path.relpath(p3, ROOT),
            __import__("hashlib").md5(open(landed, "rb").read()).hexdigest()))
        return 0

    if args.preview_gas:
        from PIL import Image as _I
        os.makedirs(OUT, exist_ok=True)
        preview_gases(built["A"][0], _I.open(TEX_BLOCK).convert("RGBA"), OUT)
        return 0

    os.makedirs(OUT, exist_ok=True)
    # 模型 JSON（预览树；落盘见 --land）
    for tag, (els, mc, desc) in built.items():
        p = os.path.join(OUT, "gas_bottle_block_%s.json" % tag)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(mc, indent=2, ensure_ascii=False) + "\n")
        ip = os.path.join(OUT, "item_gas_bottle_3d_%s.json" % tag)
        with open(ip, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(item_model("%s:block/gas_bottle_block_%s" % (NS, tag)),
                                indent=2, ensure_ascii=False) + "\n")
        print("[写盘] %s" % os.path.relpath(p, ROOT))
        print("[写盘] %s" % os.path.relpath(ip, ROOT))

    # 旧模型（现状 = 1 个方盒）也渲一张，做对比
    old = {"elements": [{"name": "bottle", "from": [4, 0, 4], "to": [12, 15, 12],
                         "faces": {f: {"uv": UV["body"], "texture": "#0"} for f in FACES}}]}
    old_els = [dict(name="bottle", frm=(4.0, 0.0, 4.0), to=(12.0, 15.0, 12.0),
                    visible={f: ("body", UV["body"], 0) for f in FACES})]

    rows = []
    rows.append(("现状（1 个方盒）", [render_one(old_els, tex, 420, 210, 32)],
                 "src 现在就是这样：一张正面视图糊在立方体上"))
    for tag, (els, mc, desc) in built.items():
        rows.append(("候选 %s" % tag,
                     [render_one(els, tex, 420, 210, 32),
                      render_one(els, tex, 420, 210, 58)],
                     "%s ｜ 斜视 32° / 俯视 58°" % desc))
    p = os.path.join(OUT, "_气瓶方块3D_候选A_B_对比.png")
    sheet(rows, p, "气瓶方块 3D 精修 · 现状 vs 候选A vs 候选B（贴图未改，只重排 UV）",
          tile=268, pad=16, label_w=280)
    print("[写盘] 对比图 %s" % os.path.relpath(p, ROOT))

    # 物品态两方案
    rows2 = []
    rows2.append(("方案 A · 物品仍平面",
                  [Image.open(os.path.join(ASSETS, "textures", "item",
                                           "gas_bottle_b2.png")).convert("RGBA")],
                  "保留 neoforge:fluid_container ⇒ **按所装气体自动上色**（现状能力不变）"))
    rows2.append(("方案 B · 物品也 3D",
                  [render_one(built["A"][0], tex, 420, 225, 25)],
                  "换掉 fluid_container ⇒ 有真 3D，但**丢掉按气体上色**（代价见报告）"))
    p2 = os.path.join(OUT, "_气瓶物品态_方案A平面_vs_方案B3D.png")
    from PIL import Image as _I
    sheet(rows2, p2, "气瓶物品态 · 方案A（平面 + 自动上色） vs 方案B（3D，失去自动上色）",
          tile=300, pad=16, label_w=320, resample=_I.NEAREST)   # 图标必须最近邻放大
    print("[写盘] 物品态对照 %s" % os.path.relpath(p2, ROOT))

    if args.land:
        tag = args.land
        dst = os.path.join(ASSETS, "models", "block", "gas_bottle_block.json")
        if os.path.isfile(dst):
            print("[落盘基线] 覆盖前 md5 = %s"
                  % __import__("hashlib").md5(open(dst, "rb").read()).hexdigest())
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(built[tag][1], indent=2, ensure_ascii=False) + "\n")
        print("[落盘] 候选 %s -> %s" % (tag, os.path.relpath(dst, ROOT)))

    print("\n完成。预览 → %s" % os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
