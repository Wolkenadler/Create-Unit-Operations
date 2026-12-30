#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电解精炼族物品贴图生成器（2026-10-03 起；2026-11-23 重置 6 件）
================================================

**物品（16×16，本轮唯一写口）—— 6 件同族重画：**
    - electrolytic_copper.png 电解铜（原版锭形 + 成对亮斑）
    - copper_cathode.png      铜种板（薄始极片 + 单吊杆）
    - copper_anode.png        阳极板（厚铜板 + 双吊耳 + 一道加强筋）
    - spent_anode.png         残极（窄板 + 单吊耳残根 + 两处蚀坑）
    - anode_slime.png         阳极泥（暗灰褐湿泥 + 成对金属颗粒）
    - graphite_electrode.png  石墨电极（深灰高棒 + 1px 暗边 + 一道结构线）
  口径：2~3 色 + 1px 同族暗边 + 一条结构线；16×16 透明背景；
       去厚黑框 / 近白 / 共用高光 / 随机白点；六件形状语义各不相同。

**流体（不在本轮写口）**
    copper_sulfate_solution_still/flow.png 的权威写口是
    `gen_fluids_v2.py --install`（2026-11-21 去花纹版）。
    🔴 本脚本默认 **不写流体**；只有显式 `--with-fluids` 才会按老逻辑覆盖，
       会把流体打回旧版 —— 除非明确要回滚，否则别加这个参数。
    `--items-only` 是默认行为的显式写法。

**备份 / 对照 / manifest**
    - 首次运行把**重置前**的 6 张旧图复制到 `预览/电解贴图/before/`
      （已存在则不覆盖，保留老工程原图作为对照基线）；
    - 生成 `预览/电解贴图/before-after-8x.png`（6 件 × 旧/新 8× 最近邻）；
    - `工具/.gen_electrolysis_assets.manifest.json` 记录 6 张 md5，
      第二次运行自动比对证明幂等。

**自检**（失败非零退出）：孤立像素率 ≤0.0664、近白 0、用色 3~8、
六张像素 md5 互不重复。

🔴 本脚本只写上述 6 张物品贴图（+ 显式 --with-fluids 时的 2 张流体）；
   不写模型 / 注册 / lang / tag / 配方。
🔴 铜系色板沿用老工程，保证电解族同族：
     A 描边 (42,18,8) / B 高光 (255,192,138) / C 体 (158,105,71)
     D 次亮 (224,160,96) / E 暗档 (114,71,49)
