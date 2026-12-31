#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_gas_pump_assets.py -- 往复气泵 gas_pump 的**资产真值生成器**（写 src）。

2026-12-30 模型细化 + 贴图更新实装（预览/气体泵细化-20261230 定案）：
  1) 程序化盒表 build_new_full_elements()（123 件；手轮/传动座 7+7 从现有
     src 模型原样并入）；当前框架端口 port_socket()（暖瓷 10x10 法兰 +
     黄铜(进)/紫铜(出)压环 + 8x8 管口 + 深暖炭内腔 #1a1816）；拆出全量 / body
     [_lit|_vert|_vert_lit|_rev|_rev_lit|_rev_vert|_rev_vert_lit] / drive /
     wheel[_vert] 共 12 份模型（with_rev_marks 端口格内相对位置对调 56 面）。
  2) 图集：现有 src gas_pump.png 上原位重绘 9 枚瓦片（GAUGE + 端口 4 枚 +
     SIGHT/NAMEPLATE/VENT/BORE；画笔真值在 工具/pump_lib.py）；power off/on 不变；
     旧纯黑格 (64,0)/(0,32) 保留并继续点名豁免。
  3) blockstate（32 变体）/ 物品模型 / 战利品表 / 碰撞盒打印（2026-12-30 起
     TARGET_BOXES=20，与全量模型同步：20 盒 / 参照 2556 / 并集 2620 / 过填 1.025）。

幂等：重跑产出与 预览/气体泵细化-20261230/new/ 逐字节一致。只写 src（本脚本用途）。

🔴 本脚本不许无参数静默 exit 0（本工程刚踩过「假绿」的坑）：
   必须显式传 --write（落盘 + 打印）或 --check（只打印不落盘），否则退出码 2。

用法（工程根目录）：
    python 工具/gen_gas_pump_assets.py --check     # 只打印
    python 工具/gen_gas_pump_assets.py --write     # 落盘 + 打印
