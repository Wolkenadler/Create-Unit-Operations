#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_blocks_assets.py —— 第四代「B · 1970s 搪瓷」31 个通用件方块 · 实装资产（2026-12-31 删除 8 个旧 v4_head_* 头）
                                + 统一中控台模型覆盖（只换资源，不改 Java）。

口径（与 预览/第四代-机器-20261224 定稿完全一致，不重新设计）：
  · 31 个方块 id 逐字定稿（见 V4_BLOCKS；顺序 = 创造栏 ALL_ITEMS 顺序；2026-12-31 删除 8 个旧 v4_head_* 头）。
  · 贴图 = 工具/v4_textures_v5.py（v5 唯一真值：有序周期纹 + 多块无缝；2026-12-26 起替换旧 PV2/BASE_FACES）：
      pid 无饰面          → v4_<pid>
      饰面 == FIN_BASE    → v4_<pid>（基色）
      其它饰面            → v4_<pid>_<finish>
    每个方块 6 张 16×16：textures/block/<blockid>_<face>.png
    （face = north/south/east/west/up/down；可连纹面的基础贴图 == 该面 face(..., mask=0)；
     亮部逐通道 ≤238、每面 ≤7 色、无孤立像素、跨块连续）。
  · 模型：models/block/<blockid>.json —— parent block/block，particle + 六面，
    单个 element 0..16，六面 uv [0,0,16,16]（与 v4p_ 端口整块模型同格式）。
  · blockstate：blockstates/<blockid>.json —— 普通件只有空键 ""，无 facing 无 palette；
    v4_screen 例外（2026-12-28）：V4ScreenBlock 带水平四向 facing，4 个变体
    facing=north/east/south/west → 同一份现有模型 + y 0/90/180/270（不新增贴图/模型）。
  · 物品模型：models/item/<blockid>.json —— parent = 对应方块模型。
  · 掉落表：data/unit_operations/loot_table/blocks/<blockid>.json —— 掉落自身。
  × 语言键：本脚本不写 lang（用 Read/Edit 手工补行，保持原文件格式）；末尾只做只读校验。

统一中控台覆盖（只换资源，不改 Java；2026-12-30 R2 clean-only 状态）：
  · 贴图 textures/block/v4_console_{front,side,top,back,bottom}.png
    （来自 工具/gen_v4_console_preview.py 的 face_front/face_side/face_top/face_back/face_bottom；
     仍由本脚本写出，供旧预览等只读使用）。
  · 覆盖 3 份既有共享模型为同一统一中控台整块模型（六面 cube 0..16）：
      models/block/machine_console_neutral.json / machine_console_clean.json / machine_console_steel.json
      （2026-12-30 R2 clean-only 起，这 3 份仅作历史资产保留，不再被 per-machine 中控台或两池终端引用；
       旧 chemistry_pool / electrolysis_pool 方块已删除，不再生成其模型。）
    🔴 实机朝向：north = 正面 front，south = 背面 back，east/west = 侧面 side，up = 顶面 top，
       down = 底面 bottom（和旧 machine_console_clean.json 一致：north=front）。
       （预览里 cube() 的 south=front 只是预览相机方向，不能照搬。）
    · 两池终端模型 models/block/chemistry_pool_terminal.json / electrolysis_pool_terminal.json
      已由 工具/gen_console_terminal_assets.py clean-only 唯一写出（贴图 = console_term/<mid>_clean_*）；
      本脚本**不写、不覆盖**它们，只在 validate_all 中守卫其引用不是 v4_console_*（避免双写回退）。
    · 46 台 per-machine 中控台 blockstate 已改指各自 machine_console_<mid>_clean.json（不属本脚本）。
    · 不改任何 machine_console_* 的 blockstate、不改任何 console facade / 物品模型。

幂等：先内存里构建全部字节（构建两次比对 → 断言确定性），有变化才写盘；
写完重新读盘跑全部断言（31×6=186 贴图 16×16 且 ≤238；模型/blockstate/item/loot 合法；
两池终端模型引用 console_term/<mid>_clean_* 且无 v4_console 引用；lang zh/en 31 个 block 键齐全）。
连续跑两次，内容与 manifest 一致。

