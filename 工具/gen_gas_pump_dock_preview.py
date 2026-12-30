# -*- coding: utf-8 -*-
"""
gen_gas_pump_dock_preview.py -- BEFORE / AFTER: a gas_pipe docking onto the gas pump.

2026-10-04, the "9 gas_pipe does not recognise gas_pump" fix. The pump used to
register NO fluid capability, so Create's FluidPipeBlock.canConnectTo judged
"not connected" on every face -> the adjacent pipe never grew an arm. After the
fix, only the two real socket faces (authored WEST/EAST) expose a capability.

This script renders the CONNECTION difference from the SAME geometry source as
the shipped assets:
  * the pump body  : pump_lib.assemble("pump_r")  (== models/block/gas_pump.json)
  * the pipe       : gen_gas_pipe_mp.assemble_core() + assemble_arm(dir)
                     (== models/block/gas_pipe_core.json / gas_pipe_arm_*.json)
An unconnected direction shows the bare dark socket; a connected one is covered
by its arm. That arm-vs-no-arm is exactly what canConnectTo decides.

Deliverables (writes ONLY into 预览/气泵接管/ ; nothing existing is touched):
  预览/气泵接管/_west_before.png / _west_after.png
  预览/气泵接管/_east_before.png / _east_after.png
  预览/气泵接管/_connect_board.png
  预览/气泵接管/index.html
  预览/气泵接管/_data.json

Gates (red => exit 1, nothing is silently green):
  * before : no pipe element reaches the pump face (no arm) -- on BOTH sides
  * after  : a pipe element DOES reach the pump face (arm present) -- on BOTH sides
  * render : every written PNG has 3%..97% non-background coverage (not blank)

Usage:
  python gen_gas_pump_dock_preview.py gen
  python gen_gas_pump_dock_preview.py verify
  python gen_gas_pump_dock_preview.py gen --inject=no-arm      # red-proof
  python gen_gas_pump_dock_preview.py gen --inject=arm-before  # red-proof
No arguments is an ERROR (exit 2), never a silent exit 0.

ASCII-only source on purpose (Python on this project reads .py as GBK).
All Chinese text lives in pump_connect_texts.json.
"""

import os
import sys
import json
import base64

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

USAGE = ("usage: python gen_gas_pump_dock_preview.py gen|verify "
         "[--inject=no-arm|arm-before]")

if len(sys.argv) < 2 or sys.argv[1] not in ("gen", "verify"):
    print("[ERROR] need a subcommand.", file=sys.stderr)
    print(USAGE, file=sys.stderr)
    sys.exit(2)

MODE = sys.argv[1]
INJECT = None
for a in sys.argv[2:]:
    if a.startswith("--inject="):
        INJECT = a.split("=", 1)[1]
if INJECT not in (None, "no-arm", "arm-before"):
    print("[ERROR] unknown inject: %r" % INJECT, file=sys.stderr)
    print(USAGE, file=sys.stderr)
    sys.exit(2)

import gas_pipe_lib as GPL          # noqa: E402
import pool_render as PR            # noqa: E402
import pool_lib as PL               # noqa: E402
import gen_pools as GP              # noqa: E402
import gen_gas_pipe_mp as MP        # noqa: E402  (core / arm geometry, single source)
import pump_lib as PUMP             # noqa: E402  (pump body, single source)

from PIL import Image, ImageDraw    # noqa: E402

OUT = os.path.join(ROOT, "预览", "气泵接管")
BG = (26, 24, 22)

with open(os.path.join(HERE, "pump_connect_texts.json"), encoding="utf-8") as fp:
    TX = json.load(fp)


def trim(im, pad=14):
    import numpy as np
    a = np.asarray(im.convert("RGB")).astype(int)
    mask = np.any(np.abs(a - np.array(BG)) > 6, axis=2)
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return im
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(im.width, int(xs.max()) + pad + 1)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(im.height, int(ys.max()) + pad + 1)
    return im.crop((x0, y0, x1, y1))


def coverage(im):
    import numpy as np
    a = np.asarray(im.convert("RGB")).astype(int)
    mask = np.any(np.abs(a - np.array(BG)) > 6, axis=2)
    return float(mask.mean())


def cull(all_els, coarse=0.5):
    orig = PL._sample

    def _step(face, frm, to, step=None):
        return orig(face, frm, to, step=coarse)
    PL._sample = _step
    try:
        PL.resolve_faces(all_els)
    finally:
        PL._sample = orig
    return all_els


