#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_gas_pump_motion.py -- 往复气泵「接应力 + 小红灯」这一步的几何判据 + 注入自证。

读落盘后的真产物：
    models/block/gas_pump_body.json（静止机身 + 灯）
    models/block/gas_pump_body_lit.json（灯亮）
    models/block/gas_pump_drive.json（旋转组）
    models/block/gas_pump_wheel.json（手轮 —— 开关件，**不参与转速**）
    blockstates/gas_pump.json
    textures/block/gas_pump_power_{off,on}.png

判据
----
  A 传动组扫掠半径：绕 Z 轴、轴心 (x=8, y=8)；给出最大扫掠半径（含传动座探出本格）。
  B 旋转组不穿模：72 个角度 × 本工程口径（交集/较小件 ≥ 0.90 = 合法嵌入）。
  C 灯：body 里 lamp 恰好 5 面全走 #power；lit 面 block_light = 7；off/on 槽正确。
  D 灯盒不与任何静止 element 相交。
  E blockstate 4 朝向 × lit 共 8 变体。
  F 16x16 电源贴图存在且亮/灭不同。
  G 🔴 **手轮不在旋转组里**（它是 0°/90° 的开关，不跟转速转）。

用法
    python 工具/check_gas_pump_motion.py [--selftest]
"""

import copy
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geom_motion_lib as M      # noqa: E402  (共用几何小工具；原 check_gas_separator_motion 已退役)

ASSETS = M.ASSETS
AXIS = (8.0, 8.0)          # 轴心 (x, y)
ROTATING = ("drive.flange", "drive.end", "drive.bore",
            "drive.bolt.0", "drive.bolt.2", "drive.bolt.4", "drive.bolt.6")
LAMP_BLOCK_LIGHT = 7


def rot_z(pts, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    out = []
    for (x, y, z) in pts:
        ux, uy = x - AXIS[0], y - AXIS[1]
        out.append((AXIS[0] + ux * c - uy * s, AXIS[1] + ux * s + uy * c, z))
    return out


def swept_aabb(e):
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for i in range(M.ANGLES):
        for p in rot_z(M.corners(e), 360.0 * i / M.ANGLES):
            for k in range(3):
                lo[k] = min(lo[k], p[k])
                hi[k] = max(hi[k], p[k])
    return lo, hi


def radius(e):
    return max(math.hypot(x - AXIS[0], y - AXIS[1]) for (x, y, _) in M.corners(e))


def failures_A(drive):
    worst = max((radius(e) for e in drive["elements"]), default=0.0)
    return [], worst


def failures_B(drive, body):
    bad = []
    statics = [M.aabb(e) for e in body["elements"]]
    names = [e.get("name") for e in body["elements"]]
    for e in drive["elements"]:
        # 手轮不在旋转组里；传动组对静止件的判据同分离器。
        sw = swept_aabb(e)
        for lo, hi, nm in zip([s[0] for s in statics], [s[1] for s in statics], names):
            iv = M.inter_vol(sw, (lo, hi))
            if iv <= 1e-9:
                continue
            small = min(M.vol(sw), M.vol((lo, hi)))
            r = iv / small if small > 0 else 1.0
            if r < M.EMBED_TOL:
                bad.append("%s × %s 三轴最小重叠 %.3f px（交集占小件 %.1f%%）"
                           % (e.get("name"), nm,
                              min(M.inter_axis(sw, (lo, hi), k) for k in range(3)), r * 100.0))
    return bad


def failures_C(off, lit):
    bad = []
    lo = [e for e in off["elements"] if e.get("name") == "lamp"]
    ll = [e for e in lit["elements"] if e.get("name") == "lamp"]
    if len(lo) != 1 or len(ll) != 1:
        return ["lamp element 数 off=%d lit=%d（期望各 1）" % (len(lo), len(ll))]
    if len(lo[0]["faces"]) != 5:
        bad.append("lamp 面数 = %d（期望 5）" % len(lo[0]["faces"]))
    for fc, d in lo[0]["faces"].items():
        if d.get("texture") != "#power":
            bad.append("lamp.%s 不是 #power" % fc)
    for fc, d in ll[0]["faces"].items():
        got = (d.get("neoforge_data") or {}).get("block_light")
        if got != LAMP_BLOCK_LIGHT:
            bad.append("lamp_lit.%s block_light=%s（期望 %d）" % (fc, got, LAMP_BLOCK_LIGHT))
    if (off.get("textures") or {}).get("power") != "unit_operations:block/gas_pump_power_off":
        bad.append("body #power 槽不对")
    if (lit.get("textures") or {}).get("power") != "unit_operations:block/gas_pump_power_on":
        bad.append("body_lit #power 槽不对")
    return bad


def failures_D(body):
    lamp = [e for e in body["elements"] if e.get("name") == "lamp"]
    if len(lamp) != 1:
        return []
    A = M.aabb(lamp[0])
    return ["lamp × %s 相交" % e.get("name") for e in body["elements"]
            if e.get("name") != "lamp" and M.inter_vol(A, M.aabb(e)) > 1e-9]


def failures_E(bs):
    """blockstate：4 朝向 × 2 形态 × 2 lit × 2 reversed = **32 变体**。

    🔸 沿革（2026-10-06「流向牌」轮，逐字留）：本函数原来枚举的是
    {@code axis_along_first,facing,lit} 的 **16** 个键 —— 那是加 {@code reversed}
    位**之前**的全部合法状态。用户拍板走 (a)「blockstate 加一位」之后，合法状态
    变成 32 个 ⇒ 判据**同步**（不是放宽：键集合仍然要求**恰好** 32 个，多一个键
    少一个键都红）。
    正转那 16 个的模型名**仍逐字要求** {@code gas_pump_body[_vert][_lit]}
    —— 「老存档 / 老搭法观感不变」这条因此是判据钉住的，不是口头承诺。
    """
    v = bs.get("variants") or {}
    want = {"axis_along_first=%s,facing=%s,lit=%s,reversed=%s" % (a, f, l, r)
            for a in ("false", "true")
            for f in ("north", "east", "south", "west")
            for l in ("false", "true")
            for r in ("false", "true")}
    got = set(v.keys())
    bad = []
    if got != want:
        bad.append("变体集合不对：缺 %s / 多 %s" % (sorted(want - got), sorted(got - want)))
    for k, e in v.items():
        vertical = "axis_along_first=true" in k
        lit = "lit=true" in k
        rev = "reversed=true" in k
        wm = "unit_operations:block/gas_pump_body%s%s%s" % (
            "_rev" if rev else "", "_vert" if vertical else "", "_lit" if lit else "")
        if e.get("model") != wm:
            bad.append("%s → %s（期望 %s）" % (k, e.get("model"), wm))
    return bad


def _geometry_sig(m):
    """模型的**几何指纹**：逐件 (名字, from, to, 面键集合, 各面 rotation)。

    🔸 沿革（2026-10-06「彩色圈上的箭头方向」轮，逐字留）：本函数的前身是
    `_els_without_sign` —— 它把**去掉 flow.sign 之后**的 element **整件（含 uv）**
    逐字节比对，用来钉「反转孪生 = 正转版只换流向牌」这句。用户那句
    「旋转填料床和往复气泵的**彩色圈的箭头注意方向**」之后，反转孪生**依法**要在
    三处 uv 上分叉（流向牌 / 两个法兰的端口色码 / 机身三支箭头 —— 见
    工具/gen_gas_pump_assets.with_rev_marks），「逐字节相同」这句不再成立。
    ⇒ **判据不删、只换口径**：这里改比**几何**（from/to + 面键 + rotation），
    uv 那一层（「只许改方向瓦片所在的面」）交给
    工具/check_gas_pump_arrow.py 的 **K3** 段。两段合起来仍是原来的判别力：
    这里管「同一台机器」，K3 管「只许动方向标记」。
    """
    out = []
    for e in m["elements"]:
        faces = e.get("faces") or {}
        out.append((e.get("name"),
                    tuple(round(v, 4) for v in e["from"]),
                    tuple(round(v, 4) for v in e["to"]),
                    tuple(sorted(faces)),
                    tuple(sorted((f, int(s.get("rotation", 0)))
                                 for f, s in faces.items()))))
    return sorted(out)


def _sign_of(m):
    s = [e for e in m["elements"] if e.get("name") == "flow.sign"]
    return s[0] if len(s) == 1 else None


def _sign_uv(e):
    """一块流向牌的 uv 集合（该牌每个面一块；正转 / 反转各自内部应当一致）。"""
    return sorted(tuple(fc["uv"]) for fc in (e.get("faces") or {}).values())


def failures_SIGN(off, roff, voff, vroff):
    """🔴 2026-10-06「流向牌」两态（正转 / 反转）的**结构**判据：

    * 正转机身与反转机身**各有且仅有 1 块** {@code flow.sign}；
    * 两者的**几何逐件相同**（见 {@link #_geometry_sig} 的沿革：uv 在方向标记那几处
      **依法**不同，所以这里只钉几何；uv 那一层由 check_gas_pump_arrow 的 K3 段钉）；
    * 两块牌的**几何相同、uv 不同**（同一块牌子、换了一枚瓦片 ⇒ 楔子指向相反）；
    * 竖形态那两块仍是各自横形态的 Rz90（几何刚性旋转，端点是同一套数字）。

    像素级的「箭头指向相反」由 {@code check_gas_pump_arrow.py} 的 J 段读 PNG 判
    （本判据不重复读像素）。
    """
    bad = []
    fo, ro = _sign_of(off), _sign_of(roff)
    if fo is None or ro is None:
        return ["正转/反转机身里的 flow.sign 不各为 1 块（正转 %s / 反转 %s）"
                % (fo is not None, ro is not None)]
    if _geometry_sig(off) != _geometry_sig(roff):
        bad.append("反转机身与正转机身的**几何**不逐件相同（必须是同一台机器；"
                   "只许 uv 在方向标记那几处不同）")
    if [round(v, 4) for v in fo["from"]] != [round(v, 4) for v in ro["from"]] \
            or [round(v, 4) for v in fo["to"]] != [round(v, 4) for v in ro["to"]]:
        bad.append("两态的牌不在同一处（几何应当一模一样）")
    if _sign_uv(fo) == _sign_uv(ro):
        bad.append("两态的牌 uv 相同 ⇒ 显示的是同一支楔子，方向不可能相反")
    for name, h, v in (("正转", off, voff), ("反转", roff, vroff)):
        he, ve = _sign_of(h), _sign_of(v)
        if he is None or ve is None:
            bad.append("%s：横/竖机身里有缺 flow.sign 的" % name)
            continue
        wf = [round(16.0 - he["to"][1], 4), he["from"][0], he["from"][2]]
        wt = [round(16.0 - he["from"][1], 4), he["to"][0], he["to"][2]]
        if [round(x, 4) for x in ve["from"]] != wf or [round(x, 4) for x in ve["to"]] != wt:
            bad.append("%s：竖形态的牌 %s..%s != Rz90(横形态)"
                       % (name, ve["from"], ve["to"]))
    return bad


def failures_V(off, lit, voff, vlit, vwheel):
    """🔴 竖形态（axis_along_first=true）：模型必须就是横形态绕 Z 烘转 90° 的产物。

    * 逐 element 的 from/to == Rz90(横形态)（几何刚性旋转，端点是同一套数字）；
    * 元素名集合不变；
    * 灯：竖 lit 的 lamp 五面仍带 block_light=7；
    * 竖手轮仍有 7 个 wheel.* element（BER 画它，漏了就不转 / 不在西侧）。
    """
    bad = []
    def names(m):
        return sorted(e.get("name") for e in m["elements"])
    if names(voff) != names(off):
        bad.append("竖机身 element 名集合 != 横机身")
    hmap = {e.get("name"): e for e in off["elements"]}
    for e in voff["elements"]:
        h = hmap.get(e.get("name"))
        if h is None:
            continue
        wf = [round(16.0 - h["to"][1], 4), h["from"][0], h["from"][2]]
        wt = [round(16.0 - h["from"][1], 4), h["to"][0], h["to"][2]]
        if [round(x, 4) for x in e["from"]] != wf or [round(x, 4) for x in e["to"]] != wt:
            bad.append("%s：竖盒 %s..%s != Rz90(横盒)" % (e.get("name"), e["from"], e["to"]))
    ll = [e for e in vlit["elements"] if e.get("name") == "lamp"]
    if len(ll) != 1:
        bad.append("竖 lit：lamp 数 %d（期望 1）" % len(ll))
    else:
        for fc, d in ll[0]["faces"].items():
            if (d.get("neoforge_data") or {}).get("block_light") != LAMP_BLOCK_LIGHT:
                bad.append("竖 lit lamp.%s 缺 block_light=%d" % (fc, LAMP_BLOCK_LIGHT))
    wn = [e.get("name") or "" for e in vwheel["elements"]]
    if len([n for n in wn if n.startswith("wheel")]) != 7:
        bad.append("竖手轮 wheel.* element 数 %d（期望 7）"
                   % len([n for n in wn if n.startswith("wheel")]))
    return bad


def failures_F():
    from PIL import Image
    bad, ims = [], {}
    for tag in ("off", "on"):
        p = os.path.join(ASSETS, "textures", "block", "gas_pump_power_%s.png" % tag)
        if not os.path.exists(p):
            bad.append("缺 %s" % tag)
            continue
        im = Image.open(p).convert("RGBA")
        ims[tag] = im
        if im.size != (16, 16):
            bad.append("%s 尺寸 %s" % (tag, im.size))
    if "off" in ims and "on" in ims and ims["off"].getpixel((1, 1)) == ims["on"].getpixel((1, 1)):
        bad.append("亮/灭镜片像素相同")
    return bad


def failures_G(drive, wheel):
    bad = []
    wn = [e.get("name") or "" for e in wheel["elements"]]
    for e in drive["elements"]:
        n = e.get("name") or ""
        if n.startswith("wheel"):
            bad.append("旋转组里混进了手轮 %s" % n)
        if not (n in ROTATING):
            bad.append("旋转组里混进了非传动件 %s" % n)
    if not wn:
        bad.append("gas_pump_wheel.json 是空的")
    return bad


def load(name):
    return json.load(open(os.path.join(ASSETS, "models", "block", name + ".json"),
                          encoding="utf-8"))


def load_models():
    return {"off": load("gas_pump_body"), "lit": load("gas_pump_body_lit"),
            "drive": load("gas_pump_drive"), "wheel": load("gas_pump_wheel"),
            "voff": load("gas_pump_body_vert"), "vlit": load("gas_pump_body_vert_lit"),
            "vwheel": load("gas_pump_wheel_vert"),
            # 🔴 2026-10-06 反转孪生（流向牌两态的另一半）。
            "roff": load("gas_pump_body_rev"), "rlit": load("gas_pump_body_rev_lit"),
            "rvoff": load("gas_pump_body_rev_vert"),
            "rvlit": load("gas_pump_body_rev_vert_lit")}


def run(M, bs):
    off, lit, drive, wheel = M["off"], M["lit"], M["drive"], M["wheel"]
    voff, vlit, vwheel = M["voff"], M["vlit"], M["vwheel"]
    roff, rlit, rvoff, rvlit = M["roff"], M["rlit"], M["rvoff"], M["rvlit"]
    print("[A] 传动组最大扫掠半径 = %.3f px（轴心 x=8, y=8）" % failures_A(drive)[1])
    res = {
        "B 旋转组不穿模": failures_B(drive, off),
        "C 灯": (failures_C(off, lit)
                + ["竖 " + b for b in failures_C(voff, vlit)]
                + ["反转 " + b for b in failures_C(roff, rlit)]),
        "D 灯不与静止件相交": (failures_D(off)
                            + ["竖 " + b for b in failures_D(voff)]
                            + ["反转 " + b for b in failures_D(roff)]),
        "E blockstate": failures_E(bs),
        "F 电源贴图": failures_F(),
        "G 手轮不参与旋转": failures_G(drive, wheel),
        "V 竖形态 = Rz90(横形态)": (failures_V(off, lit, voff, vlit, vwheel)
                                + ["反转 " + b for b in
                                   failures_V(roff, rlit, rvoff, rvlit, vwheel)]),
        # 🔴 2026-10-06「流向牌」两态（正转 / 反转）的结构判据。
        "SIGN 流向牌两态": failures_SIGN(off, roff, voff, rvoff),
    }
    for k, v in res.items():
        print("[%s] %s" % (k[0], k + "：" + ("✓" if not v else "✗ %d 条" % len(v))))
    n = sum(len(v) for v in res.values())
    for k, v in res.items():
        for line in v:
            print("      - %s：%s" % (k, line))
    return n


def main():
    selftest = "--selftest" in sys.argv
    M = load_models()
    bs = json.load(open(os.path.join(ASSETS, "blockstates", "gas_pump.json"), encoding="utf-8"))
    print("=== 判据 ===")
    n = run(M, bs)
    if n:
        print("[FAIL] 共 %d 条红" % n)
        return 1
    print("[PASS] 气泵运动/灯几何判据全绿（含竖形态）")
    if not selftest:
        return 0

    print()
    print("=== 注入自证 ===")
    bad = 0

    def check(label, fn):
        nonlocal bad
        m, b = fn()
        got = run(m, b)
        if got > 0:
            print("  [ ok ] 注入「%s」⇒ 红（%d）" % (label, got))
        else:
            bad += 1
            print("  [FAIL] 注入「%s」⇒ 没红" % label)

    def inj_clip():
        m = {k: (copy.deepcopy(v) if k != "drive" else copy.deepcopy(v)) for k, v in M.items()}
        m["drive"]["elements"].append(
            {"name": "INJ", "from": [2.0, 2.0, 13.0], "to": [14.0, 14.0, 16.0],
             "faces": {"north": {"uv": [0, 0, 1, 1], "texture": "#0"}}})
        return m, bs

    def inj_lamp():
        m = {k: copy.deepcopy(v) for k, v in M.items()}
        for e in m["off"]["elements"]:
            if e.get("name") == "lamp":
                e["faces"].pop("north", None)
        return m, bs

    def inj_wheel():
        m = {k: copy.deepcopy(v) for k, v in M.items()}
        m["drive"]["elements"].append(copy.deepcopy(m["wheel"]["elements"][0]))
        return m, bs

    def inj_vert_box():
        m = {k: copy.deepcopy(v) for k, v in M.items()}
        for e in m["voff"]["elements"]:
            if e.get("name") == "housing":
                e["to"][1] += 1.0
                break
        return m, bs

    def inj_vert_bs():
        b = copy.deepcopy(bs)
        for k, e in b["variants"].items():
            if "axis_along_first=true" in k:
                e["model"] = "unit_operations:block/gas_pump_body"
                break
        return M, b

    # ---- 2026-10-06「流向牌」两态：三条注入（各打在不同的断点上）----------
    def inj_sign_same_tile():
        """两态的牌换成**同一枚瓦片** ⇒ 「方向相反」不再成立 ⇒ SIGN 段必红。"""
        m = {k: copy.deepcopy(v) for k, v in M.items()}
        fb, rb = _sign_of(m["off"]), _sign_of(m["roff"])
        for fc, spec in rb["faces"].items():
            spec["uv"] = list(fb["faces"][fc]["uv"])
        return m, bs

    def inj_sign_twin_drift():
        """反转机身除了方向标记之外**还动了别处的几何**（挪了 housing 的顶点）
        ⇒ 「同一台机器」这句被破 ⇒ 必红。"""
        m = {k: copy.deepcopy(v) for k, v in M.items()}
        for e in m["roff"]["elements"]:
            if e.get("name") == "housing":
                e["to"][1] += 0.5
                break
        return m, bs

    def inj_sign_vert_unbaked():
        """竖形态那块的牌**没按 Rz90 烘** ⇒ 必红。"""
        m = {k: copy.deepcopy(v) for k, v in M.items()}
        _sign_of(m["rvoff"])["to"][1] += 1.0
        return m, bs

    check("旋转件穿进机身", inj_clip)
    check("灯少一个面", inj_lamp)
    check("手轮混进旋转组", inj_wheel)
    check("竖形态盒子没按 Rz90 烘", inj_vert_box)
    check("竖变体指回横模型", inj_vert_bs)
    check("两态的牌换成同一枚瓦片", inj_sign_same_tile)
    check("反转机身除了牌还改了别处", inj_sign_twin_drift)
    check("竖形态的牌没按 Rz90 烘", inj_sign_vert_unbaked)
    if bad:
        print("[FAIL] 注入自证 %d/8 没红" % bad)
        return 1
    print("[PASS] 注入自证 8/8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
