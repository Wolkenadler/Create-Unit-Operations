#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_gas_pipe_mp.py -- source-of-truth generator for unit_operations:gas_pipe.

2026-12-28 reskin round: 「气体管道和智能气体管道直接换皮机械动力流体的吧」

The gas pipe now uses Create's fluid_pipe asset/model STRUCTURE (30 hub models
core_x/y/z + {l,r,u,d,lu,ru,ld,rd,ud,lr}_{x,y,z}, rim_connector arms, rim open
ends, 10x10x10 casing for >=3-way junctions, item/isolated straight segment),
with our own gas-themed 32x32 textures (recoloured from Create's copper pipe
UV layout into the gas family's warm-porcelain / cream palette -- alpha
silhouette and UV layout are preserved so the adapted models sample the right
patches).  2026-12-29: the 2026-12-28 steel/teal reskin was swapped BACK to
warm porcelain (暖瓷) to match gas_tank_v5_* / gas_pump / gas_bottle_b2 /
gas_pipe_C; only COLOR_MAP changed, structure/UVs untouched.

Write set (src/main/resources/assets/unit_operations):
  blockstates/gas_pipe.json
  models/block/gas_pipe/*.json              (33 hub models: core_* + 30 selectors)
  models/block/gas_pipe_core.json           (unconditional inner hub plug)
  models/block/gas_pipe_arm_{dir}.json      (6, adapted from rim_connector/*)
  models/block/gas_pipe_rim_{dir}.json      (6, adapted from rim/*)
  models/block/gas_pipe_casing.json         (adapted from casing.json)
  models/block/gas_pipe_isolated.json       (straight segment, adapted from item.json)
  models/block/gas_pipe_item.json           (item icon, adapted from item.json)
  models/item/gas_pipe.json                 (parent = block/gas_pipe_item)
  textures/block/gas_pipe_pipes.png         (32x32, reskinned pipes.png)
  textures/block/gas_pipe_pipes_connected.png (32x32, reskinned pipes_connected.png)

Old-skin flat models (gas_pipe_cap_*, gas_pipe_mouth_*, gas_pipe_shell, wall_*)
are removed (unreferenced after the reskin).  Textures gas_pipe_C.png /
gas_pipe_particle.png are intentionally left on disk (gas_pipe_C is still read
by check_dark_cavity / selftest group 34/91/94/153 as a legacy gas-family atlas).

Blockstate mapping (our block still has only the 6 vanilla PipeBlock booleans
+ WATERLOGGED + GasPipeBlock's CAP_DIR/CAP_* state-machine props; Create's
dynamic neighbour-capability partials (CONNECTION / DRAIN / RIM) cannot be
queried from a blockstate, so we map them by state only):
  * hub     : Create's 30 selector models, same `when` keys (our booleans have
              the same names) -> straight/corner/tee/cross hub skin;
  * arm     : {d: true} -> gas_pipe_arm_d (Create rim_connector look, the
              pipe-to-pipe DETAILED_CONNECTION partial);
  * open end: {cap_dir: d} -> gas_pipe_arm_d + gas_pipe_rim_d (Create RIM
              partial; only set by GasPipeBlock for a single-connection dead end);
  * casing  : every full 6-boolean assignment with >=3 true -> gas_pipe_casing
              (Create shouldDrawCasing: a 10x10x10 junction box);
  * isolated: all six false -> gas_pipe_isolated (straight segment w/ rims,
              same look as the item and Create's normalized lone pipe).  The
              straight segment is authored along Z (openings north/south); the
              state's `iso_x` boolean (GasPipeBlock.ISO_X, 2026-12-29) picks
              X instead: iso_x=false -> model as-is (Z), iso_x=true -> same
              model with "y": 90 (openings east/west) so placing the pipe in
              front of the player makes an opening face the player;
  * core    : unconditional inner hub plug [5,5,5]-[11,11,11] (hidden inside
              hub/casing/tube; gives check_blockstates its single unconditional
              core selector and blocks see-through in straight runs).

Usage:  python 工具/gen_gas_pipe_mp.py     (no arguments)
"""
import io
import itertools
import json
import os
import re
import shutil
import sys
import zipfile

from PIL import Image

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                              # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")
PREVIEW_OUT = os.path.join(ROOT, "预览", "气体管道")

DIRS = ("up", "down", "north", "south", "east", "west")
SUB = "gas_pipe"

# ---------------------------------------------------------------- palette
# Create copper pipes.png / pipes_connected.png opaque colours -> gas family
# warm-porcelain (暖瓷) palette (2026-12-29 换回暖瓷).  Exact RGB match; an
# unknown opaque colour aborts (fail-closed).
#
# Body ramp = 12 monotonically lighter warm-porcelain tones taken from the rest
# of the gas family (gas_pipe_C / gas_pump / gas_parts / gas_bottle_b2 /
# gas_tank_v5_*): dark outlines #26231f / #3a3631 / #4a453e, mid #7c7768 /
# #a8a292 / #beb8a8, cream base #d8d2c2, highlight #e6e1d3 / #f2eee3.
# Accents: copper #c4602a + brass #c9a24a.  The interior (Create's pure black
# patch) stays very dark warm charcoal #1a1816 (the gas family's near-black
# interior, NOT pure #000000 -- pure black is reserved for the named dark-cavity
# tiles in 工具/dark_tiles.json, which do not include this atlas).
COLOR_MAP = {
    (61, 22, 30):    (38, 35, 31),      # deepest shadow      #26231f
    (91, 41, 36):    (58, 54, 49),      # shadow              #3a3631
    (121, 59, 43):   (74, 69, 62),      # deep shadow         #4a453e
    (144, 73, 49):   (107, 102, 91),    # porcelain dark      #6b665b
    (154, 80, 56):   (124, 119, 104),   # porcelain shade     #7c7768
    (167, 90, 64):   (146, 140, 126),   # porcelain low-mid   #928c7e
    (178, 98, 71):   (168, 162, 146),   # porcelain mid       #a8a292
    (194, 107, 76):  (190, 184, 168),   # porcelain mid-light #beb8a8
    (200, 116, 86):  (208, 202, 184),   # porcelain light     #d0cab8
    (214, 123, 91):  (216, 210, 194),   # porcelain base      #d8d2c2
    (227, 130, 108): (230, 225, 211),   # porcelain highlight #e6e1d3
    (255, 193, 145): (242, 238, 227),   # specular highlight  #f2eee3
    (212, 87, 124):  (196, 96, 42),     # marker pink -> copper #c4602a
    (102, 139, 242): (201, 162, 74),    # marker blue -> brass  #c9a24a
    (0, 0, 0):       (26, 24, 22),      # pure black -> dark warm interior #1a1816
}

TEX_MAP = {
    "create:block/pipes": "unit_operations:block/gas_pipe_pipes",
    "create:block/pipes_connected": "unit_operations:block/gas_pipe_pipes_connected",
    "block/copper_block": "unit_operations:block/gas_pipe_pipes",
}

STATIC_RE = re.compile(r"^(core_[xyz]|[lrud]+_[xyz])$")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(obj, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)


class CreateJar(object):
    def __init__(self, path):
        if not os.path.isfile(path):
            raise SystemExit("missing Create jar: %s" % path)
        self.z = zipfile.ZipFile(path)

    def model(self, rel):
        return json.loads(self.z.read("assets/create/models/block/fluid_pipe/"
                                      + rel).decode("utf-8"))

    def texture(self, name):
        return Image.open(io.BytesIO(
            self.z.read("assets/create/textures/block/" + name))).convert("RGBA")


# ---------------------------------------------------------------- textures
def recolor(im, label):
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    src = im.load()
    dst = out.load()
    unknown = set()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = src[x, y]
            if a == 0:
                dst[x, y] = (0, 0, 0, 0)
                continue
            key = (r, g, b)
            if key not in COLOR_MAP:
                unknown.add(key)
                continue
            nr, ng, nb = COLOR_MAP[key]
            dst[x, y] = (nr, ng, nb, a)
    if unknown:
        raise SystemExit("%s: unmapped Create colours %r" % (label, sorted(unknown)))
    return out


def build_textures(jar):
    tex_dir = os.path.join(RES, "textures", "block")
    made = {}
    for src_name, dst_name in (("pipes.png", "gas_pipe_pipes.png"),
                               ("pipes_connected.png",
                                "gas_pipe_pipes_connected.png")):
        im = recolor(jar.texture(src_name), src_name)
        if im.size != (32, 32):
            raise SystemExit("%s size changed: %r" % (src_name, im.size))
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        data = buf.getvalue()
        write_bytes(os.path.join(tex_dir, dst_name), data)
        made[dst_name] = len(data)
        print("  write textures/block/%s (%dx%d, %d bytes)"
              % (dst_name, im.width, im.height, len(data)))
    return made


# ---------------------------------------------------------------- models
def adapt_model(obj, src_label):
    d = json.loads(json.dumps(obj))
    parent = d.get("parent")
    if isinstance(parent, str):
        prefix = "create:block/fluid_pipe/"
        if parent.startswith(prefix):
            d["parent"] = "unit_operations:block/" + SUB + "/" + parent[len(prefix):]
    tex = d.get("textures")
    if isinstance(tex, dict):
        for k, v in list(tex.items()):
            if v in TEX_MAP:
                tex[k] = TEX_MAP[v]
            elif isinstance(v, str) and v.startswith("create:block/"):
                raise SystemExit("%s: unmapped texture %s" % (src_label, v))
    if "credit" in d:
        d["credit"] = "Unit Operations (adapted from Create fluid_pipe layout)"
    return d


def build_hub_core():
    """Unconditional core: a 6x6x6 inner plug [5,5,5]-[11,11,11].

    Hidden inside the 8x8 hub / 10x10 casing / tube.  Element name "hub" and UV
    rect [0,8,4,12] keep the legacy dark-socket audit (selftest group 34) green
    (that rect maps to tile (0,2) of the reskinned pipes_connected atlas)."""
    faces = {}
    for f in ("north", "south", "east", "west", "up", "down"):
        faces[f] = {"uv": [0.0, 8.0, 4.0, 12.0], "texture": "#0"}
    return {
        "credit": "Unit Operations",
        "textures": {
            "0": "unit_operations:block/gas_pipe_pipes_connected",
            "particle": "unit_operations:block/gas_pipe_pipes",
        },
        "elements": [{
            "name": "hub",
            "from": [5.0, 5.0, 5.0],
            "to": [11.0, 11.0, 11.0],
            "faces": faces,
        }],
    }


def build_models(jar):
    model_dir = os.path.join(RES, "models", "block")
    sub_dir = os.path.join(model_dir, SUB)
    if os.path.isdir(sub_dir):
        shutil.rmtree(sub_dir)
    os.makedirs(sub_dir, exist_ok=True)

    written = []
    # 1) 33 static hub models under models/block/gas_pipe/
    for rel in ("core_x", "core_y", "core_z"):
        obj = adapt_model(jar.model(rel + ".json"), rel)
        write_json(os.path.join(sub_dir, rel + ".json"), obj)
        written.append(SUB + "/" + rel + ".json")
    for axis in "xyz":
        for pre in ("l", "r", "u", "d", "lu", "ru", "ld", "rd", "ud", "lr"):
            rel = "%s_%s" % (pre, axis)
            obj = adapt_model(jar.model(rel + ".json"), rel)
            write_json(os.path.join(sub_dir, rel + ".json"), obj)
            written.append(SUB + "/" + rel + ".json")
    # sanity: exactly the 30+3 expected names in the jar
    imported = [n[len("assets/create/models/block/fluid_pipe/"):]
                for n in jar.z.namelist()
                if n.startswith("assets/create/models/block/fluid_pipe/")
                and n.endswith(".json")
                and n.count("/") == 5]
    static_jar = sorted(os.path.basename(n)[:-5] for n in imported
                        if STATIC_RE.match(os.path.basename(n)[:-5]))
    if len(static_jar) != 33:
        raise SystemExit("expected 33 static Create hub models, got %r" % static_jar)

    # 2) flat arms (rim_connector) + open-end rims (rim)
    for d in DIRS:
        arm = adapt_model(jar.model("rim_connector/%s.json" % d), "rim_connector/" + d)
        write_json(os.path.join(model_dir, "gas_pipe_arm_%s.json" % d), arm)
        written.append("gas_pipe_arm_%s.json" % d)
        rim = adapt_model(jar.model("rim/%s.json" % d), "rim/" + d)
        write_json(os.path.join(model_dir, "gas_pipe_rim_%s.json" % d), rim)
        written.append("gas_pipe_rim_%s.json" % d)

    # 3) casing + item + isolated + core
    casing = adapt_model(jar.model("casing.json"), "casing")
    write_json(os.path.join(model_dir, "gas_pipe_casing.json"), casing)
    written.append("gas_pipe_casing.json")

    item = adapt_model(jar.model("item.json"), "item")
    write_json(os.path.join(model_dir, "gas_pipe_item.json"), item)
    written.append("gas_pipe_item.json")

    isolated = adapt_model(jar.model("item.json"), "item")
    isolated.pop("display", None)
    write_json(os.path.join(model_dir, "gas_pipe_isolated.json"), isolated)
    written.append("gas_pipe_isolated.json")

    write_json(os.path.join(model_dir, "gas_pipe_core.json"), build_hub_core())
    written.append("gas_pipe_core.json")

    # 4) item model parent (keep id / path)
    write_json(os.path.join(RES, "models", "item", "gas_pipe.json"),
               {"parent": "unit_operations:block/gas_pipe_item"})

    # 5) remove stale old-skin flat models
    keep = set(written)
    removed = []
    for fn in sorted(os.listdir(model_dir)):
        if not fn.startswith("gas_pipe_") or not fn.endswith(".json"):
            continue
        if fn in keep:
            continue
        os.remove(os.path.join(model_dir, fn))
        removed.append(fn)
    for fn in removed:
        print("  remove models/block/%s" % fn)
    for fn in written:
        print("  write models/block/%s" % fn)
    return written, removed


# ---------------------------------------------------------------- blockstate
def build_blockstate(jar):
    bs = json.loads(jar.z.read(
        "assets/create/blockstates/fluid_pipe.json").decode("utf-8"))
    mp = [{"apply": {"model": "unit_operations:block/gas_pipe_core"}}]
    n_hub = 0
    for e in bs["multipart"]:
        when = e.get("when")
        ref = e["apply"]["model"]
        prefix = "create:block/fluid_pipe/"
        if not ref.startswith(prefix):
            raise SystemExit("unexpected Create fluid_pipe model ref %r" % ref)
        entry = {"when": dict(when) if when else None,
                 "apply": {"model": "unit_operations:block/" + SUB
                           + "/" + ref[len(prefix):]}}
        if entry["when"] is None:
            raise SystemExit("Create fluid_pipe selector without when?")
        mp.append(entry)
        n_hub += 1
    if n_hub != 30:
        raise SystemExit("expected 30 Create hub selectors, got %d" % n_hub)

    for d in DIRS:
        mp.append({"when": {d: "true"},
                   "apply": {"model": "unit_operations:block/gas_pipe_arm_" + d}})
    for d in DIRS:
        mp.append({"when": {"cap_dir": d},
                   "apply": {"model": "unit_operations:block/gas_pipe_arm_" + d}})
        mp.append({"when": {"cap_dir": d},
                   "apply": {"model": "unit_operations:block/gas_pipe_rim_" + d}})

    casing_n = 0
    for combo in itertools.product(("false", "true"), repeat=len(DIRS)):
        if combo.count("true") >= 3:
            when = {d: v for d, v in zip(DIRS, combo)}
            mp.append({"when": when,
                       "apply": {"model": "unit_operations:block/gas_pipe_casing"}})
            casing_n += 1
    if casing_n != 42:
        raise SystemExit("expected 42 casing selectors, got %d" % casing_n)

    all_false = {d: "false" for d in DIRS}
    # 2026-12-29: isolated straight segment has two orientations.  The authored
    # gas_pipe_isolated model runs along Z (openings north/south); iso_x=false
    # keeps Z (default, old behaviour), iso_x=true rotates "y": 90 so the
    # segment runs along X (openings east/west -> faces a player looking E/W).
    # Both selectors name iso_x explicitly (multipart unspecified keys are
    # wildcards, so leaving it out would apply both and draw the model twice).
    mp.append({"when": dict(all_false, iso_x="false"),
               "apply": {"model": "unit_operations:block/gas_pipe_isolated"}})
    mp.append({"when": dict(all_false, iso_x="true"),
               "apply": {"model": "unit_operations:block/gas_pipe_isolated",
                         "y": 90}})

    write_json(os.path.join(RES, "blockstates", "gas_pipe.json"),
               {"multipart": mp})
    print("  write blockstates/gas_pipe.json (%d multipart entries)" % len(mp))
    return mp


# ---------------------------------------------------------------- audit
def _matches(when, state):
    if not when:
        return True
    for k, v in when.items():
        if state.get(k, "none" if k == "cap_dir" else "false") != v:
            return False
    return True


def model_rel(ref):
    """unit_operations:block/gas_pipe/l_x -> gas_pipe/l_x.json (relative to models/block)."""
    path = ref.split(":", 1)[-1]
    if path.startswith("block/"):
        path = path[len("block/"):]
    return path + ".json"


def audit_assets(mp):
    """Fail-closed: every referenced model exists, every texture ref resolves,
    UV<=16, faces 1..6, and all 71 reachable gas-pipe rendering states
    (64 boolean combos + 6 single-connection cap_dir states + the isolated-X
    orientation) resolve to >=1 model, with the isolated selectors carrying
    the right y rotation (false = Z unrotated, true = X y=90)."""
    model_dir = os.path.join(RES, "models", "block")
    tex_dir = os.path.join(RES, "textures", "block")
    problems = []

    def load_model(ref, seen=None):
        rel = model_rel(ref)
        path = os.path.join(model_dir, rel)
        if not os.path.isfile(path):
            problems.append("missing model %s (%s)" % (ref, rel))
            return {}
        with open(path, encoding="utf-8") as fp:
            return json.load(fp)

    def resolve_tex(ref, model_ns="unit_operations"):
        ns, path = (ref.split(":", 1) if ":" in ref else (model_ns, ref))
        if ns != "unit_operations":
            return None
        p = os.path.join(RES, "textures", path + ".png")
        if not os.path.isfile(p):
            problems.append("missing texture %s (for %r)" % (p, ref))
        return p

    refs = sorted({e["apply"]["model"] for e in mp})
    for ref in refs:
        d = load_model(ref)
        if not d:
            continue
        tex = d.get("textures") or {}
        for k, v in tex.items():
            if isinstance(v, str) and v.startswith("#"):
                continue
            if isinstance(v, str):
                resolve_tex(v)
                if d.get("parent") is None and k == "particle" and \
                        "copper_block" in v:
                    problems.append("%s particle is copper_block" % ref)
        els = d.get("elements") or []
        for i, e in enumerate(els):
            faces = e.get("faces") or {}
            if not (1 <= len(faces) <= 6):
                problems.append("%s element %d faces=%d" % (ref, i, len(faces)))
            for f, sp in faces.items():
                uv = sp.get("uv")
                if uv and max(uv) > 16.0 + 1e-6:
                    problems.append("%s element %d face %s uv=%r >16"
                                    % (ref, i, f, uv))

    # state coverage: 64 boolean states + 6 single-connection cap_dir states
    # + 1 isolated-X orientation (all six false with iso_x=true)
    states = []
    for combo in itertools.product(("false", "true"), repeat=6):
        st = dict(zip(DIRS, combo))
        states.append(st)
        trues = [d for d in DIRS if st[d] == "true"]
        if len(trues) == 0:
            s2 = dict(st)
            s2["iso_x"] = "true"
            states.append(s2)
        if len(trues) == 1:
            s2 = dict(st)
            s2["cap_dir"] = {"up": "down", "down": "up",
                             "north": "south", "south": "north",
                             "east": "west", "west": "east"}[trues[0]]
            states.append(s2)
    for st in states:
        hits = [e for e in mp if _matches(e.get("when"), st)]
        if not hits:
            problems.append("state with no model: %r" % (st,))
        if len(hits) != len({id(x) for x in hits}):
            pass
    # isolated orientation check: iso_x false = unrotated Z, true = y 90 X
    all_false = {d: "false" for d in DIRS}
    for iso_val, want_y in (("false", None), ("true", 90)):
        st = dict(all_false, iso_x=iso_val)
        iso_hits = [e for e in mp if _matches(e.get("when"), st)
                    and e["apply"]["model"].endswith("gas_pipe_isolated")]
        if len(iso_hits) != 1:
            problems.append("isolated iso_x=%s: expected 1 selector, got %d"
                            % (iso_val, len(iso_hits)))
        else:
            y = iso_hits[0]["apply"].get("y")
            if want_y is None and y is not None:
                problems.append("isolated iso_x=false must be unrotated, got y=%r"
                                % (y,))
            if want_y is not None and y != want_y:
                problems.append("isolated iso_x=true must have y=%r, got %r"
                                % (want_y, y))
    # ensure no state applies the same model twice (except distinct models)
    for st in states:
        names = [e["apply"]["model"] for e in mp if _matches(e.get("when"), st)]
        dup = sorted({n for n in names if names.count(n) > 1})
        if dup:
            problems.append("state %r applies model twice: %r" % (st, dup))
    if problems:
        for p in problems:
            print("  [AUDIT FAIL] " + p)
        raise SystemExit(1)
    print("  audit: %d referenced models, %d states covered, 0 problems"
          % (len(refs), len(states)))


def main():
    if len(sys.argv) > 1:
        sys.stderr.write("gen_gas_pipe_mp.py takes no arguments\n")
        return 2
    print("== gen_gas_pipe_mp (Create fluid_pipe structure reskin)")
    jar = CreateJar(JAR)
    build_textures(jar)
    build_models(jar)
    mp = build_blockstate(jar)
    audit_assets(mp)
    print("[OK] gas_pipe skin regenerated deterministically "
          "(%d multipart entries)." % len(mp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
