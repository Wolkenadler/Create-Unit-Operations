# -*- coding: utf-8 -*-
"""gen_blueprint_furnace.py -- 生成两台竖炉的 Create `.nbt` 蓝图。

产物（已退役，Q26=A：不再写入 assets/unit_operations/schematics；随包现行资源是
区域熔炼炉蓝图.nbt / 直拉单晶炉蓝图.nbt；如需对照，脚本写到工具/_retired_legacy_blueprints/）
----
  zone_refiner_5x3x3.nbt
  crystal_puller_3x3x6.nbt

为什么是这个格式 / 目录
-----------------------
与 `gen_blueprint_lithography.py` 完全同一条路：gzip(StructureTemplate NBT)，
由客户端 `client/BlueprintInstaller.java` 在启动时复制到
`CreatePaths.SCHEMATICS_DIR`（游戏目录下的 `schematics/`）。格式与读回器
复用 `gen_ponder_schematic.py`（已被既有蓝图实测核对过）。

🔴 布局的唯一权威 = `ZoneRefinerLayout.java` / `CrystalPullerLayout.java`
   的 45 / 54 格逐格字面量表。本脚本**解析那两份 Java 表**（连同
   `, north)` 标记出来的方向件），不另抄一张表 —— 这样「蓝图」与「实机成型判定」
   读的是同一份数据，不可能一边改了另一边还旧。

蓝图口径
--------
  * 控制器 + 结构件都进蓝图；控制器与方向件（区域炉 heat_window / 直拉炉
    mica_window）带 `facing=north`（authored 正面）。
  * `·` 必需空气格**不写**（Save 到结构模板时空气本来就不入 blocks）。
  * `D` 置物台位（忽略格）**留空**：玩家可自行放 `create:depot`；蓝图不替他决定。
  * `V` 自由格默认填 `free(...)` 的第一个 id（区域炉无自由格；直拉炉 = steel_beam）。
  * 置物台/传送带不是结构的一部分；蓝图只保证「粘完右键控制器即可成型」。
  * 🔸 2026-11-22：**外挂烟囱不进 .nbt**。`exhaust_stack` 不占 5×3×3 结构格，
    本轮选择在手册与预览里明确「蓝图不含烟囱，粘贴后在顶部另放 1 个」。
    `EXTERNAL_CHIMNEY` 是该外挂位置的唯一真值，预览直接 import 它。
  * 🔸 2026-11-22 端口定案（第二次）：`furnace_power_port` 在基座 (0,0,0)，
    应力端口 `furnace_stress_port` 也在基座 —— 区域炉 (4,0,0)、直拉炉 (2,0,0)。
    两块都是**必需结构格**，因此都**包含在蓝图里**（authored facing=north），
    不再有任何「外挂应力端口」。
  * 🔸 2026-11-22 用户定案「排气烟囱往上放」：外挂位置从远端侧面 `(5,2,1)`
    改到**屋顶顶部 `(4,3,1)`** —— 底座法兰坐在末端顶梁 `(4,2,1)` 上，筒身
    垂直向上；预览的 3D 位置与标注同步。

跑法: python 工具/gen_blueprint_furnace.py
      python 工具/gen_blueprint_furnace.py --verify-only   (只校验已落盘的 .nbt)

脚本末尾做三件事：
  1. 读回生成的 .nbt 与 Java 表逐格比对（含方向件 facing）；
  2. 四组注入自证（错方块 / 占空气格 / 放反方向件 / 放反控制器），判据必须报红；
  3. 打印方块数 / 空气格数 / 调色板，任何一步不对就非零退出。
"""

import gzip
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_ponder_schematic as PS   # noqa: E402  (NBT 写器 + 读回器)

BLOCK_DIR = os.path.join(ROOT, "src", "main", "java", "com", "rog",
                         "unit_operations", "block")
RES_ROOT = os.path.join(ROOT, "工具", "_retired_legacy_blueprints")

NS = "unit_operations"
AIR = "air"
# 1.21.1 的 world_version（与 gen_blueprint_lithography.py 同一口径）。
DATA_VERSION = 3955

# 两台炉的入口。`out` 在模块末尾由 RES_ROOT 拼出（便于 --verify-only）。
SPECS = [
    {
        "key": "zone_refiner",
        "layout": os.path.join(BLOCK_DIR, "ZoneRefinerLayout.java"),
        "file": "zone_refiner_5x3x3.nbt",
        # 注入自证用：基座 / 填充空气用的错件 / 方向件。
        "base": "firebrick_base",
        "fill": "firebrick_wall",
        "window": "heat_window",
    },
    {
        "key": "crystal_puller",
        "layout": os.path.join(BLOCK_DIR, "CrystalPullerLayout.java"),
        "file": "crystal_puller_3x3x6.nbt",
        # 2026-11-22 直拉炉独立套件：石墨基座 / 钢柱 / 冷云母窗。
        "base": "graphite_base",
        "fill": "steel_post",
        "window": "mica_window",
    },
]
for _s in SPECS:
    _s["out"] = os.path.join(RES_ROOT, _s["file"])
    _s["out_rel"] = os.path.relpath(_s["out"], ROOT).replace(os.sep, "/")

