#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
30-C 工业岩石资产生成器（2026-11-23）
================================================

为 5 种工业岩石方块 + 2 件工业岩石加工物生成本轮全部美术资产：

  方块 16×16 贴图      assets/unit_operations/textures/block/<id>.png
  方块模型             assets/unit_operations/models/block/<id>.json
  blockstate           assets/unit_operations/blockstates/<id>.json
  方块物品模型         assets/unit_operations/models/item/<id>.json
  方块掉落表           data/unit_operations/loot_table/blocks/<id>.json
  加工物 16×16 图标    assets/unit_operations/textures/item/<item>.png
  加工物物品模型       assets/unit_operations/models/item/<item>.json

外加证据图（默认写到 预览/岩石-资产/）：
  ind-blocks-8x.png   5 张方块贴图 8× 并排（玻璃带棋盘底，看得出来半透明）
  ind-items-8x.png    2 张加工物图标 8× 并排
  ind-iso.png         5 个方块的等轴测（玻璃低 alpha）

口径（memory/mc-unit-operations-design-language.md）：
  - 工业岩石是**加工件**，可用机器件语言：2~3 同族色 + 1px 暗边 + 一条结构线；
    但玻璃必须**半透明**（alpha<255），砖/铸石按材质，滑石按软岩低对比噪声。
  - 近白 0（L>0.85 且彩度<0.08）；无共用高光；无无意义噪点；不复制粘贴。
  - 每张独立设计、独立 seed。

🔴 幂等：同样的输入跑两次，PNG/JSON 逐字节相同。
🔴 用法（工程根目录）：
      python 工具/gen_industrial_rock_assets.py
      python 工具/gen_industrial_rock_assets.py --tex-only   # 只重画贴图
      python 工具/gen_industrial_rock_assets.py --check      # 只打印，不落盘
