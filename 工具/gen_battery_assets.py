#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_battery_assets.py —— 储能电池九档（T0–T8，2026-12-29 合并改版 + 晚改版「大横罐贴图」）方块外观资产生成器。

口径（预览/储能电池-20261229/设计.md §5）：
  · 9 档方块（T0 lead_acid_battery … T8 supercapacitor），每档 64 blockstate / 64 模型：
      cn/cs/ce/cw/cu/cd 六个布尔属性保留 64 态；连纹只属于同一合法合并柱体的同档邻格
      （世界逻辑在 BatteryStructure / BatteryStructureManager；本生成器按状态码出模型）。
  · 贴图：每档 6 面 × 16 掩码 = 96 张 16×16 RGB（9×96 = 864 张），手绘像素画。
      mask 位 1=上边 / 2=下边 / 4=左边 / 8=右边；状态位 cn=1, cs=2, ce=4, cw=8, cu=16, cd=32；
      north 左=ce 右=cw · south 左=cw 右=ce · east 左=cs 右=cn · west 左=cn 右=cs ·
      up 上=cn 下=cs 左=cw 右=ce · down 上=cs 下=cn 左=cw 右=ce。
      **贴图不出现任何字母 / 数字 / 短标**：档位只靠配色（罐身主色 + 箍带色 + 标签带色 + 端子色）
      与材质笔触 / 标签带装饰区分。
      侧面 = 可水平延展的「大罐壁」：水平笔触 + 横向贯通识别带；未连接边（整结构外缘）才画
      上下箍带与左右外缘收边（模型未连接侧内收 1px ⇒ 可见最外列是 col 1 / col 14），连接边
      无箍带无描边、罐壁与标签带无缝延到边 ⇒ 2×2 / 3×3 并排读成一整只横罐，1×1×N 竖塔无竖缝。
      顶面（2026-12-29 返工 · 工业电池顶盖）：未连接边 = 3px 钢制上盖边框（外沿亮/暗钢 S2/S0 ·
      档位色细带 A · 深缝 K，与侧面识别带呼应）；外角（横竖两邻边都未连接）画 3x3 沉头螺钉
      （S0 头 + 对角 S2/K 槽）；连接边去掉边框，底纹跨块无缝延展。
      顶盖底纹（所有 mask 的底，mask15 = 纯底纹）= 钢灰面板 S1 + 中央十字深槽（rows/cols 7..8，
      槽 S0、交点 2x2 档位色芯 A）+ 四象限 2x2 铆钉 S0 ⇒ 2×2 / 3×3 合并顶面是一整片带连续
      十字槽 / 铆钉阵列 / 档位色格点的钢盖阵列，不靠块边共色强行拼接。
      仅孤立单块 / 单柱顶（无任何水平连接，mask==0）才在 10x10 内板（cols 3..12 / rows 3..12）画
      核心组件：上方中央 4x4 排气阀 / 注液盖（S0 钢圈 + 2x2 档位色盖芯 L1）、两侧 3x2 百叶槽、
      下方左右两块 5x5 正负极端子盘（K 沉缝环 + 3x3 档位色芯：正极 A / 负极 L1）。
      底面 = 底座板（横向加强筋 + 未连接边框；外角螺栓 / 中央接地塞仅外角 / 孤立单块）。
  · 模型（battery_boxes / box_uv）：2026-12-30 简化 —— 「就做成这种全方块」：
      每个模型一律 1 个 element = 满立方 (0,0,0)-(16,16,16)（6 面 UV 均 [0,0,16,16]），
      单块与合并结构顶面一律平齐，不再有任何端子凸起 / 内收 / 上盖等非满格盒，也没有 BER。
      连纹与档位仍只靠 6 布尔状态选对应的 6 张掩码贴图（与全方块模型 1:1 映射）。
      UV 空间锚定（1 模型像素 = 1 贴图像素，不拉伸）：满立方即整张贴图。
  · 其它产出：blockstates（9×64 态，键字母序 cd,ce,cn,cs,cu,cw，无 "" 兜底）、
      models/block/<id>_cNN.json、models/item/<id>.json、loot_table/blocks/<id>.json、
      lang zh_cn/en_us 追加（不覆盖既有键，规范 JSON）。
  · 预览：预览/储能电池-20261229/textures_preview.png（6 面 m00 + 2×2×1 侧墙 / 2×2 顶视 /
      3×3×2 侧墙 / 3×3 顶视 / 1×1×3 竖塔侧墙，掩码按 FACE_DIRS 真值表取真实合并态）。
  · 幂等：内存构建两次比对 → 有变化才写盘；写完重读全量断言；连跑两遍第二次 0 写入。
  · 只写资源与预览，不改 设计.md / index.html，不碰 v4_ / v5 前缀资产。

