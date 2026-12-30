#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v5_machine_specs.py —— 新一系 v5 布局 → 三份 MachineSpec Java

数据源（只读真值）
------------------
  · 23 台（22 库机 + 磁压机）：预览/新一系-20261227/_work/<mid>/machine.json
    （+ 该目录 parts.py 的 SPECIAL；共享 _shared/kit.py 的 PART / TOK2PID）
  · 8 台气体机：预览/新一系-气体-20261227/_work/<mid>/machine.json
    （+ parts.py 的 SPECIAL；共享 _shared/kit.py）
  · 5 台冶金缺失机器：预览/新一系-冶金-20261228/_work/<mid>/machine.json
  · 1 台压滤：预览/新一系-压滤-20261228/_work/<mid>/machine.json（filter_press 板框压滤机）

token → 方块（规则与 预览/新一系-*/_shared/render.py 的 tok_kind 同口径）
-------------------------------------------------------------------------
  · '.'            → minecraft:air（AIR，facing -1）
  · 'K:<face>'     → 控制器（CONTROLLER，facing = N0/E1/S2/W3）：
                     两池 = chemistry_pool_terminal / electrolysis_pool_terminal；
                     其余（19 工位 + 分选机 + 磁压机 + 8 气体机）= machine_console_<mid>
  · 'IN/OUT/FE/STRESS/GAS/FLUID_IN/FLUID_OUT:<face>' → 标准端口（facing 取后缀）
  · 'HEAT' / 'HEAT:<f>' → create:blaze_burner（role HEAT，facing -1）
  · kit '<tok>[:fin][:face]' → v5k_<pid>（基色 base_fin）或 v5k_<pid>_<fin>（其余 4 饰面，
     仅 5 件可换饰面件）；role SHELL；facing：kit.PART[pid]["facing"]=="4" 时取 :face
     （缺省 0=north，与 render.py 一致），"none" 时 -1。
  · special '<tok>[:face]' → v5s_<pid>（按**本机** parts.py 解析 token→pid，允许跨机重名
     token 如 ec/fl/hc/sd）；role SHELL；facing：parts.py facing=="4" 时取 :face（缺省 0），
     "none" 时 -1。

产物（三份都被 工具/gen_blueprint_machines.py / gen_blueprint_gas.py 的正则解析）
--------------------------------------------------------------------------------
  src/main/java/com/rog/unit_operations/multiblock/MachineSpecsLibrary.java  （22 台，build_<mid>）
  src/main/java/com/rog/unit_operations/multiblock/GasMachineSpecs.java      （8 台）
  src/main/java/com/rog/unit_operations/multiblock/MetallurgyMachineSpecs.java（6 台：冶金缺失 5 + 板框压滤机）
  src/main/java/com/rog/unit_operations/multiblock/MachineSpecs.java         （只重写磁压机
      常量段 + buildMagneticPress() 方法体；保持 cells.add(block(KEY, MachineRole.X[, MachineSpec.F)]);
      风格，仍能被 parse_pilot() 解析；其余手写部分与 32 台注册顺序不动）

跑法
----
  python 工具/gen_v5_machine_specs.py              # 生成 + 读回自检 + 幂等自检
  python 工具/gen_v5_machine_specs.py --verify-only  # 只校验产物与生成器输出逐字节一致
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
if HERE not in sys.path:
    sys.path.insert(0, HERE)

ML = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "multiblock")
LIB = os.path.join(ML, "MachineSpecsLibrary.java")
GAS = os.path.join(ML, "GasMachineSpecs.java")
MET = os.path.join(ML, "MetallurgyMachineSpecs.java")
MACH = os.path.join(ML, "MachiningMachineSpecs.java")
SPECS = os.path.join(ML, "MachineSpecs.java")

NEW_ROOT = os.path.join(ROOT, "预览", "新一系-20261227")
GAS_ROOT = os.path.join(ROOT, "预览", "新一系-气体-20261227")
MET_ROOT = os.path.join(ROOT, "预览", "新一系-冶金-20261228")
MACH_ROOT = os.path.join(ROOT, "预览", "新一系-机床车床-20261228")
FILTER_ROOT = os.path.join(ROOT, "预览", "新一系-压滤-20261228")

# 22 台库机注册顺序（与旧 MachineSpecsLibrary.ALL 一致）
LIB_ORDER = [
    "zone_refiner", "crystal_puller", "chemistry_pool", "electrolysis_pool",
    "arc_furnace", "wafer_saw", "polisher", "clean_station", "furnace_station",
    "spin_coater", "develop_station", "etch_station", "strip_station",
    "inspect_station", "mask_writer", "sputter_station", "pellicle_station",
    "die_attacher", "wire_bonder", "package_station", "tester", "sorting_table",
]
# 8 台气体机注册顺序（与旧 GasMachineSpecs.ALL 一致）
GAS_ORDER = [
    "cryo_air_tower", "ammonia_synthesis_tower", "steam_reformer",
    "ozone_generator", "cvd_furnace", "gas_mixer", "atmosphere_collector",
    "bottling_station",
]
# 6 台冶金 / 压滤机器注册顺序（2026-12-28 实装：焙烧回转窑 / 熔铸炉 / 真空电弧炉 / 真空烧结炉 /
# 选矿浸出槽 + 板框压滤机 filter_press（压滤套件 预览/新一系-压滤-20261228））
MET_ORDER = [
    "roasting_kiln", "melting_furnace", "vacuum_arc_furnace",
    "sintering_furnace", "leaching_vat", "filter_press",
]
# 2 台机床 / 车床重置（2026-12-28：车床 lathe + 卧式铣床 machine_tool）
MACH_ORDER = [
    "lathe", "machine_tool",
]

