# -*- coding: utf-8 -*-
"""
工具/gen_power_connector_assets.py —— 高压 / 特高压电力连接器 + 两种导线 资源写口（2026-12-29）。

设计真值（只读）：
  预览/电力连接器-20261229/_work/power_connectors/parts.py      两件连接器：盒表 + 六面 16×16 字符画贴图
      pid = hv_connector（高压 16,384 FE/t · 11 盒 · 底座 12×12 第 3 版）
            uhv_connector（特高压 65,536 FE/t · 18 盒）
  预览/电力连接器-20261229/gen_index.py                         两枚导线图标（HV_WIRE_ROWS / UHV_WIRE_ROWS / WIRE_PAL）

写出（src/main/resources/ 下；幂等：只写有变化的文件）：
  assets/unit_operations/textures/block/<bid>_{north,south,east,west,up,down}.png
  assets/unit_operations/textures/item/{hv_wire,uhv_wire}.png          （16×16 RGBA 透明底）
  assets/unit_operations/textures/item/{hv_wire_spool,uhv_wire_spool}.png（2026-12-31 线轴化；16×16 RGBA 透明底）
  assets/unit_operations/models/block/<bid>.json                      （单态；面 UV 绝对坐标投影，north/south 反写 u 端点）
  assets/unit_operations/models/item/<bid>.json                       （parent = block/<bid>）
  assets/unit_operations/models/item/{hv_wire,uhv_wire,hv_wire_spool,uhv_wire_spool}.json（item/generated）
  assets/unit_operations/blockstates/<bid>.json                       （6 向 FACING 变体 · x / y 旋转 · 照 CA connector.json 写法）
  data/unit_operations/loot_table/blocks/<bid>.json                   （掉落自身 + survives_explosion）
  data/unit_operations/recipe/craft_{hv_connector,hv_wire,uhv_wire,uhv_connector}.json
  assets/unit_operations/lang/{zh_cn,en_us}.json                      （追加缺失键：block.*/item.*/tooltip.*/message.*）
  data/minecraft/tags/block/mineable/pickaxe.json                     （并入 unit_operations:hv_connector / uhv_connector）
  2026-12-31 线轴化 / R2（参考 CA 圆盘线轴重绘）：HV / UHV 导线轴贴图为圆盘线轴（上/下圆凸缘 +
  横向绕线桶 + 黄铜箍/轮毂），由本生成器内嵌真值生成（与 预览/导线与数据线线轴-R2-20261231/ 逐字节一致）；
  data_cable / data_cable_spool 的贴图真值在 工具/gen_computer_v6_assets.py。

几何口径与 工具/gen_v5_blocks_assets.py 完全一致：
  · face_uv_rect：MC FaceBakery 的 north/south u 轴与预览 _corners 相反 ⇒ north/south 的 u 端点反写
    （east/west/up/down 不动），游戏内像素才与预览逐像素一致；
  · normalize_boxes：把「部分重叠」的盒子沿彼此边界切成子盒（体积并集不变、UV 仍是绝对坐标子矩形），
    满足 工具/check_model_solid.py（穿模 ≤ 容差：整盒包含 ≥ 0.90 才放行）；
  · build_elements：完全被遮住的面不写；整个被埋的 element 丢掉（check_model_faces：每个 element 1..6 面）。

跑法（工程根目录）：
    python 工具/gen_power_connector_assets.py
"""
import io
import json
import os
import sys
from functools import lru_cache

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

PREVIEW = os.path.join(ROOT, "预览", "电力连接器-20261229")
PARTS_PY = os.path.join(PREVIEW, "_work", "power_connectors", "parts.py")
GEN_INDEX_PY = os.path.join(PREVIEW, "gen_index.py")
if os.path.join(PREVIEW, "_shared") not in sys.path:
    sys.path.insert(0, os.path.join(PREVIEW, "_shared"))

import importlib.util  # noqa: E402

from PIL import Image  # noqa: E402

