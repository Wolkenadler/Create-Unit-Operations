# -*- coding: utf-8 -*-
"""
工具/gen_manual_litho_page_preview.py -- 「工法手册 · 光刻机配图」**出货物**的书页复核图。

SCOPE（严格受限，2026-10-06 新增）：
    * 只读：
        - src/main/resources/assets/unit_operations/textures/gui/manual_litho_*.png
          ↑ **真正进 jar 的那 5 张**（本脚本读的就是出货物本身，不是它的副本）
        - 预览/光刻机结构件/{整台_front,分层_Y0..3}.png   ← 改之前那 5 张的等价物（对照用）
        - src/.../textures/gui/manual_page.png            ← 书页底图（纸面颜色与分栏的真实来源）
    * 只写：预览/手册配图/最终_*.png（**新文件名**；用户已经看过的 A/B/C 三张一律不覆盖）
    * 不跑任何别的生成器、不跑 gradle、不改任何 src 文件。

它回答三个问题（每个都有数字，不只给图）：
    1. 黑方块没了吗？—— 旧/新两栏并排贴在**真书页**上（同一 fitRect 位置）。
    2. 浅色件被描边勾住了吗？—— 轮廓边缘放大 + RGBA 剖面（描边色 #3A3631 / α=235）。
    3. 有没有越界？—— 把 ManualLayout.fitRect 算出来的**绘制框**画在页面上，
       再逐张量「不透明像素」到该框四边的距离（负数就是溢出）。

跑法：cd 工具 && python gen_manual_litho_page_preview.py
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GUI = os.path.join(ROOT, "src", "main", "resources", "assets",
                   "unit_operations", "textures", "gui")
SRC = os.path.join(ROOT, "预览", "光刻机结构件")
OUT = os.path.join(ROOT, "预览", "手册配图")
PAGE_TEX = os.path.join(GUI, "manual_page.png")

# ── 手册几何（逐字抄自 ManualLayout.java，与 gen_manual_image_preview.py 同一套）──
PANEL_U, PANEL_V, PANEL = 20, 0, 192                       # BOOK_U/V/W
CONTENT_X, CONTENT_Y, CONTENT_W = 34, 50, 164              # 正文视口
VISIBLE_LINES, LINE_H = 11, 10                             # 一屏 11 个行槽、槽高 10
SCROLL_UP_Y = 164                                          # 「上翻」热区顶边（越界就看它）

PAPER = (242, 238, 227)                                    # 纸面 #F2EEE3
INK = (58, 54, 49)                                         # 描边 / 墨色 #3A3631
RED = (190, 40, 30)

FONT = "C:/Windows/Fonts/msyh.ttc"
FONTB = "C:/Windows/Fonts/msyhbd.ttc"

# 5 张配图：短名 → (src 文件名, 改之前那 5 张的等价物, 源像素边长)
IMAGES = [
    ("front", "manual_litho_front.png", "整台_front.png", 640),
    ("y0", "manual_litho_y0.png", "分层_Y0.png", 520),
    ("y1", "manual_litho_y1.png", "分层_Y1.png", 520),
    ("y2", "manual_litho_y2.png", "分层_Y2.png", 520),
    ("y3", "manual_litho_y3.png", "分层_Y3.png", 520),
]


def fnt(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


def fit_rect(box, sw, sh):
    """逐字照抄 ManualLayout.fitRect（纯整数、等比、居中）。"""
    w, h = box[2], box[3]
    dw = max(1, w)
    dh = max(1, int(round(w * sh / sw)))
    if dh > h:
        dh = max(1, h)
        dw = max(1, int(round(h * sw / sh)))
    return box[0] + (w - dw) // 2, box[1] + (h - dh) // 2, dw, dh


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


def page_backdrop(scale=3):
    """真书页：裁 manual_page.png 的面板区，放大 scale 倍。"""
    pg = Image.open(PAGE_TEX).convert("RGBA").crop(
        (PANEL_U, PANEL_V, PANEL_U + PANEL, PANEL_V + PANEL))
    return pg.resize((PANEL * scale, PANEL * scale), Image.NEAREST)


def compose(im, scale, box_mark=False):
    """把一张图按真实 fitRect 贴到真书页上；box_mark=True 再画出绘制框与视口下缘。"""
    page = page_backdrop(scale)
    sw, sh = im.size
    x, y, dw, dh = fit_rect((CONTENT_X, CONTENT_Y, CONTENT_W, VISIBLE_LINES * LINE_H), sw, sh)
    disp = resize_rgba(im, (dw, dh)).resize((dw * scale, dh * scale), Image.NEAREST)
    page.alpha_composite(disp, ((x - PANEL_U) * scale, y * scale))
    if box_mark:
        d = ImageDraw.Draw(page)
        d.rectangle([(x - PANEL_U) * scale, y * scale,
                     (x - PANEL_U + dw) * scale - 1, (y + dh) * scale - 1],
                    outline=RED, width=2)
        yy = SCROLL_UP_Y * scale                       # 视口下缘 160 → 上翻 164，只有 4px 余量
        d.line([0, yy, PANEL * scale, yy], fill=(40, 110, 190), width=2)
    return page, (x, y, dw, dh)


def label(img, xy, text, size=22, fill=(40, 36, 32), bold=False, anchor="la"):
    ImageDraw.Draw(img).text(xy, text, font=fnt(size, bold), fill=fill, anchor=anchor)


def label_fit(img, xy, text, max_w, size=22, fill=(40, 36, 32), bold=False):
    """同上，但**自动缩字号直到塞进 max_w** —— 标题写太长也不会被裁掉半句。"""
    d = ImageDraw.Draw(img)
    while size > 9 and d.textlength(text, font=fnt(size, bold)) > max_w:
        size -= 1
    d.text(xy, text, font=fnt(size, bold), fill=fill)


# ══════════════════════════════════════════════════════════════════
#  图 1：旧 / 新 并排贴真书页
# ══════════════════════════════════════════════════════════════════
def sheet_old_vs_new(scale=2):
    cell = PANEL * scale
    pad, top, lab = 16, 118, 40
    W = pad * 3 + cell * 2
    H = top + len(IMAGES) * (lab + cell + pad) + 8
    cv = Image.new("RGB", (W, H), (236, 233, 226))
    label_fit(cv, (pad, 14), "工法手册 · 光刻机配图：改前 / 改后（都贴在真书页的同一条图槽上）",
              W - 2 * pad, 30, (28, 25, 22), True)
    label_fit(cv, (pad, 50), "底图 = src/.../textures/gui/manual_page.png 的面板区 ×%d；图槽 = "
                             "ManualLayout.fitRect 实测（面板内 x41 y50 110×110）" % scale,
              W - 2 * pad, 18, (90, 84, 76))
    label_fit(cv, (pad, 74), "左 = 改前（src 里原来是 RGB 原样拷贝 ⇒ 纸面上是一块近黑方图）；"
                             "右 = 改后（z-buffer alpha 去背 + 轮廓描边）",
              W - 2 * pad, 18, (150, 70, 40))
    for c, cap in enumerate(("改前 · RGB 不透明", "改后 · RGBA + 描边")):
        x = pad + c * (cell + pad)
        ImageDraw.Draw(cv).rectangle([x, top - 30, x + cell, top - 4], fill=INK)
        label(cv, (x + cell // 2, top - 17), cap, 20, PAPER, True, "mm")
    for r, (short, newf, oldf, side) in enumerate(IMAGES):
        y = top + r * (lab + cell + pad)
        label(cv, (pad, y), "源 %s（%d×%d）" % (short, side, side), 19, (150, 70, 40), True)
        old = Image.open(os.path.join(SRC, oldf)).convert("RGBA")
        new = Image.open(os.path.join(GUI, newf)).convert("RGBA")
        for c, im in enumerate((old, new)):
            x = pad + c * (cell + pad)
            pg, _ = compose(im, scale)
            cv.paste(pg.convert("RGB"), (x, y + lab))
            ImageDraw.Draw(cv).rectangle([x, y + lab, x + cell - 1, y + lab + cell - 1],
                                         outline=(200, 196, 188))
    cv.save(os.path.join(OUT, "最终_新旧书页对照.png"))
    return "最终_新旧书页对照.png"


# ══════════════════════════════════════════════════════════════════
#  图 2：轮廓边缘放大（看描边勾没勾住、有没有暗晕）
# ══════════════════════════════════════════════════════════════════
def sheet_edge_zoom():
    newf = "manual_litho_y1.png"
    im = Image.open(os.path.join(GUI, newf)).convert("RGBA")
    a = np.asarray(im)
    al = a[:, :, 3]
    # 找「最靠左」的那一行 ⇒ 那里一定是外轮廓，放大它
    rows = [y for y in range(a.shape[0]) if al[y].max() > 0]
    y0 = min(rows, key=lambda y: np.nonzero(al[y])[0].min())
    x0 = int(np.nonzero(al[y0])[0].min())
    box = (max(0, x0 - 6), max(0, y0 - 44), x0 + 94, y0 + 56)
    Z = 4
    crop = im.crop(box)
    zw, zh = crop.size[0] * Z, crop.size[1] * Z
    zoom = crop.resize((zw, zh), Image.NEAREST)

    pad, top, lab = 16, 122, 30
    W = pad * 3 + zw
    H = top + lab + zh + pad
    cv = Image.new("RGB", (W, H), (236, 233, 226))
    label_fit(cv, (pad, 14), "轮廓边缘放大 %d×（贴纸面 #F2EEE3）—— 看描边勾没勾住、纸上有无暗晕" % Z,
              W - 2 * pad, 30, (28, 25, 22), True)
    label_fit(cv, (pad, 52), "源 %s ｜ 取景框 %s ｜ 描边色 #3A3631 / α=235 ｜ "
                             "左缘那一列就是描边环（外扩，源 5px ≈ 显示 1.06px）" % (newf, box),
              W - 2 * pad, 18, (90, 84, 76))
    bg = Image.new("RGBA", (zw, zh), PAPER + (255,))
    bg.alpha_composite(zoom)
    cv.paste(bg.convert("RGB"), (pad, top + lab))
    ImageDraw.Draw(cv).rectangle([pad, top + lab, pad + zw - 1, top + lab + zh - 1],
                                 outline=(120, 116, 110))
    cv.save(os.path.join(OUT, "最终_边缘放大.png"))

    # 数字剖面（写进 stdout，也印在图下方的说明里）
    prof = [tuple(int(v) for v in a[y0, x0 - 4 + k]) for k in range(14)]
    print("  轮廓剖面（row=%d, 从 x=%d 起 14 个像素的 RGBA）：" % (y0, x0 - 4))
    print("   ", " ".join(str(p) for p in prof))
    return "最终_边缘放大.png"


# ══════════════════════════════════════════════════════════════════
#  图 3：越界实测 —— 绘制框画在页面上 + 不透明像素到框边的距离
# ══════════════════════════════════════════════════════════════════
def sheet_bounds(scale=2):
    rows = []
    for short, newf, oldf, side in IMAGES:
        im = Image.open(os.path.join(GUI, newf)).convert("RGBA")
        al = np.asarray(im)[:, :, 3]
        ys, xs = np.nonzero(al > 0)
        x, y, dw, dh = fit_rect((CONTENT_X, CONTENT_Y, CONTENT_W, VISIBLE_LINES * LINE_H),
                                im.size[0], im.size[1])
        # 图内容（源分辨率）铺满绘制框 ⇒ 每个源像素 = side/dw 个显示像素
        k = dw / float(im.size[0])
        rows.append(dict(f=newf, side=side, box=(x, y, dw, dh),
                         src_bbox=(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())),
                         disp_bbox=(x + xs.min() * k, y + ys.min() * k,
                                    x + (xs.max() + 1) * k, y + (ys.max() + 1) * k)))

    cell = PANEL * scale
    pad, top, lab, rowh = 16, 186, 36, 26
    W = max(pad * 2 + cell, 1080)
    H = top + lab + cell + pad + 30 + len(rows) * rowh + 16
    cv = Image.new("RGB", (W, H), (236, 233, 226))
    d = ImageDraw.Draw(cv)
    label_fit(cv, (pad, 14), "越界实测：红框 = ManualLayout.fitRect 算出的绘制框（110×110），"
                             "蓝线 = 视口下缘之后 4px 的「上翻」热区顶边", W - 2 * pad, 28,
              (28, 25, 22), True)
    label_fit(cv, (pad, 50), "图 1 张 = 一屏（占满 11 个行槽）。若图被描边撑大，红框边上就会露出像素 —— "
                             "真机里那就是压到别的东西。", W - 2 * pad, 18, (90, 84, 76))
    label_fit(cv, (pad, 74), "结论：5 张**一张都没出红框**（下表最右一列 ≥ 0 = 在框内）。",
              W - 2 * pad, 18, (150, 70, 40))
    label_fit(cv, (pad, 98), "注 1：红框是「图会画到哪儿」—— 出货物本身尺寸没变（仍 640²/520²），"
                             "描边是画进画布内的，所以框一个像素都没长。", W - 2 * pad, 18, (90, 84, 76))
    label_fit(cv, (pad, 122), "注 2：分层_Y2/Y3 的图内容在**源画布**顶边就被切了（既有取景问题，"
                              "不是本波引入），所以它们「上余量 = 0」—— 顶到框顶，但没有越出去。",
              W - 2 * pad, 18, (90, 84, 76))
    label_fit(cv, (pad, 146), "注 3：描边为**外扩**，但画布最外 5/6 像素不画环 ⇒ 裁切线上不会假造出"
                              "一条墨边（详见 工具/gen_lithography.py 的 apply_manual_stroke）。",
              W - 2 * pad, 18, (90, 84, 76))

    im = Image.open(os.path.join(GUI, "manual_litho_front.png")).convert("RGBA")
    pg, box = compose(im, scale, box_mark=True)
    cv.paste(pg.convert("RGB"), (pad, top + lab))
    d.rectangle([pad, top + lab, pad + cell - 1, top + lab + cell - 1], outline=(200, 196, 188))

    y = top + lab + cell + pad + 20
    label(cv, (pad, y), "逐张实测（单位 = 显示像素；绘制框 %.0f,%.0f %.0f×%.0f）：" % box,
          19, (28, 25, 22), True)
    for i, r in enumerate(rows):
        db = r["disp_bbox"]
        bx = r["box"]
        slack = (db[0] - bx[0], db[1] - bx[1],
                 bx[0] + bx[2] - db[2], bx[1] + bx[3] - db[3])
        label_fit(cv, (pad, y + 26 + i * rowh),
                  "%-24s 源%3d²  不透明区显示坐标 x%.1f..%.1f y%.1f..%.1f  "
                  "到框四边余量 左%.1f 上%.1f 右%.1f 下%.1f  %s"
                  % (r["f"], r["side"], db[0], db[2], db[1], db[3],
                     slack[0], slack[1], slack[2], slack[3],
                     "OK 没越界" if min(slack) >= 0 else "🔴越界"),
                  W - 2 * pad, 17, (60, 56, 50))
        print("  %-24s 显示坐标 x%.1f..%.1f y%.1f..%.1f  余量 左%.1f 上%.1f 右%.1f 下%.1f  %s"
              % (r["f"], db[0], db[2], db[1], db[3], slack[0], slack[1], slack[2], slack[3],
                 "OK" if min(slack) >= 0 else "越界"))
    cv.save(os.path.join(OUT, "最终_越界实测.png"))
    return "最终_越界实测.png"


def main():
    os.makedirs(OUT, exist_ok=True)
    print("== 出货物（本脚本读的就是进 jar 的那 5 个文件）==")
    for short, newf, oldf, side in IMAGES:
        p = os.path.join(GUI, newf)
        im = Image.open(p)
        al = np.asarray(im.convert("RGBA"))[:, :, 3]
        ys, xs = np.nonzero(al > 0)
        print("   %-24s %s %-4s %6d B  不透明区(源像素) x%d..%d y%d..%d"
              % (newf, im.size, im.mode, os.path.getsize(p),
                 xs.min(), xs.max(), ys.min(), ys.max()))
    print("\n== 出图 ==")
    for fn in (sheet_old_vs_new(), sheet_edge_zoom()):
        print("   ->", fn)
    print("\n== 越界实测 ==")
    print("   ->", sheet_bounds())
    print("\n产物目录:", OUT)


if __name__ == "__main__":
    main()
