#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_blueprint_transistor.py —— 生成「晶体管计算机蓝图.nbt」（32×5×15 异形单柜阵 1,288 结构格）

数据源：src/main/java/.../multiblock/TransistorComputerLayout.java 的逐层字面量 ROWS
        （唯一真值；本脚本只解析字面量，不另抄布局）。
NBT 写出 / 读回校验复用 工具/gen_blueprint_machines.py 的 build_nbt / verify_nbt。

产物：src/main/resources/assets/unit_operations/schematics/晶体管计算机蓝图.nbt
跑法：python 工具/gen_blueprint_transistor.py

🔴 v4_cabinet_brick（V4ConnectedBlock，6 个布尔 cd/ce/cn/cs/cu/cw）：
   Create 的 StructureTemplate 放蓝图**不触发 updateShape**，palette 不写连纹属性就会整片
   孤立态。build_nbt（gen_blueprint_machines._expected_props）已按 blockstate 属性名通用地
   写全六布尔（邻格同一方块 id 才 true）；本脚本主流程再用 verify_v4_conn 独立按 ROWS 邻接
   复算一遍并逐格核对 NBT。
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

LAYOUT = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                      "multiblock", "TransistorComputerLayout.java")
OUT_NAME = "晶体管计算机蓝图.nbt"

# 符号 → (短 id, authoredFacing 下标 or -1, MachineRole)
# 朝向下标：0=NORTH / 1=EAST / 2=SOUTH / 3=WEST；-1 = 不约束朝向（v4 复用件）
SYMBOLS = {
    "Q": ("transistor_computer_terminal", 2, "CONTROLLER"),
    "C": ("transistor_cpu_cabinet", 2, "SHELL"),
    "S": ("transistor_storage_cabinet", 2, "SHELL"),
    "T": ("transistor_tape_drive", 0, "SHELL"),
    "P": ("transistor_psu_cabinet", 0, "SHELL"),
    "R": ("transistor_card_reader", 2, "SHELL"),
    "F": ("transistor_cooling_fan", 2, "SHELL"),
    "V": ("v4_cabinet_brick", -1, "SHELL"),
    "X": ("v4_screen", 2, "SHELL"),   # V4ScreenBlock：朝南（整机旋转后随蓝图转向；校验容忍四向）
    "G": ("v4_grille", -1, "SHELL"),
    "E": ("machine_fe_port", 3, "FE"),
    "I": ("item_input_port", 2, "ITEM_IN"),
    "O": ("item_output_port", 3, "ITEM_OUT"),
    ".": ("minecraft:air", -1, "AIR"),
}

# 属于 V4ConnectedBlock 的 26 个可连纹方块（同 工具/gen_v4_conn_assets.py 的 EXPECTED_CONN_IDS）。
V4_CONN_IDS = frozenset({
    "v4_beam", "v4_busbar", "v4_cabinet", "v4_cabinet_brick", "v4_cabinet_steel",
    "v4_conveyor", "v4_electrode", "v4_grille", "v4_plinth", "v4_plinth_brick",
    "v4_plinth_graphite", "v4_plinth_olive", "v4_plinth_steel", "v4_post",
    "v4_press_head", "v4_roof_brick", "v4_roof_graphite", "v4_roof_olive",
    "v4_shell", "v4_shell_brick", "v4_shell_graphite", "v4_tank", "v4_vent",
    "v4_win_amber", "v4_win_blue", "v4_win_quartz",
})
CONN_DIRS = (("cn", 0, 0, -1), ("cs", 0, 0, 1), ("ce", 1, 0, 0),
             ("cw", -1, 0, 0), ("cu", 0, 1, 0), ("cd", 0, -1, 0))


