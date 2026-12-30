#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用单方块工位（显影 / 刻蚀 / 封装 / 电子束直写）美术生成器
==============================================================

四个工位都是**架在 Create 传送带 / 置物台上方的单方块**：
底面（y≈2..4）是工作口，朝下对着带上的物品；机体在上方。

  develop_station  甩胶头 + 敞口甩胶碗：矮机壳 + 环形碗 + 喷头
                   + 侧面静态皮带套（应力）；卡盘/飞轮由 BER 画
  etch_station     倒扣腔体罩：方形腔体 + 底部朝下开口 + 电极板 + 顶部进气管（FE）
                   等离子辉光由 BER 画
  package_station  开放式龙门：两立柱 + 顶梁 + 2px 连杆 + 正面静态面板（应力）
                   压头/金压面/飞轮由 BER 画
  mask_writer      倒挂镜筒：竖直镜筒 + 顶部法兰 + 底部镜筒环
                   + 侧面芯片抽屉（FE）；束窗/光柱由 BER 画

🔴 运动件（卡盘、飞轮、压头、等离子、束窗）拆到 6 个独立模型里，由 BER 按加工
状态画动画；静态方块模型只保留机体与皮带/连杆/碗/腔体/镜筒等。
应力站的 4x4 传动轴也由 BER 的 `models/block/station_shaft.json` 绘制。

生成：

  1 张 64x64 图集    textures/block/process_station_parts.png（4x4 个 16x16 tile）
  4 个方块模型       models/block/{develop,etch,package}_station.json + mask_writer.json
  4 个 blockstate    blockstates/{develop,etch,package}_station.json + mask_writer.json
  4 个物品模型       models/item/{develop,etch,package}_station.json + mask_writer.json
  6 个运动模型       models/block/develop_{chuck,flywheel}.json、
                     package_{head,flywheel}.json、etch_plasma.json、mask_beam.json
                     （BER 渲染，不配 blockstate / 物品模型）
  1 个 BER 轴模型    models/block/station_shaft.json（Create 同款，会转的传动轴）

图集 tile 布局（像素区域 / 模型 0..16 空间 UV）：

  (0,0)-(16,16)    [0,0,4,4]      机身：平涂暖炭 + 暗边 / 亮上边
  (16,0)-(32,16)   [4,0,8,4]      显影面板：冷青平涂 + 一条横高光
  (32,0)-(48,16)   [8,0,12,4]     刻蚀面板：氯黄绿平涂 + 一条竖高光
  (48,0)-(64,16)   [12,0,16,4]    封装面板：金平涂 + 一条横高光
  (0,16)-(16,32)   [0,4,4,8]      轴：深金属平涂 + 一条轴键竖线
  (16,16)-(32,32)  [4,4,8,8]      运行灯：暖橙平涂 + 中心 4x4 亮块
  (32,16)-(48,32)  [8,4,12,8]     液面：冷青平涂 + 两道横线 + 一条高光
  (48,16)-(64,32)  [12,4,16,8]    等离子：氯黄绿平涂 + 两道竖线
  (0,32)-(16,48)   [0,8,4,12]     铜：铜橙平涂 + 一条横高光
  (16,32)-(32,48)  [4,8,8,12]     金：平涂 + 一条斜高光
  (32,32)-(48,48)  [8,8,12,12]    深色橡胶：平涂 + 亮边
  (48,32)-(64,48)  [12,8,16,12]   亮钢：平涂 + 一条斜高光
  (0,48)-(16,64)   [0,12,4,16]    皮带：深橡胶平涂 + 2px 亮线
  (16,48)-(32,64)  [4,12,8,16]    飞轮：钢平涂 + 十字辐条 + 铜毂
  (32,48)-(48,64)  [8,12,12,16]   电子束面板：冷紫蓝平涂 + 2px 竖束
  (48,48)-(64,64)  [12,12,16,16]  FE 端子：深色底板 + 铜环 + 红点

口径：平涂 + 一条结构线（高光或暗边）；每个 tile 用色 2–4；
不抖动、不撒点、不铆钉、不画渐变；描边走同色系暗档、不走纯黑。

🔴 本脚本只写上述美术资源；Java / 配方 / lang 不在此脚本射程内。
🔴 从 工具/ 目录运行：  cd 工具 && python gen_process_stations.py

🔴 2026-11-21 F9 起：本脚本原先负责的 17 个站（4 旧站 + 13 个新站；不含
   zone_refiner / crystal_puller）已由 `工具/gen_station_models_v2.py` 重画。
   **重跑本脚本会覆盖 F9 新美术、并复活已删除的旧分件运动模型**
   （develop_chuck / develop_flywheel / package_head / package_flywheel /
   etch_plasma / mask_beam）。除回滚外不要再运行本脚本的工位段。

🔴 2026-11-22：两台竖炉（zone_refiner / crystal_puller）只归本脚本维护。
   维护它们时用定向模式，避免误写 17 站：
       cd 工具 && python gen_process_stations.py --only zone_refiner crystal_puller
   --only 不重写图集、不碰清单、不清理其它文件。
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

# ── 色板 ────────────────────────────────────────────────────────────────
# 机身
BODY_FLAT = (46, 43, 39)      # #2E2B27 平涂
BODY_EDGE = (35, 33, 30)      # #23211E 暗边
BODY_TOP = (58, 54, 49)       # #3A3631 亮上边

# 显影（冷青）
DEV_DEEP = (42, 86, 80)       # #2A5650
DEV_D = (62, 124, 114)        # #3E7C72
DEV = (95, 175, 160)          # #5FAFA0
DEV_HI = (184, 224, 216)      # #B8E0D8

# 刻蚀 / 等离子（氯黄绿）
ETCH_DEEP = (74, 94, 40)      # #4A5E28
ETCH_D = (111, 138, 56)       # #6F8A38
ETCH = (168, 200, 90)         # #A8C85A
ETCH_HI = (230, 255, 176)     # #E6FFB0

# 金
GOLD_D = (150, 112, 44)       # #96702C
GOLD = (212, 168, 74)         # #D4A84A
GOLD_HI = (240, 208, 130)     # #F0D082

# 轴
SH = (42, 39, 36)             # #2A2724
SH_D = (27, 25, 23)           # #1B1917
SH_KEY = (109, 102, 92)       # #6D665C

# 运行灯
LAMP_EDGE = (138, 62, 26)     # #8A3E1A
LAMP = (196, 96, 42)          # #C4602A
LAMP_HI = (240, 180, 106)     # #F0B46A

# 铜
COPPER = (184, 115, 51)       # #B87333
COPPER_HI = (224, 160, 96)    # #E0A060
COPPER_D = (122, 74, 30)      # #7A4A1E

# 橡胶
RUBBER = (31, 28, 25)         # #1F1C19
RUBBER_L = (52, 48, 42)       # #34302A

# 亮钢
STEEL = (154, 160, 164)       # #9AA0A4
STEEL_HI = (200, 204, 206)    # #C8CCCE
STEEL_D = (90, 96, 100)       # #5A6064

# 电子束（冷紫蓝）
EBEAM_D = (74, 88, 168)       # #4A58A8
EBEAM = (124, 140, 255)       # #7C8CFF
EBEAM_HI = (200, 208, 255)    # #C8D0FF

# FE 端子
FE_EDGE = (27, 25, 23)        # #1B1917
FE_BASE = (38, 35, 31)        # #26231F
FE_DOT = (196, 96, 42)        # #C4602A
FE_RING = (184, 115, 51)      # #B87333

# ── UV（tile 起点 = 列*4 / 行*4；每个 tile 占 4x4 UV） ─────────────────
BODY_UV = [0, 0, 4, 4]
DEV_PANEL_UV = [4, 0, 8, 4]
ETCH_PANEL_UV = [8, 0, 12, 4]
PKG_PANEL_UV = [12, 0, 16, 4]
SHAFT_UV = [0, 4, 4, 8]
LAMP_UV = [4, 4, 8, 8]
LIQUID_UV = [8, 4, 12, 8]
PLASMA_UV = [12, 4, 16, 8]
COPPER_UV = [0, 8, 4, 12]
GOLD_UV = [4, 8, 8, 12]
RUBBER_UV = [8, 8, 12, 12]
STEEL_UV = [12, 8, 16, 12]
BELT_UV = [0, 12, 4, 16]
FLYWHEEL_UV = [4, 12, 8, 16]
EBEAM_PANEL_UV = [8, 12, 12, 16]
FE_PORT_UV = [12, 12, 16, 16]

STATIONS = (
    ("develop_station", DEV_PANEL_UV),
    ("etch_station", ETCH_PANEL_UV),
    ("package_station", PKG_PANEL_UV),
    ("mask_writer", EBEAM_PANEL_UV),
)

FACE_ORDER = ("north", "east", "south", "west", "up", "down")


def _tile(fill):
    return Image.new("RGBA", (16, 16), fill + (255,))


def _put(im, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        im.putpixel((x, y), c + (255,))


def _border(im, c):
    for i in range(16):
        for (x, y) in ((i, 0), (i, 15), (0, i), (15, i)):
            _put(im, x, y, c)


# ══════════════════════════════════════════════════════════════════════
# 图集 tile（平涂 + 一条结构线）
# ══════════════════════════════════════════════════════════════════════

def make_body():
    """机身：#2E2B27 平涂 + 四边 1px #23211E 暗边。

    2026-11-22 清洗：去掉旧的上边 1px #3A3631 亮边（与族图集同一口径）。
    """
    im = _tile(BODY_FLAT)
    _border(im, BODY_EDGE)
    return im


def make_dev_panel():
    """显影面板：#5FAFA0 平涂 + 1px #3E7C72 框 + 内部 2px #B8E0D8 横高光。"""
    im = _tile(DEV)
    _border(im, DEV_D)
    for x in range(2, 14):
        for y in (7, 8):
            _put(im, x, y, DEV_HI)
    return im


def make_etch_panel():
    """刻蚀面板：#A8C85A 平涂 + 1px #6F8A38 框 + 内部 2px #E6FFB0 竖高光。"""
    im = _tile(ETCH)
    _border(im, ETCH_D)
    for y in range(2, 14):
        for x in (7, 8):
            _put(im, x, y, ETCH_HI)
    return im


def make_pkg_panel():
    """封装面板：#D4A84A 平涂 + 1px #96702C 框 + 内部 2px #F0D082 横高光。"""
    im = _tile(GOLD)
    _border(im, GOLD_D)
    for x in range(2, 14):
        for y in (6, 7):
            _put(im, x, y, GOLD_HI)
    return im


def make_shaft():
    """轴：#2A2724 平涂 + 1px #1B1917 边 + 一条 #6D665C 轴键竖线。"""
    im = _tile(SH)
    _border(im, SH_D)
    for y in range(16):
        _put(im, 4, y, SH_KEY)
    return im


def make_lamp():
    """运行灯：#C4602A 平涂 + 1px #8A3E1A 边 + 中心 4x4 #F0B46A 亮块。"""
    im = _tile(LAMP)
    _border(im, LAMP_EDGE)
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, LAMP_HI)
    return im


def make_liquid():
    """液面：#5FAFA0 平涂 + 两道 #3E7C72 横线（间隔 4px）+ 一条 #B8E0D8 横高光。"""
    im = _tile(DEV)
    for x in range(16):
        for y in (4, 8):
            _put(im, x, y, DEV_D)
        _put(im, x, 12, DEV_HI)
    return im


def make_plasma():
    """等离子：#A8C85A 平涂 + #6F8A38 边 + 两条 #E6FFB0 竖线（间隔 4px）。"""
    im = _tile(ETCH)
    _border(im, ETCH_D)
    for y in range(2, 14):
        _put(im, 5, y, ETCH_HI)
        _put(im, 9, y, ETCH_HI)
    return im


def make_copper():
    """铜：#B87333 平涂 + #7A4A1E 边 + 一条 2px #E0A060 横高光。"""
    im = _tile(COPPER)
    _border(im, COPPER_D)
    for x in range(1, 15):
        for y in (7, 8):
            _put(im, x, y, COPPER_HI)
    return im


def make_gold():
    """金：#D4A84A 平涂 + #96702C 边。

    2026-11-22 清洗：删掉 2px 斜高光（顶面会拉成白斜线，无信息含义）。
    """
    im = _tile(GOLD)
    _border(im, GOLD_D)
    return im


def make_rubber():
    """深色橡胶：#1F1C19 平涂 + 1px #34302A 亮边（无纹理）。"""
    im = _tile(RUBBER)
    _border(im, RUBBER_L)
    return im


def make_steel():
    """亮钢：#9AA0A4 平涂 + #5A6064 边。

    2026-11-22 清洗：删掉 2px 斜高光（与族图集 steel tile 同一口径）。
    """
    im = _tile(STEEL)
    _border(im, STEEL_D)
    return im


def make_belt():
    """皮带：#1F1C19 平涂 + 一条 2px #34302A 亮线。"""
    im = _tile(RUBBER)
    for x in range(16):
        for y in (7, 8):
            _put(im, x, y, RUBBER_L)
    return im


def make_flywheel():
    """飞轮：#9AA0A4 钢盘 + #5A6064 边/十字辐条 + 4x4 #B87333 铜毂。"""
    im = _tile(STEEL)
    _border(im, STEEL_D)
    for i in range(3, 13):
        _put(im, 7, i, STEEL_D)
        _put(im, 8, i, STEEL_D)
        _put(im, i, 7, STEEL_D)
        _put(im, i, 8, STEEL_D)
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, COPPER)
    return im


def make_ebeam_panel():
    """电子束面板：#7C8CFF 平涂 + #4A58A8 边 + 中间 2px #C8D0FF 竖束。"""
    im = _tile(EBEAM)
    _border(im, EBEAM_D)
    for y in range(2, 14):
        _put(im, 7, y, EBEAM_HI)
        _put(im, 8, y, EBEAM_HI)
    return im


