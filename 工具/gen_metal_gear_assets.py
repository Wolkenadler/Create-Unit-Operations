#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_metal_gear_assets.py —— R3 新金属装备美术资源（51 图标 + 51 模型 + 12 护甲层 + 预览）。

对应《预览/金属锭装备梯度-R2-20261230/方案.md》§4.1 / §4.3 / §5 / §7（已批准方案），
以及任务书《R3 新金属装备美术资源》。**新生成器**：不修改任何旧生成器，不清理其他文件。

## 读取（全部只读）
  · 原版 1.21.1 贴图（从本地客户端 jar / moddev client-extra jar，先找到者为准）：
      assets/minecraft/textures/item/diamond_{helmet,chestplate,leggings,boots}.png
      assets/minecraft/textures/models/armor/diamond_layer_{1,2}.png
  · 现有青铜工具 / 青铜锭贴图（形状与 alpha 母版，不修改）：
      src/main/resources/assets/unit_operations/textures/item/bronze_*.png
  · 现有中文语言文件（只读取中文名，缺失用内置回退名；不修改）：
      src/main/resources/assets/unit_operations/lang/zh_cn.json

## 产出（幂等：逐字节相同则 0 写入；只写下列位置，不清理其他文件）
  · src/main/resources/assets/unit_operations/textures/item/ ：
      51 张 16×16 RGBA（49 装备 + 2 新锭；不碰已有 bronze_* / bedrock_alloy_* 等）
  · src/main/resources/assets/unit_operations/models/item/ ：
      51 个 JSON（护甲 / 锭 minecraft:item/generated；工具 minecraft:item/handheld）
  · src/main/resources/assets/unit_operations/textures/models/armor/ ：
      12 张 64×32 RGBA（6 套 × layer_1 / layer_2；不碰 bedrock_alloy_layer_*）
  · 预览/金属装备美术-R3-20261230/ ：
      index.html（离线、无外链、图片 base64 内嵌 + 本地整图）
      preview_sheet.png（51 件 + 名称）
      armor_layers_preview.png（6 套 layer_1/2 + 正/背面 UV 拼合纸娃娃）
      palette.png（六档色板）
      manifest.json（计数 / 色数 / 孤立 / alpha 一致 / 逐文件 SHA-256；无时间戳）

## 口径（与任务书 / 自测第 160 组 r160Tex 对齐）
  · 16×16 物品图标：3–7 色（不透明像素）、逐通道 ≤238、孤立像素 0：
      - 护甲 / 锭：8 邻内必须有同色（strict same-color）；
      - 手持工具：8 邻全透明才算孤立（原版风斜线/单像素高光允许异色相邻）。
  · 64×32 护甲层：4–5 色、逐通道 ≤238、同色孤立与全透明孤立均为 0、
      alpha 蒙版与母版（原版 diamond_layer_1/2）逐像素一致。
  · 调色板严格按方案 §7.2；青铜沿用 gen_early_game_assets.PALETTE 的 d/b/h/y 与
      木柄 s/S/k（现有青铜工具三色），不引入旧建议的铜绿。
  · 工具：以现有 bronze 5 件工具贴图为形状母版，仅把 d/b/h/y 四色重映射到各档金属四色
      （d 暗边 / b 主色 / h 副调或氧化色 / y 高光），木柄 s/S/k 逐像素不变 → 每张 7 色。
  · 护甲图标：原版 diamond 四件护甲图标（7 级明度）按明度排名重映射到本档 4–5 色色阶，
      保持原版剪影；随后做「同色 8 邻」孤立清理至 0。
  · 新锭：gen_fab_items.make_vanilla_box_ingot(palette, "4") 四色立体长锭
      （与原版 iron_ingot / 现有 bronze_ingot 同一轮廓，135 不透明像素；不用旧正梯形）。
  · 护甲层：原版 diamond_layer_1/2（layer_1 10 级 / layer_2 9 级明度）按排名重映射到
      本档护甲层色阶（4–5 色），保留 64×32 布局与 alpha 蒙版；再做同色孤立清理至 0。
      另以真实 UV 面（头 / 胸 / 臂 / 腰 / 腿 / 靴）拼合正/背面纸娃娃做连贯自检与预览。

## 运行
    python 工具/gen_metal_gear_assets.py
    （需要 Python 3.12 + Pillow；本机实测 Pillow 12.3.0。无随机数、无时间戳，确定性输出。）
"""
import base64
import collections
import hashlib
import html
import io
import json
import os
import struct
import sys
import zipfile
import zlib

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
TEX_ITEM = os.path.join(ASSETS, "textures", "item")
MOD_ITEM = os.path.join(ASSETS, "models", "item")
TEX_ARMOR = os.path.join(ASSETS, "textures", "models", "armor")
LANG_ZH = os.path.join(ASSETS, "lang", "zh_cn.json")
PREVIEW = os.path.join(ROOT, "预览", "金属装备美术-R3-20261230")
NS = "unit_operations"
STATUS = "已按批准方案落位资产，待实机验收"
ROUND = "R3 新金属装备美术（2026-12-30）"
GEN_REL = "工具/gen_metal_gear_assets.py"

sys.path.insert(0, HERE)
import gen_fab_items as F  # noqa: E402  （原版 iron_ingot 长方体透视四色锭模板；import 无写盘副作用）

# =====================================================================
# 一 · 调色板与六档定义（严格按方案 §7.2 + 任务书口径）
# =====================================================================
# 现有青铜工具色（gen_early_game_assets.PALETTE 的 d/b/h/y 与木柄 s/S/k）——原样沿用
BRONZE = {"d": "#6A3E1A", "b": "#B36E30", "h": "#CF8C42", "y": "#E2B06C"}
WOOD = {"s": "#5E3C20", "S": "#8E6034", "k": "#3A2610"}

# 每个色阶列表都是「暗 → 亮」的索引表，idx_map 把母版明度排名（暗→亮）映射到 ramp 下标。
TIERS = [
    {
        "id": "bronze", "zh": "青铜", "en": "Bronze", "stage": "P1",
        "tagline": "沿用现有青铜工具色板 · 铁级前期甲（P1 收口）",
        "key_color": "#CF8C42",
        "tool": None,                      # 青铜 5 工具既有，不重制
        "ingot": None,                     # 青铜锭既有，不重制
        "icon_ramp": ["#6A3E1A", "#B36E30", "#CF8C42", "#E2B06C"],
        "icon_map": [0, 0, 1, 1, 2, 3, 3],
        "layer_ramp": ["#6A3E1A", "#B36E30", "#CF8C42", "#E2B06C"],
        "layer1_map": [0, 1, 1, 2, 2, 3, 3, 3, 3, 3],
        "layer2_map": [0, 1, 1, 2, 2, 3, 3, 3, 3],
        "swatches": [
            ("#6A3E1A", "暗棕 / 描边", "d"),
            ("#B36E30", "青铜基色", "b"),
            ("#CF8C42", "青铜亮", "h"),
            ("#E2B06C", "象牙高光", "y"),
        ],
    },
    {
        "id": "steel", "zh": "钢", "en": "Steel", "stage": "P2",
        "tagline": "炭黑 + 中性钢灰 + 回火紫蓝细线；可量产的钻石级工具",
        "key_color": "#7C878B",
        "tool": {"d": "#2F3438", "b": "#7C878B", "h": "#5C5F86", "y": "#C8CDCF"},
        "ingot": {"id": "steel_ingot",
                  "palette": ["#2F3438", "#7C878B", "#A2AAAD", "#C8CDCF"]},
        "icon_ramp": ["#2F3438", "#5C5F86", "#7C878B", "#C8CDCF"],
        "icon_map": [0, 0, 1, 1, 2, 3, 3],
        "layer_ramp": ["#2F3438", "#5C5F86", "#7C878B", "#C8CDCF"],
        "layer1_map": [0, 2, 1, 2, 2, 3, 3, 3, 3, 3],
        "layer2_map": [0, 2, 2, 1, 2, 3, 3, 3, 3],
        "swatches": [
            ("#2F3438", "炭黑（暗部/描边）", ""),
            ("#7C878B", "中性钢灰（主色）", ""),
            ("#C8CDCF", "冷浅灰（高光）", ""),
            ("#5C5F86", "回火紫蓝（细线/斜面）", ""),
            ("#A2AAAD", "中间色（锭顶面）", "主色↔高光 50/50"),
        ],
    },
    {
        "id": "stainless_steel", "zh": "不锈钢", "en": "Stainless Steel", "stage": "P2 晚",
        "tagline": "冷银 + 青灰线 + 搪瓷白细高光；高耐久、稳",
        "key_color": "#C3CED0",
        "tool": {"d": "#3B4B50", "b": "#C3CED0", "h": "#7E9297", "y": "#ECE7D8"},
        "ingot": {"id": "stainless_steel_ingot",
                  "palette": ["#3B4B50", "#7E9297", "#C3CED0", "#ECE7D8"]},
        "icon_ramp": ["#3B4B50", "#7E9297", "#C3CED0", "#ECE7D8"],
        "icon_map": [0, 0, 1, 1, 2, 3, 3],
        "layer_ramp": ["#3B4B50", "#7E9297", "#C3CED0", "#ECE7D8"],
        "layer1_map": [0, 2, 1, 2, 2, 3, 3, 3, 3, 3],
        "layer2_map": [0, 2, 2, 1, 2, 3, 3, 3, 3],
        "swatches": [
            ("#3B4B50", "青灰（暗部/描边）", ""),
            ("#7E9297", "青灰线（副调）", ""),
            ("#C3CED0", "冷银（主色）", ""),
            ("#ECE7D8", "搪瓷白（细高光）", ""),
        ],
    },
    {
        "id": "titanium", "zh": "钛", "en": "Titanium", "stage": "P3",
        "tagline": "钛蓝灰 + 阳极氧化蓝紫 + 冰白高光；轻量机动（全套移速 +8%）",
        "key_color": "#8FA6B6",
        "tool": {"d": "#4E6478", "b": "#8FA6B6", "h": "#6472A8", "y": "#DCE4E9"},
        "ingot": None,                     # 钛锭既有，不重制
        "icon_ramp": ["#4E6478", "#6472A8", "#8FA6B6", "#DCE4E9"],
        "icon_map": [0, 0, 1, 1, 2, 3, 3],
        "layer_ramp": ["#4E6478", "#6472A8", "#8FA6B6", "#DCE4E9"],
        "layer1_map": [0, 2, 1, 2, 2, 3, 3, 3, 3, 3],
        "layer2_map": [0, 2, 2, 1, 2, 3, 3, 3, 3],
        "swatches": [
            ("#4E6478", "深蓝灰（暗部/描边）", ""),
            ("#8FA6B6", "钛蓝灰（主色）", ""),
            ("#DCE4E9", "冰白（高光）", ""),
            ("#6472A8", "阳极氧化蓝紫（副调/点缀）", ""),
        ],
    },
    {
        "id": "nickel_superalloy", "zh": "镍基高温合金", "en": "Nickel Superalloy", "stage": "P3 晚",
        "tagline": "烟熏镍黄 + 高温氧化橙 + 回火蓝；耐热高韧桥梁（全套火焰/岩浆 −50%）",
        "key_color": "#D9743F",
        "tool": {"d": "#34302C", "b": "#B49B5E", "h": "#D9743F", "y": "#E2D3A4"},
        "ingot": None,                     # 高温合金锭既有，不重制
        "icon_ramp": ["#34302C", "#566B8A", "#B49B5E", "#D9743F", "#E2D3A4"],
        "icon_map": [0, 0, 1, 2, 2, 3, 4],
        "layer_ramp": ["#34302C", "#566B8A", "#B49B5E", "#D9743F", "#E2D3A4"],
        "layer1_map": [0, 2, 1, 2, 2, 3, 3, 4, 4, 4],
        "layer2_map": [0, 2, 2, 1, 2, 3, 3, 4, 4],
        "swatches": [
            ("#34302C", "烟黑（暗部/描边）", ""),
            ("#B49B5E", "镍黄（主色）", ""),
            ("#E2D3A4", "淡金（高光）", ""),
            ("#D9743F", "高温氧化橙（点缀/工具斜面）", ""),
            ("#566B8A", "回火蓝（点缀）", "图标与护甲层"),
        ],
    },
    {
        "id": "special_steel", "zh": "特种钢", "en": "Special Steel", "stage": "P4",
        "tagline": "六档最暗：深海军钢蓝 + 冷银边 + 焦橙搪瓷细条；准终局纯数值主力",
        "key_color": "#C9542C",
        "tool": {"d": "#1E2733", "b": "#2D3B4F", "h": "#C9542C", "y": "#AEB9C4"},
        "ingot": None,                     # 特种钢锭既有，不重制
        "icon_ramp": ["#1E2733", "#C9542C", "#2D3B4F", "#AEB9C4"],
        "icon_map": [0, 0, 1, 2, 2, 3, 3],
        "layer_ramp": ["#1E2733", "#C9542C", "#2D3B4F", "#AEB9C4"],
        "layer1_map": [0, 2, 2, 1, 2, 3, 3, 3, 3, 3],
        "layer2_map": [0, 2, 2, 1, 2, 3, 3, 3, 3],
        "swatches": [
            ("#1E2733", "蓝黑（暗部/描边）", ""),
            ("#2D3B4F", "深海军钢蓝（主色）", ""),
            ("#AEB9C4", "冷银边（高光）", ""),
            ("#C9542C", "焦橙搪瓷条（细条/工具斜面）", ""),
        ],
    },
]

PIECES = [
    ("helmet", "头盔"),
    ("chestplate", "胸甲"),
    ("leggings", "护腿"),
    ("boots", "靴子"),
    ("sword", "剑"),
    ("pickaxe", "镐"),
    ("axe", "斧"),
    ("shovel", "锹"),
    ("hoe", "锄"),
]
ARMOR_PIECES = PIECES[:4]
TOOL_PIECES = PIECES[4:]
ALL_PIECES = [("ingot", "锭")] + PIECES

# HTML 并排矩阵中展示的「既有、不改」对照（只读现有贴图，用于六档完整阶梯对比）
EXISTING_IDS = {
    ("bronze", "ingot"): "bronze_ingot",
    ("bronze", "sword"): "bronze_sword",
    ("bronze", "pickaxe"): "bronze_pickaxe",
    ("bronze", "axe"): "bronze_axe",
    ("bronze", "shovel"): "bronze_shovel",
    ("bronze", "hoe"): "bronze_hoe",
    ("titanium", "ingot"): "titanium_ingot",
    ("nickel_superalloy", "ingot"): "nickel_superalloy_ingot",
    ("special_steel", "ingot"): "special_steel_ingot",
}

VANILLA_ITEMS = ("diamond_helmet", "diamond_chestplate", "diamond_leggings", "diamond_boots")
VANILLA_LAYERS = ("diamond_layer_1", "diamond_layer_2")


# =====================================================================
# 二 · 基础工具：颜色 / PNG / 字体 / 幂等写盘
# =====================================================================
def rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hexof(c):
    return "#%02X%02X%02X" % (c[0], c[1], c[2])


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def png_bytes(img):
    """确定性 RGBA PNG 编码（filter 0、zlib 9；无时间戳/文本块）。"""
    im = img.convert("RGBA") if img.mode != "RGBA" else img
    w, h = im.size
    data = im.tobytes()
    stride = w * 4
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += data[y * stride:(y + 1) * stride]

    def chunk(tag, payload):
        c = struct.pack(">I", len(payload)) + tag + payload
        return c + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def alpha_bytes(img):
    return img.getchannel("A").tobytes()


_WRITES = [0]


def write_if_changed(path, data):
    """幂等写：内容逐字节相同则 0 写入。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = None
    if os.path.isfile(path):
        with open(path, "rb") as f:
            old = f.read()
    if old == data:
        return 0
    with open(path, "wb") as f:
        f.write(data)
    _WRITES[0] += 1
    return 1


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def item_model_bytes(item_id, parent):
    obj = {"parent": parent, "textures": {"layer0": "%s:item/%s" % (NS, item_id)}}
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


