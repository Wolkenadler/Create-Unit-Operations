#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/blockbench/check_bbmodel.py —— Blockbench 源 / 导出 Java 模型 JSON 的只读体检
================================================================================

只读：不写任何源文件、贴图或 src/；没有 --fix。

两种输入（按扩展名自动识别）：
  * .bbmodel：Blockbench 工程源。查 Java Block/Item 格式、resolution、elements
    （from/to、单轴旋转、面与 UV、贴图索引）、贴图内嵌 PNG；默认还查是否放在
    规范源目录、是否用了 uob_ 独立前缀、贴图 folder/namespace/外置 PNG。
  * .json：Blockbench 导出的 Minecraft Java 方块/物品模型。查 textures / elements /
    faces/uv（恒 0..16）/旋转/贴图引用（含父模型链）/贴图文件是否存在，
    以及模型名和贴图是否撞生成器保护区。

写盘/覆盖规则（与 SKILL.md 一致）：
  * 新独立资产统一 uob_<subject>[_<part>]；生成器资产（v5s_/v5k_/
    machine_console*/console_term*、.gen_*manifest.json 里的路径等）不手改。
  * 旧 工具/bbmodel/<chemistry|...>/ 是历史/生成产物，只读参考，只给 warning。

退出码：0 = 无 error（可有 warning）；1 = 至少一个 error；2 = 用法/路径错误。

用法：
    python 工具/blockbench/check_bbmodel.py --help
    python 工具/blockbench/check_bbmodel.py --check-target uob_example
    python 工具/blockbench/check_bbmodel.py 工具/bbmodel/source/uob_example/uob_example.bbmodel
    python 工具/blockbench/check_bbmodel.py 工具/blockbench/out/uob_example
    python 工具/blockbench/check_bbmodel.py --strict-bb 工具/bbmodel/gas_tank_v2/gas_tank_t4.bbmodel
    python 工具/blockbench/check_bbmodel.py --structure-only 工具/bbmodel/chemistry/chemistry_pool.bbmodel
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import re
import struct
import sys
from collections import OrderedDict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

NS = "unit_operations"
ASSETS_REL = Path("src/main/resources/assets") / NS
BBMODEL_REL = "工具/bbmodel/"
LEGACY_BB_DIRS = (
    "chemistry", "electrolysis", "gas_chamber", "gas_pipe", "gas_port",
    "gas_pump", "gas_tank_v2", "lithography", "machines", "separator",
)
RESERVED_PREFIXES = ("v5s_", "v5k_", "machine_console", "console_term")
FACES = ("north", "south", "east", "west", "up", "down")
ELEMENT_ANGLES = (-45.0, -22.5, 0.0, 22.5, 45.0)
FACE_ROTATIONS = (0, 90, 180, 270)
MC_MIN, MC_MAX = -16.0, 32.0
EPS = 1e-6
NAME_RE = re.compile(r"^uob_[a-z0-9_]+$")
RESOURCE_NS_RE = re.compile(r"^[a-z0-9_.-]+$")
RESOURCE_PATH_RE = re.compile(r"^[a-z0-9_./-]+$")
DEFAULT_ROOT = Path(__file__).resolve().parents[2]


class Report:
    def __init__(self, path: Path, root: Path, kind: str):
        self.path = path
        self.root = root
        self.kind = kind
        self.errors: list[tuple[str, str]] = []
        self.warnings: list[tuple[str, str]] = []
        self.notes: list[str] = []

    def error(self, code: str, msg: str) -> None:
        self.errors.append((code, msg))

    def warn(self, code: str, msg: str) -> None:
        self.warnings.append((code, msg))

    def note(self, msg: str) -> None:
        self.notes.append(msg)


