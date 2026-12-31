#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/终局奇观GUI-20261228/_work/molecular_reassembler/gen.py
W2 分子重组仪（molecular_reassembler）· 终局奇观六机 GUI 设计稿 · 确定性生成器

口径：沿用「机器GUI定制-20261226 · 1970s 搪瓷仪表盘」+ 本轮 BRIEF：
  · 独立双框：机器 UI 面板 (uw=208, 高 134, 饰面 cream) + 缝 10 + 原版物品栏 176×96；
    UI + 缝 + 物品栏 = 240；画布用 G.build_canvas（含四周 PAD 8 / JEI 占位）→ 392×256。
  · 纯像素 ops（r / t / p / a）：无渐变、无模糊、无外链、无贴图。
  · 只 import 工具/gen_machine_gui_preview.py 的原语与色板 + 工具/v4_textures_v5.py 取色；
    不改它、不调用它的 main()、不复用它的 23 台 DATA/DESIGN/panel_*。
  · 本机定制：人工下界之星主路线（掺钕激光玻璃棒 + 钨锭 + H₂ 2000 mB + Ar 1000 mB）
    + 点石成金 / 铱兜底 两档静态切换；签名仪表窗 = 星辉谐振频谱（16 柱 + 共振峰 1064 nm）。

跑法：python 预览/终局奇观GUI-20261228/_work/molecular_reassembler/gen.py
输出：同目录 panel.json（自检不过则抛 SystemExit(1)，不落盘）。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
sys.dont_write_bytecode = True

import v4_textures_v5 as TEX  # noqa: E402  ← 色板唯一来源
import gen_machine_gui_preview as G  # noqa: E402  ← 原语 / 通用面板部件

OUT_PATH = os.path.join(HERE, "panel.json")

# ═══════════════════════════════════════════════════════════════════════════
# 本机元数据 / 配方（数值来源：memory/mc-unit-operations-bedrock-alloy-design.md §配方链、
# 预览/终局材料与奇观-20261228/index.html 的 I · 分子重组仪 三张配方卡）
# ═══════════════════════════════════════════════════════════════════════════
META = {
    "id": "molecular_reassembler",
    "no": 2,
    "code": "W2",
    "zh": "分子重组仪",
    "en": "Molecular Reassembler",
    "tag": "搪瓷祭坛",
    "fin": "cream",
    "power": "hybrid",
    "uw": 208,
}
UW = META["uw"]
PANEL_H = G.PANEL_H  # 134

# 三档配方（面板底部 3 个静态档位；主读数展示第 0 档「星核重组」）
RECIPES = [
    {
        "key": "star", "tab": "星核重组", "rid": "reassemble_artificial_star",
        "product": "人工下界之星",
        "items_in": [("玻棒", 1, "掺钕激光玻璃棒 laser_glass_rod / nd_laser_rod"),
                     ("钨锭", 2, "钨锭 unit_operations:tungsten_ingot")],
        "item_out": ("星", 1, "人工下界之星 artificial_nether_star"),
        "gases": [("H₂", 2000), ("Ar", 1000)],
        "fluids": [],
        "ticks": 600, "sec": 30, "fe": 480000, "fe_per_tick": 800, "su": 128, "heat": True,
    },
    {
        "key": "gold", "tab": "点石成金", "rid": "reassemble_gold",
        "product": "金锭",
        "items_in": [("深板岩", 32, "minecraft:deepslate")],
        "item_out": ("金锭", 1, "minecraft:gold_ingot"),
        "gases": [],
        "fluids": [("虚空星馏分", 100), ("虚空息馏分", 100)],
        "ticks": 240, "sec": 12, "fe": 120000, "fe_per_tick": 500, "su": 96, "heat": True,
    },
    {
        "key": "iridium", "tab": "铱兜底", "rid": "reassemble_iridium",
        "product": "铱锭（元素重组·铱，高代价兜底）",
        "items_in": [("深板岩", 64, "minecraft:deepslate")],
        "item_out": ("铱锭", 1, "unit_operations:iridium_ingot"),
        "gases": [],
        "fluids": [("虚空星馏分", 1000), ("虚空息馏分", 1000)],
        "ticks": 800, "sec": 40, "fe": 800000, "fe_per_tick": 1000, "su": 128, "heat": True,
    },
]
ACTIVE = 0

# 示例画面：运行到 64% 时高亮「输出满」——进度冻结在 384/600 刻，取出产物后继续
CUR = {
    "progress_ticks": 384, "total_ticks": 600,
    "fe": 384000, "fe_max": 480000, "fe_per_tick": 800,
    "su": 128, "su_need": 128,
    "h2": 2000, "h2_cap": 4000, "ar": 1000, "ar_cap": 4000,
    "exc": 82,          # 场环励磁 %
    "focus_pct": 74,    # 透镜聚焦 %
    "focus_nm": 1064,   # 共振峰波长 nm
    "temp_c": 1240,     # 腔温 °C（高温阈值已满足）
    "temp_pct": 86,     # 腔温条填充
    "chips": [("缺电", False), ("缺应力", False), ("缺热", False), ("缺料", False),
              ("缺气", False), ("输出满", True), ("结构未成型", False)],
    "state": "paused",
    "status": "暂停 · 输出满 · 进度冻结",
    "hint": "取出产物后从 64% 继续",
}

# ═══════════════════════════════════════════════════════════════════════════
# 色板（全部取自 G / v4_textures_v5；点缀色来源写在 design.md）
# ═══════════════════════════════════════════════════════════════════════════
FIN = G.FIN["cream"]           # e #93896f d #9f947b m #d3c8aa k #ded3b5 l #e7dcbd h #eee7c9
SCR, HOT, LASER, CYAN = G.SCR, G.HOT, G.LASER, G.CYAN
BRASS, COPPER = G.BRASS, G.COPPER
GRAPHITE, GBLUE = G.GRAPHITE, G.GBLUE
INK, INK_SUB, CREAM_HI, ALARM = G.INK, G.INK_SUB, G.CREAM_HI, G.ALARM
POWER = G.POWER

# 本机点缀色（整机设计稿 ROUND6 主色表 + UnitOperationsSelfTest.FLUID_MAIN）
PL_O, PL_U, PL_V = "#5b34c4", "#8a5ce8", "#bd9cee"  # 星辉紫（mfr 场槽 / mfc·mct 芯柱晶冠）
SG_B, SG_G = BRASS["l"], BRASS["h"]                  # 星金 #d6a75c / #ecc883（= brass 色阶 l/h）
MG_Z = "#ee5cb4"                                      # 星洋红（mrh 2×2 状态灯）
H2_BODY, H2_HI = "#bac3c4", "#e4ebec"                 # 氢（FLUID_MAIN hydrogen 0xBAC3C4）
AR_BODY, AR_HI = "#b69cff", "#dfd2ff"                 # 氩（FLUID_MAIN argon 0xB69CFF）
ACCENTS = {PL_O, PL_U, PL_V, SG_B, SG_G, MG_Z, H2_BODY, H2_HI, AR_BODY, AR_HI}

# ═══════════════════════════════════════════════════════════════════════════
# 区划坐标（机器 UI 面板本地坐标，0..uw × 0..134）
# ═══════════════════════════════════════════════════════════════════════════
X0 = 7
COL_W = 114                                # 左列宽（x 7..121）
WIN = (127, 23, 74, 70)                    # 签名仪表窗：inner (130,26,68,64) → 底 89
SLOT_IN = [(7, 30), (25, 30)]              # 输入 2（玻棒 / 钨锭）
SLOT_OUT = [(53, 30)]                      # 输出 1（人工下界之星）
SLOT_SIZE = 18
TANK_H2 = (87, 31, 12, 28)                 # H₂ 罐
TANK_AR = (107, 31, 12, 28)                # Ar 罐
BAR_FE = (7, 66, 114, 6)
BAR_SU = (7, 73, 114, 6)
BAR_PR = (7, 80, 114, 6)
PORT_Y = 89
PORTS = [("IN", SCR["G"], 7), ("OUT", SCR["A"], 21), ("GAS", CYAN["c"], 38),
         ("FE", POWER["fe"], 55), ("STRESS", COPPER["l"], 69), ("K", BRASS["l"], 94)]
STATUS_Y = 96
CHIPS_Y = 106
BTN_Y = 116
BTN_H = 13
SPECTRUM = [3, 5, 4, 7, 6, 9, 8, 12, 16, 21, 15, 10, 7, 5, 4, 2]   # 16 根频谱柱（静态基线 / 动画基线）
PEAK_IDX = 9                                                        # 共振峰 1064 nm

# 动画（预计算帧叠加，整画布坐标；见 _shared/ANIM.md）—— 静态 canvas.ops 不动
ANIM_FPS = 8
ANIM_FRAMES = 24                 # 24 / 8 fps = 3.0 s 无缝循环
ANIM_PERIOD = 24
PEAK_MAX_H = 21                  # 峰顶最高 21px → 峰标 y=66-21-3=42 仍在玻璃内屏 (42..67) 内
STATIC_OPS_LEN = 2203            # 静态 canvas.ops 锁（加动画前后必须一致）
STATIC_OPS_SHA = "9de776da62dc2bfd50c40ecd1cccc200557966a1aef87860e3f6cb031fac7d9b"

