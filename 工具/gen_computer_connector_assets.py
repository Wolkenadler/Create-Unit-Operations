# -*- coding: utf-8 -*-
"""
工具/gen_computer_connector_assets.py —— 数据接线柱 data_connector 资源写口（2026-12-30）。

设计真值（本文件即唯一真值；与 block/DataConnectorBlock.java 的 BOXES / HEIGHT_PX 对齐）：
  本地基形（柱身朝上 = facing=down，贴宿主顶面）：
    (5,0,5)-(11,2,11)   钢底座法兰 6×2×6
    (6,2,6)-(10,4,10)   暖瓷柱身 4×2×4
    (6,4,6)-(10,5,10)   蓝青数据识别环 4×1×4
    (7,5,7)-(9,7,9)     钢 / 蓝青接线耳 2×2×2（顶面 y=7 = 数据线锚点；总高 7 px）
  6 向 FACING（= 被贴宿主方块的那一面，照 CA SmallConnectorBlock / 我方 PowerConnectorBlock）。

写出（幂等：只写有变化的文件）：
  assets/unit_operations/textures/block/data_connector_{north,south,east,west,up,down}.png
  assets/unit_operations/models/block/data_connector.json      （单态；面 UV 绝对坐标投影）
  assets/unit_operations/models/item/data_connector.json       （parent = block/data_connector）
  assets/unit_operations/blockstates/data_connector.json       （6 向 FACING · x / y 旋转）
  data/unit_operations/loot_table/blocks/data_connector.json   （掉落自身 + survives_explosion）
  data/unit_operations/recipe/craft_data_connector.json        （铜板 + 红石 + 铁板 → 2）
  assets/unit_operations/lang/{zh_cn,en_us}.json               （追加缺失键：block/item/JEI）
  data/minecraft/tags/block/mineable/pickaxe.json              （并入 unit_operations:data_connector）

贴图审计（每张 16×16 逐像素）：
  · 每面 3–7 色、通道 ≤ 238、无孤立像素（4 邻同色）、六面两两不雷同。

跑法（工程根目录）：
    python 工具/gen_computer_connector_assets.py
"""
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from PIL import Image  # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")
BLOCK_MODELDIR = os.path.join(ASSETS, "models", "block")
ITEM_MODELDIR = os.path.join(ASSETS, "models", "item")
BLOCKSTATEDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
RECIPEDIR = os.path.join(DATA, "recipe")
LANGDIR = os.path.join(ASSETS, "lang")
PICKAXE_TAG = os.path.join(ROOT, "src", "main", "resources", "data", "minecraft",
                           "tags", "block", "mineable", "pickaxe.json")
BLOCK_JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                          "block", "DataConnectorBlock.java")

BID = "data_connector"
NS = "unit_operations:"
FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238

# 与 DataConnectorBlock.BOXES / HEIGHT_PX 同一份真值
BOXES = [
    (5, 0, 5, 11, 2, 11),   # 钢底座法兰
    (6, 2, 6, 10, 4, 10),   # 暖瓷柱身
    (6, 4, 6, 10, 5, 10),   # 蓝青识别环
    (7, 5, 7, 9, 7, 9),     # 钢 / 蓝青接线耳（顶面 y=7 = 数据线锚点）
]
HEIGHT_PX = 7

# ── 色板（冷钢蓝灰机身 + 暖瓷 + 蓝青数据识别色；全通道 ≤ 238）─────────────────
HEX = {
    "k": "#252b32",  # 深边 / 接触针
    "d": "#333c46",  # 暗钢
    "s": "#55626f",  # 钢面板（背景 / 底座下缘）
    "m": "#8795a3",  # 中间拉丝
    "l": "#b5c1cc",  # 亮拉丝
    "P": "#b0a68c",  # 暖瓷暗
    "Q": "#d3c8aa",  # 暖瓷
    "c": "#3fa7a3",  # 蓝青
    "T": "#7fe3dd",  # 亮蓝青
}


