# -*- coding: utf-8 -*-
"""
工具/audit_machines_visual.py —— 23 台多方块机器的**只读**视觉审计 + 3D 预览渲染。

数据源（只读）：
  src/main/java/.../multiblock/MachineSpecsLibrary.java   22 台生成布局
  src/main/java/.../multiblock/MachineSpecs.java          磁压机 pilot
  src/main/resources/assets/unit_operations/models/block/*.json  真实 block 模型
  src/main/resources/assets/unit_operations/textures/block/*.png

产物（只写这两个地方）：
  预览/23台视觉审计-20261126/index.html     单文件报告（base64 内嵌，0 外链）
  预览/23台视觉审计-20261126/_audit.json    机读结果
  预览/23台视觉审计-20261126/_notes.md      给后续修复 agent 的要点

跑法：
  python 工具/audit_machines_visual.py            # 全量（含渲染）
  python 工具/audit_machines_visual.py --analyze  # 只算不渲染（调试用）
"""
import base64
import io
import json
import math
import os
import re
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import machine_render as R  # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODELS = os.path.join(ASSETS, "models", "block")
TEX = os.path.join(ASSETS, "textures", "block")
OUT = os.path.join(ROOT, "预览", "23台视觉审计-20261126")

LIB = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                   "multiblock", "MachineSpecsLibrary.java")
PILOT = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                     "multiblock", "MachineSpecs.java")
GENERIC_PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")

FACING = {"NORTH": 0, "EAST": 1, "SOUTH": 2, "WEST": 3}
DIRS = {0: (0, 0, -1), 1: (1, 0, 0), 2: (0, 0, 1), 3: (-1, 0, 0)}  # N E S W
PALETTES = ("clean", "neutral", "steel")


# ───────────────────────────── 1. 解析 spec ─────────────────────────────
CELL_RE = re.compile(
    r'cells\[(\d+)\]\s*=\s*cell\("([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\)')
MULTI_RE = re.compile(
    r'cells\[(\d+)\]\s*=\s*new MachineCell\(new String\[\]\{([^}]*)\},\s*'
    r'(-?\d+),\s*MachineRole\.(\w+),\s*(true|false)\)')
RET_RE = re.compile(
    r'return new MachineSpec\("(\w+)",\s*(\d+),\s*(\d+),\s*(\d+),'
    r'\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*cells\);')
BUILD_RE = re.compile(r'private static MachineSpec build_(\w+)\(\)\s*\{')


def parse_library():
    src = open(LIB, encoding="utf-8").read()
    specs = []
    starts = [(m.start(), m.group(1)) for m in BUILD_RE.finditer(src)]
    for idx, (pos, _name) in enumerate(starts):
        end = starts[idx + 1][0] if idx + 1 < len(starts) else len(src)
        chunk = src[pos:end]
        ret = RET_RE.search(chunk)
        if not ret:
            raise RuntimeError("找不到 return MachineSpec: " + chunk[:80])
        mid, sx, sy, sz, cx, cy, cz, amf = ret.groups()
        sx, sy, sz, cx, cy, cz, amf = map(int, (sx, sy, sz, cx, cy, cz, amf))
        cells = {}
        for m in CELL_RE.finditer(chunk):
            ci, bid, facing, role = m.groups()
            cells[int(ci)] = (bid, int(facing), role, [bid])
        for m in MULTI_RE.finditer(chunk):
            ci, ids, facing, role, _ign = m.groups()
            idl = [s.strip().strip('"') for s in ids.split(",") if s.strip()]
            cells[int(ci)] = (idl[0], int(facing), role, idl)
        assert len(cells) == sx * sy * sz, (mid, len(cells), sx * sy * sz)
        specs.append({
            "id": mid, "sizeX": sx, "sizeY": sy, "sizeZ": sz,
            "controller": [cx, cy, cz], "authoredMachineFacing": amf,
            "cells_flat": [cells[i] for i in range(sx * sy * sz)],
            "source": "MachineSpecsLibrary",
        })
    return specs


PILOT_CONST_RE = re.compile(r'public static final String (\w+_ID)\s*=\s*"([^"]+)";')


def parse_pilot():
    src = open(PILOT, encoding="utf-8").read()
    consts = dict(PILOT_CONST_RE.findall(src))
    start = src.index("private static MachineSpec buildMagneticPress()")
    end = src.index("return new MachineSpec(", start)
    chunk = src[start:end + 300]
    body = chunk[:chunk.index("return new")]
    cells = []
    for line in body.splitlines():
        line = line.strip()
        m = re.search(r'cells\.add\((.*)\);\s*(//(.*))?$', line)
        if not m:
            continue
        call = m.group(1).strip()
        if call == "air()":
            cells.append(("minecraft:air", -1, "AIR"))
            continue
        bm = re.search(r'block\((\w+),\s*MachineRole\.(\w+)(?:,\s*MachineSpec\.(\w+))?\)', call)
        if not bm:
            continue
        cid, role, fac = bm.groups()
        bid = consts.get(cid, cid)
        facing = FACING.get(fac, -1) if fac else -1
        cells.append((bid, facing, role, [bid]))
    ret = re.search(
        r'"magnetic_press",\s*(\d+),\s*(\d+),\s*(\d+),\s*'
        r'(\d+),\s*(\d+),\s*(\d+),\s*MachineSpec\.(\w+),',
        re.sub(r"//[^\n]*", "", src[start:]), re.S)
    sx, sy, sz, cx, cy, cz, amf = ret.groups()
    mid = "magnetic_press"
    return {
        "id": mid, "sizeX": int(sx), "sizeY": int(sy), "sizeZ": int(sz),
        "controller": [int(cx), int(cy), int(cz)],
        "authoredMachineFacing": FACING[amf],
        "cells_flat": cells, "source": "MachineSpecs",
    }


