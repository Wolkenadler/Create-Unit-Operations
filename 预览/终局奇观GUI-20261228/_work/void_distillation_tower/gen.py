#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""预览/终局奇观GUI-20261228/_work/void_distillation_tower/gen.py

W3 虚空蒸馏塔（Void Distillation Tower）机器面板 GUI 设计稿 · 确定性生成器。

  · 只读 import 工具/gen_machine_gui_preview.py 复用 Kit / plate / window / glass / draw_slot /
    tank_v / slim_bar / draw_header / build_canvas / FIN / PAL / SCR / HOT / POWER / tw / GBLUE /
    COPPER / BRASS / GRAPHITE / INK / INK_SUB / CREAM_HI / ALARM 等原语与色板；
    不使用、不修改其内置 23 台 DATA / DESIGN / panel_*，也不调用 main()。
  · 色板唯一来源：工具/v4_textures_v5.py（经 gen_machine_gui_preview 转发 PAL / C_HOT / C_SCR …）；
    塔身剖面的工业藏青 7 档 + 热橙 / 冷青 / 品红焦点色取自
    预览/终局奇观-20261228/_work/void_distillation_tower/design.md（ROUND6）。
  · 纯像素显示列表（r / t / p / a），无渐变、无模糊、无外链、无贴图。
  · 输出 panel.json（字段见 _shared/BRIEF.md §4），内置自检失败即抛 AssertionError。

跑法：python 预览/终局奇观GUI-20261228/_work/void_distillation_tower/gen.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def _find_root(start: Path) -> Path:
    for d in [start] + list(start.parents):
        if (d / "工具" / "gen_machine_gui_preview.py").is_file():
            return d
    raise RuntimeError("找不到工程根（需要 工具/gen_machine_gui_preview.py）")


HERE = Path(__file__).resolve().parent
ROOT = _find_root(HERE)
TOOLS = ROOT / "工具"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import gen_machine_gui_preview as G  # noqa: E402  （只读复用原语/色板，不跑 main()）

# ═══════════════════════════════════════════════════════════════════════════
# 基本信息
# ═══════════════════════════════════════════════════════════════════════════
MID = "void_distillation_tower"
NO = 3
NO_TAG = "W3"
ZH = "虚空蒸馏塔"
EN = "Void Distillation Tower"
UW = 208
FIN_NAME = "steel"
POWER = "hybrid"
WIN = (105, 23, 96, 70)           # 签名仪表窗外框（内区 108,26,90,64）
WIN_INNER = (108, 26, 90, 64)
HEX_RE = re.compile(r"^#[0-9a-f]{6}$")
# 静态 canvas.ops 回归护栏（第一版静态画布 392×256 · 2197 ops 的 sha256；
# 动画只叠加在 frames_ops，不允许改动静态 ops）
STATIC_OPS_SHA256 = "c4467b2fc11ff8e8b4484c0485407713bc83cba11f85a9e7dec61f71eb07b712"
STATIC_OPS_N = 2197

# 动画（ANIM.md）：24 帧 @ 8 fps（3 s 循环），整画布坐标（+38, +8；窗内局部 +146, +34）
ANIM_FPS = 8
ANIM_FRAMES = 24
UI_DX, UI_DY = 38, 8
WIN_DX, WIN_DY = WIN[0] + 3 + UI_DX, WIN[1] + 3 + UI_DY      # (146, 34)
# ANIM_R2：只保留有工艺/流向意义的机构动画——塔板柱内再沸器气泡上升 + 冷凝液滴下落回流；
# 第一版的「三只产物罐液面 ±1px 呼吸」「4 层塔板液膜横移」属纯氛围，已删除。
COL_REGION = (164, 58, 15, 14)                               # 塔板柱内区 = (18,24,15,14) + (146,34)
BUBBLES = [(166, 0), (170, 4), (174, 8)]                     # 再沸器暖橙气泡 2×2：x + 行相位偏移
DROPS = [(168, 0), (173, 6)]                                 # 冷凝器冷青冷凝液滴 1×2：x + 行相位偏移
CHIP_GAP = 2                                                 # 停机 chips 间距

# ═══════════════════════════════════════════════════════════════════════════
# 色板（v4_textures_v5 via G + 塔身 ROUND6 主壳/焦点色）
# ═══════════════════════════════════════════════════════════════════════════
HOT = G.HOT                      # 1 #b24a26 / 2 #cf6230 / 3 #e8853f / 4 #eea055
SCR = G.SCR                      # S #0d1013 / T #1c2630 / A #d9a441 / G #4e9a5a / C #5fb3b8
COPPER, BRASS, GRAPHITE = G.COPPER, G.BRASS, G.GRAPHITE
INK, INK_SUB, CREAM_HI, ALARM = G.INK, G.INK_SUB, G.CREAM_HI, G.ALARM

# 塔身工业藏青 7 档 + 深腔（ROUND6 主壳，见 _work/void_distillation_tower/design.md）
NAVY = {"x": "#17222e", "e": "#1e2a38", "d": "#263648", "m": "#31465c",
        "k": "#405870", "l": "#58738c", "h": "#86a0b5", "H": "#a8bccb"}
# 焦点色：冷青（冷凝器 / 星馏分）、品红（放空气芯 / 息馏分）、热橙（再沸器 / 预热段）、虚空紫（进料）
C_COLD, C_COLD_HI, C_COLD_D = "#4fd8e6", "#a2e6ee", "#2c8fa4"
C_MAG, C_MAG_HI, C_MAG_D, C_MAG_DIM = "#ee8ad0", "#eeb6dc", "#a24f86", "#b07aa2"
C_VOID, C_VOID_HI, C_VOID_D = "#bd9cee", "#d8c4ee", "#7e66b8"
C_HOT_O = "#ee8a3a"              # ROUND6 再沸器 O 热橙
C_HOT_HI = "#e89a4e"
C_RESID, C_RESID_HI = HOT["1"], HOT["2"]
INK_VIOLET = "#4b3a7a"           # steel 浅底上的进料标签字色
TANKS = [  # (标签, x, pct, 主色, 高光, 读数色, 示例 mB) —— x=57/69/81（节距 12，中心 60.5/72.5/84.5）
    ("星馏", 57, 50.0, C_COLD, C_COLD_HI, C_COLD_HI, 2000),
    ("息馏", 69, 25.0, C_MAG, C_MAG_HI, C_MAG_HI, 1000),
    ("釜残", 81, 31.25, C_RESID, C_RESID_HI, HOT["4"], 1250),
]

# ═══════════════════════════════════════════════════════════════════════════
# 配方（数值定案：memory/mc-unit-operations-bedrock-alloy-design.md）
# ═══════════════════════════════════════════════════════════════════════════
RECIPES = [
    dict(key="high", zh="高温段", rid="distill_void_star",
         in_item="人工下界之星", in_fluid=None,
         star_mb=2000, breath_mb=0, residue_mb=250, out_item=None,
         ticks=300, fe=48000, su=48, heat="高温", t_top=150, t_side=None, t_bottom=260),
    dict(key="heat", zh="加热段", rid="distill_bionic_breath",
         in_item=None, in_fluid=("仿生龙息", 2000),
         star_mb=0, breath_mb=1000, residue_mb=1000, out_item=None,
         ticks=100, fe=16000, su=32, heat="加热", t_top=None, t_side=180, t_bottom=240),
]
EMERG = [
    dict(key="emerg-star", zh="应急·原版星", rid="distill_vanilla_star_emergency",
         in_item="下界之星(原版)", star_mb=500, breath_mb=0, residue_mb=50, out_item=None,
         ticks=300, fe=48000, su=48, heat="高温", t_top=150, t_side=None, t_bottom=260),
    dict(key="emerg-breath", zh="应急·龙息瓶", rid="distill_vanilla_breath_emergency",
         in_item="龙息(瓶)", star_mb=0, breath_mb=250, residue_mb=100,
         out_item="玻璃瓶", ticks=100, fe=16000, su=32, heat="加热",
         t_top=None, t_side=180, t_bottom=240),
]
OUT_TANK_MAX = 4000              # FLUID_OUT 每只出液罐 4,000 mB
FEED_TANK_MAX = 4000             # FLUID_IN 进液罐 4,000 mB

# 示例状态（与参考 23 台的「暂停 · 缺应力」示例口径一致：冻结进度、不吞料）
STATE = dict(
    paused=True, status="暂停 · 缺应力", stage=0,
    fe=38400, fe_max=64000,
    stress=0, stress_need=RECIPES[0]["su"],
    ticks=186, ticks_total=RECIPES[0]["ticks"],
    feed_mb=1250, feed_max=FEED_TANK_MAX,
    tanks={"star": 2000, "breath": 1000, "residue": 1250},
    chips=[("缺电", False), ("缺应力", True), ("缺热", False), ("缺料", False),
           ("缺液", False), ("输出满", False), ("结构未成型", False)],
)

# 端口（roles 精确对应 ROUND6 7×7×13 塔：坐标/朝向见 _work/void_distillation_tower/design.md）
PORTS = [
    ("物品进", "ITEM_IN", "IN:S (0,0,6)", COPPER["m"], COPPER["l"]),
    ("物品出", "ITEM_OUT", "OUT:S (6,0,6)", BRASS["l"], BRASS["h"]),
    ("液进", "FLUID_IN", "FLUID_IN:W (0,0,3)", C_VOID, C_VOID_HI),
    ("液出", "FLUID_OUT", "FLUID_OUT:E (6,0,4)", C_COLD, C_COLD_HI),
    ("FE", "FE", "FE:E (6,0,1)", G.POWER["fe"], G.GBLUE["l"]),
    ("应力", "STRESS", "STRESS:N (3,0,0)", COPPER["l"], COPPER["h"]),
    ("中控", "CONTROLLER", "K:S (3,0,6)", SCR["A"], BRASS["h"]),
]

# 面板内固定坐标（ui 局部，逻辑像素）
REGIONS = [
    ("header", 5, 4, 198, 17),
    ("slots_in", 7, 23, 37, 44),
    ("slots_out", 49, 23, 37, 44),
    ("feed_tank", 87, 23, 17, 43),
    ("bars", 7, 67, 95, 24),
    ("window", 105, 23, 96, 70),
    ("status", 7, 94, 194, 10),
    ("chips", 7, 104, 194, 8),
    ("buttons", 7, 112, 194, 13),
    ("ports", 7, 126, 194, 7),
]

