# -*- coding: utf-8 -*-
"""
创造栏图标（16x16）+ 模组图标（128x128）—— 同一母题两种尺寸。

美术口径（用户 2026-10-03 收紧）：**机械动力原版 + 1970 年代工业风**。
  · 1970 年代机器的机身是**奶油/象牙色**（不是纯白、不是冷灰）；
  · 面板与结构件是**暖炭色**（不是蓝黑）；
  · 点缀色是**低饱和的烧橙**（不是 RAL 2004 那种亮橙 —— 那是"土"的根源）；
  · 描边走**同色系暗档**，不是纯黑（原版 MC 的像素质感就是这条）；
  · 大块面 + 明确的色阶，不堆细节。

产出：
  预览/图标/<name>_16.png    实际使用的尺寸
  预览/图标/<name>_128.png   mod 列表用（16 -> 128 最近邻放大，保持像素感）
  预览/图标/_对比表.png       全部并排（放大 8 倍）+ 一行 1:1 实际大小
"""
import os
import sys
import io
import math
from PIL import Image, ImageDraw

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

S = 16
UP = 8
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "预览", "图标")

# ── 1970 年代工业色板 ────────────────────────────────────────────────
HI = (0xF2, 0xEE, 0xE3, 255)   # 米白高光
IV = (0xE6, 0xE1, 0xD3, 255)   # 象牙白 —— **机身主色**（1970s 机器的"奶油色"）
IV2 = (0xD5, 0xCF, 0xBE, 255)  # 象牙暗一档
IV3 = (0xBD, 0xB6, 0xA3, 255)  # 象牙暗两档
WG = (0x9A, 0x94, 0x8A, 255)   # 暖灰
WG2 = (0x6F, 0x6A, 0x62, 255)  # 暖灰暗档
CH = (0x3A, 0x36, 0x31, 255)   # 暖炭 —— 面板 / 结构件 / 描边
INK = (0x26, 0x23, 0x1F, 255)  # 暖黑 —— 最深
BO = (0xC4, 0x60, 0x2A, 255)   # **烧橙**（低饱和 —— 1970s 的橙）
BO2 = (0x96, 0x48, 0x1E, 255)  # 烧橙暗档
MU = (0xC2, 0x9B, 0x3C, 255)   # 芥末黄（第二点缀）
OL = (0x6B, 0x73, 0x50, 255)   # 橄榄绿（第三点缀，极少量）
RD = (0xA3, 0x3B, 0x2A, 255)   # 安全红（只做 1px 的指示灯）
CLEAR = (0, 0, 0, 0)


def new():
    return Image.new("RGBA", (S, S), CLEAR)


def box(d, x0, y0, x1, y1, fill, outline=CH):
    """外描边 = 暖炭（**不是纯黑**）；太小的块装不下描边就直接实心。"""
    if outline and (x1 - x0) >= 2 and (y1 - y0) >= 2:
        d.rectangle([x0, y0, x1, y1], fill=outline)
        d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=fill)
    else:
        d.rectangle([x0, y0, x1, y1], fill=fill)


def ramp(d, x0, y0, x1, y1, top, body, bot):
    """色阶：上一档 / 本体 / 下一档 —— 1970s 面板靠**色阶**分面，不靠描边分面"""
    d.rectangle([x0, y0, x1, y1], fill=body)
    d.rectangle([x0, y0, x1, y0], fill=top)
    d.rectangle([x0, y1, x1, y1], fill=bot)