# 外挂件（不参与结构判定、**不进 .nbt**）：预览/手册用它标注建议位置。
#   key -> [{"id", "x", "y", "z", "label"}]；坐标 = 结构本地格（可越出 5×3×3）。
#   2026-11-22 第二次端口定案：furnace_stress_port 已是布局里的结构格
#   （区域 4,0,0 / 直拉 2,0,0），**不再**列为外挂件；这里只剩屋顶烟囱。
EXTERNAL_CHIMNEY = {
    "zone_refiner": [
        {
            "id": "exhaust_stack",
            "x": 4, "y": 3, "z": 1,
            "label": "顶部排气烟囱",
            "note": "底座坐在末端顶梁 (4,2,1) 上、筒身垂直向上；"
                    "不参与 5×3×3 成型，蓝图不含；粘贴后在顶部另放 1 个",
        },
    ],
    # 直拉炉没有外挂件：FE / 应力两个端口都是基座结构格、蓝图包含。
    "crystal_puller": [],
}


class VerifyError(Exception):
    pass


# ── 1. 解析 Java 布局表（唯一权威）──────────────────────────────────────────
def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _int_const(text, name):
    m = re.search(r"\b%s\s*=\s*(\d+)\s*;" % re.escape(name), text)
    if not m:
        raise VerifyError("布局文件里找不到常量 %s" % name)
    return int(m.group(1))


def _str_const(text, name):
    m = re.search(r'\b%s\s*=\s*"([^"]+)"\s*;' % re.escape(name), text)
    if not m:
        raise VerifyError("布局文件里找不到常量 %s" % name)
    return m.group(1)


def parse_layout(entry):
    """解析一份布局 Java，返回 {size, controller, table, directional}。

    table: (x,y,z) -> 短 id / None（忽略格）/ AIR（必需空气）。
    directional: 这些坐标的方块必须带 facing=north（源码里写作 `, north)`）。
    """
    path = entry["layout"]
    if not os.path.isfile(path):
        raise VerifyError("找不到布局文件: %s" % path)
    text = _read(path)

    size = (_int_const(text, "SIZE_X"), _int_const(text, "SIZE_Y"), _int_const(text, "SIZE_Z"))
    controller = {
        "x": _int_const(text, "CONTROLLER_X"),
        "y": _int_const(text, "CONTROLLER_Y"),
        "z": _int_const(text, "CONTROLLER_Z"),
        "id": _str_const(text, "CONTROLLER_ID"),
    }
    if controller["id"] != entry["key"]:
        raise VerifyError("%s 的 CONTROLLER_ID=%s，与入口 key=%s 不一致"
                          % (path, controller["id"], entry["key"]))

    m = re.search(r"private static VerticalFurnaceLayout\.Cell\[\] cells\(\)\s*\{(.*?)\n    \}",
                  text, re.S)
    if not m:
        raise VerifyError("%s 里找不到 `private static ... Cell[] cells() { ... }`" % path)

    table = {}
    directional = set()
    for raw in m.group(1).splitlines():
        mc = re.search(r"//\s*\((\d+)\s*,\s*(\d+)\s*,\s*(\d+)\)", raw)
        if not mc:
            continue
        x, y, z = (int(g) for g in mc.groups())
        code = raw.split("//", 1)[0]
        if "ignored()" in code:
            table[(x, y, z)] = None
        elif "air()" in code:
            table[(x, y, z)] = AIR
        elif "free(" in code:
            ids = re.findall(r'"([^"]+)"', code)
            if not ids:
                raise VerifyError("free(...) 解析不出 id: %r" % raw)
            table[(x, y, z)] = ids[0]          # 蓝图默认取第一个（直拉炉 = steel_beam）
        elif ".block(" in code:
            ids = re.findall(r'"([^"]+)"', code)
            if not ids:
                raise VerifyError("block(...) 解析不出 id: %r" % raw)
            table[(x, y, z)] = ids[0]
            if re.search(r",\s*north\s*\)", code):
                directional.add((x, y, z))
        else:
            raise VerifyError("认不出的格子写法: %r" % raw)

    want = size[0] * size[1] * size[2]
    if len(table) != want:
        raise VerifyError("%s 解析出 %d 格 != %s 的 %d 格" % (path, len(table), size, want))
    if (controller["x"], controller["y"], controller["z"]) not in table:
        raise VerifyError("控制器坐标不在表里")
    if table[(controller["x"], controller["y"], controller["z"])] != controller["id"]:
        raise VerifyError("控制器格期望的不是 %s" % controller["id"])

    return {
        "size": size,
        "controller": controller,
        "table": table,
        "directional": directional,
        "base": entry["base"],
        "fill": entry["fill"],
        "window": entry["window"],
    }


