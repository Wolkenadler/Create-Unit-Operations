#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/audit_palette_generations.py —— 「两代配色」遗留审计（只读，不改任何资产）
============================================================================

背景
----
本工程的美术底层逻辑 = **Create + 1970s**（记忆 `mc-unit-operations-art`）。
但工程里**实测存在两代执行**：

| 代 | 主色（生成器声明值 / 实测像素） | 状态 |
|---|---|---|
| **机床那一代（旧）** | 冷灰绿 `#656965` + 荧光亮橙 `#E75B12`（RAL 2004） | 🔴 `#E75B12` 已被判为"土"；机床本轮已换暖调 |
| **池子那一代（新 / 基准）** | 暖炭 `#26231F`/`#3A3631`/`#4A453E` + 暖钢 `#D8D2C2`/`#A8A292`/`#7C7768` + 低饱和烧橙 `#C4602A`/`#96481E` + 奶油 `#F2EEE3`/`#E6E1D3`/`#D5CFBE`/`#BDB6A3`/`#A29A86` | ✅ 新件默认跟这一代 |

本脚本**只审计、不修改**：把 `textures/{block,item}/` 下每一张贴图按
**锚点色命中** + **色温（mean R−B）** + **饱和度** 判代，并把
「哪张图 → 被哪个模型引用 → 被哪个方块引用」解析出来。

判据（都可注入即红）
----
* **J1 锚点命中**：贴图含旧锚点色（`#656965` / `#E75B12`，容差 `--tol`）⇒ 记 OLD。
* **J2 世代判定**：`legacy_score` / `warm_score` 面积占比对比 ⇒ `OLD` / `WARM` / `MIXED`。
* **J3 色温**：不透明像素的 `mean(R−B)`。旧代冷灰绿实测 ≈ +0；暖代明显 > 0。
  （这一个metric不依赖精确锚点，能抓住"被 anti-alias/shading 打散到每像素都不同"的旧灰。）

用法
----
    python 工具/audit_palette_generations.py                 # 扫 src/，打印审计表
    python 工具/audit_palette_generations.py --json out.json # 另存结构化结果
    python 工具/audit_palette_generations.py --root <dir>    # 扫另一棵树（注入自证用）
    python 工具/audit_palette_generations.py --tol 6         # 放宽锚点容差

