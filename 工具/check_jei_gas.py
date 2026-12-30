#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Criteria for the JEI electrolysis-gas round (offline, source/resource level).

WHY THIS FILE EXISTS
====================
The shared JVM self-test (dev/UnitOperationsSelfTest.java) is owned by another
workstream, so this round ships its own criteria here.  Every check below is
INJECTION-PROVEN (see --inject): the real bug is inserted, the check goes RED,
the bug is reverted, the check goes GREEN again.

WHAT IT CAN AND CANNOT SEE
==========================
It reads SOURCE TEXT + the two recipe JSONs + the two lang JSONs.  It cannot run
the game, so "the player really sees two pages when hovering the pool" stays on
the 实机必验 list.  What it DOES pin down:

  C1  both electrolysis-gas recipes exist on disk with the right gases
      (chlor-alkali: NaCl solution -> chlorine/hydrogen + NaOH solution;
       water: water -> oxygen/hydrogen, hydrogen-rich, no byproduct)
  C2  the JEI category id == ModRecipes id == the JSON "type", and the plugin
      really collects that recipe type from the recipe manager
  C3  the ELECTROLYSIS POOL is a catalyst of the gas page (the user's ruling:
      "click the machine, see both recipes"), and so is the refining page;
      the gas bottle stays a catalyst of the gas page too
  C4  mixed gas is in NO INPUT/OUTPUT/CATALYST slot of any category, and the gas
      page does not mention it at all ("mixed gas must not be lookup-able")
  C5  mixed gas has NO JEI info page and no leftover lang keys
  C6  the three pure gases KEEP their info pages (EN + ZH keys present)
  C7  the process names (water electrolysis / chlor-alkali industry) are search
      aliases on the ELECTROLYSIS POOL item (so typing the process name finds it)
  C8  the gas page draws its products from the recipe object
      (recipe.anodeGas() / recipe.cathodeGas()) AS OUTPUT slots, and the two
      recipes together cover chlorine + hydrogen + oxygen -- so pressing R on a
      pure gas really finds "where does it come from"
  C9  the electrolyte (water / sodium chloride solution) is an INPUT-role slot,
      so pressing U on it finds the page
  C10 (2026-10-06) the gas page DRAWS the two electrode slots, INPUT role, read
      from the recipe object (recipe.electrodes()) -- the user's "chlor-alkali and
      water electrolysis MUST have electrodes to run" ruling must be visible in JEI
  C11 (2026-10-06) the gate itself: both gas recipes declare
      electrodes = {anode: #unit_operations:anode, cathode: #unit_operations:cathode},
      graphite_electrode sits in BOTH tags (it is a NEUTRAL electrode), and the
      copper refining pair is left exactly as it was

NO CHINESE LITERALS IN THIS FILE -- the CJK strings are written as \\uXXXX
escapes, so the file stays pure ASCII and cannot hit the Windows GBK trap.

USAGE
  python check_jei_gas.py            -> run all checks, exit 1 if any FAIL
  python check_jei_gas.py --inject   -> mutate the real source per check, prove
                                        that check turns RED and the others stay
                                        GREEN, then restore and re-verify.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
JEI = os.path.join(JAVA, "client", "jei")
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                          "unit_operations", "recipe")
LANG_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "lang")

PLUGIN = os.path.join(JEI, "UnitOperationsJeiPlugin.java")
CATEGORY = os.path.join(JEI, "ElectrolysisGasCategory.java")
MODRECIPES = os.path.join(JAVA, "recipe", "ModRecipes.java")
CATEGORY_FILES = [os.path.join(JEI, "ElectrolysisRefiningCategory.java"),
                  CATEGORY,
                  os.path.join(JEI, "LithographyExposureCategory.java")]