import gen_fab_items as F  # noqa: E402  （2026-12-30 导线图标：CreateAddition 线股模板）

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")
TEXITEM = os.path.join(ASSETS, "textures", "item")
BLOCK_MODELDIR = os.path.join(ASSETS, "models", "block")
ITEM_MODELDIR = os.path.join(ASSETS, "models", "item")
BLOCKSTATEDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
RECIPEDIR = os.path.join(DATA, "recipe")
LANGDIR = os.path.join(ASSETS, "lang")
PICKAXE_TAG = os.path.join(ROOT, "src", "main", "resources", "data", "minecraft",
                           "tags", "block", "mineable", "pickaxe.json")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
NS = "unit_operations:"

# ── 读取设计真值（预览 parts.py / gen_index.py）─────────────────────────────


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_parts():
    mod = _load("pc_parts_truth", PARTS_PY)
    parts = {p["pid"]: p for p in mod.SPECIAL}
    assert set(parts) == {"hv_connector", "uhv_connector"}, sorted(parts)
    return mod, parts


def load_wire_icons():
    mod = _load("pc_gen_index_truth", GEN_INDEX_PY)
    return mod


# ── 颜色 / JSON / PNG ────────────────────────────────────────────────────────

def hexc238(c):
    """#rrggbb → (r,g,b)，逐通道夹到 238（贴图通道 ≤238 铁律）。"""
    assert isinstance(c, str) and len(c) == 7 and c[0] == "#", c
    return tuple(min(MAXLUM, int(c[i:i + 2], 16)) for i in (1, 3, 5))


def grid_to_rgb(grid, label):
    assert len(grid) == 16 and all(len(r) == 16 for r in grid), "不是 16×16 网格: %s" % label
    im = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), hexc238(grid[y][x]))
    return im


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


# ── 几何（与 gen_v5_blocks_assets.py 同口径）─────────────────────────────────

def face_uv_rect(b, face):
    """盒子面 → 16×16 贴图取图矩形 [u1,v1,u2,v2]（north/south 的 u 端点反写，抵消 MC FaceBakery u 轴）。"""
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
    return [x0, 16 - z1, x1, 16 - z0]   # down


def face_covered(boxes, self_i, face, b):
    """该盒子的这一面是否被同件其它盒子完全遮住（与预览 render._covered 逐字同口径）。"""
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


def build_elements(boxes, drop_hidden=False):
    elements = []
    for i, b in enumerate(boxes):
        faces = {}
        for face in FACES:
            if face_covered(boxes, i, face, b):
                continue
            faces[face] = {"uv": face_uv_rect(b, face), "texture": "#" + face}
        if not faces:
            if drop_hidden:
                continue
            assert faces, "盒#%d 全部面被遮住: %s" % (i, boxes)
        elements.append({"from": list(b[:3]), "to": list(b[3:]), "faces": faces})
    assert elements, "盒表全部被遮住: %s" % (boxes,)
    return elements


CONTAIN_FRAC = 0.90


def _box_vol(b):
    return float(b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2])


def _box_inter_frac(a, b):
    lo = [max(a[i], b[i]) for i in range(3)]
    hi = [min(a[i + 3], b[i + 3]) for i in range(3)]
    ov = [hi[i] - lo[i] for i in range(3)]
    if any(v <= 0 for v in ov):
        return 0.0
    iv = float(ov[0]) * ov[1] * ov[2]
    small = min(_box_vol(a), _box_vol(b))
    return iv / small if small > 0 else 1.0


def _split_box_by(box, other):
    out = []
    segs = []
    for ax in range(3):
        lo, hi = box[ax], box[ax + 3]
        cuts = sorted(c for c in (other[ax], other[ax + 3]) if lo < c < hi)
        pts = [lo] + cuts + [hi]
        segs.append(list(zip(pts, pts[1:])))
    for (x0, x1) in segs[0]:
        for (y0, y1) in segs[1]:
            for (z0, z1) in segs[2]:
                out.append((x0, y0, z0, x1, y1, z1))
    return out


