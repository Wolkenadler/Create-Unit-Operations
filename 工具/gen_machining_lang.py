#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_machining_lang.py —— 机床 / 车床重置 2 台的研究节点 / JEI 信息 / 手册标题 lang 键（2026-12-28）。

只插入缺失键（不重写既有键），另有 OVERWRITE_KEYS 白名单（手册机床 / 车床页的标题）。
  · gui.unit_operations.research_node.<mid>.{title,sub,desc}（zh 取自 research_tree_data.NODE_DEFS）
  · jei.unit_operations.info.<mid>.1（中控台 JEI 信息页）
  · gui.unit_operations.manual.machine.<mid>（手册机器页标题：manual.machine_tool / manual.lathe 旧键值覆盖）
  · manual.machine_tool.l1..l7 / manual.lathe.l1..l6（手册正文整页重写为 v5 重置后的口径；
    键集合不变，OVERWRITE_KEYS 白名单内允许覆盖）
跑法：python 工具/gen_machining_lang.py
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

MIDS = ["lathe", "machine_tool"]

EN_NODE = {
    "lathe": (
        "Lathe", "Turning · spindle / lead screw",
        "The Engine Lathe (7×3×3, P1) turns iron ingots into round machine parts (3 machine recipes: 2 iron ingots → spindle unit; iron ingot + andesite alloy → ball screw; iron ingot → 2 spindle blanks; 80–100 ticks · 2400–3000 FE · 32 SU). Three prerequisites = stress + FE + cutting fluid: coolant or water enters through the FLUID_IN port on the back (250 mB per batch; water costs 8×), a turning tool goes in the tool slot (coolant: 1000 uses / water: 50 uses), and the machine pauses (keeping progress) when fluid or the tool is missing. Console sample = Create shaft, center = iron sheet / andesite alloy. The spindle unit is the centre ingredient of the Horizontal Milling Machine console; the ball screw is needed for its work table."),
    "machine_tool": (
        "Horizontal Milling Machine", "Milling flat surfaces / slots · machine parts",
        "The Horizontal Milling Machine (5×4×4, P2) hangs a horizontal spindle head with an arbor and disc cutter from an overarm and mills parts on a full-width T-slot table (4 machine recipes: 2 iron sheets → machine bed; 2 iron sheets + andesite alloy → machine column; 2 iron sheets + ball screw → work table; spindle unit + 2 iron sheets → spindle headstock; 120 ticks · 4800 FE · 48 SU each). Three prerequisites = stress + FE + cutting fluid: coolant or water enters through the FLUID_IN port on the back (500 mB per batch; water costs 8×), a milling cutter goes in the tool slot (coolant: 1000 uses / water: 50 uses), and the machine pauses (keeping progress) when fluid or the tool is missing. Console sample = spindle unit (from the Lathe), center = work table."),
}

ZH_JEI = {
    "lathe": "车床（7×3×3，P1）：把铁锭车成回转体机件，3 条机器配方（铁锭×2 → 主轴单元；铁锭 + 安山合金 → 滚珠丝杠；铁锭 → 主轴坯×2；80–100 刻 · 2400–3000 FE · 32 SU）。三前置 = 应力 + FE + 冷却液：冷却液 250 mB/批（可用水替代，8 倍耗量），刀头槽放车刀（冷却液 1000 次 / 水 50 次）；缺液或缺刀头停机并保留进度。控制器 (3,0,2) 朝南；FE 西 (0,0,0)、应力东 (6,0,0)、冷却液入口 (3,0,0) 朝北；物品进 (0,0,2) 朝南 / 物品出 (6,0,2) 朝南。蓝图「车床蓝图.nbt」。",
    "machine_tool": "卧式铣床（5×4×4，P2）：立柱 + 前伸横梁吊住卧式主轴头，圆盘铣刀在 5 格连纹 T 型槽工作台上铣削，4 条机器配方（铁板×2 → 床身；铁板×2 + 安山合金 → 立柱；铁板×2 + 滚珠丝杠 → 工作台；主轴单元 + 铁板×2 → 主轴箱；各 120 刻 · 4800 FE · 48 SU）。三前置 = 应力 + FE + 冷却液：冷却液 500 mB/批（可用水替代，8 倍耗量），刀头槽放铣刀（冷却液 1000 次 / 水 50 次）；缺液或缺刀头停机并保留进度。控制器 (2,0,3) 朝南；FE 西 (0,0,0)、应力东 (4,0,0)、冷却液入口 (2,0,0) 朝北；物品进 (0,0,3) 朝南 / 物品出 (4,0,3) 朝南。蓝图「卧式铣床蓝图.nbt」。",
}

