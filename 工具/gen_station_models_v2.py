#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链单方块工位 · F9 资产重画（17 站）
==============================================================

🔴 范围（2026-11-21 协调者口头修订）
    `crystal_puller` 已改多方块控制器，**不在本脚本射程**；
    它的旧单方块模型/运动件原样保留，作为「控制器占位」。
    剩下 17 站全部重画：

      上游（5） arc_furnace / wafer_saw / polisher / clean_station / furnace_station
      前道（6） spin_coater / develop_station / etch_station / strip_station /
                inspect_station / mask_writer
      掩膜（2） sputter_station / pellicle_station
      后道（4） die_attacher / wire_bonder / package_station / tester

每站硬约束
-----------
* **底部工作口朝下**：所有 element 的 `from.y >= 3`，0..3 留空给下方传送带。
* **动力/端子端口（每站只有一面）**：2026-11-22 用户裁定「可以是方块背面或
  左右一个方向，不要贯穿，多来点变式」⇒ 侧别由 `PORT_SIDE` 表钉死
  （LEFT / RIGHT / BACK）。KINETIC 站在端口面加 **8×8 齿轮箱壳体**
  （`port_boss`，与机体同材质；轴从中间穿过），轴本体由 BER 的
  `station_shaft.json`（Create 的 4×4 传动轴）按同一侧别旋转画出；
  ENERGY 站画 6×6、1px 厚的齐平端子板（`fe_port_plate`，朝外面贴 `fe_port`）。
* **每站不同轮廓**：footprint（12x12 / 14x14 / 16x12 / 14x16 …）、高度、
  顶部工作头（炉门/镜筒/压头/臂/探针）各不相同。
* **一块正面族色带**：north 面 1~2px 色带/方标，不写字。
* 平涂 + 一条结构线，≤4 色/部件；不抖动、不撒点、不画渐变。
* 不共面/不穿模：部件之间留 0.01 间隙。

产物（且仅这些）
----------------
* `textures/block/{upstream,frontend,mask,backend}_station_parts.png`
  4 张 128x128 族图集（8x8 tile；UV 0..16 映射由 `_fuv` 负责）。
* `models/block/<blockId>.json` + `<blockId>_motion.json`（17 对）
* `blockstates/<blockId>.json`（4 朝向）、`models/item/<blockId>.json`、
  `loot_table/blocks/<blockId>.json`
* `工具/station_motion_pivots.json`（下一波渲染器的枢轴表）
* 清理旧 4 站的 6 个分件运动模型（develop_chuck / develop_flywheel /
  package_head / package_flywheel / etch_plasma / mask_beam），它们被
  `<blockId>_motion.json` 统一取代。

幂等：`工具/.gen_station_models_v2.manifest.json` 记录本脚本产出；
下次运行会删掉「上次产出、这次不再产出」的文件（只在本脚本射程内）。

