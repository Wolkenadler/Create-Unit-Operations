# -*- coding: utf-8 -*-
"""模组图标 / 创造栏图标 —— **基岩合金材质 × 工业加工主题**。

用户 2026-10-03：「**包括创造物品栏的，但也要结合我们的工业加工主题**」。
⇒ 不改材质，改**画什么**：用基岩合金的色板去画"加工"本身。
   每版都出 **16x16（创造栏）+ 128x128（模组图标）** 两份。
"""
import os, sys, io, math
from PIL import Image, ImageDraw

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "图标")
SRC = os.path.join(ROOT, "预览", "基岩合金v2", "V4_starforged_white")
os.makedirs(OUT, exist_ok=True)

# 基岩合金 V4 色板（与最终贴图同一套）
R = [(0x14,0x17,0x1C),(0x1D,0x22,0x29),(0x28,0x2F,0x39),(0x35,0x3E,0x4B),
     (0x45,0x50,0x5F),(0x58,0x64,0x76),(0x6E,0x7C,0x90),(0x88,0x98,0xAD),
     (0xA6,0xB6,0xC9),(0xC6,0xD4,0xE2),(0xE4,0xEE,0xF6),(0xFD,0xFF,0xA8)]
def c(i, a=255):
    t = R[max(0, min(len(R)-1, i))]
    return (t[0], t[1], t[2], a)
CH  = (0x3A, 0x36, 0x31, 255)
IV  = (0xE6, 0xE1, 0xD3, 255)
IV3 = (0xBD, 0xB6, 0xA3, 255)
BO  = (0xC4, 0x60, 0x2A, 255)
BG  = (0x22, 0x20, 0x1E, 255)
CLEAR = (0, 0, 0, 0)


def gear16(glow=True, teeth=8):
    """16x16 的**合金齿轮**：8 齿 + 轮体 + 星辉轴孔。"""
    im = Image.new("RGBA", (16, 16), CLEAR)
    d = ImageDraw.Draw(im)
    for i in range(teeth):
        a = math.radians(i * (360.0 / teeth))
        tx = int(round(7.5 + 6.0 * math.cos(a)))
        ty = int(round(7.5 + 6.0 * math.sin(a)))
        d.rectangle([tx-1, ty-1, tx+2, ty+2], fill=c(0))          # 齿描边
        d.rectangle([tx, ty, tx+1, ty+1], fill=c(9))              # 齿面（亮）
    d.ellipse([0, 0, 15, 15], fill=c(0))
    d.ellipse([1, 1, 14, 14], fill=c(10))                          # 轮体亮
    d.ellipse([2, 2, 13, 13], fill=c(8))
    d.ellipse([3, 3, 12, 12], fill=c(6))                           # 向内做色阶
    d.ellipse([5, 5, 10, 10], fill=c(2))
    d.ellipse([6, 6, 9, 9], fill=c(0))
    d.ellipse([7, 7, 8, 8], fill=c(11) if glow else c(4))          # 轴孔：星辉
    return im


def ingot16():
    return Image.open(os.path.join(SRC, "final_ingot_16.png")).convert("RGBA")


def cutter16():
    """铣刀头：横圆柱 + 斜刃 + 合金端刃。"""
    im = Image.new("RGBA", (16, 16), CLEAR)
    d = ImageDraw.Draw(im)
    d.rectangle([3, 4, 11, 11], fill=c(0))
    d.rectangle([4, 5, 10, 10], fill=c(9))
    d.rectangle([4, 5, 10, 6], fill=c(10))
    d.rectangle([4, 9, 10, 10], fill=c(6))
    for x in (6, 8):
        d.line([(x, 6), (x-1, 9)], fill=c(4))
    d.rectangle([11, 6, 15, 9], fill=c(0))
    d.rectangle([12, 7, 15, 8], fill=c(3))
    d.rectangle([2, 4, 3, 11], fill=c(0))
    d.rectangle([3, 5, 3, 10], fill=c(11))                         # 端刃：星辉
    return im


def machine16():
    """机床剪影：底座 + 立柱 + 悬臂 + 合金刀头。"""
    im = Image.new("RGBA", (16, 16), CLEAR)
    d = ImageDraw.Draw(im)
    d.rectangle([1, 12, 14, 14], fill=c(0))
    d.rectangle([2, 13, 13, 13], fill=c(3))
    d.rectangle([9, 3, 14, 12], fill=c(0))
    d.rectangle([10, 4, 13, 11], fill=c(9))
    d.rectangle([12, 5, 12, 10], fill=c(6))
    d.rectangle([2, 4, 9, 6], fill=c(0))
    d.rectangle([3, 5, 8, 5], fill=c(10))
    d.rectangle([2, 7, 4, 9], fill=c(0))
    d.rectangle([2, 7, 3, 8], fill=c(11))
    d.rectangle([5, 10, 12, 11], fill=c(0))
    d.rectangle([6, 9, 9, 9], fill=c(10))
    return im


