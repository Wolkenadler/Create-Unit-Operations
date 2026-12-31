# -*- coding: utf-8 -*-
"""
gen_gas_smart_pipe.py -- single writer for the gas_smart_pipe LOOK
(2026-12-30: "Create smart_fluid_pipe, recoloured" rework).

2026-12-28: smart pipe was a structural reskin of Create smart_fluid_pipe.
2026-12-29: six-arm connection rebuild (multipart, 23 selectors), still using
            four hand-drawn 16x16 tiles for the smart housing.
2026-12-30: the hand-drawn tiles are dropped.  The smart pipe is now literally
            Create's smart_fluid_pipe skin with the gas family palette swapped
            in -- the same "just recolour Create" rule gen_gas_pipe_mp.py uses
            for gas_pipe:

  * textures are Create's own PNGs recoloured pixel-for-pixel (alpha kept):
      textures/block/gas_smart_pipe.png         <- smart_pipe_1.png  (housing)
      textures/block/gas_smart_pipe_window.png  <- smart_pipe_3.png  (housing
                                                   side / dark panel face)
      textures/block/gas_smart_pipe_trim.png    <- smart_pipe_2.png  (45-deg
                                                   hood panels)
      textures/block/gas_smart_pipe_arm.png     <- pipes.png         (32x32 pipe
                                                   atlas; same COLOR_MAP as
                                                   gen_gas_pipe_mp.gas_pipe_pipes)
    Copper/red-brown Create tones -> warm-porcelain ramp (#3a3631..#e6e1d3,
    identical pinning to gen_gas_pipe_mp.COLOR_MAP where both atlases share a
    colour); Create's brass/gold bands -> our brass ramp around #c9a24a.
    Every opaque source colour is mapped explicitly (fail-closed); transparent
    pixels stay transparent; no pure black; brightest channel <= 238.

  * models are Create's smart_fluid_pipe/block.json + item.json and
    fluid_pipe/rim_connector|rim/*.json elements copied verbatim (UVs,
    rotations, texture_size, face culling), only the texture variables point at
    our four recoloured PNGs.  Our block state has six connection booleans +
    cap_dir + iso_x (Create smart pipe has face/facing), so the same adaptation
    as 2026-12-29 stays:
      gas_smart_pipe_core          unconditional hidden plug [5,5,5]-[11,11,11]
      gas_smart_pipe_hub           housing [3,3,3]-[13,13,13] + two 45-deg hood
                                   panels (elements 0..2 of smart block.json),
                                   drawn every state, rotated y=90 for iso_x.
                                   2026-12-30: all 6 housing sides use the
                                   striped smart_pipe_1 panel; the dark
                                   smart_pipe_3 pipe-mouth panel is per-arm.
      gas_smart_pipe_arm_{d}       fluid_pipe/rim_connector/{d}.json (8x8x4)
                                   + a 10x10 dark socket element (texture #1
                                   window) facing out at depth 2.5, so every
                                   connected / cap_dir mouth shows Create's
                                   dark opening, not the housing panel.
      gas_smart_pipe_rim_{d}       fluid_pipe/rim/{d}.json (10x10x2 flange)
      gas_smart_pipe_isolated      smart item.json's 3 pipe elements (2 rims +
                                   full 8x8 tube)
      gas_smart_pipe.json          smart block.json all 4 elements (item icon)

Blockstate (multipart, 23 selectors, unchanged):
  core (unconditional)
  hub  {iso_x: false} / hub {iso_x: true, y: 90}
  arm_d {<d>: "true"}
  arm_d + rim_d {cap_dir: d}
  isolated all-six-false {iso_x: false} / {iso_x: true, y: 90}

Writes (src/main/resources/assets/unit_operations):
  blockstates/gas_smart_pipe.json
  models/block/gas_smart_pipe.json            (full item look, 4 elements)
  models/block/gas_smart_pipe_hub.json
  models/block/gas_smart_pipe_core.json
  models/block/gas_smart_pipe_isolated.json
  models/block/gas_smart_pipe_arm_{up,down,north,south,east,west}.json
  models/block/gas_smart_pipe_rim_{up,down,north,south,east,west}.json
  models/item/gas_smart_pipe.json             (parent = block/gas_smart_pipe)
  textures/block/gas_smart_pipe*.png          (4 textures)

Idempotent: deterministic JSON (indent=2, newline "\\n"), no timestamps.

Usage:  python 工具/gen_gas_smart_pipe.py      (no arguments)
"""
import io
import itertools
import json
import os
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

DIRS = ("up", "down", "north", "south", "east", "west")
OPP = {"up": "down", "down": "up", "north": "south", "south": "north",
       "east": "west", "west": "east"}
FACES = ("north", "south", "east", "west", "up", "down")