def verify_v4_conn(path, spec):
    """独立核对：NBT 里每个 V4ConnectedBlock 格子的六布尔 == ROWS 同 id 邻接。"""
    with gzip.open(path, "rb") as f:
        doc = BM.decode_entry(BM.PS.decode(f.read()))
    state_of = {tuple(b["pos"]): b["state"] for b in doc["blocks"]}
    pal = doc["palette"]
    by_pos = {}
    for c in spec.cells:
        if not c["ignored"] and c["role"] != "AIR":
            by_pos[(c["x"], c["y"], c["z"])] = c["ids"][0]
    checked = 0
    for c in spec.cells:
        if c["ignored"] or c["role"] == "AIR":
            continue
        bid = c["ids"][0]
        short = bid.split(":", 1)[-1]
        if bid != "unit_operations:" + short or short not in V4_CONN_IDS:
            continue
        x, y, z = c["x"], c["y"], c["z"]
        want = {p: ("true" if by_pos.get((x + dx, y + dy, z + dz)) == bid else "false")
                for p, dx, dy, dz in CONN_DIRS}
        entry = pal[state_of[(x, y, z)]]
        if entry["Name"] != bid:
            raise SystemExit("%s 格 %s 方块名不符: %s" % (path, (x, y, z), entry["Name"]))
        if entry.get("Properties") != want:
            raise SystemExit("%s 格 %s 连纹属性 %s != 邻接 %s"
                             % (path, (x, y, z), entry.get("Properties"), want))
        checked += 1
    if checked == 0:
        raise SystemExit("%s 没有 V4ConnectedBlock 格子" % path)
    return checked


def parse_layout():
    text = open(LAYOUT, encoding="utf-8").read()
    head = re.search(r"private static final String\[\] ROWS = \{(.*?)\n    \};", text, re.S)
    if not head:
        raise SystemExit("找不到 ROWS 字面量表")
    body = re.sub(r"//[^\n]*", "", head.group(1))
    rows = re.findall(r'"([^"]*)"', body)
    w = int(re.search(r"SIZE_X = (\d+);", text).group(1))
    h = int(re.search(r"SIZE_Y = (\d+);", text).group(1))
    d = int(re.search(r"SIZE_Z = (\d+);", text).group(1))
    cx = int(re.search(r"CONTROLLER_X = (\d+);", text).group(1))
    cy = int(re.search(r"CONTROLLER_Y = (\d+);", text).group(1))
    cz = int(re.search(r"CONTROLLER_Z = (\d+);", text).group(1))
    if len(rows) != h * d:
        raise SystemExit("ROWS 条数 %d != %d" % (len(rows), h * d))
    cells = [None] * (w * h * d)
    for y in range(h):
        for z in range(d):
            row = rows[y * d + z]
            if len(row) != w:
                raise SystemExit("行宽 %d != %d：%r" % (len(row), w, row))
            for x in range(w):
                ch = row[x]
                if ch not in SYMBOLS:
                    raise SystemExit("未知符号 %r" % ch)
                short, facing, role = SYMBOLS[ch]
                bid = short if ":" in short else "unit_operations:" + short
                i = (y * d + z) * w + x
                # '.' 自由格 = AIR + ignored=true（不写进蓝图；与 Java MachineCell 一致）
                cells[i] = dict(x=x, y=y, z=z, ids=[bid], facing=facing, role=role,
                                ignored=(ch == "."))
    spec = BM.Spec("transistor_computer", w, h, d, cx, cy, cz, 2, cells)
    return spec


def main():
    spec = parse_layout()
    facing_set = BM.facing_blocks()
    os.makedirs(BM.RES, exist_ok=True)
    path = os.path.join(BM.RES, OUT_NAME)
    raw, blocks, palette = BM.build_nbt(spec, facing_set, {})
    with open(path, "wb") as f:
        f.write(gzip.compress(raw, mtime=0))
    n, pal = BM.verify_nbt(path, spec, facing_set)
    n_conn = verify_v4_conn(path, spec)
    print("transistor_computer %dx%dx%d blocks=%d palette=%d v4_conn=%d -> %s"
          % (spec.w, spec.h, spec.d, n, pal, n_conn, OUT_NAME))


if __name__ == "__main__":
    main()
