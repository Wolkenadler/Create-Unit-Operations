#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_machine_conn_symmetry.py —— 机器方块（带 conn 的 v5 方块）连纹合并「无方向性」确定性校验。

背景（2026-12-30）
------------------
deck（dz 地台）与 15 件特殊地基修好方向性后，用户反馈「纹理合并一直有方向性，这个方向性是
机器的那些方块」。范围 = 全部带 conn 的 v5 方块：
  · v5k 通用件 10 个 pid（22 块含饰面）：deck / truss(jl) / foldroof(dg) / vat(rk) / pipe(rg) /
    valve(zf) / rail(hl) / roller(gl) / coil(jr) / busbar(mp)；
  · v5s 专属件 109 件（23 台工艺 + 气体 + 冶金 + 机床 + 奇观 + ...）。
根因：
  · 旧 V5.border_mask 描边四边明暗不对称（上 h / 下 d / 左 l / 右 d），facing 绕 y 旋转后
    同一条世界外露边换朝向就换明暗 → 合并连纹出现亮暗分段/断线；
  · 旧底纹（iron 2×2 斜簇、单侧高光/暗线、手绘非对称局部）不是 D4 对称，也不是 16|16
    周期；facing 旋转 90°/180°/混放后底纹翻转、相邻块接缝错位；
  · conn 语义旋转等价的不同面各画一种（front/back/side 不一致），旋转后同一段连纹外观跳变。
修复（见 预览/新一系-20261227/_shared/kit.py 的 dirfree_conn_raw / conn_* 与
工具/v5_textures.py）：
  · 全部 conn 面统一 dirfree_border：未连接边一律外 1px e + 内 1px l，四边同款；
  · conn 面按 D4 轨道折叠（90°/180°/左右/上下镜像不变、块边两侧等色 ⇒ 16|16 精确无缝）；
    方块 conn 语义对称 ∩ 盒表几何旋转对称内的面轨道统一为同一张 D4 面；
  · 定向件（ORIENTED_CONN_PIDS 与几何/conn 无旋转对称的件）各面各自 D4 折叠，保留正/背/侧
    设计差异；自动拼形台座（shape_boxes）沿用特殊地基口径；折板顶 dg 功能斜面保留台阶
    剖面，底纹换 df_plate、描边走 dirfree_border。

校验层
------
  A. 真值层
     · 通用/普通专属件：每个 conn 面 raw 为 D4 不变（90°/180°/左右/上下镜像）+ x 无缝
       （xy 再要求 y 无缝）；全部合法 mask 过 V5.audit_grid；描边独立核对为方向无关
       e+l 规则（未连接边外圈 e、内圈 l，端点延伸到已连接边）；且 mask 在镜像/180°/90°
       下的输出 == 变换后的对应 mask 输出（描边左右/上下/旋转对称）；
     · 自动拼形专属件（shape_boxes）：沿用特殊地基口径 —— 四侧同图且左右镜像对称 + x
       无缝（xy 侧再加 y 无缝）、底面 D4、single 顶面 D4、全 mask audit + 描边核对；
     · 折板顶 dg：5 形状盒表不变；straight 顶面 4 行折板带左右对称 + x 无缝、北/南面
       左右对称 + x 无缝；东/西功能台阶剖面按 kit.dg_level + df_plate 重建一致；全部形状
       的 6 面按 dg_level/df_plate 口径重建核对 + 全 mask audit + 描边核对。
  B. 世界层（照生成器口径：masks_for + 模型盒表 + blockstate y=90*facing，六正交视图）
     · 能旋转等价（conn 语义对称 ∩ 几何旋转对称）的方块：单块 64 码 × 各等价朝向六视图
       逐像素一致；3×1 / 1×3 链（facing 混放）逐像素一致、块缝无缝、沿链镜像对称（几何
       允许时）；2×2 顶面（facing 混放）一致、块缝无缝、4 向对称块 90°/180° 对称、2 向块
       180° 对称；转角 L 形（facing 混放）一致；
     · 定向件（facing 有功能差异）：单朝向 3×1 / 1×3 链块缝无缝（列在 ORIENTED_LIST）；
     · 自动拼形件：单块 64 码 × 朝向一致；4×4/5×5 顶面拼合 facing 混放一致、块缝无缝、
       90°/180° 对称；1×3 条带一致无逢；3×3 四侧立面相同/左右镜像/混放一致/块缝无缝；
     · 折板顶 dg：straight 3×1 沿脊线（X）块缝无缝、顶面左右对称；L 形转角布局按
       kit.dg_shape 分配形状后旋转 90° 顶视图与 rot90 原图逐像素一致（形状/纹理随朝向
       一致旋转）。
  C. 产物层（src/main/resources 下已生成的 v5k_/v5s_ 资源）
     · 全部 conn 方块（含 dg 5 形状、拼形件形状/旋转）实际生成的全部贴图存在、16×16、
       逐像素等于真值（clamp 238）。

审查对照图：运行后在 预览/_机器连纹审查/ 输出修复前/后对照（contact 总表 + 代表件拼块）。

用法
----
    python 工具/check_machine_conn_symmetry.py           # 全量校验 + 生成对照图；失败 exit 1
    python 工具/check_machine_conn_symmetry.py --quiet   # 只打印最终结果
    python 工具/check_machine_conn_symmetry.py --no-previews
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
from PIL import Image, ImageDraw             # noqa: E402

FACES = ("north", "south", "east", "west", "up", "down")
SIDES = ("north", "south", "east", "west")
DIR_BIT = (
    ((0, 0, -1), 1), ((0, 0, 1), 2), ((1, 0, 0), 4),
    ((-1, 0, 0), 8), ((0, 1, 0), 16), ((0, -1, 0), 32),
)
QUIET = "--quiet" in sys.argv
NO_PREVIEWS = "--no-previews" in sys.argv
PREVIEW_DIR = os.path.join(ROOT, "预览", "_机器连纹审查")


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


def is_d4(g):
    return all(canon(t(g)) == canon(g) for t in (rot90, rot180, mirh, mirv))


def seam_x(g):
    return all(g[r][0] == g[r][15] for r in range(16))


def seam_y(g):
    return all(g[0][c] == g[15][c] for c in range(16))


def swap_tb(m):
    return ((m & 1) << 1) | ((m & 2) >> 1) | (m & 12)


def swap_lr(m):
    return (m & 3) | ((m & 4) << 1) | ((m & 8) >> 1)