# ---------------------------------------------------------------- palette
# Warm porcelain (暖瓷) body ramp + brass accent ramp, same family as
# gen_gas_pipe_mp.COLOR_MAP / gas_pipe_pipes.png and the rest of the gas art.
PORCELAIN = [
    (38, 35, 31),      # #26231f deepest shadow
    (58, 54, 49),      # #3a3631 shadow
    (74, 69, 62),      # #4a453e deep shadow
    (107, 102, 91),    # #6b665b porcelain dark
    (124, 119, 104),   # #7c7768 porcelain shade
    (146, 140, 126),   # #928c7e porcelain low-mid
    (168, 162, 146),   # #a8a292 porcelain mid
    (190, 184, 168),   # #beb8a8 porcelain mid-light
    (208, 202, 184),   # #d0cab8 porcelain light
    (216, 210, 194),   # #d8d2c2 porcelain base
    (230, 225, 211),   # #e6e1d3 porcelain highlight
]
BRASS = [
    (150, 120, 54),    # #967836 brass deep
    (170, 138, 62),    # #aa8a3e brass dark
    (196, 160, 78),    # #c4a04e brass mid-dark
    (212, 176, 92),    # #d4b05c brass mid
    (224, 192, 116),   # #e0c074 brass light
    (234, 206, 136),   # #eace88 brass highlight
    (238, 214, 150),   # #eed696 brass specular (max channel 238)
]
SMART_PALETTE = frozenset(PORCELAIN + BRASS)

# Create smart_pipe_1/2/3.png opaque colours -> gas palette.  Colours shared
# with Create pipes.png are pinned to the exact same targets as
# gen_gas_pipe_mp.COLOR_MAP (copper ramp -> porcelain ramp); the extra gold /
# brown tones of smart_pipe_1/2 keep their relative lightness: copper-browns
# -> porcelain, brass/gold bands -> brass ramp -> dark outlines -> charcoal.
SMART_COLOR_MAP = {
    # --- dark outlines / sockets
    (89, 36, 36):    (58, 54, 49),      # darkest corner   -> #3a3631
    (104, 55, 44):   (74, 69, 62),      # dark outline     -> #4a453e
    (114, 71, 49):   (74, 69, 62),      # dark brown       -> #4a453e
    (135, 81, 55):   (107, 102, 91),    # brown shadow     -> #6b665b
    # --- copper / red-brown panel tones -> porcelain (pinned to gas_pipe)
    (154, 80, 56):   (124, 119, 104),   # -> #7c7768
    (150, 95, 64):   (124, 119, 104),   # -> #7c7768
    (167, 90, 64):   (146, 140, 126),   # -> #928c7e
    (158, 105, 71):  (146, 140, 126),   # -> #928c7e
    (178, 98, 71):   (168, 162, 146),   # -> #a8a292
    (164, 107, 71):  (168, 162, 146),   # -> #a8a292
    (175, 121, 79):  (146, 140, 126),   # -> #928c7e
    (194, 107, 76):  (190, 184, 168),   # -> #beb8a8
    (200, 116, 86):  (208, 202, 184),   # -> #d0cab8
    (214, 123, 91):  (216, 210, 194),   # -> #d8d2c2
    (227, 130, 108): (230, 225, 211),   # -> #e6e1d3
    # --- brass / gold bands -> brass ramp
    (191, 142, 85):  (170, 138, 62),    # #aa8a3e
    (206, 160, 90):  (196, 160, 78),    # #c4a04e
    (228, 183, 99):  (212, 176, 92),    # #d4b05c
    (247, 203, 108): (224, 192, 116),   # #e0c074
    (251, 220, 125): (234, 206, 136),   # #eace88
    (255, 235, 140): (238, 214, 150),   # #eed696
}

# Source PNG in the Create jar -> our local texture file.
SMART_TEX_FILES = {
    "smart_pipe_1.png": "gas_smart_pipe.png",          # housing panels
    "smart_pipe_3.png": "gas_smart_pipe_window.png",   # housing dark face
    "smart_pipe_2.png": "gas_smart_pipe_trim.png",     # 45-deg hood panels
}
EXPECTED_TEX_SIZES = {
    "gas_smart_pipe.png": (16, 16),
    "gas_smart_pipe_window.png": (16, 16),
    "gas_smart_pipe_trim.png": (16, 16),
    "gas_smart_pipe_arm.png": (32, 32),
}

# Create smart_fluid_pipe/block.json texture keys -> our texture variable ids
# (and block.json "5" = smart_pipe_3 = window, "2" = smart_pipe_1 = housing).
TEX_KEY_MAP = {
    "2": "0",   # create:block/smart_pipe_1 -> gas_smart_pipe
    "5": "1",   # create:block/smart_pipe_3 -> gas_smart_pipe_window
    "4": "2",   # create:block/pipes        -> gas_smart_pipe_arm (32x32)
    "3": "3",   # create:block/smart_pipe_2 -> gas_smart_pipe_trim
}
TEX_REFS = {
    "0": "unit_operations:block/gas_smart_pipe",
    "1": "unit_operations:block/gas_smart_pipe_window",
    "2": "unit_operations:block/gas_smart_pipe_arm",
    "3": "unit_operations:block/gas_smart_pipe_trim",
    "particle": "unit_operations:block/gas_smart_pipe",
}
# Create smart_fluid_pipe/item.json texture keys ("1" = pipes = pipe walls)
ITEM_TEX_KEY_MAP = {
    "1": "2",   # create:block/pipes -> gas_smart_pipe_arm
}