def _rows(*spec):
    """(行号, 整行) 列表 → 16 行背景 s + 指定行。"""
    g = ["s" * 16] * 16
    for r, text in spec:
        assert len(text) == 16, (r, len(text), text)
        g[r] = text
    return g


def side_face(lug_top, lug_bot, collar, stem, base_top):
    """侧面：lug top/bot 2 格（cols 7..8）、collar/stem 4 格（cols 6..9）、base 6 格（cols 5..10）。"""
    b = "ssssss"  # 底座下缘与背景同色（钢 #55626f），保持每面 ≤7 色
    return _rows(
        (9, "sssssss" + lug_top + "sssssss"),
        (10, "sssssss" + lug_bot + "sssssss"),
        (11, "ssssss" + collar + "ssssss"),
        (12, "ssssss" + stem + "ssssss"),
        (13, "ssssss" + stem + "ssssss"),
        (14, "sssss" + base_top + "sssss"),
        (15, "sssss" + b + "sssss"),
    )


def _put(g, r, x0, text):
    assert len(text) <= 16 - x0, (r, x0, text)
    row = list(g[r])
    row[x0:x0 + len(text)] = list(text)
    g[r] = "".join(row)


# 顶面（cols=x, rows=z）：底座顶环 l（cols/rows 5..10 边框）+ 识别环 c（6..9 边框）+ 接线耳顶 T 2×2（7..8）
_TOP = _rows()
for x in range(5, 11):
    _put(_TOP, 5, x, "l")
    _put(_TOP, 10, x, "l")
for z in range(6, 10):
    _put(_TOP, z, 5, "l")
    _put(_TOP, z, 10, "l")
for x in range(6, 10):
    _put(_TOP, 6, x, "c")
    _put(_TOP, 9, x, "c")
for z in range(7, 9):
    _put(_TOP, z, 6, "c")
    _put(_TOP, z, 9, "c")
for z in (7, 8):
    _put(_TOP, z, 7, "TT")

# 底面（cols=x, rows=16-z）：外圈 k（5..10 边框）+ 接触环 d（6..9 边框）+ 中心蓝青 c 2×2
_BOTTOM = _rows()
for x in range(5, 11):
    _put(_BOTTOM, 5, x, "k")
    _put(_BOTTOM, 10, x, "k")
for z in range(6, 10):
    _put(_BOTTOM, z, 5, "k")
    _put(_BOTTOM, z, 10, "k")
for x in range(6, 10):
    _put(_BOTTOM, 6, x, "d")
    _put(_BOTTOM, 9, x, "d")
for z in range(7, 9):
    _put(_BOTTOM, z, 6, "d")
    _put(_BOTTOM, z, 9, "d")
for z in (7, 8):
    _put(_BOTTOM, z, 7, "cc")

# 四个侧面：细节各不相同（lug / collar / stem / base 高度带各有一处变化 ⇒ 六面不雷同）
SIDE_NORTH = side_face("TT", "cc", "ccTT", "QPPQ", "llmmll")
SIDE_SOUTH = side_face("cc", "TT", "TTcc", "QPPQ", "llmmll")
SIDE_EAST = side_face("TT", "cc", "ccTT", "PPQQ", "mmllmm")
SIDE_WEST = side_face("cc", "TT", "TTcc", "PPQQ", "mmllmm")

FACE_GRIDS = {
    "north": SIDE_NORTH,
    "south": SIDE_SOUTH,
    "east": SIDE_EAST,
    "west": SIDE_WEST,
    "up": _TOP,
    "down": _BOTTOM,
}


# ── 贴图审计 ─────────────────────────────────────────────────────────────────

def hexc(ch):
    h = HEX[ch]
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def audit_grid(name, g):
    assert len(g) == 16 and all(len(r) == 16 for r in g), (name, "不是 16×16")
    colors = set()
    maxch = 0
    for row in g:
        for ch in row:
            assert ch in HEX, (name, "未知色字符", ch)
            rgb = hexc(ch)
            maxch = max(maxch, *rgb)
            colors.add(rgb)
    assert maxch <= MAXLUM, (name, "通道 > 238", maxch)
    assert 3 <= len(colors) <= 7, (name, "色数不在 3..7", len(colors))
    iso = []
    for y in range(16):
        for x in range(16):
            c = g[y][x]
            ok = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16 and g[ny][nx] == c:
                    ok = True
                    break
            if not ok:
                iso.append((x, y, c))
    assert not iso, (name, "孤立像素", iso[:6], len(iso))
    return {"colors": len(colors), "maxch": maxch}