def load_meta():
    s = open(GENERIC_PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    d, _ = json.JSONDecoder().raw_decode(s[i:])
    g = d["generic"]
    return {m: {"name": v.get("name", m), "dims": v.get("dims"),
                "core": v.get("core"), "corePart": v.get("corePart")}
            for m, v in g["perMachine"].items()}


# ───────────────────────── 2. 模型 / 贴图 / 盒表 ─────────────────────────
MODEL_CACHE = {}
TEX_CACHE = {}
EXT_SUBST = {
    "create:industrial_iron_block": "machine_g04_clean",
    "create:andesite_casing": "machine_g17_clean",
    "minecraft:glass": "machine_g22_clean",
}


def model_exists(bid):
    if bid in EXT_SUBST:
        return True
    return os.path.exists(os.path.join(MODELS, model_name_for(bid) + ".json"))


def pick_render_bid(entry):
    for cand in entry[3]:
        if model_exists(cand):
            return cand
    return entry[0]


def model_name_for(bid, palette="clean"):
    """id -> 模型文件名（不含 .json）。"""
    short = bid.split(":")[-1]
    if bid in EXT_SUBST:
        return EXT_SUBST[bid]
    if short.startswith("machine_g") and re.match(r"machine_g\d\d$", short):
        return "%s_%s" % (short, palette)
    if short.startswith("machine_console_"):
        return "machine_console_clean"
    return short


def load_model(bid, palette="clean"):
    name = model_name_for(bid, palette)
    key = (name, palette)
    if key in MODEL_CACHE:
        return MODEL_CACHE[key]
    path = os.path.join(MODELS, name + ".json")
    if not os.path.exists(path):
        # 尝试 palette 变体
        for p in PALETTES:
            alt = os.path.join(MODELS, "%s_%s.json" % (name, p))
            if os.path.exists(alt):
                path = alt
                break
    if not os.path.exists(path):
        m = {"elements": [{"from": [0, 0, 0], "to": [16, 16, 16]}], "textures": {},
             "_missing": True}
        MODEL_CACHE[key] = m
        return m
    m = json.load(open(path, encoding="utf-8"))
    m["_file"] = os.path.basename(path)
    MODEL_CACHE[key] = m
    return m


def model_boxes(m):
    return [(tuple(float(v) for v in e["from"]), tuple(float(v) for v in e["to"]))
            for e in m.get("elements", [])]


def load_tex(path, fallback=(150, 120, 100)):
    if path in TEX_CACHE:
        return TEX_CACHE[path]
    full = os.path.join(TEX, path + ".png")
    if not os.path.exists(full):
        im = Image.new("RGBA", (16, 16), fallback + (255,))
    else:
        im = Image.open(full).convert("RGBA")
    a = R.to_tex(im)
    TEX_CACHE[path] = a
    return a


def model_tris_at(bid, cell_xyz, facing, default_tex_key="clean"):
    """模型三角面：先按 facing 旋转（0..3），再平移到格坐标。"""
    m = load_model(bid)
    boxes = m.get("elements", [])
    # 贴图表：face texture -> path
    texmap = {}
    texs = []
    for name, ref in (m.get("textures") or {}).items():
        if name == "particle" or ref is None:
            continue
        p = ref.split(":")[-1].replace("/", "/")
        if ":" in ref:
            p = ref.split(":", 1)[1]
        # "block/xxx" -> "xxx"
        if p.startswith("block/"):
            p = p[6:]
        key = len(texs)
        texs.append(load_tex(p))
        texmap[name] = key
    if not texs:
        texs.append(load_tex("__flat", (150, 120, 100)))
        default_key = 0
    else:
        default_key = 0
    ox, oy, oz = cell_xyz
    tris = []
    for e in boxes:
        frm = e["from"]
        to = e["to"]
        faces = e.get("faces") or {f: {"texture": "#missing"} for f in
                                   ("north", "south", "east", "west", "up", "down")}
        for face, spec in faces.items():
            ref = spec.get("texture", "#missing")
            key = texmap.get(ref.lstrip("#"), default_key)
            uv = spec.get("uv") or [0, 0, 16, 16]
            rot = spec.get("rotation", 0)
            rect = (uv[0], uv[1], uv[2], uv[3])
            # 旋转盒（绕 (8,8,8)）
            f2, t2 = rotate_box(frm, to, facing)
            f2 = (f2[0] + ox * 16, f2[1] + oy * 16, f2[2] + oz * 16)
            t2 = (t2[0] + ox * 16, t2[1] + oy * 16, t2[2] + oz * 16)
            p = R._corners(f2, t2, face)
            uvc = R._uv_corners(rect, rot)
            sh = R.SHADE[face]
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [p[a], p[b], p[c]],
                             "uv": [uvc[a], uvc[b], uvc[c]],
                             "shade": sh, "tex": key})
    return tris, texs


def rotate_box(frm, to, facing):
    """绕格中心 (8,8,8) 顺时针旋转 facing*90°：x' = 16-z, z' = x。"""
    if facing in (0, -1):
        return list(frm), list(to)
    pts = [tuple(frm), tuple(to)]
    for _ in range(facing % 4):
        pts = [(16 - p[2], p[1], p[0]) for p in pts]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]


# ───────────────────────────── 3. 几何审计 ─────────────────────────────
def cell_xyz(spec, idx):
    sx, sz = spec["sizeX"], spec["sizeZ"]
    return idx % sx, idx // (sx * sz), (idx // sx) % sz


def is_solid(entry):
    bid, facing, role = entry[0], entry[1], entry[2]
    return role not in ("AIR", "IGNORED") and bid != "minecraft:air"


def boxes_world(spec, idx):
    bid, facing, role = spec["cells_flat"][idx][:3]
    if not is_solid(spec["cells_flat"][idx]):
        return []
    m = load_model(bid)
    bx = model_boxes(m)
    x, y, z = cell_xyz(spec, idx)
    out = []
    for frm, to in bx:
        f2, t2 = rotate_box(frm, to, facing if facing >= 0 else 0)
        out.append((f2[0] + x * 16, f2[1] + y * 16, f2[2] + z * 16,
                    t2[0] + x * 16, t2[1] + y * 16, t2[2] + z * 16))
    return out


def box_gap(a, b):
    """两个世界 AABB 的切比雪夫距离（<0 表示重叠量）。"""
    ds = []
    for i in range(3):
        amin, amax = a[i], a[i + 3]
        bmin, bmax = b[i], b[i + 3]
        if amax < bmin:
            ds.append(bmin - amax)
        elif bmax < amin:
            ds.append(amin - bmax)
        else:
            ds.append(0.0)
    return max(ds)


def box_overlap_vol(a, b):
    v = 1.0
    for i in range(3):
        ov = min(a[i + 3], b[i + 3]) - max(a[i], b[i])
        if ov <= 0:
            return 0.0
        v *= ov
    return v


def material_family(rgb):
    r, g, b = rgb
    mx, mn = max(rgb), min(rgb)
    mean = sum(rgb) / 3
    if mx - mn < 22 and mean < 70:
        return "深灰/石墨"
    if mx - mn < 30 and mean >= 150:
        return "白漆/浅灰"
    if b >= r and b >= g and (b - min(r, g)) > 12:
        return "蓝/玻璃"
    if g >= r and g >= b and (g - min(r, b)) > 8:
        return "绿/化学"
    if r > b + 18 and r > g + 8:
        return "砖红/铜" if g < r * 0.72 else "黄铜/金"
    return "钢灰"


def shape_color(bid):
    mdl = load_model(bid)
    els = mdl.get("elements", [])
    if not els:
        return (128, 128, 128)
    def v(e):
        f, t = e["from"], e["to"]
        return max(1.0, (t[0] - f[0]) * (t[1] - f[1]) * (t[2] - f[2]))
    e = max(els, key=v)
    faces = e.get("faces") or {}
    if not faces:
        return (128, 128, 128)
    ref = next(iter(faces.values())).get("texture", "#missing").lstrip("#")
    tex = (mdl.get("textures") or {}).get(ref) or (mdl.get("textures") or {}).get("particle")
    if not tex:
        return (128, 128, 128)
    p = tex.split(":", 1)[1] if ":" in tex else tex
    if p.startswith("block/"):
        p = p[6:]
    a = load_tex(p)
    return tuple(float(x) for x in a[:, :, :3].mean(axis=(0, 1)))


