# -*- coding: utf-8 -*-
"""
工具/check_gas_pump_arrow.py -- offline judge for the gas pump's FACING MARKS.

WHAT IT JUDGES  (2026-10-04, "make the facing readable at a glance" round)

  A. EVERY BODY chevron (the three the previous round shipped: cyl.head.north,
     cyl.head.south, housing.south) points at the SAME WORLD SIDE -- EAST (+X),
     the discharge side.  This is the check candidate A died on, and it is a
     PURE TEXTURE-PLUS-GEOMETRY fact, so it is statically decidable:

       * the project's own uv grammar (pool_render._corners, mirrored by
         pool_lib.build_mc_model) maps "increasing texture u" onto a DIFFERENT
         world axis per face:
             north -> +X    south -> -X    west -> +Z    east -> -Z
         (the same grammar vanilla FaceBakery implements), so a box's north and
         south face CANNOT share one arrow tile -- the tile is mirrored between
         them;
       * which way the chevron's apex points IN THE TILE is read out of the
         SHIPPED PNG (never trusted from a constant): for the pen-coloured
         texels we take the per-column vertical spread and the apex is the end
         where the spread collapses.  That makes the judge able to catch a
         mirrored TILE as well as a flipped uv rect;
       * world_dir = u_axis(face) * sign((apex_x - U1) * (U2 - U1)).

  B. PORT SEMANTICS -- the two REAL sockets (in.* west, out.* east) each carry
     their OWN mark, and the mark says which port it is:

       * the inlet marker must sit on the face whose outward NORMAL is -X, i.e.
         the WEST face of the in.* flange ring        (in 面必须指 -X);
       * the outlet marker must sit on the face whose outward NORMAL is +X,
         i.e. the EAST face of the out.* flange ring  (out 面必须指 +X);
       * the two marks must be DIFFERENT TILES, and the in.* mark must be the
         inlet tile while the out.* mark is the outlet tile (so a swap, or the
         pre-existing "one shared uv rect for both ports", goes RED).

     🔴 GEOMETRY NOTE -- why the chevron itself cannot point along X on those
     two faces.  pool_render._corners maps +u to +Z on a WEST face and to -Z on
     an EAST face; the port axis (-X / +X) is the face NORMAL, i.e. it is not
     in the face plane at all, so NO chevron drawn on the west/east flange face
     can encode a direction along X.  The brief's "in 面必须指 -X / out 面必须指
     +X" is therefore judged as WHICH FACE the mark sits on (its outward
     normal), and the in/out distinction the player can actually read is
     carried by COLOUR (clause C) -- that is also the user's original
     complaint: at night / at range the chevron is unreadable, the colour is
     not.
     🔴 2026-10-06（乙）补一句：上面那段几何结论**最终走到了它的终点** —— 既然端面
        承载不了方向，那支 chevron 就**不该在那里**。现在端面上只剩中性徽记，
        「进 / 出」100% 由色码（本段 C）与流向牌（J 段）承担。

  C. COLOUR CODE, measured from the SHIPPED PNG (never trusted from a
     constant): the dominant opaque colour of the inlet tile must be COOL
     (b > r) and of the outlet tile WARM (r > b), and the two hues must be at
     least MIN_HUE_DEG apart.  That is what makes "进=青 / 出=橙" a decidable
     fact and not a comment: repainting one tile in the other's colour goes RED.

  D. NEUTRALITY OF THE END-FACE MARKS (2026-10-06 user ruling 乙, rewritten):
     the two port marks must NOT express a direction -- every port tile must be
     LEFT-RIGHT MIRROR-IDENTICAL pixel for pixel, and no in-plane apex may be
     readable on it.  🔸 沿革（逐字留，D 的上一版）：
       「D. GLYPH CONVENTION: both port marks carry the chevron with the SAME
        in-tile tip side (+1, tip at the high-u end), read out of the PNG --
        mirroring one tile's paint goes RED.」
     那一版连同它服务的「端面指方向」口径**整支废弃**：用户 2026-10-06 18:30 实机
     截图 + 原话「**你看问题图片，你这个方向箭头全是一个朝向的。**」⇒ 端面读不出
     信息、却像在表达方向。现在的口径 = 用户给的判据逐字：**左右镜像逐像素恒等**。

  E. the mark tiles sit in atlas space that was EMPTY before this round --
     proved live: rebuild the atlas WITHOUT the mark tiles and require the five
     rects to be pure background there, and require no overlap with any
     pre-existing tile rect.

  F. the mark painter touched nothing but its own rects: rebuild the atlas with
     and without the mark tiles and require every differing texel to fall
     inside one of the five rects.

  G. uv rects stay inside the 0..16 model-uv box (the project's own
     check_model_uv rule) and from/to are untouched by construction (we only
     ever rewrite `faces[*].uv`).

H. the LIT twin carries the same marks as the body (else the lit state silently
   loses them).   I. the VERTICAL twin is the horizontal art baked with an exact
   Rz(90) rigid rotation.   J. the FLOW SIGN (2026-10-06): forward -> EAST,
   reversed -> WEST, read out of the shipped PNG.

🔴 2026-10-06「端面标记去方向化（乙）」轮 —— 用户裁定原话：
   「**(乙) 让端面标记不再假装表达方向（中性符号），方向只靠流向牌 + 色码**」
   动因（用户同日 18:30 实机截图）：「**你看问题图片，你这个方向箭头全是一个朝向的。**」
   ⇒ 上一轮加的那两段口径改写：
   * B3 -- 两个法兰的**端面标记不表达方向**（整格左右镜像逐像素恒等），方向语义只剩
     **色码**（B/C 段的冷/暖）与**流向牌**（J 段）。沿革：上一版判的是
     「both port-ring chevrons must read 'to the viewer's right'
      (cross(UP, outward normal); west -> +Z, east -> -Z)」——**整支废弃**。
   * K  -- the REVERSED twin: BODY chevrons -> WEST, the two ports' marks SWAPPED,
     the flow sign -> WEST, and the twin must be the SAME MACHINE (geometry
     byte-identical, only direction-art uv changed).  Before this round the twin
     differed by the sign ALONE, so on a reversed pump the flange colour code said
     "west = IN" while the physics said the opposite -- a false reading.
     🔸 K2b（本轮改写）：反转孪生的端面标记**仍然中性**，且**色码跟着互换后的物理
        流向走**（西面此刻是出气 ⇒ 必须挂暖色）—— 判的是"色码说的是不是真话"，
        不再是"两支 V 在屏幕上读起来一不一样"。

EVERY check ships with an injection self-proof (--inject-all): we mutate a COPY
and require the predicate to go RED.  A check that cannot be made red is not a
check.

NO CHINESE LITERALS IN OUTPUT (GBK console trap) -- all messages are ASCII.

🔴 2026-12-30 现行框架端口口径（取代旧青/橙冷暖色码 + 整格 uv 假定）:
   * C 色码 = 黄铜压环(进) / 紫铜压环(出)，均属暖色系（tile_metal: 取暖金属像素
     mean g/r：黄铜≈0.82 / 紫铜≈0.51）；B3/K2b 按此刻物理流向钉黄铜/紫铜。
   * 端口端面/外缘是 1px=1texel 子矩形采样 ⇒ _uv_tile 改为「完整落在某瓦片格内」；
     反转对调（with_rev_marks）按格内相对位置映射 56 面。
   * M 段 6 条 = 新端口契约（元素 9+9 / 几何==gas_pipe 法兰 10x10 管口 8x8 /
     真开口 / 新框架材质无纯黑无冷色内腔 #1a1816 / 旧纯黑格采样 0 且 BORE>=8 /
     反转态黄铜/紫铜对调）。

usage:  python 工具/check_gas_pump_arrow.py [--inject-all]
"""

import colorsys
import copy
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from PIL import Image                                          # noqa: E402
import gas_pipe_lib as GPL                                     # noqa: E402
import sep_lib as S                                            # noqa: E402
import pump_lib as P                                           # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODEL = os.path.join(ASSETS, "models", "block", "gas_pump_body.json")
MODEL_LIT = os.path.join(ASSETS, "models", "block", "gas_pump_body_lit.json")
#: 2026-10-05 竖形态（生成器把横形态绕 Z 烘转 90°，几何 + 面 + uv/rotation 一起转）。
MODEL_VERT = os.path.join(ASSETS, "models", "block", "gas_pump_body_vert.json")
#: 🔴 2026-10-06「流向牌」轮：反转孪生（只换流向牌 uv，其余逐字节同正转版）。
MODEL_REV = os.path.join(ASSETS, "models", "block", "gas_pump_body_rev.json")
#: 🔴 2026-10-06「每一条方向表达都要翻」轮新增：反转孪生是一整套四份（横/竖 × 灯灭/亮）。
#:   K 段要把这四份都过一遍 —— 只钉横向那一份等于放走「竖泵 / 亮灯泵反转时又指错」。
MODEL_REV_LIT = os.path.join(ASSETS, "models", "block", "gas_pump_body_rev_lit.json")
MODEL_REV_VERT = os.path.join(ASSETS, "models", "block", "gas_pump_body_rev_vert.json")
MODEL_REV_VERT_LIT = os.path.join(ASSETS,
                                  "models", "block", "gas_pump_body_rev_vert_lit.json")
ATLAS = os.path.join(ASSETS, "textures", "block", "gas_pump.png")
PIX = 8.0                       # atlas px per model-uv unit (128 atlas / 16)

# world axis that "increasing texture u" maps onto, per face (project grammar)
U_AXIS = {"north": (1, 0, 0), "south": (-1, 0, 0),
          "west": (0, 0, 1), "east": (0, 0, -1),
          "up": (1, 0, 0), "down": (1, 0, 0)}
# world axis that "increasing texture v" maps onto (v runs TL -> BL), same grammar.
V_AXIS = {"north": (0, -1, 0), "south": (0, -1, 0),
          "west": (0, -1, 0), "east": (0, -1, 0),
          "up": (0, 0, 1), "down": (0, 0, -1)}
EAST = (1, 0, 0)                # the pump's discharge side: out.* sits at x 12.4..16
UP = (0, 1, 0)                  # the VERTICAL body's discharge side: out.* rotates to the top

# the mark tiles: three body chevrons + two port marks (single truth source
# is 工具/pump_lib.py -- nothing below restates a tile coordinate)
BODY_TILES = dict(P.ARROW_TILES)          # arrow : (atlas origin, tip side)
# 🔴 2026-10-06「端面标记去方向化（乙）」轮起：端口标记表**没有 tip 那一维**了
#    —— 见 工具/pump_lib.PORT_MARK_TILES 的沿革。所以取坐标一律走 `tile_origin()`。
PORT_TILES = dict(P.PORT_MARK_TILES)      # port  : (atlas origin,)
MARK_TILES = dict(BODY_TILES)
MARK_TILES.update(PORT_TILES)


