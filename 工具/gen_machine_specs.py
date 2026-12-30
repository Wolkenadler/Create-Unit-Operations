#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 预览/通用件总览 的 __GENERIC 生成 22 台机器的 MachineSpec 布局
（磁压机保留现有 pilot，不重复生成）。

映射规则：
  shape=gXX      → unit_operations:machine_gXX（36 通用形状）
  shape=core     → unit_operations:<corePart.id>（23 核心方块）
  shape=controller → unit_operations:<controllerPart.id>（现有控制器方块）
  shape=port     → unit_operations:<port id>（现有 4 标准口 + 流体/气体口）
  '.'            → minecraft:air

角色：
  controller → CONTROLLER；core → CORE；port → ITEM_IN/ITEM_OUT/FE/STRESS/
  FLUID_IN/FLUID_OUT/GAS；其余按通用角色 plinth/post/beam/frame → FRAME，
  shell/panel/vent → SHELL，glass → GLASS，tray → FRAME，stage → FRAME。

朝向：
  控制器 / 端口按 roleText 的 -X/+X/-Z/+Z 解析；没有方向时按格子表面推断。
  结构件 / 核心 NO_FACING。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                    "multiblock", "MachineSpecsLibrary.java")

N, E, S, W = 0, 1, 2, 3
NO = -1
ROLE = {
    "plinth": "FRAME", "post": "FRAME", "beam": "FRAME", "shell": "SHELL",
    "panel": "SHELL", "glass": "GLASS", "vent": "SHELL", "tray": "FRAME",
    "stage": "FRAME", "frame": "FRAME",
}
PORT_ROLE = {
    "item_input_port": "ITEM_IN",
    "item_output_port": "ITEM_OUT",
    "machine_fe_port": "FE",
    "machine_stress_port": "STRESS",
    "machine_fluid_port": "FLUID_IN",
    "chem_pool_fluid_in_port": "FLUID_IN",
    "electro_pool_fluid_in_port": "FLUID_IN",
    "chem_pool_fluid_out_port": "FLUID_OUT",
    "electro_pool_fluid_out_port": "FLUID_OUT",
    "machine_gas_port": "GAS",
    "chem_pool_gas_port": "GAS",
}

# 功能方块不能替换成通用结构件：这些 id 必须按真方块进 spec。
#   gas_chamber   = 有 BE 的收集室（气体路线的唯一入口）
#   blaze_burner  = Create 加热源（KINDLED/SEETHING）
# 化学池的 Create basin 热量看的是控制器正下方；设计图把加热源放在核心下方。
# 让「控制器正下方」也接受 blaze_burner，玩家可以把加热源放这里；
# 「核心下方」同时接受 blaze_burner 或对应的通用件，避免必须放两个加热源。
EXTRA_ACCEPTS = {
    ("chemistry_pool", 2, 0, 4): ["create:blaze_burner"],
    ("chemistry_pool", 2, 0, 2): ["unit_operations:machine_g34"],
}

# 2026-11-26：23 台机器各一个固定中控台。
# 19 个 ProcessStation：id = machine_console_ + StationKind.blockId()（= 机器 id）。
PROCESS_STATION_IDS = {
    "arc_furnace", "zone_refiner", "crystal_puller", "wafer_saw", "polisher",
    "clean_station", "furnace_station", "spin_coater", "develop_station",
    "etch_station", "strip_station", "inspect_station", "mask_writer",
    "sputter_station", "pellicle_station", "die_attacher", "wire_bonder",
    "package_station", "tester",
}

# 池子走 A1：池体方块仍是工艺核心 / 控制器，中控台是 spec 里的必需结构格。
# (x, y, z) = 设计页正面前排的一个 frame 格；(facing, role) 固定 south / SHELL。
POOL_CONSOLE_CELLS = {
    "chemistry_pool": ("unit_operations:machine_console_chemistry_pool", 1, 0, 4),
    "electrolysis_pool": ("unit_operations:machine_console_electrolysis_pool", 1, 0, 4),
}

# 分选机 / 磁压机：中控台直接当控制器（BE 继承旧方块）。
MACHINE_CONSOLE_IDS = {
    "sorting_table": "unit_operations:machine_console_sorting_table",
    "magnetic_press": "unit_operations:machine_console_magnetic_press",
}

