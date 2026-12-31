# -*- coding: utf-8 -*-
"""
工具/check_gas_smart_pipe_filter.py -- offline judge for the GAS SMART PIPE
(unit_operations:gas_smart_pipe, phase 2 of the gas-network v2 reset, 2026-12-27).

WHAT IT JUDGES
  A  filter table      pure class GasSmartPipeFilter: zero MC/NeoForge/Create import;
                       slot table = index 0 none + 1..18 pure gases (GasSpeciesRegistry
                       order) = 19 entries (v2.1: the mixed_gas slot is GONE -- no
                       MIXED_INDEX / MIXED_NAME_KEY / MIXED_CHIP_COLOR / isMixed);
                       exact 18-species order; no second hard-coded species list;
                       pure class GasChoiceGrid (grid geometry / paging / search):
                       zero MC import, 176x194 base, 4x5=20 per page, pager row 14px.
  B  lang keys         zh_cn / en_us both carry block/item/tooltip/gui keys + all 19
                       fluid display-name keys (fluid_type.unit_operations.*, incl.
                       mixed_gas for tank/remainder display) + 18 pure fluid_short
                       formula keys (NO fluid_short...mixed_gas) + the slot-0 "none"
                       short name + search/empty/hint_paged/colon + fluid_choice
                       hint_paged + manual.mechanics.gas.l8; key counts match.
  C  textures          2026-12-30 Create smart_fluid_pipe recolour: the 4
                       smart-pipe textures are recoloured Create PNGs, not
                       hand-drawn tiles.  gas_smart_pipe / _window / _trim .png
                       are 16x16 RGBA (from smart_pipe_1/3/2.png) and
                       gas_smart_pipe_arm.png is the 32x32 pipes atlas; binary
                       alpha (Create transparent silhouette kept), opaque RGB
                       only from the gas porcelain/brass palette, no pure black,
                       brightest channel <= 238; arm is byte-equal to
                       gas_pipe_pipes.png (same recolour of create:block/pipes);
                       none is a copy of the gas pipe atlases (gas_pipe_pipes_connected / gas_parts).
  D  block model       models/block/gas_smart_pipe.json: textures "0".."3" point to the
                       four smart-pipe textures, particle = gas_smart_pipe; every
                       element 1..6 faces, from <= to (raw coords inside 0..16); every
                       uv in 0..16; every face uses a declared #0..#3; no two unrotated
                       elements share a same-normal coplanar overlapping face (z-fight;
                       rotated elements are skipped like check_model_solid does).
  E  blockstate        multipart 47 selectors (2026-12-30 opening fix): 1 core,
                       26 hub parking selectors (gas_smart_pipe_hub rotated x/y so
                       the 45-degree hood parks on a face with no arm; iso_x adds
                       +90 to y; all-6-arm cross keeps hood on top), 6 <dir>=true
                       arms, 6 cap_dir arm+rim pairs, 2 isolated (all-false iso_x
                       false Z / true y=90 X); no variants, no "" catch-all; every
                       one of the 140 reachable states matches exactly one hub
                       selector with the expected (x, y) parking rotation.
  F  item / data       item model parent = block/gas_smart_pipe; loot table drops itself;
                       pickaxe tag contains it; craft_gas_smart_pipe is mechanical_crafting
                       producing it from retained items only (no retired gas_port/drain/
                       separator/bottle_block).
  G  wiring / isolation
                       ModGasSmartPipe registers literal ids (block / BE / item) and
                       registers NO capability (no GAS_HANDLER, no FluidHandler.BLOCK);
                       UnitOperations registers it; ModMenus + ClientSetup + creative tab;
                       interaction hook yields to the wrench BEFORE opening the menu;
                       GasSmartPipeBlock extends GasPipeBlock (inherits the six-arm +
                       CAP_DIR + CAP_* + ISO_X state machine, rotate/mirror, placement and
                       updateShape) and keeps its own filter/codec/shape/ticker/wrench
                       anchors; BE implements GasTransportState.Holder and ticks
                       transport; propagateChangedPipe anchors on place/remove/wrench/filter;
                       GasConnection.isGasPipe recognises GasTransportBlock; menu uses
                       vanilla DataSlot + clickMenuButton -> BE.setFilterGas; screen is
                       GasSmartPipeFilterGridScreen extends AbstractContainerScreen (old
                       GasSmartPipeFilterScreen.java deleted), geometry/paging from
                       GasChoiceGrid, commit via handleInventoryButtonClick, selection read
                       from menu.selectedIndex(); GasTransportBlock owner overload +
                       GasTransportState passes owner; no Create fluid classes in
                       block/BE/interaction.

INJECTION SELF-PROOF: --selftest / --inject-all mutates a COPY of each input and requires
the predicate to go RED. A check that cannot be made red is not a check.

NO CHINESE LITERALS IN OUTPUT (Windows GBK console trap) -- messages are ASCII.

usage:  python 工具/check_gas_smart_pipe_filter.py [--selftest]
exit:   0 all green | 1 at least one RED | 2 fail-closed
"""

import hashlib
import json
import os
import re
import struct
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                              # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def J(*p):
    return os.path.join(ROOT, *p)