def make_fe_port():
    """FE 端子：#26231F 底板 + 1px #1B1917 边 + #B87333 铜环 + 中心 2x2 红点。"""
    im = _tile(FE_BASE)
    _border(im, FE_EDGE)
    for i in range(3, 13):
        _put(im, i, 3, FE_RING)
        _put(im, i, 12, FE_RING)
        _put(im, 3, i, FE_RING)
        _put(im, 12, i, FE_RING)
    for y in (7, 8):
        for x in (7, 8):
            _put(im, x, y, FE_DOT)
    return im


def tile_colors(im):
    cols = set()
    for y in range(16):
        for x in range(16):
            r, g, b, a = im.getpixel((x, y))
            if a >= 128:
                cols.add((r, g, b))
    return cols


# ══════════════════════════════════════════════════════════════════════
# 模型
# ══════════════════════════════════════════════════════════════════════

def num(v):
    v = float(v)
    return int(v) if v == int(v) else round(v, 4)


def el(name, frm, to, faces=None, default_uv=BODY_UV, tint=None):
    """构造一个六面 element；faces 里点名的面用指定 UV，其余用 default_uv。

    tint 非 None 时给六个面写同一个 tintindex（两台竖炉的运动件靠它由
    ``StationShaftRenderer#furnaceTint`` 上色）。
    """
    faces = faces or {}
    out = {
        k: {"uv": list(faces.get(k, default_uv)), "texture": "#0"}
        for k in FACE_ORDER
    }
    if tint is not None:
        for f in out.values():
            f["tintindex"] = tint
    return {
        "name": name,
        "from": [num(v) for v in frm],
        "to": [num(v) for v in to],
        "faces": out,
    }


def fe_panel_elements(face_x, y0, z0, y1, z1, side=-1):
    """齐平 FE 端子面板 + 四周 0.5px 深色嵌槽边框。

    side=-1：贴在 -X 面（face_x 是机体侧面）；面板向外只凸 0.1，边框凸 0.05。
    🔴 to 用 face_x（贴面），不埋进机体 0.01 ⇒ 避免 solid 判「部分穿模」。
    """
    if side == -1:
        px0, px1 = face_x - 0.1, face_x
        bx0, bx1 = face_x - 0.05, face_x
    else:
        px0, px1 = face_x, face_x + 0.1
        bx0, bx1 = face_x, face_x + 0.05
    return [
        el("fe_panel", (px0, y0, z0), (px1, y1, z1),
           default_uv=FE_PORT_UV),
        el("fe_bezel_top", (bx0, y1, z0 - 0.5), (bx1, y1 + 1, z1 + 0.5),
           default_uv=SHAFT_UV),
        el("fe_bezel_bottom", (bx0, y0 - 1, z0 - 0.5), (bx1, y0, z1 + 0.5),
           default_uv=SHAFT_UV),
        el("fe_bezel_north", (bx0, y0, z0 - 0.5), (bx1, y1, z0),
           default_uv=SHAFT_UV),
        el("fe_bezel_south", (bx0, y0, z1), (bx1, y1, z1 + 0.5),
           default_uv=SHAFT_UV),
    ]


def develop_elements():
    """显影（应力）：矮机壳 + 敞口甩胶碗 + 旋转卡盘 + 喷头 + 侧飞轮/皮带。"""
    return [
        # 上方矮机壳（底 y5，坐在碗沿上）
        el("housing", (2, 5, 2), (14, 16, 14)),
        # 正面控制面板（保留自测第 48 组的 north UV）
        el("panel", (4, 8, 1.8), (12, 12, 2.0),
           {"north": DEV_PANEL_UV}),
        # 敞口甩胶碗：16x16 环形外壁（比机壳宽一圈，读作“碗”），底面敞开，内壁是液面
        # 碗/卡盘压到 y1..5，工作口贴近方块底面，够得到下方带上的物品
        el("bowl_n", (0, 1, 0), (16, 5, 4), {"south": LIQUID_UV}),
        el("bowl_s", (0, 1, 12), (16, 5, 16), {"north": LIQUID_UV}),
        el("bowl_w", (0, 1, 4), (4, 5, 12), {"east": LIQUID_UV}),
        el("bowl_e", (12, 1, 4), (16, 5, 12), {"west": LIQUID_UV}),
        # 机壳底伸到卡盘上方的喷头（y3..5）
        el("nozzle", (7, 3, 7), (9, 5, 9),
           {"down": COPPER_UV}, default_uv=STEEL_UV),
        # 🔴 卡盘 / 飞轮是运动件，由 BER 画 develop_chuck / develop_flywheel，这里不建
        # 2px 皮带：沿飞轮上沿 + 前后两侧绕行（静态皮带套，套住 BER 画的飞轮）
        el("belt_top", (0, 11, 5), (2, 12, 11), default_uv=BELT_UV),
        el("belt_n", (0, 5, 4), (2, 11, 5), default_uv=BELT_UV),
        el("belt_s", (0, 5, 11), (2, 11, 12), default_uv=BELT_UV),
    ]


def etch_elements():
    """刻蚀（FE）：倒扣腔体罩 + 底部朝下开口（等离子/电极）+ 顶部进气管。"""
    return [
        # 腔体（底面为等离子辉光的腔顶，y4）
        el("chamber", (1, 4, 1), (15, 16, 15),
           {"down": PLASMA_UV}),
        # 正面等离子观察窗（保留自测第 48 组的 north UV）
        el("viewport", (5, 9, 0.8), (11, 13, 1.0),
           {"north": ETCH_PANEL_UV}, default_uv=PLASMA_UV),
        # 向下伸出的腔体罩：环 y0..4，底面就是方块底面（工作口）
        el("hood_n", (3, 0, 3), (13, 4, 5), {"south": PLASMA_UV}),
        el("hood_s", (3, 0, 11), (13, 4, 13), {"north": PLASMA_UV}),
        el("hood_w", (3, 0, 5), (5, 4, 11), {"east": PLASMA_UV}),
        el("hood_e", (11, 0, 5), (13, 4, 11), {"west": PLASMA_UV}),
        # 腔体两侧电极板（从腔顶 y4 垂下，y1..4）
        el("electrode_w", (5, 1, 6), (6, 4, 10), default_uv=COPPER_UV),
        el("electrode_e", (10, 1, 6), (11, 4, 10), default_uv=COPPER_UV),
        # 顶部进/排气管 + 状态灯
        el("gas_pipe", (7, 16, 7), (9, 19, 9), default_uv=STEEL_UV),
        el("lamp", (10.5, 16, 6), (12, 17, 8), {"up": LAMP_UV}),
    ] + fe_panel_elements(1, 9, 7, 11, 9)


def package_elements():
    """封装（应力）：开放式门形框 + 悬吊压头 + 侧面 8x8 飞轮 + 2px 连杆。"""
    return [
        # 门形框：两立柱 + 顶梁（梁夹在两柱之间，避免共面/穿模）
        el("column_w", (1, 10, 6), (3, 16, 10)),
        el("column_e", (13, 10, 6), (15, 16, 10)),
        el("beam", (3, 14, 6), (13, 16, 10)),
        # 🔴 压头 + 金压面 / 飞轮是运动件，由 BER 画 package_head / package_flywheel
        # 静态正面面板（保留自测第 48 组的 [12,0,16,4]）压在顶梁前面
        el("panel", (4, 14, 5.8), (12, 15.8, 6.0),
           {"north": PKG_PANEL_UV}),
        # 2px 连杆：飞轮 → 压头（在立柱下方水平连过去；压头由 BER 画）
        el("linkage", (1, 8, 7), (6, 10, 9), default_uv=STEEL_UV),
    ]


def mask_writer_elements():
    """电子束直写（FE）：倒挂镜筒 + 顶部法兰 + 底部朝下束窗 + 侧面抽屉。"""
    return [
        # 竖直镜筒
        el("tube", (5, 5, 5), (11, 16, 11)),
        # 顶部法兰
        el("top_flange", (4.5, 16, 4.5), (11.5, 17.5, 11.5),
           default_uv=STEEL_UV),
        # 底部镜筒环（6x6 环 y2..5、中间 4x4 束窗）
        el("lens_n", (5, 2, 5), (11, 5, 6), default_uv=STEEL_UV),
        el("lens_s", (5, 2, 10), (11, 5, 11), default_uv=STEEL_UV),
        el("lens_w", (5, 2, 6), (6, 5, 10), default_uv=STEEL_UV),
        el("lens_e", (10, 2, 6), (11, 5, 10), default_uv=STEEL_UV),
        # 🔴 束窗 + 光柱是运动件，由 BER 画 mask_beam，这里不建
        # 正面观察窗（保留自测第 48 组的 north UV）
        el("viewport", (6.5, 9, 4.8), (9.5, 12, 5.0),
           {"north": EBEAM_PANEL_UV}, default_uv=EBEAM_PANEL_UV),
    ] + fe_panel_elements(5, 9, 7, 11, 9) + [
        # 另一侧芯片抽屉 + 金拉手
        el("drawer", (11, 9, 7), (12.5, 12, 9), default_uv=RUBBER_UV),
        el("handle", (12.5, 10, 7.5), (12.7, 11, 8.5),
           default_uv=GOLD_UV),
    ]


def motion_models():
    """6 个运动部件（BER 渲染，不配 blockstate / 物品模型）。

    几何从静态四站里搬出；与静态件相接的面统一内缩 0.05，
    避免「静态面 × BER 面」严格共面导致实机闪烁。
    """
    return {
        # 显影卡盘：绕 Y 自转，枢轴 (8, 2, 8)
        "develop_chuck": [
            el("chuck", (6, 1, 6), (10, 2.95, 10),
               {"down": FLYWHEEL_UV}, default_uv=STEEL_UV),
        ],
        # 显影飞轮：绕 X 自转，枢轴 (1, 8, 8)
        "develop_flywheel": [
            el("flywheel", (0.05, 5.05, 5.05), (1.95, 10.95, 10.95),
               {"west": FLYWHEEL_UV, "east": FLYWHEEL_UV},
               default_uv=STEEL_UV),
        ],
        # 封装压头 + 金压面：竖直上下（BER 平移），枢轴 (8, 8, 8)
        "package_head": [
            el("press_head", (6.05, 2, 6), (10, 13.95, 10),
               {"north": PKG_PANEL_UV}, default_uv=RUBBER_UV),
            el("press_pad", (6.5, 0, 6.5), (9.5, 2, 9.5),
               {"down": GOLD_UV}, default_uv=RUBBER_UV),
        ],
        # 封装飞轮：绕 X 自转，枢轴 (0, 8, 8)
        "package_flywheel": [
            el("flywheel", (-0.95, 5.05, 4.05), (0.95, 10.95, 11.95),
               {"west": FLYWHEEL_UV, "east": FLYWHEEL_UV},
               default_uv=STEEL_UV),
        ],
        # 刻蚀等离子辉光：腔口 y0..1 的薄盒，BER 脉动
        "etch_plasma": [
            el("plasma_glow", (5.05, 0, 5.05), (10.95, 0.95, 10.95),
               default_uv=PLASMA_UV),
        ],
        # 电子束束窗 + 朝下光柱，BER 脉动
        "mask_beam": [
            el("beam_window", (6.05, 0, 6.05), (9.95, 3, 9.95),
               default_uv=EBEAM_PANEL_UV),
            el("beam_column", (7.5, -3, 7.5), (8.5, 0, 8.5),
               default_uv=EBEAM_PANEL_UV),
        ],
    }


def check_motion_model(name, model):
    """运动模型自检：element 非空、1..6 面、UV ≤16、贴图 #0、groups 索引合法。"""
    errs = []
    els = model["elements"]
    if not els:
        errs.append("%s：没有 element" % name)
    for e in els:
        fs = e.get("faces") or {}
        if not 1 <= len(fs) <= 6:
            errs.append("%s：%s 面数 %d" % (name, e["name"], len(fs)))
        for k, f in fs.items():
            if max(f["uv"]) > 16:
                errs.append("%s：%s.%s uv 越界 %s"
                            % (name, e["name"], k, f["uv"]))
        if any(a > b for a, b in zip(e["from"], e["to"])):
            errs.append("%s：%s from > to" % (name, e["name"]))
    if model["textures"].get("0") != "unit_operations:block/process_station_parts":
        errs.append("%s：textures.#0 不是 process_station_parts" % name)
    if any(isinstance(x, int) and not (0 <= x < len(els))
           for x in model["groups"]):
        errs.append("%s：groups 索引越界" % name)
    return errs


def build_station_shaft_model():
    """BER 用的独立传动轴模型：Create 同款 4×4 截面，沿 X 轴。

    2026-11-22 用户「传动轴…不要有那个粗的圈」：删除轴承座环 + 四角螺栓，
    模型里只留轴本体 ``[-3,6,6] → [4,10,10]``（左端外露 3px，右端伸进机体 4px）。
    轴入体处由各站静态模型里的 ``port_boss``（齿轮箱壳体）包住，不再由本模型负责。
    侧别由 BER 按 ``StationKind.side()`` 旋转；本模型始终按 LEFT（西面）authoring。
    """
    side = {"uv": [6, 0, 10, 16], "texture": "#axis"}
    end = {"uv": [6, 6, 10, 10], "texture": "#axis_top"}
    return {
        "parent": "block/block",
        "ambientocclusion": False,
        "textures": {
            "axis": "create:block/axis",
            "axis_top": "create:block/axis_top",
            "particle": "create:block/axis",
        },
        "elements": [{
            "name": "shaft",
            "from": [num(-3), num(6), num(6)],
            "to": [num(4), num(10), num(10)],
            "faces": {
                "north": dict(side), "south": dict(side),
                "up": dict(side), "down": dict(side),
                "east": dict(end), "west": dict(end),
            },
        }],
    }

