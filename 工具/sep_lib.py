# -*- coding: utf-8 -*-
"""
sep_lib.py -- Gas/Liquid Separator + Gas Tank + Gas Valve art library.

ASCII-only source on purpose: this project has been bitten by Python reading
.py files as GBK on Windows. All Chinese text lives in sep_texts.json.

Everything is built ON TOP of the C-version gas pipe, so the new machines stay
in the exact same family:
  * gas_pipe_lib.TILES / PAINTERS  -> the C tile set (cream enamel jacket,
    rivet hoops, brass trim, burnt-orange tick, steel flanges, glass, gauge...)
  * gas_pipe_lib.box / ring / vbarrel / hbarrel / _bolt_ring_* -> same geometry
    grammar and same 8x8 barrel / 10x10 flange dimensions as the C pipe, so a
    nozzle really docks with a C pipe segment.
  * gen_pools.make_style -> the 1970s palette (the colour truth source).
  * pool_lib.resolve_faces / build_bbmodel / build_mc_model / png_bytes
  * gas_lib (chamber) -> reused only for the docking renders.

The one deliberate change: the shared atlas is grown from 64x64 to 128x128 so
two extra tiles (GAS / LIQ) can be appended BELOW the untouched 16 C tiles.
The C tiles keep their exact original coordinates, so a C pipe rendered from
this atlas is pixel-identical to the C pipe rendered from its own atlas.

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
import gas_lib as GL

# ---------------------------------------------------------------- atlas
# 🔴 本模块 import 的**第一件事**：把 gas_pipe_lib 自己那 16 格的名字**快照**下来。
#   为什么要有这个快照：`工具/gen_separator.py` 的 `check_c_tiles_untouched()` 要
#   重建「原始 64x64 的 C 图集」并断言它 == 我们这张 128 图集的左上 64x64。
#   它原来按一张**写死的名单**剔除「本族新加的格」（`extra = ("GAS","LIQ","CREAM_C")`）
#   —— 那张名单从 2026-10-04 起就**不全**（少了 SEP_IN/OUT/GAS 与三枚护圈实色板），
#   于是「重建」时那六格仍在 `TILES` 里、却被塞进一张 64x64 的画布 ⇒ `putpixel`
#   直接 IndexError。**这个崩溃一直没被发现，因为这道闸从来没跑到过**（它排在
#   `check_banned` 后面，而那一闸自 2026-10-06 起恒红 —— 正是本轮修掉的那条）。
#   ⇒ 改成「剔除一切**不属于**这 16 格的键」，名单不再手写：谁都可以往 TILES 里加格，
#     而「C 图集是哪 16 格」永远只有一个答案。
C_TILES = tuple(GPL.TILES)

# Keep gas_pipe_lib's 16 tiles exactly where they are; append two tiles on a
# new row (v=64) and grow the canvas to 128 so the row fits.
ATLAS = 128
GPL.ATLAS = ATLAS
GPL.TILES.update({"GAS": (0, 64), "LIQ": (16, 64), "CREAM_C": (32, 64)})
GPL.TILE_NAME.update({
    "GAS": "gas indicator band (muted sage)",
    "LIQ": "liquid indicator band (burnt amber)",
    "CREAM_C": "cream vessel skin (seamless, no plate marks)",
})

# ---- PORT MARKS (2026-10-04 "which face is feed / draw / gas" round)
# The three real sockets' outward flange faces (feed west, draw north, gas top)
# ALL sampled ONE uv rect (socket_lib.UV_CREAM = [4.75,8.25,5.125,9.625]) => the
# three ports were pixel-identical apart from their orientation, which is the
# coordinate-level proof of the user's "there is no obvious which-side-is-which".
# Three dedicated tiles now carry the port identity BY COLOUR (the colour code
# the selection-stage preview had proposed but the shipped C version never
# implemented): feed = teal (sucked in), draw = burnt orange (drawn off),
# remain-gas = muted sage (the gas family colour, an up chevron).
# Row v=96 was EMPTY in this atlas before this round (verified: neither
# gas_parts.png nor the pump's gas_pump.png paints px x 0..48, y 96..112).
#
# 🔴🔴 2026-10-06「端面标记去方向化（乙）」轮 —— **用户裁定走「乙」**，用户原话：
#   「**(乙) 让端面标记不再假装表达方向（中性符号），方向只靠流向牌 + 色码**」
#   （三条路 A / B / 乙 里选乙。上一轮那支 V 连同它的方向口径**整支撤掉**。）
#
#   现在（乙）：三块端面瓦片一律画一枚**中性徽记** —— 同心圆环 + 圆心铆点
#   （`paint_neutral_badge`），并在画笔末端做 `mirror_lock_x`（左半逐像素抄到右半）
#   ⇒ **整格在左右镜像下逐像素恒等**，即「不表达方向」是可判的事实而不是形容词。
#   真值源只剩两处（判据逐条钉住）：
#     ① **色码**（进=青 / 分=橙 / 气=橄榄，见 `_SEP_MARK_COLS`）—— 色相 179° / 22° / 80°；
#     ② **流向牌**（气泵 P3 那块；分离器没有牌，它的「往哪流」由护目镜「方位」行承担）。
#   ⇒ 本表因此**从 3 元组缩回 2 元组**：`tip` 这一维**删掉**，不是留着当摆设 ——
#     留着就一定有人再读它，那正是本轮要根除的「端面上假装有方向」。
#
#   🔸 沿革（逐字留，别删）：本表在上一轮（同日「彩色圈上的箭头方向」）长这样 ——
#       PORT_MARK_TILES = {
#           "SEP_IN":  ((0, 96),  +1),
#           "SEP_OUT": ((16, 96), -1),
#           "SEP_GAS": ((32, 96), +1),
#       }
#     那一轮的口径（唯一真值，当时由 check_gas_separator.py 的 Q 段逐口复核）逐字如下：
#       「**箭头沿 `cross(UP, 该口的朝外法向)` 指** —— 即「玩家正对着这个口看时，
#        箭头指向玩家的右手边」。顶面（法向 = UP，叉积退化）取本族的**基准方向 +X（东）**
#        —— 与气泵机身三支箭头、与正转流向牌同一个方向（family canonical）。
#        逐口推出来的 tip（瓦片局部 +u 端 = 尖）：
#          feed  west  法向 -X → 箭头 +Z   该面 u 轴 = +Z（同向）⇒ tip **+1**
#          draw  north 法向 -Z → 箭头 -X   该面 u 轴 = +X（**反向**）⇒ tip **-1**
#          gas   up    法向 +Y → 退化 ⇒ +X 该面 u 轴 = +X（同向）⇒ tip **+1**」
#     ⚠️ 上一轮那条「为什么不能按『进 = 指向机器内部 / 出 = 指向外部』来画」的结论
#       **本轮依然成立、而且正是选乙的原因**：**做不到，不是没做**。三个口的流向轴恰好
#       都**等于端面法向**（feed 沿 +X 进、draw 沿 -Z 出、gas 沿 +Y 出），而一支平面
#       chevron 的平面里**不含**法向 ⇒ 「指向机器内部」在端面上根本无处可指。
#       上一轮退而求其次取的那条「与画面自洽」的约定，用户复核后判为「**假装**表达
#       方向」⇒ 整支撤掉。
#   🔸 另一条上一轮实测、本轮作为选乙的依据：法兰环拆成 **4 件**，每件把**整格**瓦片
#      铺到自己的端面（feed 的上下两条 12x2 px、左右两条 2x8 px）⇒ **一根法兰上看到
#      4 份 V**（两侧竖条、上下压扁成带）。「4 份互相同向的 V」本身就是花纹，不是方向。
PORT_MARK_TILES = {
    "SEP_IN":  (0, 96),    # feed.ring*.west   -- teal,   neutral badge (no direction)
    "SEP_OUT": (16, 96),   # draw.ring*.north  -- orange, neutral badge (no direction)
    "SEP_GAS": (32, 96),   # gas.ring*.up      -- olive,  neutral badge (no direction)
}
GPL.TILES.update(PORT_MARK_TILES)
GPL.TILE_NAME.update({
    "SEP_IN":  "feed port mark: teal plate + NEUTRAL badge (mirror-symmetric, no direction)",
    "SEP_OUT": "product port mark: burnt orange plate + NEUTRAL badge (mirror-symmetric)",
    "SEP_GAS": "remain-gas port mark: olive plate + NEUTRAL badge (mirror-symmetric)",
})

# ---- PORT COVER TILES (2026-10-06 「S2」法兰通体上色 round)
# 🔴 用户拍板：分离器接口走「S2」——法兰环 1px → 2px + **法兰通体上端口色（含侧面）**
#    + 三块瓦片重涂高饱和 + 奶油楔。
# 这一组就是「通体」那一半：法兰环的**侧面**（除朝外端面之外的五个面）改指一块
# **不带楔子的实色瓦片** —— 楔子在 2px 宽的侧面上会被几何压成 mush（上一轮实测
# 「法兰环上的 V 已被几何压成 0 像素」，见 预览/气体流向标识/_sep_flange_zoom.png），
# 所以侧面只用**同一色相**的板子，字形只留在端面那一格。
# <p>🔸 沿革（逐字留）：上一轮（2026-10-04「哪边进 / 哪边分 / 哪边是气」）只做了端面
#    分色 —— 端面是 10x2 px 的一圈细环，斜视 / 接管之后基本看不见。
# <p>落点：图集 y=80..95 那一行。该行原本**只**在 (0,80) 用了一格「管腔黑」
#    （由 工具/gen_gas_blocks.py 的 socket_lib.blacken_tile 涂成 #000000），
#    (48,80) / (64,80) / (80,80) 三格空着（实测 sep_lib.build_atlas() 在那三处
#    画的还是画布底色 (26,24,22)）。**不动 (0,80)**，也不碰 96 那一行的三块端点标识。
PORT_COVER_TILES = {
    # (atlas tile origin, (base, hi, lo, dk) ramp) —— 色相与对应的 SEP_* 标识瓦片同族
    "SEP_CIN":  ((48, 80), ((0, 150, 146), (60, 208, 204), (0, 104, 102), (0, 70, 70))),
    "SEP_COUT": ((64, 80), ((204, 84, 16), (240, 128, 48), (150, 56, 10), (104, 34, 6))),
    "SEP_CGAS": ((80, 80), ((128, 172, 48), (168, 210, 92), (92, 128, 30), (62, 88, 20))),
}
GPL.TILES.update({k: v[0] for k, v in PORT_COVER_TILES.items()})
GPL.TILE_NAME.update({
    "SEP_CIN":  "feed flange cover: teal plate, no glyph (flange sides)",
    "SEP_COUT": "product flange cover: burnt orange plate, no glyph (flange sides)",
    "SEP_CGAS": "remain-gas flange cover: olive plate, no glyph (flange sides)",
})

# ---- S2 high-saturation port marks (2026-10-06)
# 用户拍板「三块瓦片重涂高饱和 + 奶油楔」。色相沿用 2026-10-04 的色码
# （进=青 / 分=橙 / 气=青绿），只把**明度 / 饱和度拉满**并加一道奶油外描边 ——
# 原来的 muted 版在 1:1 端面上读不出「一块牌子」，只像一块脏底色。
# 🔴 数值逐字取自上一轮的候选预览（工具/_staging/flow_marks_2026-10-06/
#    preview_flow_marks.py 的 repaint_port_tiles 的 cols 表），且**画序逐条照抄**
#    （先 fill，再两轮行/列描边，再 row2/col2，再 dither，最后画字形）——
#    画序一改像素就变，check_gas_separator.py 的 N 段读的是**出货 PNG 的像素**。
#
# 🔴🔴 2026-10-06 本 agent 更正（逐字留沿革）：**SEP_OUT 的三元组从 (226, 96, 20)
#    改成 (218, 100, 31)** —— 这不是审美，是**过闸**。
#    病：本工程有一条**硬红线**禁用「荧光橙」#E75B12 = (231, 91, 18)，判据
#    `gen_separator.check_banned` / `gen_gas_pump.check_banned` 带 **±6/255 容差**，
#    而 (226, 96, 20) 与它逐通道差 **5 / 5 / 2** ⇒ **三通道全部落在窗口内 ⇒ 判中**
#    ⇒ 两个生成器**退出码恒 1**。
#    更贵的后果（不是"多一行红字"）：红哨兵常态化 ⇒ `gen_separator.py` 里**排在
#    `check_banned` 之后**的 `check_c_tiles_untouched`（四条链收敛检查）**从来没跑到过**。
#    新值的逐通道差 = |218-231| **13** / |100-91| **9** / |31-18| **13** ⇒
#    **三个通道全部在 ±6 窗口之外**（不是"只靠一个通道侥幸躲开"），最近的一个还留 3 px 余量。
#    迁移代价 = 0：`_paint_sep_mark` 的暗档全部由 base **现推**（base-70 / base-110），
#    所以暗档自动跟着走；色相 22.1° → 22.1°（**逐口色码一个度都没动**，
#    check_gas_separator.py 的 N 段两条色相距离照样过）。
#    沿革：上一轮这两组数**逐字抄自**候选预览 `preview_flow_marks.py` 的 cols 表；
#    本次只改 SEP_OUT 一支的底档，**画序仍然逐条照抄**（那句"逐字照抄"对画序继续成立，
#    对 SEP_OUT 的**颜色三元组**不再成立 —— 预览脚本是候选，不是真值源）。
_SEP_MARK_COLS = {"SEP_IN": (0, 172, 168),      # teal,  hue ~179 deg
                  "SEP_OUT": (218, 100, 31),    # burnt orange, hue ~22 deg
                                                # 沿革: 上一轮 = (226, 96, 20)，被判据
                                                # check_banned 判中（见上面的更正）
                  "SEP_GAS": (150, 196, 60)}    # olive green, hue ~80 deg


# 🔴 2026-10-06「端面标记去方向化（乙）」轮**删除**了两个画笔助手：
#     `_chevron_h(im, key, tip_x, d, thick, col, span=15, half=5.6, cy=7.5)`
#     `_chevron_v(im, key, tip_y, d, thick, col, span=15, half=5.6, cx=7.5)`
#   前者是本模块端口牌末笔的唯一调用点（tip=14 / 3 两支），后者更早（2026-10-06 S2
#   轮）就已失去调用点。两者**都只会画「有方向」的字形**，留在这里的唯一作用就是
#   让下一个人把 V 画回去 —— 一并删除。
#   逐字沿革：`_chevron_h` 的原文逐字保存在 `paint_neutral_badge` / `_paint_sep_mark` 的
#   docstring 里（`_chevron_h(im, key, tip, d, 3, _MARK_PEN, span=11, half=3.6, cy=8.0)`），
#   气泵那一支**没有**删（`工具/pump_lib._chevron` 还画着机身三支方向箭头，见
#   工具/pump_lib.ARROW_TILES —— 那是「机身往哪泵」，不是「端面假装的方向」）。


def _mark_plate(im, key, base, hi, lo, dk):
    """Plate in the family's own shading grammar (2 lit rows, base body with an
    ordered dither, 3 shadow rows, a dark right column).  4 opaque colours +
    the glyph paint => well inside the family's <= 8 colours per material.

    ⚠️ 本函数**只给法兰侧面**（`_cover_painter`）用 —— 那五个面是 1.6 px 宽的条，
       上面本来就画不出可读字形，所以它们**从来**没有过方向问题（见 PORT_COVER_TILES）。
       端面那三块走的是 `_paint_sep_mark`（自带左右对称收口），**不经过本函数** ——
       本函数保留「右列暗」这条左右不对称的受光语法。"""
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


_MARK_PEN = GPL.CREAM_HI


def _cover_painter(ramp):
    """**不带字形**的实色板 —— 法兰侧面用（见 PORT_COVER_TILES 的说明）。

    画的是本族自己的板子语法（2 行亮 / 底 + 抖动 / 3 行影 / 右列暗），
    只是**没有** chevron。逐字沿用 `_mark_plate`，不另写一套。
    """
    base, hi, lo, dk = ramp

    def _paint(im, key):
        # 🔸 2026-11-21：纯色（去掉板子抖动/顶亮/右列暗），单色底 + 暗边。
        GPL._fill(im, key, base)
        GPL._frame(im, key, 0, 0, 16, 16, dk)
    return _paint


def paint_neutral_badge(im, key, pen, cx=8.0, cy=8.0, ring=(3.9, 5.5), hub=1.6):
    """**不表达方向的中性徽记**：同心圆环 + 圆心铆点（bullseye），画在端口色板上。

    🔴 为什么是同心圆而不是别的（本函数存在的**全部**理由）：
       · 圆心取在格子正中心 (8.0, 8.0)，而格子的像素中心是 `i + 0.5` ——
         `|i + 0.5 - 8|` 与 `|(15 - i) + 0.5 - 8|` 恒等 ⇒ 这个图形在**左右镜像下
         逐像素恒等**（对上下镜像、以及 90° 旋转同样恒等）。
       · 端面那块几何是**挤扁**的（法兰环 4 件各自把整格瓦片铺到 12x2 / 2x8 的条上，
         见下面 `_paint_sep_mark` 的沿革）⇒ 任何**有方向**的字形到了那里都会被压成
         花纹；而对称图形被压扁之后仍然对称，「读不出指向」这条**不会**因为挤压而失效。
       · 它同时不像「没做完」：同心环 + 中心铆点是本族**制造件**的语言（法兰 / 压盖 /
         表盘都用同心圆语汇），一眼看得出是刻意画的徽记。

    🔸 沿革（逐字留）：本函数替换掉 2026-10-06「彩色圈上的箭头方向」轮那支
       `_chevron_h(im, key, tip, d, 3, _MARK_PEN, span=11, half=3.6, cy=8.0)`
       + `_mark_tip_side(key)`（tip ∈ {14, 3}，由 `PORT_MARK_TILES[key][1]` 给）。
       整支 V 连同「尖朝哪」这一维一起删除 —— 用户裁定乙：「让端面标记不再假装
       表达方向（中性符号），方向只靠流向牌 + 色码」。
    """
    for j in range(GPL.TS):
        for i in range(GPL.TS):
            r = math.hypot(i + 0.5 - cx, j + 0.5 - cy)
            if (ring[0] <= r <= ring[1]) or r <= hub:
                GPL._px(im, key, i, j, pen)


def mirror_lock_x(im, key):
    """把左半（列 0..TS/2-1）**逐像素抄到右半**（列 TS/2..TS-1）—— 让本格在
    **左右镜像下恒等**（= 判据说的「不表达方向」）。

    🔴 这是**规格的一部分**，不是收尾美容：本族的板子语法天生左右不对称
       （左列亮 / 右列暗、Bayer 抖动、`_dash` 的相），而本轮的验收判据恰恰是
       「整格左右镜像后逐像素与自己相同」（工具/check_gas_separator.py 的 Q 段、
       工具/check_gas_pump_arrow.py 的 B3 段、自测第 87 / 88 / 93 组）。
       在画笔**末端**强制收口，比"小心地画得左右对称"可靠得多 —— 抖动 / 描边 /
       dash 任何一处不对称都会被这一步抹平，下一轮谁改了画序也**不会**静默破对称。

    ⚠️ 只锁**左右**，**不锁上下**：板子顶部两行亮、底部三行影是本族**所有**瓦片
       共用的受光语法（CREAM / STEEL / IRON … 都是「顶亮底暗」），它表达的是
       「光从上面来」，不携带任何「往哪指」的信息。锁掉它会让端口牌与全族脱相。
       （判据那边也是同一句话：只断言左右镜像 —— 与用户给的判据逐字一致。）
    """
    u0, v0 = GPL.TILES[key]
    px = im.load()
    for y in range(GPL.TS):
        for x in range(GPL.TS // 2):
            px[u0 + GPL.TS - 1 - x, v0 + y] = px[u0 + x, v0 + y]


def _paint_sep_mark(im, key):
    """**S2 高饱和端口牌**（2026-10-06 用户拍板）：色相沿用 2026-10-04 的色码，
    明度 / 饱和度拉满 + 一道奶油外描边 + 一枚**中性徽记**（`paint_neutral_badge`）。

    🔴 画序是**规格的一部分**（像素级判据 read 的是出货 PNG）——上一轮逐条照抄候选
       预览 `工具/_staging/flow_marks_2026-10-06/preview_flow_marks.py` 的
       `repaint_port_tiles()`：fill → 两轮 (row i / row 15-i / col i / col 15-i)
       → row2 + col2 → dither(3,3,13,9) → **末笔**。改一行画序 = 改像素 = 改判据读数。
       🔸 本轮只换**末笔**（V → 中性徽记）并在其后追加 `mirror_lock_x`；前面四步一个
          字节没动（`_SEP_MARK_COLS` 里 SEP_OUT 的底档另行更正过，见那里的沿革）。

    🔸 沿革（逐字留）：本函数替换掉 2026-10-04 那版 `_paint_sep_in/_out/_gas`
       （muted 版：`_mark_plate(GPL.TEAL/ORANGE/sage)` + `_chevron_h(15,...,span=13,
       half=4.4)`，且 `_paint_sep_out` 还多画一道 `GPL._frame(3,3,10,10, ORANGE_HI)`
       的「色环」）。那版在 1:1 端面上读起来「只像一块脏底色」——这正是用户看到
       `_sep_candidates.png` 之后选 S2 的原因。原 `_sage()` 暖鼠尾草 ramp 随之失去
       唯一调用点，一并删除（`_paint_gas` 用的是它自己内联的那组数，未受影响）。
    🔸 沿革（逐字留）：「彩色圈上的箭头方向」轮曾把末笔换成一支 V，并按
       `PORT_MARK_TILES[key][1]` 的 tip 逐口镜像（feed +1 / draw −1 / gas +1）；
       本轮按用户裁定乙**整支撤掉**，tip 也从表里删除。
    """
    # 🔸 2026-11-21 用户口径：「接口一坨，我想要纯色」⇒ 单色底 + 同色系暗边。
    #    去掉抖动 / 奶油描边 / 中性徽记；纯色本身左右镜像恒等，不需要 mirror_lock_x。
    r, g, b = _SEP_MARK_COLS[key]
    dark = (max(0, r - 60), max(0, g - 60), max(0, b - 60))
    GPL._fill(im, key, (r, g, b, 255))
    GPL._frame(im, key, 0, 0, 16, 16, (dark[0], dark[1], dark[2], 255))


def _paint_sep_in(im, key):
    """Feed port mark (S2): saturated teal plate + cream chevron."""
    _paint_sep_mark(im, key)


def _paint_sep_out(im, key):
    """Product (side draw) port mark (S2): saturated burnt orange plate + chevron."""
    _paint_sep_mark(im, key)


def _paint_sep_gas(im, key):
    """Remain-gas port mark (S2): saturated olive plate + chevron.

    🔸 沿革：2026-10-04 那版这一块用的是**竖向** chevron（`_chevron_v(0,-1,...)`），
       为的是「第三块不只是另两块的换色」。S2 的三块统一用横向 V（逐字照抄候选
       预览的画序），区分改由**色相**（青 179° / 橙 22° / 橄榄 80°）承担 ——
       check_gas_separator.py 的 N 段两两色相距离 ≥ 25° 正是为此。"""
    _paint_sep_mark(im, key)


def _paint_gas(im, key):
    """Gas label band. Muted sage, same family as the chamber's gas glow --
    deliberately NOT the chamber's saturated green (area must stay small and
    the 1970s rule says accents are low saturation)."""
    base = (94, 101, 71, 255)
    hi = (114, 122, 88, 255)
    lo = (68, 74, 50, 255)
    dk = (48, 53, 36, 255)
    GPL._fill(im, key, base)
    GPL._row(im, key, 0, hi)
    GPL._row(im, key, 1, hi)
    GPL._row(im, key, 13, lo)
    GPL._row(im, key, 14, dk)
    GPL._row(im, key, 15, dk)
    GPL._col(im, key, 0, lo)
    GPL._col(im, key, 15, dk)
    GPL._dash(im, key, 0, 6, 16, 3, hi, period=6)
    GPL._dither(im, key, 0, 10, 16, 3, lo, dk, 6)


def _paint_liq(im, key):
    """Liquid label band. Burnt amber drawn from the same burnt-orange family
    as the C pipe's warning band (ORANGE / ORANGE_LO), just darker/wetter."""
    base = (158, 92, 40, 255)
    hi = (192, 124, 62, 255)
    lo = (112, 60, 24, 255)
    dk = (74, 38, 16, 255)
    GPL._fill(im, key, base)
    GPL._row(im, key, 0, hi)
    GPL._row(im, key, 1, hi)
    GPL._row(im, key, 13, lo)
    GPL._row(im, key, 14, dk)
    GPL._row(im, key, 15, dk)
    GPL._col(im, key, 0, lo)
    GPL._col(im, key, 15, dk)
    GPL._dash(im, key, 0, 6, 16, 3, hi, period=6)
    GPL._dither(im, key, 0, 10, 16, 3, lo, dk, 6)


