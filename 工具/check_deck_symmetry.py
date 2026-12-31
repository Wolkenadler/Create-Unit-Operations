#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_deck_symmetry.py —— v5 地台 dz（deck）合并连纹「无方向性」确定性校验。

背景（2026-12-29）
------------------
用户反馈：多块 dz 拼成一整片地基后图案有方向性。根因：
  · 旧底纹 iron(hi=False) 是对角 2×2 斜条（非 D4 对称），四侧又各画一种图案；
  · facing="4" 会把模型绕 y 旋 90°，于是同一片地基随放置朝向翻转/四侧不同；
  · 旧 V5.border_mask 描边高光上下左右不对称（上 h / 下 d / 左 l / 右 d），
    混放朝向时同一条世界外露边明暗不一致。
修复见 预览/新一系-20261227/_shared/kit.py 的 `_dz_plate` / `_dz_border` / `_t_dz`
与 `face()` 的 deck 分支。本脚本把修复后的口径钉死，可反复运行：

  A. 真值层（kit.raw_faces / kit.face）
     · 顶 / 底 raw 面 D4 不变（90°、180°、水平镜像、垂直镜像）；
     · 四侧 raw 面逐像素相同，且各自水平 / 垂直镜像、180° 不变；
     · 所有 conn 面 raw 面 16|16 精确无缝（col0==col15、row0==row15）；
     · 全部 16 个 mask 的 kit.face 结果通过 V5.audit_grid（无孤立像素/色数/≤238）。
  B. 世界层（照游戏语义：T.masks_for + facing 绕 y 旋转，复用 audit 脚本的视图模拟）
     · 单块：facing 0..3 × 64 个世界连纹 code 的 6 正交视图一致；
     · 3×3 / 4×4 合并顶面：全 facing 0/1/2/3、混放 facing 均逐像素相同；
       合并图 90°/180°/左右/上下镜像对称；内部块缝逐像素无缝；
     · 3×3 单层与 3×3×2 双层四侧立面：北/南/东/西立面相同、左右/上下对称、
       任意 facing 混放相同、水平/竖直块缝逐像素无缝。
  C. 产物层（src/main/resources 下已生成的 v5k_deck* 资源）
     · 5 饰面 × 全部 deck 贴图（405 张）存在、16×16，且逐像素等于真值 kit.face；
     · blockstates/v5k_deck*.json 各 256 变体（facing×64 code），y=90*F，
       引用模型与贴图文件齐全。

用法
----
    python 工具/check_deck_symmetry.py           # 全量校验；失败 exit 1
    python 工具/check_deck_symmetry.py --quiet   # 只打印最终结果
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

import v5_textures as T                      # noqa: E402  （负责挂载预览 _shared/kit.py）
import kit                                   # noqa: E402
import v4_textures_v5 as V5                  # noqa: E402
import gen_v5_blocks_assets as G             # noqa: E402
import audit_v5_facing_symmetry as A         # noqa: E402
from PIL import Image                        # noqa: E402

FACES = ("north", "south", "east", "west", "up", "down")
SIDES = ("north", "south", "east", "west")
DIR_BIT = (
    ((0, 0, -1), 1), ((0, 0, 1), 2), ((1, 0, 0), 4),
    ((-1, 0, 0), 8), ((0, 1, 0), 16), ((0, -1, 0), 32),
)
QUIET = "--quiet" in sys.argv


def say(*args):
    if not QUIET:
        print(*args)


# ── 网格 / 图像工具 ──────────────────────────────────────────────────────────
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


def flat_hex(n):
    return n * 16


def _assert_img_eq(a, b, what):
    if a != b:
        for r in range(len(a)):
            for c in range(len(a[r])):
                if a[r][c] != b[r][c]:
                    raise AssertionError("%s: 首处不同 @(row=%d,col=%d) %r != %r"
                                         % (what, r, c, a[r][c], b[r][c]))
        raise AssertionError("%s: 尺寸不同 %dx%d vs %dx%d"
                             % (what, len(a), len(a[0]), len(b), len(b[0])))


def deck_blocks():
    return [b for b in G.catalog() if b["kind"] == "kit" and b["pid"] == "deck"]