def audit_all_faces():
    stats = {}
    for f in FACES:
        stats[f] = audit_grid("%s/%s" % (BID, f), FACE_GRIDS[f])
    sigs = {f: tuple(FACE_GRIDS[f]) for f in FACES}
    assert len(set(sigs.values())) == 6, "六面贴图存在雷同"
    return stats


# ── PNG / JSON ──────────────────────────────────────────────────────────────

def grid_to_rgb(grid):
    im = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), hexc(grid[y][x]))
    return im


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


# ── 几何（与 gen_power_connector_assets.py / gen_v5_blocks_assets.py 同口径）──

def face_uv_rect(b, face):
    x0, y0, z0, x1, y1, z1 = b
    if face == "north":
        return [x1, 16 - y1, x0, 16 - y0]
    if face == "south":
        return [16 - x0, 16 - y1, 16 - x1, 16 - y0]
    if face == "west":
        return [z0, 16 - y1, z1, 16 - y0]
    if face == "east":
        return [16 - z1, 16 - y1, 16 - z0, 16 - y0]
    if face == "up":
        return [x0, z0, x1, z1]
    return [x0, 16 - z1, x1, 16 - z0]


def face_covered(boxes, self_i, face, b):
    x0, y0, z0, x1, y1, z1 = b
    if face == "north":
        plane, axis, sign = z0, 2, -1
        r1, r2 = (x0, x1), (y0, y1)
    elif face == "south":
        plane, axis, sign = z1, 2, 1
        r1, r2 = (x0, x1), (y0, y1)
    elif face == "west":
        plane, axis, sign = x0, 0, -1
        r1, r2 = (z0, z1), (y0, y1)
    elif face == "east":
        plane, axis, sign = x1, 0, 1
        r1, r2 = (z0, z1), (y0, y1)
    elif face == "down":
        plane, axis, sign = y0, 1, -1
        r1, r2 = (x0, x1), (z0, z1)
    else:
        plane, axis, sign = y1, 1, 1
        r1, r2 = (x0, x1), (z0, z1)
    w = r1[1] - r1[0]
    h = r2[1] - r2[0]
    grid = [[False] * h for _ in range(w)]
    for j, ob in enumerate(boxes):
        if j == self_i:
            continue
        lo, hi = ob[axis], ob[axis + 3]
        blocks = (lo <= plane < hi) if sign > 0 else (hi >= plane > lo)
        if not blocks:
            continue
        if axis == 2:
            o1, o2 = (ob[0], ob[3]), (ob[1], ob[4])
        elif axis == 0:
            o1, o2 = (ob[2], ob[5]), (ob[1], ob[4])
        else:
            o1, o2 = (ob[0], ob[3]), (ob[2], ob[5])
        a0, a1 = max(o1[0], r1[0]), min(o1[1], r1[1])
        b0, b1 = max(o2[0], r2[0]), min(o2[1], r2[1])
        for u in range(a0, a1):
            for v in range(b0, b1):
                grid[u - r1[0]][v - r2[0]] = True
    return all(all(col) for col in grid)


def build_elements(boxes):
    elements = []
    for i, b in enumerate(boxes):
        faces = {}
        for face in FACES:
            if face_covered(boxes, i, face, b):
                continue
            faces[face] = {"uv": face_uv_rect(b, face), "texture": "#" + face}
        assert faces, "盒#%d 全部面被遮住: %s" % (i, boxes)
        elements.append({"from": list(b[:3]), "to": list(b[3:]), "faces": faces})
    return elements


