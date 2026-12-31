# -*- coding: utf-8 -*-
"""
工具/gen_fuel_cell_plant_lang.py —— 氢氧燃料电池发电机组（fuel_cell_plant）lang 写入（2026-12-29）。

只追加 / 更新以下键（两份 lang 同步；其它键原样保留，幂等）：
  · gui.unit_operations.research_node.fuel_cell_power.{title,sub,desc}（zh 逐字取 research_tree_data.NODE_DEFS）
  · jei.unit_operations.info.fuel_cell_plant.1
  · gui.unit_operations.manual.machine.fuel_cell_plant
  · manual.fuel_cell_plant.l1..l8
  · 既有研究说明里的节点 / 门禁数字同步（61→62 节点 / 60→61 可研 / 371→372 门禁 / 42→43 中控台 / 51→52 合成）

跑法：python 工具/gen_fuel_cell_plant_lang.py（幂等；只写有变化的文件）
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
_NODE = {d[0]: d for d in D.NODE_DEFS}["fuel_cell_power"]
TITLE_ZH, SUB_ZH, DESC_ZH = _NODE[1], _NODE[2], _NODE[8]

TITLE_EN = "Hydrogen-Oxygen Fuel Cell Power Plant"
SUB_EN = "H₂ + O₂ → water + power · 16,384 FE/t"
DESC_EN = (
    "The Hydrogen-Oxygen Fuel Cell Power Plant (fuel_cell_plant, 7×3×4, P3, 46 non-air / 38 air) is a PEMFC "
    "power plant on a full warm-porcelain base with open equipment: it only takes unit_operations:hydrogen and "
    "unit_operations:oxygen (2:1 stoichiometry) to make FE + by-product water, burning no coal or oil and with "
    "no chimney. Stack unit: 2 mB H₂ + 1 mB O₂ -> 2 mB water + 16 FE (8 FE per mB H₂); each tick "
    "u = min(1,024, FE room // 16, H₂ // 2, O₂, water tank room // 2); at full power u = 1,024 -> "
    "H₂ 2,048 mB/t + O₂ 1,024 mB/t -> water 2,048 mB/t + 16,384 FE/t (2× thermal power 8,192). Tanks: H₂ 32,000 / "
    "O₂ 16,000 / water 32,000 mB; internal output-only FE buffer 128,000 FE (GeneratorEnergyStorage); FE is "
    "exported via the outward blue FE port machine_fe_port (≤16,384 FE/t). By-product water (minecraft:water) "
    "leaves only through the FLUID_OUT port and can return to the electrolysis pool (electrolysis 500 water + "
    "6,400 FE -> 500 H₂ + 250 O₂; round-trip efficiency 62.5%). Dual GAS ports: GAS_H2 (1,0,0) north and "
    "GAS_O2 (5,0,0) north are both machine_gas_port, distinguished by port cell index, each accepts only its pure "
    "gas and only inputs; STRESS port (0,0,1) west, 256 RPM = 128 SU (2 RPM = 1 SU, su = clamp(rpm // 2, 0, 128)), "
    "insufficient stress stops the stack and occupies no stress; controller (3,0,3) south "
    "(machine_console_fuel_cell_plant); FLUID_OUT (0,0,3) south, FE (6,0,3) south. 8-state priority: UNFORMED -> "
    "NO_H2 -> NO_O2 -> WATER_FULL -> FE_FULL -> NO_STRESS -> RUNNING -> FULL; stopped states have u = 0 (no gas "
    "consumed, no water produced, no power). 15 v5s_fcp_* dedicated parts (stack / stack_top / humidifier / "
    "separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / "
    "water_tank / dc_box / compressor) + generic dz:porcelain×22 / bp / mp / dy; y=0 full 28-cell porcelain base, "
    "y=1 12 cells, y=2 6 cells, open top, dg 0. Console is Create sequenced assembly (start: steel cabinet x1, "
    "loops 1 (5 steps: 4 deploys + 1 press): deploy screen / graphite electrode / iron sheet / control PCB, then press; transitional item machine_base_assembly); blueprint "
    "氢氧燃料电池发电机组蓝图.nbt."
)

JEI_ZH = (
    "氢氧燃料电池发电机组（fuel_cell_plant，7×3×4，控制器 (3,0,3) 朝南）：不是 machine_recipe 机器，只吃 H₂ + O₂（2:1 化学计量）产 FE + 副产水。"
    "电堆单元 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE（8 FE/mB H₂）；每刻 u = min(1,024, FE 余量//16, H₂//2, O₂, 水罐余量//2)；"
    "满功率 u=1,024 → 16,384 FE/t + 水 2,048 mB/t（消耗 H₂ 2,048 mB/t + O₂ 1,024 mB/t），为火力发电机组 8,192 FE/t 的 2 倍。"
    "罐容 H₂ 32,000 / O₂ 16,000 / 水 32,000 mB；FE 缓冲 128,000 FE（只出不进，经朝外蓝色 FE 口 machine_fe_port 输出 ≤16,384 FE/t）；"
    "副产水经 FLUID_OUT 只出不进可回电解池闭环（往返效率 62.5%）。双 GAS 口 GAS_H2 (1,0,0) 朝北 / GAS_O2 (5,0,0) 朝北（两格都是 machine_gas_port，按端口格号区分，各只收对应纯气、只进不出）；"
    "应力口 STRESS (0,0,1) 朝西，256 RPM = 128 SU（su = clamp(RPM//2,0,128)），应力不足停堆且不占应力；"
    "FLUID_OUT (0,0,3) 朝南、FE (6,0,3) 朝南。8 态：未成型 / 缺氢 / 缺氧 / 水满 / FE 满 / 应力不足 / 运行中 / 满功率。"
)
JEI_EN = (
    "Hydrogen-Oxygen Fuel Cell Power Plant (fuel_cell_plant, 7×3×4, controller at (3,0,3) facing south): not a "
    "machine_recipe machine - it only takes H₂ + O₂ (2:1 stoichiometry) to make FE + by-product water. Stack "
    "unit: 2 mB H₂ + 1 mB O₂ → 2 mB water + 16 FE (8 FE per mB H₂); each tick u = min(1,024, FE room // 16, "
    "H₂ // 2, O₂, water tank room // 2); at full power u = 1,024 → 16,384 FE/t + water 2,048 mB/t (consumes "
    "H₂ 2,048 mB/t + O₂ 1,024 mB/t), 2× the Thermal Power Unit's 8,192 FE/t. Tanks: H₂ 32,000 / O₂ 16,000 / "
    "water 32,000 mB; FE buffer 128,000 FE (output-only, exported via the blue FE port machine_fe_port ≤16,384 "
    "FE/t); by-product water leaves only through FLUID_OUT and can close the loop back to the electrolysis pool "
    "(round-trip 62.5%). Dual GAS ports GAS_H2 (1,0,0) north / GAS_O2 (5,0,0) north (both machine_gas_port, "
    "distinguished by port cell index, each accepts only its pure gas, input only); STRESS port (0,0,1) west, "
    "256 RPM = 128 SU (su = clamp(RPM // 2, 0, 128)); insufficient stress stops the stack and occupies no stress; "
    "FLUID_OUT (0,0,3) south, FE (6,0,3) south. 8 states: UNFORMED / NO_H2 / NO_O2 / WATER_FULL / FE_FULL / "
    "NO_STRESS / RUNNING / FULL."
)

MANUAL_TITLE_ZH = "氢氧燃料电池发电机组 7×3×4"
MANUAL_TITLE_EN = "Hydrogen-Oxygen Fuel Cell Power Plant 7×3×4"

MANUAL_ZH = [
    "总览：氢氧燃料电池发电机组（fuel_cell_plant，7×3×4，P3）是暖瓷满铺底座 + 开放设备的 PEMFC 电站，非空气 46 / 空气 38（y=0 满铺 28 格暖瓷 dz:porcelain×22 + 6 接口 / 中控；y=1 12 格、y=2 6 格，不封顶、dg 0 格）。只吃 H₂ + O₂（2:1 化学计量）产 FE + 副产水，不烧煤油、无烟囱；控制器 machine_console_fuel_cell_plant 在 (3,0,3) 朝南。",
    "反应与配平：电堆单元 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE（8 FE/mB H₂）；每刻 u = min(1,024, FE 余量//16, H₂//2, O₂, 水罐余量//2)；满功率 u=1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t（2× 火电 8,192 FE/t）；停堆态（u=0）不扣气、不产水、不发电、不占应力。",
    "储罐与输出：H₂ 罐 32,000 mB（只收 unit_operations:hydrogen）/ O₂ 罐 16,000 mB（只收 unit_operations:oxygen）/ 副产水罐 32,000 mB（只出 minecraft:water）；内部 FE 缓冲 128,000 FE（GeneratorEnergyStorage，只出不进，不能当电池回灌），FE 经朝外蓝色 FE 口 machine_fe_port 输出（每刻最多被抽走 16,384 FE/t）；副产水经 FLUID_OUT 只出不进，可回送电解池闭环（电解 500 水 + 6,400 FE → 500 H₂ + 250 O₂，往返效率 62.5%）。",
    "气体口与应力：两个 machine_gas_port 按端口格号区分——GAS_H2 (1,0,0) 朝北 / GAS_O2 (5,0,0) 朝北，各只收对应纯气、只进不出（接错气或混合气拒收）；STRESS 口 (0,0,1) 朝西，256 RPM 满速 = 128 SU（2 RPM = 1 SU，su = clamp(RPM//2, 0, 128)），应力不足即 SU < 128 停堆。",
    "端口（正面朝南）：控制器 (3,0,3) 朝南、GAS_H2 (1,0,0) 朝北、GAS_O2 (5,0,0) 朝北、FLUID_OUT (0,0,3) 朝南（只出副产水）、FE (6,0,3) 朝南、STRESS (0,0,1) 朝西。",
    "8 态与优先级：未成型 UNFORMED → 缺氢 NO_H2 → 缺氧 NO_O2 → 水满 WATER_FULL → FE 满 FE_FULL → 应力不足 NO_STRESS → 运行中 RUNNING → 满功率 FULL；停堆态冻结进度不吞气，恢复后自动续跑。",
    "结构与部件：15 件 v5s_fcp_* 专属件每件只用 1 格（stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor）+ 通用件 dz:porcelain×22 / bp / mp / dy；中控台 Create 序列装配：起始 钢柜体×1 → 部署 显示屏 / 石墨电极 / 铁板 / control_pcb → 压片（1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）。",
    "面板 / 护目镜 / 蓝图：中控台面板显示 H₂ / O₂ / 水三罐、FE 缓冲与功率、应力 RPM 与 8 态状态灯，护目镜与潜行右键显示状态摘要；蓝图「氢氧燃料电池发电机组蓝图.nbt」；研究节点 fuel_cell_power（gas · P3 · rank 5，12 卡 / 16,000 FE / 120 s，前置 火力发电机组 + 蒸汽重整炉 + 深冷空分塔 + 电解）。",
]

MANUAL_EN = [
    "Overview: the Hydrogen-Oxygen Fuel Cell Power Plant (fuel_cell_plant, 7×3×4, P3) is a PEMFC plant on a full warm-porcelain base with open equipment, 46 non-air / 38 air (y=0 full 28-cell porcelain base: 22× dz:porcelain + 6 ports/controller; y=1 12 cells, y=2 6 cells, open top, dg 0). It only takes H₂ + O₂ (2:1 stoichiometry) to make FE + by-product water, burning no coal or oil and with no chimney; the controller machine_console_fuel_cell_plant sits at (3,0,3) facing south.",
    "Reaction and balance: stack unit 2 mB H₂ + 1 mB O₂ → 2 mB water + 16 FE (8 FE per mB H₂); each tick u = min(1,024, FE room // 16, H₂ // 2, O₂, water tank room // 2); at full power u = 1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → water 2,048 mB/t + 16,384 FE/t (2× thermal power 8,192 FE/t); stopped states (u = 0) consume no gas, produce no water or power and occupy no stress.",
    "Tanks and output: H₂ tank 32,000 mB (unit_operations:hydrogen only) / O₂ tank 16,000 mB (unit_operations:oxygen only) / by-product water tank 32,000 mB (outputs minecraft:water only); internal FE buffer 128,000 FE (GeneratorEnergyStorage, output-only, cannot be recharged like a battery); FE is exported via the outward blue FE port machine_fe_port (at most 16,384 FE/t extracted); by-product water leaves only through FLUID_OUT and can return to the electrolysis pool (electrolysis 500 water + 6,400 FE → 500 H₂ + 250 O₂; round-trip efficiency 62.5%).",
    "Gas ports and stress: the two machine_gas_port cells are distinguished by port cell index - GAS_H2 (1,0,0) north / GAS_O2 (5,0,0) north - each accepts only its pure gas and only inputs (wrong or mixed gas rejected); STRESS port (0,0,1) west, 256 RPM = 128 SU (2 RPM = 1 SU, su = clamp(RPM // 2, 0, 128)); stress below SU < 128 stops the stack.",
    "Ports (front faces south): controller (3,0,3) south, GAS_H2 (1,0,0) north, GAS_O2 (5,0,0) north, FLUID_OUT (0,0,3) south (by-product water only), FE (6,0,3) south, STRESS (0,0,1) west.",
    "8 states and priority: UNFORMED → NO_H2 → NO_O2 → WATER_FULL → FE_FULL → NO_STRESS → RUNNING → FULL; stopped states freeze progress without consuming gas and resume automatically.",
    "Structure and parts: 15 v5s_fcp_* dedicated parts, one cell each (stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor) + generic dz:porcelain×22 / bp / mp / dy; console is Create sequenced assembly: start steel cabinet x1, loops 1 deploying screen / graphite electrode / iron sheet / control_pcb, then press (5 steps: 4 deploys + 1 press; transitional item machine_base_assembly).",
    "GUI / goggles / blueprint: the console screen shows the H₂ / O₂ / water tanks, FE buffer and power, stress RPM and 8-state lamps; goggles and sneak-right-click show a status summary; blueprint 氢氧燃料电池发电机组蓝图.nbt; research node fuel_cell_power (gas · P3 · rank 5, 12 cards / 16,000 FE / 120 s, prerequisites thermal power + steam reformer + cryo air tower + electrolysis).",
]

NS = "gui.unit_operations.research_node.fuel_cell_power."
JEI = "jei.unit_operations.info.fuel_cell_plant.1"
MAN_T = "gui.unit_operations.manual.machine.fuel_cell_plant"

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
    ZH_ADD["manual.fuel_cell_plant.l%d" % i] = v
for i, v in enumerate(MANUAL_EN, 1):
    EN_ADD["manual.fuel_cell_plant.l%d" % i] = v

UPDATES = {
    "zh_cn": [
        ("manual.research_system.l1",
         "研究科技树共 61 个节点：起点 1 个 + 可研究 60 个",
         "研究科技树共 62 个节点：起点 1 个 + 可研究 61 个"),
        ("manual.research_system.l21",
         "和 51 条合成配方（42 条中控台 / 终端机械合成 + 9 条芯片应用）",
         "和 52 条合成配方（43 条中控台 / 终端机械合成 + 9 条芯片应用）"),
        ("manual.research_system.l21",
         "当前门禁 371 条 = 320 专有配方 + 42 中控台 / 终端 + 9 芯片应用。",
         "当前门禁 372 条 = 320 专有配方 + 43 中控台 / 终端 + 9 芯片应用。"),
        ("manual.research_desk.l3",
         "全部 60 个可研节点都能研",
         "全部 61 个可研节点都能研"),
        ("manual.research_desk.l3",
         "研究树仍 61 节点 / 371 门禁",
         "研究树仍 62 节点 / 372 门禁"),
    ],
    "en_us": [
        ("manual.research_system.l1",
         "has 61 nodes: 1 root + 60 researchable nodes",
         "has 62 nodes: 1 root + 61 researchable nodes"),
        ("manual.research_system.l21",
         "the 51 crafting recipes (42 console/terminal mechanical crafts + 9 chip applications)",
         "the 52 crafting recipes (43 console/terminal mechanical crafts + 9 chip applications)"),
        ("manual.research_system.l21",
         "Current gating is 371 recipes = 320 exclusive recipes + 42 consoles/terminals + 9 chip applications.",
         "Current gating is 372 recipes = 320 exclusive recipes + 43 consoles/terminals + 9 chip applications."),
        ("manual.research_desk.l3",
         "all 60 researchable nodes (rank 1-6)",
         "all 61 researchable nodes (rank 1-6)"),
        ("manual.research_desk.l3",
         "(tree stays 61 nodes / 371 gates)",
         "(tree stays 62 nodes / 372 gates)"),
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
    print("fuel cell plant lang: written %d file(s)" % n)


if __name__ == "__main__":
    main()
