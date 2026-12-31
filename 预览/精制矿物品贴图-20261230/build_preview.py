# -*- coding: utf-8 -*-
"""精制矿物品贴图重画预览 · 唯一构建脚本（独立预览目录）。

用法： python 预览/精制矿物品贴图-20261230/build_preview.py
只写本目录：candidates/ pending_optional/ current/ contact_sheet.png index.html design.md report.json
不读入/不调用 工具/gen_ore_samples.py 的 main；只读它的既有产物（预览/矿石-资产/item 与 src 对应贴图）作对照。
"""
import base64
import hashlib
import io
import json
import os
import shutil
import sys
import time
from datetime import datetime

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import art_define as AD          # noqa: E402
import sheet_build               # noqa: E402
import docs_build                # noqa: E402

SRC_ITEM_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "textures", "item")
SRC_MODEL_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "models", "item")
OLD_ITEM_DIR = os.path.join(ROOT, "预览", "矿石-资产", "item")
MANIFEST_PATH = os.path.join(ROOT, "预览", "矿石-资产", "manifest.json")
GEN_PATH = os.path.join(ROOT, "工具", "gen_ore_samples.py")
SELFTEST_PATH = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "dev", "UnitOperationsSelfTest.java")

CAND_DIR = os.path.join(HERE, "candidates")
PEND_DIR = os.path.join(HERE, "pending_optional")
CUR_DIR = os.path.join(HERE, "current")

POWDER_IDS = ["refined_fluorite", "refined_pyrite", "refined_borax", "refined_apatite"]
POWDER_ZH = {
    "refined_fluorite": "精制萤石", "refined_pyrite": "精制黄铁矿",
    "refined_borax": "精制硼砂", "refined_apatite": "精制磷灰石",
}
CURRENT_IDS = [it["id"] for it in AD.ITEMS]
PENDING_IDS = [it["id"] for it in AD.OPTIONAL_ITEMS]


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def md5_file(path):
    with open(path, "rb") as fp:
        return md5_bytes(fp.read())


def pixel_md5(im):
    return hashlib.md5(im.tobytes()).hexdigest()


def data_uri(b):
    return "data:image/png;base64," + base64.b64encode(b).decode("ascii")


def mtime_str(path):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.stat(path).st_mtime))


def load_png_rgba(path):
    with open(path, "rb") as fp:
        raw = fp.read()
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    return raw, im


