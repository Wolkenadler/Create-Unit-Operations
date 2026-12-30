#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_early_game_assets.py —— 前期生存 P1（青铜锭 / 5 件青铜工具 / 淘洗盘）贴图 + 物品模型。

产出（幂等，全部 16×16 RGBA）：
  assets/unit_operations/textures/item/{bronze_ingot,bronze_sword,bronze_pickaxe,
      bronze_axe,bronze_shovel,bronze_hoe,gold_pan}.png
  assets/unit_operations/models/item/<id>.json（锭/盘 generated；工具 handheld）
校验：3–7 色（不透明像素）/ 逐通道 ≤238 / 孤立像素 0。
运行：python 工具/gen_early_game_assets.py
"""
import json
import os
import struct
import sys
import zlib

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")

sys.path.insert(0, HERE)
import gen_fab_items as F  # noqa: E402  （原版 iron_ingot 斜置 3D 长条锭模板）

PALETTE = {
    "d": (106, 62, 26),    # 深铜 / 描边
    "b": (179, 110, 48),   # 青铜基色
    "h": (207, 140, 66),   # 青铜亮
    "y": (226, 176, 108),  # 青铜高光
    "s": (94, 60, 32),     # 木柄深 / 木柄中间调
    "S": (142, 96, 52),    # 木柄亮
    "k": (58, 38, 16),     # 木柄描边/末端（工具柄专用）
    "i": (104, 110, 120),  # 铁盘深
    "I": (168, 174, 184),  # 铁盘基色
    "j": (208, 214, 224),  # 铁盘高光
}
CHAR = {"d": "d", "b": "b", "h": "h", "y": "y", "s": "s", "S": "S",
        "k": "k", "i": "i", "I": "I", "j": "j"}

# 2026-12-30 青铜锭立体化：造型改走 gen_fab_items.make_vanilla_box_ingot
# （原版 iron_ingot 长方体透视：顶面平行四边形+长正面+端面，挤出 3px）；
# 配色沿用青铜 PALETTE 四色 d/b/h/y（暗边+端面=d, 正面=b, 顶面=h, 高光=y）。
BRONZE_INGOT_PALETTE = (PALETTE["d"], PALETTE["b"], PALETTE["h"], PALETTE["y"])

SPRITES = {
    # 青铜锭（2026-12-30 立体化）已改走 gen_fab_items.make_vanilla_ingot 斜置 3D 长条模板，
    # 不再用 ASCII 正梯形网格；见 BRONZE_INGOT_PALETTE 与 main() 中的 bronze_ingot 分支。
    # 青铜 5 件工具：像素布局/轮廓/朝向/手柄与头部比例/明暗层次逐像素对齐原版
    # iron_* 工具系列（斜置：手柄左下→右上，头部右上；亮高光 y + 亮面 h + 基色 b +
    # 暗边 d；木柄 S 亮 / s 中 / k 暗边）。每张 7 色（4 青铜 + 3 木柄）。
    "bronze_pickaxe": [
        "................",
        "................",
        "......ddddd.....",
        ".....dyhbbhdks..",
        "......ddddbbSk..",
        "..........khbd..",
        ".........kskbhd.",
        "........kSk.dbd.",
        ".......ksk..dbd.",
        "......kSk...dhd.",
        ".....ksk....dyd.",
        "....kSk......d..",
        "...ksk..........",
        "..kSk...........",
        "..kk............",
        "................",
    ],
    "bronze_axe": [
        "................",
        ".........dd.....",
        "........dyyd....",
        ".......dybhd....",
        "......dybbbks...",
        "......dyhbbbk...",
        ".......ddkbbbd..",
        "........kskbbd..",
        ".......kSk.dd...",
        "......ksk.......",
        ".....ksk........",
        "....kSk.........",
        "...ksk..........",
        "..kSk...........",
        "..kk............",
        "................",
    ],
    "bronze_sword": [
        ".............ddd",
        "............dyyd",
        "...........dybyd",
        "..........dybyd.",
        ".........dybhd..",
        "........dybhd...",
        "..dd...dhbhd....",
        "..dbd.dhbhd.....",
        "...dbdhbhd......",
        "...dbbbhd.......",
        "....dbdd........",
        "...ksdddd.......",
        "..kSk.dddd......",
        "ddsk....dd......",
        "dbd.............",
        "ddd.............",
    ],
    "bronze_shovel": [
        "................",
        "................",
        "...........ddd..",
        "..........dyybd.",
        ".........dyhbyd.",
        "........dyhbhyd.",
        ".........kbhyd..",
        "........kSkyd...",
        ".......kSk.d....",
        "......ksk.......",
        ".....kSk........",
        "....ksk.........",
        "..kkSk..........",
        "..kSk...........",
        "...kk...........",
        "................",
    ],
    "bronze_hoe": [
        "................",
        ".......ddd......",
        "......dyhhd.....",
        ".......ddbhdks..",
        ".........dbbSd..",
        "..........khbd..",
        ".........ksdd...",
        "........kSd.....",
        ".......ksd......",
        "......kSd.......",
        ".....ksd........",
        "....kSd.........",
        "...ksd..........",
        "..kSd...........",
        "..dd............",
        "................",
    ],
    "gold_pan": [
        "................",
        "................",
        "....iiiiiiii....",
        "...iIIIIIIIIi...",
        "..iIjIIIIIIIIi..",
        "..iIjIIIIIIIIi..",
        "..iIIIIIIIIIIi..",
        "...iIIIIIIIIi...",
        "....iIIIIIIi....",
        ".....iIIIIi.....",
        "......iiii......",
        ".......ss.......",
        "......sSSs......",
        ".....sSSs.......",
        "....sSSs........",
        "................",
    ],
}

HANDHELD = {"bronze_pickaxe", "bronze_axe", "bronze_sword", "bronze_shovel", "bronze_hoe"}


def png_bytes(w, h, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for r, g, b, a in row:
            raw += bytes((r, g, b, a))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


NB8 = ((0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1))


def clean_isolated(grid):
    """（锭/盘）把孤立像素并入 4 邻域里最多的透明/颜色（确定性；同票按 上/左/右/下）。"""
    g = [list(r) for r in grid]
    order = ((0, -1), (-1, 0), (1, 0), (0, 1))
    for _ in range(8):
        changed = False
        snap = [r[:] for r in g]
        for y in range(16):
            for x in range(16):
                ch = snap[y][x]
                if ch == ".":
                    continue
                nb = [snap[y + dy][x + dx] for dx, dy in order
                      if 0 <= x + dx < 16 and 0 <= y + dy < 16]
                if ch in nb:
                    continue
                best, best_n = None, -1
                for c in nb:
                    n = nb.count(c)
                    if n > best_n:
                        best, best_n = c, n
                if best is not None and best != ch:
                    g[y][x] = best
                    changed = True
        if not changed:
            break
    return ["".join(r) for r in g]


def clean_detached(grid):
    """（工具）清掉悬浮孤立噪点：8 邻域内没有任何不透明像素的单点直接删除。

    原版工具贴图是对角斜置的 1–3 像素细线，斜向相连的像素属于轮廓，单像素
    高光/暗边是刻意的明暗层次，都不能按“同色 4 邻域”合并；只有脱离主体、
    8 邻域全透明的浮点才是孤立噪点。
    """
    g = [list(r) for r in grid]
    for y in range(16):
        for x in range(16):
            if g[y][x] == ".":
                continue
            if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] != "."
                       for dx, dy in NB8):
                g[y][x] = "."
    return ["".join(r) for r in g]


def validate(name, grid, detached=False):
    assert len(grid) == 16 and all(len(r) == 16 for r in grid), name
    used = set()
    max_ch = 0
    for row in grid:
        for ch in row:
            if ch == ".":
                continue
            assert ch in PALETTE, (name, ch)
            used.add(ch)
            max_ch = max(max_ch, max(PALETTE[ch]))
    iso = 0
    for y in range(16):
        for x in range(16):
            ch = grid[y][x]
            if ch == ".":
                continue
            if detached:
                ok = any(0 <= x + dx < 16 and 0 <= y + dy < 16 and grid[y + dy][x + dx] != "."
                         for dx, dy in NB8)
            else:
                ok = any(0 <= x + dx < 16 and 0 <= y + dy < 16 and grid[y + dy][x + dx] == ch
                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if not ok:
                iso += 1
    assert 3 <= len(used) <= 7, (name, len(used), sorted(used))
    assert max_ch <= 238, (name, max_ch)
    assert iso == 0, (name, iso)
    return len(used), max_ch, iso


def validate_vanilla_ingot(name, im):
    """原版锭模板（make_vanilla_ingot）校验：16×16 RGBA / 3–7 色 / ≤238 / 孤立 0。"""
    assert im.size == (16, 16) and im.mode == "RGBA", (name, im.size, im.mode)
    px = im.load()
    cols = set()
    max_ch = 0
    opaque = set()
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            assert a in (0, 255), (name, x, y, a)
            if a:
                cols.add((r, g, b))
                max_ch = max(max_ch, r, g, b)
                opaque.add((x, y))
    iso_same = 0
    iso_trans = 0
    for (x, y) in opaque:
        c = px[x, y][:3]
        n8 = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
              if (dx, dy) != (0, 0) and 0 <= x + dx < 16 and 0 <= y + dy < 16]
        if not any((nx, ny) in opaque and px[nx, ny][:3] == c for nx, ny in n8):
            iso_same += 1
        if not any((nx, ny) in opaque for nx, ny in n8):
            iso_trans += 1
    assert 3 <= len(cols) <= 7, (name, len(cols), sorted(cols))
    assert max_ch <= 238, (name, max_ch)
    assert iso_same == 0 and iso_trans == 0, (name, iso_same, iso_trans)
    return len(cols), max_ch, iso_same


_WRITES = 0


def _write_if_changed(path, data):
    """幂等写：内容逐字节相同则 0 写入（保证重跑 0 写入）。"""
    global _WRITES
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    with open(path, "wb") as f:
        f.write(data)
    _WRITES += 1
    return True


def write_item_model(mod_dir, name, parent):
    model = {"parent": parent,
             "textures": {"layer0": "unit_operations:item/" + name}}
    text = json.dumps(model, ensure_ascii=False, indent=2) + "\n"
    _write_if_changed(os.path.join(mod_dir, name + ".json"), text.encode("utf-8"))


def main():
    tex_dir = os.path.join(ASSETS, "textures", "item")
    mod_dir = os.path.join(ASSETS, "models", "item")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(mod_dir, exist_ok=True)
    for name, grid in SPRITES.items():
        is_tool = name in HANDHELD
        grid = clean_detached(grid) if is_tool else clean_isolated(grid)
        colors, max_ch, iso = validate(name, grid, detached=is_tool)
        rows = [[(0, 0, 0, 0) if ch == "." else PALETTE[ch] + (255,) for ch in row] for row in grid]
        _write_if_changed(os.path.join(tex_dir, name + ".png"), png_bytes(16, 16, rows))
        parent = "minecraft:item/handheld" if name in HANDHELD else "minecraft:item/generated"
        write_item_model(mod_dir, name, parent)
        print("  %-18s colors=%d max=%d isolated=%d parent=%s" % (name, colors, max_ch, iso, parent))
    # 青铜锭：原版 iron_ingot 长方体透视（make_vanilla_box_ingot；沿用 PALETTE 青铜四色）
    bronze_im = F.make_vanilla_box_ingot(BRONZE_INGOT_PALETTE, "4")
    colors, max_ch, iso = validate_vanilla_ingot("bronze_ingot", bronze_im)
    rows = [[bronze_im.getpixel((x, y)) for x in range(16)] for y in range(16)]
    _write_if_changed(os.path.join(tex_dir, "bronze_ingot.png"), png_bytes(16, 16, rows))
    write_item_model(mod_dir, "bronze_ingot", "minecraft:item/generated")
    print("  %-18s colors=%d max=%d isolated=%d parent=minecraft:item/generated（make_vanilla_box_ingot）"
          % ("bronze_ingot", colors, max_ch, iso))
    print("[gen_early_game_assets] 写 %d 张 16×16 物品贴图 + 模型（幂等；本次写入 %d 文件）"
          % (len(SPRITES) + 1, _WRITES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