跑法：python 工具/gen_battery_assets.py
"""
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSET = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSET, "textures", "block")
MODELDIR = os.path.join(ASSET, "models", "block")
ITEMDIR = os.path.join(ASSET, "models", "item")
BSDIR = os.path.join(ASSET, "blockstates")
LANGDIR = os.path.join(ASSET, "lang")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
PREVIEWDIR = os.path.join(ROOT, "预览", "储能电池-20261229")
PREVIEW = os.path.join(PREVIEWDIR, "textures_preview.png")

FACES = ("north", "south", "east", "west", "up", "down")
CONN_CODES = 64
MAXCH = 238

# ── 档位表（2026-12-29 终稿：9 档电池方块 T0–T8，干电池改为普通物品不在此表）──
# 每档：id / short（贴图前缀）/ mark（BatteryTier.mark 元数据，仅自测/预览锚点；**不画进贴图**）/
#       罐身材质笔触 / 中文名 / 英文名 / 罐身(顶·亮面左·暗面右) / 箍带 / 标签带 / 端子
TIERS = [
    # 2026-12-29 三稿（外观返工）：统一钢制机壳 + 低饱和工业色罐身 + 克制的档位色带；
    # 每面 <=7 个精确颜色、无孤立像素（8 邻接）、通道 <=238。
    # 键 top/left/right/band/hoop/term 保留给 3D 预览读取（top=罐盖亮面 / left=罐身主色 /
    # right=罐身暗面 / band=档位色带 / hoop=统一钢壳中灰 / term=端子中心色=色带色）。
    dict(id="lead_acid_battery", short="lead_acid", mark="Pb", style="cast", zh="铅酸蓄电池",
         en="Lead-Acid Battery",
         top="#99a3ab", left="#7b8894", right="#5a656f",
         band="#b08a52", term="#b08a52", hoop="#7a848e"),
    # T1 镍氢：青灰罐 + 低饱和铜绿识别带
    dict(id="nimh_battery", short="nimh", mark="NiMH", style="cast", zh="镍氢电池",
         en="NiMH Battery",
         top="#99a5a0", left="#7d8c86", right="#5b6863",
         band="#6f9a80", term="#6f9a80", hoop="#7a848e"),
    dict(id="sodium_ion_battery", short="sodium_ion", mark="Na", style="brushed", zh="钠离子电池",
         en="Sodium-Ion Battery",
         top="#a6a494", left="#8b8a7a", right="#666558",
         band="#b27c52", term="#b27c52", hoop="#7a848e"),
    # T3 钴酸锂：低饱和蓝钢罐 + 钴蓝识别带
    dict(id="lco_18650_battery", short="lco_18650", mark="LCO", style="brushed", zh="钴酸锂电池",
         en="Lithium Cobalt Oxide Battery",
         top="#7f95ad", left="#5f7894", right="#445a72",
         band="#7aa3c9", term="#7aa3c9", hoop="#7a848e"),
    dict(id="lfp_blade_battery", short="lfp_blade", mark="LFP", style="blade", zh="磷酸铁锂刀片电池",
         en="LFP Blade Battery",
         top="#c4cbd1", left="#aab3ba", right="#7f888f",
         band="#6f9ba6", term="#6f9ba6", hoop="#7a848e"),
    dict(id="ncm_4680_battery", short="ncm_4680", mark="NCM", style="dark", zh="三元锂电池",
         en="Ternary Lithium Battery",
         top="#767d85", left="#5b6168", right="#41464c",
         band="#b27a52", term="#b27a52", hoop="#7a848e"),
    dict(id="solid_state_battery", short="solid_state", mark="SS", style="ceramic", zh="固态电池",
         en="Solid-State Battery",
         top="#6f8581", left="#4d6461", right="#354745",
         band="#b39a62", term="#b39a62", hoop="#7a848e"),
    # T7 锂硫：低饱和硫磺赭黄罐 + 浅硫黄识别带
    dict(id="li_s_battery", short="li_s", mark="LiS", style="dark", zh="锂硫电池",
         en="Lithium-Sulfur Battery",
         top="#b8b07a", left="#989264", right="#6f6a48",
         band="#cdb45e", term="#cdb45e", hoop="#7a848e"),
    dict(id="supercapacitor", short="supercap", mark="SC", style="sleeve", zh="超级电容器",
         en="Supercapacitor",
         top="#89937f", left="#68735f", right="#4a5344",
         band="#b06e48", term="#b06e48", hoop="#7a848e"),
]

# 状态位 / 面方向真值表（与 V4ConnectedBlock / gen_v4_machines_preview.M.FACE_DIRS 同源）
PROP_BIT = {"cn": 1, "cs": 2, "ce": 4, "cw": 8, "cu": 16, "cd": 32}
FACE_DIRS = {
    "north": ("cu", "cd", "ce", "cw"),
    "south": ("cu", "cd", "cw", "ce"),
    "east": ("cu", "cd", "cs", "cn"),
    "west": ("cu", "cd", "cn", "cs"),
    "up": ("cn", "cs", "cw", "ce"),
    "down": ("cs", "cn", "cw", "ce"),
}

# ── 颜色工具（输出仍是 <=238 的 RGB 三元组）──────────────────────────────────
def hx(s):
    s = s.lstrip("#")
    return (min(MAXCH, int(s[0:2], 16)), min(MAXCH, int(s[2:4], 16)),
            min(MAXCH, int(s[4:6], 16)))


def clampc(c):
    return (max(0, min(MAXCH, int(round(c[0])))),
            max(0, min(MAXCH, int(round(c[1])))),
            max(0, min(MAXCH, int(round(c[2])))))


def lighten(c, f):
    return clampc((c[0] + (255 - c[0]) * f, c[1] + (255 - c[1]) * f, c[2] + (255 - c[2]) * f))


def darken(c, f):
    return clampc((c[0] * (1 - f), c[1] * (1 - f), c[2] * (1 - f)))


def mix(a, b, t):
    return clampc((a[0] * (1 - t) + b[0] * t,
                   a[1] * (1 - t) + b[1] * t,
                   a[2] * (1 - t) + b[2] * t))


def depleted_color(c):
    """T0 depleted：标签带变暗 / 去饱和（保留兼容；现行 9 档无 depleted 贴图）。"""
    g = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    muted = (g + (c[0] - g) * 0.35, g + (c[1] - g) * 0.35, g + (c[2] - g) * 0.35)
    return darken(muted, 0.45)


# ── 统一钢制机壳色（全档共享，工业设备感 / 低饱和灰蓝）─────────────────────
SHELL_K = (47, 53, 59)       # 深缝 / 描边 / 凹槽
SHELL_S0 = (82, 91, 100)     # 钢壳暗面
SHELL_S1 = (122, 132, 142)   # 钢壳中灰
SHELL_S2 = (158, 167, 175)   # 钢壳亮面


def palette_side(tier, depleted=False):
    """侧面 7 色：K · 钢壳 3 灰 · 罐身亮 / 暗 2 色 · 档位色带 1 色。"""
    acc = hx(tier["band"])
    if depleted:
        acc = depleted_color(acc)
    return (SHELL_K, SHELL_S0, SHELL_S1, SHELL_S2,
            hx(tier["right"]), hx(tier["left"]), acc)


def palette_up(tier, depleted=False):
    """顶面 7 色：K · 钢壳 3 灰 · 罐盖亮 / 主 2 色 · 档位色带 1 色。"""
    acc = hx(tier["band"])
    if depleted:
        acc = depleted_color(acc)
    return (SHELL_K, SHELL_S0, SHELL_S1, SHELL_S2,
            hx(tier["top"]), hx(tier["left"]), acc)


def palette_down(tier):
    """底面 7 色：K · 钢壳 3 灰 · 底托亮 / 暗 2 色 · 档位色带 1 色。"""
    mid = hx(tier["left"])
    d1 = darken(mix(mid, SHELL_S0, 0.35), 0.10)
    d0 = darken(d1, 0.28)
    return (SHELL_K, SHELL_S0, SHELL_S1, SHELL_S2, d0, d1, hx(tier["band"]))


def fill_rect(grid, x0, y0, x1, y1, c):
    """闭区间矩形填充（x0..x1, y0..y1）。"""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            grid[y][x] = c


# 侧面贴图真正可见的最外列（模型未连接侧内收 1px）：
#   · 未连接边 → 盒面从 col 1 / 到 col 14 为止 ⇒ 可见最外列 = col 1（左）/ col 14（右）；
#   · 连接边   → 盒面贴齐 0/16 ⇒ col 0 / col 15 可见（flush 与邻块相接）。
SIDE_FACES = ("north", "south", "east", "west")
EDGE_COL_L = 1
EDGE_COL_R = 14

# 侧面行布局（m00）：上钢箍 0..2 / 罐身上沿 3..4 / 色带 5..6 / 色带影 7 /
# 罐壁 8..12（横缝 10）/ 下钢箍 13..15。连接边去掉对应钢箍改为无缝罐壁。
SIDE_ROWS = ("S2", "S2", "S1", "S1", "T1", "T1", "A", "A",
             "T0", "T0", "T1", "T1", "S1", "S1", "S0", "S0")


def paint_side(tier, face, mask, depleted=False):
    """侧面（N/S/E/W）：统一钢制机壳箍带 + 低饱和罐身 + 2px 档位色带。

    · 每面只用 7 个精确颜色（K/S0/S1/S2/T0/T1/A）；每行色带 >=2px 高 ⇒ 无孤立像素；
    · 横向沿 x 均匀铺开（色带夹扣 2x2 周期 16 对齐）⇒ 2x2 / 3x3 并排读成一整只横罐；
    · 未连接边（mask 位）才画上下钢箍（2x2 螺栓）与左右深缝收边 col 1 / col 14；连接边无箍无收边；
    · 上下连接（竖塔中段）时 4 行钢壳改为罐壁 [T1,T1,T0,T0] / [T0,T0,T1,T1] ⇒ 跨块竖缝同色续接；
    · col 0 / col 15 永远是底纹（连接边 flush 无缝）；T0 depleted 只改色带色。
    """
    K, S0, S1, S2, T0, T1, A = palette_side(tier, depleted)
    cmap = {"K": K, "S0": S0, "S1": S1, "S2": S2, "T0": T0, "T1": T1, "A": A}
    conn_top = bool(mask & 1)
    conn_bottom = bool(mask & 2)
    conn_left = bool(mask & 4)
    conn_right = bool(mask & 8)
    grid = [[cmap[SIDE_ROWS[y]] for x in range(16)] for y in range(16)]
    # 连接边：钢壳让位给连续罐壁（与上下邻块同色衔接）
    if conn_top:
        for y, c in zip((0, 1, 2, 3), (T1, T1, T0, T0)):
            fill_rect(grid, 0, y, 15, y, c)
    if conn_bottom:
        for y, c in zip((12, 13, 14, 15), (T0, T0, T1, T1)):
            fill_rect(grid, 0, y, 15, y, c)
    # 钢箍上的 2x2 螺栓（只在对应钢箍存在时画）
    if not conn_top:
        for bx in (3, 11):
            fill_rect(grid, bx, 0, bx + 1, 1, S0)
    if not conn_bottom:
        for bx in (3, 11):
            fill_rect(grid, bx, 12, bx + 1, 13, S2)
    # 色带上的 2x2 夹扣（暗钢 T0；周期 8 对齐 16，跨块连续）
    for bx in (3, 11):
        fill_rect(grid, bx, 6, bx + 1, 7, T0)
    # 左右未连接边：col 1 / col 14 深缝收边（col 0 / 15 不动 ⇒ 连接态无缝）
    if not conn_left:
        fill_rect(grid, EDGE_COL_L, 0, EDGE_COL_L, 15, K)
    if not conn_right:
        fill_rect(grid, EDGE_COL_R, 0, EDGE_COL_R, 15, K)
    return grid


def _edge_level(x, y, conn_top, conn_bottom, conn_left, conn_right):
    """到最近的「未连接边」的距离（0..15）；四边全连接 ⇒ 99（纯内板）。"""
    ds = []
    if not conn_top:
        ds.append(y)
    if not conn_bottom:
        ds.append(15 - y)
    if not conn_left:
        ds.append(x)
    if not conn_right:
        ds.append(15 - x)
    return min(ds) if ds else 99


def top_deck_pixel(tier, x, y, depleted=False):
    """顶盖底纹（所有顶面掩码的底，mask15 即纯底纹，跨块无缝周期）：

    · 钢灰面板 S1（面板主体）；
    · 中央十字深槽：x/y 在 7..8 为 S0 槽壁，交点 2x2（rows 7..8 / cols 7..8）为档位色芯 A；
    · 四象限 2x2 铆钉 S0：(4..5, 4..5) / (10..11, 4..5) / (4..5, 10..11) / (10..11, 10..11)。
    · 图案周期 16 ⇒ 横向合并时相邻块底纹连续（十字槽、铆钉阵、档位色格点在整片大顶面上对齐）。
    """
    K, S0, S1, S2, L1, L0, A = palette_up(tier, depleted)
    gx = x in (7, 8)
    gy = y in (7, 8)
    if gx and gy:
        return A
    if gx or gy:
        return S0
    for rx, ry in ((4, 4), (10, 4), (4, 10), (10, 10)):
        if rx <= x <= rx + 1 and ry <= y <= ry + 1:
            return S0
    return S1


# 顶面孤立核心（mask0）的 10x10 内板范围 cols 3..12 / rows 3..12
TOP_CORE_RECT = (3, 3, 12, 12)


def _bezel(grid, x0, y0, size, core, ring):
    """size×size 方形端子 / 盖帽：1px 金属 / 深缝环 ring + 居中 (size-2)x(size-2) 档位色芯 core。"""
    fill_rect(grid, x0, y0, x0 + size - 1, y0 + size - 1, ring)
    fill_rect(grid, x0 + 1, y0 + 1, x0 + size - 2, y0 + size - 2, core)


def paint_top_core(grid, tier, depleted=False):
    """顶面孤立单块 / 单柱顶核心（仅 mask==0）：10x10 内板 cols 3..12 / rows 3..12。

    · 基底钢灰 S1；
    · 上方中央 4x4 排气阀 / 注液盖（cols 6..9 / rows 3..6）：S0 钢圈 + 2x2 档位色盖芯 L1；
    · 左右两侧 3x2 百叶 / 排气槽 S0（cols 3..5 与 10..12 / rows 5..6）；
    · 下方两块 5x5 正负极端子盘（rows 8..12，紧邻并排）：K 沉缝环 + 3x3 档位色芯 ——
      左 cols 3..7 正极芯 A（档位色带色）；右 cols 8..12 负极芯 L1（档位顶面色 / 浅金属感）。
    · 每块色域 >=2px 连续 ⇒ 无孤立像素；7 色 K/S0/S1/S2/L1/L0/A。
    """
    K, S0, S1, S2, L1, L0, A = palette_up(tier, depleted)
    fill_rect(grid, 3, 3, 12, 12, S1)
    # 两侧 3x2 百叶 / 排气槽
    fill_rect(grid, 3, 5, 5, 6, S0)
    fill_rect(grid, 10, 5, 12, 6, S0)
    # 中央 4x4 排气阀 / 注液盖：S0 钢圈 + 2x2 档位色盖芯 L1
    _bezel(grid, 6, 3, 4, L1, S0)
    # 下方左右两块 5x5 正负极端子盘：K 沉缝环 + 3x3 档位色芯（正极 A / 负极 L1）
    _bezel(grid, 3, 8, 5, A, K)
    _bezel(grid, 8, 8, 5, L1, K)


def paint_up(tier, mask, depleted=False):
    """顶面（2026-12-29 返工）：钢制上盖边框 + 沉头螺钉 + 十字槽钢盖底纹；孤立核心组件。

    · 7 色：K · S0/S1/S2 钢壳 · L1/L0 档位顶面 / 体色 · A 档位色带 / 十字槽芯 / 正极芯；
    · 未连接边（mask 位为 false）画 3px 钢制上盖边框：外沿亮钢 S2（上/左）或暗钢 S0（下/右）·
      档位色细带 A · 深缝 K；连接边全部让位给底纹（无缝延展到边）；
    · 外角沉头螺钉（3x3：S0 螺钉头 + 对角 S2/K 槽）：仅该角相邻两条边都未连接时画 ⇒
      单块四角 4 颗；2×2 / 3×3 合并时只落在整片大顶面的四个外角（每块边缘模块不再各画边框）；
    · 底纹 = top_deck_pixel（钢灰面板 + 十字深槽 S0 + 2x2 档位色交点心 + 四象限 2x2 铆钉）；
    · 仅孤立单块 / 单柱顶（mask==0，无任何水平连接）叠 paint_top_core（排气阀 + 两侧百叶 +
      正负极端子盘）；合并后中心不画端子盘，底纹连续；
    · 无字母 / 数字 / 孤立像素。
    """
    K, S0, S1, S2, L1, L0, A = palette_up(tier, depleted)
    ct = bool(mask & 1)
    cb = bool(mask & 2)
    cl = bool(mask & 4)
    cr = bool(mask & 8)
    isolated = not (ct or cb or cl or cr)
    grid = [[top_deck_pixel(tier, x, y, depleted) for x in range(16)] for y in range(16)]
    # 四条未连接边的 3px 钢制上盖边框：外沿亮/暗钢 · 档位色细带 A · 深缝 K
    if not ct:
        fill_rect(grid, 0, 0, 15, 0, S2)
        fill_rect(grid, 0, 1, 15, 1, A)
        fill_rect(grid, 0, 2, 15, 2, K)
    if not cb:
        fill_rect(grid, 0, 15, 15, 15, S0)
        fill_rect(grid, 0, 14, 15, 14, A)
        fill_rect(grid, 0, 13, 15, 13, K)
    if not cl:
        fill_rect(grid, 0, 0, 0, 15, S2)
        fill_rect(grid, 1, 0, 1, 15, A)
        fill_rect(grid, 2, 0, 2, 15, K)
    if not cr:
        fill_rect(grid, 15, 0, 15, 15, S0)
        fill_rect(grid, 14, 0, 14, 15, A)
        fill_rect(grid, 13, 0, 13, 15, K)
    # 外角沉头螺钉（3x3：S0 螺钉头 + 对角 S2/K 槽）
    screw = ((S0, S0, S0), (S0, S2, K), (S0, K, S2))

    def draw_screw(x0, y0):
        for dy in range(3):
            for dx in range(3):
                grid[y0 + dy][x0 + dx] = screw[dy][dx]

    if not ct and not cl:
        draw_screw(0, 0)
    if not ct and not cr:
        draw_screw(13, 0)
    if not cb and not cl:
        draw_screw(0, 13)
    if not cb and not cr:
        draw_screw(13, 13)
    if isolated:
        paint_top_core(grid, tier, depleted)
    return grid


def paint_down(tier, mask):
    """底面：统一钢制底托（未连接边 2px 钢框 + K 凹槽）+ 横向加强筋 + 中央承重塞。

    · 7 色：K · S0/S1/S2 钢壳 · D1/D0 底托亮 / 暗 · A 中央塞芯；
    · 未连接边画钢框（上/左 S1/S0，下/右 S0/S1）+ K 凹槽；连接边让位给底托内板（横向筋无缝）；
    · 加强筋 rows 5..6 与 10..11 为 D0（沿 x 均匀 ⇒ 水平合并跨块连续）；
    · 孤立单块中央 4x4 承重塞 cols 6..9 / rows 6..9（K 圈 + 2x2 A 芯）；无文字。
    """
    K, S0, S1, S2, D0, D1, A = palette_down(tier)
    ct = bool(mask & 1)
    cb = bool(mask & 2)
    cl = bool(mask & 4)
    cr = bool(mask & 8)
    isolated = not (ct or cb or cl or cr)
    grid = [[D1 for x in range(16)] for y in range(16)]
    for ry0 in (5, 10):
        fill_rect(grid, 0, ry0, 15, ry0 + 1, D0)
    if not ct:
        fill_rect(grid, 0, 0, 15, 0, S1)
        fill_rect(grid, 0, 1, 15, 1, S0)
        fill_rect(grid, 0, 2, 15, 2, K)
    if not cb:
        fill_rect(grid, 0, 15, 15, 15, S0)
        fill_rect(grid, 0, 14, 15, 14, S1)
        fill_rect(grid, 0, 13, 15, 13, K)
    if not cl:
        fill_rect(grid, 0, 0, 0, 15, S1)
        fill_rect(grid, 1, 0, 1, 15, S0)
        fill_rect(grid, 2, 0, 2, 15, K)
    if not cr:
        fill_rect(grid, 15, 0, 15, 15, S0)
        fill_rect(grid, 14, 0, 14, 15, S1)
        fill_rect(grid, 13, 0, 13, 15, K)
    if isolated:
        fill_rect(grid, 6, 6, 9, 9, K)
        fill_rect(grid, 7, 7, 8, 8, A)
    return grid


def isolated_count(grid):
    """8 邻接孤立像素计数（每像素至少要有 1 个同色 8 邻接）。"""
    count = 0
    for y in range(16):
        for x in range(16):
            c = grid[y][x]
            ok = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16 and grid[ny][nx] == c:
                        ok = True
                        break
                if ok:
                    break
            if not ok:
                count += 1
    return count


def render_face(tier, face, mask, depleted=False):
    if face == "up":
        return paint_up(tier, mask, depleted)
    if face == "down":
        return paint_down(tier, mask)
    return paint_side(tier, face, mask, depleted)


def face_mask(face, code):
    mask = 0
    for bit, prop in zip((1, 2, 4, 8), FACE_DIRS[face]):
        if code & PROP_BIT[prop]:
            mask |= bit
    return mask


# ── 资产命名 / JSON ──────────────────────────────────────────────────────────
def tex_name(tier, face, mask, dep=False):
    short = tier["short"]
    if dep:
        return "battery_%s_dep_%s_m%02d" % (short, face, mask)
    return "battery_%s_%s_m%02d" % (short, face, mask)


def variant_key(code, depleted=None):
    def b(bit):
        return "true" if (code & bit) else "false"
    key = "cd=%s,ce=%s,cn=%s,cs=%s,cu=%s,cw=%s" % (
        b(PROP_BIT["cd"]), b(PROP_BIT["ce"]), b(PROP_BIT["cn"]),
        b(PROP_BIT["cs"]), b(PROP_BIT["cu"]), b(PROP_BIT["cw"]))
    if depleted is not None:
        key += ",depleted=" + ("true" if depleted else "false")
    return key


def parse_variant_key(key, with_depleted=False):
    parts = key.split(",")
    want = 7 if with_depleted else 6
    if len(parts) != want:
        return None
    got = {}
    for p in parts:
        if "=" not in p:
            return None
        k, v = p.split("=", 1)
        if k == "depleted":
            if v not in ("true", "false"):
                return None
            got[k] = v == "true"
            continue
        if k not in PROP_BIT or v not in ("true", "false"):
            return None
        got[k] = v == "true"
    base_keys = set(PROP_BIT)
    if with_depleted:
        if set(got) != base_keys | {"depleted"}:
            return None
        code = sum(PROP_BIT[k] for k in PROP_BIT if got[k])
        return (code, got["depleted"])
    if set(got) != base_keys:
        return None
    return sum(PROP_BIT[k] for k in PROP_BIT if got[k])


def pix_hash(grid):
    h = 2166136261
    for row in grid:
        for c in row:
            for v in c:
                h = ((h ^ v) * 16777619) & 0xFFFFFFFF
    return h


def battery_boxes(code):
    """2026-12-30 全方块简化：按 6 布尔态返回本状态的盒表 [(kind, (x0,y0,z0,x1,y1,z1)), ...]。

    用户口径「就做成这种全方块」：单块 / 合并、任意连纹状态一律是**普通满立方**
    (0,0,0)-(16,16,16) 的唯一 1 个 element —— 不再有底座 / 内收罐身 / 上盖 / 中央端子凸起
    等非满格盒（顶面平齐、无任何高出 16/16 的几何）；连纹 / 档位只靠 6 布尔选对应掩码贴图。
    """
    return [("cube", (0, 0, 0, 16, 16, 16))]


def box_uv(box):
    """空间锚定 UV（1 模型像素 = 1 贴图像素，不拉伸）：贴图列/行 = 世界 x/z/y 坐标。

    与 MC FaceInfo 顶点序一致：side 面 v_top = 16 - y1、v_bottom = 16 - y0；
    north u = 16 - x（东在左）、south u = x、east u = 16 - z、west u = z；
    up u=x / v=z；down u=x / v=16-z。
    """
    x0, y0, z0, x1, y1, z1 = box
    return {
        "north": [16 - x1, 16 - y1, 16 - x0, 16 - y0],
        "south": [x0, 16 - y1, x1, 16 - y0],
        "east": [16 - z1, 16 - y1, 16 - z0, 16 - y0],
        "west": [z0, 16 - y1, z1, 16 - y0],
        "up": [x0, z0, x1, z1],
        "down": [x0, 16 - z1, x1, 16 - z0],
    }


def build_model(tier, code, dep=False):
    texs = {}
    for face in FACES:
        m = face_mask(face, code)
        texs[face] = "unit_operations:block/" + tex_name(tier, face, m, dep)
    elements = []
    for _kind, box in battery_boxes(code):
        uvs = box_uv(box)
        faces = {face: {"uv": uvs[face], "texture": "#" + face} for face in FACES}
        x0, y0, z0, x1, y1, z1 = box
        elements.append({"from": [x0, y0, z0], "to": [x1, y1, z1], "faces": faces})
    return {
        "parent": "block/block",
        "textures": {
            "particle": texs["north"],
            "north": texs["north"],
            "south": texs["south"],
            "east": texs["east"],
            "west": texs["west"],
            "up": texs["up"],
            "down": texs["down"],
        },
        "elements": elements,
    }


def json_bytes(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def png_bytes(grid):
    im = Image.new("RGB", (16, 16))
    flat = []
    for row in grid:
        for c in row:
            flat.append((c[0], c[1], c[2]))
    im.putdata(flat)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=False, compress_level=6)
    return buf.getvalue()


def loot_table(tid):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + tid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


# ── lang 键（中英成对；不覆盖既有键）─────────────────────────────────────────
TOOLTIP_ZH = {
    "tooltip.unit_operations.battery.stored": "电量：%s / %s FE（%s%%）",
    # 2026-12-29 二稿：满充满放 1:1 无损耗（键名沿用 rate_eff / efficiency，文案不再提效率%)
    "tooltip.unit_operations.battery.rate_eff": "最大充/放 %s / %s FE/t · 满充满放无损耗（100%）",
    "tooltip.unit_operations.battery.primary": "一次电池 · 不可充电",
    "tooltip.unit_operations.battery.primary_depleted": "已耗尽 · 不可充电",
    "tooltip.unit_operations.battery.hint_push": "高压/特高压连接器自动充放（有源即充）；创想附加连接器默认 Pull 放电，充电用扳手切到 Push",
    "tooltip.unit_operations.battery.tooltip.charge": "储电：%s / %s FE",
    "tooltip.unit_operations.battery.tooltip.empty": "空电",
    "tooltip.unit_operations.battery.tooltip.efficiency": "满充满放：充放 1:1 无损耗（100%）",
    "tooltip.unit_operations.battery.tooltip.primary": "一次电池：不可充电，放空即耗尽",
}
TOOLTIP_EN = {
    "tooltip.unit_operations.battery.stored": "Charge: %s / %s FE (%s%%)",
    "tooltip.unit_operations.battery.rate_eff": "Max in/out %s / %s FE/t · lossless full charge/discharge (100%)",
    "tooltip.unit_operations.battery.primary": "Primary cell - not rechargeable",
    "tooltip.unit_operations.battery.primary_depleted": "Depleted - not rechargeable",
    "tooltip.unit_operations.battery.hint_push": "HV/UHV connectors charge and discharge automatically; Create Addition connectors default to Pull (discharge) - switch to Push with a wrench to charge",
    "tooltip.unit_operations.battery.tooltip.charge": "Stored: %s / %s FE",
    "tooltip.unit_operations.battery.tooltip.empty": "Empty",
    "tooltip.unit_operations.battery.tooltip.efficiency": "Full charge/discharge: 1:1 lossless (100%)",
    "tooltip.unit_operations.battery.tooltip.primary": "Primary cell: not rechargeable; spent when empty",
}


def lang_keys(tier):
    out = []
    tid = tier["id"]
    out.append(("block.unit_operations." + tid, tier["zh"], tier["en"]))
    out.append(("item.unit_operations." + tid, tier["zh"], tier["en"]))
    return out


def updated_lang(existing_text, entries):
    data = json.loads(existing_text)
    before = len(data)
    for k, zh, en in entries:
        val = zh
        if k in data and data[k] != val:
            # 电池 tooltip 文案允许随设计口径更新；注册名等其它键仍拒绝覆盖。
            if not k.startswith("tooltip.unit_operations.battery."):
                raise AssertionError("lang 键已存在且值不同，拒绝覆盖: %s (%r -> %r)" % (k, data[k], val))
        if k not in data or data[k] != val:
            data[k] = val
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    return text, len(data) - before


# ── 构建全部资产（纯内存、确定性）────────────────────────────────────────────
def build_all():
    files = {}
    grids = {}          # (short, face, mask) -> grid
    n_tex = 0
    n_model = 0

    # 1) 贴图 + 模型 + blockstate + loot（9 档全部 64 态，无 depleted / 无 _dep_）
    for tier in TIERS:
        tid = tier["id"]
        short = tier["short"]
        variants = {}
        for code in range(CONN_CODES):
            for face in FACES:
                m = face_mask(face, code)
                key = (short, face, m)
                if key not in grids:
                    g = render_face(tier, face, m, False)
                    cols = {c for row in g for c in row}
                    assert len(cols) <= 7, ("每面 <=7 色", tier["short"], face, m, len(cols))
                    assert isolated_count(g) == 0, ("孤立像素", tier["short"], face, m, isolated_count(g))
                    grids[key] = g
                    files[os.path.join(TEXDIR, tex_name(tier, face, m, False) + ".png")] = png_bytes(g)
                    n_tex += 1
            files[os.path.join(MODELDIR, "%s_c%02d.json" % (tid, code))] = json_bytes(
                build_model(tier, code, dep=False))
            n_model += 1
            variants[variant_key(code)] = {
                "model": "unit_operations:block/%s_c%02d" % (tid, code)}

        assert len(variants) == 64, (tid, len(variants))
        files[os.path.join(BSDIR, tid + ".json")] = json_bytes({"variants": variants})
        files[os.path.join(ITEMDIR, tid + ".json")] = json_bytes(
            {"parent": "unit_operations:block/%s_c00" % tid})
        files[os.path.join(LOOTDIR, tid + ".json")] = json_bytes(loot_table(tid))

    # 贴图计数：9×6×16 = 864；模型：9×64 = 576
    exp_tex = len(TIERS) * 6 * 16
    exp_model = len(TIERS) * 64
    assert n_tex == exp_tex, (n_tex, exp_tex)
    assert n_model == exp_model, (n_model, exp_model)

    # 2) lang：只追加、不覆盖旧键
    zh_path = os.path.join(LANGDIR, "zh_cn.json")
    en_path = os.path.join(LANGDIR, "en_us.json")
    zh_entries, en_entries = [], []
    for tier in TIERS:
        for k, zh, en in lang_keys(tier):
            zh_entries.append((k, zh, None))
            en_entries.append((k, en, None))
    for k in TOOLTIP_ZH:
        zh_entries.append((k, TOOLTIP_ZH[k], None))
    for k in TOOLTIP_EN:
        en_entries.append((k, TOOLTIP_EN[k], None))
    with open(zh_path, "r", encoding="utf-8", newline="") as f:
        zh_new, zh_add = updated_lang(f.read(), zh_entries)
    with open(en_path, "r", encoding="utf-8", newline="") as f:
        en_new, en_add = updated_lang(f.read(), en_entries)
    files[zh_path] = zh_new.encode("utf-8")
    files[en_path] = en_new.encode("utf-8")

    return files, grids, n_tex, n_model, zh_add, en_add


# ── 写盘后重读校验 ──────────────────────────────────────────────────────────
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_all():
    ids = [t["id"] for t in TIERS]
    # 1) 贴图：9×6×16 = 864 张、16×16 RGB、通道 ≤238；不得再有 battery_dry_* / _dep_ 旧文件
    on_disk = sorted(fn for fn in os.listdir(TEXDIR)
                     if fn.startswith("battery_") and fn.endswith(".png")
                     and not fn.startswith("battery_electrolyte_"))
    exp_tex = len(TIERS) * 6 * 16
    assert len(on_disk) == exp_tex, (len(on_disk), exp_tex)
    assert not any("_dep_" in fn or fn.startswith("battery_dry_") for fn in on_disk), "残留干电池旧贴图"
    for tier in TIERS:
        for face in FACES:
            for mask in range(16):
                fn = tex_name(tier, face, mask, False) + ".png"
                p = os.path.join(TEXDIR, fn)
                assert os.path.isfile(p), "缺贴图: " + fn
                im = Image.open(p)
                assert im.size == (16, 16) and im.mode == "RGB", (fn, im.size, im.mode)
                mx = max(hi for _lo, hi in im.getextrema())
                assert mx <= MAXCH, (fn, mx)
                px = [[im.getpixel((x, y)) for x in range(16)] for y in range(16)]
                ncol = len({c for row in px for c in row})
                assert 1 <= ncol <= 7, (fn, "colors", ncol)
                assert isolated_count(px) == 0, (fn, "isolated", isolated_count(px))

    # 2) 模型：block 576 个 + item 9 个；全方块简化（每模型 1 盒 0..16 满立方、6 面 UV [0,0,16,16]）、
    #    引用齐全、盒子与 UV 均在 0..16 且与 battery_boxes / box_uv 一致
    for tier in TIERS:
        tid = tier["id"]
        for code in range(CONN_CODES):
            name = "%s_c%02d" % (tid, code)
            p = os.path.join(MODELDIR, name + ".json")
            assert os.path.isfile(p), "缺模型: " + p
            m = load_json(p)
            assert m.get("parent") in ("block/block", "minecraft:block/block"), p
            els = m.get("elements", [])
            want_boxes = battery_boxes(code)
            assert len(els) == len(want_boxes) == 1, (p, len(els), len(want_boxes))
            assert want_boxes == [("cube", (0, 0, 0, 16, 16, 16))], (p, want_boxes)
            for el, (kind, box) in zip(els, want_boxes):
                x0, y0, z0, x1, y1, z1 = box
                assert el["from"] == [x0, y0, z0], (p, kind, el["from"], box)
                assert el["to"] == [x1, y1, z1], (p, kind, el["to"], box)
                assert 0 <= x0 <= x1 <= 16 and 0 <= y0 <= y1 <= 16 and 0 <= z0 <= z1 <= 16, (p, kind, box)
                assert 1 <= len(el["faces"]) <= 6, p
                assert set(el["faces"]) == set(FACES), p
                for face in FACES:
                    f = el["faces"][face]
                    uv = f.get("uv")
                    assert uv is not None and len(uv) == 4 and min(uv) >= 0 and max(uv) <= 16, (p, face, uv)
                    assert uv[0] <= uv[2] and uv[1] <= uv[3], (p, kind, face, uv)
                    assert f.get("texture") == "#" + face, (p, face)
                    ref = m["textures"][face]
                    assert ref.startswith("unit_operations:block/"), (p, ref)
                    png = ref.split("/")[-1] + ".png"
                    assert os.path.isfile(os.path.join(TEXDIR, png)), (p, face, png)
                    want = "unit_operations:block/" + tex_name(tier, face, face_mask(face, code), False)
                    assert ref == want, (p, face, ref, want)
            assert m["textures"]["particle"] == m["textures"]["north"], p
        # item model
        ip = os.path.join(ITEMDIR, tid + ".json")
        assert os.path.isfile(ip), ip
        im = load_json(ip)
        assert im == {"parent": "unit_operations:block/%s_c00" % tid}, im

    # 3) blockstate：9 档各 64 态；键字母序、无 ""、覆盖全部状态、模型全在
    for tier in TIERS:
        tid = tier["id"]
        bs = load_json(os.path.join(BSDIR, tid + ".json"))
        assert list(bs.keys()) == ["variants"], tid
        variants = bs["variants"]
        assert "" not in variants, tid
        assert len(variants) == 64, (tid, len(variants))
        seen = set()
        for key, body in variants.items():
            code = parse_variant_key(key, with_depleted=False)
            assert code is not None, (tid, key)
            assert code not in seen, (tid, key)
            seen.add(code)
            want = "unit_operations:block/%s_c%02d" % (tid, code)
            assert body == {"model": want}, (tid, key, body)
            mfile = want.split("/")[-1] + ".json"
            assert os.path.isfile(os.path.join(MODELDIR, mfile)), (tid, key, mfile)
            props = key.split(",")
            assert props == sorted(props, key=lambda p: p.split("=")[0]), (tid, key)
        assert seen == set(range(64)), tid

    # 4) loot table 掉自身
    for tid in ids:
        lt = load_json(os.path.join(LOOTDIR, tid + ".json"))
        assert lt["pools"][0]["entries"][0]["name"] == "unit_operations:" + tid, tid

    # 5) lang：注册键与 tooltip 键中英齐全
    zh = load_json(os.path.join(LANGDIR, "zh_cn.json"))
    en = load_json(os.path.join(LANGDIR, "en_us.json"))
    for tier in TIERS:
        for k, _zh, _en in lang_keys(tier):
            assert k in zh and k in en, ("缺 lang 键", k)
    for k in TOOLTIP_ZH:
        assert k in zh, ("缺 zh 键", k)
    for k in TOOLTIP_EN:
        assert k in en, ("缺 en 键", k)

    # 6) 与既有 v4 资产不冲突
    assert not any(fn.startswith("v4c_dry") for fn in on_disk)
    return len(on_disk)


# ── 预览总览图 ──────────────────────────────────────────────────────────────
def _preview_masks_wall(side, height, face):
    """按真实合并态算一组侧面 / 顶面预览掩码（图像坐标：列=视野左→右，行=上→下）。

    · face == "up"    ：顶视，图像左=西(x=0)、上=北(z=0) ⇒ (cx, cy) = (x, z)；
    · 侧面 north      ：图像左=东 ⇒ 世界 x = side-1-cx；图像上=顶层 ⇒ 世界 y = height-1-cy。
    """
    out = {}
    for cy in range(height):
        for cx in range(side):
            wy = height - 1 - cy
            code = 0
            if face == "up":
                wx, wz = cx, cy
                if wz > 0:
                    code |= PROP_BIT["cn"]
                if wz < side - 1:
                    code |= PROP_BIT["cs"]
                if wx > 0:
                    code |= PROP_BIT["cw"]
                if wx < side - 1:
                    code |= PROP_BIT["ce"]
                out[(cx, cy)] = face_mask("up", code)
            else:
                wx = side - 1 - cx
                if wx > 0:
                    code |= PROP_BIT["cw"]
                if wx < side - 1:
                    code |= PROP_BIT["ce"]
                if wy > 0:
                    code |= PROP_BIT["cd"]
                if wy < height - 1:
                    code |= PROP_BIT["cu"]
                out[(cx, cy)] = face_mask("north", code)
    return out


def compose_preview(grids):
    """贴图总览：6 面 m00 + 2×2×1 侧墙 + 2×2 顶视 + 3×3×2 侧墙 + 3×3 顶视 + 1×1×3 竖塔侧墙。

    所有合并图都按 FACE_DIRS 真值表取真实合并态的掩码（不是手填近似），并且**格与格之间不留缝**
    （紧贴平铺）⇒ 直接看出单块 / 2×2 / 3×3 横排侧墙读成一整只大罐、竖塔无缝、顶面一整片盖。
    """
    scale = 4
    cell = 16 * scale
    gap = 6
    label_w = 150
    top = 26
    panels = [
        # (标题, 列数, 行数, 面, 掩码表)
        ("2x2x1 wall", 2, 1, "north", _preview_masks_wall(2, 1, "north")),
        ("2x2 top", 2, 2, "up", _preview_masks_wall(2, 2, "up")),
        ("3x3x2 wall", 3, 2, "north", _preview_masks_wall(3, 2, "north")),
        ("3x3 top", 3, 3, "up", _preview_masks_wall(3, 3, "up")),
        ("1x1x3", 1, 3, "north", _preview_masks_wall(1, 3, "north")),
    ]
    x_face0 = label_w
    x = x_face0 + 6 * (cell + gap) + 10
    placed = []
    for title, ncol, nrow, face, masks in panels:
        placed.append((x, title, nrow, face, masks))
        x += ncol * cell + 14
    width = x + 4
    max_rows = max(p[2] for p in panels)
    block_h = max_rows * cell + 22
    height = top + len(TIERS) * block_h + 12
    img = Image.new("RGB", (width, height), (28, 31, 36))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    def blit(grid, x, y):
        im = Image.new("RGB", (16, 16))
        flat = [(c[0], c[1], c[2]) for row in grid for c in row]
        im.putdata(flat)
        im = im.resize((cell, cell), Image.NEAREST)
        img.paste(im, (x, y))

    # 表头
    labels = ["N", "S", "E", "W", "U", "D"]
    for i, lab in enumerate(labels):
        draw.text((x_face0 + i * (cell + gap) + 26, 8), lab, fill=(220, 224, 230), font=font)
    for px, title, _nrow, _face, _masks in placed:
        draw.text((px + 2, 8), title, fill=(220, 224, 230), font=font)

    def draw_block(row_idx, tier, title, dep=False):
        y0 = top + row_idx * block_h
        draw.text((8, y0 + cell // 2 - 6), title, fill=(235, 235, 235), font=font)
        for i, face in enumerate(FACES):
            g = render_face(tier, face, 0, dep)
            blit(g, x_face0 + i * (cell + gap), y0)
        for px, _title, _nrow, face, masks in placed:
            for (cx, cy), mask in masks.items():
                g = render_face(tier, face, mask, dep)
                blit(g, px + cx * cell, y0 + cy * cell)     # 格间无空隙：直接看拼接缝

    for i, tier in enumerate(TIERS):
        draw_block(i, tier, "T%d %s" % (i, tier["short"]))

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=False, compress_level=6)
    return buf.getvalue()


# ── 掩码方向自证（在写盘前静态断言真值表）──────────────────────────────────
def self_check_masks():
    # 掩码方向真值表（与 FACE_DIRS / 模型连纹一致，不动）
    assert face_mask("north", PROP_BIT["ce"]) == 4
    assert face_mask("north", PROP_BIT["cw"]) == 8
    assert face_mask("south", PROP_BIT["cw"]) == 4
    assert face_mask("south", PROP_BIT["ce"]) == 8
    assert face_mask("east", PROP_BIT["cs"]) == 4
    assert face_mask("east", PROP_BIT["cn"]) == 8
    assert face_mask("west", PROP_BIT["cn"]) == 4
    assert face_mask("west", PROP_BIT["cs"]) == 8
    assert face_mask("up", PROP_BIT["cn"]) == 1
    assert face_mask("up", PROP_BIT["cs"]) == 2
    assert face_mask("up", PROP_BIT["cw"]) == 4
    assert face_mask("up", PROP_BIT["ce"]) == 8
    assert face_mask("down", PROP_BIT["cs"]) == 1
    assert face_mask("down", PROP_BIT["cn"]) == 2
    assert face_mask("down", PROP_BIT["cw"]) == 4
    assert face_mask("down", PROP_BIT["ce"]) == 8
    for face in ("north", "south", "east", "west"):
        assert face_mask(face, PROP_BIT["cu"]) == 1
        assert face_mask(face, PROP_BIT["cd"]) == 2
    for tier in TIERS:
        K, S0, S1, S2, T0, T1, A = palette_side(tier)
        for face in FACES:
            g0 = render_face(tier, face, 0, False)
            gtop = render_face(tier, face, 1, False)
            gbot = render_face(tier, face, 2, False)
            gleft = render_face(tier, face, 4, False)
            gright = render_face(tier, face, 8, False)
            # 颜色数与孤立像素（所有掩码都查）
            for mask in range(16):
                g = render_face(tier, face, mask, False)
                assert len({c for row in g for c in row}) <= 7, (tier["short"], face, mask)
                assert isolated_count(g) == 0, (tier["short"], face, mask, isolated_count(g))
            assert g0[0] != gtop[0], ("top 边未去掉钢箍/框", tier["short"], face)
            assert g0[15] != gbot[15], ("bottom 边未去掉钢箍/框", tier["short"], face)
            cl, cr = (EDGE_COL_L, EDGE_COL_R) if face in SIDE_FACES else (0, 15)
            assert [g0[y][cl] for y in range(16)] != [gleft[y][cl] for y in range(16)], (
                "left 边未去掉收边", tier["short"], face, cl)
            assert [g0[y][cr] for y in range(16)] != [gright[y][cr] for y in range(16)], (
                "right 边未去掉收边", tier["short"], face, cr)
            if face in SIDE_FACES:
                # 连接边 flush：col 0 / col 15 永远是底纹（mask 0 与连接态逐点相同）
                assert [gleft[y][0] for y in range(16)] == [g0[y][0] for y in range(16)]
                assert [gright[y][15] for y in range(16)] == [g0[y][15] for y in range(16)]
                # 上下都连接（mask 3）：rows 0..2 / 13..15 为连续罐壁色（无钢箍）
                g3 = render_face(tier, face, 3, False)
                for x in range(3, 13):
                    assert g3[0][x] == T1 and g3[1][x] == T1 and g3[2][x] == T0 and g3[3][x] == T0
                    assert g3[12][x] == T0 and g3[13][x] == T0
                    assert g3[14][x] == T1 and g3[15][x] == T1
                # 横向色带贯通：mask 0 / 左连 / 右连 的色带内像素一致
                for y in (6, 7):
                    for x in (5, 6, 7, 8, 9, 10):
                        assert g0[y][x] == gleft[y][x] == gright[y][x], (
                            "色带被连接态改动", tier["short"], face, x, y)
            else:
                g15 = render_face(tier, face, 15, False)
                if face == "up":
                    # mask15 = 纯顶盖底纹（十字槽 + 档位色交点心 + 四象限铆钉）
                    for y in range(16):
                        for x in range(16):
                            assert g15[y][x] == top_deck_pixel(tier, x, y), (
                                "顶面全连接不是纯底纹", tier["short"], x, y)
                    assert g0 != g15
                    # 孤立单块（m00）才有排气阀 / 正负极端子盘核心（10x10 内板 3..12）
                    x0, y0, x1, y1 = TOP_CORE_RECT
                    assert any(g0[y][x] != top_deck_pixel(tier, x, y)
                               for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)), (
                        "孤立单块顶面没有核心组件", tier["short"])
                    # 任何水平连接（m01..m15）的内板 3..12 都只剩纯底纹（核心组件只在 m00）
                    for m in range(1, 16):
                        gm = render_face(tier, "up", m, False)
                        for y in range(y0, y1 + 1):
                            for x in range(x0, x1 + 1):
                                assert gm[y][x] == top_deck_pixel(tier, x, y), (
                                    "水平合并顶面仍画了核心组件 / 内板被改动",
                                    tier["short"], m, x, y)
                    # 连接边去边框：顶边连接（m01）rows 0..2 在 cols 3..12 必须是底纹
                    g1 = render_face(tier, "up", 1, False)
                    for y in range(3):
                        for x in range(3, 13):
                            assert g1[y][x] == top_deck_pixel(tier, x, y), (
                                "顶面连接边未去边框", tier["short"], x, y)
                    # 外角螺钉：只在横竖两邻边都未连接的角出现（m00 四角；m15 无）
                    for sx, sy in ((0, 0), (13, 0), (0, 13), (13, 13)):
                        assert g0[sy + 1][sx + 1] == S2 and g0[sy][sx] == S0, (
                            "外角螺钉缺失", tier["short"], sx, sy)
                        assert g15[sy + 1][sx + 1] != S2 or g15[sy][sx] != S0
                    assert g15[7][7] == A and g15[8][8] == A
                    g1_only = render_face(tier, "up", 1, False)   # 只上边连接：上两角无螺钉
                    assert g1_only[0][0] == S2 and g1_only[0][15] == S0
                    # 连接边无缝：左右边（col 0 / col 15）在 mask 0 与连接态同底纹（除未连接边框外）
                    for m in (4, 8):
                        gm = render_face(tier, "up", m, False)
                        assert gm[7][7] == A or m == 0
                        # 连左边（m04）时 col 0 在 rows 3..12 必须是底纹（与 m15 第 0 列同点）
                        if m == 4:
                            for y in range(3, 13):
                                assert gm[y][0] == g15[y][0], ("顶面左边未去边框", tier["short"], y)
                        if m == 8:
                            for y in range(3, 13):
                                assert gm[y][15] == g15[y][15], ("顶面右边未去边框", tier["short"], y)


def main():
    for d in (TEXDIR, MODELDIR, ITEMDIR, BSDIR, LANGDIR, LOOTDIR):
        assert os.path.isdir(d), "缺目录: " + d
    os.makedirs(PREVIEWDIR, exist_ok=True)

    self_check_masks()

    files, grids, n_tex, n_model, zh_add, en_add = build_all()
    files2, grids2, _, _, _, _ = build_all()
    assert files == files2 and grids == grids2, "两次构建字节不一致（生成器不确定）"

    written, unchanged = [], []
    for path in sorted(files):
        data = files[path]
        old = None
        if os.path.isfile(path):
            with open(path, "rb") as f:
                old = f.read()
        if old == data:
            unchanged.append(path)
            continue
        with open(path, "wb") as f:
            f.write(data)
        written.append(path)

    # 预览图（内容不同才写）
    prev = compose_preview(grids)
    prev_old = None
    if os.path.isfile(PREVIEW):
        with open(PREVIEW, "rb") as f:
            prev_old = f.read()
    if prev_old != prev:
        with open(PREVIEW, "wb") as f:
            f.write(prev)
        prev_written = True
    else:
        prev_written = False

    n_png = validate_all()

    lb = {"zh": len(json.load(open(os.path.join(LANGDIR, "zh_cn.json"), encoding="utf-8"))),
          "en": len(json.load(open(os.path.join(LANGDIR, "en_us.json"), encoding="utf-8")))}
    print("battery assets (9 tiers, prism-merge connected, big-tank textures, no lettering):")
    print("  textures   : %d  (16x16 RGB, channel <= %d; edge-aware masks, no letters)" % (n_tex, MAXCH))
    print("  blockmodels: %d  (9x64, full cube: 1 element (0,0,0)-(16,16,16), no protrusion)" % n_model)
    print("  itemmodels : 9 · blockstates: 9 (9x64) · loot: 9")
    print("  lang keys  : +%d zh / +%d en (zh total %d, en total %d)"
          % (zh_add, en_add, lb["zh"], lb["en"]))
    print("  written: %d files, unchanged: %d files; preview %s"
          % (len(written), len(unchanged), "written" if prev_written else "unchanged"))
    print("  preview: %s" % PREVIEW)
    print("  checked: %d textures on disk; 576 block models (full cube) + 9 item models; "
          "9 blockstates; 9 loot tables; lang keys present" % n_png)


if __name__ == "__main__":
    main()
