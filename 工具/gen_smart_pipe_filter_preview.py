# -*- coding: utf-8 -*-
"""
工具/gen_smart_pipe_filter_preview.py
    -- Create's SMART FLUID PIPE filter menu: three COPPER colour candidates.

READ ONLY.  This script touches nothing under src/ and runs none of the existing
generators.  It only reads, draws and writes PNGs into 预览/智能流体管道过滤/.

WHAT IT DRAWS
    The shift-right-click fluid-selection menu the user asked for (2026-10-06):
    "和气体类似，但要结合铜管道的颜色".  Geometry is taken LITERALLY from the
    SHARED zero-MC-import class both panels now use
        src/main/java/com/rog/unit_operations/client/widget/FluidChoiceTrack.java
    (panel 176x126, groove 148x24, SLOT_W 34, SLOT_XS = {17,53,89,125}) -- the
    script parses those constants out of the .java, it does not re-declare them.
    Only the COLOURS change, and only the CONTENT (4 liquids instead of 4 gases).

SINGLE SOURCE OF TRUTH
  * geometry   <- parsed from client/widget/FluidChoiceTrack.java
                  (same file gen_separator_ui_preview.py parses)
  * candidate C<- the SHIPPED java palette FluidChoiceTrack.PIPE_*; the tones
                  sampled from the Create jar are compared against it and any
                  drift (other than the documented drag-knob dot) is reported
  * names      <- src/main/resources/assets/unit_operations/lang/zh_cn.json
                  (keys "fluid_type.unit_operations.<id>", taken verbatim)
  * chip colour<- the SHIPPED liquid textures themselves
                  src/main/resources/assets/unit_operations/textures/block/<id>_still.png
                  (dominant opaque pixel = the colour the liquid actually renders as)
  * copper     <- sampled PIXEL BY PIXEL out of the Create jar
                  libs/create-1.21.1-6.0.10.jar
                  assets/create/textures/block/pipes.png            (the copper pipe)
                  assets/create/textures/block/copper_casing.png     (copper casing)
                  assets/create/textures/block/copper/copper_tiles.png
                  assets/create/textures/block/smart_pipe_1.png      (the smart pipe itself)
    Every anchor used below is re-verified against those textures at run time and
    the script prints PASS/FAIL for each one.  No colour in this file is a guess.

GLYPH GATE: every CJK char we blit is compared against the font's .notdef bitmap;
    the script REFUSES to save if one is missing (a missing glyph is silently a box).

CONTRAST GATE: WCAG contrast is computed for every text-on-background pair and
    printed, because "black text got swallowed" is a known wound in this project.

NO CHINESE LITERALS IN THIS FILE (Windows GBK source-decoding trap): all Chinese
    strings are \\uXXXX escapes; see the ASCII table next to each one.

Output -> 预览/智能流体管道过滤/
"""

import collections
import io
import json
import os
import re
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "智能流体管道过滤")
#   geometry  <- client/widget/FluidChoiceTrack.java
#   (2026-10-06: the separator-only GasSeparatorLayout.java was retired; both
#    panels now share ONE zero-MC-import geometry+palette class, so the previews
#    and the two screens parse the same file.)
LAYOUT_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog",
                           "unit_operations", "client", "widget", "FluidChoiceTrack.java")
LANG_ZH = os.path.join(ROOT, "src", "main", "resources", "assets",
                       "unit_operations", "lang", "zh_cn.json")
FLUID_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "block")
JAR_CANDIDATES = [
    os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar"),
    os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar"),
]

# ---------------------------------------------------------------- constants --
SHEET_BG = (245, 243, 238, 255)
INK = (38, 35, 31, 255)
INK_SOFT = (96, 90, 82, 255)

SCALE = 3
SHEET_W, SHEET_H = 908, 734          # == 预览/分离器界面/分离器界面_变体A_档位式_x3.png
CMP_W, CMP_H = 1816, 734             # == 预览/分离器界面/分离器界面_变体对比_并排_x3.png

# The four liquids -- THE ONLY THING THIS MENU OFFERS.  (The four gases never
# appear here: a smart FLUID pipe filters liquids, not our chlorine/hydrogen/...)
LIQUID_IDS = [
    "coolant",
    "copper_sulfate_solution",
    "sodium_chloride_solution",
    "sodium_hydroxide_solution",
]

# Chinese UI strings, as \uXXXX escapes (see the module docstring).
#   T_SHEET  = 智能流体管道 · 流体过滤菜单
#   T_TITLE  = 流体过滤
#   T_LABEL  = 要过滤的液体
#   T_CUR    = 当前选中
#   T_HINT   = 点击选择 · 滚轮切换
#   T_CLOSE  = 关闭
#   T_LEGEND = 四种液体的色片（色值直接取自各自的 still 贴图主色，不改动）
#   T_SRC    = 配色来源：Create 1.21.1-6.0.10 的 block/pipes.png（铜管）+ copper_casing.png（铜机壳）
#   T_SRC2   = ＋ block/copper/copper_tiles.png（铜瓦）+ smart_pipe_1.png（智能管道本体），逐像素采样
#   T_SRC3   = 几何：直接解析 FluidChoiceTrack.java（面板 176x126 · 凹槽 148x24 · 4 档，两块面板同源）
#   T_FIT    = 档位格里 5~6 个汉字放不进 34px 格宽；真机走「短名 + 按比例缩」两条（本图只演示缩字号）
T_SHEET = ("\u667a\u80fd\u6d41\u4f53\u7ba1\u9053 \u00b7 "
           "\u6d41\u4f53\u8fc7\u6ee4\u83dc\u5355")
