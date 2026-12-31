#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 23 台机器的核心方块（B 核心）的 Java 数据表 + 方块资源。

数据源：预览/通用件总览/index.html 的 window.__GENERIC
  machines[mid].models[coreChar]  —— 核心的盒表
  machines[mid].tex / texColor   —— 核心材质（base64 16×16 / 颜色）
  generic.perMachine[mid].corePart.id / short —— 核心 id / 中文名

产出：
  src/main/java/com/rog/unit_operations/block/MachineCoreDefs.java
  src/main/resources/assets/unit_operations/blockstates/<core>.json
  src/main/resources/assets/unit_operations/models/block/<core>.json
  src/main/resources/assets/unit_operations/models/item/<core>.json
  src/main/resources/assets/unit_operations/textures/block/<core>_<key>.png
  src/main/resources/data/unit_operations/loot_table/blocks/<core>.json

核心带 FACING（4 向），不带 PALETTE；每台核心用自己的机器材质。
"""
import base64
import json
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block", "MachineCoreDefs.java")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")


def load_data():
    s = open(PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    d, _ = json.JSONDecoder().raw_decode(s[i:])
    return d


def clamp(v, lo=-16.0, hi=32.0):
    # 🔸 允许负 y：核心件可以用一根「向下伸入相邻格」的轴/颈（例如匀胶机卡盘
    #    接到下方 g05 驱动座、单晶锭伸入坩埚液面）。Minecraft 的 BlockElement
    #    合法坐标范围就是 -16..32，VoxelShape 也接受越格盒。
    return max(lo, min(hi, v))


def rgb(hexs):
    hexs = hexs.lstrip("#")
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


def save_tex(path, key, machine):
    tex = (machine.get("tex") or {}).get(key)
    if tex and tex.startswith("data:image/png;base64,"):
        open(path, "wb").write(base64.b64decode(tex.split(",", 1)[1]))
        return True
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
    return False


def write_java(cores):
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
        " * <b>23 台机器的核心方块盒表（B 核心）</b> —— 由 {@code 工具/gen_machine_cores.py} 从",
        " * {@code 预览/通用件总览} 的 {@code machines[mid].models[coreChar]} 生成，<b>不要手改</b>。",
        " *",
        " * <p>核心 = 每台机器真正干活的那一格；方块 id 沿用设计页的 corePart.id",
        " * （{@code silicon_ingot_block} / {@code inspect_microscope_head} …）。",
        " * 核心只带 FACING（4 向），不带 PALETTE；材质是每台机器自己的。",
        " */",
        "public final class MachineCoreDefs {",
        "",
        "    /** 一个 authored 盒 + 材质 key。 */",
        "    public record Box(double x0, double y0, double z0,",
        "                      double x1, double y1, double z1, String tex) {",
        "    }",
        "",
        "    /** 一台机器的核心。 */",
        "    public record Def(String id, String name, String machine, Box[] boxes) {",
        "        public Def {",
        "            if (id == null || id.isEmpty()) {",
        "                throw new IllegalArgumentException(\"MachineCoreDefs.Def.id 不能为空\");",
        "            }",
        "            if (boxes == null || boxes.length == 0) {",
        "                throw new IllegalArgumentException(\"MachineCoreDefs.Def.boxes 不能为空: \" + id);",
        "            }",
        "            boxes = boxes.clone();",
        "        }",
        "    }",
        "",
        "    /** 核心总数。 */",
        "    public static final int COUNT = %d;" % len(cores),
        "",
        "    /** 最大盒数。 */",
        "    public static final int MAX_BOXES = %d;" % max(len(c["boxes"]) for c in cores),
        "",
        "    /** 全部核心（顺序 = 预览页 23 台顺序）。 */",
        "    public static final Def[] ALL = {",
    ]
    for c in cores:
        boxes = ", ".join(
            'new Box(%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,"%s")' % (
                b["b"][0], b["b"][1], b["b"][2], b["b"][3], b["b"][4], b["b"][5], b["tex"])
            for b in c["boxes"])
        lines.append('        new Def("%s", "%s", "%s", new Box[]{%s}),' % (
            c["id"], c["name"].replace('"', '\\"'), c["machine"], boxes))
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
        "    private MachineCoreDefs() {",
        "    }",
        "",
        "    /** @return 核心数 */",
        "    public static int size() {",
        "        return ALL.length;",
        "    }",
        "",
        "    /** @return 核心 id → 下标；不认识抛 */",
        "    public static int indexOf(String id) {",
        "        Integer i = id == null ? null : INDEX.get(id);",
        "        if (i == null) {",
        "            throw new IllegalArgumentException(\"未知的机器核心 id: \" + id);",
        "        }",
        "        return i;",
        "    }",
        "",
        "    /** @return 某核心的 authored 盒数 */",
        "    public static int boxCount(int index) {",
        "        return ALL[index].boxes().length;",
        "    }",
        "",
        "    /** 该核心在某一朝向下的盒组（方块像素 0..16）。 */",
        "    public static double[][] boxesPx(int index, int facing) {",
        "        if (index < 0 || index >= ALL.length) {",
        "            throw new IllegalArgumentException(\"核心下标越界: \" + index);",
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
        "    /** 该核心在某一朝向下的 {@link VoxelShape}（懒加载缓存）。 */",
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


def main():
    d = load_data()
    machines = d["machines"]
    pm = d["generic"]["perMachine"]
    cores = []
    for mid in d["order"]:
        m = machines[mid]
        core_part = pm[mid]["corePart"]
        core_id = core_part["id"].split(":")[-1]
        core_char = None
        for x in d["generic"]["mapping"]:
            if x["machine"] == mid and x["shape"] == "core":
                core_char = x["ch"]
                break
        if core_char is None:
            raise RuntimeError("找不到核心字符: " + mid)
        boxes = m["models"][core_char]
        cores.append({
            "id": core_id,
            "name": core_part.get("short") or core_part.get("name") or core_id,
            "machine": mid,
            "boxes": boxes,
            "texColor": m.get("texColor") or {},
            "tex": m.get("tex") or {},
        })
    write_java(cores)
    # 资源
    for dpath in (os.path.join(ASSETS, "blockstates"),
                  os.path.join(ASSETS, "models", "block"),
                  os.path.join(ASSETS, "models", "item"),
                  os.path.join(ASSETS, "textures", "block"),
                  os.path.join(DATA, "loot_table", "blocks")):
        os.makedirs(dpath, exist_ok=True)
    ntex = 0
    for c in cores:
        cid = c["id"]
        # blockstate：4 向
        variants = {}
        for f, deg in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
            variants["facing=%s" % f] = {
                "model": "unit_operations:block/" + cid, "y": deg}
        json.dump({"variants": variants},
                  open(os.path.join(ASSETS, "blockstates", cid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        keys = sorted({b["tex"] for b in c["boxes"]})
        texmap = {"particle": "unit_operations:block/%s_%s" % (cid, keys[0])}
        for k in keys:
            texmap[k] = "unit_operations:block/%s_%s" % (cid, k)
        elements = []
        for b in c["boxes"]:
            x0, y0, z0, x1, y1, z1 = [clamp(round(v * 16.0, 2)) for v in b["b"]]
            if abs(x0 - x1) < 0.01 or abs(y0 - y1) < 0.01 or abs(z0 - z1) < 0.01:
                continue
            faces = {face: {"texture": "#" + b["tex"]} for face in
                     ("down", "up", "north", "south", "west", "east")}
            elements.append({"from": [x0, y0, z0], "to": [x1, y1, z1], "faces": faces})
        json.dump({"parent": "block/block", "textures": texmap, "elements": elements},
                  open(os.path.join(ASSETS, "models", "block", cid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        json.dump({"parent": "unit_operations:block/" + cid},
                  open(os.path.join(ASSETS, "models", "item", cid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        for k in keys:
            save_tex(os.path.join(ASSETS, "textures", "block", "%s_%s.png" % (cid, k)),
                     k, c)
            ntex += 1
        loot = {
            "type": "minecraft:block",
            "pools": [{
                "rolls": 1, "bonus_rolls": 0,
                "entries": [{"type": "minecraft:item", "name": "unit_operations:" + cid}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }],
        }
        json.dump(loot, open(os.path.join(DATA, "loot_table", "blocks", cid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
    # lang
    zh = os.path.join(ASSETS, "lang", "zh_cn.json")
    en = os.path.join(ASSETS, "lang", "en_us.json")
    for path, is_zh in ((zh, True), (en, False)):
        s = open(path, encoding="utf-8").read()
        add = []
        for c in cores:
            name = c["name"] if is_zh else ("Machine Core %s" % c["id"])
            for pref in ("block", "item"):
                key = '%s.unit_operations.%s' % (pref, c["id"])
                # 幂等：已存在就不重复追加（旧版重跑会翻倍出重复键）。
                if '"%s"' % key in s:
                    continue
                add.append('  "%s": "%s",' % (key, name))
        if not add:
            continue
        idx = s.rstrip().rfind("}")
        prefix = s[:idx].rstrip()
        if not prefix.endswith(","):
            prefix += ","
        s = prefix + "\n" + "\n".join(add).rstrip(",") + "\n" + s[idx:]
        open(path, "w", encoding="utf-8", newline="\n").write(s)
    print("cores=%d textures=%d" % (len(cores), ntex))


if __name__ == "__main__":
    main()
