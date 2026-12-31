# -*- coding: utf-8 -*-
"""中控台终端贴图 R2 · group_c2（气体处理 + 板框压滤 4 台）clean-only 五面区分度重画。

2026-12-30 R2（预览阶段，只放 预览/终端贴图重置-R2-20261230/group_c2/）。
触发：R1 五面都用了「黄铜框 + 深色腔 + 仪表面板」同一套语法，正反难分。
R2 面语言（每台、每面均遵守）：
  front  唯一操作面：主功能观察窗 + 压力表/读数条/指示灯（R1 正面保留）；
  side   服务通道：只做贯穿上下的纵向管件/钢瓶/立柱；无表无窗无按钮，最多 1 个小接头；
  top    屋顶机构：只画一个大尺度俯视机构（歧管/圆形罩/龙门/油缸），无窗无表；
  back   检修散热：整面大百叶 / 双圆排气口 / 大检修门 / 整片散热鳍，灰钢低对比、无表无灯；
  bottom 承重底座：只用机壳暗色 token（frameLo / dark / edge）的大块底座，最暗最简。

接口与 工具/console_designs/ 一致：
    DESIGNS = {mid: {"desc", "front", "side", "top", "back", "bottom"}}
    fn(canvas) 在 console_term_lib.Canvas 16×16 上作画；仅依赖 console_term_lib。
本轮只交付/校验/预览 clean（neutral/steel 不出图、不展示；界面借 palette token 仍可派生）。
"""
import math

from console_term_lib import *  # noqa: F401,F403  (沿用官方画布/语义色)

# 单字符图例 —— 结构/机壳全部使用 palette token（clean 下由机器主体色派生）
_TOK = {
    ".": "body", "e": "edge", "h": "bodyHi", "l": "bodyLo",
    "f": "frame", "F": "frameHi", "g": "frameLo", "s": "seam", "r": "rivet",
    "d": "dark", "k": "screen", "K": "screenHi",
    "b": "brass", "B": "brassHi", "o": "brassLo",
}


def _paint(c, rows, accents=()):
    """把 16×16 字符网格画到 Canvas；数字 1..9 对应当面函数给的字面色。"""
    assert len(rows) == 16, "需要 16 行，得到 %d" % len(rows)
    for y, row in enumerate(rows):
        assert len(row) == 16, "第 %d 行需要 16 列，得到 %d: %r" % (y, len(row), row)
        for x, ch in enumerate(row):
            if ch in _TOK:
                col = _TOK[ch]
            elif ch in "123456789":
                i = int(ch) - 1
                assert i < len(accents), "第 %d 行第 %d 列用了未提供的强调色 %s" % (y, x, ch)
                col = accents[i]
            else:
                raise ValueError("未知图例 %r @ (%d,%d)" % (ch, x, y))
            c.px(x, y, col)


def _swirl(c, cx, cy, r_in, twist, phase, r_out=1.2,
           colors=(GREEN, BLUE, ORANGE), hub="dark",
           bounds=(2, 4, 8, 10), n=3):
    """三色螺旋汇流（gas_mixer 正面混合室）：按极角 + r·twist 分带，中心 hub 色轮毂。

    像素全部由公式确定（非随机）；只在给定矩形内落笔，不越出观察窗。
    """
    x0, y0, x1, y1 = bounds
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            if r > r_in:
                continue
            if r <= r_out:
                c.px(x, y, hub)
            else:
                ang = math.atan2(dy, dx)
                t = ((ang + phase + r * twist) % (2 * math.pi)) / (2 * math.pi)
                c.px(x, y, colors[int(t * n) % n])