_FONT_CACHE = {}


def font_path(kind):
    windir = os.environ.get("WINDIR", r"C:\Windows")
    fonts = os.path.join(windir, "Fonts")
    cands = {
        "zh": ["msyh.ttc", "simhei.ttf", "simsun.ttc"],
        "zh_bold": ["msyhbd.ttc", "msyh.ttc", "simhei.ttf", "simsun.ttc"],
        "mono": ["consola.ttf", "cour.ttf", "arial.ttf"],
        "mono_bold": ["consolab.ttf", "consola.ttf", "arialbd.ttf"],
    }[kind]
    for name in cands:
        p = os.path.join(fonts, name)
        if os.path.isfile(p):
            return p
    return None


def get_font(kind, size):
    key = (kind, size)
    if key not in _FONT_CACHE:
        p = font_path(kind)
        _FONT_CACHE[key] = ImageFont.truetype(p, size) if p else ImageFont.load_default()
    return _FONT_CACHE[key]


def fit_font(kind, text, max_width, start, minimum=8):
    size = start
    while size > minimum:
        f = get_font(kind, size)
        if f.getlength(text) <= max_width:
            return f
        size -= 1
    return get_font(kind, minimum)


def fill_checker(dr, box, a=(37, 41, 49), b=(45, 49, 58), cell=8):
    x0, y0, x1, y1 = box
    for yy in range(y0, y1, cell):
        for xx in range(x0, x1, cell):
            c = a if (((xx - x0) // cell + (yy - y0) // cell) % 2 == 0) else b
            dr.rectangle([xx, yy, min(xx + cell, x1) - 1, min(yy + cell, y1) - 1], fill=c + (255,))


# =====================================================================
# 三 · 母版读取与图像运算
# =====================================================================
def vanilla_entry(name):
    if name.startswith("diamond_layer_"):
        return "assets/minecraft/textures/models/armor/%s.png" % name
    return "assets/minecraft/textures/item/%s.png" % name


def load_vanilla():
    """读取原版 diamond 护甲图标与护甲层（只读）。返回 (jar路径, {name: RGBA Image})。"""
    cands = [
        os.path.join(ROOT, "build", "moddev", "artifacts",
                     "neoforge-21.1.250-client-extra-aka-minecraft-resources.jar"),
        os.path.expanduser("~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar"),
    ]
    need = [vanilla_entry(n) for n in list(VANILLA_ITEMS) + list(VANILLA_LAYERS)]
    for jar in cands:
        if not os.path.isfile(jar):
            continue
        try:
            z = zipfile.ZipFile(jar)
        except zipfile.BadZipFile:
            continue
        names = set(z.namelist())
        if all(n in names for n in need):
            out = {}
            for n in list(VANILLA_ITEMS) + list(VANILLA_LAYERS):
                out[n] = Image.open(io.BytesIO(z.read(vanilla_entry(n)))).convert("RGBA")
            z.close()
            return jar, out
        z.close()
    raise FileNotFoundError("找不到含原版 diamond 护甲图标 / 护甲层的客户端 jar：%r" % cands)


def remap_by_rank(src, ramp_hex, idx_map, label):
    """按母版色号的明度排名（暗→亮）重映射到本档色阶；alpha 原样保留。"""
    px = src.load()
    W, H = src.size
    tones = sorted({px[x, y][:3] for y in range(H) for x in range(W) if px[x, y][3] > 0},
                   key=lambda c: (lum(c), c))
    assert len(tones) == len(idx_map), (label, "母版明度级数不符", len(tones), len(idx_map))
    ramp = [rgb(h) for h in ramp_hex]
    table = {t: ramp[idx_map[i]] for i, t in enumerate(tones)}
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    op = out.load()
    for y in range(H):
        for x in range(W):
            p = px[x, y]
            if p[3] == 0:
                continue
            c = table[tuple(p[:3])]
            op[x, y] = (c[0], c[1], c[2], p[3])
    assert alpha_bytes(out) == alpha_bytes(src), (label, "alpha 蒙版被改变")
    return out


def remap_tool(src, tool_map, label):
    """工具：现有 bronze 贴图（7 色）按字符重映射金属 4 色；木柄 s/S/k 逐像素不变。"""
    old = {k: rgb(BRONZE[k]) for k in "dbhy"}
    old.update({k: rgb(WOOD[k]) for k in "sSk"})
    table = {old[k]: rgb(tool_map[k]) for k in "dbhy"}
    table.update({old[k]: old[k] for k in "sSk"})
    px = src.load()
    W, H = src.size
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    op = out.load()
    for y in range(H):
        for x in range(W):
            p = px[x, y]
            if p[3] == 0:
                continue
            key = tuple(p[:3])
            assert key in table, (label, "未知母版颜色", key)
            c = table[key]
            op[x, y] = (c[0], c[1], c[2], p[3])
    assert alpha_bytes(out) == alpha_bytes(src), (label, "alpha 蒙版被改变")
    return out


def clean_isolated_strict(img):
    """清掉「8 邻无同色」的孤立像素：并入 8 邻中票数最多的颜色（同票取更亮，保持高光倾向）。

    只改颜色不改 alpha；用于护甲图标、新锭与护甲层，迭代到收敛（最多 32 轮）。
    若某像素 8 邻全透明（没有可取的颜色），保留并由后续校验报错（不应出现）。
    """
    px = img.load()
    W, H = img.size
    fixed = 0
    for _ in range(32):
        bad = []
        for y in range(H):
            for x in range(W):
                p = px[x, y]
                if p[3] < 128:
                    continue
                same = False
                cnt = collections.Counter()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < W and 0 <= ny < H and px[nx, ny][3] >= 128:
                            q = px[nx, ny][:3]
                            if q == tuple(p[:3]):
                                same = True
                            cnt[q] += 1
                if not same and cnt:
                    best = max(cnt.items(), key=lambda kv: (kv[1], lum(kv[0]), kv[0]))[0]
                    bad.append((x, y, best))
        if not bad:
            break
        for x, y, c in bad:
            px[x, y] = (c[0], c[1], c[2], 255)
            fixed += 1
    return img, fixed


def image_stats(img):
    """统计：尺寸/模式、不透明像素、色数、逐通道最大值、同色孤立、全透明孤立、边界。"""
    im = img.convert("RGBA") if img.mode != "RGBA" else img
    W, H = im.size
    px = im.load()
    colors = collections.Counter()
    opaque = 0
    max_ch = 0
    iso_same = 0
    iso_det = 0
    alphas = set()
    for y in range(H):
        for x in range(W):
            p = px[x, y]
            alphas.add(p[3])
            if p[3] < 128:
                continue
            opaque += 1
            c = (p[0], p[1], p[2])
            colors[c] += 1
            max_ch = max(max_ch, c[0], c[1], c[2])
            same = False
            any_opaque = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and px[nx, ny][3] >= 128:
                        any_opaque = True
                        if tuple(px[nx, ny][:3]) == c:
                            same = True
            if not same:
                iso_same += 1
            if not any_opaque:
                iso_det += 1
    corners = (px[0, 0][3], px[W - 1, 0][3], px[0, H - 1][3], px[W - 1, H - 1][3])
    border_opaque = sum(1 for x in range(W) if px[x, 0][3] >= 128 or px[x, H - 1][3] >= 128)
    border_opaque += sum(1 for y in range(H) if px[0, y][3] >= 128 or px[W - 1, y][3] >= 128)
    sorted_colors = sorted(colors.items(), key=lambda kv: (lum(kv[0]), kv[0]))
    return {
        "width": W, "height": H, "mode": im.mode,
        "opaque": opaque,
        "colors": len(colors),
        "colors_hex": [hexof(c) for c, _ in sorted_colors],
        "color_counts": {hexof(c): n for c, n in sorted_colors},
        "max_channel": max_ch,
        "iso_same": iso_same,
        "iso_detached": iso_det,
        "alpha_values": sorted(alphas),
        "corners_transparent": all(a == 0 for a in corners),
        "border_opaque_pixels": border_opaque,
    }


def validate_item(img, kind, label, src_alpha=None):
    """16×16 物品图标校验（与自测 r160Tex 口径对齐）。"""
    st = image_stats(img)
    assert (st["width"], st["height"]) == (16, 16), (label, "尺寸", st["width"], st["height"])
    assert img.mode == "RGBA", (label, img.mode)
    assert st["alpha_values"] == [0, 255], (label, "alpha 非 0/255", st["alpha_values"])
    assert 0 < st["opaque"] < 16 * 16, (label, "不透明像素数异常", st["opaque"])
    assert 3 <= st["colors"] <= 7, (label, "色数不在 3–7", st["colors"], st["colors_hex"])
    assert st["max_channel"] <= 238, (label, "通道超 238", st["max_channel"])
    assert st["iso_detached"] == 0, (label, "8 邻全透明孤立", st["iso_detached"])
    if kind == "tool":
        # 手持工具：r160Tex 口径＝8 邻全透明才算孤立；形状母版本身允许 1px 斜线/异色相邻
        assert st["colors"] == 7, (label, "工具应为 4 金属 + 3 木柄 = 7 色", st["colors"])
    else:
        # 护甲 / 锭：r160Tex 严格口径＝8 邻内必须有同色
        assert st["iso_same"] == 0, (label, "8 邻无同色孤立", st["iso_same"])
    if kind == "armor":
        assert st["corners_transparent"] and st["border_opaque_pixels"] == 0, \
            (label, "护甲图标应为 1px 透明边")
    if kind == "ingot":
        assert st["corners_transparent"], (label, "锭图标四角应透明")
    if src_alpha is not None:
        assert alpha_bytes(img) == src_alpha, (label, "alpha 蒙版与母版不一致")
    return st


def validate_layer(img, src_alpha, label):
    """64×32 护甲层校验：布局/alpha 同原版母版、4–5 色、无孤立、≤238。"""
    st = image_stats(img)
    assert (st["width"], st["height"]) == (64, 32), (label, "尺寸", st["width"], st["height"])
    assert img.mode == "RGBA", (label, img.mode)
    assert st["alpha_values"] == [0, 255], (label, "alpha 非 0/255", st["alpha_values"])
    assert 0 < st["opaque"] < 64 * 32, (label, "不透明像素数异常", st["opaque"])
    assert 3 <= st["colors"] <= 7, (label, "色数不在 3–7", st["colors"], st["colors_hex"])
    assert st["max_channel"] <= 238, (label, "通道超 238", st["max_channel"])
    assert st["iso_same"] == 0, (label, "同色孤立", st["iso_same"])
    assert st["iso_detached"] == 0, (label, "全透明孤立", st["iso_detached"])
    # 护甲层是 64×32 UV 图集，原版布局里 (0,31) 等角落本身就带像素（靴/腿面贴到边）；
    # 「透明边界合理」对层图的判据 = alpha 蒙版与原版逐像素一致 + 保留大块透明区。
    assert st["opaque"] < 64 * 32 // 2, (label, "应保留大块透明区域", st["opaque"])
    assert alpha_bytes(img) == src_alpha, (label, "alpha 蒙版与原版 layer 不一致")
    return st


# ── 护甲层正/背面纸娃娃（真实 UV 面拼合，16×32）────────────────────────────
# 原版 diamond_layer_1/2（64×32）的 UV 面坐标（与 HumanoidModel 的 64×64 皮肤 UV 同构）：
#   layer_1：头 前(8,8,8,8) 后(24,8,8,8)；胸 前(20,20,8,12) 后(32,20,8,12)；
#            臂 前(44,20,4,12) 后(52,20,4,12)；靴 前(4,20,4,12) 后(12,20,4,12)
#   layer_2：腰/裤 前(20,20,8,12) 后(32,20,8,12)；腿 前(4,20,4,12) 后(12,20,4,12)
# 左臂 / 左腿在原版模型里用同一 UV 镜像（mirror=true），所以右半边图片用水平翻转。
def crop_face(img, x, y, w, h, flip=False):
    c = img.crop((x, y, x + w, y + h))
    return c.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else c


def paste_over(dst, piece, x, y):
    """只把 piece 的不透明像素盖到 dst 上（不擦除 dst 其余像素）。"""
    dp = dst.load()
    pp = piece.load()
    for yy in range(piece.height):
        for xx in range(piece.width):
            p = pp[xx, yy]
            if p[3] >= 128:
                dp[x + xx, y + yy] = (p[0], p[1], p[2], 255)


def paper_dolls(layer1, layer2):
    """用 layer_2（护腿/腰）打底、layer_1（盔/胸/臂/靴）叠上，输出正/背面 16×32 拼合图。"""
    front = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
    back = Image.new("RGBA", (16, 32), (0, 0, 0, 0))

    # 正面：先 layer_2（角色右腿在视图左 → 原 UV；左腿在视图右 → 镜像）
    paste_over(front, crop_face(layer2, 4, 20, 4, 12, False), 4, 20)
    paste_over(front, crop_face(layer2, 4, 20, 4, 12, True), 8, 20)
    paste_over(front, crop_face(layer2, 20, 20, 8, 12, False), 4, 8)
    # 正面：再 layer_1（头盔 / 胸甲 / 臂 / 靴）
    paste_over(front, crop_face(layer1, 8, 8, 8, 8, False), 4, 0)
    paste_over(front, crop_face(layer1, 20, 20, 8, 12, False), 4, 8)
    paste_over(front, crop_face(layer1, 44, 20, 4, 12, False), 0, 8)
    paste_over(front, crop_face(layer1, 44, 20, 4, 12, True), 12, 8)
    paste_over(front, crop_face(layer1, 4, 20, 4, 12, False), 4, 20)
    paste_over(front, crop_face(layer1, 4, 20, 4, 12, True), 8, 20)

    # 背面（左右反转：视图左＝角色左 → 镜像；视图右＝角色右 → 原 UV）
    paste_over(back, crop_face(layer2, 12, 20, 4, 12, True), 4, 20)
    paste_over(back, crop_face(layer2, 12, 20, 4, 12, False), 8, 20)
    paste_over(back, crop_face(layer2, 32, 20, 8, 12, False), 4, 8)
    paste_over(back, crop_face(layer1, 24, 8, 8, 8, False), 4, 0)
    paste_over(back, crop_face(layer1, 32, 20, 8, 12, False), 4, 8)
    paste_over(back, crop_face(layer1, 52, 20, 4, 12, True), 0, 8)
    paste_over(back, crop_face(layer1, 52, 20, 4, 12, False), 12, 8)
    paste_over(back, crop_face(layer1, 12, 20, 4, 12, True), 4, 20)
    paste_over(back, crop_face(layer1, 12, 20, 4, 12, False), 8, 20)
    return front, back


def region_opaque(img, x0, y0, x1, y1):
    px = img.load()
    n = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            if px[x, y][3] >= 128:
                n += 1
    return n


def doll_check(front, back, layer1_src, layer2_src, ramp_hex):
    """自检：正/背面头、躯干、双臂、双腿、靴区均有像素；颜色只来自本档色板；源面齐全。"""
    allowed = {hexof(rgb(h)) for h in ramp_hex}
    res = {}
    for name, img in (("front", front), ("back", back)):
        st = image_stats(img)
        outside = [c for c in st["colors_hex"] if c not in allowed]
        assert not outside, (name, "拼合图出现色板外颜色", outside)
        regions = {
            "head": region_opaque(img, 4, 0, 12, 8),
            "torso": region_opaque(img, 4, 8, 12, 20),
            "arm_left": region_opaque(img, 0, 8, 4, 20),
            "arm_right": region_opaque(img, 12, 8, 16, 20),
            "legs": region_opaque(img, 4, 20, 12, 32),
            "boots_zone": region_opaque(img, 4, 26, 12, 32),
        }
        assert all(v > 0 for v in regions.values()), (name, "拼合区域缺件", regions)
        res[name] = {"opaque": st["opaque"], "colors": st["colors"], "regions": regions}
    src_faces = {
        "helmet_front": region_opaque(layer1_src, 8, 8, 16, 16),
        "helmet_back": region_opaque(layer1_src, 24, 8, 32, 16),
        "chest_front": region_opaque(layer1_src, 20, 20, 28, 32),
        "chest_back": region_opaque(layer1_src, 32, 20, 40, 32),
        "arm_front": region_opaque(layer1_src, 44, 20, 48, 32),
        "arm_back": region_opaque(layer1_src, 52, 20, 56, 32),
        "boots_front": region_opaque(layer1_src, 4, 20, 8, 32),
        "boots_back": region_opaque(layer1_src, 12, 20, 16, 32),
        "legging_front": region_opaque(layer2_src, 4, 20, 8, 32),
        "legging_back": region_opaque(layer2_src, 12, 20, 16, 32),
        "waist_front": region_opaque(layer2_src, 20, 20, 28, 32),
        "waist_back": region_opaque(layer2_src, 32, 20, 40, 32),
    }
    assert all(v > 0 for v in src_faces.values()), ("护甲层 UV 源面缺件", src_faces)
    res["source_faces"] = src_faces
    return res


# =====================================================================
# 四 · 任务清单（51 个新物品）
# =====================================================================
def build_item_plan():
    plan = []
    for t in TIERS:
        if t["ingot"] is not None:
            plan.append({"id": t["ingot"]["id"], "tier": t, "piece": "ingot", "kind": "ingot",
                         "parent": "minecraft:item/generated", "zh_fallback": t["zh"] + "锭"})
        for piece, zh in ARMOR_PIECES:
            plan.append({"id": "%s_%s" % (t["id"], piece), "tier": t, "piece": piece,
                         "kind": "armor", "parent": "minecraft:item/generated",
                         "zh_fallback": t["zh"] + zh})
        if t["tool"] is not None:
            for piece, zh in TOOL_PIECES:
                plan.append({"id": "%s_%s" % (t["id"], piece), "tier": t, "piece": piece,
                             "kind": "tool", "parent": "minecraft:item/handheld",
                             "zh_fallback": t["zh"] + zh})
    return plan


# =====================================================================
# 五 · 预览整图
# =====================================================================
def render_preview_sheet(items):
    """preview_sheet.png：六档 × 10 列，51 件新图标（6× = 96px）+ 中文名 + id。空列标既有。"""
    bg = (19, 21, 26, 255)
    margin, label_w, col_w, tile = 36, 156, 164, 120
    top, row_h = 112, 164
    x0 = margin + label_w
    W = x0 + len(ALL_PIECES) * col_w + margin
    footer_y = top + 34 + len(TIERS) * row_h
    H = footer_y + 58
    sheet = Image.new("RGBA", (W, H), bg)
    dr = ImageDraw.Draw(sheet)
    dr.text((margin, 24), "机械动力：工法 · R3 新金属装备美术（51 件）",
            font=get_font("zh_bold", 30), fill=(242, 241, 236, 255))
    dr.text((margin, 68), "六档并排 · 49 件装备 + 2 个新锭 · 16×16 图标自检 3–7 色 / 逐通道 ≤238 / 孤立像素 0",
            font=get_font("zh", 14), fill=(168, 174, 184, 255))
    for ci, (_, name) in enumerate(ALL_PIECES):
        dr.text((x0 + ci * col_w + col_w // 2, top), name,
                font=get_font("zh_bold", 15), fill=(201, 207, 216, 255), anchor="ma")
    lookup = {(it["tier_id"], it["piece"]): it for it in items}
    y = top + 32
    for t in TIERS:
        key = rgb(t["key_color"])
        dr.rectangle([margin, y + 6, margin + 4, y + 122], fill=key + (255,))
        dr.text((margin + 14, y + 8), t["zh"],
                font=fit_font("zh_bold", t["zh"], label_w - 28, 24, 13), fill=(241, 240, 234, 255))
        dr.text((margin + 14, y + 46), t["id"], font=get_font("mono", 12), fill=(152, 159, 170, 255))
        dr.text((margin + 14, y + 64), t["stage"], font=get_font("mono_bold", 12), fill=key + (255,))
        for ci, (piece, _) in enumerate(ALL_PIECES):
            cx = x0 + ci * col_w
            tx, ty = cx + (col_w - tile) // 2, y + 2
            it = lookup.get((t["id"], piece))
            if it is not None:
                fill_checker(dr, (tx, ty, tx + tile, ty + tile), cell=10)
                dr.rectangle([tx, ty, tx + tile - 1, ty + tile - 1], outline=(56, 61, 72, 255))
                im = it["image"].resize((96, 96), Image.NEAREST)
                sheet.alpha_composite(im, (tx + 12, ty + 12))
                dr.text((cx + col_w // 2, ty + tile + 4), it["zh"],
                        font=fit_font("zh", it["zh"], col_w - 14, 14, 10), fill=(236, 234, 228, 255), anchor="ma")
                dr.text((cx + col_w // 2, ty + tile + 24), it["id"],
                        font=fit_font("mono", it["id"], col_w - 12, 10, 7), fill=(141, 148, 159, 255), anchor="ma")
            else:
                dr.rounded_rectangle([tx, ty, tx + tile - 1, ty + tile - 1], radius=7,
                                     outline=(62, 68, 79, 255), width=1)
                note = "既有锭，不改" if piece == "ingot" else "既有，不改"
                dr.text((tx + tile // 2, ty + tile // 2 - 16), note,
                        font=get_font("zh", 13), fill=(112, 119, 131, 255), anchor="ma")
                dr.text((tx + tile // 2, ty + tile // 2 + 6), "—",
                        font=get_font("zh", 14), fill=(82, 89, 100, 255), anchor="ma")
        y += row_h
    dr.line([margin, footer_y + 4, W - margin, footer_y + 4], fill=(48, 53, 62, 255), width=1)
    dr.text((margin, footer_y + 16), "状态：%s" % STATUS,
            font=get_font("zh_bold", 15), fill=(232, 153, 111, 255))
    dr.text((W - margin, footer_y + 19),
            "生成器 工具/gen_metal_gear_assets.py · 51 件新图标（空格 = 既有资源，未改）",
            font=get_font("zh", 12), fill=(150, 157, 168, 255), anchor="ra")
    return sheet


def render_armor_layers_preview(layers, dolls):
    """armor_layers_preview.png：6 套 layer_1/2（×4 深底）+ 正/背面 UV 拼合纸娃娃（×6）。"""
    bg = (19, 21, 26, 255)
    margin, label_w, gap = 36, 182, 14
    col_w = [272, 272, 128, 128]
    x0 = margin + label_w
    xs = [x0]
    for w in col_w[:-1]:
        xs.append(xs[-1] + w + gap)
    W = xs[-1] + col_w[-1] + margin
    top, header_h, row_h = 112, 30, 248
    footer_y = top + header_h + len(TIERS) * row_h
    H = footer_y + 58
    sheet = Image.new("RGBA", (W, H), bg)
    dr = ImageDraw.Draw(sheet)
    dr.text((margin, 24), "R3 护甲层贴图（6 套 × 2 = 12 张 · 64×32 RGBA）",
            font=get_font("zh_bold", 28), fill=(242, 241, 236, 255))
    dr.text((margin, 66), "原版 diamond_layer_1/2 的 64×32 布局与 alpha 蒙版逐像素保留，仅重映射色阶；右侧为 layer_1 叠 layer_2 的正/背面 UV 拼合",
            font=get_font("zh", 13), fill=(168, 174, 184, 255))
    heads = ["layer_1（头盔/胸甲/靴子）×4", "layer_2（护腿/裤层）×4", "正面拼合 ×6", "背面拼合 ×6"]
    for ci, htxt in enumerate(heads):
        cxm = xs[ci] + (136 if ci < 2 else 56)
        dr.text((cxm, top + 4), htxt, font=get_font("zh_bold", 13),
                fill=(201, 207, 216, 255), anchor="ma")
    y = top + header_h
    for t in TIERS:
        key = rgb(t["key_color"])
        dr.rectangle([margin, y + 6, margin + 4, y + 118], fill=key + (255,))
        dr.text((margin + 14, y + 8), t["zh"],
                font=fit_font("zh_bold", t["zh"], label_w - 28, 23, 13), fill=(241, 240, 234, 255))
        dr.text((margin + 14, y + 44), t["id"], font=get_font("mono", 12), fill=(152, 159, 170, 255))
        dr.text((margin + 14, y + 62), t["stage"], font=get_font("mono_bold", 12), fill=key + (255,))
        dr.text((margin + 14, y + 88), "护甲层色板 %d 色" % len(t["layer_ramp"]),
                font=get_font("zh", 12), fill=(152, 159, 170, 255))
        for li, ln in enumerate((1, 2)):
            im = layers[(t["id"], ln)]["image"]
            st = layers[(t["id"], ln)]["stats"]
            box = (xs[li], y + 4, xs[li] + 272, y + 4 + 144)
            fill_checker(dr, box, a=(34, 38, 45), b=(42, 46, 55), cell=8)
            dr.rectangle([box[0], box[1], box[2] - 1, box[3] - 1], outline=(58, 63, 74, 255))
            sheet.alpha_composite(im.resize((256, 128), Image.NEAREST), (xs[li] + 8, y + 12))
            cap = "layer_%d · %d 色 · opaque %d · 孤立 0" % (ln, st["colors"], st["opaque"])
            dr.text((xs[li] + 136, y + 154), cap, font=get_font("zh", 11),
                    fill=(145, 152, 163, 255), anchor="ma")
        for di, (name, light) in enumerate((("front", False), ("back", True))):
            ci = 2 + di
            box = (xs[ci], y + 4, xs[ci] + 112, y + 4 + 208)
            if light:
                fill_checker(dr, box, a=(239, 236, 227), b=(225, 221, 210), cell=8)
                dr.rectangle([box[0], box[1], box[2] - 1, box[3] - 1], outline=(182, 176, 163, 255))
            else:
                fill_checker(dr, box, a=(34, 38, 45), b=(42, 46, 55), cell=8)
                dr.rectangle([box[0], box[1], box[2] - 1, box[3] - 1], outline=(58, 63, 74, 255))
            doll = dolls[t["id"]][name]
            sheet.alpha_composite(doll.resize((96, 192), Image.NEAREST), (xs[ci] + 8, y + 12))
            cap = "正面 · 暗底" if name == "front" else "背面 · 亮底"
            dr.text((xs[ci] + 56, y + 218), cap, font=get_font("zh", 11),
                    fill=(145, 152, 163, 255), anchor="ma")
        y += row_h
    dr.line([margin, footer_y + 4, W - margin, footer_y + 4], fill=(48, 53, 62, 255), width=1)
    dr.text((margin, footer_y + 16), "状态：%s" % STATUS,
            font=get_font("zh_bold", 15), fill=(232, 153, 111, 255))
    dr.text((W - margin, footer_y + 19),
            "原版 diamond_layer alpha 蒙版 12/12 逐像素一致 · 头/胸/臂/腰/腿/靴四件齐全",
            font=get_font("zh", 12), fill=(150, 157, 168, 255), anchor="ra")
    return sheet


def render_palette_png():
    """palette.png：六档色板（方案 §7.2）+ 工具木柄三色。"""
    bg = (19, 21, 26, 255)
    margin, label_w, sw_w, row_h, top = 36, 176, 156, 112, 108
    W = margin + label_w + 5 * sw_w + margin
    footer_y = top + len(TIERS) * row_h + 10
    H = footer_y + 126
    sheet = Image.new("RGBA", (W, H), bg)
    dr = ImageDraw.Draw(sheet)
    dr.text((margin, 24), "R3 六档色板（批准方案 §7.2）",
            font=get_font("zh_bold", 28), fill=(242, 241, 236, 255))
    dr.text((margin, 64), "每图 3–7 色 · 逐通道 ≤238 · 高光不超 238；青铜沿用现有 PALETTE，工具木柄 s/S/k 不变",
            font=get_font("zh", 13), fill=(168, 174, 184, 255))
    y = top
    for t in TIERS:
        key = rgb(t["key_color"])
        dr.rectangle([margin, y + 4, margin + 4, y + 88], fill=key + (255,))
        dr.text((margin + 14, y + 4), t["zh"],
                font=fit_font("zh_bold", t["zh"], label_w - 26, 21, 13), fill=(241, 240, 234, 255))
        dr.text((margin + 14, y + 40), t["id"], font=get_font("mono", 12), fill=(152, 159, 170, 255))
        dr.text((margin + 14, y + 60), t["stage"], font=get_font("mono_bold", 12), fill=key + (255,))
        for si, (hx, role, note) in enumerate(t["swatches"]):
            sx = margin + label_w + si * sw_w
            dr.rectangle([sx, y + 2, sx + 56, y + 58], fill=rgb(hx) + (255,), outline=(78, 84, 95, 255))
            dr.text((sx, y + 64), hx, font=get_font("mono_bold", 13), fill=(232, 233, 236, 255))
            dr.text((sx, y + 84), role, font=fit_font("zh", role, sw_w - 8, 10, 8),
                    fill=(164, 171, 182, 255))
            if note:
                dr.text((sx, y + 98), note, font=fit_font("zh", note, sw_w - 8, 9, 8),
                        fill=(122, 129, 140, 255))
        y += row_h
    dr.line([margin, footer_y, W - margin, footer_y], fill=(48, 53, 62, 255), width=1)
    dr.text((margin, footer_y + 14), "工具木柄（3 色不变，沿用现有 bronze 工具）：",
            font=get_font("zh_bold", 14), fill=(236, 234, 228, 255))
    xx = margin
    for lab, hx in (("s 深", WOOD["s"]), ("S 亮", WOOD["S"]), ("k 描边", WOOD["k"])):
        yy = footer_y + 44
        dr.rectangle([xx, yy, xx + 30, yy + 30], fill=rgb(hx) + (255,), outline=(78, 84, 95, 255))
        dr.text((xx + 38, yy + 1), lab, font=get_font("zh", 12), fill=(224, 224, 224, 255))
        dr.text((xx + 38, yy + 16), hx, font=get_font("mono", 11), fill=(158, 165, 176, 255))
        xx += 160
    dr.text((W - margin, footer_y + 46),
            "钢锭顶面中间色 #A2AAAD = 主色 #7C878B ↔ 高光 #C8CDCF 各 50%",
            font=get_font("zh", 11), fill=(150, 157, 168, 255), anchor="ra")
    dr.text((W - margin, footer_y + 68),
            "青铜：d #6A3E1A · b #B36E30 · h #CF8C42 · y #E2B06C（gen_early_game_assets.PALETTE）",
            font=get_font("zh", 11), fill=(150, 157, 168, 255), anchor="ra")
    return sheet


# =====================================================================
# 六 · 离线 HTML 预览（无外链；图标/护甲层 base64 内嵌）
# =====================================================================
HTML_CSS = """
:root{
  --bg:#13151A; --panel:#1B1E25; --panel2:#22262E; --line:#2E333D;
  --ink:#ECE9E1; --muted:#9CA3AF; --dim:#818996; --orange:#D9743F; --burnt:#C9542C;
  --tile-a:#252930; --tile-b:#2C313A;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);line-height:1.65;font-size:15px;
  font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC","Source Han Sans SC",sans-serif}
a{color:#F0B08E;text-decoration:none;border-bottom:1px dotted #8C5638}
.wrap{max-width:1320px;margin:0 auto;padding:34px 24px 90px}
.kicker{font-family:Consolas,"Cascadia Mono",monospace;letter-spacing:.22em;color:var(--orange);font-size:12px}
h1{font-size:clamp(26px,3.4vw,38px);line-height:1.22;margin:10px 0 14px;font-weight:800}
h2{font-size:22px;margin:48px 0 6px;padding-left:12px;border-left:4px solid var(--burnt)}
h3{font-size:17px;margin:0 0 8px}
.lead{color:var(--muted);margin:4px 0 18px;max-width:1040px}
.status{display:inline-block;margin:2px 0 12px;padding:5px 14px;border-radius:999px;border:1px solid #A84B26;
  background:rgba(201,84,44,.14);color:#F4BE9F;font-weight:700;letter-spacing:.03em}
.meta{color:var(--muted);font-size:13px}
code,.mono{font-family:Consolas,"Cascadia Mono",monospace;font-size:12.5px}
.pal-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:12px}
.pal-card{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--key);border-radius:8px;padding:12px 14px}
.pal-card header{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.pal-card h3{margin:0;font-size:18px}
.pal-card .stage{color:var(--key);font-family:Consolas,monospace;font-size:12px}
.pal-card .tag{color:var(--muted);font-size:12.5px;margin:2px 0 10px}
.swatches{display:flex;flex-wrap:wrap;gap:8px}
.sw{display:flex;align-items:center;gap:7px;background:var(--panel2);border:1px solid var(--line);border-radius:6px;
  padding:4px 8px 4px 5px;font-size:12px}
.sw .chip{width:26px;height:26px;border-radius:4px;display:inline-block;border:1px solid rgba(255,255,255,.16)}
.sw b{font-family:Consolas,monospace;font-weight:600}
.sw small{color:var(--muted);font-size:11px}
.note-line{color:var(--muted);font-size:12.5px;margin-top:10px}
.controls{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:8px 0 12px}
.controls button{background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:999px;
  padding:5px 14px;cursor:pointer;font-family:inherit;font-size:13px}
.controls button.on{background:#3A2A21;border-color:#B85C32;color:#F6C4A5}
.controls .sep{width:1px;height:20px;background:var(--line);margin:0 4px}
.controls .hint{color:var(--dim);font-size:12px}
.table-scroll{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--panel)}
table.matrix{border-collapse:separate;border-spacing:0;width:max-content;min-width:100%}
.matrix th,.matrix td{padding:8px 6px;text-align:center;vertical-align:top}
.matrix thead th{background:#1D2129;color:#C7CDD7;font-size:13px;border-bottom:1px solid var(--line);white-space:nowrap}
.matrix thead th code{display:block;color:var(--dim);font-size:10px;font-weight:400}
.matrix thead th .dot,.gallery-head .dot{width:9px;height:9px;border-radius:2px;display:inline-block;margin-right:5px;background:var(--key)}
.matrix tbody th{background:#1D2129;color:#C7CDD7;font-size:13px;text-align:right;padding-right:12px;white-space:nowrap;
  border-right:1px solid var(--line)}
.matrix td{border-top:1px solid #262B34;color:var(--ink)}
.matrix .tile{--tw:136px;width:var(--tw);height:var(--tw);margin:0 auto;border-radius:7px;display:flex;align-items:center;
  justify-content:center;background-image:linear-gradient(45deg,var(--tile-a) 25%,transparent 25%,transparent 75%,var(--tile-a) 75%),
  linear-gradient(45deg,var(--tile-a) 25%,var(--tile-b) 25%,var(--tile-b) 75%,var(--tile-a) 75%);
  background-size:12px 12px;background-position:0 0,6px 6px;border:1px solid #343A45}
.matrix .tile img{width:128px;height:128px;image-rendering:pixelated}
.matrix.scale16 .tile{--tw:264px}
.matrix.scale16 .tile img{width:256px;height:256px}
.matrix.light{--tile-a:#EFECE3;--tile-b:#E2DED2}
.matrix.light .tile{border-color:#C8C3B5}
.matrix.light td{color:#20242B}
.matrix.light .cap .zh{color:#20242B}
.matrix.light td code{color:#5D6470}
.matrix td .cap{display:flex;gap:5px;justify-content:center;align-items:center;margin-top:6px;font-size:12px;min-height:20px}
.matrix td code{display:block;color:var(--dim);font-size:10.5px;word-break:break-all;max-width:150px;margin:0 auto}
.badge{font-size:10px;padding:1px 6px;border-radius:999px;border:1px solid #4F5866;color:#AEB6C3;line-height:1.4;white-space:nowrap}
.badge.new{border-color:#B85C32;color:#F3B694;background:rgba(201,84,44,.14)}
.matrix td.old .tile img{opacity:.5;filter:saturate(.6)}
.tier-gallery{margin-top:16px}
.gallery-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 10px}
.gallery-head h3{margin:0;font-size:19px}
.gallery-head code{color:var(--muted)}
.gallery-head .tag{color:var(--muted);font-size:12.5px;margin-left:auto}
.gallery-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(570px,1fr));gap:12px}
.item-card{display:flex;align-items:center;gap:12px;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px}
.tile16{width:268px;height:268px;flex:0 0 auto;border-radius:8px;display:flex;align-items:center;justify-content:center}
.tile16 img{width:256px;height:256px;image-rendering:pixelated}
.side{display:flex;flex-direction:column;gap:10px;flex:0 0 auto}
.tile8{width:136px;height:136px;border-radius:7px;display:flex;align-items:center;justify-content:center}
.tile8 img{width:128px;height:128px;image-rendering:pixelated}
.dark{background-color:#242830}
.light{background-color:#EFECE3}
.meta2{min-width:0}
.meta2 .zh{font-size:16px;font-weight:700}
.meta2 .id{display:block;color:var(--muted);font-size:11px;word-break:break-all}
.dots{display:flex;gap:4px;flex-wrap:wrap;margin:7px 0 4px}
.dots i{width:14px;height:14px;border-radius:3px;border:1px solid rgba(255,255,255,.18);display:inline-block}
.stats{color:var(--dim);font-size:11px;line-height:1.5}
.layer-grid{display:flex;flex-direction:column;gap:10px}
.layer-card{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--key);border-radius:10px;padding:12px 14px}
.layer-head{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin-bottom:8px}
.layer-head .tag{color:var(--muted);font-size:12px}
.layer-strip{display:flex;gap:12px;flex-wrap:wrap;align-items:flex-end}
.layer-strip figure{margin:0}
.layer-strip .tile{display:inline-flex;align-items:center;justify-content:center;border-radius:7px}
.layer-strip .l64{width:200px;height:104px;padding:4px}
.layer-strip .l64 img{width:192px;height:96px;image-rendering:pixelated}
.layer-strip .doll{width:112px;height:208px;padding:8px}
.layer-strip .doll img{width:96px;height:192px;image-rendering:pixelated}
.layer-strip figcaption{color:var(--dim);font-size:11px;margin-top:4px;text-align:center}
.check-table{width:100%;border-collapse:collapse;font-size:13.5px;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.check-table th,.check-table td{padding:8px 12px;border-bottom:1px solid #262B34;text-align:left;vertical-align:top}
.check-table th{color:#C7CDD7;width:210px;font-weight:600}
.check-table tr:last-child th,.check-table tr:last-child td{border-bottom:none}
.ok{color:#8FD3A8;font-weight:700}
.notes{margin:0;padding-left:20px;color:#CFD3DA;font-size:13.5px}
.notes li{margin:6px 0}
.notes code{color:#F0C4A8}
.embed{margin-top:14px}
.embed img{max-width:100%;border:1px solid var(--line);border-radius:10px;display:block}
.embed p{color:var(--dim);font-size:12px;margin:4px 0 14px}
footer{margin-top:44px;color:var(--dim);font-size:12px;border-top:1px solid var(--line);padding-top:16px}
@media (max-width:760px){
  .gallery-grid{grid-template-columns:1fr}
  .tile16{width:212px;height:212px}.tile16 img{width:192px;height:192px}
}
"""

HTML_JS = """
(function(){
  var m=document.getElementById('matrix');
  if(!m) return;
  var bgs=document.querySelectorAll('[data-matrix-bg]');
  var scs=document.querySelectorAll('[data-matrix-scale]');
  bgs.forEach(function(b){b.addEventListener('click',function(){
    m.classList.toggle('light', b.getAttribute('data-matrix-bg')==='light');
    bgs.forEach(function(x){x.classList.toggle('on',x===b);});
  });});
  scs.forEach(function(b){b.addEventListener('click',function(){
    m.classList.toggle('scale16', b.getAttribute('data-matrix-scale')==='16');
    scs.forEach(function(x){x.classList.toggle('on',x===b);});
  });});
})();
"""


def data_uri(img):
    return "data:image/png;base64," + base64.b64encode(png_bytes(img)).decode("ascii")


def build_html(items, layers, dolls, existing, totals, tier_checks):
    """生成离线单文件 HTML（无任何外链；图片 base64 内嵌；整图用同目录相对路径）。"""
    esc = html.escape
    parts = []
    parts.append("<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n")
    parts.append("<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n")
    parts.append("<title>机械动力：工法 · R3 新金属装备美术（2026-12-30）</title>\n")
    parts.append("<style>" + HTML_CSS + "</style>\n</head>\n<body>\n<div class=\"wrap\">\n")

    # ── 页头
    parts.append("<header>\n<div class=\"kicker\">CREATE: UNIT OPERATIONS · R3 ART REVIEW</div>\n")
    parts.append("<h1>R3 新金属装备美术 · 六档金属阶梯</h1>\n")
    parts.append("<div class=\"status\">%s</div>\n" % esc(STATUS))
    parts.append("<p class=\"meta\">对象：49 件装备图标 + 2 个新锭 = <b>51 张 16×16 物品贴图</b>与 <b>51 个物品模型</b>；"
                 "6 套护甲层 × 2 = <b>12 张 64×32 护甲层贴图</b>。新 PNG 合计 <b>63 张</b>。"
                 "生成器：<code>工具/gen_metal_gear_assets.py</code>（幂等、确定性）。</p>\n")
    parts.append("<p class=\"lead\">六档：青铜 → 钢 → 不锈钢 → 钛 → 镍基高温合金 → 特种钢；"
                 "调色板严格按已批准 R2 方案 §7.2，形状沿用原版护甲剪影与现有青铜工具母版。"
                 "本页所有图标/护甲层均直接读取自落位的 src 资产。</p>\n</header>\n")

    # ── 色板
    parts.append("<h2 id=\"palette\">六档色板</h2>\n")
    parts.append("<p class=\"lead\">青铜沿用现有 <code>gen_early_game_assets.PALETTE</code> 的 d/b/h/y；工具木柄 s/S/k 三色不变。"
                 "钢锭顶面的 <code>#A2AAAD</code> 为全批唯一新增中间色（主色 #7C878B ↔ 高光 #C8CDCF 各 50%）。</p>\n")
    parts.append("<div class=\"pal-grid\">\n")
    for t in TIERS:
        chips = []
        for hx, role, note in t["swatches"]:
            extra = (" · " + esc(note)) if note else ""
            chips.append('<div class="sw"><span class="chip" style="background:%s"></span><b>%s</b>'
                         '<small>%s%s</small></div>' % (esc(hx), esc(hx), esc(role), extra))
        parts.append('<article class="pal-card" style="--key:%s"><header><h3>%s</h3><code>%s</code>'
                     '<span class="stage">%s</span></header><p class="tag">%s</p>'
                     '<div class="swatches">%s</div></article>\n'
                     % (esc(t["key_color"]), esc(t["zh"]), esc(t["id"]), esc(t["stage"]),
                        esc(t["tagline"]), "".join(chips)))
    parts.append("</div>\n")
    parts.append('<p class="note-line">工具木柄（3 色，沿用现有青铜工具）：'
                 '<code>s #5E3C20</code> · <code>S #8E6034</code> · <code>k #3A2610</code>。</p>\n')

    # ── 矩阵
    parts.append("<h2 id=\"matrix-title\">六档并排对照（深/浅底 · 8×/16×）</h2>\n")
    parts.append("<p class=\"lead\">“新”＝本轮 51 件新资产（全彩）；“既有”＝游戏里已存在的旧资源（降透明度，仅作阶梯对照，本轮未改）。"
                 "按钮为纯本地脚本切换。</p>\n")
    parts.append('<div class="controls">'
                 '<button data-matrix-bg="dark" class="on">深底</button>'
                 '<button data-matrix-bg="light">浅底</button>'
                 '<span class="sep"></span>'
                 '<button data-matrix-scale="8" class="on">8×</button>'
                 '<button data-matrix-scale="16">16×</button>'
                 '<span class="hint">仅作用于下方矩阵；全部 51 件栏固定展示 16× 与 8× 深/浅底</span></div>\n')
    parts.append("<div class=\"table-scroll\"><table class=\"matrix\" id=\"matrix\">\n<thead><tr><th>件</th>")
    for t in TIERS:
        parts.append('<th style="--key:%s"><span class="dot"></span>%s<code>%s</code></th>'
                     % (esc(t["key_color"]), esc(t["zh"]), esc(t["id"])))
    parts.append("</tr></thead>\n<tbody>\n")
    new_lookup = {(it["tier_id"], it["piece"]): it for it in items}
    for piece, pzh in ALL_PIECES:
        parts.append("<tr><th>%s</th>" % esc(pzh))
        for t in TIERS:
            it = new_lookup.get((t["id"], piece))
            if it is not None:
                parts.append('<td class="cell new"><div class="tile"><img src="%s" alt="%s"></div>'
                             '<div class="cap"><span class="zh">%s</span><span class="badge new">新</span></div>'
                             '<code>%s</code></td>'
                             % (data_uri(it["image"]), esc(it["zh"]), esc(it["zh"]), esc(it["id"])))
                continue
            ex = existing.get((t["id"], piece))
            if ex is not None:
                parts.append('<td class="cell old"><div class="tile"><img src="%s" alt="%s"></div>'
                             '<div class="cap"><span class="zh">%s</span><span class="badge">既有</span></div>'
                             '<code>%s</code></td>'
                             % (data_uri(ex["image"]), esc(ex["zh"]), esc(ex["zh"]), esc(ex["id"])))
            else:
                parts.append('<td class="cell empty"><div class="tile">—</div><div class="cap"><span class="zh">—</span></div><code>—</code></td>')
        parts.append("</tr>\n")
    parts.append("</tbody></table></div>\n")

    # ── 全部 51 件
    parts.append("<h2 id=\"all51\">全部 51 件 · 16× / 8×（深底 + 浅底）</h2>\n")
    parts.append("<p class=\"lead\">每张卡片：左＝16× 深底（256px）；右＝8× 深底 + 8× 浅底（各 128px）。下方色点为本图实际用色，"
                 "统计含色数 / 最高通道 / 孤立像素。共 <b>51</b> 件。</p>\n")
    shown = 0
    for t in TIERS:
        t_items = [it for it in items if it["tier_id"] == t["id"]]
        shown += len(t_items)
        parts.append('<section class="tier-gallery" style="--key:%s">\n<div class="gallery-head"><span class="dot"></span>'
                     '<h3>%s</h3><code>%s</code><span class="tag">%s · %s · %d 件</span></div>\n<div class="gallery-grid">\n'
                     % (esc(t["key_color"]), esc(t["zh"]), esc(t["id"]), esc(t["tagline"]), esc(t["stage"]), len(t_items)))
        for it in t_items:
            uri = data_uri(it["image"])
            st = it["stats"]
            dots = "".join('<i style="background:%s" title="%s"></i>' % (esc(c), esc(c)) for c in st["colors_hex"])
            iso_val = st["iso_detached"] if it["kind"] == "tool" else st["iso_same"]
            iso_txt = "8 邻全透明孤立 0" if it["kind"] == "tool" else "8 邻无同色孤立 0"
            kind_zh = {"armor": "护甲图标", "tool": "工具", "ingot": "新锭"}[it["kind"]]
            parts.append(
                '<article class="item-card" data-id="%s">'
                '<div class="tile16 dark"><img src="%s" alt="%s 16×"></div>'
                '<div class="side"><div class="tile8 dark"><img src="%s" alt="%s 8× 深底"></div>'
                '<div class="tile8 light"><img src="%s" alt="%s 8× 浅底"></div></div>'
                '<div class="meta2"><div class="zh">%s</div><code class="id">%s</code>'
                '<div class="dots">%s</div><div class="stats">%s · %d 色 · 最高通道 %d · %s（%d）<br>'
                '模型 parent：<code>%s</code></div></div></article>\n'
                % (esc(it["id"]), uri, esc(it["zh"]), uri, esc(it["zh"]), uri, esc(it["zh"]),
                   esc(it["zh"]), esc(it["id"]), dots, kind_zh, st["colors"], st["max_channel"], iso_txt, iso_val,
                   esc(it["parent"])))
        parts.append("</div></section>\n")
    assert shown == 51, shown

    # ── 护甲层
    parts.append("<h2 id=\"layers\">护甲层贴图（64×32 · 6 套 × layer_1 / layer_2）</h2>\n")
    parts.append("<p class=\"lead\">layer_1 = 头盔帽层 / 胸甲 / 靴子；layer_2 = 护腿 / 裤层。每套给出 3× 深底与浅底；"
                 "右侧为实际 UV 面（头/胸/臂/腰/腿/靴）把 layer_2 叠在 layer_1 之下的 16×32 正/背面拼合示意（6×）。</p>\n")
    parts.append("<div class=\"layer-grid\">\n")
    for t in TIERS:
        figs = []
        for ln in (1, 2):
            limg = layers[(t["id"], ln)]["image"]
            lst = layers[(t["id"], ln)]["stats"]
            luri = data_uri(limg)
            for mode, lab in (("dark", "深底"), ("light", "浅底")):
                figs.append('<figure><div class="tile l64 %s"><img src="%s" alt="%s layer_%d %s"></div>'
                            '<figcaption>layer_%d · %s 3× · %d 色</figcaption></figure>'
                            % (mode, luri, esc(t["id"]), ln, lab, ln, lab, lst["colors"]))
        for name, lab, mode in (("front", "正面", "dark"), ("back", "背面", "light")):
            dimg = dolls[t["id"]][name]
            figs.append('<figure><div class="tile doll %s"><img src="%s" alt="%s %s拼合"></div>'
                        '<figcaption>%s拼合 6× · %s</figcaption></figure>'
                        % (mode, data_uri(dimg), esc(t["id"]), lab, lab, "暗底" if mode == "dark" else "亮底"))
        dc = dolls[t["id"]]["check"]
        l1c = layers[(t["id"], 1)]["stats"]["colors"]
        l2c = layers[(t["id"], 2)]["stats"]["colors"]
        parts.append('<article class="layer-card" style="--key:%s"><div class="layer-head"><h3>%s</h3><code>%s</code>'
                     '<span class="tag">%s · layer_1 %d 色 / layer_2 %d 色 · alpha 蒙版同原版；'
                     '正面拼合 %d px / 背面拼合 %d px</span></div><div class="layer-strip">%s</div></article>\n'
                     % (esc(t["key_color"]), esc(t["zh"]), esc(t["id"]), esc(t["stage"]),
                        l1c, l2c, dc["front"]["opaque"], dc["back"]["opaque"], "".join(figs)))
    parts.append("</div>\n")

    # ── 自检
    parts.append("<h2 id=\"checks\">自检结果</h2>\n")
    parts.append("<p class=\"lead\">口径：16×16 物品图标 3–7 色 / 逐通道 ≤238 / 孤立 0（护甲与锭按 8 邻无同色；手持工具按 8 邻全透明）；"
                 "64×32 护甲层 3–7 色 / 逐通道 ≤238 / 同色孤立与全透明孤立均为 0 / alpha 蒙版与原版逐像素一致。</p>\n")
    parts.append("<table class=\"check-table\">\n")
    rows = [
        ("物品贴图", "<span class=\"ok\">51 / 51</span> · 16×16 RGBA · 不透明像素 %d–%d · 色数 %d–%d"
                     % (totals["item_opaque_min"], totals["item_opaque_max"],
                        totals["item_colors_min"], totals["item_colors_max"])),
        ("物品模型", "<span class=\"ok\">51 / 51</span> · <code>minecraft:item/generated</code> %d 个（护甲 %d + 新锭 %d）· "
                     "<code>minecraft:item/handheld</code> %d 个（工具）；UTF-8、2 空格缩进、layer0 → "
                     "<code>unit_operations:item/&lt;id&gt;</code>"
                     % (totals["model_generated"], totals["armor_icons"], totals["ingots"], totals["model_handheld"])),
        ("护甲层贴图", "<span class=\"ok\">12 / 12</span> · 64×32 RGBA · 色数 %d–%d · 逐通道最大 %d · "
                       "alpha 蒙版与原版 diamond_layer_1/2 逐像素一致 12/12"
                       % (totals["layer_colors_min"], totals["layer_colors_max"], totals["layer_max_channel"])),
        ("孤立像素", "护甲图标 + 新锭 8 邻无同色孤立合计 <span class=\"ok\">%d</span>；工具 8 邻全透明孤立合计 "
                     "<span class=\"ok\">%d</span>；护甲层同色孤立 <span class=\"ok\">%d</span> / 全透明孤立 "
                     "<span class=\"ok\">%d</span>"
                     % (totals["item_iso_same_total"], totals["tool_iso_detached_total"],
                        totals["layer_iso_same_total"], totals["layer_iso_detached_total"])),
        ("色数与亮度", "物品图标 %d–%d 色（工具固定 7 色 = 4 金属 + 3 木柄；高温合金护甲图标 5 色，其余 4 色）；"
                       "全批逐通道最大 <span class=\"ok\">%d</span>（≤238）；无超色数 / 超亮度 / 孤立例外"
                       % (totals["item_colors_min"], totals["item_colors_max"], totals["max_channel_all"])),
        ("形状 / alpha 母版", "25/25 工具 alpha 蒙版 = 现有 <code>bronze_*</code> 工具；24/24 护甲图标 alpha 蒙版 = 原版 "
                              "<code>diamond_*</code> 图标；2/2 新锭轮廓 = <code>bronze_ingot</code>（135 不透明像素，"
                              "<code>make_vanilla_box_ingot</code> 四色立体锭）"),
        ("正背面连贯", "6/6 档 layer_2→layer_1 拼合的 16×32 纸娃娃：正面/背面头、躯干、双臂、双腿、靴区均有像素，"
                       "颜色全部来自本档色板；12/12 UV 源面非空（详见 <code>manifest.json</code> doll_checks）"),
        ("幂等 / 可复现", "确定性写盘（逐字节相同则 0 写入；PNG 自编码无时间戳；manifest 无时间戳）。"
                          "<code>manifest.json</code> 记录 118 个输出文件 SHA-256（含 index.html，不含 manifest 自身）"
                          "与核心指纹 <code>%s…</code>（覆盖 63 张 PNG + 51 个模型 + 3 张预览整图，"
                          "不含 index.html 以免自引用）"
                          % esc(totals["fingerprint_sha256"][:16])),
        ("文件计数", "src 资产：51 PNG + 51 JSON + 12 PNG = <b>114</b> 个；预览目录：<code>index.html</code>、"
                     "<code>preview_sheet.png</code>、<code>armor_layers_preview.png</code>、<code>palette.png</code>、"
                     "<code>manifest.json</code> 共 <b>5</b> 个"),
    ]
    for k, v in rows:
        parts.append("<tr><th>%s</th><td>%s</td></tr>\n" % (k, v))
    parts.append("</table>\n")

    # ── 说明
    parts.append("<h2 id=\"notes\">色板 / 形状做法与说明</h2>\n<ul class=\"notes\">\n")
    notes = [
        "调色板严格按 R2 方案 §7.2：<b>青铜</b>沿用现有 <code>gen_early_game_assets.PALETTE</code> 的 d/b/h/y"
        "（#6A3E1A / #B36E30 / #CF8C42 / #E2B06C，与现有青铜工具一致；不采用旧建议的铜绿）；工具木柄 s/S/k"
        "（#5E3C20 / #8E6034 / #3A2610）三色不变。钢锭顶面使用主色↔高光 50/50 派生的中间色 #A2AAAD（全批唯一新增中间色）。",
        "工具（25 张）：以现有 <code>bronze_{sword,pickaxe,axe,shovel,hoe}.png</code> 为形状母版（轮廓与木柄逐像素不变），"
        "把金属四色 d/b/h/y 重映射为各档四色：d 暗边 / b 主色 / h 副调或氧化色 / y 高光。钢 h=回火紫蓝 #5C5F86、"
        "b=中性钢灰 #7C878B、y=冷浅灰 #C8CDCF；不锈钢 b=冷银 #C3CED0、h=青灰线 #7E9297、y=搪瓷白 #ECE7D8；"
        "钛 b=钛蓝灰 #8FA6B6、h=阳极氧化蓝紫 #6472A8、y=冰白 #DCE4E9；高温合金 b=镍黄 #B49B5E、h=高温氧化橙 #D9743F、"
        "y=淡金 #E2D3A4；特种钢 b=深海军钢蓝 #2D3B4F、h=焦橙 #C9542C、y=冷银边 #AEB9C4。每张 7 色（4 金属 + 3 木柄）。",
        "护甲图标（24 张）：以原版 <code>diamond_{helmet,chestplate,leggings,boots}.png</code>（7 级明度）为轮廓母版，"
        "按明度排名重映射到本档 4–5 色色阶（0–1 暗部/描边、2 副调/点缀、3–4 主色、5–6 高光），保持原版剪影与明暗结构；"
        "随后做「同色 8 邻」孤立清理至 0。青铜 / 钢 / 不锈钢 / 钛 / 特种钢 4 色；镍基高温合金 5 色（含回火蓝与氧化橙）。",
        "新锭（2 张）：调用 <code>gen_fab_items.make_vanilla_box_ingot(palette, \"4\")</code> 四色立体长锭"
        "（原版 iron_ingot 长方体透视，135 不透明像素，非旧正梯形）。钢锭 4 色：#2F3438 / #7C878B / #A2AAAD / #C8CDCF；"
        "不锈钢锭 4 色：#3B4B50 / #7E9297 / #C3CED0 / #ECE7D8。",
        "护甲层（12 张）：以原版 <code>diamond_layer_1/2.png</code>（64×32）为布局与 alpha 母版，按明度排名重映射"
        "（layer_1 10 级、layer_2 9 级）；layer_1 = 头盔帽层 / 胸甲 / 靴子，layer_2 = 护腿 / 裤层；alpha 蒙版 12/12 "
        "与母版逐像素一致；重映射后做同色 8 邻孤立清理（全透明孤立同为 0）。每套 4–5 色。",
        "正背面连贯：<code>armor_layers_preview.png</code> 与本页护甲层栏把 layer_2（护腿/腰）与 layer_1（头盔/胸甲/臂/靴）"
        "按原版 UV 面拼合成 16×32 纸娃娃（正面 / 背面），六档每档头、躯干、双臂、双腿、靴区像素均 &gt; 0，"
        "颜色全部来自该档护甲层色板（详见 <code>manifest.json</code> 的 doll_checks）。",
        "例外说明：<b>无</b>超色数、超亮度或孤立像素例外。高温合金护甲图标与护甲层为 5 色（其余图标 4 色）；工具统一 7 色；"
        "全批不透明像素逐通道最大 %d（≤238）。" % totals["max_channel_all"],
        "边界：本轮只写本任务作用域（新生成器 <code>工具/gen_metal_gear_assets.py</code>、51 张贴图、51 个模型、"
        "12 张护甲层、本预览目录）；未改 Java / 配方 / lang / selftest / research / 既有旧资源；未构建、未部署、未 commit。"
        "状态：<b>%s</b>。" % esc(STATUS),
    ]
    for n in notes:
        parts.append("<li>%s</li>\n" % n)
    parts.append("</ul>\n")

    # ── 整图
    parts.append("<h2 id=\"sheets\">整图预览</h2>\n")
    parts.append('<p class="lead">同目录下的三张整图（本地相对路径，无外链）：</p>\n<div class="embed">\n')
    parts.append('<img src="preview_sheet.png" alt="51 件物品图标总览"><p>preview_sheet.png · 全部 51 件新图标（6×）+ 中文名 + id；空格 = 既有资源未改。</p>\n')
    parts.append('<img src="armor_layers_preview.png" alt="12 张护甲层贴图与正背面拼合"><p>armor_layers_preview.png · 6 套 layer_1/2 + 正/背面 UV 拼合。</p>\n')
    parts.append('<img src="palette.png" alt="六档色板"><p>palette.png · 六档色板与工具木柄三色。</p>\n')
    parts.append("</div>\n")

    parts.append("<footer>机械动力：工法（unit_operations）· %s · <b>%s</b><br>"
                 "生成器：<code>工具/gen_metal_gear_assets.py</code> · 预览目录：<code>预览/金属装备美术-R3-20261230/</code>"
                 "· manifest 指纹 <code>%s</code></footer>\n"
                 % (esc(ROUND), esc(STATUS), esc(totals["fingerprint_sha256"])))
    parts.append("</div>\n<script>" + HTML_JS + "</script>\n</body>\n</html>\n")
    return "".join(parts)


# =====================================================================
# 七 · 主流程
# =====================================================================
def main():
    os.makedirs(PREVIEW, exist_ok=True)
    os.makedirs(TEX_ITEM, exist_ok=True)
    os.makedirs(MOD_ITEM, exist_ok=True)
    os.makedirs(TEX_ARMOR, exist_ok=True)

    # 语言（只读；缺失用回退名）
    lang = {}
    if os.path.isfile(LANG_ZH):
        with open(LANG_ZH, "r", encoding="utf-8") as f:
            lang = json.load(f)

    jar_path, vanilla = load_vanilla()
    print("[gen_metal_gear_assets] 原版底图：%s" % os.path.relpath(jar_path, ROOT))

    # 现有 bronze 工具 / 锭（形状母版；只读）
    bronze_tools = {}
    for piece, _ in TOOL_PIECES:
        p = os.path.join(TEX_ITEM, "bronze_%s.png" % piece)
        assert os.path.isfile(p), ("缺少形状母版", p)
        bronze_tools[piece] = Image.open(p).convert("RGBA")
    p_bi = os.path.join(TEX_ITEM, "bronze_ingot.png")
    assert os.path.isfile(p_bi), ("缺少青铜锭母版", p_bi)
    bronze_ingot_alpha = alpha_bytes(Image.open(p_bi).convert("RGBA"))

    plan = build_item_plan()
    assert len(plan) == 51, len(plan)
    items = []
    for spec in plan:
        t = spec["tier"]
        kind = spec["kind"]
        iid = spec["id"]
        if kind == "armor":
            src = vanilla["diamond_" + spec["piece"]]
            img = remap_by_rank(src, t["icon_ramp"], t["icon_map"], iid)
            img, fixed = clean_isolated_strict(img)
            st = validate_item(img, "armor", iid, src_alpha=alpha_bytes(src))
            alpha_ref = "minecraft:diamond_%s.png（alpha 逐像素一致）" % spec["piece"]
        elif kind == "tool":
            assert t["tool"] is not None
            src = bronze_tools[spec["piece"]]
            img = remap_tool(src, t["tool"], iid)
            fixed = 0
            st = validate_item(img, "tool", iid, src_alpha=alpha_bytes(src))
            alpha_ref = "现有 bronze_%s.png（alpha 逐像素一致）" % spec["piece"]
        else:
            assert kind == "ingot" and t["ingot"] is not None and t["ingot"]["id"] == iid
            palette = tuple(rgb(h) for h in t["ingot"]["palette"])
            img = F.make_vanilla_box_ingot(palette, "4")
            fixed = 0
            st = validate_item(img, "ingot", iid, src_alpha=bronze_ingot_alpha)
            alpha_ref = "现有 bronze_ingot.png（轮廓/alpha 逐像素一致）"
        zh = lang.get("item.unit_operations." + iid) or spec["zh_fallback"]
        items.append({
            "id": iid, "zh": zh, "tier_id": t["id"], "piece": spec["piece"], "kind": kind,
            "parent": spec["parent"], "image": img, "stats": st, "fixed_iso": fixed,
            "alpha_ref": alpha_ref,
        })
    assert len(items) == 51
    print("[gen_metal_gear_assets] 物品图标：%d 张" % len(items))
    for it in items:
        st = it["stats"]
        iso = st["iso_detached"] if it["kind"] == "tool" else st["iso_same"]
        print("  %-38s %-6s colors=%d max=%3d opaque=%3d iso=%d fixed=%d"
              % (it["id"], it["kind"], st["colors"], st["max_channel"], st["opaque"], iso, it["fixed_iso"]))

    # 护甲层（6 套 × 2）
    layers = {}
    for t in TIERS:
        for ln in (1, 2):
            src = vanilla["diamond_layer_%d" % ln]
            key = "%s_layer_%d" % (t["id"], ln)
            img = remap_by_rank(src, t["layer_ramp"], t["layer1_map" if ln == 1 else "layer2_map"], key)
            img, fixed = clean_isolated_strict(img)
            st = validate_layer(img, alpha_bytes(src), key)
            layers[(t["id"], ln)] = {
                "image": img, "stats": st, "fixed_iso": fixed,
                "alpha_ref": "minecraft:diamond_layer_%d.png（alpha 逐像素一致）" % ln,
            }
    assert len(layers) == 12
    print("[gen_metal_gear_assets] 护甲层：%d 张" % len(layers))
    for t in TIERS:
        for ln in (1, 2):
            st = layers[(t["id"], ln)]["stats"]
            print("  %-28s colors=%d max=%3d opaque=%3d iso_same=%d iso_detached=%d fixed=%d"
                  % ("%s_layer_%d" % (t["id"], ln), st["colors"], st["max_channel"], st["opaque"],
                     st["iso_same"], st["iso_detached"], layers[(t["id"], ln)]["fixed_iso"]))

    # 正/背面 UV 拼合纸娃娃
    dolls = {}
    for t in TIERS:
        l1 = layers[(t["id"], 1)]["image"]
        l2 = layers[(t["id"], 2)]["image"]
        front, back = paper_dolls(l1, l2)
        chk = doll_check(front, back, l1, l2, t["layer_ramp"])
        dolls[t["id"]] = {"front": front, "back": back, "check": chk}
        print("  [拼合] %-19s 正面 %3d px / 背面 %3d px；头 %d 胸 %d 臂 %d+%d 腿 %d 靴 %d"
              % (t["id"], chk["front"]["opaque"], chk["back"]["opaque"],
                 chk["front"]["regions"]["head"], chk["front"]["regions"]["torso"],
                 chk["front"]["regions"]["arm_left"], chk["front"]["regions"]["arm_right"],
                 chk["front"]["regions"]["legs"], chk["front"]["regions"]["boots_zone"]))

    # 既有对照资源（HTML 矩阵用；只读）
    existing = {}
    for (tid, piece), iid in EXISTING_IDS.items():
        p = os.path.join(TEX_ITEM, iid + ".png")
        assert os.path.isfile(p), ("缺少既有对照贴图", p)
        ex = Image.open(p).convert("RGBA")
        existing[(tid, piece)] = {"id": iid, "image": ex,
                                  "zh": lang.get("item.unit_operations." + iid) or iid}

    # ── 写 src 资产
    files = {}
    item_manifest = []
    for it in items:
        png_rel = "src/main/resources/assets/unit_operations/textures/item/%s.png" % it["id"]
        json_rel = "src/main/resources/assets/unit_operations/models/item/%s.json" % it["id"]
        pb = png_bytes(it["image"])
        jb = item_model_bytes(it["id"], it["parent"])
        write_if_changed(os.path.join(ROOT, png_rel), pb)
        write_if_changed(os.path.join(ROOT, json_rel), jb)
        files[png_rel] = sha256_bytes(pb)
        files[json_rel] = sha256_bytes(jb)
        st = it["stats"]
        item_manifest.append({
            "id": it["id"], "zh": it["zh"], "tier": it["tier_id"], "piece": it["piece"], "kind": it["kind"],
            "model_parent": it["parent"],
            "texture": "textures/item/%s.png" % it["id"],
            "model": "models/item/%s.json" % it["id"],
            "size": [st["width"], st["height"]], "mode": st["mode"],
            "opaque": st["opaque"], "colors": st["colors"], "colors_hex": st["colors_hex"],
            "color_counts": st["color_counts"], "max_channel": st["max_channel"],
            "iso_same": st["iso_same"], "iso_detached": st["iso_detached"],
            "iso_rule": "8 邻全透明" if it["kind"] == "tool" else "8 邻同色",
            "isolated_for_rule": st["iso_detached"] if it["kind"] == "tool" else st["iso_same"],
            "corners_transparent": st["corners_transparent"],
            "border_opaque_pixels": st["border_opaque_pixels"],
            "iso_fixed_pixels": it["fixed_iso"],
            "alpha_mask": it["alpha_ref"],
            "sha256_png": files[png_rel], "sha256_model": files[json_rel],
        })

    layer_manifest = []
    for t in TIERS:
        for ln in (1, 2):
            key = "%s_layer_%d" % (t["id"], ln)
            rel = "src/main/resources/assets/unit_operations/textures/models/armor/%s.png" % key
            pb = png_bytes(layers[(t["id"], ln)]["image"])
            write_if_changed(os.path.join(ROOT, rel), pb)
            files[rel] = sha256_bytes(pb)
            st = layers[(t["id"], ln)]["stats"]
            layer_manifest.append({
                "material": t["id"], "zh": t["zh"], "layer": ln,
                "texture": "textures/models/armor/%s.png" % key,
                "size": [st["width"], st["height"]], "mode": st["mode"],
                "opaque": st["opaque"], "colors": st["colors"], "colors_hex": st["colors_hex"],
                "color_counts": st["color_counts"], "max_channel": st["max_channel"],
                "iso_same": st["iso_same"], "iso_detached": st["iso_detached"],
                "corners_transparent": st["corners_transparent"],
                "iso_fixed_pixels": layers[(t["id"], ln)]["fixed_iso"],
                "alpha_mask": layers[(t["id"], ln)]["alpha_ref"],
                "sha256_png": files[rel],
            })

    # ── 预览整图（先渲染到内存，写盘后再把哈希记进 manifest）
    sheet = render_preview_sheet(items)
    layers_png = render_armor_layers_preview(layers, dolls)
    palette_png = render_palette_png()
    preview_pngs = [
        ("preview_sheet.png", sheet),
        ("armor_layers_preview.png", layers_png),
        ("palette.png", palette_png),
    ]
    for name, im in preview_pngs:
        rel = "预览/金属装备美术-R3-20261230/" + name
        pb = png_bytes(im)
        write_if_changed(os.path.join(PREVIEW, name), pb)
        files[rel] = sha256_bytes(pb)

    # ── 汇总
    item_stats = [it["stats"] for it in items]
    layer_stats = [layers[(t["id"], ln)]["stats"] for t in TIERS for ln in (1, 2)]
    strict_items = [s for it, s in zip(items, item_stats) if it["kind"] != "tool"]
    tool_items = [s for it, s in zip(items, item_stats) if it["kind"] == "tool"]
    totals = {
        "item_textures": len(item_manifest),
        "item_models": len(item_manifest),
        "armor_layers": len(layer_manifest),
        "new_png_total": len(item_manifest) + len(layer_manifest),
        "armor_icons": sum(1 for it in items if it["kind"] == "armor"),
        "tools": sum(1 for it in items if it["kind"] == "tool"),
        "ingots": sum(1 for it in items if it["kind"] == "ingot"),
        "model_generated": sum(1 for it in items if it["parent"] == "minecraft:item/generated"),
        "model_handheld": sum(1 for it in items if it["parent"] == "minecraft:item/handheld"),
        "item_opaque_min": min(s["opaque"] for s in item_stats),
        "item_opaque_max": max(s["opaque"] for s in item_stats),
        "item_colors_min": min(s["colors"] for s in item_stats),
        "item_colors_max": max(s["colors"] for s in item_stats),
        "item_max_channel": max(s["max_channel"] for s in item_stats),
        "item_iso_same_total": sum(s["iso_same"] for s in strict_items),
        "tool_iso_detached_total": sum(s["iso_detached"] for s in tool_items),
        "layer_opaque_min": min(s["opaque"] for s in layer_stats),
        "layer_opaque_max": max(s["opaque"] for s in layer_stats),
        "layer_colors_min": min(s["colors"] for s in layer_stats),
        "layer_colors_max": max(s["colors"] for s in layer_stats),
        "layer_max_channel": max(s["max_channel"] for s in layer_stats),
        "layer_iso_same_total": sum(s["iso_same"] for s in layer_stats),
        "layer_iso_detached_total": sum(s["iso_detached"] for s in layer_stats),
        "max_channel_all": max(max(s["max_channel"] for s in item_stats),
                               max(s["max_channel"] for s in layer_stats)),
    }
    assert totals["new_png_total"] == 63
    assert totals["armor_icons"] == 24 and totals["tools"] == 25 and totals["ingots"] == 2
    assert totals["item_iso_same_total"] == 0 and totals["tool_iso_detached_total"] == 0
    assert totals["layer_iso_same_total"] == 0 and totals["layer_iso_detached_total"] == 0
    assert totals["max_channel_all"] <= 238
    totals["fingerprint_sha256"] = "PENDING"

    tier_checks = {}
    tier_palettes = {}
    for t in TIERS:
        l1 = layers[(t["id"], 1)]["stats"]
        l2 = layers[(t["id"], 2)]["stats"]
        tier_checks[t["id"]] = {
            "layer_1_colors": l1["colors"], "layer_2_colors": l2["colors"],
            "layer_1_opaque": l1["opaque"], "layer_2_opaque": l2["opaque"],
            "doll_front_opaque": dolls[t["id"]]["check"]["front"]["opaque"],
            "doll_back_opaque": dolls[t["id"]]["check"]["back"]["opaque"],
        }
        tier_palettes[t["id"]] = {
            "zh": t["zh"], "en": t["en"], "stage": t["stage"], "tagline": t["tagline"],
            "key_color": t["key_color"], "tool": t["tool"],
            "icon_ramp": t["icon_ramp"], "icon_map": t["icon_map"],
            "layer_ramp": t["layer_ramp"], "layer1_map": t["layer1_map"], "layer2_map": t["layer2_map"],
            "swatches": [{"hex": hx, "role": role, "note": note} for hx, role, note in t["swatches"]],
            "ingot": t["ingot"],
        }

    # 核心指纹：覆盖 src 资产（63 PNG + 51 JSON）与 3 张预览整图；index.html 自身不计入
    # （否则「页面里展示的指纹」包含页面自身哈希会形成自引用；index.html 的哈希仍记入 files 清单）。
    def fingerprint(file_map):
        text = "".join("%s %s\n" % (k, file_map[k]) for k in sorted(file_map))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    totals["fingerprint_sha256"] = fingerprint(files)
    core_file_count = len(files)
    html_text = build_html(items, layers, dolls, existing, totals, tier_checks)
    html_bytes = html_text.encode("utf-8")
    html_rel = "预览/金属装备美术-R3-20261230/index.html"
    write_if_changed(os.path.join(PREVIEW, "index.html"), html_bytes)
    files[html_rel] = sha256_bytes(html_bytes)
    assert core_file_count == 117, core_file_count

    manifest = {
        "project": "机械动力：工法 / unit_operations",
        "round": ROUND,
        "status": STATUS,
        "generator": GEN_REL,
        "mc_version": "1.21.1 / NeoForge 21.1.250",
        "vanilla_source_jar": os.path.relpath(jar_path, ROOT).replace("\\", "/"),
        "counts": {
            "item_textures": 51, "item_models": 51, "armor_layers": 12, "new_png_total": 63,
            "armor_icons": 24, "tools": 25, "ingots": 2,
            "src_asset_files": 114,
            "preview_files": ["index.html", "preview_sheet.png", "armor_layers_preview.png",
                              "palette.png", "manifest.json"],
            "total_output_files": 119,
        },
        "totals": totals,
        "tier_palettes": tier_palettes,
        "tier_checks": tier_checks,
        "items": item_manifest,
        "layers": layer_manifest,
        "doll_checks": {t["id"]: dolls[t["id"]]["check"] for t in TIERS},
        "iso_rules": {
            "armor_icon_and_ingot": "8 邻内必须有同色（r160Tex 严格口径）",
            "handheld_tool": "8 邻全透明才算孤立（原版风斜线/异色相邻允许）",
            "armor_layer": "同色孤立与全透明孤立均为 0",
        },
        "notes": [
            "调色板严格按 R2 方案 §7.2；青铜沿用 gen_early_game_assets.PALETTE 的 d/b/h/y，木柄 s/S/k 不变。",
            "钢锭顶面 #A2AAAD 为全批唯一新增中间色（主色 #7C878B ↔ 高光 #C8CDCF 50/50）。",
            "工具以现有 bronze 5 件工具贴图为形状母版，仅重映射 4 个金属色；木柄与 alpha 蒙版逐像素不变。",
            "护甲图标以原版 diamond 四件护甲图标为剪影母版，按明度排名重映射后做同色 8 邻孤立清理。",
            "新锭使用 gen_fab_items.make_vanilla_box_ingot(palette, \"4\") 四色立体长锭（135 不透明像素）。",
            "护甲层以原版 diamond_layer_1/2 为布局与 alpha 母版（64×32），重映射后做同色 8 邻孤立清理。",
            "例外：无。高温合金护甲图标/护甲层 5 色，其余图标 4 色；工具统一 7 色；全批逐通道最大 ≤238。",
            "边界：未改 Java / 配方 / lang / selftest / research / 既有旧资源；未构建、未部署、未 commit。",
        ],
        "files": {k: files[k] for k in sorted(files)},
        "file_count": len(files),
        "fingerprint_sha256": totals["fingerprint_sha256"],
        "fingerprint_covers": "63 张新 PNG + 51 个物品模型 JSON + 3 张预览整图 = 117 个文件"
                              "（不含 index.html 与 manifest.json 自身）",
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    write_if_changed(os.path.join(PREVIEW, "manifest.json"), manifest_bytes)

    print("[gen_metal_gear_assets] 汇总：贴图 %d / 模型 %d / 护甲层 %d / 新 PNG %d"
          % (totals["item_textures"], totals["item_models"], totals["armor_layers"], totals["new_png_total"]))
    print("  图标色数 %d–%d；护甲层色数 %d–%d；全批逐通道最大 %d（≤238）"
          % (totals["item_colors_min"], totals["item_colors_max"],
             totals["layer_colors_min"], totals["layer_colors_max"], totals["max_channel_all"]))
    print("  孤立：护甲/锭同色 %d；工具全透明 %d；护甲层同色 %d / 全透明 %d"
          % (totals["item_iso_same_total"], totals["tool_iso_detached_total"],
             totals["layer_iso_same_total"], totals["layer_iso_detached_total"]))
    print("  模型：generated %d / handheld %d"
          % (totals["model_generated"], totals["model_handheld"]))
    print("  指纹 fingerprint_sha256 = %s" % totals["fingerprint_sha256"])
    print("  预览：%s（index.html / preview_sheet.png / armor_layers_preview.png / palette.png / manifest.json）"
          % os.path.relpath(PREVIEW, ROOT).replace("\\", "/"))
    print("[gen_metal_gear_assets] 本次实际写入 %d 个文件（内容未变则 0 写入；幂等）" % _WRITES[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