跑法：python 工具/gen_v4_blocks_assets.py
"""
import hashlib
import io
import json
import os
import sys

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import v4_textures_v5 as V5             # noqa: E402  （v5 贴图唯一真值：有序周期纹 + 跨块无缝）
import gen_v4_console_preview as CVP    # noqa: E402
import gen_v4_machines_preview as M     # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")
BLOCK_MODELDIR = os.path.join(ASSETS, "models", "block")
ITEM_MODELDIR = os.path.join(ASSETS, "models", "item")
BLOCKSTATEDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
LANGDIR = os.path.join(ASSETS, "lang")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
EXPECTED_TEX_COUNT = 31 * 6   # 186

# ── 水平四向朝向件（仅 v4_screen；见 V4ScreenBlock）────────────────────────
# 旧单变体模型把 CRT 画在 north/south 面 → facing=north(y=0)/south(y=180) 视觉相同，
# east(90)/west(270) 把屏面转到东西面（旋转同一份既有模型，不新增贴图/模型）。
FACING_IDS = {"v4_screen"}
FACING_NAMES = ("north", "east", "south", "west")
FACING_Y = {"north": 0, "east": 90, "south": 180, "west": 270}

# ── 31 个 v4 方块 id（已定稿，逐字一致；顺序 = 创造栏 ALL_ITEMS 顺序；2026-12-31 删除 8 个旧 v4_head_* 头）──
# (block id, 通用件 pid, 饰面 finish；finish=None 表示基色/无饰面)
V4_BLOCKS = [
    ("v4_beam", "beam", None),
    ("v4_busbar", "busbar", None),
    ("v4_cabinet", "cabinet", None),
    ("v4_cabinet_brick", "cabinet", "brick"),
    ("v4_cabinet_steel", "cabinet", "steel"),
    ("v4_conveyor", "conveyor", None),
    ("v4_crucible", "crucible", None),
    ("v4_electrode", "electrode", None),
    ("v4_grille", "grille", None),
    ("v4_hotplate", "hotplate", None),
    ("v4_platter", "platter", None),
    ("v4_plinth", "plinth", None),
    ("v4_plinth_brick", "plinth", "brick"),
    ("v4_plinth_graphite", "plinth", "graphite"),
    ("v4_plinth_olive", "plinth", "olive"),
    ("v4_plinth_steel", "plinth", "steel"),
    ("v4_post", "post", None),
    ("v4_press_head", "press_head", None),
    ("v4_roof_brick", "roof", "brick"),
    ("v4_roof_graphite", "roof", "graphite"),
    ("v4_roof_olive", "roof", "olive"),
    ("v4_screen", "screen", None),
    ("v4_shell", "shell", None),
    ("v4_shell_brick", "shell", "brick"),
    ("v4_shell_graphite", "shell", "graphite"),
    ("v4_stage", "stage", None),
    ("v4_tank", "tank", None),
    ("v4_vent", "vent", None),
    ("v4_win_amber", "win_amber", None),
    ("v4_win_blue", "win_blue", None),
    ("v4_win_quartz", "win_quartz", None),
]

# 26 个可连纹方块（有任一面 ∈ V5.CONN_FACES）：它们的 blockstate 由 gen_v4_conn_assets.py 写 64 变体，
# 本脚本不写（避免覆盖后又还原、无谓改动 mtime）。
CONNECTED_IDS = [bid for (bid, pid, _fin) in V4_BLOCKS
                 if any((pid, f) in V5.CONN_FACES for f in FACES)]
assert len(CONNECTED_IDS) == 26, len(CONNECTED_IDS)

# 统一中控台：被覆盖的 3 份既有共享模型（历史资产保留；旧 chemistry_pool / electrolysis_pool 方块已删除）
CONSOLE_MODEL_OVERRIDES = [
    "machine_console_neutral",
    "machine_console_clean",
    "machine_console_steel",
]
# 语义名 → 中控台模型面（实机 north = 正面）
CONSOLE_SURFACES = (
    ("front", "north"),
    ("back", "south"),
    ("side", "east"),
    ("top", "up"),
    ("bottom", "down"),
)
# 两池终端模型（clean-only）：2026-12-30 起由 工具/gen_console_terminal_assets.py 唯一写出
# （贴图 = console_term/<mid>_clean_<face>）；本脚本只负责 v4 通用件 + v4_console_* + 3 份共享旧模型，
# **不得**写 / 覆盖这两份池终端模型（否则会把贴图回退成 v4_console_*）。validate_all 守卫其引用。
POOL_TERMINAL_IDS = ("chemistry_pool_terminal", "electrolysis_pool_terminal")
POOL_TERMINAL_FACES = (
    ("particle", "front"),
    ("north", "front"),
    ("south", "back"),
    ("east", "side"),
    ("west", "side"),
    ("up", "top"),
    ("down", "bottom"),
)


# ── 颜色 / 图像工具 ─────────────────────────────────────────────────────────
def hexc238(c):
    """#rrggbb → (r,g,b)，逐通道夹到 238（亮部上限；只影响 239..255 的极少数像素）。"""
    assert isinstance(c, str) and len(c) == 7 and c[0] == "#", c
    return tuple(min(MAXLUM, int(c[i:i + 2], 16)) for i in (1, 3, 5))