CHLOR = os.path.join(RECIPE_DIR, "chlor_alkali.json")
WATER = os.path.join(RECIPE_DIR, "electrolysis_water.json")
TAG_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                       "unit_operations", "tags", "item")
ANODE_TAG = os.path.join(TAG_DIR, "anode.json")
CATHODE_TAG = os.path.join(TAG_DIR, "cathode.json")
REFINING = os.path.join(RECIPE_DIR, "electrolytic_copper.json")
GRAPHITE = "unit_operations:graphite_electrode"

GAS_TYPE = "unit_operations:electrolysis_gas"
POOL_ALIASES = [u"电解水",        # water electrolysis
                u"氯碱工业"]   # chlor-alkali industry


def read(path):
    if not os.path.isfile(path):
        return None
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def load_json(path):
    txt = read(path)
    return json.loads(txt) if txt is not None else None


def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    return re.sub(r"//[^\n]*", " ", src)


def role_before(src, needle):
    """The RecipeIngredientRole of the addSlot(...) immediately before `needle`."""
    idx = src.find(needle)
    if idx < 0:
        return None
    m = None
    for m in re.finditer(r"addSlot\(\s*RecipeIngredientRole\.(\w+)", src[:idx]):
        pass
    return m.group(1) if m else None


# --------------------------------------------------------------------------
# checks -- each returns (ok: bool, detail: str)
# --------------------------------------------------------------------------
def c1_recipes(_files=None):
    ca, ew = load_json(CHLOR), load_json(WATER)
    if ca is None or ew is None:
        return False, "recipe JSON missing (chlor_alkali=%s water=%s)" % (ca is not None, ew is not None)
    bad = []

    def want(cond, msg):
        if not cond:
            bad.append(msg)

    want(ca.get("type") == GAS_TYPE, "chlor_alkali type")
    want(ca.get("anode_gas") == "unit_operations:chlorine", "chlor_alkali anode")
    want(ca.get("cathode_gas") == "unit_operations:hydrogen", "chlor_alkali cathode")
    want(ca.get("byproduct") == "unit_operations:sodium_hydroxide_solution",
         "chlor_alkali byproduct")
    # 🔴 2026-12-26：hydrogen_rich 开关已删，产气比例改由 JSON 的 *_gas_amount 表达。
    want(ca.get("anode_gas_amount") == ca.get("cathode_gas_amount"),
         "chlor_alkali must be Cl2:H2 = 1:1")

    want(ew.get("type") == GAS_TYPE, "electrolysis_water type")
    want(ew.get("anode_gas") == "unit_operations:oxygen", "water anode")
    want(ew.get("cathode_gas") == "unit_operations:hydrogen", "water cathode")
    want("byproduct" not in ew, "water must have no byproduct")
    want(isinstance(ew.get("cathode_gas_amount"), int)
         and isinstance(ew.get("anode_gas_amount"), int)
         and ew.get("cathode_gas_amount") == 2 * ew.get("anode_gas_amount"),
         "water must be H2:O2 = 2:1 (H2-rich)")

    return (not bad, "; ".join(bad) if bad else
            "both gas recipes present: NaCl->Cl2+H2(+NaOH), water->O2+H2 (H2-rich by amounts)")


def c2_wiring(_files=None):
    mr = strip_comments(read(MODRECIPES) or "")
    cat = strip_comments(read(CATEGORY) or "")
    pl = strip_comments(read(PLUGIN) or "")
    bad = []
    if 'RECIPE_TYPES.register("electrolysis_gas"' not in mr:
        bad.append("ModRecipes does not register the electrolysis_gas recipe type")
    if 'RECIPE_SERIALIZERS.register("electrolysis_gas"' not in mr:
        bad.append("ModRecipes does not register the electrolysis_gas serializer")
    m = re.search(r'RecipeType\.create\(UnitOperations\.MODID,\s*"([^"]+)"', cat)
    tid = m.group(1) if m else None
    if tid != "electrolysis_gas":
        bad.append("category RecipeType id is %r, expected electrolysis_gas" % tid)
    if "ModRecipes.ELECTROLYSIS_GAS.get()" not in pl:
        bad.append("plugin does not collect ModRecipes.ELECTROLYSIS_GAS from the manager")
    return (not bad, "; ".join(bad) if bad else
            "category id == ModRecipes id == JSON type == electrolysis_gas; plugin collects it")


