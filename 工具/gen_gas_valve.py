#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_gas_valve.py -- 气体阀门（gas_valve）的**唯一生成器**（模型 + 48 态 blockstate + 预览）。

背景 / 为什么另起一个生成器
------------------------------------------------------------------
`工具/gen_gas_blocks.py` 原本把阀门当「静态薄壳」：从 `预览/分离器与储气/mc/.../sep_valve.json`
**拷**一份旧模型进 src，并写一个 **4 变体**的 blockstate。2026-10-03 阀门实装成
`GasValveBlock extends Create FluidValveBlock`（红石分路闸）之后：
  * 状态机变成 **48 态**（facing × axis_along_first × enabled × waterlogged）；
  * 开/关是**两个模型**；
  * 旧拷贝路径写出来的 4 变体 blockstate 会**覆盖掉 48 态版**（回归）。
⇒ 两边已经分叉。**本脚本是阀门资产的唯一权威**；`gen_gas_blocks.py` 已把阀门从它的
   BLOCKS 列表里摘掉（见那边注释），不再碰阀门。

本脚本生成什么
------------------------------------------------------------------
1. `models/block/gas_valve.json`       —— 关态（阀柄**横跨**管路，沿 X，长 6.0）
2. `models/block/gas_valve_open.json`  —— 开态（阀柄**顺着**管路，沿 Z，长 6.0）
   🔴 2026-10-06 **方案 C**（用户选定）：两态阀柄**等长 6.0 / 同中心 (x8,z8)**，开态 = 关态
      绕阀杆轴**逐字转 90°**。改前为「关 7.6 横杆 / 开 4.4 顺拨杆」（不对称、开杆不居中）。
3. `blockstates/gas_valve.json`        —— 48 态，按父类 `getPipeAxis` 的轴映射排
4. `预览/气体阀门/*.png`               —— 水平/竖直 × 开/关 四图 + 「未连通端露暗孔」视角

🔴 「黑色空腔 = 抽象的管道内壁」（照 `gas_pipe` 那一套口径）
------------------------------------------------------------------
上一批做 `gas_pipe` 时立的结论：**Create 的「暗孔」不是画上去的暗面，是「端面留空 +
管身空心」**。本脚本照同一套做法：
  * **管腔**：外壁 4..12、内腔 5..11（6×6），沿管轴**通到底**（z 0..16 两端留空）；
  * **内壁面**（朝管腔的那一面）贴**纯黑面板** `UV_BORE`（gas_parts 的瓦片 (0,80)）；
    该格由 `gen_gas_blocks.py` 在拷完共享图集后经 `socket_lib.blacken_tile` 涂成
    **纯黑 #000000**（源图 sep_sep_c.png 里同样是这一格，原是 rgb≈(26,24,22) sd=0）。
    用户 2026-10-04 裁定「**暗腔允许纯黑**（只限这一格）」；**外表面**仍是暖钢/奶油；
  * ⇒ 两端是**真插座**：没接邻管时直接看进黑腔；接了邻管，被邻管的臂/法兰盖住。
  * 阀门插在管段中间 ⇒ **两端都做成插座**（两个端面都留空）。

🔴 与 `gas_pipe` 的差异（说明）
  * `gas_pipe` 是 **multipart**（core + 6 条臂），靠方块状态的 6 个方向布尔决定「哪条臂画」⇒
    未连通方向自然**不画臂**，露出 hub 内缩形成的暗盒。
  * 阀门的状态里**没有**方向布尔（父类只有 facing/axis/enabled/waterlogged）⇒ **无法**按
    连通性切换模型。所以本脚本的做法是：**管腔两端恒开**（真插座），连通时由**邻管自己的臂**
    盖住 —— 视觉上与直管那一套同源，且不需要连通状态。

🔴 修的是什么事故（2026-10-04 实机「外观像叠层」）
------------------------------------------------------------------
旧的手改 8 element 版：4 个**尺寸/贴图都不同**的实心盒（法兰 10×10 / 桶身 9×9 / 阀体 11.2×11.2 /
法兰 10×10）直接摞在一起，**没有管腔**，UV 还是随手抄的条纹区；且 `lever.hub` 与 `lever`
**顶面同在 y=16 且 2D 相交** ⇒ 同向共面 z-fighting。诊断与数据见报告。
本版：外轮廓 = 法兰(10) → 管(8) → 阀体(11.2) → 管(8) → 法兰(10)，**管腔贯通**、**无体积相交**、
**无同向共面**（`工具/check_model_solid.py` 钉住）。

