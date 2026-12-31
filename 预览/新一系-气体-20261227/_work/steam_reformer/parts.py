# -*- coding: utf-8 -*-
"""蒸汽重整炉（steam_reformer）专属签名件（4 件，件件说得出功能）：
  fb  炉膛上格·转化管段   —— 耐火钢框炉门格上半：内凹 4px 炉膛 + 两根立式转化炉管
  fh  炉膛下格·燃烧室     —— 炉门格下半：转化管下段 + 底部烧嘴暗焰 + 炉篦余烬
  hd  转化气集气联箱       —— 炉顶前沿卧式集气鼓：下鼓 + 上鼓 + 两鞍座 + 顶出气颈
  fl  烟道烟囱             —— 余热段短烟囱：基座 + 方烟道 + 冠环（顶口暗腔余温）+ 西侧烟道接口
主色机壳由通用 bf（橄榄灰）/ dg（石墨折板顶）承担；专属件用钢灰(k/l/h/d/m) + 石墨/炉膛暗(x/u)，
热橙(1) 仅出现在下格炉膛的底部暗焰与烟囱口（占专属件像素 < 5%），无黄铜/铜装饰。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402

PAL = kit.PAL


def _tm():
    tm = dict(kit.ramp_tm("steel"))
    g = kit.ramp_tm("graphite")
    d = kit.ramp_tm("dark")
    tm.update({
        "x": d["e"],    # #2b3138 炉膛深暗
        "y": g["d"],    # #545f6c 石墨暗
        "z": g["m"],    # #687382 石墨中
        "u": g["l"],    # #798695 炉管 / 石墨亮
        "1": kit.ACC["1"],  # #b24a26 暗焰
    })
    return tm


TM = _tm()


def _art(rows):
    assert len(rows) == 16, len(rows)
    for i, r in enumerate(rows):
        assert len(r) == 16, (i, len(r), r)
    return kit._hx([list(r) for r in rows], TM)


# 两格炉门共用的 5 盒几何（无朝向；正面朝南 +z）：
#   背板 (1,1,10)-(15,15,12)（前脸 z=12 → 内凹 4px）
#   下槛 (0,0,12)-(16,2,16)；上楣 (0,14,12)-(16,16,16)
#   左右框 (0,2,12)-(2,14,16) / (14,2,12)-(16,14,16)
#   2×2 拼成 32×32 四格炉膛视窗（中梃 4px、腰梁 4px）
_FIREBOX_BOXES = [(1, 1, 10, 15, 15, 12), (0, 0, 12, 16, 2, 16), (0, 14, 12, 16, 16, 16),
                  (0, 2, 12, 2, 14, 16), (14, 2, 12, 16, 14, 16)]

# ═══════════════════════════════════════════════════════════════════════════
# fb · 炉膛上格·转化管段（radiant tube bay）
# ═══════════════════════════════════════════════════════════════════════════
_FB_SOUTH = [
    "llllllllllllllll",
    "kkkkkkkkkkkkkkkk",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "kkkkkkkkkkkkkkkk",
    "llllllllllllllll",
]
_FB_NORTH = [
    "dddddddddddddddd",
    "dmmmmmmmmmmmmmmd",
    "dmmmmmmmmmmmmmmd",
    "dmmkkkkkkkkkkmmd",
    "dmmkkkkkkkkkkmmd",
    "dmmkkllllllkkmmd",
    "dmmkkllllllkkmmd",
    "dmmkkllllllkkmmd",
    "dmmkkllllllkkmmd",
    "dmmkkllllllkkmmd",
    "dmmkkllllllkkmmd",
    "dmmkkkkkkkkkkmmd",
    "dmmkkkkkkkkkkmmd",
    "dmmmmmmmmmmmmmmd",
    "dmmmmmmmmmmmmmmd",
    "dddddddddddddddd",
]
_FB_EAST = [
    "dddddddddddddddd",
    "dddddddddddddddd",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "xxxxkkkkdddxxxxx",
    "xxxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "dddddddddddddddd",
    "dddddddddddddddd",
]
_FB_WEST = [
    "dddddddddddddddd",
    "dddddddddddddddd",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxmmmmyyyyxxyy",
    "xxxxmmmmyyyyxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "dddddddddddddddd",
    "dddddddddddddddd",
]
_FB_UP = [
    "llllllllllllllll",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
    "kkxxxxxkkxxxxxkk",
    "kkxxxxxkkxxxxxkk",
    "kkxxxxxkkxxxxxkk",
]
_FB_DOWN = [
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
    "kkxxyyxxxxyyxxkk",
    "kkxxyyxxxxyyxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
    "kkxxyyxxxxyyxxkk",
    "kkxxyyxxxxyyxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
]


def _fb_tex(_fin=None):
    return {
        "south": _art(_FB_SOUTH),
        "north": _art(_FB_NORTH),
        "east": _art(_FB_EAST),
        "west": _art(_FB_WEST),
        "up": _art(_FB_UP),
        "down": _art(_FB_DOWN),
    }


# ═══════════════════════════════════════════════════════════════════════════
# fh · 炉膛下格·燃烧室（burner / hearth bay）
# ═══════════════════════════════════════════════════════════════════════════
_FH_SOUTH = [
    "llllllllllllllll",
    "kkkkkkkkkkkkkkkk",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuuxxuuuxxkl",
    "lkxxuuu11uuuxxkl",
    "lkx1uuu11uuu1xkl",
    "lk111111111111kl",
    "kkkkkkkkkkkkkkkk",
    "llllllllllllllll",
]
_FH_NORTH = [
    "dddddddddddddddd",
    "dkkkkkkkkkkkkkkd",
    "dmkkkkkkkkkkkkmd",
    "dmkkkkkkkkkkkkmd",
    "dmkkkkkkkkkkkkmd",
    "dmkkmmmmmmmmkkmd",
    "dmkkmmmmmmmmkkmd",
    "dmkkkkllllkkkkmd",
    "dmkkkkllllkkkkmd",
    "dmkkmmmmmmmmkkmd",
    "dmkkmmmmmmmmkkmd",
    "dmkkkkkkkkkkkkmd",
    "dmkkkkkkkkkkkkmd",
    "dmkkkkkkkkkkkkmd",
    "dkkkkkkkkkkkkkkd",
    "dddddddddddddddd",
]
_FH_EAST = [
    "dddddddddddddddd",
    "dddddddddddddddd",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "xxxxyyyydddxxxxx",
    "xxxxyyyydddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "yyxxkkkkdddxxxxx",
    "dddddddddddddddd",
    "dddddddddddddddd",
]
_FH_WEST = [
    "dddddddddddddddd",
    "dddddddddddddddd",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxmmmmddddxxyy",
    "xxxxmmmmddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "xxxxkkkkddddxxyy",
    "dddddddddddddddd",
    "dddddddddddddddd",
]
_FH_UP = [
    "llllllllllllllll",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
    "kkxxxxxxxxxxxxkk",
    "kkx1111xx1111xkk",
    "kkx1111xx1111xkk",
]
_FH_DOWN = [
    "kkxxxxxxxxxxxxkk",
    "kkyyyyyyyyyyyykk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkyyyyyyyyyyyykk",
    "kkyyyyyyyyyyyykk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxyyxxxxyyxxkk",
    "kkxxyyxxxxyyxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
    "kkxxxxxxxxxxxxkk",
]


def _fh_tex(_fin=None):
    return {
        "south": _art(_FH_SOUTH),
        "north": _art(_FH_NORTH),
        "east": _art(_FH_EAST),
        "west": _art(_FH_WEST),
        "up": _art(_FH_UP),
        "down": _art(_FH_DOWN),
    }


# ═══════════════════════════════════════════════════════════════════════════
# hd · 转化气集气联箱（无朝向；正面朝南 +z）
#   盒：下鼓(1,1,4)-(15,7,12) + 上鼓(1,7,5)-(15,12,11) + 两鞍座(3..6 / 10..13, y0..2, z3..13)
#       + 顶出气颈(5,12,6)-(11,16,10)
#   左右各留 1px 不贴格边（端盖面不被邻格剔除）；放炉顶前沿，鞍座坐在炉膛上楣上
#   正面投影：出气颈 rows 0..3 cols 5..10；上鼓 rows 4..8；下鼓 rows 9..13；鞍座 rows 14..15
# ═══════════════════════════════════════════════════════════════════════════
_HD_SOUTH = [
    "yyyyyhhhhhhyyyyy",
    "yyyyyllllllyyyyy",
    "yyyyykkkkkkyyyyy",
    "yyyyyddddddyyyyy",
    "yhhhhhhhhhhhhhhy",
    "ylllllllllllllly",
    "ykkkkkkkkkkkkkky",
    "ykkkkkkkkkkkkkky",
    "yddddddddddddddy",
    "ylllllllllllllly",
    "ykkkkkkkkkkkkkky",
    "ykkkkkkkkkkkkkky",
    "ykkkkkkkkkkkkkky",
    "yddddddddddddddy",
    "yyykkkyyyykkkyyy",
    "yyyddd" + "yyyy" + "ddd" + "yyy",
]
_HD_NORTH = [
    "yyyyykkkkkkyyyyy",
    "yyyyydkkkklyyyyy",
    "yyyyydkkkklyyyyy",
    "yyyyydkkkklyyyyy",
    "yddddddddddddddy",
    "ykddddddddddddky",
    "ykdkllllllllkdky",
    "ykdkllllllllkdky",
    "ykddddddddddddky",
    "ykkkkkkkkkkkkkky",
    "ykdkllllllllkdky",
    "ykdkllllllllkdky",
    "ykdkllllllllkdky",
    "ykdkllllllllkdky",
    "ykddddddddddddky",
    "yyykkkyyyykkkyyy",
]
_HD_EAST = [
    "yyyyyykkkkyyyyyy",
    "yyyyyykkkkyyyyyy",
    "yyyyyykkkkyyyyyy",
    "yyyyyykkkkyyyyyy",
    "yyyyydkkkkdyyyyy",
    "yyyyydkkkkdyyyyy",
    "yyyyydkllkdyyyyy",
    "yyyyydkllkdyyyyy",
    "yyyyyddddddyyyyy",
    "yyyyddddddddyyyy",
    "yyyydkkkkkkdyyyy",
    "yyyydkkllkkdyyyy",
    "yyyydkkllkkdyyyy",
    "yyyydkkkkkkdyyyy",
    "yyykddddddddkyyy",
    "yyykkkkkkkkkkyyy",
]
_HD_WEST = [
    "yyyyyykkkkyyyyyy",
    "yyyyyykkkkyyyyyy",
    "yyyyyykkkkyyyyyy",
    "yyyyyykkkkyyyyyy",
    "yyyyykkkkkkyyyyy",
    "yyyyykllllkyyyyy",
    "yyyyykllllkyyyyy",
    "yyyyykkkkkkyyyyy",
    "yyyyykkkkkkyyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyykddddddkyyyy",
    "yyyykdkkkkdkyyyy",
    "yyyykdkkkkdkyyyy",
    "yyyykddddddkyyyy",
    "yyykllllllllkyyy",
    "yyykddddddddkyyy",
]
_HD_UP = [
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "ykkkkkkkkkkkkkky",
    "yhhhhkkkkkkhhhhy",
    "yhhhhkllllkhhhhy",
    "yhhhhkllllkhhhhy",
    "yllllkkkkkklllly",
    "ykkkkkkkkkkkkkky",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
]
_HD_DOWN = [
    "dddddddddddddddd",
    "dyyyyyyyyyyyyyyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dykkkkkkkkkkkkyd",
    "dyyyyyyyyyyyyyyd",
    "dddddddddddddddd",
]


def _hd_tex(_fin=None):
    return {
        "south": _art(_HD_SOUTH),
        "north": _art(_HD_NORTH),
        "east": _art(_HD_EAST),
        "west": _art(_HD_WEST),
        "up": _art(_HD_UP),
        "down": _art(_HD_DOWN),
    }


# ═══════════════════════════════════════════════════════════════════════════
# fl · 烟道烟囱（无朝向；正面朝南 +z，西侧烟道接口）
#   盒：基座(0,0,0)-(16,4,16) + 方烟道(4,4,4)-(12,12,12) + 冠环(2,12,2)-(14,16,14)
#       + 西侧烟道接口(0,4,4)-(4,9,12)
#   投影：冠环 cols 2..13 rows 0..3；方烟道 cols 4..11 rows 4..11；基座 rows 12..15
# ═══════════════════════════════════════════════════════════════════════════
_FL_UP = [
    "dddddddddddddddd",
    "dkkkkkkkkkkkkkkd",
    "dklllllllllllldk",
    "dklllllllllllldk",
    "dkllxxxxxxxxlldk",
    "dkllxxxxxxxxlldk",
    "dkllxx1111xxlldk",
    "dkllxx1111xxlldk",
    "dkllxx1111xxlldk",
    "dkllxx1111xxlldk",
    "dkllxxxxxxxxlldk",
    "dkllxxxxxxxxlldk",
    "dklllllllllllldk",
    "dklllllllllllldk",
    "dkkkkkkkkkkkkkkd",
    "dddddddddddddddd",
]
_FL_SOUTH = [
    "yyhhhhhhhhhhhh" + "yy",
    "yylkkkkkkkkkklyy",
    "yylkkkkkkkkkklyy",
    "yyddddddddddddyy",
    "yyyyddddddddyyyy",
    "yyyylkkkkkkdyyyy",
    "yyyylkkkkkkdyyyy",
    "yyyylkkkkkkdyyyy",
    "yyyyldddddddyyyy",
    "yyyylkkkkkkdyyyy",
    "yyyylkkkkkkdyyyy",
    "yyyyddddddddyyyy",
    "dddddddddddddddd",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "dddddddddddddddd",
]
_FL_EAST = [
    "yyhhhhhhhhhhhh" + "yy",
    "yykkkkkkkkkkkkyy",
    "yykkkkkkkkkkkkyy",
    "yyddddddddddddyy",
    "yyyyddddddddyyyy",
    "yyyykkllllkkyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyykkllllkkyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyykkllllkkyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyyddddddddyyyy",
    "dddddddddddddddd",
    "kkkkkllllllkkkkk",
    "kkkkkllllllkkkkk",
    "dddddddddddddddd",
]
_FL_NORTH = [
    "yykkkkkkkkkkkkyy",
    "yykddddddddddkyy",
    "yykddddddddddkyy",
    "yykkkkkkkkkkkkyy",
    "yyyyddddddddyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyyllllllllyyyy",
    "yyyyllllllllyyyy",
    "yyyykkkkkkkkyyyy",
    "yyyyddddddddyyyy",
    "kkkkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkkkk",
    "kkkkddddddddkkkk",
    "dddddddddddddddd",
]
_FL_WEST = [
    "yyhkkkkkkkkkkhyy",
    "yyhkkkkkkkkkkhyy",
    "yyhkkkkkkkkkkhyy",
    "yyddddddddddddyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyhkkkkkkhyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
    "yyyyyyyyyyyyyyyy",
]
_FL_DOWN = [
    "dddddddddddddddd",
    "dddddddddddddddd",
    "ddkkkkkkkkkkkkdd",
    "ddkkkkkkkkkkkkdd",
    "ddkkllllllllkkdd",
    "ddkkllllllllkkdd",
    "ddkkllllllllkkdd",
    "ddkkllllllllkkdd",
    "ddkkllllllllkkdd",
    "ddkkllllllllkkdd",
    "ddkkllllllllkkdd",
    "ddkkllllllllkkdd",
    "ddkkkkkkkkkkkkdd",
    "ddkkkkkkkkkkkkdd",
    "dddddddddddddddd",
    "dddddddddddddddd",
]


def _fl_tex(_fin=None):
    return {
        "south": _art(_FL_SOUTH),
        "north": _art(_FL_NORTH),
        "east": _art(_FL_EAST),
        "west": _art(_FL_WEST),
        "up": _art(_FL_UP),
        "down": _art(_FL_DOWN),
    }


SPECIAL = [
    dict(pid="rf_tube_bay", token="fb", zh="炉膛上格·转化管段", en="Reformer Radiant Tube Bay",
         facing="4", conn={}, border_pal="steel",
         boxes=_FIREBOX_BOXES,
         desc="炉膛视窗上格：2px 钢框 + 内凹 4px 炉膛 + 两根立式转化炉管；2×2 中占上排两格。",
         tex=_fb_tex),
    dict(pid="rf_hearth_bay", token="fh", zh="炉膛下格·燃烧室", en="Reformer Burner Hearth Bay",
         facing="4", conn={}, border_pal="steel",
         boxes=_FIREBOX_BOXES,
         desc="炉膛视窗下格：转化管下段 + 底部烧嘴暗焰 + 炉篦余烬；2×2 中占下排两格，上表面为炉底余烬床。",
         tex=_fh_tex),
    dict(pid="rf_header", token="hd", zh="转化气集气联箱", en="Reformate Collector Header",
         facing="4", conn={}, border_pal="steel",
         boxes=[
             (1, 1, 4, 15, 7, 12),
             (1, 7, 5, 15, 12, 11),
             (5, 12, 6, 11, 16, 10),
             (3, 0, 3, 6, 1, 13),
             (3, 1, 3, 6, 2, 4),
             (3, 1, 12, 6, 2, 13),
             (10, 0, 3, 13, 1, 13),
             (10, 1, 3, 13, 2, 4),
             (10, 1, 12, 13, 2, 13),
         ],
         desc="炉顶前沿卧式集气鼓：下鼓 + 上鼓 + 两鞍座 + 顶出气颈，汇集转化管出口合成气。",
         tex=_hd_tex),
    dict(pid="rf_flue", token="fl", zh="烟道烟囱", en="Flue Gas Stack",
         facing="4", conn={}, border_pal="steel",
         boxes=[(0, 0, 0, 16, 4, 16), (4, 4, 4, 12, 12, 12), (2, 12, 2, 14, 16, 14),
                (0, 4, 4, 4, 9, 12)],
         desc="余热段短烟囱：基座 + 方烟道 + 冠环（顶口暗腔余温）+ 西侧烟道接口。",
         tex=_fl_tex),
]
