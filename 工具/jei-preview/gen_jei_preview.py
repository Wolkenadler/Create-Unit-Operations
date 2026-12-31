# -*- coding: utf-8 -*-
"""
工具/jei-preview/gen_jei_preview.py -- offline JEI recipe-category previews.

WHY OFFLINE (and what this image is / is not)
  JEI draws its own panel chrome, slot sprites, item/fluid sprites and hover
  tooltips.  A python script cannot re-run that renderer.  So these sheets are
  EQUAL-SCALE SCHEMATICS: every coordinate is PARSED out of the implementation
  (the shared geometry class + the per-category sources + the recipe JSONs +
  the pure *Balance classes), never hand-drawn from a design mock.  Deviations
  that remain (panel chrome colour, missing single-texture icons) are NAMED on
  the sheet itself.

SINGLE SOURCE OF TRUTH (all parsed, none re-typed)
  geometry   -> src/main/java/.../client/jei/JeiCategoryGeometry.java
  slots      -> the three category sources (regex on addSlot(...) calls)
  numbers    -> block/LithographyBalance.java, block/ElectrolysisBalance.java,
                block/ElectrolysisGasBalance.java
  recipes    -> src/main/resources/data/unit_operations/recipe/*.json
  names      -> src/main/resources/assets/unit_operations/lang/zh_cn.json
  fluid tint -> the shipped *_still.png textures (average colour)

NO CHINESE LITERALS IN THIS FILE (Windows GBK source-decoding trap).
Captions live in 工具/jei-preview/jei_preview_texts.json (read as utf-8).
Output -> 预览/JEI/
"""

import json
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

import gen_manual as gm  # noqa: E402  (get_font / upscale / H)

OUT = os.path.join(ROOT, "预览", "JEI")
TEXTS = os.path.join(HERE, "jei_preview_texts.json")

JEI_DIR = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "client", "jei")
BAL_DIR = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block")
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
TAG_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "tags", "item")
TEX_ITEM = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "item")
TEX_BLOCK = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
LANG_ZH = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang", "zh_cn.json")

SCALE = 3

SHEET_BG = (245, 243, 238, 255)
INK = (38, 35, 31, 255)
INK_SOFT = (96, 90, 82, 255)

PANEL_BG = (198, 198, 198, 255)
PANEL_EDGE = (85, 85, 85, 255)
SLOT_FILL = (139, 139, 139, 255)
SLOT_DARK = (55, 55, 55, 255)
SLOT_LIGHT = (255, 255, 255, 255)
ARROW_INK = (70, 70, 70, 255)
TEXT_COLOR = (0x40, 0x40, 0x40, 255)
GUIDE_A = (200, 40, 40, 255)
GUIDE_B = (30, 90, 200, 255)

# JEI 19.57 slot-box conventions (verified from the jar bytecode; see the
# memory entry "JEI 类别页的几何与接口口径").
SLOT_PAD_STD = 1     # setStandardSlotBackground -> OffsetDrawable(-1,-1), 18x18
SLOT_PAD_OUT = 5     # setOutputSlotBackground   -> OffsetDrawable(-5,-5), 26x26
ARROW_W, ARROW_H = 22, 16

WATER_FALLBACK = (63, 118, 228, 255)   # vanilla water; NOT rendered from a mod texture


# --------------------------------------------------------------------------
# java / json parsing
# --------------------------------------------------------------------------
def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def parse_java_ints(path):
    """Every `static final int NAME = <expr>;` -- expr may reference earlier names.

    JeiCategoryGeometry declares TEXT_Y_ENERGY = ARROW_Y + 22 (an expression, not a
    literal), so a literal-only regex would silently miss it -- that is exactly the
    "criterion out of range" failure mode the project records.  Resolve iteratively
    and REFUSE (raise) if anything stays unresolved.
    """
    src = strip_comments(read(path))
    exprs, ints = {}, {}
    for m in re.finditer(r"static\s+final\s+int\s+(\w+)\s*=\s*([^;]+);", src):
        exprs[m.group(1)] = m.group(2).strip()
    for _ in range(len(exprs) + 2):
        for name, expr in exprs.items():
            if name in ints:
                continue
            e = re.sub(r"\b([A-Za-z_]\w*)\b",
                       lambda mm: str(ints[mm.group(1)]) if mm.group(1) in ints else mm.group(1),
                       expr)
            if not re.fullmatch(r"[0-9a-fA-FxX_()+\-*/ ]+", e):
                continue
            try:
                ints[name] = int(eval(e.replace("_", ""), {"__builtins__": {}}, {}))
            except Exception:
                pass
    # Names whose expression references ANOTHER CLASS (e.g. `= ElectrolysisBalance.X`)
    # are aliases the caller must resolve explicitly; anything else unresolved is a
    # parse failure and must be loud.
    unresolved = [n for n in exprs if n not in ints and "." not in exprs[n]]
    if unresolved:
        raise RuntimeError("%s: unresolved int constants %s" % (os.path.basename(path), unresolved))
    return ints