def grid_check(g, label):
    assert isinstance(g, list) and len(g) == 16 and all(len(r) == 16 for r in g), \
        "不是 16×16 网格: %s" % label
    for row in g:
        for c in row:
            assert isinstance(c, str) and len(c) == 7 and c[0] == "#", (label, c)


def to_im(g, label="?"):
    """16×16 网格 → PIL RGB 图（逐通道夹 238）。"""
    grid_check(g, label)
    im = Image.new("RGB", (16, 16), (0, 0, 0))
    for y in range(16):
        for x in range(16):
            im.putpixel((x, y), hexc238(g[y][x]))
    return im


def im_max(im):
    im = im.convert("RGB")
    return max(hi for (_lo, hi) in (im.getchannel(c).getextrema() for c in "RGB"))


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


# ── 贴图来源（v5 唯一真值：工具/v4_textures_v5.py）────────────────────────
def expected_block_name(pid, finish):
    """命名规则：无饰面 / 基色 → v4_<pid>；其它饰面 → v4_<pid>_<finish>。"""
    fb = M.FIN_BASE_PID.get(pid)
    if finish is not None and fb is not None:
        return "v4_%s_%s" % (pid, finish)
    return "v4_" + pid


def faces_for(pid, finish):
    """39 件 v5 贴图（唯一真值）：可连纹面的基础贴图 == 该面 face(..., mask=0)。"""
    return {f: V5.face(pid, finish, f, 0) for f in FACES}


def console_faces():
    """6 个模型面 → 预览 face_*()。实机 north = 正面 front（旧模型同口径）。"""
    return {
        "north": CVP.face_front(),
        "south": CVP.face_back(),
        "east": CVP.face_side(),
        "west": CVP.face_side(),
        "up": CVP.face_top(),
        "down": CVP.face_bottom(),
    }


# ── JSON 构造 ───────────────────────────────────────────────────────────────
def block_model(bid):
    texs = {"particle": "unit_operations:block/%s_north" % bid}
    for face in FACES:
        texs[face] = "unit_operations:block/%s_%s" % (bid, face)
    faces = {face: {"uv": [0, 0, 16, 16], "texture": "#" + face} for face in FACES}
    return {
        "parent": "block/block",
        "textures": texs,
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
    }


def blockstate(bid):
    if bid in FACING_IDS:
        return {"variants": {
            "facing=%s" % f: {"model": "unit_operations:block/%s" % bid, "y": FACING_Y[f]}
            for f in FACING_NAMES}}
    return {"variants": {"": {"model": "unit_operations:block/%s" % bid}}}


def item_model(bid):
    return {"parent": "unit_operations:block/%s" % bid}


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
                        "name": "unit_operations:%s" % bid,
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


def console_model():
    """统一中控台整块模型：north=front, south=back, east/west=side, up=top, down=bottom。"""
    texs = {
        "particle": "unit_operations:block/v4_console_front",
        "north": "unit_operations:block/v4_console_front",
        "south": "unit_operations:block/v4_console_back",
        "east": "unit_operations:block/v4_console_side",
        "west": "unit_operations:block/v4_console_side",
        "up": "unit_operations:block/v4_console_top",
        "down": "unit_operations:block/v4_console_bottom",
    }
    faces = {face: {"uv": [0, 0, 16, 16], "texture": "#" + face} for face in FACES}
    return {
        "parent": "block/block",
        "textures": texs,
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
    }