# 状态补丁（ANIM_R2 · 整画布坐标 = 面板本地坐标 + UI 偏移）
#   running：状态行 → 绿 LED + 「运行中 · 星核重组」+ 右提示「谐振腔在线 · 场环锁定」；chips 全部暗牌；启动按钮 LED 保持绿
#   stopped：状态行 → 琥珀 LED + 静态停机示例「暂停 · 输出满 · 进度冻结」+ 原提示；输出满 chip 亮红；启动按钮 LED 熄灭
STATE_TEXT_RUN = "运行中 · 星核重组"
STATE_HINT_RUN = "谐振腔在线 · 场环锁定"
PATCH_STATUS = (5, 95, 198, 9)    # 面板本地坐标：状态行整区覆盖
PATCH_CHIPS = (5, 105, 198, 9)    # chips 整区覆盖
PATCH_RUNLED = (142, 120, 5, 5)   # 启动按钮 LED 位（3×3 + 1px 周边）
PATCH_LED_OFF = (143, 121, 3, 3)  # 熄灭后的暗 LED 槽

# 底部档位/按钮（静态示意）
TABS = [
    ("星核重组", 7, 46, "active"),
    ("点石成金", 56, 42, "idle"),
    ("铱兜底", 101, 36, "idle"),
]
BTNS = [("启动", 140, 28, "led"), ("复位", 171, 28, "plain")]


# ═══════════════════════════════════════════════════════════════════════════
# 绘制
# ═══════════════════════════════════════════════════════════════════════════
def draw_header(k):
    G.plate(k, 5, 4, UW - 10, 17, FIN["l"], FIN["e"], FIN["h"], FIN["d"], cut=2)
    # 编号铭牌（黄铜）
    G.plate(k, 8, 6, 17, 13, BRASS["l"], BRASS["e"], BRASS["h"], BRASS["m"], cut=1)
    k.t(16.5, 8, META["code"], INK, 7, "c", bold=True, mono=True)
    # 中文名 + 英文副标 + 本机昵称
    k.t(29, 5, META["zh"], INK, 9, "l", bold=True)
    ex = 29 + G.tw(META["zh"], 9) + 3
    k.t(ex, 10, META["en"].upper(), INK_SUB, 5, "l", mono=True)
    k.t(162, 10, META["tag"], INK_SUB, 5, "r")
    # 混合动力徽标（FE + 应力 · 紫 #8a6fc8）
    G.draw_power_badge(k, UW - 8 - 36, 6, 36, 13, META["power"])


def draw_slots_and_gas(k):
    G.group_label(k, 7, 23, "输入 2 · 只读", "cream")
    G.group_label(k, 53, 23, "输出 1 · 只读", "cream")
    # 输入：掺钕激光玻璃棒 ×1、钨锭 ×2
    G.draw_slot(k, SLOT_IN[0][0], SLOT_IN[0][1], "used", "玻棒", fin_name="cream")
    G.draw_slot(k, SLOT_IN[1][0], SLOT_IN[1][1], "used", "钨锭", fin_name="cream")
    G.arrow_right(k, 44, 35, INK_SUB)
    # 输出：人工下界之星 ×1（示例：输出满）
    G.draw_slot(k, SLOT_OUT[0][0], SLOT_OUT[0][1], "out", "星", fin_name="cream")
    # 双气体罐（GAS 单口双气配气歧管：H₂ / Ar）
    k.t(93, 23, "H₂", INK, 5, "c", bold=True)
    k.t(113, 23, "Ar", INK, 5, "c", bold=True)
    tx, ty, tw_, th = TANK_H2
    G.tank_v(k, tx, ty, tw_, th, round(100.0 * CUR["h2"] / CUR["h2_cap"]), H2_BODY, H2_HI)
    tx, ty, tw_, th = TANK_AR
    G.tank_v(k, tx, ty, tw_, th, round(100.0 * CUR["ar"] / CUR["ar_cap"]), AR_BODY, AR_HI)
    k.t(93, 61, "%dmB" % CUR["h2"], INK_SUB, 4, "c", mono=True)
    k.t(113, 61, "%dmB" % CUR["ar"], INK_SUB, 4, "c", mono=True)


def draw_bars(k):
    rec = RECIPES[ACTIVE]
    p_fe = round(100.0 * CUR["fe"] / CUR["fe_max"])
    p_pr = round(100.0 * CUR["progress_ticks"] / CUR["total_ticks"])
    G.slim_bar(k, *BAR_FE, "FE {:,} / {:,}".format(CUR["fe"], CUR["fe_max"]),
               "%d FE/t" % CUR["fe_per_tick"], p_fe, POWER["fe"], GBLUE["l"])
    G.slim_bar(k, *BAR_SU, "应力 %d SU" % CUR["su"], "满足 100%", 100, COPPER["l"], COPPER["h"])
    G.slim_bar(k, *BAR_PR, "进度 第 %d / %d 刻" % (CUR["progress_ticks"], CUR["total_ticks"]),
               "%d%%" % p_pr, p_pr, SCR["G"], LASER["G"])
    return rec


def draw_ports(k):
    for name, col, x in PORTS:
        k.r(x, PORT_Y, 4, 4, INK)
        k.r(x + 1, PORT_Y + 1, 2, 2, col)
        k.t(x + 5, PORT_Y - 1, name, INK_SUB, 4.5, "l", bold=True, mono=True)
    k.t(121, PORT_Y - 1, "端口", INK_SUB, 4.5, "r")


def draw_window(k):
    """签名仪表窗：星辉谐振频谱 / 能级窗。"""
    ix, iy, iw, ih = G.window(k, *WIN)      # inner (130, 26, 68, 64) → 底 89
    # 标题行：中文题 + 能级读数 + 星洋红 4×4 谐振锁定灯
    k.t(ix + 1, iy + 1, "星辉谐振频谱", SCR["A"], 5, "l", bold=True)
    k.r(ix + iw - 4, iy + 1, 4, 4, INK)
    k.r(ix + iw - 3, iy + 2, 2, 2, MG_Z)
    k.t(ix + iw - 6, iy + 1, "能级 n=3→1", PL_V, 4.5, "r")
    # 频谱玻璃屏：G.glass（SCR T 框 + SCR S 底）
    G.glass(k, ix, iy + 7, iw, 28)          # 33..60；内屏 131..196 × 34..59
    y0 = iy + 32                            # 基线 y=58
    k.r(ix + 2, y0 - 11, iw - 4, 1, SCR["T"])          # 50% 刻度虚参考线
    k.r(ix + 2, y0, iw - 4, 1, GRAPHITE["l"])          # 基线
    for i, hgt in enumerate(SPECTRUM):
        bx = ix + 2 + i * 4
        if i == PEAK_IDX:
            k.r(bx, y0 - hgt, 3, hgt, PL_V)
            k.r(bx, y0 - 2, 3, 2, PL_U)
            k.r(bx - 1, y0 - hgt, 5, 1, SG_B)          # 共振峰星金帽
            k.r(bx + 1, y0 - hgt - 3, 1, 3, SG_B)      # 峰标
        else:
            k.r(bx, y0 - hgt, 3, hgt, PL_V if hgt >= 12 else PL_U)
            if hgt < 12:
                k.r(bx, y0 - hgt, 3, 1, PL_V)
            elif i in (PEAK_IDX - 1, PEAK_IDX + 1):
                k.r(bx, y0 - 2, 3, 2, PL_U)
    # 频谱刻度说明（玻璃屏下方一行）
    k.t(ix + 1, 61, "800–1200nm", GRAPHITE["l"], 4, "l", mono=True)
    k.t(ix + iw - 1, 61, "共振峰 1064nm", SG_B, 4, "r", bold=True)
    # 三条窗内读数条
    G.slim_bar(k, ix + 1, 66, iw - 2, 7, "场环励磁", "%d%%" % CUR["exc"], CUR["exc"], PL_U, PL_V)
    G.slim_bar(k, ix + 1, 74, iw - 2, 7, "透镜聚焦", "1 064nm", CUR["focus_pct"],
               BRASS["m"], SG_B)
    G.slim_bar(k, ix + 1, 82, iw - 2, 7, "高温·腔温", "1 240°C", CUR["temp_pct"],
               HOT["2"], HOT["4"])


def draw_status(k):
    led = (SCR["G"], LASER["G"]) if CUR["state"] == "running" else (SCR["A"], HOT["4"])
    k.r(7, STATUS_Y, 5, 5, INK)
    k.r(8, STATUS_Y + 1, 3, 3, led[0])
    k.r(8, STATUS_Y + 1, 3, 1, led[1])
    k.t(16, STATUS_Y, CUR["status"], INK, 6, "l", bold=True)
    k.t(UW - 7, STATUS_Y + 1, CUR["hint"], INK_SUB, 5, "r")


def draw_chips(k):
    G.draw_chips(k, {"id": META["id"], "chips": [{"txt": t, "on": on} for t, on in CUR["chips"]]},
                 {"fin": META["fin"]}, UW)


def draw_buttons(k):
    # 配方档位 3 档（当前 ▶ 星核重组 黄铜底）+ 启动 / 复位
    for label, x, w, mode in TABS:
        if mode == "active":
            G.plate(k, x, BTN_Y, w, BTN_H, BRASS["l"], COPPER["d"], BRASS["h"], BRASS["m"], cut=1)
            G.px_poly(k, [(x + 5, BTN_Y + 3.5), (x + 10, BTN_Y + 6.5), (x + 5, BTN_Y + 9.5)], INK)
            k.t(x + 14, BTN_Y + 4, label, INK, 6, "l", bold=True)
        else:
            G.plate(k, x, BTN_Y, w, BTN_H, FIN["l"], FIN["e"], FIN["h"], FIN["d"], cut=1)
            k.t(x + w / 2.0, BTN_Y + 4, label, INK, 6, "c", bold=False)
    for label, x, w, mode in BTNS:
        G.plate(k, x, BTN_Y, w, BTN_H, FIN["l"], FIN["e"], FIN["h"], FIN["d"], cut=1)
        if mode == "led":
            k.r(x + 3, BTN_Y + 5, 3, 3, SCR["G"])
            k.r(x + 3, BTN_Y + 5, 3, 1, LASER["G"])
            k.t(x + 8, BTN_Y + 4, label, INK, 6, "l", bold=True)
        else:
            k.t(x + w / 2.0, BTN_Y + 4, label, INK, 6, "c", bold=False)