用法（工程根目录）
    python 工具/gen_gas_valve.py            # 落盘模型/blockstate + 出预览图
    python 工具/gen_gas_valve.py --check    # 只打印将写出的内容（不落盘）
    python 工具/gen_gas_valve.py --no-preview
"""

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import pool_lib as PL          # noqa: E402  (resolve_faces / live_elements)
import pool_render as PR       # noqa: E402  (软件渲染，出预览图)
from PIL import Image          # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
BLOCK_DIR = os.path.join(ASSETS, "models", "block")
BS_DIR = os.path.join(ASSETS, "blockstates")
ATLAS_PNG = os.path.join(ASSETS, "textures", "block", "gas_parts.png")
TEX_REF = "unit_operations:block/gas_parts"
PREVIEW = os.path.join(ROOT, "预览", "气体阀门")

# 贴图是 128x128，MC 的 UV 恒在 0..16 空间 ⇒ 1 UV 单位 = 8 px。
UV_PX = 8.0

# ---------------------------------------------------------------- UV 面板
# 全部取自 gas_parts.png 的**已核实**区块（均值/标准差见报告）：
UV_STEEL = [4.375, 0.375, 5.625, 1.625]    # 暖钢（主体）· rgb≈162,157,141
UV_STEEL2 = [4.25, 0.25, 5.75, 1.75]        # 暖钢（bonnet，稍宽）· rgb≈159,153,138
UV_CREAM = [4.75, 8.25, 5.125, 9.625]       # 奶油搪瓷（法兰端面）· rgb≈224,218,203 sd 12.7
UV_CREAM2 = [6.625, 0.625, 7.375, 1.375]    # 奶油（阀体肩面）· rgb≈204,198,182
UV_ORANGE = [2.75, 6.75, 3.125, 7.125]      # 烧橙（阀柄）· rgb≈210,174,91
UV_BORE = [0.25, 10.25, 1.75, 11.75]        # 🔴 管腔黑 · gas_parts 瓦片(0,80) · **纯黑 #000000**

FACES = ("north", "east", "south", "west", "up", "down")

# ---------------------------------------------------------------- 几何常量
# 管：外壁 4..12（8×8），管腔 5..11（6×6）—— 与 gas_pipe 的 hub(5..11)/臂壁板 4..12 同口径。
TUBE_LO, TUBE_HI = 4.0, 12.0
BORE_LO, BORE_HI = 5.0, 11.0
# 法兰：外框 3..13（10×10），厚 2。
FLG_LO, FLG_HI = 3.0, 13.0
FLG_T = 2.0
# 阀体（中部鼓包）：外框 2.4..13.6（11.2），沿轴 5..11。
BODY_LO, BODY_HI = 2.4, 13.6
BODY_Z0, BODY_Z1 = 5.0, 11.0
# 🔴 2026-10-06「乙」：两端盲板的厚度（z 0..0.5 / 15.5..16）。
#    取值 0.5 的理由：与 `gen_gas_valve_sealed_ends_preview.py` 里那份对照预览
#    （用户就是看着它拍板的「乙」）**逐字同源** —— 该脚本 PLUG_T = 0.5。
#    它是一块**纯黑盲板**，不是管壁的延长：贴满内腔截面 5..11 × 5..11，六面全 UV_BORE。
PLUG_T = 0.5


def _el(name, frm, to, uvs=None, default=UV_STEEL, group=""):
    """造一个 element（pool_lib 内部格式）：faces 里是 (tile, rect_MC_UV, rot)。

    `uvs` 只列**要改的面**，其余用 `default`。
    """
    uvs = uvs or {}
    faces = {}
    for fc in FACES:
        faces[fc] = (0, list(uvs.get(fc, default)), 0)
    return {"name": name, "frm": [float(v) for v in frm], "to": [float(v) for v in to],
            "faces": faces, "group": group}


def box_ring(prefix, lo, hi, z0, z1, default, inner_uv=UV_STEEL, group="body",
             end_uv=None):
    """在 X/Y 平面上做一个**方框**（外框 lo..hi、内孔 TUBE_LO..TUBE_HI），沿 Z 从 z0 到 z1。

    4 条边：x 侧两条（跨满 Y）+ y 侧两条（只跨内孔的 X）⇒ **互不重叠、无穿模**。
    朝管腔的那一面（inner）贴 `inner_uv`；两端面（z=z0/z1）贴 `end_uv`。
    """
    out = []
    # x 侧两条：跨满 Y（把四角一起包住）
    out.append(_el(prefix + ".w", [lo, lo, z0], [TUBE_LO, hi, z1], default=default,
                   uvs={"east": inner_uv,
                        "north": end_uv or default, "south": end_uv or default},
                   group=group))
    out.append(_el(prefix + ".e", [TUBE_HI, lo, z0], [hi, hi, z1], default=default,
                   uvs={"west": inner_uv,
                        "north": end_uv or default, "south": end_uv or default},
                   group=group))
    # y 侧两条：只跨内孔的 X（避免与上面两条叠体积）
    out.append(_el(prefix + ".d", [TUBE_LO, lo, z0], [TUBE_HI, TUBE_LO, z1], default=default,
                   uvs={"up": inner_uv,
                        "north": end_uv or default, "south": end_uv or default},
                   group=group))
    out.append(_el(prefix + ".u", [TUBE_LO, TUBE_HI, z0], [TUBE_HI, hi, z1], default=default,
                   uvs={"down": inner_uv,
                        "north": end_uv or default, "south": end_uv or default},
                   group=group))
    return out


def build(open_):
    """造阀门（authored：**管轴 = Z**）。

    开/关的唯一差别 = **阀柄朝向**：
      * 关：阀柄**横跨**管路（沿 X）—— 一眼读作「挡着」；
      * 开：阀柄**顺着**管路（沿 Z）—— 一眼读作「放行」。
    另在管腔里加一片**闸板**（关=横在腔里挡住、开=转成顺流方向的窄条）—— 从端口看进去也能辨。

    🔴 2026-10-06 **方案 C**：两态阀柄**等长 6.0、同中心**（x8,z8），开态即关态绕阀杆轴
    逐字转 90°（(x,z) → (16-z, x)）。
    """
    els = []

    # ① 管身四面壁（外 4..12 / 内腔 5..11），**沿 Z 通到底**（两端留空 = 真插座）。
    els.append(_el("tube.w", [TUBE_LO, TUBE_LO, 0], [BORE_LO, TUBE_HI, 16],
                   uvs={"east": UV_BORE}, group="tube"))
    els.append(_el("tube.e", [BORE_HI, TUBE_LO, 0], [TUBE_HI, TUBE_HI, 16],
                   uvs={"west": UV_BORE}, group="tube"))
    els.append(_el("tube.d", [BORE_LO, TUBE_LO, 0], [BORE_HI, BORE_LO, 16],
                   uvs={"up": UV_BORE}, group="tube"))
    els.append(_el("tube.u", [BORE_LO, BORE_HI, 0], [BORE_HI, TUBE_HI, 16],
                   uvs={"down": UV_BORE}, group="tube"))

    # ② 两端法兰环（外 3..13 / 包住管，z 0..2 与 14..16）—— 端面奶油、外圈奶油、内侧暖钢。
    els += box_ring("flange.n", FLG_LO, FLG_HI, 0.0, FLG_T, UV_CREAM,
                    inner_uv=UV_STEEL, end_uv=UV_CREAM, group="flange")
    els += box_ring("flange.s", FLG_LO, FLG_HI, 16.0 - FLG_T, 16.0, UV_CREAM,
                    inner_uv=UV_STEEL, end_uv=UV_CREAM, group="flange")

    # ③ 中部阀体鼓包环（外 2.4..13.6 / 包住管，z 5..11）—— 暖钢 + 肩面奶油。
    els += box_ring("body", BODY_LO, BODY_HI, BODY_Z0, BODY_Z1, UV_STEEL,
                    inner_uv=UV_STEEL, end_uv=UV_CREAM2, group="bodybulge")

    # ④ 阀盖 / 阀杆（在阀体正上方）。
    els.append(_el("bonnet", [5, BODY_HI, BODY_Z0], [11, 14.8, BODY_Z1],
                   default=UV_STEEL2, group="top"))
    els.append(_el("stem", [7, 14.8, 7], [9, 15.4, 9], default=UV_STEEL, group="top"))

    # ⑤ 阀柄 —— **开/关的主导几何差别**（烧橙，最显眼）。
    #    🔴 2026-10-06 **方案 C 更正**（用户看完四方案预览后**选定 C**）：两态改为
    #       **等长 6.0、同中心**（中心恒在阀杆轴 x8,z8），且**开态 = 关态绕阀杆轴逐字转 90°**
    #       （变换 (x,z) → (16-z, x)，逐字相等已验算）。
    #       长度 6.0 的来由：**正好等于阀盖足印 x5..11** ⇒ 两端不再悬空；且恰是原关杆 7.6
    #       与原开杆 4.4 的**算术平均**。
    #       🔸 视觉变化：关态仍是「横跨管路的横杆」；开态从「单侧短拨杆（曲柄感）」变成
    #       「**居中的十字杆（T 形感）**」—— 这是用户认可的。
    #    ⚠️ 已知保留项（用户**知情并选了纯 C**）：把手顶面仍是 **y=16.0 = 格顶** ⇒ 正上方
    #       再放方块/管道会**跨格共面**（理论 z-fight）。本工程对此**没有任何判据**
    #       （`check_gas_pipe_zfight.py` 的 DEFAULT_GLOB 只管 `gas_pipe`）。**不要**顺手把它
    #       降到 15.8（那是方案 B，用户没选）。
    #    ── 以下为**改前的原始注释，逐字留沿革**（2026-10-06 方案 C 之前）──
    #    「尺寸是**故意不对称**的：关态是一根**横跨的横杆**（一眼「挡着」）；
    #      开态是一根**顺管短短的拨杆**（一眼「放行」）。
    #      为什么开态不也做成长杆：阀柄所在平面 ⟂ 阀杆（=⟂ 管轴），所以「顺管」那一支
    #      在**竖直管路**下会变成一根竖杆。长杆在竖管下会贴着整根柱子（像多了一片板），
    #      短拨杆则只是阀杆上挑出来的一小截 —— 四种朝向都读得通。」
    if open_:
        els.append(_el("lever", [6.9, 15.4, 5.0], [9.1, 16.0, 11.0],
                       default=UV_ORANGE, group="lever"))     # 顺管（居中十字杆，长 6.0）
    else:
        els.append(_el("lever", [5.0, 15.4, 6.9], [11.0, 16.0, 9.1],
                       default=UV_ORANGE, group="lever"))     # 横管（居中横杆，长 6.0）

    # ⑥ 管腔里的闸板（从端口看进去的第二重「通/断」表达）。
    #    关态**内缩 0.4** ⇒ 端口看进去时，闸板四周露出一圈**黑腔内壁**（不然黑洞被闸板堵满、
    #    「暗腔」在正视图里就看不见了）；开态是顺流的窄条。
    if open_:
        els.append(_el("gate", [5.4, 8.6, BODY_Z0], [10.6, 9.4, BODY_Z1],
                       default=UV_CREAM2, group="gate"))      # 顺流（细条）
    else:
        els.append(_el("gate", [5.4, 5.4, 8.0], [10.6, 10.6, 9.0],
                       default=UV_CREAM2, group="gate"))      # 横挡（内缩的整片）

    # ⑦ 🔴 两端盲板 —— **2026-10-06 用户裁定「乙」**（阀门两端纯黑封死）。
    #    ⚠️ 这一节与上面 ①..⑥ 是**两种互斥的读法**，不是叠加：
    #      ①..⑥ 那套的做法是「管腔两端恒开（真插座），未连通时看进黑腔」；
    #      用户 2026-10-06 看完甲/乙对照预览后**明确选乙**：「**气体阀门就是乙**」。
    #      乙 = **两端彻底纯黑封死**（一堵纯黑的平面，不透视）。
    #      ⇒ 这里在 z=0 与 z=16 各加一块**铺满内腔 5..11 的纯黑盲板**，把 ① 那条
    #        「沿 Z 通到底」的管腔**从两端堵上**（腔体仍在阀体中段，但端口看不见了）。
    #    🔸 沿革（逐字留，免得下一人以为管腔「本来就该是开的」）：
    #      2026-10-04 的裁定原话是「**气体阀门用纯黑**」「…原版的管道的那种黑色直接
    #      糊上去」，据此 ①..⑥ 把端口做成「留空 + 内壁纯黑」的真插座（看进去是**洞**）。
    #      2026-10-06 用户看完 `gen_gas_valve_sealed_ends_preview.py` 的**甲/乙对照预览**
    #      后改判为乙：「**气体阀门就是乙**」⇒ 端口不再留空，而是被纯黑盲板**封死**。
    #      ⇒ 判据 `check_dark_cavity.py` 的阀门那两行随之由「端口留空」改成「端口封死」
    #        （见那边的口径变更段；其余七件仍要求「看进去是洞」，一行未动）。
    #    ⚠️ 六面全 UV_BORE：盲板朝外那一面（z=0 的 north / z=16 的 south）是**唯一可见**
    #      的面；其余四面与管壁内壁 x/y=5/11 齐平相接（法线相反，不是同向共面）。
    els.append(_el("plug.n", [BORE_LO, BORE_LO, 0.0], [BORE_HI, BORE_HI, PLUG_T],
                   default=UV_BORE, group="plug"))
    els.append(_el("plug.s", [BORE_LO, BORE_LO, 16.0 - PLUG_T], [BORE_HI, BORE_HI, 16.0],
                   default=UV_BORE, group="plug"))
    return els


GROUPS = [("tube", 0, None), ("flange", 1, None), ("bodybulge", 2, None),
          ("top", 3, None), ("lever", 4, None), ("gate", 5, None)]


def finalize(els, label):
    """过闸：① 剔掉「完全埋在别件里」的面（防共面 z-fighting）；② 丢掉零可见面 element。"""
    PL.resolve_faces(els)
    live = PL.live_elements(els, "gas_valve/%s" % label)
    return live


def mc_model(els):
    out = []
    for e in els:
        faces = {}
        for fc in FACES:
            if fc not in e["visible"]:
                continue
            _tile, rect, rot = e["visible"][fc]
            f = {"uv": [round(float(v), 4) for v in rect], "texture": "#0"}
            if rot:
                f["rotation"] = rot
            faces[fc] = f
        if not faces:
            raise AssertionError("element %r 无可见面 —— live_elements 漏了？" % e["name"])
        out.append({"name": e["name"],
                    "from": [round(float(v), 4) for v in e["frm"]],
                    "to": [round(float(v), 4) for v in e["to"]],
                    "faces": faces})
    return {
        "credit": "Made with Blockbench",
        "parent": "block/block",
        "textures": {"0": TEX_REF, "particle": TEX_REF},
        "elements": out,
    }


# ---------------------------------------------------------------- 48 态 blockstate
def pipe_axis(facing, aaf):
    """父类 `FluidValveBlock.getPipeAxis` 的等价（`Iterate.axes = Direction.Axis.values()
    = [X, Y, Z]`）：!aaf ⇒ 头一个非 facing 轴；aaf ⇒ 第二个非 facing 轴。
    已用 Create 自己的 `fluid_valve.json` 全表逐条反算验证一致。"""
    ax = {"down": "y", "up": "y", "north": "z", "south": "z", "east": "x", "west": "x"}[facing]
    rest = [a for a in ("x", "y", "z") if a != ax]
    return rest[1] if aaf else rest[0]


# 模型 authored 管轴 = Z ⇒ 旋转到目标轴：Z→(0,0) / X→(0,90) / Y→(90,0)。
# （只用到单轴旋转 ⇒ 与 MC "先 x 后 y" 的次序无关。）
ROT = {"z": (0, 0), "x": (0, 90), "y": (90, 0)}


def make_blockstate():
    variants = {}
    for facing in ("down", "up", "north", "south", "east", "west"):
        for aaf in (False, True):
            rx, ry = ROT[pipe_axis(facing, aaf)]
            for en in (False, True):
                for wl in (False, True):
                    key = "axis_along_first=%s,enabled=%s,facing=%s,waterlogged=%s" % (
                        "true" if aaf else "false", "true" if en else "false",
                        facing, "true" if wl else "false")
                    e = {"model": "unit_operations:block/gas_valve_open" if en
                         else "unit_operations:block/gas_valve"}
                    if rx:
                        e["x"] = rx
                    if ry:
                        e["y"] = ry
                    variants[key] = e
    return {"variants": variants}


# ---------------------------------------------------------------- 预览
def render_els(els, az, el, W=380):
    tex = PR.to_tex(Image.open(ATLAS_PNG))
    tris = []
    for e in els:
        conv = {"frm": e["frm"], "to": e["to"],
                "visible": {fc: ([v * UV_PX for v in rect], 0, rot)
                            for fc, (_t, rect, rot) in e["visible"].items()}}
        tris += PR.model_tris([conv], tex_default=0)
    return PR.render([tex], tris, W=W, ss=2, az=az, el=el,
                     center=(8, 8, 8), fit=(0, 0, 0, 16, 17, 16), margin=0.9)


def rot_x90(els):
    """把 authored 模型按 MC `"x": 90` 转向（管轴 Z → Y），用于「竖直」预览。
    ⚠️ 只用于预览；符号取 JOML `rotationX(+90)`：(x,y,z) → (x, 16-z, y)——两种符号
    都保持管轴 = Y，只翻转「阀盖朝哪一侧」，实机以游戏内为准。"""
    out = []
    m = {"north": "down", "south": "up", "up": "south", "down": "north",
         "east": "east", "west": "west"}
    for e in els:
        frm = [e["frm"][0], e["frm"][2], 16 - e["to"][1]]
        to = [e["to"][0], e["to"][2], 16 - e["frm"][1]]
        vis = {m[fc]: spec for fc, spec in e["visible"].items()}
        out.append({"frm": frm, "to": to, "visible": vis})
    return out


def make_previews(closed_live, open_live):
    os.makedirs(PREVIEW, exist_ok=True)
    jobs = [
        ("1_水平_关", closed_live, 210, 26),
        ("2_水平_开", open_live, 210, 26),
        ("3_竖直_关", rot_x90(closed_live), 210, 22),
        ("4_竖直_开", rot_x90(open_live), 210, 22),
        # 斜着看进端口：未连通时应当看到「黑腔」（管腔内壁 UV_BORE）从端口缩进去
        ("5_端口_露暗孔_关", closed_live, 252, 12),
        ("6_端口_露暗孔_开", open_live, 252, 12),
    ]
    out = []
    for name, els, az, el in jobs:
        im = render_els(els, az, el)
        p = os.path.join(PREVIEW, name + ".png")
        im.save(p)
        out.append(p)
    return out


# ---------------------------------------------------------------- 主流程
def write_json(path, obj, check_only):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    if check_only:
        print("=== %s (%d bytes, %d elements) ===" % (
            rel, len(text), len(obj.get("elements", []))))
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote %s" % rel)


def main():
    check_only = "--check" in sys.argv
    no_prev = "--no-preview" in sys.argv

    closed_live = finalize(build(False), "closed")
    open_live = finalize(build(True), "open")
    print("# gas_valve: 关态 %d elements / 开态 %d elements（resolve_faces 之后）"
          % (len(closed_live), len(open_live)))

    write_json(os.path.join(BLOCK_DIR, "gas_valve.json"), mc_model(closed_live), check_only)
    write_json(os.path.join(BLOCK_DIR, "gas_valve_open.json"), mc_model(open_live), check_only)
    write_json(os.path.join(BS_DIR, "gas_valve.json"), make_blockstate(), check_only)

    if not check_only and not no_prev:
        for p in make_previews(closed_live, open_live):
            print("preview %s" % os.path.relpath(p, ROOT).replace("\\", "/"))


if __name__ == "__main__":
    main()