def tile_origin(v):
    """标记表的条目有两种形状：箭头 / 流向牌 = ``(atlas origin, tip)``；
    **端面标记**（2026-10-06 乙起）= ``(atlas origin,)``。

    🔴 这是**唯一**的取坐标入口：谁也别再写 `v[0]`（对 2 元组它恰好也对，对 3 元组
       也对 —— 但那种"碰巧都对"正是下一次改表时静默漂移的温床）。
    """
    return v[0] if isinstance(v[0], tuple) else (v[0], v[1])

# port -> (the face whose outward normal is the port axis, the port's own tile)
PORT_FACE = {"in": "west", "out": "east"}          # in.* sits at x 0..2, out.* at 14.4..16
PORT_TILE = {"in": "PORT_IN", "out": "PORT_OUT"}
#: 反转态：**两个法兰的端口标记整体对调**（进 / 出气面互换 ⇒ 色码必须跟着换）。
#:  键仍是「element 名字前缀」—— `in.*` 那 4 件环**物理上**永远在西面，只是反转时
#:  西面变成了**出气口**，所以它该挂橙色的 PORT_OUT。见 工具/pump_lib.FORWARD_PORT_TILES。
PORT_FACE_REV = {"in": "west", "out": "east"}
PORT_TILE_REV = {"in": "PORT_OUT", "out": "PORT_IN"}
MIN_HUE_DEG = 90.0              # teal (~183 deg) vs burnt orange (~24 deg) = ~159 deg
WEST = (-1, 0, 0)               # 反转态：进气在东、出气在西 ⇒ 每支机身箭头都指西

passed = 0
failed = 0


def report(name, ok):
    global passed, failed
    if ok:
        passed += 1
        print("  ok   %s" % name)
    else:
        failed += 1
        print("  RED  %s" % name)


def is_arrow_pen(r, g, b):
    """The BODY chevron paint.  ORANGE (196,96,42) / ORANGE_LO (150,72,30) --
    both have a strongly red-dominant hue; no plate colour in the family
    qualifies."""
    return r > g + 30 and g > b


def is_mark_pen(r, g, b):
    """The PORT-MARK chevron paint.  Both port plates carry the family's cream
    pen (GPL.CREAM_HI = 242,238,227); no plate colour qualifies (the brightest
    plate step is ORANGE_HI 214,118,64)."""
    return min(r, g, b) > 190


# --------------------------------------------------------------------------
# 🔴 2026-10-06（「转向定方向」轮）：FLOW SIGN.  沿革（逐字留）
#   本判据的 A 段判「哪支是箭头」用的 `is_arrow_pen` **只认橙色**
#   （r > g+30 and g > b）—— 那是 2026-10-04 三支**烘死机身箭头**的笔色口径。
#   2026-10-06 用户拍板的流向牌（预览/气体流向标识/_pump_flow_sign.png）用的是
#   **本族的奶油笔**（与两个端口标识同一支），且牌子是 **10 x 1.05 px 的窄条**，
#   所以牌上画的是**实心楔子**而不是 V（V 的两条臂会被 ~16:1 的压扁挤没）。
#   ⇒ 处置：**不动** `is_arrow_pen`（机身箭头那条口径一个字没放宽），
#      给流向牌**另立一条笔色判据** `is_sign_pen`，并**把流向牌纳入本判据的射程**
#      （J 段）—— 不绕开：牌的方向是可读 PNG 判的，正转指东、反转指西。
SIGN_PEN = is_mark_pen      # 奶油笔（GPL.CREAM_HI）；牌底/描边都很暗，不可能命中


def is_sign_pen(r, g, b):
    """The FLOW-SIGN wedge paint: the family's cream pen (same glyph convention
    as the two port marks).  A separate predicate from `is_arrow_pen` on
    purpose -- see the note above (the body chevron pen stays orange-only)."""
    return SIGN_PEN(r, g, b)


# --------------------------------------------------------------------------
# the atlas, with and without the mark tiles
# --------------------------------------------------------------------------
def build_atlas(with_marks):
    extra = tuple(MARK_TILES.keys())
    full_t = dict(GPL.TILES)
    full_p = dict(GPL.PAINTERS)
    if not with_marks:
        GPL.TILES.clear()
        GPL.TILES.update({k: v for k, v in full_t.items() if k not in extra})
        GPL.PAINTERS.clear()
        GPL.PAINTERS.update({k: v for k, v in full_p.items() if k not in extra})
    try:
        return S.build_atlas().convert("RGBA")
    finally:
        GPL.TILES.clear()
        GPL.TILES.update(full_t)
        GPL.PAINTERS.clear()
        GPL.PAINTERS.update(full_p)


# --------------------------------------------------------------------------
# reading facts OUT OF THE PIXELS
# --------------------------------------------------------------------------
def apex_side(img, rect, pen=is_arrow_pen):
    """+1 when the arrow points toward the HIGH-u end of `rect`, -1 toward the
    low-u end, None when the rect holds no arrow paint.

    🔸 沿革（2026-11-21）：旧实现比「前四分之一 vs 后四分之一」的平均竖向
    展开量，只认**雪佛龙**（V 的尾巴宽、尖窄）。用户把机身箭头改成实心
    ``→``（2px 箭杆 + 实心三角头）后，箭杆本身也是窄的 ⇒ 旧启发式会把实心
    箭头读反（实测第一版 D/E 都被读成 -1）。现在改成**形状自适应**：

      * 雪佛龙：最宽的一列是**尾巴**，落在整段涂色的一侧极值 ⇒ 尖在**另一侧**；
      * 实心箭头：最宽的一列是**箭头根部**，落在整段涂色的**内部** ⇒ 尖在
        **同一侧**（相对涂色段中点）。

    两种形状都保留，是为了让注入自证（镜像 uv / 借错瓦片）继续有定义；
    改画法时 `--inject-all` 必须一起跑。
    """
    px = img.load()
    x0, y0, x1, y1 = [int(round(v)) for v in rect]
    cols = []
    for x in range(x0, x1):
        ys = [y for y in range(y0, y1) if pen(*px[x, y][:3])]
        if ys:
            cols.append((x, max(ys) - min(ys)))
    if len(cols) < 4:
        return None
    widest = max(c[1] for c in cols)
    max_cols = [c[0] for c in cols if c[1] == widest]
    first, last = cols[0][0], cols[-1][0]
    at_first = first in max_cols
    at_last = last in max_cols
    if at_first and not at_last:
        # chevron tail at the low-u end -> apex at the high-u end
        return 1
    if at_last and not at_first:
        # chevron tail at the high-u end -> apex at the low-u end
        return -1
    if at_first and at_last:
        # symmetric / flat run: no readable head
        return None
    # solid arrow: the widest column is the head base -> tip on that side
    mid = (first + last) / 2.0
    return 1 if max(max_cols) > mid else -1


def face_image(img, rect, rot, n=16):
    """Re-express one model face as an n x n image, honouring BOTH the uv rect and
    the face's `rotation` field (the project grammar 工具/pool_render._uv_corners:
    corner i samples base[(i+k)%4], k = rotation/90).

    🔴 WHY: the 2026-10-05 vertical model bakes an Rz(90) into the geometry, so a
    face's uv rect is *plus a rotation*.  Reading only the rect (what this checker
    used to do) would read the art un-rotated and report the wrong world
    direction."""
    u1, v1, u2, v2 = rect
    base = [(u1, v1), (u2, v1), (u2, v2), (u1, v2)]        # TL TR BR BL
    k = int(rot) // 90 % 4
    if k:
        base = base[-k:] + base[:-k]
    out = Image.new("RGBA", (n, n))
    po, ps = out.load(), img.load()
    w, h = img.size
    for j in range(n):
        t = (j + 0.5) / n
        for i in range(n):
            s = (i + 0.5) / n
            u = (base[0][0] * (1 - s) * (1 - t) + base[1][0] * s * (1 - t)
                 + base[2][0] * s * t + base[3][0] * (1 - s) * t)
            v = (base[0][1] * (1 - s) * (1 - t) + base[1][1] * s * (1 - t)
                 + base[2][1] * s * t + base[3][1] * (1 - s) * t)
            x = max(0, min(w - 1, int(round(u * PIX))))
            y = max(0, min(h - 1, int(round(v * PIX))))
            po[i, j] = ps[x, y]
    return out


def apex_side_face(img, rect, rot, pen=is_arrow_pen):
    """+1 when the chevron on this face points toward the face's +u (TL->TR),
    -1 toward -u, None when the face carries no chevron paint."""
    return apex_side(face_image(img, rect, rot, 16), (0, 0, 16, 16), pen)


def chevron_dir(img, pen=is_arrow_pen):
    """The direction a chevron points, in the FACE image's (u, v) frame, as a
    unit-ish (du, dv) -- or None when there is no chevron paint.

    Kept for reporting/diagnostics; the vertical body is judged by
    `vertical_bake_ok` (a pixel-exact rigid-rotation test) because a chevron
    that points along the face's *v* is not decidable by an axis-projection
    heuristic alone."""
    px = img.load()
    w, h = img.size
    pts = [(x, y) for y in range(h) for x in range(w) if pen(*px[x, y][:3])]
    if len(pts) < 8:
        return None
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts) / n
    syy = sum((p[1] - my) ** 2 for p in pts) / n
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts) / n
    disc = math.sqrt(max(0.0, (sxx - syy) ** 2 / 4 + sxy * sxy))
    l1 = (sxx + syy) / 2 + disc
    if abs(sxy) > 1e-9:
        ax, ay = sxy, l1 - sxx
    else:
        ax, ay = ((1.0, 0.0) if sxx >= syy else (0.0, 1.0))
    norm = math.hypot(ax, ay)
    if norm < 1e-9:
        return None
    return (ax / norm, ay / norm)


# --- the geometry grammar the vertical bake is judged against -------------------
# (copies of 工具/pool_render._corners + the face normals; these are MC's own
#  facts, not the generator's constants -- so the judge does not just re-run the
#  generator's arithmetic).
FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
          "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
FACE_OF_N = {v: k for k, v in FACE_N.items()}
#: which element faces actually carry the direction art (from 工具/pump_lib.py)
#: 🔴 2026-10-06：加 flow.sign —— 竖泵的流向牌也必须与横泵那块**刚性转 90°**
#: （横的 `up` 面 → 竖的 `west` 面；`north` 两面都留 north），这条一加，
#: 「竖泵上牌子指上」就是判据钉住的，不是口头承诺。
BODY_ARROW_FACES = {"cyl.head": ("north", "south"), "housing": ("south",),
                    "flow.sign": ("up", "north")}


def _rot_z90_v(v):
    dx, dy, dz = v
    return (-dy, dx, dz)