退出码：**恒 0**（这是审计，不是门禁）—— 门禁型检查见
`工具/check_coolant_window.py`。无参数、参数错误、根目录不存在 ⇒ 退出码 2
（🔴 绝不写"无参数就静默 exit 0"的脚本，见 `mc-judge-fake-green-forms`）。
"""

import argparse
import json
import math
import os
import struct
import sys
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NS = "unit_operations"

DEF_ROOT = os.path.join(ROOT, "src", "main", "resources", "assets", NS)

# ── 锚点色板（值 = 生成器里**亲自声明**的常量，不是转述来的实测均值）────────────
# 旧（机床那一代）
OLD_ANCHORS = {
    "cold_grey_green #656965": (0x65, 0x69, 0x65),
    "bright_orange #E75B12": (0xE7, 0x5B, 0x12),
}
# 新（池子那一代 / 暖调 A）
WARM_CHAR = {"#4A453E": (0x4A, 0x45, 0x3E), "#3A3631": (0x3A, 0x36, 0x31),
             "#26231F": (0x26, 0x23, 0x1F)}
WARM_STEEL = {"#D8D2C2": (0xD8, 0xD2, 0xC2), "#A8A292": (0xA8, 0xA2, 0x92),
              "#7C7768": (0x7C, 0x77, 0x68)}
WARM_CREAM = {"#F2EEE3": (0xF2, 0xEE, 0xE3), "#E6E1D3": (0xE6, 0xE1, 0xD3),
              "#D5CFBE": (0xD5, 0xCF, 0xBE), "#BDB6A3": (0xBD, 0xB6, 0xA3),
              "#A29A86": (0xA2, 0x9A, 0x86)}
WARM_ANCHORS = {}
for _d in (WARM_CHAR, WARM_STEEL, WARM_CREAM):
    WARM_ANCHORS.update(_d)

# 「点缀色」面 —— 面积必须小（§六）。含旧荧光橙、烧橙、芥末黄、安全红、深烧橙。
ACCENT_ANCHORS = {
    "#E75B12(old bright)": (0xE7, 0x5B, 0x12),
    "#C4602A": (0xC4, 0x60, 0x2A),
    "#96481E": (0x96, 0x48, 0x1E),
    "#8E4A26": (0x8E, 0x4A, 0x26),
    "#C29B3C": (0xC2, 0x9B, 0x3C),
    "#A33B2A": (0xA3, 0x3B, 0x2A),
}


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def decode_png(path):
    """返回 [(r,g,b,a), ...] 行优先；只支持 8bit 非隔行（本工程全满足）。"""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if im.size[0] * im.size[1] > 4_000_000:
        raise ValueError("too big")
    return im.size, list(im.getdata())


def near(c, a, tol):
    return abs(c[0] - a[0]) <= tol and abs(c[1] - a[1]) <= tol and abs(c[2] - a[2]) <= tol


def hit_count(px, anchors, tol):
    n = 0
    for c in px:
        for a in anchors.values():
            if near(c, a, tol):
                n += 1
                break
    return n


def resolve_ref(ref, textures, seen=None):
    """把 '#var' 链解析到最终资源 id（'unit_operations:block/x'）。"""
    if seen is None:
        seen = set()
    if not isinstance(ref, str) or not ref.startswith("#"):
        return ref
    key = ref[1:]
    if key in seen:
        return None
    seen.add(key)
    return resolve_ref(textures.get(key), textures, seen)


def sampled_mask(root, tex, W, H, models):
    """模型真正采样到的 texel 掩码（UV 0..16 ⇒ 整幅，与像素尺寸无关）。

    返回 (mask:set[int], n_uv_faces, n_models)。没有任何带 elements 的模型引用它
    ⇒ 退化为"整幅"（mask=None 由调用方处理）。
    """
    mask = set()
    n_faces = 0
    n_used = 0
    for rel in models:
        path = os.path.join(root, "models", rel + ".json")
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as fh:
                d = json.load(fh)
        except (ValueError, OSError):
            continue
        textures = d.get("textures") or {}
        els = d.get("elements") or []
        if not els:
            continue
        n_used += 1
        for e in els:
            for fk, fv in (e.get("faces") or {}).items():
                if resolve_ref(fv.get("texture"), textures) != NS + ":" + tex:
                    continue
                uv = fv.get("uv")
                if not uv:
                    continue
                n_faces += 1
                x0 = max(0, min(W, int(math.floor(uv[0] / 16.0 * W))))
                x1 = max(0, min(W, int(math.ceil(uv[2] / 16.0 * W))))
                y0 = max(0, min(H, int(math.floor(uv[1] / 16.0 * H))))
                y1 = max(0, min(H, int(math.ceil(uv[3] / 16.0 * H))))
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        mask.add(y * W + x)
    if n_used == 0 or not mask:
        return None, n_faces, n_used
    return mask, n_faces, n_used


# ── 模型 / 方块 反向索引 ────────────────────────────────────────────────────
def build_ref_index(root):
    """返回 (tex_to_models, model_to_blocks)。tex = 'block/xxx' 形式。"""
    models_dir = os.path.join(root, "models")
    states_dir = os.path.join(root, "blockstates")
    tex_to_models = {}
    model_to_blocks = {}

    for sub in ("block", "item"):
        d = os.path.join(models_dir, sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".json"):
                continue
            rel = "%s/%s" % (sub, fn[:-5])
            try:
                with open(os.path.join(d, fn), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except (ValueError, OSError):
                continue
            for _k, v in (data.get("textures") or {}).items():
                if isinstance(v, str) and v.startswith(NS + ":"):
                    tex = v.split(":", 1)[1]
                    if tex.startswith("block/") or tex.startswith("item/"):
                        tex_to_models.setdefault(tex, set()).add(rel)

    if os.path.isdir(states_dir):
        for fn in sorted(os.listdir(states_dir)):
            if not fn.endswith(".json"):
                continue
            bname = fn[:-5]
            try:
                with open(os.path.join(states_dir, fn), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except (ValueError, OSError):
                continue
            refs = set()

            def eat(obj):
                if isinstance(obj, dict):
                    m = obj.get("model")
                    if isinstance(m, str) and m.startswith(NS + ":"):
                        refs.add(m.split(":", 1)[1])

            for v in (data.get("variants") or {}).values():
                if isinstance(v, list):
                    for e in v:
                        eat(e)
                else:
                    eat(v)
            for mp in (data.get("multipart") or []):
                ap = mp.get("apply") if isinstance(mp, dict) else None
                if isinstance(ap, list):
                    for e in ap:
                        eat(e)
                else:
                    eat(ap)
            for rel in refs:
                model_to_blocks.setdefault(rel, set()).add(bname)

    return tex_to_models, model_to_blocks


def blocks_for(tex, tex_to_models, model_to_blocks):
    out = set()
    for m in tex_to_models.get(tex, ()):
        out |= model_to_blocks.get(m, set())
    return sorted(out)


# ── 主流程 ──────────────────────────────────────────────────────────────────
def audit(root, tol, sampled=False):
    tex_to_models, model_to_blocks = build_ref_index(root)
    rows = []
    for sub in ("block", "item"):
        d = os.path.join(root, "textures", sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(".png"):
                continue
            path = os.path.join(d, fn)
            try:
                size, px = decode_png(path)
            except Exception as exc:                       # noqa: BLE001
                print("[警告] 跳过 %s：%s" % (path, exc))
                continue
            tex = "%s/%s" % (sub, fn[:-4])
            models = sorted(tex_to_models.get(tex, ()))
            blks = blocks_for(tex, tex_to_models, model_to_blocks)
            W, H = size
            mask, n_faces, n_used = sampled_mask(root, tex, W, H, models)

            # 🔴 「面积」口径 = **整幅 PNG 的不透明像素**。
            #    理由：这正是工程既有口径（`预览/机床换色A-线条/lines_metrics.py`
            #    算「A 基线点缀 0.62%」用的），只有同口径才能和那组数直接比。
            #    ⚠️ 池子那种 64x64 图集有整块留白 ⇒ 会把分母撑大；脚本另给
            #    `sampled_texels` 列（模型 UV 真正采到的 texel 数）供交叉判断。
            #    ⚠️ 该列**不含 vanilla parent 链**（`minecraft:block/...` 的下/侧
            #    面 UV 在客户端 jar 里），所以它偏小；只当提示用。
            op_all = [c for c in px if c[3] > 0]
            if sampled and mask:
                op = [c for i, c in enumerate(px) if c[3] > 0 and i in mask]
            else:
                op = op_all
            total = len(op) if op else 1           # 全透明图 ⇒ 分母取 1（各项都得 0）
            n_op = len(op)
            top = Counter(op).most_common(3)
            n_old = hit_count(op, OLD_ANCHORS, tol) if op else 0
            n_warm = hit_count(op, WARM_ANCHORS, tol) if op else 0
            n_accent = hit_count(op, ACCENT_ANCHORS, tol) if op else 0
            # 🔴 「点缀色面积」口径 = 工程既有口径（预览/机床换色A-线条/lines_metrics.py）：
            #   饱和像素 = max(RGB) - min(RGB) > 30；分母 = 不透明像素。
            #   A 基线 0.62% / 线条版 2.57% 都是这个口径，直接可比。
            SAT = 30
            n_sat_sheet = sum(1 for c in op_all if max(c[:3]) - min(c[:3]) > SAT)
            n_sat_samp = sum(1 for c in op if max(c[:3]) - min(c[:3]) > SAT)
            mean_rb = (sum(c[0] - c[2] for c in op) / n_op) if n_op else 0.0
            mean_sat = 0.0
            if n_op:
                for c in op:
                    hi, lo = max(c[:3]), min(c[:3])
                    mean_sat += 0.0 if hi == 0 else (hi - lo) / hi
                mean_sat /= n_op

            # 流体 sprite（`*_still` / `*_flow`）不适用「点缀色面积要小」那条
            # ——整张就是一个颜色，100% 饱和是构造使然。单列，不算进排名。
            is_fluid = fn[:-4].endswith("_still") or fn[:-4].endswith("_flow")
            kind = "FLUID" if is_fluid else ("BLOCK" if blks else
                                             ("ITEM" if sub == "item" else "OTHER"))
            if all(c[3] == 0 for c in px):
                verdict = "EMPTY(全透明)"
            elif n_old > 0 and n_old >= n_warm:
                verdict = "OLD"
            elif n_old > 0:
                verdict = "MIXED"
            elif n_warm > 0:
                verdict = "WARM"
            elif mean_rb >= 8.0:
                verdict = "WARM(色温)"
            elif mean_rb <= -8.0:
                verdict = "COLD(色温)"
            else:
                verdict = "NEUTRAL"

            rows.append({
                "tex": "%s/%s" % (sub, fn),
                "kind": kind,
                "size": "%dx%d" % size,
                "opaque": len(op_all),
                "sampled_texels": 0 if mask is None else len(mask),
                "opaque_sampled": n_op,
                "uv_faces": n_faces,
                "sampled_from_models": n_used,
                "top": [("#%02X%02X%02X" % c[:3], n, round(100.0 * n / total, 2))
                        for c, n in top],
                "old_px": n_old, "old_pct": round(100.0 * n_old / total, 3),
                "warm_px": n_warm, "warm_pct": round(100.0 * n_warm / total, 3),
                # 锚点口径的点缀（旧荧光橙/烧橙/芥末/安全红），采样区
                "anchor_accent_px": n_accent,
                "anchor_accent_pct": round(100.0 * n_accent / total, 3),
                # 工程既有口径的「饱和点缀」：整幅
                "accent_sheet_pct": round(100.0 * n_sat_sheet / len(op_all), 3) if op_all else 0.0,
                # 工程既有口径的「饱和点缀」：仅模型采样到的 texel
                "accent_sampled_pct": round(100.0 * n_sat_samp / n_op, 3) if n_op else 0.0,
                "mean_R_minus_B": round(mean_rb, 2),
                "mean_sat": round(mean_sat, 4),
                "verdict": verdict,
                "models": models,
                "blocks": blks,
            })
    return rows


def selftest():
    """🔴 注入自证：合成三张图，确认 J1（旧锚点命中）/ J2（世代判定）真会红。

    产物只落在 `预览/配色审计/_selftest/`（用后即删），**不碰 src/**。
    """
    import shutil
    from PIL import Image

    base = os.path.join(ROOT, "预览", "配色审计", "_selftest")
    shutil.rmtree(base, ignore_errors=True)
    root = os.path.join(base, "unit_operations")
    tb = os.path.join(root, "textures", "block")
    os.makedirs(tb)
    ok = True
    try:
        def make(fn, bg, patches):
            im = Image.new("RGBA", (16, 16), bg)
            for xy, c in patches:
                im.putpixel(xy, c)
            im.save(os.path.join(tb, fn))

        WARM = (0x74, 0x6F, 0x61, 255)                 # A 版暖钢灰
        make("case_warm.png", WARM, [])
        make("case_old.png", (0x65, 0x69, 0x65, 255), [])
        make("case_banned.png", WARM, [((0, 0), (0xE7, 0x5B, 0x12, 255))])

        rows = {r["tex"].split("/")[-1]: r for r in audit(root, 4)}

        exp = {"case_warm.png": "notOLD", "case_old.png": "OLD", "case_banned.png": "hit"}
        got = {
            "case_warm.png": "OLD" if rows["case_warm.png"]["verdict"] == "OLD" else "notOLD",
            "case_old.png": "OLD" if rows["case_old.png"]["verdict"] == "OLD" else "notOLD",
            "case_banned.png": "hit" if rows["case_banned.png"]["old_px"] > 0 else "miss",
        }
        for k in exp:
            good = exp[k] == got[k]
            ok &= good
            print("  %-18s 期望 %-6s 实得 %-6s  %s"
                  % (k, exp[k], got[k], "OK" if good else "★不符"))
        # 🔸 注意：`#656965` 的 R-B **恰好 = 0**（R=B=101, G=105）——它是**冷灰绿**
        #    （G 高一档），不是"偏蓝"。所以**抓它必须靠 J1 锚点**，R-B 只能证"不暖"。
        r_old = rows["case_old.png"]
        print("  case_old  旧锚%% = %.3f（应 >0）  R-B = %.2f（应 <8，即不暖）  G-R = %d（应 >0）"
              % (r_old["old_pct"], r_old["mean_R_minus_B"],
                 (0x69 - 0x65)))
        ok &= r_old["old_pct"] > 0
        ok &= r_old["mean_R_minus_B"] < 8.0
        ok &= rows["case_warm.png"]["old_px"] == 0
        ok &= rows["case_warm.png"]["mean_R_minus_B"] > 8.0
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return ok


def main():
    ap = argparse.ArgumentParser(description="两代配色遗留审计（只读）")
    ap.add_argument("--root", default=DEF_ROOT,
                    help="assets/unit_operations 目录（默认扫 src/）")
    ap.add_argument("--tol", type=int, default=4, help="锚点色容差（默认 4/255）")
    ap.add_argument("--json", default=None, help="把结果另存为 JSON")
    ap.add_argument("--only-legacy", action="store_true",
                    help="只打印 verdict=OLD 的行")
    ap.add_argument("--selftest", action="store_true",
                    help="注入自证：合成 3 张图确认判据真会红（不碰 src/）")
    ap.add_argument("--sampled", action="store_true",
                    help="面积分母改用**模型 UV 采到的 texel**（不含 vanilla parent 链；"
                         "池子那种 64x64 图集用这个才不被留白稀释）")
    args = ap.parse_args()

    if args.selftest:
        print("注入自证（临时目录，不碰 src/）：")
        good = selftest()
        print("[自证%s] J1/J2 都能被真实缺陷点亮。" % ("通过" if good else "★失败"))
        return 0 if good else 1

    if not os.path.isdir(args.root):
        print("[错误] 根目录不存在：%s" % args.root)
        return 2
    if not os.path.isdir(os.path.join(args.root, "textures")):
        print("[错误] %s 下没有 textures/ —— 这不是一个 assets 树" % args.root)
        return 2

    rows = audit(args.root, args.tol, args.sampled)

    print("两代配色审计 · 根 = %s · 容差 = ±%d/255" % (args.root, args.tol))
    print("旧锚点 = %s" % " / ".join(OLD_ANCHORS))
    print("新锚点 = %d 个（暖炭/暖钢/奶油）· 点缀锚点 = %d 个"
          % (len(WARM_ANCHORS), len(ACCENT_ANCHORS)))
    print("")
    print("面积口径 = **整幅 PNG 的不透明像素**（= 工程既有口径，可与 A 基线 0.62% 直接比）")
    print("「UV texel」列 = 模型 UV 显式采到的 texel 数（不含 vanilla parent 链，偏小，仅作提示）")
    print("")
    print("%-36s %-5s %-7s %8s %-10s %-18s %7s %7s %9s %7s %7s  %s"
          % ("贴图", "类", "尺寸", "UV texel", "判定", "主色(top1)", "旧锚%", "新锚%",
             "饱和%", "橙系%", "R-B", "引用它的方块"))
    print("-" * 190)

    for r in rows:
        if args.only_legacy and r["verdict"] != "OLD":
            continue
        t1 = r["top"][0] if r["top"] else ("-", 0, 0.0)
        main = "%s %.1f%%" % (t1[0], t1[2]) if r["top"] else "-"
        blocks = ",".join(r["blocks"][:3]) + ("…" if len(r["blocks"]) > 3 else "")
        print("%-36s %-5s %-7s %8d %-10s %-18s %7.3f %7.3f %9.3f %7.3f %7.2f  %s"
              % (r["tex"], r["kind"], r["size"], r["sampled_texels"],
                 r["verdict"], main,
                 r["old_pct"], r["warm_pct"],
                 r["accent_sheet_pct"], r["anchor_accent_pct"],
                 r["mean_R_minus_B"], blocks or "-"))

    # 汇总
    print("")
    tally = Counter(r["verdict"] for r in rows)
    print("判定汇总：%s" % dict(tally))
    for v in ("OLD", "MIXED", "NEUTRAL", "EMPTY(全透明)", "WARM"):
        hit = [r for r in rows if r["verdict"] == v]
        if not hit:
            continue
        print("  [%s] %d 张：%s" % (v, len(hit), ", ".join(r["tex"] for r in hit[:12])
                                    + (" …" if len(hit) > 12 else "")))

    # 点缀色面积 top
    print("")
    print("点缀色面积 top10（**方块贴图**；工程既有口径：饱和 px max-min>30 / 不透明 px，整幅）：")
    for r in sorted([x for x in rows if x["kind"] == "BLOCK"],
                    key=lambda x: -x["accent_sheet_pct"])[:10]:
        print("  %-36s 点缀 %6.3f%%  主色 %s" % (r["tex"], r["accent_sheet_pct"],
                                                 r["top"][0][0] if r["top"] else "-"))

    print("")
    print("按方块汇总的「整族」饱和点缀率（口径同 A 基线 0.62%：Σ饱和/Σ不透明，整幅）：")
    fam = {}
    for r in rows:
        if r["kind"] != "BLOCK":
            continue
        for b in r["blocks"] or ["(fluid/无方块)"]:
            acc = r["accent_sheet_pct"] / 100.0 * r["opaque"]
            d = fam.setdefault(b, [0.0, 0])
            d[0] += acc
            d[1] += r["opaque"]
    for b, (acc, op) in sorted(fam.items(), key=lambda kv: -(kv[1][0] / kv[1][1] if kv[1][1] else 0)):
        if op:
            print("  %-28s 点缀 %6.3f%%  (不透明 %d px)" % (b, 100.0 * acc / op, op))

    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=1)
        print("\n[写盘] %s" % os.path.abspath(args.json))
    return 0


if __name__ == "__main__":
    sys.exit(main())
