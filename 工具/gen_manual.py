# -*- coding: utf-8 -*-
"""
工具/gen_manual.py -- "Unit Operations Manual" (工法手册) art asset generator.

SCOPE (this round = textures only):
  * 16x16 item textures, 3 selectable variants (A/B/C)
  * 1 GUI page base texture (home / directory page), 256x256
  Does NOT touch src/, java, lang, or any other agent's output dir.
  Outputs go to  previews/工法手册/  (preview/工法手册/).

SILHOUETTE SOURCE:
  The outline + shading skeleton below (the 16x16 role grid) was EXTRACTED,
  not guessed, from the vanilla client resource jar:
    build/moddev/artifacts/neoforge-21.1.250-client-extra-aka-minecraft-resources.jar
    assets/minecraft/textures/item/book.png
  Each vanilla colour was mapped to a role:
    O = outline, C = cover base, c = cover dark (spine / shading),
    H = cover highlight, P = page light, p = page mid, q = page shadow.

NO CHINESE LITERALS IN THIS FILE (Windows GBK source decoding trap).
Chinese preview captions live in 工具/manual_texts.json (read as utf-8).
"""

import os
import io
import json
import random
import statistics
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "工法手册")
REF = os.path.join(OUT, "参考原版")
TEXTS = os.path.join(ROOT, "工具", "manual_texts.json")

TS = 16
FORBIDDEN = (0xE7, 0x5B, 0x12)          # RAL2004 bright orange -- banned, must never appear
ISO_MAX = 0.0664                        # project assertion
PURE_BLACK = (0, 0, 0)

# --------------------------------------------------------------------------
# Vanilla-derived skeleton (extracted from item/book.png, see module docstring)
# --------------------------------------------------------------------------
SKELETON = [
    "................",
    "........OOO.....",
    "......OOcCHO....",
    "....OOcCCCCCO...",
    "..OOcCCCcCCCCO..",
    "OOcHCCCCCcCCCHO.",
    "OcHCCcCCCCcCCCcO",
    "OOcCCCcCCCCCccq.",
    "OOpcCCCCCCccqpq.",
    "OcPpcHCCccqppqOc",
    ".OcPpcccqppqOcOO",
    "..OcPpqppqOcOO..",
    "...OcPpqccOO....",
    "....OcccOO......",
    ".....OOO........",
    "................",
]

# --------------------------------------------------------------------------
# Palette -- anchored on gen_pools.py declared constants (verified in-file).
#   gen_pools.py: CHAR_HI/CHAR/CHAR_DEEP = #4A453E / #3A3631 / #26231F
#                 ORANGE/ORANGE_LO = #C4602A / #96481E ; MUSTARD = #C29B3C
#                 SAFETY_RED = #A33B2A
#                 CREAM_HI/CREAM/CREAM_MID/CREAM_LO/CREAM_DEEP =
#                     #F2EEE3 / #E6E1D3 / #D5CFBE / #BDB6A3 / #A29A86
#   gen_pools.py S5 panel_deep = #5E2C11 (used as leather dark)
#   pool_lib.py BRASS mid/lo = (201,162,74) / (150,116,44)
# Only the leather outline #3A2313 is a DERIVED dark shade (same-hue dark of
# the leather fill = the prescribed "same-family dark outline", not pure black).
# --------------------------------------------------------------------------
PALETTES = {
    # A -- plain leather manual (closest to vanilla book, warmed to mod tone)
    "A": {"O": "#3A2313", "c": "#5E2C11", "C": "#96481E", "H": "#C4602A",
          "P": "#F2EEE3", "p": "#E6E1D3", "q": "#BDB6A3"},
    # B -- industrial manual: ivory cover + burnt-orange spine tape + charcoal outline
    "B": {"O": "#26231F", "c": "#BDB6A3", "C": "#D5CFBE", "H": "#E6E1D3",
          "P": "#F2EEE3", "p": "#E6E1D3", "q": "#BDB6A3"},
    # C -- technical spec sheet: charcoal cover + brass edge trim + red mark
    "C": {"O": "#26231F", "c": "#4A453E", "C": "#3A3631", "H": "#4A453E",
          "P": "#D5CFBE", "p": "#BDB6A3", "q": "#A29A86"},
}

# accent edge trim: recolour the FIRST cover pixel inside the dark outline,
# on one side only (keeps the dark silhouette, adds a rim of accent colour).
#   side in {"left","top"}
RIM = {
    "A": None,
    "B": (("left",), "#C4602A"),           # burnt-orange spine binding tape
    "C": (("left", "top"), "#C9A24A"),     # brass edge trim
}

