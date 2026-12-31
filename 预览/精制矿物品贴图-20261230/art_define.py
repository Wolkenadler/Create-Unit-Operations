# -*- coding: utf-8 -*-
"""精制矿物品贴图重画候选 · 像素美术定义与量测（独立预览脚本，只写本预览目录）。

本文件只是“预览候选”的绘制真值：
  - 不导入、不改写 `工具/gen_ore_samples.py`，不写 src / 旧预览；
  - A 风格（主推）：精矿块 + 伴粒（2 块，暗轮廓 + 大片亮面 + 强调色高光带/脉带/层理）；
  - B 风格（备选）：整块晶面版（1 块，钴带缺口与脉带、辉钼矿在块内做层理）；
  - 待拍板示意（pending_optional）：refined_cassiterite / refined_galena 同套 A 风格样张，
    默认不计入 candidates/，是否实装由用户拍板。
颜色阶（8 阶）：o 暗轮廓 → d 深暗 → k 暗面 → b 底调 → l 亮面 → h 高光 → a 强调中间调 / c 强调亮调。
"""
import io
from collections import Counter, deque
from PIL import Image

TONES = ("o", "d", "k", "b", "l", "h", "a", "c")
TONE_ROLE = {
    "o": "暗轮廓", "d": "深暗", "k": "暗面", "b": "底调",
    "l": "亮面", "h": "高光", "a": "强调中间调", "c": "强调亮调/高光带",
}
CHAR2TONE = {c: i for i, c in enumerate(TONES)}

