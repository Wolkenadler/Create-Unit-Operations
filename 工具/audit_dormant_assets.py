#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
沉睡资产只读审计（2026-12-30）
================================================

用途
----
扫描 `src/main/resources/assets/unit_operations/` 与
`src/main/resources/data/unit_operations/`（并顺带检查 data/minecraft/tags、
data/c/tags、data/create/tags 里的 unit_operations 条目），找出**未被任何地方引用**的
沉睡/孤儿资产，按类别列出，并标注「受保护（并行 agent 在改域）/ 生成器产出 / 自测断言」等属性。

脚本**严格只读**：只读源码 / 资源 / git 元数据，不写任何文件，不删任何文件。
输出为纯文本，可重复运行（幂等）。

引用分析口径
------------
1. `blockstates/*.json`：
   - 文件名对应已注册方块 id（解析 java 注册面，复用 check_lang_keys.py 的解析器）；
   - variants / multipart 里的 `model` 值 → models/ 根模型。
2. `models/{block,item}/**/*.json`：
   - `parent` 链（`unit_operations:` 或裸 `block/...`/`item/...`）；
   - item model 根：已注册物品 id 对应的 `models/item/<id>.json`；
   - `overrides[].model`；
   - Java（**去注释、不含自测**）里直接出现的 `"block/xxx"` / `"item/xxx"` 模型 id；
   - **动态拼接**：
       * `<StationKind 方块 id>_motion`（`kind.blockId() + "_motion"`）；
       * Java 里带引号的字符串恰好等于模型文件名（`loc("sorting_table_deck")` 等）；
       * Java 里 `+ "_suffix"` 拼接后缀 + 已注册方块/物品 id 得到的模型。
   - `UnitOperationsSelfTest.java` 里断言存在（出现 `<name>.json`）的模型单独算
     **自测保留**（不算运行时引用）。
3. `textures/**`：
   - 被**可达模型**的 `textures` 值 / `faces[].texture` 直接引用；
   - Java 去注释源码里出现的路径、带引号的精确 stem、已知动态前缀（按 stem 匹配）；
   - 流体贴图（`*_still` / `*_flow`）按已注册流体自动视为引用；
   - 护甲贴图 `models/armor/<材质名>_layer_N.png`：`ArmorMaterial.Layer("...", "<材质名>")` 即视为引用。
   - 只被自测提到的贴图单独算 **自测保留（运行时未引用）**。
4. `data/unit_operations/loot_table/blocks/<id>.json`：id 必须在已注册方块里。
5. `data/unit_operations/recipe/*.json`：所有 `unit_operations:<id>` 字符串逐条核对
   方块 / 物品 / 流体 / 本地 tag；失效配方只报告，**不删**（配方 agent 处理）。
6. `tags`（data/unit_operations、data/minecraft、data/c、data/create）的 values、
   advancement 的 parent、worldgen 的 configured/placed/biome_modifier 交叉引用。
7. lang：只列出**明确可确认**无引用的键（保守原则：注册 id 命中、整键出现于
   Java / research_tree / 生成器、任一前缀是 Java 里的拼接前缀字面量、尾段作为
   引号字面量出现、或尾两段出现在 Java / research_tree / 生成器里都不报）。

用法
----
    python 工具/audit_dormant_assets.py            # 全量报告
    python 工具/audit_dormant_assets.py --quiet    # 只打统计 + 可清理候选
    python 工具/audit_dormant_assets.py --json     # 末尾附 JSON（机器可读）