"""

import hashlib
import io
import json
import os
import shutil
import statistics
import sys
from collections import Counter

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ITEM_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                        "unit_operations", "textures", "item")
BLOCK_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                         "unit_operations", "textures", "block")

sys.path.insert(0, HERE)
import gen_fab_items as F  # noqa: E402  （2026-12-30 电极/精炼铜立体化模板）

# 电解族 6 件物品（顺序 = 对照图行序）
ITEMS = (
    "electrolytic_copper", "copper_cathode", "copper_anode",
    "spent_anode", "anode_slime", "graphite_electrode",
)
PREVIEW_DIR = os.path.join(ROOT, "预览", "电解贴图")
BEFORE_DIR = os.path.join(PREVIEW_DIR, "before")
BEFORE_AFTER = os.path.join(PREVIEW_DIR, "before-after-8x.png")
MANIFEST = os.path.join(HERE, ".gen_electrolysis_assets.manifest.json")

# ── 铜系色板（逐字抄老工程，只此一套，不与基岩合金的冷色板混） ─────────────
A_OUT = (42, 18, 8)        # 描边（同色系深档，非纯黑 —— §六 规矩 1）
B_HI = (255, 192, 138)     # 高光
C_BODY = (158, 105, 71)    # 体
D_MID = (224, 160, 96)     # 次亮 / 纯净高光
E_DARK = (114, 71, 49)     # 暗档

# ── 硫酸铜溶液色板（蓝，刻意避开冷却液的青绿，读作两种液体） ───────────────
CU_BASE = (47, 130, 200)       # 本体蓝
CU_LIGHT = (120, 195, 240)     # 亮档
CU_HILITE = (205, 238, 252)    # 高光（点睛，面积要小）
CU_DARK = (28, 82, 140)        # 暗档
CU_DEEP = (18, 52, 96)         # 最深

# ── 阳极泥：暗灰褐湿泥 + 少量金属颗粒（与铜系同族，但明显更脏更湿）─────────
S_OUT = (38, 34, 28)           # 湿泥暗边 / 底
S_BODY = (70, 63, 52)          # 泥体
S_MID = (92, 84, 68)           # 泥面中间调
S_METAL = (124, 116, 98)       # 金属颗粒（成对，不撒单点）

# ── 石墨电极：深灰石墨（冷中性灰，不掺铜色） ───────────────────────────────
G_OUT = (24, 24, 26)           # 1px 同族暗边
G_BODY = (58, 58, 62)          # 棒体
G_MID = (82, 82, 88)           # 结构线 / 顶面
G_LIGHT = (104, 104, 110)      # 少量受光面（非近白）


# =====================================================================
# 指标（与工具/gen_pools.py 同一定义：8 邻域无同色邻居）
# =====================================================================
def _iso_of(img, box=None):
    x0, y0, x1, y1 = box or (0, 0, img.size[0], img.size[1])
    px = img.load()
    tot = iso = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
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
                    if not (x0 <= nx < x1 and y0 <= ny < y1):
                        continue
                    p = px[nx, ny]
                    if p[3] >= 128 and p[:3] == (r, g, b):
                        same = True
                        break
                if same:
                    break
            if not same:
                iso += 1
    return iso / tot if tot else 0.0


def metrics(img, fluid=False):
    """整图（物品）或逐 16x16 帧（流体）算指标。"""
    if not fluid:
        px = img.load()
        cols = Counter()
        lums = []
        for y in range(img.size[1]):
            for x in range(img.size[0]):
                r, g, b, a = px[x, y]
                if a < 128:
                    continue
                cols[(r, g, b)] += 1
                lums.append((0.299 * r + 0.587 * g + 0.114 * b) / 255.0)
        dark = sum(1 for L in lums if L < 0.5) / len(lums) if lums else 0
        return {"iso": _iso_of(img), "unique": len(cols),
                "dark": round(dark, 4),
                "lum_med": round(statistics.median(lums), 3) if lums else 0}
    rates = [_iso_of(img, (0, f * 16, 16, f * 16 + 16))
             for f in range(img.size[1] // 16)]
    # 用色 / 暗占比按整条统计
    px = img.load()
    cols = Counter()
    lums = []
    for y in range(img.size[1]):
        for x in range(img.size[0]):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            cols[(r, g, b)] += 1
            lums.append((0.299 * r + 0.587 * g + 0.114 * b) / 255.0)
    dark = sum(1 for L in lums if L < 0.5) / len(lums) if lums else 0
    return {"iso_max": max(rates), "iso_mean": sum(rates) / len(rates),
            "unique": len(cols), "dark": round(dark, 4),
            "lum_med": round(statistics.median(lums), 3) if lums else 0}


# =====================================================================
# 物品贴图
# =====================================================================
def _blank():
    return Image.new("RGBA", (16, 16), (0, 0, 0, 0))


def _paint_rows(img, rows, pal=None):
    """rows: list[(y, x0, string)]，字符串里每格一个调色板键。

    默认铜系 A..E；阳极泥 / 石墨电极传入自己的 4 键色板（同样 1px 暗边）。
    """
    if pal is None:
        pal = {"A": A_OUT, "B": B_HI, "C": C_BODY, "D": D_MID, "E": E_DARK}
    for y, x0, s in rows:
        for i, ch in enumerate(s):
            if ch == ".":
                continue
            img.putpixel((x0 + i, y), pal[ch] + (255,))


def make_cathode():
    """铜种板：2026-12-30 电极类立体化——压延薄铜片 + 顶部单横吊杆
    （gen_fab_items.make_electrode('cathode')：E/D/S/M/F/H/W 7 色）。"""
    return F.make_electrode("cathode")


# 精炼铜（电解铜）6 阶铜系色板：原 5 色 + 插值端面 (136,88,60)
ELECTROLYTIC_COPPER_PALETTE = (
    (42, 18, 8), (114, 71, 49), (136, 88, 60),
    (158, 105, 71), (224, 160, 96), (238, 192, 138))


def make_electrolytic_copper():
    """精炼铜（电解铜）：2026-12-30 改用原版铁锭斜置 3D 长条
    gen_fab_items.make_vanilla_ingot（6 阶铜色，亮档 255→238）。"""
    return F.make_vanilla_ingot(ELECTROLYTIC_COPPER_PALETTE)


def make_anode():
    """阳极板：2026-12-30 立体化——铸铜厚电极板 + 双吊耳 + 铸造亮斑/麻点/凸筋
    （gen_fab_items.make_electrode('anode')）。"""
    return F.make_electrode("anode")


def make_spent_anode():
    """残极：2026-12-30 立体化——氧化暗铜 + 缺角缺口/残耳/蚀坑/氧化斑
    （gen_fab_items.make_electrode('spent')）。"""
    return F.make_electrode("spent")


def make_anode_slime():
    """阳极泥：2026-12-30 改用原版红石粉 88px 轮廓模板湿泥堆方案
    （原 5 色 #1e1a16/#26221c/#463f34/#5c5444/#7c7462 + 插值暗边 (24,20,17) 到 6 阶）。"""
    return F.make_redstone_powder(
        [(24, 20, 17), (30, 26, 22), (38, 34, 28),
         (70, 63, 52), (92, 84, 68), (124, 116, 98)], 1)