def analyze(spec, meta):
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    cells = spec["cells_flat"]
    n = len(cells)
    findings = []
    shape_info = load_shape_info()
    BOX = {i: boxes_world(spec, i) for i in range(n)
           if is_solid(cells[i])}

    def add(code, sev, idx, msg, extra=None):
        x, y, z = cell_xyz(spec, idx) if idx is not None and idx >= 0 else (None, None, None)
        f = {"code": code, "severity": sev, "cell": idx,
             "xyz": [x, y, z] if x is not None else None, "msg": msg}
        if extra:
            f.update(extra)
        findings.append(f)

    def nb_idx(x, y, z, d):
        nx, ny, nz = x + d[0], y + d[1], z + d[2]
        if 0 <= nx < sx and 0 <= ny < sy and 0 <= nz < sz:
            return (ny * sz + nz) * sx + nx
        return -1

    # 统计
    solid_idx = [i for i in range(n) if is_solid(cells[i])]
    air_idx = [i for i in range(n) if cells[i][2] == "AIR"]
    stats = {
        "cells": n, "solid": len(solid_idx), "air": len(air_idx),
        "airRatio": round(len(air_idx) / n, 3),
        "roles": {}, "shapes": {},
    }
    for i in solid_idx:
        stats["roles"][cells[i][2]] = stats["roles"].get(cells[i][2], 0) + 1
        s = cells[i][0].split(":")[-1]
        stats["shapes"][s] = stats["shapes"].get(s, 0) + 1
    stats["surfaceSolid"] = sum(1 for i in solid_idx
                                if x_on_surface(cell_xyz(spec, i), sx, sy, sz))
    stats["core"] = stats["roles"].get("CORE", 0)
    stats["glass"] = stats["roles"].get("GLASS", 0)
    stats["volumeRatio"] = round(len(solid_idx) / max(1, n), 3)

    # ── 3.1 严格悬空：6 邻没有任何非 AIR ──
    for i in solid_idx:
        x, y, z = cell_xyz(spec, i)
        nbs = [nb_idx(x, y, z, d) for d in DIRS_V]
        if not any(j >= 0 and is_solid(cells[j]) for j in nbs):
            add("FLOATING", "P0", i,
                "该格 6 邻没有任何非 AIR 方块（完全悬空）",
                {"block": cells[i][0], "role": cells[i][2]})

    # ── 3.2 相邻对：穿插 / 接缝 / 悬空装饰 ──
    # 口径：只看「面对面」的盒对（另两轴投影重叠 >= 0.5px），取法向最小间隙。
    # 这样晶锭/卡盘底下真正的支撑面才算数，不会被旁边角柱的近距离骗过去。
    seams = []
    penetrations = []
    for i in solid_idx:
        x, y, z = cell_xyz(spec, i)
        for axis, d in ((0, (1, 0, 0)), (1, (0, 1, 0)), (2, (0, 0, 1))):
            j = nb_idx(x, y, z, d)
            if j < 0 or not is_solid(cells[j]):
                continue
            ks = {shape_key(cells[i][0]), shape_key(cells[j][0])}
            if axis != 1 and ks <= SPAN_SHAPES:
                continue
            if axis == 1 and ks & SPAN_SHAPES:
                continue
            A, B = BOX[i], BOX[j]
            best = None
            pen = 0.0
            for a in A:
                for b in B:
                    cross_ok = True
                    for k in range(3):
                        if k == axis:
                            continue
                        if min(a[k + 3], b[k + 3]) - max(a[k], b[k]) <= 0.5:
                            cross_ok = False
                            break
                    if not cross_ok:
                        continue
                    normal = b[axis] - a[axis + 3]
                    if normal < 0:
                        pen = max(pen, -normal)
                    if best is None or normal < best:
                        best = normal
            if pen > 0.05:
                penetrations.append((round(pen, 2), i, j, axis))
            if best is not None and best > 1.5:
                seams.append((round(best, 2), i, j, axis))

    for pen, i, j, axis in sorted(penetrations, reverse=True):
        ax = "XYZ"[axis]
        add("PENETRATION", "P1", i,
            "与相邻格 %s 的模型沿 %s 轴互相穿插 %.2fpx（同一世界坐标重叠，实机会闪烁/破面）"
            % (xyz_str(spec, j), ax, pen),
            {"other": j, "otherXyz": list(cell_xyz(spec, j)), "penetration": pen,
             "block": cells[i][0], "otherBlock": cells[j][0]})

    seams.sort(reverse=True)
    kept_pairs = {}
    for g, i, j, axis in seams:
        key = tuple(sorted([shape_key(cells[i][0]), shape_key(cells[j][0])])) + (axis,)
        if key in kept_pairs:
            continue
        kept_pairs[key] = (g, i, j, axis)
    for key, (g, i, j, axis) in sorted(kept_pairs.items(), key=lambda kv: -kv[1][0])[:8]:
        core_above = (axis == 1 and cells[j][2] == "CORE")
        # 上方格除“下方那一格”外还有没有侧面/顶部支撑
        jx, jy, jz = cell_xyz(spec, j)
        support = 0
        for sd in DIRS_V:
            v = nb_idx(jx, jy, jz, sd)
            if v >= 0 and v != i and is_solid(cells[v]):
                support += 1
        if core_above and g >= 2.0:
            sev = "P0"
        elif g >= 8.0 and support == 0:
            sev = "P1"
        else:
            sev = "P2"
        kind = ("上下层脱开" if axis == 1 else
                "前后层脱开" if axis == 2 else "左右层脱开")
        add("SEAM_GAP", sev, i,
            "与相邻格 %s（%s）的模型最小间隙 %.2fpx（%s，可见漏缝/装饰件悬空；若靠侧面固定则是悬臂）"
            % (xyz_str(spec, j), short_id(cells[j][0]), g, kind),
            {"other": j, "otherXyz": list(cell_xyz(spec, j)), "gap": g,
             "block": cells[i][0], "otherBlock": cells[j][0]})
    stats["worstSeam"] = round(seams[0][0], 2) if seams else 0.0
    stats["seamCount"] = len(kept_pairs)

    # ── 3.3 端口 / 控制器：朝内、被埋、离表面 ──
    for i in solid_idx:
        bid, facing, role = cells[i][:3]
        if role not in ("ITEM_IN", "ITEM_OUT", "FE", "STRESS", "CONTROLLER",
                        "FLUID_IN", "FLUID_OUT", "GAS", "HEAT"):
            continue
        x, y, z = cell_xyz(spec, i)
        if not x_on_surface((x, y, z), sx, sy, sz):
            add("PORT_OFF_SURFACE", "P1", i,
                "端口/控制器格不在包围盒表面（被结构包住）", {"role": role})
        if facing < 0:
            add("PORT_NO_FACING", "P2", i,
                "端口没有 authoredFacing，无法判断朝向（建模/蓝图无法复现）", {"role": role})
            continue
        d = DIRS[facing]
        j = nb_idx(x, y, z, d)
        if j >= 0 and is_solid(cells[j]):
            add("PORT_BURIED", "P0", i,
                "朝%s的端口正面被相邻格 %s（%s）挡住 —— 外部接不上" %
                (face_name(facing), xyz_str(spec, j), short_id(cells[j][0])),
                {"role": role, "block": bid, "face": facing, "blockedBy": j})
        elif j >= 0:
            add("PORT_INTERNAL", "P1", i,
                "朝%s的端口正面是一格内部空气，不在机器外表面" %
                face_name(facing), {"role": role, "face": facing})

    # ── 3.4 核心封闭（按连通块聚合） ──
    core_ids = [i for i in solid_idx if cells[i][2] == "CORE"]
    seen = set()
    for c in core_ids:
        if c in seen:
            continue
        comp = []
        stack = [c]
        seen.add(c)
        while stack:
            u = stack.pop()
            comp.append(u)
            ux, uy, uz = cell_xyz(spec, u)
            for d in DIRS_V:
                v = nb_idx(ux, uy, uz, d)
                if v >= 0 and v not in seen and cells[v][2] == "CORE":
                    seen.add(v)
                    stack.append(v)
        glass_near = False
        for u in comp:
            ux, uy, uz = cell_xyz(spec, u)
            for d in DIRS_V:
                v = nb_idx(ux, uy, uz, d)
                if v >= 0 and cells[v][2] == "GLASS":
                    glass_near = True
        if glass_near:
            continue
        open_face = False
        for u in comp:
            ux, uy, uz = cell_xyz(spec, u)
            for d in DIRS_V:
                v = nb_idx(ux, uy, uz, d)
                if v < 0 or cells[v][2] == "AIR":
                    open_face = True
        if open_face:
            continue
        sev = "P1" if len(comp) <= 2 else "P2"
        add("CORE_SEALED", sev, comp[0],
            "核心连通块 %d 格完全封闭、无玻璃观察窗（工艺过程不可见）" % len(comp),
            {"cells": [list(cell_xyz(spec, u)) for u in comp], "count": len(comp),
             "block": cells[comp[0]][0]})

    # ── 3.5 异形件朝向不受约束（前脸可能朝内） ──
    dir_report = {}
    for i in solid_idx:
        bid, facing, role = cells[i][:3]
        short = shape_key(bid)
        info = shape_info.get(short)
        if not info or facing >= 0:
            continue
        dfront = info["dirFront"]
        if dfront == 0:
            continue
        if max(info["frontSlab"], info["backSlab"]) < 20:
            continue
        x, y, z = cell_xyz(spec, i)
        inward = (dfront > 0 and z == 0) or (dfront < 0 and z == sz - 1)
        key = (short, "in" if inward else "unconstrained")
        rec = dir_report.setdefault(key, {"shape": short, "name": info["name"],
                                          "xyz": [], "dir": dfront})
        rec["xyz"].append([x, y, z])
    for (short, kind), rec in dir_report.items():
        if kind == "in":
            add("DECOR_FACES_IN", "P2", None,
                "%s（%s）的装饰面朝 %s，但被放在机器外壁的相反侧 —— 细节朝机器内部，外面只看到背面（%d 格：%s）"
                % (short, rec["name"], "+Z/南" if rec["dir"] > 0 else "-Z/北",
                   len(rec["xyz"]), fmt_xyzs(rec["xyz"])),
                {"shape": short, "xyzList": rec["xyz"]})
        else:
            add("FACING_AMBIG", "P2", None,
                "%s（%s）是前后不对称件（装饰面朝 %s），但 spec 不约束朝向 —— 玩家/蓝图放置方向不定，成品可能和设计页相反（%d 格）"
                % (short, rec["name"], "+Z/南" if rec["dir"] > 0 else "-Z/北",
                   len(rec["xyz"])),
                {"shape": short, "xyzList": rec["xyz"]})

    # ── 3.6 角色 / 形状错配 ──
    THIN = {"g07", "g09", "g19", "g25", "g26", "g28", "g29"}
    thin = {}
    for i in solid_idx:
        bid, facing, role = cells[i][:3]
        short = shape_key(bid)
        x, y, z = cell_xyz(spec, i)
        if role in ("FRAME", "SHELL") and short in THIN:
            rec = thin.setdefault((short, role), {"xyz": [], "name": shape_info.get(short, {}).get("name", short)})
            rec["xyz"].append([x, y, z])
        if role == "FRAME" and shape_key(bid) in {"g01", "g02", "g03", "g04"} and y >= sy - 1 and sy > 2:
            add("PLINTH_AS_ROOF", "P2", i,
                "顶层用「%s」当机架 —— 基座块砌到屋顶，比例/语义失真"
                % shape_info.get(shape_key(bid), {}).get("name", short), {"shape": shape_key(bid)})
    for (short, role), rec in thin.items():
        add("THIN_LOAD_BEARING", "P2", None,
            "%s（%s）被当作 %s 用了 %d 格：这是薄板/装饰/管线件，视觉上撑不起“承重”的语义（%s）"
            % (short, rec["name"], role, len(rec["xyz"]), fmt_xyzs(rec["xyz"])),
            {"shape": short, "role": role, "count": len(rec["xyz"]), "xyzList": rec["xyz"]})

    # ── 3.7 外壳破洞：外表面 AIR 格被 >=5 个实体包围 ──
    for i in air_idx:
        x, y, z = cell_xyz(spec, i)
        if not x_on_surface((x, y, z), sx, sy, sz):
            continue
        nbs = [nb_idx(x, y, z, d) for d in DIRS_V]
        solid_n = sum(1 for j in nbs if j >= 0 and is_solid(cells[j]))
        if solid_n >= 5:
            add("WALL_HOLE", "P2", i,
                "外表面留了一格空气、5 面被实体包住 —— 墙上的黑洞（是刻意开孔吗？）",
                {})

    # ── 3.8 对称度 ──
    def mirror_ratio(axis):
        same = 0
        tot = 0
        for i in solid_idx:
            x, y, z = cell_xyz(spec, i)
            if axis == 0:
                mx = sx - 1 - x
            else:
                mx = x
            mz = sz - 1 - z if axis == 2 else z
            if axis == 1:
                my = sy - 1 - y
            else:
                my = y
            j = (my * sz + mz) * sx + mx
            tot += 1
            if cells[i][0] == cells[j][0]:
                same += 1
        return round(same / max(1, tot), 3)
    stats["symX"] = mirror_ratio(0)
    stats["symZ"] = mirror_ratio(2)
    if stats["symX"] >= 0.97 and stats["symZ"] >= 0.97 and stats["solid"] >= 30:
        add("TOO_SYMMETRIC", "P2", None,
            "左右/前后完全镜像对称（%.0f%%/%.0f%%）—— 真实设备不会这么工整，像玩具"
            % (stats["symX"] * 100, stats["symZ"] * 100), {})

    # ── 3.9 完全脱离：与 6 邻的模型都 >2px（视觉上完全悬浮） ──
    detached = []
    for i in solid_idx:
        x, y, z = cell_xyz(spec, i)
        best = 99.0
        bestj = -1
        for d in DIRS_V:
            v = nb_idx(x, y, z, d)
            if v < 0 or not is_solid(cells[v]):
                continue
            g = min(box_gap(a, b) for a in BOX[i] for b in BOX[v])
            if g < best:
                best = g
                bestj = v
        if best > 2.0:
            detached.append({"xyz": [x, y, z], "block": cells[i][0],
                             "gap": round(best, 2),
                             "nearest": list(cell_xyz(spec, bestj)) if bestj >= 0 else None})
    stats["detached"] = detached
    if detached:
        add("VISUAL_DETACHED", "P2", None,
            "%d 格与 6 个相邻格的模型都脱开 >2px（最小 %.2fpx）—— 视觉上完全悬浮（%s）"
            % (len(detached), min(d["gap"] for d in detached), fmt_xyzs([d["xyz"] for d in detached])),
            {"cells": detached, "count": len(detached)})

    # ── 3.9 顶层镂空框架（空栏杆/空箱笼） ──
    roof = []
    for i in solid_idx:
        bid, facing, role = cells[i][:3]
        x, y, z = cell_xyz(spec, i)
        if y != sy - 1 or role != "FRAME":
            continue
        if shape_key(bid) not in ("g36", "g14", "g11", "g12", "g13", "g15"):
            continue
        air_h = 0
        for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
            v = nb_idx(x, y, z, d)
            if v < 0 or cells[v][2] == "AIR":
                air_h += 1
        if air_h >= 2:
            roof.append([x, y, z])
    if roof:
        add("ROOF_SKELETON", "P2", None,
            "顶层有 %d 格镂空框架（g36/g14/g11 等）—— 像给机器套了一圈空栏杆/箱笼，"
            "没有面板也没有功能（%s）" % (len(roof), fmt_xyzs(roof)),
            {"xyzList": roof, "count": len(roof),
             "block": cells[solid_idx[0]][0] if False else "unit_operations:machine_g36"})

    # ── 3.9 材质杂糅 ──
    mat = {}
    for i in solid_idx:
        fam = material_family(shape_color(cells[i][0]))
        mat[fam] = mat.get(fam, 0) + 1
    stats["materials"] = mat
    top_fam = max(mat.items(), key=lambda kv: kv[1])
    stats["topMaterial"] = top_fam[0]
    stats["topMaterialShare"] = round(top_fam[1] / max(1, len(solid_idx)), 3)
    if len(mat) >= 3 and stats["topMaterialShare"] < 0.55 and len(solid_idx) >= 25:
        add("MATERIAL_MIX", "P2", None,
            "主体材质只有 %.0f%% 是「%s」，其余分散在 %s —— 多种材质混着摆，像几台设备拼在一起"
            % (stats["topMaterialShare"] * 100, top_fam[0],
               "、".join("%s %d 格" % (k, v) for k, v in
                        sorted(mat.items(), key=lambda kv: -kv[1]) if k != top_fam[0])),
            {"materials": mat})

    # ── 3.10 盲窗：玻璃后面没有空腔/核心，只是一堵墙 ──
    blind = []
    for i in solid_idx:
        if cells[i][2] != "GLASS":
            continue
        x, y, z = cell_xyz(spec, i)
        nbs = []
        for d in DIRS_V:
            v = nb_idx(x, y, z, d)
            nbs.append(None if v < 0 else cells[v])
        if all(e is None or e[2] in ("FRAME", "SHELL", "FE", "STRESS", "ITEM_IN",
                                     "ITEM_OUT", "CONTROLLER", "HEAT", "GAS",
                                     "FLUID_IN", "FLUID_OUT")
               for e in nbs):
            blind.append([x, y, z])
    if blind:
        add("GLASS_BLIND", "P2", None,
            "%d 格玻璃背面直接是实体墙/更多玻璃，看不到任何内部工艺 —— 为了好看贴的“假窗”（%s）"
            % (len(blind), fmt_xyzs(blind)), {"xyzList": blind, "count": len(blind)})

    # ── 3.11 单点/两点支撑的外伸件（视觉悬臂） ──
    cant = []
    for i in solid_idx:
        x, y, z = cell_xyz(spec, i)
        if y == 0:
            continue
        below = nb_idx(x, y, z, (0, -1, 0))
        if below >= 0 and is_solid(cells[below]):
            continue
        nbr = [j for j in (nb_idx(x, y, z, d) for d in DIRS_V)
               if j >= 0 and is_solid(cells[j])]
        if len(nbr) <= 2:
            gap = min((box_gap(a, b) for j in nbr for a in BOX[i] for b in BOX[j]),
                      default=99.0)
            cant.append([x, y, z, round(gap, 2)])
    if cant:
        add("CANTILEVER", "P2", None,
            "%d 格外伸件下方悬空、只靠 %s 个侧面连接 —— 像焊在墙上的一小块铁皮（%s）"
            % (len(cant), "1~2", fmt_xyzs(cant)), {"xyzList": cant, "count": len(cant)})

    # ── 3.9 比例：核心/观察窗占比 ──
    if stats["core"] == 0:
        add("NO_CORE", "P1", None, "这台机器没有任何 CORE 格 —— 看不见“干活的那部分”", {})
    elif stats["solid"] >= 60 and stats["core"] <= 2:
        add("TINY_CORE", "P2", None,
            "%d 格实体里只有 %d 格核心 —— 主体是空壳，真正干活的机构太小"
            % (stats["solid"], stats["core"]), {})
    if stats["solid"] >= 50 and stats["glass"] == 0:
        add("NO_GLASS", "P2", None,
            "%d 格实体、0 格玻璃 —— 全封闭铁盒子，看不到任何内部工艺" % stats["solid"], {})

    findings.sort(key=lambda f: ({"P0": 0, "P1": 1, "P2": 2}[f["severity"]],
                                 f["code"]))
    return findings, stats, seams


