#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mixed-gas fluid sheet (still/flow) -- a NEUTRAL grey sheet tinted at runtime.

WHY THIS IS A SEPARATE SHEET
============================
The three pure gases (chlorine / hydrogen / oxygen) carry their colour BAKED INTO
THE PNG (see RAMPS in gen_fluids_v2.py); their client extension does not override
getTintColor().  Mixed gas cannot do that: ONE texture has to serve every
composition a player may mix, so it ships as a NEUTRAL (saturation 0) sheet and
the colour is computed per FluidStack at runtime:

    ModFluids.tintColorFor(stack)  ->  "per-permille weighted sRGB blend of the
                                        components' body colours (+ chroma floor)"
                                        (see ModFluids.blendedCompositionColor)
    client/UnitOperationsFluidExtensions#getTintColor(FluidStack)  ->  forwards

Consequence (documented, on purpose): the rendered mixed gas is slightly darker
and lower-contrast than a pure gas of the same tint, because
(texture luminance) * (tint value) < (tint value).  That is the price of
"one fluid for all mixtures".

WHAT THIS SCRIPT DOES
=====================
1. Reuses gen_fluids_v2's field/coverage EXACTLY (import only) so the mixed
   sheet has the same proven blob/highlight structure as every other sheet.
   🔴 沿革（逐字留）：这句原写"that file is never modified"。2026-10-06 起
   **不再成立** —— gen_fluids_v2 为了让流体照原版（亮幅 0.17 -> 0.115）改了
   色板阶梯步长（新增 `LADDER_STEP`），本文件跟着改用 `base.ladder()`。
   原话保留如下，作为沿革：「Reuses gen_fluids_v2's field/coverage EXACTLY
   (import only -- that file is never modified)」。
2. Installs mixed_gas_still / mixed_gas_flow as **16x16 single frames, no .mcmeta**
   (2026-11-23: gases are static; 2026-12-29: liquids moved to water-recolor
   32-frame animation in gen_liquid_water_recolor.py, mixed_gas is still a gas
   so it stays static here).
3. Runs 工具/fluid_check.py on the two outputs (art rules).
4. DRIFT GUARD: parses ModFluids.java's COLOR_CHLORINE / COLOR_HYDROGEN /
   COLOR_OXYGEN and compares them with the body (key 'b') tone of RAMPS in
   gen_fluids_v2.py.  Change one side only -> this script FAILS.

