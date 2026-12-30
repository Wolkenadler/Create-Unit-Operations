#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/audit_v5_facing_symmetry.py —— v5 造型件「朝向对称性」确定性审计。

口径
----
对每个当前 `facing="none"` 的 v5 部件（按方块粒度，含 5 饰面），在「同一世界连纹
状态码 code」下比较 4 个朝向下的世界外观：
  · facing f 的模型（盒表 + 6 面贴图，mask = masks_for(conn, f, code)；
    shape_boxes 件 shape/rot 由 shape_for_conn(code) 推导 + 贴图 sp_tex_grid）整体
    绕 y 顺时针转 f×90°（与 blockstate `y=90*F` / render.py rot_pt 同式）；
  · 把可见表面按每个 1px 贴图单元（带颜色）做刚体旋转（贴图随几何走），
    再做 6 个正交视图（每方向取最靠外一面）逐像素比较 f=0 与 f=1/2/3；
  · 6 个连纹布尔全枚举（无 conn 件只测 code=0）。
若全部相同 → 四向旋转对称，可保持 facing="none"；否则（或不确定）→ 必须改成
facing="4"（这样 blockstate 才有 4 个朝向变体、MachineSpec 才能约束并旋转它）。

⚠️ 覆盖边界（2026-12-29 记）：本脚本**只审 facing="none"** 的部件；facing="4" 的
部件直接 skipped（现在全 273 件都是 facing="4"，所以本脚本必然 0 件待翻转 —— 是
空审，不是「朝向×连纹全绿」）。朝向×连纹的 mask/uv 正确性由
工具/check_v5_conn_facing.py 用 MC FaceBakery 口径独立复核。

跑法
----
  python 工具/audit_v5_facing_symmetry.py            # 只审计并打印汇总
  python 工具/audit_v5_facing_symmetry.py --apply    # 审计并把需翻转件在
                                                      # 设计真值 kit.py / parts.py 里
                                                      # 的 facing="none" → facing="4"
  python 工具/audit_v5_facing_symmetry.py --json     # 额外输出 JSON 结果