跑法： cd 工具 && python gen_station_models_v2.py
"""

import json
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets",
                      "unit_operations")
TEX_DIR = os.path.join(ASSETS, "textures", "block")
MODEL_BLOCK = os.path.join(ASSETS, "models", "block")
MODEL_ITEM = os.path.join(ASSETS, "models", "item")
BLOCKSTATES = os.path.join(ASSETS, "blockstates")
LOOT_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                        "unit_operations", "loot_table", "blocks")
MANIFEST = os.path.join(HERE, ".gen_station_models_v2.manifest.json")
PIVOTS = os.path.join(HERE, "station_motion_pivots.json")

G = 0.01                      # 部件间隙（1/100 像素，肉眼不可见）
FACE_ORDER = ("north", "east", "south", "west", "up", "down")

# ── 2026-11-22：17 站左侧动力口统一为「安山合金齿轮」────────────────────
#  安山合金 = Create 的灰绿金属（不是光刻机的奶油/黄铜）。四族共用同一套
#  材质色，齿轮面/轴都从这里取；每 tile 只用 3~4 色，平涂、无噪点。
ANDESITE = (124, 134, 128)        # 安山合金基色（灰绿）
ANDESITE_HI = (164, 174, 168)     # 受光面/辐条
ANDESITE_D = (84, 92, 88)         # 齿根/轮缘暗线
ANDESITE_HUB = (180, 190, 184)    # 轮毂

FAMILY_ATLAS = {
    "upstream": "upstream_station_parts",
    "frontend": "frontend_station_parts",
    "mask": "mask_station_parts",
    "backend": "backend_station_parts",
}

# 旧 4 站的分件运动模型，本波统一成 <blockId>_motion 后清理。
LEGACY_MOTION = (
    "develop_chuck", "develop_flywheel",
    "package_head", "package_flywheel",
    "etch_plasma", "mask_beam",
)


# ══════════════════════════════════════════════════════════════════════
# 色板：四族各一套（同一 tile 位置，不同颜色 = 不同族气质）
# ══════════════════════════════════════════════════════════════════════

PALETTES = {
    # 上游：铁灰 + 橙红 / 火焰
    "upstream": dict(
        body=(46, 43, 39), body_edge=(35, 33, 30), body_top=(58, 54, 49),
        body_l=(74, 69, 62), body_l_edge=(52, 48, 43),
        steel=(154, 160, 164), steel_d=(90, 96, 100), steel_hi=(200, 204, 206),
        brass=(184, 115, 51), brass_d=(122, 74, 30), brass_hi=(224, 160, 96),
        gold=(212, 168, 74), gold_d=(150, 112, 44), gold_hi=(240, 208, 130),
        rubber=(31, 28, 25), rubber_l=(52, 48, 42),
        lamp=(196, 96, 42), lamp_edge=(138, 62, 26), lamp_hi=(240, 180, 106),
        accent=(196, 80, 42), accent_d=(124, 44, 24), accent_hi=(255, 194, 122),
        accent2=(212, 168, 74), accent2_d=(150, 112, 44),
        accent2_hi=(240, 208, 130),
        glass=(42, 58, 70), glass_d=(24, 34, 42), glass_hi=(110, 154, 180),
        feature=(168, 58, 40), feature_d=(108, 36, 24), feature_hi=(255, 152, 92),
        ceramic=(206, 202, 190), ceramic_d=(146, 142, 132),
        ceramic_hi=(244, 242, 234),
        pcb=(56, 110, 72), pcb_d=(34, 72, 48), pcb_hi=(212, 168, 74),
        led_r=(140, 44, 36), led_r_d=(92, 28, 24), led_r_hi=(255, 122, 92),
        led_g=(48, 130, 66), led_g_d=(30, 84, 44), led_g_hi=(152, 242, 162),
        fe_base=(30, 34, 42), fe_edge=(20, 22, 28),
        fe_ring=(78, 130, 190), fe_dot=(150, 200, 255),
        water=(70, 140, 170), water_d=(42, 88, 108), water_hi=(176, 226, 240),
        silicon=(106, 114, 120), silicon_d=(66, 72, 78),
        silicon_hi=(176, 186, 194),
        quartz=(206, 202, 190), quartz_d=(146, 142, 132),
        quartz_hi=(244, 242, 234),
        winding=(184, 115, 51), winding_d=(122, 74, 30),
        winding_hi=(224, 160, 96),
        film=(150, 160, 176), film_d=(96, 104, 118), film_hi=(210, 220, 232),
        contact=(212, 168, 74), contact_d=(150, 112, 44),
        contact_hi=(240, 208, 130),
        chrome=(200, 204, 206), chrome_d=(120, 126, 130),
        chrome_hi=(238, 242, 244),
        cavity=(20, 18, 16), cavity_hi=(56, 50, 44),
    ),
    # 前道：白 / 浅灰 + 冷蓝 / 青
    "frontend": dict(
        body=(216, 220, 221), body_edge=(168, 174, 176),
        body_top=(240, 242, 242),
        body_l=(236, 239, 239), body_l_edge=(184, 190, 192),
        steel=(168, 176, 180), steel_d=(106, 114, 118),
        steel_hi=(220, 226, 228),
        brass=(176, 140, 78), brass_d=(116, 90, 46), brass_hi=(226, 196, 132),
        gold=(204, 174, 98), gold_d=(144, 118, 62), gold_hi=(238, 214, 152),
        rubber=(38, 40, 42), rubber_l=(62, 66, 70),
        lamp=(64, 150, 190), lamp_edge=(36, 98, 128), lamp_hi=(180, 228, 250),
        accent=(62, 124, 158), accent_d=(38, 84, 110), accent_hi=(168, 220, 240),
        accent2=(62, 158, 154), accent2_d=(38, 106, 102),
        accent2_hi=(168, 240, 232),
        glass=(42, 74, 94), glass_d=(24, 46, 62), glass_hi=(154, 216, 240),
        feature=(74, 158, 190), feature_d=(44, 106, 130),
        feature_hi=(192, 240, 255),
        ceramic=(230, 232, 232), ceramic_d=(176, 182, 184),
        ceramic_hi=(250, 252, 252),
        pcb=(56, 110, 72), pcb_d=(34, 72, 48), pcb_hi=(212, 168, 74),
        led_r=(140, 44, 36), led_r_d=(92, 28, 24), led_r_hi=(255, 122, 92),
        led_g=(48, 130, 66), led_g_d=(30, 84, 44), led_g_hi=(152, 242, 162),
        fe_base=(32, 44, 58), fe_edge=(20, 28, 38),
        fe_ring=(86, 150, 210), fe_dot=(170, 216, 255),
        water=(70, 150, 178), water_d=(42, 94, 112), water_hi=(184, 232, 246),
        silicon=(118, 126, 132), silicon_d=(74, 80, 86),
        silicon_hi=(190, 198, 206),
        quartz=(228, 230, 230), quartz_d=(170, 176, 178),
        quartz_hi=(252, 252, 252),
        winding=(176, 140, 78), winding_d=(116, 90, 46),
        winding_hi=(226, 196, 132),
        film=(160, 170, 184), film_d=(104, 112, 126), film_hi=(222, 230, 240),
        contact=(204, 174, 98), contact_d=(144, 118, 62),
        contact_hi=(238, 214, 152),
        chrome=(214, 220, 222), chrome_d=(134, 142, 146),
        chrome_hi=(244, 248, 250),
        cavity=(26, 32, 38), cavity_hi=(64, 76, 86),
    ),
    # 掩膜：紫 / 黄铜 + 深灰
    "mask": dict(
        body=(58, 58, 64), body_edge=(38, 38, 43), body_top=(74, 74, 82),
        body_l=(78, 78, 88), body_l_edge=(50, 50, 58),
        steel=(154, 160, 164), steel_d=(90, 96, 100), steel_hi=(200, 204, 206),
        brass=(184, 140, 70), brass_d=(120, 88, 40), brass_hi=(230, 190, 120),
        gold=(212, 168, 74), gold_d=(150, 112, 44), gold_hi=(240, 208, 130),
        rubber=(30, 29, 32), rubber_l=(52, 50, 56),
        lamp=(160, 120, 220), lamp_edge=(100, 72, 150), lamp_hi=(220, 190, 255),
        accent=(108, 78, 158), accent_d=(72, 50, 108), accent_hi=(192, 168, 232),
        accent2=(184, 140, 70), accent2_d=(120, 88, 40),
        accent2_hi=(230, 190, 120),
        glass=(52, 42, 74), glass_d=(30, 22, 44), glass_hi=(168, 144, 214),
        feature=(128, 96, 180), feature_d=(82, 58, 122),
        feature_hi=(214, 190, 255),
        ceramic=(198, 196, 188), ceramic_d=(140, 138, 130),
        ceramic_hi=(236, 234, 226),
        pcb=(56, 110, 72), pcb_d=(34, 72, 48), pcb_hi=(212, 168, 74),
        led_r=(140, 44, 36), led_r_d=(92, 28, 24), led_r_hi=(255, 122, 92),
        led_g=(48, 130, 66), led_g_d=(30, 84, 44), led_g_hi=(152, 242, 162),
        fe_base=(30, 34, 46), fe_edge=(18, 22, 30),
        fe_ring=(78, 132, 196), fe_dot=(150, 204, 255),
        water=(70, 140, 170), water_d=(42, 88, 108), water_hi=(176, 226, 240),
        silicon=(110, 116, 124), silicon_d=(68, 74, 80),
        silicon_hi=(182, 190, 198),
        quartz=(206, 202, 190), quartz_d=(146, 142, 132),
        quartz_hi=(244, 242, 234),
        winding=(184, 140, 70), winding_d=(120, 88, 40),
        winding_hi=(230, 190, 120),
        film=(148, 140, 170), film_d=(94, 88, 112), film_hi=(208, 200, 230),
        contact=(212, 168, 74), contact_d=(150, 112, 44),
        contact_hi=(240, 208, 130),
        chrome=(210, 214, 218), chrome_d=(128, 134, 138),
        chrome_hi=(242, 246, 248),
        cavity=(22, 20, 28), cavity_hi=(58, 52, 70),
    ),
    # 后道：橙 / 黄铜 + 深灰
    "backend": dict(
        body=(51, 49, 46), body_edge=(33, 32, 30), body_top=(66, 63, 59),
        body_l=(74, 70, 64), body_l_edge=(48, 45, 41),
        steel=(154, 160, 164), steel_d=(90, 96, 100), steel_hi=(200, 204, 206),
        brass=(188, 144, 64), brass_d=(124, 92, 38), brass_hi=(232, 196, 124),
        gold=(212, 168, 74), gold_d=(150, 112, 44), gold_hi=(240, 208, 130),
        rubber=(31, 29, 27), rubber_l=(54, 50, 46),
        lamp=(200, 120, 52), lamp_edge=(134, 74, 28), lamp_hi=(248, 190, 116),
        accent=(196, 122, 58), accent_d=(128, 74, 30), accent_hi=(248, 192, 124),
        accent2=(188, 144, 64), accent2_d=(124, 92, 38),
        accent2_hi=(232, 196, 124),
        glass=(46, 58, 70), glass_d=(26, 34, 42), glass_hi=(116, 158, 184),
        feature=(196, 122, 58), feature_d=(128, 74, 30), feature_hi=(248, 192, 124),
        ceramic=(198, 196, 188), ceramic_d=(140, 138, 130),
        ceramic_hi=(236, 234, 226),
        pcb=(56, 110, 72), pcb_d=(34, 72, 48), pcb_hi=(212, 168, 74),
        led_r=(140, 44, 36), led_r_d=(92, 28, 24), led_r_hi=(255, 122, 92),
        led_g=(48, 130, 66), led_g_d=(30, 84, 44), led_g_hi=(152, 242, 162),
        fe_base=(30, 34, 44), fe_edge=(18, 22, 30),
        fe_ring=(78, 130, 192), fe_dot=(150, 202, 255),
        water=(70, 140, 170), water_d=(42, 88, 108), water_hi=(176, 226, 240),
        silicon=(110, 116, 122), silicon_d=(68, 74, 80),
        silicon_hi=(182, 190, 198),
        quartz=(206, 202, 190), quartz_d=(146, 142, 132),
        quartz_hi=(244, 242, 234),
        winding=(188, 144, 64), winding_d=(124, 92, 38),
        winding_hi=(232, 196, 124),
        film=(152, 156, 166), film_d=(96, 100, 110), film_hi=(212, 216, 226),
        contact=(212, 168, 74), contact_d=(150, 112, 44),
        contact_hi=(240, 208, 130),
        chrome=(200, 204, 206), chrome_d=(120, 126, 130),
        chrome_hi=(238, 242, 244),
        cavity=(20, 19, 18), cavity_hi=(56, 52, 48),
    ),
}


# ══════════════════════════════════════════════════════════════════════
# 图集绘制（平涂 + 一条结构线）
# ══════════════════════════════════════════════════════════════════════

def _tile(fill):
    return Image.new("RGBA", (16, 16), fill + (255,))


def _put(im, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        im.putpixel((x, y), c + (255,))


def _border(im, c):
    for i in range(16):
        for (x, y) in ((i, 0), (i, 15), (0, i), (15, i)):
            _put(im, x, y, c)


def tile_body(flat, edge, top=None):
    """平涂机身 + 四边 1px 暗边。

    2026-11-22 清洗：删掉旧的「第 0 行整行高光」。前道白机身上那一行
    body_top(#F0F2F2) 比机身更白，在方块边缘读成一条莫名其妙的亮线；
    平涂后机身只有「本色 + 1px 暗边」两色。
    """
    im = _tile(flat)
    _border(im, edge)
    return im


def tile_line(fill, edge, hi, orient="h", seam=None):
    """平涂 + 四边 1px 暗边 + 1px 结构线。

    2026-11-22 清洗：原来的中央高光是 2px，在深色框架上读成一条白线；
    统一收成 1px。深色框架（如 steel_d）传 seam=暗色，画成 1px 暗缝，
    而不是亮线。
    """
    im = _tile(fill)
    _border(im, edge)
    c = hi if seam is None else seam
    if orient == "v":
        for y in range(2, 14):
            _put(im, 7, y, c)
    else:
        for x in range(2, 14):
            _put(im, x, 7, c)
    return im


def tile_glass(dark, deeper, hi):
    im = _tile(dark)
    _border(im, deeper)
    for y in range(3, 13):
        _put(im, 5, y, hi)
        _put(im, 6, y, hi)
    return im


def tile_led(base, dark, hi):
    im = _tile(base)
    _border(im, dark)
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, hi)
    return im


def tile_shaft(base, dark, key):
    im = _tile(base)
    _border(im, dark)
    for y in range(16):
        _put(im, 4, y, key)
    return im


def tile_flywheel():
    """安山合金齿轮面：轮毂 + 四根辐条 + 齿根轮缘，平涂无噪点。

    2026-11-22：旧的铸铁/黄铜 6×6 小轮改成 10×10 安山合金齿轮；贴图只保留
    三档灰绿（基色 / 受光 / 暗线）与轮毂，不撒随机点、不画锈斑。
    """
    im = _tile(ANDESITE)
    _border(im, ANDESITE_D)
    # 齿根圆（方形轮缘，1px 暗线）
    for i in range(2, 14):
        _put(im, i, 2, ANDESITE_D)
        _put(im, i, 13, ANDESITE_D)
        _put(im, 2, i, ANDESITE_D)
        _put(im, 13, i, ANDESITE_D)
    # 十字辐条（2px 受光）
    for i in range(4, 12):
        _put(im, 7, i, ANDESITE_HI)
        _put(im, 8, i, ANDESITE_HI)
        _put(im, i, 7, ANDESITE_HI)
        _put(im, i, 8, ANDESITE_HI)
    # 轮毂（4×4 亮面 + 2×2 暗芯）
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, ANDESITE_HUB)
    for y in (7, 8):
        for x in (7, 8):
            _put(im, x, y, ANDESITE_D)
    return im


def tile_axle():
    """安山合金传动轴：平涂 + 一条轴键亮线（接到机体面的 4×4 轴头）。"""
    im = _tile(ANDESITE)
    _border(im, ANDESITE_D)
    for y in range(2, 14):
        _put(im, 7, y, ANDESITE_HI)
        _put(im, 8, y, ANDESITE_HI)
    return im


def tile_belt(base, line):
    im = _tile(base)
    for x in range(16):
        for y in (7, 8):
            _put(im, x, y, line)
    return im


def tile_fe(base, edge, ring, dot):
    im = _tile(base)
    _border(im, edge)
    for i in range(3, 13):
        _put(im, i, 3, ring)
        _put(im, i, 12, ring)
        _put(im, 3, i, ring)
        _put(im, 12, i, ring)
    for y in (7, 8):
        for x in (7, 8):
            _put(im, x, y, dot)
    return im


def tile_stripe(base, dark, hi):
    im = _tile(base)
    for i in range(16):
        for j in range(16):
            if (i + j) % 6 < 2:
                _put(im, i, j, dark)
    for x in range(2, 14):
        _put(im, x, 7, hi)
        _put(im, x, 8, hi)
    return im


def tile_electrode(base, dark, hi):
    im = _tile(base)
    _border(im, dark)
    for y in range(10, 15):
        _put(im, 7, y, hi)
        _put(im, 8, y, hi)
    for x in range(2, 14):
        _put(im, x, 3, hi)
    return im


def _shade(c, f):
    """按比例压暗一个颜色（用于深色框架的 1px 暗缝）。"""
    return tuple(max(0, min(255, int(round(v * f)))) for v in c)


def tile_diag(base, dark, hi=None):
    """平涂 + 四边 1px 暗边。

    2026-11-22 清洗：删掉旧的 2px 对角高光。它没有任何信息含义，被盖板 /
    顶面 UV 拉长后就是一条锯齿状白斜线（wafer_saw / mask_writer 最明显）。
    对角高光删除后 tile 只剩本色与暗边，唯一色数下降。
    """
    im = _tile(base)
    _border(im, dark)
    return im


def tile_water(base, dark, hi):
    im = _tile(base)
    _border(im, dark)
    for x in range(16):
        for y in (4, 8):
            _put(im, x, y, dark)
        _put(im, x, 12, hi)
    return im


def tile_plasma(base, dark, hi):
    im = _tile(base)
    _border(im, dark)
    for y in range(2, 14):
        _put(im, 5, y, hi)
        _put(im, 9, y, hi)
    return im


def _fuv(col, row):
    """8x8 图集：tile (col,row) -> 0..16 UV 空间 [x0,y0,x1,y1]。"""
    return [col * 2, row * 2, col * 2 + 2, row * 2 + 2]


def build_family_atlas(family):
    """画 128x128 族图集，返回 (image, uv_map)。"""
    p = PALETTES[family]
    tiles = [
        # 结构件
        (0, 0, "body", tile_body(p["body"], p["body_edge"], p["body_top"])),
        (1, 0, "body_l", tile_body(p["body_l"], p["body_l_edge"], p["body_top"])),
        (2, 0, "steel", tile_diag(p["steel"], p["steel_d"], p["steel_hi"])),
        (3, 0, "steel_d", tile_line(p["steel_d"], p["body_edge"],
                                    p["steel"], "h",
                                    seam=_shade(p["steel_d"], 0.62))),
        (4, 0, "brass", tile_line(p["brass"], p["brass_d"],
                                  p["brass_hi"], "h")),
        (5, 0, "gold", tile_diag(p["gold"], p["gold_d"], p["gold_hi"])),
        (6, 0, "rubber", tile_line(p["rubber"], p["body_edge"],
                                   p["rubber_l"], "h")),
        (7, 0, "lamp", tile_led(p["lamp"], p["lamp_edge"], p["lamp_hi"])),
        # 功能面 / 强调色
        (0, 1, "accent", tile_line(p["accent"], p["accent_d"],
                                   p["accent_hi"], "h")),
        (1, 1, "accent_v", tile_line(p["accent"], p["accent_d"],
                                     p["accent_hi"], "v")),
        (2, 1, "glass", tile_glass(p["glass"], p["glass_d"], p["glass_hi"])),
        (3, 1, "feature", tile_line(p["feature"], p["feature_d"],
                                    p["feature_hi"], "h")),
        (4, 1, "ceramic", tile_line(p["ceramic"], p["ceramic_d"],
                                    p["ceramic_hi"], "h")),
        (5, 1, "pcb", tile_line(p["pcb"], p["pcb_d"], p["pcb_hi"], "h")),
        (6, 1, "led_r", tile_led(p["led_r"], p["led_r_d"], p["led_r_hi"])),
        (7, 1, "led_g", tile_led(p["led_g"], p["led_g_d"], p["led_g_hi"])),
        # 机械件
        (0, 2, "shaft", tile_shaft(p["steel_d"], p["body_edge"],
                                   p["steel_hi"])),
        (1, 2, "flywheel", tile_flywheel()),
        (0, 5, "andesite", tile_axle()),
        (2, 2, "belt", tile_belt(p["rubber"], p["rubber_l"])),
        (3, 2, "fe_port", tile_fe(p["fe_base"], p["fe_edge"],
                                  p["fe_ring"], p["fe_dot"])),
        (4, 2, "chrome", tile_diag(p["chrome"], p["chrome_d"],
                                   p["chrome_hi"])),
        (5, 2, "cavity", tile_line(p["cavity"], p["body_edge"],
                                   p["cavity_hi"], "h")),
        (6, 2, "hazard", tile_stripe(p["accent"], p["accent_d"],
                                     p["accent_hi"])),
        (7, 2, "electrode", tile_electrode(p["steel_d"], p["body_edge"],
                                           p["brass_hi"])),
        # 每站强调色变体（族内 8 种）
        (0, 3, "acc0", tile_line(p["accent"], p["accent_d"],
                                 p["accent_hi"], "h")),
        (1, 3, "acc1", tile_line(p["accent"], p["accent_d"],
                                 p["accent_hi"], "v")),
        (2, 3, "acc2", tile_line(p["accent2"], p["accent2_d"],
                                 p["accent2_hi"], "h")),
        (3, 3, "acc3", tile_line(p["accent2"], p["accent2_d"],
                                 p["accent2_hi"], "v")),
        (4, 3, "acc4", tile_line(p["feature"], p["feature_d"],
                                 p["feature_hi"], "h")),
        (5, 3, "acc5", tile_line(p["feature"], p["feature_d"],
                                 p["feature_hi"], "v")),
        (6, 3, "acc6", tile_line(p["accent_hi"], p["accent_d"],
                                 p["accent"], "h")),
        (7, 3, "acc7", tile_line(p["steel_hi"], p["steel_d"],
                                 p["steel"], "v")),
        # 工艺面
        (0, 4, "water", tile_water(p["water"], p["water_d"], p["water_hi"])),
        (1, 4, "plasma", tile_plasma(p["feature"], p["feature_d"],
                                     p["feature_hi"])),
        (2, 4, "silicon", tile_diag(p["silicon"], p["silicon_d"],
                                    p["silicon_hi"])),
        (3, 4, "quartz", tile_diag(p["quartz"], p["quartz_d"],
                                   p["quartz_hi"])),
        (4, 4, "winding", tile_line(p["winding"], p["winding_d"],
                                    p["winding_hi"], "v")),
        (5, 4, "film", tile_line(p["film"], p["film_d"], p["film_hi"], "h")),
        (6, 4, "wafer", tile_diag(p["silicon"], p["silicon_d"],
                                  p["silicon_hi"])),
        (7, 4, "contact", tile_led(p["contact"], p["contact_d"],
                                   p["contact_hi"])),
    ]
    atlas = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    uv = {}
    for col, row, name, im in tiles:
        atlas.paste(im, (col * 16, row * 16))
        uv[name] = _fuv(col, row)
    return atlas, uv


def tile_colors(im):
    cols = set()
    for y in range(16):
        for x in range(16):
            r, g, b, a = im.getpixel((x, y))
            if a >= 128:
                cols.add((r, g, b))
    return cols


# ══════════════════════════════════════════════════════════════════════
# 模型工具
# ══════════════════════════════════════════════════════════════════════

def num(v):
    v = float(v)
    return int(v) if v == int(v) else round(v, 4)


def el(name, frm, to, A, uv="body", faces=None):
    """六面 element；uv 是默认 UV 名，faces 可按面覆盖 UV 名。"""
    fu = {}
    for k, v in (faces or {}).items():
        fu[k] = list(A[v]) if isinstance(v, str) else list(v)
    default = list(A[uv]) if isinstance(uv, str) else list(uv)
    return {
        "name": name,
        "from": [num(v) for v in frm],
        "to": [num(v) for v in to],
        "faces": {
            k: {"uv": list(fu.get(k, default)), "texture": "#0"}
            for k in FACE_ORDER
        },
    }


def box(A, name, frm, to, uv="body", faces=None):
    return el(name, frm, to, A, uv, faces)


def front_panel(A, name, body_zmin, x0, y0, x1, y1, uv, depth=0.2):
    """挂在正面（north）的薄板；与机体留 0.01 间隙。"""
    z1 = body_zmin - G
    z0 = z1 - depth
    return box(A, name, (x0, y0, z0), (x1, y1, z1), uv=uv)


def top_box(A, name, body_ymax, x0, z0, x1, z1, y1, uv="body", faces=None):
    return box(A, name, (x0, body_ymax + G, z0), (x1, y1, z1),
               uv=uv, faces=faces)


def side_box(A, name, body_xmax, y0, z0, y1, z1, x1, uv="body"):
    return box(A, name, (body_xmax + G, y0, z0), (x1, y1, z1), uv=uv)


# ── 2026-11-22：每站一面的动力端口（侧别表 = Java StationKind.PortSide）──────
#  方向相对机器正面（模型 front = north）：LEFT = west、RIGHT = east、BACK = south。
#  Java / 本生成器 / gen_process_stations.py / 自测共用这一张表，不许各写一份。
PORT_SIDE = {
    "arc_furnace": "LEFT",
    "wafer_saw": "BACK",
    "polisher": "RIGHT",
    "clean_station": "BACK",
    "furnace_station": "BACK",
    "spin_coater": "LEFT",
    "develop_station": "RIGHT",
    "etch_station": "RIGHT",
    "strip_station": "LEFT",
    "inspect_station": "BACK",
    "mask_writer": "RIGHT",
    "sputter_station": "LEFT",
    "pellicle_station": "BACK",
    "die_attacher": "LEFT",
    "wire_bonder": "BACK",
    "package_station": "RIGHT",
    "tester": "RIGHT",
    # 两台炉控制器由 gen_process_stations.py 生成（这里只登记，便于共用口径）
    "zone_refiner": "LEFT",
    "crystal_puller": "RIGHT",
}

#: 齿轮箱壳体的外框（贴面那一侧 8×8，包住 4×4 轴）：y / 横向 4..12。
BOSS_Y0, BOSS_Y1 = 5.0, 12.0
BOSS_LAT0, BOSS_LAT1 = 4.0, 12.0
#: 4×4 轴颈（轴中心 y=8 / 横向 8）。
NECK_Y0, NECK_Y1 = 6.0, 10.0
NECK_LAT0, NECK_LAT1 = 6.0, 10.0


def _side_box(A, name, side, y0, y1, lat0, lat1, deep0, deep1,
              uv="body", out_uv=None):
    """按侧别把 (y, 横向, 深度) 盒放到模型坐标。

    LEFT / RIGHT 的深度轴是 X，BACK 的深度轴是 Z（横向则分别是 Z / X）。
    ``out_uv`` 只贴给朝外那一面（FE 端子板用）。
    """
    faces = None
    if out_uv:
        outward = {"LEFT": "west", "RIGHT": "east", "BACK": "south"}[side]
        faces = {outward: out_uv}
    if side in ("LEFT", "RIGHT"):
        frm = (deep0, y0, lat0)
        to = (deep1, y1, lat1)
    else:                                                   # BACK
        frm = (lat0, y0, deep0)
        to = (lat1, y1, deep1)
    return box(A, name, frm, to, uv=uv, faces=faces)


def kinetic_port(A, side, body_face, flange=1.5):
    """应力站的齿轮箱壳体：贴在端口面、包住轴入体处，轴从中间穿过。

    * 外框 ``port_boss``：8×8（y5..12 / 横向 4..12），从方块面到 ``flange``
      深；若机体面比 ``flange`` 更靠外，就只做到机体面，免得与机体穿模。
    * 轴颈 ``port_neck``：4×4（y6..10 / 横向 6..10），把外框接到机体面。
      轴正好从这 4×4 孔里穿进去；两条盒都<b>只接触</b>机体，不重叠。
    * 材质用机体同族的 ``body`` tile，不是 Create 的轴贴图 —— 用户要的是
      「机器自己的齿轮箱壳体」，轴本体仍由 BER 的 station_shaft 画。
    """
    if side == "LEFT":
        inner = min(flange, body_face)
        deep0, deep1 = 0.0, inner
        neck0, neck1 = inner, body_face
    else:                                                   # RIGHT / BACK
        inner = max(16.0 - flange, body_face)
        deep0, deep1 = inner, 16.0
        neck0, neck1 = body_face, inner
    out = [_side_box(A, "port_boss", side, BOSS_Y0, BOSS_Y1,
                     BOSS_LAT0, BOSS_LAT1, deep0, deep1, uv="body")]
    if neck1 - neck0 > 0.02:
        out.append(_side_box(A, "port_neck", side, NECK_Y0, NECK_Y1,
                             NECK_LAT0, NECK_LAT1, neck0, neck1, uv="body"))
    return out


def fe_port(A, side, body_face, y_center, lat_center, plate=1.0):
    """FE 站的齐平端子板：6×6、1px 厚，外端面落在方块面。

    * ``fe_port_plate``：6×6，朝外那一面贴 ``fe_port``；
    * 机体面比 1px 更深时，用 4×4 的 ``fe_port_neck`` 接到机体面；
    * 只接触机体，不穿模。
    """
    y0, y1 = y_center - 3.0, y_center + 3.0
    lat0, lat1 = lat_center - 3.0, lat_center + 3.0
    if side == "LEFT":
        p0, p1 = 0.0, plate
        neck0, neck1 = plate, body_face
    else:                                                   # RIGHT / BACK
        p0, p1 = 16.0 - plate, 16.0
        neck0, neck1 = body_face, 16.0 - plate
    out = [_side_box(A, "fe_port_plate", side, y0, y1, lat0, lat1,
                     p0, p1, uv="steel_d", out_uv="fe_port")]
    if neck1 - neck0 > 0.02:
        out.append(_side_box(A, "fe_port_neck", side,
                             y_center - 2.0, y_center + 2.0,
                             lat0 + 1.0, lat1 - 1.0,
                             neck0, neck1, uv="steel_d"))
    return out


def station_port(A, block_id, mode, body_face, y_center=8.0, lat_center=8.0):
    """按 ``PORT_SIDE`` 给该站生成唯一一面动力口。"""
    side = PORT_SIDE[block_id]
    if mode == "kinetic":
        return kinetic_port(A, side, body_face)
    return fe_port(A, side, body_face, y_center, lat_center)


def flywheel(A, body_xmin):
    """左侧应力口 —— **不再生成任何几何**（2026-11-22 用户裁定）。

    用户原话：「你的传动轴改成啥了，就是按照机械动力的传动轴改就行了啊。」
    ⇒ 17 站的动力口统一改由 BER 的 ``station_shaft.json``（Create 的
    ``create:block/axis`` 4×4 传动轴）画在方块中心，静态/运动模型里不再烘
    安山齿轮 / 齿 / 轴头。保留本函数是为了让 17 站的调用点与枢轴表不动；
    返回空列表即「这一站没有自带动力件」。
    """
    return []


# ══════════════════════════════════════════════════════════════════════
# 17 站静态机体
# ══════════════════════════════════════════════════════════════════════

def arc_furnace(A):
    """电弧炉（FE，14x14，高 16）：矮胖炉体 + 3 根电极 + 侧电弧窗 + 橙热。"""
    E = [
        box(A, "body", (1, 3, 1), (15, 11, 15), uv="body",
            faces={"down": "acc0"}),
        box(A, "lid", (2, 11.01, 2), (14, 13, 14), uv="body_l"),
        box(A, "electrode_a", (4.0, 13.01, 7.0), (5.2, 15.4, 9.0),
            uv="electrode"),
        box(A, "electrode_b", (7.4, 13.01, 7.0), (8.6, 15.4, 9.0),
            uv="electrode"),
        box(A, "electrode_c", (10.8, 13.01, 7.0), (12.0, 15.4, 9.0),
            uv="electrode"),
        box(A, "electrode_cap_a", (3.9, 15.41, 6.9), (5.3, 16.0, 9.1),
            uv="brass"),
        box(A, "electrode_cap_b", (7.3, 15.41, 6.9), (8.7, 16.0, 9.1),
            uv="brass"),
        box(A, "electrode_cap_c", (10.7, 15.41, 6.9), (12.1, 16.0, 9.1),
            uv="brass"),
        front_panel(A, "arc_window", 1, 4, 5, 12, 9, "acc0"),
        side_box(A, "arc_side_window", 15, 5, 4, 9, 12, 15.2, uv="acc1"),
        front_panel(A, "front_band", 1, 5, 3.4, 11, 4.4, "acc1", depth=0.1),
        top_box(A, "lamp", 13, 12.5, 2.0, 14, 3.5, 14, uv="lamp"),
    ]
    return E + station_port(A, "arc_furnace", "fe", 1, y_center=8, lat_center=8)


def wafer_saw(A):
    """切片机（应力，16x12，机身高 11）：横向锯片护罩 + 送料台 + 黄铜。"""
    E = [
        box(A, "table", (1, 3, 2), (15, 4, 14), uv="steel_d",
            faces={"down": "rubber"}),
        box(A, "guard_top", (1, 7.01, 2), (15, 8, 8), uv="steel"),
        box(A, "guard_front", (1, 4.01, 2), (15, 7, 3), uv="steel_d"),
        box(A, "guard_w", (1, 4.01, 3), (2, 7, 8), uv="steel_d"),
        box(A, "guard_e", (14, 4.01, 3), (15, 7, 8), uv="steel_d"),
        box(A, "motor", (2, 4.01, 8.2), (14, 10, 14), uv="body"),
        front_panel(A, "control_panel", 3, 4, 4.5, 12, 6.5, "acc0"),
        front_panel(A, "front_band", 2, 5, 3.2, 11, 3.8, "acc1", depth=0.1),
        top_box(A, "lamp", 8, 12.0, 2.2, 13.0, 3.4, 9.4, uv="lamp"),
    ]
    return E + station_port(A, "wafer_saw", "kinetic", 14)


def polisher(A):
    """抛光机（应力，14x14，高 14）：圆形抛光盘 + 摆动压头 + 钢。"""
    E = [
        box(A, "ring_n", (1, 3, 1), (15, 5, 4), uv="steel_d",
            faces={"down": "acc0"}),
        box(A, "ring_s", (1, 3, 12), (15, 5, 15), uv="steel_d"),
        box(A, "ring_w", (1, 3, 4), (4, 5, 12), uv="steel_d"),
        box(A, "ring_e", (12, 3, 4), (15, 5, 12), uv="steel_d"),
        box(A, "body", (2, 5.01, 2), (14, 10, 14), uv="body"),
        box(A, "column", (2, 10.01, 2), (5, 12, 5), uv="steel_d"),
        box(A, "arm", (2, 12.01, 2), (14, 14, 6), uv="steel"),
        box(A, "head_carriage", (7, 10.01, 4.5), (11, 12, 7), uv="steel_d"),
        front_panel(A, "control_panel", 2, 4, 6, 12, 9, "acc0"),
        front_panel(A, "front_band", 1, 5, 3.4, 11, 4.2, "acc1", depth=0.1),
        top_box(A, "lamp", 14, 12.0, 2.2, 13.0, 3.4, 15.2, uv="lamp"),
    ]
    return E + station_port(A, "polisher", "kinetic", 14)


def clean_station(A):
    """清洗站（应力，16x12，高 12）：开口水槽 + 超声振子 + 水蓝。"""
    E = [
        box(A, "tank_n", (1, 3, 2), (15, 6, 4), uv="steel_d",
            faces={"down": "water"}),
        box(A, "tank_s", (1, 3, 12), (15, 6, 14), uv="steel_d"),
        box(A, "tank_w", (1, 3, 4), (4, 6, 12), uv="steel_d"),
        box(A, "tank_e", (12, 3, 4), (15, 6, 12), uv="steel_d"),
        box(A, "water", (4, 3.01, 4), (12, 3.6, 12), uv="water",
            faces={"up": "water"}),
        box(A, "body", (2, 6.01, 2), (14, 10, 14), uv="body"),
        box(A, "transducer_w", (4, 10.01, 9.5), (6, 11, 12.5), uv="acc0"),
        box(A, "transducer_e", (10, 10.01, 9.5), (12, 11, 12.5), uv="acc0"),
        front_panel(A, "control_panel", 2, 4, 7, 12, 9.5, "acc0"),
        front_panel(A, "front_band", 2, 5, 3.4, 11, 4.4, "acc1", depth=0.1),
        top_box(A, "lamp", 10, 12.0, 2.2, 13.0, 3.4, 11.2, uv="lamp"),
    ]
    return E + station_port(A, "clean_station", "kinetic", 14)


def furnace_station(A):
    """高温炉（FE，12x12，高 16）：炉门 + 加热丝 + 橙光。"""
    E = [
        box(A, "body", (2, 3, 2), (14, 15, 14), uv="body",
            faces={"down": "acc0"}),
        front_panel(A, "door", 2, 4, 5, 12, 13, "acc0", depth=0.2),
        box(A, "heat_a", (4.5, 6.0, 1.68), (11.5, 6.5, 1.78), uv="feature"),
        box(A, "heat_b", (4.5, 10.0, 1.68), (11.5, 10.5, 1.78), uv="feature"),
        box(A, "handle", (5, 8, 1.68), (11, 9, 1.78), uv="gold"),
        box(A, "chimney", (9, 15.01, 9), (12, 16.4, 12), uv="steel"),
        top_box(A, "lamp", 15, 3.0, 3.0, 5.0, 5.0, 16.2, uv="lamp"),
        front_panel(A, "front_band", 2, 5, 3.4, 11, 4.4, "acc1", depth=0.1),
        # 2026-11-23 气体口（氧气，右面）：黄铜法兰 + 钢制 2×2 管嘴。
        # 与 StationKind.FURNACE.gasSide() = RIGHT 同一侧；FE 在背面，不冲突。
        box(A, "gas_in_flange", (14.01, 6, 6), (14.41, 10, 10), uv="brass"),
        box(A, "gas_in_pipe", (14.42, 7, 7), (16.0, 9, 9), uv="steel"),
    ]
    return E + station_port(A, "furnace_station", "fe", 14, y_center=8, lat_center=8)


def spin_coater(A):
    """涂胶站（应力，14x14，高 12）：卡盘 + 滴胶臂 + 洁净白/蓝。"""
    E = [
        box(A, "bowl_n", (1, 3, 1), (15, 5, 4), uv="body_l",
            faces={"down": "acc0"}),
        box(A, "bowl_s", (1, 3, 12), (15, 5, 15), uv="body_l"),
        box(A, "bowl_w", (1, 3, 4), (4, 5, 12), uv="body_l"),
        box(A, "bowl_e", (12, 3, 4), (15, 5, 12), uv="body_l"),
        box(A, "body", (3, 5.01, 3), (13, 9, 13), uv="body"),
        box(A, "arm_column", (3, 9.01, 3), (5, 11, 5), uv="steel_d"),
        box(A, "arm", (3, 11.01, 3), (13, 12.5, 5), uv="steel"),
        box(A, "nozzle", (7, 9.5, 4.2), (9, 11, 6.0), uv="brass"),
        front_panel(A, "control_panel", 3, 5, 6, 11, 8.5, "acc0"),
        front_panel(A, "front_band", 1, 5, 3.4, 11, 4.2, "acc1", depth=0.1),
        top_box(A, "lamp", 12.5, 11.0, 3.2, 12.6, 4.4, 13.7, uv="lamp"),
    ]
    return E + station_port(A, "spin_coater", "kinetic", 3)


def develop_station(A):
    """显影站（应力，16x14，高 14）：甩胶碗 + 喷头 + 实验室蓝。"""
    E = [
        box(A, "bowl_n", (1, 3, 1), (15, 5, 4), uv="body_l",
            faces={"down": "acc1"}),
        box(A, "bowl_s", (1, 3, 12), (15, 5, 15), uv="body_l"),
        box(A, "bowl_w", (1, 3, 4), (4, 5, 12), uv="body_l"),
        box(A, "bowl_e", (12, 3, 4), (15, 5, 12), uv="body_l"),
        box(A, "body", (3, 5.01, 3), (13, 10, 13), uv="body"),
        box(A, "console", (0, 5, 4), (0.99, 10, 12), uv="body_l"),
        box(A, "arm_column", (3, 10.01, 3), (5, 12, 5), uv="steel_d"),
        box(A, "arm", (3, 12.01, 3), (13, 13.5, 5), uv="steel"),
        box(A, "nozzle", (7, 10.5, 4.2), (9, 12, 6.0), uv="brass"),
        front_panel(A, "control_panel", 3, 5, 6.5, 11, 9, "acc1"),
        front_panel(A, "front_band", 1, 5, 3.4, 11, 4.2, "acc0", depth=0.1),
        box(A, "console_panel", (0.1, 6, 3.79), (0.8, 9, 3.99), uv="acc0"),
        top_box(A, "lamp", 13.5, 11.0, 3.2, 12.6, 4.4, 14.7, uv="lamp"),
    ]
    return E + station_port(A, "develop_station", "kinetic", 13)


def etch_station(A):
    """刻蚀站（FE，14x16，高 16）：等离子腔 + 观察窗 + 紫/蓝。"""
    E = [
        box(A, "hood_n", (4, 3, 2), (12, 4, 4), uv="steel_d",
            faces={"down": "acc0"}),
        box(A, "hood_s", (4, 3, 12), (12, 4, 14), uv="steel_d"),
        box(A, "hood_w", (4, 3, 4), (5, 4, 12), uv="steel_d"),
        box(A, "hood_e", (11, 3, 4), (12, 4, 12), uv="steel_d"),
        box(A, "body", (1, 4.01, 2), (15, 15, 14), uv="body",
            faces={"down": "cavity"}),
        box(A, "top_cap", (2, 15.01, 3), (14, 16, 13), uv="body_l"),
        front_panel(A, "viewport", 2, 5, 8, 11, 12, "acc0"),
        box(A, "electrode_w", (0.6, 6, 6), (1, 10, 10), uv="electrode"),
        front_panel(A, "front_band", 2, 5, 3.2, 11, 4.2, "acc1", depth=0.1),
        top_box(A, "lamp", 16, 12.2, 4.0, 14.0, 5.2, 16.9, uv="lamp"),
        # 2026-11-23 气体口（氯气，背面）：黄铜法兰 + 钢制 2×2 管嘴。
        # 与 StationKind.ETCH.gasSide() = BACK 同一侧；FE 在右面，不冲突。
        box(A, "gas_in_flange", (6, 6, 14.01), (10, 10, 14.41), uv="brass"),
        box(A, "gas_in_pipe", (7, 7, 14.42), (9, 9, 16.0), uv="steel"),
    ]
    return E + station_port(A, "etch_station", "fe", 15, y_center=8, lat_center=8)


def strip_station(A):
    """去胶站（FE，14x14，高 16）：等离子腔 + 排气口 + 紫。"""
    E = [
        box(A, "chamber", (1, 3, 1), (15, 15, 15), uv="body",
            faces={"down": "acc0"}),
        box(A, "vent_base", (15.01, 10, 5), (15.3, 14, 8), uv="steel_d"),
        box(A, "vent_slot_a", (15.31, 11, 5.5), (15.4, 11.5, 7.5),
            uv="cavity"),
        box(A, "vent_slot_b", (15.31, 12.5, 5.5), (15.4, 13, 7.5),
            uv="cavity"),
        front_panel(A, "viewport", 1, 5, 8, 11, 12, "acc1"),
        box(A, "exhaust", (7, 15.01, 7), (9, 16.0, 9), uv="steel"),
        front_panel(A, "front_band", 1, 5, 3.4, 11, 4.4, "acc0", depth=0.1),
        top_box(A, "lamp", 15, 12.0, 3.0, 13.5, 4.2, 16.2, uv="lamp"),
        # 2026-11-23 气体口（氧气，右面）：黄铜法兰 + 钢制 2×2 管嘴。
        # 与 StationKind.STRIP.gasSide() = RIGHT 同一侧；FE 在左面，不冲突。
        box(A, "gas_in_flange", (15.01, 5, 6), (15.41, 9, 10), uv="brass"),
        box(A, "gas_in_pipe", (15.42, 6, 7), (16.0, 8, 9), uv="steel"),
    ]
    return E + station_port(A, "strip_station", "fe", 1, y_center=8, lat_center=8)


def inspect_station(A):
    """检测站（FE，14x14，高 14）：扫描头 + LED 阵列 + 青。"""
    E = [
        box(A, "body", (2, 9, 2), (14, 14, 14), uv="body",
            faces={"down": "acc0"}),
        box(A, "leg_w", (2, 5, 2), (5, 9, 5), uv="steel_d"),
        box(A, "leg_e", (11, 5, 11), (14, 9, 14), uv="steel_d"),
        box(A, "head_bracket", (6, 6, 6), (10, 9, 10), uv="steel_d"),
        front_panel(A, "control_panel", 2, 4, 11.5, 12, 13.2, "acc0"),
        box(A, "led_g1", (4, 10, 1.79), (5, 11, 1.99), uv="led_g"),
        box(A, "led_r1", (6, 10, 1.79), (7, 11, 1.99), uv="led_r"),
        box(A, "led_g2", (8, 10, 1.79), (9, 11, 1.99), uv="led_g"),
        front_panel(A, "front_band", 2, 10, 3.2, 12, 4.2, "acc1", depth=0.1),
        top_box(A, "lamp", 14, 12.0, 2.8, 13.4, 4.0, 15.2, uv="lamp"),
    ]
    return E + station_port(A, "inspect_station", "fe", 14, y_center=11.5, lat_center=8)


def mask_writer(A):
    """电子束直写（FE，14x16，高 16）：镜筒 + 朝下束窗 + 芯片抽屉 + 金/蓝。"""
    E = [
        box(A, "lens_n", (4, 3, 4), (12, 4, 5), uv="steel_d",
            faces={"down": "acc0"}),
        box(A, "lens_s", (4, 3, 11), (12, 4, 12), uv="steel_d"),
        box(A, "lens_w", (4, 3, 5), (5, 4, 11), uv="steel_d"),
        box(A, "lens_e", (11, 3, 5), (12, 4, 11), uv="steel_d"),
        box(A, "column", (4, 4.01, 4), (12, 15, 12), uv="body"),
        box(A, "top_flange", (3.5, 15.01, 3.5), (12.5, 16.0, 12.5),
            uv="steel"),
        front_panel(A, "viewport", 4, 6, 8, 10, 12, "acc0"),
        box(A, "drawer", (3.0, 8, 6), (3.99, 11, 9), uv="rubber"),
        box(A, "handle", (2.8, 9, 7), (3.0, 10, 8), uv="gold"),
        front_panel(A, "front_band", 4, 5, 4.5, 11, 5.5, "acc1", depth=0.1),
        top_box(A, "lamp", 16, 10.0, 4.2, 11.4, 5.4, 16.9, uv="lamp"),
    ]
    return E + station_port(A, "mask_writer", "fe", 12, y_center=10, lat_center=8)


def sputter_station(A):
    """溅射站（FE，14x16，高 16）：真空腔 + 靶材 + 视窗 + 紫。"""
    E = [
        box(A, "base", (1, 3, 1), (15, 7, 15), uv="body",
            faces={"down": "acc0"}),
        box(A, "stage", (4, 7.01, 4), (12, 8, 12), uv="silicon",
            faces={"up": "silicon"}),
        box(A, "chamber", (1, 8.01, 2), (15, 15, 14), uv="body_l",
            faces={"down": "acc2"}),
        side_box(A, "target_plate", 15, 9, 6, 13, 10, 15.3, uv="chrome"),
        front_panel(A, "viewport", 2, 5, 10, 11, 13, "acc1"),
        box(A, "pipe", (7, 15.01, 7), (9, 16.0, 9), uv="steel"),
        front_panel(A, "front_band", 1, 5, 3.4, 11, 4.4, "acc0", depth=0.1),
        top_box(A, "lamp", 15, 12.0, 3.0, 13.4, 4.2, 16.2, uv="lamp"),
    ]
    return E + station_port(A, "sputter_station", "fe", 1, y_center=11, lat_center=8)


def pellicle_station(A):
    """贴膜站（应力，14x12，高 12）：滚轮 + 膜卷 + 黄铜。"""
    E = [
        box(A, "top_body", (2, 6, 2), (14, 8, 14), uv="body",
            faces={"down": "acc0"}),
        box(A, "side_w", (2, 3, 2), (4, 6, 14), uv="steel_d"),
        box(A, "side_e", (12, 3, 2), (14, 6, 14), uv="steel_d"),
        box(A, "back_plate", (4, 3, 2), (12, 6, 4), uv="body_l"),
        box(A, "supply_roll", (10, 8.01, 4), (14, 10, 8), uv="brass"),
        front_panel(A, "front_band", 2, 5, 6.2, 11, 7.4, "acc0", depth=0.1),
        top_box(A, "lamp", 10, 3.0, 10.0, 4.2, 11.2, 11.2, uv="lamp"),
    ]
    return E + station_port(A, "pellicle_station", "kinetic", 14)


def die_attacher(A):
    """贴片机（应力，16x12，高 12）：取放臂 + 料盘 + 橙。"""
    E = [
        box(A, "body", (2, 7, 2), (14, 12, 14), uv="body",
            faces={"down": "acc0"}),
        box(A, "rail_n", (1, 5.01, 2), (15, 7, 4), uv="steel_d"),
        box(A, "rail_s", (1, 5.01, 12), (15, 7, 14), uv="steel_d"),
        box(A, "tray", (10, 3, 10), (15, 4.99, 14), uv="rubber",
            faces={"up": "gold"}),
        box(A, "pick_bracket", (5, 7.01, 5), (9, 9, 9), uv="steel_d"),
        front_panel(A, "control_panel", 2, 4, 8, 12, 11, "acc0"),
        front_panel(A, "front_band", 2, 5, 5.2, 11, 6.2, "acc1", depth=0.1),
        top_box(A, "lamp", 12, 3.0, 3.0, 4.2, 4.2, 13.2, uv="lamp"),
    ]
    return E + station_port(A, "die_attacher", "kinetic", 2)


def wire_bonder(A):
    """键合机（FE，14x14，高 16）：劈刀 + 线轴 + 黄铜。"""
    E = [
        box(A, "body", (2, 8, 2), (14, 14, 14), uv="body",
            faces={"down": "acc0"}),
        box(A, "column", (2, 4, 2), (5, 8, 5), uv="steel_d"),
        box(A, "head_bracket", (6, 6, 6), (10, 8, 10), uv="steel_d"),
        box(A, "spool", (10, 14.01, 3), (14, 16.0, 7), uv="brass"),
        front_panel(A, "viewport", 2, 6, 10, 10, 13, "acc1"),
        front_panel(A, "front_band", 2, 5, 8.5, 11, 9.5, "acc0", depth=0.1),
        top_box(A, "lamp", 16, 3.0, 3.0, 4.2, 4.2, 16.9, uv="lamp"),
    ]
    return E + station_port(A, "wire_bonder", "fe", 14, y_center=11, lat_center=8)


def package_station(A):
    """塑封机（应力，16x12，高 12）：压头 + 模具 + 橙。"""
    E = [
        box(A, "column_w", (1, 3, 1), (3, 11, 5), uv="steel_d"),
        box(A, "column_e", (13, 3, 1), (15, 11, 5), uv="steel_d"),
        box(A, "beam", (1, 11.01, 1), (15, 12, 5), uv="body"),
        box(A, "mold_n", (4, 3, 4), (12, 5, 6), uv="steel_d",
            faces={"down": "acc0"}),
        box(A, "mold_s", (4, 3, 10), (12, 5, 12), uv="steel_d"),
        box(A, "mold_w", (4, 3, 6), (6, 5, 10), uv="steel_d"),
        box(A, "mold_e", (10, 3, 6), (12, 5, 10), uv="steel_d"),
        front_panel(A, "control_panel", 1, 4, 11.2, 12, 11.9, "acc0"),
        front_panel(A, "front_band", 4, 5, 3.3, 11, 4.3, "acc1", depth=0.1),
        top_box(A, "lamp", 12, 12.0, 1.8, 13.4, 3.0, 13.2, uv="lamp"),
    ]
    return E + station_port(A, "package_station", "kinetic", 15)


def tester(A):
    """测试机（FE，14x14，高 14）：探针卡 + 指示灯 + 蓝。"""
    E = [
        box(A, "body", (2, 8, 2), (14, 14, 14), uv="body",
            faces={"down": "acc0"}),
        box(A, "leg_w", (2, 4, 2), (5, 8, 5), uv="steel_d"),
        box(A, "leg_e", (11, 4, 11), (14, 8, 14), uv="steel_d"),
        box(A, "socket", (4, 3, 4), (12, 4, 12), uv="pcb",
            faces={"up": "pcb"}),
        box(A, "led_g1", (4, 9, 1.79), (5, 10, 1.99), uv="led_g"),
        box(A, "led_r1", (6, 9, 1.79), (7, 10, 1.99), uv="led_r"),
        box(A, "led_g2", (8, 9, 1.79), (9, 10, 1.99), uv="led_g"),
        front_panel(A, "control_panel", 2, 10, 9, 12, 10, "acc0"),
        front_panel(A, "front_band", 2, 5, 10.5, 11, 11.5, "acc1", depth=0.1),
        top_box(A, "lamp", 14, 12.0, 2.8, 13.4, 4.0, 15.2, uv="lamp"),
    ]
    return E + station_port(A, "tester", "fe", 14, y_center=11.5, lat_center=7.5)


# ══════════════════════════════════════════════════════════════════════
# 17 站运动件（BER / 预览用）
# ══════════════════════════════════════════════════════════════════════

def arc_furnace_motion(A):
    return [
        box(A, "arc_glow", (5.1, 3.0, 5.1), (10.9, 3.9, 10.9), uv="acc0",
            faces={"down": "acc0"}),
        box(A, "arc_spark", (7.4, 3.92, 7.4), (8.6, 4.4, 8.6), uv="plasma"),
    ]


def wafer_saw_motion(A):
    return [
        box(A, "saw_blade", (7.4, 4.3, 3.2), (8.6, 6.9, 7.2), uv="steel",
            faces={"east": "acc0", "west": "acc0"}),
    ] + flywheel(A, 1)


def polisher_motion(A):
    return [
        box(A, "platen", (4.3, 3.2, 4.3), (11.7, 4.6, 11.7), uv="steel",
            faces={"up": "acc0", "down": "acc0"}),
    ] + flywheel(A, 1)


def clean_station_motion(A):
    return [
        box(A, "agitation", (4.2, 3.7, 4.2), (11.8, 4.2, 11.8), uv="water",
            faces={"up": "water"}),
    ] + flywheel(A, 1)


def furnace_station_motion(A):
    return [
        box(A, "furnace_glow", (4.6, 5.2, 1.68), (11.4, 11.8, 1.77),
            uv="feature"),
    ]


def spin_coater_motion(A):
    return [
        box(A, "chuck", (6.0, 3.1, 6.0), (10.0, 4.2, 10.0), uv="steel",
            faces={"down": "flywheel"}),
        box(A, "resist_drop", (7.4, 4.3, 7.4), (8.6, 5.3, 8.6), uv="accent"),
    ] + flywheel(A, 1)


def develop_station_motion(A):
    return [
        box(A, "chuck", (6.0, 3.1, 6.0), (10.0, 4.2, 10.0), uv="steel",
            faces={"down": "flywheel"}),
    ] + flywheel(A, 1)


def etch_station_motion(A):
    return [
        box(A, "plasma_glow", (5.1, 3.0, 5.1), (10.9, 3.9, 10.9), uv="plasma",
            faces={"down": "plasma"}),
    ]


def strip_station_motion(A):
    return [
        box(A, "plasma_glow", (4.1, 3.0, 4.1), (11.9, 3.9, 11.9), uv="plasma",
            faces={"down": "plasma"}),
    ]


def inspect_station_motion(A):
    return [
        box(A, "scan_beam", (6.0, 3.0, 6.0), (10.0, 6.0, 10.0), uv="acc0"),
        box(A, "scan_lens", (5.2, 6.1, 5.2), (10.8, 6.6, 10.8), uv="steel",
            faces={"down": "acc0"}),
    ]


def mask_writer_motion(A):
    return [
        box(A, "beam_column", (7.4, 3.0, 7.4), (8.6, 3.08, 8.6),
            uv="chrome"),
        box(A, "beam_window", (6.0, 3.1, 6.0), (10.0, 3.9, 10.0),
            uv="acc0"),
    ]


def sputter_station_motion(A):
    return [
        box(A, "plasma_glow", (5.0, 7.5, 5.0), (11.0, 7.9, 11.0),
            uv="plasma", faces={"up": "acc0"}),
    ]


def pellicle_station_motion(A):
    return [
        box(A, "roller", (4.1, 4.0, 6.1), (11.9, 5.98, 9.9), uv="brass",
            faces={"east": "acc0", "west": "acc0"}),
    ] + flywheel(A, 2)


def die_attacher_motion(A):
    return [
        box(A, "pick_head", (5.5, 3.2, 6.0), (8.5, 7.0, 10.0), uv="steel",
            faces={"down": "acc0"}),
        box(A, "nozzle", (6.4, 3.0, 7.4), (7.6, 3.15, 8.6), uv="brass"),
    ] + flywheel(A, 1)


def wire_bonder_motion(A):
    return [
        box(A, "capillary", (7.2, 3.2, 7.2), (8.8, 6.0, 8.8), uv="brass"),
        box(A, "wire_tip", (7.7, 3.0, 7.7), (8.3, 3.15, 8.3), uv="gold"),
    ]


def package_station_motion(A):
    return [
        box(A, "press_head", (6.1, 4.6, 6.1), (9.9, 10.0, 9.9), uv="rubber",
            faces={"north": "acc0"}),
        box(A, "press_pad", (6.5, 3.9, 6.5), (9.5, 4.55, 9.5), uv="gold",
            faces={"down": "gold"}),
    ] + flywheel(A, 1)


def tester_motion(A):
    return [
        box(A, "probe_card", (5.0, 4.6, 5.0), (11.0, 6.0, 11.0), uv="steel",
            faces={"down": "acc0"}),
        box(A, "probes", (5.5, 4.1, 5.5), (10.5, 4.55, 10.5), uv="gold",
            faces={"down": "gold"}),
    ]


# ══════════════════════════════════════════════════════════════════════
# 站表 + 枢轴
# ══════════════════════════════════════════════════════════════════════

# (blockId, family, 静态机体, 运动件, 枢轴)
STATIONS = (
    ("arc_furnace", "upstream", arc_furnace, arc_furnace_motion,
     {"pivot": [8, 3.45, 8], "axis": "y", "motion": "pulse"}),
    ("wafer_saw", "upstream", wafer_saw, wafer_saw_motion,
     {"pivot": [8, 5.8, 5.2], "axis": "x", "motion": "rotate"}),
    ("polisher", "upstream", polisher, polisher_motion,
     {"pivot": [8, 3.9, 8], "axis": "y", "motion": "rotate"}),
    ("clean_station", "upstream", clean_station, clean_station_motion,
     {"pivot": [8, 3.95, 8], "axis": "y", "motion": "rotate"}),
    ("furnace_station", "upstream", furnace_station, furnace_station_motion,
     {"pivot": [8, 8.5, 1.72], "axis": "y", "motion": "pulse"}),

    ("spin_coater", "frontend", spin_coater, spin_coater_motion,
     {"pivot": [8, 3.65, 8], "axis": "y", "motion": "rotate"}),
    ("develop_station", "frontend", develop_station, develop_station_motion,
     {"pivot": [8, 3.65, 8], "axis": "y", "motion": "rotate"}),
    ("etch_station", "frontend", etch_station, etch_station_motion,
     {"pivot": [8, 3.45, 8], "axis": "y", "motion": "pulse"}),
    ("strip_station", "frontend", strip_station, strip_station_motion,
     {"pivot": [8, 3.45, 8], "axis": "y", "motion": "pulse"}),
    ("inspect_station", "frontend", inspect_station, inspect_station_motion,
     {"pivot": [8, 6.3, 8], "axis": "x", "motion": "scan"}),
    ("mask_writer", "frontend", mask_writer, mask_writer_motion,
     {"pivot": [8, 3.5, 8], "axis": "y", "motion": "pulse"}),

    ("sputter_station", "mask", sputter_station, sputter_station_motion,
     {"pivot": [8, 7.7, 8], "axis": "y", "motion": "pulse"}),
    ("pellicle_station", "mask", pellicle_station, pellicle_station_motion,
     {"pivot": [8, 5.0, 8], "axis": "x", "motion": "roll"}),

    ("die_attacher", "backend", die_attacher, die_attacher_motion,
     {"pivot": [7, 5.0, 8], "axis": "y", "motion": "pick"}),
    ("wire_bonder", "backend", wire_bonder, wire_bonder_motion,
     {"pivot": [8, 4.6, 8], "axis": "y", "motion": "probe"}),
    ("package_station", "backend", package_station, package_station_motion,
     {"pivot": [8, 7.3, 8], "axis": "y", "motion": "press"}),
    ("tester", "backend", tester, tester_motion,
     {"pivot": [8, 5.3, 8], "axis": "y", "motion": "probe"}),
)


# ══════════════════════════════════════════════════════════════════════
# 写文件 / 校验
# ══════════════════════════════════════════════════════════════════════

def build_model(elements, atlas_name):
    return {
        "credit": "Made with Blockbench",
        "parent": "block/block",
        "textures": {
            "0": "unit_operations:block/" + atlas_name,
            "particle": "unit_operations:block/" + atlas_name,
        },
        "elements": elements,
        "groups": [{"name": "body", "origin": [8, 8, 8], "color": 0,
                    "children": []}] + list(range(len(elements))),
    }


def build_blockstate(block_id):
    variants = {}
    for facing, y in (("north", 0), ("east", 90),
                      ("south", 180), ("west", 270)):
        entry = {"model": "unit_operations:block/" + block_id}
        if y:
            entry["y"] = y
        variants["facing=" + facing] = entry
    return {"variants": variants}


def build_loot_table(block_id):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{
                "type": "minecraft:item",
                "name": "unit_operations:" + block_id,
            }],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def write_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(obj, fp, indent=2, ensure_ascii=False)
        fp.write("\n")
    return path


def rel_of(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def validate_model(name, model, atlas_name, expect_west_port):
    """形状 / UV / 贴图 / groups / 底部留空 / 左侧端口。

    2026-11-22：17 站的动力口按 ``PORT_SIDE`` 逐站换面（LEFT / RIGHT / BACK）：
    应力站是 ``port_boss`` 齿轮箱壳体、FE 站是 ``fe_port_plate`` 端子板。
    两者都不一定在 x≈0（只有 LEFT 才在），所以主流程对静态模型传
    ``expect_west_port=False``。
    """
    errs = []
    els = model["elements"]
    if not els:
        errs.append("%s：没有 element" % name)
    names = set()
    for e in els:
        ename = e.get("name", "")
        if ename in names:
            errs.append("%s：element 重名 %s" % (name, ename))
        names.add(ename)
        fs = e.get("faces") or {}
        if not 1 <= len(fs) <= 6:
            errs.append("%s：%s 面数 %d" % (name, ename, len(fs)))
        for k, f in fs.items():
            if max(f["uv"]) > 16:
                errs.append("%s：%s.%s uv 越界 %s" % (name, ename, k, f["uv"]))
        if any(a > b for a, b in zip(e["from"], e["to"])):
            errs.append("%s：%s from > to" % (name, ename))
        # 底部 0..3 留给传送带工作口；左侧动力口的齿轮/轴是挂在西面 x≈0..2
        # 的传动件、不在工作口正下方，2026-11-22 起允许齿伸到 y=1。
        if e["from"][1] < 3 - 1e-6 and not ename.startswith("flywheel"):
            errs.append("%s：%s from.y=%.3f < 3（底部工作口被堵）"
                        % (name, ename, e["from"][1]))
        if e["to"][0] > 16 + 1e-6 or e["to"][1] > 20 or e["to"][2] > 16 + 1e-6:
            errs.append("%s：%s 超出 0..16 太多 %s" % (name, ename, e["to"]))
    if model["textures"].get("0") != "unit_operations:block/" + atlas_name:
        errs.append("%s：textures.#0 不是 %s" % (name, atlas_name))
    if any(isinstance(x, int) and not (0 <= x < len(els))
           for x in model["groups"]):
        errs.append("%s：groups 索引越界" % name)
    if expect_west_port:
        if not any(e["from"][0] <= 0.05 for e in els):
            errs.append("%s：左侧端口没有落到 x≈0" % name)
    return errs


def load_manifest(path):
    try:
        with open(path, encoding="utf-8") as fp:
            return set(json.load(fp).get("files", []))
    except (OSError, ValueError):
        return set()


def write_manifest(path, produced):
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump({"generator": "gen_station_models_v2.py",
                   "files": sorted(produced)},
                  fp, indent=2, ensure_ascii=False)
        fp.write("\n")


def prune_manifest(old, produced):
    roots = ("src/main/resources/assets/unit_operations/",
             "src/main/resources/data/unit_operations/loot_table/blocks/",
             "工具/station_motion_pivots.json")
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
    # --tex-only：只重画 4 张族图集，不动模型 / blockstate / 物品 / 掉落表。
    # 贴图清洗波次用；模型侧的真值仍由完整模式维护。
    tex_only = "--tex-only" in sys.argv[1:]
    for d in (TEX_DIR, MODEL_BLOCK, MODEL_ITEM, BLOCKSTATES, LOOT_DIR):
        os.makedirs(d, exist_ok=True)
    produced = set()
    errs = []

    # 0) 旧 4 站分件运动模型清理（被 <blockId>_motion 统一取代）
    for legacy in LEGACY_MOTION:
        p = os.path.join(MODEL_BLOCK, legacy + ".json")
        if os.path.isfile(p):
            os.remove(p)
            print("  清理旧分件运动模型：%s" % rel_of(p))

    # 1) 四张族图集
    print("族图集（128x128，每 tile <= 6 色）：")
    atlases = {}
    for family, tex_name in FAMILY_ATLAS.items():
        atlas, uv = build_family_atlas(family)
        out = os.path.join(TEX_DIR, tex_name + ".png")
        atlas.save(out)
        produced.add(rel_of(out))
        atlases[family] = uv
        worst = max(len(tile_colors(tile)) for tile in
                    [atlas.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16))
                     for c in range(8) for r in range(8)])
        print("  %-28s 用色峰值=%d" % (tex_name + ".png", worst))
        if worst > 6:
            errs.append("%s：有 tile 用色 > 6" % tex_name)

    if tex_only:
        if errs:
            for e in errs:
                print("  ★" + e)
            raise SystemExit("生成器自检失败：%d 条" % len(errs))
        print("\nOK（--tex-only）：4 张族图集；模型/blockstate/物品/掉落表未动")
        return

    # 2) 17 站静态 / 运动 / blockstate / 物品 / 掉落表
    print("\n17 站模型：")
    for block_id, family, static_fn, motion_fn, pivot in STATIONS:
        A = atlases[family]
        atlas_name = FAMILY_ATLAS[family]
        static = build_model(static_fn(A), atlas_name)
        motion = build_model(motion_fn(A), atlas_name)
        errs += validate_model(block_id, static, atlas_name, False)
        errs += validate_model(block_id + "_motion", motion, atlas_name, False)

        p_model = write_json(os.path.join(MODEL_BLOCK, block_id + ".json"),
                             static)
        p_motion = write_json(
            os.path.join(MODEL_BLOCK, block_id + "_motion.json"), motion)
        p_bs = write_json(os.path.join(BLOCKSTATES, block_id + ".json"),
                          build_blockstate(block_id))
        p_item = write_json(os.path.join(MODEL_ITEM, block_id + ".json"),
                            {"parent": "unit_operations:block/" + block_id})
        p_loot = write_json(os.path.join(LOOT_DIR, block_id + ".json"),
                            build_loot_table(block_id))
        for p in (p_model, p_motion, p_bs, p_item, p_loot):
            produced.add(rel_of(p))
        print("  %-16s 静态 %2d / 运动 %2d element  (%s)"
              % (block_id, len(static["elements"]),
                 len(motion["elements"]), family))

    # 3) 枢轴表
    pivots = {bid: piv for bid, _f, _s, _m, piv in STATIONS}
    p_piv = write_json(PIVOTS, pivots)
    produced.add(rel_of(p_piv))
    print("\n枢轴表 -> %s（%d 站）" % (rel_of(p_piv), len(pivots)))

    # 4) 生成器内自检：形状 + 穿模/共面（复用工程判据）
    try:
        sys.path.insert(0, HERE)
        import check_model_solid as solid
    except Exception as exc:                                   # noqa: BLE001
        errs.append("无法 import check_model_solid：%s" % exc)
        solid = None
    if solid is not None:
        for block_id, _f, static_fn, motion_fn, _p in STATIONS:
            A = atlases[_f]
            for suffix, fn in (("", static_fn), ("_motion", motion_fn)):
                bad, _notes = solid.analyze(fn(A))
                for b in bad:
                    errs.append("%s%s：%s" % (block_id, suffix, b))

    if errs:
        for e in errs:
            print("  ★" + e)
        raise SystemExit("生成器自检失败：%d 条" % len(errs))

    # 5) 幂等清单
    removed = prune_manifest(load_manifest(MANIFEST), produced)
    write_manifest(MANIFEST, produced)
    if removed:
        print("\n清理上次残留 %d 个：%s"
              % (len(removed), ", ".join(removed)))
    print("  清单 -> %s（%d 个文件）" % (rel_of(MANIFEST), len(produced)))

    print("\nOK：4 张族图集 / 17 站（模型/运动/blockstate/物品/掉落表）"
          " / 1 张枢轴表")


if __name__ == "__main__":
    main()
