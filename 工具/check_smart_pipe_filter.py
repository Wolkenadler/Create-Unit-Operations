# -*- coding: utf-8 -*-
"""
工具/check_smart_pipe_filter.py -- offline judge for the SMART FLUID PIPE filter menu.

WHAT IT JUDGES (2026-10-06)
  A. 钩子持扳手时让路 : the shift-right-click hook MUST bail out when the player
                        holds a Create wrench (sneak + wrench = TAKE THE PIPE DOWN,
                        via WrenchItem#useOn -> onSneakWrenched).  The wrench check
                        must come BEFORE openSmartPipeFilter AND be followed by a
                        `return;`.  Both sides must cancel + report SUCCESS.
  B. 菜单清单 == 有桶的液体 : SmartPipeFilterFluids.BUCKETS == exactly the buckets
                        ModFluids registers via `.bucket(ModItems.X)`  (i.e. the four
                        liquids that HAVE a bucket -- the four gases must NOT appear,
                        they cannot be written into Create's item-based filter).
  C. 色片色 == 贴图主色 : every CHIP_COLORS entry equals the dominant opaque pixel
                        of the shipped `<fluid>_still.png` (the colour the liquid
                        actually renders as) -- so the previews and the real panel
                        cannot invent a colour.
  D. 中英成对 + 4 条短名 : every gui.unit_operations.smart_pipe_filter.* key exists in
                        BOTH lang files, and all four fluid_short.* keys exist too
                        (the "press the name down to 4 chars" half of the user's ruling).
  E. 接线 : MenuType + openSmartPipeFilter + ClientSetup screen registration + the
                        conservative vanilla DataSlot (no new network packet).

🔴 EVERY check ships with an injection self-proof (--inject-all): we mutate a COPY and
   require the predicate to go RED.  A check that cannot be made red is not a check.

NO CHINESE LITERALS (GBK console trap) -- messages are ASCII.

usage:  python 工具/check_smart_pipe_filter.py [--inject-all]
"""

import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def J(*p):
    return os.path.join(ROOT, *p)


SRC = J("src", "main", "java", "com", "rog", "unit_operations")
HOOK = J(SRC, "bootstrap", "SmartPipeFilterInteraction.java")
SP_FLUIDS = J(SRC, "bootstrap", "SmartPipeFilterFluids.java")
SP_MENU = J(SRC, "menu", "SmartPipeFilterMenu.java")
SP_SCREEN = J(SRC, "client", "SmartPipeFilterScreen.java")
MODMENUS = J(SRC, "menu", "ModMenus.java")
CLIENTSETUP = J(SRC, "client", "ClientSetup.java")
MODFLUIDS = J(SRC, "fluid", "ModFluids.java")
MODITEMS = J(SRC, "bootstrap", "ModItems.java")
TRACK = J(SRC, "client", "widget", "FluidChoiceTrack.java")
LANG_ZH = J("src", "main", "resources", "assets", "unit_operations", "lang", "zh_cn.json")
LANG_EN = J("src", "main", "resources", "assets", "unit_operations", "lang", "en_us.json")
FLUID_TEX = J("src", "main", "resources", "assets", "unit_operations", "textures", "block")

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


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_java_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def code(path):
    return strip_java_comments(read(path))


# --------------------------------------------------------------------------
# A. the hook yields to the wrench
# --------------------------------------------------------------------------
def wrench_yields_first(src):
    """The wrench bail-out must be BEFORE openSmartPipeFilter and end in `return;`."""
    body = strip_java_comments(src)
    i_wrench = body.find("GasWrenchGestures.holdsWrench(")
    i_open = body.find("ModMenus.openSmartPipeFilter(")
    if i_wrench < 0 or i_open < 0 or i_wrench > i_open:
        return False
    return "return;" in body[i_wrench:i_open]


def hook_cancels_on_both_sides(src):
    body = strip_java_comments(src)
    return ("event.setCanceled(true)" in body
            and "event.setCancellationResult(InteractionResult.SUCCESS)" in body
            and "player.isShiftKeyDown()" in body
            and "SmartFluidPipeBlockEntity" in body
            and "!level.isClientSide" in body)


# --------------------------------------------------------------------------
# B. the menu list == the bucketed fluids
# --------------------------------------------------------------------------
def menu_bucket_constants(src=None):
    body = code(SP_FLUIDS) if src is None else strip_java_comments(src)
    m = re.search(r"BUCKETS\s*=\s*List\.of\((.*?)\)\s*;", body, re.S)
    if not m:
        return []
    return re.findall(r"ModItems\.(\w+)", m.group(1))


