# -*- coding: utf-8 -*-
"""gen_blueprint_lithography.py -- 生成「Create 蓝图」用的光刻机结构原型。

产物（已退役，Q26=A）：工具/_retired_legacy_blueprints/lithography_5x3x4.nbt
      （不再写入 assets/unit_operations/schematics；随包现行资源是 光刻机蓝图.nbt）
      （gzip(StructureTemplate NBT)，与 Ponder 的示意结构同构；
        写器复用 gen_ponder_schematic.py，格式已由 assets/create/ponder/*.nbt 实测核对过）

为什么是这个目录 / 这个格式
---------------------------
`javap` 核过 Create 1.21.1-6.0.10：
  * `com.simibubi.create.foundation.utility.CreatePaths`
      public static final Path GAME_DIR                 = FMLPaths.GAMEDIR.get()
      public static final Path SCHEMATICS_DIR           = GAME_DIR.resolve("schematics")
      public static final Path UPLOADED_SCHEMATICS_DIR  = SCHEMATICS_DIR.resolve("uploaded")
  * `com.simibubi.create.content.schematics.client.ClientSchematicLoader#refresh()`
      FilesHelper.createFolderIfMissing(CreatePaths.SCHEMATICS_DIR)
      Files.list(CreatePaths.SCHEMATICS_DIR)  -> 过滤 .nbt -> availableSchematics
  * `SchematicTableScreen#init()` 里调 `CreateClient.SCHEMATIC_SENDER.refresh()`
  * `com.simibubi.create.content.schematics.SchematicItem#loadSchematic(...)`
      NbtIo.read(DataInputStream(GZIPInputStream(Files.newInputStream(path)))) -> StructureTemplate.load(...)
      —— **没有 DataFixerUpper**，DataVersion 不参与任何处理。

⇒ 蓝图目录 = **游戏目录（实例根）下的 `schematics/`**，不是存档级、也不是资源包。
   jar 里的这份 .nbt 只是"我们自己的取件源"，由客户端类
   `client/BlueprintInstaller.java` 在客户端启动时复制到那个目录（已存在则跳过）。

🔴 布局的唯一权威 = `src/main/java/.../block/LithographyLayout.java` 的 `ID` 表。
   本脚本**解析那份 Java 表**来生成 NBT（不是另抄一张表），再用
   `工具/gen_lithography.py#layout()`（美术侧的**独立实现**）交叉核对 60 格
   ⇒ "蓝图与实机成型判定不分叉"这条判据才真的成立。

跑法: python 工具/gen_blueprint_lithography.py
      python 工具/gen_blueprint_lithography.py --verify-only   (只校验已落盘的 .nbt)
脚本末尾会**读回**生成的 .nbt 逐格比对，并跑三组**注入自证**（塞错方块 / 占空气格 /
改朝向），任何一步不对就非零退出。
"""

import gzip
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_ponder_schematic as PS   # noqa: E402  (NBT 写器 + 读回器)
import gen_lithography as GL        # noqa: E402  (美术侧布局的独立实现)

LAYOUT_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog",
                           "unit_operations", "block", "LithographyLayout.java")
OUT_REL = "工具/_retired_legacy_blueprints/lithography_5x3x4.nbt"
OUT = os.path.join(ROOT, "工具", "_retired_legacy_blueprints", "lithography_5x3x4.nbt")

FILE_NAME = "lithography_5x3x4.nbt"
NS = "unit_operations"
AIR = "air"
# 1.21.1 的 world_version（从 minecraft_1.21.1_client.jar 的 version.json 读出）。
# 🔴 这条路径没有 DataFixerUpper，DataVersion 只作记录用；仍写对以免将来被别的读取器用到。
DATA_VERSION = 3955

SIZE_X, SIZE_Y, SIZE_Z = 5, 4, 3
CELL_COUNT = SIZE_X * SIZE_Y * SIZE_Z

# 只有这 3 件带 FACING（与 ModStructureBlocks.DIRECTIONAL 逐字一致）。
DIRECTIONAL = {"control_panel", "viewport", "fe_port"}