"""

import copy
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pool_lib as PL
import socket_lib as SL          # noqa: E402  (prune_zero_face_elements)
import pump_lib as PLIB          # noqa: E402  (the port-mark tile table)

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

USAGE = ("usage: python %s --write | --check" % os.path.basename(__file__))

if "--write" not in sys.argv and "--check" not in sys.argv:
    sys.stderr.write(
        "[错误] 本脚本不允许无参数静默运行。必须显式传 --write 或 --check。\n%s\n" % USAGE)
    sys.exit(2)

CHECK_ONLY = "--check" in sys.argv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = os.path.join(ROOT, "预览", "气体泵", "mc", "src", "main",
                      "resources", "assets", "unit_operations")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")

BLOCK_ID = "gas_pump"
SRC_MODEL = "pump_r"
TEX_REF = "unit_operations:block/gas_pump"

FACINGS = [("north", 0), ("east", 90), ("south", 180), ("west", 270)]
# 🔴 2026-12-30：用户要求「给往复气泵的模型细化一下碰撞箱」⇒ 由 10 改为 20，
#    与当前全量模型（123 elements，含手轮 7 件 + 流向牌）同步：
#    refVol=2556、shapeVol=2620、overfill=1.025（旧 10 盒表 shapeVol=3004 / 1.175）。
#    改这个数必须同步 GasPumpShapes.BOXES/MAX_BOXES、UnitOperationsSelfTest 第 28 组
#    （GAS_PUMP_BOXES / GAS_PUMP_REF_VOLUME）与 工具/check_collision_table_policy.py。
TARGET_BOXES = 20

# 手轮组：element 名前缀（pump_lib.WHEEL_GROUP = "wheel"）。
WHEEL_PREFIX = "wheel."

# ── 2026-10-04：接应力（南面传动座转起来）+ 小红灯 ──────────────────────────
# 🔴 运动组 = 传动座那几件（z ≥ 14.8），**drive.pad 静止**（它与 housing 有 0.2 px
#    既有嵌入，转起来会打架）。轴 = Z、轴心 (x=8.000, y=8.000)（从 drive.flange 的
#    x,y ∈ [5,11] 实测取中）；扫掠半径 4.243（6×6 方形法兰的角点）。
DRIVE_ROTATING = ("drive.flange", "drive.end", "drive.bore",
                  "drive.bolt.0", "drive.bolt.2", "drive.bolt.4", "drive.bolt.6")

# 🔴 小红灯：**气缸头正面（朝北那块最外的板）左侧竖条**。
#    机壳北面被气缸头挡到 0 像素可见 ⇒ 不能用；气缸头正面被 gland + 8 颗螺栓占满，
#    整块最大自由方块只有 1.2 px，这条竖条是逐 0.5 px 扫出来的唯一空档。
PUMP_LAMP = ((3.0, 4.1, -2.5), (4.2, 7.2, -2.0))
LAMP_FACES = ("north", "east", "west", "up", "down")   # south 贴着气缸头 ⇒ 不出面
LAMP_UV_LENS = [0.0, 0.0, 4.0, 4.0]
LAMP_UV_BODY = [4.0, 0.0, 8.0, 4.0]
LAMP_BLOCK_LIGHT = 7        # 与 GasKinetics.INDICATOR_BLOCK_LIGHT 同值
LAMP_PX = 16


# ── 2026-10-05：竖直形态（axis_along_first=true）的模型 ──────────────────────
# 🔴 为什么必须【烘】一份转好的模型，而不是靠 blockstate 的 x/y 旋转：
#    本块 authored 的气缸轴 = X（in.* 西 / out.* 东）。而 blockstate 只提供
#    Ry(y)∘Rx(x)（原版 BlockModelRotation），Rx 不动 X ⇒ **flow 永远是水平的**，
#    竖直（X→Y）**无法**用 blockstate 旋转表达。⇒ 必须把「绕 Z 转 90°」烘进模型。
#    烘出来的是 M'' = Rz(90)·M：气缸沿 Y（出气朝上）、传动座仍在南面（Rz 不动 Z 轴、
#    且传动座在方块中心的正方框里 ⇒ 逐像素不变，故 gas_pump_drive.json 不用另开一份）。
VERT_SUFFIX = "_vert"

# ── 2026-10-06：反转孪生的名字后缀 ─────────────────────────────────────────
# 🔴 反转版是**另开一份模型**（不是把正转版改一改）：blockstate 每一位组合要指到
#    一份现成的模型，所以四份反转机身各占一个文件名。命名**把 _rev 放在 _vert 之前**
#    （gas_pump_body_rev_vert），与 make_blockstate 里拼名字的顺序逐字一致 ——
#    两边一起改才不会出现「blockstate 指向一个不存在的模型」。
REV_SUFFIX = "_rev"

# 面 → (u 轴, v 轴)：**逐字等于 工具/pool_render._corners 的取值规则**（TL 落在 (u1,v1)）。
# v 轴 = 从 TL 指向 BL 的方向（u/v 增大的方向）。
FACE_UV = {
    "north": ((1, 0, 0), (0, -1, 0)),
    "south": ((-1, 0, 0), (0, -1, 0)),
    "west": ((0, 0, 1), (0, -1, 0)),
    "east": ((0, 0, -1), (0, -1, 0)),
    "up": ((1, 0, 0), (0, 0, 1)),
    "down": ((1, 0, 0), (0, 0, -1)),
}
FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
          "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
_FACE_OF_N = {v: k for k, v in FACE_N.items()}
FACE_ORDER = ("north", "east", "south", "west", "up", "down")


def _corners(frm, to, face):
    """与 工具/pool_render._corners 逐字相同的 (TL, TR, BR, BL)。"""
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "north":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
    if face == "south":
        return [(x1, y1, z1), (x0, y1, z1), (x0, y0, z1), (x1, y0, z1)]
    if face == "west":
        return [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)]
    if face == "east":
        return [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)]
    if face == "up":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    return [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]


def _rot_z90_p(p):
    """绕 Z 轴（方块中心 8,8）转 +90°：模型几何的同一变换。
    核对：authored 东（x=16）→ +Y（12.4..16 的出口法兰转到顶）⇒ 下进上出。"""
    x, y, z = p
    return (round(16.0 - y, 6), round(x, 6), round(z, 6))


def _rot_z90_v(v):
    """同一旋转作用在【向量】上（无平移）。"""
    dx, dy, dz = v
    return (-dy, dx, dz)


def _solve_uv_rotation(A, B, C, D):
    """把「新面四角各自的 uv」折回 MC 的 **(uv 矩形, rotation 角)** 表示。

    🔴 为什么不能只写一个「矩形」：MC 的 `BlockElementFace` 把矩形固定地摊给四角
    （TL←(u1,v1)、TR←(u2,v1)、BR←(u2,v2)、BL←(u1,v2)），**顺序是死的**；而本工程的
    `pool_render._uv_corners` 还允许一个 `rotation`（0/90/180/270）把这份摊派**循环
    平移** k 格（corner i ← base[(i-k)%4]）。刚体旋转烘进几何后，某些面的四角 uv 正好
    是「矩形 + 一次循环平移」，**不是**「把 u/v 分量各自 min/max」——后者会变成镜像，
    箭头会指反。这里就是把 (A,B,C,D) 解回 (rect, rotation)。

    返回 (rect, rot_deg)；解不出就抛（说明这个变换不是刚体旋转，代码有 bug）。
    """
    corners = [A, B, C, D]
    for k in range(4):
        base = [corners[(j + k) % 4] for j in range(4)]
        ok = (base[0][0] == base[3][0] and base[0][1] == base[1][1]
              and base[1][0] == base[2][0] and base[2][1] == base[3][1])
        if ok:
            return [base[0][0], base[0][1], base[2][0], base[2][1]], k * 90
    raise AssertionError("uv 四角解不成 (rect + rotation)：%s" % (corners,))


def rotate_model_z90(model):
    """把整份 MC 模型（elements 的 from/to + faces 的 uv + rotation）绕 Z 烘转 90°。

    🔴 **uv 必须跟着几何一起转**（不能只改面名）：本件有方向性瓦片（三处箭头 +
    两处进出口标识）。作法是几何级刚体旋转的逐字复刻：把旧面四角的 uv 记下来，转过
    之后按【新面的 TL / TR / BR / BL 各自落在旧面的哪个角】重排，再解回
    (uv 矩形, rotation) —— 与 MC 自己在 blockstate 旋转里做的事等价。
    """
    out = copy.deepcopy(model)
    els = []
    for e in out["elements"]:
        frm, to = e["from"], e["to"]
        nfrm = _rot_z90_p((frm[0], frm[1], frm[2]))
        nto = _rot_z90_p((to[0], to[1], to[2]))
        lo = [round(min(a, b), 4) for a, b in zip(nfrm, nto)]
        hi = [round(max(a, b), 4) for a, b in zip(nfrm, nto)]
        d = dict(e)
        d["from"] = lo
        d["to"] = hi
        nfaces = {}
        for face, spec in e["faces"].items():
            u1, v1, u2, v2 = spec["uv"]
            rot = int(spec.get("rotation", 0))
            uv4 = _uv_corners([u1, v1, u2, v2], rot)          # TL TR BR BL（含旧 rotation）
            corners = _corners(frm, to, face)
            lookup = {_rot_z90_p(p): uv4[i] for i, p in enumerate(corners)}
            face2 = _FACE_OF_N[_rot_z90_v(FACE_N[face])]
            nc = _corners(lo, hi, face2)
            rect, nrot = _solve_uv_rotation(lookup[nc[0]], lookup[nc[1]],
                                            lookup[nc[2]], lookup[nc[3]])
            ns = dict(spec)
            ns["uv"] = [round(v, 4) for v in rect]
            if nrot:
                ns["rotation"] = nrot
            else:
                ns.pop("rotation", None)
            nfaces[face2] = ns
        d["faces"] = nfaces
        els.append(d)
    out["elements"] = els
    out.pop("groups", None)
    return out


def _uv_corners(rect, rot=0):
    """与 工具/pool_render._uv_corners 逐字相同：矩形按 rotation 循环平移后的四角。"""
    u1, v1, u2, v2 = rect
    base = [(u1, v1), (u2, v1), (u2, v2), (u1, v2)]
    k = int(rot) // 90 % 4
    if k:
        base = base[-k:] + base[:-k]
    return base


def is_wheel(e):
    n = e.get("name") or ""
    return n == "wheel" or n.startswith(WHEEL_PREFIX)


def retarget(model):
    tex = model.get("textures") or {}
    for k, v in list(tex.items()):
        if isinstance(v, str) and v.startswith("unit_operations:block/pump_"):
            tex[k] = TEX_REF
    # groups/outliner 是 Blockbench 的编辑态信息，MC 用不到；拆件后索引也会失配，直接丢掉。
    model.pop("groups", None)
    return model


# --------------------------------------------------------------- 碰撞整数盒
def element_aabb(e):
    frm, to = e["from"], e["to"]
    corners = [[x, y, z] for x in (frm[0], to[0])
               for y in (frm[1], to[1]) for z in (frm[2], to[2])]
    r = e.get("rotation")
    if r:
        ax = {"x": 0, "y": 1, "z": 2}[r["axis"]]
        ang = math.radians(r["angle"])
        ox, oy, oz = r["origin"]
        ca, sa = math.cos(ang), math.sin(ang)
        out = []
        for p in corners:
            v = [p[0] - ox, p[1] - oy, p[2] - oz]
            if ax == 0:
                nv = [v[0], v[1] * ca - v[2] * sa, v[1] * sa + v[2] * ca]
            elif ax == 1:
                nv = [v[0] * ca + v[2] * sa, v[1], -v[0] * sa + v[2] * ca]
            else:
                nv = [v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca, v[2]]
            out.append([nv[0] + ox, nv[1] + oy, nv[2] + oz])
        corners = out
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    return lo, hi


def element_boxes(model):
    out = []
    for e in model.get("elements") or []:
        lo, hi = element_aabb(e)
        lo = [float(max(0.0, min(16.0, int(math.floor(v))))) for v in lo]
        hi = [float(max(0.0, min(16.0, int(math.ceil(v))))) for v in hi]
        if all(hi[i] > lo[i] for i in range(3)):
            out.append((lo, hi))
    return out


def vol(b):
    return (b[1][0] - b[0][0]) * (b[1][1] - b[0][1]) * (b[1][2] - b[0][2])


def union_box(a, b):
    return ([min(a[0][i], b[0][i]) for i in range(3)],
            [max(a[1][i], b[1][i]) for i in range(3)])


def merge_to_target(boxes, target=TARGET_BOXES):
    bs = []
    for b in boxes:
        if b not in bs:
            bs.append(b)
    while len(bs) > 1:
        best, best_cost = None, None
        for i in range(len(bs)):
            for j in range(i + 1, len(bs)):
                m = union_box(bs[i], bs[j])
                cost = vol(m) - vol(bs[i]) - vol(bs[j])
                if best_cost is None or cost < best_cost:
                    best_cost, best = cost, (i, j)
        if len(bs) > target or best_cost <= 1e-9:
            i, j = best
            m = union_box(bs[i], bs[j])
            bs = [b for k, b in enumerate(bs) if k not in (i, j)] + [m]
        else:
            break
    return bs


def voxel_set(boxes):
    s = set()
    for lo, hi in boxes:
        for x in range(int(lo[0]), int(hi[0])):
            for y in range(int(lo[1]), int(hi[1])):
                for z in range(int(lo[2]), int(hi[2])):
                    s.add((x, y, z))
    return s


def fmt(b):
    return "{%d, %d, %d, %d, %d, %d}" % (
        round(b[0][0]), round(b[0][1]), round(b[0][2]),
        round(b[1][0]), round(b[1][1]), round(b[1][2]))


# --------------------------------------------------------------- 三件套资产
def make_blockstate(bid, model_id):
    """4 水平朝向 × 竖/横 × lit=true/false × reversed=true/false = **32 变体**.

    🔴 2026-10-05：加 {@code axis_along_first} 属性（竖起来）。
      * **键名按字母序**（axis_along_first,facing,lit,reversed）—— 与本工程别的多属性件一致；
      * 竖形态指 {@code gas_pump_body_vert[_lit]}，其 y 角与横形态**相同**
        （facing*90：竖模型的传动座也烘在南面 ⇒ 同一张 y 表就能把传动座转到
        正面反面，见 rotate_model_z90 的说明）。

    🔴🔴 2026-10-06（「转向定方向」轮，用户拍板走 **(a) blockstate 加一位**）：
      加 {@code reversed} 位 —— 键 = {@code axis_along_first,facing,lit,reversed}（字母序）。
      * {@code reversed=false} 的 **16 个变体逐字指向老模型**（gas_pump_body[_vert][_lit]）
        ⇒ **老存档 / 老搭法观感不变**（模型名一个没换、y 角一个没动）；
      * {@code reversed=true} 的 16 个指向**反转孪生**（gas_pump_body_rev[_vert][_lit]），
        它们与正转版**只差流向牌的 uv**（换成 PUMP_SIGN_R 那枚瓦片），其余逐字节相同。
      * 选 (a) 而不是 BER 的理由：**纯资源、运行时零每帧开销**；工程里阀门
        {@code gas_valve} 的 {@code enabled} 就是「用 blockstate 选模型」的现成先例。
      * ⚠️ 老存档读回来时没有这一位 ⇒ MC 用属性默认值（false = 正转基准），
        与老口径一致（见 GasPumpBlock 的 registerDefaultState）。
    """
    variants = {}
    for name, y in FACINGS:
        for vertical in (False, True):
            for lit in (False, True):
                for rev in (False, True):
                    model = "%s%s%s%s" % (
                        model_id,
                        "_rev" if rev else "",
                        VERT_SUFFIX if vertical else "",
                        "_lit" if lit else "")
                    entry = {"model": "unit_operations:block/%s" % model}
                    if y:
                        entry["y"] = y
                    variants["axis_along_first=%s,facing=%s,lit=%s,reversed=%s"
                             % ("true" if vertical else "false", name,
                                "true" if lit else "false",
                                "true" if rev else "false")] = entry
    return {"variants": variants}


def make_item_model(bid, model_id):
    return {"parent": "unit_operations:block/%s" % model_id}


# ── 2026-10-06：反转孪生 ───────────────────────────────────────────────────
# 🔴🔴 沿革（逐字留）：本函数原名 `with_rev_sign`，反转变体**原来只换流向牌那一处 uv**，
#    其余「逐字节相同」。用户 2026-10-06 看完 S2 / P2 之后那句
#    **「旋转填料床和往复气泵的彩色圈的箭头注意方向」**把这条挑开 —— 只翻牌子是不够的：
#    反转时进 / 出气面互换（GasPumpPlacement），于是
#      · 两个法兰的色码（青=进 / 橙=出）**说的还是正转那一边** ⇒ 假读数；
#      · 机身那三支「往哪泵」的大 V 还指着东 ⇒ 与牌子指西打架；
#    四处读数（法兰色码 / 机身箭头 / 流向牌 / 护目镜方位行）必须**同时**翻。
#    后两处本来就是动态的（护目镜现算、牌子上一轮已翻），本轮补齐前两处。
#    ⇒ 函数改名 `with_rev_marks`（"sign" 已不足以描述它做的事），行为 = 三件事：
#        ① 流向牌 F -> R；② 两个法兰的端面 + 侧面瓦片**整体对调**；③ 机身三支箭头换面。
#    仍然是**纯 uv 改写**：from/to（轮廓 / 碰撞）一个字节不动 ⇒ 整数 AABB 不变
#    （GasPumpShapes 的盒表与变体无关，见 GasPumpBlock 的 SHAPES[竖][朝向] 缓存）。
#    ⚠️ uv **一律从 pump_lib 的表推导**（SIGN_TILES / FORWARD_PORT_TILES / REV_ARROW_TILES），
#      **不在这里重抄任何坐标**：瓦片位置是单一真值源，改了库这里自动跟。


def _rev_port_uv_map():
    """正转基准 -> 反转态 的 **uv 矩形替换表**（两个法兰整体对调）。

    每个法兰由两枚瓦片组成：端面（带雪佛龙的端口牌）+ 五个侧面（通体色的板）。
    反转时**两枚一起换到另一个法兰的那一对**，于是「青=进 / 橙=出」这句在反转机上
    仍然成立（此时西法兰真的是出气口）。黑腔瓦片（PUMP_BORE）不在表里 ⇒ 不动。
    """
    pairs = {p: (PLIB.tile_uv16(v[0]), PLIB.tile_uv16(v[1]))
             for p, v in PLIB.FORWARD_PORT_TILES.items()}
    out = {}
    for p, other in (("in", "out"), ("out", "in")):
        out[tuple(pairs[p][0])] = list(pairs[other][0])      # 端面牌 -> 对侧端面牌
        out[tuple(pairs[p][1])] = list(pairs[other][1])      # 侧面板 -> 对侧侧面板
    return out


def with_rev_marks(model):
    """Return a copy of `model` carrying the REVERSED state's direction art.

    = ① flow sign F->R, ② the two flanges' port marks swapped, ③ the three body
    chevrons re-pointed west.  Pure uv rewrite: from/to untouched.
    """
    m = copy.deepcopy(model)
    # ---- ① 流向牌
    f_uv = [round(v, 4) for v in PLIB.sign_uv("PUMP_SIGN_F")]
    r_uv = [round(v, 4) for v in PLIB.sign_uv("PUMP_SIGN_R")]
    hits = 0
    for e in m.get("elements") or []:
        if e.get("name") != PLIB.FLOW_SIGN_NAME:
            continue
        hits += 1
        for spec in (e.get("faces") or {}).values():
            if [round(v, 4) for v in spec["uv"]] == f_uv:
                spec["uv"] = list(r_uv)
    if hits != 1:
        raise AssertionError("模型里 %r 应恰好 1 件，实测 %d 件"
                             % (PLIB.FLOW_SIGN_NAME, hits))

    # ---- ② 两个法兰的端口标记整体对调（端面牌 + 侧面板一起换）
    port_map = _rev_port_uv_map()
    n_port = 0
    for e in m.get("elements") or []:
        if not (e.get("name", "").startswith("in.")
                or e.get("name", "").startswith("out.")):
            continue
        for spec in (e.get("faces") or {}).values():
            key = tuple(round(v, 4) for v in spec["uv"])
            if key in port_map:
                spec["uv"] = list(port_map[key])
                n_port += 1
    # 两个法兰 = 4+4 件环 × (端面 1 + 侧面 5) = 48 个面；实测少一个都说明模型变了。
    if n_port != 48:
        raise AssertionError("反转态端口重贴应改 48 个面，实测 %d" % n_port)

    # ---- ③ 机身三支箭头：按 REV_ARROW_TILES 换面（尖统一指 -X = 西）
    n_arrow = 0
    for (name, face), tile in PLIB.REV_ARROW_TILES.items():
        for e in m.get("elements") or []:
            if e.get("name") != name:
                continue
            spec = (e.get("faces") or {}).get(face)
            if spec is None:
                raise AssertionError("%s.%s 不存在，反转态无面可换" % (name, face))
            spec["uv"] = PLIB.tile_uv16(tile)
            n_arrow += 1
    if n_arrow != len(PLIB.REV_ARROW_TILES):
        raise AssertionError("反转态机身箭头应换 %d 面，实测 %d"
                             % (len(PLIB.REV_ARROW_TILES), n_arrow))
    return m


def lamp_element():
    """小红灯盒（5 个可见面走 #power 槽；south 贴气缸头 ⇒ 不出面）。"""
    frm, to = PUMP_LAMP
    faces = {}
    for f in LAMP_FACES:
        uv = LAMP_UV_LENS if f == "north" else LAMP_UV_BODY
        faces[f] = {"uv": list(uv), "texture": "#power"}
    return {"name": "lamp", "from": list(frm), "to": list(to), "faces": faces}


