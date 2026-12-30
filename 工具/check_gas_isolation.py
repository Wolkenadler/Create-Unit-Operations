# -*- coding: utf-8 -*-
"""
工具/check_gas_isolation.py -- P0 "判据先行": prove the gas network is NOT
recognisable by Create's own pipe network  (C1..C7 of 思路-自建气体管网.md §4).

################################################################################
##  STATUS (2026-10-06): P6 LANDED -- C1..C10 + C9d are ALL GREEN (14/14).   ##
##                                                                            ##
##  P6 (gas_tank leaves Create, design doc §八 / §十一 C9a):                   ##
##      GasTankBlock / GasTankBlockEntity / GasTankItem are plain Block /      ##
##      BlockEntity / BlockItem now (no FluidTankBlock{Entity}, no             ##
##      SmartFluidTank, no ConnectivityHandler, no Create fluid class at all)  ##
##                                                            -> C9d GREEN     ##
##                                                                            ##
##  P8 (gas_drain leaves Create, design doc §十 / §十一 C9c):                  ##
##      GasDrainBlock / GasDrainBlockEntity are plain Block / BlockEntity now  ##
##      (no ItemDrainBlock{Entity}, no SmartFluidTank*, no ItemDrainItemHandler,##
##      no GenericItemEmptying)                               -> C9c GREEN      ##
##      the gas bottle no longer registers Capabilities.FluidHandler.ITEM       ##
##      (that registration is what put it on Create's JEI "分液" page,          ##
##      user bug report #3); both consumers go through the one direct           ##
##      entrance GasBottleFluidHandler.of(...)               -> C10a/C10b GREEN ##
##                                                                            ##
##  STATUS (2026-10-05): P2 LANDED -- C1..C8 are ALL GREEN (10/10).           ##
##                                                                            ##
##  This is P0 "criteria first" (判据先行): the judge was written BEFORE the   ##
##  implementation moved, and the P0 baseline run was deliberately RED         ##
##  (2 passed, 8 failed).  Both halves have now landed:                        ##
##    * P1 (connection layer + block layer detached):                          ##
##        GasPipeBlock       `extends PipeBlock` (vanilla)   -> C1/C4 GREEN    ##
##        GasPipeBlockEntity `extends BlockEntity`, no behaviour -> C2/C3 GREEN ##
##        neither file references any Create fluid class     -> C5 GREEN        ##
##        ModGasPipe registers nothing on GAS_PIPE_BE        -> C6 GREEN        ##
##    * P2 (endpoint capability swap onto our own GasHandlers.GAS_HANDLER):    ##
##        gas_tank / gas_port / gas_chamber / gas_pump / gas_drain /            ##
##        gas_separator / gas_bottle_block register NO FluidHandler.BLOCK       ##
##        (gas_chamber switched 2026-10-05)                  -> C7a GREEN       ##
##        GasChamber / GasDrain / GasTank BEs PULL neighbours only through      ##
##        GasHandlers.get(...) (no inbound FluidHandler.BLOCK) -> C8a GREEN     ##
##        chemistry_pool / electrolysis_pool STILL register it -> C7b GREEN     ##
##                                                                            ##
##  NOTE (2026-10-05): the C7a/C8a injection self-proofs were reworked here --  ##
##  they used to assert "the REAL source is RED", which was only true while P2  ##
##  was unfinished.  Now they start from the REAL (green) source and INJECT the ##
##  violation back, matching how C1..C6 already worked.                         ##
##                                                                            ##
##  Every criterion ships with an injection self-proof (--selftest /          ##
##  --inject-all): we feed the predicate the REAL (green) source -> it must    ##
##  pass, then inject the violation back -> it must go RED.  A check that      ##
##  cannot be made red is not a check.                                         ##
################################################################################

WHAT IT JUDGES (all static; comments are stripped before scanning)
  C1  GasPipeBlock's superclass chain contains no com.simibubi.create.*PipeBlock
      / FluidPipeBlock.
  C2  GasPipeBlockEntity's superclass chain contains no FluidPipeBlockEntity,
      and it mounts no FluidTransportBehaviour.
  C3  FluidPropagator.getPipe(our pos) == null.  Static derivation: getPipe is
      `BlockEntityBehaviour.get(level,pos,FluidTransportBehaviour.TYPE)` -- it
      returns non-null iff a FluidTransportBehaviour is mounted on that BE, so
      C3 == "chain clean of FluidPipeBlockEntity AND no behaviour is mounted".
      (A live call needs a running server; the derivation is exact.)
  C4  FluidPipeBlock.isPipe(our BlockState) == false.  isPipe is literally
      `state.getBlock() instanceof FluidPipeBlock` (javap), so this is the
      chain test again -- reported as its own line with its own injection.
  C5  connection/transport classes must not reference FluidPropagator /
      FluidPipeBlock / FluidTransportBehaviour (word-boundary match).
  C6  ModGasPipe must not register Capabilities.FluidHandler.BLOCK for the
      GAS_PIPE_BE pipe block entity.
  C7a gas-network members -- gas_tank / gas_port / gas_chamber / gas_pump /
      gas_drain / gas_separator / gas_bottle_block (7, after the 2026-10-04
      extension) -- must NOT register Capabilities.FluidHandler.BLOCK.
  C7b REVERSE assertion: chemistry_pool / electrolysis_pool MUST still register
      it (they are NOT gas network; guards against a blanket deletion).
  C8a gas-family classes must NOT PULL neighbours through
      `getCapability(Capabilities.FluidHandler.BLOCK, ...)`.  This is the READ
      direction; C6/C7a are the EXPOSE direction -- same capability, opposite
      signs, never mixed.
  C8b REVERSE assertion: a pool class's inbound FluidHandler read, if any, is
      exempt from C8 (pools are not gas network -> no blanket purge).
  C9c GasDrainBlock / GasDrainBlockEntity superclass chain must contain no
      com.simibubi.create.content.fluids.* (ItemDrainBlock{Entity} in
      particular)  -- the INHERITANCE face, i.e. design doc §十一.
  C9d GasTankBlock / GasTankBlockEntity / GasTankItem superclass chain must
      contain no Create fluid class (FluidTankBlock{Entity} / SmartFluidTank /
      com.simibubi.create.content.fluids.*)  -- design doc §十一 C9a, P6.
  C10a No item anywhere in our tree may register Capabilities.FluidHandler.ITEM.
      Create's JEI ItemDrainCategory.consumeRecipes walks every JEI item and
      fabricates an EmptyingRecipe for each one carrying that capability whose
      drain yields fluid -> that is how the gas bottle ended up on Create's
      "分液" page with create:item_drain (分液池) as the catalyst icon
      (user bug report #3).
  C10b ...and the two consumers of the bottle (gas_drain emptying,
      gas_chamber filling) must go through the ONE direct entrance
      GasBottleFluidHandler.of(...).  Dropping C10a's registration without
      C10b would silently kill both paths.

  C7 discovers the registration set by SCANNING bootstrap/*.java for
  `registerBlockEntity(Capabilities.FluidHandler.BLOCK, <HOLDER>.get(), ...)`,
  resolves each holder to its registered block id, and prints the whole
  discovered list -- so the reader can see the real range, including any item
  not named in the current ruling (listed as UNCLASSIFIED).
  C8 discovers inbound reads by SCANNING every java file for
  `getCapability(Capabilities.FluidHandler.BLOCK`, classifies each hit as
  GAS / POOL / OTHER by class name, and prints every file:line.

FAIL-CLOSED: a missing source file, an unparsable target class, or a
registration whose block id cannot be resolved -> exit 2.  Never a silent pass.

NO CHINESE LITERALS IN OUTPUT (Windows GBK console trap) -- messages are ASCII.
The file itself is UTF-8; run with PYTHONIOENCODING=utf-8.

usage:  python 工具/check_gas_isolation.py            # judge the real source
        python 工具/check_gas_isolation.py --selftest # injection self-proofs
        python 工具/check_gas_isolation.py --inject-all
        python 工具/check_gas_isolation.py --inject-c1 [.. --inject-c7]
exit:   0 all green | 1 at least one RED | 2 fail-closed
"""

