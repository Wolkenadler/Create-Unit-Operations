#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/v5_textures.py —— 新一系 v5（通用机件 v5k_* + 各机专属特殊件 v5s_*）的只读贴图/部件装载层。

口径（设计真值只读，绝不改预览目录）：
  · 通用机件：预览/新一系-20261227/_shared/kit.py
      - kit.PARTS（22 件）/ kit.PART / kit.FINISHES / kit.FACE_DIRS / kit.ramp_tm / kit._fix_iso_hex
      - kit.face(pid, fin, face, mask)  → 16×16 hex 网格（grid[row][col] = "#rrggbb"）
      - kit.raw_faces(pid, fin)        → 未加边掩码的六面
  · 专属件：预览/新一系-20261227/_work/<mid>/parts.py（23 台）
            预览/新一系-气体-20261227/_work/<mid>/parts.py（8 台）
            预览/新一系-冶金-20261228/_work/<mid>/parts.py（5 台）
            预览/新一系-压滤-20261228/_work/<mid>/parts.py（1 台：板框压滤机，3 件）
            预览/新一系-机床车床-20261228/_work/<mid>/parts.py（2 台）
            预览/终局奇观-20261228/_work/<mid>/parts.py（6 台终局奇观，92 件；12 件带 shape_boxes）
      的 SPECIAL 列表；默认值补全 / sp_raw_faces / sp_face / sp_tex_grid 与
      render.py 逐字同口径（sp_tex_grid / SHAPE_MASKS / SP_ROT_FACE / _sgrid /
      shape_for_conn / sp_shape_boxes 对齐 终局奇观-20261228/_shared/render.py）。
  · 连纹面 mask 语义见 render.py 的 build_scene：
      面 face 的 4 位 mask 依次取 kit.FACE_DIRS[face] 的 (上/下/左/右) 本地方向；
      conn[face] == "x" 时 bit1/bit2 不参与（恒 0）；方向经 facing 旋到世界方向后
      取该世界方向的连接布尔。
      ⚠️ 这套表是**预览口径**（north col0=西 / south col0=东），只有配合
      gen_v5_blocks_assets.face_uv_rect 对 north/south 反写 u 端点（让 MC FaceBakery
      的显式 uv 还原成预览的 u 轴）才与游戏内一致；改一边必改另一边。
