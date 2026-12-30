#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_thermal_power_assets.py —— 火力发电机组（thermal_power_unit）非 v5 方块资源唯一写口（2026-12-29）。

2026-12-29 用户裁定：取消燃烧室拓建（combustion_chamber 删除）、不新增 FE 输出端子
（machine_power_out_port 删除，FE 走既有蓝色 machine_fe_port）。现只生成 1 个方块：
  · machine_console_thermal_power_unit（火力发电机组中控台）：blockstate 4 facing × 3 palette = 12 变体，
    复用既有控制台模型 unit_operations:block/machine_console_{neutral,clean,steel} + 物品模型 parent neutral。
每个方块：物品模型、掉落表（掉自身）、lang（block/item 中英）、pickaxe 标签并入。
并清理已删除方块 combustion_chamber / machine_power_out_port 的旧资源、lang 键与 pickaxe 条目（幂等）。

跑法：python 工具/gen_thermal_power_assets.py
"""
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")
BLOCK_MODELDIR = os.path.join(ASSETS, "models", "block")
ITEM_MODELDIR = os.path.join(ASSETS, "models", "item")
BLOCKSTATEDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
LANGDIR = os.path.join(ASSETS, "lang")
PICKAXE_TAG = os.path.join(ROOT, "src", "main", "resources", "data", "minecraft",
                           "tags", "block", "mineable", "pickaxe.json")

FACINGS = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
PALETTES = ("neutral", "clean", "steel")

# ── 色板（红砖 / 铸铁 / 镀锌钢 / 紫铜 / 黄铜 / 橙 / 炉火）──────────────────────
C = {
    "brick_e": "#5e261c", "brick_d": "#6f2d22", "brick_m": "#7e3527",
    "brick_k": "#8b3a2a", "brick_l": "#9a432f", "brick_h": "#ad5139",
    "soot": "#3f241e", "soot2": "#2e1a15",
    "iron_e": "#2b3138", "iron_d": "#404751", "iron_m": "#68727d", "iron_h": "#828d99",
    "steel_e": "#4f544b", "steel_d": "#5c6158", "steel_m": "#8f9488",
    "steel_k": "#989d90", "steel_l": "#a3a89b", "steel_h": "#b2b6a8", "steel_H": "#c0c4b6",
    "cop_e": "#3e1f0d", "cop_d": "#733d1e", "cop_m": "#a75f38", "cop_l": "#cf8353", "cop_h": "#e6a87a",
    "brs_e": "#3a2910", "brs_d": "#75511e", "brs_m": "#ad7c32", "brs_l": "#d6a75c", "brs_h": "#ecc883",
    "orange": "#c4602a", "orange_d": "#9d4b22", "orange_l": "#e07a3a",
    "fire1": "#ffb84a", "fire2": "#eea055", "fire3": "#e8853f", "fire4": "#cf6230",
    "ember": "#b24a26", "ash": "#4a403a", "ash2": "#2f2824",
}


def hexc(c):
    return tuple(min(238, int(c[i:i + 2], 16)) for i in (1, 3, 5))


def grid(rows):
    """字符网格（16 行 × 16 字符）→ hex 网格。"""
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), rows
    return [[C[ch] for ch in row] for row in rows]


def fix_iso(g):
    """清除孤立像素（4 邻全异色则改为多数邻居色）。"""
    g = [list(r) for r in g]
    for _ in range(6):
        iso = []
        for y in range(16):
            for x in range(16):
                c = g[y][x]
                if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] == c
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    iso.append((x, y))
        if not iso:
            break
        for (x, y) in iso:
            cnt = {}
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16:
                    cnt[g[ny][nx]] = cnt.get(g[ny][nx], 0) + 1
            if cnt:
                g[y][x] = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return g


def fill(g, c0, c1, r0, r1, ch):
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            g[r][c] = ch
    return g


def rect(g, c0, r0, c1, r1, ch):
    fill(g, c0, c1, r0, r0, ch)
    fill(g, c0, c1, r1, r1, ch)
    fill(g, c0, c0, r0, r1, ch)
    fill(g, c1, c1, r0, r1, ch)
    return g


def brick(g, base="brick_k", hi="brick_l", mortar="brick_m", r0=0, r1=15, c0=0, c1=15, off0=0):
    """16 周期运行砌法红砖（4px 皮数 / 8px 砖长 / 错缝 4px）。"""
    for r in range(r0, r1 + 1):
        course = (r + off0) // 4
        ry = (r + off0) % 4
        off = 4 if course % 2 else 0
        for c in range(c0, c1 + 1):
            x = (c + off) % 8
            if ry == 3 or x == 7:
                ch = mortar
            elif ry == 0:
                ch = hi
            else:
                ch = base
            g[r][c] = ch
    return g


def stone(g, base="steel_m", hi="steel_l", joint="steel_d", r0=0, r1=15, c0=0, c1=15, w=8):
    for r in range(r0, r1 + 1):
        band = (r - r0) // 4
        ry = (r - r0) % 4
        shift = (w // 2) if band % 2 else 0
        for c in range(c0, c1 + 1):
            x = (c + shift) % w
            if ry == 3 or x == w - 1:
                ch = joint
            elif ry == 0:
                ch = hi
            else:
                ch = base
            g[r][c] = ch
    return g


# ═══════════════════════════════════════════════════════════════════════════
# combustion_chamber 贴图（红砖炉体 + 正面铸铁炉口；lit 态火光）
# ═══════════════════════════════════════════════════════════════════════════
def _chamber_base():
    """正面底图：红砖墙 + 铸铁炉口框（未点火门内）。返回字符/hex 网格。"""
    g = [["brick_k"] * 16 for _ in range(16)]
    brick(g, "brick_k", "brick_l", "brick_m", off0=0)
    # 炉口上方砖过梁（石条）
    fill(g, 2, 13, 2, 3, "steel_m")
    fill(g, 2, 13, 2, 2, "steel_l")
    fill(g, 2, 13, 3, 3, "steel_d")
    # 铸铁炉口框（cols2..13, rows4..14）
    fill(g, 2, 13, 4, 14, "iron_d")
    rect(g, 2, 4, 13, 14, "iron_m")
    rect(g, 3, 5, 12, 13, "iron_e")
    # 炉口内膛（深暗）
    fill(g, 4, 11, 6, 13, "ash2")
    rect(g, 4, 6, 11, 13, "ash")
    # 铸铁门板装饰（上部横档 + 两侧铆钉）
    fill(g, 4, 11, 5, 5, "iron_h")
    for (c0, r0) in ((3, 6), (12, 6), (3, 12), (12, 12)):
        fill(g, c0, c0, r0, r0, "iron_h")
        fill(g, c0 + 1 if c0 < 8 else c0 - 1, c0 + 1 if c0 < 8 else c0 - 1, r0, r0, "iron_h")
    # 炉栅横条（暗铁）
    for r in (9, 11):
        fill(g, 4, 11, r, r, "steel_d")
    # 底部灰烬堆
    fill(g, 4, 11, 13, 13, "ash")
    fill(g, 5, 10, 12, 12, "ash2")
    return g


def _chamber_front():
    g = _chamber_base()
    # 熄火：炉栅间少量冷灰与几粒暗红余烬（低饱和）
    fill(g, 5, 6, 8, 8, "ember")
    fill(g, 8, 9, 10, 10, "ash")
    fill(g, 5, 10, 13, 13, "ash2")
    return fix_iso(grid(g))


def _chamber_front_on():
    g = _chamber_base()
    # 点火：炉膛火光（下亮上暗：黄 → 橙 → 红）+ 火舌
    fill(g, 4, 11, 6, 13, "fire3")
    fill(g, 4, 11, 8, 13, "fire2")
    fill(g, 5, 10, 10, 13, "fire1")
    fill(g, 6, 9, 12, 13, "fire2")
    # 火舌（竖向起伏）
    for c, r1, r0 in ((5, 10, 7), (7, 11, 5), (8, 11, 6), (10, 10, 8)):
        fill(g, c, c, r0, r1, "fire1")
    # 两侧暗红
    fill(g, 4, 4, 6, 9, "fire4")
    fill(g, 11, 11, 6, 9, "fire4")
    # 炉栅在火光前剪影
    for r in (9, 11):
        fill(g, 4, 11, r, r, "iron_e")
    fill(g, 4, 11, 13, 13, "ember")
    return fix_iso(grid(g))


def _chamber_side():
    g = [["brick_k"] * 16 for _ in range(16)]
    brick(g, "brick_k", "brick_l", "brick_m", off0=0)
    # 底部烟熏
    fill(g, 0, 15, 14, 15, "brick_d")
    fill(g, 2, 5, 15, 15, "soot")
    fill(g, 11, 14, 15, 15, "soot")
    return fix_iso(grid(g))


def _chamber_side2():
    g = [["brick_k"] * 16 for _ in range(16)]
    brick(g, "brick_k", "brick_l", "brick_m", off0=2)
    # 侧面铁箍（横向）
    fill(g, 0, 15, 11, 12, "steel_d")
    fill(g, 0, 15, 11, 11, "steel_m")
    for c in range(1, 16, 4):
        fill(g, c, c, 13, 14, "steel_k")
    fill(g, 0, 15, 14, 15, "brick_d")
    return fix_iso(grid(g))


def _chamber_back():
    g = [["brick_k"] * 16 for _ in range(16)]
    brick(g, "brick_k", "brick_l", "brick_m", off0=0)
    # 背面清灰小门（铸铁方框 + 把手）
    rect(g, 4, 5, 11, 12, "iron_m")
    fill(g, 5, 10, 6, 11, "iron_d")
    rect(g, 6, 7, 9, 10, "iron_e")
    fill(g, 7, 8, 8, 9, "steel_d")
    fill(g, 5, 10, 13, 15, "brick_d")
    return fix_iso(grid(g))


def _chamber_top():
    g = [["brick_k"] * 16 for _ in range(16)]
    brick(g, "brick_d", "brick_m", "brick_k", off0=0)
    # 顶面熏黑 + 烟道口（暗圆）
    rect(g, 4, 4, 11, 11, "soot")
    fill(g, 5, 10, 5, 10, "soot2")
    fill(g, 6, 9, 6, 9, "ash2")
    rect(g, 5, 5, 10, 10, "steel_e")
    return fix_iso(grid(g))


def _chamber_bottom():
    g = [["brick_d"] * 16 for _ in range(16)]
    brick(g, "brick_d", "brick_m", "brick_e", off0=0)
    rect(g, 2, 2, 13, 13, "steel_e")
    fill(g, 3, 12, 3, 12, "iron_d")
    fill(g, 6, 9, 6, 9, "iron_e")
    return fix_iso(grid(g))


# ═══════════════════════════════════════════════════════════════════════════
# machine_power_out_port 贴图（铜/黄铜/橙输出端子，与蓝色 FE 入口区分）
# ═══════════════════════════════════════════════════════════════════════════
def _port_front():
    """正面（north）：深钢安装框 + 紫铜端子座 + 黄铜接线柱 + 橙漆标识带。"""
    g = [["steel_d"] * 16 for _ in range(16)]
    # 外框（镀锌钢）
    rect(g, 0, 0, 15, 15, "steel_k")
    rect(g, 1, 1, 14, 14, "steel_l")
    rect(g, 2, 2, 13, 13, "steel_e")
    fill(g, 3, 12, 3, 12, "iron_d")
    # 紫铜端子座（大铜板）
    rect(g, 3, 3, 12, 12, "cop_l")
    fill(g, 4, 11, 4, 11, "cop_m")
    # 铜板高光
    fill(g, 4, 11, 4, 4, "cop_l")
    # 橙漆识别带（上下）
    fill(g, 4, 11, 5, 6, "orange")
    fill(g, 4, 11, 6, 6, "orange_d")
    # 黄铜接线柱（2 根，竖向）
    for c0 in (5, 9):
        fill(g, c0, c0 + 1, 7, 11, "brs_m")
        fill(g, c0, c0, 7, 11, "brs_l")
        fill(g, c0, c0 + 1, 8, 8, "brs_h")
        fill(g, c0, c0 + 1, 11, 11, "brs_d")
    # 四角黄铜螺栓
    for (c0, r0) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        fill(g, c0, c0 + 1, r0, r0 + 1, "brs_l")
        fill(g, c0, c0, r0, r0, "brs_h")
    return fix_iso(grid(g))


def _port_back():
    g = [["steel_d"] * 16 for _ in range(16)]
    rect(g, 0, 0, 15, 15, "steel_k")
    rect(g, 1, 1, 14, 14, "steel_m")
    fill(g, 2, 13, 2, 13, "steel_d")
    # 三根铜母排引出
    for r0 in (4, 8, 12):
        fill(g, 3, 12, r0, r0 + 1, "cop_m")
        fill(g, 3, 12, r0, r0, "cop_l")
    fill(g, 2, 13, 14, 14, "steel_e")
    return fix_iso(grid(g))


def _port_side():
    g = [["steel_k"] * 16 for _ in range(16)]
    rect(g, 0, 0, 15, 15, "steel_l")
    rect(g, 1, 1, 14, 14, "steel_d")
    fill(g, 2, 13, 2, 13, "steel_m")
    # 铜导管（竖向）
    fill(g, 6, 9, 3, 12, "cop_m")
    fill(g, 6, 6, 3, 12, "cop_l")
    fill(g, 9, 9, 3, 12, "cop_d")
    fill(g, 6, 9, 3, 3, "brs_m")
    fill(g, 6, 9, 12, 12, "brs_m")
    return fix_iso(grid(g))


def _port_side2():
    g = [["steel_m"] * 16 for _ in range(16)]
    rect(g, 0, 0, 15, 15, "steel_l")
    rect(g, 1, 1, 14, 14, "steel_k")
    # 散热槽 + 橙漆条
    for r in range(3, 13, 2):
        fill(g, 3, 12, r, r, "steel_e")
    fill(g, 3, 12, 6, 7, "orange")
    fill(g, 3, 12, 7, 7, "orange_d")
    return fix_iso(grid(g))


def _port_top():
    g = [["steel_m"] * 16 for _ in range(16)]
    rect(g, 0, 0, 15, 15, "steel_l")
    rect(g, 1, 1, 14, 14, "steel_d")
    fill(g, 2, 13, 2, 13, "steel_m")
    # 顶部绝缘瓷座 + 铜螺栓
    rect(g, 4, 4, 11, 11, "brs_d")
    fill(g, 5, 10, 5, 10, "brs_m")
    rect(g, 6, 6, 9, 9, "cop_l")
    fill(g, 7, 8, 7, 8, "cop_d")
    return fix_iso(grid(g))


def _port_bottom():
    g = [["steel_e"] * 16 for _ in range(16)]
    rect(g, 0, 0, 15, 15, "steel_d")
    rect(g, 1, 1, 14, 14, "iron_d")
    fill(g, 2, 13, 2, 13, "iron_e")
    fill(g, 4, 11, 4, 11, "steel_e")
    for (c0, r0) in ((3, 3), (11, 3), (3, 11), (11, 11)):
        fill(g, c0, c0 + 1, r0, r0 + 1, "steel_m")
    return fix_iso(grid(g))


# ═══════════════════════════════════════════════════════════════════════════
# 写盘工具
# ═══════════════════════════════════════════════════════════════════════════
def png_bytes(g):
    im = Image.new("RGB", (16, 16), (0, 0, 0))
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), hexc(g[y][x]))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def cube_model(tex):
    """整格 cube 模型（6 面各用一张独立贴图；tex: face→贴图短名）。"""
    return {
        "parent": "block/block",
        "textures": {
            "particle": "unit_operations:block/" + tex["north"],
            "north": "unit_operations:block/" + tex["north"],
            "south": "unit_operations:block/" + tex["south"],
            "east": "unit_operations:block/" + tex["east"],
            "west": "unit_operations:block/" + tex["west"],
            "up": "unit_operations:block/" + tex["up"],
            "down": "unit_operations:block/" + tex["down"],
        },
        "elements": [{
            "from": [0, 0, 0],
            "to": [16, 16, 16],
            "faces": {f: {"uv": [0, 0, 16, 16], "texture": "#" + f}
                      for f in ("north", "south", "east", "west", "up", "down")},
        }],
    }


def loot_table(bid):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + bid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def item_model_parent(bid, parent):
    return {"parent": parent}


def lang_append(raw, entries):
    """只在 raw 末尾 `}` 前插入缺失键，保留既有字节不动；返回 (new_text, added_keys)。"""
    data = json.loads(raw)
    missing = [(k, v) for k, v in entries if k not in data]
    if not missing:
        return raw, []
    stripped = raw.rstrip()
    assert stripped.endswith("}"), "lang 文件应以 } 结尾"
    body = stripped[:-1].rstrip()
    sep = "" if body.endswith("{") else ","
    lines = ["  %s: %s" % (json.dumps(k, ensure_ascii=False), json.dumps(v, ensure_ascii=False))
             for k, v in missing]
    new_text = body + sep + "\n" + ",\n".join(lines) + "\n}\n"
    assert json.loads(new_text) == dict(data, **dict(missing))
    return new_text, [k for k, _ in missing]


# ═══════════════════════════════════════════════════════════════════════════
# 构建
# ═══════════════════════════════════════════════════════════════════════════
NAMES = {
    "machine_console_thermal_power_unit": ("火力发电机组中控台", "Thermal Power Unit Console"),
}

# 2026-12-29 用户裁定删除的方块：旧资源 / lang 键 / pickaxe 条目清理清单
STALE_BLOCKS = ("combustion_chamber", "machine_power_out_port")
STALE_TEXTURES = (
    "combustion_chamber_front", "combustion_chamber_front_on", "combustion_chamber_side",
    "combustion_chamber_side2", "combustion_chamber_back", "combustion_chamber_top",
    "combustion_chamber_bottom",
    "tpu_power_out_port_north", "tpu_power_out_port_south", "tpu_power_out_port_east",
    "tpu_power_out_port_west", "tpu_power_out_port_up", "tpu_power_out_port_down",
)
STALE_MODELS_BLOCK = ("combustion_chamber", "combustion_chamber_on", "machine_power_out_port")
# 已从 parts.py SPECIAL 移除的 v5 专属件（机身墙改原版 minecraft:bricks；角壁柱不再使用）
STALE_V5_IDS = ("v5s_tpu_brick_wall", "v5s_tpu_corner_pilaster")
# 2026-12-29 审查 P1-1：火力发电机组 12 件 v5s_tpu_* 结构件的模型/掉落表由
# gen_v5_blocks_assets.py 生成，但方块是 requiresCorrectToolForDrops ⇒ 必须进
# mineable/pickaxe，否则生存挖了不掉落。pickaxe 标签由本脚本作为唯一写口并入
# （幂等：已在则不动；重跑后仍在）。STALE_V5_IDS 不进这里。
TPU_V5_IDS = (
    "v5s_tpu_brick_plinth", "v5s_tpu_brick_cornice", "v5s_tpu_boiler_shell",
    "v5s_tpu_firebox_door", "v5s_tpu_turbine_hall", "v5s_tpu_generator",
    "v5s_tpu_chimney", "v5s_tpu_chimney_cap", "v5s_tpu_switchgear",
    "v5s_tpu_pipe", "v5s_tpu_roof", "v5s_tpu_roof_plain",
)
RECIPEDIR = os.path.join(DATA, "recipe")
STALE_LANG_KEYS = tuple(
    "%s.unit_operations.%s" % (kind, bid)
    for bid in STALE_BLOCKS for kind in ("block", "item")) + tuple(
    "%s.unit_operations.%s" % (kind, bid)
    for bid in STALE_V5_IDS for kind in ("block", "item"))


def cleanup_stale():
    """删除已删除方块的旧生成文件 / lang 键 / pickaxe 条目（只删本脚本自己的键，幂等）。"""
    paths = []
    for bid in STALE_BLOCKS:
        paths += [
            os.path.join(BLOCKSTATEDIR, bid + ".json"),
            os.path.join(ITEM_MODELDIR, bid + ".json"),
            os.path.join(LOOTDIR, bid + ".json"),
        ]
    for name in STALE_MODELS_BLOCK:
        paths.append(os.path.join(BLOCK_MODELDIR, name + ".json"))
    for name in STALE_TEXTURES:
        paths.append(os.path.join(TEXDIR, name + ".png"))
    for bid in STALE_V5_IDS:
        paths.append(os.path.join(RECIPEDIR, "craft_" + bid + ".json"))
    removed = []
    for path in paths:
        if os.path.isfile(path):
            os.remove(path)
            removed.append(os.path.basename(path))
    lang_removed = 0
    for fn in ("zh_cn.json", "en_us.json"):
        path = os.path.join(LANGDIR, fn)
        if not os.path.isfile(path):
            continue
        with io.open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines(keepends=True)
        keys = set(STALE_LANG_KEYS)
        out = []
        for ln in lines:
            m = re.match(r'^\s*"([^"]+)"\s*:', ln)
            if m and m.group(1) in keys:
                lang_removed += 1
                # 若被删行是最后一项（无行尾逗号），补上一行的逗号？JSON 末尾项无逗号；删除中间项时
                # 上一行仍带逗号、下一行仍合法 → 直接删除即可。
                continue
            out.append(ln)
        text = "".join(out)
        json.loads(text)
        if text != "".join(lines):
            with io.open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
    p_changed = False
    if os.path.isfile(PICKAXE_TAG):
        with io.open(PICKAXE_TAG, encoding="utf-8") as f:
            pdata = json.load(f)
        values = pdata.get("values") or []
        drop = {"unit_operations:" + bid for bid in STALE_BLOCKS}
        # 2026-12-29 审查：旧写法只 set(STALE_V5_IDS)（裸 id），与标签里带
        # "unit_operations:" 前缀的写法对不上 ⇒ 退役件永远删不掉。两者都丢，幂等。
        drop |= {"unit_operations:" + bid for bid in STALE_V5_IDS}
        drop |= set(STALE_V5_IDS)
        nv = [v for v in values if v not in drop]
        if len(nv) != len(values):
            pdata["values"] = nv
            write_if_changed(PICKAXE_TAG, json_bytes(pdata))
            p_changed = True
    return removed, lang_removed, p_changed


def build():
    files = {}

    # ── machine_console_thermal_power_unit（唯一的非 v5 方块）──────────────
    cid = "machine_console_thermal_power_unit"
    # 2026-12-30：中控台 blockstate/item 模型让位给唯一生成器 gen_console_terminal_assets
    import gen_console_terminal_assets as CT
    _mid = cid[len("machine_console_"):]
    files[os.path.join(BLOCKSTATEDIR, cid + ".json")] = json_bytes(CT.blockstate(_mid))
    files[os.path.join(ITEM_MODELDIR, cid + ".json")] = json_bytes(CT.item_model(_mid))
    files[os.path.join(LOOTDIR, cid + ".json")] = json_bytes(loot_table(cid))

    # lang entries（block + item）
    lang = {"zh_cn.json": [], "en_us.json": []}
    for bid, (zh, en) in NAMES.items():
        for fn, val in (("zh_cn.json", zh), ("en_us.json", en)):
            lang[fn].append(("block.unit_operations." + bid, val))
            lang[fn].append(("item.unit_operations." + bid, val))
    return files, lang


def write_if_changed(path, data):
    if os.path.isfile(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def main():
    removed_files, removed_lang, removed_tag = cleanup_stale()
    files, lang = build()
    # 确定性
    files2, lang2 = build()
    assert files == files2 and lang == lang2, "生成器非确定性"

    written = 0
    unchanged = 0
    for path in sorted(files):
        if write_if_changed(path, files[path]):
            written += 1
        else:
            unchanged += 1

    inserted = {}
    for fn, entries in lang.items():
        path = os.path.join(LANGDIR, fn)
        with io.open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        new_text, added = lang_append(raw, entries)
        if added:
            with io.open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new_text)
        inserted[fn] = added

    # pickaxe 标签并入
    pdata = {"replace": False, "values": []}
    if os.path.isfile(PICKAXE_TAG):
        with io.open(PICKAXE_TAG, encoding="utf-8") as f:
            pdata = json.load(f)
    values = pdata.get("values") or []
    seen = set(values)
    p_changed = False
    # 中控台 + 12 件 v5s_tpu_* 结构件（审查 P1-1）：同一个唯一写口并入 pickaxe
    for bid in list(NAMES) + list(TPU_V5_IDS):
        full = "unit_operations:" + bid
        if full not in seen:
            values.append(full)
            seen.add(full)
            p_changed = True
    pdata["values"] = values
    if p_changed:
        write_if_changed(PICKAXE_TAG, json_bytes(pdata))

    print("thermal power assets: %d files (%d written, %d unchanged); lang zh +%d en +%d; pickaxe %s; "
          "stale cleaned: %d files, %d lang keys, pickaxe %s"
          % (len(files), written, unchanged,
             len(inserted["zh_cn.json"]), len(inserted["en_us.json"]),
             "updated" if p_changed else "unchanged",
             len(removed_files), removed_lang, "updated" if removed_tag else "unchanged"))


if __name__ == "__main__":
    main()