# 面板文本格式化（由数据生成，保证与配方一致）
def fmt_fe(n):
    return "{:,}".format(n).replace(",", " ")


def stage_sub(r):
    """底部档位按钮副标：由 RECIPES 数值生成。"""
    if r["key"] == "high":
        return "星 %d刻·%dkFE·%dSU" % (r["ticks"], r["fe"] // 1000, r["su"])
    if r["key"] == "heat":
        return "龙息 %d刻·%dkFE·%dSU" % (r["ticks"], r["fe"] // 1000, r["su"])
    return "原版 1/4 产率"


def _pct(a, b):
    return int(round(100.0 * a / b))


# ═══════════════════════════════════════════════════════════════════════════
# 面板绘制（ui 局部坐标 0..uw × 0..134）
# ═══════════════════════════════════════════════════════════════════════════
def _draw_slots(k, x, y, n, cols, items, counts, key):
    for i in range(n):
        G.draw_slot(k, x + (i % cols) * 18, y + (i // cols) * 18, *items.get(i, ("empty", "")),
                    interactive=False, fin_name=FIN_NAME)
    counts[key] = n


def _draw_tower_window(k, ix, iy, iw, ih, counts):
    """签名仪表窗：多段分馏塔流程窗（内 90×64，局部坐标 0..89 × 0..63）。"""
    assert (iw, ih) == (WIN_INNER[2], WIN_INNER[3]) == (90, 64)
    G.glass(k, ix - 1, iy - 1, iw + 2, ih + 2)       # SCR T 内框 + S 深玻璃底

    def r(x, y, w, h, c):
        k.r(ix + x, iy + y, w, h, c)

    def t(x, y, s, c, size=4.5, align="l", bold=False, mono=False):
        k.t(ix + x, iy + y, s, c, size, align, bold=bold, mono=mono)

    NAV = NAVY
    cx = 25
    # ── 顶栏：标题 + 温程指示（高温 亮 / 加热 暗）
    t(1, 0, "多段分馏塔流程", SCR["A"], 4.5, "l", bold=True)
    for lab, x0, on in (("高温", 58, True), ("加热", 74, False)):
        r(x0, 0, 15, 7, "#141a1c")
        if on:
            r(x0 + 1, 1, 13, 5, HOT["3"])
            r(x0 + 1, 1, 13, 1, HOT["4"])
            t(x0 + 7.5, 1, lab, "#2a1c12", 4.5, "c", bold=True)
        else:
            r(x0 + 1, 1, 13, 5, GRAPHITE["e"])
            r(x0 + 1, 1, 13, 1, GRAPHITE["d"])
            t(x0 + 7.5, 1, lab, GRAPHITE["l"], 4.5, "c")

    # ── 塔身剖面（自顶向下 = 放空帽 → 冷凝器 → 回流 → 塔板柱 → 再沸器 → 裙座 → 退台基座）
    # 放空呼吸帽 vt：顶面中央 2×2 品红气芯
    r(cx - 1, 7, 2, 1, NAV["h"])
    r(cx - 1, 8, 2, 2, C_MAG)
    r(cx - 1, 8, 2, 1, C_MAG_HI)
    r(cx - 2, 10, 4, 1, NAV["k"])
    # 塔顶帽 vh（17 宽）
    r(cx - 8, 11, 17, 3, NAV["m"])
    r(cx - 8, 11, 17, 1, NAV["h"])
    r(cx - 8, 13, 17, 1, NAV["d"])
    r(cx - 6, 12, 3, 1, NAV["e"])
    r(cx + 3, 12, 3, 1, NAV["e"])
    # 塔顶冷凝器 cd（25 宽；冷青翅片带 2px + 1px 暗槽 + 2px）
    r(cx - 12, 14, 25, 1, NAV["x"])
    r(cx - 12, 15, 25, 2, C_COLD)
    r(cx - 12, 17, 25, 1, C_COLD_D)
    r(cx - 12, 18, 25, 2, C_COLD)
    r(cx - 12, 20, 25, 1, NAV["x"])
    r(cx - 11, 15, 23, 1, C_COLD_HI)
    for sx in (cx - 12, cx - 7, cx + 7, cx + 12):
        r(sx, 14, 1, 7, NAV["m"])
    # 回流分配器 rf
    r(cx - 8, 21, 17, 3, NAV["m"])
    r(cx - 8, 21, 17, 1, NAV["l"])
    r(cx - 8, 23, 17, 1, NAV["d"])
    # 塔板柱 tc（七层节拍：5 道塔板线 + 降液管 + 馏分液滴 上冷青→中品红→下热橙）
    r(cx - 8, 24, 17, 14, NAV["d"])
    r(cx - 8, 24, 1, 14, NAV["h"])
    r(cx + 8, 24, 1, 14, NAV["m"])
    for ty in (25, 28, 31, 34, 37):
        r(cx - 7, ty, 15, 1, NAV["l"])
        r(cx - 7, ty, 3, 1, NAV["H"])
    for dx, dy in ((cx - 6, 26), (cx + 5, 29), (cx - 6, 32), (cx + 5, 35)):
        r(dx, dy, 1, 2, NAV["k"])
    for dx, dy, c in ((cx - 4, 26, C_COLD), (cx + 2, 27, C_COLD),
                      (cx - 2, 29, C_MAG), (cx + 3, 30, C_MAG),
                      (cx - 3, 32, C_MAG), (cx + 1, 33, C_MAG),
                      (cx - 2, 35, C_RESID_HI), (cx + 3, 36, C_RESID_HI)):
        r(dx, dy, 1, 1, c)
    # 再沸器 rb（25 宽；热橙加热夹套带 + 火口）
    r(cx - 12, 38, 25, 9, NAV["x"])
    r(cx - 11, 39, 23, 1, NAV["k"])
    r(cx - 11, 40, 23, 1, C_HOT_HI)
    r(cx - 11, 41, 23, 1, C_HOT_O)
    r(cx - 11, 42, 23, 1, HOT["2"])
    r(cx - 11, 43, 23, 1, NAV["e"])
    r(cx - 11, 44, 23, 1, NAV["x"])
    for fx in (cx - 10, cx - 6, cx - 2, cx + 2, cx + 6):
        r(fx + 1, 44, 1, 1, HOT["4"])
        r(fx, 45, 3, 1, HOT["3"])
    # 裙座 bs + 退台基座 pd
    r(cx - 8, 47, 17, 3, NAV["m"])
    r(cx - 8, 47, 17, 1, NAV["l"])
    r(cx - 8, 49, 17, 1, NAV["d"])
    r(cx - 10, 50, 21, 1, NAV["l"])
    r(cx - 10, 51, 21, 1, NAV["k"])
    r(cx - 14, 52, 29, 1, NAV["k"])
    r(cx - 14, 53, 29, 1, NAV["d"])

    # ── 进料管 + 进料预热段 fs（铜-热橙小加热带；西侧进料立管 → 塔板进料）
    r(0, 32, 5, 1, NAV["d"])
    r(0, 35, 5, 1, NAV["d"])
    r(0, 33, 5, 2, C_VOID)
    r(0, 33, 5, 1, C_VOID_HI)
    r(12, 32, 5, 1, NAV["d"])
    r(12, 35, 5, 1, NAV["d"])
    r(12, 33, 5, 2, C_VOID)
    r(12, 33, 5, 1, C_VOID_HI)
    r(5, 31, 7, 6, NAV["x"])
    r(6, 32, 5, 1, COPPER["l"])
    r(6, 33, 5, 1, C_HOT_O)
    r(6, 34, 5, 1, HOT["2"])
    r(6, 35, 5, 1, COPPER["d"])
    r(17, 33, 3, 2, C_VOID)
    r(17, 33, 3, 1, C_VOID_HI)
    t(0, 26, "龙息", C_VOID, 4, "l")                 # 进料标注（仿生龙息）

    # ── 段位标记 / 温度读数
    t(2, 14, "顶", C_COLD_HI, 4.5, "l", bold=True)
    r(7, 16, 6, 1, C_COLD)
    t(2, 40, "釜", HOT["4"], 4.5, "l", bold=True)
    r(7, 42, 6, 1, C_HOT_O)
    r(33, 28, 4, 2, C_MAG_D)                         # 侧线采出管（加热段温程）
    t(34, 23, "侧", C_MAG_DIM, 4.5, "l", bold=True)
    t(38, 15, "150°C", C_COLD_HI, 4.5, "l", bold=True, mono=True)
    t(38, 27, "180°C", C_MAG_DIM, 4.5, "l", mono=True)
    t(38, 40, "260°C", HOT["4"], 4.5, "l", bold=True, mono=True)

    # ── 三只 4 000 mB 产物竖罐（星馏分 / 息馏分 / 釜残）
    for lab, tx, p, col, hi, vcol, mb in TANKS:
        t(tx + 3.5, 8, lab, vcol, 4.5, "c", bold=True)
        G.tank_v(k, ix + tx, iy + 16, 7, 26, p, col, hi, frame=BRASS["d"])
        t(tx + 3.5, 44, str(mb), vcol, 4.2, "c", bold=True, mono=True)
        t(tx + 3.5, 50, "mB", GRAPHITE["l"], 4, "c", mono=True)
        counts["tank_win"] = counts.get("tank_win", 0) + 1

    # ── 底注：两档温程（当前档亮显在上方，此处列全）
    hi = RECIPES[0]
    ht = RECIPES[1]
    cap = "高温:顶%d/釜%d · 加热:侧%d/釜%d" % (hi["t_top"], hi["t_bottom"], ht["t_side"], ht["t_bottom"])
    assert G.tw(cap, 4.5) <= iw - 2, (cap, G.tw(cap, 4.5))
    t(1, 58, cap, GRAPHITE["l"], 4.5)


# ═══════════════════════════════════════════════════════════════════════════
# 状态行 / 停机 chips / 档位键帽：静态画面与 anim.state_ops 补丁共用同一套绘制
#   （同一函数 → 逐 op 一致；静态 = 停机示例，running 补丁 = 运行态）
# ═══════════════════════════════════════════════════════════════════════════
CHIP_TEXT = [t for t, _ in STATE["chips"]]
CHIP_ON_STATIC = next(i for i, (_, on) in enumerate(STATE["chips"]) if on)   # 1 = 缺应力
STAGE_RUN_TEXT = "运行中 · %s分馏" % RECIPES[STATE["stage"]]["zh"]
STAGE_RUN_HINT = "运行态示意：%s · 进度 %d/%d 刻" % (
    RECIPES[STATE["stage"]]["zh"], STATE["ticks"], STATE["ticks_total"])
STAGE_STOP_HINT = "示例高亮：缺应力（需 %d SU）· 进度冻结 %d/%d 刻" % (
    STATE["stress_need"], STATE["ticks"], STATE["ticks_total"])


def _chip_widths():
    return [G.tw(txt, 5) + 4 for txt in CHIP_TEXT]


def _chips_span():
    ws = _chip_widths()
    return sum(ws) + CHIP_GAP * (len(ws) - 1)


def _stage_layout():
    """底部三档键帽布局：(label, sub, active, bx, bw)，总宽铺满 uw-14。"""
    cw = UW - 14
    defs = [(RECIPES[0]["zh"], stage_sub(RECIPES[0]), True),
            (RECIPES[1]["zh"], stage_sub(RECIPES[1]), False),
            ("应急", stage_sub(EMERG[0]), False)]
    nat = [max(G.tw(lab, 5.5), G.tw(sub, 4)) + 18 for lab, sub, _ in defs]
    avail = cw - 3 * (len(defs) - 1)
    extra = (avail - sum(nat)) / len(defs)
    bws = [int(n + extra) for n in nat]
    bws[-1] += avail - sum(bws)
    out, bx = [], 7
    for (lab, sub, on), bw in zip(defs, bws):
        assert bw >= 18 + max(G.tw(lab, 5.5), G.tw(sub, 4)), (lab, bw)
        out.append((lab, sub, on, bx, bw))
        bx += bw + 3
    assert bx - 3 == 7 + cw, ("buttons width", bx - 3)
    return out


def _draw_status_row(k, running):
    """状态行（ui 局部）：LED + 状态文案 + 右侧提示。停机=琥珀 LED；运行=绿 LED。"""
    st = STATE
    if running:
        led, led_hi = SCR["G"], G.LASER["G"]
        status, hint = STAGE_RUN_TEXT, STAGE_RUN_HINT
    else:
        led, led_hi = SCR["A"], HOT["4"]
        status, hint = st["status"], STAGE_STOP_HINT
    k.r(7, 95, 5, 5, INK)
    k.r(8, 96, 3, 3, led)
    k.r(8, 96, 3, 1, led_hi)
    k.t(16, 95, status, G.fin_txt(FIN_NAME), 6, "l", bold=True)
    k.t(201, 96, hint, G.fin_sub(FIN_NAME), 5, "r")
    status_end = 16 + G.tw(status, 6)
    hint_start = 201 - G.tw(hint, 5)
    assert status_end + 6 <= hint_start, ("状态行文字重叠", status, hint)
    assert hint_start >= 7 + 8, ("状态提示越左", hint)
    assert status_end <= UW - 7 and hint_start + G.tw(hint, 5) <= 201 + 0.01, "状态行文本越界"
    return status, hint


def _draw_chips_row(k, on_idx):
    """停机 chips（ui 局部 y=104）：on_idx=None → 全部暗牌；整数 → 该枚亮红（ALARM）。返回 chips 总宽。"""
    fin = G.FIN[FIN_NAME]
    cy = 104
    x = 7
    for i, (txt, w) in enumerate(zip(CHIP_TEXT, _chip_widths())):
        if i == on_idx:
            k.r(x, cy, w, 7, INK)
            k.r(x + 1, cy + 1, w - 2, 5, ALARM)
            k.r(x + 1, cy + 1, w - 2, 1, HOT["2"])
            k.t(x + w / 2.0, cy + 1, txt, CREAM_HI, 5, "c", bold=True)
        else:
            k.r(x, cy, w, 7, fin["e"])
            k.r(x + 1, cy + 1, w - 2, 5, fin["m"])
            k.t(x + w / 2.0, cy + 1, txt, INK, 5, "c")
        x += w + CHIP_GAP
    return _chips_span()


def _draw_stage_button(k, lab, sub, active, bx, bw, led):
    """档位键帽（ui 局部，13 高）：led ∈ {'amber' 停机选中, 'green' 运行选中, 'dim' 未选中}。"""
    fin = G.FIN[FIN_NAME]
    by, bh = 112, 13
    G.plate(k, bx, by, bw, bh, fin["l"], fin["e"], fin["h"], fin["d"], cut=1)
    tx = bx + 6
    k.r(tx, by + 2, 4, 4, INK)
    if led == "green":
        k.r(tx + 1, by + 3, 2, 2, SCR["G"])
        k.r(tx + 1, by + 3, 2, 1, G.LASER["G"])
    elif led == "amber":
        k.r(tx + 1, by + 3, 2, 2, SCR["A"])
        k.r(tx + 1, by + 3, 2, 1, HOT["4"])
    else:
        k.r(tx + 1, by + 3, 2, 2, fin["m"])
    tx += 7
    k.t(tx, by + 1, lab, INK, 5.5, "l", bold=active)
    k.t(tx, by + 6, sub, INK if active else INK_SUB, 4, "l")


def build_ui():
    """构建机器 UI 面板（uw × 134 局部坐标 Kit）+ 计数/文本记录。"""
    assert UW <= G.UI_W_MAX
    fin = G.FIN[FIN_NAME]
    k = G.Kit(UW, G.PANEL_H)
    counts = {"chips": len(STATE["chips"]), "ports": len(PORTS), "stages": 3, "window": 1}

    # 搪瓷底板（3px 切角）+ 左侧 2px 混合动力强调条
    G.plate(k, 0, 0, UW, G.PANEL_H, fin["k"], fin["e"], fin["h"], fin["d"], cut=3)
    k.r(3, 23, 2, G.PANEL_H - 30, G.POWER[POWER])

    # 标题铭牌：W3 编号 + 中文名 + 英文副标 + 混合动力徽标
    G.draw_header(k, {"no": NO_TAG, "name": ZH, "en": EN.upper()},
                  {"fin": FIN_NAME, "power": POWER}, UW)

    st = STATE
    stage = RECIPES[st["stage"]]

    # ── 区 ② 输入槽井（4 格，2×2，只读）——ITEM_IN
    G.group_label(k, 7, 23, "输入 4 · 只读", FIN_NAME)
    _draw_slots(k, 7, 30, 4, 2, {0: ("used", "人星")}, counts, "slots_in")

    # ── 区 ③ 输出槽井（4 格，2×2，只读）——ITEM_OUT（应急龙息瓶 → 玻璃瓶）
    G.group_label(k, 49, 23, "输出 4 · 只读", FIN_NAME)
    _draw_slots(k, 49, 30, 4, 2, {0: ("out", "瓶")}, counts, "slots_out")

    # ── 区 ④ 进液罐：仿生龙息（FLUID_IN，4 000 mB 罐）
    k.t(95, 23, "仿生龙息", INK_VIOLET, 4, "c", bold=True)
    feed_pct = 100.0 * st["feed_mb"] / st["feed_max"]
    G.tank_v(k, 92, 31, 7, 22, feed_pct, C_VOID, C_VOID_HI, frame=BRASS["d"])
    k.t(95, 55.5, str(st["feed_mb"]), INK, 4.5, "c", bold=True, mono=True)
    k.t(95, 61, "mB", INK_SUB, 4, "c", mono=True)
    counts["tank_feed"] = 1

    # ── 区 ⑤ 读数条：FE / 应力 SU / 进度
    fe_pct = _pct(st["fe"], st["fe_max"])
    su_pct = _pct(st["stress"], st["stress_need"])
    pr_pct = _pct(st["ticks"], st["ticks_total"])
    G.slim_bar(k, 7, 68, 95, 7, "FE %s/%s" % (fmt_fe(st["fe"]), fmt_fe(st["fe_max"])),
               "%d%%" % fe_pct, fe_pct, G.POWER["fe"], G.GBLUE["l"])
    G.slim_bar(k, 7, 76, 95, 7, "应力 %d/%d SU" % (st["stress"], st["stress_need"]),
               "%d%%" % su_pct, su_pct, COPPER["l"], COPPER["h"])
    G.slim_bar(k, 7, 84, 95, 7, "进度 %d/%d 刻" % (st["ticks"], st["ticks_total"]),
               "%d%%" % pr_pct, pr_pct, SCR["G"], G.LASER["G"])
    counts["bars"] = 3

    # ── 区 ⑥ 签名仪表窗：多段分馏塔流程窗
    ix, iy, iw, ih = G.window(k, *WIN)
    _draw_tower_window(k, ix, iy, iw, ih, counts)

    # ── 区 ⑦ 状态行（静态 = 停机示例：琥珀 LED +「暂停 · 缺应力」+ 冻结提示）
    _draw_status_row(k, running=False)

    # ── 区 ⑧ 停机 chips（7 个，静态 = 停机示例：仅「缺应力」亮红）
    cy, cw = 104, UW - 14
    total = _draw_chips_row(k, CHIP_ON_STATIC)
    assert total <= cw, ("chips overflow", total, cw)
    note = "冻结进度 · 不吞料"
    assert G.tw(note, 5) + 8 <= cw - total, ("chips note", cw - total)
    k.t(201, cy + 1, note, G.fin_sub(FIN_NAME), 5, "r")

    # ── 区 ⑨ 底部静态档位（高温段 ● 琥珀 / 加热段 / 应急）
    for lab, sub, on, bx, bw in _stage_layout():
        _draw_stage_button(k, lab, sub, on, bx, bw, "amber" if on else "dim")

    # ── 区 ⑩ 端口指示条（7 口全接 = 亮灯）
    py = 126
    k.t(7, py, "端口", INK, 5, "l", bold=True)
    x = 7 + G.tw("端口", 5) + 5
    for lab, token, coord, col, hi_c in PORTS:
        k.r(x, py + 1, 4, 4, col)
        k.r(x, py + 1, 4, 1, hi_c)
        k.t(x + 6, py, lab, INK_SUB, 5, "l")
        x += 6 + G.tw(lab, 5) + 7
    assert x - 7 <= 7 + cw, ("ports overflow", x - 7)
    counts["ports_x_end"] = x - 7

    return k, counts


# ═══════════════════════════════════════════════════════════════════════════
# 动画（ANIM_R2）：预计算帧叠加 —— 整画布 392×256 坐标，叠加在 canvas.ops → state_ops 之后
#   · frames_ops（仅运行中播放）：只动塔板柱内区 [164,58,15,14]——
#       再沸器暖橙气泡上升（沸腾）+ 冷凝器冷青冷凝液滴下落回流（流向）；零文本 op。
#   · state_ops（状态补丁）：running = 绿 LED +「运行中 · 高温段分馏」+ 停机 chips 全暗 + 档位 LED 绿；
#       stopped = 空补丁（第一版静态画面本身即「暂停 · 缺应力」停机示例）。
#   ANIM_R2 已删除第一版的纯氛围动画：三只产物罐液面 ±1px 呼吸、4 层塔板液膜横移。
# ═══════════════════════════════════════════════════════════════════════════
def _col_static_ops():
    """塔板柱内区（164,58,15,14）的静态底图（与静态 canvas.ops 逐 op 一致，用于每帧还原）。"""
    ops = []
    # 5 道塔板线：NAVY.l 全宽 15 + 左端 3px NAVY.H
    for row in (59, 62, 65, 68, 71):
        ops.append(["r", 164, row, 15, 1, NAVY["l"]])
        ops.append(["r", 164, row, 3, 1, NAVY["H"]])
    # 降液管（1×2 NAVY.k，左右交替）
    for x, y in ((165, 60), (176, 63), (165, 66), (176, 69)):
        ops.append(["r", x, y, 1, 2, NAVY["k"]])
    # 静态馏分液滴（上冷青 → 中品红 → 下热橙）
    for x, y, c in ((167, 60, C_COLD), (173, 61, C_COLD), (169, 63, C_MAG), (174, 64, C_MAG),
                    (168, 66, C_MAG), (172, 67, C_MAG), (169, 69, C_RESID_HI), (174, 70, C_RESID_HI)):
        ops.append(["r", x, y, 1, 1, c])
    # 进料口塔内部分（虚空紫 2×2 + 顶行高光）
    ops.append(["r", 164, 67, 2, 2, C_VOID])
    ops.append(["r", 164, 67, 2, 1, C_VOID_HI])
    return ops


COL_STATIC = _col_static_ops()


def _frame_blocks(t):
    """第 t 帧的 1 个区块（与 anim.regions 顺序一致）——仅塔板柱内区 [164,58,15,14]：
       首 op = 完整覆盖该区的不透明底色矩形，其后为静态还原 + 该帧运动元素（气泡 / 冷凝液滴）。"""
    # 完整覆盖（塔筒底色）+ 逐 op 还原塔板线 / 降液管 / 静态液滴 / 进料口
    b = [["r", 164, 58, 15, 14, NAVY["d"]]]
    b += [list(o) for o in COL_STATIC]
    # 再沸器暖橙气泡 2×2（← 运行态 && 再沸器加热/沸腾）：
    #   自塔釜（窗内局部 y=36）沿塔板柱上升至塔顶（y=25），每帧 1 行、12 行无缝循环
    for bx, off in BUBBLES:
        yy = (36 - ((t + off) % 12)) + WIN_DY            # 画布 y 59..70
        b.append(["r", bx, yy, 2, 1, HOT["4"]])           # 泡顶高光 #eea055
        b.append(["r", bx, yy + 1, 2, 1, C_HOT_O])        # 泡体热橙 #ee8a3a
    # 冷凝器冷青冷凝液滴 1×2（← 运行态 && 塔顶冷凝/回流流向）：
    #   自冷凝器下沿（局部 y=25）下落回流至塔釜（y=36），每帧 1 行、12 行循环
    for dx, off in DROPS:
        yy = (25 + ((t + off) % 12)) + WIN_DY            # 画布 y 59..70
        b.append(["r", dx, yy, 1, 1, C_COLD_HI])          # 滴头高光 #a2e6ee
        b.append(["r", dx, yy + 1, 1, 1, C_COLD])         # 滴尾冷青 #4fd8e6
    return [b]


def _state_patch_regions_ui():
    """state_ops.running 补丁覆盖的 3 块（ui 局部）：状态行 / 停机 chips bbox / 选中的「高温段」键帽。"""
    lab, sub, on, bx, bw = _stage_layout()[0]
    return [(7, 94, 194, 10), (7, 104, _chips_span(), 8), (bx, 112, bw, 13)]


def build_state_ops():
    """运行态 / 停机态补丁（整画布坐标；画在 canvas.ops 之后、frames_ops 之前）。"""
    fin = G.FIN[FIN_NAME]
    k = G.Kit(UW, G.PANEL_H)
    # ── running 补丁（3 块，均先整块盖面板底色 fin.k 再重绘）──
    # ① 状态行 (7,94,194,10)：绿 LED +「运行中 · 高温段分馏」+ 右侧运行态提示
    k.r(7, 94, 194, 10, fin["k"])
    _draw_status_row(k, running=True)
    # ② 停机 chips bbox (7,104,chips_w,8)：7 枚全部重画为暗牌（无任何红色高亮）；
    #    右侧静态规则注记「冻结进度 · 不吞料」不在 bbox 内，保持静态
    cw_ = _chips_span()
    k.r(7, 104, cw_, 8, fin["k"])
    _draw_chips_row(k, None)
    # ③ 选中的「高温段」档位键帽：覆盖重绘 + 运行绿 LED（未选中键位保持静态暗 LED）
    lab, sub, on, bx, bw = _stage_layout()[0]
    k.r(bx, 112, bw, 13, fin["k"])
    _draw_stage_button(k, lab, sub, on, bx, bw, "green")
    running_ops = G.shift_ops(k.ops, UI_DX, UI_DY)
    # ── stopped 补丁：第一版静态画面本身就是「暂停 · 缺应力」停机示例
    #    （琥珀 LED + 缺应力亮红 chip + 选中档位琥珀 LED）→ 空补丁，像素与静态完全一致（自检断言）
    stopped_ops = []
    return {"running": running_ops, "stopped": stopped_ops}


def build_anim():
    regions = [list(COL_REGION)]
    frames_ops = []
    for t in range(ANIM_FRAMES):
        ops = []
        for b in _frame_blocks(t):
            ops.extend(b)
        frames_ops.append(ops)
    return {
        "fps": ANIM_FPS,
        "frames": ANIM_FRAMES,
        "summary": "运行中：分馏塔剖面窗内 3 枚暖橙气泡沿塔板柱上升（再沸器加热沸腾）、2 枚冷青冷凝液滴自冷凝器下落回流"
                   "（冷凝/回流流向）；温度与全部数字读数静止；8 fps · 24 帧 · 3 s 无缝循环。"
                   "停机（已停机状态）只画 stopped 补丁、不叠加任何 frames_ops（冻结第 0 帧）。",
        "binding": [
            "再沸器暖橙气泡（2×2：#eea055/#ee8a3a）上升 ← 运行态 && 再沸器加热（温程达标：高温段塔釜 260°C / 加热段塔釜 240°C，rb 热橙加热带）；每帧上移 1px、12 行循环（1.5 s/轮），相位 0/4/8 帧错开",
            "冷凝器冷青冷凝液滴（1×2：#a2e6ee/#4fd8e6）下落回流 ← 运行态 && 塔顶冷凝（cd 冷青翅片带 / 回流分配器 rf：高温段顶 150°C / 加热段侧线 180°C 温程）；每帧下移 1px、12 行循环（1.5 s/轮），相位 0/6 帧错开",
            "运行 / 停机切换由 anim.state_ops 表达：running → 绿 LED +「运行中 · 高温段分馏」+ 停机 chips 全暗 + 选中档位 LED 绿；stopped（= 静态基线）→ 琥珀 LED +「暂停 · 缺应力」+ 缺应力 chip 亮红；已停机不叠加任何 frames_ops（冻结第 0 帧）",
        ],
        "static": [
            "温度读数 150°C / 180°C / 260°C、底注温程、三只产物罐液面与 mB 数字、FE / 应力 / 进度条与全部文字、端口条 7 口 LED、槽位、进液罐读数静止（已删除第一版的罐液面 ±1px 呼吸与塔板液膜横移，纯氛围不保留）；状态行 / 停机 chips / 选中档位 LED 仅随 state_ops 在运行/停机两态间切换",
            "标题铭牌、动力徽标、仪表窗框 / 塔体 / 冷凝器翅片 / 再沸器加热带与火口 / 裙座基座 / 三只产物罐玻璃与刻度静止",
            "物品栏（原版 176×96）、JEI 左右占位静止，不参与动画；帧内无文本 op、无新增配色",
        ],
        "regions": regions,
        "state_ops": build_state_ops(),
        "frames_ops": frames_ops,
    }


def _rect_in(o, box):
    """op 为 r 且完整落在 box (x,y,w,h) 内。"""
    return (o[0] == "r" and o[1] >= box[0] and o[2] >= box[1]
            and o[1] + o[3] <= box[0] + box[2] and o[2] + o[4] <= box[1] + box[3])


def _rect_hit(a, b):
    """矩形 a（r op 或 (x,y,w,h) 元组）与 box b=(x,y,w,h) 是否相交。"""
    ax, ay, aw, ah = (a[1], a[2], a[3], a[4]) if a[0] == "r" else a[:4]
    bx, by, bw, bh = b
    return (min(ax + aw, bx + bw) - max(ax, bx) > 0) and (min(ay + ah, by + bh) - max(ay, by) > 0)


def self_check_anim(anim, cv):
    ck = []

    def chk(cond, msg):
        assert cond, "动画自检失败: " + msg
        return msg

    cw, ch = cv["w"], cv["h"]
    chk(anim["fps"] == 8, "fps = 8")
    n = anim["frames"]
    chk(n in (16, 24, 32) and n == ANIM_FRAMES == 24, "frames = 24（周期 24/8 = 3 s）")
    chk(len(anim["frames_ops"]) == n, "len(frames_ops) == frames == 24")
    regions = [tuple(r) for r in anim["regions"]]
    chk(regions == [COL_REGION] and len(regions) == 1,
        "regions 只保留塔板柱内区 [164,58,15,14]（已删罐液面 / 塔板液膜氛围区）")
    for i, (x, y, w, h) in enumerate(regions):
        chk(0 <= x and 0 <= y and x + w <= cw and y + h <= ch, "region 在画布内 %r" % ((x, y, w, h),))

    # 颜色只能来自本面板已有静态色（不新增配色），逐通道 ≤ 238，无纯黑纯白
    static_cols = set()
    for o in cv["ops"]:
        if o[0] == "r":
            static_cols.add(o[5])
        elif o[0] == "t":
            static_cols.add(o[4])
        elif o[0] == "p":
            static_cols.add(o[1])
        elif o[0] == "a":
            static_cols.add(o[6])

    def _color_ok(c):
        chk(bool(HEX_RE.match(c)) and c not in ("#000000", "#ffffff")
            and max(int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)) <= 238, "色值合规 %r" % (c,))
        chk(c in static_cols, "色 %r 不在本面板静态色板内（不新增配色）" % (c,))

    def _check_blocks(ops, boxes, tag):
        """从序列化 ops 独立校核：按 boxes 顺序切块；每块首 op = 完整覆盖该 box 的不透明矩形，
           块内其余 op 严格落在该 box 内（零溢出 / 无残影 / 无越界）。"""
        p = 0
        for bi, (rx, ry, rw, rh) in enumerate(boxes):
            chk(p < len(ops), "%s 缺块 %d 的覆盖矩形" % (tag, bi))
            o = ops[p]
            chk(o[0] == "r" and o[1] <= rx and o[2] <= ry and o[1] + o[3] >= rx + rw
                and o[2] + o[4] >= ry + rh, "%s 块 %d 首 op 非完整覆盖矩形" % (tag, bi))
            _color_ok(o[5])
            p += 1
            while p < len(ops):
                o = ops[p]
                if o[0] != "r":
                    chk(o[0] in ("t", "p", "a"), "op 类型合法 %r" % (o[0],))
                    p += 1
                    continue
                _, x, y, w, h, c = o
                if not (x >= rx and y >= ry and x + w <= rx + rw and y + h <= ry + rh):
                    break
                chk(isinstance(x, int) and isinstance(y, int) and w > 0 and h > 0, "矩形整数非空")
                chk(0 <= x and 0 <= y and x + w <= cw and y + h <= ch, "矩形在画布内 %r" % (o,))
                _color_ok(c)
                p += 1
        chk(p == len(ops), "%s 存在越出允许区的尾 op（%d/%d）" % (tag, p, len(ops)))

    max_ops = 0
    for t, ops in enumerate(anim["frames_ops"]):
        max_ops = max(max_ops, len(ops))
        chk(len(ops) <= 600, "frame %d ops %d ≤ 600" % (t, len(ops)))
        _check_blocks(ops, regions, "frame %d" % t)
        chk(all(o[0] == "r" for o in ops), "frame %d 全为矩形 op（无文本抖动）" % t)
        flat = []
        for b in _frame_blocks(t):
            flat.extend(b)
        chk(ops == flat, "frame %d 与 _frame_blocks(%d) 逐 op 一致" % (t, t))
    chk(max_ops <= 600, "每帧叠加 ops 上限 %d ≤ 600" % max_ops)

    # 无缝循环：t=N 的帧状态 == t=0；相邻帧有位移；全周期有运动
    chk(_frame_blocks(ANIM_FRAMES) == _frame_blocks(0), "frame N == frame 0（无缝循环）")
    diff_frames = sum(1 for t in range(n) if anim["frames_ops"][t] != anim["frames_ops"][(t + 1) % n])
    chk(diff_frames == n, "相邻帧均发生整数像素位移（%d/%d 帧）" % (diff_frames, n))
    # 8 fps 整数像素跳变：气泡每帧 -1 行（回绕 +11）、液滴每帧 +1 行（回绕 -11）
    for _, off in BUBBLES:
        ys = [36 - ((t + off) % 12) for t in range(n)]
        chk(all((ys[(t + 1) % n] - ys[t]) in (-1, 11) for t in range(n)), "气泡每帧上移 1px（12 行循环）")
        chk(25 <= min(ys) and max(ys) <= 36, "气泡行域 25..36（塔板柱内）")
    for _, off in DROPS:
        ys = [25 + ((t + off) % 12) for t in range(n)]
        chk(all((ys[(t + 1) % n] - ys[t]) in (1, -11) for t in range(n)), "冷凝液滴每帧下移 1px（12 行循环）")
        chk(25 <= min(ys) and max(ys) <= 36, "液滴行域 25..36（塔板柱内）")
    ck.append(chk(True, "fps=8 · frames=24（3 s 循环）· 仅 1 个 region（塔板柱内区）每帧首 op 完整覆盖 · 块内零溢出/零文本"))
    ck.append(chk(True, "每帧 ops %d（≤600）· 颜色均为本面板静态色 · 无残影/无越界 · 帧内仅气泡+冷凝液滴（无罐液面/液膜氛围项）" % max_ops))
    ck.append(chk(True, "无缝循环：frame N == frame 0；%d/%d 相邻帧均有 1px 整数位移（气泡上升 + 冷凝液滴下落）" % (diff_frames, n)))

    # ── state_ops（ANIM_R2）：running / stopped 两套状态补丁 ──
    so = anim.get("state_ops")
    chk(isinstance(so, dict) and set(so.keys()) == {"running", "stopped"}, "anim.state_ops 含 running / stopped 两键")
    run, stop = so["running"], so["stopped"]
    chk(isinstance(run, list) and len(run) > 0, "state_ops.running 为非空补丁")
    chk(isinstance(stop, list), "state_ops.stopped 为列表")
    allowed = [(x + UI_DX, y + UI_DY, w, h) for x, y, w, h in _state_patch_regions_ui()]
    # running 补丁：3 块（状态行 / chips bbox / 选中档位键帽）逐块完整覆盖、零溢出
    _check_blocks(run, allowed, "running")
    chk(all(o[0] in ("r", "t") for o in run), "running 补丁 ops 仅 r / t")
    for o in run:
        if o[0] == "t":
            xl, yt, xr, yb = _tbox(o)
            chk(xl >= 0 and yt >= 0 and xr <= cw and yb <= ch, "running 文本在画布内 %r" % (o[3],))
    # 状态行：绿 LED + 运行中文案 + 右侧提示；文本不重叠、不越出 ui 区
    st_o = next(o for o in run if o[0] == "t" and o[3] == STAGE_RUN_TEXT)
    hint_o = next(o for o in run if o[0] == "t" and o[3] == STAGE_RUN_HINT)
    chk(_tbox(st_o)[2] + 6 <= _tbox(hint_o)[0] + 0.01, "running 状态文字与右侧提示不重叠")
    chk(_tbox(hint_o)[2] <= 201 + UI_DX + 0.01 and _tbox(st_o)[0] >= 7 + UI_DX, "running 状态行文本不越界")
    chk(_tbox(st_o)[2] <= 201 + UI_DX and _tbox(hint_o)[0] >= 7 + UI_DX, "running 状态行文本在面板内")
    chk(any(o == ["r", UI_DX + 8, UI_DY + 96, 3, 3, SCR["G"]] for o in run), "running 状态 LED = 绿 SCR.G")
    chk(any(o == ["r", UI_DX + 8, UI_DY + 96, 3, 1, G.LASER["G"]] for o in run), "running 绿 LED 高光 LASER.G")
    # chips：7 枚全暗牌（无 ALARM / HOT.2 红高亮，无 CREAM_HI 红牌字），文案与静态 7 枚一致
    cb = allowed[1]
    chk(not any(o[0] == "r" and o[5] in (ALARM, HOT["2"]) and _rect_hit(o, cb) for o in run),
        "running chips 无红色高亮（无 ALARM / HOT.2）")
    chip_txt = [o for o in run if o[0] == "t" and cb[1] <= o[2] < cb[1] + cb[3]]
    chk(sorted(o[3] for o in chip_txt) == sorted(CHIP_TEXT), "running chips 7 枚文案齐全")
    chk(all(o[4] == INK for o in chip_txt), "running chips 全暗牌字色（INK）")
    chk(all(cb[0] <= _tbox(o)[0] and _tbox(o)[2] <= cb[0] + cb[2] for o in chip_txt), "running chips 文本不出 bbox")
    # 选中档位键帽：运行绿 LED
    b0 = allowed[2]
    chk(any(o[0] == "r" and o[5] == SCR["G"] and _rect_in(o, b0) for o in run), "running 选中档位 LED 置绿")
    chk(any(o[0] == "t" and o[3] == RECIPES[0]["zh"] for o in run), "running 档位键帽重绘「高温段」")
    # 不碰槽位 / 进液罐 / 读数条 / 仪表窗 / 物品栏；与 frames_ops 区域不相交
    prot = [(name, x + UI_DX, y + UI_DY, w, h) for name, x, y, w, h in REGIONS
            if name not in ("status", "chips", "buttons")]
    prot += [("inv", cv["inv"]["x"], cv["inv"]["y"], cv["inv"]["w"], cv["inv"]["h"]),
             ("gap", cv["gap"]["x"], cv["gap"]["y"], cv["gap"]["w"], cv["gap"]["h"])]
    for o in run:
        if o[0] != "r":
            continue
        for name, px, py, pw, ph in prot:
            chk(not _rect_hit(o, (px, py, pw, ph)), "running 补丁触碰受保护区 %s %r" % (name, o))
        chk(not _rect_hit(o, regions[0]), "running 补丁与 frames_ops region 不相交 %r" % (o,))
    # stopped：空补丁，且静态画面本身 = 停机示例（暂停 · 缺应力 / 琥珀 LED / 缺应力亮红 chip / 选中档位琥珀 LED）
    chk(stop == [], "stopped 为空补丁（与静态逐像素一致）")
    txts = [o[3] for o in cv["ops"] if o[0] == "t"]
    chk(STATE["status"] in txts and STAGE_STOP_HINT in txts, "静态状态行 = 「%s」+ 原停机提示" % STATE["status"])
    chk(any(o == ["r", UI_DX + 8, UI_DY + 96, 3, 3, SCR["A"]] for o in cv["ops"]), "静态状态 LED = 琥珀 SCR.A（停机）")
    chk(any(o == ["r", UI_DX + 8, UI_DY + 96, 3, 1, HOT["4"]] for o in cv["ops"]), "静态琥珀 LED 高光 HOT.4")
    chk(any(o[0] == "r" and o[5] == ALARM and _rect_in(o, cb) for o in cv["ops"]), "静态缺应力 chip 亮红 ALARM")
    chk(any(o[0] == "t" and o[3] == "缺应力" and o[4] == CREAM_HI for o in cv["ops"]), "静态缺应力 chip 文字 CREAM_HI")
    chk(not any(o[0] == "t" and o[3] == STAGE_RUN_TEXT for o in cv["ops"]), "静态画面不含运行中文案（补丁专属）")
    chk(any(o[0] == "r" and o[5] == SCR["A"] and _rect_in(o, b0) for o in cv["ops"]), "静态选中档位 LED = 琥珀（停机）")
    ck.append(chk(True, "state_ops.running（%d ops）：状态行绿 LED+「%s」/ chips 7 枚全暗无红 / 选中档位 LED 绿" % (
        len(run), STAGE_RUN_TEXT)))
    ck.append(chk(True, "state_ops.stopped = []（静态即停机示例：琥珀 LED+「%s」+ 缺应力亮红 chip，逐像素一致）" % STATE["status"]))
    ck.append(chk(True, "state_ops 不碰槽位 / 进液罐 / 读数条 / 仪表窗 / 物品栏，且与 frames region 不相交"))
    return ck


# ═══════════════════════════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════════════════════════
def _tbox(o):
    """文本 op → (xl, y, xr, yb)。"""
    _, x, y, s, c, size, flags, align = o
    w = G.tw(s, size, bool(flags & 2))
    xl = x if align == 0 else (x - w / 2.0 if align == 1 else x - w)
    return xl, float(y), xl + w, y + size


def ui_gap_ok(cv):
    ui, inv = cv["ui"], cv["inv"]
    return ui["h"] + cv["gap"]["h"] + inv["h"] == 240 and cv["gap"]["h"] == 10


def self_check(ui_k, counts, cv, inv_k):
    ck = []
    fin = G.FIN[FIN_NAME]

    def chk(cond, msg):
        assert cond, "自检失败: " + msg
        return msg

    # 1) 尺寸 / 双框
    ck.append(chk(UW <= G.UI_W_MAX and G.PANEL_H == 134,
                  "uw=%d ≤ 208 · PANEL_H=134" % UW))
    cw, ch = cv["w"], cv["h"]
    # G.build_canvas：高 = PAD 8 + 栈高 240（PANEL_H 134 + 缝 10 + 物品栏 96）+ PAD 8 = 256
    ck.append(chk(cw == 184 + UW and ch == 240 + 2 * G.PAD and ch == 256,
                  "画布 %d×%d = 184+uw × 256（栈高 240 + 上下 PAD 8×2）" % (cw, ch)))
    ck.append(chk(ui_gap_ok(cv), "ui 134 + 缝 10 + inv 96 = 240（≤240）"))
    ui, inv = cv["ui"], cv["inv"]
    ck.append(chk((ui["x"], ui["y"], ui["w"], ui["h"]) == (38, 8, UW, G.PANEL_H),
                  "ui 区 (38,8,%d,134) 不越界" % UW))
    ck.append(chk(inv["w"] == 176 and inv["h"] == 96, "物品栏 176×96（原版外观）"))
    ck.append(chk(inv["y"] == ui["y"] + ui["h"] + 10, "机器 UI 与物品栏间 10px 缝"))
    ck.append(chk(ui["x"] >= 8 + 24 + 6 and ui["x"] + ui["w"] + 6 + 132 + 8 == cw
                  and inv["x"] >= 0 and inv["x"] + inv["w"] <= cw
                  and inv["y"] + inv["h"] + 8 == ch,
                  "ui/inv/缝/JEI 占位均在画布内（不留越界）"))

    # 2) 面板内 ops 合法 / 在界内 / 色值合规（无纯黑纯白、通道 ≤ 238）
    ui_ok = {"r": 0, "t": 0, "p": 0, "a": 0}
    for o in ui_k.ops:
        chk(o[0] in ui_ok, "ops 类型合法 %r" % (o[0],))
        ui_ok[o[0]] += 1
        if o[0] == "r":
            _, x, y, w, h, c = o
            chk(all(isinstance(v, int) for v in (x, y, w, h)) and w > 0 and h > 0,
                "矩形整数且非空 %r" % (o,))
            chk(x >= 0 and y >= 0 and x + w <= UW and y + h <= G.PANEL_H,
                "矩形在面板内 %r" % (o,))
            chk(bool(HEX_RE.match(c)) and c not in ("#000000", "#ffffff")
                and max(int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)) <= 238,
                "矩形色值合规 %r" % (c,))
        elif o[0] == "t":
            _, x, y, s, c, size, flags, align = o
            chk(bool(s) and bool(HEX_RE.match(c)) and c not in ("#000000", "#ffffff")
                and max(int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)) <= 238,
                "文本色值合规 %r" % (c,))
            chk(flags in (0, 1, 2, 3) and align in (0, 1, 2), "文本 flags/align 合法")
            xl, yt, xr, yb = _tbox(o)
            chk(xl >= -0.01 and xr <= UW + 0.01 and yt >= 0 and yb <= G.PANEL_H + 0.01,
                "文本不出面板 %r → %.1f..%.1f / %.1f..%.1f" % (s, xl, xr, yt, yb))
        elif o[0] == "p":
            _, c, pts = o
            chk(len(pts) >= 6 and len(pts) % 2 == 0 and bool(HEX_RE.match(c)), "多边形合法")
            chk(all(isinstance(v, int) for v in pts), "多边形象素整数")
            chk(all(0 <= pts[i] <= UW and 0 <= pts[i + 1] <= G.PANEL_H for i in range(0, len(pts), 2)),
                "多边形在面板内")
        else:  # a
            _, cx, cy, rr, a0, a1, c, thick = o
            chk(rr > 0 and thick >= 1 and bool(HEX_RE.match(c)), "弧合法")
            chk(cx - rr - thick >= 0 and cx + rr + thick <= UW and cy - rr - thick >= 0
                and cy + rr + thick <= G.PANEL_H, "弧在面板内")
    ck.append(chk(sum(ui_ok.values()) > 300,
                  "ops 均为 r/t/p/a（r %d · t %d · p %d · a %d）" % (
                      ui_ok["r"], ui_ok["t"], ui_ok["p"], ui_ok["a"])))

    # 3) 画布 ops 合法 / 在界内（含 JEI + 物品栏 + 面板）
    for o in cv["ops"]:
        chk(o[0] in ("r", "t", "p", "a"), "canvas ops 类型合法")
        if o[0] == "r":
            _, x, y, w, h, c = o
            chk(x >= 0 and y >= 0 and x + w <= cw and y + h <= ch, "canvas 矩形在画布内")
            chk(bool(HEX_RE.match(c)), "canvas 矩形色值")
        elif o[0] == "t":
            xl, yt, xr, yb = _tbox(o)
            chk(xl >= -0.01 and xr <= cw + 0.01 and yt >= 0 and yb <= ch + 0.01,
                "canvas 文本不出画布 %r" % (o[3],))
            chk(bool(HEX_RE.match(o[4])), "canvas 文本色值")
        elif o[0] == "p":
            _, c, pts = o
            chk(len(pts) >= 6 and len(pts) % 2 == 0 and bool(HEX_RE.match(c)), "canvas 多边形合法")
            chk(all(0 <= pts[i] <= cw and 0 <= pts[i + 1] <= ch for i in range(0, len(pts), 2)),
                "canvas 多边形在画布内")
        else:
            _, cx, cy, rr, a0, a1, c, thick = o
            chk(rr > 0 and thick >= 1 and bool(HEX_RE.match(c)), "canvas 弧合法")
            chk(cx - rr - thick >= 0 and cx + rr + thick <= cw and cy - rr - thick >= 0
                and cy + rr + thick <= ch, "canvas 弧在画布内")
    ck.append(chk(True, "canvas 全部 ops 合法且不出画布"))

    # 4) 物品栏原版外观（36 槽 + 176×96 + 只读）
    for o in inv_k.ops:
        if o[0] == "r":
            _, x, y, w, h, c = o
            chk(0 <= x and 0 <= y and x + w <= 176 and y + h <= 96, "物品栏矩形在 176×96 内")
    n_vslot = sum(1 for o in inv_k.ops if o[0] == "r" and o[3] == 18 and o[4] == 18
                  and o[5] == G.VANILLA["slot"])
    ck.append(chk(n_vslot == 36, "物品栏原版外观 176×96 · 36 槽（3×9 + 1×9）"))

    # 5) 区划不重叠且在面板内
    for name, x, y, w, h in REGIONS:
        chk(x >= 0 and y >= 0 and x + w <= UW and y + h <= G.PANEL_H, "区划在面板内 " + name)
    for i in range(len(REGIONS)):
        for j in range(i + 1, len(REGIONS)):
            a, b = REGIONS[i], REGIONS[j]
            ox = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            oy = min(a[2] + a[4], b[2] + b[4]) - max(a[2], b[2])
            chk(ox <= 0 or oy <= 0, "区划不重叠 %s / %s" % (a[0], b[0]))
    ck.append(chk(True, "10 个区划两两不重叠且在 208×134 内"))

    # 6) 签名仪表窗：内容不越窗内区（108,26,90,64）
    wx, wy, ww, wh = WIN_INNER
    n_win_t = 0
    for o in ui_k.ops:
        if o[0] == "t":
            xl, yt, xr, yb = _tbox(o)
            if xr > wx and xl < wx + ww and yt >= wy - 2 and yb <= wy + wh + 2 and yt >= wy:
                n_win_t += 1
                chk(xl >= wx - 0.01 and xr <= wx + ww + 0.01 and yt >= wy and yb <= wy + wh + 0.01,
                    "仪表窗文本在窗内 %r → %.1f..%.1f" % (o[3], xl, xr))
        elif o[0] == "r":
            _, x, y, w, h, c = o
            if x >= wx and y >= wy and y < wy + wh and x < wx + ww:
                chk(x + w <= wx + ww and y + h <= wy + wh,
                    "仪表窗像素在窗内 (%d,%d,%d,%d)" % (x, y, w, h))
    ck.append(chk(n_win_t >= 20, "仪表窗内 %d 条文本全部在 90×64 内区" % n_win_t))

    # 7) 槽 / 罐 / 条 / chips / 档位 / 端口 数量与配方一致
    chk(counts.get("window") == 1, "签名仪表窗 ×1")
    chk(counts.get("slots_in") == 4 and counts.get("slots_out") == 4, "物品槽 4 入 + 4 出 = 8")
    chk(counts.get("tank_feed") == 1 and counts.get("tank_win") == 3, "流体罐 1 进 + 3 产物 = 4")
    chk(counts.get("bars") == 3, "读数条 FE / 应力 / 进度 = 3")
    chk(counts.get("chips") == 7, "停机 chips = 7")
    chk(counts.get("stages") == 3, "底部档位 = 3（高温段/加热段/应急）")
    chk(counts.get("ports") == 7 and len(G.GBLUE) > 0, "端口指示 = 7（roles 精确一致）")
    ck.append(chk(True, "数量：槽 4+4 · 罐 1+3 · 条 3 · chips 7 · 档位 3 · 端口 7 · 窗 1"))

    # 8) 配方数值一致性（与内存设计稿定案逐项核对）
    hi, ht = RECIPES
    chk(hi["rid"] == "distill_void_star" and hi["in_item"] == "人工下界之星"
        and hi["star_mb"] == 2000 and hi["residue_mb"] == 250
        and hi["ticks"] == 300 and hi["fe"] == 48000 and hi["fe"] // hi["ticks"] == 160
        and hi["su"] == 48 and hi["heat"] == "高温" and hi["t_top"] == 150 and hi["t_bottom"] == 260,
        "高温段配方数值")
    chk(ht["rid"] == "distill_bionic_breath" and ht["in_fluid"] == ("仿生龙息", 2000)
        and ht["breath_mb"] == 1000 and ht["residue_mb"] == 1000
        and ht["ticks"] == 100 and ht["fe"] == 16000 and ht["fe"] // ht["ticks"] == 160
        and ht["su"] == 32 and ht["heat"] == "加热" and ht["t_side"] == 180 and ht["t_bottom"] == 240,
        "加热段配方数值")
    e0, e1 = EMERG
    chk(e0["star_mb"] == 500 and e0["residue_mb"] == 50 and e0["ticks"] == 300 and e0["su"] == 48,
        "应急·原版星 1/4")
    chk(e1["breath_mb"] == 250 and e1["residue_mb"] == 100 and e1["out_item"] == "玻璃瓶"
        and e1["ticks"] == 100 and e1["su"] == 32, "应急·龙息瓶 1/4 + 玻璃瓶")
    chk(OUT_TANK_MAX == 4000 and FEED_TANK_MAX == 4000, "进/出液罐 4,000 mB")
    ck.append(chk(True, "配方 4 条（高温段/加热段/应急×2）与定案逐项一致"))

    # 9) 示例读数自洽
    st = STATE
    chk(_pct(st["fe"], st["fe_max"]) == 60 and _pct(st["ticks"], st["ticks_total"]) == 62
        and _pct(st["stress"], st["stress_need"]) == 0, "FE 60% / 进度 62% / 应力 0%")
    chk(st["ticks"] < st["ticks_total"] and st["fe"] >= 0 and st["status"].startswith("暂停"),
        "冻结在 186/300 刻 = 62%")
    chk(sum(1 for _, on in st["chips"] if on) == 1 and st["chips"][1] == ("缺应力", True),
        "停机 chips 仅 1 个高亮（缺应力）")
    for kk, d in (("star", TANKS[0]), ("breath", TANKS[1]), ("residue", TANKS[2])):
        chk(abs(d[2] - 100.0 * st["tanks"][kk] / OUT_TANK_MAX) < 0.01, "罐 %s 液位与 mB 一致" % kk)
    ck.append(chk(True, "示例读数：FE 38 400/64 000=60% · 应力 0/48 SU=0% · 186/300 刻=62% · 4 罐液位一致"))

    # 10) 面板文本覆盖（内容清单）
    txts = [o[3] for o in ui_k.ops if o[0] == "t"]
    joined = " | ".join(txts)
    need = ["W3", ZH, EN.upper(), "FE+应力", "输入 4 · 只读", "输出 4 · 只读", "人星", "瓶",
            "仿生龙息", "星馏", "息馏", "釜残", "2000", "1000", "1250", "mB",
            "150°C", "260°C", "180°C", "240", "高温段", "加热段", "应急",
            "缺电", "缺应力", "缺热", "缺料", "缺液", "输出满", "结构未成型",
            "物品进", "物品出", "液进", "液出", "FE", "应力", "中控",
            "FE 38 400/64 000", "应力 0/48 SU", "进度 186/300 刻", "60%", "0%", "62%",
            "300刻", "48kFE", "48SU", "100刻", "16kFE", "32SU", "原版 1/4 产率"]
    miss = [s for s in need if s not in joined]
    ck.append(chk(not miss, "面板文本覆盖缺失项: %r" % (miss,)))

    # 11) 状态行 / chips / 档位 / 端口 文案互不重叠
    st_w = G.tw(st["status"], 6)
    hint_w = G.tw("示例高亮：缺应力（需 %d SU）· 进度冻结 %d/%d 刻" % (
        st["stress_need"], st["ticks"], st["ticks_total"]), 5)
    chk(16 + st_w + 6 <= 201 - hint_w, "状态行与右侧提示不重叠")
    chk(counts["ports_x_end"] <= 7 + (UW - 14), "端口条不出界 (%d ≤ 201)" % counts["ports_x_end"])
    ck.append(chk(True, "状态行/提示、端口条宽度均不重叠（状态 %.1f + 提示 %.1f）" % (st_w, hint_w)))

    # 12) 0 外链 / 无渐变矢量
    blob = json.dumps(cv, ensure_ascii=False)
    chk("http://" not in blob and "https://" not in blob and "url(" not in blob
        and "linearGradient" not in blob, "0 外链 / 0 矢量渐变")
    ck.append(chk(True, "0 外链 · 纯像素 ops · 无渐变/模糊/贴图"))

    # 13) 色板来源（面板饰面 = PAL['steel']）
    chk(fin["k"] == G.PAL["steel"]["k"] and fin["e"] == G.PAL["steel"]["e"], "饰面取 PAL['steel']")
    chk(G.POWER[POWER] == "#8a6fc8", "hybrid 徽标紫 #8a6fc8")
    ck.append(chk(True, "色板：FIN['steel'] 取 PAL['steel'] · 动力紫 #8a6fc8 · 塔身 ROUND6 工业藏青 7 档"))

    return ck