def make_graphite_electrode():
    """石墨电极：2026-12-30 立体化——哑光碳素电极块（顶部接线/螺纹端 +
    层状碳孔颗粒质感，gen_fab_items.make_electrode('graphite')，6 色）。"""
    return F.make_electrode("graphite")


# =====================================================================
# 流体贴图（16x512 = 32 帧）
# =====================================================================
FRAMES = 32


def _hash(a, b, c):
    """确定性整数哈希（非随机库）—— 保证每次生成逐字节一致。"""
    h = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791)
    h &= 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h


def make_fluid(flowing):
    """硫酸铜电解液：本体蓝 + 确定性有序斑驳 + 小面积高光。

    still：缓慢垂直漂移的短条；flow：横向波纹 + 更强流动感。
    🔴 斑驳一律 2px 成对（`_dash`），不产生孤立像素。
    """
    im = Image.new("RGBA", (16, FRAMES * 16), (0, 0, 0, 0))
    for f in range(FRAMES):
        oy = f * 16

        def px(x, y, c):
            if 0 <= x < 16 and 0 <= y < 16:
                im.putpixel((x, y + oy), c + (255,))

        # ① 本体
        for y in range(16):
            for x in range(16):
                px(x, y, CU_BASE)

        # ② 有序斑驳：暗点 + 亮点，2px 横条（确定性）
        for y in range(16):
            for x in range(0, 16, 1):
                h = _hash(x, y, f)
                if h % 23 == 0:                       # 暗斑（成对）
                    px(x, y, CU_DARK)
                    px(min(15, x + 1), y, CU_DARK)
                elif h % 31 == 0:                     # 亮斑（成对）
                    px(x, y, CU_LIGHT)
                    px(min(15, x + 1), y, CU_LIGHT)
                elif h % 151 == 0:                    # 极少数深档（成对，压稳暗部）
                    px(x, y, CU_DEEP)
                    px(min(15, x + 1), y, CU_DEEP)

        # ③ 高光点睛：小面积（每帧一处 2x1），随时间上移 —— 读作液面反光
        hx = 3 + (_hash(f, 7, 1) % 10)
        hy = (15 - (f * 2) % 16)
        px(hx, hy, CU_HILITE)
        px(min(15, hx + 1), hy, CU_HILITE)

        if flowing:
            # 流动贴图：横向明暗波纹（2px 高），相位随帧推进
            for y in range(16):
                if (y + f) % 5 == 0:
                    for x in range(16):
                        if (x + (f % 2)) % 3 != 0:
                            px(x, y, CU_LIGHT)
                elif (y + f + 2) % 7 == 0:
                    for x in range(16):
                        px(x, y, CU_DARK)
    return im


