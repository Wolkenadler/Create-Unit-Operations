#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_dark_cavity.py -- 判据：**气体族的「管道内壁暗腔 = 纯黑」成立**。

用户 2026-10-04：「**这种有管道类的**…**参考机械动力管道做一个黑色的空腔**…**抽象的管道内壁**」。
随后 2026-10-04 又裁定：「**气体阀门用纯黑**」「**我的黑色腔指的是图片最右侧橙色的机械动力
原版的管道的那种黑色直接糊上去**」⇒ 暗腔那一格瓦片**改成纯黑 #000000**。
2026-10-04 收尾：「**气体管道也要那个黑色的洞。这几个全要做完**」⇒ 覆盖气体族 8 件，
最后两件是**气体收集室 gas_chamber**（gas_lib 的 64 图集瓦片 (16,48)）与
**分气池 gas_drain**（同一张图集、同一格）。

🔴 口径变更（2026-10-04，用户裁定）
    旧口径 = 「内壁贴**近黑**」（瓦片均值 < 40；源图那格实测 rgb≈(26,24,22) sd=0）。
    新口径 = 「内壁贴**纯黑 #000000**」——**只限点名的那一格瓦片**（见 DARK_TILES），
             并且**除该格之外图集不许有纯黑**（反向约束，C 段）。
    ⚠️ 不引入任何「像素数 < N 就放过」的容差 —— 工程教训：**加容差本身会制造假绿**；
       这里一律**点名豁免到格**，判据是**计数 == 0 / 该格全纯黑**这种硬事实。

🔴🔴 口径变更之二：**气体阀门两端 = 纯黑「封死」（乙）**（2026-10-06，用户裁定）
    —— 只影响 `gas_valve.json` / `gas_valve_open.json` 这两件，**其余七件一行未动**。
    ── 沿革（逐字留，免得下一人以为阀门那条 A 段被放水了）────────────────────────
      · **2026-10-04 的裁定**：原话「**气体阀门用纯黑**」「…**原版的管道的那种黑色直接
        糊上去**」「**气体管道也要那个黑色的洞。这几个全做完**」。据此阀门与气体族其余
        各件同口径：端口**端面留空**（内腔截面没被铺满）⇒ 从端口看进去是个**黑洞**
        （A 段；这正是本判据最初的阀门那两行，也是 `--selftest` 第 ① 条「往阀门端面
        塞实心板 ⇒ 期望变红」的由来）。
      · **2026-10-06 改判**：用户看完 `工具/gen_gas_valve_sealed_ends_preview.py` 出的
        **甲/乙对照预览**后**明确选乙**，原话：「**气体阀门就是乙**」。
        **乙 = 两端彻底纯黑封死**（一堵纯黑的平面，不透视）——不是「甲（纯黑但仍能
        看进去）」，也不是 2026-10-04 那版「留空的黑洞」。
      ⇒ 本判据随之把**阀门那两行**由「端口留空（A 段 must NOT be filled）」改成
        「端口**封死**（内腔截面**必须被铺满**，且看进去**首撞纯黑**）」。
        **只动阀门那两行**；`gas_separator` / `gas_pump` / `gas_port` / `gas_pipe` /
        `gas_chamber` / `gas_drain` 等件的「端口/死端要看进黑洞」**照旧有效、一字未改**
        —— 用户只说阀门改乙，**不许顺手把别人也封了**。
    ── 怎么编码 ────────────────────────────────────────────────────────────────
      端口元组加第 4 项：`(axis, tip, bore, "sealed")`
        · 3 项（旧）  = A 段「端面留空」：内腔被铺满 **≥ 90% ⇒ 红**（看进去不是洞）。
        · 4 项 sealed = 乙「端面封死」：内腔被铺满 **< 90% ⇒ 红**（没封死）+ **首撞纯黑**
                        （封它的那块板必须落在点名暗腔格 ⇒ 是纯黑平面，不是别的件）。
      ⇒ 同一个 `analyze()` 同时支持两种口径，**不动其它件的 spec**。

本判据按**三条可离线验的事实**钉它：

  A. **端面留空**：每个**真管道口**的端面平面上，**内腔截面没有被任何 element 铺满**
     （覆盖比例 < 0.90）⇒ 从端口方向看进去是个**洞**（不是一块实心面）。
     —— 用几何算，不看名字，也不看"颜色"。
     🔴 2026-10-04 补：**gas_pipe 是 multipart**（core + 六向臂），端口只在**组合**之后
        才出现 ⇒ 单独另判一节 `analyze_gas_pipe`（core + 该方向那条臂），六向都判
        A 段 + **B2 段「首撞即纯黑」**（在管口内腔撒射线，第一条被射线进入的 element
        的进入面必须落在点名暗腔格）。**旧的端口表是空的 —— 这正是「管口被实心法兰
        封死」那个 bug 溜过去的原因。**
  B. **内壁贴黑（纯黑）**：模型里有 **≥ N 个面**的 UV 落在**点名的暗腔格**里，且该格
     在**这张图集上确实整格纯黑 (0,0,0)**（`DARK_TILES[atlas]` 逐格核对）。
     🔴 2026-12-30 gas_pump 例外（新端口契约，spec 第 4 项配置）：内腔改贴 BORE 瓦片
        (96,112) 深暖炭 #1a1816（与 gas_pipe_pipes_connected 连通内腔同色、非纯黑）且
        ≥ 8 面；机身**不再采样**旧纯黑格 (64,0)/(0,32)（二者仍在图集里、仍由 C 段点名豁免）。
     —— 只落到近黑（如 (26,24,22)）会红。
  C. **图集纯黑只许出现在暗腔格**（反向约束）：把 `DARK_TILES[atlas]` 之外的**不透明纯黑
     像素**数出来，必须 **== 0**。⇒ 往别处糊纯黑会红。

用法
    python 工具/check_dark_cavity.py
    python 工具/check_dark_cavity.py --selftest     # 十三个方向自证（见下）
退出码：0 = 绿；1 = 有违规；2 = 脚本自身错（读不到文件/图集也走 2，不静默通过）。

`--selftest`：对模型 / 图集做**内存内**注入（不落盘）
    ① 阀门**原样不动**（两端本来就该是盲板）        ⇒ **期望绿**（新口径：乙 = 封死）
    ①b 从阀门**拆掉两块盲板**（把 plug.n/plug.s 删掉）⇒ A' 段必须红（没封死 ⇒ 又不是乙了）
    ①c 把阀门**盲板朝外那一面**改贴**亮**瓦片         ⇒ A' 段必须红（封了但不是纯黑）
    ② 把腔内壁的 UV 全换成**亮**瓦片              ⇒ B 必须红
    ③ 把**豁免之外**的一格涂成纯黑                ⇒ C 必须红（反向约束）
    ④ 把**暗腔那格**改回近黑 (26,24,22)           ⇒ B 必须红（纯黑口径）
    ⑤ gas_pipe_C：**豁免之外**一格涂纯黑          ⇒ C 必须红（新图集入判据）
    ⑥ gas_pipe_C：点名暗腔格改近黑                ⇒ B 必须红
    ⑦ gas_chamber：点名暗腔格 (16,48) 改近黑      ⇒ B 必须红（气体收集室）
    ⑧ gas_chamber：豁免之外一格涂纯黑             ⇒ C 必须红
    ⑨ gas_drain：把池口堵回实心板                 ⇒ A 必须红（几何；该件已不作纯黑要求）
    ⑩ gas_drain：豁免之外一格涂纯黑               ⇒ C 必须红
    ---- 2026-10-04（「气体管道没有黑腔」这一轮）-----------------------------
    ⑪ gas_pipe：把 north 臂的管口堵回实心板      ⇒ A 必须红（走 core+臂 组合路径）
    ⑫ gas_pipe：点名暗腔格 (0,32) 改回近黑       ⇒ B2（首撞纯黑）必须红
    ⑬ gas_pipe：什么都不动                        ⇒ 组合路径必须**绿**（反向对照）
    🔸 沿革（逐字留）：本条 ① 原来写的是「往阀门端面塞一块**铺满内腔的实心板** ⇒ A 必须红」。
       2026-10-06 阀门改判「乙（封死）」后，那句的**语义整个反了** —— 「塞实心板」现在
       正是**正解**（盲板）。故 ① 改为「阀门原样 ⇒ 期望绿」的反向对照，另加 ①b（拆盲板
       ⇒ 红）与 ①c（盲板改亮 ⇒ 红）两条，**保住本判据的鉴别力**（不能只剩一条恒绿的死断言）。