def scale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def center(base, im, dx=0, dy=0):
    b = base.copy()
    b.alpha_composite(im, ((b.width - im.width)//2 + dx, (b.height - im.height)//2 + dy))
    return b


def plate(inner=16, radius=16, frame=True):
    b = Image.new("RGBA", (inner*8, inner*8), CLEAR)
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([3, 3, b.width-4, b.height-4], radius=radius, fill=BG,
                        outline=c(8) if frame else None, width=3)
    return b


def panel128(sub):
    """1970s 面板 + 一个 16x16 的主体（放大 5 倍放上去）。"""
    N = 128
    b = Image.new("RGBA", (N, N), CLEAR)
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([2, 2, N-3, N-3], radius=10, fill=CH)
    d.rounded_rectangle([6, 6, N-7, N-7], radius=6, fill=IV)
    d.rectangle([6, N-22, N-7, N-7], fill=IV3)
    d.rectangle([16, 14, N-17, 30], fill=CH)
    d.rectangle([22, 19, N-40, 25], fill=BO)
    d.ellipse([N-34, 14, N-18, 30], fill=CH)
    d.ellipse([N-30, 18, N-22, 26], fill=(0x9A,0x94,0x8A,255))
    d.point((18, N-14), fill=(0xA3,0x3B,0x2A,255))
    b.alpha_composite(scale(sub, 5), (24, 34))
    return b


VARIANTS = [
    ("M1_gear",            lambda: gear16(),                lambda s: center(plate(), scale(s, 6))),
    ("M2_gear_noplate",    lambda: gear16(),                lambda s: center(Image.new("RGBA",(128,128),CLEAR), scale(s, 6))),
    ("M3_gear_ingot",      lambda: gear16(),                lambda s: center(center(plate(), scale(s, 5), dx=-14, dy=6),
                                                                    scale(ingot16(), 4), dx=30, dy=-26)),
    ("M4_gear_panel",      lambda: gear16(),                lambda s: panel128(s)),
    ("M5_cutter",          lambda: cutter16(),              lambda s: center(plate(), scale(s, 6))),
    ("M6_machine",         lambda: machine16(),             lambda s: center(plate(), scale(s, 6))),
]

tiles = []
for name, small_fn, logo_fn in VARIANTS:
    s = small_fn()
    logo = logo_fn(s)
    s.save(os.path.join(OUT, "icon_%s_16.png" % name))
    logo.save(os.path.join(OUT, "logo_%s_128.png" % name))
    s.resize((32, 32), Image.NEAREST).save(os.path.join(OUT, "logo_%s_32.png" % name))
    tiles.append((name, logo, s))
    print("  %-18s 16 / 128" % name)

# 对比表：上 = 128(×2)，下 = 16(×4) —— **下排才是它在创造栏里的真实观感**
Z, PAD, cols = 2, 8, 3
S = 128 * Z
SLOT = S
sheet = Image.new("RGBA", (cols*S + (cols+1)*PAD, 2*S + 3*PAD), (0x1A,0x18,0x16,255))
for i, (name, logo, s) in enumerate(tiles):
    r, col = divmod(i, cols)
    x = PAD + col*(S+PAD); y = PAD + r*(S+PAD)
    for by in range(0, S, 16):
        for bx in range(0, S, 16):
            k = (0x33,0x30,0x2C,255) if ((bx//16+by//16) % 2 == 0) else (0x28,0x26,0x23,255)
            sheet.paste(Image.new("RGBA", (16,16), k), (x+bx, y+by))
    sheet.alpha_composite(logo.resize((S, S), Image.NEAREST), (x, y))
sheet.save(os.path.join(OUT, "_图标对比2.png"))

# 单出一张 **16x16 实尺寸条**（创造栏里就那么大）
strip = Image.new("RGBA", (len(tiles)*20+4, 24), (0x1A,0x18,0x16,255))
for i, (name, logo, s) in enumerate(tiles):
    strip.alpha_composite(s, (4+i*20, 4))
strip.resize((strip.width*6, strip.height*6), Image.NEAREST).save(os.path.join(OUT, "_16实尺寸条.png"))
print("对比 -> 预览/图标/_图标对比2.png 与 _16实尺寸条.png")