def with_lamp_light(e):
    import copy
    out = copy.deepcopy(e)
    for fc in out["faces"].values():
        fc["neoforge_data"] = {"block_light": LAMP_BLOCK_LIGHT}
    return out


def make_power_textures(out_dir):
    """16x16 的 gas_pump_power_off/on.png（照 machine_tool_power 版式；从零生成）。

    🔴 2026-10-06「候选 C」轮：这两张**也走候选 C 的干净语法**
    （`PLIB.clean_standalone` = `工具/gas_clean_c.py` 的 `clean_image`
    + 本族的收口）。⚠️ 它们正是**小面积高饱和标记保护**那条硬约束的现场：
    那 2x2 的红镜片只占 4/256 ≈ 1.6% < 25% ⇒ 标记保护那一步会把它**原样写回**。
    不做这条，红灯会被并成灰 (108,103,92)，而 check_gas_pump_motion.py 只断言
    on/off 的 (1,1) 不同 ⇒ 判据照样绿、红灯没了。
    """
    from PIL import Image
    metal = (0x6c, 0x67, 0x5b, 255)
    metal2 = (0x60, 0x5b, 0x51, 255)
    metal3 = (0x7b, 0x76, 0x67, 255)
    made = []
    for tag, lens in (("off", (0x4a, 0x14, 0x12)), ("on", (0xff, 0x3b, 0x30))):
        im = Image.new("RGBA", (LAMP_PX, LAMP_PX), metal)
        px = im.load()
        for y in range(LAMP_PX):
            for x in range(LAMP_PX):
                if (x + y) % 4 == 0:
                    px[x, y] = metal2
                elif (x + y) % 4 == 2:
                    px[x, y] = metal3
        for y in range(4):
            for x in range(4):
                px[x, y] = (0x6a, 0x65, 0x5a, 255)
        for y in range(1, 3):
            for x in range(1, 3):
                px[x, y] = (lens[0], lens[1], lens[2], 255)
        # 洗完再存：灯灭那格整块低饱和 ⇒ 全格收敛到干净语法；
        # 灯亮那格里那 4 px 的红镜片走 protect_markers 原样写回。
        im = PLIB.clean_standalone(im).convert("RGBA")
        path = os.path.join(out_dir, "gas_pump_power_%s.png" % tag)
        os.makedirs(out_dir, exist_ok=True)
        im.save(path)
        made.append(os.path.relpath(path, ROOT).replace("\\", "/"))
    return made


def make_loot(bid):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item",
                         "name": "unit_operations:%s" % bid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


# ---------------------------------------------------------------------------
# 2026-12-28：几何去穿模（同一模型的 element 之间不许真穿模 / 同向共面）
# ---------------------------------------------------------------------------
# 背景：判据 工具/check_model_solid.py --all 要求同一模型里任意两盒要么不相交、
# 要么小件 ≥90% 埋在大件里；同向共面零容差。气泵老模型大量装饰件互相叠压
# （housing×cap 80%、tick 横穿 socket/柱/缸体、tie 穿 housing、neck.collar 套颈…），
# 修法 = **保并集的精确布尔拆分**：受保护件（判据/贴图/自检按名字点名的件）原样不动，
# 其余件按体积从大到小依次减去已保留盒，切出来的子盒逐面按原 UV 做线性子矩形映射
# ⇒ 几何并集逐点不变（观感 / 射线 / 碰撞整数盒不变），元素两两不重叠。
# 受保护：housing / cyl.head / flow.sign / lamp、in.* / out.* 插座、wheel.* 手轮、
# 传动旋转组（check_gas_pump_motion 的 ROTATING 七个名字）。
_FACE_AXIS = {"north": (2, "lo"), "south": (2, "hi"), "west": (0, "lo"),
              "east": (0, "hi"), "down": (1, "lo"), "up": (1, "hi")}


def _protected_name(name):
    n = name or ""
    return (n in ("housing", "cyl.head", "flow.sign", "lamp")
            or n in DRIVE_ROTATING
            or n.startswith(("in.", "out.", "wheel.")))


def _box_vol(b):
    return max(0.0, b[1][0] - b[0][0]) * max(0.0, b[1][1] - b[0][1]) \
        * max(0.0, b[1][2] - b[0][2])


def _sub_box(a, b):
    """a − b → 若干互不重叠的整数/浮点盒（保持 a 的原始端点值）。"""
    ax0, ay0, az0 = a[0]
    ax1, ay1, az1 = a[1]
    bx0, by0, bz0 = b[0]
    bx1, by1, bz1 = b[1]
    ix0, iy0, iz0 = max(ax0, bx0), max(ay0, by0), max(az0, bz0)
    ix1, iy1, iz1 = min(ax1, bx1), min(ay1, by1), min(az1, bz1)
    if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
        return [a]
    out = []
    if ax0 < ix0:
        out.append(((ax0, ay0, az0), (ix0, ay1, az1)))
    if ix1 < ax1:
        out.append(((ix1, ay0, az0), (ax1, ay1, az1)))
    if ay0 < iy0:
        out.append(((ix0, ay0, az0), (ix1, iy0, az1)))
    if iy1 < ay1:
        out.append(((ix0, iy1, az0), (ix1, ay1, az1)))
    if az0 < iz0:
        out.append(((ix0, iy0, az0), (ix1, iy1, iz0)))
    if iz1 < az1:
        out.append(((ix0, iy0, iz1), (ix1, iy1, az1)))
    return out


def _face_corners(frm, to, face):
    """与 _corners 同序：TL, TR, BR, BL。"""
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "north":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
    if face == "south":
        return [(x1, y1, z1), (x0, y1, z1), (x0, y0, z1), (x1, y0, z1)]
    if face == "west":
        return [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)]
    if face == "east":
        return [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)]
    if face == "up":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    return [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]