def short_id(bid):
    return bid.split(":")[-1]


def shape_key(bid):
    s = bid.split(":")[-1]
    return s[8:] if s.startswith("machine_g") else s


def fmt_xyzs(xyzs):
    return ", ".join("(%d,%d,%d)" % tuple(c[:3]) for c in xyzs[:10]) + (
        " …" if len(xyzs) > 10 else "")


SPAN_SHAPES = {"g06", "g07", "g08", "g09", "g10", "g11", "g12", "g13", "g14", "g30"}

DIRS_V = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def x_on_surface(xyz, sx, sy, sz):
    x, y, z = xyz
    return x in (0, sx - 1) or y in (0, sy - 1) or z in (0, sz - 1)


def xyz_str(spec, idx):
    x, y, z = cell_xyz(spec, idx)
    return "(%d,%d,%d)" % (x, y, z)


def face_name(f):
    return ("北", "东", "南", "西")[f]


def load_shape_info():
    """36 通用形状：中文名 + 前后装饰面方向。

    dirFront: +1 = 装饰/开口朝 +Z（南，authored 正面）；-1 = 朝 -Z；0 = 前后对称。
    判据：贴近 z=13..16 与 z=0..3 的“薄片/贴面”体积；强不对称才算方向件。
    """
    s = open(GENERIC_PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    d, _ = json.JSONDecoder().raw_decode(s[i:])
    out = {}
    for sh in d["generic"]["shapes"]:
        sid = sh["id"]
        m = load_model("unit_operations:machine_" + sid)
        els = m.get("elements", [])

        def vol(e):
            frm, to = e["from"], e["to"]
            return (max(0, to[0] - frm[0]) * max(0, to[1] - frm[1])
                    * max(0, to[2] - frm[2]))

        S = sum(vol(e) for e in els if e["from"][2] >= 13.0
                and (e["to"][2] - e["from"][2]) < 3.2)
        N = sum(vol(e) for e in els if e["to"][2] <= 3.0
                and (e["to"][2] - e["from"][2]) < 3.2)
        dfront = 0
        if S >= 10 and S >= 4 * max(N, 1):
            dfront = 1
        elif N >= 10 and N >= 4 * max(S, 1):
            dfront = -1
        out[sid] = {"name": sh.get("name", sid), "dirFront": dfront,
                    "frontSlab": round(S, 1), "backSlab": round(N, 1)}
    return out


# ───────────────────────────── 4. 渲染 ─────────────────────────────
def render_machine(spec, az=45.0, el=26.0, W=560):
    cells = spec["cells_flat"]
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    tris = []
    texs = []
    for i, entry in enumerate(cells):
        bid, facing, role = entry[:3]
        if role == "AIR" or bid == "minecraft:air":
            continue
        x, y, z = cell_xyz(spec, i)
        f = facing if facing >= 0 else 0
        t, tx = model_tris_at(pick_render_bid(entry), (x, y, z), f)
        off = len(texs)
        # 重映射 tex 索引
        for tri in t:
            tri["tex"] += off
        tris.extend(t)
        texs.extend(tx)
    if not tris:
        return None
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0, 0, 0, sx * 16.0, sy * 16.0, sz * 16.0)
    # 找到实际 bbox 用作 fit（空腔会撑大画面，但保留整体轮廓更真实）
    return R.render(texs, tris, W=W, ss=2, az=az, el=el,
                    bg=(22, 24, 28), center=center, fit=fit, margin=0.88)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


