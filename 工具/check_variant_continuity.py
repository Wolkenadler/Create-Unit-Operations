#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨变体几何连续性判据 (cross-variant geometry continuity).
==========================================================

为什么有这个判据
--------------------------------------------------
本工程的一手事故：储气罐四个竖直变体 (`single/bottom/middle/top`) 的 **y 域接不上**
(`bottom 0->12.72`、`middle 0.48->12.72`、`top 0.48->16`)，每处竖叠接缝空 3.76 px；
而当时**没有任何判据在管"跨变体的几何连续性"** —— 全部判据绿着、缺陷在盘上。

储气罐那件已被 `工具/gen_gas_tank_vertical.py` 的局部 gates (`[geometry]/[caps]/
[multiblock]/[flat]`) 守住。但那些 gate 是**针对储气罐这个生成器**的；下一个
`<base>_single/_bottom/_middle/_top` 族（或任何"一格一段拼起来"的族）再接不上，
还是没人管。本判据就是那条**通用**的闸。

族识别（从文件名归纳，不写死任何族名）
--------------------------------------------------
扫 `models/block/*.json`，按 `<base>_<role>[_<extra>]` 归纳：
  * role 词汇（竖直分段的语义标签）：`single` / `bottom` / `middle` / `top`；
  * 一个 `<base>` 只有在**同时**有 `bottom` 与 `top` 两个 role 时才算"竖直拼合族"
    （这是"一格一段竖着拼"的签名，避免把 `lathe_part_*` 这类横向零件族误纳）。
  ⇒ **族名是归纳出来的**（本工程实测只有 `gas_tank` 一族，见报告）；将来新增
     `<base>_bottom/_top` 自动纳入，无需改本文件。role 词汇若将来出现新词，只需
    在 `ROLE_RE` / `STACK_ORDER` / `EXPECT_CAPS` 三处扩一行（不是"冻结的射程"）。

断言（对每个族）
--------------------------------------------------
1. x/z 覆盖 `[0,16]`：各 role 的 x/z 包围盒必须**彼此一致**且不越出格子；
   若一致地内缩，按"一致内缩"通过并在 NOTE 里点名（设计内缩必须有依据）。
2. 竖向接触：按格子坐标 +16 平移后，`bottom` 顶 = `middle` 底、`middle` 顶 = `top` 底
   ⇒ **每个接缝空档必须为 0**（`abs(gap) > TOL` 即红：正=漏缝，负=重叠）。
   另钉整塔落地/封顶：最低段底 y=0、最高段顶 y=16*段数。
3. 盖板（"该开口的面必须真的开口"）：按 role 给期望（不硬编码到某一个族）——
     single 上/下都封；bottom 只封下；middle 上下都不封；top 只封上。
   判定用导出的 MC 面：`up` 面落在 y=16、`down` 面落在 y=0 才算"封"。

fail-closed
--------------------------------------------------
模型目录不存在 / 读不到任何模型 / 一个族都识别不出 ⇒ **exit 2**（不许静默通过）。

用法
--------------------------------------------------
    python 工具/check_variant_continuity.py                 # 扫真 src，违规则 exit 1
    python 工具/check_variant_continuity.py <models-dir>    # 扫指定目录（自证用）
    python 工具/check_variant_continuity.py --selftest      # 注入自证：带空档族必红、补上必绿

Exit code: 0 = clean, 1 = violation, 2 = script error (fail-closed).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_MODELS = os.path.join(
    ROOT, "src", "main", "resources", "assets", "unit_operations", "models", "block")

CELL = 16.0
TOL = 1e-6

# `<base>_<role>[_<extra>]`; base/extra 贪婪匹配，role 只认竖直分段的语义词。
ROLE_RE = re.compile(
    r"^(?P<base>.+)_(?P<role>single|bottom|middle|top)(?:_(?P<extra>.+))?$")
# 竖直堆叠顺序（自下而上）；single 是独立件，不参与堆叠。
STACK_ORDER = ("bottom", "middle", "top")
# role -> (盖上?, 盖下?)；这是"该开口的面必须真的开口"的期望表。
EXPECT_CAPS = {
    "single": (True, True),     # 两端都封（独立整罐）
    "bottom": (False, True),    # 只封下，顶开口接 middle
    "middle": (False, False),   # 上下都不封
    "top": (True, False),       # 只封上，底开口接 middle
}


