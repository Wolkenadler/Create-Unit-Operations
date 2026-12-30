# -*- coding: utf-8 -*-
"""
把 预览/合成线路-20261226/design_data.py 的 D 列表（84 条「必做」配方）
导出为真实的 recipe JSON：src/main/resources/data/unit_operations/recipe/<rid>.json

约定（照抄仓库现有 257 个 recipe 文件的写法）：
  * JSON：2 空格缩进、ensure_ascii=False、键顺序按类型固定、UTF-8 无 BOM、LF、文件末尾换行。
  * create:mechanical_crafting：type / accept_mirrored=false / category=misc /
      key（按字母排序，{item:...} 或 {#tag 前缀→tag}）/ pattern / result {count,id} /
      show_notification=false（对齐 filter_cloth.json、bedrock_gold_composite.json）。
  * minecraft:crafting_shaped：type / pattern / key / result {id,count}
      （对齐 fab_craft_control_pcb.json）。
  * minecraft:crafting_shapeless：type / ingredients（按数量重复条目）/ result {id,count}
      （对齐 fab_craft_hand_polished_substrate.json）。
  * create:compacting / create:mixing：type / [heat_requirement] / ingredients
      （物品按数量重复条目；流体 {"type":"neoforge:single","amount":mB,"fluid":id}）/
      results [{id,count}]（对齐 chem_boric_acid.json、ind_acid_resistant_brick.json）。
  * create:pressing：type / ingredients / results（count==1 时省略 count，对齐
      fab_press_chromium_target.json）。
  * create:splashing：type / ingredients / results（不写 processing_time ——
      Create 6.0.10 的 SplashingRecipe.canSpecifyDuration()=false，写时长会
      validation 失败被丢弃；count==1 时省略 count，对齐 low_grade_*_wash.json）。
  * minecraft:blasting：type / category=misc / ingredient / result {id,count} /
      experience=0.1 / cookingtime=100（对齐 ndfeb_sinter.json / ore_cassiterite_smelt.json；
      现有 blasting 的 cookingtime 取值 100/110/120/130，100 最常见）。
  * station / note / gate 是设计元数据，不进 JSON。

安全策略：目标文件已存在则**不覆盖**，跳过并记入冲突列表；
design 数据内部不一致（pattern 计数 ≠ inputs 计数、pattern 非矩形、key 缺字符、
输出不是单条物品等）也跳过并记录。

用法：python 工具/gen_design84_recipes.py
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import console_craft_defs as ccd  # 2026-12-29 中控台统一真值源（工具/console_craft_defs.py）
DESIGN = os.path.join(ROOT, "预览", "合成线路-20261226", "design_data.py")
OUT_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")

ID_RE = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_/.-]+$")

# 2026-12-28：现役压滤头 filter_press_head 整块移除；压滤改走板框压滤机 filter_press
#（正式多方块 + 机器配方 re_filter_press），其合成配方随件退役，不再生成。
# （与 工具/check_design84_recipes.py 的 RETIRED_RECIPES 保持同一口径。）
RETIRED_RECIPES = {
    "craft_gas_port",
    "craft_gas_separator",
    "craft_gas_drain",
    "craft_gas_bottle_block",
    "craft_gas_chamber",
    "craft_filter_press_head",
}


def load_design():
    spec = importlib.util.spec_from_file_location("design_data", DESIGN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ref(item_id: str):
    """设计里的 key 字符串 → 配方 key 引用对象。'#xxx' 视作 tag，其余视为 item。"""
    if item_id.startswith("#"):
        return {"tag": item_id[1:]}
    return {"item": item_id}


def _ingredient_list(inputs, allow_fluid: bool):
    """design 输入 → Create ingredients 列表：物品按数量重复条目，流体用 neoforge:single。"""
    out = []
    for entry in inputs:
        if entry[0] == "fluid":
            if not allow_fluid:
                raise ValueError("该配方类型不支持流体输入: %r" % (entry,))
            _, fluid_id, amount = entry
            out.append({"type": "neoforge:single", "amount": int(amount), "fluid": fluid_id})
        else:
            item_id, count = entry[0], int(entry[1])
            if count < 1:
                raise ValueError("输入数量非法: %r" % (entry,))
            for _ in range(count):
                out.append({"item": item_id})
    return out


def _results(outs, omit_single_count: bool):
    res = []
    for entry in outs:
        if entry[0] == "fluid":
            _, fluid_id, amount = entry
            res.append({"id": fluid_id, "amount": int(amount)})
        else:
            item_id, count = entry[0], int(entry[1])
            if omit_single_count and count == 1:
                res.append({"id": item_id})
            else:
                res.append({"id": item_id, "count": count})
    return res


def _all_item_ids(recipe: dict):
    """收集一条设计里所有物品 id（用于合法性检查）。"""
    ids = []
    for e in recipe["inputs"]:
        if e[0] == "fluid":
            ids.append(e[1])
        else:
            ids.append(e[0])
    for e in recipe["outputs"]:
        if e[0] == "fluid":
            ids.append(e[1])
        else:
            ids.append(e[0])
    if recipe.get("key"):
        ids.extend(recipe["key"].values())
    return ids


def validate(recipe: dict):
    """design 数据内部一致性检查；返回错误字符串列表（空 = 通过）。"""
    errs = []
    rid = recipe["id"]
    typ = recipe["type"]
    if recipe["inputs"] is None:
        errs.append("缺少 inputs")
    if recipe["outputs"] is None or not recipe["outputs"]:
        errs.append("缺少 outputs")
    if not re.match(r"^[a-z0-9_]+$", rid):
        errs.append("非法 rid: %r" % rid)

    # id 格式
    for item_id in _all_item_ids(recipe):
        if not ID_RE.match(item_id):
            errs.append("非法物品/流体 id: %r" % item_id)

    # pattern / key 校验
    pattern = recipe.get("pattern")
    key = recipe.get("key")
    if typ in ("create:mechanical_crafting", "minecraft:crafting_shaped"):
        if pattern is None or key is None:
            errs.append("合成类配方缺少 pattern/key")
        else:
            widths = {len(r) for r in pattern}
            if len(widths) != 1:
                errs.append("pattern 非矩形: 行宽=%s" % sorted(widths))
            if len(pattern) > 9 or (widths and max(widths) > 9):
                errs.append("pattern 超过 9×9")
            cnt = {}
            for row in pattern:
                for ch in row:
                    if ch in (" ", "."):
                        continue
                    if ch not in key:
                        errs.append("pattern 字符 %r 不在 key 中" % ch)
                        continue
                    cnt[key[ch]] = cnt.get(key[ch], 0) + 1
            for ch in key:
                if ch not in {c for row in pattern for c in row}:
                    errs.append("key 字符 %r 未在 pattern 中出现" % ch)
            di = {}
            for e in recipe["inputs"]:
                if e[0] == "fluid":
                    errs.append("合成类配方不应有流体输入: %r" % (e,))
                    continue
                di[e[0]] = di.get(e[0], 0) + int(e[1])
            if cnt != di:
                errs.append("pattern 计数 %r != inputs %r" % (cnt, di))
    else:
        if pattern is not None:
            errs.append("非合成类配方不应带 pattern")

    # 非合成类输出一律物品（本批 D 无流体产出）
    if typ != "create:mechanical_crafting" and typ != "minecraft:crafting_shaped":
        pass
    if any(e[0] == "fluid" for e in recipe["outputs"]):
        errs.append("本批不支持流体产出: %r" % (recipe["outputs"],))

    # 输出条数：vanilla / Create 单输出配方只能有一条结果
    if len(recipe["outputs"]) != 1:
        errs.append("多输出未支持: %r" % (recipe["outputs"],))

    # 允许的类型
    if typ not in (
        "create:mechanical_crafting",
        "minecraft:crafting_shaped",
        "minecraft:crafting_shapeless",
        "create:compacting",
        "create:mixing",
        "create:pressing",
        "create:splashing",
        "minecraft:blasting",
    ):
        errs.append("未支持的类型: %s" % typ)

    # heat 只对 Create 处理类有效
    if recipe.get("heat") not in (None, "heated"):
        errs.append("未知 heat: %r" % recipe.get("heat"))
    if recipe.get("heat") and typ not in ("create:compacting", "create:mixing"):
        errs.append("heat 只用于 compacting/mixing，当前 type=%s" % typ)
    return errs


def build_json(recipe: dict) -> dict:
    """design 一条 → JSON dict（键顺序照现有 recipe 文件）。"""
    typ = recipe["type"]
    outs = recipe["outputs"]
    ins = recipe["inputs"]

    if typ == "create:mechanical_crafting":
        out_id, out_count = outs[0][0], int(outs[0][1])
        key_sorted = {k: _ref(recipe["key"][k]) for k in sorted(recipe["key"])}
        return {
            "type": typ,
            "accept_mirrored": False,
            "category": "misc",
            "key": key_sorted,
            "pattern": list(recipe["pattern"]),
            "result": {"count": out_count, "id": out_id},
            "show_notification": False,
        }

    if typ == "minecraft:crafting_shaped":
        out_id, out_count = outs[0][0], int(outs[0][1])
        key_in_order = {k: _ref(v) for k, v in recipe["key"].items()}
        return {
            "type": typ,
            "pattern": list(recipe["pattern"]),
            "key": key_in_order,
            "result": {"id": out_id, "count": out_count},
        }

    if typ == "minecraft:crafting_shapeless":
        out_id, out_count = outs[0][0], int(outs[0][1])
        return {
            "type": typ,
            "ingredients": _ingredient_list(ins, allow_fluid=False),
            "result": {"id": out_id, "count": out_count},
        }

    if typ in ("create:compacting", "create:mixing"):
        doc = {"type": typ}
        if recipe.get("heat"):
            doc["heat_requirement"] = recipe["heat"]
        doc["ingredients"] = _ingredient_list(ins, allow_fluid=True)
        doc["results"] = _results(outs, omit_single_count=False)
        return doc

    if typ == "create:pressing":
        return {
            "type": typ,
            "ingredients": _ingredient_list(ins, allow_fluid=False),
            "results": _results(outs, omit_single_count=True),
        }

    if typ == "create:splashing":
        # Create 6.0.10 SplashingRecipe 不接受 processing_time（自带固定时长），
        # 写了会在加载时 validation 失败；故不输出该字段。
        return {
            "type": typ,
            "ingredients": _ingredient_list(ins, allow_fluid=False),
            "results": _results(outs, omit_single_count=True),
        }

    if typ == "minecraft:blasting":
        out_id, out_count = outs[0][0], int(outs[0][1])
        if ins[0][0] == "fluid" or len(ins) != 1 or int(ins[0][1]) != 1:
            raise ValueError("blasting 只支持单条物品输入")
        return {
            "type": typ,
            "category": "misc",
            "ingredient": {"item": ins[0][0]},
            "result": {"id": out_id, "count": out_count},
            "experience": 0.1,
            "cookingtime": 100,
        }

    raise ValueError("未支持的类型: %s" % typ)


def dump_json(doc: dict) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def main():
    dd = load_design()
    D = dd.D
    print("design D 条数: %d" % len(D))
    assert len(D) == 84, "预期 D=84，实际 %d" % len(D)

    existing = set()
    for name in os.listdir(OUT_DIR):
        if name.endswith(".json"):
            existing.add(name[:-5])

    written = []
    skipped = []
    console_mids = set(ccd.console_ids())
    for recipe in D:
        rid = recipe["id"]
        if rid in RETIRED_RECIPES:
            skipped.append((rid, ["已退役（随现役方块移除，不再生成）"]))
            continue
        # 2026-12-29：craft_machine_console_* 改由 console_craft_defs 统一维护（可区分图案/序列装配），
        # 不再按 design_data 的旧 SCS/PHP/MAM 模板生成（见下方单独写盘）。
        if rid.startswith("craft_machine_console_"):
            mid = rid[len("craft_machine_console_"):]
            if mid in console_mids:
                continue
        errs = validate(recipe)
        if rid in existing:
            errs.append("目标文件已存在，不覆盖")
        if errs:
            skipped.append((rid, errs))
            continue
        try:
            doc = build_json(recipe)
            text = dump_json(doc)
            # 自检：JSON 能回读且与 dict 一致
            assert json.loads(text) == doc
        except Exception as exc:  # noqa: BLE001
            skipped.append((rid, ["生成异常: %s" % exc]))
            continue
        written.append((rid, recipe["type"], text))

    # 全部校验通过后再落盘（避免半途写一半）
    for rid, _typ, text in written:
        path = os.path.join(OUT_DIR, rid + ".json")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    # 中控台配方：统一走 console_craft_defs（幂等，只写有变化的）
    console_written = 0
    for mid in ccd.console_ids():
        rid = ccd.recipe_name(mid)
        text = dump_json(ccd.build_console(mid))
        path = os.path.join(OUT_DIR, rid + ".json")
        cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
        if cur != text:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            written.append((rid, ccd.build_console(mid)["type"], text))
            console_written += 1

    print("写入: %d 条（其中中控台 %d 条）" % (len(written), console_written))
    by_type = {}
    for _rid, typ, _t in written:
        by_type[typ] = by_type.get(typ, 0) + 1
    for typ in sorted(by_type):
        print("  %-32s %d" % (typ, by_type[typ]))
    if skipped:
        print("跳过: %d 条" % len(skipped))
        for rid, errs in skipped:
            print("  [跳过] %s: %s" % (rid, "; ".join(errs)))
        return 1
    print("跳过: 0 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
