#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_gas_pipe_zfight.py —— 气体管道「全状态共面对面数」门禁（可注入即红）
==============================================================================

用户报障 #3「管道的**贴图重合**问题」+ #4「这个管道我指的是**直接和机械动力
一样**糊起来就行」。
两者是同一个病：**同一平面上有两张同向的面在争像素**（z-fighting，近看整片
"皮在闪"）。"糊起来" = 把这个数做到 **0**。

判据口径
--------
1. 读 `blockstates/gas_pipe.json`（multipart），按**原版 selector 规则**求值：
   `when` 缺省 = 恒真；多个键 = AND；键值必须等于该 state 的取值。
2. 枚举 gas_pipe 的**全部 71 个可达渲染状态**：64 个连接状态（六个 boolean 的
   所有组合）+ 6 个单开口 cap_dir 状态 + 2026-12-29 新增的孤立直管 X 朝向
   （六向全 false 且 iso_x=true，blockstate 用 "y": 90 旋转同一孤立模型）。
   compose 按原版语义应用 apply 的 y 旋转（90° 绕方块中心，面名同步旋转）。
3. 每个状态把命中的模型**全部 element 合起来**（core ∪ 各已连接臂 ∪ 各裸轴
   cap），**不分模型**两两比：
       同平面（同轴、坐标相等 ±1e-6）
     ∧ 同向法线（face 的轴与朝向都相同）
     ∧ 投影重叠面积 > 0
   ⇒ 计 1 对。**目标：每个状态 0 对。**
4. 跨格接缝：对每个状态的每个已连接方向，把**同一个状态**的合成结果沿该方向
   平移 ±16 再比一次（A 块 element × B 块 element）。真实的两节相邻管道就是
   这个样子 —— 任何一对 = 接缝处闪面。

为什么口径是"同向"而不是"同面"
------------------------------
反向法线的两张面贴在同一个平面上是**接缝内部的背靠背**（关节里，永远看不见），
不是 z-fighting。原版也是这么区分的（只有同向面才会抢同一个像素）。

fail-closed
-----------
blockstate 不合法 / 引用了不存在的模型 / 读不到模型目录 ⇒ **exit 2**（不许静默通过）。

用法
----
    python 工具/check_gas_pipe_zfight.py                # 扫 src，有共面即 exit 1
    python 工具/check_gas_pipe_zfight.py --root <assets/unit_operations>
    python 工具/check_gas_pipe_zfight.py --selftest     # 注入自证（内存内，不落盘）