def _map_sub_face(orig_frm, orig_to, face, spec, sub_frm, sub_to):
    """原面 UV（含 rotation）→ 子盒同面 UV（按原面四角做双线性子矩形）。"""
    u1, v1, u2, v2 = spec["uv"]
    uv4 = _uv_corners([u1, v1, u2, v2], int(spec.get("rotation", 0)))
    oc = _face_corners(orig_frm, orig_to, face)
    tl, tr, _, bl = oc
    e1 = [tr[i] - tl[i] for i in range(3)]
    e2 = [bl[i] - tl[i] for i in range(3)]
    # 面所在的两个轴（e1/e2 非零的分量）
    ax1 = [i for i in range(3) if abs(e1[i]) > 1e-12][0]
    ax2 = [i for i in range(3) if abs(e2[i]) > 1e-12][0]

    def st(p):
        s = (p[ax1] - tl[ax1]) / e1[ax1]
        t = (p[ax2] - tl[ax2]) / e2[ax2]
        return s, t

    def uv_at(p):
        s, t = st(p)
        a = (1 - s) * (1 - t)
        b_ = s * (1 - t)
        c = s * t
        d = (1 - s) * t
        return (a * uv4[0][0] + b_ * uv4[1][0] + c * uv4[2][0] + d * uv4[3][0],
                a * uv4[0][1] + b_ * uv4[1][1] + c * uv4[2][1] + d * uv4[3][1])

    nc = _face_corners(sub_frm, sub_to, face)
    nuv = [(round(u, 6), round(v, 6)) for (u, v) in (uv_at(p) for p in nc)]
    rect, nrot = _solve_uv_rotation(*nuv)
    ns = dict(spec)
    ns["uv"] = [round(v, 4) for v in rect]
    if nrot:
        ns["rotation"] = nrot
    else:
        ns.pop("rotation", None)
    return ns


def _split_element(e, pieces):
    """把 element 切成若干子盒（原盒外表面上的面按原 UV 映射；切面不出新面）。
    无任何外露面的子块丢弃（原本就画不出来）。"""
    orig_frm, orig_to = list(e["from"]), list(e["to"])
    out = []
    for frm, to in pieces:
        faces = {}
        for face, spec in (e.get("faces") or {}).items():
            ax, which = _FACE_AXIS[face]
            plane_o = orig_frm[ax] if which == "lo" else orig_to[ax]
            plane_n = frm[ax] if which == "lo" else to[ax]
            if abs(plane_n - plane_o) > 1e-9:
                continue          # 该面原在外边界，但这块不在这条外边界上
            faces[face] = _map_sub_face(orig_frm, orig_to, face, spec, frm, to)
        if not faces:
            continue
        d = copy.deepcopy(e)
        d["from"] = list(frm)
        d["to"] = list(to)
        d["faces"] = faces
        out.append(d)
    return out


def disjoint_elements(els, tag="pump"):
    """保并集地把 els 拆成两两不重叠的盒（见上方说明）。返回新列表（原地对象不改）。"""
    items = [copy.deepcopy(e) for e in els]
    prot = [e for e in items if _protected_name(e.get("name"))]
    rest = [e for e in items if not _protected_name(e.get("name"))]
    # 体积从大到小（同体积按原顺序）——确定性
    order = sorted(range(len(rest)),
                   key=lambda i: (-_box_vol((rest[i]["from"], rest[i]["to"])), i))
    kept = [((e["from"][0], e["from"][1], e["from"][2]),
             (e["to"][0], e["to"][1], e["to"][2])) for e in prot]
    out = list(prot)
    n_split = n_drop = 0
    for i in order:
        e = rest[i]
        box = ((e["from"][0], e["from"][1], e["from"][2]),
               (e["to"][0], e["to"][1], e["to"][2]))
        pieces = [box]
        for k in kept:
            nxt = []
            for p in pieces:
                nxt.extend(_sub_box(p, k))
            pieces = nxt
            if not pieces:
                break
        kept.extend(pieces)
        if len(pieces) == 1 and pieces[0] == box:
            out.append(e)
            continue
        subs = _split_element(e, pieces)
        if len(pieces) > 1 or pieces != [box]:
            n_split += 1
        if not subs:
            n_drop += 1
            continue
        base = e.get("name") or "el"
        for j, s in enumerate(subs):
            s["name"] = base if (len(subs) == 1 and pieces == [box]) \
                else "%s~%d" % (base, j)
            out.append(s)
    if n_split or n_drop:
        print("  [solid] %s: 拆分 %d 件 / 丢零面 %d 件 → %d 件"
              % (tag, n_split, n_drop, len(out)))
    return out


def write(path, obj, check_only):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    if check_only:
        print("=== %s (%d bytes) ===" % (rel, len(text)))
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote %s" % rel)


# ===========================================================================
# 2026-12-30「模型细化 + 贴图更新」实装（预览/气体泵细化-20261230 定案）
# ---------------------------------------------------------------------------
# 旧管线读 预览/气体泵/pump_r.json（方盒机壳 + 青/橙染色环 + PUMP_BORE 纯黑）
# 并在上面套 hollow_port。本轮改成**程序化盒表**（与预览 gen_preview.py 的
# build_new_full_elements 逐件同值）+ 现行框架端口插座 port_socket（暖瓷 10x10
# 法兰 + 黄铜(进)/紫铜(出)压环 + 8x8 管口 + 深暖炭内腔 #1a1816）。手轮/传动座 7+7
# 件从现有 src 模型原样并入（几何/UV 不变），因此本管线幂等：重跑产出与
# 预览 new/ 逐字节相同。
TILES = PLIB.GPL.TILES
ALL_FACES = ("north", "east", "south", "west", "up", "down")
FACE_DIMS = {
    "north": ("x", "y"), "south": ("x", "y"),
    "west": ("z", "y"), "east": ("z", "y"),
    "up": ("x", "z"), "down": ("x", "z"),
}
U_AXIS = {"north": (1, 0, 0), "south": (-1, 0, 0), "west": (0, 0, 1),
          "east": (0, 0, -1), "up": (1, 0, 0), "down": (1, 0, 0)}
V_AXIS = {"north": (0, -1, 0), "south": (0, -1, 0), "west": (0, -1, 0),
          "east": (0, -1, 0), "up": (0, 0, 1), "down": (0, 0, -1)}


def _r4(v):
    return round(float(v), 4)


def _uv_px(px0, py0, px1, py1):
    return [_r4(px0 / 8.0), _r4(py0 / 8.0), _r4(px1 / 8.0), _r4(py1 / 8.0)]


def _full_tile(name):
    tx, ty = TILES[name]
    return _uv_px(tx, ty, tx + 16, ty + 16)


def _tile_rect(name, w, h):
    tx, ty = TILES[name]
    s = min(1.0, 12.0 / max(w, 1e-6), 12.0 / max(h, 1e-6))
    rw = min(max(w * s, 1.5), 15.0)
    rh = min(max(h * s, 1.5), 15.0)
    x0 = tx + (16.0 - rw) / 2.0
    y0 = ty + (16.0 - rh) / 2.0
    return _uv_px(x0, y0, x0 + rw, y0 + rh)


def _el(name, frm, to, faces, tex="#0"):
    fd = {}
    for face, spec in faces.items():
        uv, rot = spec if isinstance(spec, tuple) else (spec, 0)
        d = {"uv": [_r4(v) for v in uv], "texture": tex}
        if rot:
            d["rotation"] = int(rot)
        fd[face] = d
    return {"name": name,
            "from": [_r4(v) for v in frm],
            "to": [_r4(v) for v in to],
            "faces": fd}


def _box(name, frm, to, tile, skip=(), over=None, keep=None):
    dims = {"x": to[0] - frm[0], "y": to[1] - frm[1], "z": to[2] - frm[2]}
    over = over or {}
    faces = {}
    for f in ALL_FACES:
        if f in skip:
            continue
        if keep is not None and f not in keep:
            continue
        if f in over:
            faces[f] = over[f]
        else:
            a, b = FACE_DIMS[f]
            faces[f] = _tile_rect(tile, dims[a], dims[b])
    return _el(name, frm, to, faces)


def _oct_boxes_z(cx, cy, r, z0, z1):
    c = r * 0.58
    a, b = cx - r, cx + r
    d, e = cy - r, cy + r
    return [
        ("c", (a + c, d + c, z0), (b - c, e - c, z1)),
        ("n", (a + c, d, z0), (b - c, d + c, z1)),
        ("s", (a + c, e - c, z0), (b - c, e, z1)),
        ("w", (a, d + c, z0), (a + c, e - c, z1)),
        ("e", (b - c, d + c, z0), (b, e - c, z1)),
    ]


def _oct_boxes_y(cx, cz, r, y0, y1):
    c = r * 0.58
    a, b = cx - r, cx + r
    d, e = cz - r, cz + r
    return [
        ("c", (a + c, y0, d + c), (b - c, y1, e - c)),
        ("n", (a + c, y0, d), (b - c, y1, d + c)),
        ("s", (a + c, y0, e - c), (b - c, y1, e)),
        ("w", (a, y0, d + c), (a + c, y1, e - c)),
        ("e", (b - c, y0, d + c), (b, y1, e - c)),
    ]


def _axis_of(vec):
    for i in range(3):
        if vec[i]:
            return i, vec[i]
    raise ValueError(vec)


def _face_uv_in_tile(face, frm, to, reg_frm, reg_to, tile, tr=(3.0, 3.0, 13.0, 13.0)):
    uax, usgn = _axis_of(U_AXIS[face])
    vax, vsgn = _axis_of(V_AXIS[face])
    tx, ty = TILES[tile]

    def frac(lo, hi, r0, r1, sg):
        s0 = (lo - r0) / float(r1 - r0)
        s1 = (hi - r0) / float(r1 - r0)
        if sg < 0:
            s0, s1 = 1.0 - s0, 1.0 - s1
        return min(s0, s1), max(s0, s1)

    u0, u1 = frac(min(frm[uax], to[uax]), max(frm[uax], to[uax]),
                  reg_frm[uax], reg_to[uax], usgn)
    v0, v1 = frac(min(frm[vax], to[vax]), max(frm[vax], to[vax]),
                  reg_frm[vax], reg_to[vax], vsgn)
    px0 = tx + tr[0] + u0 * (tr[2] - tr[0])
    px1 = tx + tr[0] + u1 * (tr[2] - tr[0])
    py0 = ty + tr[1] + v0 * (tr[3] - tr[1])
    py1 = ty + tr[1] + v1 * (tr[3] - tr[1])
    return [_r4(px0 / 8.0), _r4(py0 / 8.0), _r4(px1 / 8.0), _r4(py1 / 8.0)]


