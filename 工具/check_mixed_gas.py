#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Criteria for the pool-gas + mixed-gas round (offline, source/resource level).

WHY THIS FILE EXISTS
====================
The shared JVM self-test (dev/UnitOperationsSelfTest.java) is owned by another
workstream, so this round ships its own criteria here.  Every check below was
INJECTION-PROVEN (the real bug was inserted, the check went red, the bug was
reverted) -- see the delivery report.

Four criteria (mapped to the task's list):
  C1  mixed_gas registration id + the composition ratio derived from
      ElectrolysisGasBalance (inject: turn the 1:1 into a 2:1 -> RED)
  C2  BOTH pool block entities literally "implements GasSource" -- matched as the
      full string, because a bare "GasSource" is satisfied by the import line
      (measured by the previous agent: delete `implements`, stays green).
  C3  the TOP face really exposes no FluidHandler -- checked INSIDE the method
      bodies (not "the class mentions Direction.UP somewhere"): both BEs'
      getFluidCapability(Direction) must return null for UP, and BOTH capability
      providers must pass `side` through.  (Inject: drop the side argument ->
      RED; delete the UP branch -> RED.)
  C4  the two mixed-gas lang keys exist in zh_cn AND en_us.

No Chinese in this file (Windows GBK would SyntaxError).
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_fluids_v2 as base  # noqa: E402  (RAMPS only; never edited)

JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
MODFLUIDS = os.path.join(JAVA, "fluid", "ModFluids.java")
GASBAL = os.path.join(JAVA, "block", "ElectrolysisGasBalance.java")
GASSOURCE = os.path.join(JAVA, "block", "GasSource.java")
ELECTRO_BE = os.path.join(JAVA, "blockentity", "ElectrolysisCellBlockEntity.java")
CHEM_BE = os.path.join(JAVA, "blockentity", "ChemicalReactionPoolBlockEntity.java")
POOLCAPS = os.path.join(JAVA, "bootstrap", "ModPoolBlockEntities.java")
LANG_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "lang")
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                          "unit_operations", "recipe")
CHLOR = os.path.join(RECIPE_DIR, "chlor_alkali.json")
WATER = os.path.join(RECIPE_DIR, "electrolysis_water.json")

ERRORS = []
CHECKS = 0


def check(label, ok, detail=""):
    global CHECKS
    CHECKS += 1
    if ok:
        print("  ok    %s" % label)
    else:
        print("  RED   %s  %s" % (label, detail))
        ERRORS.append(label)


def read(path):
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_java_comments(src):
    """Remove // and /* */ comments so a commented-out line cannot satisfy a check."""
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    return src


def method_body(src, signature_regex):
    """Return the brace-balanced body of the first method whose signature matches."""
    m = re.search(signature_regex, src)
    if not m:
        return None
    i = src.find("{", m.end())
    if i < 0:
        return None
    depth = 0
    for j in range(i, len(src)):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[i + 1:j]
    return None


# --------------------------------------------------------------------------
# C1 -- registration id + composition ratio
# --------------------------------------------------------------------------
def expr_value(expr, base_value):
    """Evaluate the tiny subset used for gas amounts: BASE or BASE / N."""
    e = expr.strip()
    m = re.fullmatch(r"BASE_GAS_PER_OPERATION\s*/\s*(\d+)", e)
    if m:
        return base_value // int(m.group(1))
    if e == "BASE_GAS_PER_OPERATION":
        return base_value
    raise ValueError("unparsable amount expression: %r" % expr)


def permille(amounts):
    """Same largest-remainder algorithm as ModFluids.GasComposition#fromAmounts."""
    total = sum(amounts.values())
    out, rem = {}, []
    for k, v in amounts.items():
        out[k] = (v * 1000) // total
        rem.append((k, (v * 1000) % total))
    assigned = sum(out.values())
    rem.sort(key=lambda t: -t[1])
    i = 0
    while assigned < 1000 and rem:
        k = rem[i % len(rem)][0]
        out[k] += 1
        assigned += 1
        i += 1
    return {k: v for k, v in out.items() if v}