def _assert_img_eq(a, b, what):
    if a != b:
        for r in range(min(len(a), len(b))):
            for c in range(min(len(a[r]), len(b[r]))):
                if a[r][c] != b[r][c]:
                    raise AssertionError("%s: 首处不同 @(row=%d,col=%d) %r != %r"
                                         % (what, r, c, a[r][c], b[r][c]))
        raise AssertionError("%s: 尺寸不同 %dx%d vs %dx%d"
                             % (what, len(a), len(a[0]), len(b), len(b[0])))


def _assert_views_eq(a, b, what):
    for d in FACES:
        if a[d] != b[d]:
            ga, gb = a[d], b[d]
            for r in range(16):
                for c in range(16):
                    if ga[r][c] != gb[r][c]:
                        raise AssertionError("%s: 视图 %s @(%d,%d) %r != %r"
                                             % (what, d, r, c, ga[r][c], gb[r][c]))
            raise AssertionError("%s: 视图 %s 不同" % (what, d))


# ── 方块分类 / 真值访问 ──────────────────────────────────────────────────────
def conn_blocks():
    return [b for b in G.catalog() if b["conn"]]


def is_dg(b):
    return b["kind"] == "kit" and b["pid"] == "foldroof"


def is_shaped(b):
    return b["kind"] == "special" and bool(b["p"].get("shape_boxes"))


def shapes_of(b):
    if is_dg(b):
        return tuple(kit.DG_SHAPES)
    if is_shaped(b):
        return tuple(s for s in T.SP_SHAPES if s in b["p"]["shape_boxes"])
    return ("straight",)


def raw_faces(b, sh):
    if b["kind"] == "kit":
        return kit.raw_faces(b["pid"], b["fin"], sh)
    return T.sp_raw_faces(b["p"], sh)


def border_pal(b):
    if b["kind"] == "kit":
        return kit._frame_border_tm(b["pid"], b["fin"])
    return kit.ramp_tm(b["p"].get("border_pal", "steel"))


def face_grid(b, sh, face, mask, rot=0):
    if b["kind"] == "kit":
        return T.kit_face(b["pid"], b["fin"], face, mask, sh)
    if b["shape_kind"] == "special":
        return T.sp_tex_grid(b["p"], face, mask, sh, rot)
    return T.sp_face(b["p"], face, mask)


def legal_masks(b, face):
    if face not in b["conn"]:
        return (0,)
    return tuple(range(16)) if b["conn"][face] == "xy" else (0, 4, 8, 12)


# ── 方向无关描边独立核对 ─────────────────────────────────────────────────────
def _check_border(gm, tm, mask, what):
    """核对未连接边的描边严格为方向无关规则：外 1px e + 内 1px l（四边同款）。"""
    top, bot = bool(mask & 1), bool(mask & 2)
    lef, rig = bool(mask & 4), bool(mask & 8)
    xs0, xs1 = (0 if lef else 1), (15 if rig else 14)
    if not top:
        for x in range(16):
            assert gm[0][x] == tm["e"], (what, "top e", x, gm[0][x])
        for x in range(xs0, xs1 + 1):
            assert gm[1][x] == tm["l"], (what, "top l", x, gm[1][x])
    if not bot:
        for x in range(16):
            assert gm[15][x] == tm["e"], (what, "bot e", x, gm[15][x])
        for x in range(xs0, xs1 + 1):
            assert gm[14][x] == tm["l"], (what, "bot l", x, gm[14][x])
    if not lef:
        for y in range(16):
            assert gm[y][0] == tm["e"], (what, "left e", y, gm[y][0])
        for y in range(0 if top else 1, 16 if bot else 15):
            assert gm[y][1] == tm["l"], (what, "left l", y, gm[y][1])
    if not rig:
        for y in range(16):
            assert gm[y][15] == tm["e"], (what, "right e", y, gm[y][15])
        for y in range(0 if top else 1, 16 if bot else 15):
            assert gm[y][14] == tm["l"], (what, "right l", y, gm[y][14])


def _check_mask_equiv(b, sh, face, what):
    """描边/底纹在平移/镜像/旋转下的输出 == 变换后对应 mask 的输出（方向无关）。"""
    legal = set(legal_masks(b, face))
    for m in legal:
        g = face_grid(b, sh, face, m, 0)
        for nm, t, tm_ in (("mirh", mirh, swap_lr), ("mirv", mirv, swap_tb),
                           ("rot180", rot180, lambda x: swap_tb(swap_lr(x))),
                           ("rot90", rot90, None)):
            if nm == "rot90":
                # 输出 rot90 后：原 top(bit1)->right(bit8)，bottom(2)->left(4)，
                # left(4)->top(1)，right(8)->bottom(2)
                def tm_(x):
                    return (((x & 1) << 3) | ((x & 2) << 1) |
                            ((x & 4) >> 2) | ((x & 8) >> 2))
            m2 = tm_(m)
            if m2 not in legal:
                continue
            g2 = face_grid(b, sh, face, m2, 0)
            _assert_img_eq(t(g), g2, "%s %s mask=%d %s->%d" % (what, face, m, nm, m2))