def approx(a, b):
    return abs(a - b) <= TOL


def load_elements(path):
    with open(path, "r", encoding="utf-8") as fh:
        mc = json.load(fh)
    return mc.get("elements") or []


def bbox(els):
    xs = [e["from"][0] for e in els] + [e["to"][0] for e in els]
    ys = [e["from"][1] for e in els] + [e["to"][1] for e in els]
    zs = [e["from"][2] for e in els] + [e["to"][2] for e in els]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def caps(els):
    """(盖上?, 盖下?) —— 判定口径与本工程 gen_gas_tank_vertical.check_caps 一致：
    在 y=16 有可见 `up` 面 = 封上；在 y=0 有可见 `down` 面 = 封下。"""
    up = any("up" in (e.get("faces") or {})
             and max(e["from"][1], e["to"][1]) > CELL - TOL for e in els)
    down = any("down" in (e.get("faces") or {})
               and min(e["from"][1], e["to"][1]) < TOL for e in els)
    return up, down


def xz_equal(a, b):
    return approx(a[0], b[0]) and approx(a[2], b[2]) \
        and approx(a[3], b[3]) and approx(a[5], b[5])


def bbox_equal(a, b):
    return all(approx(x, y) for x, y in zip(a, b))


# 不是竖直拼合族、只是文件名恰好撞上 `<base>_bottom/_top` 的方块族：
#   · filter_press：压滤机的底/顶是两块**不同方块**（各自带 full/shaft/head 面变体，
#     由 blockstate 按上下连接挑模型），不是「一格一段竖着拼」的塔段；
#     bottom/top 各有自己的包围盒，套用塔段连续性判据只会误报。
NON_STACK_BASES = {"filter_press"}


def discover_families(models_dir):
    """从文件名归纳竖直拼合族：base -> {role: [(extra, path), ...]}。

    只保留**同时**有 bottom 与 top 的 base（竖直拼合的签名）。
    """
    raw = {}
    for fn in sorted(os.listdir(models_dir)):
        if not fn.endswith(".json"):
            continue
        m = ROLE_RE.match(fn[:-5])
        if not m:
            continue
        raw.setdefault(m.group("base"), {}).setdefault(m.group("role"), []).append(
            (m.group("extra") or "", os.path.join(models_dir, fn)))
    return {b: roles for b, roles in raw.items()
            if "bottom" in roles and "top" in roles and b not in NON_STACK_BASES}


