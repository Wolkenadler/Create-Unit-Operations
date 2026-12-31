#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_minicomputer_assets.py —— 1980 年代小型机（minicomputer）资产 / 配方 / 语言键生成器
（2026-12-28 重置版）

定位：前期基础线路（电解 / 电弧冶金 / 化学工程）的终点研究主机 —— 固定主机规格
CPU 8 / 存储 4 / 电源 4 / 冷却 8 / 磁带 2（结构格数与列数 1:1），无芯片依赖。

输入（只读）：
  · 工具/v4_textures_v5.py 的色板与 v5 拉丝原语（与第四代通用件同一套画风）。
输出（全部落到 src/main/resources 下，幂等）：
  · assets/unit_operations/textures/block/minicomputer_<id>_{front,side,top,back}.png × 7 方块
    （16×16 手绘：米白拉丝机身 + 深色面板 + 钢 / 铜 / 黄铜 / 琥珀色功能面；
     每面 3–7 色、亮部逐通道 ≤238、无孤立像素 —— 脚本内自检）
  · assets/unit_operations/blockstates/<block>.json × 7（facing 四向：y 0/90/180/270）
  · assets/unit_operations/models/block/<block>.json × 7（cube：north=front / south=back /
    east=west=side / up=top / down=back）
  · assets/unit_operations/models/item/<block>.json × 7（parent=block）
  · data/unit_operations/loot_table/blocks/<block>.json × 7（掉落自身）
  · data/unit_operations/recipe/craft_minicomputer_*.json × 7（create:mechanical_crafting）
  · assets/unit_operations/lang/{zh_cn,en_us}.json 的 45 条小型机键（已有则就地更新，缺则追加）