def _paint_cream_c(im, key):
    """Vessel skin. The C pipe's CREAM tile is a *panel* -- it carries dark
    corner marks and a border, so tiling it over the 5 sub-boxes of an
    octagonal slab turns the hull into a grid of little plates. This is the
    same cream, drawn seamless (flat base + ordered dither only) so an
    octagonal hull tiles invisibly and the round form is carried by the
    silhouette and by the renderer's per-face shading."""
    base = GPL.CREAM
    mid = GPL.CREAM_MID
    hi = GPL.CREAM_HI
    lo = GPL.CREAM_LO
    GPL._fill(im, key, base)
    GPL._dither(im, key, 0, 0, 16, 16, base, mid, 4)
    # a soft vertical fall so a tall face still has a top-lit gradient
    GPL._dither(im, key, 0, 0, 16, 3, hi, base, 7)
    GPL._dither(im, key, 0, 12, 16, 4, base, lo, 6)


GPL.PAINTERS.update({"GAS": _paint_gas, "LIQ": _paint_liq,
                     "CREAM_C": _paint_cream_c,
                     "SEP_IN": _paint_sep_in, "SEP_OUT": _paint_sep_out,
                     "SEP_GAS": _paint_sep_gas})
# S2 法兰侧面用的实色板：一位一画（ramp 从 PORT_COVER_TILES 取，坐标与色同一处）
GPL.PAINTERS.update({k: _cover_painter(v[1]) for k, v in PORT_COVER_TILES.items()})


