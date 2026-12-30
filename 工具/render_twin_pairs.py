# -*- coding: utf-8 -*-
"""Render one side-by-side comparison PNG per near-duplicate pair found by
scan_twin_textures.py, into 预览/丝锥重画/ ."""
import os, sys, itertools
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures")
OUT = os.path.join(ROOT, "预览", "丝锥重画")

def load(rel):
    return Image.open(os.path.join(TEX, rel)).convert("RGBA")

def pairs():
    imgs = []
    for dp, _, fs in os.walk(TEX):
        for f in sorted(fs):
            if f.lower().endswith(".png"):
                p = os.path.join(dp, f)
                im = Image.open(p).convert("RGBA")
                imgs.append((os.path.relpath(p, TEX).replace("\\", "/"), im))
    groups = {}
    for rel, im in imgs:
        groups.setdefault(im.size, []).append((rel, im))
    res = []
    for size, g in groups.items():
        for (ra, ia), (rb, ib) in itertools.combinations(g, 2):
            A = ia.tobytes(); B = ib.tobytes()
            db = sum(1 for x, y in zip(A, B) if x != y)
            if db / len(A) < 0.10:
                res.append((db / len(A), db, len(A), ra, ia, rb, ib))
    res.sort(key=lambda r: r[0])
    return res

def main():
    os.makedirs(OUT, exist_ok=True)
    ps = pairs()
    for i, (ratio, db, total, ra, ia, rb, ib) in enumerate(ps, 1):
        h = max(ia.height, ib.height)
        scale = max(1, min(8, 256 // max(1, h)))
        ta = ia.resize((ia.width * scale, ia.height * scale), Image.NEAREST)
        tb = ib.resize((ib.width * scale, ib.height * scale), Image.NEAREST)
        pad = 12
        gap = 24
        W = pad * 2 + ta.width + gap + tb.width
        H = pad * 2 + max(ta.height, tb.height) + 26
        can = Image.new("RGBA", (W, H), (226, 226, 226, 255))
        can.alpha_composite(ta, (pad, pad))
        can.alpha_composite(tb, (pad + ta.width + gap, pad))
        d = ImageDraw.Draw(can)
        d.text((pad, pad + max(ta.height, tb.height) + 6),
               "A=%s   B=%s   diffbytes=%d/%d = %.2f%%" % (ra, rb, db, total, ratio * 100),
               fill=(0, 0, 0, 255))
        safe = ("twin_%02d_" % i) + ra.replace("/", "_").replace(".png", "") + "__" + rb.replace("/", "_").replace(".png", "") + ".png"
        can.save(os.path.join(OUT, safe))
        print("%02d %.2f%%  %s <-> %s  -> %s" % (i, ratio * 100, ra, rb, safe))
    print("total pairs:", len(ps))

if __name__ == "__main__":
    main()
