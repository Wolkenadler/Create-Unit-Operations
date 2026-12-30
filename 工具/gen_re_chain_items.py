#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
稀土 3a-2 化学链物品美术生成器（2026-11-23）
================================================

为 14 件链物品生成：
  crushed_monazite / crushed_bastnasite       粗矿（碎块）
  roasted_bastnasite                           焙烧氟碳铈矿（深褐粉堆）
  rare_earth_hydroxide                         稀土氢氧化物 / 碱饼（灰绿粉堆）
  rare_earth_sulfate                           硫酸盐（粉堆）
  cerium_oxide / neodymium_oxide /
  lanthanum_oxide                              氧化物（三种不同色 / 不同堆形）
  rare_earth_phosphor                          荧光粉（粉堆 + 堆内亮粒）
  neodymium_metal                              钕金属（原版斜置锭外形）
  ndfeb_alloy                                  钕铁硼合金（原版斜置锭外形，深灰）
  ndfeb_powder                                 钕铁硼粉（深灰粉堆）
  ndfeb_green_compact                          钕铁硼生坯（灰色压坯）
  ndfeb_magnet                                 钕铁硼磁体（U 形磁体）

🔸 2026-12-28 稀土前端重做：`rare_earth_concentrate` 退役（旧文件会被 manifest 清理），
  新增 `roasted_bastnasite` / `rare_earth_hydroxide`（独居石碱分解碱饼）。
🔸 3c-1：`neodymium_metal` 参考原版锭外形（gen_fab_items.make_vanilla_ingot）。

口径：
  * 16x16、透明背景、纹理清晰、**iso = 0**（每个像素至少有一个同色 8 邻居）、
    **近白 = 0**（L <= 0.85 或彩度 >= 0.08）。
  * 9 件各自布局（rows / seed / 色板不同），不复制粘贴；不撒堆外散粒。
  * 复用 `gen_fab_items.py` 的 `make_vanilla_powder` 模板 + `gen_litho_process_assets.py`
    的 `_blank` / `_put` / `metrics`。
  * 写口唯一：只写本脚本清单里的 9 个 id；维护
    `工具/.gen_re_chain_items.manifest.json`，只清理本脚本上次产出。
  * 幂等：无 random；重复运行 PNG / JSON 逐字节相同。

用法（工程根目录）：
    python 工具/gen_re_chain_items.py
