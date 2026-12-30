#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fluid_anim.py -- shared animation math for fluid textures (16x512 = 32 frames + .mcmeta)

PROVENANCE
==========
This is a faithful port of the OLD project's `工具/fluid_anim.py`
(the legacy craftmethod project), which is the module that actually produced the
current `coolant_still.png` / `coolant_flow.png`.  The new project has no copy of
it (the coolant assets were migrated as binaries by 工具/迁移冷却液资产.py), so the
math is brought home verbatim rather than re-derived.  The ten search-verified
constants below are UNCHANGED -- do not retune them by eye; run the generator,
which exhaustively checks that the 32 frames stay pairwise distinct.

LAYOUT
======
A "plate" is a 16x16 grid of single-character colour keys (see LAYER_OF).
  b  base   -- fills the WHOLE frame, never translated
  c  light  -- light patches
  h  light  -- the brightest sheen (low contrast on purpose, see below)
  d  dark   -- dark patches
  e  dark   -- deepest patches

Every frame = fill the frame with `b`, then translate the light layer by light_dy
and the dark layer by dark_dy (toroidal) and stamp them on top.

WHY TWO DIFFERENT SPEEDS
========================
A pure single-layer scroll of period 16 can only ever produce 16 distinct frames.
The two layers get different speeds plus a slow sine/cosine sway whose period is
32, so `i -> (light_dy, dark_dy)` is injective over 0..31 and the 32 frames are
all different -- i.e. this is a real 32-frame animation, not one frame stacked.
"""

from __future__ import annotations

import json
import math
import os

from PIL import Image

import fluid_vanilla   # 戊 · 照原版（2026-10-06）：流体贴图的形态变换

SIZE = 16
FRAMES = 32

# Search-verified constants (see module header).  Changing any of them can make
# two of the 32 frames identical; assert_all_frames_distinct will catch it.
SWAY_LIGHT = 1
SWAY_DARK = 2
SPEED_LIGHT = 1
SPEED_DARK = 2
# 🔸 2026-11-21：用户原话「我不太想让流体特别晃」。
#    still 的暗层从 2px/帧降到 1px/帧 ⇒ 第 90 组 still 帧间差从 5.9~6.7
#    回到 5.3~5.5。**flow 不能一起降到 1**：flow 的 dy=2，暗层降 1 后
#    与光层同速（都是 2px/帧），实测 32 帧出现重复（coolant_flow 21≡4）。
#    ⇒ still 与 flow 分开：still 1，flow 仍 2。命中判据的落点在 frame_offsets()。
STILL_SPEED_DARK = 1

# 🔸 2026-11-21：用户原话「我不太想让流体特别晃」⇒ frametime 2 -> 3。
# 原版 water_still 是 2；3 会把一个 32 帧循环从 3.2 s 放慢到 4.8 s，
# 画面不变、只是慢下来。这是**有意偏离原版速度**的一处，理由在此，别再改回 2。
FRAMETIME = 3

DY_STILL = 1
DY_FLOW = 2

BASE_KEY = "b"

LAYER_OF = {
    "b": "base",
    "c": "light",
    "h": "light",
    "d": "dark",
    "e": "dark",
}

# Colour-key draw order (later wins).  base is skipped here -- it is the fill.
# `h` (the sheen) is drawn last so it wins where it meets `c`.
DRAW_ORDER = ("b", "d", "e", "c", "h")

assert set(DRAW_ORDER) == set(LAYER_OF), (
    "DRAW_ORDER and LAYER_OF disagree on colour keys")


def _parse(rows, palette):
    """ASCII rows -> [(x, y, key, layer), ...].  Unknown key raises."""
    assert len(rows) == SIZE, "need %d rows, got %d" % (SIZE, len(rows))
    out = []
    for y, row in enumerate(rows):
        assert len(row) == SIZE, "row %d must be %d chars, got %r" % (y, SIZE, row)
        for x, ch in enumerate(row):
            if ch not in LAYER_OF:
                raise KeyError("row %d col %d: unknown key %r (allowed %s)"
                               % (y, x, ch, sorted(LAYER_OF)))
            if ch not in palette:
                raise KeyError("row %d col %d: key %r not in palette" % (y, x, ch))
            out.append((x, y, ch, LAYER_OF[ch]))
    return out


def render_frame(pixels, palette, light_dy=0, dark_dy=0):
    """Compose one 16x16 frame: base fills all, then light/dark layers stamped."""
    im = Image.new("RGBA", (SIZE, SIZE), palette[BASE_KEY])
    px = im.load()
    for want in DRAW_ORDER:
        if want == BASE_KEY:
            continue
        for (x, y, key, layer) in pixels:
            if key != want:
                continue
            if layer == "light":
                nx, ny = x, (y + light_dy) % SIZE
            elif layer == "dark":
                nx, ny = x, (y + dark_dy) % SIZE
            else:
                nx, ny = x, y
            px[nx, ny] = palette[key]
    return im


def dark_speed_for(dy_per_frame):
    """still（dy=1）用更慢的暗层；flow（dy=2）必须保持 2，否则两层同速 ⇒ 帧重复。

    🔴 这是"该用哪个暗层速度"的唯一真值点：frame_offsets 与 loop-seam 判据都读它。
    """
    return STILL_SPEED_DARK if dy_per_frame == DY_STILL else SPEED_DARK


def frame_offsets(i, dy_per_frame):
    """(light_dy, dark_dy) for frame i -- the ONLY implementation of the formulas."""
    # floor(x+0.5) not round(): Python's round() is banker's rounding and would
    # give a different (asymmetric) sway sequence, breaking the injectivity the
    # five constants were searched for.
    phase = 2.0 * math.pi * i / FRAMES
    light = i * dy_per_frame * SPEED_LIGHT + int(math.floor(SWAY_LIGHT * math.sin(phase) + 0.5))
    dark = i * dy_per_frame * dark_speed_for(dy_per_frame) + int(
        math.floor(SWAY_DARK * math.cos(phase) + 0.5))
    return light, dark


def build_frames(rows, palette, dy_per_frame, frames=FRAMES):
    pixels = _parse(rows, palette)
    return [render_frame(pixels, palette, *frame_offsets(i, dy_per_frame))
            for i in range(frames)]


# --------------------------------------------------------------------------
# assertions -- each one can be made to go red by injection
# --------------------------------------------------------------------------

def pixels(im):
    if hasattr(im, "get_flattened_data"):
        return list(im.get_flattened_data())
    return list(im.getdata())  # pragma: no cover


def assert_loop_seamless(name, frames, dy_per_frame):
    """The step from the last frame back to frame 0 must be exactly one normal step."""
    n = len(frames)
    last = frame_offsets(n - 1, dy_per_frame)
    first = frame_offsets(0, dy_per_frame)
    step_l, step_d = (first[0] - last[0]) % SIZE, (first[1] - last[1]) % SIZE
    want_l = (dy_per_frame * SPEED_LIGHT) % SIZE
    want_d = (dy_per_frame * dark_speed_for(dy_per_frame)) % SIZE
    assert step_l == want_l and step_d == want_d, (
        "%s loop seam broken: frame %d -> 0 steps (light %d, dark %d), normal step is "
        "(light %d, dark %d)" % (name, n - 1, step_l, step_d, want_l, want_d))
    pa, pb = pixels(frames[-1]), pixels(frames[0])
    return sum(1 for u, v in zip(pa, pb) if u != v)


def assert_full(name, frames):
    """Every frame must be fully opaque (a hole renders as a hole in the fluid)."""
    for i, im in enumerate(frames):
        holes = sum(1 for p in pixels(im) if p[3] == 0)
        assert holes == 0, "%s frame %d has %d transparent pixels" % (name, i, holes)


def assert_all_frames_distinct(name, frames):
    """All 32 frames pairwise distinct -- 'do not stack one frame 32 times'."""
    seen = {}
    for i, im in enumerate(frames):
        key = im.tobytes()
        if key in seen:
            raise AssertionError(
                "%s frame %d is byte-identical to frame %d -- not an animation"
                % (name, i, seen[key]))
        seen[key] = i


def frame_diff_stats(name, frames):
    """(min, max, mean) of per-pixel differences between adjacent frames."""
    diffs = []
    for a, b in zip(frames, frames[1:]):
        pa, pb = pixels(a), pixels(b)
        diffs.append(sum(1 for u, v in zip(pa, pb) if u != v))
    return min(diffs), max(diffs), sum(diffs) / len(diffs)


def assert_animated(name, frames, min_px=6):
    """Adjacent frames must differ by at least min_px pixels, every step."""
    lo, hi, avg = frame_diff_stats(name, frames)
    assert lo >= min_px, (
        "%s adjacent frames differ by only %d px (need >= %d)" % (name, lo, min_px))
    return lo, hi, avg


def save_fluid_animation(blk_dir, stem, rows, palette, dy_per_frame, flow=False,
                         verbose=True, post=None, verify_palette=True, static=False):
    """Write one fluid sheet.

    * ``static=False``：16x512 的 32 帧动画 + ``.mcmeta``（仅预览用）。
    * ``static=True``（**气体** —— 2026-11-23「像原版水一样静止」沿用至今）：
      **只落第 0 帧**的 16x16 单帧 PNG，并删掉同名 ``.mcmeta``（有则删）。
      🔴 2026-12-29 用户口径「所有液体用水换色吧，加上流动」：**液体不再走本函数**
      （无论 static 与否）—— 液体贴图唯一写口是
      ``工具/gen_liquid_water_recolor.py``（原版 water_still/water_flow 换色 +
      32 帧动画 + .mcmeta）。gen_fluids_v2.install 对液体已改调那边。

    🔴 ``static`` 仍先 ``build_frames`` 出全部 32 帧、再取第 0 帧 —— 这条与
    ``fluid_vanilla.vanilla_liquid_frames`` 的第 ⑥ 步（时间平滑会用上一帧）
    **逐字节同口径**：因此「生成器的静态帧 0」== 「把旧 32 帧贴图裁第一帧」，
    两条路（重生成 / 后处理）不会分叉。别改成只 build 一帧 —— 时间平滑会变。

    🔴 2026-10-06「戊 · 照原版」（用户口径：「气体和液体纹理遵从原版液体的」）
       每一条流体贴图**默认**都要过一遍 `fluid_vanilla.vanilla_liquid_frames`
       —— 这是**唯一入口**：只要走本函数落盘，就必然带上这套形态（软化 /
       吸附回原色板 / 羽化 / 时间平滑）。任何"我只想生成没处理过的原片"的
       诉求，请显式传 `post=lambda fr: fr`，别在别处另开一条落盘路径。

       `post` 是 (frames) -> frames 的可替换钩子（预览/自证用）。

       🔸 2026-11-21：`frametime` 两个 kind 都是 **3**（原为 2）。
       原版 `water_still` 是 2、`water_flow` 是 1；用户本轮原话
       「我不太想让流体特别晃」⇒ 统一放慢到 3（32 帧循环 4.8 s）。
       这是**有意偏离原版速度**的一处，理由与沿革见 `FRAMETIME` 常量上方。
       仍然**不**把 flow 改成 1：16×16 的 flow 每帧位移 DY_FLOW=2px，
       再减半只会让"跳"更明显 —— 那是几何问题，本任务不做几何。
    """
    frames = build_frames(rows, palette, dy_per_frame)
    if post is None:
        post = fluid_vanilla.vanilla_liquid_frames
    if post:
        raw = frames
        frames = post(frames)
        if verify_palette:
            # 自证锚点：软化后每个像素的颜色必须仍在软化前该帧的色集合里
            fluid_vanilla.assert_on_palette(raw, frames)
    assert_full(stem, frames)

    png = os.path.join(blk_dir, stem + ".png")
    meta = os.path.join(blk_dir, stem + ".png.mcmeta")

    if static:
        # 2026-11-23 气体静止化（2026-12-29 起 static=True 只服务气体）：
        # 只落第 0 帧，且**删掉** .mcmeta（有则删）。液体改走 gen_liquid_water_recolor。
        frame0 = frames[0]
        assert frame0.size == (SIZE, SIZE), (
            "%s static frame is %s, expected %dx%d" % (stem, frame0.size, SIZE, SIZE))
        frame0.save(png)
        if os.path.exists(meta):
            os.remove(meta)
        if verbose:
            print("OK  %-28s %dx%-4d STATIC 1 frame  no .mcmeta  (%s)"
                  % (stem + ".png", SIZE, SIZE, "flow" if flow else "still"))
        return png, {"min": 0, "max": 0, "avg": 0.0}

    assert_all_frames_distinct(stem, frames)
    assert_loop_seamless(stem, frames, dy_per_frame)
    lo, hi, avg = assert_animated(stem, frames)

    sheet = Image.new("RGBA", (SIZE, SIZE * FRAMES))
    for i, im in enumerate(frames):
        sheet.paste(im, (0, i * SIZE))
    sheet.save(png)

    # .mcmeta and PNG are written as a pair: PNG alone shows only frame 1.
    with open(meta, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"animation": {"frametime": FRAMETIME}}, f, ensure_ascii=False, indent=2)
        f.write("\n")

    if verbose:
        print("OK  %-28s %dx%-4d %2d frames  diff %d~%d (avg %.1f)  frametime=%d  (%s)"
              % (stem + ".png", SIZE, SIZE * FRAMES, FRAMES, lo, hi, avg,
                 FRAMETIME, "flow" if flow else "still"))
    return png, {"min": lo, "max": hi, "avg": avg}