# ── A. 真值层 ────────────────────────────────────────────────────────────────
def _check_dg_truth(b):
    fin = b["fin"]
    assert set(kit.DG_SHAPE_BOXES) == set(kit.DG_SHAPES)
    assert kit.DG_SHAPE_BOXES["straight"] == kit.PART["foldroof"]["boxes"]
    assert kit.validate_geometry() == []
    tm = kit.ramp_tm(fin)
    n_audit = 0

    def straight_recon():
        out = {}
        g = kit.G("m")
        for r in range(16):
            kit.F(g, 0, 15, r, r, ["h", "l", "m", "d"][r % 4])
        out["up"] = kit._hx(g, tm)
        g = kit.df_plate("k", "l", "m")
        kit.F(g, 0, 15, 13, 13, "h"); kit.F(g, 0, 15, 14, 14, "l")
        kit.F(g, 0, 15, 15, 15, "m")
        kit.B2(g, (2, 3), (4, 5), "B"); kit.B2(g, (12, 13), (4, 5), "B")
        out["north"] = kit._hx(g, tm)
        g = kit.df_plate("k", "l", "m")
        kit.F(g, 0, 15, 7, 7, "h"); kit.F(g, 0, 15, 8, 8, "l")
        kit.F(g, 0, 15, 13, 13, "m")
        kit.B2(g, (2, 3), (10, 11), "B"); kit.B2(g, (12, 13), (10, 11), "B")
        out["south"] = kit._hx(g, tm)
        for kind, steps in (("east", ((0, 3, 7), (4, 7, 9), (8, 11, 11), (12, 15, 13))),
                            ("west", ((0, 3, 13), (4, 7, 11), (8, 11, 9), (12, 15, 7)))):
            g = kit.df_plate("k", "l", "m")
            for i, (c0, c1, rtop) in enumerate(steps):
                kit.F(g, c0, c1, rtop, rtop, "h")
                kit.F(g, c0, c1, rtop + 1, rtop + 1, "l")
                kit.F(g, c0, c1, rtop + 2, min(rtop + 3, 15), "m")
                if i % 2 == (0 if kind == "east" else 1):
                    kit.B2(g, (c0 + 1, c1 - 1), (rtop + 1, rtop + 2), "B")
            out[kind] = kit._hx(g, tm)
        out["down"] = kit._hx(kit.df_plate("k", "d", "m"), kit.dark_tm())
        return out

    for sh in kit.DG_SHAPES:
        raw = raw_faces(b, sh)
        if sh == "straight":
            rec = straight_recon()
            for face in FACES:
                _assert_img_eq(raw[face], rec[face],
                               "foldroof/%s[straight] %s 重建" % (fin, face))
            upg = raw["up"]
            _assert_img_eq(mirh(upg), upg, "foldroof/%s straight up mirh" % fin)
            assert seam_x(upg), "foldroof/%s straight up x 接缝" % fin
            for x in range(16):
                assert len({upg[x][c] for c in range(16)}) == 1, (
                    "foldroof/%s straight up row %d 折板带不整" % (fin, x))
            for face in ("north", "south"):
                _assert_img_eq(mirh(raw[face]), raw[face],
                               "foldroof/%s straight %s mirh" % (fin, face))
                assert seam_x(raw[face]), "foldroof/%s straight %s x 接缝" % (fin, face)
            for face in ("up", "north", "south", "east", "west"):
                for m in legal_masks(b, face):
                    gm = face_grid(b, sh, face, m)
                    V5.audit_grid("foldroof/%s[%s]/%s_m%02d" % (fin, sh, face, m), gm, "plain")
                    _check_border(gm, tm, m, "foldroof/%s[%s]/%s_m%02d" % (fin, sh, face, m))
                    n_audit += 1
            continue
        # 6 面逐面按 dg_level + df_plate 口径重建核对（底纹 D4、台阶棱线功能朝向保留）
        g = kit.df_plate("k", "l", "m")
        for z in range(16):
            for x in range(16):
                lv = kit.dg_level(sh, x, z)
                if ((z > 0 and kit.dg_level(sh, x, z - 1) < lv) or
                        (x > 0 and kit.dg_level(sh, x - 1, z) < lv)):
                    g[z][x] = "h"
                elif ((z < 15 and kit.dg_level(sh, x, z + 1) > lv) or
                      (x < 15 and kit.dg_level(sh, x + 1, z) > lv)):
                    g[z][x] = "m"
        _assert_img_eq(raw["up"], kit._hx(g, tm), "foldroof/%s[%s] up 重建" % (fin, sh))

        def side(face):
            if face == "north":
                lvs = [kit.dg_level(sh, c, 0) for c in range(16)]
            elif face == "south":
                lvs = [kit.dg_level(sh, 15 - c, 15) for c in range(16)]
            elif face == "west":
                lvs = [kit.dg_level(sh, 0, c) for c in range(16)]
            else:
                lvs = [kit.dg_level(sh, 15, 15 - c) for c in range(16)]
            gs = kit.df_plate("k", "l", "m")
            for c in range(16):
                rtop = 16 - (3 + 2 * lvs[c])
                gs[rtop][c] = "h"
                if rtop + 1 < 16:
                    gs[rtop + 1][c] = "l"
                if rtop + 2 < 16:
                    gs[rtop + 2][c] = "m"
            for bi in kit._DG_SIDE_RIVET[face]:
                c0 = 4 * bi
                hh = 3 + 2 * lvs[c0]
                rtop = 16 - hh
                if hh >= 5 and rtop + 4 < 16:
                    kit.F(gs, c0 + 1, c0 + 2, rtop + 3, rtop + 4, "B")
            return kit._hx(gs, tm)

        for face in SIDES:
            _assert_img_eq(raw[face], side(face), "foldroof/%s[%s] %s 重建" % (fin, sh, face))
        _assert_img_eq(raw["down"], kit._hx(kit.df_plate("k", "d", "m"), kit.dark_tm()),
                       "foldroof/%s[%s] down" % (fin, sh))
        # 全部 conn 面 mask：audit + 描边方向无关
        for face in ("up", "north", "south", "east", "west"):
            for m in legal_masks(b, face):
                gm = face_grid(b, sh, face, m)
                V5.audit_grid("foldroof/%s[%s]/%s_m%02d" % (fin, sh, face, m), gm, "plain")
                _check_border(gm, tm, m, "foldroof/%s[%s]/%s_m%02d" % (fin, sh, face, m))
                n_audit += 1
    return n_audit


def _check_shaped_truth_face(b, sh):
    """自动拼形台座：四侧同图+左右镜像+x 无缝（xy 侧再加 y 无缝）；底 D4；single 顶 D4。"""
    raw = raw_faces(b, sh)
    ref = raw["north"]
    for f in SIDES:
        _assert_img_eq(raw[f], ref, "%s[%s] 侧 %s != north" % (b["bid"], sh, f))
    _assert_img_eq(mirh(ref), ref, "%s[%s] 侧面左右镜像不对称" % (b["bid"], sh))
    assert seam_x(ref), "%s[%s] 侧面 x 接缝" % (b["bid"], sh)
    if b["conn"].get("north") == "xy":
        assert seam_y(ref), "%s[%s] 侧面 y 接缝" % (b["bid"], sh)
    if sh == "single" and b["conn"].get("up"):
        _assert_img_eq(rot90(raw["up"]), raw["up"], "%s[%s] 顶面 rot90" % (b["bid"], sh))
    if b["conn"].get("down"):
        _assert_img_eq(rot90(raw["down"]), raw["down"], "%s[%s] 底面 rot90" % (b["bid"], sh))


