# -*- coding: utf-8 -*-
"""
工具/gen_manual_home.py -- "工法手册" HOME page base texture (4 clickable entries).

SCOPE:
  * Reuses the ALREADY-DELIVERED page frame from 工具/gen_manual.py
    (build_gui_page(): cover border / parchment / spine stitching / header band /
     brass corner mark / red indicator -- all unchanged).
  * Adds ONLY the 4 entry slots the home page needs (the previous round
    deliberately drew no slots because the entry count was not decided yet).
  * Writes the runtime texture into src/  AND the previews into
    预览/工法手册-主页/  (a NEW directory -- no existing 预览/ dir is touched).

NO CHINESE LITERALS IN THIS FILE (Windows GBK source-decoding trap).
Chinese captions live in 工具/manual_home_texts.json (read as utf-8).
"""

import os
import json

from PIL import Image, ImageDraw

import gen_manual as gm          # reuse: build_gui_page(), get_font(), H(), upscale()

ROOT = gm.ROOT
OUT = os.path.join(ROOT, "预览", "工法手册-主页")
TEXTS = os.path.join(ROOT, "工具", "manual_home_texts.json")
GUI_TEX_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                           "unit_operations", "textures", "gui")

# --------------------------------------------------------------------------
# Layout, in TEXTURE space (the 256x256 canvas of gen_manual.build_gui_page()).
# The book graphic itself occupies (17,0)-(168,185) -> 152 x 186.
# --------------------------------------------------------------------------
# 🔴 2026-10-03 放大：面板 152x186 -> 192x192（= 原版书写界面尺寸，见 gen_manual.build_gui_page）。
#    这组数字必须与 client/ManualLayout.java 逐字相同。
BOOK_X, BOOK_Y, BOOK_W, BOOK_H = 20, 0, 192, 192
PAGE_L, PAGE_R = 28, 203                 # parchment horizontal extent (inside the cover)
HEAD_TOP, HEAD_BOT = 8, 25               # title band (orange rule at 26..27)

ROW_X = 34
ROW_W = 164                              # 34..197 inclusive
ROW_H = 30
ROW_YS = [34, 68, 102, 136]              # 4 entries (home), 4 px gaps, ends at y=165

# machine-list page: 6 rows, shorter still so six fit the same page height.
# 🔴 2026-10-03 由 5 行(26+29i / h=23) 改成 6 行(26+23i / h=21) —— 新增「气体分离器」。
# 🔴 这组数字**必须与 client/ManualLayout.java 的 MROW_YS / MROW_H 逐字相同**。
#    两处一旦不同，症状是「背景框与文字错位」：文字/热区走 Java，框走这张底图。
#    用户 2026-10-03 实机报的就是它（问题图片/2026-10-03_23.51.40.png）。
#    自测第 42 组**直接读产物 PNG**逐行比对，改一边不改另一边立刻报红。
# 🔴 2026-10-04：机器列表改成「可滚动、一屏 4 行」——行高与间距**取主页那 4 行的口径**
#    （h=30 / 间距 34），页面从此与主页同观感，且**再加机器也不用重排**
#    （数量由 ManualLayout.machineListMaxScroll 决定，与书页高度无关）。
#    这组数字必须与 client/ManualLayout.java 的 MROW_* 逐字相同；自测第 42 组读产物 PNG 判。
MROW_X = 34
MROW_W = 164
MROW_H = 30
MROW_YS = [34, 68, 102, 136]             # 4 visible slots (same ys as the home entries)

BULLET_X = ROW_X + 7                     # brass left marker, 2 px wide
BULLET_W = 2
BULLET_PAD = 7


def load_texts():
    with open(TEXTS, "r", encoding="utf-8") as f:
        return json.load(f)


def _draw_slots(d, xs, ys, h):
    w2 = gm.H("#3A3631")     # charcoal (cover mid) -- entry outline
    pap2 = gm.H("#E6E1D3")   # parchment shade -- entry fill
    br = gm.H("#C9A24A")     # brass -- entry marker
    for y0 in ys:
        d.rectangle([xs, y0, xs + ROW_W - 1, y0 + h - 1], fill=pap2, outline=w2)
        d.rectangle([BULLET_X, y0 + 6, BULLET_X + BULLET_W - 1, y0 + h - 1 - 6],
                    fill=br)


def build_home_base():
    """Page frame from the previous round + the 4 entry slots (HOME page)."""
    im = gm.build_gui_page()
    _draw_slots(ImageDraw.Draw(im), ROW_X, ROW_YS, ROW_H)
    return im


def build_machines_base():
    """Same frame + 5 slots -- the "机器搭建" entry's machine-list page."""
    im = gm.build_gui_page()
    _draw_slots(ImageDraw.Draw(im), MROW_X, MROW_YS, MROW_H)
    return im


def build_page_base():
    """Same frame, NO entry slots -- used by every section (placeholder) page.

    The slots live only in manual_home.png: baking them into a shared texture
    would make every section page show 4 empty boxes."""
    return gm.build_gui_page()


# --------------------------------------------------------------------------
# previews
# --------------------------------------------------------------------------
def _crop_book(im):
    return im.crop((BOOK_X, BOOK_Y, BOOK_X + BOOK_W, BOOK_Y + BOOK_H))


def _t2p(tx, ty, scale):
    """texture-space (256 canvas) -> preview px of the cropped book at `scale`."""
    return ((tx - BOOK_X) * scale, ty * scale)