# ── 物品 ────────────────────────────────────────────────────────────────
ITEMS = [
    {
        "id": "refined_nickel", "zh": "精制镍矿", "en": "Refined Nickel",
        "hue": "镍灰绿", "hue_bg": "#e4ede0", "hue_fg": "#37533f",
        "tag": "灰绿 · 阶梯切角 · 青绿高光带",
        "feature_A": "阶梯切角主块 + 右下小伴粒；顶面 2px 青绿高光带，正面左亮右暗，1px 深墨绿轮廓。",
        "feature_B": "去掉伴粒的整块切角版：11×11 主块，保留斜向青绿高光带与左侧亮面。",
        "why_A": "主块 + 伴粒共 2 块，16×16 下是“一块精镍矿 + 一颗伴粒”；灰绿底 + 青绿高光带与镍粒/镍锭同族。",
        "why_B": "只留整块，轮廓更干净、1× 下更像单块精矿；若觉得伴粒仍有“碎”感可选 B。",
    },
    {
        "id": "refined_wolframite", "zh": "精制钨锰铁矿", "en": "Refined Wolframite",
        "hue": "深棕", "hue_bg": "#ede1d3", "hue_fg": "#6b4525",
        "tag": "深棕 · 高柱棱柱 · 琥珀高光带",
        "feature_A": "上窄下宽的高柱状主块（约 11×13）+ 右下小伴块；顶面琥珀色高光带，左侧亮棱柱面，右侧深棕暗面；6 件里最深、最重。",
        "feature_B": "单根完整高柱矿块（无伴块），保留琥珀高光带、亮棱柱面与深棕暗面。",
        "why_A": "高柱轮廓和琥珀高光把“钨锰铁矿”与锡石的暖棕、锰矿的灰褐区分开；深棕近黑，6 件里明度最低。",
        "why_B": "整根柱状矿块，更像一块完整的钨锰铁精矿块。",
    },
    {
        "id": "refined_ilmenite", "zh": "精制钛铁矿", "en": "Refined Ilmenite",
        "hue": "冷钢灰", "hue_bg": "#e3e8ed", "hue_fg": "#3d5066",
        "tag": "冷钢灰 · 六边厚板 · 冰灰高光带",
        "feature_A": "六边厚板主块（12×10）+ 右侧小片；顶面冷蓝灰高光带，正面左上亮灰、右侧 3px 深钢灰暗面。",
        "feature_B": "去掉右侧小片的完整六边厚板，保留冰灰高光带与左侧亮面。",
        "why_A": "中性冷钢灰（低彩度蓝灰）+ 六边板状轮廓，在 6 件里是最“冷、硬”的一块；比辉钼矿更暗、更中性。",
        "why_B": "整块六边厚板，更像一块切面的钛铁精矿。",
    },
    {
        "id": "refined_manganese", "zh": "精制锰矿", "en": "Refined Manganese",
        "hue": "暗灰褐", "hue_bg": "#eae5dd", "hue_fg": "#5a4a38",
        "tag": "暗灰褐 · 哑光钝角块 · 右缘崩口",
        "feature_A": "钝角主块（右缘 1px 崩口）+ 右下伴块；顶面低饱和浅灰褐、正面暗灰褐；不使用高亮带，哑光低彩度。",
        "feature_B": "整块钝角矿块（保留右缘崩口），同样哑光低彩度。",
        "why_A": "6 件里唯一不靠高光带、靠“哑光灰褐 + 多阶明暗”立住的矿块；与高光更亮的精制金属粒形成材质对比。",
        "why_B": "整块哑光块，轮廓干净、暗灰褐辨识度高。",
    },
    {
        "id": "refined_cobalt", "zh": "精制钴矿", "en": "Refined Cobalt",
        "hue": "玫瑰灰", "hue_bg": "#f0e2e6", "hue_fg": "#7d4456",
        "tag": "玫瑰灰 · 右缘缺口 · 斜向玫瑰脉带",
        "feature_A": "方块主块（右缘 2×2 缺口）+ 左下伴粒；正面斜向 2px 玫瑰色脉带（亮粉 c + 暗红 a 下缘），暗面偏紫红。",
        "feature_B": "整块缺口方块 + 同一条斜向玫瑰色脉带；1 块、脉带完整贯穿正面。",
        "why_A": "玫瑰灰主色 + 紫红暗面 + 斜向玫瑰脉带，是 6 件里唯一有“矿脉”的；与钴粒/钴锭的玫瑰色呼应。",
        "why_B": "整块版脉带更完整，玫瑰灰块感更集中。",
    },
    {
        "id": "refined_molybdenite", "zh": "精制辉钼矿", "en": "Refined Molybdenite",
        "hue": "蓝灰", "hue_bg": "#dfe8f4", "hue_fg": "#2d4d74",
        "tag": "蓝灰 · 层状解理 · 银蓝高光带",
        "feature_A": "两层错位叠板（上板 11×6 + 下板 11×7，下板右移 1px）；两层顶面各一条银蓝高光带（c），层间用暗边分开，做辉钼矿的层状解理。",
        "feature_B": "单块厚板（12×12）；正面两条水平暗色层理带（d），顶面银蓝高光带；把层状做进块内。",
        "why_A": "蓝灰是 6 件里最蓝、最亮的一件；两层错位叠板一眼区别于钛铁的六边板与其它单块。",
        "why_B": "整块 + 内嵌层理带，像一块带解理纹的辉钼矿精矿块。",
    },
]

