#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_research_desk_assets.py —— 木质研究桌（research_desk）方块贴图 / 模型 / 全屏木质背景贴图（幂等）。

产出（全部写 src/main/resources）：
  assets/unit_operations/textures/block/research_desk_{top,north,east,south,west,bottom}.png  16×16
  assets/unit_operations/textures/gui/research_desk_bg.png                                  64×64 可平铺深胡桃木板
  assets/unit_operations/models/block/research_desk.json    单个 16³ element，6 面各整张 16×16
  assets/unit_operations/models/item/research_desk.json     parent = unit_operations:block/research_desk
  assets/unit_operations/blockstates/research_desk.json     facing 四向 0/90/180/270
  data/unit_operations/loot_table/blocks/research_desk.json 自掉
  data/unit_operations/recipe/craft_research_desk.json      3 木板 + 书 + 2 木棍 → 1（零门禁）
  data/minecraft/tags/block/mineable/axe.json               追加 research_desk
  data/minecraft/tags/block/mineable/pickaxe.json           追加 research_desk

设计源 = 预览/木质研究桌-20261228/_work/texgen.py 的 6 张 bench_* 像素面（逐字数搬入，
不读 预览/、不落 base64）；每张 16×16 逐面手绘：3–7 色 / 逐通道 ≤238 / 孤立像素 0。
运行：python 工具/gen_research_desk_assets.py
"""
import json
import os
import struct
import sys
import zlib

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "src", "main", "resources")
ASSETS = os.path.join(RES, "assets", "unit_operations")
DATA = os.path.join(RES, "data", "unit_operations")

# ── 色板（与预览 texgen.PALETTE 的方块面用色逐字一致）─────────────────────────
PALETTE = {
    "WOOD_S": "#4e2e18", "WOOD_D": "#6b4223", "WOOD_B": "#8f5a30",
    "WOOD_L": "#ad7440", "WOOD_H": "#c48a50",
    "PAPER": "#e8dec0", "INK": "#2c3a55",
    "BRASS": "#d9b24c", "BRASS_H": "#ecd282",
}
CHAR = {"s": "WOOD_S", "d": "WOOD_D", "b": "WOOD_B", "l": "WOOD_L", "h": "WOOD_H",
        "P": "PAPER", "k": "INK", "r": "BRASS", "y": "BRASS_H"}


def hex_rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


class Canvas:
    def __init__(self, w=16, h=16, fill=None):
        self.w, self.h = w, h
        self.px = [[fill] * w for _ in range(h)]

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = ch

    def rect(self, x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, ch)

    def hline(self, y, x0, x1, ch):
        for x in range(x0, x1 + 1):
            self.put(x, y, ch)

    def vline(self, x, y0, y1, ch):
        for y in range(y0, y1 + 1):
            self.put(x, y, ch)

    def clean_isolated(self, max_pass=8):
        order = ((0, -1), (-1, 0), (1, 0), (0, 1))
        for _ in range(max_pass):
            changed = False
            snap = [row[:] for row in self.px]
            for y in range(self.h):
                for x in range(self.w):
                    ch = snap[y][x]
                    nb = [snap[y + dy][x + dx] for dx, dy in order
                          if 0 <= x + dx < self.w and 0 <= y + dy < self.h]
                    if ch in nb:
                        continue
                    best, best_n = None, -1
                    for c in nb:
                        n = nb.count(c)
                        if n > best_n:
                            best, best_n = c, n
                    if best is not None and best != ch:
                        self.px[y][x] = best
                        changed = True
            if not changed:
                return

    def rows(self):
        return ["".join(r) for r in self.px]


def planks(c, x0, y0, x1, y1, seams=(8, 4, 10, 6), light="l", base="b", seam="d", top="h"):
    band = 0
    y = y0
    while y <= y1:
        yb = min(y + 3, y1)
        c.hline(y, x0, x1, top)
        for yy in range(y + 1, yb):
            c.hline(yy, x0, x1, light if yy == y + 1 else base)
        if yb > y:
            c.hline(yb, x0, x1, seam)
        if y + 2 <= yb - 1:
            sx = x0 + 1 + (band * 2) % 3
            k = 0
            while sx + 2 <= x1 - 1:
                if k % 2 == 0:
                    c.put(sx, y + 1, base); c.put(sx + 1, y + 1, base)
                    c.put(sx, y + 2, top); c.put(sx + 1, y + 2, top)
                sx += 5
                k += 1
        if yb - y >= 2:
            vx = x0 + (seams[band % len(seams)] % max(1, x1 - x0))
            if x0 <= vx <= x1:
                for yy in range(y, yb):
                    c.put(vx, yy, seam)
        y = yb + 1
        band += 1
    c.clean_isolated()


def _plank_rows(c, seams, grain_l=((2, 9, 13), (3, 10), (1, 8, 12), (4, 11))):
    for i in range(4):
        y = i * 4
        c.hline(y, 0, 15, "h")
        c.hline(y + 1, 0, 15, "l")
        c.hline(y + 2, 0, 15, "b")
        c.hline(y + 3, 0, 15, "d")
        for x in grain_l[i]:
            if x + 1 <= 14:
                c.put(x, y + 1, "b"); c.put(x + 1, y + 1, "b")
        sx = 1 + i
        while sx + 2 <= 14:
            c.put(sx, y + 2, "h"); c.put(sx + 1, y + 2, "h")
            sx += 9
        vx = seams[i]
        for yy in range(y, y + 3):
            c.put(vx, yy, "d")


def tex_bench_top():
    c = Canvas(fill="b")
    _plank_rows(c, seams=(11, 4, 12, 6))
    for (x, y) in ((11, 0), (2, 10), (7, 12)):
        c.put(x, y, "d"); c.put(x + 1, y, "d")
    c.rect(9, 7, 10, 8, "k")
    c.rect(1, 2, 7, 8, "P")
    c.rect(1, 1, 2, 2, "r")
    c.hline(3, 2, 6, "k")
    c.rect(2, 5, 3, 6, "k")
    c.hline(5, 5, 6, "k")
    c.hline(7, 2, 6, "k")
    c.hline(2, 12, 13, "r")
    c.rect(12, 3, 13, 4, "k")
    c.hline(10, 9, 10, "r")
    c.hline(10, 11, 13, "k")
    c.rect(12, 9, 14, 10, "k")
    c.rect(13, 11, 14, 14, "k")
    c.hline(14, 1, 10, "r")
    c.clean_isolated()
    return c.rows()


def _drawer_frame(c, x0, y0, x1, y1):
    c.rect(x0, y0, x1, y1, "d")
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, "l")


def _sides_top_band(c, b_left, d_left, chip=None):
    c.hline(0, 0, 15, "h")
    c.hline(1, 0, 15, "l")
    for x in b_left:
        c.put(x, 1, "b"); c.put(x + 1, 1, "b")
    c.hline(2, 0, 15, "b")
    for x in d_left:
        c.put(x, 2, "d"); c.put(x + 1, 2, "d")
    c.hline(3, 0, 15, "d")
    if chip:
        c.rect(chip[0], chip[1], chip[0] + 1, chip[1] + 1, "s")


def _strip_bottom(c, y0):
    c.rect(0, y0, 2, 15, "d")
    c.rect(13, y0, 15, 15, "d")
    c.rect(3, y0, 12, 15, "s")


def tex_bench_north():
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(3, 10), d_left=(6, 12), chip=(8, 2))
    c.rect(0, 4, 15, 12, "d")
    _drawer_frame(c, 1, 4, 14, 12)
    for (x, y) in ((3, 6), (10, 6), (3, 10), (10, 10)):
        c.put(x, y, "b"); c.put(x + 1, y, "b")
    c.hline(8, 6, 9, "r")
    c.hline(9, 6, 9, "y")
    _strip_bottom(c, 13)
    c.clean_isolated()
    return c.rows()


def tex_bench_south():
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(5,), d_left=(9,), chip=None)
    c.rect(0, 4, 15, 11, "d")
    _drawer_frame(c, 1, 4, 14, 7)
    c.hline(5, 6, 7, "r"); c.hline(6, 6, 7, "y")
    _drawer_frame(c, 1, 8, 14, 11)
    c.hline(9, 8, 9, "r"); c.hline(10, 8, 9, "y")
    c.hline(5, 3, 4, "b"); c.hline(5, 10, 11, "b")
    c.hline(9, 3, 4, "b"); c.hline(9, 11, 12, "b")
    _strip_bottom(c, 12)
    c.clean_isolated()
    return c.rows()


def tex_bench_east():
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(4,), d_left=(11,), chip=None)
    c.rect(0, 4, 15, 12, "d")
    _drawer_frame(c, 1, 4, 14, 12)
    for x in (4, 11):
        c.vline(x, 6, 7, "b")
        c.vline(x, 10, 11, "b")
    c.hline(6, 6, 9, "r")
    c.hline(7, 6, 9, "y")
    c.rect(7, 10, 8, 11, "r")
    _strip_bottom(c, 13)
    c.clean_isolated()
    return c.rows()


def tex_bench_west():
    c = Canvas(fill="s")
    _sides_top_band(c, b_left=(8,), d_left=(2,), chip=None)
    c.rect(0, 4, 15, 11, "d")
    _drawer_frame(c, 1, 4, 14, 11)
    c.hline(6, 3, 4, "b"); c.hline(6, 11, 12, "b")
    c.hline(9, 4, 5, "b"); c.hline(9, 10, 11, "b")
    c.hline(7, 4, 7, "r")
    c.hline(8, 4, 7, "y")
    c.hline(12, 0, 15, "l")
    c.hline(12, 5, 6, "b"); c.hline(12, 11, 12, "b")
    c.hline(13, 0, 15, "d")
    _strip_bottom(c, 14)
    c.clean_isolated()
    return c.rows()


def tex_bench_bottom():
    c = Canvas(fill="b")
    planks(c, 0, 0, 15, 15, seams=(10, 5, 12, 6), light="l", base="b", seam="d", top="l")
    for (x, y) in ((0, 0), (13, 0), (0, 13), (13, 13)):
        c.rect(x, y, x + 2, y + 2, "d")
    return c.rows()


DESK_TEXTURES = [
    ("research_desk_top", tex_bench_top),
    ("research_desk_north", tex_bench_north),
    ("research_desk_east", tex_bench_east),
    ("research_desk_south", tex_bench_south),
    ("research_desk_west", tex_bench_west),
    ("research_desk_bottom", tex_bench_bottom),
]


def png_bytes(w, h, rows, palette, transparent_char=None):
    """rows: list[list[(r,g,b,a)]] → PNG bytes（RGBA）。"""
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for px in row:
            raw += bytes(px)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def validate_face(name, rows):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
    used = sorted(set("".join(rows)))
    for ch in used:
        assert ch in CHAR, (name, ch)
    max_ch = max(max(hex_rgb(PALETTE[CHAR[ch]])) for ch in used)
    isolated = 0
    for y in range(16):
        for x in range(16):
            ch = rows[y][x]
            if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and rows[y + dy][x + dx] == ch
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                isolated += 1
    assert 3 <= len(used) <= 7, (name, len(used), used)
    assert max_ch <= 238, (name, max_ch)
    assert isolated == 0, (name, isolated)
    return len(used), max_ch, isolated


# ── GUI 背景：64×64 可平铺深胡桃木板（6 色，逐通道 ≤238）────────────────────
BG_PAL = {
    "s": (30, 18, 10),    # 板缝最暗
    "d": (43, 26, 14),    # 暗
    "b": (58, 35, 20),    # 基色
    "l": (74, 46, 26),    # 亮
    "h": (90, 57, 32),    # 顶光
    "r": (138, 106, 50),  # 黄铜钉
}


def make_gui_bg():
    c = Canvas(64, 64, fill="b")
    for p in range(4):
        y0 = p * 16
        c.hline(y0, 0, 63, "h")
        c.hline(y0 + 1, 0, 63, "l")
        for y in range(y0 + 2, y0 + 13):
            c.hline(y, 0, 63, "b")
        c.hline(y0 + 14, 0, 63, "d")
        c.hline(y0 + 15, 0, 63, "s")
        # 顺纹短划：每块板错开
        for k, x in enumerate(range(3 + p * 5, 64, 13)):
            yy = y0 + 4 + (k % 3) * 3
            c.hline(yy, x, min(63, x + 3), "l" if k % 2 == 0 else "d")
            if x + 14 < 64:
                c.hline(yy + 2, x + 14, min(63, x + 16), "d")
        # 板端竖缝（错缝）
        for sx in ((11 + p * 13) % 64, (43 + p * 11) % 64):
            c.vline(sx, y0, y0 + 14, "d")
            c.vline((sx + 1) % 64, y0, y0 + 14, "s")
            # 黄铜钉 2×2（贴近缝）
            nx = (sx + 3) % 64
            c.rect(nx, y0 + 4, nx + 1, y0 + 5, "r")
            c.rect(nx, y0 + 10, nx + 1, y0 + 11, "r")
    c.clean_isolated()
    rows = c.rows()
    # 校验：64×64 / 6 色 / 通道 ≤238 / 孤立 0
    used = sorted(set("".join(rows)))
    assert len(used) == 6 and used == sorted(BG_PAL.keys()), used
    max_ch = max(max(BG_PAL[ch]) for ch in used)
    assert max_ch <= 238, max_ch
    iso = 0
    for y in range(64):
        for x in range(64):
            ch = rows[y][x]
            if not any(0 <= x + dx < 64 and 0 <= y + dy < 64 and rows[y + dy][x + dx] == ch
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                iso += 1
    assert iso == 0, iso
    px_rows = [[BG_PAL[ch] + (255,) for ch in row] for row in rows]
    return png_bytes(64, 64, px_rows, BG_PAL), len(used), max_ch, iso


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def ensure_tag(path, block_id):
    """把 block_id 追加进原版方块标签（存在则保证在 values 里，不重复、不改其它项）。"""
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    else:
        d = {"replace": False, "values": []}
    vals = d.setdefault("values", [])
    if block_id not in vals:
        vals.append(block_id)
    write_json(path, d)


def main():
    tex_dir = os.path.join(ASSETS, "textures", "block")
    gui_dir = os.path.join(ASSETS, "textures", "gui")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(gui_dir, exist_ok=True)
    report = []
    for name, fn in DESK_TEXTURES:
        rows = fn()
        colors, max_ch, iso = validate_face(name, rows)
        px = [[hex_rgb(PALETTE[CHAR[ch]]) + (255,) for ch in row] for row in rows]
        with open(os.path.join(tex_dir, name + ".png"), "wb") as f:
            f.write(png_bytes(16, 16, px, PALETTE))
        report.append((name, colors, max_ch, iso))

    bg, bg_colors, bg_max, bg_iso = make_gui_bg()
    with open(os.path.join(gui_dir, "research_desk_bg.png"), "wb") as f:
        f.write(bg)

    # 方块模型：单个 16³ element，6 面各贴整张 16×16
    model = {
        "parent": "block/block",
        "ambientocclusion": False,
        "render_type": "minecraft:solid",
        "textures": {
            "top": "unit_operations:block/research_desk_top",
            "north": "unit_operations:block/research_desk_north",
            "east": "unit_operations:block/research_desk_east",
            "south": "unit_operations:block/research_desk_south",
            "west": "unit_operations:block/research_desk_west",
            "bottom": "unit_operations:block/research_desk_bottom",
            "particle": "unit_operations:block/research_desk_north",
        },
        "elements": [{
            "name": "bench.full",
            "from": [0, 0, 0],
            "to": [16, 16, 16],
            "faces": {
                "up": {"texture": "#top", "uv": [0, 0, 16, 16]},
                "down": {"texture": "#bottom", "uv": [0, 0, 16, 16]},
                "north": {"texture": "#north", "uv": [0, 0, 16, 16]},
                "south": {"texture": "#south", "uv": [0, 0, 16, 16]},
                "east": {"texture": "#east", "uv": [0, 0, 16, 16]},
                "west": {"texture": "#west", "uv": [0, 0, 16, 16]},
            },
        }],
    }
    write_json(os.path.join(ASSETS, "models", "block", "research_desk.json"), model)
    write_json(os.path.join(ASSETS, "models", "item", "research_desk.json"),
               {"parent": "unit_operations:block/research_desk"})
    write_json(os.path.join(ASSETS, "blockstates", "research_desk.json"), {
        "variants": {
            "facing=north": {"model": "unit_operations:block/research_desk", "y": 0},
            "facing=east": {"model": "unit_operations:block/research_desk", "y": 90},
            "facing=south": {"model": "unit_operations:block/research_desk", "y": 180},
            "facing=west": {"model": "unit_operations:block/research_desk", "y": 270},
        }
    })
    write_json(os.path.join(DATA, "loot_table", "blocks", "research_desk.json"), {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:research_desk"}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    })
    write_json(os.path.join(DATA, "recipe", "craft_research_desk.json"), {
        "type": "minecraft:crafting_shaped",
        "category": "misc",
        "key": {
            "P": {"tag": "minecraft:planks"},
            "S": {"item": "minecraft:stick"},
            "B": {"item": "minecraft:book"},
        },
        "pattern": ["PPP", "SBS", "   "],
        "result": {"id": "unit_operations:research_desk", "count": 1},
        "show_notification": False,
    })
    tags = os.path.join(RES, "data", "minecraft", "tags", "block", "mineable")
    ensure_tag(os.path.join(tags, "axe.json"), "unit_operations:research_desk")
    ensure_tag(os.path.join(tags, "pickaxe.json"), "unit_operations:research_desk")

    print("[gen_research_desk_assets] 写 6 张 16×16 方块面贴图 + GUI 背景 64×64")
    for name, colors, max_ch, iso in report:
        print("  %-26s colors=%d max=%d isolated=%d" % (name, colors, max_ch, iso))
    print("  research_desk_bg            colors=%d max=%d isolated=%d" % (bg_colors, bg_max, bg_iso))
    print("  模型 / blockstate / 物品模型 / 掉落表 / 合成配方 / 斧+镐标签 已落盘（幂等）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
