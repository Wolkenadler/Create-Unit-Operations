#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_ports_flat_assets.py —— 第四代「B · 1970s 搪瓷」端口方块 · 平面版实装资产（第一版：非立体）。

口径：
  · 8 个端口方块 = 单个 16×16×16 整块模型（1 个 element 0..16）+ 六面手绘 16×16 贴图（不拉伸、无随机噪点）。
  · 正面 = 模型 north（blockstate 沿用现有 facing=... y=0/90/180/270）。
  · 复用 工具/gen_v4_ports_preview.py 的平面贴图函数（用户已通过的第一版平面正面）：
      machine_fe_port       face_fe_front()                     std 壳
      machine_stress_port   face_stress_front()                 std 壳
      item_input_port       face_item_front("in")               std 壳
      item_output_port      face_item_front("out")              std 壳
      machine_fluid_port    face_fluid_front(None)              std 壳（还原第一版：去掉 3D 轮的小黄铜堵头 6px）
      machine_gas_port      face_gas_front()                    std 壳
      furnace_power_port    face_fe_front(housing=PV2.CAST)     cast 壳
      furnace_stress_port   face_stress_front(housing=PV2.CAST) cast 壳
  · 壳体：std = std_side/std_top/std_back/bottom_plate；cast = cast_side/cast_top/cast_back/bottom_plate。

只写（幂等；不碰 Java / blockstate / item 模型 / 旧贴图 / 其它模型）：
  src/main/resources/assets/unit_operations/textures/block/v4p_<id>_<face>.png   （48 张，16×16）
  src/main/resources/assets/unit_operations/models/block/<id>.json              （8 个整块模型）