退出码：0 = 全 71 个状态 0 对；1 = 有共面；2 = 脚本自身错（fail-closed）。
"""

import argparse
import copy
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                   # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NS = "unit_operations"
DEF_ROOT = os.path.join(ROOT, "src", "main", "resources", "assets", NS)
BEFORE = os.path.join(HERE, "_staging", "pipe_bore", "before_v2")

DIRS = ("up", "down", "north", "south", "east", "west")
OPPOSITE = {"up": "down", "down": "up", "north": "south", "south": "north",
            "east": "west", "west": "east"}
# face -> (axis index, sign along that axis, "lo"/"hi" end of the element bbox)
FACE = {"west": (0, -1, "lo"), "east": (0, 1, "hi"), "down": (1, -1, "lo"),
        "up": (1, 1, "hi"), "north": (2, -1, "lo"), "south": (2, 1, "hi")}
EPS = 1e-6


# ------------------------------------------------------------------ loading
def load_bs(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def model_name_of(entry):
    """从一条 multipart selector 里取出被引用的模型路径（相对 models/block）。

    2026-12-28 换皮 Create fluid_pipe 结构后，hub 模型在 models/block/gas_pipe/
    子目录里（gas_pipe/l_x 等），不能再只取 basename —— 保留 block/ 之后的整段
    相对路径，arm/rim/core/casing 等仍落在 models/block 根。"""
    if not isinstance(entry, dict):
        raise ValueError("multipart entry 不是对象：%r" % (entry,))
    ap = entry.get("apply")
    if not isinstance(ap, dict) or "model" not in ap:
        raise ValueError("selector 缺 apply.model：%r" % (entry,))
    ref = ap["model"]
    if ":" not in ref:
        raise ValueError("模型引用没有命名空间：%r" % ref)
    path = ref.split(":", 1)[1]
    if path.startswith("block/"):
        path = path[len("block/"):]
    return path + ".json"


def load_models(models_dir, bs):
    """把 blockstate 引用到的每个模型都读进来（缺一个 ⇒ 抛错）。"""
    out = {}
    for entry in bs["multipart"]:
        if not isinstance(entry, dict):
            raise ValueError("multipart entry 不是对象：%r" % (entry,))
        if "when" not in entry and "apply" not in entry:
            raise ValueError("entry 既无 when 也无 apply：%r" % (entry,))
        when = entry.get("when")
        if when is not None and not isinstance(when, dict):
            raise ValueError("when 不是对象：%r" % (when,))
        name = model_name_of(entry)
        if name not in out:
            p = os.path.join(models_dir, name)
            if not os.path.isfile(p):
                raise FileNotFoundError("blockstate 引用了不存在的模型：%s" % p)
            with open(p, encoding="utf-8") as fh:
                out[name] = json.load(fh).get("elements") or []
    return out


def _state_value(state, key):
    """Selector defaults: bool false, cap_dir none, cap_<d> derived from
    GasPipeBlock.withCaps: true iff AT LEAST ONE direction is open, direction d
    is bare, and cap_dir != d. (2026-12-28: zero-connection state keeps all six
    caps false and renders the isolated straight-pipe selector instead.)"""
    if key in state:
        return state[key]
    if key == "cap_dir":
        return "none"
    if key.startswith("cap_"):
        d = key[4:]
        any_open = any(state.get(x, "false") == "true" for x in DIRS)
        return ("true" if any_open and state.get(d, "false") == "false"
                and state.get("cap_dir", "none") != d else "false")
    return "false"


def matches(when, state):
    if not isinstance(when, dict) or not when:
        return True
    return all(_state_value(state, k) == v for k, v in when.items())


#: y=90 (Rotation.CLOCKWISE_90) maps old face -> new face.
_Y90_FACE = {"north": "east", "east": "south", "south": "west",
             "west": "north", "up": "up", "down": "down"}


def _rot_y90(els):
    """Rotate element boxes/face names by blockstate "y": 90 around [8,8,8].

    Every referenced model's own element "rotation" is angle 0, so only the
    bounding box and the face normal labels need transforming:
    (x, z) -> (16 - z, x)  (NORTH -> EAST -> SOUTH -> WEST -> NORTH)."""
    out = []
    for e in els:
        d = dict(e)
        f, t = e["from"], e["to"]
        x0, x1 = sorted((f[0], t[0]))
        y0, y1 = sorted((f[1], t[1]))
        z0, z1 = sorted((f[2], t[2]))
        d["from"] = [16.0 - z1, y0, x0]
        d["to"] = [16.0 - z0, y1, x1]
        d["faces"] = {_Y90_FACE.get(k, k): v
                      for k, v in (e.get("faces") or {}).items()}
        out.append(d)
    return out


#: x=90 (Rotation.CLOCKWISE_90 around X, MC BlockModelRotation.by(90, y))
#: maps old face -> new face: (x, y, z) -> (x, z, -y).
_X90_FACE = {"south": "up", "up": "north", "north": "down",
             "down": "south", "east": "east", "west": "west"}


def _rot_x90(els):
    """Rotate element boxes/face names by blockstate "x": 90 around [8,8,8].

    (y, z) -> (z, 16 - y); only used on axis-aligned models (rotated hood
    elements are stripped before compose), same contract as _rot_y90."""
    out = []
    for e in els:
        d = dict(e)
        f, t = e["from"], e["to"]
        x0, x1 = sorted((f[0], t[0]))
        y0, y1 = sorted((f[1], t[1]))
        z0, z1 = sorted((f[2], t[2]))
        d["from"] = [x0, z0, 16.0 - y1]
        d["to"] = [x1, z1, 16.0 - y0]
        d["faces"] = {_X90_FACE.get(k, k): v
                      for k, v in (e.get("faces") or {}).items()}
        out.append(d)
    return out


def _apply_rotation(els, apply_obj):
    """Apply blockstate apply "x"/"y" rotations (multiples of 90).

    Vanilla BlockModelRotation.by(x, y) = Ry(-y) * Rx(-x): x first, then y.
    (2026-12-30: gas_smart_pipe hub parks its 45-degree hood with x=90/180.)"""
    x = int(apply_obj.get("x", 0) or 0)
    y = int(apply_obj.get("y", 0) or 0)
    if x % 90 != 0:
        raise ValueError("zfight compose: apply x=%r is not a 90° step" % (x,))
    if y % 90 != 0:
        raise ValueError("zfight compose: apply y=%r is not a 90° step"
                         % (y,))
    for _ in range((x // 90) % 4):
        els = _rot_x90(els)
    for _ in range((y // 90) % 4):
        els = _rot_y90(els)
    return els


def compose(models, bs, state):
    """按原版 multipart 语义合成一个 state 的整格 element 列表。"""
    els = []
    for entry in bs["multipart"]:
        if not matches(entry.get("when"), state):
            continue
        name = model_name_of(entry)
        apply_obj = entry["apply"]
        for e in _apply_rotation(models[name], apply_obj):
            d = dict(e)
            d["_model"] = name
            els.append(d)
    return els


def all_states():
    import itertools
    for combo in itertools.product(("false", "true"), repeat=6):
        st = dict(zip(DIRS, combo))
        yield st
        trues = [d for d in DIRS if st[d] == "true"]
        # 2026-12-29：零连接时还有孤立直管 X 朝向（iso_x=true, apply y=90）。
        if not trues:
            s2 = dict(st)
            s2["iso_x"] = "true"
            yield s2
        # 2026-11-26：真正的单开口状态还带 cap_dir（死端方向）；
        # 旧表只枚举 6 个布尔，mouth 选择器永远不命中。
        if len(trues) == 1:
            s2 = dict(st)
            s2["cap_dir"] = OPPOSITE[trues[0]]
            yield s2


def smart_all_states():
    """gas_smart_pipe 的可达渲染状态：64 连接组合 × iso_x 两值（hub 恒按 iso_x 转），
    单连接再加 cap_dir 状态。2026-12-29 六臂建模。"""
    import itertools
    for combo in itertools.product(("false", "true"), repeat=6):
        for iso in ("false", "true"):
            st = dict(zip(DIRS, combo))
            st["iso_x"] = iso
            yield st
            trues = [d for d in DIRS if st[d] == "true"]
            if len(trues) == 1:
                s2 = dict(st)
                s2["cap_dir"] = OPPOSITE[trues[0]]
                yield s2


def strip_rotated_elements(models):
    """共面判据只做轴对齐 AABB：自带非 0/90° 旋转的装饰片（智能外壳两片 45°
    表头盖）整元素跳过（与 check_gas_smart_pipe_filter/check_model_solid 同判）；
    angle=0 的导出旋转字段不算旋转。"""
    out = {}
    for name, els in models.items():
        keep = []
        for e in els:
            ang = (e.get("rotation") or {}).get("angle", 0) or 0
            if ang % 360 != 0:
                continue
            keep.append(e)
        out[name] = keep
    return out


def shift(els, axis, dist):
    out = []
    for e in els:
        d = dict(e)
        d["from"] = list(e["from"])
        d["to"] = list(e["to"])
        d["from"][axis] += dist
        d["to"][axis] += dist
        out.append(d)
    return out


# ------------------------------------------------------------ pair counting
def aabb(e):
    f, t = e["from"], e["to"]
    return ([min(f[i], t[i]) for i in range(3)],
            [max(f[i], t[i]) for i in range(3)])


def _ov(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)


def rect_area(r1, r2):
    d0 = _ov(r1[0][0], r1[0][1], r2[0][0], r2[0][1])
    d1 = _ov(r1[1][0], r1[1][1], r2[1][0], r2[1][1])
    return d0 * d1 if d0 > EPS and d1 > EPS else 0.0


def face_rect(lo, hi, ax):
    o = [i for i in range(3) if i != ax]
    return tuple((lo[i], hi[i]) for i in o)


def pairs_between(A, B):
    """同平面 + 同法线 + 重叠面积 > 0 的面对数（A 的每个 element × B 的每个）。"""
    n, out = 0, []
    for ei in A:
        la, ha = aabb(ei)
        for ej in B:
            lb, hb = aabb(ej)
            for fa in (ei.get("faces") or {}):
                if fa not in FACE:
                    continue
                ax, sg, wh = FACE[fa]
                pa = ha[ax] if wh == "hi" else la[ax]
                ra = face_rect(la, ha, ax)
                for fb in (ej.get("faces") or {}):
                    if fb not in FACE:
                        continue
                    axb, sgb, whb = FACE[fb]
                    if axb != ax or sgb != sg:
                        continue
                    pb = hb[ax] if whb == "hi" else lb[ax]
                    if abs(pa - pb) > EPS:
                        continue
                    a = rect_area(ra, face_rect(lb, hb, axb))
                    if a > EPS:
                        n += 1
                        out.append("%s[%s].%s x %s[%s].%s @%s=%.2f area=%.2f"
                                   % (ei.get("name"), ei.get("_model", "?"), fa,
                                      ej.get("name"), ej.get("_model", "?"), fb,
                                      "XYZ"[ax], pa, a))
    return n, out


def count_coplanar(els):
    """合成后**不分模型**两两比：同平面 + 同法线 + 重叠面积 > 0 的面对数。"""
    n, out = 0, []
    for i in range(len(els)):
        c, d = pairs_between([els[i]], els[i + 1:])
        n += c
        out += d
    return n, out


def scan_states(models, bs, states):
    res = []
    for st in states:
        n, det = count_coplanar(compose(models, bs, st))
        res.append((st, n, det))
    return res


def scan_junctions(models, bs, states):
    """每个状态的每个已连接方向：把同状态的下一格摆上去，数**跨格**共面对数。"""
    res = []
    for st in states:
        a = compose(models, bs, st)
        for d in DIRS:
            if st.get(d) != "true":
                continue
            axis, sign = _AXIS_SIGN[d]
            b = shift(compose(models, bs, st), axis, sign * 16.0)
            n, det = pairs_between(a, b)
            res.append((st, d, n, det))
    return res


_AXIS_SIGN = {"up": (1, 1), "down": (1, -1), "north": (2, -1), "south": (2, 1),
              "east": (0, 1), "west": (0, -1)}

NAMED = [
    ("直管 Z (N+S)", {"north": "true", "south": "true"}),
    ("直管 X (E+W)", {"east": "true", "west": "true"}),
    ("直管 Y (U+D)", {"up": "true", "down": "true"}),
    ("单开口 N", {"north": "true"}),
    ("弯头 N+E", {"north": "true", "east": "true"}),
    ("三通 W+E+U", {"west": "true", "east": "true", "up": "true"}),
    ("十字 六向", {d: "true" for d in DIRS}),
]


# ---------------------------------------------------------------- injecting
# 注入 ①：旧版 wall_x 的板条（y 4..5、x 4..12、z 4..12）—— 正是当年和 wall_z
#         在角柱上重叠、实机闪面 36.00 px² 的那一块。
INJ_WALL_PLANK = {"name": "inject.wall_x.down", "from": [4.0, 4.0, 4.0],
                  "to": [12.0, 5.0, 12.0],
                  "faces": {"down": {"uv": [1.0, 5.0, 3.0, 5.25], "texture": "#0"}}}
# 注入 ②：一块**共面但不重叠**的板（x 0..1，落在 y=4 平面上）—— 判据必须**不**红，
#         用来证明判的是"重叠面积 > 0"而不是"只要共面就算"。
INJ_NO_OVERLAP = {"name": "inject.no_overlap.down", "from": [0.0, 4.0, 4.0],
                  "to": [1.0, 5.0, 12.0],
                  "faces": {"down": {"uv": [1.0, 5.0, 3.0, 5.25], "texture": "#0"}}}


def selftest(models, bs):
    """内存内注入（不落盘）。先绿 → 注入旧 wall 板条必须红 → 撤掉必须绿；
    再注入一块"共面但不重叠"的板，必须仍绿（证判据卡的是重叠面积）。"""
    st = {"north": "true", "east": "true"}          # 弯头：当年 38 对的形态
    base = compose(models, bs, st)
    n0, _ = count_coplanar(base)
    nb, _ = count_coplanar(base + [INJ_WALL_PLANK])
    n2, det2 = count_coplanar(base + [INJ_NO_OVERLAP])
    n3, _ = count_coplanar(base)
    print("  弯头 N+E 不动任何东西          ：%d 对（期望 0）" % n0)
    print("  注入旧 wall_x 板条（y4..5/x4..12/z4..12）：%d 对（期望 > 0）" % nb)
    print("  换成共面但不重叠的板（x0..1）  ：%d 对（期望 0）%s"
          % (n2, "" if n2 == 0 else "  首对：%s" % det2[0]))
    print("  撤掉注入还原                   ：%d 对（期望 0）" % n3)
    ok = (n0 == 0 and nb > 0 and n2 == 0 and n3 == 0)
    print("%s 注入自证：绿 -> 红 -> 绿（且共面不重叠仍绿）"
          % ("[PASS]" if ok else "[FAIL]"))
    return 0 if ok else 1


# ------------------------------------------------------------------- main
def main(argv):
    ap = argparse.ArgumentParser(description="gas_pipe 全状态共面对面数门禁")
    ap.add_argument("--root", default=DEF_ROOT, help="assets/unit_operations 目录")
    ap.add_argument("--selftest", action="store_true", help="注入自证（不落盘）")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv[1:])

    bs_path = os.path.join(args.root, "blockstates", "gas_pipe.json")
    models_dir = os.path.join(args.root, "models", "block")
    if not os.path.isfile(bs_path):
        print("[ERROR] 读不到 %s（fail-closed）" % bs_path)
        return 2
    if not os.path.isdir(models_dir):
        print("[ERROR] 读不到模型目录 %s（fail-closed）" % models_dir)
        return 2
    smart_bs_path = os.path.join(args.root, "blockstates", "gas_smart_pipe.json")
    if not os.path.isfile(smart_bs_path):
        print("[ERROR] 读不到 %s（fail-closed）" % smart_bs_path)
        return 2
    try:
        bs = load_bs(bs_path)
        if not isinstance(bs.get("multipart"), list) or not bs["multipart"]:
            raise ValueError("blockstates/gas_pipe.json 不是非空 multipart")
        models = load_models(models_dir, bs)
        sbs = load_bs(smart_bs_path)
        if not isinstance(sbs.get("multipart"), list) or not sbs["multipart"]:
            raise ValueError("blockstates/gas_smart_pipe.json 不是非空 multipart")
        smart_models = strip_rotated_elements(load_models(models_dir, sbs))
    except Exception as exc:                        # noqa: BLE001
        print("[ERROR] 资产读不出/结构坏：%s（fail-closed）" % exc)
        return 2

    if args.selftest:
        print("注入自证（内存内，不落盘）：")
        return selftest(models, bs)

    states = list(all_states())
    rows = scan_states(models, bs, states)
    nz = [r for r in rows if r[1]]
    worst = max([r[1] for r in rows] or [0])
    junc = scan_junctions(models, bs, states)
    jnz = [r for r in junc if r[2]]

    smart_states = list(smart_all_states())
    smart_rows = scan_states(smart_models, sbs, smart_states)
    smart_nz = [r for r in smart_rows if r[1]]
    smart_worst = max([r[1] for r in smart_rows] or [0])
    smart_junc = scan_junctions(smart_models, sbs, smart_states)
    smart_jnz = [r for r in smart_junc if r[2]]

    if not args.quiet:
        print("气体管道 · 全状态共面对面数（同平面 + 同法线 + 重叠面积 > 0）")
        print("资产：%s" % bs_path)
        print("-" * 72)
        print("%-16s %8s" % ("state", "pairs"))
        for label, st in NAMED:
            n, _ = count_coplanar(compose(models, bs, st))
            print("%-16s %8d" % (label, n))
        print("-" * 72)
        print("全部 %d 个状态：非零 %d 个（最大 %d 对）"
              % (len(states), len(nz), worst))
        for st, n, det in sorted(rows, key=lambda r: -r[1])[:5]:
            if n == 0:
                break
            print("  最差状态 %r：%d 对" % (st, n))
            for x in det[:8]:
                print("      %s" % x)
        print("跨格接缝（同状态相邻两格）：%d/%d 个接缝有共面（最大 %d 对）"
              % (len(jnz), len(junc), max([r[2] for r in junc] or [0])))
        for st, d, n, det in jnz[:4]:
            print("  接缝 %s=%s：%d 对" % (st, d, n))
            for x in det[:6]:
                print("      %s" % x)

        print("-" * 72)
        print("智能气体管道（已跳过 45° 表头盖装饰片）· 全部 %d 个状态："
              "非零 %d 个（最大 %d 对）；%d 个跨格接缝有共面（最大 %d 对）"
              % (len(smart_states), len(smart_nz), smart_worst,
                 len(smart_jnz), max([r[2] for r in smart_junc] or [0])))
        for st, n, det in sorted(smart_rows, key=lambda r: -r[1])[:3]:
            if n == 0:
                break
            print("  智能管最差状态 %r：%d 对" % (st, n))
            for x in det[:6]:
                print("      %s" % x)
        for st, d, n, det in smart_jnz[:3]:
            print("  智能管接缝 %s=%s：%d 对" % (st, d, n))
            for x in det[:6]:
                print("      %s" % x)

        # ---- before 对照（冻结的 13 条 multipart 旧版，只读，可选）----------
        if os.path.isfile(os.path.join(BEFORE, "gas_pipe.blockstate.json")):
            try:
                b_bs = load_bs(os.path.join(BEFORE, "gas_pipe.blockstate.json"))
                b_models = load_models(os.path.join(BEFORE, "models"), b_bs)
                b_rows = scan_states(b_models, b_bs, states)
                b_nz = [r for r in b_rows if r[1]]
                print("-" * 72)
                print("before（冻结的 13 条 multipart 旧版，%s）：" % BEFORE)
                for label, st in NAMED:
                    nb, _ = count_coplanar(compose(b_models, b_bs, st))
                    print("  %-16s %8d 对" % (label, nb))
                print("  全部 %d 个状态：非零 %d 个（最大 %d 对）"
                      % (len(states), len(b_nz),
                         max([r[1] for r in b_rows] or [0])))
                for st, n, det in sorted(b_rows, key=lambda r: -r[1])[:2]:
                    for x in det[:4]:
                        print("      例：%s" % x)
            except Exception as exc:                # noqa: BLE001
                print("（before 对照跳过：%s）" % exc)

    if nz or jnz or smart_nz or smart_jnz:
        print("[FAIL] gas_pipe 块内共面 %d 状态 / 接缝 %d；gas_smart_pipe 块内共面 %d 状态 / 接缝 %d"
              % (len(nz), len(jnz), len(smart_nz), len(smart_jnz)))
        return 1
    print("[PASS] gas_pipe 全部 %d 个状态：块内共面 0 对；%d 个跨格接缝：共面 0 对"
          % (len(states), len(junc)))
    print("[PASS] gas_smart_pipe 全部 %d 个状态：块内共面 0 对；%d 个跨格接缝：共面 0 对"
          % (len(smart_states), len(smart_junc)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