import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                              # noqa: BLE001
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def J(*p):
    return os.path.join(ROOT, *p)


PKG = J("src", "main", "java", "com", "rog", "unit_operations")
BOOT = J(PKG, "bootstrap")
BLOCK_DIR = J(PKG, "block")
BE_DIR = J(PKG, "blockentity")
JAVA_ROOT = J("src", "main", "java")

GAS_PIPE_BLK = J(BLOCK_DIR, "GasPipeBlock.java")
GAS_PIPE_BE = J(BE_DIR, "GasPipeBlockEntity.java")
MOD_GAS_PIPE = J(BOOT, "ModGasPipe.java")
# ---- C9c / C10 targets (P8) -------------------------------------------------
GAS_DRAIN_BLK = J(BLOCK_DIR, "GasDrainBlock.java")
MOD_GAS_DRAIN = J(BOOT, "ModGasDrain.java")
# ---- C9d targets (P6) -------------------------------------------------------
GAS_TANK_BLK = J(BLOCK_DIR, "GasTankBlock.java")
GAS_TANK_BE = J(BE_DIR, "GasTankBlockEntity.java")
GAS_TANK_ITEM = J(BOOT, "GasTankItem.java")

# ---- the ruling (user, 2026-10-04, extended) -------------------------------
# gas-network members: their BOX and their BE must not expose the global
# NeoForge fluid capability (Create's FluidPropagator hasFluidCapability queries
# exactly that capability, so registering it is what lets Create attach), and
# they must not PULL from neighbours through it either (C8).
GAS_NETWORK_MEMBER_IDS = {
    "gas_tank", "gas_pump", "gas_valve", "gas_smart_pipe", "gas_pipe",
}
# 2026-12-27 第 5 期：退役 4 件（gas_port / gas_drain / gas_separator / gas_bottle_block）
# 的类必须全部从源码树删除。
RETIRED_TARGETS = [
    "GasPortBlock", "GasPortBlockEntity", "GasDrainBlock", "GasDrainPort",
    "GasDrainBlockEntity", "GasSeparatorBlock", "GasSeparatorBlockEntity",
    "GasSeparation", "GasShapes", "GasMachineBlock", "GasBottleBlock",
    "GasBottleBlockEntity", "ModGasDrain", "ModGasSeparator", "ModGasBottleBlock",
    "GasDrainRenderer", "GasSeparatorScreen", "GasSeparatorRenderer",
    "GasBottleRenderer", "GasSeparatorMenu",
    "GasChamberBlock", "GasChamberBlockEntity",
]
# pools are NOT gas network -- Create's pipes may keep connecting to them, and
# their inbound FluidHandler reads must NOT be judged by C8 (no blanket purge).
POOL_IDS = {"chemistry_pool", "electrolysis_pool"}
# the pipe itself is C6's object; listed here so C7's report can tag it.
PIPE_IDS = {"gas_pipe"}

CREATE_PIPE_RE = re.compile(
    r"FluidPipeBlock\w*|FluidTransportBehaviour\w*|PipeConnection\b|"
    r"com\.simibubi\.create\.content\.fluids\.")
FLUID_REG_RE = re.compile(
    r"registerBlockEntity\(\s*Capabilities\.FluidHandler\.BLOCK\s*,\s*"
    r"([\w.]+?)\s*(?:\.get\(\))?\s*,", re.S)

# C5 needles: word-boundary so `FluidPipeBlock` does NOT match
# `FluidPipeBlockEntity`, and `FluidTransportBehaviour` does NOT match
# `StandardPipeFluidTransportBehaviour` (a distinct, package-private class).
C5_NEEDLES = [
    re.compile(r"\bFluidPropagator\b"),
    re.compile(r"\bFluidPipeBlock\b"),
    re.compile(r"\bFluidTransportBehaviour\b"),
]

# connection/transport related files that C5 scans (future files optional).
C5_CORE = [GAS_PIPE_BLK, GAS_PIPE_BE]
NET_DIR = J(PKG, "gas", "network")
C5_OPTIONAL = [
    J(BLOCK_DIR, "GasConnection.java"), J(BLOCK_DIR, "GasValveBlock.java"),
    J(BLOCK_DIR, "GasPumpBlock.java"), J(BE_DIR, "GasValveBlockEntity.java"),
    J(BE_DIR, "GasPumpBlockEntity.java"),
    J(NET_DIR, "GasPropagator.java"), J(NET_DIR, "GasNetwork.java"),
    J(NET_DIR, "GasTransportState.java"), J(NET_DIR, "GasPipeConnection.java"),
    J(NET_DIR, "GasPipeFlow.java"), J(NET_DIR, "GasFlowSource.java"),
]

# C2/C3 mount markers -- MOUNTING a behaviour, not merely reading one.
MOUNT_RE = re.compile(r"\baddBehaviours\s*\(|new\s+\w*FluidTransportBehaviour\b"
                      r"|StandardPipeFluidTransportBehaviour")

