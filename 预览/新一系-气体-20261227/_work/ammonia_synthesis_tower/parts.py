# -*- coding: utf-8 -*-
"""合成氨塔 ammonia_synthesis_tower —— 专属特殊件（新一系）

4 件签名件：
  hx  合成塔·换热段   （2×2 四分之一筒节，下段：进出料换热段，管板 + 管束竖肋 / 检修盖）
  cb  合成塔·催化床   （2×2 四分之一筒节，中段：触媒床钢带 + 压盖/测温口）
  sd  合成塔·塔顶封头 （2×2 四分之一封头：收肩 + 顶部出气口）
  cp  循环压缩机      （单格：滑座 + 机身 + 前阀箱飞轮 + 顶阀盖；西侧接电机、东侧接塔）

塔身三件用「四分之一筒节」盒子几何：每格的圆心落在 2×2 组的内角，
四格拼成一根直径约 30px 的粗短高压筒体（暖瓷搪瓷机壳 + 钢灰法兰/钢带）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

PAL = kit.PAL
F, B2, RECT, G, iron, _hx = kit.F, kit.B2, kit.RECT, kit.G, kit.iron, kit._hx

ST = PAL["steel"]
CR = PAL["cream"]
GR = PAL["graphite"]


# ───────────────────────────────────────────────────────────────────────────
# 色板映射
# ───────────────────────────────────────────────────────────────────────────
def _ctm():
    """暖瓷搪瓷（小写 e/d/m/k/l/h）+ 钢灰（大写 E/D/M/K/S）+ 石墨（I/J/N/O，内部衬里）。"""
    tm = kit.ramp_tm("cream")
    tm.update({
        "E": ST["e"], "D": ST["d"], "M": ST["m"], "K": ST["k"], "S": ST["h"],
        "I": GR["e"], "J": GR["d"], "N": GR["m"], "O": GR["l"],
    })
    return tm


def _gtm():
    """石墨蓝灰（压机）+ 钢灰（S/T/U/V）。"""
    tm = kit.ramp_tm("graphite")
    tm.update({"S": ST["h"], "T": ST["m"], "U": ST["d"], "V": ST["e"]})
    return tm


# ───────────────────────────────────────────────────────────────────────────
# 塔身四分之一筒节：侧壁通用画法（暖瓷搪瓷 + 钢灰法兰环）
#   纹理约定（四分之一筒节被旋转拼成 2×2 筒体后）：
#     列 0..1  = 筒体最外缘（曲面背光，压暗）
#     列 2..13 = 主筒面
#     列 14..15= 筒体中缝纵带（铆接压条：两块四分之一筒节在此对接）
#     行 0 = 顶（y=16），行 15 = 底（y=0）
# ───────────────────────────────────────────────────────────────────────────
def _tower_body(g):
    F(g, 0, 1, 0, 15, "m")            # 外缘压暗
    F(g, 14, 14, 0, 15, "D")          # 中缝压条
    F(g, 15, 15, 0, 15, "M")
    return g


def _flange_top(g):
    """顶法兰环：行 0..1 钢灰 + 2×2 螺栓；行 2 暖瓷柔影。"""
    F(g, 0, 15, 0, 1, "M")
    for c0 in (3, 7, 11):
        B2(g, (c0, c0 + 1), (0, 1), "D")
    F(g, 15, 15, 0, 1, "D")
    F(g, 2, 13, 2, 2, "m")
    return g


def _flange_bot(g):
    """底法兰环：行 14..15 钢灰（下端与下一节顶法兰拼成整圈带螺栓的法兰）。"""
    F(g, 0, 15, 14, 15, "M")
    F(g, 15, 15, 14, 15, "D")
    F(g, 2, 13, 13, 13, "m")
    return g


def _band(g, r0, r1, ch="M"):
    """横向钢灰带（行 r0..r1），中缝列 15 换成 "D" 保持压条断面。"""
    F(g, 0, 14, r0, r1, ch)
    F(g, 15, 15, r0, r1, "D")
    return g


def _liner_south(kind):
    """内侧面（拼成 2×2 筒体后在内部，被邻块遮住）：筒内衬里 + 环向加强圈。"""
    g = G("N")
    F(g, 0, 15, 0, 1, "I")
    F(g, 0, 15, 14, 15, "I")
    F(g, 0, 1, 0, 15, "I")
    F(g, 14, 15, 0, 15, "I")
    F(g, 4, 11, 0, 1, "J")
    F(g, 4, 11, 14, 15, "J")
    F(g, 0, 1, 4, 11, "J")
    F(g, 14, 15, 4, 11, "J")
    if kind == "hx":
        F(g, 3, 9, 5, 7, "J")
        F(g, 5, 10, 9, 10, "O")
        B2(g, (6, 7), (5, 6), "N")
    elif kind == "cb":
        F(g, 3, 12, 6, 7, "J")
        F(g, 4, 10, 9, 10, "O")
        B2(g, (4, 5), (5, 5), "J")
    else:
        F(g, 4, 11, 5, 8, "J")
        B2(g, (6, 7), (7, 8), "O")
    return g


def _liner_east(kind):
    """内侧面（另一向）：内衬板 + 竖向筋。"""
    g = G("I")
    F(g, 2, 5, 2, 13, "N")
    F(g, 8, 11, 2, 13, "N")
    if kind == "hx":
        F(g, 13, 14, 3, 12, "J")
        B2(g, (3, 4), (6, 7), "J")
    elif kind == "cb":
        F(g, 13, 14, 3, 12, "J")
        F(g, 4, 10, 7, 8, "O")
    else:
        F(g, 13, 14, 2, 13, "J")
        B2(g, (9, 10), (6, 7), "O")
    F(g, 3, 12, 0, 1, "J")
    F(g, 3, 12, 14, 15, "J")
    F(g, 0, 1, 4, 11, "J")
    F(g, 14, 15, 4, 11, "J")
    return g


def _mating_top(kind):
    """顶面（被上一节盖住）：钢灰对接口 + 螺栓圈。"""
    g = G("M")
    F(g, 0, 15, 0, 0, "D")
    F(g, 0, 15, 15, 15, "D")
    F(g, 0, 0, 0, 15, "D")
    F(g, 15, 15, 0, 15, "D")
    if kind == "hx":
        for c0 in (4, 9):
            for r0 in (4, 9):
                B2(g, (c0, c0 + 1), (r0, r0 + 1), "D")
        F(g, 6, 9, 6, 9, "K")
        F(g, 7, 8, 7, 8, "M")
    else:
        F(g, 3, 12, 3, 12, "D")
        F(g, 4, 11, 4, 11, "K")
        F(g, 6, 9, 6, 9, "M")
        B2(g, (6, 7), (6, 7), "D")
        B2(g, (6, 7), (8, 9), "D")
    F(g, 5, 10, 0, 0, "M")
    F(g, 5, 10, 15, 15, "M")
    F(g, 0, 0, 5, 10, "M")
    F(g, 15, 15, 5, 10, "M")
    return g


def _mating_bottom(kind, dome=False):
    """底面（换热段 hx 用，坐在暖瓷地台上）：外缘压暗 + 中央检修孔盖。
    （催化床/封头的下法兰对接面另见 _cb_down / _sd_down。）"""
    g = iron(hi=False)
    F(g, 0, 1, 0, 15, "m")
    F(g, 0, 15, 0, 0, "D")
    F(g, 0, 15, 15, 15, "D")
    F(g, 0, 0, 0, 15, "D")
    F(g, 15, 15, 0, 15, "D")
    F(g, 5, 10, 0, 0, "M")
    F(g, 5, 10, 15, 15, "M")
    F(g, 0, 0, 5, 10, "M")
    F(g, 15, 15, 5, 10, "M")
    if dome:
        F(g, 4, 11, 4, 11, "M")
        RECT(g, 4, 4, 11, 11, "D")
        F(g, 7, 8, 7, 8, "D")
        F(g, 2, 13, 7, 8, "M")
    elif kind == "hx":
        F(g, 3, 12, 4, 11, "M")
        RECT(g, 3, 4, 12, 11, "D")
        F(g, 7, 8, 7, 8, "D")
    else:
        F(g, 4, 11, 4, 11, "M")
        RECT(g, 4, 4, 11, 11, "D")
        F(g, 2, 13, 7, 8, "M")
    return g


# ── hx 合成塔·换热段 ────────────────────────────────────────────────────────
def _hx_north():
    g = iron(hi=False)
    _tower_body(g)
    _flange_top(g)
    _flange_bot(g)
    # 薄钢管板（行 6..7）+ 管束竖肋（行 9..12，三根 2px 暖瓷暗肋）
    _band(g, 6, 7)
    for c0 in (3, 7, 11):
        F(g, c0, c0 + 1, 9, 12, "m")
    return g


def _hx_west():
    g = iron(hi=False)
    _tower_body(g)
    _flange_top(g)
    _flange_bot(g)
    _band(g, 6, 7)
    # 换热段检修盖：5×5 钢灰压盖 + 2×2 暗心（行 8..12）
    F(g, 4, 8, 8, 12, "M")
    RECT(g, 4, 8, 8, 12, "D")
    B2(g, (6, 7), (10, 11), "D")
    return g


def _hx_tex(_fin=None):
    tm = _ctm()
    return {
        "north": _hx(_hx_north(), tm),
        "west": _hx(_hx_west(), tm),
        "east": _hx(_liner_east("hx"), tm),
        "south": _hx(_liner_south("hx"), tm),
        "up": _hx(_mating_top("hx"), tm),
        "down": _hx(_mating_bottom("hx"), tm),
    }


# ── cb 合成塔·催化床 ────────────────────────────────────────────────────────
def _cb_belt(g):
    """触媒床钢带：行 5..8 钢灰 + 行 9 暖瓷柔影。"""
    _band(g, 5, 8)
    F(g, 2, 13, 9, 9, "m")
    return g


def _cb_north():
    g = iron(hi=False)
    _tower_body(g)
    _flange_top(g)
    _flange_bot(g)
    _cb_belt(g)
    # 钢带压盖（列 5..8 行 5..8：暗框 + 2×2 亮心）
    RECT(g, 5, 5, 8, 8, "D")
    F(g, 6, 7, 6, 7, "M")
    F(g, 2, 13, 10, 10, "m")
    return g


def _cb_west():
    g = iron(hi=False)
    _tower_body(g)
    _flange_top(g)
    _flange_bot(g)
    _cb_belt(g)
    # 测温/淬冷口压座（列 3..6 行 5..8）
    RECT(g, 3, 5, 6, 8, "D")
    F(g, 4, 5, 6, 7, "M")
    B2(g, (4, 5), (6, 7), "D")
    F(g, 9, 12, 6, 7, "m")
    F(g, 2, 13, 10, 10, "m")
    return g


def _cb_down():
    """底面（催化床下法兰对接面，压在换热段顶法兰上）：
    外圈钢法兰环（上/左受光 K/S，下/右压暗 M）+ 螺栓带 8 颗 2×2 暗螺孔（上 3 / 下 3 / 左 1 / 右 1）
    + 暗缝环 D + 中央触媒筛板暗面（K 筛条夹两颗 2×2 暗筛孔）。"""
    g = G("M")
    rows = (
        "KKKSSSSSSSSSSKKK",
        "KKMMMMMMMMMMMMKK",
        "KKDDMMMDDMMMDDKK",
        "KKDDMMMDDMMMDDKK",
        "KKDDDDDDDDDDDDKK",
        "KKMMDKKKKKKDMMMM",
        "KKMMDKDDKKKDMMMM",
        "KKDDDKDDKKKDMMMM",
        "KKDDDKKKDDKDMMMM",
        "KKMMDKKKDDKDMMMM",
        "KKMMDKKKKKKDMMMM",
        "MMDDDDDDDDDDDDMM",
        "MMDDMMMDDMMMDDMM",
        "MMDDMMMDDMMMDDMM",
        "MMKKKKKKKKKKKKMM",
        "MMDDDDDDDDDDDDMM",
    )
    for r, s in enumerate(rows):
        for c, ch in enumerate(s):
            g[r][c] = ch
    return g


def _cb_tex(_fin=None):
    tm = _ctm()
    return {
        "north": _hx(_cb_north(), tm),
        "west": _hx(_cb_west(), tm),
        "east": _hx(_liner_east("cb"), tm),
        "south": _hx(_liner_south("cb"), tm),
        "up": _hx(_mating_top("cb"), tm),
        "down": _hx(_cb_down(), tm),
    }


# ── sd 合成塔·塔顶封头 ──────────────────────────────────────────────────────
# 可见区：出气口 行 0..2 列 10..16；封头球面 行 3..11 列 6..16；底法兰圈 行 12..15 列 4..16
def _sd_collar(g):
    """底法兰环（与催化床顶法兰对接）：行 12..15 钢灰 + 螺栓。"""
    F(g, 0, 15, 12, 15, "M")
    F(g, 0, 14, 12, 12, "D")
    F(g, 15, 15, 12, 12, "M")
    B2(g, (5, 6), (13, 14), "D")
    B2(g, (10, 11), (13, 14), "D")
    F(g, 15, 15, 13, 15, "D")
    return g


def _sd_neck(g):
    """顶部出气口颈：行 0..2 列 10..15 钢灰。"""
    F(g, 10, 14, 0, 1, "M")
    F(g, 15, 15, 0, 1, "D")
    F(g, 10, 14, 2, 2, "D")
    F(g, 15, 15, 2, 2, "M")
    return g


def _sd_north():
    g = iron(hi=False)
    _tower_body(g)
    _sd_neck(g)
    # 封头顶部受光边（行 3..4）
    F(g, 6, 13, 3, 4, "l")
    # 肩部吊耳压板（列 7..10 行 6..8）
    F(g, 7, 10, 6, 7, "M")
    F(g, 7, 10, 8, 8, "D")
    # 肩部曲面柔影
    F(g, 2, 13, 11, 11, "m")
    _sd_collar(g)
    return g


def _sd_west():
    g = iron(hi=False)
    _tower_body(g)
    _sd_neck(g)
    F(g, 6, 13, 3, 4, "l")
    # 肩部铭牌（列 5..9 行 6..8）+ 左侧刻度块
    F(g, 5, 9, 6, 8, "M")
    RECT(g, 5, 6, 9, 8, "D")
    F(g, 2, 3, 6, 9, "m")
    F(g, 2, 13, 11, 11, "m")
    _sd_collar(g)
    return g


def _sd_up():
    """封头顶视：圆心在角 (16,16)；由内到外：出气口暗孔→口缘→顶盖→底法兰圈→外缘。"""
    g = G("m")
    for r in range(16):
        for c in range(16):
            d = max(16 - c, 16 - r)
            if d <= 4:
                g[r][c] = "D"          # 出气口暗孔
            elif d <= 6:
                g[r][c] = "M"          # 口缘
            elif d <= 8:
                g[r][c] = "l"          # 顶盖受光
            elif d <= 10:
                g[r][c] = "k"          # 顶盖外圈
            elif d <= 12:
                g[r][c] = "M"          # 底法兰圈顶面
            else:
                g[r][c] = "m" if ((c // 2 + r // 2) % 2 == 0) else "k"
    # 法兰圈螺栓 + 顶盖压钉
    B2(g, (4, 5), (9, 10), "D")
    B2(g, (9, 10), (4, 5), "D")
    B2(g, (6, 7), (6, 7), "D")
    return g


def _sd_down():
    """底面（封头下法兰对接面，坐在催化床顶法兰上）：
    大一圈的外法兰环（上/左受光 K/S，右/下压暗 M/D）+ 四角 4 颗 2×2 暗螺栓
    + 石墨密封垫圈 J（2px 方环）+ 中央十字加强筋（2px 宽 K 肋）夹四块 2×2 暗凹格。"""
    g = G("M")
    rows = (
        "KKSSSSSSSSSSSSKK",
        "KDDMMKKKKKKMMDDK",
        "KDDMMMMMMMMMMDDK",
        "KKKJJJJJJJJJJMMM",
        "KKKJJJJJJJJJJMMM",
        "KKKJJDDKKDDJJMMM",
        "KKKJJDDKKDDJJMMM",
        "KKKJJKKKKKKJJMMM",
        "KKKJJKKKKKKJJMMM",
        "KKKJJDDKKDDJJMMM",
        "KKKJJDDKKDDJJMMM",
        "KKKJJJJJJJJJJMMM",
        "KKKJJJJJJJJJJMMM",
        "MDDMMMMMMMMMMDDM",
        "MDDMMMMMMMMMMDDM",
        "MMDDDDDDDDDDDDMM",
    )
    for r, s in enumerate(rows):
        for c, ch in enumerate(s):
            g[r][c] = ch
    return g


def _sd_tex(_fin=None):
    tm = _ctm()
    return {
        "north": _hx(_sd_north(), tm),
        "west": _hx(_sd_west(), tm),
        "east": _hx(_liner_east("sd"), tm),
        "south": _hx(_liner_south("sd"), tm),
        "up": _hx(_sd_up(), tm),
        "down": _hx(_sd_down(), tm),
    }


# ── cp 循环压缩机 ──────────────────────────────────────────────────────────
def _cp_skirt(g):
    """滑座边：上沿 T + 下沿 U + 两端 T 端块 + 两处 U 地脚块（避免整行单色）。"""
    F(g, 0, 15, 14, 15, "U")
    F(g, 0, 15, 13, 13, "T")
    F(g, 0, 1, 13, 15, "T")
    F(g, 14, 15, 13, 15, "T")
    B2(g, (4, 5), (13, 14), "U")
    B2(g, (10, 11), (13, 14), "U")
    return g


def _cp_north():
    """正面（阀箱 + 飞轮）：圆心 (8,9)。本面只用 钢灰 S/U/V + 铜轮毂 C（≤5 色）。"""
    g = iron(hi=False)
    _cp_skirt(g)
    # 阀箱上沿
    F(g, 3, 13, 4, 4, "S")
    F(g, 3, 13, 5, 5, "U")
    # 飞轮：外环 S / 内盘 U / 铜轮毂 C
    for r in range(16):
        for c in range(16):
            dd = ((c - 8) ** 2 + (r - 9) ** 2) ** 0.5
            if 3.2 <= dd <= 4.6:
                g[r][c] = "S"
            elif dd < 3.2:
                g[r][c] = "U"
    B2(g, (7, 8), (8, 9), "C")
    # 阀箱两角螺栓
    B2(g, (4, 5), (5, 5), "U")
    B2(g, (11, 12), (5, 5), "U")
    # 东侧塔法兰座（列 14..15 行 5..10）
    F(g, 14, 15, 5, 10, "S")
    F(g, 14, 14, 6, 9, "U")
    # 本面统一把滑座 T 提亮为 S，色数压到 5
    for r in range(16):
        for c in range(16):
            if g[r][c] == "T":
                g[r][c] = "S"
    return g


def _cp_west():
    """电机侧（局部西 = 世界东）：联轴器座 + 散热肋。"""
    g = iron(hi=False)
    _cp_skirt(g)
    F(g, 5, 11, 0, 2, "T")
    F(g, 5, 11, 3, 3, "U")
    F(g, 3, 13, 6, 6, "U")
    F(g, 3, 13, 10, 10, "U")
    RECT(g, 4, 4, 12, 11, "T")
    return g


def _cp_east():
    """塔侧（局部东 = 世界西）：排出法兰 + 铭牌。"""
    g = iron(hi=False)
    _cp_skirt(g)
    F(g, 5, 11, 0, 2, "T")
    F(g, 5, 11, 3, 3, "U")
    # 排出法兰座（列 10..15 行 4..11）
    F(g, 10, 15, 4, 11, "T")
    RECT(g, 10, 4, 14, 11, "U")
    F(g, 12, 13, 6, 9, "U")
    # 铭牌（列 3..7 行 6..8）
    F(g, 3, 7, 6, 8, "T")
    RECT(g, 3, 6, 7, 8, "U")
    return g


def _cp_south():
    """背面（局部南 = 世界北）：检修盖板 + 两侧散热槽。"""
    g = iron(hi=False)
    _cp_skirt(g)
    F(g, 5, 11, 0, 2, "T")
    F(g, 5, 11, 3, 3, "U")
    F(g, 4, 10, 5, 10, "T")
    RECT(g, 4, 5, 10, 10, "U")
    F(g, 6, 8, 7, 7, "U")
    F(g, 6, 8, 8, 8, "T")
    F(g, 12, 13, 6, 9, "U")
    F(g, 1, 2, 6, 9, "U")
    return g


def _cp_up():
    """顶视：机身顶板 + 顶部阀盖 + 两侧小法兰。"""
    g = iron(hi=False)
    RECT(g, 1, 1, 14, 14, "T")
    F(g, 5, 11, 5, 11, "T")
    RECT(g, 5, 5, 11, 11, "U")
    B2(g, (7, 8), (7, 8), "U")
    B2(g, (7, 8), (6, 6), "T")
    F(g, 14, 15, 10, 15, "T")
    F(g, 0, 1, 5, 11, "T")
    return g


def _cp_down():
    """底面（贴在暖瓷地台上）：滑座底板 + 地脚螺栓。"""
    g = G("U")
    F(g, 1, 14, 1, 14, "T")
    F(g, 2, 13, 2, 13, "U")
    for (c0, r0) in ((3, 3), (11, 3), (3, 11), (11, 11)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "S")
    F(g, 6, 9, 6, 9, "T")
    F(g, 7, 8, 7, 8, "U")
    F(g, 5, 10, 0, 0, "T")
    F(g, 5, 10, 15, 15, "T")
    F(g, 0, 0, 5, 10, "T")
    F(g, 15, 15, 5, 10, "T")
    return g


def _cp_tex(_fin=None):
    tm = _gtm()
    return {
        "north": _hx(_cp_north(), tm),
        "south": _hx(_cp_south(), tm),
        "east": _hx(_cp_east(), tm),
        "west": _hx(_cp_west(), tm),
        "up": _hx(_cp_up(), tm),
        "down": _hx(_cp_down(), tm),
    }


# ───────────────────────────────────────────────────────────────────────────
# 盒子几何
# ───────────────────────────────────────────────────────────────────────────
# 四分之一筒节（局部北/西面为筒体外表面，圆心在格角 (16,16)）：5 盒
_QUAD_BOXES = [
    (6, 0, 6, 16, 16, 16),    # 内芯方柱
    (4, 0, 6, 6, 16, 16),     # 西缘台阶
    (0, 0, 10, 4, 16, 16),    # 西南圆角
    (6, 0, 4, 16, 16, 6),     # 北缘台阶
    (10, 0, 0, 16, 16, 4),    # 东北圆角
]

# 封头：底法兰圈 → 收肩封头 → 顶部出气口
_DOME_BOXES = [
    (4, 0, 7, 16, 4, 16),
    (7, 0, 4, 16, 4, 7),
    (6, 4, 6, 16, 13, 16),
    (10, 13, 10, 16, 16, 16),
]

# 循环压缩机：机身 + 前阀箱 + 顶阀盖 + 西联轴器 + 东排出法兰
_CP_BOXES = [
    (2, 0, 2, 14, 12, 14),
    (3, 0, 0, 13, 12, 2),
    (5, 12, 5, 11, 16, 11),
    (0, 5, 5, 2, 11, 11),
    (14, 6, 10, 16, 11, 16),
]

SPECIAL = [
    dict(pid="conv_exchanger", token="hx", zh="合成塔换热段", en="Converter Exchanger Section",
         facing="4", conn={}, border_pal="steel", boxes=_QUAD_BOXES,
         desc="合成塔下段四分之一筒节：暖瓷搪瓷筒壳 + 钢灰法兰环 + 薄管板/管束竖肋与检修盖（2×2 拼成粗短高压筒体下段）。",
         tex=_hx_tex),
    dict(pid="cat_bed", token="cb", zh="合成塔催化床", en="Catalyst Bed Section",
         facing="4", conn={}, border_pal="steel", boxes=_QUAD_BOXES,
         desc="合成塔中段四分之一筒节：钢灰触媒床钢带 + 压盖/测温淬冷口 + 上下法兰环。",
         tex=_cb_tex),
    dict(pid="conv_dome", token="sd", zh="合成塔顶封头", en="Converter Dome Head",
         facing="4", conn={}, border_pal="steel", boxes=_DOME_BOXES,
         desc="合成塔顶四分之一封头：法兰圈收肩 + 顶部出气口 + 吊耳压板/铭牌。",
         tex=_sd_tex),
    dict(pid="circ_compressor", token="cp", zh="循环压缩机", en="Circulation Compressor",
         facing="4", conn={}, border_pal="steel", boxes=_CP_BOXES,
         desc="合成回路循环压缩机：石墨机身 + 前阀箱飞轮（铜轮毂）+ 顶阀盖；西侧联轴器接电机、东侧排出法兰贴合成塔换热段。",
         tex=_cp_tex),
]