def block_model():
    norm = [tuple(int(v) for v in b) for b in BOXES]
    elements = build_elements(norm)
    texs = {f: NS + "block/%s_%s" % (BID, f) for f in FACES}
    texs = dict(particle=texs["north"], **texs)
    return {
        "parent": "block/block",
        "ambientocclusion": False,
        "textures": texs,
        "elements": elements,
    }


# 6 向 FACING（= 被贴宿主方块的那一面；本地基形 facing=down = 柱身朝上）。
# 与 PowerConnectorBlock / DataConnectorBlock.rotateBox 逐向对应。
FACING_ROT = {
    "down": {},
    "up": {"x": 180},
    "north": {"x": 270},
    "south": {"x": 90},
    "west": {"x": 270, "y": 270},
    "east": {"x": 270, "y": 90},
}


def blockstate():
    out = {}
    for facing, rot in FACING_ROT.items():
        v = {"model": NS + "block/" + BID}
        v.update(rot)
        out["facing=" + facing] = v
    return {"variants": out}


def loot_table():
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "rolls": 1,
                "bonus_rolls": 0,
                "entries": [{"type": "minecraft:item", "name": NS + BID}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }
        ],
    }


def recipe():
    return {
        "type": "minecraft:crafting_shaped",
        "pattern": [" C ", " R ", " I "],
        "key": {
            "C": {"item": "create:copper_sheet"},
            "R": {"item": "minecraft:redstone"},
            "I": {"item": "create:iron_sheet"},
        },
        "result": {"id": NS + BID, "count": 2},
    }


def check_java_truth():
    """生成器真值与 DataConnectorBlock.java 的 HEIGHT_PX / BOXES 对齐（防两处漂移）。"""
    src = open(BLOCK_JAVA, encoding="utf-8").read()
    m = re.search(r"HEIGHT_PX\s*=\s*(\d+)\s*;", src)
    assert m and int(m.group(1)) == HEIGHT_PX, ("HEIGHT_PX 与 Java 不一致", m.group(1) if m else None)
    body = re.search(r"BOXES\s*=\s*\{(.*?)\};", src, re.S)
    assert body, "解析不到 DataConnectorBlock.BOXES"
    jboxes = [tuple(int(v) for v in grp.split(",")) for grp in
              re.findall(r"\{(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*)\}", body.group(1))]
    assert jboxes == [tuple(b) for b in BOXES], ("BOXES 与 Java 不一致", jboxes)
    assert max(b[4] for b in BOXES) == HEIGHT_PX, "HEIGHT_PX 应等于最高盒顶面 y"


# ── lang ────────────────────────────────────────────────────────────────────

TEXT_KEYS = [
    ("block.unit_operations." + BID, "数据接线柱", "Data Connector"),
    ("item.unit_operations." + BID, "数据接线柱", "Data Connector"),
    ("jei.unit_operations.info." + BID + ".1",
     "数据接线柱（计算机数据网络专用，6 向表面贴装小接线柱）：可贴在终端 / 机柜 / 任意实体方块的任意一面（地面 / 天花 / 四侧）。终端 / 机柜 / 数据接线柱任意两者 6 邻接即自动成边；接线柱之间先合成数据线轴（空线轴 createaddition:spool + 4 根数据线），手持数据线轴右键 A 选起点 → 右键 B 一次只连这一对（≤32 格、每柱 ≤6 条、组件 ≤512 节点；生存消耗 1 个数据线轴并返还 1 个空线轴）；空线轴右键已连两端拆链并返还 1 个数据线轴；空手 / 空线轴 / 已装线轴潜行右键接线柱拆该柱全部并返还数据线轴。不注册任何 FE / 物品能力；无 BE。配方：铜板 + 红石 + 铁板 → 2。",
     "Data Connector (small surface-mounted connector for the computer data network, 6-way facing): mounts on any solid face (floor / ceiling / four sides) of terminals, cabinets or any solid block. Terminal / cabinet / connector form automatic edges when 6-adjacent. To link connectors, first craft data cable spools (empty spool createaddition:spool + 4 data cables); hold a data cable spool, right-click A to pick a start, then right-click B to link that single pair (<=32 blocks, <=6 links per connector, <=512 nodes per component; Survival consumes 1 data cable spool and returns 1 empty spool). Right-click a linked pair with an empty spool to cut it and return 1 data cable spool; sneak+right-click (empty hand, empty spool, or loaded spool) cuts all links at that connector and returns data cable spools. Exposes no FE or item capability; no block entity. Recipe: copper sheet + redstone + iron sheet -> 2."),
]


