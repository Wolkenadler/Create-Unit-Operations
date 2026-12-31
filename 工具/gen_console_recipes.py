#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_console_recipes.py —— 45 条中控台配方（craft_machine_console_*）统一写口（2026-12-29；
2026-12-31 基岩合金锻造台中控台随机器移除，46 → 45；金属链优化熔铸炉中控台移除，45 → 44；
发酵浸取罐中控台加入，44 → 45）。

真值源：工具/console_craft_defs.py（22 条 create:mechanical_crafting + 23 条 create:sequenced_assembly）。
幂等：同内容不重写；写完做全量自检（数量 / 类型 / 签名唯一 / 图案合法 / 物品存在）。
跑法：python 工具/gen_console_recipes.py
"""
import json
import os
import sys
import zipfile
import collections

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RD = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
CREATE_JAR = os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar")
CA_JAR = os.path.join(ROOT, "[机械动力：创想附加] createaddition-1.7.2.jar")

if HERE not in sys.path:
    sys.path.insert(0, HERE)
import console_craft_defs as ccd  # noqa: E402

NS = "unit_operations:"


def write_if_changed(name, doc):
    """同内容不重写；返回是否真的写了盘。"""
    path = os.path.join(RD, name + ".json")
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
    if cur == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def write_console(mid):
    """写一条中控台配方（供各专属生成器共用）；返回是否写了盘。"""
    return write_if_changed(ccd.recipe_name(mid), ccd.build_console(mid))


def write_consoles(mids):
    return sum(1 for mid in mids if write_console(mid))


# ── 自检 ────────────────────────────────────────────────────────────────────

def _item_registry():
    uo = {os.path.basename(p)[:-5] for p in
          os.listdir(os.path.join(ASSETS, "models", "item")) if p.endswith(".json")}
    ext = set()
    for jar, ns in ((CREATE_JAR, "create"), (CA_JAR, "createaddition")):
        if not os.path.isfile(jar):
            continue
        with zipfile.ZipFile(jar) as z:
            for n in z.namelist():
                if n.startswith("assets/%s/models/item/" % ns) and n.endswith(".json"):
                    ext.add(ns + ":" + n[len("assets/%s/models/item/" % ns):-5])
    return uo, ext


def _check_item(rid, uo, ext):
    if rid.startswith(NS):
        return rid[len(NS):] in uo
    if rid.startswith("minecraft:"):
        return True
    return rid in ext


def _mc_ingredients(doc):
    out = []
    for row in doc["pattern"]:
        for ch in row:
            if ch == " ":
                continue
            out.append(doc["key"][ch]["item"])
    return out


def _seq_ingredients(doc):
    out = [doc["ingredient"]["item"]]
    for step in doc["sequence"]:
        ing = step["ingredients"]
        for extra in ing[1:]:
            if "item" in extra:
                out.append(extra["item"])
    return out


def recipe_signature(doc):
    if doc["type"] == "create:mechanical_crafting":
        ins = tuple(sorted(_mc_ingredients(doc)))
    else:
        ins = tuple(sorted(_seq_ingredients(doc)))
        ins = (doc["ingredient"]["item"], ins,
               tuple(s["type"] for s in doc["sequence"]), doc["loops"])
    return (doc["type"], ins, doc["result"]["id"] if "result" in doc else doc["results"][0]["id"])


def validate(docs):
    errs = []
    if len(docs) != 45:
        errs.append("中控台数量 %d != 45（2026-12-31 起：移除 bedrock_forge 与 melting_furnace 中控台，加入 fermenter 中控台）" % len(docs))
    uo, ext = _item_registry()
    sigs = collections.defaultdict(list)
    seq_starts = collections.defaultdict(list)
    mc_patterns = collections.defaultdict(list)
    for mid, doc in sorted(docs.items()):
        t = doc["type"]
        out_id = doc["result"]["id"] if "result" in doc else doc["results"][0]["id"]
        if out_id != NS + "machine_console_" + mid:
            errs.append("%s 产物 id 不对: %s" % (mid, out_id))
        if t == "create:mechanical_crafting":
            pat, key = doc["pattern"], doc["key"]
            widths = {len(r) for r in pat}
            if len(widths) != 1:
                errs.append("%s pattern 非矩形" % mid)
            used = set()
            for r in pat:
                for ch in r:
                    if ch == " ":
                        continue
                    if ch not in key:
                        errs.append("%s pattern 字符 %r 不在 key" % (mid, ch))
                    used.add(ch)
            for ch in key:
                if ch not in used:
                    errs.append("%s key %r 未使用" % (mid, ch))
            for it in _mc_ingredients(doc):
                if not _check_item(it, uo, ext):
                    errs.append("%s 引用了不存在的物品 %s" % (mid, it))
            mc_patterns[tuple(pat)].append(mid)
        elif t == "create:sequenced_assembly":
            if doc["ingredient"].get("item") is None:
                errs.append("%s 缺 ingredient" % mid)
            if doc["transitional_item"].get("id") != ccd.TRANSITIONAL:
                errs.append("%s transitional_item 不对" % mid)
            if not _check_item(ccd.TRANSITIONAL, uo, ext):
                errs.append("transitional_item 不存在: %s" % ccd.TRANSITIONAL)
            if not doc["sequence"]:
                errs.append("%s 序列为空" % mid)
            if doc["loops"] < 1:
                errs.append("%s loops < 1" % mid)
            # 🔴 用户要求：序列装配不要超过 7 步（单次 sequence ≤7 且 loops×步数 ≤7）。
            if len(doc["sequence"]) > 7:
                errs.append("%s 单次 sequence 步数 %d > 7" % (mid, len(doc["sequence"])))
            if doc["loops"] * len(doc["sequence"]) > 7:
                errs.append("%s 总步数 loops×len(sequence)=%d×%d=%d > 7"
                            % (mid, doc["loops"], len(doc["sequence"]),
                               doc["loops"] * len(doc["sequence"])))
            for step in doc["sequence"]:
                if step["type"] not in ("create:deploying", "create:pressing",
                                        "create:filling", "create:cutting"):
                    errs.append("%s 非法序列步骤类型 %s" % (mid, step["type"]))
                if step["ingredients"][0].get("item") != ccd.TRANSITIONAL:
                    errs.append("%s 步骤首料不是 transitional item" % mid)
                for r in step["results"]:
                    if r.get("id") != ccd.TRANSITIONAL:
                        errs.append("%s 步骤产物不是 transitional item" % mid)
                if step["type"] == "create:deploying":
                    if len(step["ingredients"]) != 2:
                        errs.append("%s deploying 步骤材料数不对" % mid)
                    elif not _check_item(step["ingredients"][1].get("item"), uo, ext):
                        errs.append("%s deploying 引用了不存在的物品 %s"
                                    % (mid, step["ingredients"][1].get("item")))
                if step["type"] == "create:filling":
                    fl = step["ingredients"][1].get("fluid", "")
                    if not (fl.startswith("minecraft:") or fl.startswith(NS)
                            or fl.startswith("create:")):
                        errs.append("%s filling 流体 id 可疑: %s" % (mid, fl))
            for it in _seq_ingredients(doc):
                if not _check_item(it, uo, ext):
                    errs.append("%s 引用了不存在的物品 %s" % (mid, it))
            seq_starts[doc["ingredient"]["item"]].append(mid)
        else:
            errs.append("%s 未知类型 %s" % (mid, t))
        sigs[recipe_signature(doc)].append(mid)

    dups = [v for v in sigs.values() if len(v) > 1]
    if dups:
        errs.append("重复签名: %r" % dups)
    for it, mids in seq_starts.items():
        if len(mids) > 1:
            errs.append("序列装配起始料重复 %s: %r" % (it, mids))
    # 机械合成图案允许偶尔同形不同料，但这里要求全部两两不同（可读性更强）
    for pat, mids in mc_patterns.items():
        if len(mids) > 1:
            errs.append("机械合成图案重复 %r: %r" % (pat, mids))
    return errs


def main():
    docs = {mid: ccd.build_console(mid) for mid in ccd.console_ids()}
    errs = validate(docs)
    if errs:
        for e in errs:
            print("[自检失败]", e)
        return 1
    n = sum(1 for mid in ccd.console_ids() if write_console(mid))
    by_type = collections.Counter(d["type"] for d in docs.values())
    print("中控台配方 %d 条：create:mechanical_crafting=%d · create:sequenced_assembly=%d；本次写入 %d"
          % (len(docs), by_type["create:mechanical_crafting"],
             by_type["create:sequenced_assembly"], n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
