#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_structure_assets.py -- 生成本轮新增的 30 个方块的登记资产。

写入 src（这是本脚本的用途，与只读的 gen_part_shapes.py 不同）：
  * assets/unit_operations/blockstates/<id>.json
  * assets/unit_operations/models/item/<id>.json
  * data/unit_operations/loot_table/blocks/<id>.json
  * assets/unit_operations/models/block/<id>.json   （仅竖炉新件）
  * assets/unit_operations/textures/block/<id>.png  （仅竖炉新件，16×16）

三类方块：
  SYMMETRIC    9 件四向对称的光刻机结构件 + 4 件旧竖炉结构件
               + 6 件重工业耐火炉新件（heat_window 除外）
               + 4 件直拉炉石墨/钢套件（mica_window 除外）
               -> blockstate 单变体 ""（不许与显式键混用）
  DIRECTIONAL  3 件有正面的光刻机结构件 + heat_window + mica_window
               -> 4 个 facing 变体，y = 0/90/180/270
  GAS          气体收集室（四向对称）-> 单变体 ""

🔸 2026-11-21 F11b：竖炉 4 件（heating_coil / top_cap / crucible / pull_chamber）
的方块模型与 16×16 贴图也由本脚本生成（只在 NEW_PARTS 里，绝不覆盖原 13 件的模型）。
每个模型的 element 盒与 StructureShapes 里那 4 组 authored 盒一一对应，改模型要两边一起改。

🔸 2026-11-22：重工业耐火炉 7 件新结构件（firebrick_base / firebrick_wall /
iron_post / iron_beam / heat_window / exhaust_stack / winch_cap）追加进本脚本；
heating_coil 几何按施工图 §2 重做成「4 角柱 + 3 道铜箍」。
🔸 2026-11-22 外挂烟囱：exhaust_stack 重做为「12×12 底法兰 + 8×8 空心筒身 +
10×10 顶帽环」，底法兰走 UV 下半张（ELEMENT_UV）避开顶部烟熏带；与柱/梁
共用铸铁灰 / 一条结构线 / 1px 暗边，去掉全部零散铆钉点。
🔸 2026-11-22 用户定案：iron_post / iron_beam 改成<b>完整 16×16×16 方块</b>
（1 element / 4096 px³）；贴图只留 2~3 个平涂色阶 + 一条结构线 + 四边 1px
暗边，不再有铆钉点/烟熏斑/随机碎块。柱用竖向线、梁用横向线，烟囱保留顶部
一小段烟熏带。
🔸 2026-11-22 直拉炉钢梁旋转：steel_beam 的桁架面从沿 X 转成沿 Z（盒的 x/z
互换、y 不变），Y5 顶部三根统一转 90°。
仍只写 NEW_PARTS 的方块模型与贴图，原 13 件光刻机资产一个像素不动。

🔸 2026-11-22（直拉炉独立套件）：graphite_base / steel_post / steel_beam /
mica_window / crystal_heater 5 件追加；同时把直拉炉专用的 crucible /
pull_chamber / winch_cap 三件贴图重调为石墨 / 钢 / 冷云母（几何不动），
与区域熔炉的砖/铸铁/铜套件彻底分家。

🔴 单变体一律只写 ""（无显式键）—— 本工程实测「"" 与显式键同表」会
Overlapping definition（判据：工具/check_blockstates.py）。
🔴 变体键顺序/角度口径与 chemistry_pool.json 一致：north=0 / east=90 / south=180 / west=270。

用法（工程根目录）：python 工具/gen_structure_assets.py [--check]
  --check 只打印将写出的内容，不落盘。
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets', 'unit_operations')
DATA = os.path.join(ROOT, 'src', 'main', 'resources', 'data', 'unit_operations')

SYMMETRIC = [
    'casing', 'plinth', 'frame_post', 'frame_beam', 'wafer_stage',
    'lens_barrel', 'reticle_stage', 'source_chamber', 'vent_panel',
    # ── 2026-11-21 F11b：两种竖炉的 4 件新结构件（四向对称、无 BE）──
    'heating_coil', 'top_cap', 'crucible', 'pull_chamber',
    # ── 2026-11-22：重工业耐火炉 7 件（heat_window 是方向件，见 DIRECTIONAL）──
    'firebrick_base', 'firebrick_wall', 'iron_post', 'iron_beam',
    'exhaust_stack', 'winch_cap',
    # ── 2026-11-22：直拉炉独立石墨/钢/云母套件（mica_window 是方向件）──
    'graphite_base', 'steel_post', 'steel_beam', 'crystal_heater',
    # ── 2026-11-22：直拉炉封闭钢塔外壳（整格钢壳，四向对称）──
    'steel_shell',
]
DIRECTIONAL = ['control_panel', 'viewport', 'fe_port', 'heat_window', 'mica_window']
# 2026-12-28：气体收集室 gas_chamber 已退役删除 ⇒ 生成器不再产出它的资产（误跑不会复活）。
GAS = []

FACINGS = [('north', 0), ('east', 90), ('south', 180), ('west', 270)]

