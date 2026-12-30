#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
R1 岩石底座资产生成器（2026-11-22）
================================================

为 5 种天然岩石 + 5 件岩石加工产物生成本轮全部美术资产：

  方块 16×16 贴图      assets/unit_operations/textures/block/<rock>.png
  方块 cube_all 模型   assets/unit_operations/models/block/<rock>.json
  方块 blockstate      assets/unit_operations/blockstates/<rock>.json
  方块物品模型         assets/unit_operations/models/item/<rock>.json
  方块掉落表           data/unit_operations/loot_table/blocks/<rock>.json
  产物 16×16 图标      assets/unit_operations/textures/item/<product>.png
  产物物品模型         assets/unit_operations/models/item/<product>.json

外加三张交付证据（默认写到 预览/岩石-资产/）：
  rock-blocks-8x.png   5 张方块贴图 8× 并排
  rock-items-8x.png    5 张产物图标 8× 并排
  rock-iso.png         5 个 cube_all 方块的等轴测

口径（设计语言规范 + 2026-11-22 用户反馈）：
  - 方块图是**天然岩石**，按原版石头（stone/calcite/tuff/deepslate/terracotta/clay）
    的颗粒度画：6~9 个同族色阶、1~2px 颗粒、色阶之间不规则抖动；
  - **不要**机器结构件的语言：无统一 1px 外框、无长直条纹、无规则网格/圆点阵、
    无大片平涂；
  - 每块保留识别特征，但压到低对比：石英岩短断层理 / 高岭土柔和斑驳 /
    石墨片岩细密片理 / 岩盐不规则立方晶面 / 铝土矿鲕状圆粒；
  - 16×16、wrap 安全（平铺无十字接缝）；
  - 每张独立设计，**禁止**把一张图复制给另一件；
  - 不出现近白（L>0.85 且彩度<0.08）的边线/白点/高光；
  - 孤立像素率 <= 0.0664（物品图标；3 张粉状图标按原版粉末口径
    redstone/glowstone/gunpowder ≈0.09~0.18，单独放宽到 0.18）；
  - 5 张物品图标本轮未改，仍按材质单独调色。

🔴 本脚本只写岩石底座自己的文件名；不会碰上一轮清洗过的旧图集/旧物品。
🔴 幂等：同样的输入跑两次，PNG/JSON 逐字节相同。
🔴 用法（工程根目录）：
      python 工具/gen_rock_assets.py
      python 工具/gen_rock_assets.py --tex-only   # 只重画贴图
      python 工具/gen_rock_assets.py --check      # 只打印，不落盘
      python 工具/gen_rock_assets.py --no-preview # 不写证据图