# gen_gas_pipe_mp.COLOR_MAP (the gas_pipe recolor truth) is imported for the
# pipe atlas so gas_smart_pipe_arm.png stays byte-identical to gas_pipe_pipes.
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gen_gas_pipe_mp as _GP  # noqa: E402


class CreateJar(object):
    def __init__(self, path):
        if not os.path.isfile(path):
            raise SystemExit("missing Create jar: %s" % path)
        self.z = zipfile.ZipFile(path)

    def json(self, rel):
        return json.loads(self.z.read("assets/create/models/block/" + rel)
                          .decode("utf-8"))

    def texture(self, name):
        return Image.open(io.BytesIO(
            self.z.read("assets/create/textures/block/" + name))).convert("RGBA")


def recolor_smart(im, label):
    """Recolour Create smart_pipe_1/2/3 in the gas palette (fail-closed)."""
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
            if key not in SMART_COLOR_MAP:
                unknown.add(key)
                continue
            nr, ng, nb = SMART_COLOR_MAP[key]
            if (nr, ng, nb) not in SMART_PALETTE:
                raise SystemExit("%s: target %r not in gas palette"
                                 % (label, (nr, ng, nb)))
            dst[x, y] = (nr, ng, nb, a)
    if unknown:
        raise SystemExit("%s: unmapped Create colours %r"
                         % (label, sorted(unknown)))
    return out


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def build_textures(jar):
    tex_dir = os.path.join(RES, "textures", "block")
    os.makedirs(tex_dir, exist_ok=True)
    written = []
    # 1) Create smart_pipe_1/2/3 -> our three 16x16 smart textures.
    for src_name, dst_name in SMART_TEX_FILES.items():
        im = recolor_smart(jar.texture(src_name), src_name)
        if im.size != EXPECTED_TEX_SIZES[dst_name]:
            raise SystemExit("%s size changed: %r" % (src_name, im.size))
        data = png_bytes(im)
        with open(os.path.join(tex_dir, dst_name), "wb") as fp:
            fp.write(data)
        written.append(dst_name)
        print("  write textures/block/%s (recolour of create:block/%s, %dx%d, %d bytes)"
              % (dst_name, src_name[:-4], im.width, im.height, len(data)))
    # 2) Create pipes.png -> our 32x32 arm atlas, through the exact gas_pipe
    #    COLOR_MAP so it matches gas_pipe_pipes.png byte for byte.
    arm_im = _GP.recolor(jar.texture("pipes.png"), "pipes.png")
    if arm_im.size != EXPECTED_TEX_SIZES["gas_smart_pipe_arm.png"]:
        raise SystemExit("pipes.png size changed: %r" % (arm_im.size,))
    arm_data = png_bytes(arm_im)
    with open(os.path.join(tex_dir, "gas_smart_pipe_arm.png"), "wb") as fp:
        fp.write(arm_data)
    written.append("gas_smart_pipe_arm.png")
    print("  write textures/block/gas_smart_pipe_arm.png (recolour of create:block/pipes, "
          "%dx%d, %d bytes)" % (arm_im.width, arm_im.height, len(arm_data)))
    return written


def clone(obj):
    return json.loads(json.dumps(obj))


def build_full_model(jar):
    """Item / legacy block model: housing + hood + full-length arm (4 elements)."""
    src = jar.json("smart_fluid_pipe/block.json")
    els = []
    for e in clone(src.get("elements") or []):
        for spec in (e.get("faces") or {}).values():
            tk = spec.get("texture", "").lstrip("#")
            if tk not in TEX_KEY_MAP:
                raise SystemExit("unexpected smart_fluid_pipe texture key %r" % tk)
            spec["texture"] = "#" + TEX_KEY_MAP[tk]
        els.append(e)
    if len(els) != 4:
        raise SystemExit("expected 4 smart_fluid_pipe block elements, got %d" % len(els))
    return {
        "credit": "Unit Operations (recoloured from Create smart_fluid_pipe)",
        "parent": src.get("parent", "block/block"),
        "textures": dict(TEX_REFS),
        "elements": els,
    }