跑法：python 工具/gen_v4_ports_flat_assets.py
"""
import hashlib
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

import gen_v4_parts_v2 as PV2          # noqa: E402
import gen_v4_ports_preview as G       # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")
MODELDIR = os.path.join(ASSETS, "models", "block")

FACES = ("north", "south", "east", "west", "up", "down")
MAXLUM = 238
PREFIX = "v4p_"


# ── 正面函数（第一版平面正面）──────────────────────────────────────────────
def flat_fluid_front():
    """第一版（用户已通过）平面正面。

    gen_v4_ports_preview.face_fluid_front(None) 在立体轮里往面板下方加了「小黄铜堵头」
    （网格 cols 6..8, rows 12..13 共 6 像素）。立体版已搁置；平面实装按第一版走，恢复这 6 个像素：
      row 12 = COPPER["d"]，row 13 = COPPER["e"]（即 front_frame 画出来的原值）。
    """
    g = G.face_fluid_front(None)
    for x in (6, 7, 8):
        g[12][x] = PV2.COPPER["d"]
        g[13][x] = PV2.COPPER["e"]
    return g


# (block id, 正面函数说明, 正面函数, 壳体)
PORTS = [
    ("machine_fe_port", "face_fe_front()", lambda: G.face_fe_front(), "std"),
    ("machine_stress_port", "face_stress_front()", lambda: G.face_stress_front(), "std"),
    ("item_input_port", "face_item_front('in')", lambda: G.face_item_front("in"), "std"),
    ("item_output_port", "face_item_front('out')", lambda: G.face_item_front("out"), "std"),
    ("machine_fluid_port", "face_fluid_front(None) + 还原第一版（去掉 3D 轮小黄铜堵头 6px）",
     flat_fluid_front, "std"),
    ("machine_gas_port", "face_gas_front()", lambda: G.face_gas_front(), "std"),
    ("furnace_power_port", "face_fe_front(housing=PV2.CAST)",
     lambda: G.face_fe_front(housing=PV2.CAST), "cast"),
    ("furnace_stress_port", "face_stress_front(housing=PV2.CAST)",
     lambda: G.face_stress_front(housing=PV2.CAST), "cast"),
]


def shell_faces(front, housing):
    """六面字典：north = 功能正面（= 旧预览 _shell_faces 的平面口径）。"""
    if housing == "cast":
        return {"north": front, "south": G.cast_back(), "east": G.cast_side(),
                "west": G.cast_side(), "up": G.cast_top(), "down": G.bottom_plate()}
    return {"north": front, "south": G.std_back(), "east": G.std_side(),
            "west": G.std_side(), "up": G.std_top(), "down": G.bottom_plate()}


# ── 校验工具 ─────────────────────────────────────────────────────────────────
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


def build_model(pid):
    texs = {"particle": "unit_operations:block/%s%s_north" % (PREFIX, pid)}
    for face in FACES:
        texs[face] = "unit_operations:block/%s%s_%s" % (PREFIX, pid, face)
    faces = {face: {"uv": [0, 0, 16, 16], "texture": "#" + face} for face in FACES}
    return {
        "parent": "block/block",
        "textures": texs,
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
    }


def validate_model(pid):
    path = os.path.join(MODELDIR, pid + ".json")
    assert os.path.exists(path), "缺模型: " + path
    m = json.load(open(path, encoding="utf-8"))
    assert m.get("parent") in ("block/block", "minecraft:block/block"), (pid, m.get("parent"))
    assert "credit" not in m, pid
    assert len(m.get("elements", [])) == 1, pid
    el = m["elements"][0]
    assert el["from"] == [0, 0, 0] and el["to"] == [16, 16, 16], (pid, el["from"], el["to"])
    texs = m["textures"]
    assert texs.get("particle") == "unit_operations:block/%s%s_north" % (PREFIX, pid), pid
    for face in FACES:
        f = el["faces"][face]
        assert f["texture"] == "#" + face, (pid, face, f)
        assert f.get("uv", [0, 0, 16, 16]) == [0, 0, 16, 16], (pid, face, f)
        ref = texs[face]
        assert ref == "unit_operations:block/%s%s_%s" % (PREFIX, pid, face), (pid, face, ref)
        fn = ref.split("/")[-1] + ".png"
        p = os.path.join(TEXDIR, fn)
        assert os.path.exists(p), "模型引用贴图不存在: %s -> %s" % (path, p)
    return m


def main():
    os.makedirs(TEXDIR, exist_ok=True)
    os.makedirs(MODELDIR, exist_ok=True)

    expected_tex = {"%s%s_%s.png" % (PREFIX, pid, face) for (pid, _d, _fn, _h) in PORTS for face in FACES}
    written_tex, written_models = [], []

    # 1) 贴图 + 模型
    maxlums = {}
    for (pid, desc, front_fn, housing) in PORTS:
        faces = shell_faces(front_fn(), housing)
        assert set(faces) == set(FACES), (pid, set(faces))
        for face in FACES:
            g = faces[face]
            mx = grid_maxlum(g, "%s_%s" % (pid, face))
            fn = "%s%s_%s.png" % (PREFIX, pid, face)
            path = os.path.join(TEXDIR, fn)
            PV2.to_im(g).save(path, format="PNG")
            assert png_check(path) == mx
            written_tex.append(fn)
            maxlums[fn] = mx
        m = build_model(pid)
        mpath = os.path.join(MODELDIR, pid + ".json")
        with open(mpath, "w", encoding="utf-8", newline="\n") as f:
            json.dump(m, f, ensure_ascii=False, indent=2)
            f.write("\n")
        validate_model(pid)
        written_models.append(pid + ".json")

    # 2) 清掉本前缀的陈旧贴图（只动 v4p_*，不动旧贴图）
    removed = []
    for fn in sorted(os.listdir(TEXDIR)):
        if fn.startswith(PREFIX) and fn not in expected_tex:
            os.remove(os.path.join(TEXDIR, fn))
            removed.append(fn)

    # 3) 重新校验全部 8 个模型 + 48 张贴图
    assert len(written_tex) == 48 and len(written_models) == 8
    for pid, _d, _fn, _h in PORTS:
        validate_model(pid)
    for fn in sorted(expected_tex):
        png_check(os.path.join(TEXDIR, fn))

    # 4) 清单 + 清单摘要（幂等对照用）+ 写入文件清单
    manifest = hashlib.sha256()
    for pid in sorted(written_models):
        with open(os.path.join(MODELDIR, pid), "rb") as f:
            manifest.update(pid.encode("utf-8") + b"\0" + f.read())
    for fn in sorted(written_tex):
        with open(os.path.join(TEXDIR, fn), "rb") as f:
            manifest.update(fn.encode("utf-8") + b"\0" + f.read())

    print("ports / front functions:")
    for (pid, desc, _fn, housing) in PORTS:
        print("  %-20s shell=%-4s front=%s" % (pid, housing, desc))
    print("max lum (all textures <= %d): %d" % (MAXLUM, max(maxlums.values())))
    print("models (%d):" % len(written_models))
    for fn in written_models:
        print("  src/main/resources/assets/unit_operations/models/block/" + fn)
    print("textures (%d):" % len(written_tex))
    for fn in sorted(written_tex):
        print("  src/main/resources/assets/unit_operations/textures/block/" + fn)
    if removed:
        print("removed stale %s*: %d" % (PREFIX, len(removed)))
    print("checked: 8 models ok (json/parent/from-to/6 faces/textures exist); 48 textures 16x16 & <=238")
    print("manifest sha256:", manifest.hexdigest())


if __name__ == "__main__":
    main()