T_TITLE = "\u6d41\u4f53\u8fc7\u6ee4"
T_LABEL = "\u8981\u8fc7\u6ee4\u7684\u6db2\u4f53"
T_CUR = "\u5f53\u524d\u9009\u4e2d"
T_HINT = "\u70b9\u51fb\u9009\u62e9 \u00b7 \u6eda\u8f6e\u5207\u6362"
T_CLOSE = "\u5173\u95ed"
T_LEGEND = ("\u56db\u79cd\u6db2\u4f53\u7684\u8272\u7247\uff08\u8272\u503c\u76f4\u63a5"
            "\u53d6\u81ea\u5404\u81ea\u7684 still \u8d34\u56fe\u4e3b\u8272\uff0c\u4e0d"
            "\u6539\u52a8\uff09")
T_SRC = ("\u914d\u8272\u6765\u6e90\uff1aCreate 1.21.1-6.0.10 \u7684 "
         "block/pipes.png\uff08\u94dc\u7ba1\uff09+ copper_casing.png"
         "\uff08\u94dc\u673a\u58f3\uff09")
T_SRC2 = ("\uff0b block/copper/copper_tiles.png\uff08\u94dc\u74e6\uff09+ "
          "smart_pipe_1.png\uff08\u667a\u80fd\u7ba1\u9053\u672c\u4f53\uff09\uff0c"
          "\u9010\u50cf\u7d20\u91c7\u6837")
T_SRC3 = ("\u51e0\u4f55\uff1a\u76f4\u63a5\u89e3\u6790 FluidChoiceTrack.java"
          "\uff08\u9762\u677f 176x126 \u00b7 \u51f9\u69fd 148x24 \u00b7 4 "
          "\u6863\uff0c\u4e0e\u5206\u79bb\u5668\u540c\u6e90\uff09")
T_FIT = ("\u771f\u673a\u5bf9\u957f\u540d\u8d70\u4e24\u6761\uff1a\u77ed\u540d\u952e"
         "\uff08\u51b7\u5374\u6db2 / \u786b\u9178\u94dc\u2026\uff09+ \u653e\u4e0d"
         "\u4e0b\u5c31\u6309\u6bd4\u4f8b\u7f29\uff1b\u672c\u56fe\u53ea\u6f14\u793a"
         "\u7f29\u5230 %dpx")
#   candidate names: 候选A · 深铜底 / 候选B · 浅铜底 / 候选C · 铜框深底
CAND_NAMES = [
    "\u5019\u9009A \u00b7 \u6df1\u94dc\u5e95",
    "\u5019\u9009B \u00b7 \u6d45\u94dc\u5e95",
    "\u5019\u9009C \u00b7 \u94dc\u6846\u6df1\u5e95",
]
CAND_BLURB = [
    # 整体暗铜：面板=暗铜、档位格=亮铜，字压深。最"重"的一版。
    "\u6574\u4f53\u6697\u94dc\uff1a\u9762\u677f=\u6697\u94dc\u3001\u6863\u4f4d"
    "\u683c=\u4eae\u94dc\uff0c\u6700\u201c\u91cd\u201d\u7684\u4e00\u7248",
    # 抛光铜亮面：面板=亮铜、深字，反差最大、最"干净"。
    "\u62db\u5149\u94dc\u4eae\u9762\uff1a\u9762\u677f=\u4eae\u94dc+\u6df1\u5b57"
    "\uff0c\u53cd\u5dee\u6700\u5927",
    # 铜框深底：铜色厚框 + 深栗/铜机壳灰内胆，框最显眼。
    "\u94dc\u8272\u539a\u6846 + \u94dc\u673a\u58f3\u7070\u5185\u80c6\uff0c"
    "\u201c\u94dc\u7ba1\u201d\u611f\u6700\u5f3a",
]

# Short labels for the WCAG readout, in panel_contrast_report() order:
#   \u683c\u5185\u5b57/\u683c\u5e95 \u00b7 \u9009\u4e2d\u5b57/\u9009\u4e2d\u5e95 \u00b7 \u6807\u9898/\u6807\u9898\u5e26 \u00b7 \u6807\u7b7e/\u9762\u677f \u00b7 \u8bfb\u6570/\u8bfb\u6570\u5e95 \u00b7 \u6309\u94ae/\u6309\u94ae\u5e95
SHORT_LABELS = [
    "\u683c\u5185\u5b57/\u683c\u5e95",
    "\u9009\u4e2d\u5b57/\u9009\u4e2d\u5e95",
    "\u6807\u9898/\u6807\u9898\u5e26",
    "\u6807\u7b7e/\u9762\u677f",
    "\u8bfb\u6570/\u8bfb\u6570\u5e95",
    "\u6309\u94ae/\u6309\u94ae\u5e95",
]


# --------------------------------------------------------------------------
# fonts / raster helpers (self-contained: no existing generator is imported)
# --------------------------------------------------------------------------
_font_cache = {}


def get_font(size):
    size = int(size)
    if size in _font_cache:
        return _font_cache[size]
    f = None
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\simsun.ttc"):
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
                break
            except Exception:
                pass
    if f is None:
        f = ImageFont.load_default()
    _font_cache[size] = f
    return f


def upscale(im, n):
    return im.resize((im.width * n, im.height * n), Image.NEAREST)


