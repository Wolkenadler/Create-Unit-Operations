#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_conn_cross_preview.py —— 第四代「连纹跨种类 / 跨饰面合并」方案对比试验预览。

问题：现在实装的规则是 6 邻**同一个 block id** 才置位（不同种类 / 不同饰面之间不连、各自留描边）。
本预览按 4 套连接规则（同场景、同镜头）出前后对比，供选方案：

  · now 现状（同 id）       ：邻格 block id 相同才连
  · A  同族跨饰面           ：同一「部件族」的不同饰面互相连
                              plinth 族 / cabinet 族 / shell 族 / roof 族 / window 族；其余 9 个可连纹件各自单成员族（= 现状）
  · B  26 件全互通          ：26 个有连纹能力的方块，两两相邻都连
  · C  同饰面跨部件         ：按视觉材质色分组（不按部件）：
                              graphite 石墨组 / brick 砖砌组 / olive 军绿组 / cream_steel 奶油·钢组；
                              其余 9 个功能件单列（各自一组，= 现状）

口径：
  · 「连上」判定只改 mask 位：对每格、每个 (pid, face) ∈ M.CONN 的面，4 位 mask 由
    M.FACE_DIRS[face] 的 4 个面内方向邻格是否「同组」决定（bit1=上边 row0、bit2=下边 row15、
    bit4=左边 col0、bit8=右边 col15；面掩码位见 gen_v4_machines_preview.FACE_DIRS）。
  · CONN 面 → v4c_<short>_<face>_m<NN>.png（mask 0 也用 v4c m00，与实装 blockstate c00 一致）；
    非 CONN 面 → 基础贴图 <blockid>_<face>.png。
  · 🔴 半连：只有 26 个方块有 v4c_*，且不是每个方块六面都有 CONN 变体（如 win/vent/electrode 缺 up/down，
    conveyor 缺 down/east/west，beam/busbar 缺 east/west，press_head 缺 down）。某面没有 CONN 变体时，
    即使相邻被判定「连上」，该面也只能画基础贴图 —— 预览如实呈现，并在每张卡片标注
    「缺 CONN 变体的可见面」。
  · 贴图只读 src/main/resources/assets/unit_operations/textures/block/ 的 v4_* / v4c_*（不用预览 _texpool）。
  · 渲染：工具/machine_render.py（model_tris + render，正交 z-buffer）。每格 = 一个 0..16 立方体元素，
    被邻格挡住的面剔除；同一场景 4 套规则完全同一镜头（az / el / center / fit），渲染后按 4 图并集紧裁同框。
  · 只写预览目录（幂等）：预览/第四代-连纹跨种类-20261226/_views/<key>_<now|a|b|c>.png + index.html
    （图片全部 base64 内嵌）。不改 src / 不改任何既有脚本 / 不构建 / 不部署 / 不 commit。