# ══════════════════════════════════════════════════════════════════════════
# 1. gas_mixer —— 多路气体按比例汇流混合（主体 clean #b1b2ad）
#    front 保留 R1 混合室视窗+压力表+比例阀手轮+绿灯；
#    其余四面 R2 重画：side 三根纵向彩管 + 1 只比例阀；top 黄铜十字歧管；
#    back 整面横向百叶；bottom 暗钢承重框 + 中央纵梁。
# ══════════════════════════════════════════════════════════════════════════
_MIXER_FRONT = [
    "eeeeeeeeeeeeeeee",
    "eb11d22dbbbbbbbe",
    "eb11d22ddbbdddbe",
    "ebdddddddbbd2dbe",   # 内腔 x2..8, y4..10 由 _swirl 覆写（三路进气口随后接回）
    "ebdddddddbbd2dbe",
    "ebdddddddbbbbbbe",
    "ebdddddddb.....e",
    "ebdddddddb.bbbbe",
    "ebdddddddb.bddbe",
    "e111dddddb.bddbe",
    "e111dddddb.bbbbe",
    "ebbbbbbbbb.....e",
    "e...........11.e",
    "e...........11.e",
    "e..............e",
    "eeeeeeeeeeeeeeee",
]

_MIXER_SIDE = [
    "eeeeeeeeeeeeeeee",
    "e..bb..bb..bb..e",
    "e..11..22..33..e",
    "e..11..22..33..e",
    "e..bb..bb..bb..e",
    "e..bb..bb..bb..e",
    "e..bb.bbbb.bb..e",
    "e..bb.bbbb.bb..e",
    "e..bb.bbbb.bb..e",
    "e..bb.bbbb.bb..e",
    "e..bb..bb..bb..e",
    "e..bb..bb..bb..e",
    "e..bb..bb..bb..e",
    "e..bb..bb..bb..e",
    "e..bb..bb..bb..e",
    "eeeeeeeeeeeeeeee",
]

_MIXER_TOP = [
    "eeeeeeeeeeeeeeee",
    "e......bb......e",
    "e......bb......e",
    "e......dd......e",
    "e......dd......e",
    "e....bbbbbb....e",
    "e....bbbbbb....e",
    "ebddbbb11bbddbbe",
    "ebddbbb11bbddbbe",
    "ebddbbb11bbddbbe",
    "e....bbbbbb....e",
    "e......dd......e",
    "e......dd......e",
    "e......bb......e",
    "e......bb......e",
    "eeeeeeeeeeeeeeee",
]

_MIXER_BACK = [
    "eeeeeeeeeeeeeeee",
    "e..............e",
    "egggggggggggggge",
    "egddddddddddddge",
    "egffffffffffffge",
    "egffffffffffffge",
    "egddddddddddddge",
    "egffffffffffffge",
    "egffffffffffffge",
    "egddddddddddddge",
    "egffffffffffffge",
    "egffffffffffffge",
    "egddddddddddddge",
    "egggggggggggggge",
    "e..............e",
    "eeeeeeeeeeeeeeee",
]

_MIXER_BOTTOM = [
    "eeeeeeeeeeeeeeee",
    "edddddddddddddde",
    "edddddddddddddde",
    "edddddddddddddde",
    "edddgggddgggddde",
    "edddgggddgggddde",
    "edddgggddgggddde",
    "edddgggddgggddde",
    "edddgggddgggddde",
    "edddgggddgggddde",
    "edddgggddgggddde",
    "edddgggddgggddde",
    "edddddddddddddde",
    "edddddddddddddde",
    "edddddddddddddde",
    "eeeeeeeeeeeeeeee",
]


def _gas_mixer_front(c):
    _paint(c, _MIXER_FRONT, (GREEN, BLUE, ORANGE))
    _swirl(c, cx=5.0, cy=7.5, r_in=4.6, twist=0.55, phase=0.52,
           r_out=1.2, colors=(GREEN, BLUE, ORANGE), hub="dark",
           bounds=(2, 4, 8, 10))
    c.rect(2, 1, 3, 4, GREEN)      # 上路：绿
    c.rect(5, 1, 6, 4, BLUE)       # 上路：蓝
    c.rect(1, 9, 3, 10, ORANGE)    # 左路：橙