PKG = J("src", "main", "java", "com", "rog", "unit_operations")
ASSETS = J("src", "main", "resources", "assets", "unit_operations")
DATA = J("src", "main", "resources", "data", "unit_operations")
FILTER_JAVA = J(PKG, "gas", "network", "GasSmartPipeFilter.java")
SPECIES_JAVA = J(PKG, "gas", "thermo", "GasSpeciesRegistry.java")
SHAPES_JAVA = J(PKG, "block", "GasSmartPipeShapes.java")
BLOCK_JAVA = J(PKG, "block", "GasSmartPipeBlock.java")
GAS_PIPE_JAVA = J(PKG, "block", "GasPipeBlock.java")
BE_JAVA = J(PKG, "blockentity", "GasSmartPipeBlockEntity.java")
TB_JAVA = J(PKG, "gas", "network", "GasTransportBlock.java")
TS_JAVA = J(PKG, "gas", "network", "GasTransportState.java")
PROP_JAVA = J(PKG, "gas", "network", "GasPropagator.java")
CONN_JAVA = J(PKG, "block", "GasConnection.java")
MOD_JAVA = J(PKG, "bootstrap", "ModGasSmartPipe.java")
INTER_JAVA = J(PKG, "bootstrap", "GasSmartPipeInteraction.java")
MENU_JAVA = J(PKG, "menu", "GasSmartPipeFilterMenu.java")
SCREEN_JAVA = J(PKG, "client", "GasSmartPipeFilterGridScreen.java")
OLD_SCREEN_JAVA = J(PKG, "client", "GasSmartPipeFilterScreen.java")
GRID_JAVA = J(PKG, "client", "widget", "GasChoiceGrid.java")
MENUS_JAVA = J(PKG, "menu", "ModMenus.java")
CLIENT_JAVA = J(PKG, "client", "ClientSetup.java")
MAIN_JAVA = J(PKG, "UnitOperations.java")
TABS_JAVA = J(PKG, "bootstrap", "ModCreativeTabs.java")
LANG_ZH = J(ASSETS, "lang", "zh_cn.json")
LANG_EN = J(ASSETS, "lang", "en_us.json")
TEX = J(ASSETS, "textures", "block", "gas_smart_pipe.png")
SMART_TEX_VARS = {
    "0": "unit_operations:block/gas_smart_pipe",
    "1": "unit_operations:block/gas_smart_pipe_window",
    "2": "unit_operations:block/gas_smart_pipe_arm",
    "3": "unit_operations:block/gas_smart_pipe_trim",
}
TEX_FILES = [
    J(ASSETS, "textures", "block", "gas_smart_pipe.png"),
    J(ASSETS, "textures", "block", "gas_smart_pipe_window.png"),
    J(ASSETS, "textures", "block", "gas_smart_pipe_arm.png"),
    J(ASSETS, "textures", "block", "gas_smart_pipe_trim.png"),
]
# 2026-12-30 Create smart_fluid_pipe recolour: smart_pipe_1/3/2 are 16x16,
# the pipes atlas used by arms/rims/isolated walls is 32x32.
SMART_TEX_EXPECT = {
    "gas_smart_pipe.png": (16, 16),
    "gas_smart_pipe_window.png": (16, 16),
    "gas_smart_pipe_trim.png": (16, 16),
    "gas_smart_pipe_arm.png": (32, 32),
}
# Every opaque RGB must be one of these gas-family colours (warm porcelain
# body ramp + brass accent ramp, see gen_gas_smart_pipe.py).
SMART_PALETTE = frozenset([
    # porcelain / charcoal ramp (same as gen_gas_pipe_mp.COLOR_MAP targets)
    (38, 35, 31), (58, 54, 49), (74, 69, 62), (107, 102, 91),
    (124, 119, 104), (146, 140, 126), (168, 162, 146), (190, 184, 168),
    (208, 202, 184), (216, 210, 194), (230, 225, 211), (242, 238, 227),
    # brass accent ramp around #c9a24a
    (150, 120, 54), (170, 138, 62), (196, 160, 78), (212, 176, 92),
    (224, 192, 116), (234, 206, 136), (238, 214, 150),
])
# 2026-12-30 沉睡资产清理：旧 gas_pipe_C.png 已删 ⇒ 以现行旧气管图集（连通态）作对照
OLD_TEX_PIPE = J(ASSETS, "textures", "block", "gas_pipe_pipes_connected.png")
OLD_TEX_PARTS = J(ASSETS, "textures", "block", "gas_parts.png")
GAS_PIPE_PIPES_TEX = J(ASSETS, "textures", "block", "gas_pipe_pipes.png")
ARM_TEX = J(ASSETS, "textures", "block", "gas_smart_pipe_arm.png")
MODEL = J(ASSETS, "models", "block", "gas_smart_pipe.json")
ITEM_MODEL = J(ASSETS, "models", "item", "gas_smart_pipe.json")
BLOCKSTATE = J(ASSETS, "blockstates", "gas_smart_pipe.json")
LOOT = J(DATA, "loot_table", "blocks", "gas_smart_pipe.json")
RECIPE = J(DATA, "recipe", "craft_gas_smart_pipe.json")
PICKAXE = J("src", "main", "resources", "data", "minecraft", "tags", "block",
            "mineable", "pickaxe.json")

PURE_ORDER = [
    "unit_operations:chlorine",
    "unit_operations:hydrogen",
    "unit_operations:oxygen",
    "unit_operations:nitrogen",
    "unit_operations:argon",
    "unit_operations:carbon_dioxide",
    "unit_operations:sulfur_dioxide",
    "unit_operations:sulfur_trioxide",
    "unit_operations:ammonia",
    "unit_operations:carbon_monoxide",
    "unit_operations:steam",
    "unit_operations:nitric_oxide",
    "unit_operations:nitrogen_dioxide",
    "unit_operations:hydrogen_chloride",
    "unit_operations:trichlorosilane",
    "unit_operations:silane",
    "unit_operations:ozone",
    "unit_operations:hydrogen_sulfide",
]
MIXED = "unit_operations:mixed_gas"
OPTION_COUNT = 1 + len(PURE_ORDER)   # 19 entries, indices 0..18 (v2.1: no mixed slot)
SHORT_FORMULAS = {
    "unit_operations:chlorine": "Cl2",
    "unit_operations:hydrogen": "H2",
    "unit_operations:oxygen": "O2",
    "unit_operations:nitrogen": "N2",
    "unit_operations:argon": "Ar",
    "unit_operations:carbon_dioxide": "CO2",
    "unit_operations:sulfur_dioxide": "SO2",
    "unit_operations:sulfur_trioxide": "SO3",
    "unit_operations:ammonia": "NH3",
    "unit_operations:carbon_monoxide": "CO",
    "unit_operations:steam": "H2O",
    "unit_operations:nitric_oxide": "NO",
    "unit_operations:nitrogen_dioxide": "NO2",
    "unit_operations:hydrogen_chloride": "HCl",
    "unit_operations:trichlorosilane": "SiHCl3",
    "unit_operations:silane": "SiH4",
    "unit_operations:ozone": "O3",
    "unit_operations:hydrogen_sulfide": "H2S",
}

LANG_KEYS = [
    "block.unit_operations.gas_smart_pipe",
    "item.unit_operations.gas_smart_pipe",
    "tooltip.unit_operations.gas_smart_pipe.title",
    "tooltip.unit_operations.gas_smart_pipe.filter",
    "tooltip.unit_operations.gas_smart_pipe.filter.none",
    "tooltip.unit_operations.gas_smart_pipe.flow",
    "tooltip.unit_operations.gas_smart_pipe.flow.none",
    "gui.unit_operations.gas_smart_pipe_filter.title",
    "gui.unit_operations.gas_smart_pipe_filter.label",
    "gui.unit_operations.gas_smart_pipe_filter.current",
    "gui.unit_operations.gas_smart_pipe_filter.hint",
    "gui.unit_operations.gas_smart_pipe_filter.hint_paged",
    "gui.unit_operations.gas_smart_pipe_filter.close",
    "gui.unit_operations.gas_smart_pipe_filter.none",
    "gui.unit_operations.gas_smart_pipe_filter.search",
    "gui.unit_operations.gas_smart_pipe_filter.empty",
    "gui.unit_operations.gas_smart_pipe_filter.colon",
    "gui.unit_operations.fluid_choice.hint_paged",
    "manual.mechanics.gas.l8",
]
NONE_NAME_KEY = "gui.unit_operations.gas_smart_pipe_filter.none"

