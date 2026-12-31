# -*- coding: utf-8 -*-
"""
只读校验脚本：核对 design_data.py 的 D 列表 84 条「必做」配方是否已正确落盘为
src/main/resources/data/unit_operations/recipe/<rid>.json。

检查项：
  1. 84 个目标文件全部存在、JSON 合法；
  2. type 属于现有 257 个 recipe 文件已使用的 type 集合；
  3. 每个 unit_operations:<id> 引用能在以下并集中找到：
       - src/main/java/com/rog/unit_operations/bootstrap/*.java 的字符串字面量
       - ModV4Blocks.IDS（字符串数组）
       - 既有 257 个 recipe 文件里出现过的 unit_operations id
       - （补充参考源）其余 src/main/java 的字符串字面量 + lang 键 item./block.
         （用于覆盖动态注册 id：machine_console_* 由 StationKind.blockId() 拼接、
          gas_pump 由 GasPumpShapes.ID 持有）
  4. create: / createaddition: 引用能在对应 jar 的 assets/*/lang/zh_cn.json 或
     models/item/<id>.json / blockstates/<id>.json 找到；
     minecraft: 引用能在原版 client extra jar 的 models/item/<id>.json 找到；
  5. pattern 类配方：pattern 字符出现次数与 inputs（及生成 JSON 的 key/pattern）一致；
  6. 逐条比对生成 JSON 与 design：输入条目/数量、输出 id/数量、heat_requirement。
只读，不写任何文件；有问题以非 0 退出码返回。

用法：python 工具/check_design84_recipes.py
"""

from __future__ import annotations

import glob
import importlib.util
import json
import os
import re
import sys
import zipfile
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import console_craft_defs as _ccd  # 2026-12-29: 中控台统一真值源
DESIGN = os.path.join(ROOT, "预览", "合成线路-20261226", "design_data.py")
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
BOOTSTRAP = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "bootstrap")
JAVA_ROOT = os.path.join(ROOT, "src", "main", "java")
LANG = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang", "zh_cn.json")
CREATE_JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")
CA_JAR = os.path.join(ROOT, "[机械动力：创想附加] createaddition-1.7.2.jar")
VANILLA_JARS = glob.glob(os.path.join(ROOT, "libraries", "net", "minecraft", "client", "*", "*extra.jar"))

STR_RE = re.compile(r'"([a-z][a-z0-9_]*)"')
UO_REF_RE = re.compile(r"unit_operations:([a-z0-9_]+)")