def _gas_mixer_side(c):
    # 三根 2px 黄铜纵管贯穿上下（顶部 2×2 绿/蓝/橙色标）；中管仅 1 只 4×4 黄铜比例阀
    _paint(c, _MIXER_SIDE, (GREEN, BLUE, ORANGE))


def _gas_mixer_top(c):
    # 大尺度俯视黄铜十字歧管（6×6 毂 + 上下 2px 立臂 + 左右 3px 横臂 + 深色法兰）
    _paint(c, _MIXER_TOP, (GREEN,))


def _gas_mixer_back(c):
    # 整面横向百叶（14×12 面板 = 65.6%），只用 body/edge/frameLo/frame/dark
    _paint(c, _MIXER_BACK, ())


def _gas_mixer_bottom(c):
    # 暗钢承重框：3px 深色外框 + 中央纵梁 + 两块 frameLo 凹板
    _paint(c, _MIXER_BOTTOM, ())


# ══════════════════════════════════════════════════════════════════════════
# 2. atmosphere_collector —— 风机抽吸大气 + 膜分离富集
#    front 保留 R1 进气涡轮窗+四色组分条+出口管；
#    R2：side 纵向膜分离立柱 + 蓝色竖管（1 只小接头）；top 圆形进气罩（纯俯视大机构）；
#    back 双圆排气口检修板；bottom 暗色带槽承重底板。
# ══════════════════════════════════════════════════════════════════════════
_ATMO_FRONT = [
    "eeeeeeeeeeeeeeee",
    "ebbbbbbbbbbdddde",
    "eb11dbbdddb2222e",
    "eb11dbbdddb2222e",
    "ebbbbbbdddbdddde",
    "ebbbbbbbbbb111de",
    "ebdddbbbbbb111de",
    "ebddbbddddbdddde",
    "ebddbbdd11b33dde",
    "ebddbbdd11b33dde",
    "ebbbbbbbbbbdddde",
    "e...bbb....bbdde",
    "e...bbb....bbdde",
    "e...b11....dddde",
    "e...b11........e",
    "eeeeeeeeeeeeeeee",
]

_ATMO_SIDE = [
    "eeeeeeeeeeeeeeee",
    "e..bbbbbb......e",
    "e..bbbbbb......e",
    "e..433333......e",
    "e..433333......e",
    "e..433333......e",
    "e..bbbbbb......e",
    "e..bbbbbb......e",
    "e..433333......e",
    "e..433333......e",
    "e..433333......e",
    "e..433333......e",
    "e..433333......e",
    "e..bbbbbb......e",
    "e..bbbbbb......e",
    "eeeeeeeeeeeeeeee",
]

_ATMO_BOTTOM = [
    "eeeeeeeeeeeeeeee",
    "eggddddddddddgge",
    "eggddddddddddgge",
    "eggddddddddddgge",
    "eggddddggddddgge",
    "eggddggggggddgge",
    "eggddgddddgddgge",
    "eggdggddddggdgge",
    "eggdggddddggdgge",
    "eggddgddddgddgge",
    "eggddggggggddgge",
    "eggddddggddddgge",
    "eggddddddddddgge",
    "eggddddddddddgge",
    "eggddddddddddgge",
    "eeeeeeeeeeeeeeee",
]


def _atmo_front(c):
    _paint(c, _ATMO_FRONT, (CYAN, BLUE, VIOLET))


def _atmo_side(c):
    # 单一纵向膜分离立柱（x3..8，6px 宽全高）：黄铜上下封头 + 中部箍带 + 两级钢色柱身
    _paint(c, _ATMO_SIDE, (CYAN, BLUE, STEEL_M, STEEL_HI))