"""

import io
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
PREVIEW = os.path.join(ROOT, "预览", "岩石-资产")
MANIFEST = os.path.join(HERE, ".gen_industrial_rock_assets.manifest.json")

sys.path.insert(0, HERE)
import gen_litho_process_assets as L  # noqa: E402
import gen_fab_items as F  # noqa: E402  （只借粉末画法；写口仍在本脚本）

_blank = L._blank
metrics = L.metrics

# 顺序 = ModIndustrialRocks.BLOCK_IDS / ITEM_IDS。
BLOCKS = ["lead_glass", "borosilicate_glass_block", "acid_resistant_brick",
          "cast_stone", "talc"]
ITEMS = ["talc_powder", "basalt_fiber"]
GLASS = ("lead_glass", "borosilicate_glass_block")  # 固定顺序（避免 set 迭代跨进程随机导致证据图不幂等）


def _hash01(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 362437) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def puta(im, x, y, rgba):
    if 0 <= x < 16 and 0 <= y < 16:
        im.putpixel((x, y), rgba)


def fill(im, x0, y0, x1, y1, rgba):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            puta(im, x, y, rgba)


def hline(im, y, x0, x1, rgba):
    for x in range(x0, x1 + 1):
        puta(im, x, y, rgba)


def vline(im, x, y0, y1, rgba):
    for y in range(y0, y1 + 1):
        puta(im, x, y, rgba)


def _opaque(im):
    """把一块（含 alpha）图铺平到不透明底，仅用于「色阶/近白」统计。"""
    px = im.load()
    n = 0
    for y in range(16):
        for x in range(16):
            if px[x, y][3] >= 128:
                n += 1
    return n


# ══════════════════════════════════════════════════════════════════════
#  方块贴图
# ══════════════════════════════════════════════════════════════════════

def tex_lead_glass():
    """铅玻璃：暖灰玻璃。半透明底 + 左上亮棱 / 右下暗棱 + 一条竖向反光。"""
    base = (150, 158, 150, 152)
    lit = (178, 186, 178, 200)
    dark = (112, 120, 114, 212)
    gleam = (192, 198, 190, 150)
    im = _blank()
    fill(im, 0, 0, 15, 15, base)
    hline(im, 0, 0, 15, lit)
    vline(im, 0, 0, 15, lit)
    hline(im, 15, 0, 15, dark)
    vline(im, 15, 0, 15, dark)
    vline(im, 9, 4, 11, gleam)
    puta(im, 9, 3, (200, 206, 198, 150))
    return im


def tex_borosilicate_glass_block():
    """硼硅玻璃块：冷青绿。半透明底 + 亮/暗棱 + 一条斜向反光（与铅玻璃不同形）。"""
    base = (150, 180, 186, 146)
    lit = (180, 206, 210, 200)
    dark = (108, 134, 140, 210)
    gleam = (196, 214, 216, 148)
    im = _blank()
    fill(im, 0, 0, 15, 15, base)
    hline(im, 0, 0, 15, lit)
    vline(im, 0, 0, 15, lit)
    hline(im, 15, 0, 15, dark)
    vline(im, 15, 0, 15, dark)
    for i in range(6):
        puta(im, 4 + i, 11 - i, gleam)
    return im


def tex_acid_resistant_brick():
    """耐酸砖 / 化工陶瓷：陶瓦红砖 + 错缝灰浆 + 每行顶面高光 + 1px 暗边。"""
    base = (150, 78, 62, 255)
    lit = (176, 104, 84, 255)
    dark = (104, 52, 42, 255)
    mortar = (118, 64, 52, 255)
    im = _blank()
    fill(im, 0, 0, 15, 15, base)
    # 水平灰浆（两行砖）
    hline(im, 5, 0, 15, mortar)
    hline(im, 10, 0, 15, mortar)
    # 竖向灰浆（错缝）
    vline(im, 5, 0, 4, mortar)
    vline(im, 11, 6, 9, mortar)
    vline(im, 5, 11, 15, mortar)
    # 每行砖的顶面高光（跳过灰浆列）
    for x in range(16):
        if x not in (5, 11):
            puta(im, x, 0, lit)
            puta(im, x, 6, lit)
            puta(im, x, 11, lit)
    # 1px 暗边
    hline(im, 15, 0, 15, dark)
    vline(im, 15, 0, 15, dark)
    return im


def tex_cast_stone():
    """铸石：玄武岩铸件。深灰 4 阶抖动 + 1px 暗边 + 一条斜向铸造缝 + 稀疏铸纹。"""
    pal = [(46, 46, 50), (60, 60, 64), (74, 74, 78), (90, 90, 94)]
    im = _blank()
    for y in range(16):
        for x in range(16):
            v = (0.55 * _hash01(x, y, 801)
                 + 0.45 * _hash01(x // 2, y // 2, 809))
            idx = 1 if v < 0.35 else (2 if v < 0.72 else 3)
            puta(im, x, y, pal[idx] + (255,))
    # 铸造缝（一条斜向结构线）
    for i in range(11):
        puta(im, 3 + i, 12 - i, (36, 36, 40, 255))
    # 稀疏铸纹：2×2 浅一档
    for gy in range(1, 15, 5):
        for gx in range(2, 15, 6):
            if _hash01(gx, gy, 811) > 0.55:
                continue
            cx = (gx + int(_hash01(gx, gy, 813) * 2)) % 15
            cy = (gy + int(_hash01(gx, gy, 817) * 2)) % 15
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                xx, yy = cx + dx, cy + dy
                if yy < 14:
                    puta(im, xx, yy, pal[3] + (255,))
    # 1px 暗边
    hline(im, 0, 0, 15, pal[0] + (255,))
    vline(im, 0, 0, 15, pal[0] + (255,))
    hline(im, 15, 0, 15, pal[0] + (255,))
    vline(im, 15, 0, 15, pal[0] + (255,))
    return im


def tex_talc():
    """滑石 / 皂石：软岩。浅灰绿 6 阶低对比噪声 + 少量滑石丝绢光泽短纹，无外框。"""
    pal = [(140, 148, 140), (152, 160, 152), (164, 172, 164),
           (176, 183, 176), (186, 192, 186), (196, 201, 195)]
    weights = [0.08, 0.17, 0.25, 0.24, 0.16, 0.10]
    im = _blank()

    def quant(v):
        cum = 0.0
        for i, w in enumerate(weights):
            cum += w
            if v < cum:
                return i
        return len(weights) - 1

    for y in range(16):
        for x in range(16):
            v = (0.55 * F_vnoise(x, y, 4, 4, 901)
                 + 0.45 * _hash01(x, y, 907))
            v = 0.5 + (v - 0.5) * 1.9          # 拉开对比，保证 5~6 阶都用上
            puta(im, x, y, pal[quant(min(1.0, max(0.0, v)))] + (255,))
    # 丝绢光泽：4 条 2~3px 短亮纹（只 +1 阶）
    for k in range(4):
        x = int(_hash01(k, 1, 911) * 16)
        y = int(_hash01(k, 2, 911) * 16)
        ln = 2 + int(_hash01(k, 3, 911) * 2)
        for i in range(ln):
            xx = (x + i) % 16
            yy = (y + (1 if _hash01(xx, y, 913) < 0.3 else 0)) % 16
            r, g, b, a = im.getpixel((xx, yy))
            idx = pal.index((r, g, b)) if (r, g, b) in pal else 3
            if idx < 5:
                puta(im, xx, yy, pal[idx + 1] + (255,))
    return im


def F_vnoise(x, y, px, py, seed):
    """周期值噪声（同 gen_rock_assets 口径，平铺安全）。"""
    ux = x * px / 16.0
    uy = y * py / 16.0
    ix, iy = int(math.floor(ux)), int(math.floor(uy))
    tx, ty = ux - ix, uy - iy
    i0, i1 = ix % px, (ix + 1) % px
    j0, j1 = iy % py, (iy + 1) % py
    sx = tx * tx * (3.0 - 2.0 * tx)
    sy = ty * ty * (3.0 - 2.0 * ty)
    a = _hash01(i0, j0, seed)
    b = _hash01(i1, j0, seed)
    c = _hash01(i0, j1, seed)
    d = _hash01(i1, j1, seed)
    top = a + (b - a) * sx
    bot = c + (d - c) * sx
    return top + (bot - top) * sy


BLOCK_TEXTURES = {
    "lead_glass": tex_lead_glass,
    "borosilicate_glass_block": tex_borosilicate_glass_block,
    "acid_resistant_brick": tex_acid_resistant_brick,
    "cast_stone": tex_cast_stone,
    "talc": tex_talc,
}


# ══════════════════════════════════════════════════════════════════════
#  加工物图标
# ══════════════════════════════════════════════════════════════════════

TALC_PAL = [(120, 128, 120), (140, 148, 140), (160, 168, 160),
            (178, 186, 178), (194, 200, 194), (206, 211, 205)]


def item_talc_powder():
    """滑石粉：2026-12-30 改用原版红石粉 88px 轮廓模板（原 6 阶浅灰绿，variant=2）。"""
    return F.make_redstone_powder(TALC_PAL, 2)


def item_basalt_fiber():
    """玄武岩纤维：成束纤维（6px 宽实心束 + 中段绑带），深灰 4 阶。"""
    pal = [(56, 58, 64), (78, 81, 88), (102, 105, 112), (126, 130, 138)]
    im = _blank()
    # 实心束：x 5..10，y 2..13；竖向纤维条纹（每条 ≥2px，iso 低）
    for y in range(2, 14):
        for x in range(5, 11):
            stripe = (x - 5) // 2  # 0,0,1,1,2,2
            tone = pal[(stripe + (1 if y % 5 == 0 else 0)) % 4]
            puta(im, x, y, tone + (255,))
    # 束端收口（上下各缩 1px）
    fill(im, 5, 1, 10, 1, pal[1] + (255,))
    for x in (5, 10):
        puta(im, x, 1, pal[0] + (255,))
    # 中段绑带（2px，横跨束身）
    hline(im, 7, 4, 11, pal[3] + (255,))
    hline(im, 8, 4, 11, pal[2] + (255,))
    puta(im, 4, 7, pal[1] + (255,))
    puta(im, 11, 8, pal[1] + (255,))
    return im


ITEM_TEXTURES = {
    "talc_powder": item_talc_powder,
    "basalt_fiber": item_basalt_fiber,
}


# ══════════════════════════════════════════════════════════════════════
#  校验
# ══════════════════════════════════════════════════════════════════════

def near_white_count(im):
    px = im.load()
    n = 0
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            chroma = (max(r, g, b) - min(r, g, b)) / 255.0
            if lum > 0.85 and chroma < 0.08:
                n += 1
    return n


def unique_colors(im):
    px = im.load()
    return len({px[x, y][:3] for y in range(16) for x in range(16)
                if px[x, y][3] >= 128})


def alpha_pixels(im):
    px = im.load()
    return sum(1 for y in range(16) for x in range(16) if px[x, y][3] < 255)


# ══════════════════════════════════════════════════════════════════════
#  落盘
# ══════════════════════════════════════════════════════════════════════

def _write_bytes_if_changed(path, data):
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)
    return True


def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def write_json(path, data):
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    _write_bytes_if_changed(path, text.encode("utf-8"))


def write_png(path, im):
    _write_bytes_if_changed(path, _png_bytes(im))


def block_model(block):
    model = {
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "unit_operations:block/" + block},
    }
    if block in GLASS:
        model["render_type"] = "minecraft:translucent"
    return model


def blockstate(block):
    return {"variants": {"": {"model": "unit_operations:block/" + block}}}


def item_block_model(block):
    return {"parent": "unit_operations:block/" + block}


def item_flat_model(item):
    return {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": "unit_operations:item/" + item},
    }


def loot_table(block):
    return {
        "type": "minecraft:block",
        "pools": [{
            "bonus_rolls": 0.0,
            "conditions": [{"condition": "minecraft:survives_explosion"}],
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + block}],
            "rolls": 1.0,
        }],
    }


def rel(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


# ══════════════════════════════════════════════════════════════════════
#  证据图
# ══════════════════════════════════════════════════════════════════════

def _checker(size=16):
    im = Image.new("RGBA", (size, size), (210, 210, 206, 255))
    px = im.load()
    for y in range(size):
        for x in range(size):
            if (x // 4 + y // 4) % 2 == 0:
                px[x, y] = (188, 188, 184, 255)
    return im


def sheet(textures, path, scale=8, gap=10, checker=False):
    tile = 16 * scale
    label_h = 16
    W = len(textures) * tile + (len(textures) - 1) * gap
    H = tile + label_h + 8
    img = Image.new("RGBA", (W, H), (232, 232, 230, 255))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None
    for i, (kid, tex) in enumerate(textures):
        x = i * (tile + gap)
        if checker:
            board = _checker(16).resize((tile, tile), Image.NEAREST)
            img.paste(board, (x, 4))
        big = tex.resize((tile, tile), Image.NEAREST)
        img.paste(big, (x, 4), big)
        if font is not None:
            draw.text((x + 2, tile + 6), kid, fill=(40, 40, 40, 255), font=font)
    _write_bytes_if_changed(path, _png_bytes(img))
    return path


def main(argv):
    tex_only = "--tex-only" in argv
    check_only = "--check" in argv

    block_tex = {bid: fn() for bid, fn in BLOCK_TEXTURES.items()}
    item_tex = {iid: fn() for iid, fn in ITEM_TEXTURES.items()}

    problems = []
    print("30-C 工业岩石资产：")
    for bid, im in block_tex.items():
        nw = near_white_count(im)
        uc = unique_colors(im)
        ap = alpha_pixels(im)
        glass = bid in GLASS
        print("  方块 %-26s 色阶=%2d 近白=%d 半透明像素=%3d/256 %s"
              % (bid, uc, nw, ap, "（玻璃）" if glass else ""))
        if glass:
            if ap < 200:
                problems.append("%s 半透明像素不足 %d（玻璃应大面积半透明）" % (bid, ap))
            if not 2 <= uc <= 5:
                problems.append("%s 玻璃用色 %d（要求 2~5）" % (bid, uc))
        else:
            if not 3 <= uc <= 9:
                problems.append("%s 方块贴图色阶 %d（要求 3~9）" % (bid, uc))
        if nw:
            problems.append("%s 方块贴图有 %d 个近白像素" % (bid, nw))
    for iid, im in item_tex.items():
        m = metrics(im)
        nw = near_white_count(im)
        uc = unique_colors(im)
        iso_cap = 0.18 if iid == "talc_powder" else 0.0664
        print("  物品 %-26s iso=%.4f（上限 %.4f） 用色=%d 近白=%d"
              % (iid, m["iso"], iso_cap, uc, nw))
        if nw:
            problems.append("%s 物品图标有 %d 个近白像素" % (iid, nw))
        if m["iso"] > iso_cap:
            problems.append("%s 物品图标孤立像素率 %.4f 超限（上限 %.4f）"
                            % (iid, m["iso"], iso_cap))
    if problems:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(problems))

    produced = []
    tex_block_dir = os.path.join(ASSETS, "textures", "block")
    tex_item_dir = os.path.join(ASSETS, "textures", "item")
    model_block = os.path.join(ASSETS, "models", "block")
    model_item = os.path.join(ASSETS, "models", "item")
    blockstates = os.path.join(ASSETS, "blockstates")
    loot_dir = os.path.join(DATA, "loot_table", "blocks")

    for bid, im in block_tex.items():
        p = os.path.join(tex_block_dir, bid + ".png")
        produced.append(rel(p))
        if not check_only:
            write_png(p, im)
    for iid, im in item_tex.items():
        p = os.path.join(tex_item_dir, iid + ".png")
        produced.append(rel(p))
        if not check_only:
            write_png(p, im)

    if not tex_only:
        for bid in BLOCKS:
            targets = [
                os.path.join(model_block, bid + ".json"),
                os.path.join(blockstates, bid + ".json"),
                os.path.join(model_item, bid + ".json"),
                os.path.join(loot_dir, bid + ".json"),
            ]
            payloads = [block_model(bid), blockstate(bid),
                        item_block_model(bid), loot_table(bid)]
            for p, data in zip(targets, payloads):
                produced.append(rel(p))
                if not check_only:
                    write_json(p, data)
        for iid in ITEMS:
            p = os.path.join(model_item, iid + ".json")
            produced.append(rel(p))
            if not check_only:
                write_json(p, item_flat_model(iid))

    if not check_only and not tex_only:
        write_json(MANIFEST, {"generator": "gen_industrial_rock_assets.py",
                              "files": sorted(set(produced))})

    if not check_only and not tex_only:
        sheet(list(block_tex.items()),
              os.path.join(PREVIEW, "ind-blocks-8x.png"), checker=False)
        # 玻璃单开一张带棋盘底的，确认半透明
        sheet([(k, block_tex[k]) for k in GLASS],
              os.path.join(PREVIEW, "ind-glass-checker-8x.png"), checker=True)
        sheet(list(item_tex.items()),
              os.path.join(PREVIEW, "ind-items-8x.png"))
        print("  证据图 -> %s" % rel(PREVIEW))

    print("共 %d 个资源文件%s。" % (len(produced),
                                    "（--check 未落盘）" if check_only else "已落盘"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