FIX = {
    "SEAM_GAP": "把装饰件（挡唇/托盘/拱顶）的模型下沿伸到格底 0–1px，或在下方补一段过渡框架；若本来就是悬挑横梁，改为两端落在立柱上。",
    "PENETRATION": "把伸出本格的那几块盒缩回 0..16 内，或让相邻格模型让出对应体积；两格共面会 z-fighting。",
    "CORE_SEALED": "在核心侧面开一格玻璃观察窗（或把一块外壳换成 g22/g24 玻璃），让玩家能看见工艺。",
    "PORT_BURIED": "把端口朝向改成真正朝外，或把它挪到表面空位；也可以把前面那格改成空气。",
    "PORT_INTERNAL": "端口正面是内部空气：要么挪到外表面，要么在这格前面开一个贯通的孔。",
    "PORT_OFF_SURFACE": "把端口/控制器挪到包围盒表面，否则玩家点不到、管子接不上。",
    "PORT_NO_FACING": "给这格补 authoredFacing（朝外），让中控台/端口放下时方向确定。",
    "FLOATING": "把该格接到机体上，或删掉；严格悬空在成型后是浮在空中的方块。",
    "FACING_AMBIG": "给该形状在 spec 里补 authoredFacing（例如朝南 2），并让结构件放置时按整机朝向旋转。",
    "DECOR_FACES_IN": "这件的前脸细节朝机器内部了：把它转到朝外，或换一件前后对称的形状。",
    "THIN_LOAD_BEARING": "承重/外壳角色换用 g03/g16/g17/g18/g36 这类实心壳；薄片只留给装饰位。",
    "TINY_CORE": "把核心机构放大到 2–4 格，或把机器外形收紧；现在是“大铁盒里放一块小零件”。",
    "NO_GLASS": "至少开一格观察窗（g22/g24）对准核心，否则玩家只能看外壳。",
    "MATERIAL_MIX": "统一主材：先定一套主色（例如钢灰 + 一条黄铜线），把砖红底座、白漆面板限制在底部/铭牌，别让三种材质各占三分之一。",
    "GLASS_BLIND": "玻璃背后是实体墙：把墙后退一格做空腔，或把这格玻璃换成同材质的实心面板，别做假窗。",
    "CANTILEVER": "给外伸件补一根落地立柱/斜撑，或把它缩回机体内。",
    "WALL_HOLE": "外表面这一格空气是黑洞：补一块壳板，或明确做成通风口并加格栅（g25/g26）。",
    "TOO_SYMMETRIC": "打破镜像：把控制箱、检修门、排气口挪到一侧，避免像玩具。",
    "PLINTH_AS_ROOF": "顶层换 g35/g14/g36 等屋面件，基座块只放 y=0。",
    "ROOF_SKELETON": "给顶层框架补面板（g15/g16），或把这段框架删掉/降到墙面高度；不要留空栏杆。",
    "VISUAL_DETACHED": "这格模型和 6 邻都不接触：要么把它接到机体上（补支撑/过渡块），要么删掉。",
}


