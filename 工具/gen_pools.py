# -*- coding: utf-8 -*-
"""
工具/gen_pools.py —— 《机械动力：工法》化学反应池 / 电解池 32x32 贴图生成器

产物只落在 预览/池子/ 下。不碰 src/、不注册物品、不构建。

UV 分区表来源
-------------
assets/create/models/block/basin/block.json（Create 6.0.10，原文见任务书）。
已用 `unzip -p libs/create-1.21.1-6.0.10.jar assets/create/textures/block/basin.png`
实测确认 A~E 五段分区完全覆盖模型采样到的全部 texel（五段内部透明像素数为 0）。

    A 外壳侧面      (0,0)-(8,7)    8x7   四面共用（Create 自己就是这么做的）
    B 外壳顶 / 底   (0,8)-(8,16)   8x8   up / down 共用同一 UV
    C 内胆侧面      (9,0)-(15,7)   6x7   模型 rotation 180
    D 内胆底/底座底 (9,9)-(15,15)  6x6   Interior.up rotation 90 与 Base.down 共用 -> 画成 90 度旋转对称
    E 底座侧面      (1,7)-(7,8)    6x1

注：A + E 在 32x32 里纵向相邻（A 占 v=0..7，E 占 v=7..8），拼起来正好是
    一整个「侧面」8x8 视图；即裁 (0,0)-(8,8) 就是方块的正侧面。这是 Create 的排版，
    不是巧合 —— 说明 A/E 的 2:1 texel 密度是一致设计过的。
"""

import os
import sys
import json
import zipfile
import datetime
import statistics
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def get_font(size=12):
    """优先用系统的中文字体，找不到就退回 PIL 内置位图字体。"""
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\simsun.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "池子")
JAR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

# ---------------------------------------------------------------- UV 分区表
REGIONS = {
    "A": (0, 0, 8, 7),      # 外壳侧面
    "B": (0, 8, 8, 16),     # 外壳顶 / 底
    "C": (9, 0, 15, 7),     # 内胆侧面
    "D": (9, 9, 15, 15),    # 内胆底 + 底座底
    "E": (1, 7, 7, 8),      # 底座侧面
}
REGION_NAME = {
    "A": "外壳侧面",
    "B": "外壳顶/底",
    "C": "内胆侧面",
    "D": "内胆底/底座底",
    "E": "底座侧面",
}
REGION_TINT = {
    "A": (229, 57, 53),
    "B": (67, 160, 71),
    "C": (30, 136, 229),
    "D": (251, 192, 45),
    "E": (171, 71, 188),
}

# ------------------------------------------------------------- 1970s 色板
# 直接来自任务书给的「真机做法」色板，一个字不改。
CREAM_HI, CREAM, CREAM_MID, CREAM_LO, CREAM_DEEP = (
    "#F2EEE3", "#E6E1D3", "#D5CFBE", "#BDB6A3", "#A29A86")
CHAR_HI, CHAR, CHAR_DEEP = "#4A453E", "#3A3631", "#26231F"
ORANGE, ORANGE_LO = "#C4602A", "#96481E"
MUSTARD = "#C29B3C"
OLIVE, OLIVE_DEEP = "#6B7350", "#4E5439"
SAFETY_RED = "#A33B2A"
# Create 原版 basin.png 的实测主色（照抄，保证"同一族"）
CR_G_1, CR_G_2, CR_G_3, CR_G_4, CR_G_5 = "#676161", "#595858", "#4F4F4F", "#3F3E42", "#303033"


