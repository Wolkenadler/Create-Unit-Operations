#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成流体 / 气体预留端口方块（2026-11-26）。

数据源：预览/通用件总览 __GENERIC 的 machines[mid].models[portChar] + tex/texColor。
只生成“结构口”：4 向、无能力（现有机器自己的流体 / 气体系统仍走原控制器）；
以后接能力时再给这些口加 provider。

唯一 id（从 23 台 mapping 的 reserved port 里收集）：
  machine_fluid_port / machine_gas_port /
  chem_pool_fluid_in_port / chem_pool_fluid_out_port / chem_pool_gas_port /
  electro_pool_fluid_in_port / electro_pool_fluid_out_port
"""
import base64
import json
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block",
                    "MachineReservedPortDefs.java")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TARGET_ROLES = {"FLUID_IN", "FLUID_OUT", "GAS"}
PORT_ROLE = {
    "machine_fluid_port": "FLUID_IN",
    "machine_gas_port": "GAS",
    "chem_pool_fluid_in_port": "FLUID_IN",
    "chem_pool_fluid_out_port": "FLUID_OUT",
    "chem_pool_gas_port": "GAS",
    "electro_pool_fluid_in_port": "FLUID_IN",
    "electro_pool_fluid_out_port": "FLUID_OUT",
}


def load():
    s = open(PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    return json.JSONDecoder().raw_decode(s[i:])[0]


def clamp(v, lo=0.0, hi=16.0):
    return max(lo, min(hi, v))


def rgb(hexs):
    hexs = hexs.lstrip("#")
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


def write_java(ports):
    lines = [
        "/*",
        " * Unit Operations -- 机械动力：工法",
        " * Copyright (c) 2026 Wolkenadler. All Rights Reserved.",
        " * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。",
        " */",
        "",
        "package com.rog.unit_operations.block;",
        "",
        "import java.util.LinkedHashMap;",
        "import java.util.Map;",
        "",
        "import net.minecraft.world.level.block.Block;",
        "import net.minecraft.world.phys.shapes.Shapes;",
        "import net.minecraft.world.phys.shapes.VoxelShape;",
        "",
        "/**",
        " * <b>流体 / 气体预留端口方块的盒表</b>（2026-11-26）—— 7 个结构口：",
        " * {@code machine_fluid_port} / {@code machine_gas_port} + 化学池 / 电解池的 5 个专用口。",
        " * 由 {@code 工具/gen_machine_reserved_ports.py} 从通用件总览生成，<b>不要手改</b>。",
        " *",
        " * <p>目前只做结构件（4 向、无能力）；流体 / 气体仍走现有机器自己的控制器。",
        " */",
        "public final class MachineReservedPortDefs {",
        "",
        "    public record Box(double x0, double y0, double z0,",
        "                      double x1, double y1, double z1, String tex) {",
        "    }",
        "",
        "    public record Def(String id, String name, String role, String machine, Box[] boxes) {",
        "        public Def {",
        "            if (id == null || id.isEmpty()) {",
        "                throw new IllegalArgumentException(\"ReservedPortDef.id 不能为空\");",
        "            }",
        "            if (boxes == null || boxes.length == 0) {",
        "                throw new IllegalArgumentException(\"ReservedPortDef.boxes 不能为空: \" + id);",
        "            }",
        "            boxes = boxes.clone();",
        "        }",
        "    }",
        "",
        "    public static final int COUNT = %d;" % len(ports),
        "    public static final int MAX_BOXES = %d;" % max(len(p["boxes"]) for p in ports),
        "",
        "    public static final Def[] ALL = {",
    ]
    for p in ports:
        boxes = ", ".join(
            'new Box(%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,"%s")' % (
                b["b"][0], b["b"][1], b["b"][2], b["b"][3], b["b"][4], b["b"][5], b["tex"])
            for b in p["boxes"])
        lines.append('        new Def("%s", "%s", "%s", "%s", new Box[]{%s}),' % (
            p["id"], p["name"].replace('"', '\\"'), p["role"], p["machine"], boxes))
    lines += [
        "    };",
        "",
        "    private static final Map<String, Integer> INDEX = new LinkedHashMap<>();",
        "    private static final VoxelShape[][] CACHE = new VoxelShape[COUNT][4];",
        "",
        "    static {",
        "        for (int i = 0; i < ALL.length; i++) {",
        "            INDEX.put(ALL[i].id(), i);",
        "        }",
        "    }",
        "",
        "    private MachineReservedPortDefs() {",
        "    }",
        "",
        "    public static int size() {",
        "        return ALL.length;",
        "    }",
        "",
        "    public static int indexOf(String id) {",
        "        Integer i = id == null ? null : INDEX.get(id);",
        "        if (i == null) {",
        "            throw new IllegalArgumentException(\"未知的预留端口 id: \" + id);",
        "        }",
        "        return i;",
        "    }",
        "",
        "    public static double[][] boxesPx(int index, int facing) {",
        "        if (index < 0 || index >= ALL.length) {",
        "            throw new IllegalArgumentException(\"预留端口下标越界: \" + index);",
        "        }",
        "        if (facing < 0 || facing >= 4) {",
        "            throw new IllegalArgumentException(\"未知水平朝向: \" + facing);",
        "        }",
        "        Box[] src = ALL[index].boxes();",
        "        double[][] out = new double[src.length][];",
        "        for (int i = 0; i < src.length; i++) {",
        "            Box b = src[i];",
        "            double loX = Double.POSITIVE_INFINITY;",
        "            double hiX = Double.NEGATIVE_INFINITY;",
        "            double loZ = Double.POSITIVE_INFINITY;",
        "            double hiZ = Double.NEGATIVE_INFINITY;",
        "            for (double x : new double[]{b.x0() * 16, b.x1() * 16}) {",
        "                for (double z : new double[]{b.z0() * 16, b.z1() * 16}) {",
        "                    double[] r = StructureShapes.rotateXZ(x, z, facing);",
        "                    loX = Math.min(loX, r[0]);",
        "                    hiX = Math.max(hiX, r[0]);",
        "                    loZ = Math.min(loZ, r[1]);",
        "                    hiZ = Math.max(hiZ, r[1]);",
        "                }",
        "            }",
        "            out[i] = new double[]{loX, b.y0() * 16, loZ, hiX, b.y1() * 16, hiZ};",
        "        }",
        "        return out;",
        "    }",
        "",
        "    public static VoxelShape shape(int index, int facing) {",
        "        VoxelShape cached = CACHE[index][facing];",
        "        if (cached != null) {",
        "            return cached;",
        "        }",
        "        VoxelShape shape = Shapes.empty();",
        "        for (double[] b : boxesPx(index, facing)) {",
        "            shape = Shapes.or(shape, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));",
        "        }",
        "        CACHE[index][facing] = shape;",
        "        return shape;",
        "    }",
        "}",
    ]
    os.makedirs(os.path.dirname(JAVA), exist_ok=True)
    open(JAVA, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


def save_tex(path, key, machine):
    tex = (machine.get("tex") or {}).get(key)
    if tex and tex.startswith("data:image/png;base64,"):
        open(path, "wb").write(base64.b64decode(tex.split(",", 1)[1]))
        return
    col = (machine.get("texColor") or {}).get(key, "#888888")
    r, g, b = rgb(col)
    im = Image.new("RGBA", (16, 16))
    px = im.load()
    seed = sum(ord(c) for c in key)
    for y in range(16):
        for x in range(16):
            n = ((x * 7 + y * 11 + seed) % 7) - 3
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)),
                        max(0, min(255, b + n)), 255)
    im.save(path)


def main():
    d = load()
    machines = d["machines"]
    found = {}
    for mid in d["order"]:
        m = machines[mid]
        for x in d["generic"]["mapping"]:
            if x["machine"] != mid or x["shape"] != "port":
                continue
            pid = x["id"].split(":")[-1]
            if pid not in PORT_ROLE or pid in found:
                continue
            ch = x["ch"]
            boxes = m["models"].get(ch)
            if not boxes:
                continue
            found[pid] = {
                "id": pid,
                "name": x.get("short") or x.get("name") or pid,
                "role": PORT_ROLE[pid],
                "machine": mid,
                "boxes": boxes,
                "tex": m.get("tex") or {},
                "texColor": m.get("texColor") or {},
            }
    ports = [found[k] for k in PORT_ROLE if k in found]
    missing = [k for k in PORT_ROLE if k not in found]
    if missing:
        raise RuntimeError("缺少端口模型: " + ", ".join(missing))
    write_java(ports)
    for dpath in (os.path.join(ASSETS, "blockstates"),
                  os.path.join(ASSETS, "models", "block"),
                  os.path.join(ASSETS, "models", "item"),
                  os.path.join(ASSETS, "textures", "block"),
                  os.path.join(DATA, "loot_table", "blocks")):
        os.makedirs(dpath, exist_ok=True)
    ntex = 0
    for p in ports:
        pid = p["id"]
        variants = {}
        for f, deg in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
            variants["facing=%s" % f] = {"model": "unit_operations:block/" + pid, "y": deg}
        json.dump({"variants": variants},
                  open(os.path.join(ASSETS, "blockstates", pid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        keys = sorted({b["tex"] for b in p["boxes"]})
        texmap = {"particle": "unit_operations:block/%s_%s" % (pid, keys[0])}
        for k in keys:
            texmap[k] = "unit_operations:block/%s_%s" % (pid, k)
        elements = []
        for b in p["boxes"]:
            x0, y0, z0, x1, y1, z1 = [clamp(round(v * 16.0, 2)) for v in b["b"]]
            if abs(x0 - x1) < 0.01 or abs(y0 - y1) < 0.01 or abs(z0 - z1) < 0.01:
                continue
            faces = {face: {"texture": "#" + b["tex"]} for face in
                     ("down", "up", "north", "south", "west", "east")}
            elements.append({"from": [x0, y0, z0], "to": [x1, y1, z1], "faces": faces})
        json.dump({"textures": texmap, "elements": elements},
                  open(os.path.join(ASSETS, "models", "block", pid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        json.dump({"parent": "unit_operations:block/" + pid},
                  open(os.path.join(ASSETS, "models", "item", pid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        for k in keys:
            save_tex(os.path.join(ASSETS, "textures", "block", "%s_%s.png" % (pid, k)), k, p)
            ntex += 1
        loot = {
            "type": "minecraft:block",
            "pools": [{
                "rolls": 1, "bonus_rolls": 0,
                "entries": [{"type": "minecraft:item", "name": "unit_operations:" + pid}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }],
        }
        json.dump(loot, open(os.path.join(DATA, "loot_table", "blocks", pid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
    # lang
    for path, is_zh in ((os.path.join(ASSETS, "lang", "zh_cn.json"), True),
                        (os.path.join(ASSETS, "lang", "en_us.json"), False)):
        s = open(path, encoding="utf-8").read()
        add = []
        for p in ports:
            name = p["name"] if is_zh else ("Machine Port %s" % p["id"])
            add.append('  "block.unit_operations.%s": "%s",' % (p["id"], name))
            add.append('  "item.unit_operations.%s": "%s",' % (p["id"], name))
        idx = s.rstrip().rfind("}")
        prefix = s[:idx].rstrip()
        if not prefix.endswith(","):
            prefix += ","
        s = prefix + "\n" + "\n".join(add).rstrip(",") + "\n" + s[idx:]
        open(path, "w", encoding="utf-8", newline="\n").write(s)
    print("ports=%d textures=%d" % (len(ports), ntex))
    for p in ports:
        print(p["id"], p["role"], p["machine"], len(p["boxes"]))


if __name__ == "__main__":
    main()
