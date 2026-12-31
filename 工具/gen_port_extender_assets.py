#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_port_extender_assets.py —— 第四代「B · 1970s 搪瓷」· 拓展接口（port_extender）资产 + 预览页。

口径（2026-12-26）：
  · 新方块 id = port_extender（中文「拓展接口」/ 英文「Port Extender」），贴在任意端口方块朝外的面上，
    用来拓展能接管道的面数；「属性根据它贴合放置的那个方块走」。
  · 外观中性、可辨认为「接口 / 汇流」：中性钢灰搪瓷 + 黄铜边 + 四向十字汇流标记；
    不用蓝 / 铜蓝 / 绿 / 琥珀闪电等专用口配色。
  · 六面 16×16 手绘、不拉伸、无随机噪点；亮部 ≤ 238；平面 B 风格与现有 8 个端口一致。
      正面（模型 north = 朝外主面）  普通面：中性钢壳 + 居中黄铜插座环 + 深炭黑喉口 + 黄铜触点芯 + 四角黄铜螺栓
      东 / 西 / 上 / 下（4 个可接面）  同正面普通面贴图（5 个可接面共用同一张普通面）
      背面（模型 south = 贴宿主）    原正面设计：中性钢框 + 石板灰面板 + 黄铜四向十字汇流臂 + 奶油汇流芯 + 四角端子点
  · 2026-12-26 修订（用户口径）：正背面贴图对调 —— 正面用普通面贴图，背面用原正面的黄铜四向十字汇流；
    FACING 契约、模型对 north/south 的引用、其他资源文件名均不变。
  · 模型 = 单个 16×16×16 整块（1 个 element）+ blockstate 水平 4 向 y 旋转（与现有端口同形）。
  · 物品模型 = parent 指向方块模型；掉落表照现有端口格式；lang 只做最小文本级键追加（不重排 / 不动旧键）。