@lru_cache(maxsize=None)
def _normalize_boxes_cached(boxes):
    out = [tuple(b) for b in boxes]
    for _guard in range(500):
        bad = None
        n = len(out)
        for i in range(n):
            for j in range(i + 1, n):
                frac = _box_inter_frac(out[i], out[j])
                if 0.0 < frac < CONTAIN_FRAC:
                    bad = (i, j)
                    break
            if bad:
                break
        if bad is None:
            break
        i, j = bad
        old = out
        repl = {
            i: _split_box_by(old[i], old[j]),
            j: _split_box_by(old[j], old[i]),
        }
        out = []
        seen = set()
        for k, box in enumerate(old):
            for nb in repl.get(k, [box]):
                if nb not in seen:
                    seen.add(nb)
                    out.append(nb)
    else:
        raise AssertionError("穿模消解不收敛: %s" % (boxes,))
    return tuple(out)


def normalize_boxes(boxes):
    raw = tuple(tuple(int(v) for v in b) for b in boxes)
    return list(_normalize_boxes_cached(raw))


# ── 模型 / 掉落表 ────────────────────────────────────────────────────────────

def connector_model(bid, boxes):
    norm = normalize_boxes(boxes)
    elements = build_elements(norm, drop_hidden=True)
    texs = {f: NS + "block/%s_%s" % (bid, f) for f in FACES}
    texs = dict(particle=texs["north"], **texs)
    return {
        "parent": "block/block",
        "ambientocclusion": False,
        "textures": texs,
        "elements": elements,
    }


# 6 向 FACING（= 被贴宿主方块的那一面，= 点击面反向，照 CA SmallConnectorBlock）。
# 本地基形 = 柱身朝上 = facing=down（贴方块顶面）；其余五向用 MC blockstate 的 x / y 旋转变体：
#   MC BlockModelRotation：先绕 X 转 -x、再绕 Y 转 -y（与 CA blockstates/connector.json 同一写法）。
# 与 PowerConnectorBlock.rotateBox（VoxelShape）逐向对应。
FACING_ROT = {
    "down": {},                                   # 无旋转（柱身朝上 +Y）
    "up": {"x": 180},                             # 柱身朝下 -Y
    "north": {"x": 270},                          # 柱身朝 +Z（南）
    "south": {"x": 90},                           # 柱身朝 -Z（北）
    "west": {"x": 270, "y": 270},                 # 柱身朝 +X（东）
    "east": {"x": 270, "y": 90},                  # 柱身朝 -X（西）
}


def connector_blockstate(bid):
    out = {}
    for facing, rot in FACING_ROT.items():
        v = {"model": NS + "block/" + bid}
        v.update(rot)
        out["facing=" + facing] = v
    return out


def loot_table(bid):
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "rolls": 1,
                "bonus_rolls": 0,
                "entries": [
                    {
                        "type": "minecraft:item",
                        "name": NS + bid,
                    }
                ],
                "conditions": [
                    {
                        "condition": "minecraft:survives_explosion",
                    }
                ],
            }
        ],
    }


# ── 名称 / 配方 / lang ───────────────────────────────────────────────────────

NAMES = {
    "hv_connector": ("高压电力连接器", "High-Voltage Power Connector"),
    "uhv_connector": ("特高压电力连接器", "Ultra-High-Voltage Power Connector"),
}
WIRE_NAMES = {
    "hv_wire": ("高压导线", "High-Voltage Wire"),
    "uhv_wire": ("特高压导线", "Ultra-High-Voltage Wire"),
}
# 2026-12-31 线轴化：已装线轴的连接物品（空线轴 = createaddition:spool；贴图由美术落位）
SPOOL_NAMES = {
    "hv_wire_spool": ("高压导线轴", "High-Voltage Wire Spool"),
    "uhv_wire_spool": ("特高压导线轴", "Ultra-High-Voltage Wire Spool"),
}