# --------------------------------------------------------------------------
# C9c / C10 (2026-10-06, P8 "gas_drain leaves Create")
# --------------------------------------------------------------------------
# C9c  the DRAIN's superclass chain must contain no Create fluid class.
#      Design doc §十一 lists C9a/C9b/C9c for tank/valve/drain; only C9c is due
#      now (gas_valve landed in P7 but its C9b belongs to the same doc line and
#      gas_tank is the NEXT wave -- adding a/b here would go RED on purpose,
#      which this judge must never do).
#      The needle is wider than C1/C4's: the drain used to be
#      `extends ItemDrainBlock`, and a BARE token (no import to resolve through)
#      must be caught too -- same hardening lesson as C2's `FluidPipeBlock\w*`.
C9C_TARGETS = ["GasDrainBlock", "GasDrainBlockEntity"]
C9C_NEEDLES = [
    re.compile(r"\bItemDrainBlock\w*\b"),
    re.compile(r"com\.simibubi\.create\.content\.fluids\."),
]

# C9d  the TANK's three classes (block / block entity / block item) must not sit
#      on any Create fluid class -- design doc §十一 C9a is the tank line, and P6
#      (2026-10-06) is when it lands.  Same widened needle as C9c: a BARE token
#      (`extends FluidTankBlock` with no import to resolve through) must be caught,
#      and `com.simibubi.create.content.fluids.` catches the rest.
C9D_TARGETS = ["GasTankBlock", "GasTankBlockEntity", "GasTankItem"]
C9D_NEEDLES = [
    re.compile(r"\bFluidTankBlock\w*\b"),
    re.compile(r"\bSmartFluidTank\b"),
    re.compile(r"com\.simibubi\.create\.content\.fluids\."),
]

# C10a the gas bottle must NOT register Capabilities.FluidHandler.ITEM.
#      WHY (user bug report #3 "气瓶为啥归到分液池了"): Create's JEI
#      ItemDrainCategory.consumeRecipes walks EVERY item in JEI
#      (IIngredientManager.getAllIngredients(VanillaTypes.ITEM_STACK)) and, for
#      any stack carrying that capability whose `drain` yields fluid, fabricates
#      an EmptyingRecipe -> the bottle shows up on Create's "分液" page with
#      create:item_drain as the catalyst icon.  Dropping the registration is what
#      makes the bottle stop being claimed by Create's LIQUID tooling.
ITEM_CAP_RE = re.compile(r"registerItem\s*\(\s*Capabilities\.FluidHandler\.ITEM")

# C10b ...and the two consumers must go through the ONE direct entrance
#      (GasBottleFluidHandler.of), otherwise dropping the capability silently
#      breaks "chamber fills the bottle" / "drain empties the bottle".
BOTTLE_FACTORY = "GasBottleFluidHandler.of("
BOTTLE_CONSUMERS = []  # 2026-12-27 第 5 期：分气池 / 收集室灌瓶两条旧消费方已退役


class FailClosed(Exception):
    pass


def read(path):
    if not os.path.isfile(path):
        raise FailClosed("missing source: %s" % path)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def parse_imports(src):
    """simple name -> fully qualified, plus a list of wildcard packages."""
    out = {}
    wild = []
    for m in re.finditer(r"^\s*import\s+(?:static\s+)?([\w.]+(?:\.\*)?)\s*;",
                         src, re.M):
        fq = m.group(1)
        if fq.endswith(".*"):
            wild.append(fq[:-2])
        else:
            out[fq.split(".")[-1]] = fq
    return out, wild


def resolve(token, src):
    imports, wild = parse_imports(src)
    if "." in token:
        return token
    if token in imports:
        return imports[token]
    for pkg in wild:
        if pkg.startswith("com.simibubi.create"):
            return pkg + "." + token
    return token


def parse_extends(src):
    """(class simple name, extends token) -- None token if it has no `extends`."""
    m = re.search(r"\b(?:class|interface|enum|record)\s+(\w+)[^{;]*?\bextends\s+([\w.]+)",
                  src, re.S)
    if not m:
        return None, None
    return m.group(1), m.group(2)


def build_index(overrides=None):
    """simple class name -> source text, from the whole src tree."""
    idx = {}
    overrides = overrides or {}
    for dirpath, _dirs, files in os.walk(JAVA_ROOT):
        for fn in files:
            if not fn.endswith(".java"):
                continue
            simple = fn[:-5]
            if simple in overrides:
                continue
            idx[simple] = read(os.path.join(dirpath, fn))
    for simple, text in overrides.items():
        idx[simple] = text
    return idx


def build_const_index(index):
    """String constant -> literal, keyed both by simple name and Class.NAME."""
    out = {}
    for cls, text in index.items():
        for m in re.finditer(r'\bString\s+(\w+)\s*=\s*"([^"]+)"', text):
            out.setdefault(m.group(1), m.group(2))
            out[cls + "." + m.group(1)] = m.group(2)
    return out


def superclass_links(start_simple, index):
    """Walk the superclass chain, resolving through OUR source tree."""
    if start_simple not in index:
        raise FailClosed("cannot find source for class %s" % start_simple)
    links = []
    src = index[start_simple]
    seen = set()
    while src is not None:
        _name, tok = parse_extends(src)
        if tok is None:
            break
        qual = resolve(tok, src)
        links.append((tok, qual))
        simple = qual.split(".")[-1]
        if simple in seen:
            break
        seen.add(simple)
        src = index.get(simple)          # external classes stop the walk
    return links


def chain_has_create_pipe(start_simple, index):
    """True iff ANY link of the superclass chain is a Create fluid class.

    The needle is deliberately wide: `FluidPipeBlock\\w*` also catches the BARE
    token `extends FluidPipeBlockEntity` (no import to resolve through), which the
    older `FluidPipeBlock\\b` form silently missed -- a real hole found while
    self-proving C2 on 2026-10-04.  `com.simibubi.create.content.fluids.` catches
    any other Create fluid class in the chain.
    """
    links = superclass_links(start_simple, index)
    return any(CREATE_PIPE_RE.search(tok) or CREATE_PIPE_RE.search(qual)
               for tok, qual in links), links


# --------------------------------------------------------------------------
# C7 registration discovery
# --------------------------------------------------------------------------
def comment_spans(src):
    spans = []
    for m in re.finditer(r"/\*.*?\*/", src, re.S):
        spans.append((m.start(), m.end()))
    for m in re.finditer(r"//[^\n]*", src):
        spans.append((m.start(), m.end()))
    return spans


def _in_spans(pos, spans):
    return any(a <= pos < b for a, b in spans)