def rgba(argb):
    return ((argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF, (argb >> 24) & 0xFF)


def hexs(rgb):
    return "#%02X%02X%02X" % (rgb[0], rgb[1], rgb[2])


def mix(a, b, t):
    """Linear blend: t=0 -> a, t=1 -> b.  Used only to lighten/darken a SAMPLED
    copper tone (never to invent a hue)."""
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def lum(rgb):
    """WCAG relative luminance."""
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2])


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# --------------------------------------------------------------------------
# 1. geometry -- parsed out of the zero-MC-import layout class
# --------------------------------------------------------------------------
def parse_layout(path):
    with io.open(path, "r", encoding="utf-8") as f:
        src = f.read()
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)

    ints, colors, int_arrays, strings = {}, {}, {}, {}
    for m in re.finditer(r"public\s+static\s+final\s+int\s+(\w+)\s*=\s*(\d+)\s*;", src):
        ints[m.group(1)] = int(m.group(2))
    for m in re.finditer(r"public\s+static\s+final\s+int\s+(\w+)\s*=\s*(0x[0-9A-Fa-f]{8})\s*;", src):
        colors[m.group(1)] = int(m.group(2), 16)
    for m in re.finditer(r"public\s+static\s+final\s+int\[\]\s+(\w+)\s*=\s*\{([^}]*)\}\s*;", src):
        int_arrays[m.group(1)] = [int(v, 0) for v in re.findall(r"0x[0-9A-Fa-f]+|-?\d+", m.group(2))]
    for m in re.finditer(r"public\s+static\s+final\s+String\s+(\w+)\s*=\s*\"([^\"]*)\"\s*;", src):
        strings[m.group(1)] = m.group(2)

    need = ("PANEL_W", "PANEL_H", "TRACK_X", "TRACK_Y", "TRACK_W", "TRACK_H",
            "SLOT_W", "SLOT_H", "SLOT_Y", "SLOT_PAD", "SNAP_TICK_W", "SNAP_TICK_H",
            "CURRENT_X", "CURRENT_Y", "CURRENT_W", "CURRENT_H", "SWATCH_W",
            "CLOSE_X", "CLOSE_Y", "CLOSE_W", "CLOSE_H",
            "HINT_X", "HINT_Y", "HINT_W", "HINT_H",
            "EDGE", "TITLE_H", "TITLE_X", "TITLE_Y", "PAD")
    missing = [k for k in need if k not in ints]
    if missing or "SLOT_XS" not in int_arrays:
        raise RuntimeError("FluidChoiceTrack.java parse came back empty: missing %s" % missing)
    return {"int": ints, "color": colors, "int_array": int_arrays, "str": strings}


# --------------------------------------------------------------------------
# 2. liquid names (shipped lang) + liquid colours (shipped textures)
# --------------------------------------------------------------------------
def load_lang():
    with io.open(LANG_ZH, "r", encoding="utf-8") as f:
        return json.load(f)


def fluid_name_key(fid):
    return "fluid_type.unit_operations." + fid


def fluid_body_color(fid):
    """Dominant opaque pixel of the shipped still texture == the colour the
    liquid actually renders as in game.  Not a guess, not a re-derivation."""
    p = os.path.join(FLUID_TEX, fid + "_still.png")
    im = Image.open(p).convert("RGBA")
    px = [q for q in im.getdata() if q[3] >= 128]
    if not px:
        raise RuntimeError("texture is fully transparent: %s" % p)
    return collections.Counter((q[0], q[1], q[2]) for q in px).most_common(1)[0][0], p


# --------------------------------------------------------------------------
# 3. copper -- sampled out of the Create jar, then verified
# --------------------------------------------------------------------------
CU_TEX = [
    "assets/create/textures/block/pipes.png",
    "assets/create/textures/block/copper_casing.png",
    "assets/create/textures/block/copper/copper_tiles.png",
    "assets/create/textures/block/smart_pipe_1.png",
]
# copper in SHADOW (the deep maroon / umber tiers) lives in these two, not in the
# casing (whose dark half is neutral grey):
CU_SHADOW_TEX = [
    "assets/create/textures/block/encased_pipe.png",
    "assets/create/textures/block/fluid_valve.png",
]


def open_jar():
    for p in JAR_CANDIDATES:
        if os.path.exists(p):
            return zipfile.ZipFile(p), p
    raise RuntimeError("Create jar not found in: %s" % JAR_CANDIDATES)


def tex_pixels(z, name):
    im = Image.open(io.BytesIO(z.read(name))).convert("RGBA")
    return [(q[0], q[1], q[2]) for q in im.getdata() if q[3] >= 128]


def copper_ramp(pix):
    """The warm copper family (R>G>B, R>100) sorted by luminance -> percentiles.
    The pipe textures are a clean hand-drawn copper ramp, so percentiles land on
    the artist's own tones rather than on interpolation noise."""
    cu = [q for q in pix if q[0] > q[1] > q[2] and q[0] > 100]
    cu.sort(key=lum)
    if len(cu) < 20:
        raise RuntimeError("copper family too small to sample: %d px" % len(cu))

    def pct(t):
        return cu[max(0, min(len(cu) - 1, int(t * (len(cu) - 1))))]
    return {"sheen": pct(0.97), "light": pct(0.80), "mid": pct(0.50),
            "dark": pct(0.22), "deep": pct(0.08), "deepest": pct(0.02)}


def shadow_anchors(pix):
    """The two dark tiers of the copper ramp: a deep maroon and an umber."""
    cu = [q for q in pix if q[0] > q[1] >= q[2] and q[0] > 30]
    cu.sort(key=lum)
    if len(cu) < 20:
        raise RuntimeError("copper shadow family too small: %d px" % len(cu))

    def pct(t):
        return cu[max(0, min(len(cu) - 1, int(t * (len(cu) - 1))))]
    return {"maroon": pct(0.02), "umber": pct(0.25)}


