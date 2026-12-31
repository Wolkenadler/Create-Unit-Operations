#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_v5_conn_facing.py —— v5 连纹 × 朝向「游戏内方向性」独立复核（2026-12-29）。

为什么需要它（已有审计为什么不够）
--------------------------------------------------
  · 工具/audit_v5_facing_symmetry.py 只审 facing="none" 的部件；2026-12-28/29 之后
    全 273 件 v5 都是 facing="4"，它对每一件都 skipped —— 空审，不能证明朝向×连纹正确。
  · 生成器自检只验证「blockstate 引用的模型 = masks_for 生成的 masks」，是同一张
    kit.FACE_DIRS 表的自我一致；表本身与 MC 的 UV 映射错位时仍然全绿。
  · 本脚本**不复用**生成器的 mask / face_uv_rect 算术，而是照 Minecraft 1.21.1
    FaceBakery 源码逐条模拟：
      1. FaceInfo 每面 4 个顶点（NORTH 的 v0 在 MAX_X=东，SOUTH 的 v0 在 MIN_X=西…）；
      2. BlockFaceUV.getU/getV：u ∈ {uv[0](i=0,1), uv[2](i=2,3)}，
         v ∈ {uv[1](i=0,3), uv[3](i=1,2)}（rotation 恒 0，出现 rotation 直接判红）；
      3. 对每个 element 的每个面，由「贴图边缘对应的四个顶点 → 相对面心的外指方向」
         得到该贴图边缘的**模型局部方向**；再经 blockstate 的 y=90*F 旋到**世界方向**；
      4. 连纹 mask 的 bit1/2/4/8（row0 / row15 / col0 / col15）必须恰好 = 该世界方向
         是否在状态 code 里连着同件（cn=1 cs=2 ce=4 cw=8 cu=16 cd=32）；
         conn="x" 的面 bit1/bit2 恒 0；非 conn 面 mask 恒 0。

覆盖
--------------------------------------------------
  · 全 273 件 v5（v5k_* / v5s_*）的每个 blockstate 变体（facing × 6 布尔 × shape），
    含折板顶 5 形状与 15 件邻接拼形件；逐变体验证 y == 90*facing、变体键解析、
    模型存在、element 面 uv 映射与引用贴图文件名里的 mask（_mNN，缺省 0）。
  · 能注入自证：python 工具/check_v5_conn_facing.py --inject
    （把任一连纹态的 north 面 mask 位在内存里翻一位，要求同一判据立刻变红）。

用法
--------------------------------------------------
    python 工具/check_v5_conn_facing.py            # 全量复核；有错退出码 1
    python 工具/check_v5_conn_facing.py --inject   # 额外做一次注入自证
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_v5_blocks_assets as G  # noqa: E402  （只用 catalog 元数据 / 目录常量）

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
BSDIR = os.path.join(ASSETS, "blockstates")
MODELDIR = os.path.join(ASSETS, "models", "block")

FACES = ("north", "south", "east", "west", "up", "down")
FACINGS = ("north", "east", "south", "west")
CONN_BITS = {"cn": 1, "cs": 2, "ce": 4, "cw": 8, "cu": 16, "cd": 32}
WORLD_BIT = {
    (0, 0, -1): 1, (0, 0, 1): 2, (1, 0, 0): 4,
    (-1, 0, 0): 8, (0, 1, 0): 16, (0, -1, 0): 32,
}
MASK_RE = re.compile(r"_m(\d{2})$")


# ── MC FaceBakery 口径（从 1.21.1 源码逐字抄；不复用生成器/预览表）──────────────
def face_vertices(frm, to, face):
    """FaceInfo 每面 4 顶点顺序（vertexIndex 0..3）。"""
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "down":   # v0=MIN_X,MIN_Y,MAX_Z ... v3=MAX_X,MIN_Y,MAX_Z
        return [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]
    if face == "up":
        return [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]
    if face == "north":
        return [(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)]
    if face == "south":
        return [(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)]
    if face == "west":
        return [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]
    if face == "east":
        return [(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)]
    raise AssertionError("未知面: %s" % face)


