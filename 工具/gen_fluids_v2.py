#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Redraw the four fluid sheets (coolant + copper sulfate, still/flow).

The user's diagnosis: "the fluid problem is shredded noise + the highlight".
So the two things this generator fixes are:

  1. NOISE -- the old sheets were a flat colour field with 2-px crumbs sprinkled
     on top (measured: detail-blob mean 1.30 px, 5.7 lone pixels per frame, one
     colour covering 96%).  Here the detail is built from LARGE ordered patches
     produced by quantising a smooth deterministic field, so every component is
     a real patch (target blob mean >= 20 px, same league as vanilla water=28).

  2. HIGHLIGHT -- the old sheets had a 1-px white speck (dV +0.20 above its
     surroundings).  Here the brightest tone is only ~0.07 above its neighbour,
     and it covers whole regions, so it reads as a soft diffuse sheen, not a
     plastic-ball specular dot.

The plate is quantised by PERCENTILE, so the coverage of each tone is controlled
directly instead of depending on the field's arbitrary scale.

No Chinese in this file (Windows GBK would SyntaxError).
"""
from __future__ import annotations

import colorsys
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import fluid_anim  # noqa: E402
import fluid_check as fc  # noqa: E402

BLOCK_SRC = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "block")
OUT = os.path.join(ROOT, "预览", "流体重画")

SIZE = 16
KEYS = ("e", "d", "b", "c", "h")   # darkest -> brightest

# 🔸 2026-11-23：气体清单（仅供参考 / 生成顺序与 RAMPS 对照）。
#    用户追加「气体我也想要静止的」之后，install() 对**全部流体**都 static=True，
#    本表不再决定动画与否 —— 保留只为记录哪些 stem 属于气体。
#    注意 "brine" 是 sodium_chloride_solution 的色板别名（液体），不在本表。
GAS_STEMS = frozenset({
    "chlorine", "hydrogen", "oxygen",
    "sulfur_dioxide", "sulfur_trioxide",
    # 2026-12-26 气体线第一批：氮 / 氩 / 二氧化碳 / 氨。
    "nitrogen", "argon", "carbon_dioxide", "ammonia",
    # 2026-12-26 气体线第二批：CO / 水蒸气 / NO / NO2 / HCl / 三氯氢硅 / 硅烷 / 臭氧 / 硫化氢。
    "carbon_monoxide", "steam", "nitric_oxide", "nitrogen_dioxide",
    "hydrogen_chloride", "trichlorosilane", "silane", "ozone", "hydrogen_sulfide",
})

# 2026-12-29 用户口径「所有液体用水换色吧，加上流动」：
#   液体（本文件 layouts 里的 12 只）不再由本文件落静态 PNG —— install() 对液体
#   改调 `工具/gen_liquid_water_recolor.py` 的唯一写口（原版 water_still/water_flow
#   换色 + 32 帧动画 + .mcmeta）。气体继续 static=True（16×16 单帧、无 .mcmeta）。
LIQUID_STEMS = frozenset({
    "coolant", "copper_sulfate_solution", "sodium_chloride_solution",
    "sodium_hydroxide_solution", "sulfuric_acid", "hydrofluoric_acid",
    "phosphoric_acid", "rare_earth_leachate", "rare_earth_filtrate",
    "rare_earth_purified", "molten_salt", "nitric_acid",
})


# --------------------------------------------------------------------------
# palettes -- key order e,d,b,c,h = darkest, dark, body, light, sheen
# --------------------------------------------------------------------------
# Ramp spec per palette: (hue_deg, sat list, value list), key order e,d,b,c,h.
# The value ladder has a FIXED step of 0.085 so that no two neighbouring tones
# differ by more than the highlight rule's 0.10 -- that is what turns "a jarring
# specular dot" into "a soft diffuse sheen".  Saturation falls as value rises
# (dark tones are richer, light tones are softer / milkier), which is how real
# liquids look and dodges the "candy / fluorescent" reading.
#
# 🔴 更正 (2026-10-06) -- 阶梯步长 0.085 -> LADDER_STEP = 0.055
# -----------------------------------------------------------------------
# 沿革（逐字留）：上面这段"0.085 固定步长"是 2026-10-03 定下的，当时的理由
# 只有一条 ——「任何两档的亮度差都不能超过高光判据的 0.10」。本轮用户追加口径
# 「**气体和液体纹理遵从原版液体的**」后，离线实测发现 0.085 让**亮幅**（帧内
# p90-p10 亮度幅）落在 **0.141~0.178**，而原版 water_still 是 **0.117**
# —— 对比高出约 45%。这一步是"整张图内部的反差"，与人眼读到的"脏/躁"直接相关。
#   * 降对比**不能**靠 `fluid_vanilla` 的 ③：③ 把亮度往帧均值收，④ 再吸附回
#     这张色板 —— 两档间隙 0.085 大于 25% 压缩量，像素又粘回原来那档，
#     实测 16 张图亮幅**一位不变**（见 fluid_vanilla.py 模块头"③ 近似惰性"）。
#   * 因此唯一的杠杆就是**色板阶梯本身**：把步长收到 `LADDER_STEP`。
# 0.085 的理由（"不许超 0.10"）在收窄后**只会更强**（0.055 < 0.085 < 0.10），
# 所以这次更正不推翻旧理由，只是把它用得更狠。
#   🔴 中档（下标 2，key 'b'，= 主色）**一位不动** —— 它既是最常出现的那个色，
#      也是 `gen_fluids_mixed_gas.body_rgb()` / `ModFluids.COLOR_*` 的取值锚点。
#   常量本体定义在 `ladder()` 正上方（紧挨唯一的使用点）。
#
# copper sulfate: real CuSO4 is a DEEP blue (cobalt -> indigo when strong), not a
# bright azure.  The GUI tank colour for it is hardcoded #6E8CA0 (H207 S0.31).
# coolant: the GUI tank colour is hardcoded #2FA892 (H170 S0.72 V0.66), so the
# emulsion stays in that hue family.
RAMPS = {
    "cu_deep":     (212.0, [0.84, 0.80, 0.74, 0.66, 0.56], [0.380, 0.465, 0.550, 0.635, 0.720]),
    "cu_indigo":   (222.0, [0.86, 0.82, 0.76, 0.68, 0.58], [0.310, 0.395, 0.480, 0.565, 0.650]),
    "cu_clear":    (205.0, [0.78, 0.74, 0.68, 0.60, 0.50], [0.420, 0.505, 0.590, 0.675, 0.760]),
    "cl_emulsion": (172.0, [0.78, 0.74, 0.70, 0.62, 0.52], [0.400, 0.485, 0.570, 0.655, 0.740]),
    "cl_olive":    (74.0, [0.40, 0.38, 0.35, 0.31, 0.26], [0.250, 0.335, 0.420, 0.505, 0.590]),
    # cl_bright deliberately keeps the OLD sheet's brightness (its brightest tone
    # lands on the old body value 0.78, hue 174 vs the old 175) so the user can
    # keep the familiar look and only take the fragment/highlight fix.
    "cl_bright":   (174.0, [0.70, 0.66, 0.60, 0.52, 0.42], [0.440, 0.525, 0.610, 0.695, 0.780]),
    # --------------------------------------------------------------------
    # Chlor-alkali line (2026-10-03): brine feed + chlorine / hydrogen gas.
    # Colours are anchored on the project 1970s palette (gen_pools.py: MUSTARD
    # #C29B3C, OLIVE #6B7350, OLIVE_DEEP #4E5439, CREAM family) and stay low
    # saturation, per the "no neon, industrial" rule.  Every value ladder keeps
    # the same 0.085 step so the highlight contrast stays under the 0.10 rule.
    #   chlorine -- REAL chlorine is yellow-green (absorbs violet/blue).  Hue 72
    #               sits between MUSTARD (h44) and OLIVE (h72); muted, medium.
    #   brine    -- REAL brine is clear / slightly turbid water.  Pale blue-gray,
    #               low saturation, a touch deeper than hydrogen so it reads as
    #               turbid saline rather than air.  Family: Create grays.
    #   hydrogen -- REAL hydrogen is colourless.  Rendered as the palest haze:
    #               near-achromatic cool-white (S <= 0.075), the "very faint cool
    #               tint" the task allows, so it stays visible without a hue.
    "chlorine":    ( 72.0, [0.44, 0.40, 0.36, 0.31, 0.25], [0.400, 0.485, 0.570, 0.655, 0.740]),
    "brine":       (205.0, [0.18, 0.16, 0.13, 0.10, 0.075], [0.470, 0.555, 0.640, 0.725, 0.810]),
    "hydrogen":    (188.0, [0.075, 0.065, 0.055, 0.045, 0.035], [0.600, 0.685, 0.770, 0.855, 0.940]),
    # oxygen (2026-10-03) -- REAL oxygen is colourless like hydrogen, but two
    # near-white gases in adjacent pipes must still be told apart.  Split on BOTH
    # axes at once: hue 218 (decidedly blue) vs hydrogen 188 (cyan-white), and the
    # whole value ladder sits ~0.10 lower (0.50..0.84 vs 0.60..0.94) so oxygen
    # reads as "the darker, bluer haze".  Saturation stays low (<= 0.20) and is
    # anchored on real liquid-oxygen pale blue -- a small, documented physical
    # compromise, not a literal colour.  Same 0.085 value step => highlight rule OK.
    "oxygen":      (218.0, [0.200, 0.175, 0.150, 0.120, 0.090], [0.500, 0.585, 0.670, 0.755, 0.840]),
    # sodium hydroxide solution (2026-10-03 chlor-alkali line) -- REAL NaOH(aq) is
    # colourless.  The palette key is "lye" (an industry word kept OUT of the
    # in-game name on purpose: the fluid id / display name use the full chemical
    # name "sodium_hydroxide_solution").  A very faint cool green (hue 150, S <=
    # 0.16) keeps it distinguishable from the equally pale brine (hue 205) and the
    # near-white gases without pretending to be a real colour.  Same 0.085 value
    # step, so the highlight-contrast rule still holds.
    "lye":         (150.0, [0.160, 0.145, 0.125, 0.100, 0.075], [0.440, 0.525, 0.610, 0.695, 0.780]),
    # --------------------------------------------------------------------
    # 30-A chemistry bridge (2026-11-22): 3 acids + 2 sulfur gases.
    # 🔴 body value == 工具/phase30a_design.json 的 "color"（低饱和淡色：
    #    #C9D6A8 / #A8D6C9 / #D6C9A8 / #D6D0A8 / #D6D6D6）。
    #    These are all V=0.839, S=0.215 (SO3 is neutral S=0) -- the design
    #    colour is the body tone, so vals[2]=0.839 / sats[2]=0.215 reproduces
    #    it exactly through hsv_to_rgb.  The ladder keeps the usual 0.045 step.
    # --------------------------------------------------------------------
    "acid_sulfuric":   ( 77.0, [0.265, 0.245, 0.215, 0.190, 0.165], [0.749, 0.794, 0.839, 0.884, 0.929]),
    "acid_hf":         (163.0, [0.265, 0.245, 0.215, 0.190, 0.165], [0.749, 0.794, 0.839, 0.884, 0.929]),
    "acid_phosphoric": ( 43.0, [0.265, 0.245, 0.215, 0.190, 0.165], [0.749, 0.794, 0.839, 0.884, 0.929]),
    "gas_so2":         ( 52.0, [0.265, 0.245, 0.215, 0.190, 0.165], [0.749, 0.794, 0.839, 0.884, 0.929]),
    "gas_so3":         (  0.0, [0.000, 0.000, 0.000, 0.000, 0.000], [0.749, 0.794, 0.839, 0.884, 0.929]),
    # --------------------------------------------------------------------
    # 2026-12-26 气体线第一批（预览/气体线-20261226/design_data.py SPECIES.color）：
    #   氮气 #B8C4D0 / 氩气 #B69CFF / 二氧化碳 #9A9A9A / 氨 #9FD0B8。
    #   body（下标 2）逐位等于设计色；阶梯仍由 LADDER_STEP 收拢。
    #   argon 的设计色 V=1.0，最亮两档会顶到 1.045/1.09 ⇒ build_palettes 里统一钳到 255。
    # --------------------------------------------------------------------
    "gas_n2":          (210.0,   [0.1450, 0.1300, 0.1154, 0.1000, 0.0850], [0.7257, 0.7707, 0.8157, 0.8607, 0.9057]),
    "gas_ar":          (255.758, [0.4180, 0.4030, 0.3882, 0.3730, 0.3580], [0.9100, 0.9550, 1.0000, 1.0450, 1.0900]),
    "gas_co2":         (  0.0,   [0.0000, 0.0000, 0.0000, 0.0000, 0.0000], [0.5139, 0.5589, 0.6039, 0.6489, 0.6939]),
    "gas_nh3":         (150.612, [0.2656, 0.2506, 0.2356, 0.2156, 0.1956], [0.7257, 0.7707, 0.8157, 0.8607, 0.9057]),
    # --------------------------------------------------------------------
    # 2026-12-26 气体线第二批（design_data.py SPECIES.color，body 逐位等于设计色）：
    #   一氧化碳 #D0B48C / 水蒸气 #E2E8EE / 一氧化氮 #B7B0D6 / 二氧化氮 #C8703E /
    #   氯化氢 #D6CFA0 / 三氯氢硅 #C4A6C9 / 硅烷 #7FC4C8 / 臭氧 #6FA8E0 / 硫化氢 #C7C08A；
    #   外加液体硝酸 #D9C49A（不是气体，有 block + bucket，照既有多酸口径）。
    #   steam / o3 的最亮两档会到 >1 ⇒ build_palettes 统一钳回 0..255。
    # --------------------------------------------------------------------
    #   （第二批 10 个色板用「等饱和」阶梯：liquid_frames 的明暗压缩后仍保证
    #    body 档是全图出现最多的颜色 —— still / flow 的主色都逐位等于设计色。）
    "gas_c_mono":      ( 35.29412, [0.3269, 0.3269, 0.3269, 0.3269, 0.3269], [0.7257, 0.7707, 0.8157, 0.8607, 0.9057]),
    "gas_steam":       (210.00000, [0.0504, 0.0504, 0.0504, 0.0504, 0.0504], [0.8433, 0.8883, 0.9333, 0.9783, 1.0233]),
    "gas_no":          (251.05263, [0.1776, 0.1776, 0.1776, 0.1776, 0.1776], [0.7492, 0.7942, 0.8392, 0.8842, 0.9292]),
    "gas_no2":         ( 21.73913, [0.6900, 0.6900, 0.6900, 0.6900, 0.6900], [0.6943, 0.7393, 0.7843, 0.8293, 0.8743]),
    "gas_hcl":         ( 52.22222, [0.2523, 0.2523, 0.2523, 0.2523, 0.2523], [0.7492, 0.7942, 0.8392, 0.8842, 0.9292]),
    "gas_tcs":         (291.42857, [0.1741, 0.1741, 0.1741, 0.1741, 0.1741], [0.6982, 0.7432, 0.7882, 0.8332, 0.8782]),
    "gas_silane":      (183.28767, [0.3650, 0.3650, 0.3650, 0.3650, 0.3650], [0.6943, 0.7393, 0.7843, 0.8293, 0.8743]),
    "gas_o3":          (209.73451, [0.5045, 0.5045, 0.5045, 0.5045, 0.5045], [0.7884, 0.8334, 0.8784, 0.9234, 0.9684]),
    "gas_h2s":         ( 53.11475, [0.3065, 0.3065, 0.3065, 0.3065, 0.3065], [0.6904, 0.7354, 0.7804, 0.8254, 0.8704]),
    "acid_nitric":     ( 40.00000, [0.2903, 0.2903, 0.2903, 0.2903, 0.2903], [0.7610, 0.8060, 0.8510, 0.8960, 0.9410]),
    # --------------------------------------------------------------------
    # 稀土 3a-1 压滤机（2026-11-23；2026-12-28 稀土前端重做：浆料 → 稀土浸出液）。
    #   浸出液 = 浑褐绿（酸性浸出液带少量未溶物；hue 38、S 0.30、V 0.40 的工业脏色）。
    #   滤液 = 淡琥珀（清但带色；hue 45、S 0.20、V 0.64，比浸出液亮一档）。
    #   两者都是溶液（有 block + bucket），走与酸液相同的 field / coverage。
    #   与 near-white 规则：两者的 body V 都 ≤ 0.64，最亮档也只有 0.64 + 2*0.045 ≈ 0.73，
    #   L 远低于 0.85 ⇒ 整张图 near-white 为 0。
    # --------------------------------------------------------------------
    "re_leachate": ( 38.0, [0.340, 0.320, 0.300, 0.270, 0.235], [0.355, 0.375, 0.395, 0.415, 0.435]),
    "re_filtrate": ( 45.0, [0.240, 0.220, 0.200, 0.170, 0.140], [0.555, 0.575, 0.595, 0.615, 0.635]),
    # 稀土 3a-2 净化液（2026-11-23）：滤液 + NaOH 除铁后的清液。
    #   很淡的冷绿（hue 160、S 0.16、V 0.60），与琥珀色滤液、灰绿浆料都分得开。
    "re_purified": (160.0, [0.210, 0.190, 0.160, 0.135, 0.110], [0.555, 0.575, 0.595, 0.615, 0.635]),
    # 3c-1 熔盐电解液（2026-11-23）：现实熔盐无色 / 高温发暖光。
    #   取低饱和暖琥珀（hue 32、S 0.22、V 0.66），与硫酸铜蓝 / 稀土滤液琥珀分开；
    #   最亮档 0.66+0.09=0.75 ⇒ 近白 0。
    "molten_salt": (32.0, [0.250, 0.235, 0.220, 0.195, 0.170], [0.615, 0.635, 0.655, 0.675, 0.695]),
}


# 🔴 更正 (2026-10-06)：5 档阶梯的步长 —— 理由与沿革见上方 RAMPS 头注释里的
# "更正"块；这里只放常量本体（唯一使用点就在正下方的 ladder()）。
# 🔸 2026-11-21：0.055 -> 0.045。用户本轮原话「我不太想让流体特别晃」；
#    自测第 90 组的帧间差（每像素最大通道差均值）与色阶步长成正比 ——
#    0.055 时 still 是 5.9~6.7（阈值 5.5），0.045 实测回到 5.0 左右。
#    中档（主色）仍然**逐位不动**；只把上下两档往中档再收一点。
LADDER_STEP = 0.045


def ladder(vals):
    """把 RAMPS 里写的 value 阶梯，以**中档**（下标 2 = key 'b' = 主色）为锚，
    重铺成步长 `LADDER_STEP`。

    🔴 `vals[2]`（主色亮度）**逐位不动**；只把上下两档往中档收拢。
    这样 `ModFluids.COLOR_*` / `gen_fluids_mixed_gas.body_rgb()` 取的锚色不变，
    而整张图的反差被收到原版水那一档（见文件头"更正"块）。
    """
    return [vals[2] + (i - 2) * LADDER_STEP for i in range(len(vals))]


def build_palettes():
    out = {}
    for name, (hue, sats, vals) in RAMPS.items():
        pal = {}
        for k, s, v in zip(KEYS, sats, ladder(vals)):
            r, g, b = colorsys.hsv_to_rgb(hue / 360.0, s, v)
            # 🔸 2026-12-26：设计色带 V=1.0 的气体（氩气 #B69CFF）在梯子最亮两档会
            #    算到 >1 的通道值；统一钳回 0..255（既有色板全在范围内，不受影响）。
            pal[k] = (min(255, max(0, round(r * 255))),
                      min(255, max(0, round(g * 255))),
                      min(255, max(0, round(b * 255))))
        out[name] = pal
    return out


PALETTES = build_palettes()

# coverage per tone (e,d,b,c,h); b is the "base" the animation fills with.
# The extreme tones are kept rare so the surface reads as one liquid with soft
# mottling rather than as camouflage.
# 🔸 2026-11-21：极端色从 7%/8% 提到 8%，中间档从 46%/40% 收到 44%。
#    这是候选 F4 的实测落点：still blob 10.5~12.8（>=10）、base 0.55~0.62
#    （<=0.65），既保住"细纹理"的观感，又不触发流体判据的碎片化/平板化两条红。
COVER_STILL = (0.080, 0.200, 0.440, 0.200, 0.080)
COVER_FLOW = (0.080, 0.200, 0.440, 0.200, 0.080)


# --------------------------------------------------------------------------
# deterministic smooth fields -- no randomness, no hash scatter
# --------------------------------------------------------------------------
# 🔸 沿革（2026-11-21）：用户看 3x3 平铺后原话
#    「流体哪里还是有点脏，我觉得是噪点的问题」+「我觉得 f 好一点呢」。
#    旧 `field_still` 是**三条低频正弦**，每 16 px 重复同一朵菱形花；
#    新的 = 五条不同方向/频率的正弦（整数周期，仍无缝）⇒ 斑块更大更不规则，
#    但它仍是**细纹理**，不是单朵菱形。判据侧 `fluid_check` 的 R2/R4 由
#    `COVER_*` 的极端色覆盖兜住（见下），同时候选 F4 实测 8/8 全绿。
def field_still(x, y):
    """Fine, multi-directional field: integer cycles only, so it tiles at 16 px.
    No randomness anywhere."""
    X, Y = x / 16.0, y / 16.0
    u = 0.0
    u += 0.80 * math.sin(2 * math.pi * (1.0 * X + 2.0 * Y) + 0.70)
    u += 0.65 * math.cos(2 * math.pi * (1.0 * X - 1.0 * Y) - 1.10)
    u += 0.50 * math.sin(2 * math.pi * (2.0 * X + 1.0 * Y) + 2.20)
    u += 0.40 * math.cos(2 * math.pi * (1.0 * X - 2.0 * Y) + 0.30)
    u += 0.30 * math.sin(2 * math.pi * (3.0 * X + 2.0 * Y) - 0.90)
    return u


def field_flow(x, y):
    """Vertical-biased field (vanilla water_flow is vertical, not horizontal)."""
    X, Y = x / 16.0, y / 16.0
    u = 0.0
    u += 1.15 * math.cos(2 * math.pi * (2.0 * X) + 0.20)      # vertical bands
    u += 0.50 * math.sin(2 * math.pi * (2.0 * X + 1.0 * Y) + 1.00)
    u += 0.30 * math.cos(2 * math.pi * (3.0 * X - 1.0 * Y) + 2.00)
    return u


def plate(field, cover):
    """Quantise the field by percentile into a 16x16 grid of colour keys."""
    vals = [(field(x, y), x, y) for y in range(SIZE) for x in range(SIZE)]
    order = sorted(vals, key=lambda t: t[0])
    n = len(order)
    thresholds = []
    acc = 0.0
    for frac in cover[:-1]:
        acc += frac
        thresholds.append(order[min(n - 1, int(round(acc * n)))][0])
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            v = field(x, y)
            k = 0
            while k < len(thresholds) and v > thresholds[k]:
                k += 1
            row.append(KEYS[k])
        rows.append("".join(row))
    return rows


def palette_rgba(pal):
    out = {}
    for k, c in pal.items():
        out[k] = (c[0], c[1], c[2], 255)
    return out


# --------------------------------------------------------------------------
# previews
# --------------------------------------------------------------------------
def zoom_frame(sheet, f, factor):
    return sheet.crop((0, f * SIZE, SIZE, f * SIZE + SIZE)).resize(
        (SIZE * factor, SIZE * factor), Image.NEAREST)


def tile(sheet, f, cells, factor):
    one = sheet.crop((0, f * SIZE, SIZE, f * SIZE + SIZE))
    grid = Image.new("RGBA", (SIZE * cells, SIZE * cells))
    for j in range(cells):
        for i in range(cells):
            grid.paste(one, (i * SIZE, j * SIZE))
    return grid.resize((SIZE * cells * factor, SIZE * cells * factor), Image.NEAREST)


def gauge(sheet, f, w=6, h=13, factor=8):
    """A vertical column of the fluid inside a metal gauge frame."""
    one = sheet.crop((0, f * SIZE, SIZE, f * SIZE + SIZE))
    body = Image.new("RGBA", (SIZE * h, SIZE * h))
    for j in range(h):
        for i in range(h):
            body.paste(one, (i * SIZE, j * SIZE))
    body = body.crop((0, 0, SIZE * w, SIZE * h))
    frame = Image.new("RGBA", (SIZE * w + 8, SIZE * h + 8), (0xA8, 0xA2, 0x92, 255))
    frame.paste(body, (4, 4))
    for x in range(frame.width):
        frame.putpixel((x, 0), (0x26, 0x23, 0x1F, 255))
        frame.putpixel((x, frame.height - 1), (0x26, 0x23, 0x1F, 255))
    for y in range(frame.height):
        frame.putpixel((0, y), (0x26, 0x23, 0x1F, 255))
        frame.putpixel((frame.width - 1, y), (0x26, 0x23, 0x1F, 255))
    return frame.resize((frame.width * factor, frame.height * factor), Image.NEAREST)


# --------------------------------------------------------------------------
def bucket(sheet, f, factor=6):
    """A 20x16 mock bucket: metal rim, fluid body, same-species dark outline."""
    one = sheet.crop((0, f * SIZE, SIZE, f * SIZE + SIZE))
    w, h = 20, 16
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    rim = (0xA8, 0xA2, 0x92, 255)
    rim_d = (0x7C, 0x77, 0x68, 255)
    out = (0x26, 0x23, 0x1F, 255)
    for y in range(2, 16):
        for x in range(2, 18):
            if y >= 5:
                c = one.getpixel(((x - 2) % SIZE, (y - 5) % SIZE))
                px[x, y] = c
            else:
                px[x, y] = rim
    for x in range(1, 19):
        px[x, 1] = out
        px[x, 15] = out
    for y in range(1, 16):
        px[1, y] = out
        px[18, y] = out
    for x in range(2, 18):
        px[x, 4] = rim_d
    return im.resize((w * factor, h * factor), Image.NEAREST)


def build(name, palette_key, install=False, target=None):
    pal = palette_rgba(PALETTES[palette_key])
    rows_still = plate(field_still, COVER_STILL)
    rows_flow = plate(field_flow, COVER_FLOW)
    if target:
        fluid_anim.save_fluid_animation(target, name + "_still", rows_still, pal,
                                        fluid_anim.DY_STILL, flow=False)
        fluid_anim.save_fluid_animation(target, name + "_flow", rows_flow, pal,
                                        fluid_anim.DY_FLOW, flow=True)
        return None, None
    tmp = os.path.join(OUT, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    p_still, st = fluid_anim.save_fluid_animation(tmp, name + "_still", rows_still, pal,
                                                  fluid_anim.DY_STILL, flow=False)
    p_flow, sf = fluid_anim.save_fluid_animation(tmp, name + "_flow", rows_flow, pal,
                                                 fluid_anim.DY_FLOW, flow=True)
    return (p_still, p_flow), (st, sf)


def install(pairs):
    """Write chosen variants to the canonical src/ file names.

    pairs: list of (canonical_stem, palette_key), e.g.
           ("coolant", "cl_emulsion")

    🔴 2026-12-29 用户口径「所有液体用水换色吧，加上流动」：
       液体（LIQUID_STEMS，12 只）不再落本文件的静态色板 PNG —— 改调
       `工具/gen_liquid_water_recolor.py` 的唯一写口（原版 water_still/water_flow
       换色 + 32 帧动画 + `.png.mcmeta`）。重跑 `--install` 不会把液体覆盖回
       16×16 静态。气体（GAS_STEMS）保持 2026-11-23 口径：`static=True`
       ⇒ 16×16 单帧、无 `.mcmeta`。旧别名 "brine" 归一到 "sodium_chloride_solution"。
    """
    layouts = {
        "coolant": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "copper_sulfate_solution": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        # chlor-alkali line: same proven field/coverage, new palette (the field
        # layout is palette-independent, so these pass the same art checks).
        #
        # 🔴 更正 (2026-10-06)：补上规范键 "sodium_chloride_solution"
        # ------------------------------------------------------------------
        # 沿革（逐字留）：这一条**原写作** `"brine": (field_still, field_flow,
        # COVER_STILL, COVER_FLOW),` —— 用的是**色板名**当 layout 键。但
        # `install()` 把这个键**同时当输出文件名 stem**用（`stem + "_still"`），
        # 于是 `--install brine=brine` 只会落 `brine_still.png`，
        # **永远落不出** `src/.../sodium_chloride_solution_still.png`。
        # 实测：`--install ... sodium_chloride_solution=brine` 在这里 KeyError
        # （本轮重跑时第一次就撞上）。补上规范键，内容与原 "brine" 条**逐字相同**
        # （同 field、同 coverage —— 字段布局与色板无关，所以这条不会改变画面）。
        # "brine" 保留为别名，免得外部老调用断掉。
        "sodium_chloride_solution": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "brine": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "chlorine": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "hydrogen": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        # oxygen (2026-10-03) -- same proven field/coverage as hydrogen; only the
        # palette key differs (see RAMPS["oxygen"]), so it passes the same checks.
        "oxygen": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        # sodium hydroxide solution (2026-10-03) -- palette key is "lye"; the
        # canonical stem is the chemical name "sodium_hydroxide_solution".
        "sodium_hydroxide_solution": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        # 30-A chemistry bridge (2026-11-22): 3 acids (block + bucket) and
        # 2 sulfur gases (no block).  Same field/coverage as the rest.
        "sulfuric_acid": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "hydrofluoric_acid": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "phosphoric_acid": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "sulfur_dioxide": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "sulfur_trioxide": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        # 2026-12-26 气体线第一批：氮 / 氩 / 二氧化碳 / 氨（同一 field/coverage）。
        "nitrogen": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "argon": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "carbon_dioxide": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "ammonia": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        # 2026-12-26 气体线第二批：9 种新气体 + 硝酸液体（同一 field/coverage）。
        "carbon_monoxide": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "steam": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "nitric_oxide": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "nitrogen_dioxide": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "hydrogen_chloride": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "trichlorosilane": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "silane": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "ozone": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "hydrogen_sulfide": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "nitric_acid": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        # 稀土 3a-1 压滤机（2026-11-23；2026-12-28 浆料 → 稀土浸出液）：浸出液 / 滤液，同为溶液走同一 field。
        "rare_earth_leachate": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "rare_earth_filtrate": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "rare_earth_purified": (field_still, field_flow, COVER_STILL, COVER_FLOW),
        "molten_salt": (field_still, field_flow, COVER_STILL, COVER_FLOW),
    }
    import gen_liquid_water_recolor as recolor
    for stem, pkey in pairs:
        if stem == "brine":
            stem = "sodium_chloride_solution"   # 旧色板别名 -> 规范液体 stem
        if stem in LIQUID_STEMS:
            print("install %s <- %s (liquid: water recolor animation)" % (stem, pkey))
            recolor.write_liquid(stem, verbose=True)
            continue
        fs, ff, cs, cf = layouts[stem]
        pal = palette_rgba(PALETTES[pkey])
        rows_s = plate(fs, cs)
        rows_f = plate(ff, cf)
        # 🔴 气体保持 2026-11-23 口径：16×16 单帧、无 .mcmeta（液体已改走 recolor）。
        static = True
        print("install %s <- %s (gas static)" % (stem, pkey))
        fluid_anim.save_fluid_animation(BLOCK_SRC, stem + "_still", rows_s, pal,
                                        fluid_anim.DY_STILL, flow=False, static=static)
        fluid_anim.save_fluid_animation(BLOCK_SRC, stem + "_flow", rows_f, pal,
                                        fluid_anim.DY_FLOW, flow=True, static=static)
        a = open(os.path.join(BLOCK_SRC, stem + "_still.png"), "rb").read()
        b = open(os.path.join(BLOCK_SRC, stem + "_flow.png"), "rb").read()
        assert a != b, "%s still/flow are byte-identical" % stem
        print("  still != flow bytes: OK (%d / %d bytes)" % (len(a), len(b)))


def main():
    if "--install" in sys.argv:
        pairs = [a.split("=") for a in sys.argv[sys.argv.index("--install") + 1:]]
        install(pairs)
        return
    os.makedirs(OUT, exist_ok=True)
    jobs = [
        ("copper_sulfate_solution", [("cu_deep", "A_deep"), ("cu_indigo", "B_indigo"),
                                     ("cu_clear", "C_clear")]),
        ("coolant", [("cl_emulsion", "A_emulsion"), ("cl_olive", "B_olive"),
                     ("cl_bright", "C_bright")]),
    ]
    for stem, variants in jobs:
        for pkey, tag in variants:
            name = "%s_%s" % (stem, tag)
            paths, stats = build(name, pkey)
            print("-- %s  (still diff %d~%d / flow diff %d~%d)"
                  % (name, stats[0]["min"], stats[0]["max"], stats[1]["min"], stats[1]["max"]))
            for p, kind in ((paths[0], "still"), (paths[1], "flow")):
                img = Image.open(p).convert("RGBA")
                ok, m = fc.check_file(p, "%s %s" % (name, kind))
                zoom_frame(img, 0, 16).save(os.path.join(OUT, "%s_%s_f0_16x.png" % (name, kind)))
                zoom_frame(img, 10, 16).save(os.path.join(OUT, "%s_%s_f10_16x.png" % (name, kind)))
                tile(img, 0, 3, 3).save(os.path.join(OUT, "%s_%s_tile.png" % (name, kind)))
                gauge(img, 0).save(os.path.join(OUT, "%s_%s_gauge.png" % (name, kind)))
                if kind == "still":
                    bucket(img, 0).save(os.path.join(OUT, "%s_bucket.png" % name))
    print("previews ->", OUT)


if __name__ == "__main__":
    main()
