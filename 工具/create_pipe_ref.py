# -*- coding: utf-8 -*-
"""
create_pipe_ref.py -- render Create's OWN fluid pipe (straight from the jar)
with the project's orthographic z-buffer renderer, so we have a real
side-by-side reference for "what does a Create pipe opening look like".

Read-only against the jar. Writes nothing except the PNGs it is asked for
(under a NEW 预览/ dir). ASCII-only source (GBK hazard on this box).
"""

import io
import json
import os
import sys
import zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import pool_render as PR

JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")
PIPE = "assets/create/models/block/fluid_pipe/"
TEXDIR = "assets/create/textures/block/"
# Create model UVs are in 0..16 space; its pipe textures are 32x32, so a UV
# unit is 2 texels. pool_render indexes the texture array in texels.
UVPX = 2.0

# Create texture ref -> column index in the texture list handed to render()
TEX_COLS = ["create:block/pipes", "create:block/pipes_connected"]
TEX_FILES = {"create:block/pipes": TEXDIR + "pipes.png",
             "create:block/pipes_connected": TEXDIR + "pipes_connected.png"}


class Jar(object):
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        self._models = {}
        self._tex = {}

    def model(self, name):
        """name like 'create:block/fluid_pipe/core_x' -> parsed json or None"""
        if name in self._models:
            return self._models[name]
        rel = name.split(":", 1)[1]
        p = "assets/create/models/" + rel + ".json"
        try:
            d = json.loads(self.z.read(p).decode("utf-8"))
        except KeyError:
            d = None
        self._models[name] = d
        return d

    def tex(self, ref):
        if ref not in self._tex:
            im = Image.open(io.BytesIO(self.z.read(TEX_FILES[ref]))).convert("RGBA")
            self._tex[ref] = PR.to_tex(im)
        return self._tex[ref]


def resolve(jar, name):
    """Walk the parent chain: elements/textures inherited unless redefined."""
    texts = {}
    els = None
    cur = name
    seen = set()
    while cur and cur not in seen:
        seen.add(cur)
        m = jar.model(cur)
        if m is None:
            break
        for k, v in (m.get("textures") or {}).items():
            texts.setdefault(k, v)
        if els is None and m.get("elements"):
            els = m["elements"]
        cur = m.get("parent")
    return els or [], texts


def elements(jar, name):
    els, texts = resolve(jar, name)
    out = []
    for e in els:
        frm = tuple(float(v) for v in e["from"])
        to = tuple(float(v) for v in e["to"])
        rot3 = e.get("rotation")
        if rot3 and abs(float(rot3.get("angle", 0))) > 1e-6:
            raise SystemExit("unhandled element rotation in %s: %s" % (name, rot3))
        faces = {}
        for f, spec in e["faces"].items():
            uv = spec["uv"]
            tex = spec.get("texture", "#0")
            ref = texts.get(tex, "create:block/pipes")
            if ref not in TEX_COLS:
                ref = "create:block/pipes"
            col = TEX_COLS.index(ref)
            uvpx = tuple(float(v) * UVPX for v in uv)
            faces[f] = (uvpx, col, spec.get("rotation", 0))
        out.append({"frm": frm, "to": to, "faces": faces})
    return out


def applies(when, state):
    if not when:
        return True
    for k, v in when.items():
        if state.get(k, "false") != v:
            return False
    return True


CONN = ["north", "south", "east", "west", "up", "down"]


def blockstate_elements(jar, state, with_connectors=True):
    """Create splits the pipe into 30 static core models (blockstate) plus
    Java-drawn connection/rim pieces for every CONNECTED face. We emulate both."""
    bs = json.loads(jar.z.read(
        "assets/create/blockstates/fluid_pipe.json").decode("utf-8"))
    out = []
    picked = []
    for e in bs["multipart"]:
        if applies(e.get("when"), state):
            m = e["apply"]["model"]
            out.extend(elements(jar, m))
            picked.append(m.split("/")[-1])
    if with_connectors:
        for d in CONN:
            if state.get(d) == "true":
                out.extend(elements(jar, "create:block/fluid_pipe/connection/" + d))
                out.extend(elements(jar, "create:block/fluid_pipe/rim_connector/" + d))
    return out, picked


def render_state(jar, state, W=520, az=305.0, el=24.0, with_connectors=True):
    els, picked = blockstate_elements(jar, state, with_connectors)
    tris = PR.model_tris(els, tex_default=0)
    texs = [jar.tex(TEX_COLS[0]), jar.tex(TEX_COLS[1])]
    im = PR.render(texs, tris, W=W, ss=2, az=az, el=el,
                   center=(8.0, 8.0, 8.0),
                   fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0), margin=0.82)
    return im, picked


def main():
    if len(sys.argv) > 1:
        sys.stderr.write("create_pipe_ref.py takes no arguments\n")
        sys.exit(2)
    jar = Jar(JAR)
    OUT = os.path.join(ROOT, "预览", "气体管道内腔")
    os.makedirs(OUT, exist_ok=True)
    for name, st in (("create_dead_n", {"north": "true"}),
                     ("create_run_ew", {"east": "true", "west": "true"}),
                     ("create_straight_ud", {"up": "true", "down": "true"})):
        im, picked = render_state(jar, st)
        im.save(os.path.join(OUT, "_%s.png" % name))
        print("%-20s models=%s" % (name, picked))
    print("[OK] create reference renders -> %s" % OUT)


if __name__ == "__main__":
    main()