def uv_at(uv, i):
    """BlockFaceUV.getU/getV（rotation=0）。"""
    u = uv[0] if i in (0, 1) else uv[2]
    v = uv[1] if i in (0, 3) else uv[3]
    return (u, v)


def unit_axis(vec, label):
    """面内 4 顶点中线 → 面心 的向量应恰为一条坐标轴方向。"""
    nz = [(k, vec[k]) for k in range(3) if abs(vec[k]) > 1e-6]
    assert len(nz) == 1, "%s: 贴图边缘方向不是轴对齐: %s" % (label, vec)
    k, val = nz[0]
    out = [0, 0, 0]
    out[k] = 1 if val > 0 else -1
    return tuple(out)


def texture_edge_dirs(verts, uv, label):
    """贴图四条边（bit1=row0 低 v / bit2=row15 高 v / bit4=col0 低 u / bit8=col15 高 u）
    → 在模型局部坐标里相对面心朝外的单位方向。

    MC 的贴图坐标 v=0 是 row0（顶）、u=0 是 col0（左），所以「低 v 边」是 row0 一侧、
    「高 v 边」是 row15 一侧；低/高由 rect 两端的数值大小决定（反写 u 时 u1>u2）。
    """
    uvs = [uv_at(uv, i) for i in range(4)]
    cx = sum(p[0] for p in verts) / 4.0
    cy = sum(p[1] for p in verts) / 4.0
    cz = sum(p[2] for p in verts) / 4.0
    center = (cx, cy, cz)

    def group_dir(idx):
        mx = sum(verts[i][0] for i in idx) / 2.0 - cx
        my = sum(verts[i][1] for i in idx) / 2.0 - cy
        mz = sum(verts[i][2] for i in idx) / 2.0 - cz
        return unit_axis((mx, my, mz), label)

    u0, u2 = uvs[0][0], uvs[2][0]
    v1, v3 = uvs[0][1], uvs[1][1]
    # BlockFaceUV：getU 0/1→uv[0]、2/3→uv[2]；getV 0/3→uv[1]、1/2→uv[3]
    assert abs(u0 - uvs[1][0]) < 1e-6 and abs(u2 - uvs[2][0]) < 1e-6, (label, uv)
    assert abs(v1 - uvs[3][1]) < 1e-6 and abs(v3 - uvs[2][1]) < 1e-6, (label, uv)
    return {
        4: group_dir((0, 1) if u0 < u2 else (2, 3)),    # col0：低 u 一侧
        8: group_dir((2, 3) if u0 < u2 else (0, 1)),    # col15：高 u 一侧
        1: group_dir((0, 3) if v1 < v3 else (1, 2)),    # row0：低 v 一侧
        2: group_dir((1, 2) if v1 < v3 else (0, 3)),    # row15：高 v 一侧
    }


def rot_dir(d, steps):
    """绕 y 顺时针 steps×90°（与 BlockModelRotation y=90*f 同式：北→东）。"""
    dx, dy, dz = d
    for _ in range(int(steps) % 4):
        dx, dy, dz = -dz, dy, dx
    return (dx, dy, dz)


# ── 模型解析（按模型文件缓存）────────────────────────────────────────────────
MODEL_CACHE = {}