# ── 8 阶色板（暗 → 亮；亮端全部 ≤ 236，远离近白线）────────────────────
PALETTES = {
    "refined_nickel": [(28, 38, 34), (44, 58, 50), (66, 84, 72), (94, 114, 98),
                       (128, 148, 126), (166, 184, 154), (112, 136, 104), (192, 208, 174)],
    "refined_wolframite": [(22, 15, 11), (40, 27, 19), (62, 42, 28), (88, 60, 38),
                           (116, 82, 50), (150, 112, 66), (110, 58, 30), (186, 144, 86)],
    "refined_ilmenite": [(20, 24, 28), (34, 40, 46), (54, 62, 72), (78, 88, 100),
                         (108, 118, 130), (140, 150, 162), (72, 90, 102), (172, 182, 192)],
    "refined_manganese": [(24, 21, 19), (42, 37, 33), (62, 54, 46), (84, 74, 62),
                          (108, 96, 80), (132, 118, 98), (94, 76, 56), (152, 136, 112)],
    "refined_cobalt": [(38, 24, 32), (62, 38, 52), (92, 58, 76), (120, 86, 104),
                       (148, 112, 130), (176, 142, 158), (150, 78, 100), (206, 168, 182)],
    "refined_molybdenite": [(20, 26, 42), (36, 48, 74), (56, 76, 108), (82, 106, 142),
                            (112, 138, 176), (148, 174, 210), (74, 108, 146), (184, 208, 236)],
    # 待拍板示意（沿用原色系方向，调成同口径 8 阶）
    "refined_cassiterite": [(28, 18, 12), (48, 32, 20), (74, 50, 30), (104, 72, 44),
                            (134, 98, 62), (166, 126, 82), (120, 74, 38), (196, 156, 104)],
    "refined_galena": [(30, 36, 46), (52, 62, 78), (76, 88, 108), (102, 116, 140),
                       (132, 146, 170), (164, 178, 200), (88, 108, 130), (198, 210, 226)],
}


def R(y, x, *parts):
    """run 定义：R(行, 起始列, "字符串" | (字符, 次数), ...)，后画的覆盖先画的。"""
    s = ""
    for p in parts:
        s += p[0] * p[1] if isinstance(p, tuple) else p
    return (y, x, s)


