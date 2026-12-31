# -*- coding: utf-8 -*-
"""contact_sheet.png：当前 6 件 vs 主推 A vs 备选 B（16× 放大）+ 真尺寸条 + 同类提醒。"""
import os
import re
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

BG = (244, 242, 237, 255)
CARD = (255, 255, 255, 255)
INK = (30, 31, 35, 255)
SOFT = (102, 105, 112, 255)
LINE = (217, 213, 203, 255)
ACCENT = (176, 96, 24, 255)
HOLD = (74, 96, 128, 255)
RED = (163, 64, 47, 255)
GREEN = (52, 118, 72, 255)
CHECK_A = (208, 208, 201, 255)
CHECK_B = (186, 186, 179, 255)


def _font(size, bold=False, mono=False):
    if mono:
        paths = [r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\msyh.ttc"]
    elif bold:
        paths = [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]
    else:
        paths = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\simsun.ttc"]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _text(d, x, y, s, font, fill=INK):
    d.text((x, y), s, font=font, fill=fill)


def _text_c(d, cx, y, s, font, fill=INK):
    w = d.textlength(s, font=font)
    d.text((cx - w / 2, y), s, font=font, fill=fill)


def _checker(size, cell, a, b):
    im = Image.new("RGBA", (size, size), a)
    d = ImageDraw.Draw(im)
    for yy in range(0, size, cell):
        for xx in range(0, size, cell):
            if ((xx // cell) + (yy // cell)) % 2:
                d.rectangle([xx, yy, xx + cell - 1, yy + cell - 1], fill=b)
    return im


def _wrap(d, s, font, max_w):
    toks = re.findall(r"[A-Za-z0-9_./%#:+×–—\-]+|\s+|.", s)
    lines, cur = [], ""
    for t in toks:
        if not cur or t in "，。；：、！？）》」』”’" or d.textlength(cur + t, font=font) <= max_w:
            cur += t
        else:
            lines.append(cur.rstrip())
            cur = t.lstrip() if t.isspace() else t
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def _tile(sheet, icon, x, y, size=256, cell=16):
    tile = _checker(size, cell, CHECK_A, CHECK_B)
    tile.alpha_composite(icon.resize((size, size), Image.NEAREST), (0, 0))
    sheet.alpha_composite(tile, (x, y))


def _paste_scale(sheet, icon, x, y, scale):
    s = 16 * scale
    sheet.alpha_composite(icon.resize((s, s), Image.NEAREST), (x, y))


def _slot(sheet, d, x, y, icon, count="64"):
    d.rectangle([x, y, x + 35, y + 35], fill=(139, 139, 139, 255), outline=(55, 55, 55, 255), width=2)
    d.line([x + 2, y + 35, x + 34, y + 35], fill=(255, 255, 255, 255), width=1)
    _paste_scale(sheet, icon, x + 2, y + 2, 2)
    d.text((x + 21, y + 19), count, font=_font(12, bold=True), fill=(255, 255, 255, 255),
           stroke_width=2, stroke_fill=(50, 50, 50, 255))


def build_contact_sheet(current, candidates, optional, powder, out_path):
    W = 1156
    M = 24
    LABEL_W = 160
    TILE = 256
    GAP = 12
    STRIP_W = 132
    x_label = M
    x_cur = x_label + LABEL_W + GAP
    x_a = x_cur + TILE + GAP
    x_b = x_a + TILE + GAP
    x_strip = x_b + TILE + GAP
    HEADER_H = 118
    COLH_H = 38
    y0 = HEADER_H + COLH_H
    ROW_H = 318
    # 顺序按 art_define.ITEMS（candidates 插入顺序即 ITEMS 顺序）
    ids = list(candidates.keys())
    footer_y = y0 + len(ids) * ROW_H + 4
    H = footer_y + 344

    sheet = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(sheet)

    f_title = _font(30, bold=True)
    f_sub = _font(15)
    f_small = _font(12)
    f_tiny = _font(11)
    f_tiny2 = _font(10)
    f_colh = _font(14, bold=True)
    f_zh = _font(20, bold=True)
    f_mono = _font(12, mono=True)
    f_hue = _font(12)
    f_bold13 = _font(13, bold=True)
    f_bold15 = _font(15, bold=True)

    # 头部
    _text(d, M, 18, "精制矿物品贴图 · 当前 vs 重画候选（16× 放大）", f_title, INK)
    _text(d, M, 60, "机械动力：工法 · 6 件「像粉末」的精制矿 → 精矿块 / 晶粒团候选 · 2026-12-30 · 每个大图块 = 16×16 原贴图 ×16",
          f_sub, SOFT)
    pill = "预览 / 待确认 · 未实装"
    pw = d.textlength(pill, font=f_bold15) + 26
    d.rounded_rectangle([W - M - pw, 24, W - M, 58], radius=17, fill=(255, 243, 220, 255), outline=(210, 160, 90, 255), width=1)
    _text_c(d, W - M - pw / 2, 32, pill, f_bold15, ACCENT)
    _text(d, M, 88, "主推 A = 主块 + 伴粒（2 块）；备选 B = 整块 / 层理（1 块）｜全部 16×16 RGBA · alpha 仅 0/255 · 近白 0 · 孤立像素 0（候选）",
          f_small, SOFT)

    # 列头
    cy = HEADER_H + 4
    _text(d, x_label, cy, "矿种 / 色相 / 特征", f_colh, SOFT)
    _text(d, x_cur, cy, "当前 · 旧碎粒模板（src 现状）", f_colh, RED)
    _text(d, x_a, cy, "主推 A · 精矿块 + 伴粒", f_colh, ACCENT)
    _text(d, x_b, cy, "备选 B · 整块 / 层理晶面", f_colh, HOLD)
    _text(d, x_strip, cy, "真尺寸 + 槽位", f_colh, SOFT)
    d.line([M, y0 - 6, W - M, y0 - 6], fill=LINE, width=2)

    for i, iid in enumerate(ids):
        ry = y0 + i * ROW_H
        item = candidates[iid]["item"]
        mc = current[iid]["metrics"]
        ma = candidates[iid]["A"]["metrics"]
        mb = candidates[iid]["B"]["metrics"]
        d.rounded_rectangle([M - 8, ry - 6, W - M + 8, ry + ROW_H - 24], radius=10, fill=CARD, outline=LINE, width=1)

        # 左标签
        _text(d, x_label, ry + 4, item["zh"], f_zh, INK)
        _text(d, x_label, ry + 34, iid, f_mono, SOFT)
        tw = d.textlength(item["hue"], font=f_hue) + 18
        d.rounded_rectangle([x_label, ry + 58, x_label + tw, ry + 80], radius=11, fill=item["hue_bg"], outline=item["hue_fg"], width=1)
        _text(d, x_label + 9, ry + 60, item["hue"], f_hue, item["hue_fg"])
        _text(d, x_label, ry + 92, "A 主推：主块 + 伴粒", f_tiny, ACCENT)
        _text(d, x_label, ry + 110, "B 备选：整块 / 层理", f_tiny, HOLD)
        _text(d, x_label, ry + 132, "旧模板：4 锚点小碎块", f_tiny2, RED)
        tag_lines = _wrap(d, item["tag"], f_tiny2, LABEL_W - 2)
        for k, ln in enumerate(tag_lines[:3]):
            _text(d, x_label, ry + 154 + k * 15, ln, f_tiny2, SOFT)

        # 当前
        _tile(sheet, current[iid]["im"], x_cur, ry)
        d.rectangle([x_cur - 1, ry - 1, x_cur + TILE, ry + TILE], outline=(181, 176, 163, 255), width=1)
        _text(d, x_cur, ry + 264, "不透明 %d/256 · %d 色 · %d 个分散碎粒" % (mc["opaque_pixels"], mc["unique_colors"], mc["component_count"]), f_tiny, RED)
        _text(d, x_cur, ry + 282, "无暗轮廓 · 固定 4 锚点 · 近白 %d · iso %.2f" % (mc["near_white"], mc["iso_rate"]), f_tiny2, SOFT)

        # 主推 A / 备选 B
        for tx, style, col, m in ((x_a, "A", ACCENT, ma), (x_b, "B", HOLD, mb)):
            icon = candidates[iid][style]["im"]
            _tile(sheet, icon, tx, ry)
            d.rectangle([tx - 1, ry - 1, tx + TILE, ry + TILE], outline=(181, 176, 163, 255), width=1)
            _text(d, tx, ry + 264, "不透明 %d/256 · %d 色 · 近白 0 · iso 0" % (m["opaque_pixels"], m["unique_colors"]), f_tiny, SOFT)
            sub = ("主推 A · 主块 + 叠压伴粒" if style == "A" else "备选 B · 整块晶面 / 层理") + "（%d×%d px）" % (m["bbox_wh"][0], m["bbox_wh"][1])
            _text(d, tx, ry + 282, sub, f_tiny2, col)

        # 真尺寸条
        sx = x_strip
        d.rounded_rectangle([sx, ry, sx + STRIP_W - 1, ry + 120], radius=6, fill=(36, 39, 45, 255))
        _paste_scale(sheet, current[iid]["im"], sx + 4, ry + 6, 4)
        _paste_scale(sheet, candidates[iid]["A"]["im"], sx + 74, ry + 8, 3)
        _paste_scale(sheet, candidates[iid]["A"]["im"], sx + 6, ry + 82, 2)
        _paste_scale(sheet, candidates[iid]["A"]["im"], sx + 48, ry + 90, 1)
        d.rounded_rectangle([sx, ry + 126, sx + STRIP_W - 1, ry + 192], radius=6, fill=(216, 216, 210, 255))
        _slot(sheet, d, sx + 8, ry + 141, candidates[iid]["A"]["im"], "64")
        _paste_scale(sheet, candidates[iid]["A"]["im"], sx + 58, ry + 142, 2)
        _text(d, sx + 58, ry + 173, "A 2×", f_tiny2, SOFT)

    # 分割
    d.line([M, footer_y, W - M, footer_y], fill=LINE, width=2)
    _text(d, M, footer_y + 10, "同类提醒：4 件粉状保持不动 / 另 2 件同一旧碎粒模板待拍板", f_bold15, INK)

    # 左：4 件粉状
    _text(d, M, footer_y + 40, "4 件粉状（设计如此；2026-12-30 已按原版红石粉 88px 轮廓重着色）· 本次不改", f_small, SOFT)
    for j, iid in enumerate(powder.keys()):
        px = M + j * 122
        py = footer_y + 66
        icon = powder[iid]["im"]
        tile = _checker(96, 12, CHECK_A, CHECK_B)
        tile.alpha_composite(icon.resize((96, 96), Image.NEAREST), (0, 0))
        sheet.alpha_composite(tile, (px, py))
        d.rectangle([px - 1, py - 1, px + 96, py + 96], outline=(181, 176, 163, 255), width=1)
        _text(d, px, py + 101, powder[iid]["zh"], f_tiny, INK)
        _text(d, px, py + 115, iid, f_tiny2, SOFT)

    # 右：2 件待拍板
    rx = 560
    _text(d, rx, footer_y + 40, "另 2 件同一旧碎粒模板 → 是否一起改，待拍板", f_bold13, ACCENT)
    _text(d, rx, footer_y + 58, "refined_cassiterite 精制锡石 · refined_galena 精制方铅矿（未纳入默认候选）", f_tiny2, SOFT)
    for j, iid in enumerate(optional.keys()):
        px = rx + j * 282
        py = footer_y + 82
        cur_icon = optional[iid]["current"]["im"]
        smp_icon = optional[iid]["sample_A"]["im"]
        for k, (icon, cap) in enumerate(((cur_icon, "当前（旧碎粒）"), (smp_icon, "待拍板示意 A"))):
            ex = px + k * 94
            tile = _checker(64, 8, CHECK_A, CHECK_B)
            tile.alpha_composite(icon.resize((64, 64), Image.NEAREST), (0, 0))
            sheet.alpha_composite(tile, (ex, py))
            d.rectangle([ex - 1, py - 1, ex + 64, py + 64], outline=(181, 176, 163, 255), width=1)
            _text(d, ex, py + 67, cap, f_tiny2, SOFT)
        _text(d, px + 68, py + 20, "→", _font(16, bold=True), ACCENT)

    # 说明
    d.line([M, footer_y + 206, W - M, footer_y + 206], fill=LINE, width=1)
    notes = [
        "状态：预览 / 待确认，未实装。候选 12 张 = 6 件 ×（主推 A 精矿块+伴粒 / 备选 B 整块·层理）；待拍板示意 2 张（仅 A 风格，未纳入 candidates/）。全部为预览脚本手绘 16×16 RGBA。",
        "自检：主 6 件 12 张候选 + 2 张示意均 16×16、alpha 仅 0/255、四角透明、近白 0、孤立像素 0、色数 5–8、最亮通道 ≤236；与现有 51 张物品图标像素 md5 无重复；不照抄 refined_pyrite 红石粉轮廓。",
        "现状 → 主推 A：不透明 29–33 → 109–134 像素；色数 4 → 5–8；4 个分散小碎块 → 1 个相连矿块轮廓（主块 + 叠压伴粒）；轮廓从 1/8–1/4 画布宽变成 10–13 px 宽的大块。",
    ]
    ny = footer_y + 216
    for note in notes:
        for ln in _wrap(d, note, _font(12), W - 2 * M):
            _text(d, M, ny, ln, _font(12), INK)
            ny += 19
        ny += 2
    assert ny <= H - 6, "footnote overflow: %d > %d" % (ny, H)

    sheet.convert("RGB").save(out_path, format="PNG", optimize=True)
    return {"size": [W, H], "row_height": ROW_H, "footer_y": footer_y, "note_end_y": ny, "tiles": "16x16 → 256px (16×)"}


if __name__ == "__main__":
    # 快速自测：需从 build_preview 运行主流程
    raise SystemExit("请运行 build_preview.py")