FACES = ("north", "east", "south", "west", "up", "down")


class FailClosed(Exception):
    pass


def read(path, overrides=None, key=None):
    if overrides and key in overrides:
        return overrides[key]
    if not os.path.isfile(path):
        raise FailClosed("missing file: %s" % path)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_java_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def png_size_bytes(data):
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


# ---------------------------------------------------------------------------
# A. filter table
# ---------------------------------------------------------------------------
def species_order(src):
    body = strip_java_comments(src)
    m = re.search(r"SPECIES\s*=\s*List\.of\((.*?)\)\s*;", body, re.S)
    if not m:
        raise FailClosed("cannot parse GasSpeciesRegistry.SPECIES")
    return re.findall(r"\b([A-Z][A-Z0-9_]+)\b", m.group(1))


def species_ids(src):
    body = strip_java_comments(src)
    out = {}
    for m in re.finditer(r'GasSpecies\s+([A-Z][A-Z0-9_]*)\s*=\s*new\s+GasSpecies\(\s*'
                         r'"([^"]+)"', body):
        out[m.group(1)] = m.group(2)
    return out


def check_filter(srcs):
    f = strip_java_comments(srcs["filter"])
    s = srcs["species"]
    ids = species_ids(s)
    order = species_order(s)
    problems = []
    for bad in ("net.minecraft", "net.neoforged", "com.simibubi", "net.createmod"):
        if bad in f:
            problems.append("pure filter imports %s" % bad)
    listed = [ids.get(name) for name in order]
    if len(listed) != 18:
        problems.append("species count %d != 18" % len(listed))
    if listed != PURE_ORDER:
        problems.append("species order differs from the fixed 18-pure order")
    if 'MIXED_GAS_ID = GasSpeciesRegistry.MIXED_GAS_ID' not in f:
        problems.append("mixed gas id is not taken from GasSpeciesRegistry")
    if 'COUNT = GasSpeciesRegistry.COUNT + 1' not in f:
        problems.append("COUNT is not GasSpeciesRegistry.COUNT + 1 (1 none + 18 pure = 19; v2.1 no mixed slot)")
    for gone in ("MIXED_INDEX", "MIXED_NAME_KEY", "MIXED_CHIP_COLOR", "isMixed("):
        if gone in f:
            problems.append("removed mixed-slot symbol still present: %s" % gone)
    if "out.add(MIXED_GAS_ID)" in f:
        problems.append("buildIds still appends mixed_gas as an option")
    if "GasSpeciesRegistry.byIndex(i).id()" not in f:
        problems.append("slot table does not derive from GasSpeciesRegistry (second ledger?)")
    if re.search(r'"(unit_operations:)?(chlorine|hydrogen|oxygen|nitrogen)"', f):
        problems.append("pure filter hard-codes species ids (second ledger)")
    if "public static boolean matches(String filterGas, String fluidId)" not in f:
        problems.append("matches(String,String) missing")
    if "filterGas.equals(fluidId)" not in f or "MIXED_GAS_ID.equals(fluidId)" in f:
        problems.append("exact-id matching rule missing / mixed branch still present")
    if OPTION_COUNT != 19:
        problems.append("internal option count broken")
    # Pure grid class GasChoiceGrid (zero MC import; geometry/paging/search)
    gr = strip_java_comments(srcs["grid"])
    for bad in ("net.minecraft", "net.neoforged", "com.simibubi", "net.createmod"):
        if bad in gr:
            problems.append("pure grid imports %s" % bad)
    for needle in ("PANEL_W = 176", "PANEL_H = 194", "CAPACITY = COLS * ROWS",
                   "COLS = 4", "ROWS = 5", "TILE_W = 34", "TILE_H = 18",
                   "PAGER_ROW_H = 14", "PAGER_H = 12",
                   "public static int pageCount(int total)",
                   "public static int clampPage(int page, int total)",
                   "public static boolean pagerVisible(int total)",
                   "public static int panelH(int baseH, int total)",
                   "public static int[] pagerPrevRect(int baseH)",
                   "public static int[] pagerNextRect(int baseH)",
                   "public static int pagerArrowAt(double mx, double my, int baseH)",
                   "public static int[] tileRect(int pos)",
                   "public static int tileAt(double mx, double my)",
                   "public static int pageOf(int index)",
                   "public static int pageOnPage(int filteredSize, int page)",
                   "public static int globalIndex(int page, int pos)",
                   "public static boolean matches(String query, List<String> fields)",
                   "public static List<Integer> filter(String query, int count,"):
        if needle not in gr:
            problems.append("GasChoiceGrid missing %r" % needle)
    if re.search(r'\bCAPACITY\s*==\s*count\b', gr):
        problems.append("GasChoiceGrid still ties CAPACITY to count()")
    return (not problems), "; ".join(problems) or (
        "19 slots (0 none + 18 pure in registry order; v2.1 no mixed_gas slot); "
        "GasSmartPipeFilter + GasChoiceGrid zero MC import; grid 4x5=20/page + paging")


# ---------------------------------------------------------------------------
# B. lang keys
# ---------------------------------------------------------------------------
def check_lang(srcs):
    zh = json.loads(srcs["zh"])
    en = json.loads(srcs["en"])
    problems = []
    for k in LANG_KEYS:
        if not isinstance(zh.get(k), str) or not zh[k].strip():
            problems.append("zh missing %s" % k)
        if not isinstance(en.get(k), str) or not en[k].strip():
            problems.append("en missing %s" % k)
    for i, gid in enumerate(PURE_ORDER + [MIXED]):
        key = "fluid_type." + gid.replace(":", ".")
        if not isinstance(zh.get(key), str) or not zh[key].strip():
            problems.append("zh missing display key #%d %s" % (i + 1, key))
        if not isinstance(en.get(key), str) or not en[key].strip():
            problems.append("en missing display key #%d %s" % (i + 1, key))
    for i, gid in enumerate(PURE_ORDER):
        key = "gui.unit_operations.fluid_short." + gid.replace(":", ".")
        want = SHORT_FORMULAS[gid]
        if zh.get(key) != want:
            problems.append("zh fluid_short #%d %s = %r (want %r)" % (i + 1, key, zh.get(key), want))
        if en.get(key) != want:
            problems.append("en fluid_short #%d %s = %r (want %r)" % (i + 1, key, en.get(key), want))
    mixed_short = "gui.unit_operations.fluid_short.unit_operations.mixed_gas"
    if mixed_short in zh or mixed_short in en:
        problems.append("fluid_short...mixed_gas must NOT exist (v2.1 removed mixed slot)")
    if "tooltip.unit_operations.gas_smart_pipe.filter.mixed" in zh \
            or "tooltip.unit_operations.gas_smart_pipe.filter.mixed" in en:
        problems.append("tooltip...filter.mixed key should be gone (no mixed slot)")
    if len(zh) != len(en):
        problems.append("zh/en key counts differ: %d vs %d" % (len(zh), len(en)))
    payload = sum(len(zh.get(k, "")) + len(en.get(k, "")) for k in LANG_KEYS)
    if payload <= 0:
        problems.append("empty lang payload")
    return (not problems), "; ".join(problems) or (
        "zh/en paired: %d smart-pipe/grid keys + 19 fluid display keys + 18 fluid_short formulas "
        "(keys=%d/%d)" % (len(LANG_KEYS), len(zh), len(en)))


