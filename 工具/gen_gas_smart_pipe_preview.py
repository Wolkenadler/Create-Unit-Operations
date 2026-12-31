# -*- coding: utf-8 -*-
"""
gen_gas_smart_pipe_preview.py -- 3D self-check preview for the 2026-12-30
gas_smart_pipe "Create smart_fluid_pipe recolour" rework.

Renders our actual blockstate/model JSONs through tools/pool_render.py
(orthographic z-buffer) into 预览/智能气体管道-换色-20261230/:

  gas_smart_states.png   contact sheet: isolated Z/X, straight N-S, corner,
                         tee, 4-way cross, dead-end (arm+rim cap_dir)
  gas_smart_vs_create.png side-by-side: Create's own smart_fluid_pipe/block.json
                         (Create textures) vs our gas_smart_pipe.json (gas
                         recolour) -- same geometry, swapped palette
  tex_gas_smart_pipe*.png enlarged recoloured tiles (16x16 / 32x32)

Read-only against the jar and src assets.  ASCII-only source.
Usage: python 工具/gen_gas_smart_pipe_preview.py   (no arguments)
"""
import io
import json
import math
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pool_render as PR  # noqa: E402

JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")
RES = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
OUT = os.path.join(ROOT, "预览", "智能气体管道-换色-20261230")
DIRS = ("up", "down", "north", "south", "east", "west")


def rot_point(p, origin, axis, angle):
    if not angle:
        return p
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    x, y, z = p[0] - origin[0], p[1] - origin[1], p[2] - origin[2]
    if axis == "x":
        y, z = y * c - z * s, y * s + z * c
    elif axis == "y":
        x, z = x * c + z * s, -x * s + z * c
    else:
        x, y = x * c - y * s, x * s + y * c
    return [x + origin[0], y + origin[1], z + origin[2]]


def rot_model_point(p, xdeg, ydeg):
    """MC BlockModelRotation.by(x, y) = Ry(-y) * Rx(-x) around block center.

    Matches vanilla (FaceBakery): e.g. y=90 maps north->east (0,0,-1)->(1,0,0),
    x=90 maps top->north (0,1,0)->(0,0,-1)."""
    x, y, z = p[0] - 8.0, p[1] - 8.0, p[2] - 8.0
    if xdeg:
        a = math.radians(xdeg)
        c, s = math.cos(a), math.sin(a)
        y, z = y * c + z * s, -y * s + z * c
    if ydeg:
        a = math.radians(ydeg)
        c, s = math.cos(a), math.sin(a)
        x, z = x * c - z * s, x * s + z * c
    return [x + 8.0, y + 8.0, z + 8.0]


class TexStore(object):
    def __init__(self):
        self.cache = {}
        self.jar = zipfile.ZipFile(JAR)

    def get(self, ref):
        if ref in self.cache:
            return self.cache[ref]
        if ref.startswith("create:"):
            p = "assets/create/textures/" + ref.split(":", 1)[1] + ".png"
            im = Image.open(io.BytesIO(self.jar.read(p))).convert("RGBA")
        else:
            p = os.path.join(RES, "textures",
                             ref.split(":", 1)[1] + ".png")
            im = Image.open(p).convert("RGBA")
        self.cache[ref] = np.asarray(im, dtype=np.float32)
        return self.cache[ref]


def load_model(path):
    with open(path, encoding="utf-8") as fp:
        return json.load(fp)


def model_tris(model, texs, store, x_rot=0.0, y_rot=0.0):
    """Build renderer triangles for one model JSON (+ blockstate x/y)."""
    tex_map = model.get("textures") or {}
    tris = []
    for e in model.get("elements") or []:
        frm = [float(v) for v in e["from"]]
        to = [float(v) for v in e["to"]]
        er = e.get("rotation") or {}
        eang = float(er.get("angle", 0) or 0)
        eaxis = er.get("axis", "y")
        eorig = [float(v) for v in er.get("origin", [8, 8, 8])]
        for face, spec in (e.get("faces") or {}).items():
            tref = spec.get("texture", "")
            if tref.startswith("#"):
                tex_ref = tex_map.get(tref[1:], "unit_operations:block/gas_smart_pipe")
            else:
                tex_ref = tref
            if tex_ref not in texs:
                texs[tex_ref] = store.get(tex_ref)
            ti = list(texs.keys()).index(tex_ref)
            arr = texs[tex_ref]
            scale = arr.shape[1] / 16.0
            rect = spec["uv"]
            rect_px = tuple(float(v) * scale for v in rect)
            rot = spec.get("rotation", 0)
            pts = PR._corners(frm, to, face)
            uvs = PR._uv_corners(rect_px, rot)
            pts = [rot_point(p, eorig, eaxis, eang) for p in pts]
            if x_rot or y_rot:
                pts = [rot_model_point(p, x_rot, y_rot) for p in pts]
            sh = PR.SHADE[face]
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [pts[a], pts[b], pts[c]],
                             "uv": [uvs[a], uvs[b], uvs[c]],
                             "shade": sh, "tex": ti})
    return tris


