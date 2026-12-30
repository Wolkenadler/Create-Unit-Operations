#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Blockstate variant-key checker.
================================================

Rule this guards (the 2026-10-03 in-game incident)
--------------------------------------------------
In Minecraft a blockstate "variants" object maps a *state key* to a model.
The empty key "" is the catch-all: it matches every state that is not
explicitly listed. Therefore:

    only ""                      -> legal (catch-all)
    only explicit keys, complete -> legal
    only explicit keys, missing  -> missing model for the missing state
    "" MIXED with explicit keys  -> ERROR "Overlapping definition"
                                    (two definitions match one state)
                                    -> the whole variant table fails to load
                                    -> that state briefly falls back to the
                                       missing model (purple/black cube)

The pool terminal blocks (chemistry_pool_terminal / electrolysis_pool_terminal) extend Create's
BasinBlock, whose FACING property is BlockStateProperties.FACING_HOPPER:
exactly {down, north, east, south, west} (no "up"). So their blockstate
must list all five states explicitly, and must NOT use "".

Checks
--------------------------------------------------
1. For EVERY blockstates/*.json: "" together with any explicit key
   (a key containing "=") is a violation.
2. For the pool blockstates: the five facing states must be covered
   exactly (missing or unknown keys are a violation).
3. multipart blockstates (added 2026-10-03): validated STRUCTURALLY, never by
   selector count. Rationale: a count rule ("gas_pipe has exactly 7 selectors")
   false-flags any legal extension (the manifold selector was reported BAD).
   Structural rules: not both "variants" and "multipart"; every selector has an
   "apply" object; a "when" (optional; missing == always applies) is a non-empty
   object with string values and no empty "" key; exactly one unconditional
   core; every one of the six directions has a single DIR="true" selector (extra
   legal selectors such as manifold are allowed); and the selectors COVER the
   enumerated state space (every state matches at least one selector -> every
   state has a model). For multipart, "exactly one match per state" is NOT a rule
   (matching selectors compose); coverage (>=1) is.
4. variants (structural): besides the "" mixing rule, any two variant keys that
   overlap (agree on every shared property) are an "Overlapping definition" --
   this generalises the "" case and catches partial-key overlaps.

Usage
--------------------------------------------------
    python 工具/check_blockstates.py           # scan all, exit 1 on violation
    python 工具/check_blockstates.py --quiet   # print violations only
    python 工具/check_blockstates.py --selftest  # 🔴 内存内自证重叠判据（不落盘），见 selftest()

Exit code: 0 = clean, 1 = violation, 2 = script error.
"""

import json
import os
import sys

# 🔴 2026-10-06：--selftest 的标题里带 '⇒'（U+21D2），中文 Windows 的
#    控制台默认 GBK ⇒ print 时 UnicodeEncodeError 直接崩，自证跑不起来。
#    照本工具目录其它判据的写法把 stdout/stderr 钉到 UTF-8。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BS_DIR = os.path.join(
    ROOT, "src", "main", "resources", "assets", "unit_operations", "blockstates"
)

# Pool blocks: BasinBlock.FACING == BlockStateProperties.FACING_HOPPER.
# 2026-12-26 第四代：两池正式终端（旧 chemistry_pool / electrolysis_pool 已删除）。
POOLS = ("chemistry_pool_terminal", "electrolysis_pool_terminal")
POOL_REQUIRED = (
    "facing=down",
    "facing=north",
    "facing=east",
    "facing=south",
    "facing=west",
)

# ---- multipart support (added 2026-10-03, gas_pipe) ------------------------
# A blockstate json has EITHER a "variants" object OR a "multipart" array
# (never both). The variant-key rules above do not apply to multipart; before
# this patch such a file was reported BAD ("no 'variants' object"), i.e. the
# checker false-flagged a perfectly legal file. Rules added for multipart:
#   1. "variants" and "multipart" must not both be present;
#   2. every selector is an object with an "apply" object;
#   3. "when" is optional (missing => always applies); if present it must be a
#      non-empty object, and no key may be the empty string "";
#   4. gas_pipe: exactly one unconditional selector (the core) plus one
#      per direction for all six directions, each a single DIR="true" key.
DIRS = ("up", "down", "north", "south", "east", "west")
MULTIPART_RULES = ("gas_pipe",)


def multipart_entries(data):
    mp = data.get("multipart")
    if not isinstance(mp, list) or not mp:
        return None
    return mp


def selector_matches(entry, state):
    """Does this selector apply to `state`? No/empty "when" => always applies."""
    when = entry.get("when")
    if not isinstance(when, dict) or not when:
        return True
    for k, v in when.items():
        if state.get(k) != v:
            return False
    return True


def multipart_coverage(entries):
    """Enumerate the state space implied by the selectors' own property keys and
    return the first state matched by NO selector (None if every state is covered).

    Purpose = the real rule behind the old count check: *every state has a model*.
    A count rule freezes the design (adding a legal selector reds); enumerating the
    state space does not.
    """
    import itertools
    keys = set()
    values = {}
    for e in entries:
        when = e.get("when")
        if isinstance(when, dict):
            for k, v in when.items():
                if not k:
                    continue
                keys.add(k)
                values.setdefault(k, set()).add(v)
    if not keys:
        return None  # no conditional selectors at all -> the (one) core covers everything
    domains = []
    for k in sorted(keys):
        vs = set(values.get(k, set()))
        if not vs or vs <= {"true", "false"}:
            vs |= {"true", "false"}  # boolean property: both values are real states
        domains.append(sorted(vs))
    for combo in itertools.product(*domains):
        state = dict(zip(sorted(keys), combo))
        if not any(selector_matches(e, state) for e in entries):
            return state
    return None


def check_multipart(rel, name, data):
    """Structural multipart validation. Returns a list of problem strings.

    🔴 NOT count-based: "exactly N selectors" freezes the design (any legal
    extension reds). We validate shape + no "" key + core count + per-direction
    arms + state-space coverage instead.
    """
    bad = []
    if "variants" in data:
        bad.append("has BOTH 'variants' and 'multipart' (illegal)")
    entries = data.get("multipart")
    if not isinstance(entries, list) or not entries:
        return bad + ["'multipart' is not a non-empty array"]

    unconditional = 0
    single_key_dirs = set()
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            bad.append("entry %d is not an object" % i)
            continue
        apply_obj = entry.get("apply")
        if not isinstance(apply_obj, dict):
            bad.append("entry %d has no 'apply' object" % i)
        if "when" not in entry:
            unconditional += 1
            continue
        when = entry["when"]
        if not isinstance(when, dict) or not when:
            bad.append("entry %d 'when' is empty/not an object" % i)
            continue
        for k, v in when.items():
            if k == "":
                bad.append("entry %d uses empty key '' in 'when'" % i)
            if not isinstance(v, str):
                bad.append("entry %d 'when.%s' value is not a string" % (i, k))
        if len(when) == 1:
            k, v = next(iter(when.items()))
            if v == "true":
                single_key_dirs.add(k)

    # Exactly one unconditional core (deleting it leaves states with no model).
    if unconditional != 1:
        bad.append("expected exactly 1 unconditional (core) selector, got %d"
                   % unconditional)
    # Every canonical direction must have a <dir>="true" arm selector.
    # (Closed domain of 6 directions; EXTRA selectors -- e.g. manifold -- allowed.)
    if name in MULTIPART_RULES:
        missing = [d for d in DIRS if d not in single_key_dirs]
        if missing:
            bad.append("missing arm selector(s): %s" % ", ".join(missing))
    # State-space coverage: every state must match at least one selector.
    uncovered = multipart_coverage(entries)
    if uncovered is not None:
        bad.append("state has no matching selector (no model): %r" % (uncovered,))
    return bad


def overlapping_variant_keys(keys):
    """Return the first pair of variant keys that overlap (match a common state).

    Two keys overlap when they agree on every property they BOTH mention; the
    empty key "" overlaps everything (it mentions nothing). Overlapping keys =
    Minecraft's "Overlapping definition" -> the table fails to load.
    """
    def parse(k):
        if k == "":
            return {}
        out = {}
        for part in k.split(","):
            if "=" in part:
                p, v = part.split("=", 1)
                out[p.strip()] = v.strip()
        return out

    parsed = [(k, parse(k)) for k in keys]
    for i in range(len(parsed)):
        ki, di = parsed[i]
        for j in range(i + 1, len(parsed)):
            kj, dj = parsed[j]
            # 🔴 Overlap == the two keys AGREE ON EVERY PROPERTY THEY BOTH MENTION.
            #    The previous form asked "does di ⊆ dj AND dj ⊆ di", i.e. the keys
            #    had to be IDENTICAL -> it only caught exact duplicates and let both
            #    real incidents through:
            #        ["", "facing=north"]                          -> wrongly passed
            #        ["facing=north", "facing=north,powered=true"] -> wrongly passed
            #    The fix compares only the SHARED properties. An empty key parses to
            #    {} and so mentions nothing: the generator below is then empty and
            #    all(...) is True -> "" overlaps everything, which is exactly what
            #    the docstring promises (it was the one case the old code got wrong).
            if all(di[p] == dj[p] for p in di if p in dj):
                return (ki, kj)
    return None


def selftest():
    """内存内自证重叠判据 —— 不落盘（照 `check_model_solid.py --selftest` 的风格）。

    五个方向都验（四个是任务给的硬判据，⑤ 是"共享键但取值不同 ⇒ 不重叠"的反向哨兵）：
        ① `["", "facing=north"]`                           -> 必须命中
        ② `["facing=north", "facing=north,powered=true"]`  -> 必须命中
        ③ `["facing=north", "facing=south"]`               -> 必须放过
        ④ `["facing=north", "facing=north"]`               -> 必须命中
        ⑤ `["facing=north,powered=true", "facing=north,powered=false"]` -> 必须放过
    返回 0 = 全部符合；1 = 有不符合（判据仍坏）。
    """
    cases = [
        ("① 空键 '' 与显式键混用（实机事故形态 \"\"+facing）⇒ 期望命中",
         ["", "facing=north"], True),
        ("② 部分键重叠 facing=north 被 facing=north,powered=true 包含 ⇒ 期望命中",
         ["facing=north", "facing=north,powered=true"], True),
        ("③ facing=north 与 facing=south 共享键但取值不同 ⇒ 期望放过",
         ["facing=north", "facing=south"], False),
        ("④ 完全重复 facing=north ×2 ⇒ 期望命中",
         ["facing=north", "facing=north"], True),
        ("⑤ 共享 facing=north、powered 取值相反 ⇒ 期望放过（不误报）",
         ["facing=north,powered=true", "facing=north,powered=false"], False),
    ]
    failed = 0
    for title, keys, want in cases:
        hit = overlapping_variant_keys(keys) is not None
        ok = (hit == want)
        print("%s %s   keys=%r -> %s" % (
            "[ OK ]" if ok else "[FAIL]", title, keys, "命中" if hit else "放过"))
        if not ok:
            failed += 1
    if failed:
        print("[FAIL] 自证 %d/%d 条不符 —— 重叠判据仍然是坏的" % (failed, len(cases)))
        return 1
    print("[PASS] 自证 %d/%d：空键与任何键重叠、部分键重叠命中、不重叠放过"
          % (len(cases), len(cases)))
    return 0


def find_blockstates(bs_dir):
    out = []
    for dirpath, _dirnames, filenames in os.walk(bs_dir):
        for fn in filenames:
            if fn.lower().endswith(".json"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def variant_keys(data):
    variants = data.get("variants")
    if not isinstance(variants, dict):
        return None
    return list(variants.keys())


def main():
    if "--selftest" in sys.argv:
        return selftest()

    quiet = "--quiet" in sys.argv
    if not os.path.isdir(BS_DIR):
        print("[ERROR] blockstates dir not found: %s" % BS_DIR)
        return 2

    files = find_blockstates(BS_DIR)
    if not files:
        print("[ERROR] no blockstate json found under: %s" % BS_DIR)
        return 2

    violations = []

    if not quiet:
        print("Blockstate variant-key scan:")
        print("%-36s %8s %6s  %s" % ("file", "keys", "empty", "verdict"))
        print("-" * 72)

    for path in files:
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            data = load(path)
        except (ValueError, OSError) as exc:
            print("[ERROR] cannot parse %s: %s" % (rel, exc))
            return 2

        # ---- multipart branch (added 2026-10-03, gas_pipe) -----------------
        if isinstance(data.get("multipart"), (list, dict)):
            bad = check_multipart(rel, name, data)
            entries = data.get("multipart")
            n = len(entries) if isinstance(entries, list) else 0
            if bad:
                violations.append((rel, bad))
                verdict = "BAD"
            else:
                verdict = "OK"
            if not quiet:
                print("%-36s %8s %6s  %s" % (name, "%d sel" % n, "mp", verdict))
            continue

        keys = variant_keys(data)
        if keys is None:
            violations.append((rel, ["no 'variants' object and no 'multipart'"]))
            verdict = "BAD"
            if not quiet:
                print("%-36s %8s %6s  %s" % (name, "-", "-", verdict))
            continue

        has_empty = "" in keys
        explicit = [k for k in keys if "=" in k]

        bad = []
        # Rule 1 (structural): no two variant keys may overlap. "" overlaps
        # everything, so this subsumes the old "'' mixed with explicit keys" check
        # and additionally catches partial-key overlaps (e.g. "facing=north" vs
        # "facing=north,powered=true"), which Minecraft also rejects.
        overlap = overlapping_variant_keys(keys)
        if overlap is not None:
            bad.append(
                "Overlapping definition: keys %r and %r match a common state"
                % (overlap[0], overlap[1])
            )

        # Rule 2: pool blockstates must list exactly the five facing states.
        if name in POOLS:
            missing = [k for k in POOL_REQUIRED if k not in keys]
            unknown = [k for k in explicit if k not in POOL_REQUIRED]
            if missing:
                bad.append("pool missing state(s): %s" % ", ".join(missing))
            if unknown:
                bad.append("pool has unknown key(s): %s" % ", ".join(unknown))

        if bad:
            violations.append((rel, bad))
            verdict = "BAD"
        else:
            verdict = "OK"

        if not quiet:
            print(
                "%-36s %8d %6s  %s"
                % (name, len(keys), "yes" if has_empty else "no", verdict)
            )

    if not quiet:
        print("")

    if violations:
        print("[FAIL] %d blockstate file(s) violate the variant-key rules:" % len(violations))
        for rel, bad in violations:
            print("  %s" % rel)
            for msg in bad:
                print("      %s" % msg)
        return 1

    print("[PASS] all %d blockstate files are valid (no overlapping variant keys, "
          "pools cover 5 states, multipart selectors well-formed & state-space covered)."
          % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
