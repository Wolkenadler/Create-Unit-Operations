#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_conn_assets.py —— 第四代「B · 1970s 搪瓷」通用件 · **动态连纹（纹理合并）** 资产。

口径（2026-12-25 定案）：
  · 连纹不是 BakedModel / 自定义 loader，而是 Minecraft 原生的
    「6 个布尔方块属性 × 64 个 blockstate 变体」：
      cn / cs / ce / cw / cu / cd = 北/南/东/西/上/下 邻格是不是**同一个这个方块**
      （V4ConnectedBlock.getStateForPlacement / updateShape 维护；跨机器相邻同件也会合并）。
  · 可连纹方块 = 层图（M.LAYOUTS）里用到、且 (pid, 任意面) 在 M.CONN 里的 26 个 v4 方块
    （从 M.LAYOUTS 自动推导，断言集合与定稿 26 个一致）。
    其余 13 个（crucible / 8 功能头 / hotplate / platter / screen / stage / 等）不做连纹
    （其中 v4_screen 的水平四向 facing blockstate 由 gen_v4_blocks_assets.py 写，4 个变体）。
  · 贴图：工具/v4_textures_v5.py 的 face(pid, fin, face, mask)（v5 唯一真值：有序周期纹 + 跨块无缝）：
      mask 位 1=纹理上边(row0) 2=下边(row15) 4=左边(col0) 8=右边(col15)
      （v5 mask 契约 + 角规则；与 gen_v4_blocks_assets 的基础贴图单一来源：基础贴图 = mask 0）。
      每个可连纹方块、每个 (pid, face) ∈ CONN_FACES 的面、mask 0..15 →
      textures/block/v4c_<short>_<face>_m<NN>.png（short = block id 去掉 "v4_"）。
      共 138 面 × 16 = 2208 张；16×16 RGB，逐通道 clamp 到 ≤238（同 gen_v4_blocks_assets）。
  · 龙门横梁（v4_beam）六面统一（2026-12-31，用户「龙门横梁的贴图也修复成6个面相同的」）：
      V5.face("beam", ..., face, mask) 对 4 个连纹面 × 16 mask 全部返回同一张统一面（原 v4_beam_north，
      奶油拉丝 v5 / mask 0）；64 张 v4c_beam_* 与 gen_v4_blocks_assets 的 6 张 v4_beam_* 逐字节一致。
      beam 的「16 mask 互异」是唯一例外，build_all / validate_all 断言 70 张龙门横梁贴图 SHA-256 全同。
  · 模型：每个可连纹方块 64 个状态 → models/block/<blockid>_c<NN>.json（NN = code 00..63）。
      状态位：cn=bit1、cs=bit2、ce=bit4、cw=bit8、cu=bit16、cd=bit32。
      每个模型面取哪个 mask 由 M.FACE_DIRS 决定（世界方向 = 模型面；v4 方块无旋转）：
        north: 上=cu 下=cd 左=东(ce) 右=西(cw)
        south: 上=cu 下=cd 左=西(cw) 右=东(ce)
        east : 上=cu 下=cd 左=南(cs) 右=北(cn)
        west : 上=cu 下=cd 左=北(cn) 右=南(cs)
        up   : 上=北(cn) 下=南(cs) 左=西(cw) 右=东(ce)
        down : 上=南(cs) 下=北(cn) 左=西(cw) 右=东(ce)
      面 (pid, face) ∈ M.CONN → v4c_<short>_<face>_m<mask>；
      否则 → 现有基础贴图 <blockid>_<face>（gen_v4_blocks_assets.py 已产出，断言存在）。
      🔴 不动 models/block/<blockid>.json 基础模型（物品栏图标仍用它 = 孤立外观）。
  · blockstate：覆盖 26 个 blockstates/<blockid>.json → 64 个变体，键用字母序属性名：
      cd=<b>,ce=<b>,cn=<b>,cs=<b>,cu=<b>,cw=<b> → unit_operations:block/<blockid>_c<NN>
      （无 "" 兜底键；64 个键正好覆盖 6 布尔 × 64 态，不重叠）。
  · 幂等：内存构建两次比对 → 有变化才写盘；写完重新读盘全量断言；打印 manifest。