def grey_anchor(pix):
    """The copper casing's neutral metal: near-achromatic mid grey."""
    g = [q for q in pix if max(q) - min(q) < 12 and 40 < q[0] < 110]
    if not g:
        raise RuntimeError("no neutral grey found in copper_casing.png")
    return collections.Counter(g).most_common(1)[0][0]


def sample_copper():
    z, jar = open_jar()
    pipe = tex_pixels(z, CU_TEX[0]) + tex_pixels(z, CU_TEX[2])
    casing = tex_pixels(z, CU_TEX[1])
    smart = tex_pixels(z, CU_TEX[3])
    shadow = tex_pixels(z, CU_SHADOW_TEX[0]) + tex_pixels(z, CU_SHADOW_TEX[1])
    ramp = copper_ramp(pipe)
    ramp.update(shadow_anchors(shadow))
    ramp["casing"] = grey_anchor(casing)
    # the smart pipe's own yellow marker (its "filter" chevron) -- used as the
    # "selected" tone so the highlight matches the block the menu belongs to.
    yellows = [q for q in smart if q[0] > 200 and q[1] > 150 and q[2] < 150]
    if not yellows:
        raise RuntimeError("no yellow marker found in smart_pipe_1.png")
    ramp["marker"] = collections.Counter(yellows).most_common(1)[0][0]
    return ramp, jar, z


def verify_copper(ramp, z):
    """Re-check every anchor really occurs in the texture it was sampled from."""
    src = {"sheen": CU_TEX[0], "light": CU_TEX[0], "mid": CU_TEX[0],
           "dark": CU_TEX[2], "deep": CU_TEX[2], "deepest": CU_TEX[0],
           "maroon": CU_SHADOW_TEX[0], "umber": CU_SHADOW_TEX[1],
           "casing": CU_TEX[1], "marker": CU_TEX[3]}
    ok = True
    for k, tex in src.items():
        c = ramp[k]
        near = 0
        for a, b, d in tex_pixels(z, tex):
            if abs(a - c[0]) <= 10 and abs(b - c[1]) <= 10 and abs(d - c[2]) <= 10:
                near += 1
        tag = "PASS" if near > 0 else "FAIL"
        if near == 0:
            ok = False
        print("  [%s] %-8s %s  <- %s  (%d px within +-10)" % (tag, k, hexs(c), tex, near))
    return ok


# --------------------------------------------------------------------------
# 4. the three copper colour schemes
#    Every tone below is either a SAMPLED anchor or a uniform mix() of one;
#    the mix is printed so nothing is hidden.
# --------------------------------------------------------------------------
def build_schemes(r, shipped=None):
    """shipped != None  -> build candidate C out of the java PIPE_* constants
    (the palette the mod actually ships) instead of re-deriving it here."""
    A = dict(
        key="A",
        edge=rgba(0x3D161E),                # -> replaced by r["maroon"] below
        face=None, hi=None, title_bg=None, title_text=None,
        groove=None, groove_shadow=None, slot=None, slot_edge=None, slot_text=None,
        select=None, select_edge=None, select_text=None, tick=None,
        label=None, hint=None, cur_bg=None, cur_edge=None, cur_text=None,
        btn=None, btn_edge=None, btn_text=None, frame_w=0, frame=None,
        drag_knob=None, drag_knob_dot=None,
    )
    A.update(dict(
        edge=r["maroon"], face=r["umber"], hi=r["dark"],
        title_bg=r["maroon"], title_text=rgba(0xF2EEE3),
        groove=r["maroon"], groove_shadow=r["umber"],
        slot=r["mid"], slot_edge=r["deepest"], slot_text=r["maroon"],
        select=r["marker"], select_edge=r["maroon"], select_text=r["maroon"],
        tick=r["deepest"],
        label=rgba(0xF2EEE3), hint=rgba(0xF2EEE3),
        cur_bg=r["light"], cur_edge=r["maroon"], cur_text=r["maroon"],
        btn=r["light"], btn_edge=r["maroon"], btn_text=r["maroon"],
        # A/B keep the ORIGINAL knob colours (so their PNGs stay byte-identical):
        # the knob was drawn in `edge`, its dot in `btn_text`.
        drag_knob=r["maroon"], drag_knob_dot=r["maroon"],
    ))

    B = dict(A)
    B.update(dict(
        edge=r["deepest"], face=r["sheen"], hi=mix(r["sheen"], (255, 255, 255), 0.30),
        title_bg=r["mid"], title_text=r["maroon"],
        groove=r["deep"], groove_shadow=r["deepest"],
        slot=mix(r["sheen"], (255, 255, 255), 0.32), slot_edge=r["deepest"],
        slot_text=r["maroon"],
        select=r["maroon"], select_edge=r["marker"], select_text=r["marker"],
        tick=rgba(0xF2EEE3),
        label=r["maroon"], hint=r["maroon"],
        cur_bg=mix(r["sheen"], (255, 255, 255), 0.42), cur_edge=r["deepest"],
        cur_text=r["maroon"],
        btn=mix(r["sheen"], (255, 255, 255), 0.30), btn_edge=r["deepest"],
        btn_text=r["maroon"],
        drag_knob=r["deepest"], drag_knob_dot=r["maroon"],
    ))

    C = dict(A)
    if shipped is not None:
        # 🔴 2026-10-06: candidate C is now the SHIPPED palette.  The tones come
        # from the java constants (FluidChoiceTrack.PIPE_*), NOT from this
        # script's own mix() -- otherwise the preview and the real screen would
        # drift apart.  The sampled values are still verified against them below
        # (main() prints PASS/FAIL per tone), so the "sampled from Create" claim
        # is preserved.
        C.update(dict(
            edge=rgba(shipped["PIPE_PANEL_EDGE"]),
            face=rgba(shipped["PIPE_PANEL_FACE"]),
            hi=rgba(shipped["PIPE_PANEL_HI"]),
            title_bg=rgba(shipped["PIPE_TITLE_BG"]),
            title_text=rgba(shipped["PIPE_TITLE_TEXT"]),
            groove=rgba(shipped["PIPE_GROOVE"]),
            groove_shadow=rgba(shipped["PIPE_GROOVE_SHADOW"]),
            slot=rgba(shipped["PIPE_SLOT"]),
            slot_edge=rgba(shipped["PIPE_SLOT_EDGE"]),
            slot_text=rgba(shipped["PIPE_SLOT_TEXT"]),
            select=rgba(shipped["PIPE_SELECT"]),
            select_edge=rgba(shipped["PIPE_SELECT_EDGE"]),
            select_text=rgba(shipped["PIPE_SELECT_TEXT"]),
            tick=rgba(shipped["PIPE_TICK"]),
            label=rgba(shipped["PIPE_LABEL"]),
            hint=rgba(shipped["PIPE_HINT"]),
            cur_bg=rgba(shipped["PIPE_CURRENT_BG"]),
            cur_edge=rgba(shipped["PIPE_CURRENT_EDGE"]),
            cur_text=rgba(shipped["PIPE_CURRENT_TEXT"]),
            btn=rgba(shipped["PIPE_BTN"]),
            btn_edge=rgba(shipped["PIPE_BTN_EDGE"]),
            btn_text=rgba(shipped["PIPE_BTN_TEXT"]),
            drag_knob=rgba(shipped["PIPE_DRAG_KNOB"]),
            drag_knob_dot=rgba(shipped["PIPE_DRAG_KNOB_DOT"]),
            frame_w=shipped["PIPE_FRAME_W"],
            frame=rgba(shipped["PIPE_FRAME"]),
        ))
        return [A, B, C]

    C.update(dict(
        edge=r["maroon"], face=r["casing"], hi=mix(r["casing"], (255, 255, 255), 0.18),
        title_bg=r["maroon"], title_text=r["marker"],
        groove=r["maroon"], groove_shadow=r["casing"],
        slot=r["light"], slot_edge=r["maroon"], slot_text=r["maroon"],
        select=r["marker"], select_edge=r["maroon"], select_text=r["maroon"],
        tick=r["mid"],
        label=rgba(0xF2EEE3), hint=rgba(0xF2EEE3),
        cur_bg=r["mid"], cur_edge=r["maroon"], cur_text=r["maroon"],
        btn=r["mid"], btn_edge=r["maroon"], btn_text=r["maroon"],
        frame_w=3, frame=r["mid"],
        drag_knob=r["maroon"], drag_knob_dot=r["maroon"],
    ))
    return [A, B, C]


