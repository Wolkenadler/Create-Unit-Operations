#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/新一系-太阳能光伏电站-20261229/gen_index.py
    —— 太阳能光伏电站 solar_pv_plant（沙漠高架光伏棚 + 棚下种植 · 9×5×7）
       单文件 HTML 预览 + _plan.md + design.md + summary.json + 渲染图生成器

跑法（工程根目录或任意目录）：
    python 预览/新一系-太阳能光伏电站-20261229/gen_index.py

产物（幂等；重复运行字节一致）：
    预览/新一系-太阳能光伏电站-20261229/index.html              单文件、0 外链、离线可开（设计预览 · 尚未实装）
    预览/新一系-太阳能光伏电站-20261229/_plan.md                层图 / 端口 / 发电曲线 / 棚下加速 / 研究 / 验证清单
    预览/新一系-太阳能光伏电站-20261229/_work/solar_pv_plant/design.md
    预览/新一系-太阳能光伏电站-20261229/_work/solar_pv_plant/out/summary.json
    预览/新一系-太阳能光伏电站-20261229/_work/solar_pv_plant/out/solar_pv_plant_{main,back,front,east,west,north,top,nw}.png
    预览/新一系-太阳能光伏电站-20261229/_work/solar_pv_plant/out/parts/<pid>_3d.png / <pid>_faces.png

只读 src / 工具 / 其它预览；不跑 gradle / 不部署 / 不 commit。
数值来源：交接文件 DESIGN_BRIEF.md（冻结数值）+ 工具/research_tree_data.py（节点 / 研究节点核对）+
         src/main/resources/data/unit_operations/recipe/（样件 item id 核对）+ _shared/kit.py / render.py。