def _tile_uv(org):
    """瓦片左上角像素 → 该格的 MC uv 矩形（0..16 空间）。128 px 图集 ⇒ 1 uv = 8 px。"""
    u0, v0 = org
    s = ATLAS / 16.0
    return [round(u0 / s, 4), round(v0 / s, 4),
            round((u0 + GPL.TS) / s, 4), round((v0 + GPL.TS) / s, 4)]


def port_cover_uv(key):
    """法兰**侧面**（除端面外的五个面）那块实色板的 MC uv 矩形。

    与 `port_mark_uv` 一样，是 工具/gen_gas_blocks.py 的**唯一真值源**
    —— 模型的 uv 从 PORT_COVER_TILES 现推，绝不在那里重抄一遍。
    """
    return _tile_uv(PORT_COVER_TILES[key][0])


def port_mark_uv(key):
    """The MC uv rect (0..16 space) covering the WHOLE 16x16 tile `key`
    (px = uv * ATLAS / 16).  Single truth source for 工具/gen_gas_blocks.py --
    the model uv is derived from PORT_MARK_TILES, never restated there."""
    u0, v0 = PORT_MARK_TILES[key]
    s = ATLAS / 16.0
    return [round(u0 / s, 4), round(v0 / s, 4),
            round((u0 + GPL.TS) / s, 4), round((v0 + GPL.TS) / s, 4)]


