#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工程铁律判据：模型 UV 越界 + 贴图缺失 检查
================================================

背景（为什么必须有这个脚本）
--------------------------------------------------
Minecraft 的方块/物品模型 UV 恒在 **0..16** 空间，渲染时由
`FaceBakery` 逐字执行 `sprite.getU(blockFaceUV.getU(i) / 16.0F)` 归一化。
**0..16 铺满整张贴图，与贴图实际像素尺寸（16x16 / 64x64 / 96x64 …）无关。**

所以：模型里 `faces.*.uv` 的任一分量 **> 16** 即为越界 —— 除以 16 后
采样点会落到贴图外（或采到旁边别的 sprite），游戏里表现为乱贴图/条纹。

历史事故：`chemistry_pool.json` / `electrolysis_pool.json` 曾把 64x64
贴图的**像素坐标（0..60）**直接写进 UV，无人拦截，导致池子贴图错乱。
本脚本就是那条"能注入即红"的判据。

检查项
--------------------------------------------------
1. **UV 越界**：任一 `faces.*.uv` 分量 > 16.0（16.0 本身合法）=> 失败
2. **贴图缺失**：模型 `textures` 引用的 `unit_operations:*` 贴图文件不存在 => 失败
   （外部命名空间如 minecraft/create 的资源无法校验，跳过）

用法
--------------------------------------------------
    python 工具/check_model_uv.py            # 扫全工程，有违规则退出码 1
    python 工具/check_model_uv.py --quiet    # 只打印违规

退出码：0 = 全部合规；1 = 有违规；2 = 脚本自身错误
"""

import json
import os
import sys
import struct

EPS = 1e-6
UV_LIMIT = 16.0
NAMESPACE = "unit_operations"

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELS_DIR = os.path.join(
    ROOT, "src", "main", "resources", "assets", NAMESPACE, "models"
)


def find_models(models_dir):
    out = []
    for dirpath, _dirnames, filenames in os.walk(models_dir):
        for fn in filenames:
            if fn.lower().endswith(".json"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def png_size(path):
    """读 PNG 的 IHDR 拿 (宽,高)，失败返回 None。"""
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return struct.unpack(">II", head[16:24])
    except OSError:
        return None


def resolve_texture_ref(ref, textures, seen=None):
    """把 '#var' 链解析到最终资源路径；非 # 开头直接返回。"""
    if seen is None:
        seen = set()
    if not isinstance(ref, str) or not ref.startswith("#"):
        return ref
    key = ref[1:]
    if key in seen:
        return None
    seen.add(key)
    nxt = textures.get(key)
    if nxt is None:
        return None
    return resolve_texture_ref(nxt, textures, seen)


def texture_file_for(ref, model_ns):
    """把纹理 id 映射到工程内文件路径；外部命名空间返回 None（不校验）。"""
    if ":" in ref:
        ns, path = ref.split(":", 1)
    else:
        ns, path = model_ns, ref
    if ns != NAMESPACE:
        return None  # 外部 mod 资源，无法校验
    return os.path.join(
        ROOT, "src", "main", "resources", "assets", ns, "textures", path + ".png"
    )


def model_namespace(path):
    """从路径 .../assets/<ns>/models/... 提取命名空间。"""
    norm = path.replace("\\", "/")
    marker = "/assets/"
    if marker in norm:
        rest = norm.split(marker, 1)[1]
        return rest.split("/", 1)[0]
    return NAMESPACE