def build_ui():
    k = G.Kit(UW, PANEL_H)
    # 面板搪瓷底板（cream）+ 左侧 2px 混合动力强调条
    G.plate(k, 0, 0, UW, PANEL_H, FIN["k"], FIN["e"], FIN["h"], FIN["d"], cut=3)
    k.r(3, G.BODY_Y, 2, PANEL_H - 30, POWER[META["power"]])
    draw_header(k)
    draw_slots_and_gas(k)
    draw_bars(k)
    draw_ports(k)
    draw_window(k)
    draw_status(k)
    draw_chips(k)
    draw_buttons(k)
    return k


def regions():
    return [
        {"n": 1, "x": 5, "y": 4, "w": UW - 10, "h": 17,
         "label": "标题铭牌：黄铜 W2 编号 + 分子重组仪 + MOLECULAR REASSEMBLER + 昵称「搪瓷祭坛」+ 右上混合动力徽标（FE+应力 紫 #8a6fc8）+ 左侧 2px 动力条"},
        {"n": 2, "x": 7, "y": 23, "w": 80, "h": 25,
         "label": "只读槽位井：输入 2（掺钕激光玻璃棒 / 钨锭）+ 输出 1（人工下界之星，示例高亮输出满）；18×18 搪瓷槽暗口"},
        {"n": 3, "x": 86, "y": 23, "w": 36, "h": 42,
         "label": "双气体罐（GAS 单口双气配气歧管）：H₂ 2000 mB（50%）/ Ar 1000 mB（25%），分别标注"},
        {"n": 4, "x": 7, "y": 66, "w": 114, "h": 21,
         "label": "读数条：FE 384,000 / 480,000 · 800 FE/t（80%）/ 应力 128 SU（满足 100%）/ 进度 第 384 / 600 刻（64%）"},
        {"n": 5, "x": 7, "y": 87, "w": 114, "h": 6,
         "label": "端口指示：IN ITEM_IN / OUT ITEM_OUT / GAS（单口双气）/ FE / STRESS / K CONTROLLER"},
        {"n": 6, "x": 127, "y": 23, "w": 74, "h": 70,
         "label": "签名仪表窗：星辉谐振频谱（16 根像素频谱柱 800–1200 nm，共振峰 1064 nm 星金标记）+ 能级 n=3→1 + 星洋红谐振锁定灯；场环励磁 82% / 透镜聚焦 1 064 nm / 高温·腔温 1 240 °C"},
        {"n": 7, "x": 7, "y": 95, "w": UW - 14, "h": 18,
         "label": "状态行（琥珀 LED · 暂停 · 输出满 · 进度冻结 + 提示「取出产物后从 64% 继续」）+ 停机 chips（输出满高亮，其余暗牌）"},
        {"n": 8, "x": 7, "y": 116, "w": UW - 14, "h": 13,
         "label": "底部配方档位与按钮（静态示意）：▶ 星核重组（当前）/ 点石成金 / 铱兜底 + 启动（绿 LED）/ 复位"},
    ]


# ═══════════════════════════════════════════════════════════════════════════
# 说明数据（info / legend / notes）
# ═══════════════════════════════════════════════════════════════════════════
def build_info():
    r0, r1, r2 = RECIPES
    return [
        {"label": "定位", "text": "终局奇观 W2 分子重组仪（molecular_reassembler）· 搪瓷米白 cream 饰面 · hybrid 混合动力（FE + 应力）· 9×9×7「搪瓷祭坛」；本面板为「机器 GUI 定制」设计稿，纯像素预览、不接实机。"},
        {"label": "标题与动力", "text": "标题铭牌 (5,4,198×17)：黄铜 W2 编号 + 分子重组仪 + MOLECULAR REASSEMBLER + 昵称「搪瓷祭坛」；右上 36×13 混合动力徽标（FE + 应力 · 紫 #8a6fc8）；面板左侧 2px 同色动力强调条 (3,23,2×104)。"},
        {"label": "输入 / 输出槽", "text": "只读槽位井 (7,23)：输入 2 格 = 掺钕激光玻璃棒×1（玻棒）+ 钨锭×2（钨锭）；输出 1 格 = 人工下界之星×1（星）。示例高亮「输出满」：产物未取走，进度冻结在 64%，取出后继续。"},
        {"label": "双气体罐", "text": "GAS 口单口双气配气歧管：H₂ 2000 mB（罐 4,000 · 50% · 槽色 #bac3c4）/ Ar 1000 mB（罐 4,000 · 25% · 槽色 #b69cff），罐上/罐下分别标注气体名与 mB 数；罐体 12×28 以 G.tank_v 绘制。"},
        {"label": "读数条", "text": "左列 3 条细读数条 (7,66/73/80,114×6)：FE 384,000 / 480,000（80%）· 800 FE/t；应力 128 SU（满足 100%，需求 128 SU）；进度 第 384 / 600 刻（64%）。"},
        {"label": "签名仪表窗", "text": "黄铜包边 + graphite 窗井 (127,23,74×70) + G.glass 频谱玻璃屏：星辉谐振频谱 16 根像素柱（800–1200 nm，星辉紫 #8a5ce8/#bd9cee），共振峰 1064 nm 星金 #d6a75c 帽 + 峰标；标题行「能级 n=3→1」+ 星洋红 4×4 谐振锁定灯；窗内 3 条读数：场环励磁 82% / 透镜聚焦 1 064 nm / 高温·腔温 1 240 °C（C_HOT）。"},
        {"label": "状态行 + 停机 chips", "text": "琥珀 LED 状态行 (7,96)：「暂停 · 输出满 · 进度冻结」+ 右侧提示「取出产物后从 64% 继续」；停机 chips (7,106) 7 枚：缺电 / 缺应力 / 缺热 / 缺料 / 缺气 / 输出满（亮红高亮）/ 结构未成型，其余暗牌。"},
        {"label": "配方档位（3 档）", "text": "底部 (7,116,13 高)：▶ 星核重组（黄铜选中 · reassemble_artificial_star）/ 点石成金（reassemble_gold）/ 铱兜底（reassemble_iridium）+ 启动（绿 LED）/ 复位；静态示意，不改读数。"},
        {"label": "端口指示", "text": "端口条 (7,88)：IN=ITEM_IN 前西 (0,0,8) / OUT=ITEM_OUT 前东 (8,0,8) / GAS 背面中央 (4,0,0) 单口双气 H₂+Ar（上方 mgm 配气歧管）/ FE 西 (0,0,3)（上方 mcp 电容柜）/ STRESS 东 (8,0,3)（上方 dy 电机 + mft 调谐器）/ K=CONTROLLER 正面 (4,0,8)。"},
        {"label": "三档配方数值", "text": "星核重组 reassemble_artificial_star：掺钕激光玻璃棒×1 + 钨锭×2 + 氢 2000 mB + 氩 1000 mB → 人工下界之星×1；600 刻（30 s）/ 480,000 FE（800 FE/t）/ 128 SU / 高温。点石成金 reassemble_gold：深板岩×32 + 虚空星馏分 100 mB + 虚空息馏分 100 mB → 金锭×1；240 刻（12 s）/ 120,000 FE（500 FE/t）/ 96 SU / 高温。铱兜底 reassemble_iridium（元素重组·铱）：深板岩×64 + 虚空星馏分 1000 mB + 虚空息馏分 1000 mB → 铱锭×1；800 刻（40 s）/ 800,000 FE（1000 FE/t，贴 MAX_RECEIVE 1024）/ 128 SU / 高温。"},
    ]


def build_legend():
    return [
        "饰面 fin=cream（搪瓷米白）：G.FIN['cream'] = PAL['cream']（e #93896f / d #9f947b / m #d3c8aa / k #ded3b5 / l #e7dcbd / h #eee7c9）",
        "动力 hybrid：FE 冷蓝 #4a86c8 + 应力铜 #cf8353，#8a6fc8 紫徽标与左侧 2px 动力条（G.POWER）",
        "星辉紫 #5b34c4 / #8a5ce8 / #bd9cee：频谱柱、共振峰邻近柱、场环励磁条、能级读数（整机 mfr 场槽 / mfc·mct 芯柱晶冠同色）",
        "星金 #d6a75c / #ecc883（= G.BRASS l/h）：共振峰帽 + 峰标 + 「共振峰 1064nm」文字 + 透镜聚焦条",
        "C_HOT #cf6230 / #eea055（+ #b24a26 报警）：高温·腔温条、腔温填充、输出满 chip、琥珀 LED 高光",
        "星洋红 #ee5cb4：4×4 谐振锁定灯（对应整机 mrh 2×2 状态灯）",
        "气体色：H₂ #bac3c4 / 高光 #e4ebec、Ar #b69cff / 高光 #dfd2ff（UnitOperationsSelfTest.FLUID_MAIN hydrogen / argon）",
        "屏幕玻璃：G.SCR（S #0d1013 / T #1c2630 / A #d9a441 / G #4e9a5a / C #5fb3b8）+ C_LASER G #63c06c",
        "槽位瓦片：G.TILE（used 钢灰 / out 黄铜）；仪表窗外框：G.window（brass e/m/l/d + graphite 窗井）",
        "玩家物品栏：G.build_inventory() 原版 #c6c6c6 / #8b8b8b / #373737 / #ffffff / #404040 / #555555 / #000000，176×96 只读、不参与动画",
        "动画：8 fps × 24 帧（3.0 s 循环），仅签名窗内 2 区叠加——频谱玻璃屏 [168,41,68,28] 与谐振锁定灯 [232,35,4,4]；色值全部沿用面板已有色（SCR / GRAPHITE / 星辉紫 / 星金 / INK / 星洋红）",
    ]


