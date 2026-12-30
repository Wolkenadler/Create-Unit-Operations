#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/第四代-重做-20261227/_shared/render.py —— 单台机器的校验 + 渲染器（23 台子 agent 共用）。

用法（在工程根目录）：
    python 预览/第四代-重做-20261227/_shared/render.py <mid>            # 校验 + 渲染 + 写 summary
    python 预览/第四代-重做-20261227/_shared/render.py <mid> --check    # 只校验不渲染（快）

输入（子 agent 自己写）：
    _work/<mid>/machine.json   —— id / zh / en / roles / layout（层图）/ notes / signature / palette
    _work/<mid>/parts.py       —— 可选：该机专属特殊部件 `SPECIAL = [ {...}, ... ]`（同 kit.PARTS 结构 + tex）
输出：
    _work/<mid>/out/<mid>_main.png   （前右 3/4 视角 az=45 el=26）
    _work/<mid>/out/<mid>_back.png   （后左 3/4 视角 az=135 el=22）
    _work/<mid>/out/summary.json     （校验结果 + 统计 + 视图路径，主 agent 合并用）

层图 layout 语法（每层 `y=N`，其后 sz 行（z=0..sz-1），每行 sx 个 token 以空白分隔）：
    .                        空气
    K:S / K:E / K:N / K:W    统一中控台（v4_console，朝向 = 正面屏幕面）
    IN:S OUT:S FE:W STRESS:E GAS:N FLUID_IN:S FLUID_OUT:S HEAT:U   标准端口 / 热源格
    GC                       气体收集室（电解池顶部）
    <kit token>[:饰面][:朝向]  新通用件（如 cb:olive:S / pn:porcelain:N / dr:S / tk / fd:graphite）
    <special token>[:朝向]     本机 parts.py 里的专属特殊部件
