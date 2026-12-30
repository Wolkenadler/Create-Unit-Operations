#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_model_solid.py -- 判据：**同一个模型的 element 之间 不许「真穿模」/「同向共面」**。

它拦的是什么真事故（2026-10-04 实机「气体阀门外观像叠了好几层」）
------------------------------------------------------------------
实机那一版 `gas_valve.json`（8 element）里：
  * `lever.hub.up × lever.up` **同在 Y=16.00、重叠 7.28 px²**；`lever.hub.down × lever.down`
    **同在 Y=15.40、重叠 7.28 px²** ⇒ **同向共面 ⇒ z-fighting**（用户肉眼看到的就是这个"叠层"）；
  * 四个**尺寸/贴图都不同**的实心盒直接摞，台阶在暗环境里读作「黑带」。
判据要能**在离线**把这两类东西逮住。

🔴 量纲（统一口径，别再混着报）
------------------------------------------------------------------
  * **穿模**：报 **`三轴最小重叠`（px）** —— 两盒在 X/Y/Z 三个轴上重叠长度的**最小值**；
    同时给出「交集体积 / 较小小件的体积」这个**占比**（无单位）。
    > 反例：`体积相交 6.000 px` 那种写法把 px³ 写成 px，量纲是错的，已废弃。
  * **同向共面**：报 **`重叠面积`（px²）** —— 两张面矩形在平面内的相交面积。

🔴 容差：**只抓真错，不抓「故意嵌入」**（2026-10-04 用户裁定「加容差，只抓真错」）
------------------------------------------------------------------
「小件嵌大件」（螺栓整个埋进法兰、箍带整个套在筒身上）是**故意**的建模手法，不是缺陷。
判据的区分办法（**不看面积大小**——那是"一刀切"，会**放过真的小面积 z-fighting**，
本工程刚在阀门上栽过：7.28 px² 的两处共面**就是**用户看到的"叠层"）：

  * **穿模**：当且仅当「**交集体积 ÷ 较小那个 element 的体积 ≥ 0.90**」时，判为
    **合法嵌入**（不报）。否则才报 `穿模`。
    ⇒ 螺栓（100% 落在法兰里）不报；两个大件互相咬进去（占比远小于 0.9）必报。
  * **同向共面（z-fighting）**：**没有面积容差** —— 只要**严格共面** + **法线同向** +
    面积相交 > 1e-6 px² **就报**。理由见上：小面积共面正是本次实机事故的形态。

🔴 沿革（口径变了要留痕，免得下一人以为判据被放水）
------------------------------------------------------------------
  * 2026-10-04 初版：穿模**无容差** ⇒ 全树 **82/93 个文件报红、7011 条**，其中
    **6713 条是「小件嵌大件」的噪音**（螺栓/箍带），真信号被淹没。数字记此备查。
  * 2026-10-04 加容差（本次）：只在「**较小件体积被吃掉 ≥ 0.90**」时放行 ⇒ 噪音消失，
    覆盖面**没有**缩小（z-fighting 判据**一个字节没放宽**）。
  * 同次：带 `rotation` 的 element 由「报错」改为「**跳过 + 记一行 note**」
    （旋转是合法建模手法，本判据按 AABB 判不了它，但那不是缺陷）。
  * 2026-12-28 全树治红：**「没有任何 element」不再一刀切判红**——无 elements 时先判
    几何来源：
      - 父链可提供几何（标准方块父模型如 `minecraft:block/cube_all` /
        `orientable_with_bottom` / `cube_column` …，或本工程 `unit_operations:block/*`
        父链自身有 elements / 继续可解析）⇒ **`[SKIP]` + note，不算红**（几何在父模型里，
        本文件只是换贴图/朝向的壳）；
      - **流体占位模型**（无 parent、无 loader、textures 只有 `particle` 且指向
        `*_still`）⇒ **`[SKIP]` + note，不算红**（几何由流体渲染器画，模型本来就该是空壳）；
      - 其余（无 elements 且 `parent: block/block` 这种不带几何的父 / 或无父又无几何 /
        无父又不像流体占位）⇒ **仍判红「没有任何 element」**。
    ⚠️ 这只是「几何来源」一条的判据口径修正：**穿模容差 CONTAIN_FRAC=0.90 与
    同向共面零容差一个字节没动**。当时全树 571 个红已按根因治到 0（v5 盒表精确拆分、
    gas_pump/gas_chamber/光刻件/旧机床模型等），这里不是把红洗绿。