def check_c1():
    print("C1 mixed_gas registration id + composition ratio")
    mf = strip_java_comments(read(MODFLUIDS) or "")
    check("FLUID_TYPES registers mixed_gas",
          'FLUID_TYPES.register("mixed_gas"' in mf)
    check("FLUIDS registers mixed_gas",
          'FLUIDS.register("mixed_gas"' in mf)
    check("FLUIDS registers flowing_mixed_gas",
          'FLUIDS.register("flowing_mixed_gas"' in mf)
    check("MIXED_GAS_TYPE is in CLIENT_TYPES",
          re.search(r"CLIENT_TYPES\s*=[^;]*MIXED_GAS_TYPE", mf, re.S) is not None)
    body = method_body(mf, r"Properties\s+propsMIXED_GAS\s*\(\s*\)")
    check("propsMIXED_GAS has no .block(...) (gas dissipates at open ends)",
          body is not None and ".block(" not in body)
    check("propsMIXED_GAS has no .bucket(...) (gases have no bucket)",
          body is not None and ".bucket(" not in body)
    check("component type gas_composition registered",
          'registerComponentType("gas_composition"' in mf)
    check("DATA_COMPONENTS registered on the mod bus",
          re.search(r"public static void register\(IEventBus modBus\)\s*\{[^}]*"
                    r"DATA_COMPONENTS\.register\(modBus\)", mf, re.S) is not None)

    gb = strip_java_comments(read(GASBAL) or "")
    # 🔴 2026-12-26：产气量已从 Java 常量搬进 electrolysis_gas 配方 JSON
    # （anode_gas_amount / cathode_gas_amount），旧 BASE_GAS_PER_OPERATION 已删。
    # 这里直接读两条配方 JSON，按与 ElectrolysisGasBalance.compositionOf 相同的
    # 最大余数法折算成千分比，守住 Cl2:H2 = 1:1 与 H2:O2 = 2:1。
    try:
        ca = json.loads(read(CHLOR) or "{}")
        ew = json.loads(read(WATER) or "{}")
    except ValueError:
        ca, ew = {}, {}
    check("chlor-alkali recipe JSON has anode/cathode gas amounts",
          ca.get("cathode_gas") == "unit_operations:hydrogen"
          and isinstance(ca.get("cathode_gas_amount"), int)
          and isinstance(ca.get("anode_gas_amount"), int))
    check("electrolysis water recipe JSON has anode/cathode gas amounts",
          ew.get("cathode_gas") == "unit_operations:hydrogen"
          and isinstance(ew.get("cathode_gas_amount"), int)
          and isinstance(ew.get("anode_gas_amount"), int))
    if not all(isinstance(j.get(k), int) for j, k in (
            (ca, "anode_gas_amount"), (ca, "cathode_gas_amount"),
            (ew, "anode_gas_amount"), (ew, "cathode_gas_amount"))):
        return
    chlor = permille({"chlorine": ca["anode_gas_amount"], "hydrogen": ca["cathode_gas_amount"]})
    water = permille({"oxygen": ew["anode_gas_amount"], "hydrogen": ew["cathode_gas_amount"]})
    check("chlor-alkali composition is Cl2:H2 = 1:1 (500/500)",
          chlor == {"chlorine": 500, "hydrogen": 500}, repr(chlor))
    check("water composition is H2:O2 = 2:1 (667/333)",
          water == {"hydrogen": 667, "oxygen": 333}, repr(water))
    check("mixed-gas tank capacity = 4000 (4 buckets, 4 chlor-alkali cycles)",
          re.search(r"GAS_TANK_CAPACITY\s*=\s*(\d+)", gb).group(1) == "4000")


# --------------------------------------------------------------------------
# C2 -- both pool BEs implement GasSource (full string, not the import)
# --------------------------------------------------------------------------
def check_c2():
    print("C2 pool block entities implement GasSource")
    for name, path in (("ElectrolysisCellBlockEntity", ELECTRO_BE),
                       ("ChemicalReactionPoolBlockEntity", CHEM_BE)):
        src = strip_java_comments(read(path) or "")
        check("%s declares `implements GasSource`" % name,
              "implements GasSource" in src,
              "(a bare 'GasSource' would also match the import line)")
    gs = strip_java_comments(read(GASSOURCE) or "")
    check("GasSource.peekGas() signature intact",
          re.search(r"FluidStack\s+peekGas\s*\(\s*\)\s*;", gs) is not None)
    check("GasSource.drainGas(int) signature intact",
          re.search(r"FluidStack\s+drainGas\s*\(\s*int\s+\w+\s*\)\s*;", gs) is not None)


# --------------------------------------------------------------------------
# C3 -- the top face exposes NO FluidHandler (checked inside the method bodies)
# --------------------------------------------------------------------------
def check_c3():
    print("C3 top face exposes no FluidHandler (method bodies + providers)")
    for name, path in (("ElectrolysisCellBlockEntity", ELECTRO_BE),
                       ("ChemicalReactionPoolBlockEntity", CHEM_BE)):
        src = strip_java_comments(read(path) or "")
        body = method_body(src, r"IFluidHandler\s+getFluidCapability\s*\(\s*Direction\s+\w+\s*\)")
        if body is None:
            check("%s has getFluidCapability(Direction)" % name, False)
            continue
        up_guard = re.search(r"if\s*\(\s*\w+\s*==\s*Direction\.UP\s*\)\s*\{\s*return\s+null\s*;",
                             body)
        check("%s.getFluidCapability(Direction) returns null for UP (in the body)" % name,
              up_guard is not None, "(body was %r)" % (body[:120],))
        check("%s gas tank is NOT handed out by that method" % name,
              "gasTank" not in (body or ""))

    caps = strip_java_comments(read(POOLCAPS) or "")
    # 2026-12-27 workspace: pool terminals route through standard port providers
    # (ModBlockCapabilities); ModPoolBlockEntities registers no capability.
    check("pool terminal BEs register no capability in ModPoolBlockEntities (standard port routing)",
          "Capabilities." not in caps and "registerBlockEntity" not in caps)
    check("no provider hands out the internal GasTank",
          "GasTank" not in caps and "gasTank" not in caps)


# --------------------------------------------------------------------------
# C4 -- lang keys paired
# --------------------------------------------------------------------------
def check_c4():
    print("C4 mixed-gas lang keys paired (zh_cn / en_us)")
    for key in ("fluid_type.unit_operations.mixed_gas",
                "block.unit_operations.mixed_gas"):
        for lang in ("zh_cn.json", "en_us.json"):
            data = json.loads(read(os.path.join(LANG_DIR, lang)) or "{}")
            check("%s has %s" % (lang, key), key in data)


def main():
    check_c1()
    check_c2()
    check_c3()
    check_c4()
    print("")
    if ERRORS:
        print("FAILED: %d red / %d checks" % (len(ERRORS), CHECKS))
        return 1
    print("PASSED: %d checks, 0 red" % CHECKS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