# 文案键（zh, en）
TEXT_KEYS = [
    ("tooltip.unit_operations.power_connector.title", "电力连接器", "Power Connector"),
    ("tooltip.unit_operations.power_connector.rated",
     "电压等级 %s · 额定 %s FE/t · 导线 ≤ %s 格 · ≤ %s 链接/端",
     "%s · rated %s FE/t · wire ≤ %s blocks · ≤ %s links/end"),
    ("tooltip.unit_operations.power_connector.flow",
     "本刻送入 %s FE/t · 抽出 %s FE/t", "Delivering %s FE/t · pulling %s FE/t"),
    ("tooltip.unit_operations.power_connector.state", "状态：%s", "State: %s"),
    ("message.unit_operations.power_connector.start_selected",
     "已选起点 (%s, %s, %s)（%s）：%s 秒内手持同类导线轴右键另一个连接器建链（一次仅连这一对），或手持空线轴右键另一端点拆链；再次右键自己取消",
     "Start (%s, %s, %s) (%s) selected: within %s s, right-click another connector with the matching wire spool to link (one pair only), or right-click another endpoint with an empty spool to unlink; click it again to cancel"),
    ("message.unit_operations.power_connector.start_cancelled", "已取消起点选择", "Start selection cancelled"),
    ("message.unit_operations.power_connector.connected",
     "已连接（%s）：本次仅建立这一对链接，下次连接请重新选点；生存模式消耗 1 个导线轴并返还 1 个空线轴",
     "Linked (%s): this pair only — select a new start for the next connection; in Survival, 1 wire spool is consumed and 1 empty spool is returned"),
    ("message.unit_operations.power_connector.disconnected",
     "已断开该链接并返还 1 个%s", "Link removed; 1 %s returned"),
    ("message.unit_operations.power_connector.cut_all",
     "已拆除 %s 条链接并返还导线轴", "Cut %s link(s); wire spools refunded"),
    ("message.unit_operations.power_connector.no_links", "该连接器没有链接", "This connector has no links"),
    ("message.unit_operations.power_connector.invalid_start",
     "起点已失效，请重新选择起点", "Start is no longer valid; select a start again"),
    ("message.unit_operations.power_connector.rejected.type_mismatch",
     "导线轴与连接器电压等级不符（分型不互连）：%s 不能连 %s",
     "Wire spool and connector voltage tiers do not match (HV and UHV do not interconnect): %s cannot connect to %s"),
    ("message.unit_operations.power_connector.rejected.too_long",
     "导线过长：%s 格 > %s 格", "Wire too long: %s > %s blocks"),
    ("message.unit_operations.power_connector.rejected.links_full",
     "该连接器链接已满（%s/%s）", "Connector link slots full (%s/%s)"),
    ("message.unit_operations.power_connector.rejected.self",
     "不能连接同一个连接器", "Cannot link a connector to itself"),
    ("message.unit_operations.power_connector.status",
     "%s · 额定 %s FE/t · 跨距 ≤ %s 格 · ≤ %s 链接/端 · 状态 %s · 当前 %s FE/t · 链接 %s/%s",
     "%s · rated %s FE/t · span ≤ %s blocks · ≤ %s links/end · state %s · now %s FE/t · links %s/%s"),
    ("message.unit_operations.power_connector.state.unlinked", "未连", "Unlinked"),
    ("message.unit_operations.power_connector.state.no_source", "无源", "No source"),
    ("message.unit_operations.power_connector.state.no_sink", "无受电", "No sink"),
    ("message.unit_operations.power_connector.state.transfer", "运行", "Transferring"),
    ("message.unit_operations.power_connector.state.saturated", "满载", "Saturated"),
]


