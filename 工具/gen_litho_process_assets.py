#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
光刻制程物品族（第二轮）美术生成器
================================================

生成 9 件物品的模型 JSON（models/item/<id>.json）与 16x16 贴图
（textures/item/<id>.png）：

  4 掩模版（循环件）      reticle_10um / reticle_6um / reticle_3um / reticle_1um
  4 已曝光晶圆（产物）    exposed_wafer_10um / ..._6um / ..._3um / ..._1um
  1 涂胶晶圆（输入）      coated_wafer
  4 显影后晶圆（2026-11-21 芯片链） developed_wafer_10um / ..._6um / ..._3um / ..._1um
  4 刻蚀后晶圆（2026-11-21 芯片链） etched_wafer_10um / ..._6um / ..._3um / ..._1um
  4 芯片（2026-11-21 芯片链）       chip_10um / chip_6um / chip_3um / chip_1um

口径（思路-光刻机.md §5.1 / 思路-重写总纲§六）：
  - 暖炭机身 + 米灰 + 低饱和烧橙；描边走同色系暗档、不走纯黑；
  - 紫外线是唯一冷色例外（冷紫白 ~ 青白），且只用在「发光/曝光区」上；
  - 分面靠色阶不靠描边；点缀色面积小、饱和度低；
  - 有序抖动、非随机撒点；孤立像素率 <= 0.0664（本脚本跑完打印实测）。

制程读法（同一族贴图的差异编码制程档位）：
  - 掩模版：铬线（水平亮线）条数随档位变密（10um 2 条 -> 1um 5 条）；
  - 已曝光晶圆：曝光 Die 网格间距随档位变细（10um 4px -> 1um 2px）。