跑法：python 工具/gen_v4_conn_cross_preview.py
"""
import base64
import hashlib
import io
import os
import shutil
import sys

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

from PIL import Image
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_blocks_assets as B        # noqa: E402
import gen_v4_machines_preview as M     # noqa: E402
import machine_render as R              # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-连纹跨种类-20261226")
VIEWDIR = os.path.join(OUT, "_views")
TEXDIR = B.TEXDIR

FACES = ("north", "south", "east", "west", "up", "down")
NORMAL = {
    "north": (0, 0, -1), "south": (0, 0, 1),
    "east": (1, 0, 0), "west": (-1, 0, 0),
    "up": (0, 1, 0), "down": (0, -1, 0),
}
FACE_ZH = {"north": "北 north", "south": "南 south", "east": "东 east",
           "west": "西 west", "up": "上 up", "down": "下 down"}
DIR_CN = {(0, 1, 0): "上 up", (0, -1, 0): "下 down", (0, 0, -1): "北 north",
          (0, 0, 1): "南 south", (1, 0, 0): "东 east", (-1, 0, 0): "西 west"}

BG = (22, 24, 28)
RENDER_W = 640
SS = 2
MARGIN = 0.92
CROP_PAD = 12

RULES = ("now", "A", "B", "C")
RULE_LABEL = {
    "now": "现状（同 id）",
    "A": "方案 A · 同族跨饰面",
    "B": "方案 B · 26 件全互通",
    "C": "方案 C · 同饰面跨部件",
}
RULE_SHORT = {"now": "现状", "A": "A", "B": "B", "C": "C"}
AXIS_ORDER = {"x": 0, "y": 1, "z": 2}
# 沿某轴相邻时，接缝会体现在这两个「轴内」面的 4 个方位位之外的那 4 个面上
AXIS_SEAM_FACES = {
    (1, 0, 0): ("x", ("north", "south", "up", "down")),
    (0, 1, 0): ("y", ("north", "south", "east", "west")),
    (0, 0, 1): ("z", ("up", "down", "east", "west")),
}

# ── block id ↔ (pid, fin) ────────────────────────────────────────────────────
INFO = {bid: (pid, fin) for (bid, pid, fin) in B.V4_BLOCKS}
assert len(INFO) == 39, len(INFO)
CONN_IDS = [bid for (bid, pid, fin) in B.V4_BLOCKS
            if any((pid, f) in M.CONN for f in FACES)]
assert len(CONN_IDS) == 26, len(CONN_IDS)


def conn_faces(bid):
    pid, _fin = INFO[bid]
    return [f for f in FACES if (pid, f) in M.CONN]


def missing_conn_faces(bid):
    pid, _fin = INFO[bid]
    return [f for f in FACES if (pid, f) not in M.CONN]


# ── 分组表 ───────────────────────────────────────────────────────────────────
# 方案 A · 部件族（window 三色归一族；其余可连纹件各自单成员族）
FAMILY_GROUPS = [
    ("plinth 族", ["v4_plinth", "v4_plinth_brick", "v4_plinth_graphite",
                   "v4_plinth_olive", "v4_plinth_steel"]),
    ("cabinet 族", ["v4_cabinet", "v4_cabinet_brick", "v4_cabinet_steel"]),
    ("shell 族", ["v4_shell", "v4_shell_brick", "v4_shell_graphite"]),
    ("roof 族", ["v4_roof_brick", "v4_roof_graphite", "v4_roof_olive"]),
    ("window 族", ["v4_win_blue", "v4_win_amber", "v4_win_quartz"]),
]
FAMILY_SINGLES = [bid for bid in CONN_IDS
                  if bid not in {b for _g, ms in FAMILY_GROUPS for b in ms}]
assert len(FAMILY_SINGLES) == 9, FAMILY_SINGLES

FAMILY_KEY = {}
for _g, _ms in FAMILY_GROUPS:
    for _b in _ms:
        assert _b in CONN_IDS and _b not in FAMILY_KEY, _b
        FAMILY_KEY[_b] = _g
for _b in FAMILY_SINGLES:
    FAMILY_KEY[_b] = "single:" + _b
assert set(FAMILY_KEY) == set(CONN_IDS)

# 方案 C · 材质色组（按基础贴图视觉材质色归组，不按部件）  — 可在页面查看最终组表
C_GROUPS = [
    ("graphite 石墨组", ["v4_plinth_graphite", "v4_shell_graphite", "v4_roof_graphite"],
     "石墨深灰底 + 黄铜 / 深色腰线：同色系跨部件"),
    ("brick 砖砌组", ["v4_plinth_brick", "v4_cabinet_brick", "v4_shell_brick", "v4_roof_brick"],
     "红砖砌体（4px 行高 / 8px 错缝）：同砖纹跨部件"),
    ("olive 军绿组", ["v4_plinth_olive", "v4_shell", "v4_roof_olive", "v4_vent"],
     "军绿搪瓷（v4_shell 基色 = olive）；v4_vent 侧百叶为橄榄色，按视觉色归入"),
    ("cream_steel 奶油/钢组", ["v4_plinth", "v4_cabinet", "v4_post", "v4_beam",
                                "v4_plinth_steel", "v4_cabinet_steel"],
     "奶油搪瓷（plinth/cabinet/post/beam 基色 cream）+ 钢灰饰面（steel）——同为中性浅灰米色系"),
]
C_SINGLES = [bid for bid in CONN_IDS
             if bid not in {b for _g, ms, _d in C_GROUPS for b in ms}]
assert len(C_SINGLES) == 9, C_SINGLES
C_KEY = {}
for _g, _ms, _d in C_GROUPS:
    for _b in _ms:
        assert _b in CONN_IDS and _b not in C_KEY, _b
        C_KEY[_b] = _g
for _b in C_SINGLES:
    C_KEY[_b] = "single:" + _b
assert set(C_KEY) == set(CONN_IDS)


def group_key(rule, bid):
    assert bid in CONN_IDS, bid
    if rule == "now":
        return ("id", bid)
    if rule == "A":
        return ("A", FAMILY_KEY[bid])
    if rule == "B":
        return ("B", "all")
    if rule == "C":
        return ("C", C_KEY[bid])
    raise ValueError(rule)


# ── 贴图 ─────────────────────────────────────────────────────────────────────
def base_name(bid, face):
    return "%s_%s" % (bid, face)


def conn_name(bid, face, mask):
    return "v4c_%s_%s_m%02d" % (bid[len("v4_"):], face, mask)


TEX_CACHE = {}
TEX_USED = set()


def tex_path(name):
    return os.path.join(TEXDIR, name + ".png")


def load_tex(name):
    if name in TEX_CACHE:
        return TEX_CACHE[name]
    path = tex_path(name)
    assert os.path.isfile(path), "缺贴图: " + path
    im = Image.open(path).convert("RGB")
    assert im.size == (16, 16), (name, im.size)
    arr = np.asarray(im, dtype=np.float32)
    TEX_CACHE[name] = arr
    TEX_USED.add(name)
    return arr


# ── mask（按规则判定邻格是否同组）─────────────────────────────────────────────
def cell_mask(scene, x, y, z, bid, face, rule):
    mask = 0
    gk = group_key(rule, bid)
    for bit, (dx, dy, dz) in zip((1, 2, 4, 8), M.FACE_DIRS[face]):
        nbid = scene.get((x + dx, y + dy, z + dz))
        if nbid is not None and group_key(rule, nbid) == gk:
            mask |= bit
    return mask


def face_tex_name(scene, x, y, z, bid, face, rule):
    pid, _fin = INFO[bid]
    if (pid, face) in M.CONN:
        return conn_name(bid, face, cell_mask(scene, x, y, z, bid, face, rule))
    return base_name(bid, face)


# ── 判定分析（哪些相邻对被判「连上」/ 哪些可见面缺 CONN 变体 → 半连）──────────
def analyze(scene, rule):
    pairs = {}
    half = {}
    for (x, y, z), bid in sorted(scene.items()):
        gk = group_key(rule, bid)
        for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
            nx, ny, nz = x + d[0], y + d[1], z + d[2]
            nbid = scene.get((nx, ny, nz))
            if nbid is None or group_key(rule, nbid) != gk:
                continue
            axis, seam = AXIS_SEAM_FACES[d]
            pairs[(bid, nbid, axis)] = pairs.get((bid, nbid, axis), 0) + 1
            for (px, py, pz), cb in (((x, y, z), bid), ((nx, ny, nz), nbid)):
                pid = INFO[cb][0]
                for f in seam:
                    if (pid, f) in M.CONN:
                        continue
                    fx, fy, fz = NORMAL[f]
                    if (px + fx, py + fy, pz + fz) in scene:
                        continue   # 该面被邻格挡住，不可见
                    half[(cb, f)] = half.get((cb, f), 0) + 1
    return {"pairs": pairs, "half": half, "n_pairs": sum(pairs.values())}


def pairs_text(an):
    if not an["n_pairs"]:
        return "<span class='dim'>无（0 处）</span>"
    items = []
    for (a, b, axis), n in sorted(
            an["pairs"].items(), key=lambda kv: (AXIS_ORDER[kv[0][2]], kv[0][0], kv[0][1])):
        items.append("<code>%s</code>↔<code>%s</code> <span class='dim'>沿 %s ×%d</span>"
                     % (a, b, axis, n))
    return "相连 %d 处：%s" % (an["n_pairs"], "；".join(items))


def half_text(an):
    if not an["half"]:
        return "<span class='dim'>无</span>"
    by = {}
    for (bid, f) in an["half"]:
        by.setdefault(bid, []).append(f)
    parts = []
    for bid in sorted(by):
        fs = [f for f in FACES if f in by[bid]]
        parts.append("<code>%s</code>·%s" % (bid, "/".join(fs)))
    return "缺 CONN 变体的可见面（仍画基础贴图）：" + "、".join(parts)


# ── 场景定义 ─────────────────────────────────────────────────────────────────
def fill_box(sx, sy, sz, fn):
    out = {}
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                bid = fn(x, y, z) if callable(fn) else fn
                if bid:
                    out[(x, y, z)] = bid
    return out


def add_scene(key, group, title, scene, desc, obs, az=315.0, el=30.0):
    for bid in scene.values():
        assert bid in CONN_IDS, ("场景里有非可连纹方块", key, bid)
    dims = (max(k[0] for k in scene) + 1, max(k[1] for k in scene) + 1,
            max(k[2] for k in scene) + 1)
    blocks = []
    for (_x, _y, _z), bid in sorted(scene.items(), key=lambda kv: kv[1]):
        if bid not in blocks:
            blocks.append(bid)
    return {"key": key, "group": group, "title": title, "scene": scene, "dims": dims,
            "blocks": blocks, "desc": desc, "obs": obs, "az": az, "el": el}


def build_scenes():
    S = []

    def A(*a, **kw):
        S.append(add_scene(*a, **kw))

    # ── 题述 9 个场景 ───────────────────────────────────────────────────────
    A("roof_three", "main", "屋面三兄弟：石墨 | 砖砌 | 军绿（3×1×1）",
      fill_box(3, 1, 1, lambda x, y, z: ["v4_roof_graphite", "v4_roof_brick", "v4_roof_olive"][x]),
      "石墨 / 砖砌 / 军绿三种饰面的屋面排成一行：看顶面压型钢板肋条与侧面金线 / 钢线跨块延续。"
      "三种屋面六面都有 CONN 变体，所以 A / B 下共边全部去描边（无半连）。",
      "A（同族）在屋面族里把三种饰面全连起来，肋条对齐、只靠底色区分材质，观感最好；"
      "B 与 A 在本场景结果相同；C 把三色分属石墨 / 砖 / 军绿三组，完全等于现状。",
      az=315.0, el=32.0)
    A("plinth_five", "main", "基座五饰面：奶油 | 砖砌 | 军绿 | 钢 | 石墨（5×1×1）",
      fill_box(5, 1, 1, lambda x, y, z: [
          "v4_plinth", "v4_plinth_brick", "v4_plinth_olive", "v4_plinth_steel",
          "v4_plinth_graphite"][x]),
      "五种饰面的基座排成一行：看侧面横向黄铜压边、结构线与顶面内框在共边处的处理。"
      "五块六面都有 CONN 变体，无半连。",
      "A 与 B 结果相同：五块连成一整条，横向结构线全部拉通，材质交界只靠底色区分（砖→军绿→钢→石墨）；"
      "C 因为相邻块都不在同一材质组（奶油/钢不相邻），与现状同图。",
      az=315.0, el=30.0)
    A("cabinet_three", "main", "柜体三饰面：奶油 | 砖砌 | 钢（3×2×1）",
      fill_box(3, 2, 1, lambda x, y, z: [
          "v4_cabinet", "v4_cabinet_brick", "v4_cabinet_steel"][x]),
      "三种饰面的柜体各 2 格高排成一面墙：看侧面内框只在孤立块出现、成排时无缝。"
      "三种柜体六面都有 CONN，无半连。",
      "A 与 B 相同：三列柜体 2×3 全部连成一片，内框只在整面墙外缘保留；"
      "C 下奶油柜体与钢饰面柜体虽同属奶油/钢组，但中间隔着砖砌柜体 → 与现状同图。",
      az=315.0, el=26.0)
    A("shell_three", "main", "重型壳三饰面：石墨 | 砖砌 | 军绿（3×2×1）",
      fill_box(3, 2, 1, lambda x, y, z: [
          "v4_shell_graphite", "v4_shell_brick", "v4_shell"][x]),
      "三种饰面的重型壳各 2 格高排成一面墙：看侧面腰线（深色带 + 黄铜铆点）与顶/底钢板压边跨块延续。"
      "三种壳六面都有 CONN，无半连。",
      "A 与 B 相同：侧面腰线贯穿三种材质，竖向也连通；C 三色分属三组 → 与现状同图。",
      az=315.0, el=26.0)
    A("win_three", "main", "窗三色：蓝 | 琥珀 | 石英（3×2×1 墙）",
      fill_box(3, 2, 1, lambda x, y, z: [
          "v4_win_blue", "v4_win_amber", "v4_win_quartz"][x]),
      "三色玻璃窗各 1 列、2 格高拼成一面墙：看窗框只在孤立块 / 边缘出现，中间成片玻璃。"
      "🔴 窗只有四个侧面有 CONN 变体，up/down 没有 → 连上时顶面（可见）仍画基础贴图的孤立窗框（半连）。",
      "A 与 B 相同：正面 / 侧面玻璃跨三色连成整片、竖向也无缝；但墙顶面每格仍是孤立钢框（半连），"
      "俯视时会看到窗户顶面一格格分开 —— 若采用 A/B，建议给窗补 up/down 的 CONN 变体。C 下三色各单列，与现状同图。",
      az=315.0, el=14.0)
    A("stack_vertical", "main", "竖向叠层：基座 → 柜体 → 壳体 → 屋面（1×4×1 柱）",
      fill_box(1, 4, 1, lambda x, y, z: [
          "v4_plinth_graphite", "v4_cabinet_brick", "v4_shell_graphite",
          "v4_roof_graphite"][y]),
      "自下而上：v4_plinth_graphite / v4_cabinet_brick / v4_shell_graphite / v4_roof_graphite。"
      "不同部件上下相接：竖向相邻通过侧面贴图的 bit1（上边）/ bit2（下边）体现；四块六面都有 CONN 变体，无半连。",
      "现状 / A：四个部件族 / 现 id 都不同，全部不连（A 与现状同图）；"
      "B：三处竖向接缝全部去掉，但砖砌柜体夹在石墨之间，上下都去描边后砖纹直接顶到石墨侧腰线；"
      "C：只有 shell_graphite ↔ roof_graphite 连上（同石墨组），柱顶两格侧面连成一体、底两格仍各自收边。",
      az=315.0, el=16.0)
    A("graphite_wall", "main", "同饰面跨部件横排：基座 | 壳体 | 屋面 石墨（3×2×1 墙）",
      fill_box(3, 2, 1, lambda x, y, z: [
          "v4_plinth_graphite", "v4_shell_graphite", "v4_roof_graphite"][x]),
      "石墨饰面的基座 / 壳体 / 屋面各 2 格高排成一面墙。三块六面都有 CONN 变体，无半连。",
      "现状 / A：三块部件族不同，全部不连（A 与现状同图）；"
      "B 与 C 结果相同：整面 3×2 石墨墙除最外缘外全部无缝——底座压边、壳体腰线、屋面肋条在共边处直接相接，"
      "是「同材质色一片」最直观的样板。",
      az=315.0, el=22.0)
    A("brick_row", "main", "砖砌跨部件横排：基座 | 柜体 | 壳体 | 屋面（4×1×1）",
      fill_box(4, 1, 1, lambda x, y, z: [
          "v4_plinth_brick", "v4_cabinet_brick", "v4_shell_brick", "v4_roof_brick"][x]),
      "四种砖砌饰面的部件排成一行：看砖缝（4px 行高 / 8px 错缝）、黄铜压边与顶面跨部件延续。"
      "四块六面都有 CONN，无半连。",
      "现状 / A：四个部件族都不同 → 全部不连（A 与现状同图）；"
      "B 与 C 相同：四块砖砌连成一整条，砖缝跨部件对齐延续、黄铜线拉通，效果很自然（同为 brick 纹理）。",
      az=315.0, el=30.0)
    A("machine_chunk", "main", "机器局部：石墨基座 + 壳体 + 屋面 三层（3×3×3）",
      fill_box(3, 3, 3, lambda x, y, z: [
          "v4_plinth_graphite", "v4_shell_graphite", "v4_roof_graphite"][y]),
      "模仿机器局部：底层 3×3 石墨基座、中层 3×3 石墨壳体、顶层 3×3 石墨屋面顶盖。"
      "三块六面都有 CONN，无半连。",
      "现状 / A：层内同 id 本来就连（基座 / 壳体 / 屋面各自内部无缝），但三层之间各自收边；"
      "B 与 C 相同：三层石墨完全熔成一体——侧面壳体腰线与基座压边、屋面压边在层间去描边，"
      "像一整块浇出来的石墨机壳，是 C 方案在真实机器相邻关系下最想达到的观感。",
      az=315.0, el=28.0)

    # ── 补充场景：半连与跨组验证 ─────────────────────────────────────────────
    A("olive_cross", "extra", "橄榄组跨部件 + 排气罩半连（4×1×1）",
      fill_box(4, 1, 1, lambda x, y, z: [
          "v4_plinth_olive", "v4_shell", "v4_vent", "v4_roof_olive"][x]),
      "军绿基座 | 军绿壳体 | 排气罩（橄榄色）| 军绿屋面排成一行：C 的 olive 组跨部件（含 vent），"
      "验证 vent 只有四个侧面是 CONN 面 → 顶面（可见）仍画基础贴图（半连）。",
      "现状 / A：A 下四块部件族/现 id 都不同 → 不连（A 与现状同图）；"
      "B 与 C 相同：vent 侧面百叶向两侧延伸、与基座黄铜线 / 壳体腰线 / 屋面压边去描边相接；"
      "但 vent 顶面的格栅仍是孤立块画面，顶视可见一列断开的格子。",
      az=315.0, el=30.0)
    A("cream_steel_cross", "extra", "奶油/钢组跨部件 + 跨组隔断（5×1×1）",
      fill_box(5, 1, 1, lambda x, y, z: [
          "v4_plinth", "v4_post", "v4_vent", "v4_beam", "v4_cabinet_steel"][x]),
      "奶油基座 | 立柱 | 排气罩 | 横梁 | 钢饰面柜体排成一行："
      "C 奶油/钢组内 plinth↔post、beam↔cabinet_steel 相邻而连，vent 属 olive 组把中间隔断；"
      "B 五块全连（vent 顶 / 底无 CONN → 半连）。",
      "现状 / A：不同 id / 不同族 → 全部不连（A 与现状同图）；"
      "B：五块连成一条，vent 顶面和底面仍为孤立格栅（半连）；"
      "C：两端两对各连（立柱-基座、横梁-柜体），中间 vent 两侧保留描边，验证「同色系连通 + 跨色系隔断」。",
      az=315.0, el=30.0)
    A("functional_half", "extra", "功能件跨类型半连：排气罩 | 电极 | 传送带 | 通风栅（4×1×1）",
      fill_box(4, 1, 1, lambda x, y, z: [
          "v4_vent", "v4_electrode", "v4_conveyor", "v4_grille"][x]),
      "四个功能件排成一行，专看「无 CONN 变体的面」在 B 下的半连："
      "vent / electrode 缺 up+down，conveyor 缺 down+east+west（up/north/south 有），grille 六面全有。",
      "现状 / A / C：各件都是单成员族 → 都不连，三张同图；"
      "B：四个侧面全部连上（侧面描边消失、吊带 / 铜带 / 皮带 / 格栅延续），"
      "但顶面只有 conveyor 与 grille 有 CONN 变体 → vent、electrode 顶面仍是孤立块（半连），"
      "一列看过去顶面断成两种画风。这组最能说明：B 不加补面会露馅。",
      az=315.0, el=30.0)
    return S


SCENES = build_scenes()
assert [s["key"] for s in SCENES if s["group"] == "main"] == [
    "roof_three", "plinth_five", "cabinet_three", "shell_three", "win_three",
    "stack_vertical", "graphite_wall", "brick_row", "machine_chunk"]
assert [s["key"] for s in SCENES if s["group"] == "extra"] == [
    "olive_cross", "cream_steel_cross", "functional_half"]
assert len(SCENES) == 12, len(SCENES)


# ── 渲染 ─────────────────────────────────────────────────────────────────────
def scene_tris(scene, rule):
    texs, idx = [], {}

    def tid(name):
        if name not in idx:
            idx[name] = len(texs)
            texs.append(load_tex(name))
        return idx[name]

    elems = []
    for (x, y, z), bid in sorted(scene.items()):
        faces = {}
        for face in FACES:
            nx, ny, nz = NORMAL[face]
            if (x + nx, y + ny, z + nz) in scene:
                continue
            name = face_tex_name(scene, x, y, z, bid, face, rule)
            faces[face] = ((0.0, 0.0, 16.0, 16.0), tid(name), 0)
        elems.append({"frm": (x * 16.0, y * 16.0, z * 16.0),
                      "to": ((x + 1) * 16.0, (y + 1) * 16.0, (z + 1) * 16.0),
                      "faces": faces})
    return texs, R.model_tris(elems)


def render_scene(scene, rule, az, el):
    texs, tris = scene_tris(scene, rule)
    assert tris, rule
    sx = max(k[0] for k in scene) + 1
    sy = max(k[1] for k in scene) + 1
    sz = max(k[2] for k in scene) + 1
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0)
    return R.render(texs, tris, W=RENDER_W, ss=SS, az=az, el=el, bg=BG,
                    center=center, fit=fit, margin=MARGIN)


def crop_common(ims, pad=CROP_PAD):
    """4 张图共用同一裁剪框（非背景像素并集）→ 左右上下完全对齐同框。"""
    bg = np.array(BG, dtype=np.int16)
    m = None
    for im in ims:
        a = np.asarray(im.convert("RGB"), dtype=np.int16)
        mm = np.abs(a - bg).max(axis=2) > 4
        m = mm if m is None else (m | mm)
    ys, xs = np.where(m)
    assert len(xs), "渲染结果是纯背景？"
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(ims[0].width, int(xs.max()) + 1 + pad)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(ims[0].height, int(ys.max()) + 1 + pad)
    box = (x0, y0, x1, y1)
    return [im.crop(box) for im in ims]


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


# ── HTML ─────────────────────────────────────────────────────────────────────
CSS = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--ok:#6fbf73;
--c-now:#9fb0c2;--c-a:#e0b04a;--c-b:#c4602a;--c-c:#6fa8d8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0;font-size:17px}
h4{margin:0 0 6px;font-size:14px;color:var(--acc)}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1540px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:16px 0;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:12px;padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.imgs4{display:grid;grid-template-columns:1fr 1fr}
.imgs4 .col{padding:10px 12px 12px;border-bottom:1px solid var(--line)}
.imgs4 .col:nth-child(odd){border-right:1px solid var(--line)}
.imgs4 .col:nth-last-child(-n+2){border-bottom:none}
.imgs4 .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.imgs4 img{width:100%;display:block;border-radius:8px;background:#16181d}
.cap{margin-top:8px;font-size:13.5px;font-weight:700;letter-spacing:.4px}
.cap .k{font-weight:400;font-size:12px;color:var(--dim);margin-left:8px;letter-spacing:0}
.r-now{color:var(--c-now)}.r-A{color:var(--c-a)}.r-B{color:var(--c-b)}.r-C{color:var(--c-c)}
.body{padding:10px 16px 12px}
.row{margin:4px 0}
.note{color:var(--tx)}
.dim{color:var(--dim);font-size:12px}
.k{color:var(--acc);font-weight:600}
table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{border-bottom:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top;font-size:12.5px}
th{background:var(--panel2);color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
table.rt{margin:8px 0 4px}
table.rt td:first-child{white-space:nowrap;font-weight:700}
table.rt td:last-child{white-space:nowrap}
.ok{color:var(--ok)}
.grp2{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:10px 0}
.grp{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 14px 12px}
.grp table{border:none;background:transparent}
.grp td,.grp th{border-bottom:1px solid var(--line);padding:5px 6px}
.grp tr:last-child td{border-bottom:none}
.nav{display:flex;flex-wrap:wrap;gap:6px}
.nav a{font-size:12px;color:var(--tx);text-decoration:none;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:2px 10px}
.nav a:hover{border-color:var(--acc);color:var(--acc)}
.colors{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:middle}
@media(max-width:900px){.imgs4{grid-template-columns:1fr}.imgs4 .col:nth-child(odd){border-right:none}.imgs4 .col:nth-last-child(-n+2){border-bottom:1px solid var(--line)}.imgs4 .col:last-child{border-bottom:none}.grp2{grid-template-columns:1fr}}
"""