def port_mark_mirror_ok(atlas, key):
    """端口标识瓦片 `key` 是否**左右镜像逐像素恒等** —— 即「**不表达方向**」。

    🔴 这是 2026-10-06 用户裁定「乙」的可判定形式，也是**生成器侧的自闸**：
       画笔（`_paint_sep_mark` 末笔的 `mirror_lock_x`）本该保证它恒真 ⇒ 本函数在
       生成器里跑，是「规格被画出来了」的当场证据；判据侧（工具/check_gas_separator.py
       的 Q 段 / 工具/check_gas_pump_arrow.py 的 B3 段 / 自测第 93 组）**各自独立**
       再实现一遍同样的谓词并读**出货 PNG** —— 那一边才是"别人拿你的成品去验"，
       所以两边**刻意不共用**这一份代码（判据若调用生成器的函数，等于自证）。
    """
    u0, v0 = GPL.TILES[key]
    px = atlas.load()
    for y in range(GPL.TS):
        for x in range(GPL.TS):
            if px[u0 + x, v0 + y] != px[u0 + GPL.TS - 1 - x, v0 + y]:
                return False
    return True


def build_atlas():
    """The shared C atlas, grown to 128 with the two extra bands."""
    return GPL.build_atlas("C")


# ------------------------------------------------------------- geometry sugar
def box(E, name, grp, frm, to, side, top=None, bot=None, over=None, full=()):
    GPL.box(E, name, grp, frm, to, side, top=top, bot=bot, over=over, full=full)


