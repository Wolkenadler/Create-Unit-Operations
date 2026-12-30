#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
3b v1 萃取剂物品美术生成器（2026-11-23）
================================================

为 2 件物品生成：
  p507_extractant    P507 萃取剂（琥珀色试剂瓶）
  spent_extractant   废 / 贫萃取剂（深色桶，占位；v1 不产出，TODO 再生）

口径：
  * 16x16、透明背景、**iso = 0**（每个像素至少一个同色 8 邻居）、**近白 = 0**。
  * 两件各自布局（瓶 / 桶），不复制粘贴；无堆外散粒。
  * 复用 `gen_fab_items.py` 的像素工具与 `gen_litho_process_assets.py` 的 `_blank` / `_put` / `metrics`。
  * 写口唯一：只写本脚本清单里的 2 个 id；维护
    `工具/.gen_re_extract_items.manifest.json`，只清理本脚本上次产出。
  * 幂等：无 random；重复运行 PNG / JSON 逐字节相同。

用法（工程根目录）：
    python 工具/gen_re_extract_items.py
"""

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
MANIFEST = os.path.join(HERE, ".gen_re_extract_items.manifest.json")

sys.path.insert(0, HERE)
import gen_fab_items as F            # noqa: E402
import gen_litho_process_assets as L  # noqa: E402

_blank = L._blank
_put = L._put
_box = F._box
metrics = L.metrics

ITEM_IDS = ("p507_extractant", "spent_extractant")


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
    """把所有「同色 8 邻居为 0」的像素改成邻居最常见色 ⇒ iso = 0。"""
    px = im.load()
    for _ in range(4):
        changed = False
        for y in range(16):
            for x in range(16):
                p = px[x, y]
                if p[3] < 128:
                    continue
                nb = list(_neighbours(px, x, y))
                if not nb or any(n == p[:3] for n in nb):
                    continue
                counts = {}
                for n in nb:
                    counts[n] = counts.get(n, 0) + 1
                best = sorted(counts.items(),
                              key=lambda kv: (-kv[1],
                                              0.299 * kv[0][0] + 0.587 * kv[0][1]
                                              + 0.114 * kv[0][2]))[0][0]
                _put(im, x, y, best)
                changed = True
        if not changed:
            break
    return im


def near_white(im):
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


def make_p507_bottle():
    """琥珀色 P507 试剂瓶：2px 左侧受光条 + 右暗面 + 瓶口 / 底边。"""
    liquid = (176, 132, 52)
    hi = (206, 166, 78)
    dark = (112, 82, 34)
    cap = (78, 62, 44)
    im = _blank()
    _box(im, 5, 4, 10, 13, liquid)
    _box(im, 6, 2, 9, 3, cap)
    # 2px 受光条（同色相邻 ⇒ 去散点后仍保留一条干净的竖高光）。
    for y in range(5, 12):
        _put(im, 6, y, hi)
        _put(im, 7, y, hi)
    for y in range(4, 14):
        _put(im, 10, y, dark)
    for x in range(5, 11):
        _put(im, x, 13, dark)
    return despeckle(im)


def make_spent_drum():
    """深色废萃取剂桶：矩形桶身 + 两道箍 + 顶盖 + 标签，布局与瓶不同。"""
    body = (74, 76, 54)
    body2 = (90, 92, 66)
    band = (52, 54, 38)
    cap = (96, 88, 62)
    label = (128, 116, 78)
    im = _blank()
    _box(im, 4, 3, 11, 13, body)
    # 右侧暗面
    for y in range(3, 14):
        _put(im, 11, y, band)
    # 顶盖
    _box(im, 4, 2, 11, 3, cap)
    # 两道箍（同色 1px 横带，左右与桶身相接）
    for x in range(4, 12):
        _put(im, x, 5, band)
        _put(im, x, 10, band)
    # 标签（2x2 同色块，保证 iso 0）
    for y in (7, 8):
        for x in (7, 8):
            _put(im, x, y, label)
    # 桶身竖面分色（2px 宽，避免孤立）
    for y in range(6, 10):
        _put(im, 5, y, body2)
        _put(im, 6, y, body2)
    return despeckle(im)


def items():
    return [
        ("p507_extractant", make_p507_bottle()),
        ("spent_extractant", make_spent_drum()),
    ]


def write_model(item_id):
    p = os.path.join(ITEM_MODEL, item_id + ".json")
    with open(p, "w", encoding="utf-8", newline="\n") as fp:
        json.dump({
            "parent": "item/generated",
            "textures": {"layer0": "unit_operations:item/" + item_id},
        }, fp, indent=2)
        fp.write("\n")
    return p


def save(img, item_id):
    p = os.path.join(ITEM_TEX, item_id + ".png")
    img.save(p)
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
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump({"generator": "gen_re_extract_items.py",
                   "files": sorted(produced)},
                  fp, indent=2, ensure_ascii=False)
        fp.write("\n")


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
    print("3b v1 萃取剂物品生成（iso = 0 / 近白 = 0）：")
    for iid, im in items():
        produced.add(rel_of(write_model(iid)))
        produced.add(rel_of(save(im, iid)))
        m = metrics(im)
        nw = near_white(im)
        print("  %-18s iso=%.4f 用色=%2d 暗占比=%.3f 近白=%d%s"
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
    print("OK -> %s" % os.path.relpath(ITEM_TEX, ROOT).replace("\\", "/"))


if __name__ == "__main__":
    main()
