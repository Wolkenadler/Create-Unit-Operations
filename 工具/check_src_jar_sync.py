#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工程判据 B：**`src` 与交付 jar 不分叉**（assets / data 逐字节）
================================================================

判据（一句话）
--------------------------------------------------
把 `build/libs/unit_operations-<ver>.jar` 里的
`assets/unit_operations/**` 与 `data/unit_operations/**`，
和 `src/main/resources/` 下的同名文件**逐字节**比对；
任何「只在 jar 有 / 只在 src 有 / 字节不一致」都是失败。

为什么必须有这条（实测事故）
--------------------------------------------------
交付物是 **jar**，而所有模型 / 资源判据扫的是 **`src`**。
`src` 里的 `gas_valve.json` 曾是坏的（27 element 里 16 个 `faces:{}`
⇒ 整模型不加载），而 **jar 里装的是另一份**（8 element）——
**src 坏、jar 好（或反之）两边都不报**，只能靠人眼睛。
本判据把「交付物 == 源」钉死：下一次分叉会当场变红。

比对范围
--------------------------------------------------
  · jar 内：`assets/unit_operations/**` + `data/unit_operations/**`（文件，不含目录项）；
  · 源侧：`src/main/resources/{assets,data}/unit_operations/**`。
  · 逐字节比较（sha256 + 长度）。
  · **其它前缀**（`com/**`、`META-INF/**`、`logo.png` 等）不在射程 ——
    `META-INF/neoforge.mods.toml` 由 `build.gradle` 的
    `generateModMetadata`（`expand`）在构建期生成，与 src 里的模板**必然不同**，
    这类差异不由本判据负责（它们不在 assets/data 范围内）。

豁免表（**必须点名到具体路径**，不许通配符）
--------------------------------------------------
  `EXEMPT` 是 `{相对路径: 理由}`。命中的差异会被移出判红清单并单独计数，
  输出里打印「豁免了 N 条」。**禁止用通配符一网打尽** ——
  当前 assets/data 范围内没有任何构建期生成物，故本表为空。
  （若将来把范围放宽到 `META-INF/**`，须在此**逐条**登记，例如：
   `"META-INF/neoforge.mods.toml": "build.gradle generateModMetadata 展开模板生成"`。）

fail-closed（**jar 不存在 / 读不开 ⇒ exit 2，不许静默通过**）
--------------------------------------------------
  · jar 找不到 / 打不开 / 损坏 ⇒ exit 2；
  · jar 里 assets/data 条目为 0 ⇒ exit 2（选错文件了，别当"没有分叉"）；
  · `src/main/resources` 或 `assets/data/unit_operations` 不存在 ⇒ exit 2。

用法
--------------------------------------------------
    python 工具/check_src_jar_sync.py                 # 自动找 jar
    python 工具/check_src_jar_sync.py <path/to.jar>   # 指定 jar