# ══════════════════════════════════════════════════════════════════════════
#  竖炉新件的方块模型 + 16×16 贴图（原有 4 件 + 2026-11-22 新 7 件）
# ══════════════════════════════════════════════════════════════════════════
#  🔴 element 盒逐字等于 StructureShapes 里对应那一组 authored 盒：
#      - 元素之间只接触、不重叠（避开 check_model_solid 的「真穿模 / 同向共面」）；
#      - 全部在 StructureShapes.MAX_BOXES（=10）以内。
#     模型贴图变量统一用 #0 = 本件自己的 16×16 贴图，所有面 UV 0..16。
NEW_PARTS = [
    'heating_coil', 'top_cap', 'crucible', 'pull_chamber',
    'firebrick_base', 'firebrick_wall', 'iron_post', 'iron_beam',
    'heat_window', 'exhaust_stack', 'winch_cap',
    # 2026-11-22 直拉炉套件
    'graphite_base', 'steel_post', 'steel_beam', 'mica_window', 'crystal_heater',
    # 2026-11-22 直拉炉封闭钢塔外壳
    'steel_shell',
]

# ── 多贴图件（2026-11-22）────────────────────────────────────────────────
#  默认一件一张 16×16；这几个件的「框」和「芯」材质不同，单张贴图会把
#  整框染成芯色（heat_window 的框会整块发橙）。用槽位拆开：
#  ELEMENT_TEX：element 名 -> 槽（未列出的用槽 0 = <id>.png）；
#  EXTRA_TEXTURES：id -> {槽: 贴图文件}（槽 0 恒为 <id>.png）。
ELEMENT_TEX = {
    'heat_window': {'mica': 1},
    # 直拉炉的冷云母竖窗：框是钢、片是淡青 —— 拆开才不会把整框染成青色。
    'mica_window': {'mica': 1},
}
EXTRA_TEXTURES = {
    'heat_window': {1: 'heat_window_mica'},
    'mica_window': {1: 'mica_window_mica'},
}

# ── 单张图内的 UV 分区（2026-11-22）──────────────────────────────────────
#  exhaust_stack 只有一张 16×16 贴图：顶部 4 行是烟熏，底法兰必须避开它。
#  base_flange 的六面统一取贴图下半张（v=4..16），于是「烟熏只留在顶帽/筒身上段」。
ELEMENT_UV = {
    'exhaust_stack': {'base_flange': (0.0, 4.0, 16.0, 16.0)},
}

# ── 单面 UV 覆盖（2026-11-22 贴图清洗）──────────────────────────────────
#  pull_chamber 只有一张 16×16 贴图，六面全幅复用 ⇒ 顶面会把中央竖窗
#  投成一条粗白斜带。顶面改取样贴图左侧的无窗钢面（u 0..6），正面窗保留；
#  wall_* 的 up 面被 flange_top 盖住，也一并指到无窗区，避免半透明/缝隙时漏窗。
FACE_UV = {
    'pull_chamber': {
        # 筒身四壁：只改被法兰盖住的 up 面。
        'wall_n': {'up': (0.0, 0.0, 6.0, 16.0)},
        'wall_s': {'up': (0.0, 0.0, 6.0, 16.0)},
        'wall_w': {'up': (0.0, 0.0, 6.0, 16.0)},
        'wall_e': {'up': (0.0, 0.0, 6.0, 16.0)},
        # 上下法兰是钢环，不是窗：六面都取无窗钢面，避免顶/底沿漏出窗条残影。
        'flange_top': {f: (0.0, 0.0, 6.0, 16.0)
                       for f in ('north', 'east', 'south', 'west', 'up', 'down')},
        'flange_bottom': {f: (0.0, 0.0, 6.0, 16.0)
                          for f in ('north', 'east', 'south', 'west', 'up', 'down')},
    },
}