用法
    python 工具/check_model_solid.py                 # 扫默认靶（gas_valve*）
    python 工具/check_model_solid.py --all           # 扫 models/block 全树
    python 工具/check_model_solid.py --notes         # 连「跳过/无 element」的 note 也打印
    python 工具/check_model_solid.py 路径1 路径2 ... # 扫指定文件
    python 工具/check_model_solid.py --selftest      # 🔴 合成样本自证（见下）
退出码：0 = 全绿（含 SKIP 的无 element 父模型/流体占位）；1 = 有违规；2 = 脚本自身错
       （**没有任何文件被扫到也走 2**，防止"射程外假绿"—— 无参数静默 exit 0 是本工程明令禁止的坑）。

`--selftest` 样本（**两个方向都自证**）
    ① 螺栓嵌法兰（小件 100% 落在大件里）        ⇒ **不报**（期望 0 违规）
    ② 真 z-fighting：`lever.hub` / `lever`，同在 Y=16.00、重叠 **7.28 px²**
       （**就是实机事故那两个数**）              ⇒ **必须报**
    ③ 真穿模：两个大件咬进去（占比 0.125）        ⇒ **必须报**
    ④ 无 elements 且 `parent: block/block`（父模型不提供几何）⇒ **必须报**
    ⑤ 无 elements 但 parent=`minecraft:block/cube_all`（父模型提供几何）⇒ **不报**
    ⑥ 无 elements 的流体占位（无 parent，仅 `particle: *_still`）⇒ **不报**
    ⑦ 无 elements 且无 parent、非流体占位（空壳）⇒ **必须报**