# ═══════════════════════════════════════════════════════════════════════════
# 汇总字段（info / legend / notes）
# ═══════════════════════════════════════════════════════════════════════════
def build_info():
    hi, ht = RECIPES
    e0, e1 = EMERG
    return [
        {"label": "定位与饰面",
         "text": "W3 虚空蒸馏塔 Void Distillation Tower —— 7×7×13 终局奇观级多段分馏高塔；面板饰面 steel"
                 "（工业钢灰，PAL['steel']），混合动力 FE+应力（紫 #8a6fc8 徽标 + 左侧 2px 动力强调条）。"},
        {"label": "档位① 高温段",
         "text": "%s：%s×1 → 虚空星馏分 %d mB + 虚空釜残 %d mB；%d 刻 / %s FE（%d FE/t）/ %d SU / %s；"
                 "塔顶冷凝 %d°C / 再沸器 %d°C。" % (
                     hi["rid"], hi["in_item"], hi["star_mb"], hi["residue_mb"], hi["ticks"],
                     fmt_fe(hi["fe"]), hi["fe"] // hi["ticks"], hi["su"], hi["heat"],
                     hi["t_top"], hi["t_bottom"])},
        {"label": "档位② 加热段",
         "text": "%s：仿生龙息 %d mB → 虚空息馏分 %d mB + 虚空釜残 %d mB；%d 刻 / %s FE（%d FE/t）/ %d SU / %s；"
                 "侧线 %d°C / 塔釜 %d°C。" % (
                     ht["rid"], ht["in_fluid"][1], ht["breath_mb"], ht["residue_mb"], ht["ticks"],
                     fmt_fe(ht["fe"]), ht["fe"] // ht["ticks"], ht["su"], ht["heat"],
                     ht["t_side"], ht["t_bottom"])},
        {"label": "应急路线",
         "text": "原版下界之星×1 → 虚空星馏分 %d mB + 虚空釜残 %d mB（高温，%d 刻 / %d SU）；"
                 "龙息瓶×1 → 虚空息馏分 %d mB + 玻璃瓶×1 + 虚空釜残 %d mB（加热，%d 刻 / %d SU）；"
                 "1/4 产率，仅应急（档位『应急』）。" % (
                     e0["star_mb"], e0["residue_mb"], e0["ticks"], e0["su"],
                     e1["breath_mb"], e1["residue_mb"], e1["ticks"], e1["su"])},
        {"label": "槽位井",
         "text": "左列只读槽 4 入（ITEM_IN:S）+ 4 出（ITEM_OUT:S）：输入示例 人工下界之星（「人星」）；"
                 "输出示例 玻璃瓶（「瓶」，仅应急龙息瓶路线）；物品只经端口进出，控制器不存料。"},
        {"label": "进液罐",
         "text": "物品槽右侧竖罐：仿生龙息 %s / %s mB（虚空紫 #bd9cee），FLUID_IN:W 经进料立管 rp 上塔；"
                 "高温段进料为物品，不耗此罐。" % (fmt_fe(STATE["feed_mb"]), fmt_fe(STATE["feed_max"]))},
        {"label": "读数条",
         "text": "FE %s / %s FE（%d%%，高温段 48,000 FE/批）；应力 %d / %d SU（%d%%，示例缺应力冻结）；"
                 "进度 %d / %d 刻（%d%%）；温程指示 高温 亮 / 加热 暗。" % (
                     fmt_fe(STATE["fe"]), fmt_fe(STATE["fe_max"]), _pct(STATE["fe"], STATE["fe_max"]),
                     STATE["stress"], STATE["stress_need"], _pct(STATE["stress"], STATE["stress_need"]),
                     STATE["ticks"], STATE["ticks_total"], _pct(STATE["ticks"], STATE["ticks_total"]))},
        {"label": "签名仪表窗",
         "text": "96×70 黄铜包边玻璃窗（内 90×64）· 多段分馏塔流程：品红 2×2 放空帽 → 冷青翅片冷凝器 150°C →"
                 " 回流段 + 七层塔板柱（侧线 180°C）→ 热橙再沸器 260°C（火口）→ 裙座/退台基座；左接铜-热橙预热段"
                 "进料管；右列三只 4 000 mB 产物竖罐 星馏 2000 / 息馏 1000 / 釜残 1250 mB；底注两档温程。"},
        {"label": "状态与停机",
         "text": "状态行「暂停 · 缺应力」；停机 chips 7 个：缺电 / 缺应力（示例高亮）/ 缺热 / 缺料 / 缺液 / 输出满 /"
                 " 结构未成型；冻结进度、不吞料、无冷却液。"},
        {"label": "档位与端口",
         "text": "底部静态档位 ●高温段（选）/ 加热段 / 应急；端口条 7/7 亮灯：物品进 ITEM_IN:S(0,0,6) ·"
                 " 物品出 ITEM_OUT:S(6,0,6) · 液进 FLUID_IN:W(0,0,3) · 液出 FLUID_OUT:E(6,0,4) ·"
                 " FE:E(6,0,1) · 应力 STRESS:N(3,0,0) · 中控 CONTROLLER:S(3,0,6)。"},
    ]