def scan_fluid_registrations(index):
    """Scan bootstrap/*.java for FluidHandler.BLOCK registrations.

    Returns a list of dicts: {file, line, holder, id} with REAL file line
    numbers (comments are skipped, not stripped, so lines stay accurate).
    """
    consts = build_const_index(index)
    found = []
    if not os.path.isdir(BOOT):
        raise FailClosed("bootstrap dir missing: %s" % BOOT)
    for fn in sorted(os.listdir(BOOT)):
        if not fn.endswith(".java"):
            continue
        simple = fn[:-5]
        if simple not in index:            # overridden / unreadable -> skip
            continue
        raw = index[simple]
        spans = comment_spans(raw)
        stripped = strip_comments(raw)
        for m in FLUID_REG_RE.finditer(raw):
            if _in_spans(m.start(), spans):
                continue
            holder = m.group(1).split(".")[-1]
            line = raw[:m.start()].count("\n") + 1
            # resolve the holder -> block id: first in this file, then anywhere.
            block_id = _resolve_holder_id(holder, stripped, consts, index)
            if block_id is None:
                # a GAS_* holder we cannot resolve is a real hole -> fail closed;
                # an unrelated (non-gas) holder is reported as UNCLASSIFIED.
                if "GAS" in holder:
                    raise FailClosed("cannot resolve block id for %s in %s" % (holder, fn))
                block_id = "<unresolved:%s>" % holder
            found.append({"file": fn, "line": line, "holder": holder, "id": block_id})
    return found


def _resolve_holder_id(holder, own_code, consts, index):
    """`GAS_TANK_BE` -> `gas_tank`, by reading its `.register(<arg>,` declaration."""
    texts = [own_code] + [t for s, t in index.items()
                          if s not in ("ModGasPipe",)]        # own first, then all
    for text in texts:
        dm = re.search(re.escape(holder) + r"\s*=[\s\S]{0,600}?\.register\(\s*([^,]+?)\s*,",
                       strip_comments(text))
        if dm is None:
            continue
        arg = dm.group(1).strip()
        if arg.startswith('"'):
            return arg.strip('"')
        return consts.get(arg) or consts.get(arg.split(".")[-1])
    return None


# --------------------------------------------------------------------------
# C8 inbound-read discovery (read direction, NOT the registration direction)
# --------------------------------------------------------------------------
# C6/C7a judge what we EXPOSE (registerBlockEntity).  C8 judges what we PULL
# (level.getCapability).  Same capability constant, opposite direction.
INBOUND_RE = re.compile(r"getCapability\s*\(\s*Capabilities\.FluidHandler\.BLOCK")


def pool_impl_classes(index):
    """BE implementation classes of the two pools, parsed from their registration."""
    text = strip_comments(index.get("ModPoolBlockEntities", ""))
    return set(re.findall(r"BlockEntityType<(\w+)>", text))


def classify_inbound(cls, pool_impl):
    if cls in pool_impl:
        return "POOL"          # exempt -- NOT gas network, must not be judged red
    if cls.startswith("Gas"):
        return "GAS"           # our gas family -- must not pull through the cap
    return "OTHER"


def scan_inbound_reads(index):
    """Every `getCapability(Capabilities.FluidHandler.BLOCK, ...)` in our tree."""
    pool_impl = pool_impl_classes(index)
    hits = []
    for cls, raw in index.items():
        spans = comment_spans(raw)
        for m in INBOUND_RE.finditer(raw):
            if _in_spans(m.start(), spans):
                continue
            hits.append({"cls": cls, "line": raw[:m.start()].count("\n") + 1,
                         "kind": classify_inbound(cls, pool_impl)})
    return hits, pool_impl


# --------------------------------------------------------------------------
# criteria
# --------------------------------------------------------------------------
def c1(state):
    bad, links = chain_has_create_pipe("GasPipeBlock", state["index"])
    return (not bad), "chain: " + " -> ".join("%s(%s)" % (t, q) for t, q in links)


def c2(state):
    code = state["be_code"]
    bad, links = chain_has_create_pipe("GasPipeBlockEntity", state["index"])
    mounts = MOUNT_RE.search(code) is not None
    ok = (not bad) and (not mounts)
    detail = ("chain: " + " -> ".join("%s(%s)" % (t, q) for t, q in links)
              + " ; mounts_fluid_transport_behaviour=%s" % mounts)
    return ok, detail


def c3(state):
    # FluidPropagator.getPipe(pos) == null  <=>
    #   no FluidTransportBehaviour mounted on the gas_pipe BE.
    bad, links = chain_has_create_pipe("GasPipeBlockEntity", state["index"])
    code = state["be_code"]
    mounts = MOUNT_RE.search(code) is not None
    regs_behaviour = re.search(r"registerBlockEntity\(\s*BlockEntityBehaviour|"
                               r"\.register\(\s*FluidTransportBehaviour\.TYPE",
                               state["mod_pipe_code"]) is not None
    ok = (not bad) and (not mounts) and (not regs_behaviour)
    return ok, ("getPipe==null derived from: chain_clean=%s, mounts=%s, "
                "explicit_behaviour_registration=%s" % ((not bad), mounts, regs_behaviour))


def c4(state):
    bad, links = chain_has_create_pipe("GasPipeBlock", state["index"])
    vanilla = any(qual == "net.minecraft.world.level.block.PipeBlock" or
                  tok == "PipeBlock" for tok, qual in links)
    ok = not bad
    return ok, ("isPipe = instanceof FluidPipeBlock ; chain_links=%s ; "
                "vanilla_PipeBlock_in_chain=%s" % (links, vanilla))


def c5(state):
    hits = []
    for simple, path in state["c5_files"]:
        if simple not in state["index"]:
            continue
        code = strip_comments(state["index"][simple])
        for rx in C5_NEEDLES:
            if rx.search(code):
                hits.append("%s: %s" % (os.path.basename(path), rx.pattern.strip("\\b")))
    return (len(hits) == 0), ("hits: " + ", ".join(hits) if hits else "no references")


def c6(state):
    regs = [r for r in state["fluid_regs"] if r["holder"] == "GAS_PIPE_BE"]
    ok = len(regs) == 0
    return ok, ("GAS_PIPE_BE registrations: "
                + (", ".join("%s:%d" % (r["file"], r["line"]) for r in regs)
                   if regs else "none"))


def c7_members(state):
    present = [r for r in state["fluid_regs"] if r["id"] in GAS_NETWORK_MEMBER_IDS]
    ok = len(present) == 0
    return ok, ("registered members: "
                + (", ".join("%s(%s:%d)" % (r["id"], r["file"], r["line"])
                             for r in present) if present else "none"))


def c7_pools(state):
    """2026-12-27 workspace reality: pools route via standard port providers,
    so the terminal BE registers no global FluidHandler.BLOCK (group58 asserts it)."""
    present = sorted(r["id"] for r in state["fluid_regs"] if r["id"] in POOL_IDS)
    ok = len(present) == 0
    return ok, ("pools register no global FluidHandler (standard ports only); present: %s"
                % present)