def _atmo_top(c):
    # 大尺度俯视圆形进气罩：黄铜外环（r≤5.4）+ 深色罩腔（r≤4.2）+ 圆内三道 2px 横百叶 + 四角钢垫
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")
    for y in range(16):
        for x in range(16):
            r = math.hypot(x - 7.5, y - 7.5)
            if r <= 5.4:
                c.px(x, y, "brass" if r > 4.2 else "dark")
    for y in (4, 5, 7, 8, 10, 11):
        for x in range(16):
            if c.get(x, y) == "dark" and math.hypot(x - 7.5, y - 7.5) <= 4.2:
                c.px(x, y, "brass")
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, "frameLo")


def _atmo_back(c):
    # 大检修板（14×12 = 65.6%）+ 两个 6×6 圆形排气口（钢圈 frame + 深孔 dark）
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")
    c.rect(1, 2, 14, 13, "frameLo")
    for (cx, cy) in ((4.5, 7.5), (11.5, 7.5)):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                if d <= 3.0:
                    c.px(x, y, "frame" if d > 1.9 else "dark")


def _atmo_bottom(c):
    # 暗色承重底座（R2 返修去重）：dark 底面 + 两条 2px 纵向底梁（x1..2 / x13..14 全高）
    # + 中央 8×8 圆形风机承重圈（frameLo 圆环，外径 3.6 / 内孔 2.2）
    _paint(c, _ATMO_BOTTOM, ())


# ══════════════════════════════════════════════════════════════════════════
# 3. bottling_station —— 气体/液体定量灌装进高压钢瓶（主体 clean #b5a194）
#    front 保留 R1 灌装头窗+压力表+就绪灯；
#    R2：side 两只 3px 细钢瓶纵向贯穿（青/紫环带）；top 大灌装横梁+中央滑座；
#    back 大检修门（铰链/锁扣/管口，灰钢无灯）；bottom 暗色 H 形承重梁。
# ══════════════════════════════════════════════════════════════════════════
_BOTTLE_FRONT = [
    "eeeeeeeeeeeeeeee",
    "ebbbbbbbbb.....e",
    "ebdbbbbddb.bbb.e",
    "ebdbbbbddbbd2dbe",
    "ebddbbdddbbd2dbe",
    "ebdd11dddbbdddbe",
    "ebdd11dddb.bbb.e",
    "ebddbbdddb.....e",
    "ebd3333ddb.....e",
    "ebd1111ddb.bbbbe",
    "ebd1111ddb.b22be",
    "ebd3333ddb.b22be",
    "ebd3333ddb.bbbbe",
    "ebbbbbbbbb.....e",
    "ebbbbbbbbb.....e",
    "eeeeeeeeeeeeeeee",
]

_BOTTLE_SIDE = [
    "eeeeeeeeeeeeeeee",
    "e..bbb....bbb..e",
    "e..bbb....bbb..e",
    "e..333....333..e",
    "e..333....333..e",
    "e..333....333..e",
    "e..111....222..e",
    "e..111....222..e",
    "e..333....333..e",
    "e..333....333..e",
    "e..333....333..e",
    "e..333....333..e",
    "e..333....333..e",
    "e..bbb....bbb..e",
    "e..bbb....bbb..e",
    "eeeeeeeeeeeeeeee",
]

_BOTTLE_TOP = [
    "eeeeeeeeeeeeeeee",
    "e..............e",
    "e..............e",
    "e..............e",
    "e..............e",
    "e....ddbbbb....e",
    "ebbbbddbbbbbbbbe",
    "ebbbbbb11bbbbbbe",
    "ebbbbbb11bbbbbbe",
    "ebbbbbbbbddbbbbe",
    "e....bbbbdd....e",
    "e..............e",
    "e..............e",
    "e..............e",
    "e..............e",
    "eeeeeeeeeeeeeeee",
]