# --------------------------------------------------------------------------
# 5. panel bitmap (1x shapes, then nearest-neighbour upscale, then text)
# --------------------------------------------------------------------------
def dashed_rect(d, box, color, dash=3, gap=2):
    x0, y0, x1, y1 = box
    for x in range(x0, x1 + 1):
        if (x - x0) % (dash + gap) < dash:
            d.point((x, y0), fill=color)
            d.point((x, y1), fill=color)
    for y in range(y0, y1 + 1):
        if (y - y0) % (dash + gap) < dash:
            d.point((x0, y), fill=color)
            d.point((x1, y), fill=color)


def build_panel(L, S, chips, selected, ghost=-1, knob_x=None):
    b = L["int"]
    W, H, EDGE = b["PANEL_W"], b["PANEL_H"], b["EDGE"]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # outer edge
    d.rectangle([0, 0, W - 1, H - 1], fill=S["edge"])
    # face
    d.rectangle([EDGE, EDGE, W - 1 - EDGE, H - 1 - EDGE], fill=S["face"])
    # optional thick copper frame (candidate C)
    if S["frame_w"]:
        d.rectangle([EDGE, EDGE, W - 1 - EDGE, H - 1 - EDGE],
                    outline=S["frame"], width=S["frame_w"])
    # face highlight (top + left inner line); the title band will cover the top one
    d.line([(EDGE, EDGE), (W - 1 - EDGE, EDGE)], fill=S["hi"])
    d.line([(EDGE, EDGE), (EDGE, H - 1 - EDGE)], fill=S["hi"])
    # title band
    d.rectangle([EDGE, EDGE, W - 1 - EDGE, EDGE + b["TITLE_H"] - 1], fill=S["title_bg"])

    # groove
    tx, ty, tw, th = b["TRACK_X"], b["TRACK_Y"], b["TRACK_W"], b["TRACK_H"]
    d.rectangle([tx, ty, tx + tw - 1, ty + th - 1], fill=S["groove"])
    d.line([(tx, ty), (tx + tw - 1, ty)], fill=S["groove_shadow"])
    d.line([(tx, ty), (tx, ty + th - 1)], fill=S["groove_shadow"])

    # snap ticks
    for i in range(len(L["int_array"]["SLOT_XS"])):
        cx = L["int_array"]["SLOT_XS"][i] + b["SLOT_W"] // 2
        sx = cx - b["SNAP_TICK_W"] // 2
        sy = ty + th - b["SLOT_PAD"] - b["SNAP_TICK_H"]
        d.rectangle([sx, sy, sx + b["SNAP_TICK_W"] - 1, sy + b["SNAP_TICK_H"] - 1],
                    fill=S["tick"])

    # slots
    for i, x in enumerate(L["int_array"]["SLOT_XS"]):
        box = [x, b["SLOT_Y"], x + b["SLOT_W"] - 1, b["SLOT_Y"] + b["SLOT_H"] - 1]
        if i == selected:
            d.rectangle(box, fill=S["select"], outline=S["select_edge"])
        else:
            d.rectangle(box, fill=S["slot"], outline=S["slot_edge"])

    # drag-in-progress ghost
    if ghost >= 0 and ghost != selected:
        gx = L["int_array"]["SLOT_XS"][ghost]
        gi = b["GHOST_INSET"]
        dashed_rect(d, [gx + gi, b["SLOT_Y"] + gi,
                        gx + b["SLOT_W"] - 1 - gi, b["SLOT_Y"] + b["SLOT_H"] - 1 - gi],
                    S["select_edge"])
        cx0 = L["int_array"]["SLOT_XS"][selected] + b["SLOT_W"] // 2
        cx1 = L["int_array"]["SLOT_XS"][ghost] + b["SLOT_W"] // 2
        yy = ty + 1
        d.line([(cx0, yy), (cx1, yy)], fill=S["select_edge"])
        step = 1 if cx1 >= cx0 else -1
        for k in range(3):
            d.point((cx1 - step * k, yy + k + 1), fill=S["select_edge"])
            d.point((cx1 - step * k, yy - k - 1), fill=S["select_edge"])

    # pointer knob (knob/dot colours are per-scheme: A/B keep the historical
    # edge/btn_text pair, C uses the shipped PIPE_DRAG_KNOB[_DOT] so the dot is
    # actually visible on the dark knob)
    if knob_x is not None:
        kx = max(tx, min(knob_x, tx + tw - 1))
        d.rectangle([kx - 3, ty - 2, kx + 3, ty + th + 1], fill=S["drag_knob"])
        d.point((kx, ty - 1), fill=S["drag_knob_dot"])
        d.point((kx, ty + th), fill=S["drag_knob_dot"])

    # current-selection readout
    cx0, cy0, cw0, ch0 = b["CURRENT_X"], b["CURRENT_Y"], b["CURRENT_W"], b["CURRENT_H"]
    d.rectangle([cx0, cy0, cx0 + cw0 - 1, cy0 + ch0 - 1],
                fill=S["cur_bg"], outline=S["cur_edge"])
    sw = b["SWATCH_W"]
    d.rectangle([cx0 + 1, cy0 + 1, cx0 + sw, cy0 + ch0 - 2], fill=rgba(0xFF000000 | (
        (chips[selected][0] << 16) | (chips[selected][1] << 8) | chips[selected][2])))
    d.rectangle([cx0 + 1, cy0 + 1, cx0 + sw, cy0 + ch0 - 2], outline=S["edge"])

    # close button
    bx, by, bw, bh = b["CLOSE_X"], b["CLOSE_Y"], b["CLOSE_W"], b["CLOSE_H"]
    d.rectangle([bx, by, bx + bw - 1, by + bh - 1], fill=S["btn"], outline=S["btn_edge"])
    return im