# extra opaque marks drawn on top (x, y, hex). Kept >=2 px runs where possible.
OVERLAYS = {
    "A": [],
    # bright orange label block on the ivory cover (reads as a bound tag)
    "B": [(7, 6, "#C4602A"), (8, 6, "#C4602A"), (7, 7, "#96481E"), (8, 7, "#96481E")],
    # safety-red indicator + brass tick = "spec document" mark
    "C": [(10, 9, "#A33B2A"), (11, 9, "#A33B2A"), (10, 10, "#C9A24A"), (11, 10, "#C9A24A")],
}


def H(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


def load_texts():
    with open(TEXTS, "r", encoding="utf-8") as f:
        return json.load(f)


def get_font(size=14):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\simsun.ttc"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def despeckle(im):
    """Merge any opaque pixel with no same-colour 8-neighbour into its most
    common neighbour colour. Deterministic, reduces孤立像素率. Ported from the
    same isolation definition used by 工具/pool_lib.py metrics()."""
    px = im.load()
    w, h = im.size
    out = im.copy()
    op = out.load()
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] < 128:
                continue
            nb = []
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] >= 128:
                        nb.append(px[nx, ny][:3])
            if not nb:
                continue
            if any(c == p[:3] for c in nb):
                continue
            best = Counter(nb).most_common(1)[0][0]
            op[x, y] = best + (255,)
    return out


def build_item(key, do_despeckle=True):
    im = Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    px = im.load()
    pal = {k: H(v) for k, v in PALETTES[key].items()}
    for y, row in enumerate(SKELETON):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = pal[ch]
    if do_despeckle:
        im = despeckle(im)
        px = im.load()
    # accent rim (spine tape / edge trim) on the first cover pixel inside outline
    if RIM.get(key):
        sides, col = RIM[key]
        inv = {}
        for role, rgba in pal.items():
            inv.setdefault(rgba, role)
        acc = H(col)
        src = im.copy()
        sp = src.load()
        for y in range(TS):
            for x in range(TS):
                p = sp[x, y]
                if p[3] < 128 or inv.get(p) not in ("C", "c"):
                    continue
                ok = False
                if "left" in sides and x < 8:
                    ok = True
                if "top" in sides and y <= 7:
                    ok = True
                if not ok:
                    continue
                touch = any(0 <= x + dx < TS and 0 <= y + dy < TS
                            and sp[x + dx, y + dy] == pal["O"]
                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if touch:
                    px[x, y] = acc
    for (x, y, col) in OVERLAYS[key]:
        px[x, y] = H(col)
    return im


# --------------------------------------------------------------------------
# metrics (same isolation definition as 工具/pool_lib.py metrics())
# --------------------------------------------------------------------------
def metrics(im):
    px = im.load()
    w, h = im.size
    tot = iso = dark = 0
    cols = Counter()
    lums = []
    has_pure_black = False
    has_forbidden = False
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            tot += 1
            cols[(r, g, b)] += 1
            L = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            lums.append(L)
            if L < 0.5:
                dark += 1
            if (r, g, b) == PURE_BLACK:
                has_pure_black = True
            if (r, g, b) == FORBIDDEN:
                has_forbidden = True
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        q = px[nx, ny]
                        if q[3] >= 128 and q[:3] == (r, g, b):
                            same = True
                            break
                if same:
                    break
            if not same:
                iso += 1
    return {"opaque": tot, "unique": len(cols),
            "iso": round(iso / tot, 4) if tot else 0.0,
            "dark": round(dark / tot, 4) if tot else 0.0,
            "lum_med": round(statistics.median(lums), 3) if lums else 0.0,
            "pure_black": has_pure_black, "forbidden_E75B12": has_forbidden}


def upscale(im, n):
    return im.resize((im.width * n, im.height * n), Image.NEAREST)


# --------------------------------------------------------------------------
# GUI base (home / directory page)
# --------------------------------------------------------------------------
def build_gui_page():
    """256x256 canvas; the BOOK PANEL fills (20,0)-(211,191) = 192x192.

    2026-10-03 ENLARGED (user: "手册做大一点，和书一样"):
        152x186  ->  192x192, matching the vanilla book screen panel exactly.
        Vanilla: BookViewScreen IMAGE_WIDTH/IMAGE_HEIGHT = 192 and
        blit(BOOK_LOCATION, (width-192)/2, 2, 0, 0, 192, 192).
        The blit region here is (BOOK_X, BOOK_Y, BOOK_W, BOOK_H) = (20, 0, 192, 192)
        and the cover border is drawn to fill it EXACTLY.
        Every inner element below was re-laid out in integers (no blind scaling).
        These numbers must match client/ManualLayout.java's constants:
        HEAD_TOP/HEAD_H = 8/18 (band y 8..25, orange rule 26..27),
        BRASS (196,182,10,3), RED (32,182,2,2).

    Framework-agnostic page frame only: cover border + parchment + header rule.
    No slot layout drawn (that lives in gen_manual_home.py)."""
    W = H("26231F")        # warm charcoal cover
    W2 = H("3A3631")       # cover mid
    W3 = H("4A453E")       # cover highlight
    PAP = H("F2EEE3")      # parchment light
    PAP2 = H("E6E1D3")     # parchment
    PAP3 = H("D5CFBE")     # parchment shade
    OR = H("C4602A")       # burnt orange
    ORD = H("96481E")
    BR = H("C9A24A")       # brass
    RED = H("A33B2A")
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 20, 0, 211, 191     # cover outer TL/BR == the blit region
    # cover border (rounded)
    d.rounded_rectangle([x0, y0, x1, y1], radius=7, fill=W)
    d.rounded_rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], radius=6, fill=W2)
    # inner bevel: top/left light, bottom/right dark (面靠色阶不靠描边)
    d.line([(x0 + 3, y0 + 5), (x0 + 3, y1 - 4)], fill=W3)
    d.line([(x0 + 5, y0 + 3), (x1 - 5, y0 + 3)], fill=W3)
    d.line([(x0 + 5, y1 - 4), (x1 - 5, y1 - 4)], fill=W)
    # parchment page
    px0, py0, px1, py1 = x0 + 4, y0 + 4, x1 - 4, y1 - 4     # (24,4)-(207,187)
    d.rectangle([px0, py0, px1, py1], fill=PAP)
    # parchment edge shading (right + bottom), flat blocks not gradient
    d.rectangle([px1 - 6, py0, px1, py1], fill=PAP2)
    d.rectangle([px1 - 3, py0, px1, py1], fill=PAP3)
    d.rectangle([px0, py1 - 3, px1, py1 - 1], fill=PAP2)
    # left binding stitching (burnt orange), 2px dashes
    for yy in range(py0 + 8, py1 - 8, 6):
        d.rectangle([px0 + 3, yy, px0 + 4, yy + 3], fill=OR)
    d.line([(px0 + 3, py0 + 6), (px0 + 3, py1 - 6)], fill=ORD)
    # header band for the title (charcoal strip + orange rule under it)
    hx0, hx1 = px0 + 8, px1 - 8          # 32..199
    d.rectangle([hx0, 8, hx1, 25], fill=W2)
    d.rectangle([hx0, 8, hx1, 10], fill=W3)
    d.rectangle([hx0, 26, hx1, 27], fill=OR)
    # brass corner mark + 1px red indicator (1970s technical-doc language)
    d.rectangle([196, 182, 205, 184], fill=BR)
    d.rectangle([32, 182, 33, 183], fill=RED)
    return im


