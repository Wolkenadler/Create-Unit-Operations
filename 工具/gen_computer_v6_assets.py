#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_computer_v6_assets.py —— 计算设备新架构 v6 资产 / 配方 / 语言键生成器（2026-12-28）

产物（全部幂等，落 src/main/resources）：
  · textures/block/computer_cabinet_{cpu,storage,psu,fan,tape}_*.png（front/side/top/back ×5）
    与 computer_card_reader_*.png、computer_cabinet_cpu_lamp_{green,yellow,red}.png
  · textures/item/{data_cable,data_cable_spool,maintenance_kit}.png（16×16 手绘；
    2026-12-31 R2：data_cable 为单根 S 形弯曲蓝青数据线 + 黄铜线头，data_cable_spool 为圆盘黄铜轴 + 横向蓝青绕线）
  · models/block/<6 柜>.json（cube，north=front / south=back / east=west=side / up=top / down=back）
    + computer_cabinet_cpu_light{1,2}.json（前置指示灯元素：黄 / 红）
  · models/item/<6 柜>.json + data_cable/data_cable_spool/maintenance_kit.json
  · blockstates/<6 柜>.json：普通 = facing 四向；计算柜 = facing 四向 × light 0/1/2
  · loot_table/blocks/<6 柜>.json
  · recipe/{craft_computer_*, data_cable, maintenance_kit}.json
  · lang/{zh_cn,en_us}.json 合并本批全部键

