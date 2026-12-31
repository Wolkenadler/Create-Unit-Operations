#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Injection self-test: prove the fluid checks actually go RED.

A rule that is always green is not a rule.  This takes a good sheet, injects the
two defects the user named, and shows the checks fire -- then shows the untouched
sheet is green again.

  injection A ("shredded") -- repaint a frame as a flat field with 2-px crumbs
                              sprinkled on it (exactly the shipped look).
  injection B ("specular") -- stamp one near-white single pixel on the sheet
                              (exactly the shipped "plastic ball" highlight).
"""
from __future__ import annotations

import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import fluid_check as fc  # noqa: E402

OUT = os.path.join(ROOT, "预览", "流体重画", "_selftest")


def dump(img, tag):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, tag + ".png")
    img.save(p)
    return p


def inj_shredded(src):
    im = src.copy()
    px = im.load()
    base = (0x21, 0x5C, 0x8E, 255)
    light = (0x34, 0x77, 0xA8, 255)
    dark = (0x17, 0x45, 0x6F, 255)
    w, h = im.size
    for f in range(h // 16):
        oy = f * 16
        for y in range(16):
            for x in range(16):
                px[x, y + oy] = base
        # 2-px crumbs on a spaced lattice -- passes the OLD isolated rule,
        # which is the whole point.
        for k in range(0, 16, 3):
            px[(k + f) % 16, (k * 5 + f * 3) % 16 + oy] = light
            px[(k + f) % 16, min(15, (k * 5 + f * 3) % 16 + 1) + oy] = light
            px[(k + 7 + f) % 16, (k * 3 + 2) % 16 + oy] = dark
    return dump(im, "inject_A_shredded")


def inj_specular(src):
    im = src.copy()
    px = im.load()
    for f in range(im.size[1] // 16):
        px[5, f * 16 + 7] = (0xEC, 0xF6, 0xFF, 255)
    return dump(im, "inject_B_specular")


def main():
    good = os.path.join(ROOT, "预览", "流体重画", "_tmp",
                        "copper_sulfate_solution_A_deep_still.png")
    src = Image.open(good).convert("RGBA")

    print("=" * 78)
    print("[1] HEALTHY sheet (expect GREEN)")
    ok, m = fc.check_file(dump(src, "healthy"), "healthy")
    print("    -> %s\n" % ("GREEN" if ok else "RED"))

    print("[2] INJECTION A: flat field + 2-px crumbs (expect RED)")
    ok_a, ma = fc.check_file(inj_shredded(src), "injectA")
    print("    -> %s   old isolated rule = %.4f (%.4f limit) : %s\n"
          % ("GREEN" if ok_a else "RED", ma["iso_max"], fc.ISO_MAX,
             "still under the limit" if ma["iso_max"] <= fc.ISO_MAX else "over"))

    print("[3] INJECTION B: one near-white 1-px specular per frame (expect RED)")
    ok_b, mb = fc.check_file(inj_specular(src), "injectB")
    print("    -> %s\n" % ("GREEN" if ok_b else "RED"))

    assert ok and not ok_a and not ok_b, "self-test did not behave as required"
    print("self-test OK: healthy green, both injections red.")


if __name__ == "__main__":
    main()