def _catalyst_calls():
    pl = strip_comments(read(PLUGIN) or "")
    body = pl.split("registerRecipeCatalysts", 1)
    if len(body) < 2:
        return None
    return re.findall(r"addRecipeCatalyst\((.*?)\);", body[1], re.S)


def c3_catalysts(_files=None):
    calls = _catalyst_calls()
    if calls is None:
        return False, "registerRecipeCatalysts not found in the plugin"
    bad = []

    def has(item, cat):
        return any(item in c and cat in c for c in calls)

    if not has("ELECTROLYSIS_POOL_TERMINAL_ITEM", "ElectrolysisGasCategory"):
        bad.append("the electrolysis pool terminal is NOT a catalyst of ElectrolysisGasCategory")
    if not has("ELECTROLYSIS_POOL_TERMINAL_ITEM", "ElectrolysisRefiningCategory"):
        bad.append("the electrolysis pool terminal is NOT a catalyst of ElectrolysisRefiningCategory")
    if not has("GAS_BOTTLE", "ElectrolysisGasCategory"):
        bad.append("the gas bottle is NOT a catalyst of ElectrolysisGasCategory")
    return (not bad, "; ".join(bad) if bad else
            "%d catalysts: pool->refining+gas, bottle->gas (and litho)" % len(calls))


def c4_mixed_not_lookup(_files=None):
    """Mixed gas must be absent from the gas page and in no lookup-able role anywhere.

    Ruling (2026-10-05): "mixed gas must not be lookup-able as a recipe".  After the
    follow-up ruling the electrolysis page no longer shows mixed gas at all (its
    products are drawn as the two pure gases), so the strong form of the check is:
    no JEI category may put MIXED_GAS in an INPUT / OUTPUT / CATALYST slot.
    """
    bad = []
    for path in CATEGORY_FILES:
        src = strip_comments(read(path) or "")
        for m in re.finditer(r"addSlot\(\s*RecipeIngredientRole\.(\w+)(.*?);", src, re.S):
            role, chain = m.group(1), m.group(2)
            if "MIXED_GAS" in chain and role in ("INPUT", "OUTPUT", "CATALYST"):
                bad.append("%s: mixed gas sits in an %s slot"
                           % (os.path.basename(path), role))
    gas = strip_comments(read(CATEGORY) or "")
    if "MIXED_GAS" in gas:
        bad.append("ElectrolysisGasCategory still references MIXED_GAS")
    return (not bad, "; ".join(bad) if bad else
            "mixed gas appears in no INPUT/OUTPUT/CATALYST slot of any category")


def c8_pure_gases_are_outputs(_files=None):
    """Chlorine / hydrogen / oxygen must reach JEI as OUTPUT-role products.

    The single source of the drawn gases is the recipe object itself
    (recipe.anodeGas() / recipe.cathodeGas()) -- not a literal in the category.
    """
    cat = strip_comments(read(CATEGORY) or "")
    bad = []
    for call, name in (("recipe.anodeGas()", "anode gas"),
                       ("recipe.cathodeGas()", "cathode gas")):
        role = role_before(cat, call)
        if role != "OUTPUT":
            bad.append("%s is not an OUTPUT slot (role=%s)" % (name, role))
    gases = set()
    for path in (CHLOR, WATER):
        r = load_json(path) or {}
        gases.add(r.get("anode_gas"))
        gases.add(r.get("cathode_gas"))
    want = {"unit_operations:chlorine", "unit_operations:hydrogen", "unit_operations:oxygen"}
    if gases != want:
        bad.append("recipe anode/cathode gases are %s, expected the three pure gases"
                   % sorted(gases))
    return (not bad, "; ".join(bad) if bad else
            "recipe.anodeGas()/cathodeGas() are OUTPUT slots; recipes cover "
            "chlorine + hydrogen + oxygen")