def expected_blocks(spec):
    """蓝图里应有的方块：{(x,y,z): (fullName, props)}。忽略格 / 空气格不入。"""
    out = {}
    for pos, sid in spec["table"].items():
        if sid is None or sid == AIR:
            continue
        props = {"facing": "north"} if pos in spec["directional"] else {}
        out[pos] = (NS + ":" + sid, props)
    return out


# ── 2. 造 NBT ────────────────────────────────────────────────────────────────
def build_root(spec, mutate=None):
    cells = expected_blocks(spec)
    if mutate is not None:
        cells = mutate(dict(cells))

    palette = []
    pal_of = {}

    def pal_index(name, props):
        key = (name, tuple(sorted(props.items())))
        if key not in pal_of:
            pal_of[key] = len(palette)
            entry = [("Name", (PS.T_STRING, name))]
            if props:
                entry.append(("Properties", (PS.T_COMPOUND,
                                              PS.comp([(k, (PS.T_STRING, v))
                                                       for k, v in props.items()]))))
            palette.append(PS.comp(entry))
        return pal_of[key]

    sx, sy, sz = spec["size"]
    blocks = []
    for (x, y, z) in sorted(cells, key=lambda c: (c[1] * sz + c[2]) * sx + c[0]):
        name, props = cells[(x, y, z)]
        idx = pal_index(name, props)
        blocks.append(PS.comp([
            ("pos", (PS.T_LIST, (PS.T_INT, [x, y, z]))),
            ("state", (PS.T_INT, idx)),
        ]))

    return PS.comp([
        ("DataVersion", (PS.T_INT, DATA_VERSION)),
        ("size", (PS.T_LIST, (PS.T_INT, list(spec["size"])))),
        ("entities", (PS.T_LIST, (PS.T_COMPOUND, []))),
        ("blocks", (PS.T_LIST, (PS.T_COMPOUND, blocks))),
        ("palette", (PS.T_LIST, (PS.T_COMPOUND, palette))),
    ])


# ── 3. 读回逐格比对（判据本体）───────────────────────────────────────────────
def verify(raw, spec):
    dec = PS.decode(raw)

    keys = set(dec)
    if keys != {"DataVersion", "size", "entities", "blocks", "palette"}:
        raise VerifyError("根 compound 的键不对: %s" % sorted(keys))

    if dec["size"][1][1] != list(spec["size"]):
        raise VerifyError("size %s != %s" % (dec["size"][1][1], list(spec["size"])))

    palette = []
    for p in dec["palette"][1][1]:
        name = p["Name"][1]
        props = {}
        if "Properties" in p:
            props = {k: v[1] for k, v in p["Properties"][1].items()}
        palette.append((name, props))

    actual = {}
    for b in dec["blocks"][1][1]:
        pos = tuple(b["pos"][1][1])
        idx = b["state"][1]
        if not (0 <= idx < len(palette)):
            raise VerifyError("block 引用了越界的 palette 下标 %d" % idx)
        if pos in actual:
            raise VerifyError("同一个位置出现两次: %s" % (pos,))
        actual[pos] = palette[idx]

    want = expected_blocks(spec)
    if len(actual) != len(want):
        raise VerifyError("NBT 里有方块 %d 格 != 期望 %d 格" % (len(actual), len(want)))

    problems = []
    sx, sy, sz = spec["size"]
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                cell = (x, y, z)
                if cell in want:
                    want_name, want_props = want[cell]
                    if cell not in actual:
                        problems.append("%s 期望 %s，实际没有方块" % (cell, want_name))
                        continue
                    got_name, got_props = actual[cell]
                    if got_name != want_name:
                        problems.append("%s 期望 %s，实际 %s" % (cell, want_name, got_name))
                    elif got_props != want_props:
                        problems.append("%s 的 Properties 期望 %s，实际 %s"
                                        % (cell, want_props, got_props))
                elif cell in actual:
                    problems.append("%s 期望空气 / 留空，实际是 %s" % (cell, actual[cell][0]))
    if problems:
        raise VerifyError("逐格比对失败 (%d 处):\n  - %s"
                          % (len(problems), "\n  - ".join(problems)))


def verify_bytes(blob, spec):
    return verify(gzip.decompress(blob), spec)


def verify_file(entry):
    spec = parse_layout(entry)
    with open(entry["out"], "rb") as f:
        verify_bytes(f.read(), spec)
    return spec


