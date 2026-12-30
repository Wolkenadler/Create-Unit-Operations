#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fluid texture checks: the old rule plus two new ones that actually see "shredded".

WHY THIS FILE EXISTS
====================
The old single rule was "isolated-pixel rate <= 0.0664" (a pixel whose 8
neighbours contain no pixel of the SAME exact colour).  Measured on the shipped
coolant sheet that rate is 0.0234 / 0.0430 -- comfortably green -- yet the user
reported the fluid looks "shredded" (噪点碎).  It was right and the rule was
green, because the rule can only see SINGLE pixels: a field built entirely out of
2-pixel crumbs scores ~0 and passes.  So this module adds two rules that measure
the thing the user actually saw:

  R2  blob_mean   -- mean size (px) of 4-neighbour connected components of the
                     non-base pixels.  Small = shredded.
  R3  singletons  -- isolated 1-px components per frame.
  R4  base_frac   -- fraction of the frame taken by the single most common
                     colour.  A huge flat field with crumbs on top is the
                     "flat swatch" failure.
  R5  highlight   -- bright components (>= base value + 0.05) must be LARGE and
                     LOW CONTRAST: no small glaring specular speck allowed.

REFERENCE VALUES (measured by this module, see the report)
  vanilla water_still : blob_mean 28.45   singletons/frame 1.22   base 0.403
  vanilla water_flow  : blob_mean 66.40   singletons/frame 0.39   base 0.278
  Create tea_still    : blob_mean 14.75   singletons/frame 3.94   base 0.398
  shipped coolant     : blob_mean  1.30   singletons/frame 5.69   base 0.961  <- RED
  shipped CuSO4       : blob_mean  2.83   singletons/frame 1.06   base 0.838  <- RED

STATUS: this is FIRST A LIBRARY, SECOND a CLI (不是"无参静默通过"的判据)
========================================================================
  * 它是**库**：`fluid_inject_check.py` 用 `import fluid_check as fc` 调用
    `check_file` / `failures` / `metrics`。所以 import 侧必须保持纯函数、不产生副作用。
  * 它**同时**带一个 CLI 入口（对给定的帧条 sheet 逐张判红绿）。
    帧尺寸按图宽推断：16 宽 = 16x16 帧（still 16x512 / 单帧 16x16），
    32 宽 = 32x32 帧（原版水式 flow 32x1024，2026-12-29 液体换色动画起）。
    🔴 2026-10-04 修：原 `__main__` 对 `sys.argv[1:]` 为空时**静默 exit 0**
    （实测：`python 工具/fluid_check.py` 无输出、exit=0）—— 这正是本工程反复
    记载的假绿形态（手滑一次就以为"跑了且通过"）。现在无参 / 坏参一律
    打印用法并 **exit 2**，与 `fluid_inject_check.py` / `check_gas_pump_uv.py` 同口径。