# =====================================================================
_WRITES = 0


def _write_bytes_if_changed(path, data):
    global _WRITES
    old = open(path, "rb").read() if os.path.isfile(path) else None
    if old == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fp:
        fp.write(data)
    _WRITES += 1
    return True


def _write_png_if_changed(img, path):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return _write_bytes_if_changed(path, buf.getvalue())


def _save(img, path, mcmeta=False):
    _write_png_if_changed(img, path)
    if mcmeta:
        _write_bytes_if_changed(
            path + ".mcmeta",
            '{\n  "animation": {\n    "frametime": 2\n  }\n}\n'.encode("utf-8"))


def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _near_white(img):
    """近白判据（与工程其余判据同口径）：L>0.85 且彩度<0.08。"""
    px = img.load()
    n = 0
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            L = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            chroma = (max(r, g, b) - min(r, g, b)) / 255.0
            if L > 0.85 and chroma < 0.08:
                n += 1
    return n


def _backup_once(item_id):
    """把**重置前**的旧图存到 预览/电解贴图/before/（已存在则不覆盖）。

    🔴 只备份一次：第二次及以后跑本脚本时 before/ 仍是老工程原图，
    对照图才一直有意义。要重建基线就手动删 before/ 再跑。
    """
    src = os.path.join(ITEM_DIR, item_id + ".png")
    dst = os.path.join(BEFORE_DIR, item_id + ".png")
    if os.path.exists(src) and not os.path.exists(dst):
        os.makedirs(BEFORE_DIR, exist_ok=True)
        shutil.copy2(src, dst)
        return True
    return False


def _before_after_sheet():
    """6 件 ×（旧/新）8× 最近邻对照图。"""
    scale = 8
    cell = 16 * scale
    gap = 12
    label_h = 12
    rows = len(ITEMS)
    W = 2 * cell + gap + 20
    H = rows * (cell + label_h) + (rows - 1) * gap + 20
    img = Image.new("RGBA", (W, H), (232, 232, 230, 255))
    draw = ImageDraw.Draw(img)
    try:
        from PIL import ImageFont
        font = ImageFont.load_default()
    except Exception:  # pragma: no cover
        font = None
    for i, item_id in enumerate(ITEMS):
        y = 10 + i * (cell + label_h + gap)
        for col, (label, src_dir) in enumerate((
                ("before", BEFORE_DIR), ("after", ITEM_DIR))):
            x = 10 + col * (cell + gap)
            path = os.path.join(src_dir, item_id + ".png")
            if os.path.exists(path):
                im = Image.open(path).convert("RGBA").resize(
                    (cell, cell), Image.NEAREST)
                img.paste(im, (x, y), im)
            if font is not None:
                draw.text((x, y + cell + 1), label + " " + item_id,
                          fill=(40, 40, 40, 255), font=font)
    _write_png_if_changed(img, BEFORE_AFTER)
    return BEFORE_AFTER


def _validate(items, problems):
    seen = {}
    for item_id, im in items.items():
        m = metrics(im)
        if im.size != (16, 16):
            problems.append("%s 尺寸 %s 不是 16×16" % (item_id, im.size))
        if _near_white(im):
            problems.append("%s 近白像素 %d" % (item_id, _near_white(im)))
        if m["iso"] > 0.0664:
            problems.append("%s 孤立像素率 %.4f > 0.0664"
                            % (item_id, m["iso"]))
        if not 3 <= m["unique"] <= 8:
            problems.append("%s 用色 %d（要求 3~8：2~3 色 + 暗边）"
                            % (item_id, m["unique"]))
        digest = hashlib.md5(im.tobytes()).hexdigest()
        if digest in seen:
            problems.append("%s 与 %s 像素完全相同（禁止互相复制）"
                            % (item_id, seen[digest]))
        seen[digest] = item_id