def build_notes():
    return [
        "配方数值已核对：memory/mc-unit-operations-bedrock-alloy-design.md「人工下界之星链」与 预览/终局奇观-20261228 专题 I 段「点石成金 / 铱兜底」配方卡。三档全部高温（requires heat）；FE/t 均 ≤1000（铱兜底 1000 贴 MAX_RECEIVE 1024）。",
        "示例画面口径：进度走到第 384 / 600 刻（64%）时因「输出满」暂停——读数为 FE 384,000 / 480,000（80%）、应力 128 / 128 SU（100%）、H₂ 2000 mB（50%）、Ar 1000 mB（25%）、腔温 1 240 °C、场环励磁 82%、透镜聚焦 1 064 nm；停机保留进度（不清零、不吞料），取出产物后从 64% 继续。",
        "三档切换（静态示意）：星核重组用输入 2 槽（玻棒 / 钨锭）+ 双气罐（H₂ / Ar）；点石成金与铱兜底为深板岩 + 虚空星馏分 / 虚空息馏分（非本机 GAS 双气罐），实装时切换档位再改槽位图标与流体读数，本稿只标出 3 档与主路线读数。",
        "槽位/罐数量与主配方一致：物品输入 2 种（激光玻璃棒×1、钨锭×2）+ 输出 1 种（人工下界之星×1）+ 气体 2 种（H₂ 2000 mB、Ar 1000 mB）；无流体进/出罐（本机 roles 不含 FLUID_IN / FLUID_OUT，液体只出现在交替配方）。",
        "画布：G.build_canvas(ui_kit, 208) → 392×256（= 184 + uw 宽；四周 PAD 8 + 机器 UI 134 + 缝 10 + 物品栏 96），其中 机器 UI + 缝 + 物品栏 = 240；ui=(38,8,208,134)、inv=(54,152,176,96)、gap 10、JEI 左 24 / 右 132。",
        "GAS 口为单口双气（H₂ / Ar 配气歧管）：罐体只画在面板，不新增端口；其余端口与整机设计稿一致：ITEM_IN (0,0,8) S / ITEM_OUT (8,0,8) S / GAS (4,0,0) N / FE (0,0,3) W / STRESS (8,0,3) E / CONTROLLER (4,0,8) S。",
        "停机 chips 7 枚覆盖：缺电 / 缺应力 / 缺热 / 缺料 / 缺气 / 输出满 / 结构未成型；任一满足即停并保留进度，本稿示例高亮「输出满」。",
        "全部为只读展示：无交互槽、无动画；底部 3 档 + 启动 / 复位按钮为静态示意（▶ 选中、绿 LED = 可启动）。",
        "确定性生成：无随机、无时间依赖；每次运行输出逐字节一致的 panel.json。",
        "动画（ANIM.md 补充）：panel.json 新增 anim{fps:8, frames:24, summary, binding, static, regions, frames_ops}；整画布 392×256 坐标、叠加在静态 canvas.ops 之后；静态版式 / 配色 / canvas.ops 未改（sha256 锁定 9de776da…c7d9b）。只动签名窗内两区：频谱玻璃屏 (168,41,68×28) 的 16 根柱 + 1064 nm 星金峰帽/峰标随动、谐振锁定灯 (232,35,4×4) 18/24 帧点亮；每帧先完整覆盖区域（SCR T 框 + SCR S 内屏 / INK 4×4），无残影；24 帧周期闭环无缝，8 fps = 3.0 s。",
        "运行 / 停机状态补丁（ANIM_R2）：anim.state_ops = {running, stopped}（整画布坐标，画在静态 canvas.ops 之后、frames_ops 之前）。running = 绿 LED +「运行中 · 星核重组」+ 右提示「谐振腔在线 · 场环锁定」+ chips 全部暗牌 + 启动 LED 绿（静态已亮，保留）；stopped = 琥珀 LED +「暂停 · 输出满 · 进度冻结」+ 原右提示 + 输出满 chip 亮红 ALARM + 启动 LED 熄灭（3×3 暗槽），status/chips 重绘与静态逐条一致。停机只画 stopped、冻结机构第 0 帧不播 frames_ops；补丁不碰槽位 / 气罐 / 读数条 / 物品栏。保留动画仅频谱柱 + 共振峰帽/峰标 + 锁定灯（← 谐振能谱 / 场环锁定态），无删项。",
    ]


# ═══════════════════════════════════════════════════════════════════════════
# 动画帧预计算（整画布坐标 392×256；叠加在静态 canvas.ops 之后）
#   区域 A：频谱玻璃屏 (168,41,68×28) —— 先 SCR T 框 + SCR S 内屏完整覆盖，再参考线/基线 + 16 柱 + 星金峰帽/峰标
#   区域 B：谐振锁定灯 (232,35,4×4)   —— 先 INK 4×4 完整覆盖，亮帧再画 2×2 星洋红芯
# ═══════════════════════════════════════════════════════════════════════════
def _hup(v):
    return int(math.floor(v + 0.5))


def spectrum_heights(t):
    """第 t 帧的 16 根频谱柱高（整数像素）；相邻柱相位差 π/4，周期 ANIM_FRAMES。"""
    t = t % ANIM_FRAMES
    out = []
    for i, base in enumerate(SPECTRUM):
        ph = i * math.pi / 4.0
        if i == PEAK_IDX:
            h = base + _hup(1.5 * math.sin(2.0 * math.pi * t / ANIM_PERIOD + ph))
            h = max(18, min(PEAK_MAX_H, h))
        else:
            amp = 2 if base >= 10 else 1
            h = base + _hup(amp * math.sin(2.0 * math.pi * t / ANIM_PERIOD + ph))
            h = max(1, min(PEAK_MAX_H, h))
        out.append(h)
    return out


def lamp_lit(t):
    """谐振锁定灯：24 帧内前 18 帧亮、后 6 帧暗。"""
    return (t % ANIM_FRAMES) < 18


def anim_regions(canvas):
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]
    return [[ux + 130, uy + 33, 68, 28],   # 频谱玻璃屏 → [168, 41, 68, 28]
            [ux + 194, uy + 27, 4, 4]]      # 谐振锁定灯 → [232, 35, 4, 4]


def anim_frame_ops(canvas, t):
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]
    (gx, gy, gw, gh), (lx, ly, lw, lh) = anim_regions(canvas)
    ops = []
    # ── 区域 A：频谱玻璃屏（先完整覆盖：SCR T 框 + SCR S 内屏）──
    ops.append(["r", gx, gy, gw, gh, SCR["T"]])
    ops.append(["r", gx + 1, gy + 1, gw - 2, gh - 2, SCR["S"]])
    x_axis0, axis_w = ux + 132, 64         # 170..233（iw - 4）
    y0 = uy + 58                           # 66 基线
    ops.append(["r", x_axis0, uy + 47, axis_w, 1, SCR["T"]])          # 50% 参考线 (y=55)
    ops.append(["r", x_axis0, y0, axis_w, 1, GRAPHITE["l"]])          # 基线 (y=66)
    x_bar0 = ux + 132                      # 170
    for i, hgt in enumerate(spectrum_heights(t)):
        bx = x_bar0 + i * 4
        if i == PEAK_IDX:
            ops.append(["r", bx, y0 - hgt, 3, hgt, PL_V])
            ops.append(["r", bx, y0 - 2, 3, 2, PL_U])
            ops.append(["r", bx - 1, y0 - hgt, 5, 1, SG_B])            # 星金共振峰帽随峰顶
            ops.append(["r", bx + 1, y0 - hgt - 3, 1, 3, SG_B])        # 星金峰标
        else:
            ops.append(["r", bx, y0 - hgt, 3, hgt, PL_V if hgt >= 12 else PL_U])
            if hgt < 12:
                ops.append(["r", bx, y0 - hgt, 3, 1, PL_V])
            elif i in (PEAK_IDX - 1, PEAK_IDX + 1):
                ops.append(["r", bx, y0 - 2, 3, 2, PL_U])
    # ── 区域 B：谐振锁定灯（先完整覆盖 INK 4×4；亮帧画 2×2 星洋红芯）──
    ops.append(["r", lx, ly, lw, lh, INK])
    if lamp_lit(t):
        ops.append(["r", lx + 1, ly + 1, 2, 2, MG_Z])
    return ops