def render_scene(textures, batches, az, el, W, ss=2, margin=0.9):
    tris = []
    for els, idx in batches:
        tris.extend(PR.model_tris(els, tex_default=idx))
    all_els = [e for els, _ in batches for e in els]
    x0, y0, z0, x1, y1, z1 = GPL.bbox(all_els)
    center = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)
    im = PR.render(textures, tris, W=W, ss=ss, az=az, el=el, bg=BG,
                   center=center, fit=(x0, y0, z0, x1, y1, z1), margin=margin)
    return trim(im)


def labelled(im, cap):
    f = GP.get_font(15)
    pad = 12
    bar = 34
    sheet = Image.new("RGB", (im.width, im.height + bar), BG)
    sheet.paste(im, (0, 0))
    d = ImageDraw.Draw(sheet)
    d.text((pad, im.height + 8), cap, fill=(232, 226, 216), font=f)
    return sheet


# --------------------------------------------------------------- geometry gates
def reaches_west(els):
    """Is there a WEST-side pipe element reaching the pump boundary at x=0?
    (the arm spans world x -4..0; the bare core only spans -12..-4)"""
    for e in els:
        frm, to = e["frm"], e["to"]
        if frm[0] < -0.5 and -0.5 < to[0] <= 0.5:
            return True
    return False


def reaches_east(els):
    """Is there an EAST-side pipe element reaching the pump boundary at x=16?
    (the arm spans world x 16..20; the bare core only spans 20..28)"""
    for e in els:
        frm, to = e["frm"], e["to"]
        if 15.5 <= frm[0] < 16.5 and to[0] > 16.5:
            return True
    return False