def c9_electrolyte_is_input(_files=None):
    """The electrolyte must be an INPUT-role ingredient so U (uses) finds the page.

    The user's ask #2: "sodium chloride solution / water -> press U -> the recipe".
    JEI indexes per role, so this only works while the slot really is INPUT.
    """
    cat = strip_comments(read(CATEGORY) or "")
    role = role_before(cat, "addFluidStack(stack.getFluid()")
    if role != "INPUT":
        return False, "the electrolyte slot role is %s, expected INPUT" % role
    fluids = set()
    for path in (CHLOR, WATER):
        r = load_json(path) or {}
        f = (r.get("electrolyte") or {}).get("fluid")
        if f:
            fluids.add(f)
    return (True, "electrolyte is an INPUT slot; recipes consume %s (press U on them)"
            % sorted(fluids))


def c10_electrode_slots(_files=None):
    """The gas page must DRAW the electrode gate (user ruling 2026-10-06).

    "Chlor-alkali and water electrolysis MUST have electrodes to run" -- so the JEI
    page has to show the two electrode slots; otherwise a player reading the page
    never learns that the machine needs them.  The slot content must come from the
    recipe object (recipe.electrodes()), never from a literal in the category.
    """
    cat = strip_comments(read(CATEGORY) or "")
    bad = []
    for call, name in (("recipe.electrodes().anode()", "anode electrode"),
                       ("recipe.electrodes().cathode()", "cathode electrode")):
        role = role_before(cat, call)
        if role != "INPUT":
            bad.append("%s is not drawn in an INPUT slot (role=%s)" % (name, role))
    return (not bad, "; ".join(bad) if bad else
            "recipe.electrodes().anode()/cathode() are INPUT slots on the gas page")


def c11_electrode_gate(_files=None):
    """The gate itself: recipe JSON + the two item tags (data level).

    * both gas recipes declare electrodes.anode == #unit_operations:anode and
      electrodes.cathode == #unit_operations:cathode (so BOTH sockets are required);
    * graphite_electrode is a NEUTRAL electrode -> it must be a member of BOTH tags;
    * the copper refining pair is untouched: the refining JSON still names
      unit_operations:copper_anode directly (it was never a tag member) and
      copper_cathode still sits in #unit_operations:cathode.
    """
    bad = []

    def tag_values(path):
        txt = read(path) or ""
        return set(re.findall(r'"(unit_operations:[a-z0-9_]+)"', txt))

    anode_tag = tag_values(ANODE_TAG)
    cathode_tag = tag_values(CATHODE_TAG)

    for path in (CHLOR, WATER):
        r = load_json(path) or {}
        el = r.get("electrodes") or {}
        if (el.get("anode") or {}).get("tag") != "unit_operations:anode":
            bad.append("%s: electrodes.anode is %r, expected the #unit_operations:anode tag"
                       % (os.path.basename(path), el.get("anode")))
        if (el.get("cathode") or {}).get("tag") != "unit_operations:cathode":
            bad.append("%s: electrodes.cathode is %r, expected the #unit_operations:cathode tag"
                       % (os.path.basename(path), el.get("cathode")))
    if GRAPHITE not in anode_tag:
        bad.append("graphite_electrode is missing from #unit_operations:anode.json")
    if GRAPHITE not in cathode_tag:
        bad.append("graphite_electrode is missing from #unit_operations:cathode.json")
    refining = read(REFINING) or ""
    if '"unit_operations:copper_anode"' not in refining:
        bad.append("the refining recipe no longer names unit_operations:copper_anode directly")
    if "unit_operations:copper_cathode" not in cathode_tag:
        bad.append("copper_cathode fell out of the #unit_operations:cathode tag")
    return (not bad, "; ".join(bad) if bad else
            "both recipes gate on #anode+#cathode; graphite sits in BOTH tags; "
            "the copper pair is unchanged")