def main():
    os.makedirs(ITEM_DIR, exist_ok=True)
    os.makedirs(BLOCK_DIR, exist_ok=True)

    builders = {
        "electrolytic_copper": make_electrolytic_copper,
        "copper_cathode": make_cathode,
        "copper_anode": make_anode,
        "spent_anode": make_spent_anode,
        "anode_slime": make_anode_slime,
        "graphite_electrode": make_graphite_electrode,
    }
    items = {k: builders[k]() for k in ITEMS}

    problems = []
    _validate(items, problems)
    if problems:
        raise SystemExit("校验失败：\n  - " + "\n  - ".join(problems))

    backed = []
    for item_id in ITEMS:
        if _backup_once(item_id):
            backed.append(item_id)
    for item_id in ITEMS:
        _save(items[item_id], os.path.join(ITEM_DIR, item_id + ".png"))

    print("电解族 6 件物品贴图已重置（旧图备份 %d 件 -> %s）："
          % (len(backed), os.path.relpath(BEFORE_DIR, ROOT)))
    for item_id in ITEMS:
        m = metrics(items[item_id])
        print("  %-22s iso=%.4f 用色=%d 近白=%d 暗占比=%.3f 亮度中位=%.3f"
              % (item_id, m["iso"], m["unique"], _near_white(items[item_id]),
                 m["dark"], m["lum_med"]))

    # 流体：默认不写。权威写口是 gen_fluids_v2.py --install（11-21 去花纹版）。
    # --items-only 显式把关；即使同时给了 --with-fluids，也以 items-only 为准。
    items_only = "--items-only" in sys.argv
    if "--with-fluids" in sys.argv and not items_only:
        # 🔴 2026-12-29：液体 = 原版水换色 32 帧动画 + .mcmeta；唯一写口是
        #    gen_liquid_water_recolor.py。老逻辑（静态 16×16 + 删 .mcmeta）会
        #    破坏动画，已改为委托新写口。
        sys.path.insert(0, HERE)
        import gen_liquid_water_recolor as _recolor
        print("--with-fluids：委托 gen_liquid_water_recolor 写硫酸铜溶液（水换色 32 帧动画）")
        _recolor.write_liquid("copper_sulfate_solution", verbose=True)
    else:
        print("流体段：跳过（--items-only 默认；流体权威写口 = gen_fluids_v2.py）")

    sheet = _before_after_sheet()
    print("对照图 -> %s" % os.path.relpath(sheet, ROOT))

    hashes = {item_id: _md5(os.path.join(ITEM_DIR, item_id + ".png"))
              for item_id in ITEMS}
    old = None
    try:
        with open(MANIFEST, encoding="utf-8") as fp:
            old = json.load(fp).get("md5", {})
    except (OSError, ValueError):
        old = None
    if old is None:
        print("幂等：首次写 manifest（再跑一次可逐字节比对）")
    else:
        changed = [k for k in hashes if old.get(k) != hashes[k]]
        if changed:
            print("幂等：与上次不同 %d 个 -> %s" % (len(changed), ", ".join(changed)))
        else:
            print("幂等：与上次 manifest 的 %d 个 md5 逐字节一致" % len(hashes))
    manifest = {"generator": "gen_electrolysis_assets.py",
                "scope": "6 件电解族物品；流体不写（gen_fluids_v2 权威）",
                "md5": hashes}
    _write_bytes_if_changed(
        MANIFEST,
        (json.dumps(manifest, indent=2, ensure_ascii=False,
                    sort_keys=True) + "\n").encode("utf-8"))
    print("写入：%d 文件（相同内容跳过）" % _WRITES)
    for item_id in ITEMS:
        print("  %s  %s" % (hashes[item_id], item_id))


if __name__ == "__main__":
    main()