# ---------------------------------------------------------------------------
# C. texture
# ---------------------------------------------------------------------------
def _audit_tex_bytes(data, label, problems):
    want = SMART_TEX_EXPECT.get(label)
    size = png_size_bytes(data)
    if size != want:
        problems.append("%s png size %r != %r" % (label, size, want))
        return
    try:
        import warnings
        warnings.filterwarnings("ignore", category=DeprecationWarning)
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        px = im.load()
        opaque = 0
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a not in (0, 255):
                    problems.append("%s has semi-transparent pixel at (%d,%d)"
                                    % (label, x, y))
                    return
                if a == 0:
                    continue
                opaque += 1
                rgb = (r, g, b)
                if rgb == (0, 0, 0):
                    problems.append("%s contains pure black" % label)
                    return
                if rgb not in SMART_PALETTE:
                    problems.append("%s colour %r not in gas palette" % (label, rgb))
                    return
                if max(r, g, b) > 238:
                    problems.append("%s brightest channel %d > 238"
                                    % (label, max(r, g, b)))
                    return
        if opaque == 0:
            problems.append("%s has no opaque pixels" % label)
        if opaque == im.width * im.height:
            problems.append("%s lost Create's transparent silhouette" % label)
    except ImportError:
        if len(set(data)) < 64:
            problems.append("%s binary looks flat / not pixel art" % label)


def check_texture(srcs, bin_overrides=None):
    problems = []
    for path in TEX_FILES:
        label = os.path.basename(path)
        tex = (bin_overrides or {}).get(label)
        if tex is None:
            if not os.path.isfile(path):
                raise FailClosed("missing texture %s" % path)
            with open(path, "rb") as f:
                tex = f.read()
        _audit_tex_bytes(tex, label, problems)
        for old in (OLD_TEX_PIPE, OLD_TEX_PARTS):
            if os.path.isfile(old):
                with open(old, "rb") as f:
                    if f.read() == tex:
                        problems.append("%s is a byte copy of %s"
                                        % (label, os.path.basename(old)))
    arm = (bin_overrides or {}).get("gas_smart_pipe_arm.png")
    if arm is None and os.path.isfile(ARM_TEX):
        with open(ARM_TEX, "rb") as f:
            arm = f.read()
    if arm is not None and os.path.isfile(GAS_PIPE_PIPES_TEX):
        with open(GAS_PIPE_PIPES_TEX, "rb") as f:
            if f.read() != arm:
                problems.append("gas_smart_pipe_arm.png is not byte-equal to "
                                "gas_pipe_pipes.png (must be the same pipes recolour)")
    return (not problems), "; ".join(problems) or (
        "4 Create-recoloured smart-pipe textures: 3x 16x16 smart tiles + 32x32 "
        "pipes atlas (== gas_pipe_pipes), palette-only opaque RGB, maxch<=238, "
        "alpha silhouette kept, distinct from old gas pipe textures")


# ---------------------------------------------------------------------------
# D. block model
# ---------------------------------------------------------------------------
def same_normal_coplanar(elements):
    # rotated elements are baked in a rotated frame -> raw AABB coplanarity is
    # meaningless (same ruling as check_model_solid: skip + note).
    elements = [e for e in elements if not e.get("rotation")]

    def axis_of(face):
        return {"west": (0, -1), "east": (0, 1), "down": (1, -1),
                "up": (1, 1), "north": (2, -1), "south": (2, 1)}[face]

    hits = []
    for i in range(len(elements)):
        for j in range(i + 1, len(elements)):
            a, b = elements[i], elements[j]
            for face, (ax, sign) in ((k, axis_of(k)) for k in FACES):
                if face not in a.get("faces", {}) or face not in b.get("faces", {}):
                    continue
                af = a["faces"][face].get("cullface")
                bf = b["faces"][face].get("cullface")
                if af != bf:
                    continue
                plane_a = a["to"][ax] if sign > 0 else a["from"][ax]
                plane_b = b["to"][ax] if sign > 0 else b["from"][ax]
                if abs(plane_a - plane_b) > 1e-6:
                    continue
                others = [k for k in range(3) if k != ax]
                overlap = 1.0
                for k in others:
                    lo = max(a["from"][k], b["from"][k])
                    hi = min(a["to"][k], b["to"][k])
                    overlap *= max(0.0, hi - lo)
                if overlap > 1e-6:
                    hits.append("%s/%s@%.2f" % (a.get("name"), b.get("name"), plane_a))
    return hits


def check_model(srcs):
    try:
        d = json.loads(srcs["model"])
    except Exception as exc:                                   # noqa: BLE001
        return False, "model json unparseable: %s" % exc
    problems = []
    tex = d.get("textures") or {}
    for k, ref in sorted(SMART_TEX_VARS.items()):
        if tex.get(k) != ref:
            problems.append("texture #%s does not reference %s" % (k, ref))
    if tex.get("particle") != "unit_operations:block/gas_smart_pipe":
        problems.append("particle texture does not reference gas_smart_pipe")
    used = set()
    els = d.get("elements") or []
    if len(els) < 2:
        problems.append("too few elements (%d)" % len(els))
    for i, e in enumerate(els):
        name = e.get("name", "#%d" % i)
        frm, to = e.get("from"), e.get("to")
        if not (isinstance(frm, list) and isinstance(to, list)
                and len(frm) == 3 and len(to) == 3):
            problems.append("%s bad from/to" % name)
            continue
        if any(frm[k] > to[k] for k in range(3)):
            problems.append("%s from > to" % name)
        if any(v < 0 or v > 16 for v in frm + to):
            problems.append("%s coords outside 0..16" % name)
        faces = e.get("faces") or {}
        if not (1 <= len(faces) <= 6):
            problems.append("%s has %d faces (need 1..6)" % (name, len(faces)))
        for fname, face in faces.items():
            if fname not in FACES:
                problems.append("%s invalid face %s" % (name, fname))
            tref = face.get("texture")
            if not (isinstance(tref, str) and len(tref) == 2 and tref[0] == "#"
                    and tref[1] in SMART_TEX_VARS
                    and tex.get(tref[1]) == SMART_TEX_VARS[tref[1]]):
                problems.append("%s.%s texture %r is not one of the declared "
                                "smart-pipe #0..#3" % (name, fname, tref))
            else:
                used.add(tref)
            uv = face.get("uv")
            if not isinstance(uv, list) or len(uv) != 4:
                problems.append("%s.%s uv malformed" % (name, fname))
            elif any(v < 0 or v > 16 for v in uv):
                problems.append("%s.%s uv outside 0..16: %r" % (name, fname, uv))
    missing = sorted(set("#" + k for k in SMART_TEX_VARS) - used)
    if missing:
        problems.append("declared textures never used by any face: %s" % ", ".join(missing))
    rot = sum(1 for e in els if e.get("rotation"))
    z = same_normal_coplanar(els)
    if z:
        problems.append("z-fighting: " + ", ".join(z))
    return (not problems), "; ".join(problems) or (
        "%d elements (%d rotated), faces 1..6, uv in 0..16, textures #0..#3 = "
        "gas_smart_pipe* , no coplanar z-fight" % (len(els), rot))