def _state_patch(canvas, state):
    """运行态 / 停机态补丁（面板本地坐标绘制后平移到整画布坐标）。"""
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]
    k = G.Kit(UW, PANEL_H)
    # ── 状态行整区覆盖（背景 = 面板主面 fin k，无残影）──
    k.r(*PATCH_STATUS, FIN["k"])
    if state == "running":
        k.r(7, 96, 5, 5, INK)                 # 绿 LED（运行中）
        k.r(8, 97, 3, 3, SCR["G"])
        k.r(8, 97, 3, 1, LASER["G"])
        k.t(16, 96, STATE_TEXT_RUN, INK, 6, "l", bold=True)
        k.t(UW - 7, 97, STATE_HINT_RUN, INK_SUB, 5, "r")
    else:
        k.r(7, 96, 5, 5, INK)                 # 琥珀 LED（停机示例）
        k.r(8, 97, 3, 3, SCR["A"])
        k.r(8, 97, 3, 1, HOT["4"])
        k.t(16, 96, CUR["status"], INK, 6, "l", bold=True)
        k.t(UW - 7, 97, CUR["hint"], INK_SUB, 5, "r")
    # ── 停机 chips 整区覆盖 + 重绘（running 全暗牌；stopped 输出满亮红）──
    k.r(*PATCH_CHIPS, FIN["k"])
    G.draw_chips(k, {"id": META["id"],
                     "chips": [{"txt": t, "on": (on if state == "stopped" else False)}
                               for t, on in CUR["chips"]]},
                 {"fin": META["fin"]}, UW)
    if state == "stopped":
        # 启动按钮 LED 熄灭（覆盖按钮面后画暗 LED 槽；仅此 3 条 op 与静态不同）
        k.r(*PATCH_RUNLED, FIN["l"])
        k.r(*PATCH_LED_OFF, INK)
        k.r(PATCH_LED_OFF[0] + 1, PATCH_LED_OFF[1] + 1, 1, 1, SCR["T"])
    return G.shift_ops(k.ops, ux, uy)


def state_patch_regions(canvas):
    ux, uy = canvas["ui"]["x"], canvas["ui"]["y"]
    return {
        "status": [ux + PATCH_STATUS[0], uy + PATCH_STATUS[1], PATCH_STATUS[2], PATCH_STATUS[3]],
        "chips": [ux + PATCH_CHIPS[0], uy + PATCH_CHIPS[1], PATCH_CHIPS[2], PATCH_CHIPS[3]],
        "runled": [ux + PATCH_RUNLED[0], uy + PATCH_RUNLED[1], PATCH_RUNLED[2], PATCH_RUNLED[3]],
    }


def build_anim(canvas):
    return {
        "fps": ANIM_FPS,
        "frames": ANIM_FRAMES,
        "summary": "运行中：签名仪表窗「星辉谐振频谱」16 根星辉紫频谱柱离散起伏（相邻柱相位差 π/4、幅度 ±1~2px、周期 24 帧 = 3.0 s），1064 nm 共振峰星金帽/峰标随峰顶上下移动，2×2 星洋红谐振锁定灯周期点亮（18 帧亮 / 6 帧暗）；运行态由 state_ops.running 补丁给出（绿 LED +「运行中 · 星核重组」+ chips 全部暗牌），停机只画 state_ops.stopped（琥珀 LED +「暂停 · 输出满 · 进度冻结」+ 输出满亮红 + 启动 LED 熄灭）并冻结在机构第 0 帧，不叠加任何 frames_ops。",
        "state_ops": {
            "running": _state_patch(canvas, "running"),
            "stopped": _state_patch(canvas, "stopped"),
        },
        "binding": [
            "运行态 / 停机态（state_ops）← 机器状态机：运行中 = Green LED +「运行中 · 星核重组」+ chips 全暗 + 启动 LED 绿；停机 = Amber LED +「暂停 · <原因>」+ 对应 chip 亮红 ALARM + 启动 LED 熄灭；停机只画 stopped 补丁、冻结第 0 帧",
            "停机 chips ← 当前暂停原因枚举：缺电 / 缺应力 / 缺热 / 缺料 / 缺气 / 输出满 / 结构未成型（示例高亮「输出满」；停机保留进度，取出产物后从 64% 继续）",
            "频谱柱高 ← 实时谐振能谱（BE：谐振腔激励/能谱幅值 16 档；预览以静态基线 [3,5,4,7,6,9,8,12,16,21,15,10,7,5,4,2] 叠 sin(2πt/24 + i·π/4) 取整，周期 24 帧 = 3.0 s @ 8 fps；高柱 ±2px / 低柱 ±1px）",
            "共振峰星金帽 + 峰标 ← 1064 nm 共振峰（第 10 根柱）峰顶随动（高 18~21px，帽 5×1、峰标 1×3 同步上下）",
            "2×2 谐振锁定灯 ← 场环锁定态（BE：场环已锁定/励磁正常，周期点亮 18/24 帧，后 6 帧暗；停机冻结在第 0 帧）",
        ],
        "static": [
            "标题铭牌 / 动力徽标 / 槽位（玻棒·钨锭·星）/ H₂·Ar 气罐与标注 / 左列 3 条读数条 / 端口条",
            "窗标题「星辉谐振频谱」/ 能级 n=3→1 / 频谱刻度文字（800–1200nm · 共振峰 1064nm）/ 窗内 3 条读数（场环励磁 82% · 透镜聚焦 1 064nm · 高温·腔温 1 240°C）",
            "底部 3 档配方 + 复位按钮 / 物品栏 / JEI 占位（状态行、chips、启动 LED 由 state_ops 补丁按运行/停机切换）",
        ],
        "regions": anim_regions(canvas),
        "frames_ops": [anim_frame_ops(canvas, t) for t in range(ANIM_FRAMES)],
    }


# ═══════════════════════════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════════════════════════
def _hexes_ok(color, allowed):
    return isinstance(color, str) and len(color) == 7 and color.startswith("#")


def allowed_colors():
    s = set()
    for name in TEX.PAL:
        s |= set(TEX.PAL[name].values())
    s |= set(TEX.C_SCR.values()) | set(TEX.C_HOT.values()) | set(TEX.C_LASER.values())
    s |= set(TEX.C_CYAN.values())
    s |= set(G.POWER.values())
    s |= ACCENTS
    return {c.lower() for c in s}


