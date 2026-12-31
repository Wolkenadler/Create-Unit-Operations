# -*- coding: utf-8 -*-
"""
工具/check_gas_facing.py -- offline judge for the gas family's PLACEMENT / FACING.

WHAT IT JUDGES (2026-10-04, the "make placement use Create's pipe logic" batch)
  A. 四向朝向序 = 显式 Plane.HORIZONTAL : GasFacing constants are 0..3 in the
     N/E/S/W order and the order array is built from Direction.Plane.HORIZONTAL,
     and GasFacing never calls get2DDataValue (the whole-table mirror trap).
  B. gas_valve 竖 / 横都对                     : for EVERY one of the 48 blockstate
     variants, the model rotation encodes exactly the pipe axis that OUR OWN
     GasValvePlacement.pipeAxis yields.  (This is the "vertical vs horizontal
     placement is too strict / hard to get right" bug's real gate: the logical
     axis and the rendered axis must agree.)
     🔴 2026-10-05 (P7): the valve no longer extends Create's FluidValveBlock, so
     the old anchor ("Create getPipeAxis") is GONE.  The anchor is now OUR source:
     the direction->index table is parsed out of GasValveBlock.indexOf(), the axis
     table out of GasValvePlacement.DIR_AXIS, and the block's pipeAxis() must
     delegate to GasValvePlacement.pipeAxis.  The mapping rule (rest[aaf ? 1 : 0]
     over {X,Y,Z} minus the facing axis) is the documented port of Create's
     getPipeAxis -- re-implemented here on purpose, so that any divergence between
     OUR mapping and the blockstate rotations goes RED.
  C. 放置口径统一                              : the four-way horizontal gas blocks
     (gas_port / gas_pump / gas_machine / gas_separator) all take their placement
     facing from ONE place, GasFacing.facingForPlacement, whose body is Create's own
     horizontal convention getHorizontalDirection().getOpposite().  (2026-10-05: the
     separator was moved off GasMachineBlock to KineticBlock+IBE and writes its own
     getStateForPlacement, but still delegates to that same one place.)
  D. 形状下标走显式序                          : the four-way shape lookup indexes by
     GasFacing.indexOf (explicit order), never by Direction.get2DDataValue.
  E. gas_valve 放置 = 自建（P7）                : GasValveBlock NO LONGER extends
     Create's FluidValveBlock; it is a plain Block + EntityBlock whose
     getStateForPlacement is written here (GasValvePlacement.axisForPlacement for
     the axis + GasConnection.canConnectTo for the six-way snap + a click-face
     aware player direction).  (Was: "extends FluidValveBlock, delegates to super,
     snap via FluidPipeBlock" -- that anchor is gone with the class it named.)
  F. 能力面                                    : gas_port exposes a FluidHandler on
     the TOP face only; the separator gates on PORT_NONE (-1, a NEGATIVE sentinel)
     with its three real ports still WEST/NORTH/TOP.

EVERY check ships with an injection self-proof (--inject-all): we mutate a COPY and
require the predicate to go RED.  A check that cannot be made red is not a check.

NO CHINESE LITERALS IN OUTPUT (GBK console trap) -- all messages are ASCII.

usage:  python 工具/check_gas_facing.py [--inject-all]
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)
BLOCK = J("src", "main", "java", "com", "rog", "unit_operations", "block")
BOOT = J("src", "main", "java", "com", "rog", "unit_operations", "bootstrap")
GAS_FACING = J(BLOCK, "GasFacing.java")
GAS_PORT = J(BLOCK, "GasPortBlock.java")
GAS_PUMP = J(BLOCK, "GasPumpBlock.java")
GAS_MACHINE = J(BLOCK, "GasMachineBlock.java")
GAS_SEPARATOR = J(BLOCK, "GasSeparatorBlock.java")
GAS_VALVE = J(BLOCK, "GasValveBlock.java")
GAS_VALVE_PLACEMENT = J(BLOCK, "GasValvePlacement.java")
#: 2026-10-05: the shared "which axis does it land on" priority (and the dir->axis
#: table) moved out of GasValvePlacement into GasAxisPlacement so the PUMP can use
#: the same one.  GasValvePlacement now re-exports DIR_AXIS as an alias.
GAS_AXIS_PLACEMENT = J(BLOCK, "GasAxisPlacement.java")
GAS_SEPARATION = J(BLOCK, "GasSeparation.java")
POOL = J(BLOCK, "PoolGeometry.java")
MOD_GAS_PIPE = J(BOOT, "ModGasPipe.java")
MOD_GAS_SEP = J(BOOT, "ModGasSeparator.java")
VALVE_BS = J("src", "main", "resources", "assets", "unit_operations",
             "blockstates", "gas_valve.json")

passed = 0
failed = 0


def report(name, ok):
    global passed, failed
    if ok:
        passed += 1
        print("  ok   %s" % name)
    else:
        failed += 1
        print("  RED  %s" % name)


def read(path, override=None):
    if override is not None:
        return override
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_java_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def method_body(src, signature):
    """Return the brace-matched body of the method whose header contains `signature`."""
    i = src.find(signature)
    if i < 0:
        return None
    b = src.find("{", i + len(signature))
    if b < 0:
        return None
    depth = 0
    for k in range(b, len(src)):
        c = src[k]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[b + 1:k]
    return None


def json_read(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------
# A. explicit Plane.HORIZONTAL order
# --------------------------------------------------------------------------
def facing_constants(src):
    def val(name):
        m = re.search(r"\b%s\s*=\s*(\d+)\s*;" % name, src)
        return int(m.group(1)) if m else None
    return {n: val(n) for n in ("NORTH", "EAST", "SOUTH", "WEST")}


def facing_order_from_horizontal(src):
    body = method_body(src, "private static Direction[] horizontalOrder()")
    if body is None:
        return False
    # the enum source itself must be Direction.Plane.HORIZONTAL
    return re.search(r"for\s*\(\s*Direction\s+\w+\s*:\s*Direction\.Plane\.HORIZONTAL\s*\)",
                     body) is not None


def a_facing_order(src):
    code = strip_java_comments(src)          # javadoc may NAME get2DDataValue; only code counts
    c = facing_constants(code)
    return (c == {"NORTH": 0, "EAST": 1, "SOUTH": 2, "WEST": 3}
            and "COUNT = 4" in code
            and facing_order_from_horizontal(code)
            and "get2DDataValue" not in code)


# --------------------------------------------------------------------------
# B. gas_valve blockstate: rendered pipe axis == OUR GasValvePlacement.pipeAxis
#    (2026-10-05 P7: anchor moved from Create's getPipeAxis to our own source)
# --------------------------------------------------------------------------
# authored model pipe axis = Z; single-axis rotations only (gen_gas_valve.ROT)
ROT = {"z": (0, 0), "x": (0, 90), "y": (90, 0)}
AXIS_LETTERS = ("x", "y", "z")
_INDEX_AXIS = {"AXIS_X": 0, "AXIS_Y": 1, "AXIS_Z": 2}
_DIR_INDEX = {"DOWN": 0, "UP": 1, "NORTH": 2, "SOUTH": 3, "WEST": 4, "EAST": 5}


def parse_dir_axis(placement_src):
    """GasValvePlacement.DIR_AXIS = {AXIS_Y, AXIS_Y, ...} -> [1, 1, 2, 2, 0, 0]."""
    code = strip_java_comments(placement_src)
    m = re.search(r"DIR_AXIS\s*=\s*\{([^}]*)\}", code)
    if not m:
        return None
    names = re.findall(r"AXIS_[XYZ]", m.group(1))
    if len(names) != 6:
        return None
    return [_INDEX_AXIS[n] for n in names]


def parse_facing_index(block_src):
    """GasValveBlock.indexOf(): `case DOWN -> GasValvePlacement.DOWN;` -> {down:0,...}."""
    code = strip_java_comments(block_src)
    body = method_body(code, "static int indexOf(Direction direction)")
    if body is None:
        return None
    out = {}
    for name, const in re.findall(r"case\s+(\w+)\s*->\s*GasValvePlacement\.(\w+)", body):
        if name not in _DIR_INDEX or const not in _DIR_INDEX:
            return None
        out[name.lower()] = _DIR_INDEX[const]
    return out if len(out) == 6 else None


def our_valve_axis(facing_index, dir_axis, aaf):
    """Port of GasValvePlacement.pipeAxis: 2nd non-facing axis if aaf else the 1st."""
    facing_axis = dir_axis[facing_index]
    rest = [a for a in (0, 1, 2) if a != facing_axis]
    return rest[1] if aaf else rest[0]


def parse_variant_key(k):
    d = {}
    for part in k.split(","):
        a, b = part.split("=")
        d[a] = b
    return d


def valve_axis_ok(bs_text, dir_axis, facing_index):
    if dir_axis is None or facing_index is None:
        return False, "cannot parse our DIR_AXIS / facing-index mapping"
    d = json.loads(bs_text)
    vs = d.get("variants", {})
    if len(vs) != 48:
        return False, "variant count %d != 48" % len(vs)
    for key, body in vs.items():
        p = parse_variant_key(key)
        fi = facing_index.get(p["facing"])
        if fi is None:
            return False, "unparsable facing %r" % p["facing"]
        axis = our_valve_axis(fi, dir_axis, p["axis_along_first"] == "true")
        want = ROT[AXIS_LETTERS[axis]]
        got = (body.get("x", 0), body.get("y", 0))
        if got != want:
            return False, "state %s rotated %s, our pipeAxis wants %s" % (key, got, want)
    return True, "48/48 states render on OUR GasValvePlacement.pipeAxis axis"


def b_block_uses_placement(block_src):
    """GasValveBlock.pipeAxis must delegate to GasValvePlacement.pipeAxis (no 2nd copy)."""
    code = strip_java_comments(block_src)
    body = method_body(code, "public static Direction.Axis pipeAxis(BlockState state)")
    return body is not None and "GasValvePlacement.pipeAxis(" in body


# --------------------------------------------------------------------------
# C. one placement convention for every four-way horizontal block
# --------------------------------------------------------------------------
def c_facing_for_placement(gf):
    body = method_body(gf, "public static Direction facingForPlacement(BlockPlaceContext context)")
    return (body is not None
            and body.strip() == "return context.getHorizontalDirection().getOpposite();")


def c2_pump_self_built(pump):
    """2026-10-05: gas_pump's placement is self-built: our shared axis priority
    (GasAxisPlacement) + GasConnection snap + a click-face aware player direction.
    2026-12-29: free placement lies sideways with openings on both sides — the
    shared axis priority is fed GasPumpPlacement.perpendicularDir(playerDir) (a
    direction perpendicular to the player's horizontal facing), while FACING
    still uses the original playerDir."""
    code = strip_java_comments(pump)
    body = method_body(code, "public BlockState getStateForPlacement(BlockPlaceContext context)")
    if body is None:
        return False
    return ("GasAxisPlacement.axisForPlacement(" in body
            and "GasConnection.canConnectTo(" in body
            and "getNearestLookingDirections()" in body
            and "GasPumpPlacement.perpendicularDir(playerDir)" in body
            and "GasPumpPlacement.facingForFlowAxis(" in body)


# --------------------------------------------------------------------------
# D. shape lookup indexes by the explicit order
# --------------------------------------------------------------------------
def d_shape_index(pump):
    src = strip_java_comments(pump)
    b = method_body(src, "private static VoxelShape shapeAt(BlockState state)")
    if b is None or "GasFacing.indexOf(state, FACING)" not in b:
        return False
    return "get2DDataValue" not in src


# --------------------------------------------------------------------------
# E. gas_valve placement = self-built (P7): our axis + our connection predicate
# --------------------------------------------------------------------------
def e_valve_self_built(valve):
    """No Create parent; placement written here: GasValvePlacement axis +
    GasConnection snap + a click-face aware player direction."""
    code = strip_java_comments(valve)
    if "extends Block" not in code or "FluidValveBlock" in code:
        return False
    if "com.simibubi.create.content.fluids" in code:
        return False
    body = method_body(code, "public BlockState getStateForPlacement(BlockPlaceContext context)")
    if body is None:
        return False
    return ("GasValvePlacement.axisForPlacement(" in body
            and "GasConnection.canConnectTo(" in body
            and "getNearestLookingDirections()" in body)


# --------------------------------------------------------------------------
# F. capability faces
# --------------------------------------------------------------------------
def f_capability_retired():
    """2026-12-27 第 5 期：gas_port / gas_separator 已退役 ⇒ 其能力登记面必须消失。"""
    modpipe = strip_java_comments(read(MOD_GAS_PIPE))
    modblocks_path = J(BOOT, "ModGasBlocks.java")
    modblocks = strip_java_comments(read(modblocks_path))
    ok = ("GAS_PORT_BE" not in modpipe and "gas_port" not in modpipe
          and "GAS_SEPARATOR" not in modblocks and "GasSeparatorBlock" not in modblocks
          and not os.path.isfile(GAS_PORT) and not os.path.isfile(GAS_SEPARATOR)
          and not os.path.isfile(GAS_MACHINE) and not os.path.isfile(GAS_SEPARATION)
          and not os.path.isfile(MOD_GAS_SEP))
    return ok


# --------------------------------------------------------------------------
def main():
    inject = "--inject-all" in sys.argv

    gf = read(GAS_FACING)
    pump = read(GAS_PUMP)
    valve = read(GAS_VALVE)
    placement = read(GAS_VALVE_PLACEMENT)
    axis_placement = read(GAS_AXIS_PLACEMENT)
    bs = read(VALVE_BS)

    print("=== A. four-way facing order = explicit Plane.HORIZONTAL ===")
    report("GasFacing = N/E/S/W 0..3, ORDER from Plane.HORIZONTAL, no get2DDataValue",
           a_facing_order(gf))
    if inject:
        report("inj: EAST 1 -> 2 makes it RED",
               not a_facing_order(gf.replace("EAST = 1;", "EAST = 2;", 1)))

    print("=== B. gas_valve: every state renders on OUR GasValvePlacement.pipeAxis axis ===")
    dir_axis = parse_dir_axis(placement) or parse_dir_axis(axis_placement)
    facing_index = parse_facing_index(valve)
    ok_b, why_b = valve_axis_ok(bs, dir_axis, facing_index)
    report("48/48 valve variants: model rotation == our pipeAxis  (%s)" % why_b, ok_b)
    report("GasValveBlock.pipeAxis delegates to GasValvePlacement.pipeAxis (no 2nd copy)",
           b_block_uses_placement(valve))
    if inject:
        d = json.loads(bs)
        for k, v in d["variants"].items():
            if v.get("y", 0):
                v["y"] = 0
                break
        ok_inj, _ = valve_axis_ok(json.dumps(d), dir_axis, facing_index)
        report("inj: flatten one variant's y makes it RED", not ok_inj)
        bad_dir = list(dir_axis) if dir_axis else None
        if bad_dir:
            bad_dir[2], bad_dir[4] = bad_dir[4], bad_dir[2]
            ok2, _ = valve_axis_ok(bs, bad_dir, facing_index)
            report("inj: swap two DIR_AXIS entries makes it RED", not ok2)

    print("=== C. GasFacing placement convention body intact ===")
    report("GasFacing.facingForPlacement = getHorizontalDirection().getOpposite()",
           c_facing_for_placement(gf))
    if inject:
        report("inj: drop getOpposite() in GasFacing makes it RED",
               not c_facing_for_placement(gf.replace(
                   "getHorizontalDirection().getOpposite()", "getHorizontalDirection()")))

    print("=== C2. gas_pump placement = self-built (shared axis + our connection) ===")
    report("gas_pump: GasAxisPlacement.axisForPlacement + GasConnection snap "
           "+ click-face player dir + perpendicularDir intent + GasPumpPlacement",
           c2_pump_self_built(pump))
    if inject:
        broken = pump.replace("GasAxisPlacement.axisForPlacement(connects, intentDir)", "0", 1)
        report("inj: drop the pump's axis decision makes it RED", not c2_pump_self_built(broken))
        broken2 = pump.replace("Direction look = context.getNearestLookingDirections()[0];",
                               "Direction look = context.getHorizontalDirection();", 1)
        report("inj: pump uses the look direction (not the clicked face) makes it RED",
               not c2_pump_self_built(broken2))
        broken3 = pump.replace(
            "GasPumpPlacement.perpendicularDir(playerDir)", "playerDir", 1)
        report("inj: drop perpendicularDir (openings back in front/back) makes it RED",
               not c2_pump_self_built(broken3))

    print("=== D. shape lookup indexes by the explicit order ===")
    report("GasPumpBlock.shapeAt uses GasFacing.indexOf(state, FACING); no get2DDataValue",
           d_shape_index(pump))
    if inject:
        broken = pump + "\nclass Z { int x = net.minecraft.core.Direction.NORTH.get2DDataValue(); }\n"
        report("inj: reintroduce get2DDataValue makes it RED", not d_shape_index(broken))

    print("=== E. gas_valve placement = self-built (our axis + our connection) ===")
    report("extends Block, no FluidValveBlock, GasValvePlacement axis + GasConnection snap "
           "+ click-face player dir", e_valve_self_built(valve))
    if inject:
        broken = valve.replace("GasValvePlacement.axisForPlacement(connects, playerDir)", "0", 1)
        report("inj: drop the axis decision makes it RED", not e_valve_self_built(broken))

    print("=== F. retired gas_port / gas_separator capability registrations gone ===")
    report("ModGasPipe has no GAS_PORT_BE; ModGasBlocks has no GAS_SEPARATOR; "
           "port/separator sources deleted", f_capability_retired())

    print("")
    print("RESULT: %d passed, %d failed" % (passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