# --------------------------------------------------------------------------
# previews
# --------------------------------------------------------------------------
def contact_sheet(items, texts, path, scale=16, gap=24, label_h=88, title=None):
    font = get_font(15)
    fsmall = get_font(13)
    ftitle = get_font(20)
    n = len(items)
    cell = TS * scale
    top = 56 if title else 0
    W = gap + n * (cell + gap)
    Hh = top + cell + label_h + gap
    sheet = Image.new("RGBA", (W, Hh), (245, 243, 238, 255))
    d = ImageDraw.Draw(sheet)
    if title:
        d.text((gap, 16), title, font=ftitle, fill=(38, 35, 31, 255))
    for i, (name, sub, im) in enumerate(items):
        x = gap + i * (cell + gap)
        y = top
        sheet.alpha_composite(upscale(im, scale), (x, y))
        d.text((x, y + cell + 8), name, font=font, fill=(58, 54, 49, 255))
        yy = y + cell + 30
        for i in range(0, len(sub), 16):
            d.text((x, yy), sub[i:i + 16], font=fsmall, fill=(96, 90, 82, 255))
            yy += 17
    sheet.convert("RGB").save(path)
    return path


def slot_mock(items, texts, path):
    """Real-scale (1x) inventory-style mock: each item 16x16 inside an 18x18 slot,
    canvas zoomed x4 with NEAREST so the real pixel size is obvious."""
    scale = 4
    slot = 18
    n = len(items)
    W = (slot + 6) * n + 6
    Hh = slot + 6
    im = Image.new("RGBA", (W, Hh), (198, 198, 198, 255))
    for i, (name, tex) in enumerate(items):
        sx = 6 + i * (slot + 6)
        sy = 3
        ImageDraw.Draw(im).rectangle([sx, sy, sx + slot - 1, sy + slot - 1],
                                     fill=(139, 139, 139, 255))
        cell = Image.new("RGBA", (slot, slot), (139, 139, 139, 255))
        cell.alpha_composite(tex, (1, 1))
        im.alpha_composite(cell, (sx, sy))
        ImageDraw.Draw(im).rectangle([sx, sy, sx + slot - 1, sy + slot - 1],
                                     outline=(55, 55, 55, 255))
    im.resize((W * scale, Hh * scale), Image.NEAREST).convert("RGB").save(path)
    return path