Exit code: 0 正常（发现沉睡资产不等于脚本失败）。
"""

import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
RES_DATA = os.path.join(ROOT, "src", "main", "resources", "data")
GEN_DIR = os.path.join(ROOT, "工具")

sys.path.insert(0, HERE)
import check_lang_keys as clk  # noqa: E402


# ──────────────────────────────────────────────────────────────────────────
#  受保护域（并行 agent 在改 / 明确不动的类别）
# ──────────────────────────────────────────────────────────────────────────
PROTECTED = [
    (r"gas_smart_pipe", "气管 agent 在改"),
    (r"gas_pipe", "气管 agent 在改"),
    (r"gas_pump", "气体泵 agent 在改"),
    (r"battery", "电池 agent 在改"),
    (r"_still\.(png|mcmeta)$", "流体 agent 在改（_still）"),
    (r"_flow\.(png|mcmeta)$", "流体 agent 在改（_flow）"),
    (r"\.mcmeta$", "动画元数据，随贴图保留"),
    (r"bucket\.(json|png)$", "流体桶资产，流体 agent 在改"),
    (r"hv_connector", "连接器 agent 在改"),
    (r"uhv_connector", "连接器 agent 在改"),
    (r"connector", "连接器 agent 在改"),
    (r"_wire\.", "连接器/线缆 agent 在改"),
    (r"v5k_deck", "地基/工作台 agent 在改"),
    (r"v5s_fcp_", "终局 FCP agent 在改"),
    (r"v5s_spv_", "终局 SPV agent 在改"),
    (r"bronze_", "青铜工具 agent 在改"),
    (r"machine_console", "中控台/GUI agent 在改"),
    (r"power_connector", "连接器 agent 在改"),
    (r"research_desk", "研究桌 GUI agent 在改"),
    (r"(^|/)gui/", "GUI agent 在改"),
    (r"bedrock_alloy", "基岩合金工艺 agent 在改"),
    (r"v5s_bf", "基岩合金工艺 agent 在改"),
    (r"computer_cabinet", "计算设备 agent 在改"),
    (r"transistor_", "计算设备 agent 在改"),
    (r"minicomputer_", "计算设备 agent 在改"),
    (r"filter_press", "压滤 agent 在改"),
    (r"cassiterite|wolframite|molybdenite|galena|sphalerite|pyrite|ilmenite|cobalt|nickel|manganese|monazite|bastnasite|apatite|fluorite|borax|spodumene|halite|kaolin|quartzite|talc|carbonatite|rare_earth|low_grade|crushed_|refined_|smelt_slag|tailings|leach_residue|composite_|ore_mult",
     "配方/倍矿 agent 在改"),
]


def protected_reason(relpath):
    rel = relpath.replace("\\", "/")
    for pat, why in PROTECTED:
        if re.search(pat, rel):
            return why
    return None


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def rel(path, base):
    return os.path.relpath(path, base).replace("\\", "/")


# ──────────────────────────────────────────────────────────────────────────
#  Java 源码
# ──────────────────────────────────────────────────────────────────────────
def load_java():
    raw_by_cls = {}
    for dirpath, _, filenames in os.walk(SRC_JAVA):
        for fn in filenames:
            if not fn.endswith(".java"):
                continue
            p = os.path.join(dirpath, fn)
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                raw_by_cls[fn[:-5]] = f.read()
    return raw_by_cls


def registrations():
    files = clk.parse_sources()
    names = clk.Names(files)
    blocks, block_items, items, errors = clk.scan_registrations(files, names)
    return blocks, block_items, items, errors, files


def fluid_ids(raw_by_cls):
    out = set()
    for txt in raw_by_cls.values():
        for m in re.finditer(r'FLUID_TYPES\s*\.\s*register\s*\(\s*"([^"]+)"', txt):
            out.add(m.group(1))
    return out


def station_block_ids():
    p = os.path.join(SRC_JAVA, "block", "StationKind.java")
    if not os.path.isfile(p):
        return []
    txt = open(p, encoding="utf-8", errors="replace").read()
    return re.findall(r'[A-Z_]+\(\s*"[a-z_]+"\s*,\s*"([a-z_]+)"\s*,\s*PowerKind\.', txt)


def local_tags():
    out = set()
    for kind in ("item", "block"):
        base = os.path.join(DATA, "tags", kind)
        if not os.path.isdir(base):
            continue
        for dp, _, fs in os.walk(base):
            for fn in fs:
                if fn.endswith(".json"):
                    out.add(fn[:-5])
    return out


# ──────────────────────────────────────────────────────────────────────────
#  模型 / blockstate
# ──────────────────────────────────────────────────────────────────────────
def strip_ns(ref):
    if ":" in ref:
        ns, p = ref.split(":", 1)
        return ns, p
    return "", ref


def load_models():
    models = {}
    for sub in ("block", "item"):
        base = os.path.join(ASSETS, "models", sub)
        if not os.path.isdir(base):
            continue
        for dp, _, fs in os.walk(base):
            for fn in fs:
                if not fn.endswith(".json"):
                    continue
                p = os.path.join(dp, fn)
                key = sub + "/" + rel(p, base)[:-5]
                j = read_json(p)
                if not isinstance(j, dict):
                    j = {}
                parent_key = None
                parent = j.get("parent")
                if isinstance(parent, str) and parent:
                    ns, pp = strip_ns(parent)
                    if ns == "unit_operations" and (pp.startswith("block/") or pp.startswith("item/")):
                        parent_key = pp
                texs = []
                tmap = j.get("textures") or {}
                if isinstance(tmap, dict):
                    for v in tmap.values():
                        if isinstance(v, str) and not v.startswith("#"):
                            ns, tp = strip_ns(v)
                            if ns == "unit_operations":
                                texs.append(tp)
                for el in j.get("elements") or []:
                    if not isinstance(el, dict):
                        continue
                    for face in (el.get("faces") or {}).values():
                        if not isinstance(face, dict):
                            continue
                        t = face.get("texture")
                        if isinstance(t, str) and not t.startswith("#"):
                            ns, tp = strip_ns(t)
                            if ns == "unit_operations":
                                texs.append(tp)
                ov = []
                for o in j.get("overrides") or []:
                    if isinstance(o, dict) and isinstance(o.get("model"), str):
                        ns, mp = strip_ns(o["model"])
                        if ns == "unit_operations":
                            ov.append(mp)
                models[key] = {"path": p, "parent": parent_key,
                               "textures": texs, "overrides": ov}
    return models


def blockstate_refs(blockstates):
    refs = {}

    def walk(o, out):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "model" and isinstance(v, str):
                    ns, mp = strip_ns(v)
                    if ns == "unit_operations":
                        out.append(mp)
                else:
                    walk(v, out)
        elif isinstance(o, list):
            for x in o:
                walk(x, out)

    for bid in blockstates:
        p = os.path.join(ASSETS, "blockstates", bid + ".json")
        j = read_json(p)
        out = []
        walk(j, out)
        refs[bid] = out
    return refs


def java_direct_refs(java_texts):
    """输入 {cls: 去注释源码}（不含自测）。"""
    model_refs = set()
    texture_paths = set()
    quoted = set()
    suffix_concat = set()
    all_text = []
    for cls, txt in java_texts.items():
        all_text.append(txt)
        for m in re.finditer(r'"(?:unit_operations:)?(block|item)/([a-z0-9_./]+)"', txt):
            model_refs.add(m.group(1) + "/" + m.group(2))
        for m in re.finditer(r'textures/([a-z0-9_./-]+?)(?:\.png)?(?=["\s)])', txt):
            texture_paths.add(m.group(1))
        for m in re.finditer(r'"([a-z0-9_]+)"', txt):
            quoted.add(m.group(1))
        for m in re.finditer(r'\+\s*"(_[a-z0-9_]+)"', txt):
            suffix_concat.add(m.group(1))
    return model_refs, texture_paths, quoted, suffix_concat, "\n".join(all_text)


def reachable_models(models, roots):
    seen = set()
    stack = list(roots)
    while stack:
        k = stack.pop()
        if k in seen or k not in models:
            continue
        seen.add(k)
        m = models[k]
        if m["parent"]:
            stack.append(m["parent"])
        stack.extend(m["overrides"])
    return seen


def dynamic_model_refs(models, quoted, suffix_concat, blocks, station_ids):
    out = set()
    stems = {}
    for k in models:
        stems.setdefault(k.rsplit("/", 1)[-1], []).append(k)
    for stem in quoted:
        for k in stems.get(stem, ()):
            out.add(k)
    for sid in station_ids:
        k = "block/" + sid + "_motion"
        if k in models:
            out.add(k)
    for sfx in suffix_concat:
        if len(sfx) < 4:
            continue
        for blk in blocks:
            for pre in ("block/", "item/"):
                k = pre + blk + sfx
                if k in models:
                    out.add(k)
    return out


# ──────────────────────────────────────────────────────────────────────────
#  贴图
# ──────────────────────────────────────────────────────────────────────────
DYN_PREFIXES = [
    "corner_fill_r", "corner_ring_r", "glow_corner_", "glow_edge_",
    "manual_litho_", "manual_home", "manual_page", "manual_machines",
    "battery_", "research_desk_", "v4p_port_extender_",
    "computer_cabinet_cpu_lamp_", "gas_bottle_b2",
]


def analyze_textures(tex_root, model_textures, java_tex_paths, quoted, java_text,
                     fluid_ids_set, armor_names):
    all_files = []
    for dp, _, fs in os.walk(tex_root):
        for fn in fs:
            all_files.append(rel(os.path.join(dp, fn), tex_root))
    pngs = sorted(f for f in all_files if f.lower().endswith(".png"))
    referenced = set()
    ref_reason = {}

    def mark(path_no_png, why):
        if path_no_png not in referenced:
            referenced.add(path_no_png)
            ref_reason[path_no_png] = why

    for t in model_textures:
        mark(t, "model")
    for fid in fluid_ids_set:
        mark("block/%s_still" % fid, "fluid-still")
        mark("block/%s_flow" % fid, "fluid-flow")
    for name in armor_names:
        mark("models/armor/%s_layer_1" % name, "armor-material")
        mark("models/armor/%s_layer_2" % name, "armor-material")

    for png in pngs:
        key = png[:-4]
        if key in referenced:
            continue
        stem = key.rsplit("/", 1)[-1]
        if ("textures/" + png) in java_text or ("textures/" + key) in java_text:
            mark(key, "java-raw-path")
            continue
        if key in quoted:
            mark(key, "java-quoted-key")
            continue
        if len(stem) >= 5 and stem in quoted:
            mark(key, "java-quoted-stem")
            continue
        hit = None
        for pre in DYN_PREFIXES:
            if stem.startswith(pre) and pre in java_text:
                hit = pre
                break
        if hit:
            mark(key, "java-dynamic:%s" % hit)
            continue
    return all_files, referenced, ref_reason


# ──────────────────────────────────────────────────────────────────────────
#  数据侧
# ──────────────────────────────────────────────────────────────────────────
def collect_ids_in_json(obj, skip_type=True):
    out = []

    def walk(o, k=None):
        if isinstance(o, dict):
            for kk, vv in o.items():
                walk(vv, kk)
        elif isinstance(o, list):
            for x in o:
                walk(x, k)
        elif isinstance(o, str):
            if skip_type and k == "type":
                return
            if o.startswith("unit_operations:"):
                out.append((k, o.split(":", 1)[1]))
    walk(obj)
    return out


def scan_data(blocks, items, fluids, tags):
    result = {}
    loot_dir = os.path.join(DATA, "loot_table", "blocks")
    loot_files = sorted(f[:-5] for f in os.listdir(loot_dir)
                        if f.endswith(".json")) if os.path.isdir(loot_dir) else []
    result["loot_orphan"] = [x for x in loot_files if x not in blocks]
    result["loot_missing"] = sorted(b for b in blocks if b not in loot_files)

    recipe_dir = os.path.join(DATA, "recipe")
    allowed = set(blocks) | set(items) | set(fluids) | set(tags)
    bad_recipes = []
    all_recipe_text = []
    if os.path.isdir(recipe_dir):
        for fn in sorted(os.listdir(recipe_dir)):
            if not fn.endswith(".json"):
                continue
            j = read_json(os.path.join(recipe_dir, fn))
            if j is None:
                continue
            all_recipe_text.append(json.dumps(j, ensure_ascii=False))
            bad = [(k, r) for k, r in collect_ids_in_json(j) if r not in allowed]
            if bad:
                bad_recipes.append((fn, bad))
    result["bad_recipes"] = bad_recipes
    result["recipe_text"] = "\n".join(all_recipe_text)

    tag_bad = []
    data_ref_text = []
    tag_roots = [
        os.path.join(DATA, "tags"),
        os.path.join(RES_DATA, "minecraft", "tags"),
        os.path.join(RES_DATA, "c", "tags"),
        os.path.join(RES_DATA, "create", "tags"),
    ]
    known = set(blocks) | set(items) | set(tags)
    all_tags = set()
    for root in tag_roots:
        if not os.path.isdir(root):
            continue
        for dp, _, fs in os.walk(root):
            for fn in fs:
                if not fn.endswith(".json"):
                    continue
                p = os.path.join(dp, fn)
                j = read_json(p)
                if not isinstance(j, dict):
                    continue
                data_ref_text.append(json.dumps(j, ensure_ascii=False))
                kind = "item" if "/item/" in p.replace("\\", "/") else "block"
                all_tags.add((kind, fn[:-5]))
                for v in j.get("values", []) or []:
                    if isinstance(v, dict):
                        v = v.get("id", "")
                    if isinstance(v, str) and v.startswith("unit_operations:"):
                        rid = v.split(":", 1)[1]
                        if rid not in known:
                            tid = os.path.join(DATA, "tags", kind, rid + ".json")
                            if not os.path.isfile(tid):
                                tag_bad.append((rel(p, RES_DATA), "values", rid))
    result["tag_bad"] = tag_bad
    result["data_ref_text"] = "\n".join(data_ref_text)

    adv_bad = []
    adv_dir = os.path.join(DATA, "advancement")
    if os.path.isdir(adv_dir):
        for dp, _, fs in os.walk(adv_dir):
            for fn in fs:
                if not fn.endswith(".json"):
                    continue
                j = read_json(os.path.join(dp, fn))
                if not isinstance(j, dict):
                    continue
                par = j.get("parent")
                if isinstance(par, str) and par.startswith("unit_operations:"):
                    rid = par.split(":", 1)[1]
                    if not os.path.isfile(os.path.join(adv_dir, rid + ".json")):
                        adv_bad.append((rel(os.path.join(dp, fn), RES_DATA), "parent", rid))
    result["adv_bad"] = adv_bad
    result["all_data_bad"] = tag_bad + adv_bad

    # worldgen 交叉引用
    wg = {"placed_without_configured": [], "placed_unreferenced": [],
          "configured_unused": [], "biome_tags_unused": []}
    cfg_dir = os.path.join(DATA, "worldgen", "configured_feature")
    plc_dir = os.path.join(DATA, "worldgen", "placed_feature")
    bm_dir = os.path.join(DATA, "neoforge", "biome_modifier")
    if os.path.isdir(cfg_dir) and os.path.isdir(plc_dir):
        cfg = set(f[:-5] for f in os.listdir(cfg_dir) if f.endswith(".json"))
        plc = set(f[:-5] for f in os.listdir(plc_dir) if f.endswith(".json"))
        bm_refs = set()
        biome_tag_refs = set()
        if os.path.isdir(bm_dir):
            for dp, _, fs in os.walk(bm_dir):
                for fn in fs:
                    if not fn.endswith(".json"):
                        continue
                    j = read_json(os.path.join(dp, fn))
                    if not isinstance(j, dict):
                        continue

                    def walk(o):
                        if isinstance(o, dict):
                            for v in o.values():
                                walk(v)
                        elif isinstance(o, list):
                            for x in o:
                                walk(x)
                        elif isinstance(o, str):
                            if o.startswith("unit_operations:"):
                                bm_refs.add(o.split(":", 1)[1])
                            elif o.startswith("#unit_operations:"):
                                biome_tag_refs.add(o.split(":", 1)[1])
                    walk(j)
        for p in sorted(plc):
            j = read_json(os.path.join(plc_dir, p + ".json")) or {}
            feat = j.get("feature")
            if isinstance(feat, str) and feat.startswith("unit_operations:"):
                if feat.split(":", 1)[1] not in cfg:
                    wg["placed_without_configured"].append((p, feat))
        wg["placed_unreferenced"] = sorted(plc - bm_refs)
        wg["configured_unused"] = sorted(cfg - plc)
        biome_dir = os.path.join(DATA, "tags", "worldgen", "biome")
        if os.path.isdir(biome_dir):
            for fn in os.listdir(biome_dir):
                if not fn.endswith(".json"):
                    continue
                rid = fn[:-5]
                used_by_tag = False
                for other in os.listdir(biome_dir):
                    if other == fn or not other.endswith(".json"):
                        continue
                    t = open(os.path.join(biome_dir, other), encoding="utf-8", errors="replace").read()
                    if ("#unit_operations:" + rid) in t:
                        used_by_tag = True
                        break
                if rid not in biome_tag_refs and not used_by_tag:
                    wg["biome_tags_unused"].append(rid)
    result["worldgen"] = wg
    return result


# ──────────────────────────────────────────────────────────────────────────
#  lang 孤立键（保守）
# ──────────────────────────────────────────────────────────────────────────
def scan_lang(blocks, block_items, items, java_text, recipe_text, data_ref_text):
    lang_dir = os.path.join(ASSETS, "lang")
    zh = read_json(os.path.join(lang_dir, "zh_cn.json")) or {}
    en = read_json(os.path.join(lang_dir, "en_us.json")) or {}
    research = ""
    rp = os.path.join(DATA, "research_tree.json")
    if os.path.isfile(rp):
        with open(rp, "r", encoding="utf-8") as f:
            research = f.read()
    gen_text = ""
    for fn in os.listdir(GEN_DIR):
        if fn.startswith("gen_") and fn.endswith(".py"):
            try:
                with open(os.path.join(GEN_DIR, fn), "r", encoding="utf-8", errors="replace") as f:
                    gen_text += f.read() + "\n"
            except OSError:
                pass
    blob = java_text + "\n" + recipe_text + "\n" + data_ref_text + "\n" + research + "\n" + gen_text
    known_reg = set(blocks) | set(items) | set(block_items)

    # Java 里以 '.' 结尾的拼接前缀字面量（如 "gui.unit_operations.research_node."）
    prefix_literals = set(re.findall(r'"([A-Za-z0-9_.]*\.)"', java_text))
    # Java 里完整字面量字符串（去注释）
    quoted_lits = set(re.findall(r'"([A-Za-z0-9_.]+)"', java_text))
    # Ponder 框架按场景自动生成 unit_operations.ponder.<scene>.header / .text_N
    prefix_literals.add("unit_operations.ponder.")

    orphan = []
    for key in sorted(zh.keys()):
        if key not in en:
            continue
        parts = key.split(".")
        # 注册面键：block./item./fluid_type. 后的首段即注册 id（允许 .filled 等动态后缀）
        if len(parts) >= 3 and parts[0] in ("block", "item", "fluid_type") and parts[1] == "unit_operations":
            if parts[2] in known_reg:
                continue
        # 整键出现
        if ('"%s"' % key) in java_text or key in research or key in gen_text:
            continue
        # 任一前缀（到某个点为止）是 Java 里的字面量拼接前缀
        hit = False
        for pre in prefix_literals:
            if key.startswith(pre) and len(pre) >= 4:
                hit = True
                break
        if hit:
            continue
        # 去掉最后一段的前缀整体是 Java 字面量（TITLE_KEY + ".fe"）
        for i in range(len(parts) - 1, 1, -1):
            p = ".".join(parts[:i])
            if p in quoted_lits or p in prefix_literals:
                hit = True
                break
        if hit:
            continue
        tail = parts[-1]
        if len(tail) >= 4 and ('"%s"' % tail) in java_text:
            continue
        if len(parts) >= 2:
            seg = ".".join(parts[-2:])
            if len(seg) >= 6 and (('"%s"' % seg) in java_text or seg in blob):
                continue
        if len(tail) >= 6 and tail in blob:
            continue
        orphan.append(key)
    return zh, en, orphan


# ──────────────────────────────────────────────────────────────────────────
#  已注册但疑似无用途候选
# ──────────────────────────────────────────────────────────────────────────
def scan_unused_registered(blocks, items, java_text, data, recipe_text, fluids, tags):
    research = ""
    rp = os.path.join(DATA, "research_tree.json")
    if os.path.isfile(rp):
        with open(rp, "r", encoding="utf-8") as f:
            research = f.read()
    data_ref = data.get("data_ref_text", "")
    # 精确 id 引用：unit_operations:<rid>（data / research / recipes）
    data_blob = recipe_text + "\n" + data_ref + "\n" + research
    candidates = []
    for rid in sorted(set(blocks) | set(items)):
        if re.search(r"unit_operations:%s(?![a-z0-9_])" % re.escape(rid), data_blob):
            continue
        n = len(re.findall(r'"%s"' % re.escape(rid), java_text))
        if n > 4:
            continue
        # 流体桶：由流体系统自动使用
        bucket = rid.endswith("_bucket")
        kind = "block" if rid in blocks else "item"
        candidates.append((kind, rid, n, bucket))
    return candidates


# ──────────────────────────────────────────────────────────────────────────
#  生成器 / 自测引用
# ──────────────────────────────────────────────────────────────────────────
def scan_generators(all_rel_paths):
    gen_files = sorted(f for f in os.listdir(GEN_DIR)
                       if f.startswith("gen_") and f.endswith(".py"))
    gen_text = {}
    for fn in gen_files:
        try:
            with open(os.path.join(GEN_DIR, fn), "r", encoding="utf-8", errors="replace") as f:
                gen_text[fn] = f.read()
        except OSError:
            pass
    out = {}
    for rp in all_rel_paths:
        base = os.path.basename(rp)
        stem = base.rsplit(".", 1)[0]
        hits = []
        for fn, txt in gen_text.items():
            if rp in txt or ("/" + base) in txt or ('"%s"' % base) in txt:
                hits.append(fn)
            elif len(stem) >= 8 and re.search(r'["\']%s["\']' % re.escape(stem), txt):
                hits.append(fn)
        if hits:
            out[rp] = hits
    return out


def selftest_lines():
    p = os.path.join(SRC_JAVA, "dev", "UnitOperationsSelfTest.java")
    if not os.path.isfile(p):
        return []
    return open(p, encoding="utf-8", errors="replace").read().splitlines()


def selftest_hits(stems, lines):
    out = {}
    for s in stems:
        if len(s) < 4:
            continue
        hits = [i + 1 for i, ln in enumerate(lines) if s in ln]
        if hits:
            out[s] = hits
    return out


def git_state():
    try:
        r = subprocess.run(
            ["git", "status", "--porcelain", "--",
             "src/main/resources/assets/unit_operations",
             "src/main/resources/data/unit_operations"],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=60)
        if r.returncode != 0:
            return {}
        out = {}
        for line in r.stdout.splitlines():
            if len(line) < 4:
                continue
            st = line[:2]
            p = line[3:].strip().strip('"')
            if " -> " in p:
                p = p.split(" -> ", 1)[1]
            out[p.replace("\\", "/")] = st
        return out
    except Exception:
        return {}


# ──────────────────────────────────────────────────────────────────────────
def main():
    quiet = "--quiet" in sys.argv
    as_json = "--json" in sys.argv

    raw_by_cls = load_java()
    blocks, block_items, items, errors, java_cls = registrations()
    if errors:
        print("[警告] 注册面解析有 %d 条失败（不影响审计，但注册集合可能偏小）：" % len(errors))
        for e in errors[:10]:
            print("  " + e)
    fluids = fluid_ids(raw_by_cls)
    tags = local_tags()

    # 运行时 Java：去注释、不含自测
    runtime_java = {k: clk.strip_comments(v) for k, v in raw_by_cls.items()
                    if k != "UnitOperationsSelfTest"}
    st_lines = selftest_lines()
    st_txt = "\n".join(st_lines)

    models = load_models()
    bs_dir = os.path.join(ASSETS, "blockstates")
    bs_files = sorted(f[:-5] for f in os.listdir(bs_dir)
                      if f.endswith(".json")) if os.path.isdir(bs_dir) else []
    bs_refs = blockstate_refs(bs_files)

    java_model_refs, java_tex_paths, quoted, suffix_concat, java_text = java_direct_refs(runtime_java)
    station_ids = station_block_ids()

    item_roots = {"item/" + iid for iid in items if ("item/" + iid) in models}
    bs_roots = set()
    for bid, ms in bs_refs.items():
        bs_roots.update(ms)
    dyn = dynamic_model_refs(models, quoted, suffix_concat, blocks, station_ids)
    runtime_reach = reachable_models(models, bs_roots | item_roots | java_model_refs | dyn)

    # 自测断言保护的模型（selftest 里出现 "<name>.json"）
    selftest_model_roots = set()
    for k in models:
        stem = k.rsplit("/", 1)[-1]
        if len(stem) >= 6 and ((stem + ".json") in st_txt or ('"%s"' % stem) in st_txt):
            selftest_model_roots.add(k)
    keep_reach = reachable_models(models, runtime_reach | selftest_model_roots)
    orphan_models = sorted(k for k in models if k not in keep_reach)
    runtime_orphan_models = sorted(k for k in models if k not in runtime_reach)

    # 护甲材质名（ArmorMaterial.Layer(..., "name")）
    armor_names = set()
    for m in re.finditer(r'ArmorMaterial\.Layer\(', java_text):
        seg = java_text[m.start():m.start() + 400]
        lits = re.findall(r'"([a-z0-9_]+)"', seg)
        if lits:
            armor_names.add(lits[-1])

    tex_root = os.path.join(ASSETS, "textures")
    # 运行时可达贴图
    rt_tex = set()
    for k in runtime_reach:
        rt_tex.update(models[k]["textures"])
    all_tex, ref_rt, rr = analyze_textures(tex_root, rt_tex, java_tex_paths, quoted, java_text,
                                          fluids, armor_names)
    runtime_orphan_tex = [p for p in all_tex if p.endswith(".png") and p[:-4] not in ref_rt]

    # 保留可达（含自测断言模型）的贴图
    keep_textures = set()
    for k in keep_reach:
        keep_textures.update(models[k]["textures"])
    st_quoted = set(re.findall(r'"([a-z0-9_]+)"', st_txt))
    _, ref_keep, _ = analyze_textures(tex_root, keep_textures, java_tex_paths,
                                      quoted | st_quoted,
                                      java_text + "\n" + st_txt, fluids, armor_names)
    orphan_tex = [p for p in all_tex
                  if (p.endswith(".png") and p[:-4] not in ref_keep)]
    for f in all_tex:
        if f.endswith(".mcmeta"):
            base = f[: -len(".mcmeta")]
            if not os.path.isfile(os.path.join(tex_root, base)):
                orphan_tex.append(f)

    orphan_bs = sorted(b for b in bs_files if b not in blocks)
    missing_bs = sorted(b for b in blocks if b not in bs_files)

    data = scan_data(blocks, items, fluids, tags)
    zh, en, lang_orphan = scan_lang(blocks, block_items, items, java_text + "\n" + st_txt,
                                    data.get("recipe_text", ""),
                                    data.get("data_ref_text", ""))
    unused_raw = scan_unused_registered(blocks, items, java_text, data,
                                        data.get("recipe_text", ""), fluids, tags)
    unused_reg = [x for x in unused_raw if not x[3]]
    bucket_candidates = [x for x in unused_raw if x[3]]

    # 汇总孤儿路径（运行时口径 + 保留口径）
    orphan_paths = []
    for k in orphan_models:
        orphan_paths.append(("model", rel(models[k]["path"], ASSETS)))
    for t in orphan_tex:
        orphan_paths.append(("texture", "textures/" + t))
    for b in orphan_bs:
        orphan_paths.append(("blockstate", "blockstates/" + b + ".json"))
    for b in data["loot_orphan"]:
        orphan_paths.append(("loot", "data/unit_operations/loot_table/blocks/" + b + ".json"))
    orphan_tex_rp_set = set("textures/" + t for t in orphan_tex)
    extra_rp = set()
    for k in runtime_orphan_models:
        extra_rp.add("models/" + k + ".json")
    for t in runtime_orphan_tex:
        extra_rp.add("textures/" + t)
    all_orphan_rel = sorted(set(rp for _, rp in orphan_paths) | extra_rp)
    gens = scan_generators(all_orphan_rel)
    stems = set()
    for rp in all_orphan_rel:
        base = os.path.basename(rp)
        stems.add(base.rsplit(".", 1)[0])
        stems.add(base)
    st_hits = selftest_hits(stems, st_lines)
    gstate = git_state()

    legacy_pat = re.compile(
        r"(_old|_bak|backup|_backup|\.orig|\.bak$|_deprecated|_unused|_tmp| copy|\(\d+\)|_prev|_legacy)", re.I)

    print("=" * 78)
    print("沉睡资产只读审计  (assets=%s)" % ASSETS)
    print("=" * 78)
    print("注册面：方块 %d / 物品 %d（方块物品 %d）/ 流体 %d / 本地tag %d"
          % (len(blocks), len(items), len(block_items), len(fluids), len(tags)))
    print("资源面：blockstates %d / models %d（block %d, item %d）/ textures %d（png %d）"
          % (len(bs_files), len(models),
             sum(1 for k in models if k.startswith("block/")),
             sum(1 for k in models if k.startswith("item/")),
             len(all_tex), sum(1 for x in all_tex if x.endswith(".png"))))
    print("")

    def annotate(rp):
        tags_out = []
        pr = protected_reason(rp)
        if pr:
            tags_out.append("受保护:" + pr)
        gs = gstate.get("src/main/resources/" + rp)
        if gs is not None:
            tags_out.append("git:%r" % gs)
        if gens.get(rp):
            tags_out.append("gen:" + ",".join(gens[rp]))
        base = os.path.basename(rp)
        stem = base.rsplit(".", 1)[0]
        if st_hits.get(stem) or st_hits.get(base):
            lines = st_hits.get(stem) or st_hits.get(base)
            tags_out.append("自测:" + ",".join(str(x) for x in lines[:6]))
        if legacy_pat.search(rp):
            tags_out.append("遗留命名")
        return "  " + rp + ("   [" + "; ".join(tags_out) + "]" if tags_out else "")

    if not quiet:
        print("── 孤儿模型 models（未被 blockstate / 注册物品 / parent 链 / 运行时 Java 引用）(%d) ──"
              % len(runtime_orphan_models))
        for k in runtime_orphan_models:
            rp = "models/" + k + ".json"
            tag = "  [自测断言保留]" if k not in orphan_models else "  [无人引用]"
            print(annotate(rp) + tag)
        if not runtime_orphan_models:
            print("  （空）")
        print("")

        print("── 孤儿贴图 textures（运行时未被可达模型 / Java / 流体 / 护甲材质引用）(%d) ──"
              % len(runtime_orphan_tex))
        for t in runtime_orphan_tex:
            rp = "textures/" + t
            tag = "  [无人引用]" if ("textures/" + t) in orphan_tex_rp_set else "  [自测断言保留]"
            print(annotate(rp) + tag)
        if not runtime_orphan_tex:
            print("  （空）")
        print("")

        print("── 孤儿 blockstates（方块 id 未注册）(%d) ──" % len(orphan_bs))
        for b in orphan_bs:
            print(annotate("blockstates/" + b + ".json"))
        if not orphan_bs:
            print("  （空）")
        print("")

        print("── 孤儿 loot_table（方块 id 未注册）(%d) ──" % len(data["loot_orphan"]))
        for b in data["loot_orphan"]:
            print(annotate("data/unit_operations/loot_table/blocks/" + b + ".json"))
        if not data["loot_orphan"]:
            print("  （空）")
        print("")

        print("── 失效配方：引用了未注册 id / 不存在的本地 tag（只报告，配方 agent 处理）(%d 文件) ──"
              % len(data["bad_recipes"]))
        for fn, bad in data["bad_recipes"]:
            print("  %s : %s" % (fn, ", ".join("%s=%s" % (k, r) for k, r in bad)))
        if not data["bad_recipes"]:
            print("  （空）")
        print("")

        print("── data tags / advancement 里的失效 unit_operations 引用 (%d) ──" % len(data["all_data_bad"]))
        for p, k, r in data["all_data_bad"]:
            print("  %s [%s] -> unit_operations:%s" % (p, k, r))
        if not data["all_data_bad"]:
            print("  （空）")
        print("")

        wg = data["worldgen"]
        print("── worldgen 交叉引用异常 ──")
        print("  placed→configured 缺失: %s" % (wg["placed_without_configured"] or "（空）"))
        print("  placed 未被 biome_modifier 引用: %s" % (wg["placed_unreferenced"] or "（空）"))
        print("  configured 未被 placed 引用: %s" % (wg["configured_unused"] or "（空）"))
        print("  biome tag 未被 modifier/其它 tag 引用: %s" % (wg["biome_tags_unused"] or "（空）"))
        print("")

        print("── lang 疑似孤立键（保守口径，仅供人工复核，不删）(%d) ──" % len(lang_orphan))
        for k in lang_orphan:
            print("  " + k)
        if not lang_orphan:
            print("  （空）")
        print("")

        print("── 已注册但疑似无用途候选（无配方/数据/研究/代码引用；仅报告不注销）(%d) ──" % len(unused_reg))
        for kind, rid, n, _ in unused_reg:
            print("  [%s] %s  (java_literal_count=%d)" % (kind, rid, n))
        if not unused_reg:
            print("  （空）")
        print("  （另有流体桶 %d 个：由流体系统自动生成/填充，不计入）" % len(bucket_candidates))
        print("")

        print("── 注册了但没有 blockstate 的方块 (%d) ──" % len(missing_bs))
        print("  " + (", ".join(missing_bs) if missing_bs else "（空）"))
        print("")
        print("── loot 缺失的方块 (%d) ──" % len(data["loot_missing"]))
        print("  " + (", ".join(data["loot_missing"]) if data["loot_missing"] else "（空）"))
        print("")

    # 分类：可清理 vs 保留待定（含运行时未引用但自测断言保留的资产）
    selftest_retained = []
    for k in runtime_orphan_models:
        if k not in orphan_models:
            selftest_retained.append(("model", "models/" + k + ".json"))
    for t in runtime_orphan_tex:
        if ("textures/" + t) not in orphan_tex_rp_set:
            selftest_retained.append(("texture", "textures/" + t))
    inspect_items = list(orphan_paths) + list(selftest_retained)

    cleanable, pending = [], []
    for cat, rp in inspect_items:
        reasons = []
        pr = protected_reason(rp)
        if pr:
            reasons.append("受保护:" + pr)
        if gens.get(rp):
            reasons.append("生成器提及:" + ",".join(gens[rp]))
        base = os.path.basename(rp)
        stem = base.rsplit(".", 1)[0]
        if st_hits.get(stem) or st_hits.get(base):
            reasons.append("自测断言引用")
        if legacy_pat.search(rp):
            reasons.append("遗留命名(需人工确认)")
        gs = gstate.get("src/main/resources/" + rp)
        if gs and "M" in gs:
            reasons.append("工作区已修改(git M)")
        if reasons:
            pending.append((cat, rp, "; ".join(reasons)))
        else:
            cleanable.append((cat, rp))

    print("── 可清理候选（100%% 确认未引用 + 非受保护 + 非生成器 + 无自测断言 + 无遗留命名）(%d) ──"
          % len(cleanable))
    for cat, rp in cleanable:
        print("  [%s] %s" % (cat, rp))
    if not cleanable:
        print("  （空）")
    print("")
    print("── 保留待定（受保护域 / 生成器产出 / 自测断言 / 遗留命名 / 已修改）(%d) ──" % len(pending))
    for cat, rp, why in pending:
        print("  [%s] %s  (%s)" % (cat, rp, why))
    if not pending:
        print("  （空）")
    print("")
    if selftest_retained:
        print("── 运行时未引用、但自测断言「在」而保留的资产 (%d) ──" % len(selftest_retained))
        for cat, rp in selftest_retained:
            print("  [%s] %s" % (cat, rp))
        print("")

    print("=" * 78)
    print("汇总：孤儿模型 %d(运行时 %d) / 孤儿贴图 %d(运行时 %d) / 孤儿 blockstate %d / 孤儿 loot %d / "
          "失效配方 %d 文件 / 失效 data 引用 %d / lang 疑似孤立键 %d / 无用途注册候选 %d"
          % (len(orphan_models), len(runtime_orphan_models),
             len(orphan_tex), len(runtime_orphan_tex),
             len(orphan_bs), len(data["loot_orphan"]), len(data["bad_recipes"]),
             len(data["all_data_bad"]), len(lang_orphan), len(unused_reg)))
    print("      可清理候选 %d 项；保留待定 %d 项；自测断言保留(运行时未引用) %d 项"
          % (len(cleanable), len(pending), len(selftest_retained)))

    if as_json:
        out = {
            "summary": {
                "blocks": len(blocks), "items": len(items), "fluids": len(fluids),
                "blockstates": len(bs_files), "models": len(models),
                "textures": len(all_tex),
                "orphan_models_keep": len(orphan_models),
                "orphan_models_runtime": len(runtime_orphan_models),
                "orphan_textures_keep": len(orphan_tex),
                "orphan_textures_runtime": len(runtime_orphan_tex),
                "orphan_blockstates": len(orphan_bs),
                "orphan_loot": len(data["loot_orphan"]),
                "bad_recipes": len(data["bad_recipes"]),
                "bad_data_refs": len(data["all_data_bad"]),
                "lang_orphan": len(lang_orphan),
                "unused_registered": len(unused_reg),
                "cleanable": len(cleanable), "pending": len(pending),
                "selftest_retained": len(selftest_retained),
            },
            "orphan_models_keep": orphan_models,
            "orphan_models_runtime": runtime_orphan_models,
            "orphan_textures_keep": orphan_tex,
            "orphan_textures_runtime": runtime_orphan_tex,
            "orphan_blockstates": orphan_bs,
            "orphan_loot": data["loot_orphan"],
            "bad_recipes": [[fn, [[k, r] for k, r in bad]] for fn, bad in data["bad_recipes"]],
            "bad_data_refs": data["all_data_bad"],
            "worldgen": data["worldgen"],
            "lang_orphan": lang_orphan,
            "unused_registered": [[k, r, n] for k, r, n, _ in unused_reg],
            "bucket_candidates": [[k, r, n] for k, r, n, _ in bucket_candidates],
            "cleanable": [[c, r] for c, r in cleanable],
            "pending": [[c, r, w] for c, r, w in pending],
            "selftest_retained": [[c, r] for c, r in selftest_retained],
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