ACTUAL_BLOCK = {
    "gas_chamber": ("unit_operations:gas_chamber", "GAS"),
    "blaze_burner": ("create:blaze_burner", "HEAT"),
}


def load():
    s = open(PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    return json.JSONDecoder().raw_decode(s[i:])[0]


def direction_of(text, x, z, w, d):
    for t, f in (("-X", W), ("+X", E), ("-Z", N), ("+Z", S)):
        if t in (text or ""):
            return f
    # 没写方向时按表面推断（优先前后，再左右）
    if z == d - 1:
        return S
    if z == 0:
        return N
    if x == 0:
        return W
    if x == w - 1:
        return E
    return NO


# 2026-11-26 视觉修正：不改设计页 layers，只在生成的 spec 上做少量定点覆盖。
#   · 观察窗：把核心侧面的实体/内壁格换成 g22/g24 玻璃（清掉 CORE_SEALED / NO_GLASS，
#     并让工艺可见）。
#   · 挡唇支撑：pellicle/tester 的 (3,1,3) g21 前挡唇侧向全空、真浮空，在 (3,1,2)
#     补一格 g15 墙做侧锚（不改通用件 g21 模型，避免影响全部用它的机器）。
# (x, y, z) -> (方块 id, 角色)
OVERRIDE_CELLS = {
    "electrolysis_pool": {
        (4, 1, 2): ("unit_operations:machine_g24", "GLASS"),  # 东壁外壳 C -> 石英观察窗
        (3, 1, 2): ("unit_operations:machine_g22", "GLASS"),  # 电解液 L -> 内层观察窗（贯通到核心）
    },
    "wafer_saw": {
        (2, 2, 2): ("unit_operations:machine_g22", "GLASS"),  # 刀护罩 B 顶框 -> 顶部观察窗
    },
    "package_station": {
        (3, 1, 0): ("unit_operations:machine_g24", "GLASS"),  # 后墙 B -> 模具观察窗
    },
    "pellicle_station": {
        (3, 1, 2): ("unit_operations:machine_g15", "SHELL"),  # 右侧补墙，锚住 (3,1,3) 挡唇
    },
    "tester": {
        (3, 1, 2): ("unit_operations:machine_g15", "SHELL"),
    },
}


def apply_overrides(mid, cells, role_counts):
    """把 OVERRIDE_CELLS 应用到 cells 上（原地改），并维护 role_counts。"""
    for (x, y, z), (aid, role) in OVERRIDE_CELLS.get(mid, {}).items():
        hit = None
        for i, (caid, cf, crole, ch, cx, cy, cz) in enumerate(cells):
            if (cx, cy, cz) == (x, y, z):
                hit = (i, crole, ch)
                break
        if hit is None:
            raise RuntimeError("%s 视觉覆盖找不到格 (%d,%d,%d)" % (mid, x, y, z))
        i, old_role, ch = hit
        if old_role != "AIR":
            role_counts[old_role] = role_counts.get(old_role, 0) - 1
        cells[i] = (aid, NO, role, ch, x, y, z)
        role_counts[role] = role_counts.get(role, 0) + 1


def build_spec(mid, data, apply_visual=True):
    machines = data["machines"]
    mapping_list = data["generic"]["mapping"]
    pm = data["generic"]["perMachine"]
    m = machines[mid]
    w, d, h = m["dims"]["w"], m["dims"]["d"], m["dims"]["h"]
    layers = m["layers"]
    if len(layers) != h or any(len(layer) != d for layer in layers):
        raise RuntimeError("%s 尺寸不符: dims=%s layers=%s" % (mid, m["dims"], len(layers)))
    if any(len(row) != w for layer in layers for row in layer):
        raise RuntimeError("%s 行宽不符: w=%d" % (mid, w))
    by_ch = {x["ch"]: x for x in mapping_list if x["machine"] == mid}
    ctrl = pm[mid]["controllerPart"]["id"].split(":")[-1]
    core = pm[mid]["corePart"]["id"].split(":")[-1]
    # 找控制器 / 核心字符
    ctrl_chars = [ch for ch, x in by_ch.items() if x["shape"] == "controller"]
    core_chars = [ch for ch, x in by_ch.items() if x["shape"] == "core"]
    if len(ctrl_chars) != 1 or len(core_chars) != 1:
        raise RuntimeError("%s 控制器/核心字符不唯一: %s %s" % (mid, ctrl_chars, core_chars))
    ctrl_ch, core_ch = ctrl_chars[0], core_chars[0]
    cells = []
    ctrl_pos = None
    core_cells = 0
    role_counts = {}
    for y in range(h):
        for z in range(d):
            for x in range(w):
                ch = layers[y][z][x]
                if ch == ".":
                    cells.append(("minecraft:air", NO, "AIR", None, x, y, z))
                    continue
                e = by_ch.get(ch)
                if e is None:
                    raise RuntimeError("%s 字符 %r 没有 mapping（%d,%d,%d）" % (mid, ch, x, y, z))
                shape = e["shape"]
                if shape == "controller":
                    if mid in PROCESS_STATION_IDS:
                        aid = "unit_operations:machine_console_" + mid
                    elif mid in MACHINE_CONSOLE_IDS:
                        aid = MACHINE_CONSOLE_IDS[mid]
                    else:
                        aid = "unit_operations:" + e["id"]
                    role = "CONTROLLER"
                    facing = direction_of(e.get("roleText"), x, z, w, d)
                    ctrl_pos = (x, y, z, facing)
                elif shape == "core":
                    aid, role = "unit_operations:" + core, "CORE"
                    facing = NO
                    core_cells += 1
                elif shape == "port":
                    aid = "unit_operations:" + e["id"].split(":")[-1]
                    role = PORT_ROLE.get(e["id"].split(":")[-1])
                    if role is None:
                        raise RuntimeError("%s 端口 %s 没有角色" % (mid, e["id"]))
                    facing = direction_of(e.get("roleText"), x, z, w, d)
                elif shape.startswith("g") and e["id"] in ACTUAL_BLOCK:
                    aid, role = ACTUAL_BLOCK[e["id"]]
                    facing = NO
                elif shape.startswith("g"):
                    aid = "unit_operations:machine_" + shape
                    role = ROLE.get(e.get("role"), "FRAME")
                    facing = NO
                else:
                    raise RuntimeError("%s 未知 shape %r" % (mid, shape))
                role_counts[role] = role_counts.get(role, 0) + 1
                cells.append((aid, facing, role, ch, x, y, z))
    # 池子 A1：在正面前排插入必需的中控台结构格（池体仍是控制器）。
    if mid in POOL_CONSOLE_CELLS:
        cid, px, py, pz = POOL_CONSOLE_CELLS[mid]
        for i, (aid, facing, role, ch, x, y, z) in enumerate(cells):
            if (x, y, z) != (px, py, pz):
                continue
            if role not in ("FRAME", "SHELL"):
                raise RuntimeError("%s 中控台格 (%d,%d,%d) 角色是 %s，不是 FRAME/SHELL"
                                   % (mid, px, py, pz, role))
            cells[i] = (cid, 2, "SHELL", ch, x, y, z)
            if role != "SHELL":
                role_counts[role] -= 1
            role_counts["SHELL"] = role_counts.get("SHELL", 0) + 1
            break
        else:
            raise RuntimeError("%s 找不到中控台格 (%d,%d,%d)" % (mid, px, py, pz))
    # 2026-11-26 视觉修正：观察窗 / 挡唇支撑（不改设计页 layers）。
    if apply_visual:
        apply_overrides(mid, cells, role_counts)
    if ctrl_pos is None:
        raise RuntimeError("%s 没有控制器" % mid)
    if role_counts.get("CONTROLLER") != 1:
        raise RuntimeError("%s 控制器格数 %s" % (mid, role_counts.get("CONTROLLER")))
    # 已实现端口角色至多一格：多出来的同角色格降为 SHELL（保留第一个做功能口），
    # 与 MachineSpec 的反查唯一性一致。典型：sorting_table 三个 O 面板只留一个 ITEM_OUT。
    seen_ports = set()
    demoted = []
    for i, (aid, facing, role, ch, x, y, z) in enumerate(cells):
        if role in ("ITEM_IN", "ITEM_OUT", "FE", "STRESS"):
            if role in seen_ports:
                demoted.append((role, ch, x, y, z))
                cells[i] = (aid, facing, "SHELL", ch, x, y, z)
                role_counts[role] -= 1
                role_counts["SHELL"] = role_counts.get("SHELL", 0) + 1
            else:
                seen_ports.add(role)
    if demoted:
        print("%s 端口降级为 SHELL: %s" % (mid, demoted))
    cx, cy, cz, cf = ctrl_pos
    if cf == NO:
        raise RuntimeError("%s 控制器没有朝向" % mid)
    return {
        "id": mid, "w": w, "d": d, "h": h,
        "cx": cx, "cy": cy, "cz": cz, "facing": cf,
        "cells": cells, "core_cells": core_cells, "role_counts": role_counts,
    }


def main():
    data = load()
    specs = []
    for mid in data["order"]:
        if mid == "magnetic_press":
            continue
        spec = build_spec(mid, data)
        specs.append(spec)
        print("%-18s %2dx%2dx%2d ctrl=(%d,%d,%d) front=%d core=%d roles=%s" % (
            spec["id"], spec["w"], spec["h"], spec["d"], spec["cx"], spec["cy"], spec["cz"],
            spec["facing"], spec["core_cells"], spec["role_counts"]))
    # Java
    lines = [
        "/*",
        " * Unit Operations -- 机械动力：工法",
        " * Copyright (c) 2026 Wolkenadler. All Rights Reserved.",
        " * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。",
        " */",
        "",
        "package com.rog.unit_operations.multiblock;",
        "",
        "import java.util.ArrayList;",
        "import java.util.Collections;",
        "import java.util.List;",
        "",
        "/**",
        " * <b>22 台机器的布局表（磁压机保留 pilot {@link MachineSpecs#MAGNETIC_PRESS}）</b> ——",
        " * 由 {@code 工具/gen_machine_specs.py} 从 {@code 预览/通用件总览} 的",
        " * {@code __GENERIC.machines[*].layers} + {@code generic.mapping} 生成，<b>不要手改</b>。",
        " *",
        " * <p>结构格 = 36 通用形状 {@code machine_gXX}；核心 = 23 核心方块；",
        " * 控制器 = 固定中控台 {@code machine_console_<station>}（池子仍是池体 + 中控台",
        " * 结构格）；端口 = 现有方块 id。朝向按设计页 roleText 的 -X/+X/-Z/+Z 解析。",
        " */",
        "public final class MachineSpecsLibrary {",
        "",
        "    private MachineSpecsLibrary() {",
        "    }",
        "",
        "    /** 22 台生成布局（顺序 = 预览页 23 台，去掉磁压机）。 */",
        "    public static final List<MachineSpec> ALL;",
        "",
        "    static {",
        "        List<MachineSpec> list = new ArrayList<>(22);",
    ]
    for spec in specs:
        lines.append("        list.add(build_%s());" % spec["id"])
    lines += [
        "        ALL = Collections.unmodifiableList(list);",
        "    }",
        "",
    ]
    for spec in specs:
        lines.append("    private static MachineSpec build_%s() {" % spec["id"])
        lines.append("        MachineCell[] cells = new MachineCell[%d];" % len(spec["cells"]))
        for i, (aid, facing, role, ch, x, y, z) in enumerate(spec["cells"]):
            extras = EXTRA_ACCEPTS.get((spec["id"], x, y, z), [])
            if extras:
                ids = ", ".join('"%s"' % v for v in [aid] + extras)
                lines.append('        cells[%d] = new MachineCell(new String[]{%s}, %d, MachineRole.%s, false); // %s (%d,%d,%d)'
                             % (i, ids, facing, role, ch, x, y, z))
            else:
                lines.append('        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                             % (i, aid, facing, role, ch, x, y, z))
        lines.append("        return new MachineSpec(\"%s\", %d, %d, %d, %d, %d, %d, %d, cells);"
                     % (spec["id"], spec["w"], spec["h"], spec["d"],
                        spec["cx"], spec["cy"], spec["cz"], spec["facing"]))
        lines.append("    }")
        lines.append("")
    lines += [
        "    /** 一格：单一完整 id + authored 朝向 + 角色。 */",
        "    private static MachineCell cell(String fullId, int facing, MachineRole role) {",
        "        return new MachineCell(new String[] {fullId}, facing, role, false);",
        "    }",
        "}",
    ]
    os.makedirs(os.path.dirname(JAVA), exist_ok=True)
    open(JAVA, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("generated", len(specs), "specs ->", JAVA)


if __name__ == "__main__":
    main()
