# -*- coding: utf-8 -*-
"""gen_blueprint_machines.py —— 为工法的机器生成 Create `.nbt` 蓝图。

产物
----
  src/main/resources/assets/unit_operations/schematics/<机器中文名>蓝图.nbt  × 24

  · 20 台走 MachineSpecsLibrary（化学池 / 电解池 / 电弧炉 / 7 台芯片工位 …）；
  · 磁压机走 MachineSpecs.MAGNETIC_PRESS（pilot）；
  · 区域熔炼炉 / 直拉单晶炉 / 光刻机 三台沿用已实机的旧布局蓝图，
    只把文件复制成中文名（旧 ASCII 文件保留作迁移对照）。

🔴 为什么文件名直接用中文
    Create 的蓝图桌显示的是 **文件名本身**：
      ClientSchematicLoader.refresh()
        -> Component.literal(path.getFileName().toString())
    只按 `.nbt` 过滤 + 排序时去掉扩展名，没有 ASCII 白名单；
    SchematicItem 的 tooltip 也是 Component.literal(SCHEMATIC_FILE)。
    ⇒ 中文文件名在「蓝图桌列表 / 蓝图物品 tooltip」里都能正常显示。
    旧交接担心的「跨平台风险」在 Java NIO + Windows/Linux UTF-8 下不成立。
    真遇到不支持的启动器，把 NAME_MAP / LEGACY 的名字改成 ASCII，
    并同步改 BlueprintInstaller.BLUEPRINTS 即可（唯一两处）。

跑法：
  python 工具/gen_blueprint_machines.py            # 生成 + 读回校验
  python 工具/gen_blueprint_machines.py --verify-only
"""
import gzip
import hashlib
import json
import os
import re
import shutil
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_ponder_schematic as PS  # noqa: E402  (NBT 写器 / 读回器)

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
RES = os.path.join(ASSETS, "schematics")
PAGE = os.path.join(ROOT, "预览", "通用件总览", "index.html")
LIB = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                   "multiblock", "MachineSpecsLibrary.java")
PILOT = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                     "multiblock", "MachineSpecs.java")
BLOCKSTATES = os.path.join(ASSETS, "blockstates")

DATA_VERSION = 3955
DIRS = {0: "north", 1: "east", 2: "south", 3: "west"}

# 旧 36 通用形状（machine_gXX）才有 palette 属性；不能用 startswith("machine_g")，
# 否则会把 machine_gas_port 也当成通用形状写进 palette（该方块 blockstate 只有 facing）。
OLD_GENERIC_RE = re.compile(r"^unit_operations:machine_g\d\d$")

# 旧布局蓝图：content 保持不动，只复制成中文名。
# 2026-12-28 Q26=A：ASCII 源 lithography_5x3x4.nbt 已从 schematics/ 删除（蓝图 49 = 清单 49）；
# 光刻机蓝图.nbt 已随包在库，源文件缺省时只校验不覆盖。
LEGACY = {
    "lithography": ("lithography_5x3x4.nbt", "光刻机蓝图"),
}

# 成型 palette：重工业炉 / 化学池 / 分选机 = steel，其余 = clean（与运行时一致）。
# 🔴 电解池运行时是 CLEAN（见 ChemicalReactionPoolBlockEntity.applyPalette），
#    蓝图不能写 steel，否则成型那一刻会整机变一次色。
STEEL = {"zone_refiner", "crystal_puller", "arc_furnace", "chemistry_pool",
         "sorting_table"}


class Spec:
    def __init__(self, mid, w, h, d, cx, cy, cz, facing, cells):
        self.id = mid
        self.w, self.h, self.d = w, h, d
        self.cx, self.cy, self.cz = cx, cy, cz
        self.facing = facing
        # cells: list of dict(x,y,z,ids,facing,role,ignored)
        self.cells = cells

    def idx(self, x, y, z):
        return (y * self.d + z) * self.w + x


def load_names():
    s = open(PAGE, encoding="utf-8").read()
    i = s.index("window.__GENERIC = ") + len("window.__GENERIC = ")
    data, _ = json.JSONDecoder().raw_decode(s[i:])
    return {mid: data["machines"][mid]["name"] + "蓝图" for mid in data["order"]}