def _rot_z90_p(p):
    x, y, z = p
    return (round(16.0 - y, 6), round(x, 6), round(z, 6))


def _corners(frm, to, face):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "north":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
    if face == "south":
        return [(x1, y1, z1), (x0, y1, z1), (x0, y0, z1), (x1, y0, z1)]
    if face == "west":
        return [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)]
    if face == "east":
        return [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)]
    if face == "up":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    return [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]


def _rot90_img(im, k):
    """Rotate a square image by k*90 in the FACE (u,v) plane; k=1 sends the
    content of (s,t) to (t, n-1-s) -- calibrated against the shipped bake."""
    n = im.width
    out = Image.new("RGBA", (n, n))
    po, ps = out.load(), im.load()
    for j in range(n):
        for i in range(n):
            if k == 0:
                s, t = i, j
            elif k == 1:
                s, t = j, n - 1 - i
            elif k == 2:
                s, t = n - 1 - i, n - 1 - j
            else:
                s, t = n - 1 - j, i
            po[i, j] = ps[s, t]
    return out


def _element(model, name):
    for e in model.get("elements", []):
        if e.get("name") == name:
            return e
    return None


def vertical_bake_ok(hmodel, vmodel, img):
    """🔴 The 2026-10-05 vertical body must be the horizontal body baked with a
    Rz(90) RIGID rotation -- geometry AND art.  This reads the shipped PNG and
    the shipped models and requires, for every directional element:

      * the vertical face keys are the Rz90 images of the horizontal ones;
      * the vertical face IMAGE is a k*90 rotation of the horizontal one (never
        a mirror, never un-rotated);
      * k is exactly the rotation the 3D corner correspondence predicts.

    Returns (ok, notes)."""
    notes = []
    ok = True
    # the Rz90 image of each face normal (geometry, independent of any uv code)
    face_map = {}
    for f, n in FACE_N.items():
        face_map[f] = FACE_OF_N[_rot_z90_v(n)]
    for name in ("housing", "cyl.head", "flow.sign"):
        he, ve = _element(hmodel, name), _element(vmodel, name)
        if he is None or ve is None:
            ok = False
            notes.append("%s missing" % name)
            continue
        for f_h, spec_h in he["faces"].items():
            if f_h not in BODY_ARROW_FACES.get(name, ()):
                continue
            f_v = face_map[f_h]
            if f_v not in ve["faces"]:
                ok = False
                notes.append("%s: horizontal %s -> expected vertical %s (absent)"
                             % (name, f_h, f_v))
                continue
            # geometric corner correspondence -> cyclic shift index
            hc = _corners(he["from"], he["to"], f_h)
            vc = _corners(ve["from"], ve["to"], f_v)
            perm = []
            for p in hc:
                q = _rot_z90_p(p)
                perm.append(vc.index(q) if q in vc else -1)
            shift = None
            for k in range(4):
                if perm == [(0 + k) % 4, (1 + k) % 4, (2 + k) % 4, (3 + k) % 4]:
                    shift = k
            if shift is None:
                ok = False
                notes.append("%s.%s: corner map %s is NOT a rotation (mirror?)"
                             % (name, f_h, perm))
                continue
            H = face_image(img, tuple(spec_h["uv"]), spec_h.get("rotation", 0), 16)
            V = face_image(img, tuple(ve["faces"][f_v]["uv"]),
                           ve["faces"][f_v].get("rotation", 0), 16)
            emp = [k for k in range(4) if _rot90_img(H, k).tobytes() == V.tobytes()]
            if not emp:
                ok = False
                notes.append("%s.%s: vertical art is not any 90-deg rotation of the "
                             "horizontal art" % (name, f_h))
                continue
            if shift not in emp:
                ok = False
                notes.append("%s.%s: art rotated by k=%s, geometry says k=%d"
                             % (name, f_h, emp, shift))
            else:
                notes.append("%s.%s -> %s: rigid rotation k=%d" % (name, f_h, f_v, shift))
    return ok, notes


def arrow_colour_px(img, rect, pen=is_arrow_pen):
    px = img.load()
    x0, y0, x1, y1 = [int(round(v)) for v in rect]
    return sum(1 for y in range(y0, y1) for x in range(x0, x1)
               if pen(*px[x, y][:3]))


def dominant_colour(img, rect, pen=is_mark_pen):
    """(rgb of the most common PLATE texel, its share of the plate texels).
    Read from the SHIPPED PNG -- the plates' colour code is a fact about the
    shipped art, not about a constant in a generator.

    The chevron paint is EXCLUDED: the mark has to stay readable where the
    chevron is not (that is the whole point of the colour code), and on the
    flange ring the tile is squeezed 16:1 / 1:8 onto 1-px-thick strips, so the
    plate -- not the glyph -- is what the player sees."""
    px = img.load()
    x0, y0, x1, y1 = [int(round(v)) for v in rect]
    counts = {}
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b, a = px[x, y]
            if a < 128 or pen(r, g, b):
                continue
            counts[(r, g, b)] = counts.get((r, g, b), 0) + 1
    if not counts:
        return None, 0.0
    col, n = max(counts.items(), key=lambda kv: kv[1])
    return col, n / float(sum(counts.values()))


