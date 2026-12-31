#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
O1 矿石样张生成器（2026-11-22）
================================================

2026-11-23 扩展（30-B1 稀土矿脉）：同一条链路补产 **2 张稀土 C 贴图**
（独居石 / 氟碳铈矿）以及它们的**模型 / blockstate / 物品模型 / 掉落表**。
稀土的两组世界生成 JSON、替换标签、群系标签、工具标签与 lang 仍由数据包 /
lang 直接落盘（O1 同款：本脚本从不写 worldgen / 标签 / lang）。

产**设计预览美术资产** + 本轮 C 方案的 12 张游戏矿石贴图：

  预览/矿石-资产/<ore>-C.png        12 张 C 方块（自绘母岩 + 逐矿特征矿点）
  预览/矿石-资产/<ore>-A.png        3 张历史 A 方块（原版/Create 宿主底 + 自绘矿点）
  预览/矿石-资产/<ore>-B.png        3 张历史 B 方块（全自绘母岩 + 同一套矿点）
  预览/矿石-资产/item/<id>.png      29 个产物图标（粗矿/精矿/粒/锭/粉等）
  预览/矿石-资产/ore-items-29x8.png 29 张 8× 并排证据图（带 id）
  预览/矿石-资产/ore-ingots-vs-vanilla-8x.png
                                    原版 iron/gold/copper 锭 + 11 件我方锭
  预览/矿石-资产/*.png              其余证据图（C 8×/平铺/对照/等轴测）
  预览/矿石-资产/report.md          指标与结论
  预览/矿石-资产/manifest.json      md5 清单（幂等自证）
  src/main/resources/assets/unit_operations/textures/block/<ore>.png
                                    O1 12 张游戏方块贴图，与预览 C 逐字节相同
  src/main/resources/assets/unit_operations/textures/item/<id>.png
                                    29 张游戏物品贴图，与预览 item 逐字节相同

🔴 30-B1 稀土（2026-11-23）—— 同源写盘：
  预览/矿石-资产/<id>-C.png        2 张（独居石 / 氟碳铈矿）
  预览/矿石-资产/ore-RE-*.png      稀土证据图（8× / 平铺 / 等轴测 / 与母岩并排）
  textures/block/<id>.png          2 张，与预览 C 逐字节相同
  assets/unit_operations/models/block/<id>.json      cube_all + 自身贴图
  assets/unit_operations/blockstates/<id>.json       单变体 ""
  assets/unit_operations/models/item/<id>.json       继承方块模型
  data/unit_operations/loot_table/blocks/<id>.json   掉自身 + survives_explosion
  🔴 这 4 类 JSON 只写 monazite / bastnasite 两个 id；O1 的 12 组模型等是历史
     手写落盘，本脚本**不回写**，避免 O1 资产被顺带改版。

🔴 30-B2 精制矿（2026-11-23；2026-12-30 六件改 A 方案）—— 同源写盘：
  预览/矿石-资产/item/<id>.png     12 件（4 粉状 + 6 精矿块 A + 2 旧碎块，见 REFINED_ORDER）
  预览/矿石-资产/ore-refined-12x8.png  12 件 8× 证据图
  textures/item/<id>.png           12 张，与预览逐字节相同
  models/item/<id>.json            12 个 item/generated + 自身图标
  🔴 不写方块 / 掉落 / lang：精制矿是纯物品层。
  🔴 2026-12-30：用户确认「精制矿主推 A 就可以」→ 仅 refined_nickel /
     refined_wolframite / refined_ilmenite / refined_manganese / refined_cobalt /
     refined_molybdenite 6 件换成「精矿块 + 伴粒」A 方案（8 阶色板 + 手绘 runs，
     逐像素来自确认稿 预览/精制矿物品贴图-20261230/candidates/<id>_A.png）；
     refined_cassiterite / refined_galena 用户未确认 → 仍走旧 make_refined_chunk；
     4 件粉状（REFINED_POWDER）仍走 make_refined_powder，不动。

🔴 写口：预览/矿石-资产/ + 上述 O1 12 + 稀土 2 张 textures/block + 29 张
   textures/item + 12 张精制矿 textures/item + 稀土 2×4 个 JSON
   （模型 / blockstate / 物品模型 / 掉落）+ 精制矿 12 个物品模型。
   不写 lang、Java、worldgen、标签、配方。
🔴 确定性：没有 random；噪声/矿点位置全部走 gen_rock_assets 的整数哈希。
   稀土 2 张各用独立母岩 seed / 矿点 seed（6151/6153、8161/8163），与 O1 错开。
🔴 幂等：连跑两次 PNG/JSON 逐字节相同；manifest 会比对 md5（含稀土 2×4 JSON）。
🔴 用法（工程根目录）：
      python 工具/gen_ore_samples.py
"""

import hashlib
import io
import json
import os
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "预览", "矿石-资产")
ITEM_OUT = os.path.join(OUT, "item")
MANIFEST = os.path.join(OUT, "manifest.json")

sys.path.insert(0, HERE)
import gen_rock_assets as R          # noqa: E402  （只借噪声/校验/证据图工具）
import gen_fab_items as F            # noqa: E402  （只借锭/粉画法）
import gen_litho_process_assets as L  # noqa: E402  （_blank/_put/metrics）

_blank = L._blank
_put = L._put
metrics = L.metrics

VANILLA_JAR = R.VANILLA_JAR
CREATE_JAR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

ORES = ("cassiterite", "galena", "fluorite")

HOST_TEXTURE = {
    "cassiterite": ("vanilla", "granite"),
    "galena": ("vanilla", "deepslate"),
    "fluorite": ("create", "limestone"),
}

# B 母岩：7 个同族色阶 + gen_rock_assets 的周期噪声（wrap 安全、无外框）
SEVEN_W = [0.07, 0.12, 0.19, 0.20, 0.18, 0.14, 0.10]

B_PAL = {
    # 暖灰粉花岗岩
    "cassiterite": [(108, 92, 86), (122, 105, 99), (135, 118, 111),
                    (149, 131, 124), (163, 144, 137), (176, 157, 149),
                    (190, 170, 162)],
    # 冷深灰深板岩
    "galena": [(38, 40, 44), (47, 49, 54), (56, 59, 63), (65, 68, 73),
               (74, 77, 83), (83, 87, 92), (92, 96, 102)],
    # 暖浅灰石灰岩
    "fluorite": [(126, 120, 108), (139, 133, 121), (152, 146, 134),
                 (165, 159, 147), (178, 172, 160), (191, 185, 173),
                 (204, 198, 186)],
}

# 每块独立种子（与矿点种子分开）；已验证全部指标落在原版石头区间。
B_SEED = {"cassiterite": 5301, "galena": 5305, "fluorite": 5309}

# ══════════════════════════════════════════════════════════════════════
#  矿点：色板 + 形状 + 布局
#  同一块矿的 A/B 共用同一份 layout（mask / 色板 / 明暗分面完全一致）。
# ══════════════════════════════════════════════════════════════════════

# 锡石：黑褐 / 暖棕，亮面不超过 (126,100,72)
CASS_PAL = [(38, 28, 22), (60, 44, 32), (88, 66, 46), (116, 92, 66)]
# 方铅矿：铅灰，偏冷的蓝灰（和原版深板岩的中性灰拉开），
# 冷灰亮面不超过 (140,150,162)
GAL_PAL = [(56, 64, 76), (80, 92, 108), (104, 118, 136), (136, 148, 162)]
# 萤石：低饱和紫 / 青；亮面不超过 (150,130,168)
FLUO_PURPLE = [(92, 70, 112), (112, 88, 132), (132, 108, 152)]
FLUO_CYAN = [(76, 118, 110), (100, 142, 132), (124, 164, 154)]

FLUO_CLUSTER_PAL = ("purple", "cyan", "purple", "cyan", "purple", "cyan")

ORE_PAL = {
    "cassiterite": CASS_PAL,
    "galena": GAL_PAL,
    "purple": FLUO_PURPLE,
    "cyan": FLUO_CYAN,
}

# 布局规格：cluster 数量落在 5~7；萤石每簇是 2×2 立方晶。
ORE_PLAN = {
    # 锡石：紧凑粒状（2×2 晶面 + 少量 1~3px 颗粒），不要 1×3 短条
    "cassiterite": (7001, ["cube2", "cube2", "cube2", "cube2", "cube2",
                           "grain", "grain"]),
    "galena": (7101, ["cube2", "cube2", "cube2", "cube2x3", "cube3x2"]),
    "fluorite": (7201, ["cube2"] * 6),
}


def _rot_cells(cells, rot):
    """把形状按 90° 旋转，并把包围盒贴回 (0,0)。tone 跟着格子走。"""
    out = []
    for dx, dy, tone in cells:
        if rot == 0:
            nx, ny = dx, dy
        elif rot == 1:
            nx, ny = -dy, dx
        elif rot == 2:
            nx, ny = -dx, -dy
        else:
            nx, ny = dy, -dx
        out.append((nx, ny, tone))
    min_x = min(p[0] for p in out)
    min_y = min(p[1] for p in out)
    return [(x - min_x, y - min_y, tone) for x, y, tone in out]


def _shape_variants(kind, ntones):
    """返回同一类形状的若干变体；tone 索引对应各自的色板。"""
    if kind == "grain":
        # 🔴 不放 1×3 直线变体：旋转后会在 16px 下读成裂纹/短条。
        return [
            [(0, 0, 1)],
            [(0, 0, 0), (1, 0, 1)],
            [(0, 0, 1), (0, 1, 0)],
            [(0, 0, 1), (1, 0, 2), (0, 1, 0)],
        ]
    if kind == "cube2":
        if ntones >= 4:
            # 左下暗棱 + 右上单像素亮面
            return [[(0, 0, 1), (1, 0, 3), (0, 1, 0), (1, 1, 2)]]
        # 3 色萤石：只剩一个亮面像素
        return [[(0, 0, 1), (1, 0, 2), (0, 1, 0), (1, 1, 1)]]
    if kind == "cube2x3":
        # 左侧整列是暗棱，右上角单像素亮面
        return [[(0, 0, 0), (1, 0, 3), (0, 1, 0), (1, 1, 2),
                 (0, 2, 0), (1, 2, 1)]]
    if kind == "cube3x2":
        # 底行整行是暗棱，右上角单像素亮面
        return [[(0, 0, 1), (1, 0, 2), (2, 0, 3),
                 (0, 1, 0), (1, 1, 0), (2, 1, 0)]]
    raise KeyError(kind)


def build_ore_layout(ore):
    """用整数哈希放置 5~7 个互不相邻的小簇；跨边界的格子取模（wrap 安全）。"""
    seed, plan = ORE_PLAN[ore]
    clusters = []
    occupied = set()
    tries = 0
    while len(clusters) < len(plan) and tries < 4000:
        tries += 1
        ax = int(R._hash01(tries, 1, seed) * 16)
        ay = int(R._hash01(tries, 2, seed) * 16)
        kind = plan[len(clusters)]
        variants = _shape_variants(kind, 3 if ore == "fluorite" else 4)
        variant = variants[int(R._hash01(tries, 3, seed) * len(variants))
                           % len(variants)]
        rot = int(R._hash01(tries, 4, seed) * 4)
        cells = [((ax + dx) % 16, (ay + dy) % 16, tone)
                 for dx, dy, tone in _rot_cells(variant, rot)]
        # 与已有簇至少隔 1px，避免连成大色块；取模保证跨边界也不重叠。
        ok = True
        for x, y, _tone in cells:
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    if ((x + ox) % 16, (y + oy) % 16) in occupied:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        for x, y, _tone in cells:
            occupied.add((x, y))
        pal_key = (FLUO_CLUSTER_PAL[len(clusters)]
                   if ore == "fluorite" else ore)
        clusters.append({"pal": pal_key, "cells": cells})
    if len(clusters) != len(plan):
        raise AssertionError("%s 矿点布局只放到 %d/%d 簇"
                             % (ore, len(clusters), len(plan)))
    return clusters


def apply_ore(base, clusters):
    """把矿点压到母岩上；返回 (image, mask, tone_map)。"""
    im = base.copy()
    px = im.load()
    mask = set()
    tone_map = {}
    for cluster in clusters:
        pal = ORE_PAL[cluster["pal"]]
        for x, y, tone in cluster["cells"]:
            px[x, y] = pal[tone] + (255,)
            mask.add((x, y))
            tone_map[(x, y)] = (cluster["pal"], tone)
    return im, mask, tone_map


# ══════════════════════════════════════════════════════════════════════
#  母岩：A 读 jar（只读）；B 用 R1 周期噪声自绘
# ══════════════════════════════════════════════════════════════════════

def load_host_base(ore):
    kind, name = HOST_TEXTURE[ore]
    if kind == "vanilla":
        im = R.load_vanilla(name)
        if im is None:
            raise SystemExit("读不到原版宿主石 %s" % name)
        return im
    with zipfile.ZipFile(CREATE_JAR) as zf:
        data = zf.read(
            "assets/create/textures/block/palettes/stone_types/%s.png" % name)
    return Image.open(io.BytesIO(data)).convert("RGBA")


def make_b_base(ore):
    idx = R._natural(B_SEED[ore], SEVEN_W)
    return R._indices_to_image(idx, B_PAL[ore])


# ══════════════════════════════════════════════════════════════════════
#  C 方案：12 张世界生成矿石（自绘母岩 + 矿物特征矿点）
#
#  用户 2026-11-22：「矿石可以适当参考原版，但你自己别局限住。」
#  - 母岩：R1 天然石语言（7 同族色阶、1–2px 不规则颗粒、无统一外框、
#    wrap 安全），用 gen_rock_assets._natural 自绘；不复制原版底图。
#  - 矿点：按 texture.pattern 逐矿单独画（granular / cubic / prismatic /
#    tabular / metallic / earthy / dendritic），不共用同一段高光。
#  - 色板取自 工具/ore_design.json 的 texture.palette；萤石交替 altPalette。
#  - 每张独立母岩 seed 与矿点 seed；形状跨边界取模 ⇒ 平铺无十字接缝。
#  - 12 张 C 贴图同源写入游戏 textures/block/（逐字节相同）。
# ══════════════════════════════════════════════════════════════════════

# C 波次 12 个 id（世界生成；加工产物不在本轮）
ORE_IDS = ("cassiterite", "galena", "fluorite", "pyrite", "borax", "apatite",
           "nickel", "wolframite", "ilmenite", "manganese", "cobalt",
           "molybdenite")

GAME_TEX_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                            "unit_operations", "textures", "block")
GAME_ITEM_TEX_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                                 "unit_operations", "textures", "item")

# 5 个 host 的 7 阶同族色板（R1 天然石语言，最高阶 L<=0.83）
HOST_PAL = {
    # 沿用历史 B 母岩的三组色板
    "granite": B_PAL["cassiterite"],
    "deepslate": B_PAL["galena"],
    "limestone": B_PAL["fluorite"],
    # 砂岩：暖沙色，整体压暗一档，让硼砂的白灰晶簇在明度上仍能分开
    "sandstone": [(122, 102, 70), (138, 116, 80), (152, 128, 90),
                  (166, 141, 100), (180, 154, 112), (192, 166, 122),
                  (202, 176, 132)],
    # 石头：中性冷灰，和 R1 石英岩（偏暖）拉开
    "stone": [(104, 104, 106), (116, 116, 118), (128, 128, 130),
              (140, 140, 142), (152, 152, 154), (164, 164, 166),
              (174, 174, 176)],
}

# 每种 host 的噪声档位（只调参数，不换画法）
HOST_NOISE = {
    "granite": dict(fine=0.30, gain=1.90),           # 粗粒花岗，接近原版颗粒度
    "deepslate": dict(fine=0.32, gain=1.85),         # 深色 + 1px 细粒，压大色块
    "limestone": dict(low_px=5, low_py=4, fine=0.26,
                      gain=1.85),                    # 柔和团块 + 细粒
    "sandstone": dict(low_px=6, low_py=3, fine=0.28,
                      gain=1.90),                    # 轻微横向团块 + 细粒
    "stone": dict(fine=0.26, gain=1.85),             # 中性
}

# 每张独立母岩 seed（与 B_SEED、矿点 seed 都不重叠）
C_HOST_SEED = {
    "cassiterite": 6101, "galena": 6103, "fluorite": 6107, "pyrite": 6109,
    "borax": 6113, "apatite": 6119, "nickel": 6121, "wolframite": 6123,
    "ilmenite": 6127, "manganese": 6129, "cobalt": 6131,
    "molybdenite": 6133,
}

# 每张独立矿点 seed（与 A/B 的 7001/7101/7201 分开）
C_ORE_SEED = {
    "cassiterite": 8101, "galena": 8105, "fluorite": 8109, "pyrite": 8113,
    "borax": 8117, "apatite": 8121, "nickel": 8125, "wolframite": 8129,
    "ilmenite": 8133, "manganese": 8137, "cobalt": 8141,
    "molybdenite": 8145,
}

# 1px 散粒/树枝不需要 1px 留白，否则 16×16 放不下 6 簇
C_GAP = {"ilmenite": 0, "manganese": 0}

# 跨边界规则：形状用取模越过图边；若某条边的矿点像素没有在对边同一坐标
# 出现（半截矿点），该锚点直接拒绝，避免 2×2 平铺出现被切断的十字接缝。
def _seam_pair_ok(cells):
    """左右/上下边的矿点行（列）必须成对，杜绝半截矿点。"""
    left = {y for x, y, _t in cells if x == 0}
    right = {y for x, y, _t in cells if x == 15}
    if left != right:
        return False
    top = {x for x, y, _t in cells if y == 0}
    bottom = {x for x, y, _t in cells if y == 15}
    return top == bottom

DESIGN_PATH = os.path.join(HERE, "ore_design.json")
RARE_DESIGN_PATH = os.path.join(HERE, "phase30b_rare_earth_design.json")

# 30-B1 稀土：2 个 id；数值权威是 phase30b_rare_earth_design.json。
# 母岩沿用 HOST_PAL 的 granite / limestone（与 O1 同语言），不新开色板。
RARE_IDS = ("monazite", "bastnasite")
# 独立母岩 seed / 矿点 seed（与 O1 的 6101..6133 / 8101..8145 都不重叠）
RARE_HOST_SEED = {"monazite": 6151, "bastnasite": 6153}
RARE_ORE_SEED = {"monazite": 8161, "bastnasite": 8163}

# 桌面侧的四类 JSON 落点（只写稀土 2 个 id；见模块 docstring 的写口说明）
GAME_MODEL_BLOCK_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                                    "unit_operations", "models", "block")
GAME_MODEL_ITEM_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                                   "unit_operations", "models", "item")
GAME_BLOCKSTATE_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                                   "unit_operations", "blockstates")
DATA_LOOT_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                             "unit_operations", "loot_table", "blocks")


def load_ore_design(path):
    with open(path, encoding="utf-8") as fp:
        data = json.load(fp)
    return {rec["id"]: rec for rec in data["ores"]}


DESIGN = load_ore_design(DESIGN_PATH)
RARE_DESIGN = load_ore_design(RARE_DESIGN_PATH)


def build_c_spec(ids, design, host_seeds, ore_seeds, gaps, source_name):
    spec = {}
    for oid in ids:
        if oid not in design:
            raise SystemExit("%s 缺少 %s" % (source_name, oid))
        t = design[oid]["texture"]
        host = t["host"]
        if host not in HOST_PAL:
            raise SystemExit("%s 的 host %r 没有自绘色板" % (oid, host))
        pal = tuple(tuple(c) for c in t["palette"])
        alt = (tuple(tuple(c) for c in t["altPalette"])
               if t.get("altPalette") else None)
        clusters = int(t["clusters"])
        if not 4 <= clusters <= 6:
            raise SystemExit("%s 簇数 %d 不在 4~6" % (oid, clusters))
        spec[oid] = {
            "host": host,
            "pattern": t["pattern"],
            "palette": pal,
            "alt": alt,
            "clusters": clusters,
            "host_seed": host_seeds[oid],
            "seed": ore_seeds[oid],
            "gap": gaps.get(oid, 1),
        }
    return spec


C_SPEC = build_c_spec(ORE_IDS, DESIGN, C_HOST_SEED, C_ORE_SEED, C_GAP,
                      "ore_design.json")
RE_SPEC = build_c_spec(RARE_IDS, RARE_DESIGN, RARE_HOST_SEED, RARE_ORE_SEED, {},
                       "phase30b_rare_earth_design.json")

# 所有 C 贴图 id 与合并 spec：校验 / 落盘 / 证据 / 报告共用
C_ALL_IDS = ORE_IDS + RARE_IDS
C_ALL_SPEC = dict(C_SPEC)
C_ALL_SPEC.update(RE_SPEC)


# ── 逐矿形状：tone 索引对应各自色板（4 阶：0 暗/1 本/2 中/3 亮；
#    3 阶萤石只用 0/1/2）。同一形态在不同矿里换朝向与尺寸，不共用高光。──

def _table_cassiterite(n, seed):
    """granular：2×2 粒 + 少量 1~2px；每块亮粒位置不同。"""
    return [
        [(0, 0, 2), (1, 0, 0), (0, 1, 1), (1, 1, 1)],
        [(0, 0, 1), (1, 0, 1), (0, 1, 0), (1, 1, 2)],
        [(0, 0, 2), (1, 0, 1), (0, 1, 1), (1, 1, 0)],
        [(0, 0, 1)],
        [(0, 0, 2), (1, 0, 1)],
        [(0, 0, 2)],
    ]


def _table_galena(n, seed):
    """cubic：2×2 立方，左侧整列暗棱 + 右上单像素亮面。"""
    cube2 = [(0, 0, 0), (1, 0, 3), (0, 1, 0), (1, 1, 1)]
    tall = [(0, 0, 0), (1, 0, 3), (0, 1, 0), (1, 1, 1),
            (0, 2, 0), (1, 2, 1)]
    wide = [(0, 0, 1), (1, 0, 3), (2, 0, 2),
            (0, 1, 0), (1, 1, 0), (2, 1, 0)]
    return [list(cube2), list(cube2), list(cube2), tall, wide, list(cube2)]


def _table_fluorite(n, seed):
    """cubic：2×2 立方，右侧整列暗棱 + 左下亮面（紫/青按簇交替）。"""
    cube = [(0, 0, 1), (1, 0, 0), (0, 1, 2), (1, 1, 0)]
    return [list(cube) for _ in range(6)]


def _table_pyrite(n, seed):
    """cubic：黄铜立方，底行暗棱 + 左上亮面（与方铅矿的左侧暗棱区分）。"""
    cube2 = [(0, 0, 3), (1, 0, 2), (0, 1, 0), (1, 1, 0)]
    tall = [(0, 0, 2), (1, 0, 3), (0, 1, 1), (1, 1, 2),
            (0, 2, 1), (1, 2, 0)]
    wide = [(0, 0, 2), (1, 0, 3), (2, 0, 2),
            (0, 1, 1), (1, 1, 1), (2, 1, 0)]
    return [list(cube2) for _ in range(4)] + [tall, wide]


def _table_borax(n, seed):
    """cubic：白色晶簇，左上暗棱 + 右下亮面（与方铅矿/硫铁矿区分）。"""
    cube2 = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 3)]
    wide = [(0, 0, 1), (1, 0, 1), (2, 0, 1),
            (0, 1, 0), (1, 1, 0), (2, 1, 3)]
    tall = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1),
            (0, 2, 2), (1, 2, 3)]
    return [list(cube2), list(cube2), wide, list(cube2), tall]


def _table_apatite(n, seed):
    """prismatic：2×2 块 + 少量 2×3 柱；柱顶亮帽、柱右暗棱。"""
    cube2 = [(0, 0, 1), (1, 0, 2), (0, 1, 0), (1, 1, 1)]
    col = [(0, 0, 2), (1, 0, 3), (0, 1, 1), (1, 1, 0),
           (0, 2, 1), (1, 2, 0)]
    return [list(cube2), list(cube2), list(cube2), col,
            list(cube2), col]


def _table_wolframite(n, seed):
    """tabular：2×2 / 3×2 板状，顶行亮、底行暗棱；不做 1×3 长条。"""
    tab2 = [(0, 0, 2), (1, 0, 3), (0, 1, 0), (1, 1, 0)]
    tab3 = [(0, 0, 2), (1, 0, 3), (2, 0, 1),
            (0, 1, 0), (1, 1, 0), (2, 1, 0)]
    return [list(tab2), tab3, list(tab2), tab3, list(tab2)]


def _table_ilmenite(n, seed):
    """metallic：1–2px 黑色金属砂粒 + 少量 2×2；冷灰单像素高光。

    深板岩母岩本身就暗，矿点必须比母岩再暗一档才读得出来；因此以
    tone 0/1 的暗砂为主，tone 3 只做单像素冷光，且每簇至少 4 颗。
    """
    return [
        [(0, 0, 1), (1, 0, 2), (0, 1, 1), (1, 1, 0), (2, 0, 3)],
        [(0, 0, 1), (2, 1, 3), (4, 2, 0), (5, 4, 1)],
        [(0, 0, 1), (1, 0, 2), (3, 1, 0), (4, 3, 3)],
        [(0, 0, 0), (1, 0, 1), (0, 1, 3), (2, 2, 1)],
        [(0, 0, 2), (1, 0, 1), (0, 1, 0), (1, 1, 1), (3, 1, 3)],
        [(0, 0, 1), (1, 0, 0), (3, 2, 2), (4, 3, 3)],
    ]


def _table_molybdenite(n, seed):
    """metallic：2×2 / 3×2 银蓝金属片，冷蓝单像素高光。"""
    sheet2 = [(0, 0, 2), (1, 0, 3), (0, 1, 1), (1, 1, 0)]
    sheet3 = [(0, 0, 2), (1, 0, 2), (2, 0, 3),
              (0, 1, 1), (1, 1, 1), (2, 1, 0)]
    return [list(sheet2), list(sheet3), list(sheet2),
            list(sheet3), list(sheet2)]


def _table_earthy(ore, n, seed):
    """earthy：2×2 软斑 + 少量 1px 深色金属灰点；镍/钴各用各的斑形。"""
    if ore == "nickel":
        patches = [
            [(0, 0, 2), (1, 0, 1), (0, 1, 1), (1, 1, 0)],
            [(0, 0, 1), (1, 0, 2), (0, 1, 0), (1, 1, 1)],
            [(0, 0, 2), (1, 0, 1), (0, 1, 0), (1, 1, 1)],
        ]
    else:  # cobalt：玫瑰灰，允许一个亮面像素
        patches = [
            [(0, 0, 1), (1, 0, 3), (0, 1, 2), (1, 1, 1)],
            [(0, 0, 2), (1, 0, 1), (0, 1, 1), (1, 1, 0)],
            [(0, 0, 1), (1, 0, 2), (0, 1, 0), (1, 1, 1)],
        ]
    dirs = [(3, 0), (-3, 0), (0, 3), (0, -3),
            (2, 2), (-2, -2), (2, -2), (-2, 2)]
    out = []
    for i in range(5):
        cells = list(patches[i % len(patches)])
        if i % 2 == 0:              # 少量 1px 深色点
            dx, dy = dirs[int(R._hash01(i, 41, seed) * len(dirs)) % len(dirs)]
            cells.append((dx, dy, 0))
        out.append(cells)
    return out


def _table_dendritic(n, seed):
    """dendritic：1px 分叉树枝 + 2×2 锰结核。

    每根枝先走 3~4 步主脉，再从第 2 步分出一条 2 步侧枝，读成树状
    而不是一条连续曲线（避免 16px 下像字母）。
    """
    nodule = [(0, 0, 1), (1, 0, 2), (0, 1, 2), (1, 1, 0)]

    def branch(i):
        opts = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        cells = [(0, 0, 1)]
        x = y = 0
        prev = None
        pts = []
        steps = 3 + int(R._hash01(i, 53, seed) * 2)
        for k in range(steps):
            di = int(R._hash01(i * 17 + k, 59, seed) * 4) % 4
            dx, dy = opts[di]
            if prev == (-dx, -dy):
                di = (di + 1) % 4
                dx, dy = opts[di]
            x += dx
            y += dy
            prev = (dx, dy)
            pts.append((x, y))
            cells.append((x, y, 1))
        # 侧枝：从主脉第 2 个点出发，走 2 步，方向不回头
        sx, sy = pts[1] if len(pts) > 1 else pts[0]
        side = [(0, 1), (1, 0), (-1, 0), (0, -1)]
        si = int(R._hash01(i, 67, seed) * 4) % 4
        dx2, dy2 = side[si]
        if prev == (-dx2, -dy2):
            dx2, dy2 = side[(si + 1) % 4]
        for k in range(2):
            sx += dx2
            sy += dy2
            cells.append((sx, sy, 2 if k == 0 else 1))
        seen = set()
        uniq = []
        for dx, dy, tone in cells:
            if (dx, dy) in seen:
                continue
            seen.add((dx, dy))
            uniq.append((dx, dy, tone))
        return uniq

    out = [list(nodule)]
    for i in range(5):
        if i == 2:                  # 第二个结核
            out.append(list(nodule))
        else:
            out.append(branch(i))
    return out


def _table_monazite(n, seed):
    """granular：黄褐/红褐稀土粒，2×2 为主 + 少量 1~2px。

    规格（phase30b_rare_earth_design.json）：花岗岩母岩、5 簇、
    2×2 为主、少量 1px；不要荧光黄。每簇亮粒位置不同，避免整版同一高光。
    """
    return [
        [(0, 0, 2), (1, 0, 1), (0, 1, 1), (1, 1, 0)],
        [(0, 0, 1), (1, 0, 2), (0, 1, 0), (1, 1, 1)],
        [(0, 0, 2), (1, 0, 1), (0, 1, 0), (1, 1, 1)],
        [(0, 0, 1)],
        [(0, 0, 2), (1, 0, 1)],
    ]


def _table_bastnasite(n, seed):
    """cubic：淡黄褐 2×2 立方晶，左列/底行暗棱，右上单像素亮面。

    规格：石灰岩母岩、5 簇；暗棱、不要近白、不要机器件那套统一外框。
    亮面 ≤ (178,160,120)，落在近白线以下。
    """
    cube2 = [(0, 0, 1), (1, 0, 3), (0, 1, 0), (1, 1, 1)]
    tall = [(0, 0, 1), (1, 0, 3), (0, 1, 1), (1, 1, 2),
            (0, 2, 0), (1, 2, 0)]
    return [list(cube2), list(cube2), list(cube2), tall, list(cube2)]


_C_TABLES = {
    "cassiterite": _table_cassiterite,
    "galena": _table_galena,
    "fluorite": _table_fluorite,
    "pyrite": _table_pyrite,
    "borax": _table_borax,
    "apatite": _table_apatite,
    "wolframite": _table_wolframite,
    "ilmenite": _table_ilmenite,
    "molybdenite": _table_molybdenite,
}


def c_shapes(ore, palette_len, seed):
    # 30-B1 稀土：两种矿各用各的形态（粒状 / 立方晶），不借 O1 的高光。
    if ore == "monazite":
        return _table_monazite(palette_len, seed)
    if ore == "bastnasite":
        return _table_bastnasite(palette_len, seed)
    if ore == "nickel":
        return _table_earthy("nickel", palette_len, seed)
    if ore == "cobalt":
        return _table_earthy("cobalt", palette_len, seed)
    if ore == "manganese":
        return _table_dendritic(palette_len, seed)
    return _C_TABLES[ore](palette_len, seed)


def place_c_clusters(ore, spec):
    """放置 spec 指定的 4~6 簇；1px 间隙保证不连成大色块，跨边界取模。"""
    seed = spec["seed"]
    shapes = c_shapes(ore, len(spec["palette"]), seed)
    if len(shapes) != spec["clusters"]:
        raise AssertionError("%s 形状 %d 个 != spec 簇数 %d"
                             % (ore, len(shapes), spec["clusters"]))
    gap = spec["gap"]
    clusters = []
    occupied = set()
    blocked = set()
    for ci, shape in enumerate(shapes):
        placed = None
        for tries in range(6000):
            ax = int(R._hash01(tries, 101 + ci, seed) * 16) % 16
            ay = int(R._hash01(tries, 211 + ci, seed) * 16) % 16
            rot = int(R._hash01(tries, 307 + ci, seed) * 4) % 4
            cells = [((ax + dx) % 16, (ay + dy) % 16, tone)
                     for dx, dy, tone in _rot_cells(shape, rot)]
            seen = set()
            uniq = []
            for cell in cells:
                if (cell[0], cell[1]) in seen:
                    continue
                seen.add((cell[0], cell[1]))
                uniq.append(cell)
            ok = _seam_pair_ok(uniq)
            if not ok:
                continue
            for x, y, _tone in uniq:
                if (x, y) in occupied:
                    ok = False
                    break
                if gap and (x, y) in blocked:
                    ok = False
                    break
            if not ok:
                continue
            placed = uniq
            break
        if placed is None:
            raise AssertionError("%s 第 %d 簇放不下（gap=%d）"
                                 % (ore, ci, gap))
        for x, y, _tone in placed:
            occupied.add((x, y))
            if gap:
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        blocked.add(((x + ox) % 16, (y + oy) % 16))
        if ore == "fluorite":
            pal = spec["palette"] if ci % 2 == 0 else spec["alt"]
        else:
            pal = spec["palette"]
        clusters.append({"palette": pal, "cells": placed})
    return clusters


def apply_ore_c(base, clusters):
    im = base.copy()
    px = im.load()
    mask = set()
    for cluster in clusters:
        pal = cluster["palette"]
        for x, y, tone in cluster["cells"]:
            px[x, y] = pal[tone] + (255,)
            mask.add((x, y))
    return im, mask


def make_c_base(ore):
    spec = C_ALL_SPEC[ore]
    idx = R._natural(spec["host_seed"], SEVEN_W, **HOST_NOISE[spec["host"]])
    return R._indices_to_image(idx, HOST_PAL[spec["host"]])


def build_c_blocks():
    blocks = {}
    layouts = {}
    for ore in C_ALL_IDS:
        layout = place_c_clusters(ore, C_ALL_SPEC[ore])
        im, _mask = apply_ore_c(make_c_base(ore), layout)
        blocks[ore] = im
        layouts[ore] = layout
    return blocks, layouts


# ══════════════════════════════════════════════════════════════════════
#  29 个产物图标（粗矿 / 精矿 / 块状 / 粒 / 锭 / 粉）
# ══════════════════════════════════════════════════════════════════════

# 4~5 个同族色阶：0 暗 / 1 本体 / 2 中间 / 3 亮面 / 4 点缀
TONES = {
    "crushed_cassiterite": {
        "0": (26, 20, 16), "1": (42, 31, 24), "2": (58, 42, 31),
        "3": (78, 56, 40), "4": (96, 72, 52),
    },
    "crushed_galena": {
        "0": (46, 52, 60), "1": (66, 74, 84), "2": (86, 96, 108),
        "3": (110, 120, 132), "4": (128, 138, 150),
    },
    "tin_nugget": {
        "0": (108, 106, 100), "1": (146, 144, 138), "2": (162, 160, 154),
        "3": (182, 180, 172),
    },
    "lead_nugget": {
        "0": (62, 68, 78), "1": (86, 92, 102), "2": (106, 112, 122),
        "3": (124, 130, 140),
    },
    "silver_nugget": {
        "0": (118, 124, 132), "1": (156, 162, 170), "2": (178, 184, 192),
        "3": (200, 206, 214),
    },
    # ── 粗矿：黄铜 / 镍 / 钨 / 钛 / 锰 / 钴 / 钼 ────────────────────
    "crushed_pyrite": {
        "0": (52, 42, 20), "1": (88, 72, 32), "2": (124, 102, 46),
        "3": (158, 132, 62), "4": (184, 158, 84),
    },
    "crushed_nickel": {
        "0": (66, 70, 62), "1": (100, 106, 94), "2": (130, 136, 122),
        "3": (158, 164, 148), "4": (182, 188, 170),
    },
    "crushed_wolframite": {
        "0": (32, 26, 22), "1": (56, 44, 34), "2": (82, 66, 50),
        "3": (108, 88, 68), "4": (130, 108, 86),
    },
    "crushed_ilmenite": {
        "0": (24, 26, 30), "1": (42, 44, 50), "2": (62, 64, 72),
        "3": (86, 88, 96), "4": (108, 112, 120),
    },
    "crushed_manganese": {
        "0": (28, 26, 24), "1": (50, 48, 44), "2": (72, 68, 62),
        "3": (94, 88, 80), "4": (116, 110, 100),
    },
    "crushed_cobalt": {
        "0": (64, 44, 50), "1": (94, 68, 76), "2": (124, 94, 102),
        "3": (150, 118, 126), "4": (174, 142, 150),
    },
    "crushed_molybdenite": {
        "0": (46, 52, 64), "1": (72, 80, 94), "2": (98, 108, 124),
        "3": (124, 136, 154), "4": (148, 160, 176),
    },
    # ── 非金属块状：磷矿石 / 硼砂 ──────────────────────────────────
    "phosphate_rock": {
        "0": (58, 64, 46), "1": (80, 88, 62), "2": (104, 112, 78),
        "3": (130, 134, 94), "4": (154, 152, 110),
    },
    "borax_dust": {
        "0": (112, 122, 136), "1": (146, 156, 168), "2": (174, 182, 192),
        "3": (198, 204, 212),
    },
    # ── 新金属粒：镍 / 锰 / 钴 ─────────────────────────────────────
    "nickel_nugget": {
        "0": (94, 100, 92), "1": (126, 132, 122), "2": (150, 156, 146),
        "3": (174, 180, 166),
    },
    "manganese_nugget": {
        "0": (52, 50, 47), "1": (84, 80, 74), "2": (108, 102, 94),
        "3": (132, 124, 114),
    },
    "cobalt_nugget": {
        "0": (90, 66, 72), "1": (122, 92, 100), "2": (146, 116, 124),
        "3": (172, 140, 148),
    },
}


def from_ascii(rows, tones):
    im = _blank()
    if len(rows) != 16 or any(len(r) != 16 for r in rows):
        raise AssertionError("图标 ASCII 必须是 16×16")
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch not in tones:
                raise KeyError("未定义色阶 %r" % ch)
            _put(im, x, y, tones[ch])
    return im


# 每张单独排布；亮面/暗面位置各不相同，不复制同一段高光。
ITEM_ASCII = {
    # 两块银锡色小粒：左上受光，右下小块
    "tin_nugget": [
        "................",
        "................",
        "....333.........",
        "...31111........",
        "..112111........",
        "..1122111.......",
        "..1122221...333.",
        "..1111213..3111.",
        "..0111113..1111.",
        "...0000....011..",
        "............0...",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    # 扁一些的铅粒 + 两块碎粒；亮面移到右上
    "lead_nugget": [
        "................",
        "................",
        "................",
        "................",
        ".....11111......",
        "....1122211.....",
        "...112232111....",
        "...112231111..33",
        "...11222111..311",
        "....111111...111",
        ".....0000...011.",
        ".............0..",
        "................",
        "................",
        "................",
        "................",
    ],
    # 三片冷亮银粒：顶部 2×3 亮块，中部斜向暗侧，左下小片
    "silver_nugget": [
        "................",
        "................",
        "......33........",
        ".....1331.......",
        "....113311......",
        "...11112211.....",
        "...11122211.....",
        "...1111221......",
        "....11111.......",
        ".....000........",
        ".........33.....",
        "........3331....",
        "..33....3111....",
        ".3111....111....",
        "..00......00....",
        "................",
    ],
    # 锡石粗矿：三块棱角碎粒，深褐黑 + 少量暖棕亮面
    "crushed_cassiterite": [
        "................",
        "................",
        "....44..........",
        "...4333.........",
        "...32213........",
        "..333113........",
        "...11113........",
        "....111.........",
        ".....00.........",
        "................",
        ".........44.....",
        "........4334....",
        ".......332111...",
        ".......32111....",
        "........111.....",
        "........00......",
    ],
    # 方铅矿粗矿：两块立方碎块，铅灰 + 冷灰亮面
    "crushed_galena": [
        "................",
        "................",
        "....3333........",
        "...322223.......",
        "...321123...444.",
        "...321123..43334",
        "...322223..32113",
        "...322223..32223",
        "...000000..32113",
        "...........32223",
        "...........00000",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    # 硫铁矿粗矿：左上大块 + 右侧方棱 + 左下小片，黄铜三处不同朝向
    "crushed_pyrite": [
        "................",
        "................",
        ".....444........",
        "....33333.......",
        "....22222...44..",
        "....22222..3333.",
        ".....111...2222.",
        ".....000...0000.",
        "................",
        "................",
        "................",
        "...44...........",
        "..3333..........",
        "..2222..........",
        "..0000..........",
        "................",
    ],
    # 镍矿粗矿：左高块 + 右上块 + 底部小粒，微绿银灰
    "crushed_nickel": [
        "................",
        "................",
        ".........444....",
        "...444..33333...",
        "..33333.32223...",
        "..32223.33333...",
        "..32223..000....",
        "..31113.........",
        "..33333.........",
        "...000..........",
        "................",
        "................",
        "......44........",
        ".....3333.......",
        ".....0000.......",
        "................",
    ],
    # 钨锰铁矿粗矿：左上板状 + 右下板状 + 左下小片，黑褐
    "crushed_wolframite": [
        "................",
        "................",
        "..4444..........",
        "..33333.........",
        "..31113.........",
        "..33333.........",
        "..00000.........",
        "................",
        "........444.....",
        ".......33333....",
        ".......32223....",
        ".......33333....",
        "..44...00000....",
        ".3333...........",
        ".0000...........",
        "................",
    ],
    # 钛铁矿粗矿：分散金属砂粒（成对，不撒单点），冷灰高光
    "crushed_ilmenite": [
        "................",
        "................",
        "................",
        "..........44....",
        "...33.....33....",
        "...22...........",
        "................",
        "................",
        ".......22.......",
        ".......11.......",
        "............44..",
        "..44........11..",
        "..33.....44.....",
        ".........00.....",
        "................",
        "................",
    ],
    # 锰矿粗矿：右上块 + 中左块 + 右下小粒，冷灰带褐
    "crushed_manganese": [
        "................",
        "................",
        "..........444...",
        ".........33333..",
        ".........32223..",
        ".........33333..",
        "..........000...",
        "...444..........",
        "..33333.........",
        "..11111.........",
        "..00000.........",
        "..........44....",
        ".........3333...",
        ".........0000...",
        "................",
        "................",
    ],
    # 钴矿粗矿：左右两块 + 底部小块，玫瑰灰
    "crushed_cobalt": [
        "................",
        "................",
        "................",
        "...444...444....",
        "..33333.33333...",
        "..32223.32223...",
        "..31113.32223...",
        "..00000.31113...",
        "........00000...",
        "................",
        "................",
        "......444.......",
        ".....33333......",
        ".....00000......",
        "................",
        "................",
    ],
    # 辉钼矿粗矿：顶部银蓝宽片 + 右侧小片 + 左下碎粒
    "crushed_molybdenite": [
        "................",
        "................",
        "................",
        "..44444444444...",
        "..33333333333...",
        "..32222222223...",
        "..00000000000...",
        "................",
        "...........444..",
        "...44.....33333.",
        "..1111....00000.",
        "..0000..........",
        "................",
        "................",
        "................",
        "................",
    ],
    # 磷矿石：灰绿/土黄块状，主块 + 右上小块
    "phosphate_rock": [
        "................",
        "................",
        "..........44....",
        "..4444...3333...",
        "..33333..3223...",
        "..32223..3113...",
        "..31113..0000...",
        "..00000.........",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    # 硼砂：白色晶粒块，2×2 小晶粒拼簇，浅灰蓝暗棱
    "borax_dust": [
        "................",
        "................",
        "................",
        "....3322........",
        "....2211.33.....",
        "...22332222.....",
        "...111100.22....",
        ".....1122.00....",
        ".....0000.......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    # 镍粒：四颗不规则小粒，高光位置各不相同
    "nickel_nugget": [
        "................",
        "................",
        ".........333....",
        "...333..32223...",
        "..32223.31113...",
        "..31113..000....",
        "...000..........",
        "................",
        "..33............",
        ".3223...3333....",
        "..00....3223....",
        "........3113....",
        ".........00.....",
        "................",
        "................",
        "................",
    ],
    # 锰粒：四颗小粒，第二颗偏右上、第四颗偏右下
    "manganese_nugget": [
        "................",
        "................",
        ".....333........",
        "....32223.3333..",
        "....31113.3223..",
        ".....000..3113..",
        "..........00....",
        "..33............",
        ".3223...........",
        ".3113...........",
        "..00....333.....",
        "........3223....",
        "........3113....",
        ".........00.....",
        "................",
        "................",
    ],
    # 钴粒：三颗较大玫瑰灰粒 + 一颗小粒
    "cobalt_nugget": [
        "................",
        "................",
        ".........333....",
        "...333..32223...",
        "..32223.31113...",
        "..31113..000....",
        "...000..........",
        "................",
        "................",
        "....3333........",
        "...322223.33....",
        "...311113..11...",
        "....0000.0000...",
        "................",
        "................",
        "................",
    ],
}

# 7 个矿石锭：统一用原版锭外形（斜置 3D 长条），各自 6 阶金属色板
# 定义在 gen_fab_items.INGOT_PALETTES（与难熔金属三锭 + 高温合金锭共享）。
INGOT_IDS = (
    "tin_ingot", "lead_ingot", "silver_ingot", "solder_ingot",
    "nickel_ingot", "manganese_ingot", "cobalt_ingot",
)
# 对照图里并排的 11 件锭（7 矿石锭 + 4 件难熔/高温合金锭）；
# 后 4 件的游戏贴图由 gen_advanced_materials.py 写，这里只建图做证据。
INGOT_SHEET_IDS = INGOT_IDS + (
    "tungsten_ingot", "titanium_ingot",
    "molybdenum_ingot", "nickel_superalloy_ingot",
)


def make_ingot_item(item_id):
    # 2026-12-30 金属锭最新立体化：原版 iron_ingot 斜放长方体透视（沿用原 6 阶配色）
    return F.make_vanilla_box_ingot(F.INGOT_PALETTES[item_id], "6")


# 萤石粉：低矮颗粒堆 + 堆外散粒；6 阶低饱和紫（暗端带一点青）
FLUO_DUST_PAL = [(48, 50, 58), (62, 66, 76), (78, 84, 94),
                 (96, 98, 116), (120, 118, 140), (144, 140, 162)]


def _make_nugget_item(item_id):
    """2026-12-30 金属粒立体化：vanilla/Create 单体金属粒模板（原 4 阶
    TONES + 0.72× 派生暗边 = 5 色）。"""
    t = TONES[item_id]
    edge = tuple(int(round(v * 0.72)) for v in t["0"])
    return F.make_nugget([edge, t["0"], t["1"], t["2"], t["3"]])


def make_fluorite_dust():
    # 2026-12-30 红石粉 88px 轮廓模板（原 6 阶色板，variant=1）
    return F.make_redstone_powder(FLUO_DUST_PAL, 1)


# 硫粉：低饱和硫黄（不是荧光黄），6 阶暖黄
SULFUR_DUST_PAL = [(72, 64, 28), (96, 86, 38), (122, 110, 48),
                   (148, 134, 60), (170, 156, 76), (188, 176, 94)]
# 二氧化钛：米白/浅灰（最高阶亮度 0.81，不触近白线）
TIO2_DUST_PAL = [(108, 108, 106), (130, 130, 128), (152, 152, 150),
                 (174, 174, 172), (192, 192, 190), (208, 208, 205)]


def make_sulfur_dust():
    return F.make_redstone_powder(SULFUR_DUST_PAL, 2)


def make_tio2_dust():
    return F.make_redstone_powder(TIO2_DUST_PAL, 0)


# 硼砂粉：原 4 色晶粒块 → 红石粉 88px 轮廓模板 6 阶（variant=0）
BORAX_DUST_PAL6 = [(112, 122, 136), (129, 139, 152), (146, 156, 168),
                   (160, 169, 180), (174, 182, 192), (198, 204, 212)]


def make_borax_dust():
    return F.make_redstone_powder(BORAX_DUST_PAL6, 0)


# 钨/钼精矿：细粒堆。每颗是 2px 同色粒，保证无孤立像素；
# 竖向色阶 + 哈希微扰让颗粒不是同一段高光。
TUNGSTEN_PAL = [(34, 28, 22), (48, 38, 28), (64, 50, 36),
                (82, 64, 46), (100, 80, 58), (118, 96, 70)]
MOLY_PAL = [(52, 58, 70), (70, 78, 92), (90, 100, 116),
            (110, 122, 140), (128, 142, 160), (146, 160, 178)]


def make_concentrate(pal, seed, rows, y0, scatter):
    """细粒堆：每个颗粒 2px 同色，行宽取偶；堆外散粒也是 2px 对。"""
    im = _blank()
    filled = set()
    nrow = len(rows)
    for i, w in enumerate(rows):
        y = y0 + i
        w -= w % 2
        x0 = 8 - w // 2
        for gx in range(0, w, 2):
            v = 4.3 - (i / max(1, nrow - 1)) * 3.4
            v += (F._p_hash(gx // 2, i, seed) - 0.5) * 1.6
            idx = max(0, min(len(pal) - 1, int(round(v))))
            for dx in (0, 1):
                _put(im, x0 + gx + dx, y, pal[idx])
                filled.add((x0 + gx + dx, y))
    # 顶行/底行各固定一对极值（取该行最左的整颗 2px 粒，避免拆散邻粒），
    # 保证 6 阶都用到且不产生孤立像素。
    wt = rows[0] - rows[0] % 2
    xt = 8 - wt // 2
    _put(im, xt, y0, pal[-1])
    _put(im, xt + 1, y0, pal[-1])
    wb = rows[-1] - rows[-1] % 2
    xb = 8 - wb // 2
    _put(im, xb, y0 + nrow - 1, pal[0])
    _put(im, xb + 1, y0 + nrow - 1, pal[0])
    placed = 0
    for k, (sx, sy) in enumerate(scatter):
        if placed >= 3 or (sx, sy) in filled or (sx + 1, sy) in filled:
            continue
        if any((sx + dx, sy + dy) in filled
               for dx in (-1, 0, 1, 2) for dy in (-1, 0, 1)):
            continue
        idx = 1 + int(F._p_hash(k, 1, seed + 19) * 3)
        _put(im, sx, sy, pal[idx])
        _put(im, sx + 1, sy, pal[idx])
        placed += 1
    return im


def make_tungsten_concentrate():
    # 2026-12-30 红石粉 88px 轮廓模板（原 6 阶色板，variant=0）
    return F.make_redstone_powder(TUNGSTEN_PAL, 0)


def make_molybdenum_concentrate():
    return F.make_redstone_powder(MOLY_PAL, 1)


def _ascii(item_id):
    return lambda: from_ascii(ITEM_ASCII[item_id], TONES[item_id])


ITEM_BUILDERS = {
    # ── 粗矿 / 精矿 ────────────────────────────────────────────────
    "crushed_cassiterite": _ascii("crushed_cassiterite"),
    "crushed_galena": _ascii("crushed_galena"),
    "crushed_pyrite": _ascii("crushed_pyrite"),
    "crushed_nickel": _ascii("crushed_nickel"),
    "crushed_wolframite": _ascii("crushed_wolframite"),
    "crushed_ilmenite": _ascii("crushed_ilmenite"),
    "crushed_manganese": _ascii("crushed_manganese"),
    "crushed_cobalt": _ascii("crushed_cobalt"),
    "crushed_molybdenite": _ascii("crushed_molybdenite"),
    "tungsten_concentrate": make_tungsten_concentrate,
    "molybdenum_concentrate": make_molybdenum_concentrate,
    # ── 非金属块状 ────────────────────────────────────────────────
    "phosphate_rock": _ascii("phosphate_rock"),
    "borax_dust": make_borax_dust,
    # ── 粒（2026-12-30 单体金属粒立体模板）───────────────────────
    "tin_nugget": (lambda: _make_nugget_item("tin_nugget")),
    "lead_nugget": (lambda: _make_nugget_item("lead_nugget")),
    "silver_nugget": (lambda: _make_nugget_item("silver_nugget")),
    "nickel_nugget": (lambda: _make_nugget_item("nickel_nugget")),
    "manganese_nugget": (lambda: _make_nugget_item("manganese_nugget")),
    "cobalt_nugget": (lambda: _make_nugget_item("cobalt_nugget")),
    # ── 锭 ────────────────────────────────────────────────────────
    "tin_ingot": lambda: make_ingot_item("tin_ingot"),
    "lead_ingot": lambda: make_ingot_item("lead_ingot"),
    "silver_ingot": lambda: make_ingot_item("silver_ingot"),
    "solder_ingot": lambda: make_ingot_item("solder_ingot"),
    "nickel_ingot": lambda: make_ingot_item("nickel_ingot"),
    "manganese_ingot": lambda: make_ingot_item("manganese_ingot"),
    "cobalt_ingot": lambda: make_ingot_item("cobalt_ingot"),
    # ── 粉 ────────────────────────────────────────────────────────
    "fluorite_dust": make_fluorite_dust,
    "sulfur_dust": make_sulfur_dust,
    "titanium_dioxide": make_tio2_dust,
}

ITEM_ORDER = [
    "crushed_cassiterite", "crushed_galena", "crushed_pyrite",
    "crushed_nickel", "crushed_wolframite", "crushed_ilmenite",
    "crushed_manganese", "crushed_cobalt", "crushed_molybdenite",
    "tungsten_concentrate", "molybdenum_concentrate",
    "phosphate_rock", "borax_dust",
    "tin_nugget", "lead_nugget", "silver_nugget",
    "nickel_nugget", "manganese_nugget", "cobalt_nugget",
    "tin_ingot", "lead_ingot", "silver_ingot", "solder_ingot",
    "nickel_ingot", "manganese_ingot", "cobalt_ingot",
    "fluorite_dust", "sulfur_dust", "titanium_dioxide",
]

POWDER_ITEMS = frozenset(("fluorite_dust", "sulfur_dust", "titanium_dioxide"))

ITEM_FAMILY = {"borax_dust": "晶粒"}
for _iid in ITEM_ORDER:
    if _iid in ITEM_FAMILY:
        continue
    if _iid.startswith("crushed_"):
        ITEM_FAMILY[_iid] = "粗矿"
    elif _iid.endswith("_concentrate"):
        ITEM_FAMILY[_iid] = "精矿"
    elif _iid.endswith("_nugget"):
        ITEM_FAMILY[_iid] = "粒"
    elif _iid.endswith("_ingot"):
        ITEM_FAMILY[_iid] = "锭"
    elif _iid.endswith("_dust") or _iid == "titanium_dioxide":
        ITEM_FAMILY[_iid] = "粉"
    else:
        ITEM_FAMILY[_iid] = "块状"


# ══════════════════════════════════════════════════════════════════════
#  30-B2 精制矿（12 件，2026-11-23；2026-12-30 六件改 A 方案）
#
#  口径（交接 §二 + 用户「初版路线，数值细调留后面」）：
#  - 矿 → 粉碎 1.75× → 精制 → 2× ⇒ 总约 3.5×；本轮只加精制层，不改 O1 数值。
#  - 图标（2026-12-30 定稿）：
#    · 4 件粉状（萤石/黄铁矿/硼砂/磷灰石）保持原版红石粉 88px 轮廓重着色
#      （make_refined_powder + 6 阶原色板；2026-12-30 已更新，本次不动）。
#    · 6 件点名精制矿（镍/钨锰铁/钛铁/锰/钴/辉钼矿）改用用户确认的「主推 A」
#      ——「精矿块 + 伴粒」：8 阶同族色板（暗轮廓→深暗→暗面→底调→亮面→高光→
#      强调中/亮调）+ 手绘 runs（主块 + 叠压伴粒；1px 暗轮廓 + 成片亮面/暗面 +
#      青绿/琥珀/冰灰高光带、哑光、玫瑰脉带、银蓝层状叠板）；确定性无随机，
#      近白 0、孤立像素 0、色数 5–8。逐像素等于确认稿 A（预览/精制矿物品贴图-20261230/）。
#    · 2 件未点名块状（锡石/方铅矿）用户未确认改动，保持 2026-11-23 旧四锚点
#      小碎块（make_refined_chunk），本次逐字节不变。
#  - 写口：只写这 12 个 id 的 item 贴图 / item 模型；不写方块 / 掉落 / lang。
# ══════════════════════════════════════════════════════════════════════

REFINED_ORDER = (
    "refined_cassiterite", "refined_galena", "refined_fluorite",
    "refined_pyrite", "refined_borax", "refined_apatite",
    "refined_nickel", "refined_wolframite", "refined_ilmenite",
    "refined_manganese", "refined_cobalt", "refined_molybdenite",
)

# 色板：
#  - 4 件粉状 + 锡石/方铅矿（旧画法，保持不动）：6 阶同族色阶（暗 → 亮）。
#  - 6 件 A 方案（2026-12-30）：8 阶（暗 → 亮）= o 暗轮廓 / d 深暗 / k 暗面 /
#    b 底调 / l 亮面 / h 高光 / a 强调中间调 / c 强调亮调（高光带/脉带/层理）。
#    亮端全部压在近白线以下（最大通道 ≤236，近白判据 0）。
REFINED_PAL = {
    "refined_cassiterite": [(30, 22, 16), (52, 38, 26), (78, 56, 38),
                            (106, 78, 52), (134, 102, 68), (162, 130, 90)],
    "refined_galena": [(52, 60, 70), (72, 82, 96), (94, 106, 122),
                       (118, 132, 150), (142, 156, 174), (168, 182, 200)],
    "refined_fluorite": [(60, 52, 74), (80, 70, 96), (102, 90, 120),
                         (124, 110, 144), (146, 132, 166), (168, 154, 188)],
    "refined_pyrite": [(50, 40, 18), (78, 64, 26), (108, 90, 38),
                       (138, 116, 52), (166, 144, 70), (192, 172, 96)],
    # 硼砂是白色晶粒：亮端压到 (196,202,210)，避免触发近白判据。
    "refined_borax": [(110, 120, 134), (136, 146, 160), (160, 170, 184),
                      (178, 186, 198), (188, 194, 204), (196, 202, 210)],
    "refined_apatite": [(52, 58, 40), (72, 80, 56), (94, 104, 74),
                        (118, 128, 92), (142, 150, 112), (166, 172, 134)],
    # ── 6 件 A 方案：8 阶（o/d/k/b/l/h/a/c，暗 → 亮）──────────────────
    # 镍灰绿：青绿高光带 + 阶梯切角主块
    "refined_nickel": [(28, 38, 34), (44, 58, 50), (66, 84, 72), (94, 114, 98),
                       (128, 148, 126), (166, 184, 154), (112, 136, 104), (192, 208, 174)],
    # 深棕：高柱棱柱 + 琥珀高光带
    "refined_wolframite": [(22, 15, 11), (40, 27, 19), (62, 42, 28), (88, 60, 38),
                           (116, 82, 50), (150, 112, 66), (110, 58, 30), (186, 144, 86)],
    # 冷钢灰：六边厚板 + 冰灰高光带
    "refined_ilmenite": [(20, 24, 28), (34, 40, 46), (54, 62, 72), (78, 88, 100),
                         (108, 118, 130), (140, 150, 162), (72, 90, 102), (172, 182, 192)],
    # 暗灰褐：哑光钝角块（不用高光带，低彩度）
    "refined_manganese": [(24, 21, 19), (42, 37, 33), (62, 54, 46), (84, 74, 62),
                          (108, 96, 80), (132, 118, 98), (94, 76, 56), (152, 136, 112)],
    # 玫瑰灰：右缘缺口 + 斜向玫瑰脉带（c 亮粉 / a 暗红）
    "refined_cobalt": [(38, 24, 32), (62, 38, 52), (92, 58, 76), (120, 86, 104),
                       (148, 112, 130), (176, 142, 158), (150, 78, 100), (206, 168, 182)],
    # 蓝灰：两层错位叠板 + 银蓝高光带（亮端最大通道 236）
    "refined_molybdenite": [(20, 26, 42), (36, 48, 74), (56, 76, 108), (82, 106, 142),
                            (112, 138, 176), (148, 174, 210), (74, 108, 146), (184, 208, 236)],
}

# 4 件粉状（萤石 / 硫铁矿 / 硼砂 / 磷灰石）：原版粉末口径。
REFINED_POWDER = frozenset(("refined_fluorite", "refined_pyrite",
                            "refined_borax", "refined_apatite"))

REFINED_POWDER_CFG = {
    # id: (每行宽度, 顶行 y0, 堆外散粒候选, seed)
    "refined_fluorite": ([(4), (5), (7), (8), (10), (10), (9), (7)],
                         6, [(3, 12), (4, 13), (11, 12), (12, 13), (13, 10)], 9201),
    "refined_pyrite": ([(5), (6), (8), (9), (10), (9), (8)],
                       7, [(2, 12), (3, 13), (11, 12), (12, 11), (13, 10)], 9211),
    "refined_borax": ([(4), (6), (8), (9), (10), (10), (8), (6)],
                      6, [(3, 13), (4, 12), (11, 13), (12, 12), (2, 10)], 9221),
    "refined_apatite": ([(4), (6), (7), (9), (10), (9), (8)],
                        7, [(3, 12), (11, 13), (12, 11), (2, 11), (13, 9)], 9231),
}

# 旧四锚点小碎块（2026-11-23）：仅 cassiterite / galena 2 件保留（用户未确认
# 改动，本次逐字节不动）。每件在 4 个锚点各取 1 个形状（style 偏移不同 ⇒ 形状
# 组合不同），锚点固定但按 seed 抖动 0~1px。
# 🔴 每个色阶必须成对/成片出现（同色至少 2 像素相邻）：`metrics().iso`
# 把「颜色没有同色邻居」的像素算作孤立像素，单像素高光会让块状图标
# iso 冲到 0.6，远超 0.0664 的上限。下面的形状全部按「同色 2×1/2×2/整行」
# 组织，亮面（tone 4/5）只在块内成对，不撒孤立点。
_REFINED_FACETS = (
    # 3×3：左上高光 L 形 / 右上中调 / 底行暗面
    [(0, 0, 5), (1, 0, 5), (2, 0, 4),
     (0, 1, 5), (1, 1, 4), (2, 1, 4),
     (0, 2, 3), (1, 2, 3), (2, 2, 3)],
    # 2×3 竖块：三层整行分面
    [(0, 0, 4), (1, 0, 4),
     (0, 1, 3), (1, 1, 3),
     (0, 2, 2), (1, 2, 2)],
    # 3×3 立方晶面：左列高光 / 右列暗面 / 左下中调
    [(0, 0, 5), (1, 0, 5), (2, 0, 2),
     (0, 1, 5), (1, 1, 4), (2, 1, 2),
     (0, 2, 4), (1, 2, 4), (2, 2, 2)],
    # 3×3 扁层：上半亮面 / 下半暗面
    [(0, 0, 4), (1, 0, 4), (2, 0, 3),
     (0, 1, 4), (1, 1, 4), (2, 1, 3),
     (0, 2, 2), (1, 2, 2), (2, 2, 2)],
    # 2×3 竖条：高光 / 中间 / 暗端各成对
    [(0, 0, 5), (1, 0, 5),
     (0, 1, 3), (1, 1, 3),
     (0, 2, 2), (1, 2, 2)],
    # 4×2 板状：高光 2 / 暗面 2 / 中调 4
    [(0, 0, 5), (1, 0, 5), (2, 0, 4), (3, 0, 4),
     (0, 1, 2), (1, 1, 2), (2, 1, 4), (3, 1, 4)],
)

_REFINED_ANCHORS = ((1, 2), (9, 2), (4, 9), (11, 8))


def make_refined_chunk(pal, seed, style):
    """旧碎粒模板（仅锡石/方铅矿保留）：4 个锚点各一块，形状/抖动/色板逐件不同。"""
    im = _blank()
    for i, (ax, ay) in enumerate(_REFINED_ANCHORS):
        cells = _REFINED_FACETS[(style + i) % len(_REFINED_FACETS)]
        dx = int(F._p_hash(i, 71, seed) * 2)
        dy = int(F._p_hash(i, 73, seed) * 2)
        for x, y, tone in cells:
            _put(im, ax + dx + x, ay + dy + y, pal[tone])
    return im


# ── 2026-12-30：6 件点名精制矿「主推 A · 精矿块 + 伴粒」──────────────────
# 用户确认「精制矿主推 A 就可以」；只替换这 6 件的 chunk 画法：
#   refined_nickel / refined_wolframite / refined_ilmenite /
#   refined_manganese / refined_cobalt / refined_molybdenite
# 锡石/方铅矿仍走旧 make_refined_chunk、4 件粉状仍走 make_refined_powder（不动）。
# runs 语法：(_y, _x, "字符串")，按行/起点覆盖作画；字符 → REFINED_PAL 的 8 阶索引：
#   o 暗轮廓 / d 深暗 / k 暗面 / b 底调 / l 亮面 / h 高光 / a 强调中间调 / c 强调亮调。
# 每件 = 主块 + 叠压伴粒（自带 1px 暗轮廓 + 成片亮面 + 每矿独立高光带/脉带/层理）；
# 全部帧为手绘 run，无 random / 无噪点 / 无 despeckle 后处理；逐像素等于确认稿
# 预览/精制矿物品贴图-20261230/candidates/<id>_A.png（生成器为唯一活跃真值）。
_REFINED_BLOCK_RUNS = {
    "refined_nickel": [
        (2, 5, "oooooo"),
        (3, 3, "oocccchhoo"),
        (4, 2, "ohccchhhhko"),
        (5, 2, "ohhcchhhkko"),
        (6, 2, "ollllbbbkko"),
        (7, 2, "olllbbbbkko"),
        (8, 2, "olllbbbbkko"),
        (9, 2, "ollbbbbbkko"),
        (10, 2, "ollbbbbkkdo"),
        (11, 4, "oobbbkkdo"),
        (12, 6, "oooooo"),
        # 伴粒（前侧右下）
        (9, 12, "ooo"),
        (10, 10, "ohhlo"),
        (11, 9, "ohllbo"),
        (12, 9, "ollbko"),
        (13, 10, "obbko"),
        (14, 11, "ooo"),
    ],
    "refined_wolframite": [
        (1, 5, "ooooo"),
        (2, 4, "ohccclo"),
        (3, 3, "ohccchllo"),
        (4, 3, "ohhcchlbo"),
        (5, 3, "ohhhllbko"),
        (6, 2, "ohhhllbbkko"),
        (7, 2, "ohhhllbbkko"),
        (8, 2, "ohhlllbbkko"),
        (9, 2, "ohhllbbbkko"),
        (10, 2, "ohlllbbkkko"),
        (11, 2, "ollbbbkkddo"),
        (12, 3, "oobbbkkddo"),
        (13, 5, "ooooooo"),
        # 伴粒（底部右侧）
        (10, 12, "ooo"),
        (11, 10, "ohllo"),
        (12, 9, "ohlbko"),
        (13, 10, "obbko"),
        (14, 11, "ooo"),
    ],
    "refined_ilmenite": [
        (2, 5, "oooooo"),
        (3, 3, "oocccchhoo"),
        (4, 2, "ohccchhhhkko"),
        (5, 2, "ohhcchhhhkko"),
        (6, 2, "ollllbbbkkko"),
        (7, 2, "olllbbbbkkko"),
        (8, 2, "ollbbbbbkkko"),
        (9, 3, "olbbbbkkkdo"),
        (10, 4, "obbbkkkddo"),
        (11, 6, "oooooo"),
        # 小片（右侧）
        (7, 12, "ooo"),
        (8, 10, "ohhlo"),
        (9, 10, "ollko"),
        (10, 10, "obbko"),
        (11, 11, "ooo"),
    ],
    "refined_manganese": [
        (2, 5, "oooooo"),
        (3, 3, "oohhhhllo"),
        (4, 2, "ohhhhllllbo"),
        (5, 2, "ohhhllllbbo"),
        (6, 2, "ohhllllbbbo"),
        (7, 2, "ohllllbbo"),
        (8, 2, "ollllbbbko"),
        (9, 2, "olllbbbbkko"),
        (10, 2, "ollbbbbkkdo"),
        (11, 3, "oobbbkkkdo"),
        (12, 5, "ooooooo"),
        # 伴块（右下）
        (9, 12, "ooo"),
        (10, 10, "ohhlo"),
        (11, 9, "ohllbo"),
        (12, 10, "ollbo"),
        (13, 10, "obbbo"),
        (14, 11, "ooo"),
    ],
    "refined_cobalt": [
        (2, 5, "oooooo"),
        (3, 3, "oohhhhhllo"),
        (4, 2, "ohhhhhllllo"),
        (5, 2, "ohhhhlllkko"),
        (6, 2, "ollllbbbbko"),
        (7, 2, "olllbbbbo"),
        (8, 2, "olllbbbko"),
        (9, 2, "olllllbbkko"),
        (10, 2, "ollbbbbkkdo"),
        (11, 3, "oobbbkkkdo"),
        (12, 5, "oooooo"),
        # 玫瑰色脉带（c 主带 + a 下缘）
        (4, 6, "cc"),
        (5, 5, "acc"),
        (6, 6, "acc"),
        (7, 7, "acc"),
        (8, 8, "aa"),
        # 伴粒（左下）
        (10, 3, "ooo"),
        (11, 2, "ohhlo"),
        (12, 1, "ohlllo"),
        (13, 2, "okkko"),
        (14, 3, "ooo"),
    ],
    "refined_molybdenite": [
        # 上层板
        (2, 5, "oooooo"),
        (3, 3, "oocccchhoo"),
        (4, 2, "ohccchhhkko"),
        (5, 2, "ohhcchhkkko"),
        (6, 2, "olllllbbkko"),
        (7, 3, "oobbbbkkko"),
        # 下层板（右移 1px）
        (8, 3, "oocccchhho"),
        (9, 3, "ohccchhhkko"),
        (10, 3, "ohhcchhbbko"),
        (11, 3, "ollllbbbkko"),
        (12, 3, "olbbbbkkddo"),
        (13, 4, "oobbbkkkdo"),
        (14, 6, "ooooooo"),
    ],
}

_REFINED_TONE = {"o": 0, "d": 1, "k": 2, "b": 3, "l": 4, "h": 5, "a": 6, "c": 7}


def make_refined_block(item_id):
    """6 件点名精制矿 A 方案：16×16「精矿块 + 伴粒」（确定性；= 确认稿 A）。"""
    pal = REFINED_PAL[item_id]
    im = _blank()
    for y, x, s in _REFINED_BLOCK_RUNS[item_id]:
        if x < 0 or y < 0 or x + len(s) > 16 or y >= 16:
            raise AssertionError("%s runs 超界：y=%d x=%d len=%d"
                                 % (item_id, y, x, len(s)))
        for i, ch in enumerate(s):
            if ch == ".":
                continue
            _put(im, x + i, y, pal[_REFINED_TONE[ch]])
    return im


REFINED_POWDER_REDSTONE_VARIANT = {
    "refined_fluorite": 2, "refined_pyrite": 0,
    "refined_borax": 1, "refined_apatite": 2,
}


def make_refined_powder(item_id):
    # 2026-12-30 改用原版红石粉 88px 轮廓模板（原 6 阶色板）
    return F.make_redstone_powder(
        REFINED_PAL[item_id], REFINED_POWDER_REDSTONE_VARIANT[item_id])


# 2026-12-30 用户确认「主推 A」的 6 件点名精制矿（其余：粉状 4 件 / 旧碎块 2 件）。
REFINED_BLOCK_A = frozenset(("refined_nickel", "refined_wolframite",
                             "refined_ilmenite", "refined_manganese",
                             "refined_cobalt", "refined_molybdenite"))

REFINED_BUILDERS = {}
for _i, _rid in enumerate(REFINED_ORDER):
    if _rid in REFINED_POWDER:
        REFINED_BUILDERS[_rid] = (lambda rid: (lambda: make_refined_powder(rid)))(_rid)
    elif _rid in REFINED_BLOCK_A:
        REFINED_BUILDERS[_rid] = (lambda rid: (lambda: make_refined_block(rid)))(_rid)
    else:
        # 旧碎粒：仅 cassiterite / galena（用户未确认改动）保留原 style/seed。
        REFINED_BUILDERS[_rid] = (
            lambda rid, style: (lambda: make_refined_chunk(
                REFINED_PAL[rid], 9300 + style * 17, style)))(_rid, _i)


# ══════════════════════════════════════════════════════════════════════
#  校验
# ══════════════════════════════════════════════════════════════════════

def block_stats(im):
    return {
        "unique": R.unique_colors(im),
        "near_white": R.near_white_count(im),
        "change": R.change_rate(im),
        "flat": R.biggest_flat(im),
        "seam": R.seam_ratio(im),
        "border": R.border_bias(im),
        "edge": R.edge_delta(im),
    }


def item_stats(im):
    m = metrics(im)
    return {
        "unique": R.unique_colors(im),
        "near_white": R.near_white_count(im),
        "iso": m["iso"],
        "dark": m["dark"],
        "lum_med": m["lum_med"],
    }


def validate_blocks(blocks, masks, hosts, problems, notes):
    for ore in ORES:
        for suffix in ("A", "B"):
            key = "%s-%s" % (ore, suffix)
            im = blocks[key]
            st = block_stats(im)
            if im.size != (16, 16):
                problems.append("%s 尺寸 %s 不是 16×16" % (key, im.size))
            if st["near_white"]:
                problems.append("%s 近白像素 %d" % (key, st["near_white"]))
            if suffix == "B":
                if not 6 <= st["unique"] <= 12:
                    problems.append("%s 独占色 %d（B 要求 6~12）"
                                    % (key, st["unique"]))
            else:
                host_unique = R.unique_colors(hosts[ore])
                ore_colors = len(ORE_PAL[ore]) if ore != "fluorite" else 6
                cap = max(14, host_unique + ore_colors)
                if not 6 <= st["unique"] <= cap:
                    problems.append("%s 独占色 %d（A 上限 %d）"
                                    % (key, st["unique"], cap))
                if st["unique"] > 14:
                    notes.append(
                        "%s 独占色 %d：宿主底图本身 %d 色（Create 石灰岩"
                        "是高噪声贴图），自绘矿点只增加 %d 色；该块不适用"
                        " 14 色上限。"
                        % (key, st["unique"], host_unique, ore_colors))
            if st["change"] < 0.45:
                problems.append("%s 变化率 %.2f < 0.45" % (key, st["change"]))
            if st["flat"] > 48:
                problems.append("%s 最大同色连片 %d > 48"
                                % (key, st["flat"]))
            if st["seam"] > 1.35:
                problems.append("%s 接缝比 %.2f > 1.35" % (key, st["seam"]))
            if st["border"] > 0.20:
                problems.append("%s 边缘偏置 %.2f > 0.20"
                                % (key, st["border"]))
        # A/B 矿点 mask 与明暗分面必须完全一致
        if masks[ore + "-A"] != masks[ore + "-B"]:
            problems.append("%s A/B 矿点 mask 不一致" % ore)
        if blocks[ore + "-A"].tobytes() == blocks[ore + "-B"].tobytes():
            problems.append("%s A/B 图像完全相同（B 母岩没生效）" % ore)


def validate_c_blocks(blocks, layouts, problems, notes):
    seen = {}
    for ore in C_ALL_IDS:
        im = blocks[ore]
        st = block_stats(im)
        spec = C_ALL_SPEC[ore]
        if im.size != (16, 16):
            problems.append("%s-C 尺寸 %s 不是 16×16" % (ore, im.size))
        if st["near_white"]:
            problems.append("%s-C 近白像素 %d" % (ore, st["near_white"]))
        if not 6 <= st["unique"] <= 14:
            problems.append("%s-C 色阶 %d（要求 6~14）"
                            % (ore, st["unique"]))
        if st["change"] < 0.45:
            problems.append("%s-C 变化率 %.2f < 0.45"
                            % (ore, st["change"]))
        if st["flat"] > 48:
            problems.append("%s-C 最大同色连片 %d > 48"
                            % (ore, st["flat"]))
        if st["seam"] > 1.35:
            problems.append("%s-C 接缝比 %.2f > 1.35"
                            % (ore, st["seam"]))
        if st["border"] > 0.20:
            problems.append("%s-C 边缘偏置 %.2f > 0.20"
                            % (ore, st["border"]))
        if not 4 <= len(layouts[ore]) <= 6:
            problems.append("%s-C 簇数 %d 不在 4~6"
                            % (ore, len(layouts[ore])))
        if len(layouts[ore]) != spec["clusters"]:
            problems.append("%s-C 簇数 %d != spec %d"
                            % (ore, len(layouts[ore]), spec["clusters"]))
        digest = hashlib.md5(im.tobytes()).hexdigest()
        if digest in seen:
            problems.append("%s-C 与 %s-C 像素完全相同"
                            % (ore, seen[digest]))
        seen[digest] = ore
    # 萤石必须真正交替紫/青
    if C_SPEC["fluorite"]["alt"] is None:
        problems.append("fluorite 没有 altPalette")
    else:
        pals = {tuple(c["palette"]) for c in layouts["fluorite"]}
        if len(pals) != 2:
            problems.append("萤石没有交替紫/青（实际 %d 套）" % len(pals))


def validate_refined_items(items, problems, seen=None):
    """30-B2 精制矿：近白 0、色阶 ≥4、孤立像素率按粉/块分档、md5 不重复。
    2026-12-30：6 件 A 方案（精矿块+伴粒）iso=0；旧碎粒 2 件沿用 ≤0.0664 上限。"""
    seen = {} if seen is None else seen
    for item_id in REFINED_ORDER:
        im = items[item_id]
        st = item_stats(im)
        cap = 0.18 if item_id in REFINED_POWDER else 0.0664
        if im.size != (16, 16):
            problems.append("%s 尺寸 %s 不是 16×16" % (item_id, im.size))
        if st["near_white"]:
            problems.append("%s 近白像素 %d" % (item_id, st["near_white"]))
        if st["iso"] > cap:
            problems.append("%s 孤立像素率 %.4f > %.4f"
                            % (item_id, st["iso"], cap))
        if st["unique"] < 4:
            problems.append("%s 只用 %d 色（要求 ≥4）"
                            % (item_id, st["unique"]))
        digest = hashlib.md5(im.tobytes()).hexdigest()
        if digest in seen:
            problems.append("%s 与 %s 像素完全相同"
                            % (item_id, seen[digest]))
        seen[digest] = item_id


def validate_items(items, problems):
    seen = {}
    for item_id in ITEM_ORDER:
        im = items[item_id]
        st = item_stats(im)
        cap = 0.18 if item_id in POWDER_ITEMS else 0.0664
        if im.size != (16, 16):
            problems.append("%s 尺寸 %s 不是 16×16" % (item_id, im.size))
        if st["near_white"]:
            problems.append("%s 近白像素 %d" % (item_id, st["near_white"]))
        if st["iso"] > cap:
            problems.append("%s 孤立像素率 %.4f > %.4f"
                            % (item_id, st["iso"], cap))
        if st["unique"] < 4:
            problems.append("%s 只用 %d 色（要求 ≥4）"
                            % (item_id, st["unique"]))
        digest = hashlib.md5(im.tobytes()).hexdigest()
        if digest in seen:
            problems.append("%s 与 %s 像素完全相同"
                            % (item_id, seen[digest]))
        seen[digest] = item_id


# ══════════════════════════════════════════════════════════════════════
#  证据图
# ══════════════════════════════════════════════════════════════════════

BG = (232, 232, 230, 255)
INK = (40, 40, 40, 255)


def _font():
    try:
        return ImageFont.load_default()
    except Exception:
        return None


def grid_sheet(entries, path, scale=8, cols=5, base=16, gap=12):
    """entries = [(label, image)]；base 是单块原始边长（16 或 32）。"""
    tile = base * scale
    rows = (len(entries) + cols - 1) // cols
    label_h = 14
    W = cols * tile + (cols - 1) * gap + 16
    H = rows * (tile + label_h) + (rows - 1) * gap + 16
    img = Image.new("RGBA", (W, H), BG)
    draw = ImageDraw.Draw(img)
    font = _font()
    for i, (label, im) in enumerate(entries):
        r, c = divmod(i, cols)
        x = 8 + c * (tile + gap)
        y = 8 + r * (tile + label_h + gap)
        big = im.resize((tile, tile), Image.NEAREST)
        img.paste(big, (x, y), big)
        if font is not None:
            draw.text((x, y + tile + 2), label, fill=INK, font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    _write_bytes_if_changed(path, buf.getvalue())
    return path


def tiled_2x2(im):
    tiled = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for ty in range(2):
        for tx in range(2):
            tiled.paste(im, (tx * 16, ty * 16))
    return tiled


def build_ingot_evidence(items):
    """原版 iron/gold/copper 锭 + 11 件我方锭，并排 8×（同语言核对）。"""
    entries = []
    for name in ("iron_ingot", "gold_ingot", "copper_ingot"):
        im = R.load_vanilla_item(name)
        if im is None:
            raise SystemExit("读不到原版 %s（锭对照图需要）" % name)
        entries.append(("V " + name, im))
    for iid in INGOT_SHEET_IDS:
        im = items.get(iid)
        if im is None:
            im = F.make_vanilla_box_ingot(F.INGOT_PALETTES[iid], "6")
        entries.append((iid, im))
    return grid_sheet(
        entries, os.path.join(OUT, "ore-ingots-vs-vanilla-8x.png"),
        scale=8, cols=7, gap=10)


def build_evidence(blocks, hosts, items):
    made = []

    # 3 张 A / 3 张 B 方块 8×
    made.append(grid_sheet(
        [("%s-A" % o, blocks[o + "-A"]) for o in ORES],
        os.path.join(OUT, "ore-A-blocks-8x.png"), scale=8, cols=3))
    made.append(grid_sheet(
        [("%s-B" % o, blocks[o + "-B"]) for o in ORES],
        os.path.join(OUT, "ore-B-blocks-8x.png"), scale=8, cols=3))

    # 每矿 A/B 两列 16×：3 行 × 2 列，左 A 右 B
    ab_entries = []
    for o in ORES:
        ab_entries.append(("%s A" % o, blocks[o + "-A"]))
        ab_entries.append(("%s B" % o, blocks[o + "-B"]))
    made.append(grid_sheet(
        ab_entries, os.path.join(OUT, "ore-AB-16x.png"),
        scale=16, cols=2, gap=14))

    # 每张 A/B 的 2×2 平铺（看接缝），4×
    tile_entries = []
    for o in ORES:
        tile_entries.append(("%s-A tiled" % o, tiled_2x2(blocks[o + "-A"])))
        tile_entries.append(("%s-B tiled" % o, tiled_2x2(blocks[o + "-B"])))
    made.append(grid_sheet(
        tile_entries, os.path.join(OUT, "ore-tiling-4x.png"),
        scale=4, cols=2, base=32, gap=14))

    # 与宿主石并排：原版 granite/deepslate + Create limestone + 3 张 A/B
    vanilla = [("V granite", hosts["cassiterite"]),
               ("V deepslate", hosts["galena"]),
               ("V limestone (Create)", hosts["fluorite"])]
    made.append(grid_sheet(
        vanilla + [("%s-A" % o, blocks[o + "-A"]) for o in ORES],
        os.path.join(OUT, "ore-vs-vanilla-A.png"), scale=8, cols=6, gap=10))
    made.append(grid_sheet(
        vanilla + [("%s-B" % o, blocks[o + "-B"]) for o in ORES],
        os.path.join(OUT, "ore-vs-vanilla-B.png"), scale=8, cols=6, gap=10))

    # 29 个产物 8×（四行八列，末行 5 个）
    made.append(grid_sheet(
        [(iid, items[iid]) for iid in ITEM_ORDER],
        os.path.join(OUT, "ore-items-29x8.png"), scale=8, cols=8, gap=10))

    # 11 件锭与原版 iron/gold/copper 锭并排（同语言核对）
    made.append(build_ingot_evidence(items))

    # 3 张 A 的等轴测
    made.append(R.iso_sheet(
        [("%s-A" % o, blocks[o + "-A"]) for o in ORES],
        os.path.join(OUT, "ore-iso.png"), scale=8, gap=18))
    return made


def c_ref_entries():
    """原版 granite/deepslate/calcite/tuff + Create limestone（只读）。"""
    entries = []
    for name in ("granite", "deepslate", "calcite", "tuff"):
        im = R.load_vanilla(name)
        if im is None:
            raise SystemExit("读不到原版参照 %s（并排图需要）" % name)
        entries.append(("V " + name, im))
    entries.append(("Create limestone", load_host_base("fluorite")))
    return entries


def build_c_evidence(blocks):
    made = []

    # 12 张 C 8×（两行六列）
    made.append(grid_sheet(
        [("%s-C" % o, blocks[o]) for o in ORE_IDS],
        os.path.join(OUT, "ore-C-blocks-8x.png"),
        scale=8, cols=6, gap=12))

    # 每张 2×2 平铺（看接缝），4×
    made.append(grid_sheet(
        [("%s-C tiled" % o, tiled_2x2(blocks[o])) for o in ORE_IDS],
        os.path.join(OUT, "ore-C-tiling-4x.png"),
        scale=4, cols=4, base=32, gap=14))

    # 12 个 cube_all 等轴测
    made.append(R.iso_sheet(
        [("%s-C" % o, blocks[o]) for o in ORE_IDS],
        os.path.join(OUT, "ore-C-iso.png"), scale=8, gap=14))

    # 原版/Create 宿主石 + 12 张 C 并排（8×，一行）
    entries = c_ref_entries() + [("%s-C" % o, blocks[o]) for o in ORE_IDS]
    made.append(grid_sheet(
        entries, os.path.join(OUT, "ore-C-vs-vanilla.png"),
        scale=8, cols=17, gap=8))

    # ── 30-B1 稀土 2 张：独立证据图，不挤进 O1 的 12 列版式 ──────────
    made.append(grid_sheet(
        [("%s-C" % o, blocks[o]) for o in RARE_IDS],
        os.path.join(OUT, "ore-RE-blocks-8x.png"), scale=8, cols=2, gap=14))
    made.append(grid_sheet(
        [("%s-C tiled" % o, tiled_2x2(blocks[o])) for o in RARE_IDS],
        os.path.join(OUT, "ore-RE-tiling-4x.png"),
        scale=4, cols=2, base=32, gap=14))
    made.append(R.iso_sheet(
        [("%s-C" % o, blocks[o]) for o in RARE_IDS],
        os.path.join(OUT, "ore-RE-iso.png"), scale=8, gap=18))
    # 母岩并排：原版 granite / 方解石 + Create 石灰岩 + 2 张稀土 C
    host_entries = [("V granite", R.load_vanilla("granite")),
                    ("V calcite", R.load_vanilla("calcite")),
                    ("Create limestone", load_host_base("fluorite"))]
    host_entries += [("%s-C" % o, blocks[o]) for o in RARE_IDS]
    made.append(grid_sheet(
        host_entries, os.path.join(OUT, "ore-RE-vs-vanilla.png"),
        scale=8, cols=5, gap=10))
    return made


def build_refined_evidence(items):
    """30-B2 精制矿 12 张 8× 并排证据图。"""
    return grid_sheet(
        [(rid, items[rid]) for rid in REFINED_ORDER],
        os.path.join(OUT, "ore-refined-12x8.png"), scale=8, cols=6, gap=10)


# ══════════════════════════════════════════════════════════════════════
#  落盘 / 幂等
# ══════════════════════════════════════════════════════════════════════

def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_path(path):
    """硬保险：只允许写 预览/矿石-资产/ 下。"""
    p = os.path.abspath(path)
    root = os.path.abspath(OUT)
    if not (p == root or p.startswith(root + os.sep)):
        raise AssertionError("拒绝写入预览目录之外：%s" % p)
    return p


def rel_root(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def safe_game_path(ore):
    """硬保险：游戏贴图只允许写 O1 12 个 + 30-B1 稀土 2 个 id。"""
    if ore not in C_ALL_IDS:
        raise AssertionError("游戏贴图只允许 O1 12 + 稀土 2 个矿石：%r" % ore)
    p = os.path.abspath(os.path.join(GAME_TEX_DIR, ore + ".png"))
    root = os.path.abspath(GAME_TEX_DIR)
    if not (p == root or p.startswith(root + os.sep)):
        raise AssertionError("拒绝写入游戏贴图目录之外：%s" % p)
    return p


def _write_bytes_if_changed(path, data):
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)
    return True


def save_png(path, im):
    safe_path(path)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    _write_bytes_if_changed(path, buf.getvalue())


def save_c_blocks(blocks, problems):
    """预览 C 先落盘，再把同一份字节复制到游戏贴图（同源、逐字节相同）。"""
    os.makedirs(GAME_TEX_DIR, exist_ok=True)
    for ore in C_ALL_IDS:
        preview = os.path.join(OUT, "%s-C.png" % ore)
        save_png(preview, blocks[ore])
        game = safe_game_path(ore)
        with open(preview, "rb") as fp:
            data = fp.read()
        _write_bytes_if_changed(game, data)
        if md5_of(preview) != md5_of(game):
            problems.append("%s 游戏贴图与预览 C 不一致" % ore)


# ── 30-B1 稀土：模型 / blockstate / 物品模型 / 掉落表 ───────────────────
# 形态与 O1 的 12 组逐字节同款（单变体 ""、cube_all、物品继承方块、
# 掉自身 + survives_explosion），只是由本脚本落盘，保证「生成器是唯一写口」。

def _rare_json_targets(ore):
    """返回 (路径, 内容) 四元组；路径硬保险只允许稀土 2 个 id。"""
    if ore not in RARE_IDS:
        raise AssertionError("稀土 JSON 只允许 monazite / bastnasite：%r" % ore)
    blockstate = {
        "variants": {"": {"model": "unit_operations:block/" + ore}},
    }
    block_model = {
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "unit_operations:block/" + ore},
    }
    item_model = {"parent": "unit_operations:block/" + ore}
    loot = {
        "type": "minecraft:block",
        "pools": [
            {
                "bonus_rolls": 0.0,
                "conditions": [
                    {"condition": "minecraft:survives_explosion"},
                ],
                "entries": [
                    {
                        "type": "minecraft:item",
                        "name": "unit_operations:" + ore,
                    },
                ],
                "rolls": 1.0,
            },
        ],
    }
    return [
        (os.path.join(GAME_BLOCKSTATE_DIR, ore + ".json"), blockstate),
        (os.path.join(GAME_MODEL_BLOCK_DIR, ore + ".json"), block_model),
        (os.path.join(GAME_MODEL_ITEM_DIR, ore + ".json"), item_model),
        (os.path.join(DATA_LOOT_DIR, ore + ".json"), loot),
    ]


def _safe_write_json(path, data):
    """写 2 空格缩进 + 结尾换行的 JSON（与 O1 现有文件逐字节同款）。"""
    p = os.path.abspath(path)
    allowed_roots = [GAME_BLOCKSTATE_DIR, GAME_MODEL_BLOCK_DIR,
                     GAME_MODEL_ITEM_DIR, DATA_LOOT_DIR]
    if not any(p.startswith(os.path.abspath(r) + os.sep) for r in allowed_roots):
        raise AssertionError("拒绝写入稀土 JSON 目录之外：%s" % p)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    _write_bytes_if_changed(p, text.encode("utf-8"))
    return p


def save_rare_json(problems):
    """落盘稀土 2×4 JSON，并回读校验形态（防止生成器与自测口径漂移）。"""
    written = []
    for ore in RARE_IDS:
        for path, data in _rare_json_targets(ore):
            written.append(_safe_write_json(path, data))
    # 回读：blockstate 单变体、模型 cube_all、物品继承、掉落掉自身
    for ore in RARE_IDS:
        bs = json.loads(_read_text(os.path.join(
            GAME_BLOCKSTATE_DIR, ore + ".json")))
        bm = json.loads(_read_text(os.path.join(
            GAME_MODEL_BLOCK_DIR, ore + ".json")))
        im = json.loads(_read_text(os.path.join(
            GAME_MODEL_ITEM_DIR, ore + ".json")))
        lt = json.loads(_read_text(os.path.join(
            DATA_LOOT_DIR, ore + ".json")))
        if bs.get("variants", {}).get("", {}).get("model") != \
                "unit_operations:block/" + ore:
            problems.append("%s blockstate 回读不符" % ore)
        if bm.get("parent") != "minecraft:block/cube_all" or \
                bm.get("textures", {}).get("all") != "unit_operations:block/" + ore:
            problems.append("%s 方块模型回读不符" % ore)
        if im.get("parent") != "unit_operations:block/" + ore:
            problems.append("%s 物品模型回读不符" % ore)
        entry = lt.get("pools", [{}])[0].get("entries", [{}])[0]
        if entry.get("name") != "unit_operations:" + ore:
            problems.append("%s 掉落表回读不符" % ore)
    return written


def _read_text(path):
    with open(path, encoding="utf-8") as fp:
        return fp.read()


def safe_game_item_path(item_id):
    """硬保险：物品贴图只允许写这 29 个产物 id。"""
    if item_id not in ITEM_ORDER:
        raise AssertionError("游戏物品贴图只允许 29 个产物：%r" % item_id)
    p = os.path.abspath(os.path.join(GAME_ITEM_TEX_DIR, item_id + ".png"))
    root = os.path.abspath(GAME_ITEM_TEX_DIR)
    if not (p == root or p.startswith(root + os.sep)):
        raise AssertionError("拒绝写入游戏物品贴图目录之外：%s" % p)
    return p


def safe_refined_item_path(item_id):
    """硬保险：精制矿只允许写 REFINED_ORDER 的 12 张 item 贴图。"""
    if item_id not in REFINED_ORDER:
        raise AssertionError("精制矿贴图只允许 12 个 id：%r" % item_id)
    p = os.path.abspath(os.path.join(GAME_ITEM_TEX_DIR, item_id + ".png"))
    root = os.path.abspath(GAME_ITEM_TEX_DIR)
    if not (p == root or p.startswith(root + os.sep)):
        raise AssertionError("拒绝写入游戏物品贴图目录之外：%s" % p)
    return p


def save_refined_items(items, problems):
    """精制矿：预览 item 先落盘 → 同字节复制到游戏 textures/item；
    同时写 models/item/<id>.json（item/generated + 自身图标）。"""
    os.makedirs(GAME_ITEM_TEX_DIR, exist_ok=True)
    os.makedirs(GAME_MODEL_ITEM_DIR, exist_ok=True)
    written = []
    for item_id in REFINED_ORDER:
        preview = os.path.join(ITEM_OUT, item_id + ".png")
        save_png(preview, items[item_id])
        game = safe_refined_item_path(item_id)
        with open(preview, "rb") as fp:
            data = fp.read()
        _write_bytes_if_changed(game, data)
        if md5_of(preview) != md5_of(game):
            problems.append("%s 精制矿贴图与预览不一致" % item_id)
        model = {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "unit_operations:item/" + item_id},
        }
        mp = os.path.abspath(os.path.join(GAME_MODEL_ITEM_DIR,
                                          item_id + ".json"))
        if not mp.startswith(os.path.abspath(GAME_MODEL_ITEM_DIR) + os.sep):
            raise AssertionError("拒绝写入精制矿模型目录之外：%s" % mp)
        _write_bytes_if_changed(
            mp, (json.dumps(model, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        written.append(game)
        written.append(mp)
    return written


def save_items(items, problems):
    """预览物品先落盘，再把同一份字节复制到游戏 textures/item（逐字节相同）。"""
    os.makedirs(GAME_ITEM_TEX_DIR, exist_ok=True)
    for item_id in ITEM_ORDER:
        preview = os.path.join(ITEM_OUT, item_id + ".png")
        save_png(preview, items[item_id])
        game = safe_game_item_path(item_id)
        with open(preview, "rb") as fp:
            data = fp.read()
        _write_bytes_if_changed(game, data)
        if md5_of(preview) != md5_of(game):
            problems.append("%s 游戏物品贴图与预览不一致" % item_id)


def save_text(path, text):
    safe_path(path)
    _write_bytes_if_changed(path, text.encode("utf-8"))


def build_report(blocks, items, hosts, notes, c_blocks, c_layouts):
    lines = []
    lines.append("# O1 矿石 · C 方案 12 张 + 稀土 2 张 + 29 件产物图标")
    lines.append("")
    lines.append("本轮产设计预览资产：`预览/矿石-资产/`；O1 12 张 + 30-B1 稀土 "
                 "2 张 C 方块贴图同源写入 `textures/block/`，29 张产物图标"
                 "同源写入 `textures/item/`。稀土 2 个 id 的模型 / "
                 "blockstate / 物品模型 / 掉落表也由本脚本落盘；lang / "
                 "Java / worldgen / 标签 / 配方不写。")
    lines.append("")
    lines.append("## C 方块（16×16，14 张 = O1 12 + 稀土 2）")
    lines.append("")
    lines.append("| 贴图 | 母岩 | 形态 | 簇 | 色阶 | 近白 | 变化率 | "
                 "最大连片 | 接缝比 | 边缘偏置 |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for ore in C_ALL_IDS:
        st = block_stats(c_blocks[ore])
        spec = C_ALL_SPEC[ore]
        lines.append("| %s-C | %s | %s | %d | %d | %d | %.2f | %d | "
                     "%.2f | %.2f |"
                     % (ore, spec["host"], spec["pattern"],
                        len(c_layouts[ore]), st["unique"], st["near_white"],
                        st["change"], st["flat"], st["seam"], st["border"]))
    lines.append("")
    lines.append("口径：母岩用 `gen_rock_assets._natural` 自绘（7 同族色阶、"
                 "1–2px 不规则颗粒、无统一外框、wrap 安全），每张独立母岩 "
                 "seed；矿点色板取自 `工具/ore_design.json` 的 "
                 "`texture.palette`，萤石交替 `altPalette` 紫/青；"
                 "30-B1 稀土 2 张的色板取自 "
                 "`工具/phase30b_rare_earth_design.json`（独居石黄褐/红褐"
                 "粒状、氟碳铈矿淡黄褐立方晶暗棱）；"
                 "14 张矿点 seed 独立，形状放置用跨边界取模：越过图边的"
                 "矿点必须在对边同一坐标成对出现，半截矿点的锚点拒绝，"
                 "2×2 平铺无十字接缝。")
    lines.append("")
    lines.append("## 精制矿（30-B2，12 张）")
    lines.append("")
    lines.append("| 图标 | 族 | 色阶 | 近白 | 孤立像素率 | 上限 | 暗占比 |")
    lines.append("|---|---|---:|---:|---:|---:|---:|")
    for item_id in REFINED_ORDER:
        # 精制矿图标在 items 里（不是 c_blocks）；这里用 items 统计数据。
        st = item_stats(items[item_id])
        cap = 0.18 if item_id in REFINED_POWDER else 0.0664
        lines.append("| %s | %s | %d | %d | %.4f | %.4f | %.3f |"
                     % (item_id, "粉" if item_id in REFINED_POWDER else "块状",
                        st["unique"], st["near_white"], st["iso"], cap,
                        st["dark"]))
    lines.append("")
    lines.append("口径：矿 → 粉碎 1.75× → 精制 → 2×，总约 3.5×（初版路线，"
                 "数值细调留后续段）。2026-12-30 起：4 件粉状用 "
                 "`make_refined_powder`（原版红石粉 88px 轮廓模板 + 6 阶原色板，"
                 "2026-12-30 已更新、本次不动）；6 件点名精制矿（镍/钨锰铁/钛铁/"
                 "锰/钴/辉钼矿）改 A 方案「精矿块 + 伴粒」（8 阶同族色板 + 手绘 "
                 "runs + 1px 暗轮廓 + 成片亮面/高光带/玫瑰脉带/银蓝叠板层理，"
                 "确定性无随机）；锡石/方铅矿 2 件用户未确认改动，保留旧四锚点"
                 "小碎块（`make_refined_chunk`）。全部近白 0；A 方案 iso 0、"
                 "色数 5–8、最亮通道 ≤236。")
    lines.append("")
    lines.append("## 产物图标（16×16，29 张）")
    lines.append("")
    lines.append("| 图标 | 族 | 色阶 | 近白 | 孤立像素率 | 上限 | 暗占比 |")
    lines.append("|---|---|---:|---:|---:|---:|---:|")
    for item_id in ITEM_ORDER:
        st = item_stats(items[item_id])
        cap = 0.18 if item_id in POWDER_ITEMS else 0.0664
        lines.append("| %s | %s | %d | %d | %.4f | %.4f | %.3f |"
                     % (item_id, ITEM_FAMILY[item_id], st["unique"],
                        st["near_white"], st["iso"], cap, st["dark"]))
    lines.append("")
    lines.append("口径：锭用 `gen_fab_items.make_vanilla_ingot` 原版锭外形"
                 "（斜置 3D 长条：上长边顶面受光 / 中间正面 / 右下暗面 / "
                 "右上与左下端面 / 1px 同族暗边），每件用 6 阶金属色板"
                 "区分色相（见下节）；粒为大块 + 小块的"
                 "不规则组合，3–4 颗、同族色阶，每颗高光位置不同；粗矿/"
                 "精矿按矿物形态单独画（黄铜立方、黑褐板状、金属砂粒、"
                 "银蓝片状、细粒堆等）；粉用 `make_vanilla_powder`"
                 "（红石粉/萤石粉口径，6 阶颗粒堆 + 堆外散粒）；硼砂用 "
                 "2×2 晶粒拼簇，磷矿石用灰绿块状。全部透明背景、无 random。")
    lines.append("")
    lines.append("## 锭外形（原版参考，11 件）")
    lines.append("")
    lines.append("口径：11 件锭共用 `gen_fab_items.make_vanilla_ingot` 的"
                 "斜置 3D 长条轮廓（参考原版 iron/gold/copper_ingot 的轮廓"
                 "与明暗语言：上长边顶面受光、中间正面、右下暗面、右上与"
                 "左下端面、1px 同族暗边；不复制原版像素与色板）。每件 6 阶"
                 "同族色板，透明背景、无 random。Tungsten/Titanium/"
                 "Molybdenum/nickel_superalloy 四件的游戏贴图由 "
                 "`gen_advanced_materials.py` 写，此目录保留同源预览。")
    lines.append("")
    lines.append("| 锭 | 色板（暗→亮） | 色阶 | 近白 | 孤立像素率 | 暗占比 |")
    lines.append("|---|---|---:|---:|---:|---:|")
    for iid in INGOT_SHEET_IDS:
        pal = F.INGOT_PALETTES[iid]
        im = items.get(iid)
        if im is None:
            im = F.make_vanilla_box_ingot(pal, "6")
        st = item_stats(im)
        pal_txt = " ".join("%02x%02x%02x" % c for c in pal)
        lines.append("| %s | `%s` | %d | %d | %.4f | %.3f |"
                     % (iid, pal_txt, st["unique"], st["near_white"],
                        st["iso"], st["dark"]))
    lines.append("")
    lines.append("原版并排核对见 `ore-ingots-vs-vanilla-8x.png`"
                 "（V iron/gold/copper + 11 件我方锭，8×）。")
    lines.append("")
    lines.append("## 结论")
    lines.append("")
    lines.append("- 14 张 C 全部 16×16、近白 0、色阶 6~14、变化率 ≥0.45、"
                 "最大连片 ≤48、接缝比 ≤1.35、边缘偏置 ≤0.20（脚本断言）。")
    lines.append("- 母岩：granite / deepslate / limestone / sandstone / stone "
                 "五组 7 阶色板；14 张各用独立 seed，不复制原版底图。")
    lines.append("- 矿点：granular（锡石）、cubic（方铅矿/萤石/硫铁矿/硼砂）、"
                 "prismatic（磷灰石）、tabular（钨锰铁矿）、metallic"
                 "（钛铁矿/辉钼矿）、earthy（镍/钴）、dendritic（锰）；"
                 "每种矿的亮面位置、暗棱方向与尺寸单独设计。")
    lines.append("- 矿点跨边界取模：越过图边的矿点在对边同一坐标成对出现，"
                 "半截矿点被拒绝；母岩噪声按 16 周期 wrap，2×2 平铺"
                 "不会出现十字接缝。")
    lines.append("- 游戏贴图与预览同源写盘：14 张 C 方块进 `textures/block/`，"
                 "29 张产物图标进 `textures/item/`，逐字节相同（脚本校验 md5）。")
    lines.append("- 14 张 C 方块 md5 互不重复；29 张图标 md5 互不重复。")
    lines.append("- 30-B1 稀土 2 个 id 的模型 / blockstate / 物品模型 / 掉落表"
                 "由本脚本落盘并回读校验（O1 12 组为历史手写，不回写）。")
    lines.append("- 29 张产物全部 16×16、近白 0、色阶 ≥4；粗矿/粒/锭/块状"
                 "孤立像素率 0，粉状 ≤0.18（脚本断言）。")
    lines.append("- 四族分开设计：锭 7 件（统一原版锭外形，6 阶金属色板"
                 "逐件区分色相；与难熔金属三锭 + 高温合金锭同模板，见 "
                 "`ore-ingots-vs-vanilla-8x.png`）、"
                 "粒 6 件（新镍/锰/钴各 4 颗不规则小粒，历史锡/铅保留 A2 "
                 "两粒、银 3 粒；每颗高光位置不同）、粗矿/精矿 11 件"
                 "（每种矿物单独形态）、粉 3 件（各自颗粒堆轮廓与散粒位置不同）。")
    lines.append("- 历史 A/B 三矿保留为对照；现有 10 件产物图标按原像素保留，"
                 "新 19 件与它们同口径补全。")
    for note in notes:
        lines.append("- " + note)
    lines.append("")
    lines.append("## 待拍板 / 识别度弱项")
    lines.append("")
    lines.append("1. **银锭 / 锡锭**：银（58~216 冷亮银灰，最高档偏蓝）与"
                 "锡（60~200 暖银灰，红绿高于蓝）外形完全同模板，只靠冷暖"
                 "与明度差；若实机难分，建议银锭再冷/亮一档，锡锭再暖一档。")
    lines.append("2. **铅锭 / 焊锡锭**：铅（48~170 蓝灰，整体压暗）与焊锡"
                 "（66~190 暖灰，红绿高于蓝）明度仍接近；焊锡是锡铅中间调，"
                 "若难分，建议焊锡再加锡的暖度或铅锭再蓝/再暗一档。")
    lines.append("3. **硫粉 / 钛白粉**：硫粉（暖黄 72~188）与 TiO₂（灰白 "
                 "108~208）色相完全不同，但两者都压成低饱和颗粒堆；若实机"
                 "并排显灰，建议硫粉提高黄相差、TiO₂ 再压亮端。")
    lines.append("4. **钨 / 钼精矿**：两项都是细粒堆，靠黑褐 vs 银蓝拉色相；"
                 "若与粗矿混淆，建议精矿保持细粒、粗矿保持大块，不做同尺寸。")
    lines.append("5. **钛铁矿 / 锰矿粗矿**：深色金属砂/碎块在物品栏格子里偏暗；"
                 "若实机看不清，建议亮端各抬一档（不改形态）。")
    lines.append("6. **自绘母岩融合度**：五组母岩与 R1 同一噪声语言，"
                 "但与原版 granite/deepslate/calcite/tuff 并排仍需人眼终审"
                 "（见 `ore-C-vs-vanilla.png`）。")
    lines.append("")
    lines.append("## 历史方块样张（A/B 3 矿，保留对照）")
    lines.append("")
    lines.append("| 贴图 | 色阶 | 近白 | 变化率 | 最大连片 | 接缝比 | 边缘偏置 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for ore in ORES:
        for suffix in ("A", "B"):
            key = "%s-%s" % (ore, suffix)
            st = block_stats(blocks[key])
            lines.append("| %s | %d | %d | %.2f | %d | %.2f | %.2f |"
                         % (key, st["unique"], st["near_white"],
                            st["change"], st["flat"], st["seam"],
                            st["border"]))
    lines.append("")
    return "\n".join(lines)


def main():
    print("O1 矿石样张（预览 + 14 张 C：O1 12 + 稀土 2 + 29 张产物图标）：")

    # ── 1) 6 张历史方块：同一份 layout 分别压到 A/B 母岩 ──────────
    hosts = {ore: load_host_base(ore) for ore in ORES}
    b_bases = {ore: make_b_base(ore) for ore in ORES}
    blocks = {}
    masks = {}
    for ore in ORES:
        layout = build_ore_layout(ore)
        im_a, mask_a, tones_a = apply_ore(hosts[ore], layout)
        im_b, mask_b, tones_b = apply_ore(b_bases[ore], layout)
        blocks[ore + "-A"] = im_a
        blocks[ore + "-B"] = im_b
        masks[ore + "-A"] = (frozenset(mask_a), tones_a)
        masks[ore + "-B"] = (frozenset(mask_b), tones_b)
        print("  历史 %-12s 簇=%d 矿点像素=%d"
              % (ore, len(layout), len(mask_a)))

    # ── 2) 29 件产物图标（粗矿/精矿/块状/粒/锭/粉）──────────────
    items = {iid: ITEM_BUILDERS[iid]() for iid in ITEM_ORDER}
    for item_id in ITEM_ORDER:
        st = item_stats(items[item_id])
        print("  图标 %-22s %-4s 色阶=%2d 近白=%d iso=%.4f"
              % (item_id, ITEM_FAMILY[item_id], st["unique"],
                 st["near_white"], st["iso"]))

    # ── 2b) 30-B2 精制矿 12 件（4 粉状 + 6 精矿块 A + 2 旧碎块）──
    refined_items = {rid: REFINED_BUILDERS[rid]() for rid in REFINED_ORDER}
    for item_id in REFINED_ORDER:
        st = item_stats(refined_items[item_id])
        print("  精制 %-22s %-4s 色阶=%2d 近白=%d iso=%.4f"
              % (item_id, "粉" if item_id in REFINED_POWDER else "块状",
                 st["unique"], st["near_white"], st["iso"]))

    # ── 3) 14 张 C 方块（O1 12 + 稀土 2；自绘母岩 + 逐矿特征矿点）──
    c_blocks, c_layouts = build_c_blocks()
    for ore in C_ALL_IDS:
        spec = C_ALL_SPEC[ore]
        n_ore = sum(len(c["cells"]) for c in c_layouts[ore])
        print("  C %-12s host=%-9s %-9s 簇=%d 矿点像素=%d"
              % (ore, spec["host"], spec["pattern"],
                 len(c_layouts[ore]), n_ore))

    # ── 4) 校验（失败非零退出）──────────────────────────────────
    problems = []
    notes = []
    validate_blocks(blocks, masks, hosts, problems, notes)
    validate_items(items, problems)
    validate_refined_items(refined_items, problems)
    validate_c_blocks(c_blocks, c_layouts, problems, notes)
    digests = {}
    for iid in list(ITEM_ORDER) + list(REFINED_ORDER):
        src = items[iid] if iid in items else refined_items[iid]
        digest = hashlib.md5(src.tobytes()).hexdigest()
        if digest in digests:
            problems.append("%s 与 %s 像素完全相同（物品图标不得复用）"
                            % (iid, digests[digest]))
        digests[digest] = iid
    if problems:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(problems))

    # ── 5) 落盘：历史 A/B + 29 物品 + 12 C + 32 游戏贴图 ───────
    for ore in ORES:
        for suffix in ("A", "B"):
            p = os.path.join(OUT, "%s-%s.png" % (ore, suffix))
            save_png(p, blocks[ore + "-" + suffix])
    save_items(items, problems)
    refined_files = save_refined_items(refined_items, problems)
    save_c_blocks(c_blocks, problems)
    rare_json = save_rare_json(problems)
    if problems:
        raise SystemExit("保存后校验失败：\n  - " + "\n  - ".join(problems))

    # ── 6) 证据图 + report ──────────────────────────────────────
    build_evidence(blocks, hosts, items)
    build_c_evidence(c_blocks)
    build_refined_evidence(refined_items)
    # 报告里的精制矿表需要同时看到 O1 的 29 件与 30-B2 的 12 件
    report_items = dict(items)
    report_items.update(refined_items)
    save_text(os.path.join(OUT, "report.md"),
              build_report(blocks, report_items, hosts, notes,
                           c_blocks, c_layouts))

    # ── 7) md5 清单 + 幂等比对 ──────────────────────────────────
    produced = []
    for ore in ORES:
        for suffix in ("A", "B"):
            produced.append("%s-%s.png" % (ore, suffix))
    produced += ["%s-C.png" % ore for ore in C_ALL_IDS]
    produced += ["item/%s.png" % iid for iid in ITEM_ORDER]
    produced += ["item/%s.png" % rid for rid in REFINED_ORDER]
    produced += ["ore-A-blocks-8x.png", "ore-B-blocks-8x.png",
                 "ore-AB-16x.png", "ore-tiling-4x.png",
                 "ore-vs-vanilla-A.png", "ore-vs-vanilla-B.png",
                 "ore-items-29x8.png", "ore-ingots-vs-vanilla-8x.png",
                 "ore-iso.png",
                 "ore-C-blocks-8x.png", "ore-C-tiling-4x.png",
                 "ore-C-iso.png", "ore-C-vs-vanilla.png",
                 "ore-RE-blocks-8x.png", "ore-RE-tiling-4x.png",
                 "ore-RE-iso.png", "ore-RE-vs-vanilla.png",
                 "ore-refined-12x8.png",
                 "report.md"]

    game_rel = [rel_root(safe_game_path(ore)) for ore in C_ALL_IDS]
    game_rel += [rel_root(safe_game_item_path(iid)) for iid in ITEM_ORDER]
    # 30-B2 精制矿：12 张贴图 + 12 个 item 模型
    game_rel += [rel_root(p) for p in refined_files]
    # 稀土 4 类 JSON 也进 manifest，幂等比对覆盖它们
    rare_json_rel = [rel_root(p) for p in rare_json]
    game_rel += rare_json_rel
    hashes = {rel: md5_of(safe_path(os.path.join(OUT, rel)))
              for rel in produced}
    for rel in game_rel:
        hashes[rel] = md5_of(os.path.join(ROOT, rel))
    old = None
    try:
        with open(MANIFEST, encoding="utf-8") as fp:
            old = json.load(fp).get("md5", {})
    except (OSError, ValueError):
        old = None

    print("  md5：")
    for rel in produced:
        print("    %s  %s" % (hashes[rel], rel))
    for rel in game_rel:
        print("    %s  %s" % (hashes[rel], rel))
    if old is None:
        print("  幂等：首次写入 manifest（再跑一次可逐字节比对）")
    else:
        changed = [rel for rel in hashes if old.get(rel) != hashes[rel]]
        if changed:
            print("  幂等：与上次不同 %d 个 -> %s"
                  % (len(changed), ", ".join(changed)))
        else:
            print("  幂等：与上次 manifest 的 %d 个 md5 逐字节一致"
                  % len(hashes))

    save_text(MANIFEST, json.dumps(
        {"generator": "gen_ore_samples.py",
         "output": "预览/矿石-资产 + 14 张 textures/block（O1 12 + 稀土 2）+ "
                   "29 张 O1 textures/item + 12 张精制矿 textures/item + "
                   "12 个精制矿 item 模型 + 稀土 2×4 JSON",
         "md5": hashes},
        indent=2, ensure_ascii=False, sort_keys=True) + "\n")

    print("  共 %d 个预览文件 + %d 个游戏文件（贴图 + 模型/掉落 JSON）"
          % (len(produced) + 1, len(game_rel)))
    for note in notes:
        print("  [备注] " + note)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