def port_socket(prefix, is_in):
    """现行框架样式的端口插座（取代旧 hollow_port 青/橙染色环 + PUMP_BORE 纯黑）。
    几何与旧 hollow_port 同域：法兰 10x10（3..13）/ 管口 8x8（4..12）/ 内腔 6x6
    （5..11）/ 端面 x=0（进）或 x=16（出）/ 深 1.6 + 壁 0.4。"""
    if is_in:
        x0, x1 = 0.0, 1.6
        wx0, wx1 = 1.6, 2.0
        end_face = "west"
        t_face, t_rim = "PORT_IN", "PUMP_CIN"
    else:
        x0, x1 = 14.4, 16.0
        wx0, wx1 = 14.0, 14.4
        end_face = "east"
        t_face, t_rim = "PORT_OUT", "PUMP_COUT"
    flange = ((x0, 3.0, 3.0), (x1, 13.0, 13.0))
    face_reg = ((x0, 3.0, 3.0), (x1, 13.0, 13.0))
    out = []
    rings = [
        ("ring0", (x0, 3.0, 3.0), (x1, 4.0, 13.0)),
        ("ring1", (x0, 12.0, 3.0), (x1, 13.0, 13.0)),
        ("ring2", (x0, 4.0, 3.0), (x1, 12.0, 4.0)),
        ("ring3", (x0, 4.0, 12.0), (x1, 12.0, 13.0)),
    ]
    for nm, frm, to in rings:
        faces = {}
        for f in ALL_FACES:
            if f == end_face:
                faces[f] = _face_uv_in_tile(f, frm, to, face_reg[0], face_reg[1], t_face)
            else:
                faces[f] = _face_uv_in_tile(f, frm, to, flange[0], flange[1], t_rim,
                                            tr=(0.0, 0.0, 16.0, 16.0))
        out.append(_el(prefix + "." + nm, frm, to, faces))
    walls = [
        ("wall0", (wx0, 4.0, 4.0), (wx1, 5.0, 12.0), "up"),
        ("wall1", (wx0, 11.0, 4.0), (wx1, 12.0, 12.0), "down"),
        ("wall2", (wx0, 5.0, 4.0), (wx1, 11.0, 5.0), "south"),
        ("wall3", (wx0, 5.0, 11.0), (wx1, 11.0, 12.0), "north"),
    ]
    for nm, frm, to, inner in walls:
        faces = {
            end_face: _face_uv_in_tile(end_face, frm, to, face_reg[0], face_reg[1], t_face),
        }
        d = [to[i] - frm[i] for i in range(3)]
        uax, _ = _axis_of(U_AXIS[inner])
        vax, _ = _axis_of(V_AXIS[inner])
        faces[inner] = _tile_rect("BORE", d[uax], d[vax])
        out.append(_el(prefix + "." + nm, frm, to, faces))
    bfrm = (wx0, 5.0, 5.0)
    bto = (wx1, 11.0, 11.0)
    bfaces = {}
    for f in ALL_FACES:
        if f == end_face:
            bfaces[f] = _full_tile("BORE")
        else:
            d = [bto[i] - bfrm[i] for i in range(3)]
            uax, _ = _axis_of(U_AXIS[f])
            vax, _ = _axis_of(V_AXIS[f])
            bfaces[f] = _tile_rect("BORE", d[uax], d[vax])
    out.append(_el(prefix + ".back", bfrm, bto, bfaces))
    return out


def _lamp_el(lit=False):
    frm, to = PUMP_LAMP
    faces = {}
    for f in LAMP_FACES:
        uv = LAMP_UV_LENS if f == "north" else LAMP_UV_BODY
        d = {"uv": list(uv), "texture": "#power"}
        if lit:
            d["neoforge_data"] = {"block_light": LAMP_BLOCK_LIGHT}
        faces[f] = d
    return {"name": "lamp", "from": [_r4(v) for v in frm], "to": [_r4(v) for v in to],
            "faces": faces}


def read_frozen_parts():
    """手轮 / 传动座 7+7 件（原样保留；从现有 src 模型读，重跑幂等）。"""
    with open(os.path.join(ASSETS, "models", "block", "gas_pump_wheel.json"),
              encoding="utf-8") as fh:
        wheel = json.load(fh)["elements"]
    with open(os.path.join(ASSETS, "models", "block", "gas_pump_drive.json"),
              encoding="utf-8") as fh:
        drive = json.load(fh)["elements"]
    if len(wheel) != 7 or len(drive) != 7:
        raise AssertionError("frozen wheel/drive must be 7+7 elements, got %d+%d"
                             % (len(wheel), len(drive)))
    return wheel, drive


def build_new_full_elements(old_wheel, old_drive):
    """新版全量 element（与 预览/气体泵细化-20261230/gen_preview.py 逐件同值）。"""
    E = []
    # 1) 减震底脚
    E.append(_box("base.skid", (2.2, 0.6, 2.6), (13.8, 1.6, 13.6), "IRON"))
    for i, (x0, z0) in enumerate(((1.6, 2.0), (11.6, 2.0), (1.6, 11.6), (11.6, 11.6))):
        E.append(_box("base.foot.%d" % i, (x0, 0.0, z0), (x0 + 2.8, 0.6, z0 + 2.4), "STEEL"))
    for i, (x0, z0) in enumerate(((1.6, 2.0), (13.8, 2.0),
                                  (1.6, 13.4), (13.8, 13.4))):
        E.append(_box("base.stud.%d" % i, (x0, 0.6, z0), (x0 + 0.6, 0.9, z0 + 0.6),
                      "BRASS", skip=("down",)))
    # 2) 泵壳
    E.append(_box("housing", (2.0, 1.6, 2.8), (14.0, 8.0, 13.6), "CREAM_C",
                  over={"south": PLIB.tile_uv16("ARROW_HS_N")}, skip=("up",)))
    E.append(_box("volute", (2.0, 8.0, 2.8), (14.0, 11.8, 13.6), "CREAM_C", skip=("down",)))
    E.append(_box("volute.top", (2.6, 11.8, 2.8), (13.4, 12.2, 13.0), "CREAM_C", skip=("down",)))
    E.append(_box("cover", (3.0, 12.2, 2.5), (13.0, 12.7, 12.6), "STEEL", skip=("down",)))
    for nm, (x0, z0), sk in (("nw", (1.72, 2.8), ("east",)),
                             ("ne", (14.0, 2.8), ("west",)),
                             ("sw", (1.72, 12.8), ("east",)),
                             ("se", (14.0, 12.8), ("west",))):
        E.append(_box("casing.rib." + nm, (x0, 1.6, z0), (x0 + 0.28, 11.8, z0 + 0.8),
                      "IRON", skip=sk))
    # 腰线/饰件
    E.append(_box("seam.w", (2.0, 7.62, 13.6), (5.4, 8.02, 13.8), "ORANGE", skip=("north",)))
    E.append(_box("seam.e", (10.6, 7.62, 13.6), (14.0, 8.02, 13.8), "ORANGE", skip=("north",)))
    E.append(_box("trim.w", (2.0, 8.02, 13.6), (5.4, 8.32, 13.76), "BRASS", skip=("north",)))
    E.append(_box("trim.e", (10.6, 8.02, 13.6), (14.0, 8.32, 13.76), "BRASS", skip=("north",)))
    for i, (x0, z0) in enumerate(((3.15, 11.85), (12.25, 11.85),
                                  (3.15, 7.3), (12.25, 7.3))):
        E.append(_box("cover.bolt.%d" % i, (x0, 12.7, z0), (x0 + 0.6, 12.95, z0 + 0.6),
                      "BRASS", skip=("down",)))
    # 流向牌
    sign_uv = PLIB.sign_uv("PUMP_SIGN_F")
    E.append({"name": "flow.sign", "from": [3.4, 12.7, 2.5], "to": [12.6, 13.55, 3.4],
              "faces": {"up": {"uv": [_r4(v) for v in sign_uv], "texture": "#0"},
                        "north": {"uv": [_r4(v) for v in sign_uv], "texture": "#0"}}})
    # 颈座 + 手轮
    for nm, frm, to in _oct_boxes_y(8.0, 8.0, 2.2, 12.7, 13.5):
        E.append(_box("neck." + nm, frm, to, "STEEL", skip=("down",)))
    E.append(_box("neck.collar", (6.4, 13.5, 6.4), (9.6, 13.8, 9.6), "BRASS"))
    E.extend(copy.deepcopy(old_wheel))
    # 视窗 + 格栅
    E.append(_box("sight.frame.n", (3.2, 12.7, 3.9), (5.6, 12.95, 4.3), "BRASS", skip=("down",)))
    E.append(_box("sight.frame.s", (3.2, 12.7, 5.9), (5.6, 12.95, 6.3), "BRASS", skip=("down",)))
    E.append(_box("sight.frame.w", (3.2, 12.7, 4.3), (3.6, 12.95, 5.9), "BRASS", skip=("down",)))
    E.append(_box("sight.frame.e", (5.2, 12.7, 4.3), (5.6, 12.95, 5.9), "BRASS", skip=("down",)))
    E.append(_box("sight.glass", (3.6, 12.76, 4.3), (5.2, 12.88, 5.9), "GLASS",
                  over={"up": _full_tile("SIGHT")}, skip=("down",)))
    E.append(_box("vent", (10.4, 12.7, 3.9), (12.8, 12.92, 6.3), "STEEL",
                  over={"up": _full_tile("VENT")}, skip=("down",)))
    # 汽缸
    for nm, frm, to in _oct_boxes_z(8.0, 8.0, 3.4, -0.8, 2.8):
        E.append(_box("cyl." + nm, frm, to, "IRON", skip=("north", "south")))
    for fi, z0 in enumerate((-0.45, 0.35, 1.15)):
        z1 = z0 + 0.25
        E.append(_box("cyl.fin%d.n" % fi, (6.4, 11.4, z0), (9.6, 11.68, z1), "STEEL"))
        E.append(_box("cyl.fin%d.s" % fi, (6.4, 4.32, z0), (9.6, 4.6, z1), "STEEL"))
        E.append(_box("cyl.fin%d.w" % fi, (4.32, 6.4, z0), (4.6, 9.6, z1), "STEEL"))
        E.append(_box("cyl.fin%d.e" % fi, (11.4, 6.4, z0), (11.68, 9.6, z1), "STEEL"))
    E.append(_box("cyl.band.n", (6.36, 11.4, 2.3), (9.64, 11.72, 2.72), "BRASS"))
    E.append(_box("cyl.band.s", (6.36, 4.28, 2.3), (9.64, 4.6, 2.72), "BRASS"))
    E.append(_box("cyl.band.w", (4.28, 6.36, 2.3), (4.6, 9.64, 2.72), "BRASS"))
    E.append(_box("cyl.band.e", (11.4, 6.36, 2.3), (11.72, 9.64, 2.72), "BRASS"))
    for i, (x0, y0) in enumerate(((4.9, 4.9), (10.44, 4.9),
                                  (4.9, 10.44), (10.44, 10.44))):
        E.append(_box("tie.%d" % i, (x0, y0, -0.8), (x0 + 0.66, y0 + 0.66, 2.8),
                      "BOLT", skip=("north", "south")))
    E.append(_box("cyl.head", (2.75, 2.75, -2.0), (13.25, 13.25, -0.8), "IRON",
                  over={"north": PLIB.tile_uv16("ARROW_HEAD_P"),
                        "south": PLIB.tile_uv16("ARROW_HEAD_N")}))
    bolt_pos = [(3.3, 3.3), (12.0, 3.3), (3.3, 12.0), (12.0, 12.0),
                (4.85, 12.0), (10.45, 12.0), (4.85, 3.3), (10.45, 3.3)]
    for i, (x0, y0) in enumerate(bolt_pos):
        E.append(_box("cyl.head.bolt.%d" % i, (x0, y0, -2.35), (x0 + 0.7, y0 + 0.7, -2.0),
                      "BOLT", skip=("south",)))
    E.append(_box("cyl.gland", (6.35, 6.35, -2.65), (9.65, 9.65, -2.0), "BRASS", skip=("south",)))
    E.append(_box("cyl.rod", (7.15, 7.15, -3.3), (8.85, 8.85, -2.65), "BOLT", skip=("south",)))
    E.append(_box("cyl.crosshead", (5.9, 5.9, -4.0), (10.1, 10.1, -3.3), "STEEL"))
    E.append(_box("cyl.oiler", (7.5, 10.1, -3.9), (8.5, 10.45, -3.4), "BRASS", skip=("down",)))
    E.append(_box("bonnet0", (4.85, 10.5, -2.45), (6.15, 11.8, -2.0), "IRON", skip=("south",)))
    E.append(_box("bonnet0.cap", (5.0, 10.65, -2.8), (6.0, 11.65, -2.45), "BRASS", skip=("south",)))
    E.append(_box("bonnet1", (9.85, 10.5, -2.45), (11.15, 11.8, -2.0), "IRON", skip=("south",)))
    E.append(_box("bonnet1.cap", (10.0, 10.65, -2.8), (11.0, 11.65, -2.45), "BRASS", skip=("south",)))
    # 小红灯
    E.append(_lamp_el(False))
    # 3) 传动
    for nm, frm, to in _oct_boxes_z(8.0, 8.0, 2.6, 13.6, 14.8):
        E.append(_box("drive.boss." + nm, frm, to, "STEEL", skip=("north",)))
    E.extend(copy.deepcopy(old_drive))
    # 4) 仪表 / 铭牌
    E.append(_box("gauge.pipe", (3.55, 8.32, 13.6), (3.85, 9.4, 13.86), "BRASS", skip=("north",)))
    E.append(_box("gauge.body", (2.6, 9.4, 13.6), (4.8, 11.6, 13.86), "STEEL", skip=("north",)))
    E.append(_box("gauge.bezel", (2.78, 9.58, 13.86), (4.62, 11.42, 13.94), "BRASS", skip=("north",)))
    E.append(_box("gauge.face", (2.95, 9.75, 13.94), (4.45, 11.25, 14.0), "BRASS",
                  over={"south": _full_tile("GAUGE")}, skip=("north",)))
    E.append(_box("plate", (11.3, 9.95, 13.6), (13.5, 10.95, 13.78), "BRASS",
                  over={"south": _full_tile("NAMEPLATE")}, skip=("north",)))
    # 5) 端口
    E.extend(port_socket("in", True))
    E.extend(port_socket("out", False))
    return E