def recipes():
    """6 条合成配方（vanilla crafting_shaped；材料全为既有物品 / Create 板材；含 2 条导线轴）。"""
    return {
        # 高压连接器：暖瓷瓷柱 + 紫铜板 + 铁板（12×12 镀锌钢底座 + 瓷 + 铜）
        "craft_hv_connector": {
            "type": "minecraft:crafting_shaped",
            "pattern": [" P ", " C ", " I "],
            "key": {
                "P": {"item": NS + "v5k_column_porcelain"},
                "C": {"item": "create:copper_sheet"},
                "I": {"item": "create:iron_sheet"},
            },
            "result": {"id": NS + "hv_connector", "count": 1},
        },
        # 高压导线 ×4：两块紫铜板（铜芯）
        "craft_hv_wire": {
            "type": "minecraft:crafting_shaped",
            "pattern": ["CC"],
            "key": {"C": {"item": "create:copper_sheet"}},
            "result": {"id": NS + "hv_wire", "count": 4},
        },
        # 特高压导线 ×2：高压导线 + 金板（金 / 琥珀均压环）
        "craft_uhv_wire": {
            "type": "minecraft:crafting_shaped",
            "pattern": ["HGH"],
            "key": {
                "H": {"item": NS + "hv_wire"},
                "G": {"item": "create:golden_sheet"},
            },
            "result": {"id": NS + "uhv_wire", "count": 2},
        },
        # 2026-12-31 导线轴：4 根导线围 1 个 Create Addition 空线轴 → 1 个已装线轴
        "craft_hv_wire_spool": {
            "type": "minecraft:crafting_shaped",
            "category": "redstone",
            "pattern": [" W ", "WSW", " W "],
            "key": {
                "W": {"item": NS + "hv_wire"},
                "S": {"item": "createaddition:spool"},
            },
            "result": {"id": NS + "hv_wire_spool", "count": 1},
        },
        "craft_uhv_wire_spool": {
            "type": "minecraft:crafting_shaped",
            "category": "redstone",
            "pattern": [" W ", "WSW", " W "],
            "key": {
                "W": {"item": NS + "uhv_wire"},
                "S": {"item": "createaddition:spool"},
            },
            "result": {"id": NS + "uhv_wire_spool", "count": 1},
        },
        # 特高压连接器：高压连接器升级（铜 + 瓷 + 重钢底座）
        "craft_uhv_connector": {
            "type": "minecraft:crafting_shaped",
            "pattern": ["CPC", " H ", "III"],
            "key": {
                "C": {"item": "create:copper_sheet"},
                "P": {"item": NS + "v5k_column_porcelain"},
                "H": {"item": NS + "hv_connector"},
                "I": {"item": "create:iron_sheet"},
            },
            "result": {"id": NS + "uhv_connector", "count": 1},
        },
    }


def lang_entries():
    """返回 {'zh_cn.json': [(key,val)...], 'en_us.json': [...]}。"""
    zh = []
    en = []
    for bid, (z, e) in NAMES.items():
        zh.append(("block.unit_operations." + bid, z))
        en.append(("block.unit_operations." + bid, e))
        zh.append(("item.unit_operations." + bid, z))
        en.append(("item.unit_operations." + bid, e))
    for wid, (z, e) in WIRE_NAMES.items():
        zh.append(("item.unit_operations." + wid, z))
        en.append(("item.unit_operations." + wid, e))
    for sid, (z, e) in SPOOL_NAMES.items():
        zh.append(("item.unit_operations." + sid, z))
        en.append(("item.unit_operations." + sid, e))
    for k, z, e in TEXT_KEYS:
        zh.append((k, z))
        en.append((k, e))
    return {"zh_cn.json": zh, "en_us.json": en}


def lang_append(raw, entries):
    """只在 raw 末尾 `}` 前插入缺失键，保留既有字节不动；返回 (new_text, added_keys)。"""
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


# ── 构建（纯内存；幂等基础）─────────────────────────────────────────────────