def ring(E, name, grp, frm, to, tile):
    GPL.ring(E, name, grp, frm, to, tile, None)


def oct_slab(E, name, grp, y0, y1, r, c, side, top=None, bot=None,
             over=None, full=(), cx=8.0, cz=8.0):
    """One octagonal slab (square with cut corners) tiled by 5 boxes.
    Centred on (cx,cz) so the silhouette reads round, not like a cube.
    The corner cut is DERIVED from r (regular-octagon ratio is 0.586; we use
    0.55) -- the per-call value is kept only for signature compatibility, so
    every member of the family shares one octagon angle."""
    c = r * 0.58
    a, b = cx - r, cx + r
    d, e = cz - r, cz + r
    box(E, name + ".c", grp, (a + c, y0, d + c), (b - c, y1, e - c), side,
        top=top, bot=bot, over=over, full=full)
    box(E, name + ".n", grp, (a + c, y0, d), (b - c, y1, d + c), side,
        top=top, bot=bot, over=over, full=full)
    box(E, name + ".s", grp, (a + c, y0, e - c), (b - c, y1, e), side,
        top=top, bot=bot, over=over, full=full)
    box(E, name + ".w", grp, (a, y0, d + c), (a + c, y1, e - c), side,
        top=top, bot=bot, over=over, full=full)
    box(E, name + ".e", grp, (b - c, y0, d + c), (b, y1, e - c), side,
        top=top, bot=bot, over=over, full=full)


def oct_ring(E, name, grp, y0, y1, r, c, side, top=None, bot=None):
    """A hoop band around an octagonal body (slightly proud of the shell)."""
    oct_slab(E, name, grp, y0, y1, r, c, side, top=top or side, bot=bot or side)


def cyl_stack(E, name, grp, y0, y1, r0, r1, c, n, side, top=None, bot=None):
    """A tapered stack of octagonal slabs -- the cone of a cyclone."""
    for i in range(n):
        ya = y0 + (y1 - y0) * i / float(n)
        yb = y0 + (y1 - y0) * (i + 1) / float(n)
        ra = r0 + (r1 - r0) * i / float(n)
        rb = r0 + (r1 - r0) * (i + 1) / float(n)
        oct_slab(E, "%s.%d" % (name, i), grp, ya, yb, (ra + rb) / 2.0, c, side,
                 top=top, bot=bot)


# ------------------------------------------------------- the STRESS interface
# Language copied from this project's own machine_tool / lathe rotating part
# (工具/bbmodel/machines/*/_传动轴_BER旋转件.bbmodel):
#   seat -> flange -> shaft core -> end collar, 4x4 core, 6x6 collar.
# 🔴 沿革 (2026-10-03): 这里原写作「6x6 core, 8x8 collar」—— 那是【机床自己那根
#   旋转轴】的口径 (machine_tool_shaft.json: 6x6 座/短轴/法兰 + 8x8 端箍)，被误抄到
#   了分离器上。分离器画的是「接轴的座 / 插座」(角色与机床的旋转轴不同 —— 机床那根
#   走 BER 现画现转，分离器只是给轴留一个座)，按 Create 真实轴的口径落地
#   (shaft.json = from[6,0,6] to[10,16,10] = 4x4 断面)：芯 4x4、座/法兰/端头 6x6。
#   数字与机床不同是刻意的，不是笔误 —— 不要为了"和注释一致"去改代码。
# The user vetoed "a bare shaft" (思路-重写总纲 六), so the whole train is drawn.
def stress_port_x(E, grp, x_wall=13.0, face=16.0):
    """Rotational power inlet on the +X face, copied from this project's own
    machine_tool shaft (seat -> flange -> 4x4 shaft core -> 6x6 end ring, 4px
    overhang past the block). machine_tool opens +Z, the lathe -X; the rule is
    'exactly one dedicated face, on the master cell'. Contrast is deliberate:
    the C pipe's 'a bare shaft' was vetoed, so seat/flange/shaft/end each get a
    different material so the train reads as separate parts.
    """
    # 座 seat: bolted mounting pad standing proud of the shell
    box(E, "drive.pad", grp, (x_wall - 0.4, 5.0, 5.0), (x_wall + 0.6, 11.0, 11.0),
        "RIVET", top="RIVET", bot="RIVET")
    # 法兰 flange plate, with its bolt circle
    box(E, "drive.flange", grp, (x_wall + 0.6, 5.0, 5.0), (face + 0.5, 11.0, 11.0),
        "STEEL", top="STEEL", bot="STEEL")
    GPL._bolt_ring_x(E, "drive.bolt", grp, face - 0.2, face + 0.4, 2.2, n=8)
    # 轴段 the rotating 4x4 core, running straight through the train
    box(E, "drive.shaft", grp, (x_wall - 0.8, 6.0, 6.0), (face + 1.1, 10.0, 10.0),
        "DARK", top="DARK", bot="DARK")
    # 端头 end collar + the recessed coupling bore
    box(E, "drive.end", grp, (face + 0.5, 5.0, 5.0), (face + 1.5, 11.0, 11.0),
        "BOLT", top="BOLT", bot="BOLT")
    box(E, "drive.bore", grp, (face + 1.3, 6.8, 6.8), (face + 1.7, 9.2, 9.2),
        "DARK", top="DARK", bot="DARK")


def coupler_shaft_x(E, grp, x0=17.7, length=8.0):
    """PREVIEW-ONLY mock of a Create shaft that a player would bolt on.
    Matches the REAL Create口径 read from
    libs/create-1.21.1-6.0.10.jar!/assets/create/models/block/shaft.json:
    a single element from [6,0,6] to [10,16,10] -> a 4x4 cross-section."""
    y0, z0 = 6.0, 6.0
    box(E, "couple.shaft.a", grp, (x0, y0, z0), (x0 + length / 2.0, y0 + 4.0, z0 + 4.0),
        "BOLT", top="BOLT", bot="BOLT")
    box(E, "couple.shaft.b", grp, (x0 + length / 2.0, y0, z0), (x0 + length, y0 + 4.0, z0 + 4.0),
        "BOLT", top="BOLT", bot="BOLT")
    box(E, "couple.shaft.end", grp, (x0 + length, y0, z0), (x0 + length + 1.0, y0 + 4.0, z0 + 4.0),
        "STEEL", top="STEEL", bot="STEEL")


def coupler_gear_x(E, grp, x0=17.7):
    """PREVIEW-ONLY mock of a Create cogwheel, same 4-tooth cross shape as
    libs/.../cogwheel.json (a 3px plate bar spanning -1..17, rotated +/-45 and
    on the other axis, plus the 4x4 axis through the middle)."""
    x1 = x0 + 3.0
    box(E, "couple.gear.axis", grp, (x0 - 0.2, 6.0, 6.0), (x1 + 0.2, 10.0, 10.0),
        "BOLT", top="BOLT", bot="BOLT")
    box(E, "couple.gear.bar1", grp, (x0, 3.0, 6.5), (x1, 13.0, 9.5), "STEEL", top="STEEL", bot="STEEL")
    box(E, "couple.gear.bar2", grp, (x0, 6.5, 3.0), (x1, 9.5, 13.0), "STEEL", top="STEEL", bot="STEEL")
    box(E, "couple.gear.hub", grp, (x0 - 0.3, 5.0, 5.0), (x1 + 0.3, 11.0, 11.0), "RIVET",
        top="RIVET", bot="RIVET")