跑法：python 工具/gen_v4_conn_assets.py
"""
import hashlib
import os
import re
import sys

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_blocks_assets as B        # noqa: E402
import gen_v4_machines_preview as M     # noqa: E402
import v4_textures_v5 as V5             # noqa: E402  （v5 贴图唯一真值）

TEXDIR = B.TEXDIR
MODELDIR = B.BLOCK_MODELDIR
BLOCKSTATEDIR = B.BLOCKSTATEDIR
FACES = B.FACES
MAXLUM = B.MAXLUM

TEX_PREFIX = "v4c_"
EXPECTED_TEX_COUNT = 2208
EXPECTED_MODEL_COUNT = 26 * 64
EXPECTED_BLOCKSTATE_COUNT = 26
CONN_CODES = 64

# 状态位定义（与 V4ConnectedBlock 的六个 BooleanProperty 一一对应）
PROP_BIT = {"cn": 1, "cs": 2, "ce": 4, "cw": 8, "cu": 16, "cd": 32}
# 世界方向 → 属性名（FACE_DIRS 给的是世界坐标偏移）
DIR_TO_PROP = {
    (0, 1, 0): "cu",
    (0, -1, 0): "cd",
    (0, 0, -1): "cn",
    (0, 0, 1): "cs",
    (1, 0, 0): "ce",
    (-1, 0, 0): "cw",
}

# 定稿的 26 个可连纹方块（顺序 = gen_v4_blocks_assets.V4_BLOCKS 顺序）
EXPECTED_CONN_IDS = [
    "v4_beam",
    "v4_busbar",
    "v4_cabinet",
    "v4_cabinet_brick",
    "v4_cabinet_steel",
    "v4_conveyor",
    "v4_electrode",
    "v4_grille",
    "v4_plinth",
    "v4_plinth_brick",
    "v4_plinth_graphite",
    "v4_plinth_olive",
    "v4_plinth_steel",
    "v4_post",
    "v4_press_head",
    "v4_roof_brick",
    "v4_roof_graphite",
    "v4_roof_olive",
    "v4_shell",
    "v4_shell_brick",
    "v4_shell_graphite",
    "v4_tank",
    "v4_vent",
    "v4_win_amber",
    "v4_win_blue",
    "v4_win_quartz",
]


# ── 从预览层图推导可连纹集合 ────────────────────────────────────────────────
def derive_from_layouts():
    """扫 M.LAYOUTS 的全部 token，返回 {block_id: (pid, finish)}。

    命名规则与 gen_v4_blocks_assets.expected_block_name / 预览 ensure_model 一致：
      · 无饰面，或饰面 == FIN_BASE_PID（基色）→ v4_<pid>（如 sh:olive → v4_shell）
      · 其它饰面 → v4_<pid>_<finish>（如 pl:brick → v4_plinth_brick）
    """
    out = {}
    for _mid, text in M.LAYOUTS.items():
        for line in text.splitlines():
            if line.startswith("y="):
                continue
            for tok in line.split():
                if tok in (".", "K", "A") or tok in M.SPECIAL:
                    continue
                base, _, fin = tok.partition(":")
                if base not in M.TOK:
                    continue
                pid = M.TOK[base]
                fb = M.FIN_BASE_PID.get(pid)
                if fin and fb is not None and fin != fb:
                    bid = "v4_%s_%s" % (pid, fin)
                else:
                    bid = "v4_" + pid
                out.setdefault(bid, (pid, fin if fin else None))
    return out


def resolve_blocks():
    """返回按 V4_BLOCKS 顺序排列的 26 个 (block_id, pid, fin)。"""
    from_layouts = derive_from_layouts()
    derived = set()
    for bid, (pid, _fin) in from_layouts.items():
        if any((pid, f) in M.CONN for f in FACES):
            derived.add(bid)
    assert len(derived) == 26, "层图推导出的可连纹方块数 %d != 26: %s" % (
        len(derived), sorted(derived))
    assert derived == set(EXPECTED_CONN_IDS), (
        "层图推导集合与定稿 26 个不一致，差集: %s"
        % sorted(derived ^ set(EXPECTED_CONN_IDS)))

    blocks = []
    for (bid, pid, fin) in B.V4_BLOCKS:
        if bid in derived:
            # 层图里 v4_shell 写成 sh:olive（基色）；B.V4_BLOCKS 里 fin=None。
            # 两者应等价（见 assert_shell_olive_equiv）。
            lay = from_layouts.get(bid)
            assert lay is not None and lay[0] == pid, (bid, pid, lay)
            if fin is None and lay[1] is not None:
                assert lay[1] == M.FIN_BASE_PID.get(pid), (bid, lay, fin)
            elif fin is not None and lay[1] is not None:
                assert fin == lay[1], (bid, fin, lay)
            blocks.append((bid, pid, fin))
    assert [b[0] for b in blocks] == EXPECTED_CONN_IDS, [b[0] for b in blocks]
    return blocks


BLOCKS = resolve_blocks()

# 连纹面集合一致性：M.CONN 里属于 39 件的面 == v4_textures_v5.CONN_FACES（138 面）
_M_CONN_39 = {k for k in M.CONN if k[0] in set(V5.ALL_PIDS)}
assert _M_CONN_39 == V5.CONN_FACES, ("M.CONN 与 V5.CONN_FACES 不一致", sorted(_M_CONN_39 ^ V5.CONN_FACES))
assert len(V5.CONN_FACES) == 78, len(V5.CONN_FACES)


# ── mask 计算 ───────────────────────────────────────────────────────────────
def face_mask(face, code):
    """按 M.FACE_DIRS（预览同款）把 6 位状态 code 折成该面的 4 位 mask。

    bit1=上边 row0、bit2=下边 row15、bit4=左边 col0、bit8=右边 col15
    （与 M.border_mask / M.face_mask 完全一致）。
    """
    mask = 0
    for bit, d in zip((1, 2, 4, 8), M.FACE_DIRS[face]):
        prop = DIR_TO_PROP[d]
        if code & PROP_BIT[prop]:
            mask |= bit
    return mask


MASK_TABLE = {face: [face_mask(face, code) for code in range(CONN_CODES)]
              for face in FACES}


def variant_key(code):
    """blockstate 变体键：字母序属性名 cd,ce,cn,cs,cu,cw，b = true/false。"""
    def b(bit):
        return "true" if (code & bit) else "false"
    return "cd=%s,ce=%s,cn=%s,cs=%s,cu=%s,cw=%s" % (
        b(PROP_BIT["cd"]), b(PROP_BIT["ce"]), b(PROP_BIT["cn"]),
        b(PROP_BIT["cs"]), b(PROP_BIT["cu"]), b(PROP_BIT["cw"]))


def parse_variant_key(key):
    """variant_key 的逆运算：返回 code（键不完整/非法返回 None）。"""
    parts = key.split(",")
    if len(parts) != 6:
        return None
    got = {}
    for p in parts:
        if "=" not in p:
            return None
        k, v = p.split("=", 1)
        if k not in PROP_BIT or v not in ("true", "false"):
            return None
        got[k] = v == "true"
    if set(got) != set(PROP_BIT):
        return None
    code = 0
    for k, v in got.items():
        if v:
            code |= PROP_BIT[k]
    return code


def tex_name(short, face, mask):
    return "%s%s_%s_m%02d" % (TEX_PREFIX, short, face, mask)


# ── 构建 ─────────────────────────────────────────────────────────────────────
def assert_shell_olive_equiv():
    """sh:olive → v4_shell 归一化：fin=olive 与 fin=None 的 16 张掩码贴图必须逐像素相同。"""
    pid, base = "shell", "olive"
    checked = 0
    for face in FACES:
        if (pid, face) not in V5.CONN_FACES:
            continue
        for mask in range(16):
            assert V5.face(pid, base, face, mask) == V5.face(pid, None, face, mask), (
                "shell fin=%s 与 None 的掩码贴图不同: face=%s mask=%d" % (base, face, mask))
            checked += 1
    assert checked == 6 * 16, checked


def build_conn_model(bid, pid, code):
    short = bid[len("v4_"):]
    texs = {}
    for face in FACES:
        if (pid, face) in V5.CONN_FACES:
            tname = tex_name(short, face, MASK_TABLE[face][code])
            texs[face] = "unit_operations:block/" + tname
        else:
            base_png = os.path.join(TEXDIR, "%s_%s.png" % (bid, face))
            assert os.path.isfile(base_png), "缺基础贴图: " + base_png
            texs[face] = "unit_operations:block/%s_%s" % (bid, face)
    faces = {face: {"uv": [0, 0, 16, 16], "texture": "#" + face} for face in FACES}
    return {
        "parent": "block/block",
        "textures": {
            "particle": texs["north"],
            "north": texs["north"],
            "south": texs["south"],
            "east": texs["east"],
            "west": texs["west"],
            "up": texs["up"],
            "down": texs["down"],
        },
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
    }


def build_all():
    """返回 ({绝对路径: bytes}, maxlums)。纯内存、确定性。"""
    files = {}
    maxlums = {}

    # 0) 校验 39 列表里其余 13 个确实没有任何 CONN 面
    conn_ids = {b[0] for b in BLOCKS}
    others = [b[0] for b in B.V4_BLOCKS if b[0] not in conn_ids]
    assert len(others) == 13, others
    for bid, pid, _fin in B.V4_BLOCKS:
        if bid not in conn_ids:
            assert not any((pid, f) in V5.CONN_FACES for f in FACES), (bid, pid)

    assert_shell_olive_equiv()

    # 1) 掩码贴图：2208 张（唯一真值 V5.face）
    tex_n = 0
    for bid, pid, fin in BLOCKS:
        short = bid[len("v4_"):]
        for face in FACES:
            if (pid, face) not in V5.CONN_FACES:
                continue
            for mask in range(16):
                name = tex_name(short, face, mask)
                g = V5.face(pid, fin, face, mask)
                V5.audit_grid(name, g, "plain")   # 16×16 / ≤238 / 3–7 色 / 孤立像素 0
                im = B.to_im(g, name)
                mx = B.im_max(im)
                assert mx <= MAXLUM, "%s 亮部 %d > %d" % (name, mx, MAXLUM)
                maxlums[name + ".png"] = mx
                files[os.path.join(TEXDIR, name + ".png")] = B.png_bytes(im)
                tex_n += 1
    assert tex_n == EXPECTED_TEX_COUNT, tex_n

    # 1b) 龙门横梁六面统一（2026-12-31）：4 连纹面 × 16 mask 的 64 张 v4c_beam_* 全部等于统一面 PNG
    #     （统一面 = 原 v4_beam_north.png；与 gen_v4_blocks_assets 的 6 张基础贴图同源同字节）。
    beam_ref_png = B.png_bytes(B.to_im(
        V5.face("beam", None, V5.BEAM_UNIFIED_FACE, V5.BEAM_UNIFIED_MASK), "v4c_beam_unified"))
    for face in ("north", "south", "up", "down"):
        for mask in range(16):
            path = os.path.join(TEXDIR, tex_name("beam", face, mask) + ".png")
            assert files[path] == beam_ref_png, ("龙门横梁六面不统一", face, mask)

    # 2) 64 状态模型：1664 个
    model_n = 0
    for bid, pid, fin in BLOCKS:
        for code in range(CONN_CODES):
            path = os.path.join(MODELDIR, "%s_c%02d.json" % (bid, code))
            files[path] = B.json_bytes(build_conn_model(bid, pid, code))
            model_n += 1
    assert model_n == EXPECTED_MODEL_COUNT, model_n

    # 3) blockstate 覆盖 26 份（每份 64 变体，字母序键，无 ""）
    bs_n = 0
    for bid, _pid, _fin in BLOCKS:
        variants = {}
        for code in range(CONN_CODES):
            variants[variant_key(code)] = {
                "model": "unit_operations:block/%s_c%02d" % (bid, code)
            }
        assert len(variants) == CONN_CODES, (bid, len(variants))
        files[os.path.join(BLOCKSTATEDIR, bid + ".json")] = B.json_bytes(
            {"variants": variants})
        bs_n += 1
    assert bs_n == EXPECTED_BLOCKSTATE_COUNT, bs_n

    return files, maxlums


# ── 读盘后校验 ───────────────────────────────────────────────────────────────
def validate_all():
    conn_ids = [b[0] for b in BLOCKS]
    conn_set = set(conn_ids)
    other_ids = [b[0] for b in B.V4_BLOCKS if b[0] not in conn_set]

    # 1) 2208 张 v4c_ 贴图：全部在、16×16、≤238；且目录里没有多余的 v4c_ 贴图
    on_disk = sorted(fn for fn in os.listdir(TEXDIR)
                     if fn.startswith(TEX_PREFIX) and fn.endswith(".png"))
    assert len(on_disk) == EXPECTED_TEX_COUNT, (len(on_disk), EXPECTED_TEX_COUNT)
    tex_n = 0
    for bid, pid, fin in BLOCKS:
        short = bid[len("v4_"):]
        for face in FACES:
            if (pid, face) not in V5.CONN_FACES:
                continue
            for mask in range(16):
                name = tex_name(short, face, mask) + ".png"
                assert os.path.isfile(os.path.join(TEXDIR, name)), "缺贴图: " + name
                im = Image.open(os.path.join(TEXDIR, name))
                assert im.size == (16, 16), (name, im.size)
                assert B.im_max(im) <= MAXLUM, name
                tex_n += 1
    assert tex_n == EXPECTED_TEX_COUNT, tex_n

    # 2) 1664 个 _cNN 模型：全部在且合法；面 → 贴图映射与 code 一致
    model_n = 0
    for bid, pid, fin in BLOCKS:
        short = bid[len("v4_"):]
        for code in range(CONN_CODES):
            path = os.path.join(MODELDIR, "%s_c%02d.json" % (bid, code))
            assert os.path.isfile(path), "缺模型: " + path
            m = B.load_json(path)
            assert m.get("parent") in ("block/block", "minecraft:block/block"), path
            assert len(m.get("elements", [])) == 1, path
            el = m["elements"][0]
            assert el["from"] == [0, 0, 0] and el["to"] == [16, 16, 16], path
            assert set(el["faces"]) == set(FACES), path
            texs = m["textures"]
            for face in FACES:
                f = el["faces"][face]
                assert f.get("uv") == [0, 0, 16, 16], (path, face)
                assert f.get("texture") == "#" + face, (path, face)
                ref = texs[face]
                if (pid, face) in V5.CONN_FACES:
                    want = "unit_operations:block/" + tex_name(
                        short, face, MASK_TABLE[face][code])
                else:
                    want = "unit_operations:block/%s_%s" % (bid, face)
                    assert os.path.isfile(
                        os.path.join(TEXDIR, "%s_%s.png" % (bid, face))), (bid, face)
                assert ref == want, (path, face, ref, want)
                ref_png = ref.split("/")[-1] + ".png"
                assert os.path.isfile(os.path.join(TEXDIR, ref_png)), (path, ref_png)
            assert texs["particle"] == texs["north"], path
            model_n += 1
    assert model_n == EXPECTED_MODEL_COUNT, model_n

    # 目录里 _cNN 模型总数 == 1664（不能有别的残留；v5 连纹模型 v5k_/v5s_ 属新一系资产，不计入）
    cNN = sorted(fn for fn in os.listdir(MODELDIR)
                 if re.search(r"_c[0-9]{2}\.json$", fn)
                 and not fn.startswith(("v5k_", "v5s_")))
    assert len(cNN) == EXPECTED_MODEL_COUNT, len(cNN)

    # 3) 26 份 blockstate：各 64 变体、无 "" 键、键覆盖全部 64 态、模型都在
    for bid, _pid, _fin in BLOCKS:
        path = os.path.join(BLOCKSTATEDIR, bid + ".json")
        bs = B.load_json(path)
        assert list(bs.keys()) == ["variants"], path
        variants = bs["variants"]
        assert "" not in variants, path
        assert len(variants) == CONN_CODES, (path, len(variants))
        seen = set()
        for key, body in variants.items():
            code = parse_variant_key(key)
            assert code is not None, (path, key)
            assert code not in seen, (path, key)
            seen.add(code)
            assert body == {"model": "unit_operations:block/%s_c%02d" % (bid, code)}, \
                (path, key, body)
            assert os.path.isfile(
                os.path.join(MODELDIR, "%s_c%02d.json" % (bid, code))), (path, key)
        assert seen == set(range(CONN_CODES)), (path, len(seen))

    # 4) 其余 13 个：无 _cNN 模型、无 v4c_<short>_ 贴图；blockstate 除 v4_screen
    #    （V4ScreenBlock 水平四向 facing，4 变体旋转既有模型）外仍是单变体 ""
    for bid in other_ids:
        bs = B.load_json(os.path.join(BLOCKSTATEDIR, bid + ".json"))
        if bid in B.FACING_IDS:
            assert bs == B.blockstate(bid), (bid, bs)
        else:
            assert bs == {"variants": {"": {"model": "unit_operations:block/%s" % bid}}}, bid
        short = bid[len("v4_"):]
        assert not os.path.exists(os.path.join(MODELDIR, bid + "_c00.json")), bid
        assert not any(fn.startswith(TEX_PREFIX + short + "_") for fn in on_disk), bid
        # 基础模型不动
        base = B.load_json(os.path.join(MODELDIR, bid + ".json"))
        assert "v4c_" not in B.json_bytes(base).decode("utf-8"), bid

    # 5) 26 个的基础模型仍在、且不引用 v4c_（物品栏图标保持孤立外观）
    for bid in conn_ids:
        base = B.load_json(os.path.join(MODELDIR, bid + ".json"))
        assert "v4c_" not in B.json_bytes(base).decode("utf-8"), bid

    # 6) 龙门横梁六面统一（2026-12-31）：6 张基础 + 64 张 v4c_ 共 70 张被引用贴图 SHA-256 全同
    beam_paths = [os.path.join(TEXDIR, "v4_beam_%s.png" % f) for f in FACES] + [
        os.path.join(TEXDIR, tex_name("beam", f, m) + ".png")
        for f in ("north", "south", "up", "down") for m in range(16)]
    assert len(beam_paths) == 70, len(beam_paths)
    beam_shas = set()
    for p in beam_paths:
        assert os.path.isfile(p), "缺龙门横梁贴图: " + p
        with open(p, "rb") as f:
            beam_shas.add(hashlib.sha256(f.read()).hexdigest())
    assert len(beam_shas) == 1, ("龙门横梁六面不统一", len(beam_shas))


def main():
    for d in (TEXDIR, MODELDIR, BLOCKSTATEDIR):
        assert os.path.isdir(d), "缺目录: " + d

    # 0) v5 贴图源静态自检：39 件基础面（234）+ 连纹面 × 16 mask（2208）
    #    （16×16 / ≤238 / 色数 ≤7 / 孤立像素 0 / 跨块连续 / 无竖线事件）
    V5.self_check()

    # 1) 构建两次 → 断言确定性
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

    # 4) manifest
    manifest = hashlib.sha256()
    for path in sorted(files):
        with open(path, "rb") as f:
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            manifest.update(rel.encode("utf-8") + b"\0" + f.read())

    n_tex = len([p for p in files if p.endswith(".png")])
    n_model = len([p for p in files if p.endswith(".json") and os.path.dirname(p) == MODELDIR])
    n_bs = len([p for p in files if p.endswith(".json")
                and os.path.dirname(p) == BLOCKSTATEDIR])
    print("v4 connected-texture assets (26 blocks):")
    print("  textures   : %d  (v4c_* 16x16, max lum <= %d: %d)"
          % (n_tex, MAXLUM, max(maxlums.values())))
    print("  models     : %d  (models/block/<id>_c00..c63.json)" % n_model)
    print("  blockstates: %d  (64 variants each, cd/ce/cn/cs/cu/cw)" % n_bs)
    print("  written: %d files, unchanged: %d files" % (len(written), len(unchanged)))
    print("  manifest sha256:", manifest.hexdigest())
    print("  checked: 2208 textures 16x16 & <=238; 1664 conn models; 26x64 blockstates; "
          "13 non-connected blocks untouched; base models untouched")


if __name__ == "__main__":
    main()