PRESS_MID = "magnetic_press"

POOL_MACHINES = {"chemistry_pool", "electrolysis_pool"}

FACINGS = {"N": 0, "E": 1, "S": 2, "W": 3}
FACE_ZH = {"N": "北", "E": "东", "S": "南", "W": "西"}
FACING_JAVA = ["NORTH", "EAST", "SOUTH", "WEST"]

# authoredMachineFacing：新一系所有层图正面（K:S / 前沿）朝南 = 2
AUTHORED_MACHINE_FACING = 2

PORT_SPEC = {
    "IN": ("item_input_port", "ITEM_IN"),
    "OUT": ("item_output_port", "ITEM_OUT"),
    "FE": ("machine_fe_port", "FE"),
    "STRESS": ("machine_stress_port", "STRESS"),
    "GAS": ("machine_gas_port", "GAS"),
    "FLUID_IN": ("machine_fluid_port", "FLUID_IN"),
    "FLUID_OUT": ("machine_fluid_port", "FLUID_OUT"),
}
PORT_ORDER = ("FE", "STRESS", "GAS", "FLUID_IN", "FLUID_OUT", "IN", "OUT")


def controller_short_id(mid):
    if mid in POOL_MACHINES:
        return mid + "_terminal"
    return "machine_console_" + mid


# ── 模块加载（kit / parts）─────────────────────────────────────────────────

def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_kit(shared_dir):
    """载入 _shared/kit.py 并注册为模块名 'kit'（parts.py 内部 `import kit` 依赖它）。"""
    path = os.path.join(shared_dir, "kit.py")
    mod = _load_module(path, "kit")
    if not hasattr(mod, "PART") or not hasattr(mod, "TOK2PID"):
        raise AssertionError("kit.py 缺 PART / TOK2PID: %s" % path)
    return mod


def load_machine_json(work_root, mid):
    path = os.path.join(work_root, "_work", mid, "machine.json")
    with open(path, encoding="utf-8") as f:
        mj = json.load(f)
    if mj.get("id") != mid:
        raise AssertionError("%s machine.json id=%r != %r" % (path, mj.get("id"), mid))
    return mj


def load_special(work_root, mid, suite_tag):
    path = os.path.join(work_root, "_work", mid, "parts.py")
    if not os.path.isfile(path):
        return {}
    mod = _load_module(path, "v5spec_%s_%s" % (suite_tag, mid))
    by_tok = {}
    for p in getattr(mod, "SPECIAL", []):
        tok = p["token"]
        if tok in by_tok:
            raise AssertionError("%s parts.py token %r 重复" % (mid, tok))
        facing = p.get("facing", "none")
        if facing not in ("none", "4"):
            raise AssertionError("%s special %s facing 只能是 none/4: %r" % (mid, p["pid"], facing))
        by_tok[tok] = p
    return by_tok


# ── token 解析 ─────────────────────────────────────────────────────────────

def kit_block_short(kitmod, pid, fin):
    p = kitmod.PART[pid]
    if p.get("fins"):
        if fin not in kitmod.FINISHES:
            raise AssertionError("kit %s 未知饰面 %r" % (pid, fin))
        if fin == p["base_fin"]:
            return "v5k_" + pid
        return "v5k_%s_%s" % (pid, fin)
    return "v5k_" + pid


def resolve_token(mid, tok, special_by_tok, kitmod):
    """token → dict(bid, facing, role[, port])；与 render.py tok_kind 同口径。"""
    if tok == ".":
        return {"bid": "minecraft:air", "facing": -1, "role": "AIR"}
    parts = tok.split(":")
    base, sufs = parts[0], parts[1:]

    if base == "K":
        if len(sufs) != 1 or sufs[0] not in FACINGS:
            raise AssertionError("%s K token 需带单个朝向后缀: %r" % (mid, tok))
        return {
            "bid": "unit_operations:" + controller_short_id(mid),
            "facing": FACINGS[sufs[0]],
            "role": "CONTROLLER",
        }

    if base in PORT_SPEC:
        if len(sufs) != 1 or sufs[0] not in FACINGS:
            raise AssertionError("%s 端口 %r 必须带单个朝向后缀" % (mid, tok))
        short, role = PORT_SPEC[base]
        return {
            "bid": "unit_operations:" + short,
            "facing": FACINGS[sufs[0]],
            "role": role,
            "port": base,
            "face": sufs[0],
        }

    if base == "HEAT":
        # 后缀可写可不写（如 HEAT:U）；与 render.py 一致：只限一个后缀，忽略内容。
        if len(sufs) > 1:
            raise AssertionError("%s %r 后缀非法" % (mid, tok))
        return {"bid": "create:blaze_burner", "facing": -1, "role": "HEAT"}

    if base == "VB":
        # 原版红砖方块 minecraft:bricks（无 facing 属性 → NO_FACING = -1）；与 render.py 同口径。
        if sufs:
            raise AssertionError("%s VB token 不接受后缀: %r" % (mid, tok))
        return {"bid": "minecraft:bricks", "facing": -1, "role": "SHELL"}

    if base in special_by_tok:
        p = special_by_tok[base]
        facing_attr = p.get("facing", "none")
        if facing_attr == "4":
            if len(sufs) == 0:
                face = 0        # 与 render.py 缺省 rot 0（north）一致
            elif len(sufs) == 1 and sufs[0] in FACINGS:
                face = FACINGS[sufs[0]]
            else:
                raise AssertionError("%s 特殊件 %r 朝向后缀非法" % (mid, tok))
        else:
            if sufs:
                raise AssertionError("%s 特殊件 %r（facing=none）不接受后缀" % (mid, tok))
            face = -1
        return {
            "bid": "unit_operations:v5s_" + p["pid"],
            "facing": face,
            "role": "SHELL",
        }

    if base in kitmod.TOK2PID:
        pid = kitmod.TOK2PID[base]
        p = kitmod.PART[pid]
        fin = None
        face = None
        for s in sufs:
            if s in kitmod.FINISHES and p.get("fins") and fin is None:
                fin = s
            elif s in FACINGS and p.get("facing") == "4" and face is None:
                face = FACINGS[s]
            else:
                raise AssertionError("%s kit token %r 后缀非法（%s）" % (mid, tok, pid))
        if fin is None:
            fin = p["base_fin"]
        if p.get("facing") == "4":
            facing = 0 if face is None else face
        else:
            facing = -1
        return {
            "bid": "unit_operations:" + kit_block_short(kitmod, pid, fin),
            "facing": facing,
            "role": "SHELL",
        }

    raise AssertionError("%s 未知 token %r" % (mid, tok))