# id -> [(element 名, from(x,y,z), to(x,y,z)), ...]
MODEL_ELEMENTS = {
    # §2：4 角柱 + 下/中/上 3 道铜箍；铜绿/亮铜/接缝烧橙画在贴图上。
    'heating_coil': [
        ('post_nw', (0, 0, 0), (2, 16, 2)),
        ('post_ne', (14, 0, 0), (16, 16, 2)),
        ('post_sw', (0, 0, 14), (2, 16, 16)),
        ('post_se', (14, 0, 14), (16, 16, 16)),
        ('hoop_low', (2, 3, 2), (14, 5, 14)),
        ('hoop_mid', (2, 8, 2), (14, 10, 14)),
        ('hoop_high', (2, 13, 2), (14, 15, 14)),
    ],
    # 保留 plate/rim/gland 三件；贴图改为耐火砖顶盖 + 铸铁压边 + 烟熏。
    'top_cap': [
        ('plate', (0, 10, 0), (16, 13, 16)),
        ('rim', (0, 13, 0), (16, 15, 16)),
        ('gland', (5, 15, 5), (11, 16, 11)),
    ],
    # 保留四层圆台；贴图改为石墨黑 + 口沿亮铜 + 熔体白热点。
    'crucible': [
        ('foot', (5, 0, 5), (11, 2, 11)),
        ('lower', (3, 2, 3), (13, 7, 13)),
        ('upper', (1, 7, 1), (15, 13, 15)),
        ('rim', (0, 13, 0), (16, 15, 16)),
    ],
    # 保留四面薄壁 + 上下法兰；贴图改为铆接钢筒 + 云母竖窗 + 烟熏。
    'pull_chamber': [
        ('wall_n', (0, 2, 0), (16, 14, 2)),
        ('wall_s', (0, 2, 14), (16, 14, 16)),
        ('wall_w', (0, 2, 2), (2, 14, 14)),
        ('wall_e', (14, 2, 2), (16, 14, 14)),
        ('flange_bottom', (0, 0, 0), (16, 2, 16)),
        ('flange_top', (0, 14, 0), (16, 16, 16)),
    ],
    # §1-17：完整 16×16×16 耐火砖方块（2026-11-22 用户要求「基座要是完整方块」）。
    'firebrick_base': [
        ('base', (0, 0, 0), (16, 16, 16)),
    ],
    # §1-18：整格砖墙。
    'firebrick_wall': [
        ('wall', (0, 0, 0), (16, 16, 16)),
    ],
    # §1-19（2026-11-22 用户定案「立柱要是完整方块的」）：完整 16×16×16 铸铁方块。
    # 1 element / 4096 px³；柱梁相接处不再有方管端面对缝。
    'iron_post': [
        ('post', (0, 0, 0), (16, 16, 16)),
    ],
    # §1-20（2026-11-22 用户定案「管梁要是完整方块的」）：完整 16×16×16 铸铁方块。
    # 12 根梁沿 X 连成三排整格铸铁框。
    'iron_beam': [
        ('beam', (0, 0, 0), (16, 16, 16)),
    ],
    # §1-21：后部砖/钢壳 + 四边等厚 4px 框 + 凹进 1px 的 8×8 云母片（正面 = north）。
    'heat_window': [
        ('back', (0, 0, 4), (16, 16, 16)),
        ('frame_top', (0, 12, 0), (16, 16, 4)),
        ('frame_bottom', (0, 0, 0), (16, 4, 4)),
        ('frame_west', (0, 4, 0), (4, 12, 4)),
        ('frame_east', (12, 4, 0), (16, 12, 4)),
        ('mica', (4, 4, 1), (12, 12, 3)),
    ],
    # §1-22（2026-11-22 外挂改版）：方形铆接烟囱 —— 12×12 底法兰（高 4，与梁翼缘同高）
    # + 8×8 空心筒身（4 面 2px 壁，中间 4×4 烟道）+ 10×10 顶帽环（1px 厚、外挑 1px）。
    # 元素之间只接触不重叠；烟熏只画在顶帽/筒身上段的贴图上（底法兰走 UV 下半张）。
    'exhaust_stack': [
        ('base_flange', (2, 0, 2), (14, 4, 14)),
        ('barrel_n', (4, 4, 4), (12, 13, 6)),
        ('barrel_s', (4, 4, 10), (12, 13, 12)),
        ('barrel_w', (4, 4, 6), (6, 13, 10)),
        ('barrel_e', (10, 4, 6), (12, 13, 10)),
        ('cap_n', (3, 13, 3), (13, 16, 4)),
        ('cap_s', (3, 13, 12), (13, 16, 13)),
        ('cap_w', (3, 13, 4), (4, 16, 12)),
        ('cap_e', (12, 13, 4), (13, 16, 12)),
    ],
    # §1-23（2026-11-22 方块版）：四层阶梯穹顶 16→12→8→4 + 缆绳鼓 + 缆绳口 + 东侧曲柄。
    'winch_cap': [
        ('dome_l1', (0, 0, 0), (16, 3, 16)),
        ('dome_l2', (2, 3, 2), (14, 6, 14)),
        ('dome_l3', (4, 6, 4), (12, 9, 12)),
        ('dome_l4', (6, 9, 6), (10, 12, 10)),
        ('drum', (4, 12, 7), (12, 15, 9)),
        ('cable_port', (7, 15, 7), (9, 16, 9)),
        ('crank', (12, 12, 7), (14, 14, 9)),
    ],
    # ── 2026-11-22 直拉炉独立套件（与区域熔炉的砖/铸铁/铜几何语言区分）──
    # 石墨基座：完整 16×16×16 方块；顶边钢箍画在贴图上。
    'graphite_base': [
        ('base', (0, 0, 0), (16, 16, 16)),
    ],
    # 钢格架柱（2026-11-22 方块版）：切角八角柱 —— 中央 12×12 + 四面板，外侧四角各切 2×2。
    'steel_post': [
        ('body', (2, 0, 2), (14, 16, 14)),
        ('panel_w', (0, 0, 2), (2, 16, 14)),
        ('panel_e', (14, 0, 2), (16, 16, 14)),
        ('panel_n', (2, 0, 0), (14, 16, 2)),
        ('panel_s', (2, 0, 14), (14, 16, 16)),
    ],
    # 钢桁架梁（2026-11-22 旋转 90°）：上下两道 4px 弦杆 + 3 根竖腹杆，
    # 桁架面沿 Z（盒的 x/z 互换、y 不变）；直拉炉 Y5 顶部三根统一用这一版。
    'steel_beam': [
        ('chord_bottom', (6, 0, 0), (10, 4, 16)),
        ('chord_top', (6, 12, 0), (10, 16, 16)),
        ('web_w', (7, 4, 0), (9, 12, 3)),
        ('web_m', (7, 4, 6), (9, 12, 9)),
        ('web_e', (7, 4, 13), (9, 12, 16)),
    ],
    # 冷云母观察窗（2026-11-22 方块版）：后部钢壳 + 切角窗框（正面四角各切 2×2）
    # + 凹进 1px 的冷云母片；云母片走独立贴图槽（正面 = north）。
    'mica_window': [
        ('back', (0, 0, 4), (16, 16, 16)),
        ('frame_top', (2, 12, 0), (14, 16, 4)),
        ('frame_bottom', (2, 0, 0), (14, 4, 4)),
        ('frame_west', (0, 4, 0), (2, 12, 4)),
        ('frame_east', (14, 4, 0), (16, 12, 4)),
        ('mica', (2, 4, 1), (14, 12, 3)),
    ],
    # 坩埚加热环：4 根石墨角柱 + 3 道暗铜环。
    'crystal_heater': [
        ('post_nw', (0, 0, 0), (2, 16, 2)),
        ('post_ne', (14, 0, 0), (16, 16, 2)),
        ('post_sw', (0, 0, 14), (2, 16, 16)),
        ('post_se', (14, 0, 14), (16, 16, 16)),
        ('hoop_low', (2, 3, 2), (14, 5, 14)),
        ('hoop_mid', (2, 8, 2), (14, 10, 14)),
        ('hoop_high', (2, 13, 2), (14, 15, 14)),
    ],
    # 封闭钢塔外壳：整格钢壳板（与 StructureShapes.STEEL_SHELL 的 1 盒对应）。
    'steel_shell': [
        ('shell', (0, 0, 0), (16, 16, 16)),
    ],
}