def check_truth():
    n_audit = 0
    n_generic = 0
    n_shaped = 0
    n_dg = 0
    for b in conn_blocks():
        bid = b["bid"]
        if is_dg(b):
            n_audit += _check_dg_truth(b)
            n_dg += 1
            continue
        tm = border_pal(b)
        if is_shaped(b):
            n_shaped += 1
            for sh in shapes_of(b):
                _check_shaped_truth_face(b, sh)
                raw = raw_faces(b, sh)
                for face in FACES:
                    if face not in b["conn"]:
                        continue
                    for m in legal_masks(b, face):
                        gm = face_grid(b, sh, face, m, 0)
                        V5.audit_grid("%s[%s]/%s_m%02d" % (bid, sh, face, m), gm, "plain")
                        _check_border(gm, tm, m, "%s[%s]/%s_m%02d" % (bid, sh, face, m))
                        n_audit += 1
                # 侧面/顶面 mask 等价
                for face in ("north", "south", "east", "west", "up", "down"):
                    if face not in b["conn"]:
                        continue
                    g0 = face_grid(b, sh, face, 0, 0)
                    for m in legal_masks(b, face):
                        gm = face_grid(b, sh, face, m, 0)
                        if face in SIDES:
                            _assert_img_eq(mirh(gm), face_grid(b, sh, face, swap_lr(m), 0),
                                           "%s[%s] %s 描边 mirh 对称" % (bid, sh, face))
                        elif is_d4(raw[face]):
                            _assert_img_eq(rot180(gm), face_grid(b, sh, face, swap_tb(swap_lr(m)), 0),
                                           "%s[%s] %s 描边 rot180 对称" % (bid, sh, face))
            continue
        n_generic += 1
        sh = "straight"
        raw = raw_faces(b, sh)
        for face in FACES:
            if face not in b["conn"]:
                continue
            g = raw[face]
            # 底纹镜像/旋转对称 + 16|16 无缝
            assert is_d4(g), "%s/%s raw 非 D4 对称" % (bid, face)
            assert seam_x(g), "%s/%s x 接缝" % (bid, face)
            if b["conn"][face] == "xy":
                assert seam_y(g), "%s/%s y 接缝" % (bid, face)
            for m in legal_masks(b, face):
                gm = face_grid(b, sh, face, m, 0)
                V5.audit_grid("%s/%s_m%02d" % (bid, face, m), gm, "plain")
                _check_border(gm, tm, m, "%s/%s_m%02d" % (bid, face, m))
                n_audit += 1
            _check_mask_equiv(b, sh, face, bid)
    say("[A] 真值层: %d conn 块（通用/普通 %d + 拼形 %d + dg %d）：conn 面 D4/镜像对称、"
        "16|16 无缝、描边 e+l 方向无关、%d 张 masked 面 audit OK"
        % (n_generic + n_shaped + n_dg, n_generic, n_shaped, n_dg, n_audit))


# ── B. 世界层 ────────────────────────────────────────────────────────────────
def world_faces(b, f, code, shape="straight"):
    p = b["p"]
    conn = b["conn"]
    masks = T.masks_for(conn, f, code)
    if b["shape_kind"] == "dg":
        boxes = kit.part_boxes("foldroof", shape)
        faces = A.build_faces(boxes, lambda face: T.kit_face(
            "foldroof", b["fin"], face, masks[FACES.index(face)], shape))
        return A.rot_faces(faces, f) if f else faces
    if b["shape_kind"] == "special":
        sh, rot = T.shape_for_conn(code, p.get("shape_boxes"))
        mrot = (rot - f) % 4 if b["facing"] else rot
        boxes = T.sp_shape_boxes(p, sh, mrot)
        faces = A.build_faces(boxes, lambda face: T.sp_tex_grid(
            p, face, masks[FACES.index(face)], sh, mrot))
        return A.rot_faces(faces, f) if b["facing"] else faces
    if b["kind"] == "kit":
        boxes = p["boxes"]
        faces = A.build_faces(boxes, lambda face: T.kit_face(
            b["pid"], b["fin"], face, masks[FACES.index(face)], "straight"))
        return A.rot_faces(faces, f) if f else faces
    boxes = p["boxes"]
    faces = A.build_faces(boxes, lambda face: T.sp_face(
        p, face, masks[FACES.index(face)]))
    return A.rot_faces(faces, f) if f else faces


def box_mirror_sym(boxes):
    bs = sorted(tuple(x) for x in boxes)
    mx = sorted((16 - b[3], b[1], b[2], 16 - b[0], b[4], b[5]) for b in bs)
    mz = sorted((b[0], b[1], 16 - b[5], b[3], b[4], 16 - b[2]) for b in bs)
    return mx == bs, mz == bs


def use_groups(b):
    """返回等价朝向组列表：G0=[0,...]；若 conn 含 180° 对称但几何不含 90°，G1=[1,3]。"""
    pid = b["p"].get("pid")
    if pid in kit.ORIENTED_CONN_PIDS:
        return [[0]]
    Kc = kit.conn_sym_facings(b["conn"])
    if b["shape_kind"] == "special":
        Ks = Kc
    else:
        gk = kit.box_geo_sym(b["p"]["boxes"])
        Ks = [k for k in Kc if k in gk]
    groups = [[0] + [k for k in Ks if k]]
    if 2 in Kc and 1 not in Ks:
        if b["shape_kind"] == "special" or 2 in kit.box_geo_sym(b["p"]["boxes"]):
            groups.append([1, 3])
    return groups


def scene(b, cells, fac, shape="straight"):
    out = {}
    for (x, y, z) in cells:
        code = 0
        for (dx, dy, dz), bit in DIR_BIT:
            if (x + dx, y + dy, z + dz) in cells:
                code |= bit
        out[(x, y, z)] = A.views(world_faces(b, fac(x, y, z), code, shape))
    return out


def _chain_views(b, axis, fac, n=3, shape="straight"):
    cells = {(i, 0, 0) if axis == "x" else (0, 0, i) for i in range(n)}
    vv = scene(b, cells, fac, shape)
    imgs = {}
    if axis == "x":
        for d in ("north", "south", "up", "down"):
            img = [[None] * (16 * n) for _ in range(16)]
            for i in range(n):
                v = vv[(i, 0, 0)][d]
                for r in range(16):
                    for c in range(16):
                        img[r][i * 16 + c] = v[r][c]
            imgs[d] = ("h", img)
    else:
        for d in ("east", "west"):
            img = [[None] * (16 * n) for _ in range(16)]
            for i in range(n):
                v = vv[(0, 0, i)][d]
                for r in range(16):
                    for c in range(16):
                        img[r][i * 16 + c] = v[r][c]
            imgs[d] = ("h", img)
        for d in ("up", "down"):
            img = [[None] * 16 for _ in range(16 * n)]
            for i in range(n):
                v = vv[(0, 0, i)][d]
                for r in range(16):
                    for c in range(16):
                        img[i * 16 + r][c] = v[r][c]
            imgs[d] = ("v", img)
    return vv, imgs


