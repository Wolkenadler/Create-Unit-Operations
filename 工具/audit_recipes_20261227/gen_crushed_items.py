# -*- coding: utf-8 -*-
"""
生成非金属三矿的粗矿中间物贴图（16×16 RGBA PNG）
===================================================
只写三个新文件（不触碰任何既有贴图）：
  assets/unit_operations/textures/item/crushed_fluorite.png
  assets/unit_operations/textures/item/crushed_borax.png
  assets/unit_operations/textures/item/crushed_apatite.png

像素风格对齐既有 crushed_*.png：两三块不规则碎矿，5 色明暗阶梯、硬边透明底。
不依赖 PIL，只用标准库 struct + zlib。

用法： python 工具/audit_recipes_20261227/gen_crushed_items.py
"""
import os
import struct
import zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TEX_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "item")


def write_png(path, pixels):
    """pixels: 16 行 × 16 列，每格 (r, g, b, a)。"""
    h = len(pixels)
    w = len(pixels[0])
    raw = bytearray()
    for row in pixels:
        raw.append(0)  # filter: None
        for (r, g, b, a) in row:
            raw.extend((r, g, b, a))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def build(palette, rows):
    assert len(rows) == 16, len(rows)
    out = []
    for row in rows:
        assert len(row) == 16, (row, len(row))
        out.append([palette.get(ch, (0, 0, 0, 0)) if ch != "." else (0, 0, 0, 0) for ch in row])
    return out


# 萤石：紫 / 青晶粒
FLUORITE = {
    "1": (208, 186, 244, 255),   # 浅紫高光
    "2": (168, 126, 220, 255),   # 紫
    "3": (122, 82, 176, 255),    # 深紫
    "4": (78, 150, 178, 255),    # 青
    "5": (40, 84, 116, 255),     # 深青阴影
}
FLUORITE_ROWS = [
    "................",
    "................",
    "....11..........",
    "...1223.........",
    "...12334........",
    "..1123445..11...",
    "..1223345.1223..",
    "...23345..2334..",
    "....345....34...",
    "................",
    ".......11.......",
    "......1223......",
    ".....123345.....",
    ".....23345......",
    "......345.......",
    ".......5........",
]

# 硼砂：白 / 浅蓝灰
BORAX = {
    "1": (226, 232, 240, 255),   # 白高光
    "2": (198, 206, 216, 255),   # 浅灰
    "3": (166, 178, 192, 255),   # 蓝灰
    "4": (132, 146, 164, 255),   # 深蓝灰
    "5": (96, 110, 128, 255),    # 阴影
}
BORAX_ROWS = [
    "................",
    "................",
    "...11...........",
    "..1122...11.....",
    "..1223..1223....",
    "..2234..2334....",
    "...345...34.....",
    "................",
    "................",
    ".....11.........",
    "....1223........",
    "....2334...11...",
    ".....345..1223..",
    "......45..234...",
    "...........4....",
    "................",
]

# 磷灰石：绿 / 青
APATITE = {
    "1": (200, 226, 190, 255),   # 浅绿高光
    "2": (158, 198, 160, 255),   # 绿
    "3": (112, 164, 132, 255),   # 深绿
    "4": (68, 156, 164, 255),    # 青
    "5": (40, 96, 100, 255),     # 深青阴影
}
APATITE_ROWS = [
    "................",
    "................",
    ".....11.........",
    "....1223........",
    "....12334...11..",
    "...112344..122..",
    "...122345.1234..",
    "....2334..234...",
    ".....345...4....",
    "................",
    "...11...........",
    "..1224..........",
    "..2334..........",
    "...34...........",
    "....5...........",
    "................",
]


def main():
    items = [
        ("crushed_fluorite.png", FLUORITE, FLUORITE_ROWS),
        ("crushed_borax.png", BORAX, BORAX_ROWS),
        ("crushed_apatite.png", APATITE, APATITE_ROWS),
    ]
    for name, pal, rows in items:
        path = os.path.join(TEX_DIR, name)
        write_png(path, build(pal, rows))
        print("wrote", path)


if __name__ == "__main__":
    main()