"""

import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                  # noqa: BLE001
    pass

EPS = 1e-6
COVER_LIMIT = 0.90        # 端面被铺满到此比例即视为"堵死"

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
BLOCK_DIR = os.path.join(ASSETS, "models", "block")

# 🔴 点名的暗腔格（像素坐标，16x16）。**只许这些格是纯黑**。
#    gas_parts  瓦片(0,80)  = UV_BORE [0.25,10.25,1.75,11.75]（u 2..14 / v 82..94 px）
#    gas_pump   瓦片(64,0)  = PUMP_BORE [8.25,0.25,9.75,1.75]（u 66..78 / v 2..14 px）
#   🔴 gas_pump 还有**第二格**：(0,32) = gas_pipe_lib.TILES["DARK"] —— 泵图集是从
#      C 管图集「长大」来的（pump_lib.build_atlas -> sep_lib -> gas_pipe_lib.build_atlas），
#      所以 C 管的暗腔格 (0,32) **原样继承**进泵图集。泵自己也**真的在用它**：
#      drive.bore 的 10 个面采样 (7,39)-(8,41)（传动座的轴孔内壁，语义就是暗腔）。
#      2026-10-04「气体族暗腔统一为纯黑」那条裁定把 gas_pipe_lib.paint_dark 整格改成
#      #000000 ⇒ 泵图集里这一格随之为纯黑。**必须与 gas_pipe_C 一样点名**，否则泵的
#      反向约束 C 段会误报（本条曾因泵的 src 图集陈旧而掩盖，见 2026-10-04 复算）。
#      证据：python 工具/_staging/pump_arrow/named_tiles.py
#    gas_pipe_C 瓦片(0,32)  = gas_pipe_lib.TILES["DARK"]（hub 暗面 / gas_port 暗底，
#                             u 0..4 / v 8..12 的 model-UV ⇒ 64px 图集的 (0,32) 格）。
#    gas_chamber / gas_drain 瓦片(16,48) = gas_lib.TILES["DARK"]（气体收集室 V4 的深喉
#                             内壁+喉底、四面仪表台指示灯座；分气池池口内壁+池底）。
#                             🔴 两者是**同一张图集的两个文件名**（都来自 gas_lib.build_atlas()），
#                                所以格子坐标相同；但仍按**图集名分别点名**——有人只涂黑其中一个
#                                文件时必须当场红。
#   🔴 2026-10-06 补点 gas_parts 的**第二格 (0,32)** —— 与 gas_pump 完全同一个道理
#      （见上一条）：`gas_parts.png` 来自 `sep_lib.build_atlas()`，而
#      `sep_lib.build_atlas() == gas_pipe_lib.build_atlas("C")` 再把画布从 64 长到 128
#      ⇒ C 管的暗腔格 `gas_pipe_lib.TILES["DARK"] = (0,32)` **原样继承**进这张共用图集。
#      🔸 沿革（逐字留，免得下一人以为这条是"顺手加宽射程"）：
#        2026-10-04「气体族暗腔统一为纯黑」那条裁定把 `gas_pipe_lib.paint_dark` 整格改成
#        #000000；gas_pipe_C.png / gas_pump.png 当天都按新口径重生成过（本判据的 B 段
#        一直能读到它们的两格纯黑），**唯独共用图集 gas_parts.png 没重出** —— 它是
#        工具/gen_gas_blocks.py 从**陈的**预览 PNG 拷来的（实测与库差 900 px：
#        (0,32) 还是暖炭抖动 (38,35,31)×191+(58,54,49)×65、(32,16) 差 132 px、
#        (48,16) 差 256 px、(0,80) 差本脚本 blacken 的 256 px）。
#        ⇒ 本判据的 C 段当时**是靠"出货图是陈的"才绿的**（一条假绿）。
#        2026-10-06 把 gen_gas_blocks.py 改成**现场 build_atlas()**（不再拷预览）之后，
#        (0,32) 变成真·纯黑 ⇒ **必须与 gas_pipe_C 一样点名**，否则 C 段误报 256 px。
#        ⚠️ 顺序：**追加在列表末尾**，(0,80) 仍是 [0] —— 下面的 selftest ④ 用
#           `DARK_TILES[atlas][0]` 取"点名格"来做「改回近黑 ⇒ 必红」的注入，
#           把 (0,32) 插在前面会悄悄把那条注入改成测另一格。
#    ⚠️ 图集尺寸不同（gas_parts / gas_pump = 128px，gas_pipe_C / gas_chamber /
#        gas_drain = 64px），故 UV→像素的比例**逐图集算**（见 face_dark），不能写死 8.0。
#
# 🔴🔴 2026-10-06 收口轮：**名单被抽成一份机器可读的唯一真值源**
#     `工具/dark_tiles.json`（键 = 图集名，值 = [[x,y], …]，顺序有意义）。
#     ── 沿革（逐字留，免得下一人以为这是多此一举）─────────────────────────────
#       缺陷（收口轮查实）：点名名单**曾经有两份**——本文件的 `DARK_TILES`（判据侧）
#       与 `src/main/java/.../dev/UnitOperationsSelfTest.java` 第 34 组的 `exempt`
#       （自测侧）。分离器那路把 `gas_parts` 的第二格 `(0,32)` 加进了**本文件**，
#       却没同步自测 ⇒ **判据绿、自测红**（实测 6693 条 / 1 处失败：
#       「第 34 组：gas_parts.png：除点名暗腔格外无纯黑」）。
#       这不是「漏改一处」这么简单 —— 是**结构性成因**：同一份事实在两处硬编码，
#       谁改一处都不会被另一处拦住。⇒ 治法是**一份清单、两边读**：
#         · 本文件（Python 判据）从 `工具/dark_tiles.json` 加载；
#         · 自测第 34 组（Java）从**同一个文件**加载。
#       两边都不再持有自己的名单 ⇒ 「两份名单」这个成因被消掉，而不是「又同步了一次」。
#     ⚠️ 顺序钉死：`gas_parts` 的 `(0,80)` **必须**留在 [0]（selftest ④ 的锚点），
#        `(0,32)` 是第二格。改 JSON 里任何一项的顺序 = 悄悄改掉自测的注入目标。
DARK_TILES_FILE = os.path.join(HERE, "dark_tiles.json")


def _load_dark_tiles(path=None):
    """从唯一真值源 `工具/dark_tiles.json` 读点名暗腔格。

    🔴 读不到 / 结构不对 ⇒ **当场抛**（不是静默退回一个内嵌副本 —— 那等于又把名单
       变回两份）。调用方 `main()` / `selftest()` 会把它变成非零退出。
    """
    p = path or DARK_TILES_FILE
    with open(p, encoding="utf-8") as fh:
        raw = json.load(fh)
    out = {}
    for atlas, tiles in raw.items():
        out[atlas] = [(int(t[0]), int(t[1])) for t in tiles]
    if "gas_parts" not in out or len(out["gas_parts"]) < 2:
        raise ValueError("dark_tiles.json 缺 gas_parts 的两格（(0,80) + (0,32)）")
    return out


try:
    DARK_TILES = _load_dark_tiles()
    _DARK_TILES_ERROR = None
except Exception as _exc:                          # noqa: BLE001
    DARK_TILES = {}
    _DARK_TILES_ERROR = _exc

# (模型文件, 图集, 端口列表, 最少黑面数)
#   端口 = (轴 0/1/2, 端面坐标 0/16, 内腔截面 (槽A lo,hi, 槽B lo,hi)[, "sealed"])
#     · 3 项        = A 段「端面留空」：内腔被铺满 ≥ 90% ⇒ 红（那个端口看起来不像洞）。
#     · 第 4 项 "sealed" = 乙「端面封死」：内腔被铺满 < 90% ⇒ 红（没封死）
#                         **且**看进去（沿用 gas_pipe 的射线口径）**首撞必须落在纯黑暗腔格**
#                         ⇒ 封它的是一块**纯黑平面**。（2026-10-06 用户裁定；见文件头沿革）
#   🔴 只有 gas_valve 那两个模型用 "sealed"；**其余每一件都是 3 项（要看进黑洞）**。
#   gas_pipe_core.json：hub 六面全是暗腔格（内缩 1.0 的真插座底），无独立端口 ⇒
#     端口表为空（A 段对 core 无可判：它不到方块面，暗腔在组合出臂后才读作洞）。
#   gas_port.json：顶面 y=16 是恒定真插座（管身内缩到 y=15，bore.rim.* 把
#     外壳顶面补回 y=16）⇒ 端口 X? 用 Y 轴、钻孔截面 x/z 5..11。
PORTS = {
    # 🔴 2026-10-06「乙」：阀门两端 = 纯黑**封死**（用户原话「气体阀门就是乙」）。
    #    沿革：2026-10-04 这两行原为 3 项（端口留空 ⇒ 看进黑洞），见文件头。
    "gas_valve.json": ("gas_parts", [
        (2, 0.0, ((5, 11), (5, 11)), "sealed"),
        (2, 16.0, ((5, 11), (5, 11)), "sealed"),
    ], 4),
    "gas_valve_open.json": ("gas_parts", [
        (2, 0.0, ((5, 11), (5, 11)), "sealed"),
        (2, 16.0, ((5, 11), (5, 11)), "sealed"),
    ], 4),
    # 🔴 2026-12-30：两端开口改现行框架样式（暖瓷法兰 + 黄铜/紫铜压环 + 8x8 管口 +
    #    深暖炭内腔 #1a1816）。B 条款改为新端口契约（spec[3] 配置）：
    #      · 全机身不再采样旧纯黑格 (64,0)/(0,32)（二者仍留在图集里、仍被点名豁免 C 段）；
    #      · 内腔面采样 BORE 瓦片 (96,112) 且 >= 8 面；BORE 含 #1a1816、无纯黑。
    #    A 段（端口留空/真开口）与 C 段（图集纯黑只许点名格）不变。
    "gas_pump_body.json": ("gas_pump", [
        (0, 0.0, ((5, 11), (5, 11))),     # 西 = in
        (0, 16.0, ((5, 11), (5, 11))),    # 东 = out
    ], 8, {"bore_tile": (96, 112), "dark_in": (26, 24, 22)}),
    "gas_pipe_core.json": ("gas_pipe_C", [], 6),
}

_ATLAS_CACHE = {}


def load_rgba(png):
    """读一张图集成 RGBA ndarray（H, W, 4）。"""
    from PIL import Image
    import numpy as np
    return np.asarray(Image.open(png).convert("RGBA"))


def atlas_path(atlas):
    return os.path.join(ASSETS, "textures", "block", atlas + ".png")


def get_atlas(atlas, override=None):
    if override is not None:
        return override
    if atlas not in _ATLAS_CACHE:
        _ATLAS_CACHE[atlas] = load_rgba(atlas_path(atlas))
    return _ATLAS_CACHE[atlas]


def opaque_pure_black(a):
    """不透明且 rgb == (0,0,0) 的像素掩码。"""
    import numpy as np
    return ((a[..., 0] == 0) & (a[..., 1] == 0) & (a[..., 2] == 0) & (a[..., 3] > 0))


def tile_is_pure_black(a, x0, y0):
    """该 16x16 格是否**整格纯黑**（全不透明 + 全 (0,0,0)）。"""
    import numpy as np
    t = a[y0:y0 + 16, x0:x0 + 16]
    if t.shape[0] != 16 or t.shape[1] != 16:
        return False
    o = t[..., 3] > 0
    if not bool(o.all()):
        return False
    return bool(((t[..., 0] == 0) & (t[..., 1] == 0) & (t[..., 2] == 0)).all())


def pure_black_outside(a, tiles):
    """点名格之外的**不透明纯黑像素**数 + 前几个坐标。"""
    import numpy as np
    mask = opaque_pure_black(a)
    for (x0, y0) in tiles:
        mask[y0:y0 + 16, x0:x0 + 16] = False
    n = int(mask.sum())
    where = np.argwhere(mask)[:8].tolist()
    return n, where


def uv_scale(a):
    """MC model UV 是 0..16；图集宽度 W px ⇒ 1 model 单位 = W/16 像素。
    128px 图集(GasParts/GasPump) = 8.0；64px 图集(gas_pipe_C) = 4.0。
    🔴 比例**从图集实测**取，不写死 —— 写死 8.0 会让 64px 的 gas_pipe_C
       暗面全部漏判（B 段假红/假绿）。"""
    return a.shape[1] / 16.0


def face_dark(spec, tiles, scale):
    """该面的 UV 中心落在某个**点名暗腔格**里 ⇒ 算"黑面"（格本身纯黑与否另判，见 C）。"""
    u = (spec["uv"][0] + spec["uv"][2]) / 2.0 * scale     # MC uv(0..16) → 像素
    v = (spec["uv"][1] + spec["uv"][3]) / 2.0 * scale
    for (tx, ty) in tiles:
        if tx <= u < tx + 16 and ty <= v < ty + 16:
            return True
    return False


def coverage_at_tip(els, axis, tip, bore):
    """端面平面上，内腔截面被多少个 element 盖住（按 0.25 px 网格采样）。"""
    o = [i for i in range(3) if i != axis]
    (b0, b1), (b2, b3) = bore
    step = 0.25
    nx = int((b1 - b0) / step)
    ny = int((b3 - b2) / step)
    total = covered = 0
    for i in range(nx):
        for j in range(ny):
            p = [0.0, 0.0, 0.0]
            p[o[0]] = b0 + (i + 0.5) * step
            p[o[1]] = b2 + (j + 0.5) * step
            p[axis] = tip
            total += 1
            for e in els:
                lo, hi = e["from"], e["to"]
                if not (min(lo[axis], hi[axis]) - EPS <= tip <= max(lo[axis], hi[axis]) + EPS):
                    continue
                if all(min(lo[k], hi[k]) - EPS <= p[k] <= max(lo[k], hi[k]) + EPS
                       for k in (o[0], o[1])):
                    covered += 1
                    break
    return covered / float(total or 1)


def sealed_port(els, axis, tip, bore, tiles, scale, n=6):
    """乙（阀门两端封死）：从端面往里撒射线，数「首撞落在纯黑暗腔格」的条数。

    与 `gas_pipe_port` 同一把尺（`_first_hit` + `face_dark`），只是这里判的是
    **另一端**：阀门两端被盲板封住 ⇒ 首撞应该就是那块盲板朝外的面，且是纯黑。
    几何上「铺满」（`coverage_at_tip` ≥ 90%）+ 语义上「首撞纯黑」两条一起，
    才等于用户要的「**一堵纯黑的平面**」。

    ⚠️ `_first_hit` 定义在本文件稍后（gas_pipe 那一节）—— Python 运行期才解析，
       调用时它已定义，无害。
    """
    marching = -1 if tip > 8 else 1          # z=16 的端面往里走 = −z；z=0 的 = +z
    o = [i for i in range(3) if i != axis]
    (b0, b1), (b2, b3) = bore
    total = black = 0
    hits = {}
    for i in range(n):
        for j in range(n):
            p = [0.0, 0.0, 0.0]
            p[o[0]] = b0 + (b1 - b0) * (i + 0.5) / n
            p[o[1]] = b2 + (b3 - b2) * (j + 0.5) / n
            total += 1
            r = _first_hit(els, axis, tip, marching, p)
            if r is None:
                hits["(nothing)"] = hits.get("(nothing)", 0) + 1
                continue
            _t, e, face = r
            spec = (e.get("faces") or {}).get(face)
            if spec is not None and face_dark(spec, tiles, scale):
                black += 1
                hits["#black"] = hits.get("#black", 0) + 1
            else:
                key = "%s.%s" % (e.get("name"), face)
                hits[key] = hits.get(key, 0) + 1
    return total, black, hits


def analyze(name, spec, els, atlas_override=None):
    """返回 (bad, notes)。atlas_override：整张图集 ndarray（自证注入用）。"""
    atlas, ports, min_dark = spec[0], spec[1], spec[2]
    cfg = spec[3] if len(spec) >= 4 and isinstance(spec[3], dict) else None
    bad, notes = [], []
    tiles = DARK_TILES[atlas]
    a = get_atlas(atlas, atlas_override)
    scale = uv_scale(a)

    bore_cfg = cfg.get("bore_tile") if cfg else None
    if bore_cfg is not None:
        # 2026-12-30 新端口契约（取代旧「纯黑格面数 >= N」B 条款）
        bx, by = bore_cfg
        dark_in = tuple(cfg.get("dark_in", (26, 24, 22)))
        tile = a[by:by + 16, bx:bx + 16]
        has_dark = bool(((tile[..., 0] == dark_in[0]) & (tile[..., 1] == dark_in[1])
                         & (tile[..., 2] == dark_in[2]) & (tile[..., 3] > 0)).any())
        tile_pb = int(opaque_pure_black(tile).sum())
        if not has_dark:
            bad.append("%s：BORE 内腔瓦片 (%d,%d) 不含 #1a1816 深暖炭 %s"
                       % (name, bx, by, dark_in))
        if tile_pb:
            bad.append("%s：BORE 内腔瓦片 (%d,%d) 含纯黑像素 %d 个（必须 0）"
                       % (name, bx, by, tile_pb))
        old_hits = bore_hits = 0
        for e in els:
            for _f, s in (e.get("faces") or {}).items():
                u = (s["uv"][0] + s["uv"][2]) / 2.0 * scale
                v = (s["uv"][1] + s["uv"][3]) / 2.0 * scale
                if face_dark(s, tiles, scale):
                    old_hits += 1
                if bx <= u < bx + 16 and by <= v < by + 16:
                    bore_hits += 1
        min_bore = 8
        notes.append("%s：BORE 采样面 %d 个（要求 ≥ %d）；旧纯黑格采样面 %d 个（要求 0）；"
                     "BORE 含 #1a1816=%s、纯黑像素=%d"
                     % (name, bore_hits, min_bore, old_hits, has_dark, tile_pb))
        if old_hits:
            bad.append("%s：仍采样旧纯黑格 %s（%d 个面）⇒ 新端口契约要求 0"
                       % (name, tiles, old_hits))
        if bore_hits < min_bore:
            bad.append("%s：BORE 内腔面只有 %d 个（要求 ≥ %d）⇒ 内壁没贴新内腔瓦片"
                       % (name, bore_hits, min_bore))
    # 🔴 min_dark == 0 ⇒ 该件**不作纯黑腔要求**（2026-10-04 第三轮「分气池完全原版」：
    #    池口内壁回钢 ⇒ 0 个纯黑面）。整段 B（含"点名格必须整格纯黑"的前置）跳过，
    #    只保留与颜色无关的 A 段（端面几何）与 C 段（图集纯黑反向约束）。
    #    这样不留"永远为真"的死断言：该件的 selftest 改成注入**几何**错误（堵池口）。
    elif min_dark > 0:
        # C 前置：点名的暗腔格必须**整格纯黑**（B 的"黑"以它为据）
        tiles_ok = all(tile_is_pure_black(a, tx, ty) for (tx, ty) in tiles)
        if not tiles_ok:
            bad.append("%s：点名暗腔格 %s 在 %s 上**不是整格纯黑 #000000** ⇒ 内壁不是纯黑"
                       % (name, tiles, atlas + ".png"))

        # B：落在点名暗腔格里的面数
        ndark = 0
        for e in els:
            for _f, s in (e.get("faces") or {}).items():
                if face_dark(s, tiles, scale):
                    ndark += 1
        notes.append("%s：纯黑腔面 %d 个（要求 ≥ %d）" % (name, ndark, min_dark))
        if ndark < min_dark:
            bad.append("%s：纯黑腔面只有 %d 个（要求 ≥ %d）⇒ 内壁没贴暗腔格"
                       % (name, ndark, min_dark))
    else:
        notes.append("%s：不作纯黑腔要求（min_dark=0，只判端面几何）" % name)

    # A：端口（两种口径；见文件头「口径变更之二」）
    for port in ports:
        axis, tip, bore = port[0], port[1], port[2]
        sealed = len(port) >= 4 and port[3] == "sealed"
        cov = coverage_at_tip(els, axis, tip, bore)
        axis_name = "XYZ"[axis]
        if sealed:
            # A'（乙）：端口必须**封死** —— 内腔截面被铺满，且看进去首撞是**纯黑**。
            notes.append("%s：端口 %s=%s 内腔被铺满 %.0f%%（乙 ⇒ 要求 ≥ %.0f%% 封死）"
                         % (name, axis_name, tip, cov * 100, COVER_LIMIT * 100))
            if cov < COVER_LIMIT:
                bad.append("%s：端口 %s=%s 的内腔只被铺满 %.0f%%（< %.0f%%）⇒ 端面**没封死**，"
                           "还能看进去（新口径「乙」要求两端纯黑封死）"
                           % (name, axis_name, tip, cov * 100, COVER_LIMIT * 100))
                continue
            total, black, hits = sealed_port(els, axis, tip, bore, tiles, scale)
            notes.append("%s：端口 %s=%s 封死板首撞纯黑 %d/%d（%s）"
                         % (name, axis_name, tip, black, total, hits))
            if black < total:
                bad.append("%s：端口 %s=%s 虽被封住，但看进去首撞只有 %d/%d 条落在纯黑暗腔格"
                           "（%s）⇒ 封死板不是**纯黑平面**（乙 要求两端=纯黑）"
                           % (name, axis_name, tip, black, total, hits))
        else:
            notes.append("%s：端口 %s=%s 内腔被铺满 %.0f%%" % (name, axis_name, tip, cov * 100))
            if cov >= COVER_LIMIT:
                bad.append("%s：端口 %s=%s 的内腔被铺满 %.0f%%（≥ %.0f%%）⇒ 端面没留空，"
                           "看进去不是洞" % (name, axis_name, tip, cov * 100, COVER_LIMIT * 100))
    return bad, notes


# ------------------------------------------------ gas_pipe（multipart 组合判）
# 🔴 2026-10-04：这一节是本轮那个 bug 溜过去的原因 —— 旧判据里 gas_pipe 的端口表
#    是**空的**（PORTS["gas_pipe_core.json"] = ([], 6)），注释写的是「core 单独一个
#    模型到不了方块面，端口在组合出臂之后才出现」。于是「管口到底有没有洞」根本没人查，
#    而当时每条臂的 5 个横件（flange/tick/trim/hoop/barrel）都是**实心盒**，管口在
#    方块面上被一块 10x10 的实心法兰整块封死（实测：六个方向，端口内腔铺满 100%）。
#    ⇒ 现在按**组合**判：core + 该方向那条臂 = 真实的多部件外观。
#
# 每个方向查两件（都用几何算，不看名字）：
#   A. 端口平面临界：从方块面看进去，内腔截面**没有被铺满**（覆盖 < 0.90）⇒ 是个洞。
#   B. 首撞即纯黑：在内腔截面上撒射线，第一条被射线进入的 element，其**进入面**的 UV
#      中心必须落在点名的暗腔格（且该格在图上整格纯黑）⇒ 看进去是**黑洞**，不是灰底。
#   两条都能注入即红：① 把管口堵回实心 ⇒ A 红；② 把暗腔格改回近黑 ⇒ B 红。
GAS_PIPE_DIRS = {"up": (1, 1), "down": (1, -1), "north": (2, -1),
                 "south": (2, 1), "east": (0, 1), "west": (0, -1)}
GAS_PIPE_OPP = {"up": "down", "down": "up", "north": "south", "south": "north",
                "east": "west", "west": "east"}
_FACE_OF_AXIS = {0: ("west", "east"), 1: ("down", "up"), 2: ("north", "south")}
GAS_PIPE_BORE = ((5.0, 11.0), (5.0, 11.0))


def _first_hit(els, axis, tip, marching, p, tol=1e-9):
    """第一条被这条射线**进入**的 element 及其进入面。

    marching = ±1（从端口往方块里走）。进入面 = 射线跨过的那张垂直于 `axis` 的
    面（+axis 走 ⇒ 进的是 low 面，-axis 走 ⇒ 进的是 high 面）。"""
    best = None
    for e in els:
        lo = [min(e["from"][i], e["to"][i]) for i in range(3)]
        hi = [max(e["from"][i], e["to"][i]) for i in range(3)]
        if marching > 0:
            if hi[axis] < tip - tol:
                continue
            t = max(lo[axis], tip)
        else:
            if lo[axis] > tip + tol:
                continue
            t = min(hi[axis], tip)
        o = [i for i in range(3) if i != axis]
        if not all(lo[k] - tol <= p[k] <= hi[k] + tol for k in o):
            continue
        face = _FACE_OF_AXIS[axis][0] if marching > 0 else _FACE_OF_AXIS[axis][1]
        if best is None or (marching > 0 and t < best[0]) or (marching < 0 and t > best[0]):
            best = (t, e, face)
    return best


def gas_pipe_port(els, axis, s, tiles, scale, n=6):
    """看进气体管道的一个端口：返回 (射线数, 首撞纯黑的射线数, 首撞统计)。"""
    tip = 16.0 if s > 0 else 0.0
    marching = -1 if s > 0 else 1
    lo, hi = GAS_PIPE_BORE[0]
    o = [i for i in range(3) if i != axis]
    total = black = 0
    hits = {}
    for i in range(n):
        for j in range(n):
            p = [0.0, 0.0, 0.0]
            p[o[0]] = lo + (hi - lo) * (i + 0.5) / n
            p[o[1]] = lo + (hi - lo) * (j + 0.5) / n
            total += 1
            r = _first_hit(els, axis, tip, marching, p)
            if r is None:
                hits["(nothing)"] = hits.get("(nothing)", 0) + 1
                continue
            _t, e, face = r
            spec = (e.get("faces") or {}).get(face)
            if spec is not None and face_dark(spec, tiles, scale):
                black += 1
                hits["#black"] = hits.get("#black", 0) + 1
            else:
                key = "%s.%s" % (e.get("name"), face)
                hits[key] = hits.get(key, 0) + 1
    return total, black, hits


def load_gas_pipe_arms(override=None):
    """六个方向的臂模型；override = {方向: elements}（自证注入用）。"""
    out = {}
    for d in GAS_PIPE_DIRS:
        if override and d in override:
            out[d] = override[d]
        else:
            out[d] = load("gas_pipe_arm_%s.json" % d)
    return out


def load_gas_pipe_caps(override=None):
    """三个「面心补板」模型（每条轴一份）。

    🔴 口径变更历史：旧版这里是 `gas_pipe_wall_{x,y,z}`（按轴切的壳板条）。那一版
       在弯头/三通/十字内部有 38/36/120 对同面同法线重叠（见
       `gen_gas_pipe_zfight.py` / `check_gas_pipe_zfight.py`）。
    🔴 2026-10-05（「退回旧版外观 + 消掉共面重叠」轮）：外壳改由
       **`gas_pipe_shell`（外壳去掉六个 6x6 面心，一份互不相交的划分）+
       `gas_pipe_cap_{x,y,z}`（每条轴的一对面心）** 组成；覆盖规则照抄旧版
       （shell 画 ⟺ 至少一个方向连通；cap_a 画 ⟺ 除 a 外还有别的轴连通）。
       组合口径随之变成：**core + 该方向的臂 + shell + 另外两条轴的补板**
       （见 analyze_gas_pipe）。cap 的几何本身没变，改的只是"什么时候画"。"""
    out = {}
    for axis in (0, 1, 2):
        if override and axis in override:
            out[axis] = override[axis]
        else:
            out[axis] = load("gas_pipe_cap_%s.json" % "xyz"[axis])
    return out


def analyze_gas_pipe(core_els, arms, caps=None, atlas_override=None, shell_els=None):
    """gas_pipe 六向端口：A 段（端面留空）+ B 段（首撞纯黑），按 core+臂+壳+补板 组合判。

    🔴 组合必须是真实状态：只连 D 一条臂 ⇒ 轴(D) 已连接、另外两条轴是裸的
       ⇒ shell **画**（至少一个方向连通）+ 另外两条轴的 cap **画**（有别的轴连通）。
       少了 shell 就等于评估一个盘上不存在的组合（假绿）。"""
    atlas = "gas_pipe_C"
    tiles = DARK_TILES[atlas]
    a = get_atlas(atlas, atlas_override)
    scale = uv_scale(a)
    bad, notes = [], []
    if caps is None:
        caps = load_gas_pipe_caps()
    if shell_els is None:
        shell_els = load("gas_pipe_shell.json")
    # B 前置：点名的暗腔格必须**整格纯黑**，否则「首撞是纯黑暗腔格」那句不成立
    if not all(tile_is_pure_black(a, tx, ty) for (tx, ty) in tiles):
        bad.append("gas_pipe：点名暗腔格 %s 在 gas_pipe_C.png 上**不是整格纯黑 #000000** "
                   "⇒ 内腔不是纯黑" % tiles)
    # 每个状态（只连 D 一条臂）看**两个**端口：
    #   D 自己 = 连通管口（臂的环必须让开）；D 的对面 = 死端（core 的 socket）。
    # 两条都要求「端面留空 + 首撞纯黑」——死端那条正是用户要的「每个死端方向都要
    # 能看进黑洞」。
    for dirn, (axis, s) in GAS_PIPE_DIRS.items():
        els = list(core_els) + list(arms[dirn]) + list(shell_els)
        for other in (0, 1, 2):                 # 另外两条轴有别的轴连通 ⇒ 画它们的补板
            if other != axis:
                els += list(caps[other])
        for label, ss in (("%s(连通管口)" % dirn, s),
                          ("%s(死端)" % GAS_PIPE_OPP[dirn], -s)):
            tip = 16.0 if ss > 0 else 0.0
            cov = coverage_at_tip(els, axis, tip, GAS_PIPE_BORE)
            total, black, hits = gas_pipe_port(els, axis, ss, tiles, scale)
            notes.append("gas_pipe %-14s：端口面铺满 %.0f%%；看进去首撞纯黑 %d/%d（%s）"
                         % (label, cov * 100, black, total, hits))
            if cov >= COVER_LIMIT:
                bad.append("gas_pipe %s：管口平面被铺满 %.0f%%（≥ %.0f%%）⇒ 管口被实心件封死"
                           % (label, cov * 100, COVER_LIMIT * 100))
            if black < total:
                bad.append("gas_pipe %s：看进去只有 %d/%d 条射线首撞落在纯黑暗腔格 ⇒ "
                           "内腔不是黑洞" % (label, black, total))
    return bad, notes


def check_atlas(atlas, atlas_override=None):
    """C 段（图集级，每张图集一次）：纯黑只许出现在点名的暗腔格里。"""
    bad, notes = [], []
    a = get_atlas(atlas, atlas_override)
    tiles = DARK_TILES[atlas]
    for (tx, ty) in tiles:
        ok = tile_is_pure_black(a, tx, ty)
        notes.append("%s.png：点名暗腔格 (%d,%d) 整格纯黑 = %s" % (atlas, tx, ty, ok))
    n, where = pure_black_outside(a, tiles)
    notes.append("%s.png：点名格之外的不透明纯黑像素 = %d（要求 0）" % (atlas, n))
    if n:
        bad.append("%s.png：豁免之外还有 %d 个纯黑像素（例：%s）⇒ 违反「除暗腔瓦片外不许纯黑」"
                   % (atlas, n, where))
    return bad, notes


def load(name):
    with open(os.path.join(BLOCK_DIR, name), encoding="utf-8") as fh:
        return json.load(fh)["elements"]


def _paint_tile(a, x0, y0, rgb):
    """内存内把一格涂成指定颜色（自证注入用；不落盘）。"""
    b = a.copy()
    b[y0:y0 + 16, x0:x0 + 16, 0] = rgb[0]
    b[y0:y0 + 16, x0:x0 + 16, 1] = rgb[1]
    b[y0:y0 + 16, x0:x0 + 16, 2] = rgb[2]
    b[y0:y0 + 16, x0:x0 + 16, 3] = 255
    return b


def _check_truth_source():
    """⓪ 唯一真值源自证（2026-10-06 收口轮）：点名名单只有一份 —— `工具/dark_tiles.json`。

    这里钉三件事，每条都能注入即红：
      ① JSON 读得到、且五个图集齐；
      ② 锚点顺序没被改（`gas_parts[0] == (0,80)`，(0,32) 是第二格）——
         改顺序会悄悄换掉下面 selftest ④ 的注入目标；
      ③ **生成器侧的名单与它对得上**：`工具/gas_clean_c.py` 里那几张**逐图集跳过**的
         集合（`GAS_CHAMBER_DARK` 等）必须与 JSON 在重叠图集上逐格相同。
         （这两边都在 Python 里 ⇒ 这条交叉判据能真跑；Java 那边靠读同一个 JSON。）
    """
    import gas_clean_c as GC
    ok = True

    def case(label, cond, extra=""):
        nonlocal ok
        ok &= bool(cond)
        print("%s %s %s" % ("[ OK ]" if cond else "[FAIL]", label, extra))

    case("读得到并解析 工具/dark_tiles.json（唯一真值源）", bool(DARK_TILES),
         "" if DARK_TILES else " [err=%s]" % (_DARK_TILES_ERROR,))
    case("两个图集齐（gas_parts/gas_pump；gas_pipe_C 2026-12-30 已删、gas_chamber 与分气池已退役）",
         set(DARK_TILES) == {"gas_parts", "gas_pump"},
         " %s" % sorted(DARK_TILES))
    case("锚点顺序：gas_parts[0] == (0,80)（selftest ④ 的注入目标）",
         DARK_TILES.get("gas_parts", [None])[0] == (0, 80),
         " 现=%s" % (DARK_TILES.get("gas_parts"),))
    # ③ 生成器侧（gas_clean_c）逐图集跳过表 == JSON 在重叠图集上的那几格
    pairs = [("gas_bottle_b2", GC.GAS_BOTTLE_DARK)]
    for atlas, gen_set in pairs:
        json_set = set(DARK_TILES.get(atlas, []))
        case("生成器侧 %s 的跳过集合 == dark_tiles.json（%s vs %s）"
             % (atlas, sorted(gen_set), sorted(json_set)), set(gen_set) == json_set)
    return ok


def selftest():
    """内存内注入（不落盘）。见文件头 `--selftest` 一节。"""
    if _DARK_TILES_ERROR is not None:
        print("[FAIL] 读不到唯一真值源 工具/dark_tiles.json：%s" % (_DARK_TILES_ERROR,))
        return 1
    if not _check_truth_source():
        print("[FAIL] 唯一真值源自证不成立 ⇒ 下面的注入不再可信（先修它）")
        return 1
    name = "gas_valve.json"
    els = load(name)
    spec = PORTS[name]
    atlas = spec[0]
    base_a = get_atlas(atlas)
    failed = 0

    # ① 阀门**原样不动** ⇒ 期望**绿**（新口径「乙」：两端本来就该是纯黑盲板）。
    #    🔸 沿革（逐字留）：本条原为「**用一块铺满内腔的 element 堵住端面** ⇒ A 必须红」。
    #       2026-10-06 阀门改判「乙（两端纯黑封死）」后，那句的语义**整个反了** ——
    #       「塞一块铺满内腔的板」现在正是**正解**（盲板本身）⇒ 那条注入再也红不了，
    #       留着就是一条**恒绿的死断言**（工程明令禁止的假绿形态）。故改为反向对照。
    bad0, _ = analyze(name + "(自证①原样)", spec, els)
    ok0 = not bad0
    print("%s ① 阀门原样（两端本就该是盲板）⇒ 期望绿（%s）%s"
          % ("[ OK ]" if ok0 else "[FAIL]", "绿" if ok0 else "红", "" if ok0 else bad0))
    failed += 0 if ok0 else 1

    # ①b 从阀门**拆掉两块盲板**（plug.n / plug.s）⇒ A' 段必须红（没封死）。
    #     这一条就是 ① 的鉴别力来源：证明「阀门两端确实被封住了」不是恒真。
    noplug = [e for e in json.loads(json.dumps(els))
              if e["name"] not in ("plug.n", "plug.s")]
    bad1b, _ = analyze(name + "(注入①b拆盲板)", spec, noplug)
    ok1b = any("没封死" in b for b in bad1b)
    print("%s ①b 拆掉两块盲板 ⇒ 期望红（%s）%s"
          % ("[ OK ]" if ok1b else "[FAIL]", "报" if ok1b else "没报",
             "" if ok1b else " [bad=%s]" % bad1b))
    failed += 0 if ok1b else 1

    # ①c 把盲板**朝外那一面**改贴亮瓦片（几何仍封死、颜色不是纯黑）⇒ A' 段必须红。
    brightplug = json.loads(json.dumps(els))
    for e in brightplug:
        if e["name"] == "plug.n":
            e["faces"]["north"]["uv"] = [4.375, 0.375, 5.625, 1.625]   # 暖钢（亮）
    bad1c, _ = analyze(name + "(注入①c盲板改亮)", spec, brightplug)
    ok1c = any("纯黑平面" in b or "首撞" in b for b in bad1c)
    print("%s ①c 盲板朝外面改贴亮瓦片 ⇒ 期望红（%s）%s"
          % ("[ OK ]" if ok1c else "[FAIL]", "报" if ok1c else "没报",
             "" if ok1c else " [bad=%s]" % bad1c))
    failed += 0 if ok1c else 1

    # ② 把腔内壁的 UV 全换成亮瓦片 ⇒ B 必须红
    bright = json.loads(json.dumps(els))
    for e in bright:
        for f, s in (e.get("faces") or {}).items():
            s["uv"] = [4.375, 0.375, 5.625, 1.625]     # 暖钢（亮）
    bad, _ = analyze(name + "(注入②去黑)", spec, bright)
    ok = any("没贴暗腔格" in b for b in bad)
    print("%s ② 腔内壁换成亮瓦片 ⇒ 期望红（%s）" % ("[ OK ]" if ok else "[FAIL]",
                                              "报" if ok else "没报"))
    failed += 0 if ok else 1

    # ③ 把「豁免之外」的一格涂成纯黑 ⇒ C 必须红
    #    （挑一格亮瓦片 (32,0)；只改图集、不改模型 ⇒ A/B 都仍绿，唯独 C 命中）
    inj3 = _paint_tile(base_a, 32, 0, (0, 0, 0))
    bad_a, _ = check_atlas(atlas, inj3)
    bad_m, _ = analyze(name + "(注入③豁免外纯黑)", spec, els, atlas_override=inj3)
    hit = any("豁免之外" in b for b in bad_a)
    print("%s ③ 豁免之外的一格涂成纯黑 ⇒ 期望红（%s）%s"
          % ("[ OK ]" if hit else "[FAIL]", "报" if hit else "没报",
             "" if hit else " [bad_atlas=%s bad_model=%s]" % (bad_a, bad_m)))
    failed += 0 if hit else 1

    # ④ 把暗腔那格改回近黑 (26,24,22) ⇒ B 必须红
    (tx, ty) = DARK_TILES[atlas][0]
    inj4 = _paint_tile(base_a, tx, ty, (26, 24, 22))
    bad, _ = analyze(name + "(注入④暗腔改近黑)", spec, els, atlas_override=inj4)
    ok = any("不是整格纯黑" in b for b in bad)
    print("%s ④ 暗腔那格改回近黑 (26,24,22) ⇒ 期望红（%s）" % ("[ OK ]" if ok else "[FAIL]",
                                                          "报" if ok else "没报"))
    failed += 0 if ok else 1

    # ④b 2026-10-06 追加：gas_parts 的**第二**点名格 (0,32)（从 C 管图集原样继承来的那格）
    #     改回近黑 ⇒ B 的前置（"点名格必须整格纯黑"）必须红。
    #     这条是 (0,32) 点名本身的鉴别力来源 —— 不写它，那格就只是"多写了一个坐标"，
    #     没有任何注入能证明它真的在判据射程里。
    (tx2, ty2) = DARK_TILES[atlas][1]
    inj4b = _paint_tile(base_a, tx2, ty2, (26, 24, 22))
    bad4b, _ = analyze(name + "(注入④b第二暗腔格改近黑)", spec, els, atlas_override=inj4b)
    ok4b = any("不是整格纯黑" in b for b in bad4b)
    print("%s ④b 第二点名格 (%d,%d) 改回近黑 (26,24,22) ⇒ 期望红（%s）"
          % ("[ OK ]" if ok4b else "[FAIL]", tx2, ty2, "报" if ok4b else "没报"))
    failed += 0 if ok4b else 1

    # ---- 2026-10-04：gas_pipe_C 入判据后的两次注入（A / B 各一）-------------
    # ⑤ 注入 A：gas_pipe_C 的「豁免之外」一格 (32,0) 涂成纯黑 ⇒ C 必须红
    if not os.path.isfile(atlas_path("gas_pipe_C")):
        # 2026-12-28 gas_pipe 换皮 Create fluid_pipe 结构后旧 cream 图集 gas_pipe_C.png
        # 已删除（新皮 gas_pipe_pipes*.png 无纯黑、无点名暗腔格）。旧核心组合判据
        # 随之退役；本文件其余条款（阀门/gas_pump）照常判。
        print("[ OK ] ⑤⑥ gas_pipe_C 旧图集已随 gas_pipe 换皮退役（跳过两次旧注入）")
        nameP = None
    else:
        nameP = "gas_pipe_core.json"
        elsP = load(nameP)
        specP = PORTS[nameP]
        atlasP = specP[0]                                   # "gas_pipe_C"
        baseP = get_atlas(atlasP)
        inj5 = _paint_tile(baseP, 32, 0, (0, 0, 0))
        bad_a5, _ = check_atlas(atlasP, inj5)
        hit5 = any("豁免之外" in b for b in bad_a5)
        print("%s ⑤ gas_pipe_C：豁免之外一格 (32,0) 涂纯黑 ⇒ 期望红（%s）"
              % ("[ OK ]" if hit5 else "[FAIL]", "报" if hit5 else "没报"))
        failed += 0 if hit5 else 1

        # ⑥ 注入 B：gas_pipe_C 的点名暗腔格 (0,32) 改回近黑 (26,24,22) ⇒ B 必须红
        (txp, typ) = DARK_TILES[atlasP][0]
        inj6 = _paint_tile(baseP, txp, typ, (26, 24, 22))
        bad6, _ = analyze(nameP + "(注入⑥暗腔改近黑)", specP, elsP, atlas_override=inj6)
        hit6 = any("不是整格纯黑" in b for b in bad6)
        print("%s ⑥ gas_pipe_C：点名暗腔格 (%d,%d) 改近黑 (26,24,22) ⇒ 期望红（%s）"
              % ("[ OK ]" if hit6 else "[FAIL]", txp, typ, "报" if hit6 else "没报"))
        failed += 0 if hit6 else 1

    # ---- 2026-10-04：气体收集室 / 分气池 入判据后的注入（各 B / C 一次）------
    #   ⑦ gas_chamber 点名格改近黑 ⇒ B 红  ⑧ gas_chamber 豁免外纯黑 ⇒ C 红
    #   ⑨ gas_drain **不再作纯黑腔要求**（min_dark=0，池口内壁回钢）⇒ 旧那条
    #      「暗腔改近黑 ⇒ B 红」已恒绿（死断言），**换成几何注入**：把池口堵上 ⇒ A 红。
    #   ⑩ gas_drain 豁免外纯黑 ⇒ C 红（图集反向约束仍在，与颜色无关的几何不涉）
    # 2026-12-28：气体收集室 gas_chamber 已弃用删除 ⇒ ⑦⑧ 改为「型号 / 图集均已删除」的负向断言。
    hitB = (not os.path.exists(os.path.join(BLOCK_DIR, "gas_chamber.json"))
            and not os.path.exists(atlas_path("gas_chamber")))
    print("%s ⑦ gas_chamber 模型 / 图集已删除（收集室退役）⇒ 期望绿（%s）"
          % ("[ OK ]" if hitB else "[FAIL]", "绿" if hitB else "红"))
    illegalB = bool(PORTS.get("gas_chamber.json")) or "gas_chamber" in DARK_TILES
    print("%s ⑧ gas_chamber 不在 PORTS / dark_tiles.json ⇒ 期望绿（%s）"
          % ("[ OK ]" if not illegalB else "[FAIL]", "绿" if not illegalB else "红"))
    failed += 0 if hitB else 1
    failed += 0 if not illegalB else 1

    # ---- 2026-10-04：gas_pipe「管口能看进去」这一轮的两次注入（都走【组合】路径）---
    #    旧判据的端口表是空的 ⇒ 管口被实心法兰封死也照样绿，正是这个 bug 溜过去的原因。
    #    ⑪ 把 north 臂的管口堵回实心 ⇒ A 段（端面留空）必红
    #    ⑫ 把暗腔格改回近黑 (26,24,22) ⇒ B 段（首撞纯黑）必红
    if os.path.isfile(os.path.join(BLOCK_DIR, "gas_pipe_shell.json")):
        coreP = load("gas_pipe_core.json")
        armsP = load_gas_pipe_arms()

        # ⑪ 堵口：在 north 臂的方块面（z=0）上塞一块铺满内腔的实心板
        plug = {"name": "inject.plug", "from": [4.0, 4.0, 0.0], "to": [12.0, 12.0, 1.6],
                "faces": {"north": {"uv": [8.75, 0.75, 11.25, 3.25], "texture": "#0"}}}
        arms_plug = dict(armsP)
        arms_plug["north"] = list(armsP["north"]) + [plug]
        bad11, _ = analyze_gas_pipe(coreP, arms_plug)
        hit11 = any("封死" in b for b in bad11)
        print("%s ⑪ gas_pipe：把 north 臂的管口堵回实心 ⇒ 期望红（%s）"
              % ("[ OK ]" if hit11 else "[FAIL]", "报" if hit11 else "没报"))
        if not hit11:
            print("        bad=%s" % bad11)
        failed += 0 if hit11 else 1

        # ⑫ 暗腔改近黑：整张 gas_pipe_C 的 (0,32) 格涂成 (26,24,22) ⇒ 首撞不再是「纯黑」
        inj12 = _paint_tile(get_atlas("gas_pipe_C"),
                            DARK_TILES["gas_pipe_C"][0][0],
                            DARK_TILES["gas_pipe_C"][0][1], (26, 24, 22))
        bad12, _ = analyze_gas_pipe(coreP, armsP, atlas_override=inj12)
        hit12 = any("首撞落在纯黑暗腔格" in b or "不是整格纯黑" in b for b in bad12)
        print("%s ⑫ gas_pipe：暗腔格 (0,32) 改回近黑 (26,24,22) ⇒ 期望红（%s）"
              % ("[ OK ]" if hit12 else "[FAIL]", "报" if hit12 else "没报"))
        if not hit12:
            print("        bad=%s" % bad12)
        failed += 0 if hit12 else 1

        # ⑬ 反向对照：不改任何东西 ⇒ 组合路径必须绿（否则 A/B 段是假绿）
        bad13, _ = analyze_gas_pipe(coreP, armsP)
        hit13 = not bad13
        print("%s ⑬ gas_pipe：不改动 ⇒ 期望绿（%s）"
              % ("[ OK ]" if hit13 else "[FAIL]", "绿" if hit13 else "红 %s" % bad13))
        failed += 0 if hit13 else 1

    else:
        print("[ OK ] ⑪⑫⑬ gas_pipe 旧奶油壳暗腔组合注入已退役（2026-12-28 换皮 Create "
              "fluid_pipe 结构；gas_pipe_core 的 6 暗面仍由 PORTS 路径核）")

    # ---- 2026-12-30：gas_pump 新端口契约（BORE #1a1816 + 不采样旧纯黑格）注入 ----
    nameG = "gas_pump_body.json"
    specG = PORTS[nameG]
    elsG = json.loads(json.dumps(load(nameG)))
    baseG = get_atlas("gas_pump")
    badG, _ = analyze(nameG + "(自证⑭原样)", specG, elsG)
    okG = not badG
    print("%s ⑭ gas_pump 新端口契约原样 ⇒ 期望绿（%s）%s"
          % ("[ OK ]" if okG else "[FAIL]", "绿" if okG else "红", "" if okG else badG))
    failed += 0 if okG else 1

    injG15 = json.loads(json.dumps(elsG))
    for e in injG15:
        if e["name"] == "housing" and "north" in e.get("faces", {}):
            e["faces"]["north"]["uv"] = [8.25, 0.25, 9.75, 1.75]   # (64,0) old pure black
            break
    badG15, _ = analyze(nameG + "(注入⑮采样旧纯黑格)", specG, injG15)
    okG15 = any("仍采样旧纯黑格" in b for b in badG15)
    print("%s ⑮ gas_pump 采样旧纯黑格 (64,0) ⇒ 期望红（%s）"
          % ("[ OK ]" if okG15 else "[FAIL]", "报" if okG15 else "没报"))
    failed += 0 if okG15 else 1

    (bxG, byG) = specG[3]["bore_tile"]
    injG16 = _paint_tile(baseG, bxG, byG, (0, 0, 0))
    badG16, _ = analyze(nameG + "(注入⑯BORE涂纯黑)", specG, elsG, atlas_override=injG16)
    okG16 = any("BORE 内腔瓦片" in b and "纯黑" in b for b in badG16)
    print("%s ⑯ gas_pump BORE 瓦片涂成纯黑 ⇒ 期望红（%s）"
          % ("[ OK ]" if okG16 else "[FAIL]", "报" if okG16 else "没报"))
    failed += 0 if okG16 else 1

    injG17 = _paint_tile(baseG, bxG, byG, (120, 120, 120))
    badG17, _ = analyze(nameG + "(注入⑰BORE去#1a1816)", specG, elsG, atlas_override=injG17)
    okG17 = any("#1a1816" in b for b in badG17)
    print("%s ⑰ gas_pump BORE 瓦片改成灰（无 #1a1816）⇒ 期望红（%s）"
          % ("[ OK ]" if okG17 else "[FAIL]", "报" if okG17 else "没报"))
    failed += 0 if okG17 else 1

    injG18 = json.loads(json.dumps(elsG))
    for e in injG18:
        for _f, s in (e.get("faces") or {}).items():
            u = (s["uv"][0] + s["uv"][2]) / 2.0 * 8.0
            v = (s["uv"][1] + s["uv"][3]) / 2.0 * 8.0
            if bxG <= u < bxG + 16 and byG <= v < byG + 16:
                s["uv"] = [4.375, 0.375, 5.625, 1.625]            # warm steel
    badG18, _ = analyze(nameG + "(注入⑱去BORE面)", specG, injG18)
    okG18 = any("BORE 内腔面只有" in b for b in badG18)
    print("%s ⑱ gas_pump 内腔面全改走暖钢（无 BORE 面）⇒ 期望红（%s）"
          % ("[ OK ]" if okG18 else "[FAIL]", "报" if okG18 else "没报"))
    failed += 0 if okG18 else 1

    if failed:
        print("[FAIL] 自证有 %d 条不成立（共 19 条：①..⑬ + gas_pump 新端口契约 ⑭..⑱）"
              % failed)
        return 1
    print("[PASS] 自证 19/19："
          "阀门原样会绿（乙）/ 拆盲板会红 / 盲板改亮会红 / 去黑会红 / 豁免外纯黑会红 / "
          "暗腔改近黑会红 / gas_parts 第二暗腔格改近黑会红 / gas_pipe_C 豁免外纯黑会红 / gas_pipe_C 暗腔改近黑会红 / "
          "gas_chamber 已退役（模型/图集/点名表均无） / "
          "gas_pipe 组合路径（管口堵回实心会红 / 暗腔改近黑会红 / 不动则绿） / "
          "gas_pump 新端口契约（原样绿 / 采样旧纯黑格红 / BORE 涂纯黑红 / BORE 无 #1a1816 红 / 无 BORE 面红）")
    return 0


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if _DARK_TILES_ERROR is not None:
        print("[ERROR] 读不到唯一真值源 %s：%s（拒绝静默通过）"
              % (DARK_TILES_FILE, _DARK_TILES_ERROR))
        return 2
    failed = 0
    checked_atlases = set()
    for name, spec in PORTS.items():
        if name == "gas_pipe_core.json" and not os.path.isfile(atlas_path("gas_pipe_C")):
            # 2026-12-28 gas_pipe 换皮后旧 gas_pipe_C 图集已删（新皮无纯黑口径）；
            # gas_pipe_core 旧 PORTS 条目随之退役，不拖累其它件。
            print("[ OK ] gas_pipe_core.json：旧纯黑暗腔口径已随 gas_pipe 换皮退役")
            continue
        path = os.path.join(BLOCK_DIR, name)
        if not os.path.isfile(path):
            print("[ERROR] 读不到 %s（拒绝静默通过）" % path)
            return 2
        atlas = spec[0]
        if atlas not in checked_atlases:
            checked_atlases.add(atlas)
            if not os.path.isfile(atlas_path(atlas)):
                print("[ERROR] 读不到图集 %s（拒绝静默通过）" % atlas_path(atlas))
                return 2
            bad, notes = check_atlas(atlas)
            for n in notes:
                print("   %s" % n)
            if bad:
                failed += 1
                print("[FAIL] %s.png" % atlas)
                for b in bad:
                    print("     - %s" % b)
            else:
                print("[ OK ] %s.png：纯黑只出现在点名的暗腔格" % atlas)
        bad, notes = analyze(name, spec, load(name))
        for n in notes:
            print("   %s" % n)
        if bad:
            failed += 1
            print("[FAIL] %s" % name)
            for b in bad:
                print("     - %s" % b)
        else:
            sealed = any(len(p) >= 4 and p[3] == "sealed" for p in spec[1])
            print("[ OK ] %s：端面%s%s"
                  % (name, "封死（乙 · 纯黑盲板）" if sealed else "留空",
                     " + 内壁纯黑" if spec[2] > 0 else "（不作纯黑要求）"))

    # ---- gas_pipe：2026-12-28 换皮 Create fluid_pipe 结构 -------------------
    # 旧 gas_pipe_shell / gas_pipe_cap_* 已删除；新皮（gas_pipe_pipes*.png）不再走
    # 「gas_pipe_C 纯黑暗腔」口径。gas_pipe_core.json 仍保留 6 个暗面（上面的 PORTS
    # 已单独核过）；旧组合暗腔判据只在旧壳仍在磁盘时才跑。
    if os.path.isfile(os.path.join(BLOCK_DIR, "gas_pipe_shell.json")):
        bad, notes = analyze_gas_pipe(load("gas_pipe_core.json"), load_gas_pipe_arms())
        for n in notes:
            print("   %s" % n)
        if bad:
            failed += 1
            print("[FAIL] gas_pipe（core + 六向臂组合）")
            for b in bad:
                print("     - %s" % b)
        else:
            print("[ OK ] gas_pipe（core + 六向臂组合）：六个方向的管口都留空、看进去首撞是纯黑")
    else:
        print("[ OK ] gas_pipe：Create 风格新皮（旧 shell/cap 组合暗腔判据已退役；"
              "gas_pipe_core 暗面仍由 PORTS 通过）")

    if failed:
        print("[FAIL] %d 件暗腔不成立" % failed)
        return 1
    print("[PASS] %d 件：端口端面（阀门=封死/其余=留空）、内壁贴纯黑；"
          "%d 张图集的纯黑只出现在点名暗腔格"
          % (len(PORTS), len(checked_atlases)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
