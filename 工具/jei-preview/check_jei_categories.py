# -*- coding: utf-8 -*-
"""
工具/jei-preview/check_jei_categories.py -- offline assertions for the JEI round.

WHAT IT CAN AND CANNOT SEE
  It reads SOURCE TEXT + recipe JSON + lang JSON + the shipped PNG list.  It cannot
  run the game, so it proves nothing about pixels, colours, tooltips or click
  behaviour -- those stay on the 实机必验 list.  What it does prove is that the
  category pages cannot drift away from each other or from the data files.

USAGE
  python check_jei_categories.py            -> run all checks, exit 1 if any FAIL
  python check_jei_categories.py --inject   -> for each check: mutate the real source,
                                               prove the check turns RED, restore,
                                               prove it is GREEN again
  No-argument runs are the normal ones; the tool NEVER exits 0 without printing.

CHECKS
  G1 geometry single-source   (no category may declare its own geometry literal)
  G2 recipe content not hardcoded (no item/fluid id literal inside a category)
  G3 zh/en title key pairing
  G4 recipe catalysts really registered (one per category)
  G5 JEI RecipeType ids == ModRecipes registration ids == recipe JSON "type"s,
     and every registered type has at least one JSON (no empty category page)
  G6 the printed FE / tick numbers come from the pure *Balance classes
  G7 the four preview PNGs exist

NO CHINESE LITERALS IN THIS FILE (Windows GBK source-decoding trap).
"""

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

SRC = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
JEI = os.path.join(SRC, "client", "jei")
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
LANG_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang")
PREVIEW_DIR = os.path.join(ROOT, "预览", "JEI")

GEOMETRY_CLASS = os.path.join(JEI, "JeiCategoryGeometry.java")
PLUGIN = os.path.join(JEI, "UnitOperationsJeiPlugin.java")
MODRECIPES = os.path.join(SRC, "recipe", "ModRecipes.java")

CATEGORIES = {
    "electrolysis_refining": os.path.join(JEI, "ElectrolysisRefiningCategory.java"),
    "electrolysis_gas": os.path.join(JEI, "ElectrolysisGasCategory.java"),
    "lithography_exposure": os.path.join(JEI, "LithographyExposureCategory.java"),
}

GEOMETRY_NAMES = ["WIDTH", "HEIGHT", "ROW_STEP", "IN_X", "OUT_X", "ROW_Y",
                  "ARROW_X", "ARROW_Y", "TEXT_X", "TEXT_Y_ENERGY", "TEXT_Y_DURATION",
                  "TEXT_COLOR"]

# 2026-10-04 (改普通槽底那一轮): the *_普通槽底_x3 set is the CURRENT one.
# The four older *_x3.png (26x26 output-slot frames) are kept on disk as the
# "before" record and are deliberately NOT checked here.
PREVIEW_FILES = [
    "JEI预览_光刻曝光_四档_普通槽底_x3.png",
    "JEI预览_电解产气_氯碱与电解水_普通槽底_x3.png",
    "JEI预览_电解精炼_现状_普通槽底_x3.png",
    "JEI预览_对照_电解池与光刻_同族_普通槽底_x3.png",
]


# --------------------------------------------------------------------------
def read(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)


def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def lang(fn):
    with io.open(os.path.join(LANG_DIR, fn), encoding="utf-8") as f:
        return json.load(f)


def parse_java_ints_geo(src):
    """`static final int NAME = <expr>;` resolved iteratively (TEXT_Y_ENERGY is an
    expression, not a literal -- a literal-only parse would silently miss it and
    G8 would then measure the wrong rectangle)."""
    src = strip_comments(src)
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
    unresolved = [n for n in exprs if n not in ints and "." not in exprs[n]]
    if unresolved:
        raise RuntimeError("unresolved geometry constants: %s" % unresolved)
    return ints


