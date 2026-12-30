#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_collision_table_policy.py -- 钉住「**碰撞盒表刻意落后于模型**」这条决定。

它拦的是什么
------------------------------------------------------------------
2026-10-04 给分离器 / 气泵的**真管道口**开了黑腔（端口变空心）之后，它们的碰撞整数盒表
（`GasShapes.GAS_SEPARATOR` / `GasPumpShapes.BOXES`）**故意没有跟着改**：
空心后盒合并的过填会涨（分离器 ~1.0 → **1.421**）⇒ 碰撞体比材料大 ⇒
**玩家会撞到端口里的空气**（看不见的墙）。保持旧表反而更友好。**外观与碰撞本就分家**
（外观只看模型）。

这条决定最怕的**不是**"选错"，而是**静默漂移**：下一人看到「表和模型对不上」，
顺手把它"修"了 —— 于是碰撞悄悄变差、还没人知道。
⇒ 本判据要求那两处**把「这里不一致、而且是故意的」写在代码里**，并且**表还是旧表**：

  1. `GasShapes.java`（分离器）：说明段仍在（哨兵串）+ 旧表的关键数字仍在
     （参照体积 **1992**、过填 **1.421**、新表数字 **1596**），且 `GAS_SEPARATOR`
     数组仍是 **10 盒**；
  2. `GasPumpShapes.java`（气泵）：说明段仍在 + 旧参照体积 **2684** 与新参照体积 **2556**
     都在，且 `BOXES` 仍是 **10 盒**；
  3. `GasShapes.java` 里那段 `drive.*` **既有欠账**说明仍在（非本轮引入、不在端口面）。

⇒ **删掉说明 ⇒ 红**；**把表悄悄换成新表（改盒数/改数字而不同步说明）⇒ 红**。

用法
    python 工具/check_collision_table_policy.py
退出码：0 = 绿；1 = 有违规；2 = 脚本自身错（**读不到文件也走 2**，不静默通过）。
"""

import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                    # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLOCK = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block")

# 哨兵串：说明段必须写进代码（删了就红）
SENTINEL = "刻意保持"
DRIVE_NOTE = "drive.*"

# (文件, 数组名, 期望盒数, 必须出现的字面量, 说明)
# 2026-12-27 第 5 期：GasShapes.java（分离器）已随 gas_separator 退役删除，
# 本判据只剩气泵一条。
SPECS = [
    ("GasPumpShapes.java", "BOXES", 10,
     ("2684", "2556", "工具/check_collision_table_policy.py"),
     "气泵：碰撞盒表刻意保持旧表（参照体积 2684，未随黑腔改成 2556）"),
]


def read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def array_block(src, name):
    """抓 `... double[][] NAME = { ... };` 的块（含赋值行）。"""
    m = re.search(r"double\[\]\[\]\s+%s\s*=\s*\{" % re.escape(name), src)
    if not m:
        return None
    i = m.end()
    depth = 1
    while i < len(src) and depth:
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
        i += 1
    return src[m.start():i]


def count_boxes(block):
    """数块里 `{a, b, c, d, e, f}` 形式的盒（每行一个）。"""
    return len(re.findall(r"\{\s*-?\d+\s*,\s*-?\d+\s*,\s*-?\d+\s*,\s*-?\d+\s*,\s*-?\d+\s*,\s*-?\d+\s*\}",
                          block))


def main():
    bad = []
    for fname, name, want_boxes, literals, desc in SPECS:
        path = os.path.join(BLOCK, fname)
        src = read(path)
        if src is None:
            print("[ERROR] 读不到 %s（拒绝静默通过）" % path)
            return 2
        print("# %s" % desc)
        if SENTINEL not in src:
            bad.append("%s：找不到说明段哨兵「%s」 —— 「刻意分歧」被删掉了（改成静默漂移）"
                       % (fname, SENTINEL))
        label = "%s.%s" % (fname, name)
        block = array_block(src, name)
        if block is None:
            bad.append("%s：找不到数组 %s" % (fname, name))
            continue
        n = count_boxes(block)
        if n != want_boxes:
            bad.append("%s：盒数 %d != 期望 %d —— 表被改了（若是有意同步，"
                       "请同步改说明段与本判据）" % (label, n, want_boxes))
        for lit in literals:
            if lit not in src:
                bad.append("%s：说明段缺字面量 %r（旧/新数字必须都写清；"
                           "改了表却没更新说明 ⇒ 静默漂移）" % (label, lit))
        print("  boxes=%d (expect %d), literals ok=%s"
              % (n, want_boxes, all(l in src for l in literals)))

    if bad:
        print("[FAIL] 碰撞表策略被破坏：")
        for b in bad:
            print("    - %s" % b)
        return 1
    print("[PASS] 气泵碰撞表仍是「刻意保持旧表」，说明段与数字齐全（分离器已退役）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
