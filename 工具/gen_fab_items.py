#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链物品族（第二波）美术生成器
================================================

为「思路-芯片链-写实重制.md §二」的 55 件新增物品（逐项实为 56 件）
+ 手搓掩模链 3 件中间件，生成：

  textures/item/<id>.png     16x16、透明背景
  models/item/<id>.json      {"parent":"item/generated", layer0}

口径与 `gen_litho_process_assets.py` 完全一致（直接复用它的色板与工具）：
  - 暖炭机身 + 米灰 + 低饱和烧橙；描边走同色系暗档、不走纯黑；
  - 分面靠色阶不靠描边；点缀色面积小；
  - 不抖动、不撒点；孤立像素率 <= 0.0664（跑完打印实测）。

模板族：
  锭 / 瓶 / 粉堆 / 晶体 / 晶圆盘 / 玻璃板 / 掩模版 / 靶材圆盘 /
  胶带卷 / 裸片 / 贴片件 / 键合件 / 塑封件 / 电路板 / 控制模块

🔴 本脚本只写贴图与物品模型；Java / lang / 配方不在此脚本射程内。
🔴 幂等：维护 工具/.gen_fab_items.manifest.json，重跑时删掉上次产出、
   这次不再产出的文件（只删本生成器射程内的）。
🔴 从 工具/ 目录运行：  cd 工具 && python gen_fab_items.py
"""

import io
import json
import os
import sys
from collections import Counter

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ITEM_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "textures", "item")
ITEM_MODEL = os.path.join(ROOT, "src", "main", "resources", "assets",
                          "unit_operations", "models", "item")
MANIFEST = os.path.join(HERE, ".gen_fab_items.manifest.json")

# 复用第一套色板与像素工具，保证同一画风
sys.path.insert(0, HERE)
import gen_litho_process_assets as L  # noqa: E402

_blank = L._blank
_put = L._put
DISC = L.DISC
FRAME = L.FRAME
FRAME_L = L.FRAME_L
GLASS = L.GLASS
CHROME = L.CHROME
CHROME_HI = L.CHROME_HI
WAFER = L.WAFER
WAFER_RIM = L.WAFER_RIM
WAFER_HI = L.WAFER_HI
UV = L.UV
UV_HI = L.UV_HI
RESIST = L.RESIST
RESIST_HI = L.RESIST_HI
RESIST_D = L.RESIST_D
ORANGE = L.ORANGE
SILICON = L.SILICON
SILICON_HI = L.SILICON_HI
SILICON_D = L.SILICON_D
ETCH = L.ETCH
GOLD = L.GOLD
GOLD_HI = L.GOLD_HI
GOLD_D = L.GOLD_D

# ── 本轮新增色（同族补档） ──────────────────────────────────────────
CHROMIUM = (196, 200, 204)
CHROMIUM_HI = (238, 242, 246)
CHROMIUM_D = (120, 126, 132)

CHROMITE = (78, 68, 58)
CHROMITE_HI = (128, 114, 98)
CHROMITE_D = (44, 38, 32)

CHROME_OXIDE = (72, 132, 96)
CHROME_OXIDE_HI = (146, 204, 162)
CHROME_OXIDE_D = (44, 88, 62)

QUARTZ_POWDER = (224, 222, 214)
QUARTZ_POWDER_HI = (248, 248, 242)
QUARTZ_POWDER_D = (166, 164, 156)

COAL_TAR = (36, 32, 30)
COAL_TAR_HI = (82, 72, 66)
COAL_TAR_D = (20, 18, 16)

BENZENE = (226, 214, 160)
BENZENE_HI = (250, 242, 200)
BENZENE_D = (166, 152, 106)

PHENOL = (232, 210, 214)
PHENOL_HI = (252, 242, 244)
PHENOL_D = (174, 148, 154)

METHANOL = (176, 206, 220)
METHANOL_HI = (226, 242, 248)
METHANOL_D = (120, 152, 168)

FORMALDEHYDE = (214, 208, 166)
FORMALDEHYDE_HI = (242, 240, 202)
FORMALDEHYDE_D = (158, 152, 114)

NAPHTHALENE = (236, 234, 226)
NAPHTHALENE_HI = (252, 252, 248)
NAPHTHALENE_D = (178, 176, 168)

NAPHTHOQUINONE = (214, 166, 64)
NAPHTHOQUINONE_HI = (246, 214, 120)
NAPHTHOQUINONE_D = (156, 114, 36)

NOVOLAK = (150, 86, 44)
NOVOLAK_HI = (208, 148, 94)
NOVOLAK_D = (102, 56, 26)

ETHANOL = (200, 216, 224)
ETHANOL_HI = (240, 248, 252)
ETHANOL_D = (144, 162, 174)

TWO_EH = (222, 206, 180)
TWO_EH_HI = (246, 238, 220)
TWO_EH_D = (166, 148, 124)

TOLUENE = (216, 200, 176)
TOLUENE_HI = (244, 234, 212)
TOLUENE_D = (156, 142, 118)

EBEAM_RESIST = (156, 118, 196)
EBEAM_RESIST_HI = (208, 182, 238)
EBEAM_RESIST_D = (106, 78, 146)

OXIDE = (168, 190, 186)
OXIDE_HI = (222, 238, 234)
OXIDE_D = (114, 138, 134)

PASSIVE = (96, 168, 150)
PASSIVE_HI = (162, 222, 206)
PASSIVE_D = (60, 116, 102)

PCB_GREEN = (56, 110, 72)
PCB_GREEN_HI = (92, 156, 106)
PCB_GREEN_D = (34, 72, 48)

QUANTUM = (80, 200, 220)
QUANTUM_HI = (192, 250, 255)
QUANTUM_D = (44, 130, 150)

SHIELD = (92, 140, 200)
SHIELD_HI = (182, 222, 255)
SHIELD_D = (56, 90, 138)

EMERALD = (60, 178, 110)
EMERALD_HI = (152, 242, 192)
EMERALD_D = (36, 118, 72)

DEFECT = (200, 60, 48)
DEFECT_HI = (255, 152, 132)
DEFECT_D = (132, 32, 24)

# ── 倍矿 A：熔炼渣 / 浸出尾矿（6 件，2026-11-23）────────────────
# 用 make_vanilla_powder 的 6 阶粉堆画法；逐件不同 seed / rows / scatter，
# 避免「同一段高光复制到多件」。所有色阶近白为 0。
SLAG_SN = [(30,26,22),(70,62,52),(118,106,90)]
SLAG_PB = [(34,34,40),(76,74,82),(132,130,140)]
SLAG_NI = [(32,36,32),(76,82,72),(132,140,126)]
SLAG_MN = [(34,30,28),(78,70,64),(140,126,116)]
SLAG_CO = [(30,34,42),(76,82,96),(130,140,158)]
RESIDUE = [(96,94,90),(150,148,142),(204,202,196)]

TAPE = (120, 160, 210)
TAPE_HI = (182, 214, 246)
TAPE_D = (78, 110, 150)
TAPE_SHEEN = (144, 180, 222)   # 防护膜的柔和斜向光泽（非近白，读作薄膜反光）

MOLD = (54, 52, 50)
MOLD_HI = (98, 96, 92)
MOLD_D = (32, 30, 28)

# ── 清洗 pass：把共用近白高光换成同族低档（不增色数、不新增散点） ──────────
MASK_LINE_HI = L.CHROME_HI_LO         # 显影掩模铬图形的金属灰高光
CLEAN_GLASS = (190, 184, 168)         # 清洗后玻璃基板（比米灰 GLASS 亮一档）
POLISH_GLASS = (176, 170, 154)        # 手工抛光基板（比 GLASS 略亮、比 CLEAN 略暗）
POLISH_WAFER = (190, 196, 200)        # 抛光晶圆本体（比 WAFER 亮一档 = 抛光面）
CLEAN_WAFER_HI = (196, 202, 208)      # 清洗晶圆的一小段柔和反光（非近白）
QUARTZ_INGOT_HI = (214, 212, 203)     # 熔融石英锭顶面（比近白暗一档）
METHANOL_HI_LO = (196, 220, 230)      # 甲醇瓶身同族浅色高光（非近白）


# ══════════════════════════════════════════════════════════════════════
# 模板族
# ══════════════════════════════════════════════════════════════════════

def _box(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _put(im, x, y, c)


def make_ingot(base, hi, d, hi_rows=2, hi_diag=True):
    """梯形金属锭（与既有 silicon_ingot 同模板）。

    hi_rows / hi_diag 用于个别材质收小高光面积（默认复制旧行为，
    保证 purified/monocrystal/chromium 三件白名单锭体逐像素不变）。
    """
    im = _blank()
    for y in range(5, 13):
        half = 4 + (y - 5) // 3
        for x in range(8 - half, 8 + half):
            _put(im, x, y, base)
    if hi_rows >= 1:
        for x in range(4, 12):
            _put(im, x, 5, hi)
    if hi_rows >= 2:
        for x in range(4, 12):
            _put(im, x, 6, hi)
    if hi_diag:
        for (x, y) in [(5, 7), (6, 8), (7, 9), (8, 10)]:
            _put(im, x, y, hi)
    for (x, y) in [(10, 7), (10, 8), (11, 9), (11, 10)]:
        _put(im, x, y, d)
    for x in range(4, 12):
        _put(im, x, 12, d)
    return im


# ── 原版锭外形（2026-11-22「锭的外形参考原版」）───────────────────────
# 轮廓语言取自原版 iron_ingot / gold_ingot / copper_ingot：斜置 3D 长条——
# 上长边受光的顶面、中间正面、右下暗面、右上与左下两个端面，外圈 1px
# 同族暗边。只借轮廓与明暗语言，不复制原版像素与色板。
VANILLA_INGOT_SPANS = {
    2: (10, 11), 3: (7, 12), 4: (4, 13), 5: (1, 14),
    6: (0, 15), 7: (0, 15), 8: (0, 15), 9: (0, 15),
    10: (0, 14), 11: (1, 12), 12: (2, 9), 13: (3, 6),
}
# 顶面与正面各一小段斜向高光（palette[5]），只落在内部像素
_INGOT_SHEEN = ((3, 6), (4, 5), (5, 5), (6, 5),
                (8, 7), (9, 6), (10, 5))


def make_vanilla_ingot(palette):
    """斜置 3D 长条金属锭（参考原版铁/金/铜锭的外形语言）。

    palette: 6 个同族色阶，由暗到亮
             [暗边, 暗面, 端面, 正面, 顶面, 高光]。
    16×16、透明背景、无 random；近白像素由色板保证为 0
    （高光档亮度控制在 0.81 以下）。
    """
    mask = set()
    for y, (x0, x1) in VANILLA_INGOT_SPANS.items():
        for x in range(x0, x1 + 1):
            mask.add((x, y))
    rim = set()
    for (x, y) in mask:
        if any((x + dx, y + dy) not in mask
               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            rim.add((x, y))
    edge, dark, end, front, top, hi = palette
    im = _blank()
    for (x, y) in mask:
        if (x, y) in rim:
            c = edge                         # 1px 同族暗边
        elif y >= 14.1 - 0.44 * x:
            c = dark                         # 右下暗面
        elif y <= 8.5 - 0.4 * x:
            c = top                          # 上长边顶面（受光）
        else:
            c = front                        # 正面中调
        if (x, y) not in rim:
            if x >= 12 and y <= 6:
                c = end                      # 右上端面
            elif x <= 4 and y >= 11:
                c = end                      # 左下端面
        _put(im, x, y, c)
    for (x, y) in _INGOT_SHEEN:
        if (x, y) in mask and (x, y) not in rim:
            _put(im, x, y, hi)
    return im


# ── 原版铁锭箱体透视（2026-12-30 立体化重做）─────────────────────────
# 逐像素解剖 vanilla 1.21.1 assets/minecraft/textures/item/iron_ingot.png：
# 16×16 透明底，135 个不透明像素，8 个亮度档（0 最暗 … 7 最亮）。
# 几何 = 斜放长方体（长方形底面从斜上方看）：
#   · 顶面平行四边形：角点 (11,2) 后上 / (0,6) 左 / (4,10) 前下 / (15,6) 右；
#     上左长棱 (11,2)→(0,6) 与下右长棱 (15,6)→(4,10) 平行；短棱 (11,2)→(15,6)
#     与 (0,6)→(4,10) 平行（45°）。
#   · 竖直挤出向量 w = (0,+3)：左端面 = 短棱 (0,6)-(4,10) 向下 3px 的平行四边形
#     (0,6)-(4,10)-(4,13)-(0,9)；长正面 = 长棱 (4,10)-(15,6) 向下 3px 的平行四边形
#     (4,10)-(15,6)-(15,9)-(4,13)。
#   · 1px 同族暗边沿外轮廓 / 右上短棱 / 前左竖棱走。
# 面归属：T 顶面 55px（36 基色+13 高光+6 棱边倒角），E 左端面 12px，
#         F 长正面 30px（含 x=4 竖棱高光），O 暗边 38px；合计 135px。
VANILLA_BOX_ROLE_ROWS = (
    "................",
    "................",
    "..........22....",
    ".......222553...",
    "....2225666653..",
    ".22256666666653.",
    "2766666666667763",
    "2576666667776350",
    "2557667776433450",
    "2555776433335550",
    "245564333355400.",
    ".245643344000...",
    "..24541000......",
    "...2200.........",
    "................",
    "................",
)
_VANILLA_BOX_EDGE_RANK3 = frozenset(((12, 3), (13, 4), (14, 5), (15, 6)))
_VANILLA_BOX_END_FACE = frozenset((
    (1, 7), (1, 8), (2, 8), (1, 9), (2, 9), (3, 9),
    (1, 10), (2, 10), (3, 10), (2, 11), (3, 11), (3, 12)))
_VANILLA_BOX_TOP_BEVEL = frozenset(((10, 3), (11, 3), (7, 4), (12, 4), (4, 5), (13, 5)))
_VANILLA_BOX_CREASE = frozenset(((4, 10), (4, 11), (4, 12)))
_VANILLA_BOX_FACES = None


def vanilla_box_faces():
    """原版铁锭像素面表：{(x,y): (face, rank)}，rank 0..7 由暗到亮。"""
    global _VANILLA_BOX_FACES
    if _VANILLA_BOX_FACES is None:
        table = {}
        for y, row in enumerate(VANILLA_BOX_ROLE_ROWS):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                r = int(ch)
                if r <= 2 or (x, y) in _VANILLA_BOX_EDGE_RANK3:
                    f = "O"      # 1px 暗边 / 外轮廓
                elif (x, y) in _VANILLA_BOX_END_FACE:
                    f = "E"      # 左端面（短面）
                elif r >= 6 or (x, y) in _VANILLA_BOX_TOP_BEVEL:
                    f = "T"      # 顶面（大平行四边形）
                else:
                    f = "F"      # 长正面（长条立面）
                table[(x, y)] = (f, r)
        _VANILLA_BOX_FACES = table
    return _VANILLA_BOX_FACES


def make_vanilla_box_ingot(palette, style="6"):
    """原版 iron_ingot 长方体透视造型 + 金属色阶填充（16×16 RGBA、透明底）。

    palette: 由暗到亮的金属色阶元组；style:
      "6"：6 阶（暗边→端面→正面暗/亮→顶面→高光）
      "5"：5 阶（暗边→端面→正面→顶面基色→高光）
      "4"：4 阶（暗边+端面→正面→顶面基色→高光）
    面亮度按口径：顶面=最亮带+高光点、正面=中调、端面/下沿=暗面、1px 暗边。
    造型逐像素对齐原版 iron_ingot 的 135px 轮廓与面棱线（无随机、无孤立点）。
    """
    n = {"6": 6, "5": 5, "4": 4}[style]
    assert len(palette) == n, ("palette 阶数不符", style, len(palette))
    im = _blank()
    for (x, y), (f, r) in vanilla_box_faces().items():
        if style == "6":
            if f == "O":
                k = 0
            elif f == "E":
                k = 1                                   # 端面=暗面
            elif f == "T":
                k = 5 if r == 7 else 4                  # 顶面基色 + 高光点
            elif (x, y) in _VANILLA_BOX_CREASE:
                k = 4                                   # 前左竖棱高光
            else:
                k = 3 if r == 5 else 2                  # 正面：中调暗/亮两档
        elif style == "5":
            if f == "O":
                k = 0
            elif f == "E":
                k = 1
            elif f == "T":
                k = 4 if r == 7 else 3
            elif (x, y) in _VANILLA_BOX_CREASE:
                k = 3
            else:
                k = 3 if r == 5 else 2
        else:  # "4"
            if f in ("O", "E"):
                k = 0                                   # 暗边 + 端面共用暗档
            elif f == "T":
                k = 3 if r == 7 else 2                  # 顶面基色 + 高光点
            elif (x, y) in _VANILLA_BOX_CREASE:
                k = 2
            else:
                k = 1                                   # 正面中调
        c = palette[k]
        _put(im, x, y, c)
    return im


# 11 件金属锭的 6 阶色板（暗 → 亮）；色相按金属区分。
# 最高档亮度均 < 0.81，近白像素 0。
INGOT_PALETTES = {
    # 锡：暖银灰
    "tin_ingot": ((60, 58, 54), (92, 90, 85), (116, 113, 107),
                  (148, 145, 138), (178, 175, 167), (200, 196, 187)),
    # 铅：dull 蓝灰（暗、低饱和）
    "lead_ingot": ((48, 54, 64), (70, 76, 86), (88, 94, 104),
                   (108, 114, 124), (132, 138, 148), (154, 160, 170)),
    # 银：冷亮银灰
    "silver_ingot": ((58, 64, 72), (86, 92, 100), (112, 118, 126),
                     (142, 148, 156), (176, 182, 190), (202, 208, 216)),
    # 焊锡：锡铅中间调（暖灰，明度介于锡/铅之间）
    "solder_ingot": ((66, 63, 57), (96, 93, 86), (120, 117, 109),
                     (144, 141, 133), (170, 167, 158), (190, 187, 177)),
    # 镍：微绿银灰
    "nickel_ingot": ((56, 62, 54), (84, 90, 82), (108, 114, 105),
                     (134, 140, 130), (162, 168, 157), (184, 189, 178)),
    # 锰：冷灰带褐
    "manganese_ingot": ((46, 44, 40), (64, 61, 56), (82, 78, 72),
                        (100, 96, 89), (120, 115, 107), (140, 134, 124)),
    # 钴：玫瑰灰
    "cobalt_ingot": ((68, 48, 54), (94, 72, 78), (116, 92, 98),
                     (138, 112, 118), (158, 130, 136), (178, 150, 156)),
    # 钨：冷深灰（中性偏冷、整体压暗）
    "tungsten_ingot": ((46, 48, 54), (64, 66, 72), (84, 86, 94),
                       (106, 108, 116), (130, 132, 140), (152, 154, 162)),
    # 钛：银灰（中性）
    "titanium_ingot": ((76, 78, 84), (104, 106, 112), (128, 130, 136),
                       (152, 154, 160), (178, 180, 186), (200, 202, 208)),
    # 钼：蓝灰
    "molybdenum_ingot": ((50, 58, 74), (72, 82, 100), (92, 104, 124),
                         (114, 126, 146), (140, 152, 172), (166, 178, 198)),
    # 镍基高温合金：亮银 + 暖灰合金中调
    "nickel_superalloy_ingot": ((74, 72, 66), (104, 102, 95),
                                (128, 126, 118), (154, 151, 142),
                                (182, 178, 167), (206, 202, 190)),
    # 铂：冷银白（微蓝）
    "platinum_ingot": ((52, 56, 62), (76, 81, 88), (100, 106, 114),
                       (132, 138, 146), (164, 170, 178), (190, 196, 204)),
    # 钯：浅灰（中性偏暖）
    "palladium_ingot": ((50, 50, 48), (76, 76, 73), (102, 102, 98),
                        (132, 132, 127), (160, 160, 154), (186, 186, 179)),
    # 铑：亮银（中性、四件里最亮）
    "rhodium_ingot": ((56, 58, 60), (84, 86, 88), (112, 114, 116),
                      (146, 148, 150), (180, 182, 184), (202, 204, 206)),
    # 铱：蓝灰（暗、冷）
    "iridium_ingot": ((44, 50, 58), (64, 71, 80), (84, 92, 102),
                      (108, 116, 128), (132, 140, 152), (156, 164, 176)),
    # 铬：冷银白（2026-12-30 立体化：沿用原 3 色 (120,126,132)/(196,200,204)/
    # (238,242,246) 同色相插值补阶；原最亮 238/242/246 超 238 上限，最高档收敛为 232/236/238）
    "chromium_ingot": ((120, 126, 132), (150, 156, 161), (169, 174, 179),
                       (196, 200, 204), (212, 216, 219), (232, 236, 238)),
}


def make_bottle(liquid, hi, d, cap=FRAME_L):
    """试剂瓶（与既有 photoresist 同模板）。

    hi=None 表示不画左侧竖高光条（浅色液体再加浅一档就会变近白，
    所以乙醇/苯酚这类浅色液体宁可只留右暗侧与底边分面）。
    """
    im = _blank()
    _box(im, 5, 4, 10, 13, liquid)
    _box(im, 6, 2, 9, 3, cap)
    for y in range(4, 14):
        _put(im, 10, y, d)
    if hi is not None:
        for y in range(5, 12):
            _put(im, 6, y, hi)
    for x in range(5, 11):
        _put(im, x, 13, d)
    return im


def make_powder(base, hi, d):
    """粉堆：梯形堆 + 顶脊高光 + 底边暗档。"""
    im = _blank()
    widths = ((5, 2), (6, 4), (7, 6), (8, 8),
              (9, 10), (10, 10), (11, 10), (12, 10))
    for y, w in widths:
        x0 = (16 - w) // 2
        _box(im, x0, y, x0 + w - 1, y, base)
    for (x, y) in [(7, 6), (8, 6), (6, 7), (7, 7), (5, 8), (6, 8)]:
        _put(im, x, y, hi)
    for x in range(3, 13):
        _put(im, x, 12, d)
    return im


def make_slag_powder(pal, seed, y0=5):
    """渣 / 尾矿：3 色梯形堆，高光与散粒由 seed 逐件决定。

    与 {@link make_powder} 的区别只有一处：高光对 / 底边暗档 / 堆外散粒
    的位置由 seed 决定，避免 6 件共用同一段高光；所有高光与散粒都成对
    放置，iso 不会冲高。pal = [暗, 中, 亮] 三色。
    """
    im = _blank()
    widths = (4, 6, 8, 10, 10, 10)
    n = len(widths)
    for i, w in enumerate(widths):
        y = y0 + i
        x0 = (16 - w) // 2
        _box(im, x0, y, x0 + w - 1, y, pal[1])
    # 顶脊高光：一对相邻像素，位置按 seed
    rx = 4 + int(_p_hash(0, 1, seed) * 8)
    _put(im, rx, y0, pal[2])
    _put(im, rx + 1, y0, pal[2])
    # 上部两对高光：每对 2px，位置按 seed
    for k in range(2):
        y = y0 + 1 + int(_p_hash(k, 2, seed) * 2)
        x = 3 + int(_p_hash(k, 3, seed) * 8)
        _put(im, x, y, pal[2])
        _put(im, x + 1, y, pal[2])
    # 底边暗档：不整条拉满，按 seed 打散成 2~3 段
    for x in range(3, 13):
        if _p_hash(x, 4, seed) < 0.55:
            _put(im, x, y0 + n - 1, pal[0])
    # 堆外散粒：两对，位置按 seed；成对放置，避免孤立像素
    for k in range(2):
        sx = 1 + int(_p_hash(k, 5, seed) * 12)
        sy = 2 + int(_p_hash(k, 6, seed) * 12)
        if sx <= 0 or sx >= 15:
            continue
        _put(im, sx, sy, pal[0])
        _put(im, sx + 1, sy, pal[0])
    return im


# ── 原版粉末堆（2026-11-22，只给岩石产物的 3 件粉用）────────────────
# 参考原版 redstone / glowstone_dust / gunpowder 的真实像素形态：
# 低矮菱形堆、顶部受光、底部暗一档但被打散、无整圈描边、
# 5~6 个同族色阶、堆外 3~5 个 1px 散粒。
# 🔴 画法放在这里，但**写口仍在 gen_rock_assets.py**（那 3 件产物属于
#    岩石底座）；这里只提供函数，不把 3 件加进 items()，避免第二写口
#    在下次跑 gen_rock_assets.py 时被静默盖回旧图。

def _p_hash(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 362437) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def _p_smooth(t):
    return t * t * (3.0 - 2.0 * t)


def _p_vnoise(x, y, period, seed):
    """周期值噪声（16 对齐），让颗粒成 2px 小团而不是单点噪点。"""
    ux = x * period / 16.0
    uy = y * period / 16.0
    ix, iy = int(ux // 1), int(uy // 1)
    tx, ty = ux - ix, uy - iy
    i0, i1 = ix % period, (ix + 1) % period
    j0, j1 = iy % period, (iy + 1) % period
    sx, sy = _p_smooth(tx), _p_smooth(ty)
    a = _p_hash(i0, j0, seed)
    b = _p_hash(i1, j0, seed)
    c = _p_hash(i0, j1, seed)
    d = _p_hash(i1, j1, seed)
    top = a + (b - a) * sx
    bot = c + (d - c) * sx
    return top + (bot - top) * sy


def make_vanilla_powder(pal, seed, rows, y0, scatter, center=8):
    """原版语言粉末堆。

    pal      6 个同族色阶（暗 -> 亮）
    rows     每行宽度（上 -> 下），逐件不同，避免共用模板
    y0       顶行
    scatter  堆外 1px 散粒候选位置（取不与堆相邻的前 4 个）
    """
    im = _blank()
    px = im.load()
    nrow = len(rows)
    filled = set()
    interior = []
    # 1~2 处单像素缺口：轮廓"略不规则"，不是整行锯齿
    notches = set()
    for k in range(2):
        i = 1 + int(_p_hash(k, 1, seed) * (nrow - 2))
        side = 0 if _p_hash(k, 2, seed) < 0.5 else 1
        notches.add((i, side))
    for i, w in enumerate(rows):
        y = y0 + i
        if w <= 0:
            continue
        x0 = center - w // 2
        if i == 0 and _p_hash(0, 9, seed) >= 0.5:
            x0 += 1 if _p_hash(0, 8, seed) < 0.5 else -1
        x0 = max(1, min(15 - w, x0))
        for x in range(x0, x0 + w):
            if (i, 0) in notches and x == x0:
                continue
            if (i, 1) in notches and x == x0 + w - 1:
                continue
            # 上亮下暗 + 左上受光，靠色阶分面，不靠描边
            v = 4.15 - (i / max(1, nrow - 1)) * 3.0
            v += 0.35 if x < x0 + w / 2 else -0.35
            v += (_p_vnoise(x, y, 8, seed + 7) - 0.5) * 1.70
            v += (_p_hash(x, y, seed + 17) - 0.5) * 1.70
            idx = int(round(v))
            # 底边只有一部分再压一档，不形成整条黑线
            if i >= nrow - 1 and _p_hash(x, y, seed + 13) < 0.55:
                idx -= 1
            idx = max(0, min(5, idx))
            _put(im, x, y, pal[idx])
            filled.add((x, y))
            if 1 <= i < nrow - 1 and x0 + 1 < x < x0 + w - 2:
                interior.append((x, y))
    # 5 处 2px 颗粒团，亮度 ±1；位置逐件由哈希决定
    for k in range(5):
        if not interior:
            break
        x, y = interior[int(_p_hash(k, 2, seed + 31) * len(interior))]
        lift = 1 if _p_hash(k, 3, seed + 31) < 0.5 else -1
        for dx in (0, 1):
            if (x + dx, y) not in filled:
                continue
            base = pal.index(px[x + dx, y][:3])
            _put(im, x + dx, y, pal[max(0, min(5, base + lift))])
    # 4 颗 1px 跳色（2 亮 2 暗），成对放置以压低孤立像素率
    for k in range(4):
        if not interior:
            break
        x, y = interior[int(_p_hash(k, 5, seed + 41) * len(interior))]
        tone = pal[5 if k < 2 else 0]
        _put(im, x, y, tone)
        if (x + 1, y) in filled:
            _put(im, x + 1, y, tone)
    # 保证 6 阶都用上：顶行亮、底端暗
    _put(im, max(1, min(14, center)), y0, pal[5])
    _put(im, center - 1, y0 + nrow - 1, pal[0])
    # 堆外散粒：与堆至少隔 1px 空格；最多 4 颗
    placed = 0
    for k, (sx, sy) in enumerate(scatter):
        if placed >= 4 or (sx, sy) in filled:
            continue
        if any((sx + dx, sy + dy) in filled
               for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            continue
        _put(im, sx, sy, pal[1 + int(_p_hash(k, 1, seed + 19) * 3)])
        placed += 1
    return im


# ══════════════════════════════════════════════════════════════════════
#  2026-12-30 金属类物品立体化模板
#  （实装 预览/金属类物品贴图-20261230/proposed：板/电极/金属粒/导线/红石粉轮廓粉堆）
#  所有函数均确定性、输出 16×16 RGBA 透明底、逐通道 ≤238。
# ══════════════════════════════════════════════════════════════════════

# ── 斜置带厚度金属板（参考 Create iron_sheet 轮廓）──────────────────────
_PLATE_MASK = [
    "................",
    "................",
    "................",
    "................",
    "........###.....",
    ".....#######....",
    "..###########...",
    ".#############..",
    ".##############.",
    "..#############.",
    "...###########..",
    "....#######.....",
    ".....###........",
    "................",
    "................",
    "................",
]


def _plate_roles():
    t = set()
    for y, row in enumerate(_PLATE_MASK):
        assert len(row) == 16
        for x, ch in enumerate(row):
            if ch == "#":
                t.add((x, y))
    b = {p for p in t if any((p[0] + dx, p[1] + dy) not in t
                             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    interior = t - b
    e_b = {p for p in b if (p[0] + 1, p[1]) not in t or (p[0], p[1] + 1) not in t}
    r_b = b - e_b
    s = {p for p in interior
         if (p[0] + 1, p[1]) in e_b or (p[0], p[1] + 1) in e_b}
    l = {p for p in interior - s
         if (p[0] - 1, p[1]) in r_b or (p[0], p[1] - 1) in r_b}
    f = interior - s - l
    h = set()
    for p in sorted(l, key=lambda p: (p[1], p[0])):
        if (p[0] + 1, p[1]) in l:
            h = {p, (p[0] + 1, p[1])}
            break
    roles = {}
    for p in e_b:
        roles[p] = "E"
    for p in r_b:
        roles[p] = "R"
    for p in s:
        roles[p] = "S"
    for p in f:
        roles[p] = "F"
    for p in l:
        roles[p] = "L"
    for p in h:
        roles[p] = "H"
    assert len(roles) == 82 and len(h) == 2, (len(roles), len(h))
    return roles


PLATE_ROLES = _plate_roles()


def _put238(im, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        im.putpixel((x, y), (min(238, c[0]), min(238, c[1]),
                             min(238, c[2]), 255))


def make_sheet(pal, accent=None):
    """斜置带厚度金属板（顶面受光带/右下厚度暗面/1px 暗边/2px 斜面高光）。

    pal: 6 阶同族色（暗→亮）[edge, rim, shadow, mid, light, spec]。
    accent: 可选 {(x,y): (r,g,b)} 成对落点（保留铝箔冷青反光）。
    """
    m = {"E": pal[0], "R": pal[1], "S": pal[2],
         "F": pal[3], "L": pal[4], "H": pal[5]}
    im = _blank()
    for (x, y), role in PLATE_ROLES.items():
        _put238(im, x, y, m[role])
    if accent:
        for (x, y), c in accent.items():
            _put238(im, x, y, c)
    return im


# ── 电极类（铜阳极板 / 铜种板 / 残极 / 石墨电极）──────────────────────
ELECTRODE_ROWS = {
    "anode": [
        "................",
        "....DFS..DFS....",
        "....DFS..DFS....",
        "....DFS..DFS....",
        "...DDDDDDDDDD...",
        "..DFFFFFMMHHHE..",
        "..DFFFFFSSHHHE..",
        "..DFHHFFSSHMSE..",
        "..DFHHMMMMMSSE..",
        "..DFMMMMMFFSSE..",
        "..DMMSSMMFFSSE..",
        "..DMMSSMSSMMDE..",
        "..DMMMMSSSMMDE..",
        "..DSSSSSSDDDDE..",
        "...EEEEEEEEEE...",
        "................",
    ],
    "cathode": [
        "................",
        "................",
        "..DDHHFFWWFFDD..",
        "..DDMMSSSSMMDD..",
        ".......MM.......",
        "....DDDDDDDD....",
        "...DHHWWFFHHE...",
        "...DHFFFFFFFE...",
        "...DFFHHFFFME...",
        "...DFFHHFFMME...",
        "...DFHHFFFMME...",
        "...DFHHFMMMME...",
        "...DMMSSSSMME...",
        "....EEEEEEEE....",
        "................",
        "................",
    ],
    "spent": [
        "................",
        "..........DD....",
        "....DS....DD....",
        "....DS.....DD...",
        "...DDDDDDDD.....",
        "..DMMSSMMMMMM...",
        "..DMMMSSEEMMM...",
        "..DSMMGSEEMMDD..",
        "..DSSGGSSMMSS...",
        "..DSSSSDDSSSS...",
        "..DSDDSDDWSSSE..",
        "..DSDDSSWWSSSE..",
        "...SSSGGSSSDDE..",
        "...SSSGGSDDDDE..",
        ".....EEEEEEEE...",
        "................",
    ],
    "graphite": [
        "................",
        "......EHHE......",
        ".....EMDDME.....",
        ".....EMSSME.....",
        "...EEEEEEEEEE...",
        "...EMFHHFMSSE...",
        "...EMFFFFMSSE...",
        "...EMMDDMMSSE...",
        "...EMMDDMMSSE...",
        "...EMMMMFFSSE...",
        "...EMSSMMMSSE...",
        "...EMSSDDMSSE...",
        "...EMSSDDSSSE...",
        "...ESSSSSSDDE...",
        "...EEEEEEEEEE...",
        "................",
    ],
}

ELECTRODE_PALS = {
    "anode": {"E": (42, 18, 8), "D": (114, 71, 49), "S": (156, 69, 41),
              "M": (193, 90, 54), "F": (231, 124, 86), "H": (238, 153, 130)},
    "cathode": {"E": (42, 18, 8), "D": (114, 71, 49), "S": (156, 69, 41),
                "M": (193, 90, 54), "F": (231, 124, 86), "H": (238, 153, 130),
                "W": (238, 195, 182)},
    "spent": {"E": (42, 18, 8), "D": (114, 71, 49), "S": (138, 79, 37),
              "M": (158, 105, 71), "G": (127, 143, 132), "W": (201, 193, 174)},
    "graphite": {"E": (24, 24, 26), "D": (30, 30, 33), "S": (58, 58, 62),
                 "M": (82, 82, 88), "F": (104, 104, 110), "H": (126, 126, 134)},
}


def make_electrode(kind):
    rows = ELECTRODE_ROWS[kind]
    pal = ELECTRODE_PALS[kind]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), kind
    im = _blank()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                _put238(im, x, y, pal[ch])
    return im


# ── 单体金属粒（参考原版 iron_nugget / Create nugget）───────────────────
NUGGET_ROWS = [
    "................",
    "................",
    "................",
    "................",
    ".......BD.......",
    "......BMMD......",
    ".....BHHMHD.....",
    "....BHHHHBE.....",
    "....DMHHBEE.....",
    "....DMMHEEE.....",
    ".....EMMEE......",
    "......EEE.......",
    "................",
    "................",
    "................",
    "................",
]


def make_nugget(pal):
    """单体金属粒（3D 斜置块）：E 暗边 / D 暗面 / B 正面 / M 受光面 / H 高光。"""
    m = {"E": pal[0], "D": pal[1], "B": pal[2], "M": pal[3], "H": pal[4]}
    im = _blank()
    for y, row in enumerate(NUGGET_ROWS):
        assert len(row) == 16
        for x, ch in enumerate(row):
            if ch != ".":
                _put238(im, x, y, m[ch])
    return im


# ── 弯曲线材（参考 Create Addition gold_wire / copper_wire / electrum_wire）──
WIRE_RANKS = [
    "................",
    "................",
    "...1112.........",
    "..153012........",
    ".143..012.......",
    ".......12.11....",
    ".......13.551...",
    "......314...21..",
    ".....310.....12.",
    ".....12......12.",
    ".....13.....12..",
    ".....12...4513..",
    ".....01134113...",
    "......00110.....",
    "................",
    "................",
]

COPPER_WIRE_RANKS = [
    "................",
    "................",
    ".........10004..",
    "........10344...",
    "..44...103......",
    "..003..10.......",
    "....02.10.......",
    ".....2.102......",
    "....02..302.....",
    "...023...301....",
    "...23.....30....",
    "...25.....20....",
    "...025....20....",
    "....0233220.....",
    ".....00000......",
    "................",
]

ELECTRUM_WIRE_RANKS = [
    "................",
    "................",
    "............76..",
    "...........162..",
    "......2256332...",
    "...022301123....",
    "..0264..........",
    "..26............",
    "..46......2.....",
    "..45.....35.....",
    "..245...32......",
    "...27.112.......",
    "...62223........",
    "....63..........",
    "................",
    "................",
]


def despeckle(im, maxit=10):
    """把「同色 8 邻居为 0」的像素并入邻居主色（确定性）→ 同色孤立 0。"""
    px = im.load()
    for _ in range(maxit):
        snap = [[px[x, y] for x in range(16)] for y in range(16)]
        changed = False
        for y in range(16):
            for x in range(16):
                r, g, b, a = snap[y][x]
                if a == 0:
                    continue
                nb = []
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < 16 and 0 <= ny < 16 and snap[ny][nx][3] > 0:
                            nb.append(snap[ny][nx][:3])
                if (r, g, b) in nb or not nb:
                    continue
                cnt = Counter(nb)
                best = max(cnt.items(), key=lambda kv: (kv[1], -sum(kv[0])))[0]
                px[x, y] = (best[0], best[1], best[2], 255)
                changed = True
        if not changed:
            break
    return im


def make_wire(pal):
    im = _blank()
    for y, row in enumerate(WIRE_RANKS):
        assert len(row) == 16
        for x, ch in enumerate(row):
            if ch != ".":
                _put238(im, x, y, pal[int(ch)])
    return despeckle(im)


def make_wire_rows(rows, mapping):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows)
    im = _blank()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                _put238(im, x, y, mapping[int(ch)])
    return despeckle(im)


# ── 红石粉 88px 轮廓/像素布局模板（原版 1.21.1 redstone.png 只读提取后内嵌）──
# 行内数字 0..6 = 原版 7 级明暗 rank（暗边 → 高光），'.' = 透明；共 88 px。
REDSTONE_ROWS = [
    "................",
    "................",
    "................",
    ".......33.......",
    "......3453......",
    ".....356520.....",
    "....35654620....",
    "...3555652320...",
    "..346542642510..",
    "..354565422320..",
    "..025654252210..",
    "...0254232210...",
    "....00122100....",
    "......0000......",
    "................",
    "................",
]
REDSTONE_RANK_MAPS = [
    [0, 1, 2, 2, 3, 4, 5],
    [0, 1, 2, 3, 3, 4, 5],
    [0, 1, 1, 2, 3, 4, 5],
]


def make_redstone_powder(pal6, variant=0):
    """严格按原版红石粉 88px 轮廓模板，用该件 6 阶原色板重新着色。"""
    mapping = REDSTONE_RANK_MAPS[variant % len(REDSTONE_RANK_MAPS)]
    im = _blank()
    for y, row in enumerate(REDSTONE_ROWS):
        assert len(row) == 16
        for x, ch in enumerate(row):
            if ch != ".":
                _put238(im, x, y, pal6[mapping[int(ch)]])
    im = despeckle(im)
    px = im.load()
    got = {(x, y) for y in range(16) for x in range(16) if px[x, y][3] > 0}
    assert len(got) == 88, len(got)
    return im


def _diamond(im, cx, y0, h, base, hi, d):
    """以 cx 为中心、从 y0 起 h 行的菱形晶体（尖端 h=1）。"""
    half = h // 2
    for i in range(h):
        w = (i + 1) * 2 - 1 if i <= half else (h - i) * 2 - 1
        x0 = cx - w // 2
        for x in range(x0, x0 + w):
            _put(im, x, y0 + i, base)
        if w >= 3:
            _put(im, x0, y0 + i, hi)
            _put(im, x0 + w - 1, y0 + i, d)


def make_crystal(base, hi, d):
    """单根尖晶（籽晶）。"""
    im = _blank()
    _diamond(im, 8, 2, 12, base, hi, d)
    return im


def make_crystal_cluster(base, hi, d):
    """三根晶簇（高纯石英 / 萘）。"""
    im = _blank()
    _diamond(im, 5, 6, 7, base, hi, d)
    _diamond(im, 11, 6, 7, base, hi, d)
    _diamond(im, 8, 2, 12, base, hi, d)
    return im


def make_chunk(base, hi, d, fleck):
    """矿石碎块：不规则六边形 + 一两道解理高光 + 暗底。"""
    im = _blank()
    rows = ((2, 6, 10), (3, 4, 12), (4, 3, 13), (5, 3, 13),
            (6, 3, 13), (7, 3, 13), (8, 4, 12), (9, 4, 12),
            (10, 5, 11), (11, 6, 10))
    for y, x0, x1 in rows:
        _box(im, x0, y, x1, y, base)
    for (x, y) in [(6, 4), (7, 4), (5, 5), (6, 5), (8, 6), (9, 7)]:
        _put(im, x, y, hi)
    for (x, y) in [(10, 4), (11, 5), (11, 6), (10, 8), (9, 9)]:
        _put(im, x, y, d)
    for (x, y) in [(7, 7), (8, 7)]:
        _put(im, x, y, fleck)
    return im


def _wafer_base(fill=WAFER, rim=WAFER_RIM):
    """硅盘底座：均匀本体 + 1px 边缘暗档。

    旧版在左上角 (x<=4,y<=4) 铺 hi 色，被十六张晶圆共用，成了
    用户说的「莫名其妙的白色块」；清洗 pass 直接删掉，靠阶段图形分面。
    """
    im = _blank()
    for (x, y) in DISC:
        _put(im, x, y, fill)
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, rim)
    return im


def make_polished_wafer():
    """抛光晶圆：本体比裸硅片亮一档（抛光面），无散点。"""
    return _wafer_base(POLISH_WAFER)


def make_clean_wafer():
    """清洗后晶圆：哑光硅盘 + 一小段同族柔光（非近白），与裸硅片区分。"""
    im = _wafer_base()
    for (x, y) in [(5, 4), (6, 3), (7, 3)]:
        if (x, y) in DISC:
            _put(im, x, y, CLEAN_WAFER_HI)
    return im


def make_oxidized_wafer():
    """氧化晶圆：均匀氧化层（青灰绿）+ 边缘暗档，不再铺左上白块/中央白块。"""
    im = _blank()
    for (x, y) in DISC:
        _put(im, x, y, OXIDE)
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, WAFER_RIM)
    return im


def make_patterned_wafer(tier):
    """图案化晶圆：硅盘 + 刻进的 Die 网格（pitch = 6-tier）。"""
    im = _wafer_base()
    pitch = 6 - tier
    for (x, y) in DISC:
        if (x - 3) % pitch == 0 or (y - 3) % pitch == 0:
            _put(im, x, y, ETCH)
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, WAFER_RIM)
    # 不再加中央 2px 青白反光：凹槽网格本身就是阶段信息。
    return im


def make_passivated_wafer():
    im = _blank()
    for (x, y) in DISC:
        _put(im, x, y, PASSIVE_HI if (x <= 4 and y <= 4) else PASSIVE)
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, PASSIVE_D)
    # 钝化层下的 Die 网格（同色系暗档，成线）
    for (x, y) in DISC:
        if (x - 3) % 4 == 0 or (y - 3) % 4 == 0:
            _put(im, x, y, PASSIVE_D)
    for (x, y) in [(7, 7), (8, 7)]:
        if (x, y) in DISC:
            _put(im, x, y, PASSIVE_HI)
    return im


def make_defective_wafer():
    im = _wafer_base()
    # 一道贯穿裂纹 + 中心崩边
    for i in range(7):
        _put(im, 4 + i, 4 + i, DEFECT)
        if 5 + i < 16:
            _put(im, 5 + i, 4 + i, DEFECT_D)
    _box(im, 8, 8, 9, 9, DEFECT_D)
    _put(im, 8, 8, DEFECT_HI)
    return im


def make_plate(face, edge):
    """方形基板（2..13 x 3..13，1px 同色系描边）。"""
    im = _blank()
    for y in range(3, 14):
        for x in range(2, 14):
            is_edge = y in (3, 13) or x in (2, 13)
            _put(im, x, y, edge if is_edge else face)
    return im


def _plate_film(im, film, y0=6, y1=10, x0=3, x1=12):
    """基板中央成膜。

    旧版可选一段 (x0+1..x0+3, y0)+(x0+1,y0+1) 的 4px 白 L，被
    ar/chromed/hand_coated/mask_blank 四件逐像素共用；清洗 pass 删掉，
    薄膜靠自身色阶与 1px 板边分面，不再贴同一段高光。
    """
    _box(im, x0, y0, x1, y1, film)


def make_chromed_substrate():
    im = make_plate(GLASS, FRAME)
    _plate_film(im, CHROME)
    return im


def make_ar_coated_substrate():
    im = make_plate(GLASS, FRAME)
    _plate_film(im, UV)
    return im


def make_hand_polished_substrate():
    """手工抛光基板：整片比米灰玻璃略亮（抛光面），删掉 8 步对角白线。"""
    return make_plate(POLISH_GLASS, FRAME)


def make_cleaned_substrate():
    """清洗后基板：整片比米灰玻璃亮一档（洁净面），删掉白 L 与 2x2 白块。

    用「面更亮」而不是「加一条白线」来表达「洗过」，避免又变成白水痕。
    """
    return make_plate(CLEAN_GLASS, FRAME)


def make_pellicle():
    """防护膜：浅蓝薄膜 + 一道柔和斜向反光（非近白）。

    旧版是 2px 斜线 + 下缘整行近白线；下缘线删掉，斜线保留 1px 并降到同族浅蓝。
    """
    im = make_plate(TAPE, TAPE_D)
    for i in range(8):
        _put(im, 4 + i, 5 + i, TAPE_SHEEN)
    return im


def make_hand_coated_blank():
    im = make_plate(GLASS, FRAME)
    _plate_film(im, CHROME)
    for x in range(3, 13):
        _put(im, x, 4, RESIST)
    # 手搓的不均匀感：一条稍深的胶带
    for x in range(6, 12):
        _put(im, x, 5, RESIST_D)
    return im


def make_mask(stage):
    """掩模版中间态：玻璃板 + 铬膜 + 逐步刻出图形。

    stage: written / developed / etched / stripped / inspected / defective
    """
    im = make_plate(GLASS, FRAME)
    # 掩模中央铬膜（written/developed 还在膜上做图形）
    if stage in ("written", "developed"):
        _plate_film(im, CHROME)
    else:
        # 刻蚀后：只有铬线留下来，其余回到玻璃
        _plate_film(im, GLASS)
        for y in (6, 8, 10):
            for x in range(3, 13):
                _put(im, x, y, CHROME)
    if stage == "written":
        # 电子束胶面（紫）+ 已写出的细线
        for x in range(3, 13):
            _put(im, x, 4, EBEAM_RESIST)
        for y in (6, 8, 10):
            for x in range(4, 12):
                _put(im, x, y, EBEAM_RESIST_D)
    elif stage == "developed":
        # 显影把胶洗掉，露出铬图形；线形保留，颜色从近白 #F2F4F5
        # 降到金属灰（非近白），不再读成白线。
        for y in (6, 8, 10):
            for x in range(3, 13):
                _put(im, x, y, MASK_LINE_HI)
    elif stage in ("etched", "stripped", "inspected", "defective"):
        # 旧版在每条铬线起点盖 2px #F2F4F5 白段；这是图形本身，几何
        # 由下面的整条 CHROME 铬线保留，白段直接并回金属灰（不额外增色）。
        pass
    if stage == "etched":
        # 刻蚀后、去胶前：顶部还留着一层暗紫光刻胶。
        # （旧版 etched 与 stripped 逐像素完全相同，这里给它一个真实工序差异。）
        for x in range(3, 13):
            _put(im, x, 4, RESIST_D)
    if stage == "inspected":
        # 检测合格：右上角绿色标记（3x2）+ 金色 2x2 检印
        _box(im, 9, 4, 11, 5, PASSIVE)
        _box(im, 9, 4, 10, 4, PASSIVE_HI)
        _box(im, 12, 4, 13, 5, GOLD_HI)
    if stage == "defective":
        # 裂纹（红，2px 宽连续）+ 崩角（2x2）
        for i in range(6):
            _put(im, 4 + i, 5 + i, DEFECT)
            _put(im, 5 + i, 5 + i, DEFECT)
        _box(im, 11, 4, 12, 5, DEFECT_D)
    return im


def make_target(ring, ring_hi, ring_d, face, face_hi):
    """靶材圆盘：同心圆环 + 中心高光。"""
    im = _blank()
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            d2 = dx * dx + dy * dy
            if d2 > 38:
                continue
            if d2 > 22:
                _put(im, x, y, ring)
            else:
                _put(im, x, y, face)
    # 高光弧（左上）
    for (x, y) in [(4, 5), (5, 4), (6, 4), (4, 6)]:
        _put(im, x, y, ring_hi)
    for (x, y) in [(7, 7), (8, 7), (7, 8), (8, 8)]:
        _put(im, x, y, face_hi)
    # 右下暗档
    for (x, y) in [(11, 12), (12, 11), (10, 12)]:
        _put(im, x, y, ring_d)
    return im


def make_dicing_tape():
    """划片胶带卷：蓝色环形卷 + 左侧高光。"""
    im = _blank()
    for y in range(3, 13):
        for x in range(3, 13):
            is_edge = y in (3, 12) or x in (3, 12)
            in_hole = 6 <= x <= 9 and 5 <= y <= 10
            if in_hole:
                continue
            _put(im, x, y, TAPE_D if is_edge else TAPE)
    for y in range(5, 11):
        _put(im, 4, y, TAPE_HI)
    for x in range(5, 11):
        _put(im, x, 4, TAPE_HI)
    return im


def make_die():
    im = _blank()
    for y in range(5, 12):
        for x in range(4, 12):
            is_edge = y in (5, 11) or x in (4, 11)
            _put(im, x, y, FRAME if is_edge else WAFER)
    for x in range(5, 11):
        _put(im, x, 8, ETCH)
    for y in range(6, 10):
        _put(im, 8, y, ETCH)
    # 底部金触点：两块 2x2（连续，不留孤立像素）
    _box(im, 5, 12, 6, 13, GOLD)
    _box(im, 9, 12, 10, 13, GOLD)
    return im


def _lead_frame(im):
    for y in range(4, 13):
        for x in (2, 3, 12, 13):
            _put(im, x, y, GOLD)
    for x in range(2, 14):
        _put(im, x, 4, GOLD)
        _put(im, x, 12, GOLD)


def make_die_attached():
    im = _blank()
    _lead_frame(im)
    for y in range(6, 12):
        for x in range(4, 12):
            is_edge = y in (6, 11) or x in (4, 11)
            _put(im, x, y, FRAME if is_edge else WAFER)
    _box(im, 7, 8, 9, 9, WAFER_HI)
    return im


def make_bonded_die():
    im = make_die_attached()
    # 两根金线从裸片顶部斜拉到框架
    for (x, y) in [(5, 5), (4, 5), (10, 5), (11, 5), (5, 4), (10, 4)]:
        _put(im, x, y, GOLD_HI)
    return im


def make_molded_chip():
    im = _blank()
    for y in range(4, 12):
        for x in range(3, 13):
            is_edge = y in (4, 11) or x in (3, 12)
            _put(im, x, y, MOLD_D if is_edge else MOLD)
    # 塑封体顶面高光 + 中央凹点
    for x in range(5, 11):
        _put(im, x, 5, MOLD_HI)
    _box(im, 7, 7, 8, 8, MOLD_HI)
    # 两侧引脚（4 对，每根 2px 宽成段）
    for y in (5, 7, 9, 10):
        _put(im, 1, y, GOLD)
        _put(im, 2, y, GOLD)
        _put(im, 13, y, GOLD)
        _put(im, 14, y, GOLD)
    return im


def make_defective_chip():
    im = make_molded_chip()
    for i in range(6):
        _put(im, 5 + i, 5 + i, DEFECT)
    _put(im, 5, 5, DEFECT_HI)
    return im


def make_molding_compound():
    return make_powder(MOLD_HI, (146, 144, 140), MOLD)


def make_control_pcb():
    """控制电路板（2026-12-28 改绘）：绿板 + 金走线 + 银罐谐振器 + 金焊盘 + 中央芯片。

    7 色（≤ 238 逐通道）：PCB_GREEN_D / PCB_GREEN / GOLD / 金高光 /
    银罐 / 银罐高光 / 芯片暗档。每个色块成段成对，无孤立像素。
    """
    gold_hi = (232, 202, 122)
    silver = (168, 176, 184)
    silver_hi = (222, 230, 238)
    chip = (38, 35, 31)
    im = _blank()
    for y in range(3, 13):
        for x in range(2, 14):
            is_edge = y in (3, 12) or x in (2, 13)
            _put(im, x, y, PCB_GREEN_D if is_edge else PCB_GREEN)
    # 金色走线（连续成段：顶部一行 + 右侧竖线 + 中段短线）
    for x in range(4, 11):
        _put(im, x, 4, GOLD)
    for y in range(4, 8):
        _put(im, 10, y, GOLD)
    for x in range(8, 11):
        _put(im, x, 7, GOLD)
    for x in range(6, 10):
        _put(im, x, 10, GOLD)
    # 金焊盘（两块 2×2）
    _box(im, 4, 10, 5, 11, gold_hi)
    _box(im, 11, 6, 12, 7, gold_hi)
    # 银罐谐振器（3×2 机身 + 2×1 高光）
    _box(im, 5, 5, 7, 6, silver)
    _box(im, 5, 5, 6, 5, silver_hi)
    # 中央芯片（2×2 暗档）
    _box(im, 6, 8, 7, 9, chip)
    return im


def make_control_module(tier):
    """机器控制模块：深色基板 + 金触点 + 发光核心 + 档位条。"""
    im = _blank()
    for y in range(3, 12):
        for x in range(2, 14):
            is_edge = y in (3, 11) or x in (2, 13)
            _put(im, x, y, FRAME if is_edge else FRAME_L)
    # 底部金触点：三块 2x2 焊盘（连续，不留孤立像素）
    for x0 in (3, 6, 9):
        _box(im, x0, 12, x0 + 1, 13, GOLD)
    # 发光核心
    _box(im, 6, 6, 9, 9, QUANTUM_D)
    _box(im, 7, 7, 8, 8, QUANTUM_HI)
    # 档位条：右上角，长度 tier+1、2px 高（成段）
    for i in range(tier + 1):
        _put(im, 9 + i, 4, GOLD_HI)
        _put(im, 9 + i, 5, GOLD_HI)
    # 两侧引线：2px 连续小段
    _box(im, 3, 6, 4, 6, GOLD_D)
    _box(im, 3, 8, 4, 8, GOLD_D)
    _box(im, 11, 6, 12, 6, GOLD_D)
    _box(im, 11, 8, 12, 8, GOLD_D)
    return im


def make_quantum_control_core():
    im = _blank()
    rows = ((2, 6, 9), (3, 5, 10), (4, 4, 11), (5, 3, 12),
            (6, 3, 12), (7, 2, 13), (8, 2, 13), (9, 3, 12),
            (10, 3, 12), (11, 4, 11), (12, 5, 10), (13, 6, 9))
    for y, x0, x1 in rows:
        _box(im, x0, y, x1, y, FRAME)
    # 金环
    for (x, y) in [(7, 5), (8, 5), (7, 10), (8, 10),
                   (4, 7), (4, 8), (11, 7), (11, 8)]:
        _put(im, x, y, GOLD)
    _box(im, 6, 6, 9, 9, QUANTUM_D)
    _box(im, 7, 7, 8, 8, QUANTUM_HI)
    return im


def make_shield_module():
    """盾形自检/护盾控制模块：蓝盾 + 中心青核。"""
    im = _blank()
    rows = ((3, 5, 10), (4, 4, 11), (5, 3, 12), (6, 3, 12),
            (7, 3, 12), (8, 3, 12), (9, 4, 11), (10, 5, 10),
            (11, 6, 9), (12, 7, 8))
    for y, x0, x1 in rows:
        for x in range(x0, x1 + 1):
            edge = x in (x0, x1)
            _put(im, x, y, SHIELD_D if edge else SHIELD)
    _box(im, 7, 6, 8, 8, QUANTUM_D)
    _box(im, 7, 7, 8, 7, QUANTUM_HI)
    _box(im, 5, 4, 7, 4, SHIELD_HI)
    return im


def make_quest_core():
    """任务指挥核心：深板 + 绿宝石核 + 金走线。"""
    im = _blank()
    for y in range(3, 12):
        for x in range(3, 13):
            is_edge = y in (3, 11) or x in (3, 12)
            _put(im, x, y, FRAME if is_edge else FRAME_L)
    for x in (4, 5, 6):
        _put(im, x, 4, GOLD_D)
    for y in (4, 5, 6):
        _put(im, 4, y, GOLD_D)
    _box(im, 6, 6, 10, 10, EMERALD_D)
    _box(im, 7, 7, 9, 9, EMERALD)
    _box(im, 7, 7, 8, 8, EMERALD_HI)
    return im


# ── 2026-11-23 30-B3 剩余：贵金属精矿 + 基岩-金复合体 ──────────────────
# 精矿：低矮颗粒堆（红石粉/萤石粉口径），暗底 + 暖灰亮顶，金属感靠色相不靠描边。
# 3 色成对放置（同渣/尾矿画法），保证孤立像素率落在限内。
PRECIOUS_CONC_PAL = ((40, 36, 30), (72, 64, 50), (112, 100, 76))

# 复合体：基岩黑 + 金纹，2~3 色 + 1px 暗边；近白 0，金纹为连通 2px 线，无孤立点。
BEDROCK_EDGE = (26, 24, 22)          # 1px 暗边（近黑，不纯黑）
BEDROCK_DARK = (48, 44, 41)          # 底端暗面
BEDROCK_MID = (70, 66, 62)           # 正面
BEDROCK_TOP = (92, 88, 82)           # 顶面受光
PM_GOLD = (198, 150, 52)             # 金纹本体（不另加高光，避免复制亮线）


def make_precious_concentrate():
    """贵金属精矿：暗暖灰颗粒堆（3 色成对，高光/散粒按 seed 定位）。"""
    return make_slag_powder(PRECIOUS_CONC_PAL, 708, 6)


def make_bedrock_gold_composite():
    """基岩-金复合体：基岩黑底 + 一条贯通的连通金纹（2px 宽）。

    轮廓为圆角厚板（区别于锭的斜长条），顶面/正面/底端三档基岩色，
    外圈 1px 暗边；金纹从顶面折入正面，2px 宽、4 连通，无孤立像素。
    """
    spans = {
        3: (6, 9), 4: (4, 11), 5: (3, 12),
        6: (2, 13), 7: (2, 13), 8: (2, 13), 9: (2, 13),
        10: (2, 13), 11: (2, 13), 12: (3, 12), 13: (5, 10),
    }
    mask = set()
    for y, (x0, x1) in spans.items():
        for x in range(x0, x1 + 1):
            mask.add((x, y))
    rim = set()
    for (x, y) in mask:
        if any((x + dx, y + dy) not in mask
               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            rim.add((x, y))

    # 连通金纹（12px，一整条 4 连通），纯一色、不叠复制高光。
    gold = {(8, 4), (9, 4), (9, 5),          # 顶面
            (9, 6), (8, 6), (8, 7), (9, 7),   # 折入正面
            (8, 8), (7, 8), (7, 9), (8, 9)}

    im = _blank()
    for (x, y) in mask:
        if (x, y) in rim:
            c = BEDROCK_EDGE
        elif y <= 5:
            c = BEDROCK_TOP
        elif y >= 12:
            c = BEDROCK_DARK
        else:
            c = BEDROCK_MID
        _put(im, x, y, c)
    for (x, y) in gold:
        if (x, y) in mask and (x, y) not in rim:
            _put(im, x, y, PM_GOLD)
    return im


# ══════════════════════════════════════════════════════════════════════
# 清单
# ══════════════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════
#  2026-12-30 金属类物品立体化：3D 透视网格件（引线框架 / 靶材 / 机床零件 8 件）
#  逐格 ASCII 角色网格，'.' 透明；新批次网格走 `_put238`，逐通道 ≤238。
#  引线框架 / 靶材 / 主轴坯 / 滚珠丝杠仍与 预览/金属类物品贴图-20261230/proposed 一致。
#  2026-12-30 晚（用户选 ③）：6 把加工刀具全部还原旧版 —— 行/色板从
#  预览/金属类物品贴图-20261230/before/<id>.png（权威旧版）反填，clamp238=False
#  保留旧版 255/247 亮档；只恢复这 6 把刀具，同批非刀具件不动。
# ══════════════════════════════════════════════════════════════════════
def make_grid_image(rows, mapping, clamp238=True):
    """逐格画 16×16 网格；clamp238=False 时按旧版色板原样写入（不收敛 >238 亮档）。"""
    assert len(rows) == 16, len(rows)
    im = _blank()
    for y, row in enumerate(rows):
        assert len(row) == 16, (y, row)
        for x, ch in enumerate(row):
            if ch != ".":
                if clamp238:
                    _put238(im, x, y, mapping[ch])
                else:
                    _put(im, x, y, mapping[ch])
    return im


# 引线框架 lead_frame：斜放长方形金属框（2px 框条 + 内孔透明；上左受光、下右暗面/暗边）
LEAD_FRAME_ROWS = [
    "................", "................", "..........h.....",
    ".......ghhhd....", "....gggggcddk...", ".gggggcc..cdkk..",
    "ggggc.....ccddk.", ".gggc..cccddkk..", "..gggccddkk.....",
    "...gggkk........", "....g...........", "................",
    "................", "................", "................",
    "................",
]
LEAD_FRAME_PAL = {
    "k": (42, 26, 12), "d": (158, 105, 71), "c": (206, 160, 90),
    "g": (238, 235, 140), "h": (238, 238, 192),
}

# 靶材 chromium_target / chromium_oxide_target：斜放圆盘 3D 透视
TARGET_ROWS = [
    "................", "................", "....ddmmmmdd....",
    "..dmmmmmmmmmmd..", ".dmmmmmmmmmmmmd.", ".dmmmmmhhmmmmmd.",
    ".dmmmmmhhmmmmmd.", ".dmmmmmmmmmmmmd.", ".sdmmmmmmmmmmdd.",
    ".sssddmmmmddddd.", ".essssssssdddde.", "..esssssssddde..",
    "....ssssssdd....", "................", "................",
    "................",
]
TARGET_PAL_CR = {
    "e": (88, 94, 100), "d": (120, 126, 132), "s": (156, 162, 168),
    "m": (196, 200, 204), "h": (232, 236, 238),
}
TARGET_PAL_CO = {
    "e": (30, 60, 42), "d": (44, 88, 62), "s": (58, 110, 79),
    "m": (72, 132, 96), "h": (146, 204, 162),
}

# 6 把加工刀具：2026-12-30 晚用户选 ③ 全部还原旧版（旧版权威 before PNG 的色彩网格；
# 含 #ffeb8c/#f7cb6c 旧亮档，clamp238=False 原样写入，保持与 before 逐像素/逐字节一致）。
DRILL_BIT_ROWS = [
    "................", ".....kkkk.......", ".....k11k.......",
    ".....kgck.......", "....kk11kk......", "....k2112k......",
    "....k1221k......", "....k2112k......", "....k1221k......",
    "....k2112k......", "....k1221k......", "....kk11kk......",
    ".....k22k.......", "......kk........", "................",
    "................",
]
DRILL_BIT_PAL = {
    "k": (25, 25, 32), "1": (112, 112, 112), "2": (165, 165, 165),
    "c": (206, 160, 90), "g": (255, 235, 140),
}

MILLING_CUTTER_ROWS = [
    "................", "....kkkkkk......", "....kgydck......",
    "....kycdkk......", "....kkkkkk......", "...kk2222kk.....",
    "...k212212k.....", "...k212212k.....", "...k212212k.....",
    "...k212212k.....", "...k221122k.....", "...k2k2k2kk.....",
    "...kkkkkkkk.....", "................", "................",
    "................",
]
MILLING_CUTTER_PAL = {
    "k": (25, 25, 32), "1": (112, 112, 112), "2": (165, 165, 165),
    "d": (158, 105, 71), "c": (206, 160, 90), "y": (247, 203, 108),
    "g": (255, 235, 140),
}

TURNING_TOOL_ROWS = [
    "................", "................", "................",
    "................", "................", "...kk...........",
    "..kggkkkkkkkkk..", "..kggcc333333k..", "..kggcc222222k..",
    "..kggcc111111k..", "..kkkkkkkkkkkk..", "................",
    "................", "................", "................",
    "................",
]
TURNING_TOOL_PAL = {
    "k": (25, 25, 32), "1": (74, 74, 74), "2": (112, 112, 112),
    "3": (165, 165, 165), "c": (206, 160, 90), "g": (255, 235, 140),
}

TAP_ROWS = [
    "................", ".....AAAAAA.....", ".....ALLLLA.....", ".....AMMDDA.....",
    ".....AMKDDA.....", ".....AAAAAA.....", "......AMKA......", "......AMKA......",
    "......AMKA......", "......AMKA......", "......AMKA......", "......AMKA......",
    "......AMKA......", ".......ADA......", ".......AYA......", ".......ATA......",
]
TAP_PAL = {
    "A": (25, 25, 32), "K": (74, 74, 74), "D": (112, 112, 112),
    "T": (206, 160, 90), "M": (165, 165, 165), "Y": (255, 235, 140),
    "L": (216, 216, 216),
}

BENDING_DIE_ROWS = [
    "................", "....kkkkkk......", "....kgcydk......", "....kkkkkk......",
    "...kk2222kk.....", "...k211112k.....", "...k122221k.....", "....k1221k......",
    ".....k22k.......", "......kk........", "................", "..kkkkkkkkkkkk..",
    "..k112kkkk112k..", "..k1122kk1122k..", "..k1111111112k..", "..kkkkkkkkkkkk..",
]
BENDING_DIE_PAL = {
    "k": (25, 25, 32), "1": (112, 112, 112), "2": (165, 165, 165),
    "d": (158, 105, 71), "c": (206, 160, 90), "y": (247, 203, 108),
    "g": (255, 235, 140),
}

GRINDING_WHEEL_ROWS = [
    "................", "................", ".....kkkkkk.....",
    "....kksssskk....", "...ksGsss4ssk...", "..ksGssssss4sk..",
    "..ksssskkssssk..", "..kssskgcksssk..", "..ks4skccksssk..",
    "..ksGsskkssssk..", "..ksssssGssssk..", "...kssGsss4sk...",
    "....kksssskk....", ".....kkkkkk.....", "................",
    "................",
]
GRINDING_WHEEL_PAL = {
    "k": (25, 25, 32), "G": (53, 53, 53), "s": (94, 94, 94),
    "4": (216, 216, 216), "c": (206, 160, 90), "g": (255, 235, 140),
}

# 旧版还原的 6 把刀具：不参与新批次的 ≤238 收敛（旧亮档 255/247 原样保留），
# 也不计入 gen_fab_items.main() 的新件孤立像素率 0.0664 阈值（旧 grinding_wheel 为 0.0667）。
RESTORED_OLD_TOOL_IDS = frozenset({
    "turning_tool", "milling_cutter", "drill_bit",
    "bending_die", "grinding_wheel", "tap",
})

# 机床件 2 件（非刀具，同批 09:20 立体化保持新版）：各自形状的 3D 立体透视
SPINDLE_BLANK_ROWS = [
    "................", ".....kkkkkk.....", "....k3333322k...",
    "....k3222211k...", "....kkkkkkkkk...", ".....k3321k.....",
    ".....k3321k.....", ".....k3321k.....", ".....k3321k.....",
    ".....k3321k.....", ".....k3321k.....", "....k3333322k...",
    "....k3222211k...", "....k3222211k...", "....kkkkkkkkk...",
    "................",
]
SPINDLE_BLANK_PAL = {
    "k": (25, 25, 32), "1": (74, 74, 74), "2": (112, 112, 112),
    "3": (165, 165, 165),
}

# 7 件机床刀具/零件（id -> (rows, palette)）；6 把刀具已还原旧版，仅 spindle_blank 为新版；
# 2026-12-31 旧机床孤品清理：ball_screw（滚珠丝杠）已注销并删除，不再生成。
# tap 另由 gen_tap.py 共用同一份（旧版网格）
MACHINE_TOOL_GRIDS = {
    "drill_bit": (DRILL_BIT_ROWS, DRILL_BIT_PAL),
    "milling_cutter": (MILLING_CUTTER_ROWS, MILLING_CUTTER_PAL),
    "turning_tool": (TURNING_TOOL_ROWS, TURNING_TOOL_PAL),
    "tap": (TAP_ROWS, TAP_PAL),
    "bending_die": (BENDING_DIE_ROWS, BENDING_DIE_PAL),
    "grinding_wheel": (GRINDING_WHEEL_ROWS, GRINDING_WHEEL_PAL),
    "spindle_blank": (SPINDLE_BLANK_ROWS, SPINDLE_BLANK_PAL),
}


# ══════════════════════════════════════════════════════════════════════
#  2026-12-30 金属类物品立体化：各件色板 / 红石粉轮廓参数（逐像素对齐预览）
# ══════════════════════════════════════════════════════════════════════
# 3 件硅锭（与铬/青铜/铝/特种钢锭同款 make_vanilla_box_ingot 原版铁锭斜放长方体）：
# 全部 style "6"；与 预览/金属类物品贴图-20261230 追加的 3 件硅锭方案逐像素一致
# （沿用各自原 3 色同色相补阶到 6 阶；purified 略偏冷亮以与冶金硅锭区分）。
SILICON_INGOT_PALETTE = (
    (50, 56, 62), (66, 72, 78), (86, 93, 99),
    (106, 114, 120), (141, 150, 158), (176, 186, 194))
PURIFIED_SILICON_INGOT_PALETTE = (
    (52, 60, 68), (66, 74, 84), (86, 96, 106),
    (106, 116, 124), (142, 154, 166), (178, 190, 202))
MONOCRYSTAL_SILICON_INGOT_PALETTE = (
    (56, 62, 68), (78, 86, 92), (100, 110, 118),
    (126, 136, 144), (164, 174, 182), (208, 218, 226))

BOND_WIRE_PAL = (
    (42, 26, 12), (81, 58, 28), (120, 97, 49),
    (160, 140, 75), (199, 186, 99), (238, 234, 119))

QUARTZ_DUST_PAL6 = (
    (166, 164, 156), (180, 178, 170), (195, 193, 185),
    (210, 208, 200), (224, 222, 214), (238, 238, 238))
NAPHTHOQUINONE_PAL6 = (
    (156, 114, 36), (170, 127, 43), (185, 140, 50),
    (214, 166, 64), (226, 190, 92), (238, 214, 120))
CHROMIUM_OXIDE_PAL6 = (
    (44, 88, 62), (58, 110, 79), (72, 132, 96),
    (90, 150, 112), (109, 168, 129), (146, 204, 162))
MOLDING_COMPOUND_PAL6 = (
    (54, 52, 50), (76, 74, 71), (98, 96, 92),
    (110, 108, 104), (122, 120, 116), (146, 144, 140))
PRECIOUS_METAL_CONC_PAL6 = (
    (40, 36, 30), (54, 49, 39), (72, 64, 50),
    (86, 76, 58), (98, 87, 67), (112, 100, 76))
LEACH_RESIDUE_PAL6 = (
    (96, 94, 90), (123, 121, 116), (150, 148, 142),
    (164, 162, 156), (177, 175, 169), (204, 202, 196))
SMELT_SLAG_CASSITERITE_PAL6 = (
    (30, 26, 22), (50, 44, 37), (70, 62, 52),
    (82, 73, 62), (94, 84, 71), (118, 106, 90))
SMELT_SLAG_GALENA_PAL6 = (
    (34, 34, 40), (55, 54, 61), (76, 74, 82),
    (90, 88, 96), (104, 102, 111), (132, 130, 140))
SMELT_SLAG_COBALT_PAL6 = (
    (30, 34, 42), (53, 58, 69), (76, 82, 96),
    (90, 96, 112), (103, 111, 127), (130, 140, 158))
SMELT_SLAG_NICKEL_PAL6 = (
    (32, 36, 32), (54, 59, 52), (76, 82, 72),
    (90, 96, 86), (104, 111, 99), (132, 140, 126))
SMELT_SLAG_MANGANESE_PAL6 = (
    (34, 30, 28), (56, 50, 46), (78, 70, 64),
    (94, 84, 77), (109, 98, 90), (140, 126, 116))


def items():
    out = []

    # ── 上游硅（7 + 手搓链 3） ──────────────────────────────────────
    out += [
        ("purified_silicon_ingot",
         make_vanilla_box_ingot(PURIFIED_SILICON_INGOT_PALETTE, "6")),
        ("monocrystal_silicon_ingot",
         make_vanilla_box_ingot(MONOCRYSTAL_SILICON_INGOT_PALETTE, "6")),
        ("seed_crystal", make_crystal((150, 160, 168), (222, 230, 236),
                                      (92, 100, 108))),
        ("polished_wafer", make_polished_wafer()),
        ("clean_wafer", make_clean_wafer()),
        ("oxidized_wafer", make_oxidized_wafer()),
        ("quartz_dust", make_redstone_powder(QUARTZ_DUST_PAL6, 1)),
        ("high_purity_quartz",
         make_crystal_cluster((206, 202, 190), (246, 244, 236),
                              (146, 142, 132))),
        ("hand_polished_substrate", make_hand_polished_substrate()),
        ("hand_coated_blank", make_hand_coated_blank()),
    ]

    # ── 光刻胶化工（11） ────────────────────────────────────────────
    out += [
        ("coal_tar", make_bottle(COAL_TAR, COAL_TAR_HI, COAL_TAR_D)),
        ("benzene", make_bottle(BENZENE, BENZENE_HI, BENZENE_D)),
        ("phenol", make_bottle(PHENOL, None, PHENOL_D)),
        ("methanol", make_bottle(METHANOL, METHANOL_HI_LO, METHANOL_D)),
        ("formaldehyde", make_bottle(FORMALDEHYDE, FORMALDEHYDE_HI,
                                     FORMALDEHYDE_D)),
        ("naphthalene", make_crystal_cluster(NAPHTHALENE, NAPHTHALENE_HI,
                                             NAPHTHALENE_D)),
        ("naphthoquinone", make_redstone_powder(NAPHTHOQUINONE_PAL6, 0)),
        ("novolak_resin", make_bottle(NOVOLAK, NOVOLAK_HI, NOVOLAK_D)),
        ("ethanol", make_bottle(ETHANOL, None, ETHANOL_D)),
        ("2_ethylhexanol", make_bottle(TWO_EH, TWO_EH_HI, TWO_EH_D)),
        ("toluene", make_bottle(TOLUENE, TOLUENE_HI, TOLUENE_D)),
        ("e_beam_resist", make_bottle(EBEAM_RESIST, EBEAM_RESIST_HI,
                                      EBEAM_RESIST_D)),
    ]

    # ── 掩模基板与铬（17） ──────────────────────────────────────────
    out += [
        ("fused_silica", make_ingot((198, 196, 186), QUARTZ_INGOT_HI,
                                    (144, 142, 134), hi_rows=0,
                                    hi_diag=True)),
        ("fused_silica_substrate", make_plate(GLASS, FRAME)),
        ("cleaned_substrate", make_cleaned_substrate()),
        ("chromite_chunk", make_chunk(CHROMITE, CHROMITE_HI, CHROMITE_D,
                                      CHROME_OXIDE_HI)),
        ("chromium_ingot",
         make_vanilla_box_ingot(INGOT_PALETTES["chromium_ingot"], "6")),
        ("chromium_oxide", make_redstone_powder(CHROMIUM_OXIDE_PAL6, 0)),
        # 2026-12-30 靶材立体化：斜放圆盘 3D 透视（原 3 色 + 派生厚度/暗边 2 色）
        ("chromium_target",
         make_grid_image(TARGET_ROWS, TARGET_PAL_CR)),
        ("chromium_oxide_target",
         make_grid_image(TARGET_ROWS, TARGET_PAL_CO)),
        # 2026-12-30 引线框架立体化：斜放长方形金属框 3D 透视（原 5 色）
        ("lead_frame", make_grid_image(LEAD_FRAME_ROWS, LEAD_FRAME_PAL)),
        ("chromed_substrate", make_chromed_substrate()),
        ("ar_coated_substrate", make_ar_coated_substrate()),
        ("written_mask", make_mask("written")),
        ("developed_mask", make_mask("developed")),
        ("etched_mask", make_mask("etched")),
        ("stripped_mask", make_mask("stripped")),
        ("inspected_mask", make_mask("inspected")),
        ("pellicle", make_pellicle()),
        ("defective_mask", make_mask("defective")),
    ]

    # ── 晶圆新件（6） ──────────────────────────────────────────────
    for tier, key in enumerate(("10um", "6um", "3um", "1um")):
        out.append(("patterned_wafer_" + key, make_patterned_wafer(tier)))
    out += [
        ("passivated_wafer", make_passivated_wafer()),
        ("defective_wafer", make_defective_wafer()),
    ]

    # ── 后道（7） ──────────────────────────────────────────────────
    out += [
        ("dicing_tape", make_dicing_tape()),
        ("diced_die", make_die()),
        ("die_attached", make_die_attached()),
        ("bonded_die", make_bonded_die()),
        ("molded_chip", make_molded_chip()),
        ("defective_chip", make_defective_chip()),
        ("molding_compound", make_redstone_powder(MOLDING_COMPOUND_PAL6, 1)),
        ("bond_wire", make_wire(BOND_WIRE_PAL)),
    ]

    # ── 芯片用途（8） ──────────────────────────────────────────────
    out += [
        ("control_pcb", make_control_pcb()),
    ]
    for tier, key in enumerate(("10um", "6um", "3um", "1um")):
        out.append(("machine_control_module_" + key,
                    make_control_module(tier)))
    out += [
        ("quantum_control_core", make_quantum_control_core()),
        ("self_check_shield_module", make_shield_module()),
        ("quest_command_core", make_quest_core()),
    ]

    # ── 倍矿 A：熔炼渣 / 浸出尾矿（6） ───────────────────────────
    out += [
        ("smelt_slag_cassiterite",
         make_redstone_powder(SMELT_SLAG_CASSITERITE_PAL6, 2)),
        ("smelt_slag_galena",
         make_redstone_powder(SMELT_SLAG_GALENA_PAL6, 0)),
        ("smelt_slag_nickel",
         make_redstone_powder(SMELT_SLAG_NICKEL_PAL6, 2)),
        ("smelt_slag_manganese",
         make_redstone_powder(SMELT_SLAG_MANGANESE_PAL6, 0)),
        ("smelt_slag_cobalt",
         make_redstone_powder(SMELT_SLAG_COBALT_PAL6, 1)),
        ("leach_residue", make_redstone_powder(LEACH_RESIDUE_PAL6, 1)),
    ]

    # ── 30-B3 剩余：贵金属链 + 基岩-金复合体（6） ───────────────────
    out += [
        ("precious_metal_concentrate",
         make_redstone_powder(PRECIOUS_METAL_CONC_PAL6, 2)),
        # 2026-12-30 金属锭最新立体化：19 件原版风金属锭统一改原版 iron_ingot
        # 斜放长方体透视（make_vanilla_box_ingot style 6），沿用原 6 阶配色。
        ("platinum_ingot",
         make_vanilla_box_ingot(INGOT_PALETTES["platinum_ingot"], "6")),
        ("palladium_ingot",
         make_vanilla_box_ingot(INGOT_PALETTES["palladium_ingot"], "6")),
        ("rhodium_ingot",
         make_vanilla_box_ingot(INGOT_PALETTES["rhodium_ingot"], "6")),
        ("iridium_ingot",
         make_vanilla_box_ingot(INGOT_PALETTES["iridium_ingot"], "6")),
        ("bedrock_gold_composite", make_bedrock_gold_composite()),
    ]

    # ── 2026-12-30 机床刀具 / 零件 7 件（3D 透视网格；2026-12-31 起去掉 ball_screw）──────
    # 6 把刀具按用户选 ③ 还原旧版（clamp238=False 保留旧亮档）；spindle_blank 保持新版。
    for _tid, (_rows, _pal) in MACHINE_TOOL_GRIDS.items():
        out.append((_tid, make_grid_image(
            _rows, _pal, clamp238=_tid not in RESTORED_OLD_TOOL_IDS)))

    # 去重自检
    seen = set()
    for iid, _im in out:
        if iid in seen:
            raise SystemExit("重复 id：%s" % iid)
        seen.add(iid)
    return out


_WRITES = 0


def _write_if_changed(path, data):
    """幂等写：内容逐字节相同则 0 写入（保证重跑 0 写入）。"""
    global _WRITES
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)
    _WRITES += 1
    return True


def write_model(item_id):
    p = os.path.join(ITEM_MODEL, item_id + ".json")
    text = json.dumps({
        # 既有手写/迁移模型用 minecraft:item/generated，保持原字节不动
        "parent": ("minecraft:item/generated"
                   if item_id in ("bond_wire", "lead_frame")
                   or item_id in MACHINE_TOOL_GRIDS
                   else "item/generated"),
        "textures": {"layer0": "unit_operations:item/" + item_id},
    }, indent=2) + "\n"
    _write_if_changed(p, text.encode("utf-8"))
    return p


def save(img, item_id):
    p = os.path.join(ITEM_TEX, item_id + ".png")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    _write_if_changed(p, buf.getvalue())
    return p


def rel_of(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def load_manifest(path):
    try:
        with open(path, encoding="utf-8") as fp:
            return set(json.load(fp).get("files", []))
    except (OSError, ValueError):
        return set()


def write_manifest(path, produced):
    text = json.dumps({"generator": "gen_fab_items.py",
                       "files": sorted(produced)},
                      indent=2, ensure_ascii=False) + "\n"
    _write_if_changed(path, text.encode("utf-8"))


def prune_manifest(old, produced):
    roots = ("src/main/resources/assets/unit_operations/textures/item/",
             "src/main/resources/assets/unit_operations/models/item/")
    removed = []
    for rel in sorted(old - produced):
        if not rel.startswith(roots):
            continue
        p = os.path.join(ROOT, *rel.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            removed.append(rel)
    return removed


def main():
    os.makedirs(ITEM_TEX, exist_ok=True)
    os.makedirs(ITEM_MODEL, exist_ok=True)

    all_items = items()
    produced = set()
    print("芯片链物品族生成（孤立像素率上限 0.0664）：")
    worst = 0.0
    legacy_iso = []
    for iid, im in all_items:
        produced.add(rel_of(write_model(iid)))
        produced.add(rel_of(save(im, iid)))
        m = L.metrics(im)
        is_legacy = iid in RESTORED_OLD_TOOL_IDS
        if is_legacy:
            legacy_iso.append((iid, m["iso"]))
        else:
            worst = max(worst, m["iso"])
        print("  %-30s iso=%.4f 用色=%2d 暗占比=%.3f%s"
              % (iid, m["iso"], m["unique"], m["dark"],
                 "  （旧版还原，不计新件阈值）" if is_legacy
                 else ("  ★超限" if m["iso"] > 0.0664 else "")))

    print("共 %d 件；非旧版还原件最大孤立像素率 = %.4f" % (len(all_items), worst))
    if legacy_iso:
        print("旧版还原刀具 %d 件保留旧像素（不计 0.0664 新件阈值）：%s"
              % (len(legacy_iso), "、".join("%s=%.4f" % x for x in legacy_iso)))
    if worst > 0.0664:
        raise SystemExit("孤立像素率超限（> 0.0664）")

    removed = prune_manifest(load_manifest(MANIFEST), produced)
    write_manifest(MANIFEST, produced)
    if removed:
        print("清理上次残留 %d 个：%s" % (len(removed), ", ".join(removed)))
    print("  清单 -> %s（%d 个文件）"
          % (os.path.relpath(MANIFEST, ROOT).replace("\\", "/"),
             len(produced)))
    print("  written    : %d files (内容相同则跳过)" % _WRITES)
    print("OK -> %s" % os.path.relpath(ITEM_TEX, ROOT).replace("\\", "/"))


if __name__ == "__main__":
    main()