跑法：python 工具/gen_computer_v6_assets.py
"""
import io
import json
import os
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
NS = "unit_operations"

import v4_textures_v5 as V  # noqa: E402

# ── 1. 贴图 ──────────────────────────────────────────────────────────────────
# 冷钢蓝灰机身（6 色）+ 角色点缀色 1 色 = 每面 ≤7 色
BODY = {
    "d": "#252b32",  # 深边
    "e": "#333c46",  # 暗面板 / 槽
    "s": "#55626f",  # 钢面板
    "m": "#8795a3",  # 中间拉丝
    "l": "#b5c1cc",  # 亮拉丝
    "h": "#cfd8e0",  # 高光
}

PAL = {
    "cpu": dict(BODY, a="#d9a441"),       # 琥珀
    "storage": dict(BODY, a="#3FA7A3"),   # 青绿
    "psu": dict(BODY, a="#cf8353"),       # 铜
    "fan": dict(BODY, a="#5f9fd0"),       # 蓝
    "tape": dict(BODY, a="#d6a75c"),      # 黄铜
    "reader": dict(BODY, a="#7ec27a"),    # 绿
}


def base():
    """冷钢蓝灰拉丝底板 + 1px 深边 + 上/左高光、下/右暗线（内容区 x2..13, y2..13）。"""
    g = [list(r) for r in V.brushed_tok(bright2="m", hi="h", bright="l", seam="m")]
    for i in range(16):
        g[0][i] = "d"
        g[15][i] = "d"
        g[i][0] = "d"
        g[i][15] = "d"
    for x in range(1, 15):
        g[1][x] = "h"
        g[14][x] = "m"
    for y in range(1, 15):
        g[y][1] = "h"
        g[y][14] = "m"
    g[1][1] = "h"
    g[1][14] = "h"
    g[14][1] = "m"
    g[14][14] = "m"
    return g


def rect(g, x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch


def slits(g, rows, ch="e"):
    for y in rows:
        rect(g, 2, y, 13, y, ch)


def back_panel():
    g = base()
    rect(g, 2, 2, 13, 13, "s")
    for y in (4, 6, 8, 10):
        rect(g, 3, y, 12, y, "e")
    rect(g, 5, 11, 10, 12, "e")
    return g


def side_base():
    return base()


# ── 各角色正面 ──
def cpu_front():
    g = base()
    rect(g, 2, 2, 13, 5, "e")             # 上部暗面板（灯位留在模型上）
    rect(g, 3, 3, 6, 4, "s")              # 铭牌
    rect(g, 2, 7, 13, 12, "s")            # 晶体管阵列区
    for row in (8, 10):
        for x in (3, 5, 7, 9, 11):
            rect(g, x, row, x + 1, row + 1, "a")  # 2×2 晶体管点（不孤立）
    rect(g, 4, 13, 11, 13, "e")           # 底部通风缝
    return g


def storage_front():
    g = base()
    rect(g, 2, 2, 13, 13, "e")            # 存储槽阵列
    for row in (3, 7, 11):
        for x in (3, 7, 11):
            rect(g, x, row, x + 1, row + 1, "a")  # 2×2 存储块指示灯
    for row in (5, 9):
        rect(g, 3, row, 12, row, "s")
    return g


def psu_front():
    g = base()
    rect(g, 2, 2, 13, 6, "e")             # 上散热窗
    for row in (3, 5):
        rect(g, 3, row, 12, row, "s")
    rect(g, 2, 7, 13, 12, "s")            # 电源面板底
    rect(g, 3, 9, 4, 10, "a")             # 电容
    rect(g, 5, 11, 6, 12, "a")
    rect(g, 9, 9, 10, 10, "e")            # 线圈
    rect(g, 11, 11, 12, 12, "a")          # 接线柱
    rect(g, 2, 13, 13, 13, "e")
    return g


def fan_front():
    g = base()
    rect(g, 2, 2, 13, 13, "e")            # 风道
    rect(g, 4, 4, 11, 11, "s")            # 扇叶
    rect(g, 7, 4, 8, 11, "e")
    rect(g, 4, 7, 11, 8, "e")
    rect(g, 6, 6, 9, 9, "a")              # 轮毂 4×4
    return g


def tape_front():
    g = base()
    rect(g, 2, 2, 13, 8, "s")             # 磁带盘窗
    rect(g, 3, 3, 6, 6, "a")              # 左盘
    rect(g, 9, 3, 12, 6, "a")             # 右盘
    rect(g, 5, 4, 6, 5, "e")
    rect(g, 11, 4, 12, 5, "e")
    rect(g, 2, 9, 13, 10, "e")            # 磁头缝
    rect(g, 2, 11, 13, 13, "s")           # 面板
    rect(g, 4, 12, 4, 13, "a")
    rect(g, 6, 12, 7, 13, "e")
    return g


def reader_front():
    g = base()
    rect(g, 2, 2, 13, 3, "s")
    rect(g, 2, 4, 13, 5, "e")             # 卡槽
    rect(g, 2, 7, 13, 9, "s")             # 托板
    rect(g, 4, 8, 11, 8, "e")
    rect(g, 2, 10, 13, 13, "l")
    rect(g, 2, 13, 13, 13, "m")
    rect(g, 3, 11, 4, 12, "a")            # 琥珀 / 绿指灯
    rect(g, 7, 11, 8, 12, "e")
    rect(g, 11, 11, 12, 12, "s")
    return g


FRONT = {
    "cpu": cpu_front, "storage": storage_front, "psu": psu_front,
    "fan": fan_front, "tape": tape_front, "reader": reader_front,
}


def render(face_grid, pal):
    assert len(face_grid) == 16 and all(len(r) == 16 for r in face_grid)
    out = []
    for row in face_grid:
        for ch in row:
            assert ch in pal, ch
        out.append([pal[ch] for ch in row])
    cols = {(int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)) for r in out for c in r}
    assert 3 <= len(cols) <= 7, ("色数", len(cols), sorted(cols))
    assert all(v <= 238 for c in cols for v in c), ("亮部 > 238", cols)
    for y in range(16):
        for x in range(16):
            c = out[y][x]
            assert any(0 <= x + dx < 16 and 0 <= y + dy < 16 and out[y + dy][x + dx] == c
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))), ("孤立像素", x, y)
    return out


def png_bytes(grid):
    im = Image.new("RGBA", (16, 16))
    im.putdata([(int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255)
                for row in grid for c in row])
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def lamp_grid(col, hi):
    """16×16 灯芯贴图：暗底座 + 亮灯芯（亮部可 >238？贴图不走块面自检；压到 ≤238 保持统一）。"""
    g = Image.new("RGBA", (16, 16), (0x25, 0x2b, 0x32, 255))
    px = g.load()
    for y in range(16):
        for x in range(16):
            edge = x in (0, 15) or y in (0, 15)
            px[x, y] = (0x25, 0x2b, 0x32, 255) if edge else (col if (2 <= x <= 13 and 2 <= y <= 13) else (0x33, 0x3c, 0x46))
    for y in range(4, 12):
        for x in range(4, 12):
            px[x, y] = (hi[0], hi[1], hi[2], 255) if (5 <= x <= 10 and 5 <= y <= 10) else col
    buf = io.BytesIO()
    g.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def item_image(painter):
    """16×16 透明底物品贴图；painter(px, setp)。"""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()

    def setp(x, y, hexcol):
        if 0 <= x < 16 and 0 <= y < 16:
            px[x, y] = (int(hexcol[1:3], 16), int(hexcol[3:5], 16), int(hexcol[5:7], 16), 255)

    painter(setp)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


# ── 2026-12-31 线轴化 R2（用户反馈：“数据线你参考创想附加的样式，线轴版本也是”）────────
# data_cable：单根 S 形弯曲蓝青数据线（上端右上、下端左下；深青描边 #18484C + #3FA7A3 线身 +
# #9FE6DD 高光 + #2B7A79 暗青）+ 两端黄铜线头 #E8C15A/#C9A227；参考 CA copper_wire 观感、独立绘制。
# data_cable_spool：圆盘黄铜轴（4-8-10-12 圆凸缘）+ 黄铜箍 + 蓝青数据线横向绕线 + 顶盖 2px 蓝青指示点。
# 与 预览/导线与数据线线轴-R2-20261231/ 逐字节一致；HV/UHV 线轴在 gen_power_connector_assets.py。
DATA_CABLE_PALETTE = {
    "e": "#18484C", "t": "#2B7A79", "T": "#3FA7A3", "H": "#9FE6DD",
    "B": "#C9A227", "Y": "#E8C15A",
}
DATA_CABLE_ROWS = [
    "................",
    "................",
    "..........eYYYe.",
    ".........eHHBBe.",
    "........eHTTe...",
    ".......eHTTe....",
    "......eHTTe.....",
    "......eTTeee....",
    "......eTHHTTe...",
    ".......eTTtte...",
    "........eTtte...",
    ".......eTTe.....",
    "......eYYBe.....",
    "......eBBe......",
    "................",
    "................",
]
DATA_CABLE_SPOOL_PALETTE = {
    "e": "#1C2026", "b": "#8C6A2A", "B": "#C9A227", "Y": "#E8C15A",
    "t": "#2E8584", "T": "#3FA7A3", "H": "#9FE6DD",
}


def _spool_place(t):
    """在 16 宽画布中水平居中放置 4/8/10/12px 的行（R2 圆盘线轴剪影）。"""
    assert len(t) in (4, 8, 10, 12), (len(t), t)
    x0 = (16 - len(t)) // 2
    return "." * x0 + t + "." * (16 - len(t) - x0)


DATA_CABLE_SPOOL_ROWS = [
    "................",
    _spool_place("BYYB"),
    _spool_place("eYBBBBYe"),
    _spool_place("eYBBttBBYe"),
    _spool_place("eYBBBBBBBBYe"),
    _spool_place("eBBBBBBBBe"),
    _spool_place("etHHttTe"),
    _spool_place("ettHttTe"),
    _spool_place("etttTTte"),
    _spool_place("etTTttte"),
    _spool_place("eBBBBBBBBe"),
    _spool_place("eYYBBBBBBbbe"),
    _spool_place("eBBBBBBBBe"),
    _spool_place("ebBBBBbe"),
    _spool_place("bBBb"),
    "................",
]


def _paint_grid(setp, rows, palette, label):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (label, [len(r) for r in rows])
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            setp(x, y, palette[ch])


def draw_data_cable(setp):
    """数据线（2026-12-31 R2 重绘）：单根 S 形弯曲蓝青数据线 + 两端黄铜线头。"""
    _paint_grid(setp, DATA_CABLE_ROWS, DATA_CABLE_PALETTE, "data_cable")


def draw_data_cable_spool(setp):
    """数据线轴（2026-12-31 R2）：圆盘黄铜轴 + 蓝青数据线横向绕线 + 顶部蓝青指示点。"""
    _paint_grid(setp, DATA_CABLE_SPOOL_ROWS, DATA_CABLE_SPOOL_PALETTE, "data_cable_spool")


def draw_transistor(setp):
    # TO-92 晶体管：金属帽 + 三根铜脚 + 琥珀标点
    cap, cap_hi, dark, leg, dot = "#4a5663", "#8c99a6", "#252b32", "#cf8353", "#d9a441"
    for y in range(3, 10):
        for x in range(4, 12):
            setp(x, y, cap)
    for x in range(5, 11):
        setp(x, 3, cap_hi)
    for y in range(3, 10):
        setp(4, y, dark)
    for x in range(4, 12):
        setp(x, 9, dark)
    setp(6, 5, dot); setp(7, 5, dot); setp(6, 6, dot); setp(7, 6, dot)
    for x in (5, 8, 10):
        for y in range(10, 14):
            setp(x, y, leg)
            setp(x + 1, y, leg)


def draw_maintenance_kit(setp):
    # 保养套件：折叠滤布 + 黄铜罐 + 青蓝标签
    cloth, cloth_sh, brass, label, dark = "#e7dcbd", "#b5c1cc", "#d6a75c", "#3FA7A3", "#252b32"
    for y in range(7, 14):
        for x in range(2, 10):
            setp(x, y, cloth)
    for x in range(2, 10):
        setp(x, 13, cloth_sh)
    for y in range(3, 11):
        for x in range(9, 14):
            setp(x, y, brass)
    for y in range(3, 11):
        setp(9, y, dark)
        setp(13, y, dark)
    for x in range(9, 14):
        setp(x, 3, dark)
        setp(x, 10, dark)
    for y in range(5, 9):
        for x in range(10, 13):
            setp(x, y, label)


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, "rb").read() if os.path.exists(path) else None
    if old == data:
        return False
    with open(path, "wb") as f:
        f.write(data)
    return True


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


ROLES = ["cpu", "storage", "psu", "fan", "tape", "reader"]
BLOCK_IDS = {
    "cpu": "computer_cabinet_cpu",
    "storage": "computer_cabinet_storage",
    "psu": "computer_cabinet_psu",
    "fan": "computer_cabinet_fan",
    "tape": "computer_cabinet_tape",
    "reader": "computer_card_reader",
}


def block_model(role, lamp=None):
    bid = BLOCK_IDS[role]

    def tex(face):
        return "%s:block/%s_%s" % (NS, bid, face)

    textures = {
        "particle": tex("front"),
        "front": tex("front"), "back": tex("back"),
        "side": tex("side"), "top": tex("top"),
    }
    elements = [{
        "from": [0, 0, 0], "to": [16, 16, 16],
        "faces": {
            "north": {"uv": [0, 0, 16, 16], "texture": "#front"},
            "south": {"uv": [0, 0, 16, 16], "texture": "#back"},
            "east": {"uv": [0, 0, 16, 16], "texture": "#side"},
            "west": {"uv": [0, 0, 16, 16], "texture": "#side"},
            "up": {"uv": [0, 0, 16, 16], "texture": "#top"},
            "down": {"uv": [0, 0, 16, 16], "texture": "#back"},
        },
    }]
    if lamp is not None:
        lt = "%s:block/computer_cabinet_cpu_lamp_%s" % (NS, lamp)
        textures["lamp"] = lt
        elements.append({
            "name": "lamp",
            "from": [12.5, 11.5, -0.6], "to": [15.5, 14.5, 0.0],
            "faces": {
                "north": {"uv": [0, 0, 16, 16], "texture": "#lamp"},
                "east": {"uv": [0, 0, 16, 16], "texture": "#lamp"},
                "west": {"uv": [0, 0, 16, 16], "texture": "#lamp"},
                "up": {"uv": [0, 0, 16, 16], "texture": "#lamp"},
                "down": {"uv": [0, 0, 16, 16], "texture": "#lamp"},
            },
        })
    return {"parent": "block/block", "textures": textures, "elements": elements}


def main():
    changed = 0

    # 1) 方块贴图 + 灯贴图
    for role in ROLES:
        bid = BLOCK_IDS[role]
        pal = PAL[role]
        faces = {
            "front": FRONT[role](),
            "side": side_base(),
            "top": side_base(),
            "back": back_panel(),
        }
        for face, grid in faces.items():
            changed += write_bytes(
                os.path.join(ASSETS, "textures", "block", "%s_%s.png" % (bid, face)),
                png_bytes(render(grid, pal)))
    for name, col, hi in (("green", (0x3f, 0xc9, 0x6a), (0x8c, 0xf2, 0x9e)),
                          ("yellow", (0xd9, 0xa4, 0x41), (0xff, 0xe0, 0x8a)),
                          ("red", (0xd9, 0x4f, 0x4f), (0xff, 0x9c, 0x9c))):
        changed += write_bytes(
            os.path.join(ASSETS, "textures", "block", "computer_cabinet_cpu_lamp_%s.png" % name),
            lamp_grid(col, hi))

    # 2) 物品贴图 + 模型
    items = {
        "data_cable": draw_data_cable,
        "data_cable_spool": draw_data_cable_spool,
        "maintenance_kit": draw_maintenance_kit,
    }
    for item, painter in items.items():
        changed += write_bytes(os.path.join(ASSETS, "textures", "item", item + ".png"),
                               item_image(painter))
        model = {"parent": "minecraft:item/generated",
                 "textures": {"layer0": "%s:item/%s" % (NS, item)}}
        changed += write_text(os.path.join(ASSETS, "models", "item", item + ".json"),
                              json.dumps(model, ensure_ascii=False, indent=2) + "\n")

    # 2026-12-31 线轴化：data_cable_spool 已并入上方 items 循环（贴图 + 模型由本生成器真值生成）

    # 3) 方块模型 / blockstate / 物品模型 / 掉落表
    for role in ROLES:
        bid = BLOCK_IDS[role]
        if role == "cpu":
            changed += write_text(os.path.join(ASSETS, "models", "block", bid + ".json"),
                                  json.dumps(block_model(role, "green"), ensure_ascii=False, indent=2) + "\n")
            changed += write_text(os.path.join(ASSETS, "models", "block", bid + "_light1.json"),
                                  json.dumps(block_model(role, "yellow"), ensure_ascii=False, indent=2) + "\n")
            changed += write_text(os.path.join(ASSETS, "models", "block", bid + "_light2.json"),
                                  json.dumps(block_model(role, "red"), ensure_ascii=False, indent=2) + "\n")
            variants = {}
            for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
                for light, suffix in ((0, ""), (1, "_light1"), (2, "_light2")):
                    variants["facing=%s,light=%d" % (facing, light)] = {
                        "model": "%s:block/%s%s" % (NS, bid, suffix), "y": y}
            changed += write_text(os.path.join(ASSETS, "blockstates", bid + ".json"),
                                  json.dumps({"variants": variants}, ensure_ascii=False, indent=2) + "\n")
        else:
            changed += write_text(os.path.join(ASSETS, "models", "block", bid + ".json"),
                                  json.dumps(block_model(role), ensure_ascii=False, indent=2) + "\n")
            variants = {}
            for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
                variants["facing=" + facing] = {"model": "%s:block/%s" % (NS, bid), "y": y}
            changed += write_text(os.path.join(ASSETS, "blockstates", bid + ".json"),
                                  json.dumps({"variants": variants}, ensure_ascii=False, indent=2) + "\n")
        changed += write_text(os.path.join(ASSETS, "models", "item", bid + ".json"),
                              json.dumps({"parent": "%s:block/%s" % (NS, bid)}, ensure_ascii=False, indent=2) + "\n")
        loot = {
            "type": "minecraft:block",
            "pools": [{
                "rolls": 1, "bonus_rolls": 0,
                "entries": [{"type": "minecraft:item", "name": "%s:%s" % (NS, bid)}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }],
        }
        changed += write_text(os.path.join(DATA, "loot_table", "blocks", bid + ".json"),
                              json.dumps(loot, ensure_ascii=False, indent=2) + "\n")

    # 4) 配方
    MECH = "create:mechanical_crafting"

    def mech(pattern, key, result_id, count=1):
        return {
            "type": MECH, "accept_mirrored": False, "category": "misc",
            "key": {k: {"item": v} for k, v in key.items()},
            "pattern": pattern,
            "result": {"count": count, "id": NS + ":" + result_id},
            "show_notification": False,
        }

    def shapeless(ingredients, result_id, count=1):
        return {
            "type": "minecraft:crafting_shapeless",
            "ingredients": [{"item": i} for i in ingredients],
            "result": {"count": count, "id": NS + ":" + result_id},
        }

    recipes = {
        "craft_computer_cabinet_cpu": mech(
            ["SPS", "CXC", "SPS"],
            {"S": "create:iron_sheet", "P": "create:electron_tube",
             "C": "create:copper_sheet", "X": NS + ":silicon_ingot"},
            "computer_cabinet_cpu"),
        "craft_computer_cabinet_storage": mech(
            ["SCS", "RXR", "SCS"],
            {"S": "create:iron_sheet", "C": "create:copper_sheet",
             "R": "minecraft:redstone", "X": NS + ":electrolytic_copper"},
            "computer_cabinet_storage"),
        # 2026-12-29 配方冲突修复：以下 4 条旧图案与小型机模块（craft_minicomputer_*）逐格全同，
        # Create 机械合成按首个匹配取配方 → 两边各有一条永远合不出来。改为不同图案（材料不变）。
        "craft_computer_cabinet_psu": mech(
            ["SCS", "WXW"],
            {"S": "create:iron_sheet", "C": "create:copper_sheet",
             "W": "createaddition:copper_wire", "X": NS + ":graphite_powder"},
            "computer_cabinet_psu"),
        "craft_computer_cabinet_fan": mech(
            ["SPS", "AXA"],
            {"S": "create:iron_sheet", "P": "create:propeller",
             "A": "create:andesite_alloy", "X": NS + ":electrolytic_copper"},
            "computer_cabinet_fan"),
        "craft_computer_cabinet_tape": mech(
            ["SBS", "CXC", " N "],
            {"S": "create:iron_sheet", "B": "create:brass_sheet", "C": "create:copper_sheet",
             "X": NS + ":electrolytic_copper", "N": NS + ":novolak_resin"},
            "computer_cabinet_tape"),
        "craft_computer_card_reader": mech(
            ["SRS", "PXP", " N "],
            {"S": "create:iron_sheet", "R": "minecraft:redstone",
             "P": NS + ":control_pcb", "X": NS + ":silicon_ingot",
             "N": NS + ":novolak_resin"},
            "computer_card_reader"),
        "data_cable": shapeless(
            ["create:copper_sheet", "minecraft:redstone"], "data_cable", 6),
        # 2026-12-31 数据线轴：4 根数据线围 1 个 Create Addition 空线轴 → 1 个已装数据线轴
        "craft_data_cable_spool": {
            "type": "minecraft:crafting_shaped",
            "category": "redstone",
            "pattern": [" W ", "WSW", " W "],
            "key": {
                "W": {"item": NS + ":data_cable"},
                "S": {"item": "createaddition:spool"},
            },
            "result": {"id": NS + ":data_cable_spool", "count": 1},
        },
        "maintenance_kit": shapeless(
            [NS + ":filter_cloth", "minecraft:paper", "minecraft:paper"],
            "maintenance_kit", 1),
    }
    for rid, obj in recipes.items():
        changed += write_text(os.path.join(DATA, "recipe", rid + ".json"),
                              json.dumps(obj, ensure_ascii=False, indent=2) + "\n")

    # 5) 语言键
    LANG = {
        # 方块名
        "block.unit_operations.computer_cabinet_cpu": ["计算柜", "Compute Cabinet"],
        "block.unit_operations.computer_cabinet_storage": ["存储柜", "Storage Cabinet"],
        "block.unit_operations.computer_cabinet_psu": ["电源柜", "Power Supply Cabinet"],
        "block.unit_operations.computer_cabinet_fan": ["散热柜", "Cooling Cabinet"],
        "block.unit_operations.computer_cabinet_tape": ["磁带柜", "Tape Cabinet"],
        "block.unit_operations.computer_card_reader": ["读卡柜", "Card Reader Cabinet"],
        # 数据接线柱（2026-12-30；资源由 工具/gen_computer_connector_assets.py 生成）
        "block.unit_operations.data_connector": ["数据接线柱", "Data Connector"],
        # 物品名
        "item.unit_operations.data_connector": ["数据接线柱", "Data Connector"],
        "item.unit_operations.data_cable": ["数据线", "Data Cable"],
        "item.unit_operations.data_cable_spool": ["数据线轴", "Data Cable Spool"],
        "item.unit_operations.maintenance_kit": ["保养套件", "Maintenance Kit"],
        # 机柜角色 / 护目镜
        "tooltip.unit_operations.computer_cabinet.role.cpu": [
            "角色：计算（CPU 列 +1，独立维护单元，内置电子管组有寿命）",
            "Role: Compute (+1 CPU column; independent maintenance unit with electron-tube lifespan)"],
        "tooltip.unit_operations.computer_cabinet.role.storage": [
            "角色：存储（队列槽 +2）", "Role: Storage (+2 queue slots)"],
        "tooltip.unit_operations.computer_cabinet.role.psu": [
            "角色：电源（已接电时供电 600 W；只进不出 FE）",
            "Role: Power (600 W when energized; FE input only)"],
        "tooltip.unit_operations.computer_cabinet.role.fan": [
            "角色：散热（散热上限 +10 °C）", "Role: Cooling (+10 C heat capacity)"],
        "tooltip.unit_operations.computer_cabinet.role.tape": [
            "角色：磁带（程序带预读 +10% 速度）", "Role: Tape (+10% speed pre-read)"],
        "tooltip.unit_operations.computer_cabinet.role.reader": [
            "角色：读卡（空白卡进 / 废卡出，唯一物品进出口）",
            "Role: Card reader (blank cards in / spent cards out; the only item I/O)"],
        "tooltip.unit_operations.computer_cabinet.durability": [
            "寿命：%s%%", "Lifespan: %s%%"],
        "tooltip.unit_operations.computer_cabinet.light.green": ["指示灯：绿灯（正常）", "Lamp: green (OK)"],
        "tooltip.unit_operations.computer_cabinet.light.yellow": [
            "指示灯：黄灯（低寿命预警，速度 ×0.9）", "Lamp: yellow (low lifespan, speed x0.9)"],
        "tooltip.unit_operations.computer_cabinet.light.red": [
            "指示灯：红灯（需要更换电子管）", "Lamp: red (needs electron tube replacement)"],
        "tooltip.unit_operations.computer_cabinet.needs_repair": [
            "需要更换：电子管 ×%s（机械动力电子管，手持右键 / 打开维护界面）",
            "Needs replacement: Electron Tube x%s (Create electron tube; right-click or open maintenance UI)"],
        "tooltip.unit_operations.computer_cabinet.psu_powered": [
            "已接电 · 外部输入 %1$s FE/s · 额定 %2$s W",
            "Energized · external input %1$s FE/s · rated %2$s W"],
        "tooltip.unit_operations.computer_cabinet.psu_unpowered": [
            "未接电（近 5 秒无外部 FE 入库）· 额定 %2$s W · 输入 %1$s FE/s",
            "Not energized (no external FE input in last 5 s) · rated %2$s W · input %1$s FE/s"],
        "tooltip.unit_operations.computer_cabinet.owner": [
            "归属终端：(%s,%s,%s) · 计数中", "Owner terminal: (%s,%s,%s) · counted"],
        "tooltip.unit_operations.computer_cabinet.unowned": [
            "未接入终端（未计数）", "Not connected to a terminal (not counted)"],
        # 消息
        "message.unit_operations.computer_cabinet.not_connected": [
            "该计算柜未接入终端（不打开维护界面）", "This compute cabinet is not connected to a terminal"],
        "message.unit_operations.computer_cabinet.status_owned": [
            "%s · 寿命 %s%% · 灯：%s · 归属终端 (%s,%s,%s)",
            "%s · lifespan %s%% · lamp: %s · owner terminal (%s,%s,%s)"],
        "message.unit_operations.computer_cabinet.status_unowned": [
            "%s · 寿命 %s%% · 灯：%s · 未接入终端",
            "%s · lifespan %s%% · lamp: %s · not connected"],
        "message.unit_operations.computer_cabinet.status_role": [
            "%s · %s", "%s · %s"],
        # 终端网络状态 / 护目镜
        "tooltip.unit_operations.computer_terminal.net_conflict": [
            "线缆冲突：组件连到 2 台及以上终端，柜机不计（红字）",
            "Cable conflict: component reaches 2+ terminals; cabinets not counted"],
        "tooltip.unit_operations.computer_terminal.net_incomplete": [
            "网络未完全加载（组件有节点区块未加载 → 冻结上次快照，进度保留）",
            "Network partially unloaded (freezing last snapshot; progress kept)"],
        "tooltip.unit_operations.computer_terminal.net_missing": [
            "缺少最低柜机：%s（停机冻结，进度保留）",
            "Missing minimum cabinets: %s (halted, progress kept)"],
        "tooltip.unit_operations.computer_terminal.net_cpu_failed": [
            "全部计算柜电子管寿命耗尽（红灯）→ 停机冻结，请更换电子管",
            "All compute cabinets exhausted (red) - halted; replace electron tubes"],
        "tooltip.unit_operations.computer_terminal.net_no_psu": [
            "电源柜未接电：已接电 %s / %s 台 → 总供电 0 W（停机冻结，进度保留）",
            "Power cabinets not energized: %s / %s energized - 0 W supply (halted)"],
        "tooltip.unit_operations.computer_terminal.net_summary": [
            "供电 %s / %s W · 供电倍率 ×%s%% · 柜机 %s/%s/%s/%s/%s/%s · 邻接簇 %s 格 · 接线柱 %s · 链接 %s · 黄灯 %s 红柜 %s",
            "Power %s / %s W · supply x%s%% · cabinets %s/%s/%s/%s/%s/%s · cluster %s · connectors %s · links %s · yellow %s red %s"],
        "tooltip.unit_operations.computer_terminal.cab_cpu": ["计算柜", "Compute"],
        "tooltip.unit_operations.computer_terminal.cab_storage": ["存储柜", "Storage"],
        "tooltip.unit_operations.computer_terminal.cab_psu": ["电源柜", "Power"],
        "tooltip.unit_operations.computer_terminal.cab_fan": ["散热柜", "Cooling"],
        "tooltip.unit_operations.computer_terminal.net_status.conflict": [
            "状态：线缆冲突（≥2 终端）", "Status: cable conflict (2+ terminals)"],
        "tooltip.unit_operations.computer_terminal.net_status.incomplete": [
            "状态：网络未完全加载（冻结）", "Status: network partially unloaded (frozen)"],
        "tooltip.unit_operations.computer_terminal.net_status.no_psu": [
            "状态：电源柜未接电（停机冻结）", "Status: power cabinets not energized (halted)"],
        "tooltip.unit_operations.computer_terminal.net_status.missing": [
            "状态：缺少最低柜机（停机冻结）", "Status: missing minimum cabinets (halted)"],
        "tooltip.unit_operations.computer_terminal.net_status.cpu_failed": [
            "状态：计算柜全部失效（停机冻结）", "Status: all compute cabinets failed (halted)"],
        "tooltip.unit_operations.computer_terminal.net_power": [
            "供电：已用 %s / 总供电 %s W · 供电倍率 ×%s%%",
            "Power: draw %s / supply %s W · supply ratio x%s%%"],
        "tooltip.unit_operations.computer_terminal.net_counts": [
            "柜机计数：计算 %s · 存储 %s · 电源 %s · 散热 %s · 磁带 %s · 读卡 %s",
            "Cabinets: CPU %s · Storage %s · Power %s · Cooling %s · Tape %s · Reader %s"],
        "tooltip.unit_operations.computer_terminal.net_wiring": [
            "紧贴邻接簇 %s 格 · 线缆组件柜机 %s / 接线柱 %s / 链接 %s / 终端 %s",
            "Adjacent cluster %s · cabled cabinets %s / connectors %s / links %s / terminals %s"],
        "tooltip.unit_operations.computer_terminal.net_psu": [
            "电源柜接电：%s / %s 台 · 已供 %s W · 外部输入 %s FE/s",
            "PSU energized: %s / %s · supplied %s W · external input %s FE/s"],
        "tooltip.unit_operations.computer_terminal.net_maintenance": [
            "计算柜维护：黄灯预警 %s · 红灯需更换 %s · 维护单元 %s",
            "Compute maintenance: yellow %s · red %s · units %s"],
        # 新模式故障键（晶体管 / 小型机护目镜）
        "tooltip.unit_operations.transistor_computer.fault.net_conflict": [
            "停机：线缆冲突（组件连到 ≥2 台终端）", "Halted: cable conflict (2+ terminals)"],
        "tooltip.unit_operations.transistor_computer.fault.net_unloaded": [
            "停机：网络未完全加载（区块未加载冻结）", "Halted: network partially unloaded"],
        "tooltip.unit_operations.transistor_computer.fault.no_psu": [
            "停机：电源柜未接电（总供电 0 W）", "Halted: power cabinets not energized"],
        "tooltip.unit_operations.transistor_computer.fault.missing_cabinet": [
            "停机：缺少最低柜机（计算/存储/电源/散热）", "Halted: missing minimum cabinets"],
        "tooltip.unit_operations.transistor_computer.fault.cpu_failed": [
            "停机：计算柜电子管寿命耗尽", "Halted: compute cabinets exhausted"],
        "tooltip.unit_operations.minicomputer.fault.net_conflict": [
            "停机：线缆冲突（组件连到 ≥2 台终端）", "Halted: cable conflict (2+ terminals)"],
        "tooltip.unit_operations.minicomputer.fault.net_unloaded": [
            "停机：网络未完全加载（区块未加载冻结）", "Halted: network partially unloaded"],
        "tooltip.unit_operations.minicomputer.fault.no_psu": [
            "停机：电源柜未接电（总供电 0 W）", "Halted: power cabinets not energized"],
        "tooltip.unit_operations.minicomputer.fault.missing_cabinet": [
            "停机：缺少最低柜机（计算/存储/电源/散热）", "Halted: missing minimum cabinets"],
        "tooltip.unit_operations.minicomputer.fault.cpu_failed": [
            "停机：计算柜寿命耗尽（需保养）", "Halted: compute cabinets exhausted (service needed)"],
        # 数据线
        "message.unit_operations.data_cable.start_selected": [
            "已选起点 (%s,%s,%s)，30 秒内手持数据线轴右键另一接线柱建链（一次仅连这一对），或手持空线轴右键另一端点拆链；潜行+右键取消",
            "Start selected (%s,%s,%s): within 30 s, right-click another connector with a data cable spool to link (one pair only), or right-click another endpoint with an empty spool to unlink; sneak+right-click to cancel"],
        "message.unit_operations.data_cable.start_cancelled": [
            "已取消起点选择", "Start point cancelled"],
        "message.unit_operations.data_cable.connected": [
            "数据线已连接（本次仅建立这一对链接，下次需重新选点）；生存模式消耗 1 个数据线轴并返还 1 个空线轴",
            "Data cable connected (this pair only — select a new start for the next connection); in Survival, 1 data cable spool is consumed and 1 empty spool is returned"],
        "message.unit_operations.data_cable.disconnected": [
            "已断开该链接并返还 1 个数据线轴", "Link removed; 1 data cable spool returned"],
        "message.unit_operations.data_cable.cut_all": [
            "已断开该接线柱全部链接，返还数据线轴 ×%s", "Cut all links at this connector; returned %s data cable spools"],
        "message.unit_operations.data_cable.no_links": [
            "这两点之间没有链接", "There is no link between these two points"],
        "message.unit_operations.data_cable.status_empty": [
            "该接线柱暂无链接（手持数据线轴右键选起点）",
            "No links on this connector (hold a data cable spool and right-click to start)"],
        "message.unit_operations.data_cable.status_links": [
            "接线柱链接 %s 条 → %s", "Connector links: %s -> %s"],
        "message.unit_operations.data_cable.invalid_start": [
            "起点已失效（接线柱被拆），请重新选择", "Start point invalid (connector removed)"],
        "message.unit_operations.data_cable.rejected.self": [
            "不能连接同一个接线柱", "Cannot link a connector to itself"],
        "message.unit_operations.data_cable.rejected.not_connector": [
            "只能连接数据接线柱（unit_operations:data_connector）",
            "Only Unit Operations data connectors can be linked"],
        "message.unit_operations.data_cable.rejected.too_far": [
            "距离超过 32 格，无法连接", "Too far (max 32 blocks)"],
        "message.unit_operations.data_cable.rejected.duplicate": [
            "两柱已连接", "Already linked"],
        "message.unit_operations.data_cable.rejected.degree_full": [
            "接线柱已达 6 条上限", "Connector already has 6 links"],
        "message.unit_operations.data_cable.rejected.too_large": [
            "网络节点超过 512 上限", "Network would exceed 512 nodes"],
        "message.unit_operations.data_cable.rejected.unknown": [
            "无法连接", "Cannot link"],
        # 维护动作消息
        "message.unit_operations.computer_maintenance.not_cpu": [
            "该机柜不是计算柜，无需维护", "This cabinet is not a compute cabinet"],
        "message.unit_operations.computer_maintenance.wrong_item": [
            "需要维护物品：%s", "Required maintenance item: %s"],
        "message.unit_operations.computer_maintenance.no_need": [
            "计算柜寿命已满，无需更换", "Compute cabinet lifespan is already full"],
        "message.unit_operations.computer_maintenance.not_enough": [
            "缺少 %s（需 %s，现有 %s）", "Not enough %s (need %s, have %s)"],
        "message.unit_operations.computer_maintenance.not_enough_all": [
            "更换全部需要 %s ×%s，现有 %s", "Replace all needs %s x%s, have %s"],
        "message.unit_operations.computer_maintenance.replaced_one": [
            "已更换计算柜（消耗 %s ×%s，寿命回满）", "Compute cabinet restored (%s x%s consumed)"],
        "message.unit_operations.computer_maintenance.replaced_all": [
            "已更换 %s 台计算柜（消耗 %s ×%s，进度与队列保留）",
            "Restored %s compute cabinets (%s x%s consumed; progress and queue kept)"],
        # 维护 GUI
        "gui.unit_operations.computer_maintenance.title": ["计算柜维护 / 更换", "Compute Cabinet Maintenance"],
        "gui.unit_operations.computer_maintenance.hint": [
            "第 %s / %s 页 · 共 %s 个维护单元", "Page %s / %s · %s maintenance units"],
        "gui.unit_operations.computer_maintenance.col_unit": ["维护单元 / 位置", "Unit / Position"],
        "gui.unit_operations.computer_maintenance.col_life": ["寿命", "Lifespan"],
        "gui.unit_operations.computer_maintenance.col_light": ["指示灯", "Lamp"],
        "gui.unit_operations.computer_maintenance.col_need": ["所需维护物品", "Required item"],
        "gui.unit_operations.computer_maintenance.unit_pos": ["计算柜 #%s (%s,%s,%s)", "Compute #%s (%s,%s,%s)"],
        "gui.unit_operations.computer_maintenance.light.green": ["绿灯 正常", "Green OK"],
        "gui.unit_operations.computer_maintenance.light.yellow": ["黄灯 低寿命", "Yellow low"],
        "gui.unit_operations.computer_maintenance.light.red": ["红灯 需更换", "Red replace"],
        "gui.unit_operations.computer_maintenance.have": ["背包 %s", "Have %s"],
        "gui.unit_operations.computer_maintenance.btn_replace": ["更换", "Replace"],
        "gui.unit_operations.computer_maintenance.btn_full": ["已满", "Full"],
        "gui.unit_operations.computer_maintenance.prev": ["上一页", "Prev"],
        "gui.unit_operations.computer_maintenance.next": ["下一页", "Next"],
        "gui.unit_operations.computer_maintenance.replace_all": ["全部更换", "Replace All"],
        "gui.unit_operations.computer_maintenance.missing_items": [
            "背包缺少维护物品（红色项），无法更换", "Missing maintenance items in inventory (red)"],
        # 研究终端界面追加
        "gui.unit_operations.research_terminal.fault.net_conflict": [
            "线缆冲突", "Cable conflict"],
        "gui.unit_operations.research_terminal.fault.net_unloaded": [
            "网络未加载", "Network unloaded"],
        "gui.unit_operations.research_terminal.fault.no_psu": [
            "电源柜未接电", "PSU not energized"],
        "gui.unit_operations.research_terminal.fault.missing_cabinet": [
            "缺少最低柜机", "Missing cabinets"],
        "gui.unit_operations.research_terminal.fault.cpu_failed": [
            "计算柜全部失效", "All CPU failed"],
        "gui.unit_operations.research_terminal.top.chip_power": [
            "供电 %s/%s W", "Power %s/%s W"],
        "gui.unit_operations.research_terminal.status.power_label": ["供电", "Power"],
        "gui.unit_operations.research_terminal.status.power_val": [
            "%s / %s W（×%s%%）", "%s / %s W (x%s%%)"],
        "gui.unit_operations.research_terminal.status.cab_label": ["主机柜机", "Cabinets"],
        "gui.unit_operations.research_terminal.status.cab_val": [
            "%s/%s/%s/%s", "%s/%s/%s/%s"],
        "gui.unit_operations.research_terminal.btn.maintenance": ["维护", "Maintain"],
        "gui.unit_operations.research_terminal.status.maint_label": ["计算柜维护", "Maintenance"],
        "gui.unit_operations.research_terminal.status.maint_val": [
            "黄 %s · 红 %s", "Yellow %s · Red %s"],
        "gui.unit_operations.research_terminal.log.net": ["网络：%s", "Network: %s"],
        "gui.unit_operations.research_terminal.log.net_wiring": [
            "网络：邻接簇 %s 格 · 组件柜机 %s · 接线柱 %s · 链接 %s",
            "Network: cluster %s · cabled cabinets %s · connectors %s · links %s"],
    }

    # 手册《计算设备新架构 v6 · 后期维护》页（10–25 模块：14 个）
    MANUAL_ZH = {
        "gui.unit_operations.manual.machine.computer_architecture": "计算设备新架构 v6 · 后期维护",
        "manual.computer_architecture.l1": "计算设备采用单格终端 + 单格机柜网络：晶体管终端（T2）与小型机终端（T1）都是单格终端。终端与任意 6 邻接的单格机柜自动并簇；远处各簇用数据接线柱与数据线轴连接。电源柜供电，空手右键终端打开研究界面。",
        "manual.computer_architecture.l2": "6 种统一单格机柜（每格 1 台，任意位置或朝向，紧贴即自动并入邻接簇）：计算柜（CPU 列 +1；100 W；独立维护单元）、存储柜（队列槽 +2；60 W）、电源柜（已接电时供电 600 W；不计功耗；只进不出 FE）、散热柜（散热上限 +10 °C；40 W）、磁带柜（程序带预读 +10%/柜；30 W）、读卡柜（唯一物品进出口，空白卡进、废卡出；20 W）。终端自身功耗 50 W。晶体管与小型机的模块方块只作装饰与合成中间件，不参与网络成型与计数。",
        "manual.computer_architecture.l3": "邻接簇与数据线：终端 / 柜机 / 数据接线柱（unit_operations:data_connector，6 向表面贴装小接线柱）任意两者 6 邻接即自动成边；接线柱之间用数据线轴（data_cable_spool）连接 Links（连接表存于模组 SavedData，每维一份）：数据线轴 = 4 根数据线 + 1 个空线轴 createaddition:spool。手持数据线轴右键接线柱 A 选起点 → 右键 B 一次只连这一对（≤32 格、每柱 ≤6 条、单组件 ≤512 节点、不可重复；成功后清起点，不再顺延，下次需重新选点；生存消耗 1 个数据线轴并返还 1 个空线轴）；手持空线轴右键已连两端断开并返还 1 个数据线轴；空手 / 空线轴 / 已装线轴潜行右键接线柱断开该柱全部并返还数据线轴；空手右键接线柱查看链接。旧数据线 data_cable 只是合成材料，不能直接连接。方块事件 / 爆炸 / 活塞拆接线柱会清理 Links 并返还数据线轴。从终端 BFS：组件恰好 1 台终端 → 柜机归它；≥2 台 → 线缆冲突红字、柜机不计；0 台 → 未接入不计。未加载区块冻结上次快照。",
        "manual.computer_architecture.l4": "供电单元（PSU / W 口径）：每台「已接电」电源柜 = 600 W；已接电 = 近 5 秒（100 tick）有外部 FE 入库（FE 线 / 发电机 / 能量端口 / 创想附加接线器 + FE 线等）。总供电 = 已接电电源柜数 × 600；总功耗 = 终端 50 + 计算 100×n + 存储 60×n + 散热 40×n + 磁带 30×n + 读卡 20×n。总功耗 ≤ 总供电 → 满速；0 < 总供电 < 总功耗 → 按比例降速（速度 × 总供电/总功耗，进度不冻结）；总供电 0 → 停机冻结「电源柜未接电」，进度保留。节点原 FE 成本仍作为研究能耗从电源柜内部 FE 缓冲扣除。",
        "manual.computer_architecture.l5": "公式：基础速度 = (0.5 + 0.25×CPU) × (1 + 0.10×磁带)，再乘供电倍率（≤1）与维护预警倍率；队列 = max(1, 2×存储)；运行目标温 = 40 + 6×rank×(0.5 + CPU/4)；散热上限 = 55 + 10×散热；rank6 需散热柜 = ceil((3 + 9×CPU)/10)。硬性底线：≥1 计算柜、≥1 存储柜、≥1 电源柜、≥1 散热柜（磁带 / 读卡可选）；缺任一项 → 停机冻结、红字列出缺什么、进度与队列保留。过热仍走原回差停机。",
        "manual.computer_architecture.l6": "终端档位（上限）：T1 小型机终端 8/4/4/8/2（读卡柜 ≤4）；T2 晶体管终端 12/10/10/12/8（读卡柜 ≤8）。验证：T1 满配 8/4/4/8/2+读卡 = 1,490 W ≤ 2,400 W；T2 满配 12/10/10/12/8+读卡 = 2,590 W ≤ 6,000 W（满速只需 ≥5 台电源柜，3,000 W）；最省蓝图 310 W ≤ 600 W。超过档位上限的多余柜机不计入也不计功耗。",
        "manual.computer_architecture.l7": "后期维护总览：维护单元 = 计算柜（只 computer_cabinet_cpu；其它 5 种柜机没有寿命 / 灯 / 更换）。每个计算柜寿命 0..100% 存 BE NBT：晶体管计算柜（T2）满载寿命 3 小时（10,800 s），小型机计算柜（T1）10 小时（36,000 s）。只有研究真正推进时才按「时间 × 负载%」磨损，停机 / 待机不磨损。寿命 <30% 黄灯 + 黄字预警 + 整机速度 ×0.9（只乘一次不叠加）；寿命 = 0 红灯失效、该柜不计 CPU；全部计算柜失效 → 停机冻结「计算柜寿命耗尽」，进度与队列保留。",
        "manual.computer_architecture.l8": "维护物品与配方：晶体管计算柜（T2）每柜更换消耗 4 个机械动力的电子管（create:electron_tube），无需额外模组物品；maintenance_kit 保养套件 = 滤布×1 + 纸×2（无序 → 1），小型机计算柜每柜更换消耗 1 个保养套件。",
        "manual.computer_architecture.l9": "维护操作：手持机械动力电子管 / 保养套件右键计算柜 → 单柜更换（只消耗该柜所需）；右键终端 → 一键更换组件内全部磨损计算柜。空手右键计算柜（已接入终端时）或点研究终端界面顶栏「维护」按钮 → 打开维护 / 更换界面：逐柜列出位置编号、寿命条与百分比、指示灯（绿 / 黄 / 红）、所需维护物品与数量、背包持有数，提供「更换」与「全部更换」；缺件红字提示。换新只回满该柜寿命，不重置研究进度、队列与已投入材料。",
        "manual.computer_architecture.l10": "计算柜外部指示灯：方块态 light = 0 绿（正常）/ 1 黄（低寿命预警 <30%）/ 2 红（失效，需要更换）。灯在模型正面右上方凸出小灯（三套模型 computer_cabinet_cpu / _light1 / _light2），由 BE 以 UPDATE_CLIENTS 单独更新（不触发邻居级联）；护目镜与终端界面也显示各计算柜寿命汇总（黄灯数 / 红柜数）。",
        "manual.computer_architecture.l11": "搭建网络：把终端与计算柜、存储柜、电源柜、散热柜紧贴摆成一簇，至少各 1 台，再给电源柜接入 FE。需要更高 CPU、更多队列或散热时，继续在簇上贴更多机柜，不要超过终端档位上限。把机柜分开放到远处时，用数据接线柱与数据线轴连接各簇。",
        "manual.computer_architecture.l12": "随包提供两张机房蓝图：小型机房-最省蓝图是 3×1×3 共 7 格（T1 终端 + 1 计算柜、1 存储柜、1 电源柜、2 散热柜、1 读卡柜），全部 6 邻接，不用接线柱和线，310 W ≤ 600 W；晶体管机房-拉线分散蓝图是 54×1×5 共 72 格（T2 终端 + 52 台机柜，按 12/10/10/12/8 上限配置，另加 1 台读卡柜和 18 个数据接线柱）。蓝图不带线缆链接：放好后，手持数据线轴在相邻接线柱之间补 17 条链接，每条消耗 1 个数据线轴并返还 1 个空线轴。",
        "manual.computer_architecture.l13": "交互与护目镜：右键终端（即使缺柜 / 未接电也打开研究界面，红字报缺项与停机理据）；潜行右键终端 / 机柜 / 接线器报状态摘要；Create 扳手右键只报状态不旋转；潜行右键机柜 / 终端强制下一 tick 重扫。护目镜：终端显示已用 / 总供电 W、供电倍率、柜机计数、邻接簇格数、接线柱 / 链接 / 终端数、电源柜接电台数与外部输入 FE/s、黄灯 / 红柜数、温度与当前研究；机柜显示角色、寿命与灯色、归属终端 / 未接入。多终端共享同一份研究进度时按「最小坐标就绪终端」驱动（驱动租约），防双倍推进与重复扣 FE。",
        "manual.computer_architecture.l14": "FE 隔离：只有 computer_cabinet_psu 注册「只进不出」FE 能力；只有 computer_card_reader 注册物品输入 / 输出（代理归属终端的空白卡 / 废卡槽）；终端、其它 5 种柜机与数据接线柱零能力。data_cable 与 data_cable_spool 都是普通物品、不带 FE；创想附加 FE 电线不作为数据线。数据接线柱不注册任何 FE 能力：贴着电源柜也不会变成电源柜的 FE 口，外部 FE 只经方块自身端口进出。数据接线柱无模式可切；拆链不使用扳手：空线轴右键已连两端拆一条，空手 / 空线轴 / 已装线轴潜行右键拆该柱全部。",
    }
    MANUAL_EN = {
        "gui.unit_operations.manual.machine.computer_architecture": "Computing Architecture v6 - Maintenance",
        "manual.computer_architecture.l1": "Computing devices use a network of single-block terminals and single-block cabinets: the Transistor Terminal (T2) and Minicomputer Terminal (T1) are both single-block terminals. A terminal automatically joins any 6-adjacent single-block cabinets into a cluster; distant clusters are linked with data connectors and data cable spools. Power Supply Cabinets supply power; right-click a terminal with an empty hand to open the research interface.",
        "manual.computer_architecture.l2": "Six unified single-block cabinets (1 per block, any position or facing; 6-adjacent blocks join the cluster automatically): Compute Cabinet (+1 CPU column, 100 W, independent maintenance unit), Storage Cabinet (+2 queue slots, 60 W), Power Supply Cabinet (600 W while energized, no draw, FE in only), Cooling Cabinet (+10 °C heat cap, 40 W), Tape Cabinet (+10% tape prefetch each, 30 W), and Card Reader Cabinet (the only item I/O: blank cards in, spent cards out, 20 W). The terminal itself draws 50 W. Transistor and minicomputer module blocks are only decoration and crafting intermediates; they do not form or count toward a network.",
        "manual.computer_architecture.l3": "Adjacent clusters and data cables: terminal / cabinets / data connectors (unit_operations:data_connector, small surface-mounted connector) form automatic edges when 6-adjacent; connectors link through data cable spools (data_cable_spool; Links are stored in the mod's per-dimension SavedData). A data cable spool = 4 data cables + 1 empty spool (createaddition:spool). Hold a data cable spool, right-click connector A to pick a start, then right-click B to link that single pair (max 32 blocks, max 6 per connector, max 512 nodes per component, no duplicates; a successful link clears the start instead of advancing it, so pick a new start next time; Survival consumes 1 data cable spool and returns 1 empty spool). Right-click a linked pair with an empty spool to cut it and return 1 data cable spool; sneak+right-click (empty hand, empty spool, or loaded spool) cuts all links at a connector and returns data cable spools; empty right-click shows links. Raw data_cable is only a crafting material and cannot connect directly. Block events / explosions / pistons clean Links and return data cable spools. BFS from terminal: exactly 1 terminal = owned; 2+ = conflict (red, cabinets not counted); 0 = unconnected. Unloaded chunks freeze the last snapshot.",
        "manual.computer_architecture.l4": "PSU / W supply: each energized PSU cabinet supplies 600 W; energized means external FE input within the last 5 s (100 ticks) via FE cables / generators / energy ports / CA connectors + FE wire. Supply = energized PSUs x 600. Draw = terminal 50 + CPU 100n + storage 60n + fan 40n + tape 30n + reader 20n. Draw <= supply = full speed; 0 < supply < draw scales speed by supply/draw without freezing; supply 0 halts and freezes with red 'PSU not energized' and keeps progress. Research FE cost is still paid from PSU internal FE buffers.",
        "manual.computer_architecture.l5": "Formulas: base speed = (0.5 + 0.25 x CPU) x (1 + 0.10 x tape), then multiplied by supply ratio (<=1) and maintenance warning factor; queue = max(1, 2 x storage); target temperature = 40 + 6 x rank x (0.5 + CPU/4); heat capacity = 55 + 10 x fan; fans needed at rank6 = ceil((3 + 9 x CPU)/10). Minimums: 1 CPU, 1 storage, 1 PSU, 1 fan (tape / reader optional); missing any halts and freezes, lists what is missing in red and keeps progress and queue. Overheat keeps the original hysteresis halt.",
        "manual.computer_architecture.l6": "Terminal tiers: T1 minicomputer 8/4/4/8/2 (reader cap 4); T2 transistor 12/10/10/12/8 (reader cap 8). Checks: T1 full 8/4/4/8/2 + reader = 1,490 W <= 2,400 W; T2 full 12/10/10/12/8 + reader = 2,590 W <= 6,000 W (full speed needs only 5 PSUs, 3,000 W); minimum blueprint 310 W <= 600 W. Cabinets beyond the tier cap are not counted and draw no power.",
        "manual.computer_architecture.l7": "Maintenance overview: maintenance units are compute cabinets only (computer_cabinet_cpu; the other 5 cabinet types have no lifespan / lamp / replacement). Each compute cabinet has 0..100% lifespan stored in BE NBT: transistor CPU cabinets (T2) last 3 hours at full load (10,800 s), minicomputer CPU cabinets (T1) 10 hours (36,000 s). Wear only happens while research actually advances, by time x load%; halted/idle does not wear. Below 30%: yellow lamp + warning + whole machine speed x0.9 (once, not stacking); at 0%: red lamp, failed, excluded from CPU; all compute cabinets failed halts and freezes with progress kept.",
        "manual.computer_architecture.l8": "Maintenance items: each transistor compute cabinet (T2) replacement costs 4 Create electron tubes (create:electron_tube), no extra mod item required; maintenance_kit = filter cloth x1 + paper x2 (shapeless -> 1); each minicomputer compute cabinet costs 1 kit.",
        "manual.computer_architecture.l9": "Maintenance actions: right-click a compute cabinet with an electron tube / kit replaces that single cabinet; right-click the terminal replaces every worn compute cabinet in the component. Empty-hand right-click a connected compute cabinet, or the 'Maintain' button in the research terminal top bar, opens the maintenance UI: each cabinet row shows position index, lifespan bar and percent, lamp (green / yellow / red), required item and count, inventory count, plus Replace and Replace All buttons; missing items show red text. Replacement only refills lifespan and never resets research progress, queue or invested materials.",
        "manual.computer_architecture.l10": "Compute cabinet external lamp: blockstate light = 0 green (OK) / 1 yellow (low lifespan <30%) / 2 red (failed, replace needed). The lamp protrudes at the front top-right of the model (models computer_cabinet_cpu / _light1 / _light2) and is updated by the BE with UPDATE_CLIENTS only (no neighbor cascade). Goggles and the terminal UI also show lifespan summary (yellow / red counts).",
        "manual.computer_architecture.l11": "Building a network: place the terminal next to at least 1 Compute Cabinet, 1 Storage Cabinet, 1 Power Supply Cabinet and 1 Cooling Cabinet in one tight cluster, then feed FE into the Power Supply Cabinet. Add more cabinets to the cluster when you need more CPU, queue slots or cooling, without exceeding the terminal tier limits. When cabinets need to sit far apart, link the clusters with data connectors and data cable spools.",
        "manual.computer_architecture.l12": "Two bundled room blueprints are provided: the Small Machine Room - Cheapest blueprint is 3x1x3, 7 blocks (T1 terminal + 1 Compute, 1 Storage, 1 Power Supply and 2 Cooling Cabinets, plus 1 Card Reader), all 6-adjacent, with no connectors or cables, 310 W <= 600 W. The Transistor Machine Room - Cabled Distributed blueprint is 54x1x5, 72 blocks (T2 terminal + 52 cabinets at the 12/10/10/12/8 cap, plus 1 Card Reader and 18 data connectors). Blueprints do not include cable links: after placing, use data cable spools to add 17 links between adjacent connectors; each link consumes 1 data cable spool and returns 1 empty spool.",
        "manual.computer_architecture.l13": "Interaction and goggles: right-click terminal opens research UI (even with missing cabinets / unpowered, showing red reasons); sneak right-click terminal / cabinet / connector prints status; Create wrench only reports status; sneak right-click cabinet / terminal forces a rescan. Goggles show draw/supply W, supply ratio, cabinet counts, cluster size, connectors / links / terminals, energized PSUs and external FE/s, yellow/red units, temperature and current research; cabinets show role, lifespan and lamp colour, owner terminal or unconnected. Multiple terminals share one research progress: the lowest-coordinate ready terminal drives it (drive lease) to avoid double advance and double FE drain.",
        "manual.computer_architecture.l14": "FE isolation: only computer_cabinet_psu exposes input-only FE; only computer_card_reader exposes item input/output (delegating to its owning terminal's blank/spent card slots); terminals, the other 5 cabinets and data connectors expose nothing. data_cable and data_cable_spool are plain items with no FE; Create Addition FE wires are not data cables. Data connectors expose no FE capability, so attaching one to a PSU does not turn it into an FE port; external FE enters only through the block's own ports. Data connectors have no mode; cutting links does not use a wrench: right-click a linked pair with an empty spool to cut one link, or sneak+right-click with an empty hand, an empty spool, or a loaded spool to cut all links at that connector.",
    }
    for k, v in MANUAL_ZH.items():
        LANG[k] = [v, MANUAL_EN[k]]

    JEI = {
        "computer_cabinet_cpu": [
            "计算柜（单格）：每个贡献 1 列 CPU（速度/发热按公式），是独立维护单元；内置电子管组有寿命（满载 3 小时），磨损 <30% 黄灯并降速 ×0.9，=0 红灯失效不计 CPU。手持机械动力电子管右键 / 空手右键打开维护界面更换（4 电子管/柜，create:electron_tube）。",
            "Compute Cabinet (single block): each adds +1 CPU column and is an independent maintenance unit. Built-in electron-tube bank wears only while research runs (3 h full life); below 30% yellow lamp and x0.9 speed; at 0% red and not counted. Replace with 4 Create electron tubes (create:electron_tube) via right-click or maintenance UI."],
        "computer_cabinet_storage": [
            "存储柜（单格）：每台存储列 +1、队列槽 +2（槽位 = max(1, 2×存储柜)）；功耗 60 W；无寿命无需维护。",
            "Storage Cabinet (single block): +1 storage column, +2 queue slots (slots = max(1, 2 x storage)); draws 60 W; no lifespan/maintenance."],
        "computer_cabinet_psu": [
            "电源柜（单格）：供电单元 PSU，额定 600 W/台；必须近 5 秒有外部 FE 入库才算已接电（只进不出 FE 能力）；不计功耗；全部未接电 → 停机冻结「电源柜未接电」。",
            "Power Supply Cabinet: 600 W per energized unit; energized only if external FE entered within the last 5 s (input-only FE capability); not counted in draw; zero supply halts and freezes."],
        "computer_cabinet_fan": [
            "散热柜（单格）：每台散热上限 +10 °C（55 + 10×散热柜）；功耗 40 W；rank6 需 ceil((3+9×CPU)/10) 台；无寿命无需维护。",
            "Cooling Cabinet: +10 C heat capacity each (55 + 10 x fans); draws 40 W; rank6 needs ceil((3+9xCPU)/10) fans; no maintenance."],
        "computer_cabinet_tape": [
            "磁带柜（单格）：程序带预读，每柜研究速度额外 +10%（与 CPU 倍率相乘）；功耗 30 W；无寿命无需维护。",
            "Tape Cabinet: program tape pre-read, +10% research speed each (multiplies CPU speed); draws 30 W; no maintenance."],
        "computer_card_reader": [
            "读卡柜（单格）：唯一物品进出口 —— 空白卡进 / 废卡出（任何一面）；代理归属终端的 2 格卡槽；功耗 20 W；未接入终端时无物品能力。",
            "Card Reader Cabinet: the only item I/O - blank cards in / spent cards out on any face; proxies the owning terminal's 2 card slots; draws 20 W; no capability when unconnected."],
        "data_cable": [
            "数据线（堆叠 64）：合成数据线轴的材料（中间件），不能直接连接。配方：铜板×1 + 红石×1 → 6。数据线轴：4 根数据线围住 1 个 Create Addition 空线轴（createaddition:spool）→ 1 个数据线轴。连接时手持数据线轴右键数据接线柱（data_connector）A 选起点 → 右键 B 一次只连这一对（≤32 格/每柱 ≤6/组件 ≤512；生存消耗 1 个数据线轴并返还 1 个空线轴）；空线轴右键已连两端拆链并返还 1 个数据线轴；空手 / 空线轴 / 已装线轴潜行右键接线柱断开全部并返还数据线轴。非 FE 线；其它模组的电线不作为数据线。",
            "Data Cable (stack 64): material for Data Cable Spools and a crafting intermediate; it cannot connect directly. Recipe: 1 copper sheet + 1 redstone -> 6. Data Cable Spool: 4 data cables around 1 Create Addition empty spool (createaddition:spool) -> 1 data cable spool. To connect, hold a data cable spool and right-click data connector (data_connector) A to pick a start, then right-click B to link that single pair (<=32 blocks / <=6 per connector / <=512 nodes per component; Survival consumes 1 data cable spool and returns 1 empty spool). Right-click a linked pair with an empty spool to cut it and return 1 data cable spool; sneak+right-click (empty hand, empty spool, or loaded spool) cuts all links at a connector and returns data cable spools. Not an FE wire; FE wires from other mods are not data cables."],
        "maintenance_kit": [
            "保养套件：小型机计算柜（T1，每次更换 1 个）的维护耗材；也用于旧版小型机 8 块处理器板折算单元。配方：滤布×1 + 纸×2 → 1。",
            "Maintenance Kit: maintenance item for minicomputer compute cabinets (T1, 1 per replacement) and the 8 converted processor boards of the legacy minicomputer. Recipe: filter cloth x1 + paper x2 -> 1."],
    }
    for iid, pair in JEI.items():
        LANG["jei.unit_operations.info." + iid + ".1"] = pair

    for lang_file, idx in (("zh_cn.json", 0), ("en_us.json", 1)):
        path = os.path.join(ASSETS, "lang", lang_file)
        doc = json.loads(open(path, encoding="utf-8").read())
        changed_here = False
        for k, v in LANG.items():
            if doc.get(k) != v[idx]:
                doc[k] = v[idx]
                changed_here = True
        if changed_here:
            changed += 1
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")

    print("=" * 68)
    print("计算设备新架构 v6 资产生成完成：变更 %d 个文件" % changed)


if __name__ == "__main__":
    main()