# ── 01 卧式铣床（侧视）───────────────────────────────────────────────
def ic_machine():
    im = new()
    d = ImageDraw.Draw(im)
    # 底座（暖炭）
    ramp(d, 1, 12, 14, 14, WG2, CH, INK)
    # 立柱（象牙，右侧）
    ramp(d, 9, 3, 14, 12, HI, IV, IV3)
    d.rectangle([12, 5, 12, 10], fill=IV3)                 # 分缝
    # 悬臂（象牙，左上伸出）
    ramp(d, 2, 4, 9, 6, HI, IV, IV3)
    # 主轴头（暖炭）
    box(d, 2, 6, 4, 9, CH, INK)
    d.rectangle([2, 7, 2, 8], fill=BO)                     # 刀头（烧橙，1px）
    # 工作台（暖灰）
    ramp(d, 5, 10, 12, 11, WG, WG2, CH)
    # 工件（象牙高光）
    d.rectangle([6, 9, 9, 9], fill=HI)
    # 指示灯（烧橙）
    d.point((13, 4), fill=BO)
    return im


# ── 02 齿轮 ──────────────────────────────────────────────────────────
def ic_cog():
    im = new()
    d = ImageDraw.Draw(im)
    cx = cy = 7.5
    for i in range(8):
        a = math.radians(i * 45)
        tx = int(round(cx + 6.0 * math.cos(a)))
        ty = int(round(cy + 6.0 * math.sin(a)))
        d.rectangle([tx - 1, ty - 1, tx + 2, ty + 2], fill=CH)
        d.rectangle([tx, ty, tx + 1, ty + 1], fill=IV2)
    d.ellipse([0, 0, 15, 15], fill=CH)
    d.ellipse([1, 1, 14, 14], fill=IV)                     # 机身色
    d.ellipse([2, 2, 13, 13], fill=IV2)
    d.ellipse([3, 3, 12, 12], fill=IV3)                    # 向内做色阶（不是一圈圈描边）
    d.ellipse([5, 5, 10, 10], fill=WG2)
    d.ellipse([6, 6, 9, 9], fill=CH)
    d.ellipse([7, 7, 8, 8], fill=BO)                       # 轴孔（烧橙）
    return im


# ── 03 锥形瓶 ────────────────────────────────────────────────────────
def ic_flask():
    im = new()
    d = ImageDraw.Draw(im)
    # 瓶颈
    d.rectangle([6, 1, 9, 5], fill=CH)
    d.rectangle([7, 2, 8, 5], fill=IV2)
    d.rectangle([6, 1, 9, 1], fill=HI)
    # 瓶身
    d.polygon([(1, 14), (14, 14), (9, 4), (6, 4)], fill=CH)
    d.polygon([(2, 13), (13, 13), (9, 5), (6, 5)], fill=IV)
    d.polygon([(2, 13), (4, 13), (6, 5), (6, 5)], fill=HI)     # 左受光
    d.polygon([(10, 13), (13, 13), (10, 5), (9, 5)], fill=IV2)  # 右背光
    # 液面（烧橙 —— 低饱和，薄薄一层）
    d.polygon([(2, 13), (13, 13), (12, 10), (3, 10)], fill=BO)
    d.rectangle([3, 10, 12, 10], fill=BO2)
    # 气泡（米白，不用绿 —— 绿太跳）
    d.point((6, 9), fill=HI)
    d.point((8, 11), fill=HI)
    return im


# ── 04 铣刀头 ────────────────────────────────────────────────────────
def ic_cutter():
    im = new()
    d = ImageDraw.Draw(im)
    # 刀柄（暖炭，右）
    ramp(d, 11, 6, 15, 9, WG2, CH, INK)
    # 刀体（象牙）
    ramp(d, 2, 4, 11, 11, HI, IV, IV3)
    # 螺旋刃：斜槽用**暖灰**画（不是黑线 —— 黑线看着像栅栏）
    for x in (5, 8):
        d.line([(x, 5), (x - 1, 10)], fill=WG)
        d.point((x, 5), fill=HI)
    # 端刃（烧橙）
    ramp(d, 1, 4, 2, 11, BO, BO, BO2)
    return im