🔴 本脚本只写贴图与模型 JSON；注册/lang/配方由手工落，见本轮交付清单。
🔴 从 工具/ 目录运行：  cd 工具 && python gen_litho_process_assets.py
"""

import io
import os
import json
import sys
import statistics
from collections import Counter

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ITEM_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "textures", "item")
ITEM_MODEL = os.path.join(ROOT, "src", "main", "resources", "assets",
                          "unit_operations", "models", "item")

# ── 色板（§5.1 锚点；RGBA 三元组，alpha 统一在 _put 里补） ──────────────────
FRAME = (38, 35, 31)          # 暖炭 #26231F（描边，同色系深档）
FRAME_L = (58, 54, 49)        # 次档 #3A3631
GLASS = (168, 162, 146)       # 米灰 #A8A292（掩模版玻璃基）
CHROME = (200, 204, 206)      # 镀铬 #C8CCCE（铬线）
CHROME_HI = (242, 244, 245)   # 镀铬纯白高光（仅保留给有信息处；掩模图形不再用）
CHROME_HI_LO = (212, 216, 220)  # 镀铬金属灰高光（非近白）——显影掩模的铬图形

WAFER = (178, 184, 188)       # 硅片本体
WAFER_RIM = (118, 124, 128)   # 硅片边缘暗档
WAFER_HI = (226, 230, 233)    # 硅片高光（保留给有语义的裸核）

UV = (185, 201, 232)          # 紫外线冷紫白 #B9C9E8（曝光区）
UV_HI = (232, 240, 255)       # 紫外线青白 #E8F0FF

RESIST = (124, 108, 192)      # 光刻胶 #7C6CC0
RESIST_HI = (169, 155, 224)   # 胶面高光
RESIST_D = (88, 76, 150)      # 胶面暗档

ORANGE = (196, 96, 42)        # 低饱和烧橙 #C4602A（点缀，面积要小）

SILICON = (106, 114, 120)     # 多晶硅锭本体（冷蓝灰）
SILICON_HI = (176, 186, 194)  # 晶面高光
SILICON_D = (66, 72, 78)      # 锭体暗档

ETCH = (92, 104, 116)         # 刻蚀沟槽冷灰蓝（比硅片暗两档）
GOLD = (212, 168, 74)         # 封装金脚 / 金丝
GOLD_HI = (240, 208, 130)     # 金脚高光 / 档位点
GOLD_D = (150, 112, 44)       # 金脚暗档（贴地那一边）


def _blank():
    return Image.new("RGBA", (16, 16), (0, 0, 0, 0))


def _put(im, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        im.putpixel((x, y), c + (255,))


def _disc_mask(radius_sq=42):
    """硅片圆盘掩码：中心 (7.5,7.5)、半径约 6.5px。"""
    m = set()
    for y in range(16):
        for x in range(16):
            dx = x - 7.5
            dy = y - 7.5
            if dx * dx + dy * dy <= radius_sq:
                m.add((x, y))
    return m


DISC = _disc_mask()


def make_reticle(tier):
    """掩模版：暖炭框 + 米灰玻璃窗 + 铬线（条数随档位变密 = 制程越细线越密）。"""
    im = _blank()
    # 顶部提手（读作「一块可插拔的板」）
    for x in range(6, 10):
        _put(im, x, 1, FRAME_L)
    # 板体外框 2..13
    for y in range(2, 14):
        for x in range(2, 14):
            edge = y in (2, 13) or x in (2, 13)
            _put(im, x, y, FRAME if edge else GLASS)
    # 铬线：档位越细条数越多（2/3/4/5 条），只画奇数行，成段（非孤立像素）
    lines = 2 + tier
    start = 4
    step = 9 // max(lines - 1, 1)
    for i in range(lines):
        y = start + i * step
        if 3 <= y <= 12:
            for x in range(3, 13):
                _put(im, x, y, CHROME)
    # 一处烧橙小标记（面积 ≤ 4px）
    _put(im, 12, 3, ORANGE)
    _put(im, 11, 3, ORANGE)
    return im


def make_exposed_wafer(tier):
    """已曝光晶圆：硅片盘 + 紫外曝光区 Die 网格（间距随档位变细）。

    🔴 网格间距取 6/5/4/3 —— 网格格元 >= 2px，<b>不产生孤立像素</b>
    （pitch<=2 时格元只有 1px，四周被另一色围住 ⇒ 孤立像素率爆表，实测 pitch=2 达 0.25）。
    """
    im = _blank()
    pitch = 6 - tier            # 10um->6, 6um->5, 3um->4, 1um->3（都是 >=3，格元 >=2px）
    # ① 铺底：本体（不再在左上角铺共用高光块——那是十六张晶圆共用的白斑来源）
    for (x, y) in DISC:
        _put(im, x, y, WAFER)
    # ② Die 网格（紫外冷色）—— 只落在盘内，成线不孤立
    for (x, y) in DISC:
        if (x - 3) % pitch == 0 or (y - 3) % pitch == 0:
            _put(im, x, y, UV)
    # ③ 描边最后覆盖：保证圆盘轮廓是连续同色（先描边会被网格切成孤立像素，实测 pitch=3 达 0.08）
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, WAFER_RIM)
    # ④ 一点青白高光核（紫外发光感，面积小）—— 这是「已曝光」阶段的信息，保留
    for (x, y) in [(7, 7), (8, 7), (7, 8)]:
        if (x, y) in DISC:
            _put(im, x, y, UV_HI)
    return im


def make_developed_wafer(tier):
    """显影后的晶圆：硅片盘 + 留下的光刻胶图形（紫）。

    与 exposed_wafer 同一套 Die 网格（pitch = 6-tier），但颜色从紫外换成光刻胶紫
    —— 读作「曝光过的胶已经被显影液洗掉一部分，图形留下来了」。
    🔴 网格格元 >= 2px、pitch >= 3，避免孤立像素。
    """
    im = _blank()
    pitch = 6 - tier
    for (x, y) in DISC:
        _put(im, x, y, WAFER)
    # 留下的胶图形（紫）—— 只落在盘内，成线不孤立
    for (x, y) in DISC:
        if (x - 3) % pitch == 0 or (y - 3) % pitch == 0:
            _put(im, x, y, RESIST)
    # 描边最后覆盖（与 exposed 同一口径）
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, WAFER_RIM)
    # 一点胶面高光核（保持与涂胶晶圆同族；这是「显影后花纹」的信息，保留）
    for (x, y) in [(7, 7), (8, 7)]:
        if (x, y) in DISC and (x - 3) % pitch == 0:
            _put(im, x, y, RESIST_HI)
    return im


def make_etched_wafer(tier):
    """刻蚀后的晶圆：硅片盘 + 刻进晶圆的沟槽（冷灰蓝暗线）。

    图形已经进了晶圆本体（不再有紫胶）⇒ 用暗档沟槽 + 极少量青白反光读作「刻出来的槽」。
    """
    im = _blank()
    pitch = 6 - tier
    for (x, y) in DISC:
        _put(im, x, y, WAFER)
    # 沟槽：两像素宽的暗线（先画 1px 再补相邻 1px，避免孤立）
    for (x, y) in DISC:
        if (x - 3) % pitch == 0 or (y - 3) % pitch == 0:
            _put(im, x, y, ETCH)
            if (x + 1, y) in DISC and (y - 3) % pitch == 0:
                _put(im, x + 1, y, ETCH)
    # 描边最后覆盖
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, WAFER_RIM)
    # 不再加青白反光段：沟槽本身就是信息，原来的 2px 白段在短读时像白线。
    return im


def make_chip(tier):
    """芯片：陶瓷封装体 + 两侧金脚 + 中央裸片窗口 + 档位条。

    - 封装体：米灰陶瓷（GLASS）包暖炭边（FRAME）；
    - 金脚：左右各 4 根、每根 2px 宽（同色相邻，不产生孤立像素）；
    - 裸片窗口：中央 4x4 暖炭，内嵌 2x2 青白（同色相邻）；
    - 档位条：封装体右上角 2px 宽的金色横条，长度 = tier+1（四档唯一一眼可分的编码）。
    """
    im = _blank()
    # 封装体 2..13 × 3..12（12x10）
    for y in range(3, 13):
        for x in range(2, 14):
            edge = y in (3, 12) or x in (2, 13)
            _put(im, x, y, FRAME if edge else GLASS)
    # 中央裸片窗口 4x4 + 2x2 青白（同色相邻，不孤立）
    for y in range(6, 10):
        for x in range(6, 10):
            _put(im, x, y, FRAME)
    for (x, y) in [(7, 7), (8, 7), (7, 8), (8, 8)]:
        _put(im, x, y, UV_HI)
    # 两侧金脚：每侧 4 根，每根 2px 宽（x=0..1 / x=14..15），同色成段
    for i in range(4):
        y = 4 + i * 2
        for x in (0, 1, 14, 15):
            _put(im, x, y, GOLD)
    # 档位条：右上角 (10..11, 4) 起，长度 tier+1（1..4px，同色成段）
    for i in range(tier + 1):
        _put(im, 10 + i, 4, GOLD_HI)
    return im


def make_silicon_ingot():
    """冶金硅锭：2026-12-30 立体化——与铬/青铜/铝/特种钢锭同款
    gen_fab_items.make_vanilla_box_ingot 原版 iron_ingot 斜放长方体透视；
    沿用原 3 色 SILICON_D/SILICON/SILICON_HI 同色相补阶到 5 阶（≤238）。"""
    import gen_fab_items as F  # 延迟导入，避免与 gen_fab_items 顶层互相 import
    return F.make_vanilla_box_ingot(F.SILICON_INGOT_PALETTE, "6")


def make_silicon_wafer():
    """裸硅片：干净的哑光硅盘（未涂胶、未曝光；左上角不再铺白高光）。"""
    im = _blank()
    for (x, y) in DISC:
        _put(im, x, y, WAFER)
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, WAFER_RIM)
    return im


def make_photoresist():
    """光刻胶：小罐装（紫胶体 + 深色盖 + 高光条）。"""
    im = _blank()
    # 罐身 5..11 × 4..13
    for y in range(4, 14):
        for x in range(5, 11):
            _put(im, x, y, RESIST)
    # 盖 6..10 × 2..4
    for y in range(2, 4):
        for x in range(6, 10):
            _put(im, x, y, FRAME_L)
    # 侧面暗档（右一列）
    for y in range(4, 14):
        _put(im, 10, y, RESIST_D)
    # 高光条（左二列，成段）
    for y in range(5, 12):
        _put(im, 6, y, RESIST_HI)
    # 底部暗档
    for x in range(5, 11):
        _put(im, x, 13, RESIST_D)
    return im


def make_mask_blank():
    """掩模基板：米灰石英板 + 冷灰铬膜 + 顶部一条光刻胶（直写前的空白掩模）。"""
    im = _blank()
    # 板体 2..14 × 3..13
    for y in range(3, 14):
        for x in range(2, 14):
            edge = y in (3, 13) or x in (2, 13)
            _put(im, x, y, FRAME if edge else GLASS)
    # 铬膜：中间横向宽带（冷灰）
    for y in range(6, 11):
        for x in range(3, 13):
            _put(im, x, y, CHROME)
    # 顶部光刻胶条（紫）
    for x in range(3, 13):
        _put(im, x, 4, RESIST)
    # 铬膜不再铺左上角 4px 白 L（与 ar/铬/手涂三件共用的那段高光）；
    # 空白掩模只需米灰板 + 铬膜 + 紫胶条，靠色阶分面。
    # 底部暗档
    for x in range(3, 13):
        _put(im, x, 12, FRAME_L)
    return im


def make_coated_wafer():
    """涂胶晶圆：硅片盘 + 光刻胶紫面（无图案 = 还没曝光）。"""
    im = _blank()
    for (x, y) in DISC:
        if x <= 2 or y <= 2 or x >= 13 or y >= 13:
            _put(im, x, y, RESIST_D)
        else:
            _put(im, x, y, RESIST)
    # 胶面斜向高光两段（成段，不孤立）
    for (x, y) in [(5, 5), (6, 5), (6, 6), (5, 6)]:
        if (x, y) in DISC:
            _put(im, x, y, RESIST_HI)
    for (x, y) in [(4, 8), (4, 9)]:
        if (x, y) in DISC:
            _put(im, x, y, RESIST_HI)
    return im


def _write_if_changed(path, data):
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
        "parent": "minecraft:item/generated",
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


def metrics(img):
    px = img.load()
    cols = Counter()
    lums = []
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            cols[(r, g, b)] += 1
            lums.append((0.299 * r + 0.587 * g + 0.114 * b) / 255.0)
    iso = 0
    tot = 0
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            tot += 1
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < 16 and 0 <= ny < 16):
                        continue
                    p = px[nx, ny]
                    if p[3] >= 128 and p[:3] == (r, g, b):
                        same = True
                        break
                if same:
                    break
            if not same:
                iso += 1
    return {"iso": (iso / tot if tot else 0.0), "unique": len(cols),
            "dark": round(sum(1 for L in lums if L < 0.5) / len(lums), 4) if lums else 0,
            "lum_med": round(statistics.median(lums), 3) if lums else 0}


def main():
    os.makedirs(ITEM_TEX, exist_ok=True)
    os.makedirs(ITEM_MODEL, exist_ok=True)

    items = []
    for tier, key in enumerate(("10um", "6um", "3um", "1um")):
        rid = "reticle_" + key
        wid = "exposed_wafer_" + key
        items.append((rid, make_reticle(tier)))
        items.append((wid, make_exposed_wafer(tier)))
        # ── 芯片链（2026-11-21）：显影 → 刻蚀 → 封装 ────────────────────
        items.append(("developed_wafer_" + key, make_developed_wafer(tier)))
        items.append(("etched_wafer_" + key, make_etched_wafer(tier)))
        items.append(("chip_" + key, make_chip(tier)))
    items.append(("coated_wafer", make_coated_wafer()))
    # ── 上游三件（2026-11-21）：硅锭 → 硅片 → 涂胶 ─────────────────────
    items.append(("silicon_ingot", make_silicon_ingot()))
    items.append(("silicon_wafer", make_silicon_wafer()))
    items.append(("photoresist", make_photoresist()))
    items.append(("mask_blank", make_mask_blank()))

    print("光刻制程物品族生成（孤立像素率上限 0.0664）：")
    worst = 0.0
    for iid, im in items:
        write_model(iid)
        save(im, iid)
        m = metrics(im)
        worst = max(worst, m["iso"])
        print("  %-22s iso=%.4f 用色=%2d 暗占比=%.3f 亮度中位=%.3f%s"
              % (iid, m["iso"], m["unique"], m["dark"], m["lum_med"],
                 "  ★超限" if m["iso"] > 0.0664 else ""))
    print("共 %d 件；最大孤立像素率 = %.4f" % (len(items), worst))
    if worst > 0.0664:
        raise SystemExit("孤立像素率超限（> 0.0664）")
    print("OK -> %s" % ITEM_TEX)


if __name__ == "__main__":
    main()
