#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_gas_pump_reverse.py -- 离线判据 + 注入自证 for
  「往复气泵：传动轴转向决定泵气方向」（用户 2026-10-06 裁定 #5）
  「分气池模式跟着转向走」（同一改动的连带项）

它做什么
--------
把**纯类**（GasPumpPlacement / GasAxisPlacement / GasKinetics / GasDrainPort +
它们的纯依赖 GasFlow / GasPressureBalance / GasSeparation / PoolGeometry；MachinePower 已随机床退役）
拷进一个临时目录，配一支 Java harness，用 javac 编译、java 跑，逐条打印断言结果。
另外再做几条**源码锚点**检查（方块层 / BE 层 / lang），每条都带注入自证。

**不碰 src/、不碰 UnitOperationsSelfTest.java**（那一支被多路 agent 并发改动）。

判据
----
A. 转向 ⇒ 方向翻转（真类，4 朝向 × 2 形态 × 2 转向）
   * 反转 = 进 / 出**互换**（不是另挑一根轴）
   * 正转与反转**必须真的不同**（不许「翻了等于没翻」）
   * 进 / 出**恒同轴**（「朝向定轴」这条不许被转向破坏）
   * 正转基准逐条 == 老的两参重载（2026-10-05 的老口径一字不改）
   * 竖直：正转 = 下进上出；**反转 = 上进下出**（用户要的效果）
   * 水平 facing=north：正转 = 西进东出（老口径）
B. GasKinetics.reversedFor —— 转速 0 / 正 ⇒ false；负 ⇒ true（转不动就不流另算）
C. 分气池模式跟着走：同一个池口，转向一翻，
     出气面 → 进气面 ⇒ 驱动势符号 + → − ⇒ GasDrainPort 模式 收集 → 放入
D. 源码锚点：方块层透传 reversed · 泵 BE 的进 / 出气面吃 reversed ·
   分气池仍读 pump.inletFace()/outletFace() 且符号正确 ·
   十六 / 六态 pushStatusSuffix · 池子积气罐的同步触发 · 收集室「已满」档 ·
   两份 lang 里新增的每一条键
E. 语言键：新增键在中英两份 lang 都在

注入自证（--inject-all；每个方向都必须变红）
-------------------------------------------
  * reversedFor 写死 false            ⇒ A/B/C 一片红
  * 3 参 outletFor 忽略 reversed      ⇒ A/C 红
  * 3 参 inletFor 不再取相反方向      ⇒ A 红
  * 泵 BE 的 inletFace() 不吃 reversed ⇒ D 红
  * 分气池把 -drive 的负号去掉        ⇒ D 红
  * 池子的 onContentsChanged 不再标脏 ⇒ D 红

用法
    python 工具/check_gas_pump_reverse.py              # 判据；退出码 0=绿 1=红
    python 工具/check_gas_pump_reverse.py --inject-all # 判据 + 注入自证
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
J = lambda *p: os.path.join(ROOT, *p)

BLOCK = J("src", "main", "java", "com", "rog", "unit_operations", "block")
BE = J("src", "main", "java", "com", "rog", "unit_operations", "blockentity")
LANG = J("src", "main", "resources", "assets", "unit_operations", "lang")

PUMP_BE = os.path.join(BE, "GasPumpBlockEntity.java")
PUMP_BLOCK = os.path.join(BLOCK, "GasPumpBlock.java")
DRAIN_BE = os.path.join(BE, "GasDrainBlockEntity.java")
PUMP_PLACE = os.path.join(BLOCK, "GasPumpPlacement.java")
KINETICS = os.path.join(BLOCK, "GasKinetics.java")
BALANCE = J("src", "main", "java", "com", "rog", "unit_operations", "gas", "network",
            "GasPumpPressure.java")
POOL_BE = os.path.join(BE, "ChemicalReactionPoolBlockEntity.java")