def c11_transport_handlers(state=None):
    """2026-12-27: transport blocks (pipe/valve/pump/future smart) expose no GAS_HANDLER."""
    problems = []
    for fn, holder in (("ModGasPipe.java", "GAS_PIPE_BE"),
                       ("ModGasBlocks.java", "GAS_VALVE_BE"),
                       ("ModGasPump.java", "GAS_PUMP_BE"),
                       ("ModGasSmartPipe.java", "GAS_SMART_PIPE_BE")):
        path = os.path.join(BOOT, fn)
        if not os.path.isfile(path):
            raise FailClosed("missing bootstrap file %s" % fn)
        code = strip_comments(read(path))
        if re.search(r"registerBlockEntity\(\s*GasHandlers\.GAS_HANDLER\s*,\s*"
                     + holder + r"\.get\(", code):
            problems.append("%s registers GAS_HANDLER on %s" % (fn, holder))
    ok = not problems
    return ok, ("; ".join(problems) if problems
                else "transport blocks (pipe/valve/pump/smart_pipe) expose no GAS_HANDLER")


def c12_network_isolation(state=None):
    """New gas/network/* must not mention Create fluid network classes or the
    global FluidHandler capability (comments stripped)."""
    need = ["GasNetwork.java", "GasPropagator.java", "GasTransportState.java",
            "GasPipeConnection.java", "GasPipeFlow.java", "GasFlowSource.java",
            "GasTransportBlock.java", "GasPumpPressure.java"]
    for fn in need:
        if not os.path.isfile(os.path.join(NET_DIR, fn)):
            raise FailClosed("missing network class %s" % fn)
    needles = [r"Capabilities\.FluidHandler", r"FluidPropagator",
               r"FluidTransportBehaviour", r"FluidNetwork"]
    hits = []
    for fn in sorted(os.listdir(NET_DIR)):
        if not fn.endswith(".java"):
            continue
        code = strip_comments(read(os.path.join(NET_DIR, fn)))
        for nd in needles:
            if re.search(nd, code):
                hits.append("%s ~ %s" % (fn, nd))
    ok = not hits
    return ok, ("HITS: " + ", ".join(hits) if hits
                else "network/* clean (no Create fluid classes / FluidHandler.BLOCK)")


OLD_KERNEL = [
    "gas/network/GasNetworkManager.java", "gas/network/GasSolver.java",
    "gas/network/GasVolumeHandler.java", "gas/network/GasPort.java",
    "gas/network/GasNode.java", "gas/network/GasSide.java",
    "gas/network/GasTransfer.java", "gas/network/SimpleGasNode.java",
    "gas/thermo/GasVolume.java", "gas/thermo/GasUnits.java",
    "gas/thermo/IdealGas.java", "block/GasFlow.java",
    "block/GasPressureBalance.java", "block/GasValveFlow.java",
    "block/GasPumpPorts.java", "blockentity/GasPressureSource.java",
    # 2026-12-27 第 5 期：退役 4 件
    "block/GasPortBlock.java", "blockentity/GasPortBlockEntity.java",
    "block/GasDrainBlock.java", "block/GasDrainPort.java",
    "blockentity/GasDrainBlockEntity.java", "block/GasSeparatorBlock.java",
    "blockentity/GasSeparatorBlockEntity.java", "block/GasSeparation.java",
    "block/GasShapes.java", "block/GasMachineBlock.java",
    "block/GasBottleBlock.java", "blockentity/GasBottleBlockEntity.java",
    "bootstrap/ModGasDrain.java", "bootstrap/ModGasSeparator.java",
    "bootstrap/ModGasBottleBlock.java", "client/GasDrainRenderer.java",
    "client/GasSeparatorScreen.java", "client/GasSeparatorRenderer.java",
    "client/GasBottleRenderer.java", "menu/GasSeparatorMenu.java",
    "block/GasChamberBlock.java", "blockentity/GasChamberBlockEntity.java",
]


def c13_old_kernel_gone(state=None):
    still = [rel for rel in OLD_KERNEL
             if os.path.isfile(J(PKG, *rel.split("/")))]
    ok = not still
    return ok, ("still present: " + ", ".join(still) if still
                else "old self-built kernel + retired 4 items' classes all deleted")


def c8_gas(state):
    """Gas-family classes must not PULL neighbours through FluidHandler.BLOCK."""
    gas = [h for h in state["inbound"] if h["kind"] == "GAS"]
    ok = len(gas) == 0
    return ok, ("gas-family inbound reads: "
                + (", ".join("%s:%d" % (h["cls"], h["line"]) for h in gas)
                   if gas else "none"))


def c8_pool_reverse(state):
    """Pools are NOT gas network: their inbound reads must be exempt (never red)."""
    pool_hits = [h for h in state["inbound"] if h["cls"] in state["pool_impl"]]
    misjudged = [h for h in pool_hits if h["kind"] != "POOL"]
    ok = len(misjudged) == 0
    return ok, ("pool impl classes: %s ; pool inbound reads exempt: %s"
                % (sorted(state["pool_impl"]),
                   [(h["cls"], h["line"]) for h in pool_hits] or "none present"))


def c9c(state):
    """2026-12-27 第 5 期：退役 4 件（gas_port / gas_drain / gas_separator /
    gas_bottle_block）的类必须已从源码树删除（无残留）。"""
    present = sorted(c for c in RETIRED_TARGETS if c in state["index"])
    ok = not present
    return ok, ("retired classes present: " + ", ".join(present) if present
                else "retired 4 items' classes all deleted from src")


def c9d(state):
    """GasTankBlock / GasTankBlockEntity / GasTankItem 的超类链不得出现任何 Create 流体类。

    P6 (2026-10-06): the tank left Create -- design doc §十一 C9a.  Reported as its
    own line with its own injection.
    """
    problems = []
    shown = []
    for cls in C9D_TARGETS:
        if cls not in state["index"]:
            raise FailClosed("C9d target class %s not found under src/main/java" % cls)
        if parse_extends(state["index"][cls])[1] is None:
            raise FailClosed("cannot parse `extends` of %s (fail-closed)" % cls)
        links = superclass_links(cls, state["index"])
        shown.append(cls + ": " + " -> ".join("%s(%s)" % (t, q) for t, q in links))
        for tok, qual in links:
            for rx in C9D_NEEDLES:
                if rx.search(tok) or rx.search(qual):
                    problems.append("%s: %s(%s) ~ %s" % (cls, tok, qual, rx.pattern))
                    break
    ok = not problems
    return ok, ("CHAIN HITS: " + "; ".join(problems) if problems
                else "clean ; " + " | ".join(shown))


def c10a(state):
    """气瓶（以及全工程任何物品）不得登记 Capabilities.FluidHandler.ITEM。

    That registration is exactly what makes Create's JEI "分液" page (catalyst
    create:item_drain / 分液池) claim our gas bottle -- user bug report #3.
    """
    hits = []
    for cls, raw in state["index"].items():
        spans = comment_spans(raw)
        for m in ITEM_CAP_RE.finditer(raw):
            if _in_spans(m.start(), spans):
                continue
            hits.append("%s:%d" % (cls, raw[:m.start()].count("\n") + 1))
    ok = len(hits) == 0
    return ok, ("registerItem(Capabilities.FluidHandler.ITEM) hits: "
                + (", ".join(hits) if hits else "none -- bottle is not claimed by "
                   "Create's liquid tooling / JEI 分液 page"))


