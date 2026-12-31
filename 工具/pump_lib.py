# -*- coding: utf-8 -*-
"""
pump_lib.py -- Gas Pump (gas pump) art library.

ASCII-only source on purpose: this project has been bitten by Python reading
.py files as GBK on Windows. All Chinese text lives in pump_texts.json.

Everything is built ON TOP of the C-version gas pipe / separator family, so the
new machine stays in the exact same visual family:
  * gas_pipe_lib  -> the C tile set (cream enamel jacket, rivet hoops, brass
    trim, burnt-orange tick, steel flanges, glass, gauge, hand wheel...), the
    box / ring / bolt-ring grammar, and above all the C dimensions:
        barrel 8x8 (x/z 4..12), flange 10x10 (3..13), flange depth 1.6
  * sep_lib       -> the 128x128 atlas grown from the C atlas, the octagonal
    vessel sugar (oct_slab / oct_ring / cyl_stack), nozzle_up8 / nozzle_x8,
    sight_port, and the STRESS interface stress_port_x (座/法兰/轴段/端头).
  * gen_pools.make_style -> the 1970s palette (the colour truth source).
  * pool_lib.resolve_faces / build_bbmodel / build_mc_model / png_bytes.

THE POINT OF THIS ROUND -- the hand wheel.
  The user asked for a gas pump whose hand wheel works like the copper valve's
  hand wheel: i.e. the wheel must be a PART THAT CAN BE ROTATED ON ITS OWN, not
  a decoration welded to the shell.  The art round must therefore ship:
    * the wheel as its OWN NAMED PART (group "wheel", elements "wheel.rim.*",
      "wheel.hub"), separate from the shell;
    * an explicit rotation axis (see WHEEL_* constants below): the vertical line
      x = 8, z = 8 (block-local px).  Blockbench group origin is [8,8,8], which
      LIES ON that line, so rotating the group about Y spins exactly about this
      axis -- no origin fix-up needed downstream;
    * proof that the sweep clears the shell: clearance_violations() below checks
      every static element against the wheel's swept cylinder, and gen_gas_pump
      renders the wheel turned to several angles plus a top-down clearance map.

Outputs are pure data. No java, no gradle, no src/ writes, no registration.
"""

import os
import sys
import math
import uuid as _uuid

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_pools as GP
import pool_lib as PL
import gas_pipe_lib as GPL
import gas_clean_c as GC       # 「候选 C」的唯一实现（被 git 跟踪的那一份）
import sep_lib as S

ATLAS = S.ATLAS                      # 128, inherited from the separator round

# ------------------------------------------------------------- new tiles
# sep_lib grew the atlas to 128 and used row v=64 for GAS / LIQ / CREAM_C.
# Rows v=80..127 are still empty, so the pump's tiles go there and NOTHING the
# C pipe or the separator round authored is touched (see the byte-identical
# gate in gen_gas_pump.py).
TILES_NEW = {
    "WHEEL_P": (0, 80),    # hand wheel, seen from above (rim / tyre / spokes / hub)
    "RIM_P":   (16, 80),   # the wheel's rim edge -- charcoal + burnt-orange tyre
    "IRON":    (32, 80),   # dark cast-iron mechanism / panels
    # ---- direction arrows (the 2026-10-04 "make the facing readable" round).
    # The v=96 row was verified EMPTY (no face of any model that samples
    # gas_pump.png touches px x 80..128, y 96..128 -- see
    # 工具/_staging/pump_arrow/survey.py).  Three DEDICATED tiles, one per face;
    # see ARROW_TILES below for why they must NOT be shared.
    "ARROW_HEAD_P": (80, 96),    # cyl.head.north
    "ARROW_HEAD_N": (96, 96),    # cyl.head.south  (mirrored)
    "ARROW_HS_N":   (112, 96),   # housing.south   (mirrored)
    # ---- 反转孪生用的镜像箭头（2026-10-06「转向定方向 ⇒ 机身箭头也要跟着翻」轮）
    # 🔴 为什么需要它：`reversed=true` 时**出气面翻到另一边** ⇒ 机身那三支「往哪泵」的
    #    大 V 若不翻，就与流向牌 / 法兰色码 / 护目镜方位行**四处互相打架**。
    #    三支里只有这一格要新画：另外两支在反转态正好互换（见 REV_ARROW_TILES）——
    #    cyl.head.north 在反转态用 ARROW_HEAD_N、cyl.head.south 用 ARROW_HEAD_P
    #    （两面的 u 轴相反，正是当年 ARROW_TILES 那套「一面对一瓦」的用法）。
    #    本格 = **奶油底 + 尖在高 u 端**（housing.south 在反转态要指 -X = 西）。
    #    落点 (48,96)：该格在 gas_parts / gas_pump 两本图集里都实测为空行
    #    （v=96 行只有分离器那三枚 0/16/32 与气泵那三枚 80/96/112）。
    "ARROW_HS_P":   (48, 96),    # housing.south   (正向版，**反转态**才被采样)
    # ---- PORT MARKS (2026-10-04 "which side is IN and which is OUT" round).
    # The three arrows above mark the MACHINE's flow sense, but the user's
    # actual complaint was that the two REAL sockets (west = in.*, east = out.*)
    # carried no mark at all: both flange rims sampled ONE shared uv rect
    # ([6,0,8,2] = the whole BOLT tile, see gen_gas_pump_assets.PUMP_RIM), so
    # inlet and outlet were pixel-identical.  Two dedicated tiles carry the
    # colour code AND a glyph; see _paint_port_in / _paint_port_out.
    # 🔴 2026-10-06（乙）：那枚字形**不再表达方向**（上一轮是一支 V）—— 现在是
    #    一枚左右镜像恒等的中性徽记；「青 = 进 / 橙 = 出」这一维**一个字没动**。
    "PORT_IN":  (0, 112),    # in.ring*.west  -- muted teal   (IN  = teal)
    "PORT_OUT": (16, 112),   # out.ring*.east -- burnt orange (OUT = orange)
    # ---- FLOW SIGN (2026-10-06「转向定方向」轮，用户拍板的 P3「流向牌」).
    # The plate is ONE 10 x 1.05 px strip on the bonnet's front edge, so the
    # tile is squashed ~16:1 onto the face.  That is why the sign is a SOLID
    # WEDGE and NOT a V: a V's two arms are crushed to nothing by the squash
    # (the same failure the port marks have on the 1 px flange ring), whereas
    # a wedge varies ONLY along u -- the one axis that survives the squash --
    # so "which end is thick" stays readable.
    # TWO tiles, one per direction; the reversed one is the wedge mirrored in
    # u (apex at the opposite end).  They are DEDICATED tiles: this box's
    # north and up faces share one tile on purpose (both map +u -> +X, see
    # ARROW_TILES for the mirroring trap this avoids), and no other face of the
    # model may borrow them.
    "PUMP_SIGN_F": (64, 112),   # forward  : wedge apex at the HIGH-u end (points +u = EAST)
    "PUMP_SIGN_R": (80, 112),   # reversed : mirrored (apex at the LOW-u end = WEST)
    # ---- PORT COVER (2026-10-06「端口法兰 P2」轮).
    # The flange ring's FIVE side faces (its barrel; 1.6 px deep by 10 px long) used
    # to sample the warm-steel shell tile, so the coloured code lived ONLY on the
    # 1 px end-face ring -- invisible from a 3/4 view and completely hidden once a
    # pipe is docked.  Two full-plate tiles in the SAME colour as the two end-face
    # marks make the whole flange read as one painted casting.
    # 🔴 Colours are the family's OWN teal / burnt-orange ramps (GPL.TEAL* /
    #    GPL.ORANGE*), i.e. EXACTLY the plate colours of PORT_IN / PORT_OUT -- no
    #    new hex is invented here (that is this file's headline rule).  The preview
    #    (_pump_candidates.png, candidate "P2") used a brighter invented pair
    #    (0,150,146)/(204,84,16); we deliberately do NOT copy those hexes: the end
    #    face and the five sides must be the SAME material or the flange looks
    #    spray-painted in two coats.
    "PUMP_CIN":  (32, 112),   # inlet  flange barrel -- warm cream + brass band (2026-12-30)
    "PUMP_COUT": (48, 112),   # outlet flange barrel -- warm cream + copper band (2026-12-30)
    # ---- 2026-12-30 "gas pump detail refinement" round: four NEW tiles in empty
    # slots (same empty cells the preview verified), plus BORE = the deep warm
    # charcoal #1a1816 bore tile shared in colour with gas_pipe_pipes_connected.
    # PORT_IN / PORT_OUT / PUMP_CIN / PUMP_COUT / GAUGE are repainted in place.
    "SIGHT":     (80, 0),     # sight glass: brass ring + teal glass + impeller
    "NAMEPLATE": (96, 0),     # brass nameplate
    "VENT":      (112, 0),    # cooling vent grille
    "BORE":      (96, 112),   # deep warm charcoal bore #1a1816 (NOT pure black)
}
# tile -> atlas origin.
# 🔴🔴 2026-10-06「端面标记去方向化（乙）」轮 —— **用户裁定走「乙」**，用户原话：
#   「**(乙) 让端面标记不再假装表达方向（中性符号），方向只靠流向牌 + 色码**」。
#   本表因此**从 3 元组缩回 2 元组**：`tip`（雪佛龙尖在瓦片局部哪一端）这一维**删掉**。
#   🔸 沿革（逐字留）：「彩色圈上的箭头方向」轮本表长这样 ——
#       PORT_MARK_TILES = {"PORT_IN": ((0, 112), +1), "PORT_OUT": ((16, 112), +1)}
#     那一轮的口径 = 「箭头沿 cross(UP, 朝外法向) 指」（西 → +Z、东 → −Z，
#     即「玩家正对法兰时指右手边」）；气泵那两个口**当时就满足**这条，所以两枚 tip 都是 +1。
#   🔸 为什么整支撤掉（与分离器 工具/sep_lib.py 同一条几何事实）：接口面的流向轴恰好
#     **等于端面法向**（in 沿 +X、out 沿 −X），而平面 chevron 的平面里不含法向 ⇒
#     端面在几何上**承载不了**「进出」语义；上一轮那支 V 是「与画面自洽」的一致约定，
#     但它**看起来像在表达方向**。用户复核后判为「假装表达方向」⇒ 撤掉。
#   现在（乙）：端面 = 一枚**中性徽记**（`sep_lib.paint_neutral_badge`：同心圆环 + 圆心
#   铆点），画笔末端再由 `sep_lib.mirror_lock_x` 强制**左右镜像逐像素恒等**
#   ⇒ 「不表达方向」是可判的事实。方向语义只剩两处真值源，判据逐条钉：
#     ① **色码**（本表的板色 PORT_IN 青 / PORT_OUT 橙，以及法兰侧面的 PUMP_CIN/COUT）；
#     ② **流向牌**（SIGN_TILES：正转 → EAST、反转 → WEST，由 blockstate 的 reversed 位选）。
PORT_MARK_TILES = {
    "PORT_IN":  (0, 112),
    "PORT_OUT": (16, 112),
}
#: 2026-10-06「端口法兰 P2」轮：每个口那个「法兰通体」用的**侧面瓦片**。
#  单一真值源 —— 工具/gen_gas_pump_assets.py 的两个 hollow_port(uv_shell=...)
#  与判据（自测第 88 组）都从这里取，谁也别重抄一遍坐标。
PORT_COVER_TILES = {
    "in":  "PUMP_CIN",
    "out": "PUMP_COUT",
}
#: 端面（uv_rim）与侧面（uv_shell）的配对 —— 用来断言「通体同色」这件事。
PORT_MARK_OF_COVER = {"PUMP_CIN": "PORT_IN", "PUMP_COUT": "PORT_OUT"}
# tile -> (atlas origin, wedge apex side in tile-u; +1 = apex at the high-u end)
# SINGLE TRUTH SOURCE for the 2026-10-06 flow sign: the asset generator (which
# writes BOTH the forward and the reversed models) and 工具/check_gas_pump_arrow.py
# both read this table, so the model uv and the shipped PNG cannot drift.
SIGN_TILES = {
    "PUMP_SIGN_F": ((64, 112), +1),   # forward  -> apex points +u -> world EAST
    "PUMP_SIGN_R": ((80, 112), -1),   # reversed -> apex points -u -> world WEST
}
GPL.TILES.update(TILES_NEW)
GPL.TILE_NAME.update({
    "WHEEL_P": "pump hand wheel (top view: rim, burnt-orange tyre, brass spokes)",
    "RIM_P":   "hand wheel rim edge (charcoal + burnt-orange tyre)",
    "IRON":    "dark cast iron (mechanism / recess / panel)",
    "ARROW_HEAD_P": "direction chevron, cylinder head (tip toward +u = world EAST)",
    "ARROW_HEAD_N": "direction chevron, cylinder head (mirrored, tip toward -u = EAST)",
    "ARROW_HS_N":   "direction chevron, housing back (mirrored, tip toward -u = EAST)",
    "ARROW_HS_P":   "direction chevron, housing back, forward-hand (tip +u; used by the reversed twin)",
    "PORT_IN":  "inlet port face: warm-cream flange + brass ring + #1a1816 opening (west flange face)",
    "PORT_OUT": "outlet port face: warm-cream flange + copper ring + #1a1816 opening (east flange face)",
    "PUMP_SIGN_F": "flow sign, forward: cream wedge, apex at the high-u end (points EAST)",
    "PUMP_SIGN_R": "flow sign, reversed: the same wedge mirrored (apex at the low-u end, points WEST)",
    "PUMP_CIN":  "inlet flange rim: warm cream + brass band (side faces of the in.* rings)",
    "PUMP_COUT": "outlet flange rim: warm cream + copper band (side faces of the out.* rings)",
    "SIGHT":     "sight glass: brass ring + teal glass + four-blade impeller",
    "NAMEPLATE": "brass nameplate: rivets + engraved rows",
    "VENT":      "cooling vent grille: steel frame + dark slats",
    "BORE":      "deep warm charcoal bore #1a1816 (matches gas_pipe connected bore)",
})