"""
import collections
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TOOLS = os.path.join(ROOT, "工具")
for _p in (HERE, TOOLS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import kit  # noqa: E402
import v4_textures_v5 as V5  # noqa: E402
import machine_render as R  # noqa: E402

FACES = kit.FACES
FACE_N = kit.FACE_N
FACE_LETTER = kit.FACE_LETTER
FACE_FROM_LETTER = kit.FACE_FROM_LETTER
FACE_OFF = {"x-": (-1, 0, 0), "x+": (1, 0, 0), "y-": (0, -1, 0), "y+": (0, 1, 0),
            "z-": (0, 0, -1), "z+": (0, 0, 1)}
ROT_SIDE = {"x+": "z+", "z+": "x-", "x-": "z-", "z-": "x+"}
DIR_LETTER = {"north": "N", "east": "E", "south": "S", "west": "W"}
DIR_ZH = {"north": "北(-Z)", "east": "东(+X)", "south": "南(+Z)", "west": "西(-X)",
          "up": "上(+Y)", "down": "下(-Y)"}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}
PERP = {"north": ("east", "west"), "south": ("east", "west"), "east": ("north", "south"), "west": ("north", "south")}

SRC_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
BG = (22, 24, 28)

SPECIAL_PORT = {"IN": "ITEM_IN", "OUT": "ITEM_OUT", "FE": "FE", "STRESS": "STRESS", "GAS": "GAS",
                "FLUID_IN": "FLUID_IN", "FLUID_OUT": "FLUID_OUT", "HEAT": "HEAT", "GC": "GAS_CHAMBER"}
PORT_BID = {"FE": "machine_fe_port", "STRESS": "machine_stress_port", "ITEM_IN": "item_input_port",
            "ITEM_OUT": "item_output_port", "GAS": "machine_gas_port",
            "FLUID_IN": "machine_fluid_port", "FLUID_OUT": "machine_fluid_port"}
ALL_ROLES = ("FE", "STRESS", "ITEM_IN", "ITEM_OUT", "FLUID_IN", "FLUID_OUT", "GAS", "HEAT", "GAS_CHAMBER")


# ═══════════════════════════════════════════════════════════════════════════
# 特殊部件加载
# ═══════════════════════════════════════════════════════════════════════════
def load_special(mid):
    path = os.path.join(HERE, "..", "_work", mid, "parts.py")
    if not os.path.isfile(path):
        return []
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


_SP_RAW_NORM_CACHE = {}


def sp_raw_faces(p, shape=None):
    t = p["tex"]
    if callable(t):
        r = t(shape) if p.get("shape_boxes") else t(None)
    else:
        r = t
    if not isinstance(r, dict) or set(r) != set(FACES):
        raise AssertionError("特殊部件 %s 的 tex 必须返回 6 面 dict {face: 16×16 hex}" % p["pid"])
    if p.get("conn") and not p.get("shape_boxes"):
        ck = (id(p), shape)
        if ck not in _SP_RAW_NORM_CACHE:
            _SP_RAW_NORM_CACHE[ck] = kit.dirfree_conn_raw(
                r, p["conn"], boxes=p.get("boxes"),
                oriented=(p.get("pid") in kit.ORIENTED_CONN_PIDS))
        return _SP_RAW_NORM_CACHE[ck]
    return r


def sp_face(p, face, mask, shape=None):
    raw = sp_raw_faces(p, shape)[face]
    g = raw
    if face in p["conn"]:
        g = [list(r) for r in raw]
        kit.dirfree_border(g, kit.ramp_tm(p.get("border_pal", "steel")), mask & 15)
        g = kit._fix_iso_hex(g)
    return g


# ── 特殊件「邻接自动拼形」（ROUND10）：基座类件按同 pid 水平四邻自动选形状并旋转 ──────
# 形状名（canonical 朝向：N=-z, E=+x, S=+z, W=-x；括号内为该形状的「外露边」）：
#   interior(∅) / edge(N) / corner(N,E) / strip(N,S) / end(N,E,S) / single(N,E,S,W)
# 外露边集合 mask（N=1,E=2,S=4,W=8）→ (shape, 顺时针旋转 k)
SHAPE_MASKS = {
    0: ("interior", 0),
    1: ("edge", 0), 2: ("edge", 1), 4: ("edge", 2), 8: ("edge", 3),
    3: ("corner", 0), 6: ("corner", 1), 12: ("corner", 2), 9: ("corner", 3),
    5: ("strip", 0), 10: ("strip", 1),
    7: ("end", 0), 14: ("end", 1), 13: ("end", 2), 11: ("end", 3),
    15: ("single", 0),
}
SP_SHAPES = ("interior", "edge", "corner", "strip", "end", "single")
# 部件顺时针旋转 k 后，世界面 → (canonical 面, 网格变换)
SP_ROT_FACE = {
    0: {f: (f, "id") for f in FACES},
    1: {"north": ("west", "mh"), "east": ("north", "mh"), "south": ("east", "mh"), "west": ("south", "mh"),
        "up": ("up", "cw"), "down": ("down", "ccw")},
    2: {"north": ("south", "id"), "east": ("west", "id"), "south": ("north", "id"), "west": ("east", "id"),
        "up": ("up", "180"), "down": ("down", "180")},
    3: {"north": ("east", "mh"), "east": ("south", "mh"), "south": ("west", "mh"), "west": ("north", "mh"),
        "up": ("up", "ccw"), "down": ("down", "cw")},
}


def _sgrid(g, kind):
    if kind == "mh":
        return [list(reversed(row)) for row in g]
    if kind == "cw":
        return [[g[15 - c][r] for c in range(16)] for r in range(16)]
    if kind == "ccw":
        return [[g[c][15 - r] for c in range(16)] for r in range(16)]
    if kind == "180":
        return [[g[15 - r][15 - c] for c in range(16)] for r in range(16)]
    return [list(row) for row in g]


def _rot_box(b, k):
    k = k % 4
    if k == 0:
        return b
    p0 = rot_pt((b[0], b[1], b[2]), k)
    p1 = rot_pt((b[3], b[4], b[5]), k)
    return (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2]),
            max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2]))


def sp_shape_boxes(p, shape, rot=0):
    sb = p.get("shape_boxes") or {}
    bs = sb.get(shape) or sb.get("single") or p["boxes"]
    return [_rot_box(b, rot) for b in bs]


def assign_special_shapes(cells, SPART):
    """给带 shape_boxes 的特殊件格写 c["shape"] / c["shape_rot"]（按同 pid 水平四邻的外露边 mask）。"""
    offs = ((1, (0, 0, -1)), (2, (1, 0, 0)), (4, (0, 0, 1)), (8, (-1, 0, 0)))
    for (x, y, z), c in cells.items():
        if c.get("kind") != "special":
            continue
        p = SPART.get(c["pid"])
        if not p or not p.get("shape_boxes"):
            continue
        mask = 0
        for bit, (dx, dy, dz) in offs:
            c2 = cells.get((x + dx, y + dy, z + dz))
            if not (c2 is not None and c2.get("kind") == "special" and c2.get("pid") == c["pid"]):
                mask |= bit
        shape, rot = SHAPE_MASKS[mask]
        if shape not in p["shape_boxes"]:
            shape, rot = ("single", 0) if "single" in p["shape_boxes"] else (next(iter(p["shape_boxes"])), 0)
        c["shape"] = shape
        c["shape_rot"] = rot
    return cells


def _vsp_boxes(pid, tag, bs, errs):
    if not bs:
        errs.append("特殊部件 %s%s 无盒子" % (pid, tag)); return
    for i, b in enumerate(bs):
        if len(b) != 6 or not all(isinstance(v, int) for v in b):
            errs.append("特殊部件 %s%s 盒#%d 非 6 整数" % (pid, tag, i)); continue
        x0, y0, z0, x1, y1, z1 = b
        if not (0 <= x0 < x1 <= 16 and 0 <= y0 < y1 <= 16 and 0 <= z0 < z1 <= 16):
            errs.append("特殊部件 %s%s 盒#%d 越界/空盒 %r" % (pid, tag, i, b))
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            a, b = bs[i], bs[j]
            if a[0] >= b[3] or b[0] >= a[3] or a[1] >= b[4] or b[1] >= a[4] or a[2] >= b[5] or b[2] >= a[5]:
                continue
            for fa in kit._face_rects(a):
                for fb in kit._face_rects(b):
                    if fa[0] == fb[0] and fa[1] == fb[1]:
                        r = (max(fa[2][0], fb[2][0]), min(fa[2][1], fb[2][1]))
                        s = (max(fa[3][0], fb[3][0]), min(fa[3][1], fb[3][1]))
                        if r[0] < r[1] and s[0] < s[1]:
                            errs.append("特殊部件 %s%s 盒#%d/#%d 同向共面重叠 face=%s plane=%d" % (pid, tag, i, j, fa[0], fa[1]))
    n = len(bs)
    seen = {0}; st = [0]
    while st:
        i = st.pop(); a = bs[i]
        for j in range(n):
            if j in seen:
                continue
            b = bs[j]
            if a[0] <= b[3] and b[0] <= a[3] and a[1] <= b[4] and b[1] <= a[4] and a[2] <= b[5] and b[2] <= a[5]:
                seen.add(j); st.append(j)
    if len(seen) != n:
        errs.append("特殊部件 %s%s: 盒子不连通（%d/%d）" % (pid, tag, len(seen), n))
    t = set()
    for (x0, y0, z0, x1, y1, z1) in bs:
        if x0 == 0: t.add("x-")
        if x1 == 16: t.add("x+")
        if y0 == 0: t.add("y-")
        if y1 == 16: t.add("y+")
        if z0 == 0: t.add("z-")
        if z1 == 16: t.add("z+")
    if not t:
        errs.append("特殊部件 %s%s: 盒子悬在格中间（未贴任何格边）" % (pid, tag))


def validate_special(parts):
    errs = []
    seen_pid = set()
    for p in parts:
        pid = p.get("pid")
        if not pid or not p.get("token"):
            errs.append("特殊部件缺 pid/token: %r" % (p.get("zh"),))
            continue
        if pid in kit.PART or pid in seen_pid:
            errs.append("特殊部件 pid 重复 / 与通用件重名: %s" % pid)
        seen_pid.add(pid)
        if p["token"] in kit.TOK2PID or p["token"] in SPECIAL_PORT or p["token"] in ("K", "."):
            errs.append("特殊部件 %s 的 token %r 与保留 token 冲突" % (pid, p["token"]))
        sb = p.get("shape_boxes")
        if sb:
            miss = [sh for sh in SP_SHAPES if sh not in sb]
            if miss:
                errs.append("特殊部件 %s: shape_boxes 缺形状 %s" % (pid, miss))
            if "single" in sb and sb["single"] != p["boxes"]:
                errs.append("特殊部件 %s: shape_boxes.single 必须等于 boxes" % pid)
            for sh, sbs in sb.items():
                _vsp_boxes(pid, "[%s]" % sh, sbs, errs)
        else:
            _vsp_boxes(pid, "", p["boxes"], errs)
        if p["facing"] not in ("none", "4"):
            errs.append("特殊部件 %s: facing 只能是 none/4" % pid)
        # 贴图审计（有 shape_boxes 则逐形状审计 canonical 面）
        try:
            shapes = list(sb.keys()) if sb else [None]
            for sh in shapes:
                tag = "%s[%s]" % (pid, sh) if sh else pid
                raw = sp_raw_faces(p, sh)
                canon = {f: kit._canon(raw[f]) for f in FACES}
                for i, f1 in enumerate(FACES):
                    for f2 in FACES[i + 1:]:
                        if (pid in kit.DIRFREE_FOUNDATION_PIDS
                                and f1 in ("north", "south", "east", "west")
                                and f2 in ("north", "south", "east", "west")):
                            continue
                        if canon[f2] in kit._dihedral(raw[f1]):
                            errs.append("特殊部件 %s: 面 %s 与面 %s 雷同（复制/旋转/镜像）" % (tag, f1, f2))
                for f in FACES:
                    conn = p["conn"].get(f)
                    if conn:
                        masks = range(16) if conn == "xy" else (0, 4, 8, 12)
                        for m in masks:
                            V5.audit_grid("%s/%s_m%02d" % (tag, f, m), sp_face(p, f, m, sh), "plain")
                    else:
                        V5.audit_grid("%s/%s" % (tag, f), raw[f], "plain")
        except AssertionError as e:
            errs.append("特殊部件贴图审计 %s" % (e,))
        except Exception as e:
            errs.append("特殊部件 %s 贴图错误: %r" % (pid, e))
    return errs


# ═══════════════════════════════════════════════════════════════════════════
# 层图解析 + 校验
# ═══════════════════════════════════════════════════════════════════════════
def parse_grid(text):
    layers, cur = [], None
    for raw in text.strip("\n").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("y="):
            cur = []
            layers.append(cur)
            continue
        cur.append(line.split())
    return layers


def tok_kind(tok, SP):
    """→ (kind, pid_or_role, fin, facing_int, facing_str)"""
    if tok == ".":
        return "air", None, None, None, None
    parts = tok.split(":")
    base, sufs = parts[0], parts[1:]
    if base in ("HEAT", "GC"):
        # 热源格 / 气体收集室：后缀可写可不写（:S / :U 都忽略）
        if len(sufs) > 1:
            return "bad", tok, None, None, None
        return ("heat" if base == "HEAT" else "gc"), SPECIAL_PORT[base], None, None, None
    if base == "VB":
        # 原版红砖方块 minecraft:bricks（无 facing 后缀）
        if sufs:
            return "bad", tok, None, None, None
        return "vanilla", "minecraft:bricks", None, None, None
    if base == "K" or base in SPECIAL_PORT:
        if len(sufs) != 1 or sufs[0] not in FACE_LETTER:
            return "bad", tok, None, None, None
        f = sufs[0]
        if base == "K":
            return "console", "CONTROLLER", None, FACE_LETTER[f], FACE_FROM_LETTER[FACE_LETTER[f]]
        role = SPECIAL_PORT[base]
        return "port", role, None, FACE_LETTER[f], FACE_FROM_LETTER[FACE_LETTER[f]]
    for p in SP:
        if p["token"] == base:
            if p["facing"] == "none":
                if sufs:
                    return "bad", tok, None, None, None
                return "special", p["pid"], None, 0, None
            if len(sufs) != 1 or sufs[0] not in FACE_LETTER:
                return "bad", tok, None, None, None
            return "special", p["pid"], None, FACE_LETTER[sufs[0]], FACE_FROM_LETTER[FACE_LETTER[sufs[0]]]
    if base in kit.TOK2PID:
        pid = kit.TOK2PID[base]
        p = kit.PART[pid]
        fin = None
        face = None
        for s in sufs:
            if s in kit.FINISHES and p["fins"] and fin is None:
                fin = s
            elif s in FACE_LETTER and p["facing"] == "4" and face is None:
                face = s
            else:
                return "bad", tok, None, None, None
        if fin is None:
            fin = p["base_fin"] if p["fins"] else p["base_fin"]
        return "kit", pid, fin, (FACE_LETTER[face] if face else 0), (FACE_FROM_LETTER[FACE_LETTER[face]] if face else "north")
    return "bad", tok, None, None, None


def rot_pt(p, f):
    x, y, z = p
    for _ in range(f % 4):
        x, y, z = 16 - z, y, x
    return (x, y, z)


def rot_dir(d, f):
    dx, dy, dz = d
    for _ in range(f % 4):
        dx, dy, dz = -dz, dy, dx
    return (dx, dy, dz)


def rot_side(side, facing):
    if side.startswith("y"):
        return side
    for _ in range(facing % 4):
        side = ROT_SIDE[side]
    return side


# ═══════════════════════════════════════════════════════════════════════════
# dg 折板顶 · 转角形状指派（规则纯函数在 kit.dg_shape；facing 0=N,1=E,2=S,3=W = 低边/正面方向）
# ═══════════════════════════════════════════════════════════════════════════
DG_DIR_OFF = {0: (0, 0, -1), 1: (1, 0, 0), 2: (0, 0, 1), 3: (-1, 0, 0)}


def assign_dg_shapes(cells):
    """给每个 dg（foldroof）格写 c["shape"]：四水平邻（同 y）同为 dg 时传入其 facing，否则 None。"""
    for (x, y, z), c in cells.items():
        if c.get("kind") != "kit" or c.get("pid") != "foldroof":
            continue
        nb = {}
        for d, (dx, dy, dz) in DG_DIR_OFF.items():
            c2 = cells.get((x + dx, y + dy, z + dz))
            ok = c2 is not None and c2.get("kind") == "kit" and c2.get("pid") == "foldroof"
            nb[d] = c2.get("facing", 0) if ok else None
        c["shape"] = kit.dg_shape(c.get("facing", 0), nb)
    return cells


def validate(machine, SP, verbose=True):
    errs = []
    warns = []
    SPART = {p["pid"]: p for p in SP}
    ALLPART = dict(kit.PART)
    ALLPART.update(SPART)

    def boxes_of(c):
        p = ALLPART[c["pid"]]
        if c.get("kind") == "kit" and p.get("shape_boxes"):
            return kit.part_boxes(c["pid"], c.get("shape", "straight"))
        if c.get("kind") == "special" and p.get("shape_boxes"):
            # 模型本地位形 = canonical 盒表按 (世界 shape_rot - facing) 预旋（世界几何再加 facing）。
            return sp_shape_boxes(p, c.get("shape", "single"),
                                  (c.get("shape_rot", 0) - c.get("facing", 0)) % 4)
        return p["boxes"]

    def touches_of(c):
        bs = boxes_of(c)
        t = set()
        for (x0, y0, z0, x1, y1, z1) in bs:
            if x0 == 0: t.add("x-")
            if x1 == 16: t.add("x+")
            if y0 == 0: t.add("y-")
            if y1 == 16: t.add("y+")
            if z0 == 0: t.add("z-")
            if z1 == 16: t.add("z+")
        return t

    layout = machine.get("layout", "")
    layers = parse_grid(layout)
    if not layers:
        return ["layout 为空"], {}, {}
    sy = len(layers)
    sz = len(layers[0])
    sx = len(layers[0][0]) if sz else 0
    for y, layer in enumerate(layers):
        if len(layer) != sz:
            errs.append("y=%d 深度(行数) %d != %d" % (y, len(layer), sz))
        for z, row in enumerate(layer):
            if len(row) != sx:
                errs.append("y=%d z=%d 列数 %d != %d" % (y, z, len(row), sx))
    cells = {}
    role_cells = collections.defaultdict(list)
    for y in range(min(sy, len(layers))):
        for z in range(min(sz, len(layers[y]))):
            row = layers[y][z]
            for x in range(min(sx, len(row))):
                tok = row[x]
                kind, val, fin, fac, fstr = tok_kind(tok, SP)
                if kind == "bad":
                    errs.append("非法 token %r @(%d,%d,%d)" % (tok, x, y, z))
                    continue
                if kind == "air":
                    continue
                c = {"tok": tok, "kind": kind}
                if kind == "port":
                    c.update({"role": val, "bid": PORT_BID[val], "facing": fac, "facing_str": fstr,
                              "rot_facing": (1 if val in ("FLUID_IN", "FLUID_OUT") else 0)})
                    # 端口方块纹理映射：北 = 朝外正面
                    role_cells[val].append((x, y, z))
                elif kind == "console":
                    c.update({"role": "CONTROLLER", "bid": "machine_console", "facing": fac, "facing_str": fstr})
                    role_cells["CONTROLLER"].append((x, y, z))
                elif kind == "heat":
                    c.update({"role": "HEAT"})
                    role_cells["HEAT"].append((x, y, z))
                elif kind == "gc":
                    c.update({"role": "GAS_CHAMBER"})
                    role_cells["GAS_CHAMBER"].append((x, y, z))
                elif kind == "vanilla":
                    c.update({"bid": "minecraft:bricks"})
                else:
                    p = ALLPART[val]
                    c.update({"pid": val, "fin": fin, "facing": fac, "facing_str": fstr})
                    # 朝向：默认正面朝北（0）；fstr 是局部正面指向的世界方向
                    if kind == "special" or kit.PART.get(val, {}).get("token") == p.get("token"):
                        pass
                cells[(x, y, z)] = c

    # facing 校验（朝向枚举合法性）
    for (x, y, z), c in cells.items():
        if "facing" in c and c["facing"] not in (0, 1, 2, 3):
            errs.append("cell (%d,%d,%d) facing 非法" % (x, y, z))
    # dg 转角形状（按水平四邻 dg 的 facing；规则见 kit.dg_shape）
    assign_dg_shapes(cells)
    # 特殊件邻接自动拼形（按同 pid 水平四邻的外露边；shape_boxes）
    assign_special_shapes(cells, SPART)

    # 角色计数
    roles_expected = list(machine.get("roles", []))
    if "CONTROLLER" not in roles_expected:
        errs.append("machine.json 的 roles 必须含 CONTROLLER")
    for r in roles_expected:
        if r not in ("CONTROLLER",) + ALL_ROLES:
            errs.append("roles 含未知角色 %r" % r)
    for r in ("CONTROLLER",) + ALL_ROLES:
        n = len(role_cells.get(r, []))
        exp = 1 if r in roles_expected else 0
        if n != exp:
            errs.append("角色 %s 计数 %d != 期望 %d" % (r, n, exp))

    # 端口 / 中控台规则
    bounds = {"north": lambda x, y, z: z == 0, "south": lambda x, y, z: z == sz - 1,
              "west": lambda x, y, z: x == 0, "east": lambda x, y, z: x == sx - 1,
              "up": lambda x, y, z: y == sy - 1, "down": lambda x, y, z: y == 0}
    def in_fp(p):
        return 0 <= p[0] < sx and 0 <= p[1] < sy and 0 <= p[2] < sz
    for (x, y, z), c in cells.items():
        if c["kind"] not in ("port", "console"):
            continue
        role, f = c["role"], c["facing_str"]
        dx, dy, dz = FACE_N[f]
        if not bounds[f](x, y, z):
            errs.append("%s @(%d,%d,%d) 不朝外（facing %s 不在表面）" % (role, x, y, z, f))
            continue
        o = (x + dx, y + dy, z + dz)
        if in_fp(o) or o in cells:
            errs.append("%s @(%d,%d,%d) 朝外一格 %s 不是空气 / 在占地内" % (role, x, y, z, o))
        # 2026-12-27 用户口径：接口方块放到底座上 —— FE/STRESS/GAS/FLUID 允许 y=0（底座外圈边格朝外），
        # 只要朝外、外侧一格是空气且在占地外、与其它接口两两曼哈顿距离 >= 2 即可。
        if role in ("ITEM_IN", "ITEM_OUT"):
            for (fx, fy, fz, tag) in ((o[0] + dx, o[1] + dy, o[2] + dz, "外侧再外一格"),
                                      (o[0] + 2 * dx, o[1] + 2 * dy, o[2] + 2 * dz, "外侧 2 格外"),
                                      (o[0], o[1] + 1, o[2], "外侧格正上方")):
                if in_fp((fx, fy, fz)) or (fx, fy, fz) in cells:
                    errs.append("%s @(%d,%d,%d) %s %s 不是空气 / 在占地内（净空不足）"
                                % (role, x, y, z, tag, (fx, fy, fz)))
        if role == "CONTROLLER" and y >= 1:
            b = (x + dx, y + dy - 1, z + dz)
            if in_fp(b) or b in cells:
                errs.append("中控台 @(%d,%d,%d) 朝外格正下方 %s 不是空气（y>=1 时要求可站/可右键）" % (x, y, z, b))
    it_in = [k for k, c in cells.items() if c["kind"] == "port" and c["role"] == "ITEM_IN"]
    it_out = [k for k, c in cells.items() if c["kind"] == "port" and c["role"] == "ITEM_OUT"]
    if it_in and it_out:
        a, b = it_in[0], it_out[0]
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) < 2:
            errs.append("物品输入口 %s 与输出口 %s 相邻（间距 < 2，没有各自净空）" % (a, b))
    # 🔴 2026-12-27 用户口径：所有接口（中控台 / 物品进 / 物品出 / FE / 应力 / 气体 / 液体进 / 液体出 / 热源 / 集气室）
    #    彼此之间都不允许相邻（6 邻邻接，曼哈顿距离必须 >= 2）
    # ⚠ 2026-12-29 用户新口径（仅 filter_press）：两个物品口移到终端 K 两侧的第一层并朝左右
    #    （IN:W (0,0,2) / OUT:E (2,0,2)），因此 ITEM_IN/ITEM_OUT 与 CONTROLLER 或相邻端口
    #    （FLUID_IN/FE）相邻是用户明确要求的，单独豁免这一种相邻组合；其余相邻仍按 12-27 口径报错。
    fp_item_exempt = machine.get("id") == "filter_press"
    def _fp_ok(r1, r2):
        return fp_item_exempt and ((r1 in ("ITEM_IN", "ITEM_OUT") and r2 in ("CONTROLLER", "FE", "STRESS", "FLUID_IN", "FLUID_OUT", "GAS"))
                                   or (r2 in ("ITEM_IN", "ITEM_OUT") and r1 in ("CONTROLLER", "FE", "STRESS", "FLUID_IN", "FLUID_OUT", "GAS")))
    iface = [(xyz, c["role"] if c["kind"] != "console" else "CONTROLLER")
             for xyz, c in cells.items() if c["kind"] in ("port", "console", "heat", "gc")]
    for i in range(len(iface)):
        (a, ra) = iface[i]
        for j in range(i + 1, len(iface)):
            (b, rb) = iface[j]
            if abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) < 2:
                if _fp_ok(ra, rb):
                    continue
                errs.append("接口 %s @%s 与 接口 %s @%s 相邻（所有接口之间都不许相邻，间距需 >= 2）"
                            % (ra, a, rb, b))
    heat_cells = [k for k, c in cells.items() if c["kind"] == "heat"]
    for h in heat_cells:
        if h[1] != 0:
            warns.append("HEAT 热源格 %s 不在 y=0（老布局热源在池底 y=0）" % (h,))

    # 方块层连通 / 落地
    solid = set(cells.keys())
    seen = {(x, 0, z) for (x, y, z) in solid if y == 0}
    st = list(seen)
    while st:
        x, y, z = st.pop()
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            nb = (x + dx, y + dy, z + dz)
            if nb in solid and nb not in seen:
                seen.add(nb); st.append(nb)
    fl = solid - seen
    if fl:
        errs.append("未落地 / 悬空组件: %s" % sorted(fl)[:8])
    n_comp = 0
    vis = set()
    for s0 in solid:
        if s0 in vis:
            continue
        n_comp += 1
        vis.add(s0); st = [s0]
        while st:
            x, y, z = st.pop()
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                nb = (x + dx, y + dy, z + dz)
                if nb in solid and nb not in vis:
                    vis.add(nb); st.append(nb)
    if n_comp != 1:
        errs.append("非空气格连通分量 %d != 1" % n_comp)
    iso = [p for p in solid if not any((p[0] + d[0], p[1] + d[1], p[2] + d[2]) in solid
                                       for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))]
    if iso:
        errs.append("严格悬空格（6 邻全空）: %s" % iso[:6])

    # 造型件 / 特殊件支撑（块级，不脱开）
    unsupported = []
    for (x, y, z), c in sorted(cells.items()):
        if c["kind"] not in ("kit", "special"):
            continue
        t = {rot_side(s, c["facing"]) for s in touches_of(c)}
        ok = False
        if "y-" in t and (y == 0 or (x, y - 1, z) in solid):
            ok = True
        if not ok and "y+" in t and (x, y + 1, z) in solid:
            ok = True
        for s in ("x-", "x+", "z-", "z+"):
            if s in t:
                dx, dy, dz = FACE_OFF[s]
                if (x + dx, y + dy, z + dz) in solid:
                    ok = True
        if not ok:
            unsupported.append("%s @(%d,%d,%d)" % (c["tok"], x, y, z))
    if unsupported:
        errs.append("造型件未落地 / 未贴邻格（视觉脱开）: %s" % unsupported[:6])

    # 几何层（盒子世界坐标）支撑 / 连通
    wboxes = []
    for (x, y, z), c in sorted(cells.items()):
        if c["kind"] in ("kit", "special"):
            f = c["facing"]
            for b in boxes_of(c):
                p0 = rot_pt((b[0], b[1], b[2]), f)
                p1 = rot_pt((b[3], b[4], b[5]), f)
                wboxes.append(((min(p0[0], p1[0]) + x * 16.0, min(p0[1], p1[1]) + y * 16.0, min(p0[2], p1[2]) + z * 16.0),
                               (max(p0[0], p1[0]) + x * 16.0, max(p0[1], p1[1]) + y * 16.0, max(p0[2], p1[2]) + z * 16.0),
                               (x, y, z)))
        else:
            wboxes.append(((x * 16.0, y * 16.0, z * 16.0), ((x + 1) * 16.0, (y + 1) * 16.0, (z + 1) * 16.0), (x, y, z)))
    n = len(wboxes)
    adj = [[] for _ in range(n)]
    for i in range(n):
        a0, a1, _ = wboxes[i]
        for j in range(i + 1, n):
            if abs(wboxes[i][2][0] - wboxes[j][2][0]) + abs(wboxes[i][2][1] - wboxes[j][2][1]) + abs(wboxes[i][2][2] - wboxes[j][2][2]) > 2:
                continue
            b0, b1, _ = wboxes[j]
            lo = [max(a0[k], b0[k]) for k in range(3)]
            hi = [min(a1[k], b1[k]) for k in range(3)]
            if any(hi[k] < lo[k] for k in range(3)):
                continue
            pos = sum(1 for k in range(3) if hi[k] > lo[k])
            if pos >= 2:
                adj[i].append(j)
                adj[j].append(i)
    comps = []
    visb = [False] * n
    n_edges = sum(len(a) for a in adj) // 2
    for i in range(n):
        if visb[i]:
            continue
        st = [i]; visb[i] = True; comp = []
        while st:
            u = st.pop(); comp.append(u)
            for v in adj[u]:
                if not visb[v]:
                    visb[v] = True; st.append(v)
        comps.append(comp)
    floating = [c for c in comps if not any(wboxes[i][0][1] == 0.0 for i in c)]
    cells_grounded = len({wboxes[i][2] for c in comps if any(wboxes[i][0][1] == 0.0 for i in c) for i in c})
    if floating:
        errs.append("几何层悬空（模型盒子不连到地面）: %d 个分量，涉及格 %s"
                    % (len(floating), sorted({wboxes[c[0]][2] for c in floating})[:6]))

    stats = dict(size=[sx, sy, sz], total=sx * sy * sz, n_solid=len(solid), n_components=n_comp,
                 n_boxes=n, n_edges=n_edges, n_geo_components=len(comps),
                 n_geo_floating=len(floating), cells_grounded=cells_grounded,
                 roles={r: [list(p) for p in v] for r, v in role_cells.items()},
                 pid_cnt=dict(collections.Counter(c["pid"] for c in cells.values() if "pid" in c)))
    report = dict(ok=not errs, errors=errs, warns=warns, stats=stats)
    return errs, cells, report


# ═══════════════════════════════════════════════════════════════════════════
# 渲染
# ═══════════════════════════════════════════════════════════════════════════
_TEX_CACHE = {}


def _grid_to_tex(g):
    arr = np.zeros((16, 16, 4), dtype=np.float32)
    for y in range(16):
        for x in range(16):
            c = g[y][x]
            arr[y, x] = (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255.0)
    return arr


def tex_named(name):
    key = ("n", name)
    if key not in _TEX_CACHE:
        p = os.path.join(SRC_TEX, name + ".png")
        assert os.path.isfile(p), "缺贴图: " + p
        _TEX_CACHE[key] = R.to_tex(Image.open(p).convert("RGBA"))
    return _TEX_CACHE[key]


VANILLA_JAR = os.path.join(ROOT, "build", "moddev", "artifacts",
                           "neoforge-21.1.250-client-extra-aka-minecraft-resources.jar")


def tex_vanilla_bricks():
    """原版 minecraft:block/bricks 贴图（直接从 1.21.1 资源 jar 读取 assets/minecraft/textures/block/bricks.png）。"""
    key = ("vanilla", "minecraft:bricks")
    if key not in _TEX_CACHE:
        import io as _io
        import zipfile
        with zipfile.ZipFile(VANILLA_JAR) as z:
            data = z.read("assets/minecraft/textures/block/bricks.png")
        _TEX_CACHE[key] = R.to_tex(Image.open(_io.BytesIO(data)).convert("RGBA"))
    return _TEX_CACHE[key]


def tex_heat():
    key = ("heat",)
    if key not in _TEX_CACHE:
        tm = kit.ramp_tm("dark")
        faces = {}
        g = kit.G("e")
        for r in range(16):
            for c in range(16):
                if 2 <= r <= 13 and 2 <= c <= 13:
                    g[r][c] = "2" if ((r + c) % 4) < 2 else "3"
        faces["up"] = kit._hx(g, tm)
        g = kit.G("e")
        kit.F(g, 2, 13, 5, 5, "m"); kit.F(g, 2, 13, 10, 10, "m")
        kit.F(g, 3, 12, 6, 7, "1"); kit.F(g, 3, 12, 11, 12, "1")
        faces["north"] = faces["south"] = faces["east"] = faces["west"] = kit._hx(g, tm)
        g = kit.G("e"); kit.F(g, 4, 11, 4, 11, "m")
        faces["down"] = kit._hx(g, tm)
        _TEX_CACHE[key] = {f: _grid_to_tex(faces[f]) for f in FACES}
    return _TEX_CACHE[key]


def tex_kit(pid, fin, face, mask, shape="straight"):
    key = ("k", pid, fin, face, mask, shape)
    if key not in _TEX_CACHE:
        _TEX_CACHE[key] = _grid_to_tex(kit.face(pid, fin, face, mask, shape))
    return _TEX_CACHE[key]


def tex_sp(p, face, mask, shape=None, rot=0):
    key = ("s", p["pid"], shape, rot, face, mask)
    if key not in _TEX_CACHE:
        r = rot % 4
        if r:
            cf, tf = SP_ROT_FACE[r][face]
            g = _sgrid(sp_raw_faces(p, shape)[cf], tf)
            if face in p["conn"]:
                kit.dirfree_border(g, kit.ramp_tm(p.get("border_pal", "steel")), mask & 15)
                g = kit._fix_iso_hex(g)
        else:
            raw = sp_raw_faces(p, shape)[face]
            if face in p["conn"]:
                g = [list(rr) for rr in raw]
                kit.dirfree_border(g, kit.ramp_tm(p.get("border_pal", "steel")), mask & 15)
                g = kit._fix_iso_hex(g)
            else:
                g = raw
        _TEX_CACHE[key] = _grid_to_tex(g)
    return _TEX_CACHE[key]


def _face_uv_rect(b, face):
    x0, y0, z0, x1, y1, z1 = b
    if face == "north":
        return (x0, 16 - y1, x1, 16 - y0)
    if face == "south":
        return (16 - x1, 16 - y1, 16 - x0, 16 - y0)
    if face == "west":
        return (z0, 16 - y1, z1, 16 - y0)
    if face == "east":
        return (16 - z1, 16 - y1, 16 - z0, 16 - y0)
    if face == "up":
        return (x0, z0, x1, z1)
    return (x0, 16 - z1, x1, 16 - z0)


def _covered(boxes, self_i, face, b):
    x0, y0, z0, x1, y1, z1 = b
    if face == "north":
        plane, axis, sign = z0, 2, -1; r1, r2 = (x0, x1), (y0, y1)
    elif face == "south":
        plane, axis, sign = z1, 2, 1; r1, r2 = (x0, x1), (y0, y1)
    elif face == "west":
        plane, axis, sign = x0, 0, -1; r1, r2 = (z0, z1), (y0, y1)
    elif face == "east":
        plane, axis, sign = x1, 0, 1; r1, r2 = (z0, z1), (y0, y1)
    elif face == "down":
        plane, axis, sign = y0, 1, -1; r1, r2 = (x0, x1), (z0, z1)
    else:
        plane, axis, sign = y1, 1, 1; r1, r2 = (x0, x1), (z0, z1)
    w = r1[1] - r1[0]
    h = r2[1] - r2[0]
    grid = [[False] * h for _ in range(w)]
    for j, ob in enumerate(boxes):
        if j == self_i:
            continue
        lo, hi = ob[axis], ob[axis + 3]
        blocks = (lo <= plane < hi) if sign > 0 else (hi >= plane > lo)
        if not blocks:
            continue
        if axis == 2:
            o1, o2 = (ob[0], ob[3]), (ob[1], ob[4])
        elif axis == 0:
            o1, o2 = (ob[2], ob[5]), (ob[1], ob[4])
        else:
            o1, o2 = (ob[0], ob[3]), (ob[2], ob[5])
        a0, a1 = max(o1[0], r1[0]), min(o1[1], r1[1])
        b0, b1 = max(o2[0], r2[0]), min(o2[1], r2[1])
        for u in range(a0, a1):
            for v in range(b0, b1):
                grid[u - r1[0]][v - r2[0]] = True
    return all(all(col) for col in grid)


def _quad_tris(tris, tid, pts, uvs, face):
    sh = R.SHADE[face]
    for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
        tris.append({"p": [pts[a], pts[b], pts[c]], "uv": [uvs[a], uvs[b], uvs[c]],
                     "shade": sh, "tex": tid})


def port_tex_name(bid, facing_str, world_face):
    if world_face == facing_str:
        return "v4p_%s_north" % bid
    if world_face == OPP[facing_str]:
        return "v4p_%s_south" % bid
    if world_face in PERP[facing_str]:
        return "v4p_%s_east" % bid
    return "v4p_%s_%s" % (bid, world_face)


def console_tex_name(facing_str, world_face):
    if world_face == facing_str:
        return "v4_console_front"
    if world_face == OPP[facing_str]:
        return "v4_console_back"
    if world_face in PERP[facing_str]:
        return "v4_console_side"
    if world_face == "up":
        return "v4_console_top"
    return "v4_console_bottom"


def build_scene(cells, SP):
    SPART = {p["pid"]: p for p in SP}
    if any(c.get("kind") == "kit" and c.get("pid") == "foldroof" and "shape" not in c
           for c in cells.values()):
        assign_dg_shapes(cells)
    if any(c.get("kind") == "special" and SPART.get(c["pid"], {}).get("shape_boxes") and "shape" not in c
           for c in cells.values()):
        assign_special_shapes(cells, SPART)
    texs, idx = [], {}

    def tid_of(key, loader):
        if key not in idx:
            idx[key] = len(texs)
            texs.append(loader())
        return idx[key]

    tris = []
    for (x, y, z), c in sorted(cells.items()):
        if c["kind"] in ("port", "console", "heat", "gc", "vanilla"):
            for face in FACES:
                nx, ny, nz = FACE_N[face]
                if (x + nx, y + ny, z + nz) in cells:
                    continue
                if c["kind"] == "vanilla":
                    tid = tid_of(("vanilla", "bricks"), tex_vanilla_bricks)
                elif c["kind"] == "port":
                    nm = port_tex_name(c["bid"], c["facing_str"], face)
                    tid = tid_of(("n", nm), lambda n=nm: tex_named(n))
                elif c["kind"] == "console":
                    nm = console_tex_name(c["facing_str"], face)
                    tid = tid_of(("n", nm), lambda n=nm: tex_named(n))
                elif c["kind"] == "heat":
                    tid = tid_of(("heat", face), lambda fc=face: tex_heat()[fc])
                else:
                    tid = tid_of(("n", "gas_chamber"), lambda: tex_named("gas_chamber"))
                frm = (x * 16.0, y * 16.0, z * 16.0)
                to = ((x + 1) * 16.0, (y + 1) * 16.0, (z + 1) * 16.0)
                pts = R._corners(frm, to, face)
                uvs = [(0.0, 0.0), (16.0, 0.0), (16.0, 16.0), (0.0, 16.0)]
                _quad_tris(tris, tid, pts, uvs, face)
        else:
            p = ALLPART_GET(c, SPART)
            pid = c["pid"]
            f = c.get("facing", 0)
            shape = c.get("shape", "straight") if (c["kind"] == "kit" and p.get("shape_boxes")) else "straight"
            if c["kind"] == "kit":
                boxes = kit.part_boxes(pid, shape)
            elif p.get("shape_boxes"):
                # canonical 盒表 → 模型本地位形按 (世界 shape_rot - facing) 预旋；
                # 下面再 rot_pt(..., f) 旋到世界 ⇒ 总旋转恒为世界 shape_rot（任意 facing 一致）。
                boxes = sp_shape_boxes(p, c.get("shape", "single"),
                                       (c.get("shape_rot", 0) - f) % 4)
            else:
                boxes = p["boxes"]
            conn = p["conn"]
            for bi, b in enumerate(boxes):
                for face in FACES:
                    if _covered(boxes, bi, face, b):
                        continue
                    nx, ny, nz = FACE_N[face]
                    onb = ((face == "north" and b[2] == 0) or (face == "south" and b[5] == 16) or
                           (face == "west" and b[0] == 0) or (face == "east" and b[3] == 16) or
                           (face == "down" and b[1] == 0) or (face == "up" and b[4] == 16))
                    if onb:
                        wd = rot_dir((nx, ny, nz), f)
                        if (x + wd[0], y + wd[1], z + wd[2]) in cells:
                            continue
                    mask = 0
                    if face in conn:
                        for bit, (dx, dy, dz) in zip((1, 2, 4, 8), kit.FACE_DIRS[face]):
                            if conn[face] == "x" and bit in (1, 2):
                                continue
                            wd = rot_dir((dx, dy, dz), f)
                            nb = cells.get((x + wd[0], y + wd[1], z + wd[2]))
                            if nb is not None and nb.get("pid") == pid and nb.get("kind") == c["kind"]:
                                if c["kind"] == "kit" and p.get("fins") and nb.get("fin") != c.get("fin"):
                                    continue
                                mask |= bit
                    if c["kind"] == "kit":
                        tid = tid_of(("k", pid, c["fin"], shape, face, mask),
                                     lambda p_=pid, fi=c["fin"], fc=face, m=mask, sh=shape: tex_kit(p_, fi, fc, m, sh))
                    else:
                        if p.get("shape_boxes"):
                            shp = c.get("shape", "single")
                            rt = (c.get("shape_rot", 0) - f) % 4
                        else:
                            shp = None; rt = 0
                        tid = tid_of(("s", pid, shp, rt, face, mask),
                                     lambda p_=p, fc=face, m=mask, sh=shp, rr=rt: tex_sp(p_, fc, m, sh, rr))
                    frm = (float(b[0]), float(b[1]), float(b[2]))
                    to = (float(b[3]), float(b[4]), float(b[5]))
                    pts = R._corners(frm, to, face)
                    rect = _face_uv_rect(b, face)
                    uvs = R._uv_corners(rect, 0)
                    pts_w = []
                    for pp in pts:
                        q = rot_pt(pp, f) if f else pp
                        pts_w.append((q[0] + x * 16.0, q[1] + y * 16.0, q[2] + z * 16.0))
                    _quad_tris(tris, tid, pts_w, uvs, face)
    return texs, tris


def ALLPART_GET(c, SPART):
    if c["kind"] == "kit":
        return kit.PART[c["pid"]]
    return SPART[c["pid"]]


def render_cells(cells, SP, size, az=45.0, el=26.0, W=640, margin=0.88):
    sx, sy, sz = size
    texs, tris = build_scene(cells, SP)
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=BG, center=center, fit=fit, margin=margin)


# ═══════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════
def run(mid, do_render=True):
    work = os.path.normpath(os.path.join(HERE, "..", "_work", mid))
    mj = os.path.join(work, "machine.json")
    if not os.path.isfile(mj):
        print("找不到 %s" % mj)
        return 2
    machine = json.load(open(mj, encoding="utf-8"))
    if machine.get("id") != mid:
        print("machine.json 的 id %r != 目录名 %r" % (machine.get("id"), mid))
        return 2
    SP = load_special(mid)
    errs = validate_special(SP)
    kerr = kit.validate_geometry()
    errs += kerr
    errs2, cells, report = validate(machine, SP)
    errs += errs2
    outdir = os.path.join(work, "out")
    os.makedirs(outdir, exist_ok=True)
    summary = {
        "id": mid, "zh": machine.get("zh", mid), "en": machine.get("en", ""),
        "pitch": machine.get("pitch", ""), "notes": machine.get("notes", ""),
        "signature": machine.get("signature", ""), "palette": machine.get("palette", ""),
        "roles": machine.get("roles", []), "layout": machine.get("layout", ""),
        "special_parts": [{"pid": p["pid"], "token": p["token"], "zh": p.get("zh", ""),
                           "en": p.get("en", ""), "boxes": p["boxes"], "desc": p.get("desc", "")} for p in SP],
    }
    if errs:
        summary.update({"ok": False, "errors": errs, "warns": report.get("warns", []),
                        "stats": report.get("stats", {})})
        json.dump(summary, open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("校验失败 (%d):" % len(errs))
        for e in errs:
            print("  -", e)
        return 1
    st = report["stats"]
    sx, sy, sz = st["size"]
    lines = []
    lines.append("OK %s「%s」 %d×%d×%d  非空气 %d/%d  造型件 %d 格  盒子 %d  接触边 %d  几何分量 %d（悬空 0）"
                 % (mid, summary["zh"], sx, sy, sz, st["n_solid"], st["total"],
                    sum(v for k, v in st["pid_cnt"].items()), st["n_boxes"], st["n_edges"], st["n_geo_components"]))
    for r in ("CONTROLLER",) + ALL_ROLES:
        if r in st["roles"]:
            lines.append("  %-12s %s" % (r, st["roles"][r]))
    if report.get("warns"):
        for w in report["warns"]:
            lines.append("  ⚠ " + w)
    views = {}
    if do_render:
        main_im = render_cells(cells, SP, (sx, sy, sz), az=45.0, el=26.0, W=640)
        back_im = render_cells(cells, SP, (sx, sy, sz), az=135.0, el=22.0, W=640)
        p1 = os.path.join(outdir, "%s_main.png" % mid)
        p2 = os.path.join(outdir, "%s_back.png" % mid)
        main_im.save(p1)
        back_im.save(p2)
        views = {"main": os.path.relpath(p1, os.path.join(HERE, "..")).replace("\\", "/"),
                 "back": os.path.relpath(p2, os.path.join(HERE, "..")).replace("\\", "/")}
        lines.append("  渲染: %s / %s" % (views["main"], views["back"]))
    summary.update({"ok": True, "errors": [], "warns": report.get("warns", []), "stats": st, "views": views})
    json.dump(summary, open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("用法: python render.py <mid> [--check]")
        raise SystemExit(2)
    rc = run(args[0], do_render=("--check" not in sys.argv))
    raise SystemExit(rc)