# 7 个自由格（空气）—— 用户拍板：正面晶圆装卸口 + 中列两侧的竖直透气通道。
AIR_CELLS = {(2, 0, 0),
             (1, 1, 1), (3, 1, 1),
             (1, 2, 1), (3, 2, 1),
             (1, 3, 1), (3, 3, 1)}


class VerifyError(Exception):
    pass


# ── 1. 解析 LithographyLayout.java 的 ID 表（唯一权威）───────────────────────
_JAVA_TEXT = None


def java_text():
    global _JAVA_TEXT
    if _JAVA_TEXT is None:
        _JAVA_TEXT = open(LAYOUT_JAVA, encoding="utf-8").read()
    return _JAVA_TEXT


def parse_java_table():
    text = java_text()
    m = re.search(r"String\[\]\[\]\[\] ID = \{(.*?)\n    \};", text, re.S)
    if not m:
        raise VerifyError("在 LithographyLayout.java 里找不到 `String[][][] ID = {...};`")
    body = re.sub(r"//[^\n]*", "", m.group(1))
    rows = re.findall(r"\{([^{}]*)\}", body)
    if len(rows) != SIZE_Y * SIZE_Z:
        raise VerifyError("ID 表行数 %d != %d" % (len(rows), SIZE_Y * SIZE_Z))
    table = {}
    for r, row in enumerate(rows):          # r = y*SIZE_Z + z（文件的书写顺序）
        toks = [t.strip() for t in row.split(",") if t.strip()]
        if len(toks) != SIZE_X:
            raise VerifyError("ID 第 %d 行有 %d 个格子 != %d" % (r, len(toks), SIZE_X))
        y, z = divmod(r, SIZE_Z)
        for x, tok in enumerate(toks):
            if tok == "AIR":
                table[(x, y, z)] = AIR
            else:
                q = re.fullmatch(r'"([^"]*)"', tok)
                if not q:
                    raise VerifyError("ID 表里有认不出的 token: %r (cell %s)" % (tok, (x, y, z)))
                table[(x, y, z)] = q.group(1)
    return table


def cross_check_with_art(table):
    """用美术侧 gen_lithography.py#layout()（独立实现）交叉核对 60 格。"""
    art = {}
    for (cx, cy, cz, part) in GL.layout():
        art[(cx, cy, cz)] = part
    diffs = []
    for x in range(SIZE_X):
        for y in range(SIZE_Y):
            for z in range(SIZE_Z):
                want = art.get((x, y, z), AIR)
                got = table[(x, y, z)]
                if want != got:
                    diffs.append(((x, y, z), got, want))
    if diffs:
        raise VerifyError("Java ID 表与美术侧 layout() 不一致: %s" % diffs)


def anchor_checks(table):
    blocks = [c for c, v in table.items() if v != AIR]
    if len(blocks) != 53:
        raise VerifyError("有方块格 %d != 53" % len(blocks))
    airs = {c for c, v in table.items() if v == AIR}
    if airs != AIR_CELLS:
        raise VerifyError("空气格集合不对: %s" % sorted(airs ^ AIR_CELLS))
    for cell, want in {((2, 1, 0)): "control_panel",
                       ((1, 2, 2)): "fe_port",
                       ((2, 0, 1)): "wafer_stage",
                       ((2, 1, 1)): "lens_barrel",
                       ((2, 2, 1)): "reticle_stage",
                       ((2, 3, 1)): "source_chamber",
                       ((2, 0, 0)): AIR}.items():
        if table[cell] != want:
            raise VerifyError("锚点格 %s 期望 %s 实际 %s" % (cell, want, table[cell]))


# ── 2. authored 朝向 —— **从 LithographyLayout#expectedAuthoredFacing 的源码解析**，
#      不手抄（手抄一份 = 给"蓝图与判定分叉"留位置）─────────────────────────────
_DIR = {"NORTH": "north", "EAST": "east", "SOUTH": "south", "WEST": "west"}
_AUTHORED_RULE = None


