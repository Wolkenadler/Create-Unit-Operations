# -*- coding: utf-8 -*-
"""
生成「思索（Ponder）」用的示意结构（StructureTemplate，gzip 过的 NBT）。

产物： src/main/resources/assets/unit_operations/ponder/electrolysis_pool.nbt

为什么要有这个脚本
------------------
ponder 的 `PonderSceneRegistry.compile()` 会读 `<ns>:ponder/<name>.nbt`。
读不到**不会崩**，只会记一条 "Ponder schematic missing" 并把场景基座当成空世界
⇒ 玩家点开思索看到一片空。所以这个 .nbt 必须真的存在、且真的能被
`StructureTemplate.load` 解开。

为什么用手写 NBT 而不是让游戏导出
--------------------------------
`PonderSceneRegistry.loadSchematic(InputStream)` 实测只做两件事（javap 核过 ponder 1.0.82）：
    NbtIo.read(DataInputStream(GZIPInputStream(in)), NbtAccounter)
    StructureTemplate.load(BuiltInRegistries.BLOCK.asLookup(), tag)
⇒ **完全没有 DataFixerUpper**，DataVersion 不参与任何处理。
⇒ 只要 NBT 结构对，就能被原样读出来；不需要游戏在场。

格式（照 assets/create/ponder/*.nbt 实测的结构）
-----------------------------------------------
TAG_Compound("") {
    TAG_Int    "DataVersion"
    TAG_List   "size"     [int, int, int]
    TAG_List   "entities" [TAG_Compound ...]
    TAG_List   "blocks"   [{pos:[int,int,int], state:int} ...]
    TAG_List   "palette"  [{Name:str, Properties:{str:str}} ...]
}

跑法： python 工具/gen_ponder_schematic.py
脚本末尾会把生成的文件**再读回来验一遍**，任何一步不对就非零退出。
"""

import gzip
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_REL = os.path.join("src", "main", "resources", "assets",
                       "unit_operations", "ponder", "electrolysis_pool.nbt")
OUT = os.path.join(ROOT, OUT_REL)

T_INT = 3
T_STRING = 8
T_LIST = 9
T_COMPOUND = 10

# 🔴 与 client/ponder/UnitOperationsPonderScenes.java 里的 POOL_X/Y/Z 必须一致。
SIZE = (5, 3, 5)
POOL = (2, 1, 2)

FLOOR_LIGHT = "minecraft:white_concrete"   # 棋盘浅色
FLOOR_DARK = "minecraft:snow_block"        # 棋盘深色（Create 原版示意结构就是这个搭配）
# 2026-12-26 第四代：电解池正式控制器 = 新终端方块（旧 electrolysis_pool 仍注册但已退役）。
POOL_BLOCK = "unit_operations:electrolysis_pool_terminal"


# ── 极简 NBT 写器：compound 用「键 -> (tag, value)」的有序 dict ──────────────
def _s(text):
    b = text.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _payload(tag, value):
    if tag == T_INT:
        return struct.pack(">i", value)
    if tag == T_STRING:
        return _s(value)
    if tag == T_COMPOUND:                       # value: dict 键->(tag,value)
        out = b""
        for key, (t, v) in value.items():
            out += bytes([t]) + _s(key) + _payload(t, v)
        return out + b"\x00"
    if tag == T_LIST:                           # value: (item_tag, [items])
        item_tag, items = value
        out = bytes([item_tag]) + struct.pack(">i", len(items))
        for it in items:
            out += _payload(item_tag, it)
        return out
    raise ValueError("unknown tag %r" % (tag,))


def C(**pairs):
    """构造一个 compound：C(Name=(T_STRING,"x"), ...) —— 保留关键字顺序。"""
    out = {}
    for key, value in pairs.items():
        out[key] = value
    return out


def comp(pairs):
    """构造一个 compound，参数是 (key, (tag, value)) 列表（允许重复键顺序）。"""
    out = {}
    for key, value in pairs:
        out[key] = value
    return out


