#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_collision_table_policy.py -- 钉住「往复气泵碰撞盒表与当前全量模型同步」这条决定。

它拦的是什么
------------------------------------------------------------------
沿革（逐字留）：2026-10-04 给分离器 / 气泵的**真管道口**开黑腔（端口变空心）之后，它们的
碰撞整数盒表（`GasShapes.GAS_SEPARATOR` / `GasPumpShapes.BOXES`）曾**刻意没有跟着改**
（旧 10 盒表；气泵旧参照体积 2684），担心空心端口合并后过填上升 ⇒ **玩家会撞到端口里的
空气**（看不见的墙）。2026-12-27 分离器已随 gas_separator 退役删除。

2026-12-30 用户要求「给往复气泵的模型细化一下碰撞箱，然后改一下破坏时的粒子效果」⇒
旧「刻意落后」策略结束：气泵盒表按当前全量模型（123 elements，含手轮 / 流向牌）
用 `工具/gen_gas_pump_assets.py` 的 `TARGET_BOXES = 20` 重新生成并同步进
`GasPumpShapes.BOXES`：**20 盒 / 参照体积 2556 / 盒并集 2620 / 过填 1.025**
（旧 10 盒表：并集 3004 / 过填 1.175）。

这条决定最怕的仍是**静默漂移**：下一人把表改回旧 10 盒、改了盒表却不更新说明、
或删掉沿革/判据。⇒ 本判据钉住：
  1. `GasPumpShapes.java` 的说明段仍在（新哨兵串「已按用户要求同步当前全量模型」+
     2026-12-30 同步口径 + 旧沿革数字 2684 + 新数字）；
  2. `BOXES` 数组恰 **20 盒**，且 `MAX_BOXES = 20` 与盒数同步；
  3. 参照体积 **2556**、盒并集 **2620**、过填 **1.025** 三个新数字都写在说明段里。
  （旧判据的「10 盒 + 2684/2556 刻意保持」已随 2026-12-30 同步废止，不再作现行策略。）

⇒ **删说明 ⇒ 红**；**把表改回旧 10 盒 / 改盒数 / 改数字而不同步说明与判据 ⇒ 红**。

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
SENTINEL = "已按用户要求同步当前全量模型"

# (文件, 数组名, 期望盒数, 必须出现的字面量, 说明)
# 2026-12-27 第 5 期：GasShapes.java（分离器）已随 gas_separator 退役删除，
# 本判据只剩气泵一条。
# 2026-12-30：气泵按用户要求同步全量模型（TARGET_BOXES=20），判据跟随新表，
# 不再钉「刻意保持旧表」；旧策略说明作为沿革保留在 GasPumpShapes.java 里。
SPECS = [
    ("GasPumpShapes.java", "BOXES", 20,
     ("2684", "2556", "2620", "1.025", "2026-12-30", "TARGET_BOXES",
      "工具/check_collision_table_policy.py"),
     "气泵：碰撞盒表已按用户 2026-12-30 要求同步全量模型（20 盒；参照 2556、并集 2620、过填 1.025）"),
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
            bad.append("%s：找不到说明段哨兵「%s」 —— 同步说明被删掉了（改成静默漂移）"
                       % (fname, SENTINEL))
        if "2026-12-30" not in src or "TARGET_BOXES" not in src:
            bad.append("%s：说明段缺 2026-12-30 同步沿革 / TARGET_BOXES 算法出处" % fname)
        mm = re.search(r"MAX_BOXES\s*=\s*(\d+)\s*;", src)
        if not mm:
            bad.append("%s：找不到 MAX_BOXES 常量" % fname)
        elif int(mm.group(1)) != want_boxes:
            bad.append("%s：MAX_BOXES = %s != 盒数 %d —— 上限与表未同步"
                       % (fname, mm.group(1), want_boxes))
        label = "%s.%s" % (fname, name)
        block = array_block(src, name)
        if block is None:
            bad.append("%s：找不到数组 %s" % (fname, name))
            continue
        n = count_boxes(block)
        if n != want_boxes:
            bad.append("%s：盒数 %d != 期望 %d —— 表被改了（若是有意再同步，"
                       "请同步改说明段与本判据）" % (label, n, want_boxes))
        for lit in literals:
            if lit not in src:
                bad.append("%s：说明段缺字面量 %r（旧/新数字必须都写清；"
                           "改了表却没更新说明 ⇒ 静默漂移）" % (label, lit))
        print("  boxes=%d (expect %d), MAX_BOXES ok=%s, literals ok=%s"
              % (n, want_boxes, bool(mm) and int(mm.group(1)) == want_boxes,
                 all(l in src for l in literals)))

    if bad:
        print("[FAIL] 碰撞表策略被破坏：")
        for b in bad:
            print("    - %s" % b)
        return 1
    print("[PASS] 气泵碰撞表已同步当前全量模型（20 盒 / 参照 2556 / 并集 2620 / 过填 1.025；分离器已退役）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