def check_all(ui_kit, canvas):
    errs = []
    chk = lambda cond, msg: errs.append(msg) if not cond else None  # noqa: E731

    # 1) 尺寸口径
    chk(META["uw"] <= 208 and META["uw"] >= 176, "uw 越界: %r" % META["uw"])
    chk(PANEL_H == 134, "PANEL_H != 134")
    ui, inv, gap = canvas["ui"], canvas["inv"], canvas["gap"]
    chk(ui["w"] == META["uw"] and ui["h"] == 134, "ui 区尺寸不符")
    chk(inv["w"] == 176 and inv["h"] == 96, "物品栏不是 176×96")
    chk(gap["h"] == 10, "缝不是 10")
    chk(ui["h"] + gap["h"] + inv["h"] == 240, "UI+缝+物品栏 != 240")
    chk(canvas["w"] == 184 + META["uw"], "画布宽 != 184+uw")
    chk(canvas["h"] == 240 + 2 * G.PAD, "画布高 != 240+2*PAD")
    chk(inv["x"] == ui["x"] + (ui["w"] - 176) // 2, "物品栏未在 UI 下方居中")
    chk(inv["y"] == ui["y"] + 134 + 10, "物品栏 y 不符")
    chk(canvas["h"] == 256 and canvas["w"] == 392, "画布不是 392×256")
    # 区域不越界
    for name, r in (("ui", ui), ("inv", inv)):
        chk(r["x"] >= 0 and r["y"] >= 0 and r["x"] + r["w"] <= canvas["w"] and r["y"] + r["h"] <= canvas["h"],
            "%s 区越出画布" % name)
    chk(ui["y"] + ui["h"] <= inv["y"], "ui 与 inv 重叠")

    # 2) ops 类型 / 颜色 / 界内
    allowed = allowed_colors()
    inv_x0, inv_y0, inv_x1, inv_y1 = inv["x"], inv["y"], inv["x"] + inv["w"], inv["y"] + inv["h"]
    for i, o in enumerate(canvas["ops"]):
        chk(o[0] in ("r", "t", "p", "a"), "非法 op 类型 @%d: %r" % (i, o[0]))
        if o[0] == "r":
            x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
            chk(w > 0 and h > 0, "矩形宽高 <=0 @%d" % i)
            chk(0 <= x and 0 <= y and x + w <= canvas["w"] and y + h <= canvas["h"],
                "矩形越出画布 @%d: %r" % (i, o))
        elif o[0] == "t":
            x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
            wtxt = G.tw(s, size, mono=bool(flags & 2))
            xl = x if align == 0 else (x - wtxt / 2.0 if align == 1 else x - wtxt)
            xr = xl + wtxt
            chk(xl >= -0.01 and xr <= canvas["w"] + 0.01 and y >= 0 and y + size <= canvas["h"] + 1.01,
                "文字越出画布 @%d: %r -> [%.1f, %.1f]" % (i, s, xl, xr))
        elif o[0] == "p":
            c, pts = o[1], o[2]
            xs, ys = pts[0::2], pts[1::2]
            chk(min(xs) >= 0 and min(ys) >= 0 and max(xs) <= canvas["w"] and max(ys) <= canvas["h"],
                "多边形越出画布 @%d" % i)
        elif o[0] == "a":
            cx, cy, r, c = o[1], o[2], o[3], o[6]
            chk(cx - r >= 0 and cy - r >= 0 and cx + r <= canvas["w"] and cy + r <= canvas["h"],
                "弧越出画布 @%d" % i)
        # 颜色（物品栏区域只允许原版灰/白/黑）
        col = o[5] if o[0] == "r" else (o[4] if o[0] == "t" else (o[1] if o[0] == "p" else o[6]))
        vanilla = set(G.VANILLA.values())
        if o[0] in ("r", "t"):
            in_inv = inv_x0 <= o[1] < inv_x1 and inv_y0 <= o[2] < inv_y1
        else:
            in_inv = False
        if in_inv:
            chk(col.lower() in vanilla, "物品栏颜色越界 @%d: %r" % (i, col))
        else:
            chk(_hexes_ok(col, allowed) and col.lower() in allowed, "颜色不在色板 @%d: %r" % (i, col))

    # 3) UI 本地 ops 必须全部落在面板矩形内
    for i, o in enumerate(ui_kit.ops):
        if o[0] == "r":
            chk(o[1] >= 0 and o[2] >= 0 and o[1] + o[3] <= UW and o[2] + o[4] <= PANEL_H,
                "UI 矩形越出面板 @%d: %r" % (i, o))
        elif o[0] == "t":
            x, y, s, size, flags, align = o[1], o[2], o[3], o[5], o[6], o[7]
            wtxt = G.tw(s, size, mono=bool(flags & 2))
            xl = x if align == 0 else (x - wtxt / 2.0 if align == 1 else x - wtxt)
            xr = xl + wtxt
            chk(xl >= -0.01 and xr <= UW + 0.01 and y >= 0 and y + size <= PANEL_H + 1.01,
                "UI 文字越出面板 @%d: %r -> [%.1f, %.1f]" % (i, s, xl, xr))
        elif o[0] == "p":
            pts = o[2]
            chk(min(pts[0::2]) >= 0 and min(pts[1::2]) >= 0 and max(pts[0::2]) <= UW and max(pts[1::2]) <= PANEL_H,
                "UI 多边形越出面板 @%d" % i)

    # 4) 槽 / 罐 / 条 / 端口 / chips / 档位 数量与配方一致
    r0 = RECIPES[ACTIVE]
    chk(len(r0["items_in"]) == len(SLOT_IN) == 2, "输入槽数与配方不一致")
    chk(len(SLOT_OUT) == 1 and r0["item_out"][1] == 1, "输出槽数与配方不一致")
    chk(len(r0["gases"]) == 2 and len(TANK_H2) == 4 and len(TANK_AR) == 4, "气体罐数与配方不一致")
    chk(r0["gases"][0] == ("H₂", CUR["h2"]) and r0["gases"][1] == ("Ar", CUR["ar"]), "气体读数与配方不一致")
    chk(len(RECIPES) == 3 and [t[0] for t in TABS] == [r["tab"] for r in RECIPES], "档位与配方表不一致")
    chk(sum(1 for t in TABS if t[3] == "active") == 1, "应恰有 1 个当前档位")
    chk(len(CUR["chips"]) == 7 and sum(1 for _, on in CUR["chips"] if on) == 1, "chips 数量/高亮不符")
    chk(len(PORTS) == 6 and [p[0] for p in PORTS] == ["IN", "OUT", "GAS", "FE", "STRESS", "K"], "端口指示不完整")
    chk(r0["fe"] == 480000 and r0["fe_per_tick"] == 800 and r0["ticks"] == 600 and r0["su"] == 128, "主配方定案值被改")
    chk((RECIPES[1]["ticks"], RECIPES[1]["fe"], RECIPES[1]["su"], RECIPES[1]["fe_per_tick"]) == (240, 120000, 96, 500), "点石成金数值不符")
    chk((RECIPES[2]["ticks"], RECIPES[2]["fe"], RECIPES[2]["su"], RECIPES[2]["fe_per_tick"]) == (800, 800000, 128, 1000), "铱兜底数值不符")

    # 5) 区划不重叠（关键矩形两两不相交）
    boxes = {
        "header": (5, 4, UW - 10, 17),
        "slots": (7, 29, 66, 20),
        "h2_label": (87, 23, 12, 6), "ar_label": (107, 23, 12, 6),
        "h2_tank": (TANK_H2[0] - 1, TANK_H2[1] - 1, TANK_H2[2] + 2, TANK_H2[3] + 2),
        "ar_tank": (TANK_AR[0] - 1, TANK_AR[1] - 1, TANK_AR[2] + 2, TANK_AR[3] + 2),
        "h2_val": (85, 61, 17, 4), "ar_val": (105, 61, 17, 4),
        "bar_fe": BAR_FE, "bar_su": BAR_SU, "bar_pr": BAR_PR,
        "ports": (7, 88, 114, 5),
        "window": WIN,
        "status": (7, 95, UW - 14, 7),
        "chips": (7, CHIPS_Y, UW - 14, 7),
        "btns": (7, BTN_Y, UW - 14, BTN_H),
    }
    names = list(boxes)
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            ax, ay, aw, ah = boxes[names[a]]
            bx, by, bw, bh = boxes[names[b]]
            inter = not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)
            chk(not inter, "区划重叠: %s × %s" % (names[a], names[b]))
    # 槽位井与窗口之间留缝
    chk(SLOT_OUT[0][0] + SLOT_SIZE < WIN[0], "槽位与仪表窗重叠")

    # 6) 文本宽度约束（逐条核对关键文本）
    tchk = lambda s, size, maxw, mono=False, tag="": chk(G.tw(s, size, mono) <= maxw + 0.01, "文字过宽[%s]: %r %.1f>%.1f" % (tag, s, G.tw(s, size, mono), maxw))  # noqa: E731
    tchk(META["zh"], 9, 45, tag="title")
    tchk(META["en"].upper(), 5, 63, mono=True, tag="en")
    chk(29 + G.tw(META["zh"], 9) + 3 + G.tw(META["en"].upper(), 5, mono=True) + 2
        <= 162 - G.tw(META["tag"], 5), "标题英文副标与昵称相碰")
    tchk(META["tag"], 5, 22, tag="tag")
    tchk("输入 2 · 只读", 6, 44, tag="label_in")
    tchk("输出 1 · 只读", 6, 37, tag="label_out")   # 53 + 36.1 = 89.1 < H₂ 标签 90.2
    chk(53 + G.tw("输出 1 · 只读", 6) < 93 - G.tw("H₂", 5) / 2, "输出标签与 H₂ 标签相碰")
    tchk("2000mB", 4, 17, mono=True, tag="h2_val")
    tchk("1000mB", 4, 17, mono=True, tag="ar_val")
    for lab, right, w in (("FE 384,000 / 480,000", "800 FE/t", 114),
                          ("应力 128 SU", "满足 100%", 114),
                          ("进度 第 384 / 600 刻", "64%", 114)):
        chk(G.tw(lab, 5) + G.tw(right, 5) + 10 <= w, "左列读数条文字过长: %s | %s" % (lab, right))
    for lab, right, w in (("场环励磁", "82%", 66), ("透镜聚焦", "1 064nm", 66), ("高温·腔温", "1 240°C", 66)):
        chk(G.tw(lab, 5) + G.tw(right, 5) + 10 <= w, "窗内读数条文字过长: %s | %s" % (lab, right))
    tchk("星辉谐振频谱", 5, 30, tag="win_title")
    tchk("能级 n=3→1", 4.5, 26, tag="win_level")
    tchk("800–1200nm", 4, 26, mono=True, tag="axis_l")
    tchk("共振峰 1064nm", 4, 28, tag="axis_r")
    chk(G.tw("星辉谐振频谱", 5) + 2 + G.tw("能级 n=3→1", 4.5) <= 68 - 6, "窗标题行相碰")
    tchk(CUR["status"], 6, 120, tag="status")
    chk(16 + G.tw(CUR["status"], 6) + 6 < UW - 7 - G.tw(CUR["hint"], 5), "状态行左右文字相碰")
    chip_w = sum(G.tw(t, 5) + 4 for t, _ in CUR["chips"]) + 2 * (len(CUR["chips"]) - 1)
    chk(chip_w <= UW - 14, "chips 总宽越界: %.1f" % chip_w)
    # 档位/按钮排布不越界、不重叠
    xs = [7]
    for label, x, w, mode in TABS:
        tchk(label, 6, w - 2, tag="tab")
        if mode == "active":
            chk(x + 14 + G.tw(label, 6) <= x + w - 2, "当前档位文字越界")
        xs.append(x + w)
    for label, x, w, mode in BTNS:
        if mode == "led":
            chk(x + 8 + G.tw(label, 6) <= x + w - 2, "启动按钮文字越界")
        xs.append(x + w)
    xs.sort()
    chk(xs[-1] <= UW - 5, "底部档位/按钮越过右边距: %d" % xs[-1])
    # 端口条文字不重叠
    px_end = 7
    for name, _c, x in PORTS:
        chk(x >= px_end, "端口 %s 与上一个重叠" % name)
        px_end = x + 5 + G.tw(name, 4.5, mono=True) + 2
    chk(px_end <= 110, "端口条与右端「端口」标签相碰")

    # 7) 0 外链 / 确定性（无随机）/ 静态 ops 未被动画改动
    blob = json.dumps(canvas, ensure_ascii=False)
    chk("http://" not in blob and "https://" not in blob, "出现外链")
    chk("data:image" not in blob, "出现内嵌图")
    chk(len(ui_kit.ops) > 400, "ops 数量过少: %d" % len(ui_kit.ops))
    ops_sha = hashlib.sha256(json.dumps(canvas["ops"], ensure_ascii=False,
                                        separators=(",", ":")).encode("utf-8")).hexdigest()
    chk(len(canvas["ops"]) == STATIC_OPS_LEN, "静态 canvas.ops 数量变了: %d != %d" % (len(canvas["ops"]), STATIC_OPS_LEN))
    chk(ops_sha == STATIC_OPS_SHA, "静态 canvas.ops 内容变了: %s" % ops_sha)
    return errs