# --------------------------------------------------------------- 方向箭头
# 🔴🔴 这一轮真正要修的病（上一版候选 A 的致命错，也是本轮的验收核心）：
#   **一块瓦片 != 一个世界方向。** 本工程自己的 uv 语法（pool_render._corners /
#   pool_lib._element_json）里，「贴图 u 增大」在六个面上落到六个**不同**的世界轴：
#       north -> +X    south -> -X    west -> +Z    east -> -Z    up/down -> +X
#   于是**同一个盒子的 north 与 south 两面共用一块瓦片**时，同一支箭头会在北面
#   指东、在南面指西 —— 自相矛盾。cyl.head 的 north / south 恰好就是这一对。
#   ⇒ 每个用到箭头的面各给一块**专用**瓦片；南面那两块把图案水平镜像（尖落在
#     瓦片的**低 u** 端），正好抵消 u 轴反向，三块瓦片合起来指向同一个世界方向。
#
# 为什么画 V（雪佛龙）而不是实心箭头：缸盖正面 42% 的面积被十字头 / 填料压盖 /
#   活塞杆 / 八个缸盖螺栓吃掉（实测覆盖图 工具/_staging/pump_arrow/vis.py）。
#   实心箭头的「杆」正落在被吃掉的位置；V 的两条臂贴着脸的边缘走，正好落在露出
#   来的那圈里 —— 被挡掉中段也仍读得出方向。
ARROW_TILES = {
    # tile -> (atlas origin, tile-local +u 上箭尖的朝向；+1 = 尖在高 u 端)
    "ARROW_HEAD_P": ((80, 96), +1),    # cyl.head.north : u -> +X  => 尖指东
    "ARROW_HEAD_N": ((96, 96), -1),    # cyl.head.south : u -> -X  => 尖指东
    "ARROW_HS_N":   ((112, 96), -1),   # housing.south  : u -> -X  => 尖指东
    "ARROW_HS_P":   ((48, 96), +1),    # housing.south  : u -> -X  => 尖指**西**（反转态用）
}
ARROW_TIP_SIDE = {k: v[1] for k, v in ARROW_TILES.items()}

# ── 2026-10-06「转向定方向 ⇒ 机身箭头也要跟着翻」轮 ──────────────────────────
# 🔴🔴 反转态（`GasPumpBlock.REVERSED`）下**每一条方向表达都要翻**，否则玩家看到的是
#    互相打架的四套读数。前三处（流向牌 / 法兰色码 / 护目镜「方位」行）在
#    P3 与本轮已分别落地；本条补的是**机身那三支烘死的箭头** ——
#    沿革（逐字留）：2026-10-06「转向定方向」轮**刻意没翻**它们，
#    库里的注释原话是「上面三支烘死的箭头画的是正转基准（指东）—— 泵一反转它们就是错的；
#    这块牌是那一位的可动替代」。用户 2026-10-06 看完 S2/P2 之后的那句
#    「彩色圈的箭头注意方向」把这一条重新挑开：**装饰指着反方向同样是错**，
#    而且反转孪生本来就是另开的一份模型（零运行期代价）⇒ 一并翻掉。
#
# (element, face) -> 反转态该采样的瓦片。由 工具/gen_gas_pump_assets.py 的
# `with_rev_marks` 逐面套用；瓦片坐标仍然只有 ARROW_TILES 一处真值源。
REV_ARROW_TILES = {
    ("cyl.head", "north"): "ARROW_HEAD_N",   # u -> +X，要指 -X(西) ⇒ 尖在低 u
    ("cyl.head", "south"): "ARROW_HEAD_P",   # u -> -X，要指 -X(西) ⇒ 尖在高 u
    ("housing", "south"):  "ARROW_HS_P",     # u -> -X，要指 -X(西) ⇒ 尖在高 u
}

# (法兰 element 前缀) -> (端面瓦片, 侧面瓦片) 在**正转基准**下的配对。
# 反转态把两者**整体对调**（对调表由 工具/gen_gas_pump_assets.py 的
# `_rev_port_uv_map` 从本表现推）—— 因为反转时进 / 出气面互换，
# 法兰色码若不跟着换，那句「青=进 / 橙=出」在反转机上就是**假读数**。
FORWARD_PORT_TILES = {"in": ("PORT_IN", "PUMP_CIN"), "out": ("PORT_OUT", "PUMP_COUT")}

# palette read straight from the family (no restated hex)
CREAM_HI = GPL.CREAM_HI
CREAM = GPL.CREAM
CREAM_MID = GPL.CREAM_MID
CREAM_LO = GPL.CREAM_LO
CREAM_DEEP = (162, 154, 134, 255)      # one-step deeper cream (new port flanges, 2026-12-30)
# Deep warm charcoal bore: the exact colour of gas_pipe_pipes_connected.png's
# connected bore (#1a1816, (26,24,22)) -- NOT pure black.
DARK_IN = (26, 24, 22, 255)
DARK_IN_HI = (30, 28, 25, 255)
CHAR_HI = GPL.CHAR_HI
CHAR = GPL.CHAR
CHAR_DEEP = GPL.CHAR_DEEP
ORANGE = GPL.ORANGE
ORANGE_LO = GPL.ORANGE_LO
BRASS_HI = GPL.BRASS_HI
BRASS = GPL.BRASS
BRASS_LO = GPL.BRASS_LO
BRASS_DK = GPL.BRASS_DK
STEEL_HI = GPL.STEEL_HI
STEEL = GPL.STEEL
STEEL_LO = GPL.STEEL_LO
STEEL_DEEP = GPL.STEEL_DEEP
RED = GPL.RED


# ------------------------------------------------------------- tile painters
def _paint_iron(im, key):
    """Cast-iron machine body. Warm charcoal (the family's CHAR ramp), a cast
    seam top and bottom, deterministic dither, four bolt pads -- never a pure
    black outline, never random noise."""
    GPL._fill(im, key, CHAR)
    GPL._row(im, key, 0, CHAR_HI)
    GPL._row(im, key, 1, CHAR_HI)
    GPL._row(im, key, 13, CHAR_DEEP)
    GPL._row(im, key, 14, CHAR_DEEP)
    GPL._row(im, key, 15, CHAR_DEEP)
    GPL._col(im, key, 0, CHAR_HI)
    GPL._col(im, key, 15, CHAR_DEEP)
    GPL._dither(im, key, 0, 2, 16, 11, CHAR, CHAR_DEEP, 4)
    GPL._dash(im, key, 0, 4, 16, 2, CHAR_HI, period=6)
    GPL._dash(im, key, 0, 9, 16, 2, STEEL_LO, period=7, offset=1)
    for (rx, ry) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        GPL._fill(im, key, STEEL_LO, rx, ry, 2, 2)