def verdict(r):
    codes = {f["code"] for f in r["findings"]}
    p1 = [f for f in r["findings"] if f["severity"] == "P1"]
    bits = []
    if p1:
        bits.append("有 %d 处硬伤" % len(p1))
    if "MATERIAL_MIX" in codes:
        bits.append("材质杂糅（主导仅 %.0f%%）" % (r["stats"]["topMaterialShare"] * 100))
    if "CORE_SEALED" in codes:
        bits.append("核心被包死")
    if "NO_GLASS" in codes:
        bits.append("全封闭无观察窗")
    if "SEAM_GAP" in codes:
        bits.append("有脱缝/悬空件")
    if "CANTILEVER" in codes:
        bits.append("有单点悬臂")
    if "GLASS_BLIND" in codes:
        bits.append("有假窗")
    if "PORT_NO_FACING" in codes:
        bits.append("端口朝向未定")
    if "FACING_AMBIG" in codes:
        bits.append("异形件朝向不定")
    if "THIN_LOAD_BEARING" in codes:
        bits.append("薄片当承重")
    if "ROOF_SKELETON" in codes:
        bits.append("顶层空栏杆")
    if not p1 and len([f for f in r["findings"] if f["severity"] == "P2"]) >= 4:
        bits.append("多处观感问题")
    if not bits:
        bits.append("结构干净，仅有轻微比例/语义问题")
    return "；".join(bits) + "。"


SEV_LABEL = {"P0": "P0 阻断", "P1": "P1 严重", "P2": "P2 观感"}


def score_of(r):
    s = r["severity"]
    sc = 100 * s["P0"] + 50 * s["P1"] + 3 * s["P2"]
    sc += min(r["stats"].get("worstSeam", 0.0), 20.0) * 1.5
    sc += (1.0 - r["stats"].get("topMaterialShare", 1.0)) * 30
    if r["stats"].get("solid", 0) >= 80:
        sc += 3
    return round(sc, 1)


def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def render_all(specs, results):
    images = {}
    for n, r in enumerate(results):
        spec = next(s for s in specs if s["id"] == r["id"])
        views = {}
        views["iso"] = render_machine(spec, az=45.0, el=26.0, W=500)
        views["front"] = render_machine(spec, az=90.0, el=14.0, W=420)
        views["side"] = render_machine(spec, az=0.0, el=14.0, W=420)
        images[r["id"]] = {k: b64(v) for k, v in views.items() if v is not None}
        print("rendered %-18s %s" % (r["id"], list(images[r["id"]])))
    return images


def build_html(results, images):
    results = sorted(results, key=lambda r: -r["score"])
    by_id = {r["id"]: r for r in results}
    total_p = {k: sum(r["severity"][k] for r in results) for k in ("P0", "P1", "P2")}
    float_n = sum(r["floatingCount"] for r in results)

    # 汇总表
    rows = []
    for i, r in enumerate(results, 1):
        st = r["stats"]
        rows.append(
            "<tr><td>%d</td><td><a href='#m-%s'><b>%s</b><br><code>%s</code></a></td>"
            "<td>%d×%d×%d</td><td>(%d,%d,%d)</td><td class='c'>%d</td>"
            "<td class='c p0'>%d</td><td class='c p1'>%d</td><td class='c p2'>%d</td>"
            "<td class='c'>%.0f%%</td><td>%s</td></tr>"
            % (i, r["id"], esc(r["name"]), r["id"], r["sizeX"], r["sizeY"], r["sizeZ"],
               r["controller"][0], r["controller"][1], r["controller"][2],
               r["floatingCount"], r["severity"]["P0"], r["severity"]["P1"],
               r["severity"]["P2"], st.get("topMaterialShare", 0) * 100,
               esc(r["verdict"])))
    summary_table = ("<table class='sum'><thead><tr><th>#</th><th>机器</th><th>尺寸 X×Y×Z</th>"
                     "<th>控制器</th><th>严格悬空</th><th>P0</th><th>P1</th><th>P2</th>"
                     "<th>主材占比</th><th>一句话结论</th></tr></thead><tbody>"
                     + "".join(rows) + "</tbody></table>")

    # Top 10
    top_cards = []
    for i, r in enumerate(results[:10], 1):
        img = images[r["id"]]["iso"]
        issues = [f["msg"] for f in r["findings"] if f["severity"] == "P1"][:2] or \
                 [f["msg"] for f in r["findings"]][:2]
        top_cards.append(
            "<div class='topcard'><div class='rank'>%d</div>"
            "<img src='data:image/png;base64,%s' alt='%s'>"
            "<div><h3>%s <code>%s</code></h3><p class='score'>严重度评分 %.1f</p>"
            "<ul>%s</ul></div></div>"
            % (i, img, esc(r["name"]), esc(r["name"]), r["id"], r["score"],
               "".join("<li>%s</li>" % esc(t) for t in issues)))

    # 每台
    sections = []
    for r in results:
        st = r["stats"]
        imgs = images[r["id"]]
        fig = "".join(
            "<figure><img src='data:image/png;base64,%s' alt='%s %s'>"
            "<figcaption>%s</figcaption></figure>" % (imgs[k], esc(r["name"]), k, lab)
            for k, lab in (("iso", "3/4 视角（南+东）"), ("front", "正面（南）"),
                           ("side", "侧面（东）")) if k in imgs)
        frows = []
        for f in r["findings"]:
            xyz = "-"
            if f.get("xyz"):
                xyz = "(%d,%d,%d)" % tuple(f["xyz"])
            elif f.get("xyzList"):
                xyz = ", ".join("(%d,%d,%d)" % tuple(c[:3]) for c in f["xyzList"][:6])
                if len(f["xyzList"]) > 6:
                    xyz += " …"
            frows.append(
                "<tr><td><span class='sev %s'>%s</span></td><td><code>%s</code></td>"
                "<td class='x'>%s</td><td>%s</td><td>%s</td></tr>"
                % (f["severity"], SEV_LABEL[f["severity"]], f["code"], esc(xyz),
                   esc(f["msg"]), esc(FIX.get(f["code"], "—"))))
        if not frows:
            frows.append("<tr><td colspan='5'>没有发现结构性问题。</td></tr>")
        sec = (
            "<section id='m-%s'><h2>%s <code>%s</code></h2>"
            "<div class='meta'><span>尺寸 %d×%d×%d（X×Y×Z）</span>"
            "<span>控制器 (%d,%d,%d)</span><span>authored 正面 %s</span>"
            "<span>实体 %d 格 / 空气 %d 格</span><span>核心 %d 格 / 玻璃 %d 格</span>"
            "<span>最差接缝 %.2fpx</span><span>主材 %s %.0f%%</span></div>"
            "<p class='verdict'>%s</p><div class='figs'>%s</div>"
            "<table class='issues'><thead><tr><th>等级</th><th>代码</th><th>坐标（spec x,y,z）</th>"
            "<th>现象</th><th>建议</th></tr></thead><tbody>%s</tbody></table></section>"
            % (r["id"], esc(r["name"]), r["id"], r["sizeX"], r["sizeY"], r["sizeZ"],
               r["controller"][0], r["controller"][1], r["controller"][2],
               ["北", "东", "南", "西"][r["authoredMachineFacing"]],
               st["solid"], st["air"], st["core"], st["glass"],
               st.get("worstSeam", 0), esc(st.get("topMaterial", "-")),
               (st.get("topMaterialShare", 0) * 100), esc(r["verdict"]), fig,
               "".join(frows)))
        sections.append(sec)

    # 悬空/脱开总表
    float_rows = []
    for r in results:
        for f in r["findings"]:
            if f["code"] == "FLOATING":
                float_rows.append((r["id"], f["xyz"], f.get("block", ""), "0 邻", "P0（严格悬空）"))
            elif f["code"] == "SEAM_GAP":
                float_rows.append((r["id"], f["xyz"],
                                   "%s ↔ %s" % (short_id(f.get("block", "")),
                                                short_id(f.get("otherBlock", ""))),
                                   "1 格 / %.2fpx" % f.get("gap", 0),
                                   "视觉脱开 "+f["severity"]))
            elif f["code"] == "CANTILEVER":
                for c in f.get("xyzList", []):
                    float_rows.append((r["id"], c[:3], f.get("block", ""),
                                       "侧面 1~2 格 / %.2fpx" % (c[3] if len(c) > 3 else 0),
                                       "单点悬臂 P2"))
    for r in results:
        for d in r["stats"].get("detached", []):
            float_rows.append((r["id"], d["xyz"], short_id(d["block"]),
                               "最近邻 %s / %.2fpx" % (
                                   "(%d,%d,%d)" % tuple(d["nearest"]) if d["nearest"] else "-",
                                   d["gap"]),
                               "完全脱离 P2"))
    frows_html = "".join(
        "<tr><td>%s</td><td>(%d,%d,%d)</td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>"
        % (esc(a), b[0], b[1], b[2], esc(c), esc(d), esc(e))
        for a, b, c, d, e in float_rows) or \
        "<tr><td colspan='5'>没有严格悬空格；视觉脱开见上。</td></tr>"

    # 过度理想化总表
    OVER = {"MATERIAL_MIX", "GLASS_BLIND", "NO_GLASS", "TINY_CORE", "CORE_SEALED",
            "FACING_AMBIG", "THIN_LOAD_BEARING", "PORT_NO_FACING", "DECOR_FACES_IN",
            "WALL_HOLE", "CANTILEVER", "TOO_SYMMETRIC", "ROOF_SKELETON",
            "VISUAL_DETACHED"}
    over_rows = []
    for r in results:
        for f in r["findings"]:
            if f["code"] in OVER:
                coords = "-"
                if f.get("xyz"):
                    coords = "(%d,%d,%d)" % tuple(f["xyz"])
                elif f.get("xyzList"):
                    coords = ", ".join("(%d,%d,%d)" % tuple(c[:3]) for c in f["xyzList"][:5])
                over_rows.append((r["id"], f["code"], f["severity"], coords, f["msg"]))
    orows_html = "".join(
        "<tr><td>%s</td><td><code>%s</code></td><td>%s</td><td class='x'>%s</td><td>%s</td></tr>"
        % (esc(a), b, c, esc(d), esc(e)) for a, b, c, d, e in over_rows)

    mat_rows = []
    for r in sorted(results, key=lambda x: x["stats"].get("topMaterialShare", 1)):
        mat = r["stats"].get("materials", {})
        mat_rows.append("<tr><td>%s</td><td>%.0f%%</td><td>%s</td></tr>" % (
            r["id"], r["stats"].get("topMaterialShare", 0) * 100,
            "、".join("%s %d" % (k, v) for k, v in sorted(mat.items(), key=lambda kv: -kv[1]))))

    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>23 台多方块机器 · 视觉审计 2026-11-26</title>