# ── A. 真值层 ────────────────────────────────────────────────────────────────
def check_truth():
    n_audit = 0
    for b in deck_blocks():
        fin = b["fin"]
        raw = kit.raw_faces("deck", fin)
        # 1) 顶 / 底 D4 不变
        for f in ("up", "down"):
            g = raw[f]
            for name, t in (("rot90", rot90(g)), ("rot180", rot180(g)),
                            ("mirh", mirh(g)), ("mirv", mirv(g))):
                _assert_img_eq(t, g, "deck/%s/%s %s 不对称" % (fin, f, name))
        # 2) 四侧逐像素相同，且各自左右/上下/180 对称
        ref = raw["north"]
        for f in SIDES:
            _assert_img_eq(raw[f], ref, "deck/%s 侧 %s 与 north 不同" % (fin, f))
            for name, t in (("mirh", mirh(ref)), ("mirv", mirv(ref)),
                            ("rot180", rot180(ref))):
                _assert_img_eq(t, ref, "deck/%s 侧 %s 不对称" % (fin, name))
        # 3) conn 面 raw 16|16 精确无缝
        for f in ("up",) + SIDES:
            g = raw[f]
            for r in range(16):
                assert g[r][0] == g[r][15], ("deck/%s/%s x 接缝 row=%d" % (fin, f, r),
                                             g[r][0], g[r][15])
            for c in range(16):
                assert g[0][c] == g[15][c], ("deck/%s/%s y 接缝 col=%d" % (fin, f, c),
                                             g[0][c], g[15][c])
        # 4) 全部 mask 通过 audit_grid
        for f in ("up",) + SIDES:
            for m in range(16):
                gm = kit.face("deck", fin, f, m)
                V5.audit_grid("deck/%s/%s_m%02d" % (fin, f, m), gm, "plain")
                n_audit += 1
        # down（非连纹 mask 0）也审一次
        V5.audit_grid("deck/%s/down" % fin, raw["down"], "plain")
        n_audit += 1
    say("[A] 真值层: 5 饰面 顶/底 D4、四侧同面且镜像对称、16|16 无缝、%d 张 masked 面 audit OK"
        % n_audit)


# ── B. 世界层 ────────────────────────────────────────────────────────────────
def _cell_views(cells, b, fac):
    """cells: set of (x,y,z)；b: deck block；fac(x,z)->facing。返回 world 的 6 视图。"""
    out = {}
    for (x, y, z) in cells:
        code = 0
        for (dx, dy, dz), bit in DIR_BIT:
            if (x + dx, y + dy, z + dz) in cells:
                code |= bit
        f = fac(x, z)
        out[(x, y, z)] = A.views(A.rot_faces(A.model_faces(b, f, code), f))
    return out


def _top_mosaic(b, fac, n):
    cells = {(x, 0, z) for x in range(n) for z in range(n)}
    vv = _cell_views(cells, b, fac)
    img = [[None] * (16 * n) for _ in range(16 * n)]
    for z in range(n):
        for x in range(n):
            v = vv[(x, 0, z)]["up"]
            for r in range(16):
                for c in range(16):
                    img[z * 16 + r][x * 16 + c] = v[r][c]
    return img


def _elevation(b, fac, n, d, layers=1):
    cells = {(x, y, z) for x in range(n) for y in range(layers) for z in range(n)}
    vv = _cell_views(cells, b, fac)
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
    """内部块缝：相邻格边界两列/两行逐像素相同。"""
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


FAC_PATTERNS = (
    ("f0", lambda x, z: 0),
    ("f1", lambda x, z: 1),
    ("f2", lambda x, z: 2),
    ("f3", lambda x, z: 3),
    ("mix1", lambda x, z: (x + z) % 4),
    ("mix2", lambda x, z: (2 * x + z + 1) % 4),
    ("mix3", lambda x, z: (3 * x + 2 * z) % 4),
)