"""

import io
import json
import math
import os
import sys
import zipfile

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
PREVIEW = os.path.join(ROOT, "预览", "岩石-资产")
MANIFEST = os.path.join(HERE, ".gen_rock_assets.manifest.json")

sys.path.insert(0, HERE)
import gen_litho_process_assets as L  # noqa: E402
import gen_fab_items as F  # noqa: E402  （只借画法；写口仍在本脚本）

_blank = L._blank
_put = L._put
metrics = L.metrics

# 2026-11-23：carbonatite（碳酸岩）作为第 6 种天然岩石，只写方块资源
# （贴图 / cube_all / blockstate / 物品模型 / 掉落），不进 PRODUCTS、
# 不写 crush 配方（稀土化学链在 3a 接）。它由 ModCarbonatite 单独注册。
ROCKS = ["quartzite", "kaolin", "graphite_schist", "halite", "bauxite",
         "carbonatite"]
PRODUCTS = ["salt", "refractory_clay", "graphite_powder", "bauxite_dust", "alumina"]

# 原版参照（只读 jar，用于口径校准与对照图；不参与我方贴图生成）
VANILLA_JAR = os.environ.get(
    "MC_CLIENT_JAR",
    os.path.join(os.path.expanduser("~"), ".gradle", "caches", "neoformruntime",
                 "artifacts", "minecraft_1.21.1_client.jar"),
)
VANILLA_REFS = ["stone", "calcite", "tuff", "deepslate", "terracotta",
                "clay", "granite"]
VANILLA_COMPARE = ["stone", "calcite", "tuff", "deepslate", "terracotta", "clay"]

# ══════════════════════════════════════════════════════════════════════
#  色板（每块 7 个同族色阶，暗 -> 亮；权重给出各阶的占比，中阶最多）
#  全部满足「非近白」：最高阶 L<=0.83（岩盐 0.827）
# ══════════════════════════════════════════════════════════════════════

# 石英岩：暖调浅灰（比原版石头亮、比方解石暗），细碎变质层理
Q_PAL = [(120, 118, 112), (138, 136, 129), (156, 154, 147), (170, 168, 160),
         (184, 182, 174), (196, 194, 186), (204, 202, 194)]
Q_W = [0.09, 0.13, 0.19, 0.18, 0.19, 0.13, 0.09]

# 高岭土：米白偏暖的黏土，柔和斑驳
K_PAL = [(146, 137, 119), (160, 151, 133), (172, 163, 145), (184, 175, 157),
         (194, 185, 167), (202, 193, 175), (208, 200, 183)]
K_W = [0.07, 0.11, 0.18, 0.20, 0.19, 0.14, 0.11]

# 石墨片岩：深灰黑，细密片理，低对比、无亮点
G_PAL = [(40, 42, 44), (48, 50, 52), (56, 58, 60), (64, 66, 68),
         (72, 74, 76), (80, 82, 84), (88, 90, 92)]
G_W = [0.07, 0.13, 0.20, 0.20, 0.19, 0.13, 0.08]

# 岩盐：更冷、更亮的淡暖灰（带一点粉，不偏紫），不规则立方晶面；
# 2026-11-23 二次修：低阶压深一档，让晶面在 16px 下读得出（仍非近白）。
H_PAL = [(156, 146, 142), (170, 160, 156), (184, 174, 170), (196, 186, 181),
         (206, 196, 191), (214, 203, 198), (220, 209, 203)]
H_W = [0.06, 0.11, 0.18, 0.22, 0.20, 0.14, 0.09]

# 铝土矿：低饱和锈红 / 土黄（比原版陶土更低饱和），鲕状圆粒
B_PAL = [(92, 66, 52), (108, 79, 62), (120, 89, 70), (132, 99, 79),
         (144, 110, 89), (155, 122, 99), (166, 138, 112)]
B_W = [0.07, 0.12, 0.19, 0.20, 0.18, 0.14, 0.10]

# 碳酸岩：奶油灰（碳酸盐岩浆岩），细晶斑驳 + 少量方解石细脉；
# 最高阶 L<=0.75，不触近白线。
C_PAL = [(104, 100, 92), (120, 115, 106), (136, 130, 120), (150, 144, 133),
         (164, 157, 145), (178, 170, 157), (190, 182, 168)]
C_W = [0.07, 0.12, 0.19, 0.20, 0.19, 0.14, 0.09]

# 产物图标色板（各自独立）
# 盐（2026-11-23 二次修）：从旧粉灰调改成更冷、更干净的中性晶白。
SALT_BASE = (200, 202, 202)
SALT_HI = (212, 214, 212)
SALT_D = (150, 153, 152)

CLAY_BASE = (188, 148, 112)
CLAY_HI = (210, 176, 140)
CLAY_D = (140, 102, 72)

# 3 张粉状图标：6 阶同族（暗 -> 亮），参考原版红石粉/萤石粉/火药
GPOWDER_PAL = [(22, 24, 28), (38, 42, 48), (56, 61, 69),
               (76, 83, 93), (98, 107, 119), (118, 128, 144)]
BAUX_DUST_PAL = [(66, 48, 38), (84, 61, 47), (104, 76, 58),
                 (124, 93, 72), (146, 114, 90), (168, 138, 112)]
ALUMINA_PAL = [(120, 118, 114), (140, 138, 134), (160, 158, 154),
               (180, 178, 174), (196, 194, 190), (208, 206, 202)]


# ══════════════════════════════════════════════════════════════════════
#  像素工具
# ══════════════════════════════════════════════════════════════════════

def _fill(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _put(im, x, y, c)


def _hline(im, y, x0, x1, c):
    for x in range(x0, x1 + 1):
        _put(im, x, y, c)


def _vline(im, x, y0, y1, c):
    for y in range(y0, y1 + 1):
        _put(im, x, y, c)


# ── 天然岩石噪声：周期性哈希 / 值噪声 / 色阶量化 ─────────────────────
# 全部以 16 为周期 ⇒ 平铺安全；没有 random，跑两次逐字节相同。

def _hash01(x, y, seed):
    """整数哈希 -> [0,1]，同一坐标永远同值（幂等的根）。"""
    n = (x * 374761393 + y * 668265263 + seed * 362437) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def _smooth(t):
    return t * t * (3.0 - 2.0 * t)


def _vnoise2(x, y, px, py, seed):
    """周期值噪声：x 方向 px 格、y 方向 py 格，双线性 + smoothstep。

    px/py 必须整除 16，采样索引取模 ⇒ 左右/上下边缘无缝。
    """
    ux = x * px / 16.0
    uy = y * py / 16.0
    ix, iy = int(math.floor(ux)), int(math.floor(uy))
    tx, ty = ux - ix, uy - iy
    i0, i1 = ix % px, (ix + 1) % px
    j0, j1 = iy % py, (iy + 1) % py
    sx, sy = _smooth(tx), _smooth(ty)
    a = _hash01(i0, j0, seed)
    b = _hash01(i1, j0, seed)
    c = _hash01(i0, j1, seed)
    d = _hash01(i1, j1, seed)
    top = a + (b - a) * sx
    bot = c + (d - c) * sx
    return top + (bot - top) * sy


def _quant(v, weights):
    cum = 0.0
    for i, w in enumerate(weights):
        cum += w
        if v < cum:
            return i
    return len(weights) - 1


def _natural(seed, weights, low=0.52, mid=0.28, fine=0.20,
             low_px=4, low_py=4, mid_px=8, mid_py=8, gain=1.75):
    """三频噪声 -> 色阶索引表。

    low  大团块（4~5px 尺度，构成本块主色区）
    mid  中团块（2~3px 尺度，打碎大团块）
    fine 1px 颗粒（原版石头的细碎抖动）
    gain 对比增益：把集中在 0.5 附近的噪声拉开，保证 6~8 阶都用上。
    """
    out = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            v = (low * _vnoise2(x, y, low_px, low_py, seed)
                 + mid * _vnoise2(x, y, mid_px, mid_py, seed + 11)
                 + fine * (0.65 * _hash01(x, y, seed + 23)
                           + 0.35 * _vnoise2(x, y, 8, 8, seed + 31)))
            v = min(1.0, max(0.0, 0.5 + (v - 0.5) * gain))
            out[y][x] = _quant(v, weights)
    return out


def _foliate(idx, seed, density, seg_min, seg_max, gap_max,
             up=0.6, jitter=0.35, step=1):
    """短、断、错位的层理/片理：每行 2~4px 小段，段间留 1~3px 缺口，
    行内随机上下错 1px；整行只走一遍（取模）⇒ 平铺无缝、无长直条纹。
    step 是层理相对底色的色阶差（1=低对比，2=片理更清楚）。"""
    for y in range(16):
        if _hash01(7, y, seed) >= density:
            continue
        x = int(_hash01(3, y, seed + 1) * 16) % 16
        walked = 0
        light = _hash01(5, y, seed + 2) < up
        while walked < 16:
            seg = seg_min + int(_hash01(x, y, seed + 3)
                                * (seg_max - seg_min + 1))
            for i in range(seg):
                xx = (x + i) % 16
                yy = y
                if _hash01(xx, y, seed + 4) < jitter:
                    yy = (y + (1 if _hash01(xx, y, seed + 5) < 0.5 else -1)) % 16
                idx[yy][xx] = max(0, min(6, idx[yy][xx]
                                         + (step if light else -step)))
            walked += seg
            gap = 1 + int(_hash01(x, y, seed + 6) * gap_max)
            x = (x + seg + gap) % 16
            walked += gap


def _indices_to_image(idx, pal):
    im = _blank()
    px = im.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = pal[idx[y][x]] + (255,)
    return im


# ══════════════════════════════════════════════════════════════════════
#  5 张方块贴图（每张独立种子/特征，无统一外框）
# ══════════════════════════════════════════════════════════════════════

def tex_quartzite():
    """石英岩：浅灰，细碎变质层理（2~4px 段、断口、错位），低对比。"""
    idx = _natural(101, Q_W)
    _foliate(idx, 211, 0.38, 2, 4, 3, up=0.62, jitter=0.30)   # 浅色层理
    _foliate(idx, 233, 0.18, 2, 3, 2, up=0.25, jitter=0.20)   # 少量暗层理
    return _indices_to_image(idx, Q_PAL)


def tex_kaolin():
    """高岭土：米白偏暖，柔和斑驳的黏土颗粒（无层理、无外框）。

    2026-11-23 二次修：提高细颗粒权重 + 加「浅/暗」双向 2×2 软斑，
    压掉第一版偏平的问题（仍低对比、无白点）。
    """
    idx = _natural(307, K_W, low=0.34, mid=0.30, fine=0.36, gain=1.90,
                   low_px=4, low_py=4, mid_px=8, mid_py=6)
    for gy in range(0, 16, 4):
        for gx in range(0, 16, 4):
            if _hash01(gx, gy, 313) > 0.72:
                continue
            cx = (gx + int(_hash01(gx, gy, 317) * 4)) % 16
            cy = (gy + int(_hash01(gx, gy, 331) * 4)) % 16
            up = 1 if _hash01(gx, gy, 337) < 0.5 else -1
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                xx, yy = (cx + dx) % 16, (cy + dy) % 16
                idx[yy][xx] = max(0, min(6, idx[yy][xx] + up))
    return _indices_to_image(idx, K_PAL)


def tex_graphite_schist():
    """石墨片岩：深灰黑，细密片理（2~4px 短段、断口、错位），
    色阶差 2 让片理在 16px 下可辨，仍无亮点。"""
    idx = _natural(401, G_W, low=0.44, mid=0.30, fine=0.26,
                   low_px=4, low_py=2, mid_px=8, mid_py=4)
    _foliate(idx, 419, 0.55, 2, 3, 2, up=0.62, jitter=0.15, step=2)
    _foliate(idx, 431, 0.30, 2, 4, 2, up=0.0, jitter=0.25, step=1)
    return _indices_to_image(idx, G_PAL)


def tex_halite():
    """岩盐：更清晰的立方晶粒（抖动 2~3px 晶面 + 完整单侧暗棱 + 亮角），
    不是网格；只有 5 处 2~3px 解理短痕。

    2026-11-23 二次修：第一版在 16px 下像「极淡暖灰石」；本轮把低阶压深、
    晶面暗棱画完整、亮角提一档 ⇒ 更容易认出是盐（仍非近白、仍原版颗粒度）。
    """
    idx = _natural(503, H_W, low=0.44, mid=0.28, fine=0.28, gain=1.95)
    for gy in range(0, 16, 5):
        for gx in range(0, 16, 5):
            if _hash01(gx, gy, 507) > 0.55:
                continue
            w = 2 + int(_hash01(gx, gy, 509) * 2)
            h = 2 + int(_hash01(gx, gy, 511) * 2)
            ox = (gx + int(_hash01(gx, gy, 513) * 3)) % 16
            oy = (gy + int(_hash01(gx, gy, 517) * 3)) % 16
            lift = 2 if _hash01(gx, gy, 519) < 0.55 else -2
            for dy in range(h):
                for dx in range(w):
                    xx, yy = (ox + dx) % 16, (oy + dy) % 16
                    idx[yy][xx] = max(0, min(6, idx[yy][xx] + lift))
            # 完整单侧暗棱：底边压深 2 档、右边压深 1 档
            for dx in range(w):
                yy = (oy + h - 1) % 16
                xx = (ox + dx) % 16
                idx[yy][xx] = max(0, idx[yy][xx] - 2)
            for dy in range(h):
                yy = (oy + dy) % 16
                xx = (ox + w - 1) % 16
                idx[yy][xx] = max(0, idx[yy][xx] - 1)
            # 受光亮角（左上角 +1）
            idx[oy % 16][ox % 16] = min(6, idx[oy % 16][ox % 16] + 1)
    for k in range(5):                          # 解理短痕 2~3px
        x = int(_hash01(k, 1, 529) * 16)
        y = int(_hash01(k, 2, 529) * 16)
        ln = 2 + int(_hash01(k, 3, 529) * 2)
        vert = _hash01(k, 4, 529) < 0.45
        for i in range(ln):
            xx = (x + (0 if vert else i)) % 16
            yy = (y + (i if vert else 0)) % 16
            idx[yy][xx] = max(0, idx[yy][xx] - 2)
    return _indices_to_image(idx, H_PAL)


def tex_bauxite():
    """铝土矿：低饱和锈红/土黄，1~2px 鲕状圆粒不规则散布 + 土黄斑。"""
    idx = _natural(601, B_W, low=0.42, mid=0.30, fine=0.28,
                   low_px=4, low_py=3)
    # 低频土黄斑：2×2 块，打破单色底
    for gy in range(0, 16, 5):
        for gx in range(0, 16, 5):
            if _hash01(gx, gy, 603) > 0.55:
                continue
            cx = (gx + int(_hash01(gx, gy, 607) * 4)) % 16
            cy = (gy + int(_hash01(gx, gy, 613) * 4)) % 16
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                xx, yy = (cx + dx) % 16, (cy + dy) % 16
                idx[yy][xx] = min(6, idx[yy][xx] + 1)
    # 鲕粒：3px 抖动网格，约一半格子有粒；粒心提亮 1~2 阶，下缘压低 1 阶
    ooids = []
    for gy in range(0, 16, 3):
        for gx in range(0, 16, 3):
            if _hash01(gx, gy, 617) > 0.52:
                continue
            cx = (gx + 1 + int(_hash01(gx, gy, 619) * 2)) % 16
            cy = (gy + 1 + int(_hash01(gx, gy, 631) * 2)) % 16
            light = 1 if _hash01(gx, gy, 641) < 0.55 else 2
            ooids.append((cx, cy, light))
    for cx, cy, light in ooids:
        idx[cy][cx] = min(6, 3 + light)
        if _hash01(cx, cy, 643) < 0.5:
            idx[cy][(cx + 1) % 16] = min(6, 3 + light)
    for cx, cy, _ in ooids:
        yy = (cy + 1) % 16
        idx[yy][cx] = max(1, idx[yy][cx] - 1)
    return _indices_to_image(idx, B_PAL)


def tex_carbonatite():
    """碳酸岩：奶油灰，细晶碳酸盐斑驳 + 2~4px 方解石细脉。

    构造：碳酸盐岩浆结晶的浅色岩体，野外常呈奶油/浅灰、带细晶闪光
    与后期方解石细脉；不是机器件，所以无外框、无规则网格、无亮点。
    """
    idx = _natural(701, C_W, low=0.46, mid=0.30, fine=0.24)
    # 细晶斑：2×2 提亮/压暗各一档，落在抖动位置（不是格点）
    for gy in range(0, 16, 5):
        for gx in range(0, 16, 5):
            if _hash01(gx, gy, 703) > 0.62:
                continue
            cx = (gx + int(_hash01(gx, gy, 707) * 4)) % 16
            cy = (gy + int(_hash01(gx, gy, 709) * 4)) % 16
            up = 1 if _hash01(gx, gy, 711) < 0.55 else -1
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                xx, yy = (cx + dx) % 16, (cy + dy) % 16
                idx[yy][xx] = max(0, min(6, idx[yy][xx] + up))
    # 方解石细脉：3 条 2~4px 短段，只提亮一档
    for k in range(3):
        x = int(_hash01(k, 1, 713) * 16)
        y = int(_hash01(k, 2, 713) * 16)
        ln = 2 + int(_hash01(k, 3, 713) * 2)
        vert = _hash01(k, 4, 713) < 0.5
        for i in range(ln):
            xx = (x + (0 if vert else i)) % 16
            yy = (y + (i if vert else 0)) % 16
            idx[yy][xx] = min(6, idx[yy][xx] + 1)
    return _indices_to_image(idx, C_PAL)


BLOCK_TEXTURES = {
    "quartzite": tex_quartzite,
    "kaolin": tex_kaolin,
    "graphite_schist": tex_graphite_schist,
    "halite": tex_halite,
    "bauxite": tex_bauxite,
    "carbonatite": tex_carbonatite,
}


# ══════════════════════════════════════════════════════════════════════
#  5 张产物图标（盐粒 / 黏土块 / 3 张原版语言粉堆）
# ══════════════════════════════════════════════════════════════════════

def item_salt():
    """盐：4 颗小立方晶粒 + 1 颗碎晶，冷中性晶白（不再是旧的粉灰调）。"""
    im = _blank()
    cubes = [(4, 8), (8, 5), (9, 10), (5, 5)]
    for i, (x, y) in enumerate(cubes):
        _fill(im, x, y, x + 3, y + 3, SALT_BASE)
        _hline(im, y, x, x + 2, SALT_HI)       # 顶棱
        _vline(im, x + 3, y + 1, y + 3, SALT_D)  # 右棱
        _hline(im, y + 3, x + 1, x + 3, SALT_D)  # 底棱
    # 碎晶（2×2）落在右下，打散「四块同样大」的呆板
    _fill(im, 12, 11, 13, 12, SALT_BASE)
    _put(im, 12, 11, SALT_HI)
    _put(im, 13, 12, SALT_D)
    return im


def item_refractory_clay():
    """耐火粘土：不规则黏土块 + 一道裂纹。"""
    im = _blank()
    widths = ((4, 7), (5, 9), (6, 10), (7, 10), (8, 10), (9, 9), (10, 8), (11, 6))
    for y, w in widths:
        x0 = (16 - w) // 2
        _fill(im, x0, y, x0 + w - 1, y, CLAY_BASE)
    _fill(im, 5, 5, 7, 6, CLAY_HI)
    _fill(im, 8, 7, 9, 8, CLAY_HI)
    _vline(im, 10, 6, 10, CLAY_D)
    _hline(im, 11, 4, 11, CLAY_D)
    # 裂纹（连续两段，不是散点）
    _put(im, 6, 8, CLAY_D)
    _put(im, 7, 9, CLAY_D)
    _put(im, 8, 9, CLAY_D)
    return im


def item_graphite_powder():
    """石墨粉：2026-12-30 改用原版红石粉 88px 轮廓模板（原 6 阶冷炭黑，variant=2）。"""
    return F.make_redstone_powder(GPOWDER_PAL, 2)


def item_bauxite_dust():
    """铝土粉：2026-12-30 红石粉模板（原 6 阶锈红/土棕，variant=1）。"""
    return F.make_redstone_powder(BAUX_DUST_PAL, 1)


def item_alumina():
    """氧化铝：2026-12-30 红石粉模板（原 6 阶米白/浅暖灰，variant=1）。"""
    return F.make_redstone_powder(ALUMINA_PAL, 1)


PRODUCT_TEXTURES = {
    "salt": item_salt,
    "refractory_clay": item_refractory_clay,
    "graphite_powder": item_graphite_powder,
    "bauxite_dust": item_bauxite_dust,
    "alumina": item_alumina,
}


# ══════════════════════════════════════════════════════════════════════
#  校验：近白 / 孤立像素 / 色数
# ══════════════════════════════════════════════════════════════════════

def near_white_count(im):
    px = im.load()
    n = 0
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            chroma = (max(r, g, b) - min(r, g, b)) / 255.0
            if lum > 0.85 and chroma < 0.08:
                n += 1
    return n


def unique_colors(im):
    px = im.load()
    return len({px[x, y][:3] for y in range(16) for x in range(16)
                if px[x, y][3] >= 128})


# ── 天然岩石质量指标（与原版同口径）─────────────────────────────────

def _luma(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def change_rate(im):
    """相邻像素（含 wrap）颜色不同的比例；原版石头 0.61~0.81。"""
    px = im.load()
    diff = total = 0
    for y in range(16):
        for x in range(16):
            c = px[x, y][:3]
            diff += (c != px[(x + 1) % 16, y][:3])
            diff += (c != px[x, (y + 1) % 16][:3])
            total += 2
    return diff / total


def biggest_flat(im):
    """最大同色 4 连通块面积；原版石头最大 48。"""
    px = im.load()
    seen = [[False] * 16 for _ in range(16)]
    best = 0
    for y in range(16):
        for x in range(16):
            if seen[y][x]:
                continue
            c = px[x, y][:3]
            stack = [(x, y)]
            seen[y][x] = True
            n = 0
            while stack:
                cx, cy = stack.pop()
                n += 1
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if (0 <= nx < 16 and 0 <= ny < 16 and not seen[ny][nx]
                            and px[nx, ny][:3] == c):
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            best = max(best, n)
    return best


def seam_ratio(im):
    """wrap 接缝两侧的亮度差 / 内部相邻亮度差；≈1 表示看不出缝。"""
    px = im.load()
    seam = 0.0
    for i in range(16):
        seam += abs(_luma(px[15, i][:3]) - _luma(px[0, i][:3]))
        seam += abs(_luma(px[i, 15][:3]) - _luma(px[i, 0][:3]))
    seam /= 32.0
    inter = 0.0
    n = 0
    for y in range(16):
        for x in range(15):
            inter += abs(_luma(px[x + 1, y][:3]) - _luma(px[x, y][:3]))
            n += 1
    for x in range(16):
        for y in range(15):
            inter += abs(_luma(px[x, y + 1][:3]) - _luma(px[x, y][:3]))
            n += 1
    inter /= n
    return seam / inter if inter else 0.0


def border_bias(im):
    """四边像素里某色占比 相对 全图占比 的最大超出；外框会接近 1。"""
    px = im.load()
    border = {}
    inside = {}
    for x in range(16):
        for y in (0, 15):
            c = px[x, y][:3]
            border[c] = border.get(c, 0) + 1
    for y in range(1, 15):
        for x in (0, 15):
            c = px[x, y][:3]
            border[c] = border.get(c, 0) + 1
    for y in range(16):
        for x in range(16):
            c = px[x, y][:3]
            inside[c] = inside.get(c, 0) + 1
    return max(n / 60.0 - inside.get(c, 0) / 256.0 for c, n in border.items())


def edge_delta(im):
    """四边平均亮度 - 内部平均亮度；原版石头约 -1~+2（无压边）。"""
    px = im.load()
    border = [px[x, y][:3] for x in range(16) for y in range(16)
              if x in (0, 15) or y in (0, 15)]
    inter = [px[x, y][:3] for x in range(1, 15) for y in range(1, 15)]
    return (sum(_luma(c) for c in border) / len(border)
            - sum(_luma(c) for c in inter) / len(inter))


# ══════════════════════════════════════════════════════════════════════
#  落盘
# ══════════════════════════════════════════════════════════════════════

def _write_bytes_if_changed(path, data):
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)
    return True


def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def write_png(path, im):
    _write_bytes_if_changed(path, _png_bytes(im))


def write_json(path, data):
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    _write_bytes_if_changed(path, text.encode("utf-8"))


def block_model(rock):
    return {
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "unit_operations:block/" + rock},
    }


def item_block_model(rock):
    return {"parent": "unit_operations:block/" + rock}


def item_flat_model(product):
    return {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": "unit_operations:item/" + product},
    }


def blockstate(rock):
    return {
        "variants": {
            "": {"model": "unit_operations:block/" + rock},
        },
    }


def loot_table(rock):
    return {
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
                        "name": "unit_operations:" + rock,
                    },
                ],
                "rolls": 1.0,
            },
        ],
    }


def rel(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


# ══════════════════════════════════════════════════════════════════════
#  证据图
# ══════════════════════════════════════════════════════════════════════

def sheet(textures, path, scale=8, gap=10):
    tile = 16 * scale
    label_h = 16
    W = len(textures) * tile + (len(textures) - 1) * gap
    H = tile + label_h + 8
    img = Image.new("RGBA", (W, H), (232, 232, 230, 255))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None
    for i, (bid, tex) in enumerate(textures):
        big = tex.resize((tile, tile), Image.NEAREST)
        x = i * (tile + gap)
        img.paste(big, (x, 4), big)
        if font is not None:
            draw.text((x + 2, tile + 6), bid, fill=(40, 40, 40, 255), font=font)
    _write_bytes_if_changed(path, _png_bytes(img))
    return path


# 等轴测：相机 (+x,+y,+z)，屏幕右向 = (+x,-z)/√2，屏幕下向 = -y + (x+z)/2。
_COS = 0.8660254037844387
_SIN = 0.5
_SHADE = {"south": 0.82, "east": 0.68, "up": 1.0}


def _project(x, y, z, scale, ox, oy):
    return (ox + (x - z) * _COS * scale,
            oy + (-y + (x + z) * _SIN) * scale)


def _face_corners(face):
    # 单位立方体 0..16；返回 [(3d, (u,v))]：左上、右上、右下、左下
    # 相机在 (+x,+y,+z)：可见面 = south(z=16) / east(x=16) / up(y=16)。
    if face == "south":   # z=16, 朝 +z
        return [((0, 16, 16), (0, 0)), ((16, 16, 16), (1, 0)),
                ((16, 0, 16), (1, 1)), ((0, 0, 16), (0, 1))]
    if face == "east":    # x=16, 朝 +x
        return [((16, 16, 16), (0, 0)), ((16, 16, 0), (1, 0)),
                ((16, 0, 0), (1, 1)), ((16, 0, 16), (0, 1))]
    if face == "up":      # y=16
        return [((0, 16, 0), (0, 0)), ((16, 16, 0), (1, 0)),
                ((16, 16, 16), (1, 1)), ((0, 16, 16), (0, 1))]
    return []


def render_cube_iso(tex, scale=8, margin=10):
    faces = ["south", "east", "up"]
    pts = []
    for fn in faces:
        for p, _ in _face_corners(fn):
            pts.append(_project(*p, scale, 0, 0))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    w = max(xs) - min(xs)
    h = max(ys) - min(ys)
    ox = margin - min(xs) + 4
    oy = margin - min(ys) + 4
    img = Image.new("RGBA", (int(w + margin * 2 + 8), int(h + margin * 2 + 8)),
                    (0, 0, 0, 0))
    # 先铺一层暗色立方体轮廓：相邻面在整数栅格上取整时会留 1px 缝，
    # 缝里露出的是这层暗色（同族暗边），而不是背景白线。
    silhouette = [
        _project(0, 16, 0, scale, ox, oy),
        _project(16, 16, 0, scale, ox, oy),
        _project(16, 0, 0, scale, ox, oy),
        _project(16, 0, 16, scale, ox, oy),
        _project(0, 0, 16, scale, ox, oy),
        _project(0, 16, 16, scale, ox, oy),
    ]
    ImageDraw.Draw(img).polygon(silhouette, fill=(64, 60, 56, 255))
    tw, th = tex.size
    for fn in faces:
        corners = _face_corners(fn)
        scr = [_project(p[0], p[1], p[2], scale, ox, oy) for p, _ in corners]
        # 整张贴图映射到这个平行四边形
        crop = tex.copy()
        sh = _SHADE[fn]
        if sh != 1.0:
            px = crop.load()
            for yy in range(th):
                for xx in range(tw):
                    r, g, b, a = px[xx, yy]
                    px[xx, yy] = (int(r * sh), int(g * sh), int(b * sh), a)
        bx0 = int(min(p[0] for p in scr)) - 1
        by0 = int(min(p[1] for p in scr)) - 1
        bx1 = int(max(p[0] for p in scr)) + 1
        by1 = int(max(p[1] for p in scr)) + 1
        bw, bh = bx1 - bx0, by1 - by0
        if bw <= 0 or bh <= 0:
            continue
        S0, S1, S3 = scr[0], scr[1], scr[3]
        d1 = (S1[0] - S0[0], S1[1] - S0[1])
        d2 = (S3[0] - S0[0], S3[1] - S0[1])
        det = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(det) < 1e-9:
            continue
        a = tw * d2[1] / det
        b = -tw * d2[0] / det
        dd = -th * d1[1] / det
        ee = th * d1[0] / det
        cc = -a * S0[0] - b * S0[1]
        ff = -dd * S0[0] - ee * S0[1]
        local = (a, b, a * bx0 + b * by0 + cc,
                 dd, ee, dd * bx0 + ee * by0 + ff)
        warped = crop.transform((bw, bh), Image.AFFINE, local,
                                resample=Image.NEAREST)
        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).polygon(
            [(p[0] - bx0, p[1] - by0) for p in scr], fill=255)
        # 🔴 面片边缘因仿射取整会有 1px 透明；若只用多边形当 mask，paste 会把
        #    透明像素盖到下面的暗轮廓上 ⇒ 缝里又变回背景白。把面片 alpha 也乘进来，
        #    透明边缘就不覆盖暗轮廓。
        mask = ImageChops.multiply(mask, warped.getchannel("A"))
        img.paste(warped, (bx0, by0), mask)
    return img


def iso_sheet(textures, path, scale=8, gap=18):
    cubes = [render_cube_iso(tex, scale=scale) for _, tex in textures]
    W = sum(c.width for c in cubes) + gap * (len(cubes) - 1) + 16
    H = max(c.height for c in cubes) + 24
    img = Image.new("RGBA", (W, H), (232, 232, 230, 255))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None
    x = 8
    for (bid, _tex), cube in zip(textures, cubes):
        img.paste(cube, (x, 6), cube)
        if font is not None:
            draw.text((x + 4, H - 14), bid, fill=(40, 40, 40, 255), font=font)
        x += cube.width + gap
    _write_bytes_if_changed(path, _png_bytes(img))
    return path


# ══════════════════════════════════════════════════════════════════════
#  原版参照（只读 jar）
# ══════════════════════════════════════════════════════════════════════

_VANILLA_CACHE = {}


def load_vanilla(name):
    """从 1.21.1 client jar 取原版方块贴图；拿不到返回 None。"""
    if name in _VANILLA_CACHE:
        return _VANILLA_CACHE[name]
    im = None
    try:
        with zipfile.ZipFile(VANILLA_JAR) as zf:
            data = zf.read("assets/minecraft/textures/block/%s.png" % name)
        im = Image.open(io.BytesIO(data)).convert("RGBA")
    except (OSError, KeyError, ValueError) as exc:
        print("  [警告] 读不到原版 %s：%s" % (name, exc))
    _VANILLA_CACHE[name] = im
    return im


def vanilla_refs_sheet(path, scale=8, gap=10):
    """原版 7 块 8× + 每块真实调色板色带（按亮度排序）。"""
    tiles = [(n, load_vanilla(n)) for n in VANILLA_REFS]
    if any(im is None for _, im in tiles):
        return None
    tile = 16 * scale
    label_h = 14
    pal_h = 20
    W = len(tiles) * tile + (len(tiles) - 1) * gap
    H = 4 + tile + label_h + pal_h
    img = Image.new("RGBA", (W, H), (232, 232, 230, 255))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    for i, (name, im) in enumerate(tiles):
        x = i * (tile + gap)
        img.paste(im.resize((tile, tile), Image.NEAREST), (x, 4))
        cols = sorted({im.getpixel((xx, yy))[:3]
                       for yy in range(16) for xx in range(16)},
                      key=_luma)
        draw.text((x + 2, 4 + tile + 1),
                  "%s (%dc)" % (name, len(cols)),
                  fill=(40, 40, 40, 255), font=font)
        sw = max(1, min(12, (tile - 2) // max(1, len(cols))))
        bx = x + 2
        by = 4 + tile + label_h
        for c in cols:
            draw.rectangle([bx, by, bx + sw - 1, by + sw - 1],
                           fill=c + (255,))
            bx += sw + 1
    _write_bytes_if_changed(path, _png_bytes(img))
    return path


def vanilla_vs_rocks_sheet(block_tex, path, scale=8, gap=10):
    """同背景并排：原版 6 块 + 本轮 5 块新岩石。"""
    entries = []
    for name in VANILLA_COMPARE:
        im = load_vanilla(name)
        if im is None:
            return None
        entries.append(("V " + name, im))
    for rid, im in block_tex.items():
        entries.append((rid, im))
    return sheet(entries, path, scale=scale, gap=gap)


def load_vanilla_item(name):
    """从 1.21.1 client jar 取原版物品图标（只作参照，不进我方产物）。"""
    key = "item/" + name
    if key in _VANILLA_CACHE:
        return _VANILLA_CACHE[key]
    im = None
    try:
        with zipfile.ZipFile(VANILLA_JAR) as zf:
            data = zf.read("assets/minecraft/textures/item/%s.png" % name)
        im = Image.open(io.BytesIO(data)).convert("RGBA")
    except (OSError, KeyError, ValueError) as exc:
        print("  [警告] 读不到原版物品 %s：%s" % (name, exc))
    _VANILLA_CACHE[key] = im
    return im


def vanilla_vs_dust_sheet(product_tex, path, scale=8, gap=10):
    """同背景并排：原版 redstone / glowstone_dust / gunpowder + 3 张粉。"""
    entries = []
    for name in ("redstone", "glowstone_dust", "gunpowder"):
        im = load_vanilla_item(name)
        if im is None:
            return None
        entries.append(("V " + name, im))
    for pid in ("graphite_powder", "bauxite_dust", "alumina"):
        entries.append((pid, product_tex[pid]))
    return sheet(entries, path, scale=scale, gap=gap)


def tiling_sheet(block_tex, path, scale=4, gap=14):
    """每块岩石：2×2 平铺（看十字接缝）+ 单块 16×，同尺度对照。"""
    cell_w = 32 * scale + 8 + 16 * scale
    label_h = 16
    W = len(block_tex) * cell_w + (len(block_tex) - 1) * gap
    H = 32 * scale + label_h + 8
    img = Image.new("RGBA", (W, H), (232, 232, 230, 255))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    for i, (rid, im) in enumerate(block_tex.items()):
        x = i * (cell_w + gap)
        tiled = Image.new("RGBA", (32, 32))
        for ty in range(2):
            for tx in range(2):
                tiled.paste(im, (tx * 16, ty * 16))
        img.paste(tiled.resize((32 * scale, 32 * scale), Image.NEAREST),
                  (x, 4))
        img.paste(im.resize((16 * scale, 16 * scale), Image.NEAREST),
                  (x + 32 * scale + 8, 4))
        draw.text((x + 2, 4 + 32 * scale + 2), rid,
                  fill=(40, 40, 40, 255), font=font)
    _write_bytes_if_changed(path, _png_bytes(img))
    return path


# ══════════════════════════════════════════════════════════════════════
#  主流程
# ══════════════════════════════════════════════════════════════════════

def main(argv):
    tex_only = "--tex-only" in argv
    check_only = "--check" in argv
    no_preview = "--no-preview" in argv

    block_tex = {rid: fn() for rid, fn in BLOCK_TEXTURES.items()}
    product_tex = {pid: fn() for pid, fn in PRODUCT_TEXTURES.items()}

    problems = []
    print("R1 岩石底座资产：")
    print("  原版参照（同口径）：")
    for name in VANILLA_REFS:
        im = load_vanilla(name)
        if im is None:
            continue
        print("    原版 %-12s 色阶=%2d 变化率=%.2f 最大连片=%2d "
              "接缝比=%.2f 边缘亮度差=%+.1f"
              % (name, unique_colors(im), change_rate(im),
                 biggest_flat(im), seam_ratio(im), edge_delta(im)))
    print("  本轮方块贴图：")
    for rid, im in block_tex.items():
        nw = near_white_count(im)
        uc = unique_colors(im)
        cr = change_rate(im)
        bf = biggest_flat(im)
        sr = seam_ratio(im)
        bb = border_bias(im)
        print("    方块 %-16s 色阶=%2d 近白=%d 变化率=%.2f 最大连片=%2d "
              "接缝比=%.2f 边缘偏置=%.2f 边缘亮度差=%+.1f"
              % (rid, uc, nw, cr, bf, sr, bb, edge_delta(im)))
        if nw:
            problems.append("%s 方块贴图有 %d 个近白像素" % (rid, nw))
        if not 6 <= uc <= 9:
            problems.append("%s 方块贴图色阶 %d（要求 6~9）" % (rid, uc))
        if cr < 0.45:
            problems.append("%s 颗粒变化率 %.2f 过低（疑似平涂）" % (rid, cr))
        if bf > 48:
            problems.append("%s 最大同色连片 %d > 48（疑似大色块）" % (rid, bf))
        if sr > 1.35:
            problems.append("%s 接缝比 %.2f > 1.35（平铺会看到十字）"
                            % (rid, sr))
        if bb > 0.20:
            problems.append("%s 边缘偏置 %.2f > 0.20（疑似 1px 外框）"
                            % (rid, bb))
    for pid, im in product_tex.items():
        m = metrics(im)
        nw = near_white_count(im)
        uc = unique_colors(im)
        # 粉状图标按原版粉末口径：redstone/glowstone/gunpowder 同指标
        # iso≈0.09~0.18，颗粒跳色是本体；其余物品仍守 0.0664。
        iso_cap = 0.18 if pid in ("graphite_powder", "bauxite_dust",
                                  "alumina") else 0.0664
        print("  物品 %-16s iso=%.4f（上限 %.4f） 用色=%d 近白=%d"
              % (pid, m["iso"], iso_cap, uc, nw))
        if nw:
            problems.append("%s 物品图标有 %d 个近白像素" % (pid, nw))
        if m["iso"] > iso_cap:
            problems.append("%s 物品图标孤立像素率 %.4f 超限（上限 %.4f）"
                            % (pid, m["iso"], iso_cap))
    if problems:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(problems))

    produced = []
    tex_block_dir = os.path.join(ASSETS, "textures", "block")
    tex_item_dir = os.path.join(ASSETS, "textures", "item")
    model_block = os.path.join(ASSETS, "models", "block")
    model_item = os.path.join(ASSETS, "models", "item")
    blockstates = os.path.join(ASSETS, "blockstates")
    loot_dir = os.path.join(DATA, "loot_table", "blocks")

    # ① 方块贴图（5）
    for rid, im in block_tex.items():
        p = os.path.join(tex_block_dir, rid + ".png")
        produced.append(rel(p))
        if not check_only:
            write_png(p, im)
    # ② 产物图标（5）
    for pid, im in product_tex.items():
        p = os.path.join(tex_item_dir, pid + ".png")
        produced.append(rel(p))
        if not check_only:
            write_png(p, im)

    if not tex_only:
        # ③ 方块模型 / blockstate / 物品模型 / 掉落表（5 × 4）
        for rid in ROCKS:
            targets = [
                os.path.join(model_block, rid + ".json"),
                os.path.join(blockstates, rid + ".json"),
                os.path.join(model_item, rid + ".json"),
                os.path.join(loot_dir, rid + ".json"),
            ]
            payloads = [block_model(rid), blockstate(rid),
                        item_block_model(rid), loot_table(rid)]
            for p, data in zip(targets, payloads):
                produced.append(rel(p))
                if not check_only:
                    write_json(p, data)
        # ④ 产物物品模型（5）
        for pid in PRODUCTS:
            p = os.path.join(model_item, pid + ".json")
            produced.append(rel(p))
            if not check_only:
                write_json(p, item_flat_model(pid))

    if not check_only and not tex_only:
        write_json(MANIFEST, {"generator": "gen_rock_assets.py",
                              "files": sorted(set(produced))})

    # ⑤ 证据图
    if not check_only and not no_preview and not tex_only:
        sheet(list(block_tex.items()),
              os.path.join(PREVIEW, "rock-blocks-8x.png"))
        sheet(list(product_tex.items()),
              os.path.join(PREVIEW, "rock-items-8x.png"))
        iso_sheet(list(block_tex.items()),
                  os.path.join(PREVIEW, "rock-iso.png"))
        vanilla_refs_sheet(os.path.join(PREVIEW, "vanilla-refs.png"))
        vanilla_vs_rocks_sheet(block_tex,
                               os.path.join(PREVIEW, "vanilla-vs-rocks.png"))
        vanilla_vs_dust_sheet(product_tex,
                              os.path.join(PREVIEW, "vanilla-vs-dust.png"))
        tiling_sheet(block_tex,
                     os.path.join(PREVIEW, "rock-tiling-4x.png"))
        print("  证据图 -> %s" % rel(PREVIEW))

    print("共 %d 个资源文件%s。" % (len(produced),
                                    "（--check 未落盘）" if check_only else "已落盘"))
    if tex_only:
        print("（--tex-only：只写了 10 张贴图，模型/JSON 未动）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
