#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_thermal_power_spec.py —— 火力发电机组（thermal_power_unit）布局 → ThermalPowerSpec.java（2026-12-29）。

数据源（只读真值）
------------------
  预览/新一系-火力发电-20261229/_work/thermal_power_unit/machine.json（+ parts.py 的 SPECIAL，
  _shared/kit.py 的 kit.PART / TOK2PID；解析口径复用 工具/gen_v5_machine_specs.py）。

产物
----
  src/main/java/com/rog/unit_operations/multiblock/ThermalPowerSpec.java

口径
----
  · 机器 id thermal_power_unit；authored 正面朝南（2），K:S 控制器坐标 (8,1,5)。
  · CONTROLLER → unit_operations:machine_console_thermal_power_unit（role CONTROLLER）
  · IN → unit_operations:item_input_port（ITEM_IN）
  · FLUID_IN → unit_operations:machine_fluid_port（FLUID_IN）
  · FE → unit_operations:machine_fe_port（既有蓝色 FE 端口；2026-12-29 用户裁定：不新增输出端子，出电 8192 FE/t）
  · 无 STRESS / GAS。
  · public static final MachineSpec SPEC = build_thermal_power_unit();

跑法：python 工具/gen_thermal_power_spec.py
      python 工具/gen_thermal_power_spec.py --verify-only