def _draw_back(d, scale, texts, key):
    """Brass left triangle + a back label, just under the header rule."""
    f = gm.get_font(int(9 * scale * 0.95))
    bx, by = _t2p(ROW_X, 28, scale)
    d.polygon([(bx, by + scale), (bx + 6 * scale, by + 4 * scale),
               (bx, by + 7 * scale)], fill=(201, 162, 74, 255))
    d.text((bx + 9 * scale, by), texts[key], font=f, fill=(58, 54, 49, 255))


def _draw_center(d, scale, txt, tex_y, fill):
    f = gm.get_font(int(9 * scale * 0.95))
    tw = d.textlength(txt, font=f)
    cx = (PAGE_L + PAGE_R) / 2.0
    d.text((_t2p(cx, 0, scale)[0] - tw / 2.0, _t2p(0, tex_y, scale)[1]),
           txt, font=f, fill=fill)


def _list_preview(scale, texts, base, labels, ys, h, title):
    b = _crop_book(base).resize(
        (_crop_book(base).width * scale, _crop_book(base).height * scale),
        Image.NEAREST)
    d = ImageDraw.Draw(b)
    f = gm.get_font(int(9 * scale * 0.95))
    _draw_center(d, scale, texts["title"] if title is None else title,
                 HEAD_TOP + 3, (242, 238, 227, 255))
    for lab, y0 in zip(labels, ys):
        d.text(_t2p(ROW_X + 16, y0 + (h - 9) // 2, scale), lab,
               font=f, fill=(38, 35, 31, 255))
    return b


def draw_home_preview(scale, texts):
    return _list_preview(scale, texts, build_home_base(),
                         texts["entries"], ROW_YS, ROW_H, None)


def draw_machines_preview(scale, texts):
    return _list_preview(scale, texts, build_machines_base(),
                         texts["machines"], MROW_YS, MROW_H, texts["entries"][3])


def draw_section_preview(scale, texts, name, back_key):
    """Mock of a leaf page: header = page name, a back affordance, placeholder."""
    base = _crop_book(build_page_base())
    im = base.resize((base.width * scale, base.height * scale), Image.NEAREST)
    d = ImageDraw.Draw(im)
    _draw_center(d, scale, name, HEAD_TOP + 3, (242, 238, 227, 255))
    _draw_back(d, scale, texts, back_key)
    _draw_center(d, scale, texts["placeholder"], 100, (74, 69, 62, 255))
    return im


def combined(texts, path):
    s = 3
    cols = [
        (draw_home_preview(s, texts), texts["labels"]["home"]),
        (draw_machines_preview(s, texts), texts["labels"]["machines"]),
        (draw_section_preview(s, texts, texts["machines"][0], "back_list"),
         texts["labels"]["machine"]),
    ]
    gap, top = 40, 70
    font = gm.get_font(24)
    stitle = gm.get_font(18)
    W = gap * (len(cols) + 1) + sum(c[0].width for c in cols)
    Hh = top + max(c[0].height for c in cols) + gap
    sheet = Image.new("RGBA", (W, Hh), (245, 243, 238, 255))
    d = ImageDraw.Draw(sheet)
    d.text((gap, 18), texts["labels"]["combined"], font=font, fill=(38, 35, 31, 255))
    x = gap
    for img, lab in cols:
        sheet.alpha_composite(img, (x, top))
        d.text((x, top + img.height + 8), lab, font=stitle, fill=(96, 90, 82, 255))
        x += img.width + gap
    sheet.convert("RGB").save(path)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(GUI_TEX_DIR, exist_ok=True)
    texts = load_texts()

    base = build_home_base()
    page = build_page_base()
    mach = build_machines_base()
    base_path = os.path.join(OUT, "手册底图_主页_4入口_256x256.png")
    base.save(base_path)
    gm.upscale(base, 2).save(os.path.join(OUT, "手册底图_主页_4入口_放大2x.png"))
    page.save(os.path.join(OUT, "手册底图_分页_256x256.png"))
    mach.save(os.path.join(OUT, "手册底图_机器列表_5入口_256x256.png"))

    # runtime textures (identical files -> "底图" literally IS what the game draws)
    run_home = os.path.join(GUI_TEX_DIR, "manual_home.png")
    run_page = os.path.join(GUI_TEX_DIR, "manual_page.png")
    run_mach = os.path.join(GUI_TEX_DIR, "manual_machines.png")
    base.save(run_home)
    page.save(run_page)
    mach.save(run_mach)

    # previews
    draw_home_preview(3, texts).convert("RGB").save(
        os.path.join(OUT, "主页预览_放大3x.png"))
    draw_machines_preview(3, texts).convert("RGB").save(
        os.path.join(OUT, "机器列表预览_放大3x.png"))
    _crop_book(base).save(os.path.join(OUT, "主页预览_真1x.png"))
    combined(texts, os.path.join(OUT, "界面预览_三层_放大3x.png"))

    print("[gen_manual_home] wrote:")
    print("  base home    :", base_path)
    print("  run home     :", run_home)
    print("  run page     :", run_page)
    print("  run machines :", run_mach)
    print("  home rows    : y=%s, x=%d..%d, h=%d" % (ROW_YS, ROW_X, ROW_X + ROW_W - 1, ROW_H))
    print("  machine rows : y=%s, x=%d..%d, h=%d" % (MROW_YS, MROW_X, MROW_X + MROW_W - 1, MROW_H))


if __name__ == "__main__":
    main()