# ── 4. 注入自证：三个真实 bug 各注入一次，判据必须报红 ──────────────────────
def injection_selftest(spec):
    want = expected_blocks(spec)
    base_id = NS + ":" + spec["base"]
    required = [c for c in want if c not in spec["directional"]
                and want[c][0] != NS + ":" + spec["controller"]["id"]
                and want[c][0] != base_id]
    airs = [c for c, sid in spec["table"].items() if sid == AIR]
    ctrl_pos = (spec["controller"]["x"], spec["controller"]["y"], spec["controller"]["z"])

    if not required or not airs:
        raise VerifyError("注入自证缺少素材：required=%d air=%d" % (len(required), len(airs)))

    def must_be_red(label, mutate):
        root = build_root(spec, mutate=mutate)
        raw = PS.encode(root)
        try:
            verify(raw, spec)
        except VerifyError as e:
            print("  [注入自证] %-30s -> 报红 OK  (%s)" % (label, str(e).splitlines()[0]))
            return
        raise VerifyError("假绿！注入 %s 之后判据仍判 PASS" % label)

    # ① 把一格结构件塞成基座（真实 bug：方块放错）；挑一个本来不是基座的格。
    def m1(cells):
        cells[required[0]] = (base_id, {})
        return cells

    # ② 往必需空气格（中央通道）塞一块错件
    def m2(cells):
        cells[airs[0]] = (NS + ":" + spec["fill"], {})
        return cells

    # ③ 把方向件放反（facing=south）—— 实机判定不成型
    def m3(cells):
        window = None
        for pos in spec["directional"]:
            if want[pos][0] == NS + ":" + spec["window"]:
                window = pos
                break
        if window is None:
            raise VerifyError("布局里没有 %s，无法注入朝向错误" % spec["window"])
        cells[window] = (NS + ":" + spec["window"], {"facing": "south"})
        return cells

    must_be_red("错方块@结构件", m1)
    must_be_red("占空气格@中央通道", m2)
    must_be_red("错朝向@" + spec["window"], m3)

    # 控制器朝向也是成型判定的一部分：把它转 90° 必须红。
    def m4(cells):
        cells[ctrl_pos] = (NS + ":" + spec["controller"]["id"], {"facing": "east"})
        return cells

    must_be_red("错朝向@控制器", m4)


# ── 主流程 ───────────────────────────────────────────────────────────────────
def main(argv):
    if "--verify-only" in argv:
        for entry in SPECS:
            spec = verify_file(entry)
            print("--verify-only: %s 与 %s 逐格一致"
                  % (entry["out_rel"], os.path.basename(entry["layout"])))
            _print_summary(entry, spec)
        return 0

    for entry in SPECS:
        spec = parse_layout(entry)
        root = build_root(spec)
        raw = PS.encode(root)
        blob = gzip.compress(raw, mtime=0)

        os.makedirs(os.path.dirname(entry["out"]), exist_ok=True)
        with open(entry["out"], "wb") as f:
            f.write(blob)

        verify_bytes(blob, spec)          # 读回逐格比对
        if "--no-injection" not in argv:
            injection_selftest(spec)

        print("已写出 %s（%d 字节，解压后 %d 字节）"
              % (entry["out_rel"], len(blob), len(raw)))
        _print_summary(entry, spec)
        pal_entries = PS.decode(raw)["palette"][1][1]
        pal_names = sorted({p["Name"][1] for p in pal_entries})
        print("  调色板: %s" % pal_names)
        print("读回逐格比对通过 OK")
    return 0


def _print_summary(entry, spec):
    table = spec["table"]
    ignored = [c for c, sid in table.items() if sid is None]
    airs = [c for c, sid in table.items() if sid == AIR]
    blocks = [(c, sid) for c, sid in table.items() if sid is not None and sid != AIR]
    print("  尺寸 %s / 控制器 %s@%s"
          % (list(spec["size"]), spec["controller"]["id"],
             (spec["controller"]["x"], spec["controller"]["y"], spec["controller"]["z"])))
    print("  方块 %d 格 / 必需空气 %d 格 / 忽略格（留空）%d 格 / 方向件 %d 件"
          % (len(blocks), len(airs), len(ignored), len(spec["directional"])))
    print("  空气格: %s" % (sorted(airs),))
    print("  忽略格: %s" % (sorted(ignored),))
    for ex in EXTERNAL_CHIMNEY.get(entry["key"], []):
        print("  外挂件（不进蓝图）: %s @ (%d,%d,%d) — %s"
              % (ex["id"], ex["x"], ex["y"], ex["z"], ex.get("note", "")))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except VerifyError as e:
        print("FAIL: %s" % e, file=sys.stderr)
        sys.exit(1)