def build_hub_model(jar):
    """Smart housing [3,3,3]-[13,13,13] + two 45-degree header panels.

    Drops Create's element whose faces use the pipes texture ("4" = arm) so
    the housing can be drawn once for every connection state; the arms are
    separate selector models.

    2026-12-30 opening fix: Create's smart pipe only ever pipes along ONE
    facing axis, so its housing hard-codes the dark smart_pipe_3 panel on
    north/south (the faces behind the two pipe mouths).  Our six-arm block can
    pipe along ANY direction, so a fixed N/S dark face left E/W/U/D mouths
    showing the light striped smart_pipe_1 panel.  The housing now keeps the
    striped panel on all six faces; the dark pipe-mouth panel is drawn per arm
    by the socket element in gas_smart_pipe_arm_{d} (10x10 window panel at
    depth 2.5, in front of the housing face at depth 3).

    The 45-degree hood sits on top of the housing and would hide an up mouth
    (or up dead-end rim), so the blockstate rotates this hub model (x/y) to
    park the hood on a direction that has NO arm (see hub_rotation_for)."""
    src = jar.json("smart_fluid_pipe/block.json")
    els = []
    for e in clone(src.get("elements") or []):
        faces = e.get("faces") or {}
        keys = {spec.get("texture", "").lstrip("#") for spec in faces.values()}
        if "4" in keys:
            continue
        for spec in faces.values():
            tk = spec.get("texture", "").lstrip("#")
            if tk not in TEX_KEY_MAP:
                raise SystemExit("unexpected smart_fluid_pipe texture key %r" % tk)
            spec["texture"] = "#" + TEX_KEY_MAP[tk]
        els.append(e)
    if len(els) != 3:
        raise SystemExit("expected 3 smart hub elements (housing+2 hood), got %d" % len(els))
    # sanity: housing box is the 10x10x10 center, hood elements carry 45 deg
    if els[0].get("from") != [3, 3, 3] or els[0].get("to") != [13, 13, 13]:
        raise SystemExit("smart hub housing box changed: %r..%r"
                         % (els[0].get("from"), els[0].get("to")))
    if not any((e.get("rotation") or {}).get("angle") == 45 for e in els[1:]):
        raise SystemExit("smart hub lost its 45-degree hood panels")
    # all housing sides striped (pipe mouths get their dark panel from arms)
    for fname in ("north", "south"):
        if fname in els[0]["faces"]:
            els[0]["faces"][fname]["texture"] = "#0"
    return {
        "credit": "Unit Operations (recoloured from Create smart_fluid_pipe)",
        "textures": {
            "0": TEX_REFS["0"],
            "3": TEX_REFS["3"],
            "particle": TEX_REFS["particle"],
        },
        "elements": els,
    }


def build_isolated_model(jar):
    """Isolated straight segment: full 8x8 tube along Z + two 10x10 end rims.

    Takes exactly the three pipe elements of Create's smart_fluid_pipe/item.json
    (all faces on the pipes texture "#1": both rims and the arm); the housing
    and hood come from the always-on hub selector and must not be duplicated."""
    src = jar.json("smart_fluid_pipe/item.json")
    els = []
    for e in clone(src.get("elements") or []):
        faces = e.get("faces") or {}
        keys = {spec.get("texture", "").lstrip("#") for spec in faces.values()}
        if keys != {"1"}:
            continue
        for spec in faces.values():
            spec["texture"] = "#" + ITEM_TEX_KEY_MAP["1"]
        els.append(e)
    if len(els) != 3:
        raise SystemExit("expected 3 smart pipe elements (2 rims + arm), got %d" % len(els))
    boxes = sorted((tuple(e["from"]), tuple(e["to"])) for e in els)
    want = sorted([((3, 3, 0), (13, 13, 2)),
                   ((3, 3, 14), (13, 13, 16)),
                   ((4, 4, 0), (12, 12, 16))])
    if boxes != want:
        raise SystemExit("smart isolated geometry mismatch: %r" % (boxes,))
    return {
        "credit": "Unit Operations (recoloured from Create smart_fluid_pipe item)",
        "parent": src.get("parent", "block/block"),
        "textures": {
            "2": TEX_REFS["2"],
            "particle": TEX_REFS["particle"],
        },
        "elements": els,
    }


def adapt_fluid_part(jar, rel, label):
    """Adapt Create fluid_pipe/rim_connector|rim/<d>.json to our arm texture #2.

    Keeps Create's element verbatim (UVs, rotation, cullface, name) and its
    texture_size [32,32]; only the face texture moves from #0 to #2."""
    src = jar.json(rel)
    els = clone(src.get("elements") or [])
    if len(els) != 1:
        raise SystemExit("%s: expected 1 element, got %d" % (label, len(els)))
    for e in els:
        for spec in (e.get("faces") or {}).values():
            if spec.get("texture") != "#0":
                raise SystemExit("%s: unexpected face texture %r"
                                 % (label, spec.get("texture")))
            spec["texture"] = "#2"
    out = {
        "credit": "Unit Operations (recoloured from Create fluid_pipe layout)",
        "textures": {
            "2": TEX_REFS["2"],
            "particle": TEX_REFS["particle"],
        },
        "elements": els,
    }
    if "texture_size" in src:
        out["texture_size"] = src["texture_size"]
    return out


