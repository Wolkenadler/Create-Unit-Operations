#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W6 bedrock_forge「基岩合金锻造台 / Bedrock Alloy Forge」定制化 GUI 设计稿生成器
（2026-12-28 · 终局奇观六机 GUI 设计稿 · 沿用「机器GUI定制-20261226 · 1970s 搪瓷仪表盘」口径）

纯设计预览：只读复用 工具/gen_machine_gui_preview.py 的原语与色板（不跑它的 main()，不碰 23 台 DATA/DESIGN），
在 预览/终局奇观GUI-20261228/_work/bedrock_forge/ 输出 panel.json。

跑法：python 预览/终局奇观GUI-20261228/_work/bedrock_forge/gen.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_root(start):
    p = start
    for _ in range(8):
        if os.path.isfile(os.path.join(p, "工具", "gen_machine_gui_preview.py")):
            return p
        np = os.path.dirname(p)
        if np == p:
            break
        p = np
    raise SystemExit("找不到工程根（需包含 工具/gen_machine_gui_preview.py）")


ROOT = _find_root(HERE)
TOOLS = os.path.join(ROOT, "工具")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import gen_machine_gui_preview as G  # noqa: E402  ← 只 import 原语 / 色板

OUT_PATH = os.path.join(HERE, "panel.json")

# ═══════════════════════════════════════════════════════════════════════════
# 机器身份 / 版式常量
# ═══════════════════════════════════════════════════════════════════════════
MID = "bedrock_forge"
NO = 6
TAG = "W6"
ZH = "基岩合金锻造台"
EN = "Bedrock Alloy Forge"
FIN_NAME = "graphite"     # 铸铁黑面板饰面（PAL["graphite"]）
POWER = "hybrid"          # FE + 应力混合动力
UW = 208                  # 机器 UI 面板宽（封顶 208）
PANEL_H = G.PANEL_H       # 134
INV_W, INV_H, INV_GAP = 176, 96, 10

# ═══════════════════════════════════════════════════════════════════════════
# 本机强调色（全部取自 预览/终局奇观-20261228/_work/bedrock_forge/design.md ROUND6 三焦点色）
# ═══════════════════════════════════════════════════════════════════════════
FIRE = {"z": "#6e2413", "1": "#b84a20", "2": "#e07624", "3": "#ee8a2a", "4": "#eebf5c"}   # 熔火橙（焦点①）
QUENCH = {"w": "#2a6a86", "W": "#3a94b6", "U": "#4fc3e8", "y": "#96dcec", "Y": "#c4e8ee"}  # 淬火水蓝（焦点②）
INDIGO = {"i": "#2a2f6a", "I": "#3d4aa8", "j": "#5b6fe8", "J": "#7f92ee", "V": "#9aa8ee"}  # 电光靛蓝（焦点③）

ACC_ORANGE = FIRE["3"]       # #ee8a2a 熔火橙 —— 选中框 / 炉温 / 锻造力 / 高温 LED
ACC_ORANGE_HI = FIRE["4"]    # #eebf5c 橙黄芯
ACC_BLUE = QUENCH["U"]       # #4fc3e8 淬火水蓝
ACC_INDIGO = INDIGO["j"]     # #5b6fe8 电光靛蓝
BELT = G.BELT                # 铸铁黑/深炭褐（仪表窗内机件，与整机 ROUND6 主壳同源）
COPPER = G.COPPER
BRASS = G.BRASS

# ═══════════════════════════════════════════════════════════════════════════
# 9 条装备配方（4 甲 + 5 工具）
#   逐条取自 预览/终局材料与奇观-20261228/index.html「基岩合金锻造台 · 配方」表：
#   材料 / 刻数 / 总 FE / FE/t / 应力 SU / 高温 均与表一致；能力原料归 4 件甲（各 1）。
# ═══════════════════════════════════════════════════════════════════════════
RECIPES = [
    dict(key="helmet", rid="forge_bedrock_helmet", name="基岩合金头盔", slot="头", grp="armor",
         ingot=5, mat="碳化钨", mat_slot="钨", mat_id="tungsten_carbide", ticks=160, fe=64000, fe_t=400, su=64, hot="高温", part=2),
    dict(key="chestplate", rid="forge_bedrock_chestplate", name="基岩合金胸甲", slot="胸", grp="armor",
         ingot=8, mat="铱锭", mat_slot="铱", mat_id="iridium_ingot", ticks=240, fe=96000, fe_t=400, su=96, hot="高温", part=2),
    dict(key="leggings", rid="forge_bedrock_leggings", name="基岩合金护腿", slot="腿", grp="armor",
         ingot=7, mat="碳-碳", mat_slot="碳", mat_id="carbon_carbon", ticks=240, fe=84000, fe_t=350, su=96, hot="高温", part=2),
    dict(key="boots", rid="forge_bedrock_boots", name="基岩合金靴子", slot="靴", grp="armor",
         ingot=4, mat="人工基岩", mat_slot="岩", mat_id="artificial_bedrock", ticks=120, fe=48000, fe_t=400, su=64, hot="高温", part=2),
    dict(key="sword", rid="forge_bedrock_sword", name="基岩合金剑", slot="剑", grp="tool",
         ingot=2, mat=None, mat_slot="", mat_id=None, ticks=160, fe=48000, fe_t=300, su=64, hot="高温", part=1),
    dict(key="pickaxe", rid="forge_bedrock_pickaxe", name="基岩合金镐", slot="镐", grp="tool",
         ingot=3, mat=None, mat_slot="", mat_id=None, ticks=160, fe=48000, fe_t=300, su=64, hot="高温", part=1),
    dict(key="axe", rid="forge_bedrock_axe", name="基岩合金斧", slot="斧", grp="tool",
         ingot=3, mat=None, mat_slot="", mat_id=None, ticks=160, fe=48000, fe_t=300, su=64, hot="高温", part=1),
    dict(key="shovel", rid="forge_bedrock_shovel", name="基岩合金锹", slot="锹", grp="tool",
         ingot=1, mat=None, mat_slot="", mat_id=None, ticks=100, fe=24000, fe_t=240, su=48, hot="高温", part=1),
    dict(key="hoe", rid="forge_bedrock_hoe", name="基岩合金锄", slot="锄", grp="tool",
         ingot=2, mat=None, mat_slot="", mat_id=None, ticks=120, fe=36000, fe_t=300, su=64, hot="高温", part=1),
]
SEL = 1  # 示例选中：胸甲（8 锭 + 铱锭 ×1 + 特种钢件×2；240 刻 / 96,000 FE / 400 FE/t / 96 SU / 高温）

# ═══════════════════════════════════════════════════════════════════════════
# 示例读数（配方数值来自专题表；带「示例」者为设计稿未给出的运行态读数）
# ═══════════════════════════════════════════════════════════════════════════
EX = dict(
    fe_buf=18400, fe_cap=20000,          # 示例：FE 缓冲（上限 20,000 FE = GasMachineBalance.ENERGY_CAPACITY）
    ticks_done=240,                      # 示例：本批已完成 240/240 刻（输出满待取件）
    su_supply=96,                        # 示例：应力供给 96 SU（= 胸甲需求 96 SU）
    temp=1240, temp_max=1400,            # 示例：炉温（保温）
    quench=42, quench_max=90,            # 示例：淬火槽温度
    force=48, force_max=64,              # 示例：锻造力峰值/落锤吨位
)
STATUS = "停机 · 输出满（待取件）"
STATUS_RUN = False

CHIPS = [
    ("缺电", False), ("缺应力", False), ("缺热", False), ("缺料", False),
    ("输出满", True), ("结构未成型", False), ("缺配方", False),
]

# 端口（roles 精确：ITEM_IN / ITEM_OUT / FE / STRESS / CONTROLLER，各 1 个；无流体 / 气体口）
PORT_DEFS = [
    # (面板短标签, LED 色, 角色, 坐标, 朝向)
    ("IN", G.SCR["A"], "ITEM_IN", "(0,0,6)", "S"),
    ("OUT", G.SCR["G"], "ITEM_OUT", "(8,0,6)", "S"),
    ("FE", G.POWER["fe"], "FE", "(0,0,3)", "W"),
    ("STRESS", COPPER["l"], "STRESS", "(8,0,3)", "E"),
    ("K", G.POWER["hybrid"], "CONTROLLER", "(4,0,6)", "S"),
]

BUTTONS = [
    # (x, w, 文本, 激活 / LED)
    (7, 34, "上一件", False),
    (44, 34, "下一件", False),
    (81, 42, "自动", True),
    (126, 44, "取出成品", False),
    (173, 28, "复位", False),
]

# 绘制计数（自检用）
COUNT = dict(recipe_slots=0, recipe_selected=0, input_slots=0, output_slots=0,
             bars_main=0, bars_sig=0, chips=0, chips_on=0, ports=0, tanks=0)


def _pct(v, m):
    return max(0.0, min(100.0, 100.0 * v / m))


def _slot(k, x, y, kind, label, interactive=False, category=None):
    G.draw_slot(k, x, y, kind, label, interactive=interactive, fin_name=FIN_NAME)
    if category:
        COUNT[category] += 1
    if interactive and category == "recipe_slots":
        COUNT["recipe_selected"] += 1


def _slim_bar(k, x, y, w, label, right, pct, color, hi, which):
    G.slim_bar(k, x, y, w, 7, label, right, pct, color, hi)
    COUNT[which] += 1