def build_root():
    floor = []
    for x in range(SIZE[0]):
        for z in range(SIZE[2]):
            floor.append(comp([
                ("pos", (T_LIST, (T_INT, [x, 0, z]))),
                ("state", (T_INT, (x + z) % 2)),
            ]))
    floor.append(comp([
        ("pos", (T_LIST, (T_INT, list(POOL)))),
        ("state", (T_INT, 2)),
    ]))

    palette = [
        C(Name=(T_STRING, FLOOR_LIGHT)),
        C(Name=(T_STRING, FLOOR_DARK)),
        C(Name=(T_STRING, POOL_BLOCK),
          Properties=(T_COMPOUND, comp([("facing", (T_STRING, "north"))]))),
    ]

    return comp([
        ("DataVersion", (T_INT, 2975)),
        ("size", (T_LIST, (T_INT, list(SIZE)))),
        ("entities", (T_LIST, (T_COMPOUND, []))),
        ("blocks", (T_LIST, (T_COMPOUND, floor))),
        ("palette", (T_LIST, (T_COMPOUND, palette))),
    ])


def encode(root):
    return bytes([T_COMPOUND]) + _s("") + _payload(T_COMPOUND, root)


# ── 读回校验（独立实现，不共用写路径的假设）──────────────────────────────
def decode(data):
    pos = [0]

    def u(n):
        v = data[pos[0]:pos[0] + n]
        pos[0] += n
        return v

    def read_payload(tag):
        if tag == T_INT:
            return struct.unpack(">i", u(4))[0]
        if tag == T_STRING:
            return u(struct.unpack(">H", u(2))[0]).decode("utf-8")
        if tag == T_COMPOUND:
            out = {}
            while True:
                child = u(1)[0]
                if child == 0:
                    return out
                # ⚠️ 名字必须先读出来再读 payload —— 写成一行
                #    out[u(...)] = (child, read_payload(child)) 会因 Python
                #    「先算右值」而把 payload 读在名字前面，整条流错位。
                name_len = struct.unpack(">H", u(2))[0]
                key = u(name_len).decode("utf-8")
                out[key] = (child, read_payload(child))
        if tag == T_LIST:
            it = u(1)[0]
            n = struct.unpack(">i", u(4))[0]
            return (it, [read_payload(it) for _ in range(n)])
        raise ValueError("unknown tag %r" % (tag,))

    t = u(1)[0]
    name = u(struct.unpack(">H", u(2))[0]).decode("utf-8")
    assert t == T_COMPOUND and name == "", "root 不是无名 compound"
    return read_payload(t)


def main():
    raw = encode(build_root())
    blob = gzip.compress(raw, mtime=0)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(blob)

    with gzip.open(OUT, "rb") as f:
        decoded = decode(f.read())

    assert set(decoded) == {"DataVersion", "size", "entities", "blocks", "palette"}, decoded.keys()
    # 解码里 list 的值是 (item_tag, [items])；compound 的值是 (tag, payload)
    size_items = decoded["size"][1][1]
    assert size_items == list(SIZE), size_items
    palette_entries = decoded["palette"][1][1]
    pal_names = [p["Name"][1] for p in palette_entries]
    assert POOL_BLOCK in pal_names, pal_names
    pool_state = pal_names.index(POOL_BLOCK)
    pool_props = palette_entries[pool_state]["Properties"][1]
    assert pool_props["facing"][1] == "north", pool_props
    block_entries = decoded["blocks"][1][1]
    positions = [b["pos"][1][1] for b in block_entries]
    assert list(POOL) in positions, positions
    pool_block = block_entries[positions.index(list(POOL))]
    assert pool_block["state"][1] == pool_state, pool_block

    print("已写出 %s（%d 字节，解压后 %d 字节）" % (OUT_REL, len(blob), len(raw)))
    print("  尺寸 %s / 调色板 %s / 方块数 %d"
          % (list(SIZE), pal_names, len(block_entries)))
    print("  电解池：pos=%s state=%d Properties=%s"
          % (list(POOL), pool_state, pool_props))
    print("读回校验通过 OK")


if __name__ == "__main__":
    main()