def _seams_h(img, ncols, what):
    for bx in range(1, ncols):
        col = bx * 16
        for r in range(len(img)):
            a, bb = img[r][col - 1], img[r][col]
            if a is not None and bb is not None and a != bb:
                raise AssertionError("%s: 竖缝 col=%d row=%d %r != %r"
                                     % (what, col, r, a, bb))


def _seams_v(img, nrows, what):
    for by in range(1, nrows):
        row = by * 16
        for c in range(len(img[0])):
            a, bb = img[row - 1][c], img[row][c]
            if a is not None and bb is not None and a != bb:
                raise AssertionError("%s: 横缝 row=%d col=%d %r != %r"
                                     % (what, row, c, a, bb))


def _check_non_shaped_world(b):
    bid = b["bid"]
    groups = use_groups(b)
    if b["shape_kind"] == "special":
        sym_ok = (False, False)
    else:
        sym_ok = box_mirror_sym(b["p"]["boxes"])
    n_single = 0
    for group in groups:
        g0 = group[0]
        # 1) 单块：64 世界连纹码下各等价朝向六视图一致
        for code in range(64):
            v0 = A.views(world_faces(b, g0, code))
            for k in group:
                if k == g0:
                    continue
                _assert_views_eq(A.views(world_faces(b, k, code)), v0,
                                 "%s code=%d facing=%d != %d" % (bid, code, k, g0))
            n_single += 1
        # 2) 3×1 链（沿组主轴）
        axis = "x" if g0 == 0 else "z"
        pats = [lambda x, y, z: g0]
        if len(group) > 1:
            for k in group[1:]:
                pats.append(lambda x, y, z, k=k: k)
            pats.append(lambda x, y, z, g=group: g[(x + z) % len(g)])
            pats.append(lambda x, y, z, g=group: g[(2 * x + z + 1) % len(g)])
        base_vv, base_imgs = _chain_views(b, axis, pats[0])
        for p in pats[1:]:
            vv, _ = _chain_views(b, axis, p)
            for cell in vv:
                _assert_views_eq(vv[cell], base_vv[cell],
                                 "%s 3x1 axis=%s facing mix" % (bid, axis))
        for d, (ori, img0) in base_imgs.items():
            if ori == "h":
                _seams_h(img0, 3, "%s 3x1 %s %s" % (bid, axis, d))
                m = mirh(img0)
            else:
                _seams_v(img0, 3, "%s 3x1 %s %s" % (bid, axis, d))
                m = mirv(img0)
            if ori == "h" and axis == "x" and sym_ok[0]:
                _assert_img_eq(m, img0, "%s 3x1 %s %s 镜像对称" % (bid, axis, d))
            if ori == "h" and axis == "z" and sym_ok[1]:
                _assert_img_eq(m, img0, "%s 3x1 %s %s 镜像对称" % (bid, axis, d))
            if ori == "v" and sym_ok[1]:
                _assert_img_eq(m, img0, "%s 3x1 %s %s 镜像对称" % (bid, axis, d))
        # 3) 2×2 顶面（facing 混放）+ 缝 + 旋转对称
        cells2 = {(x, 0, z) for x in range(2) for z in range(2)}
        pats2 = [lambda x, y, z: g0]
        if len(group) > 1:
            pats2.append(lambda x, y, z, g=group: g[(x + z) % len(g)])
            pats2.append(lambda x, y, z, g=group: g[(2 * x + z + 1) % len(g)])
        vv0 = scene(b, cells2, pats2[0])
        img = [[None] * 32 for _ in range(32)]
        for z in range(2):
            for x in range(2):
                v = vv0[(x, 0, z)]["up"]
                for r in range(16):
                    for c in range(16):
                        img[z * 16 + r][x * 16 + c] = v[r][c]
        for p in pats2[1:]:
            vv = scene(b, cells2, p)
            for cell in vv:
                _assert_views_eq(vv[cell], vv0[cell],
                                 "%s 2x2 facing mix" % bid)
        _seams_h(img, 2, "%s 2x2 顶面" % bid)
        _seams_v(img, 2, "%s 2x2 顶面" % bid)
        if len(group) >= 4:
            _assert_img_eq(rot90(img), img, "%s 2x2 顶面 rot90 对称" % bid)
        elif len(group) >= 2:
            _assert_img_eq(rot180(img), img, "%s 2x2 顶面 rot180 对称" % bid)
        # 4) 转角 L 形（facing 混放）
        cellsL = {(0, 0, 0), (1, 0, 0), (0, 0, 1)}
        vv0 = scene(b, cellsL, pats2[0])
        for p in pats2[1:]:
            vv = scene(b, cellsL, p)
            for cell in vv:
                _assert_views_eq(vv[cell], vv0[cell], "%s L 转角 facing mix" % bid)
    return n_single


def _top_mosaic(b, cells, fac, shape="straight"):
    xs = [x for x, _, _ in cells]
    zs = [z for _, _, z in cells]
    x0, z0 = min(xs), min(zs)
    n = max(xs) - x0 + 1
    m = max(zs) - z0 + 1
    vv = scene(b, cells, fac, shape)
    img = [[None] * (16 * n) for _ in range(16 * m)]
    for (x, y, z) in cells:
        v = vv[(x, y, z)]["up"]
        for r in range(16):
            for c in range(16):
                img[(z - z0) * 16 + r][(x - x0) * 16 + c] = v[r][c]
    return img, n, m, vv


def _elevation(b, n, d, fac, layers=1, shape="straight"):
    cells = {(x, y, z) for x in range(n) for y in range(layers) for z in range(n)}
    vv = scene(b, cells, fac, shape)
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


FAC_PATTERNS = (
    ("f0", lambda x, y, z: 0),
    ("f1", lambda x, y, z: 1),
    ("f2", lambda x, y, z: 2),
    ("f3", lambda x, y, z: 3),
    ("mix1", lambda x, y, z: (x + z) % 4),
    ("mix2", lambda x, y, z: (2 * x + z + 1) % 4),
    ("mix3", lambda x, y, z: (3 * x + 2 * z) % 4),
)


