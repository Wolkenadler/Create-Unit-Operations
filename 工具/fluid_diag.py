#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Diagnose the four fluid textures: where does 'tu' (cheap/gaudy) come from?

Outputs, per texture:
  - unique color count
  - per-frame isolated-pixel rate (max/mean)   <- art rule <= 0.0664
  - HSV stats: max S, mean S, max V, mean V, hue histogram
  - the top-N most frequent colors and their HSV
  - presence check for the banned #E75B12
Also writes 8x and 16x zoom previews of frame 0 and frame 8.
"""
import colorsys
import os
import statistics
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLOCK = os.path.join(ROOT, "src", "main", "resources", "assets",
                     "unit_operations", "textures", "block")
OUT = os.path.join(ROOT, "预览", "流体重画")
BANNED = (0xE7, 0x5B, 0x12)


def hexs(c):
    return "#%02X%02X%02X" % c[:3]


def hsv(c):
    r, g, b = [v / 255.0 for v in c[:3]]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return round(h * 360), round(s, 3), round(v, 3)


def iso_rate(img, box):
    x0, y0, x1, y1 = box
    px = img.load()
    tot = iso = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            tot += 1
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if not (x0 <= nx < x1 and y0 <= ny < y1):
                        continue
                    p = px[nx, ny]
                    if p[3] >= 128 and p[:3] == (r, g, b):
                        same = True
                        break
                if same:
                    break
            if not same:
                iso += 1
    return iso / tot if tot else 0.0


def report(name):
    p = os.path.join(BLOCK, name)
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    px = im.load()
    fs = w if w in (16, 32) and h % w == 0 else 16
    frames = max(1, h // fs)
    iso = [iso_rate(im, (0, f * fs, fs, f * fs + fs)) for f in range(frames)]
    cols = Counter()
    sat, val, hues = [], [], []
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            cols[(r, g, b)] += 1
            hh, ss, vv = hsv((r, g, b))
            sat.append(ss)
            val.append(vv)
            hues.append(hh)
    nsat = sum(1 for s in sat if s >= 0.85)
    print("=" * 72)
    print(name, im.size, "frames=%d" % frames)
    print("  unique colors      : %d" % len(cols))
    print("  iso max / mean     : %.4f / %.4f   (rule <= 0.0664)" % (max(iso), sum(iso) / len(iso)))
    print("  saturation max/mean: %.3f / %.3f   pixels S>=0.85: %d (%.1f%%)"
          % (max(sat), statistics.mean(sat), nsat, 100.0 * nsat / len(sat)))
    print("  value      max/mean: %.3f / %.3f" % (max(val), statistics.mean(val)))
    print("  banned #E75B12     : %s" % ("PRESENT" if BANNED in cols else "absent"))
    print("  top colors:")
    for c, n in cols.most_common(12):
        hh, ss, vv = hsv(c)
        print("     %s x%-6d H=%-3d S=%.2f V=%.2f" % (hexs(c), n, hh, ss, vv))
    # brightest / most saturated single pixel
    def argmax(key):
        best = None
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a < 128:
                    continue
                k = key((r, g, b))
                if best is None or k > best[0]:
                    best = (k, (x, y), (r, g, b))
        return best
    bs = argmax(lambda c: hsv(c)[1])
    bv = argmax(lambda c: hsv(c)[2])
    print("  most saturated px  : %s at %s  H=%d S=%.2f V=%.2f"
          % (hexs(bs[2]), bs[1], hsv(bs[2])[0], hsv(bs[2])[1], hsv(bs[2])[2]))
    print("  brightest px       : %s at %s  H=%d S=%.2f V=%.2f"
          % (hexs(bv[2]), bv[1], hsv(bv[2])[0], hsv(bv[2])[1], hsv(bv[2])[2]))
    return im


def zoom(im, frame, factor, path):
    w, h = im.size
    fs = w if w in (16, 32) and h % w == 0 else 16
    f = im.crop((0, frame * fs, fs, frame * fs + fs))
    f.resize((fs * factor, fs * factor), Image.NEAREST).save(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    names = ["coolant_still.png", "coolant_flow.png",
             "copper_sulfate_solution_still.png", "copper_sulfate_solution_flow.png"]
    for n in names:
        im = report(n)
        base = os.path.splitext(n)[0]
        zoom(im, 0, 16, os.path.join(OUT, base + "_f0_16x.png"))
        zoom(im, 8, 16, os.path.join(OUT, base + "_f8_16x.png"))
    print("=" * 72)
    print("previews ->", OUT)


if __name__ == "__main__":
    main()