"""

import glob
import json
import os
import sys

try:                                     # Windows 控制台默认 GBK，中文+符号会炸
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                        # noqa: BLE001
    pass

EPS = 1e-6

#: 穿模容差：交集体积 ÷ 较小小件体积 ≥ 此值 ⇒ 视为「故意嵌入」，不报。
CONTAIN_FRAC = 0.90

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELS = os.path.join(ROOT, "src", "main", "resources", "assets",
                      "unit_operations", "models", "block")
DEFAULT_GLOB = "gas_valve*.json"

FACE_PLANE = {
    "west":  (0, -1, "lo"), "east":  (0, +1, "hi"),
    "down":  (1, -1, "lo"), "up":    (1, +1, "hi"),
    "north": (2, -1, "lo"), "south": (2, +1, "hi"),
}


def aabb(e):
    f, t = e["from"], e["to"]
    return ([min(f[i], t[i]) for i in range(3)],
            [max(f[i], t[i]) for i in range(3)])


def box_volume(b):
    return max(0.0, b[1][0] - b[0][0]) * max(0.0, b[1][1] - b[0][1]) \
        * max(0.0, b[1][2] - b[0][2])


def overlap_len(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)


def inter_min_px(a, b):
    """三轴最小重叠（px）—— 穿模的报法。"""
    return min(overlap_len(a[0][i], a[1][i], b[0][i], b[1][i]) for i in range(3))


def inter_volume(a, b):
    """交集体积（px^3）。"""
    ov = [overlap_len(a[0][i], a[1][i], b[0][i], b[1][i]) for i in range(3)]
    if any(v <= EPS for v in ov):
        return 0.0
    return ov[0] * ov[1] * ov[2]


def face_rect(lo, hi, axis):
    other = [i for i in range(3) if i != axis]
    return tuple((lo[i], hi[i]) for i in other)


def rect_area_overlap(r1, r2):
    d0 = overlap_len(r1[0][0], r1[0][1], r2[0][0], r2[0][1])
    d1 = overlap_len(r1[1][0], r1[1][1], r2[1][0], r2[1][1])
    if d0 <= EPS or d1 <= EPS:
        return 0.0
    return d0 * d1


def analyze(els):
    """→ (violations, notes)。els = MC 模型 elements 列表。"""
    bad, notes, boxes = [], [], []
    for i, e in enumerate(els):
        if e.get("rotation"):
            notes.append("element %d (%s) 带 rotation —— 按 AABB 判不了，已跳过该件"
                         % (i, e.get("name")))
            boxes.append(None)
            continue
        boxes.append(aabb(e))
        n = len(e.get("faces") or {})
        if n < 1 or n > 6:
            bad.append("element %d (%s) 有 %d 个面（原版要求 1..6）" % (i, e.get("name"), n))

    n = len(els)
    for i in range(n):
        if boxes[i] is None:
            continue
        for j in range(i + 1, n):
            if boxes[j] is None:
                continue
            iv = inter_volume(boxes[i], boxes[j])
            if iv <= EPS:
                continue
            small = min(box_volume(boxes[i]), box_volume(boxes[j]))
            frac = iv / small if small > EPS else 1.0
            if frac >= CONTAIN_FRAC:
                continue                      # 合法嵌入（小件埋在大件里）
            bad.append("穿模：%s × %s 三轴最小重叠 %.3f px（交集占小件 %.1f%%）"
                       % (els[i].get("name"), els[j].get("name"),
                          inter_min_px(boxes[i], boxes[j]), frac * 100.0))

    # 同向共面（z-fighting）：无面积容差
    for i in range(n):
        if boxes[i] is None:
            continue
        for j in range(i + 1, n):
            if boxes[j] is None:
                continue
            li, hi = boxes[i]
            lj, hj = boxes[j]
            for fi in (els[i].get("faces") or {}):
                if fi not in FACE_PLANE:
                    continue
                ax, sgn, which = FACE_PLANE[fi]
                pi = hi[ax] if which == "hi" else li[ax]
                ri = face_rect(li, hi, ax)
                for fj in (els[j].get("faces") or {}):
                    if fj not in FACE_PLANE:
                        continue
                    axj, sgnj, whichj = FACE_PLANE[fj]
                    if axj != ax or sgnj != sgn:
                        continue
                    pj = hj[ax] if whichj == "hi" else lj[ax]
                    if abs(pi - pj) > EPS:
                        continue
                    a = rect_area_overlap(ri, face_rect(lj, hj, axj))
                    if a > EPS:
                        bad.append("同向共面 z-fighting：%s.%s × %s.%s 同在 %s=%.2f 上、"
                                   "重叠面积 %.2f px^2"
                                   % (els[i].get("name"), fi, els[j].get("name"), fj,
                                      "XYZ"[ax], pi, a))
    return bad, notes


#: 提供完整方块几何的原版父模型（去掉 `minecraft:` 前缀后的 path）。
#: 注意：**`block/block` 不在此列** —— 它是空基底（没有几何），无 element 时仍判红。
STANDARD_GEOMETRY_PARENTS = frozenset({
    "block/cube", "block/cube_all", "block/cube_mirrored", "block/cube_mirrored_all",
    "block/cube_column", "block/cube_column_horizontal",
    "block/cube_bottom_top", "block/cube_top", "block/cube_directional",
    "block/orientable", "block/orientable_with_bottom", "block/orientable_vertical",
    "block/cross", "block/tint_cross", "block/leaves", "block/crop",
    "block/carpet", "block/slab", "block/slab_top", "block/stairs", "block/outer_stairs",
    "block/inner_stairs", "block/trapdoor", "block/trapdoor_open", "block/trapdoor_top",
    "block/trapdoor_bottom", "block/door", "block/door_top", "block/door_top_rh",
    "block/door_bottom", "block/door_bottom_rh", "block/fence_post", "block/fence_side",
    "block/fence_inventory", "block/wall_post", "block/wall_side", "block/wall_side_tall",
    "block/wall_inventory", "block/pane", "block/pane_post", "block/pane_side",
    "block/pane_noside", "block/pane_side_alt", "block/pane_noside_alt",
    "block/rail", "block/rail_flat", "block/rail_curved", "block/rail_raised_ne",
    "block/rail_raised_sw", "block/template_rail_raised_ne",
    "block/template_rail_raised_sw", "block/template_rail_flat",
    "block/template_rail_curved", "block/button", "block/button_pressed",
    "block/button_inventory", "block/lever", "block/pressure_plate_up",
    "block/pressure_plate_down", "block/torch", "block/redstone_torch",
    "block/cross_emissive",
})


def _parent_has_geometry(parent, depth=0):
    """父链能否解析出几何：原版标准几何父模型，或本工程 models/block/* 父链有 elements。"""
    if not parent or depth > 8:
        return False
    ns, sep, path = parent.partition(":")
    if not sep:
        ns, path = "minecraft", parent
    if ns in ("minecraft", ""):
        return path in STANDARD_GEOMETRY_PARENTS
    if ns == "unit_operations" and path.startswith("block/"):
        f = os.path.join(MODELS, path[len("block/"):] + ".json")
        if not os.path.isfile(f):
            return False
        try:
            with open(f, encoding="utf-8") as fh:
                pm = json.load(fh)
        except Exception:                                  # noqa: BLE001
            return False
        if pm.get("elements"):
            return True
        return _parent_has_geometry(pm.get("parent"), depth + 1)
    return False


def _is_fluid_placeholder(model):
    """流体占位空壳：无 parent / loader，textures 只有 particle 且指向 *_still。"""
    if model.get("parent") or model.get("loader"):
        return False
    tex = model.get("textures") or {}
    if set(tex.keys()) != {"particle"}:
        return False
    v = tex.get("particle")
    return isinstance(v, str) and v.endswith("_still")


def check_model_dict(model):
    """判一个已解析的模型 dict → (bad, notes)。无 element 时按几何来源分流（见文件头沿革）。"""
    els = model.get("elements") or []
    if not els:
        parent = model.get("parent")
        if parent and _parent_has_geometry(parent):
            return [], ["无 element：几何由父模型 %s 提供 —— 跳过本文件逐盒检查" % parent]
        if _is_fluid_placeholder(model):
            return [], ["无 element：流体占位模型（仅 particle: *_still，几何由流体渲染器提供）—— 跳过"]
        if parent:
            return ["没有任何 element，且父模型 %s 不提供几何" % parent], []
        return ["没有任何 element（无父模型提供几何，也不是流体占位模型）"], []
    return analyze(els)


def check_model(path):
    with open(path, encoding="utf-8") as fh:
        model = json.load(fh)
    return check_model_dict(model)


# ---------------------------------------------------------------- 自证样本
def _el(name, frm, to, faces=("north", "east", "south", "west", "up", "down")):
    return {"name": name, "from": list(frm), "to": list(to),
            "faces": {f: {"uv": [0, 0, 1, 1], "texture": "#0"} for f in faces}}


def selftest():
    cases = []

    # ① 螺栓嵌法兰（小件 100% 在大件里）⇒ 期望【不报】
    flange = _el("flange", (0, 0, 0), (16, 16, 16))
    bolt = _el("bolt", (1, 1, 1), (2, 2, 2))
    bad, _ = analyze([flange, bolt])
    cases.append(("① 故意嵌入（螺栓嵌法兰）⇒ 期望不报", bad, 0))

    # ② 真 z-fighting（实机事故的真实数字：同在 Y=16.00 与 Y=15.40、各 7.28 px^2）⇒ 期望【报 2 条】
    hub = _el("lever.hub", (6.6, 15.4, 6.6), (9.4, 16.0, 9.4))
    lever = _el("lever", (2.5, 15.4, 6.7), (13.5, 16.0, 9.3))
    bad, _ = analyze([hub, lever])
    cases.append(("② 真 z-fighting（7.28 px^2 那两处）⇒ 期望报", bad, 2))

    # ③ 真穿模（两个大件咬进去，交集占小件 12.5%）⇒ 期望【报】
    big_a = _el("big.a", (0, 0, 0), (10, 10, 10))
    big_b = _el("big.b", (5, 5, 5), (15, 15, 15))
    bad, _ = analyze([big_a, big_b])
    cases.append(("③ 真穿模（两个大件互相咬进）⇒ 期望报", bad, 1))

    # ④~⑦ 无 elements 分流（2026-12-28 口径）：父模型能提供几何 / 流体占位不报，
    #     无几何的父（block/block）或空壳仍报。
    bad, _ = check_model_dict({"parent": "block/block"})
    cases.append(("④ 无 element 且 parent=block/block（无几何）⇒ 期望报", bad, 1))
    bad, notes = check_model_dict({"parent": "minecraft:block/cube_all",
                                   "textures": {"all": "x"}})
    cases.append(("⑤ 无 element 但 parent=minecraft:block/cube_all（父提供几何）⇒ 期望不报（有 note）",
                  bad + ([None] if not notes else []), 0))
    bad, notes = check_model_dict({"textures": {"particle": "unit_operations:block/x_still"}})
    cases.append(("⑥ 无 element 的流体占位（无 parent、仅 particle:*_still）⇒ 期望不报（有 note）",
                  bad + ([None] if not notes else []), 0))
    bad, _ = check_model_dict({"textures": {"all": "unit_operations:block/x"}})
    cases.append(("⑦ 无 element、无 parent、非流体占位（空壳）⇒ 期望报", bad, 1))

    failed = 0
    for title, bad, want in cases:
        ok = (len(bad) == want)
        print("%s %s  （报 %d 条，期望 %d）" % ("[ OK ]" if ok else "[FAIL]", title,
                                              len(bad), want))
        for b in bad:
            if b is not None:
                print("        %s" % b)
        if not ok:
            failed += 1
    if failed:
        print("[FAIL] 自证 %d/%d 条不符 —— 判据的容差口径有问题" % (failed, len(cases)))
        return 1
    print("[PASS] 自证 %d/%d：故意嵌入不报、真 z-fighting 报、真穿模报、无 element 父几何/流体占位放行、"
          "无几何父仍红" % (len(cases), len(cases)))
    return 0


def main():
    if "--selftest" in sys.argv:
        return selftest()

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quiet = "--quiet" in sys.argv
    show_notes = "--notes" in sys.argv
    if args:
        files = args
    elif "--all" in sys.argv:
        files = sorted(glob.glob(os.path.join(MODELS, "*.json")))
    else:
        files = sorted(glob.glob(os.path.join(MODELS, DEFAULT_GLOB)))

    if not files:
        print("[ERROR] 一个模型都没扫到（靶=%s）—— 拒绝静默通过。"
              % (args or DEFAULT_GLOB))
        return 2

    total_bad = 0
    total_lines = 0
    notes_all = []
    for path in files:
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        try:
            bad, notes = check_model(path)
        except Exception as exc:                       # noqa: BLE001
            print("[ERROR] %s：%s" % (rel, exc))
            return 2
        if notes:
            notes_all.append((rel, notes))
        skipped = (not bad) and any(n.startswith("无 element") for n in notes)
        if bad:
            total_bad += 1
            total_lines += len(bad)
            print("[FAIL] %s" % rel)
            for b in bad:
                print("    - %s" % b)
        elif not quiet:
            print("%s %s%s" % ("[SKIP]" if skipped else "[ OK ]", rel,
                               ("  （%s）" % notes[0]) if (skipped and notes) else ""))

    if show_notes:
        for rel, notes in notes_all:
            print("[note] %s：" % rel)
            for n in notes:
                print("        %s" % n)

    if total_bad:
        print("[FAIL] %d/%d 个模型有真穿模/同向共面（共 %d 条）"
              % (total_bad, len(files), total_lines))
        return 1
    print("[PASS] %d 个模型：无真穿模、无同向共面、element 面数合法" % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
