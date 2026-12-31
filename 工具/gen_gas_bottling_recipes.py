#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_gas_bottling_recipes.py —— 灌装台（bottling_station）38 条机器配方生成器。

口径（方案 §7.5 + 第 4 期任务书）：
  · 纯气灌装 18 条：gas_bottle_fill_<species>
      输入：空瓶（bottle_empty: true）+ inputs.gases [该物种 1000]
      输出：满瓶（fluid=<该物种>, amount=1000）
      ticks 40 / fe 400 / stress 16 / heat "—"
  · 纯气放气 18 条：gas_bottle_drain_<species>
      输入：满瓶（bottle_fluid=<该物种>）
      输出：空瓶 + outputs.gases [该物种 1000]
      ticks 20 / fe 200 / stress 8 / heat "—"
  · 混合气灌装 / 放气各 1 条：gas_bottle_fill_mixed_gas / gas_bottle_drain_mixed_gas
      （输入 mixed_gas 无 comp = 任意成分；输出 mixed_gas 无 comp = 继承成分）
  合计 38 条；物种清单从 GasSpeciesRegistry.java 解析（18 种），新增物种重跑即可。

跑法：python 工具/gen_gas_bottling_recipes.py
"""
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REGISTRY = os.path.join(
    ROOT, "src", "main", "java", "com", "rog", "unit_operations",
    "gas", "thermo", "GasSpeciesRegistry.java")
RECIPE_DIR = os.path.join(
    ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")

EXPECTED_SPECIES = 18
EXPECTED_TOTAL = 38
NS = "unit_operations:"
BOTTLE = "unit_operations:gas_bottle"
MIXED = "unit_operations:mixed_gas"

FILL_TICKS, FILL_FE, FILL_STRESS = 40, 400, 16
DRAIN_TICKS, DRAIN_FE, DRAIN_STRESS = 20, 200, 8


def load_species():
    src = io.open(REGISTRY, encoding="utf-8").read()
    ids = re.findall(r'new GasSpecies\(\s*"(unit_operations:[a-z_]+)"', src)
    # 保持注册顺序、去重
    out = []
    for gid in ids:
        if gid not in out:
            out.append(gid)
    assert len(out) == EXPECTED_SPECIES, (len(out), out)
    return out


def fill_recipe(species):
    return {
        "type": "unit_operations:machine_recipe",
        "machine": "bottling_station",
        "inputs": {
            "items": [
                {"item": BOTTLE, "bottle_empty": True},
            ],
            "gases": [
                {"gas": species, "amount": 1000},
            ],
        },
        "outputs": {
            "items": [
                {"id": BOTTLE, "count": 1, "fluid": species, "amount": 1000},
            ],
        },
        "ticks": FILL_TICKS,
        "fe": FILL_FE,
        "stress": FILL_STRESS,
        "heat": "—",
    }


def drain_recipe(species):
    return {
        "type": "unit_operations:machine_recipe",
        "machine": "bottling_station",
        "inputs": {
            "items": [
                {"item": BOTTLE, "bottle_fluid": species},
            ],
        },
        "outputs": {
            "items": [
                {"id": BOTTLE, "count": 1},
            ],
            "gases": [
                {"gas": species, "amount": 1000},
            ],
        },
        "ticks": DRAIN_TICKS,
        "fe": DRAIN_FE,
        "stress": DRAIN_STRESS,
        "heat": "—",
    }


def build_all():
    species = load_species()
    out = {}
    for sp in species:
        short = sp[len(NS):]
        out["gas_bottle_fill_" + short] = fill_recipe(sp)
        out["gas_bottle_drain_" + short] = drain_recipe(sp)
    out["gas_bottle_fill_mixed_gas"] = fill_recipe(MIXED)
    out["gas_bottle_drain_mixed_gas"] = drain_recipe(MIXED)
    assert len(out) == EXPECTED_TOTAL, len(out)
    return out


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def verify(out):
    assert len(out) == EXPECTED_TOTAL
    for rid, doc in out.items():
        assert doc["type"] == "unit_operations:machine_recipe"
        assert doc["machine"] == "bottling_station"
        assert doc["heat"] == "—"
        path = os.path.join(RECIPE_DIR, rid + ".json")
        with open(path, "r", encoding="utf-8") as f:
            disk = json.load(f)
        assert disk == doc, "读回不一致: " + rid
        if "_fill_" in rid:
            assert doc["ticks"] == FILL_TICKS and doc["fe"] == FILL_FE
            assert doc["stress"] == FILL_STRESS
            ins = doc["inputs"]
            assert ins["items"][0] == {"item": BOTTLE, "bottle_empty": True}
            assert ins["gases"][0]["amount"] == 1000
            assert "comp" not in ins["gases"][0]
            o = doc["outputs"]["items"][0]
            assert o["id"] == BOTTLE and o["count"] == 1 and o["amount"] == 1000
            assert "comp" not in o
            assert o["fluid"] == ins["gases"][0]["gas"]
        else:
            assert doc["ticks"] == DRAIN_TICKS and doc["fe"] == DRAIN_FE
            assert doc["stress"] == DRAIN_STRESS
            ins = doc["inputs"]
            assert ins["items"][0]["item"] == BOTTLE
            bf = ins["items"][0]["bottle_fluid"]
            assert doc["outputs"]["items"][0] == {"id": BOTTLE, "count": 1}
            g = doc["outputs"]["gases"][0]
            assert g["gas"] == bf and g["amount"] == 1000
            assert "comp" not in g


def main():
    out = build_all()
    plan = {rid: dump(doc) for rid, doc in out.items()}
    written = []
    for rid, text in sorted(plan.items()):
        path = os.path.join(RECIPE_DIR, rid + ".json")
        old = None
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                old = f.read()
        if old != text:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            written.append(rid)
    verify(out)
    # 幂等：二次构建逐字节一致
    out2 = build_all()
    assert {rid: dump(doc) for rid, doc in out2.items()} == plan
    print("灌装台配方：%d 条（fill %d / drain %d）；本次写入 %d" % (
        len(out), sum(1 for k in out if "_fill_" in k),
        sum(1 for k in out if "_drain_" in k), len(written)))
    print("OK: 读回校验 / 幂等校验通过")


if __name__ == "__main__":
    main()