跑法：python 工具/gen_minicomputer_assets.py
只写上面这些资源；不改 Java。
"""
import json
import os
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
NS = "unit_operations"

import v4_textures_v5 as V  # noqa: E402  （色板 / brushed_tok 原语，与第四代同一套）

# (block id, 贴图前缀)
BLOCKS = [
    ("minicomputer_terminal", "terminal"),
    ("minicomputer_processor", "processor"),
    ("minicomputer_memory", "memory"),
    ("minicomputer_tape_drive", "tape_drive"),
    ("minicomputer_psu", "psu"),
    ("minicomputer_fan", "fan"),
    ("minicomputer_card_reader", "card_reader"),
]

# ─────────────────────────────────────────────────────────────────────────────
# 1. 贴图（16×16 · 每方块一套 7 色板 · 每面 3–7 色 / 无孤立像素 / ≤238）
# ─────────────────────────────────────────────────────────────────────────────
CREAM = {"d": "#9f947b", "m": "#d3c8aa", "l": "#e7dcbd", "h": "#eee7c9"}  # 米白拉丝机身
DARK = "#2b3138"     # 深色面板 / 屏 / 槽
STEEL = "#a3a89b"    # 钢件
AMBER = "#d9a441"    # 琥珀指示灯 / CRT 字符
COPPER = "#cf8353"   # 铜件
BRASS = "#d6a75c"    # 黄铜卷盘

PALS = {
    "terminal": dict(CREAM, e=DARK, s=STEEL, a=AMBER),
    "processor": dict(CREAM, e=DARK, o=COPPER, a=AMBER),
    "memory": dict(CREAM, e=DARK, s=STEEL, a=AMBER),
    "tape_drive": dict(CREAM, e=DARK, s=STEEL, b=BRASS),
    "psu": dict(CREAM, e=DARK, s=STEEL, a=AMBER),
    "fan": dict(CREAM, e=DARK, s=STEEL, o=COPPER),
    "card_reader": dict(CREAM, e=DARK, s=STEEL, a=AMBER),
}


def base():
    """米白拉丝底板 + 1px 深边 + 上/左高光、下/右暗线的内框（内容区 x2..13, y2..13）。"""
    g = [list(r) for r in V.brushed_tok(bright2="m", hi="h", bright="l", seam="m")]
    for i in range(16):
        g[0][i] = "d"
        g[15][i] = "d"
        g[i][0] = "d"
        g[i][15] = "d"
    for x in range(1, 15):
        g[1][x] = "h"
        g[14][x] = "m"
    for y in range(1, 15):
        g[y][1] = "h"
        g[y][14] = "m"
    g[1][1] = "h"
    g[1][14] = "h"
    g[14][1] = "m"
    g[14][14] = "m"
    return g


def rect(g, x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch


def slits(g, rows, ch="e"):
    """横向散热槽：整宽 x=2..13（覆盖整行，避免拉丝斜高光留孤点）。"""
    for y in rows:
        rect(g, 2, y, 13, y, ch)


def steel_panel(g, slits_rows=(4, 6, 8), conn=(5, 11, 10, 12), conn_ch="e"):
    """背面：整面钢面板 + 散热槽 + 底部接线盒。"""
    rect(g, 2, 2, 13, 13, "s")
    for y in slits_rows:
        rect(g, 3, y, 12, y, "e")
    rect(g, conn[0], conn[1], conn[2], conn[3], conn_ch)


# ── terminal（终端控制器：CRT 终端）────────────────────────────────────────
def terminal_front():
    g = base()
    rect(g, 2, 2, 13, 10, "s")                  # 屏框
    rect(g, 3, 3, 12, 9, "e")                   # 暗屏
    rect(g, 4, 4, 8, 5, "a")                    # 琥珀字符条
    rect(g, 4, 6, 5, 7, "a")
    rect(g, 8, 6, 11, 7, "a")
    rect(g, 4, 8, 9, 8, "a")
    rect(g, 2, 11, 13, 11, "s")                 # 控制条
    rect(g, 4, 12, 5, 13, "e")                  # 旋钮 ×2 + 琥珀键
    rect(g, 7, 12, 8, 13, "e")
    rect(g, 10, 12, 11, 13, "a")
    return g


def terminal_side():
    g = base()
    rect(g, 6, 4, 9, 11, "s")                   # 侧提手 / 锁扣
    return g


def terminal_top():
    g = base()
    slits(g, (4, 7, 10))
    return g


def terminal_back():
    g = base()
    steel_panel(g, conn=(5, 10, 10, 12))
    rect(g, 6, 11, 9, 11, "s")
    return g


# ── processor（处理器板：板卡笼）────────────────────────────────────────────
def processor_front():
    g = base()
    rect(g, 2, 2, 13, 11, "e")                  # 暗色板卡笼
    for cx in (3, 6, 9, 12):
        rect(g, cx, 3, cx + 1, 6, "l")          # 板卡
        rect(g, cx, 7, cx + 1, 7, "o")          # 铜触点排
    rect(g, 3, 4, 4, 4, "a")                    # 卡上指示灯
    rect(g, 9, 4, 10, 4, "a")
    rect(g, 3, 10, 12, 11, "o")                 # 铜母排
    rect(g, 11, 12, 12, 13, "a")                # 面板琥珀灯
    return g


def processor_side():
    g = base()
    rect(g, 5, 4, 6, 11, "e")                   # 板卡侧槽 ×2
    rect(g, 9, 4, 10, 11, "e")
    return g


def processor_top():
    g = base()
    slits(g, (4, 7, 10))
    return g


def processor_back():
    g = base()
    rect(g, 2, 2, 13, 13, "e")                  # 背板
    for y in (4, 6, 8):
        rect(g, 4, y, 11, y, "o")               # 三排铜总线
    rect(g, 5, 11, 10, 12, "o")                 # 铜接插件
    return g


# ── memory（内存柜：芯片阵列）────────────────────────────────────────────────
def memory_front():
    g = base()
    rect(g, 2, 2, 13, 11, "e")
    for cy in (3, 6, 9):
        for cx in (3, 6, 9, 12):
            rect(g, cx, cy, cx + 1, cy + 1, "s")  # 2×2 存储颗粒
    rect(g, 3, 12, 4, 13, "a")
    return g


def memory_side():
    g = base()
    slits(g, (5, 8, 11))
    return g


def memory_top():
    g = base()
    slits(g, (4, 7, 10))
    return g


def memory_back():
    g = base()
    steel_panel(g, conn=(4, 11, 11, 12))
    return g


# ── tape_drive（磁带机：双卷盘 + 磁头）──────────────────────────────────────
def _reel(g, x, y):
    """5×5 卷盘：钢外环 + 3×3 黄铜轮毂（坐在暗窗内）。"""
    rect(g, x + 1, y, x + 3, y, "s")
    rect(g, x, y + 1, x + 4, y + 4, "s")
    rect(g, x + 1, y + 1, x + 3, y + 3, "b")
    rect(g, x + 1, y + 4, x + 3, y + 4, "s")


def tape_drive_front():
    g = base()
    rect(g, 2, 2, 13, 9, "e")                   # 卷盘窗
    _reel(g, 2, 3)
    _reel(g, 9, 3)
    rect(g, 4, 8, 11, 8, "s")                   # 走带路径
    rect(g, 5, 9, 10, 9, "b")                   # 磁头
    rect(g, 2, 10, 13, 10, "s")                 # 面板条
    rect(g, 3, 12, 4, 13, "b")                  # 黄铜键 / 暗槽 / 钢键
    rect(g, 7, 12, 8, 13, "e")
    rect(g, 11, 12, 12, 13, "s")
    return g


def tape_drive_side():
    g = base()
    rect(g, 2, 5, 13, 5, "b")                   # 黄铜饰条
    slits(g, (8, 10))
    return g


def tape_drive_top():
    g = base()
    slits(g, (4, 7, 10))
    return g


def tape_drive_back():
    g = base()
    steel_panel(g, conn=(5, 11, 10, 12), conn_ch="b")
    return g


# ── psu（电源：百叶格栅 + 插座 / 指示灯）────────────────────────────────────
def psu_front():
    g = base()
    rect(g, 2, 2, 13, 8, "e")                   # 暗色进气腔
    for y in (3, 5, 7):
        rect(g, 3, y, 12, y, "s")               # 百叶
    rect(g, 2, 9, 13, 9, "s")
    rect(g, 2, 10, 13, 13, "l")
    rect(g, 2, 13, 13, 13, "m")
    rect(g, 4, 11, 5, 12, "e")                  # 插座 ×2 + 琥珀灯
    rect(g, 7, 11, 8, 12, "e")
    rect(g, 11, 11, 12, 12, "a")
    return g


def psu_side():
    g = base()
    slits(g, (4, 6, 8, 10))
    return g


def psu_top():
    g = base()
    slits(g, (4, 7, 10))
    return g


def psu_back():
    g = base()
    steel_panel(g, conn=(5, 10, 10, 12))
    rect(g, 6, 11, 9, 11, "s")
    return g


# ── fan（冷却风扇：方框 + 十字风叶 + 铜轮毂）─────────────────────────────────
def fan_front():
    g = base()
    rect(g, 2, 2, 13, 13, "s")                  # 方形风框
    rect(g, 4, 4, 11, 11, "e")                  # 暗色风道
    rect(g, 7, 4, 8, 11, "s")                   # 竖叶
    rect(g, 4, 7, 11, 8, "s")                   # 横叶
    rect(g, 7, 7, 8, 8, "o")                    # 铜轮毂
    return g


def fan_side():
    g = base()
    slits(g, (4, 7, 10))
    return g


def fan_top():
    g = base()
    slits(g, (4, 7, 10))
    return g


def fan_back():
    g = base()
    rect(g, 2, 2, 13, 13, "s")
    rect(g, 4, 4, 11, 11, "e")                  # 圆形风道（8×8 切角）
    for (x, y) in ((4, 4), (5, 4), (10, 4), (11, 4), (4, 5), (11, 5),
                   (4, 10), (11, 10), (4, 11), (5, 11), (10, 11), (11, 11)):
        g[y][x] = "s"
    return g


# ── card_reader（读卡机：卡槽 + 托板 + 指示灯）──────────────────────────────
def card_reader_front():
    g = base()
    rect(g, 2, 2, 13, 3, "s")                   # 上沿面板
    rect(g, 11, 2, 12, 2, "a")
    rect(g, 2, 4, 13, 5, "e")                   # 卡槽
    rect(g, 2, 7, 13, 9, "s")                   # 托板
    rect(g, 4, 8, 11, 8, "e")                   # 槽口缝
    rect(g, 2, 10, 13, 13, "l")
    rect(g, 2, 13, 13, 13, "m")
    rect(g, 3, 11, 4, 12, "a")                  # 琥珀灯 / 暗键 / 钢键
    rect(g, 7, 11, 8, 12, "e")
    rect(g, 11, 11, 12, 12, "s")
    return g


def card_reader_side():
    g = base()
    slits(g, (5, 8, 11))
    return g


def card_reader_top():
    g = base()
    slits(g, (4, 7, 10))
    return g


def card_reader_back():
    g = base()
    steel_panel(g, conn=(5, 11, 10, 12))
    return g


FACES = {
    "terminal": (terminal_front, terminal_back, terminal_side, terminal_top),
    "processor": (processor_front, processor_back, processor_side, processor_top),
    "memory": (memory_front, memory_back, memory_side, memory_top),
    "tape_drive": (tape_drive_front, tape_drive_back, tape_drive_side, tape_drive_top),
    "psu": (psu_front, psu_back, psu_side, psu_top),
    "fan": (fan_front, fan_back, fan_side, fan_top),
    "card_reader": (card_reader_front, card_reader_back, card_reader_side, card_reader_top),
}
FACE_ORDER = ("front", "back", "side", "top")


def face_hex(name, face):
    fn = FACES[name][FACE_ORDER.index(face)]
    pal = PALS[name]
    g = fn()
    assert len(g) == 16 and all(len(r) == 16 for r in g), (name, face)
    out = []
    for row in g:
        for ch in row:
            assert ch in pal, (name, face, ch)
        out.append([pal[ch] for ch in row])
    # 自检：3–7 色 / 逐通道 ≤238 / 无孤立像素（4 邻无同色）
    cols = {(int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)) for r in out for c in r}
    assert 3 <= len(cols) <= 7, (name, face, "色数", len(cols))
    assert all(v <= 238 for c in cols for v in c), (name, face, "亮部 > 238")
    for y in range(16):
        for x in range(16):
            c = out[y][x]
            assert any(0 <= x + dx < 16 and 0 <= y + dy < 16 and out[y + dy][x + dx] == c
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))), (name, face, "孤立像素", x, y)
    return out


def png_bytes(grid):
    im = Image.new("RGBA", (16, 16))
    im.putdata([(int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255)
                for row in grid for c in row])
    import io
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


# ─────────────────────────────────────────────────────────────────────────────
# 2. 配方（7 条）：全部来自前期基础线路（电解 / 电弧冶金 / 化学工程），不含芯片
# ─────────────────────────────────────────────────────────────────────────────
MECH = "create:mechanical_crafting"
RECIPES = {
    "craft_minicomputer_terminal": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": NS + ":v4_screen"}, "C": {"item": "create:copper_sheet"},
            "P": {"item": NS + ":control_pcb"}, "H": {"item": NS + ":v4_cabinet_brick"},
            "M": {"item": "create:electron_tube"}, "X": {"item": NS + ":silicon_ingot"},
        },
        "pattern": ["SCS", "PHP", "MXM"],
        "result": {"count": 1, "id": NS + ":minicomputer_terminal"},
        "show_notification": False,
    },
    "craft_minicomputer_processor": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "E": {"item": "create:electron_tube"},
            "C": {"item": NS + ":electrolytic_copper"}, "X": {"item": NS + ":silicon_ingot"},
        },
        "pattern": ["SES", "CXC", "SES"],
        "result": {"count": 4, "id": NS + ":minicomputer_processor"},
        "show_notification": False,
    },
    "craft_minicomputer_memory": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "P": {"item": NS + ":control_pcb"},
            "R": {"item": "minecraft:redstone"}, "X": {"item": NS + ":silicon_ingot"},
            "C": {"item": NS + ":electrolytic_copper"},
        },
        "pattern": ["SPS", "RXR", "SCS"],
        "result": {"count": 4, "id": NS + ":minicomputer_memory"},
        "show_notification": False,
    },
    "craft_minicomputer_tape_drive": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "B": {"item": "create:brass_sheet"},
            "C": {"item": "create:copper_sheet"}, "X": {"item": NS + ":electrolytic_copper"},
            "N": {"item": NS + ":novolak_resin"},
        },
        "pattern": ["SBS", "CXC", "SNS"],
        "result": {"count": 4, "id": NS + ":minicomputer_tape_drive"},
        "show_notification": False,
    },
    "craft_minicomputer_psu": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"},
            "W": {"item": "createaddition:copper_wire"}, "X": {"item": NS + ":graphite_powder"},
        },
        "pattern": ["SCS", "WXW", "SCS"],
        "result": {"count": 4, "id": NS + ":minicomputer_psu"},
        "show_notification": False,
    },
    "craft_minicomputer_fan": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "P": {"item": "create:propeller"},
            "A": {"item": "create:andesite_alloy"}, "X": {"item": NS + ":electrolytic_copper"},
        },
        "pattern": ["SPS", "AXA", "SPS"],
        "result": {"count": 4, "id": NS + ":minicomputer_fan"},
        "show_notification": False,
    },
    "craft_minicomputer_card_reader": {
        "type": MECH, "accept_mirrored": False, "category": "misc",
        "key": {
            "S": {"item": "create:iron_sheet"}, "R": {"item": "minecraft:redstone"},
            "P": {"item": NS + ":control_pcb"}, "X": {"item": NS + ":silicon_ingot"},
            "N": {"item": NS + ":novolak_resin"},
        },
        "pattern": ["SRS", "PXP", "SNS"],
        "result": {"count": 4, "id": NS + ":minicomputer_card_reader"},
        "show_notification": False,
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# 3. 语言键（键 → [zh, en]）
# ─────────────────────────────────────────────────────────────────────────────
LANG = {
    "block.unit_operations.minicomputer_terminal": ["1980 年代小型机终端", "1980s Minicomputer Terminal"],
    "block.unit_operations.minicomputer_processor": ["小型机处理器板", "Minicomputer Processor Board"],
    "block.unit_operations.minicomputer_memory": ["小型机内存柜", "Minicomputer Memory Cabinet"],
    "block.unit_operations.minicomputer_tape_drive": ["小型机磁带机", "Minicomputer Tape Drive"],
    "block.unit_operations.minicomputer_psu": ["小型机电源", "Minicomputer Power Supply"],
    "block.unit_operations.minicomputer_fan": ["小型机冷却风扇", "Minicomputer Cooling Fan"],
    "block.unit_operations.minicomputer_card_reader": ["小型机读卡机", "Minicomputer Card Reader"],
    "tooltip.unit_operations.minicomputer.thermal": ["温度：%s / %s °C", "Temperature: %s / %s °C"],
    "tooltip.unit_operations.minicomputer.active": [
        "正在研究：%s %s%%", "Researching: %s %s%%"],
    "tooltip.unit_operations.minicomputer.idle": [
        "空闲（研究队列为空）", "Idle (research queue empty)"],
    "tooltip.unit_operations.minicomputer.queue": ["研究队列：%s / %s", "Queue: %s / %s"],
    "tooltip.unit_operations.minicomputer.fault.no_card": ["停机：缺卡", "Halted: no cards"],
    "tooltip.unit_operations.minicomputer.fault.no_power": ["停机：缺电", "Halted: no power"],
    "tooltip.unit_operations.minicomputer.fault.overheat": ["停机：过热", "Halted: overheat"],
    "tooltip.unit_operations.minicomputer.fault.none": ["停机", "Halted"],
    "gui.unit_operations.manual.machine.minicomputer": ["小型机终端（v6 网络）", "Minicomputer Terminal (v6 Network)"],
    "jei.unit_operations.info.minicomputer_terminal.1": ["1980 年代小型机终端（单格计算终端，T1）：与任意 6 邻接的单格柜机（计算柜 computer_cabinet_cpu / 存储柜 computer_cabinet_storage / 电源柜 computer_cabinet_psu / 散热柜 computer_cabinet_fan / 磁带柜 computer_cabinet_tape / 读卡柜 computer_card_reader，每格 1 台）自动并簇；远处各簇用数据接线柱（data_connector）+ 数据线轴（data_cable_spool）连接。档位上限：计算 8 / 存储 4 / 电源 4 / 散热 8 / 磁带 2，读卡柜 ≤4；电源柜须近 5 秒有外部 FE 入库才计 600 W/台，总供电 0 停机、供电不足按比例降速。", "1980s Minicomputer Terminal (single-block computing terminal, T1): it automatically clusters with any 6-adjacent single-block cabinets (computer_cabinet_cpu / computer_cabinet_storage / computer_cabinet_psu / computer_cabinet_fan / computer_cabinet_tape / computer_card_reader, one per cell); distant clusters link through data connectors (data_connector) + data cable spools (data_cable_spool). Tier caps: CPU 8 / storage 4 / PSU 4 / cooling 8 / tape 2, card readers <= 4; each PSU cabinet counts 600 W only while external FE has entered in the last 5 s; zero supply halts, insufficient supply scales speed down."],
    "jei.unit_operations.info.minicomputer_terminal.2": ["随包蓝图：「小型机房-最省蓝图.nbt」（3×1×3，T1 终端 + 1 计算 / 1 存储 / 1 电源 / 2 散热 / 1 读卡，全 6 邻接紧贴一簇）与「晶体管机房-拉线分散蓝图.nbt」都是 v6 网络示例；铺完后用数据线轴补齐接线柱之间的链接（每条消耗 1 个数据线轴并返还 1 个空线轴）。网络就绪并接入 FE 后空手右键打开研究终端（进度跨终端世界共享），潜行右键或 Create 扳手报状态 / 缺格。详见工法手册《计算设备新架构 v6 · 后期维护》。", "Bundled blueprints: '小型机房-最省蓝图.nbt' (3x1x3, T1 terminal + 1 CPU / 1 storage / 1 PSU / 2 cooling / 1 card reader, all 6-adjacent in one cluster) and '晶体管机房-拉线分散蓝图.nbt' are v6 network examples; finish by linking connectors with data cable spools (each link consumes 1 spool and returns 1 empty spool). Once the network is ready and supplied with FE, empty-hand right-click opens the Research Terminal (progress shared across terminals in the world); sneak right-click or a Create wrench reports status / missing cells. See the manual Computing Architecture v6 - Late-game Maintenance."],
    "jei.unit_operations.info.minicomputer_processor.1": ["小型机处理器板：只作装饰与合成中间件，不参与计算设备网络或成型。计算请用计算柜。", "Minicomputer Processor Board: decoration and crafting intermediate only; it does not form or count toward a computing network. Use a Compute Cabinet for computation."],
    "jei.unit_operations.info.minicomputer_memory.1": ["小型机内存柜：只作装饰与合成中间件，不参与计算设备网络或成型。存储请用存储柜。", "Minicomputer Memory Cabinet: decoration and crafting intermediate only; it does not form or count toward a computing network. Use a Storage Cabinet for storage."],
    "jei.unit_operations.info.minicomputer_tape_drive.1": ["小型机磁带机：只作装饰与合成中间件，不参与计算设备网络或成型。磁带请用磁带柜。", "Minicomputer Tape Drive: decoration and crafting intermediate only; it does not form or count toward a computing network. Use a Tape Cabinet for tape."],
    "jei.unit_operations.info.minicomputer_psu.1": ["小型机电源：只作装饰与合成中间件，不参与计算设备网络或成型。供电请用电源柜。", "Minicomputer Power Supply: decoration and crafting intermediate only; it does not form or count toward a computing network. Use a Power Supply Cabinet for power."],
    "jei.unit_operations.info.minicomputer_fan.1": ["小型机冷却风扇：只作装饰与合成中间件，不参与计算设备网络或成型。散热请用散热柜。", "Minicomputer Cooling Fan: decoration and crafting intermediate only; it does not form or count toward a computing network. Use a Cooling Cabinet for cooling."],
    "jei.unit_operations.info.minicomputer_card_reader.1": ["小型机读卡机：只作装饰与合成中间件，不参与计算设备网络或成型。插卡请用读卡柜。", "Minicomputer Card Reader: decoration and crafting intermediate only; it does not form or count toward a computing network. Use a Card Reader Cabinet for punch cards."],
    "manual.minicomputer.l1": ["1980 年代小型机终端（v6 网络模式，T1）：单格终端。放下终端后，与任意 6 邻接的单格机柜自动并簇；远处各簇用数据接线柱与数据线轴连接。档位上限：计算 8 / 存储 4 / 电源 4 / 散热 8 / 磁带 2，读卡柜 ≤4。终端自身 50 W；计算 / 存储 / 散热 / 磁带 / 读卡柜的功耗与维护规则同 v6 网络；详见《计算设备新架构 v6 · 后期维护》。", "1980s Minicomputer Terminal (v6 network mode, T1): a single-block terminal. After placing it, any 6-adjacent single-block cabinets join its cluster automatically; distant clusters link through data connectors and data cable spools. Tier caps: CPU 8 / storage 4 / PSU 4 / cooling 8 / tape 2, card readers <= 4. The terminal itself draws 50 W; power draw and maintenance for the compute / storage / cooling / tape / card reader cabinets follow the v6 network rules. See Computing Architecture v6 - Late-game Maintenance."],
}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, "rb").read() if os.path.exists(path) else None
    if old == data:
        return False
    with open(path, "wb") as f:
        f.write(data)
    return True


def upsert_lang(path, idx):
    """就地更新已有键（保持原文件行序 / 格式），缺失键追加到末尾 '}' 之前；幂等。"""
    raw = open(path, encoding="utf-8").read()
    doc = json.loads(raw)
    lines = raw.split("\n")
    changed = 0
    missing = []
    for key, vals in LANG.items():
        val = vals[idx]
        prefix = "  " + json.dumps(key, ensure_ascii=False) + ": "
        hit = None
        for i, ln in enumerate(lines):
            if ln.startswith(prefix):
                hit = i
                break
        if hit is None:
            missing.append((key, val))
            continue
        cur = lines[hit]
        comma = "," if cur.rstrip().endswith(",") else ""
        new = prefix + json.dumps(val, ensure_ascii=False) + comma
        if new != cur:
            lines[hit] = new
            changed += 1
    if missing:
        end = max(i for i, ln in enumerate(lines) if ln.strip() == "}")
        j = end - 1
        while j >= 0 and lines[j].strip() == "":
            j -= 1
        if j >= 0 and not lines[j].rstrip().endswith(","):
            lines[j] = lines[j].rstrip() + ","
        add = []
        for n, (key, val) in enumerate(missing):
            add.append("  " + json.dumps(key, ensure_ascii=False) + ": "
                       + json.dumps(val, ensure_ascii=False)
                       + ("," if n < len(missing) - 1 else ""))
        lines[end:end] = add
        changed += len(missing)
    new_text = "\n".join(lines)
    if changed:
        check = json.loads(new_text)
        for key, vals in LANG.items():
            assert check.get(key) == vals[idx], (path, key)
        assert write(path, new_text)
        print("%s: 更新 %d 键" % (os.path.basename(path), changed))
    else:
        print("%s: 无变化" % os.path.basename(path))


def main():
    changed = 0

    # 1) 贴图：16×16 手绘（每面自检），front/back/side/top
    tex_dir = os.path.join(ASSETS, "textures", "block")
    for block, name in BLOCKS:
        for face in FACE_ORDER:
            grid = face_hex(name, face)
            path = os.path.join(tex_dir, "%s_%s.png" % (block, face))
            changed += write_bytes(path, png_bytes(grid))

    # 2) blockstate / 模型 / 物品模型 / 掉落表
    for block, _ in BLOCKS:
        bs = {"variants": {}}
        for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
            bs["variants"]["facing=" + facing] = {"model": "%s:block/%s" % (NS, block), "y": y}
        changed += write(os.path.join(ASSETS, "blockstates", block + ".json"),
                         json.dumps(bs, ensure_ascii=False, indent=2) + "\n")

        def tex(face):
            return "%s:block/%s_%s" % (NS, block, face)
        model = {
            "parent": "block/block",
            "textures": {
                "particle": tex("front"),
                "north": tex("front"), "south": tex("back"),
                "east": tex("side"), "west": tex("side"),
                "up": tex("top"), "down": tex("back"),
            },
            "elements": [{
                "from": [0, 0, 0], "to": [16, 16, 16],
                "faces": {f: {"uv": [0, 0, 16, 16], "texture": "#" + f}
                          for f in ("north", "south", "east", "west", "up", "down")},
            }],
        }
        changed += write(os.path.join(ASSETS, "models", "block", block + ".json"),
                         json.dumps(model, ensure_ascii=False, indent=2) + "\n")
        changed += write(os.path.join(ASSETS, "models", "item", block + ".json"),
                         json.dumps({"parent": "%s:block/%s" % (NS, block)}, ensure_ascii=False, indent=2) + "\n")
        loot = {
            "type": "minecraft:block",
            "pools": [{
                "rolls": 1, "bonus_rolls": 0,
                "entries": [{"type": "minecraft:item", "name": "%s:%s" % (NS, block)}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }],
        }
        changed += write(os.path.join(DATA, "loot_table", "blocks", block + ".json"),
                         json.dumps(loot, ensure_ascii=False, indent=2) + "\n")

    # 3) 配方（做完校验：3×3 / 图案字符都在 key / 不含芯片）
    for rid, obj in RECIPES.items():
        assert len(obj["pattern"]) == 3 and all(len(r) == 3 for r in obj["pattern"]), rid
        for ch in "".join(obj["pattern"]):
            assert ch in obj["key"], (rid, ch)
        for v in obj["key"].values():
            assert "chip_" not in v["item"], (rid, v)
        changed += write(os.path.join(DATA, "recipe", rid + ".json"),
                         json.dumps(obj, ensure_ascii=False, indent=2) + "\n")

    # 4) 语言键（zh / en 同步就地更新）
    for lang_file, idx in (("zh_cn.json", 0), ("en_us.json", 1)):
        upsert_lang(os.path.join(ASSETS, "lang", lang_file), idx)

    print("=" * 68)
    print("1980 年代小型机资产生成完成：变更 %d 个文件" % changed)
    print("方块 7 · 贴图 28（16×16 自检：3–7 色 / ≤238 / 无孤点）· 掉落表 7 · 物品模型 7 · 配方 %d · 语言键 %d"
          % (len(RECIPES), len(LANG)))


if __name__ == "__main__":
    main()
