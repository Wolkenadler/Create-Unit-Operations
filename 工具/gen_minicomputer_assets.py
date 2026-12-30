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
    "tooltip.unit_operations.minicomputer.pending": ["结构核对中…", "Checking structure..."],
    "tooltip.unit_operations.minicomputer.formed": [
        "已成型（固定配置：CPU %s · 存储 %s · 电源 %s · 冷却 %s 列）",
        "Formed (fixed config: CPU %s · Storage %s · Power %s · Cooling %s columns)"],
    "tooltip.unit_operations.minicomputer.missing": [
        "结构不完整（缺 %s 格）", "Incomplete structure (%s missing)"],
    "tooltip.unit_operations.minicomputer.energy": ["FE 缓冲：%s / %s", "FE buffer: %s / %s"],
    "tooltip.unit_operations.minicomputer.thermal": ["温度：%s / %s °C", "Temperature: %s / %s °C"],
    "tooltip.unit_operations.minicomputer.active": [
        "正在研究：%s %s%%", "Researching: %s %s%%"],
    "tooltip.unit_operations.minicomputer.idle": [
        "空闲（研究队列为空）", "Idle (research queue empty)"],
    "tooltip.unit_operations.minicomputer.queue": ["研究队列：%s / %s", "Queue: %s / %s"],
    "tooltip.unit_operations.minicomputer.speed": [
        "研究速度：×%s（CPU %s 列 × 磁带 %s 列）",
        "Research speed: x%s (CPU %s columns x tape %s columns)"],
    "tooltip.unit_operations.minicomputer.fault.no_card": ["停机：缺卡", "Halted: no cards"],
    "tooltip.unit_operations.minicomputer.fault.no_power": ["停机：缺电", "Halted: no power"],
    "tooltip.unit_operations.minicomputer.fault.overheat": ["停机：过热", "Halted: overheat"],
    "tooltip.unit_operations.minicomputer.fault.none": ["停机", "Halted"],
    "gui.unit_operations.manual.machine.minicomputer": [
        "1980 年代小型机 5×5×4", "1980s Minicomputer 5x5x4"],
    "jei.unit_operations.info.minicomputer_terminal.1": [
        "1980 年代小型机终端（多方块控制器）：核心 5×5×4（52 格结构 + 48 格必需空气）。控制器在 (2,1,4) 朝南；FE 口 (0,1,0) 朝西；物品输入口 (2,0,4) 朝南、输出口 (1,0,4) 朝西。固定规格 CPU 8 / 存储 4 / 电源 4 / 冷却 8 / 磁带 2（速度 ×3.0、队列 8 槽、FE 32,000、散热 135 °C），模块格数与列数 1:1，无扩展机柜。",
        "1980s Minicomputer Terminal (multiblock controller): 5x5x4 core (52 structure cells + 48 required air cells). Controller at (2,1,4) facing south; FE port (0,1,0) facing west; item input (2,0,4) facing south, item output (1,0,4) facing west. Fixed config: CPU 8 / storage 4 / PSU 4 / cooling 8 / tape 2 (speed x3.0, queue 8 slots, FE 32,000, heat capacity 135 C); module cells map 1:1 to columns; no expansion cabinets."],
    "jei.unit_operations.info.minicomputer_terminal.2": [
        "随包蓝图「小型机蓝图.nbt」可用 Create 蓝图桌 / 蓝图炮整台摆出。成型并接入 FE 后空手右键打开同一个 420×236 研究终端界面（与晶体管主机世界共享进度），潜行右键或 Create 扳手报状态 / 缺格。合成材料全部来自前期基础线路（精炼铜 / 冶金硅锭 / 石墨粉 / 酚醛树脂 + 铁板铜板等），不含芯片。详见工法手册《1980 年代小型机》。",
        "The bundled blueprint '小型机蓝图.nbt' builds the whole machine with the Create schematic table or schematicannon. Once formed and supplied with FE, empty-hand right-click opens the same 420x236 Research Terminal UI (world-shared progress with the Transistor Host); sneak right-click or a Create wrench reports status / missing cells. All crafting materials come from the early basic line (refined copper / silicon ingot / graphite powder / novolak resin + iron and copper sheets etc.), with no chips. See the Unit Operations Manual page '1980s Minicomputer'."],
    "jei.unit_operations.info.minicomputer_processor.1": [
        "小型机处理器板：核心需要 8 块（1 块 = CPU 1 列）。合成用铁板 + 电子管 + 精炼铜 + 冶金硅锭（Create 机械合成，出 4）。属于固定规格的一部分（CPU 8 列），不能扩展。",
        "Minicomputer Processor Board: the core needs 8 (1 block = 1 CPU column). Crafted with iron sheets + electron tubes + refined copper + silicon ingots (Create mechanical crafting, yields 4). Part of the fixed configuration (CPU 8; not expandable)."],
    "jei.unit_operations.info.minicomputer_memory.1": [
        "小型机内存柜：核心需要 4 个（1 个 = 存储 1 列）。固定存储 4 列 → 研究队列 8 槽。",
        "Minicomputer Memory Cabinet: the core needs 4 (1 block = 1 storage column). Fixed storage 4 columns -> 8 research queue slots."],
    "jei.unit_operations.info.minicomputer_tape_drive.1": [
        "小型机磁带机：核心需要 2 台（1 台 = 磁带 1 列）。固定磁带 2 列 → 程序带预读 ×1.2。",
        "Minicomputer Tape Drive: the core needs 2 (1 block = 1 tape column). Fixed tape 2 columns -> tape prefetch x1.2."],
    "jei.unit_operations.info.minicomputer_psu.1": [
        "小型机电源：核心需要 4 台（1 台 = 电源 1 列；(0,1,0) 的 FE 口替换的是一格砖柜，不占电源格）。固定电源 4 列 → FE 上限 32,000。",
        "Minicomputer Power Supply: the core needs 4 (1 block = 1 PSU column; the FE port at (0,1,0) replaces a brick cabinet, not a PSU). Fixed PSU 4 columns -> FE capacity 32,000."],
    "jei.unit_operations.info.minicomputer_fan.1": [
        "小型机冷却风扇：核心需要 8 台（1 台 = 冷却 1 列）。固定冷却 8 列 → 散热上限 135 °C（rank6 目标 130 °C 不过热）。",
        "Minicomputer Cooling Fan: the core needs 8 (1 block = 1 cooling column). Fixed cooling 8 columns -> heat capacity 135 C (rank 6 target 130 C, no overheat)."],
    "jei.unit_operations.info.minicomputer_card_reader.1": [
        "小型机读卡机：核心需要 2 台，在终端台左侧。空白打孔卡从 (2,0,4) 输入口进，废卡从 (1,0,4) 输出口出。",
        "Minicomputer Card Reader: the core needs 2 on the left of the console desk. Blank punch cards enter through the (2,0,4) input port; spent cards exit through the (1,0,4) output port."],
    "manual.minicomputer.l1": [
        "1980 年代小型机是 5×5×4 的第二代研究计算机（x 0..4 西→东、y 0..3 下→上、z 0..4 北/背→南/前）：52 格结构 + 48 格必需空气，共 100 格；整机正面朝南。它接同一个 420×236 研究终端界面和同一份世界共享研究进度，比 32×5×15 晶体管主机小得多；是前期基础线路（电解 / 电弧冶金 / 化学工程）的终点设备：固定规格、无扩展机柜、不吃芯片。",
        "The 1980s Minicomputer is a 5x5x4 second-generation research computer (x 0..4 west to east, y 0..3 bottom to top, z 0..4 north/back to south/front): 52 structure cells + 48 required air cells = 100. The machine faces south. It shares the same 420x236 Research Terminal UI and world-shared research progress, is much smaller than the 32x5x15 Transistor Host, and is the capstone of the early basic line (electrolysis / arc smelting / chemical engineering): fixed spec, no expansion cabinets, no chips."],
    "manual.minicomputer.l2": [
        "控制器是终端控制器 minicomputer_terminal，在 (2,1,4) 朝南。三个端口位置固定：FE 口 machine_fe_port 在 (0,1,0) 朝西；物品输入口 item_input_port 在 (2,0,4) 朝南；物品输出口 item_output_port 在 (1,0,4) 朝西。",
        "The controller is the terminal controller minicomputer_terminal at (2,1,4) facing south. The three ports are fixed: FE port machine_fe_port at (0,1,0) facing west; item input port item_input_port at (2,0,4) facing south; item output port item_output_port at (1,0,4) facing west."],
    "manual.minicomputer.l3": [
        "朝向：整机朝向 = 控制器的 FACING（放下时正面朝玩家）。6 种模块（处理器板 / 内存柜 / 磁带机 / 电源 / 冷却风扇 / 读卡机）都要求正面朝南（放反不成型）；复用的 v4_cabinet_brick 不约束朝向；v4_screen 控制屏朝南、随整机旋转转向（放下时正面朝玩家，蓝图 / 虚影写入旋转后的朝向；为兼容旧存档，成型校验对屏面四向都容忍）。端口朝向也必须对：FE 朝西、输入朝南、输出朝西。",
        "Orientation: the machine faces the controller's FACING (towards the player when placed). The 6 module types (processor board / memory cabinet / tape drive / power supply / cooling fan / card reader) must face south (wrong facing fails to form); reused v4_cabinet_brick is not facing-constrained; v4_screen displays face south and rotate with the machine (placed facing the player, blueprints / ghosts write the rotated facing; for old saves the structure check tolerates all four screen facings). Port facings must match: FE west, input south, output west."],
    "manual.minicomputer.l4": [
        "后排机柜 z=0..1（x0..4，y=0..3）：模块格数与固定主机列数一一对应 —— x1 的 z=1 整列内存柜 4、x0 的 z=1 整列电源 4、x3 的 z=1 的 y=2..3 磁带机 2、x2 跨 z=0..1 处理器板 8、x4 跨 z=0..1 冷却风扇 8；z=0 是砖柜背板（x0 的 y=0/2、x1 的 y=0..2、x3 的 y=0..2），顶层 y=3 只保留处理器 / 风扇两列（x2 C、x4 F），x0/x1/x3 留空成阶梯背板；z=1 的 x3 下两格（y=0..1）留空。这两处腾出的 5 格挪到底层 z=2 的砖柜桥；FE 口 (0,1,0) 替换 z=0 的一格砖柜。",
        "Back cabinet bank z=0..1 (x0..4, y=0..3): module cells map 1:1 to fixed host columns — memory cabinet x1 z=1 full column (4), power supply x0 z=1 full column (4), tape drive x3 z=1 y=2..3 (2), processor board x2 across z=0..1 (8), cooling fan x4 across z=0..1 (8); z=0 is the brick back panel (x0 y=0/2, x1 y=0..2, x3 y=0..2); the top row y=3 keeps only processor / fan columns (x2 C, x4 F) with x0/x1/x3 open as a stepped back; x3 z=1 y=0..1 are open. Those 5 freed cells move to the ground-floor brick bridge at z=2; the FE port at (0,1,0) replaces one brick cabinet cell at z=0."],
    "manual.minicomputer.l5": [
        "一体连通：底层 z=2 的 y=0 是一整排 5 格砖柜 v4_cabinet_brick（VVVVV，x=0..4），把后排机柜 z=0..1 与前排终端台 z=3..4 连成同一座整体（52 个非空气格 6 邻接全连通）。其余必需空气：z=2 的 y=1..3；y=2..3 的 z=3..4 两列；y=3 的 z=0 的 x0/x1/x3；z=1 的 x3 的 y=0..1 —— 这些空格不能填方块，否则不成型。",
        "One connected body: the ground-floor z=2 y=0 is a full row of 5 brick cabinets v4_cabinet_brick (VVVVV, x=0..4) joining the back cabinet bank z=0..1 and the front console z=3..4 into a single structure (all 52 non-air cells are 6-connected). Other required air: z=2 y=1..3; rows z=3..4 at y=2..3; y=3 z=0 x0/x1/x3; x3 z=1 y=0..1 — do not fill these cells or the machine will not form."],
    "manual.minicomputer.l6": [
        "前排终端台 z=3..4：z=3 的 y=0 是 .RRV.（x1-2 读卡机、x3 柜体）、y=1 是 .VVV.；z=4 的 y=0 是 .OIV.（x1 物品输出口、x2 物品输入口、x3 柜体）、y=1 是 .XQX.（x1/x3 控制屏 v4_screen、x2 控制器终端）。",
        "Front console z=3..4: z=3 y=0 is .RRV. (x1-2 card readers, x3 cabinet), y=1 is .VVV.; z=4 y=0 is .OIV. (x1 item output, x2 item input, x3 cabinet), y=1 is .XQX. (x1/x3 v4_screen displays, x2 controller terminal)."],
    "manual.minicomputer.l7": [
        "整机用料（52 格）：终端控制器 1、处理器板 8、内存柜 4、磁带机 2、电源 4、冷却风扇 8、读卡机 2、v4_cabinet_brick 18、v4_screen 2、machine_fe_port 1、item_input_port 1、item_output_port 1。",
        "Material count (52 cells): terminal controller 1, processor board 8, memory cabinet 4, tape drive 2, power supply 4, cooling fan 8, card reader 2, v4_cabinet_brick 18, v4_screen 2, machine_fe_port 1, item_input_port 1, item_output_port 1."],
    "manual.minicomputer.l8": [
        "合成：终端控制器与 6 种模块都在 Create 机械合成台（create:mechanical_crafting，不可镜像）合成，材料全部来自前期基础线路：铁板 / 铜板 / 黄铜板 / 铜线 / 电子管 / control_pcb / 螺旋桨 / 安山合金 / 红石粉 + 精炼铜（电解池）+ 冶金硅锭 / 石墨粉（电弧炉）+ 酚醛树脂（化学池）；终端控制器出 1 个，6 种模块各出 4 个（共 7 条 craft_minicomputer_* 配方），不含任何芯片。",
        "Crafting: the terminal and the 6 modules are all made in the Create Mechanical Crafter (create:mechanical_crafting, not mirrored); all materials come from the early basic line: iron sheet / copper sheet / brass sheet / copper wire / electron tube / control_pcb / propeller / andesite alloy / redstone + electrolytic_copper (electrolysis pool) + silicon_ingot / graphite_powder (arc furnace) + novolak_resin (chemistry pool); the terminal yields 1, each of the 6 modules yields 4 (7 craft_minicomputer_* recipes), no chips."],
    "manual.minicomputer.l9": [
        "这 7 条配方不在研究树门禁表里（树现有 41 个节点）；但原料本身受前三个基础节点门禁约束：精炼铜要「电解」（粗铜浸出 → 电解精炼）、冶金硅锭与石墨粉要「电弧冶金」、酚醛树脂要「化学工程」（煤焦油 → 苯 / 甲醇 → 苯酚 / 甲醛 → 酚醛树脂）—— 所以小型机正好是前期基础线路（电解池 + 电弧炉 + 化学池）的终点设备，不依赖芯片线。",
        "These 7 recipes are not in the research tree gate table (the tree has 41 nodes); however their ingredients are gated by the first three basic nodes: electrolytic_copper needs Electrolysis (crushed copper leach -> electrorefining), silicon_ingot / graphite_powder need Arc Smelting, novolak_resin needs Chemical Engineering (coal tar -> benzene / methanol -> phenol / formaldehyde -> novolak resin) — so the Minicomputer is the capstone of the early basic line (electrolysis pool + arc furnace + chemistry pool) and does not depend on the chip line."],
    "manual.minicomputer.l10": [
        "配方图案：终端 SCS/PHP/MXM（S=v4_screen、C=铜板、P=control_pcb、H=v4_cabinet_brick、M=电子管、X=冶金硅锭，出 1）；处理器板 SES/CXC/SES（S=铁板、E=电子管、C=精炼铜、X=冶金硅锭，出 4）；内存柜 SPS/RXR/SCS（S=铁板、P=control_pcb、R=红石粉、X=冶金硅锭、C=精炼铜，出 4）。",
        "Recipe patterns: terminal SCS/PHP/MXM (S=v4_screen, C=copper sheet, P=control_pcb, H=v4_cabinet_brick, M=electron tube, X=silicon_ingot, yields 1); processor SES/CXC/SES (S=iron sheet, E=electron tube, C=electrolytic_copper, X=silicon_ingot, yields 4); memory SPS/RXR/SCS (S=iron sheet, P=control_pcb, R=redstone, X=silicon_ingot, C=electrolytic_copper, yields 4)."],
    "manual.minicomputer.l11": [
        "其余模块：磁带机 SBS/CXC/SNS（S=铁板、B=黄铜板、C=铜板、X=精炼铜、N=酚醛树脂，出 4）；电源 SCS/WXW/SCS（S=铁板、C=铜板、W=createaddition:copper_wire、X=石墨粉，出 4）；冷却风扇 SPS/AXA/SPS（S=铁板、P=螺旋桨、A=安山合金、X=精炼铜，出 4）；读卡机 SRS/PXP/SNS（S=铁板、R=红石粉、P=control_pcb、X=冶金硅锭、N=酚醛树脂，出 4）。",
        "Other modules: tape drive SBS/CXC/SNS (S=iron sheet, B=brass sheet, C=copper sheet, X=electrolytic_copper, N=novolak resin, yields 4); power supply SCS/WXW/SCS (S=iron sheet, C=copper sheet, W=createaddition:copper_wire, X=graphite_powder, yields 4); cooling fan SPS/AXA/SPS (S=iron sheet, P=propeller, A=andesite alloy, X=electrolytic_copper, yields 4); card reader SRS/PXP/SNS (S=iron sheet, R=redstone, P=control_pcb, X=silicon_ingot, N=novolak resin, yields 4)."],
    "manual.minicomputer.l12": [
        "蓝图：随包带「小型机蓝图.nbt」（5×5×4 核心，52 格，含三个标准端口与控制器）。用 Create 蓝图桌或蓝图炮摆放；重启游戏后客户端会自动把它拷进实例 schematics/ 目录。",
        "Blueprint: the bundled '小型机蓝图.nbt' (5x5x4 core, 52 blocks, including the three standard ports and controller). Place it with the Create schematic table or schematicannon; the client copies it into schematics/ after a restart."],
    "manual.minicomputer.l13": [
        "固定主机规格（无扩展机柜）：CPU 8 / 存储 4 / 电源 4 / 冷却 8 / 磁带 2。速度 = 0.5 + 0.25×8 = ×2.5，再乘磁带预读 2 列 ×1.2 = ×3.0；队列 8 槽；FE 上限 32,000；散热上限 55 + 10×8 = 135 °C。",
        "Fixed host configuration (no expansion cabinets): CPU 8 / storage 4 / PSU 4 / cooling 8 / tape 2. Speed = 0.5 + 0.25x8 = x2.5, times tape prefetch for 2 columns x1.2 = x3.0; queue 8 slots; FE capacity 32,000; heat capacity 55 + 10x8 = 135 C."],
    "manual.minicomputer.l14": [
        "与 32×5×15 晶体管主机默认（×3.25 / 8 槽 / 24,000 FE / 175 °C）对比：速度 ×3.0 略低、队列同为 8 槽、FE 32,000 更高、散热 135 °C 更低；最高 rank6 运行温度目标 40 + 6×6×(0.5 + 8/4) = 130 °C ≤ 135 °C（不过热），CPU 负载 100%。没有扩展机柜，列数固定。",
        "Compared with the 32x5x15 Transistor Host default (x3.25 / 8 slots / 24,000 FE / 175 C): speed x3.0 is slightly lower, queue 8 slots is equal, FE 32,000 is higher, heat capacity 135 C is lower; at rank 6 the running temperature target is 40 + 6x6x(0.5 + 8/4) = 130 C <= 135 C (no overheat), CPU load 100%. There are no expansion cabinets; columns are fixed."],
    "manual.minicomputer.l15": [
        "交互：空手右键控制器，未成型报缺格、成型打开同一个 420×236 研究终端界面（可与晶体管主机混用，进度世界共享）；潜行右键或 Create 扳手只报状态。FE 只从 (0,1,0) 进；空白打孔卡从 (2,0,4) 进、废卡从 (1,0,4) 出；拆控制器掉出 2 格清单。",
        "Interaction: right-click the controller empty-handed; when unformed it reports missing cells, when formed it opens the same 420x236 Research Terminal UI (interchangeable with the Transistor Host, world-shared progress); sneak right-click or a Create wrench only reports status. FE enters only at (0,1,0); blank punch cards enter at (2,0,4) and spent cards exit at (1,0,4); breaking the controller drops the 2-slot inventory."],
    "manual.minicomputer.l16": [
        "护目镜：戴 Create 护目镜看控制器 —— 结构状态（成型时显示固定 8/4/4/8 列）、FE 缓冲 x/y、温度 x/y °C、正在研究的节点与进度（或空闲）、研究队列 n/8、速度倍率与停机故障（缺卡 / 缺电 / 过热）。首次成型并接入 FE 时起点「基础计算」照旧自动完成并提示一次。",
        "Goggles: wear Create goggles and look at the controller — structure status (shows fixed 8/4/4/8 columns when formed), FE buffer x/y, temperature x/y C, active research node and progress (or idle), research queue n/8, speed multiplier and halt faults (no cards / no power / overheat). When formed and supplied with FE the root node Basic Computing still auto-completes and announces once."],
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
