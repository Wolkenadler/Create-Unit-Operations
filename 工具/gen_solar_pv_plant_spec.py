#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_solar_pv_plant_spec.py —— 太阳能光伏电站（solar_pv_plant）布局 → SolarPvPlantSpec.java（2026-12-29）。

数据源（只读真值）
------------------
  预览/新一系-太阳能光伏电站-20261229/_work/solar_pv_plant/machine.json
  （+ parts.py 的 SPECIAL，_shared/kit.py 的 kit.PART / TOK2PID；解析口径复用
  工具/gen_v5_machine_specs.py）。

口径
----
  · 机器 id solar_pv_plant；9×5×7，authored 正面朝南（2），K:S 控制器坐标 (0,0,6)。
  · 只有 2 个接口：CONTROLLER (0,0,6) 朝南 · FE (8,0,6) 朝东。
  · 非空气 103 / 空气 212（315 格）：y=0 4 格柱脚（K / FE / 2 格 dz:porcelain）、
    y=1..2 四角 tr（共 8 格）、y=3 承托环 dz:steel 28 格、y=4 光伏板 63 格
    （56 v5s_spv_panel + 7 v5s_spv_panel_end）。

跑法：python 工具/gen_solar_pv_plant_spec.py
      python 工具/gen_solar_pv_plant_spec.py --verify-only
"""
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_v5_machine_specs as G  # noqa: E402

MID = "solar_pv_plant"
SUITE_ROOT = os.path.join(ROOT, "预览", "新一系-太阳能光伏电站-20261229")
OUT_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                        "multiblock", "SolarPvPlantSpec.java")


def collect():
    kitmod = G.load_kit(os.path.join(SUITE_ROOT, "_shared"))
    mj = G.load_machine_json(SUITE_ROOT, MID)
    sp = G.load_special(SUITE_ROOT, MID, "spv")
    spec = G.build_spec(MID, mj, sp, kitmod)
    roles = {}
    bids = {}
    for c in spec["cells"]:
        roles[c["role"]] = roles.get(c["role"], 0) + 1
        if c["role"] != "AIR":
            bids[c["bid"]] = bids.get(c["bid"], 0) + 1
    assert roles == {"AIR": 212, "SHELL": 101, "CONTROLLER": 1, "FE": 1}, roles
    assert sum(v for k, v in roles.items() if k != "AIR") == 103, roles
    want = {
        "CONTROLLER": (0, 0, 6, 2, "unit_operations:machine_console_solar_pv_plant"),
        "FE": (8, 0, 6, 1, "unit_operations:machine_fe_port"),
    }
    for c in spec["cells"]:
        if c["role"] in want:
            wx, wy, wz, wf, wid = want[c["role"]]
            assert (c["x"], c["y"], c["z"], c["facing"], c["bid"]) == (wx, wy, wz, wf, wid), c
    assert bids == {
        "unit_operations:v5k_deck": 28,
        "unit_operations:v5k_deck_porcelain": 2,
        "unit_operations:v5s_spv_panel": 56,
        "unit_operations:v5s_spv_panel_end": 7,
        "unit_operations:v5s_spv_trestle": 8,
        "unit_operations:machine_console_solar_pv_plant": 1,
        "unit_operations:machine_fe_port": 1,
    }, bids
    layers = {}
    for c in spec["cells"]:
        if c["role"] != "AIR":
            layers[c["y"]] = layers.get(c["y"], 0) + 1
    assert layers == {0: 4, 1: 4, 2: 4, 3: 28, 4: 63}, layers
    assert all(c["facing"] == 0 for c in spec["cells"]
               if c["role"] == "SHELL"), "solar shell cells must all face north (0)"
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
        " * <b>太阳能光伏电站 solar_pv_plant 布局（9×5×7 · 四角柱水平平顶光伏棚）</b>",
        " * —— 纯类，零 MC import。",
        " *",
        " * <p>🔴 本文件由 {@code 工具/gen_solar_pv_plant_spec.py} 从",
        " * {@code 预览/新一系-太阳能光伏电站-20261229/_work/solar_pv_plant/machine.json}",
        " * （{@code _shared/kit.py} + {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定",
        " * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、",
        " * 蓝图吃同一份表。",
        " *",
        " * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>",
        " * <ul>",
        " *   <li><b>%s</b>（%s）%d×%d×%d：非空气 %d / 空气 %d；"
        % (spec["id"], spec["zh"], sx, sy, sz, non_air, air),
        " *       控制器 = {@code machine_console_solar_pv_plant} @ (%d,%d,%d) 朝南；"
        % (spec["controllerX"], spec["controllerY"], spec["controllerZ"]),
        " *       FE @ (8,0,6) 朝东；整机仅 2 个接口（CONTROLLER + FE）。</li>",
        " * </ul>",
        " * <p>y=0 四角柱脚 4 格（K / FE / 2 格 {@code v5k_deck_porcelain}）、y=1..2 四角支架",
        " * {@code v5s_spv_trestle} 8 格、y=3 承托环 {@code v5k_deck} 28 格、y=4 薄板 63 格",
        " * （56 {@code v5s_spv_panel} + 7 {@code v5s_spv_panel_end}）；棚下开放空气 212 格。",
        " * 正午峰值 65,536 FE/t；FE 缓冲 262,144（只出不进，maxExtract = 65,536）；无应力口。",
        " */",
        "public final class SolarPvPlantSpec {",
        "",
        "    private SolarPvPlantSpec() {",
        "    }",
        "",
        "    /** 机器 id。 */",
        '    public static final String SOLAR_PV_PLANT_ID = "solar_pv_plant";',
        "",
        "    /** 光伏板层（本地 y；63 格薄板，遮挡检测用）。 */",
        "    public static final int PANEL_LAYER_Y = 4;",
        "    /** 棚下开放区最高本地 y（棚下开放空气 212 格在 y=0..3；棚下作物加速用）。 */",
        "    public static final int CANOPY_TOP_Y = 3;",
        "    /** 棚下开放空气格数（布局中角色为 AIR 的格；作物加速只遍历这些格）。 */",
        "    public static final int UNDER_CANOPY_AIR_CELLS = %d;" % air,
        "",
        "    /** 太阳能光伏电站唯一布局（MachineSpecs 静态块登记）。 */",
        "    public static final MachineSpec SPEC = build_solar_pv_plant();",
        "",
        "    private static MachineSpec build_solar_pv_plant() {",
        "        MachineCell[] cells = new MachineCell[%d];" % len(cells),
    ]
    for idx, c in enumerate(cells):
        L.append(
            '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
            % (idx, c["bid"].replace("\\", "\\\\").replace('"', '\\"'), c["facing"], c["role"],
               _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
    L += [
        '        return new MachineSpec("solar_pv_plant", %d, %d, %d, %d, %d, %d, %d, cells);'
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
        assert cur == text, "SolarPvPlantSpec.java 与生成器输出不一致（先跑生成器）"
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
    print("SolarPvPlantSpec.java %s：%d×%d×%d cells=%d 非空气=%d 空气=%d 控制器=(%d,%d,%d)"
          % ("verify-only" if verify_only else "OK",
             spec["sizeX"], spec["sizeY"], spec["sizeZ"], len(spec["cells"]), non_air,
             len(spec["cells"]) - non_air,
             spec["controllerX"], spec["controllerY"], spec["controllerZ"]))


if __name__ == "__main__":
    main()
