#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
socket_lib.py -- **共用的「管道端口 ⇒ 黑色空腔（抽象管道内壁）」构造器**。

为什么有这个库
------------------------------------------------------------------
用户 2026-10-04：「**这种有管道类的**，也是**参考机械动力管道做一个黑色的空腔**那种，
就是**抽象的管道内壁**」。上一批做 `gas_pipe` 时立下的铁律是：

> 🔴 **Create 的「暗孔」不是画上去的暗面，是「端面留空 + 管身空心」**；
> 照字面"把朝外面涂暗"会坏（水平直管的顶/底/两侧也是暴露面 ⇒ 中段出暗斑）。

`gas_pipe` 是 multipart（core 的 hub 内缩做暗盒 + 每条臂补四片壁板）。
阀门 / 分离器 / 气泵都**不是** multipart（状态里没有方向布尔）⇒ 不能"按连通性画臂"。
本库把那条思路做成一件**通用的端口装配**：把一个**实心端口**（法兰 + 短管）换成
**空心插座**：

    端面 ──► 法兰环（外框 ⟶ 管外径，中间留洞）
           ──► 管壁 4 片（**朝腔内的那一面贴黑**）
           ──► 黑底盒（封住内端，挡住机身、不让人看穿）

⇒ 没接邻管时，从端口方向看进去 = 一圈黑内壁 + 黑底；接了邻管，被邻管的臂/法兰盖住。
   **不需要连通状态、不需要 multipart。**

与 `gas_pipe` 的差异（照抄同一思路，对象不同）
  `gas_pipe` 的臂是**运行时**才画的（按 6 个方向布尔）；本库的端口是**固定朝向**的机器
  接口（阀门的两个管口 / 分离器的西-北-顶三接口 / 气泵的西进东出）⇒ **恒开**成插座。

🔴 用法约束（避免穿模）
  1. 调用方必须先把该端口**原有的实心元素删掉**（按名字，见 `drop_elements`）；
  2. `depth` 不能伸进机身的实心件里 —— 否则 `工具/check_model_solid.py` 会报穿模；
  3. 本库产出的是 **MC 模型格式**（`from`/`to`/`faces[face]={uv,texture}`），可以直接
     `model["elements"].extend(...)` 进一份 `json.load` 来的 MC 模型。

截面口径（避免"环与壁互吃"）
  `outer` ⊃ `tube` ⊃ `bore`，三档各差 1 px：
    法兰环 = outer 减去 tube（厚 1）；管壁 = tube 减去 bore（厚 1）；`bore` 里是空的。