def check_anim(anim, canvas):
    """ANIM.md 自检：帧数 / 合法 ops / 越界 0 / 每个 region 首覆盖为不透明矩形 / 无缝循环 / 只作用于 regions。"""
    errs = []
    chk = lambda cond, msg: errs.append(msg) if not cond else None  # noqa: E731
    allowed = allowed_colors()
    chk(anim["fps"] == 8, "anim fps != 8")
    chk(ANIM_FRAMES in (16, 24, 32) and anim["frames"] == ANIM_FRAMES, "anim frames 不符")
    chk(len(anim["frames_ops"]) == anim["frames"], "frames_ops 长度 != frames")
    chk(anim["regions"] == [[168, 41, 68, 28], [232, 35, 4, 4]], "anim regions 不符: %r" % (anim["regions"],))
    chk(len(anim["regions"]) == 2, "anim regions 数 != 2")
    wx, wy, ww, wh = 165, 31, 74, 70       # 签名仪表窗整画布坐标 (127+38, 23+8, 74, 70)
    for rx, ry, rw, rh in anim["regions"]:
        chk(rx >= 0 and ry >= 0 and rx + rw <= canvas["w"] and ry + rh <= canvas["h"], "anim region 越界")
        chk(wx <= rx and wy <= ry and rx + rw <= wx + ww and ry + rh <= wy + wh, "anim region 超出签名仪表窗")
    inv = canvas["inv"]
    # ── state_ops（ANIM_R2）：两键齐全 / 合法界内 / 颜色 / 完整覆盖 / 文本 / running 无红高亮 / stopped 与静态一致 ──
    so = anim.get("state_ops")
    chk(isinstance(so, dict) and set(so.keys()) == {"running", "stopped"}, "state_ops 两键不齐: %r" % (list(so.keys()) if isinstance(so, dict) else type(so),))
    sx, sy = canvas["ui"]["x"], canvas["ui"]["y"]
    pr = state_patch_regions(canvas)
    if isinstance(so, dict) and set(so.keys()) == {"running", "stopped"}:
        for key in ("running", "stopped"):
            pops = so[key]
            chk(isinstance(pops, list) and len(pops) > 0, "state_ops.%s 为空" % key)
            regs = [pr["status"], pr["chips"]] + ([pr["runled"]] if key == "stopped" else [])
            for oi, o in enumerate(pops):
                chk(o[0] in ("r", "t", "p", "a"), "state_ops.%s 非法 op @%d: %r" % (key, oi, o[0]))
                if o[0] == "r":
                    x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
                    chk(w > 0 and h > 0, "state_ops.%s 矩形宽高<=0 @%d" % (key, oi))
                    chk(0 <= x and 0 <= y and x + w <= canvas["w"] and y + h <= canvas["h"],
                        "state_ops.%s 矩形越界 @%d: %r" % (key, oi, o))
                    chk(c.lower() in allowed, "state_ops.%s 颜色不在色板 @%d: %r" % (key, oi, c))
                    chk(x + w <= inv["x"] or inv["x"] + inv["w"] <= x or y + h <= inv["y"] or inv["y"] + inv["h"] <= y,
                        "state_ops.%s 进入物品栏 @%d" % (key, oi))
                    ok = any(rx <= x and ry <= y and x + w <= rx + rw and y + h <= ry + rh
                             for rx, ry, rw, rh in regs)
                    chk(ok, "state_ops.%s op %d 超出补丁区: %r" % (key, oi, o))
                elif o[0] == "t":
                    x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
                    wtxt = G.tw(s, size, mono=bool(flags & 2))
                    xl = x if align == 0 else (x - wtxt / 2.0 if align == 1 else x - wtxt)
                    chk(c.lower() in allowed, "state_ops.%s 文字颜色不在色板 @%d: %r" % (key, oi, c))
                    ok = any(rx <= xl + 0.01 and ry <= y and xl + wtxt <= rx + rw + 0.01 and y + size <= ry + rh + 1.01
                             for rx, ry, rw, rh in regs)
                    chk(ok, "state_ops.%s 文字越过补丁区 @%d: %r [%.1f,%.1f]" % (key, oi, s, xl, xl + wtxt))
                else:
                    chk(False, "state_ops 只用 r/t @%d/%d" % (key, oi))
            # 每个补丁区的首个相交 op 必须是不透明矩形且完整盖住该区（无残影）
            for (rx, ry, rw, rh) in regs:
                first = None
                for o in pops:
                    if o[0] == "r" and not (o[1] + o[3] <= rx or rx + rw <= o[1] or o[2] + o[4] <= ry or ry + rh <= o[2]):
                        first = o
                        break
                ok = (first is not None and first[1] <= rx and first[2] <= ry and
                      first[1] + first[3] >= rx + rw and first[2] + first[4] >= ry + rh)
                chk(ok, "state_ops.%s 补丁区 %r 未被不透明矩形首覆盖" % (key, [rx, ry, rw, rh]))
            # 补丁区不得与 frames_ops 的动画区重叠
            for (rx, ry, rw, rh) in regs:
                for (fx, fy, fw, fh) in anim["regions"]:
                    chk(rx + rw <= fx or fx + fw <= rx or ry + rh <= fy or fy + fh <= ry,
                        "state_ops.%s 补丁区 %r 与动画区 %r 重叠" % (key, [rx, ry, rw, rh], [fx, fy, fw, fh]))
        run, stop = so["running"], so["stopped"]
        # running：绿 LED + 「运行中 · 星核重组」+ chips 全部暗牌 + 无 ALARM 红
        chk(any(o[0] == "t" and o[3] == STATE_TEXT_RUN for o in run), "running 缺运行中文案")
        chk(any(o == ["r", sx + 8, sy + 97, 3, 3, SCR["G"]] for o in run), "running 缺绿 LED 芯")
        chk(any(o == ["r", sx + 8, sy + 97, 3, 1, LASER["G"]] for o in run), "running LED 缺高光")
        chk(any(o[0] == "t" and o[3] == STATE_HINT_RUN for o in run), "running 缺右提示")
        chk(not any(o[0] == "r" and o[5] in (ALARM, HOT["2"], HOT["3"], HOT["4"]) for o in run),
            "running 出现红色 chip / 热色高亮")
        chk(not any(o[0] == "t" and o[4] == CREAM_HI for o in run), "running 出现红牌 chip 文字")
        rt = [o for o in run if o[0] == "t" and o[2] < sy + 105]   # 状态行两行文字（不含 chips 文字）
        chk(len(rt) == 2, "running 状态行文本条数 != 2: %d" % len(rt))
        txt, hint = rt[0], rt[1]
        chk(G.tw(txt[3], txt[5]) <= 120 and txt[1] + G.tw(txt[3], txt[5]) + 6 < hint[1] - G.tw(hint[3], hint[5]),
            "running 状态行左右文字相碰/过宽")
        chk(hint[1] <= sx + UW - 7 + 0.01, "running 提示越出面板右边")
        chk(G.tw(hint[3], hint[5]) <= (sx + UW - 7) - (txt[1] + G.tw(txt[3], txt[5])) - 6, "running 提示过宽")
        # stopped：琥珀 LED + 静态停机文案/提示 + 输出满 chip 亮红 + 启动 LED 熄灭；其余与静态逐条一致
        chk(any(o == ["r", sx + 8, sy + 97, 3, 3, SCR["A"]] for o in stop), "stopped 缺琥珀 LED 芯")
        chk(any(o == ["r", sx + 8, sy + 97, 3, 1, HOT["4"]] for o in stop), "stopped LED 缺高光")
        chk(any(o[0] == "t" and o[3] == CUR["status"] for o in stop), "stopped 缺停机状态文字")
        chk(any(o[0] == "t" and o[3] == CUR["hint"] for o in stop), "stopped 缺停机提示文字")
        chk(any(o[0] == "r" and o[5] == ALARM for o in stop), "stopped 缺输出满红牌")
        led_off = [["r", sx + PATCH_RUNLED[0], sy + PATCH_RUNLED[1], PATCH_RUNLED[2], PATCH_RUNLED[3], FIN["l"]],
                   ["r", sx + PATCH_LED_OFF[0], sy + PATCH_LED_OFF[1], PATCH_LED_OFF[2], PATCH_LED_OFF[3], INK],
                   ["r", sx + PATCH_LED_OFF[0] + 1, sy + PATCH_LED_OFF[1] + 1, 1, 1, SCR["T"]]]
        chk(stop[-3:] == led_off, "stopped 末尾 3 条不是启动 LED 熄灭 op")
        # 静态 status/chips 区 op（连续段）与 stopped 去掉 2 条背景覆盖 + 3 条 LED 熄灭后逐条相等
        static_sc = []
        for o in canvas["ops"]:
            if o[0] in ("r", "t"):
                lx, ly = o[1] - sx, o[2] - sy
                if (PATCH_STATUS[0] <= lx < PATCH_STATUS[0] + PATCH_STATUS[2] and PATCH_STATUS[1] <= ly < PATCH_STATUS[1] + PATCH_STATUS[3]) or \
                   (PATCH_CHIPS[0] <= lx < PATCH_CHIPS[0] + PATCH_CHIPS[2] and PATCH_CHIPS[1] <= ly < PATCH_CHIPS[1] + PATCH_CHIPS[3]):
                    static_sc.append(o)
        bg_ops = [["r", sx + PATCH_STATUS[0], sy + PATCH_STATUS[1], PATCH_STATUS[2], PATCH_STATUS[3], FIN["k"]],
                  ["r", sx + PATCH_CHIPS[0], sy + PATCH_CHIPS[1], PATCH_CHIPS[2], PATCH_CHIPS[3], FIN["k"]]]
        patched = [o for o in stop[:-3] if o not in bg_ops]
        chk(patched == static_sc, "stopped 的 status/chips 重绘与静态不一致（%d vs %d）" % (len(patched), len(static_sc)))
        chk(stop[0] == bg_ops[0] and stop[6] == bg_ops[1], "stopped 背景覆盖 op 位置不符")
        # 静态停止示例自检：静态 status / hint / LED / 红牌与 CUR 一致（stopped 复刻的就是静态示例）
        chk(CUR["state"] == "paused" and CUR["status"].startswith("暂停 · 输出满") and
            [t for t, on in CUR["chips"] if on] == ["输出满"], "静态停机示例口径不符")
    max_ops = 0
    for fi, fops in enumerate(anim["frames_ops"]):
        max_ops = max(max_ops, len(fops))
        chk(len(fops) > 0 and len(fops) <= 600, "帧 %d ops 数异常: %d" % (fi, len(fops)))
        for oi, o in enumerate(fops):
            chk(o[0] in ("r", "t", "p", "a"), "anim 非法 op @%d/%d: %r" % (fi, oi, o[0]))
            if o[0] == "r":
                x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
                chk(w > 0 and h > 0, "anim 矩形宽高<=0 @%d/%d" % (fi, oi))
                chk(0 <= x and 0 <= y and x + w <= canvas["w"] and y + h <= canvas["h"],
                    "anim 矩形越界 @%d/%d: %r" % (fi, oi, o))
                chk(c.lower() in allowed, "anim 颜色不在色板 @%d/%d: %r" % (fi, oi, c))
                # 不得进入物品栏
                chk(x + w <= inv["x"] or inv["x"] + inv["w"] <= x or y + h <= inv["y"] or inv["y"] + inv["h"] <= y,
                    "anim 矩形进入物品栏 @%d/%d" % (fi, oi))
                # 每帧所有 op 必须完全落在某个 region 内
                ok = any(rx <= x and ry <= y and x + w <= rx + rw and y + h <= ry + rh
                         for rx, ry, rw, rh in anim["regions"])
                chk(ok, "帧 %d op %d 超出 anim regions: %r" % (fi, oi, o))
            elif o[0] == "t":
                x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
                wtxt = G.tw(s, size, mono=bool(flags & 2))
                xl = x if align == 0 else (x - wtxt / 2.0 if align == 1 else x - wtxt)
                chk(xl >= 0 and xl + wtxt <= canvas["w"] and y >= 0 and y + size <= canvas["h"] + 1,
                    "anim 文字越界 @%d/%d" % (fi, oi))
                chk(c.lower() in allowed, "anim 文字颜色越界 @%d/%d" % (fi, oi))
            else:
                chk(False, "本稿 anim 只用 r/t: @%d/%d" % (fi, oi))
        # 每个 region 的首个相交 op 必须是不透明矩形且完全盖住 region（无残影）
        for (rx, ry, rw, rh) in anim["regions"]:
            first = None
            for o in fops:
                if o[0] == "r" and not (o[1] + o[3] <= rx or rx + rw <= o[1] or o[2] + o[4] <= ry or ry + rh <= o[2]):
                    first = o
                    break
            ok = (first is not None and first[1] <= rx and first[2] <= ry and
                  first[1] + first[3] >= rx + rw and first[2] + first[4] >= ry + rh)
            chk(ok, "帧 %d 的 region %r 未被不透明矩形首覆盖" % (fi, [rx, ry, rw, rh]))
        chk(fops[0] == ["r", 168, 41, 68, 28, SCR["T"]], "帧 %d 首 op 不是玻璃屏覆盖" % fi)
        chk(any(o == ["r", 232, 35, 4, 4, INK] for o in fops), "帧 %d 缺锁定灯覆盖" % fi)
    # 无缝循环：周期函数 + 相邻帧（含 N-1 → 0）柱高跳变 ≤ 2px + 帧 0 == 帧 N
    hs = [spectrum_heights(t) for t in range(ANIM_FRAMES)]
    chk(anim_frame_ops(canvas, ANIM_FRAMES) == anim["frames_ops"][0], "帧 N != 帧 0（非周期）")
    chk(lamp_lit(ANIM_FRAMES) == lamp_lit(0), "锁定灯非周期")
    max_step = 0
    for t in range(ANIM_FRAMES):
        a, b = hs[t], hs[(t + 1) % ANIM_FRAMES]
        max_step = max(max_step, max(abs(x - y) for x, y in zip(a, b)))
    chk(max_step <= 2, "相邻帧柱高跳变过大: %d" % max_step)
    # 帧 N-1 → 帧 0 的连贯性：覆盖 op / 参考线 / 基线一致，逐柱高度跳变 ≤ 2px（上面 max_step 已含回绕）
    f0, fl = anim["frames_ops"][0], anim["frames_ops"][-1]
    chk(f0[:4] == fl[:4], "frame 0 与 frame N-1 覆盖 / 参考线 / 基线不一致")
    chk(f0[0] == ["r", 168, 41, 68, 28, SCR["T"]] and f0[1] == ["r", 169, 42, 66, 26, SCR["S"]],
        "frame 0 覆盖 op 不符")
    chk(isinstance(hs[ANIM_FRAMES - 1], list) and
        max(abs(x - y) for x, y in zip(hs[ANIM_FRAMES - 1], hs[0])) <= 2,
        "frame N-1 → frame 0 柱高跳变过大")
    # 至少存在变化（不是静态重复帧）
    distinct = len({json.dumps(f, ensure_ascii=False) for f in anim["frames_ops"]})
    chk(distinct >= 8, "动画帧过于单一: %d 种" % distinct)
    # 频谱柱在合法区间内（不越出玻璃内屏）
    for t in range(ANIM_FRAMES):
        for h in spectrum_heights(t):
            chk(1 <= h <= PEAK_MAX_H, "柱高越界 t=%d h=%d" % (t, h))
    return errs, max_ops