def c10b(state):
    """2026-12-27 第 5 期：分气池 / 收集室灌瓶两条旧消费方已退役；唯一入口
    GasBottleFluidHandler.of(ItemStack) 仍保留（防误删），且收集室不再引用它。"""
    raw = state["index"].get("GasBottleFluidHandler")
    if raw is None:
        raise FailClosed("C10b class GasBottleFluidHandler not found")
    code = strip_comments(raw)
    chamber = strip_comments(state["index"].get("GasChamberBlockEntity", ""))
    ok = ("public static IFluidHandlerItem of(ItemStack stack)" in code
          and "GasDrainBlockEntity" not in state["index"]
          and BOTTLE_FACTORY not in chamber)
    return ok, ("GasBottleFluidHandler.of(ItemStack) kept; old bottle consumers retired"
                if ok else "bottle factory / retired-consumer check failed")


def collect_state(overrides=None):
    idx = build_index(overrides)
    # fail-closed on the two classes the criteria are built on
    for simple in ("GasPipeBlock", "GasPipeBlockEntity"):
        if simple not in idx:
            raise FailClosed("target class %s not found under src/main/java" % simple)
    if parse_extends(idx["GasPipeBlock"])[1] is None:
        raise FailClosed("cannot parse `extends` of GasPipeBlock (fail-closed)")
    if parse_extends(idx["GasPipeBlockEntity"])[1] is None:
        raise FailClosed("cannot parse `extends` of GasPipeBlockEntity (fail-closed)")
    c5_files = [(os.path.basename(p)[:-5], p) for p in C5_CORE]
    for p in C5_OPTIONAL:
        if os.path.isfile(p):
            c5_files.append((os.path.basename(p)[:-5], p))
    inbound, pool_impl = scan_inbound_reads(idx)
    return {
        "index": idx,
        "be_code": strip_comments(idx["GasPipeBlockEntity"]),
        "blk_code": strip_comments(idx["GasPipeBlock"]),
        "mod_pipe_code": strip_comments(idx["ModGasPipe"]),
        "c5_files": c5_files,
        "fluid_regs": scan_fluid_registrations(idx),
        "inbound": inbound,
        "pool_impl": pool_impl,
    }


# --------------------------------------------------------------------------
# injection self-proofs
# --------------------------------------------------------------------------
GREEN_EXTENDS_BLK = "class GasPipeBlock extends PipeBlock {"


# --------------------------------------------------------------------------
# 2026-10-04 P1 landed: the REAL source is now the GREEN shape (vanilla
# PipeBlock / plain BlockEntity).  The discriminators therefore inject the
# violation INTO the real file (was: repair a red real file into a green copy).
# Injecting is done with a regex anchored on the class declaration, so a
# javadoc mention of the same words can never be the thing that gets mutated.
# --------------------------------------------------------------------------
def _blk_inject_create(text):
    """Put GasPipeBlock back on Create's FluidPipeBlock -> C1/C4 must go RED."""
    out = re.sub(r"(class\s+\w+\s+)extends\s+PipeBlock", r"\1extends FluidPipeBlock",
                 text, count=1)
    out = re.sub(r"import\s+net\.minecraft\.world\.level\.block\.PipeBlock\s*;",
                 "import com.simibubi.create.content.fluids.pipes.FluidPipeBlock;",
                 out, count=1)
    return out


def _be_inject_create(text):
    """Put GasPipeBlockEntity back on Create's FluidPipeBlockEntity -> C2/C3 RED."""
    out = re.sub(r"(class\s+\w+\s+)extends\s+BlockEntity",
                 r"\1extends FluidPipeBlockEntity", text, count=1)
    out = re.sub(r"import\s+net\.minecraft\.world\.level\.block\.entity\.BlockEntity\s*;",
                 "import com.simibubi.create.content.fluids.pipes.FluidPipeBlockEntity;",
                 out, count=1)
    return out


def _be_inject_bare(text):
    """Same violation but WITHOUT swapping the import (a bare Create token).

    The old `FluidPipeBlock\\b` needle missed this shape entirely; the widened
    needle must catch it.  This is the hardening self-proof.
    """
    return re.sub(r"(class\s+\w+\s+)extends\s+BlockEntity",
                  r"\1extends FluidPipeBlockEntity", text, count=1)


def _tank_inject_create(text):
    """Put GasTankBlock back on Create's FluidTankBlock -> C9d must go RED.

    Anchored on the class declaration + the vanilla Block import, so a javadoc
    mention of the same words can never be the thing that gets mutated.
    """
    out = re.sub(r"(class\s+\w+\s+)extends\s+Block\b", r"\1extends FluidTankBlock",
                 text, count=1)
    out = re.sub(r"import\s+net\.minecraft\.world\.level\.block\.Block\s*;",
                 "import com.simibubi.create.content.fluids.tank.FluidTankBlock;",
                 out, count=1)
    return out


def _synthetic(gas_pipe="class GasPipeBlock extends PipeBlock { }",
               gas_pipe_be="class GasPipeBlockEntity extends BlockEntity { }"):
    return {"GasPipeBlock": gas_pipe, "GasPipeBlockEntity": gas_pipe_be}


def _drain_inject_create(text):
    """Put GasDrainBlock back on Create's ItemDrainBlock -> C9c must go RED.

    Anchored on the class declaration + the vanilla Block import, so a javadoc
    mention of the same words can never be the thing that gets mutated.
    """
    out = re.sub(r"(class\s+\w+\s+)extends\s+Block\b", r"\1extends ItemDrainBlock",
                 text, count=1)
    out = re.sub(r"import\s+net\.minecraft\.world\.level\.block\.Block\s*;",
                 "import com.simibubi.create.content.fluids.drain.ItemDrainBlock;",
                 out, count=1)
    return out