REV_TILE_PAIRS = {
    PLIB.FORWARD_PORT_TILES["in"][0]: PLIB.FORWARD_PORT_TILES["out"][0],
    PLIB.FORWARD_PORT_TILES["out"][0]: PLIB.FORWARD_PORT_TILES["in"][0],
    PLIB.FORWARD_PORT_TILES["in"][1]: PLIB.FORWARD_PORT_TILES["out"][1],
    PLIB.FORWARD_PORT_TILES["out"][1]: PLIB.FORWARD_PORT_TILES["in"][1],
}


def _remap_port_uv(uv):
    """uv 落在端口美术瓦片格内 ⇒ 按格内相对位置映射到对侧瓦片同位置。"""
    px = [uv[0] * 8.0, uv[1] * 8.0, uv[2] * 8.0, uv[3] * 8.0]
    for src, dst in REV_TILE_PAIRS.items():
        tx, ty = TILES[src]
        if (px[0] >= tx - 1e-4 and px[2] <= tx + 16 + 1e-4
                and px[1] >= ty - 1e-4 and px[3] <= ty + 16 + 1e-4):
            dx, dy = TILES[dst]
            return [_r4((dx + px[0] - tx) / 8.0), _r4((dy + px[1] - ty) / 8.0),
                    _r4((dx + px[2] - tx) / 8.0), _r4((dy + px[3] - ty) / 8.0)], True
    return uv, False


def with_rev_marks_new(model):
    """反转孪生：纯 uv 改写（流向牌 F->R、端口美术按格内相对位置对调 56 面、
    机身三支箭头换面）。"""
    m = copy.deepcopy(model)
    f_uv = [_r4(v) for v in PLIB.sign_uv("PUMP_SIGN_F")]
    r_uv = [_r4(v) for v in PLIB.sign_uv("PUMP_SIGN_R")]
    hits = 0
    for e in m.get("elements") or []:
        if e.get("name") != PLIB.FLOW_SIGN_NAME:
            continue
        hits += 1
        for spec in (e.get("faces") or {}).values():
            if [_r4(v) for v in spec["uv"]] == f_uv:
                spec["uv"] = list(r_uv)
    if hits != 1:
        raise AssertionError("flow.sign 应恰好 1 件，实测 %d" % hits)
    n_port = 0
    for e in m.get("elements") or []:
        if not (e.get("name", "").startswith("in.")
                or e.get("name", "").startswith("out.")):
            continue
        for spec in (e.get("faces") or {}).values():
            new_uv, hit = _remap_port_uv(spec["uv"])
            if hit:
                spec["uv"] = new_uv
                n_port += 1
    if n_port != 56:
        raise AssertionError("反转态端口重贴应改 56 个面，实测 %d" % n_port)
    n_arrow = 0
    for (name, face), tile in PLIB.REV_ARROW_TILES.items():
        for e in m.get("elements") or []:
            if e.get("name") != name:
                continue
            spec = (e.get("faces") or {}).get(face)
            if spec is None:
                raise AssertionError("%s.%s 不存在，反转态无面可换" % (name, face))
            spec["uv"] = PLIB.tile_uv16(tile)
            n_arrow += 1
    if n_arrow != len(PLIB.REV_ARROW_TILES):
        raise AssertionError("反转态机身箭头应换 %d 面，实测 %d"
                             % (len(PLIB.REV_ARROW_TILES), n_arrow))
    return m


def _model_with(base_credit, els, power_tex):
    return {"credit": base_credit,
            "parent": "block/block",
            "textures": {"0": TEX_REF, "particle": TEX_REF, "power": power_tex},
            "elements": els}


def derive_new_models(all_els):
    full_els = copy.deepcopy(all_els)
    wheel_els = [e for e in full_els if (e.get("name") or "").startswith("wheel.")]
    drive_els = [e for e in full_els if (e.get("name") or "") in DRIVE_ROTATING]
    body_static = [e for e in full_els
                   if not (e.get("name") or "").startswith("wheel.")
                   and (e.get("name") or "") not in DRIVE_ROTATING
                   and e.get("name") != "lamp"]
    lamp_off = _lamp_el(False)
    lamp_on = _lamp_el(True)
    off = TEX_REF.replace("gas_pump", "gas_pump_power_off")
    on = TEX_REF.replace("gas_pump", "gas_pump_power_on")
    credit = "Made with Blockbench"
    full = _model_with(credit, full_els, off)
    body = _model_with(credit, body_static + [lamp_off], off)
    body_lit = _model_with(credit, body_static + [lamp_on], on)
    wheel = _model_with(credit, copy.deepcopy(wheel_els), off)
    drive = _model_with(credit, copy.deepcopy(drive_els), off)
    drive["textures"].pop("power", None)
    wheel["textures"].pop("power", None)
    body_rev = with_rev_marks_new(body)
    body_rev_lit = with_rev_marks_new(body_lit)
    return {
        "gas_pump": full,
        "gas_pump_body": body,
        "gas_pump_body_lit": body_lit,
        "gas_pump_body_vert": rotate_model_z90(body),
        "gas_pump_body_vert_lit": rotate_model_z90(body_lit),
        "gas_pump_body_rev": body_rev,
        "gas_pump_body_rev_lit": body_rev_lit,
        "gas_pump_body_rev_vert": rotate_model_z90(body_rev),
        "gas_pump_body_rev_vert_lit": rotate_model_z90(body_rev_lit),
        "gas_pump_drive": drive,
        "gas_pump_wheel": wheel,
        "gas_pump_wheel_vert": rotate_model_z90(wheel),
    }