def paint_text(L, S, names, selected, scale, out, ox, oy, fit):
    """Draw the panel's text on the ALREADY-UPSCALED image at (ox, oy) device px."""
    b = L["int"]
    d = ImageDraw.Draw(out)
    f_title = get_font(int(9 * scale))
    f_lab = get_font(int(8.6 * scale))
    f_slot = get_font(fit)
    f_hint = get_font(int(7.6 * scale))

    def P(x, y):
        return (ox + x * scale, oy + y * scale)

    d.text(P(b["TITLE_X"], b["TITLE_Y"]), T_TITLE, font=f_title, fill=S["title_text"])
    d.text(P(b["PAD"], b["LABEL_Y"]), T_LABEL, font=f_lab, fill=S["label"])
    for i, x in enumerate(L["int_array"]["SLOT_XS"]):
        col = S["select_text"] if i == selected else S["slot_text"]
        cx = ox + (x + b["SLOT_W"] / 2.0) * scale
        cy = oy + (b["SLOT_Y"] + b["SLOT_H"] / 2.0) * scale
        d.text((cx, cy), names[i], font=f_slot, fill=col, anchor="mm")
    d.text((ox + (b["CURRENT_X"] + b["SWATCH_W"] + 6) * scale,
            oy + (b["CURRENT_Y"] + b["CURRENT_H"] / 2.0) * scale),
           T_CUR + "\uff1a" + names[selected], font=f_lab, fill=S["cur_text"],
           anchor="lm")
    d.text(P(b["HINT_X"], b["HINT_Y"] + b["HINT_H"] / 2.0), T_HINT, font=f_hint,
           fill=S["hint"], anchor="lm")
    d.text((ox + (b["CLOSE_X"] + b["CLOSE_W"] / 2.0) * scale,
            oy + (b["CLOSE_Y"] + b["CLOSE_H"] / 2.0) * scale),
           T_CLOSE, font=f_lab, fill=S["btn_text"], anchor="mm")


def fit_slot_font(names, slot_w, scale, max_size):
    """Largest font (device px) at which EVERY name fits its slot cell."""
    avail = (slot_w - 4) * scale
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    f = int(max_size)
    while f > 5:
        fo = get_font(f)
        if max(probe.textlength(n, font=fo) for n in names) <= avail:
            return f
        f -= 1
    return f


def panel_image(L, S, names, chips, selected, scale, fit, ghost=-1, knob_x=None):
    panel = build_panel(L, S, chips, selected, ghost, knob_x)
    up = upscale(panel, scale)
    paint_text(L, S, names, selected, scale, up, 0, 0, fit)
    return up