# ---------------------------------------------------------------------------
# E. blockstate
# ---------------------------------------------------------------------------
def check_blockstate(srcs):
    try:
        d = json.loads(srcs["blockstate"])
    except Exception as exc:                                   # noqa: BLE001
        return False, "blockstate json unparseable: %s" % exc
    problems = []
    if "variants" in d:
        problems.append("unexpected variants (must be multipart)")
    mp = d.get("multipart")
    if not isinstance(mp, list) or not mp:
        return False, "multipart missing/empty"
    if len(mp) != 47:
        problems.append("multipart entry count %d != 47 (1 core + 26 hub"
                        " + 6 arm + 6 cap_dir arm + 6 cap_dir rim + 2 isolated)"
                        % len(mp))
    DIRS = ("up", "down", "north", "south", "east", "west")
    OPP = {"up": "down", "down": "up", "north": "south", "south": "north",
           "east": "west", "west": "east"}
    ALL_FALSE = {x: "false" for x in DIRS}

    def key_of(entry):
        ap = entry.get("apply", {})
        return (json.dumps(entry.get("when"), sort_keys=True)
                if entry.get("when") is not None else None,
                ap.get("model", "").split("/")[-1],
                ap.get("y", 0))

    want = {(None, "gas_smart_pipe_core", 0)}
    for iso, y in (("false", 0), ("true", 90)):
        want.add((json.dumps(dict(ALL_FALSE, iso_x=iso), sort_keys=True),
                  "gas_smart_pipe_isolated", y))
    for x in DIRS:
        want.add((json.dumps({x: "true"}, sort_keys=True),
                  "gas_smart_pipe_arm_" + x, 0))
        want.add((json.dumps({"cap_dir": x}, sort_keys=True),
                  "gas_smart_pipe_arm_" + x, 0))
        want.add((json.dumps({"cap_dir": x}, sort_keys=True),
                  "gas_smart_pipe_rim_" + x, 0))
    hub_entries = []
    nonhub_got = set()
    for e in mp:
        if e.get("apply", {}).get("model", "").split("/")[-1] == "gas_smart_pipe_hub":
            hub_entries.append(e)
        else:
            nonhub_got.add(key_of(e))
    for missing in sorted(want - nonhub_got, key=str):
        problems.append("missing selector %r" % (missing,))
    for extra in sorted(nonhub_got - want, key=str):
        problems.append("unexpected selector %r" % (extra,))
    if len(hub_entries) != 26:
        problems.append("hub selector count %d != 26" % len(hub_entries))
    # 2026-12-30 opening fix: the 45-degree hood is parked on a face with NO
    # arm via blockstate x/y rotation (MC BlockModelRotation.by(x, y));
    # iso_x=true adds +90 to y.  Same rule as gen_gas_smart_pipe.py.
    PARK_PRIORITY = ("up", "down", "south", "north", "east", "west")
    PARK_ROT = {"up": (0, 0), "down": (180, 0), "north": (90, 0),
                "east": (90, 90), "south": (90, 180), "west": (90, 270)}

    def hub_rot_for(arms, iso_x):
        for d in PARK_PRIORITY:
            if d not in arms:
                x, y = PARK_ROT[d]
                break
        else:
            x, y = PARK_ROT["up"]
        if iso_x:
            y = (y + 90) % 360
        return x, y

    for i, e in enumerate(hub_entries):
        ap = e.get("apply", {})
        if set(ap) - {"model", "x", "y"}:
            problems.append("hub selector %d extra apply keys %r" % (i, sorted(ap)))
        if ap.get("x", 0) not in (0, 90, 180) or ap.get("y", 0) not in (0, 90, 180, 270):
            problems.append("hub selector %d bad rotation x=%r y=%r"
                            % (i, ap.get("x", 0), ap.get("y", 0)))
        if e.get("when") is None:
            problems.append("hub selector %d has no when (would double-draw)" % i)

    def matches(when, st):
        if not when:
            return True
        return all(st.get(k, "none" if k == "cap_dir" else "false") == v
                   for k, v in when.items())

    for combo_bits in range(64):
        for iso in ("false", "true"):
            st = {d: ("true" if (combo_bits >> i) & 1 else "false")
                  for i, d in enumerate(DIRS)}
            st["iso_x"] = iso
            trues = [d for d in DIRS if st[d] == "true"]
            variants = [st]
            if len(trues) == 1:
                s2 = dict(st)
                s2["cap_dir"] = OPP[trues[0]]
                variants.append(s2)
            for s in variants:
                hits = [e for e in hub_entries if matches(e.get("when"), s)]
                if len(hits) != 1:
                    problems.append("state %r matches %d hub selectors (want 1)"
                                    % (s, len(hits)))
                    continue
                arms = {d for d in DIRS
                        if s.get(d) == "true" or s.get("cap_dir") == d}
                wx, wy = hub_rot_for(arms, iso == "true")
                ap = hits[0]["apply"]
                if (ap.get("x", 0), ap.get("y", 0)) != (wx, wy):
                    problems.append("state %r hub rot=(%r,%r) want (%d,%d)"
                                    % (s, ap.get("x", 0), ap.get("y", 0), wx, wy))
    if any(e.get("when") == {} for e in mp):
        problems.append("empty when catch-all present")
    return (not problems), "; ".join(problems) or (
        "multipart 47 selectors = core + 26 hub parking selectors (hood parked "
        "off the arm faces via x/y; iso_x adds +90 y) + 6 arms + 6 cap_dir "
        "arm/rim + 2 isolated (iso_x false Z / true y=90 X)")


