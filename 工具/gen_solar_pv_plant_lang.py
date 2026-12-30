# -*- coding: utf-8 -*-
"""
工具/gen_solar_pv_plant_lang.py —— 太阳能光伏电站（solar_pv_plant）lang 写入（2026-12-29）。

只追加 / 更新以下键（两份 lang 同步；其它键原样保留，幂等）：
  · gui.unit_operations.research_node.solar_power.{title,sub,desc}（zh 逐字取 research_tree_data.NODE_DEFS）
  · jei.unit_operations.info.solar_pv_plant.1
  · gui.unit_operations.manual.machine.solar_pv_plant
  · manual.solar_pv_plant.l1..l8
  · 既有研究说明里的节点 / 门禁数字同步（62→63 节点 / 61→62 可研 / 372→373 门禁 / 43→44 中控台 / 52→53 合成）

跑法：python 工具/gen_solar_pv_plant_lang.py（幂等；只写有变化的文件）
"""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang")

_spec = importlib.util.spec_from_file_location("research_tree_data", os.path.join(HERE, "research_tree_data.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)
_NODE = {d[0]: d for d in D.NODE_DEFS}["solar_power"]
TITLE_ZH, SUB_ZH, DESC_ZH = _NODE[1], _NODE[2], _NODE[8]

TITLE_EN = "Solar Photovoltaic Power Plant"
SUB_EN = "PV canopy · 65,536 FE/t peak · crops ×2"
DESC_EN = (
    "The Solar Photovoltaic Power Plant (solar_pv_plant, 9×5×7, P3, 103 non-air / 212 air) is a flat-roof PV "
    "canopy on four corner columns: y=0 four corner foot cells ((0,0,6) controller facing south / (8,0,6) FE port "
    "facing east / (0,0,0)(8,0,0) warm-porcelain decks), y=1..2 four corner v5s_spv_trestle (8 cells), y=3 "
    "steel-grey support ring v5k_deck (28 cells), y=4 thin panels (63 cells: 56 v5s_spv_panel + 7 "
    "v5s_spv_panel_end), with 212 open air cells under the canopy (y=0 59 / y=1 59 / y=2 59 / y=3 35). It "
    "generates purely from sunlight with zero input: t = dayTime % 24000 (0 sunrise 06:00 · 6000 noon 12:00 · "
    "12000 sunset 18:00); for 0 ≤ t < 12000, P(t) = round(65,536 × sin²(π·t / 12000)) FE/t, otherwise 0; key "
    "points 0 / 32,768 (09:00) / 49,152 (10:00) / 61,146 (11:00) / 65,536 (12:00) / 32,768 (15:00) / 0 / 0; "
    "daily total ≈ 393,216,000 FE/day, 24h average 16,384 FE/t (= 2× thermal power 8,192, = fuel cell 16,384; "
    "noon peak 65,536 = 8× thermal / 4× fuel cell). Internal output-only FE buffer 262,144 FE "
    "(GeneratorEnergyStorage); FE is exported via the outward blue FE port machine_fe_port, at most 65,536 FE/t "
    "extracted (noon full buffer drains in 4 ticks). 5-state priority: UNFORMED → OCCLUDED (any non-air block "
    "above a panel cell in the same column) → NIGHT → FE_FULL → RUNNING; when the buffer is full nothing is "
    "injected but the GUI still shows P(t), and noon is RUNNING labelled Noon peak. While formed, every tick "
    "each immature crop in the 212 open cells under the canopy gets an extra randomTick with probability "
    "3/4096 (growth ×2, agrivoltaics). Only 2 interfaces: CONTROLLER (0,0,6) south "
    "(machine_console_solar_pv_plant) + FE (8,0,6) east; no item / fluid / stress / gas ports. 3 v5s_spv_* "
    "dedicated parts (spv_panel / spv_panel_end / spv_trestle) + generic v5k_deck×28 / v5k_deck_porcelain×2. "
    "Console is Create sequenced assembly (start: monocrystal silicon ingot x1, loops 1 (5 steps: 4 deploys + 1 press): "
    "deploy steel cabinet / screen / silicon wafer / control PCB, then press; transitional item machine_base_assembly); blueprint 太阳能光伏电站蓝图.nbt."
)

JEI_ZH = (
    "太阳能光伏电站（solar_pv_plant，9×5×7，控制器 (0,0,6) 朝南，FE 口 (8,0,6) 朝东）：不是 machine_recipe 机器，只靠太阳发电、零消耗。"
    "t = dayTime % 24000，0 ≤ t < 12000 时 P(t) = round(65,536 × sin²(π·t / 12000)) FE/t，夜间 0；"
    "关键点 06:00→0 / 09:00→32,768 / 10:00→49,152 / 11:00→61,146 / 12:00→65,536（峰值 = 8× 火电 8,192 = 4× 燃料电池 16,384）/ 15:00→32,768 / 18:00→0；"
    "日总 ≈ 393,216,000 FE/日，24h 均摊 16,384 FE/t。内部只出不进 FE 缓冲 262,144 FE（每刻最多被抽走 65,536 FE/t，正午满缓冲 4 刻抽空）。"
    "5 态：未成型 / 遮挡 / 夜间 / 缓冲满 / 运行中（缓冲满仍显示 P(t)，正午标「正午峰值」）；"
    "成型后棚下 212 格开放区每株未成熟作物每刻 +3/4096 概率追加一次 randomTick（生长 ×2）。仅 2 接口（控制器 + FE），无物品 / 流体 / 应力 / 气体口。"
)
JEI_EN = (
    "Solar Photovoltaic Power Plant (solar_pv_plant, 9×5×7, controller at (0,0,6) facing south, FE port at "
    "(8,0,6) facing east): not a machine_recipe machine - it generates purely from sunlight with zero input. "
    "t = dayTime % 24000; for 0 ≤ t < 12000, P(t) = round(65,536 × sin²(π·t / 12000)) FE/t, 0 at night; key "
    "points 06:00→0 / 09:00→32,768 / 10:00→49,152 / 11:00→61,146 / 12:00→65,536 (peak = 8× thermal 8,192 = "
    "4× fuel cell 16,384) / 15:00→32,768 / 18:00→0; daily total ≈ 393,216,000 FE/day, 24h average 16,384 "
    "FE/t. Internal output-only FE buffer 262,144 FE (at most 65,536 FE/t extracted; noon full buffer drains "
    "in 4 ticks). 5 states: UNFORMED / OCCLUDED / NIGHT / FE_FULL / RUNNING (FE_FULL still shows P(t); noon "
    "labelled Noon peak); while formed, each immature crop in the 212 open cells under the canopy gets an "
    "extra randomTick with probability 3/4096 per tick (growth ×2). Only 2 interfaces (controller + FE); no "
    "item / fluid / stress / gas ports."
)

MANUAL_TITLE_ZH = "太阳能光伏电站 9×5×7"
MANUAL_TITLE_EN = "Solar Photovoltaic Power Plant 9×5×7"

MANUAL_ZH = [
    "总览：太阳能光伏电站（solar_pv_plant，9×5×7，P3）是四角柱水平平顶光伏棚，非空气 103 / 空气 212（y=0 四角柱脚 4 格、y=1..2 四角支架 8 格、y=3 钢灰承托环 28 格、y=4 薄板 63 格；棚下开放空气 212 格：y=0 59 / y=1 59 / y=2 59 / y=3 35）。只靠太阳发电、零消耗，不烧料、不加水、无应力口；控制器 machine_console_solar_pv_plant 在 (0,0,6) 朝南，FE 口在 (8,0,6) 朝东。",
    "发电公式：t = dayTime % 24000（0 日出 06:00 · 6000 正午 12:00 · 12000 日落 18:00）；0 ≤ t < 12000 时 P(t) = round(65,536 × sin²(π·t / 12000)) FE/t，夜间为 0。关键点：06:00 → 0、09:00 → 32,768、10:00 → 49,152、11:00 → 61,146、12:00 → 65,536（峰值 = 8× 火电 8,192 / 4× 燃料电池 16,384）、15:00 → 32,768、18:00 → 0。日总 ≈ 393,216,000 FE/日，24h 均摊 16,384 FE/t（= 火电 8,192 的 2×）。",
    "缓冲与输出：内部只出不进 FE 缓冲 262,144 FE（GeneratorEnergyStorage，不能当电池回灌），FE 经朝外蓝色 FE 口 machine_fe_port (8,0,6) 朝东输出，每刻最多可被抽走 65,536 FE/t（正午满缓冲 4 刻抽空）。",
    "5 态与优先级：未成型 UNFORMED → 遮挡 OCCLUDED → 夜间 NIGHT → 缓冲满 FE_FULL → 运行中 RUNNING；任一光伏板格正上方同列更高处有非空气方块即判遮挡（须露天）。缓冲满时不注入但面板仍按公式显示当前发电量 P(t)；正午 P = 65,536 仍为运行中并标注「正午峰值」。",
    "棚下作物加速：成型时每 tick 对棚下 212 格开放区（y=0..3 的布局 AIR 格）每株未成熟作物（CropBlock / StemBlock / NetherWartBlock）以 3/4096 概率追加一次 randomTick（= 16³ 子区块随机刻选取概率的 3 倍）⇒ 棚下作物生长速度 ×2；只要求成型，与遮挡 / 缓冲 / 日夜无关（作物自身仍按光照生长）；未成型不触发。",
    "端口（正面朝南）：仅 2 个接口——控制器 CONTROLLER (0,0,6) 朝南、FE (8,0,6) 朝东；无物品口、无液体口、无气体口、无应力口。底座四角：(0,0,0)(8,0,0) 为 v5k_deck_porcelain 暖瓷地台。",
    "结构与部件：3 件 v5s_spv_* 专属件（spv_panel 光伏板·标准段×56 / spv_panel_end 光伏板·汇流端×7 / spv_trestle 高架支架×8）+ 通用件 v5k_deck（钢灰承托环 y=3）×28 / v5k_deck_porcelain（柱脚 y=0）×2；中控台 Create 序列装配：起始 单晶硅锭×1 → 部署 钢柜体 / 显示屏 / 硅片 / control_pcb → 压片（1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）。",
    "面板 / 护目镜 / 蓝图：中控台专用面板显示当前发电量（FE/t，正午标峰值）、内部电池、时间（24h 制）与 5 态状态灯，护目镜与潜行右键显示状态摘要；蓝图「太阳能光伏电站蓝图.nbt」；研究节点 solar_power（metal · P3 · rank 6，16 卡 / 24,000 FE / 150 s，前置 氢氧燃料电池发电机组 + 直拉单晶炉 + 10μm 制程 + 抛光机，样件 硅片）。",
]

MANUAL_EN = [
    "Overview: the Solar Photovoltaic Power Plant (solar_pv_plant, 9×5×7, P3) is a flat-roof PV canopy on four corner columns, 103 non-air / 212 air (y=0 four corner foot cells, y=1..2 four corner trestles 8 cells, y=3 steel-grey support ring 28 cells, y=4 thin panels 63 cells; 212 open air cells under the canopy: y=0 59 / y=1 59 / y=2 59 / y=3 35). It generates purely from sunlight with zero input - no fuel, no water, no stress port; the controller machine_console_solar_pv_plant sits at (0,0,6) facing south and the FE port at (8,0,6) facing east.",
    "Generation formula: t = dayTime % 24000 (0 sunrise 06:00 · 6000 noon 12:00 · 12000 sunset 18:00); for 0 ≤ t < 12000, P(t) = round(65,536 × sin²(π·t / 12000)) FE/t, 0 at night. Key points: 06:00 → 0, 09:00 → 32,768, 10:00 → 49,152, 11:00 → 61,146, 12:00 → 65,536 (peak = 8× thermal 8,192 / 4× fuel cell 16,384), 15:00 → 32,768, 18:00 → 0. Daily total ≈ 393,216,000 FE/day, 24h average 16,384 FE/t (= 2× thermal 8,192).",
    "Buffer and output: internal output-only FE buffer 262,144 FE (GeneratorEnergyStorage, cannot be recharged like a battery); FE is exported via the outward blue FE port machine_fe_port (8,0,6) facing east, at most 65,536 FE/t extracted (noon full buffer drains in 4 ticks).",
    "5 states and priority: UNFORMED → OCCLUDED → NIGHT → FE_FULL → RUNNING; any non-air block above a panel cell in the same column counts as occluded (must be open sky). When the buffer is full nothing is injected but the GUI still shows P(t); at noon P = 65,536 is still RUNNING and labelled Noon peak.",
    "Crop acceleration under the canopy: while formed, every tick each immature crop (CropBlock / StemBlock / NetherWartBlock) in the 212 open cells under the canopy (layout AIR cells at y=0..3) gets an extra randomTick with probability 3/4096 (= 3× the 16³ sub-chunk random-tick selection probability) ⇒ crop growth ×2; only requires the structure to be formed, independent of occlusion / buffer / day-night (crops still grow by their own light); not applied when unformed.",
    "Ports (front faces south): only 2 interfaces - controller CONTROLLER (0,0,6) south, FE (8,0,6) east; no item / fluid / gas / stress ports. Base corners: (0,0,0)(8,0,0) are v5k_deck_porcelain warm-porcelain decks.",
    "Structure and parts: 3 v5s_spv_* dedicated parts (spv_panel ×56 / spv_panel_end ×7 / spv_trestle ×8) + generic v5k_deck (steel-grey support ring y=3) ×28 / v5k_deck_porcelain (corner feet y=0) ×2; console is Create sequenced assembly: start monocrystal silicon ingot x1, loops 1 deploying steel cabinet / screen / silicon wafer / control_pcb, then press (5 steps: 4 deploys + 1 press; transitional item machine_base_assembly).",
    "GUI / goggles / blueprint: the dedicated console screen shows current output (FE/t, peak labelled at noon), internal battery, time (24h) and 5-state lamps; goggles and sneak-right-click show a status summary; blueprint 太阳能光伏电站蓝图.nbt; research node solar_power (metal · P3 · rank 6, 16 cards / 24,000 FE / 150 s, prerequisites fuel cell plant + crystal puller + 10μm tier + polisher, sample silicon wafer).",
]

NS = "gui.unit_operations.research_node.solar_power."
JEI = "jei.unit_operations.info.solar_pv_plant.1"
MAN_T = "gui.unit_operations.manual.machine.solar_pv_plant"

ZH_ADD = {
    NS + "title": TITLE_ZH,
    NS + "sub": SUB_ZH,
    NS + "desc": DESC_ZH,
    JEI: JEI_ZH,
    MAN_T: MANUAL_TITLE_ZH,
}
EN_ADD = {
    NS + "title": TITLE_EN,
    NS + "sub": SUB_EN,
    NS + "desc": DESC_EN,
    JEI: JEI_EN,
    MAN_T: MANUAL_TITLE_EN,
}
for i, v in enumerate(MANUAL_ZH, 1):
    ZH_ADD["manual.solar_pv_plant.l%d" % i] = v
for i, v in enumerate(MANUAL_EN, 1):
    EN_ADD["manual.solar_pv_plant.l%d" % i] = v

UPDATES = {
    "zh_cn": [
        ("manual.research_system.l1",
         "研究科技树共 62 个节点：起点 1 个 + 可研究 61 个",
         "研究科技树共 63 个节点：起点 1 个 + 可研究 62 个"),
        ("manual.research_system.l21",
         "和 52 条合成配方（43 条中控台 / 终端机械合成 + 9 条芯片应用）",
         "和 53 条合成配方（44 条中控台 / 终端机械合成 + 9 条芯片应用）"),
        ("manual.research_system.l21",
         "当前门禁 372 条 = 320 专有配方 + 43 中控台 / 终端 + 9 芯片应用。",
         "当前门禁 373 条 = 320 专有配方 + 44 中控台 / 终端 + 9 芯片应用。"),
        ("manual.research_desk.l3",
         "全部 61 个可研节点都能研",
         "全部 62 个可研节点都能研"),
        ("manual.research_desk.l3",
         "研究树仍 62 节点 / 372 门禁",
         "研究树仍 63 节点 / 373 门禁"),
    ],
    "en_us": [
        ("manual.research_system.l1",
         "has 62 nodes: 1 root + 61 researchable nodes",
         "has 63 nodes: 1 root + 62 researchable nodes"),
        ("manual.research_system.l21",
         "the 52 crafting recipes (43 console/terminal mechanical crafts + 9 chip applications)",
         "the 53 crafting recipes (44 console/terminal mechanical crafts + 9 chip applications)"),
        ("manual.research_system.l21",
         "Current gating is 372 recipes = 320 exclusive recipes + 43 consoles/terminals + 9 chip applications.",
         "Current gating is 373 recipes = 320 exclusive recipes + 44 consoles/terminals + 9 chip applications."),
        ("manual.research_desk.l3",
         "all 61 researchable nodes (rank 1-6)",
         "all 62 researchable nodes (rank 1-6)"),
        ("manual.research_desk.l3",
         "(tree stays 62 nodes / 372 gates)",
         "(tree stays 63 nodes / 373 gates)"),
    ],
}


def jstr(s):
    return json.dumps(s, ensure_ascii=False)


def patch_file(name, add, updates):
    path = os.path.join(LANG, name + ".json")
    text = open(path, encoding="utf-8").read()
    data = json.loads(text)
    changed = False
    for key, old, new in updates:
        cur = data.get(key)
        if cur is None:
            raise SystemExit("missing key to update: %s in %s" % (key, name))
        if cur == new or old not in cur:
            continue
        new_full = cur.replace(old, new, 1)
        raw_old = jstr(key) + ": " + jstr(cur)
        raw_new = jstr(key) + ": " + jstr(new_full)
        if raw_old not in text:
            raise SystemExit("raw old line not found: %s in %s" % (key, name))
        text = text.replace(raw_old, raw_new, 1)
        data[key] = new_full
        changed = True
    for key, new in add.items():
        if key not in data or data[key] == new:
            continue
        raw_old = jstr(key) + ": " + jstr(data[key])
        raw_new = jstr(key) + ": " + jstr(new)
        if raw_old not in text:
            raise SystemExit("raw old key line not found: %s in %s" % (key, name))
        text = text.replace(raw_old, raw_new, 1)
        data[key] = new
        changed = True
    missing = [(k, v) for k, v in add.items() if k not in data]
    if missing:
        body = text.rstrip()
        if not body.endswith("}"):
            raise SystemExit("unexpected tail in " + name)
        body = body[:-1].rstrip()
        lines = body.split("\n")
        while lines and lines[-1].strip() == "":
            lines.pop()
        if not lines[-1].rstrip().endswith(","):
            lines[-1] = lines[-1] + ","
        for k, v in missing:
            lines.append("  " + jstr(k) + ": " + jstr(v))
        prefix = lines[: len(lines) - len(missing)]
        tail = lines[len(lines) - len(missing):]
        tail = [ln + ("," if i < len(tail) - 1 else "") for i, ln in enumerate(tail)]
        text = "\n".join(prefix + tail) + "\n}\n"
        for k, v in missing:
            data[k] = v
        changed = True
    if changed:
        json.loads(text)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return changed


def main():
    n = 0
    n += 1 if patch_file("zh_cn", ZH_ADD, UPDATES["zh_cn"]) else 0
    n += 1 if patch_file("en_us", EN_ADD, UPDATES["en_us"]) else 0
    print("solar pv plant lang: written %d file(s)" % n)


if __name__ == "__main__":
    main()
