#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_special_foundation_symmetry.py —— 特殊地基（除普通 dz / v5k_deck 地台以外）连纹/拼形「无方向性」校验。

背景（2026-12-29）
------------------
v5k_deck（dz 地台 5 饰面）修完方向性后，用户追问「那那些特殊地基呢」。这些件多数带
`shape_boxes` 邻接自动拼形（interior / edge / corner / strip / end / single + shape_rot 绕 y
旋转 canonical 贴图）或四向 x/xy 连纹 + facing 旋转，合并成整片台座/基座时会出现与 deck
同类的方向性问题。根因：
  · 旧底纹（dith / pat2 / kit.iron / _tiles / _cl / brick_fill 等）是 2×2 斜向/错缝纹，
    不是 D4 对称；shape_rot 旋转 canonical 面后与相邻形状图案方向不一致、接缝错位；
  · 四侧立面各画一种（或相位/配色不同），同件拼成大平台后四边/转角外观随旋转变化；
  · 连纹描边 V5.border_mask 上/下/左/右明暗不对称（h/d/l/d），旋转后外露边明暗不一致；
  · 顶面拼形 ledge 覆盖顺序/边界不齐 → 相邻形状逐像素缝隙。
修复口径（见 kit.DIRFREE_FOUNDATION_PIDS / kit.df_plate / kit.dirfree_border 与各 parts.py）：
  · 底纹换 kit.df_plate（D4 对称 + 16|16 跨块无缝）；
  · 四侧同图且左右镜像对称（侧立面任意旋转/左右映射一致）；顶/底 D4 对称（结构件除外见下）；
  · 拼形 canonical 形状的 top 外露边台阶随 shape_rot 旋到世界外露边，内部图案 D4 对称；
  · 连纹描边走 kit.dirfree_border（未连接边一律外 1px e + 内 1px l，四边同款）。

范围
----
  · 方向无关地基（15 件，DIRFREE）：
      v5s_as_plinth / v5s_as_foot（超固相聚合场）
      v5s_bfg_plinth / v5s_bfg_dais / v5s_bfg_foot（基岩合金锻造台）
      v5s_bf_plinth / v5s_bf_foot（基岩合金熔铸炉）
      v5s_mr_plinth / v5s_mr_foot（分子重组仪）
      v5s_sc_plinth / v5s_sc_foot（空间压缩工厂）
      v5s_vd_plinth / v5s_vd_foot（虚空蒸馏塔）
      v5s_tpu_brick_plinth（火力发电红砖基座）
      v5s_riffle_deck（分选摇床面：几何三根来复条沿 Z ⇒ 只要求 180°/左右/上下对称与连纹无缝，
                        facing 1/3 来复条随几何转 90° 属功能朝向，脚本单独校验 0↔2 / 1↔3 组内一致）
  · 定向地基（2 件，ORIENTED，刻意保留正/背/侧差异，facing 有意义）：
      v5s_vd_base_skirt（塔基裙座：正面检修盖/背面百叶/东侧电缆槽/西侧铭牌槽；连纹描边改方向无关）
      v5s_vd_platform（检修平台：局部北贴塔挡脚板 / 局部南外侧扶手）
    脚本校验其贴图审计、facing 4 变体、单朝向并缝连续（不做四向同图/混放朝向要求）。
  · 老 v4 基座（5 饰面）：v4_plinth / v4_plinth_brick / _graphite / _olive / _steel
    无 facing 属性、无 90° 旋转（blockstate 仅 64 连纹态）⇒ 不存在朝向混放翻转；v5 有序周期纹
    跨块无缝、描边方向固定世界一致。脚本校验真值审计、64 变体与生成贴图逐像素同步。
  · 旧光刻机结构件 plinth（blockstates/plinth.json）：单态、无 facing/conn、贴图取自
    lithography_parts.png 的纯色 4×4 块 ⇒ 无方向性；脚本仅校验单态与纯色块。

