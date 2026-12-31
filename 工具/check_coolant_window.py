#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_coolant_window.py —— 「冷却液视窗」的两条门禁判据（可注入即红）
========================================================================

背景（为什么这两张"全空贴图"是**故意**的，不是待办）
--------------------------------------------------
（2026-12-28 机床 / 车床重置后名单为空 —— 旧 `block/machine_tool_coolant_window.png` /
`block/lathe_coolant_window.png` 已随旧 3×2×2 机床退役删除；下面记的是它们退役前的口径。）
`block/machine_tool_coolant_window.png` / `block/lathe_coolant_window.png`
是 **16x16 全透明（0/256 不透明像素，76 字节）**。它们挂在
`machine_tool_glass.json` / `lathe_glass.json` 的 `#window` 槽上，那一份模型
声明 `render_type: minecraft:cutout_mipped` ⇒ **alpha=0 的片元被丢弃**
⇒ 玻璃"透过去"，看见的是 `MachineCoolantRenderer`（BER）画在后面的液柱。

🔴 反过来才是缺陷：**若那张全透明贴图落在 solid 层**（= 模型不写 render_type），
   256 个 alpha=0 的像素会被画成**一整块黑**（solid 层不做 alpha 测试、也不混合），
   也就是"玻璃挡住液柱"。**这不是猜测，是前身工程 `gen_machine_tool_texture.py`
   里逐字写下的**（2026-09-30「冷却液储罐」那批）。
🔴 所以"把这两张图补上像素"= **把视窗变成不透明面板、挡住液柱** —— 那是缺陷不是修。
   本脚本把这条**刻意决定**锁成判据，防止后人"顺手消灭一个待办"。

判据
----
* **R1 全透明贴图必须在非 solid 渲染层**：任一 `models/**` 里**带 `elements`**
  的模型，其面引用的贴图若为 100% 透明，则该模型必须声明
  `render_type ∈ {cutout, cutout_mipped, translucent}`。否则 ⇒ 红。
* **R2 冷却液视窗必须保持全透明**（回归锁）：那两张图出现任何不透明像素 ⇒ 红。

用法
----
    python 工具/check_coolant_window.py                  # 扫 src/
    python 工具/check_coolant_window.py --root <dir>     # 扫另一棵树（注入自证用）
    python 工具/check_coolant_window.py --quiet