def hue_deg(rgb):
    h, _s, _v = colorsys.rgb_to_hsv(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    return h * 360.0


def hue_dist(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


# --------------------------------------------------------------------------
# A / B / D -- every mark face, classified and judged
# --------------------------------------------------------------------------
def port_of(name):
    for p in ("in.", "out."):
        if name.startswith(p):
            return p[:-1]
    return None


def mark_faces(model, img):
    """-> (rows, bad).  Each row is a dict:
    {elem, face, uv, tile, apex, face_u, world, port}   (port None = body mark)

    🔴 2026-10-06（乙）：**端口标记那两格不参与"读尖"**。它们画的是左右镜像恒等的
       中性徽记 ⇒ `apex_side()` 天然读不出尖（返回 None），这本就是期望。
       把 None 当 `bad` 会让下游每一条都假红（实测第一版就是），所以这里按
       `hit in PORT_TILES` 分流：端口标记那一路**不读 apex**，中性由 B3/B 段单独判。
    """
    rows, bad = [], []
    for e in model.get("elements", []):
        for face in ("north", "east", "south", "west", "up", "down"):
            spec = (e.get("faces") or {}).get(face)
            if not spec:
                continue
            u1, v1, u2, v2 = spec["uv"]
            rect = (u1 * PIX, v1 * PIX, u2 * PIX, v2 * PIX)
            hit = None
            for k, v in MARK_TILES.items():
                ox, oy = tile_origin(v)
                if (min(rect[0], rect[2]) < ox + 16 and max(rect[0], rect[2]) > ox
                        and min(rect[1], rect[3]) < oy + 16 and max(rect[1], rect[3]) > oy):
                    hit = k
                    break
            if hit is None:
                continue
            if hit in PORT_TILES:
                rows.append(dict(elem=e["name"], face=face, uv=(u1, v1, u2, v2),
                                 tile=hit, apex=None, face_u=None, world=None,
                                 port=port_of(e["name"])))
                continue
            pen = is_arrow_pen
            fi = face_image(img, (u1, v1, u2, v2), spec.get("rotation", 0), 16)
            apex = apex_side(fi, (0, 0, 16, 16), pen)
            if apex is None:
                bad.append("%s.%s: tile %s carries no chevron paint" % (e["name"], face, hit))
                continue
            face_u = apex
            ax = U_AXIS[face]
            world = tuple(face_u * c for c in ax)
            rows.append(dict(elem=e["name"], face=face, uv=(u1, v1, u2, v2), tile=hit,
                             apex=apex, face_u=face_u, world=world,
                             port=port_of(e["name"])))
    return rows, bad


def check_body_direction(rows, bad, target=EAST):
    ok = not bad
    detail = []
    for r in rows:
        if r["port"] is not None:
            continue
        detail.append("%s.%s tile=%s uv=%s -> world=%s"
                      % (r["elem"], r["face"], r["tile"], r["uv"], r["world"]))
        if r["world"] != target:
            ok = False
    if not any(r["port"] is None for r in rows):
        ok = False
        detail.append("no BODY mark face samples any body chevron tile")
    return ok, detail + bad


def check_ports(rows, img, expect=None):
    """B + C + D: the two sockets carry their own, different, colour-coded mark
    on the face whose outward normal is the port's own axis.

    ``expect`` maps an element prefix -> (face, tile) and defaults to the FORWARD
    pairing.  🔴 2026-10-06「每一条方向表达都要翻」轮：反转变体的期望是**对调**的
    （`in.*` 仍站在西面，但反转时西面是**出气口** ⇒ 它该挂 PORT_OUT）。判据与画笔
    读的是同一张表（工具/pump_lib.FORWARD_PORT_TILES 的对调），不在这里另写一份。

    🔴 颜色那一条（C）改按**瓦片**判、不按 element 判：色码是瓦片的属性
    （PORT_IN 恒冷 / PORT_OUT 恒暖），而「哪一个法兰此刻挂哪一枚」由 expect 单独钉。
    对正转基准而言两种写法完全等价（in→PORT_IN），所以 B/C/D 的语义一个字没变。
    """
    expect = expect or {p: (PORT_FACE[p], PORT_TILE[p]) for p in ("in", "out")}
    bad = []
    detail = []
    seen = {}
    for r in rows:
        p = r["port"]
        if p is None:
            continue
        seen.setdefault(p, []).append(r)
        want_face, want_tile = expect[p]
        if r["face"] != want_face:
            bad.append("%s.%s: the %s.* mark must sit on the %s face "
                       "(outward normal %s), not %s"
                       % (r["elem"], r["face"], p, want_face,
                          "-X" if want_face == "west" else "+X", r["face"]))
        if r["tile"] != want_tile:
            bad.append("%s.%s: the %s.* mark must use tile %s, it uses %s"
                       % (r["elem"], r["face"], p, want_tile, r["tile"]))
        # D（2026-10-06 乙重写）—— 端面**不许**表达方向：
        if r["apex"] is not None:
            bad.append("%s.%s: tile %s still yields an in-plane apex reading (%+d) "
                       "-- an end-face mark must not express a direction"
                       % (r["elem"], r["face"], r["tile"], r["apex"]))
        detail.append("%s.%s port=%s tile=%s uv=%s NEUTRAL (no in-plane direction)"
                      % (r["elem"], r["face"], p, r["tile"], r["uv"]))
    for p in ("in", "out"):
        if p not in seen:
            bad.append("no face of any %s.* element samples the %s port mark"
                       % (p, expect[p][1]))
    if "in" in seen and "out" in seen:
        tin = set(r["tile"] for r in seen["in"])
        tout = set(r["tile"] for r in seen["out"])
        if tin & tout:
            bad.append("the inlet and the outlet SHARE a mark tile %s -- that is "
                       "the exact pre-existing bug" % sorted(tin & tout))
        if tin != {expect["in"][1]} or tout != {expect["out"][1]}:
            bad.append("port tiles are not the declared pair: in=%s out=%s"
                       % (sorted(tin), sorted(tout)))
        # C -- 2026-12-30 new-frame colour code: PORT_IN carries the BRASS ring
        #      (inlet) and PORT_OUT the COPPER ring (outlet), both warm.  Measured
        #      from the shipped PNG; old teal/orange paint no longer passes.
        for tile in ("PORT_IN", "PORT_OUT"):
            org = tile_origin(PORT_TILES[tile])
            # D2（2026-10-06 乙新增）：**整格左右镜像必须恒等** —— 判据逐字取用户那句
            # 「把这块瓦片左右镜像后必须逐像素与自己相同（= 无方向性）」。
            if not tile_mirror_ok(img, org):
                bad.append("tile %s is NOT left-right mirror-symmetric -- an end-face "
                           "mark must not express a direction" % tile)
            metal = tile_metal(img, tile)
            want_metal = "brass" if tile == "PORT_IN" else "copper"
            detail.append("tile %s: metal accent=%s (want %s; warm family: brass=in / copper=out)"
                          % (tile, metal, want_metal))
            if metal != want_metal:
                bad.append("tile %s carries the %s accent, expected %s "
                           "(brass=in / copper=out)" % (tile, metal, want_metal))
    return (not bad), detail, bad


def check_ports_rev(rows, img):
    """K2: the reversed twin's sockets -- the SAME two tiles, on the SAME two faces,
    but **swapped between the elements**, because reversing swaps inlet and outlet."""
    return check_ports(rows, img,
                       expect={p: (PORT_FACE_REV[p], PORT_TILE_REV[p]) for p in ("in", "out")})


def check_no_cross_tile_sharing(rows):
    """Two faces may share a mark tile ONLY if their u axes agree."""
    seen = {}
    for r in rows:
        seen.setdefault(r["tile"], {})
        seen[r["tile"]].setdefault(U_AXIS[r["face"]], []).append("%s.%s" % (r["elem"], r["face"]))
    bad = ["tile %s is shared by faces with DIFFERENT texture-u axes: %s"
           % (t, axes) for t, axes in seen.items() if len(axes) > 1]
    return (not bad), bad


# --------------------------------------------------------------------------
# 🔴🔴 2026-10-06「端面标记去方向化（**乙**）」轮 —— 用户裁定，原话：
#   「**(乙) 让端面标记不再假装表达方向（中性符号），方向只靠流向牌 + 色码**」
#   直接动因（用户同日 18:30 实机截图 + 原话）：
#   「**你看问题图片，你这个方向箭头全是一个朝向的。**」
#
#   上一轮本段判的是「端口护圈上那支 V 必须沿 `cross(UP, 朝外法向)` 指」（西 → +Z、
#   东 → −Z，即"玩家正对法兰时指右手边"）。那条口径**内部自洽**，但方向本身是**任意**的：
#   几何上接口面的流向轴恰好**等于端面法向**（in 沿 +X、out 沿 −X），平面 chevron 的
#   平面里不含法向 ⇒ 端面**承载不了**「进出」语义（同一条几何事实写在上面 B 段的
#   GEOMETRY NOTE、以及 工具/sep_lib.PORT_MARK_TILES 的沿革里）。
#   用户在实机上看到的就是它的真相：**全是一个朝向** ⇒ 读不出信息、却像在表达方向。
#
#   本轮口径（唯一真值，与 工具/check_gas_separator.py 的 Q 段读同一句话）：
#     ① **端面标记不表达方向** —— 可判定形式 = 「**整格瓦片左右镜像后逐像素与自己
#        相同**」（`tile_mirror_ok`），且端面上**读不出面内指向**（`apex` 必须为 None）；
#     ② **方向语义只剩两处真值源**：**色码**（PORT_IN 冷 / PORT_OUT 暖，C 段按瓦片钉住）
#        与**流向牌**（J 段按出货 PNG 读：正转 → EAST、反转 → WEST）。
#     ③ 反转态必须让 ① 与 ② **一起**跟着物理流向翻（K2 换瓦片、K2b 判色码与流向自洽）。
FACE_NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
               "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
#: u 增大落到哪个世界轴（工具/pool_render._corners）——
#: 🔸 沿革：`ring_arrow_dir()`（旧口径 `cross(UP, 法向)`）本轮删除，`FACE_NORMAL` 保留，
#:    因为它仍是「哪个面是哪个口」这条事实的文档（L / B 段的面名核对也用它）。


def tile_mirror_ok(img, org):
    """整格 16x16 瓦片（图集左上角 `org`）是否 **左右镜像后逐像素与自己相同**。

    🔴 这就是用户给的判据逐字落地：「把这块瓦片左右镜像后必须逐像素与自己相同
       （= 无方向性）」。镜像轴落在列 7 与列 8 之间（x ↔ 15-x）。
    """
    ox, oy = org
    px = img.load()
    for y in range(16):
        for x in range(16):
            if px[ox + x, oy + y] != px[ox + 15 - x, oy + y]:
                return False
    return True


def tile_metal(img, tile):
    """2026-12-30 现行框架端面瓦片的**金属色码**：'brass' / 'copper' / None.

    暖瓷底/深暖炭开口都不算（r-b 小或太暗）；只看暖色金属压环像素
    （r>=100 且 r-b>=40），按 g/r 比例区分：黄铜 g/r≈0.82，紫铜 g/r≈0.51。
    旧青/冷色瓦片没有暖金属像素 ⇒ None ⇒ 红。"""
    org = tile_origin(PORT_TILES[tile])
    px = img.load()
    acc = []
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[org[0] + x, org[1] + y]
            if a < 128:
                continue
            if r >= 100 and r - b >= 40:
                acc.append((r, g, b))
    if len(acc) < 8:
        return None
    mr = sum(c[0] for c in acc) / float(len(acc))
    mg = sum(c[1] for c in acc) / float(len(acc))
    mb = sum(c[2] for c in acc) / float(len(acc))
    if not mr > mb + 10:
        return None
    return "brass" if mg >= 0.65 * mr else "copper"


def check_port_marks_neutral(rows, img, flow_west):
    """B3 / K2b：两个法兰的**端面标记不表达方向**，方向语义只由**色码**承担，
    且色码与**此刻的物理流向**自洽。

    2026-12-30 新框架口径：色码 = 黄铜压环(进) / 紫铜压环(出)，均属暖色系
    （取代旧「青=冷 / 橙=暖」）。``flow_west``：``'in'`` = 此刻西面是进气口
    （西=黄铜 / 东=紫铜）；``'out'`` = 反转（西=紫铜 / 东=黄铜）。
    """
    bad, detail = [], []
    seen = {}
    for r in rows:
        if r["port"] is None:
            continue
        seen.setdefault(r["face"], set()).add(r["tile"])
        if r["apex"] is not None:
            bad.append("%s.%s: the end-face mark still reads an in-plane direction "
                       "(apex=%+d) -- it must be neutral" % (r["elem"], r["face"], r["apex"]))
    for face in ("west", "east"):
        tiles = sorted(seen.get(face, ()))
        if len(tiles) != 1:
            bad.append("expected exactly one end-face mark tile on the %s face, got %s"
                       % (face, tiles))
            continue
        tile = tiles[0]
        if not tile_mirror_ok(img, tile_origin(PORT_TILES[tile])):
            bad.append("tile %s (on the %s face) is NOT left-right mirror-symmetric -- "
                       "an end-face mark must not express a direction" % (tile, face))
        metal = tile_metal(img, tile)
        want = "brass" if ((face == "west") == (flow_west == "in")) else "copper"
        detail.append("%s face: tile=%s mirror-symmetric, metal=%s (want %s for "
                      "flow_west=%s)  <-- brass=in / copper=out is the direction truth source"
                      % (face, tile, metal, want, flow_west))
        if metal != want:
            bad.append("the %s face carries a %s-coded tile but the physical flow says "
                       "it is the %s port" % (face, metal, want))
    if len(seen) != 2:
        bad.append("expected the two end-face mark faces (west/east), got %s"
                   % sorted(seen))
    return (not bad), detail, bad


# --------------------------------------------------------------------------
# K. the REVERSED twin: EVERY direction expression flips with the shaft
# --------------------------------------------------------------------------
# 哪些瓦片算「方向 / 端口色标记」—— 反转孪生只许在这些面上与正转版分叉。
# 由各表拼出来，不另写一份清单：三支机身箭头 + 两枚端口牌 + 两枚法兰侧面板 +
# 两枚流向牌。
def art_tiles():
    t = set(BODY_TILES) | set(PORT_TILES) | set(P.SIGN_TILES)
    t |= set(P.PORT_COVER_TILES.values())
    return t


def _uv_tile(uv):
    """这个 uv 矩形（0..16）落在哪一枚瓦片格里（整格或子矩形；跨格/出界 ⇒ None）。

    2026-12-30：新端口端面/外缘是 1px=1texel 的子矩形采样，旧「必须整格相等」
    只把整格 uv 认成方向瓦片 ⇒ 改成「矩形完整落在某枚瓦片格内」判定（K3 口径）。"""
    px = [v * PIX for v in uv]
    x0, y0, x1, y1 = min(px[0], px[2]), min(px[1], px[3]), max(px[0], px[2]), max(px[1], px[3])
    for k, org in GPL.TILES.items():
        if (x0 >= org[0] - 1e-4 and x1 <= org[0] + 16 + 1e-4
                and y0 >= org[1] - 1e-4 and y1 <= org[1] + 16 + 1e-4):
            return k
    return None


def _remap_uv_tile(uv, mapping):
    """若 uv 完整落在 mapping 里某枚源瓦片格内 ⇒ 平移格内相对位置到目标瓦片格。"""
    px = [v * PIX for v in uv]
    x0, y0, x1, y1 = min(px[0], px[2]), min(px[1], px[3]), max(px[0], px[2]), max(px[1], px[3])
    for src, dst in mapping.items():
        if src not in GPL.TILES or dst not in GPL.TILES:
            continue
        ox, oy = GPL.TILES[src]
        dx, dy = GPL.TILES[dst]
        if (x0 >= ox - 1e-4 and x1 <= ox + 16 + 1e-4
                and y0 >= oy - 1e-4 and y1 <= oy + 16 + 1e-4):
            nu = [round((dx + x1 - ox) / PIX, 4), round((dy + y1 - oy) / PIX, 4),
                  round((dx + x0 - ox) / PIX, 4), round((dy + y0 - oy) / PIX, 4)]
            if uv[0] <= uv[2]:
                nu[0], nu[2] = nu[2], nu[0]
            if uv[1] <= uv[3]:
                nu[1], nu[3] = nu[3], nu[1]
            return nu, True
    return uv, False


def check_rev_only_art(fwd, rev):
    """The reversed twin must be the forward twin with **geometry byte-identical**
    and only DIRECTION-ART uv changed.  Any moved vertex, any changed non-art face,
    or any changed element set goes RED -- that is what keeps 'the twin is the same
    machine' a fact instead of a promise."""
    bad = []
    fa = {e.get("name"): e for e in fwd.get("elements", [])}
    rb = {e.get("name"): e for e in rev.get("elements", [])}
    if set(fa) != set(rb):
        return (False, ["element name sets differ: %s"
                        % (sorted(set(fa) ^ set(rb))[:6],)])
    arts = art_tiles()
    for n, e in fa.items():
        o = rb[n]
        if (list(e["from"]) != list(o["from"])
                or list(e["to"]) != list(o["to"])):
            bad.append("%s: the twin MOVED THE GEOMETRY (%s..%s vs %s..%s)"
                       % (n, e["from"], e["to"], o["from"], o["to"]))
        if set(e.get("faces") or {}) != set(o.get("faces") or {}):
            bad.append("%s: face-key sets differ" % n)
            continue
        for f, spec in e["faces"].items():
            osp = o["faces"][f]
            if (spec["uv"] == osp["uv"]
                    and int(spec.get("rotation", 0)) == int(osp.get("rotation", 0))):
                continue
            ka, kb = _uv_tile(spec["uv"]), _uv_tile(osp["uv"])
            if ka not in arts and kb not in arts:
                bad.append("%s.%s: the twin changed a NON-direction face (%s=%s -> %s=%s)"
                           % (n, f, ka, spec["uv"], kb, osp["uv"]))
    return (not bad), bad


# --------------------------------------------------------------------------
# E / F -- the mark tiles live in empty atlas space and touch nothing else
# --------------------------------------------------------------------------
def check_free_space(plain_atlas):
    bad = []
    for k, v in MARK_TILES.items():
        ox, oy = tile_origin(v)
        org = (ox, oy)
        # (a) pre-existing tiles must not be overlapped
        for other, (u, w) in GPL.TILES.items():
            if other in MARK_TILES:
                continue
            if u < ox + 16 and u + 16 > ox and w < oy + 16 and w + 16 > oy:
                bad.append("%s at %s overlaps the existing tile %s at %s"
                           % (k, org, other, (u, w)))
        # (b) that rect must have been pure background before this round
        px = plain_atlas.load()
        colours = set(px[x, y] for y in range(oy, oy + 16) for x in range(ox, ox + 16))
        if colours != {(26, 24, 22, 255)}:
            bad.append("%s at %s was NOT empty before the round: %d distinct colours %s"
                       % (k, org, len(colours), sorted(colours)[:4]))
    return (not bad), bad


def check_diff_confined(old_atlas, new_atlas):
    pa, pb = old_atlas.load(), new_atlas.load()
    outside = []
    n = 0
    for y in range(new_atlas.height):
        for x in range(new_atlas.width):
            if pa[x, y] != pb[x, y]:
                n += 1
                if not any(ox <= x < ox + 16 and oy <= y < oy + 16
                           for ox, oy in (tile_origin(v) for v in MARK_TILES.values())):
                    outside.append((x, y))
    return (not outside), n, outside[:6]


# --------------------------------------------------------------------------
def check_uv_in_box(model):
    bad = []
    for e in model.get("elements", []):
        for face, spec in (e.get("faces") or {}).items():
            if any(c < 0 or c > 16.0 for c in spec["uv"]):
                bad.append("%s.%s uv=%s outside 0..16" % (e["name"], face, spec["uv"]))
    return (not bad), bad


# --------------------------------------------------------------------------
# M. 2026-12-30 NEW-FRAME PORT CONTRACT (replaces the old teal/orange + pure
#    black bore clauses; equivalent to the preview's port_contract_checks 6)
# --------------------------------------------------------------------------
def _coverage_at_tip(els, axis, tip, bore):
    o = [i for i in range(3) if i != axis]
    (b0, b1), (b2, b3) = bore
    step = 0.5
    total = covered = 0
    x = b0 + step / 2.0
    while x < b1:
        y = b2 + step / 2.0
        while y < b3:
            p = [0.0, 0.0, 0.0]
            p[o[0]], p[o[1]], p[axis] = x, y, tip
            total += 1
            for e in els:
                lo, hi = e["from"], e["to"]
                if not (min(lo[axis], hi[axis]) - 1e-6 <= tip <= max(lo[axis], hi[axis]) + 1e-6):
                    continue
                if all(min(lo[k], hi[k]) - 1e-6 <= p[k] <= max(lo[k], hi[k]) + 1e-6
                       for k in (o[0], o[1])):
                    covered += 1
                    break
            y += step
        x += step
    return covered / float(total or 1)


def _cell_of_px(u, v, names):
    for nm in names:
        tx, ty = P.TILES_NEW[nm]
        if tx <= u < tx + 16 and ty <= v < ty + 16:
            return nm
    return None


def port_contract_checks(body, rev, img):
    """New port contract (6 clauses). Returns list of (name, ok, detail)."""
    out = []
    els = body.get("elements", [])
    in_els = [e for e in els if (e.get("name") or "").startswith("in.")]
    out_els = [e for e in els if (e.get("name") or "").startswith("out.")]
    want_in = sorted(["in.back"] + ["in.ring%d" % i for i in range(4)]
                     + ["in.wall%d" % i for i in range(4)])
    want_out = sorted(["out.back"] + ["out.ring%d" % i for i in range(4)]
                      + ["out.wall%d" % i for i in range(4)])
    ok1 = (len(in_els) == 9 and len(out_els) == 9
           and sorted(e["name"] for e in in_els) == want_in
           and sorted(e["name"] for e in out_els) == want_out)
    out.append(("M1 port elements in./out. 9+9 (hollow_port names)", ok1,
                "in=%d out=%d" % (len(in_els), len(out_els))))

    block_dir = os.path.join(ASSETS, "models", "block")
    with open(os.path.join(block_dir, "gas_pipe_arm_west.json"), encoding="utf-8") as fh:
        gas_arm = json.load(fh)["elements"][0]
    with open(os.path.join(block_dir, "gas_pipe_rim_west.json"), encoding="utf-8") as fh:
        gas_rim = json.load(fh)["elements"][0]
    pipe_tube = (gas_arm["from"][1], gas_arm["to"][1])
    pipe_flange = (gas_rim["from"][1], gas_rim["to"][1])

    def bbox(reg):
        lo = [min(e["from"][i] for e in reg) for i in range(3)]
        hi = [max(e["to"][i] for e in reg) for i in range(3)]
        return lo, hi

    ok2 = True
    det2 = []
    for tag, reg, tip in (("in", in_els, 0.0), ("out", out_els, 16.0)):
        rings = [e for e in reg if ".ring" in e["name"]]
        walls = [e for e in reg if ".wall" in e["name"]]
        rlo, rhi = bbox(rings)
        wlo, whi = bbox(walls)
        flange = (rlo[1], rhi[1])
        mouth = (wlo[1], whi[1])
        tip_x = rlo[0] if tip < 8 else rhi[0]
        good = (flange == pipe_flange and mouth == pipe_tube
                and abs(tip_x - tip) < 1e-9 and (rlo[2], rhi[2]) == pipe_flange)
        ok2 = ok2 and good
        det2.append("%s flange y/z=%s mouth y/z=%s end x=%s" % (tag, flange, mouth, tip_x))
    out.append(("M2 geometry == gas_pipe (flange 10x10 / mouth 8x8 / x=0&16)", ok2,
                "; ".join(det2)))

    ok3 = True
    det3 = []
    for tip in (0.0, 16.0):
        c8 = _coverage_at_tip(els, 0, tip, ((4, 12), (4, 12)))
        c6 = _coverage_at_tip(els, 0, tip, ((5, 11), (5, 11)))
        det3.append("x=%g: 8x8 cov=%.0f%% 6x6 cov=%.0f%%" % (tip, c8 * 100, c6 * 100))
        ok3 = ok3 and c8 < 0.9 and c6 < 0.9
    out.append(("M3 true open mouth (end face uncovered)", ok3, "; ".join(det3)))

    px = img.load()
    conn = Image.open(os.path.join(ASSETS, "textures", "block",
                                   "gas_pipe_pipes_connected.png")).convert("RGBA")
    gp_col = conn.getpixel((24 + 4, 16 + 4))[:3]
    dark_in = (26, 24, 22)

    def tile_cols(nm):
        tx, ty = P.TILES_NEW[nm]
        return set(px[tx + x, ty + y][:3] for y in range(16) for x in range(16))

    bore_cols = tile_cols("BORE")
    ok4 = (dark_in in bore_cols and gp_col == dark_in
           and all(c != (0, 0, 0) for c in bore_cols))
    det4 = ["gas_pipe bore color=%s; BORE has #1a1816=%s pure_black=%s"
            % (gp_col, dark_in in bore_cols, any(c == (0, 0, 0) for c in bore_cols))]
    for nm in ("PORT_IN", "PORT_OUT", "PUMP_CIN", "PUMP_COUT", "BORE"):
        cols = tile_cols(nm)
        pb = [c for c in cols if c == (0, 0, 0)]
        cool = [c for c in cols if c[2] > c[0] + 10]
        good = (not pb) and (not cool) and len(cols) <= 8
        ok4 = ok4 and good
        det4.append("%s: colors=%d black=%d cool=%d" % (nm, len(cols), len(pb), len(cool)))
    out.append(("M4 new-frame material (no pure black, no cool, #1a1816, <=8 colors)",
                ok4, "; ".join(det4)))

    n_black = n_bore = 0
    for e in els:
        for spec in (e.get("faces") or {}).values():
            u = (spec["uv"][0] + spec["uv"][2]) / 2.0 * PIX
            v = (spec["uv"][1] + spec["uv"][3]) / 2.0 * PIX
            if (64 <= u < 80 and 0 <= v < 16) or (0 <= u < 16 and 32 <= v < 48):
                n_black += 1
            if 96 <= u < 112 and 112 <= v < 128:
                n_bore += 1
    ok5 = (n_black == 0 and n_bore >= 8)
    out.append(("M5 body no old pure-black cell sampling; BORE faces >= 8",
                ok5, "pure_black_cell_faces=%d BORE_faces=%d" % (n_black, n_bore)))

    in_west_rev, out_east_rev = set(), set()
    for e in rev.get("elements", []):
        n = e.get("name") or ""
        for f, spec in (e.get("faces") or {}).items():
            u = (spec["uv"][0] + spec["uv"][2]) / 2.0 * PIX
            v = (spec["uv"][1] + spec["uv"][3]) / 2.0 * PIX
            c = _cell_of_px(u, v, ("PORT_IN", "PORT_OUT", "PUMP_CIN", "PUMP_COUT"))
            if c in ("PORT_IN", "PORT_OUT"):
                if n.startswith("in.") and f == "west":
                    in_west_rev.add(c)
                if n.startswith("out.") and f == "east":
                    out_east_rev.add(c)
    ok6 = (in_west_rev == {"PORT_OUT"} and out_east_rev == {"PORT_IN"})
    out.append(("M6 reversed port metal swapped (west=copper/out, east=brass/in)",
                ok6, "in.west=%s out.east=%s" % (sorted(in_west_rev), sorted(out_east_rev))))
    return out


# --------------------------------------------------------------------------
# J. the FLOW SIGN (2026-10-06「转向定方向」轮)
# --------------------------------------------------------------------------
# Which sign tile each state must carry, and which world side the wedge on it
# must point at.  The tile truth source is 工具/pump_lib.SIGN_TILES (nothing
# below restates a tile coordinate; the uv rects are derived from it).
SIGN_STATE = (
    # (state label, model file, tile key, world side the wedge must point at)
    ("forward", "gas_pump_body.json", "PUMP_SIGN_F", EAST),
    ("reversed", "gas_pump_body_rev.json", "PUMP_SIGN_R", (-1, 0, 0)),
)


def sign_uv_rect(key):
    """The 0..16 model-uv rect covering the WHOLE sign tile `key`."""
    ox, oy = P.SIGN_TILES[key][0]
    return [ox / PIX, oy / PIX, (ox + 16) / PIX, (oy + 16) / PIX]


def sign_rows(model, img):
    """Every face of `model` that samples a flow-sign tile, classified:
    {elem, face, tile, apex, world}.  Judged with `is_sign_pen` (the cream
    wedge pen), never `is_arrow_pen` -- see the 沿革 above `is_sign_pen`."""
    rows = []
    for e in model.get("elements", []):
        for face in ("north", "east", "south", "west", "up", "down"):
            spec = (e.get("faces") or {}).get(face)
            if not spec:
                continue
            u1, v1, u2, v2 = spec["uv"]
            rect = (u1 * PIX, v1 * PIX, u2 * PIX, v2 * PIX)
            hit = None
            for k, (org, _tip) in P.SIGN_TILES.items():
                ox, oy = org
                if (min(rect[0], rect[2]) < ox + 16 and max(rect[0], rect[2]) > ox
                        and min(rect[1], rect[3]) < oy + 16 and max(rect[1], rect[3]) > oy):
                    hit = k
                    break
            if hit is None:
                continue
            fi = face_image(img, (u1, v1, u2, v2), spec.get("rotation", 0), 16)
            apex = apex_side(fi, (0, 0, 16, 16), is_sign_pen)
            world = None if apex is None else tuple(apex * c for c in U_AXIS[face])
            rows.append(dict(elem=e["name"], face=face, tile=hit, apex=apex, world=world))
    return rows


def check_sign(rows, want_tile, want_world):
    """One state's flow sign: EVERY face carrying a sign tile must carry the
    state's OWN tile and point at the state's OWN world side."""
    bad, detail = [], []
    for r in rows:
        detail.append("%s.%s tile=%s apex=%s -> world=%s"
                      % (r["elem"], r["face"], r["tile"], r["apex"], r["world"]))
        if r["apex"] is None:
            bad.append("%s.%s: tile %s carries no cream wedge"
                       % (r["elem"], r["face"], r["tile"]))
            continue
        if r["tile"] != want_tile:
            bad.append("%s.%s samples %s, this state must carry %s"
                       % (r["elem"], r["face"], r["tile"], want_tile))
        if r["world"] != want_world:
            bad.append("%s.%s points %s, this state must point %s"
                       % (r["elem"], r["face"], r["world"], want_world))
    if not rows:
        bad.append("no face of this model samples any flow-sign tile")
    return (not bad), detail, bad


# --------------------------------------------------------------------------
def load():
    with open(MODEL, encoding="utf-8") as fh:
        model = json.load(fh)
    return model, Image.open(ATLAS).convert("RGBA")


def _swap_port_tiles(model, a, b):
    """Injection helper: rewrite every face that samples tile `a` so that it
    samples tile `b` instead, preserving the in-tile relative sub-rectangle
    (2026-12-30: port faces are 1px=1texel sub-rect uv samples)."""
    m = copy.deepcopy(model)
    for e in m.get("elements", []):
        for face, spec in (e.get("faces") or {}).items():
            if _uv_tile(spec["uv"]) == a:
                nu, hit = _remap_uv_tile(spec["uv"], {a: b})
                if hit:
                    spec["uv"] = nu
    return m


def main():
    inject = "--inject-all" in sys.argv
    model, img = load()
    model_lit = json.load(open(MODEL_LIT, encoding="utf-8"))
    plain = build_atlas(False)
    marked = build_atlas(True)

    rows, bad_rows = mark_faces(model, img)

    print("=== A. every BODY chevron points at the SAME world side (EAST) ===")
    ok_a, detail_a = check_body_direction(rows, bad_rows)
    report("body chevrons -> EAST  (%d body faces)"
           % len([r for r in rows if r["port"] is None]), ok_a)
    for d in detail_a:
        print("       %s" % d)

    print("=== B/C/D. the two sockets carry their own metal-coded mark ===")
    ok_b, detail_b, bad_b = check_ports(rows, img)
    report("in.* -> WEST face / PORT_IN tile (brass), out.* -> EAST face / PORT_OUT tile (copper), "
           "distinct + warm-coded", ok_b)
    for d in detail_b:
        print("       %s" % d)
    for d in bad_b:
        print("     !! %s" % d)

    print("=== B2. no mark tile is shared across DIFFERENT texture-u axes ===")
    ok_b2, bad_b2 = check_no_cross_tile_sharing(rows)
    report("no cross-axis tile sharing", ok_b2)
    for d in bad_b2:
        print("     !! %s" % d)

    print("=== E. mark tiles sit in atlas space that was EMPTY ===")
    ok_e, bad_e = check_free_space(plain)
    # 🔴 2026-10-06：这句原来把格数写死成 "5"。本轮多了 ARROW_HS_P（反转态用的
    #    housing 箭头）⇒ 改成按 MARK_TILES 现算，免得下一次加格时**报告说谎**
    #    （判据本身一直是按表遍历的，只有这句话是字面量）。
    report("%d mark tiles: no overlap with any pre-existing tile, blank before"
           % len(MARK_TILES), ok_e)
    for d in bad_e:
        print("     !! %s" % d)

    print("=== F. the mark painters touched only their own rects ===")
    ok_f, n_f, out_f = check_diff_confined(plain, marked)
    report("atlas diff = %d texels, all inside the %d mark rects"
           % (n_f, len(MARK_TILES)), ok_f)
    for d in out_f:
        print("     !! outside: %s" % (d,))

    print("=== B3. the two end-face port marks are NEUTRAL; the COLOUR CODE carries "
          "the direction (2026-10-06 user ruling 乙) ===")
    # 🔴 用户裁定原话：「(乙) 让端面标记不再假装表达方向（中性符号），方向只靠流向牌
    #    + 色码」；动因 = 用户 18:30 实机截图 + 「你这个方向箭头全是一个朝向的。」
    ok_b3, detail_b3, bad_b3 = check_port_marks_neutral(rows, img, "in")
    report("forward: both end-face marks are left-right mirror-identical (no direction) "
           "AND the metal code matches the physical flow (west = IN = brass)", ok_b3)
    for d in detail_b3:
        print("       %s" % d)
    for d in bad_b3:
        print("     !! %s" % d)

    print("=== G. uv stays inside the 0..16 model box (body + lit) ===")
    ok_g1, bad_g1 = check_uv_in_box(model)
    ok_g2, bad_g2 = check_uv_in_box(model_lit)
    report("all uv components within 0..16 (gas_pump_body + gas_pump_body_lit)",
           ok_g1 and ok_g2)
    for d in bad_g1 + bad_g2:
        print("     !! %s" % d)

    print("=== H. the lit twin carries the SAME port marks ===")
    lit_rows, _ = mark_faces(model_lit, img)
    lit_tiles = sorted(set(r["tile"] for r in lit_rows))
    body_tiles = sorted(set(r["tile"] for r in rows))
    report("gas_pump_body_lit.json marks = %s (body = %s)" % (lit_tiles, body_tiles),
           lit_tiles == body_tiles and bool(body_tiles))

    # ---- I. the VERTICAL twin (axis_along_first=true), 2026-10-05 ------------------
    print("=== I. the VERTICAL body: rigid Rz90 bake + sockets -> TOP/BOTTOM ===")
    vmodel = json.load(open(MODEL_VERT, encoding="utf-8"))
    vrows, vbad = mark_faces(vmodel, img)
    ok_i, notes_i = vertical_bake_ok(model, vmodel, img)
    report("vertical directional art is the horizontal art RIGIDLY rotated by Rz90 "
           "(arrow direction follows the geometry)", ok_i)
    for d in notes_i:
        print("       %s" % d)
    v_face = {}
    for r in vrows:
        if r["port"] is not None:
            v_face.setdefault(r["port"], set()).add(r["face"])
    want_face = {"in": {"down"}, "out": {"up"}}
    report("vertical sockets: in.* on the DOWN face, out.* on the UP face  (got %s)"
           % {k: sorted(v) for k, v in v_face.items()}, v_face == want_face)
    if inject:
        # a) drop a rotation field -> the baked rotation is lost -> RED
        m = copy.deepcopy(vmodel)
        for e in m["elements"]:
            if e["name"] == "housing" and "south" in e["faces"]:
                e["faces"]["south"].pop("rotation", None)
                break
        okv, _ = vertical_bake_ok(model, m, img)
        report("injV1: drop housing.south's rotation in the vertical model -> RED", not okv)
        # b) leave the art UN-rotated (a plain rect copy) -> RED
        m = copy.deepcopy(vmodel)
        for e in m["elements"]:
            if e["name"] == "housing" and "south" in e["faces"]:
                e["faces"]["south"]["uv"] = [14.0, 12.0, 16.0, 14.0]
                e["faces"]["south"]["rotation"] = 0
                break
        okv2, _ = vertical_bake_ok(model, m, img)
        report("injV2: leave housing.south's art un-rotated -> RED", not okv2)
        # c) put the outlet mark back on the horizontal (south) face -> RED
        m = copy.deepcopy(vmodel)
        for e in m["elements"]:
            if e["name"] == "out.ring0" and "up" in e["faces"]:
                e["faces"]["south"] = dict(e["faces"]["up"])
                del e["faces"]["up"]
                break
        r, bd = mark_faces(m, img)
        vf = {}
        for rr in r:
            if rr["port"] is not None:
                vf.setdefault(rr["port"], set()).add(rr["face"])
        report("injV3: move the vertical outlet mark onto the south face -> RED",
               vf != want_face)
        # injV4（2026-10-06）：竖泵的**流向牌**也必须刚性烘 —— 把它的 rotation 抠掉 ⇒ RED
        m = copy.deepcopy(vmodel)
        for e in m["elements"]:
            if e["name"] == "flow.sign" and "west" in e["faces"]:
                e["faces"]["west"].pop("rotation", None)
                break
        okv4, _ = vertical_bake_ok(model, m, img)
        report("injV4: drop the vertical flow sign's rotation -> RED", not okv4)

    # ---- J. the FLOW SIGN (2026-10-06) -------------------------------------
    print("=== J. FLOW SIGN: forward -> EAST, reversed -> WEST (read out of the PNG) ===")
    sign_models = {}
    sign_ok = True
    for state, fname, tile, world in SIGN_STATE:
        m = model if fname == "gas_pump_body.json" else json.load(
            open(os.path.join(ASSETS, "models", "block", fname), encoding="utf-8"))
        sign_models[state] = m
        rows_j = sign_rows(m, img)
        ok_j, detail_j, bad_j = check_sign(rows_j, tile, world)
        sign_ok = sign_ok and ok_j
        report("%-8s (%s): every sign face carries %s and points %s (%d face(s))"
               % (state, fname, tile, "EAST" if world == EAST else "WEST", len(rows_j)),
               ok_j)
        for d in detail_j:
            print("       %s" % d)
        for d in bad_j:
            print("     !! %s" % d)

    # ---- K. the REVERSED twin: every direction expression flips --------------
    print("=== K. REVERSED twin: body chevrons -> WEST, ports swapped, only art "
          "changed ===")
    rev = json.load(open(MODEL_REV, encoding="utf-8"))
    rev_lit = json.load(open(MODEL_REV_LIT, encoding="utf-8"))
    rev_vert = json.load(open(MODEL_REV_VERT, encoding="utf-8"))
    rows_rv, bad_rv = mark_faces(rev, img)
    ok_k1, detail_k1 = check_body_direction(rows_rv, bad_rv, WEST)
    report("K1: every BODY chevron on the reversed twin points WEST (%d face(s))"
           % len([r for r in rows_rv if r["port"] is None]), ok_k1)
    for d in detail_k1:
        print("       %s" % d)

    ok_k2, detail_k2, bad_k2 = check_ports_rev(rows_rv, img)
    report("K2: the reversed twin SWAPS the two ports' marks "
           "(in.* -> PORT_OUT on the west face, out.* -> PORT_IN on the east)", ok_k2)
    for d in detail_k2:
        print("       %s" % d)
    for d in bad_k2:
        print("     !! %s" % d)

    ok_k2b, detail_k2b, bad_k2b = check_port_marks_neutral(rows_rv, img, "out")
    report("K2b: the reversed twin's end-face marks are still NEUTRAL, and the metal "
           "code follows the SWAPPED flow (west = OUT = copper)", ok_k2b)
    for d in detail_k2b:
        print("       %s" % d)
    for d in bad_k2b:
        print("     !! %s" % d)

    ok_k3, bad_k3 = check_rev_only_art(model, rev)
    report("K3: the twin is the SAME MACHINE -- geometry byte-identical, only "
           "direction-art uv changed", ok_k3)
    for d in bad_k3:
        print("     !! %s" % d)

    ok_k4, notes_k4 = vertical_bake_ok(rev, rev_vert, img)
    report("K4: the reversed VERTICAL twin is the reversed horizontal one baked "
           "with Rz90", ok_k4)
    for d in notes_k4:
        print("       %s" % d)

    lit_rv_rows, _ = mark_faces(rev_lit, img)
    report("K5: gas_pump_body_rev_lit carries the same marks as gas_pump_body_rev",
           sorted(set(r["tile"] for r in lit_rv_rows))
           == sorted(set(r["tile"] for r in rows_rv))
           and bool(rows_rv))

    print("=== M. NEW-FRAME PORT CONTRACT (2026-12-30, 6 clauses) ===")
    for nm, okm, detm in port_contract_checks(model, rev, img):
        report(nm, okm)
        print("       %s" % detm)

    if inject:
        print("=== injections (each must go RED) ===")
        # 1) flip one body arrow face's uv rect horizontally (cyl.head.south)
        m = copy.deepcopy(model)
        for e in m["elements"]:
            if e["name"] == "cyl.head" and "south" in e["faces"]:
                u1, v1, u2, v2 = e["faces"]["south"]["uv"]
                e["faces"]["south"]["uv"] = [u2, v1, u1, v2]
                break
        r, bd = mark_faces(m, img)
        ok1, _ = check_body_direction(r, bd)
        report("inj1: mirror cyl.head.south's uv -> RED", not ok1)

        # 2) let cyl.head.south borrow cyl.head.north's tile (the exact bug:
        #    a box's two opposite faces sharing one unmirrored tile)
        m = copy.deepcopy(model)
        for e in m["elements"]:
            if e["name"] == "cyl.head" and "south" in e["faces"]:
                e["faces"]["south"]["uv"] = [10.0, 12.0, 12.0, 14.0]
                break
        r, bd = mark_faces(m, img)
        ok2, _ = check_body_direction(r, bd)
        report("inj2: north/south share one tile -> RED", not ok2)

        # 3) mirror the PAINT inside cyl.head.north's tile (flip the art)
        t = img.copy()
        px = t.load()
        ox, oy = BODY_TILES["ARROW_HEAD_P"][0]
        src = [[px[ox + x, oy + y] for y in range(16)] for x in range(16)]
        for x in range(16):
            for y in range(16):
                px[ox + x, oy + y] = src[15 - x][y]
        r, bd = mark_faces(model, t)
        ok3, _ = check_body_direction(r, bd)
        report("inj3: mirror the paint in one body tile -> RED", not ok3)

        # 4) move a mark tile on top of an existing tile
        for hurt in ("ARROW_HEAD_P", "PORT_IN"):
            saved = MARK_TILES[hurt]
            MARK_TILES[hurt] = ((32, 0), saved[1])
            try:
                ok4, _b = check_free_space(plain)
            finally:
                MARK_TILES[hurt] = saved
            report("inj4%s: move tile %s onto an existing tile -> RED"
                   % ("a" if hurt == "ARROW_HEAD_P" else "b", hurt), not ok4)

        # 5) the EXACT pre-existing bug: let the outlet borrow the inlet's tile
        m = _swap_port_tiles(model, "PORT_OUT", "PORT_IN")
        r, bd = mark_faces(m, img)
        ok5, _d, _b = check_ports(r, img)
        report("inj5: out.* borrows the in.* tile (the old shared-uv bug) -> RED", not ok5)

        # 6) swap the two port tiles (in.* gets the outlet tile and vice versa)
        m = copy.deepcopy(model)
        for e in m["elements"]:
            p = port_of(e["name"])
            if p is None:
                continue
            face = PORT_FACE[p]
            if face not in (e.get("faces") or {}):
                continue
            src = tile_origin(PORT_TILES[PORT_TILE["out" if p == "in" else "in"]])
            e["faces"][face]["uv"] = [src[0] / PIX, src[1] / PIX,
                                      (src[0] + 16) / PIX, (src[1] + 16) / PIX]
        r, bd = mark_faces(m, img)
        ok6, _d, _b = check_ports(r, img)
        report("inj6: swap the in/out tiles -> RED", not ok6)

        # 7) repaint the outlet plate in the inlet's colour
        t = img.copy()
        px = t.load()
        ox, oy = tile_origin(PORT_TILES["PORT_OUT"])
        for y in range(oy, oy + 16):
            for x in range(ox, ox + 16):
                r_, g_, b_, a_ = px[x, y]
                if not is_mark_pen(r_, g_, b_):
                    px[x, y] = (GPL.TEAL[0], GPL.TEAL[1], GPL.TEAL[2], 255)
        r, bd = mark_faces(model, t)
        ok7, _d, _b = check_ports(r, t)
        report("inj7: paint the outlet plate teal (same colour) -> RED", not ok7)

        # 8) 2026-10-06 乙轮重写：把一支**有方向**的 V 画回进气瓦片
        #    🔸 沿革（逐字留）：上一轮这里是「mirror the PAINT inside the inlet tile
        #      （把整格左右镜像 ⇒ 尖翻到另一端）」。本轮瓦片本身**左右对称** ⇒
        #      镜像它是一次**恒等操作**，再拿它当注入就是假绿。
        #    ⇒ 换成「把一支 V 画回去」—— 这才是本轮真正要挡的那条回归。
        t = img.copy()
        px = t.load()
        ox, oy = tile_origin(PORT_TILES["PORT_IN"])
        for s in range(0, 12):
            xx = ox + 3 + s
            dy = (float(s) / 11.0) * 3.6
            for sign in (-1, +1):
                for k in range(3):
                    yy = oy + int(round(8.0 + sign * dy)) + sign * k
                    if oy <= yy <= oy + 15:
                        px[xx, yy] = GPL.CREAM_HI
        r, bd = mark_faces(model, t)
        ok8, _d, _b = check_ports(r, t)
        ok8b, _d, _b = check_port_marks_neutral(r, t, "in")
        report("inj8: paint a directional V back into the inlet tile -> RED "
               "(both the tile-level clause and the B3 clause)", not ok8 and not ok8b)

        # 9) 2026-10-06 乙轮重写：给进气端面**换上一支机身箭头瓦片**（既不是它那一格、
        #    而且那格是**有方向**的）⇒ 必红。
        #    🔸 沿革（逐字留）：上一轮这里判的是「flip the inlet's uv rect -> the apex
        #      cannot be read」（把 uv 矩形左右翻 ⇒ 尖读不出来）。本轮端面**本来**就
        #      读不出尖（中性），「读不出尖」不再是错误信号 ⇒ 那条注入恒不红。
        m = copy.deepcopy(model)
        for e in m["elements"]:
            if e["name"] == "in.ring0" and "west" in e["faces"]:
                e["faces"]["west"]["uv"] = [10.0, 12.0, 12.0, 14.0]   # = ARROW_HEAD_P
                break
        r, bd = mark_faces(m, img)
        ok9, _d, _b = check_ports(r, img)
        report("inj9: give the inlet end face a DIRECTIONAL body-arrow tile -> RED",
               not ok9)

        # 10) move the outlet mark onto the wrong face (the drive/south face)
        m = copy.deepcopy(model)
        for e in m["elements"]:
            if e["name"] == "out.ring0" and "east" in e["faces"]:
                e["faces"]["south"] = dict(e["faces"]["east"])
                del e["faces"]["east"]
                break
        r, bd = mark_faces(m, img)
        ok10, _d, _b = check_ports(r, img)
        report("inj10: put the outlet mark on the south face -> RED", not ok10)

        # ---- J. the FLOW SIGN (2026-10-06) ---------------------------------
        # J1: the reversed body borrows the FORWARD tile -> both states would
        #     show the same arrow -> RED
        m = copy.deepcopy(sign_models["reversed"])
        for e in m["elements"]:
            for _fc, spec in (e.get("faces") or {}).items():
                u, vv = spec["uv"][0] * PIX, spec["uv"][1] * PIX
                if (int(round(u)), int(round(vv))) == P.SIGN_TILES["PUMP_SIGN_R"][0]:
                    spec["uv"] = sign_uv_rect("PUMP_SIGN_F")
        rj, _dj, _bj = check_sign(sign_rows(m, img), "PUMP_SIGN_R", (-1, 0, 0))
        report("injJ1: reversed body borrows the forward sign tile -> RED", not rj)

        # J2: mirror the PAINT inside the reversed tile -> its apex flips -> RED
        t = img.copy()
        px = t.load()
        ox, oy = P.SIGN_TILES["PUMP_SIGN_R"][0]
        src = [[px[ox + x, oy + y] for y in range(16)] for x in range(16)]
        for x in range(16):
            for y in range(16):
                px[ox + x, oy + y] = src[15 - x][y]
        rj2, _d2, _b2 = check_sign(sign_rows(sign_models["reversed"], t),
                                   "PUMP_SIGN_R", (-1, 0, 0))
        report("injJ2: mirror the paint inside the reversed tile -> RED", not rj2)

        # J3: point the FORWARD body at the reversed tile -> its arrow aims
        #     WEST -> RED (the forward expectation is discriminating too)
        m = copy.deepcopy(sign_models["forward"])
        for e in m["elements"]:
            for _fc, spec in (e.get("faces") or {}).items():
                u, vv = spec["uv"][0] * PIX, spec["uv"][1] * PIX
                if (int(round(u)), int(round(vv))) == P.SIGN_TILES["PUMP_SIGN_F"][0]:
                    spec["uv"] = sign_uv_rect("PUMP_SIGN_R")
        rj3, _d3, _b3 = check_sign(sign_rows(m, img), "PUMP_SIGN_F", EAST)
        report("injJ3: forward body carries the reversed sign tile -> RED", not rj3)

        # ---- K. the REVERSED twin ------------------------------------------
        # K1: put one reversed body chevron back on the forward tile -> it points
        #     EAST again while the sign says WEST -> RED
        m = copy.deepcopy(rev)
        for e in m["elements"]:
            if e["name"] == "cyl.head" and "south" in e.get("faces", {}):
                e["faces"]["south"]["uv"] = [12.0, 12.0, 14.0, 14.0]   # = ARROW_HEAD_N
                break
        rk, bk = mark_faces(m, img)
        ok_k1i, _ = check_body_direction(rk, bk, WEST)
        report("injK1: a reversed body chevron goes back to the forward tile "
               "(points EAST while the sign says WEST) -> RED", not ok_k1i)

        # K2: hand the reversed twin the FORWARD port pairing (the pre-2026-10-06 twin)
        m = copy.deepcopy(rev)
        swap_map = {"PORT_IN": "PORT_OUT", "PORT_OUT": "PORT_IN",
                    "PUMP_CIN": "PUMP_COUT", "PUMP_COUT": "PUMP_CIN"}
        for e in m["elements"]:
            if not (e["name"].startswith("in.") or e["name"].startswith("out.")):
                continue
            for spec in (e.get("faces") or {}).values():
                nu, hit = _remap_uv_tile(spec["uv"], swap_map)
                if hit:
                    spec["uv"] = nu
        rk2, _bk2 = mark_faces(m, img)
        ok_k2i, _d, _b = check_ports_rev(rk2, img)
        report("injK2: the reversed twin goes back to the FORWARD port pairing "
               "(metal code lies again) -> RED", not ok_k2i)

        # K2c: the reverse of the reverse -- give the FORWARD body the swapped
        #      pairing; the forward expectation must reject it too (the clause is
        #      discriminating in BOTH directions, not just 'different from forward')
        m = copy.deepcopy(model)
        for e in m["elements"]:
            if not e["name"].startswith("in.ring"):
                continue
            for spec in e["faces"].values():
                spec["uv"] = [round(v, 4) for v in P.port_mark_uv("PORT_OUT")]
        rk3, _bk3 = mark_faces(m, img)
        ok_fwd_i, _d, _b = check_ports(rk3, img)
        report("injK2c: the FORWARD body given the swapped pairing -> RED", not ok_fwd_i)

        # K3: move ONE vertex in the twin -> 'same machine' must go RED
        m = copy.deepcopy(rev)
        for e in m["elements"]:
            if e["name"] == "housing":
                e["from"][1] = round(e["from"][1] + 0.05, 4)
                break
        ok_k3i, _b3 = check_rev_only_art(model, m)
        report("injK3: the twin moves a vertex -> RED", not ok_k3i)
        # K3b: change a NON-direction face in the twin -> RED.
        #      ⚠️ 注入物必须**不是**任何一枚方向/色标记瓦片 —— 否则这一条会（正确地）
        #      放行，注入看起来「没红」而其实是注入选错了（第一版就踩了这个：
        #      把 housing.west 改指 ARROW_HS_N，而那正是一枚方向瓦片）。
        m = copy.deepcopy(rev)
        for e in m["elements"]:
            if e["name"] == "housing" and "west" in e.get("faces", {}):
                e["faces"]["west"]["uv"] = [0.0, 0.0, 1.5, 1.5]   # PIPE 格（非方向瓦片）
                break
        ok_k3j, _b3j = check_rev_only_art(model, m)
        report("injK3b: the twin repaints a non-direction face -> RED", not ok_k3j)

        # K4: drop the reversed vertical flow sign's baked rotation -> RED
        m = copy.deepcopy(rev_vert)
        for e in m["elements"]:
            if e["name"] == "flow.sign" and "west" in e.get("faces", {}):
                e["faces"]["west"].pop("rotation", None)
                break
        ok_k4i, _n4 = vertical_bake_ok(rev, m, img)
        report("injK4: drop the reversed vertical flow sign's rotation -> RED", not ok_k4i)

        # K5: **the PRE-FIX twin** -- the forward model with ONLY the sign swapped,
        #     which is exactly what `with_rev_sign` used to produce -> RED
        old = copy.deepcopy(model)
        for e in old["elements"]:
            if e["name"] != P.FLOW_SIGN_NAME:
                continue
            for spec in (e.get("faces") or {}).values():
                if spec["uv"] == sign_uv_rect("PUMP_SIGN_F"):
                    spec["uv"] = sign_uv_rect("PUMP_SIGN_R")
        rk5, bk5 = mark_faces(old, img)
        ok_k5a, _ = check_body_direction(rk5, bk5, WEST)
        ok_k5b, _d, _b = check_ports_rev(rk5, img)
        report("injK5: the PRE-FIX twin (only the sign swapped) is now RED "
               "on both K1 and K2", not ok_k5a and not ok_k5b)

        # K6: 2026-10-06 乙轮重写 —— 「色码 = 方向真值源」这条在反转态也要能红。
        #     注入 = 把反转孪生的**两个法兰色码换回正转那套**（西面挂冷、东面挂暖）
        #     ⇒ 此刻物理流向是"西出东进"，色码却在说反话 ⇒ K2b 必红。
        #     🔸 沿革（逐字留）：上一轮这一条判的是「mirror the inlet ring's uv rect ->
        #       the 'viewer's right' clause goes RED」（把瓦片 uv 矩形左右翻 ⇒ 尖反向）。
        #       端面去方向化之后「尖反向」不再是错误信号 ⇒ 换成"色码说反话"这条注入。
        m = copy.deepcopy(rev)
        for e in m["elements"]:
            p_ = port_of(e["name"])
            if p_ is None:
                continue
            face = PORT_FACE[p_]
            if face not in (e.get("faces") or {}):
                continue
            src = tile_origin(PORT_TILES[PORT_TILE[p_]])       # 正转那套配对
            e["faces"][face]["uv"] = [src[0] / PIX, src[1] / PIX,
                                      (src[0] + 16) / PIX, (src[1] + 16) / PIX]
        rk6, _bk6 = mark_faces(m, img)
        ok_k6i, _d6, _b6 = check_port_marks_neutral(rk6, img, "out")
        report("injK6: the reversed twin keeps the FORWARD metal code (the code lies "
               "about which way the gas moves) -> the K2b clause goes RED", not ok_k6i)

        # ---- M. new-frame port contract injections --------------------------
        def _m_ok(b, r, im):
            return all(okm for _nm, okm, _dt in port_contract_checks(b, r, im))

        m = copy.deepcopy(model)
        for e in m["elements"]:
            if e["name"] == "in.back":
                e["name"] = "in.plug"
                break
        report("injM1: rename a port element -> M1 RED", not _m_ok(m, rev, img))

        m = copy.deepcopy(model)
        for e in m["elements"]:
            if e["name"] == "in.ring0":
                e["from"][1] = 2.0
                break
        report("injM2: widen inlet flange to 11x11 -> M2 RED", not _m_ok(m, rev, img))

        m = copy.deepcopy(model)
        m["elements"].append({"name": "in.injplug", "from": [0.0, 5.0, 5.0],
                              "to": [0.4, 11.0, 11.0],
                              "faces": {"west": {"uv": [0.0, 0.0, 1.0, 1.0],
                                                 "texture": "#0"}}})
        report("injM3: plug the inlet mouth -> M3 RED", not _m_ok(m, rev, img))

        t = img.copy()
        t.putpixel((96, 112), (0, 0, 0, 255))
        report("injM4: paint one pure-black texel in BORE -> M4 RED",
               not _m_ok(model, rev, t))

        m = copy.deepcopy(model)
        for e in m["elements"]:
            if e["name"] == "housing" and "north" in e.get("faces", {}):
                e["faces"]["north"]["uv"] = [8.25, 0.25, 9.75, 1.75]
                break
        report("injM5: sample the old pure-black cell (64,0) -> M5 RED",
               not _m_ok(m, rev, img))

        m = copy.deepcopy(rev)
        for e in m["elements"]:
            if e["name"] == "in.ring0" and "west" in e["faces"]:
                e["faces"]["west"]["uv"] = [0.0, 14.0, 2.0, 16.0]
                break
        report("injM6: reversed inlet face back to PORT_IN -> M6 RED",
               not _m_ok(model, m, img))

    print("")
    print("RESULT: %d passed, %d failed" % (passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