def _check_shaped_world(b):
    """自动拼形件：沿用特殊地基拼合口径（形状由 conn 推导 + shape_rot）。"""
    bid = b["bid"]
    n_single = 0
    for code in range(64):
        v0 = A.views(world_faces(b, 0, code))
        for f in (1, 2, 3):
            _assert_views_eq(A.views(world_faces(b, f, code)), v0,
                             "%s code=%d facing=%d != 0" % (bid, code, f))
        n_single += 1
    base_pat = FAC_PATTERNS[0][1]
    for n in (4, 5):
        cells = {(x, 0, z) for x in range(n) for z in range(n)}
        base, nc, nr, _ = _top_mosaic(b, cells, base_pat)
        _seams_h(base, nc, "%s %dx%d 顶面" % (bid, n, n))
        _seams_v(base, nr, "%s %dx%d 顶面" % (bid, n, n))
        for name, fac in FAC_PATTERNS[1:]:
            img, _, _, _ = _top_mosaic(b, cells, fac)
            _assert_img_eq(img, base, "%s %dx%d facing=%s != f0" % (bid, n, n, name))
        _assert_img_eq(rot90(base), base, "%s %dx%d 顶面 rot90" % (bid, n, n))
        _assert_img_eq(rot180(base), base, "%s %dx%d 顶面 rot180" % (bid, n, n))
    strip = {(x, 0, 0) for x in range(3)}
    base, nc, nr, _ = _top_mosaic(b, strip, base_pat)
    _seams_h(base, nc, "%s 1x3 条带" % bid)
    for name, fac in FAC_PATTERNS[1:]:
        img, _, _, _ = _top_mosaic(b, strip, fac)
        _assert_img_eq(img, base, "%s 1x3 facing=%s != f0" % (bid, name))
    one = {(0, 0, 0)}
    base, _, _, _ = _top_mosaic(b, one, base_pat)
    # 3×3 单层四侧立面
    base_e = {d: _elevation(b, 3, d, base_pat) for d in SIDES}
    for d in SIDES:
        _assert_img_eq(base_e[d], base_e["north"], "%s 立面 %s != north" % (bid, d))
        _assert_img_eq(mirh(base_e[d]), base_e[d], "%s 立面 %s mirh" % (bid, d))
        _seams_h(base_e[d], 3, "%s 立面 %s" % (bid, d))
    for name, fac in FAC_PATTERNS[1:]:
        for d in SIDES:
            _assert_img_eq(_elevation(b, 3, d, fac), base_e[d],
                           "%s 立面 %s facing=%s != f0" % (bid, d, name))
    return n_single


def _check_dg_world(b):
    bid = b["bid"]
    # straight 沿脊线 X 的 3×1：块缝无缝、顶面左右镜像对称
    cells = {(i, 0, 0) for i in range(3)}
    vv = scene(b, cells, lambda x, y, z: 0, "straight")
    for d in ("north", "south", "up", "down"):
        img = [[None] * 48 for _ in range(16)]
        for i in range(3):
            v = vv[(i, 0, 0)][d]
            for r in range(16):
                for c in range(16):
                    img[r][i * 16 + c] = v[r][c]
        _seams_h(img, 3, "foldroof/%s 3x1 %s" % (bid, d))
        if d in ("up", "north", "south"):
            _assert_img_eq(mirh(img), img, "foldroof/%s 3x1 %s mirh" % (bid, d))
    # L 形转角布局：形状按 kit.dg_shape 分配，旋转 90° 顶视图 == rot90 原图
    def scene_corner(cf):
        shapes = {}
        for (x, z), f in cf.items():
            nb = {}
            for di, (dx, dz) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                if (x + dx, z + dz) in cf:
                    nb[di] = cf[(x + dx, z + dz)]
            shapes[(x, z)] = kit.dg_shape(f, nb)
        out = {}
        for (x, z), f in cf.items():
            code = 0
            for (dx, dz), bit in (((0, -1), 1), ((0, 1), 2), ((1, 0), 4), ((-1, 0), 8)):
                if (x + dx, z + dz) in cf:
                    code |= bit
            out[(x, z)] = A.views(world_faces(b, f, code, shapes[(x, z)]))
        return out

    def top_img(s):
        img = [[None] * 32 for _ in range(32)]
        for (x, z), v in s.items():
            up = v["up"]
            for r in range(16):
                for c in range(16):
                    img[z * 16 + r][x * 16 + c] = up[r][c]
        return img

    cf = {(0, 0): 0, (1, 0): 0, (0, 1): 3}
    img0 = top_img(scene_corner(cf))
    cf1 = {(1 - z, x): (f + 1) % 4 for (x, z), f in cf.items()}
    img1 = top_img(scene_corner(cf1))
    _assert_img_eq(img1, rot90(img0), "foldroof/%s 转角布局旋转 90°" % bid)
    # 2×2 满铺（混合朝向）顶面无空洞
    cf2 = {(0, 0): 0, (1, 0): 0, (0, 1): 3, (1, 1): 3}
    img2 = top_img(scene_corner(cf2))
    holes = sum(1 for row in img2 for c in row if c is None)
    assert holes == 0, "foldroof/%s 2x2 顶面有 %d 空洞" % (bid, holes)
    return 1


def check_world():
    n_single = 0
    n_oriented = []
    n_shaped = 0
    n_dg = 0
    for b in conn_blocks():
        bid = b["bid"]
        if is_dg(b):
            n_dg += _check_dg_world(b)
            continue
        if is_shaped(b):
            n_single += _check_shaped_world(b)
            n_shaped += 1
            continue
        groups = use_groups(b)
        if all(len(g) == 1 for g in groups):
            n_oriented.append(bid)
        n_single += _check_non_shaped_world(b)
    say("[B] 世界层: %d conn 块：3×1/1×3/2×2/转角 facing 混放一致与无缝（%d 组单块码校验）；"
        "拼形 %d；dg %d；定向件 %d（保留正/背/侧，单朝向链无缝）"
        % (len(conn_blocks()), n_single, n_shaped, n_dg, len(n_oriented)))
    if not QUIET and n_oriented:
        say("    定向件（facing 有意义，仅折叠各自 conn 面，不做朝向混放等价）: %s"
            % ", ".join(n_oriented))


# ── C. 产物层 ────────────────────────────────────────────────────────────────
def _png_grid(path):
    im = Image.open(path).convert("RGB")
    assert im.size == (16, 16), (path, im.size)
    return [[im.getpixel((c, r)) for c in range(16)] for r in range(16)]


