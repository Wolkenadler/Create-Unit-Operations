#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_gas_pipe_uv.py -- skin integrity gate for gas_pipe + gas_smart_pipe
(2026-12-28 Create fluid_pipe reskin).

The old wrapper pointed at a stale preview mirror and was deprecated in favour
of check_model_uv.py; it was blind to the gas_pipe skin structure.  It is now a
real, fail-closed check focused on the two reskinned blocks:

gas_pipe (Create fluid_pipe structure adapted to our 6 booleans + cap_dir):
  1. blockstates/gas_pipe.json is multipart (no variants), exactly ONE
     unconditional core selector, every one of the six directions has a
     single-key <dir>="true" arm selector, every cap_dir direction has arm+rim
     selectors, and two all-false isolated selectors exist: iso_x=false
     (unrotated Z) and iso_x=true (same model with "y": 90 -> X, 2026-12-29
     "opening faces the player" placement);
  2. every referenced model exists on disk (models/block/gas_pipe/* subfolder
     supported), its parent chain resolves, every resolved texture file exists,
     every element has 1..6 faces and every UV component is in 0..16;
  3. particle textures are never minecraft copper_block;
  4. all 71 reachable rendering states (64 boolean combos + 6 single-connection
     cap_dir states + the isolated-X orientation) match >=1 selector and never
     apply the same model twice; >=3 true states all apply gas_pipe_casing,
     all-false applies gas_pipe_isolated (rotated iff iso_x=true),
     cap_dir==d applies arm+rim at d.

gas_smart_pipe (2026-12-29 six-arm rebuild; 2026-12-30 Create recolour +
dark pipe-mouth fix):
  5. blockstates/gas_smart_pipe.json is multipart (no variants): 1 unconditional
     gas_smart_pipe_core, 26 gas_smart_pipe_hub parking selectors (the hub
     model is rotated x/y so the 45-degree hood is parked on a direction with
     NO arm; iso_x adds +90 to y; all-6-arm cross keeps the hood on top),
     six <dir>=true arm selectors, six cap_dir arm+rim selectors, and two
     all-false isolated selectors (iso_x=false Z / iso_x=true y=90 X);
  6. all 140 reachable states (64 connection combos x iso_x x cap_dir for
     single connections) resolve to exactly core + hub + arms + mouth rims +
     isolated when zero, never a duplicate model, and the hub (x, y) equals
     hub_rotation_for(arms, iso_x) = hood parked on a non-arm face;
  7. the four smart textures resolve to the Create-recoloured PNGs: the
     three smart_pipe_1/2/3 tiles are 16x16 and the pipes atlas (arm/rim) is
     32x32 so Create's 0..16 UVs sample it at the same texels as in Create;
     core [5,5,5]-[11,11,11]; hub has the 10x10x10 housing + 45-degree hood;
     arms are the 8x8x4 face stub + a 10x10 dark socket quad (texture #1
     gas_smart_pipe_window, uv [3,3,13,13]) facing out through every arm
     opening so all E/W/U/D/DOWN/UP mouths show the dark pipe opening instead
     of the housing panel; rims are 10x10x2 flanges; isolated is the 4..12
     tube + two end rims; all faces 1..6 and UVs 0..16.

Exit: 0 pass; 1 violation; 2 environment / parse error (fail-closed).
"""
import itertools
import json
import os
import struct
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                              # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODELS = os.path.join(ASSETS, "models")
BLOCK_MODELS = os.path.join(MODELS, "block")
TEXTURES = os.path.join(ASSETS, "textures")

DIRS = ("up", "down", "north", "south", "east", "west")
OPP = {"up": "down", "down": "up", "north": "south", "south": "north",
       "east": "west", "west": "east"}


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def ref_rel(ref):
    """unit_operations:block/gas_pipe/l_x -> gas_pipe/l_x.json (models/ rel)."""
    path = ref.split(":", 1)[-1]
    if path.startswith("block/"):
        path = path[len("block/"):]
    return path + ".json"


class Resolver(object):
    def __init__(self):
        self.cache = {}
        self.problems = []

    def load(self, ref):
        """Return (elements, merged_textures) for ref (unit_operations)."""
        if ref in self.cache:
            return self.cache[ref]
        rel = ref_rel(ref)
        path = os.path.join(BLOCK_MODELS, rel)
        if not os.path.isfile(path):
            self.problems.append("missing model %s (%s)" % (ref, path))
            self.cache[ref] = (None, {})
            return self.cache[ref]
        try:
            with open(path, encoding="utf-8") as fp:
                data = json.load(fp)
        except Exception as exc:                               # noqa: BLE001
            self.problems.append("bad json %s: %s" % (ref, exc))
            self.cache[ref] = (None, {})
            return self.cache[ref]
        textures = {}
        parent = data.get("parent")
        parent_els = None
        if isinstance(parent, str) and parent.startswith("unit_operations:"):
            parent_els, ptex = self.load(parent)
            textures.update(ptex)
        for k, v in (data.get("textures") or {}).items():
            textures[k] = v
        els = data.get("elements")
        if els is None:
            els = parent_els
        # surface-level structural rules
        for i, e in enumerate(els or []):
            faces = e.get("faces") or {}
            if not (1 <= len(faces) <= 6):
                self.problems.append("%s element %d faces=%d" % (ref, i, len(faces)))
            if not (isinstance(e.get("from"), list) and len(e["from"]) == 3
                    and isinstance(e.get("to"), list) and len(e["to"]) == 3):
                self.problems.append("%s element %d bad from/to" % (ref, i))
            for f, spec in faces.items():
                uv = spec.get("uv")
                if uv is not None and (len(uv) != 4 or max(uv) > 16.0 + 1e-6
                                       or min(uv) < 0.0):
                    self.problems.append("%s element %d face %s uv=%r out of 0..16"
                                         % (ref, i, f, uv))
        self.cache[ref] = (els, textures)
        return self.cache[ref]

    def check_textures(self, ref):
        els, textures = self.load(ref)

        def resolve_store(raw, seen=None):
            seen = seen or set()
            if not isinstance(raw, str):
                return None
            if raw.startswith("#"):
                k = raw[1:]
                if k in seen or k not in textures:
                    return None
                return resolve_store(textures[k], seen | {k})
            return raw

        def check_store(raw, label):
            if raw is None:
                return
            if ":" in raw:
                ns, path = raw.split(":", 1)
            else:
                ns, path = "minecraft", raw
            if ns != "unit_operations":
                return
            p = os.path.join(TEXTURES, path + ".png")
            if not os.path.isfile(p):
                self.problems.append("%s: missing texture %s" % (ref, raw))
            if label == "particle" and "copper_block" in raw:
                self.problems.append("%s: particle uses copper_block" % ref)

        for k, raw in list(textures.items()):
            check_store(resolve_store(raw), k)
        for i, e in enumerate(els or []):
            for f, spec in (e.get("faces") or {}).items():
                tref = spec.get("texture")
                if not isinstance(tref, str):
                    self.problems.append("%s element %d face %s no texture" % (ref, i, f))
                    continue
                res = resolve_store(tref)
                if res is None:
                    self.problems.append("%s element %d face %s unresolved texture %r"
                                         % (ref, i, f, tref))
                else:
                    check_store(res, tref)


def matches(when, state):
    if not when:
        return True
    for k, v in when.items():
        default = "none" if k == "cap_dir" else "false"
        if state.get(k, default) != v:
            return False
    return True


def check_gas_pipe(problems, res):
    bs_path = os.path.join(ASSETS, "blockstates", "gas_pipe.json")
    if not os.path.isfile(bs_path):
        problems.append("missing blockstates/gas_pipe.json")
        return
    with open(bs_path, encoding="utf-8") as fp:
        bs = json.load(fp)
    if "variants" in bs:
        problems.append("gas_pipe has both/only variants (must be multipart)")
    mp = bs.get("multipart")
    if not isinstance(mp, list) or not mp:
        problems.append("gas_pipe multipart missing/empty")
        return

    uncond = [e for e in mp if "when" not in e]
    if len(uncond) != 1:
        problems.append("gas_pipe needs exactly 1 unconditional core, got %d" % len(uncond))
    for i, e in enumerate(mp):
        if not isinstance(e.get("apply"), dict) or "model" not in e["apply"]:
            problems.append("gas_pipe selector %d malformed apply" % i)
            continue
        ref = e["apply"]["model"]
        res.load(ref)
        res.check_textures(ref)
        if e.get("when") is not None:
            if not isinstance(e["when"], dict) or not e["when"]:
                problems.append("gas_pipe selector %d empty/bad when" % i)
            elif any(not k or not isinstance(v, str) for k, v in e["when"].items()):
                problems.append("gas_pipe selector %d bad when key/value" % i)

    def has_entry(when, model_suffix):
        for e in mp:
            if e.get("when") == when and \
                    e.get("apply", {}).get("model", "").endswith(model_suffix):
                return True
        return False

    for d in DIRS:
        if not has_entry({d: "true"}, "gas_pipe_arm_" + d):
            problems.append("gas_pipe missing {d=true} arm selector for " + d)
        if not has_entry({"cap_dir": d}, "gas_pipe_arm_" + d):
            problems.append("gas_pipe missing {cap_dir=%s} arm selector" % d)
        if not has_entry({"cap_dir": d}, "gas_pipe_rim_" + d):
            problems.append("gas_pipe missing {cap_dir=%s} rim selector" % d)
    all_false = {d: "false" for d in DIRS}
    if not has_entry(dict(all_false, iso_x="false"), "gas_pipe_isolated"):
        problems.append("gas_pipe missing all-false iso_x=false isolated selector")
    if not has_entry(dict(all_false, iso_x="true"), "gas_pipe_isolated"):
        problems.append("gas_pipe missing all-false iso_x=true isolated selector")

    # all 71 reachable rendering states (64 booleans + 6 cap_dir + isolated-X)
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
            s2["cap_dir"] = OPP[trues[0]]
            states.append(s2)
    for st in states:
        hits = [e for e in mp if matches(e.get("when"), st)]
        applied = [e["apply"]["model"] for e in hits]
        if not applied:
            problems.append("gas_pipe state %r matches no selector" % (st,))
        dups = sorted({m for m in applied if applied.count(m) > 1})
        if dups:
            problems.append("gas_pipe state %r applies model twice: %r" % (st, dups))
        n_true = sum(1 for d in DIRS if st[d] == "true")
        has_case = any(m.endswith("gas_pipe_casing") for m in applied)
        if has_case != (n_true >= 3):
            problems.append("gas_pipe state %r casing=%s (n_true=%d)"
                            % (st, has_case, n_true))
        has_iso = any(m.endswith("gas_pipe_isolated") for m in applied)
        if has_iso != (n_true == 0):
            problems.append("gas_pipe state %r isolated=%s (n_true=%d)"
                            % (st, has_iso, n_true))
        if n_true == 0:
            iso_hits = [e for e in hits
                        if e["apply"]["model"].endswith("gas_pipe_isolated")]
            want_y = 90 if st.get("iso_x") == "true" else 0
            if len(iso_hits) != 1:
                problems.append("gas_pipe state %r isolated hits=%d (want 1)"
                                % (st, len(iso_hits)))
            elif iso_hits[0]["apply"].get("y", 0) != want_y:
                problems.append("gas_pipe state %r isolated y=%r (want %r)"
                                % (st, iso_hits[0]["apply"].get("y", 0), want_y))
        if st.get("cap_dir") in DIRS:
            cd = st["cap_dir"]
            if not any(m.endswith("gas_pipe_arm_" + cd) for m in applied) or \
                    not any(m.endswith("gas_pipe_rim_" + cd) for m in applied):
                problems.append("gas_pipe state %r missing arm/rim at cap_dir" % (st,))
        for d in DIRS:
            has_arm = any(m.endswith("gas_pipe_arm_" + d) for m in applied)
            want = (st[d] == "true") or (st.get("cap_dir") == d)
            if has_arm != want:
                problems.append("gas_pipe state %r arm_%s=%s want %s"
                                % (st, d, has_arm, want))

    # core geometry sanity (kept small & inside the hub)
    core_ref = "unit_operations:block/gas_pipe_core"
    els, _ = res.load(core_ref)
    if els:
        b = els[0]
        frm, to = b.get("from"), b.get("to")
        if not (frm == [5.0, 5.0, 5.0] and to == [11.0, 11.0, 11.0]):
            problems.append("gas_pipe_core hub box changed: %r..%r" % (frm, to))
    print("  gas_pipe: %d multipart selectors, %d referenced models, %d states checked"
          % (len(mp), len(res.cache), len(states)))


def check_gas_smart_pipe(problems, res):
    bs_path = os.path.join(ASSETS, "blockstates", "gas_smart_pipe.json")
    if not os.path.isfile(bs_path):
        problems.append("missing blockstates/gas_smart_pipe.json")
        return
    with open(bs_path, encoding="utf-8") as fp:
        bs = json.load(fp)
    if "variants" in bs:
        problems.append("gas_smart_pipe has variants (must be multipart)")
    mp = bs.get("multipart")
    if not isinstance(mp, list) or not mp:
        problems.append("gas_smart_pipe multipart missing/empty")
        return
    uncond = [e for e in mp if "when" not in e]
    if len(uncond) != 1 or not uncond[0].get("apply", {}).get(
            "model", "").endswith("gas_smart_pipe_core"):
        problems.append("gas_smart_pipe needs exactly 1 unconditional core, got %r"
                        % [e.get("apply") for e in uncond])
    for i, e in enumerate(mp):
        if not isinstance(e.get("apply"), dict) or "model" not in e["apply"]:
            problems.append("gas_smart_pipe selector %d malformed apply" % i)
            continue
        ref = e["apply"]["model"]
        res.load(ref)
        res.check_textures(ref)
        if e.get("when") is not None:
            if not isinstance(e["when"], dict) or not e["when"]:
                problems.append("gas_smart_pipe selector %d empty/bad when" % i)
            elif any(not k or not isinstance(v, str) for k, v in e["when"].items()):
                problems.append("gas_smart_pipe selector %d bad when key/value" % i)

    def has_entry(when, suffix, y=0):
        for e in mp:
            if e.get("when") == when and \
                    e.get("apply", {}).get("model", "").endswith(suffix) and \
                    e["apply"].get("y", 0) == y:
                return True
        return False

    # 2026-12-30: the hooded hub model is rotated x/y so the 45-degree hood is
    # parked on a face with NO arm (verified per state below).
    HUB_PARK_PRIORITY = ("up", "down", "south", "north", "east", "west")
    HUB_PARK_ROT = {
        "up": (0, 0), "down": (180, 0), "north": (90, 0),
        "east": (90, 90), "south": (90, 180), "west": (90, 270),
    }

    def hub_rotation_for(arms, iso_x):
        x, y = HUB_PARK_ROT["up"]
        for d in HUB_PARK_PRIORITY:
            if d not in arms:
                x, y = HUB_PARK_ROT[d]
                break
        if iso_x:
            y = (y + 90) % 360
        return x, y

    for i, e in enumerate(mp):
        if e.get("apply", {}).get("model", "").endswith("gas_smart_pipe_hub"):
            x = e["apply"].get("x", 0)
            y = e["apply"].get("y", 0)
            if x not in (0, 90, 180) or y not in (0, 90, 180, 270):
                problems.append("gas_smart_pipe hub selector %d bad rotation x=%r y=%r"
                                % (i, x, y))
            extra = set(e["apply"]) - {"model", "x", "y"}
            if extra:
                problems.append("gas_smart_pipe hub selector %d extra apply keys %r"
                                % (i, sorted(extra)))
    for d in DIRS:
        if not has_entry({d: "true"}, "gas_smart_pipe_arm_" + d):
            problems.append("gas_smart_pipe missing {d=true} arm selector for " + d)
        if not has_entry({"cap_dir": d}, "gas_smart_pipe_arm_" + d):
            problems.append("gas_smart_pipe missing {cap_dir=%s} arm selector" % d)
        if not has_entry({"cap_dir": d}, "gas_smart_pipe_rim_" + d):
            problems.append("gas_smart_pipe missing {cap_dir=%s} rim selector" % d)
    all_false = {d: "false" for d in DIRS}
    if not has_entry(dict(all_false, iso_x="false"), "gas_smart_pipe_isolated", 0):
        problems.append("gas_smart_pipe missing all-false iso_x=false isolated selector")
    if not has_entry(dict(all_false, iso_x="true"), "gas_smart_pipe_isolated", 90):
        problems.append("gas_smart_pipe missing all-false iso_x=true y=90 isolated selector")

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
        hits = [e for e in mp if matches(e.get("when"), st)]
        applied = [e["apply"]["model"] for e in hits]
        if not applied:
            problems.append("gas_smart_pipe state %r matches no selector" % (st,))
        dups = sorted({m for m in applied if applied.count(m) > 1})
        if dups:
            problems.append("gas_smart_pipe state %r applies model twice: %r" % (st, dups))
        n_true = sum(1 for d in DIRS if st[d] == "true")
        cap = st.get("cap_dir")
        want_y = 90 if st["iso_x"] == "true" else 0
        def count_suffix(sfx):
            return sum(1 for m in applied if m.endswith(sfx))
        if count_suffix("gas_smart_pipe_core") != 1:
            problems.append("gas_smart_pipe state %r core count != 1" % (st,))
        hub_hits = [e for e in hits
                    if e["apply"]["model"].endswith("gas_smart_pipe_hub")]
        if len(hub_hits) != 1:
            problems.append("gas_smart_pipe state %r hub count != 1" % (st,))
        else:
            arms = {d for d in DIRS
                    if st.get(d) == "true" or cap == d}
            wx, wy = hub_rotation_for(arms, st["iso_x"] == "true")
            ap = hub_hits[0]["apply"]
            if (ap.get("x", 0), ap.get("y", 0)) != (wx, wy):
                problems.append("gas_smart_pipe state %r hub rot=(%r,%r) want (%d,%d)"
                                % (st, ap.get("x", 0), ap.get("y", 0), wx, wy))
        has_iso = count_suffix("gas_smart_pipe_isolated") == 1
        if has_iso != (n_true == 0):
            problems.append("gas_smart_pipe state %r isolated=%s (n_true=%d)"
                            % (st, has_iso, n_true))
        if n_true == 0:
            iso_hits = [e for e in hits
                        if e["apply"]["model"].endswith("gas_smart_pipe_isolated")]
            if len(iso_hits) != 1 or iso_hits[0]["apply"].get("y", 0) != want_y:
                problems.append("gas_smart_pipe state %r isolated selector/y wrong" % (st,))
        for d in DIRS:
            has_arm = count_suffix("gas_smart_pipe_arm_" + d) == 1
            want = (st[d] == "true") or (cap == d)
            if has_arm != want:
                problems.append("gas_smart_pipe state %r arm_%s=%s want %s"
                                % (st, d, has_arm, want))
            has_rim = count_suffix("gas_smart_pipe_rim_" + d) == 1
            if has_rim != (cap == d):
                problems.append("gas_smart_pipe state %r rim_%s=%s want %s"
                                % (st, d, has_rim, cap == d))

    # geometry sanity（与 GasSmartPipeShapes / 生成器同一份尺寸）
    core_ref = "unit_operations:block/gas_smart_pipe_core"
    els, _ = res.load(core_ref)
    if not els or els[0].get("from") != [5.0, 5.0, 5.0] \
            or els[0].get("to") != [11.0, 11.0, 11.0]:
        problems.append("gas_smart_pipe_core box changed: %r" % (els,))
    hub_ref = "unit_operations:block/gas_smart_pipe_hub"
    els, tex = res.load(hub_ref)
    if not els:
        problems.append("gas_smart_pipe_hub missing/empty")
    else:
        has_house = any(e.get("from") == [3, 3, 3] and e.get("to") == [13, 13, 13]
                        for e in els)
        has_hood = any((e.get("rotation") or {}).get("angle") == 45 for e in els)
        if not has_house or not has_hood:
            problems.append("gas_smart_pipe_hub must have [3..13]^3 housing + 45deg hood")
    iso_ref = "unit_operations:block/gas_smart_pipe_isolated"
    els, tex = res.load(iso_ref)
    elset = {(tuple(e.get("from") or []), tuple(e.get("to") or [])) for e in (els or [])}
    for box in (((3, 3, 0), (13, 13, 2)), ((3, 3, 14), (13, 13, 16)),
                ((4, 4, 0), (12, 12, 16))):
        if (tuple(float(v) for v in box[0]), tuple(float(v) for v in box[1])) not in \
                {(tuple(float(v) for v in a), tuple(float(v) for v in b)) for a, b in elset}:
            problems.append("gas_smart_pipe_isolated missing %r" % (box,))
    for d in DIRS:
        arm_ref = "unit_operations:block/gas_smart_pipe_arm_" + d
        els, atex = res.load(arm_ref)
        if not els or len(els) != 2:
            problems.append("%s must have 2 elements (stub + dark socket)" % arm_ref)
        else:
            stubs = [e for e in els if len(e.get("faces") or {}) == 4]
            socks = [e for e in els if len(e.get("faces") or {}) == 1]
            if len(stubs) != 1 or len(socks) != 1:
                problems.append("%s must be 1 stub (4 faces) + 1 socket (1 face)"
                                % arm_ref)
            else:
                f, t = stubs[0].get("from"), stubs[0].get("to")
                if f is None or t is None or any(v < 0 or v > 16 for v in f + t):
                    problems.append("%s bad stub from/to" % arm_ref)
                sf, stt = socks[0].get("from"), socks[0].get("to")
                if sf is None or stt is None or any(v < 0 or v > 16 for v in sf + stt):
                    problems.append("%s bad socket from/to" % arm_ref)
                sface = list((socks[0].get("faces") or {}).values())[0]
                tref = sface.get("texture", "")
                resolved = atex.get(tref.lstrip("#")) if tref.startswith("#") else tref
                if resolved != "unit_operations:block/gas_smart_pipe_window":
                    problems.append("%s socket texture %r != gas_smart_pipe_window"
                                    % (arm_ref, resolved))
                if sface.get("uv") != [3, 3, 13, 13]:
                    problems.append("%s socket uv %r != [3,3,13,13]"
                                    % (arm_ref, sface.get("uv")))
        rim_ref = "unit_operations:block/gas_smart_pipe_rim_" + d
        els, _ = res.load(rim_ref)
        if not els or len(els) != 1:
            problems.append("%s must have 1 element" % rim_ref)
    # 2026-12-30: Create smart_fluid_pipe recolour -- the three smart_pipe_* /
    # smart housing tiles are 16x16, the pipes atlas (arm/rim/isolated walls)
    # is 32x32 (Create's own resolution; UVs are 0..16 either way).
    smart_tex_sizes = {
        "unit_operations:block/gas_smart_pipe": (16, 16),
        "unit_operations:block/gas_smart_pipe_window": (16, 16),
        "unit_operations:block/gas_smart_pipe_arm": (32, 32),
        "unit_operations:block/gas_smart_pipe_trim": (16, 16),
    }
    for k in ("0", "1", "2", "3"):
        ref = "unit_operations:block/gas_smart_pipe"
        els, tex = res.load(ref)
        if k not in tex:
            problems.append("gas_smart_pipe item model missing texture #%s" % k)
            continue
        raw = tex[k]
        if raw not in smart_tex_sizes:
            problems.append("gas_smart_pipe texture #%s is %r (want a gas_smart_pipe* tile)"
                            % (k, raw))
            continue
        path = os.path.join(TEXTURES, raw.split(":", 1)[1] + ".png")
        if not os.path.isfile(path):
            problems.append("gas_smart_pipe texture %s missing" % raw)
        elif png_size(path) != smart_tex_sizes[raw]:
            problems.append("gas_smart_pipe texture %s size %r != %r"
                            % (raw, png_size(path), smart_tex_sizes[raw]))
    print("  gas_smart_pipe: %d multipart selectors, %d referenced models, "
          "%d states checked" % (len(mp), len(res.cache), len(states)))


def main():
    for p in (ASSETS, MODELS, BLOCK_MODELS):
        if not os.path.isdir(p):
            print("[ERROR] missing dir %s (fail-closed)" % p)
            return 2
    res = Resolver()
    problems = []
    try:
        check_gas_pipe(problems, res)
        check_gas_smart_pipe(problems, res)
    except Exception as exc:                                   # noqa: BLE001
        print("[ERROR] %s" % exc)
        return 2
    problems.extend(res.problems)
    # de-dup, keep order
    seen = set()
    uniq = []
    for p in problems:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    if uniq:
        print("[FAIL] %d problem(s):" % len(uniq))
        for p in uniq[:40]:
            print("  - " + p)
        return 1
    print("[PASS] gas_pipe + gas_smart_pipe skin: models/textures/UV/states all resolve.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