def check_world():
    n_single = 0
    for b in deck_blocks():
        fin = b["fin"]
        # 1) 单块 facing×code 六视图一致
        for code in range(64):
            v0 = A.views(A.model_faces(b, 0, code))
            for f in (1, 2, 3):
                vf = A.views(A.rot_faces(A.model_faces(b, f, code), f))
                if vf != v0:
                    raise AssertionError("deck/%s 单块 code=%d facing=%d 世界视图与 facing=0 不同"
                                         % (fin, code, f))
            n_single += 1
        # 2) 合并顶面（3×3 / 4×4）
        for n in (3, 4):
            base = _top_mosaic(b, FAC_PATTERNS[0][1], n)
            for name, fac in FAC_PATTERNS[1:]:
                _assert_img_eq(_top_mosaic(b, fac, n), base,
                               "deck/%s %dx%d 顶面 facing=%s != f0" % (fin, n, n, name))
            for name, t in (("rot90", rot90(base)), ("rot180", rot180(base)),
                            ("mirh", mirh(base)), ("mirv", mirv(base))):
                _assert_img_eq(t, base, "deck/%s %dx%d 顶面 %s 不对称" % (fin, n, n, name))
            _assert_seams(base, n, n, "deck/%s %dx%d 顶面" % (fin, n, n))
        # 3) 四侧立面（单层 3×3 + 双层 3×3×2）
        for layers in (1, 2):
            base = {d: _elevation(b, FAC_PATTERNS[0][1], 3, d, layers) for d in SIDES}
            for d in SIDES:
                _assert_img_eq(base[d], base["north"],
                               "deck/%s 侧立面 %d 层 %s != north" % (fin, layers, d))
                for name, t in (("mirh", mirh(base[d])), ("mirv", mirv(base[d]))):
                    _assert_img_eq(t, base[d],
                                   "deck/%s 侧立面 %d 层 %s %s 不对称"
                                   % (fin, layers, d, name))
                _assert_seams(base[d], 3, layers, "deck/%s 侧立面 %d 层 %s"
                              % (fin, layers, d))
            for name, fac in FAC_PATTERNS[1:]:
                for d in SIDES:
                    _assert_img_eq(_elevation(b, fac, 3, d, layers), base[d],
                                   "deck/%s 侧立面 %d 层 %s facing=%s != f0"
                                   % (fin, layers, d, name))
    say("[B] 世界层: 单块 5饰面×64code×facing1..3 一致；3×3/4×4 顶面与单/双层四侧立面"
        "朝向无关、D4/镜像对称、块缝无缝（%d 组单块）" % n_single)


# ── C. 产物层（src/main/resources） ──────────────────────────────────────────
def _png_grid(path):
    im = Image.open(path).convert("RGB")
    assert im.size == (16, 16), (path, im.size)
    return [[im.getpixel((c, r)) for c in range(16)] for r in range(16)]


def check_assets():
    n_tex = 0
    n_bs = 0
    for b in deck_blocks():
        bid = b["bid"]
        fin = b["fin"]
        conn = b["conn"]
        # 1) 贴图：逐像素 = 真值 kit.face（clamp 238）
        for face in FACES:
            masks = range(16) if conn.get(face) == "xy" else (0,)
            for m in masks:
                label = G.tex_name(bid, face, m)
                path = os.path.join(G.TEXDIR, label + ".png")
                assert os.path.isfile(path), "缺贴图 " + path
                got = _png_grid(path)
                truth = kit.face("deck", fin, face, m)
                want = [[G.hexc238(truth[r][c]) for c in range(16)] for r in range(16)]
                _assert_img_eq(got, want, "%s 与真值不符" % label)
                n_tex += 1
        # 2) blockstate：256 变体（4 facing × 64 code），y=90*F，模型/贴图齐全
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
        n_bs += len(variants)
    say("[C] 产物层: deck 贴图 %d 张逐像素等于真值；5 件 blockstate 共 %d 变体"
        "（y=90*F，模型/贴图齐全）" % (n_tex, n_bs))


def main():
    blocks = deck_blocks()
    assert len(blocks) == 5 and {b["fin"] for b in blocks} == set(kit.FINISHES), \
        [b["bid"] for b in blocks]
    check_truth()
    check_world()
    check_assets()
    print("OK: deck 无方向性校验通过（5 饰面 · 顶/四侧合并 · facing 任意混放一致 · 产物同步）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)
