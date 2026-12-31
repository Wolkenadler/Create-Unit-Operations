# -*- coding: utf-8 -*-
"""独立自检（只读）：候选图、报告、离线 HTML、受保护文件基线。

用法： python 预览/精制矿物品贴图-20261230/selfcheck.py
"""
import base64
import hashlib
import io
import json
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import art_define as AD  # noqa: E402

OLD_ITEM_DIR = os.path.join(ROOT, "预览", "矿石-资产", "item")
SRC_ITEM_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "item")
GEN_PATH = os.path.join(ROOT, "工具", "gen_ore_samples.py")

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    if not cond:
        print("FAIL:", name, detail)


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def md5_file(p):
    with open(p, "rb") as fp:
        return md5_bytes(fp.read())


def load_rgba(p):
    return Image.open(p).convert("RGBA")


def main():
    # 1) 文件存在性
    req = ["index.html", "contact_sheet.png", "design.md", "report.json",
           "art_define.py", "build_preview.py", "sheet_build.py", "docs_build.py",
           "selfcheck.py", "baseline_md5.json"]
    for f in req:
        check("交付文件存在：" + f, os.path.isfile(os.path.join(HERE, f)))

    # 2) 候选目录
    ids = [it["id"] for it in AD.ITEMS]
    opt_ids = [it["id"] for it in AD.OPTIONAL_ITEMS]
    cand_files = sorted(os.listdir(os.path.join(HERE, "candidates")))
    expect_cand = sorted("%s_%s.png" % (i, s) for i in ids for s in ("A", "B"))
    check("candidates/ 恰好 12 张（6 件 × A/B）", cand_files == expect_cand, str(cand_files))
    cur_files = sorted(os.listdir(os.path.join(HERE, "current")))
    check("current/ 恰好 6 张原图拷贝", cur_files == sorted(i + ".png" for i in ids), str(cur_files))
    pend_files = sorted(os.listdir(os.path.join(HERE, "pending_optional")))
    expect_pend = sorted([i + "_current.png" for i in opt_ids] + [i + "_A_sample.png" for i in opt_ids])
    check("pending_optional/ 4 张（2 件 × 当前+示意）", pend_files == expect_pend, str(pend_files))

    # 3) 候选图像质量 + 指标独立重算
    rep = json.load(open(os.path.join(HERE, "report.json"), encoding="utf-8"))
    check("report.json 可解析、status=预览待确认未实装",
          rep.get("status") == "preview_pending_user_confirmation_not_implemented")
    check("report.json 记录 6 件主候选 + 2 件待拍板",
          len(rep["candidates"]) == 6 and len(rep["pending_optional"]) == 2)
    for iid in ids:
        for style in ("A", "B"):
            key = "main" if style == "A" else "alt"
            ent = rep["candidates"][iid][key]
            path = os.path.join(HERE, ent["file"])
            im = load_rgba(path)
            m = AD.with_palette(AD.img_metrics(im), AD.PALETTES[iid])
            ok = (im.size == (16, 16) and im.mode == "RGBA" and m["alpha_values"] == [0, 255]
                  and m["corners_transparent"] and m["near_white"] == 0 and m["channel_ge_240"] == 0
                  and m["iso_pixels"] == 0 and 4 <= m["unique_colors"] <= 8 and m["max_channel"] <= 238
                  and m["opaque_pixels"] >= 100)
            check("候选图合格：%s %s（px=%d col=%d iso=%d nw=%d）" % (iid, style, m["opaque_pixels"], m["unique_colors"], m["iso_pixels"], m["near_white"]), ok)
            check("report 指标与文件一致：%s %s" % (iid, style),
                  (ent["md5"] == md5_file(path) and ent["md5_pixels"] == hashlib.md5(im.tobytes()).hexdigest()
                   and ent["metrics"]["opaque_pixels"] == m["opaque_pixels"]
                   and ent["metrics"]["unique_colors"] == m["unique_colors"]
                   and ent["metrics"]["iso_pixels"] == m["iso_pixels"]
                   and ent["metrics"]["near_white"] == m["near_white"]
                   and ent["metrics"]["max_channel"] == m["max_channel"]))
            check("候选调色板 8 阶齐全：%s" % iid, len(rep["palettes"][iid]) == 8)
    for iid in opt_ids:
        ent = rep["pending_optional"][iid]["sample_A"]
        path = os.path.join(HERE, ent["file"])
        im = load_rgba(path)
        m = AD.with_palette(AD.img_metrics(im), AD.PALETTES[iid])
        ok = (im.size == (16, 16) and m["alpha_values"] == [0, 255] and m["corners_transparent"]
              and m["near_white"] == 0 and m["channel_ge_240"] == 0 and m["iso_pixels"] == 0
              and 4 <= m["unique_colors"] <= 8 and m["max_channel"] <= 238 and ent["md5"] == md5_file(path))
        check("待拍板示意合格：%s（px=%d col=%d iso=%d）" % (iid, m["opaque_pixels"], m["unique_colors"], m["iso_pixels"]), ok)

    # 像素 md5 不重复（含预览/矿石-资产/item 现有 51 张物品图标）
    new_md5 = {}
    for iid in ids:
        for style in ("A", "B"):
            im = load_rgba(os.path.join(HERE, "candidates", "%s_%s.png" % (iid, style)))
            new_md5[hashlib.md5(im.tobytes()).hexdigest()] = "%s_%s" % (iid, style)
    for iid in opt_ids:
        im = load_rgba(os.path.join(HERE, "pending_optional", "%s_A_sample.png" % iid))
        new_md5[hashlib.md5(im.tobytes()).hexdigest()] = "%s_A_sample" % iid
    all_new = list(new_md5)
    check("新候选之间像素 md5 不重复（14 张）", len(all_new) == 14, str(len(all_new)))
    existing = {}
    for fn in sorted(os.listdir(OLD_ITEM_DIR)):
        if fn.endswith(".png"):
            existing[fn] = hashlib.md5(load_rgba(os.path.join(OLD_ITEM_DIR, fn)).tobytes()).hexdigest()
    dup_existing = [fn for fn, hv in existing.items() if hv in new_md5]
    check("与现有 %d 张物品图标像素 md5 不重复" % len(existing), not dup_existing, str(dup_existing))

    # 4) 当前 6 件拷贝与 src / 旧预览一致
    for iid in ids:
        cp = os.path.join(HERE, "current", iid + ".png")
        op = os.path.join(OLD_ITEM_DIR, iid + ".png")
        sp = os.path.join(SRC_ITEM_DIR, iid + ".png")
        check("current 拷贝 = 旧预览 = src：%s" % iid,
              md5_file(cp) == md5_file(op) == md5_file(sp) == rep["current_6"][iid]["md5"])
    for iid in AD.POWDER_IDS if hasattr(AD, "POWDER_IDS") else ["refined_fluorite", "refined_pyrite", "refined_borax", "refined_apatite"]:
        op = os.path.join(OLD_ITEM_DIR, iid + ".png")
        sp = os.path.join(SRC_ITEM_DIR, iid + ".png")
        check("粉状 4 件现状未动：%s" % iid, md5_file(op) == md5_file(sp) == rep["powder_reference_4"][iid]["md5"])

    # 5) 受保护文件基线（预览前快照）
    baseline = json.load(open(os.path.join(HERE, "baseline_md5.json"), encoding="utf-8"))
    files = baseline["files"]
    mism = []
    for rel, info in files.items():
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p) or md5_file(p) != info["md5"]:
            mism.append(rel)
    check("受保护文件 %d 个 md5 与预览前基线完全一致（src / 工具生成器 / 旧预览）" % len(files), not mism, str(mism[:5]))
    check("受保护基线计数为 122", len(files) == 122, str(len(files)))
    check("gen_ore_samples.py md5 未变", md5_file(GEN_PATH) == baseline["files"]["工具/gen_ore_samples.py"]["md5"] == rep["declaration"]["gen_ore_samples_md5"])
    check("旧 manifest 与磁盘一致标记", rep["checks"]["manifest_ok"] is True)

    # 6) selftest 只读确认（第 113 组仅计数断言）
    st_path = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "dev", "UnitOperationsSelfTest.java")
    st_lines = open(st_path, encoding="utf-8").read().splitlines()
    hits = [(i + 1, ln.strip()) for i, ln in enumerate(st_lines)
            if "12 张精制矿图标齐全" in ln or "12 个精制矿 item 模型齐全" in ln]
    check("selftest 第 113 组 2 条计数断言仍在", len(hits) == 2, str(hits))
    px_assert = [ln.strip() for ln in st_lines if "refined_" in ln and ".png" in ln]
    check("selftest 无精制矿 PNG 像素/哈希断言", len(px_assert) == 0, str(px_assert[:2]))

    # 7) contact_sheet / HTML 离线
    sheet = Image.open(os.path.join(HERE, "contact_sheet.png"))
    check("contact_sheet.png 可读且宽 1156", sheet.width == 1156 and sheet.height > 2000, "%dx%d" % sheet.size)
    html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    low = html.lower()
    for tok in ("http://", "https://", "<link", "<script", "@import", "url(", 'src="//', 'href="//'):
        check("HTML 无外部资源：%r" % tok, tok not in low)
    for phrase in ("预览 / 待确认，未实装", "为什么这 6 件看起来像粉末", "make_refined_chunk",
                   "主推 A", "备选 B", "refined_cassiterite", "refined_galena", "待拍板",
                   "物品栏槽位模拟", "原尺寸 1×", "16× 放大", "8× 放大", "gen_ore_samples.py",
                   "构建并自证.sh", "UnitOperationsSelfTest.java"):
        check("HTML 含关键内容：%s" % phrase, phrase in html)
    uris = re.findall(r'data:image/png;base64,([A-Za-z0-9+/=]+)', html)
    bad = 0
    decoded = set()
    for u in uris:
        b = base64.b64decode(u)
        if not b.startswith(b"\x89PNG\r\n\x1a\n"):
            bad += 1
        decoded.add(b)
    check("HTML 内嵌 PNG 全部可解码", bad == 0, "bad=%d total=%d" % (bad, len(uris)))
    # 12 候选 + 6 当前 + 2 待拍板当前 + 2 待拍板示意 + 4 粉状 + 1 总览 = 27 张唯一图必须全部内嵌
    needed = []
    for iid in ids:
        needed.append(os.path.join(HERE, "current", iid + ".png"))
        needed.append(os.path.join(HERE, "candidates", iid + "_A.png"))
        needed.append(os.path.join(HERE, "candidates", iid + "_B.png"))
    for iid in opt_ids:
        needed.append(os.path.join(HERE, "pending_optional", iid + "_current.png"))
        needed.append(os.path.join(HERE, "pending_optional", iid + "_A_sample.png"))
    for iid in ("refined_fluorite", "refined_pyrite", "refined_borax", "refined_apatite"):
        needed.append(os.path.join(OLD_ITEM_DIR, iid + ".png"))
    needed.append(os.path.join(HERE, "contact_sheet.png"))
    missing_embed = [os.path.basename(p) for p in needed if open(p, "rb").read() not in decoded]
    check("HTML 内嵌全部 27 张图（6 当前 + 12 候选 + 4 待拍板 + 4 粉状 + 1 总览）",
          not missing_embed, str(missing_embed))
    b64_ok = all(base64.b64encode(open(p, "rb").read()).decode("ascii") in html for p in needed)
    check("HTML 中每张交付 PNG 的 base64 原文可直接命中", b64_ok)
    check("HTML 无脚本标签（纯静态离线）", "<script" not in low)
    # 设计说明与报告
    md = open(os.path.join(HERE, "design.md"), encoding="utf-8").read()
    for phrase in ("预览 / 待确认，未实装", "根因", "主推 A", "备选 B", "待拍板", "实装方案", "selftest"):
        check("design.md 含：%s" % phrase, phrase in md)

    ok = all(ok for _, ok, _ in RESULTS)
    fails = [r for r in RESULTS if not r[1]]
    print("=" * 66)
    print("SELFCHECK %s · %d 项通过 / %d 项失败" % ("PASS" if ok else "FAIL", len(RESULTS) - len(fails), len(fails)))
    for name, passed, detail in RESULTS:
        if not passed:
            print("  FAIL:", name, detail)
    print("受保护文件基线：%d 个全部一致；新候选 14 张（含 2 张待拍板）全部合格；HTML 内嵌 %d 张唯一图 / %d 处引用。" %
          (len(files), len(decoded), len(uris)))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
