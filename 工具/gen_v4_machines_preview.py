#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_machines_preview.py —— 第四代「开宗立派」· 23 台机器新样貌预览。

口径：
  · 每台机器用 24 件通用件 v2（整块 16³ 方块）+ 8 个功能头 + 统一中控台拼出，空气格 = 开放。
  · 保留原有端口（FE/应力/物品进出/流体/气体/热源/收集室）位置与朝向；尺寸与现状一致。
  · 旧 23 个工艺核心方块不再出现在第四代样貌里 —— 原位改由功能件承担
    （stage / platter / hotplate / tank / electrode / crucible / press_head / conveyor / 功能头）。
  · 饰面：结构件（基座/柜体/壳/屋面/立柱/梁/台阶/屏）可换 饰面 cream / olive / steel / graphite / brick。

只写预览目录：
  预览/第四代-机器-20261224/index.html
  预览/第四代-机器-20261224/_plan.md
  预览/第四代-机器-20261224/_views/*.png
  预览/第四代-机器-20261224/_texpool/   （渲染用贴图池：src 贴图副本 + v4 贴图）

跑法：python 工具/gen_v4_machines_preview.py
"""
import base64
import copy
import io
import os
import shutil
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_parts_v2 as PV2          # noqa: E402
import gen_v4_console_preview as CVP    # noqa: E402
import audit_machines_visual as A       # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-机器-20261224")
VIEWDIR = os.path.join(OUT, "_views")
POOLTEX = os.path.join(OUT, "_texpool")
SRC_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")

# ── 饰面 ────────────────────────────────────────────────────────────────────
BRICKP = PV2.P("#2a1812", "#633a26", "#8f5236", "#b06d4a", "#c98a62")
PAL = {"cream": PV2.CREAM, "olive": PV2.OLIVE, "steel": PV2.STEEL, "graphite": PV2.GRAPH}
FIN_BASE = {"pl": "cream", "cb": "cream", "rf": "cream", "ps": "cream", "bm": "cream",
            "sp": "cream", "sc": "cream", "sh": "olive", "dr": "olive"}

TOK = {
    "pl": "plinth", "cb": "cabinet", "sh": "shell", "rf": "roof", "ps": "post",
    "bm": "beam", "sp": "step", "dr": "door",
    "wb": "win_blue", "wa": "win_amber", "wq": "win_quartz",
    "vt": "vent", "gr": "grille",
    "st": "stage", "pt": "platter", "hp": "hotplate", "cv": "conveyor",
    "tk": "tank", "el": "electrode", "cr": "crucible", "ph": "press_head",
    "sc": "screen", "gd": "guard", "bb": "busbar",
    "bl": "head_blade", "bo": "head_bond", "ca": "head_carrier",
    "so": "head_scope", "eb": "head_ebeam", "pb": "head_probe",
    "sn": "head_scan", "tg": "head_target",
}

FIN_BASE_PID = {TOK[k]: v for k, v in FIN_BASE.items()}


# ── 8 个功能头（整块方块，六面手绘）────────────────────────────────────────
def _pal_cp(p):
    return dict(p)


def head_blade():
    """刀头罩：钢罩 + 横向刀槽 + 顶部黄铜刀盘毂。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 5, 3, 12, PV2.STEEL["l"])
    PV2.rect(g, 3, 7, 12, 8, PV2.CH_D)
    PV2.hline(g, 9, 4, 11, PV2.SDARK["d"])
    PV2.hline(g, 10, 3, 12, PV2.STEEL["d"])
    side = g
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.rect(g, 6, 6, 9, 9, PV2.BRASS["m"])
    g[6][6] = PV2.BRASS["l"]; PV2.hline(g, 9, 6, 9, PV2.BRASS["d"])
    PV2.rect(g, 7, 7, 8, 8, PV2.CH_D)
    top = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": PV2.dark_plate()}


def head_bond():
    """键合 / 贴片头：钢头 + 黄铜带 + 底部喷嘴 + 顶焊线盘。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 6, 1, 14, PV2.BRASS["m"]); PV2.hline(g, 7, 1, 14, PV2.BRASS["d"])
    PV2.rect(g, 6, 10, 9, 13, PV2.SDARK["m"])
    PV2.hline(g, 13, 6, 9, PV2.CH_D)
    side = g
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.rect(g, 4, 4, 11, 11, PV2.BRASS["m"])
    PV2.hline(g, 4, 4, 11, PV2.BRASS["l"]); PV2.hline(g, 11, 4, 11, PV2.BRASS["d"])
    PV2.vline(g, 4, 4, 11, PV2.BRASS["l"]); PV2.vline(g, 11, 4, 11, PV2.BRASS["d"])
    PV2.rect(g, 7, 7, 8, 8, PV2.CH_D)
    top = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": PV2.dark_plate()}


def head_carrier():
    """抛光承载头：钢体 + 黄铜环 + 底部陶瓷环。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 7, 1, 14, PV2.BRASS["m"]); PV2.hline(g, 8, 1, 14, PV2.BRASS["d"])
    PV2.hline(g, 11, 1, 14, PV2.SDARK["m"])
    PV2.hline(g, 12, 1, 14, PV2.SDARK["d"]); PV2.hline(g, 13, 1, 14, PV2.SDARK["d"])
    side = g
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.rect(g, 5, 5, 10, 10, PV2.BRASS["m"])
    PV2.hline(g, 5, 5, 10, PV2.BRASS["l"]); PV2.hline(g, 10, 5, 10, PV2.BRASS["d"])
    PV2.rect(g, 7, 7, 8, 8, PV2.CH_D)
    top = g
    g = PV2.grid(PV2.SDARK["d"]); PV2.bevel(g, PV2.SDARK)
    PV2.rect(g, 2, 2, 13, 13, PV2.BRASS["d"])
    PV2.rect(g, 4, 4, 11, 11, PV2.SDARK["m"])
    bottom = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": bottom}


def head_scope():
    """显微 / 检测头：发黑钢筒 + 钢环带 + 底部陶瓷镜头圈。"""
    g = PV2.grid(PV2.SDARK["m"]); PV2.bevel(g, PV2.SDARK)
    PV2.hline(g, 2, 1, 14, PV2.STEEL["m"]); PV2.hline(g, 3, 1, 14, PV2.STEEL["l"])
    PV2.hline(g, 11, 1, 14, PV2.CERAM["m"]); PV2.hline(g, 12, 1, 14, PV2.CERAM["d"])
    side = g
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.rect(g, 5, 5, 10, 10, PV2.CERAM["m"])
    PV2.rect(g, 6, 6, 9, 9, PV2.CH_D)
    g[7][7] = PV2.GBLUE["h"]; g[7][8] = PV2.GBLUE["m"]
    top = g
    g = PV2.grid(PV2.SDARK["d"]); PV2.bevel(g, PV2.SDARK)
    PV2.rect(g, 5, 5, 10, 10, PV2.CERAM["m"])
    PV2.rect(g, 6, 6, 9, 9, PV2.CH_D)
    g[7][7] = PV2.GBLUE["l"]
    bottom = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": bottom}


def head_ebeam():
    """电子束柱：钢柱 + 两道铜线圈带 + 顶部/底部光阑。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 2, 1, 14, PV2.SDARK["m"])
    PV2.hline(g, 4, 1, 14, PV2.COPPER["m"]); PV2.hline(g, 5, 1, 14, PV2.COPPER["d"])
    PV2.hline(g, 9, 1, 14, PV2.COPPER["m"]); PV2.hline(g, 10, 1, 14, PV2.COPPER["d"])
    PV2.hline(g, 12, 1, 14, PV2.SDARK["m"])
    side = g
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.rect(g, 5, 5, 10, 10, PV2.SDARK["m"])
    PV2.rect(g, 7, 7, 8, 8, PV2.CH_D)
    top = g
    g = PV2.grid(PV2.SDARK["d"]); PV2.bevel(g, PV2.SDARK)
    PV2.rect(g, 5, 5, 10, 10, PV2.CERAM["m"])
    PV2.rect(g, 7, 7, 8, 8, PV2.CH_D)
    bottom = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": bottom}


def head_probe():
    """探针卡：陶瓷卡 + 黄铜带 + 3×3 探针针阵。"""
    g = PV2.grid(PV2.CERAM["m"]); PV2.bevel(g, PV2.CERAM)
    PV2.hline(g, 7, 1, 14, PV2.BRASS["m"]); PV2.hline(g, 8, 1, 14, PV2.BRASS["d"])
    side = g
    g = PV2.grid(PV2.CERAM["m"]); PV2.bevel(g, PV2.CERAM)
    for cy in (3, 7, 11):
        for cx in (3, 7, 11):
            PV2.rect(g, cx, cy, cx + 1, cy + 1, PV2.CH_D)
    top = g
    g = PV2.grid(PV2.SDARK["d"]); PV2.bevel(g, PV2.SDARK)
    PV2.rect(g, 4, 4, 11, 11, PV2.BRASS["m"])
    PV2.rect(g, 6, 6, 9, 9, PV2.CH_D)
    bottom = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": bottom}


def head_scan():
    """扫描头：钢体 + 横向镜头缝（蓝玻璃）+ 顶黄铜线。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.rect(g, 3, 6, 12, 9, PV2.CH_D)
    PV2.hline(g, 7, 4, 11, PV2.GBLUE["m"]); PV2.hline(g, 8, 4, 11, PV2.GBLUE["d"])
    side = g
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 7, 2, 13, PV2.BRASS["m"]); PV2.hline(g, 8, 2, 13, PV2.BRASS["d"])
    top = g
    g = PV2.grid(PV2.SDARK["d"]); PV2.bevel(g, PV2.SDARK)
    PV2.rect(g, 3, 6, 12, 9, PV2.CH_D)
    PV2.hline(g, 7, 4, 11, PV2.GBLUE["m"]); PV2.hline(g, 8, 4, 11, PV2.GBLUE["d"])
    bottom = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": bottom}


def head_target():
    """靶材转盘：铜靶盘 + 黄铜轴心 + 钢座。"""
    g = PV2.grid(PV2.STEEL["m"]); PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 8, 1, 14, PV2.BRASS["m"]); PV2.hline(g, 9, 1, 14, PV2.BRASS["d"])
    side = g
    g = PV2.grid(PV2.COPPER["m"]); PV2.bevel(g, PV2.COPPER)
    PV2.rect(g, 4, 4, 11, 11, PV2.COPPER["l"])
    PV2.hline(g, 4, 4, 11, PV2.COPPER["d"]); PV2.vline(g, 4, 4, 11, PV2.COPPER["d"])
    PV2.rect(g, 6, 6, 9, 9, PV2.BRASS["m"])
    PV2.hline(g, 6, 6, 9, PV2.BRASS["l"])
    top = g
    g = PV2.grid(PV2.SDARK["d"]); PV2.bevel(g, PV2.SDARK)
    PV2.rect(g, 5, 5, 10, 10, PV2.STEEL["m"])
    bottom = g
    return {"south": side, "north": side, "east": side, "west": side,
            "up": top, "down": bottom}


HEADS = {
    "head_blade": head_blade(), "head_bond": head_bond(), "head_carrier": head_carrier(),
    "head_scope": head_scope(), "head_ebeam": head_ebeam(), "head_probe": head_probe(),
    "head_scan": head_scan(), "head_target": head_target(),
}

# 24 通用件的基础面（来自 gen_v4_parts_v2.PARTS）
BASE_FACES = {pid: faces for (pid, zh, cat, desc, faces) in PV2.PARTS}
BASE_FACES.update(HEADS)

# 统一中控台面（来自 gen_v4_console_preview）
CONSOLE_FACES = {
    "south": CVP.face_front(), "north": CVP.face_back(),
    "east": CVP.face_side(), "west": CVP.face_side(),
    "up": CVP.face_top(), "down": CVP.face_bottom(),
}


# ═══════════════════════════════════════════════════════════════════════════
# 纹理合并（连纹）：相邻同件（同 part + 同饰面）的共边去掉描边/压边，
#   像 Create 机壳一样拼成一整片。mask 位：1=上 2=下 4=左 8=右（按该面贴图的 2D 方向）。
# ═══════════════════════════════════════════════════════════════════════════
FACES = ("north", "south", "east", "west", "up", "down")
FACE_DIRS = {
    "south": ((0, 1, 0), (0, -1, 0), (-1, 0, 0), (1, 0, 0)),
    "north": ((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)),
    "east":  ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)),
    "west":  ((0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1)),
    "up":    ((0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0)),
    "down":  ((0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 0, 0)),
}


def body_pal(pid, finish):
    if finish == "brick":
        return BRICKP, True
    if finish is None:
        return PAL[FIN_BASE_PID.get(pid, "cream")], False
    return PAL[finish], False


def paint_body(g, x0, y0, x1, y1, p, brick):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if brick:
                off = 4 if (y // 4) % 2 else 0
                if y % 4 == 3 or (x + off) % 8 == 0:
                    g[y][x] = BRICKP["e"]
                elif y % 4 == 0:
                    g[y][x] = BRICKP["l"]
                else:
                    g[y][x] = BRICKP["m"]
            else:
                g[y][x] = p["m"]


def border_mask(g, p, mask):
    """连纹描边：未连接的边画 1px 深描边 + 1px 高光/暗线。

    2026-12-25 连纹 v2（用户：「主要改方块边缘的描线」）：高光/暗线的端点跟随
    垂直边的连接状态延伸到 0 / 15 —— 左/上邻已连接时从 0 起、右/下邻已连接时
    到 15 止（x0/x1、y0/y1）。旧版固定 1..14，块与块相接处两端各缺 1px ⇒ 连成
    一排时外沿高光/暗线每 16px 断一次，看起来像一格格拼起来的缺口。
    四条深描边仍画满 0..15、且先画描边再画高光，角点由描边压住。
    注：mask=0（孤立块）时 x0/x1=1/14、y0/y1=1/14，与旧版输出完全一致。
    """
    if not (mask & 1):
        PV2.hline(g, 0, 0, 15, p["e"])
    if not (mask & 2):
        PV2.hline(g, 15, 0, 15, p["e"])
    if not (mask & 4):
        PV2.vline(g, 0, 0, 15, p["e"])
    if not (mask & 8):
        PV2.vline(g, 15, 0, 15, p["e"])
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    y0 = 0 if (mask & 1) else 1
    y1 = 15 if (mask & 2) else 14
    if not (mask & 1):
        PV2.hline(g, 1, x0, x1, p["h"])
    if not (mask & 2):
        PV2.hline(g, 14, x0, x1, p["d"])
    if not (mask & 4):
        PV2.vline(g, 1, y0, y1, p["l"])
    if not (mask & 8):
        PV2.vline(g, 14, y0, y1, p["d"])


def plate_conn(p, mask, inner=True):
    g = PV2.grid(p["m"])
    if mask == 0 and inner:
        PV2.hline(g, 3, 3, 12, p["d"]); PV2.hline(g, 12, 3, 12, p["l"])
        PV2.vline(g, 3, 3, 12, p["d"]); PV2.vline(g, 12, 3, 12, p["l"])
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            g[y][x] = p["d"]
    border_mask(g, p, mask)
    return g


def dark_plate_conn(mask):
    g = PV2.grid(PV2.SDARK["m"])
    if mask == 0:
        for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12)):
            g[y][x] = PV2.SDARK["h"]; g[y][x + 1] = PV2.SDARK["d"]
    border_mask(g, PV2.SDARK, mask)
    return g


def h_cab_side(mask, fin):
    p, brick = body_pal("cabinet", fin)
    g = PV2.grid(p["m"]); paint_body(g, 0, 0, 15, 15, p, brick)
    if mask == 0:
        PV2.hline(g, 2, 2, 13, p["d"]); PV2.hline(g, 13, 2, 13, p["l"])
        PV2.vline(g, 2, 2, 13, p["d"]); PV2.vline(g, 13, 2, 13, p["l"])
    border_mask(g, p, mask)
    return g


def h_pl_side(mask, fin):
    p, brick = body_pal("plinth", fin)
    g = PV2.grid(p["m"]); paint_body(g, 0, 0, 15, 15, p, brick)
    border_mask(g, p, mask)
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    PV2.hline(g, 9, x0, x1, PV2.BRASS["m"])
    if not (mask & 4):
        g[9][1] = g[9][2] = PV2.BRASS["l"]
    if not (mask & 8):
        g[9][13] = g[9][14] = PV2.BRASS["d"]
    PV2.hline(g, 12, x0, x1, p["d"])
    PV2.hline(g, 13, x0, x1, PV2.SDARK["m"])
    if not (mask & 2):
        PV2.hline(g, 14, x0, x1, PV2.SDARK["d"])
    return g


def h_sh_side(mask, fin):
    p, brick = body_pal("shell", fin)
    g = PV2.grid(p["m"]); paint_body(g, 0, 0, 15, 15, p, brick)
    border_mask(g, p, mask)
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    PV2.hline(g, 7, x0, x1, PV2.SDARK["l"])
    PV2.hline(g, 8, x0, x1, PV2.SDARK["m"])
    PV2.hline(g, 9, x0, x1, p["d"])
    g[8][3] = PV2.BRASS["l"]; g[8][12] = PV2.BRASS["l"]
    return g


def h_rf_side(mask, fin):
    p, brick = body_pal("roof", fin)
    g = PV2.grid(p["m"]); paint_body(g, 0, 0, 15, 15, p, brick)
    border_mask(g, p, mask)
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    PV2.hline(g, 10, x0, x1, PV2.BRASS["m"])
    if not (mask & 4):
        g[10][1] = g[10][2] = PV2.BRASS["l"]
    if not (mask & 8):
        g[10][13] = g[10][14] = PV2.BRASS["d"]
    PV2.hline(g, 12, x0, x1, PV2.STEEL["l"])
    PV2.hline(g, 13, x0, x1, PV2.STEEL["m"])
    return g


def h_rf_top(mask, fin):
    pal = PV2.SDARK if fin == "graphite" else PV2.STEEL
    g = PV2.grid(pal["m"])
    if mask == 0:
        PV2.hline(g, 3, 3, 12, pal["d"]); PV2.hline(g, 12, 3, 12, pal["l"])
        PV2.vline(g, 3, 3, 12, pal["d"]); PV2.vline(g, 12, 3, 12, pal["l"])
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            g[y][x] = pal["d"]
        PV2.hline(g, 4, 5, 10, pal["d"]); PV2.hline(g, 10, 5, 10, pal["l"])
        PV2.vline(g, 5, 4, 10, pal["d"]); PV2.vline(g, 10, 4, 10, pal["l"])
        PV2.rect(g, 6, 5, 9, 9, pal["m"])
        g[7][7] = PV2.BRASS["m"]; g[7][8] = PV2.BRASS["m"]
    else:
        # 连纹：压型钢板肋条（沿 z 方向，跨块连续）
        for x in (2, 6, 10, 14):
            PV2.vline(g, x, 0, 15, pal["d"])
            PV2.vline(g, x + 1, 0, 15, pal["l"])
    border_mask(g, pal, mask)
    return g


def h_ps_side(mask, fin):
    p, brick = body_pal("post", fin)
    g = PV2.grid(p["m"]); paint_body(g, 0, 0, 15, 15, p, brick)
    for x in (5, 10):
        PV2.vline(g, x, 0, 15, p["d"]); PV2.vline(g, x + 1, 0, 15, p["l"])
    border_mask(g, p, mask)
    return g


def h_bm_side(mask, fin):
    p, brick = body_pal("beam", fin)
    g = PV2.grid(PV2.STEEL["m"])
    paint_body(g, 0, 0, 15, 15, p, brick)
    PV2.hline(g, 4, 0, 15, p["d"])
    for y in range(5, 10):
        PV2.hline(g, y, 0, 15, PV2.STEEL["d"])
    PV2.hline(g, 10, 0, 15, p["l"])
    border_mask(g, PV2.STEEL, mask)
    return g


def make_win_conn(gp):
    def h(mask, fin):
        g = PV2.grid(gp["m"])
        for y in range(16):
            for x in range(16):
                v = (x + y) % 16
                c = gp["m"]
                if v in (6, 7):
                    c = gp["l"]
                elif v == 8:
                    c = gp["d"]
                elif v in (12, 13):
                    c = gp["h"]
                g[y][x] = c
        if mask == 0:
            PV2.hline(g, 2, 2, 13, PV2.STEEL["d"]); PV2.hline(g, 13, 2, 13, PV2.STEEL["l"])
            PV2.vline(g, 2, 2, 13, PV2.STEEL["d"]); PV2.vline(g, 13, 2, 13, PV2.STEEL["l"])
        border_mask(g, PV2.STEEL, mask)
        return g
    return h


def h_vt_side(mask, fin):
    p = PV2.OLIVE
    g = PV2.grid(p["m"])
    x0 = 0 if (mask & 4) else 3
    x1 = 15 if (mask & 8) else 12
    for y0 in (3, 6, 9):
        PV2.hline(g, y0, x0, x1, PV2.SDARK["d"])
        PV2.hline(g, y0 + 1, x0, x1, PV2.SDARK["m"])
    border_mask(g, p, mask)
    return g


def h_gr_side(mask, fin):
    g = PV2.grid(PV2.SDARK["m"])
    for y in range(16):
        c = PV2.SDARK["d"] if (y % 2 == 0) else PV2.STEEL["l"]
        PV2.hline(g, y, 0, 15, c)
    border_mask(g, PV2.STEEL, mask)
    return g


def h_gd_side(mask, fin):
    g = PV2.grid(PV2.GBLUE["m"])
    for y in range(16):
        for x in range(16):
            v = (x + y) % 16
            c = PV2.GBLUE["m"]
            if v in (6, 7):
                c = PV2.GBLUE["l"]
            elif v in (12, 13):
                c = PV2.GBLUE["h"]
            g[y][x] = c
    border_mask(g, PV2.STEEL, mask)
    return g


def h_tk_side(mask, fin):
    p = PV2.GRAPH
    g = PV2.grid(p["m"])
    border_mask(g, p, mask)
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    PV2.hline(g, 1, x0, x1, PV2.BRASS["h"])
    PV2.hline(g, 2, x0, x1, PV2.BRASS["m"])
    PV2.hline(g, 3, x0, x1, p["d"])
    return g


def h_tk_top(mask, fin):
    p = PV2.GRAPH
    g = PV2.grid(PV2.LCHEM["m"])
    PV2.hline(g, 4, 0, 15, PV2.LCHEM["l"]); PV2.hline(g, 9, 0, 15, PV2.LCHEM["l"])
    PV2.hline(g, 6, 0, 15, PV2.LCHEM["d"]); PV2.hline(g, 11, 0, 15, PV2.LCHEM["d"])
    g[4][5] = PV2.LCHEM["h"]; g[9][9] = PV2.LCHEM["h"]
    if not (mask & 1):
        PV2.hline(g, 0, 0, 15, p["e"]); PV2.hline(g, 1, 0, 15, p["h"]); PV2.hline(g, 2, 0, 15, p["d"])
    if not (mask & 2):
        PV2.hline(g, 15, 0, 15, p["e"]); PV2.hline(g, 14, 0, 15, p["d"]); PV2.hline(g, 13, 0, 15, p["d"])
    if not (mask & 4):
        PV2.vline(g, 0, 0, 15, p["e"]); PV2.vline(g, 1, 0, 15, p["l"]); PV2.vline(g, 2, 0, 15, p["d"])
    if not (mask & 8):
        PV2.vline(g, 15, 0, 15, p["e"]); PV2.vline(g, 14, 0, 15, p["d"]); PV2.vline(g, 13, 0, 15, p["d"])
    return g


def h_el_side(mask, fin):
    p = PV2.GRAPH
    g = PV2.grid(p["m"])
    PV2.rect(g, 5, 2, 10, 13, PV2.GRAPH["l"])
    PV2.vline(g, 5, 2, 13, PV2.GRAPH["d"]); PV2.vline(g, 10, 2, 13, PV2.GRAPH["d"])
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    PV2.hline(g, 9, x0, x1, PV2.COPPER["m"]); PV2.hline(g, 10, x0, x1, PV2.COPPER["d"])
    if not (mask & 4):
        g[9][1] = PV2.COPPER["l"]
    border_mask(g, p, mask)
    return g


def h_cv_top(mask, fin):
    g = PV2.grid(PV2.BELT["m"])
    for x in (3, 7, 11, 15):
        PV2.vline(g, x, 0, 15, PV2.BELT["l"])
    if not (mask & 1):
        PV2.hline(g, 0, 0, 15, PV2.STEEL["e"]); PV2.hline(g, 1, 0, 15, PV2.STEEL["l"]); PV2.hline(g, 2, 0, 15, PV2.STEEL["m"])
    if not (mask & 2):
        PV2.hline(g, 15, 0, 15, PV2.STEEL["e"]); PV2.hline(g, 14, 0, 15, PV2.STEEL["d"]); PV2.hline(g, 13, 0, 15, PV2.STEEL["m"])
    return g


def h_cv_side(mask, fin):
    p = PV2.SDARK
    g = PV2.grid(p["m"])
    PV2.hline(g, 2, 0, 15, PV2.STEEL["l"]); PV2.hline(g, 3, 0, 15, PV2.STEEL["m"])
    PV2.hline(g, 4, 0, 15, PV2.BELT["m"]); PV2.hline(g, 5, 0, 15, PV2.BELT["l"])
    PV2.hline(g, 6, 0, 15, PV2.BELT["m"]); PV2.hline(g, 7, 0, 15, PV2.BELT["d"])
    PV2.hline(g, 8, 0, 15, p["m"]); PV2.hline(g, 10, 0, 15, PV2.BRASS["m"])
    border_mask(g, PV2.STEEL, mask)
    return g


def h_bb_side(mask, fin):
    g = PV2.grid(PV2.SDARK["m"])
    border_mask(g, PV2.SDARK, mask)
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    for y in range(5, 10):
        PV2.hline(g, y, x0, x1, PV2.COPPER["m"])
    PV2.hline(g, 5, x0, x1, PV2.COPPER["l"]); PV2.hline(g, 9, x0, x1, PV2.COPPER["d"])
    return g


def h_ph_side(mask, fin):
    p = PV2.STEEL
    g = PV2.grid(p["m"])
    border_mask(g, p, mask)
    x0 = 0 if (mask & 4) else 1
    x1 = 15 if (mask & 8) else 14
    for y in (1, 2, 3):
        PV2.hline(g, y, x0, x1, PV2.SDARK["m"])
    PV2.hline(g, 4, x0, x1, PV2.SDARK["d"])
    PV2.hline(g, 7, x0, x1, PV2.BRASS["m"]); PV2.hline(g, 8, x0, x1, PV2.BRASS["d"])
    if not (mask & 4):
        g[7][1] = PV2.BRASS["l"]
    for y in (11, 12):
        PV2.hline(g, y, x0, x1, PV2.SDARK["m"])
    PV2.hline(g, 13, x0, x1, PV2.SDARK["d"])
    return g


def h_ph_top(mask, fin):
    g = PV2.grid(PV2.SDARK["m"])
    if mask == 0:
        PV2.rect(g, 4, 4, 11, 11, PV2.STEEL["m"])
        PV2.hline(g, 4, 4, 11, PV2.STEEL["l"]); PV2.vline(g, 4, 4, 11, PV2.STEEL["l"])
        PV2.hline(g, 11, 4, 11, PV2.STEEL["d"]); PV2.vline(g, 11, 4, 11, PV2.STEEL["d"])
        g[7][7] = PV2.BRASS["m"]; g[7][8] = PV2.BRASS["m"]
    border_mask(g, PV2.SDARK, mask)
    return g


CONN = {}
for _pid, _fn in (("cabinet", h_cab_side), ("plinth", h_pl_side), ("shell", h_sh_side),
                  ("roof", h_rf_side), ("post", h_ps_side), ("vent", h_vt_side),
                  ("grille", h_gr_side), ("guard", h_gd_side), ("electrode", h_el_side),
                  ("press_head", h_ph_side)):
    for _f in ("south", "north", "east", "west"):
        CONN[(_pid, _f)] = _fn
CONN[("beam", "south")] = h_bm_side
CONN[("beam", "north")] = h_bm_side
CONN[("beam", "up")] = lambda m, f: plate_conn(PV2.SDARK, m, inner=False)
CONN[("beam", "down")] = lambda m, f: plate_conn(PV2.SDARK, m, inner=False)
_wb = make_win_conn(PV2.GBLUE)
_wa = make_win_conn(PV2.GAMB)
_wq = make_win_conn(PV2.QUARTZ)
for _f in ("south", "north", "east", "west"):
    CONN[("win_blue", _f)] = _wb
    CONN[("win_amber", _f)] = _wa
    CONN[("win_quartz", _f)] = _wq
for _f in ("south", "north", "east", "west"):
    CONN[("tank", _f)] = h_tk_side
CONN[("tank", "up")] = h_tk_top
CONN[("conveyor", "south")] = h_cv_side
CONN[("conveyor", "north")] = h_cv_side
CONN[("conveyor", "up")] = h_cv_top
CONN[("busbar", "south")] = h_bb_side
CONN[("busbar", "north")] = h_bb_side
CONN[("busbar", "up")] = lambda m, f: plate_conn(PV2.SDARK, m, inner=False)
CONN[("busbar", "down")] = lambda m, f: plate_conn(PV2.SDARK, m, inner=False)
CONN[("press_head", "up")] = h_ph_top
for _pid in ("cabinet", "plinth", "post"):
    CONN[(_pid, "up")] = lambda m, f: plate_conn(PV2.STEEL, m)
    CONN[(_pid, "down")] = lambda m, f: dark_plate_conn(m)
CONN[("shell", "up")] = lambda m, f: plate_conn(PV2.SDARK, m)
CONN[("shell", "down")] = lambda m, f: dark_plate_conn(m)
CONN[("roof", "up")] = h_rf_top
CONN[("roof", "down")] = lambda m, f: plate_conn(PV2.SDARK, m)
CONN[("guard", "up")] = lambda m, f: plate_conn(PV2.STEEL, m, inner=False)
CONN[("guard", "down")] = lambda m, f: dark_plate_conn(m)
CONN[("grille", "up")] = lambda m, f: plate_conn(PV2.SDARK, m, inner=False)
CONN[("grille", "down")] = lambda m, f: dark_plate_conn(m)
CONN[("tank", "down")] = lambda m, f: dark_plate_conn(m)


def finished_face(pid, fin, f):
    g = BASE_FACES[pid][f]
    fb = FIN_BASE_PID.get(pid)
    if fin is not None and fb is not None:
        return remap_finish(g, fb, fin)
    return g


def face_mask(spec, idx, face, info, pid, fin):
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    x, y, z = A.cell_xyz(spec, idx)
    mask = 0
    for bit, (dx, dy, dz) in zip((1, 2, 4, 8), FACE_DIRS[face]):
        nx, ny, nz = x + dx, y + dy, z + dz
        if 0 <= nx < sx and 0 <= ny < sy and 0 <= nz < sz:
            j = (ny * sz + nz) * sx + nx
            if info[j] == (pid, fin):
                mask |= bit
    return mask


# ═══════════════════════════════════════════════════════════════════════════
# 23 台机器（每行 sx 个 token；y 层数 = sy；行数 = sz）
#   pl 基座 / cb 柜体 / sh 重型壳 / rf 屋面 / ps 立柱 / bm 横梁 / sp 台阶 / dr 门
#   wb 蓝窗 / wa 黄光窗 / wq 石英窗 / vt 排气罩 / gr 通风栅
#   st 载台 / pt 转盘 / hp 热台 / cv 传送带 / tk 槽 / el 电极 / cr 坩埚
#   ph 压机头 / sc 控制屏 / gd 玻璃护罩 / bb 母排
#   bl 刀头 / bo 键合头 / ca 承载头 / so 显微头 / eb 电子束柱 / pb 探针卡 / sn 扫描头 / tg 靶盘
#   K 统一中控台 / A 原端口（沿用现状方块）/ fi fo gp 标准流体·气体口 / . 空气
#   饰面后缀：:brick :olive :steel :graphite :cream
# ═══════════════════════════════════════════════════════════════════════════
LAYOUTS = {}

LAYOUTS["zone_refiner"] = """
y=0
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick A pl:brick pl:brick K pl:brick A pl:brick pl:brick
y=1
cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick
cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick
A cb:brick cb:brick cb:brick cr cb:brick cb:brick cb:brick A
cb:brick wq wq wq wq wq wq wq cb:brick
. . . . . . . . .
y=2
cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick
cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick
cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick cb:brick
cb:brick wq wq wq wq wq wq wq cb:brick
. . . . . . . . .
y=3
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
rf:graphite rf:graphite vt rf:graphite rf:graphite rf:graphite vt rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
. . . . . . . . .
"""

LAYOUTS["crystal_puller"] = """
y=0
pl:olive pl:olive pl:olive pl:olive pl:olive
pl:olive pl:olive pl:olive pl:olive pl:olive
A pl:olive pl:olive pl:olive A
pl:olive pl:olive pl:olive pl:olive pl:olive
pl:olive pl:olive K pl:olive pl:olive
y=1
sh:graphite sh:graphite sh:graphite A sh:graphite
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite sh:graphite cr sh:graphite sh:graphite
sh:graphite sh:graphite wq sh:graphite sh:graphite
sh:graphite A wq sh:graphite sh:graphite
y=2
. . . . .
. sh:graphite wq sh:graphite .
. wq cr wq .
. sh:graphite wq sh:graphite .
. . . . .
y=3
. . . . .
. sh:graphite wq sh:graphite .
. wq cr wq .
. sh:graphite wq sh:graphite .
. . . . .
y=4
. . . . .
. sh:graphite wq sh:graphite .
. wq bb wq .
. sh:graphite wq sh:graphite .
. . . . .
y=5
rf:olive rf:olive rf:olive rf:olive rf:olive
rf:olive rf:olive vt rf:olive rf:olive
rf:olive rf:olive rf:olive rf:olive rf:olive
rf:olive rf:olive rf:olive rf:olive rf:olive
rf:olive rf:olive rf:olive rf:olive rf:olive
y=6
. . . . .
. sh:graphite wb sh:graphite .
. wb bb wb .
. sh:graphite wb sh:graphite .
. . . . .
y=7
. . . . .
. rf:graphite rf:graphite rf:graphite .
. rf:graphite vt rf:graphite .
. rf:graphite rf:graphite rf:graphite .
. . . . .
"""

LAYOUTS["chemistry_pool"] = """
y=0
pl:graphite pl:graphite pl:graphite pl:graphite pl:graphite
A pl:graphite pl:graphite pl:graphite A
pl:graphite pl:graphite A pl:graphite pl:graphite
pl:graphite pl:graphite pl:graphite pl:graphite pl:graphite
pl:graphite pl:graphite pl:graphite pl:graphite pl:graphite
y=1
cb:brick cb:brick A cb:brick cb:brick
cb:brick tk tk tk cb:brick
A cb:brick cb:brick cb:brick gp
cb:brick tk tk tk cb:brick
wb fi K fo wb
y=2
cb:brick cb:brick vt cb:brick cb:brick
. . . . .
. . . . .
. . . . .
. . . . .
"""

LAYOUTS["electrolysis_pool"] = """
y=0
pl:graphite pl:graphite pl:graphite pl:graphite pl:graphite
A pl:graphite pl:graphite pl:graphite A
pl:graphite pl:graphite A pl:graphite pl:graphite
pl:graphite pl:graphite pl:graphite pl:graphite pl:graphite
pl:graphite pl:graphite pl:graphite pl:graphite pl:graphite
y=1
sh:brick sh:brick A sh:brick sh:brick
sh:brick el el el sh:brick
A tk tk wb wq
sh:brick el el el sh:brick
wb fi K fo wb
y=2
. sh:graphite vt sh:graphite .
. sh:graphite sh:graphite sh:graphite .
. sh:graphite A sh:graphite .
. . . . .
. . . . .
"""

LAYOUTS["arc_furnace"] = """
y=0
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick pl:brick
pl:brick A pl:brick pl:brick pl:brick A pl:brick
y=1
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
A wq cr cr cr wq A
cb:brick wq wq wq wq wq cb:brick
. . sh:graphite K sh:graphite . .
y=2
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite sh:graphite el el el sh:graphite sh:graphite
cb:brick wq wq wq wq wq cb:brick
. . . . . . .
y=3
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite vt rf:graphite rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
. . . . . . .
"""

LAYOUTS["wafer_saw"] = """
y=0
pl pl pl pl pl
A pl pl pl A
pl pl pl pl pl
pl pl pl pl pl
pl pl pl pl pl
y=1
cb cb A cb cb
cb cb cb cb cb
A . st . cb
cb . . . cb
. . K . .
y=2
. vt . vt .
. . . . .
bm bm bl bm bm
. . . . .
. . . . .
"""

LAYOUTS["polisher"] = """
y=0
pl pl pl pl pl
A pl pl pl A
pl pl pl pl pl
pl pl pl pl pl
pl pl pl pl pl
y=1
cb cb A cb cb
cb cb cb cb cb
A . pt . A
cb . . . cb
. . K . .
y=2
. vt . vt .
. . bm . .
. . ca . .
. . . . .
. . . . .
"""

LAYOUTS["clean_station"] = """
y=0
pl pl pl pl pl pl
A pl pl pl pl A
pl pl pl pl pl pl
pl pl pl pl pl pl
pl pl pl pl pl pl
y=1
cb cb A cb cb cb
cb tk tk cb cb cb
A . . . . A
. . . . . cb
. . . K . .
y=2
. vt vt vt vt .
. . . . . .
. . . . . .
. . . . . .
. . . . . .
"""

LAYOUTS["furnace_station"] = """
y=0
pl:olive pl:olive pl:olive pl:olive pl:olive
A pl:olive pl:olive pl:olive A
pl:olive pl:olive pl:olive pl:olive pl:olive
pl:olive pl:olive pl:olive pl:olive pl:olive
y=1
sh:graphite sh:graphite sh:graphite sh:graphite A
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
A sh:graphite sh:graphite sh:graphite A
sh:graphite wq K wq sh:graphite
y=2
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite sh:graphite sh:graphite sh:graphite gr
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite wq wq wq sh:graphite
y=3
rf:brick rf:brick rf:brick rf:brick rf:brick
rf:brick rf:brick rf:brick vt rf:brick
rf:brick rf:brick rf:brick rf:brick rf:brick
rf:brick rf:brick rf:brick rf:brick rf:brick
"""

LAYOUTS["spin_coater"] = """
y=0
pl pl pl pl
A pl pl A
pl pl pl pl
pl pl pl pl
pl pl pl pl
y=1
cb A cb cb
cb cb cb cb
A . pt .
cb . . .
. . K .
y=2
. . vt .
. wa wa wa
. . . .
. . . .
. . . .
"""

LAYOUTS["develop_station"] = """
y=0
pl pl pl pl pl pl
A pl pl pl pl A
pl pl pl pl pl pl
pl pl pl pl pl pl
pl pl pl pl pl pl
y=1
cb cb A cb cb cb
cb tk tk tk tk cb
A . . . . A
. . . . . cb
. . K . . .
y=2
. vt vt vt vt .
. wa wa wa wa .
. . . . . .
. . . . . .
. . . . . .
"""

LAYOUTS["etch_station"] = """
y=0
pl:steel pl:steel pl:steel pl:steel pl:steel
A pl:steel pl:steel pl:steel A
pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel
y=1
sh:olive sh:olive A sh:olive sh:olive
sh:olive sh:olive sh:olive sh:olive sh:olive
A sh:olive sh:olive sh:olive A
wb wb K wb wb
y=2
sh:olive sh:olive sh:olive sh:olive sh:olive
sh:olive sh:olive sh:olive sh:olive gr
sh:olive sh:olive sh:olive sh:olive sh:olive
sh:olive wb wb wb sh:olive
y=3
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
rf:graphite rf:graphite vt rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
"""

LAYOUTS["strip_station"] = """
y=0
pl:olive pl:olive pl:olive pl:olive pl:olive
A pl:olive pl:olive pl:olive A
pl:olive pl:olive pl:olive pl:olive pl:olive
pl:olive pl:olive pl:olive pl:olive pl:olive
y=1
sh:graphite sh:graphite sh:graphite sh:graphite A
sh:graphite sh:graphite sh:graphite sh:graphite gr
A wb wb wb A
. . K . .
y=2
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
rf:graphite rf:graphite vt rf:graphite rf:graphite
rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite
. . . . .
"""

LAYOUTS["inspect_station"] = """
y=0
pl pl pl pl
A pl pl A
pl pl pl pl
pl pl pl pl
pl pl pl pl
y=1
cb A cb cb
cb cb cb cb
A . st .
cb . . .
. . K .
y=2
. . vt .
. sc cb .
. . so .
. . . .
. . . .
"""

LAYOUTS["mask_writer"] = """
y=0
pl pl pl pl pl
pl pl pl pl pl
A pl pl pl A
pl pl pl pl pl
y=1
cb cb cb cb cb
A cb cb cb A
cb cb cb cb cb
cb cb K cb cb
y=2
. cb wb cb .
. wb eb wb .
. cb wb cb .
. . . . .
y=3
. cb wb cb .
. wb eb wb .
. cb wb cb .
. . . . .
y=4
. rf:graphite rf:graphite rf:graphite .
. rf:graphite eb rf:graphite .
. rf:graphite rf:graphite rf:graphite .
. . . . .
"""

LAYOUTS["sputter_station"] = """
y=0
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
A pl:steel pl:steel pl:steel pl:steel pl:steel A
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
y=1
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
A sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite A
sh:graphite . . . . . sh:graphite
sh:graphite wb wb K wb wb sh:graphite
y=2
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite gr
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
sh:graphite . . . . . sh:graphite
sh:graphite wb wb wb wb wb sh:graphite
y=3
. rf:graphite rf:graphite rf:graphite rf:graphite rf:graphite .
. rf:graphite rf:graphite wb vt rf:graphite .
. rf:graphite wb tg wb rf:graphite .
. . . . . . .
. . . . . . .
"""

LAYOUTS["pellicle_station"] = """
y=0
pl pl pl pl
A pl pl A
pl pl pl pl
pl pl pl pl
pl pl pl pl
y=1
cb A cb cb
cb cb cb cb
A st . .
cb . . .
. . K .
y=2
. . . .
. cb sc .
. ph . .
. . . .
. . . .
"""

LAYOUTS["die_attacher"] = """
y=0
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
A pl:steel pl:steel pl:steel pl:steel A
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
y=1
cb cb A cb cb cb
cb cb cb cb cb cb
A . hp hp . cb
cb . . . . cb
. . . K . .
y=2
. . . . . .
. sc cb cb . .
. . bo bo . .
. . . . . .
. . . . . .
"""

LAYOUTS["wire_bonder"] = """
y=0
pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel
A pl:steel pl:steel pl:steel A
y=1
cb cb A cb cb
cb hp hp hp cb
A . . . cb
. . K . .
y=2
. . . . .
. bm bo bm .
. . . . .
. . . . .
"""

LAYOUTS["package_station"] = """
y=0
pl:olive pl:olive pl:olive pl:olive pl:olive pl:olive
pl:olive pl:olive pl:olive pl:olive pl:olive pl:olive
pl:olive pl:olive pl:olive pl:olive pl:olive pl:olive
pl:olive pl:olive pl:olive pl:olive pl:olive pl:olive
A pl:olive pl:olive pl:olive pl:olive A
y=1
cb:steel cb:steel A cb:steel cb:steel cb:steel
cb:steel cb:steel hp hp cb:steel cb:steel
wb . . . . wb
A . . . . cb:steel
. . K . . .
y=2
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
. ps ph ph ps .
. . . . . .
. . . . . .
. . . . . .
y=3
sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite sh:graphite
. ps ph ph ps .
. . . . . .
. . . . . .
. . . . . .
"""

LAYOUTS["tester"] = """
y=0
pl pl pl pl
A pl pl A
pl pl pl pl
pl pl pl pl
pl pl pl pl
y=1
cb A cb cb
cb st cb cb
A . . .
cb . . .
. . K .
y=2
. cb . .
. pb sc .
. . . .
. . . .
. . . .
"""

LAYOUTS["sorting_table"] = """
y=0
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
pl:steel pl:steel pl:steel pl:steel pl:steel pl:steel
A pl:steel pl:steel pl:steel pl:steel A
y=1
cb cb cb cb cb cb
cv cv cv cv cv A
A cv cv cv cv A
cv cv cv cv cv A
. . . K . .
y=2
. . . . . .
. . bm . . .
. . sn . . .
. . bm . . .
. . . . . .
"""

# 两个池子：保留的非旧池锚点（其它旧池方块弃用）
KEPT_ANCHORS = {
    "chemistry_pool": {(0, 0, 1), (4, 0, 1), (2, 0, 2), (2, 1, 0), (0, 1, 2)},
    "electrolysis_pool": {(0, 0, 1), (4, 0, 1), (2, 0, 2), (2, 1, 0), (0, 1, 2), (2, 2, 2)},
}

SPECIAL = {
    "fi": ("unit_operations:machine_fluid_port", 2, "FLUID_IN"),
    "fo": ("unit_operations:machine_fluid_port", 2, "FLUID_OUT"),
    "gp": ("unit_operations:machine_gas_port", 1, "GAS"),
}

NOTES = {
    "zone_refiner": "长条横向区熔炉：耐火砖基座与炉墙（cb:brick）+ 两层 7 格石英大窗（wq）+ 石墨炉冠（rf:graphite）与两个排气罩；中央熔区 = 坩埚（cr）。",
    "crystal_puller": "高塔直拉炉：石墨基座 + 石墨壳（sh:graphite）坩埚段 + 3×3 石英观察罩（y2–4）+ 5×5 炉肩（rf:graphite + 排气）+ 3×3 蓝窗提升腔（y6）+ 3×3 塔顶。",
    "chemistry_pool": "化学反应池：石墨基座 + 耐火砖池壁 + 两排反应槽（tk）+ 中央石墨隔墙；正面 = 蓝窗·液口·统一中控台·液口·蓝窗；后墙排气罩。旧池方块/旧核心/旧专用口已弃用。",
    "electrolysis_pool": "电解池：石墨基座 + 石墨壳池体 + 两排石墨电极（el）夹住电解液槽（tk）+ 东侧蓝窗/石英窗；顶部 gas_chamber 原位 + 排气罩。旧池方块/旧核心/旧专用口已弃用。",
    "arc_furnace": "电弧炉：耐火砖基座 + 石墨炉壳 + 3 格坩埚熔池 + 3 根石墨电极（el）+ 两层 5 格石英大窗 + 石墨炉冠（rf:graphite）+ 排气。",
    "wafer_saw": "开放式龙门划片机：奶油搪瓷基座与白柜；中间完全敞开，卡盘 = 载台（st）；上方龙门横梁（bm）跨过卡盘，中央刀头（bl）下探。",
    "polisher": "抛光机：白基座/柜；敞开工作区中央转盘（pt）；上方横梁（bm）+ 承载头（ca）压向转盘；右侧流体口原位。",
    "clean_station": "清洗湿台：白基座/柜 + 两格水槽（tk）+ 后墙顶一排排气罩（vt）；正面开放。",
    "furnace_station": "高温氧化炉：军绿基座 + 石墨封闭炉体 + 两层石英窗（正面 2 + 3，侧面 1）+ 石墨屋面 + 排气罩。",
    "spin_coater": "匀胶机：白基座/柜 + 敞开旋涂位的转盘（pt）+ 后上方黄光罩（wa ×3）+ 排气罩。",
    "develop_station": "显影湿台：白基座/柜 + 4 格显影槽（tk）+ 槽上方黄光罩（wa ×4）+ 后墙排气罩一排。",
    "etch_station": "蚀刻站：钢基座 + 石墨封闭等离子腔 + 正面两层蓝窗 + 石墨屋面 + 排气罩。",
    "strip_station": "去胶站：钢基座 + 石墨腔体 + 正面 3 格蓝窗 + 石墨屋面 + 排气罩。",
    "inspect_station": "检测站：白基座/柜 + 敞开位载台（st）+ 显微头（so）+ 后柜支撑 + 控制屏（sc）。",
    "mask_writer": "掩模写入机：白基座 + 全封闭白柜 + 中央 3×3 电子束塔（蓝窗 + 电子束柱 eb 叠到顶）+ 石墨顶盖。",
    "sputter_station": "溅射台：钢基座 + 石墨大真空腔（正面两层 5 格蓝窗）+ 顶部靶盘（tg）+ 排气。",
    "pellicle_station": "薄膜站：白基座/柜 + 敞开位载台（st）+ 压机头（ph）+ 控制屏（sc）。",
    "die_attacher": "贴片机：钢基座 + 柜 + 两格热台（hp）+ 两个键合/贴片头（bo）+ 控制屏（sc）。",
    "wire_bonder": "键合机：钢基座 + 柜 + 三格热台（hp）+ 龙门横梁（bm）+ 键合头（bo）。",
    "package_station": "塑封机：军绿基座 + 钢柜背墙 + 两格热台下模 + 两格压机头（ph）上模/主缸 + 两侧立柱（ps）+ 蓝窗；石墨后壁。",
    "tester": "测试机：白基座/柜 + 载台（st）+ 探针卡（pb）+ 控制屏（sc）。",
    "sorting_table": "分选机：钢基座 + 高护栏传送带（cv 5×3）+ 扫描头（sn）与前后横梁（bm）；东侧三个出料口原位。",
    "magnetic_press": "磁场取向压机（2026-12-26 第四代）：钢基座 + 石墨重型壳 + 蓝玻璃观察窗 + 中央压机头（ph）+ 石墨屋面 / 排气罩 / 铜母排（bb）取向线圈顶；无 CORE，端口与中控台原位。",
}

# ═══════════════════════════════════════════════════════════════════════════
# 构建 / 渲染
# ═══════════════════════════════════════════════════════════════════════════
ANCHOR_PORT_ROLES = {"ITEM_IN", "ITEM_OUT", "FE", "STRESS", "FLUID_IN", "FLUID_OUT", "GAS", "HEAT"}


def is_kept_anchor(e):
    """v4 里保留为 A 的格：端口/特殊方块（保留），CORE 与 CONTROLLER 不保留。"""
    if e[2] in ("AIR", "IGNORED"):
        return False
    if e[2] in ("CORE", "CONTROLLER"):
        return False
    if e[2] in ANCHOR_PORT_ROLES:
        return True
    sid = A.short_id(e[0])
    if sid.startswith("machine_g") or sid.startswith("machine_console"):
        return False
    return True


def parse_grid(text):
    layers, cur = [], None
    for raw in text.strip("\n").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("y="):
            cur = []
            layers.append(cur)
            continue
        cur.append(line.split())
    return layers


def remap_finish(g, base_key, finish):
    if finish is None or finish == base_key:
        return g
    bp = PAL[base_key]
    inv = {v: k for k, v in bp.items()}
    out = [row[:] for row in g]
    for y in range(16):
        for x in range(16):
            c = g[y][x]
            if c not in inv:
                continue
            role = inv[c]
            if finish == "brick":
                off = 4 if (y // 4) % 2 else 0
                if y % 4 == 3 or (x + off) % 8 == 0:
                    out[y][x] = BRICKP["e"]
                elif role in ("l", "h") or y % 4 == 0:
                    out[y][x] = BRICKP["l"]
                elif role in ("d", "e"):
                    out[y][x] = BRICKP["d"]
                else:
                    out[y][x] = BRICKP["m"]
            else:
                out[y][x] = PAL[finish][role]
    return out


MODEL_NAMES = {}


def ensure_model(pid, finish):
    key = (pid, finish)
    if key in MODEL_NAMES:
        return MODEL_NAMES[key]
    base = BASE_FACES[pid]
    fb = FIN_BASE_PID.get(pid)
    if finish is not None and fb is not None:
        faces = {f: remap_finish(g, fb, finish) for f, g in base.items()}
        name = "v4_%s_%s" % (pid, finish)
    else:
        faces = base
        name = "v4_" + pid
    texs = {}
    model_faces = {}
    for f, g in faces.items():
        im = PV2.to_im(g)
        tname = "%s_%s" % (name, f)
        im.save(os.path.join(POOLTEX, tname + ".png"))
        texs[tname] = "unit_operations:block/" + tname
        model_faces[f] = {"texture": "#" + tname}
    A.MODEL_CACHE[(name, "clean")] = {
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": model_faces}],
        "textures": texs, "_file": name + ".json"}
    MODEL_NAMES[key] = name
    return name


def ensure_console():
    if "console" in MODEL_NAMES:
        return MODEL_NAMES["console"]
    name = "v4_console"
    texs = {}
    mf = {}
    for f, g in CONSOLE_FACES.items():
        im = PV2.to_im(g)
        tname = "v4_console_%s" % f
        im.save(os.path.join(POOLTEX, tname + ".png"))
        texs[tname] = "unit_operations:block/" + tname
        mf[f] = {"texture": "#" + tname}
    A.MODEL_CACHE[(name, "clean")] = {
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": mf}],
        "textures": texs, "_file": name + ".json"}
    MODEL_NAMES["console"] = name
    return name


def build_after(spec, text):
    mid = spec["id"]
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    layers = parse_grid(text)
    assert len(layers) == sy and all(len(l) == sz for l in layers), mid
    for y, layer in enumerate(layers):
        for z, row in enumerate(layer):
            assert len(row) == sx, "%s y=%d z=%d %d!=%d" % (mid, y, z, len(row), sx)
    cur = copy.deepcopy(spec)
    cells = cur["cells_flat"]
    info = [None] * len(cells)
    kept = KEPT_ANCHORS.get(mid)
    for y in range(sy):
        for z in range(sz):
            for x in range(sx):
                i = (y * sz + z) * sx + x
                e = cells[i]
                tok = layers[y][z][x]
                if kept is None:
                    must = is_kept_anchor(e)
                else:
                    must = (x, y, z) in kept
                    if e[2] not in ("AIR", "IGNORED") and not must and is_kept_anchor(e):
                        # 池子：除 KEPT 外的旧池方块弃用 → 不能是 A
                        pass
                if tok == "A":
                    if not must:
                        raise RuntimeError("%s (%d,%d,%d) 不是保留 anchor 却写了 A（%s %s）"
                                           % (mid, x, y, z, e[2], e[0]))
                    continue
                if must:
                    raise RuntimeError("%s (%d,%d,%d) 是保留 anchor（%s %s）必须写 A，却写 %r"
                                       % (mid, x, y, z, e[2], e[0], tok))
                if tok == ".":
                    cells[i] = ("minecraft:air", -1, "AIR", ["minecraft:air"])
                elif tok == "K":
                    nm = ensure_console()
                    cells[i] = ("unit_operations:" + nm, 2, "CONTROLLER", ["unit_operations:" + nm])
                elif tok in SPECIAL:
                    bid, facing, role = SPECIAL[tok]
                    cells[i] = (bid, facing, role, [bid])
                else:
                    base, _, fin = tok.partition(":")
                    if base not in TOK:
                        raise RuntimeError("%s (%d,%d,%d) 未知 token %r" % (mid, x, y, z, tok))
                    pid = TOK[base]
                    fin2 = fin if fin else None
                    nm = ensure_model(pid, fin2)
                    role = "GLASS" if pid in ("win_blue", "win_amber", "win_quartz") else "SHELL"
                    cells[i] = ("unit_operations:" + nm, -1, role, ["unit_operations:" + nm])
                    info[i] = (pid, fin2)
    cur["source"] = "v4-proposal"
    return cur, info


def check_connectivity(spec):
    """全实体 6 邻连通性：返回离地（未连到 y=0）的格数。"""
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    cells = spec["cells_flat"]
    def solid(x, y, z):
        return cells[(y * sz + z) * sx + x][2] not in ("AIR", "IGNORED")
    seen = set()
    stack = []
    for z in range(sz):
        for x in range(sx):
            if solid(x, 0, z):
                seen.add((x, 0, z)); stack.append((x, 0, z))
    while stack:
        x, y, z = stack.pop()
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            nx, ny, nz = x + dx, y + dy, z + dz
            if 0 <= nx < sx and 0 <= ny < sy and 0 <= nz < sz and (nx, ny, nz) not in seen and solid(nx, ny, nz):
                seen.add((nx, ny, nz)); stack.append((nx, ny, nz))
    total = sum(1 for y in range(sy) for z in range(sz) for x in range(sx) if solid(x, y, z))
    return total - len(seen), total


def b64jpeg(im, q=84):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(VIEWDIR, exist_ok=True)
    os.makedirs(POOLTEX, exist_ok=True)

    specs = A.parse_library() + [A.parse_pilot()]
    before = {s["id"]: s for s in specs}

    # 1) before 渲染（原 TEX / 原模型）
    before_imgs = {}
    for mid, sp in before.items():
        if mid == "magnetic_press":
            continue
        im = A.render_machine(sp, az=45.0, el=26.0, W=440)
        before_imgs[mid] = b64jpeg(im)

    # 2) 贴图池：src 贴图 + v4 贴图
    for fn in os.listdir(SRC_TEX):
        if fn.endswith(".png"):
            shutil.copyfile(os.path.join(SRC_TEX, fn), os.path.join(POOLTEX, fn))
    A.TEX = POOLTEX
    A.TEX_CACHE = {}

    # 3) build after specs
    after = {}
    infos = {}
    for mid, sp in before.items():
        if mid == "magnetic_press":
            after[mid] = copy.deepcopy(sp)
            infos[mid] = None
            continue
        after[mid], infos[mid] = build_after(sp, LAYOUTS[mid])
    for mid, sp in after.items():
        if mid == "magnetic_press":
            continue
        off, tot = check_connectivity(sp)
        if off:
            print("WARN 未连地:", mid, off, "/", tot)

    # 3.5) 连纹（纹理合并）：相邻同件（同 part + 同饰面）的共边去掉描边/压边
    conn_cnt = 0
    for mid, sp in after.items():
        if mid == "magnetic_press":
            continue
        info = infos[mid]
        cells = sp["cells_flat"]
        for i, inf in enumerate(info):
            if inf is None:
                continue
            pid, fin = inf
            if not any((pid, f) in CONN for f in FACES):
                continue
            masks = {f: face_mask(sp, i, f, info, pid, fin) for f in FACES}
            if not any(masks.values()):
                continue
            name = "v4c_%s_%d" % (mid, i)
            texs = {}
            mf = {}
            for f in FACES:
                fn = CONN.get((pid, f))
                grid = fn(masks[f], fin) if fn is not None else finished_face(pid, fin, f)
                im = PV2.to_im(grid)
                tname = "%s_%s" % (name, f)
                im.save(os.path.join(POOLTEX, tname + ".png"))
                texs[tname] = "unit_operations:block/" + tname
                mf[f] = {"texture": "#" + tname}
            A.MODEL_CACHE[(name, "clean")] = {
                "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": mf}],
                "textures": texs, "_file": name + ".json"}
            old = cells[i]
            cells[i] = ("unit_operations:" + name, old[1], old[2], ["unit_operations:" + name])
            conn_cnt += 1
    print("conn models:", conn_cnt)

    # 4) after 渲染
    after_imgs = {}
    for mid, sp in after.items():
        if mid == "magnetic_press":
            continue
        im = A.render_machine(sp, az=45.0, el=26.0, W=440)
        after_imgs[mid] = b64jpeg(im)
        im.save(os.path.join(VIEWDIR, mid + ".png"))
        print("render", mid)

    # 5) HTML
    order = ["zone_refiner", "crystal_puller", "chemistry_pool", "electrolysis_pool", "arc_furnace",
             "wafer_saw", "polisher", "clean_station", "furnace_station", "spin_coater",
             "develop_station", "etch_station", "strip_station", "inspect_station", "mask_writer",
             "sputter_station", "pellicle_station", "die_attacher", "wire_bonder", "package_station",
             "tester", "sorting_table", "magnetic_press"]
    names = {
        "zone_refiner": "区域熔炼炉", "crystal_puller": "直拉单晶炉", "chemistry_pool": "化学反应池",
        "electrolysis_pool": "电解池", "arc_furnace": "电弧炉", "wafer_saw": "划片机", "polisher": "抛光机",
        "clean_station": "清洗站", "furnace_station": "高温氧化炉", "spin_coater": "匀胶机",
        "develop_station": "显影站", "etch_station": "蚀刻站", "strip_station": "去胶站",
        "inspect_station": "检测站", "mask_writer": "掩模写入机", "sputter_station": "溅射台",
        "pellicle_station": "薄膜站", "die_attacher": "贴片机", "wire_bonder": "键合机",
        "package_station": "塑封机", "tester": "测试机", "sorting_table": "分选机",
        "magnetic_press": "磁场取向压机",
    }
    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0;font-size:17px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:16px 0;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:12px;padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.imgs{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--line)}
.imgs .col{padding:10px 12px 12px}
.imgs .col+.col{border-left:1px solid var(--line)}
.imgs .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.imgs img{width:100%;display:block;border-radius:8px;background:#16181d}
.body{padding:12px 16px 14px}
.note{color:var(--tx)}
@media(max-width:760px){.imgs{grid-template-columns:1fr}.imgs .col+.col{border-left:none;border-top:1px solid var(--line)}}
"""
    out = ["<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           "<title>工法 · 第四代 · 23 台机器新样貌</title><style>%s</style></head><body>" % css,
           "<header><div class='wrap'><h1>机械动力：工法 · 第四代（新开一系）· 23 台机器新样貌</h1>"
           "<div class='sub'>2026-12-24 · B 方向（1970s 搪瓷）· 24 通用件方块 + 8 功能头 + 统一中控台"
           " · 尺寸 / 端口位置原样保留 · 只读预览（未动 src / 未构建）</div></div></header>",
           "<div class='wrap'>",
           "<h2>一、这版怎么做的</h2><div class='principles'>"
           "<div class='pr'><b>整块方块拼</b>：全部用第四代 24 通用件（整块 16³ 方块）+ 8 功能头（刀头/键合头/承载头/显微头/电子束柱/探针卡/扫描头/靶盘）+ 统一中控台。</div>"
           "<div class='pr'><b>多样性按功能分族</b>：熔炉 = 耐火砖 + 石墨 + 石英窗；池子 = 石墨 + 耐火砖 + 槽/电极；洁净工位 = 奶油搪瓷 + 钢；后道/腔体 = 钢 + 石墨壳 + 蓝窗。</div>"
           "<div class='pr'><b>开放 / 封闭各得其所</b>：划片/抛光/清洗/显影/匀胶/检测/测试/贴片/键合/分选 = 敞开（留空气格）；蚀刻/去胶/氧化炉/溅射/掩模写入 = 封闭腔体 + 大玻璃窗。</div>"
           "<div class='pr'><b>旧核心不再出现</b>：工艺核心位改由功能件承担（载台/转盘/热台/槽/电极/坩埚/压机头/传送带/功能头）；端口、热源、收集室、中控台位置与朝向原样。</div>"
           "<div class='pr'><b>纹理合并（连纹）</b>：同件相邻（同部件 + 同饰面）的共边自动去掉描边/压边，"
           "像 Create 机壳一样拼成一整片（基座/柜体/壳/屋面/立柱/梁/窗/排气罩/通风栅/护罩/槽/电极/传送带/母排/压机头）。</div>"
           "</div>",
           "<h2>二、逐台（现状 → 第四代）</h2>"]
    for mid in order:
        if mid == "magnetic_press":
            out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s · 保留现状</span></div>"
                       "<div class='body'><div class='note'>%s</div></div></div>"
                       % (names[mid], mid, NOTES[mid]))
            continue
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span></div>"
                   "<div class='imgs'><div class='col'><div class='lab'>现状（当前部署 jar · 第二代通用件）</div>"
                   "<img src='data:image/jpeg;base64,%s'></div>"
                   "<div class='col'><div class='lab'>第四代（新宗样貌）</div>"
                   "<img src='data:image/jpeg;base64,%s'></div></div>"
                   "<div class='body'><div class='note'>%s</div></div></div>"
                   % (names[mid], mid, before_imgs[mid], after_imgs[mid], NOTES[mid]))
    out.append("</div></body></html>")
    html = "\n".join(out)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote html", len(html))

    # plan
    L = ["# 第四代 · 23 台机器新样貌 · 层图清单\n",
         "生成：2026-12-24。只写预览目录；未动 src / 未构建 / 未部署。\n",
         "## 口径\n",
         "- 24 通用件方块 + 8 功能头 + 统一中控台；饰面 `:brick :olive :steel :graphite :cream`（结构件）。",
         "- 尺寸 = 现状；端口 / 热源 / gas_chamber / 中控台 位置与朝向 = 现状（锚点逐格校验）。",
         "- 旧 23 核心方块不出现在第四代层图（原位由功能件承担）。",
         "- 两个池子沿用 v3 弃用旧池方块的方案（fi/fo/gp 为标准流体/气体口）。",
         "- 磁压机保留现状。\n"]
    for mid in order:
        L.append("### %s `%s`\n" % (names[mid], mid))
        L.append("- %s" % NOTES[mid])
        if mid in LAYOUTS:
            L.append("```")
            L.append(LAYOUTS[mid].strip("\n"))
            L.append("```")
        L.append("")
    open(os.path.join(OUT, "_plan.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("wrote plan")


if __name__ == "__main__":
    main()