"""
import argparse
import ast
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (HERE, os.path.join(ROOT, "预览", "新一系-20261227", "_shared")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_v5_blocks_assets as G  # noqa: E402
import v5_textures as T           # noqa: E402

FACES = ("north", "south", "east", "west", "up", "down")


# ── 面单元（1px 贴图单元）表 ──────────────────────────────────────────────
def build_faces(boxes, grid_of_face):
    """boxes → [(dir, plane, {(i,j): color})]。

    grid_of_face(face) → 16×16 hex 网格。cell 约定：
      north/south: (i=x, j=y)；east/west: (i=z, j=y)；up/down: (i=x, j=z)。
    颜色取 face_uv_rect 口径（machine_render._corners / _uv_corners）：
      north: row=15-y, col=x；south: row=15-y, col=15-x
      west:  row=15-y, col=z；east:  row=15-y, col=15-z
      up:    row=z,    col=x；down:  row=15-z, col=x
    """
    grids = {}

    def g(face):
        if face not in grids:
            grids[face] = grid_of_face(face)
        return grids[face]

    out = []
    for (x0, y0, z0, x1, y1, z1) in boxes:
        for face in FACES:
            if face == "north":
                plane, cells = z0, {}
                gr = g(face)
                for y in range(y0, y1):
                    row = gr[15 - y]
                    for x in range(x0, x1):
                        cells[(x, y)] = row[x]
            elif face == "south":
                plane, cells = z1, {}
                gr = g(face)
                for y in range(y0, y1):
                    row = gr[15 - y]
                    for x in range(x0, x1):
                        cells[(x, y)] = row[15 - x]
            elif face == "west":
                plane, cells = x0, {}
                gr = g(face)
                for y in range(y0, y1):
                    row = gr[15 - y]
                    for z in range(z0, z1):
                        cells[(z, y)] = row[z]
            elif face == "east":
                plane, cells = x1, {}
                gr = g(face)
                for y in range(y0, y1):
                    row = gr[15 - y]
                    for z in range(z0, z1):
                        cells[(z, y)] = row[15 - z]
            elif face == "up":
                plane, cells = y1, {}
                gr = g(face)
                for z in range(z0, z1):
                    row = gr[z]
                    for x in range(x0, x1):
                        cells[(x, z)] = row[x]
            else:  # down
                plane, cells = y0, {}
                gr = g(face)
                for z in range(z0, z1):
                    row = gr[15 - z]
                    for x in range(x0, x1):
                        cells[(x, z)] = row[x]
            out.append((face, plane, cells))
    return out


def rot_faces(faces, f):
    """把面单元整体绕 y 顺时针转 f×90°（rot_pt: (x,y,z)→(16-z,y,x)）。"""
    for _ in range(int(f) % 4):
        nxt = []
        for d, p, cells in faces:
            if d == "north":
                nxt.append(("east", 16 - p, {(i, j): c for (i, j), c in cells.items()}))
            elif d == "east":
                nxt.append(("south", p, {(15 - i, j): c for (i, j), c in cells.items()}))
            elif d == "south":
                nxt.append(("west", 16 - p, {(i, j): c for (i, j), c in cells.items()}))
            elif d == "west":
                nxt.append(("north", p, {(15 - i, j): c for (i, j), c in cells.items()}))
            elif d == "up":
                nxt.append(("up", p, {(15 - j, i): c for (i, j), c in cells.items()}))
            else:
                nxt.append(("down", p, {(15 - j, i): c for (i, j), c in cells.items()}))
        faces = nxt
    return faces


def views(faces):
    """6 个正交视图：每视图 16×16 颜色元组（world-aligned 像素坐标）。

    水平面 [row=15-j][col=i]；上/下 [row=j][col=i]。
    每像素取该朝向最靠外的一面（north/west/down 取最小 plane，south/east/up 取最大）。
    """
    out = {}
    for d in FACES:
        best_plane = [[None] * 16 for _ in range(16)]
        img = [[None] * 16 for _ in range(16)]
        for dd, plane, cells in faces:
            if dd != d:
                continue
            for (i, j), c in cells.items():
                row, col = (15 - j, i) if d in ("north", "south", "east", "west") else (j, i)
                bp = best_plane[row][col]
                better = (bp is None
                          or (d in ("north", "west", "down") and plane < bp)
                          or (d in ("south", "east", "up") and plane > bp))
                if better:
                    best_plane[row][col] = plane
                    img[row][col] = c
        out[d] = tuple(tuple(r) for r in img)
    return out


# ── 单方块某 (facing, code) 的 6 视图 ──────────────────────────────────────
def model_faces(b, f, code):
    """按生成器同口径造该方块在 facing=f、世界连纹码=code 下的 canonical 面单元。"""
    p = b["p"]
    conn = b["conn"]
    masks = T.masks_for(conn, f, code)
    if b["shape_kind"] == "special":
        shape, rot = T.shape_for_conn(code, p.get("shape_boxes"))
        boxes = T.sp_shape_boxes(p, shape, rot)
        faces = build_faces(
            boxes,
            lambda face: T.sp_tex_grid(p, face, masks[FACES.index(face)], shape, rot))
    elif b["kind"] == "kit":
        boxes = p["boxes"]
        faces = build_faces(
            boxes,
            lambda face: T.kit_face(b["pid"], b["fin"], face, masks[FACES.index(face)],
                                    "straight"))
    else:
        boxes = p["boxes"]
        faces = build_faces(
            boxes,
            lambda face: T.sp_face(p, face, masks[FACES.index(face)]))
    return faces


def audit_block(b):
    """返回 (symmetric: bool, bad: list[(f, code)])。"""
    conn = b["conn"]
    codes = range(64) if conn else (0,)
    base_cache = {}
    for code in codes:
        base_cache[code] = model_faces(b, 0, code)
    for code in codes:
        v0 = views(base_cache[code])
        for f in (1, 2, 3):
            vf = views(rot_faces(model_faces(b, f, code), f))
            if vf != v0:
                return False, [(f, code)]
    return True, []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="把需翻转件 facing none→4")
    ap.add_argument("--json", action="store_true", help="额外输出 JSON")
    args = ap.parse_args()

    blocks = G.catalog()
    # 跟随生成器的真实总数（2026-12-29 火力发电 tpu_* 加入后已 273，不再写死 261）
    assert len(blocks) == G.EXPECTED_TOTAL, len(blocks)

    # 按部件聚合（kit pid 含 5 饰面；special pid 唯一）
    part_blocks = {}
    for b in blocks:
        key = ("kit", b["pid"]) if b["kind"] == "kit" else ("special", b["pid"], b["mid"])
        part_blocks.setdefault(key, []).append(b)

    results = {}   # key -> dict(facing, sym, asym_bids, bad)
    for key, bs in sorted(part_blocks.items()):
        facing_attr = bs[0]["p"].get("facing", "none")
        if facing_attr != "none":
            results[key] = dict(facing=facing_attr, sym=None, asym_bids=[],
                                bad=[], skipped=True)
            continue
        asym_bids = []
        bad = []
        for b in bs:
            sym, badlist = audit_block(b)
            if not sym:
                asym_bids.append(b["bid"])
                if not bad:
                    bad = badlist
        results[key] = dict(facing=facing_attr, sym=(len(asym_bids) == 0),
                            asym_bids=asym_bids, bad=bad, skipped=False)

    # 汇总输出
    keep_none = [k for k, r in results.items() if not r["skipped"] and r["sym"]]
    flip = [k for k, r in results.items() if not r["skipped"] and not r["sym"]]
    print("== v5 facing=none 对称性审计 ==")
    print("审计 facing=none 部件数: %d（kit %d / special %d）"
          % (len(keep_none) + len(flip),
             sum(1 for k in keep_none + flip if k[0] == "kit"),
             sum(1 for k in keep_none + flip if k[0] == "special")))
    print("\n-- 保持 facing=none（四向旋转对称）: %d --" % len(keep_none))
    for k in sorted(keep_none):
        name = k[1] if k[0] == "kit" else "%s/%s" % (k[2], k[1])
        print("  %-6s %-40s blocks=%d" % (k[0], name, len(part_blocks[k])))
    print("\n-- 需翻转 facing=4（非四向对称）: %d --" % len(flip))
    by_mid = {}
    for k in sorted(flip):
        name = k[1] if k[0] == "kit" else k[1]
        mid = "-" if k[0] == "kit" else k[2]
        by_mid.setdefault(mid, []).append(k[1])
        r = results[k]
        print("  %-6s %-28s %-32s bad=%s" % (k[0], mid, name, r["bad"][:2]))
    print("\n-- 按机统计（翻转件数） --")
    for mid in sorted(by_mid):
        print("  %-28s %d: %s" % (mid, len(by_mid[mid]), ", ".join(by_mid[mid])))

    # 五份 kit.py 副本必须一致（各套题 parts.py 各自 import 本套题 _shared/kit.py）
    kps = kit_paths()
    maps = {kp: _kit_facing_map(kp) for kp in kps}
    ref = maps[kps[0]]
    drift = [kp for kp in kps[1:] if maps[kp] != ref]
    print("\n-- kit.py 副本一致性：%d 份，%s --"
          % (len(kps), "全部一致" if not drift else "漂移: %s" % drift))
    if drift:
        for kp in drift:
            diffs = {pid: (ref.get(pid), maps[kp].get(pid))
                     for pid in sorted(set(ref) | set(maps[kp]))
                     if ref.get(pid) != maps[kp].get(pid)}
            print("  %s: %s" % (kp, diffs))
        if args.apply:
            raise AssertionError("kit.py 副本不一致，先同步再 --apply")

    if args.json:
        print("\nJSON " + json.dumps(
            {("%s:%s" % (k[0], k[1] if k[0] == "kit" else k[2] + "/" + k[1])):
             dict(sym=r["sym"], skipped=r["skipped"]) for k, r in results.items()},
            ensure_ascii=False, indent=1))

    if args.apply:
        apply_flips(flip, part_blocks)
    return 0


# ── 设计真值文件 facing="none" → facing="4"（按 AST 精确定位） ───────────────
def _kit_facing_map(path):
    """{pid: facing}（kit.py 的 dict(pid=..., facing=...) 列表）。"""
    tree = ast.parse(open(path, encoding="utf-8").read(), filename=path)
    out = {}
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "dict"):
            continue
        kws = {k.arg: k.value for k in node.keywords if k.arg}
        pid, fac = kws.get("pid"), kws.get("facing")
        if (isinstance(pid, ast.Constant) and isinstance(pid.value, str)
                and isinstance(fac, ast.Constant) and isinstance(fac.value, str)):
            out[pid.value] = fac.value
    return out


def _find_facing_spans(path):
    """返回 {pid: (line, col_start, col_end)}：dict(...) 调用里 pid 字面量对应的
    facing="none" 字符串字面量的源码区间（1-based line，0-based UTF-8 字节列，
    与 ast col_offset 一致）。"""
    with open(path, "rb") as f:
        raw = f.read()
    src = raw.decode("utf-8")
    tree = ast.parse(src, filename=path)
    sp = {}
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "dict"):
            continue
        kws = {k.arg: k.value for k in node.keywords if k.arg}
        pid = kws.get("pid")
        fac = kws.get("facing")
        if not (isinstance(pid, ast.Constant) and isinstance(pid.value, str)):
            continue
        if fac is None:
            continue
        if isinstance(fac, ast.Constant) and fac.value == "none":
            sp[pid.value] = (fac.lineno, fac.col_offset, fac.end_col_offset)
    return raw, sp


def _replace_none_to_4(path, pids):
    raw, sp = _find_facing_spans(path)
    lines = raw.splitlines(keepends=True)
    todo = sorted((sp[pid] for pid in pids if pid in sp), reverse=True)
    changed = 0
    for (ln, c0, c1) in todo:
        line = lines[ln - 1]
        old = line[c0:c1]
        assert old in (b'"none"', b"'none'"), (path, ln, old)
        q = old[0:1]
        lines[ln - 1] = line[:c0] + q + b"4" + q + line[c1:]
        changed += 1
    if changed:
        with open(path, "wb") as f:
            f.write(b"".join(lines))
    return changed, len(pids)


def kit_paths():
    """所有「新一系」套题的 _shared/kit.py（每套题各有一份同内容副本，必须同步）。"""
    base = os.path.join(ROOT, "预览")
    out = []
    for name in sorted(os.listdir(base)):
        if not (name.startswith("新一系-") or name.startswith("终局奇观-")):
            continue
        p = os.path.join(base, name, "_shared", "kit.py")
        if os.path.isfile(p):
            out.append(p)
    return out


def apply_flips(flip_keys, part_blocks):
    # 按源文件分组
    kit_pids = sorted(k[1] for k in flip_keys if k[0] == "kit")
    total_changed = 0
    total_expected = 0
    if kit_pids:
        for kit_path in kit_paths():
            ch, exp = _replace_none_to_4(kit_path, kit_pids)
            print("[apply] %s: %d/%d" % (kit_path, ch, exp))
            total_changed += ch
            total_expected += exp
    special_by_mid = {}
    for k in flip_keys:
        if k[0] == "special":
            special_by_mid.setdefault(k[2], []).append(k[1])
    # 定位 mid → parts.py
    paths = {}
    for base, mids in T.special_dirs():
        for mid in mids:
            paths[mid] = os.path.join(base, mid, "parts.py")
    for mid in sorted(special_by_mid):
        ch, exp = _replace_none_to_4(paths[mid], special_by_mid[mid])
        print("[apply] %s: %d/%d" % (paths[mid], ch, exp))
        total_changed += ch
        total_expected += exp
    print("[apply] 总计翻转 %d/%d 件" % (total_changed, total_expected))
    assert total_changed == total_expected, "有部件未在设计真值中定位到 facing"


if __name__ == "__main__":
    sys.exit(main())