def H(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


# ------------------------------------------------------------------ 风格
def make_style(key, kind):
    """返回 (style_dict, palette_char_map)。kind: 'react' | 'electro'"""
    body_metals = {
        # 机身（奶油 / 象牙 1970s 机箱漆）
        "cream": dict(body_hi=CREAM_HI, body=CREAM, body_mid=CREAM_MID,
                      body_lo=CREAM_LO, body_deep=CREAM_DEEP),
        # 机身（Create 冷灰工业铁）
        "grey": dict(body_hi=CR_G_1, body=CR_G_2, body_mid=CR_G_3,
                     body_lo=CR_G_4, body_deep=CR_G_5),
    }
    s = {}
    if key == "S1":          # ① 1970s 主导：奶油机身 + 暖炭面板
        s.update(body_metals["cream"])
        s.update(panel_hi=CHAR_HI, panel=CHAR, panel_deep=CHAR_DEEP)
        s.update(metal_hi="#D8D2C2", metal="#A8A292", metal_lo="#7C7768")
        s.update(accent=ORANGE, accent_lo=ORANGE_LO, accent2=MUSTARD)
    elif key == "S2":        # ② Create 主导：冷灰机身，1970s 只做点缀
        s.update(body_metals["grey"])
        s.update(panel_hi="#3A393D", panel="#303033", panel_deep="#222227")
        s.update(metal_hi="#8A8686", metal="#6E6A6A", metal_lo="#55524F")
        s.update(accent=ORANGE, accent_lo=ORANGE_LO, accent2=MUSTARD)
    elif key == "S3":        # ③ 冷暖对分：上奶油 / 下暖炭面板
        s.update(body_metals["cream"])
        s.update(panel_hi=CHAR_HI, panel=CHAR, panel_deep=CHAR_DEEP)
        s.update(metal_hi="#B0AA99", metal="#8E8878", metal_lo="#6A6558")
        s.update(accent=ORANGE, accent_lo=ORANGE_LO, accent2=MUSTARD)
        # 上三行奶油，下四行暖炭（在 grid_A 里按行替换）
        s["_split"] = True
    elif key == "S4":        # ④ 橄榄绿面板 + 芥末黄第二点缀
        s.update(body_metals["cream"])
        s.update(panel_hi="#7C8560", panel=OLIVE, panel_deep=OLIVE_DEEP)
        s.update(metal_hi="#C6C0AE", metal="#9C9686", metal_lo="#726D60")
        s.update(accent=MUSTARD, accent_lo="#96762A", accent2=ORANGE)
    elif key == "S5":        # ⑤ 橙色面积对比（实验档：故意把橙铺开）
        s.update(body_metals["cream"])
        s.update(panel_hi=ORANGE, panel=ORANGE_LO, panel_deep="#5E2C11")
        s.update(metal_hi="#D8D2C2", metal="#A8A292", metal_lo="#7C7768")
        s.update(accent=ORANGE, accent_lo=ORANGE_LO, accent2=MUSTARD)
    else:
        raise ValueError(key)

    if kind == "react":      # 反应池：试剂 = 深档烧橙液（压暗，避免橙色铺开变卡通）
        s.update(liq_hi="#B0511F", liq="#8A3D14", liq_lo="#5E2A0E")
    else:                    # 电解池：电解液 = 橄榄绿（压到最暗一档）
        s.update(liq_hi="#6B7350", liq="#505639", liq_lo="#363B26")

    s["red"] = SAFETY_RED

    pal = {
        "H": H(s["body_hi"]), "B": H(s["body"]), "M": H(s["body_mid"]),
        "L": H(s["body_lo"]), "D": H(s["body_deep"]),
        "p": H(s["panel_hi"]), "q": H(s["panel"]), "Q": H(s["panel_deep"]),
        "m": H(s["metal_hi"]), "n": H(s["metal"]), "o": H(s["metal_lo"]),
        "a": H(s["accent"]), "A": H(s["accent_lo"]), "y": H(s["accent2"]),
        "g": H(s["liq_hi"]), "G": H(s["liq"]), "h": H(s["liq_lo"]),
        "r": H(s["red"]), ".": (0, 0, 0, 0),
    }
    return s, pal


def paint(rows, pal):
    h, w = len(rows), len(rows[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        assert len(row) == w, (row, w)
        for x, ch in enumerate(row):
            px[x, y] = pal[ch]
    return im


# --------------------------------------------------------------- 五个分区
def grid_A(kind):
    """外壳侧面 8x7（四面共用）。row0 = 模型顶部。"""
    if kind == "react":
        # 顶部机构带：一条横贯的加料口 / 搅拌轴接口法兰（连续亮金属座）
        mech = "qmnnnnmq"
        panel = "qmppppmq"
    else:
        # 顶部机构带：两端接线端子 + 中央 4px 绝缘子座（母排从这里引下）
        mech = "qmQQQQmq"
        # 面板带：x4 一颗 1px 安全红指示灯
        panel = "qmpprppq"
    return [
        "HHHHHHHH",   # row0 池口沿高光
        mech,         # row1 顶部机构带（反应池=加料口法兰 / 电解池=端子+绝缘子座）
        panel,        # row2 上面板：亮档分缝 + 铆钉（电解池多一颗红灯）
        "QmqqqqmQ",   # row3 视窗上框 + 角螺栓（凹进去一档 = 视窗是嵌进去的）
        "QggggggQ",   # row4 视窗玻璃（亮档 = 液面受光）
        "QhhhhhhQ",   # row5 视窗玻璃（暗档 = 池内深处）
        "QQnnnnQQ",   # row6 底部出料口法兰（nnnn = 管口亮环），兼作池底压重带
    ]


def grid_B():
    """外壳顶 / 底 8x8。池口沿 + 螺栓 + 内凹面（内凹面实际被内胆遮住）。"""
    return [
        "HHHHHHHH",
        "HMMmmMMH",
        "HMQQQQMH",
        "HmQQQQmH",
        "HmQQQQmH",
        "HMQQQQMH",
        "HMMmmMMH",
        "HHHHHHHH",
    ]


def grid_C(kind):
    """内胆侧面 6x7，按「游戏里看到的样子」设计；存图集时会整体转 180（模型 rotation 180）。"""
    return [
        "QQQQQQ",   # 池口内沿阴影（最深）
        "qqqqqq",   # 干燥内壁
        "qqLLqq",   # 内壁分缝 / 水垢带（有序 2px，不是随机噪点）
        "gggggg",   # 液位线
        "GGGGGG",   # 液体
        "GGGGGG",   # 液体
        "hhhhhh",   # 深处更暗
    ]


def grid_D():
    """内胆底 + 底座底 6x6。必须 90 度旋转对称（同一区域被 rotation 90 和无旋转两处引用）。"""
    return [
        "QQQQQQ",
        "QMMMMQ",
        "QMnnMQ",
        "QMnnMQ",
        "QMMMMQ",
        "QQQQQQ",
    ]


def grid_E():
    """底座侧面 6x1：一圈法兰，两端各一块 2px 压板。"""
    return ["mmnnmm"]


# --------------------------------------------------------------- 图集组装
def build_atlas(style_key, kind):
    s, pal = make_style(style_key, kind)
    atlas = Image.new("RGBA", (32, 32), (0, 0, 0, 0))

    a = paint(grid_A(kind), pal)
    b = paint(grid_B(), pal)
    d = paint(grid_D(), pal)
    if s.get("_split"):
        # 冷暖对分：机身(B 池口沿 / D 池底)走奶油，面板(A 池壁)走暖炭。
        # 再让 A 的顶部两行（池口沿 + 机构带底）回到奶油，形成清清楚楚的一条水平分界。
        for im, mapping in ((b, {"Q": "L", "M": "H"}), (d, {"Q": "M", "M": "H"})):
            px = im.load()
            for y in range(im.size[1]):
                for x in range(im.size[0]):
                    r, g, bl, al = px[x, y]
                    for src, dst in mapping.items():
                        if (r, g, bl) == pal[src][:3]:
                            px[x, y] = pal[dst]
                            break
        px = a.load()
        for y in (1, 2):                        # A row1 机构带底 + row2 面板 -> 整块换奶油
            for x in range(8):
                if px[x, y][:3] == pal["q"][:3]:
                    px[x, y] = pal["M"]
                elif px[x, y][:3] == pal["p"][:3]:
                    px[x, y] = pal["H"]
    atlas.alpha_composite(a, (REGIONS["A"][0], REGIONS["A"][1]))
    atlas.alpha_composite(b, (REGIONS["B"][0], REGIONS["B"][1]))

    c = paint(grid_C(kind), pal).transpose(Image.ROTATE_180)   # 模型 rotation 180
    atlas.alpha_composite(c, (REGIONS["C"][0], REGIONS["C"][1]))

    atlas.alpha_composite(d, (REGIONS["D"][0], REGIONS["D"][1]))
    atlas.alpha_composite(paint(grid_E(), pal), (REGIONS["E"][0], REGIONS["E"][1]))
    return atlas


# --------------------------------------------------- 按模型 UV 拼六面视图
def atlas_region(atlas, name):
    return atlas.crop(REGIONS[name])


def face_views(atlas):
    """按 basin/block.json 的 UV + rotation 逐面拼装。返回 {面名: 8x8 Image}。
    每一面都是 8x8 texel = 16x16 模型像素，密度与图集一致（1 texel = 2 模型单位）。"""
    side = atlas.crop((0, 0, 8, 8))          # A(8x7) + E(6x1) 天然拼成一个正侧面

    top = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    top.alpha_composite(atlas_region(atlas, "B"), (0, 0))
    interior = atlas_region(atlas, "D").transpose(Image.ROTATE_90)   # Interior.up rotation 90
    top.alpha_composite(interior, (1, 1))

    bottom = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    bottom.alpha_composite(atlas_region(atlas, "B"), (0, 0))
    bottom.alpha_composite(atlas_region(atlas, "D"), (1, 1))         # Base.down 无 rotation

    return {
        "up": top,
        "down": bottom,
        "north": side, "south": side, "east": side, "west": side,
    }


# --------------------------------------------------------------- 量化指标
def lum(c):
    return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255.0


def metrics(img):
    """在 A~E 五段分区内、只统计不透明 texel。
    孤立像素率 = 8 邻域内没有任何同色邻居的像素占比（定义见预览台底部说明）。
    暗占比     = 相对亮度 < 0.5 的占比。
    不对每个分区单独计算 -> 不对每个分区单独计算，跨分区不互相做邻居（分区之间本来就不相连）。
    """
    px = img.load()
    tot = iso = dark = 0
    cols = Counter()
    lums = []
    for name, (x0, y0, x1, y1) in REGIONS.items():
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b, al = px[x, y]
                if al < 128:
                    continue
                tot += 1
                cols[(r, g, b)] += 1
                L = lum((r, g, b))
                lums.append(L)
                if L < 0.5:
                    dark += 1
                same = False
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if not (x0 <= nx < x1 and y0 <= ny < y1):
                            continue
                        p = px[nx, ny]
                        if p[3] >= 128 and p[:3] == (r, g, b):
                            same = True
                            break
                    if same:
                        break
                if not same:
                    iso += 1
    return {
        "opaque": tot,
        "unique": len(cols),
        "iso": round(iso / tot, 4) if tot else 0.0,
        "dark": round(dark / tot, 4) if tot else 0.0,
        "lum_med": round(statistics.median(lums), 3) if lums else 0.0,
    }


# ------------------------------------------------------------- 分区调试图
def debug_map(atlas, title):
    up = 8
    W = 32 * up
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    px = img.load()
    for y in range(W):
        for x in range(W):
            c = 0x33 if ((x // up + y // up) % 2 == 0) else 0x28
            px[x, y] = (c, c, c, 255)
    big = atlas.resize((W, W), Image.NEAREST)
    img.alpha_composite(big)

    ov = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for name, (x0, y0, x1, y1) in REGIONS.items():
        t = REGION_TINT[name]
        od.rectangle([x0 * up, y0 * up, x1 * up - 1, y1 * up - 1],
                     fill=(t[0], t[1], t[2], 96), outline=(255, 255, 255, 235), width=2)
    img.alpha_composite(ov)

    font = get_font(12)
    d = ImageDraw.Draw(img)
    for name, (x0, y0, x1, y1) in REGIONS.items():
        # 太矮的分区（E 只有 1 texel 高）标签往右挪，免得压到下面分区的标签
        lx = x0 * up + 3 + (20 if (y1 - y0) <= 2 else 0)
        d.rectangle([lx, y0 * up + 3, lx + 14, y0 * up + 17], fill=(0, 0, 0, 235))
        d.text((lx + 3, y0 * up + 5), name, fill=(255, 255, 255, 255), font=font)

    lines = ["半透明色块 = 该分区在 32x32 画布上的实际覆盖范围；白框 = 分区边界。未着色区域模型不采样。",
             "棋盘格 = 图集未使用区（Create 的 basin.png 也有一块 12x12 未使用区，位于 (2,18)-(14,30)）。",
             "A+E 在画布上纵向相邻，拼起来正好是一整个方块正侧面 —— 这是 Create 的排版，不是巧合。"]
    fw = font.getbbox("中")[2]  # 中文按全角估算宽度
    pad = 16 + len("ABCDE") * 15 + 12 + len(lines) * 16 + 10
    width = max(W, 20 + max(fw * len(s) for s in lines))
    out = Image.new("RGBA", (width, W + pad), (0x18, 0x18, 0x18, 255))
    out.alpha_composite(img, (0, 0))
    td = ImageDraw.Draw(out)
    y = W + 8
    td.text((10, y), title, fill=(255, 255, 255, 255), font=font)
    y += 20
    for name in "ABCDE":
        t = REGION_TINT[name]
        x0, y0, x1, y1 = REGIONS[name]
        td.rectangle([10, y, 24, y + 13], fill=t)
        td.text((32, y + 1),
                "%s  %s   %d x %d   @(%d,%d)-(%d,%d)"
                % (name, REGION_NAME[name], x1 - x0, y1 - y0, x0, y0, x1, y1),
                fill=(230, 230, 230, 255), font=font)
        y += 15
    y += 8
    for s in lines:
        td.text((10, y), s, fill=(180, 180, 180, 255), font=font)
        y += 16
    return out


# ------------------------------------------------------------------- 工具
def debug_small(atlas):
    """预览台内嵌用的紧凑分区标注（128x128，只有色块+边框，没有图例）。"""
    up = 4
    W = 32 * up
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    px = img.load()
    for y in range(W):
        for x in range(W):
            c = 0x33 if ((x // up + y // up) % 2 == 0) else 0x28
            px[x, y] = (c, c, c, 255)
    img.alpha_composite(atlas.resize((W, W), Image.NEAREST))
    od = ImageDraw.Draw(img)
    for name, (x0, y0, x1, y1) in REGIONS.items():
        t = REGION_TINT[name]
        od.rectangle([x0 * up, y0 * up, x1 * up - 1, y1 * up - 1],
                     fill=(t[0], t[1], t[2], 96), outline=(255, 255, 255, 235), width=1)
    return img.convert("P", palette=Image.ADAPTIVE, colors=128)


def checker_bg(size, cell=16, a=(0x33, 0x30, 0x2C, 255), b=(0x28, 0x26, 0x23, 255)):
    im = Image.new("RGBA", size, a)
    px = im.load()
    for y in range(size[1]):
        for x in range(size[0]):
            if (x // cell + y // cell) % 2:
                px[x, y] = b
    return im


def load_create(rel):
    with zipfile.ZipFile(JAR) as z:
        with z.open("assets/create/textures/block/%s.png" % rel) as f:
            return Image.open(f).convert("RGBA")


# -------------------------------------------------------------------- 主
VARIANTS = [
    ("R1", "react",   "S1", "1970s 主导：奶油机身 + 暖炭面板"),
    ("R2", "react",   "S2", "Create 主导：冷灰机身，1970s 只做点缀"),
    ("R3", "react",   "S3", "冷暖对分：上奶油 / 下暖炭"),
    ("R4", "react",   "S4", "橄榄绿面板 + 芥末黄第二点缀"),
    ("R5", "react",   "S5", "橙色面积放大（对照实验）"),
    ("E1", "electro", "S1", "1970s 主导：奶油机身 + 暖炭面板"),
    ("E2", "electro", "S2", "Create 主导：冷灰机身，1970s 只做点缀"),
    ("E3", "electro", "S3", "冷暖对分：上奶油 / 下暖炭"),
    ("E4", "electro", "S4", "橄榄绿面板 + 芥末黄第二点缀"),
    ("E5", "electro", "S5", "橙色面积放大（对照实验）"),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    assert os.path.exists(JAR), JAR
    data = {
        "generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "generator": "工具/gen_pools.py",
        "regions": {k: list(v) for k, v in REGIONS.items()},
        "variants": [],
    }

    # ---- 对照组：Create 原版
    basin = load_create("basin")
    iron = load_create("industrial_iron_block")

    # 先核一遍 UV 分区表（顶回来用的证据）
    bpx = basin.load()
    tr = {k: sum(1 for y in range(v[1], v[3]) for x in range(v[0], v[2])
                 if bpx[x, y][3] < 128) for k, v in REGIONS.items()}
    all_tr = sum(1 for y in range(32) for x in range(32) if bpx[x, y][3] < 128)
    print("=" * 78)
    print("basin.png 实测：尺寸 %s，透明像素共 %d（%.2f%%）"
          % (basin.size, all_tr, all_tr / 1024 * 100))
    print("  A~E 五段分区内透明像素数：%s  -> %s"
          % (tr, "分区内全不透明，UV 分区表成立" if sum(tr.values()) == 0 else "!! 分区内有透明，需复查"))
    dead = [(x, y) for y in range(32) for x in range(32) if bpx[x, y][3] < 128]
    if dead:
        xs = [p[0] for p in dead]; ys = [p[1] for p in dead]
        print("  透明像素包围盒：(%d,%d)-(%d,%d) = %dx%d，全部落在模型不采样的死区"
              % (min(xs), min(ys), max(xs) + 1, max(ys) + 1,
                 max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    m_basin = metrics(basin)
    m_iron = metrics(iron)
    print("  basin.png  指标：孤立率 %.4f / 用色 %d / 暗占比 %.3f / 亮度中位 %.3f"
          % (m_basin["iso"], m_basin["unique"], m_basin["dark"], m_basin["lum_med"]))
    print("  industrial_iron_block.png 指标：孤立率 %.4f / 用色 %d / 暗占比 %.3f / 亮度中位 %.3f"
          % (m_iron["iso"], m_iron["unique"], m_iron["dark"], m_iron["lum_med"]))
    print("=" * 78)

    data["baseline"] = {"basin": m_basin, "iron": m_iron, "basin_transparent": all_tr}

    # 对照基准拼图
    ck = checker_bg((2 * 512 + 3 * 12, 512 + 2 * 12), 32)
    ck.alpha_composite(basin.resize((512, 512), Image.NEAREST), (12, 12))
    ck.alpha_composite(iron.resize((512, 512), Image.NEAREST), (512 + 24, 12))
    d = ImageDraw.Draw(ck)
    f = get_font(12)
    d.text((12, 512 + 20), "create:block/basin  32x32  16x", fill=(255, 255, 255, 255), font=f)
    d.text((512 + 24, 512 + 20), "create:block/industrial_iron_block  16x16  16x",
           fill=(255, 255, 255, 255), font=f)
    ck.save(os.path.join(OUT, "_对照_Create基准.png"))

    # ---- 各变体
    rows = []
    tiles = []
    for vid, kind, skey, note in VARIANTS:
        atlas = build_atlas(skey, kind)
        m = metrics(atlas)
        pool = "化学反应池" if kind == "react" else "电解池"
        atlas.save(os.path.join(OUT, "%s_32.png" % vid))
        atlas.resize((128, 128), Image.NEAREST).save(os.path.join(OUT, "%s_128.png" % vid))
        dbg = debug_map(atlas, "%s  %s  (%s)  ——  32x32 图集 + A~E 分区覆盖" % (vid, pool, skey))
        # 平面色块图，量化到 64 色几乎无损，但体积能小一个数量级（预览台要 base64 内联）
        dbg.convert("P", palette=Image.ADAPTIVE, colors=64).save(
            os.path.join(OUT, "%s_分区调试.png" % vid))
        debug_small(atlas).save(os.path.join(OUT, "%s_分区标注.png" % vid))

        fv = face_views(atlas)
        side = fv["north"]
        side.resize((128, 128), Image.NEAREST).save(os.path.join(OUT, "%s_16.png" % vid))
        tiles.append((vid, pool, note, side))

        rows.append(dict(id=vid, pool=pool, kind=kind, style=skey, note=note, metrics=m))
        print("  %-3s %-5s %-3s  孤立率 %.4f  用色 %2d  暗占比 %.3f  亮度中位 %.3f"
              % (vid, pool, skey, m["iso"], m["unique"], m["dark"], m["lum_med"]))

    data["variants"] = rows

    # ---- _单张对比.png / _2x2平铺对比.png（沿用 块外观5 的命名与版式）
    UP, PAD, COLS = 128, 12, 5
    n = len(tiles)
    rr = (n + COLS - 1) // COLS
    sheet = Image.new("RGBA", (COLS * UP + (COLS + 1) * PAD,
                               rr * (UP + 34) + (rr + 1) * PAD), (0x1A, 0x18, 0x16, 255))
    ds = ImageDraw.Draw(sheet)
    for i, (vid, pool, note, side) in enumerate(tiles):
        c, r = i % COLS, i // COLS
        x, y = PAD + c * (UP + PAD), PAD + r * (UP + 34 + PAD)
        sheet.alpha_composite(checker_bg((UP, UP), 16), (x, y))
        sheet.alpha_composite(side.resize((UP, UP), Image.NEAREST), (x, y))
        ds.text((x, y + UP + 4), "%s %s" % (vid, pool), fill=(255, 255, 255, 255), font=f)
        ds.text((x, y + UP + 17), note[:22], fill=(170, 170, 170, 255), font=f)
    sheet.save(os.path.join(OUT, "_单张对比.png"))

    U2 = 64
    S2 = U2 * 2
    ts = Image.new("RGBA", (COLS * S2 + (COLS + 1) * PAD,
                            rr * (S2 + 34) + (rr + 1) * PAD), (0x1A, 0x18, 0x16, 255))
    dt = ImageDraw.Draw(ts)
    for i, (vid, pool, note, side) in enumerate(tiles):
        c, r = i % COLS, i // COLS
        x, y = PAD + c * (S2 + PAD), PAD + r * (S2 + 34 + PAD)
        unit = side.resize((U2, U2), Image.NEAREST)
        for ty in range(2):
            for tx in range(2):
                ts.alpha_composite(unit, (x + tx * U2, y + ty * U2))
        dt.text((x, y + S2 + 4), "%s %s  侧面 2x2 平铺" % (vid, pool),
                fill=(255, 255, 255, 255), font=f)
    ts.save(os.path.join(OUT, "_2x2平铺对比.png"))

    with open(os.path.join(OUT, "_数据.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=1)

    print()
    print("=" * 90)
    print("%-4s %-6s %-4s | %-9s %-6s %-8s %-9s | %s"
          % ("变体", "池子", "风格", "孤立像素率", "用色数", "暗占比", "亮度中位", "判据"))
    print("-" * 90)
    for r in rows:
        m = r["metrics"]
        v1 = "OK " if m["iso"] <= 0.0664 else "FAIL"
        v2 = "OK " if 7 <= m["unique"] <= 42 else "FAIL"
        print("%-4s %-6s %-4s | %-9.4f %-6d %-8.3f %-9.3f | 孤立%s 用色%s"
              % (r["id"], "反应" if r["kind"] == "react" else "电解", r["style"],
                 m["iso"], m["unique"], m["dark"], m["lum_med"], v1, v2))
    print("-" * 90)
    print("%-4s %-6s %-4s | %-9.4f %-6d %-8.3f %-9.3f | Create 原版基准"
          % ("基准", "basin", "-", m_basin["iso"], m_basin["unique"],
             m_basin["dark"], m_basin["lum_med"]))
    print("=" * 90)
    print("产物 -> 预览/池子/  (%d 个变体 x 4 张 + 2 张总对比 + 1 张基准)" % len(rows))


if __name__ == "__main__":
    main()
