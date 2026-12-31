# -*- coding: utf-8 -*-
"""
工具/gen_thermal_power_lang.py —— 火力发电机组（thermal_power_unit）lang 写入（2026-12-29）。

只追加 / 更新以下键（两份 lang 同步；其它键原样保留，幂等）：
  · gui.unit_operations.research_node.thermal_power.{title,sub,desc}（zh 逐字取 research_tree_data.NODE_DEFS）
  · jei.unit_operations.info.thermal_power_unit.1
  · gui.unit_operations.manual.machine.thermal_power
  · manual.thermal_power.l1..l8
  · 既有研究说明里的节点 / 门禁数字同步：
      manual.research_system.l21（50→51 合成配方 / 41→42 中控台 / 333→334 门禁）
      manual.research_desk.l3（50→51 可研节点 / 51→52 节点 / 333→334 门禁）

跑法：python 工具/gen_thermal_power_lang.py（幂等；只写有变化的文件）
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
_NODE = {d[0]: d for d in D.NODE_DEFS}["thermal_power"]
TITLE_ZH, SUB_ZH, DESC_ZH = _NODE[1], _NODE[2], _NODE[8]

TITLE_EN = "Thermal Power Unit"
SUB_EN = "Coal / lava power generation · 8,192 FE/t"
DESC_EN = (
    "The Thermal Power Unit (thermal_power_unit, 13×9×6, P2, 382 non-air / 320 air) burns fuel items "
    "(vanilla stack.getBurnTime: coal / charcoal 1600 ticks, coal block 16000 ticks) and Create Addition "
    "liquid_burning fluids (1000 mB per burn, lava 20000 ticks) into FE. Total energy per fuel "
    "E = round(64000 × (b/1600)^1.2), fixed combiner multiplier S = 128, burn duration d = max(1, round(b/128)), "
    "rated output capped at 8192 FE/t (if E > 8192×d then d = ceil(E/8192) and total energy E is unchanged); "
    "each tick emits floor(E/d) with the remainder spread over the last ticks so the sum equals E exactly. "
    "Starting a burn consumes ceil(b/8) mB water at once (4000 mB tank, water only); the 4000 mB liquid fuel tank "
    "shares the single fluid input port by fluid (water -> water tank; fluid with a createaddition:liquid_burning "
    "recipe -> fuel tank). The internal output-only 128,000 FE buffer cannot be recharged; FE leaves through the "
    "existing blue FE port machine_fe_port (≤ 8192 FE/t). Examples: coal 64,000 FE · 13 ticks · 4923 FE/t · 200 mB "
    "water; coal block 1,014,332 FE · 125 ticks · 8115 FE/t · 2000 mB; lava (1000 mB / lava bucket) 1,325,782 FE · "
    "162 ticks · 8184 FE/t · 2500 mB. Controller machine_console_thermal_power_unit at (8,1,5) facing south; item in "
    "(4,0,5) south, fluid in (0,0,2) west, FE (12,0,2) east; no stress / gas ports. Status: IDLE / RUNNING / "
    "UNFORMED / NO_FUEL / NO_WATER / OUTPUT_FULL (paused states freeze progress without consuming fuel). Console "
    "is Create sequenced assembly (start: firebrick cabinet x1, loops 1 (5 steps: 4 deploys + 1 press): deploy screen / "
    "graphite electrode / iron sheet / control PCB, then press; transitional item machine_base_assembly); 12 v5s_tpu_* parts + bricks; blueprint 火力发电机组蓝图.nbt."
)

JEI_ZH = (
    "火力发电机组（thermal_power_unit，13×9×6，控制器 (8,1,5) 朝南）：不是 machine_recipe 机器，直接烧燃料 + 耗水产 FE。"
    "燃料：物品槽收任何原版熔炉可燃物（NeoForge furnace fuel / stack.getBurnTime(null)，如煤 / 木炭 1600 刻、煤炭块 16000 刻）；"
    "液体燃料走 Create Addition liquid_burning 配方（1000 mB 起烧，岩浆 20000 刻）。总电量 E = round(64000 × (b/1600)^1.2) FE"
    "（b = 燃烧刻，夹到 1–1,000,000），固定并炉倍率 S = 128，燃烧刻 d = max(1, round(b/128))，输出功率封顶 8192 FE/t"
    "（超出则拉长燃烧刻，总电量 E 不变）；水耗 ceil(b/8) mB（煤 200 / 煤炭块 2000 / 岩浆 2500）；内部只出不进缓冲 128,000 FE；"
    "FE 经朝外蓝色 FE 端口 machine_fe_port 输出（≤8192 FE/t）。物品进 (4,0,5) 朝南、液体进 (0,0,2) 朝西（水与液体燃料共口分罐）、"
    "FE (12,0,2) 朝东；状态：空转 / 运行中 / 未成型 / 缺燃料 / 缺水 / 输出缓冲满。"
)
JEI_EN = (
    "Thermal Power Unit (thermal_power_unit, 13×9×6, controller at (8,1,5) facing south): not a machine_recipe "
    "machine - it burns fuel and spends water to generate FE. Fuel: the item slot accepts any vanilla furnace fuel "
    "(NeoForge furnace fuel / stack.getBurnTime(null), e.g. coal / charcoal 1600 ticks, coal block 16000 ticks); "
    "liquid fuels use Create Addition liquid_burning recipes (1000 mB per burn, lava 20000 ticks). Total energy "
    "E = round(64000 × (b/1600)^1.2) FE (b = burn ticks, clamped to 1–1,000,000), fixed combiner multiplier S = 128, "
    "burn duration d = max(1, round(b/128)), output capped at 8192 FE/t (longer burn if exceeded, total energy E "
    "unchanged); water cost ceil(b/8) mB (coal 200 / coal block 2000 / lava 2500); internal output-only buffer "
    "128,000 FE; FE is exported via the blue FE port machine_fe_port (≤8192 FE/t). Item in (4,0,5) south, fluid in "
    "(0,0,2) west (water and liquid fuel share one port with separate tanks), FE (12,0,2) east; status: IDLE / "
    "RUNNING / UNFORMED / NO_FUEL / NO_WATER / OUTPUT_FULL."
)

MANUAL_TITLE_ZH = "火力发电机组 13×9×6"
MANUAL_TITLE_EN = "Thermal Power Unit 13×9×6"

MANUAL_ZH = [
    "总览：火力发电机组（thermal_power_unit，13×9×6，P2）是卧式红砖电站（锅炉 + 汽轮机 + 发电机 + 大烟囱），382 非空气 / 320 空气（12 种 v5s_tpu_* 专属件 190 格 + 红砖 188 格 + 中控台 / 物品口 / 液口 / FE 口各 1）。控制器 machine_console_thermal_power_unit 在 (8,1,5) 朝南；它不是 machine_recipe 机器，而是直接烧燃料 + 耗水产 FE，固定并炉倍率 S = 128（无燃烧室拓建）。",
    "燃料：物品槽只收可烧物品（原版熔炉燃料 stack.getBurnTime(null)，如煤 / 木炭 1600 刻、煤炭块 16000 刻、岩浆桶 20000 刻）；液体燃料罐收有 Create Addition liquid_burning 配方的流体，每次起烧扣 1000 mB（岩浆 20000 刻）。一份燃料总电量 E = round(64000 × (b/1600)^1.2)，b 为燃烧刻（夹到 1–1,000,000）。",
    "例子（S = 128）：煤 / 木炭 b=1600 → 64,000 FE · 13 刻 · 4923 FE/t · 耗水 200 mB；煤炭块 b=16000 → 1,014,332 FE · 125 刻 · 8115 FE/t · 耗水 2000 mB；岩浆（1000 mB / 岩浆桶）b=20000 → 1,325,782 FE · 162 刻 · 8184 FE/t · 耗水 2500 mB。展示功率 = round(E/d)，实发基数 = floor(E/d)。",
    "功率：燃烧刻数 d = max(1, round(b/128))；每刻实发 floor(E/d)，余数 E % d 摊到末尾若干刻，全程求和严格等于 E；若 E > 8192 × d（额定输出上限 8192 FE/t），则拉长 d = ceil(E/8192)，总电量 E 不变。",
    "水耗：起烧时一次扣清 ceil(b/8) mB 水（蓄水罐 4000 mB，只认 minecraft:water）；水不足 → 状态「缺水 NO_WATER」，冻结燃烧进度，不扣料不耗燃料。",
    "缓冲与输出：内部 FE 缓冲 128,000 FE，只出不进（外部灌电恒 0，不能当电池回灌）；FE 从朝外蓝色 FE 端口 machine_fe_port 输出，每刻最多被抽走 8192 FE/t。端口（正面朝南）：物品进 (4,0,5) 朝南、液体进 (0,0,2) 朝西、FE (12,0,2) 朝东；无应力口、无气体口。",
    "液体口一个口分两罐：minecraft:water 进水罐，有 createaddition:liquid_burning 配方的流体进液体燃料罐（各 4000 mB）；物品槽只收可燃物。暂停状态（未成型 UNFORMED / 缺燃料 NO_FUEL / 缺水 NO_WATER / 输出缓冲满 OUTPUT_FULL）一律冻结燃烧进度，不清零、不退料。",
    "状态：空转 IDLE / 运行中 RUNNING / 未成型 UNFORMED / 缺燃料 NO_FUEL / 缺水 NO_WATER / 输出缓冲满 OUTPUT_FULL（中控台 196×190 面板与护目镜显示）；蓝图「火力发电机组蓝图.nbt」。中控台 Create 序列装配：起始 耐火砖柜体×1 → 部署 显示屏 / 石墨电极 / 铁板 / control_pcb → 压片（1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）；研究节点 thermal_power（metal · P2 · rank 3，前置 熔铸炉 + 化学工程 + 有机化工）。",
]

MANUAL_EN = [
    "Overview: the Thermal Power Unit (thermal_power_unit, 13×9×6, P2) is a horizontal red-brick power plant (boiler + steam turbine + generator + tall chimney), 382 non-air / 320 air (190 cells of 12 v5s_tpu_* parts + 188 bricks + console / item port / fluid port / FE port 1 each). The controller machine_console_thermal_power_unit sits at (8,1,5) facing south; it is not a machine_recipe machine - it burns fuel and spends water to make FE with fixed combiner multiplier S = 128 (no combustion-chamber expansion).",
    "Fuel: the item slot accepts any burnable item (vanilla furnace fuel stack.getBurnTime(null), e.g. coal / charcoal 1600 ticks, coal block 16000 ticks, lava bucket 20000 ticks); the liquid fuel tank accepts fluids with a Create Addition liquid_burning recipe, consuming 1000 mB per burn (lava 20000 ticks). Total energy per fuel E = round(64000 × (b/1600)^1.2), where b is burn ticks (clamped to 1–1,000,000).",
    "Examples (S = 128): coal / charcoal b=1600 -> 64,000 FE · 13 ticks · 4923 FE/t · 200 mB water; coal block b=16000 -> 1,014,332 FE · 125 ticks · 8115 FE/t · 2000 mB water; lava (1000 mB / lava bucket) b=20000 -> 1,325,782 FE · 162 ticks · 8184 FE/t · 2500 mB water. Displayed power = round(E/d); base emission = floor(E/d).",
    "Power: burn duration d = max(1, round(b/128)); each tick emits floor(E/d), and the remainder E % d is spread over the last ticks so the total equals E exactly; if E > 8192 × d (rated output cap 8192 FE/t), d is lengthened to ceil(E/8192) with total energy E unchanged.",
    "Water: starting a burn consumes ceil(b/8) mB water at once (4000 mB tank, minecraft:water only); insufficient water -> status NO_WATER, freezing burn progress without consuming fuel or water.",
    "Buffer and output: internal FE buffer 128,000 FE, output-only (external input is always rejected; cannot be used as a battery). FE is exported via the outward blue FE port machine_fe_port, at most 8192 FE/t can be extracted. Ports (front faces south): item in (4,0,5) south, fluid in (0,0,2) west, FE (12,0,2) east; no stress port, no gas port.",
    "One fluid input port feeds two tanks by fluid: minecraft:water -> water tank; fluids with a createaddition:liquid_burning recipe -> liquid fuel tank (4000 mB each); the item slot accepts burnables only. Paused states (UNFORMED / NO_FUEL / NO_WATER / OUTPUT_FULL) freeze burn progress without resetting or refunding fuel.",
    "Status: IDLE / RUNNING / UNFORMED / NO_FUEL / NO_WATER / OUTPUT_FULL (shown on the 196×190 console GUI and goggles); blueprint 火力发电机组蓝图.nbt. Console is Create sequenced assembly: start firebrick cabinet x1, loops 1 deploying screen / graphite electrode / iron sheet / control_pcb, then press (5 steps: 4 deploys + 1 press; transitional item machine_base_assembly); research node thermal_power (metal · P2 · rank 3, prerequisites melting furnace + chemical engineering + organic chemicals).",
]

NS = "gui.unit_operations.research_node.thermal_power."
JEI = "jei.unit_operations.info.thermal_power_unit.1"
MAN_T = "gui.unit_operations.manual.machine.thermal_power"

# 2026-12-29 审查 P2-1（i18n）：ThermalPowerScreen / BE 护目镜 / statusComponent 的
# 全部界面文案改为 Component.translatable + 本表键（此前是硬编码中文字面量）。
# 键序：gui.unit_operations.thermal_power.*（面板） / tooltip.unit_operations.thermal_power.*（护目镜 / 状态）。
GUI = "gui.unit_operations.thermal_power."
TIP = "tooltip.unit_operations.thermal_power."
GUI_ZH = {
    GUI + "title": "火力发电机组  THERMAL POWER UNIT",
    GUI + "footer": "UNIT OPERATIONS · 火力发电机组",
    GUI + "status.prefix": "状态：%s",
    GUI + "status.idle": "空转",
    GUI + "status.running": "运行中",
    GUI + "status.unformed": "未成型",
    GUI + "status.no_fuel": "缺燃料",
    GUI + "status.no_water": "缺水",
    GUI + "status.output_full": "输出缓冲满",
    GUI + "structure.pending": "待校验结构",
    GUI + "structure.unformed": "未成型（对不上 %s 格）",
    GUI + "fuel": "燃料",
    GUI + "fuel_items": "物品燃料（可燃物）",
    GUI + "fuel_fluid_hint": "液体燃料 ≥ 1000 mB 可起烧",
    GUI + "energy_buffer": "发电缓冲",
    GUI + "power_now": "当前输出 %s FE/t",
    GUI + "power_rated": "额定 %s FE/t",
    GUI + "water_tank": "蓄水罐",
    GUI + "liquid_fuel": "液体燃料 · %s",
    GUI + "burn_progress": "燃烧进度",
    GUI + "burn_remaining": "剩余 %s 刻",
    GUI + "burn_idle": "无燃料在烧",
    GUI + "burn_detail": "本轮 %s / %s 刻 · 总电量 %s FE",
    GUI + "burn_hint": "放入燃料并通水后自动起烧",
    GUI + "fluid.empty": "空",
    GUI + "fluid.unknown": "未知流体",
}
GUI_EN = {
    GUI + "title": "THERMAL POWER UNIT",
    GUI + "footer": "UNIT OPERATIONS · THERMAL POWER UNIT",
    GUI + "status.prefix": "Status: %s",
    GUI + "status.idle": "Idle",
    GUI + "status.running": "Running",
    GUI + "status.unformed": "Unformed",
    GUI + "status.no_fuel": "No fuel",
    GUI + "status.no_water": "No water",
    GUI + "status.output_full": "Output buffer full",
    GUI + "structure.pending": "Checking structure",
    GUI + "structure.unformed": "Unformed (%s mismatched cells)",
    GUI + "fuel": "Fuel",
    GUI + "fuel_items": "Item fuel (burnable)",
    GUI + "fuel_fluid_hint": "Liquid fuel ≥ 1000 mB to start",
    GUI + "energy_buffer": "Energy buffer",
    GUI + "power_now": "Output %s FE/t",
    GUI + "power_rated": "Rated %s FE/t",
    GUI + "water_tank": "Water tank",
    GUI + "liquid_fuel": "Liquid fuel · %s",
    GUI + "burn_progress": "Burn progress",
    GUI + "burn_remaining": "%s ticks left",
    GUI + "burn_idle": "No fuel burning",
    GUI + "burn_detail": "This burn %s / %s ticks · %s FE total",
    GUI + "burn_hint": "Insert fuel and supply water to start",
    GUI + "fluid.empty": "Empty",
    GUI + "fluid.unknown": "Unknown fluid",
}
TIP_ZH = {
    TIP + "title": "火力发电机组",
    TIP + "energy": " FE: %s / %s",
    TIP + "power": " 当前功率: %s FE/t（上限 %s）",
    TIP + "water": " 水: %s / %s mB",
    TIP + "liquid_fuel": " 液体燃料: %s / %s mB",
    TIP + "status": " 状态: %s",
    TIP + "status.pending": "待校验",
    TIP + "status_component.pending": "火力发电机组：待校验结构",
    TIP + "status_component.unformed": "火力发电机组：未成型（对不上 %s 格）",
    TIP + "status_component.formed": "火力发电机组：%s（FE %s/%s，水 %s mB）",
}
TIP_EN = {
    TIP + "title": "Thermal Power Unit",
    TIP + "energy": " FE: %s / %s",
    TIP + "power": " Power: %s FE/t (max %s)",
    TIP + "water": " Water: %s / %s mB",
    TIP + "liquid_fuel": " Liquid fuel: %s / %s mB",
    TIP + "status": " Status: %s",
    TIP + "status.pending": "Checking",
    TIP + "status_component.pending": "Thermal Power Unit: checking structure",
    TIP + "status_component.unformed": "Thermal Power Unit: unformed (%s mismatched cells)",
    TIP + "status_component.formed": "Thermal Power Unit: %s (FE %s/%s, water %s mB)",
}

ZH_ADD = {
    NS + "title": TITLE_ZH,
    NS + "sub": SUB_ZH,
    NS + "desc": DESC_ZH,
    JEI: JEI_ZH,
    MAN_T: MANUAL_TITLE_ZH,
}
ZH_ADD.update(GUI_ZH)
ZH_ADD.update(TIP_ZH)
EN_ADD = {
    NS + "title": TITLE_EN,
    NS + "sub": SUB_EN,
    NS + "desc": DESC_EN,
    JEI: JEI_EN,
    MAN_T: MANUAL_TITLE_EN,
}
EN_ADD.update(GUI_EN)
EN_ADD.update(TIP_EN)
for i, v in enumerate(MANUAL_ZH, 1):
    ZH_ADD["manual.thermal_power.l%d" % i] = v
for i, v in enumerate(MANUAL_EN, 1):
    EN_ADD["manual.thermal_power.l%d" % i] = v

# 既有研究说明数字同步（旧值 → 新值），按 lang 当前值幂等替换。
UPDATES = {
    "zh_cn": [
        ("manual.research_system.l1",
         "研究科技树共 51 个节点：起点 1 个 + 可研究 50 个",
         "研究科技树共 52 个节点：起点 1 个 + 可研究 51 个"),
        ("manual.research_system.l21",
         "解锁范围：只有 unit_operations 专有配方（工位 / 化学池 / 气体机器 / 电解 / 光刻 / 磁压机 / 分选）和 50 条合成配方（41 条中控台 / 终端机械合成 + 9 条芯片应用）受研究锁定；原版、Create、创想附加以及不在树里的起步配方（如晶体管计算机 9 条、空白卡）不锁。 当前门禁 333 条 = 283 专有配方 + 41 中控台 / 终端 + 9 芯片应用。",
         "解锁范围：只有 unit_operations 专有配方（工位 / 化学池 / 气体机器 / 电解 / 光刻 / 磁压机 / 分选）和 51 条合成配方（42 条中控台 / 终端机械合成 + 9 条芯片应用）受研究锁定；原版、Create、创想附加以及不在树里的起步配方（如晶体管计算机 9 条、空白卡）不锁。 当前门禁 334 条 = 283 专有配方 + 42 中控台 / 终端 + 9 芯片应用。"),
        ("manual.research_desk.l3",
         "规则：全部 50 个可研节点都能研（rank 1–6）；速度 ×0.50（rank1 45 s → 90 s，rank6 150 s → 300 s）；队列只有 1 槽（一次一项、手动推进）；不加研究节点、不加门禁（研究树仍 51 节点 / 333 门禁）。",
         "规则：全部 51 个可研节点都能研（rank 1–6）；速度 ×0.50（rank1 45 s → 90 s，rank6 150 s → 300 s）；队列只有 1 槽（一次一项、手动推进）；不加研究节点、不加门禁（研究树仍 52 节点 / 334 门禁）。"),
    ],
    "en_us": [
        ("manual.research_system.l1",
         "has 51 nodes: 1 root + 50 researchable nodes",
         "has 52 nodes: 1 root + 51 researchable nodes"),
        ("manual.research_system.l21",
         "the 50 crafting recipes (41 console/terminal mechanical crafts + 9 chip applications) are research-gated",
         "the 51 crafting recipes (42 console/terminal mechanical crafts + 9 chip applications) are research-gated"),
        ("manual.research_system.l21",
         "Current gating is 333 recipes = 283 exclusive recipes + 41 consoles/terminals + 9 chip applications.",
         "Current gating is 334 recipes = 283 exclusive recipes + 42 consoles/terminals + 9 chip applications."),
        ("manual.research_desk.l3",
         "all 50 researchable nodes (rank 1-6)",
         "all 51 researchable nodes (rank 1-6)"),
        ("manual.research_desk.l3",
         "(tree stays 51 nodes / 333 gates)",
         "(tree stays 52 nodes / 334 gates)"),
    ],
}


def jstr(s):
    return json.dumps(s, ensure_ascii=False)


def patch_file(name, add, updates):
    path = os.path.join(LANG, name + ".json")
    text = open(path, encoding="utf-8").read()
    data = json.loads(text)
    changed = False
    # 1) 值更新（文本级替换，保留原格式）。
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
    # 1b) 本脚本拥有的键（add 表）已存在但值变了（如火电数值 ×4 改口）：文本级覆盖，幂等。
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
    # 2) 追加缺失键（在末尾 } 之前）。
    missing = [(k, v) for k, v in add.items() if k not in data]
    if missing:
        body = text.rstrip()
        if not body.endswith("}"):
            raise SystemExit("unexpected tail in " + name)
        body = body[:-1].rstrip()
        if not body.endswith("\"") and not body.endswith("}"):
            raise SystemExit("unexpected object body in " + name)
        # 上一行最后一项没有逗号：在最后一项的 } 或 " 后补逗号比较脆；直接找最后一个换行前一项。
        # 现有文件末尾项为 `  "key": "value"`（无逗号）。
        lines = body.split("\n")
        while lines and lines[-1].strip() == "":
            lines.pop()
        if not lines[-1].rstrip().endswith(","):
            lines[-1] = lines[-1] + ","
        for k, v in missing:
            lines.append("  " + jstr(k) + ": " + jstr(v))
            # 下一项再补逗号？统一在循环后去掉最后一个逗号前处理：
        # 上面每行都没有逗号，需要给除最后一行外加逗号。
        out_lines = []
        for i, ln in enumerate(lines):
            out_lines.append(ln)
        # 重新组织：lines 前段（原 body）最后一行已有逗号；新增行之间补逗号。
        prefix = out_lines[: len(out_lines) - len(missing)]
        tail = out_lines[len(out_lines) - len(missing):]
        tail = [ln + ("," if i < len(tail) - 1 else "") for i, ln in enumerate(tail)]
        text = "\n".join(prefix + tail) + "\n}\n"
        for k, v in missing:
            data[k] = v
        changed = True
    if changed:
        json.loads(text)  # 语法自检
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return changed


def main():
    n = 0
    n += 1 if patch_file("zh_cn", ZH_ADD, UPDATES["zh_cn"]) else 0
    n += 1 if patch_file("en_us", EN_ADD, UPDATES["en_us"]) else 0
    print("thermal power lang: written %d file(s)" % n)


if __name__ == "__main__":
    main()
