# -*- coding: utf-8 -*-
"""
工具/check_interactions.py -- offline judge for the 2026-10-04 interaction batch.

WHAT IT JUDGES (three user-reported items, one section each)
  A. 储气罐多方块合并 = 🔴 2026-10-06（P6）起**自建**（不再继承 Create）：
     GasTankBlock extends Block implements EntityBlock, IWrenchable; it DOES
     declare the merge / shape switches itself (onPlace / onRemove /
     neighborChanged / updateShape / getTicker) and keeps the OLD state property
     names (top / bottom / shape) so blockstates + old saves read by name.
     GasTankBlockEntity extends BlockEntity, ctor passes our type, and the four
     old Create overrides (createInventory / applyFluidTankSize / getTankSize /
     read) are GONE -- capacity + merge come from the pure class GasTankMerge.
     ModGasTank builds the BE type with (GasTankBlockEntity::new, GAS_TANK.get()).
     (The judge therefore flipped its anchor: it used to require "the merge
     switches are NOT redeclared"; it now requires "they ARE, and no Create fluid
     class is on the chain".  See 工具/check_gas_isolation.py C9d for the
     inheritance half.)
  B. gas_separator 潜行扳手能收回：is IWrenchable and overrides NEITHER
     onSneakWrenched (Create's default dismantle runs) NOR onWrenched (Create's
     default rotate runs -> getRotatedBlockState -> KineticBlockEntity.
     switchToBlockState); it DOES override getRotatedBlockState (face-ignoring,
     clockwise one step).
     (2026-10-05: the class moved to `extends KineticBlock implements IBE<...>`, so
     IWrenchable now comes through the chain KineticBlock -> IRotate -> IWrenchable
     rather than a listed interface, and the own onWrenched override was dropped in
     favour of the default.  The judge accepts IWrenchable via the chain but still
     requires the capability, and flips the onWrenched anchor accordingly -- neither
     change loosens the reach.)
  C. 持扳手右键只触发旋转（重点是气泵）：plain right-click with a Create wrench
     must NOT run the block's own useWithoutItem gesture -- the guard
     GasWrenchGestures.holdsWrench(player) must return PASS BEFORE the
     toggle (pump) / menu-open (separator); WrenchItem#useOn then rotates.
  D. 气体收集室 潜行右键池子 ⇒ 落在 poolPos.above(2)：the target is
     poolPos.above(2), the placement-context hit blockPos is the TARGET cell
     (NOT poolPos.above() -- the 2026-10-04 bug: the hit sat on the middle cell,
     and BlockPlaceContext#getClickedPos() returns the hit cell when it is
     replaceable, so the chamber landed on above(1)), via UseItemOnBlockEvent
     ITEM_AFTER_BLOCK + cancelWithResult.
  E. 储气罐「放一格自动铺满整层」（= Create FluidTankItem#tryMultiPlace 的换皮）：
     ModGasTank registers our own GasTankItem (NOT registerSimpleBlockItem); the
     item overrides place() and, on success, calls a tryMultiPlace that (a) bails
     on shift / non-vertical face / width==1 / symmetry wand, (b) finds the
     controller through OUR BE (GasTankBlockEntity#getControllerBE -- P6 dropped
     the ConnectivityHandler detour), (c) fills the whole width*width layer via
     BlockPlaceContext.at + super.place.

EVERY check ships with an injection self-proof (--inject-all): we mutate a COPY
and require the predicate to go RED.  A check that cannot be made red is not a
check.

NO CHINESE LITERALS IN OUTPUT (GBK console trap) -- all messages are ASCII.

usage:  python 工具/check_interactions.py [--inject-all]
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)
BLOCK = J("src", "main", "java", "com", "rog", "unit_operations", "block")
BE = J("src", "main", "java", "com", "rog", "unit_operations", "blockentity")
BOOT = J("src", "main", "java", "com", "rog", "unit_operations", "bootstrap")

GAS_TANK = J(BLOCK, "GasTankBlock.java")
GAS_TANK_BE = J(BE, "GasTankBlockEntity.java")
MOD_GAS_TANK = J(BOOT, "ModGasTank.java")
GAS_SEPARATOR = J(BLOCK, "GasSeparatorBlock.java")
GAS_PUMP = J(BLOCK, "GasPumpBlock.java")
GAS_WRENCH = J(BLOCK, "GasWrenchGestures.java")
GAS_TANK_ITEM = J(BOOT, "GasTankItem.java")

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


def has_method(src, name):
    return re.search(r"\b%s\s*\(" % re.escape(name), src) is not None


# --------------------------------------------------------------------------
# A. tank: 2026-10-06 (P6) the merge chain is SELF-BUILT, not inherited
# --------------------------------------------------------------------------
def a_tank_self_built(block, be, mod):
    cb = strip_java_comments(block)
    cbe = strip_java_comments(be)
    cm = strip_java_comments(mod)
    # block layer: plain Block + EntityBlock + IWrenchable, no Create fluid class
    if re.search(r"class\s+GasTankBlock\s+extends\s+Block\b", cb) is None:
        return False
    if "FluidTankBlock" in cb:
        return False
    if "EntityBlock" not in cb or "IWrenchable" not in cb:
        return False
    # state property NAMES must stay the old ones (blockstate + old saves by name)
    if ('BooleanProperty.create("top")' not in cb
            or 'BooleanProperty.create("bottom")' not in cb
            or 'EnumProperty.create("shape"' not in cb):
        return False
    # the merge / shape switches are now OURS -> must be declared
    for own in ("void onPlace(", "void onRemove(", "void neighborChanged(",
                "public BlockState updateShape(", "getTicker(", "onWrenched(",
                "getAnalogOutputSignal("):
        if own not in cb:
            return False
    # the capacity / comparator single source of truth is the pure class
    if "GasTankMerge.redstoneLevel(" not in cb:
        return False
    # BE layer: plain BlockEntity, our type, capacity + merge from the pure class
    if re.search(r"class\s+GasTankBlockEntity\s+extends\s+BlockEntity\b", cbe) is None:
        return False
    if "FluidTankBlockEntity" in cbe or "SmartFluidTank" in cbe:
        return False
    if "super(ModGasTank.GAS_TANK_BE.get(), pos, state)" not in cbe:
        return False
    if "GasTankMerge.resolve(" not in cbe or "GasTankMerge.capacity(" not in cbe:
        return False
    # NBT keys reuse Create's names -> old merged tanks with gas read back lossless
    for key in ('"Controller"', '"Size"', '"Height"', '"Window"', '"TankContent"'):
        if key not in cbe:
            return False
    # the four old Create overrides are GONE
    for gone in ("createInventory", "applyFluidTankSize", "getTankSize"):
        if gone in cbe:
            return False
    # registration: our own BE type built on our own block
    return re.search(
        r"BlockEntityType\.Builder\.of\(\s*GasTankBlockEntity::new\s*,\s*GAS_TANK\.get\(\)\s*\)",
        cm) is not None


# --------------------------------------------------------------------------
# B. gas_separator can be dismantled with sneak + wrench
# --------------------------------------------------------------------------
def b_separator_retired(sep_path):
    """2026-12-27 第 5 期：gas_separator 退役 ⇒ GasSeparatorBlock.java 已删除。"""
    return not os.path.isfile(sep_path)


# --------------------------------------------------------------------------
# C. holding a wrench -> only the wrench gesture (rotate), never the block use
# --------------------------------------------------------------------------
def c_wrench_lets_through(wrench, pump):
    w = strip_java_comments(wrench)
    if "getMainHandItem()" not in w or "instanceof WrenchItem" not in w:
        return False
    # pump: guard must be present and must run BEFORE the toggle, returning PASS
    pb = method_body(strip_java_comments(pump),
                     "protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,")
    if pb is None:
        return False
    gi = pb.find("GasWrenchGestures.holdsWrench(player)")
    ti = pb.find("pump.toggle()")
    if gi < 0 or ti < 0 or gi > ti:
        return False
    return "InteractionResult.PASS" in pb[gi:ti]


# --------------------------------------------------------------------------
# D. gas_chamber quick-place lands on poolPos.above(2)
# --------------------------------------------------------------------------
def d_chamber_target(chamber):
    code = strip_java_comments(chamber)
    # target cell = poolPos.above(2)  (user ruling: one empty cell in between)
    if "poolPos.above(2)" not in code:
        return False
    if "UseItemOnBlockEvent.UsePhase.ITEM_AFTER_BLOCK" not in code:
        return False
    if "cancelWithResult" not in code:
        return False
    body = method_body(code, "public static void onUseItemOn(UseItemOnBlockEvent event)")
    if body is None:
        return False
    flat = re.sub(r"\s+", " ", body)
    # hit must be built ON the target cell; the old wrong form hit poolPos.above()
    if "Vec3.atCenterOf(target)" not in flat:
        return False
    if "poolPos.above()" in flat:
        return False
    if "Direction.UP, target" not in flat:
        return False
    return "placeContext.getClickedPos().equals(target)" in flat


# --------------------------------------------------------------------------
# E. gas tank item: place one -> fill the whole square layer (Create parity)
# --------------------------------------------------------------------------
def e_tank_item_multifill(item, mod):
    ci = strip_java_comments(item)
    cm = strip_java_comments(mod)
    # our own item class, not a plain BlockItem registration
    if "class GasTankItem extends BlockItem" not in ci:
        return False
    if "registerSimpleBlockItem(TANK_ID" in cm:
        return False
    if "GAS_TANK_ITEM" not in cm or "new GasTankItem(" not in cm:
        return False
    if "DeferredItem<GasTankItem>" not in cm:
        return False
    # place(): super first, then multifill only when consumed
    place = method_body(ci, "public InteractionResult place(BlockPlaceContext context)")
    if place is None:
        return False
    if "super.place(context)" not in place or "tryMultiPlace(context)" not in place:
        return False
    if "consumesAction()" not in place:
        return False
    # tryMultiPlace: the correctness-critical ingredients
    body = method_body(ci, "private void tryMultiPlace(BlockPlaceContext context)")
    if body is None:
        return False
    flat = re.sub(r"\s+", " ", body)
    for needle in ("player.isShiftKeyDown()",
                   "face.getAxis().isVertical()",
                   "GasTankBlock.isTank(",
                   "SymmetryWandItem.presentInHotbar(",
                   "GasTankBlockEntity",
                   "getControllerBE()",
                   "getWidth()",
                   "width == 1",
                   "getHeight()",
                   "canBeReplaced()",
                   "player.isCreative()",
                   "stack.getCount() < missing",
                   "BlockPlaceContext.at(context, target, face)",
                   "super.place("):
        if needle not in flat:
            return False
    # must NOT accidentally go back through Create's engine / its tank classes
    for banned in ("ConnectivityHandler", "FLUID_TANK", "FluidTankBlock"):
        if banned in flat:
            return False
    return True


# --------------------------------------------------------------------------
def main():
    inject = "--inject-all" in sys.argv

    block = read(GAS_TANK)
    be = read(GAS_TANK_BE)
    mod = read(MOD_GAS_TANK)
    sep_path = GAS_SEPARATOR
    pump = read(GAS_PUMP)
    wrench = read(GAS_WRENCH)
    tank_item = read(GAS_TANK_ITEM)

    print("=== A. gas_tank merge is SELF-BUILT (P6: no Create superclass) ===")
    report("GasTankBlock/Entity self-built merge + own BE type + builder pairing",
           a_tank_self_built(block, be, mod))
    if inject:
        broken = strip_java_comments(block).replace(
            "extends Block", "extends FluidTankBlock", 1)
        report("inj: put GasTankBlock back on Create FluidTankBlock makes it RED",
               not a_tank_self_built(broken, be, mod))
        broken2 = strip_java_comments(block).replace("void onPlace(", "void nopePlace(", 1)
        report("inj: drop our own onPlace (merge trigger) makes it RED",
               not a_tank_self_built(broken2, be, mod))
        # replace ALL occurrences -- the BE calls the pure resolver twice (shape pass,
        # then shape+same-gas pass), so a count=1 edit would leave the needle behind
        # and the "injection" would silently stay green (caught by this very self-proof).
        broken3 = strip_java_comments(be).replace("GasTankMerge.resolve(", "resolve(")
        report("inj: BE no longer uses the pure merge class makes it RED",
               not a_tank_self_built(block, broken3, mod))

    print("=== B. gas_separator retired (2026-12-27 第 5 期) ===")
    report("GasSeparatorBlock.java deleted (gas_separator retired)", b_separator_retired(sep_path))
    if inject:
        # synthetic injection: use a path that exists (GasPumpBlock.java) as the "separator"
        report("inj: an existing file at the separator path makes it RED",
               not b_separator_retired(GAS_PUMP))

    print("=== C. holding a wrench only rotates (block use must step aside) ===")
    report("holdsWrench = main hand instanceof WrenchItem; pump guard returns PASS before toggle",
           c_wrench_lets_through(wrench, pump))
    if inject:
        broken = pump.replace("if (GasWrenchGestures.holdsWrench(player)) {\n"
                              "            return InteractionResult.PASS;\n        }", "", 1)
        report("inj: remove the pump guard makes it RED",
               not c_wrench_lets_through(wrench, broken))

    print("=== D. gas_chamber retired (2026-12-28) ===")
    report("GasChamberBlock.java deleted (gas_chamber retired)",
           not os.path.isfile(J(BLOCK, "GasChamberBlock.java")))

    print("=== E. gas_tank item: place one -> fill the whole square layer ===")
    report("ModGasTank registers GasTankItem; tryMultiPlace uses OUR BE type, "
           "guards shift/face/width/wand, fills via BlockPlaceContext.at + super.place",
           e_tank_item_multifill(tank_item, mod))
    if inject:
        broken = tank_item.replace("tryMultiPlace(context);", "", 1)
        report("inj: drop the tryMultiPlace call makes it RED",
               not e_tank_item_multifill(broken, mod))
        broken2 = mod.replace("DeferredItem<GasTankItem> GAS_TANK_ITEM", "DeferredItem<BlockItem> GAS_TANK_ITEM", 1)
        report("inj: go back to a plain BlockItem makes it RED",
               not e_tank_item_multifill(tank_item, broken2))
        broken3 = tank_item.replace("GasTankBlockEntity", "FluidTankBlockEntity")
        report("inj: go back through Create's tank BE type makes it RED",
               not e_tank_item_multifill(broken3, mod))

    print("")
    print("RESULT: %d passed, %d failed" % (passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