# ── 构建（纯内存；幂等的基础）──────────────────────────────────────────────
def build_all():
    """返回 {绝对路径: bytes}（不写盘）。同样的输入必得同样的字节。"""
    files = {}
    maxlums = {}

    # 0) 静态表自检
    ids = [b[0] for b in V4_BLOCKS]
    assert len(V4_BLOCKS) == 31, len(V4_BLOCKS)
    assert len(set(ids)) == 31, "31 个 id 有重复"
    assert ids == sorted(ids), "V4_BLOCKS 顺序应与定稿 id 列表（字母序）一致"
    for bid, pid, fin in V4_BLOCKS:
        assert pid in V5.ALL_PIDS, pid
        assert expected_block_name(pid, fin) == bid, (bid, pid, fin,
                                                       expected_block_name(pid, fin))
        if fin is not None:
            assert M.FIN_BASE_PID.get(pid) is not None, (bid, pid, fin)
            assert fin in V5.FINISHES, (bid, fin)
        faces = faces_for(pid, fin)
        assert set(faces) == set(FACES), (bid, set(faces))
        for face in FACES:
            label = "%s_%s" % (bid, face)
            V5.audit_grid(label, faces[face], V5.base_audit_kind(pid))   # 16×16 / ≤238；非 head 面另查 3–7 色 + 孤立像素 0
            im = to_im(faces[face], label)
            mx = im_max(im)
            assert mx <= MAXLUM, "%s 亮部 %d > %d" % (label, mx, MAXLUM)
            maxlums["%s_%s.png" % (bid, face)] = mx
            files[os.path.join(TEXDIR, "%s_%s.png" % (bid, face))] = png_bytes(im)
        files[os.path.join(BLOCK_MODELDIR, bid + ".json")] = json_bytes(block_model(bid))
        if bid not in CONNECTED_IDS:   # 连纹件 blockstate 归 gen_v4_conn_assets.py（64 变体）
            files[os.path.join(BLOCKSTATEDIR, bid + ".json")] = json_bytes(blockstate(bid))
        files[os.path.join(ITEM_MODELDIR, bid + ".json")] = json_bytes(item_model(bid))
        files[os.path.join(LOOTDIR, bid + ".json")] = json_bytes(loot_table(bid))

    # 1) 统一中控台 5 张贴图 + 3 份模型覆盖
    cfaces = console_faces()
    assert set(cfaces) == set(FACES), set(cfaces)
    for sem, face in CONSOLE_SURFACES:
        label = "v4_console_%s" % sem
        im = to_im(cfaces[face], label)
        mx = im_max(im)
        assert mx <= MAXLUM, "%s 亮部 %d > %d" % (label, mx, MAXLUM)
        maxlums[label + ".png"] = mx
        files[os.path.join(TEXDIR, "v4_console_%s.png" % sem)] = png_bytes(im)
    cmodel = json_bytes(console_model())
    for name in CONSOLE_MODEL_OVERRIDES:
        files[os.path.join(BLOCK_MODELDIR, name + ".json")] = cmodel
    # 两池终端模型已让渡给 gen_console_terminal_assets.py：本脚本的写出集合绝不能包含它们。
    for pid in POOL_TERMINAL_IDS:
        assert os.path.join(BLOCK_MODELDIR, pid + ".json") not in files, (
            "池终端模型 %s 由 gen_console_terminal_assets.py 唯一写出，本脚本不得覆盖" % pid)
        assert pid not in CONSOLE_MODEL_OVERRIDES, pid

    return files, maxlums


# ── 写盘后的全量只读校验 ───────────────────────────────────────────────────
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_tex(path):
    assert os.path.isfile(path), "缺贴图: " + path
    im = Image.open(path)
    assert im.size == (16, 16), (path, im.size)
    mx = im_max(im)
    assert mx <= MAXLUM, "%s 亮部 %d > %d" % (path, mx, MAXLUM)
    return mx


