#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_gas_venting.py -- static judge（2026-12-27 换皮重写）

  V1 (#10)  gas_pipe 含水不被水冲走（SimpleWaterloggedBlock + WATERLOGGED），
            且碰撞 / 形状一行没动（不覆写 getShape / getCollisionShape）。
  V2 (#11)  换皮后开放端 = GasFlowSource.OpenEnd 端点（只放散不吸）：
            GasPropagator.isOpenEnd 调 GasVenting.openEndDrains；
            OpenEnd.provideHandler 交 VENT_SINK（fill 全接 = 放散）、
            provideFluid 返空（不吸大气）；管道 BE 无库存（无旧 step/ventOpenEnd）。
  V3 (#12)  2026-12-27 第 5 期：gas_port 已退役 ⇒ GasPortBlockEntity.java 已删除，
            GasVenting 不再有 unconnectedPortDrains（旧“顶面放空”判据随接口删除）。
  V4        GasVenting 是唯一真值点：代数不变；openEndDrains 只被 GasPropagator 调。
  V5        封口臂不是开放端但真末端是：管道 CAP_DIR 表达死端管口；
            GasPropagator.isOpenEnd 按「唯一连接对端是装置还是管子」用 GasVenting 判，
            分类只从 GasConnection.isGasPipe 问。

用法： python 工具/check_gas_venting.py [--selftest]
退出码：0 全绿 / 1 有红 / 2 fail-closed
"""
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
BLOCK_DIR = os.path.join(PKG, "block")
BE_DIR = os.path.join(PKG, "blockentity")
NET_DIR = os.path.join(PKG, "gas", "network")

PIPE_BLK = os.path.join(BLOCK_DIR, "GasPipeBlock.java")
PIPE_BE = os.path.join(BE_DIR, "GasPipeBlockEntity.java")
VENTING = os.path.join(BLOCK_DIR, "GasVenting.java")
CONNECTION = os.path.join(BLOCK_DIR, "GasConnection.java")
PROPAGATOR = os.path.join(NET_DIR, "GasPropagator.java")
FLOW_SOURCE = os.path.join(NET_DIR, "GasFlowSource.java")
FLOW_RULES = os.path.join(NET_DIR, "GasFlowRules.java")
JAVA_ROOT = os.path.join(ROOT, "src", "main", "java")

CALL_SITES = {
    "GasPropagator": "openEndDrains(",
}


class FailClosed(Exception):
    pass


def read(path):
    if not os.path.isfile(path):
        raise FailClosed("missing source: %s" % path)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def method_body(src, signature):
    at = src.find(signature)
    if at < 0:
        raise FailClosed("cannot locate %r (fail-closed)" % signature)
    open_brace = src.find("{", at + len(signature))
    if open_brace < 0:
        raise FailClosed("no body for %r" % signature)
    depth = 0
    for i in range(open_brace, len(src)):
        c = src[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[open_brace + 1:i]
    raise FailClosed("unbalanced braces after %r" % signature)


def v1(pipe):
    c = strip_comments(pipe)
    problems = []
    impl = re.search(r"\bclass\s+GasPipeBlock\b[^{]*?\bimplements\b([^{]*)\{", c)
    if impl is None or "SimpleWaterloggedBlock" not in impl.group(1):
        problems.append("class does not implement SimpleWaterloggedBlock")
    if "BlockStateProperties.WATERLOGGED" not in c:
        problems.append("no WATERLOGGED property bound to the vanilla singleton")
    if "WATERLOGGED" not in method_body(
            c, "protected void createBlockStateDefinition(StateDefinition.Builder"):
        problems.append("createBlockStateDefinition does not register WATERLOGGED")
    if "WATERLOGGED, false" not in method_body(
            c, "public GasPipeBlock(BlockBehaviour.Properties"):
        problems.append("registerDefaultState does not default WATERLOGGED=false")
    if "Fluids.WATER.getSource(false)" not in method_body(
            c, "protected FluidState getFluidState(BlockState state)"):
        problems.append("getFluidState does not hand out the water source")
    shape = method_body(c, "protected BlockState updateShape(BlockState state,"
                           " Direction dir, BlockState neighborState,")
    if "Fluids.WATER.getTickDelay(level)" not in shape:
        problems.append("updateShape does not schedule the water tick")
    for face in ("getShape(", "getCollisionShape(", "VoxelShape"):
        if face in c:
            problems.append("collision/shape was touched (%s present)" % face)
    return (not problems), ("; ".join(problems) if problems
                            else "waterlogged wired, shape/collision untouched")


def v2(propagator, flow_source, flow_rules, pipe_be):
    cp = strip_comments(propagator)
    fs = strip_comments(flow_source)
    fr = strip_comments(flow_rules)
    be = strip_comments(pipe_be)
    problems = []
    is_open = method_body(cp, "public static boolean isOpenEnd(")
    if "GasVenting.openEndDrains(" not in is_open:
        problems.append("GasPropagator.isOpenEnd does not call GasVenting.openEndDrains")
    if "GasTransportBlock" not in is_open or "GasHandlers.get(" not in is_open:
        problems.append("isOpenEnd does not exempt transport / GAS_HANDLER endpoints")
    if "class OpenEnd" not in fs:
        problems.append("GasFlowSource.OpenEnd is gone")
    open_end = method_body(fs, "public static final class OpenEnd")
    if "isEndpoint()" not in open_end:
        problems.append("OpenEnd is not an endpoint")
    if "return FluidStack.EMPTY;" not in open_end:
        problems.append("OpenEnd.provideFluid does not refuse to suck atmosphere")
    sink_fill = method_body(fs, "public int fill(FluidStack resource, FluidAction action)")
    if "GasFlowRules.openEndFill(" not in sink_fill:
        problems.append("VENT_SINK fill does not accept (vent) via GasFlowRules.openEndFill")
    if "public static int openEndFill(int offered)" not in fr \
            or "public static int openEndDrain(int requested)" not in fr:
        problems.append("GasFlowRules open-end rules missing")
    if "private void step()" in be or "ventOpenEnd(" in be:
        problems.append("GasPipeBlockEntity still has old buffer-vent step()/ventOpenEnd")
    if "GasTransportState" not in be:
        problems.append("GasPipeBlockEntity is not the stateless transport state holder")
    if "getTicker(" in be:
        problems.append("the BE mounts its own ticker (must stay on the block layer)")
    return (not problems), ("; ".join(problems) if problems
                            else "open-end = OpenEnd endpoint (vent only), no per-tick buffer leak")


def v3(venting, index):
    """2026-12-27 第 5 期：gas_port 退役 ⇒ GasPortBlockEntity 文件 / 判据全删。"""
    problems = []
    if os.path.isfile(os.path.join(BE_DIR, "GasPortBlockEntity.java")):
        problems.append("GasPortBlockEntity.java still exists (gas_port must be retired)")
    if "unconnectedPortDrains" in strip_comments(venting):
        problems.append("GasVenting still defines unconnectedPortDrains (retired with gas_port)")
    stray = [name for name, text in index.items()
             if name != "GasVenting" and "unconnectedPortDrains(" in strip_comments(text)]
    if stray:
        problems.append("unconnectedPortDrains call sites remain: %s" % sorted(stray))
    return (not problems), ("; ".join(problems) if problems
                            else "gas_port retired: no unconnectedPortDrains / no GasPortBlockEntity")


def v4(venting, index):
    c = strip_comments(venting)
    problems = []
    if "hasAirFacingArm && !isCapArm(" not in c:
        problems.append("openEndDrains algebra changed")
    if "hasAirFacingArm && movableArmCount == 1 && deviceArmCount == 1" not in c:
        problems.append("isCapArm algebra changed")
    for cls, needle in CALL_SITES.items():
        hits = []
        for name, text in index.items():
            if name == "GasVenting":
                continue
            if needle in strip_comments(text):
                hits.append(name)
        if hits != [cls]:
            problems.append("%s call sites = %s (expected exactly [%s])"
                            % (needle, sorted(hits), cls))
    return (not problems), ("; ".join(problems) if problems
                            else "algebra intact; each predicate has exactly one caller")


def v5(pipe, propagator, connection, venting):
    cpipe = strip_comments(pipe)
    cp = strip_comments(propagator)
    cc = strip_comments(connection)
    cvent = strip_comments(venting)
    problems = []
    if "deadEndCapDirection(" not in cpipe or "CAP_DIR" not in cpipe:
        problems.append("GasPipeBlock no longer records the dead-end mouth in CAP_DIR")
    if "capDirFor(refreshed, only)" not in cpipe:
        problems.append("GasPipeBlock.capDirFor missing")
    if "state.getValue(GasPipeBlock.CAP_DIR) == GasPipeBlock.CapSide.of(side)" not in cp:
        problems.append("GasPropagator.isOpenEnd no longer reads CAP_DIR for the cap face")
    if "GasVenting.openEndDrains(true, 1, device ? 1 : 0)" not in cp:
        problems.append("isOpenEnd does not distinguish device cap arm vs pipe true end")
    if "GasConnection.isGasPipe(onlyState)" not in cp:
        problems.append("pipe/device classification is not asked of GasConnection")
    if "public static boolean isGasPipe(BlockState" not in cc:
        problems.append("GasConnection.isGasPipe(BlockState) is gone")
    if "movableArmCount == 1" not in cvent or "deviceArmCount == 1" not in cvent:
        problems.append("GasVenting.isCapArm lost the device dimension")
    return (not problems), ("; ".join(problems) if problems
                            else "cap arm sealed for devices, drained for pipes;"
                                 " CAP_DIR + GasConnection kind")


def build_index():
    idx = {}
    dev = os.sep + "dev" + os.sep
    for dirpath, _dirs, files in os.walk(JAVA_ROOT):
        if dev in (dirpath + os.sep):
            continue
        for fn in files:
            if not fn.endswith(".java"):
                continue
            with open(os.path.join(dirpath, fn), "r", encoding="utf-8") as f:
                idx[fn[:-5]] = f.read()
    return idx


def judge(overrides=None):
    overrides = overrides or {}
    texts = {
        "GasPipeBlock": read(PIPE_BLK),
        "GasPipeBlockEntity": read(PIPE_BE),
        "GasVenting": read(VENTING),
        "GasConnection": read(CONNECTION),
        "GasPropagator": read(PROPAGATOR),
        "GasFlowSource": read(FLOW_SOURCE),
        "GasFlowRules": read(FLOW_RULES),
    }
    texts.update(overrides)
    for need in ("GasPipeBlock", "GasPipeBlockEntity",
                 "GasVenting", "GasConnection", "GasPropagator",
                 "GasFlowSource", "GasFlowRules"):
        if need not in texts:
            raise FailClosed("target class %s not found" % need)
    idx = build_index()
    idx.update(overrides)
    results = [
        ("V1",) + v1(texts["GasPipeBlock"]),
        ("V2",) + v2(texts["GasPropagator"], texts["GasFlowSource"],
                     texts["GasFlowRules"], texts["GasPipeBlockEntity"]),
        ("V3",) + v3(texts["GasVenting"], idx),
        ("V4",) + v4(texts["GasVenting"], idx),
        ("V5",) + v5(texts["GasPipeBlock"], texts["GasPropagator"],
                     texts["GasConnection"], texts["GasVenting"]),
    ]
    return results


def main():
    selftest = "--selftest" in sys.argv or "--inject-all" in sys.argv
    try:
        results = judge()
    except FailClosed as e:
        print("FAIL-CLOSED: %s" % e)
        return 2
    failed = 0
    for tag, ok, detail in results:
        print("  %-3s %s  %s" % ("ok" if ok else "RED", tag, detail))
        if not ok:
            failed += 1
    if failed:
        print("RESULT: %d red" % failed)
        return 1
    if selftest:
        print()
        print("=== 注入自证 ===")
        base = {
            "GasPipeBlock": read(PIPE_BLK),
            "GasPropagator": read(PROPAGATOR),
                "GasVenting": read(VENTING),
            "GasFlowSource": read(FLOW_SOURCE),
        }
        cases = [
            ("V1 去掉 SimpleWaterloggedBlock",
             {"GasPipeBlock": base["GasPipeBlock"].replace("SimpleWaterloggedBlock", "Object")}, "V1"),
            ("V2 去掉 openEndDrains 调用",
             {"GasPropagator": base["GasPropagator"].replace(
                 "GasVenting.openEndDrains(true, 1, device ? 1 : 0)", "true")}, "V2"),
            ("V3 把已删的 unconnectedPortDrains 抄回 GasVenting",
             {"GasVenting": base["GasVenting"] + "\nclass _Inj { boolean z = unconnectedPortDrains(true, 1); }\n"}, "V3"),
            ("V4 代数改动",
             {"GasVenting": base["GasVenting"].replace(
                 "hasAirFacingArm && movableArmCount == 1 && deviceArmCount == 1",
                 "hasAirFacingArm && movableArmCount == 1")}, "V4"),
            ("V5 isOpenEnd 不再读 CAP_DIR",
             {"GasPropagator": base["GasPropagator"].replace(
                 "GasPipeBlock.CAP_DIR", "GasPipeBlock.CAP_UP")}, "V5"),
        ]
        bad = 0
        for label, over, expect in cases:
            rs = {tag: ok for tag, ok, _ in judge(over)}
            if not rs[expect]:
                print("  [ ok ] 注入「%s」⇒ %s 红" % (label, expect))
            else:
                bad += 1
                print("  [FAIL] 注入「%s」⇒ %s 没红" % (label, expect))
        if bad:
            print("[FAIL] 注入自证 %d 条没红" % bad)
            return 1
        print("[PASS] 注入自证 %d/%d" % (len(cases), len(cases)))
    print("RESULT: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