EN_JEI = {
    "lathe": "Engine Lathe (7×3×3, P1): turns iron ingots into round machine parts — 3 machine recipes (2 iron ingots → spindle unit; iron ingot + andesite alloy → ball screw; iron ingot → 2 spindle blanks; 80–100 ticks · 2400–3000 FE · 32 SU). Three prerequisites = stress + FE + cutting fluid: 250 mB coolant per batch (water may substitute at 8× consumption), turning tool in the tool slot (1000 uses with coolant / 50 with water); missing fluid or tool pauses the machine and keeps progress. Controller (3,0,2) south; FE west (0,0,0), STRESS east (6,0,0), coolant inlet (3,0,0) north; item in (0,0,2) / out (6,0,2) south. Blueprint: 车床蓝图.nbt.",
    "machine_tool": "Horizontal Milling Machine (5×4×4, P2): a column + overarm hang a horizontal spindle head with arbor and disc cutter over a 5-cell T-slot table — 4 machine recipes (2 iron sheets → machine bed; 2 iron sheets + andesite alloy → machine column; 2 iron sheets + ball screw → work table; spindle unit + 2 iron sheets → spindle headstock; 120 ticks · 4800 FE · 48 SU each). Three prerequisites = stress + FE + cutting fluid: 500 mB coolant per batch (water may substitute at 8× consumption), milling cutter in the tool slot (1000 uses with coolant / 50 with water); missing fluid or tool pauses the machine and keeps progress. Controller (2,0,3) south; FE west (0,0,0), STRESS east (4,0,0), coolant inlet (2,0,0) north; item in (0,0,3) / out (4,0,3) south. Blueprint: 卧式铣床蓝图.nbt.",
}

MANUAL_TITLE_ZH = {"lathe": "车床 7×3×3", "machine_tool": "卧式铣床 5×4×4"}
MANUAL_TITLE_EN = {"lathe": "Engine Lathe 7×3×3", "machine_tool": "Horizontal Milling Machine 5×4×4"}