def build_html(results, tex_counts, idem_note, scenes_hash_note):
    out = []
    n_main = sum(1 for s in SCENES if s["group"] == "main")
    n_extra = sum(1 for s in SCENES if s["group"] == "extra")
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 连纹跨种类/跨饰面合并 · 方案对比试验</title><style>%s</style></head><body>" % CSS)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 连纹跨种类 / 跨饰面合并 · 方案对比试验</h1>"
               "<div class='sub'>2026-12-26 · 26 个可连纹 v4 方块 · 4 套连接规则"
               "（<span class='r-now'>现状（同 id）</span> · <span class='r-A'>A 同族跨饰面</span> · "
               "<span class='r-B'>B 26 件全互通</span> · <span class='r-C'>C 同饰面跨部件</span>）× "
               "%d 个场景（%d 主场景 + %d 补充）· 贴图只读 <code>src/.../textures/block/</code> 的 v4_* 基础贴图与 v4c_* 连纹贴图"
               "（不用预览 _texpool）· 只读预览（未改 src / 未构建 / 未部署）</div></div></header>"
               % (len(SCENES), n_main, n_extra))
    out.append("<div class='wrap'>")

    # 场景索引
    out.append("<h2>场景索引</h2><div class='nav'>")
    for i, s in enumerate(SCENES, 1):
        out.append("<a href='#s-%s'>%d · %s</a>" % (s["key"], i, s["title"]))
    out.append("</div>")

    # 一、问题与规则
    out.append("<h2>一、问题与 4 套规则</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>问题</b>：现在实装的连纹规则是 6 邻<strong>同一个 block id</strong> 才置位"
               "（<code>V4ConnectedBlock</code> 的 6 个布尔属性 → 64 态 → <code>&lt;blockid&gt;_cNN.json</code>）；"
               "不同种类 / 不同饰面之间不连，各自留描边。机器上基座 / 柜体 / 壳体 / 屋面 / 窗相邻处就是一层层各自收边"
               "（见每个场景的「现状」图）。</div>"
               "<div class='pr'><b><span class='r-now'>现状（同 id）</span></b>：邻格 block id 相同才置位（现行规则，作基准）。</div>"
               "<div class='pr'><b><span class='r-A'>方案 A · 同族跨饰面</span></b>：同一「部件族」的不同饰面互相连。"
               "plinth 族 / cabinet 族 / shell 族 / roof 族 / window 族；其余 9 个可连纹件各自单成员族（= 现状）。组表见下。</div>"
               "<div class='pr'><b><span class='r-B'>方案 B · 26 件全互通</span></b>：26 个有连纹能力的方块，"
               "任意两件相邻都置位（不论部件 / 饰面）。</div>"
               "<div class='pr'><b><span class='r-C'>方案 C · 同饰面跨部件</span></b>：按视觉材质色分组（不按部件）："
               "graphite 石墨组 / brick 砖砌组 / olive 军绿组 / cream_steel 奶油·钢组；其余 9 个功能件单列（各自一组，= 现状）。"
               "组表（含归组说明）见下。</div>"
               "<div class='pr'><b>渲染口径</b>：与上一版连纹预览一致——每格 = 一个 0..16 立方体，六面各选贴图；"
               "<code>(pid, face) ∈ CONN</code> 的面取 <code>v4c_&lt;short&gt;_&lt;face&gt;_m&lt;NN&gt;.png</code>"
               "（mask 由该规则判定的 4 个面内邻格是否同组得到，位序同 <code>FACE_DIRS</code>：bit1 上 row0 / bit2 下 row15 / "
               "bit4 左 col0 / bit8 右 col15；mask 0 也用 v4c m00，与实装 c00 态一致），非 CONN 面用基础贴图 "
               "<code>&lt;blockid&gt;_&lt;face&gt;.png</code>；被邻格挡住的面剔除；同一场景 4 张完全同一镜头（az / el / center / fit），"
               "按 4 图并集紧裁同框。竖向相邻通过侧面贴图的 bit1（上边）/ bit2（下边）体现。</div>"
               "<div class='pr'><b>🔴 半连（无 CONN 变体的面）</b>：只有 26 个方块有 <code>v4c_*</code>，而且不是每个方块六面都有"
               " CONN 变体（如 win_* / vent / electrode 缺 up+down；conveyor 缺 down+east+west；beam / busbar 缺 east+west；"
               "press_head 缺 down）。<strong>某面没有 CONN 变体时，即使相邻被判定「连上」，该面也只能画基础贴图</strong>——"
               "本预览如实呈现这种半连效果，并在每张卡片表格里列出「缺 CONN 变体的可见面」。</div>"
               "<div class='pr'><b>Java 侧改造思路</b>：6 个布尔属性（cn / cs / ce / cw / cu / cd）、64 态 blockstate、"
               "<code>&lt;blockid&gt;_cNN.json</code> 模型与现有 2208 张 v4c 贴图<strong>全部不变</strong>；"
               "只把判定「邻格是否连上」的谓词（现状的 <code>neighborState.is(this)</code>）换成按「连接组」判定的谓词："
               "<code>connectsTo(BlockState neighbor)</code> → 比较两格所属连接组是否相同（组可写在 block tag 上，"
               "或 Java 侧一张 <code>Map&lt;Block, String&gt;</code> 表；A / B / C 就是三张不同的组表）。"
               "放置（getStateForPlacement）与 updateShape 的六个方向统一调用同一谓词即可，blockstate / 模型 / 贴图零改动。</div>"
               "<div class='pr'><b>若采用 B / C 的补面建议</b>：优先给 win_* / vent / electrode 补 up+down CONN 变体、"
               "conveyor 补 down CONN、beam / busbar 补 east+west、press_head 补 down —— 否则卡片里标出的半连面会露馅"
               "（见场景 5 / 10 / 11 / 12）。</div>"
               "</div>")

    # 二、分组表与 CONN 面表
    out.append("<h2>二、分组表与 CONN 面表</h2>")
    out.append("<div class='grp2'>")
    out.append("<div class='grp'><h4>方案 A · 部件族表（同族跨饰面）</h4>"
               "<table><thead><tr><th>族</th><th>成员</th></tr></thead><tbody>")
    for g, ms in FAMILY_GROUPS:
        out.append("<tr><td>%s</td><td>%s</td></tr>"
                   % (g, "、".join("<code>%s</code>" % b for b in ms)))
    out.append("<tr><td>单成员族（= 现状）</td><td>%s</td></tr>"
               % "、".join("<code>%s</code>" % b for b in FAMILY_SINGLES))
    out.append("</tbody></table></div>")
    out.append("<div class='grp'><h4>方案 C · 材质色组表（同饰面跨部件）</h4>"
               "<table><thead><tr><th>组</th><th>成员</th><th>归组说明</th></tr></thead><tbody>")
    for g, ms, d in C_GROUPS:
        out.append("<tr><td>%s</td><td>%s</td><td class='dim'>%s</td></tr>"
                   % (g, "、".join("<code>%s</code>" % b for b in ms), d))
    out.append("<tr><td>功能件单列（= 现状）</td><td>%s</td><td class='dim'>每种各自一组；如需配色统一可再议</td></tr>"
               % "、".join("<code>%s</code>" % b for b in C_SINGLES))
    out.append("</tbody></table></div>")
    out.append("</div>")
    out.append("<div class='principles'><div class='pr'><b>分组口径</b>：C 组按基础贴图的实际材质色归类（参考各块 north 面平均色：石墨 "
               "plinth_graphite #3f3930 / shell_graphite #3c3932 / roof_graphite #474237；砖 ~#6d4530–#724c36；军绿 "
               "plinth_olive #5e5f52 / shell #5d6157 / roof_olive #67685a / vent #555951；奶油 plinth #a0957c / cabinet #afa48a / "
               "post #aea489，钢 plinth_steel #66675c / cabinet_steel #696e64，beam #7d7c6b）。"
               "分组是主观的视觉材质色分类、最终以本表为准；C 组内跨部件连接时各件纹理细节不同（plinth 黄铜压边 vs shell 深色腰线 vs "
               "roof 压型肋条），共边处只去描边、纹理并不逐像素对齐，这是方案 C 的固有属性。</div></div>")

    out.append("<h3 style='margin-top:16px'>26 个可连纹方块 · 可连纹面（CONN）与缺 CONN 变体的面</h3>")
    out.append("<table><thead><tr><th>block id</th><th>pid / fin</th><th>可连纹面 CONN（v4c_* 存在）</th>"
               "<th>缺 CONN 变体的面（只能画基础贴图 → 半连）</th><th>方案 A 族 / 方案 C 组</th></tr></thead><tbody>")
    for bid in CONN_IDS:
        pid, fin = INFO[bid]
        cf = conn_faces(bid)
        mf = missing_conn_faces(bid)
        out.append("<tr><td><code>%s</code></td><td>%s / %s</td><td>%s</td><td>%s</td><td class='dim'>%s / %s</td></tr>"
                   % (bid, pid, fin if fin else "—（基色）",
                      " / ".join(cf),
                      ("<span style='color:#e0b04a'>" + " / ".join(mf) + "</span>") if mf else "<span class='dim'>无（六面全有）</span>",
                      FAMILY_KEY[bid], C_KEY[bid]))
    out.append("</tbody></table>")

    # 三、主场景
    out.append("<h2>三、场景对比（现状 / A / B / C 同镜头）</h2>")
    out.append("<div class='principles'><div class='pr'>每张卡片 2×2 四图：<b><span class='r-now'>现状（同 id）</span></b> · "
               "<b><span class='r-A'>方案 A · 同族跨饰面</span></b> · <b><span class='r-B'>方案 B · 26 件全互通</span></b> · "
               "<b><span class='r-C'>方案 C · 同饰面跨部件</span></b>，同一镜头、同一取景、同一裁剪框。"
               "每图下方标注规则名与「判定连上的相邻对数量」；表格给出各规则判定的相邻对、缺 CONN 变体的可见面（半连）、与现状的像素差。</div></div>")
    idx = 0
    for s in SCENES:
        if s["group"] != "main":
            continue
        idx += 1
        out.append(card_html(idx, s, results[s["key"]]))
    out.append("<h2>四、补充场景（半连与跨组验证）</h2>")
    for s in SCENES:
        if s["group"] != "extra":
            continue
        idx += 1
        out.append(card_html(idx, s, results[s["key"]]))

    # 五、校验
    out.append("<h2>五、校验记录</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>图像确实是渲染出来的</b>：每个场景 4 张图由 <code>machine_render.render</code> 实际渲染（640px、ss=2、正交 z-buffer），"
               "逐像素比对：每个场景至少有一个方案与现状有像素差；规则判定相邻对集合相同的，图像逐像素一致（见下表）。</div>"
               "<div class='pr'><b>贴图存在性</b>：本次引用基础贴图 <b>%d</b> 张（v4_*，src 全部 39 个 v4 方块共 234 张）、"
               "连纹贴图 <b>%d</b> 张（v4c_*，src 共 2208 张）；读盘时逐张断言存在且 16×16；构建前另断言 234 + 2208 张全部在位。</div>"
               "<div class='pr'><b>只写预览目录</b>：生成器 <code>工具/gen_v4_conn_cross_preview.py</code> 只写 "
               "<code>预览/第四代-连纹跨种类-20261226/_views/</code>（%d 张）与 <code>index.html</code>；未改 src / 未改既有脚本 / 未构建 / 未 commit。</div>"
               "<div class='pr'><b>幂等</b>：%s %s</div>"
               "</div>" % (tex_counts["base"], tex_counts["v4c"], 4 * len(SCENES), idem_note, scenes_hash_note))
    out.append("<table><thead><tr><th>#</th><th>场景</th><th>block id</th><th>尺寸</th><th>格数</th>"
               "<th>现状→A 像素差</th><th>现状→B 像素差</th><th>现状→C 像素差</th><th>图像相同关系</th></tr></thead><tbody>")
    for i, s in enumerate(SCENES, 1):
        r = results[s["key"]]
        d = r["diff_vs_now"]
        cells = []
        for rule in ("A", "B", "C"):
            if d[rule] == 0:
                cells.append("<td class='dim'>0（与现状同图）</td>")
            else:
                cells.append("<td class='ok'>%d（%.1f%%）</td>"
                             % (d[rule], 100.0 * d[rule] / r["total"]))
        out.append("<tr><td>%d</td><td>%s</td><td><code>%s</code></td><td>%s</td><td>%d</td>%s<td class='dim'>%s</td></tr>"
                   % (i, s["title"], " + ".join(s["blocks"]),
                      "×".join(str(x) for x in s["dims"]), len(s["scene"]),
                      "".join(cells), r["eq"]))
    out.append("</tbody></table>")

    # 六、观察与推荐
    out.append("<h2>六、观察与推荐（预览作者结论）</h2><div class='principles'>"
               "<div class='pr'><b>最稳妥：方案 A · 同族跨饰面</b>。同一部件的不同饰面本来就是同一套版式（同一张 CONN 函数，只换调色板）："
               "屋面三兄弟、基座五饰面、柜体三饰面、重型壳三饰面、窗三色都自然连成一片，共边去描边后纹理 / 线条严格对齐，"
               "材质交界靠底色就能分清；且不会把砖、石墨、奶油这些不相干的材质乱连。单成员件（vent/beam/conveyor 等）保持现状，无半连风险。</div>"
               "<div class='pr'><b>真实机器里最惊艳：方案 C · 同饰面跨部件</b>。场景 9 的石墨基座 + 壳体 + 屋面三层完全熔成一体"
               "（像一整块浇出来的石墨机壳），场景 8 的砖砌四件也像同一堵砖墙。代价：C 组表是人为约定（vent 归 olive、beam 归 cream/steel、"
               "功能件单列等），跨部件纹理细节的衔接只做到「去掉描边」——plinth 的黄铜压边与 shell 深色腰线相接处并不对齐，近看会有线条错位感。</div>"
               "<div class='pr'><b>不推荐直接开：方案 B · 26 件全互通</b>。砖 ↔ 石墨 ↔ 奶油 ↔ 军绿任意相邻都去描边，"
               "色系 / 图案完全不同的接缝反而更显突兀（像贴图错位）；再叠加半连（vent/electrode 顶面仍孤立、conveyor 顶面却连了），"
               "一列排开顶面画风断裂（场景 10–12）。除非未来给任意跨组都做过渡贴图，否则不建议全开。</div>"
               "<div class='pr'><b>半连是 B / C 的最大观感隐患</b>：窗三色墙正面很好看，但墙顶面仍是孤立钢框（场景 5）；"
               "olive / cream_steel 跨部件里的排气罩顶面、功能件排里的 vent / electrode 顶面都是孤立块（场景 10–12）。"
               "若采用 B / C，建议先补齐：win_* / vent / electrode 的 up+down，conveyor 的 down，beam / busbar 的 east+west，press_head 的 down。</div>"
               "<div class='pr'><b>推荐落地顺序</b>：① 先上方案 A（改动最小、纹理现成、观感稳定）；"
               "② 若想要「同材质一片」的机器观感，再叠加 C 中的 graphite / brick 两组（这两个组版式差异最小、接缝最自然），"
               "olive 组含 vent 需先补 vent 的 up/down；cream_steel 组里 beam 与 post/plinth 的色差和版式差异较大，可单独再议。"
               "③ 最终形态可考虑「A ∪ C」（同族 或 同材质色 即连）作为后继试验。</div>"
               "</div>")

    out.append("</div></body></html>")
    return "\n".join(out)