def model_info(mname):
    """→ {(face, bit): (local_dir, actual_bit)}；同一模型同一面必须自洽。"""
    if mname in MODEL_CACHE:
        return MODEL_CACHE[mname]
    path = os.path.join(MODELDIR, mname + ".json")
    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    texs = doc.get("textures") or {}
    agg = {}
    errs = []
    for ei, el in enumerate(doc.get("elements") or []):
        fr, to = el["from"], el["to"]
        for face, fb in (el.get("faces") or {}).items():
            if face not in FACES:
                errs.append("%s#%d 未知面 %s" % (mname, ei, face))
                continue
            if fb.get("rotation"):
                errs.append("%s#%d %s 带 rotation=%s（本脚本假定 0）"
                            % (mname, ei, face, fb.get("rotation")))
                continue
            ref = fb.get("texture", "")
            tref = texs.get(ref[1:]) if ref.startswith("#") else ref
            if not tref:
                errs.append("%s#%d %s 贴图引用解析不到: %s" % (mname, ei, face, ref))
                continue
            base = tref.rsplit("/", 1)[-1]
            m = MASK_RE.search(base)
            mask = int(m.group(1)) if m else 0
            if mask > 15:
                errs.append("%s#%d %s mask 越界: %s" % (mname, ei, face, base))
                continue
            try:
                dirs = texture_edge_dirs(
                    face_vertices(fr, to, face), fb["uv"], "%s#%d.%s" % (mname, ei, face))
            except AssertionError as e:
                errs.append(str(e))
                continue
            for bit in (1, 2, 4, 8):
                val = (dirs[bit], 1 if (mask & bit) else 0)
                key = (face, bit)
                if key in agg and agg[key] != val:
                    errs.append("%s 同面 %s bit%d 不自洽: %s vs %s"
                                % (mname, face, bit, agg[key], val))
                agg[key] = val
    info = (agg, errs)
    MODEL_CACHE[mname] = info
    return info


def parse_variant_key(key):
    """变体键 → (code, facing 名或 None, shape 名或 None)。"""
    code = 0
    facing = None
    shape = None
    for part in key.split(","):
        k, _, v = part.partition("=")
        if k in CONN_BITS:
            if v not in ("true", "false"):
                raise ValueError("布尔值非法: " + key)
            if v == "true":
                code |= CONN_BITS[k]
        elif k == "facing":
            facing = v
        elif k == "shape":
            shape = v
        else:
            raise ValueError("未知属性: " + key)
    return code, facing, shape


def expected_variant_count(b):
    """blockstate 应有变体数（六布尔 × facing × shape）。

    · 折板顶（dg）有 shape 属性：64 × facing4 × shapes；
    · 邻接拼形件（special）**没有** shape 属性（形状由六布尔推导）：
      64 × facing4（256），不是 64×4×6；
    · 其余连纹件：无朝向 64 / 有朝向 256；
    · 无连纹 facing 件：4 变体；两者都无：单变体 1。
    """
    fac = 4 if b["facing"] else 1
    if b["shape_kind"] == "dg":
        return 64 * fac * len(b["shapes"])
    if b["shape_kind"] == "special" or b["conn"]:
        return 64 * fac
    return fac