写入（全部幂等；不碰 Java / 不构建 / 不动已有贴图模型和已有生成器）：
  src/main/resources/assets/unit_operations/textures/block/v4p_port_extender_<face>.png   （6 张）
  src/main/resources/assets/unit_operations/models/block/port_extender.json
  src/main/resources/assets/unit_operations/models/item/port_extender.json
  src/main/resources/assets/unit_operations/blockstates/port_extender.json
  src/main/resources/data/unit_operations/loot_table/blocks/port_extender.json
  src/main/resources/assets/unit_operations/lang/{zh_cn,en_us}.json   （只追加 2 键 / 份）
  预览/拓展接口-20261226/index.html + _views/*.png

跑法：python 工具/gen_port_extender_assets.py
"""
import base64
import hashlib
import io
import json
import math
import os
import sys

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

import numpy as np
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_parts_v2 as PV2          # noqa: E402  只借调色板 / 画格工具 / to_im
import machine_render as R             # noqa: E402  只借 3D 渲染（预览页）

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")
MODELDIR = os.path.join(ASSETS, "models", "block")
ITEMDIR = os.path.join(ASSETS, "models", "item")
BSD = os.path.join(ASSETS, "blockstates")
LANGDIR = os.path.join(ASSETS, "lang")
LOOTDIR = os.path.join(ROOT, "src", "main", "resources", "data",
                       "unit_operations", "loot_table", "blocks")

PREVIEW = os.path.join(ROOT, "预览", "拓展接口-20261226")
VIEWDIR = os.path.join(PREVIEW, "_views")

BLOCK_ID = "port_extender"
PREFIX = "v4p_%s_" % BLOCK_ID
FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
BG = (24, 26, 30)

# 宿主端口（贴靠对象；用于预览示意，不写进资源）
HOST_PORTS = [
    ("item_input_port", "物品输入口"),
    ("machine_fluid_port", "流体口"),
    ("machine_gas_port", "气体口"),
    ("machine_fe_port", "FE 电力口"),
]


# ═══════════════════════════════════════════════════════════════════════════
# 16×16 贴图（平面 B · 1970s 搪瓷 · 中性钢灰 / 黄铜）
# ═══════════════════════════════════════════════════════════════════════════
def _frame(panel, housing):
    """正面外框：与 gen_v4_ports_preview.front_frame 逐像素同形（面板 + 四角黄铜螺栓）。"""
    g = PV2.grid(housing["m"])
    PV2.bevel(g, housing)
    PV2.rect(g, 2, 2, 13, 13, panel["e"])
    PV2.rect(g, 3, 3, 12, 12, panel["m"])
    PV2.hline(g, 3, 3, 12, panel["l"])
    PV2.vline(g, 3, 3, 12, panel["l"])
    PV2.hline(g, 12, 3, 12, panel["d"])
    PV2.vline(g, 12, 3, 12, panel["d"])
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        g[y][x] = PV2.BRASS["l"]
    return g


def face_hub():
    """背面（模型 south = 贴宿主的安装面，原正面设计）：中性钢灰 + 黄铜汇流环 + 四向十字 + 奶油汇流芯。"""
    g = _frame(PV2.SDARK, PV2.STEEL)
    # 4..11 汇流口：内凹炭黑喉口 + 黄铜边框（上左亮 / 下右暗）
    PV2.rect(g, 4, 4, 11, 11, PV2.SDARK["e"])
    PV2.hline(g, 4, 4, 11, PV2.BRASS["l"])
    PV2.vline(g, 4, 4, 11, PV2.BRASS["l"])
    PV2.hline(g, 11, 4, 11, PV2.BRASS["d"])
    PV2.vline(g, 11, 5, 11, PV2.BRASS["d"])
    g[4][4] = PV2.BRASS["h"]
    g[11][11] = PV2.BRASS["e"]
    # 四角小端子点（中性钢）
    for (x, y) in ((5, 5), (10, 5), (5, 10), (10, 10)):
        g[y][x] = PV2.STEEL["l"]
    # 四向十字汇流臂（伸到港环四边）：横 y7..8 / 纵 x7..8
    PV2.hline(g, 7, 5, 10, PV2.BRASS["h"])
    PV2.hline(g, 8, 5, 10, PV2.BRASS["m"])
    PV2.vline(g, 7, 5, 10, PV2.BRASS["h"])
    PV2.vline(g, 8, 5, 10, PV2.BRASS["m"])
    # 中心 2×2 轮毂：奶油搪瓷亮点 = 汇流点
    PV2.rect(g, 7, 7, 8, 8, PV2.CREAM["l"])
    g[8][8] = PV2.CREAM["m"]
    return g


def face_socket():
    """普通面（正面 + 东 / 西 / 上 / 下 共 5 个可接面共用）：中性钢壳 + 居中黄铜插座环 + 深喉口 + 黄铜触点芯 + 四角螺栓。"""
    g = PV2.grid(PV2.STEEL["m"])
    PV2.bevel(g, PV2.STEEL)
    # 黄铜插座环（外 4..11 / 内 6..9，2px 厚环）
    PV2.rect(g, 4, 4, 11, 11, PV2.BRASS["m"])
    PV2.hline(g, 4, 4, 11, PV2.BRASS["h"])
    PV2.vline(g, 4, 4, 11, PV2.BRASS["h"])
    PV2.hline(g, 11, 4, 11, PV2.BRASS["d"])
    PV2.vline(g, 11, 4, 11, PV2.BRASS["d"])
    g[4][4] = PV2.BRASS["h"]
    g[11][11] = PV2.BRASS["e"]
    # 深喉口 6..9（4×4 炭黑）
    PV2.rect(g, 6, 6, 9, 9, PV2.SDARK["e"])
    PV2.hline(g, 6, 6, 9, PV2.SDARK["d"])
    PV2.vline(g, 6, 6, 9, PV2.SDARK["d"])
    # 中心 2×2 钢芯触点（上左亮 / 下右暗）
    PV2.rect(g, 7, 7, 8, 8, PV2.BRASS["m"])
    g[7][7] = PV2.BRASS["h"]
    g[8][8] = PV2.BRASS["d"]
    # 四角黄铜螺栓
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        g[y][x] = PV2.BRASS["l"]
    return g


def build_grids():
    """正背面对调（2026-12-26）：north = 普通插座面（与东/西/上/下同图）；south = 原正面的四向十字汇流面。"""
    sock = face_socket()
    hub = face_hub()
    return {"north": sock, "south": hub, "east": sock, "west": sock,
            "up": sock, "down": sock}


# ═══════════════════════════════════════════════════════════════════════════
# 校验工具
# ═══════════════════════════════════════════════════════════════════════════
def hex_rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def grid_maxlum(g, label):
    assert len(g) == 16 and all(len(row) == 16 for row in g), "不是 16×16: %s" % label
    mx = 0
    for row in g:
        for c in row:
            assert isinstance(c, str) and len(c) == 7 and c[0] == "#", (label, c)
            mx = max(mx, max(hex_rgb(c)))
    assert mx <= MAXLUM, "%s 亮部 %d > %d" % (label, mx, MAXLUM)
    return mx


def png_check(path):
    assert os.path.exists(path), "缺贴图: " + path
    im = Image.open(path)
    assert im.size == (16, 16), (path, im.size)
    im = im.convert("RGB")
    mx = max(max(p) for p in im.getdata())
    assert mx <= MAXLUM, "%s 亮部 %d > %d" % (path, mx, MAXLUM)
    return mx


# ═══════════════════════════════════════════════════════════════════════════
# 模型 / blockstate / 物品模型 / 掉落表
# ═══════════════════════════════════════════════════════════════════════════
def build_model():
    texs = {"particle": "unit_operations:block/%snorth" % PREFIX}
    for face in FACES:
        texs[face] = "unit_operations:block/%s%s" % (PREFIX, face)
    faces = {face: {"uv": [0, 0, 16, 16], "texture": "#" + face} for face in FACES}
    return {
        "parent": "block/block",
        "textures": texs,
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
    }


def build_blockstate():
    return {
        "variants": {
            "facing=north": {"model": "unit_operations:block/%s" % BLOCK_ID, "y": 0},
            "facing=east": {"model": "unit_operations:block/%s" % BLOCK_ID, "y": 90},
            "facing=south": {"model": "unit_operations:block/%s" % BLOCK_ID, "y": 180},
            "facing=west": {"model": "unit_operations:block/%s" % BLOCK_ID, "y": 270},
        }
    }


def build_item_model():
    return {"parent": "unit_operations:block/%s" % BLOCK_ID}


def build_loot_table():
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "rolls": 1,
                "bonus_rolls": 0,
                "entries": [
                    {
                        "type": "minecraft:item",
                        "name": "unit_operations:%s" % BLOCK_ID,
                    }
                ],
                "conditions": [
                    {"condition": "minecraft:survives_explosion"}
                ],
            }
        ],
    }


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


# ═══════════════════════════════════════════════════════════════════════════
# lang：最小文本级键追加（不改 / 不重排旧键；并发安全重读）
# ═══════════════════════════════════════════════════════════════════════════
LANG_NEW = {
    "zh_cn.json": [
        ("block.unit_operations.port_extender", "拓展接口"),
        ("item.unit_operations.port_extender", "拓展接口"),
    ],
    "en_us.json": [
        ("block.unit_operations.port_extender", "Port Extender"),
        ("item.unit_operations.port_extender", "Port Extender"),
    ],
}


def _lang_key_present(text, key):
    """原文里是否已有该键（按 JSON 字符串字面量匹配；重复键也算已有）。"""
    return ('"%s":' % key) in text.replace(" :", ":")


def insert_lang_keys(path, pairs, retries=10):
    """只往 JSON 对象末尾追加缺失键；旧键一字节不动、不重排。返回本次新增的键。"""
    for _ in range(retries):
        raw = open(path, "rb").read()
        st = os.stat(path)
        text = raw.decode("utf-8")
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("lang 顶层不是对象: " + path)
        missing = [(k, v) for (k, v) in pairs if not _lang_key_present(text, k)]
        if not missing:
            return []
        stripped = text.rstrip()
        if not stripped.endswith("}"):
            raise ValueError("lang 结尾不是 }：" + path)
        body_end = stripped.rfind("}")
        head = stripped[:body_end].rstrip()
        lines = ["  %s: %s" % (json.dumps(k, ensure_ascii=False),
                               json.dumps(v, ensure_ascii=False))
                 for (k, v) in missing]
        if head.endswith("{"):
            new_text = head + "\n" + ",\n".join(lines) + "\n}\n"
        else:
            new_text = head + ",\n" + ",\n".join(lines) + "\n}\n"
        # 校验：旧键值逐条不变 + 新键可读 + JSON 合法
        new_data = json.loads(new_text)
        for k, v in data.items():
            assert k in new_data and new_data[k] == v, "lang 旧键被破坏: " + k
        for k, v in missing:
            assert new_data.get(k) == v, "lang 新键未生效: " + k
        assert new_text.startswith(stripped[:min(len(stripped), 200)])
        # 写前再读一次：文件被别人改过就重来
        cur = open(path, "rb").read()
        st2 = os.stat(path)
        if cur != raw or st2.st_mtime_ns != st.st_mtime_ns:
            continue
        tmp = path + ".port_extender.tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)
        os.replace(tmp, path)
        return [k for k, _ in missing]
    raise RuntimeError("lang 被并发修改，重试耗尽：" + path)


# ═══════════════════════════════════════════════════════════════════════════
# 预览页（自包含 · base64 内嵌 · 风格同第四代端口预览）
# ═══════════════════════════════════════════════════════════════════════════
def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _tight_frame(im, W, bg=BG, margin=0.9):
    arr = np.asarray(im.convert("RGB"), dtype=np.int16)
    mask = np.abs(arr - np.array(bg, dtype=np.int16)).max(axis=2) > 4
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return im.resize((int(W), int(W)), Image.LANCZOS)
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    crop = im.crop((x0, y0, x1, y1))
    w, h = crop.size
    side = max(1, int(math.ceil(max(w, h) / margin)))
    canvas = Image.new("RGB", (side, side), bg)
    canvas.paste(crop, ((side - w) // 2, (side - h) // 2))
    return canvas.resize((int(W), int(W)), Image.LANCZOS)


def render_scene(cubes, az=315.0, el=28.0, W=420, bg=BG, margin=0.9, ss=2):
    """cubes: [((x0,y0,z0), (x1,y1,z1), {face: PIL.Image})] → 正交 z-buffer 渲染。"""
    texs, idx, tris = [], {}, []

    def ti(im):
        k = id(im)
        if k not in idx:
            idx[k] = len(texs)
            texs.append(R.to_tex(im))
        return idx[k]

    for (frm, to, fac) in cubes:
        for face in FACES:
            im = fac[face]
            pts = R._corners(frm, to, face)
            uvc = R._uv_corners((0, 0, 16, 16), 0)
            sh = R.SHADE[face]
            t = ti(im)
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [pts[a], pts[b], pts[c]],
                             "uv": [uvc[a], uvc[b], uvc[c]], "shade": sh, "tex": t})
    pts = [p for t in tris for p in t["p"]]
    mn = [min(p[k] for p in pts) for k in range(3)]
    mx = [max(p[k] for p in pts) for k in range(3)]
    center = tuple((mn[k] + mx[k]) * 0.5 for k in range(3))
    fit = (mn[0], mn[1], mn[2], mx[0], mx[1], mx[2])
    im = R.render(texs, tris, W=int(W * 1.8), ss=ss, az=az, el=el, bg=bg,
                  center=center, fit=fit, margin=0.95)
    return _tight_frame(im, W, bg=bg, margin=margin)


def _load_faces(prefix, fallback=(120, 110, 96)):
    """从 textures/block 读六面（<prefix><face>.png）。缺图用 fallback 纯色占位。"""
    out = {}
    for face in FACES:
        p = os.path.join(TEXDIR, "%s%s.png" % (prefix, face))
        if os.path.exists(p):
            out[face] = Image.open(p).convert("RGB")
        else:
            out[face] = Image.new("RGB", (16, 16), fallback)
    return out


def _ext_icon(im, bg=BG):
    """物品栏图标用：紧裁后补成 32×32（像素风，不进资源，只做预览）。"""
    arr = np.asarray(im.convert("RGB"), dtype=np.int16)
    mask = np.abs(arr - np.array(bg, dtype=np.int16)).max(axis=2) > 4
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return im
    crop = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    side = max(crop.size)
    canvas = Image.new("RGB", (side, side), bg)
    canvas.paste(crop, ((side - crop.width) // 2, (side - crop.height) // 2))
    return canvas.resize((32, 32), Image.LANCZOS)


def _pipe_face():
    """示意用中性管段贴图（只用于预览，不进资源）。"""
    g = PV2.grid(PV2.STEEL["m"])
    PV2.bevel(g, PV2.STEEL)
    PV2.hline(g, 7, 1, 14, PV2.BRASS["m"])
    PV2.hline(g, 8, 1, 14, PV2.BRASS["d"])
    g[7][1] = g[7][2] = PV2.BRASS["l"]
    g[8][13] = g[8][14] = PV2.BRASS["d"]
    return PV2.to_im(g)


def build_preview():
    os.makedirs(VIEWDIR, exist_ok=True)
    ext = _load_faces(PREFIX)
    ext_model = build_model()
    # 3D 视图
    standalone = [((0, 0, 0), (16, 16, 16), ext)]
    v_front = render_scene(standalone, az=315.0, el=28.0, W=440)
    v_back = render_scene(standalone, az=135.0, el=28.0, W=440)
    v_front.save(os.path.join(VIEWDIR, "port_extender_front.png"))
    v_back.save(os.path.join(VIEWDIR, "port_extender_back.png"))

    # 五面出管示意：北 / 东 / 西 / 上 / 下 各接一根中性管段；南（背面）不接
    pipe = _pipe_face()
    pfaces = {f: pipe for f in FACES}
    stub_cubes = [
        ((5, 5, -7), (11, 11, 0), pfaces),    # 北（正面）
        ((16, 5, 5), (23, 11, 11), pfaces),   # 东
        ((-7, 5, 5), (0, 11, 11), pfaces),    # 西
        ((5, 16, 5), (11, 23, 11), pfaces),   # 上
        ((5, -7, 5), (11, 0, 11), pfaces),    # 下
        ((0, 0, 0), (16, 16, 16), ext),
    ]
    v_five = render_scene(stub_cubes, az=320.0, el=30.0, W=560)
    v_five.save(os.path.join(VIEWDIR, "port_extender_five_faces.png"))

    # 「端口 → 拓展接口」贴合示意（4 类宿主）
    pair_renders = []
    for (hid, zh) in HOST_PORTS:
        hf = _load_faces("v4p_%s_" % hid)
        cubes = [
            ((0, 0, 0), (16, 16, 16), hf),        # 宿主端口
            ((0, 0, -16), (16, 16, 0), ext),      # 拓展接口（贴在宿主朝外的北面）
        ]
        im = render_scene(cubes, az=300.0, el=28.0, W=420)
        im.save(os.path.join(VIEWDIR, "pair_%s.png" % hid))
        pair_renders.append((hid, zh, im))

    # 六面贴图放大 8×
    tex_tiles = []
    for face, label in (("north", "正面 north · 朝外主面（普通面 · 黄铜插座）"),
                        ("east", "东 east · 可接面（普通面 · 黄铜插座）"),
                        ("south", "背面 south · 贴宿主安装面（黄铜四向十字汇流）"),
                        ("west", "西 west · 可接面（普通面 · 黄铜插座）"),
                        ("up", "上 up · 可接面（普通面 · 黄铜插座）"),
                        ("down", "下 down · 可接面（普通面 · 黄铜插座）")):
        big = ext[face].resize((128, 128), Image.NEAREST)
        tex_tiles.append((face, label, b64(big)))

    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
.tex{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}
.tex .t{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.tex .t img{width:100%;max-width:160px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px}
.tex .lab{font-size:11px;color:var(--dim);margin-top:5px;font-family:Consolas,monospace}
.tex .lab b{display:block;color:var(--tx);font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:12px;margin-bottom:2px}
.views{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}
.v{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px}
.v img{width:100%;display:block;border-radius:8px;background:#181b20}
.v .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.pairs{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}
.pair{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px}
.pair img{width:100%;display:block;border-radius:8px;background:#181b20}
.pair .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.pair .lab b{color:var(--tx);font-size:13px}
.flow{display:flex;align-items:stretch;gap:0;flex-wrap:wrap;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px;justify-content:center}
.flow .box{border:1px solid var(--line);border-radius:8px;padding:10px 14px;background:var(--panel2);text-align:center;min-width:150px}
.flow .box b{display:block;font-size:14px}
.flow .box span{font-size:11px;color:var(--dim)}
.flow .arr{display:flex;align-items:center;padding:0 10px;color:var(--acc);font-weight:700;font-size:18px}
table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{border-bottom:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top;font-size:12.5px}
th{background:var(--panel2);color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.dim{color:var(--dim);font-size:12px}
@media(max-width:760px){.tex{grid-template-columns:repeat(3,1fr)}}
"""

    def img_tag(im, alt):
        return "<img alt='%s' src='data:image/png;base64,%s'>" % (alt, b64(im))

    tiles_html = "".join(
        "<div class='t'><img alt='%s' src='data:image/png;base64,%s'>"
        "<div class='lab'><b>%s</b><code>v4p_port_extender_%s.png</code></div></div>"
        % (face, data, label, face) for (face, label, data) in tex_tiles)

    pairs_html = "".join(
        "<div class='pair'>%s<div class='lab'><b>%s</b> · <code>%s</code> → 拓展接口（<code>port_extender</code>）</div>"
        "<div class='dim'>拓展接口背面贴住端口朝外面，正面与其余 4 面都可接管；能力沿用宿主端口。</div></div>"
        % (img_tag(im, hid), zh, hid) for (hid, zh, im) in pair_renders)

    out = [
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>工法 · 第四代 · 拓展接口（Port Extender）资产预览</title><style>%s</style></head><body>" % css,
        "<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 拓展接口（Port Extender）</h1>"
        "<div class='sub'>2026-12-26 · 统一「拓展接口」方块 · 方块 id <code>port_extender</code> · "
        "中文「拓展接口」/ 英文「Port Extender」· B · 1970s 搪瓷平面风格 · 只读预览（未改 Java / 未构建）</div></div></header>",
        "<div class='wrap'>",
        "<h2>一、设计口径</h2><div class='principles'>"
        "<div class='pr'><b>中性、通用</b>：中性钢灰搪瓷 + 黄铜压边 + 四向 / 十字汇流标记；"
        "刻意不用蓝（FE）/ 铜蓝（流体）/ 黄绿（气体）/ 琥珀闪电等专用口配色，一眼是「接口 / 汇流」而不是某一种专用口。</div>"
        "<div class='pr'><b>六面各有语义</b>：正面（north，朝外主面）与东 / 西 / 上 / 下 = 同一套普通面（居中黄铜插座 + 黄铜触点芯，5 个可接面）；"
        "背面（south，贴宿主的那一面）= 钢框 + 石板灰面板 + 黄铜四向十字汇流臂（汇流安装面，这一面不接管）。合计除背面外 5 面可接管道 / 漏斗。</div>"
        "<div class='pr'><b>拼得进现有端口</b>：16×16 手绘、不拉伸、无随机噪点、亮部 ≤ 238；"
        "整块 16³ 单 element 模型，blockstate 与现有端口一样用水平 4 向 <code>facing</code> + y 旋转（0/90/180/270）。</div>"
        "<div class='pr'><b>属性跟宿主走</b>：贴物品进 / 出口 → 转物品能力；贴流体口 → 转流体；贴气体口 → 转气体；贴 FE 口 → 转 FE。"
        "贴到别的拓展接口时可级联（背面顺链解析）；宿主未成型 / 不是端口 → 不给能力。</div>"
        "</div>",
        "<h2>二、六面贴图（16×16，放大 8×）</h2><div class='tex'>%s</div>" % tiles_html,
        "<h2>三、3D 视图</h2><div class='views'>"
        "<div class='v'><div class='lab'>正面视角（az 315° / el 28°）：正面普通面（黄铜插座）+ 右侧普通面</div>%s</div>"
        "<div class='v'><div class='lab'>背面视角（az 135° / el 28°）：贴宿主的汇流安装面（黄铜四向十字）</div>%s</div>"
        "<div class='v'><div class='lab'>五面出管示意：北 / 东 / 西 / 上 / 下 可接，背面（南）不接（管段仅示意）</div>%s</div>"
        "</div>" % (img_tag(v_front, "standalone front"), img_tag(v_back, "standalone back"),
                    img_tag(v_five, "five faces")),
        "<h2>四、贴合示意：端口 → 拓展接口</h2>"
        "<div class='flow'>"
        "<div class='box'><b>宿主端口</b><span>物品 / 流体 / 气体 / FE 口</span></div>"
        "<div class='arr'>→</div>"
        "<div class='box'><b>拓展接口 · 背面</b><span>贴在端口朝外面（同朝向）</span></div>"
        "<div class='arr'>→</div>"
        "<div class='box'><b>拓展接口 · 其余 5 面</b><span>正面 + 东 / 西 / 上 / 下 出管</span></div>"
        "<div class='arr'>→</div>"
        "<div class='box'><b>能力 = 宿主的能力</b><span>可再贴拓展接口级联</span></div>"
        "</div>"
        "<p class='dim'>下面 4 组渲染：既有端口贴图（v4p_&lt;端口&gt;_&lt;face&gt;.png，只读）在北面与拓展接口相接，"
        "拓展接口与宿主同朝向（facing=north）。</p>"
        "<div class='pairs'>%s</div>" % pairs_html,
        "<h2>五、行为与命名</h2><table>"
        "<tr><th>项</th><th>口径</th></tr>"
        "<tr><td>方块 id</td><td><code>port_extender</code>（中文 拓展接口 / 英文 Port Extender）</td></tr>"
        "<tr><td>属性</td><td>仅水平四向 <code>FACING</code>（north / east / south / west），无其它属性；默认 north</td></tr>"
        "<tr><td>放置</td><td>贴在端口朝外的面上；<code>FACING</code> 与所贴端口同朝向（点击面 / 下落面水平方向优先）</td></tr>"
        "<tr><td>宿主</td><td><code>pos.relative(FACING.getOpposite())</code> 那一格；必须是相同时钟朝向的端口方块</td></tr>"
        "<tr><td>暴露面</td><td>除背面（<code>FACING.getOpposite()</code>）以外的 5 面</td></tr>"
        "<tr><td>能力</td><td>沿用宿主端口的能力类型（物品 / 流体 / 气体 / FE）；宿主未成型或不是端口 ⇒ null</td></tr>"
        "<tr><td>级联</td><td>背面是另一个 <code>port_extender</code>（同朝向）时顺链解析，直到端口；防环</td></tr>"
        "<tr><td>创造栏</td><td>「工法：机器构造」（<code>itemGroup.unit_operations.machine_construction</code>）</td></tr>"
        "</table>",
        "<h2>六、本次生成的文件</h2><table>"
        "<tr><th>类别</th><th>路径</th></tr>"
        "<tr><td>贴图 ×6</td><td><code>src/main/resources/assets/unit_operations/textures/block/v4p_port_extender_{north,south,east,west,up,down}.png</code></td></tr>"
        "<tr><td>方块模型</td><td><code>src/main/resources/assets/unit_operations/models/block/port_extender.json</code></td></tr>"
        "<tr><td>物品模型</td><td><code>src/main/resources/assets/unit_operations/models/item/port_extender.json</code></td></tr>"
        "<tr><td>blockstate</td><td><code>src/main/resources/assets/unit_operations/blockstates/port_extender.json</code></td></tr>"
        "<tr><td>掉落表</td><td><code>src/main/resources/data/unit_operations/loot_table/blocks/port_extender.json</code></td></tr>"
        "<tr><td>lang</td><td><code>zh_cn.json</code> / <code>en_us.json</code> 各追加 <code>block.*</code> 与 <code>item.*</code> 两键（旧键零改动）</td></tr>"
        "<tr><td>契约</td><td><code>预览/拓展接口-20261226/_plan.md</code></td></tr>"
        "</table>",
        "</div></body></html>",
    ]
    html = "\n".join(out)
    path = os.path.join(PREVIEW, "index.html")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return path, html, ext_model


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    os.makedirs(TEXDIR, exist_ok=True)
    os.makedirs(MODELDIR, exist_ok=True)
    os.makedirs(ITEMDIR, exist_ok=True)
    os.makedirs(BSD, exist_ok=True)
    os.makedirs(LOOTDIR, exist_ok=True)

    # 1) 贴图
    grids = build_grids()
    assert set(grids) == set(FACES)
    maxlums = {}
    written_tex = []
    for face in FACES:
        g = grids[face]
        mx = grid_maxlum(g, "%s_%s" % (BLOCK_ID, face))
        fn = "%s%s.png" % (PREFIX, face)
        path = os.path.join(TEXDIR, fn)
        PV2.to_im(g).save(path, format="PNG")
        assert png_check(path) == mx
        written_tex.append(fn)
        maxlums[fn] = mx

    # 2) 模型 / 物品模型 / blockstate / 掉落表
    model = build_model()
    write_json(os.path.join(MODELDIR, BLOCK_ID + ".json"), model)
    write_json(os.path.join(ITEMDIR, BLOCK_ID + ".json"), build_item_model())
    write_json(os.path.join(BSD, BLOCK_ID + ".json"), build_blockstate())
    write_json(os.path.join(LOOTDIR, BLOCK_ID + ".json"), build_loot_table())

    # 3) 校验模型引用
    assert model["parent"] == "block/block"
    assert len(model["elements"]) == 1
    el = model["elements"][0]
    assert el["from"] == [0, 0, 0] and el["to"] == [16, 16, 16]
    for face in FACES:
        ref = model["textures"][face]
        assert ref == "unit_operations:block/%s%s" % (PREFIX, face), ref
        assert el["faces"][face] == {"uv": [0, 0, 16, 16], "texture": "#" + face}
        assert os.path.exists(os.path.join(TEXDIR, ref.split("/")[-1] + ".png"))

    # 4) lang 最小追加
    added_lang = {}
    for fn, pairs in LANG_NEW.items():
        added_lang[fn] = insert_lang_keys(os.path.join(LANGDIR, fn), pairs)

    # 5) 预览页
    html_path, html, _ = build_preview()

    # 6) 清单摘要
    manifest = hashlib.sha256()
    files = ([os.path.join(TEXDIR, fn) for fn in sorted(written_tex)]
             + [os.path.join(MODELDIR, BLOCK_ID + ".json"),
                os.path.join(ITEMDIR, BLOCK_ID + ".json"),
                os.path.join(BSD, BLOCK_ID + ".json"),
                os.path.join(LOOTDIR, BLOCK_ID + ".json")])
    for p in files:
        with open(p, "rb") as f:
            manifest.update(os.path.basename(p).encode("utf-8") + b"\0" + f.read())

    print("port_extender assets:")
    print("  max lum (all textures <= %d): %d" % (MAXLUM, max(maxlums.values())))
    print("textures (%d):" % len(written_tex))
    for fn in sorted(written_tex):
        print("  src/main/resources/assets/unit_operations/textures/block/" + fn)
    print("models/block/%s.json (1 element 0..16, 6 faces)" % BLOCK_ID)
    print("models/item/%s.json (parent -> block/%s)" % (BLOCK_ID, BLOCK_ID))
    print("blockstates/%s.json (facing north/east/south/west, y 0/90/180/270)" % BLOCK_ID)
    print("loot_table/blocks/%s.json" % BLOCK_ID)
    for fn, keys in added_lang.items():
        print("lang %s added: %s" % (fn, ", ".join(keys) if keys else "(already present)"))
    print("preview:", html_path, "(%d bytes)" % len(html.encode("utf-8")))
    print("manifest sha256:", manifest.hexdigest())


if __name__ == "__main__":
    main()