"""

FACES = ("north", "east", "south", "west", "up", "down")
AXIS_FACES = {0: ("west", "east"), 1: ("down", "up"), 2: ("north", "south")}

# ---------------------------------------------------------------- 共用 UV 面板
# 取自 `gas_parts.png`（128x128；MC UV 恒 0..16 ⇒ 1 UV 单位 = 8 px）的已核实区块。
# 阀门 / 分离器 / 气泵同图集，共用这一套，避免各写一份漂移。
UV_STEEL = [4.375, 0.375, 5.625, 1.625]    # 暖钢 · rgb≈162,157,141
UV_STEEL2 = [4.25, 0.25, 5.75, 1.75]        # 暖钢（稍宽）· rgb≈159,153,138
UV_CREAM = [4.75, 8.25, 5.125, 9.625]       # 奶油搪瓷（端面）· rgb≈224,218,203 sd 12.7
UV_CREAM2 = [6.625, 0.625, 7.375, 1.375]    # 奶油（肩面）· rgb≈204,198,182
UV_ORANGE = [2.75, 6.75, 3.125, 7.125]      # 烧橙 · rgb≈210,174,91
# 🔴 管腔黑：指向 gas_parts.png 的瓦片 (0,80)（u 2..14 px、v 82..94 px）。该格由调用方
# 在拷完共享图集后经本模块 `blacken_tile(path, [(0, 80)])` 涂成**纯黑 #000000**
# （源图 sep_sep_c.png 里原是 rgb≈(26,24,22) sd=0）。用户 2026-10-04 裁定「暗腔允许纯黑」。
UV_BORE = [0.25, 10.25, 1.75, 11.75]


def _mc_element(name, frm, to, face_uv):
    """MC 模型格式的 element（faces[face] = {"uv": [...], "texture": "#0"}）。"""
    faces = {}
    for fc in FACES:
        faces[fc] = {"uv": [round(float(v), 4) for v in face_uv.get(fc, UV_STEEL)],
                     "texture": "#0"}
    return {"name": name,
            "from": [round(float(v), 4) for v in frm],
            "to": [round(float(v), 4) for v in to],
            "faces": faces}


def hollow_port(prefix, axis, sign, tip, depth, outer, tube, uv_shell=UV_STEEL,
                uv_bore=UV_BORE, flange=1.6, uv_rim=None):
    """造一个**空心插座**（法兰环 + 4 片管壁 + 1 块黑底），返回 **MC 格式** element 列表。

    @param prefix  元素名前缀（例 "feed"）
    @param axis    管轴：0=X / 1=Y / 2=Z
    @param sign    开口朝 +1（+轴）还是 -1（-轴）
    @param tip     端面坐标（0 或 16）
    @param depth   插座从端面往里多深（**别伸进机身实心件**）
    @param outer   端口**外**截面（另外两轴上的 lo/hi），按 (小轴, 大轴) 顺序
    @param tube    管**外**截面（= 法兰环的内洞），必须严格落在 outer 里面
    @param flange  法兰环厚度（从端面往里）
    @param uv_rim  法兰**端面**（朝外那一面）的贴图（缺省 = uv_shell）
    @param uv_shell 法兰环**侧面**（除端面外的其余五个面）的贴图。

    🔴 2026-10-06「S2」修正：`uv_shell` 原来是**死参数** —— 收进来了却一次都没被引用
       （`_mc_element` 的缺省把没点名的面填成 `UV_STEEL`），于是三件机器（阀门 / 分离器
       / 气泵）传进来的值全被丢掉，法兰侧面永远是那块暖钢。用户看完
       `预览/气体流向标识/_sep_candidates.png` 选了 S2，其中一条就是
       「**法兰通体上端口色（`uv_shell` 那个槽，含侧面）**」⇒ 本函数现在把 `uv_shell`
       真的铺到环的五个侧面上（端面仍是 `uv_rim`，一个字节不变 —— 端面的 uv 由
       `工具/check_gas_separator.py` 的 M/N 段钉着）。
    """
    other = [i for i in range(3) if i != axis]
    (o0, o1), (o2, o3) = outer
    (t0_, t1_), (t2_, t3_) = tube
    (b0, b1), (b2, b3) = ((t0_ + 1, t1_ - 1), (t2_ + 1, t3_ - 1))
    rim = list(uv_rim or uv_shell)

    def box3(a0, a1, c0, c1, d0, d1):
        lo = [0.0, 0.0, 0.0]
        hi = [0.0, 0.0, 0.0]
        lo[other[0]], hi[other[0]] = a0, a1
        lo[other[1]], hi[other[1]] = c0, c1
        ta, tb = tip - sign * d0, tip - sign * d1     # sign = 开口方向 ⇒ 插座朝 -sign 里伸
        lo[axis], hi[axis] = min(ta, tb), max(ta, tb)
        return lo, hi

    end_face = AXIS_FACES[axis][0] if sign < 0 else AXIS_FACES[axis][1]

    out = []
    # ① 法兰环：outer \ tube
    for k, (a0, a1, c0, c1) in enumerate([
            (o0, t0_, o2, o3), (t1_, o1, o2, o3),
            (t0_, t1_, o2, t2_), (t0_, t1_, t3_, o3)]):
        if a1 - a0 <= 1e-9 or c1 - c0 <= 1e-9:
            continue                                    # 退化边（该轴本来没有边）
        frm, to = box3(a0, a1, c0, c1, 0.0, flange)
        # 端面 = uv_rim（端口标识牌）；其余五个面 = uv_shell（法兰「通体」色）。
        # 缺省 uv_shell == UV_STEEL ⇒ 老的调用方（不传 uv_shell 的）逐字节不变。
        shell = {fc: list(uv_shell) for fc in FACES}
        shell[end_face] = rim
        out.append(_mc_element("%s.ring%d" % (prefix, k), frm, to, shell))

    # ② 管壁 4 片：tube \ bore；**朝管腔的那一面贴黑**
    for k, (a0, a1, c0, c1, ax_i, sgn_i) in enumerate([
            (t0_, b0, t2_, t3_, other[0], +1),
            (b1, t1_, t2_, t3_, other[0], -1),
            (b0, b1, t2_, b2, other[1], +1),
            (b0, b1, b3, t3_, other[1], -1)]):
        if a1 - a0 <= 1e-9 or c1 - c0 <= 1e-9:
            continue
        frm, to = box3(a0, a1, c0, c1, flange, depth)
        face = AXIS_FACES[ax_i][0] if sgn_i > 0 else AXIS_FACES[ax_i][1]
        out.append(_mc_element("%s.wall%d" % (prefix, k), frm, to, {face: list(uv_bore)}))

    # ③ 黑底盒：把内腔在 depth 处封死（挡住机身，避免看穿）
    bt = min(0.5, max(0.2, depth - flange))
    frm, to = box3(b0, b1, b2, b3, depth - bt, depth)
    out.append(_mc_element(prefix + ".back", frm, to, {f: list(uv_bore) for f in FACES}))
    return out


def drop_elements(model, names):
    """按名字删掉 element（端口原有的实心件）；返回删掉的个数。"""
    want = set(names)
    before = len(model["elements"])
    model["elements"] = [e for e in model["elements"] if e.get("name") not in want]
    return before - len(model["elements"])


def blacken_tile(path, tiles):
    """把图集上**指定的几格 16x16 瓦片**涂成纯黑 #000000（其余像素一个字节不动）。

    用户 2026-10-04 裁定「**允许纯黑（只限暗腔那格）**」—— 只动暗腔内壁用的那一格，
    不动图集其余任何瓦片。调用方必须在**写完 PNG 之后**调用（生成器每次会从预览树
    重新拷图集，手改会被下次重跑冲掉）。

    @param path  目标 PNG
    @param tiles 列表 [(x0, y0)]，像素坐标，每格 16x16
    @return 实际改动的像素数
    """
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    px = im.load()
    n = 0
    for (x0, y0) in tiles:
        for y in range(y0, y0 + 16):
            for x in range(x0, x0 + 16):
                if px[x, y][:3] != (0, 0, 0):
                    n += 1
                px[x, y] = (0, 0, 0, 255)
    im.save(path)
    return n
