# -*- coding: utf-8 -*-
"""机床 / 车床 -> Blockbench `.bbmodel`

## 这个脚本干什么

把 `assets/unit_operations/models/block/` 里那一堆 NeoForge 复合模型
（`machine_tool_body` 是 `loader: neoforge:composite`，自己一个 elements 都没有，
真几何在 `children` 指的两个子模型里）摊成 **Blockbench 能直接打开** 的 `.bbmodel`。

## 坐标口径（照实搬，不许缩）

* **分格套**（`machine_tool/machine_tool_part_3.bbmodel` 这类）：
  元素坐标**逐字等于磁盘上那份 JSON**。它们是**格内局部坐标**（每个格子都是 [0,16]³），
  游戏 blockstate 把每个从方块摆到自己那一格，所以**这套才是能回灌游戏的**。
  （生成器 `gen_machine_tool_model.py` 的 `emit_elements` 里那句
  `"from": [sf[a] - origin[a] ...]` 就是这件事 —— `origin` = 该格的规范原点。）

* **整台拼合**（`_整台拼合.bbmodel`）：按 `MachineLayout` 的偏移表把 12 格摆开，
  坐标 = 格内局部 + 16×格偏移 ⇒ 落在 **master 那一格的规范坐标系**里。
  🔴 **不缩、不取整、不对齐**。车床那一台因此会到 `x = 44`（超出 [0,16] 甚至 [-16,32]）
  —— 那是**真的**，缩了才是错。Blockbench 能装超出 16³ 的模型；Minecraft 的
  `BlockElement$Deserializer` 才要求六个分量各在 [-16,32]（所以游戏里只能一格一格地放）。

## 贴图

base64 **内嵌**（`source` 字段）。用户手上不一定有我们的 assets 树。

## UV

元素面的 `uv` **逐字照搬**，单位是 **0..16**（= MC 的 `BlockFaceUV` 口径）。
依据：NeoForge 21.1.250 sources 里 `FaceBakery.bakeVertex` 逐字是
`sprite.getU(blockFaceUV.getU(i) / 16.0F)`，而 `getU(u) = u0 + (u1-u0)*u`
⇒ 模型里 UV 必须落在 0..16。`resolution` 因此写 16×16
（与 Blockbench 亲手存的 `create:basin_canal.bbmodel` 一致）。
⚠️ 贴图 PNG 本身可以是 96×64 这种大图：MC 把 uv 0..16 铺满**整张 sprite**，
   本工程的面板表就是靠 uv 子矩形去挑面板的 —— 大图不影响 uv 数值。
"""

import base64
import io
import json
import os
import sys
import uuid

from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "src", "main", "resources", "assets",
                      "unit_operations", "models", "block")
TEXDIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                      "unit_operations", "textures", "block")
OUT = os.path.join(ROOT, "工具", "bbmodel", "machines")

NS = "unit_operations"

# 🔴 逐字抄自 src/.../block/MachineLayout.java（只读）。
#    🔸 2026-10-04 那天曾同步成"锚点在最前排"的版本，当天随「锚点挪回后排」撤回 —— 现在就是原样。
MILL_OFFSETS = [(0, 0, 0), (-1, 0, -1), (0, 0, -1), (1, 0, -1), (-1, 0, 0),
                (1, 0, 0), (-1, 1, -1), (0, 1, -1), (1, 1, -1), (-1, 1, 0),
                (0, 1, 0), (1, 1, 0)]

LATHE_OFFSETS = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 0, 1), (1, 0, 1),
                 (2, 0, 1), (0, 1, 0), (1, 1, 0), (2, 1, 0), (0, 1, 1),
                 (1, 1, 1), (2, 1, 1)]