# --------------------------------------------------------------- nozzles
# All nozzles reproduce the C pipe's own dimensions EXACTLY:
#   barrel 8x8   (x/z 4..12)   flange 10x10 (3..13)   flange depth 1.6
# so a C pipe segment put in the neighbouring cell mates face to face.
def nozzle_up8(E, name, grp, y_face, y_body, band=None, band_y=None):
    box(E, name + ".barrel", grp, (4, y_body, 4), (12, y_face - 1.0, 12),
        "CREAM", top="CREAM", bot="CREAM")
    box(E, name + ".flange", grp, (3, y_face - 1.0, 3), (13, y_face, 13),
        "STEEL", top="STEEL", bot="STEEL")
    GPL._bolt_ring_y(E, name + ".bolt", grp, y_face - 0.8, y_face - 0.15, 3.8, n=8)
    if band:
        box(E, name + ".band", grp, (3.85, band_y, 3.85), (12.15, band_y + 0.7, 12.15),
            band, top=band, bot=band)


def sight_port(E, name, grp, x0, x1, y0, y1, z_wall, panel=None, depth=0.5):
    """A rectangular sight glass on the -Z (north) face.
    Built as a real ring frame with the GLASS pane PROUD of it -- a pane flush
    inside the frame gets every face culled as 'buried' and disappears. Behind
    the pane sits an optional coloured panel: that is what you see through the
    glass (LIQ for a level gauge, GAS for a gas window)."""
    zf0, zf1 = z_wall - depth, z_wall
    b = 0.9
    box(E, name + ".t", grp, (x0, y1 - b, zf0), (x1, y1, zf1), "STEEL", top="STEEL", bot="STEEL")
    box(E, name + ".b", grp, (x0, y0, zf0), (x1, y0 + b, zf1), "STEEL", top="STEEL", bot="STEEL")
    box(E, name + ".w", grp, (x0, y0 + b, zf0), (x0 + b, y1 - b, zf1), "STEEL", top="STEEL", bot="STEEL")
    box(E, name + ".e", grp, (x1 - b, y0 + b, zf0), (x1, y1 - b, zf1), "STEEL", top="STEEL", bot="STEEL")
    box(E, name + ".pane", grp, (x0 + b, y0 + b, zf0 - 0.14), (x1 - b, y1 - b, zf0 + 0.06),
        "GLASS", top="GLASS", bot="GLASS", over={"north": "GLASS"}, full=("north",))
    if panel:
        box(E, name + ".fill", grp, (x0 + b + 0.2, y0 + b + 0.2, zf0 + 0.06),
            (x1 - b - 0.2, y1 - b - 0.2, zf0 + 0.45), panel, top=panel, bot=panel)


def nozzle_x8(E, name, grp, x_face, x_body, band=None, band_x=None):
    """Horizontal 8x8 nozzle along X; flange mates at x = x_face.
    x_body > x_face pushes it into the machine shell."""
    box(E, name + ".barrel", grp, (x_face + 1.6, 4, 4), (x_body, 12, 12),
        "CREAM", top="CREAM", bot="CREAM")
    box(E, name + ".flange", grp, (x_face, 3, 3), (x_face + 1.6, 13, 13),
        "STEEL", top="STEEL", bot="STEEL")
    GPL._bolt_ring_x(E, name + ".bolt", grp, x_face + 0.25, x_face + 1.35, 3.8, n=8)
    if band:
        box(E, name + ".band", grp, (band_x, 3.9, 3.9), (band_x + 0.7, 12.1, 12.1),
            band, top=band, bot=band)


# =============================================================== SEPARATOR A
# Real prototype: VERTICAL KNOCKOUT DRUM (立式气液分离器 / 敲击罐).
#   feed  : one horizontal nozzle, mid shell  (radial inlet + internal diverter)
#   gas   : 8x8 thin riser off the top head   -> out the TOP
#   liquid: 10x10 neck + 12x12 flange         -> out the BOTTOM (thicker)
# The 12x12 bottom flange vs the 8x8 top riser is what makes one-in/two-out
# read at a glance; the GAS (sage) / LIQ (amber) collars label which is which.
GROUPS_SEP = [("shell", 0), ("feed", 1), ("gas", 2), ("liquid", 3),
              ("drive", 4), ("instr", 5), ("inner", 6)]


def geom_sep_a():
    E = []
    SH, FD, GA, LQ, DR, IN = "shell", "feed", "gas", "liquid", "drive", "instr"
    K = "CREAM_C"          # seamless vessel skin (see _paint_cream_c)
    # ---- liquid outlet, bottom (thick: 10x10 neck on a 12x12 bolted flange)
    box(E, "drain.plate", LQ, (2, 0.0, 2), (14, 1.4, 14), "STEEL", top="STEEL", bot="STEEL")
    GPL._bolt_ring_y(E, "drain.bolt", LQ, 0.25, 1.2, 4.6, n=8)
    box(E, "drain.neck", LQ, (3, 1.4, 3), (13, 2.6, 13), "STEEL", top="STEEL", bot="STEEL")
    box(E, "drain.band", LQ, (2.9, 1.55, 2.9), (13.1, 2.2, 13.1), "LIQ", top="LIQ", bot="LIQ")
    # ---- lower head (dished, stepped)
    oct_slab(E, "head.lo", SH, 2.6, 3.6, 5.4, 0, K, top=K, bot=K)
    oct_slab(E, "head.lo2", SH, 3.6, 4.6, 6.2, 0, K, top=K, bot=K)
    # ---- shell: the C spool's jacket language, scaled up
    oct_slab(E, "shell", SH, 4.6, 13.0, 6.2, 0, K, top=K, bot=K)
    oct_ring(E, "trim.lo", SH, 4.6, 5.4, 6.42, 0, "BRASS")
    oct_ring(E, "hoop0", SH, 6.3, 7.4, 6.5, 0, "RIVET")
    oct_ring(E, "tick", SH, 8.5, 9.0, 6.62, 0, "ORANGE")
    oct_ring(E, "hoop1", SH, 10.0, 11.1, 6.5, 0, "RIVET")
    oct_ring(E, "trim.hi", SH, 12.2, 13.0, 6.42, 0, "BRASS")
    # ---- upper head + gas riser (thin 8x8, sage collar)
    oct_slab(E, "head.hi", SH, 13.0, 13.8, 6.2, 0, K, top=K, bot=K)
    oct_slab(E, "head.hi2", SH, 13.8, 14.2, 5.4, 0, K, top=K, bot=K)
    nozzle_up8(E, "gas", GA, 16.0, 13.8, band="GAS", band_y=14.3)
    # ---- feed, west face, mid shell (radial inlet + internal diverter)
    nozzle_x8(E, "feed", FD, 0.0, 3.4)
    box(E, "feed.diverter", IN, (3.0, 4.6, 4.6), (4.2, 11.4, 11.4), "STEEL",
        top="STEEL", bot="STEEL")
    # ---- stress input, +X face
    stress_port_x(E, DR, x_wall=13.8)
    # ---- instruments, north face: level glass (lower) + analog gauge (upper)
    sight_port(E, "glass", IN, 5.4, 10.6, 5.2, 9.6, z_wall=1.8, panel="LIQ")
    box(E, "gauge", IN, (5.6, 10.0, 1.40), (10.4, 12.4, 2.00), "STEEL",
        top="STEEL", bot="STEEL", over={"north": "GAUGE"}, full=("north",))
    return E