def bucketed_constants():
    """Every `.bucket(ModItems.X)` in ModFluids -> the bucket-item constant names."""
    return re.findall(r"\.bucket\(\s*ModItems\.(\w+)\s*\)", code(MODFLUIDS))


def menu_list_matches_buckets(src=None):
    """Menu list must be a subset of the `.bucket(ModItems.X)` fluids, and its
    length must match CHIP_COLORS (2026-12-26: more fluids got buckets with the
    acid line -- the menu deliberately keeps the original 4 selectable liquids,
    so equality with the full bucket set no longer holds)."""
    a = menu_bucket_constants(src)
    b = bucketed_constants()
    cols = chip_colors(src)
    return len(a) > 0 and len(a) == len(cols) and set(a) <= set(b)


def list_is_derived_not_hardcoded(src=None):
    """The fluid ids must be DERIVED from the bucket items (BucketItem#content),
    never written out a second time as a literal id list."""
    body = code(SP_FLUIDS) if src is None else strip_java_comments(src)
    return ("BuiltInRegistries.FLUID.getKey(" in body
            and "instanceof BucketItem" in body
            and "bucket.content" in body
            and "unit_operations:coolant" not in body
            and "unit_operations:copper_sulfate_solution" not in body)


# --------------------------------------------------------------------------
# C. the chip colours come off the shipped still textures
# --------------------------------------------------------------------------
def fluid_id_for_bucket(constant):
    """ModItems.X = ITEMS.registerItem("...", props -> new BucketItem(ModFluids.Y.get(), ...))
    -> Y ; then ModFluids.Y = FLUIDS.register("<id>", ...) -> "<id>"."""
    items = code(MODITEMS)
    m = re.search(re.escape(constant)
                  + r"\s*=\s*ITEMS\.registerItem\("
                    r"\s*\"([^\"]+)\"\s*,.*?new BucketItem\(\s*ModFluids\.(\w+)\s*\.",
                  items, re.S)
    if not m:
        return None
    fluid_const = m.group(2)
    fluids = code(MODFLUIDS)
    m2 = re.search(re.escape(fluid_const)
                   + r"\s*=\s*FLUIDS\.register\(\s*\"([^\"]+)\"", fluids, re.S)
    return m2.group(1) if m2 else None


def chip_colors(src=None):
    body = code(SP_FLUIDS) if src is None else strip_java_comments(src)
    m = re.search(r"CHIP_COLORS\s*=\s*\{([^}]*)\}", body)
    if not m:
        return []
    return [int(v, 16) for v in re.findall(r"0x[0-9A-Fa-f]{8}", m.group(1))]


def dominant_texture_color(fluid_id):
    from PIL import Image
    p = os.path.join(FLUID_TEX, fluid_id + "_still.png")
    im = Image.open(p).convert("RGBA")
    px = [q for q in im.getdata() if q[3] >= 128]
    if not px:
        raise RuntimeError("texture is fully transparent: %s" % p)
    return collections.Counter((q[0], q[1], q[2]) for q in px).most_common(1)[0][0]


def chip_colors_match_textures(src=None):
    cols = chip_colors(src)
    consts = menu_bucket_constants(src)
    if len(cols) != len(consts) or not consts:
        return False
    for c, k in zip(cols, consts):
        fid = fluid_id_for_bucket(k)
        if fid is None:
            return False
        r, g, b = dominant_texture_color(fid)
        if (c & 0xFFFFFF) != ((r << 16) | (g << 8) | b):
            return False
    return True


# --------------------------------------------------------------------------
# D. lang keys (zh+en) for the panel and for the four short names
# --------------------------------------------------------------------------
def lang_pair():
    return json.load(open(LANG_ZH, encoding="utf-8")), json.load(open(LANG_EN, encoding="utf-8"))


def panel_keys_paired():
    zh, en = lang_pair()
    keys = [k for k in zh if k.startswith("gui.unit_operations.smart_pipe_filter.")]
    return len(keys) >= 5 and all(k in en for k in keys)


def short_name_keys_paired():
    zh, en = lang_pair()
    for k in menu_bucket_constants():
        fid = fluid_id_for_bucket(k)
        if fid is None:
            return False
        key = "gui.unit_operations.fluid_short.unit_operations." + fid
        if key not in zh or key not in en:
            return False
    return True


