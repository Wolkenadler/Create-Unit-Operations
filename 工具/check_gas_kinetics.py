#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_gas_kinetics.py -- 离线判据 + 注入自证（2026-12-27 换皮重写）

覆盖：
  * GasKinetics（保留项：INDICATOR_BLOCK_LIGHT / STRESS_IMPACT / litFor /
    lampBlockLight / reversedFor）
  * GasPumpPressure（Create 泵压公式：|speed| / 关手轮或停转 0 / 两面 inbound
    outward 槽 / 限速 max(1,p/2) / 端点分压 |speed|/max(1,n-1) / 出力六态）
  * GasFlowRules（均分 share / 无泵不流动 / 开放端只放散不吸）
  * GasFlowCollision / GasParcel（碰撞判据 / 整段搬运保 comp）

把纯类拷进临时目录，配 Java harness 用 javac 编译、java 跑。
用法： python 工具/check_gas_kinetics.py [--selftest]
"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
BLOCK = os.path.join(JAVA, "block")
NETWORK = os.path.join(JAVA, "gas", "network")

# (file name -> dir)
PURE = [
    ("GasKinetics.java", BLOCK),
    ("GasMixture.java", BLOCK),
    ("PoolGeometry.java", BLOCK),
    ("GasPumpPressure.java", NETWORK),
    ("GasFlowRules.java", NETWORK),
    ("GasFlowCollision.java", NETWORK),
    ("GasParcel.java", NETWORK),
]

