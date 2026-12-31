# -*- coding: utf-8 -*-
"""group_a1 · 工艺前道 6 台中控台终端贴图 R2（clean-only · 强化五面区分度，2026-12-30）。

范围：arc_furnace / zone_refiner / crystal_puller / wafer_saw / polisher / clean_station。

R2 五面语法（每台、每面）
--------------------------
* front（唯一操作面）：保留 R1 正面——唯一带表盘 + 主功能观察窗/主机构，
  黄铜主框 + 熔橙/电弧/冷却液/浆料/水蓝/晶圆白等功能色，是五面中对比最强、最亮眼的一面。
* back（检修散热面）：大百叶散热栅或大检修门（铰链/拉手/锁扣）+ 管线接口；
  只用 body/edge/frame/frameLo/dark，4–5 色，无表盘/屏幕/按钮/窗口/发光/亮色标志。
* side（服务通道面）：纵向管路/电缆/母排/散热鳍/料筒贯穿上下，大面积 body；
  无表盘/屏幕/按钮/观察窗，最多 1 个小阀/接头。
* top（屋顶机构面）：一个大尺度俯视机构（烟囱/加热环/滑轮/锯片/电机/滤罐盖），
  大面积 body，无窗无表，4–5 色；功能色仅 2×2 点缀。
* bottom（承重底座面）：深色钢底梁/滑轨/地脚/托盘/格栅/排液口，最暗、最简单，
  只用 edge/dark/frameLo 三色大块平涂。

本文件只依赖 console_term_lib（以及 console_term_body 取主体色真值）；画布仍用
palette token + 固定语义字面色书写；本轮交付/校验/预览只看 clean。
模块导入时对 6 台调用 ``LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0])``，
因此直接 ``LIB.render_face(DESIGNS[mid], face, "clean", mid=mid)`` 即可。

接口：``DESIGNS = {mid: {"desc": str, "front": fn, "side": fn, "top": fn,
"back": fn, "bottom": fn}}``。
"""
import math
import os
import sys

sys.dont_write_bytecode = True

try:
    import console_term_lib as LIB
    import console_term_body as BODY
    from console_term_lib import (AMBER, COPPER, COPPER_HI, CYAN, ORANGE, WHITE)
except ImportError:  # 并入 工具/console_designs/ 后，从任意目录导入都把 工具/ 加进 sys.path
    _HERE = os.path.dirname(os.path.abspath(__file__))
    _TOOLS = os.path.abspath(os.path.join(_HERE, ".."))
    if _TOOLS not in sys.path:
        sys.path.insert(0, _TOOLS)
    import console_term_lib as LIB
    import console_term_body as BODY
    from console_term_lib import (AMBER, COPPER, COPPER_HI, CYAN, ORANGE, WHITE)

# ── 本组固定功能色（全部逐通道 ≤238；用于正面及顶面 2×2 点缀） ──────────────
ARC = "#b4e4ee"        # 电弧：冰青白（石墨电极间放电）
WATER = "#2f7fb8"      # 水/冷却液主体
WATER_HI = "#6fb8dc"   # 水面高光/气泡
CREAM = "#d2c9b2"      # 浆料桶搪瓷奶油色
CERAMIC = "#d6d0bc"    # 陶瓷绝缘子

# 本组机器清单（与 console_term_catalog 顺序/命名一致）
MACHINES = (
    "arc_furnace", "zone_refiner", "crystal_puller",
    "wafer_saw", "polisher", "clean_station",
)


# ══════════════════════════════════════════════════════════════════════════
# 通用绘制工具
# ══════════════════════════════════════════════════════════════════════════
def _paint(c, art, legend):
    """把 16×16 字符像素图按 legend（字符 -> token/字面色）画到 Canvas 上。"""
    rows = [r.strip() for r in art.strip("\n").splitlines()]
    assert len(rows) == 16, "像素图必须 16 行，得到 %d" % len(rows)
    for y, row in enumerate(rows):
        assert len(row) == 16, "第 %d 行长度 %d（应为 16）：%r" % (y, len(row), row)
        for x, ch in enumerate(row):
            try:
                col = legend[ch]
            except KeyError:
                raise AssertionError("第 %d 行第 %d 列字符 %r 不在 legend" % (y, x, ch))
            c.px(x, y, col)


def _stamp(c, x0, y0, rows, legend):
    """把小像素块盖到 (x0,y0)。"""
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            c.px(x0 + dx, y0 + dy, legend[ch])