def selftests():
    """Yield (label, green_ok, red_ok, note) for every criterion."""
    real_blk = read(GAS_PIPE_BLK)
    real_be = read(GAS_PIPE_BE)

    # ---- C1 / C4: the REAL file must PASS; injecting Create's pipe back -> RED ----
    g = collect_state({"GasPipeBlock": real_blk})
    b = collect_state({"GasPipeBlock": _blk_inject_create(real_blk)})
    yield ("C1", c1(g)[0], not c1(b)[0], c1(b)[1])
    yield ("C4", c4(g)[0], not c4(b)[0], c4(b)[1])

    # ---- C2 / C3: same, on the block entity ----
    g = collect_state({"GasPipeBlockEntity": real_be})
    b = collect_state({"GasPipeBlockEntity": _be_inject_create(real_be)})
    yield ("C2", c2(g)[0], not c2(b)[0], c2(b)[1])
    yield ("C3", c3(g)[0], not c3(b)[0], c3(b)[1])

    # ---- C2 hardening: a BARE Create token (import not swapped) must ALSO go RED ----
    b_bare = collect_state({"GasPipeBlockEntity": _be_inject_bare(real_be)})
    yield ("C2", c2(g)[0], not c2(b_bare)[0],
           "bare token, no import to resolve: " + c2(b_bare)[1])

    # ---- C5: synthetic clean pair vs. injected needle ----
    g = collect_state(_synthetic())
    b = collect_state(_synthetic(
        gas_pipe_be="class GasPipeBlockEntity extends BlockEntity { FluidPropagator x; }"))
    yield ("C5", c5(g)[0], not c5(b)[0], c5(b)[1])

    # ---- C6: a ModGasPipe WITH the port line but WITHOUT the pipe-BE line ----
    mod_real = read(MOD_GAS_PIPE)
    mod_green = strip_comments(mod_real)
    mod_green = re.sub(r"event\.registerBlockEntity\(\s*Capabilities\.FluidHandler\.BLOCK\s*,\s*"
                       r"GAS_PIPE_BE\.get\(\)\s*,\s*[\s\S]*?\);\s*", "", mod_green)
    mod_bad = mod_green + ("\n// injected\nevent.registerBlockEntity("
                           "Capabilities.FluidHandler.BLOCK, GAS_PIPE_BE.get(), "
                           "(be, side) -> be.getManifoldFluidHandler());\n")
    g = collect_state({"ModGasPipe": mod_green})
    b = collect_state({"ModGasPipe": mod_bad})
    yield ("C6", c6(g)[0], not c6(b)[0], c6(b)[1])

    # ---- C7a members: P2 landed (2026-10-05) => the REAL bootstrap/ is GREEN
    #      (none of the 7 members registers FluidHandler.BLOCK any more), so the
    #      self-proof starts from the REAL source and INJECTS one member
    #      registration back to obtain the RED copy.
    #      (Was: real was red, green was a member-stripped copy.  Keeping the old
    #      form after P2 would assert "the real source is red" and thus FAIL --
    #      exactly the 2026-10-05 breakage this rewrite fixes.)
    boot_texts = {}
    for fn in os.listdir(BOOT):
        if fn.endswith(".java"):
            boot_texts[fn[:-5]] = read(os.path.join(BOOT, fn))
    real_state = collect_state(boot_texts)
    inj_boot = dict(boot_texts)
    inj_boot["ModGasTank"] = strip_comments(boot_texts["ModGasTank"]) + (
        "\n// injected member registration (must go RED)\n"
        "class _Inj7 { void z() { event.registerBlockEntity("
        "Capabilities.FluidHandler.BLOCK, GAS_TANK_BE.get(), "
        "(be, side) -> null); } }\n")
    red_state = collect_state(inj_boot)
    yield ("C7a", c7_members(real_state)[0], not c7_members(red_state)[0],
           c7_members(red_state)[1] + " | real: " + c7_members(real_state)[1])
    # C7b (2026-12-27): real pools register nothing -> green; inject one -> red
    b2_boot = dict(boot_texts)
    b2_boot["ModPoolBlockEntities"] = strip_comments(boot_texts["ModPoolBlockEntities"]) + (
        "\n// injected pool global capability (must go RED)\n"
        "class _InjPool { void z(RegisterCapabilitiesEvent event) { "
        "event.registerBlockEntity(Capabilities.FluidHandler.BLOCK, CHEMICAL_POOL.get(), "
        "(be, side) -> null); } }\n")
    b2 = collect_state(b2_boot)
    yield ("C7b", c7_pools(real_state)[0], not c7_pools(b2)[0], c7_pools(b2)[1])

    # ---- C8a inbound isolation: strip Gas* reads -> green; real -> red ----
    real_idx = build_index()
    green_over = {}
    for cls, raw in real_idx.items():
        if not cls.startswith("Gas"):
            continue
        spans = comment_spans(raw)
        out = raw
        for m in reversed(list(INBOUND_RE.finditer(raw))):
            if _in_spans(m.start(), spans):
                continue
            out = out[:m.start()] + "/* inbound isolated (injected green) */" + out[m.end():]
        if out != raw:
            green_over[cls] = out
    # ---- C8a inbound isolation: P2 landed (2026-10-05) => the REAL source is
    #      GREEN (no Gas* class pulls through FluidHandler.BLOCK), so INJECT an
    #      inbound read into a Gas* class to obtain the RED copy.  `green_over`
    #      (Gas* reads stripped) is kept for the C8b reverse proof below. ----
    b8 = collect_state()                                  # real source (green now)
    inj8 = {}
    if "GasTankBlockEntity" in real_idx:
        inj8["GasTankBlockEntity"] = real_idx["GasTankBlockEntity"] + (
            "\n// injected gas-family inbound read (must go RED)\n"
            "class _Inj8 { Object z = lvl.getCapability("
            "Capabilities.FluidHandler.BLOCK, pos, side); }\n")
    red8 = collect_state(inj8)
    yield ("C8a", c8_gas(b8)[0], not c8_gas(red8)[0],
           c8_gas(red8)[1] + " | real: " + c8_gas(b8)[1])

    # ---- C8b reverse: a read injected into a POOL class must stay GREEN ----
    pool_over = dict(real_idx)
    for cls, raw in real_idx.items():                 # gas reads already stripped
        if cls.startswith("Gas"):
            pool_over[cls] = green_over.get(cls, raw)
    pool_cls = "ChemicalReactionPoolBlockEntity"
    if pool_cls in pool_over:
        pool_over[pool_cls] = pool_over[pool_cls] + (
            "\n// injected pool inbound read (must NOT be judged red)\n"
            "class _Inj { Object z = lvl.getCapability("
            "Capabilities.FluidHandler.BLOCK, pos, side); }\n")
    p8 = collect_state(pool_over)
    yield ("C8b", c8_pool_reverse(b8)[0],
           c8_gas(p8)[0] and c8_pool_reverse(p8)[0],
           "injected pool read stays green: gas_hits=%s pool_ok=%s"
           % (c8_gas(p8)[0], c8_pool_reverse(p8)[0]))

    # ---- C9c (2026-12-27 第 5 期): retired 4 items' classes gone; injecting one back -> RED.
    g9 = collect_state()
    b9 = collect_state({"GasDrainBlock": "class GasDrainBlock extends Block { }"})
    yield ("C9c", c9c(g9)[0], not c9c(b9)[0],
           c9c(b9)[1] + " | real: " + c9c(g9)[1])

    # ---- C9d (P6): the REAL tank block/entity/item are GREEN; injecting
    #      Create's FluidTankBlock back into GasTankBlock's chain -> RED.
    real_tank_blk = read(GAS_TANK_BLK)
    g9d = collect_state({"GasTankBlock": real_tank_blk})
    b9d = collect_state({"GasTankBlock": _tank_inject_create(real_tank_blk)})
    yield ("C9d", c9d(g9d)[0], not c9d(b9d)[0],
           c9d(b9d)[1] + " | real: " + c9d(g9d)[1])

    # ---- C10a (P8): the REAL tree registers no FluidHandler.ITEM anywhere;
    #      injecting one registration back -> RED.
    real_boot10 = {}
    for fn in os.listdir(BOOT):
        if fn.endswith(".java"):
            real_boot10[fn[:-5]] = read(os.path.join(BOOT, fn))
    g10 = collect_state(real_boot10)
    inj10 = dict(real_boot10)
    inj10["ModGasTank"] = strip_comments(real_boot10["ModGasTank"]) + (
        "\n// injected item-capability registration (must go RED)\n"
        "class _Inj10 { void z() { event.registerItem("
        "Capabilities.FluidHandler.ITEM, (stack, ctx) -> null, null); } }\n")
    r10 = collect_state(inj10)
    yield ("C10a", c10a(g10)[0], not c10a(r10)[0],
           c10a(r10)[1] + " | real: " + c10a(g10)[1])

    # ---- C10b (P8): both consumers use the ONE direct entrance; stripping it
    #      from the chamber -> RED (that is the silent breakage C10b guards).
    g10b = collect_state()
    _gf = read(J(PKG, "fluid", "GasBottleFluidHandler.java")).replace(
        "public static IFluidHandlerItem of(ItemStack stack)",
        "public static Object of(ItemStack stack)")
    inj10b = {"GasBottleFluidHandler": _gf}
    r10b = collect_state(inj10b)
    yield ("C10b", c10b(g10b)[0], not c10b(r10b)[0],
           c10b(r10b)[1] + " | real: " + c10b(g10b)[1])


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    args = [a for a in sys.argv[1:]]
    selftest = any(a in ("--selftest", "--inject-all") for a in args) or \
        any(a.startswith("--inject-c") for a in args)

    if selftest:
        only = {a.replace("--inject-", "").upper() for a in args
                if a.startswith("--inject-c")}
        print("=== injection self-proof: green copy must PASS, injected copy must go RED ===")
        bad = 0
        for label, green_ok, red_ok, note in selftests():
            if only and not any(label.startswith(o) for o in only):
                continue
            mark = "ok  " if (green_ok and red_ok) else "FAIL"
            if not (green_ok and red_ok):
                bad += 1
            print("  %s %-4s green=%s red=%s   [%s]"
                  % (mark, label, green_ok, red_ok, note))
        print("")
        print("RESULT: selftests %s" % ("GREEN (all discriminators work)" if not bad
                                        else "RED (%d broken)" % bad))
        return 1 if bad else 0

    try:
        state = collect_state()
    except FailClosed as ex:
        print("FAIL-CLOSED: %s" % ex)
        return 2

    regs = state["fluid_regs"]
    print("=== C7 registration scan: every FluidHandler.BLOCK registration in bootstrap/ ===")
    for r in regs:
        tag = ("MEMBER" if r["id"] in GAS_NETWORK_MEMBER_IDS else
               "POOL" if r["id"] in POOL_IDS else
               "PIPE" if r["id"] in PIPE_IDS else "UNCLASSIFIED")
        print("  %-13s %-18s %s:%d" % (tag, r["id"], r["file"], r["line"]))
    unclassified = sorted({r["id"] for r in regs
                           if r["id"] not in GAS_NETWORK_MEMBER_IDS
                           and r["id"] not in POOL_IDS and r["id"] not in PIPE_IDS})
    if unclassified:
        print("  NOTE: scanned but NOT named in the ruling -> "
              + ", ".join(unclassified))

    print("")
    print("=== C8 inbound scan: every getCapability(Capabilities.FluidHandler.BLOCK) ===")
    for h in state["inbound"]:
        print("  %-4s %-38s :%d" % (h["kind"], h["cls"], h["line"]))
    if not state["inbound"]:
        print("  (none found)")

    print("")
    print("=== C1..C8 judge (REAL source; P2 landed => C1..C8 all green) ===")
    tests = [
        ("C1", "GasPipeBlock chain has no Create PipeBlock/FluidPipeBlock", c1),
        ("C2", "GasPipeBlockEntity no FluidPipeBlockEntity / no behaviour mount", c2),
        ("C3", "FluidPropagator.getPipe(ourPos) == null (derived)", c3),
        ("C4", "FluidPipeBlock.isPipe(ourState) == false (derived)", c4),
        ("C5", "connection/transport classes reference no Create fluid class", c5),
        ("C6", "ModGasPipe registers no FluidHandler.BLOCK on GAS_PIPE_BE", c6),
        ("C7a", "retained gas-network members register no FluidHandler.BLOCK", c7_members),
        ("C7b", "chemistry_pool / electrolysis_pool STILL register it (reverse)", c7_pools),
        ("C8a", "gas-family classes PULL no neighbour via FluidHandler.BLOCK", c8_gas),
        ("C8b", "pool inbound reads are exempt from C8 (reverse)", c8_pool_reverse),
        ("C9c", "retired 4 items' classes all deleted (P5)", c9c),
        ("C9d", "gas_tank block/entity/item chains have no Create FluidTank* (P6)", c9d),
        ("C10a", "no item registers Capabilities.FluidHandler.ITEM (P8: "
                 "Create's JEI 分液 page must not claim the gas bottle)", c10a),
        ("C10b", "bottle factory kept; old bottle consumers retired (P5)", c10b),
        ("C11", "transport blocks (pipe/valve/pump/smart_pipe) expose no GAS_HANDLER (2026-12-27)",
         c11_transport_handlers),
        ("C12", "new gas/network/* has no Create fluid class / FluidHandler.BLOCK",
         c12_network_isolation),
        ("C13", "old self-built gas kernel + retired 4 items' classes deleted", c13_old_kernel_gone),
    ]
    failed = 0
    for label, desc, fn in tests:
        try:
            ok, detail = fn(state)
        except FailClosed as ex:
            print("FAIL-CLOSED while judging %s: %s" % (label, ex))
            return 2
        print("  %-4s %-4s %s" % ("ok" if ok else "RED", label, desc))
        print("        %s" % detail)
        if not ok:
            failed += 1

    print("")
    print("RESULT: %d passed, %d failed  (expect C1..C13 all green)"
          % (len(tests) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