def parse_authored_facing(text):
    m = re.search(r"expectedAuthoredFacing\(int cell\)\s*\{(.*?)\n    \}", text, re.S)
    if not m:
        raise VerifyError("在 LithographyLayout.java 里找不到 expectedAuthoredFacing(int cell)")
    rules = []
    for cond, ret in re.findall(r"if\s*\((.*?)\)\s*\{\s*return\s+(\w+);", m.group(1), re.S):
        if ret not in _DIR:
            raise VerifyError("expectedAuthoredFacing 返回了认不出的朝向常量: %s" % ret)
        py = cond.replace("&&", " and ").replace("||", " or ")
        rules.append((py, _DIR[ret]))
    if not rules:
        raise VerifyError("解析不出 expectedAuthoredFacing 里的任何 if 分支")
    return rules


def authored_facing(x, y, z):
    global _AUTHORED_RULE
    if _AUTHORED_RULE is None:
        _AUTHORED_RULE = parse_authored_facing(java_text())
    for py, ret in _AUTHORED_RULE:
        if eval(py, {"__builtins__": {}}, {"x": x, "y": y, "z": z}):   # noqa: S307
            return ret
    return None


def properties_for(short_id, x, y, z):
    f = authored_facing(x, y, z)
    if short_id == "control_panel":
        if f is None:
            raise VerifyError("control_panel 应当有朝向")
        return {"facing": f, "formed": "false"}
    if short_id in DIRECTIONAL:
        if f is None:
            raise VerifyError("%s@(%d,%d,%d) 是方向件却没有 authored 朝向" % (short_id, x, y, z))
        return {"facing": f}
    if f is not None:
        raise VerifyError("%s@(%d,%d,%d) 不是方向件却有 authored 朝向" % (short_id, x, y, z))
    return {}


# ── 3. 造 NBT ────────────────────────────────────────────────────────────────
def build_root(table, mutate=None):
    cells = {}       # (x,y,z) -> (名称, props)；mutate 之后由这里统一决定
    for x in range(SIZE_X):
        for y in range(SIZE_Y):
            for z in range(SIZE_Z):
                sid = table[(x, y, z)]
                if sid == AIR:
                    continue
                cells[(x, y, z)] = (NS + ":" + sid, properties_for(sid, x, y, z))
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

    blocks = []
    for (x, y, z) in sorted(cells, key=lambda c: (c[1] * SIZE_Z + c[2]) * SIZE_X + c[0]):
        name, props = cells[(x, y, z)]
        idx = pal_index(name, props)
        blocks.append(PS.comp([
            ("pos", (PS.T_LIST, (PS.T_INT, [x, y, z]))),
            ("state", (PS.T_INT, idx)),
        ]))

    return PS.comp([
        ("DataVersion", (PS.T_INT, DATA_VERSION)),
        ("size", (PS.T_LIST, (PS.T_INT, [SIZE_X, SIZE_Y, SIZE_Z]))),
        ("entities", (PS.T_LIST, (PS.T_COMPOUND, []))),
        ("blocks", (PS.T_LIST, (PS.T_COMPOUND, blocks))),
        ("palette", (PS.T_LIST, (PS.T_COMPOUND, palette))),
    ])