def _border(c):
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")


def _gauge5(c, x0, y0, corner="ne", needle=AMBER, rim="brass", face="dark",
            square_corners=()):
    """5×5 圆角黄铜表盘：四角切角的 brass 外圈 + 3×3 dark 表底 + 2×2 指针楔形。"""
    for yy in range(5):
        for xx in range(5):
            is_corner = xx in (0, 4) and yy in (0, 4)
            if is_corner and (xx, yy) not in square_corners:
                continue
            col = rim if (xx in (0, 4) or yy in (0, 4)) else face
            c.px(x0 + xx, y0 + yy, col)
    if corner == "ne":
        c.rect(x0 + 2, y0 + 1, x0 + 3, y0 + 2, needle)
    elif corner == "nw":
        c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, needle)
    elif corner == "se":
        c.rect(x0 + 2, y0 + 2, x0 + 3, y0 + 3, needle)
    elif corner == "sw":
        c.rect(x0 + 1, y0 + 2, x0 + 2, y0 + 3, needle)
    elif corner == "e":
        c.rect(x0 + 2, y0 + 1, x0 + 3, y0 + 3, needle)
    elif corner == "w":
        c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 3, needle)
    elif corner == "n":
        c.rect(x0 + 1, y0 + 1, x0 + 3, y0 + 2, needle)
    elif corner == "s":
        c.rect(x0 + 1, y0 + 2, x0 + 3, y0 + 3, needle)
    else:
        raise ValueError("unknown corner %r" % (corner,))


# ══════════════════════════════════════════════════════════════════════════
# 1. arc_furnace · 石墨电极电弧熔化硅料/金属
# ══════════════════════════════════════════════════════════════════════════
# ── FRONT（唯一操作面，沿用 R1）──
_ARC_FRONT = """
################
#bbbbbbbbb.....#
#bdffdffdb.....#
#bdffdffdb.....#
#bdffdffdb.....#
#bdffdffdb.....#
#bddaadddb.....#
#bdddaaddb.....#
#bddaadddb.....#
#bdddddddb.....#
#bdddddddb.....#
#bbbbbbbbb.....#
#..............#
#..............#
#..............#
################
"""
_ARC_FRONT_LEG = {".": "body", "#": "edge", "b": "brass", "d": "dark",
                  "f": "frame", "a": ARC, "o": ORANGE}


def _arc_front(c):
    _paint(c, _ARC_FRONT, _ARC_FRONT_LEG)
    # 炉膛底部熔池（整块熔橙 7×2）
    c.rect(2, 9, 8, 10, ORANGE)
    # 右侧：电流表（黄铜表圈 + 炭黑表底 + 熔橙指针）
    _gauge5(c, 10, 2, "ne", needle=ORANGE)
    # 电流粗条
    _stamp(c, 10, 8, ["bbbbb", "boodb", "boodb", "bbbbb"],
           {"b": "brass", "o": ORANGE, "d": "dark"})
    # 合闸铭牌
    _stamp(c, 10, 12, ["bbbbb", "bdddb", "bbbbb"],
           {"b": "brass", "d": "dark"})


# ── SIDE（纵向：两根贯穿上下的动力电缆 + 2 道黄铜压箍 + 铜色环）──
_ARC_SIDE = """
################
#..dd......dd..#
#..dd......dd..#
#..dd......dd..#
#.bbbbbbbbbbbb.#
#.bbbbbbbbbbbb.#
#..dd......dd..#
#..cc......cc..#
#..cc......cc..#
#..dd......dd..#
#.bbbbbbbbbbbb.#
#.bbbbbbbbbbbb.#
#..dd......dd..#
#..dd......dd..#
#..dd......dd..#
################
"""
_ARC_SIDE_LEG = {".": "body", "#": "edge", "d": "dark", "b": "brass", "c": COPPER}


def _arc_side(c):
    _paint(c, _ARC_SIDE, _ARC_SIDE_LEG)


# ── TOP（俯视：大圆形排烟烟囱口 + 黄铜余烬 2×2）──
_ARC_TOP = """
################
#..............#
#.....ffff.....#
#...ffffffff...#
#..fffddddfff..#
#..ffddddddff..#
#.ffddddddddff.#
#.ffdddoodddff.#
#.ffdddoodddff.#
#.ffddddddddff.#
#..ffddddddff..#
#..fffddddfff..#
#...ffffffff...#
#.....ffff.....#
#..............#
################
"""
_ARC_TOP_LEG = {".": "body", "#": "edge", "f": "frame", "d": "dark", "o": ORANGE}