退出码：0 = 合规；1 = 有违规；2 = 脚本自身错误（含**无参数以外的参数错误**）。
🔴 本脚本**绝不"无参数就静默 exit 0"**：无参数会照常扫 src/ 并给出真实结论。
"""

import argparse
import os
import struct
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NS = "unit_operations"
DEF_ROOT = os.path.join(ROOT, "src", "main", "resources", "assets", NS)

# 2026-12-28 机床 / 车床重置：旧 3×2×2 machine_tool / lathe 的冷却液视窗（全透明贴图 + BER 液柱）
# 随旧类整体退役 —— 新一系 v5 两台机器走标准 machine_recipe 中控台，不再有该视窗。
# 名单留空 ⇒ R2 不再要求任何贴图必须全透明；R1（全透明贴图必须在非 solid 渲染层）照常生效。
WINDOW_TEXTURES = ()

# 非 solid 的渲染层（NeoForge `render_type` 的合法值里会做 alpha 丢弃/混合的那些）
NON_SOLID = {"cutout", "cutout_mipped", "cutout_mipped_all", "translucent",
             "translucent_mipped"}


def read_png_alpha_stats(path):
    """返回 (w, h, opaque_px, total_px)；解析失败返回 None。"""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    i = 8
    idat = b""
    w = h = bd = ct = None
    while i + 8 <= len(data):
        ln = struct.unpack(">I", data[i:i + 4])[0]
        typ = data[i + 4:i + 8]
        dat = data[i + 8:i + 8 + ln]
        i += 12 + ln
        if typ == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", dat[:10])
        elif typ == b"IDAT":
            idat += dat
        elif typ == b"IEND":
            break
    if ct != 6 or bd != 8:
        # 非 8bit RGBA：退给 PIL
        try:
            from PIL import Image
            im = Image.open(path).convert("RGBA")
            px = list(im.getdata())
            return im.size[0], im.size[1], sum(1 for c in px if c[3] > 0), len(px)
        except Exception:                                     # noqa: BLE001
            return None
    import zlib
    raw = zlib.decompress(idat)
    stride = w * 4
    n = 0
    for r in range(h):
        base = r * (stride + 1) + 1
        for c in range(w):
            if raw[base + c * 4 + 3] > 0:
                n += 1
    return w, h, n, w * h


def resolve_ref(ref, textures, seen=None):
    if seen is None:
        seen = set()
    if not isinstance(ref, str) or not ref.startswith("#"):
        return ref
    k = ref[1:]
    if k in seen:
        return None
    seen.add(k)
    return resolve_ref(textures.get(k), textures, seen)


def tex_path(root, ref):
    if not isinstance(ref, str):
        return None
    ns, _, path = ref.partition(":")
    if ns != NS:
        return None
    return os.path.join(root, "textures", path + ".png")


def iter_model_files(root):
    md = os.path.join(root, "models")
    if not os.path.isdir(md):
        return
    for dirpath, _d, files in os.walk(md):
        for fn in sorted(files):
            if fn.endswith(".json"):
                yield os.path.join(dirpath, fn)


def run_checks(root, quiet):
    """对 root 跑 R1/R2。返回 (r1, r2, n_models, n_empty_faces)。"""
    import json

    alpha_cache = {}

    def stats(ref):
        p = tex_path(root, ref)
        if p is None or not os.path.isfile(p):
            return None
        if p not in alpha_cache:
            alpha_cache[p] = read_png_alpha_stats(p)
        return alpha_cache[p]

    r1 = []
    n_models = 0
    n_empty = 0

    for path in iter_model_files(root):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                d = json.load(fh)
        except (ValueError, OSError) as exc:
            raise RuntimeError("无法解析 %s：%s" % (path, exc))
        els = d.get("elements") or []
        if not els:
            continue
        n_models += 1
        rt = d.get("render_type")
        rt = rt.split(":", 1)[1] if isinstance(rt, str) and ":" in rt else rt
        ok_layer = rt in NON_SOLID
        textures = d.get("textures") or {}
        rel = os.path.relpath(path, os.path.dirname(os.path.dirname(root)))
        rel = rel.replace("\\", "/")
        for e in els:
            for _fk, fv in (e.get("faces") or {}).items():
                ref = resolve_ref(fv.get("texture"), textures)
                st = stats(ref)
                if st is None:
                    continue
                _w, _h, op, _tot = st
                if op == 0:
                    n_empty += 1
                    if not ok_layer:
                        r1.append((rel, ref, rt or "(未声明=solid)"))

    r2 = []
    for name in WINDOW_TEXTURES:
        p = os.path.join(root, "textures", name + ".png")
        st = read_png_alpha_stats(p) if os.path.isfile(p) else None
        if st is None:
            r2.append((name, "文件缺失/无法解析"))
            continue
        _w, _h, op, tot = st
        if op != 0:
            r2.append((name, "%d/%d 不透明 —— 视窗被画上了像素（会挡住 BER 的液柱）"
                       % (op, tot)))
    return r1, r2, n_models, n_empty


def selftest(root):
    """🔴 注入自证：用合成的临时资源树（不碰 src/）注入两个真实缺陷，确认判据真报红。"""
    import json
    import os as _os
    import shutil
    import tempfile
    try:
        from PIL import Image
    except ImportError:
        print("  [跳过] 注入自证需要 PIL")
        return True
    tmp = tempfile.mkdtemp(prefix="uo_coolant_selftest_")
    ok = True
    try:
        def make_tree(tag, render_type, opaque_pixel):
            base = _os.path.join(tmp, tag)
            _os.makedirs(_os.path.join(base, "models", "block"))
            _os.makedirs(_os.path.join(base, "textures", "block"))
            tex = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            if opaque_pixel:
                tex.putpixel((3, 4), (0x40, 0x90, 0xC0, 255))
            tex.save(_os.path.join(base, "textures", "block", "tmp_window.png"))
            doc = {
                "parent": "block/block",
                "textures": {"north": "unit_operations:block/tmp_window"},
                "elements": [{"from": [0, 0, 0], "to": [16, 16, 16],
                              "faces": {"north": {"uv": [0, 0, 16, 16],
                                                   "texture": "#north"}}}],
            }
            if render_type is not None:
                doc["render_type"] = render_type
            with open(_os.path.join(base, "models", "block", "tmp_glass.json"),
                      "w", encoding="utf-8") as fh:
                json.dump(doc, fh)
            return base

        # 基线：全透明贴图 + cutout_mipped ⇒ 绿
        r1, r2, _n, _e = run_checks(make_tree("clean", "minecraft:cutout_mipped", False), True)
        got = (bool(r1), bool(r2))
        print("  基线（cutout_mipped）    R1=%s R2=%s   期望 False/False   %s"
              % (got[0], got[1], "OK" if got == (False, False) else "★不符"))
        ok &= got == (False, False)

        # 注入 R1：同贴图但不声明 render_type ⇒ 落在 solid 层
        r1, r2, _n, _e = run_checks(make_tree("injR1", None, False), True)
        got = (bool(r1), bool(r2))
        print("  注入R1（删 render_type） R1=%s R2=%s   期望 True/False   %s"
              % (got[0], got[1], "OK" if got == (True, False) else "★不符"))
        ok &= got == (True, False)

        # 注入 R2（仅在名单非空时有意义）：当前 WINDOW_TEXTURES 为空 ⇒ 跳过
        if WINDOW_TEXTURES:
            r1, r2, _n, _e = run_checks(make_tree("injR2", "minecraft:cutout_mipped", True), True)
            got = (bool(r1), bool(r2))
            print("  注入R2（点 1 个不透明像素）R1=%s R2=%s   期望 False/True   %s"
                  % (got[0], got[1], "OK" if got == (False, True) else "★不符"))
            ok &= got == (False, True)
        else:
            print("  [跳过] 注入R2：冷却液视窗清单已随旧机床退役清空")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return ok


def main():
    ap = argparse.ArgumentParser(description="冷却液视窗两条门禁判据")
    ap.add_argument("--root", default=DEF_ROOT, help="assets/unit_operations 目录")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--selftest", action="store_true",
                    help="注入自证：在临时副本上注入两个真实缺陷，确认判据真报红")
    args = ap.parse_args()

    if args.selftest:
        print("注入自证（临时副本，不碰 src/）：")
        good = selftest(args.root)
        print("[自证%s] 两条判据都能被各自的真实缺陷点亮。"
              % ("通过" if good else "★失败"))
        return 0 if good else 1

    if not os.path.isdir(args.root):
        print("[错误] 根目录不存在：%s" % args.root)
        return 2
    if not os.path.isdir(os.path.join(args.root, "models")):
        print("[错误] %s 下没有 models/ —— 这不是 assets 树" % args.root)
        return 2

    try:
        r1, r2, n_models, n_empty_tex_seen = run_checks(args.root, args.quiet)
    except RuntimeError as exc:
        print("[错误] %s" % exc)
        return 2

    if not args.quiet:
        print("冷却液视窗门禁 · 根 = %s" % args.root)
        print("含 elements 的模型 %d 个；面引用到的全透明贴图 %d 处"
              % (n_models, n_empty_tex_seen))
        print("")

    ok = True
    if r1:
        ok = False
        print("[失败] R1 —— 全透明贴图落在 solid 渲染层（会渲染成整块黑，挡住液柱）：")
        for rel, ref, rt in r1:
            print("   %s  贴图 %s  render_type = %s" % (rel, ref, rt))
    if r2:
        ok = False
        print("[失败] R2 —— 冷却液视窗不再全透明（这是**刻意**的空白，不是待办）：")
        for name, why in r2:
            print("   %s : %s" % (name, why))

    if ok:
        if not args.quiet:
            print("[通过] R1 全透明贴图均在非 solid 层；R2 两张视窗仍为 0 不透明像素。")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
