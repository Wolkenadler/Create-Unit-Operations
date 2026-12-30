#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_endgame_machine_specs.py —— 终局奇观 6 台机器布局 → EndgameMachineSpecs.java

数据源（只读真值）
------------------
  预览/终局奇观-20261228/_work/<mid>/machine.json（+ parts.py 的 SPECIAL，共享 _shared/kit.py）
  mid 顺序：aggregation_field / molecular_reassembler / void_distillation_tower /
            bedrock_foundry / spatial_compressor / bedrock_forge

token → 方块（与 gen_v5_machine_specs.py 同口径）
------------------------------------------------
  · '.' → minecraft:air（AIR）
  · K:<face> → machine_console_<mid>（CONTROLLER）
  · IN/OUT/FE/STRESS/GAS/FLUID_IN/FLUID_OUT:<face> → 标准端口
  · kit → v5k_*（饰面规则同 gen_v5_machine_specs）
  · special → v5s_*（pid 已带 v5s_ 前缀的直接用，否则补 v5s_ 前缀，不双前缀）

产物：
  src/main/java/com/rog/unit_operations/multiblock/EndgameMachineSpecs.java

跑法：python 工具/gen_endgame_machine_specs.py
      python 工具/gen_endgame_machine_specs.py --verify-only
"""
import copy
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

END_ROOT = os.path.join(ROOT, "预览", "终局奇观-20261228")
OUT_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                        "multiblock", "EndgameMachineSpecs.java")

END_ORDER = [
    "aggregation_field", "molecular_reassembler", "void_distillation_tower",
    "bedrock_foundry", "spatial_compressor", "bedrock_forge",
]

FACE_ZH = {"N": "北", "E": "东", "S": "南", "W": "西"}
PORT_ORDER = ("FE", "STRESS", "GAS", "FLUID_IN", "FLUID_OUT", "IN", "OUT")


def _normalize_pid(pid):
    return pid if pid.startswith("v5s_") else "v5s_" + pid


def load_special_norm(mid):
    raw = G.load_special(END_ROOT, mid, "endgame")
    out = {}
    for tok, p in raw.items():
        q = copy.copy(p)
        q["pid"] = p["pid"][4:] if p["pid"].startswith("v5s_") else p["pid"]
        out[tok] = q
    return raw, out


def collect():
    kitmod = G.load_kit(os.path.join(END_ROOT, "_shared"))
    specs = []
    all_pids = []
    for mid in END_ORDER:
        mj = G.load_machine_json(END_ROOT, mid)
        raw, norm = load_special_norm(mid)
        for p in raw.values():
            all_pids.append("v5s_" + _normalize_pid(p["pid"])[4:])
        sp = G.build_spec(mid, mj, norm, kitmod)
        # build_spec 用 G.resolve_token 产出 unit_operations:v5s_<stripped> =
        # unit_operations:v5s_<原 pid 去前缀>，即我们想要的最终 block id。
        specs.append(sp)
    if len(all_pids) != 92 or len(set(all_pids)) != 92:
        raise AssertionError("专属件应为 92 个全局唯一 id，实际 %d / %d" %
                             (len(all_pids), len(set(all_pids))))
    G.self_check_specs(specs, END_ORDER)
    return specs


def _java_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _java_comment(s):
    return s.replace("*/", "* /")


def _ports_of(sp):
    out = {}
    for c in sp["cells"]:
        if c.get("port"):
            out[c["port"]] = (c["x"], c["y"], c["z"], c["face"])
    return out


def render(specs):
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
        " * <b>终局奇观六台机器布局（新一系 v5：超固态物质聚合场 / 分子重组仪 / 虚空蒸馏塔",
        " * / 基岩合金熔铸炉 / 空间压缩工厂 / 基岩合金锻造台）</b> —— 纯类，零 MC import。",
        " *",
        " * <p>🔴 本文件由 {@code 工具/gen_endgame_machine_specs.py} 从",
        " * {@code 预览/终局奇观-20261228/_work/<mid>/machine.json}（{@code _shared/kit.py}",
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
            G.controller_short_id(sp["id"]), sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
        lines.append(" *       %s。</li>" % " · ".join(port_parts))
    lines += [
        " * </ul>",
        " * <p>非空气格除标准端口 + 中控台外全部是 {@code v5k_*} 通用件与 {@code v5s_*} 专属件；",
        " * 物品进 / 中控台 / 物品出同排落在 y=0 前沿朝南。",
        " */",
        "public final class EndgameMachineSpecs {",
        "",
        "    private EndgameMachineSpecs() {",
        "    }",
        "",
    ]
    for sp in specs:
        lines.append("    /** %s机器 id。 */" % sp["zh"])
        lines.append('    public static final String %s_ID = "%s";' % (
            sp["id"].upper(), sp["id"]))
    lines.append("")
    lines.append("    /** 六台终局奇观（顺序：超固态物质聚合场 → 分子重组仪 → 虚空蒸馏塔 → 基岩合金熔铸炉 → 空间压缩工厂 → 基岩合金锻造台；")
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


def verify_java(specs):
    """读回 EndgameMachineSpecs.java 并逐格与数据比对（同 gen_blueprint_gas 的正则口径）。"""
    text = open(OUT_JAVA, encoding="utf-8").read()
    parsed = {}
    for m in re.finditer(r"private static MachineSpec build_(\w+)\(\) \{(.*?)\n    \}", text, re.S):
        mid, body = m.group(1), m.group(2)
        head = re.search(
            r'new MachineSpec\("(\w+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*'
            r'(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*cells\)', body)
        if not head:
            raise AssertionError("读回 %s 缺 MachineSpec 头" % mid)
        w, h, d, cx, cy, cz, facing = map(int, head.groups()[1:])
        cells = [None] * (w * h * d)
        for cm in re.finditer(
                r'cells\[(\d+)\] = cell\("([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\);', body):
            i, bid, cf, role = int(cm.group(1)), cm.group(2), int(cm.group(3)), cm.group(4)
            cells[i] = (bid, cf, role)
        if any(c is None for c in cells):
            raise AssertionError("读回 %s 有未解析格" % mid)
        parsed[mid] = (w, h, d, cx, cy, cz, facing, cells)
    if list(parsed) != END_ORDER:
        raise AssertionError("读回机器顺序 / 集合不一致: %s" % list(parsed))
    for sp in specs:
        mid = sp["id"]
        w, h, d, cx, cy, cz, facing, cells = parsed[mid]
        if (w, h, d, cx, cy, cz, facing) != (sp["sizeX"], sp["sizeY"], sp["sizeZ"],
                                             sp["controllerX"], sp["controllerY"],
                                             sp["controllerZ"], sp["authoredMachineFacing"]):
            raise AssertionError("%s 头不一致" % mid)
        for i, c in enumerate(sp["cells"]):
            if cells[i] != (c["bid"], c["facing"], c["role"]):
                raise AssertionError("%s 格 %d 不一致: %r != %r" % (mid, i, cells[i], c))


def main():
    verify_only = "--verify-only" in sys.argv[1:]
    specs = collect()
    text = render(specs)
    if verify_only:
        cur = open(OUT_JAVA, encoding="utf-8").read()
        if cur != text:
            raise SystemExit("EndgameMachineSpecs.java 与生成器输出不一致（先跑生成器）")
    else:
        old = open(OUT_JAVA, encoding="utf-8").read() if os.path.exists(OUT_JAVA) else ""
        if text != old:
            tmp = OUT_JAVA + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.replace(tmp, OUT_JAVA)
    verify_java(specs)
    # 幂等
    specs2 = collect()
    if render(specs2) != text:
        raise AssertionError("幂等自检失败")
    for sp in specs:
        non_air = sum(1 for c in sp["cells"] if c["role"] != "AIR")
        print("  %-26s %2dx%2dx%2d cells=%-4d non-air=%-3d ctrl=(%d,%d,%d)" % (
            sp["id"], sp["sizeX"], sp["sizeY"], sp["sizeZ"], len(sp["cells"]),
            non_air, sp["controllerX"], sp["controllerY"], sp["controllerZ"]))
    print("OK: 6 台终局奇观；92 专属件 id 去重校验 OK；读回解析 OK；幂等 OK%s" %
          ("（verify-only）" if verify_only else ""))


if __name__ == "__main__":
    main()