# =============================================================== SEPARATOR B
# Real prototype: CYCLONE (旋风分离器). Same one-in/two-out logic, but the
# silhouette is a barrel on top and a CONE below -- that is the whole point of
# a cyclone, and it is what makes B structurally different from A (not a recolor).
def geom_sep_b():
    E = []
    SH, FD, GA, LQ, DR, IN = "shell", "feed", "gas", "liquid", "drive", "instr"
    K = "CREAM_C"
    # ---- the CONE: the lower half of the machine, tapering 1.4 -> 6.0.
    # A cyclone is >50% cone; that taper is what separates it from A and C,
    # so the cone gets the bulk of the height and the apex stays narrow.
    cyl_stack(E, "cone", SH, 1.2, 7.2, 1.4, 6.2, 0, 8, K, top=K, bot=K)
    oct_ring(E, "cone.hoop", SH, 3.0, 3.6, 3.5, 0, "RIVET")
    # ---- barrel (short, upper)
    oct_slab(E, "barrel", SH, 7.2, 13.0, 6.2, 0, K, top=K, bot=K)
    oct_ring(E, "barrel.hoop", SH, 8.0, 9.1, 6.5, 0, "RIVET")
    oct_ring(E, "trim", SH, 12.2, 13.0, 6.42, 0, "BRASS")
    oct_ring(E, "tick", SH, 10.6, 11.1, 6.62, 0, "ORANGE")
    # ---- underflow at the cone apex
    box(E, "under.plate", LQ, (4.4, 0.0, 4.4), (11.6, 1.2, 11.6), "STEEL",
        top="STEEL", bot="STEEL")
    GPL._bolt_ring_y(E, "under.bolt", LQ, 0.25, 1.0, 2.6, n=6)
    box(E, "under.band", LQ, (4.3, 1.25, 4.3), (11.7, 1.8, 11.7), "LIQ", top="LIQ", bot="LIQ")
    box(E, "under.bore", LQ, (6.6, 0.2, 6.6), (9.4, 1.6, 9.4), "DARK", top="DARK", bot="DARK")
    # ---- vortex finder + gas outlet (out the TOP)
    oct_slab(E, "head", SH, 13.0, 14.0, 5.4, 0, K, top=K, bot=K)
    nozzle_up8(E, "gas", GA, 16.0, 13.8, band="GAS", band_y=14.3)
    box(E, "gas.vortex", IN, (5.4, 12.0, 5.4), (10.6, 15.6, 10.6), "STEEL",
        top="STEEL", bot="STEEL")
    # ---- tangential feed: an inlet scroll on the west, deflecting inside
    nozzle_x8(E, "feed", FD, 0.0, 3.4)
    box(E, "feed.scroll", IN, (2.6, 4.4, 4.0), (4.2, 11.6, 11.2), "STEEL",
        top="STEEL", bot="STEEL")
    # ---- stress input drives the inlet vane (rotary/vane separator variant)
    stress_port_x(E, DR, x_wall=14.0)
    # ---- instruments
    box(E, "gauge", IN, (5.6, 10.6, 1.35), (10.4, 12.6, 1.95), "STEEL",
        top="STEEL", bot="STEEL", over={"north": "GAUGE"}, full=("north",))
    return E


# =============================================================== SEPARATOR C
# Real prototype: ROTATING DISC CONTACTOR / fractionating column (转盘萃取塔 /
# 分馏柱). A TALL trayed column -- third genuinely different silhouette.
#   feed     : west, mid      side draw : north, mid
#   gas      : thin, top      liquid    : thick, bottom
#   stress   : drives the central disc shaft through a base gearbox
def geom_sep_c():
    E = []
    SH, FD, GA, LQ, DR, IN = "shell", "feed", "gas", "liquid", "drive", "instr"
    R = 3.8                     # 7.6 wide against 10.6 tall -> a real tower
    K = "CREAM_C"
    # ---- base / reboiler + bottom liquid outlet
    box(E, "base.plate", LQ, (2, 0.0, 2), (14, 1.4, 14), "STEEL", top="STEEL", bot="STEEL")
    GPL._bolt_ring_y(E, "base.bolt", LQ, 0.25, 1.2, 4.4, n=8)
    box(E, "base.band", LQ, (2.0, 1.45, 2.0), (14.0, 2.0, 14.0), "LIQ", top="LIQ", bot="LIQ")
    oct_slab(E, "head.lo", SH, 2.0, 3.0, 4.8, 0, K, top=K, bot=K)
    # ---- column shell + four tray bands
    oct_slab(E, "col", SH, 3.0, 13.6, R, 0, K, top=K, bot=K)
    for i, y in enumerate((4.4, 7.0, 9.6, 12.2)):
        oct_ring(E, "tray%d" % i, SH, y, y + 0.9, R + 0.3, 0, "RIVET")
    oct_ring(E, "trim.lo", SH, 3.0, 3.7, R + 0.22, 0, "BRASS")
    oct_ring(E, "tick", SH, 11.0, 11.5, R + 0.35, 0, "ORANGE")
    # ---- top cap + thin gas takeoff
    oct_slab(E, "head.hi", SH, 13.6, 14.2, R, 0, K, top=K, bot=K)
    nozzle_up8(E, "gas", GA, 16.0, 14.0, band="GAS", band_y=14.6)
    # ---- feed (west) and side draw (north), both on the C pipe's 8x8 band
    nozzle_x8(E, "feed", FD, 0.0, 4.4)
    box(E, "draw.flange", FD, (5.0, 3.0, 0.0), (11.0, 13.0, 1.6), "STEEL",
        top="STEEL", bot="STEEL", over={"north": "STEEL"}, full=("north",))
    box(E, "draw.barrel", FD, (4.0, 4.0, 1.6), (12.0, 12.0, 4.4), "CREAM",
        top="CREAM", bot="CREAM")
    # ---- stress input, base of the column, +X (drives the central disc shaft)
    stress_port_x(E, DR, x_wall=11.8)
    # ---- instrument
    box(E, "gauge", IN, (6.6, 9.4, 3.75), (9.4, 12.4, 4.35), "STEEL",
        top="STEEL", bot="STEEL", over={"north": "GAUGE"}, full=("north",))
    return E


# =============================================================== GAS TANK
# A storage vessel, not a separator: NO feed/liquid/drive -- just hold gas.
# Carries the C signature verbatim: cream enamel jacket + three rivet hoops +
# brass trim + one burnt-orange stencil tick (see the C "spool" piece).
GROUPS_TANK = [("shell", 0), ("nozzle", 1), ("instr", 2), ("relief", 3)]


