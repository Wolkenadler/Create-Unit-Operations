#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fragmentation / highlight forensics for fluid textures.

For every frame of a fluid sheet, look at pixels that differ from the
dominant base color ("detail" pixels) and measure:
  - connected components (4-neighbour) of detail pixels
  - component size histogram, mean size, singletons
  - vertical/horizontal run lengths
Also isolates "highlight" components (value clearly above the base value)
and reports their size and value contrast versus the base.

Purpose: show whether the current isolated-pixel rule can see fragmentation.
"""
import os
import sys
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLOCK = os.path.join(ROOT, "src", "main", "resources", "assets",
                     "unit_operations", "textures", "block")


def components(pts, w=16, h=16):
    """4-neighbour connected components of a point set (per frame)."""
    pts = set(pts)
    seen = set()
    out = []
    for p in pts:
        if p in seen:
            continue
        stack = [p]
        seen.add(p)
        comp = []
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q in pts and q not in seen:
                    seen.add(q)
                    stack.append(q)
        out.append(comp)
    return out


def analyse(name):
    im = Image.open(os.path.join(BLOCK, name)).convert("RGBA")
    w, h = im.size
    px = im.load()
    fs = w if w in (16, 32) and h % w == 0 else 16
    frames = max(1, h // fs)
    base = Counter()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a >= 128:
                base[(r, g, b)] += 1
    bcol = base.most_common(1)[0][0]
    bV = max(bcol) / 255.0

    all_sizes = []
    hi_sizes = []
    hi_contrast = []
    singles = 0
    h_runs = []
    v_runs = []
    for f in range(frames):
        px_map = {}
        for y in range(f * fs, f * fs + fs):
            for x in range(fs):
                px_map[(x, y - f * fs)] = px[x, y][:3]
        detail = [p for p, c in px_map.items() if c != bcol]
        comps = components(detail)
        all_sizes += [len(c) for c in comps]
        singles += sum(1 for c in comps if len(c) == 1)
        for c in comps:
            vals = [max(px_map[p]) / 255.0 for p in c]
            if min(vals) > bV + 0.05:          # highlight component
                hi_sizes.append(len(c))
                hi_contrast.append(min(vals) - bV)
        # runs
        for p, c in px_map.items():
            x, y = p
            if c != bcol:
                if (x - 1, y) not in px_map or px_map[(x - 1, y)] == bcol:
                    n = 1
                    while (x + n, y) in px_map and px_map[(x + n, y)] != bcol:
                        n += 1
                    h_runs.append(n)
                if (x, y - 1) not in px_map or px_map[(x, y - 1)] == bcol:
                    n = 1
                    while (x, y + n) in px_map and px_map[(x, y + n)] != bcol:
                        n += 1
                    v_runs.append(n)
    sizes = Counter(all_sizes)
    print("=" * 74)
    print(name)
    print("  base color           : #%02X%02X%02X  (%.1f%% of px)" %
          (bcol[0], bcol[1], bcol[2], 100.0 * base[bcol] / sum(base.values())))
    print("  detail blobs / frame : %.1f   (components, 4-neighbour)" %
          (len(all_sizes) / frames))
    print("  blob size histogram  : %s" % dict(sorted(sizes.items())))
    print("  blob mean size       : %.2f px   singletons/frame: %.2f"
          % (sum(all_sizes) / len(all_sizes), singles / frames))
    hr = Counter(h_runs)
    vr = Counter(v_runs)
    print("  horiz run-lengths    : %s" % dict(sorted(hr.items())))
    print("  vert  run-lengths    : %s" % dict(sorted(vr.items())))
    if hi_sizes:
        print("  highlight blobs/frame: %.1f  size hist %s"
              % (len(hi_sizes) / frames, dict(sorted(Counter(hi_sizes).items()))))
        print("  highlight dV vs base : min %.2f  mean %.2f"
              % (min(hi_contrast), sum(hi_contrast) / len(hi_contrast)))
    else:
        print("  highlight blobs      : none")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["coolant_still.png", "coolant_flow.png",
                              "copper_sulfate_solution_still.png",
                              "copper_sulfate_solution_flow.png"]:
        analyse(n)