# ── 单个变体判定（注入自证也走它）────────────────────────────────────────────
def eval_state(conn, code, facing_idx, ydeg, info, shape=None):
    """返回该状态的违规列表 [(face, bit, exp, actual, world_dir)]。"""
    bad = []
    if ydeg != 90 * facing_idx:
        bad.append(("<y>", 0, 90 * facing_idx, ydeg, None))
    rot = (ydeg // 90) % 4
    for (face, bit), (ldir, actual) in sorted(info.items()):
        mode = conn.get(face)
        if mode is None:
            exp = 0
            wd = None
        elif mode == "x" and bit in (1, 2):
            exp = 0
            wd = None
        else:
            wd = rot_dir(ldir, rot)
            exp = 1 if (code & WORLD_BIT.get(wd, 0)) else 0
        if exp != actual:
            bad.append((face, bit, exp, actual, wd))
    return bad


def check_block(b, failures):
    bid = b["bid"]
    conn = b["conn"]
    path = os.path.join(BSDIR, bid + ".json")
    if not os.path.isfile(path):
        failures.append("%s: 缺 blockstate" % bid)
        return 0, 0
    with open(path, "r", encoding="utf-8") as f:
        bs = json.load(f)
    variants = bs.get("variants") or {}
    n_expect = expected_variant_count(b)
    if len(variants) != n_expect:
        failures.append("%s: 变体数 %d != 期望 %d" % (bid, len(variants), n_expect))
    n_states = 0
    n_bad = 0
    for key, body in variants.items():
        try:
            code, fname, _shape = parse_variant_key(key)
        except ValueError as e:
            failures.append("%s: %s" % (bid, e))
            continue
        if fname is None:
            f = 0
        elif fname in FACINGS:
            f = FACINGS.index(fname)
        else:
            failures.append("%s: 未知 facing %s" % (bid, fname))
            continue
        if not b["facing"] and fname is not None:
            failures.append("%s: 无朝向件出现 facing 键: %s" % (bid, key))
            continue
        mref = (body.get("model") or "")
        mname = mref.split("/")[-1]
        if not mname or not os.path.isfile(os.path.join(MODELDIR, mname + ".json")):
            failures.append("%s: 模型不存在 %s (%s)" % (bid, mref, key))
            continue
        info, merrs = model_info(mname)
        for e in merrs:
            failures.append("%s: %s" % (bid, e))
        ydeg = int(body.get("y", 0))
        bad = eval_state(conn, code, f, ydeg, info)
        n_states += 1
        if bad:
            n_bad += 1
            if len(failures) < 60:
                d = bad[0]
                failures.append(
                    "%s [%s] y=%d: face=%s bit=%d exp=%d actual=%d world=%s（共 %d 处）"
                    % (bid, key, ydeg, d[0], d[1], d[2], d[3], d[4], len(bad)))
    return n_states, n_bad


def inject_self_proof(blocks):
    """内存里把一条连纹态的 north 面 mask 位翻掉，要求同一判据变红。"""
    b = next(x for x in blocks if "north" in x["conn"] and x["facing"])
    with open(os.path.join(BSDIR, b["bid"] + ".json"), "r", encoding="utf-8") as f:
        bs = json.load(f)
    # 找一个 north 面 mask 位随 code 变化的状态（cn/ce/cw 任一为 true 且模型里有 north 面）
    for key, body in bs["variants"].items():
        code, fname, _ = parse_variant_key(key)
        f = FACINGS.index(fname)
        mname = body["model"].split("/")[-1]
        info, _ = model_info(mname)
        if ("north", 4) not in info and ("north", 8) not in info:
            continue
        if not any(code & x for x in (1, 2, 4, 8)):
            continue
        ydeg = int(body.get("y", 0))
        if eval_state(b["conn"], code, f, ydeg, info):
            continue
        bit = 4 if ("north", 4) in info else 8
        ldir, act = info[("north", bit)]
        tampered = dict(info)
        tampered[("north", bit)] = (ldir, 1 - act)
        bad = eval_state(b["conn"], code, f, ydeg, tampered)
        assert bad, "注入未变红: %s %s" % (b["bid"], key)
        print("[inject] %s [%s] north bit%d: actual %d→%d ⇒ 判红 %d 处（预期）"
              % (b["bid"], key, bit, act, 1 - act, len(bad)))
        return
    raise AssertionError("找不到可注入的连纹态")


def main():
    inject = "--inject" in sys.argv[1:]
    blocks = G.catalog()
    assert len(blocks) == G.EXPECTED_TOTAL, len(blocks)
    failures = []
    total_states = 0
    total_bad_states = 0
    bad_blocks = []
    for b in blocks:
        ns, nb = check_block(b, failures)
        total_states += ns
        total_bad_states += nb
        if nb:
            bad_blocks.append((b["bid"], nb))
    print("== v5 连纹 × 朝向 in-game 方向性复核（MC FaceBakery 口径）==")
    print("blocks=%d  states=%d  bad_states=%d  bad_blocks=%d"
          % (len(blocks), total_states, total_bad_states, len(bad_blocks)))
    for bid, nb in bad_blocks[:25]:
        print("  RED %-40s bad_states=%d" % (bid, nb))
    if len(bad_blocks) > 25:
        print("  ... 其余 %d 件" % (len(bad_blocks) - 25))
    for line in failures[:40]:
        print("  !! " + line)
    if inject:
        inject_self_proof(blocks)
    if failures or bad_blocks:
        print("FAIL")
        return 1
    print("OK（全部变体的贴图 mask 边 = 世界方向连接位）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