def _arc_top(c):
    _paint(c, _ARC_TOP, _ARC_TOP_LEG)


# ── BACK（检修散热面：整幅三大横百叶 + 底部内凹拉手检修盖；4 色低对比）──
_ARC_BACK = """
################
#oooooooooooooo#
#ooddddddddddoo#
#ooddddddddddoo#
#oooooooooooooo#
#ooddddddddddoo#
#ooddddddddddoo#
#oooooooooooooo#
#ooddddddddddoo#
#ooddddddddddoo#
#oooooooooooooo#
#.oooooooooooo.#
#.ooooddddoooo.#
#.ooooddddoooo.#
#..............#
################
"""
_ARC_BACK_LEG = {".": "body", "#": "edge", "o": "frameLo", "d": "dark"}


def _arc_back(c):
    _paint(c, _ARC_BACK, _ARC_BACK_LEG)


# ── BOTTOM（暗色承重底座：深色底板 + 两条工字滑梁 + 四角地脚）──
def _arc_bottom(c):
    c.fill("dark")
    c.frame(0, 0, 15, 15, "edge")
    for (x0, y0) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x0, y0, x0 + 1, y0 + 1, "edge")
    c.rect(2, 4, 13, 6, "frameLo")
    c.rect(2, 9, 13, 11, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 2. zone_refiner · 移动加热环反复扫过硅锭（区域熔炼 / 分凝提纯）
# ══════════════════════════════════════════════════════════════════════════
# ── FRONT（唯一操作面，沿用 R1）──
_ZONE_FRONT = """
################
#########......#
##ddaadd#......#
##daaaad#......#
##aaddaa#......#
#########......#
#..............#
#bbbbbbbbbbbbbb#
#bddddooodddddb#
#bwwwwoaowwwwwb#
#bwwwwoaowwwwwb#
#bddddooodddddb#
#bbbbbbbbbbbbbb#
#...bbddddbb...#
#...bbbbbbbb...#
################
"""
_ZONE_FRONT_LEG = {".": "body", "#": "edge", "b": "brass", "d": "dark",
                   "a": AMBER, "o": ORANGE, "w": WHITE}


def _zone_front(c):
    _paint(c, _ZONE_FRONT, _ZONE_FRONT_LEG)
    # 右侧行程/温度表：黄铜表圈 + 炭黑表底 + 琥珀指针
    _gauge5(c, 10, 2, "ne", needle=AMBER, square_corners=((4, 4),))


# ── SIDE（纵向：中央铜母排 + 左右两根陶瓷绝缘子立柱贯穿上下）──
_ZONE_SIDE = """
################
#......Cc......#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#..mm..Cc..mm..#
#......Cc......#
################
"""
_ZONE_SIDE_LEG = {".": "body", "#": "edge", "C": COPPER_HI, "c": COPPER,
                  "m": CERAMIC}


def _zone_side(c):
    _paint(c, _ZONE_SIDE, _ZONE_SIDE_LEG)


# ── TOP（俯视：大型开口铜加热环 + 两条引出排 + 中心 2×2 琥珀热斑；无腔窗）──
_ZONE_TOP = """
################
#..............#
#..............#
#....CCCCCC....#
#...CCC..CCC...#
#..CC......CC..#
#..CC......CC..#
#..C...aa...C..#
#..c...aa...c..#
#..cc......cc..#
#..cc......cc..#
#...ccc..ccc...#
#....cccccc....#
#....cc..cc....#
#....cc..cc....#
################
"""
_ZONE_TOP_LEG = {".": "body", "#": "edge", "C": COPPER_HI, "c": COPPER, "a": AMBER}


def _zone_top(c):
    _paint(c, _ZONE_TOP, _ZONE_TOP_LEG)


# ── BACK（检修散热面：整幅对开双扇暗色检修门 + 中缝 + 双拉手 + 双铰链 + 底部两管口；4 色）──
_ZONE_BACK = """
################
################
##fffff##fffff##
#ddffff##fffff##
#ddffff##fffff##
##ffddf##fddff##
##ffddf##fddff##
##fffff##fffff##
#ddffff##fffff##
#ddffff##fffff##
##fffff##fffff##
################
#.####....####.#
#.#dd#.dd.#dd#.#
#.#dd#.dd.#dd#.#
################
"""
_ZONE_BACK_LEG = {".": "body", "#": "edge", "f": "frameLo", "d": "dark"}


def _zone_back(c):
    _paint(c, _ZONE_BACK, _ZONE_BACK_LEG)


# ── BOTTOM（暗色承重底座：十字承重梁 + 四角垫脚）──
def _zone_bottom(c):
    c.fill("dark")
    c.frame(0, 0, 15, 15, "edge")
    for (x0, y0) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x0, y0, x0 + 1, y0 + 1, "frameLo")
    c.rect(2, 7, 13, 8, "frameLo")
    c.rect(7, 2, 8, 13, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 3. crystal_puller · 籽晶旋转提拉，直拉生长单晶硅棒
# ══════════════════════════════════════════════════════════════════════════
# ── FRONT（唯一操作面，沿用 R1）──
_PULLER_FRONT = """
################
#bbbbbbbb......#
#bddwwddb......#
#bddwwaab......#
#bddwwddb......#
#bddwwddb......#
#bddwwaab......#
#bddwwddb......#
#bddwwddb......#
#bddwwaab......#
#bddwwddb......#
#baaaaaab......#
#boooooob......#
#boooooob......#
#bbbbbbbbbbbbb.#
################
"""
_PULLER_FRONT_LEG = {".": "body", "#": "edge", "b": "brass", "d": "dark",
                     "w": WHITE, "a": AMBER, "o": ORANGE}


def _puller_front(c):
    _paint(c, _PULLER_FRONT, _PULLER_FRONT_LEG)
    # 提拉速度表
    _gauge5(c, 10, 2, "ne", needle=AMBER)
    # 熔液液位管（黄铜框 + 炭黑槽 + 橙色熔液）
    c.simple_win(9, 8, 12, 13, rim="brass", cavity="dark")
    c.rect(10, 11, 11, 12, ORANGE)


# ── SIDE（纵向：左右两根钢导轨 + 中央提拉钢索 + 两道黄铜导向夹）──
_PULLER_SIDE = """
################
#..ff..dd..ff..#
#..ff..dd..ff..#
#..ff.bbbb.ff..#
#..ff.bbbb.ff..#
#..ff..dd..ff..#
#..ff..dd..ff..#
#..ff..dd..ff..#
#..ff..dd..ff..#
#..ff..dd..ff..#
#..ff.bbbb.ff..#
#..ff.bbbb.ff..#
#..ff..dd..ff..#
#..ff..dd..ff..#
#..ff..dd..ff..#
################
"""
_PULLER_SIDE_LEG = {".": "body", "#": "edge", "f": "frameLo", "d": "dark",
                    "b": "brass"}


def _puller_side(c):
    _paint(c, _PULLER_SIDE, _PULLER_SIDE_LEG)


# ── TOP（俯视：大型卷扬滑轮/绞盘轮，钢轮缘 + 十字轮辐 + 黄铜轴毂）──
_PULLER_TOP = """
################
#..............#
#.....ffff.....#
#...ffffffff...#
#..fff.ff.fff..#
#..ff..ff..ff..#
#.ff...ff...ff.#
#.fffffbbfffff.#
#.fffffbbfffff.#
#.ff...ff...ff.#
#..ff..ff..ff..#
#..fff.ff.fff..#
#...ffffffff...#
#.....ffff.....#
#..............#
################
"""
_PULLER_TOP_LEG = {".": "body", "#": "edge", "f": "frame", "b": "brass"}


def _puller_top(c):
    _paint(c, _PULLER_TOP, _PULLER_TOP_LEG)


# ── BACK（检修散热面：单扇暗色大检修门 + 左侧两铰链 + 右侧竖拉手 + 底两管口；4 色）──
_PULLER_BACK = """
################
#.############.#
#.#ffffffffff#.#
#.ddfffffffff#.#
#.ddfffffffff#.#
#.#fffffffddf#.#
#.########dd##.#
#.########dd##.#
#.#fffffffddf#.#
#.ddfffffffff#.#
#.ddfffffffff#.#
#.#ffffffffff#.#
#.############.#
#.#dd#....#dd#.#
#.#dd#....#dd#.#
################
"""
_PULLER_BACK_LEG = {".": "body", "#": "edge", "f": "frameLo", "d": "dark"}


def _puller_back(c):
    _paint(c, _PULLER_BACK, _PULLER_BACK_LEG)


# ── BOTTOM（暗色承重底座：圆形回转底盘 + 中心轴座 + 四角地脚）──
def _puller_bottom(c):
    c.fill("dark")
    c.frame(0, 0, 15, 15, "edge")
    for (x0, y0) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x0, y0, x0 + 1, y0 + 1, "frameLo")
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 3.4 < d <= 5.1 or d <= 2.2:
                c.px(x, y, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 4. wafer_saw · 金刚石圆锯片高速旋转，把晶锭切片/划片成晶圆
# ══════════════════════════════════════════════════════════════════════════
# ── FRONT（唯一操作面，沿用 R1）──
_SAW_FRONT = """
################
#bbbbbbbbb.....#
#b..h.hccb.....#
#b.hh.hccb.....#
#bhhhhhhcb.....#
#bhhbbhh.b.....#
#b.hbbhh.b.....#
#b.hhhhhhb.....#
#bhhhhhhhb.....#
#b.hh.hh.b.....#
#b..h.h..b.....#
#bbbbbbbbb.....#
#..............#
#..............#
#..............#
################
"""
_SAW_FRONT_LEG = {".": "body", "#": "edge", "b": "brass", "h": "frameHi",
                  "d": "dark", "c": CYAN}


def _saw_front(c):
    _paint(c, _SAW_FRONT, _SAW_FRONT_LEG)
    # 转速表
    _gauge5(c, 10, 2, "ne", needle=AMBER)
    # 进给条（黄铜框 + 炭黑槽 + 青色进给量）
    _stamp(c, 10, 8, ["bbbbb", "bccdb", "bccdb", "bbbbb"],
           {"b": "brass", "c": CYAN, "d": "dark"})
    # 黄铜铭牌
    _stamp(c, 10, 13, ["bbbbb", "bbbbb"], {"b": "brass"})


# ── SIDE（纵向：三片贯穿上下的双色散热鳍 + 大片机壳底色）──
_SAW_SIDE = """
################
#..............#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#.hf...hf...hf.#
#..............#
################
"""
_SAW_SIDE_LEG = {".": "body", "#": "edge", "h": "frameHi", "f": "frame"}


def _saw_side(c):
    _paint(c, _SAW_SIDE, _SAW_SIDE_LEG)


# ── TOP（俯视：整片外露大锯齿圆锯片 + 黄铜轴毂；无腔窗、无框）──
_SAW_TOP = """
################
#..............#
#.....hhhh.....#
#...hhhhhhhh...#
#..h..hhhh..h..#
#.hh..hhhh..hh.#
#.hhhhhhhhhhhh.#
#.hhhhhbbhhhhh.#
#.hhhhhbbhhhhh.#
#.hhhhhhhhhhhh.#
#.hh..hhhh..hh.#
#..h..hhhh..h..#
#...hhhhhhhh...#
#.....hhhh.....#
#..............#
################
"""
_SAW_TOP_LEG = {".": "body", "#": "edge", "h": "frameLo", "b": "brass"}


def _saw_top(c):
    _paint(c, _SAW_TOP, _SAW_TOP_LEG)


# ── BACK（检修散热面：整幅四道横百叶 + 底部两个深色管口；4 色低对比）──
_SAW_BACK = """
################
#oooooooooooooo#
#oddddddddddddo#
#oddddddddddddo#
#oooooooooooooo#
#oddddddddddddo#
#oddddddddddddo#
#oooooooooooooo#
#oddddddddddddo#
#oddddddddddddo#
#oooooooooooooo#
#oddddddddddddo#
#oddddddddddddo#
#.dd........dd.#
#.dd........dd.#
################
"""
_SAW_BACK_LEG = {".": "body", "#": "edge", "o": "frameLo", "d": "dark"}


def _saw_back(c):
    _paint(c, _SAW_BACK, _SAW_BACK_LEG)


# ── BOTTOM（暗色承重底座：纵向双滑轨 + 两道横撑的梯式底架）──
def _saw_bottom(c):
    c.fill("dark")
    c.frame(0, 0, 15, 15, "edge")
    c.rect(3, 1, 4, 14, "frameLo")
    c.rect(11, 1, 12, 14, "frameLo")
    c.rect(5, 3, 10, 4, "frameLo")
    c.rect(5, 11, 10, 12, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 5. polisher · 旋转抛光盘配合浆料，把晶圆表面研磨镜面化
# ══════════════════════════════════════════════════════════════════════════
# ── FRONT（唯一操作面，沿用 R1）──
_POLISH_FRONT = """
################
#.......bbbbbbb#
#.......bdddddb#
#.......bdfffdb#
#.......bfwwffb#
#.......bfwwffb#
#.......bfffaab#
#.......bdffaab#
#.......bdddddb#
#.......bdddddb#
#.......bbbbbbb#
#.......bbbbbbb#
#.......bbbbbbb#
#..............#
#..............#
################
"""
_POLISH_FRONT_LEG = {".": "body", "#": "edge", "b": "brass", "d": "dark",
                     "f": "frame", "w": WHITE, "a": AMBER}


def _polish_front(c):
    _paint(c, _POLISH_FRONT, _POLISH_FRONT_LEG)
    # 左侧上下两只压力表
    _gauge5(c, 2, 1, "ne", needle=AMBER)
    _gauge5(c, 2, 7, "se", needle=AMBER)
    # 左下运行指示灯 2×2
    c.rect(3, 13, 4, 14, AMBER)


# ── TOP（俯视：大型圆形电机端盖，外钢壳 + 散热环槽 + 内盖 + 黄铜轴毂）──
def _polish_top(c):
    _border(c)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 5.9:
                if d > 4.6:
                    c.px(x, y, "frame")
                elif d > 2.9:
                    c.px(x, y, "frameLo")
                else:
                    c.px(x, y, "frame")
    c.rect(7, 7, 8, 8, "brass")


# ── SIDE（纵向：奶油色立式浆料筒 + 上下两道黄铜箍 + 2×2 深色桶塞 + 小出浆阀）──
def _polish_side(c):
    _border(c)
    c.rect(5, 1, 10, 14, CREAM)
    c.rect(5, 3, 10, 4, "brass")
    c.rect(5, 11, 10, 12, "brass")
    c.rect(7, 7, 8, 8, "dark")
    c.rect(12, 8, 13, 9, "brass")


# ── BACK（检修散热面：整扇带两道横向百叶的检修门 + 底部双法兰槽；5 色低对比）──
def _polish_back(c):
    _border(c)
    c.rect(1, 1, 14, 11, "frameLo")
    c.rect(2, 2, 13, 10, "frame")
    c.rect(3, 3, 12, 4, "dark")
    c.rect(3, 6, 12, 7, "dark")
    c.rect(6, 9, 9, 10, "dark")
    c.rect(2, 12, 13, 13, "frameLo")
    c.rect(4, 12, 5, 13, "dark")
    c.rect(10, 12, 11, 13, "dark")


# ── BOTTOM（暗色承重底座：四角 3×3 减震垫块 + 中央 4×4 排液方口）──
def _polish_bottom(c):
    c.fill("dark")
    c.frame(0, 0, 15, 15, "edge")
    for (x0, y0) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(x0, y0, x0 + 2, y0 + 2, "frameLo")
    c.rect(6, 6, 9, 9, "frameLo")
    c.rect(7, 7, 8, 8, "edge")


# ══════════════════════════════════════════════════════════════════════════
# 6. clean_station · 超声水槽清除晶圆表面颗粒与残留药液
# ══════════════════════════════════════════════════════════════════════════
# ── FRONT（唯一操作面，沿用 R1）──
_CLEAN_FRONT = """
################
#bbbbbbbbbbbb..#
#bddddddbbddb..#
#bddddddbbWWb..#
#bddddddbbwwb..#
#bWWWWWWbbwwb..#
#bwwwwwwbbwwb..#
#bwhhhhwbbbbb..#
#bwhhhhwb......#
#bwwwWWwb......#
#bwwwWWwb......#
#bwwwwwwb......#
#bbbbbbbb......#
#..............#
#..............#
################
"""
_CLEAN_FRONT_LEG = {".": "body", "#": "edge", "b": "brass", "d": "dark",
                    "w": WATER, "W": WATER_HI, "h": WHITE}


def _clean_front(c):
    _paint(c, _CLEAN_FRONT, _CLEAN_FRONT_LEG)
    # 右下超声功率表（黄铜圈 + 炭黑表底 + 白色指针）
    _gauge5(c, 10, 10, "ne", needle=WHITE, square_corners=((4, 4),))


# ── TOP（俯视：大型圆形滤罐盖，双色同心压圈 + 中心黄铜螺母 + 顶部进液短管）──
_CLEAN_TOP = """
################
#......ff......#
#.....ffff.....#
#...ffffffff...#
#..ffooooooff..#
#..fooffffoof..#
#.ffoffffffoff.#
#.ffoffbbffoff.#
#.ffoffbbffoff.#
#.ffoffffffoff.#
#..fooffffoof..#
#..ffooooooff..#
#...ffffffff...#
#.....ffff.....#
#..............#
################
"""
_CLEAN_TOP_LEG = {".": "body", "#": "edge", "f": "frame", "o": "frameLo",
                  "b": "brass"}


def _clean_top(c):
    _paint(c, _CLEAN_TOP, _CLEAN_TOP_LEG)


# ── SIDE（纵向：左侧双色竖直水管 + 右侧黄铜立管 + 一只小阀体/深色阀头）──
def _clean_side(c):
    _border(c)
    c.rect(3, 1, 3, 14, WATER_HI)
    c.rect(4, 1, 4, 14, WATER)
    c.rect(10, 1, 11, 14, "brass")
    c.rect(9, 6, 12, 7, "brass")
    c.rect(10, 8, 11, 9, "dark")


# ── BACK（检修散热面：整幅大检修盖 + 四角锁扣 + 中央拉手 + 内凹面板 + 底部两法兰管口）──
def _clean_back(c):
    _border(c)
    c.rect(1, 1, 14, 11, "frameLo")
    c.rect(2, 2, 13, 10, "frame")
    c.rect(4, 3, 11, 8, "frameLo")
    c.rect(5, 4, 10, 7, "frame")
    for (x0, y0) in ((2, 2), (12, 2), (2, 9), (12, 9)):
        c.rect(x0, y0, x0 + 1, y0 + 1, "dark")
    c.rect(6, 5, 9, 6, "dark")
    for xs in (2, 10):
        c.rect(xs, 12, xs + 3, 14, "frameLo")
        c.rect(xs + 1, 13, xs + 2, 14, "dark")
    c.rect(7, 13, 8, 14, "dark")


# ── BOTTOM（暗色承重底座：深色托底 + 带三道横向排液槽的暗色格栅板）──
def _clean_bottom(c):
    c.fill("dark")
    c.frame(0, 0, 15, 15, "edge")
    c.rect(2, 2, 13, 13, "frameLo")
    c.rect(4, 5, 11, 6, "dark")
    c.rect(4, 8, 11, 9, "dark")
    c.rect(4, 11, 11, 12, "dark")


# ══════════════════════════════════════════════════════════════════════════
# 导出
# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "arc_furnace": {
        "desc": "石墨电极电弧熔化硅料/金属，为拉晶与合金化提供熔体。",
        "front": _arc_front, "side": _arc_side, "top": _arc_top,
        "back": _arc_back, "bottom": _arc_bottom,
    },
    "zone_refiner": {
        "desc": "移动加热环反复扫过硅锭，利用分凝提纯多晶硅（区域熔炼）。",
        "front": _zone_front, "side": _zone_side, "top": _zone_top,
        "back": _zone_back, "bottom": _zone_bottom,
    },
    "crystal_puller": {
        "desc": "籽晶浸入熔硅后旋转提拉，直拉生长单晶硅棒。",
        "front": _puller_front, "side": _puller_side, "top": _puller_top,
        "back": _puller_back, "bottom": _puller_bottom,
    },
    "wafer_saw": {
        "desc": "金刚石圆锯片高速旋转把晶锭切片/划片成晶圆。",
        "front": _saw_front, "side": _saw_side, "top": _saw_top,
        "back": _saw_back, "bottom": _saw_bottom,
    },
    "polisher": {
        "desc": "旋转抛光盘配合浆料把晶圆表面研磨镜面化。",
        "front": _polish_front, "side": _polish_side, "top": _polish_top,
        "back": _polish_back, "bottom": _polish_bottom,
    },
    "clean_station": {
        "desc": "超声水槽清除晶圆表面颗粒与残留药液。",
        "front": _clean_front, "side": _clean_side, "top": _clean_top,
        "back": _clean_back, "bottom": _clean_bottom,
    },
}

# 模块导入时按库真值派生本组 6 台的机壳 palette，保证 render_face(..., mid=mid) 可直接用
for _mid in MACHINES:
    LIB.set_machine_body(_mid, BODY.BODY_COLORS[_mid][0])
