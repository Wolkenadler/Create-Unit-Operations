#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/终局奇观GUI-20261230-按钮图标/gen_preview.py
生成「终局奇观 6 台按钮行：改前（汉字）/ 改后（11×11 像素图标）」对比图 + 图标图例。

数据源（只读）：
  · 预览/终局奇观GUI-20261228/_work/<mid>/panel.json（旧静态设计稿）
  · 工具/gen_endgame_gui_art.py 的 MASKS（动态区遮罩）
  · src/.../client/gui/PanelIcons.java（11×11 点阵）
  · src/.../menu/EndgameMachineLayout.java（按钮坐标 / 图标 / 动作）

跑法：python 预览/终局奇观GUI-20261230-按钮图标/gen_preview.py（幂等）
"""
from __future__ import annotations

import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, "预览", "终局奇观GUI-20261228", "_work")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
GEN_ART = os.path.join(ROOT, "工具", "gen_endgame_gui_art.py")
PANEL_ICONS = os.path.join(JAVA, "client", "gui", "PanelIcons.java")
LAYOUT = os.path.join(JAVA, "menu", "EndgameMachineLayout.java")

MIDS = ["aggregation_field", "molecular_reassembler", "void_distillation_tower",
        "bedrock_foundry", "spatial_compressor", "bedrock_forge"]
ZH = {
    "aggregation_field": "超固态物质聚合场",
    "molecular_reassembler": "分子重组仪",
    "void_distillation_tower": "虚空蒸馏塔",
    "bedrock_foundry": "基岩合金熔铸炉",
    "spatial_compressor": "空间压缩工厂",
    "bedrock_forge": "基岩合金锻造台",
}

FONT_ZH = r"C:\Windows\Fonts\msyh.ttc"
FONT_ZH_B = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

SC = 4  # 最终放大倍数（像素画 1:1 → 4×）


def hex_rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def parse_masks():
    src = open(GEN_ART, encoding="utf8").read()
    out = {}
    for mid in MIDS:
        m = re.search(r'"%s":\s*\[(.*?)\n    \],' % mid, src, re.S)
        if not m:
            raise SystemExit("mask not found: " + mid)
        rects = []
        for line in m.group(1).splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            for cm in re.finditer(r"_cell\((\d+),\s*(\d+)\)", line):
                rects.append((int(cm.group(1)), int(cm.group(2)), 18, 18))
            for tm in re.finditer(r"\((\d+),\s*(\d+),\s*(\d+),\s*(\d+)\)", line):
                rects.append(tuple(int(tm.group(i)) for i in range(1, 5)))
        out[mid] = rects
    return out


def parse_icons():
    src = open(PANEL_ICONS, encoding="utf8").read()
    out = {}
    for m in re.finditer(r"private static final String\[\] (\w+) = \{(.*?)\};", src, re.S):
        out[m.group(1)] = re.findall(r'"([^"]*)"', m.group(2))
    return out


def parse_layout():
    src = open(LAYOUT, encoding="utf8").read()
    out = {}
    for mid in MIDS:
        m = re.search(r"private static final Spec %s = new Spec\([\s\S]*?private static Button b|"
                      % {"aggregation_field": "AGG", "molecular_reassembler": "MOL",
                         "void_distillation_tower": "VOID", "bedrock_foundry": "FOUNDRY",
                         "spatial_compressor": "SPATIAL", "bedrock_forge": "FORGE"}[mid],
                      src)
        # 用机器 id 的 case 定位更稳：按 spec 变量块切
        var = {"aggregation_field": "AGG", "molecular_reassembler": "MOL",
               "void_distillation_tower": "VOID", "bedrock_foundry": "FOUNDRY",
               "spatial_compressor": "SPATIAL", "bedrock_forge": "FORGE"}[mid]
        start = src.index("private static final Spec %s = new Spec(" % var)
        end = src.find("private static final Spec ", start + 10)
        nxt = src.find("// 状态行/LED 颜色", start + 10)
        if end < 0 or nxt < end:
            end = nxt if nxt > 0 else len(src)
        block = src[start:end]
        btns = []
        for bm in re.finditer(
                r'b\((\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*Icon\.(\w+),\s*Action\.(\w+),\s*(\d+),\s*"(\w+)"\)',
                block):
            btns.append({"x": int(bm.group(1)), "y": int(bm.group(2)),
                         "w": int(bm.group(3)), "h": int(bm.group(4)),
                         "icon": bm.group(5), "action": bm.group(6),
                         "arg": int(bm.group(7)), "tip": bm.group(8)})
        out[mid] = btns
    return out


def render_ops(ops, crop, base_rgb, skip_rects=(), skip_bboxes=()):
    """把 panel.json 的 canvas ops 渲染到 crop=(x,y,w,h) 的 PIL 图像。"""
    cx, cy, cw, ch = crop
    img = Image.new("RGB", (cw, ch), base_rgb)
    dr = ImageDraw.Draw(img)
    fonts = {}

    def font(sz, bold=False, mono=False):
        key = (round(sz), bold, mono)
        if key not in fonts:
            path = FONT_MONO if mono else (FONT_ZH_B if bold else FONT_ZH)
            fonts[key] = ImageFont.truetype(path, max(4, round(sz)))
        return fonts[key]

    for o in ops:
        if o[0] == "r":
            x, y, w, h, col = o[1], o[2], o[3], o[4], o[5]
            for sr in skip_rects:
                if x >= sr[0] and y >= sr[1] and x + w <= sr[0] + sr[2] and y + h <= sr[1] + sr[3]:
                    break
            else:
                x0, y0 = max(x, cx), max(y, cy)
                x1, y1 = min(x + w, cx + cw), min(y + h, cy + ch)
                if x1 > x0 and y1 > y0:
                    dr.rectangle([x0 - cx, y0 - cy, x1 - cx - 1, y1 - cy - 1], fill=hex_rgb(col))
        elif o[0] == "t":
            x, y, s, col, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
            bbox = (x, y, x + max(1, len(s) * size), y + size)
            for sb in skip_bboxes:
                if bbox[0] >= sb[0] and bbox[1] >= sb[1] and bbox[2] <= sb[2] and bbox[3] <= sb[3]:
                    break
            else:
                if not (cx <= x < cx + cw and cy <= y < cy + ch):
                    continue
                f = font(size, bool(flags & 1), bool(flags & 2))
                # 估算宽度（与 G.tw 同口径）
                tw = 0.0
                for ch2 in s:
                    oc = ord(ch2)
                    if oc >= 0x2E80 or ch2 in "℃×→←↑↓▶✕✓°—–":
                        tw += size
                    elif ch2 == "·":
                        tw += size * 0.5
                    elif ch2 == " ":
                        tw += size * 0.32
                    else:
                        tw += size * (0.60 if (flags & 2) else 0.56)
                x0 = x - (tw / 2 if align == 1 else (tw if align == 2 else 0))
                dr.text((x0 - cx, y - cy - size * 0.12), s, font=f, fill=hex_rgb(col))
    return img


def draw_plate(dr, x, y, w, h, fill, out, hi):
    dr.rectangle([x, y, x + w - 1, y + h - 1], fill=out)
    dr.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=fill)
    dr.rectangle([x + 1, y + 1, x + w - 2, y + 1], fill=hi)


def draw_icon(dr, patterns, name, x, y, color, sc=1):
    pat = patterns[name]
    for r, row in enumerate(pat):
        for c, ch in enumerate(row):
            if ch == "#":
                dr.rectangle([x + c * sc, y + r * sc, x + (c + 1) * sc - 1, y + (r + 1) * sc - 1],
                             fill=color)


def main():
    masks = parse_masks()
    icons = parse_icons()
    layout = parse_layout()
    # 各机饰面观感色（与 EndgameGuiArt.fin* 同源：从 panel canvas 在按钮背景处采样）
    fin_bg = {}
    for mid in MIDS:
        d = json.load(open(os.path.join(WORK, mid, "panel.json"), encoding="utf8"))
        # 采样按钮行左侧空白处 (5, 113) 的最后一块覆盖矩形
        bg = "#18202a"
        for o in d["canvas"]["ops"]:
            if o[0] == "r":
                x, y, w, h = o[1] - 38, o[2] - 8, o[3], o[4]
                if x <= 5 < x + w and y <= 113 < y + h and w >= 100:
                    bg = o[5]
        fin_bg[mid] = bg

    # 每台机器改后状态（示例）：selectedGroup / disabled 等
    state = {
        "aggregation_field": {"running": True, "sel": -1, "output": False},
        "molecular_reassembler": {"running": True, "sel": 0, "output": False},
        "void_distillation_tower": {"running": True, "sel": 0, "output": False},
        "bedrock_foundry": {"running": True, "sel": 0, "output": False},
        "spatial_compressor": {"running": True, "sel": 2, "output": False},
        "bedrock_forge": {"running": False, "sel": 1, "output": True},
    }
    headers = {
        "aggregation_field": "超固态物质聚合场 · 运行中 / 自动",
        "molecular_reassembler": "分子重组仪 · 星核重组选中",
        "void_distillation_tower": "虚空蒸馏塔 · 高温段选中",
        "bedrock_foundry": "基岩合金熔铸炉 · 基岩合金锭选中",
        "spatial_compressor": "空间压缩工厂 · 金块 + 压缩选中",
        "bedrock_forge": "基岩合金锻造台 · 胸甲选中 / 有成品可取出",
    }

    # 图例：全部图标
    legend_rows = []
    all_names = sorted(icons.keys())
    cols = 5
    cell = 150
    lrows = (len(all_names) + cols - 1) // cols
    leg = Image.new("RGB", (cols * cell, lrows * 46), (24, 32, 42))
    ld = ImageDraw.Draw(leg)
    lf = ImageFont.truetype(FONT_MONO, 13)
    for i, name in enumerate(all_names):
        cx, cy = (i % cols) * cell + 14, (i // cols) * 46 + 10
        draw_icon(ld, icons, name, cx, cy, (238, 231, 201), 3)
        ld.text((cx + 44, cy + 12), name, font=lf, fill=(214, 222, 230))
    leg.save(os.path.join(HERE, "icons_legend.png"))

    # 对比图：每台机上下两条（改前 / 改后）
    strip_w = 208
    row_h = 26
    pad = 22
    title_h = 28
    img_w = strip_w * SC + 2 * pad
    per_machine = title_h + row_h * 2 * SC + 18
    extra_forge = 64 * SC + 16 if True else 0
    total_h = per_machine * len(MIDS) + 300
    sheet = Image.new("RGB", (img_w, total_h), (15, 18, 21))
    sd = ImageDraw.Draw(sheet)
    f_title = ImageFont.truetype(FONT_ZH_B, 16)
    f_sub = ImageFont.truetype(FONT_ZH, 12)
    f_mono = ImageFont.truetype(FONT_MONO, 12)

    y_cursor = 12
    for mid in MIDS:
        panel = json.load(open(os.path.join(WORK, mid, "panel.json"), encoding="utf8"))
        ops = panel["canvas"]["ops"]
        btns = layout[mid]
        ys = [b["y"] for b in btns] + [b["y"] + b["h"] for b in btns]
        if mid == "bedrock_forge":
            crop_y = 110          # 锻造台按钮行
        else:
            crop_y = max(0, min(ys) - 3)
        crop = (38, 8 + crop_y, 208, row_h)

        sd.text((pad, y_cursor), headers[mid], font=f_title, fill=(238, 231, 201))
        sd.text((pad + 420, y_cursor + 5), "BEFORE 汉字标签", font=f_sub, fill=(154, 163, 171))
        y_cursor += title_h
        before = render_ops(ops, crop, fin_bg[mid])
        sheet.paste(before.resize((208 * SC, row_h * SC), Image.NEAREST), (pad, y_cursor))
        y_cursor += row_h * SC + 6

        # 改后：先渲染去掉 mask 的底图，再按 EndgameMachineLayout 画图标按钮
        rect_masks = masks[mid]
        # 文本 mask 仅按已知区域近似：按钮行/标签/配方格整块用底色覆盖
        after = render_ops(ops, crop, fin_bg[mid], skip_rects=rect_masks)
        # 用底色补齐按钮行区域（旧汉字已剔除）
        ad = ImageDraw.Draw(after)
        for m in rect_masks:
            mx, my, mw, mh = m
            x0, y0 = max(mx, crop[0]), max(my, crop[1] + 8)
            x1, y1 = min(mx + mw, crop[0] + crop[2]), min(my + mh, crop[1] + crop[3] + 8)
            if x1 > x0 and y1 > y0:
                ad.rectangle([x0 - crop[0], y0 - crop[1] - 8, x1 - crop[0] - 1, y1 - crop[1] - 9],
                             fill=hex_rgb(fin_bg[mid]))
        # 画按钮（re-apply 背景保证 mask 覆盖后用底色）
        st = state[mid]
        sel = st["sel"]
        for b in btns:
            x, y, w, h = b["x"], b["y"] - crop_y, b["w"], b["h"]
            act = b["action"]
            enabled = True
            active = False
            if act == "EXTRACT":
                enabled = st["output"]
                active = st["output"]
            elif act in ("PREV", "NEXT"):
                enabled = mid != "aggregation_field"
            elif act == "RUN":
                active = st["running"]
            elif act == "PAUSE":
                active = not st["running"]
            elif act == "AUTO":
                active = sel < 0
            elif act == "SELECT":
                active = sel == b["arg"]
            elif act == "SELECT_MODE":
                active = sel >= 0 and sel // 2 == b["arg"]
            elif act == "SELECT_DIR":
                active = sel >= 0 and sel % 2 == b["arg"]
            if not enabled:
                fill, edge, hi, ink = (0x54, 0x5F, 0x6C) if mid == "bedrock_forge" else (0x7E, 0x83, 0x75), (0x33, 0x3B, 0x46), (0x54, 0x5F, 0x6C), (0x98, 0xA5, 0xB3)
            elif active:
                fill, edge, hi, ink = (0xD6, 0xA7, 0x5C), (0x73, 0x3D, 0x1E), (0xEC, 0xC8, 0x83), (0x0D, 0x10, 0x13)
            else:
                fill, edge, hi, ink = (0x9A, 0xA0, 0x90) if mid != "bedrock_forge" else (0x79, 0x86, 0x95), (0x33, 0x3B, 0x46), (0xB2, 0xB6, 0xA8), (0x0D, 0x10, 0x13)
            draw_plate(ad, x, y, w, h, fill, edge, hi)
            draw_icon(ad, icons, b["icon"], x + (w - 11) // 2, y + (h - 11) // 2, ink)
        # 锻造台 3×3 配方格（crop 是按钮行，不在范围）；单独在下方画格子图
        sheet.paste(after.resize((208 * SC, row_h * SC), Image.NEAREST), (pad, y_cursor))
        y_cursor += row_h * SC + 10

        if mid == "bedrock_forge":
            # 配方格改后：21..90 行的 3×3 图标格（64×64 裁切）
            gx0, gy0, gw, gh = 4, 21, 60, 68
            gimg = Image.new("RGB", (128, 150), (0x54, 0x5F, 0x6C))
            gd = ImageDraw.Draw(gimg)
            # 底色：石墨面板
            gd.rectangle([0, 0, 127, 149], fill=(0x33, 0x3B, 0x46))
            sd.text((pad, y_cursor), "基岩合金锻造台 · 3×3 配方格（点格子 = 选装备；改后直接用游戏内实际物品图）",
                    font=f_sub, fill=(154, 163, 171))
            y_cursor += 20
            for i in range(9):
                cx = 7 + (i % 3) * 18 - gx0
                cy = 30 + (i // 3) * 18 - gy0
                on = i == sel
                draw_plate(gd, cx, cy, 18, 18,
                           (0xD6, 0xA7, 0x5C) if on else (0x79, 0x86, 0x95),
                           (0x73, 0x3D, 0x1E) if on else (0x33, 0x3B, 0x46),
                           (0xEC, 0xC8, 0x83) if on else (0xB2, 0xB6, 0xA8))
                # 3×3 配方格直接用游戏内实际装备物品贴图（16×16）
                item_file = os.path.join(
                    ROOT, "src", "main", "resources", "assets", "unit_operations",
                    "textures", "item",
                    ["bedrock_alloy_helmet.png", "bedrock_alloy_chestplate.png",
                     "bedrock_alloy_leggings.png", "bedrock_alloy_boots.png",
                     "bedrock_alloy_sword.png", "bedrock_alloy_pickaxe.png",
                     "bedrock_alloy_axe.png", "bedrock_alloy_shovel.png",
                     "bedrock_alloy_hoe.png"][i])
                itex = Image.open(item_file).convert("RGBA")
                gimg.paste(itex, (cx + 1, cy + 1), itex)
                if on:
                    gd.rectangle([cx - 1, cy - 1, cx + 18, cy + 18], outline=(0xEE, 0xA0, 0x55))
            # 选中摘要
            gf = ImageFont.truetype(FONT_ZH, 9)
            gd.text((7 - gx0, 85 - gy0), "基岩合金胸甲", font=gf, fill=(0xEE, 0xE7, 0xC9))
            sheet.paste(gimg.resize((gw * SC, gh * SC), Image.NEAREST), (pad, y_cursor))
            y_cursor += gh * SC + 8

    sheet = sheet.crop((0, 0, img_w, min(total_h, y_cursor + 10)))
    sheet.save(os.path.join(HERE, "buttons_before_after.png"))
    print("written:", os.path.join(HERE, "buttons_before_after.png"))
    print("written:", os.path.join(HERE, "icons_legend.png"))


if __name__ == "__main__":
    main()