# ── 05 坩埚剖面 ──────────────────────────────────────────────────────
def ic_crucible():
    im = new()
    d = ImageDraw.Draw(im)
    # 外壳（象牙 —— 耐火砖/涂层就是浅色的）
    d.rectangle([1, 6, 14, 13], fill=CH)
    d.rectangle([2, 7, 13, 12], fill=IV)
    d.rectangle([2, 7, 13, 7], fill=HI)                  # 沿口受光
    d.rectangle([2, 12, 13, 12], fill=IV3)
    # 内壁 + 熔液（烧橙 + 暗档液面）
    d.rectangle([4, 8, 11, 12], fill=WG2)
    d.rectangle([4, 9, 11, 11], fill=BO)
    d.rectangle([4, 9, 11, 9], fill=BO2)
    # 倒料嘴
    d.point((1, 6), fill=BO)
    return im


# ── 06 三块 + 箭头（单元操作 = 最小完备集）────────────────────────────
def ic_units():
    im = new()
    d = ImageDraw.Draw(im)
    for i, x in enumerate((0, 6, 12)):
        ramp(d, x, 5, x + 3, 10, HI, IV, IV3)
        d.rectangle([x + 1, 7, x + 2, 8], fill=(BO if i == 1 else CH))
    for x in (4, 10):
        # 箭头用暖灰：绿太跳，且"绿=运行"在本 mod 里有明确语义，不能当连接符用
        d.rectangle([x, 7, x + 1, 8], fill=WG2)
        d.point((x, 6), fill=WG2)
        d.point((x + 1, 6), fill=WG2)
        d.point((x, 9), fill=WG2)
        d.point((x + 1, 9), fill=WG2)
    return im


# ── 07 车床（侧视）──────────────────────────────────────────────────
def ic_lathe():
    im = new()
    d = ImageDraw.Draw(im)
    ramp(d, 1, 11, 14, 12, WG, CH, INK)                  # 床身
    ramp(d, 1, 5, 4, 11, HI, IV, IV3)                    # 床头箱
    d.rectangle([5, 6, 6, 10], fill=CH)                  # 卡盘
    d.rectangle([5, 7, 6, 7], fill=BO)                   # 卡爪（烧橙）
    d.rectangle([5, 9, 6, 9], fill=BO)
    ramp(d, 7, 8, 10, 9, HI, IV2, IV3)                   # 工件
    ramp(d, 11, 6, 13, 10, HI, IV, IV3)                  # 尾座
    box(d, 8, 10, 9, 11, CH, INK)                        # 刀架
    d.point((8, 10), fill=BO)
    d.point((2, 6), fill=BO)                             # 指示灯
    return im


# ── 08 电解池 ────────────────────────────────────────────────────────
def ic_cell():
    im = new()
    d = ImageDraw.Draw(im)
    # 槽体（象牙）
    d.rectangle([1, 5, 14, 14], fill=CH)
    d.rectangle([2, 6, 13, 13], fill=IV2)
    d.rectangle([2, 6, 2, 13], fill=HI)                  # 左受光
    # 电解液（烧橙 + 液面）
    d.rectangle([3, 9, 12, 12], fill=BO)
    d.rectangle([3, 9, 12, 9], fill=BO2)
    # 电极（暖炭，两根）
    d.rectangle([4, 3, 5, 11], fill=CH)
    d.rectangle([4, 3, 4, 11], fill=WG)
    d.rectangle([10, 3, 11, 11], fill=CH)
    d.rectangle([10, 3, 10, 11], fill=WG)
    # 接线端子（芥末黄 —— 第二点缀，只在这里出现）
    d.point((4, 2), fill=MU)
    d.point((11, 2), fill=MU)
    # 气泡（米白）
    d.point((7, 11), fill=HI)
    d.point((8, 10), fill=HI)
    return im