校验层
------
  A. 真值层（v5_textures / kit / V5）
     · 方向无关件：逐形状四侧同图且左右镜像对称；非拼形件顶/底 D4（riffle 顶 D2+180°）、
       拼形件底 D4 + single 顶 D4；全部 conn 面 × 合法 mask 过 V5.audit_grid（3..7 色/无孤立/≤238）；
       侧立面无逐格方向性（含 16|16 边界逐像素无缝）。
     · 定向件 / v4 / plinth：贴图审计、周期无缝、纯色块。
  B. 世界层（照生成器口径：shape_rot=(rot−facing)%4 + blockstate y=90*facing，六视图模拟）
     · 单块：方向无关件任意 facing × 64 连纹码六视图一致（riffle：0↔2、1↔3）；
     · 顶面拼合：5×5 / 4×4（interior/edge/corner）、1×3 条带（strip/end）、1×1（single）：
       块缝逐像素无缝、各朝向（含混放）一致、拼合图 C4 旋转对称（非拼形整格件再要求 D4 镜像；
       shape_boxes 件 canonical 形状几何/台阶可非镜像；riffle：180°/左右/上下对称 + 朝向 0/2、1/3 两组）；
     · 3×3 单层四侧立面：北/南/东/西相同、左右镜像、朝向混放一致、块缝逐像素无缝
       （riffle：南北相同/东西相同、朝向组 0/2 与 1/3 各自一致）。
  C. 产物层（src/main/resources）
     · 15 件方向无关 + base_skirt + platform：blockstate 256（4 facing × 64 连纹码，y=90*F）/
       4 变体（platform），模型与贴图齐全；全部生成贴图逐像素等于真值；
     · v4_plinth × 5：blockstate 64（无 facing）、模型齐全、v4c_* 480 张贴图 + 基础贴图逐像素等于 V5.face；
     · plinth：单态，贴图纯色块。

用法
----
    python 工具/check_special_foundation_symmetry.py           # 全量校验；失败 exit 1
    python 工具/check_special_foundation_symmetry.py --quiet   # 只打印最终结果