def load(model_id):
    with open(os.path.join(MODELS, model_id + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


def tex_path(value):
    """`unit_operations:block/machine_tool_side` -> 磁盘上那张 PNG 的绝对路径。"""
    ns, _, rest = value.partition(":")
    if not rest:
        ns, rest = NS, value
    if "/" in rest:
        rest = rest.split("/", 1)[1]
    return os.path.join(TEXDIR, rest + ".png")


def png_data_uri(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", path
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def _uuid():
    return str(uuid.uuid4())


class Piece:
    """一块要摊进 bbmodel 的子模型。"""

    def __init__(self, model_id, cell=(0, 0, 0), group=None, extra_offset=None):
        self.model_id = model_id
        self.doc = load(model_id)
        self.offset = extra_offset or tuple(16 * v for v in cell)
        self.group = group or model_id

    # ---- 贴图 ------------------------------------------------
    def resolve_slots(self):
        """面 -> 贴图槽 的槽名 -> 磁盘 PNG。返回 {槽名: png 路径}（只含用到的）。"""
        table = self.doc.get("textures", {})
        used = set()
        for el in self.doc["elements"]:
            for face in el["faces"].values():
                t = face["texture"]
                if t.startswith("#"):
                    used.add(t[1:])
        out = {}
        for key in used:
            value = table.get(key)
            seen = set()
            while isinstance(value, str) and value.startswith("#"):
                assert value[1:] not in seen, (self.model_id, key, value)
                seen.add(value[1:])
                value = table.get(value[1:])
            assert isinstance(value, str), (self.model_id, key, value)
            out[key] = tex_path(value)
        return out

    def elements(self, slot_index):
        """元素列表；`slot_index` = {槽名: 贴图数组下标}。"""
        ox, oy, oz = self.offset
        out = []
        for el in self.doc["elements"]:
            frm = [el["from"][i] + (ox, oy, oz)[i] for i in range(3)]
            to = [el["to"][i] + (ox, oy, oz)[i] for i in range(3)]
            faces = {}
            for name, face in el["faces"].items():
                t = face["texture"]
                key = t[1:] if t.startswith("#") else t
                idx = slot_index[key]
                faces[name] = {"uv": list(face["uv"]), "texture": idx}
            out.append({
                "name": el["name"],
                "from": frm,
                "to": to,
                "autouv": 0,
                "color": 0,
                "locked": False,
                "origin": [(frm[i] + to[i]) / 2 for i in range(3)],
                "faces": faces,
                "uuid": _uuid(),
                "_prefix": el["name"].split("@")[0],
            })
        return out


def build(name, pieces, ambientocclusion=False, parent="block/block"):
    """pieces: [Piece] -> bbmodel dict。"""
    # 1) 贴图去重（按 PNG 路径），保持确定性顺序
    order = []
    for pc in pieces:
        for key, path in sorted(pc.resolve_slots().items()):
            if path not in order:
                order.append(path)
    index_of = {p: i for i, p in enumerate(order)}

    # 粒子贴图 = 模型里 `particle` 槽解析出来的那张（本工程一律 = #side）
    particle_idx = 0
    for pc in pieces:
        table = pc.doc.get("textures", {})
        value = table.get("particle")
        seen = set()
        while isinstance(value, str) and value.startswith("#"):
            if value[1:] in seen:
                break
            seen.add(value[1:])
            value = table.get(value[1:])
        if isinstance(value, str):
            p = tex_path(value)
            if p in index_of:
                particle_idx = index_of[p]
                break

    textures = []
    for i, path in enumerate(order):
        fn = os.path.basename(path)
        textures.append({
            "path": fn,
            "name": fn,
            "folder": "block",
            "namespace": NS,
            "id": str(i),
            "particle": i == particle_idx,
            "mode": "bitmap",
            "saved": True,
            "uuid": _uuid(),
            "source": png_data_uri(path),
        })

    # 2) 元素 + 分组
    elements = []
    outliner = []
    for pc in pieces:
        slots = pc.resolve_slots()
        slot_index = {k: index_of[v] for k, v in slots.items()}
        els = pc.elements(slot_index)
        # 按元素名前缀分组（前缀就是结构件名：base / plinth / headstock ...）
        buckets = {}
        for el in els:
            prefix = el.pop("_prefix")
            buckets.setdefault(prefix, []).append(el["uuid"])
            elements.append(el)
        children = []
        for prefix in sorted(buckets):
            children.append({
                "name": prefix,
                "uuid": _uuid(),
                "export": True,
                "isOpen": False,
                "locked": False,
                "visibility": True,
                "autouv": 0,
                "origin": [8, 8, 8],
                "children": buckets[prefix],
            })
        outliner.append({
            "name": pc.group,
            "uuid": _uuid(),
            "export": True,
            "isOpen": False,
            "locked": False,
            "visibility": True,
            "autouv": 0,
            "origin": [8, 8, 8],
            "children": children,
        })

    return {
        "meta": {"format_version": "3.2", "model_format": "java_block",
                 "box_uv": False},
        "name": name,
        "parent": parent,
        "ambientocclusion": bool(ambientocclusion),
        "front_gui_light": False,
        "resolution": {"width": 16, "height": 16},
        "elements": elements,
        "outliner": outliner,
        "textures": textures,
    }


def emit(machine, filename, doc):
    d = os.path.join(OUT, machine)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, filename)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    els = doc["elements"]
    mn = [min(e["from"][i] for e in els) for i in range(3)]
    mx = [max(e["to"][i] for e in els) for i in range(3)]
    print("  %-46s elements=%3d groups=%2d textures=%2d bytes=%7d "
          "bounds=%s..%s" % (
              os.path.join(machine, filename), len(els), len(doc["outliner"]),
              len(doc["textures"]), os.path.getsize(path),
              [round(v, 2) for v in mn], [round(v, 2) for v in mx]))
    return path


# ═══════════════════════════════════════════════════════════════════════════
#  两台机器
# ═══════════════════════════════════════════════════════════════════════════
MACHINES = {
    "machine_tool": {"offsets": MILL_OFFSETS, "label": "卧式铣床"},
    "lathe": {"offsets": LATHE_OFFSETS, "label": "车床"},
}

# 通电版（_lit）与断电版几何**逐元素相同**，只有两处差别：
#   ① 面的贴图槽 `#power` 从 *_power_off 换成 *_power_on；
#   ② 灯那一件元素的面上多一个 `neoforge_data: {block_light: 15}`（发光标记）。
# 这里照 ① 出独立文件；② 在 bbmodel 里**没有对应字段**，如实记在报告里。
LIT_PARTS = {"machine_tool": [2, 7], "lathe": [6]}


def do_machine(machine):
    spec = MACHINES[machine]
    offs = spec["offsets"]
    print("\n== %s（%s）" % (machine, spec["label"]))

    # ---- A. 分格套：每格一个 bbmodel，坐标 = 格内局部（逐字等于磁盘 JSON）
    master_pieces = [
        Piece(machine + "_body_solid", group="机壳（body_solid）"),
        Piece(machine + "_glass", group="冷却液视窗（glass，模型里是单面 plane）"),
    ]
    emit(machine, machine + "_body.bbmodel",
         build(machine + "_body", master_pieces, ambientocclusion=False))

    lit_pieces = [
        Piece(machine + "_body_solid_lit", group="机壳（body_solid_lit，通电）"),
        Piece(machine + "_glass", group="冷却液视窗（glass）"),
    ]
    emit(machine, machine + "_body_lit.bbmodel",
         build(machine + "_body_lit", lit_pieces, ambientocclusion=False))

    for i in range(1, 12):
        emit(machine, "%s_part_%d.bbmodel" % (machine, i),
             build("%s_part_%d" % (machine, i),
                   [Piece("%s_part_%d" % (machine, i),
                          group="从方块 part=%d（格内局部坐标）" % i)]))
    for i in LIT_PARTS[machine]:
        emit(machine, "%s_part_%d_lit.bbmodel" % (machine, i),
             build("%s_part_%d_lit" % (machine, i),
                   [Piece("%s_part_%d_lit" % (machine, i),
                          group="从方块 part=%d（通电版，只有 #power 换图）" % i)]))

    # ---- 附加：会转的那一族（BER 画的，不是方块模型；坐标本来就是 master 局部）
    emit(machine, "_传动轴_BER旋转件.bbmodel",
         build(machine + "_shaft", [Piece(machine + "_shaft",
                                          group="传动轴族（BER 旋转件）")]))

    # ---- B. 整台拼合：按 MachineLayout 偏移表摆开
    pieces = [Piece(machine + "_body_solid", cell=offs[0],
                    group="master 本体 body_solid（cell 0）"),
              Piece(machine + "_glass", cell=offs[0],
                    group="master 视窗 glass（cell 0）")]
    for i in range(1, 12):
        o = offs[i]
        pieces.append(Piece("%s_part_%d" % (machine, i), cell=o,
                            group="cell %d = part_%d  偏移(dx,dy,dz)=%s"
                                  % (i, i, o)))
    emit(machine, "_整台拼合.bbmodel",
         build(machine + "_assembled", pieces, ambientocclusion=False))


def main():
    print("模型目录:", MODELS)
    print("产出目录:", OUT)
    for m in MACHINES:
        do_machine(m)
    print("\n完成。")


if __name__ == "__main__":
    main()
