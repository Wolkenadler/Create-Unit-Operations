#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_machine_specs.py —— 第四代 22 台机器布局 → MachineSpecsLibrary.java

数据源
------
  · 旧布局 / 锚点 / 控制器 id：**当前** MachineSpecsLibrary.java
    （`audit_machines_visual.parse_library()`，覆盖前先读）
  · 第四代层图：`gen_v4_machines_preview.LAYOUTS` + `build_after(spec, LAYOUTS[mid])`
      A   → 旧锚点格原样保留（block id / facing / role / accepts）
      K   → 统一中控台占位（v4_console）→ 写回该机**既有控制器方块 id**（facing / accepts 原样）
      fi / fo / gp → 标准流体 / 气体口
      其它 → v4 通用件 / 8 功能头 / 饰面（facing -1，role SHELL / GLASS）
      .   → 空气

规则
----
  · `sh:olive` 与 shell 基色相同（shell 基色 = olive），预览生成器会命名成 `v4_shell_olive`；
    39 个已注册 v4 方块里只有 `v4_shell`，且两者贴图逐像素相同 → **归一化到 `v4_shell`**
    （见 V4_ALIAS）。
  · 控制器 id 直接从旧 spec 的 CONTROLLER 格取，并断言旧控制器格坐标 == 层图 K 格坐标。
  · 幂等：当前文件已是第四代时，按同一套层图 token 归一化后重新输出（不依赖旧锚点），
    生成器内部会用读回结果再跑一遍并断言两次输出逐字节一致。

输出
----
  src/main/java/com/rog/unit_operations/multiblock/MachineSpecsLibrary.java

跑法
----
  python 工具/gen_v4_machine_specs.py