# ═══════════════════════════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════════════════════════
def main():
    ui_kit = build_ui()
    canvas = G.build_canvas(ui_kit, UW, regions())
    errs = check_all(ui_kit, canvas)
    anim = build_anim(canvas)
    aerrs, anim_max_ops = check_anim(anim, canvas)
    errs += aerrs
    if errs:
        for e in errs:
            print("FAIL:", e)
        raise SystemExit(1)
    # 体积护栏（ANIM.md：panel.json 建议 ≤ 450 KB）
    blob = json.dumps(anim, ensure_ascii=False, separators=(",", ":"))
    if len(blob.encode("utf-8")) > 120 * 1024:
        print("FAIL: anim 体积过大: %d bytes" % len(blob.encode("utf-8")))
        raise SystemExit(1)

    panel = {
        "id": META["id"],
        "no": META["no"],
        "code": META["code"],
        "zh": META["zh"],
        "en": META["en"],
        "uw": UW,
        "fin": META["fin"],
        "power": META["power"],
        "canvas": canvas,
        "anim": anim,
        "info": build_info(),
        "legend": build_legend(),
        "notes": build_notes(),
    }
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(panel, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # 总结
    n_r = sum(1 for o in canvas["ops"] if o[0] == "r")
    n_t = sum(1 for o in canvas["ops"] if o[0] == "t")
    n_p = sum(1 for o in canvas["ops"] if o[0] == "p")
    n_a = sum(1 for o in canvas["ops"] if o[0] == "a")
    print("OK %s %s no=%d uw=%d fin=%s power=%s canvas=%dx%d ui=%d,%d,%d,%d inv=%d,%d,%d,%d ops=%d (r%d t%d p%d a%d)" % (
        META["id"], META["code"], META["no"], UW, META["fin"], META["power"],
        canvas["w"], canvas["h"], canvas["ui"]["x"], canvas["ui"]["y"], canvas["ui"]["w"], canvas["ui"]["h"],
        canvas["inv"]["x"], canvas["inv"]["y"], canvas["inv"]["w"], canvas["inv"]["h"],
        len(canvas["ops"]), n_r, n_t, n_p, n_a))
    print("OK stack=%d (ui %d + gap %d + inv %d) · slots 2+1 · tanks 2 (H₂ 2000 / Ar 1000) · bars 3+3 · chips %d · tabs %d · ports %d" % (
        canvas["ui"]["h"] + canvas["gap"]["h"] + canvas["inv"]["h"], canvas["ui"]["h"], canvas["gap"]["h"], canvas["inv"]["h"],
        len(CUR["chips"]), len(TABS), len(PORTS)))
    print("OK anim fps=%d frames=%d period=%.1fs regions=%s per-frame ops=%d..%d frame0=%d distinct=%d bytes=%d" % (
        anim["fps"], anim["frames"], anim["frames"] / float(anim["fps"]), anim["regions"],
        min(len(f) for f in anim["frames_ops"]), anim_max_ops, len(anim["frames_ops"][0]),
        len({json.dumps(f, ensure_ascii=False) for f in anim["frames_ops"]}), len(blob.encode("utf-8"))))
    print("OK state_ops running=%d ops / stopped=%d ops · patch regions %s · static ops=%d unchanged" % (
        len(anim["state_ops"]["running"]), len(anim["state_ops"]["stopped"]),
        {"status": [43, 103, 198, 9], "chips": [43, 113, 198, 9], "runled": [180, 128, 5, 5]},
        len(canvas["ops"])))
    print("OK static ops sha256=%s (len %d unchanged)" % (
        hashlib.sha256(json.dumps(canvas["ops"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()[:16],
        len(canvas["ops"])))
    print("OK wrote", OUT_PATH)


if __name__ == "__main__":
    main()
