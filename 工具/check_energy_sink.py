#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Energy-storage maxExtract checker.
================================================

判据（一句话）
--------------------------------------------------
本模组任何直连 NeoForge 储能的构造（`new EnergyStorage(...)`，或任何
`extends (… )EnergyStorage` 的子类里的 `super(...)`）都必须把 **maxExtract 显式置 0**
—— 因为 `maxExtract > 0` ⇒ `canExtract() == true` ⇒ 创想附加的连接器在放置时
（`ConnectorMode.test` 先看 canExtract、再看 canReceive）会把模式自动切成 **Pull**
（从方块往外抽电），而不是 **Push**（往方块里灌电）⇒ 方块静默接不进电、不崩、不报错。

策略（纯汇 vs 受控源 / 受控双向）
--------------------------------------------------
- **纯汇（默认，全部机器）**：所有 `new EnergyStorage(...)` 与一切
  `extends …EnergyStorage` 的 `super(...)` 的 maxExtract 恒为 0（只进不出）。
- **受控源（2026-12-29 火力发电机组 / thermal_power_unit 设计 §5）**：
  `GeneratorEnergyStorage` 是全工程唯一真正往外送电的 FE 源（只出不进，
  maxReceive 恒 0），允许它自己的 `super(cap, 0, MAX_EXTRACT-ish, 0)` 里
  maxExtract > 0。
- **受控双向（2026-12-29 储能电池七档 / 预览/储能电池-20261229/设计.md §6）**：
  `BatteryEnergyStorage` 是唯一<b>可充可放</b>的方块储能（`super(cap, maxIn,
  maxOut, 0)`，含充电端折损 `floor(接受×num/den)`，放电 1:1）—— 电池本来就要双向：
  连接器自动 Pull 放电、扳手切 Push 充电。它同样允许 maxExtract 为构造形参。
- 两者合写 `VETTED_SUPER = {"GeneratorEnergyStorage", "BatteryEnergyStorage"}`。
- **特权范围（精确到类，不是正则 / 不是文件）**：豁免判定用
  `EXTENDS_RE` 捕获出的**类名**做集合精确相等 —— `FooGeneratorEnergyStorage` /
  `FooBatteryEnergyStorage` / `BidirectionalEnergyStorage` 不算、
  `MachineEnergyStorage` 不算、同一文件里再塞一个别的
  `extends EnergyStorage` 类也照样被逐类检查并报红（每条 `super(...)`
  归属到它所在的类体 `{...}`，按类判）。规则 1-3（`new EnergyStorage(...)`）
  完全不受例外影响。改动白名单必须同时改 `--selftest` 的注入用例。

Rule this guards (the 2026-10-03 incident)
--------------------------------------------------
用户报「拿创想附加的电力连接器去接电解池，接不上」。真因不在能力注册，
而在 `ElectrolysisCellBlockEntity` 的储能曾以 `MAX_EXTRACT = 1_024` 构造：
`canExtract() == true` 把连接器带成了 Pull 模式。本模组的方块储能一律是
**纯汇（只进不出）**，所以 maxExtract 必须恒为 0。

为什么是"源码级窄检查"
--------------------------------------------------
这条 bug 与项目里其它几起一样是**静默的**（接不上电 / 不扣电都不报错），
离线自测的 JVM 又加载不了 MC 类型 ⇒ 用静态扫描把不变量钉死，
让**任何**新增的 FE 方块都躲不过（不是只盯电解池一个文件）。

命中规则
--------------------------------------------------
1. `new EnergyStorage(a, b)`        -> maxExtract = 第 2 参（NeoForge 2 参构造 = 只进能出的旧式语义）
2. `new EnergyStorage(a, b, c)`     -> maxExtract = 第 3 参
3. `new EnergyStorage(a, b, c, d)`  -> maxExtract = 第 3 参
4. 任何 `class X extends (… )EnergyStorage` 里的 `super(...)` 按同样位置取 maxExtract。
5. 取值必须**可证为 0**：字面量 `0`，或本文件内能解析出的常量为 0；
   解析不出（限定名 / 表达式）按违规处理（fail-closed）。
   —— 允许用 `MachineEnergyStorage`（它自己 super 里写死 0，见规则 4），
      所以正常写法 `new MachineEnergyStorage(cap, recv)` 不报。