NEW_TILES = ("GAUGE", "PORT_IN", "PORT_OUT", "PUMP_CIN", "PUMP_COUT",
             "SIGHT", "NAMEPLATE", "VENT", "BORE")


def build_new_atlas(base_atlas):
    """旧图集（src 现有 gas_pump.png，含 (64,0) 纯黑格）+ 9 枚新/重绘瓦片（原格原位）。
    幂等：重跑时 base 已是新图集，这 9 格被同一画笔原样覆写。"""
    a = base_atlas.convert("RGBA").copy()
    for name in NEW_TILES:
        PLIB.GPL.PAINTERS[name](a, name)
    return a


def main():
    # 2026-12-30 实装：程序化盒表 + 现行框架端口 + 9 枚贴图瓦片（幂等）。
    old_wheel, old_drive = read_frozen_parts()
    all_els = build_new_full_elements(old_wheel, old_drive)
    models = derive_new_models(all_els)
    for name, m in models.items():
        write(os.path.join(ASSETS, "models", "block", name + ".json"), m, CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "item", BLOCK_ID + ".json"),
          make_item_model(BLOCK_ID, BLOCK_ID), CHECK_ONLY)
    write(os.path.join(ASSETS, "blockstates", BLOCK_ID + ".json"),
          make_blockstate(BLOCK_ID, BLOCK_ID + "_body"), CHECK_ONLY)
    write(os.path.join(DATA, "loot_table", "blocks", BLOCK_ID + ".json"),
          make_loot(BLOCK_ID), CHECK_ONLY)

    if CHECK_ONLY:
        print("=== gas_pump_power_off.png / _on.png (16x16) ===")
    else:
        for rel in make_power_textures(os.path.join(ASSETS, "textures", "block")):
            print("wrote %s" % rel)

    from PIL import Image
    png_dst = os.path.join(ASSETS, "textures", "block", BLOCK_ID + ".png")
    if CHECK_ONLY:
        print("=== %s (base + %d tiles) ==="
              % (os.path.relpath(png_dst, ROOT).replace("\\", "/"), len(NEW_TILES)))
    else:
        base = Image.open(png_dst).convert("RGBA")
        new_atlas = build_new_atlas(base)
        new_atlas.save(png_dst)
        print("wrote %s" % os.path.relpath(png_dst, ROOT).replace("\\", "/"))
        _n = SL.blacken_tile(png_dst, [(64, 0)])
        print("  [blacken] gas_pump 瓦片(64,0) -> #000000（改 %d px）" % _n)

    full_model = models["gas_pump"]
    els = element_boxes(full_model)
    boxes = merge_to_target(els)
    boxes.sort(key=lambda b: (b[0][0], b[0][1], b[0][2],
                              b[1][0], b[1][1], b[1][2]))
    ref, shape = voxel_set(els), voxel_set(boxes)
    print()
    print("=" * 78)
    print("gas_pump full collision: boxes=%d refVol=%d shapeVol=%d cov=%.3f ratio=%.3f"
          % (len(boxes), len(ref), len(shape), 1.0, len(shape) / len(ref)))
    print("=" * 78)
    print()
    print("// ---- GasPumpShapes.java 盒表（authored，像素，facing=north）----")
    for b in boxes:
        print("            %s," % fmt(b))
    print()
    print("// 参照体积（自测写死）: gas_pump=%d" % len(ref))


