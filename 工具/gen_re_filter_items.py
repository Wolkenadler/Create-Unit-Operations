#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
稀土 3a-1 基础物品美术生成器（2026-11-23）
================================================

为压滤机的两件基础物品生成：

  textures/item/filter_cloth.png     滤布（16x16、透明背景）
  models/item/filter_cloth.json      {"parent":"item/generated", layer0}
  textures/item/filter_cake.png      滤饼（16x16、透明背景）
  models/item/filter_cake.json       {"parent":"item/generated", layer0}

口径：复用 `gen_fab_items.py` 的原版粉末堆模板（make_vanilla_powder）与
`gen_litho_process_assets.py` 的像素工具 / 色板纪律（同族色阶、1px 暗边、
不抖动、不撒孤立点、近白 0）。两件各自设计，不复制同一段高光。

🔴 写口：只写本脚本清单里的 2 个 id。不写已有任何贴图 / 模型 / lang / 配方。
🔴 幂等：没有 random；重复运行 PNG 逐字节相同。维护
   `工具/.gen_re_filter_items.manifest.json`，只清理本脚本上次产出、
   这次不再产出的文件（白名单硬保险，绝不动别人的贴图）。
🔴 用法（工程根目录）：
      python 工具/gen_re_filter_items.py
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
MANIFEST = os.path.join(HERE, ".gen_re_filter_items.manifest.json")

sys.path.insert(0, HERE)
import gen_fab_items as F            # noqa: E402  （原版粉末堆 / 像素工具）
import gen_litho_process_assets as L  # noqa: E402  （_blank / _put / metrics）

_blank = L._blank
_put = L._put
metrics = L.metrics

# 本脚本的唯一注册面（白名单硬保险）
ITEM_IDS = ("filter_cloth", "filter_cake")

# 孤立像素率上限：粉末放宽到 0.18（与矿石产物同口径），布片按 0.0664。
ISO_CAP_POWDER = 0.18
ISO_CAP_SOLID = 0.0664

# 滤布：米灰亚麻布（5~6 个同族色阶，近白 0 —— 最亮 198 的 L 约 0.72）。
CLOTH_DARK = (92, 84, 72)
CLOTH_SHADOW = (146, 136, 118)
CLOTH_BASE = (176, 164, 144)
CLOTH_THREAD = (188, 176, 156)
CLOTH_HI = (206, 194, 171)

# 滤饼：褐铁矿渣饼（6 个同族色阶，暗 -> 亮）。
CAKE_PAL = [(52, 38, 28), (74, 54, 38), (96, 72, 50),
            (118, 92, 64), (140, 112, 80), (166, 138, 104)]


def make_filter_cloth():
    """一块折叠的亚麻滤布：12x12 布片 + 1px 暗边 + 一道折痕 + 织纹短划。"""
    im = _blank()
    # 布片本体：3..12（含）的 10x10 方块。
    for y in range(3, 13):
        for x in range(3, 13):
            # 织纹：对角线短划，按 4 / 5 周期交替 —— 规则、不是噪点。
            d = (x + y) & 3
            if d == 0:
                c = CLOTH_THREAD
            elif d == 3:
                c = CLOTH_SHADOW
            else:
                c = CLOTH_BASE
            _put(im, x, y, c)
    # 1px 同族暗边（不整圈纯黑）。
    for x in range(3, 13):
        _put(im, x, 3, CLOTH_DARK)
        _put(im, x, 12, CLOTH_DARK)
    for y in range(3, 13):
        _put(im, 3, y, CLOTH_DARK)
        _put(im, 12, y, CLOTH_DARK)
    # 折痕：从左上到右下的 1px 亮线（offset 一格，避免与暗边共线）。
    for i in range(1, 9):
        _put(im, 3 + i, 3 + i, CLOTH_HI)
        _put(im, 4 + i, 3 + i, CLOTH_SHADOW)
    # 四角 1px 线头（每角各一格，不与布片断开的孤立点）。
    for (x, y) in ((2, 4), (13, 4), (2, 11), (13, 11)):
        _put(im, x, y, CLOTH_DARK)
    return im


def make_filter_cake():
    """滤饼：原版粉末堆语言，褐铁矿渣色，堆形略不规则。"""
    rows = (3, 6, 8, 10, 10, 9, 7, 5)
    scatter = [(3, 12), (12, 10), (5, 11), (11, 13), (2, 9)]
    return F.make_vanilla_powder(CAKE_PAL, seed=7311, rows=rows, y0=4,
                                 scatter=scatter, center=8)


def items():
    return [
        ("filter_cloth", make_filter_cloth()),
        ("filter_cake", make_filter_cake()),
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
        json.dump({"generator": "gen_re_filter_items.py",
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
    print("稀土 3a-1 基础物品生成：")
    for iid, im in items():
        produced.add(rel_of(write_model(iid)))
        produced.add(rel_of(save(im, iid)))
        m = metrics(im)
        cap = ISO_CAP_POWDER if iid == "filter_cake" else ISO_CAP_SOLID
        print("  %-14s iso=%.4f 用色=%2d 暗占比=%.3f%s"
              % (iid, m["iso"], m["unique"], m["dark"],
                 "  ★超限" if m["iso"] > cap else ""))
        if m["iso"] > cap:
            raise SystemExit("孤立像素率超限：%s" % iid)

    removed = prune_manifest(load_manifest(MANIFEST), produced)
    write_manifest(MANIFEST, produced)
    if removed:
        print("清理上次残留 %d 个：%s" % (len(removed), ", ".join(removed)))
    print("  清单 -> %s（%d 个文件）"
          % (os.path.relpath(MANIFEST, ROOT).replace("\\", "/"), len(produced)))
    print("OK -> %s" % os.path.relpath(ITEM_TEX, ROOT).replace("\\", "/"))


if __name__ == "__main__":
    main()