def parse_slots(path):
    """Slots as declared in a category source: (role, column, row_expression, background).

    The background comes off the same statement's chain, so the preview draws the
    frame the implementation actually asks JEI for -- after the 2026-10-04 ruling
    that is `setStandardSlotBackground()` (18x18) for outputs too, not the 26x26
    output frame that used to overlap its neighbour by 4px.
    """
    src = strip_comments(read(path))
    pat = re.compile(
        r"\.addSlot\(RecipeIngredientRole\.(INPUT|OUTPUT),\s*"
        r"JeiCategoryGeometry\.(IN_X|OUT_X),\s*"
        r"JeiCategoryGeometry\.rowY\(([^)]+)\)\)"
        r"(?P<chain>[^;]*?);", re.S)
    out = []
    for m in pat.finditer(src):
        chain = m.group("chain")
        if ".setOutputSlotBackground()" in chain:
            bg = "output"
        elif ".setStandardSlotBackground()" in chain:
            bg = "standard"
        else:
            bg = "none"
        out.append((m.group(1), m.group(2), m.group(3).strip(), bg))
    return out


def bg_for(slots, role, row):
    for r, _c, rw, bg in slots:
        if r == role and rw == str(row):
            return bg
    raise KeyError("no parsed slot for %s row %s (source layout changed?)" % (role, row))


VANILLA = {}   # filled from jei_preview_texts.json["vanilla_names"]


def lang_name(lang, keys, fallback_id=None):
    for k in keys:
        if k in lang:
            return lang[k]
    if fallback_id is not None and fallback_id in VANILLA:
        return VANILLA[fallback_id] + " (vanilla)"
    raise KeyError("no lang name for %s among %s" % (fallback_id, keys))


def item_name(lang, item_id):
    ns, path = item_id.split(":")
    return lang_name(lang, ["item.%s.%s" % (ns, path), "block.%s.%s" % (ns, path)], item_id)


def fluid_name(lang, fluid_id):
    ns, path = fluid_id.split(":")
    return lang_name(lang, ["fluid_type.%s.%s" % (ns, path),
                            "block.%s.%s" % (ns, path),
                            "item.%s.%s" % (ns, path)], fluid_id)


def item_texture(item_id):
    path = item_id.split(":")[1]
    for d in (TEX_ITEM, TEX_BLOCK):
        p = os.path.join(d, path + ".png")
        if os.path.exists(p):
            return p
    return None


TRACE_FLOOR_PERMILLE = 20
CHROMA_FLOOR = 24
CHROMA_MIN_SPAN = 3


def parse_gas_tints():
    """Fluid id -> representative colour, parsed from ModFluids (GAS_COLORS + COLOR_*).

    Mirrors ModFluids.tintColorFor's weighted-blend rule (see
    ModFluids.blendedCompositionColor) so the mixed-gas slot is tinted the way
    the client actually tints it.
    """
    src = strip_comments(read(os.path.join(ROOT, "src", "main", "java", "com", "rog",
                                           "unit_operations", "fluid", "ModFluids.java")))
    colors = {}
    for m in re.finditer(r"static\s+final\s+int\s+(COLOR_\w+)\s*=\s*(0x[0-9A-Fa-f]{6})\s*;", src):
        colors[m.group(1)] = int(m.group(2), 16)
    holder = {}
    for m in re.finditer(r"DeferredHolder<\s*Fluid\s*,[^>]*>\s+(\w+)\s*=\s*"
                         r"FLUIDS\.register\(\"([\w.]+)\"", src):
        holder[m.group(1)] = m.group(2)
    out = {}
    block = re.search(r"GAS_COLORS\s*=\s*Map\.ofEntries\((.*?)\);", src, flags=re.S)
    if not block:
        raise RuntimeError("ModFluids.GAS_COLORS block not found")
    for m in re.finditer(r"(\w+)\.getId\(\)\s*,\s*(COLOR_\w+|0x[0-9A-Fa-f]{6})", block.group(1)):
        name = holder.get(m.group(1))
        if name is None:
            raise RuntimeError("GAS_COLORS entry not resolvable: %s" % m.group(0))
        tok = m.group(2)
        if tok.startswith("0x"):
            out["unit_operations:" + name] = int(tok, 16)
        elif tok in colors:
            out["unit_operations:" + name] = colors[tok]
        else:
            raise RuntimeError("GAS_COLORS colour not resolvable: %s" % m.group(0))
    if not out:
        raise RuntimeError("no gas tints parsed")
    return out