ARM_AXIS = {"up": 1, "down": 1, "north": 2, "south": 2, "east": 0, "west": 0}
ARM_OUTER = {"up": 16, "down": 0, "north": 0, "south": 16, "east": 16, "west": 0}
# Dark pipe-mouth panel: plane sits 2.5 units in from the block face, between
# the rim box (0..2) and the housing face (3 / 13).  It is the same 10x10
# smart_pipe_3 dark panel Create shows behind its smart-pipe tube (gas window
# texture #1, UV [3,3,13,13] = the whole 10x10 opaque panel).
SOCKET_DEPTH = 2.5
SOCKET_THICK = 0.01


def build_socket_element(d):
    """10x10 dark pipe-mouth panel facing out through the arm opening.

    Without it, looking into an arm stub showed the hub housing face behind it:
    dark on the fixed N/S faces but the LIGHT striped panel on E/W/up/down
    (the 2026-12-30 in-game 'ends show a light plane, no black hole' bug)."""
    axis = ARM_AXIS[d]
    outer = ARM_OUTER[d]
    c = SOCKET_DEPTH if outer == 0 else 16.0 - SOCKET_DEPTH
    lo = [3.0, 3.0, 3.0]
    hi = [13.0, 13.0, 13.0]
    if outer == 0:
        lo[axis] = c - SOCKET_THICK
        hi[axis] = c
    else:
        lo[axis] = c
        hi[axis] = c + SOCKET_THICK
    return {
        "name": "socket_" + d,
        "from": lo,
        "to": hi,
        "faces": {d: {"uv": [3, 3, 13, 13], "texture": "#1"}},
    }


def build_arm_model(jar, d):
    m = adapt_fluid_part(jar, "fluid_pipe/rim_connector/%s.json" % d,
                         "arm_" + d)
    e = m["elements"][0]
    # 2026-12-29 geometry contract: 8x8 arm stub, 4 deep from the block face.
    axis = ARM_AXIS[d]
    f, t = e["from"], e["to"]
    span = sorted((f[axis], t[axis]))
    if span != [0, 4] and span != [12, 16]:
        raise SystemExit("arm_%s depth changed: %r" % (d, span))
    # 2026-12-30: dark pipe-mouth panel inside the opening (texture #1 window).
    m["textures"]["1"] = TEX_REFS["1"]
    sock = build_socket_element(d)
    m["elements"].append(sock)
    # geometry sanity: socket at depth 2.5, 10x10, clear of rim (..2) and
    # housing face (3 / 13).
    sf, st = sock["from"], sock["to"]
    sspan = sorted((sf[axis], st[axis]))
    outer = ARM_OUTER[d]
    want = ([SOCKET_DEPTH - SOCKET_THICK, SOCKET_DEPTH] if outer == 0
            else [16.0 - SOCKET_DEPTH, 16.0 - SOCKET_DEPTH + SOCKET_THICK])
    if sspan != want:
        raise SystemExit("socket_%s depth wrong: %r" % (d, sspan))
    if any((sf[i], st[i]) != (3.0, 13.0) for i in range(3) if i != axis):
        raise SystemExit("socket_%s cross-section not 10x10: %r..%r" % (d, sf, st))
    return m


def build_rim_model(jar, d):
    m = adapt_fluid_part(jar, "fluid_pipe/rim/%s.json" % d, "rim_" + d)
    e = m["elements"][0]
    f, t = e["from"], e["to"]
    axis = {"up": 1, "down": 1, "north": 2, "south": 2, "east": 0, "west": 0}[d]
    span = sorted((f[axis], t[axis]))
    if span not in ([0, 2], [14, 16]):
        raise SystemExit("rim_%s depth changed: %r" % (d, span))
    other = [i for i in range(3) if i != axis]
    if any((min(f[i], t[i]), max(f[i], t[i])) != (3, 13) for i in other):
        raise SystemExit("rim_%s flange is not 10x10: %r..%r" % (d, f, t))
    return m


def build_core_model():
    """Hidden inner plug [5,5,5]-[11,11,11] (gas_pipe_core convention)."""
    faces = {}
    for f in FACES:
        faces[f] = {"uv": [0.0, 0.0, 16.0, 16.0], "texture": "#0"}
    return {
        "credit": "Unit Operations",
        "textures": {
            "0": TEX_REFS["0"],
            "particle": TEX_REFS["particle"],
        },
        "elements": [{
            "name": "smart_core",
            "from": [5.0, 5.0, 5.0],
            "to": [11.0, 11.0, 11.0],
            "faces": faces,
        }],
    }