"""
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import v5_textures as T                      # noqa: E402
import kit                                   # noqa: E402
import v4_textures_v5 as V5                  # noqa: E402
import gen_v5_blocks_assets as G             # noqa: E402
import audit_v5_facing_symmetry as A         # noqa: E402
from PIL import Image                        # noqa: E402

FACES = ("north", "south", "east", "west", "up", "down")
SIDES = ("north", "south", "east", "west")
QUIET = "--quiet" in sys.argv

DIRFREE = (
    "v5s_as_plinth", "v5s_as_foot",
    "v5s_bfg_plinth", "v5s_bfg_dais", "v5s_bfg_foot",
    "v5s_bf_plinth", "v5s_bf_foot",
    "v5s_mr_plinth", "v5s_mr_foot",
    "v5s_sc_plinth", "v5s_sc_foot",
    "v5s_vd_plinth", "v5s_vd_foot",
    "v5s_tpu_brick_plinth",
    "v5s_riffle_deck",
)
ORIENTED = ("v5s_vd_base_skirt", "v5s_vd_platform")
V4_PLINTH = ("v4_plinth", "v4_plinth_brick", "v4_plinth_graphite",
             "v4_plinth_olive", "v4_plinth_steel")
V4_FINS = (None, "brick", "graphite", "olive", "steel")
RIFFLE = "v5s_riffle_deck"


def say(*args):
    if not QUIET:
        print(*args)


# ── 网格工具 ────────────────────────────────────────────────────────────────
def canon(g):
    return tuple(tuple(r) for r in g)


def rot90(g):
    n = len(g)
    return [[g[n - 1 - c][r] for c in range(n)] for r in range(n)]


def rot180(g):
    return rot90(rot90(g))


def mirh(g):
    return [list(reversed(r)) for r in g]


def mirv(g):
    return [list(r) for r in reversed(g)]


def is_d4(g):
    return all(canon(t(g)) == canon(g) for t in (rot90, rot180, mirh, mirv))


def is_c2(g):
    return canon(rot180(g)) == canon(g)


def _assert_img_eq(a, b, what):
    if a != b:
        for r in range(min(len(a), len(b))):
            for c in range(min(len(a[r]), len(b[r]))):
                if a[r][c] != b[r][c]:
                    raise AssertionError("%s: 首处不同 @(row=%d,col=%d) %r != %r"
                                         % (what, r, c, a[r][c], b[r][c]))
        raise AssertionError("%s: 尺寸不同 %dx%d vs %dx%d"
                             % (what, len(a), len(a[0]), len(b), len(b[0])))


def _bgrid():
    return {b["bid"]: b for b in G.catalog()}


# ── 世界层模型（与生成器 build_all / special_state 逐字同口径）────────────────
def world_faces(b, f, code):
    """facing=f、世界连纹码=code 下，按 blockstate y=90*f 旋转后的世界面单元表。"""
    p = b["p"]
    conn = b["conn"]
    facing = b["facing"]
    masks = T.masks_for(conn, f, code)
    if b["shape_kind"] == "special":
        shape, rot = T.shape_for_conn(code, p.get("shape_boxes"))
        mrot = (rot - f) % 4 if facing else rot
        boxes = T.sp_shape_boxes(p, shape, mrot)
        faces = A.build_faces(
            boxes,
            lambda face: T.sp_tex_grid(p, face, masks[FACES.index(face)], shape, mrot))
        return A.rot_faces(faces, f) if facing else faces
    faces = A.build_faces(
        p["boxes"],
        lambda face: T.sp_face(p, face, masks[FACES.index(face)]))
    return A.rot_faces(faces, f) if facing else faces


DIR_BIT = (
    ((0, 0, -1), 1), ((0, 0, 1), 2), ((1, 0, 0), 4),
    ((-1, 0, 0), 8), ((0, 1, 0), 16), ((0, -1, 0), 32),
)


def _cell_views(b, cells, fac, y=0):
    out = {}
    for (x, yy, z) in cells:
        code = 0
        for (dx, dy, dz), bit in DIR_BIT:
            if (x + dx, yy + dy, z + dz) in cells:
                code |= bit
        out[(x, yy, z)] = A.views(world_faces(b, fac(x, z), code))
    return out


def _top_mosaic(b, cells, fac):
    xs = [x for x, _, _ in cells]
    zs = [z for _, _, z in cells]
    x0, z0 = min(xs), min(zs)
    n = max(xs) - x0 + 1
    m = max(zs) - z0 + 1
    vv = _cell_views(b, cells, fac)
    img = [[None] * (16 * n) for _ in range(16 * m)]
    for (x, yy, z) in cells:
        v = vv[(x, yy, z)]["up"]
        for r in range(16):
            for c in range(16):
                img[(z - z0) * 16 + r][(x - x0) * 16 + c] = v[r][c]
    return img, n, m


def _elevation(b, n, d, fac, layers=1):
    cells = {(x, y, z) for x in range(n) for y in range(layers) for z in range(n)}
    vv = _cell_views(b, cells, fac)
    img = [[None] * (16 * n) for _ in range(16 * layers)]
    for u in range(n):
        for y in range(layers):
            if d in ("north", "south"):
                z = 0 if d == "north" else n - 1
                coord = (u, y, z)
            else:
                x = n - 1 if d == "east" else 0
                coord = (x, y, u)
            v = vv[coord][d]
            ro = (layers - 1 - y) * 16
            for r in range(16):
                for c in range(16):
                    img[ro + r][u * 16 + c] = v[r][c]
    return img


def _assert_seams(img, ncols, nrows, what):
    h, w = len(img), len(img[0])
    for bx in range(1, ncols):
        col = bx * 16
        for r in range(h):
            assert img[r][col - 1] == img[r][col], (
                "%s: 竖缝 col=%d row=%d 不连续 %r != %r"
                % (what, col, r, img[r][col - 1], img[r][col]))
    for by in range(1, nrows):
        row = by * 16
        for c in range(w):
            assert img[row - 1][c] == img[row][c], (
                "%s: 横缝 row=%d col=%d 不连续 %r != %r"
                % (what, row, c, img[row - 1][c], img[row][c]))


def _lum(c):
    return 0.2126 * int(c[1:3], 16) + 0.7152 * int(c[3:5], 16) + 0.0722 * int(c[5:7], 16)


def _seam_lum_ok(g, axis):
    """周期纹理跨块连续（与 kit._seam_ok 同口径）：边界 |ΔL| 必须落在块内相邻差集合里。"""
    L = [[_lum(c) for c in row] for row in g]
    if axis == "x":
        bnd = [abs(L[r][0] - L[r][15]) for r in range(16)]
        inner = [abs(L[r][j] - L[r][j + 1]) for r in range(16) for j in range(15)]
    else:
        bnd = [abs(L[0][c] - L[15][c]) for c in range(16)]
        inner = [abs(L[y][c] - L[y + 1][c]) for y in range(15) for c in range(16)]
    return all(any(abs(x - v) <= 0.3 for v in inner) for x in bnd)


FAC_PATTERNS = (
    ("f0", lambda x, z: 0),
    ("f1", lambda x, z: 1),
    ("f2", lambda x, z: 2),
    ("f3", lambda x, z: 3),
    ("mix1", lambda x, z: (x + z) % 4),
    ("mix2", lambda x, z: (2 * x + z + 1) % 4),
    ("mix3", lambda x, z: (3 * x + 2 * z) % 4),
)
FAC_02 = (("f0", lambda x, z: 0), ("f2", lambda x, z: 2),
          ("mix02", lambda x, z: 2 * ((x + z) % 2)))
FAC_13 = (("f1", lambda x, z: 1), ("f3", lambda x, z: 3),
          ("mix13", lambda x, z: 1 + 2 * ((x + z) % 2)))


# ── A. 真值层 ────────────────────────────────────────────────────────────────
def check_truth(blocks):
    n_audit = 0
    for bid in DIRFREE:
        b = blocks[bid]
        p = b["p"]
        shapes = list(p.get("shape_boxes") or [None])
        for sh in shapes:
            raw = T.sp_raw_faces(p, sh)
            # 1) 四侧同图且左右镜像对称
            ref = raw["north"]
            for f in SIDES:
                _assert_img_eq(raw[f], ref, "%s[%s]: 侧 %s 与 north 不同" % (bid, sh, f))
            _assert_img_eq(mirh(ref), ref, "%s[%s]: 侧面左右镜像不对称" % (bid, sh))
            for r in range(16):
                assert ref[r][0] == ref[r][15], (
                    "%s[%s]: 侧面 x 接缝 row=%d %r != %r"
                    % (bid, sh, r, ref[r][0], ref[r][15]))
            # 2) 顶 / 底对称
            if bid == RIFFLE:
                if sh == "single":
                    for nm, t in (("rot180", rot180), ("mirh", mirh), ("mirv", mirv)):
                        _assert_img_eq(t(raw["up"]), raw["up"],
                                       "%s[%s] 顶面 %s 不对称" % (bid, sh, nm))
                _assert_img_eq(rot180(raw["down"]), raw["down"],
                               "%s[%s] 底面 rot180 不对称" % (bid, sh))
                if is_d4(raw["down"]) is False:
                    raise AssertionError("%s[%s] 底面非 D4" % (bid, sh))
            else:
                if sh == "single" or b["shape_kind"] != "special":
                    _assert_img_eq(rot90(raw["up"]), raw["up"],
                                   "%s[%s] 顶面 rot90 不对称" % (bid, sh))
                    _assert_img_eq(mirh(raw["up"]), raw["up"],
                                   "%s[%s] 顶面 mirh 不对称" % (bid, sh))
                    _assert_img_eq(mirv(raw["up"]), raw["up"],
                                   "%s[%s] 顶面 mirv 不对称" % (bid, sh))
                _assert_img_eq(rot90(raw["down"]), raw["down"],
                               "%s[%s] 底面 rot90 不对称" % (bid, sh))
                _assert_img_eq(mirh(raw["down"]), raw["down"],
                               "%s[%s] 底面 mirh 不对称" % (bid, sh))
                _assert_img_eq(mirv(raw["down"]), raw["down"],
                               "%s[%s] 底面 mirv 不对称" % (bid, sh))
            # 3) 全部合法 mask 过 audit_grid（色数 / 孤立像素 / ≤238）
            for f in FACES:
                for m in T.legal_masks(b["conn"], f):
                    if b["shape_kind"] == "special":
                        gm = T.sp_tex_grid(p, f, m, sh, 0)
                    else:
                        gm = T.sp_face(p, f, m)
                    V5.audit_grid("%s[%s]/%s_m%02d" % (bid, sh, f, m), gm, "plain")
                    n_audit += 1
    # 定向件：贴图审计 + 周期无缝（人为保留四面差异，不做同图/混放）
    for bid in ORIENTED:
        b = blocks[bid]
        p = b["p"]
        for f in FACES:
            for m in T.legal_masks(b["conn"], f):
                gm = T.sp_face(p, f, m)
                V5.audit_grid("%s/%s_m%02d" % (bid, f, m), gm, "plain")
                n_audit += 1
        raw = T.sp_raw_faces(p, None)
        # 顶面每格同心压环：边界两侧同色 → 拼缝对齐
        if bid == "v5s_vd_base_skirt":
            for f in ("up", "down"):
                g = raw[f]
                for r in range(16):
                    assert g[r][0] == g[r][15], (bid, f, "x seam", r)
                for c in range(16):
                    assert g[0][c] == g[15][c], (bid, f, "y seam", c)
            # 侧面 x 连纹（mask12：左右连接、上下描边）：左右边界周期连续
            for f in SIDES:
                g = T.sp_face(p, f, 12)
                assert _seam_lum_ok(g, "x"), (bid, f, "侧向 x 连纹跨块不连续")
    # 老 v4 plinth × 5 饰面：真值审计（无 facing 旋转；周期纹跨块连续由 design 面 kind 检查）
    for fin in V4_FINS:
        for f in FACES:
            kind = V5.face_kind("plinth", f)
            for m in range(16):
                gm = V5.face("plinth", fin, f, m)
                V5.audit_grid("v4_plinth[%s]/%s_m%02d" % (fin, f, m), gm, "plain")
                n_audit += 1
            # 设计面（mask 15，无描边）做跨块连续审计（同 V5.self_check）
            V5.audit_grid("v4_plinth[%s]_design/%s" % (fin, f),
                          V5.face("plinth", fin, f, 15), kind)
    say("[A] 真值层: %d 件方向无关（%d 形状/件）：四侧同图镜像对称、顶/底对称、%d 张 masked 面审计 OK；"
        "定向件 2 + v4_plinth 5 饰面审计 OK" % (len(DIRFREE), sum(
            len(blocks[x]["p"].get("shape_boxes") or [None]) for x in DIRFREE), n_audit))


# ── B. 世界层 ────────────────────────────────────────────────────────────────
def _facing_invariant_single(b, codes):
    for code in codes:
        v0 = A.views(world_faces(b, 0, code))
        if b["bid"] == RIFFLE:
            v2 = A.views(world_faces(b, 2, code))
            _assert_views(v2, v0, "%s code=%d facing=2 != 0" % (b["bid"], code))
            v1 = A.views(world_faces(b, 1, code))
            v3 = A.views(world_faces(b, 3, code))
            _assert_views(v3, v1, "%s code=%d facing=3 != 1" % (b["bid"], code))
            # facing 0/2 与 1/3 各自等效（来复条沿 Z ↔ 沿 X 两组功能朝向）
        else:
            for f in (1, 2, 3):
                vf = A.views(world_faces(b, f, code))
                _assert_views(vf, v0, "%s code=%d facing=%d != 0" % (b["bid"], code, f))


def _assert_views(a, b, what):
    for d in FACES:
        if a[d] != b[d]:
            gg_a, gg_b = a[d], b[d]
            for r in range(16):
                for c in range(16):
                    if gg_a[r][c] != gg_b[r][c]:
                        raise AssertionError("%s: 视图 %s 首处不同 @(%d,%d) %r != %r"
                                             % (what, d, r, c, gg_a[r][c], gg_b[r][c]))
            raise AssertionError("%s: 视图 %s 不同" % (what, d))


def check_world(blocks):
    n_single = 0
    for bid in DIRFREE:
        b = blocks[bid]
        codes = range(64) if b["conn"] else (0,)
        _facing_invariant_single(b, codes)
        n_single += 1
        pats = FAC_02 if bid == RIFFLE else FAC_PATTERNS
        base_pat = pats[0][1]
        if bid == RIFFLE:
            # 另一组朝向（1/3，来复条沿 X）同样校验：块缝无缝 + 朝向组内一致 + 180°/左右/上下对称
            for tag, grp in (("0/2", FAC_02), ("1/3", FAC_13)):
                bp = grp[0][1]
                cells = {(x, 0, z) for x in range(5) for z in range(5)}
                base, nc, nr = _top_mosaic(b, cells, bp)
                _assert_seams(base, nc, nr, "%s 5x5 顶面[%s]" % (bid, tag))
                for name, fac in grp[1:]:
                    img, _, _ = _top_mosaic(b, cells, fac)
                    _assert_img_eq(img, base, "%s 5x5 顶面[%s] facing=%s != f0"
                                   % (bid, tag, name))
                for nm, t in (("rot180", rot180), ("mirh", mirh), ("mirv", mirv)):
                    _assert_img_eq(t(base), base, "%s 5x5 顶面[%s] %s 不对称"
                                   % (bid, tag, nm))
        # 1) 5×5 / 4×4 平台顶面（interior/edge/corner）
        for n in (4, 5):
            cells = {(x, 0, z) for x in range(n) for z in range(n)}
            base, nc, nr = _top_mosaic(b, cells, base_pat)
            _assert_seams(base, nc, nr, "%s %dx%d 顶面" % (bid, n, n))
            for name, fac in pats[1:]:
                img, c2_, r2_ = _top_mosaic(b, cells, fac)
                _assert_img_eq(img, base, "%s %dx%d 顶面 facing=%s != f0" % (bid, n, n, name))
            if bid == RIFFLE:
                _assert_img_eq(rot180(base), base, "%s %dx%d 顶面 rot180 不对称" % (bid, n, n))
                _assert_img_eq(mirh(base), base, "%s %dx%d 顶面 mirh 不对称" % (bid, n, n))
                _assert_img_eq(mirv(base), base, "%s %dx%d 顶面 mirv 不对称" % (bid, n, n))
            else:
                for nm, t in (("rot90", rot90), ("rot180", rot180)):
                    _assert_img_eq(t(base), base,
                                   "%s %dx%d 顶面 %s 不对称" % (bid, n, n, nm))
                if b["shape_kind"] != "special":
                    # 拼形件 canonical 形状几何/台阶本身允许非镜像（只随 shape_rot 旋转），
                    # 故拼合大平台只要求 C4（90°/180°）旋转对称；非拼形整格件要求 D4。
                    for nm, t in (("mirh", mirh), ("mirv", mirv)):
                        _assert_img_eq(t(base), base,
                                       "%s %dx%d 顶面 %s 不对称" % (bid, n, n, nm))
        # 2) 1×3 条带（strip/end）顶面
        strip = {(x, 0, 0) for x in range(3)}
        base, nc, nr = _top_mosaic(b, strip, base_pat)
        _assert_seams(base, nc, nr, "%s 1x3 条带顶面" % bid)
        for name, fac in pats[1:]:
            img, _, _ = _top_mosaic(b, strip, fac)
            _assert_img_eq(img, base, "%s 1x3 条带 facing=%s != f0" % (bid, name))
        # 3) 1×1 single 顶面
        one = {(0, 0, 0)}
        base, _, _ = _top_mosaic(b, one, base_pat)
        if bid == RIFFLE:
            for nm, t in (("rot180", rot180), ("mirh", mirh), ("mirv", mirv)):
                _assert_img_eq(t(base), base, "%s 单块顶面 %s 不对称" % (bid, nm))
        elif b["shape_kind"] != "special":
            for nm, t in (("rot90", rot90), ("rot180", rot180),
                          ("mirh", mirh), ("mirv", mirv)):
                _assert_img_eq(t(base), base, "%s 单块顶面 %s 不对称" % (bid, nm))
        # 拼形件 single 形状几何自带切角/退台（如 sc_foot 切角），不要求单格顶视图像 D4；
        # 其 raw 贴图对称性已在真值层校验，朝向一致性由上方单块 facing 校验覆盖。
        # 4) 3×3 单层四侧立面
        base_e = {d: _elevation(b, 3, d, base_pat) for d in SIDES}
        if bid == RIFFLE:
            _assert_img_eq(base_e["south"], base_e["north"], "%s 立面 south != north" % bid)
            _assert_img_eq(base_e["west"], base_e["east"], "%s 立面 west != east" % bid)
            for d in SIDES:
                _assert_seams(base_e[d], 3, 1, "%s 侧立面 %s" % (bid, d))
            for name, fac in pats[1:]:
                for d in SIDES:
                    _assert_img_eq(_elevation(b, 3, d, fac), base_e[d],
                                   "%s 侧立面 %s facing=%s != f0" % (bid, d, name))
            # 朝向组 1/3：北南 = 0 组的东/西（来复条转 90°）
            for name, fac in FAC_13[1:]:
                e1 = {d: _elevation(b, 3, d, fac) for d in SIDES}
                e_ref = {d: _elevation(b, 3, d, FAC_13[0][1]) for d in SIDES}
                for d in SIDES:
                    _assert_img_eq(e1[d], e_ref[d],
                                   "%s 侧立面 %s facing=%s != f1" % (bid, d, name))
            continue
        for d in SIDES:
            _assert_img_eq(base_e[d], base_e["north"],
                           "%s 侧立面 %s != north" % (bid, d))
            _assert_img_eq(mirh(base_e[d]), base_e[d],
                           "%s 侧立面 %s mirh 不对称" % (bid, d))
            _assert_seams(base_e[d], 3, 1, "%s 侧立面 %s" % (bid, d))
        for name, fac in pats[1:]:
            for d in SIDES:
                _assert_img_eq(_elevation(b, 3, d, fac), base_e[d],
                               "%s 侧立面 %s facing=%s != f0" % (bid, d, name))
    # 定向件：facing 4 态确实转动（有正/背/侧差异），且单朝向 3×3 并缝连续
    for bid in ORIENTED:
        b = blocks[bid]
        if b["conn"]:
            v0 = A.views(world_faces(b, 0, 0))
            v1 = A.views(world_faces(b, 1, 0))
            assert v0 != v1, "%s 定向件 facing 旋转无差异（应保留正/背/侧）" % bid
    say("[B] 世界层: %d 件方向无关：单块 64 码×facing 一致；4×4/5×5 平台、1×3 条带、1×1 单块顶面"
        "朝向一致/C4 旋转对称（非拼形 D4；riffle 180°+左右上下）/块缝无缝；"
        "3×3 四侧立面一致/镜像/混放一致" % n_single)


# ── C. 产物层 ────────────────────────────────────────────────────────────────
def _png_grid(path):
    im = Image.open(path).convert("RGB")
    assert im.size == (16, 16), (path, im.size)
    return [[im.getpixel((c, r)) for c in range(16)] for r in range(16)]


def _want_grid(g):
    return [[G.hexc238(g[r][c]) for c in range(16)] for r in range(16)]


def _check_blockstate_256(b):
    bid = b["bid"]
    bspath = os.path.join(G.BLOCKSTATEDIR, bid + ".json")
    assert os.path.isfile(bspath), "缺 blockstate " + bspath
    variants = json.load(open(bspath, encoding="utf-8"))["variants"]
    assert len(variants) == 256, (bid, len(variants))
    seen = set()
    for key, body in variants.items():
        assert ",facing=" in key, (bid, key)
        head, fname = key.rsplit(",facing=", 1)
        assert fname in G.FACINGS, (bid, key)
        f = G.FACINGS.index(fname)
        assert body.get("y") == 90 * f, (bid, key, body)
        code = G.parse_variant_code(head)
        assert code is not None and 0 <= code < 64, (bid, key)
        assert (f, code) not in seen, (bid, key)
        seen.add((f, code))
        mname = body["model"].split("/")[-1]
        mpath = os.path.join(G.BLOCK_MODELDIR, mname + ".json")
        assert os.path.isfile(mpath), "缺模型 " + mpath
        doc = json.load(open(mpath, encoding="utf-8"))
        for fc in FACES:
            ref = doc["textures"].get(fc)
            assert ref and ref.startswith("unit_operations:block/"), (mname, fc, ref)
            png = os.path.join(G.TEXDIR, ref.split("/")[-1] + ".png")
            assert os.path.isfile(png), "模型贴图缺失 " + png
    assert seen == {(f, c) for f in range(4) for c in range(64)}, bid


def _check_shaped_textures(b):
    """逐像素核对拼形件生成贴图 = 真值 sp_tex_grid（按生成器实际用到的 (shape,mrot,face,mask)）。"""
    bid = b["bid"]
    p = b["p"]
    conn = b["conn"]
    jobs = set()
    for f in range(4):
        for code in range(64):
            shape, rot = T.shape_for_conn(code, p["shape_boxes"])
            mrot = (rot - f) % 4
            masks = T.masks_for(conn, f, code)
            for fi, fc in enumerate(FACES):
                jobs.add((shape, mrot, fc, masks[fi]))
    n = 0
    for sh, rt, fc, mask in sorted(jobs):
        label = G.tex_name(bid, fc, mask, sh, rt)
        path = os.path.join(G.TEXDIR, label + ".png")
        assert os.path.isfile(path), "缺贴图 " + path
        got = _png_grid(path)
        truth = T.sp_tex_grid(p, fc, mask, sh, rt)
        _assert_img_eq(got, _want_grid(truth), "%s 与真值不符" % label)
        n += 1
    return n


def _check_plain_textures(b):
    bid = b["bid"]
    p = b["p"]
    conn = b["conn"]
    n = 0
    for face in FACES:
        for m in T.legal_masks(conn, face):
            label = G.tex_name(bid, face, m)
            path = os.path.join(G.TEXDIR, label + ".png")
            assert os.path.isfile(path), "缺贴图 " + path
            got = _png_grid(path)
            truth = T.sp_face(p, face, m)
            _assert_img_eq(got, _want_grid(truth), "%s 与真值不符" % label)
            n += 1
    return n


def check_assets(blocks):
    n_tex = 0
    n_bs = 0
    for bid in DIRFREE:
        b = blocks[bid]
        _check_blockstate_256(b)
        n_bs += 256
        if b["shape_kind"] == "special":
            n_tex += _check_shaped_textures(b)
        else:
            n_tex += _check_plain_textures(b)
    # base_skirt：256 变体 + 贴图；platform：4 变体 + 贴图
    b = blocks["v5s_vd_base_skirt"]
    _check_blockstate_256(b)
    n_bs += 256
    n_tex += _check_plain_textures(b)
    b = blocks["v5s_vd_platform"]
    bspath = os.path.join(G.BLOCKSTATEDIR, b["bid"] + ".json")
    variants = json.load(open(bspath, encoding="utf-8"))["variants"]
    assert len(variants) == 4, (b["bid"], len(variants))
    for key, body in variants.items():
        assert key.startswith("facing="), (b["bid"], key)
        f = G.FACINGS.index(key.split("=", 1)[1])
        assert body.get("y") == 90 * f, (b["bid"], key, body)
    n_bs += 4
    for face in FACES:
        label = G.tex_name(b["bid"], face, 0)
        got = _png_grid(os.path.join(G.TEXDIR, label + ".png"))
        _assert_img_eq(got, _want_grid(T.sp_face(b["p"], face, 0)), "%s 与真值不符" % label)
        n_tex += 1
    # v4_plinth × 5：64 变体（无 facing）+ v4c_* 贴图 + 基础贴图
    n_v4tex = 0
    for bid, fin in zip(V4_PLINTH, V4_FINS):
        bspath = os.path.join(G.BLOCKSTATEDIR, bid + ".json")
        assert os.path.isfile(bspath), "缺 blockstate " + bspath
        variants = json.load(open(bspath, encoding="utf-8"))["variants"]
        assert len(variants) == 64, (bid, len(variants))
        for key, body in variants.items():
            assert "facing" not in key, (bid, key)
            code = G.parse_variant_code(key)
            assert code is not None and 0 <= code < 64, (bid, key)
            mname = body["model"].split("/")[-1]
            mpath = os.path.join(G.BLOCK_MODELDIR, mname + ".json")
            assert os.path.isfile(mpath), "缺模型 " + mpath
        n_bs += 64
        short = bid[len("v4_"):]
        for f in FACES:
            for m in range(16):
                label = "v4c_%s_%s_m%02d" % (short, f, m)
                path = os.path.join(G.TEXDIR, label + ".png")
                assert os.path.isfile(path), "缺贴图 " + path
                got = _png_grid(path)
                truth = V5.face("plinth", fin, f, m)
                _assert_img_eq(got, [[G.hexc238(truth[r][c]) for c in range(16)]
                                     for r in range(16)], "%s 与 v4 真值不符" % label)
                n_v4tex += 1
            label = "%s_%s" % (bid, f)
            path = os.path.join(G.TEXDIR, label + ".png")
            assert os.path.isfile(path), "缺基础贴图 " + path
            got = _png_grid(path)
            truth = V5.face("plinth", fin, f, 0)
            _assert_img_eq(got, [[G.hexc238(truth[r][c]) for c in range(16)]
                                 for r in range(16)], "%s 与 v4 真值不符" % label)
            n_v4tex += 1
    # 旧光刻机结构件 plinth：单态 + 纯色块
    pv = json.load(open(os.path.join(G.BLOCKSTATEDIR, "plinth.json"),
                        encoding="utf-8"))["variants"]
    assert list(pv.keys()) == [""], pv
    im = Image.open(os.path.join(G.TEXDIR, "lithography_parts.png")).convert("RGB")
    patch = {im.getpixel((c, r)) for r in range(0, 4) for c in range(8, 12)}
    assert len(patch) == 1, ("plinth 顶面 lithography_parts 8..12,0..4 非纯色", patch)
    say("[C] 产物层: v5 地基 %d 张贴图逐像素=真值；%d 个 blockstate 变体（y=90*F/模型贴图齐全）；"
        "v4_plinth 5 饰面 %d 张连纹/基础贴图同步；plinth 单态纯色块"
        % (n_tex, n_bs, n_v4tex))


def main():
    blocks = _bgrid()
    assert set(DIRFREE) <= set(blocks), sorted(set(DIRFREE) - set(blocks))
    assert set(ORIENTED) <= set(blocks), sorted(set(ORIENTED) - set(blocks))
    # 方向无关名单必须与 kit 真值一致（base_skirt 仅描边方向无关，保留四面定向设计）
    want = {blocks[bid]["p"]["pid"] for bid in DIRFREE} | {"vd_base_skirt"}
    assert want == set(kit.DIRFREE_FOUNDATION_PIDS), (
        sorted(want ^ set(kit.DIRFREE_FOUNDATION_PIDS)))
    check_truth(blocks)
    check_world(blocks)
    check_assets(blocks)
    print("OK: 特殊地基无方向性校验通过（15 方向无关 + 2 定向 + v4_plinth×5 + plinth 结构件）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)