# --------------------------------------------------------------------------
# 6. glyph gate
# --------------------------------------------------------------------------
def glyph_gate(font, strings):
    def probe(ch):
        img = Image.new("L", (48, 48), 0)
        ImageDraw.Draw(img).text((0, 0), ch, font=font, fill=255)
        return img.tobytes()
    notdef = probe("\uffff")
    missing = []
    for s in strings:
        for ch in s:
            if ch in " \u3000":
                continue
            if probe(ch) == notdef:
                missing.append(ch)
    if missing:
        raise RuntimeError("missing glyphs (would be drawn as boxes): %s"
                           % sorted(set(missing)))


# --------------------------------------------------------------------------
# 7. sheets
# --------------------------------------------------------------------------
def panel_contrast_report(S, chips, names):
    """The pairs that matter.  Returns a list of (label, ratio)."""
    return [
        ("slot name / slot", contrast(S["slot_text"], S["slot"]), S["slot_text"], S["slot"]),
        ("selected name / selected", contrast(S["select_text"], S["select"]),
         S["select_text"], S["select"]),
        ("title / title band", contrast(S["title_text"], S["title_bg"]),
         S["title_text"], S["title_bg"]),
        ("label / panel face", contrast(S["label"], S["face"]), S["label"], S["face"]),
        ("readout / readout bg", contrast(S["cur_text"], S["cur_bg"]),
         S["cur_text"], S["cur_bg"]),
        ("button / button bg", contrast(S["btn_text"], S["btn"]),
         S["btn_text"], S["btn"]),
    ]