def build_legend():
    return [
        "面板饰面 steel（PAL['steel']）：e #4f544b · d #5c6158 · m #8f9488 · k #989d90 · l #a3a89b · h #b2b6a8 · H #c0c4b6（工具/v4_textures_v5.py）。",
        "动力徽标 hybrid 紫 #8a6fc8（POWER['hybrid']；FE 冷蓝 #4a86c8 + 应力铜）+ 左侧 2px 动力强调条（y 23→127）。",
        "仪表窗玻璃：G.window 黄铜包边（BRASS）+ G.glass：SCR T #1c2630 内框 / SCR S #0d1013 深玻璃底。",
        "塔身剖面工业藏青 7 档（ROUND6 主壳，源 预览/终局奇观-20261228/_work/void_distillation_tower/design.md）：x #17222e · e #1e2a38 · d #263648 · m #31465c · k #405870 · l #58738c · h #86a0b5 · H #a8bccb。",
        "热橙（再沸器 / 预热段 / 釜残）：O #ee8a3a · 高光 #e89a4e · HOT 1–4 #b24a26 / #cf6230 / #e8853f / #eea055 · 铜 COPPER。",
        "冷青（冷凝器 / 星馏分）：C #4fd8e6 · 高光 #a2e6ee · 暗冷青 c #2c8fa4。",
        "品红（放空气芯 / 息馏分）：v #ee8ad0 · 高光 #eeb6dc · 暗 #a24f86（加热段侧线 180°C 暗显 #b07aa2）。",
        "仿生龙息进料：虚空紫 #bd9cee · 高光 #d8c4ee；steel 浅底标签字色 #4b3a7a。",
        "读数条 / 状态：FE #4a86c8（高光 GBLUE.l #a8d2e2）· 应力铜 #cf8353（高光 #e6a87a）· 进度绿 SCR.G #4e9a5a（高光 LASER.G #63c06c）· 报警 ALARM #b24a26 · 状态灯 SCR.A #d9a441。",
        "槽位 / 图标：G.draw_slot + TILE（used 钢灰 / out 黄铜）字母符号占位（人星 = 人工下界之星，瓶 = 玻璃瓶），不嵌任何贴图。",
        "文意：液色语义 = 冷青 塔顶轻馏分（星馏分）/ 品红 侧线中馏分（息馏分）/ 热橙暗 塔釜釜残 / 虚空紫 龙息进料。",
    ]