def load_design():
    spec = importlib.util.spec_from_file_location("design_data", DESIGN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _strings(path):
    with open(path, encoding="utf-8") as fh:
        return set(STR_RE.findall(fh.read()))


def collect_ids(design_ids):
    """返回 (base_uoids, extra_uoids)。base = 任务要求的三源并集；extra = 补充参考源。"""
    base = set()
    for f in glob.glob(os.path.join(BOOTSTRAP, "*.java")):
        base |= _strings(f)
    # ModV4Blocks.IDS 字符串数组（也在 bootstrap 字面量里，这里显式再抽一遍）
    v4 = os.path.join(BOOTSTRAP, "ModV4Blocks.java")
    with open(v4, encoding="utf-8") as fh:
        txt = fh.read()
    m = re.search(r"String\[\]\s+IDS\s*=\s*\{(.*?)\};", txt, re.S)
    if m:
        base |= set(re.findall(r'"([a-z][a-z0-9_]*)"', m.group(1)))

    existing_recipe_ids = set()
    for f in glob.glob(os.path.join(RECIPE_DIR, "*.json")):
        rid = os.path.splitext(os.path.basename(f))[0]
        if rid in design_ids:  # 只看既有 257 条，不把新写文件当依据
            continue
        with open(f, encoding="utf-8") as fh:
            existing_recipe_ids |= set(UO_REF_RE.findall(fh.read()))
    base |= existing_recipe_ids

    extra = set()
    for f in glob.glob(os.path.join(JAVA_ROOT, "**", "*.java"), recursive=True):
        extra |= _strings(f)
    with open(LANG, encoding="utf-8") as fh:
        lang = json.load(fh)
    for k in lang:
        for prefix in ("item.unit_operations.", "block.unit_operations."):
            if k.startswith(prefix):
                extra.add(k[len(prefix):])
    extra -= base
    return base, extra


class JarIndex:
    def __init__(self, path, ns):
        self.ns = ns
        self.names = set()
        self.lang_keys = set()
        if os.path.exists(path):
            with zipfile.ZipFile(path) as z:
                self.names = set(z.namelist())
                lp = "assets/%s/lang/zh_cn.json" % ns
                if lp in self.names:
                    self.lang_keys = set(json.loads(z.read(lp).decode("utf-8")).keys())

    def has(self, item_id):
        p = "assets/%s/models/item/%s.json" % (self.ns, item_id)
        b = "assets/%s/blockstates/%s.json" % (self.ns, item_id)
        return (p in self.names) or (b in self.names) or (
            ("item.%s.%s" % (self.ns, item_id)) in self.lang_keys
        ) or (("block.%s.%s" % (self.ns, item_id)) in self.lang_keys)


def main():
    dd = load_design()
    D = dd.D
    assert len(D) == 84, "预期 D=84，实际 %d" % len(D)
    # 2026-12-27 第 5 期：退役 4 件（gas_port / gas_drain / gas_separator / gas_bottle_block）
    # 的自有配方随件删除；design_data 是只读设计源，这里按拍板口径做两处映射。
    RETIRED_RECIPES = {
        "craft_gas_port",
        "craft_gas_separator",
        "craft_gas_drain",
        "craft_gas_bottle_block",
        # 2026-12-28：气体收集室 gas_chamber 弃用删除，其配方随件退役。
        "craft_gas_chamber",
        # 2026-12-28：现役压滤头 filter_press_head 整块移除；压滤改走板框压滤机 filter_press
        # （3×2×3 正式多方块 + 机器配方 re_filter_press），其合成配方 craft_filter_press_head 随件退役。
        "craft_filter_press_head",
    }
    # gas_port 作材料的两处替换（拍板 #18）：craft_machine_gas_port 的 G -> gas_pipe
    # （craft_machine_console_gas_mixer 不在 D 列表里，仅随自测查）。
    MATERIAL_SWAPS = {"unit_operations:gas_port": "unit_operations:gas_pipe"}
    # 2026-12-28 前期生存 P0（用户拍板）：主机减负 10 条里的 3 条共用件 + 手册配方改为
    # 「书 + 铁锭」。design_data.py 是只读设计源（预览/ 不许改），这里登记批准后的变更作为期望值。
    APPROVED_OVERRIDES = {
        "craft_v4_screen": {
            "type": "create:mechanical_crafting",
            "pattern": ["G G", "CSC"],
            "key": {"G": "minecraft:glass", "C": "create:copper_sheet",
                    "S": "create:zinc_ingot"},
            "inputs": [["minecraft:glass", 2], ["create:copper_sheet", 2],
                       ["create:zinc_ingot", 1]],
            "heat": None,
        },
        "craft_v4_grille": {
            "type": "create:mechanical_crafting",
            "pattern": ["IAI"],
            "key": {"I": "create:iron_sheet", "A": "create:andesite_alloy"},
            "inputs": [["create:iron_sheet", 2], ["create:andesite_alloy", 1]],
            "heat": None,
        },
        "craft_v4_cabinet_brick": {
            "type": "create:compacting",
            "pattern": None,
            "key": None,
            "inputs": [["unit_operations:acid_resistant_brick", 1],
                       ["unit_operations:cast_stone", 1], ["minecraft:glass", 1]],
            "heat": "heated",
        },
        "craft_manual": {
            "type": "minecraft:crafting_shapeless",
            "pattern": None,
            "key": None,
            "inputs": [["minecraft:book", 1], ["minecraft:iron_ingot", 1]],
            "heat": None,
        },
        # 2026-12-30 配方冲突修复（本次审计）：
        # craft_v4_beam 原 ["SAS"]（铁板+安山合金+铁板）与 craft_v4_grille ["IAI"] 逐格全同，
        # 同一张图同时命中两条不同产物（v4_beam / v4_grille）；改为 ["ASA"]（安山合金+铁板+安山合金），
        # 回文图案不受镜像影响，仍出 4 件。
        "craft_v4_beam": {
            "type": "minecraft:crafting_shaped",
            "pattern": ["ASA"],
            "key": {"A": "create:andesite_alloy", "S": "create:iron_sheet"},
            "inputs": [["create:andesite_alloy", 2], ["create:iron_sheet", 1]],
            "heat": None,
        },
        # craft_copper_cathode：2026-12-30 配方审计去重 —— 不再等于 Create 压铜板 1:1；
        # 改为 Create 压实（常温）：铜板 ×1 + 硫酸 100 mB 酸洗前处理 → 铜种板（始极片）×1。
        "craft_copper_cathode": {
            "type": "create:compacting",
            "pattern": None,
            "key": None,
            "inputs": [["create:copper_sheet", 1],
                       ["fluid", "unit_operations:sulfuric_acid", 100]],
            "heat": None,
        },
        # 2026-12-30 配方审计去重：删 Create 压实 rock_graphite_electrode 后，石墨电极
        # 只由真空烧结炉（sinter_graphite_electrode）产出，而 P0 的坩埚/电弧炉中控台
        # 不能反过来依赖它 ⇒ 坩埚的石墨内衬改吃石墨粉（石墨片岩粉碎零研究可得）。
        "craft_v4_crucible": {
            "type": "create:compacting",
            "pattern": None,
            "key": None,
            "inputs": [["minecraft:brick", 4], ["minecraft:cauldron", 1],
                       ["unit_operations:graphite_powder", 1],
                       ["unit_operations:refractory_clay", 2]],
            "heat": "heated",
        },
        # 2026-12-30 配方审计：电解池终端特征料 M 由 graphite_electrode 改为 graphite_powder
        # （P0 终端不能依赖真空烧结炉产出的石墨电极），图案与电子管 P 位不变。
        "craft_electrolysis_pool_terminal": {
            "type": "create:mechanical_crafting",
            "pattern": ["SCS", "PHP", "MAM"],
            "key": {"S": "unit_operations:v4_screen", "C": "create:copper_sheet",
                    "P": "create:electron_tube", "H": "unit_operations:v4_cabinet_brick",
                    "M": "unit_operations:graphite_powder", "A": "unit_operations:v4_tank"},
            "inputs": [["unit_operations:v4_screen", 2], ["create:copper_sheet", 1],
                       ["create:electron_tube", 2], ["unit_operations:v4_cabinet_brick", 1],
                       ["unit_operations:graphite_powder", 2], ["unit_operations:v4_tank", 1]],
            "heat": None,
        },
    }
    D = [r for r in D if r["id"] not in RETIRED_RECIPES]
    for i, r in enumerate(D):
        if r["id"] in APPROVED_OVERRIDES:
            ov = json.loads(json.dumps(APPROVED_OVERRIDES[r["id"]]))
            r = json.loads(json.dumps(r))
            r.update(ov)
            D[i] = r
    for r in D:
        if r["id"] == "craft_machine_gas_port":
            r = json.loads(json.dumps(r))
            r["key"] = {k: MATERIAL_SWAPS.get(v, v) for k, v in (r.get("key") or {}).items()}
            r["inputs"] = [[MATERIAL_SWAPS.get(e[0], e[0])] + list(e[1:]) for e in r["inputs"]]
    design_ids = {r["id"] for r in D}
    problems = []

    # 既有 257 条的 type 集合
    existing_types = set()
    existing_count = 0
    for f in glob.glob(os.path.join(RECIPE_DIR, "*.json")):
        rid = os.path.splitext(os.path.basename(f))[0]
        if rid in design_ids:
            continue
        existing_count += 1
        with open(f, encoding="utf-8") as fh:
            existing_types.add(json.load(fh).get("type"))
    print("既有 recipe 文件数: %d，type 种类: %d" % (existing_count, len(existing_types)))

    base_ids, extra_ids = collect_ids(design_ids)

    jars = {
        "create": JarIndex(CREATE_JAR, "create"),
        "createaddition": JarIndex(CA_JAR, "createaddition"),
    }
    vanilla = JarIndex(VANILLA_JARS[0], "minecraft") if VANILLA_JARS else None
    if vanilla is None:
        problems.append("找不到原版 client extra jar，无法校验 minecraft: 引用")

    missing_files = []
    missing_uoids = {}
    missing_ext = {}

    console_mids = set(_ccd.console_ids())
    for r in D:
        rid = r["id"]
        if rid.startswith("craft_machine_console_"):
            mid = rid[len("craft_machine_console_"):]
            if mid in console_mids:
                # 2026-12-29：中控台配方改由 工具/console_craft_defs.py 统一维护
                # （22 条独特机械合成 + 24 条序列装配）；校验 JSON 与真值一致即可。
                path = os.path.join(RECIPE_DIR, rid + ".json")
                if not os.path.exists(path):
                    missing_files.append(rid)
                else:
                    try:
                        doc = json.load(open(path, encoding="utf-8"))
                    except Exception as exc:  # noqa: BLE001
                        problems.append("%s: JSON 非法: %s" % (rid, exc))
                    else:
                        if doc != _ccd.build_console(mid):
                            problems.append("%s: JSON 与 console_craft_defs 真值不一致" % rid)
                        for uid in sorted(set(UO_REF_RE.findall(json.dumps(doc, ensure_ascii=False)))):
                            if uid not in base_ids and uid not in extra_ids:
                                missing_uoids.setdefault(uid, []).append(rid)
                continue
        if rid == "craft_machine_gas_port":
            r = json.loads(json.dumps(r))
            r["key"] = {k: MATERIAL_SWAPS.get(v, v) for k, v in (r.get("key") or {}).items()}
            r["inputs"] = [[MATERIAL_SWAPS.get(e[0], e[0])] + list(e[1:]) for e in r["inputs"]]
        path = os.path.join(RECIPE_DIR, rid + ".json")
        if not os.path.exists(path):
            missing_files.append(rid)
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
        except Exception as exc:  # noqa: BLE001
            problems.append("%s: JSON 非法: %s" % (rid, exc))
            continue

        # 2. type
        if doc.get("type") not in existing_types:
            problems.append("%s: type %r 不在既有 type 集合" % (rid, doc.get("type")))
        if doc.get("type") != r["type"]:
            problems.append("%s: type %r != design %r" % (rid, doc.get("type"), r["type"]))

        # 3. unit_operations id
        for uid in sorted(set(UO_REF_RE.findall(json.dumps(doc, ensure_ascii=False)))):
            if uid not in base_ids and uid not in extra_ids:
                missing_uoids.setdefault(uid, []).append(rid)

        # 4. 外部 id
        refs = []
        for e in r["inputs"]:
            refs.append(e[1] if e[0] == "fluid" else e[0])
        for e in r["outputs"]:
            refs.append(e[1] if e[0] == "fluid" else e[0])
        if r.get("key"):
            refs.extend(r["key"].values())
        for ref in sorted(set(refs)):
            if ref.startswith("unit_operations:"):
                continue
            ns, item_id = ref.split(":", 1)
            if ns == "minecraft":
                if vanilla is not None and not vanilla.has(item_id):
                    missing_ext.setdefault(ref, []).append(rid)
            elif ns in jars:
                if not jars[ns].has(item_id):
                    missing_ext.setdefault(ref, []).append(rid)
            else:
                missing_ext.setdefault(ref, []).append(rid)

        # 5. pattern 一致性（design 侧 + 生成 JSON 侧）
        typ = r["type"]
        if r.get("pattern") is not None:
            cnt = Counter()
            for row in r["pattern"]:
                for ch in row:
                    if ch not in " .":
                        cnt[r["key"][ch]] += 1
            di = {}
            for e in r["inputs"]:
                di[e[0]] = di.get(e[0], 0) + int(e[1])
            if dict(cnt) != di:
                problems.append("%s: design pattern 计数 %r != inputs %r" % (rid, dict(cnt), di))
            if typ in ("create:mechanical_crafting", "minecraft:crafting_shaped"):
                pat = doc.get("pattern")
                key = doc.get("key")
                if not pat or not key:
                    problems.append("%s: 缺少 pattern/key" % rid)
                else:
                    if len({len(x) for x in pat}) != 1:
                        problems.append("%s: 生成 JSON pattern 非矩形" % rid)
                    jc = Counter()
                    for row in pat:
                        for ch in row:
                            if ch not in " .":
                                if ch not in key:
                                    problems.append("%s: pattern 字符 %r 不在 key" % (rid, ch))
                                else:
                                    k = key[ch]
                                    jc[k.get("item", "#" + k.get("tag", "?"))] += 1
                    if dict(jc) != di:
                        problems.append("%s: JSON pattern 计数 %r != inputs %r" % (rid, dict(jc), di))
                    if pat != r["pattern"]:
                        problems.append("%s: JSON pattern 与 design 不一致" % rid)
        else:
            if doc.get("pattern") is not None:
                problems.append("%s: 非合成类却带 pattern" % rid)

        # 6. 输入/输出/heat 逐条比对
        if typ in ("create:mechanical_crafting", "minecraft:crafting_shaped"):
            pass  # 输入由 pattern/key 体现，上面已校验
        elif typ == "minecraft:crafting_shapeless":
            ings = doc.get("ingredients", [])
            cnt = Counter(x.get("item") for x in ings)
            di = Counter()
            for e in r["inputs"]:
                di[e[0]] += int(e[1])
            if cnt != di:
                problems.append("%s: shapeless ingredients %r != design %r" % (rid, dict(cnt), dict(di)))
        else:
            ings = doc.get("ingredients", [])
            jc = Counter()
            jf = []
            for x in ings:
                if "item" in x:
                    jc[x["item"]] += 1
                else:
                    jf.append((x.get("fluid"), x.get("amount")))
            di = Counter()
            df = []
            for e in r["inputs"]:
                if e[0] == "fluid":
                    df.append((e[1], int(e[2])))
                else:
                    di[e[0]] += int(e[1])
            if ings and jc != di:
                problems.append("%s: ingredients 物品计数 %r != design %r" % (rid, dict(jc), dict(di)))
            if jf != df:
                problems.append("%s: ingredients 流体 %r != design %r" % (rid, jf, df))

        # 输出
        out_id, out_count = r["outputs"][0][0], int(r["outputs"][0][1])
        if typ in ("create:mechanical_crafting", "minecraft:crafting_shaped",
                   "minecraft:crafting_shapeless", "minecraft:blasting"):
            res = doc.get("result", {})
            got = (res.get("id"), int(res.get("count", 1)))
            if got != (out_id, out_count):
                problems.append("%s: result %r != design %r" % (rid, got, (out_id, out_count)))
        else:
            res = doc.get("results", [])
            if len(res) != len(r["outputs"]):
                problems.append("%s: results 条数 %d != design %d" % (rid, len(res), len(r["outputs"])))
            else:
                got = (res[0].get("id"), int(res[0].get("count", 1)))
                if got != (out_id, out_count):
                    problems.append("%s: results %r != design %r" % (rid, got, (out_id, out_count)))

        if r.get("heat"):
            if doc.get("heat_requirement") != r["heat"]:
                problems.append("%s: heat_requirement %r != design %r"
                                % (rid, doc.get("heat_requirement"), r["heat"]))
        elif "heat_requirement" in doc:
            problems.append("%s: design 无 heat 但 JSON 带 heat_requirement" % rid)

        # 其他杂项：元数据不得进 JSON
        for meta in ("station", "note", "gate"):
            if meta in doc:
                problems.append("%s: JSON 混入设计元数据字段 %r" % (rid, meta))

    if missing_files:
        problems.append("缺少 %d 个文件: %s" % (len(missing_files), ", ".join(missing_files)))

    print("检查条目: %d" % len(D))
    if missing_uoids:
        print("!! 未找到的 unit_operations id: %d" % len(missing_uoids))
        for uid, rids in sorted(missing_uoids.items()):
            print("   unit_operations:%s  (引用于 %s)" % (uid, ", ".join(sorted(set(rids)))))
    else:
        print("unit_operations id: 全部可在 基础三源 ∪ 补充源 中找到")
    if missing_ext:
        print("!! 未在 jar 资源中找到的外部 id: %d" % len(missing_ext))
        for ref, rids in sorted(missing_ext.items()):
            print("   %s  (引用于 %s)" % (ref, ", ".join(sorted(set(rids)))))
    else:
        print("外部 id (create/createaddition/minecraft): 全部在 jar 资源中找到")

    print("发现问题: %d" % len(problems))
    for p in problems:
        print("  - " + p)
    return 1 if (problems or missing_uoids or missing_ext or missing_files) else 0


if __name__ == "__main__":
    sys.exit(main())