def _paint_rim_p(im, key):
    """The wheel's rim edge. The wheel boxes are only 1.2 px tall, so a side
    face samples ONE row of this tile -- that row (v=7) is the tyre, so the
    wheel's whole circumference reads as a burnt-orange tyre, exactly like the
    C pipe's own WHEEL tile."""
    GPL._fill(im, key, CHAR_DEEP)
    GPL._row(im, key, 0, CHAR_HI)
    GPL._row(im, key, 1, CHAR_HI)
    for y in (6, 7, 8):
        GPL._row(im, key, y, ORANGE if y != 8 else ORANGE_LO)
    GPL._row(im, key, 13, CHAR)
    GPL._row(im, key, 14, CHAR_DEEP)
    GPL._dash(im, key, 0, 10, 16, 2, CHAR, period=6)
    GPL._col(im, key, 0, CHAR_HI)
    GPL._col(im, key, 15, CHAR_DEEP)


def _paint_wheel_p(im, key):
    """The hand wheel, top view, centred on (8,8) with a 4.05 px rim so it sits
    inside the octagonal plate's inradius. Same language as the C pipe's WHEEL
    tile: charcoal rim, burnt-orange tyre, four brass spokes at 45 deg, brass
    hub. Drawn with deterministic rules only (no random speckle)."""
    cx, cy = 8.0, 8.0
    R_OUT, R_TYRE_IN = 4.05, 2.95
    for j in range(16):
        for i in range(16):
            r = math.hypot(i + 0.5 - cx, j + 0.5 - cy)
            if r > R_OUT:
                GPL._px(im, key, i, j, CHAR_DEEP)          # outside the wheel
            elif r > R_OUT - 0.55:
                GPL._px(im, key, i, j, CHAR_HI)            # outer rim lip
            elif r > R_TYRE_IN:
                # the wide burnt-orange tyre -- this is what makes it read as a
                # wheel (and it matches the C pipe's own WHEEL tile ingredient)
                GPL._px(im, key, i, j, ORANGE if r > R_TYRE_IN + 0.35 else ORANGE_LO)
            else:
                GPL._px(im, key, i, j, CHAR_DEEP)          # dark web between spokes
    # four brass spokes at 45/135/225/315, hub out to the tyre
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        t = 1.0
        while t <= 2.9:
            x = int(round(cx + t * math.cos(a) - 0.5))
            y = int(round(cy + t * math.sin(a) - 0.5))
            GPL._px(im, key, x, y, BRASS)
            GPL._px(im, key, x, min(15, y + 1), BRASS_LO)
            t += 0.5
    # brass hub + a dark centre bore
    for j in range(16):
        for i in range(16):
            r = math.hypot(i + 0.5 - cx, j + 0.5 - cy)
            if r <= 1.5:
                GPL._px(im, key, i, j, BRASS if r > 0.8 else BRASS_HI)
            if r <= 0.55:
                GPL._px(im, key, i, j, CHAR_DEEP)
    GPL._fill(im, key, BRASS_LO, 7, 7, 2, 2)


GPL.PAINTERS.update({"WHEEL_P": _paint_wheel_p, "RIM_P": _paint_rim_p,
                     "IRON": _paint_iron})


# ------------------------------------------------------- direction-arrow art
# 🔸 沿革（2026-11-21）：机身三支箭头原为「一支大 V（雪佛龙）」。用户看后原话
#    「你的箭头能不能是这个形状的 →」⇒ 新形状 = **2px 箭杆 + 实心三角头**。
#    方向仍由 ARROW_TIP_SIDE 决定（d = +1 指 +u，-1 指 -u），镜像孪生零额外代码。
#    旧 `_chevron` 已删除；它当年的理由仍成立并保留在这里：
#      · 缸盖正面 42% 面积被十字头 / 填料压盖 / 活塞杆 / 八个螺栓吃掉
#        （实测覆盖图 工具/_staging/pump_arrow/vis.py）；
#      · 所以箭头不能太粗 —— 新箭头最宽 6px，仍落在露出的中带上；
#      · 每列必须是一段**连续**的 texel，不能有孤立像素
#        （工程闸 iso <= 0.0664 把「8 邻域里没有同色」算作孤立）。
#    🔴 判据同步：`工具/check_gas_pump_arrow.py` 的 `apex_side` 已改成形状自适应
#    （同时认雪佛龙与实心箭头）；改画法必须同时跑 `--inject-all`。
def _solid_arrow(im, key, d, col):
    """One 2px shaft + a 4-column solid head; d=+1 points to +u, d=-1 to -u."""
    shaft_from, shaft_to = (2, 10) if d > 0 else (5, 13)
    for x in range(shaft_from, shaft_to + 1):
        GPL._px(im, key, x, 7, col)
        GPL._px(im, key, x, 8, col)
    # 4 列实心三角：**根部宽（贴近箭杆）、尖端窄**。
    # 🔴 方向别写反：d>0 时根部在 x=10、尖在 x=13；d<0 时根部在 x=5、尖在 x=2。
    #    半高 2/2/1/0 从根部到尖端递减（行 7..8 永远有 2px）。
    for k, half in enumerate((2, 2, 1, 0)):
        x = (10 + k) if d > 0 else (5 - k)
        for y in range(7 - half, 8 + half + 1):
            GPL._px(im, key, x, y, col)


def _paint_arrow(im, key):
    """A clean ``→`` on a family plate -- the pump's facing sign.

    2026-11-21 user request: 「你的箭头能不能是这个形状的 →」.
    Shape = 2 px shaft + solid 4-column head, 6 px tall at the widest point.
    It is deliberately not thicker: the cylinder-head face is 42% covered by
    the crosshead / packing gland / piston rod / eight bolts, and a fatter
    arrow would disappear behind them (see the 沿革 above).

    The plate keeps each face's own material so the machine's look does not
    change where the sign is not: the two cylinder-head tiles get the same warm
    charcoal the head already sampled (IRON), the housing tile gets the seamless
    cream of CREAM_C.  Only the burnt-orange arrow is new (and ORANGE is the
    family's own warning colour, already on the pipe's bands).

    ARROW_TIP_SIDE decides which way the tip points in the tile's own +u axis;
    the mirrored variants therefore need no second drawing routine.
    """
    d = ARROW_TIP_SIDE[key]
    # 🔴 2026-10-06：housing 那两面（正 / 反两支）都走**无缝奶油**（housing 是 CREAM_C
    #    浇铸件），缸盖那两面走铸铁 —— 「板子的料跟着它所在的面」这条规矩一个字没改，
    #    只是反转变体多了一支 housing 的瓦片（ARROW_HS_P）。
    if key in ("ARROW_HS_N", "ARROW_HS_P"):
        base, edge, mid = CREAM, CREAM_LO, CREAM_MID          # seamless cream (CREAM_C)
    else:
        base, edge, mid = CHAR, CHAR_HI, CHAR_DEEP            # cast iron (IRON)
    GPL._fill(im, key, base)
    GPL._frame(im, key, 0, 0, 16, 16, edge)      # 1 px outer rule: reads as a PLATE
    GPL._frame(im, key, 1, 1, 14, 14, mid)       # inset seam, same language as IRON
    _solid_arrow(im, key, d, ORANGE)


GPL.PAINTERS.update({"ARROW_HEAD_P": _paint_arrow, "ARROW_HEAD_N": _paint_arrow,
                     "ARROW_HS_N": _paint_arrow, "ARROW_HS_P": _paint_arrow})


# ------------------------------------------------------ the two PORT MARKS
# 🔴🔴 WHY A SECOND PAIR OF TILES (the user's actual complaint).
# The three chevrons above answer "which way does this machine pump"; they do
# NOT answer "which of these two sockets is the inlet".  Both sockets' outward
# flange rims used to sample the SAME uv rect, so they were pixel-identical --
# no amount of staring at them could tell in from out.
# The mark is therefore carried by COLOUR (the parent's own suggestion):
#   IN  = muted teal   (hue ~180, cool)
#   OUT = burnt orange (hue ~24,  warm, the family's own warning colour)
# Teal vs orange are near-complementary (~156 deg apart), so the two marks stay
# distinguishable when the glyph itself is unreadable: at night, at range, or
# in a screenshot -- which is exactly the failure the user reported.
# The plate keeps the family's plate grammar (2 lit rows, shadow rows, dither),
# so it reads as a bolted-on tag of the same family, not a sticker.
#
# 🔴 2026-10-06（乙）：这句「when the **chevron** itself is unreadable」里的 chevron
#    已经没有了 —— **色码现在不是"字形读不出时的退路"，而是唯一的方向真值源**
#    （另一处是流向牌）。端面上的字形换成左右镜像恒等的中性徽记（见 _paint_port_in
#    的沿革）。本段的其余每一句都仍然成立，逐字保留。
TEAL_HI = GPL.TEAL_HI
TEAL = GPL.TEAL
TEAL_LO = GPL.TEAL_LO
TEAL_DK = GPL.TEAL_DK
ORANGE_HI = GPL.ORANGE_HI
ORANGE_DK = GPL.ORANGE_DK
MARK_PEN = GPL.CREAM_HI             # (242,238,227) -- the badge paint (was: the chevron paint)


def _plate(im, key, base, hi, lo, dk):
    """A plate in the family's own shading grammar: 2 lit rows, base body with
    an ordered dither, 3 shadow rows at the bottom, a dark right column.  Only
    4 opaque colours + the badge paint => the per-tile colour budget (<= 8,
    asserted by gen_gas_pump.metrics) holds with room to spare.

    ⚠️ 端面那两块（PORT_IN / PORT_OUT）在本函数之后还要过 `sep_lib.mirror_lock_x`
       —— 它会把这里的「右列暗」抹成「左列亮」的镜像，**这是刻意的**：端面标记
       必须左右镜像恒等（用户裁定乙）。侧面那两块（PUMP_CIN / PUMP_COUT）不过那道
       收口，本族的受光语法原样保留。"""
    GPL._fill(im, key, base)
    GPL._row(im, key, 0, hi)
    GPL._row(im, key, 1, hi)
    GPL._row(im, key, 13, lo)
    GPL._row(im, key, 14, dk)
    GPL._row(im, key, 15, dk)
    GPL._col(im, key, 0, lo)
    GPL._col(im, key, 15, dk)
    GPL._dither(im, key, 0, 2, 16, 8, base, lo, 4)
    GPL._dash(im, key, 0, 10, 16, 3, hi, period=6)