def c5_mixed_no_info(_files=None):
    pl = strip_comments(read(PLUGIN) or "")
    bad = []
    if "INFO_MIXED_GAS" in pl:
        bad.append("INFO_MIXED_GAS is still declared in the plugin")
    if re.search(r"addIngredientInfo\(\s*new FluidStack\(ModFluids\.MIXED_GAS", pl):
        bad.append("the plugin still registers a JEI info page for mixed gas")
    for fn in ("zh_cn.json", "en_us.json"):
        d = load_json(os.path.join(LANG_DIR, fn)) or {}
        for k in ("jei.unit_operations.info.mixed_gas.1",
                  "jei.unit_operations.info.mixed_gas.2"):
            if k in d:
                bad.append("%s still has the dead key %s" % (fn, k))
    return (not bad, "; ".join(bad) if bad else
            "no mixed-gas JEI info page and no leftover lang keys")


def c6_pure_gas_info(_files=None):
    pl = strip_comments(read(PLUGIN) or "")
    bad = []
    for gas in ("CHLORINE", "HYDROGEN", "OXYGEN"):
        if not re.search(r"addIngredientInfo\(\s*new FluidStack\(ModFluids\.%s" % gas, pl):
            bad.append("no JEI info page for %s" % gas)
    for gas in ("chlorine", "hydrogen", "oxygen"):
        for fn in ("zh_cn.json", "en_us.json"):
            d = load_json(os.path.join(LANG_DIR, fn)) or {}
            for suffix in ("1", "2"):
                k = "jei.unit_operations.info.%s.%s" % (gas, suffix)
                if k not in d:
                    bad.append("%s missing %s" % (fn, k))
    return (not bad, "; ".join(bad) if bad else
            "chlorine / hydrogen / oxygen keep their JEI info pages (EN+ZH keys)")


def c7_pool_aliases(_files=None):
    pl = strip_comments(read(PLUGIN) or "")
    aliases = re.findall(
        r'addAlias\(\s*ModPoolItems\.ELECTROLYSIS_POOL_TERMINAL_ITEM\.get\(\)\s*,\s*"([^"]+)"', pl)
    bad = []
    if not aliases:
        bad.append("no search alias is attached to the electrolysis pool terminal item")
    for need in POOL_ALIASES:
        if need not in aliases:
            bad.append("the pool is missing the %r alias" % need)
    return (not bad, "; ".join(bad) if bad else
            "pool carries process-name aliases %s -> search finds the machine" % aliases)


CHECKS = [
    ("C1", "both gas recipes on disk", c1_recipes),
    ("C2", "category id == ModRecipes id == JSON type", c2_wiring),
    ("C3", "pool catalyses the gas page", c3_catalysts),
    ("C4", "mixed gas is not a lookup target", c4_mixed_not_lookup),
    ("C5", "mixed gas has no JEI info page", c5_mixed_no_info),
    ("C6", "pure gases keep their info pages", c6_pure_gas_info),
    ("C7", "process names alias onto the pool", c7_pool_aliases),
    ("C8", "chlorine/hydrogen/oxygen are OUTPUT products", c8_pure_gases_are_outputs),
    ("C9", "electrolyte is an INPUT (U finds the page)", c9_electrolyte_is_input),
    ("C10", "the gas page draws the electrode slots", c10_electrode_slots),
    ("C11", "both recipes gate on both electrodes", c11_electrode_gate),
]