def is_num(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def is_vec3(value) -> bool:
    return isinstance(value, list) and len(value) == 3 and all(is_num(v) for v in value)


def fmt_vec(value) -> str:
    return "[" + ", ".join("%g" % v for v in value) + "]"


def safe_rel(path: Path, root: Path):
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def png_dims(data: bytes):
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def version_tuple(text):
    try:
        return tuple(int(part) for part in str(text).split("."))
    except (TypeError, ValueError):
        return None


def resource_parts(ref: str, default_ns: str):
    if ":" in ref:
        ns, path = ref.split(":", 1)
    else:
        ns, path = default_ns, ref
    return ns, path


def load_manifest_paths(root: Path) -> set[str]:
    out: set[str] = set()
    tools = root / "工具"
    if not tools.is_dir():
        return out
    for path in sorted(tools.glob(".gen_*manifest.json")):
        try:
            doc = load_json(path)
        except (OSError, ValueError):
            continue
        files = doc.get("files") if isinstance(doc, dict) else None
        if not isinstance(files, list):
            continue
        for item in files:
            if not isinstance(item, str):
                continue
            norm = item.replace("\\", "/")
            while norm.startswith("./"):
                norm = norm[2:]
            # manifest 里多为工程根相对路径；统一成 assets/unit_operations 相对路径，
            # 与 target_paths()/textures/... 口径一致。
            for prefix in (
                "src/main/resources/assets/unit_operations/",
                "assets/unit_operations/",
            ):
                if norm.startswith(prefix):
                    norm = norm[len(prefix):]
                    break
            out.add(norm)
    return out


def target_paths(stem: str) -> list[str]:
    return [
        "models/block/%s.json" % stem,
        "models/item/%s.json" % stem,
        "textures/block/%s.png" % stem,
        "textures/item/%s.png" % stem,
        "blockstates/%s.json" % stem,
    ]


def existing_targets(stem: str, root: Path) -> list[str]:
    base = root / ASSETS_REL
    return [rel for rel in target_paths(stem) if (base / rel).is_file()]


def check_independent_name(report: Report, stem: str, root: Path, manifest: set[str]):
    """新独立资产命名/生成器保护区检查。"""
    if not stem.startswith("uob_"):
        report.error(
            "E_NAME_PREFIX",
            "'%s' 未使用独立资产前缀 uob_（新件须 uob_<subject>[_<part>]；"
            "v5s_/v5k_/machine_console*/console_term* 等归生成器）" % stem,
        )
    elif not NAME_RE.match(stem):
        report.error("E_NAME_CHARS", "'%s' 须只含小写字母/数字/下划线（uob_<subject>）" % stem)
    for prefix in RESERVED_PREFIXES:
        if stem.startswith(prefix):
            report.error(
                "E_RESERVED_NAME",
                "'%s' 撞生成器保留前缀 %s（由对应生成器管理，不手改/不新建同名）" % (stem, prefix),
            )
            break
    for rel in target_paths(stem):
        if rel in manifest:
            report.error(
                "E_GENERATOR_MANIFEST",
                "目标 %s 出现在 .gen_*manifest.json（生成器托管），禁止用 Blockbench 导出覆盖" % rel,
            )
    existing = existing_targets(stem, root)
    if existing:
        report.note("已存在同 id 生效文件（若为同一件 uob_ 资产则是更新，否则改名）：" + ", ".join(existing))


# --------------------------------------------------------------------------- #
# .bbmodel
# --------------------------------------------------------------------------- #

def classify_bb_source(path: Path, root: Path):
    """返回 (rel, legacy_dir, is_new_source)。"""
    rel = safe_rel(path, root)
    if rel is None:
        return None, None, False
    if not rel.startswith(BBMODEL_REL):
        return rel, None, False
    parts = rel[len(BBMODEL_REL):].split("/")
    if len(parts) >= 2 and parts[0] in LEGACY_BB_DIRS:
        return rel, parts[0], False
    if parts and parts[0] == "source":
        return rel, None, True
    return rel, None, False


def check_bbmodel(report: Report, path: Path, root: Path, manifest: set[str], args) -> None:
    try:
        data = load_json(path)
    except (OSError, ValueError) as exc:
        report.error("E_PARSE", "JSON 无法解析：%s" % str(exc).splitlines()[0])
        return
    if not isinstance(data, dict):
        report.error("E_JSON_ROOT", "顶层必须是 JSON 对象")
        return

    meta = data.get("meta")
    if not isinstance(meta, dict):
        report.error("E_META", "缺 meta 对象（无法确认是 Blockbench 工程）")
        meta = {}
    if meta.get("model_format") != "java_block":
        report.error(
            "E_MODEL_FORMAT",
            "meta.model_format=%r，不是 java_block（Java Block/Item）；本通道只接 Java Block/Item"
            % meta.get("model_format"),
        )
    fv = meta.get("format_version")
    if fv is not None:
        parsed = version_tuple(fv)
        if parsed and parsed > (5, 0):
            report.warn(
                "W_BB_FORMAT",
                "meta.format_version=%s 高于本机 Blockbench 5.2.1 的 5.0，可能打不开或丢字段" % fv,
            )

    rw = rh = None
    resolution = data.get("resolution")
    if (
        isinstance(resolution, dict)
        and is_num(resolution.get("width"))
        and is_num(resolution.get("height"))
        and resolution["width"] > 0
        and resolution["height"] > 0
    ):
        rw, rh = float(resolution["width"]), float(resolution["height"])
    else:
        report.error("E_RESOLUTION", "resolution 须有正数 width/height（UV 越界判据依赖它）")

    elements = data.get("elements")
    if not isinstance(elements, list):
        report.error("E_ELEMENTS", "缺 elements 数组")
        elements = []
    elif not elements:
        report.error("E_NO_ELEMENTS", "elements 为空，没有可导出的几何")

    textures = data.get("textures")
    if not isinstance(textures, list):
        report.error("E_TEXTURES", "缺 textures 数组")
        textures = []

    rel, legacy_dir, is_new_source = classify_bb_source(path, root)
    canonical_layout_ok = True
    if is_new_source:
        parts = rel[len(BBMODEL_REL):].split("/")
        if len(parts) != 3 or parts[2] != parts[1] + ".bbmodel":
            canonical_layout_ok = False
            report.error(
                "E_SOURCE_LAYOUT",
                "新源须为 工具/bbmodel/source/<id>/<id>.bbmodel（当前 %s）" % rel,
            )

    # ---------------- 所有权 / 命名（--structure-only 时跳过） ----------------
    if not args.structure_only:
        if legacy_dir:
            report.warn(
                "W_LEGACY_BB_DIR",
                '旧生成/历史目录 "%s/"（%s）：只读参考，不当作新手工源' % (legacy_dir, rel),
            )
            matches = existing_targets(path.stem, root)
            if matches:
                report.warn(
                    "W_LEGACY_NAME_IN_USE",
                    "同名生效资产存在（%s）：该名字可能归现行生成器，禁止拿旧 bbmodel 直接覆盖"
                    % ", ".join(matches),
                )
        elif is_new_source:
            check_independent_name(report, path.stem, root, manifest)
        else:
            report.warn(
                "W_NOT_CANONICAL_SOURCE",
                "不在 工具/bbmodel/source/<id>/<id>.bbmodel；只按结构/历史参考检查",
            )

    # ---------------- 贴图（内嵌 PNG / 引用 / 新源规则） ----------------
    for idx, tex in enumerate(textures):
        if not isinstance(tex, dict):
            report.error("E_TEXTURE_ENTRY", "textures[%d] 不是对象" % idx)
            continue
        tname = tex.get("name")
        label = tname if isinstance(tname, str) else "textures[%d]" % idx
        source = tex.get("source")
        if isinstance(source, str) and source.startswith("data:"):
            if not source.startswith("data:image/png"):
                report.error("E_TEXTURE_MIME", "贴图 %s 内嵌 source 不是 PNG" % label)
            else:
                try:
                    raw = base64.b64decode(source.split(",", 1)[1], validate=False)
                except Exception:
                    raw = b""
                if png_dims(raw) is None:
                    report.error("E_TEXTURE_PNG", "贴图 %s 内嵌 base64 不是有效 PNG" % label)
        else:
            candidates = []
            for key in ("path", "name"):
                val = tex.get(key)
                if isinstance(val, str) and val:
                    candidates.append(Path(val))
            found = False
            for cand in candidates:
                if cand.is_absolute():
                    if cand.is_file():
                        found = True
                        break
                elif (path.parent / cand).is_file() or (root / cand).is_file():
                    found = True
                    break
            if not found:
                report.error(
                    "E_TEXTURE_FILE",
                    "贴图 %s 未内嵌 source，且按 path/name 找不到外部 PNG" % label,
                )

        if is_new_source:
            name = tname if isinstance(tname, str) else ""
            if not re.match(r"^uob_[a-z0-9_]+\.png$", name):
                report.error(
                    "E_TEXTURE_NAME",
                    "新源贴图名须为 uob_<subject>[_<part>].png（当前 %r）" % name,
                )
            ns = tex.get("namespace")
            if ns != NS:
                report.error(
                    "E_TEXTURE_NAMESPACE",
                    "贴图 %s 的 Namespace 须为 %s（当前 %r）；否则导出引用会落到 minecraft: 或缺失"
                    % (label, NS, ns),
                )
            folder = tex.get("folder")
            if folder not in ("block", "item"):
                report.error(
                    "E_TEXTURE_FOLDER",
                    "贴图 %s 的 Folder 须为 block 或 item（当前 %r），否则导出引用没有目录" % (label, folder),
                )
            if name and folder in ("block", "item"):
                tex_target = "textures/%s/%s" % (folder, name)
                if tex_target in manifest:
                    report.error(
                        "E_GENERATOR_MANIFEST",
                        "贴图目标 %s 出现在 .gen_*manifest.json（生成器托管），不能作为新源贴图覆盖"
                        % tex_target,
                    )
            if name:
                stem = name[:-4] if name.lower().endswith(".png") else name
                found_png = False
                for cand in (
                    path.parent / (stem + ".png"),
                    path.parent / "textures" / (stem + ".png"),
                    path.parent / str(folder or "") / (stem + ".png"),
                ):
                    if cand.is_file():
                        found_png = True
                        break
                if not found_png:
                    report.error(
                        "E_SOURCE_PNG_MISSING",
                        "源目录须保留外置 PNG（%s.png，与 .bbmodel 同级或 textures/ 下）；"
                        "不能只靠 bbmodel 内嵌" % stem,
                    )

    # ---------------- elements ----------------
    exported_elements = []
    for idx, elem in enumerate(elements):
        if not isinstance(elem, dict):
            report.error("E_ELEMENT", "elements[%d] 不是对象" % idx)
            continue
        if elem.get("export") is False:
            continue  # Blockbench 明确不导出的参考盒
        exported_elements.append((idx, elem))
        name = elem.get("name") if isinstance(elem.get("name"), str) else ""
        tag = "elements[%d]%s" % (idx, (' "%s"' % name) if name else "")
        fr, to = elem.get("from"), elem.get("to")
        if not (is_vec3(fr) and is_vec3(to)):
            report.error("E_COORD_SHAPE", "%s: from/to 须为 3 个有限数字" % tag)
        else:
            if any(fr[k] > to[k] + EPS for k in range(3)):
                report.error("E_FROM_GT_TO", "%s: from=%s > to=%s" % (tag, fmt_vec(fr), fmt_vec(to)))
            if any(v < MC_MIN - EPS or v > MC_MAX + EPS for v in list(fr) + list(to)):
                msg = "%s: from=%s to=%s 超出单方块模型 [-16,32]（整台拼合只可参考，不能当单方块导出）" % (
                    tag, fmt_vec(fr), fmt_vec(to),
                )
                if args.strict_bb or is_new_source:
                    report.error("E_COORD_GAME_LIMIT", msg)
                else:
                    report.warn("W_COORD_GAME_LIMIT", msg)

        rotation = elem.get("rotation")
        if rotation is not None:
            if not isinstance(rotation, dict):
                report.error("E_ROTATION", "%s: rotation 须为对象" % tag)
            else:
                axis, angle, origin = rotation.get("axis"), rotation.get("angle"), rotation.get("origin")
                if axis not in ("x", "y", "z"):
                    report.error("E_ROTATION_AXIS", "%s: rotation.axis=%r 须为 x/y/z" % (tag, axis))
                if not (is_num(angle) and any(abs(float(angle) - a) < EPS for a in ELEMENT_ANGLES)):
                    report.error(
                        "E_ROTATION_ANGLE",
                        "%s: rotation.angle=%r 须为 -45/-22.5/0/22.5/45" % (tag, angle),
                    )
                if not is_vec3(origin):
                    report.error("E_ROTATION_ORIGIN", "%s: rotation.origin 须为 3 个数字" % tag)

        faces = elem.get("faces")
        if not isinstance(faces, dict):
            report.error("E_FACES", "%s: 缺 faces 对象" % tag)
            faces = {}
        active_faces = 0
        for fkey, face in faces.items():
            if fkey not in FACES:
                report.error("E_FACE_KEY", "%s: 非法面键 %r（只允许 6 个方向）" % (tag, fkey))
            if not isinstance(face, dict):
                report.error("E_FACE", "%s.%s: 面不是对象" % (tag, fkey))
                continue
            if face.get("enabled") is False:
                continue  # 明确禁用，不导出
            tref = face.get("texture")
            if tref is None:
                report.warn("W_FACE_NO_TEXTURE", "%s.%s: 无贴图；Blockbench 导出时会跳过该面" % (tag, fkey))
            else:
                active_faces += 1
                ok_ref = False
                if isinstance(tref, int) and not isinstance(tref, bool):
                    ok_ref = 0 <= tref < len(textures)
                elif isinstance(tref, str):
                    ok_ref = any(
                        isinstance(t, dict)
                        and tref in {str(t.get("uuid")), str(t.get("id")), str(t.get("name"))}
                        for t in textures
                    )
                if not ok_ref:
                    report.error(
                        "E_FACE_TEXTURE_INDEX",
                        "%s.%s: 贴图引用 %r 不在 textures 列表（共 %d 张）" % (tag, fkey, tref, len(textures)),
                    )
            uv = face.get("uv")
            if not (isinstance(uv, list) and len(uv) == 4 and all(is_num(v) for v in uv)):
                report.error("E_UV_SHAPE", "%s.%s: uv 须为 4 个有限数字（当前 %r）" % (tag, fkey, uv))
            elif rw is not None and rh is not None:
                u0, v0, u1, v1 = (float(v) for v in uv)
                if (
                    min(u0, u1) < -EPS or min(v0, v1) < -EPS
                    or max(u0, u1) > rw + EPS or max(v0, v1) > rh + EPS
                ):
                    report.error(
                        "E_UV_OOB",
                        "%s.%s: uv=%s 超出 resolution %gx%g" % (tag, fkey, fmt_vec(uv), rw, rh),
                    )
            frot = face.get("rotation")
            if frot is not None and frot not in FACE_ROTATIONS:
                report.error("E_FACE_ROTATION", "%s.%s: rotation=%r 须为 0/90/180/270" % (tag, fkey, frot))
            cull = face.get("cullface")
            if cull is not None and cull not in FACES:
                report.error("E_CULLFACE", "%s.%s: cullface=%r 不是 6 个方向之一" % (tag, fkey, cull))
        if active_faces == 0:
            msg = "%s: 无可用面（空 faces / 全禁用 / 无贴图），导出时会被跳过" % tag
            if args.strict_bb or is_new_source:
                report.error("E_ZERO_FACES", msg)
            else:
                report.warn("W_ZERO_FACES", msg)

    # ---------------- outliner：导出器只走 Outliner.root ----------------
    outliner = data.get("outliner")
    if not isinstance(outliner, list):
        report.error("E_OUTLINER", "缺 outliner 数组（Blockbench 导出只遍历 outliner）")
    else:
        listed: list[str] = []

        def walk(node):
            if isinstance(node, str):
                listed.append(node)
            elif isinstance(node, dict):
                children = node.get("children")
                if isinstance(children, list):
                    for child in children:
                        walk(child)
                elif isinstance(node.get("uuid"), str):
                    listed.append(node["uuid"])

        for node in outliner:
            walk(node)
        listed_set = set(listed)
        for idx, elem in exported_elements:
            name = elem.get("name") if isinstance(elem.get("name"), str) else ""
            tag = "elements[%d]%s" % (idx, (' "%s"' % name) if name else "")
            if elem.get("uuid") not in listed_set:
                msg = "%s: 不在 outliner 中，导出时不会出现" % tag
                if args.strict_bb or is_new_source:
                    report.error("E_NOT_IN_OUTLINER", msg)
                else:
                    report.warn("W_NOT_IN_OUTLINER", msg)


# --------------------------------------------------------------------------- #
# 导出/生效 Java 模型 JSON
# --------------------------------------------------------------------------- #

def parent_file_for(ref: str, root: Path):
    ns, path = resource_parts(ref, "minecraft")
    if ns != NS:
        return None
    return root / ASSETS_REL / "models" / (path + ".json")


def resolve_alias(value, texmap: dict):
    seen: set[str] = set()
    cur = value
    while isinstance(cur, str) and cur.startswith("#"):
        key = cur[1:]
        if key in seen or key not in texmap:
            return None
        seen.add(key)
        cur = texmap[key]
    return cur if isinstance(cur, str) else None


def load_parent_chain(path: Path, data: dict, root: Path, report: Report):
    """返回 (merged_textures, has_fuzzy_ancestor)。"""
    chain = [data]
    visited = {path.resolve()}
    current = data
    fuzzy = False
    for _ in range(32):
        pref = current.get("parent")
        if pref is None:
            break
        if not isinstance(pref, str):
            fuzzy = True
            break
        target = parent_file_for(pref, root)
        if target is None:
            # minecraft:block/block 只是结构/显示基座，不提供贴图变量；其余外部父模型
            # 可能提供 #变量（如 cube_all 的 #all），读不到时按"可能有父级兜底"降为警告。
            if pref not in ("block/block", "minecraft:block/block"):
                fuzzy = True
            break
        key = target.resolve()
        if key in visited:
            report.warn("W_PARENT_CYCLE", "父模型链成环：%s" % pref)
            fuzzy = True
            break
        if not target.is_file():
            report.warn("W_PARENT_MISSING", "工程内父模型不存在：%s（%s）" % (pref, safe_rel(target, root) or target))
            fuzzy = True
            break
        try:
            parent = load_json(target)
        except (OSError, ValueError):
            report.warn("W_PARENT_UNREADABLE", "父模型无法解析：%s" % pref)
            fuzzy = True
            break
        if not isinstance(parent, dict):
            fuzzy = True
            break
        visited.add(key)
        chain.append(parent)
        current = parent
    merged: dict = {}
    for model in reversed(chain):
        tex = model.get("textures")
        if isinstance(tex, dict):
            merged.update(tex)
    return merged, fuzzy


def check_export_texture_ref(
    report: Report, ref: str, model_dir: Path, root: Path, manifest: set[str],
    args, checked: set[str], label: str,
) -> None:
    """检查一个已解析（非 # 别名）的资源位置及其 PNG 是否存在。"""
    if not isinstance(ref, str) or not ref:
        report.error("E_TEXTURE_VALUE", "%s: 贴图引用不是非空字符串（%r）" % (label, ref))
        return
    if ":" not in ref:
        report.error(
            "E_TEXTURE_NO_NAMESPACE",
            "%s: 贴图引用 %r 缺命名空间；MC 会按 minecraft: 解析，导出应为 %s:block/<name>"
            % (label, ref, NS),
        )
        return
    ns, rpath = ref.split(":", 1)
    if not RESOURCE_NS_RE.match(ns) or not RESOURCE_PATH_RE.match(rpath) or ".." in rpath.split("/"):
        report.error("E_TEXTURE_PATH", "%s: 非法的资源位置 %r（只允许小写字母/数字/_.-/）" % (label, ref))
        return
    if ns != NS:
        return  # 外部命名空间（minecraft/create/...）无法在本仓库校验
    if ref in checked:
        return
    checked.add(ref)
    target_rel = "textures/%s.png" % rpath
    src_file = root / ASSETS_REL / target_rel
    base = Path(rpath).name
    stage_files = [
        model_dir / (base + ".png"),
        model_dir / "textures" / (base + ".png"),
    ]
    found_src = src_file.is_file()
    found_stage = any(cand.is_file() for cand in stage_files)
    if not found_src and not found_stage:
        report.error(
            "E_TEXTURE_MISSING",
            "%s: 找不到贴图 %s（既不在 %s，也不在 out 同级的 %s.png）"
            % (label, ref, safe_rel(src_file, root) or str(src_file), base),
        )
        return
    found_file = src_file if found_src else next(c for c in stage_files if c.is_file())
    head = found_file.read_bytes()[:24]
    if png_dims(head) is None:
        report.error("E_TEXTURE_PNG", "%s: %s 不是有效 PNG" % (label, safe_rel(found_file, root) or str(found_file)))
    if args.structure_only:
        return
    if not base.startswith("uob_"):
        if found_stage or not found_src:
            report.error(
                "E_TEXTURE_NAME",
                "%s: 新导出的贴图文件 %s.png 须以 uob_ 开头" % (label, base),
            )
        else:
            report.warn(
                "W_REF_NON_UOB_TEXTURE",
                "%s: 只读引用既有贴图 %s（非 uob_ 独立贴图；确保不修改/不覆盖它）" % (label, ref),
            )
    if found_src and target_rel in manifest:
        report.warn(
            "W_REF_GENERATOR_TEXTURE",
            "%s: 只读引用 .gen_*manifest.json 里的生成器贴图 %s（禁止手改）" % (label, target_rel),
        )


def check_json_model(report: Report, path: Path, root: Path, manifest: set[str], args) -> None:
    try:
        data = load_json(path)
    except (OSError, ValueError) as exc:
        report.error("E_PARSE", "JSON 无法解析：%s" % str(exc).splitlines()[0])
        return
    if not isinstance(data, dict):
        report.error("E_JSON_ROOT", "顶层必须是 JSON 对象")
        return

    stem = path.stem
    if not args.structure_only:
        check_independent_name(report, stem, root, manifest)

    textures = data.get("textures", {})
    if textures is None:
        textures = {}
    if not isinstance(textures, dict):
        report.error("E_TEXTURES_TYPE", "textures 须为对象")
        textures = {}

    parent = data.get("parent")
    if parent is not None and not isinstance(parent, str):
        report.error("E_PARENT_TYPE", "parent 须为字符串")

    merged, fuzzy_parent = load_parent_chain(path, data, root, report)
    checked_refs: set[str] = set()

    for key, value in textures.items():
        if not isinstance(key, str) or not isinstance(value, str):
            report.error("E_TEXTURE_VALUE", "textures[%r] 须为字符串" % key)
            continue
        ref = resolve_alias(value, merged)
        if ref is None or ref.startswith("#"):
            report.error("E_TEXTURE_ALIAS", "textures[%r]=%r 的 # 变量链无法解析" % (key, value))
            continue
        check_export_texture_ref(report, ref, path.parent, root, manifest, args, checked_refs, "textures[%r]" % key)

    elements = data.get("elements")
    has_parent = isinstance(parent, str) and bool(parent)
    has_loader = isinstance(data.get("loader"), str) and bool(data.get("loader"))
    if elements is not None and not isinstance(elements, list):
        report.error("E_ELEMENTS", "elements 须为数组")
        elements = None
    if not elements:
        if has_loader:
            report.note("NeoForge/自定义 loader 模型（%s）：非 Blockbench 直出通道，跳过 elements 检查" % data.get("loader"))
        elif isinstance(elements, list) and not elements and not has_parent and not has_loader:
            report.warn("W_NO_GEOMETRY", "elements 为空")
        elif not isinstance(elements, list):
            # 只有 textures（如 particle 贴图）的模型合法；不当作几何缺失报错
            report.note("无 elements（仅贴图/纯父级模型），跳过 elements 检查")
        return

    for idx, elem in enumerate(elements):
        if not isinstance(elem, dict):
            report.error("E_ELEMENT", "elements[%d] 不是对象" % idx)
            continue
        ename = elem.get("name") if isinstance(elem.get("name"), str) else ""
        tag = "elements[%d]%s" % (idx, (' "%s"' % ename) if ename else "")
        fr, to = elem.get("from"), elem.get("to")
        if not (is_vec3(fr) and is_vec3(to)):
            report.error("E_COORD_SHAPE", "%s: from/to 须为 3 个有限数字" % tag)
        else:
            if any(fr[k] > to[k] + EPS for k in range(3)):
                report.error("E_FROM_GT_TO", "%s: from=%s > to=%s" % (tag, fmt_vec(fr), fmt_vec(to)))
            if any(v < MC_MIN - EPS or v > MC_MAX + EPS for v in list(fr) + list(to)):
                report.error(
                    "E_COORD_OOB",
                    "%s: from=%s to=%s 超出 MC 单元素 [-16,32]（BlockElement.Deserializer 会拒整个模型）"
                    % (tag, fmt_vec(fr), fmt_vec(to)),
                )
        rotation = elem.get("rotation")
        if rotation is not None:
            if not isinstance(rotation, dict):
                report.error("E_ROTATION", "%s: rotation 须为对象" % tag)
            else:
                axis, angle, origin = rotation.get("axis"), rotation.get("angle"), rotation.get("origin")
                if axis not in ("x", "y", "z"):
                    report.error("E_ROTATION_AXIS", "%s: rotation.axis=%r 须为 x/y/z" % (tag, axis))
                if not (is_num(angle) and any(abs(float(angle) - a) < EPS for a in ELEMENT_ANGLES)):
                    report.error(
                        "E_ROTATION_ANGLE",
                        "%s: rotation.angle=%r 须为 -45/-22.5/0/22.5/45" % (tag, angle),
                    )
                if not is_vec3(origin):
                    report.error("E_ROTATION_ORIGIN", "%s: rotation.origin 须为 3 个数字" % tag)

        faces = elem.get("faces")
        if not isinstance(faces, dict) or not faces:
            report.error("E_ZERO_FACES", "%s: faces 为空/缺失（原版要求 1..6 个面，0 个整模型不加载）" % tag)
            continue
        if len(faces) > 6 or any(k not in FACES for k in faces):
            report.error(
                "E_FACE_KEY",
                "%s: 面键须是 north/south/east/west/up/down 的非空子集（当前 %s）" % (tag, sorted(faces)),
            )
        for fkey, face in faces.items():
            if not isinstance(face, dict):
                report.error("E_FACE", "%s.%s: 面不是对象" % (tag, fkey))
                continue
            uv = face.get("uv")
            if uv is None:
                report.warn("W_FACE_NO_UV", "%s.%s: 缺 uv（Blockbench 导出会写；显式检查更稳）" % (tag, fkey))
            elif not (isinstance(uv, list) and len(uv) == 4 and all(is_num(v) for v in uv)):
                report.error("E_UV_SHAPE", "%s.%s: uv 须为 4 个有限数字（当前 %r）" % (tag, fkey, uv))
            else:
                u0, v0, u1, v1 = (float(v) for v in uv)
                if min(u0, u1) < -EPS or min(v0, v1) < -EPS or max(u0, u1) > 16.0 + EPS or max(v0, v1) > 16.0 + EPS:
                    report.error(
                        "E_UV_OOB",
                        "%s.%s: uv=%s 越界（MC/工程口径恒 0..16，与贴图像素尺寸无关）"
                        % (tag, fkey, fmt_vec(uv)),
                    )
            frot = face.get("rotation")
            if frot is not None and frot not in FACE_ROTATIONS:
                report.error("E_FACE_ROTATION", "%s.%s: rotation=%r 须为 0/90/180/270" % (tag, fkey, frot))
            cull = face.get("cullface")
            if cull is not None and cull not in FACES:
                report.error("E_CULLFACE", "%s.%s: cullface=%r 不是 6 个方向之一" % (tag, fkey, cull))
            tint = face.get("tintindex")
            if tint is not None and not isinstance(tint, int):
                report.error("E_TINTINDEX", "%s.%s: tintindex=%r 须为整数" % (tag, fkey, tint))
            tref = face.get("texture")
            if not isinstance(tref, str):
                report.error("E_FACE_TEXTURE", "%s.%s: 缺 texture 字符串（当前 %r）" % (tag, fkey, tref))
            elif tref.startswith("#"):
                key = tref[1:]
                if key not in merged:
                    if fuzzy_parent:
                        report.warn(
                            "W_FACE_TEX_KEY_INHERITED",
                            "%s.%s: %s 不在本模型/已读父链 textures（父链读不到，可能由外部父模型提供）"
                            % (tag, fkey, tref),
                        )
                    else:
                        report.error(
                            "E_FACE_TEX_KEY",
                            "%s.%s: %s 不在 textures（无父模型可提供）" % (tag, fkey, tref),
                        )
                else:
                    ref = resolve_alias(tref, merged)
                    if ref is None:
                        report.error("E_FACE_TEX_ALIAS", "%s.%s: %s 的变量链无法解析" % (tag, fkey, tref))
                    else:
                        check_export_texture_ref(
                            report, ref, path.parent, root, manifest, args, checked_refs,
                            "%s.%s" % (tag, fkey),
                        )
            else:
                check_export_texture_ref(
                    report, tref, path.parent, root, manifest, args, checked_refs,
                    "%s.%s" % (tag, fkey),
                )


# --------------------------------------------------------------------------- #
# --check-target
# --------------------------------------------------------------------------- #

def check_target(root: Path, target: str, manifest: set[str]) -> int:
    report = Report(Path("target:%s" % target), root, "target")
    if not NAME_RE.match(target):
        report.error(
            "E_NAME_PREFIX",
            "建议 id 须匹配 ^uob_[a-z0-9_]+$（当前 %r）；新独立件统一 uob_<subject>[_<part>]，"
            "避免 v5s_/v5k_/machine_console*/console_term* 等生成器命名" % target,
        )
    else:
        check_independent_name(report, target, root, manifest)
    print("[%s] target:%s" % ("FAIL" if report.errors else "OK", target))
    for code, msg in report.errors:
        print("      ERROR %-24s %s" % (code, msg))
    for code, msg in report.warnings:
        print("      WARN  %-24s %s" % (code, msg))
    for msg in report.notes:
        print("      NOTE  %s" % msg)
    if not report.errors:
        print("      下一步：源放 工具/bbmodel/source/%s/%s.bbmodel（贴图 uob_*.png）；"
              "先做 HTML 预览并等用户确认，再导出/落位。" % (target, target))
        print("      生效落位候选：" + ", ".join(target_paths(target)))
    return 1 if report.errors else 0


# --------------------------------------------------------------------------- #
# 输出 / CLI
# --------------------------------------------------------------------------- #
def print_groups(items: list[tuple[str, str]], level: str, limit: int) -> None:
    groups: "OrderedDict[str, list[str]]" = OrderedDict()
    for code, msg in items:
        groups.setdefault(code, []).append(msg)
    for code, msgs in groups.items():
        print("      %-5s %-26s x%d" % (level, code, len(msgs)))
        for msg in msgs[:limit]:
            print("            - %s" % msg)
        if len(msgs) > limit:
            print("            ... 同类还有 %d 条" % (len(msgs) - limit))


def collect_files(inputs: list[str]):
    files: list[Path] = []
    missing: list[str] = []
    for raw in inputs:
        path = Path(raw)
        if path.is_dir():
            found = list(path.rglob("*.bbmodel")) + list(path.rglob("*.json"))
            files.extend(sorted(found, key=lambda p: p.as_posix()))
        elif path.is_file():
            files.append(path)
        else:
            missing.append(raw)
    unique, seen = [], set()
    for path in files:
        key = str(path.resolve()).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique, missing


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Blockbench .bbmodel 源 / 导出 Java 模型 JSON 的只读体检（不写文件、无自动修复）",
        epilog=(
            "示例：\n"
            "  python 工具/blockbench/check_bbmodel.py --check-target uob_example\n"
            "  python 工具/blockbench/check_bbmodel.py 工具/bbmodel/source/uob_example/uob_example.bbmodel\n"
            "  python 工具/blockbench/check_bbmodel.py 工具/blockbench/out/uob_example\n"
            "  python 工具/blockbench/check_bbmodel.py --structure-only 工具/bbmodel/chemistry\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="*", help=".bbmodel 或 Java 模型 .json 文件/目录（目录递归）")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="工法工程根目录（默认按脚本位置推断）")
    parser.add_argument("--structure-only", action="store_true", help="只查结构，不查 uob_ 命名/生成器保护区（审计旧资产用）")
    parser.add_argument("--strict-bb", action="store_true", help="把 .bbmodel 的超界/零面/不在 outliner 等警告升为 error")
    parser.add_argument("--check-target", metavar="ID", help="只检查一个拟用独立 id（不读文件）")
    parser.add_argument("--quiet", action="store_true", help="只打印有 error/warning 的文件与汇总")
    args = parser.parse_args(argv)

    root = Path(args.root)
    if not root.is_dir():
        print("[脚本错误] --root 不是目录：%s" % root)
        return 2
    manifest = load_manifest_paths(root)

    if args.check_target:
        return check_target(root, args.check_target, manifest)
    if not args.paths:
        parser.print_usage(sys.stdout)
        print("[脚本错误] 请给至少一个 .bbmodel/.json 路径、目录，或 --check-target ID")
        return 2

    files, missing = collect_files(args.paths)
    if missing:
        print("[脚本错误] 路径不存在：%s" % ", ".join(missing))
        return 2
    if not files:
        print("[脚本错误] 没找到 .bbmodel 或 .json 文件")
        return 2

    print("Blockbench 源/导出一致性体检（只读，不改任何文件）")
    bad_files = 0
    warned_files = 0
    total_errors = 0
    total_warnings = 0
    kinds = {"bbmodel": 0, "json": 0}
    for path in files:
        suffix = path.suffix.lower()
        kind = "bbmodel" if suffix == ".bbmodel" else "json"
        kinds[kind] += 1
        report = Report(path, root, kind)
        if kind == "bbmodel":
            check_bbmodel(report, path, root, manifest, args)
        else:
            check_json_model(report, path, root, manifest, args)
        rel = safe_rel(path, root) or str(path)
        total_errors += len(report.errors)
        total_warnings += len(report.warnings)
        if report.errors:
            bad_files += 1
        elif report.warnings:
            warned_files += 1
        if args.quiet and not report.errors and not report.warnings:
            continue
        status = "FAIL" if report.errors else ("WARN" if report.warnings else "OK")
        print("[%s] %s  (%s)" % (status, rel, kind))
        if report.errors:
            print_groups(report.errors, "ERROR", 8)
        if report.warnings:
            print_groups(report.warnings, "WARN", 3)
        if not args.quiet:
            for msg in report.notes:
                print("      note  %s" % msg)
    print(
        "汇总：文件 %d（bbmodel %d / json %d）；error %d，warning %d；"
        "FAIL 文件 %d，仅 WARN 文件 %d"
        % (len(files), kinds["bbmodel"], kinds["json"], total_errors, total_warnings, bad_files, warned_files)
    )
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main())
