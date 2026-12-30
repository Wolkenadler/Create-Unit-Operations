#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_gas_pump_faces.py -- 气泵两面接口判据（2026-12-27 换皮重写）

旧版判的是「泵 BE 在六面中的两面登记 GAS_HANDLER（GasPumpPorts 纯类）」；
换皮后泵是**输运件**（GasTransportBlock + GasTransportState）：
  A. GasPumpBlock 实现 GasTransportBlock；canHaveFlowToward 只认 inletFace /
     outletFace（由 GasPumpPlacement 定；含 REVERSED）；
  B. ModGasPump 不再登记 GAS_HANDLER / 不再有 STRUCTURAL_PORT；
  C. UnitOperations 仍挂 ModGasPump::registerCapabilities（空操作保留）；
  D. GasPumpBlockEntity 实现 GasTransportState.Holder + 端点搜索分压；
  E. 模型插座面仍只有西 / 东两面（in.* -> west / out.* -> east；drive.* 在南面不是口）。

用法： python 工具/check_gas_pump_faces.py [--inject-all]
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)
PKG = J("src", "main", "java", "com", "rog", "unit_operations")
PUMP_BLK = os.path.join(PKG, "block", "GasPumpBlock.java")
PUMP_BE = os.path.join(PKG, "blockentity", "GasPumpBlockEntity.java")
MOD_PUMP = os.path.join(PKG, "bootstrap", "ModGasPump.java")
MAIN = os.path.join(PKG, "UnitOperations.java")
MODEL = J("src", "main", "resources", "assets", "unit_operations", "models", "block", "gas_pump.json")

passed = 0
failed = 0


def report(name, ok):
    global passed, failed
    if ok:
        passed += 1
        print("  ok   %s" % name)
    else:
        failed += 1
        print("  RED  %s" % name)


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_java_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def pump_transport_ok(blk):
    return ("GasTransportBlock" in blk
            and "public boolean canHaveFlowToward(" in blk
            and "inletFace(state, rev)" in blk
            and "outletFace(state, rev)" in blk
            and "GasPumpPlacement.inletFor(" in blk
            and "GasPumpPlacement.outletFor(" in blk
            and "GasPumpPorts" not in blk)


def mod_no_handler(mod):
    return ("GasHandlers" not in mod and "GAS_HANDLER" not in mod
            and "STRUCTURAL_PORT" not in mod and "GasPumpPorts" not in mod)


def main_hooks(main):
    return "ModGasPump::registerCapabilities" in main


def be_transport_ok(be):
    return ("GasTransportState.Holder" in be
            and "GasTransportState transport" in be
            and "distributePressureTo(" in be
            and "applyPumpPressure(" in be
            and "GasPumpPressure.pumpPressure(" in be)


def model_socket_faces(model):
    faces = set()
    for e in model.get("elements", []):
        n = e.get("name", "")
        if n.startswith("in."):
            faces.add("west")
        elif n.startswith("out."):
            faces.add("east")
    return faces


def model_drive_faces(model):
    return {e.get("name") for e in model.get("elements", [])
            if e.get("name", "").startswith("drive.")}


def main():
    inject_all = "--inject-all" in sys.argv
    blk = strip_java_comments(read(PUMP_BLK))
    mod = strip_java_comments(read(MOD_PUMP))
    main_src = strip_java_comments(read(MAIN))
    be = strip_java_comments(read(PUMP_BE))

    print("=== A. 泵 = 输运件（GasTransportBlock：只有进 / 出气两面可流）===")
    report("GasPumpBlock implements GasTransportBlock + canHaveFlowToward(inlet/outlet)",
           pump_transport_ok(blk))
    if inject_all:
        report("injection 'drop GasTransportBlock' -> RED",
               not pump_transport_ok(blk.replace("GasTransportBlock", "Object")))
        report("injection 'six-face flow' -> RED",
               not pump_transport_ok(blk.replace(
                   "return side == inletFace(state, rev) || side == outletFace(state, rev);",
                   "return true;")))

    print("=== B. ModGasPump 不交 GAS_HANDLER / 无结构口 ===")
    report("no GAS_HANDLER / STRUCTURAL_PORT / GasPumpPorts in ModGasPump",
           mod_no_handler(mod))
    if inject_all:
        report("injection 'register GAS_HANDLER back' -> RED",
               not mod_no_handler(mod + "\nvoid z(){ event.registerBlockEntity("
                                        "GasHandlers.GAS_HANDLER, GAS_PUMP_BE.get(), (be,s)->null); }"))

    print("=== C. UnitOperations 仍挂 listener（保留注册入口）===")
    report("UnitOperations has ModGasPump::registerCapabilities", main_hooks(main_src))
    if inject_all:
        report("injection 'drop listener' -> RED",
               not main_hooks(main_src.replace("ModGasPump::registerCapabilities",
                                               "ModGasPump::nope", 1)))

    print("=== D. 泵 BE = GasTransportState.Holder + 端点搜索分压 ===")
    report("BE holds GasTransportState + distributePressureTo + applyPumpPressure", be_transport_ok(be))
    if inject_all:
        report("injection 'drop distributePressureTo' -> RED",
               not be_transport_ok(be.replace("distributePressureTo(", "distributeX(")))

    print("=== E. 模型插座面 == 西 / 东（drive 南面不是口）===")
    try:
        model = json.load(open(MODEL, encoding="utf-8"))
        socks = model_socket_faces(model)
        drives = model_drive_faces(model)
        report("model sockets == west/east (%s)" % sorted(socks), socks == {"west", "east"})
        report("drive face exists in model and is not a socket",
               bool(drives) and "south" not in socks)
    except Exception as ex:
        report("model parse (%s)" % ex, False)
        socks = set()
    if inject_all:
        mut = dict(model)
        mut["elements"] = [dict(e, name=("out." + e["name"][3:]))
                           if e.get("name", "").startswith("in.") else e
                           for e in model.get("elements", [])]
        report("injection 'rename model inlet elements' -> RED",
               model_socket_faces(mut) != {"west", "east"})

    print("")
    print("RESULT: %d passed, %d failed" % (passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