# 2026-12-30 导线立体化实装（预览/金属类物品贴图-20261230/proposed）：
# hv_wire = CreateAddition copper_wire 线股网格 + 深石墨绝缘/紫铜色板；
# uhv_wire = electrum_wire 线股网格 + 深枪灰银亮高光带 + 琥珀金环 + 紫铜压箍。
WIRE_ICON_SPECS = {
    "hv_wire": (
        F.COPPER_WIRE_RANKS,
        ((28, 32, 38), (51, 59, 70), (70, 80, 94),
         (104, 115, 130), (207, 131, 83), (230, 168, 122)),
        None,
    ),
    "uhv_wire": (
        F.ELECTRUM_WIRE_RANKS,
        ((28, 32, 38), (63, 71, 80), (91, 101, 112), (63, 71, 80),
         (185, 195, 205), (185, 195, 205), (185, 195, 205), (185, 195, 205)),
        {(2, 8): (232, 184, 79), (3, 8): (232, 184, 79),
         (2, 9): (201, 150, 47), (3, 9): (201, 150, 47),
         (4, 12): (207, 131, 83), (5, 12): (207, 131, 83)},
    ),
}

# ── 2026-12-31 线轴化 R2：HV / UHV 圆盘线轴贴图真值（参考 CA 圆盘线轴剪影，原创绘制）──
# 16×16 内 14 行圆盘线轴（1px 透明边），宽序列 4-8-10-12 | 10-8-8-8-8-10 | 12-10-8-4：
#   上圆凸缘 4 行（顶行 4px 圆角用材质色，无孤立描边）→ 黄铜箍 1 行（10px）→ 横向绕线桶 4 行
#   （8px：上两行主股 + 下两行副股）→ 黄铜箍 1 行（10px）→ 下圆凸缘 4 行（12→10→8→4px）。
# 参照 Create Addition 真实图标（copper_spool / electrum_spool 圆盘形）的观感，像素独立绘制。
# 与 预览/导线与数据线线轴-R2-20261231/ 逐字节一致；data_cable / data_cable_spool 在 gen_computer_v6_assets.py。
SPOOL_PALETTES = {
    "hv_wire_spool": {
        "e": (28, 32, 38), "s": (70, 80, 94), "m": (104, 115, 130), "S": (152, 165, 181),
        "b": (142, 106, 40), "B": (201, 150, 47), "H": (232, 184, 79),
        "c": (207, 131, 83), "C": (230, 168, 122),
    },
    "uhv_wire_spool": {
        "e": (28, 32, 38), "d": (46, 54, 64), "m": (63, 71, 80), "D": (126, 139, 153),
        "b": (184, 134, 43), "g": (232, 184, 79),
        "w": (110, 37, 51), "r": (142, 47, 63), "R": (196, 84, 94),
    },
}

# R2 圆盘线轴：14 行紧凑行（4-8-10-12 | 10-8-8-8-8-10 | 12-10-8-4），由 _spool_place 居中放进 16 宽。
SPOOL_COMPACT_ROWS = {
    "hv_wire_spool": [
        "mSSm", "eSmmmmSe", "eSmmHHmmSe", "eSmmmBBmmmSe", "eBBBBBBBBe",
        "eCCccsse", "eccCccse", "emSSssse", "emmsssse",
        "ebbBBBBbbe", "esmmmmmmmmse", "esmmmmmmse", "esmmmmse", "mssm",
    ],
    "uhv_wire_spool": [
        "mDDm", "eDmmmmDe", "eDmmggmmDe", "eDmmmbbmmmDe", "egggggggge",
        "eRRrrwwe", "errRrwwe", "egggggbe", "egggbbbe",
        "ebbggggbbe", "eDDmmmmmmDDe", "emmmmmmmme", "emmmmmme", "mddm",
    ],
}


def _spool_place(t):
    """在 16 宽画布中水平居中放置 4/8/10/12px 的行（R2 圆盘线轴剪影）。"""
    assert len(t) in (4, 8, 10, 12), (len(t), t)
    x0 = (16 - len(t)) // 2
    return "." * x0 + t + "." * (16 - len(t) - x0)


def spool_grid(spool_id):
    """HV / UHV 圆盘线轴 16 行字符网格（键为单字符色号）。"""
    if spool_id not in SPOOL_COMPACT_ROWS:
        raise KeyError(spool_id)
    rows = ["................"] + [_spool_place(r) for r in SPOOL_COMPACT_ROWS[spool_id]] + ["................"]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (spool_id, [len(r) for r in rows])
    return rows


