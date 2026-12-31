#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_fuel_cell_plant_spec.py —— 氢氧燃料电池发电机组（fuel_cell_plant）布局 → FuelCellPlantSpec.java（2026-12-29）。

数据源（只读真值）
------------------
  预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/machine.json（+ parts.py 的 SPECIAL，
  _shared/kit.py 的 kit.PART / TOK2PID；解析口径复用 工具/gen_v5_machine_specs.py）。

口径
----
  · 机器 id fuel_cell_plant；7×3×4，authored 正面朝南（2），K:S 控制器坐标 (3,0,3)。
  · 双 GAS 口（GAS_H2 / GAS_O2 都是 machine_gas_port，按格号区分）：
      GAS_H2 (1,0,0) 朝北 · GAS_O2 (5,0,0) 朝北；
      STRESS (0,0,1) 朝西 · FLUID_OUT (0,0,3) 朝南 · FE (6,0,3) 朝南。
  · 非空气 46 / 空气 38（84 格）。

跑法：python 工具/gen_fuel_cell_plant_spec.py
      python 工具/gen_fuel_cell_plant_spec.py --verify-only
"""
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_v5_machine_specs as G  # noqa: E402

MID = "fuel_cell_plant"
SUITE_ROOT = os.path.join(ROOT, "预览", "新一系-氢氧燃料电池-20261229")
OUT_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                        "multiblock", "FuelCellPlantSpec.java")

FACE_ZH = {"N": "北", "E": "东", "S": "南", "W": "西"}


def collect():
    kitmod = G.load_kit(os.path.join(SUITE_ROOT, "_shared"))
    mj = G.load_machine_json(SUITE_ROOT, MID)
    sp = G.load_special(SUITE_ROOT, MID, "fcp")
    # 双 GAS 口：machine.json 用 GAS_H2 / GAS_O2 记号；解析前统一成 GAS（都是 machine_gas_port + 朝北）。
    mj2 = dict(mj)
    mj2["layout"] = mj["layout"].replace("GAS_H2", "GAS").replace("GAS_O2", "GAS")
    spec = G.build_spec(MID, mj2, sp, kitmod)
    roles = {}
    for c in spec["cells"]:
        roles[c["role"]] = roles.get(c["role"], 0) + 1
    assert roles.get("CONTROLLER") == 1, roles
    assert roles.get("FE") == 1, roles
    assert roles.get("STRESS") == 1, roles
    assert roles.get("FLUID_OUT") == 1, roles
    assert roles.get("GAS") == 2, roles
    assert roles.get("ITEM_IN", 0) == 0 and roles.get("ITEM_OUT", 0) == 0, roles
    assert roles.get("AIR") == 38, roles
    assert sum(roles.values()) - roles.get("AIR", 0) == 46, roles
    want = {
        "CONTROLLER": (3, 0, 3, 2, "unit_operations:machine_console_fuel_cell_plant"),
        "FE": (6, 0, 3, 2, "unit_operations:machine_fe_port"),
        "STRESS": (0, 0, 1, 3, "unit_operations:machine_stress_port"),
        "FLUID_OUT": (0, 0, 3, 2, "unit_operations:machine_fluid_port"),
    }
    for c in spec["cells"]:
        if c["role"] in want:
            wx, wy, wz, wf, wid = want[c["role"]]
            assert (c["x"], c["y"], c["z"], c["facing"], c["bid"]) == (wx, wy, wz, wf, wid), c
    gas = sorted((c["x"], c["y"], c["z"], c["facing"], c["bid"])
                 for c in spec["cells"] if c["role"] == "GAS")
    assert gas == [(1, 0, 0, 0, "unit_operations:machine_gas_port"),
                   (5, 0, 0, 0, "unit_operations:machine_gas_port")], gas
    return spec, mj


def _java_comment(s):
    return s.replace("*/", "* /")


def render(spec, mj):
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    cells = spec["cells"]
    non_air = sum(1 for c in cells if c["role"] != "AIR")
    air = len(cells) - non_air
    L = [
        "/*",
        " * Unit Operations -- 机械动力：工法",
        " * Copyright (c) 2026 Wolkenadler. All Rights Reserved.",
        " * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。",
        " */",
        "",
        "package com.rog.unit_operations.multiblock;",
        "",
        "/**",
        " * <b>氢氧燃料电池发电机组 fuel_cell_plant 布局（7×3×4 · 暖瓷满铺底座 + 开放设备）</b>",
        " * —— 纯类，零 MC import。",
        " *",
        " * <p>🔴 本文件由 {@code 工具/gen_fuel_cell_plant_spec.py} 从",
        " * {@code 预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/machine.json}",
        " * （{@code _shared/kit.py} + {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定",
        " * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、",
        " * 蓝图吃同一份表。",
        " *",
        " * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>",
        " * <ul>",
        " *   <li><b>%s</b>（%s）%d×%d×%d：非空气 %d / 空气 %d；"
        % (spec["id"], spec["zh"], sx, sy, sz, non_air, air),
        " *       控制器 = {@code machine_console_fuel_cell_plant} @ (%d,%d,%d) 朝南；"
        % (spec["controllerX"], spec["controllerY"], spec["controllerZ"]),
        " *       GAS_H2 @ (1,0,0) 朝北 · GAS_O2 @ (5,0,0) 朝北（两格都是 {@code machine_gas_port}，按格号区分）·",
        " *       FLUID_OUT @ (0,0,3) 朝南 · FE @ (6,0,3) 朝南 · STRESS @ (0,0,1) 朝西。</li>",
        " * </ul>",
        " * <p>y=0 满铺 28 格暖瓷底座（22 格 {@code v5k_deck_porcelain} + 6 接口 / 中控）、y=1 12 格、y=2 6 格；",
        " * 不封顶、dg 0 格。满功率 16,384 FE/t（2× 火电 8,192）；FE 缓冲 128,000；H₂ 32,000 / O₂ 16,000 / 水 32,000 mB；",
        " * 应力 128 SU（256 RPM 满速）。",
        " */",
        "public final class FuelCellPlantSpec {",
        "",
        "    private FuelCellPlantSpec() {",
        "    }",
        "",
        "    /** 机器 id。 */",
        '    public static final String FUEL_CELL_PLANT_ID = "fuel_cell_plant";',
        "",
        "    /** GAS_H2 端口格（(1,0,0)）的格号；另一格 GAS_O2 = GAS_CELLS 中的另一格。 */",
        "    public static final int GAS_H2_CELL = %d;" % cells.index(
            next(c for c in cells if c["role"] == "GAS" and c["x"] == 1)),
        "    /** GAS_O2 端口格（(5,0,0)）的格号。 */",
        "    public static final int GAS_O2_CELL = %d;" % cells.index(
            next(c for c in cells if c["role"] == "GAS" and c["x"] == 5)),
        "",
        "    /** 氢氧燃料电池发电机组唯一布局（MachineSpecs 静态块登记）。 */",
        "    public static final MachineSpec SPEC = build_fuel_cell_plant();",
        "",
        "    private static MachineSpec build_fuel_cell_plant() {",
        "        MachineCell[] cells = new MachineCell[%d];" % len(cells),
    ]
    for idx, c in enumerate(cells):
        L.append(
            '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
            % (idx, c["bid"].replace("\\", "\\\\").replace('"', '\\"'), c["facing"], c["role"],
               _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
    L += [
        '        return new MachineSpec("fuel_cell_plant", %d, %d, %d, %d, %d, %d, %d, cells);'
        % (sx, sy, sz, spec["controllerX"], spec["controllerY"], spec["controllerZ"],
           spec["authoredMachineFacing"]),
        "    }",
        "",
        "    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */",
        "    private static MachineCell cell(String fullId, int facing, MachineRole role) {",
        "        return new MachineCell(new String[] {fullId}, facing, role, false);",
        "    }",
        "",
        "}",
    ]
    return "\n".join(L) + "\n"


def main():
    verify_only = "--verify-only" in sys.argv[1:]
    spec, mj = collect()
    text = render(spec, mj)
    if verify_only:
        cur = open(OUT_JAVA, encoding="utf-8").read()
        assert cur == text, "FuelCellPlantSpec.java 与生成器输出不一致（先跑生成器）"
    else:
        old = open(OUT_JAVA, encoding="utf-8").read() if os.path.isfile(OUT_JAVA) else ""
        if old != text:
            tmp = OUT_JAVA + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.replace(tmp, OUT_JAVA)
    spec2, mj2 = collect()
    assert render(spec2, mj2) == text, "幂等自检失败"
    non_air = sum(1 for c in spec["cells"] if c["role"] != "AIR")
    print("FuelCellPlantSpec.java %s：%d×%d×%d cells=%d 非空气=%d 控制器=(%d,%d,%d) "
          "GAS_H2=[%d] GAS_O2=[%d]"
          % ("verify-only" if verify_only else "OK",
             spec["sizeX"], spec["sizeY"], spec["sizeZ"], len(spec["cells"]), non_air,
             spec["controllerX"], spec["controllerY"], spec["controllerZ"],
             next(i for i, c in enumerate(spec["cells"])
                  if c["role"] == "GAS" and c["x"] == 1),
             next(i for i, c in enumerate(spec["cells"])
                  if c["role"] == "GAS" and c["x"] == 5)))


if __name__ == "__main__":
    main()