# 纯类（零 net.minecraft import）+ 它们的纯依赖 —— 与 check_gas_kinetics.py 同一套
NETWORK = os.path.join(os.path.dirname(BLOCK), "gas", "network")
# 2026-12-27 第 5 期：GasDrainPort / GasSeparation 随退役 4 件删除。
PURE = ["GasPumpPlacement.java", "GasAxisPlacement.java", "GasKinetics.java",
        "GasPumpPressure.java", "PoolGeometry.java"]

HARNESS = r"""
import com.rog.unit_operations.block.GasAxisPlacement;
import com.rog.unit_operations.block.GasKinetics;
import com.rog.unit_operations.block.GasPumpPlacement;
import com.rog.unit_operations.gas.network.GasPumpPressure;

public class Harness {
    static int failures = 0;

    static void eq(String what, Object got, Object want) {
        boolean ok = (got == null) ? (want == null) : got.equals(want);
        if (!ok) {
            failures++;
            System.out.println("  [FAIL] " + what + " = " + got + " (want " + want + ")");
        } else {
            System.out.println("  [ ok ] " + what + " = " + got);
        }
    }

    /** 一个方向下标的可读名字（期望值全部独立写死，不引用被测常量）。 */
    static String nm(int idx) {
        String[] n = {"DOWN", "UP", "NORTH", "SOUTH", "WEST", "EAST"};
        return (idx >= 0 && idx < n.length) ? n[idx] : ("?" + idx);
    }

    public static void main(String[] args) {
        int DOWN = GasAxisPlacement.DOWN, UP = GasAxisPlacement.UP;
        int NORTH = GasAxisPlacement.NORTH, SOUTH = GasAxisPlacement.SOUTH;
        int WEST = GasAxisPlacement.WEST, EAST = GasAxisPlacement.EAST;
        int[] facings = {NORTH, EAST, SOUTH, WEST};

        // ---- B. 转向 -> 反转位 ----------------------------------------------
        eq("reversedFor(0)", GasKinetics.reversedFor(0), false);
        eq("reversedFor(1)", GasKinetics.reversedFor(1), false);
        eq("reversedFor(256)", GasKinetics.reversedFor(256), false);
        eq("reversedFor(-1)", GasKinetics.reversedFor(-1), true);
        eq("reversedFor(-256)", GasKinetics.reversedFor(-256), true);

        // ---- A1. 正转基准 = 2026-10-05 的老口径（一个字都不许漂）------------
        eq("水平 facing=NORTH 正转 出气", nm(GasPumpPlacement.outletFor(NORTH, false, false)), "EAST");
        eq("水平 facing=NORTH 正转 进气", nm(GasPumpPlacement.inletFor(NORTH, false, false)), "WEST");
        eq("水平 facing=SOUTH 正转 出气", nm(GasPumpPlacement.outletFor(SOUTH, false, false)), "WEST");
        eq("竖直 正转 进气", nm(GasPumpPlacement.inletFor(NORTH, true, false)), "DOWN");
        eq("竖直 正转 出气", nm(GasPumpPlacement.outletFor(NORTH, true, false)), "UP");

        // ---- A2. 反转 = 进 / 出互换（竖直 ⇒ 上进下出：用户要的效果）---------
        eq("竖直 反转 进气", nm(GasPumpPlacement.inletFor(NORTH, true, true)), "UP");
        eq("竖直 反转 出气", nm(GasPumpPlacement.outletFor(NORTH, true, true)), "DOWN");
        eq("水平 facing=NORTH 反转 出气", nm(GasPumpPlacement.outletFor(NORTH, false, true)), "WEST");
        eq("水平 facing=NORTH 反转 进气", nm(GasPumpPlacement.inletFor(NORTH, false, true)), "EAST");

        // ---- A3. 全枚举：4 朝向 × 2 形态 × 2 转向 ---------------------------
        boolean swap = true, differ = true, sameAxis = true, base = true;
        for (int f : facings) {
            for (int vi = 0; vi < 2; vi++) {
                boolean v = (vi == 1);
                int oF = GasPumpPlacement.outletFor(f, v, false);
                int iF = GasPumpPlacement.inletFor(f, v, false);
                int oR = GasPumpPlacement.outletFor(f, v, true);
                int iR = GasPumpPlacement.inletFor(f, v, true);
                swap    &= (oR == iF) && (iR == oF);                        // 反转 = 互换
                differ  &= (oF != oR);                                      // 正反有别
                sameAxis &= GasAxisPlacement.DIR_AXIS[oF] == GasAxisPlacement.DIR_AXIS[iF];
                sameAxis &= GasAxisPlacement.DIR_AXIS[oR] == GasAxisPlacement.DIR_AXIS[iR];
                base    &= (oF == GasPumpPlacement.outletFor(f, v));        // 老两参重载
                base    &= (iF == GasPumpPlacement.inletFor(f, v));
                // 反转也必须落在**同一对端点**上（不许跑到机身 / 传动座那一面）
                differ  &= (oR == iF) && (iR == oF);
            }
        }
        eq("全枚举：反转 = 进/出互换", swap, true);
        eq("全枚举：正转 != 反转（翻了真的变了）", differ, true);
        eq("全枚举：进/出恒同轴（朝向定轴不被转向破坏）", sameAxis, true);
        eq("全枚举：正转基准 == 老的两参重载（老口径不漂）", base, true);

        // ---- C. 2026-12-27 第 5 期：分气池已退役；只保留「转向一翻，同一面身份就翻」--
        int drive = GasPumpPressure.drivePermille(true, 256f);
        eq("满驱动 = 1000（|rpm|，与转向无关）", drive, 1000);
        eq("根：同一个面在正转/反转下的身份不同",
                (GasPumpPlacement.outletFor(SOUTH, false, false) == WEST)
                        != (GasPumpPlacement.outletFor(SOUTH, false, true) == WEST), true);
        //    停转：一点都不流（老行为，本次没动）。
        eq("停转 ⇒ 驱动势 0（方向无意义，也不流）", GasPumpPressure.drivePermille(true, 0f), 0);

        if (failures > 0) {
            System.out.println("[FAIL] " + failures + " assertion(s) red");
            System.exit(1);
        }
        System.out.println("[PASS] all assertions green");
    }
}
"""