def build_block_model(elements):
    return {
        "credit": "Made with Blockbench",
        "parent": "block/block",
        "textures": {
            "0": "unit_operations:block/process_station_parts",
            "particle": "unit_operations:block/process_station_parts",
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


def write_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(obj, fp, indent=2, ensure_ascii=False)
        fp.write("\n")
    return path


def check_model_local(block_id, model, panel_uv):
    """生成器内自检（与 工具/check_model_uv.py / check_model_faces.py 同口径的窄版）。"""
    errs = []
    els = model["elements"]
    if not els:
        errs.append("%s：没有 element" % block_id)
    for e in els:
        fs = e.get("faces") or {}
        if not 1 <= len(fs) <= 6:
            errs.append("%s：%s 面数 %d" % (block_id, e["name"], len(fs)))
        for k, f in fs.items():
            if max(f["uv"]) > 16:
                errs.append("%s：%s.%s uv 越界 %s"
                            % (block_id, e["name"], k, f["uv"]))
        if any(a > b for a, b in zip(e["from"], e["to"])):
            errs.append("%s：%s from > to" % (block_id, e["name"]))
    if model["textures"].get("0") != "unit_operations:block/process_station_parts":
        errs.append("%s：textures.#0 不是 process_station_parts" % block_id)
    text = json.dumps(model, ensure_ascii=False, separators=(",", ":"))
    needle = "[%d,%d,%d,%d]" % tuple(panel_uv)
    if needle not in text:
        errs.append("%s：找不到正面面板 UV %s" % (block_id, needle))
    if any(isinstance(x, int) and not (0 <= x < len(els))
           for x in model["groups"]):
        errs.append("%s：groups 索引越界" % block_id)
    return errs


# ══════════════════════════════════════════════════════════════════════
# 第二波：芯片链 15 个工位
#   · 独立图集 textures/block/fab_station_parts.png（128x128 / 8x8 tile，
#     每个 tile 在 0..16 UV 空间里占 2x2）；
#   · 现有 4 站继续用 process_station_parts.png（64x64 / 4x4 tile），一字未动；
#   · 每站静态机体 + 一个 <id>_motion.json 运动件（BER 用）。
# ══════════════════════════════════════════════════════════════════════

FAB_TEX_NAME = "fab_station_parts"
LOOT_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                        "unit_operations", "loot_table", "blocks")
PICKAXE_TAG = os.path.join(ROOT, "src", "main", "resources", "data",
                           "minecraft", "tags", "block", "mineable",
                           "pickaxe.json")
MANIFEST = os.path.join(HERE, ".gen_process_stations.manifest.json")


def _fuv(col, row):
    """8x8 图集：tile (col,row) -> 0..16 UV 空间里的 [x0,y0,x1,y1]。"""
    return [col * 2, row * 2, col * 2 + 2, row * 2 + 2]


# 结构件
FB_BODY = _fuv(0, 0)
FB_BODY_L = _fuv(1, 0)
FB_STEEL = _fuv(2, 0)
FB_STEEL_D = _fuv(3, 0)
FB_COPPER = _fuv(4, 0)
FB_GOLD = _fuv(5, 0)
FB_RUBBER = _fuv(6, 0)
FB_LAMP = _fuv(7, 0)
# 每站强调色
FB_ARC = _fuv(0, 1)
FB_ZONE = _fuv(1, 1)
FB_PULL = _fuv(2, 1)
FB_SAW = _fuv(3, 1)
FB_POLISH = _fuv(4, 1)
FB_CLEAN = _fuv(5, 1)
FB_FURNACE = _fuv(6, 1)
FB_SPIN = _fuv(7, 1)
FB_STRIP = _fuv(0, 2)
FB_INSPECT = _fuv(1, 2)
FB_SPUTTER = _fuv(2, 2)
FB_PELLICLE = _fuv(3, 2)
FB_DIEATTACH = _fuv(4, 2)
FB_BOND = _fuv(5, 2)
FB_TEST = _fuv(6, 2)
FB_CHROME = _fuv(7, 2)
# 功能面
FB_GLASS = _fuv(0, 3)
FB_SILICON = _fuv(1, 3)
FB_QUARTZ = _fuv(2, 3)
FB_WATER = _fuv(3, 3)
FB_PLASMA = _fuv(4, 3)
FB_HEAT = _fuv(5, 3)
FB_PCB = _fuv(6, 3)
FB_CERAMIC = _fuv(7, 3)
FB_SHAFT = _fuv(0, 4)
FB_FLYWHEEL = _fuv(1, 4)
FB_BELT = _fuv(2, 4)
FB_FEPORT = _fuv(3, 4)
FB_LED_R = _fuv(4, 4)
FB_LED_G = _fuv(5, 4)

# ── 第二图集色板（平涂 + 一条结构线，和第一图集同一口径） ──────────────
BODY_L_HI = (78, 73, 66)
SILICON = (106, 114, 120)
SILICON_HI = (176, 186, 194)
SILICON_D = (66, 72, 78)
ARC_BASE, ARC_D, ARC_HI = (172, 88, 40), (112, 54, 24), (255, 222, 160)
ZONE_BASE, ZONE_D, ZONE_HI = (180, 72, 50), (118, 44, 32), (255, 166, 112)
PULL_BASE, PULL_D, PULL_HI = (96, 108, 168), (60, 68, 116), (190, 200, 255)
SAW_BASE, SAW_D, SAW_HI = (112, 132, 148), (70, 84, 96), (198, 216, 230)
POLISH_BASE, POLISH_D, POLISH_HI = (78, 148, 140), (48, 96, 90), (178, 226, 218)
CLEAN_BASE, CLEAN_D, CLEAN_HI = (72, 150, 178), (44, 96, 116), (178, 228, 242)
FURNACE_BASE, FURNACE_D, FURNACE_HI = (188, 140, 62), (124, 90, 36), (250, 214, 142)
SPIN_BASE, SPIN_D, SPIN_HI = (126, 102, 178), (80, 62, 118), (200, 182, 242)
STRIP_BASE, STRIP_D, STRIP_HI = (122, 86, 170), (76, 52, 112), (198, 172, 244)
INSPECT_BASE, INSPECT_D, INSPECT_HI = (86, 164, 96), (52, 108, 60), (190, 242, 192)
SPUTTER_BASE, SPUTTER_D, SPUTTER_HI = (74, 118, 186), (44, 74, 124), (178, 208, 252)
PELLICLE_BASE, PELLICLE_D, PELLICLE_HI = (108, 140, 176), (68, 92, 120), (200, 224, 248)
DIEATTACH_BASE, DIEATTACH_D, DIEATTACH_HI = (176, 110, 64), (116, 70, 40), (240, 196, 150)
BOND_BASE, BOND_D, BOND_HI = (196, 160, 80), (132, 106, 46), (250, 224, 152)
TEST_BASE, TEST_D, TEST_HI = (96, 182, 120), (56, 120, 76), (198, 248, 208)
GLASS_BASE, GLASS_D, GLASS_HI = (44, 56, 72), (26, 34, 46), (120, 158, 190)
QUARTZ_BASE, QUARTZ_D, QUARTZ_HI = (206, 202, 190), (146, 142, 132), (244, 242, 234)
WATER_BASE, WATER_D, WATER_HI = (70, 140, 170), (42, 88, 108), (176, 226, 240)
PLASMA_BASE, PLASMA_D, PLASMA_HI = (128, 96, 180), (82, 58, 122), (214, 190, 255)
HEAT_BASE, HEAT_D, HEAT_HI = (150, 58, 40), (98, 36, 26), (255, 152, 92)
PCB_BASE, PCB_D, PCB_HI = (56, 110, 72), (34, 72, 48), (212, 168, 74)
CERAMIC_BASE, CERAMIC_D, CERAMIC_HI = (198, 196, 188), (140, 138, 130), (236, 234, 226)
LED_R_BASE, LED_R_D, LED_R_HI = (140, 44, 36), (92, 28, 24), (255, 122, 92)
LED_G_BASE, LED_G_D, LED_G_HI = (48, 130, 66), (30, 84, 44), (152, 242, 162)


def make_accent(base, dark, hi, orient="h"):
    """强调色面板：平涂 base + 1px 暗边 + 1px 结构线（横/竖）。

    2026-11-22 清洗：结构线由 2px 收成 1px，保留强调色本身与警示语义。
    """
    im = _tile(base)
    _border(im, dark)
    if orient == "v":
        for y in range(2, 14):
            _put(im, 7, y, hi)
    else:
        for x in range(2, 14):
            _put(im, x, 7, hi)
    return im


def make_body_light():
    im = _tile(BODY_TOP)
    _border(im, BODY_EDGE)
    for x in range(2, 14):
        _put(im, x, 7, BODY_L_HI)
    return im


def make_steel_dark():
    """暗钢框架：平涂 + 1px 暗边 + 1px 暗缝（不再用亮线）。"""
    im = _tile(STEEL_D)
    _border(im, SH_D)
    for x in range(2, 14):
        _put(im, x, 7, SH_D)
    return im


def make_heat():
    im = _tile(HEAT_BASE)
    _border(im, HEAT_D)
    for x in range(2, 14):
        for y in (4, 8, 12):
            _put(im, x, y, HEAT_HI)
    return im


def make_water():
    im = _tile(WATER_BASE)
    _border(im, WATER_D)
    for x in range(16):
        for y in (4, 8):
            _put(im, x, y, WATER_D)
        _put(im, x, 12, WATER_HI)
    return im


def make_plasma2():
    im = _tile(PLASMA_BASE)
    _border(im, PLASMA_D)
    for y in range(2, 14):
        _put(im, 5, y, PLASMA_HI)
        _put(im, 9, y, PLASMA_HI)
    return im


def make_glass():
    im = _tile(GLASS_BASE)
    _border(im, GLASS_D)
    for y in range(3, 13):
        _put(im, 5, y, GLASS_HI)
        _put(im, 6, y, GLASS_HI)
    return im


def make_silicon():
    """硅片：平涂 + 1px 暗边（2026-11-22 清洗：删对角高光）。"""
    im = _tile(SILICON)
    _border(im, SILICON_D)
    return im


def make_quartz():
    """石英：平涂 + 1px 暗边（2026-11-22 清洗：删 2px 对角近白高光）。"""
    im = _tile(QUARTZ_BASE)
    _border(im, QUARTZ_D)
    return im


def make_pcb():
    im = _tile(PCB_BASE)
    _border(im, PCB_D)
    for x in range(2, 14):
        _put(im, x, 7, PCB_HI)
    return im


def make_ceramic():
    """陶瓷靶板：本体已是浅色，结构线改用暗一档，避免「比本体更白的线」。"""
    im = _tile(CERAMIC_BASE)
    _border(im, CERAMIC_D)
    for x in range(2, 14):
        _put(im, x, 7, CERAMIC_D)
    return im


def make_led(base, dark, hi):
    im = _tile(base)
    _border(im, dark)
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, hi)
    return im


FAB_TILES = [
    (0, 0, "机身", make_body()),
    (1, 0, "亮机身", make_body_light()),
    (2, 0, "亮钢", make_steel()),
    (3, 0, "暗钢", make_steel_dark()),
    (4, 0, "铜", make_copper()),
    (5, 0, "金", make_gold()),
    (6, 0, "橡胶", make_rubber()),
    (7, 0, "运行灯", make_lamp()),
    (0, 1, "电弧", make_accent(ARC_BASE, ARC_D, ARC_HI, "h")),
    (1, 1, "熔区", make_accent(ZONE_BASE, ZONE_D, ZONE_HI, "h")),
    (2, 1, "提拉", make_accent(PULL_BASE, PULL_D, PULL_HI, "v")),
    (3, 1, "锯切", make_accent(SAW_BASE, SAW_D, SAW_HI, "v")),
    (4, 1, "抛光", make_accent(POLISH_BASE, POLISH_D, POLISH_HI, "h")),
    (5, 1, "清洗", make_accent(CLEAN_BASE, CLEAN_D, CLEAN_HI, "v")),
    (6, 1, "高温", make_accent(FURNACE_BASE, FURNACE_D, FURNACE_HI, "h")),
    (7, 1, "涂胶", make_accent(SPIN_BASE, SPIN_D, SPIN_HI, "v")),
    (0, 2, "去胶", make_accent(STRIP_BASE, STRIP_D, STRIP_HI, "v")),
    (1, 2, "检测", make_accent(INSPECT_BASE, INSPECT_D, INSPECT_HI, "h")),
    (2, 2, "溅射", make_accent(SPUTTER_BASE, SPUTTER_D, SPUTTER_HI, "v")),
    (3, 2, "贴膜", make_accent(PELLICLE_BASE, PELLICLE_D, PELLICLE_HI, "h")),
    (4, 2, "贴片", make_accent(DIEATTACH_BASE, DIEATTACH_D, DIEATTACH_HI, "h")),
    (5, 2, "键合", make_accent(BOND_BASE, BOND_D, BOND_HI, "h")),
    (6, 2, "测试", make_accent(TEST_BASE, TEST_D, TEST_HI, "h")),
    (7, 2, "铬面", make_accent(STEEL, STEEL_D, STEEL_HI, "v")),
    (0, 3, "观察窗", make_glass()),
    (1, 3, "硅", make_silicon()),
    (2, 3, "石英", make_quartz()),
    (3, 3, "液面", make_water()),
    (4, 3, "等离子", make_plasma2()),
    (5, 3, "加热丝", make_heat()),
    (6, 3, "电路板", make_pcb()),
    (7, 3, "陶瓷", make_ceramic()),
    (0, 4, "轴", make_shaft()),
    (1, 4, "飞轮", make_flywheel()),
    (2, 4, "皮带", make_belt()),
    (3, 4, "FE 端子", make_fe_port()),
    (4, 4, "红灯", make_led(LED_R_BASE, LED_R_D, LED_R_HI)),
    (5, 4, "绿灯", make_led(LED_G_BASE, LED_G_D, LED_G_HI)),
]


