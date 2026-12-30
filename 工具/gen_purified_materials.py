#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
原版 / Create 既有矿提纯链 · 美术生成器（2026-11-22）
================================================

为 `工具/purification_design.json` 的 6 件提纯产物生成：

  textures/item/<id>.png        16x16、透明背景（游戏用）
  models/item/<id>.json         {"parent":"item/generated", layer0}
  预览/矿石-资产/item/<id>.png  与游戏贴图逐字节相同的预览
  预览/矿石-资产/ore-purified-6x.png
                                6 件 6× 证据图（带标签）
  预览/矿石-资产/ore-purified-report.md
                                指标报告（色阶 / 近白 / 孤立像素率 / 暗占比）

口径与 `gen_advanced_materials.py` 一致：复用 `gen_fab_items.py` 的
`make_vanilla_ingot` / `make_vanilla_powder` 与 `gen_litho_process_assets.py`
的像素工具 / 色板纪律（同族色阶分面、不抖动、不撒孤立点、无 random）。

  海绵铁  sponge_iron                 多孔灰海绵铁块（同族灰阶 + 成对暗孔）
  铁渣    iron_slag                   深灰渣块（不规则矮堆 + 几处渣孔）
  氧化锌  zinc_oxide                  灰白粉堆（原版粉末堆口径）
  高纯锭  high_purity_iron_ingot      原版锭外形（T2 make_vanilla_ingot），冷灰
          high_purity_copper_ingot    原版锭外形，暖橙
          high_purity_zinc_ingot      原版锭外形，蓝灰

🔴 写口：只写本脚本清单里的 6 个 id。不写 12 矿 / 29 件矿石产物 /
   30-A 深加工物贴图，不写模型以外的资源、不写 Java / lang / 配方。
🔴 幂等：没有 random；重复运行 PNG 逐字节相同。维护
   `工具/.gen_purified_materials.manifest.json`，只清理本脚本上次产出、
   这次不再产出的文件（白名单硬保险，绝不动别人的贴图）。
🔴 用法（工程根目录）：
      python 工具/gen_purified_materials.py