# ---------------------------------------------------------------- hub parking
# The 45-degree hood sits on top of the hub housing; the blockstate rotates
# the hub model so the hood is parked on a direction WITHOUT an arm (arms =
# <d>=true or cap_dir=d).  Priority = up (default, unrotated), then down, then
# south/north/east/west.  All six armed (cross) -> up (all mouths connected).
#
# MC blockstate rotation is BlockModelRotation.by(x, y) = Ry(-y) * Rx(-x).
# Measured on the Create hood (which reaches ~y=18.7 when unrotated):
#   up     (0, 0)      hood on +Y (Create default)
#   down   (180, 0)    hood on -Y
#   north  (90, 0)     hood on -Z
#   east   (90, 90)    hood on +X
#   south  (90, 180)   hood on +Z
#   west   (90, 270)   hood on -X
# iso_x=true rotates the whole blockstate y by +90.
HUB_PARK_PRIORITY = ("up", "down", "south", "north", "east", "west")
HUB_PARK_ROT = {
    "up": (0, 0), "down": (180, 0), "north": (90, 0),
    "east": (90, 90), "south": (90, 180), "west": (90, 270),
}


def hub_park_face(arms):
    for d in HUB_PARK_PRIORITY:
        if d not in arms:
            return d
    return "up"


def hub_rotation_for(arms, iso_x):
    """(face, x, y) for the hooded hub under this arm set + iso_x."""
    face = hub_park_face(arms)
    x, y = HUB_PARK_ROT[face]
    if iso_x:
        y = (y + 90) % 360
    return face, x, y


def _reachable_states():
    """148 hub-facing patterns?  Actually 140 reachable render states:
    64 boolean combos x iso_x, plus 6 single-connection states x 2 iso_x.
    Normalised with cap_dir='none' when absent."""
    states = []
    for combo in itertools.product(("false", "true"), repeat=6):
        for iso in ("false", "true"):
            st = dict(zip(DIRS, combo))
            st["iso_x"] = iso
            st["cap_dir"] = "none"
            states.append(st)
            trues = [d for d in DIRS if st[d] == "true"]
            if len(trues) == 1:
                s2 = dict(st)
                s2["cap_dir"] = OPP[trues[0]]
                states.append(s2)
    return states


def hub_selectors():
    """Disjoint conjunction cover of the reachable states for the hub model.

    Each state matches EXACTLY ONE hub selector, whose apply (x, y) parks the
    45-degree hood on a non-arm face (see hub_rotation_for).  Greedy cube
    minimisation keeps the blockstate compact (26 selectors for 140 states);
    the output order is canonical so regeneration is idempotent."""
    states = _reachable_states()
    props = list(DIRS) + ["cap_dir", "iso_x"]

    def arms_of(st):
        return frozenset(d for d in DIRS
                         if st[d] == "true" or st["cap_dir"] == d)

    def tgt_of(st):
        return hub_rotation_for(arms_of(st), st["iso_x"] == "true")

    def matches(cube, st):
        return all(st[k] == v for k, v in cube.items())

    covered = set()
    cubes = []
    for tgt in sorted(set(tgt_of(s) for s in states)):
        remaining = [i for i, s in enumerate(states)
                     if tgt_of(s) == tgt and i not in covered]
        while remaining:
            best = None
            for i in remaining:
                st = states[i]
                cube = {k: st[k] for k in props}
                for k in props:
                    if k not in cube:
                        continue
                    trial = dict(cube)
                    del trial[k]
                    ok = True
                    for j, o in enumerate(states):
                        if matches(trial, o) and (j in covered or tgt_of(o) != tgt):
                            ok = False
                            break
                    if ok:
                        cube = trial
                cov = frozenset(j for j in remaining if matches(cube, states[j]))
                if best is None or len(cov) > len(best[1]):
                    best = (cube, cov)
            cubes.append((tgt, best[0]))
            covered |= set(best[1])
            remaining = [i for i in remaining if i not in covered]

    out = []
    for (face, x, y), cube in cubes:
        when = {k: cube[k] for k in sorted(cube)}
        apply = {"model": "unit_operations:block/gas_smart_pipe_hub"}
        if x:
            apply["x"] = x
        if y:
            apply["y"] = y
        out.append(((x, y, tuple(sorted(cube.items()))), {"when": when,
                                                          "apply": apply}))
    out.sort(key=lambda item: item[0])
    return [e for _, e in out]


def build_blockstate():
    """47-selector multipart: our six-arm state machine + Create smart housing.

    core (1) + hub (26 parking cubes) + 6 arms + 6 cap_dir arm + 6 cap_dir rim
    + 2 isolated = 47.  The hub model itself is not duplicated: the hood is
    rotated (x/y) off every arm direction, so no arm mouth / dead-end rim is
    covered by the hood."""
    base = "unit_operations:block/gas_smart_pipe_"
    mp = [{"apply": {"model": base + "core"}}]
    mp.extend(hub_selectors())
    for d in DIRS:
        mp.append({"when": {d: "true"},
                   "apply": {"model": base + "arm_" + d}})
    for d in DIRS:
        mp.append({"when": {"cap_dir": d},
                   "apply": {"model": base + "arm_" + d}})
        mp.append({"when": {"cap_dir": d},
                   "apply": {"model": base + "rim_" + d}})
    all_false = {d: "false" for d in DIRS}
    mp.append({"when": dict(all_false, iso_x="false"),
               "apply": {"model": base + "isolated"}})
    mp.append({"when": dict(all_false, iso_x="true"),
               "apply": {"model": base + "isolated", "y": 90}})
    return {"multipart": mp}