def _legacy_main():
    with open(os.path.join(PREVIEW, "models", "block", SRC_MODEL + ".json"),
              encoding="utf-8") as fh:
        full = json.load(fh)
    all_els = full["elements"]
    wheel_els = [e for e in all_els if is_wheel(e)]
    body_els = [e for e in all_els if not is_wheel(e)]
    print("# pump_r.json: %d elements -> body %d + wheel %d"
          % (len(all_els), len(body_els), len(wheel_els)))

    def model_with(els):
        m = {"credit": full.get("credit", "Made with Blockbench"),
             "parent": full.get("parent", "block/block"),
             "textures": dict(full["textures"]),
             "elements": els}
        # 🔴 本脚本是**拷贝**旧产物（不是重建），所以必须在这里过一道闸：
        #    预览树里的 `"faces": {}` 会被原样搬进 src ⇒ 游戏里整件紫黑
        #    （原版 BlockElement 要求 1..6 个面）。见 pool_lib.prune_zero_face_elements。
        n, _ = PL.prune_zero_face_elements(m)
        if n:
            print("  [prune] 丢弃 %d 个零面 element（全部面被邻件遮死）" % n)
        return retarget(m)

    # 🔴 2026-10-04 用户要求「管道类方块要有黑色空腔（抽象管道内壁）」。
    # 气泵的真·管道接口 = 西（in）/ 东（out）；**南面传动座**是结构件，不开。
    # 用 socket_lib 把「法兰 + 箍带」那截实心件换成空心插座（黑内壁 + 黑底）。
    # 贴图是 gas_pump.png（不是 gas_parts）⇒ 面板另给。该图集的瓦片 (64,0) 由本脚本
    # 在拷图之后经 socket_lib.blacken_tile 涂成**纯黑 #000000**（源图原为 rgb=(26,24,22) sd=0）。
    # 🔸 沿革（2026-10-06，逐字留）：`PUMP_SHELL` 曾是**法兰环 5 个侧面**的瓦片
    #    （hollow_port 的 uv_shell 默认值 = UV_STEEL，这里显式换成一枚更暖的钢）。
    #    P2 轮之后侧面改走端口色专用瓦片（见下），本常量**再无调用方**；
    #    按「只追加、不删既有内容」的纪律原样留着，别当死代码清掉 ——
    #    它是「法兰侧面曾经是钢」这件事的唯一留痕。
    PUMP_SHELL = [2, 4, 4, 6]        # 暖钢 rgb≈172,167,151（P2 后无调用方）
    PUMP_BORE = [8.25, 0.25, 9.75, 1.75]   # 黑洞 · gas_pump 瓦片(64,0) · **纯黑 #000000**
    # 🔴 2026-10-06「端口法兰 P2」轮（用户拍板走 P2；预览 预览/气体流向标识/
    #    _pump_candidates.png 与 _pump_ports.png 的 "P2 进沉口/出散热鳍" 那一行）：
    #    **法兰通体上端口色（含 5 个侧面）** + **出气法兰外径 3..13 -> 2..14**。
    #    为什么：原来法兰环的 5 个**侧面**（1.6 px 深 x 10 px 长的那圈桶身）贴的是
    #    暖钢 PUMP_SHELL，颜色码只活在 **1 px 宽的端面环**上 ⇒ 斜视看不见、接管之后
    #    完全被邻管挡住。改完：整圈法兰 = 一块彩色的铸件，端面（带雪佛龙）+ 五侧面
    #    同色，任何角度都在。
    #    ⚠️ 端面瓦片（uv_rim = PORT_IN / PORT_OUT）**一个字不改** —— 那两枚是
    #       check_gas_pump_arrow.py 的 B/C/D 段钉着的；本轮的 `is_arrow_pen`
    #       （只认橙、钉机身三支箭头）**也没有放宽一个字**。
    #    侧面瓦片从 工具/pump_lib.PORT_COVER_TILES 取（单一真值源，不在这里重抄坐标）：
    #      in  -> PUMP_CIN （青板，与 PORT_IN 同色）  out -> PUMP_COUT（橙板，与 PORT_OUT 同色）
    #    口径大小也成了区分手段：进气 3..13（10 px），出气 2..14（12 px）。
    PUMP_OUTER_IN = ((3, 13), (3, 13))     # 端面 10x10（**不动**：老搭法观感不变）
    PUMP_OUTER_OUT = ((2, 14), (2, 14))    # 端面 12x12（P2：加大到与机身同宽）
    # 🔴 2026-10-04「哪边进、哪边出」这一轮：**进出口的法兰端面原来共用同一张 uv**
    #    （PUMP_RIM = [6,0,8,2]，两件的朝外面逐像素同款）⇒ 用户实机分不出进/出。
    #    改成每个端口一张**专用瓦片**：进 = 青（PORT_IN）、出 = 橙（PORT_OUT），
    #    瓦片坐标从 工具/pump_lib.py 的 TILES_NEW 取，**不在这里重抄一遍**
    #    （单一真值源；改瓦片位置只需改 pump_lib）。
    PUMP_RIM_IN = PLIB.port_mark_uv("PORT_IN")     # in.ring*.west -> (0,112) 青
    PUMP_RIM_OUT = PLIB.port_mark_uv("PORT_OUT")   # out.ring*.east -> (16,112) 橙
    for _pr in ({"prefix": "in", "axis": 0, "sign": -1, "tip": 0.0,
                 "outer": PUMP_OUTER_IN, "cover": PLIB.PORT_COVER_TILES["in"],
                 "uv_rim": PUMP_RIM_IN, "drop": ("in.flange", "in.band")},
                {"prefix": "out", "axis": 0, "sign": 1, "tip": 16.0,
                 "outer": PUMP_OUTER_OUT, "cover": PLIB.PORT_COVER_TILES["out"],
                 "uv_rim": PUMP_RIM_OUT, "drop": ("out.flange", "out.band")}):
        # 🔴 P2：法兰环那 5 个侧面走端口色的专用瓦片（uv_shell），端面仍走 uv_rim。
        _uv_shell = PLIB.port_cover_uv(_pr["cover"])
        for _els in (all_els, body_els):
            _els[:] = [e for e in _els if e.get("name") not in set(_pr["drop"])]
            _els.extend(SL.hollow_port(_pr["prefix"], _pr["axis"], _pr["sign"],
                                       _pr["tip"], 2.0, _pr["outer"],
                                       ((4, 12), (4, 12)), uv_shell=_uv_shell,
                                       uv_bore=PUMP_BORE, flange=1.6,
                                       uv_rim=_pr["uv_rim"]))
        print("  [socket] pump/%s：+9 件空心插座（端面 %s / 通体侧面 %s，外径 %s）"
              % (_pr["prefix"], _pr["uv_rim"], _pr["cover"], _pr["outer"]))


    # 🔴 2026-10-04 「同族件互相比邻到**严格共面**」⇒ z-fighting（判据 check_model_solid.py 零容差）。
    # 修法：把**较小/内层**那件的相关面**往里挪 0.05 px**（1/320 格，肉眼不可见），
    # 让它**藏进**邻件体内（= 严格埋在实心件里 ⇒ 不再共面）。
    # ⚠️ 挪动量刻意 < 1 px，**整数 AABB 取整不变** ⇒ 碰撞盒表一个字不动。
    DECO_PLANAR = {
        # name: {轴: (from增量, to增量)}
        "cap":            {1: (0.0, +0.05)},   # 机盖顶面 12.60 == housing 顶面 12.60（144 px^2）
        "neck.collar":    {1: (0.0, +0.05)},   # 颈箍顶面 13.70 == neck.* 顶面 13.70
        "post0":          {0: (+0.05, +0.05), 2: (+0.05, +0.05)},  # 四角柱外表面 == housing 外表面
        "post1":          {0: (-0.05, -0.05), 2: (+0.05, +0.05)},
        "post2":          {0: (+0.05, +0.05), 2: (-0.05, -0.05)},
        "post3":          {0: (-0.05, -0.05), 2: (-0.05, -0.05)},
        "cyl.head.bolt.0": {0: (0.0, -0.05)},   # 缸盖螺栓外表面 == cyl.head 外表面
        "cyl.head.bolt.2": {1: (0.0, -0.05)},
        "cyl.head.bolt.4": {0: (+0.05, 0.0)},
        "cyl.head.bolt.6": {1: (+0.05, 0.0)},
        "drive.bolt.0":   {1: (0.0, -0.05)},   # 传动座螺栓外表面 == drive.flange 外表面
        "drive.bolt.2":   {0: (+0.05, 0.0)},
        "drive.bolt.4":   {1: (+0.05, 0.0)},
        "drive.bolt.6":   {0: (0.0, -0.05)},
    }

    def de_coplanar(els):
        """把 DECO_PLANAR 里那些件按 0.05 挪进邻件体内（消同向共面）。"""
        n = 0
        for e in els:
            plan = DECO_PLANAR.get(e.get("name"))
            if not plan:
                continue
            for ax, (df, dt) in plan.items():
                e["from"][ax] = round(e["from"][ax] + df, 4)
                e["to"][ax] = round(e["to"][ax] + dt, 4)
            n += 1
        print("  [de-coplanar] 挪了 %d 件（各 0.05 px，整数 AABB 不变）" % n)
        return els

    de_coplanar(all_els)
    de_coplanar(body_els)
    # 2026-12-28：保并集拆分 → 同模型 element 两两不重叠（check_model_solid 全绿）。
    all_els = disjoint_elements(all_els, "gas_pump full")
    body_els = disjoint_elements(body_els, "gas_pump body")
    # 🔴 2026-10-04：把传动座那几件从「静止机身」里拆出来给 BER 转（轴 = Z、
    #    轴心 (x=8.000, y=8.000)）；drive.pad 留在机身里（静止安装座）。
    drive_els = [e for e in all_els if (e.get("name") or "") in DRIVE_ROTATING]
    body_static = [e for e in body_els if (e.get("name") or "") not in DRIVE_ROTATING]
    lamp_off = lamp_element()
    lamp_on = with_lamp_light(lamp_off)
    print("  [split] 传动组 %d 件 -> gas_pump_drive.json；小红灯 +1" % len(drive_els))

    full_model = model_with(all_els + [lamp_off])
    body_model = model_with(body_static + [lamp_off])
    body_lit = model_with(body_static + [lamp_on])
    wheel_model = model_with(wheel_els)
    drive_model = {
        "credit": full.get("credit", "Made with Blockbench"),
        "parent": "block/block",
        "textures": {"0": TEX_REF, "particle": TEX_REF},
        "elements": copy.deepcopy(drive_els),
    }
    for m, on in ((full_model, False), (body_model, False), (body_lit, True)):
        m["textures"]["power"] = ("unit_operations:block/gas_pump_power_%s"
                                  % ("on" if on else "off"))

    # 🔴 2026-10-06「流向牌」轮：反转孪生（只换流向牌 uv，其余逐字节同正转版）。
    #    它们的 #power 槽跟着各自的正转版（body_rev ← body_model 的 off 槽；
    #    body_rev_lit ← body_lit 的 on 槽）⇒ 由 with_rev_marks 的深拷贝自动继承。
    body_rev = with_rev_marks(body_model)
    body_rev_lit = with_rev_marks(body_lit)

    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + ".json"),
          full_model, CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_body.json"),
          body_model, CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_body_lit.json"),
          body_lit, CHECK_ONLY)
    # 🔴 竖直形态：把横形态的机身 / 手轮绕 Z 烘转 90°（几何 + 面 + uv 一起转）。
    #    传动座（drive）**不另开一份**：它在方块中心的正方框里，Rz(90) 下逐像素不变。
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_body" + VERT_SUFFIX + ".json"),
          rotate_model_z90(body_model), CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_body" + VERT_SUFFIX + "_lit.json"),
          rotate_model_z90(body_lit), CHECK_ONLY)
    # 🔴 反转孪生的四份（横/竖 × 灯灭/灯亮）—— 竖的两份同样是 Rz(90) 烘出来的，
    #    所以「牌在竖泵上指上」是几何事实，不是另画的一张图。
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_body" + REV_SUFFIX + ".json"),
          body_rev, CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_body" + REV_SUFFIX + "_lit.json"),
          body_rev_lit, CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block",
                       BLOCK_ID + "_body" + REV_SUFFIX + VERT_SUFFIX + ".json"),
          rotate_model_z90(body_rev), CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block",
                       BLOCK_ID + "_body" + REV_SUFFIX + VERT_SUFFIX + "_lit.json"),
          rotate_model_z90(body_rev_lit), CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_drive.json"),
          drive_model, CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_wheel.json"),
          wheel_model, CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "block", BLOCK_ID + "_wheel" + VERT_SUFFIX + ".json"),
          rotate_model_z90(wheel_model), CHECK_ONLY)
    # blockstate 指静态机身（手轮 / 传动座由 BER 画），物品模型指全量（含手轮）。
    write(os.path.join(ASSETS, "blockstates", BLOCK_ID + ".json"),
          make_blockstate(BLOCK_ID, BLOCK_ID + "_body"), CHECK_ONLY)
    write(os.path.join(ASSETS, "models", "item", BLOCK_ID + ".json"),
          make_item_model(BLOCK_ID, BLOCK_ID), CHECK_ONLY)
    write(os.path.join(DATA, "loot_table", "blocks", BLOCK_ID + ".json"),
          make_loot(BLOCK_ID), CHECK_ONLY)

    # 小红灯的两张 16x16 电源贴图（从零生成，不动 gas_pump.png 那本图集）。
    if CHECK_ONLY:
        print("=== gas_pump_power_off.png / _on.png (16x16) ===")
    else:
        for rel in make_power_textures(os.path.join(ASSETS, "textures", "block")):
            print("wrote %s" % rel)

    # 贴图：预览 pump_r.png -> src gas_pump.png（逐字节相同）
    png_src = os.path.join(PREVIEW, "textures", "block", SRC_MODEL + ".png")
    png_dst = os.path.join(ASSETS, "textures", "block", BLOCK_ID + ".png")
    if CHECK_ONLY:
        print("=== %s <- pump_r.png ===" % os.path.relpath(png_dst, ROOT).replace("\\", "/"))
    else:
        with open(png_src, "rb") as fh:
            blob = fh.read()
        os.makedirs(os.path.dirname(png_dst), exist_ok=True)
        with open(png_dst, "wb") as fh:
            fh.write(blob)
        print("wrote %s (%d bytes)" % (os.path.relpath(png_dst, ROOT).replace("\\", "/"),
                                       len(blob)))
        # 🔴 用户 2026-10-04：「允许纯黑（只限暗腔那格）」——只涂暗腔内壁用的那一格。
        _n = SL.blacken_tile(png_dst, [(64, 0)])
        print("  [blacken] gas_pump 瓦片(64,0) -> #000000（改 %d px）" % _n)

    # 碰撞盒：全量模型（含手轮）—— 手轮是实心件，玩家不该从它中间穿过去。
    # 手轮扫掠半径 4.99 px ⇒ 任意旋转角下它的水平外接都在 x/z ∈ [3.01,12.99]；
    # 🔸 2026-12-30 起碰撞盒走 TARGET_BOXES=20 的新同步表（20 盒 / 参照 2556 /
    #    并集 2620 / 过填 1.025）。本 `_legacy_main` 只读旧预览管线、不再被 main 调用；
    #    下面旧的逐盒注释（{3,12,6,7,15,10} / {6,12,3,10,16,13} / {9,12,6,13,15,10}
    #    恒罩住手轮）属旧 10 盒表沿革，已随 2026-12-30 同步失效。
    els = element_boxes(full_model)
    boxes = merge_to_target(els)
    boxes.sort(key=lambda b: (b[0][0], b[0][1], b[0][2],
                              b[1][0], b[1][1], b[1][2]))
    ref, shape = voxel_set(els), voxel_set(boxes)

    print()
    print("=" * 78)
    print("gas_pump full collision: boxes=%d refVol=%d shapeVol=%d cov=%.3f ratio=%.3f"
          % (len(boxes), len(ref), len(shape), 1.0, len(shape) / len(ref)))
    print("=" * 78)
    print()
    print("// ---- GasPumpShapes.java 盒表（authored，像素，facing=north）----")
    for b in boxes:
        print("            %s," % fmt(b))
    print()
    print("// 参照体积（自测写死）: gas_pump=%d" % len(ref))


if __name__ == "__main__":
    main()