# 贴图调色板 —— 唯一真值取自 思路-竖炉美术-重工业耐火炉.md §0。
# 平涂 + 一条结构线，不噪点；砖必须有砖缝，金属必须有铆钉/接缝。
PALETTE = {
    # ── 4 件旧炉件（2026-11-22 按新配色重画）──
    'heating_coil': {
        'base': (30, 27, 24),       # 烟黑 #1E1B18
        'copper': (184, 115, 51),   # 亮铜 #B87333
        'verdigris': (94, 140, 122),  # 铜绿 #5E8C7A
        'verdigris_d': (58, 92, 82),  # 深铜绿（大面底色，压住亮度）
        'hot': (255, 122, 46),      # 高温橙 #FF7A2E
    },
    'top_cap': {
        'brick': (122, 59, 46),     # 耐火砖 #7A3B2E
        'brick_hi': (154, 74, 50),  # 砖高光 #9A4A32
        'mortar': (30, 27, 24),     # 砖缝/烟黑 #1E1B18
        'iron': (74, 70, 66),       # 铸铁 #4A4642
        'iron_d': (44, 41, 38),     # 铸铁暗 #2C2926
    },
    # 🔸 2026-11-22 直拉炉套件重调：坩埚 = 石墨胎 + 暗红口沿（不再是亮铜）。
    'crucible': {
        'graphite': (34, 33, 32),   # 石墨黑
        'graphite_hi': (62, 60, 58),  # 深灰受光面
        'rim': (140, 50, 42),       # 暗红口沿
        'rim_d': (104, 36, 32),     # 暗红阴影
        'dark': (20, 19, 18),
    },
    # 🔸 2026-11-22 直拉炉套件重调：钢筒 + 冷云母竖窗（不再是铸铁 + 暖橙）。
    'pull_chamber': {
        'steel': (92, 96, 100),     # 钢灰
        'steel_d': (52, 56, 60),    # 钢暗缝
        'mica': (150, 196, 208),    # 冷云母
        'mica_hi': (205, 235, 242),  # 冷云母高光
    },
    # ── 2026-11-22 重工业耐火炉 7 件 ──
    'firebrick_base': {
        'brick': (122, 59, 46),
        'brick_hi': (154, 74, 50),
        'mortar': (30, 27, 24),
    },
    'firebrick_wall': {
        'brick': (122, 59, 46),
        'brick_hi': (154, 74, 50),
        'mortar': (30, 27, 24),
        'iron': (74, 70, 66),
        'iron_d': (44, 41, 38),
    },
    # 2026-11-22 简洁铸铁：只留 3 个平涂色阶（本色 / 受光 / 暗），
    # 不设铆钉色 —— 贴图里没有零散点。
    'iron_post': {
        'iron': (74, 70, 66),
        'iron_hi': (108, 104, 98),  # 结构线受光侧
        'dark': (44, 41, 38),       # 结构线 / 四边暗边
    },
    'iron_beam': {
        'iron': (74, 70, 66),
        'iron_hi': (108, 104, 98),
        'dark': (44, 41, 38),
    },
    'heat_window': {
        'frame': (74, 70, 66),
        'frame_d': (44, 41, 38),
        'mica': (255, 122, 46),     # 高温橙 #FF7A2E
        'mica_hi': (255, 196, 107),  # 白热 #FFC46B
    },
    'heat_window_mica': {
        'mica': (255, 122, 46),
        'mica_hi': (255, 196, 107),
        'frame_d': (44, 41, 38),
    },
    # 烟囱与柱/梁同一套铸铁语言：只多一个顶部烟熏色，不设铆钉色。
    'exhaust_stack': {
        'iron': (74, 70, 66),
        'iron_hi': (108, 104, 98),
        'dark': (44, 41, 38),
        'soot': (30, 27, 24),
    },
    # 🔸 2026-11-22 直拉炉套件：阶梯穹顶（3 个钢色阶）+ 铜鼓 + 警示黄曲柄。
    'winch_cap': {
        'steel': (92, 96, 100),
        'steel_hi': (128, 133, 138),  # 穹顶受光阶梯
        'steel_d': (52, 56, 60),      # 穹顶背光阶梯
        'copper': (184, 115, 51),   # 亮铜鼓 #B87333
        'cable': (30, 27, 24),
        'warn': (216, 163, 42),     # 警示黄 #D8A32A
        'rivet': (176, 196, 202),   # 冷亮铆钉
        'dark': (20, 19, 18),
    },
    # ── 2026-11-22 直拉炉独立 5 件（石墨 / 钢 / 冷云母）──
    'graphite_base': {
        'base': (34, 33, 32),       # 主色 = 石墨（显式给 base，避免被 steel 抢先选中）
        'graphite': (34, 33, 32),   # 石墨黑
        'graphite_hi': (62, 60, 58),  # 深灰受光面
        'steel': (92, 96, 100),     # 顶边钢箍
        'steel_d': (52, 56, 60),
        'dark': (20, 19, 18),
    },
    'steel_post': {
        'steel': (92, 96, 100),
        'steel_hi': (128, 133, 138),  # 受光棱
        'steel_d': (52, 56, 60),
        'rivet': (176, 196, 202),   # 冷亮铆钉
        'dark': (20, 19, 18),
    },
    'steel_beam': {
        'steel': (92, 96, 100),
        'steel_hi': (128, 133, 138),
        'steel_d': (52, 56, 60),
        'rivet': (176, 196, 202),
        'dark': (20, 19, 18),
    },
    'mica_window': {
        'frame': (80, 84, 88),      # 钢框
        'frame_hi': (116, 121, 126),  # 切角窗框受光棱
        'frame_d': (44, 47, 50),
        'mica': (150, 196, 208),    # 冷云母
        'mica_hi': (205, 235, 242),
    },
    'mica_window_mica': {
        'mica': (150, 196, 208),
        # 2026-11-22 清洗：原 (205,235,242) 提亮 12% 后钳到 #E6FFFF（纯白竖线）。
        # 降到同族浅青，仍比本体亮一档，但不再读成白线。
        'mica_hi': (165, 210, 224),
        'frame_d': (44, 47, 50),
    },
    'crystal_heater': {
        'graphite': (34, 33, 32),
        'graphite_hi': (62, 60, 58),
        'copper_d': (96, 62, 34),   # 暗铜箍
        'copper_dd': (64, 41, 23),  # 暗铜阴影
        'dark': (20, 19, 18),
    },
    # 封闭钢塔外壳：钢灰大面 + 上下铆接带 + 一道竖向接缝（2~3 色阶，干净）。
    'steel_shell': {
        'base': (92, 96, 100),      # 主色显式给 base（避免被别的键抢先选中）
        'steel': (92, 96, 100),     # 钢灰
        'steel_hi': (128, 133, 138),  # 受光棱
        'steel_d': (52, 56, 60),    # 铆接带 / 接缝阴影
        'rivet': (176, 196, 202),   # 冷亮铆钉
        'dark': (36, 39, 42),
    },
}


