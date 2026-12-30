#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工程判据 A：**注册面 ↔ 显示名键**覆盖（lang）—— 防「漏键静默回落原始 id」
================================================================

判据（一句话）
--------------------------------------------------
`src/main/java/...` 里**注册**出来的每一个方块 / 物品，都必须在
`assets/unit_operations/lang/zh_cn.json` 与 `en_us.json` **两边**都有对应的
显示名键，否则游戏里会**静默回落**成原始注册 id（如
`unit_operations:machine_tool_part`），而不是中文名。

为什么必须有这条（实测事故）
--------------------------------------------------
`machine_tool_part` 与 `lathe_part` 曾**没有中文名键** ⇒ Jade 悬停显示
`unit_operations:machine_tool_part`。当时**任何判据都不会红** ——
因为既有的做法是**逐个特性硬编码键名**，从没有「注册面 ↔ 显示名」的通用覆盖。
本判据把「注册面里的每一件都得有键」钉死。

判据口径（断言）
--------------------------------------------------
从源码解析注册面（**不写死名单**），得到三个集合：
  · `blocks`      —— 方块 id（`BLOCKS.register` / `FLUID_BLOCKS.register`）；
  · `block_items` —— 方块物品 id（`registerSimpleBlockItem` / `registerBlockItem`）；
  · `items`       —— 非方块物品 id（`registerItem` / `registerSimpleItem` / `register`）。

断言：
  ① 每个 `blocks` / `block_items` 的 id `X` ⇒ 两个 lang 里都要有
     `block.unit_operations.X`（**方块物品走 `block.*`**，这是 BlockItem 的
     `getDescriptionId()` 默认行为）；
  ② 每个 `items` 的 id `X` ⇒ 两个 lang 里都要有 `item.unit_operations.X`。

🔴 射程边界（**不在**本判据射程内，别拿它当"键少了一条"报）
--------------------------------------------------
  · **动态翻译键**：键里带**额外点号**、按运行时数据拼接出来的那些 ——
    例如 `item.unit_operations.gas_bottle.filled` /
    `item.unit_operations.gas_bottle.filled_mixed`
    （`ModItems.GasBottleBlockItem#getName` 按栈上的流体组件现拼）。
    本判据只构造 `<前缀>.unit_operations.<注册 id>` 这一种**扁平**键，
    带点号的后缀键天然不在射程；
  · **非注册面**的键：`manual.*`、`itemGroup.*`、`gui.*`、`fluid_type.*`、
    `manual.*` 等 —— 它们不对应任何注册 id，本判据不看；
  · **lang 里有、注册面没有的"孤儿 / 陈旧"键**（例如历史遗留的
    `item.unit_operations.gas_bottle_block`）：本判据**不报**（反向检查会误伤
    动态键，故不做）。只查"注册面缺键"，不查"键多余"。
  · 方块的**流体方块**（`LiquidBlock`，在 `fluid/ModFluids.java` 里由
    `FLUID_BLOCKS.register` 注册）**在射程内** —— 它们同样有
    `block.unit_operations.<id>` 显示名，缺了同一个静默回落。

fail-closed（**解析不出 / 文件坏 ⇒ exit 2，不许静默通过**）
--------------------------------------------------
  · 找不到源码根 / lang 目录 / lang 文件 ⇒ exit 2；
  · 某条注册调用的第一个实参**解析不出 id**（解析口径失效）⇒ 打印该调用点，exit 2；
  · 解析出的 `blocks` / `items` 数量低于**下限**（`MIN_BLOCKS` / `MIN_ITEMS`）⇒
    exit 2（防"解析器悄悄失效 ⇒ 恒绿"）。

用法
--------------------------------------------------
    python 工具/check_lang_keys.py            # 违规则 exit 1