def main():
    os.makedirs(CAND_DIR, exist_ok=True)
    os.makedirs(PEND_DIR, exist_ok=True)
    os.makedirs(CUR_DIR, exist_ok=True)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ── 1. 当前 6 件（只读旧预览 item，校验与 src 同字节）────────────────
    current = {}
    for iid in CURRENT_IDS:
        old_p = os.path.join(OLD_ITEM_DIR, iid + ".png")
        src_p = os.path.join(SRC_ITEM_DIR, iid + ".png")
        raw, im = load_png_rgba(old_p)
        src_raw = open(src_p, "rb").read()
        assert raw == src_raw, "src 与旧预览贴图不一致：%s" % iid
        with open(os.path.join(CUR_DIR, iid + ".png"), "wb") as fp:
            fp.write(raw)
        im_orig = im
        m = AD.img_metrics(im_orig)
        current[iid] = {
            "item": next(it for it in AD.ITEMS if it["id"] == iid),
            "file": "current/%s.png" % iid,
            "old_preview_file": "预览/矿石-资产/item/%s.png" % iid,
            "src_file": "src/main/resources/assets/unit_operations/textures/item/%s.png" % iid,
            "bytes_obj": raw,
            "md5": md5_bytes(raw),
            "md5_src": md5_bytes(src_raw),
            "src_equals_preview": raw == src_raw,
            "bytes": len(raw),
            "mtime": mtime_str(src_p),
            "mtime_preview": mtime_str(old_p),
            "im": im_orig,
            "metrics": m,
        }

    # ── 2. 4 件粉状（设计如此，保持不动；读作参考）──────────────────────
    powder = {}
    for iid in POWDER_IDS:
        old_p = os.path.join(OLD_ITEM_DIR, iid + ".png")
        src_p = os.path.join(SRC_ITEM_DIR, iid + ".png")
        raw, im = load_png_rgba(old_p)
        assert raw == open(src_p, "rb").read()
        powder[iid] = {
            "zh": POWDER_ZH[iid], "id": iid,
            "file": "预览/矿石-资产/item/%s.png" % iid,
            "src_file": "src/main/resources/assets/unit_operations/textures/item/%s.png" % iid,
            "bytes_obj": raw, "md5": md5_bytes(raw), "bytes": len(raw),
            "mtime": mtime_str(src_p), "im": im, "metrics": AD.img_metrics(im),
        }

    # ── 3. 主 6 件候选 A / B ─────────────────────────────────────────────
    candidates = {}
    for item in AD.ITEMS:
        iid = item["id"]
        entry = {"item": item}
        for style in ("A", "B"):
            im, changes = AD.make_candidate(iid, style)
            assert changes == [], "despeckle 不应再改像素：%s %s %r" % (iid, style, changes)
            m = AD.with_palette(AD.img_metrics(im), AD.PALETTES[iid])
            b = AD.png_bytes(im)
            out_p = os.path.join(CAND_DIR, "%s_%s.png" % (iid, style))
            with open(out_p, "wb") as fp:
                fp.write(b)
            label = "主推 A · 精矿块 + 伴粒" if style == "A" else "备选 B · 整块 / 层理"
            entry[style] = {
                "style": style, "label": label,
                "file": "candidates/%s_%s.png" % (iid, style),
                "bytes_obj": b, "md5": md5_bytes(b), "bytes": len(b),
                "md5_pixels": pixel_md5(im), "im": im, "metrics": m,
                "despeckle_changes": changes,
                "palette_hex": [AD.rgb_hex(c) for c in AD.PALETTES[iid]],
            }
        candidates[iid] = entry

    # ── 4. 待拍板示意（另 2 件同一旧模板）────────────────────────────────
    optional = {}
    for item in AD.OPTIONAL_ITEMS:
        iid = item["id"]
        old_p = os.path.join(OLD_ITEM_DIR, iid + ".png")
        src_p = os.path.join(SRC_ITEM_DIR, iid + ".png")
        raw, im = load_png_rgba(old_p)
        assert raw == open(src_p, "rb").read()
        cur_copy = os.path.join(PEND_DIR, "%s_current.png" % iid)
        with open(cur_copy, "wb") as fp:
            fp.write(raw)
        sim, changes = AD.make_optional(iid)
        assert changes == [], "despeckle 不应再改像素：%s %r" % (iid, changes)
        sm = AD.with_palette(AD.img_metrics(sim), AD.PALETTES[iid])
        sb = AD.png_bytes(sim)
        with open(os.path.join(PEND_DIR, "%s_A_sample.png" % iid), "wb") as fp:
            fp.write(sb)
        optional[iid] = {
            "item": item,
            "current": {
                "file": "pending_optional/%s_current.png" % iid,
                "old_preview_file": "预览/矿石-资产/item/%s.png" % iid,
                "src_file": "src/main/resources/assets/unit_operations/textures/item/%s.png" % iid,
                "bytes_obj": raw, "md5": md5_bytes(raw), "bytes": len(raw),
                "mtime": mtime_str(src_p), "im": im, "metrics": AD.img_metrics(im),
            },
            "sample_A": {
                "style": "A", "label": "待拍板示意 · A 风格样张（非默认候选）",
                "file": "pending_optional/%s_A_sample.png" % iid,
                "bytes_obj": sb, "md5": md5_bytes(sb), "bytes": len(sb),
                "md5_pixels": pixel_md5(sim), "im": sim, "metrics": sm,
                "despeckle_changes": changes,
                "palette_hex": [AD.rgb_hex(c) for c in AD.PALETTES[iid]],
            },
        }

    # ── 5. 自检（同口径；生成 report 用）────────────────────────────────
    existing_pixel_md5 = {}
    existing_files = sorted(f for f in os.listdir(OLD_ITEM_DIR) if f.endswith(".png"))
    for fn in existing_files:
        p = os.path.join(OLD_ITEM_DIR, fn)
        im = Image.open(p).convert("RGBA")
        existing_pixel_md5[fn] = pixel_md5(im)

    all_cand = []
    for iid in CURRENT_IDS:
        for style in ("A", "B"):
            all_cand.append((iid, style, candidates[iid][style]))
    all_opt = [(iid, "A_sample", optional[iid]["sample_A"]) for iid in PENDING_IDS]

    cand_checks = []
    seen_pix = {}
    dup_with_existing = []
    dup_among_new = []
    for group_name, lst in (("candidates", all_cand), ("pending_optional", all_opt)):
        for iid, style, ent in lst:
            m = ent["metrics"]
            ok_size = list(ent["im"].size) == [16, 16] and ent["im"].mode == "RGBA"
            ok_alpha = m["alpha_only_0_255"] and m["alpha_values"] == [0, 255]
            ok_corner = m["corners_transparent"]
            ok_nw = m["near_white"] == 0 and m["channel_ge_240"] == 0
            ok_iso = m["iso_pixels"] == 0
            ok_col = m["unique_colors"] >= 4 and m["unique_colors"] <= 8
            ok_max = m["max_channel"] <= 238
            if ent["md5_pixels"] in existing_pixel_md5.values():
                dup_with_existing.append("%s/%s" % (iid, style))
            if ent["md5_pixels"] in seen_pix:
                dup_among_new.append("%s/%s == %s" % (iid, style, seen_pix[ent["md5_pixels"]]))
            seen_pix[ent["md5_pixels"]] = "%s/%s" % (iid, style)
            cand_checks.append({
                "group": group_name, "id": iid, "style": style,
                "file": ent["file"],
                "size_16x16_rgba": ok_size, "alpha_only_0_255": ok_alpha,
                "corners_transparent": ok_corner, "near_white_0_and_lt240": ok_nw,
                "iso_0": ok_iso, "colors_4_to_8": ok_col, "max_channel_le_238": ok_max,
                "md5": ent["md5"], "md5_pixels": ent["md5_pixels"],
            })
    checks = {
        "all_candidates_ok": all(
            c["size_16x16_rgba"] and c["alpha_only_0_255"] and c["corners_transparent"]
            and c["near_white_0_and_lt240"] and c["iso_0"] and c["colors_4_to_8"] and c["max_channel_le_238"]
            for c in cand_checks),
        "candidate_count_main": len(all_cand),
        "candidate_count_pending_optional": len(all_opt),
        "main_items_with_A": sum(1 for iid in CURRENT_IDS if candidates[iid]["A"]["file"]),
        "main_items_with_B": sum(1 for iid in CURRENT_IDS if candidates[iid]["B"]["file"]),
        "duplicate_pixel_md5_with_existing_item_icons": dup_with_existing,
        "duplicate_pixel_md5_among_new": dup_among_new,
        "existing_item_icons_checked": len(existing_files),
        "src_equals_old_preview_for_current_6": all(current[i]["src_equals_preview"] for i in CURRENT_IDS),
        "candidate_metrics_rows": cand_checks,
    }
    assert checks["all_candidates_ok"], "候选自检失败"
    assert not dup_with_existing and not dup_among_new, "候选与既有物品贴图像素重复"

    # 旧 manifest 覆盖（只读）
    manifest = json.load(open(MANIFEST_PATH, encoding="utf-8"))
    manifest_md5 = manifest.get("md5", {})
    manifest_refined = {k: v for k, v in manifest_md5.items() if k.startswith("item/refined_") and k.endswith(".png")}
    manifest_counts = {
        "total": len(manifest_md5),
        "preview_item": sum(1 for k in manifest_md5 if k.startswith("item/")),
        "src_item_textures": sum(1 for k in manifest_md5 if k.startswith("src/") and "/textures/item/" in k),
        "src_block_textures": sum(1 for k in manifest_md5 if k.startswith("src/") and "/textures/block/" in k),
        "src_item_models": sum(1 for k in manifest_md5 if k.startswith("src/") and "/models/item/" in k),
        "src_refined_item_models": sum(1 for k in manifest_md5 if k.startswith("src/") and "/models/item/refined_" in k),
        "src_rare_item_models": sum(1 for k in manifest_md5 if k.startswith("src/") and "/models/item/" in k and "/refined_" not in k),
        "src_rare_block_json": sum(1 for k in manifest_md5 if k.startswith("src/") and any(x in k for x in ("/blockstates/", "/models/block/", "/loot_table/"))),
        "preview_files_without_item": sum(1 for k in manifest_md5 if not k.startswith("src/") and not k.startswith("item/")),
        "manifest_tracks_manifest": any("manifest" in k for k in manifest_md5),
    }
    manifest_ok = all(
        manifest_md5.get("item/%s.png" % iid) == current[iid]["md5"] for iid in CURRENT_IDS
    ) and all(manifest_md5.get("item/%s.png" % iid) == powder[iid]["md5"] for iid in POWDER_IDS)

    # 生成器/自测只读确认
    gen_sha = md5_file(GEN_PATH)
    selftest_text = open(SELFTEST_PATH, encoding="utf-8").read()
    selftest_refs = [ln.strip() for ln in selftest_text.splitlines()
                     if ("12 张精制矿图标齐全" in ln or "12 个精制矿 item 模型齐全" in ln)]
    ref_assert_lines = []
    for ln_no, ln in enumerate(selftest_text.splitlines(), 1):
        if "12 张精制矿图标齐全" in ln or "12 个精制矿 item 模型齐全" in ln:
            ref_assert_lines.append({"line": ln_no, "text": ln.strip()})

    # ── 6. URI（HTML 内嵌，单文件离线）──────────────────────────────────
    uri = {}
    for iid in CURRENT_IDS:
        uri["cur_" + iid] = data_uri(current[iid]["bytes_obj"])
        uri["A_" + iid] = data_uri(candidates[iid]["A"]["bytes_obj"])
        uri["B_" + iid] = data_uri(candidates[iid]["B"]["bytes_obj"])
    for iid in PENDING_IDS:
        uri["cur_opt_" + iid] = data_uri(optional[iid]["current"]["bytes_obj"])
        uri["opt_" + iid] = data_uri(optional[iid]["sample_A"]["bytes_obj"])
    for iid in POWDER_IDS:
        uri["pow_" + iid] = data_uri(powder[iid]["bytes_obj"])

    # ── 7. 总览图 contact_sheet.png ─────────────────────────────────────
    sheet_path = os.path.join(HERE, "contact_sheet.png")
    sheet_stats = sheet_build.build_contact_sheet(current, candidates, optional, powder, sheet_path)
    with open(sheet_path, "rb") as fp:
        sheet_bytes = fp.read()
    uri["sheet"] = data_uri(sheet_bytes)

    data = {
        "generated_at": generated_at,
        "here": HERE,
        "root": ROOT,
        "current": current,
        "powder": powder,
        "candidates": candidates,
        "optional": optional,
        "checks": checks,
        "manifest_counts": manifest_counts,
        "manifest_ok": manifest_ok,
        "manifest_refined": manifest_refined,
        "gen_md5": gen_sha,
        "selftest_refs": ref_assert_lines,
        "sheet_stats": sheet_stats,
        "sheet_md5": md5_bytes(sheet_bytes),
        "sheet_bytes": len(sheet_bytes),
        "uri": uri,
    }

    # ── 8. design.md / report.json / index.html ─────────────────────────
    report = docs_build.build_report_json(data)
    with open(os.path.join(HERE, "report.json"), "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
        fp.write("\n")

    design_md = docs_build.build_design_md(data)
    with open(os.path.join(HERE, "design.md"), "w", encoding="utf-8") as fp:
        fp.write(design_md)

    html_text = docs_build.build_html(data)
    html_path = os.path.join(HERE, "index.html")
    with open(html_path, "w", encoding="utf-8") as fp:
        fp.write(html_text)

    print("生成完成：")
    print("  candidates:", len(os.listdir(CAND_DIR)), "个 PNG")
    print("  pending_optional:", len(os.listdir(PEND_DIR)), "个 PNG")
    print("  current:", len(os.listdir(CUR_DIR)), "个 PNG")
    print("  contact_sheet.png:", sheet_stats["size"], len(sheet_bytes), "bytes")
    print("  index.html:", len(html_text.encode("utf-8")), "bytes")
    print("  checks.all_candidates_ok =", checks["all_candidates_ok"],
          "| dup existing:", checks["duplicate_pixel_md5_with_existing_item_icons"],
          "| dup new:", checks["duplicate_pixel_md5_among_new"])
    print("  manifest_ok =", manifest_ok, "| manifest counts:", manifest_counts)


if __name__ == "__main__":
    main()
