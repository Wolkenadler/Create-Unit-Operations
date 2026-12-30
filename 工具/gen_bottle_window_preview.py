#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_bottle_window_preview.py —— 气瓶「窗里有气色」的前后对照预览（离线渲染）
================================================================================

它演示什么
----------
🔴 **2026-10-05 重做**（按定案后的真根因）。本脚本原来演示的是**已被推翻的结论**
（「quad 画在窗片自己的厚度里 ⇒ 被遮罩挡掉」）—— 那个故事解释不了任何东西：
quad 当时根本不在窗片附近。真根因是**单位**：

* 模型的 `from`/`to` 是**像素**（1 方块 = 16 像素），`VertexConsumer` 要的是**方块单位**；
* `GasBottleRenderer` 原来**没有 ÷16** ⇒ 窗上的染色面被画到离本体
  **3.594 ~ 12.406 方块**远、**2.175 ~ 9.225 方块**高的地方 ——
  用户看到的就是「**天上悬着两块巨大的半透明气色板**」
  （截图 `问题图片/2026-10-05_23.18.16.png`）；同时**瓶身的窗一点气色都没有**
  （方块态没有 BlockColors，窗上剩下的只是那层**纯白**遮罩）。

本脚本用**真 z-buffer**（`工具/machine_render.py`，逐像素比深度，不是画家算法）
渲出三件事对照：

* **真·修复前（广角）**：瓶子小得可怜，气色板飞到 3.6~12.4 方块外 —— 复刻用户那张截图；
* **真·修复前（近景）**：凑近看瓶子 ⇒ **窗是白的**（「装了气但窗还是灰白的」就此成立）；
* **修复后（近景）**：quad 落在 `3.564 px`（= 窗片外表面 `3.596 px` 再往外 `0.032 px`
  = `INSET 0.002 方块`）⇒ **窗上正是气体的颜色**；
* **空瓶（对照）**：没有 quad，窗 = 遮罩本色（**纯白**，不是"深灰"）。

⚠️ 这是**离线等价位**，不是真机截图：
  * 真机里那层是 BER 用 `RenderType.translucent()` 画的流体 still 贴图；
  * 这里把它当成一层**不透明**的面渲进 z-buffer（四条自建气色 still 贴图 alpha 全是 255，
    深度竞争关系与真机一致）；
  * 本脚本全程用**模型的像素口径**做坐标 —— 所以「真·修复前」那一排是把
    渲染器真正写出去的**方块**坐标（3.594 等）×16 换算回像素（= 57.5 等）。

用法
----
    python 工具/gen_bottle_window_preview.py            # 写 预览/气瓶/
    python 工具/gen_bottle_window_preview.py --out <png>