# ── 层图解析 ───────────────────────────────────────────────────────────────

def parse_grid(mid, layout):
    layers, cur = [], None
    for raw in layout.strip("\n").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("y="):
            cur = []
            layers.append(cur)
            continue
        if cur is None:
            raise AssertionError("%s layout 在 y= 之前出现层行" % mid)
        cur.append(line.split())
    if not layers or not layers[0] or not layers[0][0]:
        raise AssertionError("%s layout 为空" % mid)
    sz = len(layers[0])
    sx = len(layers[0][0])
    for y, layer in enumerate(layers):
        if len(layer) != sz:
            raise AssertionError("%s y=%d 行数 %d != %d" % (mid, y, len(layer), sz))
        for z, row in enumerate(layer):
            if len(row) != sx:
                raise AssertionError("%s y=%d z=%d 列数 %d != %d" % (mid, y, z, len(row), sx))
    return layers  # layers[y][z][x]


def build_spec(mid, mj, special_by_tok, kitmod):
    grid = parse_grid(mid, mj["layout"])
    sy = len(grid)
    sz = len(grid[0])
    sx = len(grid[0][0])
    cells = []
    for y in range(sy):
        for z in range(sz):
            for x in range(sx):
                tok = grid[y][z][x]
                r = resolve_token(mid, tok, special_by_tok, kitmod)
                cells.append({
                    "x": x, "y": y, "z": z, "tok": tok,
                    "bid": r["bid"], "facing": r["facing"], "role": r["role"],
                    "port": r.get("port"), "face": r.get("face"),
                })
    ctrls = [c for c in cells if c["role"] == "CONTROLLER"]
    if len(ctrls) != 1:
        raise AssertionError("%s CONTROLLER 格数 %d != 1" % (mid, len(ctrls)))
    ctrl = ctrls[0]
    if ctrl["bid"] != "unit_operations:" + controller_short_id(mid):
        raise AssertionError("%s 控制器 id 异常: %s" % (mid, ctrl["bid"]))
    if ctrl["facing"] != AUTHORED_MACHINE_FACING:
        raise AssertionError("%s 控制器朝向 %d != SOUTH(2)" % (mid, ctrl["facing"]))
    return {
        "id": mid, "zh": mj.get("zh", mid),
        "sizeX": sx, "sizeY": sy, "sizeZ": sz,
        "controllerX": ctrl["x"], "controllerY": ctrl["y"], "controllerZ": ctrl["z"],
        "authoredMachineFacing": AUTHORED_MACHINE_FACING,
        "cells": cells,
    }