# --------------------------------------------------------------------------
# checks -- each returns (ok: bool, detail: str)
# --------------------------------------------------------------------------
def g1_geometry(files):
    geo = strip_comments(read(GEOMETRY_CLASS))
    bad = []
    for name, path in CATEGORIES.items():
        src = strip_comments(read(path))
        for g in GEOMETRY_NAMES:
            if re.search(r"static\s+final\s+int\s+%s\s*=" % g, src):
                bad.append("%s declares its own %s" % (os.path.basename(path), g))
        for g in ("WIDTH", "HEIGHT"):
            if "JeiCategoryGeometry.%s" % g not in src:
                bad.append("%s does not read JeiCategoryGeometry.%s" % (os.path.basename(path), g))
        for g in ("IN_X", "OUT_X", "ARROW_X", "ARROW_Y", "TEXT_X", "TEXT_COLOR",
                  "TEXT_Y_ENERGY", "TEXT_Y_DURATION"):
            if "JeiCategoryGeometry.%s" % g not in src:
                bad.append("%s does not read JeiCategoryGeometry.%s" % (os.path.basename(path), g))
        if "JeiCategoryGeometry.rowY(" not in src:
            bad.append("%s does not use JeiCategoryGeometry.rowY(...)" % os.path.basename(path))
    return (not bad, "; ".join(bad) if bad else
            "3 categories read all geometry from JeiCategoryGeometry (%d constants)"
            % len(GEOMETRY_NAMES))


def g2_no_hardcoded_ids(files):
    bad = []
    for name, path in CATEGORIES.items():
        src = strip_comments(read(path))
        # string literals that carry a registry id (ns:path)
        for m in re.finditer(r'"([^"\n]*)"', src):
            lit = m.group(1)
            if re.search(r"\b[a-z_][a-z0-9_]*:[a-z0-9_/]+", lit) and "gui." not in lit:
                bad.append("%s hardcodes id literal %r" % (os.path.basename(path), lit))
        if "recipe." not in src:
            bad.append("%s does not read the recipe object at all" % os.path.basename(path))
    return (not bad, "; ".join(bad) if bad else
            "no item/fluid id literal in any category; all content read from the recipe object")


def resolve_string_keys(src):
    """Every `static final String X = ...` value, resolving `BASE + ".suffix"` chains.

    A literal-only regex misses ENERGY_KEY/DURATION_KEY (declared as
    TITLE_KEY + ".energy") -- which is exactly how the first version of this check
    stayed GREEN under injection.  Keep the resolver, it is load-bearing.
    """
    raw = dict(re.findall(r'static\s+final\s+String\s+(\w+)\s*=\s*([^;]+);', src))
    vals = {}
    for _ in range(len(raw) + 2):
        for name, expr in raw.items():
            if name in vals:
                continue
            parts = [p.strip() for p in expr.split("+")]
            out = ""
            ok = True
            for p in parts:
                if p.startswith('"') and p.endswith('"'):
                    out += p[1:-1]
                elif p in vals:
                    out += vals[p]
                else:
                    ok = False
                    break
            if ok:
                vals[name] = out
    return vals


def g3_lang_pairing(files):
    zh, en = lang("zh_cn.json"), lang("en_us.json")
    bad, total = [], 0
    for name, path in CATEGORIES.items():
        vals = resolve_string_keys(strip_comments(read(path)))
        keys = sorted({v for v in vals.values() if v.startswith("gui.unit_operations.jei.")})
        if not keys:
            bad.append("%s: no lang key found" % os.path.basename(path))
        for k in keys:
            total += 1
            for tag, table in (("zh_cn", zh), ("en_us", en)):
                if k not in table:
                    bad.append("%s missing %s" % (tag, k))
    return (not bad, "; ".join(bad) if bad else
            "%d category lang keys (incl. TITLE_KEY + \".energy\"/\".duration\"/… chains) "
            "present in zh_cn AND en_us" % total)