def _want_grid(g):
    return [[G.hexc238(g[r][c]) for c in range(16)] for r in range(16)]


def _asset_jobs(b):
    """该 conn 块生成器实际产出的贴图 jobs: [(label, grid)]。"""
    bid = b["bid"]
    conn = b["conn"]
    out = []
    if b["shape_kind"] == "special":
        p = b["p"]
        jobs = set()
        for f in range(4):
            for code in range(64):
                shape, rot = T.shape_for_conn(code, p["shape_boxes"])
                mrot = (rot - f) % 4 if b["facing"] else rot
                masks = T.masks_for(conn, f, code)
                for fi, fc in enumerate(FACES):
                    jobs.add((shape, mrot, fc, masks[fi]))
        for sh, rt, fc, mask in sorted(jobs):
            out.append((G.tex_name(bid, fc, mask, sh, rt),
                        T.sp_tex_grid(p, fc, mask, sh, rt)))
        return out
    for sh in shapes_of(b):
        for fc in FACES:
            for mask in legal_masks(b, fc):
                label = G.tex_name(bid, fc, mask, sh)
                out.append((label, face_grid(b, sh, fc, mask)))
    return out


def check_assets():
    n_tex = 0
    for b in conn_blocks():
        for label, truth in _asset_jobs(b):
            path = os.path.join(G.TEXDIR, label + ".png")
            assert os.path.isfile(path), "缺贴图 " + path
            got = _png_grid(path)
            _assert_img_eq(got, _want_grid(truth), "%s 与真值不符" % label)
            n_tex += 1
    say("[C] 产物层: %d conn 块共 %d 张连纹/形状贴图逐像素等于真值（16×16、clamp 238）"
        % (len(conn_blocks()), n_tex))


# ── 审查对照图（修复前 vs 修复后）─────────────────────────────────────────────
def _old_raw_faces(b, sh):
    if b["kind"] == "kit":
        if sh != "straight":
            return kit.raw_faces(b["pid"], b["fin"], sh)
        return kit._BUILDERS[b["pid"]](b["fin"])
    p = b["p"]
    t = p["tex"]
    return t(sh) if p.get("shape_boxes") else t(None)


def _old_face(b, sh, face, mask, rot=0):
    """修复前口径：原底纹 + V5.border_mask（旧不对称描边）。"""
    raw = _old_raw_faces(b, sh)
    if b["kind"] == "special" and b["shape_kind"] == "special":
        cf, tf = T.SP_ROT_FACE[rot % 4][face]
        g = [list(r) for r in T._sgrid(raw[cf], tf)]
    else:
        g = [list(r) for r in raw[face]]
    if face in b["conn"]:
        if b["kind"] == "kit":
            tm = kit._frame_border_tm(b["pid"], b["fin"])
        else:
            tm = kit.ramp_tm(b["p"].get("border_pal", "steel"))
        V5.border_mask(g, tm, mask & 15)
        g = kit._fix_iso_hex(g)
    return g


def _old_world_faces(b, f, code, shape="straight"):
    p = b["p"]
    conn = b["conn"]
    masks = T.masks_for(conn, f, code)
    if b["shape_kind"] == "special":
        sh, rot = T.shape_for_conn(code, p.get("shape_boxes"))
        mrot = (rot - f) % 4 if b["facing"] else rot
        boxes = T.sp_shape_boxes(p, sh, mrot)
        faces = A.build_faces(boxes, lambda face: _old_face(
            b, sh, face, masks[FACES.index(face)], mrot))
        return A.rot_faces(faces, f) if b["facing"] else faces
    boxes = p["boxes"]
    faces = A.build_faces(boxes, lambda face: _old_face(
        b, shape, face, masks[FACES.index(face)], 0))
    return A.rot_faces(faces, f) if f else faces


def _old_scene(b, cells, fac, shape="straight"):
    out = {}
    for (x, y, z) in cells:
        code = 0
        for (dx, dy, dz), bit in DIR_BIT:
            if (x + dx, y + dy, z + dz) in cells:
                code |= bit
        out[(x, y, z)] = A.views(_old_world_faces(b, fac(x, y, z), code, shape))
    return out


def _hex_rgb(c):
    r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    return (min(238, r), min(238, g), min(238, b))


def _grid_img(g, scale=4):
    im = Image.new("RGB", (16 * scale, 16 * scale))
    px = im.load()
    for r in range(16):
        for c in range(16):
            rgb = _hex_rgb(g[r][c]) if g[r][c] else (0, 0, 0)
            for dy in range(scale):
                for dx in range(scale):
                    px[c * scale + dx, r * scale + dy] = rgb
    return im


def _mosaic_panel(b, cells, fac, view="up", shape="straight", upper=False, after=True):
    """把场景渲染为 16*n 视图 mosaic（复用世界模型/旧口径），返回 hex 图。"""
    if upper:
        vv = _old_scene(b, cells, fac, shape)
    else:
        vv = scene(b, cells, fac, shape)
    xs = [x for x, _, _ in cells]
    zs = [z for _, _, z in cells]
    if view == "up":
        x0, z0 = min(xs), min(zs)
        n = max(xs) - x0 + 1
        m = max(zs) - z0 + 1
        img = [[None] * (16 * n) for _ in range(16 * m)]
        for (x, y, z) in cells:
            v = vv[(x, y, z)]["up"]
            for r in range(16):
                for c in range(16):
                    img[(z - z0) * 16 + r][(x - x0) * 16 + c] = v[r][c]
    else:
        # 链视图：沿主轴的轴向侧视图（x→north，z→east）
        if view == "north":
            cells_sorted = sorted(cells, key=lambda t: t[0])
            img = [[None] * (16 * len(cells_sorted)) for _ in range(16)]
            for i, cell in enumerate(cells_sorted):
                v = vv[cell]["north"]
                for r in range(16):
                    for c in range(16):
                        img[r][i * 16 + c] = v[r][c]
        else:
            cells_sorted = sorted(cells, key=lambda t: t[2])
            img = [[None] * (16 * len(cells_sorted)) for _ in range(16)]
            for i, cell in enumerate(cells_sorted):
                v = vv[cell]["east"]
                for r in range(16):
                    for c in range(16):
                        img[r][i * 16 + c] = v[r][c]
    return img