# ---------------------------------------------------------------------------
# F. item model / loot / pickaxe / recipe
# ---------------------------------------------------------------------------
ALLOWED_INGREDIENTS = {
    "unit_operations:gas_pipe", "create:brass_sheet", "create:copper_sheet",
    "create:precision_mechanism", "create:iron_sheet", "create:shaft",
}
RETIRED = ("gas_port", "gas_drain", "gas_separator", "gas_bottle_block")


def check_item_data(srcs):
    problems = []
    try:
        item = json.loads(srcs["item_model"])
    except Exception as exc:                                   # noqa: BLE001
        return False, "item model unparseable: %s" % exc
    if item.get("parent") != "unit_operations:block/gas_smart_pipe":
        problems.append("item model parent != block/gas_smart_pipe")
    try:
        loot = json.loads(srcs["loot"])
        raw_loot = json.dumps(loot)
    except Exception as exc:                                   # noqa: BLE001
        return False, "loot table unparseable: %s" % exc
    if "unit_operations:gas_smart_pipe" not in raw_loot:
        problems.append("loot table does not drop gas_smart_pipe")
    try:
        pick = json.loads(srcs["pickaxe"])
        values = pick.get("values") or []
    except Exception as exc:                                   # noqa: BLE001
        return False, "pickaxe tag unparseable: %s" % exc
    if "unit_operations:gas_smart_pipe" not in values:
        problems.append("pickaxe tag missing gas_smart_pipe")
    try:
        rec = json.loads(srcs["recipe"])
    except Exception as exc:                                   # noqa: BLE001
        return False, "recipe unparseable: %s" % exc
    if rec.get("type") != "create:mechanical_crafting":
        problems.append("recipe type != create:mechanical_crafting")
    result = rec.get("result") or {}
    if result.get("id") != "unit_operations:gas_smart_pipe":
        problems.append("recipe result != gas_smart_pipe")
    keys = rec.get("key") or {}
    if not keys:
        problems.append("recipe has no keys")
    for k, v in keys.items():
        ing = v.get("item") if isinstance(v, dict) else None
        if ing not in ALLOWED_INGREDIENTS:
            problems.append("ingredient %s=%r not in retained allowed set" % (k, ing))
        for bad in RETIRED:
            if ing and bad in ing:
                problems.append("ingredient %s uses retired %s" % (k, bad))
    if "unit_operations:gas_pipe" not in json.dumps(keys):
        problems.append("recipe should consume gas_pipe")
    return (not problems), "; ".join(problems) or (
        "item model + loot + pickaxe + mechanical_crafting recipe (retained materials only)")