def build_notes():
    return [
        "示例状态：暂停 · 缺应力（当前档位 高温段，处理人工下界之星；进度冻结在 186/300 刻 = 62%，不吞输入）；其余 6 个停机 chip 为暗牌。",
        "本轮为纯 GUI 设计稿：槽位只读、底部档位/按钮为静态示意 + LED，不参与交互与动画；窗口内无动态层。",
        "物品槽按 GasMachineBlockEntity 口径画 4 进 + 4 出只读；主路线（人工下界之星 / 仿生龙息）无物品产出，输出槽「瓶」仅对应应急路线 原版龙息瓶 → 玻璃瓶×1。",
        "流体：FLUID_IN 1 只进液罐（仿生龙息，示意 1 250 / 4 000 mB）；FLUID_OUT 2 只 4 000 mB 出液罐按馏分占罐，跨配方共 3 种出液（虚空星馏分 / 虚空息馏分 / 虚空釜残），故仪表窗画 3 只产物罐示意（2 000 / 1 000 / 1 250 mB，实机按档位占 2 罐）。",
        "配方：高温段 distill_void_star 人工下界之星×1 → 虚空星馏分 2000 mB + 虚空釜残 250 mB（300 刻 / 48,000 FE = 160 FE/t / 48 SU / 高温，顶 150°C / 釜 260°C）；加热段 distill_bionic_breath 仿生龙息 2000 mB → 虚空息馏分 1000 mB + 虚空釜残 1000 mB（100 刻 / 16,000 FE / 32 SU / 加热，侧 180°C / 釜 240°C）。",
        "应急路线（1/4 产率）：原版下界之星×1 → 星馏分 500 mB + 釜残 50 mB（300 刻 / 48,000 FE / 48 SU / 高温）；龙息瓶×1 → 息馏分 250 mB + 玻璃瓶×1 + 釜残 100 mB（100 刻 / 16,000 FE / 32 SU / 加热）。",
        "温度（顶 150°C / 釜 260°C / 侧 180°C / 釜 240°C）为设计稿抽象读数，不写入配方；仪表窗按当前档位（高温段）亮显 150°C / 260°C，加热段 180°C 暗显，底注列出两档温程（釜 240°C）。",
        "机位/端口沿用 ROUND6 7×7×13 塔：IN:S(0,0,6) · OUT:S(6,0,6) · K:S(3,0,6) · FLUID_IN:W(0,0,3) · FLUID_OUT:E(6,0,4) · FE:E(6,0,1) · STRESS:N(3,0,0)；7 接口两两曼哈顿距离 ≥2。",
        "实装需配套 Menu + 数据槽：进度（刻）、FE 缓冲、应力、进液罐、出液罐（按馏分占罐）、当前档位/温程、停机原因位；本轮不改 src/、工具/、git。",
        "动画（ANIM_R2 · 8 fps · 24 帧 · 3 s 无缝循环）：frames_ops 仅覆盖塔板柱内区 [164,58,15,14]——3 枚暖橙气泡上升（再沸器沸腾，每帧 1px、12 行循环）+ 2 枚冷青冷凝液滴下落回流（塔顶冷凝，每帧 1px），零文本；已删除第一版三只产物罐液面 ±1px 呼吸与 4 层塔板液膜横移（纯氛围）。anim.state_ops：running 补丁 = 状态行绿 LED +「运行中 · 高温段分馏」+ 停机 chips 7 枚全暗牌 + 选中档位 LED 绿（3 块完整覆盖：状态行 / chips bbox / 高温段键帽）；stopped 补丁 = 空数组（静态画面即「暂停 · 缺应力」停机示例：琥珀 LED + 缺应力亮红 chip）。绘制顺序 canvas.ops → state_ops[当前状态] →（仅运行中）frames_ops[f]；已停机冻结第 0 帧。静态 canvas.ops 未改动（sha256 护栏）。",
    ]