def write_json(rel, obj):
    path = os.path.join(RES, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(obj, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    print("  write %s" % rel)


# ---------------------------------------------------------------- audit
def _matches(when, state):
    if not when:
        return True
    for k, v in when.items():
        if state.get(k, "none" if k == "cap_dir" else "false") != v:
            return False
    return True


def audit_textures():
    problems = []
    tex_dir = os.path.join(RES, "textures", "block")
    for name, want in EXPECTED_TEX_SIZES.items():
        p = os.path.join(tex_dir, name)
        if not os.path.isfile(p):
            problems.append("missing texture %s" % name)
            continue
        im = Image.open(p).convert("RGBA")
        if im.size != want:
            problems.append("%s size %r != %r" % (name, im.size, want))
        pixels = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") \
            else list(im.getdata())
        opaque = [px for px in pixels if px[3] != 0]
        if not opaque:
            problems.append("%s has no opaque pixels" % name)
        for px in opaque:
            if px[:3] not in SMART_PALETTE:
                problems.append("%s colour %r not in gas palette" % (name, px[:3]))
                break
            if px[:3] == (0, 0, 0):
                problems.append("%s contains pure black" % name)
                break
            if max(px[:3]) > 238:
                problems.append("%s brightest channel > 238" % name)
                break
            if px[3] != 255:
                problems.append("%s has semi-transparent pixels" % name)
                break
        # no pure-black / fully transparent hacks: shape must match Create's
        alpha = {px[3] for px in pixels}
        if not alpha <= {0, 255}:
            problems.append("%s alpha values %r not binary" % (name, sorted(alpha)))
    # arm atlas must equal gas_pipe_pipes.png (same recolor of create:block/pipes)
    arm = os.path.join(tex_dir, "gas_smart_pipe_arm.png")
    gp_pipes = os.path.join(tex_dir, "gas_pipe_pipes.png")
    if os.path.isfile(arm) and os.path.isfile(gp_pipes):
        with open(arm, "rb") as a, open(gp_pipes, "rb") as b:
            if a.read() != b.read():
                problems.append("gas_smart_pipe_arm.png differs from gas_pipe_pipes.png")
    return problems


def audit_assets(mp):
    """Fail-closed: every referenced model exists, UV<=16, faces 1..6, and all
    64 connection states x iso_x (x cap_dir for single connections) resolve to
    exactly core + hub + arms + mouth rims + (isolated when zero)."""
    model_dir = os.path.join(RES, "models", "block")
    tex_dir = os.path.join(RES, "textures", "block")
    problems = []

    def load_model(ref):
        path = ref.split(":", 1)[-1]
        if path.startswith("block/"):
            path = path[len("block/"):]
        p = os.path.join(model_dir, path + ".json")
        if not os.path.isfile(p):
            problems.append("missing model %s" % ref)
            return None
        with open(p, encoding="utf-8") as fp:
            return json.load(fp)

    refs = sorted({e["apply"]["model"] for e in mp})
    for ref in refs:
        d = load_model(ref)
        if not d:
            continue
        for k, v in (d.get("textures") or {}).items():
            if not (isinstance(v, str) and v.startswith("unit_operations:")):
                problems.append("%s texture %s is not unit_operations" % (ref, v))
                continue
            path = v.split(":", 1)[1]
            if path.startswith("block/"):
                path = path[len("block/"):]
            p = os.path.join(tex_dir, path + ".png")
            if not os.path.isfile(p):
                problems.append("%s texture %s missing" % (ref, v))
        for i, e in enumerate(d.get("elements") or []):
            faces = e.get("faces") or {}
            if not (1 <= len(faces) <= 6):
                problems.append("%s element %d faces=%d" % (ref, i, len(faces)))
            for f, sp in faces.items():
                uv = sp.get("uv")
                if uv and (len(uv) != 4 or min(uv) < 0 or max(uv) > 16.0 + 1e-6):
                    problems.append("%s element %d face %s uv=%r" % (ref, i, f, uv))

    states = []
    for combo in itertools.product(("false", "true"), repeat=6):
        for iso in ("false", "true"):
            st = dict(zip(DIRS, combo))
            st["iso_x"] = iso
            states.append(st)
            trues = [d for d in DIRS if st[d] == "true"]
            if len(trues) == 1:
                s2 = dict(st)
                s2["cap_dir"] = OPP[trues[0]]
                states.append(s2)
    for st in states:
        hits = [e for e in mp if _matches(e.get("when"), st)]
        names = [e["apply"]["model"] for e in hits]
        dup = sorted({n for n in names if names.count(n) > 1})
        if dup:
            problems.append("state %r applies twice: %r" % (st, dup))
        trues = [d for d in DIRS if st[d] == "true"]
        cap = st.get("cap_dir")
        want_core = 1
        want_hub = 1
        want_iso = 1 if not trues else 0
        got = lambda suffix: sum(1 for n in names if n.endswith(suffix))
        if got("_core") != want_core:
            problems.append("state %r core=%d" % (st, got("_core")))
        if got("_isolated") != want_iso:
            problems.append("state %r isolated=%d" % (st, got("_isolated")))
        if want_iso:
            iso_hit = [e for e in hits if e["apply"]["model"].endswith("_isolated")][0]
            want_y = 90 if st["iso_x"] == "true" else 0
            if iso_hit["apply"].get("y", 0) != want_y:
                problems.append("state %r isolated y=%r" % (st, iso_hit["apply"].get("y")))
        up_arm = st.get("up") == "true" or cap == "up"
        hub_hits = [e for e in hits
                    if e["apply"]["model"].endswith("_hub")]
        if len(hub_hits) != want_hub:
            problems.append("state %r hub=%d" % (st, len(hub_hits)))
        else:
            arms = {d for d in DIRS
                    if st.get(d) == "true" or cap == d}
            face, wx, wy = hub_rotation_for(arms, st["iso_x"] == "true")
            ap = hub_hits[0]["apply"]
            if (ap.get("x", 0), ap.get("y", 0)) != (wx, wy):
                problems.append("state %r hub rot=(%r,%r) want (%d,%d) park=%s"
                                % (st, ap.get("x", 0), ap.get("y", 0), wx, wy, face))
            if up_arm and not any(d not in arms for d in DIRS):
                pass  # 6-arm cross: no free face, hood stays on top
        for d in DIRS:
            want_arm = 1 if (st[d] == "true" or cap == d) else 0
            want_rim = 1 if cap == d else 0
            if got("_arm_" + d) != want_arm:
                problems.append("state %r arm_%s=%d" % (st, d, got("_arm_" + d)))
            if got("_rim_" + d) != want_rim:
                problems.append("state %r rim_%s=%d" % (st, d, got("_rim_" + d)))
    if problems:
        for p in problems:
            print("  [AUDIT FAIL] " + p)
        raise SystemExit(1)
    print("  audit: %d referenced models, %d states covered, 0 problems"
          % (len(refs), len(states)))


def main():
    if len(sys.argv) > 1:
        sys.stderr.write("gen_gas_smart_pipe.py takes no arguments (got: %s)\n"
                         % " ".join(sys.argv[1:]))
        return 2
    jar = CreateJar(JAR)
    print("== gen_gas_smart_pipe (Create smart_fluid_pipe recolour)")
    tex_written = build_textures(jar)

    full = build_full_model(jar)
    hub = build_hub_model(jar)
    iso = build_isolated_model(jar)
    core = build_core_model()
    arms = {d: build_arm_model(jar, d) for d in DIRS}
    rims = {d: build_rim_model(jar, d) for d in DIRS}

    for label, model in [("full", full), ("hub", hub),
                         ("isolated", iso), ("core", core)]:
        for e in model["elements"]:
            assert 1 <= len(e["faces"]) <= 6, (label, e.get("name"))
            for f, spec in e["faces"].items():
                assert all(0 <= v <= 16 for v in spec["uv"]), (label, f)
    write_json(os.path.join("models", "block", "gas_smart_pipe.json"), full)
    write_json(os.path.join("models", "block", "gas_smart_pipe_hub.json"), hub)
    write_json(os.path.join("models", "block", "gas_smart_pipe_isolated.json"), iso)
    write_json(os.path.join("models", "block", "gas_smart_pipe_core.json"), core)
    for d in DIRS:
        write_json(os.path.join("models", "block", "gas_smart_pipe_arm_%s.json" % d),
                   arms[d])
        write_json(os.path.join("models", "block", "gas_smart_pipe_rim_%s.json" % d),
                   rims[d])
    write_json(os.path.join("models", "item", "gas_smart_pipe.json"),
               {"parent": "unit_operations:block/gas_smart_pipe"})
    mp = build_blockstate()["multipart"]
    write_json(os.path.join("blockstates", "gas_smart_pipe.json"),
               {"multipart": mp})
    print("  write blockstates/gas_smart_pipe.json (%d multipart entries)" % len(mp))

    problems = audit_textures()
    if problems:
        for p in problems:
            print("  [AUDIT FAIL] " + p)
        return 1
    audit_assets(mp)
    print("[OK] gas_smart_pipe look assets written (%d textures, %d models, "
          "%d multipart entries)."
          % (len(tex_written), 4 + 2 * len(DIRS), len(mp)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