# ── 09 1970s 控制面板（新）─────────────────────────────────────────
def ic_panel():
    im = new()
    d = ImageDraw.Draw(im)
    # 面板底盘（象牙，带倒角色阶）
    d.rectangle([0, 2, 15, 13], fill=CH)
    d.rectangle([1, 3, 14, 12], fill=IV)
    d.rectangle([1, 3, 14, 3], fill=HI)
    d.rectangle([1, 12, 14, 12], fill=IV3)
    # 炭色视窗（1970s 面板的招牌）
    d.rectangle([2, 5, 9, 10], fill=INK)
    d.rectangle([3, 6, 8, 7], fill=BO2)                  # 窗口里一条橙
    d.rectangle([3, 9, 8, 9], fill=WG2)
    # 旋钮（暖灰 + 橙指针）
    d.ellipse([10, 4, 13, 8], fill=CH)
    d.ellipse([11, 5, 12, 7], fill=WG)
    d.point((11, 5), fill=BO)
    # 指示灯
    d.point((11, 10), fill=RD)
    d.point((13, 10), fill=MU)
    return im


# ── 10 1970s 操作台 / 机柜（新）─────────────────────────────────────
def ic_console():
    im = new()
    d = ImageDraw.Draw(im)
    # 柜体（象牙）
    d.rectangle([2, 5, 13, 14], fill=CH)
    d.rectangle([3, 6, 12, 13], fill=IV)
    d.rectangle([3, 6, 3, 13], fill=HI)
    d.rectangle([12, 6, 12, 13], fill=IV3)
    # 上部控制面板（炭色带）
    d.rectangle([3, 7, 12, 9], fill=CH)
    d.rectangle([4, 8, 10, 8], fill=BO2)
    d.point((11, 8), fill=RD)
    # 下部格栅
    for y in (11, 12):
        d.rectangle([5, y, 10, y], fill=IV3)
    # 底座
    d.rectangle([1, 14, 14, 14], fill=CH)
    return im


ICONS = [
    ("01_machine", ic_machine),
    ("02_cog", ic_cog),
    ("03_flask", ic_flask),
    ("04_cutter", ic_cutter),
    ("05_crucible", ic_crucible),
    ("06_units", ic_units),
    ("07_lathe", ic_lathe),
    ("08_cell", ic_cell),
    ("09_panel", ic_panel),
    ("10_console", ic_console),
]

os.makedirs(OUT, exist_ok=True)
small = []
for name, fn in ICONS:
    im = fn()
    im.save(os.path.join(OUT, name + "_16.png"))
    im.resize((S * UP, S * UP), Image.NEAREST).save(os.path.join(OUT, name + "_128.png"))
    small.append(im)

# 对比表：四列，暖色底（不用冷黑 —— 冷底会把象牙色衬得发灰）
PAD = 6
cell = S * UP
cols = 4
rows = (len(small) + cols - 1) // cols
W_ = cols * cell + (cols + 1) * PAD
H_ = rows * cell + (rows + 1) * PAD + (S + PAD * 2)
sheet = Image.new("RGBA", (W_, H_), (0x2A, 0x27, 0x23, 255))
for i, im in enumerate(small):
    r, c = divmod(i, cols)
    x = PAD + c * (cell + PAD)
    y = PAD + r * (cell + PAD)
    for by in range(0, cell, 16):
        for bx in range(0, cell, 16):
            col = ((0x45, 0x40, 0x39, 255) if ((bx // 16 + by // 16) % 2 == 0)
                   else (0x35, 0x31, 0x2C, 255))
            sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
    sheet.alpha_composite(im.resize((cell, cell), Image.NEAREST), (x, y))
y = PAD + rows * (cell + PAD)
for i, im in enumerate(small):
    sheet.alpha_composite(im, (PAD + i * (S + 6), y))
sheet.save(os.path.join(OUT, "_对比表.png"))

# 单出一张 1:1 的实尺寸条 —— 创造栏里就是这么大
strip = Image.new("RGBA", (len(small) * (S + 2) + 2, S + 4), (0x2A, 0x27, 0x23, 255))
for i, im in enumerate(small):
    strip.alpha_composite(im, (2 + i * (S + 2), 2))
strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(
    os.path.join(OUT, "_实尺寸条.png"))

print("生成完毕 ->", OUT)
for name, _ in ICONS:
    print("  %-12s" % name)
