# -*- coding: utf-8 -*-
"""13 个自绘研究节点图标的 16×16 像素物品图标生成器（幂等）。

物品化：单件物品居中、透明背景、深色描边 + 材质明暗高光，风格对齐 textures/item/*.png。
输出：src/main/resources/assets/unit_operations/textures/gui/research_nodes/<node_id>.png
用法：python 预览/研究界面-20261230/gen_custom_node_icons.py
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT_DIR = ROOT / "src/main/resources/assets/unit_operations/textures/gui/research_nodes"

C = {
    "k": "#15181f", "K": "#0c0e13", "w": "#ffffff", "W": "#dfe8f2", "s": "#9fb0c4", "S": "#5d6f84", "d": "#36424f",
    "g": "#7a8a9c", "G": "#4a5868", "b": "#3b6fd0", "B": "#244a94", "c": "#6fd8ff", "C": "#b8efff", "n": "#1d3557",
    "r": "#e0524a", "R": "#9c2f2b", "o": "#ff9a3c", "O": "#c65f1c", "y": "#ffd34d", "Y": "#b98a1e",
    "e": "#5fd9a0", "E": "#24845c", "p": "#b07cff", "P": "#6b3fc4", "m": "#ff8ce0", "M": "#b04aa0",
    "t": "#3fb5a8", "T": "#1f6f6a", "q": "#7ee0d6", "u": "#8a5a3c", "U": "#5a3824", "a": "#c9a36b",
    "i": "#e8edf5", "l": "#7fd4ff", "f": "#2b3a52", "h": "#c7d0db", "x": "#23272f",
}


def rgba(c: str, a: int = 255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


class Ico:
    def __init__(self):
        self.im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def px(self, x, y, c):
        if 0 <= x < 16 and 0 <= y < 16:
            self.im.putpixel((x, y), rgba(C[c] if c in C else c))

    def clr(self, x, y):
        if 0 <= x < 16 and 0 <= y < 16:
            self.im.putpixel((x, y), (0, 0, 0, 0))

    def pts(self, pairs, c):
        for x, y in pairs:
            self.px(x, y, c)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None):
        self.d.rectangle([x0, y0, x1, y1], fill=rgba(C[fill]) if fill else None,
                         outline=rgba(C[outline]) if outline else None)

    def ell(self, x0, y0, x1, y1, fill=None, outline=None):
        self.d.ellipse([x0, y0, x1, y1], fill=rgba(C[fill]) if fill else None,
                       outline=rgba(C[outline]) if outline else None)

    def line(self, pts, c, width=1):
        self.d.line(pts, fill=rgba(C[c]), width=width)

    def poly(self, pts, fill=None, outline=None):
        self.d.polygon(pts, fill=rgba(C[fill]) if fill else None, outline=rgba(C[outline]) if outline else None)


# ── 1. 铅酸蓄电池 → 蓄电池电芯块（盒式电池 + 红/黑端子 + 闪电标）──
def icon_lead_acid():
    i = Ico()
    # 顶部端子（先画，后画盒体盖住根部）
    i.rect(4, 1, 5, 4, "k"); i.rect(4, 2, 5, 3, "r"); i.px(4, 2, "o"); i.px(5, 3, "R")
    i.rect(10, 1, 11, 4, "k"); i.rect(10, 2, 11, 3, "d"); i.px(10, 2, "g"); i.px(11, 3, "k")
    # 电池块（圆角盒体）
    i.rect(2, 4, 13, 14, "k")
    i.clr(2, 4); i.clr(13, 4); i.clr(2, 14); i.clr(13, 14)
    i.rect(3, 5, 12, 13, "S")
    # 顶盖亮面 / 侧边暗面
    i.rect(3, 5, 12, 6, "W"); i.rect(3, 5, 12, 5, "w"); i.rect(3, 7, 12, 7, "d")
    i.rect(3, 8, 12, 12, "S")
    i.rect(3, 8, 3, 13, "s")              # 左侧高光
    i.rect(12, 8, 12, 13, "d")            # 右侧阴影
    i.rect(3, 13, 12, 13, "G")
    # 正面铅板竖纹（浅色）
    for x in (5, 8, 11):
        i.rect(x, 9, x, 11, "s")
    # 黄色闪电标
    i.pts([(8, 8), (7, 9), (8, 9), (7, 10), (8, 10), (7, 11)], "y")
    i.px(8, 8, "w"); i.px(7, 10, "o")
    return i.im


# ── 2. 镍氢电池 → 圆柱电芯（绿色电芯体 + 银色端帽 + 白色环带）──
def icon_nimh():
    i = Ico()
    # 正极凸点
    i.rect(7, 0, 8, 1, "k"); i.px(7, 0, "S"); i.px(8, 1, "s")
    # 圆柱外轮廓
    i.rect(4, 1, 11, 14, "k")
    i.clr(4, 1); i.clr(11, 1); i.clr(4, 14); i.clr(11, 14)
    # 端帽（银色）
    i.rect(5, 2, 10, 3, "s"); i.rect(5, 2, 10, 2, "W"); i.px(5, 2, "w"); i.rect(9, 3, 10, 3, "d")
    i.rect(5, 13, 10, 13, "s"); i.px(5, 13, "W"); i.rect(7, 14, 8, 14, "k")
    # 电芯体（绿色）
    i.rect(5, 4, 10, 12, "e")
    i.rect(5, 4, 6, 12, "q")              # 左侧高光带
    i.rect(10, 4, 10, 12, "E")            # 右侧阴影
    i.rect(9, 4, 9, 12, "t")
    # 白色 NiMH 环带 + 绿色闪电纹
    i.rect(5, 6, 10, 9, "W")
    i.rect(5, 6, 10, 6, "w"); i.rect(5, 9, 10, 9, "s")
    i.pts([(8, 6), (7, 7), (8, 7), (7, 8)], "E")
    i.px(8, 7, "e"); i.px(6, 7, "q"); i.px(9, 8, "e")
    return i.im


# ── 3. 大气收集机 → 压缩空气罐（钢蓝气瓶 + 黄铜阀 + 空气环带）──
def icon_atmosphere_collector():
    i = Ico()
    # 瓶阀 / 手轮
    i.rect(6, 0, 9, 1, "k"); i.rect(6, 0, 9, 0, "a"); i.px(6, 0, "y"); i.px(7, 1, "S"); i.px(8, 1, "d")
    i.rect(7, 2, 8, 3, "k"); i.px(7, 2, "a"); i.px(8, 3, "d")
    # 瓶身
    i.rect(4, 3, 11, 14, "k")
    i.clr(4, 3); i.clr(11, 3); i.clr(4, 4); i.clr(11, 4)
    i.rect(5, 4, 10, 13, "S")
    i.rect(5, 4, 10, 4, "s"); i.rect(4, 5, 5, 13, "s"); i.rect(5, 5, 5, 13, "W")  # 左高光
    i.rect(10, 5, 10, 13, "d"); i.rect(5, 13, 10, 13, "d")
    # 空气环带（青蓝）+ 白色涡纹
    i.rect(5, 7, 10, 9, "c")
    i.rect(5, 7, 10, 7, "C"); i.rect(5, 9, 10, 9, "b")
    i.pts([(7, 8), (8, 8), (6, 8)], "w"); i.px(9, 8, "b")
    i.px(5, 7, "w")
    # 瓶底暗边
    i.rect(6, 14, 9, 14, "k")
    return i.im


# ── 4. 深冷空分塔 → 液氧 / 液氮低温杜瓦罐（银蓝罐 + 霜带 + 雪花）──
def icon_cryo_air_tower():
    i = Ico()
    # 提手 / 颈盖
    i.rect(5, 0, 10, 1, "k"); i.rect(6, 0, 9, 0, "s"); i.px(6, 0, "W")
    i.rect(6, 1, 9, 3, "k"); i.rect(7, 1, 8, 2, "s"); i.px(7, 1, "W"); i.px(8, 2, "d")
    # 杜瓦罐体（圆润宽罐）
    i.rect(2, 3, 13, 13, "k")
    i.clr(2, 3); i.clr(13, 3); i.clr(2, 13); i.clr(13, 13)
    i.rect(3, 4, 12, 12, "b")
    i.rect(3, 4, 12, 4, "c"); i.rect(3, 5, 5, 12, "c"); i.rect(4, 5, 4, 12, "C")   # 冷光高光
    i.rect(12, 5, 12, 12, "B"); i.rect(11, 5, 11, 12, "B")
    i.rect(3, 12, 12, 12, "B")
    # 冷霜带（浅青）+ 白色雪花
    i.rect(3, 7, 12, 9, "c")
    i.rect(3, 7, 12, 7, "C"); i.rect(3, 9, 12, 9, "b")
    i.pts([(8, 7), (8, 8), (8, 9), (7, 8), (9, 8)], "w")
    i.px(8, 8, "C")
    # 底部金属圈 + 罐底
    i.rect(4, 13, 11, 13, "s"); i.px(4, 13, "W"); i.rect(5, 14, 10, 14, "k")
    # 侧边冷霜小星
    i.px(1, 5, "C"); i.px(1, 6, "c"); i.px(14, 8, "C"); i.px(14, 9, "c")
    return i.im


# ── 5. 臭氧发生器 → 臭氧发生玻璃管芯（玻璃管 + 金属帽 + 紫液/气泡）──
def icon_ozone_generator():
    i = Ico()
    # 金属管帽
    i.rect(5, 0, 10, 3, "k"); i.rect(6, 1, 9, 2, "s"); i.rect(6, 1, 7, 1, "W"); i.px(9, 2, "d")
    # 玻璃管体
    i.rect(5, 3, 10, 14, "k")
    i.clr(5, 14); i.clr(10, 14)
    i.rect(6, 4, 9, 13, "n")
    # 管内臭氧液（紫）+ 辉光 + 气泡
    i.rect(6, 7, 9, 12, "p")
    i.rect(6, 7, 9, 7, "m"); i.px(6, 8, "w")
    i.rect(9, 8, 9, 12, "P")
    i.px(7, 9, "m"); i.px(8, 11, "P"); i.px(7, 11, "w"); i.px(8, 8, "w")
    # 玻璃反光（左侧竖高光）+ 管口玻璃
    i.rect(6, 4, 6, 12, "c"); i.px(6, 4, "C"); i.px(6, 5, "C"); i.px(6, 6, "w")
    i.px(9, 4, "b"); i.px(9, 5, "c"); i.px(9, 6, "n")
    # 管内上方气泡（紫粉）
    i.px(8, 5, "m"); i.px(7, 6, "p")
    # 底部发光点
    i.rect(6, 13, 9, 13, "p"); i.px(8, 13, "w")
    i.px(4, 6, "m"); i.px(11, 10, "m")
    return i.im


# ── 6. 气体混配器 → 混合气钢瓶（红 / 青双色标环 + 黄铜阀）──
def icon_gas_mixer():
    i = Ico()
    # 瓶阀手轮
    i.rect(6, 0, 9, 1, "k"); i.rect(6, 0, 9, 0, "a"); i.px(6, 0, "y"); i.px(9, 0, "Y")
    i.rect(7, 2, 8, 3, "k"); i.rect(7, 2, 7, 3, "a"); i.px(8, 3, "d")
    # 钢瓶
    i.rect(4, 3, 11, 14, "k")
    i.clr(4, 3); i.clr(11, 3); i.clr(4, 4); i.clr(11, 4)
    i.rect(5, 4, 10, 13, "S")
    i.rect(5, 4, 10, 4, "s"); i.rect(5, 5, 5, 13, "s"); i.px(4, 6, "W"); i.px(4, 7, "W"); i.px(4, 8, "W")
    i.rect(10, 5, 10, 13, "d"); i.rect(5, 13, 10, 13, "d")
    # 红色标环 + 青色标环
    i.rect(5, 6, 10, 7, "r"); i.rect(5, 6, 10, 6, "o"); i.px(5, 6, "w"); i.px(10, 7, "R")
    i.rect(5, 9, 10, 10, "c"); i.rect(5, 9, 10, 9, "C"); i.px(5, 9, "w"); i.px(10, 10, "b")
    # 瓶身中段银灰 + 混合菱标
    i.px(7, 8, "y"); i.px(8, 8, "W")
    i.rect(6, 14, 9, 14, "k")
    return i.im


# ── 7. 分选摇床 → 矿石精矿块（矿块 + 金 / 蓝矿粒）──
def icon_sorting_table():
    i = Ico()
    # 矿石轮廓（不规则多面矿块）
    i.poly([(4, 2), (10, 2), (14, 6), (13, 12), (9, 14), (3, 12), (1, 8), (2, 4)], "k")
    i.poly([(4, 4), (9, 3), (12, 6), (12, 11), (8, 13), (4, 11), (2, 8), (3, 5)], "u")
    # 顶面亮面 / 右下暗面
    i.poly([(4, 4), (9, 3), (12, 6), (8, 7), (3, 6)], "a")
    i.poly([(3, 7), (8, 8), (8, 13), (4, 11), (2, 8)], "U")
    i.poly([(9, 8), (12, 6), (12, 11), (8, 13)], "U")
    # 顶面高光
    i.pts([(4, 4), (5, 4), (6, 3), (9, 3)], "W")
    i.px(7, 5, "y"); i.px(8, 5, "s")
    # 嵌生金矿粒（黄）
    i.rect(4, 8, 5, 9, "k"); i.rect(4, 8, 5, 8, "y"); i.px(4, 8, "w"); i.px(5, 9, "Y")
    # 嵌生蓝矿粒（青蓝）
    i.rect(9, 9, 11, 11, "k"); i.rect(9, 9, 10, 10, "c"); i.px(9, 9, "C"); i.px(10, 10, "b"); i.px(11, 10, "b")
    # 小矿点
    i.px(6, 10, "y"); i.px(7, 11, "Y"); i.px(10, 6, "c"); i.px(6, 6, "U")
    return i.im


# ── 8. 火力发电机组 → 燃料煤块（黑灰煤块多面体 + 冷高光 + 暗红余烬）──
def icon_thermal_power():
    i = Ico()
    # 煤块轮廓
    i.poly([(4, 2), (10, 2), (14, 6), (13, 12), (8, 14), (3, 12), (1, 8), (2, 4)], "K")
    i.poly([(4, 4), (9, 3), (12, 6), (12, 11), (8, 13), (4, 11), (2, 8), (3, 5)], "d")
    # 多面体明暗
    i.poly([(4, 4), (9, 3), (11, 6), (7, 7), (3, 6)], "G")
    i.poly([(3, 7), (7, 8), (7, 12), (4, 11), (2, 8)], "x")
    i.poly([(8, 8), (12, 6), (12, 11), (8, 13)], "x")
    # 冷灰高光棱
    i.pts([(4, 4), (5, 4), (6, 3), (9, 3)], "g")
    i.px(4, 4, "s"); i.px(5, 4, "W"); i.px(6, 7, "G"); i.px(7, 8, "G")
    # 暗红余烬裂隙
    i.pts([(9, 9), (10, 10), (9, 11)], "R")
    i.px(10, 9, "o"); i.px(8, 10, "O")
    # 小碎面高光
    i.px(11, 7, "g"); i.px(4, 9, "G"); i.px(6, 11, "g")
    return i.im


# ── 9. 气相沉积炉 → 氧化硅片（圆形晶圆 + 蓝紫氧化膜虹彩 + 格线 + 平边）──
def icon_cvd_furnace():
    i = Ico()
    # 晶圆外圈（深色描边圆盘）
    i.ell(2, 2, 13, 13, "k")
    i.ell(3, 3, 12, 12, "S")
    # 氧化膜虹彩（深蓝 → 紫 → 青）
    i.ell(4, 4, 11, 11, "B")
    i.ell(4, 4, 10, 10, "b")
    # 薄膜虹彩高光弧（左上青 / 紫）
    i.pts([(5, 4), (4, 5), (4, 6), (5, 5), (6, 5)], "c")
    i.pts([(8, 4), (9, 5), (10, 6)], "p")
    i.pts([(5, 6), (6, 6), (7, 5)], "m")
    i.px(6, 4, "C"); i.px(5, 5, "w")
    i.pts([(9, 8), (10, 8), (10, 9)], "P")
    i.pts([(5, 9), (5, 10), (6, 10)], "c")
    # 管芯格线（网格）
    for x, y in [(7, 6), (7, 7), (8, 7), (9, 7), (6, 8), (9, 8), (7, 9), (8, 9), (8, 10), (6, 6), (9, 9)]:
        i.px(x, y, "C" if (x + y) % 2 == 0 else "l")
    # 底边平边（wafer flat）
    i.rect(5, 13, 10, 13, "k"); i.rect(6, 12, 9, 12, "B")
    # 高光点
    i.px(9, 4, "w")
    return i.im


# ── 10. 合成氨塔 → 氨水试剂瓶（玻璃瓶 + 青绿氨液 + 滴标 + 银盖）──
def icon_ammonia_synthesis_tower():
    i = Ico()
    # 银盖 / 瓶口
    i.rect(5, 0, 10, 2, "k"); i.rect(6, 1, 9, 1, "s"); i.px(6, 1, "W"); i.px(9, 1, "d")
    # 瓶颈玻璃
    i.rect(6, 2, 9, 5, "k"); i.clr(6, 5); i.clr(9, 5)
    i.rect(7, 3, 8, 4, "c"); i.px(7, 3, "C"); i.px(8, 4, "n")
    # 瓶身（圆肩方瓶）
    i.rect(3, 5, 12, 14, "k")
    i.clr(3, 5); i.clr(12, 5); i.clr(3, 14); i.clr(12, 14)
    i.clr(4, 5); i.clr(11, 5)
    i.rect(4, 6, 11, 13, "n")
    # 青绿氨液
    i.rect(5, 8, 10, 12, "e")
    i.rect(5, 8, 10, 8, "q"); i.rect(10, 9, 10, 12, "E"); i.rect(5, 12, 10, 12, "E")
    # 白标签 + 绿色液滴标
    i.rect(5, 9, 10, 11, "W"); i.rect(5, 9, 10, 9, "w"); i.rect(5, 11, 10, 11, "s")
    i.pts([(8, 9), (7, 10), (8, 10)], "E"); i.px(8, 10, "e")
    # 玻璃反光（左壁）+ 右壁暗
    i.rect(4, 7, 4, 12, "c"); i.px(4, 7, "C"); i.px(4, 8, "w")
    i.rect(11, 7, 11, 12, "b")
    i.rect(4, 13, 11, 13, "b")
    return i.im


# ── 11. 测试机 → 测试探针卡（绿色基板 + 金手指 + 被测芯片 + 探针）──
def icon_tester():
    i = Ico()
    # 探针卡基板（绿）
    i.rect(1, 3, 14, 13, "k")
    i.clr(1, 3); i.clr(14, 3); i.clr(1, 13); i.clr(14, 13)
    i.rect(2, 4, 13, 12, "T")
    i.rect(2, 4, 13, 4, "t"); i.rect(2, 12, 13, 12, "E")
    i.rect(2, 5, 2, 12, "t"); i.rect(13, 5, 13, 12, "E")
    # 金手指触点（左右两列）
    for y in (5, 7, 9, 11):
        i.rect(1, y, 2, y, "y"); i.px(1, y, "a"); i.px(2, y, "w")
        i.rect(13, y, 14, y, "y"); i.px(14, y, "a"); i.px(13, y, "W")
    # 中央被测芯片（深色封装 + 紫 die）
    i.rect(5, 6, 10, 11, "k")
    i.rect(6, 7, 9, 10, "P")
    i.rect(6, 7, 9, 7, "p"); i.px(7, 8, "m"); i.px(8, 9, "b"); i.px(6, 10, "B"); i.px(7, 7, "w")
    # 探针插脚（上排金针）
    for x in (4, 7, 10):
        i.px(x, 5, "y"); i.px(x, 5, "w")
    # 测试指示灯：绿（良）/ 红（不良）
    i.px(4, 11, "e"); i.px(4, 11, "w"); i.px(11, 11, "r"); i.px(11, 10, "R")
    # 顶部探针头（小三角触点）
    i.px(3, 3, "W"); i.px(12, 3, "W")
    return i.im


# ── 12. 氢氧燃料电池 → 燃料电池电芯筒（银灰筒 + 青/红环 + 水滴标 + 金电极）──
def icon_fuel_cell():
    i = Ico()
    # 顶部电极（金）
    i.rect(7, 0, 8, 2, "k"); i.rect(7, 1, 8, 1, "y"); i.px(7, 1, "w"); i.px(8, 2, "a")
    # 电芯筒（圆柱）
    i.rect(4, 2, 11, 14, "k")
    i.clr(4, 2); i.clr(11, 2); i.clr(4, 14); i.clr(11, 14)
    # 顶盖 / 底盖（银）
    i.rect(5, 3, 10, 4, "s"); i.rect(5, 3, 10, 3, "W"); i.px(5, 3, "w")
    i.rect(5, 12, 10, 13, "s"); i.rect(5, 13, 10, 13, "d"); i.px(5, 12, "W")
    # 筒身（银灰）
    i.rect(5, 5, 10, 11, "S")
    i.rect(5, 5, 5, 11, "W"); i.px(4, 6, "w"); i.px(4, 7, "w")
    i.rect(10, 5, 10, 11, "d"); i.rect(9, 5, 9, 11, "G")
    # 青色氢环 + 红色氧环
    i.rect(5, 5, 10, 6, "c"); i.rect(5, 5, 10, 5, "C"); i.px(5, 5, "w"); i.px(10, 6, "b")
    i.rect(5, 10, 10, 11, "r"); i.rect(5, 10, 10, 10, "o"); i.px(5, 10, "w"); i.px(10, 11, "R")
    # 中段白标 + 蓝色水滴
    i.rect(6, 7, 9, 9, "W"); i.rect(6, 7, 9, 7, "w"); i.rect(6, 9, 9, 9, "s")
    i.pts([(8, 7), (7, 8), (8, 8)], "b"); i.px(8, 8, "c"); i.px(7, 8, "B")
    # 底部小电极
    i.rect(7, 14, 8, 14, "k"); i.px(7, 14, "d")
    return i.im


# ── 13. 太阳能光伏电站 → 太阳能电池片（单片蓝电池片 + 银色栅线 + 切角）──
def icon_solar_power():
    i = Ico()
    # 电池片外框（切角方片）
    i.rect(2, 2, 13, 13, "k")
    for x, y in [(2, 2), (13, 2), (2, 13), (13, 13)]:
        i.clr(x, y)
        i.px(x + (1 if x == 2 else -1), y, "k")
    # 蓝色硅电池片
    i.rect(3, 3, 12, 12, "b")
    i.rect(3, 3, 12, 4, "B"); i.rect(3, 3, 4, 12, "B")
    i.rect(4, 4, 11, 11, "b")
    # 银色主栅线（2 条竖线）+ 细栅线（横线）
    for x in (6, 9):
        i.rect(x, 3, x, 12, "s"); i.px(x, 3, "W"); i.px(x, 12, "d")
    for y in (5, 7, 9, 11):
        i.rect(3, y, 12, y, "l"); i.px(3, y, "c"); i.px(12, y, "b")
    # 高光斜光（左上角反光）
    i.pts([(4, 4), (5, 4), (4, 5), (5, 5), (6, 4)], "C")
    i.px(4, 4, "w"); i.px(5, 4, "w")
    # 右下切角 / 阴影
    i.px(12, 12, "k"); i.px(11, 12, "B"); i.px(12, 11, "B")
    i.px(3, 12, "B"); i.px(12, 3, "B")
    return i.im


ICONS = {
    "lead_acid_storage": icon_lead_acid,
    "nimh_storage": icon_nimh,
    "atmosphere_collector": icon_atmosphere_collector,
    "cryo_air_tower": icon_cryo_air_tower,
    "ozone_generator": icon_ozone_generator,
    "gas_mixer": icon_gas_mixer,
    "sorting_table": icon_sorting_table,
    "thermal_power": icon_thermal_power,
    "cvd_furnace": icon_cvd_furnace,
    "ammonia_synthesis_tower": icon_ammonia_synthesis_tower,
    "tester": icon_tester,
    "fuel_cell_power": icon_fuel_cell,
    "solar_power": icon_solar_power,
}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for nid, fn in ICONS.items():
        im = fn().convert("RGBA")
        assert im.size == (16, 16)
        im.save(OUT_DIR / f"{nid}.png", format="PNG")
    print(f"wrote {len(ICONS)} icons -> {OUT_DIR}")


if __name__ == "__main__":
    main()