def check_family(base, members):
    """返回 (problems, notes)；problems 非空即该族判红。"""
    problems, notes = [], []

    # 每个 role 选 canonical（plain 优先，其次 extra 最短），并校验同 role 各变体同盒。
    loaded = {}
    for role, lst in sorted(members.items()):
        lst = sorted(lst, key=lambda t: (t[0] != "", t[0]))
        canon_extra, canon_path = lst[0]
        try:
            els = load_elements(canon_path)
        except Exception as exc:                       # noqa: BLE001
            problems.append("role %-7s 模型读不出/JSON 坏：%s" % (role, exc))
            continue
        if not els:
            problems.append("role %-7s (%s) 没有 elements" % (role, canon_extra or "plain"))
            continue
        bb = bbox(els)
        loaded[role] = dict(extra=canon_extra, path=canon_path, els=els, bb=bb,
                            caps=caps(els))
        for extra, path in lst[1:]:
            try:
                bb2 = bbox(load_elements(path))
            except Exception as exc:                   # noqa: BLE001
                problems.append("role %-7s 变体 %s 读不出：%s" % (role, extra, exc))
                continue
            if not bbox_equal(bb, bb2):
                problems.append(
                    "role %-7s 变体 %-12s 包围盒 %s 与 plain %s 不一致"
                    % (role, extra, _fmt(bb2), _fmt(bb)))

    if len(loaded) < 2:
        problems.append("可用的 role 不足 2 个，无法判族")
        return problems, notes

    # ---- 断言 1：x/z 一致且不越格 ----
    ref_role = next(r for r in STACK_ORDER if r in loaded)
    ref = loaded[ref_role]["bb"]
    for role, info in loaded.items():
        if not xz_equal(ref, info["bb"]):
            problems.append("role %-7s 的 x/z %s 与 %s 的 %s 不一致（侧面会错台）"
                            % (role, _fmt_xz(info["bb"]), ref_role, _fmt_xz(ref)))
    x0, _, z0, x1, _, z1 = ref
    if x0 < -TOL or x1 > CELL + TOL or z0 < -TOL or z1 > CELL + TOL:
        problems.append("x/z 越出格子 [0,16]：x[%.2f,%.2f] z[%.2f,%.2f]" % (x0, x1, z0, z1))
    elif not (approx(x0, 0.0) and approx(x1, CELL)
              and approx(z0, 0.0) and approx(z1, CELL)):
        notes.append("x/z 一致内缩 x[%.2f,%.2f] z[%.2f,%.2f]（判据按其一致通过；"
                     "若为设计内缩，须在本族注释里写明依据）" % (x0, x1, z0, z1))
    else:
        notes.append("x/z 满格 [0,16]")

    # ---- 断言 2：竖向堆叠连续性 ----
    order = [r for r in STACK_ORDER if r in loaded]
    spans = []
    for i, role in enumerate(order):
        bb = loaded[role]["bb"]
        spans.append((role, bb[1] + CELL * i, bb[4] + CELL * i))
    if not approx(spans[0][1], 0.0):
        problems.append("最低段 %s 底 y=%.4f != 0（整塔没落地）" % (spans[0][0], spans[0][1]))
    top_edge = CELL * len(order)
    if not approx(spans[-1][2], top_edge):
        problems.append("最高段 %s 顶 y=%.4f != %.1f（整塔没封顶）"
                        % (spans[-1][0], spans[-1][2], top_edge))
    for i in range(len(spans) - 1):
        lo, up = spans[i], spans[i + 1]
        gap = up[1] - lo[2]
        if abs(gap) > TOL:
            kind = "空档" if gap > 0 else "重叠"
            problems.append(
                "接缝 %s|%s gap=%+.4f px（下段顶 %.2f / 上段底 %.2f）=> %s"
                % (lo[0], up[0], gap, lo[2], up[1], kind))
        else:
            notes.append("接缝 %s|%s 空档 0.0000 px（下段顶 %.2f / 上段底 %.2f）"
                         % (lo[0], up[0], lo[2], up[1]))

    # ---- 断言 3：盖板期望 ----
    for role, info in loaded.items():
        want = EXPECT_CAPS[role]
        got = info["caps"]
        if got != want:
            problems.append("role %-7s 盖板 上=%s 下=%s，期望 上=%s 下=%s"
                            % (role, got[0], got[1], want[0], want[1]))

    # single 是独立整罐：单独要求 y 覆盖 [0,16]。
    if "single" in loaded:
        sbb = loaded["single"]["bb"]
        if not (approx(sbb[1], 0.0) and approx(sbb[4], CELL)):
            problems.append("single 的 y 域 [%.2f,%.2f] 没有覆盖 [0,16]"
                            % (sbb[1], sbb[4]))

    return problems, notes


def _fmt(bb):
    return "x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]" % (bb[0], bb[3], bb[1], bb[4], bb[2], bb[5])


def _fmt_xz(bb):
    return "x[%.2f,%.2f] z[%.2f,%.2f]" % (bb[0], bb[3], bb[2], bb[5])