def blended_tint(weights, tints):
    """Weighted sRGB blend + trace floor 20 permille + chroma floor 24.

    Mirrors ModFluids.blendedCompositionColor.  Integer rounding follows Java
    Math.round (half up: floor(x + 0.5)).  Returns 0xRRGGBB or None.
    """
    if isinstance(weights, dict):
        items = [(g, p) for g, p in weights.items() if p > 0 and g in tints]
        if not items:
            return None
        kept = [(g, p) for g, p in items if p >= TRACE_FLOOR_PERMILLE] or items
    else:
        kept = [(g, 1) for g in weights if g in tints]
        if not kept:
            return None
    total = sum(p for _, p in kept)
    rgb = [0, 0, 0]
    for g, p in kept:
        c = tints[g]
        rgb[0] += ((c >> 16) & 0xFF) * p
        rgb[1] += ((c >> 8) & 0xFF) * p
        rgb[2] += (c & 0xFF) * p
    r, g_, b = [(v + total // 2) // total for v in rgb]
    mx, mn = max(r, g_, b), min(r, g_, b)
    d = mx - mn
    if CHROMA_MIN_SPAN <= d < CHROMA_FLOOR:
        mid2 = mx + mn
        out = []
        for v in (r, g_, b):
            nv = int(((mid2 + (2 * v - mid2) * float(CHROMA_FLOOR) / d) / 2.0) + 0.5)
            out.append(max(0, min(255, nv)))
        r, g_, b = out
    return (r << 16) | (g_ << 8) | b


def mixed_gas_color(tints, weights):
    """Neutral texture x blended composition colour (ModFluids.tintColorFor).

    ``weights`` is {fluid_id: permille} (or a bare list of ids -> equal weights).
    """
    base = fluid_color("unit_operations:mixed_gas")
    t = blended_tint(weights, tints)
    if t is None:
        t = 0xBEBEBE
    return tuple((base[i] * ((t >> (16 - 8 * i)) & 0xFF)) // 255 for i in range(3)) + (255,)


def fluid_color(fluid_id):
    path = fluid_id.split(":")[1]
    p = os.path.join(TEX_BLOCK, path + "_still.png")
    if not os.path.exists(p):
        return WATER_FALLBACK
    im = Image.open(p).convert("RGBA")
    px = list(im.getdata())
    vis = [q for q in px if q[3] > 0]
    if not vis:
        return WATER_FALLBACK
    n = len(vis)
    return (sum(q[0] for q in vis) // n, sum(q[1] for q in vis) // n,
            sum(q[2] for q in vis) // n, 255)


# --------------------------------------------------------------------------
# gamefacts (parsed from the pure *Balance classes)
# --------------------------------------------------------------------------
def largest_remainder(amounts):
    """Mirror of ModFluids.GasComposition.fromAmounts (largest-remainder, sum==1000)."""
    total = sum(amounts.values())
    if total <= 0:
        return {}
    out, rem = {}, {}
    for k, v in amounts.items():
        exact = v * 1000
        out[k] = exact // total
        rem[k] = exact % total
    assigned = sum(out.values())
    order = sorted(rem.items(), key=lambda kv: -kv[1])
    i = 0
    while assigned < 1000:
        out[order[i % len(order)][0]] += 1
        assigned += 1
        i += 1
    return out


class Facts(object):
    def __init__(self):
        self.geo = parse_java_ints(os.path.join(JEI_DIR, "JeiCategoryGeometry.java"))
        self.litho = parse_java_ints(os.path.join(BAL_DIR, "LithographyBalance.java"))
        self.elec = parse_java_ints(os.path.join(BAL_DIR, "ElectrolysisBalance.java"))
        gas = parse_java_ints(os.path.join(BAL_DIR, "ElectrolysisGasBalance.java"))
        # BYPRODUCT_PER_OPERATION aliases ElectrolysisBalance.ELECTROLYTE_PER_OPERATION
        # (not an int literal) -- resolve it explicitly and prove the alias exists.
        gas_src = strip_comments(read(os.path.join(BAL_DIR, "ElectrolysisGasBalance.java")))
        if "BYPRODUCT_PER_OPERATION = ElectrolysisBalance.ELECTROLYTE_PER_OPERATION" not in gas_src:
            raise RuntimeError("ElectrolysisGasBalance.BYPRODUCT_PER_OPERATION alias changed")
        gas["BYPRODUCT_PER_OPERATION"] = self.elec["ELECTROLYTE_PER_OPERATION"]
        self.gas = gas
        self.tints = parse_gas_tints()

        missing = [k for k in ("WIDTH", "HEIGHT", "ROW_STEP", "IN_X", "OUT_X", "ROW_Y",
                               "ARROW_X", "ARROW_Y", "TEXT_X", "TEXT_Y_ENERGY",
                               "TEXT_Y_DURATION", "TEXT_COLOR") if k not in self.geo]
        if missing:
            raise RuntimeError("JeiCategoryGeometry parse missed: %s" % missing)

    def row_y(self, i):
        return self.geo["ROW_Y"] + i * self.geo["ROW_STEP"]

    # ── numbers the categories print ─────────────────────────────────────
    def litho_fe(self):
        return self.litho["TICKS_PER_OPERATION"] * self.litho["FE_PER_TICK"]

    def elec_fe(self):
        return self.elec["TICKS_PER_OPERATION"] * self.elec["FE_PER_TICK"]

    def gas_anode_mb(self, hydrogen_rich):
        base = self.gas["BASE_GAS_PER_OPERATION"]
        return base // 2 if hydrogen_rich else base

    def gas_cathode_mb(self, _hydrogen_rich):
        return self.gas["BASE_GAS_PER_OPERATION"]

    def gas_mixture_mb(self, hydrogen_rich):
        return self.gas_anode_mb(hydrogen_rich) + self.gas_cathode_mb(hydrogen_rich)

    def composition(self, anode_id, cathode_id, hydrogen_rich):
        return largest_remainder({anode_id: self.gas_anode_mb(hydrogen_rich),
                                  cathode_id: self.gas_cathode_mb(hydrogen_rich)})


def load_recipes():
    out = {}
    for fn in sorted(os.listdir(RECIPE_DIR)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(RECIPE_DIR, fn), "r", encoding="utf-8") as f:
            r = json.load(f)
        r["_file"] = fn
        out.setdefault(r["type"], []).append(r)
    return out


# --------------------------------------------------------------------------
# panel rendering
# --------------------------------------------------------------------------
def draw_slot_box(d, x, y, bg):
    """`bg` is the background the implementation asked JEI for.

    "none" means the slot declared neither setter -> JEI's background stays null and
    nothing at all is drawn (RecipeSlot.draw guards on null), so we draw no frame
    either.  Drawing one here would be a preview that lies.
    """
    if bg == "none":
        return
    pad = SLOT_PAD_OUT if bg == "output" else SLOT_PAD_STD
    x0, y0 = x - pad, y - pad
    w = 16 + 2 * pad
    d.rectangle([x0, y0, x0 + w - 1, y0 + w - 1], fill=SLOT_FILL)
    d.rectangle([x0, y0, x0 + w - 1, y0 + w - 1], outline=SLOT_DARK)
    d.line([(x0 + w - 1, y0 + 1), (x0 + w - 1, y0 + w - 1)], fill=SLOT_LIGHT)
    d.line([(x0 + 1, y0 + w - 1), (x0 + w - 1, y0 + w - 1)], fill=SLOT_LIGHT)


def blit_icon(im, tex_path, x, y):
    if tex_path is None:
        return False
    ic = Image.open(tex_path).convert("RGBA").resize((16, 16), Image.NEAREST)
    im.alpha_composite(ic, (x, y))
    return True


def draw_arrow(d, x, y):
    mid = y + ARROW_H // 2
    d.rectangle([x, mid - 1, x + 13, mid + 1], fill=ARROW_INK)
    d.polygon([(x + 12, mid - 6), (x + 21, mid), (x + 12, mid + 6)], fill=ARROW_INK)


class SlotSpec(object):
    """One JEI slot: where it sits (parsed) + what it holds (from the recipe JSON)."""

    def __init__(self, role, x, y, bg, kind, name, count, tex, tint):
        self.role, self.x, self.y = role, x, y
        self.bg = bg                                  # "standard" / "output" / "none"
        self.kind, self.name, self.count = kind, name, count
        self.tex, self.tint = tex, tint


def build_panel(facts, specs, energy_fe, ticks):
    g = facts.geo
    W, H = g["WIDTH"], g["HEIGHT"]
    im = Image.new("RGBA", (W, H), PANEL_BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=PANEL_EDGE)

    for s in specs:
        draw_slot_box(d, s.x, s.y, s.bg)
    draw_arrow(d, g["ARROW_X"], g["ARROW_Y"])

    up = gm.upscale(im, SCALE)
    ud = ImageDraw.Draw(up)

    # slot contents (item textures / fluid fills), drawn on the upscaled canvas
    for s in specs:
        ox, oy = s.x * SCALE, s.y * SCALE
        if s.kind == "fluid":
            ud.rectangle([ox, oy, ox + 16 * SCALE - 1, oy + 16 * SCALE - 1], fill=s.tint)
            ud.rectangle([ox, oy, ox + 16 * SCALE - 1, oy + 16 * SCALE - 1], outline=SLOT_DARK)
        elif s.tex:
            up.alpha_composite(
                Image.open(s.tex).convert("RGBA").resize((16 * SCALE, 16 * SCALE), Image.NEAREST),
                (ox, oy))
        if s.count > 1:
            f = gm.get_font(int(7.5 * SCALE))
            tw = ud.textlength(str(s.count), font=f)
            ud.text((ox + 16 * SCALE - tw - 2, oy + 16 * SCALE - int(8 * SCALE)),
                    str(s.count), font=f, fill=(255, 255, 255, 255),
                    stroke_width=max(1, SCALE // 2), stroke_fill=(0, 0, 0, 255))

    # the two read-out lines
    f_txt = gm.get_font(int(8 * SCALE))
    ud.text((g["TEXT_X"] * SCALE, g["TEXT_Y_ENERGY"] * SCALE), energy_fe, font=f_txt,
            fill=TEXT_COLOR)
    ud.text((g["TEXT_X"] * SCALE, g["TEXT_Y_DURATION"] * SCALE), ticks, font=f_txt,
            fill=TEXT_COLOR)

    # NOTE: the composition hover content is drawn by the SHEET (outside the panel),
    # not here -- drawing it on the panel canvas would be clipped by alpha_composite
    # and the image would silently lie about what JEI shows.
    return up


def draw_slot_numbers(up, specs, font, color):
    d = ImageDraw.Draw(up)
    for i, s in enumerate(specs):
        cx, cy = s.x * SCALE + 8 * SCALE, s.y * SCALE + 8 * SCALE
        r = int(5.2 * SCALE)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
        t = str(i + 1)
        tw = d.textlength(t, font=font)
        d.text((cx - tw / 2.0, cy - r + 1), t, font=font, fill=(255, 255, 255, 255))


# --------------------------------------------------------------------------
# recipe -> SlotSpec lists  (semantics; geometry comes from the parsed source)
# --------------------------------------------------------------------------
def litho_specs(facts, lang, recipe, slots):
    reticle = recipe["reticle"]["item"]
    wafer = recipe["wafer"]["item"]
    result = recipe["result"]
    expect = [("INPUT", "IN_X", "0"), ("INPUT", "IN_X", "1"), ("OUTPUT", "OUT_X", "0")]
    if [s[:3] for s in slots] != expect:
        raise RuntimeError("litho slot layout changed: %s" % (slots,))
    return [
        SlotSpec("INPUT", facts.geo["IN_X"], facts.row_y(0), bg_for(slots, "INPUT", 0), "item",
                 item_name(lang, reticle), 1, item_texture(reticle), None),
        SlotSpec("INPUT", facts.geo["IN_X"], facts.row_y(1), bg_for(slots, "INPUT", 1), "item",
                 item_name(lang, wafer), facts.litho["WAFER_PER_OPERATION"],
                 item_texture(wafer), None),
        SlotSpec("OUTPUT", facts.geo["OUT_X"], facts.row_y(0), bg_for(slots, "OUTPUT", 0), "item",
                 item_name(lang, result), facts.litho["RESULT_PER_OPERATION"],
                 item_texture(result), None),
    ]


def refining_specs(facts, lang, recipe, slots):
    anode = recipe["anode"]["item"]
    cathode_tag = recipe["cathode"]["tag"]
    electrolyte = recipe["electrolyte"]["fluid"]
    products = [recipe["products"][k] for k in ("deposit", "spent_anode", "anode_slime")]
    expect_in = [("INPUT", "IN_X", "0"), ("INPUT", "IN_X", "1"), ("INPUT", "IN_X", "2")]
    got_in = [s[:3] for s in slots if s[0] == "INPUT"]
    got_out = [s[:3] for s in slots if s[0] == "OUTPUT"]
    if got_in != expect_in:
        raise RuntimeError("refining input layout changed: %s" % (got_in,))
    if got_out != [("OUTPUT", "OUT_X", "i")]:
        raise RuntimeError("refining output loop changed: %s" % (got_out,))

    with open(os.path.join(TAG_DIR, cathode_tag.split(":")[1] + ".json"), "r",
              encoding="utf-8") as f:
        members = json.load(f)["values"]
    out = [
        SlotSpec("INPUT", facts.geo["IN_X"], facts.row_y(0), bg_for(slots, "INPUT", 0), "item",
                 item_name(lang, anode), facts.elec["ANODE_PER_OPERATION"],
                 item_texture(anode), None),
        SlotSpec("INPUT", facts.geo["IN_X"], facts.row_y(1), bg_for(slots, "INPUT", 1), "item",
                 item_name(lang, members[0]), 1, item_texture(members[0]), None),
        SlotSpec("INPUT", facts.geo["IN_X"], facts.row_y(2), bg_for(slots, "INPUT", 2), "fluid",
                 fluid_name(lang, electrolyte), facts.elec["ELECTROLYTE_PER_OPERATION"],
                 None, fluid_color(electrolyte)),
    ]
    # the output loop's background applies to every row it expands to
    out_bg = bg_for(slots, "OUTPUT", "i")
    for i, pid in enumerate(products):
        out.append(SlotSpec("OUTPUT", facts.geo["OUT_X"], facts.row_y(i), out_bg, "item",
                            item_name(lang, pid), 1, item_texture(pid), None))
    return out


def gas_specs(facts, lang, recipe, slots):
    electrolyte = recipe["electrolyte"]["fluid"]
    anode = recipe["anode_gas"]
    cathode = recipe["cathode_gas"]
    byproduct = recipe.get("byproduct")
    hydrogen_rich = bool(recipe.get("hydrogen_rich", False))
    # The SOURCE always declares 3 slots (the byproduct one sits inside `ifPresent`,
    # so it is a source-level declaration shared by both recipes).  Gate on the
    # source-level shape; per recipe the byproduct slot may simply not be filled.
    expect = [("INPUT", "IN_X", "0"), ("OUTPUT", "OUT_X", "0"), ("OUTPUT", "OUT_X", "1")]
    if [s[:3] for s in slots] != expect:
        raise RuntimeError("gas slot layout changed: got=%s want=%s" % (slots, expect))

    mix = facts.gas_mixture_mb(hydrogen_rich)
    comp = facts.composition(anode, cathode, hydrogen_rich)
    # The callout title already says "Composition"; these are the detail rows only.
    lines = []
    for gid, permille in sorted(comp.items(), key=lambda kv: -kv[1]):
        lines.append("  %s %d mB (%d.%d%%)" % (fluid_name(lang, gid), mix * permille // 1000,
                                               permille // 10, permille % 10))
    specs = [
        SlotSpec("INPUT", facts.geo["IN_X"], facts.row_y(0), bg_for(slots, "INPUT", 0), "fluid",
                 fluid_name(lang, electrolyte), facts.elec["ELECTROLYTE_PER_OPERATION"],
                 None, fluid_color(electrolyte)),
        SlotSpec("OUTPUT", facts.geo["OUT_X"], facts.row_y(0), bg_for(slots, "OUTPUT", 0), "fluid",
                 fluid_name(lang, "unit_operations:mixed_gas"), mix, None,
                 mixed_gas_color(facts.tints, comp)),
    ]
    if byproduct:
        specs.append(SlotSpec("OUTPUT", facts.geo["OUT_X"], facts.row_y(1),
                              bg_for(slots, "OUTPUT", 1), "fluid",
                              fluid_name(lang, byproduct),
                              facts.gas["BYPRODUCT_PER_OPERATION"], None,
                              fluid_color(byproduct)))
    return specs, lines


# --------------------------------------------------------------------------
# sheets
# --------------------------------------------------------------------------
def draw_callout(d, x, y, lines, font, title):
    """The hover tooltip content JEI would show for the mixed-gas output slot."""
    all_lines = [title] + lines
    pad = int(2.6 * SCALE)
    row = int(6.6 * SCALE)
    w = max(d.textlength(t, font=font) for t in all_lines) + 2 * pad
    h = len(all_lines) * row + 2 * pad
    d.rectangle([x, y, x + w, y + h], fill=(20, 18, 26, 235), outline=(160, 160, 170, 255))
    for i, t in enumerate(all_lines):
        d.text((x + pad, y + pad + i * row), t, font=font,
               fill=(240, 240, 240, 255) if i == 0 else (220, 220, 225, 255))
    return w, h


def panel_block(sheet, d, x, y, caption, panel, specs, legend_lines, P, fonts,
                tooltip_lines=None):
    f_cap, f_leg, f_num = fonts
    d.text((x, y), caption, font=f_cap, fill=INK)
    yy = y + int(13 * SCALE)
    sheet.alpha_composite(panel, (x, yy))
    d.rectangle([x - 1, yy - 1, x + panel.width, yy + panel.height], outline=INK)
    draw_slot_numbers(panel, specs, f_num, (60, 60, 70, 255))
    if tooltip_lines:
        # callout drawn OUTSIDE the panel (drawing it inside would have been
        # silently clipped by alpha_composite -- a lying image).
        cx = x + panel.width + int(3 * SCALE)
        cy = yy + int(2 * SCALE)
        d.line([(x + panel.width - 1, yy + int(8 * SCALE)), (cx, cy + int(2 * SCALE))],
               fill=(120, 120, 130, 255))
        draw_callout(d, cx, cy, tooltip_lines, gm.get_font(int(5.0 * SCALE)),
                     P["composition"] + ":")
    ly = yy + panel.height + int(4 * SCALE)
    for line in legend_lines:
        d.text((x, ly), line, font=f_leg, fill=INK_SOFT)
        ly += int(7 * SCALE)
    return ly


def text_w(s, font):
    return ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(s, font=font)


def legend_lines_for(P, S, specs, tooltip_lines, facts):
    out = []
    for i, s in enumerate(specs):
        role = P["role_output"] if s.role == "OUTPUT" else P["role_input"]
        cnt = (" x%d" % s.count) if s.count > 1 else ""
        out.append("%d. %s  %s%s  (x=%d, y=%d, %s)" % (i + 1, role, s.name, cnt, s.x, s.y,
                                                       S["bg_" + s.bg]))
    out.append(S["arrow_legend"] + " @ x=%d, y=%d"
               % (facts.geo["ARROW_X"], facts.geo["ARROW_Y"]))
    out.append(S["text_legend"] + " @ x=%d, y=%d / %d"
               % (facts.geo["TEXT_X"], facts.geo["TEXT_Y_ENERGY"], facts.geo["TEXT_Y_DURATION"]))
    if tooltip_lines:
        out.append(S["tooltip_note"])
    return out


def build_category_sheet(facts, lang, recipes, slots, P, S, title, caption_fmt, spec_fn,
                         kind):
    f_title = gm.get_font(int(10 * SCALE))
    f_sub = gm.get_font(int(5.6 * SCALE))
    f_cap = gm.get_font(int(6.4 * SCALE))
    f_leg = gm.get_font(int(5.2 * SCALE))
    f_note = gm.get_font(int(5.0 * SCALE))
    f_num = gm.get_font(int(4.6 * SCALE))

    blocks = []
    for r in recipes:
        if kind == "gas":
            specs, tooltip_lines = spec_fn(facts, lang, r, slots)
        else:
            specs, tooltip_lines = spec_fn(facts, lang, r, slots), None
        if kind == "litho":
            energy = P["energy"] % ("%d" % facts.litho_fe())
            ticks = P["duration"] % facts.litho["TICKS_PER_OPERATION"]
            caption = caption_fmt % r["_file"].replace("lithography_exposure_", "").replace(".json", "")
        elif kind == "gas":
            energy = P["energy"] % ("%d" % facts.elec_fe())
            ticks = P["duration"] % facts.elec["TICKS_PER_OPERATION"]
            caption = caption_fmt % r["_file"].replace(".json", "")
        else:
            energy = P["energy"] % ("%d" % facts.elec_fe())
            ticks = P["duration"] % facts.elec["TICKS_PER_OPERATION"]
            caption = caption_fmt % r["_file"].replace(".json", "")
        panel = build_panel(facts, specs, energy, ticks)
        blocks.append((caption, panel, specs, tooltip_lines))

    pw = facts.geo["WIDTH"] * SCALE
    gap = int(9 * SCALE)
    top = int(30 * SCALE)
    cap_h = int(13 * SCALE)
    leg_line = int(7 * SCALE)

    # width must fit the widest thing we actually blit (title / subtitle / legends /
    # footnotes / the composition callout) -- otherwise PIL clips it silently.
    legend_lines_all = []
    for _c, _p, s, t in blocks:
        legend_lines_all += legend_lines_for(P, S, s, t, facts)
    callout_w = 0
    for _c, _p, _s, t in blocks:
        if t:
            callout_w = max(callout_w, max(text_w(x, gm.get_font(int(5.0 * SCALE)))
                                           for x in ([P["composition"] + ":"] + t))
                            + int(6 * SCALE))
    widest_text = max([text_w(x, f_title) for x in (title,)]
                      + [text_w(x, f_sub) for x in (S["subtitle"],)]
                      + [text_w(x, f_leg) for x in legend_lines_all]
                      + [text_w(x, f_note) for x in (S["source_line"], S["recipe_source_line"],
                                                     S["numbers_source_line"], S["scale_line"],
                                                     S["icon_note"], S["amount_note"])])
    W = int(max(pw + 2 * gap + (callout_w + gap if callout_w else 0), widest_text + 2 * gap))

    H = top
    for _c, p, s, t in blocks:
        H += cap_h + p.height + int(4 * SCALE) + leg_line * (len(s) + 3) + gap
    H += int(5.6 * SCALE) * 6 + gap
    sheet = Image.new("RGBA", (W, H), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    d.text((gap, int(6 * SCALE)), title, font=f_title, fill=INK)
    d.text((gap, int(18 * SCALE)), S["subtitle"], font=f_sub, fill=INK_SOFT)

    y = top
    for caption, panel, specs, tooltip_lines in blocks:
        lines = legend_lines_for(P, S, specs, tooltip_lines, facts)
        y = panel_block(sheet, d, gap, y, caption, panel, specs, lines,
                        P, (f_cap, f_leg, f_num), tooltip_lines) + gap

    y += int(2 * SCALE)
    for line in (S["source_line"], S["recipe_source_line"], S["numbers_source_line"],
                 S["scale_line"], S["icon_note"], S["amount_note"]):
        d.text((gap, y), line, font=f_note, fill=INK_SOFT)
        y += int(5.6 * SCALE)
    return sheet


def build_twin_sheet(facts, lang, refining_panel, litho_panel, P, T, S):
    f_title = gm.get_font(int(10 * SCALE))
    f_sub = gm.get_font(int(5.6 * SCALE))
    f_cap = gm.get_font(int(6.4 * SCALE))
    f_leg = gm.get_font(int(5.2 * SCALE))
    f_num = gm.get_font(int(4.6 * SCALE))

    pw, ph = refining_panel.size
    gap = int(10 * SCALE)
    top = int(34 * SCALE)
    tbl = int(7.5 * SCALE)
    rows = ["WIDTH", "HEIGHT", "ROW_STEP", "IN_X", "OUT_X", "ROW_Y",
            "ARROW_X", "ARROW_Y", "TEXT_X", "TEXT_Y_ENERGY", "TEXT_Y_DURATION", "TEXT_COLOR"]
    H = top + ph + gap + int(12 * SCALE) * (len(rows) + 6) + gap
    wide = max([text_w(x, f_title) for x in (S["twin_title"],)]
               + [text_w(x, f_sub) for x in (S["subtitle"],)]
               + [text_w(x, f_leg) for x in (T["note"], S["source_line"],
                                             S["numbers_source_line"], S["icon_note"])])
    W = int(max(pw * 2 + gap * 3, wide + gap * 3))
    sheet = Image.new("RGBA", (W, H), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    d.text((gap, int(6 * SCALE)), S["twin_title"], font=f_title, fill=INK)
    d.text((gap, int(18 * SCALE)), S["subtitle"], font=f_sub, fill=INK_SOFT)

    for i, (cap, panel) in enumerate(((T["left"], refining_panel), (T["right"], litho_panel))):
        x = gap + i * (pw + gap)
        d.text((x, top - int(9 * SCALE)), cap, font=f_cap, fill=INK)
        sheet.alpha_composite(panel, (x, top))
        d.rectangle([x - 1, top - 1, x + panel.width, top + panel.height], outline=INK)
        # geometry guides, drawn from the parsed constants
        gd = ImageDraw.Draw(sheet)
        for cx, col in ((facts.geo["IN_X"], GUIDE_A), (facts.geo["OUT_X"], GUIDE_B)):
            gx = x + cx * SCALE
            gd.line([(gx, top), (gx, top + ph)], fill=col)
        ay = top + facts.geo["ARROW_Y"] * SCALE
        gd.rectangle([x + facts.geo["ARROW_X"] * SCALE, ay,
                      x + (facts.geo["ARROW_X"] + ARROW_W) * SCALE - 1,
                      ay + ARROW_H * SCALE - 1], outline=(240, 150, 20, 255))
        for ty in (facts.geo["TEXT_Y_ENERGY"], facts.geo["TEXT_Y_DURATION"]):
            gd.line([(x + facts.geo["TEXT_X"] * SCALE, top + ty * SCALE),
                     (x + pw - 1, top + ty * SCALE)], fill=(20, 150, 90, 255))

    col1 = max(text_w(k, f_leg) for k in rows) + int(3 * SCALE)
    col2 = max(text_w(("0x%08X" % v) if k == "TEXT_COLOR" else str(v), f_leg)
               for k, v in ((k, facts.geo[k]) for k in rows)) + int(3 * SCALE)
    y = top + ph + gap
    d.text((gap, y), T["table_head"], font=f_cap, fill=INK)
    d.text((gap + col1, y), T["table_val"], font=f_cap, fill=INK)
    d.text((gap + col1 + col2, y), T["table_src"], font=f_cap, fill=INK)
    y += int(9 * SCALE)
    for k in rows:
        v = facts.geo[k]
        d.text((gap, y), k, font=f_leg, fill=INK)
        d.text((gap + col1, y),
               ("0x%08X" % v) if k == "TEXT_COLOR" else str(v), font=f_leg, fill=INK)
        d.text((gap + col1 + col2, y), T["same"], font=f_leg, fill=GUIDE_B)
        y += tbl
    y += int(3 * SCALE)
    d.text((gap, y), T["guide"], font=f_leg, fill=INK_SOFT)
    y += tbl
    d.text((gap, y), T["note"], font=f_leg, fill=INK_SOFT)
    y += tbl * 2
    for line in (S["source_line"], S["numbers_source_line"], S["icon_note"]):
        d.text((gap, y), line, font=f_leg, fill=INK_SOFT)
        y += int(6 * SCALE)
    return sheet


# --------------------------------------------------------------------------
# glyph gate
# --------------------------------------------------------------------------
def glyph_gate(font, strings):
    def probe(ch):
        img = Image.new("L", (40, 40), 0)
        ImageDraw.Draw(img).text((0, 0), ch, font=font, fill=255)
        return img.tobytes()

    notdef = probe("￿")
    missing = []
    for s in strings:
        for ch in s:
            if ch in " 　":
                continue
            if probe(ch) == notdef:
                missing.append(ch)
    if missing:
        raise RuntimeError("missing glyphs (would be drawn as boxes): %s" % sorted(set(missing)))


def main():
    facts = Facts()
    with open(LANG_ZH, "r", encoding="utf-8") as f:
        lang = json.load(f)
    with open(TEXTS, "r", encoding="utf-8") as f:
        texts = json.load(f)
    VANILLA.update(texts.get("vanilla_names", {}))
    P = texts["panel"]
    S = texts["sheet"]
    T = texts["twin"]

    recipes = load_recipes()
    types = {t: len(v) for t, v in recipes.items()}
    print("=== recipe types in data/unit_operations/recipe ===")
    for t in sorted(types):
        print("  %-45s %d" % (t, types[t]))

    litho_slots = parse_slots(os.path.join(JEI_DIR, "LithographyExposureCategory.java"))
    gas_slots = parse_slots(os.path.join(JEI_DIR, "ElectrolysisGasCategory.java"))
    refining_slots = parse_slots(os.path.join(JEI_DIR, "ElectrolysisRefiningCategory.java"))
    print("slots litho=%s gas=%s refining=%s" % (litho_slots, gas_slots, refining_slots))
    if not litho_slots or not gas_slots or not refining_slots:
        raise RuntimeError("slot parse came back empty (category source style changed?)")

    litho_recipes = sorted(recipes["unit_operations:lithography_exposure"],
                           key=lambda r: int(re.search(r"(\d+)um", r["_file"]).group(1)),
                           reverse=True)
    gas_recipes = sorted(recipes["unit_operations:electrolysis_gas"], key=lambda r: r["_file"])
    ref_recipes = recipes["unit_operations:electrolysis_refining"]

    # cross-check the composition mirror against the javadoc-stated ratios
    comp_alkali = facts.composition("unit_operations:chlorine", "unit_operations:hydrogen", False)
    comp_water = facts.composition("unit_operations:oxygen", "unit_operations:hydrogen", True)
    assert comp_alkali == {"unit_operations:chlorine": 500, "unit_operations:hydrogen": 500}, comp_alkali
    assert comp_water == {"unit_operations:oxygen": 333, "unit_operations:hydrogen": 667}, comp_water
    print("composition mirror OK: alkali=%s water=%s" % (comp_alkali, comp_water))

    sheets = {}
    sheets["JEI预览_光刻曝光_四档_普通槽底_x3.png"] = build_category_sheet(
        facts, lang, litho_recipes, litho_slots, P, S,
        S["litho_title"], P["caption_litho"], litho_specs, "litho")
    sheets["JEI预览_电解产气_氯碱与电解水_普通槽底_x3.png"] = build_category_sheet(
        facts, lang, gas_recipes, gas_slots, P, S,
        S["gas_title"], P["caption_gas"], gas_specs, "gas")
    sheets["JEI预览_电解精炼_现状_普通槽底_x3.png"] = build_category_sheet(
        facts, lang, ref_recipes, refining_slots, P, S,
        S["refining_title"], P["caption_refining"], refining_specs, "refining")

    # twin / same-family sheet
    ref_specs = refining_specs(facts, lang, ref_recipes[0], refining_slots)
    ref_panel = build_panel(facts, ref_specs, P["energy"] % facts.elec_fe(),
                            P["duration"] % facts.elec["TICKS_PER_OPERATION"])
    litho_specs0 = litho_specs(facts, lang, litho_recipes[0], litho_slots)
    litho_panel = build_panel(facts, litho_specs0, P["energy"] % facts.litho_fe(),
                              P["duration"] % facts.litho["TICKS_PER_OPERATION"])
    sheets["JEI预览_对照_电解池与光刻_同族_普通槽底_x3.png"] = build_twin_sheet(
        facts, lang, ref_panel, litho_panel, P, T, S)

    # glyph gate over every string that gets blitted
    all_strings = []
    for name, im in sheets.items():
        all_strings.append(name)
    for s in (S["subtitle"], S["litho_title"], S["gas_title"], S["refining_title"],
              S["twin_title"], S["source_line"], S["recipe_source_line"],
              S["numbers_source_line"], S["scale_line"], S["icon_note"]):
        all_strings.append(s)
    for k, v in P.items():
        all_strings.append(str(v))
    for k, v in T.items():
        all_strings.append(str(v))
    glyph_gate(gm.get_font(int(10 * SCALE)), all_strings)

    os.makedirs(OUT, exist_ok=True)
    print("=== writing previews ===")
    for name, im in sheets.items():
        p = os.path.join(OUT, name)
        im.convert("RGB").save(p)
        print("  %s  (%dx%d)" % (p, im.width, im.height))


if __name__ == "__main__":
    main()