# --------------------------------------------------------------------------
def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(REF, exist_ok=True)
    texts = load_texts()
    lines = []

    items = {}
    for key in ("A", "B", "C"):
        raw = build_item(key, do_despeckle=False)
        im = build_item(key, do_despeckle=True)
        items[key] = im
        m_raw = metrics(raw)
        m = metrics(im)
        im.save(os.path.join(OUT, "%s_item_16x16.png" % key))
        upscale(im, 16).save(os.path.join(OUT, "%s_放大16x.png" % key))
        im.save(os.path.join(OUT, "%s_实尺1x.png" % key))
        upscale(im, 3).save(os.path.join(OUT, "%s_3x.png" % key))
        lines.append("[%s] despeckle OFF iso=%.4f unique=%d | ON iso=%.4f unique=%d dark=%.4f lum=%.3f pure_black=%s forbidden=%s"
                     % (key, m_raw["iso"], m_raw["unique"], m["iso"], m["unique"],
                        m["dark"], m["lum_med"], m["pure_black"], m["forbidden_E75B12"]))

    vname = texts["variants"]
    sheet_items = [("%s  %s" % (k, vname[k]["name"]), vname[k]["intent"], items[k])
                   for k in ("A", "B", "C")]
    contact_sheet(sheet_items, texts, os.path.join(OUT, "对照_三版放大.png"),
                  title=texts["labels"]["sheet"])
    slot_mock([(vname[k]["name"], items[k]) for k in ("A", "B", "C")],
              texts, os.path.join(OUT, "对照_物品栏实尺_放大4x显示.png"))
    # true 1:1 strip (no zoom) so the real in-inventory pixel size is visible
    strip = Image.new("RGBA", (18 * 3, 18), (139, 139, 139, 255))
    for i, k in enumerate(("A", "B", "C")):
        strip.alpha_composite(items[k], (i * 18 + 1, 1))
    strip.save(os.path.join(OUT, "对照_物品栏实尺_真1x.png"))

    gui = build_gui_page()
    gui.save(os.path.join(OUT, "手册底图_主页目录页_256x256.png"))
    upscale(gui, 2).save(os.path.join(OUT, "手册底图_主页目录页_放大2x.png"))
    gm = metrics(gui)
    lines.append("[GUI] unique=%d iso=%.4f dark=%.4f pure_black=%s forbidden=%s"
                 % (gm["unique"], gm["iso"], gm["dark"], gm["pure_black"], gm["forbidden_E75B12"]))

    # ---------------- injection self-test (prove the checker can go RED) -----
    lines.append("")
    lines.append("=== injection self-test: deliberately damage variant A ===")
    rng = random.Random(20261003)
    bad = items["A"].copy()
    bp = bad.load()
    placed = 0
    while placed < 12:
        x = rng.randrange(TS)
        y = rng.randrange(TS)
        if bp[x, y][3] < 128:
            continue
        nx, ny = x - 1, y - 1
        if not (0 <= nx < TS and 0 <= ny < TS):
            continue
        # place a lone pixel whose colour differs from every neighbour
        if bp[nx, ny][:3] == (255, 0, 255):
            continue
        bp[x, y] = (255, 0, 255, 255)
        placed += 1
    mb = metrics(bad)
    mok = metrics(items["A"])
    lines.append("  BEFORE injection : iso=%.4f unique=%d" % (mok["iso"], mok["unique"]))
    lines.append("  AFTER  injection : iso=%.4f unique=%d  (assert iso<=%.4f -> %s)"
                 % (mb["iso"], mb["unique"], ISO_MAX,
                    "PASS" if mb["iso"] <= ISO_MAX else "FAIL(red as expected)"))
    upscale(bad, 16).save(os.path.join(OUT, "_自检_注入后_变红示例_A.png"))

    # ---------------- colour audit ------------------------------------------
    lines.append("")
    lines.append("=== colour audit ===")
    for key in ("A", "B", "C"):
        lines.append("[%s] %s" % (key, PALETTES[key]))

    report = "\n".join(lines)
    print(report)
    with open(os.path.join(OUT, "_自检输出.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