# ── 主推 A：精矿块 + 伴粒 ──────────────────────────────────────────────
A_RUNS = {
    "refined_nickel": [
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("c", 4), ("h", 2), "o", "o"),
        R(4, 2, "o", "h", ("c", 3), ("h", 4), "k", "o"),
        R(5, 2, "o", ("h", 2), ("c", 2), ("h", 3), ("k", 2), "o"),
        R(6, 2, "o", ("l", 4), ("b", 3), ("k", 2), "o"),
        R(7, 2, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(8, 2, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(9, 2, "o", ("l", 2), ("b", 5), ("k", 2), "o"),
        R(10, 2, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 4, "o", "o", ("b", 3), ("k", 2), "d", "o"),
        R(12, 6, ("o", 6)),
        # 伴粒（前侧右下）
        R(9, 12, ("o", 3)),
        R(10, 10, "o", ("h", 2), "l", "o"),
        R(11, 9, "o", "h", ("l", 2), "b", "o"),
        R(12, 9, "o", ("l", 2), "b", "k", "o"),
        R(13, 10, "o", ("b", 2), "k", "o"),
        R(14, 11, ("o", 3)),
    ],
    "refined_wolframite": [
        R(1, 5, ("o", 5)),
        R(2, 4, "o", "h", ("c", 3), "l", "o"),
        R(3, 3, "o", "h", ("c", 3), "h", ("l", 2), "o"),
        R(4, 3, "o", "h", "h", ("c", 2), "h", "l", "b", "o"),
        R(5, 3, "o", ("h", 3), ("l", 2), "b", "k", "o"),
        R(6, 2, "o", ("h", 3), ("l", 2), ("b", 2), ("k", 2), "o"),
        R(7, 2, "o", ("h", 3), ("l", 2), ("b", 2), ("k", 2), "o"),
        R(8, 2, "o", ("h", 2), ("l", 3), ("b", 2), ("k", 2), "o"),
        R(9, 2, "o", ("h", 2), ("l", 2), ("b", 3), ("k", 2), "o"),
        R(10, 2, "o", "h", ("l", 3), ("b", 2), ("k", 3), "o"),
        R(11, 2, "o", ("l", 2), ("b", 3), ("k", 2), ("d", 2), "o"),
        R(12, 3, "o", "o", ("b", 3), ("k", 2), ("d", 2), "o"),
        R(13, 5, ("o", 7)),
        # 伴块（底部右侧）
        R(10, 12, ("o", 3)),
        R(11, 10, "o", "h", ("l", 2), "o"),
        R(12, 9, "o", "h", "l", "b", "k", "o"),
        R(13, 10, "o", ("b", 2), "k", "o"),
        R(14, 11, ("o", 3)),
    ],
    "refined_ilmenite": [
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("c", 4), ("h", 2), "o", "o"),
        R(4, 2, "o", "h", ("c", 3), ("h", 4), ("k", 2), "o"),
        R(5, 2, "o", ("h", 2), ("c", 2), ("h", 4), ("k", 2), "o"),
        R(6, 2, "o", ("l", 4), ("b", 3), ("k", 3), "o"),
        R(7, 2, "o", ("l", 3), ("b", 4), ("k", 3), "o"),
        R(8, 2, "o", ("l", 2), ("b", 5), ("k", 3), "o"),
        R(9, 3, "o", "l", ("b", 4), ("k", 3), "d", "o"),
        R(10, 4, "o", ("b", 3), ("k", 3), ("d", 2), "o"),
        R(11, 6, ("o", 6)),
        # 小片（右侧）
        R(7, 12, ("o", 3)),
        R(8, 10, "o", ("h", 2), "l", "o"),
        R(9, 10, "o", ("l", 2), "k", "o"),
        R(10, 10, "o", ("b", 2), "k", "o"),
        R(11, 11, ("o", 3)),
    ],
    "refined_manganese": [
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("h", 4), ("l", 2), "o"),
        R(4, 2, "o", ("h", 4), ("l", 4), "b", "o"),
        R(5, 2, "o", ("h", 3), ("l", 4), ("b", 2), "o"),
        R(6, 2, "o", ("h", 2), ("l", 4), ("b", 3), "o"),
        R(7, 2, "o", "h", ("l", 4), ("b", 2), "o"),
        R(8, 2, "o", ("l", 4), ("b", 3), "k", "o"),
        R(9, 2, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(10, 2, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 3, "o", "o", ("b", 3), ("k", 3), "d", "o"),
        R(12, 5, ("o", 7)),
        # 伴块（右下）
        R(9, 12, ("o", 3)),
        R(10, 10, "o", ("h", 2), "l", "o"),
        R(11, 9, "o", "h", ("l", 2), "b", "o"),
        R(12, 10, "o", ("l", 2), "b", "o"),
        R(13, 10, "o", ("b", 3), "o"),
        R(14, 11, ("o", 3)),
    ],
    "refined_cobalt": [
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("h", 5), ("l", 2), "o"),
        R(4, 2, "o", ("h", 5), ("l", 4), "o"),
        R(5, 2, "o", ("h", 4), ("l", 3), ("k", 2), "o"),
        R(6, 2, "o", ("l", 4), ("b", 4), "k", "o"),
        R(7, 2, "o", ("l", 3), ("b", 4), "o"),
        R(8, 2, "o", ("l", 3), ("b", 3), "k", "o"),
        R(9, 2, "o", ("l", 5), ("b", 2), ("k", 2), "o"),
        R(10, 2, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 3, "o", "o", ("b", 3), ("k", 3), "d", "o"),
        R(12, 5, ("o", 6)),
        # 玫瑰色脉带（c 主带 + a 下缘）
        R(4, 6, "cc"),
        R(5, 5, "a", "cc"),
        R(6, 6, "a", "cc"),
        R(7, 7, "a", "cc"),
        R(8, 8, "aa"),
        # 伴粒（左下）
        R(10, 3, ("o", 3)),
        R(11, 2, "o", ("h", 2), "l", "o"),
        R(12, 1, "o", "h", ("l", 3), "o"),
        R(13, 2, "o", ("k", 3), "o"),
        R(14, 3, ("o", 3)),
    ],
    "refined_molybdenite": [
        # 上层板
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("c", 4), ("h", 2), "o", "o"),
        R(4, 2, "o", "h", ("c", 3), ("h", 3), ("k", 2), "o"),
        R(5, 2, "o", ("h", 2), ("c", 2), ("h", 2), ("k", 3), "o"),
        R(6, 2, "o", ("l", 5), ("b", 2), ("k", 2), "o"),
        R(7, 3, "o", "o", ("b", 4), ("k", 3), "o"),
        # 下层板（右移 1px）
        R(8, 3, "o", "o", ("c", 4), ("h", 3), "o"),
        R(9, 3, "o", "h", ("c", 3), ("h", 3), ("k", 2), "o"),
        R(10, 3, "o", ("h", 2), ("c", 2), ("h", 2), ("b", 2), "k", "o"),
        R(11, 3, "o", ("l", 4), ("b", 3), ("k", 2), "o"),
        R(12, 3, "o", "l", ("b", 4), ("k", 2), ("d", 2), "o"),
        R(13, 4, "o", "o", ("b", 3), ("k", 3), "d", "o"),
        R(14, 6, ("o", 7)),
    ],
}