def run(models_dir, quiet=False):
    """核心：扫一个模型目录。返回 exit code（0/1/2）。"""
    if not os.path.isdir(models_dir):
        print("[ERROR] models dir not found: %s" % models_dir)
        return 2
    try:
        families = discover_families(models_dir)
    except OSError as exc:
        print("[ERROR] cannot read models dir: %s (%s)" % (models_dir, exc))
        return 2
    if not families:
        print("[ERROR] no variant family recognized under %s" % models_dir)
        print("        (a family = a <base> with both _bottom and _top models)")
        return 2

    if not quiet:
        print("Cross-variant geometry continuity scan")
        print("models dir: %s" % models_dir)
        print("families  : %s" % ", ".join(sorted(families)))
        print("-" * 72)

    bad = 0
    for base in sorted(families):
        problems, notes = check_family(base, families[base])
        roles = ",".join(sorted(families[base]))
        verdict = "OK" if not problems else "BAD"
        if not quiet:
            print("%-24s roles=%-30s %s" % (base, roles, verdict))
            for n in notes:
                print("      note: %s" % n)
            for p in problems:
                print("      ★ %s" % p)
        if problems:
            bad += 1

    if bad:
        print("[FAIL] %d/%d variant famil%s have a continuity defect."
              % (bad, len(families), "y" if len(families) == 1 else "ies"))
        return 1
    print("[PASS] %d variant famil%s: x/z in cell, y joins gap 0, caps as designed."
          % (len(families), "y" if len(families) == 1 else "ies"))
    return 0


# ============================================================== injection selftest
def _write_fixture(d, base, spans, want_caps):
    for role, (y0, y1) in spans.items():
        faces = {}
        if want_caps[role][0]:
            faces["up"] = {"texture": "#0"}
        if want_caps[role][1]:
            faces["down"] = {"texture": "#0"}
        el = {"name": role, "from": [0.0, y0, 0.0], "to": [16.0, y1, 16.0], "faces": faces}
        mc = {"parent": "block/block", "textures": {"0": "unit_operations:block/x", "particle": "unit_operations:block/x"},
              "elements": [el]}
        with open(os.path.join(d, "%s_%s.json" % (base, role)), "w", encoding="utf-8") as fh:
            json.dump(mc, fh, ensure_ascii=False, indent=1)


def selftest():
    """注入自证：① 带 3.76px 空档的临时族 ⇒ 必红；② 把空档补上 ⇒ 必绿。"""
    base = "tankv_selftest"
    fixed_spans = {"single": (0.0, 16.0), "bottom": (0.0, 16.0),
                   "middle": (0.0, 16.0), "top": (0.0, 16.0)}
    gap_spans = {"single": (0.0, 16.0), "bottom": (0.0, 12.72),
                 "middle": (0.48, 12.72), "top": (0.48, 16.0)}
    cases = [
        ("① 带空档的临时族（bottom 0->12.72 / middle 0.48->12.72 / top 0.48->16）⇒ 期望红",
         gap_spans, 1),
        ("② 把空档补上（各段 y 覆盖 [0,16]）⇒ 期望绿", fixed_spans, 0),
    ]
    failed = 0
    for title, spans, want in cases:
        d = tempfile.mkdtemp(prefix="_vc_selftest_")
        try:
            _write_fixture(d, base, spans, EXPECT_CAPS)
            print("=" * 78)
            print(title)
            rc = run(d, quiet=False)
            good = (rc == want)
            print("    => exit=%d, 期望 exit=%d : %s" % (rc, want, "符合" if good else "★不符"))
            if not good:
                failed += 1
        finally:
            shutil.rmtree(d, ignore_errors=True)
    print("=" * 78)
    if failed:
        print("[FAIL] 注入自证 %d/2 条不符 —— 判据的空档口径有问题" % failed)
        return 1
    print("[PASS] 注入自证 2/2：带空档必红、补上空档必绿")
    return 0


def usage():
    sys.stderr.write(
        "usage: python check_variant_continuity.py [models-dir] [--quiet]\n"
        "       python check_variant_continuity.py --selftest\n"
        "error: too many arguments / unknown flag -- refusing to run silently.\n")


def main(argv):
    args = argv[1:]
    if "--selftest" in args:
        if len(args) != 1:
            usage()
            return 2
        return selftest()
    quiet = "--quiet" in args
    pos = [a for a in args if not a.startswith("-")]
    unknown = [a for a in args if a.startswith("-") and a != "--quiet"]
    if unknown or len(pos) > 1:
        usage()
        return 2
    return run(pos[0] if pos else DEFAULT_MODELS, quiet=quiet)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