def block_model(bid):
    """生成方块模型：element 盒 + 六面，UV 默认 0..16。

    默认一件一张 16×16；`ELEMENT_TEX` 里的元素走 `EXTRA_TEXTURES` 的槽位
    （heat_window / mica_window 的云母片走单独一张贴图）。
    `ELEMENT_UV` 里的元素按分区取样（exhaust_stack 底法兰避开顶部烟熏带）。
    """
    slots = {0: bid}
    slots.update(EXTRA_TEXTURES.get(bid, {}))
    textures = {str(k): 'unit_operations:block/%s' % v for k, v in slots.items()}
    textures['particle'] = textures['0']
    element_tex = ELEMENT_TEX.get(bid, {})
    element_uv = ELEMENT_UV.get(bid, {})
    face_uv = FACE_UV.get(bid, {})
    elements = []
    for name, frm, to in MODEL_ELEMENTS[bid]:
        slot = element_tex.get(name, 0)
        uv = list(element_uv.get(name, (0.0, 0.0, 16.0, 16.0)))
        per_face = face_uv.get(name, {})
        faces = {
            f: {'uv': list(per_face.get(f, uv)), 'texture': '#%d' % slot}
            for f in ('north', 'east', 'south', 'west', 'up', 'down')
        }
        elements.append({
            'name': name,
            'from': [float(v) for v in frm],
            'to': [float(v) for v in to],
            'faces': faces,
        })
    return {
        'credit': 'Made with Blockbench',
        'parent': 'block/block',
        'textures': textures,
        'elements': elements,
        'groups': [
            {'name': 'body', 'origin': [8, 8, 8], 'color': 0, 'children': []},
        ] + list(range(len(elements))),
    }