HARNESS = r"""
import com.rog.unit_operations.block.GasKinetics;
import com.rog.unit_operations.gas.network.GasFlowCollision;
import com.rog.unit_operations.gas.network.GasFlowRules;
import com.rog.unit_operations.gas.network.GasParcel;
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

    public static void main(String[] args) {
        // ---- GasKinetics 保留项 ----
        eq("INDICATOR_BLOCK_LIGHT", GasKinetics.INDICATOR_BLOCK_LIGHT, 7);
        eq("STRESS_IMPACT", GasKinetics.STRESS_IMPACT, 16.0F);
        eq("litFor(0)", GasKinetics.litFor(0), false);
        eq("litFor(1)", GasKinetics.litFor(1), true);
        eq("litFor(-1)", GasKinetics.litFor(-1), true);
        eq("lampBlockLight(0)", GasKinetics.lampBlockLight(0), 0);
        eq("lampBlockLight(1)", GasKinetics.lampBlockLight(1), 7);
        eq("lampBlockLight(true)", GasKinetics.lampBlockLight(true), 7);
        eq("lampBlockLight(false)", GasKinetics.lampBlockLight(false), 0);
        eq("reversedFor(0)", GasKinetics.reversedFor(0), false);
        eq("reversedFor(1)", GasKinetics.reversedFor(1), false);
        eq("reversedFor(-1)", GasKinetics.reversedFor(-1), true);

        // ---- GasPumpPressure：Create 泵压 ----
        eq("shouldPump(true)", GasPumpPressure.shouldPump(true), true);
        eq("shouldPump(false)", GasPumpPressure.shouldPump(false), false);
        eq("pumpPressure open 64", GasPumpPressure.pumpPressure(true, 64f), 64f);
        eq("pumpPressure closed", GasPumpPressure.pumpPressure(false, 64f), 0f);
        eq("pumpPressure stopped", GasPumpPressure.pumpPressure(true, 0f), 0f);
        eq("pumpPressure rounds to 0", GasPumpPressure.pumpPressure(true, 0.4f), 0f);
        eq("pumpPressure abs", GasPumpPressure.pumpPressure(true, -32f), 32f);
        eq("inlet inbound", GasPumpPressure.inboundPressureOnFace(true, 32f, true), 32f);
        eq("inlet outward", GasPumpPressure.outwardPressureOnFace(true, 32f, true), 0f);
        eq("outlet inbound", GasPumpPressure.inboundPressureOnFace(true, 32f, false), 0f);
        eq("outlet outward", GasPumpPressure.outwardPressureOnFace(true, 32f, false), 32f);
        eq("transferSpeed(32)", GasPumpPressure.transferSpeed(32f), 16);
        eq("transferSpeed(64)", GasPumpPressure.transferSpeed(64f), 32);
        eq("transferSpeed(16)", GasPumpPressure.transferSpeed(16f), 8);
        eq("transferSpeed(4)", GasPumpPressure.transferSpeed(4f), 2);
        eq("transferSpeed(3)", GasPumpPressure.transferSpeed(3f), 1);
        eq("transferSpeed(1)", GasPumpPressure.transferSpeed(1f), 1);
        eq("endpointShare(64,3)", GasPumpPressure.endpointShare(64f, 3), 32f);
        eq("endpointShare(64,2)", GasPumpPressure.endpointShare(64f, 2), 64f);
        eq("endpointShare(64,1)", GasPumpPressure.endpointShare(64f, 1), 64f);
        eq("endpointShare(0,3)", GasPumpPressure.endpointShare(0f, 3), 0f);
        eq("drivePermille closed", GasPumpPressure.drivePermille(false, 256f), 0);
        eq("drivePermille stopped", GasPumpPressure.drivePermille(true, 0f), 0);
        eq("drivePermille 128", GasPumpPressure.drivePermille(true, 128f), 500);
        eq("drivePermille 256", GasPumpPressure.drivePermille(true, 256f), 1000);
        eq("drivePermille 4096", GasPumpPressure.drivePermille(true, 4096f), 1000);
        eq("pushStatusSuffix off",
                GasPumpPressure.pushStatusSuffix(false, true, true, true, true), "off");
        eq("pushStatusSuffix stopped",
                GasPumpPressure.pushStatusSuffix(true, false, true, true, true), "stopped");
        eq("pushStatusSuffix nopipe",
                GasPumpPressure.pushStatusSuffix(true, true, true, false, false), "nopipe");
        eq("pushStatusSuffix blocked",
                GasPumpPressure.pushStatusSuffix(true, true, true, true, false), "blocked");
        eq("pushStatusSuffix idle",
                GasPumpPressure.pushStatusSuffix(true, true, false, true, true), "idle");
        eq("pushStatusSuffix active",
                GasPumpPressure.pushStatusSuffix(true, true, true, true, true), "active");

        // ---- GasFlowRules ----
        eq("CYCLES_PER_TICK", GasFlowRules.CYCLES_PER_TICK, 16);
        eq("share(10,3,0)", GasFlowRules.share(10, 3, 0), 4);
        eq("share(10,3,1)", GasFlowRules.share(10, 3, 1), 3);
        eq("share(10,3,2)", GasFlowRules.share(10, 3, 2), 3);
        eq("share(7,0,0)", GasFlowRules.share(7, 0, 0), 0);
        eq("share(7,2,2)", GasFlowRules.share(7, 2, 2), 0);
        eq("canStartFlow(false)", GasFlowRules.canStartFlow(false), false);
        eq("canStartFlow(true)", GasFlowRules.canStartFlow(true), true);
        eq("openEndFill", GasFlowRules.openEndFill(250), 250);
        eq("openEndDrain", GasFlowRules.openEndDrain(250), 0);
        eq("openEndIsEndpoint", GasFlowRules.openEndIsEndpoint(), true);
        eq("FlowRules.transferSpeed(32)", GasFlowRules.transferSpeed(32f), 16);

        // ---- GasFlowCollision / GasParcel ----
        eq("collides different comp", GasFlowCollision.collides(false, false, false), true);
        eq("collides same", GasFlowCollision.collides(false, false, true), false);
        eq("collides empty", GasFlowCollision.collides(true, false, false), false);
        eq("clearsFlows", GasFlowCollision.clearsFlows(), true);
        GasParcel air = new GasParcel("unit_operations:mixed_gas",
                "nitrogen=780;oxygen=210;argon=9;carbon_dioxide=1", 4000);
        eq("parcel slice amount", air.copyWithAmount(250).amount(), 250);
        eq("parcel slice comp kept",
                air.copyWithAmount(16).composition(), air.composition());
        eq("parcel same", air.isSameFluidSameComponents(air.copyWithAmount(1)), true);
        eq("parcel diff comp", air.isSameFluidSameComponents(
                new GasParcel("unit_operations:mixed_gas", "nitrogen=500;hydrogen=500", 1)), false);

        if (failures > 0) {
            System.out.println("[FAIL] " + failures + " assertion(s) red");
            System.exit(1);
        }
        System.out.println("[PASS] all assertions green");
    }
}
"""