Exit code: 0 = 覆盖完整，1 = 有缺键，2 = 脚本自身错误。
"""

import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_ROOT = os.path.join(
    ROOT, "src", "main", "java", "com", "rog", "unit_operations")
LANG_DIR = os.path.join(
    ROOT, "src", "main", "resources", "assets", "unit_operations", "lang")
LANG_FILES = ["zh_cn.json", "en_us.json"]

# 🔴 解析下限：当前工程 451 方块 / 700 物品（2026-12-28 终局材料与奇观后）。低于下限 = 解析器口径失效，必须炸。
MIN_BLOCKS = 25
MIN_ITEMS = 50

# 跳过 dev/（离线自测，含大量字符串常量，会污染解析；且它不由本判据负责）
SKIP_DIRS = {"dev"}


# ──────────────────────────────────────────────────────────────────────────
#  源码清理：先去掉注释（保留字符串字面量，否则会把实参也删掉）
# ──────────────────────────────────────────────────────────────────────────

def strip_comments(text):
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    break
                j += 1
            out.append(text[i:j + 1])
            i = j + 1
        elif c == "'":
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "'":
                    break
                j += 1
            out.append(text[i:j + 1])
            i = j + 1
        elif c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j == -1 else j
        elif c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def brace_body(text, open_idx):
    """open_idx 指向 '{'；返回花括号配平后的方法体（不含外层花括号）。"""
    depth = 0
    for j in range(open_idx, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1:j]
    return None


def first_arg(text, open_idx):
    """open_idx 指向 '('；返回第一个实参（在顶层逗号处截断）。"""
    depth = 0
    i = open_idx + 1
    start = i
    while i < len(text):
        c = text[i]
        if c == '"':
            i += 1
            while i < len(text) and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                return text[start:i].strip()
            depth -= 1
        elif c == "," and depth == 0:
            return text[start:i].strip()
        i += 1
    return text[start:i].strip()


# ──────────────────────────────────────────────────────────────────────────
#  从源码里抽"名字表"：常量 / 字符串数组 / 返回 id 的方法 / 注册辅助方法
# ──────────────────────────────────────────────────────────────────────────

CONST_DECL = re.compile(
    r"\bstatic\s+final\s+String\s+(\w+)\s*=\s*([^;]+);")
ARRAY_DECL = re.compile(
    r"\bstatic\s+final\s+String\[\]\s+(\w+)\s*=\s*\{(.*?)\}\s*;", re.S)
METHOD_DECL = re.compile(
    r"\bstatic\s+String\s+(\w+)\s*\(([^)]*)\)\s*\{")
ANY_METHOD_DECL = re.compile(
    r"\bstatic\s+[\w.<>,\[\]\s]+?\s(\w+)\s*\(([^)]*)\)\s*\{")
STRING_LIT = re.compile(r'"((?:[^"\\]|\\.)*)"')


def parse_sources():
    """返回 {class: text}（已去注释）。"""
    files = {}
    for dirpath, dirnames, filenames in os.walk(SRC_ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith(".java"):
                continue
            path = os.path.join(dirpath, fn)
            with open(path, "r", encoding="utf-8") as f:
                files[fn[:-5]] = strip_comments(f.read())
    return files


class Names(object):
    """全工程的名字表（常量 / 数组 / 方法 / 注册辅助方法 / 循环变量）。"""

    def __init__(self, files):
        self.files = files
        self.consts = {}       # (cls, NAME) -> RHS 文本
        self.arrays = {}       # (cls, NAME) -> [str]
        self.methods = {}      # (cls, NAME) -> [str] 或 None
        self.helpers = {}      # (cls, method) -> 第 0 个参数名
        self.helper_calls = {} # (cls, method) -> [str]
        # 🔴 2026-11-21：注册辅助方法的第一个实参不一定写字符串字面量，
        #    也可能写常量 / 方法调用（plain(FabProcess.X) / tiered(FabProcess.X)）。
        #    这里记原始实参，resolve 时再逐条解析。
        self.helper_raw = {}   # (cls, method) -> [expr]
        self.loopvars = {}     # cls -> {var: 数组引用}
        for cls, text in files.items():
            self._consts(cls, text)
            self._arrays(cls, text)
            self._methods(cls, text)
            self._helpers(cls, text)
            self._loopvars(cls, text)

    def _consts(self, cls, text):
        for name, rhs in CONST_DECL.findall(text):
            self.consts[(cls, name)] = rhs.strip()

    def _arrays(self, cls, text):
        for name, body in ARRAY_DECL.findall(text):
            self.arrays[(cls, name)] = STRING_LIT.findall(body)

    def _methods(self, cls, text):
        for m in METHOD_DECL.finditer(text):
            name = m.group(1)
            body = brace_body(text, m.end() - 1)
            if body is None:
                continue
            r = re.search(r"\breturn\s+(.+?);", body, re.S)
            if not r:
                continue
            # 🔴 保存**原始 return 表达式**，到 resolve 时再解析 ——
            #    方法体里可能引用别的类的数组（controlModuleId 读
            #    LithographyProcess.TIER_KEYS），而本类初始化 Names 时那个类
            #    可能还没被扫描到；提前解析会把结果永久钉成 None。
            self.methods[(cls, name)] = r.group(1).strip()

    def _helpers(self, cls, text):
        for m in ANY_METHOD_DECL.finditer(text):
            name, params = m.group(1), m.group(2)
            body = brace_body(text, m.end() - 1)
            if body is None or not params.strip():
                continue
            p0 = params.split(",")[0].strip()
            p0 = p0.split()[-1] if p0 else ""
            if not p0:
                continue
            if re.search(r"\bITEMS\s*\.\s*register\w*\s*\(\s*"
                         + re.escape(p0) + r"\s*,", body):
                self.helpers[(cls, name)] = p0
                # 同类里对它的调用点：`helper("literal", ...)`（方法定义本身
                # 是 `helper(String x, ...)`，实参不是字符串 ⇒ 不会被匹配到）
                self.helper_calls[(cls, name)] = re.findall(
                    r"\b" + re.escape(name) + r"\s*\(\s*\"([^\"]*)\"", text)
                # 同上，但收非常量实参（`plain(FabProcess.SEED_CRYSTAL)`）。
                # 过滤掉方法声明本身（`plain(String id)` 带空格）。
                raw = re.findall(
                    r"\b" + re.escape(name) + r"\s*\(\s*([^,)]+)", text)
                self.helper_raw[(cls, name)] = [
                    a.strip() for a in raw if a.strip() and " " not in a.strip()]

    def _loopvars(self, cls, text):
        m = {}
        # 2026-11-26：不只 String 循环 —— `for (MachineCores.Def def : ...ALL)`
        # 这类「定义对象循环」也要记下来，resolve 才能从 Defs 类的
        # `new Def("id", ...)` 取注册 id。
        for var, arr in re.findall(
                r"\bfor\s*\(\s*[\w.]+\s+(\w+)\s*:\s*([\w.]+)\s*\)", text):
            m[var] = arr
        self.loopvars[cls] = m

    # ── 表达式解析 ──────────────────────────────────────────────────────
    def resolve(self, expr, cls, depth=0):
        """把注册调用 / 常量的实参文本解析成一组 id；解析不出返回 None。"""
        if depth > 8 or expr is None:
            return None
        expr = expr.strip()
        if not expr:
            return None

        # "前缀" + < expr >（如 LithographyProcess.reticleId： "reticle_" + TIER_KEYS[tier]）
        m = re.fullmatch(r'"([^"]*)"\s*\+\s*(.+)', expr, re.S)
        if m:
            rest = self.resolve(m.group(2), cls, depth + 1)
            if rest is None:
                return None
            return [m.group(1) + v for v in rest]

        # "字面量"
        m = re.fullmatch(r'"([^"]*)"', expr)
        if m:
            return [m.group(1)]

        # StationKind.blockId() —— 19 工位 / 19 固定中控台的循环里，
        #   `BLOCKS.register("machine_console_" + kind.blockId(), ...)` 与
        #   `consoleId(kind)` 的 return 表达式都会走到这里。
        if expr == "kind.blockId()":
            return _station_block_ids()

        # 定义对象：def.id()（for (MachineCores.Def def : MachineCores.ALL)）
        #   —— 从 Defs 类的 `new Def("id", ...)` 取全部 id。
        m = re.fullmatch(r"([A-Za-z_]\w*)\.id\(\)", expr)
        if m:
            arr = self.loopvars.get(cls, {}).get(m.group(1))
            if arr:
                base = arr.rsplit(".", 1)[0]
                text = self.files.get(base)
                if text:
                    ids = re.findall(r'new\s+Def\(\s*"([^"]+)"', text)
                    if ids:
                        return ids
            return None

        # 数组下标：ARR[i] / Cls.ARR[i]
        m = re.fullmatch(r"([\w.]+)\[([^\]]+)\]", expr)
        if m:
            return self.lookup_array(m.group(1), cls)

        # 方法调用：meth(...) / Cls.meth(...) —— 取原始 return 表达式再递归解析
        m = re.fullmatch(r"([\w.]+)\(([^()]*)\)", expr)
        if m:
            ref = m.group(1)
            base = ref.rsplit(".", 1)[0] if "." in ref else cls
            raw = self.lookup_method(ref, cls)
            return self.resolve(raw, base, depth + 1) if raw else None

        # Cls.NAME：可能是常量 / 数组 / 方法
        m = re.fullmatch(r"([A-Za-z_]\w*)\.([A-Za-z_]\w*)$", expr)
        if m:
            base, name = m.group(1), m.group(2)
            if (base, name) in self.arrays:
                return list(self.arrays[(base, name)])
            if (base, name) in self.methods:
                return self.resolve(self.methods[(base, name)], base, depth + 1)
            if (base, name) in self.consts:
                return self.resolve(self.consts[(base, name)], base, depth + 1)
            return None

        # 裸标识符：循环变量 / 同类常量 / 注册辅助方法的参数
        m = re.fullmatch(r"([A-Za-z_]\w*)$", expr)
        if m:
            name = m.group(1)
            lv = self.loopvars.get(cls, {})
            if name in lv:
                return self.lookup_array(lv[name], cls)
            if (cls, name) in self.consts:
                return self.resolve(self.consts[(cls, name)], cls, depth + 1)
            ids = []
            for (hcls, meth), param in self.helpers.items():
                if hcls == cls and param == name:
                    ids.extend(self.helper_calls.get((hcls, meth), []))
                    for raw in self.helper_raw.get((hcls, meth), []):
                        resolved = self.resolve(raw, hcls, depth + 1)
                        if resolved:
                            ids.extend(resolved)
            if ids:
                return ids
            # 兜底：全工程唯一同名常量
            vals = [self.consts[k] for k in self.consts if k[1] == name]
            if len(vals) == 1:
                return self.resolve(vals[0], cls, depth + 1)
        return None

    def lookup_array(self, ref, cls):
        if "." in ref:
            base, name = ref.rsplit(".", 1)
            return list(self.arrays.get((base, name), [])) or None
        return list(self.arrays.get((cls, ref), [])) or None

    def lookup_method(self, ref, cls):
        if "." in ref:
            base, name = ref.rsplit(".", 1)
            return self.methods.get((base, name))
        return self.methods.get((cls, ref))


# ──────────────────────────────────────────────────────────────────────────
#  扫注册调用
# ──────────────────────────────────────────────────────────────────────────

REG_CALL = re.compile(r"([\w.]+)\s*\.\s*(register\w*)\s*\(")
BLOCK_RECEIVERS = {"BLOCKS", "FLUID_BLOCKS"}
BLOCK_ITEM_METHODS = {"registerSimpleBlockItem", "registerBlockItem"}
SKIP_ARGS = {"bus", "modBus"}

STATION_KIND_JAVA = os.path.join(
    SRC_ROOT, "block", "StationKind.java")

_STATION_BLOCK_IDS = None


def _station_block_ids():
    """从 StationKind.java 的枚举项里取 19 个方块 id（第 2 个字符串实参）。

    `ARC_FURNACE("arc", "arc_furnace", PowerKind.ENERGY, Animation.ARC)`
    —— 第 1 个是配方短键，第 2 个才是 `ModProcessStations` 注册的方块 id。
    """
    global _STATION_BLOCK_IDS
    if _STATION_BLOCK_IDS is None:
        with open(STATION_KIND_JAVA, "r", encoding="utf-8") as f:
            src = strip_comments(f.read())
        _STATION_BLOCK_IDS = re.findall(
            r'[A-Z_]+\(\s*"[a-z_]+"\s*,\s*"([a-z_]+)"\s*,\s*PowerKind\.', src)
    return list(_STATION_BLOCK_IDS)


def scan_registrations(files, names):
    blocks, block_items, items = set(), set(), set()
    errors = []
    station_block_ids = _station_block_ids()
    for cls in sorted(files):
        text = files[cls]
        for m in REG_CALL.finditer(text):
            recv, meth = m.group(1), m.group(2)
            recv_last = recv.rsplit(".", 1)[-1]
            if meth == "register" and recv_last in BLOCK_RECEIVERS:
                kind = "block"
            elif recv_last == "ITEMS" and meth.startswith("register"):
                kind = "blockitem" if meth in BLOCK_ITEM_METHODS else "item"
            else:
                continue
            arg = first_arg(text, m.end() - 1)
            if arg in SKIP_ARGS:
                continue
            # 🔴 2026-11-21：19 个工位把方块 id 收在 StationKind.blockId()，
            #    方块 / 方块物品各只有一处注册入口。这两条实参是**方法调用**，
            #    但它们都只会拿到 StationKind 的 blockId ⇒ 直接解析枚举。
            if arg in ("kind.blockId()", "block.getId().getPath()"):
                ids = station_block_ids
            else:
                ids = names.resolve(arg, cls)
            if not ids:
                errors.append("%s: %s.%s(%s, ...) —— 第一个实参解析不出 id"
                              % (cls + ".java", recv, meth, arg))
                continue
            if kind == "block":
                blocks.update(ids)
            elif kind == "blockitem":
                block_items.update(ids)
                items.update(ids)      # 方块物品也是"物品注册面"的一部分
            else:
                items.update(ids)
    return blocks, block_items, items, errors


# ──────────────────────────────────────────────────────────────────────────
#  lang
# ──────────────────────────────────────────────────────────────────────────

TOOLTIP_KEY_RE = re.compile(r'"(tooltip\.unit_operations\.[A-Za-z0-9_.]+)"')


def scan_literal_tooltip_keys(files):
    """源码里出现的每一个**完整字面量** `"tooltip.unit_operations.*"` 键。

    `files` 就是 {@link parse_sources} 的返回值 `{类名: 去注释源码}`。

    🔴 以 `.` 结尾的字面量是**拼接前缀**（`"..." + suffix`），本身不是键 ⇒ 跳过
    （它们的后缀由各自的自测组守；本判据与文件头一样：动态键不在射程内）。
    注释在 parse_sources 里已经剥掉 —— 注释里提一个键名不算"用了它"。
    """
    out = set()
    for text in files.values():
        for m in TOOLTIP_KEY_RE.finditer(text):
            key = m.group(1)
            if key.endswith("."):
                continue                       # 拼接前缀，不是键
            out.add(key)
    return out


def read_lang(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("顶层不是 JSON 对象")
    return set(data.keys())


def fmt(ids):
    return ", ".join(sorted(ids)) if ids else "（空）"


def main():
    if not os.path.isdir(SRC_ROOT):
        print("[错误] 找不到源码根：%s" % SRC_ROOT)
        return 2
    if not os.path.isdir(LANG_DIR):
        print("[错误] 找不到 lang 目录：%s" % LANG_DIR)
        return 2

    files = parse_sources()
    if not files:
        print("[错误] %s 下没扫到任何 .java" % SRC_ROOT)
        return 2

    names = Names(files)
    blocks, block_items, items, errors = scan_registrations(files, names)
    # 🔴 2026-10-06 新增第二段射程：**护目镜 / 提示条的字面量 tooltip 键**。
    #    触发原因：用户 2026-10-06 拍板给分气池护目镜加一行「模式」，四个新键
    #    （`...gas_drain.mode` + `.collect/.deposit/.idle`）**不在**原来的射程里
    #    （原射程只查「注册 id ↔ 显示名」）⇒ 键写错了不会有任何判据红，游戏里
    #    静默回落成原始键名 —— 与文件头那起事故同一形态。
    #    口径：源码里出现的**完整字面量** `"tooltip.unit_operations.*"` 必须在两份 lang 里都存在。
    #    ⚠️ 射程边界（别拿它当"键少了一条"报）：以 `.` **结尾**的字面量是**拼接前缀**
    #    （如 `"....gas_pump.push." + suffix`），本身不是键，天然跳过；
    #    那些后缀键由各自的自测组守着（本判据管不到动态键，与文件头声明一致）。
    tooltip_keys = scan_literal_tooltip_keys(files)

    if errors:
        print("[错误] 注册面解析失败（fail-closed）：")
        for e in errors:
            print("  " + e)
        print("  ⇒ 注册写法变了？请更新本判据的解析口径，别放宽。")
        return 2
    if len(blocks) < MIN_BLOCKS or len(items) < MIN_ITEMS:
        print("[错误] 解析出的注册面可疑地小（blocks=%d < %d 或 items=%d < %d）"
              % (len(blocks), MIN_BLOCKS, len(items), MIN_ITEMS))
        print("  ⇒ 解析口径可能已失效；请核对后更新口径，别静默放行。")
        return 2

    langs = {}
    for fn in LANG_FILES:
        path = os.path.join(LANG_DIR, fn)
        if not os.path.isfile(path):
            print("[错误] 找不到 lang 文件：%s" % path)
            return 2
        try:
            langs[fn] = read_lang(path)
        except (ValueError, OSError) as exc:
            print("[错误] 无法解析 %s：%s" % (path, exc))
            return 2

    # 需要查键的 id：方块 + 方块物品 → block.*；其余物品 → item.*
    need_block = sorted(blocks | block_items)
    need_item = sorted(items - block_items)

    missing = []  # (lang 文件, 键, 说明)
    for fn in LANG_FILES:
        keys = langs[fn]
        for bid in need_block:
            k = "block.unit_operations." + bid
            if k not in keys:
                kind = "方块物品" if bid in block_items else "方块"
                missing.append((fn, k, kind))
        for iid in need_item:
            k = "item.unit_operations." + iid
            if k not in keys:
                missing.append((fn, k, "物品"))

    print("显示名键判据：注册面 <-> %s" % (LANG_DIR,))
    print("  注册面：方块 %d 个 / 物品 %d 个（其中方块物品 %d 个 → 查 block.*；"
          "其余 %d 个 → 查 item.*）"
          % (len(blocks), len(items), len(block_items), len(need_item)))
    print("  lang：%s" % "，".join("%s %d 键" % (fn, len(langs[fn]))
                                   for fn in LANG_FILES))
    print("  解析明细：方块 %s" % fmt(blocks))
    print("            物品 %s" % fmt(sorted(items)))

    # ── 第二段射程：字面量 tooltip 键（2026-10-06 新增）──────────────────────
    missing_tip = []  # (lang 文件, 键)
    for fn in LANG_FILES:
        for k in sorted(tooltip_keys):
            if k not in langs[fn]:
                missing_tip.append((fn, k))
    print("  字面量 tooltip 键：源码 %d 个（拼接前缀不在射程）" % len(tooltip_keys))

    zh, en = langs[LANG_FILES[0]], langs[LANG_FILES[1]]
    if zh != en:
        diff = sorted(zh ^ en)
        print("  [信息] 两份 lang 键集合不相等（差集 %d 条，本判据不据此判红）：%s"
              % (len(diff), fmt(diff)))

    if missing_tip:
        print("")
        print("[失败] 字面量 tooltip 键缺失（共 %d 条）—— 护目镜 / 提示会静默回落"
              "成原始键名：" % len(missing_tip))
        for fn, k in missing_tip:
            print("  %s: %s" % (fn, k))
        print("  ⇒ 补进两份 lang（键名一字不改）。")
        return 1

    if missing:
        print("")
        print("[失败] 显示名键缺失（共 %d 条）—— 游戏里会静默回落原始注册 id："
              % len(missing))
        for fn, k, kind in missing:
            print("  %s: %s  (%s)" % (fn, k, kind))
        print("  ⇒ 补进两份 lang；方块物品的键走 block.*（BlockItem 的默认"
              " getDescriptionId）。")
        return 1

    print("[通过] 注册面的每一件在两份 lang 里都有显示名键"
          "（查 block.* %d 条 + item.* %d 条 × 2 份 lang）。"
          % (len(need_block), len(need_item)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