def check_model(path):
    """返回 (max_uv, uv_violations, missing_textures, element_count, face_count,
    empty_face_elements)。

    🔴 第 6 项 `empty_face_elements` 是 2026-10-03 实机紫黑事故后补的（R4）。
    老代码 `for fkey, face in (elem.get("faces") or {}).items()` 对**一个面都没有**
    的 element **静默跳过** —— 于是 8 个模型、128 个零面 element **全部通过本判据**，
    而游戏里它们整件不加载（原版 `BlockElement.Deserializer.getFaces` 要求 1..6 个面，
    0 个直接抛 `Expected between 1 and 6 unique faces, got 0` ⇒ 紫黑）。
    ⇒ **判据射程漏了"面数"这一维**（记忆 `mc-judge-fake-green-forms` 形态②口径错）。
    详版见 `工具/check_model_faces.py`（可独立跑 + 注入自证）。
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    max_uv = None
    violations = []   # (element_name, face_key, uv_list)
    face_count = 0
    empty_face_elems = []   # R4：faces 为空/缺失的 element 名
    elements = data.get("elements") or []
    for idx, elem in enumerate(elements):
        ename = elem.get("name") or "#%d" % idx
        faces = elem.get("faces")
        if not isinstance(faces, dict) or not faces:
            empty_face_elems.append(ename)
        for fkey, face in (faces or {}).items():
            uv = face.get("uv")
            if not uv:
                continue
            face_count += 1
            m = max(uv)
            if max_uv is None or m > max_uv:
                max_uv = m
            if m > UV_LIMIT + EPS:
                violations.append((ename, fkey, list(uv)))

    missing = []
    model_ns = model_namespace(path)
    textures = data.get("textures") or {}
    for key, raw in textures.items():
        ref = resolve_texture_ref(raw, textures)
        if ref is None:
            continue
        target = texture_file_for(ref, model_ns)
        if target is None:
            continue
        if not os.path.isfile(target):
            missing.append((key, ref, target))

    return max_uv, violations, missing, len(elements), face_count, empty_face_elems


def main():
    quiet = "--quiet" in sys.argv
    if not os.path.isdir(MODELS_DIR):
        print("[错误] 找不到模型目录：%s" % MODELS_DIR)
        return 2

    files = find_models(MODELS_DIR)
    if not files:
        print("[错误] 未发现任何模型 JSON：%s" % MODELS_DIR)
        return 2

    uv_bad_files = []
    tex_bad_files = []
    face_bad_files = []
    max_seen = None

    if not quiet:
        print("模型 UV 扫描（上限 16.0）· R4 = 每个 element 必须有 1..6 个面：")
        print("%-46s %8s %6s %6s  %s" % ("文件", "maxUV", "元素", "面", "判定"))
        print("-" * 84)

    for path in files:
        try:
            max_uv, violations, missing, n_elems, n_faces, empty_el = check_model(path)
        except (ValueError, OSError) as exc:
            print("[错误] 无法解析 %s：%s" % (path, exc))
            return 2

        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        flag = "OK"
        if violations:
            flag = "★UV越界"
            uv_bad_files.append((rel, violations))
        if missing:
            flag = (flag + "+贴图缺失") if violations else "★贴图缺失"
            tex_bad_files.append((rel, missing))
        if empty_el:
            flag = "★零面element" if flag == "OK" else (flag + "+零面element")
            face_bad_files.append((rel, empty_el))

        if max_uv is not None:
            if max_seen is None or max_uv > max_seen[1]:
                max_seen = (rel, max_uv)

        if not quiet:
            shown = "%.4g" % max_uv if max_uv is not None else "-"
            print("%-46s %8s %6d %6d  %s" % (rel, shown, n_elems, n_faces, flag))

    print("")
    if max_seen:
        print("全工程最大 UV：%.4g（%s）" % (max_seen[1], max_seen[0]))

    ok = True
    if uv_bad_files:
        ok = False
        print("\n[失败] UV 越界（> %.1f），共 %d 个文件：" % (UV_LIMIT, len(uv_bad_files)))
        for rel, violations in uv_bad_files:
            print("  %s" % rel)
            for ename, fkey, uv in violations:
                print("     元素 %-16s 面 %-6s uv=%s" % (ename, fkey, uv))
    if tex_bad_files:
        ok = False
        print("\n[失败] 贴图文件缺失，共 %d 个文件：" % len(tex_bad_files))
        for rel, missing in tex_bad_files:
            print("  %s" % rel)
            for key, ref, target in missing:
                print("     贴图变量 %s -> %s（找不到 %s）" % (key, ref, target))
    if face_bad_files:
        ok = False
        print("\n[失败] R4 零面 element（原版要求 1..6 个面；0 个 ⇒ "
              "整个模型不加载、游戏里紫黑），共 %d 个文件：" % len(face_bad_files))
        for rel, empty_el in face_bad_files:
            print("  %s" % rel)
            print("     零面 element %d 个：%s" % (len(empty_el), ", ".join(empty_el[:8])
                                                + ("…" if len(empty_el) > 8 else "")))
        print("  ⇒ 处置见 工具/check_model_faces.py（删掉这些 element，**不要给它们补面**）")

    if ok:
        print("\n[通过] 全部 %d 个模型 UV ≤ %.1f、贴图齐全、且每个 element 都有 1..6 个面。"
              % (len(files), UV_LIMIT))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