def _paint_port_face_tile(im, key, acc_hi, acc, acc_lo):
    """2026-12-30 现行框架端口端面（10x10 法兰面，1 模型 px = 1 texel，画在 3..13 区）：
    暖瓷外边框 + 黄铜(进)/紫铜(出)压环 + 深暖炭开口 #1a1816。<=8 色；左右镜像恒等
    （check_gas_pump_arrow B3 / tile_mirror_ok 口径）。3..13 之外为暖瓷底（不被采样）。"""
    u0, v0 = GPL.TILES[key]
    tile = Image.new("RGBA", (16, 16), CREAM_MID)
    px = tile.load()
    for y in range(3, 13):
        for x in range(3, 13):
            k = min(x - 3, 12 - x, y - 3, 12 - y)        # 0=边框 1=压环 >=2 开口
            if k == 0:
                c = CREAM_HI if y == 3 else (CREAM_MID if y == 12 else CREAM)
            elif k == 1:
                c = acc_hi if y == 4 else (acc_lo if y == 11 else acc)
            elif k == 2:
                c = CHAR_DEEP
            else:
                c = DARK_IN
            px[x, y] = c
    im.paste(tile, (u0, v0))


def _paint_port_in(im, key):
    """2026-12-30：现行框架样式 —— 暖瓷 10x10 法兰 + 黄铜压环 + 深暖炭开口 #1a1816。
    黄铜=进 / 紫铜=出（取代旧青/橙染色环）。"""
    _paint_port_face_tile(im, key, BRASS_HI, BRASS, BRASS_LO)


def _paint_port_out(im, key):
    """2026-12-30：现行框架样式 —— 暖瓷 10x10 法兰 + 紫铜压环 + 深暖炭开口 #1a1816。"""
    _paint_port_face_tile(im, key, ORANGE_HI, ORANGE, ORANGE_LO)


GPL.PAINTERS.update({"PORT_IN": _paint_port_in, "PORT_OUT": _paint_port_out})


# ------------------------------------------------------ the two PORT COVERS
# 🔴 2026-10-06「端口法兰 P2」轮。用户拍板走 P2：**法兰通体上端口色（含 5 个侧面）**,
#    出气法兰外径 3..13 -> 2..14（口径也成了一个区分手段）。
#    这两张瓦片 = **和端面标记同一块料**的纯板子（端面那块带雪佛龙，这两块不带：
#    侧面只有 1.6 px 宽的一条，画什么都读不出来 —— 与分离器法兰环上「V 被压成
#    0 像素」是同一个病）。它们只负责**颜色**，而颜色正是「夜里 / 远了 / 接管之后」
#    仍然读得出来的一维（见 _paint_port_in 的说明）。
def _paint_port_rim_tile(im, key, acc_hi, acc, acc_lo):
    """2026-12-30：法兰外缘（厚度方向 1.6px）的侧面瓦片：暖瓷 + 一道黄铜/紫铜压带（8 色）。"""
    u0, v0 = GPL.TILES[key]
    tile = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    px = tile.load()
    cols = {0: CREAM_DEEP, 1: CREAM_LO, 2: CREAM_HI, 3: CREAM, 4: CREAM_HI, 5: CREAM,
            6: CREAM_MID, 7: acc_hi, 8: acc, 9: acc_lo, 10: CREAM_MID, 11: CREAM,
            12: CREAM_MID, 13: CREAM_LO, 14: CREAM_LO, 15: CREAM_DEEP}
    for y in range(16):
        for x in range(16):
            c = cols[x]
            if y in (0, 15):
                c = CREAM_DEEP if x in (0, 15) else (CREAM_LO if c in (CREAM_HI, CREAM) else c)
            px[x, y] = c
    im.paste(tile, (u0, v0))


def _paint_cover_in(im, key):
    """2026-12-30：进气法兰侧面 —— 暖瓷 + 黄铜压带。"""
    _paint_port_rim_tile(im, key, BRASS_HI, BRASS, BRASS_LO)


def _paint_cover_out(im, key):
    """2026-12-30：出气法兰侧面 —— 暖瓷 + 紫铜压带。"""
    _paint_port_rim_tile(im, key, ORANGE_HI, ORANGE, ORANGE_LO)


GPL.PAINTERS.update({"PUMP_CIN": _paint_cover_in, "PUMP_COUT": _paint_cover_out})


# -------------------------------------------- 2026-12-30 new detail tiles + bore
def _paint_bore_tile(im, key):
    """Deep warm charcoal bore (#1a1816, same as gas_pipe connected bore; NOT pure
    black) with a 3-colour dark bevel frame."""
    u0, v0 = GPL.TILES[key]
    tile = Image.new("RGBA", (16, 16), DARK_IN)
    px = tile.load()
    for i in range(16):
        for (x, y) in ((i, 0), (i, 15), (0, i), (15, i)):
            px[x, y] = CHAR_DEEP
    for i in range(2, 14):
        for (x, y) in ((i, 2), (i, 13), (2, i), (13, i)):
            px[x, y] = DARK_IN_HI
    im.paste(tile, (u0, v0))


def _paint_sight(im, key):
    """SIGHT -- sight glass: brass ring + teal glass + four-blade brass impeller."""
    u0, v0 = GPL.TILES[key]
    tile = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = tile.load()
    for i in range(16):
        for (x, y) in ((i, 0), (i, 15), (0, i), (15, i)):
            px[x, y] = BRASS if i not in (0, 15) else BRASS_LO
    for (x, y) in ((0, 0), (15, 0), (0, 15), (15, 15)):
        px[x, y] = BRASS_DK
    for i in range(1, 15):
        for (x, y) in ((i, 1), (1, i)):
            px[x, y] = BRASS_HI
        for (x, y) in ((i, 14), (14, i)):
            px[x, y] = BRASS_DK
    for y in range(2, 14):
        for x in range(2, 14):
            px[x, y] = TEAL_DK
    for x in range(2, 8):
        px[x, 2] = TEAL_LO
    for x in range(9, 12):
        px[x, 12] = TEAL_LO
    for y in range(2, 14):
        for x in range(2, 14):
            dx, dy = x - 7.5, y - 7.5
            adx, ady = abs(dx), abs(dy)
            if abs(adx - ady) <= 1.0 and 1.2 <= adx + ady <= 9.9:
                if dx * dy > 0:
                    px[x, y] = BRASS_HI if dx < 0 else BRASS
                else:
                    px[x, y] = BRASS if dx < 0 else BRASS_LO
    for y in range(7, 9):
        for x in range(7, 9):
            px[x, y] = CREAM_HI
    px[7, 7] = BRASS_HI
    px[8, 8] = BRASS_LO
    px[4, 4] = TEAL_HI
    px[5, 4] = TEAL_HI
    im.paste(tile, (u0, v0))


def _paint_nameplate(im, key):
    """NAMEPLATE -- brass nameplate: dark border, highlight, 4 rivets, 3 engraved rows."""
    u0, v0 = GPL.TILES[key]
    tile = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = tile.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = BRASS
    for x in range(16):
        px[x, 0] = BRASS_DK
        px[x, 15] = BRASS_DK
    for y in range(16):
        px[0, y] = BRASS_DK
        px[15, y] = BRASS_DK
    for x in range(1, 15):
        px[x, 1] = BRASS_HI
    for x in range(1, 15):
        px[x, 13] = BRASS_LO
        px[x, 14] = BRASS_LO
    for (x, y) in ((2, 2), (13, 2), (2, 12), (13, 12)):
        px[x, y] = BRASS_HI
        px[x, 3 if y == 2 else 11] = BRASS_LO

    def dash_row(y, x0, x1):
        x = x0
        while x <= x1:
            px[x, y] = CHAR_DEEP
            if x + 1 <= x1:
                px[x + 1, y] = CHAR_DEEP
            x += 3

    dash_row(5, 3, 11)
    dash_row(7, 4, 12)
    dash_row(9, 3, 12)
    for x in range(3, 13):
        px[x, 11] = BRASS_DK
    im.paste(tile, (u0, v0))


def _paint_vent(im, key):
    """VENT -- cooling vent grille: steel frame + four dark slats."""
    u0, v0 = GPL.TILES[key]
    tile = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = tile.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = STEEL_LO
    for x in range(1, 15):
        px[x, 0] = STEEL
        px[x, 1] = STEEL_HI
        px[x, 14] = STEEL_LO
        px[x, 15] = STEEL_DEEP
    for y in range(1, 15):
        px[0, y] = STEEL
        px[1, y] = STEEL_HI
        px[14, y] = STEEL_LO
        px[15, y] = STEEL_DEEP
    for y in (3, 4, 8, 9, 12, 13):
        for x in range(2, 14):
            px[x, y] = CHAR_DEEP if y in (4, 9, 13) else CHAR
    for y in (2, 6, 7, 11):
        for x in range(2, 14):
            px[x, y] = STEEL_HI if y == 2 else STEEL
    im.paste(tile, (u0, v0))


def _paint_gauge(im, key):
    """GAUGE -- repainted clear dial (brass frame, cream face, ticks, needle, red zone)."""
    u0, v0 = GPL.TILES[key]
    tile = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = tile.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = BRASS
    for x in range(16):
        px[x, 0] = BRASS_HI
        px[x, 1] = BRASS_HI
        px[x, 14] = BRASS_LO
        px[x, 15] = BRASS_DK
    for y in range(16):
        px[0, y] = BRASS_HI
        px[15, y] = BRASS_DK
    for y in range(2, 14):
        for x in range(2, 14):
            px[x, y] = CREAM_HI
    for x in range(2, 14):
        px[x, 13] = CREAM_LO
        px[x, 2] = CREAM
    for (x, y) in ((7, 3), (8, 3), (4, 4), (5, 4), (10, 4), (11, 4),
                   (3, 6), (3, 7), (12, 6), (12, 7)):
        px[x, y] = CHAR
    for (x, y) in ((7, 8), (8, 7), (9, 6), (10, 5), (11, 4)):
        px[x, y] = CHAR_DEEP
    px[7, 8] = BRASS_DK
    px[12, 9] = RED
    px[11, 10] = RED
    px[3, 3] = CREAM
    px[4, 3] = CREAM
    im.paste(tile, (u0, v0))


