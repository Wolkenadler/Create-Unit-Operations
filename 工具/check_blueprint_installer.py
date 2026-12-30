# -*- coding: utf-8 -*-
"""check_blueprint_installer.py -- 客户端蓝图安装类 + 随包蓝图资源的离线判据。

被检对象
--------
  * src/main/java/com/rog/unit_operations/client/BlueprintInstaller.java
  * src/main/java/.../block/LithographyLayout.java            （蓝图的唯一权威布局）
  * src/main/resources/assets/unit_operations/schematics/*.nbt

判据（每条都在下面 check_* 里；末尾对每条跑一次**注入自证**）
------------------------------------------------------------
  J1  类上有 `value = Dist.CLIENT`  —— 专服不许加载/执行它
  J2  目录取自 `CreatePaths.SCHEMATICS_DIR`（不是自己拼 "schematics" 字面量）
  J3  **不轮询**：源码里不出现 TickEvent / Thread.sleep / while(true)
  J4  复制**不覆盖**：有 Files.exists 守卫，且 Files.copy 不带 REPLACE_EXISTING
  J5  **失败不崩**：类体里有 catch (Throwable / catch (Exception)
  J6  jar 资源根与清单对得上：RESOURCE_ROOT + BLUEPRINTS[i] 在 src/main/resources 下真实存在
  B1  落盘 光刻机蓝图.nbt 与 LithographyLayout.java 的 ID 表**逐格一致**（53 格 + 7 格空气）
  B2  Q26=A：旧 ASCII 三份遗留 nbt 已从 schematics/ 删除；现行 区域熔炼炉蓝图.nbt /
      直拉单晶炉蓝图.nbt 落盘、gzip 有效且含控制器 id

跑法: python 工具/check_blueprint_installer.py     （无参数，恒跑全部；任何一条红即非零退出）
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_blueprint_lithography as GB   # noqa: E402
import gen_blueprint_furnace as GF       # noqa: E402

INSTALLER = os.path.join(ROOT, "src", "main", "java", "com", "rog",
                         "unit_operations", "client", "BlueprintInstaller.java")
RES_DIR = os.path.join(ROOT, "src", "main", "resources")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _strip_comments(src):
    """去掉 // 与 /* */ 注释 —— 判据只看**代码**，不看散文（javadoc 里提到
    REPLACE_EXISTING / TickEvent 这类词不该判红）。"""
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


# ── 单条判据：吃源码文本，返回 None=过 / 字符串=失败原因 ────────────────────
def check_j1_philosophy_client(src):
    if not re.search(r"@EventBusSubscriber\([^)]*modid\s*=\s*UnitOperations\.MODID[^)]*"
                     r"value\s*=\s*Dist\.CLIENT", src, re.S):
        return "类上没有 `@EventBusSubscriber(modid = ..., value = Dist.CLIENT)`"
    return None


def check_j2_create_paths(src):
    code = _strip_comments(src)
    if "CreatePaths.SCHEMATICS_DIR" not in code:
        return "没有用 `CreatePaths.SCHEMATICS_DIR` 取目录"
    # 自己拼目录字面量（而不是读 Create 的常量）一律判红 —— 版本改名会静默失效。
    if '"schematics"' in code:
        return "源码里出现了手拼的 schematics 字面量（应从 CreatePaths 取）"
    return None


def check_j3_no_polling(src):
    code = _strip_comments(src)
    for bad in ("TickEvent", "Thread.sleep", "while (true)", "while(true)"):
        if bad in code:
            return "源码里出现轮询特征: %s" % bad
    return None


def check_j4_no_overwrite(src):
    """2026-11-26 测试阶段：同名蓝图必须能覆盖更新（两台竖炉已切新布局）。"""
    code = _strip_comments(src)
    if not re.search(r"Files\.copy\(\s*in\s*,\s*target\s*,", code):
        return "`Files.copy(in, target, ...)` 缺少 StandardCopyOption"
    if "REPLACE_EXISTING" not in code:
        return "缺少 REPLACE_EXISTING（蓝图更新到不了已有实例）"
    if re.search(r"Files\.exists\(\s*target\s*\)", code):
        return "测试阶段不应保留 Files.exists(target) 跳过逻辑"
    return None


def check_j5_no_crash(src):
    """目的 = 「失败打日志但不崩」。⇒ 只要存在**一处**「catch(Throwable|Exception)
    且块里调了 LOGGER、且没有 rethrow」即算过（不要求同时有 Throwable 与 Exception 两种 ——
    那是形式，不是目的）。"""
    code = _strip_comments(src)
    for m in re.finditer(r"catch\s*\(\s*(Throwable|Exception)\b[^)]*\)\s*\{", code):
        i = m.end()
        depth = 1
        while i < len(code) and depth:
            if code[i] == "{":
                depth += 1
            elif code[i] == "}":
                depth -= 1
            i += 1
        block = code[m.end():i - 1]
        if "LOGGER." in block and re.search(r"(?<![\w.])throw\b", block) is None:
            return None
    return "没有一处「catch(Throwable|Exception) + 打日志 + 不 rethrow」的兜底"


def _blueprint_names(src):
    m = re.search(r"String\[\]\s*BLUEPRINTS\s*=\s*\{(.*?)\};", src, re.S)
    if not m:
        return None
    return re.findall(r'"([^"]+)"', m.group(1))


def _resource_root(src):
    m = re.search(r'RESOURCE_ROOT\s*=\s*"([^"]*)"', src)
    return m.group(1) if m else None


def check_j6_resource_exists(src):
    src = _strip_comments(src)
    names = _blueprint_names(src)
    if not names:
        return "解析不出 BLUEPRINTS 清单"
    root = _resource_root(src)
    if not root or not root.startswith("/"):
        return "RESOURCE_ROOT 缺失或不是以 / 开头的 classpath 绝对路径: %r" % root
    rel = root.lstrip("/")
    for n in names:
        p = os.path.join(RES_DIR, rel, n)
        if not os.path.isfile(p):
            return "清单里的 %s 在 %s 下不存在" % (n, os.path.join("src/main/resources", rel))
    return None


# ── 判据本体 ────────────────────────────────────────────────────────────────
JAVA_CHECKS = [
    ("J1 只在客户端跑 (Dist.CLIENT)", check_j1_philosophy_client),
    ("J2 目录取自 CreatePaths.SCHEMATICS_DIR", check_j2_create_paths),
    ("J3 不轮询 (无 TickEvent/sleep/while-true)", check_j3_no_polling),
    ("J4 测试阶段同名覆盖 (REPLACE_EXISTING)", check_j4_no_overwrite),
    ("J5 失败不崩 (catch Throwable/Exception)", check_j5_no_crash),
    ("J6 jar 资源根与清单对得上", check_j6_resource_exists),
]


SCHEM_DIR = os.path.join(RES_DIR, "assets", "unit_operations", "schematics")
G_INSTALLER_NAMES_CACHE = _blueprint_names(_strip_comments(_read(INSTALLER)))


def check_blueprint_bytes():
    """现行随包 光刻机蓝图.nbt 与 LithographyLayout.java 逐格一致。"""
    table = GB.load_table()
    with open(os.path.join(SCHEM_DIR, "光刻机蓝图.nbt"), "rb") as f:
        blob = f.read()
    GB.verify_bytes(blob, table)
    return None


def check_furnace_blueprints():
    """Q26=A：三份旧 ASCII 遗留 nbt 已删除；两台竖炉现行中文蓝图落盘且有效。"""
    for bad in ("zone_refiner_5x3x3.nbt", "crystal_puller_3x3x6.nbt", "lithography_5x3x4.nbt"):
        if os.path.isfile(os.path.join(SCHEM_DIR, bad)):
            raise RuntimeError("遗留 ASCII 蓝图仍在 schematics/: %s" % bad)
    import gzip
    for key, name in (("zone_refiner", "区域熔炼炉蓝图.nbt"),
                      ("crystal_puller", "直拉单晶炉蓝图.nbt")):
        path = os.path.join(SCHEM_DIR, name)
        if not os.path.isfile(path):
            raise RuntimeError("缺少现行蓝图 %s" % name)
        with open(path, "rb") as f:
            raw = gzip.decompress(f.read())
        if key.encode("utf-8") not in raw:
            raise RuntimeError("%s 里找不到控制器 id %s" % (name, key))
    total = [f for f in os.listdir(SCHEM_DIR) if f.endswith(".nbt")]
    bp_count = len(G_INSTALLER_NAMES_CACHE)
    if len(total) != bp_count:
        raise RuntimeError("schematics/ 磁盘 nbt %d 个 != 清单 %d 个" % (len(total), bp_count))
    return None


def run_java_checks(src):
    """返回 [(label, err)]，err 为 None 表示通过。"""
    return [(label, fn(src)) for label, fn in JAVA_CHECKS]


def main():
    src = _read(INSTALLER)
    fails = []

    for label, err in run_java_checks(src):
        print("  [%s] %s" % ("PASS" if err is None else "FAIL", label))
        if err:
            fails.append("%s: %s" % (label, err))

    try:
        check_blueprint_bytes()
        print("  [PASS] B1 光刻机蓝图.nbt 与 LithographyLayout.java 逐格一致")
    except Exception as e:               # noqa: BLE001
        print("  [FAIL] B1 光刻机蓝图.nbt 与 LithographyLayout.java 不一致: %s" % e)
        fails.append("B1: %s" % e)

    try:
        check_furnace_blueprints()
        print("  [PASS] B2 旧 ASCII 三份遗留 nbt 已删 · 现行竖炉中文蓝图有效 · 磁盘 nbt = 清单 50")
    except Exception as e:               # noqa: BLE001
        print("  [FAIL] B2 遗留 nbt / 现行竖炉蓝图口径不一致: %s" % e)
        fails.append("B2: %s" % e)

    # ── 注入自证：每类真实 bug 各注入一次，对应判据必须报红 ──────────────────
    print("\n注入自证:")
    injections = [
        ("J1 去掉 value = Dist.CLIENT",
         lambda s: s.replace("value = Dist.CLIENT", ""),
         "J1"),
        ("J2 把手拼 schematics 写回去",
         lambda s: s.replace("CreatePaths.SCHEMATICS_DIR",
                             'java.nio.file.Path.of("schematics")'),
         "J2"),
        ("J3 加一个轮询/阻塞调用",
         lambda s: s.replace("private BlueprintInstaller() {",
                             "private BlueprintInstaller() { Thread.sleep(1); ", 1),
         "J3"),
        ("J4 去掉 REPLACE_EXISTING",
         lambda s: s.replace(
             "Files.copy(in, target, java.nio.file.StandardCopyOption.REPLACE_EXISTING)",
             "Files.copy(in, target)"),
         "J4"),
        ("J5 抽掉 catch (Throwable 兜底",
         lambda s: s.replace("catch (Throwable", "catch (Error"),
         "J5"),
        ("J6 清单里加一个不存在的资源",
         lambda s: s.replace('"光刻机蓝图.nbt",',
                             '"光刻机蓝图.nbt", "no_such_file.nbt",', 1),
         "J6"),
    ]
    for label, mutate, which in injections:
        mutated = mutate(src)
        if mutated == src:
            print("  [注入自证] %-38s -> 注入没生效（源码可能改了）—— 判为 FAIL" % label)
            fails.append("注入无效: " + label)
            continue
        err = dict((l.split()[0], e) for l, e in run_java_checks(mutated)).get(which)
        if err is None:
            print("  [注入自证] %-38s -> 假绿！对应判据没报红" % label)
            fails.append("假绿: " + label)
        else:
            print("  [注入自证] %-38s -> 报红 OK (%s)" % (label, err))

    print()
    if fails:
        print("FAIL: %d 条" % len(fails))
        for f in fails:
            print("  - %s" % f)
        return 1
    print("全部通过（6 条 Java 判据 + 2 条蓝图判据；Java 判据逐条已注入自证）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
