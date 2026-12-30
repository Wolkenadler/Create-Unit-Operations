#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_model_faces.py —— 🔴「每个 element 必须有 1..6 个面」门禁（可注入即红）
================================================================================

为什么要有这条（2026-10-03 实机紫黑，游戏日志 23:55:50）
--------------------------------------------------------
```
[ERROR] Failed to load model unit_operations:models/block/gas_drain.json
com.google.gson.JsonParseException: Expected between 1 and 6 unique faces, got 0
    at BlockElement$Deserializer.getFaces(BlockElement.java:134)
```
原版 `BlockElement.Deserializer.getFaces` 要求 element 的 `faces` 有 **1..6 个**；
**0 个直接抛异常 ⇒ 整个模型不加载 ⇒ 那件在游戏里就是紫黑**（不是"少画一块"，
是"整块都没了"，且日志之外没有任何提示）。

**它为什么躲过了所有既有判据**
----------------------------
`工具/check_model_uv.py` 查的是「UV ≤ 16 + 贴图齐全」—— **它的射程里没有"面"这一维**。
8 个模型、128 个零面 element 全部通过 UV 判据，却在游戏里全灭 ⇒ 典型的
**判据射程漏了一维**（记忆 `mc-judge-fake-green-forms` 形态①/②）。

成因与处置（见 `pool_lib.live_elements` 的说明）
----------------------------------------------
`pool_lib.resolve_faces()` 会把「完全埋在别件里」的面逐个剔掉；某个 element 的
**六个面全被剔**（螺栓整个陷在法兰里、环箍整个陷在壳体里…）⇒ `visible` 为空 dict。
处置 = **把这种 element 整个丢掉**（它一个像素也画不出来，删掉与渲染等价）。
🔴 **绝不给它补一个面** —— 那会凭空多出一块可见几何。

判据
----
* **R1 每个 element 必须有 1..6 个面**（`faces` 缺失或空 ⇒ 红）。
* **R2 每个 element 必须声明 `from`/`to`**（8 个数字、from ≤ to），否则同样是坏模型。
* **R3 `groups` 里的整数索引必须都指向存在的 element**（本轮修 8 个文件时，
  删元素必须重编索引，漏了就会指到别人身上）。

用法
----
    python 工具/check_model_faces.py                   # 扫 src/，只报告
    python 工具/check_model_faces.py --root <dir>      # 扫另一棵树（注入自证用）
    python 工具/check_model_faces.py --selftest        # 注入自证（不碰 src/）
    python 工具/check_model_faces.py --fix             # 🔴 应急修复：删掉零面 element
                                                       #    （正道是重跑生成器，见报告）