<style>
:root{--bg:#121317;--panel:#1b1d23;--panel2:#22252c;--line:#32363f;--tx:#e9ebef;
--dim:#9aa3b1;--acc:#d9a441;--p0:#ff5d5d;--p1:#ffa94d;--p2:#7fb2e5}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:30px 36px 14px;border-bottom:1px solid var(--line)}
h1{margin:0 0 6px;font-size:26px;letter-spacing:.4px}
h2{margin:0 0 8px;font-size:20px}
h3{margin:0 0 4px;font-size:16px}
p{margin:4px 0;color:var(--dim);max-width:1180px}
code{color:var(--acc);font-family:Consolas,monospace;font-size:12.5px}
.wrap{padding:8px 36px 60px}
.kpis{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0 6px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;
padding:10px 16px;min-width:150px}.kpi b{display:block;font-size:22px}
.kpi span{color:var(--dim);font-size:12px}
.kpi.p0 b{color:var(--p0)}.kpi.p1 b{color:var(--p1)}.kpi.p2 b{color:var(--p2)}
table{border-collapse:collapse;width:100%;margin:12px 0 22px;background:var(--panel);
border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;text-align:left}
th{background:var(--panel2);font-size:12.5px;color:var(--dim);font-weight:600;white-space:nowrap}
tr:last-child td{border-bottom:none}
td.c{text-align:center}td.p0{color:var(--p0);font-weight:700}
td.p1{color:var(--p1);font-weight:700}td.p2{color:var(--p2);font-weight:700}
td.x{font-family:Consolas,monospace;font-size:12px;color:#cfd6e2}
a{color:var(--tx);text-decoration:none}a:hover{color:var(--acc)}
.sev{font-size:11.5px;padding:2px 7px;border-radius:5px;white-space:nowrap;font-weight:700}
.sev.P0{background:rgba(255,93,93,.16);color:var(--p0)}
.sev.P1{background:rgba(255,169,77,.16);color:var(--p1)}
.sev.P2{background:rgba(127,178,229,.15);color:var(--p2)}
.secs{padding:0 36px 40px}
section{background:var(--panel);border:1px solid var(--line);border-radius:12px;
padding:18px 20px;margin:20px 0}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 8px}
.meta span{background:var(--panel2);border:1px solid var(--line);border-radius:6px;
padding:3px 8px;font-size:12px;color:var(--dim)}
.verdict{color:var(--acc);font-size:13.5px;margin:6px 0 12px}
.figs{display:flex;gap:12px;flex-wrap:wrap;margin:8px 0 14px}
figure{margin:0;background:#15171c;border:1px solid var(--line);border-radius:10px;
overflow:hidden;flex:1 1 260px;max-width:420px}
figure img{width:100%;display:block}
figcaption{padding:6px 8px;font-size:11.5px;color:var(--dim);border-top:1px solid var(--line)}
table.issues th:nth-child(1){width:74px}table.issues th:nth-child(2){width:138px}
table.issues th:nth-child(3){width:150px}
.topcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(430px,1fr));gap:14px}
.topcard{position:relative;display:flex;gap:12px;background:var(--panel);
border:1px solid var(--line);border-radius:12px;padding:12px}
.topcard img{width:150px;height:150px;border-radius:8px;background:#15171c}
.topcard .rank{position:absolute;top:8px;right:12px;font-size:24px;font-weight:800;
color:rgba(217,164,65,.5)}
.topcard ul{margin:4px 0 0 16px;padding:0;color:var(--dim);font-size:12.5px}
.score{color:var(--p1);font-size:12.5px}
.note{background:var(--panel2);border-left:3px solid var(--acc);padding:10px 14px;
border-radius:6px;color:var(--dim);font-size:13px;margin:10px 0}
footer{padding:24px 36px 60px;color:var(--dim);font-size:12px;border-top:1px solid var(--line)}
</style>
<header>
<h1>23 台多方块机器 · 视觉审计</h1>
<p>只读审计：<code>MachineSpecsLibrary.java</code>（22 台）+ <code>MachineSpecs.java</code>（磁压机）
× 真实 block 模型 <code>machine_g01..g36_{clean}</code>、23 个核心模型、端口模型。
坐标一律是 <b>spec 格子坐标 (x,y,z)</b>，控制器在 authored 坐标里恒为表里的位置；+Z = 机器正面（南）。
渲染按 authored 朝向组机，未按玩家世界旋转。</p>
<p>口径：严格悬空 = 6 邻没有任何非 AIR 方块；视觉脱开 = 两相邻格模型的最近盒距 &gt; 1px
（核心上方 ≥2px 记 P0；其余 ≥8px 且侧向无支撑记 P1，1.5–8px 记 P2）；穿插 = 两格模型体积重叠；
材质杂糅按每个形状主贴图均值分色统计。</p>
<p>另需知道：所有端口都是 <b>16×16×16 的实心方块</b>，只在前脸伸出一圈法兰（0.1–0.6px），
没有管身/阀门体积；中控台是通用 16³ 面板。这两项是整体“过度理想化”的底噪，逐台不再重复列。</p>
<div class="kpis">
<div class="kpi"><b>23</b><span>机器总数</span></div>
<div class="kpi p0"><b>@@p0@@</b><span>P0 阻断</span></div>
<div class="kpi p1"><b>@@p1@@</b><span>P1 严重</span></div>
<div class="kpi p2"><b>@@p2@@</b><span>P2 观感</span></div>
<div class="kpi"><b>@@float@@</b><span>严格悬空格</span></div>
<div class="kpi"><b>@@over@@</b><span>过度理想化条目</span></div>
</div>
</header>
<main class="wrap">
<h2>一、汇总表（按严重度排序）</h2>
@@summary@@
<div class="note">严格悬空 0 不代表没问题：这批机器的视觉缺陷主要是「相邻格模型脱开 1–12px」
「材质各占三分之一」「核心被封死/没有观察窗」——见第二、四、五节。</div>

<h2>二、最严重的 10 台</h2>
<div class="topcards">@@top@@</div>

</main>
<div class="secs"><h2>三、逐台详情（图 + 问题清单）</h2>@@sections@@</div>
<main class="wrap">
<h2>四、悬空 / 脱开 / 悬臂总表</h2>
<table><thead><tr><th>机器</th><th>坐标 (x,y,z)</th><th>方块</th>
<th>最近非 AIR 邻居</th><th>判定</th></tr></thead><tbody>@@floatrows@@</tbody></table>

<h2>五、「过度理想化」总表</h2>
<p>共 @@over@@ 条：材质杂糅、假窗、封闭核心、没有观察窗、薄片承重、朝向不定、
墙上黑洞、单点悬臂、顶层空栏杆。每条都带坐标，可直接照着改 spec 或模型。</p>
<table><thead><tr><th>机器</th><th>代码</th><th>等级</th><th>坐标</th><th>现象</th></tr></thead>
<tbody>@@overrows@@</tbody></table>

<h2>六、材质分布（主导占比升序）</h2>
<table><thead><tr><th>机器</th><th>主导材质占比</th><th>各材质格数</th></tr></thead>
<tbody>@@matrows@@</tbody></table>
</main>
<footer>
数据：MachineSpecsLibrary.java / MachineSpecs.java / models/block/*.json / textures/block/*.png。
Create 方块（industrial_iron_block / andesite_casing / blaze_burner）没有本工程模型，渲染用近似替代
（g04 / g17 / g34），只影响磁压机与化学池两台的观感，不影响几何审计结论。
23 个中控台的独立模型不在本次范围内，渲染用通用中控台代理。
</footer>
</html>"""
    vals = {
        "p0": total_p["P0"], "p1": total_p["P1"], "p2": total_p["P2"],
        "float": float_n, "over": len(over_rows),
        "summary": summary_table, "top": "".join(top_cards),
        "floatrows": frows_html, "overrows": orows_html,
        "matrows": "".join(mat_rows), "sections": "".join(sections),
    }
    for k, v in vals.items():
        html = html.replace("@@" + k + "@@", str(v))
    return html


def build_notes(results):
    results = sorted(results, key=lambda r: -r["score"])
    lines = ["# 23 台视觉审计 · 给修复 agent 的要点", "",
             "生成：2026-11-26，只读审计，未改 src/main。", "",
             "## 先说结论", "",
             "- **严格悬空 = 0**：23 台的 spec 里没有 6 邻全空的格。",
             "- 真正的「悬空感」来自模型盒在相邻格之间留 1–12px 的缝，尤其是挡唇（g21）、"
             "拱顶（g35）、托盘（g28/g29）和核心件（单晶/卡盘）。",
             "- 最大的系统性问题是**材质杂糅**：%d 台的主导材质占比 <55%%，"
             "砖红、白漆、钢灰、玻璃各占一大块。" % sum(
                 1 for r in results if r["stats"].get("topMaterialShare", 1) < 0.55),
             "- 第二系统性问题是**封闭核心/无观察窗**：电解池、划片机、塑封机的核心四面被实体包死。",
             "- **真正与 6 邻全部脱开 >2px 的只有 %d 格**（crystal_puller 的 4 个角轨、"
             "pellicle/tester 各 1 块 g21 挡唇、sorting_table 的 2 根 g12 横梁）。"
             % sum(len(r["stats"].get("detached", [])) for r in results), "",
             "## 最该先修（按性价比）", "",
             "1. crystal_puller (2,1,2)-(2,2,2)：单晶底部离液面 6.24px，晶体悬空。"
             "把 puller_crystal_boule 模型底部下移到 y=0，或把 g34 液面模型顶部抬到 16。",
             "2. spin_coater (2,0,2)-(2,1,2)：卡盘底部离驱动座顶 11.2px，卡盘悬空。"
             "给 g05 中心加一根到 y=16 的主轴，或把 spin_chuck 下移。",
             "3. electrolysis_pool (2,1,2)：核心 1 格四面封死，整机 0 玻璃。侧面开一格 g22。",
             "4. wafer_saw (2,1,2)：核心 1 格封死，整机只有 1 格玻璃；在卡盘侧面开观察窗。",
             "5. g21 挡唇模板：pellicle/tester/mask/spin 的 (3,y,3) 那块 g21 悬在下层 10.4px 处，"
             "pellicle/tester 侧向全空（真浮空），mask/spin 靠侧面挂着。要么把 g21 的 y 下沿下移到 0，要么给它补一片墙。",
             "6. 材质：先统一 zone_refiner / chemistry_pool / sputter_station / crystal_puller "
             "四台的主色，砖红基座只保留在 y=0。", "",
             "## 每台要点", ""]
    for r in results:
        p1 = [f for f in r["findings"] if f["severity"] in ("P0", "P1")]
        lines.append("### %s `%s`（%d×%d×%d）" % (r["name"], r["id"],
                                                 r["sizeX"], r["sizeY"], r["sizeZ"]))
        lines.append("- 评分 %.1f；%s" % (r["score"], r["verdict"]))
        for f in p1:
            lines.append("  - **%s %s** %s" % (f["severity"], f["code"], f["msg"]))
        p2 = [f for f in r["findings"] if f["severity"] == "P2"]
        for f in p2[:6]:
            lines.append("  - %s：%s" % (f["code"], f["msg"][:160]))
        lines.append("")
    lines += ["## 不要动的", "",
              "- `src/main/**` 一个字都别改（本审计只读）。",
              "- 23 个中控台的独立模型：另一个 agent 在做，本次只把它们当通用代理渲染，未评估。",
              "- Create 方块没有本工程模型，磁压机/化学池的渲染用了 g04/g17/g34 近似。", "",
              "## 复现", "",
              "```bash", "python 工具/audit_machines_visual.py --analyze   # 只算不渲染",
              "python 工具/audit_machines_visual.py             # 算 + 渲染 + 出报告",
              "```"]
    return "\n".join(lines)


def main():
    analyze_only = "--analyze" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    specs = parse_library()
    specs.append(parse_pilot())
    meta = load_meta()
    print("解析到 %d 台" % len(specs))

    results = []
    for spec in specs:
        mid = spec["id"]
        findings, stats, seams = analyze(spec, meta)
        sev = {s: sum(1 for f in findings if f["severity"] == s) for s in ("P0", "P1", "P2")}
        floats = [f for f in findings if f["code"] == "FLOATING"]
        r = {
            "id": mid, "name": meta.get(mid, {}).get("name", mid),
            "sizeX": spec["sizeX"], "sizeY": spec["sizeY"], "sizeZ": spec["sizeZ"],
            "controller": spec["controller"],
            "authoredMachineFacing": spec["authoredMachineFacing"],
            "stats": stats, "severity": sev, "findings": findings,
            "floatingCount": len(floats),
            "seamWorst": stats.get("worstSeam", 0),
        }
        r["verdict"] = verdict(r)
        r["score"] = score_of(r)
        results.append(r)
        print("%-18s %-10s %dx%dx%d  solid=%3d air=%3d P0=%d P1=%d P2=%d score=%.1f" % (
            mid, r["name"], spec["sizeX"], spec["sizeY"], spec["sizeZ"],
            stats["solid"], stats["air"], sev["P0"], sev["P1"], sev["P2"], r["score"]))

    json.dump({"generatedAt": "2026-11-26",
               "method": "read-only spec+model geometry audit, authored orientation",
               "machines": results},
              open(os.path.join(OUT, "_audit.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    if analyze_only:
        print("wrote _audit.json")
        return

    images = render_all(specs, results)
    html = build_html(results, images)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    open(os.path.join(OUT, "_notes.md"), "w", encoding="utf-8", newline="\n").write(
        build_notes(results))
    print("wrote index.html %.1f MB, _audit.json, _notes.md" % (len(html) / 1e6))


if __name__ == "__main__":
    main()