# ---------------------------------------------------------------------------
# G. wiring / isolation
# ---------------------------------------------------------------------------
def check_wiring(srcs):
    problems = []

    def need(text, label, *needles):
        for n in needles:
            if n not in text:
                problems.append("%s missing %r" % (label, n))

    mod = strip_java_comments(srcs["mod"])
    need(mod, "ModGasSmartPipe", 'BLOCKS.register("gas_smart_pipe"',
         'BLOCK_ENTITY_TYPES.register("gas_smart_pipe"',
         'registerSimpleBlockItem("gas_smart_pipe"', "GasSmartPipeBlockEntity::new",
         "ModGasBlocks.machineProperties()")
    if "GAS_HANDLER" in mod:
        problems.append("ModGasSmartPipe mentions/registers GAS_HANDLER (transport must not)")
    if "Capabilities.FluidHandler" in mod:
        problems.append("ModGasSmartPipe registers/mentions FluidHandler capability")
    if "registerBlockEntity(" in mod:
        problems.append("ModGasSmartPipe has a registerBlockEntity call")

    main = strip_java_comments(srcs["main"])
    need(main, "UnitOperations", "ModGasSmartPipe.register(modBus);",
         "ModGasSmartPipe::registerCapabilities",
         "import com.rog.unit_operations.bootstrap.ModGasSmartPipe;")
    need(strip_java_comments(srcs["tabs"]), "ModCreativeTabs",
         "ModGasSmartPipe.GAS_SMART_PIPE_ITEM.get()")
    menus = strip_java_comments(srcs["menus"])
    need(menus, "ModMenus", 'MENUS.register("gas_smart_pipe_filter"',
         "openGasSmartPipeFilter(ServerPlayer player, GasSmartPipeBlockEntity be)",
         "new GasSmartPipeFilterMenu(id, inv, be)", "buf.writeBlockPos(pos)")
    need(strip_java_comments(srcs["client"]), "ClientSetup",
         "ModMenus.GAS_SMART_PIPE_FILTER.get(), GasSmartPipeFilterGridScreen::new")
    if "GasSmartPipeFilterScreen::new" in strip_java_comments(srcs["client"]):
        problems.append("ClientSetup still registers the deleted GasSmartPipeFilterScreen")

    block = strip_java_comments(srcs["block"])
    gas_pipe = strip_java_comments(srcs["gas_pipe"])
    need(block, "GasSmartPipeBlock", "class GasSmartPipeBlock extends GasPipeBlock",
         "codec()", "simpleCodec(GasSmartPipeBlock::new)",
         "canPullFluidFrom(BlockEntity owner, FluidStack stack, BlockState state,",
         "GasSmartPipeFilter.matches(", "BuiltInRegistries.FLUID.getKey(",
         "onWrenched(", "getRotatedBlockState(", "ISO_X",
         "GasPropagator.propagateChangedPipe(",
         "GasPropagator.resetAffectedFluidNetworks(",
         "new GasSmartPipeBlockEntity(pos, state)", "getTicker(",
         "pipe.serverTick()", "GasSmartPipeShapes.boxes(",
         "getShape(", "getCollisionShape(", "SHAPE_CACHE",
         "onPlace(", "onRemove(", "if (level.isClientSide)")
    need(gas_pipe, "GasPipeBlock (inherited six-arm state machine)",
         "class GasPipeBlock extends PipeBlock",
         "canHaveFlowToward(BlockState state, Direction side)",
         "PROPERTY_BY_DIRECTION.get(side)",
         "CAP_DIR) && state.getValue(CAP_DIR) == CapSide.of(side)",
         "GasConnection.canConnectTo(", "updateBlockState(",
         "ISO_X = BooleanProperty.create(\"iso_x\")",
         "builder.add(NORTH, EAST, SOUTH, WEST, UP, DOWN, WATERLOGGED, CAP_DIR, ISO_X);",
         "builder.add(CAP_UP, CAP_DOWN, CAP_NORTH, CAP_SOUTH, CAP_EAST, CAP_WEST);",
         "protected BlockState rotate(BlockState state, Rotation rot)",
         "protected BlockState mirror(BlockState state, Mirror mirror)",
         "public BlockState getStateForPlacement(BlockPlaceContext context)",
         "protected BlockState updateShape(BlockState state, Direction dir,")
    be = strip_java_comments(srcs["be"])
    need(be, "GasSmartPipeBlockEntity", "GasTransportState.Holder",
         "IHaveGoggleInformation", "private final GasTransportState transport",
         "transport.tick()", "public void serverTick()", '"FilterGas"',
         "tag.putString(KEY_FILTER_GAS", "tag.getString(KEY_FILTER_GAS",
         "GasSmartPipeFilter.sanitize(", "setFilterGas(",
         "GasPropagator.propagateChangedPipe(",
         "GasPropagator.resetAffectedFluidNetworks(",
         "level.sendBlockUpdated(", "getUpdateTag(", "getUpdatePacket(",
         "saveAdditional(", "loadAdditional(", "addToGoggleTooltip(",
         "GasSmartPipeFilter.nameKeyFor(filter)",
         "transport.displayFluid()", "ModFluids.addCompositionLines(")
    if "tooltip.unit_operations.gas_smart_pipe.filter.mixed" in be or "isMixed(" in be:
        problems.append("GasSmartPipeBlockEntity still has the removed mixed-slot branch")
    for label, text in (("GasSmartPipeBlock", block), ("GasSmartPipeBlockEntity", be),
                        ("GasSmartPipeInteraction", strip_java_comments(srcs["inter"])),
                        ("ModGasSmartPipe", mod)):
        for bad in ("com.simibubi.create.content.fluids", "FluidTransportBehaviour"):
            if bad in text:
                problems.append("%s references %s" % (label, bad))
        if "Capabilities.FluidHandler" in text:
            problems.append("%s references FluidHandler capability" % label)
    if "GasHandlers" in block or "GasHandlers" in be:
        problems.append("smart pipe block/BE references GasHandlers")

    inter = strip_java_comments(srcs["inter"])
    need(inter, "GasSmartPipeInteraction",
         "event.getHand() != InteractionHand.MAIN_HAND", "player.isShiftKeyDown()",
         "GasWrenchGestures.holdsWrench(player)",
         "instanceof GasSmartPipeBlockEntity", "event.setCanceled(true)",
         "event.setCancellationResult(InteractionResult.SUCCESS)",
         "!level.isClientSide", "ModMenus.openGasSmartPipeFilter(serverPlayer, pipe)")
    iw = inter.find("GasWrenchGestures.holdsWrench(")
    io_ = inter.find("ModMenus.openGasSmartPipeFilter(")
    if iw < 0 or io_ < 0 or iw > io_:
        problems.append("interaction: wrench yield must come before openGasSmartPipeFilter")
    elif "return;" not in inter[iw:io_]:
        problems.append("interaction: wrench yield does not return before open menu")

    menu = strip_java_comments(srcs["menu"])
    need(menu, "GasSmartPipeFilterMenu",
         "extends AbstractContainerMenu implements FluidChoiceTarget",
         "addDataSlot(new DataSlot()", "clickMenuButton(Player player, int buttonId)",
         "GasSmartPipeFilter.count()", "GasSmartPipeFilter.idAt(index)",
         "live.setFilterGas(", "GasSmartPipeFilter.indexOf(live.getFilterGas())",
         "stillValid(", "quickMoveStack(")
    screen = strip_java_comments(srcs["screen"])
    need(screen, "GasSmartPipeFilterGridScreen",
         "extends AbstractContainerScreen<GasSmartPipeFilterMenu>",
         "GasChoiceGrid.panelH(GasChoiceGrid.PANEL_H, menu.count())",
         "GasChoiceGrid.CAPACITY", "GasChoiceGrid.pageCount(",
         "GasChoiceGrid.clampPage(", "GasChoiceGrid.PAGER_",
         "GasSmartPipeFilter.count()", "handleInventoryButtonClick(",
         "menu.selectedIndex()", "fluid_short.", "FluidChoiceTrack.PALETTE_GAS",
         "GasSmartPipeFilter.NONE_INDEX", "GasSmartPipeFilter.NONE_NAME_KEY",
         "GasSmartPipeFilter.chipColor(", "charTyped(", "keyPressed(",
         "mouseScrolled(", "GLFW_KEY_PAGE_UP", "GLFW_KEY_PAGE_DOWN")
    if "renderTooltip" in screen:
        problems.append("grid screen must not call renderTooltip (no slots, no tooltips)")
    if os.path.exists(OLD_SCREEN_JAVA):
        problems.append("old GasSmartPipeFilterScreen.java still exists")

    tb = strip_java_comments(srcs["tb"])
    ts = strip_java_comments(srcs["ts"])
    need(tb, "GasTransportBlock",
         "canPullFluidFrom(BlockEntity owner, FluidStack stack, BlockState state,",
         "return canPullFluidFrom(stack, state, side);")
    need(ts, "GasTransportState", "transport.canPullFluidFrom(owner, stack, state, side)")
    prop = strip_java_comments(srcs["prop"])
    need(prop, "GasPropagator", "canHaveFlowToward(currentState, direction)",
         "canHaveFlowToward(targetState, direction.getOpposite())")
    need(strip_java_comments(srcs["conn"]), "GasConnection",
         "isGasPipe(BlockState", "instanceof GasTransportBlock")

    pure_filter = strip_java_comments(srcs["filter"])
    if "net.minecraft" in pure_filter or "net.neoforged" in pure_filter:
        problems.append("GasSmartPipeFilter must stay pure (MC/NeoForge import found)")
    if "net.minecraft" in strip_java_comments(srcs["shapes"]):
        problems.append("GasSmartPipeShapes must stay pure")
    return (not problems), "; ".join(problems) or (
        "registration / menu / screen / interaction / transport contract / isolation anchors OK")


# ---------------------------------------------------------------------------
# fixtures & injection self-proof
# ---------------------------------------------------------------------------
def real_sources():
    return {
        "filter": read(FILTER_JAVA),
        "species": read(SPECIES_JAVA),
        "shapes": read(SHAPES_JAVA),
        "block": read(BLOCK_JAVA),
        "gas_pipe": read(GAS_PIPE_JAVA),
        "be": read(BE_JAVA),
        "tb": read(TB_JAVA),
        "ts": read(TS_JAVA),
        "prop": read(PROP_JAVA),
        "conn": read(CONN_JAVA),
        "mod": read(MOD_JAVA),
        "inter": read(INTER_JAVA),
        "menu": read(MENU_JAVA),
        "screen": read(SCREEN_JAVA),
        "grid": read(GRID_JAVA),
        "menus": read(MENUS_JAVA),
        "client": read(CLIENT_JAVA),
        "main": read(MAIN_JAVA),
        "tabs": read(TABS_JAVA),
        "zh": read(LANG_ZH),
        "en": read(LANG_EN),
        "model": read(MODEL),
        "item_model": read(ITEM_MODEL),
        "blockstate": read(BLOCKSTATE),
        "loot": read(LOOT),
        "recipe": read(RECIPE),
        "pickaxe": read(PICKAXE),
    }