"""

import argparse
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import machine_render as MR                     # noqa: E402  （本工程的软件光栅器）

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODEL = os.path.join(ASSETS, "models", "block", "gas_bottle_block.json")
TEX_BODY = os.path.join(ASSETS, "textures", "block", "gas_bottle_b2.png")
TEX_WIN = os.path.join(ASSETS, "textures", "item", "gas_bottle_b2_win.png")

GASES = {"chlorine": ("氯气", "chlorine_still.png"),
         "hydrogen": ("氢气", "hydrogen_still.png"),
         "oxygen": ("氧气", "oxygen_still.png")}

#: 🔴 模型元素坐标的单位：1 方块 = 16 像素（落盘模型 win.* 就是像素）。
PX_PER_BLOCK = 16.0
#: 渲染器里那个 `INSET` —— **方块**单位（0.002）；换算到本脚本的像素口径要 ×16。
INSET_PX = 0.002 * PX_PER_BLOCK

#: 窗片四片「朝外那一面」的平面（与模型 win.* 逐字一致，**像素**）与在面矩形。
WIN_PLANE = {"north": 3.596, "south": 12.404, "west": 3.596, "east": 12.404}
WIN_RECT = {"north": ("x", 5.8, 10.2), "south": ("x", 5.8, 10.2),
            "west": ("z", 5.8, 10.2), "east": ("z", 5.8, 10.2)}
WIN_Y = (2.175, 9.225)

#: **修复后**实际画在哪（本脚本的**像素**口径）：窗片外表面再往外 `INSET`（0.032 px）。
#: 推导：渲染器写出去的方块坐标 = `WIN_PLANE/16 ± INSET`；本脚本 ×16 回到像素
#: ⇒ `WIN_PLANE ± INSET*16`。
NEW_PLANE = {f: (WIN_PLANE[f] - INSET_PX) if f in ("north", "west")
             else (WIN_PLANE[f] + INSET_PX) for f in WIN_PLANE}
NEW_RECT = dict(WIN_RECT)
NEW_Y = WIN_Y

#: 🔴 **真·修复前**实际画在哪：渲染器漏了 ÷16 ⇒ 它写出去的**方块**坐标
#: （`WIN_PLANE/16 ± INSET`）被当成最终值，回到像素口径就是
#: `WIN_PLANE ± INSET*16*16` —— 整整放大 16 倍（= 3.594 方块 = 57.5 px 那一套）。
BUGGY_PLANE = {f: NEW_PLANE[f] * PX_PER_BLOCK for f in WIN_PLANE}
BUGGY_RECT = {f: (ax, lo * PX_PER_BLOCK, hi * PX_PER_BLOCK)
              for f, (ax, lo, hi) in WIN_RECT.items()}
BUGGY_Y = (WIN_Y[0] * PX_PER_BLOCK, WIN_Y[1] * PX_PER_BLOCK)

EPS = 0.0015          # tint 薄片的厚度（只为让 model_tris 有 from/to；不影响外表面坐标）


def load_model_elements():
    """落盘的方块模型 → 渲染器吃的 element 列表（贴图槽 0=瓶身 / 1=窗遮罩）。"""
    d = json.load(open(MODEL, encoding="utf-8"))
    keys = list(d.get("textures", {}).keys())
    win_key = next((k for k in keys if "win" in str(d["textures"][k])), None)
    els = []
    for e in d.get("elements") or []:
        vis = {}
        for f, spec in (e.get("faces") or {}).items():
            tex = spec.get("texture", "#0")
            vis[f] = {"uv": spec["uv"],
                      "texture": 1 if (win_key and tex == "#" + win_key) else 0,
                      "rotation": spec.get("rotation", 0)}
        els.append({"frm": tuple(e["from"]), "to": tuple(e["to"]), "visible": vis})
    return els


def tint_elements(planes, rects=None, ywin=None):
    """四片 tint quad（每片只给朝外那一个面，贴图槽 2 = 该气体的 still 贴图）。

    @param planes 四个面的平面（本脚本的**像素**口径；真品见 {@link NEW_PLANE}）
    @param rects  面内矩形（默认 {@link WIN_RECT}；真·修复前传 {@link BUGGY_RECT}）
    @param ywin   上下沿（默认 {@link WIN_Y}；真·修复前传 {@link BUGGY_Y}）
    """
    rects = rects if rects is not None else WIN_RECT
    ywin = ywin if ywin is not None else WIN_Y
    out = []
    for face in ("north", "south", "west", "east"):
        axis, lo, hi = rects[face]
        p = planes[face]
        frm = [0.0, ywin[0], 0.0]
        to = [0.0, ywin[1], 0.0]
        idx = {"x": 0, "y": 1, "z": 2}[axis]
        frm[idx], to[idx] = lo, hi
        if face == "north":
            frm[2], to[2] = p, p + EPS
        elif face == "south":
            frm[2], to[2] = p - EPS, p
        elif face == "west":
            frm[0], to[0] = p, p + EPS
        else:
            frm[0], to[0] = p - EPS, p
        out.append({"frm": tuple(frm), "to": tuple(to),
                    "visible": {face: {"uv": [0, 0, 16, 16], "texture": 2,
                                       "rotation": 0}}})
    return out


#: 近景取景（只看瓶子自己）与广角取景（要装下飞出去的气色板）。
#: 广角那一框把 0..205 px 全收进来 —— 真·修复前的板在 57.5~198.5 px，正好在框内。
CLOSE = dict(center=(8.0, 8.0, 8.0), fit=(3.4, 0.0, 3.4, 12.6, 16.0, 12.6))
WIDE = dict(center=(99.5, 74.0, 99.5), fit=(-6.0, -6.0, -6.0, 205.0, 154.0, 205.0))


def render_one(els, textures, w, az, el, view=None):
    tris = MR.model_tris(els)
    view = view if view is not None else CLOSE
    return MR.render(textures, tris, W=w, ss=2, az=az, el=el,
                     center=view["center"], fit=view["fit"], margin=0.92)


def sheet(rows, out_png, title, tile=250, pad=12, label_w=300):
    from PIL import Image, ImageDraw, ImageFont
    F = "C:/Windows/Fonts/msyh.ttc"
    try:
        f_t = ImageFont.truetype(F, 30)
        f_r = ImageFont.truetype(F, 20)
        f_s = ImageFont.truetype(F, 15)
    except OSError:                                   # pragma: no cover
        f_t = f_r = f_s = ImageFont.load_default()
    ncol = max(len(r[1]) for r in rows)
    W = max(label_w + ncol * (tile + pad) + pad, int(f_t.getlength(title)) + 40)
    H = 84 + len(rows) * (tile + 40) + pad
    im = Image.new("RGB", (W, H), (24, 22, 20))
    dr = ImageDraw.Draw(im)
    dr.text((20, 18), title, font=f_t, fill=(245, 238, 220))
    y = 84
    for lab, imgs, sub in rows:
        dr.text((20, y + 92), lab, font=f_r, fill=(238, 232, 216))
        dr.text((20, y + 120), sub, font=f_s, fill=(150, 146, 134))
        for i, img in enumerate(imgs):
            x = label_w + i * (tile + pad)
            dr.rectangle([x - 6, y - 6, x + tile + 5, y + tile + 5], fill=(198, 198, 198))
            im.paste(img.resize((tile, tile), Image.LANCZOS), (x, y))
        y += tile + 40
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    return out_png


def gas_tex(name):
    from PIL import Image
    return MR.to_tex(Image.open(os.path.join(ASSETS, "textures", "block",
                                             GASES[name][1])))


def main():
    ap = argparse.ArgumentParser(description="气瓶窗色 前/后 对照预览")
    ap.add_argument("--out", default=os.path.join(ROOT, "预览", "气瓶",
                                                  "_窗色_修复前vs修复后.png"))
    args = ap.parse_args()

    from PIL import Image
    body = MR.to_tex(Image.open(TEX_BODY))
    win = MR.to_tex(Image.open(TEX_WIN))
    base = load_model_elements()

    azs = (0, 90, 180, 270)

    def row(label, sub, tex_idx2, tint=None, view=None):
        """一行 = 四个方位角。tint=None ⇒ 只有方块本身（空瓶）。"""
        els = base + (tint_elements(*tint) if tint else [])
        texs = [body, win, tex_idx2]
        return (label, [render_one(els, texs, 250, az, 22, view) for az in azs], sub)

    empty = MR.to_tex(Image.new("RGBA", (16, 16), (0, 0, 0, 0)))
    chl = gas_tex("chlorine")
    hyd = gas_tex("hydrogen")

    rows = [
        # 空瓶：没有 quad，窗上就是那层**纯白**遮罩
        row("空瓶（对照）", "没有 quad ⇒ 窗 = 遮罩本色（纯白，不是「深灰」）",
            empty, None, CLOSE),
        # 🔴 真·修复前（广角）：复刻用户那张截图 —— 瓶子小得可怜，气色板飞在远处
        row("真·修复前 · 氯气（广角）",
            "漏 ÷16 ⇒ quad 被画到 3.6~12.4 方块外：瓶子在左下、气色板悬在远处",
            chl, (BUGGY_PLANE, BUGGY_RECT, BUGGY_Y), WIDE),
        # 🔴 真·修复前（近景）：凑近看 = 用户 2026-10-04 那条「装了气但窗还是灰白的」
        row("真·修复前 · 氯气（近景）",
            "凑近看瓶子：窗里一点气色都没有（方块态没有 BlockColors）",
            chl, (BUGGY_PLANE, BUGGY_RECT, BUGGY_Y), CLOSE),
        # 修复后（近景）：气色正好落在窗上
        row("修复后 · 氯气（近景）",
            "quad 落在 3.564 px（窗片外面 0.032 px = INSET 0.002 方块）⇒ 窗上是气色",
            chl, (NEW_PLANE, NEW_RECT, NEW_Y), CLOSE),
        row("修复后 · 氢气（近景）", "同一处修法，换一种气（窗随气种变色没丢）",
            hyd, (NEW_PLANE, NEW_RECT, NEW_Y), CLOSE),
    ]

    p = sheet(rows, args.out,
              "气瓶方块 · 气色窗画在哪（离线 z-buffer 复现「像素当方块用」这条真事故）")
    print("[写盘] %s" % os.path.relpath(p, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
