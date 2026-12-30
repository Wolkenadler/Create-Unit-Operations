#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_blueprint_gas.py —— 生成气体机器（8 台）+ 冶金缺失机器（5 台）+ 板框压滤机（1 台）+ 机床 / 车床重置（2 台）+ 终局奇观（6 台）的 Create `.nbt` 蓝图（22 台）

数据源：src/main/java/.../multiblock/GasMachineSpecs.java、MetallurgyMachineSpecs.java 与 MachiningMachineSpecs.java
        的逐格 cell(...) 字面量（唯一真值；本脚本只解析字面量，不另抄布局）。
NBT 写出 / 读回校验复用 工具/gen_blueprint_machines.py 的 build_nbt / verify_nbt。

产物：
  src/main/resources/assets/unit_operations/schematics/深冷空分塔蓝图.nbt
  src/main/resources/assets/unit_operations/schematics/合成氨塔蓝图.nbt

跑法：python 工具/gen_blueprint_gas.py            # 生成 + 读回校验
      python 工具/gen_blueprint_gas.py --verify-only
"""
import gzip
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import gen_blueprint_machines as BM  # noqa: E402

SPEC_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                         "multiblock", "GasMachineSpecs.java")
MET_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                        "multiblock", "MetallurgyMachineSpecs.java")
MACH_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                         "multiblock", "MachiningMachineSpecs.java")
ENDGAME_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                            "multiblock", "EndgameMachineSpecs.java")
THERMAL_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                            "multiblock", "ThermalPowerSpec.java")
FUEL_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                         "multiblock", "FuelCellPlantSpec.java")
SOLAR_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                          "multiblock", "SolarPvPlantSpec.java")
NAMES = {
    "cryo_air_tower": "深冷空分塔蓝图.nbt",
    "ammonia_synthesis_tower": "合成氨塔蓝图.nbt",
    "steam_reformer": "蒸汽重整炉蓝图.nbt",
    "ozone_generator": "臭氧发生器蓝图.nbt",
    "cvd_furnace": "气相沉积炉蓝图.nbt",
    "gas_mixer": "气体混配器蓝图.nbt",
    "atmosphere_collector": "大气收集机蓝图.nbt",
    "bottling_station": "灌装台蓝图.nbt",
    # 2026-12-28 冶金缺失机器 5 台（MetallurgyMachineSpecs.java）
    "roasting_kiln": "焙烧回转窑蓝图.nbt",
    "melting_furnace": "熔铸炉蓝图.nbt",
    "vacuum_arc_furnace": "真空电弧炉蓝图.nbt",
    "sintering_furnace": "真空烧结炉蓝图.nbt",
    "leaching_vat": "选矿浸出槽蓝图.nbt",
    # 2026-12-28 压滤 1 台（MetallurgyMachineSpecs.java）
    "filter_press": "板框压滤机蓝图.nbt",
    # 2026-12-28 机床 / 车床重置 2 台（MachiningMachineSpecs.java）
    "lathe": "车床蓝图.nbt",
    "machine_tool": "卧式铣床蓝图.nbt",
    # 2026-12-28 终局奇观 6 台（EndgameMachineSpecs.java）
    "aggregation_field": "超固态物质聚合场蓝图.nbt",
    "molecular_reassembler": "分子重组仪蓝图.nbt",
    "void_distillation_tower": "虚空蒸馏塔蓝图.nbt",
    "bedrock_foundry": "基岩合金熔铸炉蓝图.nbt",
    "spatial_compressor": "空间压缩工厂蓝图.nbt",
    "bedrock_forge": "基岩合金锻造台蓝图.nbt",
    # 2026-12-29 火力发电机组（ThermalPowerSpec.java）
    "thermal_power_unit": "火力发电机组蓝图.nbt",
    # 2026-12-29 氢氧燃料电池发电机组（FuelCellPlantSpec.java）
    "fuel_cell_plant": "氢氧燃料电池发电机组蓝图.nbt",
    # 2026-12-29 太阳能光伏电站（SolarPvPlantSpec.java）
    "solar_pv_plant": "太阳能光伏电站蓝图.nbt",
}


def parse_specs():
    out = []
    for java in (SPEC_JAVA, MET_JAVA, MACH_JAVA, ENDGAME_JAVA, THERMAL_JAVA, FUEL_JAVA, SOLAR_JAVA):
        if not os.path.isfile(java):
            continue
        text = open(java, encoding="utf-8").read()
        for m in re.finditer(r"private static MachineSpec build_(\w+)\(\) \{(.*?)\n    \}",
                             text, re.S):
            mid, body = m.group(1), m.group(2)
            head = re.search(
                r'new MachineSpec\("(\w+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*'
                r'(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*cells\)', body)
            if not head:
                raise SystemExit("找不到 %s 的 MachineSpec 头" % mid)
            w, h, d, cx, cy, cz, facing = map(int, head.groups()[1:])
            cells = [None] * (w * h * d)
            for cm in re.finditer(
                    r'cells\[(\d+)\] = cell\("([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\);',
                    body):
                i, block_id, cf, role = int(cm.group(1)), cm.group(2), int(cm.group(3)), cm.group(4)
                cells[i] = dict(ids=[block_id], facing=cf, role=role, ignored=False)
            # 多可接受 id 格（ThermalPowerSpec FE 输出端子：cellOr("a", "b", f, role)）
            for cm in re.finditer(
                    r'cells\[(\d+)\] = cellOr\("([^"]+)",\s*"([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\);',
                    body):
                i, a_id, b_id, cf, role = (int(cm.group(1)), cm.group(2), cm.group(3),
                                           int(cm.group(4)), cm.group(5))
                cells[i] = dict(ids=[a_id, b_id], facing=cf, role=role, ignored=False)
            missing = [i for i, c in enumerate(cells) if c is None]
            if missing:
                raise SystemExit("%s 有 %d 格未解析：%s" % (mid, len(missing), missing[:5]))
            for i, c in enumerate(cells):
                c["x"] = i % w
                c["z"] = (i // w) % d
                c["y"] = i // (w * d)
            out.append(BM.Spec(mid, w, h, d, cx, cy, cz, facing, cells))
    want = set(NAMES)
    got = {s.id for s in out}
    if got != want:
        raise SystemExit("解析出的机器 %s != %s" % (sorted(got), sorted(want)))
    return out


def main():
    verify_only = "--verify-only" in sys.argv[1:]
    specs = parse_specs()
    facing_set = BM.facing_blocks()
    os.makedirs(BM.RES, exist_ok=True)
    for spec in specs:
        fname = NAMES[spec.id]
        path = os.path.join(BM.RES, fname)
        if not verify_only:
            raw, blocks, palette = BM.build_nbt(spec, facing_set, {})
            with open(path, "wb") as f:
                f.write(gzip.compress(raw, mtime=0))
        n, pal = BM.verify_nbt(path, spec, facing_set)
        print("%-24s %dx%dx%d blocks=%-4d palette=%-3d -> %s"
              % (spec.id, spec.w, spec.h, spec.d, n, pal, fname))
    print("OK: %d 张机器蓝图（气体 8 + 冶金缺失 5 + 压滤 1 + 机床车床 2 + 终局奇观 6 + 火力发电 1 + 氢氧燃料电池 1 + 太阳能光伏电站 1）" % len(specs))


if __name__ == "__main__":
    main()