"""

import hashlib
import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ITEM_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "textures", "item")
ITEM_MODEL = os.path.join(ROOT, "src", "main", "resources", "assets",
                          "unit_operations", "models", "item")
PREVIEW_ROOT = os.path.join(ROOT, "预览", "矿石-资产")
PREVIEW_ITEM = os.path.join(PREVIEW_ROOT, "item")
MANIFEST = os.path.join(HERE, ".gen_purified_materials.manifest.json")

sys.path.insert(0, HERE)
import gen_fab_items as F            # noqa: E402  （原版锭 / 粉 / 色板工具）
import gen_litho_process_assets as L  # noqa: E402  （_blank / _put / metrics）

_blank = L._blank
_put = L._put
metrics = L.metrics

# 本脚本的唯一注册面（白名单硬保险）
ITEM_IDS = (
    "sponge_iron", "high_purity_iron_ingot", "iron_slag",
    "high_purity_copper_ingot", "zinc_oxide", "high_purity_zinc_ingot",
)

# 孤立像素率上限：粉堆 0.18（与矿石产物同口径），其余 0.0664。
ISO_CAP_POWDER = 0.18
ISO_CAP_SOLID = 0.0664
POWDER_LIKE = frozenset(("zinc_oxide",))

# 三件高纯锭的 6 阶色板（暗 → 亮）。最高档亮度 < 0.81，近白 0。
INGOT_PALETTES = {
    # 高纯铁：冷灰（比普通铁锭更干净、更冷）
    "high_purity_iron_ingot": (
        (52, 55, 60), (74, 77, 83), (96, 99, 105),
        (120, 123, 129), (146, 149, 155), (172, 175, 181)),
    # 高纯铜：暖橙（电解铜的精炼色；2026-12-30 最高档 240 → 238 收敛）
    "high_purity_copper_ingot": (
        (96, 56, 30), (130, 78, 40), (162, 100, 52),
        (196, 126, 70), (222, 156, 94), (238, 184, 120)),
    # 高纯锌：蓝灰（锌的冷金属色）
    "high_purity_zinc_ingot": (
        (68, 74, 86), (92, 98, 112), (116, 122, 138),
        (142, 148, 164), (168, 174, 190), (192, 198, 214)),
}


def _box(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _put(im, x, y, c)


def make_pure_ingot(item_id):
    """原版 iron_ingot 斜放长方体透视（2026-12-30 最新立体化），色板按金属区分。

    🔴 必须走 `gen_fab_items.make_vanilla_box_ingot`（style 6，沿用原 6 阶色板），
    不要再回到旧斜置长条 / 平梯形。
    """
    return F.make_vanilla_box_ingot(INGOT_PALETTES[item_id], "6")


# ══════════════════════════════════════════════════════════════════════
#  海绵铁：多孔灰海绵块
# ══════════════════════════════════════════════════════════════════════

def make_sponge_iron():
    """海绵铁：灰铁海绵块 —— 同族灰阶 + 成对暗孔 + 右下小碎块。

    与海绵钛共用「多孔金属块」语言，但轮廓更方、孔更密、色调偏冷灰。
    """
    base = (118, 116, 112)
    hi = (154, 152, 146)
    mid = (136, 134, 128)
    d = (86, 84, 80)
    pore = (56, 54, 52)
    im = _blank()
    rows = ((2, 7, 9), (3, 6, 10), (4, 5, 11), (5, 4, 12),
            (6, 4, 12), (7, 3, 12), (8, 4, 12), (9, 4, 11),
            (10, 5, 11), (11, 6, 10), (12, 7, 9))
    for y, x0, x1 in rows:
        _box(im, x0, y, x1, y, base)
    # 顶面受光
    for x in range(7, 10):
        _put(im, x, 2, hi)
    for x in range(6, 9):
        _put(im, x, 3, hi)
    # 右侧暗面（逐行贴右边缘，不越出块形）
    for y, _x0, x1 in rows:
        if y >= 3:
            _put(im, x1, y, d)
    for x in range(5, 11):
        _put(im, x, 10, d)
    for x in range(6, 10):
        _put(im, x, 11, d)
    # 中调小面（块体厚度）
    for x in range(5, 8):
        _put(im, x, 8, mid)
    # 成对暗孔（孔隙读作海绵，不成散点）
    for (x, y) in [(5, 5), (6, 5), (8, 6), (9, 6),
                   (5, 8), (6, 8), (8, 9), (9, 9)]:
        _put(im, x, y, pore)
    # 右下独立小碎块（2×2 + 1px 同族暗底）
    _box(im, 12, 12, 13, 13, mid)
    _put(im, 12, 13, d)
    _put(im, 13, 13, d)
    return im


# ══════════════════════════════════════════════════════════════════════
#  铁渣：深灰渣块
# ══════════════════════════════════════════════════════════════════════

def make_iron_slag():
    """铁渣：2026-12-30 改用原版红石粉 88px 轮廓模板（原 5 色补 1 中档到 6 阶）。"""
    return F.make_redstone_powder(
        [(36, 34, 32), (52, 50, 47), (64, 62, 58),
         (76, 74, 70), (90, 88, 83), (104, 102, 97)], 0)


def _make_iron_slag_legacy_block():
    """旧铁渣渣块画法（保留供沿革参考，不再被 items() 调用）。"""
    base = (76, 74, 70)
    hi = (104, 102, 97)
    mid = (90, 88, 83)
    d = (52, 50, 47)
    deep = (36, 34, 32)
    im = _blank()
    rows = ((6, 5, 10), (7, 4, 12), (8, 3, 13),
            (9, 3, 13), (10, 4, 12), (11, 5, 11), (12, 6, 10))
    for y, x0, x1 in rows:
        _box(im, x0, y, x1, y, base)
    # 顶面受光（两段短横，不铺满）
    for x in range(6, 10):
        _put(im, x, 6, hi)
    for x in range(5, 8):
        _put(im, x, 7, hi)
    # 右侧暗面（逐行贴右边缘，不越出块形）
    for y, _x0, x1 in rows:
        _put(im, x1, y, d)
    for x in range(4, 12):
        _put(im, x, 11, d)
    for x in range(6, 11):
        _put(im, x, 12, deep)
    # 中调面 + 渣孔（成对，读作渣块孔隙）
    for x in range(5, 8):
        _put(im, x, 9, mid)
    for (x, y) in [(6, 8), (7, 8), (9, 9), (10, 9), (5, 10), (6, 10)]:
        _put(im, x, y, deep)
    # 左下碎边（2×1，落在块形内，避免孤立像素）
    _put(im, 3, 9, mid)
    _put(im, 4, 9, mid)
    # 右上小碎渣（2×2）
    _box(im, 12, 5, 13, 6, mid)
    _put(im, 13, 6, d)
    return im


# ══════════════════════════════════════════════════════════════════════
#  清单
# ══════════════════════════════════════════════════════════════════════

def items():
    """返回 [(id, image, family, palette_desc)]，顺序 = PRODUCT_IDS。"""
    out = [
        ("sponge_iron", make_sponge_iron(), "海绵", "灰铁多孔块"),
        ("high_purity_iron_ingot", make_pure_ingot("high_purity_iron_ingot"),
         "锭", "冷灰"),
        ("iron_slag", make_iron_slag(), "渣块", "深灰"),
        ("high_purity_copper_ingot", make_pure_ingot("high_purity_copper_ingot"),
         "锭", "暖橙"),
        # 氧化锌：2026-12-30 改为原版红石粉 88px 轮廓模板（原 6 阶灰白，variant=2）
        ("zinc_oxide",
         F.make_redstone_powder(
             [(140, 140, 136), (156, 156, 152), (170, 170, 166),
              (184, 184, 180), (198, 198, 194), (210, 210, 206)], 2),
         "粉", "灰白"),
        ("high_purity_zinc_ingot", make_pure_ingot("high_purity_zinc_ingot"),
         "锭", "蓝灰"),
    ]
    ids = [iid for iid, _im, _fam, _pal in out]
    if ids != list(ITEM_IDS):
        raise SystemExit("清单顺序与 ITEM_IDS 不一致：%r" % (ids,))
    return out


# ══════════════════════════════════════════════════════════════════════
#  校验 / 落盘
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


def validate(entries):
    problems = []
    seen = {}
    for iid, im, _fam, _pal in entries:
        if im.size != (16, 16):
            problems.append("%s 尺寸 %s 不是 16×16" % (iid, im.size))
        st = metrics(im)
        cap = ISO_CAP_POWDER if iid in POWDER_LIKE else ISO_CAP_SOLID
        if st["iso"] > cap:
            problems.append("%s 孤立像素率 %.4f > %.4f"
                            % (iid, st["iso"], cap))
        if st["unique"] < 4:
            problems.append("%s 只用 %d 色（要求 ≥4）" % (iid, st["unique"]))
        nw = near_white_count(im)
        if nw:
            problems.append("%s 近白像素 %d" % (iid, nw))
        digest = hashlib.md5(im.tobytes()).hexdigest()
        if digest in seen:
            problems.append("%s 与 %s 像素完全相同" % (iid, seen[digest]))
        seen[digest] = iid
    return problems


def _write_bytes_if_changed(path, data):
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)
    return True


def write_model(item_id):
    p = os.path.join(ITEM_MODEL, item_id + ".json")
    text = json.dumps({
        "parent": "item/generated",
        "textures": {"layer0": "unit_operations:item/" + item_id},
    }, indent=2) + "\n"
    _write_bytes_if_changed(p, text.encode("utf-8"))
    return p


def save(img, item_id):
    """先落游戏贴图，再把同一份字节复制到预览目录（同源）。"""
    p = os.path.join(ITEM_TEX, item_id + ".png")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    data = buf.getvalue()
    _write_bytes_if_changed(p, data)
    os.makedirs(PREVIEW_ITEM, exist_ok=True)
    prev = os.path.join(PREVIEW_ITEM, item_id + ".png")
    _write_bytes_if_changed(prev, data)
    return p


# ══════════════════════════════════════════════════════════════════════
#  证据图 + 指标报告
# ══════════════════════════════════════════════════════════════════════

BG = (232, 232, 230, 255)
INK = (40, 40, 40, 255)


def _font():
    try:
        return ImageFont.load_default()
    except Exception:
        return None


def grid_sheet(entries, path, scale=6, cols=6, base=16, gap=12):
    """entries = [(label, image)]；6× 并排证据图。"""
    tile = base * scale
    rows = (len(entries) + cols - 1) // cols
    label_h = 14
    W = cols * tile + (cols - 1) * gap + 16
    H = rows * (tile + label_h) + (rows - 1) * gap + 16
    img = Image.new("RGBA", (W, H), BG)
    draw = ImageDraw.Draw(img)
    font = _font()
    for i, (label, im) in enumerate(entries):
        r, c = divmod(i, cols)
        x = 8 + c * (tile + gap)
        y = 8 + r * (tile + label_h + gap)
        big = im.resize((tile, tile), Image.NEAREST)
        img.paste(big, (x, y), big)
        if font is not None:
            draw.text((x, y + tile + 2), label, fill=INK, font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    _write_bytes_if_changed(path, buf.getvalue())
    return path


def build_report(entries, problems):
    lines = [
        "# 原版 / Create 既有矿提纯链 · 6 件产物图标",
        "",
        "由 `工具/gen_purified_materials.py` 生成；预览与游戏贴图逐字节相同。",
        "",
        "## 产物（16×16）",
        "",
        "| 图标 | 族 | 色板 | 色阶 | 近白 | 孤立像素率 | 上限 | 暗占比 |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for iid, im, fam, pal in entries:
        st = metrics(im)
        cap = ISO_CAP_POWDER if iid in POWDER_LIKE else ISO_CAP_SOLID
        lines.append("| %s | %s | %s | %d | %d | %.4f | %.4f | %.3f |"
                     % (iid, fam, pal, st["unique"], near_white_count(im),
                        st["iso"], cap, st["dark"]))
    lines += [
        "",
        "## 口径",
        "",
        "- 3 件高纯锭（铁 / 铜 / 锌）统一走 `gen_fab_items.make_vanilla_ingot`",
        "  原版锭轮廓（斜置 3D 长条：上长边顶面受光 / 中间正面 / 右下暗面 /",
        "  右上与左下端面 / 1px 同族暗边），6 阶同族色板逐金属区分色相。",
        "- 海绵铁 / 铁渣：同族灰阶分面 + 成对暗孔；粉堆走",
        "  `make_vanilla_powder` 原版粉末堆口径。",
        "- 全部透明背景、无 random；孤立像素率粉堆 ≤ 0.18、其余 ≤ 0.0664；",
        "  近白像素 0。",
        "",
        "## 结论",
        "",
    ]
    if problems:
        lines.append("🔴 校验失败：")
        lines += ["- " + p for p in problems]
    else:
        lines.append("✅ 6 件全部通过：尺寸 / 色阶 / 近白 / 孤立像素率 / 去重。")
    return "\n".join(lines) + "\n"


def save_text(path, text):
    _write_bytes_if_changed(path, text.encode("utf-8"))


def rel_of(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def load_manifest():
    try:
        with open(MANIFEST, encoding="utf-8") as fp:
            return set(json.load(fp).get("files", []))
    except (OSError, ValueError):
        return set()


def prune(old, produced):
    """只删「本脚本上次产出、这次不再产出」的文件，且必须在白名单 id 内。"""
    roots = ("src/main/resources/assets/unit_operations/textures/item/",
             "src/main/resources/assets/unit_operations/models/item/",
             "预览/矿石-资产/item/")
    removed = []
    for rel in sorted(old - produced):
        if not rel.startswith(roots):
            continue
        stem = os.path.splitext(os.path.basename(rel))[0]
        if stem not in ITEM_IDS:
            raise AssertionError("拒绝删除不属于本脚本的资产：%s" % rel)
        p = os.path.join(ROOT, *rel.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            removed.append(rel)
    return removed


def main():
    os.makedirs(ITEM_TEX, exist_ok=True)
    os.makedirs(ITEM_MODEL, exist_ok=True)
    os.makedirs(PREVIEW_ITEM, exist_ok=True)

    entries = items()
    problems = validate(entries)
    if problems:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(problems))

    produced = set()
    print("原版 / Create 既有矿提纯链物品生成（海绵 / 锭 / 渣 / 粉四族）：")
    for iid, im, fam, pal in entries:
        produced.add(rel_of(write_model(iid)))
        produced.add(rel_of(save(im, iid)))
        produced.add("预览/矿石-资产/item/%s.png" % iid)
        st = metrics(im)
        cap = ISO_CAP_POWDER if iid in POWDER_LIKE else ISO_CAP_SOLID
        print("  %-26s %-4s %-4s iso=%.4f (上限 %.4f) 用色=%2d 暗占比=%.3f"
              % (iid, fam, pal, st["iso"], cap, st["unique"], st["dark"]))

    # 证据图 + 报告
    sheet = grid_sheet(
        [(iid, im) for iid, im, _fam, _pal in entries],
        os.path.join(PREVIEW_ROOT, "ore-purified-6x.png"), scale=6, cols=6)
    produced.add(rel_of(sheet))
    report = os.path.join(PREVIEW_ROOT, "ore-purified-report.md")
    save_text(report, build_report(entries, problems))
    produced.add(rel_of(report))

    removed = prune(load_manifest(), produced)
    _write_bytes_if_changed(
        MANIFEST,
        (json.dumps({"generator": "gen_purified_materials.py",
                     "files": sorted(produced)},
                    indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    if removed:
        print("清理上次残留 %d 个：%s" % (len(removed), ", ".join(removed)))
    print("共 %d 件；清单 -> %s"
          % (len(entries), rel_of(MANIFEST)))
    print("OK -> %s" % rel_of(ITEM_TEX))


if __name__ == "__main__":
    main()
