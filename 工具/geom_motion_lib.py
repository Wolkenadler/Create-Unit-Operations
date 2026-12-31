# -*- coding: utf-8 -*-
"""Small geometry helpers shared by gas pump motion checks (extracted from the
retired check_gas_separator_motion.py, 2026-12-27 第 5 期)."""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODELS = os.path.join(ASSETS, "models", "block")

ANGLES = 72
EMBED_TOL = 0.90


def aabb(e, pad=0.0):
    return ([e["from"][i] - pad for i in range(3)], [e["to"][i] + pad for i in range(3)])


def inter_axis(a, b, i):
    return max(0.0, min(a[1][i], b[1][i]) - max(a[0][i], b[0][i]))


def inter_vol(a, b):
    d = [inter_axis(a, b, i) for i in range(3)]
    return d[0] * d[1] * d[2]


def vol(a):
    return (a[1][0] - a[0][0]) * (a[1][1] - a[0][1]) * (a[1][2] - a[0][2])


def corners(e):
    lo, hi = e["from"], e["to"]
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
