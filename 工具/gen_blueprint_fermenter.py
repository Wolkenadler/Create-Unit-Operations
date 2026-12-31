#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_blueprint_fermenter.py —— 生成「发酵浸取罐蓝图.nbt」（5×5×4 · 70 非空气 / 30 空气）（2026-12-31）

数据源：src/main/java/.../multiblock/FermenterSpec.java 的逐格
        `cells[i] = cell("id", facing, MachineRole.X);` 字面量（唯一真值；本脚本只解析，不另抄布局）。
        2026-12-31 结构改版（task-135）：y=1 仅 4 根 v5k_column + 9 格专属 fermenter_vat（无管/阀/表）；
        y=2 四角为 v4_cabinet_steel（6 连纹布尔、无 facing）；移除 STRESS 口（(0,0,2) 改 v5k_deck）。
NBT 写出 / 读回校验复用 工具/gen_blueprint_machines.py 的 build_nbt / verify_nbt
（facing + 连纹六布尔 cn/cs/ce/cw/cu/cd（v5k 件与 v4_cabinet_steel 通用）+ 折板顶 shape + 中控台 palette 一并写全）。

产物：src/main/resources/assets/unit_operations/schematics/发酵浸取罐蓝图.nbt
前置：中控台 blockstate（machine_console_fermenter.json）必须已落盘（fermenter-art 交付），
      否则脚本报错退出 —— 防止蓝图里控制器缺 facing/palette。
跑法：python 工具/gen_blueprint_fermenter.py            # 生成 + 读回校验
      python 工具/gen_blueprint_fermenter.py --verify-only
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
                         "multiblock", "FermenterSpec.java")
CONSOLE_BS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations",
                          "blockstates", "machine_console_fermenter.json")
OUT_NAME = "发酵浸取罐蓝图.nbt"
MACHINE_ID = "fermenter"


def parse_spec():
    text = open(SPEC_JAVA, encoding="utf-8").read()
    m = re.search(r"private static MachineSpec build_(\w+)\(\) \{(.*?)\n    \}", text, re.S)
    if not m:
        raise SystemExit("FermenterSpec.java 里找不到 build_fermenter()")
    mid, body = m.group(1), m.group(2)
    if mid != MACHINE_ID:
        raise SystemExit("build 方法名 %r != %r" % (mid, MACHINE_ID))
    head = re.search(
        r'new MachineSpec\("(\w+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*'
        r'(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*cells\)', body)
    if not head:
        raise SystemExit("找不到 MachineSpec 头")
    w, h, d, cx, cy, cz, facing = map(int, head.groups()[1:])
    cells = [None] * (w * h * d)
    for cm in re.finditer(
            r'cells\[(\d+)\] = cell\("([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\);', body):
        i, block_id, cf, role = int(cm.group(1)), cm.group(2), int(cm.group(3)), cm.group(4)
        cells[i] = dict(ids=[block_id], facing=cf, role=role, ignored=False)
    missing = [i for i, c in enumerate(cells) if c is None]
    if missing:
        raise SystemExit("有 %d 格未解析：%s" % (len(missing), missing[:5]))
    for i, c in enumerate(cells):
        c["x"] = i % w
        c["z"] = (i // w) % d
        c["y"] = i // (w * d)
    return BM.Spec(mid, w, h, d, cx, cy, cz, facing, cells)


def check_console_blockstate():
    """中控台 blockstate 必须已落盘且带 facing + palette（12 变体）。"""
    if not os.path.isfile(CONSOLE_BS):
        raise SystemExit("缺少中控台 blockstate：%s（等 fermenter-art 交付后再生成蓝图）"
                         % CONSOLE_BS)
    text = open(CONSOLE_BS, encoding="utf-8").read()
    for tok in ("facing=north", "facing=east", "facing=south", "facing=west",
                "palette=clean"):
        if tok not in text:
            raise SystemExit("中控台 blockstate 缺少变体 %r" % tok)


def main():
    verify_only = "--verify-only" in sys.argv[1:]
    check_console_blockstate()
    spec = parse_spec()
    if (spec.w, spec.h, spec.d) != (5, 4, 5) or (spec.cx, spec.cy, spec.cz) != (2, 0, 4):
        raise SystemExit("规格头不符：%dx%dx%d ctrl(%d,%d,%d)"
                         % (spec.w, spec.h, spec.d, spec.cx, spec.cy, spec.cz))
    solid = sum(1 for c in spec.cells if c["role"] != "AIR")
    air = len(spec.cells) - solid
    os.makedirs(BM.RES, exist_ok=True)
    path = os.path.join(BM.RES, OUT_NAME)
    facing_set = BM.facing_blocks()
    if not verify_only:
        raw, blocks, palette = BM.build_nbt(spec, facing_set, {})
        with open(path, "wb") as f:
            f.write(gzip.compress(raw, mtime=0))
    n, pal = BM.verify_nbt(path, spec, facing_set)
    print("%-10s %dx%dx%d solid=%d air=%d blocks=%d palette=%d -> %s"
          % (spec.id, spec.w, spec.h, spec.d, solid, air, n, pal, OUT_NAME))


if __name__ == "__main__":
    main()