def matches(when, state):
    if not when:
        return True
    for k, v in when.items():
        if state.get(k, "none" if k == "cap_dir" else "false") != v:
            return False
    return True


def render_state(state, store, W=360):
    return render_state_view(state, store, W=W, az=210.0, el=28.0)


def render_state_view(state, store, W=360, az=210.0, el=28.0):
    with open(os.path.join(RES, "blockstates", "gas_smart_pipe.json"),
              encoding="utf-8") as fp:
        bs = json.load(fp)
    texs = {}
    tris = []
    for entry in bs["multipart"]:
        if not matches(entry.get("when"), state):
            continue
        ref = entry["apply"]["model"]
        rel = ref.split(":", 1)[1]
        if rel.startswith("block/"):
            rel = rel[len("block/"):]
        m = load_model(os.path.join(RES, "models", "block", rel + ".json"))
        tris += model_tris(m, texs, store,
                           x_rot=float(entry["apply"].get("x", 0)),
                           y_rot=float(entry["apply"].get("y", 0)))
    im = PR.render(list(texs.values()), tris, W=W, ss=2, az=az, el=el,
                   center=(8.0, 8.0, 8.0),
                   fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0), margin=0.84)
    return im


def render_model_file(path, store, W=360, x_rot=0.0, y_rot=0.0):
    m = load_model(path)
    texs = {}
    tris = model_tris(m, texs, store, x_rot=x_rot, y_rot=y_rot)
    return PR.render(list(texs.values()), tris, W=W, ss=2, az=210.0, el=28.0,
                     center=(8.0, 8.0, 8.0),
                     fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0), margin=0.84)


def create_block_model():
    z = zipfile.ZipFile(JAR)
    return json.loads(z.read(
        "assets/create/models/block/smart_fluid_pipe/block.json").decode("utf-8"))


