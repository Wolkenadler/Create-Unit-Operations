#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Injection self-test for the fluid art rules (prove they can go RED).

The four rules the 2026-10-03 rewrite added are only worth having if a bad
sheet actually trips them.  This script takes a KNOWN-GOOD sheet, injects one
defect per rule, and shows the checker fire -- then shows the untouched sheet
is green.

Injections (one per rule family):
  A  shredded      flat field + 2-px crumbs sprinkled on it   -> R2/R3/R4
  B  specular      one near-white 1-px speck per frame        -> R5a
  C  isolated      single pixels sprinkled on a flat field    -> R1
  D  banned        one #E75B12 pixel stamped on a good sheet  -> R6

USAGE (required argument -- a no-arg run is an ERROR, see main()):
    python fluid_inject_check.py <path-to-a-good-16x512-sheet.png> [more...]

Exit 0 only if the healthy sheet is green AND every injection is red.
"""
from __future__ import annotations

import os
import sys
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import fluid_check as fc  # noqa: E402

OUT = os.path.join(HERE, "_inject_selftest")
BANNED = (0xE7, 0x5B, 0x12, 255)


def dump(img, tag):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, tag + ".png")
    img.save(p)
    return p


def inj_shredded(src):
    """Flat field + 2-px crumbs (the shipped 'shredded' look)."""
    im = src.copy()
    px = im.load()
    base = (0x21, 0x5C, 0x8E, 255)
    light = (0x34, 0x77, 0xA8, 255)
    dark = (0x17, 0x45, 0x6F, 255)
    for f in range(im.size[1] // 16):
        oy = f * 16
        for y in range(16):
            for x in range(16):
                px[x, y + oy] = base
        for k in range(0, 16, 3):
            px[(k + f) % 16, (k * 5 + f * 3) % 16 + oy] = light
            px[(k + f) % 16, min(15, (k * 5 + f * 3) % 16 + 1) + oy] = light
            px[(k + 7 + f) % 16, (k * 3 + 2) % 16 + oy] = dark
    return dump(im, "inject_A_shredded")


def inj_specular(src):
    """One near-white 1-px speck per frame (the plastic-ball highlight).

    🔸 2026-11-21：原实现把点钉在固定 (5,7)。新流体场（F4）在该点旁边常有
    非主色像素，注入点会被并进一个大块 ⇒ R5a 的「小高光」看不到它 ⇒ 自证假红。
    现在每帧先找一块 **3x3 全是主色** 的平地，再把点放进去：注入的仍然是
    「1px 近白点」，但构造上保证它是孤立的小块。
    """
    im = src.copy()
    px = im.load()
    for f in range(im.size[1] // 16):
        cnt = Counter(px[x, f * 16 + y][:3] for y in range(16) for x in range(16)
                      if px[x, f * 16 + y][3] >= 128)
        base = cnt.most_common(1)[0][0]
        target = None
        for y in range(1, 15):
            for x in range(1, 15):
                if all(px[x + dx, f * 16 + y + dy][:3] == base
                       for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                       if not (dx == 0 and dy == 0)):
                    target = (x, y)
                    break
            if target:
                break
        if target is None:
            target = (5, 7)
        px[target[0], f * 16 + target[1]] = (0xEC, 0xF6, 0xFF, 255)
    return dump(im, "inject_B_specular")


def inj_isolated(src):
    """A flat field with single (isolated) pixels on a sparse lattice: this is
    what R1 sees and the reason the old rule alone was not enough."""
    im = src.copy()
    px = im.load()
    base = (0x21, 0x5C, 0x8E, 255)
    light = (0x7A, 0xC4, 0xF0, 255)
    for f in range(im.size[1] // 16):
        oy = f * 16
        for y in range(16):
            for x in range(16):
                px[x, y + oy] = base
        for gy in (0, 3, 6, 9, 12):
            for gx in (0, 4, 8, 12):
                px[gx, gy + oy] = light
    return dump(im, "inject_C_isolated")


def inj_banned(src):
    """One #E75B12 pixel on an otherwise good sheet."""
    im = src.copy()
    px = im.load()
    px[8, 8] = BANNED
    return dump(im, "inject_D_banned")


def run(path):
    src = Image.open(path).convert("RGBA")
    results = []

    print("=" * 78)
    print("[0] HEALTHY sheet (expect GREEN)")
    ok, m = fc.check_file(dump(src, "healthy"), "healthy")
    results.append(("healthy", ok, []))
    print()

    cases = (
        ("A shredded  (flat + 2px crumbs)", inj_shredded(src), "R2"),
        ("B specular  (one near-white 1-px)", inj_specular(src), "R5a"),
        ("C isolated  (single px lattice)", inj_isolated(src), "R1"),
        ("D banned    (one #E75B12 pixel)", inj_banned(src), "R6"),
    )
    for title, p, want in cases:
        print("[%s] (expect RED)" % title)
        ok, m = fc.check_file(p, title)
        bad = fc.failures(title, m)
        hit = any(want in b for b in bad)
        print("    target %-4s fired: %s" % (want, "YES" if hit else "NO"))
        print()
        results.append((title, ok, bad, hit))

    healthy_ok = results[0][1]
    all_red = all((not r[1]) for r in results[1:])
    all_hit = all(r[3] for r in results[1:])
    print("=" * 78)
    print("healthy GREEN: %s | every injection RED: %s | every target fired: %s"
          % (healthy_ok, all_red, all_hit))
    if not (healthy_ok and all_red and all_hit):
        print("SELF-TEST FAILED")
        return 1
    print("self-test OK.")
    return 0


def main():
    args = sys.argv[1:]
    if not args:
        sys.stderr.write(
            "usage: python fluid_inject_check.py <good-16x512-sheet.png> [more...]\n"
            "error: no sheet given -- refusing to run silently.\n")
        return 2
    rc = 0
    for p in args:
        if not os.path.isfile(p):
            sys.stderr.write("error: not a file: %s\n" % p)
            return 2
        rc = max(rc, run(p))
    return rc


if __name__ == "__main__":
    sys.exit(main())