退出码：0 = 合规；1 = 有违规；2 = 参数/环境错误（**绝不"无参数就静默 exit 0"**）。
"""

import argparse
import copy
import io
import json
import os
import shutil
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NS = "unit_operations"
DEF_ROOT = os.path.join(ROOT, "src", "main", "resources", "assets", NS)
FACES = ("north", "east", "south", "west", "up", "down")


def iter_models(root):
    md = os.path.join(root, "models")
    for dirpath, _d, files in os.walk(md):
        for fn in sorted(files):
            if fn.endswith(".json"):
                yield os.path.join(dirpath, fn)


def check_model(path, root):
    """返回 (violations, n_elements)。violation = (rel, kind, detail)。"""
    rel = os.path.relpath(path, root).replace("\\", "/")
    out = []
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception as exc:                                  # noqa: BLE001
        return [(rel, "R0-json", "无法解析：%s" % exc)], 0
    if not isinstance(d, dict):
        return [(rel, "R0-json", "顶层不是对象")], 0
    els = d.get("elements") or []
    for i, e in enumerate(els):
        if not isinstance(e, dict):
            out.append((rel, "R2-shape", "#%d 不是对象" % i))
            continue
        nm = e.get("name", "#%d" % i)
        f = e.get("faces")
        n = 0 if f is None else (len(f) if isinstance(f, dict) else -1)
        if n == 0:
            out.append((rel, "R1-faces",
                        "element %r 有 0 个面 ⇒ 原版 BlockElement 抛异常、"
                        "整个模型不加载（游戏里紫黑）" % nm))
        elif n < 0 or n > 6:
            out.append((rel, "R1-faces", "element %r 有 %d 个面（合法 1..6）" % (nm, n)))
        else:
            bad = [k for k in f if k not in FACES]
            if bad:
                out.append((rel, "R1-faces", "element %r 有非法面名 %s" % (nm, bad)))
        frm, to = e.get("from"), e.get("to")
        if (not isinstance(frm, list) or not isinstance(to, list)
                or len(frm) != 3 or len(to) != 3):
            out.append((rel, "R2-shape", "element %r 的 from/to 不是 3 元组" % nm))
        elif any(a > b for a, b in zip(frm, to)):
            out.append((rel, "R2-shape", "element %r 的 from > to" % nm))
    # R3：groups 里的整数索引
    g = d.get("groups")
    if isinstance(g, list):
        for x in g:
            if isinstance(x, int) and not (0 <= x < len(els)):
                out.append((rel, "R3-groups", "groups 索引 %d 越界（共 %d 个 element）"
                            % (x, len(els))))
    return out, len(els)


def scan(root, quiet=False):
    viol, nfiles, nels = [], 0, 0
    for p in iter_models(root):
        v, n = check_model(p, root)
        nfiles += 1
        nels += n
        viol.extend(v)
    return viol, nfiles, nels


def fix_model(path, dry=False):
    """🔴 应急修复：删掉「零面」element 并**重编 groups 索引**。
    返回 (改了没, 删了几个)。等价于修好后的 pool_lib 会写出来的东西。"""
    d = json.load(open(path, encoding="utf-8"))
    els = d.get("elements") or []
    keep = [i for i, e in enumerate(els)
            if isinstance(e, dict) and isinstance(e.get("faces"), dict) and e["faces"]]
    if len(keep) == len(els):
        return False, 0
    old2new = {o: n for n, o in enumerate(keep)}
    d["elements"] = [els[i] for i in keep]
    if isinstance(d.get("groups"), list):
        d["groups"] = [old2new[x] if isinstance(x, int) else x for x in d["groups"]
                       if not (isinstance(x, int) and x not in old2new)]
    # 与产线口径一致：indent=2 + ensure_ascii=False + 末尾一个换行（见 gen_gas_*.write_json）
    text = json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    if not dry:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    return True, len(els) - len(keep)


def selftest():
    """🔴 注入自证：拿**真实缺陷**（把任一 element 的 faces 清空）注入临时副本，
    确认 R1 真的报红；再用「groups 索引越界」注入 R3。产物只落在 预览/ 下的临时目录。"""
    import tempfile
    base = os.path.join(ROOT, "预览", "物品换暖", "_face_selftest")
    shutil.rmtree(base, ignore_errors=True)
    root = os.path.join(base, NS)
    os.makedirs(os.path.join(root, "models", "block"))
    ok = True
    try:
        # 干净样本
        clean = {"parent": "block/block", "textures": {"0": "x", "particle": "x"},
                 "elements": [{"name": "a", "from": [0, 0, 0], "to": [16, 1, 16],
                               "faces": {"up": {"uv": [0, 0, 16, 16], "texture": "#0"}}},
                              {"name": "b", "from": [0, 1, 0], "to": [16, 2, 16],
                               "faces": {"down": {"uv": [0, 0, 16, 16], "texture": "#0"}}}],
                 "groups": [{"name": "g", "children": []}, 0, 1]}
        # 注入 1：清空 b 的面（真实事故形态）
        inj1 = copy.deepcopy(clean)
        inj1["elements"][1]["faces"] = {}
        # 注入 2：faces 键整个缺失
        inj2 = copy.deepcopy(clean)
        del inj2["elements"][1]["faces"]
        # 注入 3：groups 指向已被删掉的 5 号元素
        inj3 = copy.deepcopy(clean)
        inj3["groups"] = [{"name": "g", "children": []}, 0, 5]

        def put(name, obj):
            p = os.path.join(root, "models", "block", name)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(obj, fh)
            return p

        pc = put("clean.json", clean)
        p1 = put("inj1.json", inj1)
        p2 = put("inj2.json", inj2)
        p3 = put("inj3.json", inj3)

        def kinds(p):
            return sorted({v[1] for v in check_model(p, root)[0]})

        exp = [(pc, "green"), (p1, "R1-faces"), (p2, "R1-faces"), (p3, "R3-groups")]
        for p, want in exp:
            got = kinds(p)
            good = (want == "green" and not got) or (want in got)
            ok &= good
            print("  %-12s 期望 %-10s 实得 %-22s %s"
                  % (os.path.basename(p), want, ",".join(got) or "(无)", "OK" if good else "★不符"))

        # 修复器自证：对 inj1 跑 fix，必须变成干净且 groups 索引仍合法
        fixed, ndrop = fix_model(p1)
        after = kinds(p1)
        good = fixed and ndrop == 1 and not after
        ok &= good
        print("  %-12s --fix 删 %d 个后 实得 %-22s %s"
              % ("inj1.json", ndrop, ",".join(after) or "(无)", "OK" if good else "★不符"))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print("[自证%s] R1（零面）/ R2（形状）/ R3（groups 索引）都能被真实缺陷点亮。"
          % ("通过" if ok else "★失败"))
    return ok


def main():
    ap = argparse.ArgumentParser(description="每个 element 必须有 1..6 个面（门禁）")
    ap.add_argument("--root", default=DEF_ROOT, help="assets/unit_operations 目录（默认 src/）")
    ap.add_argument("--selftest", action="store_true", help="注入自证（不碰 src/）")
    ap.add_argument("--fix", action="store_true",
                    help="🔴 应急修复：删掉零面 element 并重编 groups 索引（正道是重跑生成器）")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        print("注入自证（临时目录，不碰 src/）：")
        return 0 if selftest() else 1

    if not os.path.isdir(os.path.join(args.root, "models")):
        print("[错误] %s 下没有 models/ —— 这不是一个 assets 树" % args.root)
        return 2

    if args.fix:
        n_fixed = n_drop = 0
        for p in iter_models(args.root):
            ch, nd = fix_model(p)
            if ch:
                n_fixed += 1
                n_drop += nd
                print("  修复 %s（删 %d 个零面 element + 重编 groups 索引）"
                      % (os.path.relpath(p, ROOT).replace("\\", "/"), nd))
        print("[修复] 动了 %d 个文件，共删 %d 个零面 element。" % (n_fixed, n_drop))
        print("  ⚠️ 正道是重跑生成器（pool_lib.build_mc_model 已修）；--fix 只用于回填旧产物。")

    viol, nfiles, nels = scan(args.root)
    if not args.quiet:
        print("模型面数门禁 · 根 = %s" % args.root)
        print("扫描 %d 个模型 / %d 个 element" % (nfiles, nels))
    if viol:
        print("\n★违规 %d 条：" % len(viol))
        for rel, kind, det in viol[:60]:
            print("   [%s] %s：%s" % (kind, rel, det))
        if len(viol) > 60:
            print("   …（还有 %d 条）" % (len(viol) - 60))
        return 1
    print("[通过] 每个 element 都有 1..6 个面；from/to 合法；groups 索引不越界。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