No Chinese in this file (Windows GBK would SyntaxError).
"""
from __future__ import annotations

import colorsys
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import fluid_anim  # noqa: E402
import fluid_check as fc  # noqa: E402
import gen_fluids_v2 as base  # noqa: E402  (沿革：原注 "never edited"；2026-10-06 起该文件已改 LADDER_STEP，本文件随之用 base.ladder())

BLOCK_SRC = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "block")
MOD_FLUIDS = os.path.join(ROOT, "src", "main", "java", "com", "rog",
                          "unit_operations", "fluid", "ModFluids.java")
OUT = os.path.join(ROOT, "预览", "混合气")

STEM = "mixed_gas"

# Neutral ladder: same 5-tone shape as the coloured gases, but hue-free and
# lifted so that (value * tint) lands in the same brightness band as a pure gas
# sheet.  Sat = 0 -> R == G == B (asserted below).
#
# 🔴 更正 (2026-10-06)：步长 0.085 -> `base.LADDER_STEP` (0.055)。
#    沿革（逐字留）：这串值原来逐字写死成 0.085 步长（与 gen_fluids_v2.RAMPS
#    同口径）。本轮 gen_fluids_v2 把阶梯步长收到 0.055（理由见那边文件头的
#    "更正"块：亮幅 0.17 -> 原版水的 0.115），中性灰阶**必须跟着走** —— 否则
#    混合气会比其他气体"更花"，而它是唯一靠运行时 tint 的流体，本身就已经
#    偏暗偏平（见文件头），两处叠加会把混合气读成"另一种东西"。
#    🔴 中档 `NEUTRAL_VALS[2] = 0.790` **逐位不动**（R==G==B 的灰仍然成立，
#       `check_grey` 钉着）；上下两档改由 `base.ladder()` 重铺。
NEUTRAL_HUE = 0.0
NEUTRAL_SATS = [0.0, 0.0, 0.0, 0.0, 0.0]
NEUTRAL_VALS = [0.620, 0.705, 0.790, 0.875, 0.960]

# body tone (key 'b', index 2) of each coloured gas in gen_fluids_v2.RAMPS --
# the tint source.  Keep in sync with ModFluids.COLOR_* (the guard below does it).
BODY_INDEX = base.KEYS.index("b")
GAS_PALETTE_KEYS = {"chlorine": "COLOR_CHLORINE",
                    "hydrogen": "COLOR_HYDROGEN",
                    "oxygen": "COLOR_OXYGEN"}


def neutral_palette():
    """灰阶色板。阶梯步长走 `base.LADDER_STEP`（见 NEUTRAL_VALS 上的更正块）。"""
    out = {}
    for k, s, v in zip(base.KEYS, NEUTRAL_SATS, base.ladder(NEUTRAL_VALS)):
        r, g, b = colorsys.hsv_to_rgb(NEUTRAL_HUE, s, v)
        out[k] = (round(r * 255), round(g * 255), round(b * 255), 255)
    return out


def body_rgb(palette_key):
    """The RAMPS body tone of a coloured gas, as a 0xRRGGBB int."""
    hue, sats, vals = base.RAMPS[palette_key]
    r, g, b = colorsys.hsv_to_rgb(hue / 360.0, sats[BODY_INDEX], vals[BODY_INDEX])
    return (round(r * 255) << 16) | (round(g * 255) << 8) | round(b * 255)


def check_grey(pal):
    for k, c in pal.items():
        assert c[0] == c[1] == c[2], (
            "neutral sheet key %r is not grey: %r" % (k, c))


def check_color_table_agrees():
    """ModFluids.COLOR_* must equal RAMPS[key] body tone -- inject to go red."""
    src = open(MOD_FLUIDS, "r", encoding="utf-8").read()
    bad = []
    for palette_key, java_name in GAS_PALETTE_KEYS.items():
        m = re.search(re.escape(java_name) + r"\s*=\s*0x([0-9A-Fa-f]{6})\s*;", src)
        if not m:
            bad.append("%s not found in ModFluids.java" % java_name)
            continue
        java_rgb = int(m.group(1), 16)
        want = body_rgb(palette_key)
        if java_rgb != want:
            bad.append("%s java=0x%06X ramps=0x%06X" % (java_name, java_rgb, want))
    assert not bad, "colour table drifted from gen_fluids_v2.RAMPS: " + "; ".join(bad)
    print("colour table agrees with RAMPS body tones: OK")
    for palette_key, java_name in GAS_PALETTE_KEYS.items():
        print("   %-18s 0x%06X" % (java_name, body_rgb(palette_key)))


def install(install=False):
    pal = neutral_palette()
    check_grey(pal)
    rows_still = base.plate(base.field_still, base.COVER_STILL)
    rows_flow = base.plate(base.field_flow, base.COVER_FLOW)
    if not install:
        return rows_still, rows_flow, pal
    fluid_anim.save_fluid_animation(BLOCK_SRC, STEM + "_still", rows_still, pal,
                                    fluid_anim.DY_STILL, flow=False, static=True)
    fluid_anim.save_fluid_animation(BLOCK_SRC, STEM + "_flow", rows_flow, pal,
                                    fluid_anim.DY_FLOW, flow=True, static=True)
    a = open(os.path.join(BLOCK_SRC, STEM + "_still.png"), "rb").read()
    b = open(os.path.join(BLOCK_SRC, STEM + "_flow.png"), "rb").read()
    assert a != b, "mixed_gas still/flow are byte-identical"
    print("  still != flow bytes: OK (%d / %d bytes)" % (len(a), len(b)))
    return rows_still, rows_flow, pal


def art_checks():
    for kind in ("still", "flow"):
        p = os.path.join(BLOCK_SRC, "%s_%s.png" % (STEM, kind))
        ok, m = fc.check_file(p, "%s %s" % (STEM, kind))
        print("  fluid_check %-12s %s  (blob_mean=%.2f singletons=%.2f base=%.3f)"
              % (kind, "OK" if ok else "RED", m["blob_mean"], m["singletons"],
                 m["base_frac"]))
        assert ok, "%s %s failed fluid_check" % (STEM, kind)


def show_variants():
    """How the tint lands: per-permille weighted sRGB blend (+ chroma floor 24),
    mirroring ModFluids.blendedCompositionColor, over the grey sheet."""
    import math
    for name, comp in (("chlorine+hydrogen", [("chlorine", 500), ("hydrogen", 500)]),
                       ("hydrogen+oxygen", [("hydrogen", 667), ("oxygen", 333)])):
        total = sum(p for _, p in comp)
        rgb = [0, 0, 0]
        for g, p in comp:
            c = body_rgb(g)
            rgb[0] += ((c >> 16) & 0xFF) * p
            rgb[1] += ((c >> 8) & 0xFF) * p
            rgb[2] += (c & 0xFF) * p
        r, gg, b = [(v + total // 2) // total for v in rgb]
        mx, mn = max(r, gg, b), min(r, gg, b)
        d = mx - mn
        if 3 <= d < 24:
            mid2 = mx + mn
            vals = []
            for v in (r, gg, b):
                nv = int(math.floor((mid2 + (2 * v - mid2) * 24.0 / d) / 2.0 + 0.5))
                vals.append(max(0, min(255, nv)))
            r, gg, b = vals
        print("  %-18s -> tint 0x%02X%02X%02X" % (name, r, gg, b))


def main():
    print("mixed gas: neutral sheet + runtime tint")
    check_color_table_agrees()
    show_variants()
    install(install="--install" in sys.argv)
    if "--install" in sys.argv:
        art_checks()
        print("installed ->", BLOCK_SRC)
        return
    os.makedirs(OUT, exist_ok=True)
    rows_still, rows_flow, pal = install(install=False)
    for name, rows, dy, flow in ((STEM + "_still", rows_still, fluid_anim.DY_STILL, False),
                                 (STEM + "_flow", rows_flow, fluid_anim.DY_FLOW, True)):
        frames = fluid_anim.build_frames(rows, pal, dy)
        sheet = Image.new("RGBA", (16, 16 * len(frames)))
        for i, im in enumerate(frames):
            sheet.paste(im, (0, i * 16))
        base.zoom_frame(sheet, 0, 16).save(os.path.join(OUT, name + "_f0_16x.png"))
        base.tile(sheet, 0, 3, 3).save(os.path.join(OUT, name + "_tile.png"))
    print("previews ->", OUT)


if __name__ == "__main__":
    main()