# 手册正文（键集合不变：manual.lathe.l1..l6 / manual.machine_tool.l1..l7）
MANUAL_ZH = {
    "manual.lathe.l1": "7×3×3 长床身车床：底层铺满钢灰槽钢地台（dz:steel），北排是 6 格石墨挡屑护板 + 顶上 6 格折板檐，中排是 7 格连纹床身 lb（导轨 + 正面丝杠），床头后排靠一台驱动电机。",
    "manual.lathe.l2": "床身上从左到右：主轴箱 lh、卡盘 lc、大拖板 / 方刀架 ls、尾座 lt；北面护板各格朝北、折板檐 dg:graphite:S 高边朝北压在墙顶，整条床身朝东西铺。",
    "manual.lathe.l3": "地上放下中控台（machine_console_lathe）朝南，其余按蓝图「车床蓝图.nbt」或逐格摆件凑齐 7×3×3；成型后中控台变钢灰。",
    "manual.lathe.l4": "接口：物品进在南面最西 (0,0,2)、中控台在南面居中 (3,0,2)、物品出在南面最东 (6,0,2)；FE 从西后角 (0,0,0) 进、应力从东后角 (6,0,0) 进、冷却液入口（FLUID_IN）在底座北排正中 (3,0,0) 朝北，都要接标准端口。",
    "manual.lathe.l5": "界面开中控台（车床专用面板）：4 入 4 出 + 刀头槽；三前置 = 应力 32 SU + FE（3000 / 100 刻）+ 冷却液：冷却液 250 mB/批（可用水替代，×8 耗量=2000 mB/批）。刀头槽放车刀：用冷却液 1 个刀头 1000 次，用水只 50 次（每批磨损 20）。缺液 / 缺刀头停机并保留进度，补上后续跑。",
    "manual.lathe.l6": "产出的主轴单元是卧式铣床中控台的中心料，滚珠丝杠是铣床工作台的原料；研究树里车床在冶金分支 P1，前置 = 基础计算 + 化学工程（冷却液 chem_pool_coolant 在化学工程解锁）；车刀合成随车床节点解锁。",
    "manual.machine_tool.l1": "5×4×4 立柱式卧式铣床：底层钢灰槽钢地台（dz:steel），前排是 5 格连纹 T 型槽工作台 mt，中排是左侧进给箱 mf + 居中升降膝座 mk，后排是立柱脚 mb + 驱动电机 dy:S（出轴朝东对柱脚）。",
    "manual.machine_tool.l2": "立柱 mb 竖叠三格（y=1..3）在 (2,*,0)；y=3 从柱顶向南前伸两格横梁 ma（(2,3,1)/(2,3,2)），横梁下吊架正对 y=2 的主轴头 ms（(2,2,2)）——卧式刀杆 + 圆盘铣刀悬在工作台正上方 1px。",
    "manual.machine_tool.l3": "地上放下中控台（machine_console_machine_tool）朝南，其余按蓝图「卧式铣床蓝图.nbt」或逐格摆件凑齐 5×4×4；成型后中控台变钢灰。",
    "manual.machine_tool.l4": "接口：物品进在南面最西 (0,0,3)、中控台在南面居中 (2,0,3)、物品出在南面最东 (4,0,3)；FE 从西后角 (0,0,0) 进、应力从东后角 (4,0,0) 进、冷却液入口（FLUID_IN）在底座北排正中 (2,0,0) 朝北，都要接标准端口。",
    "manual.machine_tool.l5": "界面开中控台（铣床专用面板）：4 入 4 出 + 刀头槽；三前置 = 应力 48 SU + FE（4800 / 120 刻）+ 冷却液：冷却液 500 mB/批（可用水替代，×8 耗量=4000 mB/批，正好一罐）。刀头槽放铣刀（合成随铣床节点解锁）：用冷却液 1 个刀头 1000 次，用水只 50 次。缺液 / 缺刀头停机并保留进度，补上后续跑。",
    "manual.machine_tool.l6": "中控台中心料是车床产出的主轴单元（研究树里卧式铣床在车床之后，P2）；床身在车床中控台 / 铣床自身中控台配方里也用作结构件。",
    "manual.machine_tool.l7": "冷却液由 Create 加热搅拌 chem_pool_coolant 产出（水 1000 mB + 磷酸 250 mB + 甲醇 1，加热，100 刻 → 冷却液 1000 mB；2026-12-30 由化学池迁回 Create 搅拌）；水可直接灌入冷却液入口作低配替代但耗量 ×8、刀头磨损 ×20。旧 3×2×2 的 machine_tool / lathe 方块与零件件已整体退役，旧过热闩不再存在。",
}
MANUAL_EN = {
    "manual.lathe.l1": "7×3×3 long-bed engine lathe: y=0 is a full steel channel deck (dz:steel); the back row (z=0) is six graphite chip-guard blocks with six folded-roof caps on top, the middle row is a 7-cell connected bed lb (guideways + lead screw), and a drive motor sits behind the headstock.",
    "manual.lathe.l2": "On the bed from west to east: headstock lh, three-jaw chuck lc, carriage / tool post ls, tailstock lt. The back guard faces north; the folded roof dg:graphite:S has its high edge on the north side over the wall top; the bed runs along east-west.",
    "manual.lathe.l3": "Place the controller (machine_console_lathe) facing south, then build the rest of the 7×3×3 from blueprint 车床蓝图.nbt or block by block; the console turns steel when the structure forms.",
    "manual.lathe.l4": "Ports: item in south-west (0,0,2), controller centre-south (3,0,2), item out south-east (6,0,2); FE enters at the west back corner (0,0,0), STRESS at the east back corner (6,0,0) and the coolant inlet (FLUID_IN) sits in the middle of the back floor row (3,0,0) facing north — all through standard ports.",
    "manual.lathe.l5": "Open the console (dedicated lathe panel): 4 in / 4 out + tool slot. Three prerequisites = 32 SU stress + FE (3000 per 100 ticks) + cutting fluid: 250 mB coolant per batch (water may substitute at 8× = 2000 mB per batch). Put a turning tool in the tool slot: 1000 batches with coolant, only 50 with water (−20 wear per batch). Missing fluid or tool pauses the machine and keeps progress; refill and it resumes.",
    "manual.lathe.l6": "Spindle units are the centre ingredient of the Horizontal Milling Machine console and ball screws feed its work table; in the research tree the Lathe sits in the metal branch at P1 with prerequisites basic_computing + chemical_engineering (coolant chem_pool_coolant unlocks in chemical_engineering); the turning tool craft unlocks with the lathe node.",
    "manual.machine_tool.l1": "5×4×4 column-type horizontal milling machine: steel channel deck (dz:steel) at y=0; a 5-cell connected T-slot table mt in front (z=2), feed gearbox mf + knee mk in the middle row (z=1), column foot mb + drive motor dy:S in the back row (z=0).",
    "manual.machine_tool.l2": "The column mb stacks three cells (y=1..3) at (2,*,0); at y=3 the overarm ma projects two cells south ((2,3,1)/(2,3,2)) and its hanger holds the spindle head ms at (2,2,2) — the horizontal arbor and disc cutter hang 1px above the table.",
    "manual.machine_tool.l3": "Place the controller (machine_console_machine_tool) facing south, then build the rest of the 5×4×4 from blueprint 卧式铣床蓝图.nbt or block by block; the console turns steel when the structure forms.",
    "manual.machine_tool.l4": "Ports: item in south-west (0,0,3), controller centre-south (2,0,3), item out south-east (4,0,3); FE enters at the west back corner (0,0,0), STRESS at the east back corner (4,0,0) and the coolant inlet (FLUID_IN) sits in the middle of the back floor row (2,0,0) facing north — all through standard ports.",
    "manual.machine_tool.l5": "Open the console (dedicated milling panel): 4 in / 4 out + tool slot. Three prerequisites = 48 SU stress + FE (4800 per 120 ticks) + cutting fluid: 500 mB coolant per batch (water may substitute at 8× = 4000 mB per batch, exactly one tank). Put a milling cutter in the tool slot (craft unlocks with the machine_tool node): 1000 batches with coolant, only 50 with water. Missing fluid or tool pauses the machine and keeps progress; refill and it resumes.",
    "manual.machine_tool.l6": "The console's centre ingredient is the spindle unit made by the Lathe (the milling machine sits after the Lathe in the research tree, P2); the machine bed is also used as a structure part in both consoles' recipes.",
    "manual.machine_tool.l7": "Coolant is made by Create heated mixing (chem_pool_coolant: water 1000 mB + phosphoric acid 250 mB + methanol 1, heated, 100 ticks → coolant 1000 mB; moved from the chemistry pool to Create mixing on 2026-12-30); water can be poured straight into the coolant inlet as a low-grade substitute, but it is consumed 8× faster and wears the tool 20× faster. The old 3×2×2 machine_tool / lathe blocks and part blocks are fully retired; the old overheat latch no longer exists.",
}