def run_case(tmp, patch=None):
    for name, src_dir in PURE:
        src = os.path.join(src_dir, name)
        dst = os.path.join(tmp, name)
        text = open(src, encoding="utf-8").read()
        if patch and name == patch["file"]:
            if patch["old"] not in text:
                raise SystemExit("[错误] 注入锚点没找到：%s 里没有 %r" % (name, patch["old"]))
            text = text.replace(patch["old"], patch["new"], 1)
        open(dst, "w", encoding="utf-8", newline="\n").write(text)
    open(os.path.join(tmp, "Harness.java"), "w", encoding="utf-8", newline="\n").write(HARNESS)

    files = [os.path.join(tmp, n) for n, _ in PURE] + [os.path.join(tmp, "Harness.java")]
    cp = subprocess.run(["javac", "-encoding", "utf-8", "-nowarn", "-proc:none", "-d", tmp] + files,
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if cp.returncode != 0:
        return 2, "javac 失败:\n" + (cp.stdout or "") + (cp.stderr or "")
    rp = subprocess.run(["java", "-Dfile.encoding=utf-8", "-Dstdout.encoding=utf-8",
                         "-cp", tmp, "Harness"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return rp.returncode, (rp.stdout or "") + (rp.stderr or "")


def main():
    selftest = "--selftest" in sys.argv
    tmp = tempfile.mkdtemp(prefix="gas_kinetics_")
    try:
        rc, out = run_case(tmp)
        print("=== 判据 ===")
        print(out.rstrip())
        if rc != 0:
            print("[FAIL] 判据不绿（rc=%d）" % rc)
            return 1
        if not selftest:
            return 0

        print()
        print("=== 注入自证（每个方向都必须变红）===")
        bad = 0
        cases = [
            ("litFor 恒 true", {"file": "GasKinetics.java",
                                "old": "return rpm != 0;", "new": "return true;"}),
            ("INDICATOR_BLOCK_LIGHT 改成 15", {"file": "GasKinetics.java",
                                               "old": "public static final int INDICATOR_BLOCK_LIGHT = 7;",
                                               "new": "public static final int INDICATOR_BLOCK_LIGHT = 15;"}),
            ("transferSpeed 去掉 max(1,.)", {"file": "GasPumpPressure.java",
                                             "old": "return (int) Math.max(1.0F, pressure / 2.0F);",
                                             "new": "return (int) (pressure / 4.0F);"}),
            ("pumpPressure 摘掉手轮闸", {"file": "GasPumpPressure.java",
                                         "old": "if (!open || Math.round(speed) == 0) {",
                                         "new": "if (Math.round(speed) == 0) {"}),
            ("openEndDrain 改成能吸", {"file": "GasFlowRules.java",
                                       "old": "public static int openEndDrain(int requested) {\n        return 0;\n    }",
                                       "new": "public static int openEndDrain(int requested) {\n        return Math.max(0, requested);\n    }"}),
        ]
        for label, patch in cases:
            d = tempfile.mkdtemp(prefix="gas_kinetics_inj_", dir=tmp)
            irc, iout = run_case(d, patch)
            if irc == 1:
                print("  [ ok ] 注入「%s」⇒ harness 红（rc=1）" % label)
            else:
                bad += 1
                print("  [FAIL] 注入「%s」⇒ harness 没红（rc=%s）" % (label, irc))
                print(iout)
        if bad:
            print("[FAIL] 注入自证 %d/%d 没红" % (bad, len(cases)))
            return 1
        print("[PASS] 注入自证 %d/%d：判据钉在实现上" % (len(cases), len(cases)))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
