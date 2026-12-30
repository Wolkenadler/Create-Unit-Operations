#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工程铁律判据：物品标签 #unit_operations:tools 与代码权威名单一致
================================================

判据（一句话）
--------------------------------------------------
`src/main/resources/data/unit_operations/tags/item/tools.json` 里的成员集合，
必须**逐字等于** `ModItems.isTool()` 里硬编码的那几把刀。

为什么必须有这条
--------------------------------------------------
「哪些算刀」有**两个真相源**：
  ① `ModItems.isTool()` 里的一串 `stack.is(X.get())` —— 硬编码、离线可验、是权威；
  ② 物品标签 `#unit_operations:tools` —— 数据包的扩展点（`isTool()` 末尾 `stack.is(TOOLS_TAG)`）。
2026-10-03 补迁第 6 把刀「丝锥 tap」时只改了 ①，忘了 ②：`tap` 靠硬编码分支仍被认到、
**功能不坏**，但标签这个「数据包扩展点」与代码口径不齐 —— 拿标签做数据包扩展的人会漏掉 tap。
本判据把「两个真相源必须一致」钉死。

检查项
--------------------------------------------------
1. 从 `ModItems.java` 解析 `isTool()` 方法体，收集 `stack.is(X.get())` 里的常量 X，
   再按 `public static final DeferredItem<Item> X = ITEMS.registerItem("<id>", ...)`
   把常量映射成注册名 id。末尾的 `stack.is(TOOLS_TAG)`（扩展点自身）不计入。
2. 读 tools.json 的 values，剥掉 `unit_operations:` 前缀。
3. 两个集合必须相等；任一方向不一致（代码有标签缺 / 标签有代码无）⇒ 失败。

fail-closed：`isTool()` 找不到、常量映射不出注册名、tools.json 缺失/格式错 ⇒ exit 2。

用法
--------------------------------------------------
    python 工具/check_tools_tag.py           # 有违规则 exit 1
    python 工具/check_tools_tag.py --quiet   # 只打印违规

Exit code: 0 = 一致，1 = 不一致，2 = 脚本自身错误。
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODITEMS = os.path.join(
    ROOT, "src", "main", "java", "com", "rog", "unit_operations",
    "bootstrap", "ModItems.java"
)
TAG_FILE = os.path.join(
    ROOT, "src", "main", "resources", "data", "unit_operations",
    "tags", "item", "tools.json"
)

# `public static boolean isTool(ItemStack stack) {`
IS_TOOL_SIG = re.compile(
    r"public\s+static\s+boolean\s+isTool\s*\([^)]*\)\s*\{", re.S)
# 方法体里 `stack.is(X.get())` 或 `stack.is(TOOLS_TAG)`
STACK_IS = re.compile(r"stack\.is\(\s*([A-Za-z_]\w*)\s*(?:\.get\(\s*\))?\s*\)")
# `public static final DeferredItem<Item> X = ITEMS.registerItem("id", ...)`
DECL = re.compile(
    r"public\s+static\s+final\s+DeferredItem<Item>\s+([A-Za-z_]\w*)\s*=\s*"
    r"ITEMS\.registerItem\(\s*\"([^\"]+)\"",
    re.S,
)
TAG_EXTENSION = "TOOLS_TAG"


def extract_body(text, sig_re):
    """从签名匹配处做花括号配平，返回方法体字符串；找不到返回 None。"""
    m = sig_re.search(text)
    if not m:
        return None
    start = m.end() - 1  # '{' 的下标
    depth = 0
    for j in range(start, len(text)):
        c = text[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:j]
    return None


def code_ids(moditems_text):
    """返回 (ids, missing_map, ok)；ids = isTool() 硬编码的注册名集合。"""
    body = extract_body(moditems_text, IS_TOOL_SIG)
    if body is None:
        return None, [], False
    decls = {name: rid for name, rid in DECL.findall(moditems_text)}
    ids = set()
    unmapped = []
    for name in STACK_IS.findall(body):
        if name == TAG_EXTENSION:
            continue  # 扩展点自身，不是硬编码成员
        if name not in decls:
            unmapped.append(name)
            continue
        ids.add(decls[name])
    return ids, unmapped, True


def read_tag(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    values = data.get("values") or []
    ids = set()
    foreign = []
    for v in values:
        if not isinstance(v, str):
            foreign.append(repr(v))
            continue
        ns, _, rid = v.partition(":")
        if ns != "unit_operations" or not rid:
            foreign.append(v)
            continue
        ids.add(rid)
    return ids, foreign


def fmt(ids):
    return ", ".join(sorted(ids)) if ids else "（空）"


def main():
    quiet = "--quiet" in sys.argv

    if not os.path.isfile(MODITEMS):
        print("[错误] 找不到权威源码：%s" % MODITEMS)
        return 2
    if not os.path.isfile(TAG_FILE):
        print("[错误] 找不到标签文件：%s" % TAG_FILE)
        return 2

    with open(MODITEMS, "r", encoding="utf-8") as f:
        moditems_text = f.read()

    code, unmapped, found = code_ids(moditems_text)
    if not found:
        print("[错误] 在 %s 里找不到 `public static boolean isTool(...)` 方法体" % MODITEMS)
        return 2
    if unmapped:
        print("[错误] isTool() 里引用了无法映射到注册名的常量：%s" % ", ".join(sorted(unmapped)))
        print("       （isTool 可能被重构过；请更新本判据的解析口径，别放行）")
        return 2
    if not code:
        print("[错误] isTool() 里解析出的硬编码刀名单为空 —— 解析口径可能已失效")
        return 2

    try:
        tag, foreign = read_tag(TAG_FILE)
    except (ValueError, OSError) as exc:
        print("[错误] 无法解析 %s：%s" % (TAG_FILE, exc))
        return 2
    if foreign:
        print("[错误] tools.json 里有非 unit_operations 命名空间的成员：%s" % ", ".join(foreign))
        return 2

    missing_in_tag = code - tag   # 代码有、标签缺
    extra_in_tag = tag - code     # 标签有、代码无

    rel_tag = os.path.relpath(TAG_FILE, ROOT).replace("\\", "/")
    if not quiet:
        print("工具标签判据：%s  <->  ModItems.isTool()" % rel_tag)
        print("  代码权威（isTool 硬编码，%d 把）：%s" % (len(code), fmt(code)))
        print("  标签成员（tools.json，%d 把）：%s" % (len(tag), fmt(tag)))

    if missing_in_tag or extra_in_tag:
        print("")
        print("[失败] 标签成员集合 != isTool() 硬编码名单：")
        if missing_in_tag:
            print("  代码有、标签缺（%d）：%s" % (len(missing_in_tag), fmt(missing_in_tag)))
        if extra_in_tag:
            print("  标签有、代码无（%d）：%s" % (len(extra_in_tag), fmt(extra_in_tag)))
        print("  ⇒ 把缺的补进 %s（当前把刀认进刀架靠 isTool 的硬编码分支，" % rel_tag)
        print("     但标签是数据包扩展点，两边必须同口径）。")
        return 1

    print("[通过] 标签成员集合 == isTool() 硬编码名单（%d == %d）。" % (len(tag), len(code)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
