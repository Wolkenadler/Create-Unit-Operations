# -*- coding: utf-8 -*-
"""生成 预览/研究界面-20261230/tree-data.js（幂等）。

数据源（只读）：
  src/main/resources/data/unit_operations/research_tree.json
  src/main/resources/assets/unit_operations/lang/zh_cn.json

用法：python 预览/研究界面-20261230/gen_preview.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TREE_JSON = ROOT / "src/main/resources/data/unit_operations/research_tree.json"
LANG_JSON = ROOT / "src/main/resources/assets/unit_operations/lang/zh_cn.json"
OUT = HERE / "tree-data.js"

LANES = [
    {"id": "root", "zh": "基础/起点", "en": "START", "color": "#e8f4ff"},
    {"id": "chem", "zh": "化工与电解", "en": "CHEM", "color": "#5fd6e8"},
    {"id": "gas", "zh": "气体化工", "en": "GAS", "color": "#8c9eff"},
    {"id": "metal", "zh": "冶金与材料", "en": "METAL", "color": "#ffb86b"},
    {"id": "fab", "zh": "硅片前道", "en": "FAB", "color": "#4da8ff"},
    {"id": "mask", "zh": "掩模与光刻", "en": "MASK", "color": "#c792ea"},
    {"id": "back", "zh": "后道封装", "en": "BACK", "color": "#7ee0a8"},
]

# 本模组 lang 里没有的外来物品（Create / Create Addition）中文名
EXTERNAL_ITEM_NAMES = {
    "create:polished_rose_quartz": "抛光玫瑰石英",
    "create:propeller": "螺旋桨",
    "create:shaft": "传动杆",
    "createaddition:gold_wire": "金导线",
}


BAD_BRIEF = ("2026", "审计", "批迁", "配方", "待后续", "迁回", "整罐深冷", "历史沿革")


def brief(desc: str, sub: str) -> str:
    """从长描述里取一句简短说明：去括号、取首句、限 48 字；含开发批注的回落副题。"""
    s = re.sub(r"（[^（）]*）", "", desc or "")
    s = re.sub(r"\([^()]*\)", "", s)
    s = s.split("。")[0].split("；")[0].strip(" ：:，,")
    if not s or len(s) < 6 or any(b in s for b in BAD_BRIEF):
        return sub
    s = s.replace("+ ", "+").strip()
    return s if len(s) <= 48 else s[:47].rstrip("、， /") + "…"


def item_name(item_id: str | None, lang: dict) -> str:
    if not item_id:
        return ""
    if item_id in EXTERNAL_ITEM_NAMES:
        return EXTERNAL_ITEM_NAMES[item_id]
    ns, path = item_id.split(":", 1)
    for prefix in ("item.", "block."):
        v = lang.get(f"{prefix}{ns}.{path}")
        if v:
            return v
    return path.replace("_", " ")


def main() -> None:
    tree = json.loads(TREE_JSON.read_text(encoding="utf-8"))
    lang = json.loads(LANG_JSON.read_text(encoding="utf-8"))
    raw_nodes = tree["nodes"]
    by_id = {n["id"]: n for n in raw_nodes}

    nodes = []
    for n in raw_nodes:
        cost = n.get("cost") or {}
        unlock = n.get("unlock") or {}
        machine = unlock.get("machine")
        recipes = list(unlock.get("recipes") or [])
        item = cost.get("item")
        nodes.append({
            "id": n["id"],
            "title": n["title"],
            "sub": n.get("sub") or "",
            "brief": brief(n.get("desc") or "", n.get("sub") or ""),
            "key": (n.get("gate") or "").strip()[:76],
            "stage": n.get("stage") or "",
            "branch": n.get("branch") or "",
            "rank": n.get("rank", 0),
            "root": bool(n.get("root")),
            "prereq": list(n.get("prereq") or []),
            "cost": {
                "cards": cost.get("cards", 0),
                "fe": cost.get("fe", 0),
                "seconds": cost.get("seconds", 0),
                "item": item or "",
                "itemName": item_name(item, lang),
            },
            "unlock": {
                "machine": machine or "",
                "machineName": by_id.get(n["id"], {}).get("title", "") if machine else "",
                "recipes": recipes,
            },
            "pos": {"col": n["pos"]["col"], "row": n["pos"]["row"]},
        })

    data = {
        "meta": {
            "version": tree.get("version", 1),
            "root": tree.get("root", ""),
            "nodeCount": len(nodes),
            "researchCount": sum(1 for n in nodes if not n["root"]),
            "lanes": LANES,
        },
        "nodes": nodes,
    }
    text = "/* 自动生成：gen_preview.py（数据源 research_tree.json + zh_cn.json，勿手改） */\n"
    text += "window.RESEARCH_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}  nodes={len(nodes)}  bytes={OUT.stat().st_size}")


if __name__ == "__main__":
    main()
