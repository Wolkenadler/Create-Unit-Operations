# -*- coding: utf-8 -*-
"""
工具/gen_manual_image_preview.py -- 「工法手册配图」三态对照预览（只出 PNG）。

本脚本是**新增**的，SCOPE 严格受限：
    * 只读 预览/光刻机结构件/*.png 与 src/.../textures/gui/manual_page.png
    * 只写 预览/手册配图/*.png
    * **不改 src/ 任何文件、不改工具/ 任何既有脚本、不跑任何既有生成器、不跑 gradle**

目的：工法手册上一轮给光刻机教程加了 5 张配图，源图是 RGB、无 alpha、
底色近黑 (24,22,20) ⇒ 在米色纸面上是一块深色方块。本脚本出三种处理方式的
对照预览，供用户挑方案：
    A 现状（深底不透明）
    B 去背透明（把近黑底抠掉）
    C 去背 + 描边（防浅色件与纸面糊在一起）

抠图方法（见 key_alpha）：
    1) 实测源图底色 = (24,22,20)（渲染器 pool_render.render 的默认 bg）。
    2) 切比雪夫距离 d = max|C-bg|；d <= T_KEY 的像素视作「背景候选」。
    3) 从四条边**泛洪填充**（只吃与边框连通的背景候选）—— 不是全局阈值，
       这样机器内部的深色部件即使颜色接近底色也不会被误抠成洞。
    4) 不透明区**腐蚀 ERODE 像素**（把边缘那圈「与底色混合过的暗边」切掉，
       否则浅色件边缘会挂一圈暗晕），再**高斯羽化 FEATHER**做软边。
    ⇒ 代价：模型外轮廓整体**缩水约 ERODE 像素**（源分辨率），如实记录。

跑法：cd 工具 && python gen_manual_image_preview.py

🔴 2026-10-06 追记（**本脚本已定格为"决策留档"**）：用户看完本脚本的三态对照后拍板
   **C 方案（去背 + 描边）+ 从源头出 alpha**。落地方案**不在本脚本**，而是：
     · 渲染器 `工具/pool_render.py` 的 `render(..., alpha=True)` —— alpha 直接取自
       z-buffer（画过 = 不透明），不是本脚本那种"抠底色 + 泛洪 + 腐蚀"的近似；
     · 生成器 `工具/gen_lithography.py` 的 `apply_manual_stroke()` / `save_manual()`
       —— 描边色 #3A3631、不透明度 235 与**外扩**形态沿用这里的口径。
   ⇒ **本脚本不再产出出货物**，只用来留"当时给人挑的三态"。改描边口径要改
     `gen_lithography.py`（那里是唯一真相源）；本文件里的同名常量**不要**再跟着改，
     免得又变成两本账。
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "预览", "光刻机结构件")
OUT = os.path.join(ROOT, "预览", "手册配图")
PAGE_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "textures", "gui", "manual_page.png")

# ── 实测常量（不是猜的）───────────────────────────────────────────────
BG = (24, 22, 20)          # 源图底色：pool_render.render(bg=...) 的默认值，实测四角一致
PAPER = (242, 238, 227)    # 手册纸面 #F2EEE3：gen_manual.py H("F2EEE3")，实测 manual_page.png
INK = (58, 54, 49)         # 手册标题带墨色 #3A3631，用于描边
CHECK_A, CHECK_B = (206, 206, 206), (170, 170, 170)

# 抠图参数
T_KEY = 3          # 泛洪的「背景候选」切比雪夫容差（底色是纯平色，3 很保守）
ERODE = 1          # 不透明区腐蚀像素数（切掉混合边）
FEATHER = 0.6      # 羽化半径（像素）

# 手册几何（逐字抄自 ManualLayout，见报告）
PANEL_U, PANEL_V, PANEL = 20, 0, 192
CONTENT_X, CONTENT_Y, CONTENT_W, LINE_H, VISIBLE_LINES = 34, 50, 164, 10, 11

FONT = "C:/Windows/Fonts/msyh.ttc"
FONTB = "C:/Windows/Fonts/msyhbd.ttc"


def fnt(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


# ══════════════════════════════════════════════════════════════════
#  抠图
# ══════════════════════════════════════════════════════════════════

def exterior_mask(rgb, t_key=T_KEY):
    """从四条边泛洪的背景掩码（True=与边框连通的近底色区）。"""
    d = np.max(np.abs(rgb.astype(np.int32) - np.array(BG, dtype=np.int32)), axis=2)
    m = np.where(d <= t_key, 255, 0).astype(np.uint8)
    # 🔴 必须走 frombytes：Image.fromarray 出来的图 ImageDraw.floodfill 会**静默不动**
    #    （PIL 12.3.0 实测，跑完一个像素都没改），换成 frombytes 才生效。
    im = Image.frombytes("L", (m.shape[1], m.shape[0]), m.tobytes())
    w, h = im.size
    px = im.load()
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
             (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]
    for s in seeds:
        if px[s] == 255:
            ImageDraw.floodfill(im, s, 128, thresh=0)
    return np.asarray(im) == 128


def key_alpha(rgb):
    """返回 (alpha float[0..1], 统计 dict)。"""
    ext = exterior_mask(rgb)
    op = np.where(ext, 0, 1).astype(np.uint8) * 255
    im = Image.fromarray(op, "L")
    before = np.asarray(im).astype(np.int32)
    if ERODE > 0:
        im = im.filter(ImageFilter.MinFilter(2 * ERODE + 1))
    after = np.asarray(im).astype(np.int32)
    eaten = int(((before == 255) & (after == 0)).sum())
    if FEATHER > 0:
        im = im.filter(ImageFilter.GaussianBlur(FEATHER))
    a = np.asarray(im).astype(np.float32) / 255.0
    return a, {"bg_px": int(ext.sum()), "total_px": int(ext.size),
               "eaten_px": eaten}


def stroke_ring(alpha, width):
    """由 alpha 生成描边环（True=环带）。"""
    op = Image.fromarray((np.where(alpha > 0.5, 255, 0)).astype(np.uint8), "L")
    dil = op.filter(ImageFilter.MaxFilter(2 * width + 1))
    return (np.asarray(dil) > 127) & (np.asarray(op) <= 127)


# ══════════════════════════════════════════════════════════════════
#  变体
# ══════════════════════════════════════════════════════════════════

def build_variants(name):
    """读源图 -> {'A','B','C'} 三张 RGBA(PIL)，以及统计。"""
    src = Image.open(os.path.join(SRC, name)).convert("RGB")
    rgb = np.asarray(src)
    a, st = key_alpha(rgb)
    st["src"] = src.size

    A = np.dstack([rgb, (np.ones(a.shape, np.float32) * 255)]).astype(np.uint8)

    Bf = np.dstack([rgb.astype(np.float32), a * 255.0])
    B = np.clip(Bf, 0, 255).astype(np.uint8)

    # C = B + 深色描边；描边宽度按「显示约 1px」折算到源分辨率
    disp = 110.0
    w = max(2, int(round(src.size[0] / disp)))
    ring = stroke_ring(a, w)
    st["stroke_src_px"] = w
    Cf = Bf.copy()
    Cf[ring, 0], Cf[ring, 1], Cf[ring, 2] = INK
    Cf[ring, 3] = 235.0
    C = np.clip(Cf, 0, 255).astype(np.uint8)

    return {"A": Image.fromarray(A, "RGBA"),
            "B": Image.fromarray(B, "RGBA"),
            "C": Image.fromarray(C, "RGBA")}, st


# ══════════════════════════════════════════════════════════════════
#  合成工具
# ══════════════════════════════════════════════════════════════════

def resize_rgba(im, size):
    """带预乘 alpha 的缩放（PIL 直接缩 RGBA 会在透明边留暗晕）。"""
    arr = np.asarray(im).astype(np.float32) / 255.0
    al = arr[:, :, 3]
    pm = Image.fromarray((arr[:, :, :3] * al[:, :, None] * 255).astype(np.uint8), "RGB")
    am = Image.fromarray((al * 255).astype(np.uint8), "L")
    pm = pm.resize(size, Image.LANCZOS)
    am = am.resize(size, Image.LANCZOS)
    p = np.asarray(pm).astype(np.float32) / 255.0
    q = np.asarray(am).astype(np.float32) / 255.0
    out = np.zeros((size[1], size[0], 4), np.float32)
    nz = q > 1e-6
    out[:, :, :3][nz] = p[nz] / q[nz][:, None]
    out[:, :, 3] = q
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")


def checker(size, cell=8, a=CHECK_A, b=CHECK_B):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    m = ((xx // cell + yy // cell) % 2).astype(np.uint8)
    img = np.where(m[:, :, None] == 0, np.array(a, np.uint8), np.array(b, np.uint8))
    return Image.fromarray(img, "RGB")


def fit_rect(box, sw, sh):
    """逐字照抄 ManualLayout.fitRect 的算法。"""
    w, h = box[2], box[3]
    dw = max(1, w)
    dh = max(1, int(round(w * sh / sw)))
    if dh > h:
        dh = max(1, h)
        dw = max(1, int(round(h * sw / sh)))
    return box[0] + (w - dw) // 2, box[1] + (h - dh) // 2, dw, dh


def page_backdrop(scale=3):
    """真书页：裁 manual_page.png 的面板区，放大 scale 倍。"""
    pg = Image.open(PAGE_TEX).convert("RGBA").crop(
        (PANEL_U, PANEL_V, PANEL_U + PANEL, PANEL_V + PANEL))
    return pg.resize((PANEL * scale, PANEL * scale), Image.NEAREST)


def compose_page(variant_rgba, scale=3, gpu_downscale=True):
    """把一张变体贴进模拟书页的图片槽（真实 fitRect 位置）。"""
    page = page_backdrop(scale)
    sw, sh = variant_rgba.size
    x, y, dw, dh = fit_rect((CONTENT_X, CONTENT_Y, CONTENT_W, VISIBLE_LINES * LINE_H), sw, sh)
    disp = resize_rgba(variant_rgba, (dw, dh)) if gpu_downscale else variant_rgba
    disp = disp.resize((dw * scale, dh * scale), Image.NEAREST)
    page.alpha_composite(disp, ((x - PANEL_U) * scale, y * scale))
    return page


def label(img, xy, text, size=22, fill=(40, 36, 32), bold=False, anchor="la"):
    d = ImageDraw.Draw(img)
    d.text(xy, text, font=fnt(size, bold), fill=fill, anchor=anchor)


# ══════════════════════════════════════════════════════════════════
#  出图
# ══════════════════════════════════════════════════════════════════

VARIANTS = [
    ("A", "A  现状：深底不透明（RGB 原样，整块方图）"),
    ("B", "B  去背透明（泛洪抠底 + 腐蚀 + 羽化）"),
    ("C", "C  去背 + 描边（外轮廓加深色描边，防浅色件糊在纸面上）"),
]


def out_tri_page(images, fname, scale=2):
    """多张源图的 3 列（A/B/C）对照书页。images = [(图名, variants_dict), ...]"""
    cell = PANEL * scale
    pad, top, lab = 16, 116, 34
    cols = len(VARIANTS)
    W = pad + cols * (cell + pad)
    H = top + len(images) * (lab + cell + pad) + 8
    cv = Image.new("RGB", (W, H), (236, 233, 226))
    d = ImageDraw.Draw(cv)
    label(cv, (pad, 16), "工法手册 · 光刻机配图 三态对照", 30, (28, 25, 22), True)
    label(cv, (pad, 52), "同屏三态：A 现状 / B 去背 / C 描边。底图=真 manual_page.png；"
                        "图槽=ManualLayout 实测 fitRect（面板内 x41 y50 110×110）",
          18, (90, 84, 76))
    for c, (key, cap) in enumerate(VARIANTS):
        x = pad + c * (cell + pad)
        d.rectangle([x, top - 30, x + cell, top - 4], fill=(58, 54, 49))
        label(cv, (x + cell // 2, top - 17), cap.split("（")[0], 20, (242, 238, 227),
              True, "mm")
    for r, (name, var) in enumerate(images):
        y = top + r * (lab + cell + pad)
        label(cv, (pad, y), "源图：" + name, 19, (150, 70, 40), True)
        for c, (key, cap) in enumerate(VARIANTS):
            x = pad + c * (cell + pad)
            pg = compose_page(var[key], scale)
            cv.paste(pg.convert("RGB"), (x, y + lab))
    cv.save(os.path.join(OUT, fname))
    return fname


def out_detail(images, fname):
    """只看图本体：整体 1× + 局部放大，棋盘底看边缘。"""
    name, var = images[0]
    src = Image.open(os.path.join(SRC, name)).convert("RGB")
    SW, SH = src.size
    crop = (int(SW * 0.05), int(SH * 0.08), int(SW * 0.47), int(SH * 0.52))
    zc = var["A"].crop(crop).size
    Z = 2.8
    zw, zh = int(zc[0] * Z), int(zc[1] * Z)
    pad, top, lab = 16, 122, 30
    cols = len(VARIANTS)
    cellw = max(SW, zw)
    W = pad + cols * (cellw + pad)
    H = top + lab + SH + pad + lab + zh + 96
    cv = Image.new("RGB", (W, H), (236, 233, 226))
    d = ImageDraw.Draw(cv)
    label(cv, (pad, 14), "抠图细节（只看图本体，棋盘底 = 透明）", 30, (28, 25, 22), True)
    label(cv, (pad, 52), "上排：整图 1×；下排：红框区放大 %.1f×。"
                         "重点看边缘有没有被啃、有没有留暗晕。" % Z, 18, (90, 84, 76))
    for c, (key, cap) in enumerate(VARIANTS):
        x = pad + c * (cellw + pad)
        d.rectangle([x, top - 26, x + cellw, top], fill=(58, 54, 49))
        label(cv, (x + cellw // 2, top - 13), cap.split("（")[0], 19, (242, 238, 227),
              True, "mm")
    for c, (key, cap) in enumerate(VARIANTS):
        x = pad + c * (cellw + pad)
        chk = checker((SW, SH), 20).convert("RGBA")
        chk.alpha_composite(var[key], ((cellw - SW) // 2, 0))
        cv.paste(chk.convert("RGB"), (x, top + lab))
        d.rectangle([x, top + lab, x + cellw - 1, top + lab + SH - 1], outline=(120, 116, 110))
    d.rectangle([pad + int(crop[0]), top + lab + int(crop[1]),
                 pad + int(crop[2]), top + lab + int(crop[3])],
                outline=(190, 40, 30), width=3)
    y2 = top + lab + SH + pad + lab
    for c, (key, cap) in enumerate(VARIANTS):
        x = pad + c * (cellw + pad)
        z = var[key].crop(crop).resize((zw, zh), Image.NEAREST)
        chk = checker((zw, zh), 12).convert("RGBA")
        chk.alpha_composite(z, ((cellw - zw) // 2, 0))
        cv.paste(chk.convert("RGB"), (x, y2))
        d.rectangle([x, y2, x + cellw - 1, y2 + zh - 1], outline=(120, 116, 110))
    label(cv, (pad, y2 + zh + 14), "抠图参数：底色 bg=(24,22,20) ｜ 泛洪容差 T_KEY=%d（切比雪夫）"
                                   " ｜ 腐蚀 ERODE=%d px ｜ 羽化 FEATHER=%.1f px ｜ "
                                   "描边约 %d px(源) ≈ 1 px(显示)"
          % (T_KEY, ERODE, FEATHER, max(2, int(round(SW / 110.0)))), 17, (90, 84, 76))
    label(cv, (pad, y2 + zh + 42), "实测取舍（分层_Y1）：ERODE=0 浅色边缘暗晕 87% ｜ "
                                   "1 → 19%（啃边≈1px）｜ 2 → 10%（啃边≈2px）。"
                                   "本图用 1（最不啃边）。", 17, (90, 84, 76))
    label(cv, (pad, y2 + zh + 66), "注：源图背景是纯平色（整图 1× 的格子只在图外可见），"
                                   "故整图看不出透明；透明效果看下排放大区与三态对照。",
          17, (150, 70, 40))
    cv.save(os.path.join(OUT, fname))
    return fname


def out_single(images, key, cap, fname):
    """单张：整图放在纸面底色上，源分辨率 1×。"""
    name, var = images[0]
    im = var[key]
    SW, SH = im.size
    pad, top = 16, 74
    cv = Image.new("RGB", (SW + pad * 2, top + SH + 40), PAPER)
    label(cv, (pad, 14), cap, 26, (28, 25, 22), True)
    label(cv, (pad, 46), "源图 %s ｜ %d×%d ｜ 纸面底色 #F2EEE3" % (name, SW, SH), 17, (90, 84, 76))
    bg = Image.new("RGBA", (SW, SH), PAPER + (255,))
    bg.alpha_composite(im)
    cv.paste(bg.convert("RGB"), (pad, top))
    ImageDraw.Draw(cv).rectangle([pad, top, pad + SW - 1, top + SH - 1], outline=(200, 196, 188))
    cv.save(os.path.join(OUT, fname))
    return fname


def main():
    os.makedirs(OUT, exist_ok=True)
    names = ["分层_Y1.png", "整台_front.png"]
    built = []
    stats = {}
    for n in names:
        v, st = build_variants(n)
        built.append((n, v))
        stats[n] = st
        print("== %-16s %s  背景占比 %.1f%%  腐蚀啃掉 %d px (%.2f%%)  描边 %d px(源)"
              % (n, st["src"], 100.0 * st["bg_px"] / st["total_px"], st["eaten_px"],
                 100.0 * st["eaten_px"] / st["total_px"], st["stroke_src_px"]))

    out_tri_page(built, "_三态对照.png", scale=2)
    out_detail(built, "_抠图细节放大.png")
    for key, cap, fn in [("A", "A_现状深底（RGB 原样 · 深色方块）", "A_现状深底.png"),
                         ("B", "B_去背透明（模型坐在纸面上）", "B_去背透明.png"),
                         ("C", "C_描边（去背 + 外轮廓深色描边）", "C_描边.png")]:
        out_single(built, key, cap, fn)

    print("\n产物目录:", OUT)
    for f in sorted(os.listdir(OUT)):
        print("   ", f)


if __name__ == "__main__":
    main()