GPL.PAINTERS.update({
    "SIGHT": _paint_sight, "NAMEPLATE": _paint_nameplate,
    "VENT": _paint_vent, "BORE": _paint_bore_tile, "GAUGE": _paint_gauge,
})


def port_cover_uv(key):
    """法兰侧面瓦片（PUMP_CIN / PUMP_COUT）的整格 uv —— 与 port_mark_uv 同一口径、
    同一真值源（TILES_NEW）；工具/gen_gas_pump_assets.py 的 hollow_port(uv_shell=...)
    只许从这里取。"""
    return port_mark_uv(key)


# ------------------------------------------------------ the FLOW SIGN plate
# 🔴 2026-10-06「转向定方向」轮（用户拍板的 P3「流向牌」）。形态取自
#    预览/气体流向标识/_pump_flow_sign.png：机盖前缘一条**深底 + 奶油楔子**的牌子。
#    牌的两态**不在这里选** —— 由 blockstate 的 reversed 位选两套模型
#    （见 工具/gen_gas_pump_assets.py + 工具/pump_lib.flow_sign）；本库只画那两张瓦片。
#    配色一律取本族现成的档（本库头部的规矩：不许另写死一个 hex）。
SIGN_BASE = GPL.CHAR_DEEP     # 牌底（本族最暗的一档；批准稿那版 (30,28,26) 同观感）
SIGN_EDGE = GPL.CHAR_HI       # 外圈亮边（与 IRON 瓦片同一套「板子」语法）
SIGN_INK = GPL.CREAM_HI       # 楔子：奶油笔（与两个端口标识同一支笔）


def _sign_tile(im, key, d):
    """Flow-sign plate: a dark strip carrying ONE solid creamy wedge whose
    apex sits at the ``+u`` end (``d=+1``) or at the ``-u`` end (``d=-1``).

    🔴 WHY A WEDGE, NOT A CHEVRON -- the same reason the port marks carry no
    readable direction: the plate is a 10 x 1.05 px strip, so the tile is
    squashed ~16:1 onto the face and a V's two arms are crushed to nothing.
    A wedge varies ONLY along u -- the one axis the squash leaves alone --
    so "which end is thick" survives at any viewing angle.

    The wedge is UNIFORM along v on purpose: the box's ``up`` face (v -> +Z)
    and its ``north`` face (v -> -Y) therefore show the SAME glyph, and u maps
    to +X on BOTH of them (工具/pool_render._corners) -- so a single tile is
    correct for both hands, exactly like ARROW_TILES' per-face mirroring rule
    (here no mirroring is needed because the two faces already agree on u)."""
    GPL._fill(im, key, SIGN_BASE)
    GPL._frame(im, key, 0, 0, 16, 16, SIGN_EDGE)
    for x in range(2, 14):
        t = (x - 2) / 11.0 if d > 0 else (13 - x) / 11.0   # 1 at the tail -> 0 at the apex
        h = max(0.6, 5.4 * (1.0 - t))
        for y in range(int(round(8 - h)), int(round(8 + h))):
            if 2 <= y <= 13:
                GPL._px(im, key, x, y, SIGN_INK)


def _paint_sign_f(im, key):
    _sign_tile(im, key, +1)


def _paint_sign_r(im, key):
    _sign_tile(im, key, -1)


GPL.PAINTERS.update({"PUMP_SIGN_F": _paint_sign_f, "PUMP_SIGN_R": _paint_sign_r})


def sign_uv(key):
    """The MC uv rect (0..16 space) that covers the WHOLE 16x16 flow-sign tile
    ``key`` -- the SINGLE TRUTH SOURCE the asset generator derives both the
    forward and the reversed models' uv from (never restated there)."""
    u0, v0 = TILES_NEW[key]
    s = ATLAS / 16.0
    return [round(u0 / s, 4), round(v0 / s, 4),
            round((u0 + GPL.TS) / s, 4), round((v0 + GPL.TS) / s, 4)]


def tile_uv16(key):
    """瓦片 -> 整格的 **0..16 模型 uv** 矩形 —— 对 `TILES_NEW` 里**任意**一格都成立。

    🔴 2026-10-06「反转孪生」轮新增：机身那三支箭头瓦片原先**没有**取 uv 的公开入口
       （它们只经 `_arrow_face` 在几何装配期写进模型），而反转孪生必须能**事后**
       把某个面改指到另一格 ⇒ 补这一个通用入口。算式与 `port_mark_uv` / `sign_uv`
       逐字相同（atlas px / 8），**不是第二套口径**。
    """
    u0, v0 = TILES_NEW[key]
    s = ATLAS / 16.0
    return [round(u0 / s, 4), round(v0 / s, 4),
            round((u0 + GPL.TS) / s, 4), round((v0 + GPL.TS) / s, 4)]


#: the flow sign box (authored px).  Position is MEASURED, every face of it was
#: found by collision (see the report):
#:   * bottom 12.75 > the bonnet's top (``cap`` is de-coplanar'd up to 12.65);
#:   * z 2.3 .. 3.35 clears the tie rods (z <= 2.2) and the hand wheel's rim
#:     (which starts at z = 8 - 4.6 = 3.4);
#:   * top 13.75 stays under the hand wheel's swept band (y >= 13.8).
FLOW_SIGN_BOX = ((3.0, 12.75, 2.3), (13.0, 13.75, 3.35))
FLOW_SIGN_NAME = "flow.sign"


def flow_sign(E, grp, tile="PUMP_SIGN_F"):
    """Append the flow-sign plate as a NAMED static element.

    Both faces that can carry a glyph (``up`` / ``north``) sample the WHOLE
    tile; the other four are omitted here and either culled or left bare by
    ``pool_lib.resolve_faces`` (a 1 px edge face cannot show anything anyway).

    🔴 The element is named ``flow.sign`` on purpose -- 工具/gen_gas_pump_assets.py
    finds the reversed twin by THIS NAME and rewrites its uv to ``PUMP_SIGN_R``,
    so the two states cannot silently lose their sign."""
    (x0, y0, z0), (x1, y1, z1) = FLOW_SIGN_BOX
    u0, v0 = GPL.TILES[tile]
    rect = (u0, v0, u0 + GPL.TS, v0 + GPL.TS)
    E.append(dict(name=FLOW_SIGN_NAME, group=grp,
                  frm=(float(x0), float(y0), float(z0)),
                  to=(float(x1), float(y1), float(z1)),
                  faces={"up": (tile, rect, 0), "north": (tile, rect, 0)}))


def port_mark_uv(key):
    """The MC uv rect (0..16 space) that covers the WHOLE 16x16 tile `key`.
    MC uv -> atlas px is px = uv * ATLAS / 16, so uv = px * 16 / ATLAS; ATLAS is
    128 here, i.e. 8 px per uv unit.  Single truth source for the asset
    generator (工具/gen_gas_pump_assets.py) -- the model uv is derived from
    TILES_NEW, never restated."""
    u0, v0 = TILES_NEW[key]
    s = ATLAS / 16.0
    return [round(u0 / s, 4), round(v0 / s, 4),
            round((u0 + GPL.TS) / s, 4), round((v0 + GPL.TS) / s, 4)]


def _arrow_face(E, name, face, tile):
    """Point one face of one element at a whole direction-arrow tile.

    This ONLY rewrites the face's uv rect -- from/to (the outline / the
    collision boxes) are untouched.  The rect is the WHOLE 16x16 tile so the
    chevron is magnified onto the face (x1.6 on the 10x10 head, x1.33 on the
    12x11 housing) and fills it edge to edge."""
    u0, v0 = TILES_NEW[tile]
    for e in E:
        if e["name"] == name:
            e["faces"][face] = (tile, (u0, v0, u0 + 16, v0 + 16), 0)
            return
    raise KeyError("no element named %r to carry the direction arrow" % name)


# ==================================================================== 干净化
# 🔴 2026-10-06「贴图走候选 C」轮 —— 用户拍板：**气泵这一族的贴图改走候选 C
#    「我们自己的干净语法」**（预览/气体网络干净化/_候选贴图/C 那一列）。
#    （沿革：候选 C 最早只活在那两个**未被 git 跟踪**的预览脚本里 ——
#      预览/气体网络干净化/_工具/transforms.py 的 _f_C + 预览/贴图干净化/_工具/texlib.py。）
#
#    🔴🔴 **算法本体不在本文件里，也不在 gas_pipe_lib 里** —— 2026-10-06 同日
#    它被抽成**被 git 跟踪的唯一实现** `工具/gas_clean_c.py`（`GC.clean_image`；
#    预览树那两个 `_工具` 目录实测**未被 git 跟踪**，生成器不能依赖会被清理的临时脚本）。
#    本库**借用**它，不抄副本 —— 同一套算法两份实现正是本工程记过的「静默分叉」。
#    🔴 **洗哪几格是各族的责任**：`gas_pipe_lib.clean_atlas_C` 只洗**它自己那 16 格**
#    （`_OWN_TILES`，本模块 import 时快照），气泵这 12 格**没人替我们洗** ⇒
#    `build_atlas()` 必须自己调 `clean_pump_tiles()`。
#
#    沿革（逐字留，别删）：本文件**一度**抄了一份约 600 行的候选 C 全管线
#    （`_c_lum` / `_c_band_merge` / `_c_dash_remove` / `_c_posterize` / `_c_seam` …），
#    先是被共享库的实现**洗了两遍**（IRON 4→13 色、箭头 4→23 色），
#    发现 `gas_clean_c.py` 之后**整段删除**。**不要**再把副本抄回来。
#
#    本文件现在只负责三件**它自己**的事：
#      ① **洗本族那 12 格**（`clean_pump_tiles`：`GC.clean_image` 逐格 + 本族收口）；
#      ② **灯贴图**（gas_pump_power_off/on.png）不在任何图集里 ⇒ 也没人替它洗，
#         得由 gen_gas_pump_assets.py 显式调本文件的 `clean_standalone()`；
#      ③ **「每材料 4..8 色」的收口**：候选 C 的 seam / rowgrad 是**按比例缩放**，
#         缩出来的中间值是新颜色 —— 实测洗完之后**全族**都超 8 色
#         （原版 PIPE 3→20 / CREAM 7→15；气泵侧 IRON 4→13 / ARROW_HEAD_P 4→23），
#         而 gen_gas_pump.py 的 per-tile opaque colours 门禁是 <=8。
#         ⇒ `_p_close()` 只对**本族的格子**补一道「吸附回本格原调色板 + <=8 色」，
#         共享的 v=0..79 一行不碰（那是 gas_pipe / 分离器的地盘）。
#
#    🔴 两条硬约束（都是上一轮**实测**出来的，不是谨慎起见）：
#      (1) **点名暗腔格整格 #000000 绝不碰** —— 判据 工具/check_dark_cavity.py
#          点名 gas_pump 的 (64,0) 与 (0,32)。本族要洗的 12 格都不是暗腔格，
#          但 `GC.clean_image` 自带「整格纯黑 ⇒ 原样放过」+ `no_new_black`，
#          本库的收口又补一道 `_p_protect_black` ⇒ 两侧都锁着。
#      (2) **小面积高饱和标记保护**（格内高饱和像素占比 < 25% ⇒ 那些像素原样写回）——
#          这条由 `GC.clean_image` 执行（它的 `MARKER_MAX = 0.25 / SAT = 0.45 /
#          VAL = 50`）。上一轮实测：不做这条，
#          `gas_pump_power_on.png` 里那 4 px 的**通电小红灯** (255,59,48) 会被并成
#          灰 (108,103,92)；而 工具/check_gas_pump_motion.py 只断言 on/off 的
#          (1,1) **不同** ⇒ 判据照样绿、红灯却没了。
#          ⇒ 判据侧由自测第 88 组钉住（读落盘 PNG 的高饱和像素数）。
#: 「每材料 4..8 色」的上限（本工程铁律；gen_gas_pump.py 的门禁同值）。
PALETTE_MAX = 8