# ═══════════════════════════════════════════════════════════════════════════
# 面板绘制
# ═══════════════════════════════════════════════════════════════════════════
def draw_recipe_selector(k):
    """区 A：x 7..60 / y 23..91 —— 3×3 配方图标格（4 甲 brass + 5 工具 steel），选中高亮。"""
    fin = G.FIN[FIN_NAME]
    k.t(7, 23, "配方 · 9 件装备", G.fin_txt(FIN_NAME), 6, "l", bold=True)
    sel_slot = None
    for i, r in enumerate(RECIPES):
        x = 7 + (i % 3) * 18
        y = 30 + (i // 3) * 18
        kind = "out" if r["grp"] == "armor" else "used"
        _slot(k, x, y, kind, r["slot"], interactive=(i == SEL), category="recipe_slots")
        if i == SEL:
            sel_slot = (x, y)
    # 选中高亮：黄铜角标亮框（interactive）+ 外圈 1px 熔火橙环
    x, y = sel_slot
    k.r(x - 1, y - 1, 20, 1, ACC_ORANGE)
    k.r(x - 1, y + 18, 20, 1, ACC_ORANGE)
    k.r(x - 1, y - 1, 1, 20, ACC_ORANGE)
    k.r(x + 18, y - 1, 1, 20, ACC_ORANGE)
    # 选中配方摘要
    r = RECIPES[SEL]
    k.t(7, 85, "已选 %s · %d锭+%s+钢×%d" % (r["name"][-2:], r["ingot"], r["mat_slot"], r["part"]),
        ACC_ORANGE_HI, 5, "l", bold=True)


def draw_io_and_bars(k):
    """区 B：x 65..120 / y 23..91 —— 输入 2×2（4 槽上限）+ 输出 1 槽 + FE / 应力 / 进度三条。"""
    fin = G.FIN[FIN_NAME]
    r = RECIPES[SEL]
    k.t(65, 23, "输入 3/4", G.fin_txt(FIN_NAME), 6, "l", bold=True)
    k.t(103, 23, "输出", G.fin_txt(FIN_NAME), 6, "l", bold=True)
    # 输入 4 槽（2×2）：槽 0 基岩合金锭 ×N；槽 1 能力原料 ×1（仅护甲配方）；槽 2 特种钢件 ×N；槽 3 空
    items = {0: ("used", "锭"), 2: ("used", "钢")}
    if r["mat"]:
        items[1] = ("used", r["mat_slot"])
    for i in range(4):
        _slot(k, 65 + (i % 2) * 18, 30 + (i // 2) * 18, *items.get(i, ("empty", "")),
              category="input_slots")
    # 锭数量角标（>1 时）
    if r["ingot"] > 1:
        bx, by = 65, 30
        k.r(bx + 12, by + 10, 6, 7, G.INK)
        k.t(bx + 15, by + 11, str(r["ingot"]), G.CREAM_HI, 5, "c", bold=True, mono=True)
    # 特种钢件数量角标（槽 2：x=83, y=30）
    k.r(83 + 12, 30 + 10, 6, 7, G.INK)
    k.t(83 + 15, 30 + 11, str(r["part"]), G.CREAM_HI, 5, "c", bold=True, mono=True)
    # 输出 1 槽（成品装备 ×1）
    _slot(k, 103, 30, "out", r["slot"], category="output_slots")
    k.t(112, 50, "装备×1", G.CREAM_HI, 4.5, "c")
    # 输出满指示（与高亮 chip 对应）
    k.r(104, 55, 5, 5, G.INK)
    k.r(105, 56, 3, 3, G.ALARM)
    k.r(105, 56, 3, 1, G.HOT["2"])
    k.t(111, 55, "已满", G.CREAM_HI, 4.5, "l", bold=True)
    # 三条读数（FE / 应力 SU / 进度）
    _slim_bar(k, 65, 68, 56, "FE", "18.4k/20k", _pct(EX["fe_buf"], EX["fe_cap"]),
              G.POWER["fe"], G.GBLUE["l"], "bars_main")
    _slim_bar(k, 65, 76, 56, "应力", "%d/%d SU" % (EX["su_supply"], r["su"]),
              _pct(EX["su_supply"], r["su"]), COPPER["l"], COPPER["h"], "bars_main")
    _slim_bar(k, 65, 84, 56, "进度", "%d/%d" % (EX["ticks_done"], r["ticks"]),
              _pct(EX["ticks_done"], r["ticks"]), G.SCR["G"], G.LASER["G"], "bars_main")


def draw_signature_window(k):
    """区 C：x 127..200 / y 23..92 —— 签名仪表窗（黄铜包边 + graphite 窗井 68×64 内区）。
    像素锻厅场景：炉火口（熔火橙）+ 工字横梁/落锤/重砧/灼热坯料（含靛蓝印记）+ 淬火槽（淬火水蓝）
    + 三条读数：锻造力 / 炉温 / 淬火温度 + 高温 LED。"""
    ix, iy, iw, ih = G.window(k, 127, 23, 74, 70)   # 内区 (130, 26, 68, 64)

    # —— 标题条：窗名 + 高温 LED ——
    k.t(ix + 1, iy + 1, "FORGE DECK", G.SCR["A"], 4.5, "l", bold=True, mono=True)
    k.r(ix + 49, iy, 6, 6, G.INK)                    # (179,26)
    k.r(ix + 50, iy + 1, 4, 4, ACC_ORANGE)
    k.r(ix + 50, iy + 1, 4, 1, ACC_ORANGE_HI)
    k.t(ix + iw - 1, iy + 1, "高温", ACC_ORANGE, 5, "r", bold=True)
    k.r(ix + 1, iy + 7, iw - 2, 1, G.SCR["T"])       # 分隔线 y=33

    # —— 像素场景（y 35..58）——
    # ① 左：铸铁锻炉（炉火口炭床火焰）
    fx, fy = ix + 1, iy + 13                         # 131, 39
    k.r(fx, fy, 18, 19, BELT["e"])
    k.r(fx + 1, fy + 1, 16, 17, BELT["d"])
    k.r(fx, fy, 18, 2, BELT["l"])
    k.r(fx, fy, 18, 1, BELT["H"])
    k.r(fx + 1, fy + 4, 16, 1, BELT["e"])            # 砌缝
    ax = fx + 9                                      # 拱心 x=140
    k.r(ax - 2, fy + 5, 5, 1, BELT["e"])             # 拱顶
    k.r(ax - 3, fy + 6, 7, 1, BELT["e"])
    k.r(ax - 4, fy + 7, 9, 12, BELT["e"])
    k.r(ax - 2, fy + 6, 5, 1, FIRE["z"])
    k.r(ax - 3, fy + 7, 7, 11, FIRE["z"])
    k.r(ax - 2, fy + 8, 5, 9, FIRE["1"])
    k.r(ax - 2, fy + 10, 5, 7, FIRE["2"])
    k.r(ax - 1, fy + 12, 3, 5, FIRE["3"])
    k.r(ax, fy + 14, 1, 3, FIRE["4"])
    k.r(ax - 3, fy + 9, 1, 1, FIRE["2"])             # 飞火星
    k.r(ax + 2, fy + 11, 1, 1, FIRE["2"])
    k.r(fx + 2, fy + 10, 2, 2, FIRE["1"])            # 两侧窄送风槽
    k.r(fx + 14, fy + 10, 2, 2, FIRE["1"])

    # ② 中：工字横梁 + 悬臂立柱 + 落锤 + 重砧 + 炽热坯料（锤头正压在坯料上）
    k.r(150, 35, 27, 3, BELT["e"])                   # 横梁 x=150..176, y=35..37
    k.r(151, 35, 25, 1, BELT["h"])
    k.r(151, 36, 25, 1, BELT["m"])
    k.r(151, 37, 25, 1, BELT["k"])
    k.r(171, 37, 5, 21, BELT["e"])                   # 立柱 x=171..175, y=37..57
    k.r(172, 38, 3, 19, BELT["k"])
    k.r(172, 38, 1, 19, BELT["h"])
    k.r(170, 43, 7, 2, BELT["l"])                    # 抱箍
    k.r(170, 43, 7, 1, BELT["H"])
    k.r(169, 55, 8, 3, BELT["e"])                    # 柱脚
    k.r(170, 55, 6, 2, BELT["d"])
    k.r(158, 38, 4, 3, BELT["e"])                    # 落锤·导块/锤颈
    k.r(159, 38, 2, 3, BELT["l"])
    k.r(153, 41, 14, 6, BELT["e"])                   # 落锤·重锤头 x=153..166, y=41..46
    k.r(154, 42, 12, 4, BELT["k"])
    k.r(154, 42, 12, 1, BELT["H"])
    k.r(154, 44, 12, 1, BELT["m"])
    k.r(154, 45, 12, 1, BELT["d"])
    k.r(156, 47, 8, 3, FIRE["1"])                    # 炽热坯料 x=156..163, y=47..49
    k.r(157, 47, 6, 2, FIRE["3"])
    k.r(157, 47, 6, 1, FIRE["4"])
    k.r(159, 49, 3, 1, ACC_INDIGO)                   # 4px 靛蓝合金印记（此处 3×1）
    k.r(151, 46, 1, 1, FIRE["4"])                    # 锤击火星
    k.r(150, 48, 1, 1, FIRE["3"])
    k.r(168, 46, 1, 1, FIRE["4"])
    k.r(152, 50, 17, 3, BELT["e"])                   # 重砧·砧面 x=152..168, y=50..52
    k.r(153, 50, 15, 1, BELT["H"])
    k.r(153, 51, 15, 1, BELT["l"])
    k.r(153, 52, 15, 1, BELT["m"])
    k.r(149, 51, 3, 2, BELT["e"])                    # 砧角
    k.r(150, 51, 2, 1, BELT["h"])
    k.r(157, 53, 8, 2, BELT["e"])                    # 收腰
    k.r(158, 53, 6, 2, BELT["k"])
    k.r(154, 55, 13, 3, BELT["e"])                   # 底脚
    k.r(155, 55, 11, 2, BELT["d"])
    k.r(155, 55, 11, 1, BELT["m"])

    # ③ 右：淬火槽（铸铁槽壁 + 淬火水蓝水面 / 波纹 / 气泡 / 蒸汽 + 铜冷却带）
    tx0, ty0 = ix + 49, iy + 19                      # 179, 45
    k.r(tx0, ty0, 18, 13, BELT["e"])                 # x=179..196, y=45..57
    k.r(tx0, ty0, 18, 2, BELT["l"])                  # 槽沿
    k.r(tx0, ty0, 18, 1, BELT["H"])
    k.r(tx0 + 1, ty0 + 2, 16, 9, G.SCR["S"])         # 槽内 y=47..55
    k.r(tx0 + 1, ty0 + 4, 16, 7, QUENCH["w"])        # 水体 y=49..55
    k.r(tx0 + 1, ty0 + 4, 16, 2, QUENCH["W"])        # 水面
    k.r(tx0 + 3, ty0 + 4, 3, 1, QUENCH["U"])         # 波纹
    k.r(tx0 + 7, ty0 + 5, 4, 1, QUENCH["U"])
    k.r(tx0 + 12, ty0 + 4, 3, 1, QUENCH["U"])
    k.r(tx0 + 2, ty0 + 4, 1, 1, QUENCH["y"])         # 泡沫
    k.r(tx0 + 9, ty0 + 4, 1, 1, QUENCH["y"])
    k.r(tx0 + 4, ty0 + 8, 1, 1, QUENCH["y"])         # 气泡
    k.r(tx0 + 11, ty0 + 7, 1, 1, QUENCH["y"])
    k.r(tx0 - 1, ty0 + 5, 1, 4, COPPER["l"])         # 铜冷却带
    k.r(tx0 + 18, ty0 + 5, 1, 4, COPPER["m"])
    k.r(182, 42, 1, 2, QUENCH["y"])                  # 淬火蒸汽
    k.r(185, 40, 1, 2, QUENCH["Y"])
    k.r(189, 41, 1, 2, QUENCH["y"])
    k.r(193, 43, 1, 1, QUENCH["Y"])
    k.r(131, 58, 66, 1, BELT["e"])                   # 地面线

    # —— 三条签名读数条 ——
    _slim_bar(k, ix + 2, iy + 34, iw - 4, "锻造力", "%d t" % EX["force"],
              _pct(EX["force"], EX["force_max"]), ACC_ORANGE, ACC_ORANGE_HI, "bars_sig")
    _slim_bar(k, ix + 2, iy + 43, iw - 4, "炉温", "1 240°C",
              _pct(EX["temp"], EX["temp_max"]), ACC_ORANGE, ACC_ORANGE_HI, "bars_sig")
    _slim_bar(k, ix + 2, iy + 52, iw - 4, "淬火温度", "%d°C" % EX["quench"],
              _pct(EX["quench"], EX["quench_max"]), QUENCH["W"], ACC_BLUE, "bars_sig")
    k.t(ix + 2, iy + 59, "≥1100°C 高温 · 需 %d SU" % RECIPES[SEL]["su"], G.GRAPHITE["l"], 4.5, "l")


def draw_status_and_ports(k):
    """状态行 y 96..101：LED + 停机状态（左） + 5 个端口 LED（右，按 roles）。"""
    fin = G.FIN[FIN_NAME]
    k.r(7, 96, 5, 5, G.INK)
    k.r(8, 97, 3, 3, G.SCR["A"])
    k.r(8, 97, 3, 1, G.HOT["4"])
    k.t(16, 96, STATUS, G.fin_txt(FIN_NAME), 6, "l", bold=True)
    # 端口条（右对齐到 uw-7=201）
    size = 4.5
    x = UW - 7
    for label, col, _role, _pos, _face in reversed(PORT_DEFS):
        w = G.tw(label, size, mono=True)
        x -= w
        k.t(x, 97, label, G.CREAM_HI, size, "l", mono=True)
        dx = x - 2 - 5
        k.r(dx, 96, 5, 5, G.INK)
        k.r(dx + 1, 97, 3, 3, col)
        k.r(dx + 1, 97, 3, 1, G.CREAM_HI)
        COUNT["ports"] += 1
        x = dx - 3
    x -= G.tw("端口", size)
    k.t(x, 97, "端口", G.CREAM_HI, size, "l", bold=True)


def _chip_layout():
    """停机 chips 布局（面板局部坐标）：[(x, y, w, h, txt, on), ...]。"""
    x0, y, h, w = 7, 106, 7, UW - 14
    gap = 2
    ws = [G.tw(t, 5) + 4 for t, _on in CHIPS]
    if sum(ws) + gap * (len(ws) - 1) > w:
        gap = 1
    total = sum(ws) + gap * (len(ws) - 1)
    assert total <= w, ("chips overflow", total, w)
    out = []
    cx = x0
    for (txt, on), cw in zip(CHIPS, ws):
        out.append((cx, y, cw, h, txt, on))
        cx += cw + gap
    return out


def draw_chips(k):
    """停机 chips（y=106..112，7 高）：亮红 = 当前示例停机原因，其余暗牌。"""
    fin = G.FIN[FIN_NAME]
    light = FIN_NAME in G.LIGHT_FIN
    for cx, y, cw, ch, txt, on in _chip_layout():
        COUNT["chips"] += 1
        if on:
            COUNT["chips_on"] += 1
            k.r(cx, y, cw, ch, G.INK)
            k.r(cx + 1, y + 1, cw - 2, 5, G.ALARM)
            k.r(cx + 1, y + 1, cw - 2, 1, G.HOT["2"])
            k.t(cx + cw / 2.0, y + 1, txt, G.CREAM_HI, 5, "c", bold=True)
        else:
            k.r(cx, y, cw, ch, G.GRAPHITE["d"] if not light else fin["e"])
            k.r(cx + 1, y + 1, cw - 2, 5, G.GRAPHITE["e"] if not light else fin["m"])
            k.t(cx + cw / 2.0, y + 1, txt, G.CREAM_HI if not light else G.INK, 5, "c")


def draw_buttons(k):
    """底部静态按钮（y=116..128）：「自动」为激活态（黄铜键帽 + 绿 LED）。"""
    fin = G.FIN[FIN_NAME]
    y, h = 116, 13
    for bx, bw, txt, active in BUTTONS:
        if active:
            G.plate(k, bx, y, bw, h, BRASS["l"], COPPER["d"], BRASS["h"], BRASS["m"], cut=1)
            # LED 绿（自动）
            lx = bx + 12
            k.r(lx, y + 4, 5, 5, G.INK)
            k.r(lx + 1, y + 5, 3, 3, G.SCR["G"])
            k.r(lx + 1, y + 5, 3, 1, G.LASER["G"])
            k.t(lx + 7, y + 4, txt, G.INK, 6, "l", bold=True)
        else:
            G.plate(k, bx, y, bw, h, fin["l"], fin["e"], fin["h"], fin["d"], cut=1)
            k.t(bx + bw / 2.0, y + 4, txt, G.INK, 6, "c", bold=True)


def build_ui():
    fin = G.FIN[FIN_NAME]
    k = G.Kit(UW, PANEL_H)
    # 面板搪瓷底板（3px 切角）+ 左侧 2px 混合动力强调条
    G.plate(k, 0, 0, UW, PANEL_H, fin["k"], fin["e"], fin["h"], fin["d"], cut=3)
    k.r(3, G.BODY_Y, 2, PANEL_H - 30, G.POWER[POWER])
    # 标题铭牌（W6 + 中文 + 英文副标 + 混合动力徽标）
    G.draw_header(k, {"no": TAG, "name": ZH, "en": EN}, {"fin": FIN_NAME, "power": POWER}, UW)
    draw_recipe_selector(k)
    draw_io_and_bars(k)
    draw_signature_window(k)
    draw_status_and_ports(k)
    draw_chips(k)
    draw_buttons(k)
    return k


# ═══════════════════════════════════════════════════════════════════════════
# 预计算帧动画（ANIM_R2 收紧口径 · 8fps · 16 帧 = 2.0 s 循环 · 整画布坐标）
#   静态 canvas.ops 逐字节不动。绘制顺序：canvas.ops → state_ops[状态] →（运行中）frames_ops[f]。
#   —— anim.state_ops（状态补丁，画在静态之后、frames_ops 之前）——：
#     running：覆盖状态行左段 + 停机 chips 区 → 绿 LED +「运行中 · 锻造胸甲」+ 7 chips 全暗牌
#              （无红高亮；底部「自动」模式键 LED 在静态已是绿 = 自动续锻模式，不动）
#     stopped：覆盖同两区 → 琥珀 LED +「停机 · 输出满（待取件）」+「输出满」红牌（等效重绘，
#              与第一版静态停机示例逐像素一致；「自动」仍为模式键）
#   —— frames_ops（仅保留有工艺/机构意义的运动；已删：炉口炭火 A/B 闪烁）——：
#     regions（画布坐标 = 面板局部 + (38, 8)）：
#       R1 落锤 [191, 46, 14, 9]  = 面板局部 (153, 38, 14, 9) 底 GRAPHITE["e"]
#       R2 坯料 [194, 55,  8, 3]  = 面板局部 (156, 47,  8, 3) 底 GRAPHITE["e"]
#     落锤行程 3px：锤头 y 41→38（上提 3px，钢颈 3→0px 收回横梁下），1px/帧，无缝回卷；
#     第 14 帧砸到砧面（f14=0, f15=0 稍停），f14~f15 坯料余温增亮 2 帧（← 冲击）。
# ═══════════════════════════════════════════════════════════════════════════
ANIM_FPS = 8
ANIM_FRAMES = 16
# 16 帧一循环：底部停 5 帧（f14,f15,f0,f1,f2）→ 提升 5 帧（1,1,2,2,3）→ 顶部停 5 帧（f7..f11）→ 下落 3 帧（2,1,0）
ANIM_LIFT = [0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3, 2, 1, 0, 0]
ANIM_IMPACT = (14, 15)        # 触砧帧 + 余温增亮 1 帧（f14 落地，f15 余温）

# 画布坐标 regions（顺序 = 每帧前 2 个覆盖 op 的顺序；只覆盖落锤 + 坯料）
ANIM_UI_OFFSET = (38, 8)
ANIM_REGIONS = [
    (191, 46, 14, 9),    # R1 落锤（锤头 + 导柱钢颈）
    (194, 55, 8, 3),     # R2 炽热坯料（触砧余温）
]
ANIM_REGION_BG = [G.GRAPHITE["e"], G.GRAPHITE["e"]]

# 运行 / 停机状态补丁（ANIM_R2 state_ops）——面板局部区域 + 画布坐标区域
RUN_STATUS = "运行中 · 锻造胸甲"
STATE_REGIONS_UI = [
    (7, 94, 95, 10),    # 状态行左段（LED + 状态文字；右缘 102 < 端口条「端口」左缘 104.2）
    (7, 105, 156, 9),   # 停机 chips 带（7 chips：x 7..161, y 106..112）
]
STATE_REGIONS = [(x + 38, y + 8, w, h) for (x, y, w, h) in STATE_REGIONS_UI]

# 运行/停机补丁不得触碰的区域（画布坐标）：配方格 / 槽位与主读数 / 签名窗 / 底部按钮 / 物品栏
FORBIDDEN_UI = [
    (5, 22, 58, 70),     # 区 A 配方选择
    (63, 22, 59, 70),    # 区 B 输入/输出槽 + 主读数条
    (127, 23, 74, 70),   # 区 C 签名仪表窗（含落锤/坯料动画区）
    (7, 116, 194, 13),   # 底部按钮
]
FORBIDDEN = [(x + 38, y + 8, w, h) for (x, y, w, h) in FORBIDDEN_UI] + [(54, 152, 176, 96)]

# 静态 canvas.ops 指纹（第一版静态；ANIM_R2 起保持不变）
STATIC_OPS_N = 2330
STATIC_OPS_SHA256 = "4a80beee2f2515c6a3d62442bff5555d4427b889c53cb2197a08234c11b71c4f"


def anim_bright(f):
    return f in ANIM_IMPACT


def _rects_intersect(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _led_ops(ops, x, y, col, hi):
    """与静态状态 LED 同画法：5×5 INK 框 + 3×3 色芯 + 顶行亮线（画布坐标）。"""
    ops.append(["r", x, y, 5, 5, G.INK])
    ops.append(["r", x + 1, y + 1, 3, 3, col])
    ops.append(["r", x + 1, y + 1, 3, 1, hi])


def _emit_chips(ops, on_override=None):
    """把 chips 带重绘进 ops（画布坐标）。on_override: None=按 CHIPS 原样；False=全暗牌；
    也可传 int 仅该序号的 chip 亮红。"""
    for i, (cx, cy, cw, ch, txt, on) in enumerate(_chip_layout()):
        if on_override is None:
            on_f = on
        elif on_override is False:
            on_f = False          # 注意 bool 是 int 子类：False==0，必须显式分支
        else:
            on_f = (i == int(on_override))
        x = int(round(cx + 38))
        y = int(round(cy + 8))
        cw_i = int(round(cw))
        ch_i = int(round(ch))
        if on_f:
            ops.append(["r", x, y, cw_i, ch_i, G.INK])
            ops.append(["r", x + 1, y + 1, cw_i - 2, 5, G.ALARM])
            ops.append(["r", x + 1, y + 1, cw_i - 2, 1, G.HOT["2"]])
            ops.append(["t", round(float(x + cw / 2.0), 1), y + 1, txt, G.CREAM_HI, 5, 1, 1])
        else:
            ops.append(["r", x, y, cw_i, ch_i, G.GRAPHITE["d"]])
            ops.append(["r", x + 1, y + 1, cw_i - 2, 5, G.GRAPHITE["e"]])
            ops.append(["t", round(float(x + cw / 2.0), 1), y + 1, txt, G.GRAPHITE["l"], 5, 0, 1])


def _state_ops_running():
    """运行态补丁：绿 LED +「运行中 · 锻造胸甲」+ 7 chips 全暗牌（无红高亮）。"""
    fin = G.FIN[FIN_NAME]
    ops = []
    # ① 状态行左段：整块覆盖 → 绿 LED + 状态文字
    sx, sy, sw, sh = STATE_REGIONS[0]
    ops.append(["r", sx, sy, sw, sh, fin["k"]])
    _led_ops(ops, sx, sy + 2, G.SCR["G"], G.LASER["G"])                 # ui (7, 96)
    ops.append(["t", round(float(sx + 9), 1), sy + 2, RUN_STATUS, G.fin_txt(FIN_NAME), 6, 1, 0])  # ui (16, 96)
    # ② chips 带：整块覆盖 → 7 chips 全暗牌
    cx, cy, cw, ch = STATE_REGIONS[1]
    ops.append(["r", cx, cy, cw, ch, fin["k"]])
    _emit_chips(ops, on_override=False)
    return ops


def _state_ops_stopped():
    """停机态补丁（与静态停机示例等效重绘）：琥珀 LED +「停机 · 输出满（待取件）」+「输出满」红牌。"""
    fin = G.FIN[FIN_NAME]
    ops = []
    sx, sy, sw, sh = STATE_REGIONS[0]
    ops.append(["r", sx, sy, sw, sh, fin["k"]])
    _led_ops(ops, sx, sy + 2, G.SCR["A"], G.HOT["4"])                   # ui (7, 96)
    ops.append(["t", round(float(sx + 9), 1), sy + 2, STATUS, G.fin_txt(FIN_NAME), 6, 1, 0])      # ui (16, 96)
    cx, cy, cw, ch = STATE_REGIONS[1]
    ops.append(["r", cx, cy, cw, ch, fin["k"]])
    _emit_chips(ops, on_override=None)                                  # 输出满 red，其余暗牌
    return ops


def _anim_frame_ops(f):
    """返回第 f 帧叠加 ops（整画布坐标）：先 2 个区域覆盖矩形，再逐区重绘该帧元素。"""
    ox, oy = ANIM_UI_OFFSET
    ops = []
    # ① 先整块覆盖全部 region（各 1 个不透明矩形，完全盖住 region，无残影）
    for (rx, ry, rw, rh), bg in zip(ANIM_REGIONS, ANIM_REGION_BG):
        ops.append(["r", rx, ry, rw, rh, bg])

    def R(x, y, w, h, c):          # 面板局部坐标 → 画布坐标
        ops.append(["r", x + ox, y + oy, w, h, c])

    # ② R1 落锤：锤头 6px 高，y 随 lift 上提；导柱钢颈（3px 高）自横梁底 y=38 伸出 3-lift px
    lift = ANIM_LIFT[f]
    hy = 41 - lift
    rod_h = 3 - lift
    if rod_h > 0:
        R(158, 38, 4, rod_h, BELT["e"])
        R(159, 38, 2, rod_h, BELT["l"])
    R(153, hy, 14, 6, BELT["e"])
    R(154, hy + 1, 12, 4, BELT["k"])
    R(154, hy + 1, 12, 1, BELT["H"])
    R(154, hy + 3, 12, 1, BELT["m"])
    R(154, hy + 4, 12, 1, BELT["d"])

    # ③ R2 炽热坯料：常色 = 静态基线；触砧帧 f14~f15 余温增亮（同套熔火橙色阶上提 1 档）
    if not anim_bright(f):
        R(156, 47, 8, 3, FIRE["1"])
        R(157, 47, 6, 2, FIRE["3"])
        R(157, 47, 6, 1, FIRE["4"])
    else:
        R(156, 47, 8, 3, FIRE["2"])
        R(157, 47, 6, 2, FIRE["4"])
        R(158, 49, 5, 1, FIRE["3"])
    R(159, 49, 3, 1, ACC_INDIGO)   # 4px 靛蓝合金印记（不变）
    return ops


def build_anim():
    frames_ops = [_anim_frame_ops(f) for f in range(ANIM_FRAMES)]
    return {
        "fps": ANIM_FPS,
        "frames": ANIM_FRAMES,
        "summary": ("运行中（state_ops.running + 循环播 frames_ops）：签名仪表窗内落锤（重锤头 + 导柱钢颈）沿横梁下方导柱上下往复 3px，"
                    "8fps · 16 帧一循环（2.0 s / 锤，每帧 1px：底部触砧停 5 帧 f14,f15,f0,f1,f2 + 提锤 5 帧 f3..f7 + 顶部停 5 帧 f7..f11 + 下落 3 帧 f12..f14）；"
                    "第 14 帧砸到砧面、第 14~15 帧炽热坯料余温增亮 2 帧（← 加工循环 / 冲击）；"
                    "状态行补成绿 LED +「运行中 · 锻造胸甲」，停机 chips 全部暗牌。"
                    "已停机（只画 state_ops.stopped、不叠动画帧）：琥珀 LED +「停机 · 输出满（待取件）」+ 输出满红牌，机构冻结在第 0 帧（锤头压在坯料上）。"
                    "已删纯氛围动画：炉口炭火 A/B 闪烁（现为静态）。"),
        "binding": [
            "落锤升降 ← 运行态 + 加工循环相位（BE：running / 当前配方 Progress 与 RequiredTicks；示例行程 3px：提升 1,1,2,2,3 → 顶部停 → 下落 2,1,0；第 14 帧触砧；16 帧循环 = 2.0 s；停机冻结第 0 帧）",
            "坯料余温增亮 ← 落锤触砧冲击帧（f14 = 触砧、f15 = 余温 1 帧，共 2 帧；其余帧同静态）",
            "运行/停机状态补丁 ← BE 运行态（state_ops：running = 绿 LED +「运行中 · 锻造胸甲」+ chips 全暗；stopped = 琥珀 LED +「停机 · 输出满（待取件）」+ 输出满红牌）",
        ],
        "static": [
            "标题铭牌 / 动力徽标 / 配方选择 3×3 格与选中橙环 / 输入输出槽与角标 / FE·应力·进度三条主读数 / 三条签名读数条与窗标题、高温 LED / 端口 LED / 底部按钮 / 物品栏静止；炉口炭火、铁砧、立柱、横梁、淬火槽与蒸汽均静止（炭火闪烁已按 ANIM_R2 删除）",
        ],
        "state_ops": {
            "running": _state_ops_running(),
            "stopped": _state_ops_stopped(),
        },
        "regions": [list(r) for r in ANIM_REGIONS],
        "frames_ops": frames_ops,
    }


def validate_anim(anim, canvas, ui, canvas_ops_sha, total_bytes):
    errs = []

    def chk(cond, msg):
        if not cond:
            errs.append(msg)

    W, H = canvas["w"], canvas["h"]
    chk(anim["fps"] == 8, "fps != 8")
    chk(anim["frames"] == 16 and anim["frames"] == len(anim["frames_ops"]), "frames != 16 / len 不一致")
    chk(anim["frames"] in (16, 24, 32), "frames 非 16/24/32")
    regs = [tuple(r) for r in anim["regions"]]
    chk(regs == ANIM_REGIONS == [(191, 46, 14, 9), (194, 55, 8, 3)], "regions 与设计不一致（应只含落锤+坯料）")
    for (rx, ry, rw, rh) in regs:
        chk(0 <= rx and 0 <= ry and rx + rw <= W and ry + rh <= H, "region 越界")
    # 静态指纹（逐字节不变）
    chk(canvas_ops_sha == STATIC_OPS_SHA256, "静态 canvas.ops 已被改动（sha 不符）")
    chk(len(canvas["ops"]) == STATIC_OPS_N, "静态 ops 数变化")

    # 像素栅格工具
    static_r = [(o[1], o[2], o[3], o[4], o[5]) for o in canvas["ops"] if o[0] == "r"]

    def grid(rects, base=None):
        g = [list(r) for r in base] if base is not None else [[None] * W for _ in range(H)]
        for (x, y, ww, hh, c) in rects:
            for yy in range(y, y + hh):
                row = g[yy]
                for xx in range(x, x + ww):
                    row[xx] = c
        return g

    g_static = grid(static_r)

    # —— state_ops 自检 ——
    so = anim.get("state_ops")
    chk(isinstance(so, dict) and set(so.keys()) == {"running", "stopped"}, "state_ops 必须恰含 running / stopped 两键")
    if isinstance(so, dict) and set(so.keys()) == {"running", "stopped"}:
        for key in ("running", "stopped"):
            ops = so[key]
            chk(isinstance(ops, list) and len(ops) > 0, "state_ops.%s 为空" % key)
            chk(len(ops) <= 600, "state_ops.%s ops > 600" % key)
            # 覆盖规则：对每个状态区，首个与其相交的 op 必须是不透明矩形且完全盖住该区
            for ri, (rx, ry, rw, rh) in enumerate(STATE_REGIONS):
                first = None
                for o in ops:
                    if o[0] == "r":
                        box = (o[1], o[2], o[3], o[4])
                    elif o[0] == "t":
                        bb = _text_bbox(o)
                        box = (int(bb[0]), int(bb[1]), max(1, int(bb[2] - bb[0] + 0.999)), max(1, int(bb[3] - bb[1] + 0.999)))
                    else:
                        continue
                    if _rects_intersect(box, (rx, ry, rw, rh)):
                        first = (o, box)
                        break
                chk(first is not None, "state_ops.%s 未覆盖状态区 %d" % (key, ri))
                if first is not None:
                    o, box = first
                    chk(o[0] == "r" and o[1] <= rx and o[2] <= ry and o[1] + o[3] >= rx + rw and o[2] + o[4] >= ry + rh,
                        "state_ops.%s 状态区 %d 的首个覆盖 op 不是整块不透明矩形" % (key, ri))
            # 所有 op 合法 / 在界内 / 只落在状态区 / 颜色来自面板色板
            for o in ops:
                chk(isinstance(o, list) and o and o[0] in ("r", "t", "p", "a"), "state_ops.%s 非法 op" % key)
                if o[0] == "r":
                    x, y, ww, hh, c = o[1], o[2], o[3], o[4], o[5]
                    chk(_is_hex(c), "state_ops.%s 颜色非法 %r" % (key, c))
                    chk(0 <= x and 0 <= y and x + ww <= W and y + hh <= H, "state_ops.%s r 越界" % key)
                    inside = any(x >= rx and y >= ry and x + ww <= rx + rw and y + hh <= ry + rh
                                 for (rx, ry, rw, rh) in STATE_REGIONS)
                    chk(inside, "state_ops.%s r 越出状态区: %r" % (key, o))
                    for fb in FORBIDDEN:
                        chk(not _rects_intersect((x, y, ww, hh), fb), "state_ops.%s 触碰禁用区域" % key)
                elif o[0] == "t":
                    chk(_is_hex(o[4]), "state_ops.%s 文字颜色非法" % key)
                    bb = _text_bbox(o)
                    inside = any(bb[0] >= rx - 0.01 and bb[1] >= ry and bb[2] <= rx + rw + 0.01 and bb[3] <= ry + rh + 0.01
                                 for (rx, ry, rw, rh) in STATE_REGIONS)
                    chk(inside, "state_ops.%s 文字越出状态区: %r" % (key, o[3]))
                    # 状态行文字不得压到右侧端口条（端口条画布 x ≥ 142.2；状态行区右缘 140）
                    if bb[1] < STATE_REGIONS[0][1] + STATE_REGIONS[0][3] and bb[3] > STATE_REGIONS[0][1]:
                        chk(bb[2] <= 140.01, "state_ops.%s 状态行文字压到端口条: %r" % (key, o[3]))
            # 文字互不重叠
            tb = [(o, _text_bbox(o)) for o in ops if o[0] == "t"]
            for a in range(len(tb)):
                for b in range(a + 1, len(tb)):
                    oa, ba = tb[a]
                    ob, bb2 = tb[b]
                    if min(ba[2], bb2[2]) - max(ba[0], bb2[0]) > 0.5 and min(ba[3], bb2[3]) - max(ba[1], bb2[1]) > 0.5:
                        errs.append("state_ops.%s 文字重叠: %r ↔ %r" % (key, oa[3], ob[3]))
        # running 结果检查
        run_r = [(o[1], o[2], o[3], o[4], o[5]) for o in so["running"] if o[0] == "r"]
        chk(all(o[0] == "r" or o[0] == "t" for o in so["running"]), "state_ops.running 仅允许 r/t")
        g_run = grid(run_r, g_static)
        tx, ty, tw_, th_ = STATE_REGIONS[0]
        chk(g_run[ty + 4][tx + 1] == G.SCR["G"], "running 状态 LED 应为绿 SCR['G']")
        chk(g_run[ty + 4][tx + 1] != g_static[ty + 4][tx + 1], "running 状态 LED 应与静态琥珀不同")
        run_texts = [o[3] for o in so["running"] if o[0] == "t"]
        chk(RUN_STATUS in run_texts and RUN_STATUS.startswith("运行中 · "), "running 缺状态文字「%s」" % RUN_STATUS)
        # chips 带内不得有红高亮（ALARM / HOT['2'] 顶行）→ 检查像素色与 op 色
        cx0, cy0, cw0, ch0 = STATE_REGIONS[1]
        red_px = 0
        for yy in range(cy0, cy0 + ch0):
            for xx in range(cx0, cx0 + cw0):
                if g_run[yy][xx] in (G.ALARM, G.HOT["2"], G.HOT["1"]):
                    red_px += 1
        chk(red_px == 0, "running 的 chips 带仍含红色高亮像素 %d" % red_px)
        reds = {G.ALARM, G.HOT["1"], G.HOT["2"], G.HOT["3"], G.HOT["4"]}
        for o in so["running"]:
            if o[0] == "r":
                chk(o[5] not in reds, "running 使用了红色/热色 op: %r" % (o,))
        # running 与帧动画区域互不重叠
        for a in STATE_REGIONS:
            for b in ANIM_REGIONS:
                chk(not _rects_intersect(a, b), "state_ops 区域与 frames_ops 区域重叠")
        # stopped 结果 == 静态停机示例（像素一致，含琥珀 LED + 文本 + 输出满红牌）
        st_r = [(o[1], o[2], o[3], o[4], o[5]) for o in so["stopped"] if o[0] == "r"]
        g_stop = grid(st_r, g_static)
        chk(g_stop == g_static, "stopped 补丁结果与静态停机示例不一致")
        chk(STATUS in [o[3] for o in so["stopped"] if o[0] == "t"], "stopped 缺状态文字「%s」" % STATUS)
        chk(any(o[0] == "r" and o[5] == G.SCR["A"] for o in so["stopped"]), "stopped 状态 LED 应为琥珀 SCR['A']")
        chk(any(o[0] == "r" and o[5] == G.ALARM for o in so["stopped"]), "stopped 应含 ALARM 红牌 chip")
        # 状态补丁只改状态区：running 与静态的像素差必须全部落在 STATE_REGIONS 内
        for yy in range(H):
            for xx in range(W):
                if g_run[yy][xx] != g_static[yy][xx]:
                    inside = any(xx >= rx and yy >= ry and xx < rx + rw and yy < ry + rh
                                 for (rx, ry, rw, rh) in STATE_REGIONS)
                    if not inside:
                        errs.append("running 改动越出状态区 @(%d,%d)" % (xx, yy))
                        break
            else:
                continue
            break

    # —— frames_ops 自检 ——
    for f, ops in enumerate(anim["frames_ops"]):
        chk(len(ops) <= 600, "第 %d 帧 ops > 600" % f)
        chk(all(o[0] == "r" for o in ops), "第 %d 帧应仅含 r op" % f)
        chk(ops[0][0] == "r" and ops[1][0] == "r", "第 %d 帧前 2 op 不是区域覆盖矩形" % f)
        for i, ((rx, ry, rw, rh), bg) in enumerate(zip(regs, ANIM_REGION_BG)):
            chk(ops[i] == ["r", rx, ry, rw, rh, bg], "第 %d 帧 region %d 覆盖 op 不符" % (f, i))
        for o in ops:
            chk(isinstance(o, list) and o and o[0] in ("r", "t", "p", "a"), "第 %d 帧非法 op" % f)
            if o[0] == "r":
                x, y, ww, hh, c = o[1], o[2], o[3], o[4], o[5]
                chk(_is_hex(c), "第 %d 帧颜色非法 %r" % (f, c))
                chk(0 <= x and 0 <= y and x + ww <= W and y + hh <= H, "第 %d 帧 r 越界 %r" % (f, o))
                inside = any(x >= rx and y >= ry and x + ww <= rx + rw and y + hh <= ry + rh
                             for (rx, ry, rw, rh) in regs)
                chk(inside, "第 %d 帧 r 越出动画 region: %r" % (f, o))
    # frame0 == 静态基线、逐帧无残影
    g_prev = None
    for f, ops in enumerate(anim["frames_ops"]):
        fr = [(o[1], o[2], o[3], o[4], o[5]) for o in ops if o[0] == "r"]
        g_over_static = grid(fr, g_static)
        if f == 0:
            chk(g_over_static == g_static, "frame 0 与静态基线不一致（覆盖/重绘不等价）")
        if g_prev is not None:
            g_over_prev = grid(fr, g_prev)
            chk(g_over_prev == g_over_static, "第 %d 帧有残影（叠在前一帧上 ≠ 叠在静态上）" % f)
        g_prev = g_over_static
    # 循环无缝：lift 逐帧步长 ≤1（含 f15→f0）；触砧帧 / 行程
    for f in range(ANIM_FRAMES):
        d = abs(ANIM_LIFT[(f + 1) % ANIM_FRAMES] - ANIM_LIFT[f])
        chk(d <= 1, "lift 步长 >1 于 f=%d→%d" % (f, (f + 1) % ANIM_FRAMES))
    chk(ANIM_LIFT[ANIM_FRAMES - 1] == 0 and ANIM_LIFT[0] == 0, "回卷帧 lift 不连续")
    chk(ANIM_IMPACT == (14, 15), "触砧帧应为 (14,15)")
    chk(max(ANIM_LIFT) == 3, "落锤行程应为 3px（3~5px 下限）")
    # 第 14 帧（触砧）坯料增亮；帧 ops 不再触及炉口区（炭火闪烁已删，炉口在 frames_ops 中不出现）
    chk(any(o[1] == 195 and o[2] == 55 and o[3] == 6 and o[4] == 2 and o[5] == FIRE["4"]
            for o in anim["frames_ops"][14]), "第 14 帧坯料应增亮（FIRE 4 体）")
    chk(all(not _rects_intersect((o[1], o[2], o[3], o[4]), (174, 52, 9, 13))
            for ops in anim["frames_ops"] for o in ops if o[0] == "r"),
        "frames_ops 不应再覆盖炉口区（删炭火闪烁）")
    # 体积
    chk(total_bytes <= 450 * 1024, "panel.json 超过 450 KB: %d" % total_bytes)
    return errs


# ═══════════════════════════════════════════════════════════════════════════
# 数据 / 面板元信息
# ═══════════════════════════════════════════════════════════════════════════
def build_info():
    r = RECIPES[SEL]
    info = [
        {"label": "定位", "text": "W6 基岩合金锻造台（Bedrock Alloy Forge）· 9×7×6 终局锻造大厅 · 纯物品机（无流体/气体口）· 9 条装备配方（4 甲 + 5 工具）· FE + 应力混合动力。"},
        {"label": "标题铭牌", "text": "x 5..202 / y 4..20：W6 黄铜编号 + 中文名（9px）+ 英文副标（5px mono）+ 右上 36×13 混合动力徽标（FE+应力 紫 #8a6fc8）；左缘 2px 紫强调条。"},
        {"label": "配方选择区（区 A）", "text": "x 7..60 / y 23..91：3×3 只读图标格（头/胸/腿/靴 4 甲黄铜瓦片 + 剑/镐/斧/锹/锄 5 工具钢灰瓦片）；选中「胸甲」= 黄铜角标亮框 + 外圈 1px 熔火橙 #ee8a2a；下方 5px 行「已选 胸甲 · 8锭+铱+钢×2」。"},
        {"label": "输入 / 输出槽（区 B）", "text": "x 65..120 / y 23..66：输入 2×2 四槽（上限 4 种物品）：槽 0 基岩合金锭×8（角标 8）、槽 1 铱×1（能力原料）、槽 2 特种钢件×2（角标 2，全部 9 条配方都要）、槽 3 空；输出单槽（成品装备×1）显示「胸」+ 红色「已满」LED。"},
        {"label": "读数条（区 B 下）", "text": "x 65..120 / y 68..90：FE 18.4k/20k（92%，冷蓝 #4a86c8）· 应力 96/96 SU（100%，铜）· 进度 240/240 刻（100%，绿）。"},
        {"label": "签名仪表窗", "text": "x 127..200 / y 23..92（黄铜窗框 74×70 + 内井 68×64）：像素锻厅场景（炉火口 + 工字横梁/立柱/落锤/重砧/炽热坯料 + 淬火槽水蓝水面/蒸汽/铜带）+ 锻造力 48 t / 炉温 1 240 °C / 淬火温度 42 °C 三条读数 + 高温 LED。"},
        {"label": "状态行 / 停机 chips", "text": "y 95..112：LED + 「停机 · 输出满（待取件）」；右侧 5 个端口 LED：IN / OUT / FE / STRESS / K；7 个停机 chip（缺电/缺应力/缺热/缺料/输出满/结构未成型/缺配方），示例高亮「输出满」红灯，其余暗牌。"},
        {"label": "底部按钮", "text": "y 116..128：上一件 / 下一件 / 自动（黄铜激活 + 绿 LED）/ 取出成品 / 复位，静态示意。"},
        {"label": "端口（roles）", "text": "ITEM_IN (0,0,6) S · ITEM_OUT (8,0,6) S · FE (0,0,3) W · STRESS (8,0,3) E · CONTROLLER (4,0,6) S；无流体 / 气体口。"},
        {"label": "示例口径 / 动画", "text": "配方数值（材料/刻/FE/FE/t/SU/高温）逐条取自 预览/终局材料与奇观-20261228/index.html；炉温 1 240 °C、锻造力 48 t、淬火 42 °C、FE 18 400/20 000 为设计稿未给出的示例读数（design.md 标注「示例」）。动画（ANIM_R2）：8fps 预计算 16 帧（2.0 s 循环），仅保留签名窗落锤 3px 上下往复（第 14 帧触砧，f14~f15 坯料余温增亮）← 加工循环/冲击；state_ops 运行/停机补丁切换状态行 LED+文字+停机 chips（running 绿 LED「运行中 · 锻造胸甲」+ chips 全暗；stopped 琥珀 LED「停机 · 输出满（待取件）」+ 输出满红牌）；炉口炭火 A/B 闪烁已删（静态）。"},
    ]
    return info


def build_legend():
    return [
        {"color": G.PAL["graphite"]["m"], "label": "graphite 饰面", "text": "PAL[\"graphite\"] e #333b46 / d #545f6c / m=k #687382 / l #798695 / h #8997a6 / H #98a5b3 —— 面板底与标题铭牌"},
        {"color": BELT["l"], "label": "铸铁机件 belt", "text": "PAL[\"belt\"] e #1f1d1a / d #2c2925 / k #56524a / l #6d6a60 / h #8a8679 / H #a5a192 —— 仪表窗内锻炉 / 重砧 / 落锤 / 淬火槽机壳（与整机 ROUND6 铸铁黑同源）"},
        {"color": ACC_ORANGE, "label": "熔火橙（整机焦点 ①）", "text": "z #6e2413 / 1 #b84a20 / 2 #e07624 / 3 #ee8a2a / 4 #eebf5c —— 炉火 / 炉温与锻造力条 / 选中环 / 高温 LED"},
        {"color": ACC_BLUE, "label": "淬火水蓝（整机焦点 ②）", "text": "w #2a6a86 / W #3a94b6 / U #4fc3e8 / y #96dcec / Y #c4e8ee —— 淬火槽水面 / 蒸汽 / 淬火温度条"},
        {"color": ACC_INDIGO, "label": "电光靛蓝（整机焦点 ③）", "text": "i #2a2f6a / I #3d4aa8 / j #5b6fe8 / J #7f92ee / V #9aa8ee —— 坯料合金印记（小面积点缀）"},
        {"color": G.POWER["hybrid"], "label": "混合动力紫", "text": "POWER[\"hybrid\"] #8a6fc8 —— 标题动力徽标与左侧 2px 动力强调条"},
        {"color": G.POWER["fe"], "label": "FE 冷蓝", "text": "POWER[\"fe\"] #4a86c8 —— FE 缓冲条"},
        {"color": COPPER["l"], "label": "铜 / 黄铜", "text": "PAL[\"copper\"] l #cf8353 · PAL[\"brass\"] l #d6a75c / h #ecc883 —— 应力条、仪表窗黄铜包边、激活按钮"},
        {"color": G.ALARM, "label": "报警红", "text": "HOT[\"1\"] #b24a26（ALARM）+ HOT[\"2\"] #cf6230 —— 高亮停机 chip、输出满 LED"},
        {"color": G.SCR["S"], "label": "玻璃窗井", "text": "SCR S #0d1013 / T #1c2630 / A #d9a441 / G #4e9a5a（v4_textures_v5 C_SCR）—— 槽内玻璃、窗井、屏幕字"},
    ]


def build_notes():
    return [
        "W6 基岩合金锻造台：面板饰面 graphite（铸铁黑面板搪瓷），uw=208，PANEL_H=134，画布 392×256（UI 134 + 缝 10 + 原版物品栏 96 = 240 栈高，另加 G.build_canvas 上下 PAD 8×2，含 JEI 左 24 / 右 132 占位）；独立双框（机器 UI 208×134 + 10px 缝 + 原版物品栏 176×96）。",
        "配色来源：面板 / 槽 / 文字取 工具/v4_textures_v5.py 的 PAL / C_SCR / C_HOT / C_LASER（经 G 模块）；仪表窗内机件用 PAL[\"belt\"] 铸铁色阶（对应整机 ROUND6 铸铁黑主壳）；三套强调色 熔火橙 / 淬火水蓝 / 电光靛蓝 逐值取自 _work/bedrock_forge/design.md ROUND6 三焦点色板，只小面积用于炉火/指针条/选中环/水面/印记。",
        "9 条装备配方数值（基岩合金锭数量、能力原料、特种钢件数量、刻数、总 FE、FE/t、应力 SU、高温）逐条核对自 预览/终局材料与奇观-20261228/index.html「基岩合金锻造台 · 配方」表；加码包后每件都追加特种钢件（护甲×2 / 工具×1）；4 甲共 24 锭 + 碳化钨/铱/碳-碳/人工基岩各 1，5 工具共 11 锭，全套 35 锭。",
        "示例状态：选中「胸甲」（8 锭 + 铱锭×1 + 特种钢件×2；240 刻 / 96,000 FE / 400 FE/t / 96 SU / 高温）；输出槽有成品「胸甲」→ 停机 · 输出满（待取件），进度 240/240 刻冻结，输入料保留。其余 chips 暗牌为未触发。",
        "示例读数：FE 18,400 / 20,000（92%）、应力 96/96 SU（100%）、进度 240/240 刻（100%）、炉温 1,240 °C / 上限 1,400 °C、锻造力 48 t / 64 t、淬火 42 °C / 90 °C 均为设计稿未逐项给出的示例读数（已在 design.md 标注「示例」）；上限 20,000 FE 与 MAX_RECEIVE 1,024 FE/t 取自专题「两条硬约束」。",
        "本机 roles 精确为 ITEM_IN / ITEM_OUT / FE / STRESS / CONTROLLER（各 1），无流体 / 气体口：面板不画任何流体/气体罐；端口 LED 条 5 个对应 5 个角色，示例全部点亮（已连接）。",
        "纯像素显示列表（ops 仅 r/t/p/a 四种），无渐变 / 模糊 / 阴影 / 贴图 / 外链；物品图标为字母/符号小图标（头/胸/腿/靴/剑/镐/斧/锹/锄/锭/铱/钢），不嵌原版贴图；玩家物品栏由 G.build_inventory() 原版外观生成、只读。",
        "自检：uw=208 ≤ 208、画布 392×256（栈高 240 + 上下 PAD 16）、ui (38,8,208,134) / inv (54,152,176,96) 不越界且缝 10px；配方格 9、选中 1、输入槽 4、输出槽 1、主读数条 3、签名读数条 3、chips 7（亮 1）、端口 5、罐 0；文字按 G.tw 估算均在面板内且互不重叠。",
        "动画（ANIM_R2）：静态 canvas.ops（2330 条，sha256 4a80beee…1b71c4f）逐字节不动；anim.state_ops 含 running / stopped 两套整画布坐标补丁（画在静态之后、frames_ops 之前）：running = 覆盖状态行左段与 chips 带 → 绿 LED +「运行中 · 锻造胸甲」+ 7 chips 全暗牌（无红高亮）；stopped = 琥珀 LED +「停机 · 输出满（待取件）」+ 输出满红牌（与静态停机示例逐像素一致的等效重绘）。frames_ops 仅保留落锤行程 + 触砧坯料余温（8fps / 16 帧 / 2.0 s 循环，每帧 11~13 条 r op），区域只覆盖落锤 [191,46,14,9] 与坯料 [194,55,8,3]；已删炉口炭火 A/B 闪烁（炉口保持静态）；frame 0 = 静态基线，停机只画 stopped、不叠帧。",
    ]


# ═══════════════════════════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════════════════════════
HEX = set("0123456789abcdefABCDEF")


def _is_hex(c):
    return isinstance(c, str) and len(c) == 7 and c[0] == "#" and all(ch in HEX for ch in c[1:])


def _text_bbox(o):
    x, y, s, size, flags, align = o[1], o[2], o[3], o[5], o[6], o[7]
    w = G.tw(s, size, mono=bool(flags & 2))
    if align == 1:
        x0 = x - w / 2.0
    elif align == 2:
        x0 = x - w
    else:
        x0 = x
    return (x0, float(y), x0 + w, float(y) + size)


def validate(ui, canvas):
    errs = []

    def chk(cond, msg):
        if not cond:
            errs.append(msg)

    # 1) 版式常量
    chk(176 <= UW <= 208, "uw 越界: %r" % UW)
    chk(PANEL_H == 134, "PANEL_H != 134")
    chk(canvas["w"] == 184 + UW and canvas["w"] == 392, "canvas w != 184+uw")
    # 任务书「画布高 240」= UI 134 + 缝 10 + 物品栏 96 的栈高；G.build_canvas 另有上下 PAD 8×2 → 画布实高 256
    chk(PANEL_H + INV_GAP + INV_H == 240, "UI+缝+物品栏 栈高 != 240")
    chk(canvas["h"] == 240 + 2 * G.PAD == 256, "canvas h != 256 (240 栈高 + 上下 PAD 16)")
    chk(G.PAD == 8, "PAD != 8")
    ui_r, inv_r = canvas["ui"], canvas["inv"]
    chk((ui_r["x"], ui_r["y"], ui_r["w"], ui_r["h"]) == (38, 8, UW, 134), "ui rect mismatch")
    chk(inv_r["w"] == 176 and inv_r["h"] == 96, "inv size != 176x96")
    chk(inv_r["y"] - (ui_r["y"] + ui_r["h"]) == 10, "ui/inv gap != 10")
    for nm, r in (("ui", ui_r), ("inv", inv_r)):
        chk(r["x"] >= 0 and r["y"] >= 0 and r["x"] + r["w"] <= canvas["w"] and r["y"] + r["h"] <= canvas["h"],
            "%s 区域越界" % nm)
    # 右侧 JEI 占位不压机器 UI
    chk(canvas["jei"]["left"]["x"] + canvas["jei"]["left"]["w"] <= ui_r["x"], "JEI 左压 UI")
    chk(ui_r["x"] + ui_r["w"] <= canvas["jei"]["right"]["x"], "JEI 右压 UI")
    chk(inv_r["x"] >= 0 and inv_r["x"] + inv_r["w"] <= canvas["w"], "inv x 越界")

    # 2) ops 类型 / 颜色 / 坐标
    ui_ops = ui.ops
    chk(len(ui_ops) > 0, "空 ops")
    for o in ui_ops:
        chk(isinstance(o, list) and o and o[0] in ("r", "t", "p", "a"), "非法 op: %r" % (o[:2],))
        if not o or o[0] not in ("r", "t", "p", "a"):
            continue
        if o[0] == "r":
            x, y, w, h, c = o[1], o[2], o[3], o[4], o[5]
            chk(_is_hex(c), "r 颜色非法 %r" % (c,))
            chk(all(isinstance(v, int) for v in (x, y, w, h)), "r 坐标非整数 %r" % (o,))
            chk(w > 0 and h > 0, "r 非正尺寸 %r" % (o,))
            chk(x >= 0 and y >= 0 and x + w <= UW and y + h <= PANEL_H, "r 越出 UI: %r" % (o,))
        elif o[0] == "t":
            x, y, s, c, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
            chk(_is_hex(c), "t 颜色非法 %r" % (c,))
            chk(isinstance(s, str) and len(s) > 0, "t 空文本")
            chk(4 <= size <= 9, "t 字号越界 %r" % (size,))
            chk(align in (0, 1, 2), "t align 非法")
            x0, y0, x1, y1 = _text_bbox(o)
            chk(x0 >= -0.01 and y0 >= 0 and x1 <= UW + 0.01 and y1 <= PANEL_H + 0.01, "t 越出 UI: %r" % (o,))
        elif o[0] == "p":
            chk(_is_hex(o[1]), "p 颜色非法")
            chk(len(o[2]) >= 6 and len(o[2]) % 2 == 0, "p 点数非法")
        elif o[0] == "a":
            chk(_is_hex(o[6]), "a 颜色非法")

    # 3) 文字不重叠（含居中/右对齐估算框）
    tboxes = [(i, _text_bbox(o)) for i, o in enumerate(ui_ops) if o[0] == "t"]
    for a in range(len(tboxes)):
        ia, (ax0, ay0, ax1, ay1) = tboxes[a]
        for b in range(a + 1, len(tboxes)):
            ib, (bx0, by0, bx1, by1) = tboxes[b]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > 0.5 and oy > 0.5:
                errs.append("文字重叠: %r ↔ %r" % (ui_ops[ia][3], ui_ops[ib][3]))

    # 4) 画布合成后全部 op 均在画布内 / 0 外链
    for o in canvas["ops"]:
        chk(o[0] in ("r", "t", "p", "a"), "画布非法 op")
        if o[0] == "r":
            chk(0 <= o[1] and 0 <= o[2] and o[1] + o[3] <= canvas["w"] and o[2] + o[4] <= canvas["h"],
                "画布 r 越界 %r" % (o,))
        elif o[0] == "t":
            x0, y0, x1, y1 = _text_bbox(o)
            chk(x0 >= -0.01 and y0 >= 0 and x1 <= canvas["w"] + 0.01 and y1 <= canvas["h"] + 0.01,
                "画布 t 越界 %r" % (o[3],))
    blob = json.dumps(canvas, ensure_ascii=False).lower()
    for bad in ("http:", "https:", "url(", "://", "<script", "<img", "data:"):
        chk(bad not in blob, "发现外链/外嵌: %s" % bad)

    # 5) 配方表自检（9 条；4 甲 + 5 工具；数值与专题表一致）
    chk(len(RECIPES) == 9, "配方数 != 9")
    armor = [r for r in RECIPES if r["grp"] == "armor"]
    tools = [r for r in RECIPES if r["grp"] == "tool"]
    chk(len(armor) == 4 and len(tools) == 5, "4 甲 + 5 工具分组错")
    chk(sum(r["ingot"] for r in armor) == 24, "4 甲锭数 != 24")
    chk(sum(r["ingot"] for r in tools) == 11, "5 工具锭数 != 11")
    chk(sum(r["ingot"] for r in RECIPES) == 35, "9 件总锭数 != 35")
    chk({r["mat"] for r in armor} == {"碳化钨", "铱锭", "碳-碳", "人工基岩"}, "能力原料集合不符")
    chk(all(r["part"] == 2 for r in armor) and all(r["part"] == 1 for r in tools), "特种钢件数量不符（护甲×2 / 工具×1）")
    for r in armor:
        chk(r["mat_id"] is not None and r["mat_slot"] and len(r["mat_slot"]) == 1, "护甲缺能力原料")
        chk(120 <= r["ticks"] <= 240 and 48000 <= r["fe"] <= 96000 and 64 <= r["su"] <= 96, "护甲数值越界 %s" % r["key"])
        chk(r["fe_t"] in (350, 400), "护甲 FE/t 越界 %s" % r["key"])
    for r in tools:
        chk(r["mat"] is None and r["mat_id"] is None, "工具不应带能力原料 %s" % r["key"])
        chk(100 <= r["ticks"] <= 160 and 24000 <= r["fe"] <= 48000 and 48 <= r["su"] <= 64, "工具数值越界 %s" % r["key"])
        chk(240 <= r["fe_t"] <= 300, "工具 FE/t 越界 %s" % r["key"])
    for r in RECIPES:
        chk(r["fe"] == r["ticks"] * r["fe_t"], "FE != 刻 × FE/t: %s" % r["key"])
        chk(r["fe_t"] <= 1024, "FE/t > MAX_RECEIVE 1024: %s" % r["key"])
        chk(r["hot"] == "高温", "本机 9 条均应高温: %s" % r["key"])
        chk(len(r["slot"]) == 1, "配方格符号应为 1 字: %s" % r["key"])
        chk(len(set(x["slot"] for x in RECIPES)) == 9, "9 个配方格符号不唯一")
    chk(len(set(r["rid"] for r in RECIPES)) == 9, "配方 id 不唯一")
    sel = RECIPES[SEL]
    chk(sel["key"] == "chestplate" and sel["ingot"] == 8 and sel["mat"] == "铱锭" and sel["part"] == 2, "选中示例应为胸甲")
    chk(EX["ticks_done"] == sel["ticks"], "示例进度应满批")
    chk(EX["su_supply"] == sel["su"], "示例应力应满足需求")
    chk(0 <= EX["fe_buf"] <= EX["fe_cap"] == 20000, "FE 示例越界")
    chk(EX["temp"] <= EX["temp_max"] and EX["quench"] <= EX["quench_max"] and EX["force"] <= EX["force_max"], "示例读数越界")

    # 6) 槽 / 条 / chip / 端口计数与内容
    chk(COUNT["recipe_slots"] == 9, "配方格 != 9")
    chk(COUNT["recipe_selected"] == 1, "选中配方格 != 1")
    chk(COUNT["input_slots"] == 4, "输入槽 != 4")
    chk(COUNT["output_slots"] == 1, "输出槽 != 1")
    chk(COUNT["bars_main"] == 3, "主读数条 != 3")
    chk(COUNT["bars_sig"] == 3, "签名读数条 != 3")
    chk(COUNT["chips"] == len(CHIPS) == 7, "chips != 7")
    chk(COUNT["chips_on"] == 1 and [c for c, on in CHIPS if on] == ["输出满"], "应恰有 1 个高亮 chip=输出满")
    chk(COUNT["ports"] == len(PORT_DEFS) == 5, "端口 != 5")
    chk(COUNT["tanks"] == 0, "本机不应有流体/气体罐")
    chk([p[2] for p in PORT_DEFS] == ["ITEM_IN", "ITEM_OUT", "FE", "STRESS", "CONTROLLER"], "roles 不符")
    chk(not any(x in json.dumps(PORT_DEFS, ensure_ascii=False) for x in ("FLUID", "GAS")), "出现流体/气体口")
    chk(STATUS.startswith("停机") and "输出满" in STATUS, "状态行示例应为输出满")

    # 7) 关键文字确实在显示列表中
    texts = [o[3] for o in ui_ops if o[0] == "t"]
    for must in ("W6", ZH, EN, "配方 · 9 件装备", "已选 胸甲 · 8锭+铱+钢×2", "输入 3/4", "输出",
                 "96/96 SU", "240/240", "FORGE DECK", "高温", "锻造力", "炉温", "淬火温度",
                 STATUS, "端口", "IN", "OUT", "STRESS", "上一件", "下一件", "自动", "取出成品", "复位"):
        chk(must in texts, "缺少文字: %s" % must)
    for txt, _on in CHIPS:
        chk(txt in texts, "缺少 chip: %s" % txt)
    # 选中橙环
    orange_ring = sum(1 for o in ui_ops if o[0] == "r" and o[5] == ACC_ORANGE and o[1] in (24, 43) or
                      (o[0] == "r" and o[5] == ACC_ORANGE and o[2] in (29, 48) and o[1] == 24))
    chk(orange_ring >= 4, "选中配方橙环不完整")

    return errs


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    for kk in COUNT:
        COUNT[kk] = 0
    ui = build_ui()
    regions = {
        "header": {"x": 5, "y": 4, "w": UW - 10, "h": 17, "label": "标题铭牌：W6 + 基岩合金锻造台 + Bedrock Alloy Forge + 混合动力徽标"},
        "recipes": {"x": 5, "y": 22, "w": 58, "h": 70, "label": "区 A 配方选择：3×3 九件装备图标格（选中胸甲高亮；每件含特种钢件）"},
        "io_bars": {"x": 63, "y": 22, "w": 59, "h": 70, "label": "区 B 输入 2×2（锭/原料/钢件）+ 输出 1 + FE / 应力 SU / 进度读数条"},
        "signature": {"x": 127, "y": 23, "w": 74, "h": 70, "label": "区 C 签名仪表窗：像素锻厅场景 + 锻造力 / 炉温 / 淬火温度"},
        "status_ports": {"x": 7, "y": 95, "w": UW - 14, "h": 7, "label": "状态行 + 5 端口 LED"},
        "chips": {"x": 7, "y": 106, "w": UW - 14, "h": 7, "label": "停机 chips（7 个，输出满高亮）"},
        "buttons": {"x": 7, "y": 116, "w": UW - 14, "h": 13, "label": "底部静态按钮：上一件 / 下一件 / 自动 LED / 取出成品 / 复位"},
    }
    canvas = G.build_canvas(ui, UW, regions)
    errs = validate(ui, canvas)
    if errs:
        for e in errs:
            print("ERR:", e)
        raise SystemExit("自检失败：%d 项" % len(errs))
    # 静态 canvas.ops 指纹（动画不得改动静态显示列表）
    static_blob = json.dumps(canvas["ops"], ensure_ascii=False, separators=(",", ":"))
    static_sha = hashlib.sha256(static_blob.encode("utf-8")).hexdigest()
    anim = build_anim()
    panel = {
        "id": MID, "no": NO, "zh": ZH, "en": EN, "tag": TAG,
        "uw": UW, "fin": FIN_NAME, "power": POWER,
        "canvas": canvas,
        "info": build_info(), "legend": build_legend(), "notes": build_notes(),
        "anim": anim,
    }
    # 汇总页要用的补充字段（纯数据，供主 agent 合并）
    panel["tag"] = TAG
    panel["recipes"] = [dict(rid=r["rid"], name=r["name"], group=r["grp"], ingot=r["ingot"],
                             material=r["mat"], part=r["part"], ticks=r["ticks"], fe=r["fe"], fe_t=r["fe_t"],
                             su=r["su"], hot=r["hot"], selected=(i == SEL))
                        for i, r in enumerate(RECIPES)]
    panel["ports"] = [dict(label=l, role=role, pos=pos, face=face, color=col) for l, col, role, pos, face in PORT_DEFS]
    panel["example"] = dict(selected=RECIPES[SEL]["rid"], status=STATUS, chips=CHIPS, **EX)
    text = json.dumps(panel, ensure_ascii=False, indent=1)
    total_bytes = len(text.encode("utf-8"))
    aerrs = validate_anim(anim, canvas, ui, static_sha, total_bytes)
    if aerrs:
        for e in aerrs:
            print("ERR:", e)
        raise SystemExit("动画自检失败：%d 项" % len(aerrs))
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    per_frame = [len(x) for x in anim["frames_ops"]]
    so = anim["state_ops"]
    print("OK %s W6 %s · uw=%d fin=%s power=%s · canvas %dx%d · ui ops %d / total ops %d · anim %dfps/%d帧/%d~%d ops每帧 · state_ops running %d/stopped %d ops · %d B · panel.json 已写出"
          % (MID, ZH, UW, FIN_NAME, POWER, canvas["w"], canvas["h"], len(ui.ops), len(canvas["ops"]),
             anim["fps"], anim["frames"], min(per_frame), max(per_frame), len(so["running"]), len(so["stopped"]), total_bytes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