豁免面（写清楚，免得下次误删）
--------------------------------------------------
- 只扫 `src/` 下的 **.java 代码**，且**先剥掉 `//` 与 `/* */` 注释**。
- 因此**注释 / javadoc / .md / memory/ / 交接与备份记录**里逐字出现的旧值
  （`maxExtract = 1024`、`MAX_EXTRACT = 1_024` 等）」**一律不算残留** —— 留沿革必须保留。

用法
--------------------------------------------------
    python 工具/check_energy_sink.py             # 扫全工程，违规则 exit 1
    python 工具/check_energy_sink.py --quiet     # 只打印违规
    python 工具/check_energy_sink.py --selftest  # 内存合成片段自证规则（含例外注入）

Exit code: 0 = clean, 1 = violation (or selftest failed), 2 = script error.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src")

# `new XxxEnergyStorage(` —— 类名以 EnergyStorage 结尾（含 NeoForge 的 EnergyStorage）。
# 🔴 2026-10-04 修：与下面 EXTENDS_RE 同一个洞 —— 前缀 `[A-Za-z_]` 要求 "EnergyStorage"
#   前至少还有 1 个字符，于是【类名恰好就叫 EnergyStorage】的构造
#   （bare `new EnergyStorage(...)`）**永远匹配不上** ⇒ 规则 1-3 对它恒失效
#   （实测 `new EnergyStorage(0,1000,1024)` → problems=[]，假绿）。
#   改成 `[\w.]*EnergyStorage`（前缀可空），与已修好的 EXTENDS_RE 同口径。
NEW_RE = re.compile(r"\bnew\s+([\w.]*EnergyStorage)\s*\(")
# `class X extends (…)EnergyStorage`
# 🔴 2026-10-03 修：原来的父类名段是 `[A-Za-z_][\w.]*EnergyStorage`（至少 1 个字符 + "EnergyStorage"），
#   于是【父类恰好就叫 EnergyStorage】的类（`class Foo extends EnergyStorage`）**匹配不上** ⇒
#   规则 4 对它完全不生效。而 `MachineEnergyStorage`（以及任何直接继承 bare EnergyStorage 的储能）
#   正是这一形态 ⇒ `VETTED_NO_ARGS` 里那句「super(...) 由规则 4 扫」是【空头支票】：
#   实测把 MachineEnergyStorage 的 maxExtract 改成 1024，脚本照样 [PASS]（注入自证暴露）。
#   改成 `[\w.]*EnergyStorage`（前缀可空）后，注入 1024 立刻报红。
EXTENDS_RE = re.compile(
    r"\bclass\s+([A-Za-z_]\w*)[^{;]*?\bextends\s+([\w.]*EnergyStorage)\b"
)
SUPER_RE = re.compile(r"\bsuper\s*\(")
# 本文件内的 int 常量（字面量）。
CONST_RE = re.compile(r"\bint\s+([A-Za-z_]\w*)\s*=\s*(-?[0-9][0-9_]*)\b")
INT_LITERAL_RE = re.compile(r"^-?[0-9][0-9_]*$")
IDENT_RE = re.compile(r"^[A-Za-z_]\w*$")

# 例外：maxExtract 在类内部写死为 0 的"经审"储能（规则 1-3 中 `new X(...)` 跳过）。
VETTED_NO_ARGS = {"MachineEnergyStorage"}