_BOTTLE_BACK = [
    "eeeeeeeeeeeeeeee",
    "e.gggggggggggg.e",
    "e.gffffffffffg.e",
    "eddffffffffffg.e",
    "eddffffffffffg.e",
    "eddffffffffffg.e",
    "e.gffffffffffg.e",
    "e.gfffffffffggge",
    "e.gfffffffffgdde",
    "e.gfffffffffgdde",
    "eddfffffffffggge",
    "eddffddffddffg.e",
    "eddffddffddffg.e",
    "e.gffffffffffg.e",
    "e.gggggggggggg.e",
    "eeeeeeeeeeeeeeee",
]

_BOTTLE_BOTTOM = [
    "eeeeeeeeeeeeeeee",
    "edddddddddddddde",
    "edddddddddddddde",
    "edddddddddddddde",
    "egddggggggggddge",
    "egddggggggggddge",
    "edddddggggddddde",
    "edddddggggddddde",
    "edddddggggddddde",
    "edddddggggddddde",
    "egddggggggggddge",
    "egddggggggggddge",
    "edddddddddddddde",
    "edddddddddddddde",
    "edddddddddddddde",
    "eeeeeeeeeeeeeeee",
]


def _bottle_front(c):
    _paint(c, _BOTTLE_FRONT, (CYAN, GREEN, STEEL_M))


def _bottle_side(c):
    # 两只 3px 细钢瓶纵向贯穿上下：黄铜瓶帽/底托 + 青色/紫色环带（无阀无表）
    _paint(c, _BOTTLE_SIDE, (CYAN, VIOLET, STEEL_M))


def _bottle_top(c):
    # 大尺度俯视灌装龙门：4px 黄铜横梁 + 6×8 中央滑座（深色 2×2 角块）+ 2×2 青色灌装口
    _paint(c, _BOTTLE_TOP, (CYAN,))


def _bottle_back(c):
    # 灰钢大检修门（12×14）：左侧 2 只深色铰链、右侧 g 锁扣板 + 2×2 深色锁芯、下方 2 个 2×2 管口
    _paint(c, _BOTTLE_BACK, ())


def _bottle_bottom(c):
    # 暗色 H 形承重梁：两条 frameLo 横梁（带 4 块深色锚块）+ 4px 中央纵梁
    _paint(c, _BOTTLE_BOTTOM, ())


# ══════════════════════════════════════════════════════════════════════════
# 4. filter_press —— 板框压滤机压紧滤板固液分离（主体 clean #bbbeb7）
#    front 保留 R1 滤板组窗+压力表+蓝液位视镜+滤液管；
#    R2：side 两根纵向管（粗钢进料管 + 2px 蓝滤液管，仅 1 只黄铜活接）；
#    top 大液压油缸俯视；back 整片竖向散热鳍 + 下部油箱；bottom 暗色接液托盘（方框+排液口）。
# ══════════════════════════════════════════════════════════════════════════
_PRESS_FRONT = [
    "eeeeeeeeeeeeeeee",
    "ebbbbbbbbbb....e",
    "eb33333333b.bb.e",
    "eb33133133bb1dbe",
    "eb33133133bb1dbe",
    "eb33133133bbddbe",
    "eb33133133b.bb.e",
    "eb33133133b....e",
    "eb33133133bbbbbe",
    "ebddddddddbbddbe",
    "eb22222222bb22be",
    "ebbbbbbbbbbb22be",
    "e..........bbbbe",
    "e2222bb2222....e",
    "e2222bb2222....e",
    "eeeeeeeeeeeeeeee",
]

_PRESS_SIDE = [
    "eeeeeeeeeeeeeeee",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344...bbbb.e",
    "e..3344...bbbb.e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "e..3344....22..e",
    "eeeeeeeeeeeeeeee",
]

_PRESS_TOP = [
    "eeeeeeeeeeeeeeee",
    "e...bb.bb......e",
    "e...bb.bb......e",
    "ebb.bb.bb.bb...e",
    "ebb4444444bb...e",
    "ebb4444444bb...e",
    "ebb3333333bb...e",
    "ebb3333333bb333e",
    "ebb3333333bb333e",
    "ebb3333333bb333e",
    "ebb3333333bb...e",
    "ebb3333333bb...e",
    "ebb.......bb...e",
    "e..............e",
    "e..............e",
    "eeeeeeeeeeeeeeee",
]