def lang_entries():
    return {
        "zh_cn.json": [(k, z) for k, z, _ in TEXT_KEYS],
        "en_us.json": [(k, e) for k, _, e in TEXT_KEYS],
    }


def lang_append(raw, entries):
    data = json.loads(raw)
    missing = [(k, v) for k, v in entries if k not in data]
    if not missing:
        return raw, []
    stripped = raw.rstrip()
    assert stripped.endswith("}"), "lang 文件应以 } 结尾"
    body = stripped[:-1].rstrip()
    sep = "" if body.endswith("{") else ","
    lines = ["  %s: %s" % (json.dumps(k, ensure_ascii=False), json.dumps(v, ensure_ascii=False))
             for k, v in missing]
    new_text = body + sep + "\n" + ",\n".join(lines) + "\n}\n"
    assert json.loads(new_text) == dict(data, **dict(missing))
    return new_text, [k for k, _ in missing]


# ── 构建 / 写盘 ─────────────────────────────────────────────────────────────

def build():
    check_java_truth()
    stats = audit_all_faces()
    files = {}
    for f in FACES:
        files[os.path.join(TEXDIR, "%s_%s.png" % (BID, f))] = png_bytes(grid_to_rgb(FACE_GRIDS[f]))
    model = block_model()
    # 模型自检：每个 element 1..6 面、UV 全在 0..16
    for el in model["elements"]:
        assert 1 <= len(el["faces"]) <= 6
        for face, fd in el["faces"].items():
            assert face in FACES
            assert all(0 <= uv <= 16 for uv in fd["uv"]), (face, fd["uv"])
    files[os.path.join(BLOCK_MODELDIR, BID + ".json")] = json_bytes(model)
    files[os.path.join(ITEM_MODELDIR, BID + ".json")] = json_bytes({"parent": NS + "block/" + BID})
    files[os.path.join(BLOCKSTATEDIR, BID + ".json")] = json_bytes(blockstate())
    files[os.path.join(LOOTDIR, BID + ".json")] = json_bytes(loot_table())
    files[os.path.join(RECIPEDIR, "craft_" + BID + ".json")] = json_bytes(recipe())
    return files, lang_entries(), stats


def write_if_changed(path, data):
    if os.path.isfile(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def main():
    files, lang, stats = build()
    files2, lang2, stats2 = build()
    assert files == files2 and lang == lang2, "生成器非确定性"

    written = 0
    unchanged = 0
    for path in sorted(files):
        if write_if_changed(path, files[path]):
            written += 1
        else:
            unchanged += 1
    assert written == 0 or unchanged >= 0

    inserted = {}
    for fn, entries in lang.items():
        path = os.path.join(LANGDIR, fn)
        with io.open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        new_text, added = lang_append(raw, entries)
        if added:
            with io.open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new_text)
        inserted[fn] = added

    pdata = {"replace": False, "values": []}
    if os.path.isfile(PICKAXE_TAG):
        with io.open(PICKAXE_TAG, encoding="utf-8") as f:
            pdata = json.load(f)
    values = pdata.get("values") or []
    full = NS + BID
    p_changed = False
    if full not in values:
        values.append(full)
        pdata["values"] = values
        write_if_changed(PICKAXE_TAG, json_bytes(pdata))
        p_changed = True

    print("data_connector assets: %d written / %d unchanged; lang added zh=%d en=%d; pickaxe %s"
          % (written, unchanged, len(inserted["zh_cn.json"]), len(inserted["en_us.json"]),
             "updated" if p_changed else "already ok"))
    for f in FACES:
        print("  %-5s colors=%d maxch=%d" % (f, stats[f]["colors"], stats[f]["maxch"]))


if __name__ == "__main__":
    main()