"""
import base64
import collections
import html
import io
import json
import math
import os
import re
import sys
from html.parser import HTMLParser

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SHARED = os.path.join(HERE, "_shared")
if SHARED not in sys.path:
    sys.path.insert(0, SHARED)
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import render as RD  # noqa: E402
import kit  # noqa: E402
import merge_preview as MP  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

MID = "solar_pv_plant"
WORK = os.path.join(HERE, "_work", MID)
OUT = os.path.join(WORK, "out")
PARTS_OUT = os.path.join(OUT, "parts")

DATE = "2026-12-29"
TITLE = "工法 · 新一系 · 太阳能光伏电站（沙漠高架光伏棚 + 棚下种植） solar_pv_plant"
SIZE = (9, 5, 7)  # x0..8 / y0..4 / z0..6，正面朝南 z=6
N_SOLID = 103
N_TOTAL = 315

# ═══════════════════════════════════════════════════════════════════════════
# 冻结数值（DESIGN_BRIEF.md §1）
# ═══════════════════════════════════════════════════════════════════════════
PEAK_FE = 65536            # 正午峰值 FE/t
BUFFER_FE = 262144         # FE 缓冲
MAX_EXTRACT = 65536        # FE 口最大输出 FE/t
DAY_START = 0              # 日出（t=0 → 06:00）
NOON = 6000                # 正午
DAY_END = 12000            # 日落（t=12000 → 18:00）
MIDNIGHT = 18000
FULL_DAY = 24000
DAY_TOTAL_FE = 393216000   # 65,536 × 0.5 × 12,000 FE/日
AVG24_FE = 16384           # 24h 均摊 FE/t
TICKS_TO_EMPTY = BUFFER_FE // MAX_EXTRACT   # 4 刻（正午满缓冲抽空）
CROP_ROLLS = 3
CROP_DENOM = 4096
CROP_MULT = 2


def pv_power(t):
    """世界时间 t（dayTime 任意整数）→ 当前太阳发电量 FE/t。

    0 <= t%24000 < 12000：round(65536 × sin²(π·t / 12000))；否则 0。
    """
    t = int(t) % FULL_DAY
    if t >= DAY_END:
        return 0
    return int(math.floor(PEAK_FE * math.sin(math.pi * t / 12000.0) ** 2 + 0.5))


def mc_clock(t):
    """Minecraft 日钟：t=0 → 06:00，t=6000 → 12:00，t=12000 → 18:00，t=18000 → 00:00。"""
    t = int(t) % FULL_DAY
    hours = (6.0 + t / 1000.0) % 24.0
    hh = int(hours)
    mm = int(round((hours - hh) * 60))
    if mm == 60:
        hh = (hh + 1) % 24
        mm = 0
    return "%02d:%02d" % (hh, mm)


# 关键时间点（t, 备注）
KEY_POINTS = [
    (0, "日出 · P=0"),
    (2000, "1/4 峰值"),
    (3000, "半功率（sin²45°）"),
    (4000, "3/4 峰值（sin²60°）"),
    (5000, "93.3% 峰值（sin²75°）"),
    (6000, "正午峰值（sin²90°）"),
    (7000, "对称回落（93.3%）"),
    (8000, "3/4 峰值"),
    (9000, "半功率"),
    (10000, "1/4 峰值"),
    (11000, "21:00? 否 —— 17:00 临近日落"),
    (12000, "日落 · P=0（夜间开始）"),
    (18000, "午夜 · 夜间 P=0"),
    (24000, "次日日出 · 回到 t=0"),
]

# 5 态（按判定优先级）
STATES = [
    ("UNFORMED", "未成型", "结构未通过成型检测", "P=0；不注入 FE；棚下作物加速不生效"),
    ("OCCLUDED", "遮挡", "任一光伏板格正上方（同一 x,z 整列 y 更高处）存在非空气方块 → 整机 P=0（须露天）", "不注入 FE；终端显示「遮挡」"),
    ("NIGHT", "夜间", "t = dayTime % 24000 ≥ 12000（日落 18:00 → 次日日出 06:00）", "P=0；不注入 FE"),
    ("FE_FULL", "缓冲满", "FE 缓冲已达 262,144 FE（满）", "不注入（光伏功率仍按公式显示）；抽走 FE 后当刻恢复"),
    ("RUNNING", "运行中", "成型 + 露天 + 白天（0 ≤ t < 12000）+ 缓冲有余量 → 注入 min(P(t), 余量)", "P(t) = round(65,536 × sin²(π·t/12000))；正午 P=65,536 时仍显示运行中并标注「正午峰值」"),
]

# 研究节点（建议；DESIGN_BRIEF.md §1）
RESEARCH = dict(
    node="solar_power", zh="太阳能光伏", stage="P3", rank=6, branch="metal",
    cost="16 卡 / 24,000 FE / 150 s",
    prereq=[("fuel_cell_power", "P3 r5", "gas", "氢氧燃料电池发电机组（新一系前置节点 · 待实装）"),
            ("crystal_puller", "P2 r4", "metal", "直拉单晶炉（已实装；单晶硅锭 → 硅片）"),
            ("tier_10um", "P3 r5", "mask", "10μm 制程（已实装；晶圆前道）"),
            ("polisher", "P1 r2", "chem", "抛光机（已实装；硅片 → 抛光硅片）")],
    sample="unit_operations:silicon_wafer（硅片 · 已在 工具/research_tree_data.py 与 recipe 中核对存在）",
    unlock=["机器 solar_pv_plant（9×5×7 · 9×5×7 沙漠高架光伏棚）登记进 MachineSpecs.ALL",
            "中控台 machine_console_solar_pv_plant + 合成配方 craft_machine_console_solar_pv_plant（建议）",
            "3 件专属件 v5s_spv_panel / v5s_spv_panel_end / v5s_spv_trestle",
            "蓝图「太阳能光伏电站蓝图.nbt」+ 手册条目（建议）"],
)

# 火力发电机组（已实装，读 ThermalPowerBalance.java / ThermalPowerSpec.java）
THERMAL = dict(id="thermal_power_unit", zh="火力发电机组", stage="P2 r3", node="thermal_power",
               cost="8 卡 / 8,000 FE / 75 s", size=(13, 9, 6), bbox=702, solid=382, max_power=8192,
               buffer=128000, max_extract=8192)
THERMAL["density_solid"] = THERMAL["max_power"] / THERMAL["solid"]
THERMAL["density_box"] = THERMAL["max_power"] / THERMAL["bbox"]
FUELCELL = dict(id="fuel_cell_plant", zh="氢氧燃料电池发电机组", max_power=16384, buffer=128000, solid=44, bbox=112)

# ═══════════════════════════════════════════════════════════════════════════
# 端口规格（仅 2 个接口：CONTROLLER + FE）
# ═══════════════════════════════════════════════════════════════════════════
PORT_META = {
    "CONTROLLER": dict(role="CONTROLLER", zh="中控台 K", block="machine_console_solar_pv_plant",
                       pos=(0, 0, 6), face="S", face_zh="朝南", tok="K", color="#c77b3a",
                       desc="西南角柱脚 (0,0,6)（立柱 (0,1..2,6) 立于其上）· 太阳能光伏电站中控台（简化终端 GUI：只显示 24h 制时间 + 当前发电量 P(t) FE/t + 内置电池蓄电量（+ 极简状态字），无槽位无罐无进度条；护目镜 / 潜行空手右键可读）"),
    "FE": dict(role="FE", zh="FE 出电", block="machine_fe_port",
               pos=(8, 0, 6), face="E", face_zh="朝东", tok="FE", color="#d9a441",
               desc="东南角柱脚 (8,0,6)（立柱 (8,1..2,6) 立于其上）· 纯输出（maxReceive=0；缓冲 262,144 FE；maxExtract=65,536 FE/t；正午满缓冲 4 刻抽空）"),
}
PORT_ORDER = ["CONTROLLER", "FE"]
ROLE_OF = {k: PORT_META[k]["role"] for k in PORT_ORDER}
PORT_POS = {k: PORT_META[k]["pos"] for k in PORT_ORDER}
FACE_ARROW = {"N": "↑ 北", "E": "→ 东", "S": "↓ 南", "W": "← 西"}
FSTR2L = {"north": "N", "east": "E", "south": "S", "west": "W"}
FIN_ZH = {"porcelain": "暖瓷", "steel": "钢灰", "olive": "橄榄", "graphite": "石墨", "brick": "红砖"}
FACE_SUF = ("N", "E", "S", "W")

# 3 件全新专属件（pid → 方块 id；承托环与两个非接口柱脚都用通用件 dz）
SPECIAL_BLOCK = {
    "spv_panel": "v5s_spv_panel",
    "spv_panel_end": "v5s_spv_panel_end",
    "spv_trestle": "v5s_spv_trestle",
}
SPECIAL_TOKEN = {
    "spv_panel": "pv", "spv_panel_end": "pe", "spv_trestle": "tr",
}
SPECIAL_BOX_ZH = {
    "spv_panel": ["北矮边框（全高 4px，1px 宽）", "南矮边框", "西矮边框", "东矮边框",
                  "内底板（1px，底面贴 y=3 承托环顶）", "玻璃电池板（14×14，顶面 y=3，低于框顶 1px）"],
    "spv_panel_end": ["北矮边框（全高 4px，1px 宽）", "南矮边框", "西矮边框", "东矮边框",
                      "内底板（1px，底面贴 y=3 承托环顶）", "玻璃电池板（14×14，顶面 y=3，低于框顶 1px）"],
    "spv_trestle": ["底法兰（全格 16×16×2 底板，落 y=0 柱脚格上）", "西侧斜撑 / 柱脚加劲", "东侧斜撑", "南侧斜撑", "北侧斜撑",
                    "钢立柱（6×10×6）", "柱帽", "顶托梁（12×12×2）"],
}
SPECIAL_ORDER = ["spv_panel", "spv_panel_end", "spv_trestle"]

# ═══════════════════════════════════════════════════════════════════════════
# 渲染视角
# ═══════════════════════════════════════════════════════════════════════════
VIEWS = [
    ("main", "solar_pv_plant_main.png", 45.0, 26.0, 640, "前右 3/4（东南视角 · az=45° el=26°）",
     "单层水平平顶 63 块光伏板（7 排 × 9 列）· 普通全方块承托环 dz:steel 围成一圈 · 4 根角柱 tr · 柱脚：K 中控台 / FE 口 / 2 个 dz:porcelain 地台"),
    ("back", "solar_pv_plant_back.png", 135.0, 22.0, 640, "前左 3/4（西南视角 · az=135° el=22°）",
     "水平平顶 + 4 根角柱 + 普通全方块承托环 dz:steel；柱脚：dz:porcelain (0,0,0) · K (0,0,6) · dz:porcelain (8,0,0) · FE (8,0,6)"),
    ("front", "solar_pv_plant_front.png", 90.0, 16.0, 560, "正面正视（自南向北 · az=90° el=16°）",
     "最左 K 中控台 (0,0,6) 柱脚 · 最右 FE 出电口 (8,0,6) 柱脚；平顶南缘 + 前排普通全方块承托环 dz:steel + 两根前角柱；棚下大空间通透"),
    ("east", "solar_pv_plant_east.png", 0.0, 18.0, 500, "东端 3/4（az=0° el=18°）",
     "7 排汇流端 pe 东端面（铜母排板 + 电缆格兰头）· 东侧承托环 dz:steel · FE:E 出电口 (8,0,6) + dz:porcelain (8,0,0) 柱脚 + 东侧两根角柱"),
    ("west", "solar_pv_plant_west.png", 180.0, 18.0, 500, "西端 3/4（az=180° el=18°）",
     "平顶板西端铝框 · 西侧纵向檩条 fr · K 中控台 (0,0,6) + dz 底座 (0,0,0) 柱脚 + 西侧两根角柱"),
    ("north", "solar_pv_plant_north.png", 270.0, 18.0, 500, "背面 3/4（az=270° el=18°）",
     "平顶北缘 + 后排普通全方块承托环 dz:steel + 两根后角柱（北面爬梯横档 / 电缆）+ 柱脚 dz:porcelain (8,0,0) / (0,0,0)"),
    ("top", "solar_pv_plant_top.png", 45.0, 55.0, 500, "俯视 3/4（az=45° el=55°）",
     "单层水平平顶：7 排 × 9 列 = 63 块水平光伏板（x=0..7 标准段 pv · x=8 汇流端 pe）· 板间铝框接缝 · 四角柱 + 柱脚底座 / 终端 / 接口"),
    ("nw", "solar_pv_plant_nw.png", 225.0, 24.0, 500, "后左 3/4（az=225° el=24°）",
     "背面（后排承托环 dz:steel + 两根后角柱 + 柱脚 dz:porcelain）+ 西端（西侧承托环 + 两根西角柱 + K 柱脚）"),
]
FACE_ORDER = [("north", "北 · 背面 (-Z)"), ("east", "东 (+X)"), ("south", "南 · 正面 (+Z)"),
              ("west", "西 (-X)"), ("up", "上 (+Y)"), ("down", "下 (-Y)")]

LAYER_INFO = {
    0: ("y=0 · 4 个柱脚格（仅立柱下方：K 中控台 + FE 口 + 2 个 dz:porcelain 地台；其余 59 格全空）",
        "四角柱脚各 1 格：西南 <code>K:S 中控台 (0,0,6)</code> 朝南（外侧 (0,0,7) 在占地外）+ 东南 <code>FE:E 出电口 (8,0,6)</code> 朝东（外侧 (9,0,6) 在占地外）"
        " + 东北 <code>dz:porcelain (8,0,0)</code> 普通地台 + 西北 <code>dz:porcelain (0,0,0)</code> 普通地台；"
        "4 根立柱分别立于这 4 格之上。柱脚底座 <code>dz:porcelain</code> 只在 y=0 这一层（2 格，暖瓷统一饰面）；y=3 承托环为通用全方块 <code>dz:steel</code>（28 格）；其余 59 格全空，dg 0 格。"),
    1: ("y=1 · 4 根角柱底层（4 格：四角 tr 立柱；其余 59 格全空）",
        "4 根高架支架立柱 <code>tr:N</code>：<code>(0,1,0) (8,1,0) (0,1,6) (8,1,6)</code>，每根底法兰坐在 y=0 的柱脚格（dz:porcelain / K / FE / dz:porcelain）顶面上；其余 59 格全空。"),
    2: ("y=2 · 4 根角柱上层（4 格：同 4 根 tr 续段；其余 59 格全空）",
        "4 根立柱 <code>tr:N</code> 续段（共 2 格高；顶托梁顶面在 y=3.0），承托 y=3 的普通全方块承托环 dz:steel 四角。其余 59 格全空。"),
    3: ("y=3 · 普通全方块承托环 dz:steel（28 格：前后两排沿 x 各 9 格 + 左右两列各 5 格，围成一圈矩形承托环；其余 35 格全空）",
        "前后两排沿 x：<code>z=0 (0..8)</code> 与 <code>z=6 (0..8)</code> 各 9 格；左右两列：<code>x=0 (z=1..5)</code> 与 <code>x=8 (z=1..5)</code> 各 5 格；"
        "全部 28 格都是 v5 通用件地台 <code>dz:steel</code>（1 盒 16×16×16 连纹全方块，整圈统一钢灰饰面）；四角落在 4 根立柱顶托梁上，盒顶 y=16（世界 y=4.0）直接托住 y=4 薄板底面（薄板盒底 y=0 贴 y=3 格顶 y=16）。承托环中空 x=1..7 × z=1..5（35 格）全空。"),
    4: ("y=4 · 光敏传感器式薄型光伏板（只占所在格下部 1/4：局部 y 0..4、4px 高；63 格：7 排 × 9 列，56 pv + 7 pe；其余 0 格）",
        "单层水平平顶：7 排（z=0..6）× 9 列（x=0..8）水平光伏板，每排 <code>x=0..7 = pv:N</code>（标准段）+ <code>x=8 = pe:N</code>（汇流端，铜汇流排 / 电缆格兰头朝东）。"
        "每块是 16×16 光敏传感器式薄型平板（只占所在格下部 1/4：y 0..4、4px 高；四边矮边框 + 框内 1px 内底板 + 14×14 玻璃电池板）；板方框边框两两相贴，整片棚顶同一高度（顶面 y=4.25），板间以 1px 铝框接缝区分；全机 dg 0 格。"),
}

# ═══════════════════════════════════════════════════════════════════════════
# 小工具
# ═══════════════════════════════════════════════════════════════════════════
def esc(s):
    return html.escape(str(s), quote=True)


def img_data(im, fmt="JPEG", quality=85, width=None):
    if width and im.width > width:
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    buf = io.BytesIO()
    if fmt.upper() == "JPEG":
        im.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def img_tag(uri, alt, cls=None, lazy=True):
    if uri:
        return "<img src='%s' alt='%s'%s%s>" % (
            uri, esc(alt), (" class='%s'" % cls) if cls else "",
            " loading='lazy' decoding='async'" if lazy else "")
    return "<div class='ph'>缺图：%s</div>" % esc(alt)


def _font(size):
    for fp in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:  # noqa: BLE001
                continue
    return ImageFont.load_default()


def fmt(n):
    return "{:,}".format(int(n))


def norm_token(tok):
    parts = tok.split(":")
    return ":".join([parts[0]] + [s for s in parts[1:] if s not in FACE_SUF])


def token_counts(layout):
    c = collections.Counter()
    for raw in layout.split():
        line = raw.strip()
        if not line or line.startswith("y="):
            continue
        c[norm_token(line)] += 1
    return c


def pretty_tok(tok):
    parts = tok.split(":")
    base = parts[0]
    if base in kit.TOK2PID:
        p = kit.PART[kit.TOK2PID[base]]
        if len(parts) == 1 and p["fins"]:
            return base + ":" + p["base_fin"]
    return tok


def tok_zh(tok):
    parts = tok.split(":")
    base = parts[0]
    if base in kit.TOK2PID:
        p = kit.PART[kit.TOK2PID[base]]
        fin = parts[1] if len(parts) > 1 else None
        return p["zh"] + ("·" + FIN_ZH.get(fin, fin) if fin and p["fins"] else "")
    return base


# ═══════════════════════════════════════════════════════════════════════════
# 渲染：机器视角 / 专属件 3D / 专属件六面贴图
# ═══════════════════════════════════════════════════════════════════════════
def render_views(cells, SP):
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for key, fn, az, el, w, lab, sub in VIEWS:
        im = RD.render_cells(cells, SP, SIZE, az=az, el=el, W=w, margin=0.88)
        im.save(os.path.join(OUT, fn))
        out[key] = (im, lab, sub)
    return out


def faces_sheet(p):
    raw = RD.sp_raw_faces(p)
    T, gap, lab, cols, rows = 96, 8, 20, 3, 2
    W = cols * T + (cols + 1) * gap
    H = rows * (T + lab) + (rows + 1) * gap
    im = Image.new("RGB", (W, H), (17, 22, 27))
    d = ImageDraw.Draw(im)
    font = _font(12)
    for i, (f, labtxt) in enumerate(FACE_ORDER):
        r, c = divmod(i, cols)
        x = gap + c * (T + gap)
        y = gap + r * (T + lab + gap)
        g = raw[f]
        tile = Image.new("RGB", (16, 16))
        px = tile.load()
        for yy in range(16):
            for xx in range(16):
                hx = g[yy][xx]
                px[xx, yy] = (int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16))
        im.paste(tile.resize((T, T), Image.NEAREST), (x, y + lab))
        d.rectangle([x - 1, y + lab - 1, x + T, y + lab + T], outline=(42, 51, 60))
        d.text((x + 2, y + 2), labtxt, fill=(147, 160, 173), font=font)
    return im


def render_special(SP):
    os.makedirs(PARTS_OUT, exist_ok=True)
    res = []
    for p in SP:
        c = {"tok": p["token"], "kind": "special", "pid": p["pid"], "fin": None, "facing": 0, "facing_str": "north"}
        im3 = RD.render_cells({(0, 0, 0): c}, SP, (1, 1, 1), az=45.0, el=26.0, W=320, margin=0.92)
        faces = faces_sheet(p)
        im3.save(os.path.join(PARTS_OUT, p["pid"] + "_3d.png"))
        faces.save(os.path.join(PARTS_OUT, p["pid"] + "_faces.png"))
        res.append({"part": p, "img3d": im3, "faces": faces})
    return res


# ═══════════════════════════════════════════════════════════════════════════
# 层图解析（machine.json layout → 单元格元数据）
# ═══════════════════════════════════════════════════════════════════════════
def cell_meta(tok, SP, SPART):
    kind, val, fin, fac, fstr = RD.tok_kind(tok, SP)
    base = tok.split(":")[0]
    m = {"tok": tok, "base": base, "kind": kind, "cls": "air", "label": "", "sub": ""}
    if kind == "bad":
        raise SystemExit("非法 layout token: %r" % tok)
    if kind == "air":
        return m
    if kind in ("port", "console"):
        key = "CONTROLLER" if kind == "console" else base
        pm = PORT_META[key]
        m.update(cls=("k" if kind == "console" else "port"), portkey=key,
                 label=pm["zh"], sub=pm["block"], fstr=pm["face"], color=pm["color"])
        return m
    if kind == "special":
        p = SPART[val]
        m.update(cls="sp", label=p.get("zh", val), sub=p["pid"], fstr="", special=True)
        return m
    p = kit.PART[val]
    fin_zh = FIN_ZH.get(fin, fin) if p["fins"] else None
    label = p["zh"] + ("·" + fin_zh if fin_zh else "")
    explicit_face = any(s in RD.FACE_LETTER for s in tok.split(":")[1:])
    ef = FSTR2L.get(fstr or "", "") if explicit_face and fstr in FSTR2L else ""
    m.update(cls=("kit-porc" if fin == "porcelain" else "kit-steel"), label=label,
             sub=("通用件 %s" % val), fstr=ef, kit=True)
    return m


# ═══════════════════════════════════════════════════════════════════════════
# SVG 图（全部 XML 合法；不用负号以外的特殊字符）
# ═══════════════════════════════════════════════════════════════════════════
def _arrow(x1, y1, x2, y2, color, w=2.0, head=6):
    ang = math.atan2(y2 - y1, x2 - x1)
    bx = x2 - head * math.cos(ang)
    by = y2 - head * math.sin(ang)
    px = -math.sin(ang) * head * 0.55
    py = math.cos(ang) * head * 0.55
    return ("<line x1='%.1f' y1='%.1f' x2='%.1f' y2='%.1f' stroke='%s' stroke-width='%.1f'/>"
            "<polygon points='%.1f,%.1f %.1f,%.1f %.1f,%.1f' fill='%s'/>"
            % (x1, y1, x2, y2, color, w, x2, y2, bx + px, by + py, bx - px, by - py, color))


def _svg_open(W, H, label):
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' role='img' aria-label='%s'>"
            "<rect x='0' y='0' width='%d' height='%d' rx='10' fill='#11161b'/>" % (W, H, esc(label), W, H))


def _box(S, x, y, w, h, title, subs, col, bg, tsize=13, ssize=10, dash=False):
    S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='9' fill='%s' stroke='%s' stroke-width='1.6'%s/>"
             % (x, y, w, h, bg, col, " stroke-dasharray='5 3'" if dash else ""))
    S.append("<text x='%.1f' y='%d' font-size='%s' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
             % (x + w / 2.0, y + 18, tsize, col, esc(title)))
    for i, s in enumerate(subs):
        S.append("<text x='%.1f' y='%d' font-size='%s' fill='#93a0ad' text-anchor='middle'>%s</text>"
                 % (x + w / 2.0, y + 34 + i * 14, ssize, esc(s)))


def under_canopy_set(layers):
    """棚下开放区：x0..8 × z0..6 × y0..3 中布局为 '.'（空气）的格；以及每列开放层。"""
    cells = []
    open_layers = {}
    for x in range(SIZE[0]):
        for z in range(SIZE[2]):
            ys = [y for y in range(0, 4) if layers[y][z][x] == "."]
            open_layers[(x, z)] = ys
            for y in ys:
                cells.append((x, y, z))
    return cells, open_layers


def svg_plan(layout):
    """全高俯视平面：9×7 网格，按「顶层造型 / 柱脚」分色 + 棚下开放区标注。"""
    layers = RD.parse_grid(layout)
    W, H = 1120, 560
    x0, y0, cw, ch = 150, 86, 95, 56
    S = [_svg_open(W, H, "太阳能光伏电站全高俯视平面图")]
    S.append("<text x='%d' y='30' font-size='15' font-weight='700' fill='#e9edf0'>太阳能光伏电站 solar_pv_plant · 全高俯视平面（北在上 z=0 → 南 z=6；x=0 西 → x=8 东）</text>" % 22)
    S.append("<text x='%d' y='52' font-size='11' fill='#93a0ad'>9×5×7 · 非空气 103/315 = 32.7%% · 水平平顶 63 块光伏板（y=4）· 4 根角柱 · 柱脚 4 格（dz 2 + K + FE）· 棚下开放 212 格 · 2 个接口（K 朝南 · FE 朝东）</text>" % 22)
    for x in range(9):
        S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad' text-anchor='middle'>x=%d%s</text>"
                 % (x0 + x * cw + cw // 2, y0 - 8, x, " 西" if x == 0 else (" 东" if x == 8 else "")))
    for z in range(7):
        lab = {0: "z=0 · 北", 6: "z=6 · 南"}.get(z, "z=%d" % z)
        S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad' text-anchor='end'>%s</text>"
                 % (x0 - 10, y0 + z * ch + 32, lab))
    for z in range(7):
        for x in range(9):
            t0, t1, t3, t4 = layers[0][z][x], layers[1][z][x], layers[3][z][x], layers[4][z][x]
            if t4 in ("pv:N", "pe:N"):
                fill, stroke = "#12304a", "#3f86b8"
                name, sub = ("pe 汇流端" if t4 == "pe:N" else "pv 光伏板"), "平顶 y=4"
            elif t3 == "dz:steel":
                fill, stroke, name, sub = "#1b2a38", "#4a6076", "fr 承托环 dz:steel", "柱顶 y=3 环形框架"
            elif t1 == "tr:N":
                fill, stroke, name, sub = "#2c3238", "#7a8896", "tr 角柱", "y=1..2 · 柱脚 y=0"
            elif t0 == "K:S":
                fill, stroke, name, sub = "#33210f", "#c77b3a", "K 中控台", "柱脚 y=0 · CONTROLLER"
            elif t0 == "FE:E":
                fill, stroke, name, sub = "#33290f", "#d9a441", "FE 出电", "柱脚 y=0 · 纯输出 朝东"
            elif t0.startswith("dz"):
                fill, stroke, name, sub = "#24221c", "#8a7f62", "dz 地台", "柱脚 y=0 · 暖瓷"
            else:
                fill, stroke, name, sub = "#12261a", "#2f6f45", "作物区", "y=0..3 通透"
            S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='6' fill='%s' stroke='%s' stroke-width='1.2'/>"
                     % (x0 + x * cw, y0 + z * ch, cw - 3, ch - 3, fill, stroke))
            S.append("<text x='%d' y='%d' font-size='11' font-weight='700' fill='#e9edf0' text-anchor='middle'>%s</text>"
                     % (x0 + x * cw + cw // 2 - 1, y0 + z * ch + 24, esc(name)))
            S.append("<text x='%d' y='%d' font-size='9' fill='#93a0ad' text-anchor='middle'>%s</text>"
                     % (x0 + x * cw + cw // 2 - 1, y0 + z * ch + 40, esc(sub)))
    ly = y0 + 7 * ch + 20
    legend = [("#12304a", "#3f86b8", "水平平顶光伏板 pv / pe（y=4 · 63 格：x=0..7 pv · x=8 pe）"),
              ("#1b2a38", "#4a6076", "普通全方块承托环 dz:steel（y=3 · 28 格：前后两榀各 9 + 左右两列各 5）"),
              ("#2c3238", "#7a8896", "高架支架角柱 tr（仅 4 根：(0,0) (8,0) (0,6) (8,6) · y=1..2）"),
              ("#12261a", "#2f6f45", "棚下开放区空气格（212 格：y=0 59 / y=1 59 / y=2 59 / y=3 35）"),
              ("#33210f", "#c77b3a", "中控台 K (0,0,6) 朝南（西南角柱脚）"),
              ("#33290f", "#d9a441", "FE 出电口 (8,0,6) 朝东（东南角柱脚）"),
              ("#24221c", "#8a7f62", "地台 dz:porcelain（仅 y=0 · 2 格 · 西北 (0,0,0) / 东北 (8,0,0) 柱脚）")]
    lx = 30
    for fill, stroke, txt in legend:
        S.append("<rect x='%d' y='%d' width='13' height='13' rx='3' fill='%s' stroke='%s'/>" % (lx, ly, fill, stroke))
        S.append("<text x='%d' y='%d' font-size='10.5' fill='#93a0ad'>%s</text>" % (lx + 18, ly + 11, esc(txt)))
        ly += 20
        if ly > H - 30:
            ly = y0 + 7 * ch + 20
            lx += 560
    return "".join(S) + "</svg>"


def svg_curve():
    """日间发电曲线：P(t) = round(65536 × sin²(πt/12000))，0 ≤ t < 12000；夜间 0。"""
    W, H = 1120, 480
    L, R, T, B = 86, 1080, 118, 384
    S = [_svg_open(W, H, "太阳能光伏电站日间发电曲线 sin²")]
    S.append("<text x='22' y='26' font-size='15' font-weight='700' fill='#e9edf0'>日间发电曲线 · P(t) = round(65,536 × sin²(π·t / 12000)) FE/t（0 ≤ t &lt; 12000）；12000 ≤ t &lt; 24000 → P = 0</text>")
    S.append("<text x='22' y='48' font-size='11' fill='#93a0ad'>横轴：世界时间 t = dayTime % 24000（刻度下注明 Minecraft 日钟：t=0 → 06:00 日出 · t=6000 → 12:00 正午 · t=12000 → 18:00 日落 · t=18000 → 00:00 午夜）</text>")

    def X(t):
        return L + (R - L) * (t / 24000.0)

    def Y(p):
        return B - (B - T) * (p / float(PEAK_FE))

    # 夜间背景
    S.append("<rect x='%.1f' y='%d' width='%.1f' height='%d' fill='#0c1016'/>" % (X(12000), T, X(24000) - X(12000), B - T))
    S.append("<text x='%.1f' y='%d' font-size='12' fill='#5d6b7a' text-anchor='middle'>夜间 · P = 0（缓冲只出不进）</text>" % ((X(12000) + X(24000)) / 2, T + 28))
    # 网格 + y 刻度
    for v in (0, 16384, 32768, 49152, 65536):
        y = Y(v)
        S.append("<line x1='%d' y1='%.1f' x2='%d' y2='%.1f' stroke='#2a333c' stroke-width='1'%s/>"
                 % (L, y, R, y, " stroke-dasharray='4 4'" if v else ""))
        S.append("<text x='%d' y='%.1f' font-size='11' fill='#93a0ad' text-anchor='end'>%s</text>" % (L - 8, y + 4, fmt(v)))
    S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad'>FE/t</text>" % (36, T - 12))
    # x 刻度
    ticks = [0, 3000, 4000, 5000, 6000, 9000, 12000, 18000, 24000]
    for t in ticks:
        x = X(t)
        S.append("<line x1='%.1f' y1='%d' x2='%.1f' y2='%d' stroke='#2a333c' stroke-width='1'/>" % (x, B, x, B + 5))
        S.append("<text x='%.1f' y='%d' font-size='10.5' fill='#93a0ad' text-anchor='middle'>t=%s</text>" % (x, B + 20, fmt(t)))
        S.append("<text x='%.1f' y='%d' font-size='10' fill='#5d6b7a' text-anchor='middle'>%s</text>" % (x, B + 34, mc_clock(t)))
    # 曲线 + 填充
    pts = [(t, pv_power(t)) for t in range(0, 12001, 100)]
    d = "M %.1f %.1f " % (X(0), Y(0)) + " ".join("L %.1f %.1f" % (X(t), Y(p)) for t, p in pts) + " L %.1f %.1f" % (X(12000), Y(0))
    S.append("<path d='%s Z' fill='rgba(63,134,184,0.18)' stroke='none'/>" % d)
    S.append("<path d='%s' fill='none' stroke='#6fb3c9' stroke-width='2.4'/>" % d)
    # 关键点标记（值在上、日钟在下）
    for t, note in KEY_POINTS:
        if t in (0, 12000, 18000, 24000, 11000):
            continue
        p = pv_power(t)
        x, y = X(t), Y(p)
        S.append("<circle cx='%.1f' cy='%.1f' r='4' fill='#d9a441' stroke='#11161b' stroke-width='1.5'/>" % (x, y))
        if t == 6000:
            S.append("<text x='%.1f' y='%.1f' font-size='11.5' font-weight='700' fill='#ffd29a' text-anchor='start'>65,536 · 正午峰值（12:00）</text>" % (x + 12, y + 40))
        else:
            S.append("<text x='%.1f' y='%.1f' font-size='11' font-weight='700' fill='#ffd29a' text-anchor='middle'>%s</text>" % (x, y - 22, fmt(p)))
            S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#93a0ad' text-anchor='middle'>%s</text>" % (x, y - 9, esc(mc_clock(t))))
    # 注释
    S.append("<text x='%d' y='%d' font-size='11' fill='#7fc98a'>曲线下面积 = 65,536 × 0.5 × 12,000 = 393,216,000 FE/日（≈ 3.93 亿）</text>" % (L + 4, B + 56))
    S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad'>24h 均摊 = 393,216,000 ÷ 24,000 = 16,384 FE/t（= 火电 8,192 的 2×，燃料电池峰值 16,384 的 1×）</text>" % (L + 4, B + 74))
    S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad'>对称性：P(3000)=P(9000)=32,768 · P(4000)=P(8000)=49,152 · P(5000)=P(7000)=%s</text>" % (L + 4, B + 92, fmt(pv_power(5000))))
    return "".join(S) + "</svg>"


def svg_crop(layout):
    """棚下区域俯视示意：x=0..8 × z=0..6，标注各列开放层数、四角柱脚与中央种植床。"""
    layers = RD.parse_grid(layout)
    under, open_layers = under_canopy_set(layers)
    W, H = 1280, 500
    x0, y0, cw, ch = 56, 80, 82, 46
    S = [_svg_open(W, H, "棚下种植区俯视示意")]
    S.append("<text x='22' y='28' font-size='15' font-weight='700' fill='#e9edf0'>棚下开放区俯视示意（平顶正下方 x=0..8 × z=0..6 · y=0..3 共 %d 个空气格）</text>" % len(under))
    S.append("<text x='22' y='50' font-size='11' fill='#93a0ad'>绿色 = 布局中为「.」的棚下空气格（可种作物）；棕 = 柱脚普通地台 dz:porcelain（2 格，y=0）；黄 = 柱脚终端 / 接口（各 1 格，y=0）；虚线框 = 中央种植床 x=1..7 × z=1..5（35 列 · y=0..3 四层完全通透）</text>")
    for x in range(9):
        S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad' text-anchor='middle'>x=%d</text>" % (x0 + x * cw + cw // 2, y0 - 8, x))
    for z in range(7):
        S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad' text-anchor='end'>z=%d%s</text>"
                 % (x0 - 8, y0 + z * ch + 27, z, " 南" if z == 6 else (" 北" if z == 0 else "")))
        for x in range(9):
            ys = open_layers[(x, z)]
            t0, t3 = layers[0][z][x], layers[3][z][x]
            if t0 == "K:S":
                fill, stroke, t1s, t2 = "#33210f", "#c77b3a", "K 中控台", "柱脚 y=0"
            elif t0 == "FE:E":
                fill, stroke, t1s, t2 = "#33290f", "#d9a441", "FE 出电口", "柱脚 y=0"
            elif t0.startswith("dz"):
                fill, stroke, t1s, t2 = "#24221c", "#8a7f62", "dz 地台", "柱脚 y=0"
            elif len(ys) >= 4:
                fill, stroke, t1s, t2 = "#173a24", "#3f8a58", "作物区", "y=0..3 通透"
            elif len(ys) >= 3:
                fill, stroke, t1s, t2 = "#16301f", "#357a4c", "作物区", "y=0..2·梁下"
            else:
                fill, stroke, t1s, t2 = "#1b2a20", "#2f6f45", "空气", "y=0..%d" % (len(ys) - 1)
            S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='6' fill='%s' stroke='%s' stroke-width='1.3'/>"
                     % (x0 + x * cw, y0 + z * ch, cw - 3, ch - 3, fill, stroke))
            S.append("<text x='%d' y='%d' font-size='10.5' font-weight='700' fill='#e9edf0' text-anchor='middle'>%s</text>"
                     % (x0 + x * cw + cw // 2 - 1, y0 + z * ch + 18, esc(t1s)))
            S.append("<text x='%d' y='%d' font-size='9' fill='#93a0ad' text-anchor='middle'>%s</text>"
                     % (x0 + x * cw + cw // 2 - 1, y0 + z * ch + 32, esc(t2)))
    # 中央种植床虚线框（x=1..7 × z=1..5）
    S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='8' fill='none' stroke='#ffd29a' stroke-width='2' stroke-dasharray='7 4'/>"
             % (x0 + 1 * cw - 2, y0 + 1 * ch - 2, 7 * cw + 2, 5 * ch + 1))
    S.append("<text x='%d' y='%d' font-size='12' font-weight='700' fill='#ffd29a'>中央种植床 7×5 = 35 列（x=1..7 × z=1..5）· y=0..3 四层完全通透（140 格）</text>" % (x0 + 6, y0 + 7 * ch + 14))
    # 右侧说明
    rx = x0 + 9 * cw + 22
    n0 = sum(1 for _, y, _ in under if y == 0)
    n1 = sum(1 for _, y, _ in under if y == 1)
    n2 = sum(1 for _, y, _ in under if y == 2)
    n3 = sum(1 for _, y, _ in under if y == 3)
    notes = [
        ("每 tick 追加判定", ["棚下开放区 = x 0..8 × z 0..6 × y 0..3", "中布局为「.」的格：%d 格" % len(under),
                              "（y=0：%d / y=1：%d / y=2：%d / y=3：%d）" % (n0, n1, n2, n3)]),
        ("未成熟作物", ["CropBlock / StemBlock / NetherWartBlock", "等作物类；成熟 / 非作物跳过；", "机器未成型不生效"]),
        ("加速规则", ["每株未成熟作物每 tick 以 3 / 4096 概率", "追加调用一次 state.randomTick（level, pos, random）",
                      "= 16³ 子区块随机刻概率（3 / 4096）⇒ 生长 ×2"]),
        ("常量（待拍板可调）", ["CROP_GROWTH_EXTRA_ROLLS = 3", "CROP_GROWTH_EXTRA_DENOM = 4096", "CROP_GROWTH_MULT = 2"]),
        ("边排说明", ["y=3 环形框架（前后两榀 + 左右檩条）下方仍开放：", "边排空气格 y=0..2（3 层）；", "中央 x=1..7 × z=1..5 四层全通透。"]),
    ]
    ny = 82
    for title, lines in notes:
        S.append("<text x='%d' y='%d' font-size='12' font-weight='700' fill='#d9a441'>%s</text>" % (rx, ny, esc(title)))
        ny += 16
        for ln in lines:
            S.append("<text x='%d' y='%d' font-size='10.5' fill='#93a0ad'>%s</text>" % (rx, ny, esc(ln)))
            ny += 14
        ny += 7
    return "".join(S) + "</svg>"


def svg_gui():
    """终端 GUI 示意（简化版）：24h 制时间 + 当前发电量 + 内置电池蓄电量（+ 极简状态字）；无槽位 / 罐 / 应力条。"""
    W, H = 1120, 384
    S = [_svg_open(W, H, "太阳能光伏电站中控台终端 GUI 示意（简化版）")]
    S.append("<text x='22' y='28' font-size='15' font-weight='700' fill='#e9edf0'>中控台终端 GUI 示意（machine_console_solar_pv_plant · 简化版：24h 制时间 + 当前发电量 FE/t + 内置电池蓄电量 [+ 极简状态字]）</text>")
    S.append("<text x='22' y='50' font-size='11' fill='#93a0ad'>面板 180×108 单面板（下图 2× 放大）· 无物品槽 / 无流体罐 / 无应力条 / 无燃料 / 无日间进度条 · 示例 t = 6000（12:00 正午峰值）</text>")
    # ── 左侧 GUI 面板（180×108 逻辑 px × 2）
    gx, gy, gw, gh = 40, 70, 360, 216
    S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='6' fill='#0d1218'/>" % (gx, gy, gw, gh))
    S.append("<rect x='%d' y='%d' width='%d' height='%d' fill='#16202a'/>" % (gx + 4, gy + 4, gw - 8, gh - 8))
    # 标题条 (2,2) 176×14
    S.append("<rect x='%d' y='%d' width='%d' height='28' fill='#12304a'/>" % (gx + 4, gy + 4, gw - 8))
    S.append("<rect x='%d' y='%d' width='%d' height='2' fill='#3f86b8'/>" % (gx + 4, gy + 32, gw - 8))
    S.append("<text x='%d' y='%d' font-size='14' font-weight='700' fill='#e7f1f5' text-anchor='middle'>太阳能光伏电站  中控台</text>" % (gx + gw // 2, gy + 23))
    # 24h 制时间（无标签）(8,21) 1.8× 粗体
    S.append("<text x='%d' y='%d' font-size='30' font-weight='700' fill='#a8d2e2'>12:00</text>" % (gx + 16, gy + 70))
    # 当前发电量 (8,41) 标签 · 读数 (8,48) 2.2× 粗体 + FE/t
    S.append("<text x='%d' y='%d' font-size='13' fill='#93a0ad'>当前发电量</text>" % (gx + 16, gy + 95))
    S.append("<text x='%d' y='%d' font-size='34' font-weight='700' fill='#a8d2e2'>65,536</text>" % (gx + 16, gy + 131))
    S.append("<text x='%d' y='%d' font-size='15' fill='#6fb3c9'>FE/t</text>" % (gx + 158, gy + 131))
    # 内置电池蓄电量 (8,72) 标签 + 右对齐数值 + 细电量条 (8,82) 164×7
    S.append("<text x='%d' y='%d' font-size='13' fill='#93a0ad'>内置电池</text>" % (gx + 16, gy + 156))
    S.append("<text x='%d' y='%d' font-size='13' fill='#e7f1f5' text-anchor='end'>196,608 / 262,144 FE</text>" % (gx + gw - 16, gy + 156))
    S.append("<rect x='%d' y='%d' width='%d' height='14' fill='#0a0f14'/>" % (gx + 16, gy + 164, 328))
    S.append("<rect x='%d' y='%d' width='%d' height='10' fill='#d9a441'/>" % (gx + 18, gy + 166, 246))
    S.append("<rect x='%d' y='%d' width='%d' height='2' fill='#ffd29a'/>" % (gx + 18, gy + 166, 246))
    # 极简状态字 (8,93) 164×11
    S.append("<rect x='%d' y='%d' width='%d' height='22' fill='#0a0f14'/>" % (gx + 16, gy + 186, 328))
    S.append("<rect x='%d' y='%d' width='10' height='10' fill='#0d1218'/>" % (gx + 22, gy + 192))
    S.append("<rect x='%d' y='%d' width='6' height='6' fill='#ffd29a'/>" % (gx + 24, gy + 194))
    S.append("<text x='%d' y='%d' font-size='12' fill='#ffd29a'>运行中 · 正午峰值</text>" % (gx + 38, gy + 203))
    S.append("<text x='%d' y='%d' font-size='10.5' fill='#627384'>180×108 单面板 · 无物品栏 / 无槽位</text>" % (gx + 4, gy + gh + 16))
    # ── 右侧说明
    rx, ry = 436, 82
    S.append("<text x='%d' y='%d' font-size='13' font-weight='700' fill='#d9a441'>简化版：三个读数（+ 可选极简状态字）</text>" % (rx, ry))
    ry += 22
    items = [
        "① 24h 制时间：直接显示（如 11:00 / 12:00；t = dayTime % 24000 → 06:00 + t/1000 小时），无标签文字",
        "② 当前发电量：P(t) = round(65,536 × sin²(π·t/12000)) FE/t（0 ≤ t < 12000；夜间 0）· 大号读数",
        "③ 内置电池蓄电量：FE 缓冲存量 / 262,144（如 196,608 / 262,144 FE）+ 细琥珀色电量条",
        "极简状态字（可选）：LED + 运行中 / 遮挡 / 夜间 / 缓冲满 / 未成型（正午标「正午峰值」）",
        "样张：08:00 → 16,384 · 11:00 → 61,146 · 12:00 → 65,536（峰值）· 18:00 / 夜间 → 0 · 遮挡 → 0",
        "没有：物品槽 / 流体罐 / 应力条 / 燃料 / 日间进度条 / 多状态列表 / 配平说明",
        "护目镜（IHaveGoggleInformation）与潜行空手右键：同三项读数 + 状态",
        "详细像素级样张（1× / 2× / 3×）：预览/太阳能光伏电站GUI-20261229/index.html",
    ]
    for it in items:
        S.append("<text x='%d' y='%d' font-size='11.5' fill='#c7d2dc'>· %s</text>" % (rx, ry, esc(it)))
        ry += 19
    ry += 12
    S.append("<text x='%d' y='%d' font-size='12' font-weight='700' fill='#d9a441'>5 态（仅决定极简状态字；大读数始终按 P(t) 公式，未成型 / 遮挡 / 夜间 显示 0）</text>" % (rx, ry))
    ry += 20
    gui_states = [
        ("未成型", "#e08b5a", "P = 0 · 不注入 FE · 作物加速不生效"),
        ("遮挡", "#d9a441", "任一光伏板格正上方同列 y 更高处有方块 → 整机 P = 0"),
        ("夜间", "#6fb3c9", "t ≥ 12000（18:00 → 06:00）→ P = 0"),
        ("缓冲满", "#d9a441", "内置电池 262,144 已满 → 不注入；大读数仍照显 P(t)"),
        ("运行中（正午：运行中 · 正午峰值）", "#7fc98a", "成型 + 露天 + 白天 + 缓冲有余量 → 注入 min(P, 余量)"),
    ]
    for name, col, desc in gui_states:
        S.append("<text x='%d' y='%d' font-size='11' font-weight='700' fill='%s'>%s</text>" % (rx, ry, col, esc(name)))
        S.append("<text x='%d' y='%d' font-size='10.5' fill='#93a0ad'>— %s</text>" % (rx + 190, ry, esc(desc)))
        ry += 17
    return "".join(S) + "</svg>"


def svg_state():
    """5 态判定流程。"""
    W, H = 1120, 230
    S = [_svg_open(W, H, "太阳能光伏电站状态判定流程")]
    S.append("<text x='22' y='28' font-size='15' font-weight='700' fill='#e9edf0'>每刻状态判定（优先级从高到低 · 5 态）</text>")
    items = [
        ("1 未成型", ["结构未通过成型检测", "P = 0 · 不加速作物"], "#8a5a2a", "#2c1d10"),
        ("2 遮挡", ["任一板格正上方同列 y 更高处", "存在非空气 → 整机 P = 0（须露天）"], "#b06a2a", "#2e1c10"),
        ("3 夜间", ["t = dayTime % 24000 ≥ 12000", "P = 0（18:00 → 06:00）"], "#3a5a7a", "#101c2a"),
        ("4 缓冲满", ["FE 缓冲 = 262,144 FE", "不注入；抽走后当刻恢复"], "#7a6a2a", "#241f10"),
        ("5 运行中", ["成型 + 露天 + 白天 + 有余量", "注入 min(P(t), 余量)；正午标「正午峰值」"], "#2f6f45", "#12241c"),
    ]
    x = 24
    for i, (title, subs, col, bg) in enumerate(items):
        _box(S, x, 56, 198, 120, title, subs, col, bg, tsize=14, ssize=10)
        if i < 4:
            S.append(_arrow(x + 198, 116, x + 214, 116, "#6b7a89", w=2))
        x += 216
    S.append("<text x='24' y='200' font-size='11.5' fill='#93a0ad'>判定顺序：未成型 → 遮挡 → 夜间 → 缓冲满 → 运行中；前四条任一命中即停发（P 仍按太阳公式显示，仅不注入）。</text>")
    S.append("<text x='24' y='218' font-size='11.5' fill='#93a0ad'>遮挡判定：对每个光伏板格 (x,y,z)，若世界中 (x, y' &gt; y, z) 存在非空气方块 → OCCLUDED；光伏板上方不得压任何方块（须露天）。</text>")
    return "".join(S) + "</svg>"


def svg_research_local():
    W, H = 1120, 240
    S = [_svg_open(W, H, "研究树局部 solar_power")]
    S.append("<text x='22' y='28' font-size='15' font-weight='700' fill='#e9edf0'>研究树局部：4 个前置 → solar_power（P3 · r6 · metal · 16 卡 / 24,000 FE / 150 s）→ 太阳能光伏电站</text>")
    pre = [("fuel_cell_power", "P3 r5 · gas", "氢氧燃料电池（待实装）"),
           ("crystal_puller", "P2 r4 · metal", "直拉单晶炉（已实装）"),
           ("tier_10um", "P3 r5 · mask", "10μm 制程（已实装）"),
           ("polisher", "P1 r2 · chem", "抛光机（已实装）")]
    for i, (nid, st, desc) in enumerate(pre):
        y = 52 + i * 40
        _box(S, 24, y, 330, 34, nid + " · " + st, [], "#6fb3c9", "#12202a", tsize=12, ssize=9)
        S.append("<text x='%d' y='%d' font-size='10' fill='#93a0ad'>%s</text>" % (366, y + 22, esc(desc)))
        S.append(_arrow(456, y + 17, 560, 122, "#6b7a89", w=1.6, head=5))
    _box(S, 566, 74, 260, 96, "solar_power ★", ["P3 · rank 6 · metal", "16 卡 / 24,000 FE / 150 s", "样件 unit_operations:silicon_wafer"], "#d9a441", "#2c2410", tsize=15, ssize=11)
    S.append(_arrow(826, 122, 900, 122, "#d9a441", w=2.4, head=7))
    _box(S, 906, 74, 190, 96, "solar_pv_plant", ["9×5×7 太阳能光伏电站", "中控台 + 3 件 v5s_spv_*"], "#7fc98a", "#12241c", tsize=14, ssize=10)
    return "".join(S) + "</svg>"


# ═══════════════════════════════════════════════════════════════════════════
# 表格 / 层图
# ═══════════════════════════════════════════════════════════════════════════
def layer_table(layers, y, cellfn):
    T = ["<div class='layerwrap'><table class='lgrid'>"]
    T.append("<tr><th class='rowh'>z \\ x</th>" + "".join(
        "<th>x=%d%s</th>" % (x, " 西" if x == 0 else (" 东" if x == 8 else "")) for x in range(9)) + "</tr>")
    for z in range(7):
        row = layers[y][z]
        zl = {0: "z=0 · 北/后", 6: "z=6 · 南/前"}.get(z, "z=%d" % z)
        T.append("<tr><th class='rowh'>%s</th>" % zl)
        for x in range(9):
            m = cellfn(row[x])
            if m["kind"] == "air":
                T.append("<td><div class='cell air'>空气</div></td>")
                continue
            face = ""
            if m.get("fstr"):
                face = "<span class='fc'>%s</span>" % esc(FACE_ARROW.get(m["fstr"], m["fstr"]))
            T.append("<td><div class='cell %s' title='%s'><span class='tk'>%s</span><span class='zn'>%s</span>%s</div></td>"
                     % (m["cls"], esc(m["label"] + " · " + m["tok"]), esc(m["tok"]), esc(m["label"]), face))
        T.append("</tr>")
    T.append("</table></div>")
    return "".join(T)


def build_material_table(machine, report):
    st = report["stats"]
    tc = token_counts(machine.get("layout", ""))
    rows = []
    sp_zh = {"pv": "光伏板·标准段（spv_panel）", "pe": "光伏板·汇流端（spv_panel_end）",
             "tr": "高架支架/角柱（spv_trestle）"}
    # dz:porcelain（y=0 柱脚 2 格）与 dz:steel（y=3 承托环 28 格）走通用件行（tok_zh）
    port_zh = {"K": "中控台 K（CONTROLLER）", "FE": "FE 出电口（FE）"}
    for tok, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0])):
        if tok == ".":
            continue
        base = tok.split(":")[0]
        if base in kit.TOK2PID:
            zh = tok_zh(pretty_tok(tok))
            cls = "通用件"
        elif base in port_zh:
            zh = port_zh[base]
            cls = "端口 / 中控"
        elif base in sp_zh:
            zh = sp_zh[base]
            cls = "专属件（全新 3 件）"
        else:
            zh = base
            cls = "其它"
        rows.append((tok, zh, cls, n))
    R = ["<div class='rwrap'><table class='rtab' style='min-width:560px'>"
         "<tr><th>layout token</th><th>名称</th><th>类别</th><th>格数</th></tr>"]
    for tok, zh, cls, n in rows:
        R.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td class='num'>%d</td></tr>" % (esc(tok), esc(zh), cls, n))
    R.append("<tr><td colspan='3'><b>合计（含中控台 ×1 + FE 口 ×1）</b></td><td class='num'><b>%d</b></td></tr>" % st["n_solid"])
    R.append("</table></div>")
    return "".join(R)


def build_power_table():
    rows = []
    for t, note in KEY_POINTS:
        if t == 11000:
            continue
        p = pv_power(t)
        ratio = p / float(PEAK_FE)
        rows.append((t, mc_clock(t), "%.4f" % ratio, p, note))
    S = ["<div class='rwrap'><table class='rtab' style='min-width:760px'>"
         "<tr><th>t = dayTime % 24000</th><th>Minecraft 日钟</th><th>sin²(π·t/12000)</th><th>P(t) FE/t</th><th>说明</th></tr>"]
    for t, ck, ratio, p, note in rows:
        hl = " style='background:rgba(217,164,65,.10)'" if t == 6000 else ""
        S.append("<tr%s><td class='num'><code>%s</code></td><td class='num'>%s</td><td class='num'>%s</td><td class='num'><b>%s</b></td><td>%s</td></tr>"
                 % (hl, fmt(t), ck, ratio, fmt(p), esc(note)))
    S.append("</table></div>")
    return "".join(S)


def build_compare_table():
    rows = [
        ("状态", "已实装（src/main/java/.../ThermalPowerSpec.java）", "设计预览 · 尚未实装（本套件）"),
        ("研究节点", "thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s", "solar_power · P3 r6 · metal · 16 卡 / 24,000 FE / 150 s（建议）"),
        ("尺寸（宽×高×深）", "13×9×6（x0..12 / y0..8 / z0..5）", "9×5×7（x0..8 / y0..4 / z0..6）· 4 角柱水平平顶光伏棚"),
        ("包围盒格 / 非空气", "702 / 382", "%d / %d（非空气 %.1f%% / 空气 %d；柱脚地台 dz:porcelain 仅 y=0 2 格、承托环 dz:steel 全方块 y=3 28 格、dg 0 格）" % (N_TOTAL, N_SOLID, 100.0 * N_SOLID / N_TOTAL, N_TOTAL - N_SOLID)),
        ("专属件", "v5s_tpu_* 12 件（库 14）", "v5s_spv_* 3 件（panel / panel_end / trestle，光敏传感器式下 1/4 薄板；承托环与柱脚用 v5 通用全方块 dz）"),
        ("端口", "4：CONTROLLER / ITEM_IN / FLUID_IN / FE", "2：CONTROLLER (0,0,6) + FE (8,0,6)（都在 y=0 柱脚格；无应力 / 无气 / 无液 / 无物品口）"),
        ("输入", "物品燃料 + 液体燃料 + 水（起烧扣 ceil(b/8) mB）", "无（只靠太阳；不需要任何燃料 / 水 / 应力）"),
        ("发电口径", "E = round(64,000 × (b/1600)^1.2)，S=128，d = max(1, round(b/128))，额定封顶 8,192 FE/t", "P(t) = round(65,536 × sin²(π·t/12000)) FE/t（0 ≤ t < 12000）；夜间 0"),
        ("额定满功率", "8,192 FE/t（封顶）", "峰值 65,536 FE/t（正午 12:00）= 8× 火电 8,192 = 4× 燃料电池 16,384"),
        ("日发电 / 均摊", "按燃料逐批（无日周期）", "≈ 393,216,000 FE/日（65,536 × 0.5 × 12,000）；24h 均摊 16,384 FE/t"),
        ("内部 FE 缓冲", "128,000 FE（满功率 15.6 刻）", "262,144 FE（只出不进；正午满功率 4 刻抽空）"),
        ("FE 端口", "machine_fe_port 朝东 (12,0,2)，maxExtract 8,192", "machine_fe_port 朝东 (8,0,6)（东南角柱脚），maxExtract 65,536、maxReceive=0"),
        ("其他条件", "无应力、无气体口", "须露天（任一板格正上方有方块 → 遮挡 P=0）；成型后棚下 212 格作物 ×2 加速"),
        ("占地功率密度（峰值）", "8,192 ÷ 382 = %.2f FE/t/格（包围盒 %.2f）" % (THERMAL["density_solid"], THERMAL["density_box"]),
         "65,536 ÷ %d = %.2f FE/t/格（包围盒 %.2f）；按 24h 均摊 16,384 计 %.2f / %.2f" % (
             N_SOLID, PEAK_FE / N_SOLID, PEAK_FE / N_TOTAL, AVG24_FE / N_SOLID, AVG24_FE / N_TOTAL)),
        ("清洁度", "耗水 + 排烟", "零消耗、零排放；白天发电 + 棚下遮阴种植"),
        ("定位", "前期到中期主力：吃料便宜、搭好就烧", "后期（P3 r6）高峰值清洁电源 + 农业复合（agrivoltaics）"),
    ]
    T = ["<div class='rwrap'><table class='rtab' style='min-width:900px'>"
         "<tr><th>对比项</th><th>① 火力发电机组 <code>thermal_power_unit</code></th><th>② 太阳能光伏电站 <code>solar_pv_plant</code></th></tr>"]
    for a, b, c in rows:
        T.append("<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (esc(a), b, c))
    T.append("</table></div>")
    return "".join(T)


def build_states_table():
    S = ["<div class='rwrap'><table class='rtab' style='min-width:820px'>"
         "<tr><th>优先级</th><th>状态</th><th>中文</th><th>触发条件</th><th>行为 / 终端显示</th></tr>"]
    for i, (code, zh_s, cond, act) in enumerate(STATES):
        S.append("<tr><td class='num'>%d</td><td><code>%s</code></td><td><b>%s</b></td><td>%s</td><td>%s</td></tr>"
                 % (i + 1, esc(code), esc(zh_s), esc(cond), esc(act)))
    S.append("</table></div>")
    return "".join(S)


def build_research_table():
    S = ["<div class='rwrap'><table class='rtab' style='min-width:820px'>"
         "<tr><th>节点</th><th>阶段 / 阶</th><th>分支</th><th>成本</th><th>前置 / 说明</th></tr>"]
    for nid, st, br, desc in [(a, b, c, d) for a, b, c, d in RESEARCH["prereq"]]:
        cost = ""
        if nid == "crystal_puller":
            cost = "10 卡 / 12,000 FE / 90 s（r4）"
        elif nid == "tier_10um":
            cost = "12 卡 / 16,000 FE / 120 s（r5）"
        elif nid == "polisher":
            cost = "6 卡 / 6,000 FE / 60 s（r2）"
        elif nid == "fuel_cell_power":
            cost = "12 卡 / 16,000 FE / 120 s（r5 · 建议）"
        S.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td class='num'>%s</td><td>%s</td></tr>"
                 % (esc(nid), esc(st), esc(br), esc(cost), esc(desc)))
    S.append("<tr style='background:rgba(217,164,65,.10)'><td><code>solar_power</code> ★</td><td><b>P3 / r6</b></td><td>metal</td>"
             "<td class='num'><b>16 卡 / 24,000 FE / 150 s</b></td><td><b>解锁：machine_console_solar_pv_plant + 3 件 v5s_spv_* + 蓝图 / 手册</b>；样件 %s</td></tr>"
             % esc(RESEARCH["sample"]))
    S.append("</table></div>")
    return "".join(S)


# 追加样式（沿用新一系暗色卡片风 + 太阳能主题色）
EXTRA_CSS = """
/* ── 太阳能光伏电站 solar_pv_plant 设计预览追加样式 ── */
.stats{grid-template-columns:repeat(auto-fit,minmax(185px,1fr))}
.stat .n.sm{font-size:19px;line-height:1.35}
.banner{margin:14px 0 0;padding:12px 16px;border-radius:10px;background:linear-gradient(90deg,#10283a,#121a22);border:1px solid #2f5a7a;color:#bfe0f2;font-size:14px;line-height:1.65}
.banner b{color:#8fd0f0}
.banner code{font-family:Consolas,monospace;font-size:.94em;color:#d8eef8;background:rgba(255,255,255,.06);padding:1px 5px;border-radius:3px}
.badge.plan{color:#8fc0ee;border-color:#2f5a8a;background:#101c2a}
.badge.ok{color:#7fc98a;border-color:#2f5a3a;background:#101c16}
h2 .hsub{font-weight:400;font-size:12px;color:var(--dim);margin-left:8px}
.vgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:10px 0 4px}
.vcard{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px}
.vcard img{width:100%;height:auto;display:block;border-radius:6px;background:#11161b}
.vcard .lab{font-size:11px;color:var(--dim);margin-bottom:4px;min-height:2.6em}
.vcard .sub{font-size:11px;color:var(--acc2);margin-top:4px}
.layerblock{margin:12px 0 16px;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.layerhd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line)}
.layerhd b{color:var(--acc);font-size:13px}
.layerhd .ld{color:var(--dim);font-size:12px;margin-top:4px;line-height:1.6}
.layerhd .ld code,.pdesc code{font-family:Consolas,monospace;color:#d8eef8;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.layerwrap{overflow-x:auto;padding:10px 12px 12px}
table.lgrid{border-collapse:separate;border-spacing:5px;min-width:1180px}
.lgrid th{font-size:11px;color:var(--dim);font-weight:600;padding:2px 4px;white-space:nowrap;text-align:center}
.lgrid th.rowh{text-align:right;padding-right:8px}
.lgrid td{vertical-align:top;padding:0}
.cell{min-width:104px;min-height:56px;border-radius:7px;padding:5px 7px;border:1px solid var(--line);background:#12171c;display:flex;flex-direction:column;gap:1px;overflow:hidden}
.cell .tk{font-family:Consolas,monospace;font-size:12px;color:var(--tx);white-space:nowrap}
.cell .zn{font-size:11px;color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cell .fc{font-size:11px;color:var(--acc);font-weight:600;white-space:nowrap}
.cell.kit-porc{background:#1b1c17;border-color:#3b3a2e}
.cell.kit-steel{background:#141a1f;border-color:#2c3842}
.cell.sp{background:#10202b;border-color:#2f5a7a}
.cell.sp .tk{color:#8fd0f0}
.cell.sp .zn{color:#8fb8c5}
.cell.port{background:#221a10;border-color:#8a5a2a}
.cell.port .tk{color:#ffcf8f}
.cell.k{background:#25170f;border-color:#a05a2a}
.cell.k .tk{color:#ffb37a}
.cell.air{background:transparent;border:1px dashed var(--line);color:var(--dim);align-items:center;justify-content:center}
.legend{display:flex;flex-wrap:wrap;gap:8px;padding:0 12px 12px}
.lg{font-size:11px;color:var(--dim);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.lg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.svgbox{background:#11161b;border:1px solid var(--line);border-radius:10px;padding:8px;margin:10px 0;overflow-x:auto}
.svgbox svg{display:block;width:100%;height:auto;min-width:720px}
.svgcap{font-size:11px;color:var(--dim);padding:4px 6px 0;line-height:1.55}
.pgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:10px 0}
.pcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden;display:flex;flex-direction:column}
.pcard .phd{padding:10px 14px;background:var(--panel2);border-bottom:1px solid var(--line)}
.pcard .phd h3{font-size:16px}
.pcard .phd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px;margin-left:6px;font-weight:400}
.pcard .phd .tags{margin-top:5px;display:flex;flex-wrap:wrap;gap:5px}
.pcard .pbody{display:grid;grid-template-columns:176px 1fr;gap:10px;padding:10px 12px 12px}
.pcard .pbody .col img{width:100%;height:auto;display:block;border-radius:6px;background:#11161b;border:1px solid var(--line)}
.pcard .pbody .col .cap{font-size:10.5px;color:var(--dim);margin:3px 0 8px}
.pcard .pfaces{display:flex;gap:12px;align-items:center;padding:8px 12px 12px;border-top:1px dashed var(--line)}
.pcard .pfaces img{width:330px;max-width:100%;height:auto;display:block;border-radius:6px;background:#11161b;border:1px solid var(--line);flex:0 0 auto}
.pcard .pfaces .cap{font-size:11px;color:var(--dim);line-height:1.55}
.pcard .pdesc{font-size:12px;color:var(--dim);line-height:1.6}
.pcard .pdesc b{color:var(--tx)}
.pcard .boxes{font-family:Consolas,monospace;font-size:11px;color:var(--acc2);margin-top:6px;overflow-wrap:anywhere;line-height:1.55}
.pcard .pal{font-size:11px;color:var(--dim);margin-top:6px}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 3px 0 6px;vertical-align:-1px;border:1px solid rgba(255,255,255,.18)}
.rwrap{overflow-x:auto}
table.rtab{border-collapse:collapse;width:100%;font-size:12px;min-width:980px}
.rtab th,.rtab td{border:1px solid var(--line);padding:5px 8px;vertical-align:top;text-align:left}
.rtab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.rtab td code{font-family:Consolas,monospace;color:#d8eef8;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px;white-space:nowrap}
.rtab tr:nth-child(even) td{background:rgba(255,255,255,.015)}
.rtab b{color:var(--tx);font-weight:600}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.pos{color:#7fc98a}
.neg{color:#e08b5a}
table.ptab{border-collapse:collapse;width:100%;font-size:12.5px;min-width:760px}
.ptab th,.ptab td{border:1px solid var(--line);padding:6px 9px;vertical-align:top;text-align:left}
.ptab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.ptab td code{font-family:Consolas,monospace;color:#d8eef8;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.ptab .face{white-space:nowrap;font-weight:600}
ul.chk{list-style:none;margin:6px 0 0;padding:0}
ul.chk li{padding:2px 0 2px 18px;position:relative;font-size:12px;color:var(--dim);line-height:1.55}
ul.chk li:before{content:'✓';position:absolute;left:0;color:#7fc98a}
ul.chk li b{color:var(--tx)}
ul.chk li code{font-family:Consolas,monospace;color:#d8eef8;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.foot{margin-top:44px;border-top:1px solid var(--line);padding:16px 22px 34px;color:var(--dim);font-size:12px;text-align:center;line-height:1.7}
.faq dt{font-weight:700;color:var(--tx);margin-top:10px;font-size:13px}
.faq dd{margin:4px 0 0 0;color:var(--dim);font-size:12.5px;line-height:1.65}
.faq dd code{font-family:Consolas,monospace;color:#d8eef8;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.warnbox{background:#241a14;border:1px solid #5a3a22;border-radius:8px;padding:10px 14px;color:#f0c9a2;font-size:12.5px;margin:10px 0;line-height:1.65}
.warnbox code{font-family:Consolas,monospace;color:#ffe2b8;background:rgba(255,255,255,.06);padding:0 4px;border-radius:2px}
.okbox{background:#12241c;border:1px solid #2f5a3a;border-radius:8px;padding:10px 14px;color:#bfe6c8;font-size:12.5px;margin:10px 0;line-height:1.65}
.okbox code{font-family:Consolas,monospace;color:#dff5e4;background:rgba(255,255,255,.06);padding:0 4px;border-radius:2px}
@media(max-width:1000px){.pgrid{grid-template-columns:1fr}}
@media(max-width:560px){.pcard .pbody{grid-template-columns:1fr}.pcard .pfaces{flex-direction:column;align-items:flex-start}}
"""


def build_html(machine, SP, views, specials, report):
    st = report["stats"]
    pid_cnt = st["pid_cnt"]
    used_kit = [p for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0]
    used_kit_toks = " / ".join(p["token"] for p in used_kit)
    sp_cells = sum(pid_cnt.get(p["pid"], 0) for p in SP)
    kit_cells = sum(v for k, v in pid_cnt.items() if k in kit.PART)
    SPART = {p["pid"]: p for p in SP}
    zh = machine.get("zh", MID)
    layers = RD.parse_grid(machine["layout"])
    under, open_layers = under_canopy_set(layers)
    n_under = len(under)
    n_by_y = [sum(1 for _, y, _ in under if y == k) for k in range(4)]
    mat_tot = 4 * SIZE[0] * SIZE[2]
    mat_solid = st["n_solid"]
    mat_air = n_under

    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>%s · 设计预览（尚未实装）</title><style>%s%s</style></head><body>"
             % (esc(TITLE), MP.CSS, EXTRA_CSS))

    # ── 页首 ──
    A.append(
        "<header><div class='wrap'><h1>机械动力：工法 · 新一系 · 太阳能光伏电站（光敏传感器式下 1/4 薄板 + 普通全方块承托环 dz:steel + 4 角柱） "
        "<span style='font-size:.72em;color:#93a0ad;font-family:Consolas,monospace'>solar_pv_plant</span></h1>"
        "<div class='sub'>%s · 1 台（太阳能光伏电站 <code>solar_pv_plant</code> · 只靠太阳发电 · 无燃料 / 无应力 / 无气液物品消耗）· "
        "<b>9×5×7 四角柱水平平顶光伏棚</b>（单层平顶 y=4：7 排 × 9 列 = 63 块光敏传感器式薄型光伏板，只占所在格下部 1/4：局部 y 0..4、4px 高；板下 y=3 用普通全方块承托环 <code>dz:steel</code>（v5 通用件地台全方块，连纹） 在四角落在恰好 <b>4 根</b>立柱 <code>spv_trestle</code> 上；"
        "4 根立柱底下只有 4 个柱脚格：K 中控台 (0,0,6) + FE 出电口 (8,0,6) + 2 个普通地台 dz:porcelain (0,0,0)/(8,0,0)；承托环 28 格全为 dz:steel 全方块；棚下开放区 %d 个作物空气格，成型后作物 ×2 加速）· "
        "3 件全新专属件 <code>v5s_spv_*</code> + %d 种通用件（%s）· 只做设计预览（未改 src / 未构建 / 未部署 / 未 commit）</div>"
        "<div class='badges'><span class='badge warn'>⚠ 设计预览 · 尚未实装</span>"
        "<span class='badge ok'>校验 0 错 0 警 · %d 非空气 / %d 空气</span>"
        "<span class='badge'>尺寸 9×5×7（x0..8 / y0..4 / z0..6 · 正面朝南）</span>"
        "<span class='badge'>模型盒子 %d · 几何分量 %d（悬空 %d）</span>"
        "<span class='badge'>专属件 3 种 / %d 格 · 通用件 %d 种 / %d 格</span>"
        "<span class='badge'>4 根角柱 · 平顶 63 块薄板 · 承托环 28 格 dz:steel 全方块 · 柱脚 4 格（dz 2 + K + FE）</span>"
        "<span class='badge'>接口 2（K (0,0,6) 朝南 · FE (8,0,6) 朝东）· 峰值 65,536 FE/t · 缓冲 262,144 FE</span>"
        "<span class='badge'>研究节点 solar_power（建议 P3 r6）</span></div>"
        "<div class='banner'><span style='font-size:18px;line-height:1'>☀</span><div><b>设计预览 · 尚未实装（%s · v6 光敏传感器式下 1/4 薄板 + 普通全方块承托环 + 3 专属件版）</b> —— 9×5×7 四角柱水平平顶光伏棚："
        "y=4 单层水平平顶 7 排 × 9 列 = 63 块水平光伏板（每块只占所在格下部 1/4（y 0..4、4px 高）：四边矮边框 + 框内 1px 内底板 + 14×14 玻璃电池板（顶面 y=3）；x=0..7 标准段 <code>pv</code> · x=8 汇流端 <code>pe</code>）；"
        "y=3 普通全方块承托环 <code>dz:steel</code>（v5 通用件地台，1 盒 16×16×16 连纹全方块，整圈统一钢灰饰面；前后两排 z=0 / z=6 各 9 格 + 左右两列 x=0 / x=8 各 5 格 = 28 格，顶面 y=16 直接托板底）；"
        "y=1..2 恰好 <b>4 根</b>角柱 <code>tr</code>（(0,0) (8,0) (0,6) (8,6) 各一根 · 2 格高 · 共 8 格）；"
        "y=0 只有 4 个柱脚格：西南 <code>K:S</code> 中控台 (0,0,6) 朝南 + 东南 <code>FE:E</code> 出电口 (8,0,6) 朝东 + 东北 <code>dz:porcelain</code> 普通地台 (8,0,0) + 西北 <code>dz:porcelain</code> 普通地台 (0,0,0)；"
        "棚下 x 0..8 × z 0..6 × y 0..3 敞开（%d 个开放空气格）；0 个折板顶 <code>dg</code>；柱脚地台 dz:porcelain 只在 y=0（2 格）、承托环为 y=3 的 dz:steel 全方块（28 格）；非空气 <b>%d / %d = %.1f%%</b>（空气 %d / %.1f%%）；"
        "发电 P(t) = round(65,536 × sin²(π·t/12000)) FE/t（0 ≤ t &lt; 12000，夜间 0），峰值 65,536 FE/t、日总 ≈ 393,216,000 FE/日、24h 均摊 16,384 FE/t，FE 缓冲 262,144 FE。"
        "本页只做设计预览，不写入 <code>src</code> / 不构建 / 不部署 / 不 commit。</div></div>"
        "</div></header>"
        % (DATE, n_under, len(used_kit), used_kit_toks, st["n_solid"], st["total"] - st["n_solid"],
           st["n_boxes"], st["n_geo_components"], st.get("n_geo_floating", 0), sp_cells, len(used_kit), kit_cells,
           DATE, n_under, st["n_solid"], st["total"], 100.0 * st["n_solid"] / st["total"], st["total"] - st["n_solid"], 100.0 * (st["total"] - st["n_solid"]) / st["total"]))

    # ── 导航 ──
    A.append("<nav class='top'>"
             "<a href='#overview'>总览</a><a href='#render'>渲染</a><a href='#layers'>层图</a>"
             "<a href='#ports'>接口</a><a href='#parts'>专属件</a><a href='#kit'>通用件</a>"
             "<a href='#power'>发电曲线</a><a href='#crop'>棚下种植</a><a href='#gui'>终端 GUI</a>"
             "<a href='#research'>研究节点</a><a href='#impl'>实装清单</a><a href='#faq'>取舍与问答</a>"
             "</nav><div class='wrap'>")

    # ── 一、总览 ──
    A.append("<h2 id='overview'>一、机器总览 <span class='hsub'>9×5×7 · 非空气 103 / 315 = 32.7% · 水平平顶 63 块光伏板 · 4 根角柱 · 柱脚 4 格（dz 2 + K + FE）· 2 个接口</span></h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>9×5×7</div><div class='l'>包围盒（x0..8 / y0..4 / z0..6 · 共 315 格）· 正面朝南 z=6 · 水平平顶 y=4 / 框架 y=3 / 角柱 y=1..2 / 柱脚 y=0 · dg 0 格</div></div>"
             "<div class='stat'><div class='n'>%d</div><div class='l'>非空气格（占比 %.1f%% · 空气 %d）· 3 专属件 %d 格 + dz %d 格（柱脚 2 + 承托环 28）+ 中控台 1 + FE 口 1</div></div>"
             "<div class='stat'><div class='n'>%d</div><div class='l'>模型盒子（接触边 %d · 几何分量 %d · 悬空 %d）</div></div>"
             "<div class='stat'><div class='n'>3</div><div class='l'>全新专属件 <code>v5s_spv_*</code>（panel 光敏传感器式薄型光伏板 / panel_end 汇流端 / trestle 高架支架角柱）；承托环与两个非接口柱脚都用通用件 <code>dz</code></div></div>"
             "<div class='stat'><div class='n'>4 根 · 63 块</div><div class='l'>角柱 tr（(0,0) (8,0) (0,6) (8,6) · y=1..2 · 8 格）· 普通全方块承托环 dz:steel（y=3 · 28 格：前后两排各 9 + 左右两列各 5 · 1 盒全方块连纹）· 光敏传感器式薄型光伏板（y=4 · 63 块）</div></div>"
             "<div class='stat'><div class='n'>2 · 4 格柱脚</div><div class='l'>接口：K 中控台 (0,0,6) 朝南 · FE 出电口 (8,0,6) 朝东（曼哈顿距离 8）；y=0 只有 4 个柱脚格：K + FE + dz:porcelain (8,0,0) + dz:porcelain (0,0,0)</div></div>"
             "<div class='stat'><div class='n'>65,536 FE/t</div><div class='l'>正午峰值（= 8× 火电 8,192 = 4× 燃料电池 16,384）· 随太阳 sin² 升降 · 夜间 0</div></div>"
             "<div class='stat'><div class='n'>3.93 亿</div><div class='l'>日总发电 ≈ 393,216,000 FE/日（65,536 × 0.5 × 12,000）· 24h 均摊 16,384 FE/t</div></div>"
             "<div class='stat'><div class='n sm'>262,144 FE · 4 刻</div><div class='l'>FE 缓冲（只出不进 · maxExtract 65,536 FE/t · 正午满缓冲 4 刻抽空）</div></div>"
             "<div class='stat'><div class='n sm'>%d 格 · ×2</div><div class='l'>棚下开放区空气格（x 0..8 × z 0..6 × y 0..3 中的「.」格 · 中央种植床 x=1..7 × z=1..5 = 35 列 × 4 层全通透）· 成型后每株未成熟作物 +3/4096 追加 randomTick ⇒ 生长 ×2</div></div>"
             "</div>" % (st["n_solid"], 100.0 * st["n_solid"] / st["total"], st["total"] - st["n_solid"], sp_cells, kit_cells,
                         st["n_boxes"], st["n_edges"], st["n_geo_components"], st.get("n_geo_floating", 0), n_under))
    A.append("<div class='principles' style='margin-top:10px'>"
             "<div class='pr'><b>一句话定位：</b>%s</div>"
             "<div class='pr'><b>签名：</b>%s</div>"
             "<div class='pr'><b>主色：</b>%s</div>"
             "<div class='pr'><b>边界：</b>只吃太阳（无燃料、无应力、无气 / 液 / 物品消耗），只出 FE；棚下留空种作物并给成型后的作物 ×2 生长加速。"
             "峰值虽为火电 8×，但只在正午达成、按 sin² 起落、夜间为 0，24h 均摊 16,384 FE/t（= 火电 2×）；必须露天（被挡住整机 P=0），"
             "要换到的是「白天高峰 + 农业复合」，不是全天候主力。</div>"
             "</div>" % (esc(machine.get("pitch", "")), esc(machine.get("signature", "")), esc(machine.get("palette", ""))))

    # ── 二、渲染 ──
    A.append("<h2 id='render'>二、3D 渲染（多角度）</h2>")
    A.append("<div class='views' style='border:1px solid var(--line);border-radius:10px;overflow:hidden'>")
    for key in ("main", "back"):
        im, lab, sub = views[key]
        A.append("<div class='col'><div class='lab'>%s · %s</div>%s</div>"
                 % (esc(lab), esc(sub), img_tag(img_data(im, quality=85), "%s %s" % (zh, lab), lazy=False)))
    A.append("</div>")
    A.append("<div class='vgrid'>")
    for key in ("front", "east", "west", "north", "top", "nw"):
        im, lab, sub = views[key]
        A.append("<div class='vcard'><div class='lab'>%s</div>%s<div class='sub'>%s</div></div>"
                 % (esc(lab), img_tag(img_data(im, quality=80, width=420), "%s %s" % (zh, lab)), esc(sub)))
    A.append("</div>")
    A.append("<div class='svgcap'>视图说明：相机方位角 az 自 +X（东）起向 +Z（南）计；az=45° 即东南视角（正面 + 东端 FE 口），az=135° 即西南视角（正面 + 西端），az=90° 自南向北正视，az=270° 自北向南看背面。"
             "专属件一律以 <code>:N</code>（facing 0 不旋转）摆放：贴图南面 = 世界南面（正面）、东面 = 世界 +X，渲染结果与 parts.py 设计逐项核对。"
             "渲染器：<code>_shared/render.py</code>（与其它新一系套件同一套体素渲染器，同一 <code>parts.py</code> 真相源）。</div>")

    # ── 三、层图 ──
    A.append("<h2 id='layers'>三、层图与布局 <span class='hsub'>9×5×7 · 自 machine.json layout 生成 · %d 非空气 / %d 空气（非空气占 %.1f%% ≤ 55%% · 水平平顶下留空）</span></h2>"
             % (N_SOLID, N_TOTAL - N_SOLID, 100.0 * N_SOLID / N_TOTAL))
    memo = {}

    def cellfn(tok):
        if tok not in memo:
            memo[tok] = cell_meta(tok, SP, SPART)
        return memo[tok]

    for y in range(SIZE[1]):
        title, desc = LAYER_INFO[y]
        A.append("<div class='layerblock'><div class='layerhd'><b>%s</b><div class='ld'>%s</div></div>%s"
                 "<div class='legend'>"
                 "<span class='lg'><i style='background:#221a10;border:1px solid #8a5a2a'></i>接口（FE · 柱脚）</span>"
                 "<span class='lg'><i style='background:#25170f;border:1px solid #a05a2a'></i>中控台 K（CONTROLLER · 柱脚）</span>"
                 "<span class='lg'><i style='background:#10202b;border:1px solid #2f5a7a'></i>全新专属件 v5s_spv_*（pv 光伏板 / pe 汇流端 / tr 角柱）</span>"
                 "<span class='lg'><i style='background:#1b1c17;border:1px solid #3b3a2e'></i>通用件 · 暖瓷（dz:porcelain 柱脚地台 · 仅 y=0 2 格）</span>"
                 "<span class='lg'><i style='background:#141a1f;border:1px solid #2c3842'></i>通用件 · 钢灰全方块（dz:steel 承托环 · y=3 28 格）</span>"
                 "<span class='lg'>箭头 = 朝向（↑ 北 / → 东 / ↓ 南 / ← 西）</span>"
                 "<span class='lg'>专属件以 :N（facing 0 不旋转）摆放：模型南面 = 世界南面（正面）</span>"
                 "</div></div>"
                 % (esc(title), desc, layer_table(layers, y, cellfn)))
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 1 · 全高俯视平面（北在上，z=0 北/后 → z=6 南/前；x=0 西 → x=8 东）—— y=4 单层水平平顶 7 排 × 9 列光敏传感器式薄型光伏板（x=8 为汇流端 pe）；y=3 普通全方块承托环 dz:steel 围成一圈矩形承托环（前后两排 + 左右两列，28 格）；"
             "y=1..2 仅 4 根角柱 tr（四角）；y=0 仅四角柱脚 4 格（dz:porcelain (0,0,0) · K (0,0,6) · FE (8,0,6) · dz:porcelain (8,0,0)）；绿色格为棚下开放区空气格（%d 格）。</div></div>"
             % (svg_plan(machine["layout"]), n_under))
    A.append("<h3 style='margin-top:14px'>建造材料清单（按 layout token 计格）</h3>")
    A.append(build_material_table(machine, report))
    A.append("<div class='okbox'><b>棚下留空核对：</b>布局中 x 0..8 × z 0..6 × y 0..3 的 %d 格里，机器实体仅 %d 格（y=0：4 个柱脚格；y=1：4 根角柱；y=2：4 根角柱；y=3：28 格普通全方块承托环 dz:steel），"
             "其余 <b>%d 格</b>全是空气（y=0 %d / y=1 %d / y=2 %d / y=3 %d），远超「≥ 25 格给作物」的要求；中央种植床 x=1..7 × z=1..5（35 列）在 y=0..3 四层完全通透（140 格）。"
             "平顶板覆盖 z=0..6 整片（63 块），板间以 1px 铝框接缝区分。</div>" % (mat_tot, mat_solid, mat_air, n_by_y[0], n_by_y[1], n_by_y[2], n_by_y[3]))

    # ── 四、端口表 ──
    A.append("<h2 id='ports'>四、接口表 <span class='hsub'>仅 2 个接口（CONTROLLER + FE）· 都在 y=0 柱脚格上外圈朝外 · 曼哈顿距离 8 ≥ 2</span></h2>")
    A.append("<div class='rwrap'><table class='ptab'>"
             "<tr><th>接口</th><th>角色</th><th>坐标 (x,y,z)</th><th>朝向</th><th>方块</th><th>作用 / 说明</th><th>layout token</th></tr>")
    for k in PORT_ORDER:
        pm = PORT_META[k]
        pos = PORT_POS[k]
        A.append("<tr><td><b style='color:%s'>%s</b></td><td><code>%s</code></td><td class='num'><code>(%d,%d,%d)</code></td>"
                 "<td class='face'>%s %s</td><td><code>%s</code></td><td>%s</td><td><code>%s:%s</code></td></tr>"
                 % (pm["color"], esc(pm["zh"]), pm["role"], pos[0], pos[1], pos[2], pm["face"], pm["face_zh"],
                    esc(pm["block"]), esc(pm["desc"]), esc(pm["tok"]), pm["face"]))
    A.append("</table></div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>说明：整机只有 2 个接口格 —— 中控台 <code>CONTROLLER</code> (0,0,6) 朝南（西南角柱脚）与 FE 输出口 <code>FE</code> (8,0,6) 朝东（东南角柱脚），"
             "都在 y=0 四角柱脚上、外圈朝外（朝外一格 (0,0,7) / (9,0,6) 都在占地外且为空气）；另两个柱脚格为东北 (8,0,0) 与西北 (0,0,0) 的普通地台 <code>dz:porcelain</code>（统一暖瓷饰面，立柱立于其上）。"
             "y=0 只有这 4 格（dz:porcelain 2 格 + K + FE），没有整排底座带；y=3 承托环 28 格全为通用件 dz:steel 全方块。没有应力口、气体口、流体口、物品口。FE 口为 <code>machine_fe_port</code> 纯输出（<code>maxReceive=0</code>、<code>maxExtract=65,536 FE/t</code>，缓冲 262,144 FE）。"
             "坐标 / 朝向与 <code>machine.json</code> / summary.json <code>stats.roles</code> 逐项核对一致。</p>")

    # ── 五、专属件 ──
    A.append("<h2 id='parts'>五、3 件全新专属件 <span class='hsub'>v5s_spv_* · 全部 facing=\"4\" / 布局以 :N 摆放（不旋转，正面朝南）· 贴图按绝对面投影 · %d 格</span></h2>" % sp_cells)
    A.append("<div class='warnbox'><b>3 件全新专属件（全新 pid / token / 盒表 / 每面 16×16 独立手绘贴图，不复用 kit 或任何旧件盒表与贴图）；板下 y=3 承托环与两个非接口柱脚都用 v5 通用件地台 dz：</b>"
             "<code>v5s_spv_panel</code> 光伏板·标准段（token <code>pv</code>，光敏传感器式下 1/4 薄板）· <code>v5s_spv_panel_end</code> 光伏板·汇流端（<code>pe</code>，光敏传感器式下 1/4 薄板 + 东侧铜汇流）· "
             "<code>v5s_spv_trestle</code> 高架支架 / 角柱（<code>tr</code>，布局仅 4 根）。三件均按「南面 = 正面、东面 = +X」手绘，布局以 <code>:N</code>（facing 0，盒体与贴图均不旋转）摆放，"
             "使光伏板电池片朝上、pe 的铜汇流排 / 铜母排板朝东（世界 +X）。</div>")
    A.append("<div class='pgrid'>")
    for sp in specials:
        p = sp["part"]
        pid = p["pid"]
        cnt = pid_cnt.get(pid, 0)
        bzh = SPECIAL_BOX_ZH.get(pid, [])
        boxes = " · ".join("(%d,%d,%d)-(%d,%d,%d)%s" % (b[0], b[1], b[2], b[3], b[4], b[5],
                                                       (" " + bzh[i]) if i < len(bzh) else "")
                           for i, b in enumerate(p["boxes"]))
        A.append(
            "<div class='pcard'><div class='phd'><h3>%s <span class='id'>%s</span></h3>"
            "<div class='tags'><span class='pill'>pid <b>%s</b></span><span class='pill'>token <b>%s</b></span>"
            "<span class='pill'>方块 id <b>%s</b></span><span class='pill'>%d 盒</span><span class='pill'>布局用量 <b>%d</b> 格</span></div></div>"
            "<div class='pbody'><div class='col'>%s<div class='cap'>3D 单件（az=45° el=26°）· 正面朝南</div></div>"
            "<div><div class='pdesc'><b>%s</b> · %s<br>%s</div><div class='boxes'>盒表：%s</div>"
            "<div class='pal'>配色：深蓝光伏玻璃 gblue<span class='sw' style='background:#2a5873'></span>"
            "钢 / 铝框 steel<span class='sw' style='background:#8f9488'></span>"
            "暖瓷 porcelain<span class='sw' style='background:#d3c8aa'></span>"
            "紫铜 copper<span class='sw' style='background:#cf8353'></span>"
            "石墨 graphite<span class='sw' style='background:#545f6c'></span>"
            "琥珀 A<span class='sw' style='background:#d9a441'></span>（每面独立手绘 · 每面 3–7 色 · 亮部 ≤ 238 · 无孤立像素 · 六面互不雷同）</div></div></div>"
            "<div class='pfaces'>%s<div class='cap'>六面 16×16 贴图（按 北 · 东 · 南 / 西 · 上 · 下 排列；16px 原图 NEAREST 放大 6×；六面互不雷同、无复制 / 旋转 / 镜像）</div></div></div>"
            % (esc(p.get("zh", pid)), esc(p.get("en", "")), esc(pid), esc(p["token"]), esc(SPECIAL_BLOCK[pid]),
               len(p["boxes"]), cnt,
               img_tag(img_data(sp["img3d"], quality=85), "%s 3D 单件" % p.get("zh", pid)),
               esc(p.get("zh", pid)), esc(p.get("en", "")), esc(p.get("desc", "")), esc(boxes),
               img_tag(img_data(sp["faces"], fmt="PNG"), "%s 六面贴图" % p.get("zh", pid))))
    A.append("</div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>朝向约定：五件均 <code>facing=\"4\"</code>（4 向盒体），布局全部以 <code>:N</code> 摆放（facing 0 = 不旋转）；"
             "特殊件贴图由渲染器按<b>局部面 → 世界面</b>随盒体一起投影（facing 0 时世界南面 = 贴图 south、世界东面 = 贴图 east），"
             "与 <code>parts.py</code> 的 <code>SPECIAL</code> 表 / summary.json <code>special_parts</code> 逐项一致；每面 3–7 色、无孤立像素、maxch ≤ 238，已过 <code>RD.validate_special</code> 0 错与「六面不雷同」审计。</p>")

    # ── 六、通用件图鉴 ──
    A.append("<h2 id='kit'>六、新通用机件图鉴（19 件 · 本机用到 %d 件）</h2>" % len(used_kit))
    used_flat = []
    for p in used_kit:
        for tok, n in sorted(token_counts(machine.get("layout", "")).items(), key=lambda kv: (-kv[1], kv[0])):
            if tok.split(":")[0] == p["token"]:
                pt = pretty_tok(tok)
                used_flat.append("<code>%s</code> %s×%d" % (pt, tok_zh(pt), n))
    A.append("<p style='color:var(--dim);font-size:12.5px'>本机用到的 %d 种通用件（按「基础件+饰面」计格）："
             % len(used_kit) + "、".join(used_flat)
             + "（<code>dz:porcelain</code> ×2 仅 y=0 西北 (0,0,0) / 东北 (8,0,0) 柱脚地台；<code>dz:steel</code> ×28 在 y=3 铺成承托环，全方块连纹；其余 %d 件为同套件图鉴，未在本机使用）。</p>" % (19 - len(used_kit)))
    A.append("<div class='kgal'>%s</div>" % MP.kit_gallery())

    # ── 七、日间发电曲线 ──
    A.append("<h2 id='power'>七、日间发电曲线与数值 <span class='hsub'>P(t) = round(65,536 × sin²(π·t/12000)) FE/t（0 ≤ t &lt; 12000）；夜间 0</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 2 · 日间发电曲线（sin²）：t=0 日出发电 0 → t=3000 半功率 32,768 → t=4000 49,152 → t=5000 61,146 → t=6000 正午峰值 65,536 → 对称回落 → t=12000 日落 0；12000..24000 夜间 P=0。曲线下面积 = 393,216,000 FE/日，24h 均摊 16,384 FE/t。</div></div>" % svg_curve())
    A.append("<h3 style='margin-top:14px'>关键时间点表（t = dayTime % 24000 · Minecraft 日钟）</h3>")
    A.append(build_power_table())
    A.append("<div class='okbox'><b>数值口径：</b>峰值 <b>65,536 FE/t</b>（正午 12:00）· 日总 <b>393,216,000 FE/日</b>（65,536 × 0.5 × 12,000；∫₀¹²⁰⁰⁰ sin² = 12000/2）· 24h 均摊 <b>16,384 FE/t</b> · "
             "FE 缓冲 <b>262,144 FE</b>（只出不进；FE 口 <code>maxReceive=0</code>、<code>maxExtract=65,536 FE/t</code>；正午满缓冲 4 刻抽空）。"
             "峰值 = 8× 火电 8,192 = 4× 燃料电池 16,384。"
             "<b>勘误说明：</b>交接文件 DESIGN_BRIEF 列出的 t=5000 → 61,141 与公式不符 —— 按公式 65,536 × sin²(75°) = 61,145.92 → 四舍五入为 <b>61,146</b>（本页全部按公式实算）；"
             "同时 Minecraft 日钟 t=0 即 06:00 日出，故 t=3000 / 4000 / 5000 / 6000 对应 09:00 / 10:00 / 11:00 / 12:00。</div>")

    # ── 八、棚下种植加速 ──
    A.append("<h2 id='crop'>八、棚下种植加速（agrivoltaics） <span class='hsub'>棚下开放区 %d 个空气格 · 未成熟作物 +3/4096 追加 randomTick ⇒ 生长 ×2</span></h2>" % n_under)
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 3 · 棚下开放区俯视示意（x 0..8 × z 0..6）——绿色格为布局中「.」的棚下空气格（%d 格：y=0 %d / y=1 %d / y=2 %d / y=3 %d），中央种植床 x=1..7 × z=1..5（35 列）在 y=0..3 四层完全通透；成形后每 tick 对区内每株未成熟作物以 3/4096 概率追加一次 randomTick。</div></div>" % (svg_crop(machine["layout"]), n_under, n_by_y[0], n_by_y[1], n_by_y[2], n_by_y[3]))
    A.append("<div class='principles'>"
             "<div class='pr'><b>棚下区域定义：</b>机器占地内部（x 0..8 × z 0..6）、平顶光伏板正下方、布局中为「.」的空气格（x 0..8 × z 0..6 × y 0..3 共 %d 格，去掉 40 格机器实体 = <b>%d 格</b>：y=0 %d / y=1 %d / y=2 %d / y=3 %d）。"
             "中央种植床 x=1..7 × z=1..5（35 列）在 y=0..3 四层完全通透（140 格）；最外圈 z=0 / z=6 两排与 x=0 / x=8 两列在 y=3 被普通全方块承托环 dz:steel覆盖，y=0..2 仍开放。</div>"
             "<div class='pr'><b>加速规则：</b>机器<b>成型</b>时，每 tick 对区内每株<b>未成熟</b>作物以 <code>%d / %d</code> 概率追加调用一次 "
             "<code>state.randomTick(level, pos, random)</code>（与 16³ 子区块随机刻选取概率 3 / 4096 相同 ⇒ 生长速度 <b>×%d</b>）；"
             "只处理作物类方块（<code>CropBlock</code> / <code>StemBlock</code> / <code>NetherWartBlock</code> 等）；成熟 / 非作物跳过；未成型不生效。</div>"
             "<div class='pr'><b>常量（设计值，待拍板可调）：</b><code>CROP_GROWTH_EXTRA_ROLLS = %d</code> · <code>CROP_GROWTH_EXTRA_DENOM = %d</code> · "
             "<code>CROP_GROWTH_MULT = %d</code>。实现建议：每 tick 缓存区域内未成熟作物位置表（成型 / 方块变化时重建），逐株掷随机数；单机 %d 格上限，耗时可忽略。</div>"
             "<div class='pr'><b>采光 / 遮挡：</b>遮挡判定只看<b>光伏板格正上方</b>是否被挡（影响发电）；棚下作物区本身是布局空气格，不受机器遮挡判定影响。"
             "平顶板覆盖整片棚顶，实装时建议光伏板方块 <code>lightBlock=0</code>（不遮挡天空光 / <code>useShapeForLightOcclusion=false</code>），让棚下作物在白天能拿到天空光；"
             "或由玩家在棚下补光。</div>"
             "</div>" % (mat_tot, n_under, n_by_y[0], n_by_y[1], n_by_y[2], n_by_y[3], CROP_ROLLS, CROP_DENOM, CROP_MULT, CROP_ROLLS, CROP_DENOM, CROP_MULT, n_under))

    # ── 九、终端 GUI ──
    A.append("<h2 id='gui'>九、终端 GUI 与状态机 <span class='hsub'>简化版：24h 制时间 + 当前发电量 + 内置电池蓄电量（+ 极简状态字）· 无槽位无罐无进度条</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 4 · 中控台 GUI 示意（简化版，示例 t=6000 · 12:00）：只显示 24h 制时间「12:00」+ 大号「当前发电量 65,536 FE/t」+「内置电池 196,608 / 262,144 FE」与细琥珀电量条（+ 极简状态字）；无物品槽、无流体罐、无应力条、无燃料、无日间进度条。正午 P=65,536 时状态字标注「正午峰值」。像素级 1×/2×/3× 样张见 <code>预览/太阳能光伏电站GUI-20261229/index.html</code>。</div></div>" % svg_gui())
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 5 · 5 态判定流程（按优先级）：未成型 → 遮挡 → 夜间 → 缓冲满 → 运行中。</div></div>" % svg_state())
    A.append("<h3 style='margin-top:14px'>状态表（5 态 · 按判定优先级）</h3>")
    A.append(build_states_table())
    A.append("<div class='principles' style='margin-top:10px'>"
             "<div class='pr'><b>逐刻逻辑：</b>① 未成型 → P=0；② 任一光伏板格正上方同列 y 更高处存在非空气方块 → 遮挡 P=0；③ t = dayTime % 24000 ≥ 12000 → 夜间 P=0；"
             "④ 白天且无遮挡：P(t) = round(65,536 × sin²(π·t/12000))；若 FE 缓冲已满 → 状态「缓冲满」不注入；否则注入 min(P, 262,144 − buffer)，状态「运行中」（P=65,536 时标「正午峰值」）。</div>"
             "<div class='pr'><b>FE 输出：</b><code>machine_fe_port</code> (8,0,6) 朝东（东南角柱脚），<code>maxReceive = 0</code>、<code>maxExtract = 65,536 FE/t</code>；"
             "缓冲只出不进（不能回灌）。正午满缓冲 262,144 ÷ 65,536 = <b>4 刻</b> 抽空；抽走后当刻恢复注入。</div>"
             "<div class='pr'><b>遮挡判定：</b>对每个光伏板格（world pos (x,4,z)）从 y+1 向上检查至建筑高度上限，遇任一非空气方块（含玻璃 / 树叶 / 方块 / 机器）即整机 OCCLUDED；"
             "建议每秒或状态变化时重算并缓存。平顶板必须露天。</div>"
             "<div class='pr'><b>护目镜 / 潜行右键：</b>实现 <code>IHaveGoggleInformation</code> 与潜行空手右键提示，输出与 GUI 相同的三项读数：24h 制时间 · 当前发电量 FE/t · 内置电池蓄电量（+ 状态）。</div>"
             "</div>")

    # ── 十、研究节点 ──
    A.append("<h2 id='research'>十、研究节点 <span class='hsub'>新增 solar_power · metal 分支 · P3 r6 · 16 卡 / 24,000 FE / 150 s</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 6 · 研究树局部：fuel_cell_power + crystal_puller + tier_10um + polisher → solar_power（P3 r6 · 16 卡 / 24,000 FE / 150 s）解锁本机。</div></div>" % svg_research_local())
    A.append(build_research_table())
    A.append("<p style='color:var(--dim);font-size:12.5px'>说明：<code>MACHINE_STAGE['solar_pv_plant'] = 'P3'</code>；<code>unlock.machine = solar_pv_plant</code>、<code>unlock.console = craft_machine_console_solar_pv_plant</code>（建议）。"
             "样件复用 <code>unit_operations:silicon_wafer</code>（硅片 —— 已在 <code>工具/research_tree_data.py</code>（如 <code>etch_station</code> 等节点样件）与 <code>src/main/resources/data/unit_operations/recipe/</code> 中核对存在），"
             "不新增物品。成本与 <code>RANK_COST[6] = {cards: 16, fe: 24000, sec: 150}</code> 一致；阶段 / 阶均不早于、不便宜于任何前置（<code>fuel_cell_power</code> P3 r5 为新一系燃料电池前置节点，目前尚未落入 research_tree_data.py —— 与本机同批实装）。</p>")

    # ── 十一、实装落点与验证清单 ──
    A.append("<h2 id='impl'>十一、实装落点与验证清单 <span class='hsub'>待拍板后再实装</span></h2>")
    A.append("<div class='warnbox'><b>当前状态：尚未实装。</b> 本节是拍板后的施工清单：太阳能光伏电站（9×5×7 四角柱水平平顶光伏棚）、3 件专属件、中控台、研究节点、蓝图均未落入 <code>src/</code>；"
             "本套件只提供设计真相源（<code>_work/solar_pv_plant/machine.json</code> + <code>parts.py</code>）与预览。"
             "<code>工具/v5_textures.py</code> 未改动：本套件目录不在其 <code>SPECIAL_BASES</code> 列表里，不会被正式生成器扫到；拍板实装时再把它加入 <code>SPECIAL_BASES</code>（或先加 <code>EXCLUDE_WORK</code>）。</div>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>待实装文件（建议）</b><ul class='chk'>"
             "<li><code>multiblock/SolarPvPlantSpec.java</code> —— <code>MachineSpec</code> 登记进 <code>MachineSpecs.ALL</code>（9×5×7 布局 / 2 接口反查：CONTROLLER + FE / 蓝图共用）</li>"
             "<li><code>block/SolarPvPlantConsoleBlock.java</code> —— <code>machine_console_solar_pv_plant</code></li>"
             "<li><code>blockentity/SolarPvPlantBlockEntity.java</code> —— <code>MultiblockController</code> + <code>ContainerData</code> + <code>IHaveGoggleInformation</code>；"
             "FE 缓冲 262,144（只出不进，<code>maxExtract=65,536</code>、<code>maxReceive=0</code>）；每刻按 <code>dayTime %% 24000</code> 算 P(t)；遮挡检测；5 态状态机；棚下 %d 格开放区作物 +3/4096 追加 randomTick</li>"
             "<li><code>menu/SolarPvPlantMenu.java</code> + <code>client/SolarPvPlantScreen.java</code>（简化专用 GUI：24h 制时间 + 当前发电量 + 内置电池蓄电量（+ 极简状态字），无槽位无罐无进度条；不用通用槽位模板）</li>"
             "<li>注册：<code>ModV5Blocks</code> 追加 3 个 <code>v5s_spv_*</code>（v5s_spv_panel / v5s_spv_panel_end / v5s_spv_trestle）；<code>ModBlockCapabilities</code> FE 口分派加 <code>SolarPvPlantBlockEntity</code> 分支（只暴露抽取面）；<code>ModCreativeTabs</code>；<code>ClientSetup</code>（Screen）</li>"
             "</ul></div>"
             "<div class='pr'><b>资源与数据</b><ul class='chk'>"
             "<li>3 件专属件方块状态 / 模型 / 贴图（<code>parts.py</code> 手绘贴图 + 盒表 → 生成器，与 <code>V5Shapes</code> 盒表一致；每面 3–7 色、六面不雷同）；光伏板为非满格模型，建议 <code>lightBlock=0</code> 让天空光照到棚下作物</li>"
             "<li>中控台合成配方 <code>craft_machine_console_solar_pv_plant</code>（建议：暖瓷 + 硅片 + 铜板 + 控制电路板，数值待定）</li>"
             "<li>lang zh/en、「太阳能光伏电站」蓝图表 <code>gen_blueprint_solar.py</code>（蓝图安装表 +1）、掉落表、JEI 机器页、手册新一页含本机一栏</li>"
             "<li>作物加速：<code>state.randomTick(level, pos, random)</code> 仅对 <code>CropBlock / StemBlock / NetherWartBlock</code> 等调用；成熟（<code>isMaxAge</code>）/ 非作物跳过；成型状态门控</li>"
             "</ul></div>"
             "<div class='pr'><b>研究门禁收口（<code>工具/research_tree_data.py</code>）</b><ul class='chk'>"
             "<li><code>NODE_DEFS</code> 追加 <code>solar_power</code>（metal · P3 · rank 6 · 16 卡 / 24,000 FE / 150 s · 前置 fuel_cell_power / crystal_puller / tier_10um / polisher · 样件 <code>unit_operations:silicon_wafer</code> · machine solar_pv_plant）</li>"
             "<li><code>MACHINE_STAGE['solar_pv_plant'] = 'P3'</code>；<code>MACHINE_CONSOLE_RID['solar_pv_plant'] = 'craft_machine_console_solar_pv_plant'</code>；<code>MACHINE_SPEC['solar_pv_plant'] = (%d, %d, 0)</code>（非空气 / 空气 / dg）</li>"
             "<li><code>ResearchUiLayout.NODE_COUNT</code> +1（与 <code>fuel_cell_power</code> 同批）；重跑 <code>gen_research_tree.py</code> / <code>reachability.py</code>（拓扑校验、0 阻塞）</li>"
             "</ul></div>"
             "<div class='pr'><b>验证清单（实装后跑）</b><ul class='chk'>"
             "<li>静态校验：<code>check_model_solid</code> / <code>check_model_faces</code> / <code>check_blockstates</code> / <code>check_lang_keys</code> / <code>check_blueprint_installer</code>；<code>check_energy_sink.py --selftest</code></li>"
             "<li>研究：<code>audit.py</code> / <code>reachability.py</code>（0 阻塞）</li>"
             "<li>构造冒烟：SolarPvPlantSpec + ConsoleBlock + BE + Menu / Screen；3 个 <code>v5s_spv_*</code> 注册与世界渲染</li>"
             "<li>实机手测：9×5×7 成型（缺格 / 多格 / 错向）；2 接口朝向与反查；P(t) 按 <code>dayTime</code> 逐点核对（t=0/3000/4000/5000/6000/9000/12000）；"
             "遮挡（板格正上方放方块 → 遮挡 P=0；挖掉恢复）；夜间 / 缓冲满 / 运行中切换；FE 只出不进；正午满缓冲 4 刻抽空；"
             "棚下作物加速（成型后 ×2、未成型无效、成熟 / 非作物跳过）；蓝图放置；JEI；手册</li>"
             "<li>性能：每刻遮挡检测缓存（高度图 / 状态变化时刷新）；棚下 %d 格开放区作物表缓存；65,536 FE/t 输出需 14 面 CA 大连接器（14×5,000 = 70,000）或 4 面 65,536 档储能电池直连</li>"
             "</ul></div>"
             "</div>" % (n_under, N_SOLID, N_TOTAL - N_SOLID, n_under))

    # ── 十二、设计取舍 / 问答 ──
    A.append("<h2 id='faq'>十二、设计取舍与常见问答</h2>")
    A.append("<dl class='faq'>"
             "<dt>Q1：为什么峰值给到 65,536 FE/t（火电 8×、燃料电池 4×）？</dt>"
             "<dd>用户要求「极高的随太阳越来越高的发电量」：以 sin² 曲线在正午达到 65,536 FE/t（2¹⁶），日总 393,216,000 FE/日、24h 均摊 16,384 FE/t（= 火电 2×）。"
             "它不消耗任何燃料、不需应力与管线，代价是夜间为 0、必须露天（被遮挡整机 P=0）、只能白天输出，且需要 P3 r6 研究。实装若嫌过高可整体按倍率缩放（公式里 65,536 一个常量）。</dd>"
             "<dt>Q2：为什么只有 2 个接口，而且只在立柱底部的柱脚格上？</dt>"
             "<dd>用户原话「太阳能我是想只有 4 个立柱，只有立柱下方有底座和终端还有电力接口」：4 根角柱 (0,0) (8,0) (0,6) (8,6) 底下各 1 格——"
             "西南 <code>K:S</code> 中控台 (0,0,6) 朝南、东南 <code>FE:E</code> 出电口 (8,0,6) 朝东（两接口曼哈顿距离 8），东北 <code>dz:porcelain</code> (8,0,0) 与西北 <code>dz:porcelain</code> (0,0,0) 为普通地台（统一暖瓷饰面，立柱立于其上）。"
             "y=0 只有这 4 格（dz:porcelain 2 格 + K + FE），不再有整排底座带；y=3 承托环 28 格全为通用件 dz:steel 全方块。整机无应力口、无气体口、无流体口、无物品口，也不吃任何燃料或水。FE 口 <code>maxReceive=0</code> / <code>maxExtract=65,536 FE/t</code>，缓冲 262,144 只出不进。</dd>"
             "<dt>Q3：为什么终端这么简单（24h 制时间 + 当前发电量 + 内置电池蓄电量）？</dt>"
             "<dd>用户原话「终端只显示目前由太阳决定的发电量」「太阳能 gui 简单点即可」「只写 24h 制的时间即可，也显示目前内置电池的蓄电量」：GUI 只保留三个读数 —— 24h 制时间（直接显示，如 11:00，无标签）、当前发电量 P(t) FE/t（大号）、内置电池蓄电量（FE 缓冲存量 / 262,144 + 细琥珀色电量条），另可留一行极简状态字（5 态 LED）；没有物品槽 / 流体罐 / 应力条 / 燃料 / 日间进度条。"
             "P(t) 由世界时间决定，与缓冲是否满无关（缓冲满时状态显示「缓冲满」，但太阳发电量读数仍按公式显示）。</dd>"
             "<dt>Q4：遮挡怎么算？</dt>"
             "<dd>任一光伏板格正上方（同一 x,z 整列、y 更高处）存在非空气方块 → 整机 P=0，状态「遮挡」。平顶板在 y=4，上方必须露天；玻璃、树叶、半砖等非空气方块也算遮挡。"
             "棚下空间（面板格以下）不受影响 —— 那正是作物区。</dd>"
             "<dt>Q5：棚下作物加速为什么是 3/4096？</dt>"
             "<dd>Minecraft 的 <code>randomTick</code> 按 16³ 子区块每 tick 抽 3 个方块，即每个方块被抽中概率 3 / 4096。机器成型后对棚下 %d 个开放区空气格内每株未成熟作物再多掷一次同样概率的抽取并调用 "
             "<code>state.randomTick</code>，使作物每 tick 的随机刻期望从 1 次变 2 次 ⇒ 生长速度 ×2。常量 <code>CROP_GROWTH_EXTRA_ROLLS=3</code> / <code>CROP_GROWTH_EXTRA_DENOM=4096</code> / <code>CROP_GROWTH_MULT=2</code>。</dd>"
             "<dt>Q6：为什么是 9×5×7 / 63 块光伏板 / 4 根角柱 / 非空气 103 格？</dt>"
             "<dd>按返工意见：只要 4 个立柱（四角），只有立柱下方有底座、终端、电力接口 —— 9 宽 × 7 深刚好铺满 7 排 × 9 列 = 63 块水平光伏板（y=4 单层平顶）；"
             "普通全方块承托环 dz:steel（y=3，28 格：前后两排沿 x 各 9 格 + 左右两列各 5 格）在四角落在 4 根立柱（y=1..2，8 格）上；4 根立柱坐在 y=0 的 4 个柱脚格（K / FE / 2 格 dz:porcelain）上。"
             "非空气 103 / 315 = 32.7%%（≤ 55%%），柱脚地台 dz:porcelain 仅在 y=0（2 格）、承托环为 y=3 的通用全方块 dz:steel（28 格），dg 0 格；棚下开放区 212 个空气格（中央种植床 35 列 × 4 层全通透）。</dd>"
             "<dt>Q7：单件形态是怎么来的？</dt>"
             "<dd>光伏板 pv / pe 是光敏传感器式下 1/4 薄板（只占所在格下部 1/4：y 0..4、4px 高）：四边矮边框（全高 4px 的 1px 宽铝框环）+ 框内 1px 内底板 + 14×14 玻璃电池板（顶面 y=3，低于框顶 1px）；"
             "顶面整格 16×16 = 1px 铝框环 + 14×14 深蓝电池片 2×2 大格（棋盘格）+ 银栅线 + 斜向玻璃反光；pe 顶面改为 3 列大电池片 + 东侧铜汇流排，东侧面是铜母排板 + 电缆格兰头。"
             "板下 y=3 的承托环直接用 v5 通用件地台 dz:steel（1 盒 16×16×16 连纹全方块，28 格围成一圈），盒顶 y=16 直接托住薄板底面（板盒底 y=0 贴 y=3 格顶）；角柱 tr 是底法兰（全格 16×16×2 底板坐柱脚格）+ 四向斜撑 + 立柱 + 柱帽 + 托梁；"
             "东北 / 西北两个非接口柱脚直接用普通地台 dz:porcelain（统一暖瓷饰面）。全部 3 件每件 6 面独立手绘、3–7 色、无孤立像素、六面互不雷同。</dd>"
             "<dt>Q8：为什么不用折板顶 dg？为什么没有中柱／整排底座？</dt>"
             "<dd>棚顶就是 63 块水平光伏板本身（单层平顶、同一高度），加 dg 折板顶会遮住电池片、也违背「不滥用折板顶」红线（全机 dg = 0）。"
             "4 根角柱 + 一圈普通全方块承托环 dz:steel已能把 63 块板连成 1 个几何分量（板方框边框两两相贴），不需要中柱；y=0 只保留柱脚下的 4 格（K / FE / 2 个 dz:porcelain），"
             "棚下其余 59 格全空 —— 既满足「只有立柱下方有底座和终端还有电力接口」，也让棚下种植空间最大。</dd>"
             "</dl>" % (n_under,))

    A.append("<div class='foot'>机械动力：工法 · 新一系 · 太阳能光伏电站（光敏传感器式下 1/4 薄板 + 普通全方块承托环 dz:steel + 4 角柱）设计预览（%s）· 仅设计预览，未实装<br>"
             "生成器：<code>预览/新一系-太阳能光伏电站-20261229/gen_index.py</code> · 单文件离线（全部图片 base64 内嵌，0 外链）· "
             "数据来源：交接文件 DESIGN_BRIEF.md（冻结数值）、<code>工具/research_tree_data.py</code>、<code>src/main/resources/data/unit_operations/recipe/</code>（样件核对）、"
             "<code>ThermalPowerBalance.java</code>、<code>ThermalPowerSpec.java</code>、<code>MachineSpec.java</code> · "
             "<code>_work/solar_pv_plant/machine.json</code> + <code>parts.py</code></div>" % DATE)
    A.append("</div>")
    A.append("<script>document.querySelectorAll('nav.top a').forEach(a=>a.addEventListener('click',e=>{var t=document.querySelector(a.getAttribute('href'));if(t){e.preventDefault();t.scrollIntoView({behavior:'smooth'});}}));</script>")
    A.append("</body></html>")
    return "\n".join(A)


# ═══════════════════════════════════════════════════════════════════════════
# 设计说明（design.md）
# ═══════════════════════════════════════════════════════════════════════════
DESIGN_MD = """# 太阳能光伏电站 `solar_pv_plant` · 设计说明（4 角柱水平平顶光伏棚 + 柱脚底座/终端/接口 · 9×5×7）

> 设计预览 · 尚未实装。数值为冻结设计值（DESIGN_BRIEF.md §1）。2026-12-29 返工版 v5（光敏传感器式下 1/4 薄板 + 普通全方块承托环 + 4 角柱）：按用户意见「太阳能板类似于原版光敏传感器，方块是下四分之一的占据；太阳能板下方的方块换一种」——
> 光伏板为**类原版光敏传感器的薄型平板**（只占所在格下部 1/4：局部 y 0..4、4px 高；单层平顶 y=4，7 排 × 9 列 = 63 块，顶面 y=4.25 同一高度）；板下 y=3 用**普通全方块承托环 `dz:steel`**（v5 通用件地台，1 盒 16×16×16 连纹全方块，整圈统一钢灰饰面；28 格围成一圈矩形环，盒顶 y=16 直接托住板底不悬空），承托环四角落在**恰好 4 根角柱** `spv_trestle` 上（y=1..2，8 格）；
> 4 根立柱底下**只有 4 个柱脚格**（y=0）：西南 `K:S` 中控台 (0,0,6) 朝南、东南 `FE:E` 出电口 (8,0,6) 朝东、东北 `dz:porcelain` 普通地台 (8,0,0)、西北 `dz:porcelain` 普通地台 (0,0,0)；
> 不再有整排底座带（柱脚地台 `dz:porcelain` 仅在 y=0、2 格；承托环为 y=3 的 `dz:steel` 全方块 28 格，dz 合计 30 格）；**3 件**专属件 `v5s_spv_*` 盒表与每面 16×16 独立手绘贴图。

## 一、一句话定位

只靠太阳发电的后期大型清洁电站：9×5×7 四角柱水平平顶光伏棚（正面朝南 z=6，平顶 y=4，棚下 y=0..3 敞开可种作物），
**零消耗**（无燃料 / 无应力 / 无气 / 无液 / 无物品），整机仅 **2 个接口**（CONTROLLER + FE，都在 y=0 柱脚格上）。
发电随太阳高度按 **sin²** 曲线变化：`P(t) = round(65,536 × sin²(π·t / 12000))` FE/t（0 ≤ t < 12000），夜间 0；
**正午峰值 65,536 FE/t（8× 火电 8,192 = 4× 燃料电池 16,384）**、**日总 ≈ 393,216,000 FE/日**、24h 均摊 **16,384 FE/t**；FE 缓冲 **262,144 FE**（只出不进，`maxExtract = 65,536 FE/t`，正午满缓冲 4 刻抽空）。
机器成型后，棚下开放区的未成熟作物以 3/4096 概率追加一次 `randomTick` ⇒ **生长速度 ×2**。

## 二、签名剪影

- **9×5×7 四角柱水平平顶光伏棚**（x0..8 / y0..4 / z0..6，正面朝南 z=6；非空气 **103 / 315 = 32.7%**，空气 212 / 67.3%，dg 0 格；柱脚地台 dz:porcelain 仅在 y=0（2 格），承托环 dz:steel 在 y=3（28 格），dz 合计 30 格）：
  - **单层水平平顶（y=4，63 块水平光伏板）**：7 排（z=0..6）× 9 列（x=0..8），每排 x=0..7 为标准段 `pv`、x=8 为汇流端 `pe`（铜汇流排 / 电缆格兰头朝东）。每块是 16×16 光敏传感器式薄型平板（只占所在格下部 1/4：局部 y 0..4、4px 高）：四边矮边框（全高 4px 的 1px 宽铝框环）+ 框内 1px 内底板 + 14×14 玻璃电池板（顶面 y=3，低于框顶 1px）；板方框边框两两相贴，整片棚顶同一高度（顶面 y=4.25），板间以 1px 铝框接缝区分。
  - **普通全方块承托环 `dz:steel`（y=3，28 格）**：前后两排沿 x——z=0 与 z=6 两排各 9 格（x=0..8，共 18 格）；左右两列——x=0 与 x=8 两列各 5 格（z=1..5，共 10 格）；围成一圈中空（x=1..7 × z=1..5）的矩形框架。四角柱顶垫落在 4 根立柱顶托梁上，顶板顶面在 y=4.0 托起薄板底面。
  - **恰好 4 根角柱 `tr`（y=1..2，8 格）**：布置在棚顶四角下方——西南 (0,1..2,6)、东南 (8,1..2,6)、东北 (8,1..2,0)、西北 (0,1..2,0)。底法兰 + 四向斜撑 + 钢立柱 + 柱帽 + 顶托梁；全格 16×16 底板坐在 y=0 柱脚格上。
  - **y=0 只有 4 个柱脚格（仅立柱下方）**：西南 (0,0,6) `K:S` 中控台朝南（外圈朝外）· 东南 (8,0,6) `FE:E` 出电口朝东（外圈朝外）· 东北 (8,0,0) `dz:porcelain` 普通地台 · 西北 (0,0,0) `dz:porcelain` 普通地台。柱脚地台 dz:porcelain 仅 2 格（只铺 y=0）；y=3 承托环为 dz:steel 全方块 28 格；其余 59 格全空。
  - **棚下开放区**：x 0..8 × z 0..6 × y 0..3 中布局为「.」的空气格 **212 格**（y=0 59 / y=1 59 / y=2 59 / y=3 35）；中央种植床 x=1..7 × z=1..5（35 列）在 y=0..3 四层完全通透（140 格）。
- **全机 0 个折板顶 `dg`**（光伏板就是平顶），无实心墙；棚下留空通透。
- **正面 z=6**：最左 K 中控台柱脚 (0,0,6) · 最右 FE 出电口柱脚 (8,0,6)；y=1..2 两根前角柱 (0,·,6)/(8,·,6)；y=3 前排普通全方块承托环 dz:steel；y=4 平顶南缘。

## 三、主色饰面

- **主色：深蓝光伏玻璃 `gblue`**（1/2/3/4/5）：63 块水平光伏板顶面的电池片 + 银栅线 + 玻璃反光。
- **辅色：钢 / 铝框 `steel`**（k/x/s/S）：光伏板铝框与铝背肋、`tr` 角柱与斜撑、y=3 承托环 `dz:steel` 全方块 28 格。
- **柱脚地台：暖瓷 `porcelain`**（p/P/Q）：y=0 西北 (0,0,0) 与东北 (8,0,0) 两个柱脚的 `dz:porcelain` 普通地台（仅 2 格，统一饰面）。
- **点缀：紫铜 `copper`**（c/C：光伏板接线盒铜端子 / 直流电缆、`pe` 铜汇流排 / 铜母排板、`tr` 接地端子与柱身铜排）+ **琥珀 A**（状态灯 / 警示牌 / 铭牌）。
- 3 件专属件每件每面 16×16 独立手绘、每面 3–7 色、无孤立像素、亮部 ≤ 238、六面互不雷同（不复制 / 不旋转 / 不镜像）。

## 四、逐层说明

> x 0..8 西→东；z 0..6 北（后）→ 南（前 / 正面 z=6）；y 0..4 下→上。非空气 103 / 315 = 32.7%（空气 212）；柱脚地台 dz:porcelain 仅在 y=0（2 格），承托环 dz:steel 在 y=3（28 格）；dg 0 格。

**y=0 · 4 个柱脚格（仅立柱下方：K + FE + 2 个 dz:porcelain 地台；其余 59 格全空）**

```
z=0  dz:porcelain . . . . . . . dz:porcelain
z=1  . . . . . . . . .
z=2  . . . . . . . . .
z=3  . . . . . . . . .
z=4  . . . . . . . . .
z=5  . . . . . . . . .
z=6  K:S . . . . . . . FE:E
```

- 西南 (0,0,6) `K:S 中控台` 朝南 + 东南 (8,0,6) `FE:E 出电口` 朝东（两接口曼哈顿距离 8）+ 东北 (8,0,0) `dz:porcelain` 普通地台 + 西北 (0,0,0) `dz:porcelain` 普通地台；4 根立柱分别立于这 4 格之上。
- 柱脚地台 dz 仅这一层 2 格（暖瓷统一饰面），其余 59 格全空 —— 不再有整排底座带。

**y=1 · 4 根角柱底层（4 格；其余 59 格全空）**

```
z=0  tr:N . . . . . . . tr:N
z=1  . . . . . . . . .
z=2  . . . . . . . . .
z=3  . . . . . . . . .
z=4  . . . . . . . . .
z=5  . . . . . . . . .
z=6  tr:N . . . . . . . tr:N
```

**y=2 · 4 根角柱上层（4 格；其余 59 格全空）**

```
z=0  tr:N . . . . . . . tr:N
z=1  . . . . . . . . .
z=2  . . . . . . . . .
z=3  . . . . . . . . .
z=4  . . . . . . . . .
z=5  . . . . . . . . .
z=6  tr:N . . . . . . . tr:N
```

- 4 根立柱各 2 格高（y=1..2；顶托梁顶面在 y=3.0），底法兰坐在 y=0 柱脚格顶面。

**y=3 · 普通全方块承托环 dz:steel（v5 通用件地台全方块，连纹；28 格：前后两排 z=0 / z=6 各 9 格 + 左右两列 x=0 / x=8 各 5 格；其余 35 格全空）**

```
z=0  dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel
z=1  dz:steel . . . . . . . dz:steel
z=2  dz:steel . . . . . . . dz:steel
z=3  dz:steel . . . . . . . dz:steel
z=4  dz:steel . . . . . . . dz:steel
z=5  dz:steel . . . . . . . dz:steel
z=6  dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel
```

- 四角柱顶垫落在 4 根立柱顶托梁上，顶板顶面在 y=4.0，托起薄板底面；框架中空 x=1..7 × z=1..5（35 格）全空。

**y=4 · 光敏传感器式薄型光伏板（只占所在格下部 1/4：局部 y 0..4、4px 高；63 格：7 排 × 9 列）**

```
z=0  pv:N pv:N pv:N pv:N pv:N pv:N pv:N pv:N pe:N
z=1  pv:N pv:N pv:N pv:N pv:N pv:N pv:N pv:N pe:N
z=2  pv:N pv:N pv:N pv:N pv:N pv:N pv:N pv:N pe:N
z=3  pv:N pv:N pv:N pv:N pv:N pv:N pv:N pv:N pe:N
z=4  pv:N pv:N pv:N pv:N pv:N pv:N pv:N pv:N pe:N
z=5  pv:N pv:N pv:N pv:N pv:N pv:N pv:N pv:N pe:N
z=6  pv:N pv:N pv:N pv:N pv:N pv:N pv:N pv:N pe:N
```

- 单层水平平顶：7 排 × 9 列 = 63 块水平光伏板（56 pv + 7 pe）；板方框边框两两相贴，整片棚顶同一高度，板间 1px 铝框接缝。

**用件统计**：`pv:N`×56（spv_panel）、`pe:N`×7（spv_panel_end）、`tr:N`×8（spv_trestle，4 根 × 2 格）、`dz:porcelain`×2（仅 y=0 西北 (0,0,0) / 东北 (8,0,0) 柱脚地台）、`dz:steel`×28（y=3 承托环，通用全方块），另中控台 K ×1、FE 口 ×1 = 103 格；模型盒子 474、接触边 1309、几何分量 1（悬空 0）。
棚下开放区（x 0..8 × z 0..6 × y 0..3 中的「.」格）212 格：y=0 59 / y=1 59 / y=2 59 / y=3 35；中央种植床 x 1..7 × z 1..5（35 列）在 y=0..3 四层完全通透。

## 五、接口表（坐标 (x,y,z) · facing）

| 接口 | 角色 | 坐标 | facing | 方块 | 说明 |
|---|---|---|---|---|---|
| `CONTROLLER` | `CONTROLLER` | `(0,0,6)` | S 朝南 | `machine_console_solar_pv_plant` | 西南角柱脚 (0,0,6)（立柱 (0,1..2,6) 立于其上）· 简化终端 GUI：只显示 24h 制时间 + 当前发电量 P(t) FE/t + 内置电池蓄电量（+ 极简状态字），无槽位无罐无进度条；护目镜 / 潜行空手右键可读 |
| `FE` | `FE` | `(8,0,6)` | E 朝东 | `machine_fe_port` | 东南角柱脚 (8,0,6)（立柱 (8,1..2,6) 立于其上）· 纯输出（`maxReceive=0`；缓冲 262,144 FE；`maxExtract=65,536 FE/t`；正午满缓冲 4 刻抽空） |

2 个接口均在 y=0 柱脚格上外圈朝外（朝外一格 (0,0,7) / (9,0,6) 在占地外且为空气），曼哈顿距离 |0−8|+|6−6| = **8 ≥ 2**。另两个柱脚格为普通地台 `dz:porcelain` (8,0,0) 与 (0,0,0)。整机无应力口、无气体口、无流体口、无物品口。

## 六、3 件全新专属件（全部 `facing="4"` / 布局以 `:N` 摆放；承托环与两个非接口柱脚用通用件 `dz`）

| token | pid | 方块 id | 中文 / 英文 | 盒数 | 造型要点 |
|---|---|---|---|---|---|
| `pv` | `spv_panel` | `v5s_spv_panel` | 光伏板·标准段 / PV Panel | 6 | **光敏传感器式下 1/4 薄板**（只占所在格下部 1/4：y 0..4、4px 高，顶面 y=4.25）：四边矮边框（全高 4px 的 1px 宽铝框环，北/南/西/东 4 盒）+ 框内 1px 内底板 + 14×14 玻璃电池板（顶面 y=3，低于框顶 1px）。顶面整格 16×16 = 1px 铝框环 + 14×14 深蓝电池片 2×2 大格（棋盘格）+ 银栅线 + 斜向玻璃反光；南 / 北 / 东 / 西侧面贴图只在下方 4 行（rows 12..15）画薄边（铝框 + 铜汇流端子 / 琥珀铭牌 / 铜缆引出 / 接地铜钉）；底面整格背板（电池背面网格 + 背肋 + 接线盒 + 安装压块 + 铜电缆）；板底直接贴承托环顶 y=16，不悬空 |
| `pe` | `spv_panel_end` | `v5s_spv_panel_end` | 光伏板·汇流端 / PV Panel (Junction End) | 6 | 同形下 1/4 薄板（6 盒：四边矮边框 + 内底板 + 14×14 玻璃电池板）：顶面 2×2 窄大格电池片 + 东侧铜汇流排（cols 12..13）+ 压块；东侧面薄边铜母排板（6×2）；南面铜汇流排引出、北面铜端子 + 琥珀铭牌、西面接地铜钉 + 琥珀警示；底面背板 + 铜电缆 |
| `tr` | `spv_trestle` | `v5s_spv_trestle` | 高架支架 / 角柱 / Elevated Trestle | 8 | 角柱（布局恰 4 根）：底法兰（全格 16×16×2 底板，坐 y=0 柱脚格）+ 四向斜撑 / 柱脚加劲 + 钢立柱（6×10×6）+ 柱帽 + 顶托梁（12×12×2）；y=0..16 贯通，两层叠成带法兰箍节的立柱。南面斜撑三角筋 + 铜接地端子，北面爬梯横档 + 沿柱直流电缆，东面柱身铜排，西面琥珀警示牌，顶面托板 + 中心托槽 + 铜垫，底面锚板 |

**朝向约定**：三件按「南面 = 正面、东面 = +X」手绘（`parts.py` 的 raw south = 正面，east = +X），布局全部以 `:N`（facing 0，不旋转）摆放，因此板面朝上、正面朝世界南面（z 方向 +）、东面朝世界 +X；`pe` 的东端铜汇流排 / 铜母排板朝东、`tr` 的铜排 / 电缆朝东。

## 七、发电公式、曲线数值与 FE 输出

- 世界时间 `t = dayTime % 24000`（0 日出 06:00、6000 正午 12:00、12000 日落 18:00、18000 午夜 00:00）。
- `0 ≤ t < 12000`：`P(t) = round(65,536 × sin²(π·t / 12000))` FE/t；`12000 ≤ t < 24000`：`P(t) = 0`。
- 关键点：t=0 → 0；t=3000（09:00）→ 32,768；t=4000（10:00）→ 49,152；t=5000（11:00）→ 61,146；t=6000（12:00 正午）→ 65,536；t=9000（15:00）→ 32,768；t=12000（18:00）→ 0；t=18000（00:00）→ 0。

| t = dayTime % 24000 | Minecraft 日钟 | sin²(π·t/12000) | P(t) FE/t | 说明 |
|---|---|---|---|---|
| 0 | 06:00 | 0.0000 | 0 | 日出 · P=0 |
| 2000 | 08:00 | 0.2500 | 16,384 | 1/4 峰值 |
| 3000 | 09:00 | 0.5000 | 32,768 | 半功率（sin²45°） |
| 4000 | 10:00 | 0.7500 | 49,152 | 3/4 峰值（sin²60°） |
| 5000 | 11:00 | 0.9330 | 61,146 | 93.3% 峰值（sin²75°） |
| 6000 | 12:00 | 1.0000 | 65,536 | 正午峰值（sin²90°） |
| 7000 | 13:00 | 0.9330 | 61,146 | 对称回落 |
| 8000 | 14:00 | 0.7500 | 49,152 | 3/4 峰值 |
| 9000 | 15:00 | 0.5000 | 32,768 | 半功率 |
| 10000 | 16:00 | 0.2500 | 16,384 | 1/4 峰值 |
| 12000 | 18:00 | 0.0000 | 0 | 日落 · 夜间开始 |
| 18000 | 00:00 | 0.0000 | 0 | 午夜 · 夜间（P=0） |

- 日总 ≈ **393,216,000 FE/日**（65,536 × 0.5 × 12,000，∫₀¹²⁰⁰⁰ sin²(πt/12000) dt = 12000/2）；24h 均摊 **16,384 FE/t**。
- 峰值 65,536 FE/t = 8× 火电 8,192 = 4× 燃料电池 16,384。
- FE 缓冲 262,144 FE（只出不进，FE 口 `maxReceive=0`、`maxExtract=65,536 FE/t`；正午满缓冲 4 刻抽空）。
- **勘误**：DESIGN_BRIEF §1 把 t=5000 写作 61,141，与公式不符 —— 65,536 × sin²(75°) = 61,145.92 → round = **61,146**；本设计按公式实算，断言 P(5000)=61146。另 Minecraft 日钟 t=0 为 06:00，故 t=3000/4000/5000/6000 对应 09:00/10:00/11:00/12:00。

## 八、状态机（5 态）与遮挡判定

| 优先级 | 状态 | 中文 | 触发条件 | 行为 |
|---|---|---|---|---|
| 1 | `UNFORMED` | 未成型 | 结构未通过成型检测 | P=0；不注入 FE；棚下作物加速不生效 |
| 2 | `OCCLUDED` | 遮挡 | 任一光伏板格正上方（同一 x,z 整列 y 更高处）存在非空气方块 | 整机 P=0 |
| 3 | `NIGHT` | 夜间 | t = dayTime % 24000 ≥ 12000 | P=0 |
| 4 | `FE_FULL` | 缓冲满 | FE 缓冲已达 262,144 FE | 不注入（太阳发电量仍按公式显示）；抽走后当刻恢复 |
| 5 | `RUNNING` | 运行中 | 成型 + 露天 + 白天 + 缓冲有余量 | 注入 min(P(t), 余量)；正午 P=65,536 仍显示运行中并标注「正午峰值」 |

- 遮挡：对每个光伏板格（y=4）从 y+1 向上检查至建筑高度，遇非空气方块即 OCCLUDED；建议缓存，状态变化 / 每秒刷新。

## 九、棚下种植加速

- 棚下开放区 = 机器占地内部（x 0..8 × z 0..6）、平顶正下方、布局为「.」的空气格：**212 格**（y=0 59 / y=1 59 / y=2 59 / y=3 35）；中央种植床 x 1..7 × z 1..5（35 列）在 y=0..3 四层完全通透（140 格）；最外圈在 y=3 被普通全方块承托环 dz:steel覆盖，y=0..2 仍开放。
- 成型时每 tick 对区内每株**未成熟**作物以 `3 / 4096` 概率追加调用一次 `state.randomTick(level, pos, random)`（= 16³ 子区块随机刻选取概率 ⇒ 生长速度 **×2**）；只处理 `CropBlock / StemBlock / NetherWartBlock` 等作物类；成熟 / 非作物跳过；未成型不生效。
- 常量：`CROP_GROWTH_EXTRA_ROLLS = 3` / `CROP_GROWTH_EXTRA_DENOM = 4096` / `CROP_GROWTH_MULT = 2`。
- 采光：平顶板覆盖整片棚顶，实装时建议光伏板方块 `lightBlock=0` / 不遮挡天空光，让棚下作物拿到日光；或由玩家补光。

## 十、终端显示

- 中控台 GUI（`machine_console_solar_pv_plant`）为**简化版**（180×108 单面板）：只保留三个读数 —— **24h 制时间**（直接显示，如 11:00 / 12:00；t = dayTime % 24000 → 06:00 + t/1000 小时）、**当前发电量 P(t) FE/t**（大号读数，P(t) = round(65,536 × sin²(π·t/12000))，夜间 0）、**内置电池蓄电量**（FE 缓冲存量 / 262,144，如 196,608 / 262,144 FE，附一条细琥珀色电量条）；另保留极简标题条与一行极简状态字（5 态 LED，正午标「正午峰值」）。**无物品槽、无流体罐、无应力条、无燃料、无日间进度条**；像素级样张见 `预览/太阳能光伏电站GUI-20261229/`。
- 护目镜（`IHaveGoggleInformation`）与潜行空手右键：同三项读数（24h 制时间 · 当前发电量 · 内置电池蓄电量）+ 状态。

## 十一、与火力发电机组 / 燃料电池对比

| 对比项 | 火力发电机组 `thermal_power_unit`（已实装） | 太阳能光伏电站 `solar_pv_plant`（设计预览） |
|---|---|---|
| 研究 | thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s | solar_power · P3 r6 · metal · 16 卡 / 24,000 FE / 150 s（建议） |
| 尺寸 / 非空气 | 13×9×6 / 382 格 | 9×5×7 / 103 格（包围盒 315；非空气 32.7% / 空气 212；柱脚地台 dz:porcelain 仅 y=0 2 格、承托环 dz:steel 全方块 y=3 28 格、dg 0 格） |
| 峰值 / 缓冲 | 8,192 FE/t（封顶）/ 128,000 FE | 65,536 FE/t（正午，8× 火电）/ 262,144 FE（正午满缓冲 4 刻） |
| 日发电口径 | 按燃料逐批 | ≈ 393,216,000 FE/日；24h 均摊 16,384 FE/t（= 火电 2×） |
| 输入 | 物品燃料 + 液体燃料 + 水 | 无（只靠太阳；零消耗） |
| 接口 | 4：CONTROLLER / ITEM_IN / FLUID_IN / FE | 2：CONTROLLER (0,0,6) / FE (8,0,6)（都在 y=0 柱脚格） |
| 其他条件 | 无 | 须露天（遮挡 P=0）；成型后棚下 212 格作物 ×2 生长 |
| 占地功率密度（峰值） | 21.45 FE/t/非空气格（包围盒 11.67） | 636.27 FE/t/非空气格（包围盒 208.05）；按 24h 均摊 159.07 / 52.01 |
| 定位 | 前期到中期主力：吃料便宜、搭好就烧 | 后期高峰值清洁电源 + 农业复合（agrivoltaics） |

## 十二、研究节点（建议）

- 节点：`solar_power`（太阳能光伏 · metal 分支 · **P3 r6** · 16 卡 / 24,000 FE / 150 s · 样件 `unit_operations:silicon_wafer` 硅片）
- 前置：`fuel_cell_power`（P3 r5，新一系燃料电池前置节点，待实装）、`crystal_puller`（P2 r4）、`tier_10um`（P3 r5）、`polisher`（P1 r2）
- 解锁：中控台 `machine_console_solar_pv_plant` + 3 件 `v5s_spv_*` 专属件 + `solar_pv_plant` 机器登记 + 蓝图 / 手册条目
- `MACHINE_STAGE['solar_pv_plant'] = 'P3'`；`MACHINE_SPEC['solar_pv_plant'] = (103, 212, 0)`。

## 十三、实装落点与验证清单（拍板后）

- 新增：`multiblock/SolarPvPlantSpec.java`、`block/SolarPvPlantConsoleBlock.java`、`blockentity/SolarPvPlantBlockEntity.java`（FE 262,144 只出不进；P(t) 按 dayTime；遮挡检测；5 态；棚下 212 格开放区作物 +3/4096 追加 randomTick）、`menu/SolarPvPlantMenu.java`、`client/SolarPvPlantScreen.java`（专用 GUI，无槽位无罐）
- 注册：`ModV5Blocks` 追加 5 个 `v5s_spv_*`；`ModBlockCapabilities` FE 口分派加 `SolarPvPlantBlockEntity` 分支；`ModCreativeTabs`；`ClientSetup`
- 资源：3 件专属件方块状态 / 模型 / 贴图（`parts.py` → 生成器）；光伏板为非满格模型，建议 `lightBlock=0`；中控台配方 `craft_machine_console_solar_pv_plant`（建议）、lang、掉落表、JEI、手册、蓝图「太阳能光伏电站蓝图.nbt」
- 研究：`工具/research_tree_data.py` 追加 `solar_power`；`MACHINE_STAGE` / `MACHINE_CONSOLE_RID` / `MACHINE_SPEC`；`ResearchUiLayout.NODE_COUNT` +1；重跑 `gen_research_tree.py` / `reachability.py`
- 静态校验：`check_model_solid` / `check_model_faces` / `check_blockstates` / `check_lang_keys` / `check_blueprint_installer`；`check_energy_sink.py --selftest`
- 构造冒烟：SolarPvPlantSpec + ConsoleBlock + BE + Menu / Screen；5 个 `v5s_spv_*` 注册
- 实机手测：9×5×7 成型；2 接口朝向与反查；P(t) 各关键点；遮挡 / 夜间 / 缓冲满 / 运行中；FE 只出不进；正午满缓冲 4 刻；棚下作物 ×2（未成型无效）；蓝图放置；JEI；手册

## 十四、返工说明与偏离

1. **4 根角柱 + 普通全方块承托环**：恰好 4 根角柱 `tr`（(0,0) (8,0) (0,6) (8,6)，y=1..2，共 8 格）；板下 y=3 用 v5 通用件地台 `dz:steel`（1 盒 16×16×16 连纹全方块，整圈统一钢灰饰面）铺成 28 格矩形承托环（前后两排 z=0 / z=6 各 9 格 + 左右两列 x=0 / x=8 各 5 格，中空 x=1..7 × z=1..5）；盒顶 y=16 直接托住 y=4 薄板底面 → 整机几何分量 1、悬空 0。
2. **只有立柱下方有 4 个柱脚格（y=0）**：西南 `K:S` 中控台 (0,0,6) 朝南 · 东南 `FE:E` 出电口 (8,0,6) 朝东 · 东北 `dz:porcelain` 普通地台 (8,0,0) · 西北 `dz:porcelain` 普通地台 (0,0,0)；柱脚地台 dz:porcelain 仅 2 格（只铺 y=0），dz 合计 30 格（y=0 柱脚 2 + y=3 承托环 28）；不再有整排底座带，也没有专用箱件。
3. **光伏板为光敏传感器式下 1/4 薄板**：pv / pe 盒表 6 盒（四边矮边框（全高 4px 的 1px 宽铝框环）+ 框内 1px 内底板 + 14×14 玻璃电池板，顶面 y=3，低于框顶 1px），局部 y 只占 0..4（4px 高，世界顶面 y=4.25）；顶面整格画 1px 铝框环 + 2×2 大格深蓝电池片 + 银栅线 + 斜向玻璃反光；侧面贴图只在 rows 12..15 画薄边；底面整格背板（背面网格 + 背肋 + 接线盒 + 压块 + 铜电缆）；每面 3–7 色、无孤立像素、六面互不雷同。板底 y=0 直接贴 y=3 格顶 y=16，不悬空。
4. **专属件 3 件**：`spv_panel`（pv）/ `spv_panel_end`（pe）/ `spv_trestle`（tr）；原 5 件中的承托梁件与箱体件两件均已弃用并从 parts.py / 布局 / 图鉴 / 文档 / summary / out/parts 移除。
5. **非空气 103 / 315 = 32.7%**（≤ 55%，≥ 30%）；各层格数 y0 4 / y1 4 / y2 4 / y3 28 / y4 63；模型盒子 474、接触边 1309；几何分量 1、悬空 0；0 个 dg。
6. **棚下开放区 212 格**（y=0 59 / y=1 59 / y=2 59 / y=3 35）；中央种植床 x=1..7 × z=1..5（35 列）在 y=0..3 四层完全通透（140 格）。
7. **t=5000 数值勘误**：brief 列 61,141，按公式 65,536 × sin²(75°) = 61,145.92 → **61,146**；其余关键点 0 / 32,768 / 49,152 / 65,536 / 32,768 / 0 与 brief 一致。日钟 t=0 = 06:00，故 t=3000/4000/5000/6000 = 09:00/10:00/11:00/12:00。

"""


def build_plan(machine, report, SP):
    st = report["stats"]
    pid_cnt = st["pid_cnt"]
    P = []
    tc = token_counts(machine.get("layout", ""))
    n_used_kit = sum(1 for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0)
    layers = RD.parse_grid(machine["layout"])
    under, open_layers = under_canopy_set(layers)
    n_under = len(under)
    by_y = [sum(1 for _, y, _ in under if y == k) for k in range(4)]
    P.append("# 新一系 · 太阳能光伏电站 solar_pv_plant（4 角柱水平平顶光伏棚 + 柱脚底座/终端/接口 · 9×5×7）· 层图与设计说明（%s）\n" % DATE)
    P.append("> 1 台（太阳能光伏电站 / Solar Photovoltaic Power Plant · 只靠太阳发电 · 零消耗 · 仅 2 接口）· 沿用新一系 v5 通用件（19 件 / 35 个方块 id，本机用到 %d 件：dz —— dz:porcelain 柱脚地台 2 格 + dz:steel 承托环 28 格）+ 3 件全新专属件 `v5s_spv_panel` / `v5s_spv_panel_end` / `v5s_spv_trestle` · **只设计 + 预览（设计预览 · 尚未实装）**\n" % n_used_kit)
    P.append("> **返工版 v6（光敏传感器式下 1/4 薄板 + 普通全方块承托环 + 4 角柱 + 3 专属件）**：9×5×7 四角柱水平平顶光伏棚 —— y=4 单层水平平顶 7 排 × 9 列 = 63 块水平光伏板（x=0..7 标准段 `pv` · x=8 汇流端 `pe`，只占所在格下部 1/4 的薄型平板 = 四边矮边框 + 框内 1px 内底板 + 14×14 玻璃电池板，顶面 2×2 大格电池片）；"
             "y=3 普通全方块承托环 `dz:steel`（v5 通用件地台全方块，1 盒 16×16×16 连纹，整圈统一钢灰饰面；28 格 = 前后两排 z=0 / z=6 各 9 格 + 左右两列 x=0 / x=8 各 5 格，盒顶 y=16 直接托住板底）；y=1..2 恰好 4 根角柱 `tr`（(0,0) (8,0) (0,6) (8,6) · 共 8 格）；"
             "y=0 只有 4 个柱脚格：K (0,0,6) 朝南 + FE (8,0,6) 朝东 + dz:porcelain (8,0,0) + dz:porcelain (0,0,0)（柱脚地台 dz:porcelain 仅 2 格，不再有整排底座带；承托环为 y=3 的 dz:steel 全方块 28 格；dz 合计 30 格）；"
             "棚下开放区 %d 个空气格（y=0 %d / y=1 %d / y=2 %d / y=3 %d）；非空气 %d / %d = %.1f%%（空气 %d），0 个 dg。\n"
             % (n_under, by_y[0], by_y[1], by_y[2], by_y[3], N_SOLID, N_TOTAL, 100.0 * N_SOLID / N_TOTAL, N_TOTAL - N_SOLID))
    P.append("> 预览：`预览/新一系-太阳能光伏电站-20261229/index.html` · 生成器：`预览/新一系-太阳能光伏电站-20261229/gen_index.py`（幂等；重跑会重渲染视角 + 重写 index.html / _plan.md / design.md / summary.json）\n")
    P.append("> 数据来源：交接文件 DESIGN_BRIEF.md（冻结数值）、`工具/research_tree_data.py`、`src/main/resources/data/unit_operations/recipe/`（样件核对）、`ThermalPowerBalance.java`、`ThermalPowerSpec.java`、`MachineSpec.java`。\n")
    P.append("\n## 新一系 v5 通用件（%d 件）\n" % len(kit.PARTS))
    P.append("| token | 名称 | 朝向 | 饰面 | 连纹 | 盒子 | 用途 |\n|---|---|---|---|---|---|---|")
    for p in kit.PARTS:
        conn = "、".join("%s(%s)" % (k[0].upper(), v) for k, v in p["conn"].items()) or "—"
        boxes = " ".join("(%d,%d,%d)-(%d,%d,%d)" % b for b in p["boxes"])
        P.append("| `%s` | %s / %s | %s | %s | %s | %d 盒: %s | %s |" % (
            p["token"], p["zh"], p["en"], p["facing"],
            ("5 种，默认 %s" % p["base_fin"]) if p["fins"] else p["base_fin"], conn,
            len(p["boxes"]), boxes, p["desc"]))
    P.append("")
    P.append("\n---\n\n## %s\n" % MID)
    P.append("- 中文名：%s · 英文：%s · 族：新一系 v5 通用件（dz:porcelain 柱脚地台 2 格 + dz:steel 承托环 28 格）+ 3 件全新专属件 · 阶段：P3（建议 `MACHINE_STAGE['solar_pv_plant'] = 'P3'` · 研究节点 `solar_power` · metal · P3 r6）\n"
             % (machine.get("zh"), machine.get("en")))
    P.append("- 尺寸：%d×%d×%d（宽×高×深；x0..%d / y0..%d / z0..%d，正面朝南 z=%d）· 非空气 %d 格（空气 %d）· 模型盒子 %d · 接触边 %d · 几何分量 %d（悬空 %d）· 峰值功率密度 65,536 ÷ %d = %.2f FE/t/非空气格（包围盒 %.2f）；24h 均摊 16,384 → %.2f / %.2f\n"
             % (SIZE[0], SIZE[1], SIZE[2], SIZE[0] - 1, SIZE[1] - 1, SIZE[2] - 1, SIZE[2] - 1,
                st["n_solid"], st["total"] - st["n_solid"], st["n_boxes"], st["n_edges"], st["n_geo_components"], st.get("n_geo_floating", 0),
                st["n_solid"], PEAK_FE / st["n_solid"], PEAK_FE / st["total"], AVG24_FE / st["n_solid"], AVG24_FE / st["total"]))
    P.append("- 状态：**设计预览 · 尚未实装**（只设计 + 预览，机器未写入 src / 未构建 / 未部署 / 未 commit）\n")
    P.append("- 接口（仅 2 格，都在 y=0 柱脚格上外圈朝外，曼哈顿距离 8）：\n")
    for k in PORT_ORDER:
        pm = PORT_META[k]
        P.append("  - `%s` (%d,%d,%d) 朝%s（%s）· `%s` —— %s\n"
                 % (k, pm["pos"][0], pm["pos"][1], pm["pos"][2], {"N": "北", "E": "东", "S": "南", "W": "西"}[pm["face"]], pm["face"], pm["block"], pm["zh"]))
    P.append("- 专属特殊件（3 件全新，全部 `facing=\"4\"` / 布局以 `:N` 摆放，模型南面 = 世界南面 / 板面朝上）：\n")
    for x in SP:
        P.append("  - `%s` %s（token `%s`，%d 盒，方块 `%s`，布局用量 %d 格）：%s\n"
                 % (x["pid"], x.get("zh", ""), x["token"], len(x["boxes"]), SPECIAL_BLOCK[x["pid"]], pid_cnt.get(x["pid"], 0), x.get("desc", "")))
    sp_zh = {p["token"]: p.get("zh", p["token"]) for p in SP}

    def _disp(tok):
        base = tok.split(":")[0]
        if base in kit.TOK2PID:
            return tok_zh(pretty_tok(tok))
        return sp_zh.get(base, base)

    P.append("- 用件（按「基础件 + 饰面」计格）：%s，另中控台 ×1、FE 口 ×1 = %d 格\n" % ("、".join(
        "%s×%d" % (_disp(t), n) for t, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0]))
        if t.split(":")[0] in kit.TOK2PID or t.split(":")[0] in sp_zh), st["n_solid"]))
    P.append("- 运行（冻结设计值）：P(t) = round(65,536 × sin²(π·t/12000)) FE/t（0 ≤ t < 12000；t = dayTime %% 24000），夜间 0；峰值 65,536 FE/t（正午，= 8× 火电 8,192 = 4× 燃料电池 16,384）；日总 ≈ 393,216,000 FE/日；24h 均摊 16,384 FE/t；FE 缓冲 262,144（只出不进；maxExtract 65,536；正午满缓冲 4 刻）；5 态；棚下开放区 %d 空气格作物 ×2（+3/4096 追加 randomTick）。\n" % n_under)
    P.append("\n### 层图\n\n```\n%s\n```\n" % machine.get("layout", ""))
    P.append("\n### 层图说明\n\n")
    for y in range(SIZE[1]):
        title, desc = LAYER_INFO[y]
        d = re.sub(r"<[^>]+>", "", desc)
        P.append("- **%s**：%s\n" % (title, d))
    P.append("\n### 接口表\n\n")
    P.append("| 接口 | 角色 | 坐标 (x,y,z) | facing | 方块 | 作用 / 说明 |\n|---|---|---|---|---|---|")
    for k in PORT_ORDER:
        pm = PORT_META[k]
        P.append("| `%s` | `%s` | `(%d,%d,%d)` | %s %s | `%s` | %s |"
                 % (k, pm["role"], pm["pos"][0], pm["pos"][1], pm["pos"][2], pm["face"], pm["face_zh"], pm["block"], pm["desc"].replace("|", "\\|")))
    P.append("\n整机只有 CONTROLLER (0,0,6) 与 FE (8,0,6) 两个接口，都在 y=0 四角柱脚格上；FE 为 `machine_fe_port` 纯输出（`maxReceive=0`、`maxExtract=65,536 FE/t`）。\n")
    P.append("\n### 发电曲线与关键时间点（冻结设计值）\n\n")
    P.append("| t = dayTime % 24000 | Minecraft 日钟 | sin²(π·t/12000) | P(t) FE/t | 说明 |\n|---|---|---|---|---|")
    for t, note in KEY_POINTS:
        if t == 11000:
            continue
        P.append("| %s | %s | %.4f | %s | %s |" % (fmt(t), mc_clock(t), pv_power(t) / float(PEAK_FE), fmt(pv_power(t)), note))
    P.append("\n- 日总 = 65,536 × 0.5 × 12,000 = **393,216,000 FE/日**；24h 均摊 **16,384 FE/t**；FE 缓冲 262,144（正午满缓冲 4 刻抽空）。")
    P.append("- 勘误：DESIGN_BRIEF 把 t=5000 写作 61,141，按公式 65,536 × sin²(75°) = 61,145.92 → **61,146**；日钟 t=0 为 06:00，故 t=3000/4000/5000/6000 = 09:00/10:00/11:00/12:00。\n")
    P.append("\n### 棚下种植加速\n\n")
    P.append("- 棚下开放区（x 0..8 × z 0..6 × y 0..3 中布局为「.」的格）：**%d 格**（y=0 %d / y=1 %d / y=2 %d / y=3 %d）；中央种植床 x=1..7 × z=1..5（35 列）在 y=0..3 四层完全通透（140 格）。\n" % (n_under, by_y[0], by_y[1], by_y[2], by_y[3]))
    P.append("- 成型时每 tick 对区内每株未成熟作物以 3 / 4096 概率追加调用一次 `state.randomTick(level, pos, random)` ⇒ 生长速度 ×2；只处理 `CropBlock / StemBlock / NetherWartBlock` 等作物类；成熟 / 非作物跳过；未成型不生效。")
    P.append("- 常量：`CROP_GROWTH_EXTRA_ROLLS = 3` / `CROP_GROWTH_EXTRA_DENOM = 4096` / `CROP_GROWTH_MULT = 2`。\n")
    P.append("\n### 与火力发电机组对比\n\n")
    P.append("| 项 | 火力发电机组 thermal_power_unit（已实装） | 太阳能光伏电站 solar_pv_plant（设计预览） |\n|---|---|---|")
    P.append("| 研究 | thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s | solar_power · P3 r6 · metal · 16 卡 / 24,000 FE / 150 s（建议） |")
    P.append("| 尺寸 / 非空气 | 13×9×6 / 382 | 9×5×7 / %d（包围盒 315；非空气 %.1f%% / 空气 %d；柱脚地台 dz:porcelain 仅 y=0 2 格、承托环 dz:steel 全方块 y=3 28 格、dg 0 格） |" % (N_SOLID, 100.0 * N_SOLID / N_TOTAL, N_TOTAL - N_SOLID))
    P.append("| 峰值 / 缓冲 | 8,192 FE/t / 128,000 FE | 65,536 FE/t（正午）/ 262,144 FE |")
    P.append("| 日发电 / 均摊 | 按燃料逐批 | ≈ 393,216,000 FE/日；24h 均摊 16,384 FE/t |")
    P.append("| 输入 | 物品燃料 + 液体燃料 + 水 | 无（只靠太阳） |")
    P.append("| 接口 | 4：CONTROLLER / ITEM_IN / FLUID_IN / FE | 2：CONTROLLER (0,0,6) / FE (8,0,6)（y=0 柱脚格） |")
    P.append("| 其他条件 | 无 | 须露天（遮挡 P=0）；棚下 212 格作物 ×2 生长 |")
    P.append("| 占地功率密度（峰值） | 21.45 FE/t/非空气格（包围盒 11.67） | %.2f FE/t/非空气格（包围盒 %.2f）；24h 均摊 %.2f / %.2f |" % (PEAK_FE / N_SOLID, PEAK_FE / N_TOTAL, AVG24_FE / N_SOLID, AVG24_FE / N_TOTAL))
    P.append("\n### 研究节点与门禁（建议）\n\n")
    P.append("- `solar_power`（太阳能光伏 · metal · **P3 r6** · 16 卡 / 24,000 FE / 150 s · 样件 `unit_operations:silicon_wafer`）")
    P.append("- 前置：`fuel_cell_power`（P3 r5）、`crystal_puller`（P2 r4）、`tier_10um`（P3 r5）、`polisher`（P1 r2）")
    P.append("- 解锁：**太阳能光伏电站中控台 + 3 件 `v5s_spv_*` 全新专属件（panel / panel_end / trestle）+ solar_pv_plant 机器登记 + 蓝图 / 手册条目**")
    P.append("- `MACHINE_STAGE['solar_pv_plant'] = 'P3'`；`MACHINE_SPEC['solar_pv_plant'] = (%d, %d, 0)`；树总量 +1。\n" % (N_SOLID, N_TOTAL - N_SOLID))
    P.append("\n### 设计说明（design.md）\n\n%s\n" % DESIGN_MD)
    P.append("\n### 核对与扩展记录\n\n")
    P.append("- 接口 2 项、坐标、朝向与 machine.json / summary.json `stats.roles` 逐项一致（CONTROLLER (0,0,6) 朝南 · FE (8,0,6) 朝东）；整机无应力 / 气 / 液 / 物品口。\n")
    P.append("- 形态与去重复：非空气 %d / %d = %.1f%% ≤ 55%%；柱脚地台 dz:porcelain 仅在 y=0（2 格：(0,0,0) 与 (8,0,0)）、承托环 dz:steel 在 y=3（28 格全方块），dz 合计 30 格；dg = 0 格；悬空 0、几何分量 1；专属件集合 = spv_panel / spv_panel_end / spv_trestle（3 件，均以 :N 摆放）。\n" % (N_SOLID, N_TOTAL, 100.0 * N_SOLID / N_TOTAL))
    P.append("- 返工改动（按用户意见）：① 只要 4 个立柱（(0,0) (8,0) (0,6) (8,6) · y=1..2 · 8 格），去掉中柱；② y=3 承托环 28 格（前后两排 z=0/z=6 各 9 格 + 左右两列 x=0/x=8 各 5 格）围成一圈矩形环，托薄板底面并连通 4 柱；③ 取消整排底座带，y=0 只剩 4 个柱脚格：K (0,0,6) · FE (8,0,6) · dz:porcelain (8,0,0) · dz:porcelain (0,0,0)，柱脚 dz 仅 2 格；④ 棚下开放区 212 格（中央种植床 35 列 × 4 层全通透）；⑤ v4：pv / pe 改为光敏传感器式下 1/4 薄板（6 盒，y 0..4，4px 高）；⑥ v5：承托环改用 v5 通用件全方块 dz:steel（28 格）；⑦ v6：东北柱脚 (8,0,0) 专用件换成普通地台 dz:porcelain，专属件由 4 件减为 3 件（pv / pe / tr），dz 合计 30 格（y0 2 + y3 28）。")
    P.append("- 数值勘误：t=5000 → 61,146（公式实算，brief 写 61,141 有误）；日钟 t=0 → 06:00（t=3000/4000/5000/6000 = 09:00/10:00/11:00/12:00）。\n")
    P.append("- 样件核对：`unit_operations:silicon_wafer` 已在 `工具/research_tree_data.py`（etch_station 等节点样件）与 `src/main/resources/data/unit_operations/recipe/`（fab_polish_wafer / fab_saw_ingot 等）中存在；`crystal_puller` / `tier_10um` / `polisher` 节点均存在于 research_tree_data.py；`fuel_cell_power` 为新一系燃料电池前置节点（尚未落入 research_tree_data.py，与本机同批实装）。\n")
    P.append("- 本套件未改动 `工具/v5_textures.py`：新套件目录不在其 `SPECIAL_BASES` 列表内，不会被正式生成器扫描；拍板实装时再加入。\n")
    open(os.path.join(HERE, "_plan.md"), "w", encoding="utf-8", newline="\n").write("\n".join(P))


# ═══════════════════════════════════════════════════════════════════════════
# 校验
# ═══════════════════════════════════════════════════════════════════════════
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class BalanceParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            return
        self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append("多余的结束标签 </%s> @%s" % (tag, self.getpos()))
            return
        top, pos = self.stack[-1]
        if top != tag:
            self.errors.append("标签不匹配：<%s>(%s) vs </%s> @%s" % (top, pos, tag, self.getpos()))
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    break
            return
        self.stack.pop()


def validate_html(text):
    errs = []
    p = BalanceParser()
    p.feed(text)
    p.close()
    errs += p.errors
    if p.stack:
        errs.append("未闭合标签：%s" % ", ".join("<%s>@%s" % (t, pos) for t, pos in p.stack[:10]))
    import xml.etree.ElementTree as ET
    svgs = re.findall(r"<svg\b.*?</svg>", text, flags=re.S)
    for i, s in enumerate(svgs):
        try:
            ET.fromstring(s)
        except Exception as e:  # noqa: BLE001
            errs.append("SVG #%d XML 解析失败：%s" % (i + 1, e))
    ext = [m.group(0) for m in re.finditer(r"(?:src|href)\s*=\s*['\"](?:https?:)?//[^'\"]+['\"]", text)]
    if ext:
        errs.append("发现外链：%s" % ext[:3])
    if re.search(r"<link\b", text):
        errs.append("发现外链 <link> 标签")
    if re.search(r"<script\b[^>]*\bsrc\s*=", text):
        errs.append("发现外链 <script src>")
    return errs, len(svgs)


# 旧燃料电池设计残留词（绝不允许出现在生成的页面 / 计划 / 设计说明中；太阳能对照只允许出现「燃料电池」作为功率口径与前置节点名）
FORBIDDEN = ("fcp_", "spv_frame", "v5s_spv_frame", "fr:N", "工字", "spv_girder", "v5s_spv_girder", "gd:N", "`gd`", "<code>gd</code>", "槽形", "导轨托梁",
             "spv_combiner", "v5s_spv_combiner", "cb:N", "汇流箱", "汇流逆变箱", "`cb`", "<code>cb</code>", "FuelCell", "fuel_cell_plant", "PEMFC", "质子交换膜", "增湿", "气水分离", "逆变控制柜",
             "门式钢架", "单堆塔", "GAS_H2", "GAS_O2", "FLUID_OUT", "STRESS", "叠片芯", "双极板",
             "62.5%", "电解水制氢", "electrolysis_water", "chlor_alkali", "gas_reform", "H₂", "O₂",
             "7×4×4", "从 0 重制", "machine_console_fuel_cell_plant", "v5s_fcp", "fcp_")


_DATA_URI_RE = re.compile(r"data:image/[A-Za-z0-9.+-]+;base64,[A-Za-z0-9+/=]+")


def scan_forbidden(tag, text):
    """扫描文案（先剥掉 base64 内嵌图，避免随机 base64 误命中）。"""
    clean = _DATA_URI_RE.sub("data:image/...", text)
    bad = [w for w in FORBIDDEN if w in clean]
    if bad:
        raise SystemExit("%s 残留旧燃料电池设计词：%r" % (tag, bad))


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    machine = json.load(open(os.path.join(WORK, "machine.json"), encoding="utf-8"))
    if machine.get("id") != MID:
        raise SystemExit("machine.json id != %s" % MID)
    if tuple(machine.get("size") or ()) != SIZE:
        raise SystemExit("machine.json size != %r" % (SIZE,))
    SP = RD.load_special(MID)
    serrs = RD.validate_special(SP)
    if serrs:
        raise SystemExit("专属件校验失败：\n  - " + "\n  - ".join(serrs))
    errs, cells, report = RD.validate(machine, SP)
    if errs:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(errs))
    if report.get("warns"):
        raise SystemExit("校验有警告：%r" % report["warns"])
    st = report["stats"]

    # ── 接口：仅 CONTROLLER + FE 两格，都在 y=0 四角柱脚格上 ──
    if sorted(st["roles"].keys()) != sorted(["CONTROLLER", "FE"]):
        raise SystemExit("接口角色集合 %r != ['CONTROLLER','FE']" % sorted(st["roles"].keys()))
    for k in PORT_ORDER:
        got = [tuple(p) for p in st["roles"].get(ROLE_OF[k], [])]
        if got != [PORT_POS[k]]:
            raise SystemExit("接口 %s 坐标 %r != 规格 %r" % (k, got, [PORT_POS[k]]))
        f = cells[PORT_POS[k]].get("facing_str", "").upper()[:1]
        if f != PORT_META[k]["face"]:
            raise SystemExit("接口 %s 朝向 %s != 规格 %s" % (k, f, PORT_META[k]["face"]))
        c = cells[PORT_POS[k]]
        if c["kind"] == "console":
            if c.get("bid") != "machine_console":
                raise SystemExit("中控台 bid 异常 %r" % c.get("bid"))
        else:
            if c.get("bid") != "machine_fe_port":
                raise SystemExit("FE 口 bid 异常 %r" % c.get("bid"))
        if PORT_POS[k][1] != 0:
            raise SystemExit("接口 %s 不在 y=0" % k)
    if PORT_POS["CONTROLLER"] != (0, 0, 6) or PORT_POS["FE"] != (8, 0, 6):
        raise SystemExit("接口坐标 != (0,0,6) / (8,0,6)")
    pos = list(PORT_POS.values())
    mind = min(abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) for i, a in enumerate(pos) for b in pos[i + 1:])
    if mind < 2:
        raise SystemExit("接口最小曼哈顿距离 %d < 2" % mind)
    if list(machine.get("roles") or []) != ["CONTROLLER", "FE"]:
        raise SystemExit("machine.json roles != ['CONTROLLER','FE']: %r" % (machine.get("roles"),))
    # 两接口都在四角柱脚上（y=0 只有 4 个柱脚格）
    for k in PORT_ORDER:
        if PORT_POS[k] not in ((0, 0, 6), (8, 0, 6)):
            raise SystemExit("接口 %s 不在西南 / 东南角柱脚上" % k)

    # ── 尺寸 / 非空气 / 几何 ──
    if tuple(st["size"]) != SIZE:
        raise SystemExit("尺寸 %r != %r" % (st["size"], SIZE))
    if st["total"] != N_TOTAL:
        raise SystemExit("总格 %r != %d" % (st["total"], N_TOTAL))
    if st["n_solid"] != N_SOLID:
        raise SystemExit("非空气 %r != %d" % (st["n_solid"], N_SOLID))
    if st["n_solid"] * 100 < st["total"] * 30:
        raise SystemExit("非空气占比 %d/%d = %.1f%% < 30%%" % (st["n_solid"], st["total"], 100.0 * st["n_solid"] / st["total"]))
    if st["n_solid"] * 100 > st["total"] * 55:
        raise SystemExit("非空气占比 %d/%d = %.1f%% > 55%%" % (st["n_solid"], st["total"], 100.0 * st["n_solid"] / st["total"]))
    if st["n_components"] != 1:
        raise SystemExit("非空气格连通分量 %r != 1" % st["n_components"])
    if st.get("n_geo_floating", 0) != 0 or st["n_geo_components"] != 1:
        raise SystemExit("几何分量 %r / 悬空 %r != 1/0" % (st["n_geo_components"], st.get("n_geo_floating")))
    if cells[PORT_POS["CONTROLLER"]].get("facing", 0) != 2:
        raise SystemExit("中控台 facing 应为 2(S)")

    # ── 专属件：3–5 件；全部 :N；validate_special 0 错 ──
    got_pids = sorted(p["pid"] for p in SP)
    if got_pids != sorted(SPECIAL_ORDER):
        raise SystemExit("专属件集合不符：%r" % got_pids)
    if not (3 <= len(SP) <= 5):
        raise SystemExit("专属件应为 3–5 件，实际 %d" % len(SP))
    for pid in SPECIAL_ORDER:
        if SPECIAL_BLOCK[pid] != "v5s_" + pid:
            raise SystemExit("专属件方块 id 不符：%s" % SPECIAL_BLOCK[pid])
        if SPECIAL_TOKEN[pid] not in [p["token"] for p in SP]:
            raise SystemExit("专属件 token 缺：%s" % pid)
    TOK2PID_SP = {p["token"]: p["pid"] for p in SP}
    for (x, y, z), c in cells.items():
        if c.get("kind") == "special":
            if c.get("facing", 0) != 0:
                raise SystemExit("专属件 %s @(%d,%d,%d) facing=%r != 0（须用 :N）" % (c["pid"], x, y, z, c.get("facing")))
            if TOK2PID_SP.get(c["tok"].split(":")[0]) != c["pid"]:
                raise SystemExit("专属件 token 映射不符：%s" % c["tok"])
    for p in SP:
        raw = RD.sp_raw_faces(p)
        for f in ("north", "east", "south", "west", "up", "down"):
            cols = {c for row in raw[f] for c in row}
            if not (3 <= len(cols) <= 7):
                raise SystemExit("%s/%s 色数 %d 不在 3..7" % (p["pid"], f, len(cols)))
    SP_EXT = {p["pid"]: p for p in SP}
    # 光伏板：光敏传感器式下 1/4 薄板——全部盒子 y 都在 0..4（4px 高），最高面 y=4
    for pid_pan in ("spv_panel", "spv_panel_end"):
        bs = SP_EXT[pid_pan]["boxes"]
        if len(bs) != 6:
            raise SystemExit("%s 应为 6 盒（4 矮边框 + 内底板 + 玻璃板）：%d" % (pid_pan, len(bs)))
        if max(b[4] for b in bs) != 4 or min(b[1] for b in bs) != 0:
            raise SystemExit("%s 盒子应只占下部 1/4（y 0..4）：%r" % (pid_pan, bs))
        if max(b[4] for b in bs) - min(b[1] for b in bs) != 4:
            raise SystemExit("%s 高度 != 4px" % pid_pan)
    if len(SP) != 3 or sorted(SP_EXT) != sorted(SPECIAL_ORDER):
        raise SystemExit("专属件应为 3 件（pv / pe / tr）：%r" % sorted(SP_EXT))
    mjs = io.open(os.path.join(WORK, "machine.json"), encoding="utf-8").read()
    for dead in ("spv_girder", "spv_frame", "gd:N", "spv_combiner", "cb:N"):
        if dead in mjs:
            raise SystemExit("旧件残留：%s" % dead)

    # ── 层图规则：y=0 只有 4 个柱脚格；柱脚地台 dz:porcelain 2 格在 y=0 + 承托环 dz:steel 28 格在 y=3；dg = 0 ──
    layers = RD.parse_grid(machine["layout"])
    y0_cells = sorted((x, z) for z in range(7) for x in range(9) if layers[0][z][x] != ".")
    if y0_cells != sorted([(0, 0), (8, 0), (0, 6), (8, 6)]):
        raise SystemExit("y=0 应只剩四角柱脚 4 格：%r" % (y0_cells,))
    if layers[0][0][0] != "dz:porcelain" or layers[0][0][8] != "dz:porcelain" or layers[0][6][0] != "K:S" or layers[0][6][8] != "FE:E":
        raise SystemExit("柱脚格内容应为 (0,0)dz:porcelain · (8,0)dz:porcelain · (0,6)K:S · (8,6)FE:E")
    # dz 口径：y=0 柱脚底座 dz:porcelain 1 格 + y=3 承托环 dz:steel 28 格；y=1/2/4 无 dz
    for yy in (1, 2, 4):
        bad = [layers[yy][z][x] for z in range(SIZE[2]) for x in range(SIZE[0])
               if layers[yy][z][x].split(":")[0] == "dz"]
        if bad:
            raise SystemExit("y=%d 不应有 dz：%r" % (yy, bad[:6]))
    dz_porc = [(x, y, z) for y in range(SIZE[1]) for z in range(SIZE[2]) for x in range(SIZE[0])
               if layers[y][z][x] == "dz:porcelain"]
    if dz_porc != [(0, 0, 0), (8, 0, 0)]:
        raise SystemExit("柱脚地台 dz:porcelain 应仅 2 格且在 y=0（西北 (0,0,0) + 东北 (8,0,0)）：%r" % (dz_porc,))
    dz_cells = sorted((x, y, z) for y in range(SIZE[1]) for z in range(SIZE[2]) for x in range(SIZE[0])
                      if layers[y][z][x].split(":")[0] == "dz")
    exp_ring = sorted([(x, 3, z) for x in range(9) for z in (0, 6)] + [(x, 3, z) for x in (0, 8) for z in range(1, 6)])
    dz_steel = sorted((x, y, z) for (x, y, z) in dz_cells if layers[y][z][x] == "dz:steel")
    if dz_steel != exp_ring or len(dz_steel) != 28:
        raise SystemExit("y=3 承托环应为 28 格 dz:steel：%r" % (dz_steel[:8],))
    if len(dz_cells) != 30:
        raise SystemExit("dz 总数应为 30（y=0 柱脚 2 + y=3 承托环 28）：%d" % len(dz_cells))
    dg_cells = [(x, y, z) for y in range(SIZE[1]) for z in range(SIZE[2]) for x in range(SIZE[0])
                if layers[y][z][x].split(":")[0] == "dg"]
    if dg_cells:
        raise SystemExit("折板顶 dg 应为 0 格，实际 %r" % dg_cells)

    # 平顶：63 块水平光伏板全部在 y=4（同一高度），7 排 × 9 列
    panel_cells = [(x, y, z) for (x, y, z), c in cells.items() if c.get("pid") in ("spv_panel", "spv_panel_end")]
    if len(panel_cells) != 63:
        raise SystemExit("光伏板格数 %d != 63" % len(panel_cells))
    if sorted({y for _, y, _ in panel_cells}) != [4]:
        raise SystemExit("水平平顶必须在同一层 y=4：%r" % sorted({y for _, y, _ in panel_cells}))
    if sorted({(x, z) for x, _, z in panel_cells}) != sorted((x, z) for x in range(9) for z in range(7)):
        raise SystemExit("光伏板未铺满 x0..8 × z0..6")
    pe_cells = [p for p, c in cells.items() if c.get("pid") == "spv_panel_end"]
    pv_cells = [p for p, c in cells.items() if c.get("pid") == "spv_panel"]
    if sorted(pe_cells) != sorted((8, 4, z) for z in range(7)) or len(pv_cells) != 56:
        raise SystemExit("汇流端 pe 应为每排东端 x=8 共 7 格；pv 56 格")

    # 柱子：恰好 4 根角柱（(0,0) (8,0) (0,6) (8,6)），y=1..2
    tr_cells = sorted(p for p, c in cells.items() if c.get("pid") == "spv_trestle")
    exp_cols = sorted((x, y, z) for x in (0, 8) for z in (0, 6) for y in (1, 2))
    if tr_cells != exp_cols:
        raise SystemExit("角柱 tr 应为恰好 4 根 × 2 格（四角 (0,0)(8,0)(0,6)(8,6) · y=1..2）：%r" % (tr_cells,))
    n_columns = len({(x, z) for x, _, z in tr_cells})
    if n_columns != 4:
        raise SystemExit("落地立柱数 %d != 4" % n_columns)
    # 4 根柱子的脚下正是 y=0 的 4 个柱脚格
    if sorted({(x, z) for x, _, z in tr_cells}) != sorted(y0_cells):
        raise SystemExit("柱脚格 %r 与立柱位置不一致" % (y0_cells,))

    # 承托环：y=3 一圈 28 格普通全方块 dz:steel（1 盒连纹通用件），每根柱顶上方必有角格
    ring_cells = sorted(p for p, c in cells.items() if c["tok"].split(":")[0] == "dz" and p[1] == 3)
    if ring_cells != exp_ring or len(ring_cells) != 28:
        raise SystemExit("y=3 承托环应为 28 格 dz:steel：%r" % (ring_cells[:6],))
    for (x, y, z) in ring_cells:
        if cells[(x, y, z)]["tok"] != "dz:steel":
            raise SystemExit("承托环 (%d,%d,%d) 应为 dz:steel 全方块：%r" % (x, y, z, cells[(x, y, z)]["tok"]))
        if cells[(x, y, z)]["kind"] != "kit":
            raise SystemExit("承托环应为通用件 dz:steel（全方块），不是专属件")
    for (x, z) in y0_cells:
        if (x, 3, z) not in cells or cells[(x, 3, z)]["tok"] != "dz:steel":
            raise SystemExit("角柱 (%d,%d) 柱顶缺少承托环角格 dz:steel" % (x, z))
    if any(c.get("pid") == "spv_girder" for c in cells.values()):
        raise SystemExit("布局残留 spv_girder")

    # 棚下开放区：212 格（59/59/59/35）；中央种植床 35 列 × 4 层全通透
    under, open_layers = under_canopy_set(layers)
    if len(under) != 212 or len(under) < 25:
        raise SystemExit("棚下开放区空气格 %d != 212 / < 25" % len(under))
    nc = collections.Counter(y for _, y, _ in under)
    if (nc[0], nc[1], nc[2], nc[3]) != (59, 59, 59, 35):
        raise SystemExit("棚下开放区分层 %r != (59,59,59,35)" % (nc,))
    for y in range(4):
        for x in range(1, 8):
            for z in range(1, 6):
                if layers[y][z][x] != ".":
                    raise SystemExit("中央种植床 (%d,%d,%d) 不是空气：%r" % (x, y, z, layers[y][z][x]))

    # ── 数值断言（冻结值；P(5000) 按公式实算 = 61146，详见勘误）──
    assert pv_power(0) == 0
    assert pv_power(3000) == 32768
    assert pv_power(4000) == 49152
    assert pv_power(5000) == 61146 and abs(65536 * math.sin(math.pi * 5000 / 12000.0) ** 2 - 61145.92) < 0.01
    assert pv_power(6000) == 65536
    assert pv_power(9000) == 32768
    assert pv_power(12000) == 0
    assert pv_power(18000) == 0
    assert pv_power(24000) == 0 and pv_power(27000) == 32768
    assert pv_power(7000) == pv_power(5000) and pv_power(8000) == pv_power(4000)
    assert PEAK_FE == 65536 and BUFFER_FE == 262144 and MAX_EXTRACT == 65536
    assert TICKS_TO_EMPTY == 4 and BUFFER_FE / float(MAX_EXTRACT) == 4.0
    assert DAY_TOTAL_FE == int(PEAK_FE * 0.5 * DAY_END) == 393216000
    assert AVG24_FE == DAY_TOTAL_FE // FULL_DAY == 16384
    assert PEAK_FE == 8 * THERMAL["max_power"] and PEAK_FE == 4 * FUELCELL["max_power"]
    assert CROP_ROLLS == 3 and CROP_DENOM == 4096 and CROP_MULT == 2
    assert CROP_ROLLS / float(CROP_DENOM) == 3.0 / 4096.0          # 与 16³ 子区块随机刻同概率
    assert CROP_MULT == 1 + 1                                       # 1 次原生 + 1 次追加 ⇒ ×2
    assert CROP_DENOM == 16 ** 3 and 16 ** 3 == 4096
    for t in range(0, 12000, 100):
        p = pv_power(t)
        assert 0 <= p <= PEAK_FE
        assert abs(p - pv_power(12000 - t)) <= 1
    assert all(pv_power(t) == 0 for t in range(12000, 24000, 100))

    # ── 渲染 ──
    views = render_views(cells, SP)
    specials = render_special(SP)

    # ── summary.json ──
    summary = dict(id=MID, zh=machine.get("zh"), en=machine.get("en"), size=list(SIZE), total=st["total"], n_solid=st["n_solid"],
                   n_boxes=st["n_boxes"], n_edges=st["n_edges"], n_geo_components=st["n_geo_components"],
                   n_geo_floating=st.get("n_geo_floating", 0), roles=st["roles"], pid_cnt=st["pid_cnt"],
                   roof=dict(kind="flat_horizontal_single_layer", y=4, panels=63, pv=56, pe=7, rows=7, cols=9),
                   columns=dict(count=4, cells=8, positions=[[x, z] for x in (0, 8) for z in (0, 6)], y=[1, 2]),
                   support_ring=dict(y=3, cells=28, block="dz:steel", finish="steel", kind="full_block"),
                   feet=dict(y=0, cells=4, dz_porcelain=2, items=[["dz:porcelain", 0, 0], ["dz:porcelain", 8, 0], ["K:S", 0, 6], ["FE:E", 8, 6]]),
                   under_canopy_air=len(under), under_canopy_layers={"y0": nc[0], "y1": nc[1], "y2": nc[2], "y3": nc[3]},
                   special_parts=[dict(pid=p["pid"], token=p["token"], zh=p.get("zh"), en=p.get("en"),
                                       block="v5s_" + p["pid"], boxes=[list(b) for b in p["boxes"]], desc=p.get("desc")) for p in SP],
                   views={k: "out/%s" % fn for k, fn, _az, _el, _w, _lab, _sub in VIEWS},
                   power=dict(formula="round(65536*sin^2(pi*t/12000)) for 0<=t<12000 else 0", peak_fe=PEAK_FE,
                              buffer_fe=BUFFER_FE, max_extract=MAX_EXTRACT, day_total_fe=DAY_TOTAL_FE, avg24_fe=AVG24_FE,
                              key_points={str(t): pv_power(t) for t in (0, 3000, 4000, 5000, 6000, 9000, 12000, 18000)},
                              note="t=5000 = 61146 by formula (brief listed 61141 as a typo); Minecraft clock t=0=06:00 so t=3000/4000/5000/6000 = 09:00/10:00/11:00/12:00"),
                   crop=dict(air_cells=len(under), rolls=CROP_ROLLS, denom=CROP_DENOM, mult=CROP_MULT),
                   ok=True, errors=[], warns=report.get("warns", []))
    open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(summary, ensure_ascii=False, indent=1))

    # ── design.md ──
    open(os.path.join(WORK, "design.md"), "w", encoding="utf-8", newline="\n").write(DESIGN_MD)

    # ── HTML ──
    html_text = build_html(machine, SP, views, specials, report)
    herrs, nsvg = validate_html(html_text)
    if herrs:
        raise SystemExit("HTML 校验失败：\n  - " + "\n  - ".join(herrs))
    scan_forbidden("index.html", html_text)
    if "设计预览 · 尚未实装" not in html_text:
        raise SystemExit("缺少「设计预览 · 尚未实装」标识")
    if html_text.count("data:image/") < 30:
        raise SystemExit("内嵌图数量异常")
    out_html = os.path.join(HERE, "index.html")
    open(out_html, "w", encoding="utf-8", newline="\n").write(html_text)

    # ── _plan.md ──
    build_plan(machine, report, SP)
    plan_text = open(os.path.join(HERE, "_plan.md"), encoding="utf-8").read()
    scan_forbidden("_plan.md", plan_text)
    scan_forbidden("design.md", DESIGN_MD)

    nimg = html_text.count("<img ")
    nb64 = html_text.count("data:image/")
    print("OK -> %s  (%d bytes, %d imgs / %d data-URI, %d svg, 校验 0 错)" % (out_html, len(html_text.encode("utf-8")), nimg, nb64, nsvg))
    print("OK -> %s  (%d bytes)" % (os.path.join(HERE, "_plan.md"), os.path.getsize(os.path.join(HERE, "_plan.md"))))
    print("OK -> %s" % os.path.join(WORK, "design.md"))
    print("OK -> %s" % os.path.join(OUT, "summary.json"))
    print("统计: %d×%d×%d 非空气 %d 盒 %d 边 %d 几何分量 %d 悬空 %d 最小接口距离 %d 角柱 %d 平顶光伏板 %d 棚下开放 %d dz %d" % (
        st["size"][0], st["size"][1], st["size"][2], st["n_solid"], st["n_boxes"], st["n_edges"],
        st["n_geo_components"], st.get("n_geo_floating", 0), mind, n_columns, len(panel_cells), len(under), len(dz_cells)))


if __name__ == "__main__":
    main()
