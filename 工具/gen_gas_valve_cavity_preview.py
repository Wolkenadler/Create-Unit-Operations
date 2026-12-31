#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_gas_valve_cavity_preview.py -- 气体阀门「管道内壁暗腔 = 纯黑」的**定稿对照图**。

用户 2026-10-04：「**气体阀门用纯黑**」「我的黑色腔指的是图片最右侧橙色的机械动力原版的
管道的那种黑色**直接糊上去**」。

本脚本**只出预览**，不写任何 src 资产（模型/贴图由 gen_gas_valve.py / gen_gas_blocks.py
/ gen_gas_pump_assets.py 生成，本脚本只读它们的产物）。产出：

    预览/气体阀门/暗腔_纯黑_定稿_vs_Create原版管道.png

同框对照三件事：
  1. **Create 原版** `fluid_pipe`（死端口，直接从 jar 里读其模型 + 贴图渲染）；
  2. **我们的气体阀门**（从 src 的 gas_valve.json / gas_valve_open.json 渲染，读的是
     已由生成器涂黑的 gas_parts.png，端口看进去是纯黑腔）；
  3. **图集色块**：Create `pipes_connected.png` 的纯黑区 vs 我们 `gas_parts.png` 瓦片(0,80)，
     各自标出实测 rgb 与像素数（都是 (0,0,0)）。

用法（工程根目录）：python 工具/gen_gas_valve_cavity_preview.py
"""

import io
import os
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import numpy as np                       # noqa: E402
from PIL import Image, ImageDraw         # noqa: E402

import gen_gas_valve as GV               # noqa: E402  (阀门模型 + 渲染)
import gen_pools as GP                   # noqa: E402  (中文字体)
import create_pipe_ref as CR             # noqa: E402  (Create 原版管道)

OUT = os.path.join(ROOT, "预览", "气体阀门")
JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")
GAS_PARTS = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "block", "gas_parts.png")
BG = (0x1A, 0x18, 0x16, 255)
FG = (240, 234, 224, 255)
PANEL_W = 520


def create_black_patch():
    """Create pipes_connected.png 里那块纯黑（bbox + 像素数 + 8x8 切片）。"""
    z = zipfile.ZipFile(JAR)
    a = np.asarray(Image.open(io.BytesIO(z.read(
        "assets/create/textures/block/pipes_connected.png"))).convert("RGBA"))
    m = (a[:, :, 0] == 0) & (a[:, :, 1] == 0) & (a[:, :, 2] == 0) & (a[:, :, 3] > 0)
    ys, xs = np.where(m)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
    return a[y0:y1 + 1, x0:x1 + 1], int(m.sum()), (x0, y0, x1, y1)


def ours_black_patch():
    """gas_parts.png 瓦片 (0,80) 整格纯黑（16x16）。"""
    a = np.asarray(Image.open(GAS_PARTS).convert("RGBA"))
    t = a[80:96, 0:16]
    m = (t[:, :, 0] == 0) & (t[:, :, 1] == 0) & (t[:, :, 2] == 0) & (t[:, :, 3] > 0)
    return t, int(m.sum())


def main():
    os.makedirs(OUT, exist_ok=True)
    font = GP.get_font(15)
    font_s = GP.get_font(13)

    # ---- 渲染三块 ----------------------------------------------------------
    cjar = CR.Jar(CR.JAR)
    create_im, _ = CR.render_state(cjar, {"north": "true"}, W=PANEL_W,
                                   az=110.0, el=10.0)
    closed = GV.finalize(GV.build(False), "closed")
    open_ = GV.finalize(GV.build(True), "open")
    ours_closed = GV.render_els(closed, 252, 12, W=PANEL_W)
    ours_open = GV.render_els(open_, 252, 12, W=PANEL_W)

    # ---- 图集色块 ----------------------------------------------------------
    cb, cn, cbox = create_black_patch()
    ob, on = ours_black_patch()
    SHOW = 200
    cimg = Image.fromarray(cb).resize(
        (SHOW, int(round(SHOW * cb.shape[0] / cb.shape[1]))), Image.NEAREST)
    oimg = Image.fromarray(ob).resize(
        (SHOW, int(round(SHOW * ob.shape[0] / ob.shape[1]))), Image.NEAREST)

    # ---- 排版 --------------------------------------------------------------
    pad, cap, lh = 14, 30, 26
    panels = [("Create 原版 fluid_pipe（死端口，从 jar 渲染）", create_im),
              ("我们的气体阀门 · 关态（端口看进去 · 纯黑腔）", ours_closed),
              ("我们的气体阀门 · 开态（端口看进去 · 纯黑腔）", ours_open)]
    W = pad + sum(im.width + pad for _, im in panels)
    row1H = max(im.height for _, im in panels) + cap
    swH = lh + cimg.height + lh + oimg.height + lh
    H = pad + row1H + swH + pad
    board = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(board)

    x = pad
    for label, im in panels:
        board.alpha_composite(im.convert("RGBA"), (x, pad))
        d.text((x + 2, pad + im.height + 6), label, fill=FG, font=font)
        x += im.width + pad

    sy = pad + row1H + 6
    d.text((pad, sy), "图集色块（同框放大 · 都是实测）：", fill=FG, font=font)
    sy += lh
    board.alpha_composite(cimg.convert("RGBA"), (pad, sy))
    d.text((pad + 2, sy + cimg.height + 4),
           "Create pipes_connected.png 纯黑 rgb=(0,0,0) · %d px · bbox=%s"
           % (cn, cbox), fill=FG, font=font_s)
    sy += cimg.height + lh
    board.alpha_composite(oimg.convert("RGBA"), (pad, sy))
    d.text((pad + 2, sy + oimg.height + 4),
           "我们的 gas_parts.png 瓦片(0,80) 纯黑 rgb=(0,0,0) · %d px"
           % on, fill=FG, font=font_s)

    out = os.path.join(OUT, "暗腔_纯黑_定稿_vs_Create原版管道.png")
    board.convert("RGB").save(out)
    print("preview -> %s" % os.path.relpath(out, ROOT).replace("\\", "/"))
    print("   Create black px=%d bbox=%s | ours tile(0,80) black px=%d" % (cn, cbox, on))


if __name__ == "__main__":
    main()