_PRESS_BACK = [
    "eeeeeeeeeeeeeeee",
    "egggggggggggggge",
    "egddddddddddddge",
    "egdffdffdffdffge",
    "egdffdffdffdffge",
    "egdffdffdffdffge",
    "egdffdffdffdffge",
    "egdffdffdffdffge",
    "egdffdffdffdffge",
    "egdffdffdffdffge",
    "egggggggggggggge",
    "egggggggggggggge",
    "effffffddffffffe",
    "effffffddffffffe",
    "egggggggggggggge",
    "eeeeeeeeeeeeeeee",
]

_PRESS_BOTTOM = [
    "eeeeeeeeeeeeeeee",
    "edddddddddddddde",
    "edggggggggggggde",
    "edggggggggggggde",
    "edggddddddddggde",
    "edggddddddddggde",
    "edggddddddddggde",
    "edggdddggdddggde",
    "edggdddggdddggde",
    "edggddddddddggde",
    "edggddddddddggde",
    "edggddddddddggde",
    "edggggggggggggde",
    "edggggggggggggde",
    "edddddddddddddde",
    "eeeeeeeeeeeeeeee",
]


def _press_front(c):
    _paint(c, _PRESS_FRONT, (ORANGE, BLUE, STEEL_M))


def _press_side(c):
    # 纵向服务管：4px 钢质进料管（2px 中钢色 + 2px 暗钢边）+ 2px 蓝色滤液管（1 只 4×2 黄铜活接）
    _paint(c, _PRESS_SIDE, (ORANGE, BLUE, STEEL_M, STEEL_LO))


def _press_top(c):
    # 大尺度俯视液压油缸：两片黄铜端盖 + 7px 钢筒（2px 高光带）+ 2 根黄铜油管 + 3px 活塞杆
    _paint(c, _PRESS_TOP, (ORANGE, BLUE, STEEL_M, STEEL_HI))


def _press_back(c):
    # 整片竖向散热鳍（上部 10 行）+ 下部平油箱（2×2 深色放油塞），灰钢低对比
    _paint(c, _PRESS_BACK, ())


def _press_bottom(c):
    # 暗色接液托盘：深色底 + 2px frameLo 方框盘沿 + 中央 2×2 排液口
    _paint(c, _PRESS_BOTTOM, ())


DESIGNS = {
    "gas_mixer": {
        "desc": "气体混配器：绿/蓝/橙三路气体经比例阀与流量计列按比例汇流，在混合室涡流混合成工艺混合气。",
        "front": _gas_mixer_front,
        "side": _gas_mixer_side,
        "top": _gas_mixer_top,
        "back": _gas_mixer_back,
        "bottom": _gas_mixer_bottom,
    },
    "atmosphere_collector": {
        "desc": "大气收集机：进气涡轮抽吸大气，经膜分离滤罐富集目标气体（O₂/N₂/Ar/CO₂ 组分条读数）。",
        "front": _atmo_front,
        "side": _atmo_side,
        "top": _atmo_top,
        "back": _atmo_back,
        "bottom": _atmo_bottom,
    },
    "bottling_station": {
        "desc": "灌装台：灌装头把气体/液体定量充入高压钢瓶，压力表与瓶位绿灯监控定量灌装。",
        "front": _bottle_front,
        "side": _bottle_side,
        "top": _bottle_top,
        "back": _bottle_back,
        "bottom": _bottle_bottom,
    },
    "filter_press": {
        "desc": "板框压滤机：液压油缸压紧滤板组，矿浆经进料阀进入滤室，滤液与橙色滤饼固液分离。",
        "front": _press_front,
        "side": _press_side,
        "top": _press_top,
        "back": _press_back,
        "bottom": _press_bottom,
    },
}