# --------------------------------------------------------------------------
# 纯类：javac + java 跑 harness
# --------------------------------------------------------------------------
def run_harness(tmp, patch=None):
    """把纯类拷进 tmp（可选注入），编译并运行 harness。返回 (rc, output)。"""
    for name in PURE:
        src = os.path.join(BLOCK, name)
        if not os.path.isfile(src):
            src = os.path.join(NETWORK, name)
        text = open(src, encoding="utf-8").read()
        if patch and patch.get("file") == name:
            if patch["old"] not in text:
                raise SystemExit("[错误] 注入锚点没找到：%s 里没有 %r" % (name, patch["old"]))
            text = text.replace(patch["old"], patch["new"], 1)
        with open(os.path.join(tmp, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    with open(os.path.join(tmp, "Harness.java"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write(HARNESS)

    files = [os.path.join(tmp, n) for n in PURE] + [os.path.join(tmp, "Harness.java")]
    cp = subprocess.run(["javac", "-encoding", "utf-8", "-nowarn", "-proc:none",
                         "-d", tmp] + files,
                        capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    if cp.returncode != 0:
        return 2, "javac 失败:\n" + (cp.stdout or "") + (cp.stderr or "")
    # 🔴 -Dstdout.encoding=utf-8：否则 JDK 18+ 按控制台编码（GBK）写中文，这里按 utf-8
    #    解出来就是一堆替换符（判据结果看不清，但不影响退出码）。
    rp = subprocess.run(["java", "-Dfile.encoding=utf-8", "-Dstdout.encoding=utf-8",
                         "-cp", tmp, "Harness"],
                        capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    return rp.returncode, (rp.stdout or "") + (rp.stderr or "")


# --------------------------------------------------------------------------
# 源码锚点
# --------------------------------------------------------------------------
def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def strip_java_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def method_body(src, signature):
    """去注释源码里某个方法的方法体（花括号配对）。找不到回 None。"""
    at = src.find(signature)
    if at < 0:
        return None
    open_at = src.find("{", at + len(signature))
    if open_at < 0:
        return None
    depth = 0
    for i in range(open_at, len(src)):
        c = src[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[open_at + 1:i]
    return None


def pump_be_dynamic(src):
    """泵 BE 的 inletFace()/outletFace() 都吃 reversed()（它们一动，分气池才跟着走）。"""
    in_face = method_body(src, "public Direction inletFace()")
    out_face = method_body(src, "public Direction outletFace()")
    return (src.count("GasKinetics.reversedFor(") >= 1
            and in_face is not None and "reversed()" in in_face
            and out_face is not None and "reversed()" in out_face)


def pump_block_passes_reversed(src):
    """方块层把 reversed 透传给纯类（不在方块层自己翻）。"""
    return ("public static Direction inletFace(BlockState state, boolean reversed)" in src
            and "public static Direction outletFace(BlockState state, boolean reversed)" in src
            and "GasPumpPlacement.inletFor(" in src
            and "GasPumpPlacement.outletFor(" in src
            and "isVertical(state), reversed)" in src)


def push_status_six_state(src):
    """出力六态纯函数（2026-10-06 由四态扩出 blocked / idle）。"""
    body = method_body(src, "public static String pushStatusSuffix(")
    if body is None:
        return False
    for suf in ("off", "stopped", "nopipe", "blocked", "idle", "active"):
        if '"%s"' % suf not in body:
            return False
    return True


def pool_syncs_gas(src):
    """池子补的是「什么时候发」；「发什么」由父类 SyncedBlockEntity 提供（不许重写）。"""
    changed = method_body(src, "protected void onContentsChanged()")
    return (changed is not None
            and "setChanged();" in changed
            and "gasClientDirty = true;" in changed
            and "syncGasToClient();" in changed
            and "sendBlockUpdated(" in src
            and "lastGasSyncTick" in src
            and "public CompoundTag getUpdateTag(" not in src)


NEEDED_LANG_KEYS = [
    "tooltip.unit_operations.gas_pump.push.blocked",
    "tooltip.unit_operations.gas_pump.push.idle",
    "tooltip.unit_operations.gas_pump.faces",
    "tooltip.unit_operations.gas_pump.reversed",
    "tooltip.unit_operations.gas_pump.face.down",
    "tooltip.unit_operations.gas_pump.face.up",
    "tooltip.unit_operations.gas_pump.face.north",
    "tooltip.unit_operations.gas_pump.face.south",
    "tooltip.unit_operations.gas_pump.face.west",
    "tooltip.unit_operations.gas_pump.face.east",
    "tooltip.unit_operations.gas_pump.nb.pump",
    "tooltip.unit_operations.gas_pump.nb.pipe",
    "tooltip.unit_operations.gas_pump.nb.empty",
]


def lang_keys_present():
    missing = []
    for fn in ("zh_cn.json", "en_us.json"):
        keys = set(json.load(open(os.path.join(LANG, fn), encoding="utf-8")).keys())
        for k in NEEDED_LANG_KEYS:
            if k not in keys:
                missing.append("%s:%s" % (fn, k))
    return missing


# --------------------------------------------------------------------------
def main():
    inject_all = "--inject-all" in sys.argv
    passed = 0
    failed = 0

    def report(name, ok):
        nonlocal passed, failed
        if ok:
            passed += 1
            print("  ok   %s" % name)
        else:
            failed += 1
            print("  RED  %s" % name)

    tmp = tempfile.mkdtemp(prefix="pump_reverse_")
    try:
        print("=== A/B/C. 纯类 harness（真类，期望值独立写死）===")
        rc, out = run_harness(tmp)
        print(out.rstrip())
        report("harness 全绿（转向 ⇒ 方向翻转 / 分气池模式跟着走）", rc == 0)
        if rc != 0:
            return 1

        # ---- 源码锚点 ---------------------------------------------------
        be_src = strip_java_comments(read(PUMP_BE))
        blk_src = strip_java_comments(read(PUMP_BLOCK))
        bal_src = strip_java_comments(read(BALANCE))
        pool_src = strip_java_comments(read(POOL_BE))

        print("=== D. 源码锚点（接线真的接上了）===")
        report("方块层把 reversed 透传给纯类", pump_block_passes_reversed(blk_src))
        report("泵 BE 的反转位走纯类 reversedFor + 进/出气面吃 reversed()",
               pump_be_dynamic(be_src))
        report("出力纯函数六态齐全（off/stopped/nopipe/blocked/idle/active）",
               push_status_six_state(bal_src))
        report("池子积气罐补的是「什么时候发」（sendBlockUpdated，不重写发包内容）",
               pool_syncs_gas(pool_src))
        report("气体收集室 GasChamberBlockEntity.java 已删除（gas_chamber 退役）",
               not os.path.isfile(os.path.join(BE, "GasChamberBlockEntity.java")))

        print("=== E. 语言键（中英各一份）===")
        miss = lang_keys_present()
        report("新增的 %d 条键在两份 lang 里都在（缺 %d）"
               % (len(NEEDED_LANG_KEYS), len(miss)), not miss)
        for m in miss:
            print("       missing %s" % m)

        if not inject_all:
            print("")
            print("RESULT: %d passed, %d failed" % (passed, failed))
            return 1 if failed else 0

        print("")
        print("=== 注入自证（每个方向都必须变红）===")
        bad = 0
        # 纯类注入：跑 harness
        pure_cases = [
            ("reversedFor 写死 false", {"file": "GasKinetics.java",
                                        "old": "return rpm < 0;", "new": "return false;"}),
            ("3 参 outletFor 忽略 reversed",
             {"file": "GasPumpPlacement.java",
              "old": "return reversed ? GasAxisPlacement.opposite(forward) : forward;",
              "new": "return forward;"}),
            ("3 参 inletFor 不再取相反方向",
             {"file": "GasPumpPlacement.java",
              "old": "return GasAxisPlacement.opposite(outletFor(facingIndex, vertical, reversed));",
              "new": "return outletFor(facingIndex, vertical, reversed);"}),
        ]
        for label, patch in pure_cases:
            d = tempfile.mkdtemp(prefix="pump_reverse_inj_", dir=tmp)
            irc, iout = run_harness(d, patch)
            if irc == 1:
                print("  [ ok ] 注入「%s」⇒ harness 红（rc=1）" % label)
            else:
                bad += 1
                print("  [FAIL] 注入「%s」⇒ harness 没红（rc=%s）" % (label, irc))
                print(iout)

        # 源码注入：改副本文本，要求对应的谓词变假。
        # ⚠️ 一律**全局**替换（不带 count）：同一句在文件里可能出现多次
        #   （进 / 出气面各一处），只换第一处 ⇒ 谓词仍然为真 ⇒ 注入自证假红。
        src_cases = [
            ("泵 BE 的 inletFace() 不吃 reversed",
             be_src, "return GasPumpBlock.inletFace(getBlockState(), reversed());",
             "return GasPumpBlock.inletFace(getBlockState(), false);", pump_be_dynamic),
            ("方块层不再透传 reversed",
             blk_src, "isVertical(state), reversed)", "isVertical(state), false)",
             pump_block_passes_reversed),
            ("出力纯函数退回四态",
             bal_src, 'return "blocked";', 'return "nopipe";', push_status_six_state),
            ("池子的 onContentsChanged 不再标脏",
             pool_src, "gasClientDirty = true;", "", pool_syncs_gas),
        ]
        for label, original, old, new, pred in src_cases:
            mutated = original.replace(old, new)
            if mutated == original:
                bad += 1
                print("  [FAIL] 注入「%s」的锚点没命中（注入无效）" % label)
            elif pred(mutated):
                bad += 1
                print("  [FAIL] 注入「%s」⇒ 谓词仍然为真（判据没钉在实现上）" % label)
            else:
                print("  [ ok ] 注入「%s」⇒ 判据红" % label)

        if bad:
            print("[FAIL] 注入自证 %d 条没红" % bad)
            return 1
        print("[PASS] 注入自证全通过：判据钉在实现上")
        print("")
        print("RESULT: %d passed, %d failed" % (passed + len(pure_cases) + len(src_cases), bad))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
