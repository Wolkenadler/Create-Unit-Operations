# -*- coding: utf-8 -*-
"""Scan all PNG textures for near-duplicate ("twin") pairs and empty images.

Output is ASCII-only (this machine's Python reads scripts as GBK).
Difference metric = number of differing RAW RGBA bytes (channel level),
denominator = width*height*4.  PNG file size is reported separately because
PNG compression makes file-byte diff unreliable for visual similarity.
"""
import os, sys, itertools
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "src", "main", "resources", "assets", "unit_operations", "textures")

def collect():
    lst = []
    for dp, _, fs in os.walk(ROOT):
        for f in sorted(fs):
            if f.lower().endswith(".png"):
                p = os.path.join(dp, f)
                im = Image.open(p).convert("RGBA")
                raw = im.tobytes()
                px = im.load()
                op = sum(1 for y in range(im.height) for x in range(im.width) if px[x, y][3] != 0)
                lst.append({
                    "path": os.path.relpath(p, ROOT).replace("\\", "/"),
                    "w": im.width, "h": im.height, "raw": raw,
                    "opaque": op, "total_px": im.width * im.height,
                    "fsize": os.path.getsize(p),
                })
    return lst

def main():
    imgs = collect()
    n = len(imgs)
    print("TOTAL PNG = %d" % n)
    # group by size
    groups = {}
    for im in imgs:
        groups.setdefault((im["w"], im["h"]), []).append(im)
    print("SIZE GROUPS:")
    for k in sorted(groups, key=lambda t: -len(groups[t])):
        print("   %dx%d : %d" % (k[0], k[1], len(groups[k])))

    # ---- empty / near-empty ----
    EMPTY_MAX = 8
    print("\n=== EMPTY / NEAR-EMPTY (opaque px <= %d of total) ===" % EMPTY_MAX)
    empt = [im for im in imgs if im["opaque"] <= EMPTY_MAX]
    empt.sort(key=lambda im: im["opaque"])
    for im in empt:
        tag = "FULLY-TRANSPARENT" if im["opaque"] == 0 else "NEAR-EMPTY"
        print("  %-14s %s  opaque=%d/%d  file=%dB  %dx%d" % (
            tag, im["path"], im["opaque"], im["total_px"], im["fsize"], im["w"], im["h"]))
    if not empt:
        print("  (none)")

    # ---- pairwise, same size only ----
    print("\n=== TWIN PAIRS (same size), sorted by diff ratio ascending ===")
    print("  ratio = differing raw RGBA bytes / raw total bytes ; low = more alike")
    rows = []
    for (w, h), g in groups.items():
        if len(g) < 2:
            continue
        for a, b in itertools.combinations(g, 2):
            ra, rb = a["raw"], b["raw"]
            total = len(ra)
            diff_bytes = 0
            diff_px = 0
            for i in range(0, total, 4):
                if ra[i:i+4] != rb[i:i+4]:
                    diff_px += 1
                    d = sum(1 for k in range(4) if ra[i+k] != rb[i+k])
                    diff_bytes += d
            ratio = diff_bytes / total if total else 0.0
            rows.append((ratio, diff_bytes, total, diff_px, a, b))
    rows.sort(key=lambda r: (r[0], r[1]))
    shown = 0
    for ratio, db, total, dpx, a, b in rows:
        if ratio < 0.10:
            shown += 1
            print("  %6.2f%%  diffbytes=%-5d / %-5d  diffpx=%-5d  %s (%d px) <-> %s (%d px)  [%dx%d]" % (
                ratio * 100.0, db, total, dpx, a["path"], a["opaque"], b["path"], b["opaque"], a["w"], a["h"]))
    if shown == 0:
        print("  (none below 10%)")
    print("\n  -- next-closest pairs above 10%% (top 8, for context) --")
    cnt = 0
    for ratio, db, total, dpx, a, b in rows:
        if ratio >= 0.10:
            cnt += 1
            if cnt > 8:
                break
            print("  %6.2f%%  diffbytes=%-5d / %-5d  diffpx=%-5d  %s <-> %s" % (
                ratio * 100.0, db, total, dpx, a["path"], b["path"]))
    # cross-size identical file size note
    print("\nNOTE: pairs with different dimensions are not ratio-compared (raw arrays not comparable).")

if __name__ == "__main__":
    main()