"""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PREVIEW_SHARED = os.path.join(ROOT, "预览", "新一系-20261227", "_shared")
for _p in (PREVIEW_SHARED, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kit            # noqa: E402
import v4_textures_v5 as V5   # noqa: E402

FACES = ("north", "south", "east", "west", "up", "down")

# ── 终局奇观「邻接自动拼形」（预览 终局奇观-20261228/_shared/render.py 同口径）────────
# 形状名顺序 = render.SP_SHAPES；SHAPE_MASKS 键为「外露边 mask」（N=1,E=2,S=4,W=8），
# 值为 (shape, 顺时针旋转 k)。conn 6 布尔为「连接」语义，故外露 mask = ~(cn/ce/cs/cw) 映射。
SP_SHAPES = ("interior", "edge", "corner", "strip", "end", "single")
SHAPE_MASKS = {
    0: ("interior", 0),
    1: ("edge", 0), 2: ("edge", 1), 4: ("edge", 2), 8: ("edge", 3),
    3: ("corner", 0), 6: ("corner", 1), 12: ("corner", 2), 9: ("corner", 3),
    5: ("strip", 0), 10: ("strip", 1),
    7: ("end", 0), 14: ("end", 1), 13: ("end", 2), 11: ("end", 3),
    15: ("single", 0),
}
# 部件顺时针旋转 k 后，模型/世界面 → (canonical 面, 网格变换) （与 render.py SP_ROT_FACE 逐项一致）
SP_ROT_FACE = {
    0: {f: (f, "id") for f in FACES},
    1: {"north": ("west", "mh"), "east": ("north", "mh"),
        "south": ("east", "mh"), "west": ("south", "mh"),
        "up": ("up", "cw"), "down": ("down", "ccw")},
    2: {"north": ("south", "id"), "east": ("west", "id"),
        "south": ("north", "id"), "west": ("east", "id"),
        "up": ("up", "180"), "down": ("down", "180")},
    3: {"north": ("east", "mh"), "east": ("south", "mh"),
        "south": ("west", "mh"), "west": ("north", "mh"),
        "up": ("up", "ccw"), "down": ("down", "cw")},
}

# 专属件目录（按此顺序合并：先 23 台工艺机，再 8 台气体机，再 5 台冶金缺失机器；
# 再压滤 1 台写口放在末尾 → 新件 id 追加在 ModV5Blocks.IDS 末尾；每目录内 mid 字母序）
SPECIAL_BASES = (
    os.path.join(ROOT, "预览", "新一系-20261227", "_work"),
    os.path.join(ROOT, "预览", "新一系-气体-20261227", "_work"),
    os.path.join(ROOT, "预览", "新一系-冶金-20261228", "_work"),
    # 2026-12-28 机床 / 车床重置（卧式铣床 + 床身卧式车床）
    os.path.join(ROOT, "预览", "新一系-机床车床-20261228", "_work"),
    # 2026-12-28 终局材料与奇观（6 台奇观：92 件专属件，其中 12 件 shape_boxes 自动拼形）
    os.path.join(ROOT, "预览", "终局奇观-20261228", "_work"),
    # 2026-12-28 压滤（板框压滤机 filter_press：3 件专属件）
    os.path.join(ROOT, "预览", "新一系-压滤-20261228", "_work"),
    # 2026-12-29 火力发电（thermal_power_unit：12 件红砖电站专属件 tpu_*）
    os.path.join(ROOT, "预览", "新一系-火力发电-20261229", "_work"),
    # 2026-12-29 氢氧燃料电池（fuel_cell_plant：15 件专属件 fcp_*）
    os.path.join(ROOT, "预览", "新一系-氢氧燃料电池-20261229", "_work"),
    # 2026-12-29 太阳能光伏电站（solar_pv_plant：3 件专属件 spv_*）
    os.path.join(ROOT, "预览", "新一系-太阳能光伏电站-20261229", "_work"),
    # 2026-12-29 储能电池 Wave 3：电芯装配线 —— 设计预览，尚未实装，不参与生成
    os.path.join(ROOT, "预览", "新一系-电芯装配线-20261229", "_work"),
)

# 设计预览目录里尚未实装的套件（预览仍在补完，但生成器不收录其 parts.py）
EXCLUDE_WORK = {"battery_cell_line"}


def load_special(mid, base):
    """照 render.py 的 load_special：载入 <base>/<mid>/parts.py 的 SPECIAL 并补默认值。"""
    path = os.path.join(base, mid, "parts.py")
    spec = importlib.util.spec_from_file_location("sp_%s" % mid, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sp_%s" % mid] = mod
    spec.loader.exec_module(mod)
    parts = list(getattr(mod, "SPECIAL", []))
    for p in parts:
        p.setdefault("facing", "none")
        p.setdefault("fins", False)
        p.setdefault("base_fin", "steel")
        p.setdefault("conn", {})
        p.setdefault("border_pal", "steel")
    return parts


def special_dirs():
    """[(base, [mid, ...])] —— 仅列出有 parts.py 的机器目录（字母序）。"""
    out = []
    for base in SPECIAL_BASES:
        mids = sorted(m for m in os.listdir(base)
                      if m not in EXCLUDE_WORK
                      and os.path.isfile(os.path.join(base, m, "parts.py")))
        out.append((base, mids))
    return out


def load_all_specials():
    """按稳定顺序返回 [(mid, part_dict), ...]（226 件 = 134 既有 + 92 终局奇观）。"""
    out = []
    for base, mids in special_dirs():
        for mid in mids:
            for p in load_special(mid, base):
                out.append((mid, p))
    return out


_SP_RAW_CACHE = {}


def sp_raw_faces(p, shape=None):
    """照 render.py sp_raw_faces：调用（或直接取）tex，校验六面齐全。

    shape_boxes 件的 tex 是 `tex(shape)`（按 canonical 形状取面）；其余件 tex(None)。
    带回 conn 的专属件统一做方向无关化（kit.dirfree_conn_raw：conn 面 D4 折叠、可旋转
    等价面统一），保证任意朝向/混放连纹一致；结果按 (p, shape) 缓存。
    """
    key = (id(p), shape)
    if key in _SP_RAW_CACHE:
        return _SP_RAW_CACHE[key]
    t = p["tex"]
    if callable(t):
        r = t(shape) if p.get("shape_boxes") else t(None)
    else:
        r = t
    if not isinstance(r, dict) or set(r) != set(FACES):
        raise AssertionError("特殊部件 %s 的 tex 必须返回 6 面 dict {face: 16×16 hex}" % p["pid"])
    if p.get("conn") and not p.get("shape_boxes"):
        # 自动拼形件（shape_boxes：拼形台座等）已按特殊地基口径做好无方向性，
        # 其 canonical 形状贴图带功能切边，不能再做 D4 折叠；这里只处理普通连纹件。
        r = kit.dirfree_conn_raw(
            r, p["conn"], boxes=p.get("boxes"),
            oriented=(p.get("pid") in kit.ORIENTED_CONN_PIDS))
    _SP_RAW_CACHE[key] = r
    return r


def _sp_border(g, p, mask):
    """连纹描边：全部 v5 连纹面统一方向无关描边（四边同款 e+l，同 _dz_border/dirfree_border）。"""
    kit.dirfree_border(g, kit.ramp_tm(p.get("border_pal", "steel")), mask & 15)


def sp_face(p, face, mask, shape=None):
    """照 render.py sp_face：连纹面套 border_mask(方向无关件用 dirfree_border) + kit._fix_iso_hex。"""
    raw = sp_raw_faces(p, shape)[face]
    g = raw
    if face in p["conn"]:
        g = [list(r) for r in raw]
        _sp_border(g, p, mask)
        g = kit._fix_iso_hex(g)
    return g


def _sgrid(g, kind):
    """照 render.py _sgrid：canonical 面网格旋转/镜像变换。"""
    if kind == "mh":
        return [list(reversed(row)) for row in g]
    if kind == "cw":
        return [[g[15 - c][r] for c in range(16)] for r in range(16)]
    if kind == "ccw":
        return [[g[c][15 - r] for c in range(16)] for r in range(16)]
    if kind == "180":
        return [[g[15 - r][15 - c] for c in range(16)] for r in range(16)]
    return [list(row) for row in g]


def sp_tex_grid(p, face, mask, shape=None, rot=0):
    """照 render.py tex_sp：shape 件的 (face, mask, shape, rot) → 16×16 hex 网格。

    rot != 0 时先从 canonical 面取 raw 经 SP_ROT_FACE/_sgrid 旋到当前帧，
    再对连纹面套 border_mask（mask 位为「连接」语义，与 render 相同）。
    """
    r = int(rot) % 4
    if r:
        cf, tf = SP_ROT_FACE[r][face]
        g = _sgrid(sp_raw_faces(p, shape)[cf], tf)
        if face in p["conn"]:
            _sp_border(g, p, mask)
            g = kit._fix_iso_hex(g)
    else:
        raw = sp_raw_faces(p, shape)[face]
        if face in p["conn"]:
            g = [list(rr) for rr in raw]
            _sp_border(g, p, mask)
            g = kit._fix_iso_hex(g)
        else:
            g = raw
    return g


def exposed_mask(code):
    """conn 状态码（cn=1 cs=2 ce=4 cw=8 世界连接）→ 外露边 mask（N=1 E=2 S=4 W=8）。"""
    return ((0 if code & 1 else 1) | (0 if code & 4 else 2)
            | (0 if code & 2 else 4) | (0 if code & 8 else 8))


def shape_for_conn(code, shape_boxes=None):
    """conn 状态码 → (shape, shape_rot)，照 render.assign_special_shapes。

    水平连接位 → 外露 mask → SHAPE_MASKS；若该件 shape_boxes 缺该形状，
    回退 single(0) 或首个形状（同 render）。
    """
    shape, rot = SHAPE_MASKS[exposed_mask(code)]
    if shape_boxes is not None and shape not in shape_boxes:
        if "single" in shape_boxes:
            return "single", 0
        return next(iter(shape_boxes)), 0
    return shape, rot



def _rot_box_k(b, k):
    """像素盒绕 y 顺时针转 k×90°（与 render._rot_box / V5Shapes.rotateBox 同式）。"""
    k = int(k) % 4
    x0, y0, z0, x1, y1, z1 = b
    for _ in range(k):
        x0, y0, z0, x1, y1, z1 = 16 - z1, y0, x0, 16 - z0, y1, x1
    return (x0, y0, z0, x1, y1, z1)


def sp_shape_boxes(p, shape, rot=0):
    """照 render.py sp_shape_boxes：取 shape 盒表并按 rot 旋转（缺形状回退 single / 首个）。"""
    sb = p.get("shape_boxes") or {}
    bs = sb.get(shape) or sb.get("single") or p["boxes"]
    return [_rot_box_k(b, rot) for b in bs]


def kit_face(pid, fin, face, mask, shape="straight"):
    """通用机件面网格（kit.face 的稳定封装；shape 仅 dg 折板顶转角用，默认 straight）。"""
    return kit.face(pid, fin, face, mask, shape)


def _rot_local_to_world(d, facing):
    """模型局部方向 → 世界方向（facing：0=N, 1=E, 2=S, 3=W，绕 y 顺时针）—— 与 render.py rot_dir 同式。"""
    dx, dy, dz = d
    for _ in range(int(facing) % 4):
        dx, dy, dz = -dz, dy, dx
    return (dx, dy, dz)


_WORLD_FROM_CODE = (
    ((0, 0, -1), 1), ((0, 0, 1), 2), ((1, 0, 0), 4),
    ((-1, 0, 0), 8), ((0, 1, 0), 16), ((0, -1, 0), 32),
)


def face_mask(conn, face, facing, code):
    """状态 code（世界方向 6 布尔：cn=1 cs=2 ce=4 cw=8 cu=16 cd=32）→ 模型本地面 face 的 4 位 mask。

    与 render.py build_scene 的 mask 计算逐字同式：
      · 非连纹面恒 0；
      · 连纹面按 kit.FACE_DIRS[face] 的 (bit1,2,4,8) 四个本地偏移；
      · conn[face] == "x" 时 bit1/bit2 不参与（恒 0）；
      · 本地偏移经 facing 旋到世界方向，取 code 对应位。
    """
    if face not in conn:
        return 0
    m = 0
    for bit, d in zip((1, 2, 4, 8), kit.FACE_DIRS[face]):
        if conn[face] == "x" and bit in (1, 2):
            continue
        wd = _rot_local_to_world(d, facing)
        for vec, cbit in _WORLD_FROM_CODE:
            if vec == wd:
                if code & cbit:
                    m |= bit
                break
    return m


def masks_for(conn, facing, code):
    """→ tuple(mask_north, ..., mask_down)（6 面）。"""
    return tuple(face_mask(conn, f, facing, code) for f in FACES)


def legal_masks(conn, face):
    """该连纹面实际会用到的 mask 集合（xy → 0..15；x → 0/4/8/12）。"""
    if face not in conn:
        return (0,)
    return tuple(range(16)) if conn[face] == "xy" else (0, 4, 8, 12)
