#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_valve_goggle.py -- 判据：**气体阀门护目镜读数是「精简版」**（2026-10-04 用户裁定）。

用户原话：「护目镜**不用看的那么详细**，具体的信息**参考原来机械动力的就行**，最基本的就是
**里面有什么、状态是什么**，**朝向这种有点多余了**」。

`gas_valve` 保留的（就是"状态"这一类，逐行理由见汇报的表）：
    title（标题）· state/通断 · redstone/有信号无信号
删掉的：`axis`（管路轴）—— 理由：阀门本体就是**沿管轴的一段对称管**，
       **世界上一眼看得出**它接的是横管还是竖管 ⇒ 按用户「凡是从世界里能直接看出来的都算多余」删。

三条一起钉（**只看"该有的在不在"，不禁额外的行** —— 用户口径是"精简"，不是"不许加"）：
  1. **必备键**在源码里被引用；2. **中英成对**（两侧键集合逐字相同）；
  3. **无 orphan / 无 missing**：源码引用的键 == lang 里的键（删了行却留键 ⇒ orphan ⇒ 红；
     加了行却没加键 ⇒ missing ⇒ 红）。

注入自证（`--selftest`，内存内改字符串，不落盘）：
    ① 把「通/断」那一行删掉        ⇒ **必须红**（必备键缺失 + orphan）
    ② 把 `axis` 那行**加回来**（连 lang 键一起）⇒ **不报**（多一行不是错）
    ③ 只加源码行、不给 lang 键      ⇒ **红**（missing）

用法：python 工具/check_valve_goggle.py [--selftest]
退出码：0 绿 / 1 违规 / 2 脚本自身错（读不到文件也走 2）。
"""

import collections
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                   "blockentity", "GasValveBlockEntity.java")
LANG = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang")
PREFIX = "tooltip.unit_operations.gas_valve."

ESSENTIAL = [PREFIX + k for k in
             ("title", "state", "open", "closed", "redstone",
              "redstone.powered", "redstone.unpowered")]


def refs_in_source(text):
    return set(re.findall(r'"' + re.escape(PREFIX) + r'[A-Za-z0-9._]*"', text))


def lang_keys(name):
    with open(os.path.join(LANG, name + ".json"), encoding="utf-8") as fh:
        d = json.load(fh, object_pairs_hook=collections.OrderedDict)
    return {k for k in d if k.startswith(PREFIX)}


def judge(src, en, zh):
    bad = []
    refs = {s.strip('"') for s in refs_in_source(src)}
    for k in ESSENTIAL:
        if k not in refs:
            bad.append("源码没引用必备键 %s（这一行被删了？）" % k)
        if k not in en:
            bad.append("en_us 缺必备键 %s" % k)
        if k not in zh:
            bad.append("zh_cn 缺必备键 %s" % k)
    for k in sorted(refs - en):
        bad.append("orphan：源码引用了 %s，但 en_us 里没有这个键" % k)
    for k in sorted(en - refs):
        bad.append("orphan：en_us 有 %s，但源码里没有引用（删行没清键）" % k)
    for k in sorted(zh - en):
        bad.append("orphan：zh_cn 有 %s，但 en_us 没有（中英不成对）" % k)
    for k in sorted(en - zh):
        bad.append("orphan：en_us 有 %s，但 zh_cn 没有（中英不成对）" % k)
    return bad, refs


def selftest():
    src = open(SRC, encoding="utf-8").read()
    en, zh = lang_keys("en_us"), lang_keys("zh_cn")
    failed = 0

    # ① 删掉「通/断」那一行
    cut = src.replace('''        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_valve.state")''', "        //DELETED")
    bad, _ = judge(cut, en, zh)
    ok = any("state" in b for b in bad)
    print("%s ① 删掉「通/断」行 ⇒ 期望红（%s）" % ("[ OK ]" if ok else "[FAIL]", "报" if ok else "没报"))
    failed += 0 if ok else 1

    # ② 把 axis 行加回来（源码 + 两个 lang 键）
    back = src.replace("        return true;",
                       '        CreateLang.text("tooltip.unit_operations.gas_valve.axis");\n'
                       "        return true;", 1)
    en2 = set(en) | {PREFIX + "axis"}
    zh2 = set(zh) | {PREFIX + "axis"}
    bad, _ = judge(back, en2, zh2)
    ok = not bad
    print("%s ② 把 axis 行加回来（带 lang 键）⇒ 期望不报（%s）"
          % ("[ OK ]" if ok else "[FAIL]", "不报" if ok else "报了：" + bad[0]))
    failed += 0 if ok else 1

    # ③ 只加源码行、不给 lang 键
    bad, _ = judge(back, en, zh)
    ok = any("axis" in b and "en_us 里没有" in b for b in bad)
    print("%s ③ 只加源码行、不给 lang 键 ⇒ 期望红（%s）"
          % ("[ OK ]" if ok else "[FAIL]", "报" if ok else "没报"))
    failed += 0 if ok else 1

    if failed:
        print("[FAIL] 自证 %d/3 不符" % failed)
        return 1
    print("[PASS] 自证 3/3")
    return 0


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if not os.path.isfile(SRC):
        print("[ERROR] 读不到 %s（拒绝静默通过）" % SRC)
        return 2
    bad, refs = judge(open(SRC, encoding="utf-8").read(),
                      lang_keys("en_us"), lang_keys("zh_cn"))
    print("# 源码引用 %d 条 gas_valve 读数键：%s" % (len(refs), sorted(refs)))
    if bad:
        print("[FAIL] 阀门护目镜读数不合口径：")
        for b in bad:
            print("    - %s" % b)
        return 1
    print("[PASS] 阀门护目镜 = 精简版（%d 条键，中英成对、无 orphan）" % len(refs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
