#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/v4_textures_v5.py —— 第四代 39 件 v4 方块的 **v5 贴图唯一真值**（有序周期纹 · 多块无缝）。

口径（2026-12-26，用户认可 v5「多块无缝 + 原版式规律纹」方向后铺开到全部 39 件）：
  · 统一画风：同族 4–6 档色阶（暗冷亮暖）、有序周期纹（周期整除 16：4 / 8 / 16）、跨块无缝
    （块边界相邻像素差 == 块内同相位相邻差，不出现按块重置的亮段/暗柱/右端渐暗）、
    无 1px 孤立噪点、无掉漆/划痕/锈点、亮部逐通道 ≤238、每面 ≤7 色。
  · 原语：
      - 水平拉丝带 brushed_v5（复刻 工具/gen_v4_redraw_v5_preview.py）：
            y%4==2 高光行：底 l + 斜向 h 段 ((x − 2 − 4·((y−2)//4)) mod 16) < 4
            y%4==3 亮行 l · y%4==0 次亮行 (k 或 l) · y%4==1 暗缝行 m
          （可在 y 方向转置 → post 竖向拉丝）
      - 竖向肋条 ribs_v5（roof 顶面）：4px 列 col0 h/H · col1 l/h · col2 m · col3 d，
          ((y+2r)%4)<2 错位高光；col15=d → 下一块 col0=h/H。
      - 砖砌 bond：8×4 顺缝（每皮 3 行砖面 + 1 行横缝 d；竖缝隔皮错 4px；每皮一色 tones=l/k/m/k）。
      - 玻璃（2026-12-26 修订）：多层 45° 对角光泽，d=(x+y+GLASS_S)%16 取 16 段，
            GLASS_SEQ = "hhllkkkkkmmllddd"（主高光 glint×2 / 次亮肩×2 / 宽中调主面×5 / 深折射线×2 /
            细次高光×2 / 暗段×3）；四侧 CONN mask 跨块无缝；up/down = 2px 有序钢窗框（steel e + steel l）+ 玻璃对角。
      - 同心方环：depth = min(x,y,15−x,15−y) ∈ 0..7。
  · 饰面：cream / olive / steel / graphite / brick（色板按饰面自动映射；brick 用砖砌 + 同套拉丝带
    明暗调制；graphite 用 v5 石墨板；底面一律暗钢 dark 拉丝）。
  · 8 个功能头（2026-12-26 修订 · 用户「功能头的纹理不要合并」）：head_blade / bond / carrier / scope /
    ebeam / probe / scan / target 不再套 v5 统一语言，直接委托原始第四代功能头设计
    （工具/gen_v4_machines_preview.py 的 M.HEADS[pid] 六面；逐通道 clamp ≤238；head 无 CONN）。
    audit_grid(kind="head") 只查 16×16 / ≤238，原色数（5–9）与孤立像素保留记录。
  · mask 契约（v5 版，含角规则；26 个可连纹方块，面集合 CONN_FACES 与 M.CONN 一致）：
      bit1=上 row0 / bit2=下 row15 / bit4=左 col0 / bit8=右 col15；
      未连接边 = 1px e 描边满画 0..15 + 1px 高光/暗线（上 h / 下 d / 左 l / 右 d），端点按连接延伸；
      角规则：高光/暗线延伸到相邻已连接边的 1px 角（row0/row15/col0/col15）；连接边无描边无高光；
      mask==0 = 该面基础贴图（单一来源：gen_v4_blocks_assets 的基础贴图 = 本模块 face(...,mask=0)）。
  · 龙门横梁（beam）例外（2026-12-31，用户「龙门横梁的贴图也修复成6个面相同的」）：
      六个面 × 全部 mask 一律返回同一张统一面（原 v4_beam_north.png：奶油拉丝 v5、mask 0 带描边），
      不再区分正 / 端 / 顶 / 底面；因此 beam 的 16 mask 不互异（唯一例外），self_check 改断言
      6 面 × 16 mask = 96 格全部等于统一面；gen_v4_blocks_assets（6 张基础）与 gen_v4_conn_assets
      （64 张 v4c_）由此落出 70 张逐字节一致的龙门横梁贴图。
  · 公开 API：
      face(pid, fin, face, mask=0) -> 16×16 hex 字符串列表（行优先）
      face_kind(pid, face) -> 校验类别（brushed / brushed_v / ribs / brick / glass / glass16 / motif / head / plain）
      audit_grid(name, grid, kind=None) -> dict（自检用：色数 / 孤立像素 / 跨块连续等）
      self_check(verbose=False) -> 跑 39 件基础面 + 138 连纹面 × 16 mask 的全部静态断言
  跑法：python 工具/v4_textures_v5.py
"""
import os
import sys

sys.dont_write_bytecode = True

FACES = ("north", "south", "east", "west", "up", "down")
MAXCH = 238

# ═══════════════════════════════════════════════════════════════════════════
# 色板
# ═══════════════════════════════════════════════════════════════════════════
PAL = {
    "cream": {"e": "#93896f", "d": "#9f947b", "m": "#d3c8aa", "k": "#ded3b5", "l": "#e7dcbd", "h": "#eee7c9"},
    "olive": {"e": "#4c5149", "d": "#5a6056", "m": "#7e8375", "k": "#898e7e", "l": "#979b8a", "h": "#a6aa96", "H": "#b2b6a1"},
    "steel": {"e": "#4f544b", "d": "#5c6158", "m": "#8f9488", "k": "#989d90", "l": "#a3a89b", "h": "#b2b6a8", "H": "#c0c4b6"},
    "graphite": {"e": "#333b46", "d": "#545f6c", "m": "#687382", "l": "#798695", "h": "#8997a6", "H": "#98a5b3", "b": "#b9833a"},
    "brick": {"e": "#633a26", "d": "#74472c", "m": "#96583a", "k": "#a4633f", "l": "#b06d4a", "h": "#c28058", "H": "#d09069"},
    "dark": {"e": "#2b3138", "d": "#404751", "m": "#68727d", "k": "#6f7a85", "l": "#747f8a", "h": "#828d99"},
    "brass": {"e": "#3a2910", "d": "#75511e", "m": "#ad7c32", "l": "#d6a75c", "h": "#ecc883"},
    "copper": {"e": "#3e1f0d", "d": "#733d1e", "m": "#a75f38", "l": "#cf8353", "h": "#e6a87a"},
    "ceram": {"e": "#8c8470", "d": "#a79e82", "m": "#cfc5a8", "k": "#ddd4b8", "l": "#e6ddc2", "h": "#ece4ca"},
    # 玻璃（2026-12-26 修订）：6 档同族色阶（暗冷 → 亮），e 深描边 / d 暗段 / m 折射线 / k 主面中调 / l 次亮肩·次高光 / h 主高光 glint
    "gblue": {"e": "#1a3c52", "d": "#2a5873", "m": "#417a98", "k": "#6fa6c0", "l": "#a8d2e2", "h": "#cfe6ee"},
    "gamb": {"e": "#3a2b0e", "d": "#5c4514", "m": "#86641f", "k": "#b08836", "l": "#d9bd6c", "h": "#eedd9e"},
    "quartz": {"e": "#4f4a3b", "d": "#6e6852", "m": "#948d72", "k": "#bdb69b", "l": "#dcd5bd", "h": "#eee8d4"},
    "lchem": {"e": "#3a3d1c", "d": "#5b5f2c", "m": "#7d833c", "l": "#a8ae5c", "h": "#cfd486"},
    "belt": {"e": "#1f1d1a", "d": "#2c2925", "m": "#45413b", "k": "#56524a", "l": "#6d6a60", "h": "#8a8679", "H": "#a5a192"},
}

# 暖瓷：新饰面显示名/令牌名；内部色阶键 cream 继续保留给历史 v4 预览与 parts.py 兼容。
PAL["porcelain"] = PAL["cream"]

# 单独颜色（特殊件用）
C_BRASS_LINE = "#b9833a"      # 屋面 / 传送带 黄铜线（同 v5 b）
C_BRASS_MID = "#ad7c32"
C_BRASS_LIGHT = "#d6a75c"
C_PRESS_BAND = "#c99a4c"      # 压机头黄铜带
C_X = "#2b3138"               # 深槽 / 孔
C_HOT = {"1": "#b24a26", "2": "#cf6230", "3": "#e8853f", "4": "#eea055"}
C_SCR = {"S": "#0d1013", "T": "#1c2630", "A": "#d9a441", "G": "#4e9a5a", "C": "#5fb3b8"}
C_LASER = {"G": "#63c06c", "R": "#e0603f"}
C_CYAN = {"c": "#5fb3b8", "C": "#8fd0d4"}

# 饰面（finish=None 时的基色）
BASE_FIN = {"plinth": "cream", "cabinet": "cream", "roof": "cream", "shell": "olive",
            "post": "cream", "beam": "cream", "screen": "cream"}
FINISHES = ("cream", "olive", "steel", "graphite", "brick")

ALL_PIDS = ["plinth", "cabinet", "shell", "roof", "post", "beam", "win_blue", "win_amber",
            "win_quartz", "vent", "grille", "stage", "platter", "hotplate", "conveyor",
            "tank", "electrode", "crucible", "press_head", "screen", "busbar",
            "head_blade", "head_bond", "head_carrier", "head_scope", "head_ebeam",
            "head_probe", "head_scan", "head_target"]


def _mk_conn():
    s = set()
    for p in ("cabinet", "plinth", "shell", "roof", "post", "grille", "tank"):
        for f in FACES:
            s.add((p, f))
    s |= {("beam", f) for f in ("south", "north", "up", "down")}
    s |= {("busbar", f) for f in ("south", "north", "up", "down")}
    s |= {("conveyor", f) for f in ("south", "north", "up")}
    s |= {("electrode", f) for f in ("south", "north", "east", "west")}
    s |= {("press_head", f) for f in ("south", "north", "east", "west", "up")}
    s |= {("vent", f) for f in ("south", "north", "east", "west")}
    for w in ("win_blue", "win_amber", "win_quartz"):
        s |= {(w, f) for f in ("south", "north", "east", "west")}
    return s


CONN_FACES = _mk_conn()
assert len(CONN_FACES) == 78, len(CONN_FACES)


def _lum(c):
    return 0.2126 * int(c[1:3], 16) + 0.7152 * int(c[3:5], 16) + 0.0722 * int(c[5:7], 16)


# ═══════════════════════════════════════════════════════════════════════════
# 原语（token 网格：list[16] of str(16 chars)，字符 → tokmap → hex）
# ═══════════════════════════════════════════════════════════════════════════
def _override(tok, rows=None, cols=None, cells=None):
    g = [list(r) for r in tok]
    for (y, ch) in (rows or {}).items():
        for x in range(16):
            g[y][x] = ch
    for (x, ch) in (cols or {}).items():
        for y in range(16):
            g[y][x] = ch
    for (x0, y0, x1, y1, ch) in (cells or ()):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = ch
    return ["".join(r) for r in g]


def hi_dash(x, y):
    """v5 斜向高光段：仅高光行 y%4==2；4px 宽、每 4 行右移 4px、16 周期。"""
    if y % 4 != 2:
        return False
    k = ((y - 2) // 4) % 4
    return ((x - 2 - 4 * k) % 16) < 4


def brushed_tok(bright2="l", hi="h", bright="l", seam="m", vertical=False):
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        t = y % 4
        for x in range(16):
            if t == 2:
                ch = hi if hi_dash(x, y) else bright
            elif t == 3:
                ch = bright
            elif t == 0:
                ch = bright2
            else:
                ch = seam
            g[y][x] = ch
    if vertical:
        # 旋转 90°（列 = 原行）并右移 1 列：4 列周期 + 斜向高光段；列相位使 16 mask 无孤立像素且跨块无缝
        g = [[g[(x + 1) % 16][y] for x in range(16)] for y in range(16)]
    return ["".join(r) for r in g]


def ribs_tok():
    """roof 顶面 v5：4px 肋 col0 h/H · col1 l/h · col2 m · col3 d；((y+2r)%4)<2 错位高光。"""
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            r, c = x // 4, x % 4
            seg = c in (0, 1) and ((y + 2 * r) % 4) < 2
            if c == 0:
                ch = "H" if seg else "h"
            elif c == 1:
                ch = "h" if seg else "l"
            elif c == 2:
                ch = "m"
            else:
                ch = "d"
            g[y][x] = ch
    return ["".join(r) for r in g]


def brick_tok(tones=("l", "k", "m", "k")):
    """8×4 顺缝砖（错缝 4）：每 4 行一皮砖（3 行砖面 + 1 行横缝 d），竖缝每 8px（隔皮错 4px：x≡0 / x≡4 mod 8）；
       每皮砖面用同一档 tone（l/k/m/k 四级明暗调制 = 同套拉丝带调子），周期 x 16 | 16、y 16 | 16 → 跨块无缝；
       砖面同皮同色使边缘/角像素不会孤立（全 16 mask 无孤立像素）。"""
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        by = y // 4
        t = y % 4
        off = 0 if by % 2 == 0 else 4
        tone = tones[by % 4]
        for x in range(16):
            if t == 3 or x % 8 == off:
                ch = "d"
            else:
                ch = tone
            g[y][x] = ch
    return ["".join(r) for r in g]


def diag_tok(seq):
    """45° 斜条：v=(x+y)%8 → seq[v]（8 周期，跨块无缝）。"""
    return ["".join(seq[(x + y) % 8] for x in range(16)) for y in range(16)]


def diag_glass_tok(seq):
    """窗玻璃 / 液面用 45° 斜条（相位 s=2）+ 角补丁：
       (13,13) 取左侧同档（被右/下描边阴影像素夹住的角像素）、(15,15) 取左侧同档（m15 单块角像素），
       使全部 16 mask 与无描边设计面都无孤立像素，跨块连续性不变。"""
    t = [list("".join(seq[(x + y + 2) % 8] for x in range(16))) for y in range(16)]
    t[13][13] = t[13][12]
    t[15][15] = t[15][14]
    return ["".join(r) for r in t]


# ── 玻璃修订（2026-12-26）：多层 45° 对角光泽（周期 16，x/y 双向 16|16 跨块无缝）─────────
#   d = (x + y + GLASS_S) % 16 的 16 段色序（全部 run ≥2px → 4 邻必有同色，无孤立像素；
#   相位 GLASS_S 经全 16 mask + 无描边设计面穷举验证：0 孤立像素）：
#     h×2 主高光 glint · l×2 次亮肩 · k×5 宽中调主面 · m×2 深色折射线 · l×2 细次高光 · d×3 暗段
GLASS_SEQ = "hhllkkkkkmmllddd"
GLASS_S = 7
#   up/down（非连纹）：2px 有序钢窗框（外 1px 深 e + 内 1px 亮 l）+ 中间玻璃对角（同一 d 函数）
GLASS_FRAME_E = "E"   # → steel["e"]
GLASS_FRAME_L = "L"   # → steel["l"]


def glass_side_tok():
    return ["".join(GLASS_SEQ[(x + y + GLASS_S) % 16] for x in range(16)) for y in range(16)]


def glass_top_tok():
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            ring = min(x, y, 15 - x, 15 - y)
            if ring == 0:
                g[y][x] = GLASS_FRAME_E
            elif ring == 1:
                g[y][x] = GLASS_FRAME_L
            else:
                g[y][x] = GLASS_SEQ[(x + y + GLASS_S) % 16]
    return ["".join(r) for r in g]


def ring_tok(seq):
    """同心方环：depth = min(x, y, 15−x, 15−y) ∈ 0..7 → seq[depth]。"""
    g = [[""] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            g[y][x] = seq[min(x, y, 15 - x, 15 - y)]
    return ["".join(r) for r in g]


def flat_rows_tok(seq):
    """整行贯通条纹：行 y 用 seq[y % len(seq)]（全宽同色）。"""
    return ["".join(seq[y % len(seq)] for x in range(16)) for y in range(16)]


def border_mask(g, p, mask):
    """v5 mask 契约（含角规则）：未连接边 = 1px e + 1px 高光/暗线；端点延伸到相邻已连接边。"""
    top = bool(mask & 1)
    bot = bool(mask & 2)
    lef = bool(mask & 4)
    rig = bool(mask & 8)
    xs0 = 0 if lef else 1
    xs1 = 15 if rig else 14
    if not top:
        for x in range(16):
            g[0][x] = p["e"]
        for x in range(xs0, xs1 + 1):
            g[1][x] = p["h"]
    if not bot:
        for x in range(16):
            g[15][x] = p["e"]
        for x in range(xs0, xs1 + 1):
            g[14][x] = p["d"]
    if not lef:
        for y in range(16):
            g[y][0] = p["e"]
        for y in range(0 if top else 1, 15 if bot else 14):
            g[y][1] = p["l"]
    if not rig:
        for y in range(16):
            g[y][15] = p["e"]
        for y in range(0 if top else 1, 16 if bot else 15):
            g[y][14] = p["d"]


def _masked(tok, tokmap, mask):
    g = [[tokmap[ch] for ch in row] for row in tok]
    border_mask(g, tokmap, mask)
    return g


def _plain(tok, tokmap):
    return [[tokmap[ch] for ch in row] for row in tok]


def _b2(pal):
    return "k" if "k" in pal else "l"


# ═══════════════════════════════════════════════════════════════════════════
# 结构族：plinth / cabinet / shell / roof
# ═══════════════════════════════════════════════════════════════════════════
def _brushed_fin(fin):
    """饰面拉丝带：brick → 砖砌（含拉丝明暗调制），其余 → 对应色板拉丝。"""
    if fin == "brick":
        return brick_tok()
    return brushed_tok(bright2=_b2(PAL[fin]))


def _down_dark(mask):
    return _masked(brushed_tok(bright2="k"), PAL["dark"], mask)


def _plinth(fin, face, mask):
    fin = fin or "cream"
    p = PAL[fin]
    if face in ("north", "south", "east", "west"):
        tok = _brushed_fin(fin)
        if fin == "brick":
            # 底部压边/踢脚（砖砌）：row11 d(横缝) → 12 d → 13 m → 14 k → 15 d
            tok = _override(tok, rows={12: "d", 13: "m", 14: "k", 15: "d"})
        else:
            # 底部压边/踢脚（拉丝）：row11 l → 12 l → 13 d → 14 d → 15 m
            tok = _override(tok, rows={12: "l", 13: "d", 14: "d", 15: "m"})
        return _masked(tok, p, mask)
    if face == "up":
        return _masked(_brushed_fin(fin), p, mask)
    return _down_dark(mask)


def _cabinet(fin, face, mask):
    fin = fin or "cream"
    p = PAL[fin]
    if face == "down":
        return _down_dark(mask)
    return _masked(_brushed_fin(fin), p, mask)


def _shell(fin, face, mask):
    fin = fin or "olive"
    p = PAL[fin]
    if face == "down":
        return _down_dark(mask)
    tok = _brushed_fin(fin)
    if face in ("north", "south", "east", "west"):
        # 腰部贯通钢带（同族亮档，2px）：row6 = l（去掉斜向段）→ row7 = h
        tok = _override(tok, rows={6: "l", 7: "h"})
    return _masked(tok, p, mask)


def _roof(fin, face, mask):
    fin = fin or "cream"
    p = PAL[fin]
    if face == "up":
        tm = dict(p)
        if "H" not in tm:
            tm["H"] = p["h"]
        return _masked(ribs_tok(), tm, mask)
    if face == "down":
        return _down_dark(mask)
    if fin == "brick":
        # 砖砌屋面侧：黄铜压条 row10 + 暗缝带 row11 + 钢线 row12/13 + row14 同档（避免右缘孤立像素）
        tok = _override(brick_tok(), rows={10: "B", 11: "m", 12: "l", 13: "m", 14: "m"})
    else:
        tok = _override(_brushed_fin(fin), rows={10: "B", 11: "m", 12: "l", 13: "m"})
    tm = dict(p)
    tm["B"] = C_BRASS_LINE
    return _masked(tok, tm, mask)


# ═══════════════════════════════════════════════════════════════════════════
# post / beam / busbar / conveyor / tank / electrode / vent / grille
# ═══════════════════════════════════════════════════════════════════════════
def _post(fin, face, mask):
    cr = PAL["cream"]
    if face in ("north", "south", "east", "west"):
        return _masked(brushed_tok(bright2="k", vertical=True), cr, mask)
    if face == "up":
        return _masked(brushed_tok(bright2="k"), PAL["steel"], mask)
    return _down_dark(mask)


# 龙门横梁六面统一（2026-12-31）：统一面 = 原 v4_beam_north.png（奶油拉丝 v5、mask 0 带描边）。
# 与 gen_v4_parts_v2.py 的 beam_side 是同一识别面；六面 × 任意 mask 都返回这张网格。
BEAM_UNIFIED_FACE = "north"
BEAM_UNIFIED_MASK = 0


def beam_unified():
    return _masked(brushed_tok(bright2="k"), PAL["cream"], BEAM_UNIFIED_MASK)


def _beam(fin, face, mask):
    # 2026-12-31 用户「龙门横梁的贴图也修复成6个面相同的」：不再区分 north/south/up/down/east/west，
    # 也不再按 mask 描边——六面与全部 16 mask 一律返回统一面（原 v4_beam_north 的 mask 0 图案）。
    return beam_unified()


def _busbar(fin, face, mask):
    dk = PAL["dark"]
    cu = PAL["copper"]
    if face in ("north", "south"):
        tok = flat_rows_tok(("C", "c", "m", "d"))   # 4px 周期铜带：2 行铜 + 2 行深钢
        tm = dict(dk)
        tm["C"] = cu["l"]
        tm["c"] = cu["m"]
        return _masked(tok, tm, mask)
    if face in ("up", "down"):
        return _masked(brushed_tok(bright2="k"), dk, mask)
    return _plain(brushed_tok(bright2="k"), PAL["steel"])   # east / west 端面


def _conveyor(fin, face, mask):
    belt = PAL["belt"]
    if face == "up":
        # 皮带纵向肋 4px 周期 + 斜向高光段：col0 h/H(段) · col1 l · col2 k · col3 m
        g = [[""] * 16 for _ in range(16)]
        for y in range(16):
            for x in range(16):
                r, c = x // 4, x % 4
                seg = c == 0 and ((y + 2 * r) % 4) < 2
                if c == 0:
                    ch = "H" if seg else "h"
                elif c == 1:
                    ch = "l"
                elif c == 2:
                    ch = "k"
                else:
                    ch = "m"
                g[y][x] = ch
        return _masked(["".join(r) for r in g], belt, mask)
    if face in ("north", "south"):
        tok = _override(brushed_tok(bright2="k"), rows={10: "b"})
        tm = dict(belt)
        tm["b"] = C_BRASS_LINE
        return _masked(tok, tm, mask)
    if face == "down":
        return _plain(brushed_tok(bright2="k"), PAL["dark"])
    # east / west 端面：滚轴有序纹（8 周期行带）
    return _plain(flat_rows_tok(("d", "m", "l", "k", "l", "m", "d", "m")), belt)


def _tank(fin, face, mask):
    gr = PAL["graphite"]
    if face == "up":
        # 绿色液面：45° 斜向波纹周期 8（2/2/2/2）+ 角补丁
        return _masked(diag_glass_tok(("h", "h", "l", "l", "m", "m", "d", "d")), PAL["lchem"], mask)
    if face == "down":
        return _down_dark(mask)
    # 侧面：石墨拉丝 + 顶部贯通黄铜压边（row1 / row2 两档）
    tok = _override(brushed_tok(bright2="l"), rows={1: "A", 2: "B"})
    tm = dict(gr)
    tm["A"] = C_BRASS_LIGHT
    tm["B"] = C_BRASS_MID
    return _masked(tok, tm, mask)


def _electrode(fin, face, mask):
    gr = PAL["graphite"]
    if face in ("north", "south", "east", "west"):
        # 石墨柱：中间亮列（6..9 = l）· 两侧暗列（5,10 = d）· 外列 m；每 4 行周期细环纹（y%4==0）
        g = [[""] * 16 for _ in range(16)]
        for y in range(16):
            ring = (y % 4 == 0)
            for x in range(16):
                if 6 <= x <= 9:
                    ch = "h" if ring else "l"
                elif x in (5, 10):
                    ch = "d"
                else:
                    ch = "l" if ring else "m"
                g[y][x] = ch
        return _masked(["".join(r) for r in g], gr, mask)
    # up / down（非连纹）：方形截面同心方框
    return _plain(ring_tok(("l", "m", "h", "m", "l", "m", "h", "d")), gr)


def _vent(fin, face, mask):
    ol = PAL["olive"]
    if face in ("north", "south", "east", "west"):
        # 粗条百叶 4px：高光行 / 亮行 / 中行 / 暗缝行
        return _masked(flat_rows_tok(("h", "l", "m", "e")), ol, mask)
    if face == "down":
        return _plain(brushed_tok(bright2="k"), PAL["dark"])
    # up：橄榄拉丝 + 中央有序排气口
    tok = _override(brushed_tok(bright2="k"),
                    cells=[(4, 4, 11, 11, "d"), (5, 5, 10, 10, "e"), (5, 7, 10, 8, "m")])
    return _plain(tok, ol)


def _grille(fin, face, mask):
    st = PAL["steel"]
    if face in ("north", "south", "east", "west"):
        # 细密 2px 百叶：亮 / 暗 / 亮 / 暗（周期 2 的明暗 + 每 4 行一亮档）
        return _masked(flat_rows_tok(("h", "d", "l", "d")), st, mask)
    if face == "up":
        return _masked(brushed_tok(bright2="k"), st, mask)
    return _down_dark(mask)


# ═══════════════════════════════════════════════════════════════════════════
# 窗（玻璃斜纹）
# ═══════════════════════════════════════════════════════════════════════════
def _make_win(palname):
    """玻璃窗（v5 修订 · 方案 A）：四侧 = 多层 45° 对角光泽（GLASS_SEQ，周期 16，跨块无缝，CONN mask）；
       up/down = 2px 有序钢窗框（steel e / steel l）+ 中间同款玻璃对角（非连纹）。"""
    p = PAL[palname]
    tm_top = dict(p)
    tm_top[GLASS_FRAME_E] = PAL["steel"]["e"]
    tm_top[GLASS_FRAME_L] = PAL["steel"]["l"]

    def fn(fin, face, mask):
        if face in ("north", "south", "east", "west"):
            return _masked(glass_side_tok(), p, mask)
        return _plain(glass_top_tok(), tm_top)   # up / down：窗框 + 玻璃
    return fn


# ═══════════════════════════════════════════════════════════════════════════
# 非连纹功能件
# ═══════════════════════════════════════════════════════════════════════════
def _crucible(fin, face, mask):
    gr = PAL["graphite"]
    tm = dict(gr)
    tm.update(C_HOT)
    if face == "up":
        # 方形同心环：外石墨 → 内热橙亮圈
        return _plain(ring_tok(("m", "l", "m", "1", "2", "3", "2", "4")), tm)
    if face == "down":
        return _plain(brushed_tok(bright2="k"), PAL["dark"])
    tok = _override(brushed_tok(bright2="l"), rows={10: "3", 11: "1"})
    return _plain(tok, tm)


def _press_head(fin, face, mask):
    st = PAL["steel"]
    if face in ("north", "south", "east", "west"):
        tok = _override(brushed_tok(bright2="k"), rows={7: "B", 8: "B"})
        tm = dict(st)
        tm["B"] = C_PRESS_BAND
        return _masked(tok, tm, mask)
    if face == "up":
        tok = ring_tok(("m", "l", "d", "l", "m", "l", "B", "B"))
        tm = dict(st)
        tm["B"] = C_PRESS_BAND
        return _masked(tok, tm, mask)
    return _plain(brushed_tok(bright2="k"), PAL["dark"])


def _screen(fin, face, mask):
    st = PAL["steel"]
    if face in ("north", "south"):
        # 正面：奶油横向带外壳 + 暗 CRT 屏（有序扫描线）+ 琥珀 / 青 色块条
        tok = [[("k", "m", "l", "l")[y % 4] for x in range(16)] for y in range(16)]
        for y in range(2, 10):
            for x in range(2, 14):
                tok[y][x] = "S" if y % 2 == 0 else "T"

        def bar(y, x0, x1, ch):
            for x in range(x0, x1 + 1):
                tok[y][x] = ch

        bar(3, 4, 8, "A")
        bar(5, 4, 5, "C"); bar(5, 8, 11, "A")
        bar(7, 4, 9, "C")
        bar(9, 4, 5, "A"); bar(9, 8, 9, "C")
        tm = dict(PAL["cream"])
        tm.update(C_SCR)
        return _plain(["".join(r) for r in tok], tm)
    if face == "down":
        return _plain(brushed_tok(bright2="k"), PAL["dark"])
    return _plain(brushed_tok(bright2="k"), st)


def _stage(fin, face, mask):
    st = PAL["steel"]
    if face == "up":
        # 金属板 + 十字导向槽（横槽 rows 7,8；纵槽 cols 6,7）
        tok = _override(brushed_tok(bright2="k"), rows={7: "X", 8: "X"}, cols={6: "X", 7: "X"})
        tm = dict(st)
        tm["X"] = C_X
        return _plain(tok, tm)
    if face == "down":
        return _plain(brushed_tok(bright2="k"), PAL["dark"])
    return _plain(brushed_tok(bright2="k"), st)


def _platter(fin, face, mask):
    st = PAL["steel"]
    if face == "up":
        tm = dict(st)
        tm["B"] = PAL["brass"]["l"]
        return _plain(ring_tok(("m", "l", "m", "l", "h", "l", "m", "B")), tm)
    if face == "down":
        return _plain(brushed_tok(bright2="k"), PAL["dark"])
    return _plain(brushed_tok(bright2="k"), st)


def _hotplate(fin, face, mask):
    st = PAL["steel"]
    if face == "up":
        tm = dict(st)
        tm["O"] = C_HOT["2"]
        return _plain(ring_tok(("l", "m", "h", "O", "l", "m", "h", "O")), tm)
    if face == "down":
        return _plain(brushed_tok(bright2="k"), PAL["dark"])
    return _plain(brushed_tok(bright2="k"), st)


# ── 8 个功能头 ────────────────────────────────────────────────────────────
# ── 8 个功能头（2026-12-26 修订：恢复为 v5 之前的原始第四代功能头设计）──────────
# 用户口径：「功能头的纹理不要合并」——8 个功能头保持各自独立的原始设计（各自带完整 1px 描边/倒角、
# 各自的识别特征），不融入 v5 拉丝/同心环统一语言，相邻同类头也不连成一片（head 无 CONN，各自只用基础贴图）。
# 唯一处理：逐通道 clamp 到 ≤238（原 head_probe 有 244 > 238；与旧 gen_v4_blocks_assets.hexc238 同口径）。
HEAD_PIDS = ("head_blade", "head_bond", "head_carrier", "head_scope", "head_ebeam",
             "head_probe", "head_scan", "head_target")

_ORIG_HEADS = None


def _orig_heads():
    global _ORIG_HEADS
    if _ORIG_HEADS is None:
        import gen_v4_machines_preview as M
        _ORIG_HEADS = M.HEADS
    return _ORIG_HEADS


def _clamp_hex(c, lim=MAXCH):
    r, g, b = _rgb(c)
    return "#%02x%02x%02x" % (min(r, lim), min(g, lim), min(b, lim))


def _head_orig(pid):
    def fn(fin, face, mask):
        g = _orig_heads()[pid][face]
        return [[_clamp_hex(c) for c in row] for row in g]
    return fn


_DISPATCH = {
    "plinth": _plinth, "cabinet": _cabinet, "shell": _shell, "roof": _roof,
    "post": _post, "beam": _beam, "busbar": _busbar, "conveyor": _conveyor,
    "tank": _tank, "electrode": _electrode, "vent": _vent, "grille": _grille,
    "win_blue": _make_win("gblue"), "win_amber": _make_win("gamb"), "win_quartz": _make_win("quartz"),
    "crucible": _crucible, "press_head": _press_head, "screen": _screen,
    "stage": _stage, "platter": _platter, "hotplate": _hotplate,
    "head_blade": _head_orig("head_blade"), "head_bond": _head_orig("head_bond"),
    "head_carrier": _head_orig("head_carrier"), "head_scope": _head_orig("head_scope"),
    "head_ebeam": _head_orig("head_ebeam"), "head_probe": _head_orig("head_probe"),
    "head_scan": _head_orig("head_scan"), "head_target": _head_orig("head_target"),
}
assert set(_DISPATCH) == set(ALL_PIDS), set(_DISPATCH) ^ set(ALL_PIDS)


def face(pid, fin, f, mask=0):
    """唯一真值入口：返回 16×16 hex 网格（list[16] of list[16] str）。"""
    fn = _DISPATCH.get(pid)
    assert fn is not None, "未知 pid: %r" % (pid,)
    assert f in FACES, f
    if (pid, f) in CONN_FACES:
        return fn(fin, f, mask & 15)
    return fn(fin, f, 0)


# ── 校验类别（决定跨块连续 / 无竖线断言用哪套）─────────────────────────────
_KIND = {}


def _setup_kinds():
    for (p, f) in CONN_FACES:
        _KIND[(p, f)] = "motif"
    for p in ("cabinet", "plinth", "shell", "roof"):
        for f in ("north", "south", "east", "west"):
            _KIND[(p, f)] = "brick"   # 主结构侧面：拉丝 / 砖砌（校验走同相位检查）
        _KIND[(p, "up")] = "ribs" if p == "roof" else "brick"
    _KIND[("post", "north")] = _KIND[("post", "south")] = _KIND[("post", "east")] = _KIND[("post", "west")] = "brushed_v"
    _KIND[("post", "up")] = _KIND[("post", "down")] = "brushed"
    # 2026-12-31 龙门横梁六面统一：统一面是 mask 0 带描边的基础面，按 plain 审计（不走 brushed 设计面断言）
    for _f in FACES:
        _KIND[("beam", _f)] = "plain"
    _KIND[("busbar", "north")] = _KIND[("busbar", "south")] = "glass"   # 整行贯通条纹 → 同相位
    _KIND[("busbar", "up")] = _KIND[("busbar", "down")] = "brushed"
    _KIND[("conveyor", "up")] = "ribs"
    _KIND[("conveyor", "north")] = _KIND[("conveyor", "south")] = "brushed"
    _KIND[("conveyor", "down")] = "brushed"
    _KIND[("tank", "up")] = "glass"
    _KIND[("tank", "down")] = "brushed"
    for f in ("north", "south", "east", "west"):
        _KIND[("tank", f)] = "brushed"
        _KIND[("grille", f)] = "glass"
        _KIND[("vent", f)] = "glass"
        _KIND[("electrode", f)] = "glass"
    _KIND[("grille", "up")] = "brushed"
    _KIND[("grille", "down")] = "brushed"
    for w in ("win_blue", "win_amber", "win_quartz"):
        for f in ("north", "south", "east", "west"):
            _KIND[(w, f)] = "glass16"   # 16 周期对角：边界差 == 块内均差（逐行/列同分布）
        _KIND[(w, "up")] = "motif"   # 窗框 + 玻璃（非连纹）
        _KIND[(w, "down")] = "motif"
    _KIND[("press_head", "north")] = _KIND[("press_head", "south")] = "brushed"
    _KIND[("press_head", "east")] = _KIND[("press_head", "west")] = "brushed"
    _KIND[("press_head", "up")] = "motif"


_setup_kinds()


def face_kind(pid, f):
    if pid in HEAD_PIDS:
        return "head"   # 原始功能头设计：跳过周期/无孤立/色数约束（只查 16×16 / ≤238）
    return _KIND.get((pid, f), "plain")


def base_audit_kind(pid):
    """基础贴图（mask 0）审计类别：功能头用 'head'（放宽），其余 'plain'（3–7 色 + 孤立 0）。"""
    return "head" if pid in HEAD_PIDS else "plain"


# ═══════════════════════════════════════════════════════════════════════════
# 自检 / 审计
# ═══════════════════════════════════════════════════════════════════════════
def _rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def audit_grid(name, g, kind="plain"):
    """单张 16×16 hex 网格审计：尺寸 / ≤238 / 色数 ≤7 / 孤立像素 0 / 跨块连续。"""
    assert len(g) == 16 and all(len(r) == 16 for r in g), (name, "不是 16×16")
    cols = set()
    maxch = 0
    for row in g:
        for c in row:
            assert isinstance(c, str) and len(c) == 7 and c[0] == "#", (name, c)
            r, gg, b = _rgb(c)
            maxch = max(maxch, r, gg, b)
            cols.add((r, gg, b))
    assert maxch <= MAXCH, (name, "亮部", maxch)
    if kind == "head":
        # 原始第四代功能头设计（2026-12-26 恢复）：只要求 16×16 / 亮部 ≤238；
        # 原设计的色数（可达 9）与孤立像素（倒角/孔洞边缘）保留并记录，不套 v5 周期/无孤立约束。
        return {"name": name, "colors": len(cols), "maxch": maxch, "ix": 0.0, "bx": 0.0, "iy": 0.0, "by": 0.0}
    assert 3 <= len(cols) <= 7, (name, "色数", len(cols))
    # 孤立像素（4 邻全异色）必须 0
    iso = []
    for y in range(16):
        for x in range(16):
            c = g[y][x]
            same = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16 and g[ny][nx] == c:
                    same = True
                    break
            if not same:
                iso.append((x, y))
    assert not iso, (name, "孤立像素", iso[:6], len(iso))
    L = [[0.2126 * _rgb(c)[0] + 0.7152 * _rgb(c)[1] + 0.0722 * _rgb(c)[2] for c in row] for row in g]
    ix = sum(abs(L[y][x] - L[y][x + 1]) for y in range(16) for x in range(15)) / (16 * 15)
    iy = sum(abs(L[y][x] - L[y + 1][x]) for y in range(15) for x in range(16)) / (15 * 16)
    bx = sum(abs(L[y][0] - L[y][15]) for y in range(16)) / 16.0
    by = sum(abs(L[0][x] - L[15][x]) for x in range(16)) / 16.0

    def boundary_in_interior(axis):
        # 每行 / 列：块边界 |ΔL| 必须能在同一条行 / 列的块内相邻差里找到同档值
        vals = []
        for i in range(16):
            if axis == "x":
                line = L[i]
                b = abs(line[0] - line[15])
                inner = [abs(line[j] - line[j + 1]) for j in range(15)]
            else:
                line = [L[y][i] for y in range(16)]
                b = abs(line[0] - line[15])
                inner = [abs(line[j] - line[j + 1]) for j in range(15)]
            vals.append(any(abs(b - v) <= 0.05 for v in inner))
        return all(vals)

    if kind == "motif":
        assert bx <= ix + 0.5 + 1e-9, (name, "motif 边界 x 台阶", bx, ix)
        assert by <= iy + 0.5 + 1e-9, (name, "motif 边界 y 台阶", by, iy)
    elif kind == "glass16":
        # 16 周期 45° 对角：块边界边（col15→col0 / row15→row0）就是周期里的下一条边；
        # 16 行 / 列上边界差遍历全部 16 个周期跃迁各一次 → 边界均差必须严格等于块内均差。
        assert abs(bx - ix) <= 0.01, (name, "glass16 边界 x 均差 != 块内均差", bx, ix)
        assert abs(by - iy) <= 0.01, (name, "glass16 边界 y 均差 != 块内均差", by, iy)
    elif kind in ("brushed", "brushed_v", "ribs", "brick", "glass"):
        if not boundary_in_interior("x"):
            raise AssertionError((name, "跨块 x 不连续（边界差 %0.2f 不在块内同档）" % bx, kind))
        if not boundary_in_interior("y"):
            raise AssertionError((name, "跨块 y 不连续（边界差 %0.2f 不在块内同档）" % by, kind))
    if kind == "brushed":
        # 无竖线：每列最长同色竖段 ≤3，且每列 ≥3 种字符
        mr = 1
        for x in range(16):
            run = 1
            cnt = set()
            for y in range(16):
                cnt.add(g[y][x])
                if y and g[y][x] == g[y - 1][x]:
                    run += 1
                    mr = max(mr, run)
                else:
                    run = 1
            assert len(cnt) >= 3, (name, "列 %d 太单调" % x, cnt)
        assert mr <= 3, (name, "竖线事件：最长同色竖段", mr)
    return {"name": name, "colors": len(cols), "maxch": maxch, "ix": ix, "bx": bx, "iy": iy, "by": by}


def self_check(verbose=False):
    """39 件基础面（234）+ 138 连纹面 × 16 mask（2208）全部静态断言。返回统计。"""
    import gen_v4_blocks_assets as B   # 延迟导入避免循环
    n_base = n_conn = 0
    worst = []
    head_cols = []
    for (bid, pid, fin) in B.V4_BLOCKS:
        for f in FACES:
            g = face(pid, fin, f, 0)
            audit_grid("%s_%s" % (bid, f), g, base_audit_kind(pid))
            n_base += 1
            if pid in HEAD_PIDS:
                head_cols.append(len({c for row in g for c in row}))
            if (pid, f) in CONN_FACES:
                # 设计面（mask 15，无描边）做跨块连续 / 无竖线审计
                info = audit_grid("v4_design_%s_%s" % (bid[3:], f), face(pid, fin, f, 15), face_kind(pid, f))
                worst.append(info)
                seen = set()
                for mask in range(16):
                    gm = face(pid, fin, f, mask)
                    audit_grid("v4c_%s_%s_m%02d" % (bid[3:], f, mask), gm, "plain")
                    seen.add(tuple(tuple(r) for r in gm))
                    n_conn += 1
                if pid == "beam":
                    # 龙门横梁六面统一（2026-12-31）：16 mask 刻意全等（唯一例外）
                    assert len(seen) == 1, (bid, f, "beam 六面统一应 16 mask 全等")
                else:
                    assert len(seen) == 16, (bid, f, "16 mask 不互异")
            else:
                # 非连纹面：base 自身就是设计面
                info = audit_grid("v4_design_%s_%s" % (bid[3:], f), g, face_kind(pid, f))
                worst.append(info)
    # 龙门横梁六面统一：6 面 × 16 mask 全部等于统一面（原 north mask 0）
    beam_ref = face("beam", None, BEAM_UNIFIED_FACE, BEAM_UNIFIED_MASK)
    for f in FACES:
        for mask in range(16):
            assert face("beam", None, f, mask) == beam_ref, ("beam 六面统一", f, mask)
    assert n_base == 234, n_base
    assert n_conn == 2208, n_conn
    if verbose:
        for w in worst:
            print("%-28s col%d maxch%3d | ix %.2f bx %.2f iy %.2f by %.2f"
                  % (w["name"], w["colors"], w["maxch"], w["ix"], w["bx"], w["iy"], w["by"]))
    print("v4_textures_v5 self_check OK: %d base faces + %d conn masks" % (n_base, n_conn))
    print("  heads (original 4th-gen design restored; not audited for periodic/iso): faces=%d colors=%d-%d"
          % (len(head_cols), min(head_cols), max(head_cols)))
    return n_base, n_conn


if __name__ == "__main__":
    import importlib
    self_check(verbose=("-v" in sys.argv))
