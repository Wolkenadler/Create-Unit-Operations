#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/新一系-电芯装配线-20261229/gen_index.py —— 电芯装配线 battery_cell_line 单文件 HTML 预览 + _plan.md 生成器。

跑法（工程根目录）：
    python 预览/新一系-电芯装配线-20261229/gen_index.py

产物（全部写在本套件目录内，幂等；重复运行字节一致）：
    预览/新一系-电芯装配线-20261229/index.html                单文件、0 外链、离线可开（设计预览 · 尚未实装）
    预览/新一系-电芯装配线-20261229/_plan.md                  层图 / 端口 / 配方 / 研究 / 验证清单
    预览/新一系-电芯装配线-20261229/_work/battery_cell_line/design.md
    预览/新一系-电芯装配线-20261229/_work/battery_cell_line/out/battery_cell_line_*.png   （8 个视角）
    预览/新一系-电芯装配线-20261229/_work/battery_cell_line/out/parts/<pid>_3d.png / <pid>_faces.png

数据权威来源：预览/储能电池-20261229/index.html（§5 / §5.1 / §7 / §10 / §12）与 machine.json / parts.py。
只读 src / 工具 / 其它预览；不跑 gradle / 部署 / commit。
"""
import base64
import collections
import html
import io
import json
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

import render as RD  # noqa: E402
import kit  # noqa: E402
import merge_preview as MP  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

MID = "battery_cell_line"
WORK = os.path.join(HERE, "_work", MID)
OUT = os.path.join(WORK, "out")
PARTS_OUT = os.path.join(OUT, "parts")

DATE = "2026-12-29"
TITLE = "工法 · 新一系 · 电芯装配线 battery_cell_line"

# ═══════════════════════════════════════════════════════════════════════════
# 规格数据（逐条核对自 预览/储能电池-20261229/index.html §5 / §5.1 / §7 / §10 / §12）
# ═══════════════════════════════════════════════════════════════════════════
SIZE = (7, 3, 4)  # x0..6 / y0..2 / z0..3，正面朝南 z=3

PORT_META = {
    "CONTROLLER": dict(zh="中控台 K", block="machine_console_battery_cell_line", face="S", face_zh="朝南",
                       desc="正面居中基座 · 电芯装配线中控台（专用 GUI：6 入槽 / 1 出槽 / 1 个 8,000 mB 电解液罐 / 进度 / FE / 应力 / 状态灯；护目镜与潜行空手右键报状态）",
                       color="#c77b3a"),
    "ITEM_IN": dict(zh="物品进", block="item_input_port", face="S", face_zh="朝南",
                    desc="正面西端基座 · 投入正极 / 负极 / 铝箔 / 铜板 / 玄武岩纤维 / 固态电解质等（外侧留净空；只收本机配方认得的原料）",
                    color="#5fa86b"),
    "ITEM_OUT": dict(zh="物品出", block="item_output_port", face="S", face_zh="朝南",
                     desc="正面东端基座 · 出电芯（7 条配方均 ×2 电芯 / 次；输出放不下则「输出满」冻结在满进度）",
                     color="#4fa3b8"),
    "FLUID_IN": dict(zh="液体进（通用电解液）", block="machine_fluid_port", face="N", face_zh="朝北",
                     desc="北侧基座 · 通用电解液进（不区分钠 / 锂）；1 个液罐 8,000 mB，只进不出；固态电芯配方免注液",
                     color="#4f8fd0"),
    "FE": dict(zh="FE 受电", block="machine_fe_port", face="W", face_zh="朝西",
               desc="西侧基座 · 纯受电（maxExtract=0）；缓冲 32,000 FE，最大受电 1,024 FE/t；每刻扣 ceil(总FE ÷ 刻)",
               color="#d9a441"),
    "STRESS": dict(zh="应力输入", block="machine_stress_port", face="E", face_zh="朝东",
                   desc="东端基座 · 应力输入（辊压 / 卷绕动力）；配方占用 32 / 40 / 48 / 64 SU，转速不足则暂停冻结",
                   color="#b9764a"),
}
ROLE_ORDER = ["CONTROLLER", "ITEM_IN", "ITEM_OUT", "FLUID_IN", "FE", "STRESS"]
PORT_POS = {  # 权威坐标（与 machine.json layout / summary.json stats.roles 一致，运行时校验）
    "CONTROLLER": (3, 0, 3), "ITEM_IN": (0, 0, 3), "ITEM_OUT": (6, 0, 3),
    "FLUID_IN": (4, 0, 0), "FE": (0, 0, 0), "STRESS": (6, 0, 0),
}
BASE2ROLE = {"K": "CONTROLLER", "IN": "ITEM_IN", "OUT": "ITEM_OUT",
             "FLUID_IN": "FLUID_IN", "FE": "FE", "STRESS": "STRESS"}
FACE_ARROW = {"N": "↑ 北", "E": "→ 东", "S": "↓ 南", "W": "← 西"}
FSTR2L = {"north": "N", "east": "E", "south": "S", "west": "W"}
FIN_ZH = {"porcelain": "暖瓷", "steel": "钢灰", "olive": "橄榄", "graphite": "石墨", "brick": "红砖"}
FACE_SUF = ("N", "E", "S", "W")


def norm_token(tok):
    """去掉朝向后缀（:N/:E/:S/:W），保留饰面（:porcelain/:steel）。"""
    parts = tok.split(":")
    return ":".join([parts[0]] + [s for s in parts[1:] if s not in FACE_SUF])


def token_counts(layout):
    """统计 layout 中每个「基础 token + 饰面」的格数。"""
    c = collections.Counter()
    for raw in layout.split():
        line = raw.strip()
        if not line or line.startswith("y="):
            continue
        c[norm_token(line)] += 1
    return c


def pretty_tok(tok):
    """可换饰面的件若未写饰面，补上默认饰面（如 dg → dg:porcelain）。"""
    parts = tok.split(":")
    base = parts[0]
    if base in kit.TOK2PID:
        p = kit.PART[kit.TOK2PID[base]]
        if len(parts) == 1 and p["fins"]:
            return base + ":" + p["base_fin"]
    return tok


def tok_zh(tok):
    """layout token（已 norm / pretty）→ 中文名。"""
    parts = tok.split(":")
    base = parts[0]
    if base in kit.TOK2PID:
        p = kit.PART[kit.TOK2PID[base]]
        fin = parts[1] if len(parts) > 1 else None
        return p["zh"] + ("·" + FIN_ZH.get(fin, fin) if fin and p["fins"] else "")
    return base

SPECIAL_BOX_ZH = {
    "bcl_oven_hood": ["罩体（满格贴底 / 左右 / 前后）", "顶部排气集气罩", "排气短筒（贴顶 y=16）"],
    "bcl_calender": ["底座", "下辊（沿 X 贯通）", "上辊（沿 X 贯通）", "顶梁"],
    "bcl_winder": ["背板（贴底 / 左右 / 顶 / 后）", "主轴臂", "铜色卷盘（正面朝南 z=16）"],
    "bcl_fill_head": ["顶歧管（贴顶 y=16）", "颈管", "收口喷嘴", "滴嘴（贴底 y=0）"],
}
SPECIAL_BLOCK = {
    "bcl_oven_hood": "v5s_bcl_oven_hood", "bcl_calender": "v5s_bcl_calender",
    "bcl_winder": "v5s_bcl_winder", "bcl_fill_head": "v5s_bcl_fill_head",
}

# 7 条配方（2026-12-29 扩为 7 条；machine = battery_cell_line，machine_recipe；通用电解液 1,000 mB，固态电芯免注液）
RECIPES = [
    dict(tier="T2", cell="钠离子电芯", rid="cell_sodium_ion", node="sodium_ion_storage", node_meta="P2 r4",
         items=["钠电正极材料×2", "硬碳负极材料×2", "铝箔×2", "玄武岩纤维×1"],
         fluid="电解液 1000 mB", out="钠离子电芯×2", ticks=240, fe=16000, su=32, heat="常温"),
    dict(tier="T3", cell="钴酸锂电芯", rid="cell_lco_18650", node="lco_storage", node_meta="P3 r5",
         items=["钴酸锂×2", "石墨粉×2", "铝箔×1", "铜板（Create）×1", "玄武岩纤维×1"],
         fluid="电解液 1000 mB", out="钴酸锂电芯×2", ticks=260, fe=20000, su=40, heat="常温"),
    dict(tier="T4", cell="刀片电芯", rid="cell_lfp_blade", node="lfp_blade_storage", node_meta="P3 r4",
         items=["磷酸铁锂正极材料×2", "石墨粉×2", "铝箔×1", "铜板（Create）×1", "玄武岩纤维×1"],
         fluid="电解液 1000 mB", out="刀片电芯×2", ticks=300, fe=24000, su=48, heat="常温"),
    dict(tier="T5", cell="大圆柱电芯", rid="cell_ncm_4680", node="ncm_4680_storage", node_meta="P3 r5",
         items=["高镍三元正极材料×2", "硅碳负极材料×2", "铝箔×1", "铜板（Create）×1", "玄武岩纤维×1"],
         fluid="电解液 1000 mB", out="大圆柱电芯×2", ticks=300, fe=32000, su=48, heat="常温"),
    dict(tier="T6", cell="固态电芯", rid="cell_solid_state", node="solid_state_storage", node_meta="P4 r6",
         items=["高镍三元正极材料×2", "硅碳负极材料×2", "磷酸钛铝锂固态电解质×2", "铝箔×1", "铜板（Create）×1"],
         fluid=None, out="固态电芯×2", ticks=300, fe=32000, su=48, heat="常温"),
    dict(tier="T7", cell="锂硫电芯", rid="cell_li_s", node="li_s_storage", node_meta="P4 r6",
         items=["硫碳复合正极×2", "锂箔×2", "铝箔×1", "碳-碳复合材料×1"],
         fluid="电解液 1000 mB", out="锂硫电芯×2", ticks=320, fe=40000, su=64, heat="常温"),
    dict(tier="T8", cell="超级电容电芯", rid="cell_supercap", node="supercapacitor_storage", node_meta="P4 r6",
         items=["活性炭×2", "铝箔×2", "玄武岩纤维×1"],
         fluid="电解液 1000 mB", out="超级电容电芯×2", ticks=200, fe=16000, su=32, heat="常温"),
]

RESEARCH = dict(
    node="sodium_ion_storage", zh="钠离子电池", stage="P2", rank=4, cost="10 卡 / 12,000 FE / 90 s",
    prereq=[("lead_acid_storage", "P1 r2"), ("sintering_furnace", "P2 r3"),
            ("steam_reformer", "P1 r2"), ("organic_chemicals", "P1 r1")],
    sample="sodium_ion_battery", gate=6,
    children=[("lfp_blade_storage", "P3 r4", "cell_lfp_blade", "另需 roasting_kiln、electrolysis · 门禁 11"),
              ("lco_storage", "P3 r5", "cell_lco_18650", "前置 lfp_blade_storage、organic_chemicals · 门禁 3"),
              ("ncm_4680_storage", "P3 r5", "cell_ncm_4680", "前置 lfp_blade_storage · 门禁 5"),
              ("solid_state_storage", "P4 r6", "cell_solid_state", "前置 ncm_4680_storage、sintering_furnace · 门禁 2"),
              ("li_s_storage", "P4 r6", "cell_li_s", "前置 solid_state_storage、organic_chemicals · 门禁 4"),
              ("supercapacitor_storage", "P4 r6", "cell_supercap", "前置 lfp_blade_storage、super_solid_aggregation · 门禁 2")],
)

LAYER_INFO = {
    1: ("y=1 · 工艺层（自西向东：涂布烘道 → 辊压 → 卷绕 → 注液 → 化成柜）",
        "前脸 z=3：x0..1 涂布烘道罩 <code>oh</code> ×2（2×2 烘道口面，与 z2 共 4 格）；x2 辊压机 <code>cl</code> ×2（z2..3 双辊机身，z1 为其驱动电机 <code>dy</code>）；"
        "x3 卷绕头 <code>wn</code> ×2（z2..3，正面铜色卷盘）；x4 注液头 <code>fh</code> ×2（z2..3，正面蓝青滴嘴）；x5 前沿蓝玻璃仪表盘 <code>yb</code>，x6 前角框架立柱 <code>kj:porcelain</code>；化成柜体为 <code>dz:porcelain</code> / <code>dz:steel</code> 分色柜板。"
        "背墙 z=0：<code>kj:porcelain</code> · <code>dz:porcelain</code> · <code>dz:steel</code> · <code>dy</code>（卷绕驱动电机）· <code>dz:steel</code> · <code>dz:porcelain</code> · <code>kj:porcelain</code>（两端框架柱 + 瓷 / 钢分色墙板）；"
        "内排 z=1：烘道后段 <code>dz:porcelain</code> / <code>dz:steel</code>、辊压驱动 <code>dy</code>、卷绕 / 注液后箱与化成后舱 <code>dz:steel</code> / <code>dz:porcelain</code>。"),
    2: ("y=2 · 屋面与顶部设备层（北侧服务脊 + 各工位顶部设备 + 局部折板顶）",
        "北侧 z=0 服务脊：<code>rg</code> ×2（烘道排风管）→ <code>zf</code> 风阀 (2,2,0) → <code>rg</code> ×2（排风 / 进液管，x3..4）→ <code>mp</code> ×2（化成充电母线，x5..6）。"
        "x0..1 烘道顶：<code>oh</code> 排气罩 ×2（z1，排气短筒）+ <code>dg:porcelain</code> 折板顶 2×2（z2..3）；x2 辊压机顶：<code>cl</code> 顶梁手轮 (2,2,1) + <code>dz:steel</code> 顶板 (2,2,2) + 前沿压力表 <code>yb</code> (2,2,3)；"
        "x3 卷绕顶：<code>wn</code> ×2（z1..2）+ 前沿桁架梁 <code>jl:porcelain</code> (3,2,3)；x4 注液：单只立式储液罐 <code>lq</code> (4,2,1)（1 个 8,000 mB 通用电解液罐，不区分钠 / 锂）+ 计量泵 <code>bp</code> (4,2,2) + 前沿注液阀 <code>zf</code> (4,2,3)；"
        "x5..6 化成柜顶：<code>kj:porcelain</code> 排气柱 (5,2,1) + <code>yb</code> 表 (5,2,2) + <code>dz:porcelain</code> / <code>dz:steel</code> 顶板 + 前沿折板檐 <code>dg:porcelain</code> 2 格 (5..6,2,3)。折板顶合计 6 格（旧 16 格）。"),
    0: ("y=0 · 分区基座层（暖瓷 / 钢灰地台 + 母线 / 电机 / 导轨 / 立柱 + 6 端口 / 中控）",
        "前 / 后裙板按工位交替 暖瓷 <code>dz:porcelain</code> 与钢灰 <code>dz:steel</code>：南侧 (1,0,3)/(5,0,3) 暖瓷、(2,0,3)/(4,0,3) 钢灰；北侧 x1 暖瓷 / x2 钢灰 / x3、x5 框架立柱 <code>kj:porcelain</code>；"
        "西端 (0,0,1) 母线入口 <code>mp</code> + (0,0,2) 导轨段 <code>hl</code>，东端 (6,0,1) 驱动电机 <code>dy</code> + (6,0,2) 导轨段 <code>hl</code>；机底 z=1 贯通：<code>mp</code> · <code>dz:steel</code> · <code>dy</code>（辊压驱动）· <code>dz:steel</code> · <code>dz:steel</code> · <code>mp</code> · <code>dy</code>（东端驱动）；"
        "z=2 前侧基础：<code>hl</code> · 暖瓷 / 钢灰 / <code>kj:porcelain</code> / 钢灰 / 暖瓷 · <code>hl</code>。6 个功能口全嵌在外圈并朝外：北 / 后侧 z=0 的 FE (0,0,0) 朝西、FLUID_IN (4,0,0) 朝北、STRESS (6,0,0) 朝东；南 / 前侧 z=3 的 ITEM_IN (0,0,3)、CONTROLLER (3,0,3)、ITEM_OUT (6,0,3) 均朝南。"),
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


# ═══════════════════════════════════════════════════════════════════════════
# 渲染：机器视角 / 专属件 3D / 专属件六面贴图
# ═══════════════════════════════════════════════════════════════════════════
VIEWS = [
    # key, 文件名, az, el, W, 中文标签, 说明
    ("main", "battery_cell_line_main.png", 45.0, 26.0, 640, "前右 3/4（东南视角 · az=45° el=26°）", "正面 + 东端（应力口一侧）"),
    ("back", "battery_cell_line_back.png", 135.0, 22.0, 640, "前左 3/4（西南视角 · az=135° el=22°）", "正面 + 西端（FE 受电口一侧）"),
    ("front", "battery_cell_line_front.png", 90.0, 16.0, 560, "正面正视（自南向北 · az=90° el=16°）", "自左向右：涂布烘道 → 辊压 → 卷绕 → 注液 → 化成柜"),
    ("east", "battery_cell_line_east.png", 0.0, 18.0, 500, "东端 3/4（az=0° el=18°）", "STRESS 应力口朝东（6,0,0）"),
    ("west", "battery_cell_line_west.png", 180.0, 18.0, 500, "西端 3/4（az=180° el=18°）", "FE 受电口朝西（0,0,0）· 烘道西侧蓝青液位条"),
    ("north", "battery_cell_line_north.png", 270.0, 18.0, 500, "背面 3/4（az=270° el=18°）", "FLUID_IN 电解液进朝北（4,0,0）"),
    ("top", "battery_cell_line_top.png", 45.0, 55.0, 500, "俯视 3/4（az=45° el=55°）", "局部折板顶 + 烘道排气罩 + 单只电解液罐 + 卷绕头 + 北侧服务脊"),
    ("nw", "battery_cell_line_nw.png", 225.0, 24.0, 500, "后左 3/4（az=225° el=24°）", "背面 + 西端"),
]
FACE_ORDER = [("north", "北 · 背面 (-Z)"), ("east", "东 (+X)"), ("south", "南 · 正面 (+Z)"),
              ("west", "西 (-X)"), ("up", "上 (+Y)"), ("down", "下 (-Y)")]


def render_views(cells, SP):
    """渲染 8 个视角 → out/*.png；返回 {key: (PIL.Image, 标签, 说明)}。"""
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for key, fn, az, el, w, lab, sub in VIEWS:
        im = RD.render_cells(cells, SP, SIZE, az=az, el=el, W=w, margin=0.88)
        im.save(os.path.join(OUT, fn))
        out[key] = (im, lab, sub)
    return out


def faces_sheet(p):
    """专属件六面贴图拼图（16×16 原贴图 NEAREST 放大 96px，3 列 × 2 行）。"""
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
    """4 件专属件：3D 单件渲染 + 六面贴图拼图 → out/parts/；返回 [{part, img3d, faces}]。"""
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
        role = "CONTROLLER" if kind == "console" else val
        pm = PORT_META[role]
        m.update(cls=("k" if kind == "console" else "port"), role=role,
                 label=pm["zh"], sub=pm["block"], fstr=ROLE_FACE[role], color=pm["color"])
        return m
    # 仅 layout token 显式写了朝向后缀（:N / :E / :S / :W）才画箭头；默认朝向（叠放对称件）不画
    explicit_face = any(s in RD.FACE_LETTER for s in tok.split(":")[1:])
    ef = FSTR2L.get(fstr or "", "") if explicit_face else ""
    if kind == "special":
        p = SPART[val]
        m.update(cls="sp", label=p.get("zh", val), sub=p["pid"], fstr=ef, special=True)
        return m
    # kit
    p = kit.PART[val]
    fin_zh = FIN_ZH.get(fin, fin) if p["fins"] else None
    label = p["zh"] + ("·" + fin_zh if fin_zh else "")
    m.update(cls=("kit-porc" if fin == "porcelain" else "kit-steel"), label=label,
             sub=("通用件 %s" % val), fstr=ef, kit=True)
    return m


ROLE_FACE = {r: PORT_META[r]["face"] for r in PORT_META}


# ═══════════════════════════════════════════════════════════════════════════
# SVG 图
# ═══════════════════════════════════════════════════════════════════════════
def _arrow(x1, y1, x2, y2, color, w=2.0, head=6):
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    bx = x2 - head * math.cos(ang)
    by = y2 - head * math.sin(ang)
    px = -math.sin(ang) * head * 0.55
    py = math.cos(ang) * head * 0.55
    return ("<line x1='%.1f' y1='%.1f' x2='%.1f' y2='%.1f' stroke='%s' stroke-width='%.1f'/>"
            "<polygon points='%.1f,%.1f %.1f,%.1f %.1f,%.1f' fill='%s'/>"
            % (x1, y1, x2, y2, color, w, x2, y2, bx + px, by + py, bx - px, by - py, color))


def svg_plan(layout=None):
    """俯视平面（y=0 地台层）：端口 / 中控位置 + 朝向 + 上方工艺区段。"""
    floor = None
    if isinstance(layout, str) and layout.strip():
        floor = RD.parse_grid(layout)[0]
    W, H = 932, 436
    x0, y0, cw, ch = 150, 88, 92, 54
    grid_r = x0 + 7 * cw
    grid_b = y0 + 4 * ch
    cx = lambda x: x0 + x * cw + cw / 2.0
    cy = lambda z: y0 + z * ch + ch / 2.0
    S = []
    S.append("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' role='img' aria-label='电芯装配线 y=0 地台层俯视端口平面图'>" % (W, H))
    S.append("<rect x='0' y='0' width='%d' height='%d' rx='10' fill='#11161b'/>" % (W, H))
    S.append("<defs><marker id='ah' markerWidth='8' markerHeight='8' refX='6' refY='3' orient='auto'>"
             "<path d='M0,0 L6,3 L0,6 Z' fill='%s'/></marker></defs>" % "#d9a441")
    # 顶部 / 底部方向提示
    S.append("<text x='14' y='22' font-size='11' fill='#93a0ad'>北 / 后（z=0）↑</text>")
    S.append("<text x='%d' y='%d' font-size='11' fill='#93a0ad' text-anchor='end'>南 / 前 · 正面（z=3）↓</text>" % (W - 14, 22))
    # 列标题 x=0..6
    for x in range(7):
        lab = "x=%d%s" % (x, " 西" if x == 0 else (" 东" if x == 6 else ""))
        S.append("<text x='%.1f' y='%d' font-size='11' fill='#93a0ad' text-anchor='middle'>%s</text>" % (cx(x), y0 - 8, lab))
    # 行标题 z=0..3
    for z in range(4):
        lab = {0: "z=0 北/后", 3: "z=3 南/前"}.get(z, "z=%d" % z)
        S.append("<text x='10' y='%.1f' font-size='11' fill='#93a0ad'>%s</text>" % (cy(z) + 4, lab))

    # y=0 单元格
    ports = {(x, z): role for role, (px, py, pz) in PORT_POS.items() for (x, z) in [(px, pz)]}

    def cell_rect(x, z, fill, stroke, sw=1.2):
        S.append("<rect x='%.1f' y='%.1f' width='%d' height='%d' rx='7' fill='%s' stroke='%s' stroke-width='%.1f'/>"
                 % (x0 + x * cw + 3, y0 + z * ch + 3, cw - 6, ch - 6, fill, stroke, sw))

    for z in range(4):
        for x in range(7):
            role = ports.get((x, z))
            if role:
                pm = PORT_META[role]
                col = pm["color"]
                cell_rect(x, z, "#1d1710", col, 1.6)
                name = {"CONTROLLER": "中控台 K", "ITEM_IN": "物品进", "ITEM_OUT": "物品出",
                        "FLUID_IN": "电解液进", "FE": "FE 受电", "STRESS": "应力输入"}[role]
                S.append("<text x='%.1f' y='%.1f' font-size='11.5' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
                         % (cx(x), cy(z) - 4, col, name))
                S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#93a0ad' text-anchor='middle'>%s · 朝%s</text>"
                         % (cx(x), cy(z) + 10, {"CONTROLLER": "K:S", "ITEM_IN": "IN:S", "ITEM_OUT": "OUT:S",
                                                "FLUID_IN": "FLUID_IN:N", "FE": "FE:W", "STRESS": "STRESS:E"}[role],
                            {"S": "南", "N": "北", "W": "西", "E": "东"}[pm["face"]]))
            else:
                tok = norm_token(floor[z][x]) if floor else "dz:porcelain"
                porc = tok.endswith(":porcelain")
                cell_rect(x, z, "#1c1812" if porc else "#14191e", "#5a4a36" if porc else "#2c3842")
                y0_lab = {"dz:porcelain": "地台 · 暖瓷", "dz:steel": "地台 · 钢灰", "kj:porcelain": "框架立柱",
                          "mp": "母线槽 · 母排", "dy": "驱动电机", "hl": "导轨段"}.get(tok, tok_zh(tok))
                S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#cfc3a6' text-anchor='middle' font-family='Consolas,monospace'>%s</text>"
                         % (cx(x), cy(z) - 3, esc(tok)))
                S.append("<text x='%.1f' y='%.1f' font-size='9.5' fill='#5f6b77' text-anchor='middle'>%s</text>"
                         % (cx(x), cy(z) + 11, esc(y0_lab)))

    # 外向箭头
    # 北：FLUID_IN (x=4)
    fx = cx(4)
    S.append(_arrow(fx, y0 - 4, fx, y0 - 32, PORT_META["FLUID_IN"]["color"], 2.2))
    S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>FLUID_IN · 朝北 · 通用电解液进（1 液罐 × 8,000 mB）</text>"
             % (fx, y0 - 40, PORT_META["FLUID_IN"]["color"]))
    # 西：FE (z=0)
    S.append(_arrow(x0 - 4, cy(0), x0 - 30, cy(0), PORT_META["FE"]["color"], 2.2))
    S.append("<text x='%d' y='%.1f' font-size='10.5' fill='%s' text-anchor='end'>FE 朝西</text>" % (x0 - 34, cy(0) - 4, PORT_META["FE"]["color"]))
    S.append("<text x='%d' y='%.1f' font-size='9.5' fill='#93a0ad' text-anchor='end'>(0,0,0) 纯受电</text>" % (x0 - 34, cy(0) + 10))
    # 东：STRESS (z=0)
    S.append(_arrow(grid_r + 4, cy(0), grid_r + 30, cy(0), PORT_META["STRESS"]["color"], 2.2))
    S.append("<text x='%d' y='%.1f' font-size='10.5' fill='%s'>STRESS 朝东</text>" % (grid_r + 34, cy(0) - 4, PORT_META["STRESS"]["color"]))
    S.append("<text x='%d' y='%.1f' font-size='9.5' fill='#93a0ad'>(6,0,0) 32/40/48/64 SU</text>" % (grid_r + 34, cy(0) + 10))
    # 南：ITEM_IN (x=0) / K (x=3) / ITEM_OUT (x=6)
    for x, role in ((0, "ITEM_IN"), (3, "CONTROLLER"), (6, "ITEM_OUT")):
        col = PORT_META[role]["color"]
        S.append(_arrow(cx(x), grid_b + 4, cx(x), grid_b + 28, col, 2.2))
        lab = {"ITEM_IN": "ITEM_IN 朝南 · 投料", "CONTROLLER": "K 朝南 · 中控台", "ITEM_OUT": "ITEM_OUT 朝南 · 出电芯"}[role]
        S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>%s</text>" % (cx(x), grid_b + 44, col, lab))

    # 工艺区段条（位于地台下方）
    zones = [(0, 2, "涂布烘道 · oh（x0..1）", "#3a2a1a", "#8a5a2a", "#ffcf8f"),
             (2, 3, "辊压机 · cl", "#1f2a33", "#3d5a70", "#9fc6e0"),
             (3, 4, "卷绕头 · wn", "#2a1f2e", "#6a4a80", "#c9a8e0"),
             (4, 5, "注液头 · fh", "#12302e", "#2f8a86", "#7fd4cf"),
             (5, 7, "化成柜 · dz / yb / kj（x5..6）", "#242a1a", "#5a6f3a", "#b9cf8a")]
    zy = grid_b + 62
    for a, b, lab, fill, stroke, tx in zones:
        S.append("<rect x='%.1f' y='%d' width='%.1f' height='26' rx='6' fill='%s' stroke='%s'/>"
                 % (x0 + a * cw + 3, zy, (b - a) * cw - 6, fill, stroke))
        S.append("<text x='%.1f' y='%d' font-size='11' fill='%s' text-anchor='middle'>%s</text>"
                 % (x0 + (a + b) / 2.0 * cw, zy + 17, tx, lab))
    S.append("<text x='%d' y='%d' font-size='10.5' fill='#93a0ad'>y=0 俯视：分区基座（暖瓷 / 钢灰地台、框架立柱 kj、母线槽 mp、驱动电机 dy、导轨段 hl）+ 6 个端口 / 中控嵌在外圈朝外；上方 y=1..2 为对应工艺段实体（层图见下）。</text>"
             % (14, H - 12))
    S.append("</svg>")
    return "".join(S)


def svg_flow():
    """工艺流程示意：投料 → 涂布烘干 → 辊压 → 卷绕 → 注液 → 化成 → 出电芯。"""
    W, H = 980, 250
    S = []
    S.append("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' role='img' aria-label='电芯装配线工艺流程图'>" % (W, H))
    S.append("<rect x='0' y='0' width='%d' height='%d' rx='10' fill='#11161b'/>" % (W, H))
    boxes = [
        (12, 128, "投料", "ITEM_IN (0,0,3) 朝南", "#5fa86b", "#18241b"),
        (158, 142, "涂布烘干", "涂布烘道罩 oh · x0..1", "#ffcf8f", "#2a1f14"),
        (318, 108, "辊压", "辊压机 cl · x2", "#9fc6e0", "#17222a"),
        (444, 108, "卷绕", "卷绕头 wn · x3", "#c9a8e0", "#221a27"),
        (570, 132, "注液", "注液头 fh · x4", "#7fd4cf", "#102724"),
        (720, 132, "化成", "化成柜 · x5..6", "#b9cf8a", "#1e2416"),
        (870, 100, "出电芯", "ITEM_OUT (6,0,3)", "#4fa3b8", "#15242a"),
    ]
    yb, hb = 34, 66
    for i, (bx, bw, t1, t2, col, bg) in enumerate(boxes):
        S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='9' fill='%s' stroke='%s' stroke-width='1.5'/>"
                 % (bx, yb, bw, hb, bg, col))
        S.append("<text x='%.1f' y='%d' font-size='15' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
                 % (bx + bw / 2.0, yb + 27, col, t1))
        S.append("<text x='%.1f' y='%d' font-size='10' fill='#93a0ad' text-anchor='middle'>%s</text>"
                 % (bx + bw / 2.0, yb + 47, t2))
        if i < len(boxes) - 1:
            nx = boxes[i + 1][0]
            S.append(_arrow(bx + bw + 3, yb + hb / 2.0, nx - 3, yb + hb / 2.0, "#93a0ad", 2.0, 6))
    # 电解液 / FE / 应力
    S.append("<rect x='570' y='128' width='132' height='44' rx='8' fill='#101f2e' stroke='#4f8fd0' stroke-width='1.4'/>")
    S.append(_arrow(636, 126, 636, 104, "#4f8fd0", 2.0))
    S.append("<text x='636' y='146' font-size='11' fill='#8fc0ee' text-anchor='middle'>电解液 · FLUID_IN</text>")
    S.append("<text x='636' y='161' font-size='9.5' fill='#93a0ad' text-anchor='middle'>(4,0,0) 朝北 · 1 液罐 × 8,000 mB（通用）</text>")

    S.append("<rect x='12' y='190' width='956' height='46' rx='8' fill='#1c1810' stroke='#8a5a2a' stroke-width='1.2'/>")
    S.append("<text x='26' y='209' font-size='11.5' fill='#ffcf8f'>FE (0,0,0) 朝西 · 纯受电 maxExtract=0 · 缓冲 32,000 FE · 最大受电 1024 FE/t · 每刻扣 ceil(总 FE ÷ 刻)</text>")
    S.append("<text x='26' y='227' font-size='11.5' fill='#d9a58a'>STRESS (6,0,0) 朝东 · 应力输入 · 配方占用 32 / 40 / 48 / 64 SU（辊压 / 卷绕动力）· 无 GAS · 无 FLUID_OUT</text>")
    S.append("</svg>")
    return "".join(S)


def svg_research():
    """研究树局部：前置 → sodium_ion_storage → 解锁 / 6 个下游电池档位节点。"""
    W, H = 980, 560
    S = []
    S.append("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' role='img' aria-label='电芯装配线研究树位置图'>" % (W, H))
    S.append("<rect x='0' y='0' width='%d' height='%d' rx='10' fill='#11161b'/>" % (W, H))

    def box(x, y, w, h, title, sub, col, bg, dash=False):
        S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='9' fill='%s' stroke='%s' stroke-width='1.6'%s/>"
                 % (x, y, w, h, bg, col, " stroke-dasharray='5 3'" if dash else ""))
        S.append("<text x='%.1f' y='%d' font-size='12.5' font-weight='700' fill='%s' text-anchor='middle'>%s</text>"
                 % (x + w / 2.0, y + 18, col, title))
        S.append("<text x='%.1f' y='%d' font-size='10' fill='#93a0ad' text-anchor='middle'>%s</text>"
                 % (x + w / 2.0, y + 34, sub))

    S.append("<text x='16' y='24' font-size='11' fill='#93a0ad'>灰 = 既有前置节点 · 橙 = 本机所属新节点 · 蓝 = 电池档位节点（各自解锁对应电芯配方）</text>")
    # 前置
    pre = RESEARCH["prereq"]
    py = [46, 98, 150, 202]
    for (nid, meta), yy in zip(pre, py):
        box(14, yy, 176, 42, nid, meta, "#9aa7b4", "#161b20")
        S.append(_arrow(193, yy + 21, 252, 148, "#9aa7b4", 1.6, 5))
    # 中心节点
    S.append("<rect x='254' y='96' width='282' height='106' rx='11' fill='#2b1e10' stroke='#d9a441' stroke-width='2.2'/>")
    S.append("<text x='395' y='122' font-size='16' font-weight='700' fill='#ffcf8f' text-anchor='middle'>sodium_ion_storage</text>")
    S.append("<text x='395' y='141' font-size='11' fill='#d9a441' text-anchor='middle'>钠离子电池 · chem 分支 · P2 r4</text>")
    S.append("<text x='395' y='158' font-size='10' fill='#93a0ad' text-anchor='middle'>10 卡 / 12,000 FE / 90 s · 门禁 6 条</text>")
    S.append("<text x='395' y='174' font-size='10' fill='#93a0ad' text-anchor='middle'>样件 sodium_ion_battery</text>")
    S.append("<text x='395' y='191' font-size='10.5' fill='#e9dcc0' text-anchor='middle'>解锁：电芯装配线 + 中控台 + 4 专属件</text>")
    # 解锁清单
    S.append(_arrow(539, 148, 572, 148, "#d9a441", 2.2, 6))
    S.append("<rect x='574' y='38' width='392' height='232' rx='10' fill='#151c22' stroke='#3b4a58' stroke-width='1.4'/>")
    S.append("<text x='590' y='62' font-size='13' font-weight='700' fill='#6fb3c9'>sodium_ion_storage 解锁内容</text>")
    lines = [
        ("机器", ["battery_cell_line 电芯装配线（7×3×4）", "中控台 machine_console_battery_cell_line"]),
        ("专属件", ["v5s_bcl_oven_hood · v5s_bcl_calender", "v5s_bcl_winder · v5s_bcl_fill_head"]),
        ("电芯配方", ["cell_sodium_ion（本节点门禁）"]),
        ("钠电链配方", ["chem_sodium_carbonate · sinter_sodium_cathode", "sinter_hard_carbon · chem_dmc",
                     "chem_sodium_electrolyte · craft_sodium_ion_battery"]),
        ("蓝图/手册", ["「电芯装配线蓝图.nbt」", "手册第 24 页《储能电池》含本机一栏"]),
    ]
    ly = 86
    for k, vs in lines:
        S.append("<text x='590' y='%d' font-size='10.5' font-weight='700' fill='#d9a441'>%s</text>" % (ly, k))
        for j, v in enumerate(vs):
            S.append("<text x='664' y='%d' font-size='10' fill='#c9d2da'>%s</text>" % (ly + j * 15, v))
        ly += len(vs) * 15 + 8
    # 下游 6 个电池档位节点（2 行 × 3 列，按 T3–T8 排列）
    xs = [28, 344, 660]
    bw, bh = 292, 62
    rows = [
        (310, [("lco_storage", "T3 · P3 r5 · 12 卡/16k/120s · 门禁 3", "cell_lco_18650 · 前置 lfp_blade_storage"),
               ("lfp_blade_storage", "T4 · P3 r4 · 10 卡/12k/90s · 门禁 11", "cell_lfp_blade · 另需 roasting_kiln / electrolysis"),
               ("ncm_4680_storage", "T5 · P3 r5 · 12 卡/16k/120s · 门禁 5", "cell_ncm_4680 · 前置 lfp_blade_storage")]),
        (396, [("solid_state_storage", "T6 · P4 r6 · 16 卡/24k/150s · 门禁 2", "cell_solid_state · 前置 ncm_4680_storage"),
               ("li_s_storage", "T7 · P4 r6 · 16 卡/24k/150s · 门禁 4", "cell_li_s · 前置 solid_state_storage"),
               ("supercapacitor_storage", "T8 · P4 r6 · 16 卡/24k/150s · 门禁 2", "cell_supercap · 前置 lfp_blade_storage")]),
    ]
    for yy, row in rows:
        for x, (nid, m1, m2) in zip(xs, row):
            S.append("<rect x='%d' y='%d' width='%d' height='%d' rx='9' fill='#131e25' stroke='#4f8fd0' stroke-width='1.5'/>" % (x, yy, bw, bh))
            S.append("<text x='%.1f' y='%d' font-size='11.5' font-weight='700' fill='#8fc0ee' text-anchor='middle'>%s</text>" % (x + bw / 2.0, yy + 19, nid))
            S.append("<text x='%.1f' y='%d' font-size='10' fill='#93a0ad' text-anchor='middle'>%s</text>" % (x + bw / 2.0, yy + 35, m1))
            S.append("<text x='%.1f' y='%d' font-size='9.5' fill='#c9d2da' text-anchor='middle'>%s</text>" % (x + bw / 2.0, yy + 51, m2))
    # 连接：sodium 下方主干 → 第一行；左侧绕行 → 第二行（全部以 sodium_ion_storage 为直接 / 传递前置）
    S.append("<path d='M395,202 L395,280 L14,280 L14,384 L806,384' fill='none' stroke='#4f8fd0' stroke-width='1.8'/>")
    for xc in (174, 490, 806):
        S.append(_arrow(xc, 280, xc, 308, "#4f8fd0", 1.8, 6))
        S.append(_arrow(xc, 384, xc, 394, "#4f8fd0", 1.8, 6))
    S.append("<text x='492' y='296' font-size='9.5' fill='#6fb3c9' text-anchor='middle'>下游 6 个电池档位节点（T3–T8，均以 sodium_ion_storage 为直接 / 传递前置；lco / li_s 另需 organic_chemicals）</text>")
    S.append("<text x='16' y='492' font-size='11' fill='#93a0ad'>下游：6 条电芯配方分别挂在 T3–T8 电池档位节点上（cell_lco_18650 / cell_lfp_blade / cell_ncm_4680 / cell_solid_state / cell_li_s / cell_supercap）；电芯 → 电池方块（机械合成）</text>")
    S.append("<text x='16' y='516' font-size='10.5' fill='#93a0ad'>T0 铅酸蓄电池 / T1 镍氢电池不经本机（零研究放行 / 机械合成）；T2–T8 电池方块合成需要本机产出的电芯（T3 钴酸锂 / T7 锂硫为 2026-12-29 新增口径）。</text>")
    S.append("<text x='16' y='540' font-size='10.5' fill='#93a0ad'>电池方块本身放下去即可充放（随放随用），不依赖本机；本机与火力发电机组互不依赖（纯受电 maxExtract=0）。</text>")
    S.append("</svg>")
    return "".join(S)


# ═══════════════════════════════════════════════════════════════════════════
# HTML 片段
# ═══════════════════════════════════════════════════════════════════════════
def layer_table(layers, y, cellfn):
    """layers[y] = [ [tok]*7 ] * 4 (z 行 × x 列)"""
    T = ["<div class='layerwrap'><table class='lgrid'>"]
    T.append("<tr><th class='rowh'>z \\ x</th>" + "".join(
        "<th>x=%d%s</th>" % (x, " 西" if x == 0 else (" 东" if x == 6 else "")) for x in range(7)) + "</tr>")
    for z in range(4):
        row = layers[y][z]
        zl = {0: "z=0 · 北/后", 3: "z=3 · 南/前"}.get(z, "z=%d" % z)
        T.append("<tr><th class='rowh'>%s</th>" % zl)
        for x in range(7):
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


def build_recipe_table():
    R = ["<div class='rwrap'><table class='rtab'>"]
    R.append("<tr><th>档位</th><th>配方 id</th><th>输入（物品 ≤6 槽 + 液体）</th><th>产出</th>"
             "<th>刻</th><th>总 FE（含化成）</th><th>均摊 FE/t</th><th>应力</th><th>热</th><th>解锁节点</th></tr>")
    for r in RECIPES:
        ins = " + ".join(r["items"])
        if r["fluid"]:
            ins += " + <b>%s</b>" % esc(r["fluid"])
        else:
            ins += " <span class='pos'><b>（免注液）</b></span>"
        per = -(-r["fe"] // r["ticks"])  # ceil
        R.append(
            "<tr><td><span class='tag-t'>%s</span><br>%s</td>"
            "<td><code>%s</code></td>"
            "<td>%s</td>"
            "<td><b>%s</b></td>"
            "<td class='num'>%d</td>"
            "<td class='num'>%s FE</td>"
            "<td class='num'>≈ %d</td>"
            "<td class='num'>%d SU</td>"
            "<td style='white-space:nowrap'>%s</td>"
            "<td><code>%s</code><br>%s</td></tr>"
            % (r["tier"], esc(r["cell"]), esc(r["rid"]), ins, esc(r["out"]), r["ticks"],
               "{:,}".format(r["fe"]), per, r["su"], esc(r["heat"]), esc(r["node"]), esc(r["node_meta"])))
    R.append("</table></div>")
    return "".join(R)


EXTRA_CSS = """
/* ── 电芯装配线设计预览追加样式（沿用火力发电套件变量/卡片） ── */
.stats{grid-template-columns:repeat(auto-fit,minmax(185px,1fr))}
.stat .n.sm{font-size:19px;line-height:1.35}
.banner{margin:14px 0 0;padding:12px 16px;border-radius:10px;background:linear-gradient(90deg,#3a2412,#241a12);border:1px solid #8a5a2a;color:#ffd29a;font-size:14px;line-height:1.65}
.banner b{color:#ffb75e}
.banner code{font-family:Consolas,monospace;font-size:.94em;color:#ffe2b8;background:rgba(255,255,255,.06);padding:1px 5px;border-radius:3px}
.badge.live{color:#ffb75e;border-color:#8a5a2a;background:#2c1d10}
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
.layerhd .ld code,.pdesc code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.layerwrap{overflow-x:auto;padding:10px 12px 12px}
table.lgrid{border-collapse:separate;border-spacing:5px;min-width:850px}
.lgrid th{font-size:11px;color:var(--dim);font-weight:600;padding:2px 4px;white-space:nowrap;text-align:center}
.lgrid th.rowh{text-align:right;padding-right:8px}
.lgrid td{vertical-align:top;padding:0}
.cell{min-width:106px;min-height:56px;border-radius:7px;padding:5px 7px;border:1px solid var(--line);background:#12171c;display:flex;flex-direction:column;gap:1px;overflow:hidden}
.cell .tk{font-family:Consolas,monospace;font-size:12px;color:var(--tx);white-space:nowrap}
.cell .zn{font-size:11px;color:var(--dim);white-space:nowrap}
.cell .fc{font-size:11px;color:var(--acc);font-weight:600;white-space:nowrap}
.cell.kit-porc{background:#1b1c17;border-color:#3b3a2e}
.cell.kit-steel{background:#141a1f;border-color:#2c3842}
.cell.sp{background:#10201f;border-color:#2f6f6c}
.cell.sp .tk{color:#7fd4cf}
.cell.sp .zn{color:#8fb8b5}
.cell.port{background:#221a10;border-color:#8a5a2a}
.cell.port .tk{color:#ffcf8f}
.cell.k{background:#25170f;border-color:#a05a2a}
.cell.k .tk{color:#ffb37a}
.cell.air{background:transparent;border:1px dashed var(--line);color:var(--dim);align-items:center;justify-content:center}
.legend{display:flex;flex-wrap:wrap;gap:8px;padding:0 12px 12px}
.lg{font-size:11px;color:var(--dim);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.lg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.svgbox{background:#11161b;border:1px solid var(--line);border-radius:10px;padding:8px;margin:10px 0;overflow-x:auto}
.svgbox svg{display:block;width:100%;height:auto;min-width:700px}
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
@media(max-width:560px){.pcard .pfaces{flex-direction:column;align-items:flex-start}}
.pcard .pdesc{font-size:12px;color:var(--dim);line-height:1.6}
.pcard .pdesc b{color:var(--tx)}
.pcard .boxes{font-family:Consolas,monospace;font-size:11px;color:var(--acc2);margin-top:6px;overflow-wrap:anywhere;line-height:1.55}
.pcard .pal{font-size:11px;color:var(--dim);margin-top:6px}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 3px 0 6px;vertical-align:-1px;border:1px solid rgba(255,255,255,.18)}
.rwrap{overflow-x:auto}
table.rtab{border-collapse:collapse;width:100%;font-size:12px;min-width:980px}
.rtab th,.rtab td{border:1px solid var(--line);padding:5px 8px;vertical-align:top;text-align:left}
.rtab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.rtab td code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px;white-space:nowrap}
.rtab tr:nth-child(even) td{background:rgba(255,255,255,.015)}
.rtab b{color:var(--tx);font-weight:600}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.tag-t{display:inline-block;font-size:11px;border-radius:4px;padding:0 5px;border:1px solid var(--line);color:var(--acc2);white-space:nowrap;margin-bottom:2px}
.pos{color:#7fc98a}
table.ptab{border-collapse:collapse;width:100%;font-size:12.5px;min-width:760px}
.ptab th,.ptab td{border:1px solid var(--line);padding:6px 9px;vertical-align:top;text-align:left}
.ptab th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap}
.ptab td code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.ptab .face{white-space:nowrap;font-weight:600}
ul.chk{list-style:none;margin:6px 0 0;padding:0}
ul.chk li{padding:2px 0 2px 18px;position:relative;font-size:12px;color:var(--dim);line-height:1.55}
ul.chk li:before{content:'✓';position:absolute;left:0;color:#7fc98a}
ul.chk li b{color:var(--tx)}
ul.chk li code{font-family:Consolas,monospace;color:#e9dcc0;background:rgba(255,255,255,.05);padding:0 4px;border-radius:2px}
.foot{margin-top:44px;border-top:1px solid var(--line);padding:16px 22px 34px;color:var(--dim);font-size:12px;text-align:center;line-height:1.7}
@media(max-width:1000px){.pgrid{grid-template-columns:1fr}}
@media(max-width:560px){.pcard .pbody{grid-template-columns:1fr}}
"""


def build_html(machine, SP, views, specials, report):
    st = report["stats"]
    roles = st["roles"]
    pid_cnt = st["pid_cnt"]
    sp_by_pid = {p["pid"]: p for p in SP}
    used_kit = [p for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0]
    used_kit_toks = " / ".join(p["token"] for p in used_kit)
    sp_cells = sum(pid_cnt.get(p["pid"], 0) for p in SP)
    kit_cells = sum(v for k, v in pid_cnt.items() if k in kit.PART)
    tc = token_counts(machine.get("layout", ""))

    A = []
    A.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>%s · 设计预览（尚未实装）</title><style>%s%s</style></head><body>"
             % (esc(TITLE), MP.CSS, EXTRA_CSS))

    # ── 页首 ──
    A.append(
        "<header><div class='wrap'><h1>机械动力：工法 · 新一系 · 电芯装配线 <span style='font-size:.72em;color:#93a0ad;font-family:Consolas,monospace'>battery_cell_line</span></h1>"
        "<div class='sub'>%s · 1 台（电芯装配线 battery_cell_line · 电池阶梯 T2–T8 电芯生产机器 · 7 条配方）· "
        "<b>7×3×4 暖瓷 / 钢灰机体</b>（涂布烘道 → 辊压 → 卷绕 → 注液 → 化成柜）· 4 件 <code>v5s_bcl_*</code> 专属件 + %d 种 v5k 暖瓷/钢灰通用件（%s）· "
        "只做设计预览（未改 src / 未构建 / 未部署 / 未 commit）</div>"
        "<div class='badges'><span class='badge live'>⚠ 设计预览 · 尚未实装</span>"
        "<span class='badge ok'>校验 0 错 0 警 · 84 非空气 / 0 空气</span>"
        "<span class='badge'>尺寸 7×3×4（x0..6 / y0..2 / z0..3 · 正面朝南）</span>"
        "<span class='badge'>模型盒子 %d · 几何分量 %d（悬空 %d）</span>"
        "<span class='badge'>专属件 4 种 / %d 格 · 通用件 %d 种 / %d 格</span>"
        "<span class='badge'>端口 6（无 GAS / 无 FLUID_OUT）· 配方 7 条 · 研究节点 sodium_ion_storage（P2 r4）</span></div>"
        "<div class='banner'><span style='font-size:18px;line-height:1'>⚠</span><div><b>设计预览 · 尚未实装</b> —— 按用户要求「先别实装，先完成 HTML 预览」："
        "电芯装配线（<code>battery_cell_line</code>）的机器本体、4 件 <code>v5s_bcl_*</code> 专属件、中控台、7 条 <code>machine_recipe</code> 与蓝图"
        "在本次<strong>均不写入 src / 不构建 / 不部署 / 不 commit</strong>；本页只呈现设计套件（布局 / 渲染 / 端口 / 配方 / 研究门禁 / 实装清单），供拍板后再实装。</div></div>"
        "</div></header>" % (DATE, len(used_kit), used_kit_toks, st["n_boxes"], st["n_geo_components"],
                            st.get("n_geo_floating", 0), sp_cells, len(used_kit), kit_cells))

    # ── 导航 ──
    A.append("<nav class='top'>"
             "<a href='#overview'>总览</a><a href='#render'>渲染</a><a href='#layers'>层图</a>"
             "<a href='#ports'>端口</a><a href='#parts'>专属件</a><a href='#kit'>通用件</a>"
             "<a href='#recipes'>配方与运行</a><a href='#research'>研究树</a><a href='#impl'>实装清单</a>"
             "</nav><div class='wrap'>")

    # ── 一、总览 ──
    A.append("<h2 id='overview'>一、机器总览</h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>7×3×4</div><div class='l'>包围盒（x0..6 / y0..2 / z0..3）· 正面朝南 z=3</div></div>"
             "<div class='stat'><div class='n'>84</div><div class='l'>非空气格（%d 专属件 + %d 通用件 + 1 中控台 + 5 端口）· 0 空气</div></div>"
             "<div class='stat'><div class='n'>%d</div><div class='l'>模型盒子（造型件 %d 格 · 接触边 %d · 单连通）</div></div>"
             "<div class='stat'><div class='n'>4</div><div class='l'>专属件 <code>v5s_bcl_*</code>（涂布烘道罩 / 辊压机 / 卷绕头 / 注液头）</div></div>"
             "<div class='stat'><div class='n'>6</div><div class='l'>端口 / 中控（ITEM_IN · ITEM_OUT · FLUID_IN · FE · STRESS · CONTROLLER）· 无 GAS</div></div>"
             "<div class='stat'><div class='n'>7</div><div class='l'>电芯配方（T2–T8 各 1 条 · 每次产出电芯 ×2）</div></div>"
             "<div class='stat'><div class='n sm'>6 入 · 1 液 · 1 出</div><div class='l'>BE 槽位：6 物品入槽 + 1 个 8,000 mB 通用电解液罐 + 1 出槽</div></div>"
             "<div class='stat'><div class='n'>P2 r4</div><div class='l'>研究节点 <code>sodium_ion_storage</code> 解锁</div></div>"
             "</div>" % (sum(pid_cnt.get(p["pid"], 0) for p in SP),
                         sum(v for k, v in pid_cnt.items() if k in kit.PART),
                         st["n_boxes"], sum(v for k, v in pid_cnt.items()), st["n_edges"]))
    A.append("<div class='principles' style='margin-top:10px'>"
             "<div class='pr'><b>一句话定位：</b>%s</div>"
             "<div class='pr'><b>签名：</b>%s</div>"
             "<div class='pr'><b>主色：</b>%s</div>"
             "<div class='pr'><b>边界：</b>电池方块本身不依赖本机才能「用」——9 档电池（T0–T8）都是单块、随放随用（放下即暴露 FE 能力）；"
             "本机只是生产链机器：把正极材料 / 负极材料 / 集流体 / 隔膜 / 电解液 / 固态电解质做成「电芯（含化成耗电）」，供 <b>T2–T8 电池方块</b>机械合成（7 条电芯配方）。"
             "T0 铅酸蓄电池、T1 镍氢电池不经本机；与火力发电机组互不依赖（纯受电机器）。</div>"
             "</div>" % (esc(machine.get("pitch", "")), esc(machine.get("signature", "")), esc(machine.get("palette", ""))))

    # ── 二、渲染 ──
    A.append("<h2 id='render'>二、3D 渲染（多角度）</h2>")
    zh = machine.get("zh", MID)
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
                 % (esc(lab), img_tag(img_data(im, quality=80, width=420), "%s %s" % (zh, lab)),
                    esc(sub)))
    A.append("</div>")
    A.append("<div class='svgcap'>视图说明：相机方位角 az 自 +X（东）起向 +Z（南）计；az=45° 即东南视角（正面 + 东端），az=135° 即西南视角（正面 + 西端），az=90° 自南向北正视，az=270° 自北向南看背面。"
             "渲染器：<code>_shared/render.py</code>（与火力发电 / 压滤套件同一套体素渲染器，同一 <code>parts.py</code> 真相源）。</div>")

    # ── 三、层图 ──
    A.append("<h2 id='layers'>三、层图与布局 <span class='hsub'>7×3×4 · 自 machine.json layout 生成</span></h2>")
    layers = RD.parse_grid(machine["layout"])
    SPART = {p["pid"]: p for p in SP}
    memo = {}

    def cellfn(tok):
        if tok not in memo:
            memo[tok] = cell_meta(tok, SP, SPART)
        return memo[tok]

    for y in (0, 1, 2):
        title, desc = LAYER_INFO[y]
        A.append("<div class='layerblock'><div class='layerhd'><b>%s</b><div class='ld'>%s</div></div>%s"
                 "<div class='legend'>"
                 "<span class='lg'><i style='background:#221a10;border:1px solid #8a5a2a'></i>端口（ITEM_IN / ITEM_OUT / FLUID_IN / FE / STRESS）</span>"
                 "<span class='lg'><i style='background:#25170f;border:1px solid #a05a2a'></i>中控台 K（CONTROLLER）</span>"
                 "<span class='lg'><i style='background:#10201f;border:1px solid #2f6f6c'></i>专属件 v5s_bcl_*（oh / cl / wn / fh）</span>"
                 "<span class='lg'><i style='background:#1b1c17;border:1px solid #3b3a2e'></i>通用件 · 暖瓷饰面（dz:porcelain / kj:porcelain / jl:porcelain / dg:porcelain）</span>"
                 "<span class='lg'><i style='background:#141a1f;border:1px solid #2c3842'></i>通用件 · 钢灰（dz:steel / yb / rg / lq / zf / mp / dy / hl / bp）</span>"
                 "<span class='lg'>箭头 = 朝向（↑ 北 / → 东 / ↓ 南 / ← 西）</span>"
                 "</div></div>"
                 % (esc(title), desc, layer_table(layers, y, cellfn)))
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 1 · 电芯装配线 y=0 基座层俯视平面（北在上，z=0 北/后 → z=3 南/前；x=0 西 → x=6 东）——6 个端口 / 中控全部嵌在基座外圈并朝外，基座按工位分 暖瓷 / 钢灰 / 立柱 / 母线 / 电机 / 导轨；下方色带为上方 y=1..2 对应工艺段。</div></div>" % svg_plan(machine["layout"]))
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 2 · 工艺流程（自西向东）：投料 → 涂布烘干 → 辊压 → 卷绕 → 注液 → 化成（耗 FE）→ 出电芯；通用电解液经北侧 FLUID_IN 进 1 只 8,000 mB 液罐（不区分钠 / 锂，固态配方免注液）；每条配方固定产出电芯 ×2。</div></div>" % svg_flow())

    # ── 四、端口表 ──
    A.append("<h2 id='ports'>四、端口表 <span class='hsub'>6 个接口（坐标 (x,y,z) · facing）· 两两不相邻（最小曼哈顿距离 2）</span></h2>")
    A.append("<div class='rwrap'><table class='ptab'>"
             "<tr><th>角色</th><th>坐标 (x,y,z)</th><th>朝向</th><th>方块</th><th>作用 / 说明</th><th>layout token</th></tr>")
    for role in ROLE_ORDER:
        pm = PORT_META[role]
        pos = roles[role][0]
        tok = next(k for k, r in BASE2ROLE.items() if r == role)
        A.append("<tr><td><b style='color:%s'>%s</b></td><td class='num'><code>(%d,%d,%d)</code></td>"
                 "<td class='face'>%s %s</td><td><code>%s</code></td><td>%s</td><td><code>%s:%s</code></td></tr>"
                 % (pm["color"], esc(role), pos[0], pos[1], pos[2], pm["face"], pm["face_zh"],
                    esc(pm["block"]), esc(pm["desc"]), esc(tok), pm["face"]))
    A.append("</table></div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>说明：无 GAS（气体口）、无 FLUID_OUT（液体出液口）；"
             "FE 为 <code>machine_fe_port</code> 纯受电（<code>maxExtract=0</code>），由 <code>MachineEnergyStorage</code> 承接；"
             "STRESS 为 <code>machine_stress_port</code>（Create 应力输入，仅此一格接入应力网络）；"
             "FLUID_IN 为 <code>machine_fluid_port</code>，只进不出（BE 只接受通用电解液，1 罐 8,000 mB；固态配方免注液）。"
             "坐标与朝向和 <code>machine.json</code> / <code>summary.json</code> 的 <code>stats.roles</code> 逐项核对一致。</p>")

    # ── 五、专属件 ──
    A.append("<h2 id='parts'>五、4 件专属件 <span class='hsub'>v5s_bcl_* · 全部 facing=\"4\" / 规范朝向 :N（正面朝南）· %d 格</span></h2>" % sp_cells)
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
            "<div class='pbody'><div class='col'>%s<div class='cap'>3D 单件（az=45° el=26°）· 规范朝向正面朝南</div></div>"
            "<div><div class='pdesc'><b>%s</b> · %s<br>%s</div><div class='boxes'>盒表：%s</div>"
            "<div class='pal'>配色：暖瓷 porcelain<span class='sw' style='background:#e8dfc8'></span>"
            "钢灰 steel<span class='sw' style='background:#9aa3ab'></span>"
            "铜 copper<span class='sw' style='background:#b8703c'></span>"
            "蓝青识别带 teal<span class='sw' style='background:#3fa7a3'></span>"
            "<span class='sw' style='background:#2b7c79'></span>（每面独立手绘 · 每面 ≤7 色 · 无连纹）</div></div></div>"
            "<div class='pfaces'>%s<div class='cap'>六面 16×16 贴图（按 北 · 东 · 南 / 西 · 上 · 下 排列；16px 原图 NEAREST 放大 6×）</div></div></div>"
            % (esc(p.get("zh", pid)), esc(p.get("en", "")), esc(pid), esc(p["token"]), esc(SPECIAL_BLOCK[pid]),
               len(p["boxes"]), cnt,
               img_tag(img_data(sp["img3d"], quality=85), "%s 3D 单件" % p.get("zh", pid)),
               esc(p.get("zh", pid)), esc(p.get("en", "")), esc(p.get("desc", "")), esc(boxes),
               img_tag(img_data(sp["faces"], fmt="PNG"), "%s 六面贴图" % p.get("zh", pid))))
    A.append("</div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>朝向约定：四件均 <code>facing=\"4\"</code>（4 向旋转），规范朝向 <code>:N</code> 的正面朝南（局部 +Z），贴图按绝对坐标投影；"
             "布局中 4 件全部以 <code>:S</code>（facing=0，即规范朝向）摆放 —— 与 <code>parts.py</code> 的 <code>SPECIAL</code> 表和 <code>SUMMARY.special_parts</code> 逐项核对一致；未改 <code>parts.py</code> 几何语义。</p>")

    # ── 六、通用件图鉴 ──
    A.append("<h2 id='kit'>六、新通用机件 v5 图鉴（19 件 · 本机用到 %d 件）</h2>" % len(used_kit))
    used_flat = []
    for p in used_kit:
        for tok, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0])):
            if tok.split(":")[0] == p["token"]:
                pt = pretty_tok(tok)
                used_flat.append("<code>%s</code> %s×%d" % (pt, tok_zh(pt), n))
    A.append("<p style='color:var(--dim);font-size:12.5px'>本机用到的 %d 种通用件（按「基础件+饰面」计格）："
             % len(used_kit) + "、".join(used_flat)
             + "（<code>dz</code> / <code>kj</code> / <code>jl</code> / <code>dg</code> 可按工位选暖瓷 <code>:porcelain</code> 或钢灰 <code>:steel</code> 饰面，其余为钢灰 / 深色原色）。"
             "其余 %d 件为同套件图鉴（未在本机使用）。</p>" % (19 - len(used_kit)))
    A.append("<div class='kgal'>%s</div>" % MP.kit_gallery())

    # ── 七、配方与运行 ──
    A.append("<h2 id='recipes'>七、配方、槽位与运行逻辑 <span class='hsub'>7 条 machine_recipe（machine = battery_cell_line）</span></h2>")
    A.append("<div class='stats'>"
             "<div class='stat'><div class='n'>6</div><div class='l'>物品入槽（LCO / LFP / 三元 / 固态各用 5 种物品；现有 GasMachineBlockEntity 只有 4 入槽，故本机独立 BE）</div></div>"
             "<div class='stat'><div class='n'>1 × 8000</div><div class='l'>1 个通用电解液罐（8,000 mB，不区分钠 / 锂）· 只进不出 · 固态配方免注液</div></div>"
             "<div class='stat'><div class='n'>1</div><div class='l'>出槽（输出电芯 ×2 / 次；放不下则「输出满」冻结在满进度）</div></div>"
             "<div class='stat'><div class='n'>32,000 FE</div><div class='l'>蓄电缓冲（最大受电 1024 FE/t · 只进不出 · maxExtract=0）</div></div>"
             "<div class='stat'><div class='n'>32 / 40 / 48 / 64 SU</div><div class='l'>配方应力占用（辊压 / 卷绕动力；转速不足暂停冻结）</div></div>"
             "<div class='stat'><div class='n'>7</div><div class='l'>GUI 状态：未成型 / 缺料 / 缺液 / 转速不足 / 缺电 / 运行 / 输出满（停机冻结保留进度）</div></div>"
             "</div>")
    A.append(build_recipe_table())
    A.append("<div class='svgcap'>均摊 FE/t = 总 FE ÷ 刻 向上取整（每刻扣 ceil(总 FE ÷ 刻)）。全部 7 条为 <code>unit_operations:machine_recipe</code>，<code>machine = battery_cell_line</code>；"
             "输入 4–5 种物品 + 0–1 种电解液（≤6 物品槽 + 1 个 8,000 mB 液罐；通用电解液 1,000 mB，固态配方免注液），产出均为对应电芯 ×2，热一律常温（不加热）。"
             "新物品 <code>lco_cathode</code>（钴酸锂）/ <code>sulfur_carbon_cathode</code>（硫碳复合正极）/ <code>lithium_foil</code>（锂箔）由电池侧新增（贴图实装时以真实为准）。</div>")
    A.append("<div class='principles' style='margin-top:12px'>"
             "<div class='pr'><b>进料即耗（原子扣料）：</b>凑齐一条配方后同 tick 原子扣掉全部物品与液体，按 ticks 逐刻推进，每刻扣 <code>ceil(fe / ticks)</code> 并占用配方应力（32 / 40 / 48 / 64 SU）；"
             "进料口只收本机配方认得的原料，进液口只收通用电解液（不区分钠 / 锂；固态配方免注液）。</div>"
             "<div class='pr'><b>停机冻结：</b>缺料 / 缺液 / 转速不足 / 缺电 / 输出满一律暂停并冻结进度，<b>不扣 FE、不退料</b>；抽走输出后继续交付；未成型不加工、不吃电与应力。</div>"
             "<div class='pr'><b>独立 BE：</b><code>BatteryCellLineBlockEntity</code>（<code>MultiblockController</code> + <code>ContainerData</code> + <code>IHaveGoggleInformation</code>，读现有 <code>MachineRecipe</code>）；"
             "复用现有序列化 / 校验 / JEI 类目；<code>BatteryCellLineSpec</code> 登记进 <code>MachineSpecs.ALL</code>（布局 / 端口反查 / 蓝图共用）。</div>"
             "<div class='pr'><b>下游与边界：</b>各电芯 → 4 电芯 + 铝锭×2 + 铜板（Create）×1 + control_pcb → 对应 T2–T8 电池方块（机械合成；T3 钴酸锂 18650 / T7 锂硫同为 4 电芯 + 铝锭×2 + 铜板×1 + control_pcb，T8 超容为 4 电芯 + 特种钢锭×2 + 铜板×2）；"
             "电池方块本身随放随用、不依赖本机；本机不吃气体、不产液体、与火力发电机组互不依赖（纯受电，设计值 32,000 FE 缓冲 / 1024 FE/t 最大受电）。</div>"
             "</div>")

    # ── 八、研究树 ──
    A.append("<h2 id='research'>八、研究树位置 <span class='hsub'>sodium_ion_storage · chem 分支 · P2 r4</span></h2>")
    A.append("<div class='svgbox'>%s<div class='svgcap'>图 3 · 9 个电池档位节点中与电芯装配线直接相关的部分：sodium_ion_storage 解锁本机（中控台 + 4 专属件）与 cell_sodium_ion；其余 6 条电芯配方分别挂在 T3–T8 电池档位节点上。</div></div>" % svg_research())
    A.append("<div class='rwrap'><table class='rtab' style='min-width:760px'>"
             "<tr><th>节点</th><th>阶段 / 阶</th><th>成本（RANK_COST）</th><th>前置</th><th>样件</th><th>门禁</th><th>解锁（与本机相关）</th></tr>"
             "<tr><td><code>lead_acid_storage</code></td><td style='white-space:nowrap'>P1 r2</td><td style='white-space:nowrap'>6 卡 / 6,000 FE / 60 s</td><td><code>chemical_engineering</code>、<code>leaching_vat</code></td>"
             "<td>lead_acid_battery</td><td class='num'>2 条</td><td>T0 铅酸蓄电池（不经本机；是 sodium 节点的前置）</td></tr>"
             "<tr><td><code>nimh_storage</code></td><td style='white-space:nowrap'>P2 r3</td><td style='white-space:nowrap'>8 卡 / 8,000 FE / 75 s</td><td><code>lead_acid_storage</code>、<code>organic_chemicals</code></td>"
             "<td>nimh_battery</td><td class='num'>2 条</td><td>T1 镍氢电池（不经本机；chem_hydrogen_storage_alloy / mix_nimh_battery）</td></tr>"
             "<tr><td><code>sodium_ion_storage</code> ★</td><td style='white-space:nowrap'><b>P2 r4</b></td><td style='white-space:nowrap'><b>10 卡 / 12,000 FE / 90 s</b></td>"
             "<td><code>lead_acid_storage</code>、<code>sintering_furnace</code>、<code>steam_reformer</code>、<code>organic_chemicals</code></td>"
             "<td>sodium_ion_battery</td><td class='num'>6 条</td>"
             "<td><b>电芯装配线中控台 + 4 件 v5s_bcl_* 专属件 + cell_sodium_ion</b>（另含 chem_sodium_carbonate / sinter_sodium_cathode / sinter_hard_carbon / chem_dmc / chem_sodium_electrolyte / craft_sodium_ion_battery）</td></tr>"
             "<tr><td><code>lco_storage</code></td><td style='white-space:nowrap'>P3 r5</td><td style='white-space:nowrap'>12 卡 / 16,000 FE / 120 s</td><td><code>lfp_blade_storage</code>、<code>organic_chemicals</code></td>"
             "<td>lco_18650_battery</td><td class='num'>3 条</td><td>cell_lco_18650（+ chem_lco_cathode / craft_lco_18650_battery）</td></tr>"
             "<tr><td><code>lfp_blade_storage</code></td><td style='white-space:nowrap'>P3 r4</td><td style='white-space:nowrap'>10 卡 / 12,000 FE / 90 s</td><td><code>sodium_ion_storage</code>、<code>roasting_kiln</code>、<code>electrolysis</code></td>"
             "<td>lfp_blade_battery</td><td class='num'>11 条</td><td>cell_lfp_blade（+ 锂辉石 5 条 / 铝 2 条 / 锂离子电解液 / 磷酸铁 / LFP 正极 / 刀片电池）</td></tr>"
             "<tr><td><code>ncm_4680_storage</code></td><td style='white-space:nowrap'>P3 r5</td><td style='white-space:nowrap'>12 卡 / 16,000 FE / 120 s</td><td><code>lfp_blade_storage</code></td>"
             "<td>ncm_4680_battery</td><td class='num'>5 条</td><td>cell_ncm_4680（+ 氢氧化锂 / 高镍前驱体 / 高镍正极 / 硅碳负极 / 三元大圆柱电池）</td></tr>"
             "<tr><td><code>solid_state_storage</code></td><td style='white-space:nowrap'>P4 r6</td><td style='white-space:nowrap'>16 卡 / 24,000 FE / 150 s</td><td><code>ncm_4680_storage</code>、<code>sintering_furnace</code></td>"
             "<td>solid_state_battery</td><td class='num'>2 条</td><td>cell_solid_state（+ chem_latp / craft_solid_state_battery）</td></tr>"
             "<tr><td><code>li_s_storage</code></td><td style='white-space:nowrap'>P4 r6</td><td style='white-space:nowrap'>16 卡 / 24,000 FE / 150 s</td><td><code>solid_state_storage</code>、<code>organic_chemicals</code></td>"
             "<td>li_s_battery</td><td class='num'>4 条</td><td>cell_li_s（+ chem_sulfur_carbon_cathode / chem_lithium_foil / craft_li_s_battery）</td></tr>"
             "<tr><td><code>supercapacitor_storage</code></td><td style='white-space:nowrap'>P4 r6</td><td style='white-space:nowrap'>16 卡 / 24,000 FE / 150 s</td><td><code>lfp_blade_storage</code>、<code>super_solid_aggregation</code></td>"
             "<td>supercapacitor</td><td class='num'>2 条</td><td>cell_supercap（+ chem_activated_carbon / craft_supercapacitor）</td></tr>"
             "</table></div>")
    A.append("<p style='color:var(--dim);font-size:12.5px'>说明：<code>MACHINE_STAGE['battery_cell_line'] = 'P2'</code>（机器阶段走 sodium_ion_storage 的 P2）；"
             "sodium_ion_storage 解锁<b>本机（中控台 + 4 专属件）与首条电芯配方 cell_sodium_ion</b>，其余 6 条电芯配方分属 T3–T8 六个电池档位节点（均以 sodium_ion_storage 为直接或传递前置）；"
             "lco_storage / li_s_storage 另需 organic_chemicals。"
             "研究树总量：61 节点（60 可研）/ 372 门禁 / 174 前置边；9 个电池节点合计 106 卡 / 146,000 FE / 1,005 s（数据对齐 <code>预览/储能电池-20261229</code> §7）。</p>")

    # ── 九、实装落点与验证清单 ──
    A.append("<h2 id='impl'>九、实装落点与验证清单 <span class='hsub'>§12 精简（本机相关部分）· 待拍板后再实装</span></h2>")
    A.append("<div class='warnbox'><b>当前状态：尚未实装。</b> 本节是拍板后的施工清单：电芯装配线机器、4 件专属件、中控台、配方、蓝图、研究门禁均未落入 <code>src/</code>；"
             "本套件只提供设计真相源（<code>_work/battery_cell_line/machine.json</code> + <code>parts.py</code>）与预览。</div>")
    A.append("<div class='principles'>"
             "<div class='pr'><b>待实装文件（建议）</b><ul class='chk'>"
             "<li><code>multiblock/BatteryCellLineSpec.java</code> —— <code>MachineSpec</code> 登记进 <code>MachineSpecs.ALL</code>（7×3×4 布局 / 6 端口反查 / 蓝图共用）</li>"
             "<li><code>block/BatteryCellLineConsoleBlock.java</code> —— <code>machine_console_battery_cell_line</code></li>"
             "<li><code>blockentity/BatteryCellLineBlockEntity.java</code> —— <code>MultiblockController</code> + <code>ContainerData</code> + <code>IHaveGoggleInformation</code>；6 物品入槽 + 1 个 8,000 mB 通用电解液罐 + 1 出槽；读现有 <code>MachineRecipe</code>；<code>MachineEnergyStorage</code> 纯受电 <code>maxExtract=0</code></li>"
             "<li><code>menu/BatteryCellLineMenu.java</code> + <code>client/BatteryCellLineScreen.java</code>（沿用通用机器面板模板）</li>"
             "<li>注册：<code>ModV5Blocks</code> 追加 4 个 <code>v5s_bcl_*</code>；<code>ModBlockCapabilities</code> 加 FLUID_IN 分支；<code>ModCreativeTabs</code>；<code>ClientSetup</code>（Screen）</li>"
             "</ul></div>"
             "<div class='pr'><b>资源与数据</b><ul class='chk'>"
             "<li>4 件专属件方块状态 / 模型 / 贴图（<code>parts.py</code> 手绘贴图 + 盒表 → 生成器，与 <code>V5Shapes</code> 4 条盒表一致）</li>"
             "<li>7 条 <code>machine_recipe</code>（machine = <code>battery_cell_line</code>）：cell_sodium_ion / cell_lco_18650 / cell_lfp_blade / cell_ncm_4680 / cell_solid_state / cell_li_s / cell_supercap —— 数值照本页配方表；6 条需通用电解液 1,000 mB，cell_solid_state 免注液</li>"
             "<li>新物品 <code>lco_cathode</code> / <code>sulfur_carbon_cathode</code> / <code>lithium_foil</code> 由电池侧新增（<code>ModBatteryMaterials</code>；贴图实装时以真实为准）</li>"
             "<li>lang zh/en、掉落表、JEI 机器配方页（复用现有 <code>machine_recipe</code> 类目 + 新催化剂）</li>"
             "<li>蓝图「电芯装配线蓝图.nbt」（<code>gen_blueprint_gas.py</code> 表加 <code>\"battery_cell_line\": \"电芯装配线蓝图.nbt\"</code>；蓝图安装表 +1）</li>"
             "<li>手册第 24 页《储能电池》含本机一栏（总览 / 端口 / 槽罐 / 7 配方 / 状态 / 面板与护目镜 / 蓝图与合成 / 下游）</li>"
             "</ul></div>"
             "<div class='pr'><b>研究门禁收口（research_tree_data.py）</b><ul class='chk'>"
             "<li><code>NODE_DEFS</code> 追加 9 个电池档位节点（T0–T8：含 <code>sodium_ion_storage</code>：chem · P2 · rank 4 · 10 卡 / 12,000 FE / 90 s · 门禁 6 条 · 前置 lead_acid_storage / sintering_furnace / steam_reformer / organic_chemicals；<code>lco_storage</code> P3 r5；<code>li_s_storage</code> P4 r6）</li>"
             "<li><code>MACHINE_STAGE['battery_cell_line'] = 'P2'</code>；<code>unlock.machine = battery_cell_line</code>、<code>unlock.console = craft_machine_console_battery_cell_line</code></li>"
             "<li><code>BATTERY_RECIPE_TO_NODE</code> 归位：cell_sodium_ion → sodium_ion_storage；cell_lco_18650 → lco_storage；cell_lfp_blade → lfp_blade_storage；cell_ncm_4680 → ncm_4680_storage；cell_solid_state → solid_state_storage；cell_li_s → li_s_storage；cell_supercap → supercapacitor_storage</li>"
             "<li><code>ResearchUiLayout.NODE_COUNT</code> → 60（树 61 节点 / 60 可研 / 372 门禁 / 174 前置边）；重跑 <code>gen_research_tree.py</code> / <code>reachability.py</code>（拓扑校验：阶段 / 阶 / 成本不早于、不便宜于任何前置；0 阻塞）</li>"
             "</ul></div>"
             "<div class='pr'><b>验证清单（实装后跑）</b><ul class='chk'>"
             "<li>静态校验：<code>check_model_solid</code> / <code>check_model_faces</code> / <code>check_blockstates</code> / <code>check_lang_keys</code> / <code>check_blueprint_installer</code>；"
             "<code>check_energy_sink.py --selftest</code>（含 h–k 注入）与全绿（<code>machine_fe_port</code> 纯受电 <code>maxExtract=0</code> 属受控豁免）</li>"
             "<li>研究：<code>audit.py</code> / <code>reachability.py</code>（61 节点 / 60 可研、0 阻塞）</li>"
             "<li>构造冒烟：BatteryCellLineSpec + ConsoleBlock + BE + Menu/Screen；4 个 <code>v5s_bcl_*</code> 注册与世界渲染</li>"
             "<li>实机手测：7×3×4 成型检测（缺格 / 多格 / 错向）；6 端口朝向与端口反查；6 入槽 + 1 个 8,000 mB 电解液罐 + 1 出槽 GUI；"
             "7 条配方投料 / 缺料 / 缺液 / 缺电 / 转速不足 / 输出满 / 停机冻结（cell_solid_state 免注液）；FE 只进不出；应力 32 / 40 / 48 / 64 SU；无 GAS、无 FLUID_OUT；蓝图放置；JEI 机器配方页；手册第 24 页</li>"
             "<li>依赖核对：与火力发电机组互不依赖（纯受电）；电池方块充放不依赖本机；T2–T8 电池合成需要电芯（来自本机）；T0 / T1 不经本机</li>"
             "</ul></div>"
             "</div>")

    A.append("<div class='foot'>机械动力：工法 · 新一系 · 电芯装配线 设计预览（%s）· 仅设计预览，未实装<br>"
             "生成器：<code>预览/新一系-电芯装配线-20261229/gen_index.py</code> · 单文件离线（全部图片 base64 内嵌，0 外链）· "
             "数据来源：<code>预览/储能电池-20261229/index.html</code> §5 / §5.1 / §7 / §10 / §12 · <code>_work/battery_cell_line/machine.json</code> + <code>parts.py</code></div>"
             % DATE)
    A.append("</div>")
    A.append("<script>document.querySelectorAll('nav.top a').forEach(a=>a.addEventListener('click',e=>{var t=document.querySelector(a.getAttribute('href'));if(t){e.preventDefault();t.scrollIntoView({behavior:'smooth'});}}));</script>")
    A.append("</body></html>")
    return "\n".join(A)


# ═══════════════════════════════════════════════════════════════════════════
# 设计说明（design.md）+ _plan.md
# ═══════════════════════════════════════════════════════════════════════════
DESIGN_MD = """# 电芯装配线 `battery_cell_line` · 设计说明

## 一、一句话定位

电池 9 档阶梯（T0–T8）中 **T2–T8 七种电芯**的唯一生产机器：7×3×4 暖瓷卧式流水线（正面朝南），把正极材料 / 负极材料 / 集流体 / 隔膜 / 电解液 / 固态电解质做成 7 种电芯（钠离子 / 钴酸锂 18650 / 刀片 LFP / 4680 / 固态 / 锂硫 / 超容）——**涂布烘道 → 辊压 → 卷绕 → 注液 → 化成柜**。
电池方块本身仍是单块、随放随用、不依赖本机；T0 铅酸蓄电池 / T1 镍氢电池不经本机。

## 二、签名剪影

- **7×3×4 卧式长条**（x0..6 / y0..2 / z0..3）：y=0 分区基座（暖瓷 / 钢灰地台 + 母线 / 电机 / 导轨 / 立柱）；y=1..2 机身沿东西向一字排开 5 个工艺段，正面 z=3 朝南。
- **自西向东的工艺流**：
  - **x0..1 涂布烘道罩 `oh`**（2 格宽 × 2 层高 × 2 深，4 格）：正面 z=3 两格为暗烘道口 + 蓝青加热丝 + 铜热风条；顶部 y=2 z=1 两格为排气集气罩与排气短筒（`oh` 共 6 格）；顶部前沿以折板顶 `dg:porcelain` 2×2 收檐。
  - **x2 辊压机 `cl`**：z2..3 双辊机身（正面两根圆辊水平明暗 + 铜轴心端头），z1 为其驱动电机 `dy`；顶面 (2,2,1) 顶梁 + 铜调节手轮，前沿 (2,2,3) 压力表 `yb`。
  - **x3 卷绕头 `wn`**：z2..3 两层、正面铜色卷盘（同心卷绕层 + 蓝青极片舌带 + 中心轴头）；顶部 y=2 z1..2 两格接主轴罩 / 卷盘，前沿 (3,2,3) 桁架梁 `jl:porcelain`（透过桁架可见铜色卷盘）。
  - **x4 注液头 `fh` + 单只 8,000 mB 通用电解液罐 `lq` + 计量泵 `bp` + 注液阀 `zf`**：z2..3 两层注液头（正面蓝青滴嘴）；上方 y=2 z1 为 1 只立式储液罐 `lq`（8,000 mB，不区分钠 / 锂，对应 BE 的单罐）、z2 为计量泵 `bp`、z3 前沿为注液阀 `zf`；北侧服务脊 (4,2,0) 为进液管段 `rg`。
  - **x5..6 化成柜**：`dz:porcelain` / `dz:steel` 分色柜体 + 前脸蓝玻璃仪表盘 `yb` (5,1,3) + 前角框架立柱 `kj:porcelain` (6,1,3)；柜顶 = 排气柱 `kj` (5,2,1) + 仪表 `yb` (5,2,2) + `dz:porcelain` / `dz:steel` 顶板 + 前沿折板檐 `dg:porcelain` (5..6,2,3)。
- **屋面**：北侧 z=0 服务脊 `rg · rg · zf · rg · rg · mp · mp`（烘道排风管 → 风阀 → 排风 / 进液管 → 化成充电母线）；折板顶 `dg:porcelain` 仅 6 格（烘道顶 2×2 + 化成柜前檐 2 格）。
- **正面 z=3 的 y=1**：`oh · oh · cl · wn · fh · yb · kj`（烘道口 ×2 / 辊压机 / 卷绕盘 / 注液滴嘴 / 蓝玻璃仪表 / 框架立柱）—— 5 个工位正面一字排开。
- **正面 z=3 的 y=2**：`dg · dg · yb · jl · zf · dg · dg`（折板檐 / 压力表 / 桁架 / 注液阀 / 折板檐）。

## 三、主色饰面

- **主色：暖瓷白 `porcelain`**：烘道罩 `oh`、卷绕背板、化成柜体与柜顶板 `dz:porcelain`、部分基座 / 裙板与折板顶 `dg:porcelain`。
- **辅色：钢灰 `steel`**：设备基座与屋面检修板 `dz:steel`、辊压机、注液歧管、仪表 `yb`、桁架 `jl`、框架立柱 `kj`、管段 `rg`、风阀 / 注液阀 `zf`、计量泵 `bp`、母排段 `mp`、电机 `dy`、导轨段 `hl`、单只储液罐 `lq`。
- **点缀：铜色 `copper`**（烘道热风管 / 辊压机铜轴心 / 卷绕盘 / 注液弯头 / 化成充电母线）+ **蓝青识别带 `teal`**（`#3fa7a3` / `#2b7c79`：烘道加热丝、注液滴嘴、极片舌带）+ 蓝玻璃仪表窗 `yb`。
- 4 件专属件每件每面 16×16 独立手绘、每面 ≤7 色、不连纹；通用件自带连纹（`dz` / `kj` / `jl` / `dg` 可按工位选 `:porcelain` 暖瓷或 `:steel` 钢灰饰面，并入机体分色）。

## 四、逐层说明

> x 0..6 西→东；z 0..3 北（后）→ 南（前 / 正面 z=3）；y 0..2 下→上。全部 84 格非空气、0 空气。

**y=0 分区基座层（暖瓷 / 钢灰地台 + 母线 / 电机 / 导轨 / 立柱 + 6 端口 / 中控）**

```
z=0  FE:W   dz:porcelain  dz:steel  kj:porcelain  FLUID_IN:N  kj:porcelain  STRESS:E
z=1  mp  dz:steel  dy  dz:steel  dz:steel  mp  dy
z=2  hl  dz:porcelain  dz:steel  kj:porcelain  dz:steel  dz:porcelain  hl
z=3  IN:S  dz:porcelain  dz:steel  K:S  dz:steel  dz:porcelain  OUT:S
```

- 前 / 后裙板按工位交替 暖瓷 `dz:porcelain` 与钢灰 `dz:steel`（南侧 x1/x5 暖瓷、x2/x4 钢灰；北侧 x1 暖瓷、x2 钢灰、x3/x5 框架立柱 `kj:porcelain`）；西端 (0,0,1) 母线入口 `mp` + (0,0,2) 导轨段 `hl`，东端 (6,0,1) 驱动电机 `dy` + (6,0,2) 导轨段 `hl`；机底 z=1 贯通 `mp · dz:steel · dy（辊压驱动）· dz:steel · dz:steel · mp · dy（东端驱动）`；z=2 前侧基础 `hl · 暖瓷 / 钢灰 / kj:porcelain / 钢灰 / 暖瓷 · hl`。
- 6 个功能口全嵌在外圈并朝外：北 / 后侧 `FE (0,0,0)` 朝西（`machine_fe_port` 纯受电）、`FLUID_IN (4,0,0)` 朝北（通用电解液，1 个 8,000 mB 液罐，不区分钠 / 锂）、`STRESS (6,0,0)` 朝东；南 / 前侧 `ITEM_IN (0,0,3)`、`CONTROLLER (3,0,3)`、`ITEM_OUT (6,0,3)` 均朝南。
- 6 个接口两两不相邻（最小曼哈顿距离 2：FLUID_IN 与 STRESS）。

**y=1 工艺层**

```
z=0  kj:porcelain  dz:porcelain  dz:steel  dy  dz:steel  dz:porcelain  kj:porcelain
z=1  dz:porcelain  dz:steel  dy  dz:steel  dz:steel  dz:porcelain  dz:steel
z=2  oh:S  oh:S  cl:S  wn:S  fh:S  dz:porcelain  dz:porcelain
z=3  oh:S  oh:S  cl:S  wn:S  fh:S  yb:S  kj:porcelain
```

- 前脸 z=3：x0..1 `oh` ×2（2×2 烘道口面，与 z2 共 4 格）；x2 `cl` ×2（z2..3）；x3 `wn` ×2（z2..3）；x4 `fh` ×2（z2..3）；x5 前沿 `yb`；x6 前角 `kj:porcelain`。
- 背墙 z=0：`kj:porcelain · dz:porcelain · dz:steel · dy（卷绕驱动电机）· dz:steel · dz:porcelain · kj:porcelain`（两端框架柱 + 瓷 / 钢分色墙板）。
- 内排 z=1：烘道后段 `dz:porcelain` / `dz:steel`、辊压驱动 `dy`、卷绕 / 注液后箱与化成后舱 `dz:steel` / `dz:porcelain`。

**y=2 屋面与顶部设备层**

```
z=0  rg  rg  zf  rg  rg  mp  mp
z=1  oh:S  oh:S  cl:S  wn:S  lq:S  kj:porcelain  dz:porcelain
z=2  dg:S  dg:S  dz:steel  wn:S  bp  yb:S  dz:steel
z=3  dg:S  dg:S  yb:S  jl:porcelain:S  zf  dg:S  dg:S
```

- 北侧 z=0 服务脊：`rg ×2`（烘道排风管）→ `zf` 风阀 → `rg ×2`（排风 / 进液管）→ `mp ×2`（化成充电母线）。
- x0..1 烘道顶：`oh` 排气罩 ×2（z1）+ `dg:porcelain` 折板顶 2×2（z2..3）；x2 辊压机顶：`cl` 顶梁手轮 (2,2,1) + `dz:steel` 顶板 (2,2,2) + 前沿压力表 `yb` (2,2,3)；x3 卷绕顶：`wn` ×2（z1..2）+ 前沿桁架 `jl:porcelain` (3,2,3)；x4 注液：单只立式储液罐 `lq` (4,2,1)（8,000 mB 通用电解液）+ 计量泵 `bp` (4,2,2) + 前沿注液阀 `zf` (4,2,3)；x5..6 化成柜顶：`kj:porcelain` 排气柱 (5,2,1) + `yb` 表 (5,2,2) + `dz:porcelain` / `dz:steel` 顶板 + 前沿折板檐 `dg:porcelain` 2 格 (5..6,2,3)。

**用件统计**：`dz:steel`×16、`dz:porcelain`×12、`kj:porcelain`×7、`dg:porcelain`×6、`bcl_oven_hood`×6、`dy`×4、`mp`×4、`rg`×4、`bcl_winder`×4、`bcl_calender`×3、`yb`×3、`bcl_fill_head`×2、`hl`×2、`zf`×2、`jl:porcelain`×1、`lq`×1、`bp`×1，另中控台 ×1、端口 ×5 = 84 格；模型盒子 318、接触边 496、几何分量 1（悬空 0）。

## 五、端口表（坐标 (x,y,z) · facing）

| 角色 | 坐标 | facing | 方块 | 说明 |
|---|---|---|---|---|
| `CONTROLLER` | `(3,0,3)` | S 朝南 | `machine_console_battery_cell_line` | 正面居中基座 · 电芯装配线中控台（专用 GUI：6 入槽 / 1 出槽 / 1 个 8,000 mB 电解液罐 / 进度 / FE / 应力 / 状态灯） |
| `ITEM_IN` | `(0,0,3)` | S 朝南 | `item_input_port` | 正面西端基座 · 投料（正极 / 负极 / 铝箔 / 铜板 / 玄武岩纤维 / 固态电解质；只收本机配方认得的原料） |
| `ITEM_OUT` | `(6,0,3)` | S 朝南 | `item_output_port` | 正面东端基座 · 出电芯（7 条配方均 ×2 / 次） |
| `FLUID_IN` | `(4,0,0)` | N 朝北 | `machine_fluid_port` | 北侧基座 · 通用电解液进（不区分钠 / 锂），1 个液罐 8,000 mB，只进不出；固态电芯配方免注液 |
| `FE` | `(0,0,0)` | W 朝西 | `machine_fe_port` | 西侧基座 · 纯受电（`maxExtract=0`；缓冲 32,000 FE，最大受电 1,024 FE/t） |
| `STRESS` | `(6,0,0)` | E 朝东 | `machine_stress_port` | 东端基座 · 应力输入（辊压 / 卷绕动力；配方占用 32 / 40 / 48 / 64 SU） |

无 GAS、无 FLUID_OUT；6 个接口两两不相邻（最小曼哈顿距离 2：FLUID_IN (4,0,0) 与 STRESS (6,0,0)）。

## 六、专属件（4 件，全部 `facing="4"` / 规范朝向 `:N` 正面朝南）

| token | pid | 方块 id | 中文 / 英文 | 盒数 | 说明 |
|---|---|---|---|---|---|
| `oh` | `bcl_oven_hood` | `v5s_bcl_oven_hood` | 涂布烘道罩 / Coating Oven Hood | 3 | 暖瓷长罩体 + 顶部排气集气罩与排气短筒；正面暗烘道口 + 蓝青加热丝 + 铜热风条，背面排气格栅，东西侧铜热风管 / 蓝青液位条，顶面钢排气格栅 + 铜边条，底面两条蓝青加热管 |
| `cl` | `bcl_calender` | `v5s_bcl_calender` | 辊压机 / Calender Roll Stand | 4 | 底座 + 上下两根沿 X 贯通钢辊 + 顶梁；南北面水平圆柱明暗 + 铜轴心端头，东西端面圆形辊端（钢辊环 + 铜轴心 + 键槽），顶面中央铜调节手轮，底面安装螺栓 |
| `wn` | `bcl_winder` | `v5s_bcl_winder` | 卷绕头 / Winder Head | 3 | 暖瓷背板 + 钢主轴臂 + 正面铜色卷盘；背面铜电缆接口，正面同心卷绕层（铜 / 暗铜交替）+ 蓝青极片舌带 + 中心轴头 |
| `fh` | `bcl_fill_head` | `v5s_bcl_fill_head` | 注液头 / Electrolyte Fill Head | 4 | 顶歧管 + 颈管 + 收口喷嘴 + 滴嘴；暖瓷 + 钢灰框 + 蓝青电解液管 / 滴嘴，顶面钢盖进液口 + 螺栓，东侧铜进液弯头，底面蓝青滴孔 |

## 七、槽位、运行逻辑与配方（7 条）

- **BE**：`BatteryCellLineBlockEntity`（`MultiblockController` + `ContainerData` + `IHaveGoggleInformation`，读现有 `MachineRecipe`）——**6 物品入槽 + 1 个 8,000 mB 通用电解液罐（不区分钠 / 锂）+ 1 出槽**；蓄电 32,000 FE（最大受电 1,024 FE/t，只进不出，`maxExtract=0`）；配方应力 32 / 40 / 48 / 64 SU。独立 BE 原因：现有 `GasMachineBlockEntity` 固定 4 物品入槽，而 LCO / LFP / 三元 / 固态配方有 5 种物品。
- **进料即耗**：凑齐一条配方后同 tick 原子扣掉全部物品与电解液（1,000 mB），按 ticks 逐刻推进，每刻扣 `ceil(fe / ticks)` 并占用配方应力（32 / 40 / 48 / 64 SU）。输出放不下则「输出满」冻结在满进度，抽走即交付。
- **状态**：空转 / 运行中 / 未成型 / 缺料 / 缺液 / 转速不足 / 缺电 / 输出满 / 配方缺失；暂停态一律冻结进度、不扣 FE、不退料。未成型不加工、不吃电与应力。
- **GUI / 护目镜**：中控台专用面板（6 入槽 / 1 出槽 / 蓄电条 / 进度条 / 1 个 8,000 mB 电解液罐条 / 转速 RPM / 每刻 FE / 状态灯）；护目镜显示蓄电、液罐、进度、转速与状态；潜行空手右键报结构 + 状态。
- **配方**（全部 `unit_operations:machine_recipe`，`machine = battery_cell_line`，热一律常温；6 条需通用电解液 1,000 mB，`cell_solid_state` 免注液）：

| 配方 id | 档位 | 输入（≤6 物品槽 + 电解液） | 产出 | 刻 | 总 FE（含化成） | 应力 | 解锁节点 |
|---|---|---|---|---|---|---|---|
| `cell_sodium_ion` | T2 钠离子电芯 | 钠电正极材料×2 + 硬碳负极材料×2 + 铝箔×2 + 玄武岩纤维×1 + 电解液 1000 mB | 钠离子电芯×2 | 240 | 16,000 | 32 SU | sodium_ion_storage (P2 r4) |
| `cell_lco_18650` | T3 钴酸锂电芯 | 钴酸锂×2 + 石墨粉×2 + 铝箔×1 + 铜板（Create）×1 + 玄武岩纤维×1 + 电解液 1000 mB | 钴酸锂电芯×2 | 260 | 20,000 | 40 SU | lco_storage (P3 r5) |
| `cell_lfp_blade` | T4 刀片电芯 | 磷酸铁锂正极材料×2 + 石墨粉×2 + 铝箔×1 + 铜板（Create）×1 + 玄武岩纤维×1 + 电解液 1000 mB | 刀片电芯×2 | 300 | 24,000 | 48 SU | lfp_blade_storage (P3 r4) |
| `cell_ncm_4680` | T5 大圆柱电芯 | 高镍三元正极材料×2 + 硅碳负极材料×2 + 铝箔×1 + 铜板（Create）×1 + 玄武岩纤维×1 + 电解液 1000 mB | 大圆柱电芯×2 | 300 | 32,000 | 48 SU | ncm_4680_storage (P3 r5) |
| `cell_solid_state` | T6 固态电芯 | 高镍三元正极材料×2 + 硅碳负极材料×2 + 磷酸钛铝锂固态电解质×2 + 铝箔×1 + 铜板（Create）×1（免注液） | 固态电芯×2 | 300 | 32,000 | 48 SU | solid_state_storage (P4 r6) |
| `cell_li_s` | T7 锂硫电芯 | 硫碳复合正极×2 + 锂箔×2 + 铝箔×1 + 碳-碳复合材料×1 + 电解液 1000 mB | 锂硫电芯×2 | 320 | 40,000 | 64 SU | li_s_storage (P4 r6) |
| `cell_supercap` | T8 超级电容电芯 | 活性炭×2 + 铝箔×2 + 玄武岩纤维×1 + 电解液 1000 mB | 超级电容电芯×2 | 200 | 16,000 | 32 SU | supercapacitor_storage (P4 r6) |

- **新物品**：`lco_cathode`（钴酸锂）、`sulfur_carbon_cathode`（硫碳复合正极）、`lithium_foil`（锂箔）由电池侧新增（贴图实装时以真实为准）。
- **下游**：各电芯 → 4 电芯 + 铝锭×2 + 铜板（Create）×1 + control_pcb → 对应 T2–T8 电池方块（机械合成；T8 超容为 4 电芯 + 特种钢锭×2 + 铜板×2）。

## 八、研究树位置

- 节点 `sodium_ion_storage`（钠离子电池 · chem 分支 · **P2 r4** · 10 卡 / 12,000 FE / 90 s · 样件 sodium_ion_battery · 门禁 6 条）。
- 前置：`lead_acid_storage`、`sintering_furnace`、`steam_reformer`、`organic_chemicals`。
- 解锁：**电芯装配线中控台 + 4 件 `v5s_bcl_*` 专属件 + `cell_sodium_ion`**（另含 chem_sodium_carbonate / sinter_sodium_cathode / sinter_hard_carbon / chem_dmc / chem_sodium_electrolyte / craft_sodium_ion_battery）。
- 其余 6 条电芯配方分别归下游电池档位节点：`lco_storage`（P3 r5，前置 lfp_blade_storage / organic_chemicals）→ `cell_lco_18650`；`lfp_blade_storage`（P3 r4）→ `cell_lfp_blade`；`ncm_4680_storage`（P3 r5）→ `cell_ncm_4680`；`solid_state_storage`（P4 r6）→ `cell_solid_state`；`li_s_storage`（P4 r6，前置 solid_state_storage / organic_chemicals）→ `cell_li_s`；`supercapacitor_storage`（P4 r6）→ `cell_supercap`。均以 `sodium_ion_storage` 为直接或传递前置。
- `MACHINE_STAGE['battery_cell_line'] = 'P2'`；蓝图「电芯装配线蓝图.nbt」；手册第 24 页《储能电池》含本机一栏；JEI 机器配方页复用现有 `machine_recipe` 类目 + 新催化剂。
- 研究树总量：61 节点（60 可研）/ 372 门禁 / 174 前置边；9 个电池节点合计 106 卡 / 146,000 FE / 1,005 s；`ResearchUiLayout.NODE_COUNT = 60`（数据对齐 `预览/储能电池-20261229` §7）。

## 九、为什么这么设计

1. **一条看得见的流水线**：自西向东 5 段（烘道 → 辊压 → 卷绕 → 注液 → 化成）与 7 条配方工序一一对应，玩家投料后顺着正面一排就能读出工艺流；7 格长 × 3 格高贴地卧式，正面 3 个入口（ITEM_IN / K / ITEM_OUT）+ 背面 2 个动力口 + 1 个液口（FE / FLUID_IN / STRESS）分区清晰。
2. **独立 BE 是为「5 种物品 + 通用电解液」**：现有 `GasMachineBlockEntity` 4 入槽不够用；6 入槽 + 1 个 8,000 mB 通用电解液罐（不区分钠 / 锂）+ 1 出槽一次覆盖 7 条配方，固态电芯配方免注液。
3. **纯受电 + 应力双输入**：FE 只进不出（`machine_fe_port`，`maxExtract=0`）与火力发电机组等电源互不依赖；应力口在 (6,0,0) 朝东，提供 32 / 40 / 48 / 64 SU 的辊压 / 卷绕动力，转速不足即暂停冻结。
4. **暖瓷 / 钢灰机体同族**：外露面由 v5k 暖瓷 / 钢灰通用件按功能分区（`dz:porcelain` / `dz:steel` / `kj:porcelain` / `dg:porcelain` / `jl:porcelain` / `yb` / `rg` / `zf` / `bp` / `mp` / `dy` / `hl` / `lq`），4 件专属件只在工艺段上做识别（铜 + 蓝青），与火力发电 / 压滤 / 化学池等新一系机器同一套视觉语言。
5. **不绑死电池本体**：电池方块（T0–T8 九档）全部单块、随放随用（放下即暴露 FE 能力），本机只负责 T2–T8 七种电芯生产，T0 / T1 不经本机。

## 十、实装落点与验证清单（§12 精简 · 本机相关部分）

> 当前状态：**尚未实装**。拍板后再按下列清单落地。

**待实装文件（建议）**

- `multiblock/BatteryCellLineSpec.java`（`MachineSpec` 登记进 `MachineSpecs.ALL`）
- `block/BatteryCellLineConsoleBlock.java`（`machine_console_battery_cell_line`）
- `blockentity/BatteryCellLineBlockEntity.java`（`MultiblockController` + `ContainerData` + `IHaveGoggleInformation`；6 物品入槽 + 1 个 8,000 mB 通用电解液罐 + 1 出槽；读现有 `MachineRecipe`；`MachineEnergyStorage` 纯受电 `maxExtract=0`）
- `menu/BatteryCellLineMenu.java` + `client/BatteryCellLineScreen.java`
- 注册：`ModV5Blocks` 追加 4 个 `v5s_bcl_*`；`ModBlockCapabilities` FLUID_IN 分支；`ModCreativeTabs`；`ClientSetup`（Screen）

**资源与数据**

- 4 件专属件方块状态 / 模型 / 贴图（`parts.py` 盒表与 `V5Shapes` 4 条一致；贴图手绘，每面 ≤7 色）
- 7 条 `machine_recipe`（machine = `battery_cell_line`）：`cell_sodium_ion` / `cell_lco_18650` / `cell_lfp_blade` / `cell_ncm_4680` / `cell_solid_state` / `cell_li_s` / `cell_supercap` —— 6 条需通用电解液 1,000 mB，`cell_solid_state` 免注液
- 新物品 `lco_cathode` / `sulfur_carbon_cathode` / `lithium_foil` 由电池侧新增（`ModBatteryMaterials`；贴图实装时以真实为准）
- lang zh/en、掉落表、JEI 机器配方页（复用 `machine_recipe` 类目 + 新催化剂）、手册第 24 页《储能电池》含本机一栏
- 蓝图「电芯装配线蓝图.nbt」（`gen_blueprint_gas.py` 蓝图安装表 +1）

**研究门禁收口（`工具/research_tree_data.py`）**

- `NODE_DEFS` 追加 9 个电池档位节点（T0–T8；含 `lco_storage` P3 r5 · 12 卡 / 16,000 FE / 120 s · 前置 lfp_blade_storage / organic_chemicals · 门禁 3；`li_s_storage` P4 r6 · 16 卡 / 24,000 FE / 150 s · 前置 solid_state_storage / organic_chemicals · 门禁 4）
- `MACHINE_STAGE['battery_cell_line'] = 'P2'`；`unlock.machine = battery_cell_line`、`unlock.console = craft_machine_console_battery_cell_line`
- `BATTERY_RECIPE_TO_NODE`：`cell_sodium_ion` → `sodium_ion_storage`；`cell_lco_18650` → `lco_storage`；`cell_lfp_blade` → `lfp_blade_storage`；`cell_ncm_4680` → `ncm_4680_storage`；`cell_solid_state` → `solid_state_storage`；`cell_li_s` → `li_s_storage`；`cell_supercap` → `supercapacitor_storage`
- `ResearchUiLayout.NODE_COUNT` → 60（树 61 节点 / 60 可研 / 372 门禁 / 174 前置边）；重跑 `gen_research_tree.py` / `reachability.py`（拓扑校验、0 阻塞）

**验证清单（实装后跑）**

- 静态校验：`check_model_solid` / `check_model_faces` / `check_blockstates` / `check_lang_keys` / `check_blueprint_installer`；`check_energy_sink.py --selftest`（含 h–k 注入）与全绿（`machine_fe_port` 纯受电 `maxExtract=0` 属受控豁免）
- 研究：`audit.py` / `reachability.py`（61 节点 / 60 可研、0 阻塞）
- 构造冒烟：BatteryCellLineSpec + ConsoleBlock + BE + Menu / Screen；4 个 `v5s_bcl_*` 注册
- 实机手测：7×3×4 成型检测（缺格 / 多格 / 错向）；6 端口朝向与端口反查；6 入槽 + 1 个 8,000 mB 电解液罐 + 1 出槽 GUI；7 条配方投料 / 缺料 / 缺液 / 缺电 / 转速不足 / 输出满 / 停机冻结（`cell_solid_state` 免注液）；FE 只进不出；应力 32 / 40 / 48 / 64 SU；无 GAS、无 FLUID_OUT；蓝图放置；JEI 机器配方页；手册第 24 页
- 依赖核对：与火力发电机组互不依赖（纯受电）；电池方块充放不依赖本机；T2–T8 电池合成需要电芯（来自本机）；T0 / T1 不经本机
"""


def build_plan(machine, summary, SP, report):
    st = report["stats"]
    pid_cnt = st["pid_cnt"]
    P = []
    tc = token_counts(machine.get("layout", ""))
    n_used_kit = sum(1 for p in kit.PARTS if pid_cnt.get(p["pid"], 0) > 0)
    P.append("# 新一系 · 电芯装配线 battery_cell_line · 层图与设计说明（%s）\n" % DATE)
    P.append("> 1 台（电芯装配线 / Battery Cell Assembly Line · 电池阶梯 T2–T8 电芯生产机器 · 7 条配方）· 沿用新一系 v5 通用件（19 件 / 35 个方块 id，本机用到 %d 件）+ 4 件专属特殊件 `v5s_bcl_*` · **只设计 + 预览（设计预览 · 尚未实装）**\n" % n_used_kit)
    P.append("> 预览：`预览/新一系-电芯装配线-%s/index.html` · 生成器：`预览/新一系-电芯装配线-%s/gen_index.py`（幂等；重跑会重渲染视角 + 重写 index.html / _plan.md / _work/battery_cell_line/design.md）\n"
             % (DATE.replace("-", ""), DATE.replace("-", "")))
    P.append("> 数据权威来源：`预览/储能电池-20261229/index.html`（§5 / §5.1 / §7 / §10 / §12）与 `预览/储能电池-20261229/设计.md` §4 / §7。\n")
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
    P.append("- 中文名：%s · 英文：%s · 族：新一系 v5 暖瓷/钢灰通用件 + 4 件专属件 · 阶段：P2（`MACHINE_STAGE['battery_cell_line'] = 'P2'`）\n"
             % (machine.get("zh"), machine.get("en")))
    P.append("- 尺寸：%d×%d×%d（宽×高×深；x0..6 / y0..2 / z0..3，正面朝南 z=3）· 非空气 %d 格（0 空气）· 模型盒子 %d · 接触边 %d · 几何分量 %d（悬空 %d）\n"
             % (SIZE[0], SIZE[1], SIZE[2], st["n_solid"], st["n_boxes"], st["n_edges"], st["n_geo_components"], st.get("n_geo_floating", 0)))
    P.append("- 状态：**设计预览 · 尚未实装**（按用户要求先出 HTML 预览，机器未写入 src / 未构建 / 未部署 / 未 commit）\n")
    P.append("- 端口（6，无 GAS / 无 FLUID_OUT；两两不相邻，最小曼哈顿距离 2）：\n")
    for role in ROLE_ORDER:
        pm = PORT_META[role]
        P.append("  - `%s` (%d,%d,%d) 朝%s（%s）· `%s` —— %s\n"
                 % (role, PORT_POS[role][0], PORT_POS[role][1], PORT_POS[role][2],
                    {"N": "北", "E": "东", "S": "南", "W": "西"}[pm["face"]], pm["face"], pm["block"], pm["zh"]))
    P.append("- 专属特殊件（4 件，全部 `facing=\"4\"` / 规范朝向 `:N` 正面朝南）：\n")
    for x in SP:
        P.append("  - `%s` %s（token `%s`，%d 盒，方块 `%s`，布局用量 %d 格）：%s\n"
                 % (x["pid"], x.get("zh", ""), x["token"], len(x["boxes"]), SPECIAL_BLOCK[x["pid"]],
                    pid_cnt.get(x["pid"], 0), x.get("desc", "")))
    sp_zh = {p["token"]: p.get("zh", p["token"]) for p in SP}

    def _disp(tok):
        base = tok.split(":")[0]
        if base in kit.TOK2PID:
            return tok_zh(pretty_tok(tok))
        return sp_zh.get(base, base)

    P.append("- 用件（按「基础件 + 饰面」计格）：%s，另中控台 ×1、端口 ×5 = 84 格\n" % "、".join(
        "%s×%d" % (_disp(t), n) for t, n in sorted(tc.items(), key=lambda kv: (-kv[1], kv[0]))
        if t.split(":")[0] in kit.TOK2PID or t.split(":")[0] in sp_zh))
    P.append("- 配方（7 条 `machine_recipe`，machine = `battery_cell_line`）：`cell_sodium_ion` / `cell_lco_18650` / `cell_lfp_blade` / `cell_ncm_4680` / `cell_solid_state` / `cell_li_s` / `cell_supercap`（6 条需通用电解液 1,000 mB，`cell_solid_state` 免注液）；BE：6 物品入槽 + 1 个 8,000 mB 通用电解液罐 + 1 出槽；FE 32,000 / 1,024 FE/t；应力 32 / 40 / 48 / 64 SU；蓝图「电芯装配线蓝图.nbt」；手册第 24 页。\n")
    P.append("\n### 层图\n\n```\n%s\n```\n" % machine.get("layout", ""))
    P.append("\n### 层图说明\n\n")
    for y in (0, 1, 2):
        title, desc = LAYER_INFO[y]
        d = re.sub(r"<[^>]+>", "", desc).replace("&", "&")
        P.append("- **%s**：%s\n" % (title, d))
    P.append("\n### 端口表\n\n")
    P.append("| 角色 | 坐标 (x,y,z) | facing | 方块 | 作用 / 说明 |\n|---|---|---|---|---|")
    for role in ROLE_ORDER:
        pm = PORT_META[role]
        P.append("| `%s` | `(%d,%d,%d)` | %s %s | `%s` | %s |"
                 % (role, PORT_POS[role][0], PORT_POS[role][1], PORT_POS[role][2],
                    pm["face"], pm["face_zh"], pm["block"], pm["desc"].replace("|", "\\|")))
    P.append("\n无 GAS、无 FLUID_OUT；6 个接口两两不相邻（最小曼哈顿距离 2：FLUID_IN (4,0,0) 与 STRESS (6,0,0)）。\n")
    P.append("\n### 电芯配方表（7 条）\n\n")
    P.append("| 档位 | 配方 id | 输入（≤6 物品槽 + 电解液） | 产出 | 刻 | 总 FE（含化成） | 均摊 FE/t | 应力 | 热 | 解锁节点 |\n|---|---|---|---|---|---|---|---|---|---|")
    for r in RECIPES:
        ins = " + ".join(r["items"]) + ((" + " + r["fluid"]) if r["fluid"] else "（免注液）")
        per = -(-r["fe"] // r["ticks"])
        P.append("| %s %s | `%s` | %s | %s | %d | %s | ≈ %d | %d SU | %s | `%s` (%s) |"
                 % (r["tier"], r["cell"], r["rid"], ins, r["out"], r["ticks"], "{:,}".format(r["fe"]), per, r["su"], r["heat"], r["node"], r["node_meta"]))
    P.append("\n全部 7 条为 `unit_operations:machine_recipe`，`machine = battery_cell_line`；输入 4–5 种物品 + 0–1 种电解液（通用电解液 1,000 mB，不区分钠 / 锂；`cell_solid_state` 免注液）；产出电芯 ×2；热一律常温。新物品 `lco_cathode` / `sulfur_carbon_cathode` / `lithium_foil` 由电池侧新增（贴图实装时以真实为准）。\n")
    P.append("\n### 研究节点与门禁\n\n")
    P.append("- `sodium_ion_storage`（钠离子电池 · chem · **P2 r4** · 10 卡 / 12,000 FE / 90 s · 门禁 6 条 · 样件 sodium_ion_battery）\n")
    P.append("- 前置：`lead_acid_storage`（P1 r2）、`sintering_furnace`（P2 r3）、`steam_reformer`（P1 r2）、`organic_chemicals`（P1 r1）\n")
    P.append("- 解锁：**电芯装配线中控台 + 4 件 `v5s_bcl_*` 专属件 + `cell_sodium_ion`**（+ chem_sodium_carbonate / sinter_sodium_cathode / sinter_hard_carbon / chem_dmc / chem_sodium_electrolyte / craft_sodium_ion_battery）\n")
    P.append("- 其余 6 条电芯配方：`lco_storage`（P3 r5，12 卡 / 16,000 FE / 120 s · 门禁 3 · 前置 lfp_blade_storage / organic_chemicals）→ `cell_lco_18650`；`lfp_blade_storage`（P3 r4，门禁 11）→ `cell_lfp_blade`；`ncm_4680_storage`（P3 r5，门禁 5）→ `cell_ncm_4680`；`solid_state_storage`（P4 r6，门禁 2）→ `cell_solid_state`；`li_s_storage`（P4 r6，16 卡 / 24,000 FE / 150 s · 门禁 4 · 前置 solid_state_storage / organic_chemicals）→ `cell_li_s`；`supercapacitor_storage`（P4 r6，门禁 2）→ `cell_supercap`\n")
    P.append("- `MACHINE_STAGE['battery_cell_line'] = 'P2'`；`unlock.machine = battery_cell_line`、`unlock.console = craft_machine_console_battery_cell_line`。研究树总量：61 节点（60 可研）/ 372 门禁 / 174 前置边；9 个电池节点合计 106 卡 / 146,000 FE / 1,005 s；`ResearchUiLayout.NODE_COUNT = 60`（对齐 `预览/储能电池-20261229` §7）；T0 铅酸蓄电池 / T1 镍氢电池不经本机。\n")
    P.append("\n### 设计说明（design.md）\n\n%s\n" % DESIGN_MD)
    P.append("\n### 与预览 §4.3 / §5 的核对记录\n\n")
    P.append("- 端口 6 项、坐标、朝向与预览 §5「规格 · 端口」及 machine.json / summary.json `stats.roles` 完全一致。\n")
    P.append("- 7 条配方 id、输入、产出、刻、FE、应力（32 / 40 / 48 / 64 SU）、热与 2026-12-29 用户新口径逐条一致（已逐条核对；新物品 `lco_cathode` / `sulfur_carbon_cathode` / `lithium_foil` 由电池侧新增）。\n")
    P.append("- 槽位口径：按用户 2026-12-29 最终口径取 **6 物品入槽 + 1 个 8,000 mB 通用电解液罐（不区分钠 / 锂）+ 1 出槽**、FE 32,000 / 1,024 FE/t、应力 32 / 40 / 48 / 64 SU（旧稿「2 液罐各 4000 mB 区分钠 / 锂」已废弃）。\n")
    P.append("- 研究解锁口径：按 `预览/储能电池-20261229/设计.md` §7：`sodium_ion_storage` 解锁本机（中控台 + 4 专属件）与 `cell_sodium_ion`；其余 6 条电芯配方分别归 lco_storage / lfp_blade_storage / ncm_4680_storage / solid_state_storage / li_s_storage / supercapacitor_storage（T3–T8，均以 sodium_ion_storage 为直接或传递前置）。\n")
    open(os.path.join(OUT_ROOT_PLAN, "_plan.md"), "w", encoding="utf-8", newline="\n").write("\n".join(P))


OUT_ROOT_PLAN = HERE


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
            # 尝试恢复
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
    # SVG XML 可解析
    import xml.etree.ElementTree as ET
    svgs = re.findall(r"<svg\b.*?</svg>", text, flags=re.S)
    for i, s in enumerate(svgs):
        try:
            ET.fromstring(s)
        except Exception as e:  # noqa: BLE001
            errs.append("SVG #%d XML 解析失败：%s" % (i + 1, e))
    # 外链检查（xmlns 的 http://www.w3.org/2000/svg 不算外链）
    ext = [m.group(0) for m in re.finditer(r"(?:src|href)\s*=\s*['\"](?:https?:)?//[^'\"]+['\"]", text)]
    if ext:
        errs.append("发现外链：%s" % ext[:3])
    if re.search(r"<link\b", text):
        errs.append("发现 <link> 外链标签")
    if re.search(r"<script\b[^>]*\bsrc\s*=", text):
        errs.append("发现外链 <script src>")
    return errs, len(svgs)


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    machine = json.load(open(os.path.join(WORK, "machine.json"), encoding="utf-8"))
    if machine.get("id") != MID:
        raise SystemExit("machine.json id != %s" % MID)
    if tuple(machine.get("size") or ()) and tuple(machine["size"]) != SIZE:
        raise SystemExit("machine.json size != %r" % (SIZE,))
    SP = RD.load_special(MID)
    serrs = RD.validate_special(SP)
    errs, cells, report = RD.validate(machine, SP)
    errs = serrs + errs
    if errs:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(errs))
    st = report["stats"]
    # 与预览权威规格核对（端口坐标 / 朝向 / 专属件 / 数量）
    for role in ROLE_ORDER:
        got = [tuple(p) for p in st["roles"].get(role, [])]
        if got != [PORT_POS[role]]:
            raise SystemExit("端口 %s 坐标 %r != 规格 %r" % (role, got, [PORT_POS[role]]))
        lay = [tuple(c) for (c, v) in cells.items() if (v.get("role") == role)]
        if lay != [PORT_POS[role]]:
            raise SystemExit("layout 端口 %s 坐标 %r != 规格" % (role, lay))
        f = cells[PORT_POS[role]].get("facing_str", "").upper()[:1]
        if f != PORT_META[role]["face"]:
            raise SystemExit("端口 %s 朝向 %s != 规格 %s" % (role, f, PORT_META[role]["face"]))
    if tuple(st["size"]) != SIZE:
        raise SystemExit("尺寸 %r != %r" % (st["size"], SIZE))
    if st["n_solid"] != 84 or st["total"] != 84:
        raise SystemExit("非空气 %r / 总 %r != 84" % (st["n_solid"], st["total"]))
    if sorted(p["pid"] for p in SP) != sorted(SPECIAL_BLOCK):
        raise SystemExit("专属件集合不符：%r" % [p["pid"] for p in SP])
    if len(RECIPES) != 7:
        raise SystemExit("配方数 != 7")

    # 渲染
    views = render_views(cells, SP)
    specials = render_special(SP)

    # design.md
    open(os.path.join(WORK, "design.md"), "w", encoding="utf-8", newline="\n").write(DESIGN_MD)

    # HTML
    html_text = build_html(machine, SP, views, specials, report)
    herrs, nsvg = validate_html(html_text)
    if herrs:
        raise SystemExit("HTML 校验失败：\n  - " + "\n  - ".join(herrs))
    out_html = os.path.join(HERE, "index.html")
    open(out_html, "w", encoding="utf-8", newline="\n").write(html_text)

    # _plan.md
    build_plan(machine, report, SP, report)

    nimgs = html_text.count("<img ")
    nb64 = html_text.count("data:image/")
    print("OK -> %s  (%d bytes, %d imgs / %d data-URI, %d svg, 校验 0 错)" % (out_html, len(html_text.encode("utf-8")), nimgs, nb64, nsvg))
    print("OK -> %s  (%d bytes)" % (os.path.join(HERE, "_plan.md"), os.path.getsize(os.path.join(HERE, "_plan.md"))))
    print("OK -> %s" % os.path.join(WORK, "design.md"))
    print("统计: %d×%d×%d 非空气 %d 盒 %d 边 %d 几何分量 %d 悬空 %d" % (
        st["size"][0], st["size"][1], st["size"][2], st["n_solid"], st["n_boxes"], st["n_edges"],
        st["n_geo_components"], st.get("n_geo_floating", 0)))


if __name__ == "__main__":
    main()
