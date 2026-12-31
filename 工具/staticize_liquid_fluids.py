#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""staticize_liquid_fluids.py -- GAS textures stay a single 16x16 frame, no .mcmeta.

口径变更（2026-12-29，用户原话「然后所有液体用水换色吧，加上流动」）
=====================================================================
* **液体（20 只）不再静止化**：全部改由 `工具/gen_liquid_water_recolor.py`
  生成「原版 water_still/water_flow 换色 + 32 帧动画 + .png.mcmeta」：
      <id>_still.png  16×512  32 帧  <id>_still.png.mcmeta {"animation":{"frametime":2}}
      <id>_flow.png   32×1024 32 帧  <id>_flow.png.mcmeta  {"animation":{}}
  本脚本**绝不**再裁液体贴图 / 删液体 .mcmeta（旧逻辑会把动画覆盖回静态）。
  默认只校验液体产物与 gen_liquid_water_recolor.py 的期望逐字节一致，
  不一致即报红并提示运行 `python 工具/gen_liquid_water_recolor.py --install`。
* **气体（19 只）保持现状**：16×16 单帧 PNG、无 .mcmeta（本脚本仍负责把气体
  裁成单帧并删除同名 .mcmeta，幂等）。

用法：
    python 工具/staticize_liquid_fluids.py              # 气体静止化 + 液体校验
    python 工具/staticize_liquid_fluids.py --liquids-only  # 只校验液体（不碰气体）
    python 工具/staticize_liquid_fluids.py --gases-only    # 只静止化气体
"""
from __future__ import annotations

import hashlib
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

try:
    from PIL import Image
except Exception as exc:  # noqa: BLE001
    raise SystemExit("needs Pillow: %s" % exc)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_liquid_water_recolor as water  # noqa: E402

TEX = water.TEX
SIZE = 16

# 与 ModFluids / gen_liquid_water_recolor 保持同步。
LIQUIDS = list(water.LIQUIDS)
GASES = list(water.GASES)

SUFFIXES = ("_still", "_flow")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def near_white_count(im):
    """Design rule: perceived luminance > 0.85 AND chroma < 0.08 (opaque only)."""
    data = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
    n = 0
    for (r, g, b, a) in data:
        if a < 128:
            continue
        lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
        chroma = (max(r, g, b) - min(r, g, b)) / 255.0
        if lum > 0.85 and chroma < 0.08:
            n += 1
    return n


def staticize(path):
    """Crop frame 0 (if animated) and write a 16x16 PNG. Return (before, after, cropped)."""
    im = Image.open(path).convert("RGBA")
    before = im.size
    if im.height == SIZE and im.width == SIZE:
        # already a single frame -> do not re-encode (keeps gas bytes untouched)
        return before, im.size, False
    frame = im.crop((0, 0, SIZE, SIZE))
    frame.save(path)
    return before, frame.size, True


def check_liquids():
    """液体必须 = 水换色 32 帧动画 + .mcmeta，且与唯一写口逐字节一致。"""
    failures = []
    for lid in LIQUIDS:
        assets = water.liquid_assets(lid)
        for name, data in assets.items():
            path = os.path.join(TEX, name)
            if not os.path.isfile(path):
                failures.append("liquid missing %s (run gen_liquid_water_recolor.py --install)" % name)
                continue
            with open(path, "rb") as fh:
                if fh.read() != data:
                    failures.append("liquid out of date %s (run gen_liquid_water_recolor.py --install)"
                                    % name)
            if name.endswith(".png"):
                im = Image.open(path).convert("RGBA")
                want = (16, 512) if name.endswith("_still.png") else (32, 1024)
                if im.size != want:
                    failures.append("liquid %s size %s != %s" % (name, im.size, want))
                nw = near_white_count(im)
                if nw:
                    failures.append("liquid %s near-white=%d" % (name, nw))
    return failures


def main():
    args = sys.argv[1:]
    do_gases = "--liquids-only" not in args
    rows = []
    outputs = {}
    deletes = []
    failures = []
    near_white_notes = []

    if do_gases:
        for gid in GASES:
            for suffix in SUFFIXES:
                stem = gid + suffix
                path = os.path.join(TEX, stem + ".png")
                meta = path + ".mcmeta"
                if not os.path.exists(path):
                    failures.append("missing %s" % (stem + ".png"))
                    continue
                before = Image.open(path).size
                meta_before = os.path.exists(meta)
                _, after, cropped = staticize(path)
                after_sha = sha256(path)
                if meta_before:
                    os.remove(meta)
                    deletes.append(stem + ".png.mcmeta")
                saved = Image.open(path).convert("RGBA")
                if saved.size != (SIZE, SIZE):
                    failures.append("%s size %s != 16x16" % (stem + ".png", saved.size))
                nw = near_white_count(saved)
                if nw != 0:
                    # 中性气体（如三氧化硫）按设计本来就近白 -> 只提示不判红
                    near_white_notes.append("%s near-white=%d (neutral gas, by design)"
                                            % (stem + ".png", nw))
                if os.path.exists(meta):
                    failures.append("%s .mcmeta still present" % (stem + ".png"))
                outputs[stem] = (after_sha, saved.tobytes())
                rows.append((stem + ".png", "%dx%d" % before, "%dx%d" % after,
                             "crop" if cropped else "keep", after_sha[:12],
                             "deleted" if meta_before else "-"))

    if "--gases-only" not in args:
        failures += check_liquids()

    # ---- copy-paste guard（气体输出两两不同）---------------------------------
    seen = {}
    for stem, (sha, pix) in outputs.items():
        key = hashlib.md5(pix).hexdigest()
        if key in seen:
            failures.append("%s is pixel-identical to %s (copy-paste)" % (stem, seen[key]))
        seen[key] = stem
    for gid in GASES:
        s = outputs.get(gid + "_still")
        f = outputs.get(gid + "_flow")
        if s and f and s[1] == f[1]:
            failures.append("%s still == flow (not distinguishable)" % gid)

    if do_gases and rows:
        print("gas staticization: %d gases x {still,flow} = %d files (liquids untouched)"
              % (len(GASES), len(rows)))
        print("%-34s %-9s %-7s %-5s %-12s %s"
              % ("file", "before", "after", "how", "sha256[:12]", "mcmeta"))
        for row in rows:
            print("%-34s %-9s %-7s %-5s %-12s %s" % row)
        print(".mcmeta deleted (gases only): %d -> %s"
              % (len(deletes), ", ".join(deletes) if deletes else "(none; already gone)"))
    if "--gases-only" not in args:
        print("liquids (verified, NOT staticized): %d -> water recolor 32-frame animation + mcmeta"
              % len(LIQUIDS))
        print("liquid list: " + ", ".join(LIQUIDS))
    if near_white_notes:
        print("near-white note (gases only, not a failure): " + "; ".join(near_white_notes))

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print("  - " + f)
        return 1
    print("\nALL OK: gases 16x16 static no .mcmeta; liquids = water-recolor animated (16x512/32x1024 + .mcmeta).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