def criteria(srcs, bin_overrides=None):
    return [
        ("A filter table", check_filter(srcs)),
        ("B lang keys", check_lang(srcs)),
        ("C texture", check_texture(srcs, bin_overrides)),
        ("D block model", check_model(srcs)),
        ("E blockstate", check_blockstate(srcs)),
        ("F item/data", check_item_data(srcs)),
        ("G wiring", check_wiring(srcs)),
    ]


def selftests():
    """(label, green_ok, red_ok, note) -- mutate a COPY, predicate must go RED."""
    base = real_sources()
    out = []

    # A: drop a species from the registry list -> count/order red
    m = dict(base)
    m["species"] = base["species"].replace(", HYDROGEN_SULFIDE);", ");", 1)
    out.append(("A", check_filter(base)[0], not check_filter(m)[0], check_filter(m)[1]))

    # A2: re-introduce the removed mixed slot (COUNT + 2) -> red
    m = dict(base)
    m["filter"] = base["filter"].replace("GasSpeciesRegistry.COUNT + 1",
                                         "GasSpeciesRegistry.COUNT + 2", 1)
    out.append(("A-mixed", check_filter(base)[0], not check_filter(m)[0], check_filter(m)[1]))

    # A3: inject an MC import into the pure grid class -> red
    m = dict(base)
    m["grid"] = base["grid"] + "\nimport net.minecraft.client.gui.GuiGraphics;\n"
    out.append(("A-grid", check_filter(base)[0], not check_filter(m)[0], check_filter(m)[1]))

    # B: delete a zh key -> red
    m = dict(base)
    zh = json.loads(base["zh"])
    zh.pop("gui.unit_operations.gas_smart_pipe_filter.none", None)
    m["zh"] = json.dumps(zh, ensure_ascii=False)
    out.append(("B", check_lang(base)[0], not check_lang(m)[0], check_lang(m)[1]))

    # C: swap the panel texture with old gas_pipe_C -> red
    with open(OLD_TEX_PIPE, "rb") as f:
        old_pipe = f.read()
    out.append(("C", check_texture(base)[0],
                not check_texture(base, {"gas_smart_pipe.png": old_pipe})[0],
                check_texture(base, {"gas_smart_pipe.png": old_pipe})[1]))

    # D: push one uv out of range -> red
    m = dict(base)
    mm = json.loads(base["model"])
    mm["elements"][0]["faces"]["north"]["uv"] = [0, 0, 16, 17]
    m["model"] = json.dumps(mm, ensure_ascii=False)
    out.append(("D", check_model(base)[0], not check_model(m)[0], check_model(m)[1]))

    # E: drop the isolated iso_x=true selector -> red
    m = dict(base)
    bs = json.loads(base["blockstate"])
    bs["multipart"] = [
        e for e in bs.get("multipart", [])
        if not (e.get("apply", {}).get("model", "").endswith("gas_smart_pipe_isolated")
                and (e.get("when") or {}).get("iso_x") == "true")]
    m["blockstate"] = json.dumps(bs, ensure_ascii=False)
    out.append(("E", check_blockstate(base)[0], not check_blockstate(m)[0],
                check_blockstate(m)[1]))

    # F: remove pickaxe entry -> red
    m = dict(base)
    pk = json.loads(base["pickaxe"])
    pk["values"] = [v for v in pk["values"] if v != "unit_operations:gas_smart_pipe"]
    m["pickaxe"] = json.dumps(pk, ensure_ascii=False)
    out.append(("F", check_item_data(base)[0], not check_item_data(m)[0],
                check_item_data(m)[1]))

    # G1: inject a GAS_HANDLER registration into ModGasSmartPipe -> red
    m = dict(base)
    m["mod"] = base["mod"] + (
        '\nclass _Inj { void z(RegisterCapabilitiesEvent e) { '
        'e.registerBlockEntity(GasHandlers.GAS_HANDLER, GAS_SMART_PIPE_BE.get(), '
        '(be, side) -> null); } }\n')
    out.append(("G-gas-handler", check_wiring(base)[0], not check_wiring(m)[0],
                check_wiring(m)[1]))

    # G2: move wrench yield AFTER open menu -> red
    m = dict(base)
    body = re.sub(r"if \(GasWrenchGestures\.holdsWrench\(player\)\) \{\s*return;[^}]*\}",
                  "", base["inter"], count=1)
    if "ModMenus.openGasSmartPipeFilter(serverPlayer, pipe);" in body:
        body = body.replace(
            "ModMenus.openGasSmartPipeFilter(serverPlayer, pipe);",
            "ModMenus.openGasSmartPipeFilter(serverPlayer, pipe);\n"
            "            if (GasWrenchGestures.holdsWrench(player)) { return; }",
            1)
        m["inter"] = body
        red = not check_wiring(m)[0]
        note = check_wiring(m)[1]
    else:
        red = False
        note = "fixture: open call not found"
    out.append(("G-wrench-order", check_wiring(base)[0], red, note))

    # G3: register the deleted old screen again -> red
    m = dict(base)
    m["client"] = base["client"].replace("GasSmartPipeFilterGridScreen::new",
                                         "GasSmartPipeFilterScreen::new")
    out.append(("G-old-screen", check_wiring(base)[0], not check_wiring(m)[0],
                check_wiring(m)[1]))
    return out


def main():
    selftest = any(a in ("--selftest", "--inject-all") for a in sys.argv[1:])
    try:
        srcs = real_sources()
    except FailClosed as ex:
        print("FAIL-CLOSED: %s" % ex)
        return 2

    if selftest:
        print("=== injection self-proof: real = GREEN, mutated copy = RED ===")
        bad = 0
        try:
            rows = selftests()
        except FailClosed as ex:
            print("FAIL-CLOSED: %s" % ex)
            return 2
        for label, green_ok, red_ok, note in rows:
            ok = green_ok and red_ok
            bad += 0 if ok else 1
            print("  %-4s %-14s green=%s red=%s   [%s]"
                  % ("ok  " if ok else "FAIL", label, green_ok, red_ok, note))
        print("")
        print("RESULT: selftests %s" % ("GREEN (all discriminators work)" if not bad
                                        else "RED (%d broken)" % bad))
        return 1 if bad else 0

    print("=== gas_smart_pipe filter / asset / wiring judge ===")
    failed = 0
    rows = criteria(srcs)
    for label, (ok, detail) in rows:
        failed += 0 if ok else 1
        print("  %-4s %-15s %s" % ("ok" if ok else "RED", label, detail))
    print("")
    print("RESULT: %d passed, %d failed  (expect A..G all green)"
          % (len(rows) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