# ══════════════════════════════════════════════════════════════════════
#  2026-11-22：两台竖炉控制器专用图集（重工业耐火炉 §4）
# ══════════════════════════════════════════════════════════════════════
#  与 15 个芯片链工位共用 fab_station_parts.png 会互相串色 ⇒ 这两台单独一张
#  furnace_controller_parts.png（128x128，tile 网格/UV 口径同上）。
#  配色唯一真值：思路-竖炉美术-重工业耐火炉.md §0。
FURNACE_TEX_NAME = "furnace_controller_parts"

FC_BRICK = _fuv(0, 0)
FC_SHELL = _fuv(1, 0)
FC_IRON = _fuv(2, 0)
FC_IRON_D = _fuv(3, 0)
FC_DIAL = _fuv(4, 0)
FC_NEEDLE_O = _fuv(5, 0)
FC_NEEDLE_B = _fuv(6, 0)
FC_WARN = _fuv(7, 0)
FC_LAMP_R = _fuv(0, 1)
FC_LAMP_A = _fuv(1, 1)
FC_HANDWHEEL = _fuv(2, 1)
FC_FW = _fuv(3, 1)
FC_MICA = _fuv(4, 1)
FC_COPPER = _fuv(5, 1)
FC_PANEL = _fuv(6, 1)
FC_SHAFT = _fuv(7, 1)
# 2026-11-22：两台竖炉改双动力后，控制器背面需要一个 FE 端子板。
# 与 19 站共用图集同一张 make_fe_port() 贴图，但落在专用图集 tile (0,2)。
FC_FEPORT = _fuv(0, 2)
# 2026-11-22（FE 底座端口定案）：基座端子块的正面改蓝色 FE 板，与应力轴明确分开。
FC_FEPORT_BLUE = _fuv(1, 2)

def _fc_up(c, f=1.12):
    """2026-11-22：图集整体提亮 12%，避免炉子发黑发闷（材质身份不变）。"""
    return tuple(min(255, int(round(v * f))) for v in c)


FC_BRICK_C = _fc_up((122, 59, 46))      # #7A3B2E 耐火砖
FC_BRICK_HI = _fc_up((154, 74, 50))     # #9A4A32 砖高光
FC_SOOT = _fc_up((30, 27, 24))          # #1E1B18 砖缝/烟黑
FC_IRON_C = _fc_up((74, 70, 66))        # #4A4642 铸铁
FC_IRON_D_C = _fc_up((44, 41, 38))      # #2C2926 铸铁暗
FC_SHELL_C = _fc_up((38, 35, 32))       # 烟黑钢壳
FC_SHELL_HI = _fc_up((58, 54, 49))      # 钢壳受光线
FC_COPPER_D = _fc_up((122, 74, 30))     # 暗铜边（贴图不使用锈色）
FC_VERD = _fc_up((94, 140, 122))        # #5E8C7A 铜绿
FC_COPPER_C = _fc_up((184, 115, 51))    # #B87333 亮铜
FC_WARN_C = _fc_up((216, 163, 42))      # #D8A32A 警示黄
FC_HOT = _fc_up((255, 122, 46))         # #FF7A2E 高温橙
FC_WHITE = _fc_up((255, 196, 107))      # #FFC46B 白热
FC_CREAM = _fc_up((224, 216, 192))      # 米白刻度
FC_DARK = _fc_up((24, 22, 20))          # 仪表暗底
FC_LAMP_R_C = _fc_up((190, 60, 46))
FC_LAMP_R_HI = _fc_up((255, 120, 90))
FC_LAMP_A_C = _fc_up((214, 140, 54))
FC_LAMP_A_HI = _fc_up((255, 206, 130))
# 2026-11-22：FE 底座端口的蓝色端子板（与暖铜 / 橙色应力语言明确分开）。
FC_BLUE_D = _fc_up((20, 42, 58))
FC_BLUE = _fc_up((34, 78, 108))
FC_BLUE_HI = _fc_up((68, 132, 168))
FC_BLUE_CYAN = _fc_up((116, 204, 230))
FC_BLUE_EDGE = _fc_up((10, 22, 32))


def _fc_row(im, y, c, x0=0, x1=16):
    for x in range(x0, x1):
        _put(im, x, y, c)


def _fc_col(im, x, c, y0=0, y1=16):
    for y in range(y0, y1):
        _put(im, x, y, c)


def make_fc_fe_blue():
    """FE 底座端子的蓝色端子板：深蓝底 + 亮蓝内场 + 青色中心 + 深边。

    用色 5 种（<= 6）：FC_BLUE_D / FC_BLUE_EDGE / FC_BLUE / FC_BLUE_HI /
    FC_BLUE_CYAN。蓝色与橙色应力 / 暖铜端子形成明确对照。
    """
    im = _tile(FC_BLUE_D)
    _border(im, FC_BLUE_EDGE)
    for y in range(2, 14):
        for x in range(2, 14):
            _put(im, x, y, FC_BLUE)
    for i in range(3, 13):
        _put(im, i, 3, FC_BLUE_HI)
        _put(im, i, 12, FC_BLUE_HI)
        _put(im, 3, i, FC_BLUE_HI)
        _put(im, 12, i, FC_BLUE_HI)
    for y in (7, 8):
        for x in (7, 8):
            _put(im, x, y, FC_BLUE_CYAN)
    return im


def make_fc_brick():
    """耐火砖：整齐横竖砖缝 + 顶边一条烟熏；不撒砖面高光点。"""
    im = _tile(FC_BRICK_C)
    for y in (3, 7, 11, 15):
        _fc_row(im, y, FC_SOOT)
    for x in (3, 11):
        _fc_col(im, x, FC_SOOT, 0, 3)
        _fc_col(im, x, FC_SOOT, 8, 11)
    for x in (7, 15):
        _fc_col(im, x, FC_SOOT, 4, 7)
        _fc_col(im, x, FC_SOOT, 12, 15)
    _fc_row(im, 0, FC_SOOT)
    return im


def make_fc_shell():
    """烟黑钢壳：平涂大面 + 一条横向接缝（去铆钉散点）。"""
    im = _tile(FC_SHELL_C)
    _border(im, FC_IRON_D_C)
    _fc_row(im, 7, FC_SHELL_HI, 2, 14)
    _fc_row(im, 8, FC_IRON_D_C, 2, 14)
    return im


def make_fc_iron():
    """铸铁：平涂 + 暗边 + 顶边高光；不画铆钉散点。"""
    im = _tile(FC_IRON_C)
    _border(im, FC_IRON_D_C)
    _fc_row(im, 1, FC_SHELL_HI, 2, 14)
    return im


def make_fc_iron_d():
    """铸铁暗：平涂 + 一条受光边。"""
    im = _tile(FC_IRON_D_C)
    _fc_row(im, 0, FC_IRON_C)
    _fc_row(im, 15, FC_SOOT)
    return im


def make_fc_dial():
    """模拟指针表盘：暗底 + 米白刻度 + 中心轴。"""
    im = _tile(FC_DARK)
    _border(im, FC_IRON_D_C)
    for x in (4, 8, 12):
        _put(im, x, 3, FC_CREAM)
        _put(im, x, 12, FC_CREAM)
    for y in (5, 8):
        _put(im, 3, y, FC_CREAM)
        _put(im, 12, y, FC_CREAM)
    _put(im, 8, 8, FC_CREAM)
    return im


def make_fc_needle(base, hi):
    """指针：暗底 + 2px 指针 + 针尖高光。"""
    im = _tile(FC_DARK)
    _border(im, FC_IRON_D_C)
    _fc_col(im, 7, base, 3, 13)
    _fc_col(im, 8, base, 3, 13)
    _fc_col(im, 7, hi, 3, 6)
    _fc_col(im, 8, hi, 3, 6)
    return im


def make_fc_warn():
    """黄黑警示斜纹（2px 斜条 + 2px 间隙）。"""
    im = _tile(FC_WARN_C)
    for i in range(-16, 32, 4):
        for d in range(2):
            for y in range(16):
                x = i + y + d
                _put(im, x, y, FC_SOOT)
    return im


def make_fc_panel():
    """烟黑仪表面板：暗底 + 铸铁框 + 两道结构线。"""
    im = _tile(_fc_up((40, 36, 32)))
    _border(im, FC_IRON_D_C)
    _fc_row(im, 4, FC_IRON_D_C, 2, 14)
    _fc_row(im, 11, FC_IRON_D_C, 2, 14)
    return im


def make_fc_lamp(base, hi):
    """状态灯：底座 + 中央亮块。"""
    im = _tile(base)
    _border(im, FC_IRON_D_C)
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, hi)
    return im


def make_fc_handwheel():
    """手轮：铸铁盘 + 铜绿轮缘 + 十字辐条 + 铜毂。"""
    im = _tile(FC_IRON_C)
    _border(im, FC_IRON_D_C)
    for i in range(3, 13):
        _put(im, 3, i, FC_VERD)
        _put(im, 12, i, FC_VERD)
        _put(im, i, 3, FC_VERD)
        _put(im, i, 12, FC_VERD)
    _fc_row(im, 7, FC_IRON_D_C, 4, 12)
    _fc_row(im, 8, FC_IRON_D_C, 4, 12)
    _fc_col(im, 7, FC_IRON_D_C, 4, 12)
    _fc_col(im, 8, FC_IRON_D_C, 4, 12)
    for (x, y) in ((7, 7), (8, 7), (7, 8), (8, 8)):
        _put(im, x, y, FC_COPPER_C)
    return im


def make_fc_flywheel():
    """飞轮：铸铁盘 + 铜绿轮缘 + 十字辐条（左侧应力口的 6×6 轮盘）。"""
    im = _tile(FC_IRON_C)
    _border(im, FC_IRON_D_C)
    for i in range(2, 14):
        _put(im, 2, i, FC_VERD)
        _put(im, 13, i, FC_VERD)
        _put(im, i, 2, FC_VERD)
        _put(im, i, 13, FC_VERD)
    _fc_row(im, 7, FC_IRON_D_C, 3, 13)
    _fc_row(im, 8, FC_IRON_D_C, 3, 13)
    _fc_col(im, 7, FC_IRON_D_C, 3, 13)
    _fc_col(im, 8, FC_IRON_D_C, 3, 13)
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, FC_COPPER_C)
    return im


def make_fc_mica():
    """云母片：暖橙平涂 + 1 条白热光带 + 暗边（去掉多条碎光带）。"""
    im = _tile(FC_HOT)
    _border(im, FC_IRON_D_C)
    _fc_row(im, 7, FC_WHITE, 2, 14)
    return im


def make_fc_copper():
    """亮铜：平涂 + 暗铜边 + 一条受光横线。"""
    im = _tile(FC_COPPER_C)
    _border(im, FC_COPPER_D)
    _fc_row(im, 7, FC_WHITE, 2, 14)
    return im


def make_fc_shaft():
    """轴：深金属平涂 + 一条轴键竖线。"""
    im = _tile(SH)
    _border(im, SH_D)
    _fc_col(im, 8, SH_KEY, 2, 14)
    return im


FURNACE_TILES = [
    (0, 0, "耐火砖", make_fc_brick()),
    (1, 0, "钢壳", make_fc_shell()),
    (2, 0, "铸铁", make_fc_iron()),
    (3, 0, "铸铁暗", make_fc_iron_d()),
    (4, 0, "表盘", make_fc_dial()),
    (5, 0, "橙针", make_fc_needle(FC_HOT, FC_WHITE)),
    (6, 0, "铜针", make_fc_needle(FC_COPPER_C, FC_WHITE)),
    (7, 0, "警示纹", make_fc_warn()),
    (0, 1, "红灯", make_fc_lamp(FC_LAMP_R_C, FC_LAMP_R_HI)),
    (1, 1, "琥珀灯", make_fc_lamp(FC_LAMP_A_C, FC_LAMP_A_HI)),
    (2, 1, "手轮", make_fc_handwheel()),
    (3, 1, "飞轮", make_fc_flywheel()),
    (4, 1, "云母", make_fc_mica()),
    (5, 1, "亮铜", make_fc_copper()),
    (6, 1, "仪表板", make_fc_panel()),
    (7, 1, "轴", make_fc_shaft()),
    # 2026-11-22：双动力 —— 控制器背面 FE 端子板（与 fab 图集同一张端子贴图）。
    (0, 2, "FE 端子", make_fe_port()),
    # 2026-11-22（FE 底座端口定案）：蓝色端子板，专用给基座 furnace_power_port。
    (1, 2, "FE 蓝板", make_fc_fe_blue()),
]


def build_furnace_atlas():
    """2026-12-30 沉睡资产清理：furnace_controller_parts.png 已删除，本函数停写。"""
    raise SystemExit(
        "furnace_controller_parts.png 已于 2026-12-30 随沉睡资产清理删除，"
        "build_furnace_atlas 已停用")


# ── 元素/模型工具（第二图集） ─────────────────────────────────────────
def el2(name, frm, to, faces=None, default_uv=None, tint=None):
    return el(name, frm, to, faces,
              FB_BODY if default_uv is None else default_uv, tint)


def fe_panel2(face_x, y0, z0, y1, z1, side=-1):
    """齐平 FE 端子面板（左/右侧），与第一图集同口径，凸出 0.1。"""
    if side == -1:
        px0, px1 = face_x - 0.1, face_x
        bx0, bx1 = face_x - 0.05, face_x
    else:
        px0, px1 = face_x, face_x + 0.1
        bx0, bx1 = face_x, face_x + 0.05
    return [
        el2("fe_panel", (px0, y0, z0), (px1, y1, z1),
            default_uv=FB_FEPORT),
        el2("fe_bezel_top", (bx0, y1, z0 - 0.5), (bx1, y1 + 1, z1 + 0.5),
            default_uv=FB_SHAFT),
        el2("fe_bezel_bottom", (bx0, y0 - 1, z0 - 0.5), (bx1, y0, z1 + 0.5),
            default_uv=FB_SHAFT),
        el2("fe_bezel_north", (bx0, y0, z0 - 0.5), (bx1, y1, z0),
            default_uv=FB_SHAFT),
        el2("fe_bezel_south", (bx0, y0, z1), (bx1, y1, z1 + 0.5),
            default_uv=FB_SHAFT),
    ]