def card_html(idx, s, r):
    ids = " + ".join("unit_operations:" + b for b in s["blocks"])
    dims = "×".join(str(d) for d in s["dims"])
    n_cells = len(s["scene"])
    out = []
    out.append("<div class='card' id='s-%s'>" % s["key"])
    out.append("<div class='hd'><h3>%d · %s</h3><span class='id'>%s</span>"
               "<span class='tag'>%s · %d 块</span></div>"
               % (idx, s["title"], ids, dims, n_cells))
    out.append("<div class='imgs4'>")
    for rule in RULES:
        an = r["an"][rule]
        out.append("<div class='col'>"
                   "<div class='lab'>镜头 az %.0f° / el %.0f° · 同一取景</div>"
                   "<img src='data:image/png;base64,%s' alt='%s %s'>"
                   "<div class='cap r-%s'>%s<span class='k'>判定连上 %d 处</span></div>"
                   "</div>"
                   % (s["az"], s["el"], r["views"][rule], s["key"], RULE_LABEL[rule],
                      rule, RULE_LABEL[rule], an["n_pairs"]))
    out.append("</div>")
    out.append("<div class='body'>")
    out.append("<div class='row note'>%s</div>" % s["desc"])
    out.append("<div class='row dim'><span class='k'>图像相同关系</span>：%s</div>" % r["eq"])
    out.append("<table class='rt'><thead><tr><th>规则</th><th>判定为「连上」的相邻对</th>"
               "<th>半连：缺 CONN 变体的可见面</th><th>与现状像素差</th></tr></thead><tbody>")
    for rule in RULES:
        an = r["an"][rule]
        if rule == "now":
            difftxt = "<span class='dim'>基准</span>"
        else:
            dv = r["diff_vs_now"][rule]
            difftxt = ("<span class='dim'>0（与现状同图）</span>" if dv == 0
                       else "<span class='ok'>%d px（%.1f%%）</span>" % (dv, 100.0 * dv / r["total"]))
        out.append("<tr><td class='r-%s'>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                   % (rule, RULE_LABEL[rule], pairs_text(an), half_text(an), difftxt))
    out.append("</tbody></table>")
    out.append("<div class='row dim'><span class='k'>观察</span>：%s</div>" % s["obs"])
    out.append("</div></div>")
    return "\n".join(out)


# ── 主流程 ───────────────────────────────────────────────────────────────────
def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.isdir(VIEWDIR):
        shutil.rmtree(VIEWDIR)
    os.makedirs(VIEWDIR, exist_ok=True)

    # 0) 贴图在位断言（src 只读）：234 张基础 + 2208 张 v4c
    n_base = 0
    for bid, _pid, _fin in B.V4_BLOCKS:
        for face in FACES:
            assert os.path.isfile(tex_path(base_name(bid, face))), (bid, face)
            n_base += 1
    assert n_base == 234, n_base
    n_conn = 0
    for bid in CONN_IDS:
        for face in conn_faces(bid):
            for m in range(16):
                assert os.path.isfile(tex_path(conn_name(bid, face, m))), (bid, face, m)
                n_conn += 1
    assert n_conn == 2208, n_conn

    results = {}
    for s in SCENES:
        ims = [render_scene(s["scene"], rule, s["az"], s["el"]) for rule in RULES]
        ims = crop_common(ims)
        arrs = {}
        eq = {}
        for rule, im in zip(RULES, ims):
            p = os.path.join(VIEWDIR, "%s_%s.png" % (
                s["key"], {"now": "now", "A": "a", "B": "b", "C": "c"}[rule]))
            im.save(p)
            arrs[rule] = np.asarray(im.convert("RGB"), dtype=np.int16)
        # 逐像素比对
        for i, rule in enumerate(RULES):
            eq[rule] = arrs[rule]
        diffs = {}
        for rule in RULES:
            diffs[rule] = int((np.abs(arrs[rule] - arrs["now"]).max(axis=2) > 0).sum())
        total = arrs["now"].shape[0] * arrs["now"].shape[1]
        # 判定分析
        an = {rule: analyze(s["scene"], rule) for rule in RULES}
        # 校验：判定相邻对集合相同 ⇔ 图像逐像素一致；每个场景至少一个方案不同于现状
        eq_sets = {rule: set(an[rule]["pairs"].keys()) for rule in RULES}
        for rule in ("A", "B", "C"):
            same_pairs = (eq_sets[rule] == eq_sets["now"])
            same_img = (diffs[rule] == 0)
            assert same_pairs == same_img, (
                "场景 %s 规则 %s：相邻对集合相同=%s 但图像相同=%s" % (s["key"], rule, same_pairs, same_img))
        assert any(diffs[rule] > 0 for rule in ("A", "B", "C")), (
            "场景 %s：A/B/C 全部与现状同图" % s["key"])
        # 文件级校验：每张都是有效 PNG，且不同规则里至少有图像差异
        for rule in RULES:
            fn = os.path.join(VIEWDIR, "%s_%s.png" % (
                s["key"], {"now": "now", "A": "a", "B": "b", "C": "c"}[rule]))
            assert os.path.getsize(fn) > 1000, fn
            with Image.open(fn) as chk:
                assert chk.size == ims[0].size, (fn, chk.size)
        eq_txt = " ｜ ".join(" = ".join(RULE_LABEL[r_] for r_ in RULES if np.array_equal(arrs[r_], arrs[g[0]]))
                            for g in _eq_groups(RULES, arrs))
        results[s["key"]] = {
            "views": {rule: b64(im) for rule, im in zip(RULES, ims)},
            "diff_vs_now": diffs, "total": total, "an": an, "eq": eq_txt,
            "size": ims[0].size,
        }
        hp = []
        for rule in RULES:
            for (bid, f) in sorted(an[rule]["half"]):
                hp.append("%s:%s.%s" % (rule, bid, f))
        print("scene %-18s cells=%-2d pairs now/A/B/C=%d/%d/%d/%d  diff A/B/C=%d/%d/%d  eq: %s"
              % (s["key"], len(s["scene"]), an["now"]["n_pairs"], an["A"]["n_pairs"],
                 an["B"]["n_pairs"], an["C"]["n_pairs"], diffs["A"], diffs["B"], diffs["C"],
                 eq_txt))
        half_union = sorted({(b, f) for rule in RULES for (b, f) in an[rule]["half"]})
        if half_union:
            print("    half-connect faces: " + ", ".join("%s.%s" % (b, f) for b, f in half_union))

    # 1) 贴图使用统计
    used_base = sorted(n for n in TEX_USED if not n.startswith("v4c_"))
    used_conn = sorted(n for n in TEX_USED if n.startswith("v4c_"))
    tex_counts = {"base": len(used_base), "v4c": len(used_conn)}
    assert used_conn and used_base

    # 2) 视图清单 hash（写进页面；重复运行逐字节一致由外部复核）
    n_views = 4 * len(SCENES)
    on_disk = sorted(fn for fn in os.listdir(VIEWDIR) if fn.endswith(".png"))
    assert len(on_disk) == n_views, (len(on_disk), n_views)
    vh = hashlib.sha256()
    for fn in on_disk:
        with open(os.path.join(VIEWDIR, fn), "rb") as f:
            vh.update(fn.encode("utf-8") + b"\0" + f.read())
    idem_note = ("生成器确定性构建（场景 / 规则顺序固定、渲染无随机量），重复运行只覆盖同内容文件；"
                 "%d 张 <code>_views/*.png</code> 的清单 sha256 = <code>%s</code>。"
                 % (n_views, vh.hexdigest()))

    # 3) 场景几何 / 规则表 hash（防止预览与分组表脱节）
    sh = hashlib.sha256()
    for s in SCENES:
        sh.update(("%s|%s|%s|%s\n" % (s["key"], s["dims"], sorted(s["scene"].items()),
                                      s["blocks"])).encode("utf-8"))
    for bid in CONN_IDS:
        sh.update(("%s|%s|%s\n" % (bid, FAMILY_KEY[bid], C_KEY[bid])).encode("utf-8"))
    for g, ms in FAMILY_GROUPS:
        sh.update(("F|%s|%s\n" % (g, ms)).encode("utf-8"))
    for g, ms, _d in C_GROUPS:
        sh.update(("C|%s|%s\n" % (g, ms)).encode("utf-8"))
    scenes_hash_note = ("场景几何 + A/C 分组表 sha256 = <code>%s</code>。" % sh.hexdigest())

    # 4) HTML
    html = build_html(results, tex_counts, idem_note, scenes_hash_note)
    html_path = os.path.join(OUT, "index.html")
    with open(html_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    # 5) 汇总 + manifest
    print("-" * 78)
    print("scenes: %d (%d main + %d extra) × 4 rules = %d views"
          % (len(SCENES), sum(1 for s in SCENES if s["group"] == "main"),
             sum(1 for s in SCENES if s["group"] == "extra"), n_views))
    print("tex   : base used %d (checked 234) · v4c used %d (checked 2208)"
          % (tex_counts["base"], tex_counts["v4c"]))
    print("index : %s (%d chars)" % (html_path, len(html)))
    h = hashlib.sha256()
    for fn in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, fn)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                h.update(fn.encode("utf-8") + b"\0" + f.read())
    for fn in on_disk:
        with open(os.path.join(VIEWDIR, fn), "rb") as f:
            h.update(fn.encode("utf-8") + b"\0" + f.read())
    print("out   : %s" % OUT)
    print("manifest sha256:", h.hexdigest())


def _eq_groups(names, arrs):
    groups, used = [], set()
    for n in names:
        if n in used:
            continue
        g = [n]
        used.add(n)
        for m in names:
            if m in used:
                continue
            if np.array_equal(arrs[n], arrs[m]):
                g.append(m)
                used.add(m)
        groups.append(g)
    return groups


if __name__ == "__main__":
    main()