Exit code: 0 = 一致，1 = 有分叉，2 = 脚本自身错误。
"""

import glob
import hashlib
import os
import sys
import zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_RES = os.path.join(ROOT, "src", "main", "resources")
JAR_DIR = os.path.join(ROOT, "build", "libs")
DEFAULT_JAR = os.path.join(JAR_DIR, "unit_operations-1.0.0.jar")

# 比对前缀（jar 内路径，'/' 分隔）
PREFIXES = ("assets/unit_operations/", "data/unit_operations/")

# 🔴 豁免表：{相对路径: 理由}，**逐条点名**，禁止通配符。
EXEMPT = {
    # 当前 assets/data 范围内没有构建期生成物 ⇒ 空表。
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def find_jar(argv):
    if len(argv) > 1:
        return argv[1]
    if os.path.isfile(DEFAULT_JAR):
        return DEFAULT_JAR
    cands = [p for p in glob.glob(os.path.join(JAR_DIR, "unit_operations-*.jar"))
             if not any(t in os.path.basename(p)
                        for t in ("sources", "javadoc", "dev"))]
    if len(cands) == 1:
        return cands[0]
    return None


def src_files():
    """返回 {相对路径('/'): 绝对路径}，范围 = PREFIXES。"""
    out = {}
    for prefix in PREFIXES:
        base = os.path.join(SRC_RES, *prefix.rstrip("/").split("/"))
        if not os.path.isdir(base):
            continue
        for dirpath, _dirnames, filenames in os.walk(base):
            for fn in filenames:
                path = os.path.join(dirpath, fn)
                rel = os.path.relpath(path, SRC_RES).replace("\\", "/")
                out[rel] = path
    return out


def main(argv):
    jar = find_jar(argv)
    if not jar:
        print("[错误] 找不到 jar：默认 %s 不在，且 build/libs/unit_operations-*.jar "
              "不是恰好一个。请显式给路径。" % DEFAULT_JAR)
        return 2
    if not os.path.isfile(jar):
        print("[错误] jar 不存在：%s" % jar)
        return 2
    if not os.path.isdir(SRC_RES):
        print("[错误] 找不到资源根：%s" % SRC_RES)
        return 2

    src = src_files()
    if not src:
        print("[错误] 源侧 %s 下没有 assets/data/unit_operations 文件 —— "
              "范围口径可能失效" % SRC_RES)
        return 2

    try:
        zf = zipfile.ZipFile(jar, "r")
    except (OSError, zipfile.BadZipFile) as exc:
        print("[错误] 打不开 jar：%s：%s" % (jar, exc))
        return 2

    with zf:
        jar_map = {}
        for info in zf.infolist():
            name = info.filename
            if info.is_dir():
                continue
            if not name.startswith(PREFIXES):
                continue
            jar_map[name] = sha(zf.read(name))

    if not jar_map:
        print("[错误] jar 里没有任何 assets/data/unit_operations 条目 —— "
              "选错 jar 了？(%s)" % jar)
        return 2

    only_in_jar, only_in_src, diff = [], [], []
    for name in sorted(set(jar_map) | set(src)):
        if name in jar_map and name not in src:
            only_in_jar.append(name)
        elif name in src and name not in jar_map:
            only_in_src.append(name)
        else:
            with open(src[name], "rb") as f:
                if sha(f.read()) != jar_map[name]:
                    diff.append(name)

    exempted = []
    def split_exempt(names):
        kept, ex = [], []
        for n in names:
            if n in EXEMPT:
                ex.append(n)
            else:
                kept.append(n)
        return kept, ex

    only_in_jar, e1 = split_exempt(only_in_jar)
    only_in_src, e2 = split_exempt(only_in_src)
    diff, e3 = split_exempt(diff)
    exempted = e1 + e2 + e3

    rel_jar = os.path.relpath(jar, ROOT).replace("\\", "/")
    print("src/jar 同步判据：%s  <->  %s" % (rel_jar, "src/main/resources"))
    print("  比对范围：%s（jar 内 %d 个文件，源侧 %d 个文件）"
          % (" + ".join(PREFIXES), len(jar_map), len(src)))
    print("  豁免了 %d 条" % len(exempted))
    for n in exempted:
        print("    [豁免] %s  —— %s" % (n, EXEMPT[n]))

    if only_in_jar or only_in_src or diff:
        total = len(only_in_jar) + len(only_in_src) + len(diff)
        print("")
        print("[失败] src 与 jar 分叉（共 %d 条）：" % total)
        if only_in_jar:
            print("  只在 jar 有（%d）：" % len(only_in_jar))
            for n in only_in_jar:
                print("    " + n)
        if only_in_src:
            print("  只在 src 有（%d）：" % len(only_in_src))
            for n in only_in_src:
                print("    " + n)
        if diff:
            print("  字节不一致（%d）：" % len(diff))
            for n in diff:
                print("    " + n)
        print("  ⇒ 重新构建 jar（:jar 依赖 :processResources）后再跑；"
              "若确属「注定不同」的构建期生成物，请逐条加进 EXEMPT 并写明理由。")
        return 1

    print("[通过] jar 内 assets/data/unit_operations 与 src 逐字节一致"
          "（%d 个文件，0 条分叉）。" % len(jar_map))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