def candidate_sheet(L, S, idx, names, chips, scale, fit):
    b = L["int"]
    selected = 1                       # 硫酸铜溶液 -- the most saturated chip
    sheet = Image.new("RGBA", (SHEET_W, SHEET_H), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    f_h1 = get_font(30)
    f_h2 = get_font(24)
    f_leg = get_font(20)
    f_note = get_font(17)

    d.text((48, 26), T_SHEET, font=f_h1, fill=INK)
    d.text((48, 72), CAND_NAMES[idx] + "   " + CAND_BLURB[idx], font=f_h2, fill=INK)

    panel = panel_image(L, S, names, chips, selected, scale, fit)
    pw, ph = panel.size
    px, py = (SHEET_W - pw) // 2, 98
    sheet.alpha_composite(panel, (px, py))
    d.rectangle([px - 1, py - 1, px + pw, py + ph], outline=INK)

    y = py + ph + 20
    d.text((48, y), T_LEGEND, font=f_leg, fill=INK)
    y += 30
    x = 48
    step = (SHEET_W - 96) // 4
    for i, n in enumerate(names):
        d.rectangle([x, y, x + 26, y + 26], fill=rgba(0xFF000000 | (
            (chips[i][0] << 16) | (chips[i][1] << 8) | chips[i][2])), outline=INK)
        d.text((x + 36, y + 3), n, font=f_leg, fill=INK_SOFT)
        x += step
    y += 40

    for line in (T_SRC, T_SRC2, T_SRC3, T_FIT % fit):
        d.text((48, y), line, font=f_note, fill=INK_SOFT)
        y += 24
    # short labels so the line never runs off the 908px sheet
    rep = panel_contrast_report(S, chips, names)
    for half in (range(0, 3), range(3, 6)):
        head = ("WCAG \u5bf9\u6bd4\u5ea6\uff1a" if half.start == 0
                else "\u3000\u3000\u3000\u3000\u3000\u3000\u3000")
        d.text((48, y), head + "   ".join(
            "%s %.1f:1" % (SHORT_LABELS[i], rep[i][1]) for i in half),
            font=f_note, fill=INK_SOFT)
        y += 24
    return sheet


def comparison_sheet(L, schemes, names, chips, scale, fit):
    sheet = Image.new("RGBA", (CMP_W, CMP_H), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    f_h1 = get_font(30)
    f_h2 = get_font(22)
    f_leg = get_font(18)
    f_note = get_font(17)

    # \u667a\u80fd\u6d41\u4f53\u7ba1\u9053 \u00b7 \u6d41\u4f53\u8fc7\u6ee4\u83dc\u5355 \u2014\u2014 \u4e09\u5019\u9009\u5e76\u6392
    d.text((44, 18), T_SHEET + "   \u2014   \u4e09\u5019\u9009\u5e76\u6392",
           font=f_h1, fill=INK)

    selected = 1
    x = 44
    gap = 72
    top = 90
    for i, S in enumerate(schemes):
        d.text((x, top - 32), CAND_NAMES[i], font=f_h2, fill=INK)
        panel = panel_image(L, S, names, chips, selected, scale, fit)
        pw, ph = panel.size
        sheet.alpha_composite(panel, (x, top))
        d.rectangle([x - 1, top - 1, x + pw, top + ph], outline=INK)
        y = top + ph + 14
        rep = panel_contrast_report(S, chips, names)
        for j in range(6):
            d.text((x + 4, y), "%s  %.1f:1" % (SHORT_LABELS[j], rep[j][1]),
                   font=f_leg, fill=INK_SOFT)
            y += 24
        x += pw + gap

    y = 632
    x = 44
    step = (CMP_W - 88) // 4
    for j, n in enumerate(names):
        d.rectangle([x, y, x + 24, y + 24], fill=rgba(0xFF000000 | (
            (chips[j][0] << 16) | (chips[j][1] << 8) | chips[j][2])), outline=INK)
        d.text((x + 32, y + 3), n, font=f_leg, fill=INK_SOFT)
        x += step

    y = 664
    for line in (T_SRC, T_SRC2, T_FIT % fit):
        d.text((44, y), line, font=f_note, fill=INK_SOFT)
        y += 24
    return sheet


# --------------------------------------------------------------------------
def main():
    print("=== smart-fluid-pipe filter menu -- copper colour candidates ===")
    L = parse_layout(LAYOUT_JAVA)
    b = L["int"]
    lang = load_lang()

    names, chips, srcs = [], [], []
    for fid in LIQUID_IDS:
        key = fluid_name_key(fid)
        if key not in lang:
            raise KeyError("missing lang key: %s" % key)
        names.append(lang[key])
        c, p = fluid_body_color(fid)
        chips.append(c)
        srcs.append((fid, c, p))

    if len(names) != len(L["int_array"]["SLOT_XS"]):
        raise RuntimeError("content count %d != slots %d"
                           % (len(names), len(L["int_array"]["SLOT_XS"])))

    xs = L["int_array"]["SLOT_XS"]
    assert xs[0] == b["TRACK_X"] + b["SLOT_PAD"], "SLOT_XS[0] no longer honours SLOT_PAD"
    assert xs[-1] + b["SLOT_W"] == b["TRACK_X"] + b["TRACK_W"] - b["SLOT_PAD"], \
        "SLOT_XS[-1] no longer honours SLOT_PAD"

    ramp, jar, z = sample_copper()
    print("\n-- liquid colours (dominant opaque pixel of the shipped still texture) --")
    for fid, c, p in srcs:
        print("   %-28s %s   <- %s" % (fid, hexs(c), os.path.relpath(p, ROOT)))
    print("\n-- copper anchors sampled from %s --" % os.path.relpath(jar, ROOT))
    for k in ("sheen", "light", "mid", "dark", "deep", "deepest", "umber",
              "maroon", "casing", "marker"):
        print("   %-8s %s" % (k, hexs(ramp[k])))
    print("\n-- anchor verification --")
    verify_copper(ramp, z)

    # 🔴 candidate C is drawn from the SHIPPED java palette (FluidChoiceTrack.PIPE_*),
    # not from a second copy of the sampled tones -- otherwise the PNG and the real
    # screen would drift.  The sampled scheme is still computed and compared below.
    shipped_layout = parse_layout(LAYOUT_JAVA)
    shipped = dict(shipped_layout["color"])
    # PIPE_FRAME_W is a plain decimal int (the frame thickness), not an 0xAARRGGBB colour
    shipped["PIPE_FRAME_W"] = shipped_layout["int"]["PIPE_FRAME_W"]
    schemes = build_schemes(ramp, shipped)
    Csample = build_schemes(ramp)[2]
    Cship = schemes[2]

    print("\n-- shipped PIPE_* palette vs the tones sampled from Create --")
    drift = []
    for k in sorted(k for k in Csample if not k.startswith("_") and k != "key"):
        a, c = Csample[k], Cship.get(k)
        # sampled tones are RGB 3-tuples (read straight off a texture), shipped
        # ones are RGBA 4-tuples -> compare on RGB only.
        same = (a[:3] == c[:3]) if isinstance(a, tuple) and isinstance(c, tuple) else (a == c)
        if not same:
            drift.append(k)
        tag = "PASS" if same else "diff"
        if isinstance(a, tuple):
            print("  [%s] %-16s sampled %s   shipped %s" % (tag, k, hexs(a), hexs(c)))
        else:
            print("  [%s] %-16s sampled %s   shipped %s" % (tag, k, a, c))
    unexpected = [k for k in drift if k != "drag_knob_dot"]
    if unexpected:
        print("  !! the shipped palette drifted from the sampled one at: %s" % unexpected)

    fit = fit_slot_font(names, b["SLOT_W"], SCALE, 8.4 * SCALE)
    gate_font = get_font(24)
    glyph_gate(gate_font, names + [T_TITLE, T_LABEL, T_CUR, T_HINT, T_CLOSE,
                                   T_LEGEND, T_SRC, T_SRC2, T_SRC3, T_SHEET]
               + CAND_NAMES + CAND_BLURB)

    print("\n-- readability (WCAG) --")
    for i, S in enumerate(schemes):
        rep = panel_contrast_report(S, chips, names)
        print("   %s" % CAND_NAMES[i])
        for lab, ratio, fg, bg in rep:
            flag = "OK " if ratio >= 2.5 else "LOW"
            print("      [%s] %-22s %.2f:1  (%s on %s)"
                  % (flag, lab, ratio, hexs(fg), hexs(bg)))

    # \u5019\u9009A_\u6df1\u94dc\u5e95 / \u5019\u9009B_\u6d45\u94dc\u5e95 / \u5019\u9009C_\u94dc\u6846\u6df1\u5e95
    file_names = ["\u5019\u9009A_\u6df1\u94dc\u5e95.png",
                  "\u5019\u9009B_\u6d45\u94dc\u5e95.png",
                  "\u5019\u9009C_\u94dc\u6846\u6df1\u5e95.png"]
    os.makedirs(OUT, exist_ok=True)
    paths = []
    for i, S in enumerate(schemes):
        p = os.path.join(OUT, file_names[i])
        candidate_sheet(L, S, i, names, chips, SCALE, fit).convert("RGB").save(p)
        paths.append(p)
    pc = os.path.join(OUT, "_\u4e09\u5019\u9009\u5bf9\u7167.png")
    comparison_sheet(L, schemes, names, chips, SCALE, fit).convert("RGB").save(pc)
    paths.append(pc)

    print("\npanel %dx%d @x%d, %d slots, slot font %dpx (device)"
          % (b["PANEL_W"], b["PANEL_H"], SCALE, len(names), fit))
    for p in paths:
        print("  %s" % p)


if __name__ == "__main__":
    main()