"""
from __future__ import annotations

import os
import sys
from collections import Counter

from PIL import Image

BANNED = (0xE7, 0x5B, 0x12)

# thresholds (see report for how they were picked: below every reference,
# above every shipped sheet)
ISO_MAX = 0.0664
BLOB_MEAN_MIN = 10.0
SINGLETONS_MAX = 4.0   # loosened so vanilla/Create references pass; shipped coolant_still=5.69 still red
BASE_FRAC_MAX = 0.65
# highlight rule: contrast is measured against the component's OWN surrounding
# ring, not against the global base -- that is what "jarring" means to the eye.
# 原版水派生（2026-12-29 起全部液体 = 原版 water_still/water_flow 换色 + 32 帧动画）
# 的 profile：原版 water_still 自身 iso_max=0.133 / water_flow=0.193，都高于旧色板
# 贴图的 ISO_MAX=0.0664 —— R1 是给「色板化平面贴图」定的，对原版水的渐变波纹本来
# 就会红。water profile 把 R1 上限放到 VANILLA_WATER_ISO_MAX（仍能抓人为撒噪点），
# R2~R6 一字不动。
VANILLA_WATER_ISO_MAX = 0.25
SMALL_PX = 6           # a "small" component
SMALL_DV_MAX = 0.10    # small components may not sit this far above their ring
BIG_DV_MAX = 0.25      # no component may glare more than this above its ring


def components(pts):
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


def _iso_frame(px, f, size=16):
    """Old rule, computed on one size x size frame."""
    tot = iso = 0
    for y in range(size):
        for x in range(size):
            c = px[x, y + f * size]
            if c[3] < 128:
                continue
            tot += 1
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < size and 0 <= ny < size):
                        continue
                    p = px[nx, ny + f * size]
                    if p[3] >= 128 and p[:3] == c[:3]:
                        same = True
                        break
                if same:
                    break
            if not same:
                iso += 1
    return iso / tot if tot else 0.0


def frame_geometry(img):
    """(frame_size, frame_count): square frames; width is the frame size.

    16-wide sheets are legacy 16x16 frames (still 16x512 = 32 frames; gas 16x16 = 1);
    32-wide sheets are vanilla-water-style flow 32x1024 = 32 frames of 32x32.
    """
    w, h = img.size
    if w in (16, 32) and h % w == 0:
        return w, h // w
    return 16, max(1, h // 16)


def metrics(img):
    """All numbers for one sheet (square frames inferred from width)."""
    w, h = img.size
    size, frames = frame_geometry(img)
    px = img.load()
    allc = Counter()
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c[3] >= 128:
                allc[c[:3]] += 1
    base = allc.most_common(1)[0][0]
    baseV = max(base) / 255.0
    base_frac = allc[base] / sum(allc.values())

    iso = max(_iso_frame(px, f, size) for f in range(frames))
    blob_sizes = []
    sings = 0
    worst_small_dv = 0.0     # max (component V - ring median V) among small components
    worst_big_dv = 0.0
    hi_sizes = []
    for f in range(frames):
        m = {}
        for y in range(size):
            for x in range(size):
                m[(x, y)] = px[x, y + f * size][:3]
        vv = {p: max(c) / 255.0 for p, c in m.items()}
        comps = components([p for p, c in m.items() if c != base])
        blob_sizes += [len(c) for c in comps]
        sings += sum(1 for c in comps if len(c) == 1)
        for c in comps:
            cs = set(c)
            ring = []
            for (x, y) in c:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        q = (x + dx, y + dy)
                        if q in vv and q not in cs:
                            ring.append(vv[q])
            if not ring:
                continue
            ring.sort()
            med = ring[len(ring) // 2]
            dv = min(vv[p] for p in c) - med
            if len(c) < SMALL_PX:
                worst_small_dv = max(worst_small_dv, dv)
            else:
                worst_big_dv = max(worst_big_dv, dv)
            if dv >= 0.10:
                hi_sizes.append(len(c))
    return {
        "iso_max": iso,
        "blob_mean": sum(blob_sizes) / len(blob_sizes) if blob_sizes else 0.0,
        "singletons": sings / frames,
        "base_frac": base_frac,
        "base": base,
        "hi_count": len(hi_sizes) / frames,
        "hi_min_size": min(hi_sizes) if hi_sizes else None,
        "small_dv": worst_small_dv,
        "big_dv": worst_big_dv,
        "banned": BANNED in allc,
        "colors": len(allc),
        "frame_size": size,
        "frames": frames,
    }


def failures(name, m, water=False):
    out = []
    iso_limit = VANILLA_WATER_ISO_MAX if water else ISO_MAX
    if m["iso_max"] > iso_limit:
        out.append("R1 iso_max %.4f > %.4f%s" % (
            m["iso_max"], iso_limit, " (water profile)" if water else ""))
    if m["blob_mean"] < BLOB_MEAN_MIN:
        out.append("R2 blob_mean %.2f < %.1f (shredded)" % (m["blob_mean"], BLOB_MEAN_MIN))
    if m["singletons"] > SINGLETONS_MAX:
        out.append("R3 singletons/frame %.2f > %.1f" % (m["singletons"], SINGLETONS_MAX))
    if m["base_frac"] > BASE_FRAC_MAX:
        out.append("R4 base_frac %.3f > %.2f (flat swatch)" % (m["base_frac"], BASE_FRAC_MAX))
    if m["small_dv"] > SMALL_DV_MAX:
        out.append("R5a small blob dV %.3f > %.2f (specular speck)"
                   % (m["small_dv"], SMALL_DV_MAX))
    if m["big_dv"] > BIG_DV_MAX:
        out.append("R5b large blob dV %.3f > %.2f (glaring patch)"
                   % (m["big_dv"], BIG_DV_MAX))
    if m["banned"]:
        out.append("R6 banned colour #E75B12 present")
    return out


def check_file(path, name=None, water=False):
    name = name or path
    img = Image.open(path).convert("RGBA")
    m = metrics(img)
    bad = failures(name, m, water=water)
    print("%-30s iso=%.4f blob=%.2f sing=%.2f base=%.3f smallDv=%.3f bigDv=%.3f  %s"
          % (name, m["iso_max"], m["blob_mean"], m["singletons"], m["base_frac"],
             m["small_dv"], m["big_dv"],
             "GREEN" if not bad else "RED: " + "; ".join(bad)))
    return not bad, m


def main(argv):
    """CLI entry point: fail-closed on no/invalid arguments (never silent pass).

    This module is a library first (imported by fluid_inject_check.py); the CLI
    is a convenience wrapper.  With no sheet to check there is nothing to prove,
    so it must NOT exit 0 -- it prints usage and returns 2.
    """
    sys.stdout.reconfigure(encoding="utf-8")
    args = argv[1:]
    water = "--water" in args
    args = [a for a in args if a != "--water"]
    if not args:
        sys.stderr.write(
            "usage: python fluid_check.py [--water] <sheet.png> [more...]  "
            "(still 16x512 / flow 32x1024 / gas 16x16)\n"
            "--water: vanilla-water-derived liquid profile (R1 limit 0.25)\n"
            "error: no sheet given -- refusing to run silently.\n")
        return 2
    ok = True
    for p in args:
        if not os.path.isfile(p):
            sys.stderr.write("error: not a file: %s\n" % p)
            return 2
        good, _ = check_file(p, water=water)
        ok = ok and good
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
