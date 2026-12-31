#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L3 有机化工链 11 件新物品贴图 / 模型生成器（2026-12-28）。

产出（幂等，独立 manifest，不与 gen_fab_items.py 互删）：
  assets/unit_operations/textures/item/<id>.png     16×16 RGBA
  assets/unit_operations/models/item/<id>.json      item/generated + layer0

物品：
  coal_tar_pitch / pitch_fiber / stabilized_fiber / carbon_fiber /
  carbon_fiber_prepreg / cured_prepreg / carbon_carbon /
  phenolic_laminate / copper_clad_laminate / etched_pcb / quartz_resonator

口径：16×16、透明底、3–7 色、逐通道 ≤ 238、孤立像素率 ≤ 0.0664。
carbon_carbon 直接复用 预览/材料/carbon_carbon_16.png（gen_materials.py 的编织纹锭）。

跑法：python 工具/gen_organic_items.py
"""
import json
import os
import sys

from PIL import Image

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ITEM_TEX = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "textures", "item")
ITEM_MODEL = os.path.join(ROOT, "src", "main", "resources", "assets",
                          "unit_operations", "models", "item")
CARBON_SRC = os.path.join(ROOT, "预览", "材料", "carbon_carbon_16.png")
MANIFEST = os.path.join(HERE, ".gen_organic_items.manifest.json")

sys.path.insert(0, HERE)
import gen_litho_process_assets as L  # noqa: E402
import gen_fab_items as F  # noqa: E402  （2026-12-30 覆铜板立体化：Create 金属板模板）

_blank = L._blank
_put = L._put


def _box(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _put(im, x, y, c)


def _outline_plate(im, x0, y0, x1, y1, c):
    for x in range(x0, x1 + 1):
        _put(im, x, y0, c)
        _put(im, x, y1, c)
    for y in range(y0, y1 + 1):
        _put(im, x0, y, c)
        _put(im, x1, y, c)


# ── 1. 煤沥青：半光泽块状 + 斜向流纹 ────────────────────────────────────
def make_coal_tar_pitch():
    edge = (24, 21, 18)
    deep = (34, 29, 25)
    base = (48, 41, 36)
    hi = (78, 66, 57)
    im = _blank()
    rows = {4: (6, 9), 5: (4, 11), 6: (3, 12), 7: (3, 12), 8: (3, 12),
            9: (3, 12), 10: (3, 12), 11: (4, 11), 12: (5, 10)}
    for y, (x0, x1) in rows.items():
        for x in range(x0, x1 + 1):
            _put(im, x, y, base)
    _outline_plate(im, 3, 6, 12, 10, base)  # 先占区域（轮廓在下面重写）
    for y, (x0, x1) in rows.items():
        for x in range(x0, x1 + 1):
            is_edge = (y in (4, 12) or x == x0 or x == x1)
            if is_edge:
                _put(im, x, y, edge)
            elif y >= 10:
                _put(im, x, y, deep)
            else:
                _put(im, x, y, base)
    # 顶面高光（连续 2px 带）
    for x in range(6, 10):
        _put(im, x, 5, hi)
    # 斜向流纹：2 个连续 2px 段
    for x, y in ((5, 7), (6, 7), (6, 8), (7, 8)):
        _put(im, x, y, hi)
    for x, y in ((9, 8), (10, 8), (8, 7), (9, 7)):
        _put(im, x, y, hi)
    return im


# ── 2/3. 纤维束（斜向 3 股，每行 2px 宽；逐件重画配色与高光）────────────
def _fiber_bundle(dark, base, mid, hi, hi_rows):
    im = _blank()
    # 三股斜向丝束：x = y + off
    for si, off in enumerate((-3, 1, 5)):
        for y in range(3, 13):
            x = y + off
            if x < 2 or x > 13:
                continue
            col = (dark, base, mid)[si % 3]
            for dx in (0, 1):
                if 0 <= x + dx < 16:
                    _put(im, x + dx, y, col)
    # 高光：在指定股 / 行上用 2px 成段（不新增孤点）
    for si, y in hi_rows:
        off = (-3, 1, 5)[si]
        x = y + off
        for dx in (0, 1):
            if 0 <= x + dx < 16:
                _put(im, x + dx, y, hi)
    return im


def make_pitch_fiber():
    return _fiber_bundle((42, 37, 33), (77, 67, 58), (58, 50, 44),
                         (123, 108, 94), [(1, 5), (1, 6), (2, 9), (2, 10)])


def make_stabilized_fiber():
    return _fiber_bundle((58, 42, 28), (107, 76, 44), (78, 56, 34),
                         (166, 122, 69), [(0, 6), (0, 7), (2, 5), (2, 6)])


# ── 4. 碳纤维：平直细密丝束（冷黑）+ 冷灰高光 ───────────────────────────
def make_carbon_fiber():
    dark = (20, 20, 22)
    base = (38, 39, 43)
    hi = (85, 87, 94)
    im = _blank()
    bands = ((2, 3, 3, 12, base), (5, 6, 2, 13, dark),
             (8, 9, 4, 12, base), (11, 12, 2, 11, dark))
    for y0, y1, x0, x1, c in bands:
        _box(im, x0, y0, x1, y1, c)
    # 3 段连续冷灰高光（每段 3–4px，落在丝束中间）
    for x in range(5, 9):
        _put(im, x, 2, hi)
    for x in range(4, 8):
        _put(im, x, 8, hi)
    for x in range(7, 10):
        _put(im, x, 5, hi)
    return im


# ── 5. 碳纤维预浸料：浅编纹底 + 琥珀树脂斑 ──────────────────────────────
def make_carbon_fiber_prepreg():
    edge = (26, 22, 20)
    base = (58, 48, 40)
    weave = (90, 74, 54)
    amber = (176, 122, 60)
    im = _blank()
    # 板 2..13 × 3..13，1px 暗边
    _box(im, 2, 3, 13, 13, base)
    _outline_plate(im, 2, 3, 13, 13, edge)
    # 内部 2×2 编纹
    for y in range(4, 13):
        for x in range(3, 13):
            if ((x - 3) // 2 + (y - 4) // 2) % 2 == 1:
                _put(im, x, y, weave)
    # 琥珀树脂斑（成片 2×2 / 2×3）
    _box(im, 4, 6, 5, 7, amber)
    _box(im, 9, 5, 10, 6, amber)
    _box(im, 8, 9, 9, 11, amber)
    return im


# ── 6. 固化预浸料：深褐无胶光 ────────────────────────────────────────────
def make_cured_prepreg():
    edge = (29, 25, 23)
    dark = (42, 36, 32)
    mid = (59, 50, 44)
    light = (79, 68, 58)
    im = _blank()
    _box(im, 2, 3, 13, 13, dark)
    _outline_plate(im, 2, 3, 13, 13, edge)
    for y in range(4, 13):
        for x in range(3, 13):
            if ((x - 3) // 2 + (y - 4) // 2) % 2 == 1:
                _put(im, x, y, mid)
    # 顶部 1px 受光带（成段）
    for x in range(5, 11):
        _put(im, x, 4, light)
    return im


# ── 7. 碳-碳复合材料：复用既有 16×16 编织纹预览贴图 ────────────────────
def make_carbon_carbon():
    return Image.open(CARBON_SRC).convert("RGBA")


# ── 8. 酚醛层压板：板面细织纹 + 左右叠层侧边 ────────────────────────────
def make_phenolic_laminate():
    edge = (27, 22, 18)
    face_d = (43, 34, 29)
    face_l = (58, 45, 36)
    side_d = (91, 70, 54)
    side_l = (155, 116, 80)
    im = _blank()
    _box(im, 2, 3, 13, 13, face_d)
    # 顶 / 底边暗线
    for x in range(2, 14):
        _put(im, x, 3, edge)
        _put(im, x, 13, edge)
    # 左右侧边 2px 宽，按 2 行交替叠层（成对连续）
    for i, y0 in enumerate(range(4, 13, 2)):
        y1 = min(y0 + 1, 12)
        col = side_d if i % 2 == 0 else side_l
        _box(im, 2, y0, 3, y1, col)
        _box(im, 12, y0, 13, y1, col)
    # 板面细织纹（2×2 棋盘）
    for y in range(4, 13):
        for x in range(4, 12):
            if ((x - 4) // 2 + (y - 4) // 2) % 2 == 1:
                _put(im, x, y, face_l)
    return im


# ── 9. 覆铜层压板：2026-12-30 按 Create 铁板式斜置带厚度板片重画 ──────────
# 原 4 色精确沿用：基板暗边/厚度暗面 #2b221d、左上铜暗边 #8a4f25、
# 铜箔主面 #b87333、受光带/斜面高光 #e0a064。
def make_copper_clad_laminate():
    return F.make_sheet(((43, 34, 29), (138, 79, 37), (43, 34, 29),
                         (184, 115, 51), (224, 160, 100), (224, 160, 100)))


# ── 10. 蚀刻电路板（裸板）：绿底 + 铜走线，无芯片无金触点 ────────────────
def make_etched_pcb():
    green_d = (34, 72, 48)
    green = (56, 110, 72)
    green_hi = (92, 156, 106)
    copper = (168, 116, 58)
    im = _blank()
    _box(im, 2, 3, 13, 13, green)
    _outline_plate(im, 2, 3, 13, 13, green_d)
    # 阻焊高光带（2×2 两处）
    _box(im, 4, 4, 5, 5, green_hi)
    _box(im, 10, 11, 11, 12, green_hi)
    # 铜走线：成段相连
    for x in range(4, 11):
        _put(im, x, 6, copper)
    for y in range(6, 10):
        _put(im, 10, y, copper)
    for x in range(5, 11):
        _put(im, x, 9, copper)
    _box(im, 4, 10, 5, 11, copper)
    _box(im, 11, 5, 12, 6, copper)
    return im


# ── 11. 石英谐振器：椭圆金属罐（HC-49）+ 2 根金脚 ───────────────────────
def make_quartz_resonator():
    dark = (118, 126, 134)
    mid = (172, 180, 188)
    hi = (222, 230, 238)
    gold = (220, 178, 84)
    im = _blank()
    rows = {3: (6, 9), 4: (4, 11), 5: (3, 12), 6: (3, 12),
            7: (3, 12), 8: (4, 11), 9: (5, 10), 10: (6, 9)}
    for y, (x0, x1) in rows.items():
        for x in range(x0, x1 + 1):
            is_edge = (x == x0 or x == x1 or y in (3, 10))
            _put(im, x, y, dark if is_edge else mid)
    # 银罐高光：2 列 × 3 行连续
    _box(im, 5, 5, 6, 7, hi)
    # 2 根金脚（2px 宽 × 3 行）
    _box(im, 5, 11, 6, 13, gold)
    _box(im, 9, 11, 10, 13, gold)
    return im


ITEMS = [
    ("coal_tar_pitch", make_coal_tar_pitch),
    ("pitch_fiber", make_pitch_fiber),
    ("stabilized_fiber", make_stabilized_fiber),
    ("carbon_fiber", make_carbon_fiber),
    ("carbon_fiber_prepreg", make_carbon_fiber_prepreg),
    ("cured_prepreg", make_cured_prepreg),
    ("carbon_carbon", make_carbon_carbon),
    ("phenolic_laminate", make_phenolic_laminate),
    ("copper_clad_laminate", make_copper_clad_laminate),
    ("etched_pcb", make_etched_pcb),
    ("quartz_resonator", make_quartz_resonator),
]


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


def rel_of(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def load_manifest():
    try:
        with open(MANIFEST, encoding="utf-8") as fp:
            return set(json.load(fp).get("files", []))
    except (OSError, ValueError):
        return set()


def write_manifest(produced):
    text = json.dumps({"generator": "gen_organic_items.py",
                       "files": sorted(produced)}, indent=2, ensure_ascii=False) + "\n"
    _write_if_changed(MANIFEST, text.encode("utf-8"))


def check_spec(item_id, im):
    m = L.metrics(im)
    px = im.load()
    max_ch = 0
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a >= 128:
                max_ch = max(max_ch, r, g, b)
    bad = []
    if not (3 <= m["unique"] <= 7):
        bad.append("用色=%d 不在 3..7" % m["unique"])
    if m["iso"] > 0.0664:
        bad.append("iso=%.4f 超限" % m["iso"])
    if max_ch > 238:
        bad.append("max_ch=%d > 238" % max_ch)
    if im.size != (16, 16):
        bad.append("尺寸 %r" % (im.size,))
    if bad:
        raise SystemExit("%s 不符规范: %s" % (item_id, "；".join(bad)))
    return m, max_ch


def main():
    os.makedirs(ITEM_TEX, exist_ok=True)
    os.makedirs(ITEM_MODEL, exist_ok=True)
    produced = set()
    old = load_manifest()
    import io
    for iid, fn in ITEMS:
        im = fn()
        assert im.size == (16, 16), iid
        m, max_ch = check_spec(iid, im)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        _write_if_changed(os.path.join(ITEM_TEX, iid + ".png"), buf.getvalue())
        write_model(iid)
        produced.add(rel_of(os.path.join(ITEM_TEX, iid + ".png")))
        produced.add(rel_of(os.path.join(ITEM_MODEL, iid + ".json")))
        print("  %-24s iso=%.4f 用色=%d 最大通道=%d"
              % (iid, m["iso"], m["unique"], max_ch))
    # 只清理上次本生成器产出、这次不再产出的
    removed = 0
    for rel in sorted(old - produced):
        if not rel.startswith(("src/main/resources/assets/unit_operations/textures/item/",
                               "src/main/resources/assets/unit_operations/models/item/")):
            continue
        p = os.path.join(ROOT, *rel.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            removed += 1
    write_manifest(produced)
    print("写入：%d 文件（相同内容跳过）" % _WRITES)
    print("OK -> %d 件（清理 %d）" % (len(ITEMS), removed))


if __name__ == "__main__":
    main()
