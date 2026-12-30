#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
30-A 第二段美术生成器（2026-11-22）
================================================

为「难熔金属 + 硼硅玻璃 + 镍基高温合金」10 件物品生成：

  textures/item/<id>.png     16x16、透明背景
  models/item/<id>.json      {"parent":"item/generated", layer0}
  预览/矿石-资产/item/<id>.png
                             4 张锭图标预览（与游戏贴图逐字节相同）

口径：复用 `gen_fab_items.py` 的锭/粉模板与 `gen_litho_process_assets.py`
的像素工具/色板纪律（暖炭深档描边、同族色阶分面、不抖动、不撒孤立点）。
五族分别设计，不复制同一段高光：

  锭   tungsten / titanium / molybdenum / nickel_superalloy
       统一用原版锭外形（斜置 3D 长条），以 6 阶金属色板区分金属。
  粉   tungsten_powder / molybdenum_powder
       原版粉末堆口径（make_vanilla_powder），堆形与散粒逐件不同。
  氧化物 tungsten_oxide（黄绿粉堆）/ molybdenum_oxide（灰绿压块）
       一粉一块，两种形态。
  玻璃 borosilicate_glass
       淡青斜置玻璃片 + 一道 1px 斜向柔光。
  海绵 titanium_sponge
       多孔金属海绵块：同族灰阶 + 成对暗孔。

🔴 写口：只写本脚本清单里的 10 个 id。不写已有 12 矿 / 29 件矿石产物贴图、
   不写模型以外的资源、不写 Java / lang / 配方。
🔴 幂等：没有 random；重复运行 PNG 逐字节相同。维护
   `工具/.gen_advanced_materials.manifest.json`，只清理本脚本上次产出、
   这次不再产出的文件（白名单硬保险，绝不动别人的贴图）。
🔴 用法（工程根目录）：
      python 工具/gen_advanced_materials.py