# Real bug per check -> (path, find, replace_with).  Used by --inject only.
# All anchors are single-source substrings (count must be exactly 1).
INJECTIONS = {
    # NOTE: mutate the recipe TYPE, not a gas, so this cannot also trip C8
    # (which reads the anode/cathode gases out of the same two JSONs).
    "C1": (CHLOR,
           '"type": "unit_operations:electrolysis_gas"',
           '"type": "unit_operations:electrolysis_gas_x"'),
    "C2": (CATEGORY,
           'RecipeType.create(UnitOperations.MODID, "electrolysis_gas"',
           'RecipeType.create(UnitOperations.MODID, "electrolysis_gas_x"'),
    "C3": (PLUGIN,
           "        registration.addRecipeCatalyst(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(),\n"
           "                ElectrolysisGasCategory.RECIPE_TYPE);\n",
           ""),
    "C4": (CATEGORY,
           "                .addFluidStack(recipe.cathodeGas(), cathodeAmount);",
           "                .addFluidStack(recipe.cathodeGas(), cathodeAmount);\n"
           "        builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X,"
           " JeiCategoryGeometry.rowY(2)).addFluidStack("
           "com.rog.unit_operations.fluid.ModFluids.MIXED_GAS.get(), 1);"),
    "C5": (PLUGIN,
           'Component.translatable(INFO_OXYGEN + ".2"));',
           'Component.translatable(INFO_OXYGEN + ".2"));\n'
           "        registration.addIngredientInfo(new FluidStack(ModFluids.MIXED_GAS.get(), 1),\n"
           "                NeoForgeTypes.FLUID_STACK, Component.literal(\"x\"));"),
    "C6": (PLUGIN,
           "        registration.addIngredientInfo(new FluidStack(ModFluids.HYDROGEN.get(), 1),\n"
           "                NeoForgeTypes.FLUID_STACK,\n"
           '                Component.translatable(INFO_HYDROGEN + ".1"),\n'
           '                Component.translatable(INFO_HYDROGEN + ".2"));\n',
           ""),
    "C7": (PLUGIN,
           u'        registration.addAlias(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(), "电解水");\n',
           ""),
    "C8": (CATEGORY,
           "                .addFluidStack(recipe.anodeGas(), anodeAmount);\n",
           ""),
    "C9": (CATEGORY,
           # NOTE: 2026-10-06 -- the electrolyte slot moved from rowY(0) to rowY(2)
           # (two electrode rows were added above it), so this anchor must name the
           # ELECTROLYTE's row.  rowY(0)/(1) are now the two electrode slots; using
           # rowY(0) here would hit two places and the runner would report a broken
           # anchor instead of a red check.
           "addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(2))",
           "addSlot(RecipeIngredientRole.RENDER_ONLY, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(2))"),
    "C10": (CATEGORY,
            # Knock the anode electrode slot out of the INPUT role: the gate is then
            # invisible/inert in JEI again (single-line anchor -> CRLF-proof).
            "addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(0))",
            "addSlot(RecipeIngredientRole.RENDER_ONLY, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(0))"),
    "C11": (ANODE_TAG,
            # Drop graphite from the ANODE tag -> a graphite electrode can no longer be
            # inserted on the anode side, i.e. the neutral-electrode property is gone.
            # (Single-line anchor: the tag file lists one id per line.)
            '"unit_operations:graphite_electrode"',
            '"unit_operations:copper_cathode"'),
}


def run_all(verbose=True):
    results = []
    for cid, title, fn in CHECKS:
        try:
            ok, detail = fn(None)
        except Exception as exc:                     # a checker that blows up is a FAIL
            ok, detail = False, "checker raised %s: %s" % (type(exc).__name__, exc)
        results.append((cid, title, ok, detail))
        if verbose:
            print("  [%s] %-38s %s  %s" % (cid, title, "PASS" if ok else "FAIL", detail))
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
                original = f.read()
            text = original.decode("utf-8")
            if text.count(find) != 1:
                print("  [%s] anchor broken (%d hits)" % (cid, text.count(find)))
                bad += 1
                continue
            try:
                with io.open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(text.replace(find, repl))
                res = {r[0]: r[2] for r in run_all(verbose=False)}
                red = res[cid] is False
                others = [k for k, v in res.items() if k != cid and v is False]
                print("  [%s] %-38s injected -> %s ; collateral red: %s"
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

    print("=== JEI electrolysis-gas checks ===")
    results = run_all()
    failed = [r for r in results if not r[2]]
    print("")
    print("%d/%d PASS" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