# ── 4. 读回并逐格比对（判据本体）─────────────────────────────────────────────
def verify(raw, table):
    """raw = 解压后的 NBT 字节。与 Java ID 表逐格比对。对不上抛 VerifyError。"""
    dec = PS.decode(raw)

    keys = set(dec)
    if keys != {"DataVersion", "size", "entities", "blocks", "palette"}:
        raise VerifyError("根 compound 的键不对: %s" % sorted(keys))

    size = dec["size"][1][1]
    if size != [SIZE_X, SIZE_Y, SIZE_Z]:
        raise VerifyError("size %s != %s" % (size, [SIZE_X, SIZE_Y, SIZE_Z]))

    pal_entries = dec["palette"][1][1]
    palette = []
    for p in pal_entries:
        name = p["Name"][1]
        props = {}
        if "Properties" in p:
            props = {k: v[1] for k, v in p["Properties"][1].items()}
        palette.append((name, props))

    block_entries = dec["blocks"][1][1]
    actual = {}
    for b in block_entries:
        pos = tuple(b["pos"][1][1])
        idx = b["state"][1]
        if not (0 <= idx < len(palette)):
            raise VerifyError("block 引用了越界的 palette 下标 %d" % idx)
        if pos in actual:
            raise VerifyError("同一个位置出现两次: %s" % (pos,))
        actual[pos] = palette[idx]

    if len(actual) != 53:
        raise VerifyError("NBT 里有方块 %d 格 != 53" % len(actual))

    problems = []
    for x in range(SIZE_X):
        for y in range(SIZE_Y):
            for z in range(SIZE_Z):
                cell = (x, y, z)
                sid = table[cell]
                if sid == AIR:
                    if cell in actual:
                        problems.append("%s 期望空气，实际是 %s" % (cell, actual[cell][0]))
                    continue
                want_name = NS + ":" + sid
                want_props = properties_for(sid, x, y, z)
                if cell not in actual:
                    problems.append("%s 期望 %s，实际没有方块" % (cell, want_name))
                    continue
                got_name, got_props = actual[cell]
                if got_name != want_name:
                    problems.append("%s 期望 %s，实际 %s" % (cell, want_name, got_name))
                elif got_props != want_props:
                    problems.append("%s 的 Properties 期望 %s，实际 %s"
                                    % (cell, want_props, got_props))
    if problems:
        raise VerifyError("逐格比对失败 (%d 处):\n  - %s"
                          % (len(problems), "\n  - ".join(problems)))


def verify_bytes(blob, table):
    return verify(gzip.decompress(blob), table)


# ── 5. 注入自证：三个真实 bug 各注入一次，判据必须报红 ──────────────────────
def injection_selftest(table):
    def must_be_red(label, mutate):
        root = build_root(table, mutate=mutate)
        raw = PS.encode(root)
        try:
            verify(raw, table)
        except VerifyError as e:
            print("  [注入自证] %-28s -> 报红 OK  (%s)" % (label, str(e).splitlines()[0]))
            return
        raise VerifyError("假绿！注入 %s 之后判据仍判 PASS" % label)

    # ① 把主机柜那格塞成基座（真实 bug：方块放错）
    def m1(cells):
        cells[(2, 1, 0)] = (NS + ":plinth", {})
        return cells

    # ② 往晶圆装卸口（空气格）塞一块机身板
    def m2(cells):
        cells[(2, 0, 0)] = (NS + ":casing", {})
        return cells

    # ③ fe_port 的朝向改成 north（真实 bug：朝向错 ⇒ 按 LithographyLayout 判定不成型）
    def m3(cells):
        cells[(1, 2, 2)] = (NS + ":fe_port", {"facing": "north"})
        return cells

    must_be_red("错方块@主机柜", m1)
    must_be_red("占空气格@装卸口", m2)
    must_be_red("错朝向@fe_port", m3)


# ── 主流程 ───────────────────────────────────────────────────────────────────
def load_table():
    table = parse_java_table()
    cross_check_with_art(table)
    anchor_checks(table)
    return table


def main(argv):
    table = load_table()

    if "--verify-only" in argv:
        with open(OUT, "rb") as f:
            blob = f.read()
        verify_bytes(blob, table)
        print("--verify-only: %s 与 LithographyLayout.java 逐格一致" % OUT_REL)
        return 0

    root = build_root(table)
    raw = PS.encode(root)
    blob = gzip.compress(raw, mtime=0)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(blob)

    # 读回逐格比对（判据）
    verify_bytes(blob, table)

    # 注入自证
    injection_selftest(table)

    pal_entries = PS.decode(raw)["palette"][1][1]
    pal_names = sorted({p["Name"][1] for p in pal_entries})
    print("已写出 %s（%d 字节，解压后 %d 字节）" % (OUT_REL, len(blob), len(raw)))
    print("  尺寸 %s / 调色板 %d 项（%d 个不同方块）/ 方块 %d 格 / 空气 %d 格"
          % ([SIZE_X, SIZE_Y, SIZE_Z], len(pal_entries), len(pal_names),
             CELL_COUNT - len(AIR_CELLS), len(AIR_CELLS)))
    print("  调色板: %s" % pal_names)
    print("读回逐格比对通过 OK（与 LithographyLayout.java 的 ID 表一致）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except VerifyError as e:
        print("FAIL: %s" % e, file=sys.stderr)
        sys.exit(1)