def make_texture(bid):
    """生成 16×16 平涂贴图（PIL 运行时导入；只在需要写贴图时调用）。

    2026-11-22 用户反馈「炉子美术有点脏」：所有件统一提亮 12%，只留
    2~3 个色阶 + 一条干净结构线；去掉零散噪点/锈斑/随机小点；烟熏只保留
    顶边或接缝的一条横带；砖缝一律整齐的横竖线，不做随机碎块。
    """
    from PIL import Image
    # 提亮 12%：耐火砖/铸铁不再发黑发闷；红棕/铸铁灰/铜绿/云母暖橙/
    # 警示黄的材质身份不变。
    p = {k: tuple(min(255, int(round(v * 1.12))) for v in c)
         for k, c in PALETTE[bid].items()}
    base = (p.get('base') or p.get('brick') or p.get('iron')
            or p.get('steel') or p.get('graphite') or p.get('frame')
            or p.get('mica'))
    img = Image.new('RGB', (16, 16), base)
    px = img.load()

    def row(y, color, x0=0, x1=16):
        for x in range(x0, x1):
            px[x, y] = color

    def col(x, color, y0=0, y1=16):
        for y in range(y0, y1):
            px[x, y] = color

    if bid == 'heating_coil':
        # 深铜绿胎体 + 3 道亮铜箍（与几何的 3 道铜箍对应）+ 1 条暗接缝。
        for y in range(16):
            row(y, p['verdigris_d'])
        for y in (2, 3, 8, 9, 13, 14):
            row(y, p['copper'])
        row(6, p['base'])
    elif bid == 'top_cap':
        # 耐火砖顶盖：顶部铸铁压边 + 整齐砖缝；烟熏只留接缝 1 行。
        for y in range(16):
            row(y, p['brick'])
        row(0, p['iron'])
        row(1, p['iron_d'])
        row(2, p['mortar'])
        for y in (7, 11, 15):
            row(y, p['mortar'])
        for x in (3, 11):
            col(x, p['mortar'], 3, 7)
        for x in (7, 15):
            col(x, p['mortar'], 8, 11)
        for x in (3, 11):
            col(x, p['mortar'], 12, 15)
    elif bid == 'crucible':
        # 直拉炉：石墨胎 + 暗红口沿 + 干净结构线；无白热热点。
        for y in range(16):
            row(y, p['graphite'])
        row(0, p['rim_d'])
        row(1, p['rim'])
        row(2, p['rim_d'])
        row(3, p['dark'])
        row(6, p['graphite_hi'])
        row(10, p['dark'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
    elif bid == 'pull_chamber':
        # 直拉炉：钢筒干净大面 + 中央冷云母竖窗（无烟熏带）。
        # 2026-11-22 清洗：窗只留 2px 云母本体，去掉第 3 条 mica_hi 亮带
        # （近白、把窗读粗）；顶面另由 FACE_UV 改取无窗钢面。
        for y in range(16):
            row(y, p['steel'])
        row(0, p['steel_d'])
        row(1, p['steel_d'])
        row(15, p['steel_d'])
        col(0, p['steel_d'])
        col(15, p['steel_d'])
        for y in range(3, 14):
            px[7, y] = p['mica']
            px[8, y] = p['mica']
    elif bid == 'firebrick_base':
        # 完整耐火砖方块：顶/侧同一张图都读得通 —— 整齐错缝砖 + 四周 1px 深色边缝。
        for y in range(16):
            row(y, p['brick'])
        # 水平砖缝（三道，等距）
        for y in (3, 7, 11):
            row(y, p['mortar'])
        # 错缝竖缝：相邻两皮错开半块
        for x in (3, 11):
            col(x, p['mortar'], 0, 3)
            col(x, p['mortar'], 8, 11)
        for x in (7, 15):
            col(x, p['mortar'], 4, 7)
            col(x, p['mortar'], 12, 15)
        # 完整方块的边缘深色缝（六面共用这张图，砌起来就是砖缝）
        row(0, p['mortar'])
        row(15, p['mortar'])
        col(0, p['mortar'])
        col(15, p['mortar'])
    elif bid == 'firebrick_wall':
        # 统一整齐砖缝；墙件多一条铸铁腰箍。
        for y in range(16):
            row(y, p['brick'])
        row(0, p['mortar'])           # 顶边唯一烟熏带
        for y in (3, 7, 11, 15):
            row(y, p['mortar'])
        for x in (3, 11):
            col(x, p['mortar'], 0, 3)
            col(x, p['mortar'], 8, 11)
        for x in (7, 15):
            col(x, p['mortar'], 4, 7)
            col(x, p['mortar'], 12, 15)
        row(7, p['iron_d'])
        row(8, p['iron'])
        row(9, p['iron'])
        row(10, p['iron_d'])
    elif bid == 'iron_post':
        # 完整铸铁方块（简洁）：铸铁平涂 + 一条竖向结构线（亮/暗各 1px）
        # + 四边 1px 暗边。没有铆钉点、没有烟熏斑、没有随机碎块。
        # 同一张图铺满六面，柱身与顶面都读作整块铸铁。
        for y in range(16):
            row(y, p['iron'])
        row(0, p['dark'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
        col(7, p['dark'])
        col(8, p['iron_hi'])
    elif bid == 'iron_beam':
        # 完整铸铁方块（简洁）：铸铁平涂 + 一条横向结构线（亮/暗各 1px）
        # + 四边 1px 暗边。与立柱同一套材质，只把线转成横向区分「梁」。
        for y in range(16):
            row(y, p['iron'])
        row(0, p['dark'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
        row(7, p['iron_hi'])
        row(8, p['dark'])
    elif bid == 'heat_window':
        # 厚铸铁框 + 凹进铁芯 + 一条窄云母暖光缝；去掉四角铆钉散点。
        for y in range(16):
            row(y, p['frame'])
        for y in range(3, 13):
            for x in range(3, 13):
                px[x, y] = p['frame_d']
        for y in range(5, 11):
            for x in range(6, 10):
                px[x, y] = p['mica']
        row(7, p['mica_hi'], 6, 10)
    elif bid == 'heat_window_mica':
        # 纯云母片：暖橙平涂 + 1 条白热横带 + 暗边。
        for y in range(16):
            for x in range(16):
                px[x, y] = p['mica']
        row(7, p['mica_hi'])
        for i in range(16):
            px[i, 0] = p['frame_d']
            px[i, 15] = p['frame_d']
            px[0, i] = p['frame_d']
            px[15, i] = p['frame_d']
    elif bid == 'exhaust_stack':
        # 与 iron_post / iron_beam 同一套铸铁灰 + 一条结构线 + 四边 1px 暗边，
        # 去掉全部零散铆钉点。烟熏只保留顶部 3 行 + 1px 暗下沿（顶帽/筒身上段）；
        # 底座法兰走 UV 下半张（0,4,16,16），看不到烟熏，只看到干净铸铁面。
        for y in range(16):
            row(y, p['iron'])
        row(0, p['soot'])
        row(1, p['soot'])
        row(2, p['soot'])
        row(3, p['dark'])          # 烟熏下沿
        row(7, p['iron_hi'])       # 一条横向结构线
        row(8, p['dark'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
    elif bid == 'winch_cap':
        # 直拉炉：阶梯穹顶 + 亮铜缆绳鼓 + 警示黄曲柄。
        # 2026-11-22 清洗：8 色（多组 1px 细带）压到 5 色 —— 删冷铆钉、删
        # 缆绳沟槽 1px 细带、底层阶梯并回本色；只留「暗 / 钢 / 受光钢 /
        # 铜 / 警示黄」。阶梯本身由几何读，不靠贴图色阶。
        for y in range(16):
            row(y, p['steel'])
        row(0, p['dark'])
        row(1, p['dark'])
        for y in range(2, 5):
            row(y, p['steel_hi'])
        for y in range(5, 11):
            row(y, p['steel'])
        # 缆绳鼓（亮铜，一条整面，不再夹 1px 沟槽）。
        for y in range(11, 14):
            row(y, p['copper'])
        # 曲柄警示黄 + 底边暗缝。
        row(14, p['warn'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
    elif bid == 'graphite_base':
        # 直拉炉基座：石墨平涂 + 顶边一条钢箍 + 一道结构缝 + 四周暗边。
        for y in range(16):
            row(y, p['graphite'])
        row(0, p['steel'])
        row(1, p['steel_d'])
        row(8, p['graphite_hi'])
        row(9, p['dark'])
        row(15, p['dark'])
        col(15, p['dark'])
    elif bid == 'steel_post':
        # 切角八角柱：钢大面 + 一条竖向结构线 + 四角 2×2 切角暗块。
        # 2026-11-22 清洗：删 4 颗青白铆钉；删中腰横向亮线 —— 只留一条
        # 结构线（竖向棱），符合「1px 暗边 + 一条结构线」。
        for y in range(16):
            row(y, p['steel'])
        row(0, p['dark'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
        # 四角各 2×2 暗块：与几何上被切掉的 2×2 角一一对应。
        for x0 in (0, 14):
            for y0 in (0, 14):
                for dx in (0, 1):
                    for dy in (0, 1):
                        px[x0 + dx, y0 + dy] = p['dark']
        # 唯一一条结构线：竖向棱（受光/背光各 1px）。
        col(7, p['steel_hi'])
        col(8, p['steel_d'])
    elif bid == 'steel_beam':
        # 简洁钢桁架：钢平涂 + 一条横向结构线（受光/背光各 1px）+ 四边 1px
        # 暗边；去掉旧的 6 颗零散铆钉点。
        for y in range(16):
            row(y, p['steel'])
        row(0, p['dark'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
        row(7, p['steel_hi'])
        row(8, p['steel_d'])
    elif bid == 'mica_window':
        # 切角窗框：钢框 + 四角 2×2 切角暗块 + 内凹暗槽；云母片走独立贴图槽。
        for y in range(16):
            row(y, p['frame'])
        row(0, p['frame_d'])
        row(15, p['frame_d'])
        col(0, p['frame_d'])
        col(15, p['frame_d'])
        # 四角各 2×2 暗块：与正面被切掉的 2×2 角一一对应。
        for x0 in (0, 14):
            for y0 in (0, 14):
                for dx in (0, 1):
                    for dy in (0, 1):
                        px[x0 + dx, y0 + dy] = p['frame_d']
        # 窗洞暗槽（x3..13, y3..13）+ 上/左受光棱，读作凹进的切角窗。
        for y in range(3, 13):
            for x in range(3, 13):
                px[x, y] = p['frame_d']
        for x in range(3, 13):
            px[x, 3] = p['frame_hi']
        for y in range(3, 13):
            px[3, y] = p['frame_hi']
    elif bid == 'mica_window_mica':
        # 纯冷云母片：淡青平涂 + 1 条竖直高光 + 暗边。
        for y in range(16):
            for x in range(16):
                px[x, y] = p['mica']
        for y in range(3, 13):
            px[7, y] = p['mica_hi']
        for i in range(16):
            px[i, 0] = p['frame_d']
            px[i, 15] = p['frame_d']
            px[0, i] = p['frame_d']
            px[15, i] = p['frame_d']
    elif bid == 'crystal_heater':
        # 石墨角柱 + 3 道暗铜环（与几何的 3 道箍对应）+ 受光棱。
        for y in range(16):
            row(y, p['graphite'])
        row(0, p['dark'])
        row(15, p['dark'])
        for y in (3, 4):
            row(y, p['copper_d'])
        for y in (8, 9):
            row(y, p['copper_d'])
        for y in (13, 14):
            row(y, p['copper_d'])
        row(5, p['copper_dd'])
        row(10, p['copper_dd'])
        row(15, p['dark'])
        col(0, p['graphite_hi'])
        col(15, p['dark'])
    elif bid == 'steel_shell':
        # 封闭钢壳板：钢灰大面 + 一条竖向接缝 + 1px 暗边。
        # 2026-11-22 清洗：删上下两条 2px 铆接带与 8 颗青白铆钉 —— 它们
        # 在六面复用后满眼亮点；只留一条结构线。
        for y in range(16):
            row(y, p['steel'])
        row(0, p['dark'])
        row(15, p['dark'])
        col(0, p['dark'])
        col(15, p['dark'])
        # 竖向接缝：暗缝 + 受光棱，贯穿整格。
        col(7, p['steel_d'])
        col(8, p['steel_hi'])
    return img


def blockstate(bid, directional):
    model = 'unit_operations:block/%s' % bid
    if bid == 'control_panel':
        # 🔴 控制器多一个 formed 属性（LithographyControllerBlock.FORMED）：
        #    变体必须把 facing × formed 的 8 种组合都列全，不能用 facing 兜底键
        #    （否则 formed=true 会落到 missing model）。
        variants = {}
        for name, y in FACINGS:
            for formed in ('false', 'true'):
                entry = {'model': model}
                if y:
                    entry['y'] = y
                variants['facing=%s,formed=%s' % (name, formed)] = entry
        return {'variants': variants}
    if directional:
        variants = {}
        for name, y in FACINGS:
            entry = {'model': model}
            if y:
                entry['y'] = y
            variants['facing=%s' % name] = entry
        return {'variants': variants}
    # 四向对称：只用 "" 兜底键（不带任何显式键）
    return {'variants': {'': {'model': model}}}


def item_model(bid):
    return {'parent': 'unit_operations:block/%s' % bid}


def loot_table(bid):
    return {
        'type': 'minecraft:block',
        'pools': [{
            'rolls': 1,
            'bonus_rolls': 0,
            'entries': [{
                'type': 'minecraft:item',
                'name': 'unit_operations:%s' % bid,
            }],
            'conditions': [{'condition': 'minecraft:survives_explosion'}],
        }],
    }


def write(path, obj, check_only):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + '\n'
    if check_only:
        print('=== %s ===' % os.path.relpath(path, ROOT).replace('\\', '/'))
        print(text)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('wrote %s' % os.path.relpath(path, ROOT).replace('\\', '/'))


def write_text(path, text, check_only):
    """原样写一段已格式化好的文本（不重排缩进）。"""
    if check_only:
        print('=== %s ===' % os.path.relpath(path, ROOT).replace('\\', '/'))
        print(text)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('wrote %s' % os.path.relpath(path, ROOT).replace('\\', '/'))


def write_png(path, image, check_only):
    """写 16×16 PNG；--check 只打印将写出的路径与尺寸。"""
    rel = os.path.relpath(path, ROOT).replace('\\', '/')
    if check_only:
        print('=== %s === %dx%d' % (rel, image.width, image.height))
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path)
    print('wrote %s' % rel)


def main():
    check_only = '--check' in sys.argv
    # --tex-only：只重写 NEW_PARTS 的 16x16 贴图，不动模型 / blockstate /
    # 物品 / 掉落表。贴图清洗波次用；几何真值仍由完整模式维护。
    if '--tex-only' in sys.argv:
        for bid in NEW_PARTS:
            write_png(os.path.join(ASSETS, 'textures', 'block', '%s.png' % bid),
                      make_texture(bid), False)
            for extra in EXTRA_TEXTURES.get(bid, {}).values():
                write_png(os.path.join(ASSETS, 'textures', 'block', '%s.png' % extra),
                          make_texture(extra), False)
        return
    blocks = [(b, False) for b in SYMMETRIC] \
        + [(b, True) for b in DIRECTIONAL] \
        + [(b, False) for b in GAS]
    for bid, directional in blocks:
        bs_path = os.path.join(ASSETS, 'blockstates', '%s.json' % bid)
        write(bs_path, blockstate(bid, directional), check_only)
        write(os.path.join(ASSETS, 'models', 'item', '%s.json' % bid),
              item_model(bid), check_only)
        write(os.path.join(DATA, 'loot_table', 'blocks', '%s.json' % bid),
              loot_table(bid), check_only)

    # 竖炉 4 件：方块模型 + 16×16 贴图（只碰 NEW_PARTS，不动原 13 件）。
    for bid in NEW_PARTS:
        write(os.path.join(ASSETS, 'models', 'block', '%s.json' % bid),
              block_model(bid), check_only)
        write_png(os.path.join(ASSETS, 'textures', 'block', '%s.png' % bid),
                  make_texture(bid), check_only)
        for extra in EXTRA_TEXTURES.get(bid, {}).values():
            write_png(os.path.join(ASSETS, 'textures', 'block', '%s.png' % extra),
                      make_texture(extra), check_only)


if __name__ == '__main__':
    main()