"""

import hashlib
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
PREVIEW_ITEM = os.path.join(ROOT, "预览", "矿石-资产", "item")
MANIFEST = os.path.join(HERE, ".gen_advanced_materials.manifest.json")

# 4 张锭图标同步落一份预览（与游戏贴图同源、逐字节相同）
PREVIEW_INGOTS = frozenset(("tungsten_ingot", "titanium_ingot",
                            "molybdenum_ingot", "nickel_superalloy_ingot"))

sys.path.insert(0, HERE)
import gen_fab_items as F            # noqa: E402  （锭 / 粉 / 色板工具）
import gen_litho_process_assets as L  # noqa: E402  （_blank / _put / metrics）

_blank = L._blank
_put = L._put
metrics = L.metrics

# 本脚本的唯一注册面（白名单硬保险）
ITEM_IDS = (
    "tungsten_oxide", "tungsten_powder", "tungsten_ingot",
    "titanium_sponge", "titanium_ingot",
    "molybdenum_oxide", "molybdenum_powder", "molybdenum_ingot",
    "borosilicate_glass", "nickel_superalloy_ingot",
)

# 孤立像素率上限：粉/氧化物颗粒堆放宽到 0.18（与矿石产物同口径），
# 其余（锭 / 玻璃 / 海绵）按 0.0664。
ISO_CAP_POWDER = 0.18
ISO_CAP_SOLID = 0.0664
POWDER_LIKE = frozenset(("tungsten_powder", "molybdenum_powder",
                         "tungsten_oxide", "molybdenum_oxide"))


def _box(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _put(im, x, y, c)


def make_ingot(item_id):
    """原版 iron_ingot 斜放长方体透视（2026-12-30 最新立体化，style 6）。

    6 阶金属色板定义在 gen_fab_items.INGOT_PALETTES，逐金属区分色相。
    """
    return F.make_vanilla_box_ingot(F.INGOT_PALETTES[item_id], "6")


# ══════════════════════════════════════════════════════════════════════
#  氧化物：钨=粉堆 / 钼=压块
# ══════════════════════════════════════════════════════════════════════

def make_tungsten_oxide():
    """三氧化钨：黄绿色晶粉堆（WO₃ 的真实色相）。

    与 gen_fab_items.make_powder 同一梯形堆语言，但色板是黄绿；
    高光只落在左上脊，暗档压底边。
    """
    base = (150, 150, 76)
    hi = (196, 196, 108)
    d = (104, 104, 52)
    mid = (172, 172, 90)
    im = _blank()
    widths = ((5, 4), (6, 6), (7, 8), (8, 8),
              (9, 10), (10, 10), (11, 8), (12, 8))
    for y, w in widths:
        x0 = (16 - w) // 2
        _box(im, x0, y, x0 + w - 1, y, base)
    for (x, y) in [(7, 6), (8, 6), (6, 7), (7, 7), (5, 8), (6, 8)]:
        _put(im, x, y, hi)
    for x in range(4, 12):
        _put(im, x, 9, mid)
    for x in range(4, 12):
        _put(im, x, 12, d)
    return im


def make_molybdenum_oxide():
    """三氧化钼：灰绿压块（MoO₃ 的淡灰绿）。

    低矮梯形块：顶面亮、右侧暗、底边深压，角落两粒同族碎屑。
    """
    base = (178, 186, 172)
    hi = (204, 212, 198)
    mid = (192, 200, 184)
    d = (132, 140, 128)
    im = _blank()
    rows = ((5, 6, 9), (6, 5, 10), (7, 4, 11), (8, 4, 11),
            (9, 3, 12), (10, 3, 12), (11, 4, 11), (12, 4, 11))
    for y, x0, x1 in rows:
        for x in range(x0, x1 + 1):
            _put(im, x, y, base)
    # 顶面受光（两道短横，不铺满）
    for x in range(6, 10):
        _put(im, x, 5, hi)
    for x in range(5, 10):
        _put(im, x, 6, hi)
    # 右侧暗面（整列）
    for y in range(7, 13):
        _put(im, 11, y, d)
    for y in range(9, 13):
        _put(im, 12, y, d)
    # 底边深压
    for x in range(4, 12):
        _put(im, x, 12, d)
    # 中部一道中调，读作块体厚度
    for x in range(5, 10):
        _put(im, x, 9, mid)
    # 右下两粒同族碎屑（成对，避免孤立像素）
    _put(im, 12, 13, mid)
    _put(im, 13, 13, mid)
    return im


# ══════════════════════════════════════════════════════════════════════
#  钛海绵 / 硼硅玻璃
# ══════════════════════════════════════════════════════════════════════

def make_titanium_sponge():
    """海绵钛：多孔金属海绵（灰银块 + 成对暗孔 + 右下小碎块）。"""
    base = (132, 134, 140)
    hi = (172, 174, 180)
    mid = (150, 152, 158)
    d = (92, 94, 100)
    pore = (68, 70, 76)
    im = _blank()
    rows = ((3, 6, 9), (4, 5, 10), (5, 4, 11), (6, 4, 11),
            (7, 3, 11), (8, 4, 11), (9, 4, 10), (10, 5, 9), (11, 6, 8))
    for y, x0, x1 in rows:
        _box(im, x0, y, x1, y, base)
    # 顶面受光
    for x in range(6, 10):
        _put(im, x, 3, hi)
    for x in range(5, 8):
        _put(im, x, 4, hi)
    # 右侧 / 底部暗面
    for y in range(4, 12):
        _put(im, 11, y, d)
    for x in range(5, 11):
        _put(im, x, 10, d)
    for x in range(6, 9):
        _put(im, x, 11, d)
    # 中调小面
    for x in range(5, 7):
        _put(im, x, 8, mid)
    # 成对暗孔（孔洞读作海绵孔隙，不成散点）
    for (x, y) in [(5, 6), (6, 6), (8, 7), (9, 7), (5, 9), (7, 5)]:
        _put(im, x, y, pore)
    # 右下独立小碎块（2×2 + 1px 同族暗底）
    _box(im, 12, 11, 13, 12, mid)
    _box(im, 12, 12, 13, 12, d)
    return im


def make_borosilicate_glass():
    """硼硅玻璃：淡青斜置玻璃片（一道 1px 斜向柔光，不铺白块）。"""
    base = (152, 196, 198)
    hi = (192, 226, 228)
    d = (104, 148, 152)
    edge = (82, 124, 130)
    im = _blank()
    rows = ((5, 4, 9), (6, 4, 10), (7, 5, 11),
            (8, 6, 12), (9, 6, 12), (10, 7, 12), (11, 8, 12))
    for y, x0, x1 in rows:
        for x in range(x0, x1 + 1):
            _put(im, x, y, base)
    # 左上边缘亮（玻璃厚度受光）
    for y, x0, _x1 in rows:
        _put(im, x0, y, hi)
    # 右下边缘暗（厚度阴影）
    for y, _x0, x1 in rows:
        _put(im, x1, y, d)
    for x in range(8, 13):
        _put(im, x, 11, edge)
    # 一道 1px 斜向柔光（从左上到右下，不与边缘重合）
    for i in range(4):
        _put(im, 6 + i, 7 + i, hi)
    _put(im, 9, 10, hi)
    # 左下角一片更小的同族玻璃片（斜置，与主片同语言）
    _box(im, 2, 11, 5, 12, base)
    _put(im, 2, 11, hi)
    _put(im, 5, 12, d)
    return im


# ══════════════════════════════════════════════════════════════════════
#  清单
# ══════════════════════════════════════════════════════════════════════

def items():
    """返回 [(id, image, family)]，顺序 = ModAdvancedMaterials.PRODUCT_IDS。"""
    out = [
        # 2026-12-30 钨/钼氧化物与粉体改原版红石粉 88px 轮廓模板（6 阶）
        ("tungsten_oxide",
         F.make_redstone_powder(
             [(104, 104, 52), (127, 127, 64), (150, 150, 76),
              (172, 172, 90), (184, 184, 99), (196, 196, 108)], 1),
         "氧化物"),
        ("tungsten_powder",
         F.make_redstone_powder(
             [(52, 54, 60), (70, 72, 80), (90, 92, 102),
              (110, 112, 124), (130, 132, 146), (148, 150, 164)], 1),
         "粉"),
        # 钨锭：冷深灰（中性偏冷、整体压暗）
        ("tungsten_ingot", make_ingot("tungsten_ingot"), "锭"),
        ("titanium_sponge", make_titanium_sponge(), "海绵"),
        # 钛锭：中性银灰
        ("titanium_ingot", make_ingot("titanium_ingot"), "锭"),
        ("molybdenum_oxide",
         F.make_redstone_powder(
             [(132, 140, 128), (144, 152, 139), (155, 163, 150),
              (178, 186, 172), (192, 200, 184), (204, 212, 198)], 0),
         "氧化物"),
        ("molybdenum_powder",
         F.make_redstone_powder(
             [(56, 64, 80), (74, 84, 102), (94, 106, 126),
              (114, 128, 150), (134, 150, 172), (152, 168, 190)], 0),
         "粉"),
        # 钼锭：蓝灰
        ("molybdenum_ingot", make_ingot("molybdenum_ingot"), "锭"),
        ("borosilicate_glass", make_borosilicate_glass(), "玻璃"),
        # 镍基高温合金：亮银 + 暖灰合金中调
        ("nickel_superalloy_ingot",
         make_ingot("nickel_superalloy_ingot"), "锭"),
    ]
    ids = [iid for iid, _im, _fam in out]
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
    for iid, im, _fam in entries:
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
    """先落游戏贴图；4 张锭再把同一份字节复制到预览目录（同源）。"""
    p = os.path.join(ITEM_TEX, item_id + ".png")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    data = buf.getvalue()
    _write_bytes_if_changed(p, data)
    if item_id in PREVIEW_INGOTS:
        prev = os.path.join(PREVIEW_ITEM, item_id + ".png")
        _write_bytes_if_changed(prev, data)
    return p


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

    entries = items()
    problems = validate(entries)
    if problems:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(problems))

    produced = set()
    print("30-A 第二段物品生成（锭/粉/氧化物/玻璃/合金五族）：")
    for iid, im, fam in entries:
        produced.add(rel_of(write_model(iid)))
        produced.add(rel_of(save(im, iid)))
        if iid in PREVIEW_INGOTS:
            produced.add("预览/矿石-资产/item/%s.png" % iid)
        st = metrics(im)
        cap = ISO_CAP_POWDER if iid in POWDER_LIKE else ISO_CAP_SOLID
        print("  %-26s %-4s iso=%.4f (上限 %.4f) 用色=%2d 暗占比=%.3f"
              % (iid, fam, st["iso"], cap, st["unique"], st["dark"]))

    removed = prune(load_manifest(), produced)
    _write_bytes_if_changed(
        MANIFEST,
        (json.dumps({"generator": "gen_advanced_materials.py",
                     "files": sorted(produced)},
                    indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    if removed:
        print("清理上次残留 %d 个：%s" % (len(removed), ", ".join(removed)))
    print("共 %d 件；清单 -> %s"
          % (len(entries), rel_of(MANIFEST)))
    print("OK -> %s" % rel_of(ITEM_TEX))


if __name__ == "__main__":
    main()