# ── 1. 解析 MachineSpecsLibrary.java（22 台）────────────────────────────────
def parse_library():
    text = open(LIB, encoding="utf-8").read()
    out = []
    for m in re.finditer(r"private static MachineSpec build_(\w+)\(\) \{(.*?)\n    \}",
                         text, re.S):
        mid, body = m.group(1), m.group(2)
        head = re.search(
            r'new MachineSpec\("(\w+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*'
            r'(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*cells\)', body)
        if not head:
            raise SystemExit("找不到 %s 的 MachineSpec 头" % mid)
        w, h, d, cx, cy, cz, facing = map(int, head.groups()[1:])
        cells = [None] * (w * h * d)
        for cm in re.finditer(
                r'cells\[(\d+)\] = cell\("([^"]+)",\s*(-?\d+),\s*MachineRole\.(\w+)\);',
                body):
            i, block_id, cf, role = int(cm.group(1)), cm.group(2), int(cm.group(3)), cm.group(4)
            cells[i] = dict(ids=[block_id], facing=cf, role=role, ignored=False)
        for cm in re.finditer(
                r'cells\[(\d+)\] = new MachineCell\(new String\[\]\{([^}]*)\},\s*'
                r'(-?\d+),\s*MachineRole\.(\w+),\s*(true|false)\);', body):
            i = int(cm.group(1))
            ids = re.findall(r'"([^"]+)"', cm.group(2))
            cf = int(cm.group(3))
            role = cm.group(4)
            ignored = cm.group(5) == "true"
            cells[i] = dict(ids=ids, facing=cf, role=role, ignored=ignored)
        missing = [i for i, c in enumerate(cells) if c is None]
        if missing:
            raise SystemExit("%s 有 %d 格未解析：%s" % (mid, len(missing), missing[:5]))
        for i, c in enumerate(cells):
            c["x"] = i % w
            c["z"] = (i // w) % d
            c["y"] = i // (w * d)
        out.append(Spec(mid, w, h, d, cx, cy, cz, facing, cells))
    return out


# ── 2. 解析磁压机 pilot ─────────────────────────────────────────────────────
def parse_pilot():
    text = open(PILOT, encoding="utf-8").read()
    consts = {}
    for cm in re.finditer(r'public static final String (\w+)_ID = "([^"]+)";', text):
        consts[cm.group(1)] = cm.group(2)
        consts[cm.group(1) + "_ID"] = cm.group(2)
    body = re.search(r"private static MachineSpec buildMagneticPress\(\) \{(.*?)\n    \}",
                     text, re.S).group(1)
    # 去掉 // 注释（header 的数字后面带注释，会打断 \d+ 连读）。
    body = re.sub(r"//[^\n]*", "", body)
    cells = []
    for line in body.splitlines():
        lm = re.search(r"cells\.add\(block\((\w+), MachineRole\.(\w+)"
                       r"(?:, MachineSpec\.(\w+))?\)\);", line)
        if lm:
            key, role, f = lm.group(1), lm.group(2), lm.group(3)
            if key not in consts:
                raise SystemExit("未解析的磁压机常量 %s" % key)
            bid = consts[key]
            if ":" not in bid:
                bid = "unit_operations:" + bid
            cf = {"NORTH": 0, "EAST": 1, "SOUTH": 2, "WEST": 3}.get(f, -1)
            cells.append(dict(ids=[bid], facing=cf, role=role, ignored=False))
            continue
        if re.search(r"cells\.add\(air\(\)\);", line):
            cells.append(dict(ids=["minecraft:air"], facing=-1, role="AIR", ignored=False))
    head = re.search(
        r'new MachineSpec\(\s*"magnetic_press",\s*(\d+),\s*(\d+),\s*(\d+),\s*'
        r'(\d+),\s*(\d+),\s*(\d+),\s*MachineSpec\.(\w+),', body, re.S)
    if not head:
        raise SystemExit("找不到磁压机 MachineSpec 头")
    w, h, d, cx, cy, cz = map(int, head.groups()[:6])
    facing = {"NORTH": 0, "EAST": 1, "SOUTH": 2, "WEST": 3}[head.group(7)]
    if len(cells) != w * h * d:
        raise SystemExit("磁压机格数 %d != %d" % (len(cells), w * h * d))
    for i, c in enumerate(cells):
        c["x"] = i % w
        c["z"] = (i // w) % d
        c["y"] = i // (w * d)
    return Spec("magnetic_press", w, h, d, cx, cy, cz, facing, cells)


# ── 3. 方块属性能力 ─────────────────────────────────────────────────────────
# 🔴 2026-12-27：旧版只看 blockstate 里有没有 `"facing=`（键开头），而 v5 有向+连纹件的
#    变体键是 `"cd=false,...,facing=north"`（facing 在逗号后面）→ 被漏检 → 蓝图里的这些
#    方块没写 facing、连纹 6 布尔也全没写（放下后朝向/连纹全错、成型报「缺 N 格」）。
#    现在改为**解析 blockstate 变体键里的全部属性名**，按方块真实属性写全：
#      · facing  → 来自 spec 的 authored facing
#      · cn/cs/ce/cw/cu/cd → 由 spec 邻格是否同一个方块 id 现算（世界方向，与 V5/V4ConnectedBlock 同口径）
#      · shape   → 仅折板顶 5 个 id：按 kit.dg_shape 同一规则，水平四邻为同 block id 的折板顶
#                  时取其对位 facing（0=N,1=E,2=S,3=W；低边/正面方向），否则 None；
#                  结果 straight / outer_left / outer_right / inner_left / inner_right
#                  全部显式写进 palette（确保放下即正确，不依赖 blockstate 默认值）。
_CONN_DIRS = (("cn", 0, 0, -1), ("cs", 0, 0, 1), ("ce", 1, 0, 0),
              ("cw", -1, 0, 0), ("cu", 0, 1, 0), ("cd", 0, -1, 0))
# 折板顶 5 个饰面 id（与 ModV5Blocks.FOLDROOF_IDS / 生成器 v5k_foldroof* 对应）
_FOLDROOF_IDS = frozenset(
    "unit_operations:v5k_foldroof" + suf
    for suf in ("", "_olive", "_steel", "_graphite", "_brick"))
# kit.dg_shape 的邻格偏移（方向 0=N,1=E,2=S,3=W = 低边/正面方向）
_DG_OFF = ((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0))
_BLOCK_PROPS_CACHE = None


def _dg_shape(facing, nb):
    """折板顶转角形状判定（kit.dg_shape 逐条同式）。

    facing: 本格 facing（0=N,1=E,2=S,3=W，低边/正面方向）。
    nb: {0:N,1:E,2:S,3:W} → 同层水平邻折板顶 facing（int），非同 id 折板顶 → None。
    """
    f = facing % 4
    bk = nb.get((f + 2) % 4)
    if bk is not None and (bk - f) % 2 == 1:
        return "outer_left" if bk == (f - 1) % 4 else "outer_right"
    fr = nb.get(f)
    if fr is not None and (fr - f) % 2 == 1:
        return "inner_left" if fr == (f - 1) % 4 else "inner_right"
    return "straight"


def block_props():
    """unit_operations:<id> → 该方块 blockstate 变体键里出现的属性名集合。"""
    global _BLOCK_PROPS_CACHE
    if _BLOCK_PROPS_CACHE is not None:
        return _BLOCK_PROPS_CACHE
    out = {}
    for fn in os.listdir(BLOCKSTATES):
        if not fn.endswith(".json"):
            continue
        try:
            doc = json.load(open(os.path.join(BLOCKSTATES, fn), encoding="utf-8"))
        except Exception:
            continue
        names = set()
        variants = doc.get("variants")
        if isinstance(variants, dict):
            for k in variants:
                if not k:
                    continue
                for part in k.split(","):
                    part = part.strip()
                    if "=" in part:
                        names.add(part.split("=", 1)[0])
        out["unit_operations:" + fn[:-5]] = names
    _BLOCK_PROPS_CACHE = out
    return out


def facing_blocks():
    return {bid for bid, names in block_props().items() if "facing" in names}


def _expected_props(spec, by_pos, c, props_of):
    """一格应有的完整方块状态属性（facing + 连纹 6 布尔 + foldroof shape + 旧 palette 口径）。

    by_pos: (x,y,z) → 该格 cell dict（含 ids / facing）。
    """
    bid = c["ids"][0]
    names = props_of.get(bid, set())
    props = {}
    if "facing" in names:
        cf = c["facing"] if c["facing"] >= 0 else 0
        props["facing"] = DIRS[cf]
    if names & {"cn", "cs", "ce", "cw", "cu", "cd"}:
        x, y, z = c["x"], c["y"], c["z"]
        for prop, dx, dy, dz in _CONN_DIRS:
            if prop in names:
                other = by_pos.get((x + dx, y + dy, z + dz))
                props[prop] = "true" if (
                    other is not None and other["ids"][0] == bid) else "false"
    if "shape" in names and bid in _FOLDROOF_IDS:
        cf = c["facing"] if c["facing"] >= 0 else 0
        x, y, z = c["x"], c["y"], c["z"]
        nb = {}
        for d, (dx, _dy, dz) in enumerate(_DG_OFF):
            other = by_pos.get((x + dx, y, z + dz))
            if (other is not None and other["ids"][0] == bid
                    and other["facing"] >= 0):
                nb[d] = other["facing"] % 4
            else:
                nb[d] = None
        props["shape"] = _dg_shape(cf, nb)
    if OLD_GENERIC_RE.match(bid):
        props["palette"] = "steel" if spec.id in STEEL else "clean"
    if bid.startswith("unit_operations:machine_console"):
        # 23 台固定中控台：id 已确定机器，只剩 palette（不再写 machine 属性）。
        props["palette"] = "steel" if spec.id in STEEL else "clean"
    return props


# ── 4. 生成 NBT ─────────────────────────────────────────────────────────────
def build_nbt(spec, facing_set, names):
    palette, pidx = [], {}
    blocks = []
    props_of = block_props()
    solid = {c["ids"][0] for c in spec.cells}
    by_pos = {}
    for c in spec.cells:
        if c["ignored"] or c["role"] == "AIR":
            continue
        by_pos[(c["x"], c["y"], c["z"])] = c
    for c in spec.cells:
        if c["ignored"] or c["role"] == "AIR":
            continue
        bid = c["ids"][0]
        props = _expected_props(spec, by_pos, c, props_of)
        key = (bid, tuple(sorted(props.items())))
        if key not in pidx:
            pidx[key] = len(palette)
            entry = {"Name": bid}
            if props:
                entry["Properties"] = dict(sorted(props.items()))
            palette.append(entry)
        blocks.append({"pos": [c["x"], c["y"], c["z"]], "state": pidx[key]})

    pal_nbt = []
    for entry in palette:
        pairs = [("Name", (PS.T_STRING, entry["Name"]))]
        if entry.get("Properties"):
            pairs.append(("Properties", (PS.T_COMPOUND, {
                k: (PS.T_STRING, v) for k, v in entry["Properties"].items()})))
        pal_nbt.append(PS.comp(pairs))
    blocks_nbt = []
    for b in blocks:
        blocks_nbt.append(PS.comp([
            ("pos", (PS.T_LIST, (PS.T_INT, b["pos"]))),
            ("state", (PS.T_INT, b["state"])),
        ]))
    root = PS.comp([
        ("DataVersion", (PS.T_INT, DATA_VERSION)),
        ("size", (PS.T_LIST, (PS.T_INT, [spec.w, spec.h, spec.d]))),
        ("entities", (PS.T_LIST, (PS.T_COMPOUND, []))),
        ("blocks", (PS.T_LIST, (PS.T_COMPOUND, blocks_nbt))),
        ("palette", (PS.T_LIST, (PS.T_COMPOUND, pal_nbt))),
    ])
    return PS.encode(root), blocks, palette


def decode_entry(e):
    """PS.decode 返回「键 -> (tag, payload)」的嵌套结构；转成普通 dict/list。"""
    if isinstance(e, dict):
        return {k: decode_entry(v) for k, v in e.items()}
    if isinstance(e, tuple):
        tag, payload = e
        if tag == PS.T_COMPOUND:
            return {k: decode_entry(v) for k, v in payload.items()}
        if tag == PS.T_LIST:
            it, items = payload
            return [decode_entry(x) for x in items]
        return payload
    return e


def verify_nbt(path, spec, facing_set):
    with gzip.open(path, "rb") as f:
        doc = decode_entry(PS.decode(f.read()))
    if doc["size"] != [spec.w, spec.h, spec.d]:
        raise AssertionError("size 不符: %s" % (doc["size"],))
    pal = doc["palette"]
    by_pos = {}
    for b in doc["blocks"]:
        by_pos[tuple(b["pos"])] = b["state"]
    props_of = block_props()
    cell_bid = {}
    for c in spec.cells:
        if not c["ignored"] and c["role"] != "AIR":
            cell_bid[(c["x"], c["y"], c["z"])] = c
    steel = spec.id in STEEL
    checked = 0
    for c in spec.cells:
        if c["ignored"] or c["role"] == "AIR":
            continue
        key = (c["x"], c["y"], c["z"])
        if key not in by_pos:
            raise AssertionError("%s 缺格 %s" % (path, key))
        entry = pal[by_pos[key]]
        if entry["Name"] != c["ids"][0]:
            raise AssertionError("%s 格 %s 方块 %s != %s"
                                 % (path, key, entry["Name"], c["ids"][0]))
        props = entry.get("Properties", {})
        want_props = _expected_props(spec, cell_bid, c, props_of)
        if props != want_props:
            raise AssertionError("%s 格 %s 属性 %s != %s"
                                 % (path, key, props, want_props))
        if c["ids"][0].startswith("unit_operations:machine_console") \
                and "machine" in props:
            raise AssertionError("%s 格 %s 仍写 machine 属性" % (path, key))
        checked += 1
    extra = [p for p in by_pos if p not in
             {(c["x"], c["y"], c["z"]) for c in spec.cells
              if not c["ignored"] and c["role"] != "AIR"}]
    if extra:
        raise AssertionError("%s 多出格 %s" % (path, extra[:5]))
    return checked, len(pal)


def main():
    verify_only = "--verify-only" in sys.argv[1:]
    names = load_names()
    names["magnetic_press"] = "磁场取向压机蓝图"
    # 2026-11-26：两台竖炉也切新 spec，蓝图从 MachineSpec 生成。
    specs = parse_library() + [parse_pilot()]
    facing_set = facing_blocks()
    os.makedirs(RES, exist_ok=True)
    total = 0
    for spec in specs:
        fname = names[spec.id] + ".nbt"
        path = os.path.join(RES, fname)
        if not verify_only:
            raw, blocks, palette = build_nbt(spec, facing_set, names)
            with open(path, "wb") as f:
                f.write(gzip.compress(raw, mtime=0))
        n, pal = verify_nbt(path, spec, facing_set)
        total += n
        print("%-20s %2dx%2dx%2d  blocks=%-4d palette=%-3d -> %s"
              % (spec.id, spec.w, spec.h, spec.d, n, pal, fname))
    # 旧布局三张：复制成中文名（内容不变）
    for key, (src_name, display) in LEGACY.items():
        src = os.path.join(RES, src_name)
        dst = os.path.join(RES, display + ".nbt")
        if not os.path.exists(src):
            if not os.path.exists(dst):
                raise SystemExit("缺少旧蓝图 %s 且 %s 不存在" % (src_name, display + ".nbt"))
            # Q26=A：旧 ASCII 源已退役；保留已随包的 光刻机蓝图.nbt
        elif not verify_only:
            shutil.copyfile(src, dst)
        with gzip.open(dst, "rb") as f:
            doc = decode_entry(PS.decode(f.read()))
        print("%-20s legacy  blocks=%-4d palette=%-3d -> %s"
              % (key, len(doc["blocks"]), len(doc["palette"]), display + ".nbt"))
        total += len(doc["blocks"])
    print("OK: %d 张蓝图，共 %d 个方块" % (len(specs) + len(LEGACY), total))


if __name__ == "__main__":
    main()