def main():
    os.makedirs(OUT, exist_ok=True)

    pump_els, _gr = PUMP.assemble("pump_r")
    atlas = PUMP.build_atlas()
    tex = PR.to_tex(atlas)
    textures = [tex]

    core = MP.assemble_core()
    arm_e = MP.assemble_arm("east")     # pipe west of the pump -> arm points EAST
    arm_w = MP.assemble_arm("west")     # pipe east of the pump -> arm points WEST

    run_w = GPL.shift(core, -16.0, 0.0, 0.0)
    run_e = GPL.shift(core, 16.0, 0.0, 0.0)
    arm_w_side = GPL.shift(arm_e, -16.0, 0.0, 0.0)
    arm_e_side = GPL.shift(arm_w, 16.0, 0.0, 0.0)

    before_w = cull([e for e in pump_els] + list(run_w))
    before_e = cull([e for e in pump_els] + list(run_e))
    after_w_parts = [e for e in pump_els] + list(run_w)
    after_e_parts = [e for e in pump_els] + list(run_e)
    if INJECT != "no-arm":
        after_w_parts += list(arm_w_side)
        after_e_parts += list(arm_e_side)
    after_w = cull(after_w_parts)
    after_e = cull(after_e_parts)

    if INJECT == "arm-before":
        before_w = cull([e for e in pump_els] + list(run_w) + list(arm_w_side))
        before_e = cull([e for e in pump_els] + list(run_e) + list(arm_e_side))

    # --- gates
    problems = []
    if reaches_west(before_w):
        problems.append("BEFORE west already reaches the pump (arm present)")
    if reaches_east(before_e):
        problems.append("BEFORE east already reaches the pump (arm present)")
    if not reaches_west(after_w):
        problems.append("AFTER west does NOT reach the pump (arm missing)")
    if not reaches_east(after_e):
        problems.append("AFTER east does NOT reach the pump (arm missing)")

    print("pump elements=%d" % len(pump_els))
    print("arm(east)=%d arm(west)=%d" % (len(arm_e), len(arm_w)))
    print("reach west: before=%s after=%s" % (reaches_west(before_w), reaches_west(after_w)))
    print("reach east: before=%s after=%s" % (reaches_east(before_e), reaches_east(after_e)))
    for s in problems:
        print("   [gate] " + s)

    if MODE == "verify":
        print("[verify] connection gates = %s" % (not problems))
        return 0 if not problems else 1

    imgs = {
        "west_before": (render_scene(textures, [(before_w, 0)], 302.0, 26.0, 620),
                        TX["captions"]["west_before"]),
        "west_after": (render_scene(textures, [(after_w, 0)], 302.0, 26.0, 620),
                       TX["captions"]["west_after"]),
        "east_before": (render_scene(textures, [(before_e, 0)], 238.0, 26.0, 620),
                        TX["captions"]["east_before"]),
        "east_after": (render_scene(textures, [(after_e, 0)], 238.0, 26.0, 620),
                       TX["captions"]["east_after"]),
    }
    files = {}
    for key, (im, cap) in imgs.items():
        p = os.path.join(OUT, "_%s.png" % key)
        labelled(im, cap).save(p)
        files[key] = p

    # --- combined 2x2 board
    pad = 12
    tiles = [imgs["west_before"][0], imgs["west_after"][0],
             imgs["east_before"][0], imgs["east_after"][0]]
    cw = max(t.width for t in tiles)
    ch = max(t.height for t in tiles)
    W = pad * 3 + cw * 2
    H = pad * 3 + (ch + 30) * 2 + 34
    board = Image.new("RGB", (W, H), BG)
    bd = ImageDraw.Draw(board)
    bd.text((pad, pad), TX["captions"]["board"], fill=(224, 180, 138, 255),
            font=GP.get_font(18))
    order = [("west_before", 0, 0), ("west_after", 1, 0),
             ("east_before", 0, 1), ("east_after", 1, 1)]
    for key, col, row in order:
        im, cap = imgs[key]
        x = pad + col * (cw + pad)
        y = pad + 34 + row * (ch + 30)
        board.paste(im, (x, y))
        bd.text((x + 2, y + im.height + 4), cap, fill=(196, 188, 176, 255),
                font=GP.get_font(13))
    bp = os.path.join(OUT, "_connect_board.png")
    board.save(bp)
    files["board"] = bp

    # --- coverage gate
    bad_cov = []
    for key, p in files.items():
        c = coverage(Image.open(p))
        if not (0.03 <= c <= 0.97):
            bad_cov.append("%s coverage=%.3f" % (key, c))
    print("render coverage: " + ", ".join(
        "%s=%.3f" % (k, coverage(Image.open(p))) for k, p in files.items()))
    for s in bad_cov:
        print("   [coverage] " + s)

    # --- index.html + data.json
    def b64(path):
        with open(path, "rb") as fp:
            return base64.b64encode(fp.read()).decode("ascii")

    p = ["<!doctype html><html lang='zh'><head><meta charset='utf-8'>",
         "<title>%s</title><style>" % TX["title"],
         "body{margin:0;background:#1b1917;color:#e9e4da;font:14px/1.6 'Segoe UI','Microsoft YaHei',sans-serif}",
         "header{padding:26px 30px 8px}h1{margin:0 0 6px;font-size:22px}",
         "h2{margin:30px 30px 8px;font-size:17px;color:#c4602a;border-left:3px solid #c4602a;padding-left:10px}",
         "p.note{margin:4px 30px 14px;color:#a49b8c;max-width:1240px}",
         ".grid{display:flex;flex-wrap:wrap;gap:12px;padding:0 30px 10px}",
         "figure{margin:0;background:#242220;border:1px solid #3a3631;border-radius:6px;padding:8px}",
         "figure img{display:block;image-rendering:pixelated;background:#151311;border-radius:3px}",
         "figcaption{margin-top:6px;font-size:12px;color:#a49b8c;max-width:900px}",
         ".fact{background:#242220;border:1px solid #3a3631;border-radius:6px;padding:10px 14px;margin:4px 30px 12px;max-width:1240px}",
         "</style></head><body>"]
    p.append("<header><h1>%s</h1><p class='note'>%s</p></header>" % (TX["title"], TX["subtitle"]))
    p.append("<h2>口径与事实</h2><div class='fact'>")
    for k in ("root", "faces", "fix", "before", "after", "note"):
        p.append("<p class='note' style='margin:2px 0'>%s</p>" % TX["facts"][k])
    p.append("</div>")
    p.append("<h2>对照（改前 / 改后）</h2><div class='grid'>")
    p.append('<figure><img style="width:980px" src="data:image/png;base64,%s">'
             '<figcaption>%s</figcaption></figure>' % (b64(files["board"]),
                                                       TX["captions"]["board"]))
    p.append("</div></body></html>")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(p))

    with open(os.path.join(OUT, "_data.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump({"generator": "工具/gen_gas_pump_dock_preview.py",
                   "source_facts": TX["facts"],
                   "gates": {"reach_west_before": reaches_west(before_w),
                             "reach_west_after": reaches_west(after_w),
                             "reach_east_before": reaches_east(before_e),
                             "reach_east_after": reaches_east(after_e)},
                   "connection_problems": problems,
                   "coverage_problems": bad_cov,
                   "files": {k: os.path.relpath(v, ROOT).replace("\\", "/")
                             for k, v in files.items()}},
                  fp, ensure_ascii=False, indent=1)

    if problems or bad_cov:
        print("[FAIL] a gate is red -- see above.")
        return 1
    print("[PASS] before has no arm, after reaches the pump on both sides; renders non-blank.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