def _p_palette_of(t):
    """一格不透明像素的调色板（按用量降序）。**收口轮起是 `GC.palette_of` 的别名**
    （唯一实现在 `工具/gas_clean_c.py`；本库不再留副本）。"""
    return GC.palette_of(t)


def _p_snap_to_palette(orig, t, max_colours=PALETTE_MAX):
    """把**洗完的**一格吸附回它**原本**的调色板（输出色集合 ⊆ 原色集合）。
    **收口轮起是 `GC.snap_to_palette` 的别名** —— 唯一实现在 `工具/gas_clean_c.py`。

    🔴 沿革（逐字留，别把副本抄回来）：这套吸附原本**只长在本库**（`_p_palette_of` /
       `_p_snap_to_palette` / `_p_close`，只洗气泵自己那 13 格）。后果是**族与族不一致**：
       气泵图集每格 <=8 色，而共享的 16 格（真值源 = `gas_pipe_lib`）洗成 9~20 色
       ⇒ `工具/gen_gas_pump.py` 的 per-tile <=8 门禁在共享格上**恒红**、退出码一直是 1。
       2026-10-06 收口轮把它提升成 C 的公共行为（`GC.clean_image` 默认 `close=True`），
       本库只**借用**、不再自带实现 —— 同一套算法两份实现正是本工程记过的「静默分叉」。
    """
    return GC.snap_to_palette(orig, t, max_colours)


def _p_protect_black(t):
    """纯黑像素绝不动。**收口轮起是 `GC._protect_black` 的别名**（唯一实现在共享库）。"""
    return GC._protect_black(t)


def _p_close(orig, t, max_colours=PALETTE_MAX):
    """**本族的收口**（别名）：吸附回 `orig`（洗之前那一版）调色板 + 标记/纯黑/新黑兜底。
    **收口轮起 = `GC.close_palette`** —— 唯一实现在 `工具/gas_clean_c.py`。

    🔴 为什么吸附回**洗之前**的调色板、而不是「洗完那一格用得最多的前 8 名」：
       后者实测会把橙色的 V 拆成 (186,91,40)/(196,96,42)/(206,101,44) 一串**近橙杂色**
       （色数确实 <=8，但正是这轮要消灭的「花」），而且笔色判据
       （工具/check_gas_pump_arrow.py 的 `r > g+30 and g > b`）就靠**精确的那一支橙**。
       吸回原调色板则：输出色集合 ⊆ 本格的手绘色集合（本族这些格只有 3~5 色），
       一个中间色都不发明 —— 「顶亮底暗的竖向渐变」以「哪一行吸到哪一档」的形式留下。
    ⚠️ 只在**本族自己的格子上**调（TILES_NEW，全在 v>=80）；共享的 v=0..79 由
       `gas_pipe_lib.clean_atlas_C` 负责，本库一个字不碰。
    """
    return GC.close_palette(orig, t, max_colours)


def clean_pump_tiles(atlas, keys=None):
    """**本族的候选 C 通道**：逐格洗 `TILES_NEW` 那 13 格（就地改 + 返回同一对象）。

    🔴 `gas_pipe_lib.clean_atlas_C` **只洗它自己那 16 格**（`_OWN_TILES`，
       gas_pipe_lib import 时快照）⇒ 气泵这几格**没人替我们洗**，必须在这里洗。
       洗的算法 = `gas_clean_c.clean_image`（被 git 跟踪的唯一实现；本库不抄副本）。

    🔴 2026-10-06 收口轮：**一次 `GC.clean_image` 就够** —— 它现在自带 ④ 收口
       （吸附回洗前调色板 + 标记保护 + 纯黑/新黑兜底），正是原来 `_p_close` 干的事。
       这里再补一次 `_p_close` 是**恒等操作**（输出已经 ⊆ 本格调色板），但为了不出现
       「谁洗两遍」的错觉，本函数**只调一次**、`palette_max` 用本族的 8 色上限。
       （实测：13 格的洗前调色板都 <=5 色 ⇒ `palette_max=8` 与不截断结果逐字节相同。）
    """
    for key in (keys or list(TILES_NEW.keys())):
        if key not in GPL.TILES:
            continue
        x0, y0 = GPL.TILES[key]
        orig = atlas.crop((x0, y0, x0 + 16, y0 + 16))
        atlas.paste(GC.clean_image(orig, palette_max=PALETTE_MAX), (x0, y0))
    # 🔴 2026-11-21：端面牌改成纯色后，候选 C 的 seam/rowgrad 会打破左右对称。
    #    洗完后强制把左半逐像素抄到右半 —— 判据 B3 / 生成器 port_mark_mirror_ok 读的就是这条。
    for key in PORT_MARK_TILES:
        if key in GPL.TILES:
            S.mirror_lock_x(atlas, key)
    return atlas


def clean_standalone(im):
    """给**不在任何图集里**的 16x16 贴图走一遍完整的候选 C —— 目前只有
    `gas_pump_power_off/on.png` 这两张（grep 得出的唯一调用方在
    工具/gen_gas_pump_assets.py:make_power_textures）。

    🔴 算法本体借用 `工具/gas_clean_c.py` 那一份（`GC.clean_image`）—— **不在这里
    重写一遍**：全族（气泵 / 管道 / 分离器 / 储气罐…）走的必须是同一条通道，否则下一
    轮改了它、这里悄悄漂移。`clean_image` 里自带「小面积高饱和标记保护」那条硬约束
    （那 4 px 的红灯靠它活下来）与 ④ 收口（吸附回原调色板 + <=8 色）。
    """
    return GC.clean_image(im, palette_max=PALETTE_MAX)


def build_atlas():
    """The separator's 128 atlas + the pump tiles in the empty rows.
    gas_pipe_lib.build_atlas iterates TILES/PAINTERS, so registering above is
    all it takes.

    🔴 2026-10-06「候选 C」轮：建完之后**就地**洗气泵自己的那 12 格
    （clean_pump_tiles —— 候选 C 的算法在 gas_clean_c.py，共享库只洗它自己那 16 格）。
    洗在**库里**而不是写在某个调用方，是为了让 gen_gas_pump.py 的「重建一份图集
    要求逐字节相同」那道闸仍然成立（它比的是 build_atlas 与 build_atlas）。"""
    return clean_pump_tiles(S.build_atlas())


# ============================================================ the HAND WHEEL
# Rotation contract -- this is the whole point of the round.
#
#   axis        : the vertical line x = 8.0, z = 8.0  (block-local px)
#   axis vector : (0, 1, 0)  -- a BER would do
#                 pose.translate(.5,.5,.5); pose.mulPose(rotationAxis(angle,0,1,0));
#                 pose.translate(-.5,-.5,-.5)  exactly like MachineShaftRenderer,
#                 only on Y instead of the kinetic axis.
#   origin      : bbmodel group origin is [8,8,8] (pool_lib.build_bbmodel), which
#                 lies ON the axis, so no origin fix-up is required.
#   band        : y in [13.8, 15.0]  (the disc), hub rises to 15.7
#   radius      : octagon circumradius 4.6 -> the built 5-box octagon's worst
#                 vertex is 4.99 px from the axis.  That is the swept radius.
WHEEL_AXIS = (8.0, 8.0)
WHEEL_Y0, WHEEL_Y1 = 13.8, 15.0
WHEEL_R = 4.6
WHEEL_GROUP = "wheel"


def wheel_part(E, grp=WHEEL_GROUP, y0=WHEEL_Y0, y1=WHEEL_Y1, r=WHEEL_R):
    """The rotatable hand wheel: an octagonal plate (5 boxes) whose top face
    samples the WHEEL_P art at EXACT model coordinates, so the five crops
    reassemble into one whole wheel and the art rotates rigidly with the part.
    Plus a raised brass hub.  Everything here is in group "wheel"."""
    c = r * 0.58
    a, b = WHEEL_AXIS[0] - r, WHEEL_AXIS[0] + r
    d, e = WHEEL_AXIS[1] - r, WHEEL_AXIS[1] + r
    u0, v0 = GPL.TILES["WHEEL_P"]
    specs = [
        ("wheel.rim.c", (a + c, y0, d + c), (b - c, y1, e - c)),
        ("wheel.rim.n", (a + c, y0, d),     (b - c, y1, d + c)),
        ("wheel.rim.s", (a + c, y0, e - c), (b - c, y1, e)),
        ("wheel.rim.w", (a,     y0, d + c), (a + c, y1, e - c)),
        ("wheel.rim.e", (b - c, y0, d + c), (b,     y1, e - c)),
    ]
    for name, frm, to in specs:
        GPL.box(E, name, grp, frm, to, "RIM_P", top="WHEEL_P", bot="RIM_P")
    # exact top-face UV so the five pieces reassemble to one drawn wheel
    for el in E[-5:]:
        x0, _y0, z0 = el["frm"]
        x1, _y1, z1 = el["to"]
        el["faces"]["up"] = ("WHEEL_P", (u0 + x0, v0 + z0, u0 + x1, v0 + z1), 0)
    GPL.box(E, "wheel.hub", grp, (6.9, y1, 6.9), (9.1, y1 + 0.7, 9.1), "BRASS",
            top="BRASS", bot="DARK")
    GPL.box(E, "wheel.stud", grp, (7.35, y1 + 0.7, 7.35), (8.65, y1 + 0.95, 8.65),
            "BOLT", top="BOLT", bot="BOLT")


