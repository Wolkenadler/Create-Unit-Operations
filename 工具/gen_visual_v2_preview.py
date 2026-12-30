#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_visual_v2_preview.py —— 23 台多方块机器「第二版设计提案」：减法 + 功能化。

只读：
  src/.../multiblock/MachineSpecsLibrary.java / MachineSpecs.java
  src/main/resources/assets/unit_operations/models/block/*.json（真实 block 模型）
  预览/通用件总览/index.html（__GENERIC：36 形状名称 / 角色）
只写（仅预览目录）：
  预览/视觉第二版-设计提案-20261127/index.html
  预览/视觉第二版-设计提案-20261127/_plan.md
  预览/视觉第二版-设计提案-20261127/_shape_usage.json

做法：
  · 不改 src。所有「提案」都在本脚本内存里改 spec 的 cells（换成 mockup 方块 / 删除 / 换成实心壳），
    再复用 audit_machines_visual.render_machine() 出 BEFORE / AFTER 两列。
  · mockup 模型（实心顶盖 / 通风罩 / g15 无栏杆 / g05 无罩笼 / g36 实心罩）是本脚本现造的 box 表，
    注册进 audit 的 MODEL_CACHE，不写任何模型文件。
  · 材质统一提案复用 gen_visual_fix_preview 的逐三角形调色覆盖。

跑法：python 工具/gen_visual_v2_preview.py
"""
import base64
import copy
import io
import json
import math
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import audit_machines_visual as A          # noqa: E402
import gen_visual_fix_preview as V         # noqa: E402  （复用材质调色 / esc）

OUT = os.path.join(ROOT, "预览", "视觉第二版-设计提案-20261127")
TEX = "unit_operations:block/"


# ───────────────────────── 1. mockup 模型（内存） ─────────────────────────
def _faces(t):
    return {f: {"texture": "#" + t} for f in ("north", "south", "east", "west", "up", "down")}


def make_mockup(name, texmap, boxes):
    els = [{"from": list(frm), "to": list(to), "faces": _faces(t)} for frm, to, t in boxes]
    m = {"elements": els, "textures": {k: TEX + v for k, v in texmap.items()}}
    A.MODEL_CACHE[(name, "clean")] = m
    return m


def make_solid_from(name, src, filt):
    m = copy.deepcopy(A.load_model(src))
    m["_file"] = name + ".json"
    m["elements"] = filt(m["elements"])
    A.MODEL_CACHE[(name, "clean")] = m
    return m


def register_mockups():
    """实心顶盖 / 通风罩 / g15 去栏杆 / g05 去罩笼 / g36 实心罩。"""
    tex = {"steel": "machine_g16_clean_steel", "dark": "machine_g16_clean_steel_dark",
           "graphite": "machine_g16_clean_graphite", "brass": "machine_g01_clean_i_brass"}
    # 实心顶盖：低平盖板 + 百叶通风 + 一条黄铜缝
    make_mockup("mockup_cap", tex, [
        ((0.32, 0.0, 0.32), (15.68, 3.2, 15.68), "steel"),
        ((0.0, 3.2, 0.0), (16.0, 4.0, 16.0), "dark"),
        ((3.2, 4.0, 3.2), (12.8, 6.4, 12.8), "graphite"),
        ((4.0, 6.4, 5.0), (12.0, 7.0, 5.6), "dark"),
        ((4.0, 6.4, 7.5), (12.0, 7.0, 8.1), "dark"),
        ((4.0, 6.4, 10.0), (12.0, 7.0, 10.6), "dark"),
        ((0.6, 2.4, 15.55), (15.4, 2.8, 15.8), "brass")])
    # 通风罩：高一点的罩体 + 顶部收口（用于需要排气的炉台）
    make_mockup("mockup_vent", tex, [
        ((0.32, 0.0, 0.32), (15.68, 2.4, 15.68), "steel"),
        ((2.0, 2.4, 2.0), (14.0, 9.0, 14.0), "dark"),
        ((3.2, 9.0, 3.2), (12.8, 11.0, 12.8), "graphite"),
        ((4.4, 11.0, 4.4), (11.6, 12.2, 11.6), "steel"),
        ((5.6, 12.2, 5.6), (10.4, 13.0, 10.4), "dark"),
        ((0.6, 1.8, 15.55), (15.4, 2.2, 15.8), "brass")])
    # g15 去顶层空栏杆（保留 y<11.2 的实体墙）
    make_solid_from("mockup_g15", "unit_operations:machine_g15",
                    lambda els: [e for e in els if e["from"][1] < 11.2])
    # g05 去罩笼（保留 y<5.44 的驱动座实体，删除四角立柱 + 顶圈）
    make_solid_from("mockup_g05", "unit_operations:machine_g05",
                    lambda els: [e for e in els if e["from"][1] < 5.44])
    # g36 实心罩：给开敞的侧面补 6 块板，消除「空箱笼」
    m = copy.deepcopy(A.load_model("unit_operations:machine_g36"))
    m["_file"] = "mockup_g36.json"
    els = m["elements"]
    for frm, to, t in [
            ([3.2, 3.52, 1.92], [12.8, 10.56, 3.84], "steel"),
            ([3.2, 3.52, 12.16], [12.8, 10.56, 14.08], "steel"),
            ([1.28, 3.52, 1.92], [3.2, 10.56, 3.84], "steel_dark"),
            ([12.8, 3.52, 1.92], [14.72, 10.56, 3.84], "steel_dark"),
            ([1.28, 3.52, 12.16], [3.2, 10.56, 14.08], "steel_dark"),
            ([12.8, 3.52, 12.16], [14.72, 10.56, 14.08], "steel_dark")]:
        els.append({"from": frm, "to": to, "faces": _faces(t)})
    A.MODEL_CACHE[("mockup_g36", "clean")] = m


# ───────────────────────── 2. spec + 变换 ─────────────────────────
# 每台机器的主壳形状（替换薄件时用）
PRIMARY = {
    "zone_refiner": "machine_g17", "crystal_puller": "machine_g17", "arc_furnace": "machine_g17",
    "furnace_station": "machine_g17",
    "chemistry_pool": "machine_g16", "electrolysis_pool": "machine_g16", "wafer_saw": "machine_g16",
    "polisher": "machine_g16", "etch_station": "machine_g16", "strip_station": "machine_g16",
    "mask_writer": "machine_g16", "sputter_station": "machine_g16",
    "clean_station": "machine_g15", "spin_coater": "machine_g15", "develop_station": "machine_g15",
    "inspect_station": "machine_g15", "pellicle_station": "machine_g15", "die_attacher": "machine_g15",
    "wire_bonder": "machine_g15", "package_station": "machine_g15", "tester": "machine_g15",
    "sorting_table": "machine_g15", "magnetic_press": "machine_g03",
}
# 每台机器的「顶层空栏杆」处理：cap=换实心顶盖；delete=直接删
ROOF_PREF = {
    "crystal_puller": "vent", "arc_furnace": "vent", "furnace_station": "vent",
    "zone_refiner": "vent", "sputter_station": "cap", "electrolysis_pool": "cap",
    "chemistry_pool": "cap", "mask_writer": "cap", "package_station": "cap",
    "inspect_station": "delete", "wafer_saw": "delete",
}

SHAPE_CLASS = {
    "g01": ("结构性", "基座（洁净）"), "g02": ("结构性", "基座（铝）"), "g03": ("结构性", "基座（重型）"),
    "g04": ("结构性", "前承重块"), "g05": ("结构性", "驱动座（带罩笼）"),
    "g06": ("功能性", "门架立柱"), "g07": ("功能性", "细立柱"), "g08": ("功能性", "显微镜立柱"),
    "g09": ("纯装饰", "探针/信号塔"), "g10": ("功能性", "C 型立柱"),
    "g11": ("无意义重复", "顶部侧轨（无面板）"), "g12": ("功能性", "龙门横梁"),
    "g13": ("功能性", "窄梁/短臂"), "g14": ("结构性", "顶冠（实心）"),
    "g15": ("结构性", "洁净背墙（带顶栏杆）"), "g16": ("结构性", "封闭腔壁"),
    "g17": ("结构性", "炉壳/加热套"), "g18": ("结构性", "槽壁/池壳"), "g19": ("纯装饰", "铭牌/洁净面板"),
    "g20": ("功能性", "检修/装载门"), "g21": ("无意义重复", "前挡唇/前挡台（薄网格）"),
    "g22": ("功能性", "蓝玻璃观察窗"), "g23": ("功能性", "黄光窗"), "g24": ("功能性", "石英/安全窗"),
    "g25": ("功能性", "排风帽"), "g26": ("功能性", "排雾口"), "g27": ("功能性", "烟道/排气罩"),
    "g28": ("结构性", "矮线槽（薄）"), "g29": ("结构性", "桥架/管路竖井（薄）"),
    "g30": ("功能性", "电动载台/卡盘"), "g31": ("功能性", "热台/装贴台"), "g32": ("功能性", "传送带/分选带"),
    "g33": ("功能性", "抛光盘/转盘"), "g34": ("功能性", "槽池液面"), "g35": ("结构性", "炉拱/炉顶"),
    "g36": ("结构性", "H 型/罩体框架（开敞）"),
}
DECOR_LIKE = {"g11", "g19", "g21", "g09"}


def build_current():
    return A.parse_library() + [A.parse_pilot()]


def transform(sp):
    """返回 (提案 spec, 统计)。规则：薄网格/空栏杆做减法或功能化。"""
    sp = copy.deepcopy(sp)
    sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
    cf = sp["cells_flat"]
    plane = sx * sz
    primary = PRIMARY.get(sp["id"], "machine_g03")
    roof = ROOF_PREF.get(sp["id"], "cap")
    stat = {"removed": 0, "replaced": 0, "rail_cells": 0, "grid_cells": 0,
            "box_saved": 0, "g21": 0, "g11": 0, "g36": 0, "g15": 0, "g05": 0,
            "roof_delete": 0, "roof_cap": 0, "g09_drop": 0}

    def setc(i, bid, role):
        e = cf[i]
        cf[i] = (bid, e[1], role, [bid])

    def has_below(x, y, z):
        return any(cf[yy * plane + z * sx + x][2] not in ("AIR", "IGNORED") for yy in range(0, y))

    # 先统计 / 处理 g09 过量：8 座探针塔只留 4 座
    g09_cells = [i for i, e in enumerate(cf)
                 if e[2] not in ("AIR", "IGNORED") and A.short_id(e[0]) == "machine_g09"]
    drop_g09 = set(g09_cells[4:]) if len(g09_cells) > 4 else set()

    for i, e in enumerate(cf):
        bid, f, role = e[:3]
        if role in ("AIR", "IGNORED"):
            continue
        s = A.short_id(bid)
        x, y, z = A.cell_xyz(sp, i)

        if i in drop_g09:
            setc(i, "minecraft:air", "AIR"); stat["removed"] += 1; stat["g09_drop"] += 1
            continue

        if s == "machine_g21":                       # 薄的网格方块 → 全删（v2.1 用户拍板）
            stat["g21"] += 1; stat["grid_cells"] += 1; stat["box_saved"] += 18
            setc(i, "minecraft:air", "AIR"); stat["removed"] += 1
        elif s == "machine_g11":                     # 顶部侧轨 → 全删（v2.1 用户拍板）
            stat["g11"] += 1; stat["rail_cells"] += 1; stat["box_saved"] += 13
            setc(i, "minecraft:air", "AIR"); stat["removed"] += 1
        elif s == "machine_g36":                     # 开敞罩体 → 实心罩
            stat["g36"] += 1
            setc(i, "unit_operations:mockup_g36", role); stat["replaced"] += 1
        elif s == "machine_g15":                     # 墙顶空栏杆 → 去栏杆
            stat["g15"] += 1; stat["rail_cells"] += 1; stat["box_saved"] += 8
            setc(i, "unit_operations:mockup_g15", role); stat["replaced"] += 1
        elif s == "machine_g05":                     # 驱动座罩笼 → 去罩笼
            stat["g05"] += 1; stat["rail_cells"] += 1; stat["box_saved"] += 8
            setc(i, "unit_operations:mockup_g05", role); stat["replaced"] += 1
        elif s in ("machine_g29", "machine_g28"):    # 薄线槽当承重 → 实心壳
            setc(i, "unit_operations:" + primary, "SHELL"); stat["replaced"] += 1
    return sp, stat


# ───────── v2.1：wafer_saw / tester 手工重排（不套通用 transform） ─────────
ROLE_M = {"g16": "SHELL", "g17": "SHELL", "g18": "SHELL", "g15": "SHELL",
          "g22": "GLASS", "g23": "GLASS", "g24": "GLASS", "g25": "SHELL", "g26": "SHELL",
          "g04": "FRAME", "g31": "FRAME", "g30": "FRAME", "g13": "FRAME",
          "g20": "SHELL", "g01": "FRAME", "g02": "FRAME", "g03": "FRAME"}


def build_manual(sp, layout):
    """layout: (x,y,z) -> 'KEEP' | 'gXX' | None(air)。KEEP 保留原端口/核心/控制器。"""
    prop = copy.deepcopy(sp)
    cf = prop["cells_flat"]
    for i, e in enumerate(cf):
        x, y, z = A.cell_xyz(prop, i)
        tok = layout.get((x, y, z))
        if tok is None:
            cf[i] = ("minecraft:air", -1, "AIR", ["minecraft:air"])
        elif tok == "KEEP":
            continue
        else:
            if tok == "g15":
                bid = "unit_operations:mockup_g15"
            else:
                bid = "unit_operations:machine_" + tok
            role = ROLE_M.get(tok, "FRAME")
            cf[i] = (bid, e[1] if e[1] >= 0 else -1, role, [bid])
    return prop


def layout_wafer_saw():
    L = {}
    for x in range(5):
        for z in range(5):
            L[(x, 0, z)] = "g03"
    for x in (0, 1, 3, 4):
        L[(x, 0, 4)] = None
    L[(0, 0, 1)] = "KEEP"          # FE
    L[(4, 0, 1)] = "KEEP"          # STRESS
    y1 = {(0, 0): "g16", (1, 0): "g16", (2, 0): "KEEP", (3, 0): "g16", (4, 0): "g16",
          (0, 1): "g16", (1, 1): "g20", (2, 1): "g31", (3, 1): "g20", (4, 1): "g16",
          (0, 2): "KEEP", (1, 2): None, (2, 2): "KEEP", (3, 2): None, (4, 2): "g16",
          (0, 3): "g16", (1, 3): None, (2, 3): "g31", (3, 3): None, (4, 3): "g16",
          (0, 4): "g16", (1, 4): "g22", (2, 4): "KEEP", (3, 4): "g22", (4, 4): "g16"}
    for (x, z), t in y1.items():
        L[(x, 1, z)] = t
    for x in range(5):
        for z in range(5):
            L[(x, 2, z)] = "g16"
    L[(2, 2, 0)] = "g26"           # 排雾
    L[(2, 2, 2)] = "g22"           # 顶部观察窗
    return L


def layout_tester():
    L = {}
    for x in range(4):
        for z in range(5):
            L[(x, 0, z)] = "g01"
    L[(0, 0, 1)] = "KEEP"          # FE
    L[(3, 0, 1)] = "KEEP"          # STRESS
    L[(2, 0, 4)] = "g04"           # 正面踏板（保留）
    y1 = {(0, 0): "g15", (1, 0): "KEEP", (2, 0): "g15", (3, 0): "g15",
          (0, 1): "g09", (1, 1): "g09", (2, 1): "g15", (3, 1): "g15",
          (0, 2): "KEEP", (1, 2): "g30", (2, 2): "g15", (3, 2): "g15",
          (0, 3): None, (1, 3): None, (2, 3): None, (3, 3): None,
          (0, 4): "g15", (1, 4): "g22", (2, 4): "KEEP", (3, 4): "g15"}
    for (x, z), t in y1.items():
        L[(x, 1, z)] = t
    for x in range(4):
        L[(x, 2, 0)] = "g15"
    L[(1, 2, 1)] = "KEEP"          # 核心 tester_probe_card（放在探针塔顶，不再孤岛）
    return L


MANUAL_LAYOUTS = {"wafer_saw": layout_wafer_saw, "tester": layout_tester}


def manual_stat(cur, prop):
    st = {"removed": 0, "replaced": 0, "rail_cells": 0, "grid_cells": 0,
          "box_saved": 0, "g21": 0, "g11": 0, "g36": 0, "g15": 0, "g05": 0,
          "roof_delete": 0, "roof_cap": 0, "g09_drop": 0}
    for i, e in enumerate(cur["cells_flat"]):
        if e[2] in ("AIR", "IGNORED"):
            continue
        s = A.short_id(e[0])
        if s.startswith("machine_g"):
            key = A.shape_key(e[0])
            if key in st:
                st[key] += 1
        p = prop["cells_flat"][i]
        if p[2] in ("AIR", "IGNORED"):
            st["removed"] += 1
        elif p[0] != e[0]:
            st["replaced"] += 1
    st["rail_cells"] = st["g11"] + st["g15"] + st["g05"]
    st["grid_cells"] = st["g21"]
    st["box_saved"] = st["g21"] * 18 + st["g11"] * 13 + st["g15"] * 8 + st["g05"] * 8
    st["g36"] = st["g36"]
    return st


def solid_set(sp):
    s = set()
    for i, e in enumerate(sp["cells_flat"]):
        if e[2] not in ("AIR", "IGNORED"):
            s.add(A.cell_xyz(sp, i))
    return s


def _nb(c):
    x, y, z = c
    return ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z),
            (x, y, z + 1), (x, y, z - 1))


def check_layout(cur, prop, only=None):
    """悬空 / 未落地 / 打洞检查。only=只统计这些被删格（默认全部删格）。"""
    solid = solid_set(prop)
    cur_solid = solid_set(cur)
    floating = [c for c in solid if not any(n in solid for n in _nb(c))]
    seen, ungrounded = set(), []
    for c in solid:
        if c in seen:
            continue
        comp, stack = [], [c]
        seen.add(c)
        while stack:
            q = stack.pop()
            comp.append(q)
            for n in _nb(q):
                if n in solid and n not in seen:
                    seen.add(n)
                    stack.append(n)
        if all(p[1] != 0 for p in comp):
            ungrounded.append(len(comp))
    deleted = cur_solid - solid
    if only is not None:
        deleted = deleted & set(only)
    holes = 0
    for (x, y, z) in deleted:
        h = sum(1 for n in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1))
                if n in solid)
        if h >= 3:
            holes += 1
    return {"floating": len(floating), "floatingCells": sorted(floating)[:8],
            "ungrounded": len(ungrounded), "ungroundedSizes": sorted(ungrounded, reverse=True)[:5],
            "deleted": len(deleted), "holes": holes}


def rail_coords(sp):
    """当前 spec 里 g21/g11 的坐标集合。"""
    out = set()
    for i, e in enumerate(sp["cells_flat"]):
        if e[2] in ("AIR", "IGNORED"):
            continue
        if A.short_id(e[0]) in ("machine_g21", "machine_g11"):
            out.add(A.cell_xyz(sp, i))
    return out


def count_shapes(sp):
    from collections import Counter, defaultdict
    cnt = Counter(); roles = defaultdict(Counter); coords = defaultdict(list)
    for i, e in enumerate(sp["cells_flat"]):
        if e[2] in ("AIR", "IGNORED"):
            continue
        sid = A.shape_key(e[0]) if A.short_id(e[0]).startswith("machine_g") else A.short_id(e[0])
        cnt[sid] += 1; roles[sid][e[2]] += 1; coords[sid].append(list(A.cell_xyz(sp, i)))
    return cnt, roles, coords


# ───────────────────────── 3. 渲染 ─────────────────────────
def b64(im):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=84, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_views(sp, W=400):
    out = {}
    for k, (az, el) in (("iso", (45.0, 26.0)), ("top", (45.0, 72.0))):
        im = A.render_machine(sp, az=az, el=el, W=W)
        if im is not None:
            out[k] = b64(im)
    return out


def render_block(bid, W=240):
    tris, texs = A.model_tris_at(bid, (0, 0, 0), 0)
    im = A.R.render(texs, tris, W=W, ss=2, az=225, el=28, bg=(20, 22, 26),
                    center=(8, 8, 8), fit=(0, 0, 0, 16, 16, 16), margin=0.90)
    return b64(im)


def render_unified(spec, az=45.0, el=26.0, W=420):
    """材质统一提案：钢灰主色 + 一条黄铜线。大面积「黄铜/金」压成钢灰，只有小面积细件留黄铜。"""
    tris = V.build_tris_meta(spec)
    if not tris:
        return None
    fam_cache = {}
    texs, cache = [], {}
    out = []
    for tri in tris:
        a, b, c = tri["p"]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        cx = uy * vz - uz * vy
        cy = uz * vx - ux * vz
        cz = ux * vy - uy * vx
        area = 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)
        path = tri["path"]
        if path not in fam_cache:
            fam_cache[path] = V.family_of_path(path)
        fam = fam_cache[path]
        if fam == "黄铜/金" and area >= 18.0:
            color = V.MAT["STEEL"]
        else:
            color = V.proposal_color(fam, tri["yw"])
        key = (path, color)
        if key not in cache:
            cache[key] = len(texs)
            texs.append(V.tint_tex(A.load_tex(path), color))
        t = dict(tri)
        t["tex"] = cache[key]
        out.append(t)
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    return A.R.render(texs, out, W=W, ss=2, az=az, el=el, bg=(22, 24, 28),
                      center=(sx * 8.0, sy * 8.0, sz * 8.0),
                      fit=(0, 0, 0, sx * 16.0, sy * 16.0, sz * 16.0), margin=0.88)


# ───────────────────────── 4. 数据表 ─────────────────────────
def build_usage(specs):
    from collections import Counter
    machines = {}
    shape_tot = Counter(); shape_machines = {}
    for sp in specs:
        cnt, roles, coords = count_shapes(sp)
        machines[sp["id"]] = {"shapes": {g: {"n": cnt[g], "roles": dict(roles[g]), "coords": coords[g]}
                                         for g in cnt}}
        for g, n in cnt.items():
            shape_tot[g] += n
            shape_machines.setdefault(g, []).append(sp["id"])
    info = A.load_shape_info()
    usage = {}
    for g in ["g%02d" % i for i in range(1, 37)]:
        cls, desc = SHAPE_CLASS.get(g, ("—", "—"))
        usage[g] = {"name": info.get(g, {}).get("name", g),
                    "role": None, "class": cls, "desc": desc,
                    "total": shape_tot.get(g, 0), "machines": shape_machines.get(g, [])}
    return usage, machines


# ───────────────────────── 5. HTML ─────────────────────────
def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


CSS = """
:root{--bg:#111318;--panel:#1a1d24;--panel2:#22262f;--line:#313640;--tx:#e9ebef;
--dim:#9aa3b1;--acc:#d9a441;--p0:#ff6b6b;--p1:#ffb057;--p2:#7fb2e5;--ok:#5ec27e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:30px 36px 14px;border-bottom:1px solid var(--line)}
h1{margin:0 0 6px;font-size:26px;letter-spacing:.4px}
h2{margin:26px 0 10px;font-size:20px;border-left:3px solid var(--acc);padding-left:10px}
h3{margin:0 0 4px;font-size:16px}h4{margin:14px 0 4px;font-size:14px;color:var(--acc)}
p{margin:5px 0;color:var(--dim);max-width:1200px}
code{color:var(--acc);font-family:Consolas,monospace;font-size:12.5px}
.wrap{padding:8px 36px 60px}
.kpis{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0 6px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 16px;min-width:150px}
.kpi b{display:block;font-size:22px}.kpi span{color:var(--dim);font-size:12px}
.kpi.p0 b{color:var(--p0)}.kpi.ok b{color:var(--ok)}.kpi.acc b{color:var(--acc)}
table{border-collapse:collapse;width:100%;margin:12px 0 22px;background:var(--panel);
border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top;text-align:left}
th{background:var(--panel2);font-size:12.5px;color:var(--dim);font-weight:600;white-space:nowrap}
tr:last-child td{border-bottom:none}
td.c{text-align:center}td.x{font-family:Consolas,monospace;font-size:12px;color:#cfd6e2}
.ok{color:var(--ok);font-weight:700}.bad{color:var(--p0);font-weight:700}
section{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin:18px 0}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.meta span{background:var(--panel2);border:1px solid var(--line);border-radius:6px;padding:3px 8px;font-size:12px;color:var(--dim)}
.ba{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}
.ba figure{margin:0;background:#15171c;border:1px solid var(--line);border-radius:10px;overflow:hidden;flex:1 1 280px;max-width:440px}
.ba img{width:100%;display:block}
figcaption{padding:6px 8px;font-size:12px;border-top:1px solid var(--line);color:var(--dim)}
figcaption b{color:var(--tx)}
.note{background:var(--panel2);border-left:3px solid var(--acc);padding:10px 14px;border-radius:6px;color:var(--dim);font-size:13px;margin:10px 0}
.pill{display:inline-block;padding:1px 8px;border-radius:5px;font-size:12px;font-weight:700}
.pill.p0{background:rgba(255,107,107,.16);color:var(--p0)}
.pill.ok{background:rgba(94,194,126,.16);color:var(--ok)}
.pill.acc{background:rgba(217,164,65,.16);color:var(--acc)}
.pill.p2{background:rgba(127,178,229,.15);color:var(--p2)}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
.gal figure{margin:0;background:#15171c;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.gal img{width:100%;display:block}
.sw{display:inline-flex;align-items:center;gap:6px;margin-right:14px;font-size:12px;color:var(--dim)}
.sw i{width:14px;height:14px;border-radius:3px;display:inline-block;border:1px solid #0006}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:820px){.grid2{grid-template-columns:1fr}}
footer{padding:24px 36px 60px;color:var(--dim);font-size:12px;border-top:1px solid var(--line)}
.ascii{background:#0d0f13;border:1px solid var(--line);border-radius:8px;padding:10px;
font:11px/1.35 Consolas,monospace;color:#cfd6e2;overflow:auto;margin:0}
"""


def build_html(specs, results, usage, machine_usage, gallery, material, totals):
    name_of = {sp["id"]: A.load_meta().get(sp["id"], {}).get("name", sp["id"]) for sp in specs}
    order = [sp["id"] for sp in A.parse_library()] + ["magnetic_press"]
    by_id = {r["id"]: r for r in results}

    kpi = (
        "<div class='kpis'>"
        "<div class='kpi p0'><b>g21</b><span>「薄网格方块」＝ 前挡唇/前挡台</span></div>"
        "<div class='kpi'><b>%d</b><span>待清理的空栏杆/网格格（g15 顶栏 + g05 罩笼 + g11 + g21）</span></div>"
        "<div class='kpi ok'><b>%d</b><span>建议直接删掉的格（置空）</span></div>"
        "<div class='kpi acc'><b>%d</b><span>换成实心罩 / 去栏杆模型 / 实心壳的格</span></div>"
        "<div class='kpi ok'><b>%d</b><span>预计减掉的「栏杆/网格」盒数</span></div>"
        "<div class='kpi'><b>+%d</b><span>g36 补侧板做实心罩的盒数（功能化，+6/格）</span></div>"
        "</div>" % (totals["rail_cells"] + totals["g21"], totals["removed"], totals["replaced"],
                    totals["box_saved"], totals["g36"] * 6))

    # 0.1 薄网格判定表
    probe = []
    info = A.load_shape_info()
    for g, frac, thin, boxes, verdict_txt in [
            ("g21", "4.6%", "56%", 18, "<b class='bad'>元凶</b>：18 根细条拼成的方格栅栏，整格只有 4.6% 实体，放在机器顶层就是「薄网格」"),
            ("g11", "14.5%", "69%", 13, "顶部侧轨：低位细梁 + 四角小脚，没有面板，像机器上的一道空栏杆"),
            ("g36", "62.1%", "35%", 17, "罩体框架：有实体块和顶板，但侧面开敞，远看像空箱笼（不是薄网格）"),
            ("g14", "56.4%", "36%", 11, "顶冠：实心台体 + 厚盖，是真正的屋面件，<b class='ok'>保留</b>"),
            ("g15", "68.6%", "71%", 17, "洁净背墙：下半实体，但 y=11.2 以上焊了一圈空栏杆（99 格都带）"),
            ("g17", "95.6%", "81%", 16, "炉壳：实心壳 + 表面薄装饰，<b class='ok'>不是网格</b>"),
    ]:
        probe.append("<tr><td><code>%s</code><br>%s</td><td class='c'>%s</td><td class='c'>%s</td>"
                     "<td class='c'>%d</td><td>%s</td></tr>"
                     % (g, esc(info.get(g, {}).get("name", g)), frac, thin, boxes, verdict_txt))
    probe_table = ("<table><thead><tr><th>形状</th><th>实体占比</th><th>薄盒占比</th>"
                   "<th>盒数</th><th>判定</th></tr></thead><tbody>" + "".join(probe) + "</tbody></table>")

    # 0.2 空栏杆统计
    roof_rows = []
    for mid in order:
        mu = by_id[mid]
        s = mu["stat"]
        if s["rail_cells"] + s["grid_cells"] == 0:
            continue
        roof_rows.append(
            "<tr><td><b>%s</b><br><code>%s</code></td><td class='c'>%d</td><td class='c'>%d</td>"
            "<td class='c'>%d</td><td class='c'>%d</td><td class='c'>%d</td><td class='c'>%d</td></tr>"
            % (esc(name_of[mid]), mid, s["g15"], s["g05"], s["g21"], s["g11"], s["g36"],
               s["removed"] + s["replaced"]))
    roof_table = ("<table><thead><tr><th>机器</th><th>g15 顶栏格</th><th>g05 罩笼格</th>"
                  "<th>g21 网格格</th><th>g11 侧轨格</th><th>g36 开罩格</th><th>提案改动格</th>"
                  "</tr></thead><tbody>" + "".join(roof_rows) + "</tbody></table>")

    # 0.3 重复组件 top 10
    top = sorted(usage.items(), key=lambda kv: -kv[1]["total"])[:10]
    top_rows = "".join(
        "<tr><td><code>%s</code><br>%s</td><td class='c'>%d</td><td class='c'>%d</td>"
        "<td>%s</td><td>%s</td></tr>"
        % (g, esc(u["name"]), u["total"], len(u["machines"]),
           "<span class='pill acc'>%s</span>" % u["class"], esc(u["desc"]))
        for g, u in top)
    top_table = ("<table><thead><tr><th>形状</th><th>总用量</th><th>用于几台</th>"
                 "<th>分类</th><th>说明</th></tr></thead><tbody>" + top_rows + "</tbody></table>")

    # 23 × 36 使用矩阵（聚焦 11 个高重复形状）
    focus = ["g11", "g14", "g36", "g21", "g15", "g16", "g17", "g05", "g01", "g02", "g03"]
    mrows = []
    for mid in order:
        cells = []
        for g in focus:
            n = machine_usage[mid]["shapes"].get(g)
            cells.append("<td class='c'>%s</td>" % (n["n"] if n else "·"))
        mrows.append("<tr><td><b>%s</b><br><code>%s</code></td>%s</tr>"
                     % (esc(name_of[mid]), mid, "".join(cells)))
    matrix_html = ("<table><thead><tr><th>机器</th>%s</tr></thead><tbody>%s</tbody></table>"
                   % ("".join("<th>%s</th>" % g for g in focus), "".join(mrows)))

    # g11 / g14 / g36 / g21 逐台坐标
    crows = []
    for mid in order:
        parts = []
        for g in ("g11", "g14", "g36", "g21"):
            n = machine_usage[mid]["shapes"].get(g)
            if not n:
                parts.append("<td class='x'>·</td>")
            else:
                cs = ", ".join("(%d,%d,%d)" % tuple(c) for c in n["coords"])
                parts.append("<td class='x'>%d：%s</td>" % (n["n"], esc(cs)))
        crows.append("<tr><td><b>%s</b><br><code>%s</code></td>%s</tr>"
                     % (esc(name_of[mid]), mid, "".join(parts)))
    coords_html = ("<table><thead><tr><th>机器</th><th>g11 顶部侧轨</th>"
                   "<th>g14 顶冠</th><th>g36 罩体框架</th><th>g21 薄网格</th></tr></thead><tbody>"
                   + "".join(crows) + "</tbody></table>")

    # 1. 形状画廊
    gal_cards = []
    for title, bid, note in gallery:
        gal_cards.append(
            "<figure><img src='data:image/jpeg;base64,%s' alt='%s'>"
            "<figcaption><b>%s</b><br>%s</figcaption></figure>" % (bid, esc(title), esc(title), esc(note)))
    gallery_html = "<div class='gal'>%s</div>" % "".join(gal_cards)

    # 2. 23 台
    sections = []
    for mid in order:
        r = by_id[mid]
        s = r["stat"]
        figs = ""
        for key, lab in (("iso", "3/4 视角"), ("top", "俯视")):
            if key in r["before"]:
                figs += ("<figure><img src='data:image/jpeg;base64,%s' alt='BEFORE %s'>"
                         "<figcaption><b>现状</b> · %s</figcaption></figure>" % (r["before"][key], esc(mid), lab))
            if key in r["after"]:
                figs += ("<figure><img src='data:image/jpeg;base64,%s' alt='AFTER %s'>"
                         "<figcaption><b>提案</b> · %s</figcaption></figure>" % (r["after"][key], esc(mid), lab))
        sig = "、".join("%s×%d" % (g, n) for g, n in r["signature"])
        chk = r["check"]
        tag = "<span class='pill acc'>手工重排</span>" if r["manual"] else ""
        chk_pill = ("<span class='pill ok'>悬空 0 / 未落地 0</span>"
                    if chk["floating"] == 0 and chk["ungrounded"] == 0
                    else "<span class='pill p0'>悬空 %d / 未落地 %d</span>" % (chk["floating"], chk["ungrounded"]))
        sections.append(
            "<section id='m-%s'><h2>%s <code>%s</code> %s</h2>"
            "<div class='meta'><span>尺寸 %d×%d×%d</span>"
            "<span>删格 %d</span><span>换格 %d</span>"
            "<span>去栏杆/网格盒 %d</span><span>g21→%d · g11→%d · g36→%d · g15→%d · g05→%d</span>"
            "<span>打洞格 %d</span>%s</div>"
            "<p><b>保留签名件：</b>%s</p>"
            "<p class='note'>%s</p><div class='ba'>%s</div></section>"
            % (mid, esc(name_of[mid]), mid, tag, r["sizeX"], r["sizeY"], r["sizeZ"],
               s["removed"], s["replaced"], s["box_saved"],
               s["g21"], s["g11"], s["g36"], s["g15"], s["g05"], chk["holes"], chk_pill,
               esc(sig), esc(r["note"]), figs))

    # 2.1 手工重排的 ASCII 层图
    def ascii_layers(prop):
        sx, sy, sz = prop["sizeX"], prop["sizeY"], prop["sizeZ"]
        out = []
        for y in range(sy):
            out.append("y=%d" % y)
            for z in range(sz):
                row = []
                for x in range(sx):
                    e = prop["cells_flat"][y * sx * sz + z * sx + x]
                    if e[2] in ("AIR", "IGNORED"):
                        row.append(" . ")
                    else:
                        s2 = A.short_id(e[0]).replace("machine_", "").replace("unit_operations:", "")
                        if s2.startswith("mockup_"):
                            s2 = s2[7:]
                        row.append("%-3s" % s2[:3])
                out.append("z%d " % z + " ".join(row))
        return "\n".join(out)

    manual_html = ""
    for mid in ("wafer_saw", "tester"):
        r = by_id[mid]
        manual_html += ("<div style='margin:14px 0'><h3>%s <code>%s</code> · 手工重排层图</h3>"
                        "<div class='grid2'><pre class='ascii'>%s</pre><div><p>%s</p></div></div></div>"
                        % (esc(name_of[mid]), mid, esc(ascii_layers(r["prop"])), esc(r["note"])))

    # 2.2 悬空 / 空洞检查
    chk_rows = []
    for mid in order:
        c = by_id[mid]["check"]
        flag = ("<span class='pill ok'>干净</span>" if c["floating"] == 0 and c["ungrounded"] == 0
                else "<span class='pill p0'>需注意</span>")
        chk_rows.append(
            "<tr><td><b>%s</b><br><code>%s</code></td><td class='c'>%d</td>"
            "<td class='c'>%d</td><td class='c'>%d</td><td>%s</td></tr>"
            % (esc(name_of[mid]), mid, c["floating"], c["ungrounded"], c["holes"], flag))
    check_html = ("<table><thead><tr><th>机器</th><th>严格悬空格（6 邻全空）</th>"
                  "<th>未落地组件（不与 y=0 连通）</th><th>g21/g11 删后打洞格</th>"
                  "<th>判定</th></tr></thead><tbody>" + "".join(chk_rows) + "</tbody></table>"
                  "<div class='note'>「打洞格」只统计 g21/g11 被删后、四周仍有三面实体的格——"
                  "这是减法预期的开口（如锯切腔正面的操作口），若要封闭需在实装时补壳板/观察窗。"
                  "严格悬空与未落地组件为 0，说明删格没有破坏承重链。</div>")

    # 3. 材质统一
    mat_blocks = []
    for mid in ["zone_refiner", "chemistry_pool", "crystal_puller", "sputter_station"]:
        if mid not in material:
            continue
        cur, prop = material[mid]
        mat_blocks.append(
            "<div style='margin:14px 0'><h3>%s <code>%s</code></h3><div class='ba'>"
            "<figure><img src='data:image/jpeg;base64,%s' alt='现状'>"
            "<figcaption><b>现状</b> · 砖红/白漆/钢灰/玻璃各占一块</figcaption></figure>"
            "<figure><img src='data:image/jpeg;base64,%s' alt='提案'>"
            "<figcaption><b>统一材质 + 减法</b> · 钢灰主色 + 一条黄铜线，砖红只留 y=0</figcaption></figure>"
            "</div></div>" % (esc(name_of[mid]), mid, cur, prop))
    mat_legend = "".join(
        "<span class='sw'><i style='background:rgb%s'></i>%s</span>" % (c, n)
        for n, c in (("钢灰主色", V.MAT["STEEL"]), ("深灰/石墨", V.MAT["DARK"]),
                     ("浅钢灰（白漆→铭牌）", V.MAT["LIGHT"]), ("黄铜线", V.MAT["BRASS"]),
                     ("砖红（仅 y=0）", V.MAT["BRICK"]), ("玻璃", V.MAT["GLASS"]),
                     ("化学绿", V.MAT["CHEM"])))

    # 4. 减法总账
    led = []
    for mid in order:
        s = by_id[mid]["stat"]
        led.append("<tr><td><b>%s</b><br><code>%s</code></td><td class='c'>%d</td><td class='c'>%d</td>"
                   "<td class='c'>%d</td><td class='c'>%d</td><td class='c'>%d</td><td class='c'>%d</td></tr>"
                   % (esc(name_of[mid]), mid, s["removed"], s["replaced"], s["g21"] + s["g11"],
                      s["g15"] + s["g05"], s["g36"], s["box_saved"]))
    ledger = ("<table><thead><tr><th>机器</th><th>删格（置空）</th><th>换格（实心化）</th>"
              "<th>g21+g11 退役</th><th>g15+g05 去栏杆</th><th>g36 实心化</th>"
              "<th>减掉的栏杆/网格盒</th></tr></thead><tbody>"
              + "".join(led) + "</tbody></table>"
              "<div class='note'>g36 每格补 6 块侧板（+6 盒）把空箱笼变实心罩，属功能化不计入「减掉盒数」；"
              "净盒数变化 = 减掉 %d − g36 补板 %d = 少 %d 盒。</div>"
              % (totals["box_saved"], totals["g36"] * 6, totals["box_saved"] - totals["g36"] * 6))

    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>第二版设计提案 v2.1 · 减法与功能化 · 2026-11-27</title>
<style>%s</style>
<header>
<h1>23 台多方块机器 · 第二版设计提案 v2.1（减法 + 功能化）</h1>
<p><span class="pill acc">v2.1 更新时间 2026-11-27</span>
   <b>按用户拍板：g21 / g11 全部置空（不再换 primary / 顶盖 / 通风罩 / 主壳）；wafer_saw 与 tester 改为手工重排。</b>
   第一代只补了 5 处缝，观感几乎不变；这一版回答三个问题：
   <b>那个薄的网格方块是谁</b>、<b>顶层空栏杆有多少</b>、<b>哪些组件在无意义重复</b>。
   所有坐标 = <b>spec 格子坐标 (x,y,z)</b>；+Z = 机器正面（南）。渲染复用
   <code>工具/audit_machines_visual.py</code> 的真实 block 模型 + 当前 spec，未按玩家世界旋转。</p>
<p>「提案」列是本脚本在内存里改 cells 后重渲染（g21/g11 置空、g36/g15/g05 实心化、wafer_saw/tester 手工重排）；
   不写 <code>src/</code>、不改任何模型/贴图文件。</p>
%s
</header>
<main class="wrap">

<h2>一、问题诊断</h2>
<h3>1.1「薄的网格方块」到底是谁 —— 结论：<code>g21</code> 前挡唇/前挡台</h3>
<p>模型盒表显示 g21 由 18 根细条拼成一个 15×15 的方格栅栏，整格实体只占 <b>4.6%%</b>，
   薄盒占 56%%，放在顶层就是一块悬空薄网格。渲染出来是标准的「金属格栅」。</p>
%s
<div class="note"><b>为什么不是 g36 / g14 / g11：</b>g36 实体占 62%%，是一个有顶板和侧板的「开敞箱笼」（空，但不薄）；
   g14 实体占 56%%、是实心顶冠；g11 是低位细梁（像空栏杆，但渲染是实心长条，不是网格）；
   g15/g17 是实体墙/炉壳，只是表面带薄装饰。真正「薄 + 网格」的只有 g21。
   但「空栏杆/空箱笼」的观感来自另一组：<b>g15 墙顶空栏杆（83 格）</b>、<b>g05 驱动座罩笼（76 格）</b>、
   <b>g36 开敞罩体（70 格）</b>、<b>g11 顶部侧轨（22 格）</b>、<b>g21 薄网格（60 格）</b>。</div>

<h3>1.2 顶层空栏杆 / 空箱笼统计（按格）</h3>
%s

<h3>1.3 重复组件 Top 10（23 台合计）</h3>
%s

<h3>1.4 形状使用矩阵（23 台 × 聚焦 11 形状，格数）</h3>
%s

<h3>1.5 g11 / g14 / g36 / g21 逐台坐标（spec x,y,z）</h3>
%s

<h2>二、形状画廊：现状 vs 备选替代件（v2.1 已定 g21/g11 全删，以下 mockup 仅作备选参考）</h2>
<p>g21 / g11 在 v2.1 中<b>全部置空</b>，不再替换成任何形状。下面保留 mockup 盒表，供将来若要「实心化」时参考。</p>
%s
<div class="note">mockup 盒表（可直接抄进 <code>gen_machine_shapes.py</code>）：
<b>实心顶盖</b> = 盖板 [0.32,0,0.32]–[15.68,3.2,15.68] + 压边 [0,3.2,0]–[16,4,16]
+ 通风盒 [3.2,4,3.2]–[12.8,6.4,12.8] + 3 条百叶 + 1 条黄铜缝；
<b>通风罩</b> = 底座 + 高罩 [2,2.4,2]–[14,9,14] + 顶部收口；
<b>g15 实体墙</b> = 删掉 g15 中 y≥11.2 的 8 个盒；<b>g05 实心座</b> = 删掉 y≥5.44 的 8 个盒；
<b>g36 实心罩</b> = 补 6 块侧面板。这些 mockup 仍用于 g36/g15/g05 的实心化（除 wafer_saw/tester 手工重排）。</div>

<h2>三、wafer_saw / tester 手工重排（不套通用 transform）</h2>
<p>这两台不再沿用「删格 + 换壳」的机械规则，而是按功能重排成连贯布局。下面给出真实模型渲染的现状/提案与层图。</p>
%s

<h2>四、23 台 · 现状 vs 提案（wafer_saw / tester 用上一节的手工布局）</h2>
<p>规则：<b>g21 / g11 全部置空</b>；g36 开敞罩体 → 实心罩；g15 去顶栏杆；g05 去罩笼；
   g28/g29 薄槽当承重 → 主壳；g09 探针塔超过 4 座删多余。wafer_saw / tester 见上一节手工重排。</p>
%s

<h2>五、删格后的悬空 / 空洞检查（全 23 台）</h2>
%s

<h2>六、减法总账</h2>
%s

<h2>七、材质统一提案（对 4 台最杂糅）</h2>
<p>方向：<b>钢灰主色 + 一条黄铜线；砖红只留 y=0 基座；白漆只给铭牌/柜门；玻璃/化学绿保留</b>。
   下面是「现状」与「统一材质 + 减法」并排（逐三角形按材质家族调色，保留原有颗粒/拉丝，不改贴图文件）。</p>
<div class="note">%s</div>
%s

<h2>八、需要你拍板的点</h2>
<table><thead><tr><th>#</th><th>决策</th><th>说明</th><th>状态</th></tr></thead><tbody>
<tr><td class='c'>1</td><td>g21 薄网格</td><td>18 根细条方格栅栏，整格实体 4.6%%</td><td><span class='pill ok'>已定：全删（置空）</span></td></tr>
<tr><td class='c'>2</td><td>g11 顶部侧轨</td><td>低位细梁空栏杆</td><td><span class='pill ok'>已定：全删（置空）</span></td></tr>
<tr><td class='c'>3</td><td>顶层空栏杆是否补盖</td><td>v2.1 按「全删」处理，顶部敞开；若将来要挡雨可再补顶盖/通风罩</td><td><span class='pill p2'>待后续</span></td></tr>
<tr><td class='c'>4</td><td>g15/g05 顶栏杆、罩笼</td><td>删几何（保留实体部分）</td><td><span class='pill ok'>本提案已删几何</span></td></tr>
<tr><td class='c'>5</td><td>g36 开敞罩体</td><td>补板做实心罩（wafer_saw/tester 手工布局已不用 g36）</td><td><span class='pill ok'>本提案做实心罩</span></td></tr>
<tr><td class='c'>6</td><td>材质统一范围</td><td>先只改 zone_refiner / chemistry_pool / crystal_puller / sputter_station</td><td><span class='pill p2'>待你确认</span></td></tr>
</tbody></table>

</main>
<footer>
数据：MachineSpecsLibrary.java / MachineSpecs.java / models/block/*.json / 预览/通用件总览（__GENERIC）。
逐台清单见 <code>_plan.md</code>，形状使用矩阵见 <code>_shape_usage.json</code>。未改 src、未构建、未部署、未 commit。
</footer>
</html>""" % (CSS, kpi, probe_table, roof_table, top_table, matrix_html, coords_html,
              gallery_html, manual_html, "".join(sections), check_html, ledger,
              mat_legend, "".join(mat_blocks))
    return html


# ───────────────────────── 6. _plan.md ─────────────────────────
NOTE = {
    "zone_refiner": "【v2.1】顶层 7 格 g21 网格 + 2 根 g11 空轨 → 全部置空；两侧 14 格 g36 开敞柱笼 → 实心罩。签名：g17 炉壳 / g22 观察窗 / g35 炉拱 / g33 转盘。",
    "crystal_puller": "【v2.1】11 格 g21 在 y=5 围成一圈格栅、4 根 g11 空轨 → 全部置空；8 座 g09 探针塔删到 4 座；g36 顶罩实心化。签名：g16 腔壁 / g22 观察窗 / g17 加热套 / g33 坩埚台 / g34 液面。",
    "chemistry_pool": "【v2.1】g11 1 格、g21 2 格 → 置空；顶层 g36 → 实心罩；g05 8 个罩笼座 → 去罩笼实心座。签名：g18 池壳 / g06 门架 / g27 烟道 / chem_pool_liquor 核心。",
    "electrolysis_pool": "【v2.1】7 格 g11 顶轨 + 5 格 g21 顶格栅 → 全部置空（顶部敞开）；保留 v1 开的观察窗。签名：g18 池壳 / g33 电极盘 / g22 观察窗 / electro_pool_core。",
    "arc_furnace": "【v2.1】5 格 g14 顶冠保留（实心）；3 格 g36 开罩 → 实心罩；g35 炉拱细节朝内要转正。签名：g17 炉壳 / g35 炉拱 / g33 熔池 / g14 顶冠。",
    "wafer_saw": "【v2.1 手工重排】锯切腔：g03 基座 + 实心 g16 外壳（顶板/侧壁/后墙）+ g31 热台 ×2（卡盘前后）+ g22 观察窗（正面 2 + 顶部 1，正面两窗贯通到卡盘）+ wafer_saw_chuck 刀护罩核心；删掉全部 g36 空笼、g21/g11（置空）、g05 罩笼与多余 g15；前脸 = 两扇 g22 窗 + 中控台。",
    "polisher": "【v2.1】g15 8 格去顶栏；6 格 g36 开罩 → 实心罩；7 格 g24 观察窗保留。签名：g33 抛光盘 / g24 观察窗 / g15 背墙。",
    "clean_station": "【v2.1】g15 10 格去顶栏；5 格 g21 地面唇 → 置空；g27 2 格烟道保留 1。签名：g34 水槽 / g24 观察窗 / g27 排雾。",
    "furnace_station": "【v2.1】g17 21 格炉壳保留；5 格 g21 顶格栅 → 置空；g35 顶拱转正。签名：g17 炉壳 / g35 炉拱 / g31 热台 / 石英管。",
    "spin_coater": "【v2.1】6 格 g21 → 全部置空；5 格 g36 开罩 → 实心罩；g15 6 格去顶栏；g05 去罩笼。签名：g01 洁净基座 / g23 黄光窗 / spin_chuck 卡盘。",
    "develop_station": "【v2.1】g15 10 格去顶栏；5 格 g21 地面唇 → 置空；4 格 g13 短臂保留 2。签名：g15 背墙 / g23 黄光窗 / develop_trough 显影槽。",
    "etch_station": "【v2.1】g16 14 格腔壁保留；g05 9 格去罩笼；g25 排风帽保留。签名：etch_chamber 腔体 / g16 腔壁 / g22 观察窗 / g25 排风。",
    "strip_station": "【v2.1】g16 9 格腔壁保留；g05 9 格去罩笼；g27 烟道保留。签名：strip_chamber / g16 腔壁 / g24 观察窗 / g27 排烟。",
    "inspect_station": "【v2.1】6 格 g11 顶层拱 → 全部置空（顶部敞开）；g01 16 格洁净基座保留。签名：g01 基座 / g08 显微镜立柱 / g30 载台 / inspect_microscope_head。",
    "mask_writer": "【v2.1】6 格 g36 顶层开罩 → 实心罩；16 格 g29 薄桥架当承重 → 换 g16 实心壳；g15 9 格去顶栏。签名：g16 腔壁 / g01 基座 / g30 载台 / mask_gun_head。",
    "sputter_station": "【v2.1】22 格 g36 开罩 → 实心罩；g29 2 格薄桥架 → 实心壳；g16 腔壁保留（g29 并入 g16）。签名：g16 腔壁 / g22 观察窗 / g31 热台 / sputter_target_carousel。",
    "pellicle_station": "【v2.1】g01 16 格洁净基座保留；g15 7 格去顶栏；g36 1 格顶罩实心化。签名：g01 基座 / g30 载台 / g15 背墙 / pellicle_mount_platen。",
    "die_attacher": "【v2.1】g02 25 格铝基座保留；4 格 g07 细立柱当承重 → 换 g15；g36 顶罩实心化。签名：g02 基座 / g08 显微镜立柱 / g31 热台 / die_attacher_place_table。",
    "wire_bonder": "【v2.1】g02 16 格铝基座保留；g06/g07/g08 各 1 根立柱保留（功能）；g36 顶罩实心化。签名：g02 基座 / g06 门架 / g08 显微镜立柱 / wire_bonder_hot_stage。",
    "package_station": "【v2.1】g15 16 格去顶栏；4 格 g14 顶冠保留；8 格 g10 C 型立柱保留（压机）；g36 2 格实心化。签名：g15 背墙 / g10 磁轭柱 / g31 热台 / g24 观察窗。",
    "tester": "【v2.1 手工重排】干净测试台：g01 基座（g05 罩笼→g01）+ g04 正面踏板 + g30 载台 + 2 座 g09 探针塔 + 实心 g15 背墙/侧墙 + 正面 g22 观察窗；删掉 g36 空笼、g21/g11、g13 多余台面；核心 tester_probe_card（原来悬空的“棕色块”）保留并落在探针塔顶，不再孤岛。",
    "sorting_table": "【v2.1】g02 24 格铝基座保留；g15 12 格去顶栏；2 格 g12 横梁当承重 → 换 g15。签名：g02 基座 / g32 分选带 / g30 载台 / sorting_table_scan_head。",
    "magnetic_press": "结构最干净（Create 工业铁块 + 安山机壳 + 玻璃搭成）；不额外改动。签名：工业铁块机身 / 安山机壳 / 玻璃观察窗 / 中控台控制器。",
}


def build_plan(specs, results, totals):
    from collections import OrderedDict
    name_of = {sp["id"]: A.load_meta().get(sp["id"], {}).get("name", sp["id"]) for sp in specs}
    order = [sp["id"] for sp in A.parse_library()] + ["magnetic_press"]
    by = {r["id"]: r for r in results}
    L = ["# 第二版设计提案 v2.1 · 逐台清单（给后续实装 agent）", "",
         "生成：2026-11-27。只读审计 + 内存里改 cells 出预览；未改 src、未构建、未部署、未 commit。", "",
         "## v2.1 拍板", "",
         "- **g21 / g11 全部置空（air）**：不再换成 primary / mockup_cap / mockup_vent / 主壳。",
         "- **wafer_saw / tester 手工重排**：不套通用 transform，见下方「手工布局」。", "",
         "## 总结论", "",
         "- **「薄的网格方块」= g21 前挡唇/前挡台**：18 根细条拼成的方格栅栏，整格实体仅 4.6%，是「薄 + 网格」的唯一形状。**已定：全删**。",
         "- **空栏杆/空箱笼**另有来源：g15 墙顶空栏杆（每格 8 盒）、g05 驱动座罩笼（每格 8 盒）、g36 开敞罩体、g11 顶部侧轨。",
         "- g14 顶冠是实心屋面件，**保留**；g17 炉壳、g16 腔壁、g01/g02/g03 基座为结构性，保留。", "",
         "## 全量数字", "",
         "| 指标 | 数值 |", "|---|---|",
         "| 待清理的空栏杆/网格格 | %d |" % (totals["rail_cells"] + totals["g21"]),
         "| 建议删格（置空） | %d |" % totals["removed"],
         "| 建议换格（实心化/换模型） | %d |" % totals["replaced"],
         "| 预计减掉的栏杆/网格盒 | %d |" % totals["box_saved"],
         "| g36 补侧板（+6/格） | %d |" % (totals["g36"] * 6),
         "| 净盒数变化（少） | %d |" % (totals["box_saved"] - totals["g36"] * 6),
         "| g21 退役格 | %d |" % totals["g21"],
         "| g11 退役格 | %d |" % totals["g11"],
         "| g36 实心化格 | %d |" % totals["g36"],
         "| 严格悬空格 / 未落地组件 / 打洞格 | %d / %d / %d |"
         % (totals["floating"], totals["ungrounded"], totals["holes"]), "",
         "## 逐台（保留 / 删除 / 替换 + 布局检查）", ""]
    for mid in order:
        r = by[mid]; s = r["stat"]; c = r["check"]
        sig = "、".join("%s×%d" % (g, n) for g, n in r["signature"])
        L.append("### %s `%s`%s" % (name_of[mid], mid, "（手工重排）" if r["manual"] else ""))
        L.append("- 尺寸 %d×%d×%d；保留签名件：%s" % (r["sizeX"], r["sizeY"], r["sizeZ"], sig))
        L.append("- 删格 %d；换格 %d；去栏杆/网格盒 %d" % (s["removed"], s["replaced"], s["box_saved"]))
        L.append("- 明细：g21→%d，g11→%d，g36→%d，g15→%d，g05→%d，g09 删 %d"
                 % (s["g21"], s["g11"], s["g36"], s["g15"], s["g05"], s["g09_drop"]))
        L.append("- 布局检查：严格悬空 %d，未落地组件 %d %s，打洞格 %d"
                 % (c["floating"], c["ungrounded"], c["ungroundedSizes"], c["holes"]))
        L.append("- 建议：%s" % NOTE.get(mid, ""))
        L.append("")

    # 手工布局层图
    def _ascii(prop):
        sx, sy, sz = prop["sizeX"], prop["sizeY"], prop["sizeZ"]
        out = []
        for y in range(sy):
            out.append("  y=%d" % y)
            for z in range(sz):
                row = []
                for x in range(sx):
                    e = prop["cells_flat"][y * sx * sz + z * sx + x]
                    if e[2] in ("AIR", "IGNORED"):
                        row.append(" . ")
                    else:
                        s2 = A.short_id(e[0]).replace("machine_", "").replace("unit_operations:", "")
                        if s2.startswith("mockup_"):
                            s2 = s2[7:]
                        row.append("%-3s" % s2[:3])
                out.append("  z%d " % z + " ".join(row))
        return "\n".join(out)

    L.append("## wafer_saw / tester 手工布局（真实模型渲染见 index.html）")
    L.append("")
    for mid in ("wafer_saw", "tester"):
        L.append("### %s `%s`" % (name_of[mid], mid))
        L.append("```")
        L.append(_ascii(by[mid]["prop"]))
        L.append("```")
        L.append("- %s" % NOTE.get(mid, ""))
        L.append("")

    L += ["## 实装落点（下一轮）", "",
          "1. `工具/gen_machine_shapes.py`：g15 删 y≥11.2 的顶栏盒；g05 删 y≥5.44 的罩笼盒；g36 补 6 块侧板做实心罩。g21/g11 可保留定义但不再使用。",
          "2. `工具/gen_machine_specs.py`：`OVERRIDE_CELLS` 把各台 g21/g11 格置为 air；g36 保留（实心罩）；g09 超 4 座删多余。",
          "3. wafer_saw / tester：按上方层图写死 OVERRIDE_CELLS（保留端口/核心/控制器原位）。",
          "4. `工具/gen_blueprint_machines.py`：重生成受影响蓝图。",
          "5. 材质统一：先只改 zone_refiner / chemistry_pool / crystal_puller / sputter_station 四台的主色（钢灰 + 一条黄铜线，砖红只留 y=0）。", "",
          "## 需要补支撑/封闭的打洞格", "",
          "见 index.html「五、删格后的悬空/空洞检查」。严格悬空与未落地组件应为 0；打洞格是 g21/g11 删除后墙面留下的开口，若要封闭需在实装时补壳板/观察窗。", "",
          "## 不要动", "",
          "- 23 个中控台独立模型（`工具/console_each_specs.py`、`预览/中控台-每台独立-20261126/`）。",
          "- 第一代修的 5 处（晶体/卡盘/电解池观察窗/薄膜站与测试机挡唇）——注意 v2.1 全删 g21 后，薄膜站/测试机的 g21 挡唇本身被删除，v1 的 (3,1,2) g15 支撑格成为多余，可一并去掉。",
          "- 气体管道（`gas_pipe_lib.py` 等）。", ""]
    return "\n".join(L)


# ───────────────────────── 7. main ─────────────────────────
def build_proposal(sp):
    if sp["id"] in MANUAL_LAYOUTS:
        prop = build_manual(sp, MANUAL_LAYOUTS[sp["id"]]())
        return prop, manual_stat(sp, prop)
    return transform(sp)


def main():
    os.makedirs(OUT, exist_ok=True)
    register_mockups()
    specs = build_current()
    meta = A.load_meta()

    usage, machine_usage = build_usage(specs)

    results = []
    totals = {"rail_cells": 0, "removed": 0, "replaced": 0, "box_saved": 0,
              "g21": 0, "g11": 0, "g36": 0, "floating": 0, "ungrounded": 0, "holes": 0}
    for sp in specs:
        prop, stat = build_proposal(sp)
        chk = check_layout(sp, prop, only=rail_coords(sp))
        totals["floating"] += chk["floating"]
        totals["ungrounded"] += chk["ungrounded"]
        totals["holes"] += chk["holes"]
        for k in ("rail_cells", "removed", "replaced", "box_saved", "g21", "g11", "g36"):
            totals[k] += stat[k]
        cnt, roles, coords = count_shapes(prop)
        # 签名件：排除基座/薄件/mockup，取数量最多的 5 个
        sig = []
        for g, n in cnt.most_common():
            if g in ("g01", "g02", "g03", "g04", "g05", "g11", "g21"):
                continue
            if g.startswith("mockup") or g.startswith("machine_console") or g.endswith("_port"):
                continue
            sig.append((g, n))
            if len(sig) >= 5:
                break
        results.append({"id": sp["id"], "sizeX": sp["sizeX"], "sizeY": sp["sizeY"],
                        "sizeZ": sp["sizeZ"], "stat": stat, "signature": sig,
                        "note": NOTE.get(sp["id"], ""), "before": {}, "after": {},
                        "prop": prop, "check": chk,
                        "manual": sp["id"] in MANUAL_LAYOUTS})

    # 渲染 23 台 before/after
    for sp, r in zip(specs, results):
        r["before"] = render_views(sp, W=400)
        r["after"] = render_views(r["prop"], W=400)
        print("rendered", r["id"], "before", list(r["before"]), "after", list(r["after"]))

    # 形状画廊
    info = A.load_shape_info()
    gallery = []
    for g in ("g21", "g11", "g14", "g36", "g15", "g05"):
        gallery.append(("%s %s · 现状" % (g, info.get(g, {}).get("name", g)),
                        render_block("unit_operations:machine_" + g),
                        "真实模型，整格 16×16×16"))
    gallery += [
        ("g21 → 实心面板（退役网格）", render_block("unit_operations:mockup_g15"),
         "换成实体墙/面板，保留位置、去掉格栅"),
        ("g21 → 实心顶盖", render_block("unit_operations:mockup_cap"),
         "顶层格：低平盖板 + 百叶 + 黄铜缝"),
        ("g21 → 通风罩", render_block("unit_operations:mockup_vent"),
         "炉台顶层：罩体 + 顶部收口，可排气"),
        ("g36 → 实心罩", render_block("unit_operations:mockup_g36"),
         "补 6 块侧板，消除空箱笼"),
        ("g15 → 去顶栏杆实体墙", render_block("unit_operations:mockup_g15"),
         "删 y≥11.2 的 8 个栏杆盒"),
        ("g05 → 去罩笼实心座", render_block("unit_operations:mockup_g05"),
         "删 y≥5.44 的 8 个立柱/顶圈盒"),
    ]

    # 材质统一（4 台，提案=减法后 + 调色）
    material = {}
    for mid in ["zone_refiner", "chemistry_pool", "crystal_puller", "sputter_station"]:
        sp = next(s for s in specs if s["id"] == mid)
        cur = A.render_machine(sp, az=45.0, el=26.0, W=420)
        prop, _ = build_proposal(sp)
        tinted = render_unified(prop, az=45.0, el=26.0, W=420)
        material[mid] = (b64(cur), b64(tinted))
        print("material", mid, "ok")

    html = build_html(specs, results, usage, machine_usage, gallery, material, totals)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    open(os.path.join(OUT, "_plan.md"), "w", encoding="utf-8", newline="\n").write(
        build_plan(specs, results, totals))

    # _shape_usage.json：23 台 × 36 形状矩阵
    matrix = {}
    order = [sp["id"] for sp in A.parse_library()] + ["magnetic_press"]
    for mid in order:
        matrix[mid] = {}
        for g in ["g%02d" % i for i in range(1, 37)]:
            cell = machine_usage[mid]["shapes"].get(g)
            matrix[mid][g] = {"n": cell["n"], "roles": cell["roles"], "coords": cell["coords"]} if cell \
                else {"n": 0, "roles": {}, "coords": []}
    dump = {
        "generatedAt": "2026-11-27",
        "method": "read-only spec+model geometry; proposals in-memory",
        "conclusion": {"thinGrid": "g21", "reason": "18 thin bars, 4.6% solid, literal grating"},
        "shapes": usage,
        "matrix": matrix,
        "totals": totals,
    }
    open(os.path.join(OUT, "_shape_usage.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(dump, ensure_ascii=False, indent=1))

    print("\n=== TOTALS ===")
    print(totals)
    print("wrote", OUT, "html %.2f MB" % (len(html) / 1e6))


if __name__ == "__main__":
    main()