def validate_all():
    # 1) 31 × 6 贴图
    tex_n = 0
    for bid, _pid, _fin in V4_BLOCKS:
        for face in FACES:
            validate_tex(os.path.join(TEXDIR, "%s_%s.png" % (bid, face)))
            tex_n += 1
    assert tex_n == EXPECTED_TEX_COUNT, tex_n

    # 2) 31 模型 / blockstate / item / loot
    for bid, _pid, _fin in V4_BLOCKS:
        mpath = os.path.join(BLOCK_MODELDIR, bid + ".json")
        m = load_json(mpath)
        assert m.get("parent") in ("block/block", "minecraft:block/block"), (bid, m.get("parent"))
        assert len(m.get("elements", [])) == 1, bid
        el = m["elements"][0]
        assert el["from"] == [0, 0, 0] and el["to"] == [16, 16, 16], (bid, el)
        assert set(el["faces"]) == set(FACES), (bid, set(el["faces"]))
        texs = m["textures"]
        assert texs.get("particle") == "unit_operations:block/%s_north" % bid, bid
        for face in FACES:
            f = el["faces"][face]
            assert f.get("uv") == [0, 0, 16, 16], (bid, face, f)
            assert f.get("texture") == "#" + face, (bid, face, f)
            assert texs.get(face) == "unit_operations:block/%s_%s" % (bid, face), (bid, face)
            ref_png = texs[face].split("/")[-1] + ".png"
            assert os.path.isfile(os.path.join(TEXDIR, ref_png)), (bid, ref_png)

        bs = load_json(os.path.join(BLOCKSTATEDIR, bid + ".json"))
        assert list(bs.keys()) == ["variants"], (bid, list(bs.keys()))
        if bid in CONNECTED_IDS:
            # 26 个连纹件：blockstate 由 gen_v4_conn_assets.py 写 64 变体（本脚本不覆盖）
            assert len(bs["variants"]) in (1, 64), (bid, len(bs["variants"]))
            if len(bs["variants"]) == 1:
                assert list(bs["variants"].keys()) == [""], (bid, bs["variants"])
                assert bs["variants"][""] == {"model": "unit_operations:block/%s" % bid}, (bid, bs)
        elif bid in FACING_IDS:
            assert bs["variants"] == blockstate(bid)["variants"], (bid, bs)
        else:
            assert list(bs["variants"].keys()) == [""], (bid, bs["variants"])
            assert bs["variants"][""] == {"model": "unit_operations:block/%s" % bid}, (bid, bs)

        it = load_json(os.path.join(ITEM_MODELDIR, bid + ".json"))
        assert it == {"parent": "unit_operations:block/%s" % bid}, (bid, it)

        lt = load_json(os.path.join(LOOTDIR, bid + ".json"))
        assert lt.get("type") == "minecraft:block", bid
        ents = [e for p in lt.get("pools", []) for e in p.get("entries", [])]
        assert len(ents) == 1 and ents[0].get("type") == "minecraft:item", (bid, lt)
        assert ents[0].get("name") == "unit_operations:%s" % bid, (bid, ents[0])

    # 3) 统一中控台贴图 + 3 份覆盖模型
    for sem, _face in CONSOLE_SURFACES:
        validate_tex(os.path.join(TEXDIR, "v4_console_%s.png" % sem))
    cm = console_model()
    for name in CONSOLE_MODEL_OVERRIDES:
        path = os.path.join(BLOCK_MODELDIR, name + ".json")
        d = load_json(path)
        assert d == cm, "中控台模型覆盖不一致: %s" % path
        assert d["textures"]["north"] == "unit_operations:block/v4_console_front", name
        assert d["textures"]["south"] == "unit_operations:block/v4_console_back", name
        assert d["textures"]["east"] == d["textures"]["west"] == \
            "unit_operations:block/v4_console_side", name
        assert d["textures"]["up"] == "unit_operations:block/v4_console_top", name
        assert d["textures"]["down"] == "unit_operations:block/v4_console_bottom", name
        for face in FACES:
            assert d["elements"][0]["faces"][face]["texture"] == "#" + face, (name, face)
            ref = d["textures"][face].split("/")[-1] + ".png"
            validate_tex(os.path.join(TEXDIR, ref))

    # 4) 两池终端模型（2026-12-30 R2 clean-only）：唯一写出点 = gen_console_terminal_assets.py。
    #    本脚本不写、不覆盖；只断言它们引用各自 console_term/<mid>_clean_* 贴图且无 v4_console 引用，
    #    防止有人把两池终端模型改回 v4_console_* 或让本脚本再次接管（双真值）。
    for pid in POOL_TERMINAL_IDS:
        assert pid not in CONSOLE_MODEL_OVERRIDES, pid
        path = os.path.join(BLOCK_MODELDIR, pid + ".json")
        assert os.path.isfile(path), (
            "缺池终端模型（先跑 gen_console_terminal_assets.py）: " + path)
        d = load_json(path)
        assert len(d.get("elements", [])) == 1, pid
        el = d["elements"][0]
        assert el["from"] == [0, 0, 0] and el["to"] == [16, 16, 16], (pid, el)
        assert set(el["faces"]) == set(FACES), (pid, set(el["faces"]))
        texs = d["textures"]
        for key, face in POOL_TERMINAL_FACES:
            want = "unit_operations:block/console_term/%s_clean_%s" % (pid, face)
            assert texs.get(key) == want, (pid, key, texs.get(key), want)
        for face in FACES:
            f = el["faces"][face]
            assert f.get("uv") == [0, 0, 16, 16], (pid, face, f)
            assert f.get("texture") == "#" + face, (pid, face, f)
            ref = texs[face].split("block/", 1)[1] + ".png"
            assert ref.startswith("console_term/%s_clean_" % pid), (pid, face, ref)
            validate_tex(os.path.join(TEXDIR, ref))
        assert "v4_console" not in json.dumps(d), pid