def geom_tank():
    E = []
    SH, NZ, IN, RL = "shell", "nozzle", "instr", "relief"
    # ---- base ring + lower head
    K = "CREAM_C"
    box(E, "foot", SH, (2.6, 0.0, 2.6), (13.4, 1.4, 13.4), "STEEL", top="STEEL", bot="STEEL")
    oct_slab(E, "head.lo", SH, 1.4, 2.6, 5.8, 0, K, top=K, bot=K)
    oct_slab(E, "head.lo2", SH, 2.6, 3.6, 6.0, 0, K, top=K, bot=K)
    # ---- shell with the C jacket signature
    oct_slab(E, "shell", SH, 3.6, 12.4, 6.0, 0, K, top=K, bot=K)
    for i, y in enumerate((4.6, 7.6, 10.6)):
        oct_ring(E, "hoop%d" % i, SH, y, y + 1.1, 6.3, 0, "RIVET")
    oct_ring(E, "trim.lo", SH, 3.6, 4.4, 6.22, 0, "BRASS")
    oct_ring(E, "trim.hi", SH, 11.6, 12.4, 6.22, 0, "BRASS")
    oct_ring(E, "tick", SH, 8.4, 8.9, 6.42, 0, "ORANGE")
    # ---- upper head + gas nozzle
    oct_slab(E, "head.hi", SH, 12.4, 13.4, 5.8, 0, K, top=K, bot=K)
    oct_slab(E, "head.hi2", SH, 13.4, 14.2, 4.4, 0, K, top=K, bot=K)
    nozzle_up8(E, "nozzle", NZ, 16.0, 14.0, band="GAS", band_y=14.6)
    # ---- relief valve stack (a small brass/steel bonnet, safety-red pilot)
    box(E, "relief.body", RL, (5.2, 14.2, 5.2), (9.0, 15.4, 9.0), "STEEL", top="STEEL", bot="STEEL")
    box(E, "relief.cap", RL, (5.6, 15.4, 5.6), (8.6, 16.0, 8.6), "BRASS", top="BRASS", bot="BRASS")
    # ---- instruments on the north face: gauge + a gas sight glass
    box(E, "gauge", IN, (5.8, 8.6, 1.6), (10.2, 11.2, 2.2), "STEEL",
        top="STEEL", bot="STEEL", over={"north": "GAUGE"}, full=("north",))
    sight_port(E, "sight", IN, 5.8, 10.2, 4.8, 7.8, z_wall=2.0, panel="GAS")
    return E


# =============================================================== GAS VALVE
# A STANDALONE valve BLOCK. Deliberately different from the C pipe set's
# "valve" piece (gas_pipe_lib.piece_valve): that one IS a pipe segment -- an
# 8x8 barrel inside a 16x16 pipe cell whose hand wheel has to be hung off the
# SIDE because the barrel is a solid box and a top-mounted wheel would be
# culled. This one is a chunky 12x12 body in its own block with the wheel
# properly on the vertical axis, plus a flange on BOTH ends so it can be
# dropped in-line between two C pipes.
GROUPS_VALVE = [("body", 0), ("wheel", 1), ("instr", 2), ("joint", 3)]


def geom_valve():
    E = []
    BD, WH, IN, JT = "body", "wheel", "instr", "joint"
    # ---- through-port: 8x8 barrel along X with a C-matching flange each end
    box(E, "port.barrel", JT, (1.6, 4, 4), (14.4, 12, 12), "CREAM", top="CREAM", bot="CREAM")
    box(E, "flange.w", JT, (0.0, 3, 3), (1.6, 13, 13), "STEEL", top="STEEL", bot="STEEL")
    box(E, "flange.e", JT, (14.4, 3, 3), (16.0, 13, 13), "STEEL", top="STEEL", bot="STEEL")
    GPL._bolt_ring_x(E, "bolt.w", JT, 0.25, 1.35, 3.8, n=8)
    GPL._bolt_ring_x(E, "bolt.e", JT, 14.65, 15.75, 3.8, n=8)
    # ---- chunky valve body + bonnet
    box(E, "valve.body", BD, (2.4, 3.6, 3.0), (13.6, 12.4, 13.0), "VALVE",
        top="VALVE", bot="VALVE")
    box(E, "valve.collar", BD, (3.0, 3.0, 3.6), (13.0, 13.0, 12.4), "DARK",
        top="DARK", bot="DARK")
    box(E, "bonnet", BD, (5.0, 12.4, 5.0), (11.0, 13.8, 11.0), "STEEL", top="STEEL", bot="STEEL")
    box(E, "stem", BD, (7.0, 13.8, 7.0), (9.0, 14.6, 9.0), "BOLT", top="BOLT", bot="BOLT")
    # ---- hand wheel, ON the vertical axis (this is the tell vs the C piece)
    box(E, "wheel", WH, (3.2, 14.4, 3.2), (12.8, 15.6, 12.8), "WHEEL",
        top="WHEEL", bot="WHEEL", over={"up": "WHEEL"}, full=("up",))
    box(E, "wheel.hub", WH, (6.6, 14.4, 6.6), (9.4, 15.9, 9.4), "BRASS", top="BRASS", bot="BRASS")
    # ---- gauge on the north face + a small position indicator
    box(E, "gauge", IN, (5.4, 5.0, 2.3), (10.6, 8.4, 3.0), "STEEL",
        top="STEEL", bot="STEEL", over={"north": "GAUGE"}, full=("north",))
    box(E, "tag", IN, (5.8, 9.2, 2.5), (9.4, 10.6, 2.9), "ORANGE", top="ORANGE", bot="ORANGE")
    return E


# =============================================================== plumbing
ITEMS = {
    "sep_a": (geom_sep_a, GROUPS_SEP),
    "sep_b": (geom_sep_b, GROUPS_SEP),
    "sep_c": (geom_sep_c, GROUPS_SEP),
    "tank":  (geom_tank, GROUPS_TANK),
    "valve": (geom_valve, GROUPS_VALVE),
}


def finalize(els, groups, coarse=None):
    """uuid/colour assignment then buried-face culling (same routine as
    gas_pipe_lib.finalize, but taking the item's own group table)."""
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
    return finalize(fn(), gr, coarse), gr


def used_tiles(els):
    return GPL.used_tiles(els)


def metrics(atlas, used):
    return GPL.metrics(atlas, used)


def debug_map(atlas, used, title):
    return GPL.debug_map(atlas, used, title)


def export_model(els, groups, tex_name, png, tex_ref):
    """Build (bbmodel, mc_model) against the 128 atlas. pool_lib.build_* reads
    its own module-global ATLAS, so point it at ours for the call only."""
    old = PL.ATLAS
    PL.ATLAS = ATLAS
    g3 = [(g, c, els) for g, c in groups]
    try:
        bb = PL.build_bbmodel(els, g3, tex_name, png)
        mc = PL.build_mc_model(els, g3, tex_ref)
    finally:
        PL.ATLAS = old
    return bb, mc


# --------------------------------------------------------------- assertions
def tile_colour_counts(atlas, used):
    """Unique opaque colours per tile -- the project's 'small palette 4..8'
    rule is per material, not per atlas."""
    px = atlas.load()
    out = {}
    for k in used:
        u0, v0 = GPL.TILES[k]
        s = set()
        for y in range(v0, v0 + GPL.TS):
            for x in range(u0, u0 + GPL.TS):
                r, g, b, a = px[x, y]
                if a >= 128:
                    s.add((r, g, b))
        out[k] = len(s)
    return out


def pure_black_hits(atlas, used):
    px = atlas.load()
    hits = []
    for k in used:
        u0, v0 = GPL.TILES[k]
        for y in range(v0, v0 + GPL.TS):
            for x in range(u0, u0 + GPL.TS):
                r, g, b, a = px[x, y]
                if a >= 128 and r < 12 and g < 12 and b < 12:
                    hits.append((k, x, y, (r, g, b)))
    return hits