def load_node_defs():
    spec = importlib.util.spec_from_file_location("rtd", os.path.join(HERE, "research_tree_data.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {d[0]: d for d in mod.NODE_DEFS}


OVERWRITE_KEYS = set()
for _mid in MIDS:
    OVERWRITE_KEYS |= {
        "jei.unit_operations.info." + _mid + ".1",
        "gui.unit_operations.manual.machine." + _mid,
        "gui.unit_operations.research_node." + _mid + ".title",
        "gui.unit_operations.research_node." + _mid + ".sub",
        "gui.unit_operations.research_node." + _mid + ".desc",
    }
OVERWRITE_KEYS |= set(MANUAL_ZH)
# 化学工程节点说明（2026-12-28：加 1 条化学池冷却液配方）也要与 research_tree_data 同步
OVERWRITE_KEYS.add("gui.unit_operations.research_node.chemical_engineering.desc")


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
        json.loads(s)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    return changed


# 机床专用面板 / 冷却液 / 刀头 lang 键（只插缺失键，不覆盖既有键）。
GUI_ZH = {
    "gui.unit_operations.machining.tool_label": "刀头",
    "gui.unit_operations.machining.coolant_none": "无冷却液",
    "gui.unit_operations.machining.coolant_water_fmt": "%s（×8 耗液 · ×20 磨损）",
    "gui.unit_operations.machining.rpm": "转速",
    "gui.unit_operations.machining.rpm_fmt": "%s RPM",
    "gui.unit_operations.machining.rpm_ok": "应力达标",
    "gui.unit_operations.machining.rpm_low": "应力 / 转速不足",
    "gui.unit_operations.machining.rpm_none": "无应力",
    "gui.unit_operations.machining.tool_uses": "刀头耐久",
    "gui.unit_operations.machining.tool_uses_fmt": "%s / %s 次",
    "gui.unit_operations.machining.tool_none": "缺刀头",
    "gui.unit_operations.machining.title.lathe": "车床 · LATHE",
    "gui.unit_operations.machining.title.machine_tool": "卧式铣床 · MILL",
    "tooltip.unit_operations.gas_machine.status.paused_coolant": "缺冷却液 / 水（停机，进度保留）",
    "tooltip.unit_operations.gas_machine.status.paused_tool": "缺刀头（停机，进度保留）",
    "tooltip.unit_operations.gas_machine.input_coolant": "冷却液 / 水",
    "tooltip.unit_operations.gas_machine.tool": "刀头: %s（剩 %s 次）",
    "tooltip.unit_operations.gas_machine.tool_missing": "刀头: 未放",
}
GUI_EN = {
    "gui.unit_operations.machining.tool_label": "Tool",
    "gui.unit_operations.machining.coolant_none": "No coolant",
    "gui.unit_operations.machining.coolant_water_fmt": "%s (8× fluid, 20× tool wear)",
    "gui.unit_operations.machining.rpm": "Speed",
    "gui.unit_operations.machining.rpm_fmt": "%s RPM",
    "gui.unit_operations.machining.rpm_ok": "Stress OK",
    "gui.unit_operations.machining.rpm_low": "Stress / speed too low",
    "gui.unit_operations.machining.rpm_none": "No stress",
    "gui.unit_operations.machining.tool_uses": "Tool life",
    "gui.unit_operations.machining.tool_uses_fmt": "%s / %s uses",
    "gui.unit_operations.machining.tool_none": "No tool",
    "gui.unit_operations.machining.title.lathe": "Lathe",
    "gui.unit_operations.machining.title.machine_tool": "Milling Machine",
    "tooltip.unit_operations.gas_machine.status.paused_coolant": "No coolant / water (paused, progress kept)",
    "tooltip.unit_operations.gas_machine.status.paused_tool": "No tool head (paused, progress kept)",
    "tooltip.unit_operations.gas_machine.input_coolant": "Coolant / water",
    "tooltip.unit_operations.gas_machine.tool": "Tool: %s (%s uses left)",
    "tooltip.unit_operations.gas_machine.tool_missing": "Tool: empty",
}


def main():
    defs = load_node_defs()
    zh_add, en_add = [], []
    for mid in MIDS:
        d = defs[mid]
        _id, title, sub, _branch, _rank, _pre, _sample, _machine, desc, _gate = d
        pfx = "gui.unit_operations.research_node." + mid
        zh_add += [(pfx + ".title", title), (pfx + ".sub", sub), (pfx + ".desc", desc)]
        et, es, ed = EN_NODE[mid]
        en_add += [(pfx + ".title", et), (pfx + ".sub", es), (pfx + ".desc", ed)]
        zh_add += [("jei.unit_operations.info." + mid + ".1", ZH_JEI[mid]),
                   ("gui.unit_operations.manual.machine." + mid, MANUAL_TITLE_ZH[mid])]
        en_add += [("jei.unit_operations.info." + mid + ".1", EN_JEI[mid]),
                   ("gui.unit_operations.manual.machine." + mid, MANUAL_TITLE_EN[mid])]
    for k, v in MANUAL_ZH.items():
        zh_add.append((k, v))
        en_add.append((k, MANUAL_EN[k]))
    chem_desc = defs["chemical_engineering"][8]
    zh_add.append(("gui.unit_operations.research_node.chemical_engineering.desc", chem_desc))
    for k, v in GUI_ZH.items():
        zh_add.append((k, v))
    for k, v in GUI_EN.items():
        en_add.append((k, v))
    a1 = insert_keys(os.path.join(LANG_DIR, "zh_cn.json"), zh_add)
    a2 = insert_keys(os.path.join(LANG_DIR, "en_us.json"), en_add)
    print("machining lang: zh +%d en +%d" % (a1, a2))


if __name__ == "__main__":
    main()