def stress_socket2(body_x=2):
    """应力站左侧飞轮/轴口：4 根钢梁围出 x(body_x-2..body_x) y10..15 z6..10
    的方孔，BER 的飞轮模型在孔里转。"""
    x0 = body_x - 2
    return [
        el2("axle_top", (x0, 15, 5), (body_x, 16, 11),
            default_uv=FB_STEEL_D),
        el2("axle_bottom", (x0, 9, 5), (body_x, 10, 11),
            default_uv=FB_STEEL_D),
        el2("axle_north", (x0, 10, 5), (body_x, 15, 6),
            default_uv=FB_SHAFT),
        el2("axle_south", (x0, 10, 10), (body_x, 15, 11),
            default_uv=FB_SHAFT),
    ]


def kinetic_port2(body_xmin):
    """左侧（西面）应力端口：6×6 飞轮轮盘 + 轮后的 4×4 轴头。

    与 ``gen_station_models_v2.flywheel()`` 完全同口径：轮心必须落在
    Create 轴杆的 y=8 / z=8 上（模型像素 y/z∈[5,11]），否则实机看起来「没连上」。

    * 轮盘 ``(0,5,5)-(x1,11,11)``，东西面用 flywheel 贴图，其余用 steel；
    * 轴头 ``(x1,7.4,7.4)-(body_xmin,8.6,8.6)``（4×4 截面）接到机体西面；
    * ``x1 = min(1.4, body_xmin - 0.01)``，留 0.01 防共面。

    🔴 两台竖炉已改为 ``StationKind.* = PowerKind.KINETIC``（见
    ``思路-两种竖炉-物理化重做.md §1``）；本生成器不读 Java 枚举，端口由各站
    元素函数自行选择 —— 这两站调用本函数而不是 ``fe_panel2()`` 就是幂等声明。

    :param body_xmin: 机体（含铜箍等外凸件）最西面的 x
    """
    x1 = min(1.4, body_xmin - 0.01)
    return [
        el2("flywheel", (0, 5, 5), (x1, 11, 11),
            {"east": FB_FLYWHEEL, "west": FB_FLYWHEEL}, default_uv=FB_STEEL),
        el2("flywheel_axle", (x1, 7.4, 7.4), (body_xmin, 8.6, 8.6),
            default_uv=FB_STEEL_D),
    ]


def kinetic_port_furnace(body_xmin):
    """**已停用**：两台竖炉的动力口不再烘静态几何。

    2026-11-22 用户「就是按照机械动力的传动轴改就行了」⇒ 控制器静态模型里
    删掉飞轮 / 轴头，改由 BER 在控制器中心画 ``station_shaft.json``
    （Create 的 ``create:block/axis`` 4×4 传动轴，右端伸进机体 4px）。
    保留函数签名（不再被调用）以便旧调用点平滑删除。
    """
    return []


# ── 15 个工位静态机体 ─────────────────────────────────────────────────
def arc_furnace_elements():
    """电弧炉（FE）：矮胖炉体 + 顶部电极 + 底部电弧口 + 正面弧光窗。"""
    return [
        el2("body", (1, 4, 1), (15, 14, 15)),
        el2("lid", (2, 14, 2), (14, 16, 14), default_uv=FB_BODY_L),
        el2("arc_port", (5, 3, 5), (11, 4, 11), {"down": FB_ARC},
            default_uv=FB_ARC),
        el2("panel", (4, 6, 0.8), (12, 11, 1.0), {"north": FB_ARC},
            default_uv=FB_STEEL),
        el2("electrode", (7, 16, 7), (9, 19, 9), default_uv=FB_STEEL_D),
        el2("electrode_cap", (7, 19, 7), (9, 20, 9), default_uv=FB_COPPER),
        el2("lamp", (11, 16, 5), (13, 17, 7), {"up": FB_LAMP}),
    ] + fe_panel2(1, 6, 6, 9, 9)


# 2026-11-22：19 站动力端口侧别（唯一权威，与 Java StationKind.PortSide /
# gen_station_models_v2.PORT_SIDE / 预览生成器完全同表）。
# 本脚本只负责两台炉控制器；其它 15 站在当前资产流水线上由
# gen_station_models_v2.py 生成，全量运行本脚本会覆盖它们（见文件头警示）。
# 2026-11-22 第二次端口定案：两台竖炉控制器上没有动力口（两路都在基座结构格），
# 故 zone_refiner / crystal_puller 的侧别为 None。其余 17 站仍是单面端口。
PORT_SIDE = {
    "arc_furnace": "LEFT", "zone_refiner": None, "crystal_puller": None,
    "wafer_saw": "LEFT", "polisher": "RIGHT", "clean_station": "BACK",
    "furnace_station": "BACK", "spin_coater": "LEFT", "develop_station": "RIGHT",
    "etch_station": "RIGHT", "strip_station": "LEFT", "inspect_station": "BACK",
    "mask_writer": "RIGHT", "sputter_station": "LEFT", "pellicle_station": "BACK",
    "die_attacher": "LEFT", "wire_bonder": "BACK", "package_station": "RIGHT",
    "tester": "RIGHT",
}


def zone_refiner_elements():
    """区域熔炼炉控制器（双动力）：**完整 16×16×16 方块**的炉前控制柜。

    2026-11-22 用户「控制台也要是完整方块」：不再用 14 宽 × 9 高的半截矮柜，
    外壳从 ``0..16`` 三轴全部填满（见 ``STATION_FULL_CUBE`` 自检）：

    * 壳体：耐火砖基座 / 铸铁腰线 / 烟黑钢壳 / 铸铁压顶，四层**满 16×16 断面**
      堆叠到 y=16，顶部与背面都是完整砖/钢壳；
    * 轮廓区分：两台都是满方块，靠**正面板**区分 —— 区域炉用**宽**面板：
      大号温度表（右）+ 横向 handwheel（左）+ 黄黑警示条 + 红/琥珀灯；
    * 正面件全部挂在 z=0 平面**前方**（z<0），不与壳体体积相交；
    * 动力口：2026-11-22 用户定案「应力接口和 FE 一样放到基座」⇒ 控制器
      **没有任何外挂齿轮箱**（``port_boss`` 已删）；应力在基座结构格
      ``furnace_stress_port (4,0,0)``、FE 在基座 ``furnace_power_port (0,0,0)``，
      两块端口的模型都不由本函数生成。控制器本身四面都不接轴。

    材质与直拉炉共用：耐火砖基座 / 铸铁压顶 / 烟黑钢壳 / 铜针 / 警示黄 / 红琥珀灯。
    """
    return [
        # ── 满 16×16 断面的外壳，y 0..16 逐层堆叠（只接触、不重叠） ──
        el2("brick_base", (0, 0, 0), (16, 3, 16), default_uv=FC_BRICK),
        el2("iron_plinth", (0, 3, 0), (16, 3.4, 16), default_uv=FC_IRON_D),
        el2("shell_low", (0, 3.4, 0), (16, 7.4, 16), default_uv=FC_SHELL),
        el2("shell_seam", (0, 7.4, 0), (16, 7.7, 16), default_uv=FC_IRON),
        el2("shell_high", (0, 7.7, 0), (16, 14.4, 16), default_uv=FC_SHELL),
        el2("top_band", (0, 14.4, 0), (16, 15.2, 16), default_uv=FC_IRON),
        el2("top_cap", (0, 15.2, 0), (16, 16, 16), default_uv=FC_IRON_D),
        # ── 正面（-Z）宽面板：挂在 z=0 前面，厚度 0.4 ──
        el2("front_panel", (1.5, 4.6, -0.4), (14.5, 13.4, 0),
            default_uv=FC_PANEL),
        el2("hazard", (1.5, 4.6, -0.55), (14.5, 5.3, -0.4),
            default_uv=FC_WARN),
        # 右：大号温度表（宽表盘 + 橙针）
        el2("gauge_bezel", (7.9, 6.0, -0.6), (14.0, 12.9, -0.4),
            default_uv=FC_IRON_D),
        el2("gauge_face", (8.2, 6.3, -0.66), (13.7, 12.6, -0.6),
            default_uv=FC_DIAL),
        el2("gauge_needle", (11.3, 6.9, -0.72), (11.9, 12.0, -0.66),
            default_uv=FC_NEEDLE_O),
        # 左：横向 handwheel（宽 5.6 × 高 4.2，明显横铺）
        el2("handwheel", (1.7, 7.0, -0.6), (7.3, 11.2, -0.4),
            default_uv=FC_HANDWHEEL),
        el2("handwheel_hub", (4.1, 8.8, -0.7), (4.9, 9.4, -0.6),
            default_uv=FC_IRON_D),
        # 左上：红/琥珀状态灯
        el2("lamp_bezel", (2.2, 11.7, -0.55), (5.3, 13.3, -0.4),
            default_uv=FC_IRON_D),
        el2("lamp_red", (2.5, 12.0, -0.62), (3.3, 12.9, -0.55),
            default_uv=FC_LAMP_R),
        el2("lamp_amber", (4.2, 12.0, -0.62), (5.0, 12.9, -0.55),
            default_uv=FC_LAMP_A),
        # 2026-11-22 第二次定案：应力端口也做进基座结构格，控制器不再挂
        # port_boss / 轴头；Create 轴接基座 furnace_stress_port 的 FACING 面。
    ]


def crystal_puller_elements():
    """直拉单晶炉控制器（双动力）：**完整 16×16×16 方块**的绞盘控制柜。

    2026-11-22 用户「控制台也要是完整方块」：与区域炉一样把外壳填满
    ``0..16`` 三轴（见 ``STATION_FULL_CUBE`` 自检），两台不再靠高矮剪影区分：

    * 壳体：耐火砖基座 / 铸铁腰线 / 烟黑钢壳 / 铸铁压顶，四层**满 16×16 断面**
      堆叠到 y=16，顶部与背面都是完整砖/钢壳；
    * 轮廓区分：靠**正面板** —— 直拉炉用**窄高**面板：窄拉速表（右）+
      竖向绞盘手轮（左）+ 曲柄 + 红/琥珀灯；
    * 正面件全部挂在 z=0 平面**前方**（z<0），不与壳体体积相交；
    * 动力口：2026-11-22 用户定案「应力接口和 FE 一样放到基座」⇒ 控制器
      **没有任何外挂齿轮箱**（``port_boss`` 已删）；应力在基座结构格
      ``furnace_stress_port (2,0,0)``、FE 在基座 ``furnace_power_port (0,0,0)``。
      控制器本身四面都不接轴。

    材质与区域炉共用：耐火砖基座 / 铸铁压顶 / 烟黑钢壳 / 黄铜针 / 警示黄 /
    红琥珀灯；曲柄为警示黄。
    """
    return [
        # ── 满 16×16 断面的外壳，y 0..16 逐层堆叠（只接触、不重叠） ──
        el2("brick_base", (0, 0, 0), (16, 3, 16), default_uv=FC_BRICK),
        el2("iron_plinth", (0, 3, 0), (16, 3.4, 16), default_uv=FC_IRON_D),
        el2("shell_low", (0, 3.4, 0), (16, 12.4, 16), default_uv=FC_SHELL),
        el2("shell_seam", (0, 12.4, 0), (16, 12.7, 16), default_uv=FC_IRON),
        el2("shell_high", (0, 12.7, 0), (16, 13.6, 16), default_uv=FC_SHELL),
        el2("top_band", (0, 13.6, 0), (16, 14.6, 16), default_uv=FC_IRON),
        el2("top_cap", (0, 14.6, 0), (16, 16, 16), default_uv=FC_IRON_D),
        # ── 正面（-Z）窄高面板：挂在 z=0 前面，厚度 0.4 ──
        el2("front_panel", (5.0, 4.4, -0.4), (11.0, 13.4, 0),
            default_uv=FC_PANEL),
        el2("hazard", (5.0, 4.4, -0.55), (11.0, 5.1, -0.4),
            default_uv=FC_WARN),
        # 右：窄高拉速表（铜针）
        el2("gauge_bezel", (7.6, 5.7, -0.6), (10.6, 11.8, -0.4),
            default_uv=FC_IRON_D),
        el2("gauge_face", (7.9, 6.0, -0.66), (10.3, 11.5, -0.6),
            default_uv=FC_DIAL),
        el2("gauge_needle", (8.9, 6.6, -0.72), (9.4, 10.9, -0.66),
            default_uv=FC_NEEDLE_B),
        # 左：竖向绞盘手轮（窄 1.8 × 高 5.4）
        el2("winch_wheel", (5.4, 6.0, -0.6), (7.2, 11.4, -0.4),
            default_uv=FC_HANDWHEEL),
        el2("winch_hub", (6.0, 8.4, -0.7), (6.6, 9.0, -0.6),
            default_uv=FC_IRON_D),
        # 曲柄：从轮毂向前伸出的黄臂 + 深色握把
        el2("crank_arm", (6.0, 8.4, -0.78), (7.4, 9.0, -0.7),
            default_uv=FC_WARN),
        el2("crank_grip", (7.2, 8.2, -0.84), (7.8, 9.2, -0.78),
            default_uv=FC_IRON_D),
        # 顶部：红/琥珀状态灯
        el2("lamp_bezel", (5.7, 12.1, -0.55), (9.0, 13.3, -0.4),
            default_uv=FC_IRON_D),
        el2("lamp_red", (6.0, 12.4, -0.62), (6.8, 13.0, -0.55),
            default_uv=FC_LAMP_R),
        el2("lamp_amber", (7.4, 12.4, -0.62), (8.2, 13.0, -0.55),
            default_uv=FC_LAMP_A),
        # 2026-11-22 第二次定案：应力端口也做进基座结构格，控制器不再挂
        # port_boss / 轴头；FE 走基座 (0,0,0) 的 furnace_power_port。
    ]