# 受控例外（规则 4 的豁免）：全工程仅两类允许 maxExtract > 0。
# 1) 2026-12-29 火力发电机组（thermal_power_unit，设计 §5）：GeneratorEnergyStorage
#    只出不进（super(capacity, 0, maxExtract, 0)），是发电缓冲，不是可充电电池。
# 2) 2026-12-29 储能电池七档（预览/储能电池-20261229/设计.md §6）：BatteryEnergyStorage
#    受控双向（super(capacity, maxIn, maxOut, 0)，满充满放 1:1 无损耗）。
# 🔴 精确匹配：类名必须与 EXTENDS_RE 捕获出的简单类名完全相等；不得改成子串 /
#    正则匹配（否则 FooGeneratorEnergyStorage / FooBatteryEnergyStorage 会被误放行，
#    见 --selftest (c)(i)）。
VETTED_SUPER = {"GeneratorEnergyStorage", "BatteryEnergyStorage"}


def find_java_files(src_dir):
    out = []
    for dirpath, _dirnames, filenames in os.walk(src_dir):
        for fn in filenames:
            if fn.endswith(".java"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def strip_comments(text):
    """把 // 与 /* */ 注释换成等长空白（保留换行），行号不变。"""
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
        elif c == "/" and nxt == "*":
            out.append(" ")
            out.append(" ")
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append(" ")
                out.append(" ")
                i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def collect_int_constants(text):
    return {m.group(1): int(m.group(2).replace("_", "")) for m in CONST_RE.finditer(text)}


def read_paren_args(text, open_idx):
    """open_idx 指向 '('；返回 (args_str, end_idx=匹配 ')' 的下标)。"""
    depth = 0
    j = open_idx
    n = len(text)
    while j < n:
        ch = text[j]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1:j], j
        j += 1
    return None, open_idx


def split_top_level(args):
    parts, buf, depth = [], [], 0
    for ch in args:
        if ch == "(" or ch == "[":
            depth += 1
        elif ch == ")" or ch == "]":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip() != ""]


def value_of(arg, consts):
    """把实参求值成 int；求不出返回 None。"""
    arg = arg.strip()
    if INT_LITERAL_RE.match(arg):
        return int(arg.replace("_", ""))
    if IDENT_RE.match(arg) and arg in consts:
        return consts[arg]
    return None


def max_extract_index(argc):
    """NeoForge EnergyStorage 位置语义下的 maxExtract 下标（0 基）；无则 None。"""
    if argc == 2:
        return 1
    if argc == 3:
        return 2
    if argc == 4:
        return 2
    return None


def line_of(text, idx):
    return text.count("\n", 0, idx) + 1


def match_brace(text, open_idx):
    """open_idx 指向 '{'；返回与之配对的 '}' 下标（跳过 "..." / '...' 字面量）。
    找不到配对返回 len(text) - 1（保守：一直扫到文件尾）。"""
    depth = 0
    i = open_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"' or ch == "'":
            quote = ch
            i += 1
            while i < n and text[i] != quote:
                if text[i] == "\\":
                    i += 1
                i += 1
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return n - 1


