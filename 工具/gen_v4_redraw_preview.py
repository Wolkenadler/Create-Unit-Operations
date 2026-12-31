#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_redraw_preview.py —— 第四代「贴图重画试验板」（4 件代表方块 · 去 AI 味手绘规则）。

只写预览目录：
  预览/第四代-贴图重画试验-20261226/
    index.html
    _tex/new_<short>_<side|up|down>_mNN.png      （4 件 × 3 面函数 × 16 mask = 192 张，16×16）
    _views/*.png                                 （新旧对照 / 光照模拟 / 连纹场景 / 条文放大）
    _create/andesite_casing.png, brass_casing.png（从 Create jar 只读提取的 16×16 参照）
不碰 src/、不改任何已有生成器、不构建 / 部署 / commit / 写记忆。幂等。

口径（新画风硬规则）：
  · 每张面 = 16×16 字符画逐像素字面量（字符 = 色阶角色 e/d/m/l/h + 点缀色 b=黄铜 / r=暖高光·锈/底漆）。
  · 每件 7 色色板（hue-shift：暗部偏冷/偏紫，亮部偏暖），每面 5–8 色；亮部 ≤238。
  · 禁模板盖章：不要 1px 通配内框 + 四角黄铜螺栓；每件一个主结构 + 1–2 个手绘事件；两档节奏 + 破坏完美。
  · 连纹 mask 契约：bit1=上边 row0、bit2=下边 row15、bit4=左边 col0、bit8=右边 col15（1 = 已连接）。
      未连接边 → 1px 深描边（画满 0..15）+ 1px 高光/暗线（端点按 x0/x1、y0/y1）；
      连接边 → 字面画原样（无描边 / 无高光断线）；
      跨块延续的结构行（基座黄铜压边+踢脚带、壳钢带+铆钉、屋面檐口黄铜条+钢线）按 x0..x1 重画到边。
  · 新旧对照：旧 = 当前 src 的 v4_<...> 基础贴图；旧连纹 = gen_v4_machines_preview.CONN 函数；
              新 = 本脚本的字符画；新连纹 = 本脚本 face(mask)。
  · Create 参照：从根目录 [机械动力] create-1.21.1-6.0.10.jar 只读提取 andesite_casing.png / brass_casing.png。

跑法：python 工具/gen_v4_redraw_preview.py
"""
import base64
import hashlib
import io
import os
import shutil
import sys
import zipfile

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

import numpy as np
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_parts_v2 as PV2          # noqa: E402
import gen_v4_machines_preview as M    # noqa: E402
import machine_render as R             # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-贴图重画试验-20261226")
TEXDIR = os.path.join(OUT, "_tex")
VIEWDIR = os.path.join(OUT, "_views")
CREATEDIR = os.path.join(OUT, "_create")
SRC_TEX = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "block")
JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
BG = (24, 26, 30)

# ═══════════════════════════════════════════════════════════════════════════
# 色板：每件 7 色（e/d/m/l/h + b/r）；暗部降饱和偏冷/偏紫，亮部偏暖
# ═══════════════════════════════════════════════════════════════════════════
PAL_CREAM = {
    "e": "#3c3339",   # 深描边：冷紫棕黑（比 #4a3f33 更冷更暗）
    "d": "#625446",   # 暗部：暖棕（hue-shift 暗部）
    "m": "#c8b58c",   # 中调：暖奶油
    "l": "#e4d0a3",   # 亮部：提暖
    "h": "#eedbae",   # 高光（238,219,174）
    "b": "#b57f38",   # 黄铜
    "r": "#e0a94a",   # 黄铜亮 / 掉漆底漆
}
PAL_GRAPHITE = {
    "e": "#181b22",   # 深描边：冷蓝黑
    "d": "#2a2f38",   # 暗部：冷石墨
    "m": "#474f5c",   # 中调：石墨钢（提亮，对齐 Create 均值）
    "l": "#78808b",   # 亮部：钢灰
    "h": "#c0c1b9",   # 高光：偏暖钢亮
    "b": "#b9833a",   # 黄铜
    "r": "#d2924a",   # 暖高光 / 锈点
}
PAL_STEEL = {         # 辅色板：钢工作台面（基座 / 柜体顶面共用）
    "e": "#20242a",
    "d": "#3d434b",
    "m": "#6f7780",
    "l": "#a2a9b0",
    "h": "#ced2cc",
    "b": "#b57f38",
    "r": "#e0a94a",
}
PAL_DARK = {          # 辅色板：发黑钢底面（四件共用）
    "e": "#181a20",
    "d": "#2b3038",
    "m": "#474d58",
    "l": "#6f7783",
    "h": "#99a1ab",
    "b": "#a97534",
    "r": "#cf9646",
}
ROLE_NAMES = {
    "e": "深描边", "d": "暗部", "m": "中调", "l": "亮部", "h": "高光",
    "b": "黄铜", "r": "暖高光/锈/底漆",
}
PALETTES = {"PAL_CREAM": PAL_CREAM, "PAL_GRAPHITE": PAL_GRAPHITE,
            "PAL_STEEL": PAL_STEEL, "PAL_DARK": PAL_DARK}


# ═══════════════════════════════════════════════════════════════════════════
# 16×16 字符画（每行 16 字符，按 4+4+4+4 分组书写）
#   字符：e/d/m/l/h 色阶；b 黄铜；r 暖高光 / 锈 / 底漆
#   非延续事件只在 rows 2..13 × cols 2..13；rows/cols 0/1/14/15 只放面与结构线
# ═══════════════════════════════════════════════════════════════════════════

# ── v4_plinth 奶油基座 ─────────────────────────────────────────────────────
PLINTH_SIDE = [
    "mmmm" "mmmm" "mmmm" "mmmm",   # 0
    "mmmm" "llll" "mmmm" "mmmm",   # 1  大亮面起（cols 4..7）
    "mmll" "hhll" "llme" "dmmm",   # 2  亮面 + 高光 h；掉漆 e/d（x11/12）
    "mmll" "llll" "lldr" "demm",   # 3  掉漆露底漆 r
    "mmll" "lllm" "mmmd" "dmmm",   # 4  掉漆收口
    "mmll" "lmmm" "mmmm" "mmmm",   # 5
    "mmmm" "mmhl" "mmmm" "bmmm",   # 6  划痕起（h/l）+ 钉头 b（x12）
    "mmbm" "mmmm" "ldmm" "dmmm",   # 7  钉头 b（x2）+ 划痕收（l/d）+ 钉头影 d
    "mmdm" "mmmm" "mmmm" "mmmm",   # 8  钉头影
    "rrrb" "bbrr" "rrbb" "brrd",   # 9  黄铜压边（上亮 + 手绘点蚀 d）
    "bbrd" "bbbr" "dbbb" "bbdb",   # 10 黄铜压边（下暗）
    "dddd" "dddd" "dded" "dddd",   # 11 压边投影
    "ddde" "dddd" "dddd" "dddd",   # 12 踢脚带（更深）
    "dddd" "dddd" "ddde" "dddd",   # 13 踢脚带
    "dddd" "dddd" "dddd" "dddd",   # 14
    "dddd" "dddd" "dddd" "dddd",   # 15
]
PLINTH_UP = [
    "mmmm" "mmmm" "mmmm" "mmmm",   # 0
    "mmmm" "llll" "mmmm" "mmmm",   # 1  大亮面起
    "mmll" "hhll" "llmm" "bmmm",   # 2  高光 h + 螺钉 b（x12）
    "mmll" "lllm" "mmmm" "dmmm",   # 3  螺钉影
    "mmll" "lmmm" "mmmm" "mmmm",   # 4
    "mmmm" "mmmm" "mmmm" "mmmm",   # 5
    "mmmm" "mhmm" "mmhm" "mmmm",   # 6  接缝上沿高光（x5、x10 上方的断口）
    "dddd" "dmdd" "ddmd" "dddd",   # 7  细接缝（x5、x10 故意断 1px）
    "mmmm" "mmmm" "mmmm" "mmmm",   # 8
    "mmmm" "mmmm" "mmmm" "mmmm",   # 9
    "mmml" "hlmm" "mmmm" "mmmm",   # 10 磨痕（l/h 擦亮）
    "mmmm" "lmdm" "mmmm" "mmmm",   # 11 磨痕收（d 阴）
    "mmmm" "mmmm" "mmmm" "bmmm",   # 12 螺钉 b（x12）
    "mmmm" "mmmm" "mmmm" "dmmm",   # 13 螺钉影
    "mmmm" "mmmm" "mmmm" "mmmm",   # 14
    "mmmm" "mmmm" "mmmm" "mmmm",   # 15
]
PLINTH_DOWN = [
    "dddd" "dddd" "dddd" "dddd",   # 0
    "ddmm" "mmmm" "dddd" "dddd",   # 1  大暗面起（cols 2..9）
    "dmmm" "mmmm" "mddd" "dddd",   # 2
    "dddh" "lmmm" "mddm" "hldd",   # 3  螺栓 ×4
    "dddl" "emmm" "mddm" "ledd",   # 4
    "dmmm" "mmmm" "mddd" "dddd",   # 5
    "dddd" "dddd" "dddd" "dddd",   # 6
    "mmmm" "ddmm" "ddmm" "mmdd",   # 7  断续接缝亮线
    "dddd" "dddd" "dddd" "dddd",   # 8
    "dmmm" "mllm" "mddr" "dddd",   # 9  磨痕 + 一点锈 r
    "ddmm" "mmdm" "mddd" "dddd",   # 10
    "dddd" "dddd" "dddd" "dddd",   # 11
    "dddh" "lddd" "dddh" "lddd",   # 12
    "dddl" "eddd" "dddl" "eddd",   # 13
    "dddd" "dddd" "dddd" "dddd",   # 14
    "dddd" "dddd" "dddd" "dddd",   # 15
]

# ── v4_cabinet 奶油柜体 ────────────────────────────────────────────────────
CABINET_SIDE = [
    "mmmm" "lllm" "mmme" "hlmm",   # 0  门缝 col11 = e，门边高光 col12 = h
    "mmmm" "lllm" "mmme" "hlmm",   # 1
    "mmlb" "rrrb" "mmme" "hlmm",   # 2  小铭牌（x3..7）+ 门缝
    "mmlb" "dedb" "mmme" "hlmm",   # 3  铭牌刻字
    "mmll" "lllm" "mmme" "hlmm",   # 4  大亮面起（cols 2..6）
    "mmll" "hllm" "mmme" "hlmm",   # 5  高光 h
    "mmll" "llmm" "mmme" "hlmm",   # 6
    "mmmm" "mmmm" "rbme" "hlmm",   # 7  黄铜把手 r/b（x8/9）
    "mmmm" "mmmm" "bdme" "hlmm",   # 8  把手
    "mmmm" "mmmm" "bdmm" "hlmm",   # 9  把手 + 门缝断 1px（x11 = m）
    "mmme" "dmmm" "dmme" "hlmm",   # 10 角部掉漆 e/d
    "mmdr" "demm" "mmme" "hlmm",   # 11 掉漆露底漆 r
    "mmmm" "ddmm" "rbme" "hlmm",   # 12 掉漆收口 + 锁 r/b
    "mmmm" "mdmm" "beme" "hlmm",   # 13 污渍 + 锁孔 e
    "mmmm" "mmdm" "mmme" "hlmm",   # 14
    "mmmm" "mmmm" "mmme" "hlmm",   # 15
]
CABINET_UP = [
    "mmmm" "mmmm" "mehm" "mmmm",   # 0  顶盖缝 col9 = e，col10 = h
    "mmmm" "lllm" "mehm" "mmmm",   # 1  大亮面起
    "mmed" "lllm" "mehm" "mmmm",   # 2  角部掉漆 e/d
    "mmdr" "dllm" "mehm" "mmmm",   # 3  掉漆露底漆 r
    "mmld" "llmm" "mehm" "mmmm",   # 4  掉漆收口
    "mmll" "llmm" "mehm" "mmmm",   # 5
    "mmll" "mmmm" "mehm" "mmmm",   # 6
    "mmmm" "mmmm" "mehm" "mmmm",   # 7
    "mmmm" "mmmm" "mlmm" "mmmm",   # 8  缝断 1px（x9 = m，x10 高光减弱）
    "mmmm" "llmm" "mehm" "mmmm",   # 9  2×2 亮斑
    "mmmm" "lmmm" "mehm" "mmmm",   # 10
    "mmmm" "mmmm" "mehm" "bmmm",   # 11 铆钉 b（x12）
    "mmmm" "mmmm" "mehm" "dmmm",   # 12 铆钉影
    "mmmm" "mmmm" "mehm" "mmmm",   # 13
    "mmmm" "mmmm" "mehm" "mmmm",   # 14
    "mmmm" "mmmm" "mehm" "mmmm",   # 15
]
CABINET_DOWN = [
    "dddd" "dddd" "dddd" "dddd",   # 0
    "dddd" "mmmm" "dddd" "dddd",   # 1  大暗面起（cols 4..7）
    "dddd" "mmmm" "mddd" "dddd",   # 2
    "dddh" "lmmm" "mddm" "hldd",   # 3  螺栓
    "dddl" "emmm" "mddm" "ledd",   # 4
    "dmmm" "llll" "llll" "dddd",   # 5  散热槽上沿（亮唇）
    "dmmm" "eeee" "eeee" "dddd",   # 6  散热槽（深）
    "dmmm" "dddd" "dddd" "dddd",   # 7
    "dddd" "dddd" "dddd" "dddd",   # 8
    "dmmm" "mllm" "mddd" "dddd",   # 9  磨痕
    "ddmm" "mldm" "mddd" "dddd",   # 10 磨痕收
    "dddd" "dddd" "dddd" "dddd",   # 11
    "dddh" "lddd" "dddr" "bddd",   # 12 单边螺栓 + 锈斑 r/b
    "dddl" "eddd" "dddd" "dddd",   # 13
    "dddd" "dddd" "dddd" "dddd",   # 14
    "dddd" "dddd" "dddd" "dddd",   # 15
]

# ── v4_shell_graphite 石墨重型壳 ───────────────────────────────────────────
SHELL_SIDE = [
    "mmmm" "mmmm" "mmmm" "mmmm",   # 0
    "mmmm" "llll" "mmmm" "mmmm",   # 1  亮面起（cols 4..7）
    "mmll" "mmmm" "mmmd" "ddmm",   # 2  亮面收 + 右侧烟熏（x11..13 d）
    "mmdd" "dddm" "dddl" "ddlm",   # 3  断续板缝 A（x7、x11 断）
    "mmll" "mmmm" "lmdd" "ddmm",   # 4  竖向焊道 x8 = l
    "mmmm" "mmmm" "hmdd" "drmm",   # 5  焊道 h + 热变色 r（x13）
    "mmmm" "mmmm" "dmld" "ddmm",   # 6  焊道 d
    "lllh" "lllm" "lllh" "lllm",   # 7  钢带上沿（x3/x11 铆钉上方高光）
    "mmmh" "mmmm" "mmmh" "mmmm",   # 8  钢带面 + 铆钉 x3、x11（均匀 8px 节奏）
    "ddde" "dddd" "ddde" "dddd",   # 9  钢带下影 + 铆钉影
    "mmmm" "mmmm" "lmdd" "ddmm",   # 10 焊道 l + 烟熏
    "mmmm" "mmmm" "hmdd" "ddmm",   # 11 焊道 h + 烟熏
    "mmdd" "dddm" "dddd" "ddlm",   # 12 断续板缝 B（x7 断）
    "mmmm" "mmmm" "mmdd" "ddmm",   # 13 烟熏
    "mmmm" "mmmm" "mmmm" "mmmm",   # 14
    "mmmm" "mmmm" "mmmm" "mmmm",   # 15
]
SHELL_UP = [
    "mmmh" "ldmm" "mmmh" "ldmm",   # 0  8px 节奏肋（h/l 亮线 + d 暗线）
    "mmmh" "ldmm" "mmmh" "ldmm",   # 1
    "mmml" "ldmm" "mmmh" "ldmm",   # 2  肋高光断 1px
    "mmmh" "ldmm" "mmmh" "ldmm",   # 3
    "mmmh" "ldll" "mmmh" "ldmm",   # 4  2×2 亮斑
    "mmmh" "ldlm" "mmmh" "ldmm",   # 5
    "mmml" "ldmm" "mmmh" "ldmm",   # 6  肋高光断 1px
    "mmmh" "ldmm" "mmmh" "ldmm",   # 7
    "mmmh" "ldmm" "mmmh" "ldmm",   # 8
    "mmmh" "ldmb" "rmmh" "ldmm",   # 9  锈斑（x7 b / x8 r）
    "mmmh" "ldmr" "dmmh" "ldmm",   # 10 锈斑
    "mmmh" "ldmm" "mmlh" "ldmm",   # 11 肋高光断 1px
    "mmmh" "ldmm" "mmmh" "lrmm",   # 12 一点锈 r（x13）
    "mmmh" "ldmm" "mmmh" "ldmm",   # 13
    "mmmh" "ldmm" "mmmh" "ldmm",   # 14
    "mmmh" "ldmm" "mmmh" "ldmm",   # 15
]
SHELL_DOWN = [
    "dddd" "dddd" "dddd" "dddd",   # 0
    "dddd" "mmmm" "mmmm" "dddd",   # 1  大暗面起（cols 4..9）
    "ddmm" "mmmm" "mmdd" "dddd",   # 2
    "dddh" "lmmm" "mmdm" "hldd",   # 3  螺栓
    "dddl" "emmm" "mmdm" "ledd",   # 4
    "ddmm" "mmmm" "mmdd" "dddd",   # 5
    "dddd" "dddd" "dddd" "dddd",   # 6
    "dddd" "mmmm" "mmmm" "dddd",   # 7  中部亮面
    "dddd" "mrbm" "mmmm" "dddd",   # 8  锈（x5 r / x6 b）
    "dddd" "mdmm" "mmmm" "dddd",   # 9  锈影
    "dddd" "mmmm" "mmmm" "dddd",   # 10
    "dddd" "dddd" "dddd" "dddd",   # 11
    "dddh" "lddd" "dddh" "lddd",   # 12
    "dddl" "eddd" "dddl" "eddd",   # 13
    "dddd" "dddd" "dddd" "dddd",   # 14
    "dddd" "dddd" "dddd" "dddd",   # 15
]

# ── v4_roof_graphite 石墨屋面盖 ─────────────────────────────────────────────
ROOF_UP = [
    "hlmd" "hlmd" "hlmd" "hlmd",   # 0  压型肋 4px 周期（h 亮 / l 肩 / m 面 / d 暗）
    "hlmd" "hlmd" "hlmd" "hlmd",   # 1
    "hlmd" "llmd" "hlmd" "hlmd",   # 2  肋高光断 1px
    "hlmd" "hlmd" "hlmd" "hlmd",   # 3
    "hlmd" "hlmd" "hhld" "hlmd",   # 4  磨损（错 1px 亮斑）
    "hlmd" "hlmd" "hlld" "hlmd",   # 5  磨损
    "hlmd" "hlmd" "hlmd" "llmd",   # 6  肋高光断 1px
    "hlmd" "hlmd" "hlmd" "hlmd",   # 7
    "hlmd" "hlmd" "hlmd" "hlmd",   # 8
    "hlmd" "hlbr" "hlmd" "hlmd",   # 9  锈点 2×2
    "hlmd" "hlrd" "hlmd" "hlmd",   # 10 锈点
    "hlmd" "llmd" "hlmd" "hlmd",   # 11 肋高光断 1px
    "hlmd" "hlmd" "hlmd" "hrmd",   # 12 小锈点
    "hlmd" "hlmd" "llmd" "hlmd",   # 13 肋高光断 1px
    "hlmd" "hlmd" "hlmd" "hlmd",   # 14
    "hlmd" "hlmd" "hlmd" "hlmd",   # 15
]
ROOF_SIDE = [
    "mmmm" "mmmm" "mmmm" "mmmm",   # 0
    "mmmm" "llll" "mmmm" "mmmm",   # 1  大亮面起（cols 4..7）
    "mmll" "llll" "mmmm" "mmmm",   # 2  亮面
    "mmll" "lllm" "hlmm" "mmmm",   # 3  划痕起（x8 h / x9 l）
    "mmll" "lmmm" "mmld" "mmmm",   # 4  划痕收（x10 l / x11 d）
    "mmll" "llmm" "mmmm" "mmmm",   # 5
    "mmmm" "mmrb" "mmmm" "mmmm",   # 6  凹痕 / 锈起（x6 r / x7 b）
    "mmmm" "mmdm" "mmmm" "mmmm",   # 7  锈影
    "mmmm" "mmmm" "mmmm" "mmmm",   # 8
    "mmmm" "mmmm" "mmmm" "mmmm",   # 9
    "rrrb" "bbrr" "rrrb" "brrd",   # 10 薄檐口黄铜压条（沿用旧 rows 10）
    "dddd" "dddd" "dddd" "dddd",   # 11 压条投影
    "llhl" "llll" "llhl" "llll",   # 12 钢线（亮，沿用旧 rows 12）
    "mmml" "mmmm" "mmml" "mmmm",   # 13 钢线（中，沿用旧 rows 13）
    "dddd" "dddd" "dddd" "dddd",   # 14
    "dddd" "dddd" "dddd" "dddd",   # 15
]
ROOF_DOWN = [
    "dddd" "dddd" "dddd" "dddd",   # 0
    "dddd" "mmmm" "mmmm" "dddd",   # 1  大暗面起（cols 4..9）
    "ddmm" "mmmm" "mmdd" "dddd",   # 2
    "dddh" "lmmm" "mmdm" "hldd",   # 3  螺栓
    "dddl" "emmm" "mmdm" "ledd",   # 4
    "dmmm" "llll" "llll" "dddd",   # 5  散热槽上沿（亮唇）
    "dmmm" "eeee" "eeee" "dddd",   # 6  散热槽（深）
    "dmmm" "dddd" "dddd" "dddd",   # 7
    "dddd" "dddd" "dddd" "dddd",   # 8
    "dddd" "mmmm" "mmmm" "dddd",   # 9  中部亮面
    "dddd" "mmrb" "mmmm" "dddd",   # 10 锈（x6 r / x7 b）
    "dddd" "mmdm" "mmmm" "dddd",   # 11 锈影
    "dddh" "lddd" "dddh" "lddd",   # 12
    "dddl" "eddd" "dddl" "eddd",   # 13
    "dddd" "dddd" "dddd" "dddd",   # 14
    "dddd" "dddd" "dddd" "dddd",   # 15
]

# 每件：blockid / short / 中文 / 主色板 / 辅色板 / 三面函数定义 / 旧 CONN(pid,fin)
PIECES = [
    {
        "id": "v4_plinth", "short": "plinth", "zh": "奶油基座", "pid": "plinth", "fin": None,
        "main": "PAL_CREAM", "aux": ["PAL_STEEL", "PAL_DARK"],
        "side": (PLINTH_SIDE, "PAL_CREAM", (9, 10, 11, 12, 13, 14), ()),
        "up": (PLINTH_UP, "PAL_STEEL", (), ()),
        "down": (PLINTH_DOWN, "PAL_DARK", (), ()),
    },
    {
        "id": "v4_cabinet", "short": "cabinet", "zh": "奶油柜体", "pid": "cabinet", "fin": None,
        "main": "PAL_CREAM", "aux": ["PAL_STEEL", "PAL_DARK"],
        "side": (CABINET_SIDE, "PAL_CREAM", (), ()),
        "up": (CABINET_UP, "PAL_CREAM", (), ()),
        "down": (CABINET_DOWN, "PAL_DARK", (), ()),
    },
    {
        "id": "v4_shell_graphite", "short": "shell_graphite", "zh": "石墨重型壳", "pid": "shell", "fin": "graphite",
        "main": "PAL_GRAPHITE", "aux": ["PAL_STEEL", "PAL_DARK"],
        "side": (SHELL_SIDE, "PAL_GRAPHITE", (7, 8, 9), ()),
        "up": (SHELL_UP, "PAL_GRAPHITE", (), ()),
        "down": (SHELL_DOWN, "PAL_DARK", (), ()),
    },
    {
        "id": "v4_roof_graphite", "short": "roof_graphite", "zh": "石墨屋面盖", "pid": "roof", "fin": "graphite",
        "main": "PAL_GRAPHITE", "aux": ["PAL_STEEL", "PAL_DARK"],
        "side": (ROOF_SIDE, "PAL_GRAPHITE", (10, 12, 13), ()),
        "up": (ROOF_UP, "PAL_GRAPHITE", (), ()),
        "down": (ROOF_DOWN, "PAL_DARK", (), ()),
    },
]


# ═══════════════════════════════════════════════════════════════════════════
# 颜色 / 网格工具
# ═══════════════════════════════════════════════════════════════════════════
def hex_rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def rgb_hex(rgb):
    return "#%02x%02x%02x" % (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def grid_to_im(g, clamp=None):
    im = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            r, gg, b = hex_rgb(g[y][x])
            if clamp is not None:
                r, gg, b = min(r, clamp), min(gg, clamp), min(b, clamp)
            im.putpixel((x, y), (r, gg, b))
    return im


def clamp_grid(g, lim=MAXLUM):
    out = []
    for row in g:
        nr = []
        for c in row:
            r, gg, b = hex_rgb(c)
            nr.append(rgb_hex((min(r, lim), min(gg, lim), min(b, lim))))
        out.append(nr)
    return out


def check_palette(name, pal):
    assert set(pal) == {"e", "d", "m", "l", "h", "b", "r"}, name
    for k, v in pal.items():
        assert len(v) == 7 and v[0] == "#", (name, k, v)
        mx = max(hex_rgb(v))
        assert mx <= MAXLUM, "%s[%s] %s 亮部 %d > %d" % (name, k, v, mx, MAXLUM)


def validate_art(name, art, pal, cont_rows=(), cont_cols=()):
    assert len(art) == 16, (name, len(art))
    for y, row in enumerate(art):
        assert len(row) == 16, (name, y, len(row), repr(row))
        for x, ch in enumerate(row):
            assert ch in pal, (name, y, x, ch)
            if ch in ("b", "r"):   # 手绘事件（点缀色）不得落在边/角两行两列（结构延续行除外）
                if y in (0, 1, 14, 15):
                    raise AssertionError("%s 事件色 %r 落在边行 y=%d (x=%d)" % (name, ch, y, x))
                if x in (0, 1, 14, 15) and y not in cont_rows and x not in cont_cols:
                    raise AssertionError("%s 事件色 %r 落在边列 x=%d (y=%d)" % (name, ch, x, y))


# ═══════════════════════════════════════════════════════════════════════════
# mask 契约（自实现一份，不改旧文件）
#   bit1=上 row0  bit2=下 row15  bit4=左 col0  bit8=右 col15（1 = 已连接）
# ═══════════════════════════════════════════════════════════════════════════
def border_mask(g, pal, mask):
    """未连接边：1px 深描边画满 0..15；再画 1px 高光/暗线（端点 1..14）。"""
    if not (mask & 1):          # 上
        for x in range(16):
            g[0][x] = pal["e"]
        for x in range(1, 15):
            g[1][x] = pal["h"]
    if not (mask & 2):          # 下
        for x in range(16):
            g[15][x] = pal["e"]
        for x in range(1, 15):
            g[14][x] = pal["d"]
    if not (mask & 4):          # 左
        for y in range(16):
            g[y][0] = pal["e"]
        for y in range(1, 15):
            g[y][1] = pal["l"]
    if not (mask & 8):          # 右
        for y in range(16):
            g[y][15] = pal["e"]
        for y in range(1, 15):
            g[y][14] = pal["d"]


def make_face(art, pal, cont_rows=(), cont_cols=()):
    """返回 face(mask) -> 16×16 色值网格。mask 0..15。"""
    def face(mask):
        g = [[pal[ch] for ch in row] for row in art]
        border_mask(g, pal, mask)
        x0 = 0 if (mask & 4) else 1
        x1 = 15 if (mask & 8) else 14
        y0 = 0 if (mask & 1) else 1
        y1 = 15 if (mask & 2) else 14
        # 跨块延续的结构行 / 列：描边之后按 x0..x1 / y0..y1 重画（保留字面画的手绘变化）
        for r in cont_rows:
            for x in range(x0, x1 + 1):
                g[r][x] = pal[art[r][x]]
        for c in cont_cols:
            for y in range(y0, y1 + 1):
                g[y][c] = pal[art[y][c]]
        return g
    return face


def validate_mask_contract(name, art, pal, face, cont_rows=(), cont_cols=()):
    """逐 mask 校验：未连接边描边/高光、连接边字面画原样、结构行按 x0/x1 到边。"""
    for mask in range(16):
        g = face(mask)
        # 未连接边：描边画满 0..15（高光/暗线端点按绘制顺序取：右列 d 最后画，覆盖右上角）
        if not (mask & 1):
            assert all(g[0][x] == pal["e"] for x in range(16)), (name, mask, "top outline")
            assert all(g[1][x] == pal["h"] for x in range(2, 14)), (name, mask, "top hi")
        if not (mask & 2):
            assert all(g[15][x] == pal["e"] for x in range(16)), (name, mask, "bottom outline")
            if 14 not in cont_rows:
                assert all(g[14][x] == pal["d"] for x in range(2, 14)), (name, mask, "bottom sh")
        if not (mask & 4):
            assert all(g[y][0] == pal["e"] for y in range(16)), (name, mask, "left outline")
            assert all(g[y][1] == pal["l"] for y in range(2, 14) if y not in cont_rows), (name, mask, "left hi")
        if not (mask & 8):
            assert all(g[y][15] == pal["e"] for y in range(16)), (name, mask, "right outline")
            assert all(g[y][14] == pal["d"] for y in range(1, 15) if y not in cont_rows), (name, mask, "right sh")
        # 连接边：字面画原样（无描边、无高光断线）；角点可能被相邻未连接边描边覆盖，故取 2..13
        if mask & 1:
            assert all(g[0][x] == pal[art[0][x]] for x in range(2, 14)), (name, mask, "top connected")
        if mask & 2:
            assert all(g[15][x] == pal[art[15][x]] for x in range(2, 14)), (name, mask, "bottom connected")
        if mask & 4:
            assert all(g[y][0] == pal[art[y][0]] for y in range(2, 14)), (name, mask, "left connected")
        if mask & 8:
            assert all(g[y][15] == pal[art[y][15]] for y in range(2, 14)), (name, mask, "right connected")
        # 结构延续行：按 x0/x1 到边
        x0 = 0 if (mask & 4) else 1
        x1 = 15 if (mask & 8) else 14
        for r in cont_rows:
            assert all(g[r][x] == pal[art[r][x]] for x in range(x0, x1 + 1)), (name, mask, "cont row", r)
        for c in cont_cols:
            y0 = 0 if (mask & 1) else 1
            y1 = 15 if (mask & 2) else 14
            assert all(g[y][c] == pal[art[y][c]] for y in range(y0, y1 + 1)), (name, mask, "cont col", c)
        # 色数 5–8、亮部 ≤238
        cols = {c for row in g for c in row}
        assert 5 <= len(cols) <= 8, (name, mask, "色数 %d" % len(cols), sorted(cols))
        for c in cols:
            assert max(hex_rgb(c)) <= MAXLUM, (name, mask, c)


# ═══════════════════════════════════════════════════════════════════════════
# 旧贴图 / 旧连纹
# ═══════════════════════════════════════════════════════════════════════════
def old_conn_grid(pid, fin, face, mask):
    """旧连纹（复用 gen_v4_machines_preview 的 CONN / finished_face；通道 clamp ≤238）。"""
    fn = M.CONN.get((pid, face))
    if fn is not None:
        g = fn(mask, fin)
    else:
        g = M.finished_face(pid, fin, face)
    return clamp_grid(g, MAXLUM)


def old_base_img(piece, face):
    """旧基础贴图 = 当前 src 的 <blockid>_<face>.png（mask 0 / 孤立）。"""
    p = os.path.join(SRC_TEX, "%s_%s.png" % (piece["id"], face))
    if os.path.exists(p):
        return Image.open(p).convert("RGB")
    # 回退：旧 conn 函数 mask 0
    return grid_to_im(old_conn_grid(piece["pid"], piece["fin"], face, 0))


def new_face_grid(piece, face, mask):
    """新贴图：north/south/east/west → side 函数。"""
    key = face if face in ("up", "down") else "side"
    return piece["_fn"][key](mask)


# ═══════════════════════════════════════════════════════════════════════════
# Create 机壳参照
# ═══════════════════════════════════════════════════════════════════════════
CREATE_FILES = {
    "andesite": "assets/create/textures/block/andesite_casing.png",
    "brass": "assets/create/textures/block/brass_casing.png",
}
CREATE_CONN_FILES = {
    "andesite_connected": "assets/create/textures/block/andesite_casing_connected.png",
    "brass_connected": "assets/create/textures/block/brass_casing_connected.png",
}


def extract_create():
    """只读提取：16×16 基础机壳（用于统计/对照）+ 128×128 连纹图集（Create 原版 8×8 tile atlas，仅展示）。"""
    imgs, conn = {}, {}
    with zipfile.ZipFile(JAR) as z:
        for key, name in CREATE_FILES.items():
            im = Image.open(io.BytesIO(z.read(name))).convert("RGB")
            assert im.size == (16, 16), (name, im.size)
            im.save(os.path.join(CREATEDIR, key + "_casing.png"), format="PNG")
            imgs[key] = im
        for key, name in CREATE_CONN_FILES.items():
            im = Image.open(io.BytesIO(z.read(name))).convert("RGBA")
            assert im.size == (128, 128), (name, im.size)
            im.save(os.path.join(CREATEDIR, key + ".png"), format="PNG")
            conn[key] = im.convert("RGB")
    return imgs, conn


# ═══════════════════════════════════════════════════════════════════════════
# 统计
# ═══════════════════════════════════════════════════════════════════════════
def img_stats(im):
    a = np.asarray(im.convert("RGB"), dtype=np.float64)
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    cols = len({tuple(int(v) for v in px) for px in a.reshape(-1, 3)})
    lr = float((a == a[:, ::-1, :]).all(axis=2).mean())
    tb = float((a == a[::-1, :, :]).all(axis=2).mean())
    return {
        "colors": cols, "mean": float(lum.mean()), "std": float(lum.std()),
        "min": float(lum.min()), "max": float(lum.max()), "range": float(lum.max() - lum.min()),
        "lr": lr, "tb": tb,
    }


def dim_sim(im):
    """游戏光照模拟：亮度 ×0.4 + 轻微冷色偏移（模拟背光/阴影）。"""
    a = np.asarray(im.convert("RGB"), dtype=np.float64)
    a = a * 0.4 + np.array([2.0, 4.0, 8.0])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


# ═══════════════════════════════════════════════════════════════════════════
# 连纹场景渲染
# ═══════════════════════════════════════════════════════════════════════════
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def face_mask_at(x, y, z, face, occ):
    mask = 0
    for bit, (dx, dy, dz) in zip((1, 2, 4, 8), M.FACE_DIRS[face]):
        if (x + dx, y + dy, z + dz) in occ:
            mask |= bit
    return mask


def render_conn_scene(sx, sy, sz, grid_fn, az=45.0, el=26.0, W=560):
    """整块场景连纹渲染：每格每面按 6 邻同件置 mask；邻格挡住的面剔除。"""
    occ = {(x, y, z) for y in range(sy) for z in range(sz) for x in range(sx)}
    texs, tris, cache = [], [], {}
    for (x, y, z) in sorted(occ, key=lambda c: (c[1], c[2], c[0])):
        for face in FACES:
            n = NORMAL[face]
            if (x + n[0], y + n[1], z + n[2]) in occ:
                continue
            mask = face_mask_at(x, y, z, face, occ)
            key = (face, mask)
            if key not in cache:
                g = grid_fn(face, mask)
                cache[key] = len(texs)
                texs.append(R.to_tex(grid_to_im(g)))
            idx = cache[key]
            f = (x * 16.0, y * 16.0, z * 16.0)
            t = (x * 16.0 + 16.0, y * 16.0 + 16.0, z * 16.0 + 16.0)
            corners = R._corners(f, t, face)
            uvc = R._uv_corners((0.0, 0.0, 16.0, 16.0), 0)
            sh = R.SHADE[face]
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [corners[a], corners[b], corners[c]],
                             "uv": [uvc[a], uvc[b], uvc[c]], "shade": sh, "tex": idx})
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0)
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(22, 24, 28),
                    center=center, fit=fit, margin=0.88)


def strip_img(left_grid, right_grid, scale=8):
    """2×1 共边条文：左 tile 右边连（mask 8），右 tile 左边连（mask 4）；中间无描边。"""
    im = Image.new("RGB", (32, 16))
    for (ox, g) in ((0, left_grid), (16, right_grid)):
        for y in range(16):
            for x in range(16):
                im.putpixel((ox + x, y), hex_rgb(g[y][x]))
    return im.resize((32 * scale, 16 * scale), Image.NEAREST)


def img_b64(im, fmt="PNG", **kw):
    buf = io.BytesIO()
    im.save(buf, format=fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


# ═══════════════════════════════════════════════════════════════════════════
# HTML 片段
# ═══════════════════════════════════════════════════════════════════════════
def swatches(pal, pal_name):
    out = ["<div class='pal'><div class='palname'>%s</div><div class='sw'>" % pal_name]
    for k in ("e", "d", "m", "l", "h", "b", "r"):
        v = pal[k]
        lum = 0.2126 * int(v[1:3], 16) + 0.7152 * int(v[3:5], 16) + 0.0722 * int(v[5:7], 16)
        out.append("<div class='c'><div class='chip' style='background:%s'></div>"
                   "<div class='rl'><b>%s</b> %s</div><div class='hx'>%s · L%d</div></div>"
                   % (v, k, ROLE_NAMES[k], v, round(lum)))
    out.append("</div></div>")
    return "".join(out)


def stat_cells(s):
    return ("%d / <b>%.0f</b> / %.1f / %.0f–%.0f / %d–%d / LR %.0f%% · TB %.0f%%"
            % (s["colors"], s["mean"], s["std"], s["min"], s["max"], s["min"], s["max"],
               s["lr"] * 100, s["tb"] * 100))


def main():
    # 0) 清空并重建预览目录（幂等；只写 OUT）
    os.makedirs(OUT, exist_ok=True)
    for d in (TEXDIR, VIEWDIR, CREATEDIR):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # 1) 色板 / 字符画 / 函数校验
    for pn, pal in PALETTES.items():
        check_palette(pn, pal)
    for piece in PIECES:
        piece["_fn"] = {}
        for key in ("side", "up", "down"):
            art, pal_name, cont_rows, cont_cols = piece[key]
            pal = PALETTES[pal_name]
            validate_art("%s/%s" % (piece["id"], key), art, pal, cont_rows, cont_cols)
            piece["_fn"][key] = make_face(art, pal, cont_rows, cont_cols)
            validate_mask_contract("%s/%s" % (piece["id"], key), art, pal, piece["_fn"][key],
                                   cont_rows, cont_cols)
    print("art/palette/mask-contract OK: 4 pieces x 3 faces x 16 masks")

    # 2) 新贴图 mask 0..15 → _tex/new_<short>_<side|up|down>_mNN.png（192 张）
    new_mask_imgs = {}
    mask_files = []
    for piece in PIECES:
        for key in ("side", "up", "down"):
            for mask in range(16):
                g = piece["_fn"][key](mask)
                im = grid_to_im(g)
                assert im.size == (16, 16)
                fn = "new_%s_%s_m%02d.png" % (piece["short"], key, mask)
                im.save(os.path.join(TEXDIR, fn), format="PNG")
                mask_files.append(fn)
                new_mask_imgs[(piece["id"], key, mask)] = im
            # 16 个 mask 必须互不相同（连通状态各有各自描边/延续）
            hs = set()
            for mask in range(16):
                hs.add(new_mask_imgs[(piece["id"], key, mask)].tobytes())
            assert len(hs) == 16, (piece["id"], key, "mask 变体有重复")
    assert len(mask_files) == 192
    print("saved mask textures:", len(mask_files))

    # 3) Create 参照
    create_imgs, create_conn = extract_create()
    create_stats = {k: img_stats(v) for k, v in create_imgs.items()}
    for k, s in create_stats.items():
        print("Create %-8s %s" % (k, stat_cells(s)))

    # 4) 新旧基础面对照图 / 光照模拟 / 统计
    views = {}       # key -> PIL Image saved in _views
    stats = {}       # (piece id, face) -> {"old":..., "new":...}
    comp_b64 = {}    # (piece id, face) -> dict of data-uris
    for piece in PIECES:
        for face in FACES:
            key = face if face in ("up", "down") else "side"
            old_im = old_base_img(piece, face)
            new_im = grid_to_im(piece["_fn"][key](0))
            stats[(piece["id"], face)] = {"old": img_stats(old_im), "new": img_stats(new_im)}
            comp_b64[(piece["id"], face)] = {
                "old": img_b64(upscale(old_im, 8)),
                "new": img_b64(upscale(new_im, 8)),
                "old_sim": img_b64(upscale(dim_sim(old_im), 8)),
                "new_sim": img_b64(upscale(dim_sim(new_im), 8)),
            }
            # 新面亮度目标：每面 5–8 色、lumStd ≤67、亮度范围 ≥65、亮部 ≤238
            ns = stats[(piece["id"], face)]["new"]
            assert 5 <= ns["colors"] <= 8, (piece["id"], face, ns["colors"])
            assert ns["std"] <= 67.0, (piece["id"], face, "lumStd", ns["std"])
            assert ns["range"] >= 65.0, (piece["id"], face, "range", ns["range"])
            assert ns["max"] <= MAXLUM, (piece["id"], face, "max", ns["max"])
    # Create 参照 8×
    create_b64 = {k: img_b64(upscale(v, 8)) for k, v in create_imgs.items()}
    create_conn_b64 = {k: img_b64(v) for k, v in create_conn.items()}

    # 5) 连纹演示（旧连纹 vs 新连纹）+ 条纹
    SCENES = [
        ("v4_plinth", "基座 3×1×3 平板", 3, 1, 3),
        ("v4_cabinet", "柜体 2×2×2", 2, 2, 2),
        ("v4_shell_graphite", "重型壳 3×2×3", 3, 2, 3),
        ("v4_roof_graphite", "屋面 4×1×4", 4, 1, 4),
    ]
    piece_by_id = {p["id"]: p for p in PIECES}
    conn_result = {}
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        old_fn = lambda face, mask, p=piece: old_conn_grid(p["pid"], p["fin"], face, mask)
        new_fn = lambda face, mask, p=piece: new_face_grid(p, face, mask)
        im_old = render_conn_scene(sx, sy, sz, old_fn, az=45.0, el=26.0, W=560)
        im_new = render_conn_scene(sx, sy, sz, new_fn, az=45.0, el=26.0, W=560)
        im_old.save(os.path.join(VIEWDIR, "conn_%s_old.png" % piece["short"]))
        im_new.save(os.path.join(VIEWDIR, "conn_%s_new.png" % piece["short"]))
        a = np.asarray(im_old.convert("RGB"), dtype=np.int16)
        b = np.asarray(im_new.convert("RGB"), dtype=np.int16)
        diff = int((np.abs(a - b).max(axis=2) > 8).sum())
        assert diff > 500, (pid_block, "旧连纹 vs 新连纹图像差异太小", diff)
        # 2×1 条文：左 tile 右连 (mask 8)，右 tile 左连 (mask 4)
        st_old = strip_img(old_conn_grid(piece["pid"], piece["fin"], "north", 8),
                           old_conn_grid(piece["pid"], piece["fin"], "north", 4))
        st_new = strip_img(new_face_grid(piece, "north", 8), new_face_grid(piece, "north", 4))
        st_old.save(os.path.join(VIEWDIR, "strip_%s_old.png" % piece["short"]))
        st_new.save(os.path.join(VIEWDIR, "strip_%s_new.png" % piece["short"]))
        # 条文中间共边不能有描边（新）：两张 16px 宽贴图在 x=15/16 处像素不得是 pal["e"] 整列
        pal = PALETTES[piece["main"]]
        gL = new_face_grid(piece, "north", 8)
        gR = new_face_grid(piece, "north", 4)
        edge_l = [gL[y][15] for y in range(1, 15)]
        edge_r = [gR[y][0] for y in range(1, 15)]
        assert not all(c == pal["e"] for c in edge_l), (pid_block, "共边左列仍是描边")
        assert not all(c == pal["e"] for c in edge_r), (pid_block, "共边右列仍是描边")
        conn_result[pid_block] = {"label": label, "diff": diff,
                                  "old": img_b64(im_old), "new": img_b64(im_new),
                                  "strip_old": img_b64(st_old), "strip_new": img_b64(st_new)}
        print("conn %-18s diff=%d px" % (piece["short"], diff))

    # 6) 汇总统计（每件平均）
    piece_summary = {}
    for piece in PIECES:
        fs = [stats[(piece["id"], f)] for f in FACES]
        old_avg = {k: sum(x["old"][k] for x in fs) / len(fs) for k in ("colors", "mean", "std", "lr", "tb")}
        new_avg = {k: sum(x["new"][k] for x in fs) / len(fs) for k in ("colors", "mean", "std", "lr", "tb")}
        piece_summary[piece["id"]] = (old_avg, new_avg)
        print("%-18s old: colors %.1f mean %.0f std %.1f symLR %.0f%% | new: colors %.1f mean %.0f std %.1f symLR %.0f%%"
              % (piece["id"], old_avg["colors"], old_avg["mean"], old_avg["std"], old_avg["lr"] * 100,
                 new_avg["colors"], new_avg["mean"], new_avg["std"], new_avg["lr"] * 100))

    # 7) HTML
    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0;font-size:17px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1540px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:16px 0;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:12px;padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.body{padding:10px 16px 14px}
.dimtxt{color:var(--dim);font-size:12px}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.pal{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:6px 0}
.palname{font-family:Consolas,monospace;font-size:12px;color:var(--dim);margin-bottom:5px}
.sw{display:grid;grid-template-columns:repeat(7,1fr);gap:6px}
.sw .c{text-align:center}
.sw .chip{height:30px;border-radius:5px;border:1px solid #0006}
.sw .rl{font-size:11px;color:var(--tx);margin-top:3px;line-height:1.3}
.sw .hx{font-size:10px;color:var(--dim);font-family:Consolas,monospace}
.facegrid{display:grid;grid-template-columns:76px repeat(4,1fr) 250px;gap:8px;align-items:center;padding:4px 0}
.facegrid .fh{font-family:Consolas,monospace;font-size:12px;color:var(--dim)}
.facegrid img{width:100%;max-width:128px;image-rendering:pixelated;display:block;border-radius:4px;background:#16181d;border:1px solid var(--line)}
.facegrid .cl{font-size:11px;color:var(--dim);text-align:center;margin-bottom:2px}
.facegrid .s{font-size:11px;color:var(--dim);line-height:1.45}
.facegrid .s b{color:var(--tx)}
.createrefs{display:flex;gap:14px;flex-wrap:wrap;align-items:flex-start;background:#14171c;border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:8px 0}
.createrefs img{width:128px;height:128px;image-rendering:pixelated;display:block;border-radius:4px;background:#16181d;border:1px solid var(--line)}
.createrefs .cl{font-size:11px;color:var(--dim);text-align:center;margin-bottom:3px}
.createrefs .s{font-size:11px;color:var(--dim);max-width:280px}
.maskgrid{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;margin-top:6px}
.maskgrid .m{background:#14171c;border:1px solid var(--line);border-radius:6px;padding:4px;text-align:center}
.maskgrid img{width:100%;max-width:72px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:3px}
.maskgrid .lab{font-family:Consolas,monospace;font-size:10px;color:var(--dim);margin-top:2px}
.connpair{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px 14px}
.connpair .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.connpair img{width:100%;display:block;border-radius:6px;background:#16181d}
.connpair .lab{font-size:12px;color:var(--dim);margin-bottom:5px}
.strips{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:0 14px 12px}
.strips .c{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px}
.strips img{width:100%;max-width:420px;image-rendering:pixelated;display:block;border-radius:4px;background:#16181d}
.strips .lab{font-size:12px;color:var(--dim);margin-bottom:5px}
table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top;font-size:12px}
th{background:var(--panel2);color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
td.num{font-family:Consolas,monospace;white-space:nowrap}
.good{color:#7fbf6e}.bad{color:#d98b63}
.legend{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}
.legend .l{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px 12px}
.maskdiag{font-family:Consolas,monospace;font-size:12px;background:#14171c;border:1px solid var(--line);border-radius:8px;padding:10px 12px;line-height:1.7}
@media(max-width:1100px){.facegrid{grid-template-columns:64px repeat(4,1fr)}.facegrid .s{grid-column:1 / -1}.connpair,.strips{grid-template-columns:1fr}}
"""
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 贴图重画试验板</title><style>%s</style></head><body>" % css)
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 贴图重画试验板</h1>"
               "<div class='sub'>2026-12-26 · B · 1970s 搪瓷 · 4 件代表方块按「去 AI 味」手绘规则重画（字符画逐像素 · 7 色 hue-shift 色板 · "
               "连纹 mask 契约）· 新旧对照 / 光照模拟 / Create 参照 / 连纹合并演示 · 只读预览（未动 src / 未构建）</div></div></header>")
    out.append("<div class='wrap'>")

    # ── 一、口径 ──────────────────────────────────────────────────────────
    out.append("<h2>一、口径：新画风硬规则（去 AI 味）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>1 · 字符画逐像素</b>：每张面 = 16×16 字面量字符画（4+4+4+4 分组），不再用 rect/hline 参数循环铺面；"
               "字符 = 色阶角色 <code>e/d/m/l/h</code> + 点缀色 <code>b</code>（黄铜）/ <code>r</code>（暖高光·锈·底漆）。</div>"
               "<div class='pr'><b>2 · 7 色 hue-shift 色板</b>：每件 5–7 色（暗部降饱和偏冷/偏紫，亮部偏暖提饱和）；"
               "每面实际 5–8 色；全部通道 ≤238。旧版：奶油件 5–10 色但通配内框 / 四角螺栓 / 中心对称，石墨件 lumStd 33–41 偏灰平。</div>"
               "<div class='pr'><b>3 · 禁模板盖章</b>：删掉旧版每面通配的「1px 内框 + 四角黄铜螺栓」；"
               "每件只留一个主结构 + 1–2 个手绘事件（掉漆 / 划痕 / 锈点 / 门缝 / 把手 / 焊道 / 压痕）。</div>"
               "<div class='pr'><b>4 · 两档节奏 + 破坏完美</b>：大色块留白 + 1px 簇状颗粒 / 2×2 小结节；"
               "长直线每 4–7px 故意断 1px 或错 1px（门缝、板缝、接缝、肋条高光）；每面至少一处不对称。</div>"
               "<div class='pr'><b>5 · 连纹 mask 契约</b>：<code>face(mask)</code>，bit1=上 row0、bit2=下 row15、bit4=左 col0、bit8=右 col15"
               "（1=邻格同件）。未连接边 = 1px 深描边（画满 0..15）+ 1px 高光/暗线（<code>x0=0 if mask&amp;4 else 1</code>、"
               "<code>x1=15 if mask&amp;8 else 14</code>、<code>y0=0 if mask&amp;1 else 1</code>、<code>y1=15 if mask&amp;2 else 14</code>，先描边后高光）；"
               "连接边 = 字面画原样；跨块结构行（基座黄铜压边+踢脚、壳钢带+铆钉、屋面檐口黄铜条+钢线）按 <code>x0..x1</code> 重画到边。"
               "<code>mask==0</code> = 孤立基础贴图（单一来源）；<code>mask 0..15</code> 共 16 张变体 → "
               "<code>_tex/new_&lt;short&gt;_&lt;side|up|down&gt;_mNN.png</code>（4×3×16=192 张）。</div>"
               "<div class='pr'><b>6 · 饰面角色化</b>：以后铺到全部 39 件时，字符画只写角色 <code>e/d/m/l/h/b/r</code>，"
               "换饰面（cream / olive / steel / graphite / brick）只换「角色→色值」色板，不用重画；"
               "钢面 / 暗钢底等辅料共用 <code>PAL_STEEL</code> / <code>PAL_DARK</code>。</div>"
               "</div>")
    out.append("<div class='maskdiag'>"
               "<b>mask 位图（每面 2D）</b>：　bit1 = 上（row0）　bit2 = 下（row15）　bit4 = 左（col0）　bit8 = 右（col15）<br>"
               "未连接边：外圈 0/15 = <code>e</code>（深描边画满）；内圈 row1=<code>h</code>、row14=<code>d</code>、col1=<code>l</code>、col14=<code>d</code>（端点 1..14）。<br>"
               "横跨结构行（按 x0..x1 重画）：基座 rows 9–14（黄铜压边 + 踢脚带）· 重壳 rows 7–9（钢带 + 铆钉 x=3,11 均匀 8px）· 屋面檐口 rows 10 / 12 / 13（黄铜压条 + 钢线，沿用旧行位）。<br>"
               "事件（<code>b</code>/<code>r</code> 点缀色）只放 rows 2..13 × cols 2..13（生成器断言）；rows/cols 0/1/14/15 只放表面与结构线，"
               "所以合并时边沿高光不断、结构线跨块连续、共边无描边。</div>")

    # 色板展示
    out.append("<h3 style='margin-top:16px'>色板（每件 7 色 + 共用辅色板）</h3>")
    out.append("<div class='legend'>")
    for pn in ("PAL_CREAM", "PAL_GRAPHITE"):
        out.append(swatches(PALETTES[pn], pn))
    out.append("</div>")
    out.append("<div class='legend' style='margin-top:8px'>")
    for pn in ("PAL_STEEL", "PAL_DARK"):
        out.append(swatches(PALETTES[pn], pn + "（辅色板：顶面钢 / 底面暗钢）"))
    out.append("</div>")

    # ── 二、逐件新旧对照 ──────────────────────────────────────────────────
    out.append("<h2>二、逐件新旧对照（4 件 × 六面 · 8× 最近邻）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>旧</b> = 当前 src 的 <code>v4_&lt;...&gt;_&lt;face&gt;.png</code>（mask 0 / 孤立，<code>textures/block/</code>）。</div>"
               "<div class='pr'><b>新</b> = 本脚本字符画 mask 0（孤立基础面，单一来源 <code>_tex/new_*_m00.png</code>）。</div>"
               "<div class='pr'><b>光照模拟</b>：亮度 ×0.4 + 冷色偏移（+2,+4,+8）——模拟背光/阴影下是否还糊成一片。</div>"
               "<div class='pr'><b>Create 参照</b>：从 <code>[机械动力] create-1.21.1-6.0.10.jar</code> 只读提取的 "
               "<code>andesite_casing.png</code> / <code>brass_casing.png</code>（16×16 基础面，同一 8× 放大；统计用这两张）；"
               "另附 <code>*_casing_connected.png</code>（Create 原版 128×128 连纹图集，仅展示连纹做法）。</div>"
               "</div>")
    face_title = {"north": "north（正面）", "south": "south（背面）", "east": "east（侧面）", "west": "west（侧面）",
                  "up": "up（顶面）", "down": "down（底面）"}
    for piece in PIECES:
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s · 主色板 %s</span></div>" % (piece["zh"], piece["id"], piece["short"], piece["main"]))
        out.append("<div class='body'>%s" % swatches(PALETTES[piece["main"]], piece["main"]))
        out.append("<div class='createrefs'>")
        for ck, clab in (("andesite", "Create · andesite_casing"), ("brass", "Create · brass_casing")):
            s = create_stats[ck]
            out.append("<div><div class='cl'>%s</div><img src='data:image/png;base64,%s'>"
                       "<div class='s'>色数 %d · L均值 %.0f · lumStd %.1f · 范围 %.0f–%.0f · LR %.0f%%</div></div>"
                       % (clab, create_b64[ck], s["colors"], s["mean"], s["std"], s["min"], s["max"], s["lr"] * 100))
        for ck, clab in (("andesite_connected", "Create · andesite_casing_connected（128×128 图集）"),
                         ("brass_connected", "Create · brass_casing_connected（128×128 图集）")):
            out.append("<div><div class='cl'>%s</div><img src='data:image/png;base64,%s'></div>"
                       % (clab, create_conn_b64[ck]))
        out.append("<div class='s'><b>注</b>：Create 参照贴图色数更多（15–19 色，含过渡色），而本轮硬规则限定每面 5–8 色；"
                   "所以统计上不追求色数相等，主要对照 lumStd / 范围 / 对称率与暗光下的可读性。</div></div>")
        out.append("</div>")
        # 表头
        out.append("<div class='body' style='padding-top:0'>"
                   "<div class='facegrid'><div></div>"
                   "<div class='cl'>旧（src · 8×）</div><div class='cl'>新（mask 0 · 8×）</div>"
                   "<div class='cl'>旧 · 暗光模拟</div><div class='cl'>新 · 暗光模拟</div>"
                   "<div class='cl'>统计（旧 → 新）</div></div>")
        for face in FACES:
            b = comp_b64[(piece["id"], face)]
            so = stats[(piece["id"], face)]["old"]
            sn = stats[(piece["id"], face)]["new"]
            out.append("<div class='facegrid'>"
                       "<div class='fh'>%s</div>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<img src='data:image/png;base64,%s'>"
                       "<div class='s'>旧：色 %d · L %.0f · σ %.1f · 范围 %.0f–%.0f · 对称 LR %.0f%% / TB %.0f%%<br>"
                       "新：色 %d · L %.0f · σ %.1f · 范围 %.0f–%.0f · 对称 LR %.0f%% / TB %.0f%%</div>"
                       "</div>"
                       % (face_title[face], b["old"], b["new"], b["old_sim"], b["new_sim"],
                          so["colors"], so["mean"], so["std"], so["min"], so["max"], so["lr"] * 100, so["tb"] * 100,
                          sn["colors"], sn["mean"], sn["std"], sn["min"], sn["max"], sn["lr"] * 100, sn["tb"] * 100))
        out.append("</div>")
        # mask 变体一览（side）
        out.append("<div class='body' style='border-top:1px solid var(--line)'><div class='dimtxt'>"
                   "<b>连纹 mask 变体（side · m00–m15）</b>　bit1=上 / bit2=下 / bit4=左 / bit8=右（1=连接）；"
                   "m00 = 孤立基础面；m15 = 四面全连（无描边，结构行贯穿）。文件：<code>_tex/new_%s_side_mNN.png</code></div>"
                   "<div class='maskgrid'>" % piece["short"])
        for mask in range(16):
            im = upscale(new_mask_imgs[(piece["id"], "side", mask)], 4)
            out.append("<div class='m'><img src='data:image/png;base64,%s'><div class='lab'>m%02d</div></div>"
                       % (img_b64(im), mask))
        out.append("</div></div></div>")

    # ── 三、连纹合并演示 ──────────────────────────────────────────────────
    out.append("<h2>三、连纹合并演示（旧连纹 vs 新连纹）</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>场景</b>：每件一个典型实体（基座 3×1×3 平板 / 柜体 2×2×2 / 重型壳 3×2×3 / 屋面 4×1×4）；"
               "每格每面按 6 邻同件算 mask（<code>M.FACE_DIRS</code>），邻格挡住的面剔除；同一镜头 <code>az 45° / el 26°</code>。</div>"
               "<div class='pr'><b>旧连纹</b> = 复用 <code>gen_v4_machines_preview.CONN</code>（<code>h_pl_side / h_cab_side / h_sh_side / h_rf_side / h_rf_top / plate_conn / dark_plate_conn</code>）。</div>"
               "<div class='pr'><b>新连纹</b> = 本脚本 <code>face(mask)</code>。下方 2×1 条文：左 tile mask 8（右连）、右 tile mask 4（左连）——"
               "中间共边无描边；黄铜压边 / 钢带 + 铆钉 / 屋面肋条跨块连续；未连接外沿仍有 1px 深描边 + 高光。</div>"
               "</div>")
    for (pid_block, label, sx, sy, sz) in SCENES:
        piece = piece_by_id[pid_block]
        cr = conn_result[pid_block]
        out.append("<div class='card'><div class='hd'><h3>%s</h3><span class='id'>%s</span>"
                   "<span class='tag'>%s</span></div>" % (piece["zh"], piece["id"], label))
        out.append("<div class='connpair'>"
                   "<div class='c'><div class='lab'>旧连纹（CONN 函数）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>新连纹（face(mask)）· %s</div><img src='data:image/png;base64,%s'></div>"
                   "</div>" % (label, cr["old"], label, cr["new"]))
        out.append("<div class='strips'>"
                   "<div class='c'><div class='lab'>旧 · 2×1 共边条文（左 mask 8 / 右 mask 4 · 8×）</div>"
                   "<img src='data:image/png;base64,%s'></div>"
                   "<div class='c'><div class='lab'>新 · 2×1 共边条文（左 mask 8 / 右 mask 4 · 8×）</div>"
                   "<img src='data:image/png;base64,%s'></div>"
                   "</div>" % (cr["strip_old"], cr["strip_new"]))
        out.append("<div class='body'><div class='dimtxt'>"
                   "自动校验：旧连纹 vs 新连纹渲染差异 <b>%d</b> 像素（>500 通过）；新贴图共边列（x=15 / x=0 行 1..14）均非整列 <code>e</code> 描边；"
                   "mask 契约 16 态逐边断言通过（未连接边 e + 高光/暗线；连接边 = 字面画原样；结构行按 x0/x1 到边）。</div></div></div>"
                   % cr["diff"])

    # ── 四、统计对照表 ────────────────────────────────────────────────────
    out.append("<h2>四、统计对照表（每件每面：旧 / 新 / Create 参照）</h2>")
    sa = create_stats["andesite"]
    sb = create_stats["brass"]
    nstd = [stats[(p["id"], f)]["new"]["std"] for p in PIECES for f in FACES]
    ost = [stats[(p["id"], f)]["old"]["std"] for p in PIECES for f in FACES]
    nmin = [stats[(p["id"], f)]["new"]["min"] for p in PIECES for f in FACES]
    nmaxv = [stats[(p["id"], f)]["new"]["max"] for p in PIECES for f in FACES]
    omin = [stats[(p["id"], f)]["old"]["min"] for p in PIECES for f in FACES]
    omax = [stats[(p["id"], f)]["old"]["max"] for p in PIECES for f in FACES]
    out.append("<div class='principles'>"
               "<div class='pr'><b>Create 参照</b>：andesite_casing — 色数 %d · L均值 %.0f · lumStd %.1f · 范围 %.0f–%.0f · LR %.0f%% / TB %.0f%%；"
               "brass_casing — 色数 %d · L均值 %.0f · lumStd %.1f · 范围 %.0f–%.0f · LR %.0f%% / TB %.0f%%。"
               "目标：lumStd 落在 20–67、范围拉到 65–230 量级、亮部 ≤238。</div>"
               "<div class='pr'><b>新版达标</b>：24 个新面（4 件 × 6 面）lumStd %.1f–%.1f（旧 %.1f–%.1f），亮度范围 %.0f–%.0f（旧 %.0f–%.0f），"
               "亮部最大 %.0f（≤238）；每面 5–8 色（对照：Create 15–19 色，含过渡色）。</div>"
               "<div class='pr'><b>对称率</b>：左右 / 上下镜像相等像素比例（0–100%%）。越低越「手绘」；"
               "旧版通配内框 + 居中元素 = 高对称；新版靠掉漆 / 划痕 / 门缝 / 焊道 / 锈点把对称率拉低。</div>"
               "<div class='pr'><b>要点</b>：%s</div>"
               "</div>" % (
                   sa["colors"], sa["mean"], sa["std"], sa["min"], sa["max"], sa["lr"] * 100, sa["tb"] * 100,
                   sb["colors"], sb["mean"], sb["std"], sb["min"], sb["max"], sb["lr"] * 100, sb["tb"] * 100,
                   min(nstd), max(nstd), min(ost), max(ost),
                   min(nmin), max(nmaxv), min(omin), max(omax), max(nmaxv),
                   "；".join("%s 旧→新：色 %.1f→%.1f，lumStd %.1f→%.1f，对称 LR %.0f%%→%.0f%%"
                             % (piece_by_id[k]["short"], v[0]["colors"], v[1]["colors"],
                                v[0]["std"], v[1]["std"], v[0]["lr"] * 100, v[1]["lr"] * 100)
                             for k, v in piece_summary.items())))
    out.append("<table><thead><tr><th>件</th><th>面</th><th>色数<br>旧 / 新</th><th>L均值<br>旧 / 新 / A / B</th>"
               "<th>lumStd<br>旧 / 新 / A / B</th><th>min–max (range)<br>旧 / 新 / A / B</th>"
               "<th>对称率 LR / TB<br>旧</th><th>对称率 LR / TB<br>新</th></tr></thead><tbody>")
    for piece in PIECES:
        for face in FACES:
            so = stats[(piece["id"], face)]["old"]
            sn = stats[(piece["id"], face)]["new"]
            out.append("<tr><td>%s</td><td class='num'>%s</td>"
                       "<td class='num'>%d / <b>%d</b></td>"
                       "<td class='num'>%.0f / <b>%.0f</b> / %.0f / %.0f</td>"
                       "<td class='num'>%.1f / <b>%.1f</b> / %.1f / %.1f</td>"
                       "<td class='num'>%d–%d (%d)<br><b>%d–%d (%d)</b><br>%d–%d (%d)<br>%d–%d (%d)</td>"
                       "<td class='num'>%.0f%% / %.0f%%</td><td class='num'><b>%.0f%% / %.0f%%</b></td></tr>"
                       % (piece["short"], face, so["colors"], sn["colors"],
                          so["mean"], sn["mean"], sa["mean"], sb["mean"],
                          so["std"], sn["std"], sa["std"], sb["std"],
                          so["min"], so["max"], so["range"], sn["min"], sn["max"], sn["range"],
                          sa["min"], sa["max"], sa["range"], sb["min"], sb["max"], sb["range"],
                          so["lr"] * 100, so["tb"] * 100, sn["lr"] * 100, sn["tb"] * 100))
    out.append("</tbody></table>")

    # ── 五、铺开说明 ──────────────────────────────────────────────────────
    out.append("<h2>五、铺开到 39 件时要改哪里</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>资产顺序</b>：<code>gen_v4_blocks_assets.py</code>（基础模型 + 六面贴图）→ "
               "<code>gen_v4_conn_assets.py</code>（26 个可连纹方块 × 64 态 blockstate/模型 + <code>v4c_*</code> mask 贴图）→ "
               "各 preview（<code>gen_v4_conn_preview.py</code> / 机器 / 端口等）。本轮试验只出预览，不动这三步。</div>"
               "<div class='pr'><b>结构件映射</b>：本试验 4 件对应 <code>gen_v4_machines_preview.py</code> 的 "
               "<code>BASE_FACES</code>（<code>plinth/cabinet/shell/roof</code> 六面）与 <code>CONN</code> 里的 "
               "<code>h_pl_side</code>、<code>h_cab_side</code>、<code>h_sh_side</code>、<code>h_rf_side</code>、<code>h_rf_top</code>、"
               "<code>plate_conn</code>、<code>dark_plate_conn</code>（顶/底面的 <code>mask</code> 版本）。铺开时把这 7 个函数与对应 BASE_FACES 条目换成字符画 + 色板实现；"
               "非结构件（窗 / 通风 / 功能件 / 8 功能头）用同一套字符画规则逐个重画。</div>"
               "<div class='pr'><b>饰面角色化</b>：字符画只写角色 <code>e/d/m/l/h/b/r</code>；每个饰面（cream / olive / steel / graphite / brick）给一份 7 色色板"
               "（暗部偏冷/偏紫、亮部偏暖），同一字符画换色板即换饰面 —— 39 件 × 5 饰面不用手画 5 遍。"
               "固定料（钢面 <code>PAL_STEEL</code>、暗钢底 <code>PAL_DARK</code>）共用辅色板。</div>"
               "<div class='pr'><b>连纹产出</b>：每面函数 <code>face(mask)</code> 直接供 <code>gen_v4_conn_assets.py</code> / "
               "<code>gen_v4_conn_preview.py</code> 调用；<code>mask 0..15</code> = 16 张（本试验已按 <code>_tex/new_&lt;short&gt;_&lt;face&gt;_mNN.png</code> 落盘）。"
               "结构件跨块延续行 / 铆钉 8px 节奏（x=3,11）与屋面檐口行位（10/12/13）必须在重画时保留，否则和别的饰面接不上。</div>"
               "<div class='pr'><b>铁律</b>：事件色（b/r 等点缀）不放 rows/cols 0/1/14/15；跨块线按 x0/x1（y0/y1）到边；"
               "未连接边 = 1px 深描边 + 高光/暗线；亮部 ≤238；每面 5–8 色；每件至少一处不对称。生成器里已写成断言，铺开时可直接复用。</div>"
               "</div>")

    # ── 六、校验 ──────────────────────────────────────────────────────────
    out.append("<h2>六、校验</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>贴图</b>：192 张新 mask 贴图（4 件 × 3 面 × 16 mask）全部 16×16；每个 mask 输出色数 5–8；所有通道 ≤238；"
               "每件 7 色色板断言通过；事件色不在边行/边列断言通过；16 mask 输出互不相同；"
               "24 个新面 lumStd 均 ≤67、亮度范围均 ≥65（断言）。</div>"
               "<div class='pr'><b>连纹</b>：mask 契约 16 态逐边断言（未连接边 = e 描边 + 高光/暗线；连接边 = 字面画原样；结构行/列按 x0/x1 到边）；"
               "4 个场景新连纹 vs 旧连纹渲染图像均有差异（>500 像素）；新贴图共边列非整列 e 描边。</div>"
               "<div class='pr'><b>对照/统计</b>：4 件 × 6 面新旧对照 + 暗光模拟 + Create 参照全部生成；统计表按同一公式计算（RGB 精确色数、Rec.709 亮度、镜像相等率）。</div>"
               "<div class='pr'><b>幂等</b>：只写 <code>预览/第四代-贴图重画试验-20261226/</code>；连续两次运行全目录 SHA-256 一致；"
               "不改 src / 已有生成器 / 不构建 / 不部署 / 不 commit。</div>"
               "</div>")
    out.append("</div></body></html>")

    html = "\n".join(out)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    # 8) manifest（幂等对照用）
    man = hashlib.sha256()
    for r, _ds, fs in sorted(os.walk(OUT)):
        for fn in sorted(fs):
            if fn == "index.html":
                continue
            p = os.path.join(r, fn)
            rel = os.path.relpath(p, OUT).replace("\\", "/")
            with open(p, "rb") as fh:
                man.update(rel.encode("utf-8") + b"\0" + fh.read())
    print("wrote html", len(html), "chars")
    print("mask textures:", len(mask_files), "| views:", len(os.listdir(VIEWDIR)),
          "| create:", len(create_imgs) + len(create_conn))
    print("manifest sha256 (files excl index.html):", man.hexdigest())
    print("done:", OUT)


if __name__ == "__main__":
    main()