def wheel_sweep_radius(els, grp=WHEEL_GROUP):
    m = 0.0
    for el in els:
        if el["group"] != grp:
            continue
        for x in (el["frm"][0], el["to"][0]):
            for z in (el["frm"][2], el["to"][2]):
                m = max(m, math.hypot(x - WHEEL_AXIS[0], z - WHEEL_AXIS[1]))
    return m


def clearance_violations(els, grp=WHEEL_GROUP, y0=WHEEL_Y0, y1=WHEEL_Y1):
    """Return (sweep_radius, [(element_name, distance_from_axis), ...]).
    A static element is a violation when its y-range overlaps the wheel band
    AND its horizontal distance from the axis is smaller than the swept radius.
    Empty list == the wheel turns without clipping anything."""
    sw = wheel_sweep_radius(els, grp)
    bad = []
    for el in els:
        if el["group"] == grp:
            continue
        ey0, ey1 = el["frm"][1], el["to"][1]
        if ey1 <= y0 + 1e-9 or ey0 >= y1 - 1e-9:
            continue                        # no overlap in y -> cannot collide
        dx = max(el["frm"][0] - WHEEL_AXIS[0], 0.0, WHEEL_AXIS[0] - el["to"][0])
        dz = max(el["frm"][2] - WHEEL_AXIS[1], 0.0, WHEEL_AXIS[1] - el["to"][2])
        dist = math.hypot(dx, dz)
        if dist < sw - 1e-9:
            bad.append((el["name"], round(dist, 3)))
    return sw, bad


def wheel_clearance_map(els, grp=WHEEL_GROUP, y0=WHEEL_Y0, y1=WHEEL_Y1, scale=34):
    """Top-down engineering schematic: the swept disc, anything static that
    actually stands inside the wheel's y-band, and the wheel outline.  Used as
    the quantitative half of the 'it turns without clipping' proof."""
    from PIL import ImageDraw
    sw = wheel_sweep_radius(els, grp)
    px = 16 * scale
    img = Image.new("RGBA", (px, px), (0x1A, 0x18, 0x16, 255))
    d = ImageDraw.Draw(img, "RGBA")
    cv = WHEEL_AXIS[0] * scale

    def rect(el, col):
        x0, _y0, z0 = el["frm"]
        x1, _y1, z1 = el["to"]
        d.rectangle([x0 * scale, z0 * scale, x1 * scale, z1 * scale], fill=col)

    # static geometry that shares the wheel's y-band (must be empty -> the
    # whole point of the picture)
    intruders = 0
    for el in els:
        if el["group"] == grp:
            continue
        ey0, ey1 = el["frm"][1], el["to"][1]
        if ey1 <= y0 + 1e-9 or ey0 >= y1 - 1e-9:
            continue
        rect(el, (226, 84, 72, 190))
        intruders += 1
    # swept disc (the cylinder the wheel's vertices carve out)
    d.ellipse([cv - sw * scale, cv - sw * scale, cv + sw * scale, cv + sw * scale],
              outline=(196, 96, 42, 255), width=3)
    # the wheel's own footprint, at rest and turned 30 deg -- both must stay
    # strictly inside the swept circle and touch no red
    for ang, col, wd in ((0.0, (228, 199, 124, 255), 2),
                         (30.0, (228, 199, 124, 150), 1)):
        a = math.radians(ang)
        for el in els:
            if el["group"] != grp or not el["name"].startswith("wheel.rim"):
                continue
            x0, _y0, z0 = el["frm"]
            x1, _y1, z1 = el["to"]
            pts = []
            for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)):
                dx, dz = x - WHEEL_AXIS[0], z - WHEEL_AXIS[1]
                rx = WHEEL_AXIS[0] + dx * math.cos(a) + dz * math.sin(a)
                rz = WHEEL_AXIS[1] - dx * math.sin(a) + dz * math.cos(a)
                pts.append((rx * scale, rz * scale))
            d.line(pts, fill=col, width=wd)
    d.ellipse([cv - 1.5 * scale, cv - 1.5 * scale, cv + 1.5 * scale, cv + 1.5 * scale],
              outline=(228, 199, 124, 200), width=2)
    d.line([cv, 0, cv, px], fill=(120, 120, 120, 150), width=1)
    d.line([0, cv, px, cv], fill=(120, 120, 120, 150), width=1)
    d.text((6, 4), "swept R=%.2f px  |  static in band: %d"
           % (sw, intruders), fill=(240, 234, 224, 255))
    return img


# ------------------------------------------------------------- geometry sugar
def _bolt_ring_z(E, name, grp, z0, z1, r, tile="BOLT", n=8):
    """Bolt circle in the X-Y plane straddling a joint at a given z."""
    for k in range(n):
        a = math.radians(k * 360.0 / n)
        bx = 8.0 + r * math.cos(a)
        by = 8.0 + r * math.sin(a)
        GPL.box(E, "%s.%d" % (name, k), grp,
                (bx - 0.7, by - 0.7, z0), (bx + 0.7, by + 0.7, z1), tile,
                top=tile, bot=tile)


def oct_prism_z(E, name, grp, z0, z1, r, side, cap=None, cx=8.0, cy=8.0):
    """An octagonal prism whose AXIS is Z (for a horizontal round cylinder body
    front-to-back). side = curved skin, cap = the two round ends."""
    c = r * 0.58
    a, b = cx - r, cx + r
    d, e = cy - r, cy + r
    parts = [("c", (a + c, d + c), (b - c, e - c)),
             ("n", (a + c, d), (b - c, d + c)),
             ("s", (a + c, e - c), (b - c, e)),
             ("w", (a, d + c), (a + c, e - c)),
             ("e", (b - c, d + c), (b, e - c))]
    cap = cap or side
    for nm, p0, p1 in parts:
        GPL.box(E, "%s.%s" % (name, nm), grp,
                (p0[0], p0[1], z0), (p1[0], p1[1], z1), side,
                top=side, bot=side,
                over={"north": cap, "south": cap})


def rot_y(els, kind):
    """Quarter turn about the block's vertical centre line (8,*,8).
    kind 'R2': +X -> +Z.   kind 'R1': +X -> -Z.
    Face keys are remapped with the geometry so the UVs stay on the right
    physical face."""
    out = []
    for e in els:
        d = dict(e)
        x0, y0, z0 = e["frm"]
        x1, y1, z1 = e["to"]
        if kind == "R2":
            d["frm"] = (16.0 - z1, y0, x0)
            d["to"] = (16.0 - z0, y1, x1)
            fmap = {"north": "east", "east": "south", "south": "west", "west": "north"}
        else:
            d["frm"] = (z0, y0, 16.0 - x1)
            d["to"] = (z1, y1, 16.0 - x0)
            fmap = {"north": "west", "west": "south", "south": "east", "east": "north"}
        d["faces"] = {fmap.get(k, k): v for k, v in e["faces"].items()}
        out.append(d)
    return out


def drive_face(E, grp, north=False, x_wall=14.2):
    """This project's own stress language (座 seat -> 法兰 flange -> 轴段 shaft
    -> 端头 end collar), reused VERBATIM from sep_lib.stress_port_x and then
    quarter-turned onto a Z face.  Reusing the function -- not re-drawing the
    train -- is deliberate: it guarantees the pump does not invent a third
    shaft口径 (see the report).  x_wall picks the body's face depth so the seat
    lands flush on it."""
    tmp = []
    S.stress_port_x(tmp, grp, x_wall=x_wall)
    E.extend(rot_y(tmp, "R1" if north else "R2"))


# ------------------------------------------------------------------ chassis
GROUPS = [("shell", 0), ("flow", 1), ("wheel", 2), ("drive", 3),
          ("instr", 4), ("mech", 5)]


def _plinth(E, grp):
    GPL.box(E, "foot", grp, (2, 0, 2), (14, 1.6, 14), "STEEL",
            top="STEEL", bot="STEEL")
    GPL._bolt_ring_y(E, "foot.bolt", grp, 0.2, 1.3, 5.0, n=8)


def _port_x(E, name, grp, west=True):
    """A C-pipe-matching horizontal nozzle. 8x8 barrel (4..12), 10x10 flange
    (3..13), flange depth 1.6 -- the exact C dimensions, so it docks."""
    if west:
        xf, xin = 0.0, 3.6
        GPL.box(E, name + ".flange", grp, (xf, 3, 3), (xf + 1.6, 13, 13),
                "STEEL", top="STEEL", bot="STEEL")
        GPL._bolt_ring_x(E, name + ".bolt", grp, xf + 0.25, xf + 1.35, 3.8, n=8)
        GPL.box(E, name + ".barrel", grp, (xf + 1.6, 4, 4), (xin, 12, 12),
                "CREAM", top="CREAM", bot="CREAM")
        GPL.box(E, name + ".band", grp, (xf + 1.7, 3.9, 3.9), (xf + 2.5, 12.1, 12.1),
                "ORANGE", top="ORANGE", bot="ORANGE")
    else:
        xf, xin = 16.0, 12.4
        GPL.box(E, name + ".flange", grp, (xf - 1.6, 3, 3), (xf, 13, 13),
                "STEEL", top="STEEL", bot="STEEL")
        GPL._bolt_ring_x(E, name + ".bolt", grp, xf - 1.35, xf - 0.25, 3.8, n=8)
        GPL.box(E, name + ".barrel", grp, (xin, 4, 4), (xf - 1.6, 12, 12),
                "CREAM", top="CREAM", bot="CREAM")
        GPL.box(E, name + ".band", grp, (xf - 2.5, 3.9, 3.9), (xf - 1.7, 12.1, 12.1),
                "ORANGE", top="ORANGE", bot="ORANGE")