def make_spool_icon(spool_id):
    """线轴物品图标（16×16 RGBA 透明底；与预览 approved 逐字节一致）。"""
    grid = spool_grid(spool_id)
    pal = SPOOL_PALETTES[spool_id]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            c = pal[ch]
            px[x, y] = (c[0], c[1], c[2], 255)
    return im


def build():
    parts_mod, parts = load_parts()
    files = {}

    for pid in ("hv_connector", "uhv_connector"):
        p = parts[pid]
        raw = p["tex"](None)
        assert set(raw) == set(FACES), pid
        for f in FACES:
            im = grid_to_rgb(raw[f], "%s/%s" % (pid, f))
            files[os.path.join(TEXDIR, "%s_%s.png" % (pid, f))] = png_bytes(im)
        files[os.path.join(BLOCK_MODELDIR, pid + ".json")] = json_bytes(connector_model(pid, p["boxes"]))
        files[os.path.join(ITEM_MODELDIR, pid + ".json")] = json_bytes({"parent": NS + "block/" + pid})
        files[os.path.join(BLOCKSTATEDIR, pid + ".json")] = json_bytes(
            {"variants": connector_blockstate(pid)})
        files[os.path.join(LOOTDIR, pid + ".json")] = json_bytes(loot_table(pid))

    # 导线物品图标（2026-12-30：CreateAddition 线股模板 + 金属类贴图方案色板）
    for wid, (rows, pal, overlay) in WIRE_ICON_SPECS.items():
        im = F.make_wire_rows(rows, pal)
        if overlay:
            px = im.load()
            for (x, y), c in overlay.items():
                px[x, y] = (min(MAXLUM, c[0]), min(MAXLUM, c[1]),
                            min(MAXLUM, c[2]), 255)
        files[os.path.join(TEXITEM, wid + ".png")] = png_bytes(im)
        files[os.path.join(ITEM_MODELDIR, wid + ".json")] = json_bytes({
            "parent": "minecraft:item/generated",
            "textures": {"layer0": NS + "item/" + wid},
        })

    # 2026-12-31 线轴化：HV / UHV 导线轴贴图 + 物品模型（真值内嵌本生成器；
    # 与 预览/导线与数据线线轴-20261231/approved 逐字节一致）
    for sid in ("hv_wire_spool", "uhv_wire_spool"):
        files[os.path.join(TEXITEM, sid + ".png")] = png_bytes(make_spool_icon(sid))
    for sid in SPOOL_NAMES:
        files[os.path.join(ITEM_MODELDIR, sid + ".json")] = json_bytes({
            "parent": "minecraft:item/generated",
            "textures": {"layer0": NS + "item/" + sid},
        })

    for name, doc in recipes().items():
        files[os.path.join(RECIPEDIR, name + ".json")] = json_bytes(doc)

    return files, lang_entries()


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
    files, lang = build()
    files2, lang2 = build()
    assert files == files2 and lang == lang2, "生成器非确定性"

    written = 0
    unchanged = 0
    for path in sorted(files):
        if write_if_changed(path, files[path]):
            written += 1
        else:
            unchanged += 1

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

    # pickaxe 标签并入（方块 requiresCorrectToolForDrops）
    pdata = {"replace": False, "values": []}
    if os.path.isfile(PICKAXE_TAG):
        with io.open(PICKAXE_TAG, encoding="utf-8") as f:
            pdata = json.load(f)
    values = pdata.get("values") or []
    seen = set(values)
    p_changed = False
    for bid in NAMES:
        full = NS + bid
        if full not in seen:
            values.append(full)
            seen.add(full)
            p_changed = True
    if p_changed:
        pdata["values"] = values
        write_if_changed(PICKAXE_TAG, json_bytes(pdata))

    print("power connector assets: %d files written / %d unchanged; lang added zh=%d en=%d; pickaxe %s"
          % (written, unchanged, len(inserted["zh_cn.json"]), len(inserted["en_us.json"]),
             "updated" if p_changed else "already ok"))


if __name__ == "__main__":
    main()