def contact_sheet(store):
    states = [
        ("isolated Z", {"iso_x": "false"}),
        ("isolated X", {"iso_x": "true"}),
        ("straight N-S", {"north": "true", "south": "true"}),
        ("straight E-W", {"east": "true", "west": "true"}),
        ("straight U-D", {"up": "true", "down": "true"}),
        ("corner N+E", {"north": "true", "east": "true"}),
        ("tee N+E+U", {"north": "true", "east": "true", "up": "true"}),
        ("cross 6-way", {d: "true" for d in DIRS}),
        ("dead-end N", {"north": "true", "cap_dir": "south"}),
        ("dead-end E", {"east": "true", "cap_dir": "west"}),
    ]
    tiles = []
    for label, st in states:
        full = {d: "false" for d in DIRS}
        full.update(st)
        im = render_state(full, store, W=320)
        tiles.append((label, im))
    cols = 5
    rows = (len(tiles) + cols - 1) // cols
    W = tiles[0][1].width
    sheet = Image.new("RGB", (cols * W, rows * (W + 22)), (24, 22, 20))
    d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(tiles):
        x = (i % cols) * W
        y = (i // cols) * (W + 22)
        sheet.paste(im, (x, y))
        d.text((x + 8, y + W + 4), label, fill=(230, 225, 211))
    out = os.path.join(OUT, "gas_smart_states.png")
    sheet.save(out)
    print("  write %s" % out)


def openings_check(store):
    """End-on self-check: looking straight into every pipe mouth must show the
    dark opening (max channel <= 120), never the light striped housing panel."""
    cases = [
        ("straight N-S from N", {"north": "true", "south": "true"}, 270.0, 0.0),
        ("straight E-W from E", {"east": "true", "west": "true"}, 0.0, 0.0),
        ("straight U-D from U", {"up": "true", "down": "true"}, 0.0, 90.0),
        ("corner N+E from N", {"north": "true", "east": "true"}, 270.0, 0.0),
        ("corner N+E from E", {"north": "true", "east": "true"}, 0.0, 0.0),
        ("dead-end N from S", {"north": "true", "cap_dir": "south"}, 90.0, 0.0),
        ("dead-end E from W", {"east": "true", "cap_dir": "west"}, 180.0, 0.0),
        ("dead-end U from U", {"down": "true", "cap_dir": "up"}, 0.0, 90.0),
        ("tee U+N+E from U", {"up": "true", "north": "true", "east": "true"},
         0.0, 90.0),
        ("isolated Z from N", {}, 270.0, 0.0),
        ("isolated X from E", {"iso_x": "true"}, 0.0, 0.0),
    ]
    bad = 0
    for label, st, az, el in cases:
        full = {d: "false" for d in DIRS}
        full.update(st)
        im = render_state_view(full, store, W=120, az=az, el=el)
        c = im.getpixel((60, 60))
        ok = max(c) <= 120
        if not ok:
            bad += 1
        print("  opening %-22s center=%r %s" % (label, c, "OK" if ok else "LIGHT/FAIL"))
    return bad


def openings_sheet(store):
    cases = [
        ("N-S end", {"north": "true", "south": "true"}, 270.0, 0.0),
        ("E-W end", {"east": "true", "west": "true"}, 0.0, 0.0),
        ("U-D end", {"up": "true", "down": "true"}, 0.0, 90.0),
        ("dead-end S", {"north": "true", "cap_dir": "south"}, 90.0, 0.0),
        ("isolated N", {}, 270.0, 0.0),
    ]
    W = 240
    sheet = Image.new("RGB", (len(cases) * W, W + 22), (24, 22, 20))
    d = ImageDraw.Draw(sheet)
    for i, (label, st, az, el) in enumerate(cases):
        full = {q: "false" for q in DIRS}
        full.update(st)
        im = render_state_view(full, store, W=W, az=az, el=el)
        sheet.paste(im, (i * W, 0))
        d.text((i * W + 8, W + 4), label, fill=(230, 225, 211))
    out = os.path.join(OUT, "gas_smart_openings.png")
    sheet.save(out)
    print("  write %s" % out)


def vs_create(store):
    W = 360
    cre_model = _with_tex(create_block_model(),
                          {"2": "create:block/smart_pipe_1",
                           "3": "create:block/smart_pipe_2",
                           "4": "create:block/pipes",
                           "5": "create:block/smart_pipe_3"})
    cre_texs = {}
    cre_tris = model_tris(cre_model, cre_texs, store)
    cre = PR.render(
        list(cre_texs.values()), cre_tris,
        W=W, ss=2, az=210.0, el=28.0, center=(8.0, 8.0, 8.0),
        fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0), margin=0.84)
    ours = render_model_file(
        os.path.join(RES, "models", "block", "gas_smart_pipe.json"), store, W=W)
    sheet = Image.new("RGB", (2 * W, W + 22), (24, 22, 20))
    sheet.paste(cre, (0, 0))
    sheet.paste(ours, (W, 0))
    d = ImageDraw.Draw(sheet)
    d.text((8, W + 4), "Create smart_fluid_pipe/block.json (original)", fill=(230, 225, 211))
    d.text((W + 8, W + 4), "unit_operations:gas_smart_pipe (recoloured)", fill=(230, 225, 211))
    out = os.path.join(OUT, "gas_smart_vs_create.png")
    sheet.save(out)
    print("  write %s" % out)


def _with_tex(src, tex_map):
    m = json.loads(json.dumps(src))
    m["textures"] = dict(tex_map)
    return m


def tile_previews():
    for n in ("gas_smart_pipe.png", "gas_smart_pipe_window.png",
              "gas_smart_pipe_trim.png", "gas_smart_pipe_arm.png"):
        im = Image.open(os.path.join(RES, "textures", "block", n)).convert("RGBA")
        scale = 16
        bg = Image.new("RGBA", (im.width * scale, im.height * scale), (24, 22, 20, 255))
        big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        bg.alpha_composite(big)
        out = os.path.join(OUT, "tex_" + n)
        bg.convert("RGB").save(out)
        print("  write %s" % out)


def main():
    os.makedirs(OUT, exist_ok=True)
    store = TexStore()
    print("== gas_smart_pipe recolour preview")
    tile_previews()
    contact_sheet(store)
    vs_create(store)
    openings_sheet(store)
    bad = openings_check(store)
    if bad:
        print("[FAIL] %d pipe mouth(s) not dark" % bad)
        return 1
    print("[OK] previews -> %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