def _neck_and_wheel(E, shell_grp, wheel_grp, base_y=12.6):
    # the static bonnet the wheel spins on top of; it ENDS BELOW the wheel band
    # (13.8) no matter what base_y is, so it can never be swept
    S.oct_slab(E, "neck", shell_grp, base_y, 13.7, 2.4, 0, "STEEL",
               top="STEEL", bot="STEEL")
    GPL.box(E, "neck.collar", shell_grp, (6.4, 13.5, 6.4), (9.6, 13.7, 9.6),
            "BRASS", top="BRASS", bot="BRASS")
    wheel_part(E, wheel_grp)


# ============================================================ PUMP A -- 离心泵
# Real prototype: END-SUCTION CENTRIFUGAL PUMP.  The tell is the volute: a
# ROUND casing (octagon in plan) with a horizontal casing split + a full bolt
# circle, an axial suction and an axial discharge -- the classic in-line
# circulator pump.  Structurally unlike the boxy valve and the tall vessels.
def geom_pump_c():
    E = []
    SH, FL, WH, DR, IN, MC = "shell", "flow", "wheel", "drive", "instr", "mech"
    _plinth(E, SH)
    # ---- the volute: a squat ROUND casing, deliberately narrower than the
    # block so the octagon's cut corners read as a circle in plan.  This is the
    # whole silhouette argument against the boxy valve / the tall vessels.
    S.oct_slab(E, "head.lo", SH, 1.8, 2.6, 4.2, 0, "CREAM_C",
               top="CREAM_C", bot="CREAM_C")
    S.oct_slab(E, "volute", SH, 2.6, 11.8, 4.8, 0, "CREAM_C",
               top="CREAM_C", bot="CREAM_C")
    S.oct_slab(E, "head.hi", SH, 11.8, 12.6, 4.0, 0, "CREAM_C",
               top="CREAM_C", bot="CREAM_C")
    # ---- casing split: one horizontal bolted flange around the whole volute.
    # A real end-suction casing comes apart here -- the second tell after shape.
    S.oct_ring(E, "split", SH, 6.4, 7.4, 5.16, 0, "STEEL")
    GPL._bolt_ring_y(E, "split.bolt", SH, 6.5, 7.3, 5.4, n=10)
    # ---- brass trim + one burnt-orange stencil tick (the family signature)
    S.oct_ring(E, "trim.lo", SH, 3.0, 3.8, 5.0, 0, "BRASS")
    S.oct_ring(E, "trim.hi", SH, 10.6, 11.4, 5.0, 0, "BRASS")
    S.oct_ring(E, "tick", SH, 9.0, 9.5, 5.2, 0, "ORANGE")
    # ---- dark bearing pedestal the wheel turns on (value contrast vs cream)
    S.oct_slab(E, "pedestal", SH, 12.6, 13.4, 3.2, 0, "IRON",
               top="IRON", bot="IRON")
    # ---- axial suction (-X) and axial discharge (+X): C-matching ports
    _port_x(E, "in", FL, west=True)
    _port_x(E, "out", FL, west=False)
    # ---- stress input + pressure gauge, north face (drive centred, gauge under)
    drive_face(E, DR, north=True, x_wall=13.2)
    GPL.box(E, "gauge", IN, (5.9, 2.6, 2.55), (10.1, 4.8, 3.20), "STEEL",
            top="STEEL", bot="STEEL", over={"north": "GAUGE"}, full=("north",))
    _neck_and_wheel(E, SH, WH, base_y=13.4)
    return E


# ====================================================== PUMP B -- 往复柱塞泵
# Real prototype: HORIZONTAL PLUNGER / RECIPROCATING PUMP.  The tell is the
# motion end: a horizontal cylinder sticking out of the front face, a bolted
# cylinder head, a piston rod in a packing gland and a crosshead, plus two
# check-valve bonnets and four tie rods -- moving parts a valve or a vessel
# simply does not have.
def geom_pump_r():
    E = []
    SH, FL, WH, DR, IN, MC = "shell", "flow", "wheel", "drive", "instr", "mech"
    _plinth(E, SH)
    # ---- boxy cast-iron housing (deliberately NOT round: contrast with A)
    GPL.box(E, "housing", SH, (2, 1.6, 2), (14, 12.6, 14), "CREAM_C",
            top="CREAM_C", bot="CREAM_C")
    # slim corner posts so the box reads as a casting, not a plain cube
    for i, (xx, zz) in enumerate(((2.0, 2.0), (13.4, 2.0), (2.0, 13.4), (13.4, 13.4))):
        GPL.box(E, "post%d" % i, SH, (xx, 1.8, zz), (xx + 0.6, 12.4, zz + 0.6),
                "IRON", top="IRON", bot="IRON")
    GPL.box(E, "tick", SH, (1.9, 10.1, 1.9), (14.1, 10.6, 14.1), "ORANGE",
            top="ORANGE", bot="ORANGE")
    GPL.box(E, "cap", SH, (1.8, 12.0, 1.8), (14.2, 12.6, 14.2), "IRON",
            top="IRON", bot="IRON")
    # ---- flow: suction -X, discharge +X (inline, C-matching)
    _port_x(E, "in", FL, west=True)
    _port_x(E, "out", FL, west=False)
    # ---- the motion end, sticking out of the NORTH face (dark against cream)
    oct_prism_z(E, "cyl", MC, -0.8, 2.0, 3.4, "IRON", cap="IRON")
    for i, zz in enumerate((-0.6, 0.3, 1.2)):        # cooling fins
        GPL.box(E, "cyl.fin%d" % i, MC, (4.35, 4.35, zz), (11.65, 11.65, zz + 0.24),
                "STEEL", top="STEEL", bot="STEEL")
    GPL.box(E, "cyl.head", MC, (3, 3, -2.0), (13, 13, -0.8), "IRON",
            top="IRON", bot="IRON")
    _bolt_ring_z(E, "cyl.head.bolt", MC, -2.55, -1.95, 4.3, n=8)
    GPL.box(E, "gland", MC, (5.7, 5.7, -2.65), (10.3, 10.3, -2.0), "BRASS",
            top="BRASS", bot="BRASS")
    GPL.box(E, "rod", MC, (6.7, 6.7, -3.3), (9.3, 9.3, -2.5), "BOLT",
            top="BOLT", bot="BOLT")
    GPL.box(E, "crosshead", MC, (5.6, 5.6, -4.0), (10.4, 10.4, -3.3), "STEEL",
            top="STEEL", bot="STEEL")
    # four tie rods bolting the head back to the housing
    for i, (tx, ty) in enumerate(((3.6, 3.6), (12.4, 3.6), (3.6, 12.4), (12.4, 12.4))):
        GPL.box(E, "tie%d" % i, MC, (tx - 0.35, ty - 0.35, -2.5), (tx + 0.35, ty + 0.35, 2.2),
                "BOLT", top="BOLT", bot="BOLT")
    # two check-valve bonnets flanking the rod, on the head face (north)
    for i, bx in enumerate((4.9, 11.1)):
        GPL.box(E, "bonnet%d" % i, MC, (bx - 0.8, 7.2, -2.65), (bx + 0.8, 8.8, -1.95),
                "IRON", top="IRON", bot="IRON")
        GPL.box(E, "bonnet%d.cap" % i, MC, (bx - 0.55, 7.45, -3.0), (bx + 0.55, 8.55, -2.65),
                "BRASS", top="BRASS", bot="BRASS")
    # ---- stress input + gauge, south face
    drive_face(E, DR, north=False)
    GPL.box(E, "gauge", IN, (5.9, 11.0, 14.05), (10.1, 13.1, 14.65), "STEEL",
            top="STEEL", bot="STEEL", over={"south": "GAUGE"}, full=("south",))
    _neck_and_wheel(E, SH, WH)
    # ---- 🔴 the facing sign: one big V on the head (front) and one on the
    # housing back, both pointing EAST = the discharge side (out.* sits at
    # x 12.4..16).  Each face gets its OWN tile -- see ARROW_TILES above for why
    # sharing one tile across a box's north/south pair is self-contradictory.
    _arrow_face(E, "cyl.head", "north", "ARROW_HEAD_P")
    _arrow_face(E, "cyl.head", "south", "ARROW_HEAD_N")
    _arrow_face(E, "housing", "south", "ARROW_HS_N")
    # ---- 🔴 2026-10-06「转向定方向」轮：机盖前缘的**流向牌**（P3，用户拍板）。
    #      上面三支烘死的箭头画的是**正转基准**（指东）—— 泵一反转它们就是错的；
    #      这块牌是那一位的**可动替代**：两套模型（正转/反转）由 blockstate 的
    #      `reversed` 位选，牌的箭头跟着转向翻（见 工具/gen_gas_pump_assets.py）。
    #      ⚠️ 三支箭头**不拆**（用户 2026-10-04 否过「砍秃」）—— 它们是机身装饰，
    #         牌才是「此刻往哪泵」的读数。
    flow_sign(E, SH, "PUMP_SIGN_F")
    return E


ITEMS = {
    "pump_c": (geom_pump_c, GROUPS),
    "pump_r": (geom_pump_r, GROUPS),
}


# --------------------------------------------------------------- plumbing
def finalize(els, groups, coarse=None):
    gmap = {g: c for g, c in groups}
    for e in els:
        e["uuid"] = str(_uuid.uuid4())
        e["color"] = gmap.get(e["group"], 0)
    if coarse is None:
        PL.resolve_faces(els)
    else:
        orig = PL._sample

        def _step(face, frm, to, step=None):
            return orig(face, frm, to, step=coarse)
        PL._sample = _step
        try:
            PL.resolve_faces(els)
        finally:
            PL._sample = orig
    return els


def assemble(item, coarse=0.4):
    fn, gr = ITEMS[item]
    els = finalize(fn(), gr, coarse)
    return els, gr


def elements_of(els, *groups):
    return [e for e in els if e.get("group") in groups]


def used_tiles(els):
    return S.used_tiles(els)


def metrics(atlas, used):
    return S.metrics(atlas, used)


def export_model(els, groups, tex_name, png, tex_ref):
    return S.export_model(els, groups, tex_name, png, tex_ref)
