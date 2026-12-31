#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_fermenter_lang.py —— 发酵浸取罐（fermenter）的物品 / 中控台 / 研究节点 / JEI lang 键生成器（2026-12-31）。

只插入缺失键（不重写既有键）；OVERWRITE_KEYS 白名单里的键（仅本机自己的键）允许以本脚本为准覆盖：
  · gui.unit_operations.jei.machine_recipe.fermenter（JEI 配方分类标题）
  · block.unit_operations.machine_console_fermenter / item.unit_operations.machine_console_fermenter
  · item.unit_operations.wheat_protein / item.unit_operations.caffeine_extract
  · jei.unit_operations.info.fermenter.1（中控台 JEI 信息页）
  · gui.unit_operations.research_node.fermenter.{title,sub,desc}
      （zh 优先取 工具/research_tree_data.py 的 NODE_DEFS 里已追加的 fermenter 节点；
        若节点尚未追加则用本脚本内置文本；en 用内置译文）
  · gui.unit_operations.manual.machine.fermenter（手册机器页标题，备用）

新增键数：中英各 10 条（共 20）。
跑法：python 工具/gen_fermenter_lang.py
"""
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang")

MID = "fermenter"
CID = "machine_console_" + MID

ZH_FALLBACK = (
    "发酵浸取罐",
    "发酵浸取 · 蛋白与咖啡因",
    "发酵浸取罐（5×5×4）在 3×3 敞口槽里用加热 + 搅拌把原料发酵/浸取成中间体（2 条机器配方："
    "小麦×2 + 水 1000 mB → 小麦蛋白×1，100 刻 · 2400 FE · 16 SU；可可豆×4 + 乙醇×1 → "
    "咖啡因浸膏×1，100 刻 · 3200 FE · 16 SU；均为加热档，FE 充足即加热）。"
    "中控台走暖白搪瓷 + 黄铜箍 + 玻璃视窗（琥珀发酵液）。",
)

EN_NODE = (
    "Fermentation Leaching Vat",
    "Fermentation & leaching · protein and caffeine",
    "The Fermentation Leaching Vat (5×5×4) ferments and leaches raw materials into intermediates "
    "in a 3×3 open vat with heat and agitation (2 machine recipes: 2 wheat + 1000 mB water → "
    "1 wheat protein, 100 ticks · 2400 FE · 16 SU; 4 cocoa beans + 1 ethanol → 1 caffeine extract, "
    "100 ticks · 3200 FE · 16 SU; both heated, satisfied by FE supply). Console: warm white enamel "
    "+ brass bands + glass window (amber fermentation broth).",
)

ZH_JEI = (
    "发酵浸取罐（5×5×4）：3×3 敞口发酵浸取槽 + 加热搅拌，2 条机器配方——小麦×2 + 水 1000 mB → "
    "小麦蛋白×1（100 刻 · 2400 FE · 16 SU · 加热）；可可豆×4 + 乙醇×1 → 咖啡因浸膏×1"
    "（100 刻 · 3200 FE · 16 SU · 加热）。配方在本机自己的 JEI 配方分类里，对着中控台按 U 查看。"
    "控制器 (2,0,4) 朝南；FE 东 (4,0,0)、应力西 (0,0,2)、液体进东 (4,0,3)；物品进 (1,0,4) / "
    "物品出 (3,0,4) 朝南。蓝图「发酵浸取罐蓝图.nbt」。"
)

EN_JEI = (
    "Fermentation Leaching Vat (5×5×4): a 3×3 open fermentation/leaching vat with heat and "
    "agitation, 2 machine recipes — 2 wheat + 1000 mB water → 1 wheat protein (100 ticks · 2400 FE · "
    "16 SU · heated); 4 cocoa beans + 1 ethanol → 1 caffeine extract (100 ticks · 3200 FE · 16 SU · "
    "heated). Recipes live in this machine's own JEI recipe category - press U on its console. "
    "Controller (2,0,4) south; FE east (4,0,0), STRESS west (0,0,2), FLUID_IN east (4,0,3); item in "
    "(1,0,4) / out (3,0,4) south. Blueprint: 发酵浸取罐蓝图.nbt."
)


def load_node_defs():
    spec = importlib.util.spec_from_file_location("rtd", os.path.join(HERE, "research_tree_data.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {d[0]: d for d in mod.NODE_DEFS}


OVERWRITE_KEYS = {
    "gui.unit_operations.jei.machine_recipe." + MID,
    "block.unit_operations." + CID,
    "item.unit_operations." + CID,
    "item.unit_operations.wheat_protein",
    "item.unit_operations.caffeine_extract",
    "gui.unit_operations.manual.machine." + MID,
    "jei.unit_operations.info." + MID + ".1",
    "gui.unit_operations.research_node." + MID + ".title",
    "gui.unit_operations.research_node." + MID + ".sub",
    "gui.unit_operations.research_node." + MID + ".desc",
}


def insert_keys(path, additions):
    s = open(path, encoding="utf-8").read()
    changed = 0
    for key, val in additions:
        kjson = json.dumps(key, ensure_ascii=False)
        vjson = json.dumps(val, ensure_ascii=False)
        if kjson in s:
            if key in OVERWRITE_KEYS:
                pat = re.compile(re.escape(kjson)
                                 + r'(\s*:\s*)("(?:[^"\\]|\\.)*")')
                m = pat.search(s)
                if m is not None and m.group(2) != vjson:
                    s = s[:m.start(2)] + vjson + s[m.end(2):]
                    changed += 1
            continue
        j = s.rstrip().rfind("}")
        prefix = s[:j].rstrip()
        if not prefix.endswith(","):
            prefix += ","
        s = prefix + "\n  %s: %s\n" % (kjson, vjson) + s[j:]
        changed += 1
    if changed:
        json.loads(s)  # 插完必须仍是合法 JSON
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    return changed


def main():
    zh_title, zh_sub, zh_desc = ZH_FALLBACK
    try:
        d = load_node_defs().get(MID)
    except Exception:
        d = None
    if d is not None:
        # (id, 标题, 副题, 分支, rank, 前置, 样件, machine, 说明, 门槛)
        zh_title, zh_sub, zh_desc = d[1], d[2], d[8]
    pfx = "gui.unit_operations.research_node." + MID
    zh_add = [
        ("gui.unit_operations.jei.machine_recipe." + MID, "机器配方 · 发酵浸取罐"),
        ("block.unit_operations." + CID, "发酵浸取罐中控台"),
        ("item.unit_operations." + CID, "发酵浸取罐中控台"),
        ("item.unit_operations.wheat_protein", "小麦蛋白"),
        ("item.unit_operations.caffeine_extract", "咖啡因浸膏"),
        (pfx + ".title", zh_title),
        (pfx + ".sub", zh_sub),
        (pfx + ".desc", zh_desc),
        ("jei.unit_operations.info." + MID + ".1", ZH_JEI),
        ("gui.unit_operations.manual.machine." + MID, "发酵浸取罐 5×5×4"),
    ]
    en_add = [
        ("gui.unit_operations.jei.machine_recipe." + MID,
         "Machine Recipe · Fermentation Leaching Vat"),
        ("block.unit_operations." + CID, "Fermentation Leaching Vat Console"),
        ("item.unit_operations." + CID, "Fermentation Leaching Vat Console"),
        ("item.unit_operations.wheat_protein", "Wheat Protein"),
        ("item.unit_operations.caffeine_extract", "Caffeine Extract"),
        (pfx + ".title", EN_NODE[0]),
        (pfx + ".sub", EN_NODE[1]),
        (pfx + ".desc", EN_NODE[2]),
        ("jei.unit_operations.info." + MID + ".1", EN_JEI),
        ("gui.unit_operations.manual.machine." + MID, "Fermentation Leaching Vat 5×5×4"),
    ]
    assert len(zh_add) == 10 and len(en_add) == 10
    a1 = insert_keys(os.path.join(LANG_DIR, "zh_cn.json"), zh_add)
    a2 = insert_keys(os.path.join(LANG_DIR, "en_us.json"), en_add)
    print("fermenter lang: zh +%d en +%d (10 keys each)" % (a1, a2))


if __name__ == "__main__":
    main()