"""
import json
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

MID = "thermal_power_unit"
SUITE_ROOT = os.path.join(ROOT, "预览", "新一系-火力发电-20261229")
OUT_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                        "multiblock", "ThermalPowerSpec.java")

FE_ACCEPTED = ["unit_operations:machine_fe_port"]
FACE_ZH = {"N": "北", "E": "东", "S": "南", "W": "西"}
PORT_ORDER = ("FE", "FLUID_IN", "IN")
FACING_JAVA = ["NORTH", "EAST", "SOUTH", "WEST"]


def collect():
    kitmod = G.load_kit(os.path.join(SUITE_ROOT, "_shared"))
    mj = G.load_machine_json(SUITE_ROOT, MID)
    sp = G.load_special(SUITE_ROOT, MID, "tpu")
    spec = G.build_spec(MID, mj, sp, kitmod)
    # 自检：角色/端口符合设计定稿
    roles = {}
    for c in spec["cells"]:
        roles[c["role"]] = roles.get(c["role"], 0) + 1
    assert roles.get("CONTROLLER") == 1, roles
    assert roles.get("ITEM_IN") == 1, roles
    assert roles.get("FLUID_IN") == 1, roles
    assert roles.get("FE") == 1, roles
    assert roles.get("STRESS", 0) == 0 and roles.get("GAS", 0) == 0, roles
    for c in spec["cells"]:
        if c["role"] == "FE":
            assert c["bid"] == "unit_operations:machine_fe_port", c
            c["accepted"] = list(FE_ACCEPTED)
            c["bid"] = FE_ACCEPTED[0]
        if c["role"] == "ITEM_IN":
            assert c["bid"] == "unit_operations:item_input_port", c
        if c["role"] == "FLUID_IN":
            assert c["bid"] == "unit_operations:machine_fluid_port", c
        if c["role"] == "CONTROLLER":
            assert c["bid"] == "unit_operations:machine_console_thermal_power_unit", c
    return spec, mj


def _java_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _java_comment(s):
    return s.replace("*/", "* /")


def render(spec, mj):
    sx, sy, sz = spec["sizeX"], spec["sizeY"], spec["sizeZ"]
    cells = spec["cells"]
    non_air = sum(1 for c in cells if c["role"] != "AIR")
    air = len(cells) - non_air
    ports = {}
    for c in cells:
        if c.get("port"):
            ports[c["port"]] = (c["x"], c["y"], c["z"], c["face"])
    parts = []
    for key in PORT_ORDER:
        if key in ports:
            px, py, pz, pf = ports[key]
            parts.append("%s @ (%d,%d,%d) 朝%s" % (key, px, py, pz, FACE_ZH[pf]))
    parts_txt = " · ".join(parts)

    L = []
    L += [
        "/*",
        " * Unit Operations -- 机械动力：工法",
        " * Copyright (c) 2026 Wolkenadler. All Rights Reserved.",
        " * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。",
        " */",
        "",
        "package com.rog.unit_operations.multiblock;",
        "",
        "/**",
        " * <b>火力发电机组 thermal_power_unit 布局（卧式红砖 1970s 电站：锅炉 + 汽轮机 + 发电机 + 大烟囱）</b>",
        " * —— 纯类，零 MC import。",
        " *",
        " * <p>🔴 本文件由 {@code 工具/gen_thermal_power_spec.py} 从",
        " * {@code 预览/新一系-火力发电-20261229/_work/thermal_power_unit/machine.json}",
        " * （{@code _shared/kit.py} + {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定",
        " * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、",
        " * 蓝图（{@code schematics/火力发电机组蓝图.nbt}）吃同一份表。",
        " *",
        " * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>",
        " * <ul>",
        " *   <li><b>%s</b>（%s）%d×%d×%d：非空气 %d / 空气 %d；"
        % (spec["id"], spec["zh"], sx, sy, sz, non_air, air),
        " *       控制器 = {@code machine_console_thermal_power_unit} @ (%d,%d,%d) 朝南；"
        % (spec["controllerX"], spec["controllerY"], spec["controllerZ"]),
        " *       %s。</li>" % parts_txt,
        " * </ul>",
        " * <p>卧式机身 y0..4（长 13 ≥ 2×高 5），西端 2×2 圆筒大烟囱筒身 y2..7 + 平圆盘帽 y8（高出屋面 y4 共 4 格）；",
        " * FE 输出 = 既有蓝色 {@code machine_fe_port}（出电 8192 FE/t；不新增输出端子）；",
        " * 无 STRESS / 无 GAS；并炉倍率固定 S = 128（无燃烧室拓建）。",
        " */",
        "public final class ThermalPowerSpec {",
        "",
        "    private ThermalPowerSpec() {",
        "    }",
        "",
        "    /** 机器 id。 */",
        '    public static final String THERMAL_POWER_UNIT_ID = "thermal_power_unit";',
        "",
        "    /** 火力发电机组唯一布局（MachineSpecs 静态块登记）。 */",
        "    public static final MachineSpec SPEC = build_thermal_power_unit();",
        "",
        "    private static MachineSpec build_thermal_power_unit() {",
        "        MachineCell[] cells = new MachineCell[%d];" % len(cells),
    ]
    for idx, c in enumerate(cells):
        if c["role"] == "FE" and c.get("accepted") and len(c["accepted"]) > 1:
            acc = c["accepted"]
            L.append(
                '        cells[%d] = cellOr("%s", "%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                % (idx, _java_str(acc[0]), _java_str(acc[1]), c["facing"], c["role"],
                   _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
        else:
            L.append(
                '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                % (idx, _java_str(c["bid"]), c["facing"], c["role"],
                   _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
    L += [
        '        return new MachineSpec("thermal_power_unit", %d, %d, %d, %d, %d, %d, %d, cells);'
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


def parse_back(text):
    """读回解析生成文件：返回 (cells, header)。"""
    m = re.search(r'new MachineSpec\("(\w+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*'
                  r'(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*cells\)', text)
    assert m, "找不到 MachineSpec 头"
    mid = m.group(1)
    w, h, d, cx, cy, cz, facing = map(int, m.groups()[1:])
    cells = [None] * (w * h * d)
    for cm in re.finditer(r'cells\[(\d+)\] = cell\("([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\);', text):
        i, bid, cf, role = int(cm.group(1)), cm.group(2), int(cm.group(3)), cm.group(4)
        cells[i] = dict(ids=[bid], facing=cf, role=role, ignored=False)
    for cm in re.finditer(r'cells\[(\d+)\] = cellOr\("([^"]+)",\s*"([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\);', text):
        i, a, b, cf, role = int(cm.group(1)), cm.group(2), cm.group(3), int(cm.group(4)), cm.group(5)
        cells[i] = dict(ids=[a, b], facing=cf, role=role, ignored=False)
    missing = [i for i, c in enumerate(cells) if c is None]
    assert not missing, "有 %d 格未解析：%s" % (len(missing), missing[:5])
    for i, c in enumerate(cells):
        c["x"] = i % w
        c["z"] = (i // w) % d
        c["y"] = i // (w * d)
    return dict(id=mid, w=w, h=h, d=d, cx=cx, cy=cy, cz=cz, facing=facing, cells=cells)


def main():
    verify_only = "--verify-only" in sys.argv[1:]
    spec, mj = collect()
    text = render(spec, mj)
    if verify_only:
        cur = open(OUT_JAVA, encoding="utf-8").read()
        assert cur == text, "ThermalPowerSpec.java 与生成器输出不一致（先跑生成器）"
    else:
        old = open(OUT_JAVA, encoding="utf-8").read() if os.path.isfile(OUT_JAVA) else ""
        if old != text:
            tmp = OUT_JAVA + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.replace(tmp, OUT_JAVA)

    # 读回自检
    parsed = parse_back(open(OUT_JAVA, encoding="utf-8").read())
    assert parsed["id"] == MID and (parsed["w"], parsed["h"], parsed["d"]) == (
        spec["sizeX"], spec["sizeY"], spec["sizeZ"])
    assert (parsed["cx"], parsed["cy"], parsed["cz"]) == (
        spec["controllerX"], spec["controllerY"], spec["controllerZ"])
    assert parsed["facing"] == spec["authoredMachineFacing"]
    for a, b in zip(parsed["cells"], spec["cells"]):
        want_ids = b.get("accepted") or [b["bid"]]
        assert a["ids"] == want_ids, (a, b)
        assert a["facing"] == b["facing"] and a["role"] == b["role"], (a, b)
    # 幂等自检
    spec2, mj2 = collect()
    assert render(spec2, mj2) == text, "幂等自检失败"

    fe = next(c for c in spec["cells"] if c["role"] == "FE")
    print("ThermalPowerSpec.java %s：%d×%d×%d cells=%d 非空气=%d 控制器=(%d,%d,%d) FE=(%d,%d,%d) 朝%s accepted=%s"
          % ("verify-only" if verify_only else "OK",
             spec["sizeX"], spec["sizeY"], spec["sizeZ"], len(spec["cells"]),
             sum(1 for c in spec["cells"] if c["role"] != "AIR"),
             spec["controllerX"], spec["controllerY"], spec["controllerZ"],
             fe["x"], fe["y"], fe["z"], FACE_ZH[fe["face"]], fe["accepted"]))


if __name__ == "__main__":
    main()