"""
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import audit_machines_visual as A        # noqa: E402
import gen_v4_machines_preview as M      # noqa: E402

LIB = A.LIB

# ── 第四代 39 个已注册方块（= ModV4Blocks.IDS，前缀 unit_operations:）──────────
V4_IDS_39 = (
    "v4_beam", "v4_busbar", "v4_cabinet", "v4_cabinet_brick", "v4_cabinet_steel",
    "v4_conveyor", "v4_crucible", "v4_electrode", "v4_grille",
    "v4_head_blade", "v4_head_bond", "v4_head_carrier", "v4_head_ebeam", "v4_head_probe",
    "v4_head_scan", "v4_head_scope", "v4_head_target",
    "v4_hotplate", "v4_platter", "v4_plinth", "v4_plinth_brick", "v4_plinth_graphite",
    "v4_plinth_olive", "v4_plinth_steel", "v4_post", "v4_press_head", "v4_roof_brick",
    "v4_roof_graphite", "v4_roof_olive", "v4_screen", "v4_shell", "v4_shell_brick",
    "v4_shell_graphite", "v4_stage", "v4_tank", "v4_vent",
    "v4_win_amber", "v4_win_blue", "v4_win_quartz",
)
V4_WHITELIST = {"unit_operations:" + x for x in V4_IDS_39}

# 预览生成器的模型命名 → 已注册 id 的归一化（仅 sh:olive：内容与基色 v4_shell 相同）
V4_ALIAS = {"unit_operations:v4_shell_olive": "unit_operations:v4_shell"}

# 端口（旧方块 id 原位保留）
PORT_IDS = {
    "unit_operations:item_input_port",
    "unit_operations:item_output_port",
    "unit_operations:machine_fe_port",
    "unit_operations:machine_stress_port",
    "unit_operations:machine_fluid_port",
    "unit_operations:machine_gas_port",
}

# 非端口 A 锚点（有 BE / 热源的功能方块）
# 2026-12-28：gas_chamber 已退役删除，不在允许名单里（误跑不会替它保留格子）。
EXTRA_ANCHOR_IDS = {
    "create:blaze_burner",
}
ANCHOR_ALLOWED = PORT_IDS | EXTRA_ANCHOR_IDS

# 旧 22 种核心方块 id（v4 里一格都不许出现）
OLD_CORE_IDS = {
    "unit_operations:arc_furnace_melt",
    "unit_operations:chem_pool_liquor",
    "unit_operations:clean_water_vat",
    "unit_operations:develop_trough",
    "unit_operations:die_attacher_place_table",
    "unit_operations:electro_pool_core",
    "unit_operations:etch_chamber",
    "unit_operations:furnace_quartz_tube",
    "unit_operations:inspect_microscope_head",
    "unit_operations:mask_gun_head",
    "unit_operations:package_station_lower_mold",
    "unit_operations:pellicle_mount_platen",
    "unit_operations:polisher_platen",
    "unit_operations:puller_crystal_boule",
    "unit_operations:silicon_ingot_block",
    "unit_operations:sorting_table_scan_head",
    "unit_operations:spin_chuck",
    "unit_operations:sputter_target_carousel",
    "unit_operations:strip_chamber",
    "unit_operations:tester_probe_card",
    "unit_operations:wafer_saw_chuck",
    "unit_operations:wire_bonder_hot_stage",
}
OLD_GENERIC_RE = re.compile(r"^unit_operations:machine_g\d\d$")
OLD_POOL_PORT_PREFIXES = ("unit_operations:chem_pool_", "unit_operations:electro_pool_")
OLD_POOL_CONSOLE_IDS = {
    "unit_operations:machine_console_chemistry_pool",
    "unit_operations:machine_console_electrolysis_pool",
}
POOL_MACHINES = {"chemistry_pool", "electrolysis_pool"}

WINDOW_PARTS = ("win_blue", "win_amber", "win_quartz")


def legacy_controller_id(mid):
    """旧控制器方块 id（化学池/电解池旧池体 id；19 工位 + 分选机 = machine_console_<mid>）。"""
    if mid in POOL_MACHINES:
        return "unit_operations:" + mid
    return "unit_operations:machine_console_" + mid


def expected_controller_id(mid):
    """该机第四代控制器的方块 id。

    · 19 工位 + 分选机 = 既有中控台 {@code machine_console_<mid>}；
    · 2026-12-26 两池重做终端：{@code chemistry_pool_terminal} /
      {@code electrolysis_pool_terminal}（旧 {@code chemistry_pool} / {@code electrolysis_pool}
      仍注册但与 spec 脱钩）。
    """
    if mid in POOL_MACHINES:
        return "unit_operations:" + mid + "_terminal"
    return "unit_operations:machine_console_" + mid


def v4_cell_for_token(tok):
    """层图 token → (blockId, facing, role, accepts)；与 build_after 的命名规则一致。"""
    base, _, fin = tok.partition(":")
    if base not in M.TOK:
        raise AssertionError("未知 token %r" % (tok,))
    pid = M.TOK[base]
    fin2 = fin if fin else None
    fb = M.FIN_BASE_PID.get(pid)
    if fin2 is not None and fb is not None:
        raw_id = "unit_operations:v4_%s_%s" % (pid, fin2)
    else:
        raw_id = "unit_operations:v4_" + pid
    bid = V4_ALIAS.get(raw_id, raw_id)
    role = "GLASS" if pid in WINDOW_PARTS else "SHELL"
    return (bid, -1, role, [bid]), raw_id


def _grid_dims(mid, grid):
    sy = len(grid)
    if sy == 0 or not grid[0]:
        raise AssertionError("%s 层图为空" % mid)
    sz = len(grid[0])
    sx = len(grid[0][0])
    for y, layer in enumerate(grid):
        if len(layer) != sz:
            raise AssertionError("%s y=%d 行数 %d != %d" % (mid, y, len(layer), sz))
        for z, row in enumerate(layer):
            if len(row) != sx:
                raise AssertionError("%s y=%d z=%d 列数 %d != %d" % (mid, y, z, len(row), sx))
    return sx, sy, sz


def generate_from(specs, already_v4):
    """读当前 specs（v3 或 v4）+ LAYOUTS → 归一化的第四代 specs。"""
    out = []
    tokens_by_mid = {}
    with tempfile.TemporaryDirectory(prefix="uop_v4gen_") as tmp:
        old_pooltex = M.POOLTEX
        M.POOLTEX = tmp  # ensure_model 只写临时目录，不碰预览目录
        try:
            for sp in specs:
                mid = sp["id"]
                if mid not in M.LAYOUTS:
                    raise AssertionError("%s 没有第四代层图" % mid)
                grid = M.parse_grid(M.LAYOUTS[mid])
                sx, sy, sz = _grid_dims(mid, grid)
                if (sp["sizeX"], sp["sizeY"], sp["sizeZ"]) != (sx, sy, sz):
                    raise AssertionError("%s 尺寸 %dx%dx%d != 层图 %dx%dx%d" % (
                        mid, sp["sizeX"], sp["sizeY"], sp["sizeZ"], sx, sy, sz))
                old_cells = [tuple(c) for c in sp["cells_flat"]]
                if not already_v4:
                    after, _info = M.build_after(sp, M.LAYOUTS[mid])
                    src_cells = [tuple(c) for c in after["cells_flat"]]
                else:
                    src_cells = old_cells

                ctrl_idx = [i for i, c in enumerate(old_cells) if c[2] == "CONTROLLER"]
                if len(ctrl_idx) != 1:
                    raise AssertionError("%s 当前 spec 控制器格数 %d != 1" % (mid, len(ctrl_idx)))
                ctrl_i = ctrl_idx[0]
                want_ctrl = expected_controller_id(mid)
                legacy_ctrl = legacy_controller_id(mid)
                if old_cells[ctrl_i][0] not in (legacy_ctrl, want_ctrl):
                    raise AssertionError("%s 旧控制器 id %s 既不是旧 id %s 也不是期望 %s" % (
                        mid, old_cells[ctrl_i][0], legacy_ctrl, want_ctrl))

                new_cells = []
                for i in range(sx * sy * sz):
                    x, y, z = A.cell_xyz(sp, i)
                    tok = grid[y][z][x]
                    s = src_cells[i]
                    o = old_cells[i]
                    if tok == "A":
                        if not already_v4 and s != o:
                            raise AssertionError("%s (%d,%d,%d) A 锚点被 build_after 改动: %r -> %r"
                                                 % (mid, x, y, z, o, s))
                        cell = o if not already_v4 else s
                        if cell[2] in ("CORE", "CONTROLLER", "AIR", "IGNORED"):
                            raise AssertionError("%s (%d,%d,%d) A 锚点角色异常 %s"
                                                 % (mid, x, y, z, cell[2]))
                        if cell[0] not in ANCHOR_ALLOWED:
                            raise AssertionError("%s (%d,%d,%d) A 锚点方块不在白名单 %s"
                                                 % (mid, x, y, z, cell[0]))
                        if cell[0].startswith("unit_operations:v4_"):
                            raise AssertionError("%s (%d,%d,%d) A 锚点不能是 v4 方块 %s"
                                                 % (mid, x, y, z, cell[0]))
                        # 旧 cell 的备用 accepts 里可能还挂着旧 36 通用形状（例如化学池热口
                        # 的 machine_g34）；第四代旧形状全部抛弃 ⇒ 从 accepts 里滤掉，
                        # 保留其余（create:blaze_burner 等）。
                        clean_acc = [a for a in cell[3] if not OLD_GENERIC_RE.match(a)]
                        if not clean_acc:
                            raise AssertionError("%s (%d,%d,%d) A 锚点 accepts 全被滤空 %r"
                                                 % (mid, x, y, z, cell[3]))
                        if clean_acc != list(cell[3]):
                            cell = (cell[0], cell[1], cell[2], clean_acc)
                    elif tok == "K":
                        if i != ctrl_i:
                            raise AssertionError("%s K 格坐标 (%d,%d,%d) 与旧控制器格不一致"
                                                 % (mid, x, y, z))
                        if not already_v4:
                            if s[0] != "unit_operations:v4_console" or s[2] != "CONTROLLER":
                                raise AssertionError("%s K 格 build_after 没给 v4_console 占位: %r"
                                                     % (mid, s))
                        # 旧 CONTROLLER 格 / 已生成格提供 facing / accepts；两池的方块 id
                        # 映射为新终端（其它机器保持原中控台 id）。
                        base = o if not already_v4 else s
                        if base[0] == want_ctrl:
                            cell = base
                        elif base[0] == legacy_ctrl:
                            mapped_acc = [want_ctrl] + [
                                a for a in base[3] if a != base[0]
                            ]
                            cell = (want_ctrl, base[1], base[2], mapped_acc)
                        else:
                            raise AssertionError("%s K 格控制器 id 异常: %s（旧 %s / 期望 %s）"
                                                 % (mid, base[0], legacy_ctrl, want_ctrl))
                        if cell[2] != "CONTROLLER":
                            raise AssertionError("%s K 格角色 %s != CONTROLLER" % (mid, cell[2]))
                        if cell[0] != want_ctrl or cell[0].startswith("unit_operations:v4_"):
                            raise AssertionError("%s K 格控制器 id 异常: %s" % (mid, cell[0]))
                        if cell[3][0] != cell[0]:
                            raise AssertionError("%s K 格 accepts 首位 != 自身: %r" % (mid, cell[3]))
                    elif tok == ".":
                        cell = ("minecraft:air", -1, "AIR", ["minecraft:air"])
                        if s[2] != "AIR" or s[0] != "minecraft:air":
                            raise AssertionError("%s (%d,%d,%d) '.' 格来源不是空气: %r"
                                                 % (mid, x, y, z, s))
                    elif tok in M.SPECIAL:
                        bid, facing, role = M.SPECIAL[tok]
                        cell = (bid, facing, role, [bid])
                        if (s[0], s[1], s[2]) != (bid, facing, role):
                            raise AssertionError("%s (%d,%d,%d) 特殊口 %s 与 build_after 不一致: %r"
                                                 % (mid, x, y, z, tok, s))
                    else:
                        cell, raw_id = v4_cell_for_token(tok)
                        src_bid = raw_id if not already_v4 else cell[0]
                        if (s[0], s[1], s[2]) != (src_bid, cell[1], cell[2]):
                            raise AssertionError("%s (%d,%d,%d) token %s 映射不一致: build_after=%r 期望=%r"
                                                 % (mid, x, y, z, tok, s, cell))
                    new_cells.append(cell)

                out.append({
                    "id": mid,
                    "sizeX": sx, "sizeY": sy, "sizeZ": sz,
                    "controllerX": sp["controller"][0],
                    "controllerY": sp["controller"][1],
                    "controllerZ": sp["controller"][2],
                    "authoredMachineFacing": sp["authoredMachineFacing"],
                    "cells_flat": new_cells,
                })
                tokens_by_mid[mid] = grid
        finally:
            M.POOLTEX = old_pooltex
    return out, tokens_by_mid


def self_check(out_specs, tokens_by_mid, ids_before):
    """生成器自检：22 台 / 1 控制器 / 无 CORE / 无旧 id / 白名单 / 尺寸。"""
    if len(out_specs) != 22:
        raise AssertionError("生成 %d 台 != 22" % len(out_specs))
    ids = [s["id"] for s in out_specs]
    if len(set(ids)) != 22 or ids != ids_before:
        raise AssertionError("机器集合 / 顺序变化: %s -> %s" % (ids_before, ids))
    ctrl_report = []
    for sp in out_specs:
        mid = sp["id"]
        sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
        grid = tokens_by_mid[mid]
        if (sx, sy, sz) != _grid_dims(mid, grid):
            raise AssertionError("%s 输出尺寸与层图不一致" % mid)
        cells = sp["cells_flat"]
        if len(cells) != sx * sy * sz:
            raise AssertionError("%s cells 数 %d != %d" % (mid, len(cells), sx * sy * sz))
        ctrls = [(i, A.cell_xyz(sp, i), c) for i, c in enumerate(cells) if c[2] == "CONTROLLER"]
        if len(ctrls) != 1:
            raise AssertionError("%s CONTROLLER 数 %d != 1" % (mid, len(ctrls)))
        ci, cxyz, ccell = ctrls[0]
        x, y, z = A.cell_xyz(sp, ci)
        if grid[y][z][x] != "K":
            raise AssertionError("%s CONTROLLER 不在 K 格" % mid)
        if (sp["controllerX"], sp["controllerY"], sp["controllerZ"]) != cxyz:
            raise AssertionError("%s MachineSpec 控制器坐标 != CONTROLLER 格" % mid)
        if ccell[0] != expected_controller_id(mid):
            raise AssertionError("%s CONTROLLER id %s != 期望 %s"
                                 % (mid, ccell[0], expected_controller_id(mid)))
        ctrl_report.append((mid, ccell[0]))
        allowed = V4_WHITELIST | PORT_IDS | EXTRA_ANCHOR_IDS | {ccell[0]}
        for i, c in enumerate(cells):
            bid, facing, role, accepts = c[0], c[1], c[2], c[3]
            x, y, z = A.cell_xyz(sp, i)
            tok = grid[y][z][x]
            if role == "CORE":
                raise AssertionError("%s (%d,%d,%d) 仍是 CORE" % (mid, x, y, z))
            if role == "AIR":
                if bid != "minecraft:air":
                    raise AssertionError("%s (%d,%d,%d) AIR 格方块 %s" % (mid, x, y, z, bid))
                continue
            if role == "IGNORED":
                raise AssertionError("%s (%d,%d,%d) 出现 IGNORED" % (mid, x, y, z))
            if OLD_GENERIC_RE.match(bid):
                raise AssertionError("%s (%d,%d,%d) 旧通用形状 %s" % (mid, x, y, z, bid))
            if bid in OLD_CORE_IDS:
                raise AssertionError("%s (%d,%d,%d) 旧核心 %s" % (mid, x, y, z, bid))
            if bid in OLD_POOL_CONSOLE_IDS:
                raise AssertionError("%s (%d,%d,%d) 旧池中控台结构格 %s" % (mid, x, y, z, bid))
            if bid in ("unit_operations:chemistry_pool", "unit_operations:electrolysis_pool"):
                raise AssertionError("%s (%d,%d,%d) 旧池方块仍出现在 spec 主 id %s"
                                     % (mid, x, y, z, bid))
            if bid.startswith(OLD_POOL_PORT_PREFIXES):
                raise AssertionError("%s (%d,%d,%d) 旧池专用口 %s" % (mid, x, y, z, bid))
            if bid not in allowed:
                raise AssertionError("%s (%d,%d,%d) 方块不在白名单: %s" % (mid, x, y, z, bid))
            if bid.startswith("unit_operations:v4_"):
                if facing != -1:
                    raise AssertionError("%s (%d,%d,%d) v4 格有朝向 %d" % (mid, x, y, z, facing))
                if tok in ("A", "K", ".") or tok in M.SPECIAL:
                    raise AssertionError("%s (%d,%d,%d) token %s 却是 v4 方块" % (mid, x, y, z, tok))
                pid = M.TOK.get(tok.partition(":")[0])
                want_role = "GLASS" if pid in WINDOW_PARTS else "SHELL"
                if role != want_role:
                    raise AssertionError("%s (%d,%d,%d) role %s != %s" % (mid, x, y, z, role, want_role))
                if accepts != [bid]:
                    raise AssertionError("%s (%d,%d,%d) v4 格 accepts 异常 %r" % (mid, x, y, z, accepts))
            if accepts[0] != bid:
                raise AssertionError("%s (%d,%d,%d) accepts 首位 != block id" % (mid, x, y, z))
            for acc in accepts:
                if OLD_GENERIC_RE.match(acc):
                    raise AssertionError("%s (%d,%d,%d) accepts 含旧通用形状 %s"
                                         % (mid, x, y, z, acc))
                if acc in OLD_CORE_IDS or acc.startswith(OLD_POOL_PORT_PREFIXES):
                    raise AssertionError("%s (%d,%d,%d) accepts 含旧 id %s" % (mid, x, y, z, acc))
    return ctrl_report


def _java_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def render_java(specs, tokens_by_mid):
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
        " * <b>22 台机器的布局表（第四代布局；磁压机保留 pilot {@link MachineSpecs#MAGNETIC_PRESS}）</b> ——",
        " * 由 {@code 工具/gen_v4_machine_specs.py} 从 {@code 预览/第四代-机器-20261224} 层图",
        " * （{@code gen_v4_machines_preview.py} 的 {@code LAYOUTS}）生成，<b>不要手改</b>。",
        " *",
        " * <p>第四代布局：<b>无核心方块</b>；结构 / 功能格 = 39 个第四代通用件 {@code v4_*}",
        " * （通用件 24 件 + 8 功能头 + 饰面变体）；控制器 = 各机既有中控台（外观 = 统一中控台：",
        " * 19 个工位 + 分选机 = {@code machine_console_<station>}，两台池子 = 第四代终端",
        " * {@code chemistry_pool_terminal} / {@code electrolysis_pool_terminal}）；",
        " * 端口 / 热源原位原朝向保留；",
        " * 旧核心 / 旧通用形状 {@code machine_gXX} / 旧池方块 / 旧专用口不再出现。",
        " */",
        "public final class MachineSpecsLibrary {",
        "",
        "    private MachineSpecsLibrary() {",
        "    }",
        "",
        "    /** 22 台生成布局（顺序 = 第四代层图 22 台，不含磁压机）。 */",
        "    public static final List<MachineSpec> ALL;",
        "",
        "    static {",
        "        List<MachineSpec> list = new ArrayList<>(22);",
    ]
    for sp in specs:
        lines.append("        list.add(build_%s());" % sp["id"])
    lines += [
        "        ALL = Collections.unmodifiableList(list);",
        "    }",
        "",
    ]
    for sp in specs:
        mid = sp["id"]
        sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
        cells = sp["cells_flat"]
        grid = tokens_by_mid[mid]
        lines.append("    private static MachineSpec build_%s() {" % mid)
        lines.append("        MachineCell[] cells = new MachineCell[%d];" % len(cells))
        for i, (bid, facing, role, accepts) in enumerate(cells):
            x, y, z = A.cell_xyz(sp, i)
            tok = grid[y][z][x]
            if len(accepts) > 1:
                ids = ", ".join('"%s"' % _java_str(a) for a in accepts)
                lines.append(
                    '        cells[%d] = new MachineCell(new String[]{%s}, %d, MachineRole.%s, false); // %s (%d,%d,%d)'
                    % (i, ids, facing, role, tok, x, y, z))
            else:
                lines.append(
                    '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                    % (i, _java_str(bid), facing, role, tok, x, y, z))
        lines.append('        return new MachineSpec("%s", %d, %d, %d, %d, %d, %d, %d, cells);'
                     % (mid, sx, sy, sz,
                        sp["controllerX"], sp["controllerY"], sp["controllerZ"],
                        sp["authoredMachineFacing"]))
        lines.append("    }")
        lines.append("")
    lines += [
        "    /** 一格：单一完整 id + authored 朝向 + 角色。 */",
        "    private static MachineCell cell(String fullId, int facing, MachineRole role) {",
        "        return new MachineCell(new String[] {fullId}, facing, role, false);",
        "    }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def _assert_readback(rb_specs, out_specs):
    if len(rb_specs) != len(out_specs):
        raise AssertionError("读回 %d 台 != %d" % (len(rb_specs), len(out_specs)))
    for a, b in zip(rb_specs, out_specs):
        if a["id"] != b["id"] or (a["sizeX"], a["sizeY"], a["sizeZ"]) != (b["sizeX"], b["sizeY"], b["sizeZ"]):
            raise AssertionError("读回机器头不一致: %s" % a["id"])
        if a["controller"] != [b["controllerX"], b["controllerY"], b["controllerZ"]]:
            raise AssertionError("%s 读回控制器坐标不一致" % a["id"])
        if a["authoredMachineFacing"] != b["authoredMachineFacing"]:
            raise AssertionError("%s 读回 authoredMachineFacing 不一致" % a["id"])
        ac = a["cells_flat"]
        bc = b["cells_flat"]
        if len(ac) != len(bc):
            raise AssertionError("%s 读回格数不一致" % a["id"])
        for i, (x, y) in enumerate(zip(ac, bc)):
            xt = (x[0], x[1], x[2], list(x[3]))
            yt = (y[0], y[1], y[2], list(y[3]))
            if xt != yt:
                raise AssertionError("%s 格 %d 读回不一致: %r != %r" % (a["id"], i, xt, yt))


def main():
    old_specs = A.parse_library()
    if len(old_specs) != 22:
        raise AssertionError("当前库解析到 %d 台 != 22" % len(old_specs))
    ids_before = [s["id"] for s in old_specs]
    already_v4 = any(c[0].startswith("unit_operations:v4_")
                     for s in old_specs for c in s["cells_flat"])

    out_specs, tokens_by_mid = generate_from(old_specs, already_v4)
    ctrl_report = self_check(out_specs, tokens_by_mid, ids_before)
    java_text = render_java(out_specs, tokens_by_mid)

    old_text = open(LIB, encoding="utf-8").read() if os.path.exists(LIB) else ""
    os.makedirs(os.path.dirname(LIB), exist_ok=True)
    tmp_path = LIB + ".tmp"
    open(tmp_path, "w", encoding="utf-8", newline="\n").write(java_text)
    os.replace(tmp_path, LIB)
    changed = (java_text != old_text)

    # 读回校验（A.parse_library 仍能解析新文件且逐格一致）
    rb = A.parse_library()
    _assert_readback(rb, out_specs)

    # 幂等自检：用读回的第四代库再生成一次，必须与本次输出逐字节一致
    out2, tokens2 = generate_from(rb, True)
    self_check(out2, tokens2, ids_before)
    java2 = render_java(out2, tokens2)
    if java2 != java_text:
        raise AssertionError("幂等自检失败：第二次生成输出不一致")

    print("generated %d specs -> %s (%s)" % (
        len(out_specs), LIB, "changed" if changed else "unchanged"))
    print("already_v4_input=%s  readback=OK  idempotent=OK" % already_v4)
    for sp in out_specs:
        cells = sp["cells_flat"]
        solid = sum(1 for c in cells if c[2] not in ("AIR", "IGNORED"))
        roles = {}
        for c in cells:
            roles[c[2]] = roles.get(c[2], 0) + 1
        ctrl = next(c[0] for c in cells if c[2] == "CONTROLLER")
        print("  %-18s %2dx%2dx%2d cells=%-3d solid=%-3d  %s  roles=%s" % (
            sp["id"], sp["sizeX"], sp["sizeY"], sp["sizeZ"], len(cells), solid,
            ctrl, {k: v for k, v in sorted(roles.items())}))


if __name__ == "__main__":
    main()