# ═══════════════════════════════════════════════════════════════════════════
# 总装 / 输出
# ═══════════════════════════════════════════════════════════════════════════
def _static_ops_sha(cv):
    s = json.dumps(cv["ops"], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def build_panel():
    ui_k, counts = build_ui()
    inv_k = G.build_inventory()
    regions = {name: {"x": x, "y": y, "w": w, "h": h} for name, x, y, w, h in REGIONS}
    cv = G.build_canvas(ui_k, UW, regions)
    # 静态画布护栏：第一版静态 canvas.ops 必须逐字节不变
    assert len(cv["ops"]) == STATIC_OPS_N, ("静态 ops 数变化", len(cv["ops"]))
    assert _static_ops_sha(cv) == STATIC_OPS_SHA256, "静态 canvas.ops 被改动（sha256 不一致）"
    checks = self_check(ui_k, counts, cv, inv_k)
    anim = build_anim()
    checks += self_check_anim(anim, cv)
    checks.append("静态 canvas.ops 未改动：%d ops · sha256 %s…（与第一版一致）" % (
        len(cv["ops"]), STATIC_OPS_SHA256[:12]))
    return {
        "id": MID,
        "no": NO,
        "zh": ZH,
        "en": EN,
        "uw": UW,
        "fin": FIN_NAME,
        "power": POWER,
        "canvas": cv,
        "info": build_info(),
        "legend": build_legend(),
        "notes": build_notes(),
        "anim": anim,
    }, counts, checks


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    panel, counts, checks = build_panel()
    out = HERE / "panel.json"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(panel, f, ensure_ascii=False, indent=1)
        f.write("\n")
    cv = panel["canvas"]
    anim = panel["anim"]
    raw = out.read_bytes()
    print("OK void_distillation_tower (W3 虚空蒸馏塔): uw=%d fin=%s power=%s canvas=%dx%d ops=%d"
          % (panel["uw"], panel["fin"], panel["power"], cv["w"], cv["h"], len(cv["ops"])))
    print("   counts: slots_in=%d slots_out=%d tank_feed=%d tank_win=%d bars=%d chips=%d stages=%d ports=%d"
          % (counts["slots_in"], counts["slots_out"], counts["tank_feed"], counts["tank_win"],
             counts["bars"], counts["chips"], counts["stages"], counts["ports"]))
    fl = [len(f) for f in anim["frames_ops"]]
    so = anim["state_ops"]
    print("   anim: fps=%d frames=%d period=%.1fs regions=%d frame_ops=%d..%d state_ops(running=%d, stopped=%d)"
          % (anim["fps"], anim["frames"], anim["frames"] / float(anim["fps"]),
             len(anim["regions"]), min(fl), max(fl), len(so["running"]), len(so["stopped"])))
    print("   sha256(panel.json)=%s · %d bytes (%.1f KB)" % (
        hashlib.sha256(raw).hexdigest(), len(raw), len(raw) / 1024.0))
    for c in checks:
        print("  [OK] " + c)
    print("  -> %s (%d bytes)" % (out.name, out.stat().st_size))


if __name__ == "__main__":
    main()