def furnace_power_port_elements():
    """竖炉 FE 底座端口（furnace_power_port，2026-11-22 定案）。

    **与基座同高的铸铁/钢壳端子块**，正面一块蓝色 FE 板 + 四颗螺栓，
    读成基座的一部分；不再有轴孔 / 轴唇（应力已回到控制器左侧）。

    材质与两台炉控制器同一套 ``furnace_controller_parts.png``（7 盒）：

    * ``port_body``      —— 满 16³ 钢壳（与基座同高，替代那一格基座）；
    * ``fe_frame``       —— 正面（-Z）铸铁端子框，凸出 0.15；
    * ``fe_plate_blue``  —— 蓝色 FE 端子板，凸出 0.3（与橙色应力语言分开）；
    * ``bolt_nw/ne/sw/se`` —— 四角深色螺栓。

    🔴 它没有轴孔；``FACING`` 只决定蓝色 FE 板朝哪一面（成型时须 = 整机正面）。
    """
    return [
        el2("port_body", (0, 0, 0), (16, 16, 16), default_uv=FC_SHELL),
        # 正面（-Z）铸铁端子框 + 蓝色 FE 板（比机体只凸 0.3px）
        el2("fe_frame", (3, 3, -0.15), (13, 13, 0), default_uv=FC_IRON_D),
        el2("fe_plate_blue", (4, 4, -0.3), (12, 12, -0.15),
            default_uv=FC_FEPORT_BLUE),
        # 四角螺栓
        el2("bolt_nw", (1.2, 1.2, -0.3), (2.4, 2.4, -0.15),
            default_uv=FC_IRON_D),
        el2("bolt_ne", (13.6, 1.2, -0.3), (14.8, 2.4, -0.15),
            default_uv=FC_IRON_D),
        el2("bolt_sw", (1.2, 13.6, -0.3), (2.4, 14.8, -0.15),
            default_uv=FC_IRON_D),
        el2("bolt_se", (13.6, 13.6, -0.3), (14.8, 14.8, -0.15),
            default_uv=FC_IRON_D),
    ]


def wafer_saw_elements():
    """切片/划片机（应力）：横向锯片护罩 + 送料台 + 左侧飞轮孔。"""
    return [
        el2("body", (2, 8, 2), (14, 16, 14)),
        el2("guard", (1, 4, 1), (15, 8, 9), default_uv=FB_STEEL),
        el2("table", (1, 2, 9), (15, 4, 15), default_uv=FB_RUBBER),
        el2("panel", (4, 10, 1.8), (12, 14, 2.0), {"north": FB_SAW},
            default_uv=FB_STEEL),
        el2("lamp", (12, 16, 3), (14, 17, 5), {"up": FB_LAMP}),
    ] + stress_socket2(2)


def polisher_elements():
    """抛光机（应力）：圆形抛光盘外圈 + 上方压头机壳 + 左侧飞轮孔。"""
    return [
        el2("body", (2, 9, 2), (14, 16, 14)),
        el2("ring_n", (1, 2, 1), (15, 6, 4), default_uv=FB_STEEL_D),
        el2("ring_s", (1, 2, 12), (15, 6, 15), default_uv=FB_STEEL_D),
        el2("ring_w", (1, 2, 4), (4, 6, 12), default_uv=FB_STEEL_D),
        el2("ring_e", (12, 2, 4), (15, 6, 12), default_uv=FB_STEEL_D),
        el2("column_w", (3, 6, 3), (5, 9, 5), default_uv=FB_STEEL_D),
        el2("column_e", (11, 6, 11), (13, 9, 13), default_uv=FB_STEEL_D),
        el2("panel", (4, 11, 1.8), (12, 15, 2.0), {"north": FB_POLISH},
            default_uv=FB_STEEL),
        el2("lamp", (12, 16, 3), (14, 17, 5), {"up": FB_LAMP}),
    ] + stress_socket2(2)


def clean_station_elements():
    """清洗站（应力）：敞口水槽 + 液面 + 超声振子 + 左侧飞轮孔。"""
    return [
        el2("body", (2, 10, 2), (14, 16, 14)),
        el2("tank_n", (1, 2, 1), (15, 7, 4), default_uv=FB_STEEL_D),
        el2("tank_s", (1, 2, 12), (15, 7, 15), default_uv=FB_STEEL_D),
        el2("tank_w", (1, 2, 4), (4, 7, 12), default_uv=FB_STEEL_D),
        el2("tank_e", (12, 2, 4), (15, 7, 12), default_uv=FB_STEEL_D),
        el2("water", (4, 2, 4), (12, 4, 12), {"up": FB_WATER},
            default_uv=FB_WATER),
        el2("leg_w", (3, 7, 3), (5, 10, 5), default_uv=FB_STEEL_D),
        el2("leg_e", (11, 7, 11), (13, 10, 13), default_uv=FB_STEEL_D),
        el2("panel", (4, 11, 1.8), (12, 15, 2.0), {"north": FB_CLEAN},
            default_uv=FB_STEEL),
        el2("lamp", (12, 16, 3), (14, 17, 5), {"up": FB_LAMP}),
    ] + stress_socket2(2)


def furnace_station_elements():
    """高温炉（FE）：整面炉门 + 两道加热丝 + 金门把 + 顶部烟囱。"""
    return [
        el2("body", (1, 2, 1), (15, 16, 15)),
        el2("door", (4, 4, 0.8), (12, 12, 1.0), {"north": FB_FURNACE},
            default_uv=FB_STEEL_D),
        el2("heat_a", (4.5, 5.5, 0.6), (11.5, 6.1, 0.8), default_uv=FB_HEAT),
        el2("heat_b", (4.5, 9.8, 0.6), (11.5, 10.4, 0.8), default_uv=FB_HEAT),
        el2("handle", (5, 7.4, 0.6), (11, 8.4, 0.8), default_uv=FB_GOLD),
        el2("chimney", (10, 16, 10), (13, 19, 13), default_uv=FB_STEEL),
        el2("lamp", (12, 16, 3), (14, 17, 5), {"up": FB_LAMP}),
    ] + fe_panel2(1, 6, 6, 9, 9)


def spin_coater_elements():
    """涂胶站（应力）：敞口甩胶碗 + 滴胶嘴 + 左侧飞轮孔（卡盘由 BER 画）。"""
    return [
        el2("body", (3, 9, 3), (13, 16, 13)),
        el2("bowl_n", (1, 2, 1), (15, 5, 4), default_uv=FB_STEEL_D),
        el2("bowl_s", (1, 2, 12), (15, 5, 15), default_uv=FB_STEEL_D),
        el2("bowl_w", (1, 2, 4), (4, 5, 12), default_uv=FB_STEEL_D),
        el2("bowl_e", (12, 2, 4), (15, 5, 12), default_uv=FB_STEEL_D),
        el2("nozzle", (7, 5, 7), (9, 9, 9), {"down": FB_COPPER},
            default_uv=FB_COPPER),
        el2("panel", (5, 10, 2.8), (11, 14, 3.0), {"north": FB_SPIN},
            default_uv=FB_STEEL),
        el2("lamp", (11, 16, 4), (13, 17, 6), {"up": FB_LAMP}),
    ] + stress_socket2(3)


def strip_station_elements():
    """去胶站（FE）：窄高等离子腔 + 底部开口 + 上部观察窗 + 顶部气管。"""
    return [
        el2("chamber", (3, 2, 3), (13, 16, 13), {"down": FB_PLASMA},
            default_uv=FB_BODY),
        el2("hood_n", (4, 0, 4), (12, 2, 6), {"south": FB_PLASMA},
            default_uv=FB_PLASMA),
        el2("hood_s", (4, 0, 10), (12, 2, 12), {"north": FB_PLASMA},
            default_uv=FB_PLASMA),
        el2("hood_w", (4, 0, 6), (6, 2, 10), {"east": FB_PLASMA},
            default_uv=FB_PLASMA),
        el2("hood_e", (10, 0, 6), (12, 2, 10), {"west": FB_PLASMA},
            default_uv=FB_PLASMA),
        el2("viewport", (5, 10, 2.8), (11, 14, 3.0), {"north": FB_STRIP},
            default_uv=FB_GLASS),
        el2("pipe", (7, 16, 7), (9, 19, 9), default_uv=FB_STEEL),
        el2("lamp", (11, 16, 3), (13, 17, 5), {"up": FB_LAMP}),
    ] + fe_panel2(3, 8, 6, 11, 9)


def inspect_station_elements():
    """检测站（FE）：悬吊扫描头 + 两根立柱 + 三颗指示灯。"""
    return [
        el2("body", (2, 10, 2), (14, 16, 14)),
        el2("rail_w", (2, 5, 2), (4, 10, 4), default_uv=FB_STEEL_D),
        el2("rail_e", (12, 5, 12), (14, 10, 14), default_uv=FB_STEEL_D),
        el2("bracket", (5, 8, 5), (11, 10, 11), default_uv=FB_STEEL_D),
        el2("head", (5, 4, 5), (11, 8, 11), {"down": FB_INSPECT},
            default_uv=FB_STEEL),
        el2("panel", (4, 11, 1.8), (12, 15, 2.0), {"north": FB_INSPECT},
            default_uv=FB_STEEL),
        el2("led_g", (4, 16, 3), (5, 17, 4), {"up": FB_LED_G}),
        el2("led_r", (6, 16, 3), (7, 17, 4), {"up": FB_LED_R}),
        el2("lamp", (12, 16, 3), (14, 17, 5), {"up": FB_LAMP}),
    ] + fe_panel2(2, 11, 6, 14, 9)


def sputter_station_elements():
    """溅射站（FE）：下部机体 + 载台 + 上部腔体 + 铬靶 + 等离子观察窗。"""
    return [
        el2("body", (2, 2, 2), (14, 6, 14)),
        el2("stage", (4, 6, 4), (12, 7, 12), {"up": FB_SILICON},
            default_uv=FB_SILICON),
        el2("column_w", (2, 6, 2), (4, 8, 4), default_uv=FB_STEEL_D),
        el2("column_e", (12, 6, 12), (14, 8, 14), default_uv=FB_STEEL_D),
        el2("chamber", (3, 8, 3), (13, 16, 13)),
        el2("target", (5, 7, 5), (11, 8, 11), {"down": FB_CHROME},
            default_uv=FB_CHROME),
        el2("viewport", (5, 10, 2.8), (11, 14, 3.0), {"north": FB_SPUTTER},
            default_uv=FB_GLASS),
        el2("pipe", (7, 16, 7), (9, 19, 9), default_uv=FB_STEEL),
        el2("lamp", (11, 16, 3), (13, 17, 5), {"up": FB_LAMP}),
    ] + fe_panel2(3, 10, 6, 13, 9)


def pellicle_station_elements():
    """贴膜站（应力）：两侧立板 + 上方膜卷 + 左侧飞轮孔（滚轮由 BER 画）。"""
    return [
        el2("body", (2, 9, 2), (14, 16, 14)),
        el2("side_w", (2, 5, 2), (4, 9, 14), default_uv=FB_STEEL_D),
        el2("side_e", (12, 5, 2), (14, 9, 14), default_uv=FB_STEEL_D),
        el2("roll", (10, 16, 4), (14, 19, 8), default_uv=FB_PELLICLE),
        el2("panel", (4, 10, 1.8), (12, 14, 2.0), {"north": FB_PELLICLE},
            default_uv=FB_STEEL),
        el2("lamp", (3, 16, 3), (5, 17, 5), {"up": FB_LAMP}),
    ] + stress_socket2(2)


def die_attacher_elements():
    """贴片机（应力）：XY 双导轨 + 料盘 + 左侧飞轮孔（取放臂由 BER 画）。"""
    return [
        el2("body", (2, 10, 2), (14, 16, 14)),
        el2("rail_n", (1, 8, 2), (15, 10, 4), default_uv=FB_STEEL_D),
        el2("rail_s", (1, 8, 12), (15, 10, 14), default_uv=FB_STEEL_D),
        el2("tray", (10, 2, 10), (15, 4, 15), {"up": FB_GOLD},
            default_uv=FB_RUBBER),
        el2("panel", (4, 11, 1.8), (12, 15, 2.0), {"north": FB_DIEATTACH},
            default_uv=FB_STEEL),
        el2("lamp", (3, 16, 3), (5, 17, 5), {"up": FB_LAMP}),
    ] + stress_socket2(2)


def wire_bonder_elements():
    """键合机（FE）：上部机体 + 顶部金线轴 + 正面观察窗 + 左下立柱。"""
    return [
        el2("body", (2, 9, 2), (14, 16, 14)),
        el2("column", (2, 5, 2), (4, 9, 4), default_uv=FB_STEEL_D),
        el2("spool", (10, 16, 4), (14, 20, 8), default_uv=FB_COPPER),
        el2("viewport", (6, 11, 2.8), (11, 14, 3.0), {"north": FB_BOND},
            default_uv=FB_GLASS),
        el2("lamp", (3, 16, 12), (5, 17, 14), {"up": FB_LAMP}),
    ] + fe_panel2(2, 10, 9, 13, 12)


def tester_elements():
    """测试机（FE）：上部机体 + 下部测试座 + 两颗指示灯 + 左侧端子。"""
    return [
        el2("body", (2, 9, 2), (14, 16, 14)),
        el2("socket", (4, 3, 4), (12, 5, 12), {"up": FB_PCB},
            default_uv=FB_RUBBER),
        el2("leg_w", (2, 5, 2), (4, 9, 4), default_uv=FB_STEEL_D),
        el2("leg_e", (12, 5, 12), (14, 9, 14), default_uv=FB_STEEL_D),
        el2("panel", (4, 11, 1.8), (12, 15, 2.0), {"north": FB_TEST},
            default_uv=FB_STEEL),
        el2("led_g", (4, 16, 3), (5, 17, 4), {"up": FB_LED_G}),
        el2("led_r", (6, 16, 3), (7, 17, 4), {"up": FB_LED_R}),
        el2("led_g2", (8, 16, 3), (9, 17, 4), {"up": FB_LED_G}),
    ] + fe_panel2(2, 10, 6, 13, 9)