def g4_catalysts(files):
    src = strip_comments(read(PLUGIN))
    body = src.split("registerRecipeCatalysts", 1)
    if len(body) < 2:
        return False, "registerRecipeCatalysts not found in the plugin"
    body = body[1]
    calls = re.findall(r"addRecipeCatalyst\((.+?)\);", body, flags=re.S)
    bad = []
    # At least one catalyst per category; the electrolysis gas page deliberately has
    # TWO (the pool AND the gas bottle), so this is a lower bound, not an equality.
    if len(calls) < len(CATEGORIES):
        bad.append("expected >=%d addRecipeCatalyst calls, found %d" % (len(CATEGORIES), len(calls)))
    for name in CATEGORIES:
        cls = "".join(p.capitalize() for p in name.split("_")) + "Category"
        if not any(cls in c for c in calls):
            bad.append("no catalyst refers to %s" % cls)
    # 电解池 must serve the GAS page too (the "click the machine, see chlor-alkali +
    # water-electrolysis" ruling) -- not just the refining page.
    pool_gas = [c for c in calls
                if "ELECTROLYSIS_POOL_ITEM" in c and "ElectrolysisGasCategory" in c]
    if not pool_gas:
        bad.append("electrolysis pool is not a catalyst of ElectrolysisGasCategory")
    return (not bad, "; ".join(bad) if bad else
            "%d catalysts registered (one per category; electrolysis pool serves two; "
            "gas page also catalysed by the gas bottle)" % len(calls))


def g5_recipe_types(files):
    mr = strip_comments(read(MODRECIPES))
    registered = set(re.findall(r'RECIPE_TYPES\.register\("([^"]+)"', mr))
    declared = {}
    for name, path in CATEGORIES.items():
        src = strip_comments(read(path))
        m = re.search(r'RecipeType\.create\(UnitOperations\.MODID,\s*"([^"]+)"', src)
        declared[name] = m.group(1) if m else None

    json_types = {}
    for fn in sorted(os.listdir(RECIPE_DIR)):
        if fn.endswith(".json"):
            with io.open(os.path.join(RECIPE_DIR, fn), encoding="utf-8") as f:
                t = json.load(f)["type"]
            json_types[t] = json_types.get(t, 0) + 1

    bad = []
    if len(registered) != len(CATEGORIES):
        bad.append("ModRecipes registers %d types, expected %d" % (len(registered), len(CATEGORIES)))
    for name, tid in declared.items():
        if tid is None:
            bad.append("%s: RecipeType.create id not found" % name)
        elif tid != name:
            bad.append("%s: JEI type id %r != ModRecipes key %r" % (name, tid, name))
        if name not in registered:
            bad.append("%s not registered in ModRecipes" % name)
        if json_types.get("unit_operations:" + name, 0) == 0:
            bad.append("no recipe JSON carries type unit_operations:%s (empty category page)" % name)
    for t in json_types:
        if t.split(":", 1)[-1] not in registered:
            bad.append("recipe JSON uses unregistered type %s" % t)
    return (not bad, "; ".join(bad) if bad else
            "3 registered types == 3 JEI categories == 3 JSON types; counts %s"
            % {k.split(":")[1]: v for k, v in sorted(json_types.items())})


def g6_numbers(files):
    bad = []
    for name, path in CATEGORIES.items():
        src = strip_comments(read(path))
        for key, want in (("ENERGY_KEY", "fePerOperation()"), ("DURATION_KEY", "TICKS_PER_OPERATION")):
            m = re.search(r"translatable\(%s,\s*(.+?)\)\s*," % key, src)
            if not m:
                bad.append("%s: %s not printed" % (os.path.basename(path), key))
            elif want not in m.group(1):
                bad.append("%s: %s arg %r lacks %s"
                           % (os.path.basename(path), key, m.group(1).strip(), want))
    return (not bad, "; ".join(bad) if bad else
            "every printed FE/ticks value is read from a *Balance class at draw time")


def g7_previews(files):
    missing = [f for f in PREVIEW_FILES if not os.path.exists(os.path.join(PREVIEW_DIR, f))]
    return (not missing, "missing %s" % missing if missing else
            "%d preview PNGs present in 预览/JEI/" % len(PREVIEW_FILES))