"""

import io
import json
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ITEM_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "textures", "item")
ITEM_MODEL = os.path.join(ROOT, "src", "main", "resources", "assets",
                          "unit_operations", "models", "item")
MANIFEST = os.path.join(HERE, ".gen_re_chain_items.manifest.json")

sys.path.insert(0, HERE)
import gen_fab_items as F            # noqa: E402  （原版粉末堆 / 像素工具）
import gen_litho_process_assets as L  # noqa: E402  （_blank / _put / metrics）

_blank = L._blank
_put = L._put
metrics = L.metrics

ITEM_IDS = (
    "crushed_monazite", "crushed_bastnasite",
    "roasted_bastnasite", "rare_earth_hydroxide", "rare_earth_sulfate",
    "cerium_oxide", "neodymium_oxide", "lanthanum_oxide", "rare_earth_phosphor",
    "neodymium_metal", "ndfeb_alloy", "ndfeb_powder",
    "ndfeb_green_compact", "ndfeb_magnet",
)


# ── 像素工具 ─────────────────────────────────────────────────────────────

def _neighbours(px, x, y):
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            nx, ny = x + dx, y + dy
            if 0 <= nx < 16 and 0 <= ny < 16:
                p = px[nx, ny]
                if p[3] >= 128:
                    yield p[:3]


def despeckle(im):
    """把所有「同色 8 邻居为 0」的像素改成邻居里最常见的颜色 ⇒ iso = 0。"""
    px = im.load()
    for _ in range(4):   # 少量迭代足够；颜色只会收敛到已有邻居色
        changed = False
        for y in range(16):
            for x in range(16):
                p = px[x, y]
                if p[3] < 128:
                    continue
                nb = list(_neighbours(px, x, y))
                if not nb:
                    continue
                if any(n == p[:3] for n in nb):
                    continue
                # 取邻居里出现最多的颜色（并列时取最暗，稳定可复现）。
                counts = {}
                for n in nb:
                    counts[n] = counts.get(n, 0) + 1
                best = sorted(counts.items(),
                              key=lambda kv: (-kv[1], 0.299 * kv[0][0] + 0.587 * kv[0][1]
                                              + 0.114 * kv[0][2]))[0][0]
                _put(im, x, y, best)
                changed = True
        if not changed:
            break
    return im


def near_white(im):
    """近白像素数（设计语言口径：L > 0.85 且彩度 < 0.08）。"""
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


def make_crushed(rows, pal, highlights):
    """自定碎块：逐行填充（轮廓不同），高光 / 暗面都在块内 ⇒ 连通、无散粒。"""
    base, hi, dark = pal
    im = _blank()
    for y, x0, x1 in rows:
        for x in range(x0, x1 + 1):
            _put(im, x, y, base)
    for (x, y, c) in highlights:
        _put(im, x, y, c)
    return despeckle(im)


def make_powder(pal, seed, rows, y0, center=8):
    """原版粉末堆模板 + 去散点；不撒堆外散粒。"""
    im = F.make_vanilla_powder(pal, seed=seed, rows=rows, y0=y0,
                               scatter=[], center=center)
    return despeckle(im)


def make_compact():
    """灰色压坯：低矮圆角矩形，顶面受光、右下暗面，无散粒。"""
    edge = (54, 58, 58)
    dark = (82, 88, 88)
    base = (108, 114, 112)
    top = (138, 144, 140)
    hi = (158, 164, 158)
    im = _blank()
    # 主体 10x6（x3..12, y6..11），四角削 1px 形成圆角。
    for y in range(6, 12):
        x0 = 3 if y in (6, 11) else 2
        x1 = 12 if y in (6, 11) else 13
        for x in range(x0, x1 + 1):
            if (x, y) in ((2, 6), (13, 6), (2, 11), (13, 11)):
                continue
            c = base
            if y <= 7:
                c = top
            elif y >= 10 or x >= 11:
                c = dark
            if (x, y) in ((2, 7), (2, 8), (2, 9), (2, 10)):
                c = edge
            _put(im, x, y, c)
    # 顶面 2px 受光条（同色相邻）
    for x in range(4, 11):
        _put(im, x, 6, hi)
        _put(im, x, 7, hi)
    return despeckle(im)


def make_magnet():
    """U 形磁体：深灰体 + 铜色极头，内部留 U 形孔；连通、无散粒。"""
    edge = (42, 44, 48)
    body = (78, 82, 88)
    body2 = (100, 104, 110)
    pole = (154, 108, 52)
    pole_hi = (186, 140, 76)
    im = _blank()
    # 左腿 / 右腿 / 底梁（U 形）。
    for y in range(3, 12):
        for x in range(3, 6):
            _put(im, x, y, body)
        for x in range(10, 13):
            _put(im, x, y, body)
    for x in range(3, 13):
        for y in range(10, 13):
            _put(im, x, y, body)
    # 内部孔 x6..9, y5..10 保持透明；给孔壁一点暗边。
    for y in range(5, 11):
        _put(im, 5, y, edge)
        _put(im, 10, y, edge)
    for x in range(5, 11):
        _put(im, x, 10, edge)
    # 顶部极头（铜色，2px 高；左右各一块）。
    for x in range(3, 6):
        _put(im, x, 3, pole)
        _put(im, x, 4, pole_hi)
    for x in range(10, 13):
        _put(im, x, 3, pole)
        _put(im, x, 4, pole_hi)
    # 右侧 / 底部暗面。
    for y in range(5, 13):
        _put(im, 12, y, edge)
    for x in range(3, 13):
        _put(im, x, 12, edge)
    # 左腿受光条（2px）
    for y in range(5, 10):
        _put(im, 4, y, body2)
    return despeckle(im)


# ── 9 件 ─────────────────────────────────────────────────────────────────

def items():
    out = []

    # 独居石：黄褐碎块，右侧带锯齿；高光在左上。
    out.append(("crushed_monazite", make_crushed(
        rows=((3, 4, 9), (4, 3, 10), (5, 3, 11), (6, 3, 12), (7, 4, 12),
              (8, 4, 11), (9, 5, 10), (10, 6, 9)),
        pal=((150, 130, 80), (190, 170, 110), (100, 84, 52)),
        highlights=[(5, 4, (190, 170, 110)), (6, 4, (190, 170, 110)),
                    (10, 5, (100, 84, 52)), (11, 6, (100, 84, 52)),
                    (7, 7, (210, 190, 130)), (8, 7, (210, 190, 130))])))

    # 氟碳铈矿：灰褐 / 近白陶土碎块，轮廓更圆、高光位置不同。
    out.append(("crushed_bastnasite", make_crushed(
        rows=((4, 6, 9), (5, 4, 11), (6, 3, 12), (7, 3, 12), (8, 3, 12),
              (9, 4, 11), (10, 5, 10)),
        pal=((160, 150, 135), (200, 190, 172), (110, 102, 90)),
        highlights=[(6, 5, (200, 190, 172)), (7, 5, (200, 190, 172)),
                    (11, 6, (110, 102, 90)), (10, 8, (110, 102, 90)),
                    (6, 8, (180, 170, 150)), (9, 8, (180, 170, 150))])))

    # 焙烧氟碳铈矿：2026-12-30 改红石粉 88px 轮廓模板（原 6 阶色板，variant=0）。
    out.append(("roasted_bastnasite", F.make_redstone_powder(
        [(70, 56, 42), (94, 78, 58), (118, 100, 76),
         (142, 122, 96), (166, 146, 118), (188, 168, 140)], 0)))

    # 稀土氢氧化物（独居石碱饼）：红石粉模板 variant=1。
    out.append(("rare_earth_hydroxide", F.make_redstone_powder(
        [(88, 96, 84), (112, 120, 106), (136, 144, 128),
         (158, 166, 148), (180, 188, 168), (198, 204, 186)], 1)))

    # 硫酸盐：红石粉模板 variant=2。
    out.append(("rare_earth_sulfate", F.make_redstone_powder(
        [(96, 90, 72), (120, 114, 92), (144, 138, 112),
         (166, 160, 132), (186, 180, 150), (202, 196, 168)], 2)))

    # 氧化铈：红石粉模板 variant=0。
    out.append(("cerium_oxide", F.make_redstone_powder(
        [(112, 102, 70), (138, 128, 92), (164, 152, 112),
         (184, 172, 128), (200, 188, 144), (212, 200, 156)], 0)))

    # 氧化钕：红石粉模板 variant=1。
    out.append(("neodymium_oxide", F.make_redstone_powder(
        [(78, 82, 104), (100, 104, 128), (122, 126, 150),
         (144, 148, 172), (166, 170, 192), (186, 190, 210)], 1)))

    # 氧化镧：红石粉模板 variant=2。
    out.append(("lanthanum_oxide", F.make_redstone_powder(
        [(108, 104, 94), (132, 128, 116), (156, 152, 138),
         (178, 174, 158), (196, 192, 176), (208, 204, 188)], 2)))

    # 荧光粉：2026-12-30 红石粉 88px 轮廓模板（6 阶含堆内亮粒映射，variant=0）。
    out.append(("rare_earth_phosphor", F.make_redstone_powder(
        [(62, 78, 54), (84, 104, 72), (108, 130, 92),
         (156, 180, 132), (178, 202, 152), (196, 214, 132)], 0)))

    # 钕金属：参考原版锭的斜置 3D 长条（银灰偏冷，6 阶同族色板）。
    nd_palette = ((52, 50, 58), (78, 76, 86), (102, 100, 110),
                  (130, 128, 138), (158, 156, 166), (182, 180, 190))
    # 2026-12-30 金属锭最新立体化：原版 iron_ingot 斜放长方体透视（沿用原 6 阶配色）
    out.append(("neodymium_metal", F.make_vanilla_box_ingot(nd_palette, "6")))

    # NdFeB 合金：深灰偏绿的锭（与纯钕锭区分）。
    alloy_palette = ((44, 48, 44), (68, 74, 66), (92, 98, 88),
                     (118, 124, 112), (144, 150, 136), (168, 174, 158))
    out.append(("ndfeb_alloy", F.make_vanilla_ingot(alloy_palette)))

    # NdFeB 粉：2026-12-30 红石粉 88px 轮廓模板（原 6 阶色板，variant=2）。
    out.append(("ndfeb_powder", F.make_redstone_powder(
        [(46, 50, 46), (66, 72, 64), (88, 94, 84),
         (110, 116, 104), (132, 138, 124), (154, 160, 144)], 2)))

    # 生坯：2026-12-30 改原版铁锭斜置 3D 长条（沿用原 5 色灰绿阶）。
    out.append(("ndfeb_green_compact", F.make_vanilla_ingot(
        [(54, 58, 58), (82, 88, 88), (108, 114, 112),
         (108, 114, 112), (138, 144, 140), (158, 164, 158)])))

    # 磁体：U 形磁体（深灰体 + 铜色极头）。
    out.append(("ndfeb_magnet", make_magnet()))

    # 去重自检
    seen = set()
    for iid, _im in out:
        if iid in seen:
            raise SystemExit("重复 id：%s" % iid)
        seen.add(iid)
    return out


_WRITES = 0


def _write_if_changed(path, data):
    global _WRITES
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)
    _WRITES += 1
    return True


def write_model(item_id):
    p = os.path.join(ITEM_MODEL, item_id + ".json")
    text = json.dumps({
        "parent": "item/generated",
        "textures": {"layer0": "unit_operations:item/" + item_id},
    }, indent=2) + "\n"
    _write_if_changed(p, text.encode("utf-8"))
    return p


def save(img, item_id):
    p = os.path.join(ITEM_TEX, item_id + ".png")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    _write_if_changed(p, buf.getvalue())
    return p


def rel_of(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def load_manifest(path):
    try:
        with open(path, encoding="utf-8") as fp:
            return set(json.load(fp).get("files", []))
    except (OSError, ValueError):
        return set()


def write_manifest(path, produced):
    text = json.dumps({"generator": "gen_re_chain_items.py",
                       "files": sorted(produced)}, indent=2, ensure_ascii=False) + "\n"
    _write_if_changed(path, text.encode("utf-8"))


def prune_manifest(old, produced):
    roots = ("src/main/resources/assets/unit_operations/textures/item/",
             "src/main/resources/assets/unit_operations/models/item/")
    removed = []
    for rel in sorted(old - produced):
        if not rel.startswith(roots):
            continue
        p = os.path.join(ROOT, *rel.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            removed.append(rel)
    return removed


def main():
    os.makedirs(ITEM_TEX, exist_ok=True)
    os.makedirs(ITEM_MODEL, exist_ok=True)

    produced = set()
    print("稀土 3a-2 链物品生成（iso = 0 / 近白 = 0）：")
    for iid, im in items():
        produced.add(rel_of(write_model(iid)))
        produced.add(rel_of(save(im, iid)))
        m = metrics(im)
        nw = near_white(im)
        print("  %-24s iso=%.4f 用色=%2d 暗占比=%.3f 近白=%d%s"
              % (iid, m["iso"], m["unique"], m["dark"], nw,
                 "  ★超限" if (m["iso"] > 0.0 or nw > 0) else ""))
        if m["iso"] > 0.0 or nw > 0:
            raise SystemExit("iso / 近白超限：%s" % iid)

    removed = prune_manifest(load_manifest(MANIFEST), produced)
    write_manifest(MANIFEST, produced)
    if removed:
        print("清理上次残留 %d 个：%s" % (len(removed), ", ".join(removed)))
    print("  清单 -> %s（%d 个文件）"
          % (os.path.relpath(MANIFEST, ROOT).replace("\\", "/"), len(produced)))
    print("  写入：%d 文件（相同内容跳过）" % _WRITES)
    print("OK -> %s" % os.path.relpath(ITEM_TEX, ROOT).replace("\\", "/"))


if __name__ == "__main__":
    main()