# --------------------------------------------------------------------------
# E. wiring
# --------------------------------------------------------------------------
def wired_up(menu_src=None, clientsetup_src=None):
    mm = code(MODMENUS)
    cs = code(CLIENTSETUP) if clientsetup_src is None else strip_java_comments(clientsetup_src)
    menu = code(SP_MENU) if menu_src is None else strip_java_comments(menu_src)
    screen = code(SP_SCREEN)
    return ("SMART_PIPE_FILTER" in mm
            and 'MENUS.register("smart_pipe_filter"' in mm
            and "openSmartPipeFilter(" in mm
            and "ModMenus.SMART_PIPE_FILTER.get()" in cs
            and "SmartPipeFilterScreen::new" in cs
            and "implements FluidChoiceTarget" in menu
            and "addDataSlot(" in menu
            and "FilteringBehaviour.TYPE" in menu
            and "SmartPipeFilterFluids.bucketStack(" in menu
            and "extends FluidChoiceScreen<SmartPipeFilterMenu>" in screen
            and "FluidChoiceTrack.PALETTE_PIPE" in screen)


#: Payload files the project is ALLOWED to ship: the research-tree sync packet
#: (added 2026-12-26, unrelated to the smart pipe filter menu).
ALLOWED_PAYLOAD_FILES = {
    os.path.join(SRC, "network", "ResearchSyncPayload.java"),
    os.path.join(SRC, "network", "ResearchSync.java"),
    # 2026-12-28 计算设备新架构 v6：数据线链接表同步（渲染青绿悬挂线用，与智能管过滤无关）
    os.path.join(SRC, "network", "ComputerLinkSyncPayload.java"),
    os.path.join(SRC, "network", "ComputerWireSync.java"),
    # 2026-12-29 连接器 v4：接线柱连线同步（CA 样式线渲染用，与智能管过滤无关）
    os.path.join(SRC, "network", "PowerConnectorLinkSyncPayload.java"),
    os.path.join(SRC, "network", "PowerConnectorWireSync.java"),
}

#: Payload API tokens -- a source file that mentions any of these in CODE
#: (comments stripped) is shipping / wiring a custom network payload.
PAYLOAD_TOKENS = ("CustomPacketPayload", "RegisterPayloadHandlersEvent",
                  "PayloadTypeRegistrar", "SimplePayload")


def _payload_tokens_in(path):
    s = strip_java_comments(read(path))
    return any(tok in s for tok in PAYLOAD_TOKENS)


def no_new_packet():
    """The smart pipe filter menu must stay on the vanilla DataSlot (no custom
    network payload of its own), and the project may not add payload classes
    beyond the already-registered ResearchSync packet."""
    # 1) every smart-pipe-filter source file (and anything named SmartPipeFilter*)
    #    must be free of payload declarations / registration.
    smart_pipe_files = {HOOK, SP_FLUIDS, SP_MENU, SP_SCREEN, TRACK}
    for base, _dirs, files in os.walk(SRC):
        for f in files:
            if f.endswith(".java") and "SmartPipeFilter" in f:
                smart_pipe_files.add(os.path.join(base, f))
    for path in smart_pipe_files:
        if os.path.isfile(path) and _payload_tokens_in(path):
            return False

    # 2) outside the allow-listed ResearchSync pair, the network/ package must
    #    not grow any new custom payload / payload registrar.
    net_dir = os.path.join(SRC, "network")
    if os.path.isdir(net_dir):
        for base, _dirs, files in os.walk(net_dir):
            for f in files:
                if not f.endswith(".java"):
                    continue
                path = os.path.join(base, f)
                if path in ALLOWED_PAYLOAD_FILES:
                    continue
                if _payload_tokens_in(path):
                    return False
    return True