# --------------------------------------------------------------------------
# G8 -- the 2026-10-04 ruling: "改普通槽底，不再重叠"
# --------------------------------------------------------------------------
def parse_slots(path):
    """Slots as declared in a category source: (role, column, row_expression, background).

    `background` is read off the SAME statement's chain (up to its `;`), so a slot
    that calls neither setter reports "none" -- and that is not cosmetic: JEI really
    draws NO frame when background is null
    (`RecipeSlot.draw`: `if (background != null) background.draw(...)`, disassembled).
    """
    src = strip_comments(read(path))
    pat = re.compile(
        r"\.addSlot\(RecipeIngredientRole\.(INPUT|OUTPUT|RENDER_ONLY),\s*"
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


# JEI 19.57 sprite metrics, disassembled from RecipeSlotBuilder:
#   setStandardSlotBackground -> OffsetDrawable(getSlotDrawable(), -1, -1)   18x18
#   setOutputSlotBackground   -> OffsetDrawable(getOutputSlot(),   -5, -5)   26x26
#   neither                   -> background stays null -> nothing drawn (16x16 ingredient only)
BG_PAD = {"standard": 1, "output": 5, "none": 0}
BG_SIZE = {"standard": 18, "output": 26, "none": 16}


def occupied_rect(x, y, bg):
    """Half-open [x0,y0,x1,y1) of what the slot ACTUALLY covers, frame included."""
    p, s = BG_PAD[bg], BG_SIZE[bg]
    return (x - p, y - p, x - p + s, y - p + s)


def loop_row_count(recipe_type):
    """How many rows a `rowY(i)` loop expands to, from the recipe JSON itself."""
    for fn in sorted(os.listdir(RECIPE_DIR)):
        if not fn.endswith(".json"):
            continue
        with io.open(os.path.join(RECIPE_DIR, fn), encoding="utf-8") as f:
            r = json.load(f)
        if r["type"] != recipe_type:
            continue
        if "products" in r:
            return len(r["products"])
        for v in r.values():
            if isinstance(v, list):
                return len(v)
    raise RuntimeError("cannot size the rowY(i) loop for %s" % recipe_type)


def g8_no_overlap(files):
    geo = parse_java_ints_geo(read(GEOMETRY_CLASS))
    bad, pages = [], []
    for name, path in CATEGORIES.items():
        slots = parse_slots(path)
        if not slots:
            bad.append("%s: no slot parsed" % os.path.basename(path))
            continue
        if any(s[3] == "output" for s in slots):
            bad.append("%s still uses setOutputSlotBackground()" % os.path.basename(path))
        rects = []
        for role, col, row, bg in slots:
            x = geo[col]
            if row.lstrip("-").isdigit():
                rows = [int(row)]
            else:                                   # the rowY(i) loop
                rows = list(range(loop_row_count("unit_operations:" + name)))
            for i in rows:
                y = geo["ROW_Y"] + i * geo["ROW_STEP"]
                rects.append((role, bg, occupied_rect(x, y, bg)))
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                (r1, b1, a), (r2, b2, b) = rects[i], rects[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    bad.append("%s: %s@%s overlaps %s@%s (%s vs %s)"
                               % (os.path.basename(path), r1, a, r2, b, b1, b2))
        for role, bg, a in rects:
            if a[0] < 0 or a[1] < 0 or a[2] > geo["WIDTH"] or a[3] > geo["HEIGHT"]:
                bad.append("%s: %s slot box %s escapes the %dx%d panel"
                           % (os.path.basename(path), role, a, geo["WIDTH"], geo["HEIGHT"]))
        pages.append("%s: %d slots, all inside %dx%d, pairwise disjoint"
                     % (os.path.basename(path)[:-5], len(rects), geo["WIDTH"], geo["HEIGHT"]))
    return (not bad, "; ".join(bad) if bad else " | ".join(pages))


CHECKS = [
    ("G1", "geometry single-source", g1_geometry),
    ("G2", "recipe content not hardcoded", g2_no_hardcoded_ids),
    ("G3", "zh/en title key pairing", g3_lang_pairing),
    ("G4", "catalysts registered", g4_catalysts),
    ("G5", "recipe type ids / JSON coverage", g5_recipe_types),
    ("G6", "numbers come from *Balance", g6_numbers),
    ("G7", "preview PNGs present", g7_previews),
    ("G8", "slot boxes disjoint (real rects)", g8_no_overlap),
]

# Real bug per check -> (path, find, replace_with).  Used by --inject only.
INJECTIONS = {
    "G1": (CATEGORIES["lithography_exposure"],
           "    /** 分类图标：光刻机控制器方块物品（玩家点它就能进来）。 */",
           "    private static final int WIDTH = 140;\n\n"
           "    /** 分类图标：光刻机控制器方块物品（玩家点它就能进来）。 */"),
    "G2": (CATEGORIES["lithography_exposure"],
           "        // ③ 出料：本档「已曝光的 Xμm 晶圆」。身份来自配方，个数来自 Balance。",
           '        String forced = "unit_operations:exposed_wafer_1um";\n\n'
           "        // ③ 出料：本档「已曝光的 Xμm 晶圆」。身份来自配方，个数来自 Balance。"),
    # NOTE: single-line anchor on purpose.  The lang files have been rewritten with
    # CRLF line endings by another workstream, and the injection runner reads RAW
    # bytes -- an anchor containing "\n" would silently stop matching (and then the
    # check would look green for the wrong reason).
    "G3": (os.path.join(LANG_DIR, "en_us.json"),
           '  "gui.unit_operations.jei.electrolysis_gas.energy": "Energy: %s FE",', ""),
    "G4": (PLUGIN,
           "        // 光刻机主机柜 → 光刻曝光\n"
           "        registration.addRecipeCatalyst(LithographyExposureCategory.controllerItem(),\n"
           "                LithographyExposureCategory.RECIPE_TYPE);\n",
           ""),
    "G5": (CATEGORIES["lithography_exposure"],
           'RecipeType.create(UnitOperations.MODID, "lithography_exposure",',
           'RecipeType.create(UnitOperations.MODID, "lithography_exposure_x",'),
    "G6": (CATEGORIES["lithography_exposure"],
           "Component.translatable(ENERGY_KEY, LithographyBalance.fePerOperation())",
           "Component.translatable(ENERGY_KEY, 204800)"),
    "G7": (os.path.join(PREVIEW_DIR, PREVIEW_FILES[0]), None, None),   # delete-then-restore
    # put the 26x26 output frame back on ONE of the three refining outputs ->
    # that box grows to [105,131) x [1,27) and now overlaps its neighbour.
    "G8": (CATEGORIES["electrolysis_refining"],
           "            builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(i))\n"
           "                    .setStandardSlotBackground()\n",
           "            builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(i))\n"
           "                    .setOutputSlotBackground()\n"),
}


def run_all(verbose=True):
    results = []
    for cid, title, fn in CHECKS:
        try:
            ok, detail = fn(None)
        except Exception as e:            # a checker that blows up is a FAIL
            ok, detail = False, "checker raised %s: %s" % (type(e).__name__, e)
        results.append((cid, title, ok, detail))
        if verbose:
            print("  [%s] %-32s %s  %s" % (cid, title, "PASS" if ok else "FAIL", detail))
    return results


def main():
    if "--inject" in sys.argv:
        print("=== baseline ===")
        base = run_all()
        if not all(r[2] for r in base):
            print("baseline is not green -- fix that before injecting")
            return 2
        print("")
        print("=== injections (each must turn its own check RED, others stay GREEN) ===")
        bad = 0
        for cid, title, _fn in CHECKS:
            path, find, repl = INJECTIONS[cid]
            with io.open(path, "rb") as f:
                original = f.read()                        # exact bytes, text or binary
            try:
                if find is None:
                    os.remove(path)                        # G7: delete the artifact
                else:
                    text = original.decode("utf-8")
                    if text.count(find) != 1:
                        print("  [%s] INJECTION ANCHOR BROKEN (%d hits)"
                              % (cid, text.count(find)))
                        bad += 1
                        continue
                    with io.open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(text.replace(find, repl))
                res = {r[0]: r[2] for r in run_all(verbose=False)}
                red = res[cid] is False
                others = [k for k, v in res.items() if k != cid and v is False]
                print("  [%s] %-30s injected -> %s ; collateral red: %s"
                      % (cid, title, "RED (good)" if red else "still GREEN (BAD)",
                         others or "none"))
                bad += 0 if (red and not others) else 1
            finally:
                with io.open(path, "wb") as f:
                    f.write(original)
        print("")
        print("=== restored baseline ===")
        after = run_all()
        if not all(r[2] for r in after):
            print("RESTORE FAILED")
            return 2
        print("")
        print("injections with problems: %d" % bad)
        return 1 if bad else 0

    print("=== JEI category checks ===")
    results = run_all()
    failed = [r for r in results if not r[2]]
    print("")
    print("%d/%d PASS" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