def check_source(raw):
    """对一段 Java 源码文本跑全部规则，返回 problems 列表 [(line, msg), ...]。

    🔴 规则 4 按**类体**归属 `super(...)`：每个 `class X extends …EnergyStorage`
    只检查它自己 `{...}` 内的 super(...)；豁免也只给 `X in VETTED_SUPER` 的<b>那个类</b>。
    同一文件里有多个类时逐类判，白名单类的存在不会让同文件其它类被连坐放行。
    """
    code = strip_comments(raw)
    consts = collect_int_constants(code)
    problems = []

    # 规则 1-3：`new XxxEnergyStorage(...)`
    for m in NEW_RE.finditer(code):
        simple = m.group(1).split(".")[-1]
        open_idx = m.end() - 1
        args_str, _ = read_paren_args(code, open_idx)
        if args_str is None:
            problems.append((line_of(code, m.start()), "unbalanced parentheses in %s(...)" % simple))
            continue
        if simple in VETTED_NO_ARGS:
            # maxExtract 由该类的 super(...) 保证为 0（规则 4 会扫它）
            continue
        if simple != "EnergyStorage":
            # 其它自定义储能子类：位置语义不明，交给它的 super(...) 扫描（规则 4）
            continue
        args = split_top_level(args_str)
        idx = max_extract_index(len(args))
        if idx is None:
            problems.append((line_of(code, m.start()),
                             "new EnergyStorage(...) with %d arg(s) -> cannot verify maxExtract" % len(args)))
            continue
        val = value_of(args[idx], consts)
        if val != 0:
            shown = "unresolvable" if val is None else str(val)
            problems.append((line_of(code, m.start()),
                             "new EnergyStorage(...) maxExtract = %s (must be 0)" % shown))

    # 规则 4：`class X extends (…)EnergyStorage` 内的 `super(...)`
    for m in EXTENDS_RE.finditer(code):
        cls = m.group(1)
        body_start = code.find("{", m.end())
        if body_start < 0:
            continue
        body_end = match_brace(code, body_start)
        for sm in SUPER_RE.finditer(code, body_start, body_end + 1):
            open_idx = sm.end() - 1
            args_str, _ = read_paren_args(code, open_idx)
            if args_str is None:
                continue
            args = split_top_level(args_str)
            idx = max_extract_index(len(args))
            if idx is None:
                continue
            val = value_of(args[idx], consts)
            if val == 0:
                continue
            # 受控例外：只有 VETTED_SUPER 里精确同名的类，且 maxExtract 为正或
            # 不可静态解析（构造函数形参 `maxExtract`，如 super(cap, 0, maxExtract, 0)）。
            if cls in VETTED_SUPER and (val is None or val > 0):
                continue
            shown = "unresolvable" if val is None else str(val)
            problems.append((line_of(code, sm.start()),
                             "super(...) maxExtract in class %s = %s (must be 0)" % (cls, shown)))

    return problems


def check_file(path, rel):
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    return check_source(raw)


# ── --selftest：内存合成片段注入自证 ─────────────────────────────────────────
# (标签, 源码片段, 是否应当报红)
SELFTEST_CASES = [
    (
        "(a) GeneratorEnergyStorage extends EnergyStorage { super(cap, 0, maxExtract, 0) } -> passes",
        """
        final class GeneratorEnergyStorage extends EnergyStorage {
            GeneratorEnergyStorage(int capacity, int maxExtract) {
                super(capacity, 0, maxExtract, 0);
            }
        }
        """,
        False,
    ),
    (
        "(b) MachineEnergyStorage extends EnergyStorage { super(cap, recv, 1024, 0) } -> fails",
        """
        final class MachineEnergyStorage extends EnergyStorage {
            MachineEnergyStorage(int capacity, int maxReceive) {
                super(capacity, maxReceive, 1024, 0);
            }
        }
        """,
        True,
    ),
    (
        "(c) FooEnergyStorage extends EnergyStorage { super(cap, 0, 1024, 0) } -> fails",
        """
        final class FooEnergyStorage extends EnergyStorage {
            FooEnergyStorage(int cap) {
                super(cap, 0, 1024, 0);
            }
        }
        """,
        True,
    ),
    (
        "(d) new EnergyStorage(0, 1000, 1024) -> fails",
        """
        final class Holder {
            Object storage = new EnergyStorage(0, 1000, 1024);
        }
        """,
        True,
    ),
    (
        "(e) GeneratorEnergyStorage + extra bogus class in SAME file -> fails",
        """
        final class GeneratorEnergyStorage extends EnergyStorage {
            GeneratorEnergyStorage(int cap, int maxExtract) {
                super(cap, 0, maxExtract, 0);
            }
        }
        final class BogusEnergyStorage extends EnergyStorage {
            BogusEnergyStorage(int cap) {
                super(cap, 0, 1024, 0);
            }
        }
        """,
        True,
    ),
    (
        "(f) FooGeneratorEnergyStorage (substring lookalike) -> fails",
        """
        final class FooGeneratorEnergyStorage extends EnergyStorage {
            FooGeneratorEnergyStorage(int cap, int maxExtract) {
                super(cap, 0, maxExtract, 0);
            }
        }
        """,
        True,
    ),
    (
        "(g) MachineEnergyStorage { super(cap, recv, 0, 0) } and new MachineEnergyStorage(cap, recv) -> passes",
        """
        final class MachineEnergyStorage extends EnergyStorage {
            MachineEnergyStorage(int capacity, int maxReceive) {
                super(capacity, maxReceive, 0, 0);
            }
        }
        final class Holder {
            Object storage = new MachineEnergyStorage(1000, 100);
        }
        """,
        False,
    ),
    (
        "(h) BatteryEnergyStorage extends EnergyStorage { super(cap, maxIn, maxOut, 0) } -> passes",
        """
        final class BatteryEnergyStorage extends EnergyStorage {
            BatteryEnergyStorage(int capacity, int maxIn, int maxOut) {
                super(capacity, maxIn, maxOut, 0);
            }
        }
        """,
        False,
    ),
    (
        "(i) FooBatteryEnergyStorage extends EnergyStorage { super(cap, 1024, 1024, 0) } -> fails",
        """
        final class FooBatteryEnergyStorage extends EnergyStorage {
            FooBatteryEnergyStorage(int cap) {
                super(cap, 1024, 1024, 0);
            }
        }
        """,
        True,
    ),
    (
        "(j) BatteryEnergyStorage + BogusEnergyStorage in SAME file -> fails",
        """
        final class BatteryEnergyStorage extends EnergyStorage {
            BatteryEnergyStorage(int cap, int maxIn, int maxOut) {
                super(cap, maxIn, maxOut, 0);
            }
        }
        final class BogusEnergyStorage extends EnergyStorage {
            BogusEnergyStorage(int cap) {
                super(cap, 0, 1024, 0);
            }
        }
        """,
        True,
    ),
    (
        "(k) BidirectionalEnergyStorage extends EnergyStorage { super(cap, 1024, 1024, 0) } -> fails",
        """
        final class BidirectionalEnergyStorage extends EnergyStorage {
            BidirectionalEnergyStorage(int cap) {
                super(cap, 1024, 1024, 0);
            }
        }
        """,
        True,
    ),
]