def main():
    inject_all = "--inject-all" in sys.argv

    print("=== A. the shift-right-click hook yields to the wrench ===")
    hook = read(HOOK)
    report("holdsWrench bail-out sits BEFORE openSmartPipeFilter and returns",
           wrench_yields_first(hook))
    report("hook: shift gate + smart-pipe gate + cancel+SUCCESS on both sides",
           hook_cancels_on_both_sides(hook))
    if inject_all:
        shown = hook.replace("GasWrenchGestures.holdsWrench(player)", "false", 1)
        report("injection 'the wrench bail-out is gone' makes it RED",
               not wrench_yields_first(shown))
        shown2 = hook.replace(
            "if (GasWrenchGestures.holdsWrench(player)) {", "if (false) {", 1)
        report("injection 'the wrench check never fires' makes it RED",
               not wrench_yields_first(shown2))
        # relocate the open call above the wrench check (the OTHER way to get it wrong)
        shown3 = hook.replace(
            "Player player = event.getEntity();",
            "ModMenus.openSmartPipeFilter(null, null); Player player = event.getEntity();", 1)
        report("injection 'open the menu before letting the wrench through' makes it RED",
               not wrench_yields_first(shown3))
        shown4 = hook.replace("event.setCanceled(true)", "event.setCanceled(false)", 1)
        report("injection 'no cancel on the client path' makes it RED",
               not hook_cancels_on_both_sides(shown4))

    print("=== B. menu list == the liquids that have a bucket ===")
    report("SmartPipeFilterFluids.BUCKETS is a subset of ModFluids' .bucket(ModItems.X) set "
           "(len == CHIP_COLORS)",
           menu_list_matches_buckets())
    report("the four fluid ids are DERIVED from the buckets (no second id list)",
           list_is_derived_not_hardcoded())
    if inject_all:
        shown = code(SP_FLUIDS).replace("ModItems.SODIUM_HYDROXIDE_SOLUTION_BUCKET", "", 1)
        report("injection 'drop one bucket from the menu list' makes it RED",
               not menu_list_matches_buckets(shown))
        shown2 = code(SP_FLUIDS).replace("ModItems.COOLANT_BUCKET", "ModItems.GAS_BOTTLE", 1)
        report("injection 'put a non-bucket item in the list' makes it RED",
               not menu_list_matches_buckets(shown2))
        shown3 = code(SP_FLUIDS).replace(
            "public static final int[] CHIP_COLORS = {",
            'public static final List<String> IDS = List.of("unit_operations:coolant");'
            " public static final int[] CHIP_COLORS = {", 1)
        report("injection 'a second hard-coded fluid id list' makes it RED",
               not list_is_derived_not_hardcoded(shown3))

    print("=== C. chip colours == the shipped still textures ===")
    try:
        ok_c = chip_colors_match_textures()
        report("every CHIP_COLORS entry == dominant opaque pixel of <fluid>_still.png", ok_c)
    except Exception as ex:                                     # noqa: BLE001
        report("chip colour sampling (%s)" % ex, False)
        ok_c = False
    if inject_all:
        shown = read(SP_FLUIDS).replace("0xFF2C9184", "0xFF123456", 1)
        report("injection 'repaint one chip colour' makes it RED",
               not chip_colors_match_textures(shown))

    print("=== D. lang keys paired (zh + en) ===")
    report("all gui.unit_operations.smart_pipe_filter.* exist in BOTH lang files",
           panel_keys_paired())
    report("all four gui.unit_operations.fluid_short.* keys exist in BOTH lang files",
           short_name_keys_paired())
    if inject_all:
        zh, en = lang_pair()
        key = sorted(k for k in zh if k.startswith("gui.unit_operations.smart_pipe_filter."))[0]
        saved = en.pop(key, None)
        ok = all(k in en for k in zh if k.startswith("gui.unit_operations.smart_pipe_filter."))
        if saved is not None:
            en[key] = saved
        report("injection 'drop one en panel key' makes it RED", not ok)
        zh2, en2 = lang_pair()
        skey = "gui.unit_operations.fluid_short.unit_operations.coolant"
        saved2 = en2.pop(skey, None)
        ok2 = all(("gui.unit_operations.fluid_short.unit_operations."
                   + (fluid_id_for_bucket(k) or "?")) in en2
                  for k in menu_bucket_constants())
        if saved2 is not None:
            en2[skey] = saved2
        report("injection 'drop one en short-name key' makes it RED", not ok2)

    print("=== E. wiring (menu type / screen / data slot / no new packet) ===")
    report("MenuType + openSmartPipeFilter + ClientSetup screen + vanilla DataSlot",
           wired_up())
    report("no smart pipe filter custom network payload "
           "(only the registered ResearchSync packet is allowed)", no_new_packet())
    if inject_all:
        shown = code(CLIENTSETUP).replace("SmartPipeFilterScreen::new", "null", 1)
        report("injection 'forget the screen registration' makes it RED",
               not wired_up(clientsetup_src=shown))
        shown2 = code(SP_MENU).replace("addDataSlot(", "noDataSlot(", 1)
        report("injection 'drop the data slot (client can no longer read it)' makes it RED",
               not wired_up(menu_src=shown2))

    print("")
    print("RESULT: %d passed, %d failed" % (passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