def self_check_specs(specs, expected_order):
    ids = [s["id"] for s in specs]
    if ids != expected_order:
        raise AssertionError("机器集合 / 顺序变化: %s != %s" % (ids, expected_order))
    for sp in specs:
        mid = sp["id"]
        sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
        cells = sp["cells"]
        if len(cells) != sx * sy * sz:
            raise AssertionError("%s cells 数 %d != %d" % (mid, len(cells), sx * sy * sz))
        role_seen = {}
        for i, c in enumerate(cells):
            if c["x"] != i % sx or c["z"] != (i // sx) % sz or c["y"] != i // (sx * sz):
                raise AssertionError("%s 格 %d 坐标与格号不一致" % (mid, i))
            if c["role"] == "AIR":
                if c["bid"] != "minecraft:air" or c["facing"] != -1:
                    raise AssertionError("%s (%d,%d,%d) AIR 格异常" % (mid, c["x"], c["y"], c["z"]))
                continue
            bid = c["bid"]
            if not (bid.startswith("unit_operations:v5k_")
                    or bid.startswith("unit_operations:v5s_")
                    or bid in ("unit_operations:item_input_port",
                               "unit_operations:item_output_port",
                               "unit_operations:machine_fe_port",
                               "unit_operations:machine_stress_port",
                               "unit_operations:machine_gas_port",
                               "unit_operations:machine_fluid_port",
                               "create:blaze_burner", "minecraft:bricks")
                    or bid == "unit_operations:" + controller_short_id(mid)):
                raise AssertionError("%s (%d,%d,%d) 非法方块 %s" % (mid, c["x"], c["y"], c["z"], bid))
            if c["facing"] < -1 or c["facing"] > 3:
                raise AssertionError("%s (%d,%d,%d) facing 越界 %d" % (mid, c["x"], c["y"], c["z"], c["facing"]))
            if c["role"] in ("SHELL",) and c["facing"] != -1:
                # kit/special 的 facing 由层图/parts.py 的 facing=="4" 决定；允许 0..3 只出现在这些件上。
                pass
            role_seen[c["role"]] = role_seen.get(c["role"], 0) + 1
        for role in ("CONTROLLER", "ITEM_IN", "ITEM_OUT", "FE", "STRESS"):
            if role_seen.get(role, 0) > 1:
                raise AssertionError("%s 端口角色 %s 多于 1 格" % (mid, role))
        if role_seen.get("CONTROLLER", 0) != 1:
            raise AssertionError("%s 缺 CONTROLLER" % mid)


# ── Java 渲染公共工具 ──────────────────────────────────────────────────────

def _java_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _java_comment(s):
    return s.replace("*/", "* /")


def render_library(specs):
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
        " * <b>22 台机器的布局表（新一系 v5 布局；磁压机见 {@link MachineSpecs#MAGNETIC_PRESS}）</b> ——",
        " * 由 {@code 工具/gen_v5_machine_specs.py} 从 {@code 预览/新一系-20261227/_work/<mid>/machine.json}",
        " * （{@code _shared/kit.py} 的 {@code PART}/{@code TOK2PID} + 各机 {@code parts.py} 的 {@code SPECIAL}）",
        " * 生成，<b>不要手改</b>。",
        " *",
        " * <p>新一系布局：<b>无核心方块</b>；结构 / 功能格 = 新通用件 {@code v5k_*}（22 件，其中 5 件",
        " * 可换饰面带 {@code _<fin>} 变体，基色 {@code base_fin} 用 {@code v5k_<pid>}）+ 各机专属特殊件",
        " * {@code v5s_*}；控制器 = 19 工位 + 分选机 {@code machine_console_<mid>}，两池 = 第四代终端",
        " * {@code chemistry_pool_terminal} / {@code electrolysis_pool_terminal}；",
        " * 标准端口 / 热源角色与朝向照层图（气体收集室已弃用删除）。",
        " */",
        "public final class MachineSpecsLibrary {",
        "",
        "    private MachineSpecsLibrary() {",
        "    }",
        "",
        "    /** 22 台生成布局（顺序 = 旧库注册顺序，不含磁压机）。 */",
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
        cells = sp["cells"]
        lines.append("    private static MachineSpec build_%s() {" % mid)
        lines.append("        MachineCell[] cells = new MachineCell[%d];" % len(cells))
        for i, c in enumerate(cells):
            lines.append(
                '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                % (i, _java_str(c["bid"]), c["facing"], c["role"],
                   _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
        lines.append('        return new MachineSpec("%s", %d, %d, %d, %d, %d, %d, %d, cells);'
                     % (mid, sp["sizeX"], sp["sizeY"], sp["sizeZ"],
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


def _ports_of(sp):
    out = {}
    for c in sp["cells"]:
        if c.get("port"):
            out[c["port"]] = (c["x"], c["y"], c["z"], c["face"])
    return out


def render_gas(specs):
    lines = [
        "/*",
        " * Unit Operations -- 机械动力：工法",
        " * Copyright (c) 2026 Wolkenadler. All Rights Reserved.",
        " * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。",
        " */",
        "",
        "package com.rog.unit_operations.multiblock;",
        "",
        "import java.util.List;",
        "",
        "/**",
        " * <b>气体机器八台布局（新一系 v5：深冷空分塔 / 合成氨塔 / 蒸汽重整炉 / 臭氧发生器",
        " * / 气相沉积炉 / 气体混配器 / 大气收集机 / 灌装台）</b> —— 纯类，零 MC import。",
        " *",
        " * <p>🔴 本文件由 {@code 工具/gen_v5_machine_specs.py} 从",
        " * {@code 预览/新一系-气体-20261227/_work/<mid>/machine.json}（{@code _shared/kit.py}",
        " * + 各机 {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定",
        " * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、",
        " * 蓝图（{@code schematics/*蓝图.nbt}）吃同一份表。",
        " *",
        " * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>",
        " * <ul>",
    ]
    for sp in specs:
        sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
        non_air = sum(1 for c in sp["cells"] if c["role"] != "AIR")
        air = len(sp["cells"]) - non_air
        ports = _ports_of(sp)
        port_parts = []
        for key in PORT_ORDER:
            if key in ports:
                px, py, pz, pf = ports[key]
                port_parts.append("%s @ (%d,%d,%d) 朝%s" % (key, px, py, pz, FACE_ZH[pf]))
        lines.append(" *   <li><b>%s</b>（%s）%d×%d×%d：非空气 %d / 空气 %d；" % (
            sp["id"], sp["zh"], sx, sy, sz, non_air, air))
        lines.append(" *       控制器 = {@code %s} @ (%d,%d,%d) 朝南；" % (
            controller_short_id(sp["id"]), sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
        lines.append(" *       %s。</li>" % " · ".join(port_parts))
    lines += [
        " * </ul>",
        " * <p>非空气格除标准端口 + 中控台外全部是 {@code v5k_*} 新通用件与 {@code v5s_*} 专属件；",
        " * 物品进 / 中控台 / 物品出同排落在 y=0 前沿朝南。",
        " */",
        "public final class GasMachineSpecs {",
        "",
        "    private GasMachineSpecs() {",
        "    }",
        "",
    ]
    for sp in specs:
        lines.append("    /** %s机器 id。 */" % sp["zh"])
        lines.append('    public static final String %s_ID = "%s";' % (
            sp["id"].upper(), sp["id"]))
    lines.append("")
    lines.append("    /** 八台气体机器（顺序：空分塔 → 合成氨塔 → 蒸汽重整炉 → 臭氧发生器 → 气相沉积炉 → 气体混配器 → 大气收集机 → 灌装台；")
    lines.append("     * MachineSpecs 静态块逐个注册）。 */")
    lines.append("    public static final List<MachineSpec> ALL = List.of(")
    for i, sp in enumerate(specs):
        suffix = "," if i < len(specs) - 1 else ");"
        lines.append("            build_%s()%s" % (sp["id"], suffix))
    lines.append("")
    for sp in specs:
        lines.append("    private static MachineSpec build_%s() {" % sp["id"])
        lines.append("        MachineCell[] cells = new MachineCell[%d];" % len(sp["cells"]))
        for idx, c in enumerate(sp["cells"]):
            lines.append(
                '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                % (idx, _java_str(c["bid"]), c["facing"], c["role"],
                   _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
        lines.append('        return new MachineSpec("%s", %d, %d, %d, %d, %d, %d, 2, cells);'
                     % (sp["id"], sp["sizeX"], sp["sizeY"], sp["sizeZ"],
                        sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
        lines.append("    }")
        lines.append("")
    lines += [
        "    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */",
        "    private static MachineCell cell(String fullId, int facing, MachineRole role) {",
        "        return new MachineCell(new String[] {fullId}, facing, role, false);",
        "    }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def render_metallurgy(specs):
    """6 台冶金 / 压滤机器的布局类（结构与 render_gas 同口径；类名 MetallurgyMachineSpecs）。"""
    lines = [
        "/*",
        " * Unit Operations -- 机械动力：工法",
        " * Copyright (c) 2026 Wolkenadler. All Rights Reserved.",
        " * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。",
        " */",
        "",
        "package com.rog.unit_operations.multiblock;",
        "",
        "import java.util.List;",
        "",
        "/**",
        " * <b>冶金缺失机器五台 + 压滤一台布局（新一系 v5：焙烧回转窑 / 熔铸炉 / 真空电弧炉 / 真空烧结炉",
        " * / 选矿浸出槽 / 板框压滤机）</b> —— 纯类，零 MC import。",
        " *",
        " * <p>🔴 本文件由 {@code 工具/gen_v5_machine_specs.py} 从",
        " * {@code 预览/新一系-冶金-20261228/_work/<mid>/machine.json}（5 台）与",
        " * {@code 预览/新一系-压滤-20261228/_work/<mid>/machine.json}（filter_press 1 台）",
        " * （{@code _shared/kit.py} + 各机 {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定",
        " * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、",
        " * 蓝图（{@code schematics/*蓝图.nbt}）吃同一份表。",
        " *",
        " * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>",
        " * <ul>",
    ]
    for sp in specs:
        sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
        non_air = sum(1 for c in sp["cells"] if c["role"] != "AIR")
        air = len(sp["cells"]) - non_air
        ports = _ports_of(sp)
        port_parts = []
        for key in PORT_ORDER:
            if key in ports:
                px, py, pz, pf = ports[key]
                port_parts.append("%s @ (%d,%d,%d) 朝%s" % (key, px, py, pz, FACE_ZH[pf]))
        lines.append(" *   <li><b>%s</b>（%s）%d×%d×%d：非空气 %d / 空气 %d；" % (
            sp["id"], sp["zh"], sx, sy, sz, non_air, air))
        lines.append(" *       控制器 = {@code %s} @ (%d,%d,%d) 朝南；" % (
            controller_short_id(sp["id"]), sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
        lines.append(" *       %s。</li>" % " · ".join(port_parts))
    lines += [
        " * </ul>",
        " * <p>非空气格除标准端口 + 中控台外全部是 {@code v5k_*} 通用机件与 {@code v5s_*} 专属件；",
        " * 物品进 / 中控台 / 物品出同排落在 y=0 前沿朝南。",
        " */",
        "public final class MetallurgyMachineSpecs {",
        "",
        "    private MetallurgyMachineSpecs() {",
        "    }",
        "",
    ]
    for sp in specs:
        lines.append("    /** %s机器 id。 */" % sp["zh"])
        lines.append('    public static final String %s_ID = "%s";' % (
            sp["id"].upper(), sp["id"]))
    lines.append("")
    lines.append("    /** 六台冶金 / 压滤机器（顺序：焙烧回转窑 → 熔铸炉 → 真空电弧炉 → 真空烧结炉 → 选矿浸出槽 → 板框压滤机；")
    lines.append("     * MachineSpecs 静态块逐个注册）。 */")
    lines.append("    public static final List<MachineSpec> ALL = List.of(")
    for i, sp in enumerate(specs):
        suffix = "," if i < len(specs) - 1 else ");"
        lines.append("            build_%s()%s" % (sp["id"], suffix))
    lines.append("")
    for sp in specs:
        lines.append("    private static MachineSpec build_%s() {" % sp["id"])
        lines.append("        MachineCell[] cells = new MachineCell[%d];" % len(sp["cells"]))
        for idx, c in enumerate(sp["cells"]):
            lines.append(
                '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                % (idx, _java_str(c["bid"]), c["facing"], c["role"],
                   _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
        lines.append('        return new MachineSpec("%s", %d, %d, %d, %d, %d, %d, 2, cells);'
                     % (sp["id"], sp["sizeX"], sp["sizeY"], sp["sizeZ"],
                        sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
        lines.append("    }")
        lines.append("")
    lines += [
        "    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */",
        "    private static MachineCell cell(String fullId, int facing, MachineRole role) {",
        "        return new MachineCell(new String[] {fullId}, facing, role, false);",
        "    }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def render_machining(specs):
    """2 台机床 / 车床重置的布局类（结构与 render_gas 同口径；类名 MachiningMachineSpecs）。"""
    lines = [
        "/*",
        " * Unit Operations -- 机械动力：工法",
        " * Copyright (c) 2026 Wolkenadler. All Rights Reserved.",
        " * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。",
        " */",
        "",
        "package com.rog.unit_operations.multiblock;",
        "",
        "import java.util.List;",
        "",
        "/**",
        " * <b>机床 / 车床重置布局（新一系 v5：车床 lathe / 卧式铣床 machine_tool）</b> —— 纯类，零 MC import。",
        " *",
        " * <p>旧 3×2×2 放置铺满的 machine_tool / lathe 已退役（方块 id machine_tool / lathe /",
        " * machine_tool_part / lathe_part 一并删除）；本类给同一机器 id 的新 v5 布局：",
        " * 标准端口 + 中控台 machine_console_<mid> + v5k_* 通用件 + v5s_* 专属件。",
        " *",
        " * <p>🔴 本文件由 {@code 工具/gen_v5_machine_specs.py} 从",
        " * {@code 预览/新一系-机床车床-20261228/_work/<mid>/machine.json}（{@code _shared/kit.py}",
        " * + 各机 {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定",
        " * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、",
        " * 蓝图（{@code schematics/*蓝图.nbt}）吃同一份表。",
        " *",
        " * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>",
        " * <ul>",
    ]
    for sp in specs:
        sx, sy, sz = sp["sizeX"], sp["sizeY"], sp["sizeZ"]
        non_air = sum(1 for c in sp["cells"] if c["role"] != "AIR")
        air = len(sp["cells"]) - non_air
        ports = _ports_of(sp)
        port_parts = []
        for key in PORT_ORDER:
            if key in ports:
                px, py, pz, pf = ports[key]
                port_parts.append("%s @ (%d,%d,%d) 朝%s" % (key, px, py, pz, FACE_ZH[pf]))
        lines.append(" *   <li><b>%s</b>（%s）%d×%d×%d：非空气 %d / 空气 %d；" % (
            sp["id"], sp["zh"], sx, sy, sz, non_air, air))
        lines.append(" *       控制器 = {@code %s} @ (%d,%d,%d) 朝南；" % (
            controller_short_id(sp["id"]), sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
        lines.append(" *       %s。</li>" % " · ".join(port_parts))
    lines += [
        " * </ul>",
        " * <p>非空气格除标准端口 + 中控台外全部是 {@code v5k_*} 通用机件与 {@code v5s_*} 专属件；",
        " * 物品进 / 中控台 / 物品出同排落在 y=0 前沿朝南。",
        " */",
        "public final class MachiningMachineSpecs {",
        "",
        "    private MachiningMachineSpecs() {",
        "    }",
        "",
    ]
    for sp in specs:
        lines.append("    /** %s机器 id。 */" % sp["zh"])
        lines.append('    public static final String %s_ID = "%s";' % (
            sp["id"].upper(), sp["id"]))
    lines.append("")
    lines.append("    /** 两台机床 / 车床（顺序：车床 lathe → 卧式铣床 machine_tool；")
    lines.append("     * MachineSpecs 静态块逐个注册）。 */")
    lines.append("    public static final List<MachineSpec> ALL = List.of(")
    for i, sp in enumerate(specs):
        suffix = "," if i < len(specs) - 1 else ");"
        lines.append("            build_%s()%s" % (sp["id"], suffix))
    lines.append("")
    for sp in specs:
        lines.append("    private static MachineSpec build_%s() {" % sp["id"])
        lines.append("        MachineCell[] cells = new MachineCell[%d];" % len(sp["cells"]))
        for idx, c in enumerate(sp["cells"]):
            lines.append(
                '        cells[%d] = cell("%s", %d, MachineRole.%s); // %s (%d,%d,%d)'
                % (idx, _java_str(c["bid"]), c["facing"], c["role"],
                   _java_comment(c["tok"]), c["x"], c["y"], c["z"]))
        lines.append('        return new MachineSpec("%s", %d, %d, %d, %d, %d, %d, 2, cells);'
                     % (sp["id"], sp["sizeX"], sp["sizeY"], sp["sizeZ"],
                        sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
        lines.append("    }")
        lines.append("")
    lines += [
        "    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */",
        "    private static MachineCell cell(String fullId, int facing, MachineRole role) {",
        "        return new MachineCell(new String[] {fullId}, facing, role, false);",
        "    }",
        "}",
    ]
    return "\n".join(lines) + "\n"


# ── 磁压机：重写 MachineSpecs.java 的常量段 + buildMagneticPress() ─────────

CONST_START = "    // ── 磁压机布局用到的方块 id"
CONST_END = "    /** 全部机器布局"
METHOD_START = "    private static MachineSpec buildMagneticPress() {"
METHOD_END = "    // ── 构造小工具"

# 常见方块的简短中文说明（Javadoc 用）
_ID_ZH = {
    "item_input_port": "物品输入口",
    "item_output_port": "物品输出口",
    "machine_fe_port": "FE 端口",
    "machine_stress_port": "应力端口",
    "machine_gas_port": "气体端口",
    "machine_fluid_port": "流体端口",
    "create:blaze_burner": "热源（烈焰人燃烧室）",
}


def _const_name(bid):
    short = bid.split(":", 1)[1] if ":" in bid else bid
    if bid.startswith("create:"):
        short = "create_" + short
    return "".join(ch.upper() if ch.isalnum() else "_" for ch in short) + "_ID"


def _const_doc(bid, zh_by_bid):
    if bid in _ID_ZH:
        return _ID_ZH[bid]
    if bid in zh_by_bid:
        return zh_by_bid[bid]
    return bid.split(":", 1)[-1]


def render_press_parts(sp, zh_by_bid):
    """→ (常量段文本, buildMagneticPress() 方法文本)。两段分别替换，不动注册区。"""
    cells = sp["cells"]
    # 常量：按首次出现顺序收集（稳定可复现）
    seen = []
    for c in cells:
        if c["bid"] in ("minecraft:air",) or c["bid"] in seen:
            continue
        seen.append(c["bid"])
    cout = []
    cout.append("    // ── 磁压机布局用到的方块 id（短名写字面量，fullId 统一拼命名空间）──────")
    cout.append("    // 由 工具/gen_v5_machine_specs.py 从 预览/新一系-20261227/_work/magnetic_press/machine.json")
    cout.append("    // + parts.py + _shared/kit.py 生成，勿手改。")
    for bid in seen:
        short = bid.split(":", 1)[1] if ":" in bid else bid
        if bid.startswith("create:"):
            short = bid
        name = _const_name(bid)
        cout.append("    /** %s（{@code %s}）。 */" % (_const_doc(bid, zh_by_bid), short))
        cout.append('    public static final String %s = "%s";' % (name, short))

    out = []
    out.append("    private static MachineSpec buildMagneticPress() {")
    out.append("        List<MachineCell> cells = new ArrayList<>(%d);" % len(cells))
    out.append("")
    out.append("        // 新一系 v5 布局：x 西→东 / y 下→上 / z 北→南；由 工具/gen_v5_machine_specs.py 生成，勿手改。")
    prev_y = None
    for c in cells:
        if c["y"] != prev_y:
            out.append("")
            out.append("        // ── y=%d 层 ──────────────────────────────────────────────────────" % c["y"])
            prev_y = c["y"]
        name = _const_name(c["bid"])
        if c["role"] == "AIR":
            call = "cells.add(air());"
        elif c["facing"] < 0:
            call = "cells.add(block(%s, MachineRole.%s));" % (name, c["role"])
        else:
            call = "cells.add(block(%s, MachineRole.%s, MachineSpec.%s));" % (
                name, c["role"], FACING_JAVA[c["facing"]])
        out.append("        %-72s // (%d,%d,%d) %s" % (
            call, c["x"], c["y"], c["z"], _java_comment(c["tok"])))
    out.append("")
    out.append('        return new MachineSpec("magnetic_press", %d, %d, %d, %d, %d, %d, MachineSpec.SOUTH,'
               % (sp["sizeX"], sp["sizeY"], sp["sizeZ"],
                  sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
    out.append("                cells.toArray(new MachineCell[0]));")
    out.append("    }")
    return "\n".join(cout) + "\n", "\n".join(out)


def patch_machine_specs(text, sp, zh_by_bid):
    for marker in (CONST_START, CONST_END, METHOD_START, METHOD_END):
        if text.count(marker) != 1:
            raise AssertionError("MachineSpecs.java 标记 %r 出现 %d 次（期望 1）" % (
                marker, text.count(marker)))
    c0 = text.index(CONST_START)
    c1 = text.index(CONST_END, c0)
    m0 = text.index(METHOD_START)
    m1 = text.index(METHOD_END, m0)
    if not (c0 < c1 < m0 < m1):
        raise AssertionError("MachineSpecs.java 标记顺序异常")
    const_text, method_text = render_press_parts(sp, zh_by_bid)
    # 只替换 [c0,c1) 常量段 与 [m0,m1) 方法体；中间的 ALL/BY_ID/static/byId 原样保留。
    return (text[:c0] + const_text + "\n" + text[c1:m0]
            + method_text + "\n\n" + text[m1:])


# ── 主流程 ─────────────────────────────────────────────────────────────────

def collect_all():
    specials = {}
    zh_by_bid = {}

    def load_suite(work_root, order, suite_tag):
        kitmod = load_kit(os.path.join(work_root, "_shared"))
        specs = []
        for mid in order:
            mj = load_machine_json(work_root, mid)
            sp_tok = load_special(work_root, mid, suite_tag)
            sp = build_spec(mid, mj, sp_tok, kitmod)
            specs.append(sp)
            specials[mid] = sp_tok
            for tok, p in sp_tok.items():
                zh_by_bid.setdefault("unit_operations:v5s_" + p["pid"], p.get("zh", p["pid"]))
            for pid, p in kitmod.PART.items():
                base = "unit_operations:v5k_" + pid
                zh_by_bid.setdefault(base, p.get("zh", ""))
                for fin in kitmod.FINISHES:
                    if p.get("fins") and fin != p["base_fin"]:
                        zh_by_bid.setdefault("unit_operations:v5k_%s_%s" % (pid, fin),
                                             "%s（%s）" % (p.get("zh", pid), fin))
        return specs

    lib_specs = load_suite(NEW_ROOT, LIB_ORDER, "new")
    gas_specs = load_suite(GAS_ROOT, GAS_ORDER, "gas")
    met_specs = load_suite(MET_ROOT, [m for m in MET_ORDER if m != "filter_press"], "met")
    met_specs += load_suite(FILTER_ROOT, ["filter_press"], "filter")
    mach_specs = load_suite(MACH_ROOT, MACH_ORDER, "mach")
    press_specs = load_suite(NEW_ROOT, [PRESS_MID], "new")
    self_check_specs(lib_specs, LIB_ORDER)
    self_check_specs(gas_specs, GAS_ORDER)
    self_check_specs(met_specs, MET_ORDER)
    self_check_specs(mach_specs, MACH_ORDER)
    self_check_specs(press_specs, [PRESS_MID])
    return lib_specs, gas_specs, met_specs, mach_specs, press_specs[0], zh_by_bid


def _verify_blueprint_parse(lib_specs, gas_specs, met_specs, mach_specs, press_spec):
    """用 gen_blueprint_machines / gen_blueprint_gas 的解析函数读回产物逐格比对。"""
    import gen_blueprint_machines as BM
    import gen_blueprint_gas as BG

    def compare(parsed, ours, tag):
        if len(parsed) != len(ours):
            raise AssertionError("%s 读回 %d 台 != %d" % (tag, len(parsed), len(ours)))
        for a, b in zip(parsed, ours):
            if a.id != b["id"]:
                raise AssertionError("%s 读回 id %s != %s" % (tag, a.id, b["id"]))
            if (a.w, a.h, a.d) != (b["sizeX"], b["sizeY"], b["sizeZ"]):
                raise AssertionError("%s %s 尺寸读回不一致" % (tag, a.id))
            if (a.cx, a.cy, a.cz) != (b["controllerX"], b["controllerY"], b["controllerZ"]):
                raise AssertionError("%s %s 控制器坐标读回不一致" % (tag, a.id))
            if a.facing != b["authoredMachineFacing"]:
                raise AssertionError("%s %s authoredMachineFacing 读回不一致" % (tag, a.id))
            if len(a.cells) != len(b["cells"]):
                raise AssertionError("%s %s 格数读回不一致" % (tag, a.id))
            for i, (pc, mc) in enumerate(zip(a.cells, b["cells"])):
                if pc["ids"] != [mc["bid"]] or pc["facing"] != mc["facing"] \
                        or pc["role"] != mc["role"] or pc["ignored"]:
                    raise AssertionError("%s %s 格 %d 读回不一致: %r != %r" % (
                        tag, a.id, i, pc, mc))

    compare(BM.parse_library(), lib_specs, "MachineSpecsLibrary")
    parsed_gas_met = BG.parse_specs()
    compare([s for s in parsed_gas_met if s.id in {x["id"] for x in gas_specs}], gas_specs, "GasMachineSpecs")
    compare([s for s in parsed_gas_met if s.id in {x["id"] for x in met_specs}], met_specs, "MetallurgyMachineSpecs")
    compare([s for s in parsed_gas_met if s.id in {x["id"] for x in mach_specs}], mach_specs, "MachiningMachineSpecs")
    compare([BM.parse_pilot()], [press_spec], "MachineSpecs.MAGNETIC_PRESS")


def _print_summary(lib_specs, gas_specs, met_specs, mach_specs, press_spec):
    print("== MachineSpecsLibrary.java（22 台）==")
    for sp in lib_specs:
        _print_one(sp)
    print("== GasMachineSpecs.java（8 台）==")
    for sp in gas_specs:
        _print_one(sp)
    print("== MetallurgyMachineSpecs.java（6 台）==")
    for sp in met_specs:
        _print_one(sp)
    print("== MachiningMachineSpecs.java（2 台）==")
    for sp in mach_specs:
        _print_one(sp)
    print("== MachineSpecs.java MAGNETIC_PRESS（1 台）==")
    _print_one(press_spec)


def _print_one(sp):
    cells = sp["cells"]
    non_air = sum(1 for c in cells if c["role"] != "AIR")
    ctrl = next(c["bid"] for c in cells if c["role"] == "CONTROLLER")
    print("  %-24s %2dx%2dx%2d cells=%-4d non-air=%-3d ctrl=(%d,%d,%d) %s" % (
        sp["id"], sp["sizeX"], sp["sizeY"], sp["sizeZ"], len(cells), non_air,
        sp["controllerX"], sp["controllerY"], sp["controllerZ"], ctrl))


def main():
    verify_only = "--verify-only" in sys.argv[1:]
    lib_specs, gas_specs, met_specs, mach_specs, press_spec, zh_by_bid = collect_all()

    lib_text = render_library(lib_specs)
    gas_text = render_gas(gas_specs)
    met_text = render_metallurgy(met_specs)
    mach_text = render_machining(mach_specs)
    specs_old = open(SPECS, encoding="utf-8").read()
    specs_text = patch_machine_specs(specs_old, press_spec, zh_by_bid)

    outputs = [(LIB, lib_text), (GAS, gas_text), (MET, met_text), (MACH, mach_text), (SPECS, specs_text)]
    if verify_only:
        for path, text in outputs:
            cur = open(path, encoding="utf-8").read()
            if cur != text:
                raise SystemExit("%s 与生成器输出不一致（先跑生成器）" % os.path.relpath(path, ROOT))
    else:
        for path, text in outputs:
            old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            if text == old:
                continue
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.replace(tmp, path)

    # 读回自检
    _verify_blueprint_parse(lib_specs, gas_specs, met_specs, mach_specs, press_spec)

    # 幂等自检：同一数据再生成一次，逐字节一致
    lib2, gas2, met2, mach2, press2, zh2 = collect_all()
    if render_library(lib2) != lib_text or render_gas(gas2) != gas_text \
            or render_metallurgy(met2) != met_text or render_machining(mach2) != mach_text \
            or patch_machine_specs(open(SPECS, encoding="utf-8").read(), press2, zh2) != specs_text:
        raise AssertionError("幂等自检失败")

    _print_summary(lib_specs, gas_specs, met_specs, mach_specs, press_spec)
    print("OK: 22 + 8 + 6 + 2 + 1 台；读回解析 OK；幂等 OK%s" % ("（verify-only）" if verify_only else ""))


if __name__ == "__main__":
    main()