def selftest():
    ok = True
    print("check_energy_sink.py --selftest (synthetic in-memory snippets):")
    for label, snippet, expect_bad in SELFTEST_CASES:
        problems = check_source(snippet)
        got_bad = bool(problems)
        passed = got_bad == expect_bad
        if not passed:
            ok = False
        verdict = "PASS" if passed else "FAIL"
        want = "FAIL(expected)" if expect_bad else "PASS(expected)"
        print("  [%s] %s  [got %s, want %s]" % (
            verdict, label,
            "FAIL" if got_bad else "PASS",
            want,
        ))
        if problems:
            for ln, msg in problems:
                print("        line %d: %s" % (ln, msg))
        elif expect_bad:
            print("        (no problem reported -> rule hole!)")
    print("[PASS] selftest: all %d cases behaved as expected." % len(SELFTEST_CASES)
          if ok else "[FAIL] selftest: injection case(s) misbehaved.")
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    quiet = "--quiet" in sys.argv
    if not os.path.isdir(SRC):
        print("[ERROR] src dir not found: %s" % SRC)
        return 2

    files = find_java_files(SRC)
    if not files:
        print("[ERROR] no .java found under: %s" % SRC)
        return 2

    violations = []
    if not quiet:
        print("Energy-storage maxExtract scan (src/**.java, comments stripped):")
        print("%-58s %s" % ("file", "verdict"))
        print("-" * 72)

    for path in files:
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        problems = check_file(path, rel)
        if problems:
            violations.append((rel, problems))
            verdict = "BAD"
        else:
            verdict = "OK"
        if not quiet:
            print("%-58s %s" % (rel, verdict))

    if not quiet:
        print("")

    if violations:
        print("[FAIL] %d file(s) construct an energy storage with maxExtract > 0:" % len(violations))
        for rel, problems in violations:
            print("  %s" % rel)
            for ln, msg in problems:
                print("      line %d: %s" % (ln, msg))
        print("")
        print("  maxExtract>0 => canExtract()==true => createaddition's connector")
        print("  auto-selects Pull (drains the block) instead of Push (feeds it).")
        return 1

    print("[PASS] no energy storage in src/ is constructed with maxExtract > 0 (%d files)." % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