def validate_lang():
    """只读校验：31 个 block.unit_operations.<id> 在两份 lang 里都存在且 JSON 合法。"""
    missing = []
    for fn in ("zh_cn.json", "en_us.json"):
        path = os.path.join(LANGDIR, fn)
        data = load_json(path)
        assert isinstance(data, dict), path
        for bid, _pid, _fin in V4_BLOCKS:
            k = "block.unit_operations." + bid
            if k not in data:
                missing.append((fn, k))
    assert not missing, "lang 缺键: %s" % missing


def main():
    for d in (TEXDIR, BLOCK_MODELDIR, ITEM_MODELDIR, BLOCKSTATEDIR, LOOTDIR):
        assert os.path.isdir(d), "缺目录: " + d

    # 0) v5 贴图源静态自检（v5 真值仍覆盖 39 pid；本脚本只落盘其中 31 个 v4 方块的 186 张基础面）+ 连纹面 × 16 mask（2208）
    #    （16×16 / ≤238 / 色数 ≤7 / 孤立像素 0 / 跨块连续 / 无竖线事件）
    V5.self_check()

    # 1) 构建两次 → 断言确定性（幂等的依据）
    files, maxlums = build_all()
    files2, _ = build_all()
    assert files == files2, "两次构建字节不一致（生成器不确定）"

    # 2) 写盘（只写内容不同的）
    written, unchanged = [], []
    for path in sorted(files):
        data = files[path]
        old = None
        if os.path.isfile(path):
            with open(path, "rb") as f:
                old = f.read()
        if old == data:
            unchanged.append(path)
            continue
        with open(path, "wb") as f:
            f.write(data)
        written.append(path)

    # 3) 重新读盘 → 全量校验
    validate_all()
    validate_lang()

    # 4) 读盘内容 manifest（幂等对照用）
    manifest = hashlib.sha256()
    for path in sorted(files):
        with open(path, "rb") as f:
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            manifest.update(rel.encode("utf-8") + b"\0" + f.read())

    n_tex = len([p for p in files if p.endswith(".png")])
    n_model = len([p for p in files if p.endswith(".json")
                   and os.path.dirname(p) == BLOCK_MODELDIR])
    n_bs = len(V4_BLOCKS)
    n_item = len(V4_BLOCKS)
    n_loot = len(V4_BLOCKS)
    print("v4 blocks assets (31 blocks):")
    print("  textures : %d  (31×6 = %d + console 5)" % (n_tex, EXPECTED_TEX_COUNT))
    print("  models   : %d  (31 cube models + %d console overrides)"
          % (n_model, len(CONSOLE_MODEL_OVERRIDES)))
    print("  blockstates: %d / item models: %d / loot tables: %d" % (n_bs, n_item, n_loot))
    print("  max lum (all textures <= %d): %d" % (MAXLUM, max(maxlums.values())))
    print("  written: %d files, unchanged: %d files" % (len(written), len(unchanged)))
    print("  manifest sha256:", manifest.hexdigest())
    print("  checked: 186 block textures 16x16 & <=238; 31 models/blockstates/items/loot; "
          "3 shared console overrides; 2 pool terminal models left to gen_console_terminal_assets.py "
          "(console_term clean refs, no v4_console); lang zh+en 31 keys")
    for p in sorted(files):
        if p.endswith(".png") and (os.path.basename(p).startswith("v4_console")
                                   or os.path.basename(p) == "v4_plinth_brick_north.png"):
            print("  sample:", os.path.relpath(p, ROOT))


if __name__ == "__main__":
    main()
