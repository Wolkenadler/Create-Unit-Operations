#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链 F3 · 配方自检（2026-11-21）
====================================

八项检查（全部离线可跑，不需要启动游戏）：

  1. 配方目录里所有 .json 都能解析；
  2. 所有 `unit_operations:<id>` 物品引用都能在
     `src/main/resources/assets/unit_operations/models/item/<id>.json` 找到；
  3. 所有 `process_station` 的 `station` 都在 StationKind 的 19 个短键里；
  4. `tier_op` / `layer_op` 值合法；
  5. `chance`（工位 + Create 产物）都在 0..1；
  6. 划片配方 `result_count` == `LithographyProcess.DICE_PER_WAFER[tier]`；
  7. 未出现 `create:sequenced_assembly` / `incomplete_assembly`；
     配料里没有 `{"id": ...}`（2026-11-21 实机崩溃的根因）；
  8. 首块手搓三件中间物没有任何 `unit_operations:process_station` 配方引用。

🔴 档位表 / 层数表 / 良品率表 / 19 个工位短键都直接从 Java 源文件解析，
不在这里另抄一份 —— 与运行时同一真值点。

跑法： python 工具/check_fab_recipes.py
退出码：0 = 全过；1 = 至少一项失败。
"""

import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data",
                          "unit_operations", "recipe")
ITEM_MODEL_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                              "unit_operations", "models", "item")
STATION_KIND_JAVA = os.path.join(
    ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block",
    "StationKind.java")
LITHO_PROCESS_JAVA = os.path.join(
    ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block",
    "LithographyProcess.java")

NS = "unit_operations"

VALID_TIER_OPS = {"NONE", "COPY", "SET", "CHIP_TIER"}
VALID_LAYER_OPS = {"NONE", "COPY", "NEXT", "SET"}

HANDCRAFT_ONLY = (
    "unit_operations:high_purity_quartz",
    "unit_operations:hand_polished_substrate",
    "unit_operations:hand_coated_blank",
)

failures = []


def fail(check, msg):
    failures.append((check, msg))


def read_java(path):
    with open(path, "r", encoding="utf-8") as fp:
        return fp.read()


def parse_station_keys():
    """从 StationKind.java 解析 19 个配方短键。"""
    src = read_java(STATION_KIND_JAVA)
    # ARC_FURNACE("arc", "arc_furnace", PowerKind.ENERGY, Animation.ARC)
    found = re.findall(
        r'[A-Z_]+\(\s*"([a-z_]+)"\s*,\s*"[a-z_]+"\s*,\s*PowerKind\.',
        src)
    return found


def parse_int_array(src, name):
    m = re.search(r'\b%s\s*=\s*\{([^}]*)\}' % name, src, re.S)
    if not m:
        raise RuntimeError("Java 里找不到 %s" % name)
    return [int(x.strip()) for x in m.group(1).split(",") if x.strip()]


def parse_double_array(src, name):
    m = re.search(r'\b%s\s*=\s*\{([^}]*)\}' % name, src, re.S)
    if not m:
        raise RuntimeError("Java 里找不到 %s" % name)
    return [float(x.strip()) for x in m.group(1).split(",") if x.strip()]


def parse_string_array(src, name):
    m = re.search(r'\b%s\s*=\s*\{([^}]*)\}' % name, src, re.S)
    if not m:
        raise RuntimeError("Java 里找不到 %s" % name)
    return re.findall(r'"([^"]+)"', m.group(1))


def load_recipes():
    """读 recipe 目录下全部 .json；返回 [(filename, data)]。"""
    out = []
    for name in sorted(os.listdir(RECIPE_DIR)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(RECIPE_DIR, name)
        try:
            with open(path, "r", encoding="utf-8") as fp:
                out.append((name, json.load(fp)))
        except (OSError, ValueError) as exc:
            fail(1, "%s 不是合法 JSON：%s" % (name, exc))
    return out


def walk_strings(node):
    """递归产出节点里的全部字符串。"""
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for v in node:
            yield from walk_strings(v)
    elif isinstance(node, dict):
        for v in node.values():
            yield from walk_strings(v)


def iter_ingredient_lists(node):
    """递归产出每一处 `ingredients` 列表（Create / 合成台 / 工位配方）。"""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "ingredients" and isinstance(value, list):
                yield value
            else:
                yield from iter_ingredient_lists(value)
    elif isinstance(node, list):
        for value in node:
            yield from iter_ingredient_lists(value)


def collect_item_refs(node, out):
    """收集物品引用：任何 `"item"` 值 / `"id"` 值；跳过 `"fluid"`。

    🔴 2026-11-22（R1 岩石底座）：Create 的**流体产物**也写成
    `{"id": "<fluid>", "amount": N}`，没有 `fluid` 键。它和物品产物一样落在
    `results` 数组里，但 `id` 指的是流体、没有 `models/item`。判据必须跳过
    「同一对象里带 amount 的 id」—— 物品产物从不带 amount（数量走 count）。
    """
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("item", "id") and isinstance(value, str):
                if key == "id" and "amount" in node:
                    continue  # 流体产物（id + amount），不是物品
                out.add(value)
            else:
                collect_item_refs(value, out)
    elif isinstance(node, list):
        for value in node:
            collect_item_refs(value, out)


def collect_ps_item_refs(recipe):
    """process_station 的物品引用（ingredients / result / byproduct / fail_result）。"""
    out = set()
    for ing in recipe.get("ingredients", []):
        if isinstance(ing, dict) and isinstance(ing.get("item"), str):
            out.add(ing["item"])
    for key in ("result", "byproduct", "fail_result"):
        value = recipe.get(key)
        if isinstance(value, str):
            out.add(value)
    return out


def main():
    station_keys = parse_station_keys()
    if len(station_keys) != 19:
        fail(3, "StationKind 解析出 %d 个短键（应为 19）：%s"
             % (len(station_keys), station_keys))

    litho_src = read_java(LITHO_PROCESS_JAVA)
    layers = parse_int_array(litho_src, "LAYERS")
    dice = parse_int_array(litho_src, "DICE_PER_WAFER")
    inspect_yield = parse_double_array(litho_src, "INSPECT_YIELD")
    test_yield = parse_double_array(litho_src, "TEST_YIELD")
    tier_keys = parse_string_array(litho_src, "TIER_KEYS")

    recipes = load_recipes()
    if not recipes:
        fail(1, "recipe 目录里没有配方")

    # ── 检查 1 已在 load_recipes 里做 ─────────────────────────────────────

    # ── 检查 2：物品引用都能找到模型 ─────────────────────────────────────
    model_names = {os.path.splitext(n)[0]
                   for n in os.listdir(ITEM_MODEL_DIR)
                   if n.endswith(".json")}
    all_item_refs = set()
    for name, data in recipes:
        refs = set()
        collect_item_refs(data, refs)
        if data.get("type") == "unit_operations:process_station":
            refs |= collect_ps_item_refs(data)
        for ref in refs:
            if ref.startswith(NS + ":"):
                all_item_refs.add(ref)
    missing = sorted(ref for ref in all_item_refs
                     if ref.split(":", 1)[1] not in model_names)
    for ref in missing:
        fail(2, "%s 没有 models/item 模型" % ref)

    # ── 检查 3/4/5/6/8：逐条 process_station ─────────────────────────────
    saw_recipes = 0
    for name, data in recipes:
        if data.get("type") != "unit_operations:process_station":
            continue

        station = data.get("station")
        if station not in station_keys:
            fail(3, "%s: 未知 station=%r" % (name, station))

        tier_op = data.get("tier_op", "NONE")
        layer_op = data.get("layer_op", "NONE")
        if tier_op not in VALID_TIER_OPS:
            fail(4, "%s: 非法 tier_op=%r" % (name, tier_op))
        if layer_op not in VALID_LAYER_OPS:
            fail(4, "%s: 非法 layer_op=%r" % (name, layer_op))

        if "chance" in data:
            chance = data["chance"]
            if not isinstance(chance, (int, float)) or not (0.0 <= chance <= 1.0):
                fail(5, "%s: chance=%r 不在 0..1" % (name, chance))

        # 划片：subject = passivated_wafer，count 必须等于该档 DICE_PER_WAFER
        ings = data.get("ingredients", [])
        subject = ings[0].get("item") if ings and isinstance(ings[0], dict) else None
        if station == "saw" and subject == uo("passivated_wafer"):
            saw_recipes += 1
            tier = data.get("tier")
            if not isinstance(tier, int) or not (0 <= tier < len(dice)):
                fail(6, "%s: 划片缺合法 tier=%r" % (name, tier))
            else:
                expected = dice[tier]
                got = data.get("result_count", 1)
                if got != expected:
                    fail(6, "%s: result_count=%r，DICE_PER_WAFER[%d]=%d"
                         % (name, got, tier, expected))

        # 手搓三件中间物不许出现在任何机器工位配方里
        ps_refs = collect_ps_item_refs(data)
        for handcraft in HANDCRAFT_ONLY:
            if handcraft in ps_refs:
                fail(8, "%s: 机器工位引用了手搓中间物 %s"
                     % (name, handcraft))

    if saw_recipes != len(tier_keys):
        fail(6, "划片配方 %d 条（应为 %d 条）" % (saw_recipes, len(tier_keys)))

    # ── 检查 5（Create 产物 chance）──────────────────────────────────────
    for name, data in recipes:
        if data.get("type") == "unit_operations:process_station":
            continue
        for result in data.get("results", []):
            if isinstance(result, dict) and "chance" in result:
                chance = result["chance"]
                if not isinstance(chance, (int, float)) or not (0.0 <= chance <= 1.0):
                    fail(5, "%s: 产物 chance=%r 不在 0..1" % (name, chance))

    # ── 检查 7：旧序列装配 / 过渡物彻底消失；配料不得用 id ────────────────
    #  2026-12-30：中控台改造 —— craft_machine_console_*.json 允许 create:sequenced_assembly
    #  （24 条，过渡件 unit_operations:machine_base_assembly），其余配方仍禁止。
    for name, data in recipes:
        text = json.dumps(data, ensure_ascii=False)
        if "sequenced_assembly" in text:
            if name.startswith("craft_machine_console_") and data.get("type") == "create:sequenced_assembly":
                trans = data.get("transitional_item")
                if not (isinstance(trans, dict)
                        and trans.get("id") == "unit_operations:machine_base_assembly"):
                    fail(7, "%s: 序列装配过渡件不是 machine_base_assembly" % name)
                # 🔴 用户要求：序列装配不要超过 7 步（单次 sequence ≤7 且 loops×步数 ≤7）。
                seq = data.get("sequence", [])
                loops = data.get("loops", 1)
                if len(seq) > 7 or loops * len(seq) > 7:
                    fail(7, "%s: 序列装配步数超限 len(sequence)=%d × loops=%d（上限 7）"
                         % (name, len(seq), loops))
            else:
                fail(7, "%s: 仍出现 create:sequenced_assembly" % name)
        if "incomplete_assembly" in text:
            fail(7, "%s: 仍出现 incomplete_assembly" % name)
        # 🔴 2026-11-21 实机崩溃：步骤 ingredients 写成 {"id": ...} ⇒
        #    Create 解析成空配料表 ⇒ 越界。这里守住「配料只能是 item / fluid / tag」。
        for ingredients in iter_ingredient_lists(data):
            for ing in ingredients:
                if isinstance(ing, dict) and "id" in ing and "item" not in ing:
                    fail(7, "%s: ingredients 里出现 id（应为 item）: %r"
                         % (name, ing))
        if data.get("type") == "unit_operations:process_station":
            for ing in data.get("ingredients", []):
                if not (isinstance(ing, dict) and "item" in ing):
                    fail(7, "%s: process_station 配料必须是 {item: ...}: %r"
                         % (name, ing))

    # ── 附带：档位表本身的一致性（Java 真值点自洽）──────────────────────
    if len(tier_keys) != len(layers) or len(tier_keys) != len(dice):
        fail(6, "TIER_KEYS / LAYERS / DICE_PER_WAFER 长度不一致")
    if len(tier_keys) != len(inspect_yield) or len(tier_keys) != len(test_yield):
        fail(5, "TIER_KEYS / INSPECT_YIELD / TEST_YIELD 长度不一致")

    # ── 输出 ──────────────────────────────────────────────────────────────
    checks = {
        1: "所有 JSON 合法",
        2: "物品引用都有 models/item 模型",
        3: "station 都在 19 个短键里",
        4: "tier_op / layer_op 合法",
        5: "chance 都在 0..1",
        6: "划片 result_count == DICE_PER_WAFER[tier]",
        7: "无 sequenced_assembly（中控台除外且 ≤7 步）/ incomplete_assembly / 配料 id",
        8: "手搓三件中间物只走合成台",
    }
    failed_ids = {f[0] for f in failures}
    print("配方文件总数：%d（其中 process_station %d 条）"
          % (len(recipes),
             sum(1 for _, d in recipes
                 if d.get("type") == "unit_operations:process_station")))
    print("工位短键：%d 个；档位：%s；层数：%s；每片裸片：%s"
          % (len(station_keys), "/".join(tier_keys),
             "/".join(str(x) for x in layers),
             "/".join(str(x) for x in dice)))
    for idx in sorted(checks):
        if idx in failed_ids:
            print("[FAIL] %d. %s" % (idx, checks[idx]))
        else:
            print("[PASS] %d. %s" % (idx, checks[idx]))
    if failures:
        print("\n失败明细：")
        for check, msg in failures:
            print("  - [%d] %s" % (check, msg))
        return 1
    print("\n全部 %d 项通过。" % len(checks))
    return 0


def uo(short):
    return "%s:%s" % (NS, short)


if __name__ == "__main__":
    sys.exit(main())