# ── 15 个运动件（BER 渲染，单独模型） ─────────────────────────────────
def _flywheel(x0=0.2, y0=10.5, z0=6, x1=2, y1=14.5, z1=10):
    return el2("flywheel", (x0, y0, z0), (x1, y1, z1),
               {"east": FB_FLYWHEEL, "west": FB_FLYWHEEL},
               default_uv=FB_STEEL)


def arc_furnace_motion():
    return [
        el2("arc_glow", (5.1, 2.0, 5.1), (10.9, 3.0, 10.9),
            {"down": FB_ARC}, default_uv=FB_ARC),
        el2("arc_spark", (7.4, 3.0, 7.4), (8.6, 3.8, 8.6),
            default_uv=FB_PLASMA),
    ]


def zone_refiner_motion():
    """区域炉熔区环：12×12 方环，局部 y0.25..1.25（相对中央柱 (1,1,1)）。

    BER 读 ``getRingPos()`` 后整件沿中央柱平移（见
    ``StationShaftRenderer#renderZoneRefiner``），不再用时间循环。
    """
    return [
        el2("ring_n", (2, 0.25, 2), (14, 1.25, 4),
            default_uv=FB_QUARTZ, tint=1),
        el2("ring_s", (2, 0.25, 12), (14, 1.25, 14),
            default_uv=FB_QUARTZ, tint=1),
        el2("ring_w", (2, 0.25, 4), (4, 1.25, 12),
            default_uv=FB_QUARTZ, tint=1),
        el2("ring_e", (12, 0.25, 4), (14, 1.25, 12),
            default_uv=FB_QUARTZ, tint=1),
    ]


def crystal_puller_motion():
    """直拉炉籽晶杆 / 晶棒：局部 y0..15.8（相对坩埚格 (1,1,1)）。

    BER 读 ``getCrystalLength()`` 后按 ``length/100*3`` 做 y 缩放；
    籽晶尖（tint 2）在 ``bouleReady`` 时由 tint 染成 END_ROD 白。
    """
    return [
        el2("rod_low", (7.35, 0, 7.35), (8.65, 4.98, 8.65),
            default_uv=FB_SHAFT),
        el2("band_low", (7.2, 4.98, 7.2), (8.8, 5.42, 8.8),
            default_uv=FB_STEEL_D),
        el2("rod_mid", (7.35, 5.42, 7.35), (8.65, 9.98, 8.65),
            default_uv=FB_SHAFT),
        el2("band_high", (7.2, 9.98, 7.2), (8.8, 10.42, 8.8),
            default_uv=FB_STEEL_D),
        el2("rod_high", (7.35, 10.42, 7.35), (8.65, 13, 8.65),
            default_uv=FB_SHAFT),
        el2("seed_chuck", (6.7, 13, 6.7), (9.3, 14.6, 9.3),
            default_uv=FB_STEEL_D),
        el2("seed_tip", (7, 14.6, 7), (9, 15.8, 9),
            default_uv=FB_QUARTZ, tint=2),
        el2("chuck_flag", (9.3, 13.4, 7.7), (9.72, 14.2, 8.3),
            default_uv=FB_GOLD),
    ]


def wafer_saw_motion():
    return [
        el2("saw_blade", (7.4, 4.3, 3.2), (8.6, 7.7, 7.2),
            {"east": FB_SAW, "west": FB_SAW}, default_uv=FB_STEEL),
        _flywheel(),
    ]


def polisher_motion():
    return [
        el2("platen", (4.3, 2.2, 4.3), (11.7, 3.6, 11.7),
            {"up": FB_POLISH, "down": FB_POLISH}, default_uv=FB_STEEL),
        _flywheel(),
    ]


def clean_station_motion():
    return [
        el2("agitation", (4.3, 2.2, 4.3), (11.7, 3.8, 11.7),
            {"up": FB_WATER}, default_uv=FB_WATER),
        _flywheel(),
    ]


def furnace_station_motion():
    return [
        el2("furnace_glow", (4.6, 4.6, 0.5), (11.4, 11.4, 0.58),
            default_uv=FB_HEAT),
    ]


def spin_coater_motion():
    return [
        el2("chuck", (6, 2, 6), (10, 3.4, 10), {"down": FB_FLYWHEEL},
            default_uv=FB_STEEL),
        el2("resist_drop", (7.4, 3.4, 7.4), (8.6, 4.4, 8.6),
            default_uv=FB_SPIN),
        _flywheel(),
    ]


def strip_station_motion():
    return [
        el2("plasma_glow", (5, 0, 5), (11, 2, 11), default_uv=FB_PLASMA),
    ]


def inspect_station_motion():
    return [
        el2("scan_beam", (6, 0, 6), (10, 5, 10), default_uv=FB_INSPECT),
        el2("scan_lens", (5.2, 5, 5.2), (10.8, 5.4, 10.8),
            {"down": FB_INSPECT}, default_uv=FB_STEEL),
    ]


def sputter_station_motion():
    return [
        el2("target_glow", (5.2, 6.4, 5.2), (10.8, 7, 10.8),
            {"up": FB_PLASMA}, default_uv=FB_PLASMA),
    ]


def pellicle_station_motion():
    return [
        el2("roller", (4, 4.5, 6.2), (12, 6.5, 9.8),
            {"east": FB_PELLICLE, "west": FB_PELLICLE},
            default_uv=FB_PELLICLE),
        _flywheel(),
    ]


def die_attacher_motion():
    return [
        el2("pick_head", (5, 4, 6), (8, 8, 10), {"down": FB_DIEATTACH},
            default_uv=FB_STEEL),
        el2("nozzle", (6.2, 3.2, 7.2), (6.8, 4, 8.8), default_uv=FB_COPPER),
        _flywheel(),
    ]


def wire_bonder_motion():
    return [
        el2("capillary", (7.2, 4, 7.2), (8.8, 9, 8.8), default_uv=FB_COPPER),
        el2("wire_tip", (7.7, 3.2, 7.7), (8.3, 4, 8.3), default_uv=FB_GOLD),
    ]


def tester_motion():
    return [
        el2("probe_card", (5, 5.5, 5), (11, 6.5, 11), {"down": FB_TEST},
            default_uv=FB_STEEL),
        el2("probes", (5.5, 4.8, 5.5), (10.5, 5.5, 10.5),
            {"down": FB_GOLD}, default_uv=FB_GOLD),
    ]


# 两台竖炉（2026-11-22 用户裁定：FE 加热 + 应力运动，双动力 HYBRID）。
# 2026-11-22 第二次定案：两路都做进基座结构格（FE (0,0,0) / 应力 4,0,0 或 2,0,0），
# 控制器本身没有 port_boss、没有轴口。
FURNACE_STATIONS = ("zone_refiner", "crystal_puller")

# 两台竖炉共用的 FE 底座端口（2026-11-22 定案）：不是第 20 个工位，
# 只是基座 (0,0,0) 的结构格；--only 也单独支持它。
FURNACE_POWER_PORT = "furnace_power_port"

# (block_id, 静态机体, 强调色 UV, 运动件)
# 两台竖炉已改为应力（§1）：静态模型不含 fe_*，也不含飞轮/轴头 ——
# 应力轴由基座 furnace_stress_port 的 BER 画（控制器中心不再有轴）；
# 强调色检查改用专用图集的 shell + dial（见 main 的 no-fe 断言）。
FAB_STATIONS = (
    ("arc_furnace", arc_furnace_elements, FB_ARC, arc_furnace_motion),
    ("zone_refiner", zone_refiner_elements, (FC_SHELL, FC_DIAL),
     zone_refiner_motion),
    ("crystal_puller", crystal_puller_elements, (FC_SHELL, FC_DIAL),
     crystal_puller_motion),
    ("wafer_saw", wafer_saw_elements, FB_SAW, wafer_saw_motion),
    ("polisher", polisher_elements, FB_POLISH, polisher_motion),
    ("clean_station", clean_station_elements, FB_CLEAN, clean_station_motion),
    ("furnace_station", furnace_station_elements, FB_FURNACE,
     furnace_station_motion),
    ("spin_coater", spin_coater_elements, FB_SPIN, spin_coater_motion),
    ("strip_station", strip_station_elements, FB_STRIP, strip_station_motion),
    ("inspect_station", inspect_station_elements, FB_INSPECT,
     inspect_station_motion),
    ("sputter_station", sputter_station_elements, FB_SPUTTER,
     sputter_station_motion),
    ("pellicle_station", pellicle_station_elements, FB_PELLICLE,
     pellicle_station_motion),
    ("die_attacher", die_attacher_elements, FB_DIEATTACH,
     die_attacher_motion),
    ("wire_bonder", wire_bonder_elements, FB_BOND, wire_bonder_motion),
    ("tester", tester_elements, FB_TEST, tester_motion),
)


def build_fab_model(elements, tex_name=FAB_TEX_NAME):
    return {
        "credit": "Made with Blockbench",
        "parent": "block/block",
        "textures": {
            "0": "unit_operations:block/" + tex_name,
            "particle": "unit_operations:block/" + tex_name,
        },
        "elements": elements,
        "groups": [{"name": "body", "origin": [8, 8, 8], "color": 0,
                    "children": []}] + list(range(len(elements))),
    }


def check_fab_model(name, model, accent_uvs=(), tex_name=FAB_TEX_NAME):
    """第二波模型自检：element/面数/UV/from-to/groups + 强调色 UV 必须出现。"""
    errs = []
    els = model["elements"]
    if not els:
        errs.append("%s：没有 element" % name)
    for e in els:
        fs = e.get("faces") or {}
        if not 1 <= len(fs) <= 6:
            errs.append("%s：%s 面数 %d" % (name, e["name"], len(fs)))
        for k, f in fs.items():
            if max(f["uv"]) > 16:
                errs.append("%s：%s.%s uv 越界 %s"
                            % (name, e["name"], k, f["uv"]))
        if any(a > b for a, b in zip(e["from"], e["to"])):
            errs.append("%s：%s from > to" % (name, e["name"]))
    if model["textures"].get("0") != "unit_operations:block/" + tex_name:
        errs.append("%s：textures.#0 不是 %s" % (name, tex_name))
    if any(isinstance(x, int) and not (0 <= x < len(els))
           for x in model["groups"]):
        errs.append("%s：groups 索引越界" % name)
    text = json.dumps(model, ensure_ascii=False, separators=(",", ":"))
    for uv in accent_uvs:
        needle = "[%d,%d,%d,%d]" % tuple(uv)
        if needle not in text:
            errs.append("%s：找不到强调色 UV %s" % (name, needle))
    return errs


def check_full_cube(name, model):
    """两台竖炉控制器判据：外壳必须填满 0..16 三轴（2026-11-22 用户裁定）。

    * 满断面（x0..16、z0..16）的壳体条带必须从 y=0 连续堆到 y=16，不留缝；
    * 所有 element 的 x/y 落在 0..16，正面件可向 -Z 凸出，但不越过 -1（1px 内）。
    ``check_fab_model`` 管 UV/面/from-to，这里专管「不再是半截柜」这一维。
    """
    errs = []
    bands = [
        e for e in model["elements"]
        if e["from"][0] <= 0 and e["to"][0] >= 16
        and e["from"][2] <= 0 and e["to"][2] >= 16
    ]
    if not bands:
        return ["%s：没有满 16×16 断面的壳体" % name]
    y = 0.0
    for e in sorted(bands, key=lambda e: e["from"][1]):
        if abs(e["from"][1] - y) > 1e-6:
            errs.append("%s：外壳 y=%.3f..%.3f 之间断缝"
                        % (name, y, e["from"][1]))
        y = max(y, e["to"][1])
    if abs(y - 16) > 1e-6:
        errs.append("%s：外壳只到 y=%.3f（要求 16）" % (name, y))
    # 命名 allowlist：控制器是满 16³ 方块，2026-11-22 第二次端口定案后
    #   **没有任何动力端子挂在控制器面外**（应力 / FE 都在基座结构格里）。
    #   留一个空集合：以后若再放宽，必须在这里具名，不能默默越界。
    PORT_OUTSIDE = set()
    for e in model["elements"]:
        lo, hi = e["from"], e["to"]
        if e["name"] in PORT_OUTSIDE:
            continue
        if lo[0] < -1e-6 or hi[0] > 16 + 1e-6:
            errs.append("%s：%s x 越出 0..16" % (name, e["name"]))
        if lo[1] < -1e-6 or hi[1] > 16 + 1e-6:
            errs.append("%s：%s y 越出 0..16" % (name, e["name"]))
        if lo[2] < -1 - 1e-6 or hi[2] > 16 + 1e-6:
            errs.append("%s：%s z 越出 [-1,16]" % (name, e["name"]))
    return errs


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


def update_pickaxe_tag(block_ids):
    """把新工位并入原版 mineable/pickaxe 标签（保持合法、不重复）。"""
    data = {"replace": False, "values": []}
    if os.path.isfile(PICKAXE_TAG):
        with open(PICKAXE_TAG, encoding="utf-8") as fp:
            data = json.load(fp)
    values = data.get("values") or []
    seen = set(values)
    for bid in block_ids:
        full = "unit_operations:" + bid
        if full not in seen:
            values.append(full)
            seen.add(full)
    data["values"] = values
    write_json(PICKAXE_TAG, data)