def _mosaic_im(img, scale=4):
    h, w = len(img), len(img[0])
    im = Image.new("RGB", (w * scale, h * scale), (20, 20, 20))
    px = im.load()
    for r in range(h):
        for c in range(w):
            rgb = _hex_rgb(img[r][c]) if img[r][c] else (20, 20, 20)
            for dy in range(scale):
                for dx in range(scale):
                    px[c * scale + dx, r * scale + dy] = rgb
    return im


def _preview_layout(b):
    """返回 (kind, cells, fac, view, shape)：3×1 链 / 2×2 顶面。"""
    if b["shape_kind"] == "special":
        cells = {(x, 0, z) for x in range(2) for z in range(2)}
        return ("2x2", cells, lambda x, y, z: (x + z) % 4, "up", "single")
    groups = use_groups(b)
    g0 = groups[0]
    if len(g0) >= 4 and b["conn"].get("north") == "xy" and b["conn"].get("east") == "xy":
        cells = {(x, 0, z) for x in range(2) for z in range(2)}
        return ("2x2", cells, lambda x, y, z, g=g0: g[(x + z) % len(g)], "up", "straight")
    axis = "x" if g0[0] == 0 else "z"
    if g0[0] == 1:
        axis = "z"
    if axis == "x":
        cells = {(i, 0, 0) for i in range(3)}
        fac = (lambda x, y, z, g=g0: g[(x + z) % len(g)]) if len(g0) > 1 else (lambda x, y, z: 0)
        return ("3x1", cells, fac, "north", "straight")
    cells = {(0, 0, i) for i in range(3)}
    fac = (lambda x, y, z, g=g0: g[(x + z) % len(g)]) if len(g0) > 1 else (lambda x, y, z: 1)
    return ("3x1", cells, fac, "east", "straight")


def write_previews():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    blocks = conn_blocks()
    # 1) 全件 conn 面 before/after contact（按首个 conn 面 mask 0）
    FONT_SCALE = 2
    rows_per_sheet = 33
    cell = 16 * FONT_SCALE
    label_h = 12

    def label_img(text, w, h):
        im = Image.new("RGB", (w, h), (24, 24, 24))
        dr = ImageDraw.Draw(im)
        dr.text((2, 1), text, fill=(235, 235, 235))
        return im

    for si in range(0, len(blocks), rows_per_sheet):
        chunk = blocks[si:si + rows_per_sheet]
        sheet = Image.new("RGB", (cell * 2 + 12, (cell + label_h) * len(chunk)), (12, 12, 12))
        dr = ImageDraw.Draw(sheet)
        for ri, b in enumerate(chunk):
            face = next(f for f in FACES if f in b["conn"])
            sh = shapes_of(b)[0]
            if is_dg(b):
                sh = "straight"
            if b["shape_kind"] == "special":
                sh = "single"
            try:
                oldg = _old_face(b, sh, face, 0, 0)
            except Exception:
                oldg = face_grid(b, sh, face, 0, 0)
            newg = face_grid(b, sh, face, 0, 0)
            y0 = ri * (cell + label_h)
            dr.text((2, y0 + 1), "%s [%s]" % (b["bid"], face), fill=(235, 235, 235))
            sheet.paste(_grid_img(oldg, FONT_SCALE), (0, y0 + label_h))
            sheet.paste(_grid_img(newg, FONT_SCALE), (cell + 12, y0 + label_h))
        sheet.save(os.path.join(PREVIEW_DIR, "contact_conn_faces_%02d.png" % (si // rows_per_sheet + 1)))
    # 2) 代表件拼块 before/after（左：修复前，右：修复后）
    reps = []
    wanted = [
        "v5k_truss", "v5k_pipe", "v5k_valve", "v5k_rail", "v5k_busbar", "v5k_roller",
        "v5k_coil", "v5k_vat", "v5k_foldroof",
        "v5s_hearth", "v5s_ebridge", "v5s_pull_chamber", "v5s_vac_chamber",
        "v5s_bf_infusion_chamber", "v5s_chem_weir", "v5s_lv_feeder", "v5s_as_coil",
        "v5s_mr_field_ring", "v5s_clean_sg", "v5s_bf_plinth",
    ]
    by_bid = {b["bid"]: b for b in blocks}
    reps = [by_bid[x] for x in wanted if x in by_bid]
    thumbs = []
    for b in reps:
        kind, cells, fac, view, shape = _preview_layout(b)
        oldimg = _mosaic_panel(b, cells, fac, view, shape, upper=True)
        newimg = _mosaic_panel(b, cells, fac, view, shape, upper=False)
        scale = 3
        oi = _mosaic_im(oldimg, scale)
        ni = _mosaic_im(newimg, scale)
        pad = 10
        lbl = 14
        title = "%s  %s/%s   LEFT=before(V5.border_mask)  RIGHT=after(dirfree)" % (
            b["bid"], kind, view)
        comp_w = max(oi.width + ni.width + pad * 3, len(title) * 6 + pad * 2)
        comp = Image.new("RGB", (comp_w, oi.height + lbl + pad * 2), (12, 12, 12))
        dr = ImageDraw.Draw(comp)
        dr.text((pad, 2), title, fill=(235, 235, 235))
        comp.paste(oi, (pad, lbl + pad))
        comp.paste(ni, (pad * 2 + oi.width, lbl + pad))
        p = os.path.join(PREVIEW_DIR, "before_after_%s.png" % b["bid"])
        comp.save(p)
        thumbs.append((b["bid"], comp))
    if thumbs:
        w = max(t[1].width for t in thumbs)
        h = max(t[1].height for t in thumbs)
        cols = 3
        nrow = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (w * cols, h * nrow), (0, 0, 0))
        for i, (bid, im) in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * w, (i // cols) * h))
        sheet.save(os.path.join(PREVIEW_DIR, "_overview_before_after.png"))
    say("[预览] 对照图已写入 %s（contact_conn_faces_* + before_after_* + _overview_before_after.png）"
        % os.path.relpath(PREVIEW_DIR, ROOT).replace("\\", "/"))


def main():
    blocks = conn_blocks()
    assert len(blocks) == G.EXPECTED_CONN if hasattr(G, "EXPECTED_CONN") else len(blocks) == 131, \
        len(blocks)
    check_truth()
    check_world()
    check_assets()
    if not NO_PREVIEWS:
        write_previews()
    print("OK: 机器方块连纹无方向性校验通过（%d conn 块 · D4/镜像/16|16 · facing 混放一致 · 产物同步）"
          % len(blocks))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)