# ── 备选 B：整块晶面版 ────────────────────────────────────────────────
B_RUNS = {
    "refined_nickel": [
        R(2, 6, ("o", 6)),
        R(3, 4, "o", "o", ("c", 4), ("h", 2), "o", "o"),
        R(4, 3, "o", "h", ("c", 3), ("h", 4), "k", "o"),
        R(5, 3, "o", ("h", 2), ("c", 2), ("h", 3), ("k", 2), "o"),
        R(6, 3, "o", ("l", 4), ("b", 3), ("k", 2), "o"),
        R(7, 3, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(8, 3, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(9, 3, "o", ("l", 2), ("b", 5), ("k", 2), "o"),
        R(10, 3, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 5, "o", "o", ("b", 3), ("k", 2), "d", "o"),
        R(12, 7, ("o", 6)),
    ],
    "refined_wolframite": [
        R(1, 6, ("o", 5)),
        R(2, 5, "o", "h", ("c", 3), "l", "o"),
        R(3, 4, "o", "h", ("c", 3), "h", ("l", 2), "o"),
        R(4, 4, "o", "h", "h", ("c", 2), "h", "l", "b", "o"),
        R(5, 4, "o", ("h", 3), ("l", 2), "b", "k", "o"),
        R(6, 3, "o", ("h", 3), ("l", 2), ("b", 2), ("k", 2), "o"),
        R(7, 3, "o", ("h", 3), ("l", 2), ("b", 2), ("k", 2), "o"),
        R(8, 3, "o", ("h", 2), ("l", 3), ("b", 2), ("k", 2), "o"),
        R(9, 3, "o", ("h", 2), ("l", 2), ("b", 3), ("k", 2), "o"),
        R(10, 3, "o", "h", ("l", 3), ("b", 2), ("k", 2), "d", "o"),
        R(11, 3, "o", ("l", 2), ("b", 3), ("k", 2), ("d", 2), "o"),
        R(12, 4, "o", "o", ("b", 3), ("k", 2), ("d", 2), "o"),
        R(13, 6, ("o", 7)),
    ],
    "refined_ilmenite": [
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("c", 4), ("h", 2), "o", "o"),
        R(4, 2, "o", "h", ("c", 3), ("h", 4), ("k", 2), "o"),
        R(5, 2, "o", ("h", 2), ("c", 2), ("h", 4), ("k", 2), "o"),
        R(6, 2, "o", ("l", 4), ("b", 3), ("k", 3), "o"),
        R(7, 2, "o", ("l", 3), ("b", 4), ("k", 3), "o"),
        R(8, 2, "o", ("l", 2), ("b", 5), ("k", 3), "o"),
        R(9, 3, "o", "l", ("b", 4), ("k", 3), "d", "o"),
        R(10, 4, "o", ("b", 3), ("k", 3), ("d", 2), "o"),
        R(11, 6, ("o", 6)),
    ],
    "refined_manganese": [
        R(2, 6, ("o", 6)),
        R(3, 4, "o", "o", ("h", 4), ("l", 2), "o"),
        R(4, 3, "o", ("h", 4), ("l", 4), "b", "o"),
        R(5, 3, "o", ("h", 3), ("l", 4), ("b", 2), "o"),
        R(6, 3, "o", ("h", 2), ("l", 4), ("b", 3), "o"),
        R(7, 3, "o", "h", ("l", 4), ("b", 3), "o"),
        R(8, 3, "o", ("l", 4), ("b", 3), "k", "o"),
        R(9, 3, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(10, 3, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 4, "o", "o", ("b", 3), ("k", 3), "d", "o"),
        R(12, 6, ("o", 7)),
    ],
    "refined_cobalt": [
        R(2, 6, ("o", 6)),
        R(3, 4, "o", "o", ("h", 5), ("l", 2), "o"),
        R(4, 3, "o", ("h", 5), ("l", 4), "o"),
        R(5, 3, "o", ("h", 4), ("l", 3), ("k", 2), "o"),
        R(6, 3, "o", ("l", 4), ("b", 4), "k", "o"),
        R(7, 3, "o", ("l", 3), ("b", 4), "o"),
        R(8, 3, "o", ("l", 3), ("b", 3), "k", "o"),
        R(9, 3, "o", ("l", 5), ("b", 2), ("k", 2), "o"),
        R(10, 3, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 4, "o", "o", ("b", 3), ("k", 3), "d", "o"),
        R(12, 6, ("o", 7)),
        # 玫瑰色脉带
        R(4, 7, "cc"),
        R(5, 6, "a", "cc"),
        R(6, 7, "a", "cc"),
        R(7, 8, "a", "cc"),
        R(8, 9, "aa"),
    ],
    "refined_molybdenite": [
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("c", 4), ("h", 2), "o", "o"),
        R(4, 2, "o", "h", ("c", 3), ("h", 4), ("k", 2), "o"),
        R(5, 2, "o", ("h", 2), ("c", 2), ("h", 4), ("k", 2), "o"),
        R(6, 2, "o", ("l", 6), ("b", 2), ("k", 2), "o"),
        R(7, 2, "o", ("d", 10), "o"),
        R(8, 2, "o", ("l", 4), ("b", 4), ("k", 2), "o"),
        R(9, 2, "o", ("l", 2), ("b", 6), ("k", 2), "o"),
        R(10, 2, "o", ("d", 10), "o"),
        R(11, 2, "o", ("b", 6), ("k", 3), "d", "o"),
        R(12, 3, "o", "o", ("b", 3), ("k", 3), ("d", 2), "o"),
        R(13, 5, ("o", 8)),
    ],
}

# ── 待拍板示意：另 2 件同一旧碎粒模板（A 风格样张，非默认候选）────────
OPTIONAL_ITEMS = [
    {"id": "refined_cassiterite", "zh": "精制锡石", "en": "Refined Cassiterite",
     "hue": "棕褐", "hue_bg": "#f0e4d6", "hue_fg": "#7a4d22",
     "tag": "棕褐 · 切角块 + 右下伴粒 · 蜜色高光带",
     "feature_A": "切角主块 + 右下伴粒；顶面蜜色高光带，暖棕底调；比钨锰铁矿更暖、更亮，不抢深棕。"},
    {"id": "refined_galena", "zh": "精制方铅矿", "en": "Refined Galena",
     "hue": "铅灰蓝", "hue_bg": "#e4e8ef", "hue_fg": "#3e4e66",
     "tag": "铅灰蓝 · 立方解理阶梯块 + 左下伴粒 · 银白高光带",
     "feature_A": "立方解理阶梯主块（右侧外扩一级）+ 左下伴粒；顶面银白高光带，冷铅灰；比钛铁更亮更银，比辉钼矿更中性。"},
]
OPTIONAL_RUNS = {
    "refined_cassiterite": [
        R(2, 5, ("o", 6)),
        R(3, 3, "o", "o", ("h", 2), ("c", 3), ("h", 2), "o"),
        R(4, 2, "o", ("h", 3), ("c", 3), ("h", 3), "o"),
        R(5, 2, "o", ("h", 2), ("c", 2), ("h", 3), ("k", 2), "o"),
        R(6, 2, "o", ("l", 4), ("b", 4), "k", "o"),
        R(7, 2, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(8, 2, "o", ("l", 2), ("b", 5), ("k", 2), "o"),
        R(9, 2, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(10, 2, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 4, "o", "o", ("b", 3), ("k", 2), "d", "o"),
        R(12, 6, ("o", 6)),
        # 伴粒（右下）
        R(9, 12, ("o", 3)),
        R(10, 10, "o", ("h", 2), "l", "o"),
        R(11, 9, "o", "h", ("l", 2), "b", "o"),
        R(12, 9, "o", ("l", 2), "b", "k", "o"),
        R(13, 10, "o", ("b", 2), "k", "o"),
        R(14, 11, ("o", 3)),
    ],
    "refined_galena": [
        R(3, 5, ("o", 5)),
        R(4, 3, "o", "o", ("h", 2), ("c", 3), "h", "o"),
        R(5, 2, "o", ("h", 3), ("c", 3), ("h", 2), "o"),
        R(6, 2, "o", ("h", 2), ("c", 2), ("h", 3), "k", "o"),
        R(7, 2, "o", ("l", 4), ("b", 3), "k", "o"),
        R(8, 2, "o", ("l", 3), ("b", 4), ("k", 2), "o"),
        R(9, 2, "o", ("l", 2), ("b", 5), ("k", 2), "o"),
        R(10, 2, "o", ("l", 2), ("b", 4), ("k", 2), "d", "o"),
        R(11, 4, "o", "o", ("b", 2), ("k", 3), "d", "o"),
        R(12, 6, ("o", 6)),
        # 伴粒（左下）
        R(10, 3, ("o", 3)),
        R(11, 2, "o", ("h", 2), "l", "o"),
        R(12, 1, "o", "h", ("l", 2), "b", "o"),
        R(13, 2, "o", ("b", 3), "o"),
        R(14, 3, ("o", 3)),
    ],
}

# 成对色板 id → (A runs, B runs)
STYLE_RUNS = {
    "A": A_RUNS,
    "B": B_RUNS,
}


def render(runs, pal):
    """按 runs 画 16×16 RGBA；不透明像素 alpha=255、其余 alpha=0。"""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, x, s in runs:
        if x < 0 or y < 0 or x + len(s) > 16 or y > 15:
            raise AssertionError("runs 超界: y=%d x=%d len=%d %r" % (y, x, len(s), s))
        for i, ch in enumerate(s):
            if ch == ".":
                continue
            c = pal[CHAR2TONE[ch]]
            px[x + i, y] = (c[0], c[1], c[2], 255)
    return im


def despeckle(im, maxit=10):
    """把所有「同色 8 邻为 0」的像素并入邻居主色（确定性）；与预览先例一致。返回 (im, changes)。"""
    px = im.load()
    changes = []
    for _ in range(maxit):
        snap = [[px[x, y] for x in range(16)] for y in range(16)]
        changed = False
        for y in range(16):
            for x in range(16):
                r, g, b, a = snap[y][x]
                if a == 0:
                    continue
                nb = []
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < 16 and 0 <= ny < 16 and snap[ny][nx][3] > 0:
                            nb.append(snap[ny][nx][:3])
                if (r, g, b) in nb or not nb:
                    continue
                cnt = Counter(nb)
                best = max(cnt.items(), key=lambda kv: (kv[1], -sum(kv[0])))[0]
                px[x, y] = (best[0], best[1], best[2], 255)
                changes.append({"x": x, "y": y, "from": [r, g, b], "to": list(best)})
                changed = True
        if not changed:
            break
    return im, changes


def make_candidate(item_id, style):
    """生成候选图：render → despeckle；返回 (image, changes)。"""
    runs = STYLE_RUNS[style][item_id]
    im = render(runs, PALETTES[item_id])
    im, changes = despeckle(im)
    return im, changes


def make_optional(item_id):
    im = render(OPTIONAL_RUNS[item_id], PALETTES[item_id])
    im, changes = despeckle(im)
    return im, changes


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def rgb_hex(c):
    return "#%02x%02x%02x" % (c[0], c[1], c[2])


def _iso_count(px):
    iso = 0
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16:
                        q = px[nx, ny]
                        if q[3] >= 128 and q[:3] == (r, g, b):
                            same = True
                            break
                if same:
                    break
            if not same:
                iso += 1
    return iso


def _components(px):
    seen = set()
    comps = []
    for y in range(16):
        for x in range(16):
            if px[x, y][3] < 128 or (x, y) in seen:
                continue
            q = deque([(x, y)])
            seen.add((x, y))
            cells = []
            while q:
                cx, cy = q.popleft()
                cells.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < 16 and 0 <= ny < 16 and px[nx, ny][3] >= 128 and (nx, ny) not in seen:
                            seen.add((nx, ny))
                            q.append((nx, ny))
            comps.append(len(cells))
    return sorted(comps, reverse=True)


def img_metrics(im):
    """项目同口径指标（16×16 RGBA）：近白 = lum>0.85 且 chroma<0.08；iso = 同色 8 邻为 0 的占比。"""
    assert im.size == (16, 16) and im.mode == "RGBA"
    px = im.load()
    colors = Counter()
    alphas = set()
    lums = []
    dark = 0
    near_white = 0
    ge240 = 0
    opaque = 0
    x0, y0, x1, y1 = 16, 16, -1, -1
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            alphas.add(a)
            if a < 128:
                continue
            opaque += 1
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
            colors[(r, g, b)] += 1
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            chroma = (max(r, g, b) - min(r, g, b)) / 255.0
            lums.append(lum)
            if lum < 0.5:
                dark += 1
            if lum > 0.85 and chroma < 0.08:
                near_white += 1
            if max(r, g, b) >= 240:
                ge240 += 1
    iso = _iso_count(px)
    cols = []
    for c, n in sorted(colors.items(), key=lambda kv: (0.299 * kv[0][0] + 0.587 * kv[0][1] + 0.114 * kv[0][2], kv[0])):
        cols.append({"hex": rgb_hex(c), "rgb": list(c), "count": n})
    lums_sorted = sorted(lums)
    med = lums_sorted[len(lums_sorted) // 2] if lums_sorted else 0.0
    corners = [px[0, 0][3], px[15, 0][3], px[0, 15][3], px[15, 15][3]]
    return {
        "size": [16, 16],
        "opaque_pixels": opaque,
        "coverage": round(opaque / 256.0, 4),
        "coverage_pct": round(opaque / 256.0 * 100, 1),
        "unique_colors": len(colors),
        "colors": cols,
        "alpha_values": sorted(alphas),
        "alpha_only_0_255": sorted(alphas) == [0, 255],
        "corners_transparent": all(a == 0 for a in corners),
        "near_white": near_white,
        "channel_ge_240": ge240,
        "iso_pixels": iso,
        "iso_rate": round(iso / opaque, 4) if opaque else 0.0,
        "dark_ratio": round(dark / opaque, 4) if opaque else 0.0,
        "lum_median": round(med, 3),
        "lum_min": round(min(lums), 3) if lums else 0.0,
        "lum_max": round(max(lums), 3) if lums else 0.0,
        "max_channel": max((max(c) for c in colors), default=0),
        "components_8conn": _components(px),
        "component_count": len(_components(px)),
        "bbox": [x0, y0, x1, y1],
        "bbox_wh": [x1 - x0 + 1, y1 - y0 + 1] if opaque else [0, 0],
        "palette_usage": None,
    }


def with_palette(metrics, pal):
    """把 8 阶色板用量并入 metrics。"""
    rev = {tuple(c): t for t, c in enumerate(pal)}
    usage = {t: 0 for t in TONES}
    for c in metrics["colors"]:
        t = rev.get(tuple(c["rgb"]))
        if t is not None:
            usage[TONES[t]] += c["count"]
    metrics = dict(metrics)
    metrics["palette_usage"] = usage
    metrics["used_tones"] = [t for t in TONES if usage[t] > 0]
    return metrics