def build_fab_atlas():
    """写 128x128 芯片链工位图集；返回用色是否全部合规。"""
    atlas = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    ok = True
    print("fab_station_parts.png 图集（128x128，每 tile <= 6 色）：")
    for col, row, label, im in FAB_TILES:
        atlas.paste(im, (col * 16, row * 16))
        n = len(tile_colors(im))
        if n > 6:
            ok = False
        print("  tile(%d,%d) %-6s 用色=%d%s"
              % (col, row, label, n, "  ★超 6 色" if n > 6 else ""))
    tex_path = os.path.join(TEX_DIR, FAB_TEX_NAME + ".png")
    atlas.save(tex_path)
    prev_dir = os.path.join(ROOT, "预览", "芯片链")
    os.makedirs(prev_dir, exist_ok=True)
    prev_path = os.path.join(prev_dir, "_芯片链工位图集.png")
    atlas.resize((512, 512), Image.NEAREST).save(prev_path)
    print("  贴图 -> %s" % os.path.relpath(tex_path, ROOT).replace("\\", "/"))
    return ok, tex_path


def rel_of(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def load_manifest(path):
    try:
        with open(path, encoding="utf-8") as fp:
            return set(json.load(fp).get("files", []))
    except (OSError, ValueError):
        return set()


def write_manifest(path, produced):
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump({"generator": "gen_process_stations.py",
                   "files": sorted(produced)},
                  fp, indent=2, ensure_ascii=False)
        fp.write("\n")


def prune_manifest(old, produced):
    """删掉上次产出、这次不再产出的文件（只在本生成器射程内）。"""
    roots = ("src/main/resources/assets/unit_operations/",
             "src/main/resources/data/unit_operations/loot_table/blocks/")
    removed = []
    for rel in sorted(old - produced):
        if not rel.startswith(roots):
            continue
        p = os.path.join(ROOT, *rel.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            removed.append(rel)
    return removed


def parse_only(argv):
    """``--only id [id ...]``：只重写指定工位（静态 + motion），不碰其余资产。

    为什么需要：本脚本与 ``gen_station_models_v2.py`` 共用 17 个单方块工位的
    产物，后者是 2026-11-21 之后的新真值；无差别跑本脚本会把 v2 的模型刷回
    v1 几何。两台竖炉只属于本脚本 ⇒ 维护它们时用 ``--only``，避免误伤。
    """
    if "--only" not in argv:
        return None
    i = argv.index("--only")
    ids = set(argv[i + 1:])
    if not ids:
        raise SystemExit("--only 后要跟至少一个 block id")
    known = ({seg[0] for seg in FAB_STATIONS} | {seg[0] for seg in STATIONS}
             | {FURNACE_POWER_PORT})
    unknown = ids - known
    if unknown:
        raise SystemExit("--only 里有未知工位：%s" % ", ".join(sorted(unknown)))
    return ids


def main():
    only = parse_only(sys.argv[1:])
    # --tex-only：只重写 fab_station_parts.png，不动任何模型 / blockstate /
    # 物品 / 掉落表 / 旧 process_station_parts.png。贴图清洗波次用；
    # 17 站几何的真值仍由 gen_station_models_v2.py 维护。
    if "--tex-only" in sys.argv[1:]:
        fab_ok, _p = build_fab_atlas()
        if not fab_ok:
            raise SystemExit("有 tile 用色超过 6，请压缩色板")
        print("\nOK（--tex-only）：只重写 fab_station_parts.png")
        return
    for d in (TEX_DIR, MODEL_BLOCK, MODEL_ITEM, BLOCKSTATES, LOOT_DIR):
        os.makedirs(d, exist_ok=True)
    produced = set()

    tiles = [
        (0, 0, "机身", make_body()),
        (1, 0, "显影面板", make_dev_panel()),
        (2, 0, "刻蚀面板", make_etch_panel()),
        (3, 0, "封装面板", make_pkg_panel()),
        (0, 1, "轴", make_shaft()),
        (1, 1, "运行灯", make_lamp()),
        (2, 1, "液面", make_liquid()),
        (3, 1, "等离子", make_plasma()),
        (0, 2, "铜", make_copper()),
        (1, 2, "金", make_gold()),
        (2, 2, "深色橡胶", make_rubber()),
        (3, 2, "亮钢", make_steel()),
        (0, 3, "皮带", make_belt()),
        (1, 3, "飞轮", make_flywheel()),
        (2, 3, "电子束面板", make_ebeam_panel()),
        (3, 3, "FE 端子", make_fe_port()),
    ]

    ok = True
    # 2026-12-30 沉睡资产清理：process_station_parts.png 无运行时引用，已删除；
    # 不再写出该图集与 4x 对照图（fab_station_parts.png 仍由 build_fab_atlas 维护）。
    builders = {
        "develop_station": develop_elements,
        "etch_station": etch_elements,
        "package_station": package_elements,
        "mask_writer": mask_writer_elements,
    }
    errs = []
    print("\n方块模型 / blockstate / 物品模型：")
    for block_id, panel_uv in (() if only is not None else STATIONS):
        model = build_block_model(builders[block_id]())
        errs.extend(check_model_local(block_id, model, panel_uv))
        p1 = write_json(os.path.join(MODEL_BLOCK, block_id + ".json"), model)
        p2 = write_json(os.path.join(BLOCKSTATES, block_id + ".json"),
                        build_blockstate(block_id))
        p3 = write_json(os.path.join(MODEL_ITEM, block_id + ".json"),
                        {"parent": "unit_operations:block/" + block_id})
        for p in (p1, p2, p3):
            produced.add(rel_of(p))
        print("  %-28s %2d 个 element"
              % (os.path.relpath(p1, ROOT).replace("\\", "/"),
                 len(model["elements"])))
        for p in (p2, p3):
            print("  " + os.path.relpath(p, ROOT).replace("\\", "/"))

    # 6 个运动部件：BER 渲染，不写 blockstate / 物品模型
    print("\n运动模型（BER 渲染，不配 blockstate / 物品模型）：")
    for name, els in (() if only is not None else motion_models().items()):
        model = build_block_model(els)
        errs.extend(check_motion_model(name, model))
        p = write_json(os.path.join(MODEL_BLOCK, name + ".json"), model)
        produced.add(rel_of(p))
        print("  %-28s %2d 个 element"
              % (os.path.relpath(p, ROOT).replace("\\", "/"),
                 len(model["elements"])))

    # BER 会转的传动轴：独立模型，不写 blockstate / 物品模型。
    # 2026-11-22：粗轴承圈已删，只留单件轴；--only 也写它（共享模型，必须可复现）。
    shaft_model = build_station_shaft_model()
    p = write_json(os.path.join(MODEL_BLOCK, "station_shaft.json"),
                   shaft_model)
    produced.add(rel_of(p))
    print("  %-28s %2d 个 element"
          % (os.path.relpath(p, ROOT).replace("\\", "/"),
             len(shaft_model["elements"])))
    sh_els = shaft_model["elements"]
    sh_names = {e["name"] for e in sh_els}
    if len(sh_els) != 1 or sh_names != {"shaft"}:
        errs.append("station_shaft：只能有 1 个轴 element（粗轴承圈/螺栓已删）")
    for e in sh_els:
        if len(e["faces"]) != 6:
            errs.append("station_shaft：%s 面数不是 6" % e["name"])
        for k, f in e["faces"].items():
            if max(f["uv"]) > 16:
                errs.append("station_shaft：%s.%s uv 越界"
                            % (e["name"], k))
    if "bearing" in shaft_model["textures"]:
        errs.append("station_shaft：不应再引用 bearing 贴图（粗圈已删）")
    sh = sh_els[0]
    if sh["from"] != [-3, 6, 6] or sh["to"] != [4, 10, 10]:
        errs.append("station_shaft：轴 from/to 不是 -3,6,6 → 4,10,10")

    # ── 第二波：15 个芯片链工位（独立图集，现有 4 站不动） ─────────────
    #  🔸 2026-11-22：两台竖炉控制器改用 furnace_controller_parts 图集。
    #  🔸 2026-12-30 沉睡资产清理：furnace_controller_parts.png 无运行时引用，已删除；
    #     不再写出该图集（--only 模式同样不写）。共用图集 fab_station_parts.png
    #     仍只在全量模式重写。
    fab_ok = True
    if only is None:
        fab_ok, fab_tex_path = build_fab_atlas()
        produced.add(rel_of(fab_tex_path))
    print("\n芯片链工位（静态机体 + blockstate + 物品模型 + 掉落表 + motion）：")
    for block_id, fn, accent, mfn in FAB_STATIONS:
        if only is not None and block_id not in only:
            continue
        tex_name = (FURNACE_TEX_NAME if block_id in FURNACE_STATIONS
                    else FAB_TEX_NAME)
        model = build_fab_model(fn(), tex_name)
        accents = accent if isinstance(accent, (list, tuple)) else [accent]
        errs.extend(check_fab_model(block_id, model, accents, tex_name))
        if block_id in FURNACE_STATIONS:
            errs.extend(check_full_cube(block_id, model))
        if block_id in FURNACE_STATIONS:
            names = {e["name"] for e in model["elements"]}
            # 2026-11-22 第二次端口定案：应力 / FE 都做进基座结构格 ⇒
            # 控制器模型必须有【没有】齿轮箱壳体 port_boss（否则又变成外挂接口）。
            if "port_boss" in names:
                errs.append("%s：控制器不应再有 port_boss（端口已做进基座）" % block_id)
            # 应力轴由基座端口 BER 画，静态模型里不许烘飞轮/轴头。
            for banned in ("flywheel", "flywheel_axle"):
                if banned in names:
                    errs.append("%s：静态模型仍有 %s（应交给基座端口 / station_shaft）"
                                % (block_id, banned))
        p_model = write_json(os.path.join(MODEL_BLOCK, block_id + ".json"),
                             model)
        p_bs = write_json(os.path.join(BLOCKSTATES, block_id + ".json"),
                          build_blockstate(block_id))
        p_item = write_json(os.path.join(MODEL_ITEM, block_id + ".json"),
                            {"parent": "unit_operations:block/" + block_id})
        p_loot = write_json(os.path.join(LOOT_DIR, block_id + ".json"),
                            build_loot_table(block_id))
        motion = build_fab_model(mfn())
        errs.extend(check_fab_model(block_id + "_motion", motion))
        p_motion = write_json(
            os.path.join(MODEL_BLOCK, block_id + "_motion.json"), motion)
        for p in (p_model, p_bs, p_item, p_loot, p_motion):
            produced.add(rel_of(p))
        print("  %-16s 机体 %2d / motion %2d element"
              % (block_id, len(model["elements"]), len(motion["elements"])))

    # 竖炉动力端口（furnace_power_port）—— 独立方块，不配 motion；
    # 与两台炉控制器共用 furnace_controller_parts 图集。
    if only is None or FURNACE_POWER_PORT in only:
        port_elements = furnace_power_port_elements()
        port_model = build_fab_model(port_elements, FURNACE_TEX_NAME)
        errs.extend(check_fab_model(FURNACE_POWER_PORT, port_model,
                                    [FC_FEPORT_BLUE], FURNACE_TEX_NAME))
        port_names = {e["name"] for e in port_model["elements"]}
        if len(port_model["elements"]) > 10:
            errs.append("%s：盒数超过 10（%d）"
                        % (FURNACE_POWER_PORT, len(port_model["elements"])))
        for need in ("port_body", "fe_frame", "fe_plate_blue",
                     "bolt_nw", "bolt_ne", "bolt_sw", "bolt_se"):
            if need not in port_names:
                errs.append("%s：缺 element %s" % (FURNACE_POWER_PORT, need))
        for banned in ("shaft_hole_west", "shaft_hole_east"):
            if banned in port_names:
                errs.append("%s：底座端口不应再有轴孔 %s"
                            % (FURNACE_POWER_PORT, banned))
        p_model = write_json(
            os.path.join(MODEL_BLOCK, FURNACE_POWER_PORT + ".json"), port_model)
        p_bs = write_json(os.path.join(BLOCKSTATES, FURNACE_POWER_PORT + ".json"),
                          build_blockstate(FURNACE_POWER_PORT))
        p_item = write_json(os.path.join(MODEL_ITEM, FURNACE_POWER_PORT + ".json"),
                            {"parent": "unit_operations:block/" + FURNACE_POWER_PORT})
        p_loot = write_json(os.path.join(LOOT_DIR, FURNACE_POWER_PORT + ".json"),
                            build_loot_table(FURNACE_POWER_PORT))
        for p in (p_model, p_bs, p_item, p_loot):
            produced.add(rel_of(p))
        print("  %-16s 机体 %2d element"
              % (FURNACE_POWER_PORT, len(port_model["elements"])))

    if only is None:
        update_pickaxe_tag([seg[0] for seg in FAB_STATIONS] + [FURNACE_POWER_PORT])

    if errs:
        for e in errs:
            print("  ★" + e)
        raise SystemExit("生成器自检失败：%d 条" % len(errs))
    if not ok or not fab_ok:
        raise SystemExit("有 tile 用色超过 6，请压缩色板")

    if only is not None:
        print("\nOK（--only %s）：%d 个文件；清单/其它站未动"
              % (" ".join(sorted(only)), len(produced)))
        return

    # 幂等清单：删掉上次产出、这次不再产出的文件（只在本生成器射程内）
    removed = prune_manifest(load_manifest(MANIFEST), produced)
    write_manifest(MANIFEST, produced)
    if removed:
        print("\n清理上次残留 %d 个：%s"
              % (len(removed), ", ".join(removed)))
    print("  清单 -> %s（%d 个文件）"
          % (os.path.relpath(MANIFEST, ROOT).replace("\\", "/"),
             len(produced)))

    print("\nOK：2 张贴图 / 4 个旧站 + 15 个新站（模型/blockstate/物品）"
          " / 15 个 motion / 15 张掉落表 / 1 个 BER 轴模型")


if __name__ == "__main__":
    main()
