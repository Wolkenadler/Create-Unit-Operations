#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v5_shapes.py —— 新一系 v5 方块家族（270 件，ModV5Blocks 注册口径）的「模型盒表 → 碰撞 / 选择框」真值生成器。

2026-12-31 task-154 / task-160 同步说明：
  · ModV5Blocks 已随 task-109 删掉 4 个熔铸炉专属件（v5s_crucible / v5s_launder /
    v5s_mold_tray / v5s_power_cab），task-160 再整块删掉 v5k_gauge；G 目录已按
    ModV5Blocks 注册口径过滤这 4 件与 gauge → 270 件（kit 34 + special 236），本脚本直接校验 270。
  · 12 个 v5s 的 BOXES 行改取 G.model_elements(b)（模型 elements 盒，normalize 拆分后），
    与 models/block/<id>.json 逐盒一致。
  · v5s_tpu_firebox_door（火力发电厂观察窗/炉门）改单盒全方块 {0,0,0,16,16,16}，
    模型 raw 盒由 G.MODEL_BOX_OVERRIDES 覆盖为单盒 16³。

生成：src/main/java/com/rog/unit_operations/block/V5Shapes.java（纯类，零 MC import）

设计真值（只读，绝不改预览目录）
--------------------------------------------------------------------
  · 通用机件（34 块）：预览/新一系-20261227/_shared/kit.py 的 kit.PARTS
      - 4 件可换饰面（deck / column / truss / foldroof）× 5 饰面 + 14 固定件；
      - 盒子 = p["boxes"]（px 整数 6 元组 x0,y0,z0,x1,y1,z1；authored = facing=north）。
  · 专属特殊件（236 块；预览 240 中 4 个熔铸炉专属件已随 task-109 退役）：预览/新一系-20261227/_work/<mid>/parts.py（23 台）
                        + 预览/新一系-气体-20261227/_work/<mid>/parts.py（8 台）
                        + 预览/新一系-冶金-20261228/_work/<mid>/parts.py（5 台）
                        + 预览/新一系-机床车床-20261228/_work/<mid>/parts.py（2 台）
                        + 预览/终局奇观-20261228/_work/<mid>/parts.py（5 台终局奇观，76 件；bedrock_forge 已移除）
                        + 预览/新一系-压滤-20261228/_work/<mid>/parts.py（1 台板框压滤机，3 件）
                        + 预览/新一系-火力发电-20261229/_work/<mid>/parts.py（1 台，12 件）
                        + 预览/新一系-氢氧燃料电池-20261229/_work/<mid>/parts.py（1 台，15 件）
                        + 预览/新一系-太阳能光伏电站-20261229/_work/<mid>/parts.py（1 台，3 件）的 SPECIAL
      - 盒子 = p["boxes"]。
  · id ↔ 盒子：直接复用 工具/gen_v5_blocks_assets.py 的 build_catalog() / validate_catalog()
（与 ModV5Blocks.IDS / 资产生成器同一顺序；34 kit + 236 special = 270）。
  · 折板顶（v5k_foldroof × 5 饰面）转角形状：kit.DG_SHAPES / kit.DG_SHAPE_BOXES
      - straight 4 盒 = kit.PART["foldroof"]["boxes"]（与 5 个 foldroof id 的 BOXES 行一致）；
      - outer_left / outer_right / inner_left / inner_right 各 7 盒；
      - right = left 的 x→16−x 镜像（outer_right = mirror_x(outer_left)，
        inner_right = mirror_x(inner_left)）。
  · 终局拼形件（带 shape_boxes，当前 13 件）：T.SP_SHAPES 6 形状
    （interior / edge / corner / strip / end / single）canonical 盒组（facing=north / shape_rot=0）；
    SPECIAL_SHAPE_MASK_TABLE（外露边 mask 0..15 → {shape 下标, 世界 shape_rot}）+ SPECIAL_SHAPES；
    碰撞/选择框按世界 shape_rot 旋转（与 facing 无关：模型侧预旋 shape_rot - facing，
    blockstate 再加 y=90*facing，世界总旋转恒为 shape_rot）。

V5Shapes 里的约定
--------------------------------------------------------------------
  · IDS / BOXES：行序逐字等于 ModV5Blocks.IDS（脚本会解析 ModV5Blocks.java 逐项核对）。
  · FOLDROOF_SHAPE_NAMES / FOLDROOF_SHAPES：行序 = V5FoldRoofBlock.Shape 枚举序
    = kit.DG_SHAPES（脚本会解析 V5FoldRoofBlock.java 的枚举序核对）。
  · 朝向下标 0=N / 1=E / 2=S / 3=W（= blockstate y 旋转 0/90/180/270）。
    盒旋转与预览 render.py rot_pt 同式：绕 y 每步 90° (x,y,z)→(16−z, y, x)，
    盒子 (x0,y0,z0,x1,y1,z1)→(16−z1, y0, x0, 16−z0, y1, x1)。

幂等 / 校验
--------------------------------------------------------------------
  · 内容确定：同一份数据构建两次逐字节一致；只写内容有变化的文件。
· 写前校验：270 id 齐全 / 与 ModV5Blocks.IDS 同步 / 每盒 6 整数且 0≤min<max≤16 /
    foldroof 5 形状盒数 4·7·7·7·7 与镜像关系 / straight == foldroof 基础盒表 /
    13 个拼形件 6 形状盒表 + single == boxes + SHAPE_MASKS 表。
  · 写后校验：读回逐字节一致；用正则把生成的 IDS / BOXES / FOLDROOF_SHAPES /
    SPECIAL_SHAPE_IDS / SPECIAL_SHAPE_ROWS / SPECIAL_SHAPES / SPECIAL_SHAPE_MASK_TABLE
    解析回 Python 对象，逐项与设计真值比对（盒数 + 数值）。

跑法：python 工具/gen_v5_shapes.py
"""
import ast
import os
import re
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_v5_blocks_assets as G   # noqa: E402  (它负责把预览 _shared 加进 sys.path)
import kit                         # noqa: E402

T = G.T

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BLOCK_DIR = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block")
BOOTSTRAP_DIR = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "bootstrap")
OUT = os.path.join(BLOCK_DIR, "V5Shapes.java")
MOD_V5 = os.path.join(BOOTSTRAP_DIR, "ModV5Blocks.java")
FOLD_ROOF = os.path.join(BLOCK_DIR, "V5FoldRoofBlock.java")

# 2026-12-29：电芯装配线（battery_cell_line）设计预览尚未实装，由 v5_textures.EXCLUDE_WORK 排除；
# 2026-12-29 氢氧燃料电池 fuel_cell_plant 15 件 fcp_* 收录：288 件
# 2026-12-29 太阳能光伏电站 solar_pv_plant 3 件 spv_* 收录：291 件
# 2026-12-31 口径 A 移除基岩合金锻造台：16 个 v5s_bfg_* 移出，拼形件 13 件
# 2026-12-31 task-154：ModV5Blocks 已随 task-109 删掉熔铸炉整机 4 个专属件（crucible / launder /
# mold_tray / power_cab）→ 按注册口径过滤。
# 2026-12-31 task-160：v5k_gauge 整块删除；G 目录与 ModV5Blocks 对齐为 270（kit 34 + special 236），
# 本脚本仍保留 REMOVED_SPECIAL_IDS 过滤作防御（现已无命中）。
REMOVED_SPECIAL_IDS = (
    "v5s_crucible",
    "v5s_launder",
    "v5s_mold_tray",
    "v5s_power_cab",
)
EXPECTED_TOTAL = 270
EXPECTED_SPECIAL = 236
EXPECTED_SHAPE_SPECIAL = 13

# 2026-12-31 task-154 碰撞箱对齐：以下 12 个 v5s 的 BOXES 行改取模型 elements 盒
# （G.model_elements(b)：normalize_boxes 拆分后的盒组，与 models/block/<id>.json 逐盒一致）。
MODEL_ALIGNED_IDS = (
    "v5s_as_coil",
    "v5s_as_fieldring",
    "v5s_fp_head",
    "v5s_fp_ram",
    "v5s_mr_heat_sink",
    "v5s_mr_laser_head",
    "v5s_sc_conduit",
    "v5s_sc_fold_corner",
    "v5s_sc_pylon",
    "v5s_sc_ram",
    "v5s_vd_reflux",
    "v5s_vd_tray_column",
)
# 2026-12-31 task-154（用户澄清）：火力发电厂“观察窗”= 炉门 v5s_tpu_firebox_door（不是 turbine_hall），
# 改完整 16×16×16 全方块：模型 raw 盒单盒（G.MODEL_BOX_OVERRIDES）+ 本表 BOXES 行单盒全方块。
FULL_CUBE_MODEL_IDS = (
    "v5s_tpu_firebox_door",
)
MODEL_BOX_IDS = MODEL_ALIGNED_IDS + FULL_CUBE_MODEL_IDS
# 期望盒数（= 模型 elements 数；防真值漂移）。
MODEL_ALIGNED_BOX_COUNTS = {
    "v5s_as_coil": 19,
    "v5s_as_fieldring": 39,
    "v5s_fp_head": 12,
    "v5s_fp_ram": 28,
    "v5s_mr_heat_sink": 21,
    "v5s_mr_laser_head": 13,
    "v5s_sc_conduit": 12,
    "v5s_sc_fold_corner": 44,
    "v5s_sc_pylon": 12,
    "v5s_sc_ram": 20,
    "v5s_vd_reflux": 20,
    "v5s_vd_tray_column": 20,
    "v5s_tpu_firebox_door": 1,
}
FOLDROOF_IDS = (
    "v5k_foldroof",
    "v5k_foldroof_olive",
    "v5k_foldroof_steel",
    "v5k_foldroof_graphite",
    "v5k_foldroof_brick",
)
FOLDROOF_BOX_COUNTS = {
    "straight": 4,
    "outer_left": 7,
    "outer_right": 7,
    "inner_left": 7,
    "inner_right": 7,
}


# ═══════════════════════════════════════════════════════════════════════════
# 读既有 Java 源（核对顺序）
# ═══════════════════════════════════════════════════════════════════════════
def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def mod_v5_ids():
    """解析 ModV5Blocks.java 的 IDS 字符串数组字面量。"""
    src = read_text(MOD_V5)
    m = re.search(r"String\[\]\s+IDS\s*=\s*\{(.*?)\};", src, re.S)
    assert m, "ModV5Blocks.java 里找不到 IDS = {...}"
    return re.findall(r'"([^"]+)"', m.group(1))


def foldroof_enum_names():
    """解析 V5FoldRoofBlock.java 的 Shape 枚举常量序列名（getSerializedName 小写名）。"""
    src = read_text(FOLD_ROOF)
    m = re.search(r"public enum Shape implements StringRepresentable \{(.*?)private final String id;",
                  src, re.S)
    assert m, "V5FoldRoofBlock.java 里找不到 enum Shape"
    pairs = re.findall(r'([A-Z_]+)\("([a-z_]+)"\)', m.group(1))
    assert pairs, "V5FoldRoofBlock.Shape 枚举里没解析到常量"
    return tuple(name for _const, name in pairs)


# ═══════════════════════════════════════════════════════════════════════════
# 数据校验（设计真值）
# ═══════════════════════════════════════════════════════════════════════════
def check_box(box, tag):
    assert isinstance(box, (list, tuple)) and len(box) == 6, (tag, box)
    assert all(isinstance(v, int) and not isinstance(v, bool) for v in box), (tag, box)
    x0, y0, z0, x1, y1, z1 = box
    assert 0 <= x0 < x1 <= 16 and 0 <= y0 < y1 <= 16 and 0 <= z0 < z1 <= 16, (tag, box)


def mirror_x(boxes):
    """x→16−x 镜像（与 kit._dg_shape_boxes.mirror_x 逐字同式）。"""
    return [(16 - b[3], b[1], b[2], 16 - b[0], b[4], b[5]) for b in boxes]


def rotate_box(box, facing):
    """绕 y 每步 90° (x,y,z)→(16−z, y, x)（与预览 render.py rot_pt 同式）。"""
    x0, y0, z0, x1, y1, z1 = box
    for _ in range(facing % 4):
        x0, y0, z0, x1, y1, z1 = 16 - z1, y0, x0, 16 - z0, y1, x1
    return (x0, y0, z0, x1, y1, z1)


def validate(blocks):
    """校验设计真值并返回 (rows, fold_rows, special_rows)。"""
    # 2026-12-31 task-154 / task-160：G 目录 270（已无 v5k_gauge 与 4 个已退休熔铸炉专属件），
    # 先按 G 口径校验 270；再校验 ModV5Blocks 注册口径 270 件（bids == mod_v5_ids()）。
    G.validate_catalog(G.build_catalog())
    assert len(blocks) == EXPECTED_TOTAL, len(blocks)
    assert sum(1 for b in blocks if b["kind"] == "special") == EXPECTED_SPECIAL, \
        sum(1 for b in blocks if b["kind"] == "special")
    bids = [b["bid"] for b in blocks]
    assert len(set(bids)) == EXPECTED_TOTAL, "bid 重复"
    assert bids == mod_v5_ids(), "build_catalog() 的 id 顺序与 ModV5Blocks.IDS 不一致"

    # ── 折板顶转角形状（kit.DG_SHAPES / DG_SHAPE_BOXES）───────────────────
    assert tuple(kit.DG_SHAPES) == ("straight", "outer_left", "outer_right",
                                    "inner_left", "inner_right"), kit.DG_SHAPES
    assert foldroof_enum_names() == tuple(kit.DG_SHAPES), \
        ("V5FoldRoofBlock.Shape 枚举序与 kit.DG_SHAPES 不一致", foldroof_enum_names())
    sb = kit.DG_SHAPE_BOXES
    assert tuple(sb.keys()) == tuple(kit.DG_SHAPES), tuple(sb.keys())
    for sh in kit.DG_SHAPES:
        assert len(sb[sh]) == FOLDROOF_BOX_COUNTS[sh], (sh, len(sb[sh]))
        for i, box in enumerate(sb[sh]):
            check_box(box, "foldroof[%s]#%d" % (sh, i))
    straight = [tuple(b) for b in kit.PART["foldroof"]["boxes"]]
    assert [tuple(b) for b in sb["straight"]] == straight, "foldroof straight 盒表 != kit 基础盒表"
    # 镜像关系：right = left 的 x→16−x 镜像（按序逐盒）
    assert [tuple(b) for b in sb["outer_right"]] == mirror_x(sb["outer_left"]), \
        "outer_right != mirror_x(outer_left)"
    assert [tuple(b) for b in sb["inner_right"]] == mirror_x(sb["inner_left"]), \
        "inner_right != mirror_x(inner_left)"
    # 旋转自洽：4 步恒等；2 步 = 180°；每形状旋转后仍在本格内
    for sh in kit.DG_SHAPES:
        for box in sb[sh]:
            box = tuple(box)
            assert rotate_box(box, 4) == box, box
            r2 = rotate_box(box, 2)
            assert r2 == (16 - box[3], box[1], 16 - box[5], 16 - box[0], box[4], 16 - box[2]), box
            for f in range(4):
                check_box(rotate_box(box, f), "foldroof[%s] rot%d" % (sh, f))

    rows = []
    for b in blocks:
        bid = b["bid"]
        if bid in MODEL_BOX_IDS:
            # 2026-12-31 task-154：模型 elements 盒（normalize 拆分后）——与 models/block/<id>.json 同源。
            boxes = [tuple(int(v) for v in (list(e["from"]) + list(e["to"])))
                     for e in G.model_elements(b)]
        else:
            boxes = [tuple(int(v) for v in box) for box in b["p"]["boxes"]]
        assert boxes, bid
        for i, box in enumerate(boxes):
            check_box(box, "%s#%d" % (bid, i))
        rows.append(boxes)

    # 抽钉：设计真值里的几条关键样例（独立写死，防真值漂移）
    idx = {b["bid"]: i for i, b in enumerate(blocks)}
    assert rows[idx["v5k_deck"]] == [(0, 0, 0, 16, 16, 16)], rows[idx["v5k_deck"]]
    assert len(rows[idx["v5k_column"]]) == 7, len(rows[idx["v5k_column"]])
    assert rows[idx["v5k_column"]][0] == (5, 2, 5, 11, 14, 11)
    assert len(rows[idx["v5k_motor"]]) == 13

    # 2026-12-31 task-154：12 件碰撞箱对齐模型（盒数 == 模型 elements 数 + 逐盒一致）；
    # firebox door 为单盒全方块（观察窗）；turbine_hall 保持原 5 盒不动。
    for mid, count in MODEL_ALIGNED_BOX_COUNTS.items():
        assert mid in idx, mid
        assert len(rows[idx[mid]]) == count, (mid, len(rows[idx[mid]]), count)
        b = blocks[idx[mid]]
        want = [tuple(int(v) for v in (list(e["from"]) + list(e["to"])))
                for e in G.model_elements(b)]
        assert [tuple(x) for x in rows[idx[mid]]] == want, mid
    assert rows[idx["v5s_tpu_firebox_door"]] == [(0, 0, 0, 16, 16, 16)], \
        rows[idx["v5s_tpu_firebox_door"]]
    assert len(rows[idx["v5s_tpu_turbine_hall"]]) == 5, "turbine_hall 保持原 5 盒不动"

    fold_rows = [tuple(sb[sh]) for sh in kit.DG_SHAPES]
    for fid in FOLDROOF_IDS:
        assert fid in idx, fid
        assert [tuple(b) for b in rows[idx[fid]]] == straight, \
            "%s 的 BOXES 行应与 foldroof straight 盒表一致" % fid

    # ── 终局拼形件 6 形状（T.SP_SHAPES / T.SHAPE_MASKS）──────────────────
    assert tuple(T.SP_SHAPES) == ("interior", "edge", "corner", "strip", "end", "single"), \
        T.SP_SHAPES
    assert set(T.SHAPE_MASKS) == set(range(16)), sorted(T.SHAPE_MASKS)
    for m, (sh, k) in T.SHAPE_MASKS.items():
        assert sh in T.SP_SHAPES and 0 <= k < 4, (m, sh, k)
    special_rows = {}
    for b in blocks:
        if b["shape_kind"] != "special":
            continue
        bid = b["bid"]
        p = b["p"]
        sbx = p["shape_boxes"]
        assert tuple(s for s in T.SP_SHAPES if s in sbx) == tuple(T.SP_SHAPES), bid
        assert [tuple(x) for x in sbx["single"]] == rows[idx[bid]], bid
        shapes_boxes = []
        for sh in T.SP_SHAPES:
            bs = [tuple(int(v) for v in box) for box in sbx[sh]]
            assert bs, (bid, sh)
            for i, box in enumerate(bs):
                check_box(box, "%s[%s]#%d" % (bid, sh, i))
            # 与 render.sp_shape_boxes 同口径（canonical rot=0 + 旋转）
            assert [tuple(x) for x in T.sp_shape_boxes(p, sh, 0)] == bs, (bid, sh)
            for box in bs:
                assert rotate_box(box, 4) == box, (bid, sh, box)
                for f in range(4):
                    check_box(rotate_box(box, f), "%s[%s] rot%d" % (bid, sh, f))
            assert [tuple(x) for x in T.sp_shape_boxes(p, sh, 1)] == \
                [rotate_box(box, 1) for box in bs], (bid, sh)
            shapes_boxes.append(tuple(bs))
        special_rows[bid] = shapes_boxes
    assert len(special_rows) == EXPECTED_SHAPE_SPECIAL, len(special_rows)
    assert "v5s_as_plinth" in special_rows and "v5s_vd_foot" in special_rows
    return rows, fold_rows, special_rows


# ═══════════════════════════════════════════════════════════════════════════
# 生成 Java
# ═══════════════════════════════════════════════════════════════════════════
def fmt_box(b):
    return "{%d, %d, %d, %d, %d, %d}" % tuple(b)


def fmt_boxes(boxes):
    return "{" + ", ".join(fmt_box(b) for b in boxes) + "}"


JAVA_TEMPLATE = '''/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.HashMap;
import java.util.Map;

/**
 * <b>新一系 v5 方块家族（270 件）的「视觉模型盒表 → 碰撞 / 选择框」唯一真值</b>
 * （2026-12-27 用户反馈「模型细化没做啊，方块碰撞箱要和视觉上相符」）。
 *
 * <h2>🔴 为什么是纯类（零 MC import）</h2>
 * 与 {@link StructureShapes} / {@link MachineShapes} / {@link GasShapes} 同款：
 * 盒表 / 朝向旋转 / 折板顶转角形状是纯数据运算，放在纯类里离线自测能直接逐盒断言；
 * MC 的 {@code VoxelShape} 拼接留给 {@code V5Block} 等方块类在构造时预构建并缓存。
 *
 * <h2>数据来源（设计真值只读）</h2>
 * <ul>
 *   <li>通用机件 v5k_* 34 块：{@code 预览/新一系-20261227/_shared/kit.py} 的 {@code kit.PARTS}；</li>
 *   <li>专属特殊件含 预览/新一系-机床车床-20261228/_work 两台（车床 / 卧式铣床，11 件）；</li>
 *   <li>专属特殊件 v5s_* 236 块（预览 240 中 4 个熔铸炉专属件已随 task-109 退役）：各 {@code _work/<mid>/parts.py} 的 {@code SPECIAL}（含 5 台终局奇观 76 件 + 压滤 3 件 + 火力发电 12 件 + 氢氧燃料电池 15 件 + 太阳能光伏电站 3 件）；</li>
 *   <li>id ↔ 盒子：{@code 工具/gen_v5_blocks_assets.py} 的 {@code build_catalog()}；</li>
 *   <li>折板顶转角：{@code kit.DG_SHAPES / kit.DG_SHAPE_BOXES}；</li>
 *   <li>终局拼形件（13 件 shape_boxes）：{@code 预览/终局奇观-20261228/_shared/render.py} 的
 *       {@code SP_SHAPES / SHAPE_MASKS / sp_shape_boxes}。</li>
 * </ul>
 * 🔴 本文件由 {@code 工具/gen_v5_shapes.py} 生成（幂等、写完校验），<b>不要手改</b>；
 * 要改盒子请改预览真值后重跑脚本。
 *
 * <h2>🔸 2026-12-31 碰撞箱对齐 / 火力发电厂观察窗（task-154）</h2>
 * <ul>
 *   <li>12 个 v5s（v5s_as_coil / v5s_as_fieldring / v5s_fp_head / v5s_fp_ram / v5s_mr_heat_sink /
 *       v5s_mr_laser_head / v5s_sc_conduit / v5s_sc_fold_corner / v5s_sc_pylon / v5s_sc_ram /
 *       v5s_vd_reflux / v5s_vd_tray_column）的 BOXES 行改取
 *       {@code gen_v5_blocks_assets.model_elements(b)} 的模型 elements 盒
 *       （normalize 拆分后与 {@code models/block/<id>.json} 逐盒一致）；</li>
 *   <li>{@code v5s_tpu_firebox_door}（火力发电厂观察窗/炉门）改为完整 16×16×16 全方块：
 *       模型单 element [0,0,0]→[16,16,16]，BOXES 行 = 单盒 {0,0,0,16,16,16}；
 *       {@code v5s_tpu_turbine_hall} 及其它 v5s_tpu_* 不动；</li>
 *   <li>生成器目录按 ModV5Blocks 注册口径过滤 task-109 已删的 4 个熔铸炉专属件
 *       （v5s_crucible / v5s_launder / v5s_mold_tray / v5s_power_cab），270 件。</li>
 * </ul>
 *
 * <h2>坐标系与朝向</h2>
 * <ul>
 *   <li>盒是像素整数 {@code {x0, y0, z0, x1, y1, z1}}（0..16，与 {@code Block.box} 入参同序），
 *       坐标是模型 <b>authored 局部</b>（{@code facing=north} / blockstate {@code y=0}，
 *       折板顶 {@code shape=straight}）下的盒子。</li>
 *   <li>朝向下标：{@code 0=N / 1=E / 2=S / 3=W}，即 blockstate {@code y} 旋转
 *       {@code 0/90/180/270}（见 {@code 工具/gen_v5_blocks_assets.py} 的 {@code FACINGS}）。</li>
 *   <li>盒子绕 y 每步 90° 的映射与预览 {@code render.py rot_pt} 同式：
 *       {@code (x, y, z) → (16 − z, y, x)}；对盒子即
 *       {@code (x0,y0,z0,x1,y1,z1) → (16−z1, y0, x0, 16−z0, y1, x1)}。</li>
 *   <li>🔴 {@code Direction#get2DDataValue()} 在 1.21.1 是
 *       {@code SOUTH=0 / WEST=1 / NORTH=2 / EAST=3}（不是 N/E/S/W 序！）——
 *       方块类必须经 {@link #facingIndexFrom2D(int)} 转成 0..3 下标再查表。</li>
 * </ul>
 *
 * <h2>折板顶（v5k_foldroof × 5 饰面）</h2>
 * {@link #FOLDROOF_SHAPE_NAMES} / {@link #FOLDROOF_SHAPES} 行序 =
 * {@code V5FoldRoofBlock.Shape} 枚举序 = {@code kit.DG_SHAPES}：
 * {@code straight(4 盒) / outer_left(7) / outer_right(7) / inner_left(7) / inner_right(7)}；
 * {@code outer_right = outer_left} 的 x→16−x 镜像，{@code inner_right = inner_left} 的镜像；
 * {@code straight} 与 {@link #BOXES} 里 5 个 {@code v5k_foldroof*} 行一致。
 *
 * <h2>终局拼形件（带 shape_boxes 的 13 件）</h2>
 * {@link #SPECIAL_SHAPE_NAMES} 行序 = render.py {@code SP_SHAPES}：
 * {@code interior / edge / corner / strip / end / single}；
 * {@link #SPECIAL_SHAPE_MASK_TABLE}（外露边 mask 0..15 → {shape 下标, 顺时针 shape_rot}）
 * 与 render.py {@code SHAPE_MASKS} 逐项一致；方块类由 conn 水平四邻推导外露 mask →
 * (shape, 世界 shape_rot)，碰撞/选择框按世界旋转 {@code shape_rot} 取
 * {@link #specialShapeBoxes(int, int, int)}（模型侧预旋 {@code shape_rot - facing} +
 * blockstate {@code y=90*facing}，世界总旋转恒为 {@code shape_rot}，与 facing 无关）。
 */
public final class V5Shapes {

    private V5Shapes() {
    }

    /** 水平朝向个数。 */
    public static final int FACING_COUNT = 4;
    /** 北（下标 0，blockstate y=0）。 */
    public static final int NORTH = 0;
    /** 东（下标 1，blockstate y=90）。 */
    public static final int EAST = 1;
    /** 南（下标 2，blockstate y=180）。 */
    public static final int SOUTH = 2;
    /** 西（下标 3，blockstate y=270）。 */
    public static final int WEST = 3;

    /** 一格像素边长。 */
    public static final int PIXELS = 16;

    /** 整格盒（未绑定 id 的兜底 / codec 用）。 */
    public static final int[][] FULL_BLOCK = {{0, 0, 0, 16, 16, 16}};

    /** 折板顶 shape 下标：直段。 */
    public static final int SHAPE_STRAIGHT = 0;
    /** 折板顶 shape 下标：外角·左。 */
    public static final int SHAPE_OUTER_LEFT = 1;
    /** 折板顶 shape 下标：外角·右。 */
    public static final int SHAPE_OUTER_RIGHT = 2;
    /** 折板顶 shape 下标：内角·左。 */
    public static final int SHAPE_INNER_LEFT = 3;
    /** 折板顶 shape 下标：内角·右。 */
    public static final int SHAPE_INNER_RIGHT = 4;

    /** 折板顶 5 种 shape 的小写名（行序 = {@code V5FoldRoofBlock.Shape} 枚举序）。 */
    public static final String[] FOLDROOF_SHAPE_NAMES = {
            "straight",
            "outer_left",
            "outer_right",
            "inner_left",
            "inner_right",
    };

/** 270 个 v5 方块 id（顺序逐字等于 {@code ModV5Blocks.IDS} = 生成器 IDS）。 */
    public static final String[] IDS = {
%(ids)s
    };

    /**
 * 270 个 v5 方块的 authored 盒组（像素）—— 行序 = {@link #IDS}。
     * <p>{@code BOXES[i][b]} = {@code {x0, y0, z0, x1, y1, z1}}（authored = facing=north / straight）。
     * <p>按每 40 行分块到 {@code boxesChunkN()} 方法再拼接：单个 {@code <clinit>} 塞入全部
     * 盒字面量会超 JVM 单方法 64KB 字节码上限（代码过长）。
     */
    public static final int[][][] BOXES = concatBoxes(
%(box_chunk_calls)s
    );

    /** 按顺序拼接各分块（见 {@link #BOXES}）。 */
    private static int[][][] concatBoxes(int[][][]... chunks) {
        int total = 0;
        for (int[][][] c : chunks) {
            total += c.length;
        }
        int[][][] out = new int[total][][];
        int pos = 0;
        for (int[][][] c : chunks) {
            System.arraycopy(c, 0, out, pos, c.length);
            pos += c.length;
        }
        return out;
    }

%(box_chunks)s

    /**
     * 折板顶 5 种 shape 的 authored 盒组（像素，facing=north）——
     * 行序 = {@link #FOLDROOF_SHAPE_NAMES}（straight 4 盒 / 四角各 7 盒）。
     */
    public static final int[][][] FOLDROOF_SHAPES = {
%(fold_shapes)s
    };

    /** 终局拼形件 shape 个数（interior/edge/corner/strip/end/single）。 */
    public static final int SPECIAL_SHAPE_COUNT = 6;
    /** 终局拼形件 shape 下标：内部（四邻全连接，∅ 外露）。 */
    public static final int SPECIAL_SHAPE_INTERIOR = 0;
    /** 终局拼形件 shape 下标：单边外露（1 外露）。 */
    public static final int SPECIAL_SHAPE_EDGE = 1;
    /** 终局拼形件 shape 下标：转角（N+E 外露）。 */
    public static final int SPECIAL_SHAPE_CORNER = 2;
    /** 终局拼形件 shape 下标：条带（N+S 外露）。 */
    public static final int SPECIAL_SHAPE_STRIP = 3;
    /** 终局拼形件 shape 下标：端头（N+E+S 外露）。 */
    public static final int SPECIAL_SHAPE_END = 4;
    /** 终局拼形件 shape 下标：孤立单块（四边外露）。 */
    public static final int SPECIAL_SHAPE_SINGLE = 5;

    /** 终局拼形件 6 种 shape 的小写名（行序 = render.py {@code SP_SHAPES}）。 */
    public static final String[] SPECIAL_SHAPE_NAMES = {
            "interior",
            "edge",
            "corner",
            "strip",
            "end",
            "single",
    };

    /** 外露边 mask（N=1,E=2,S=4,W=8）→ {shape 下标, 顺时针旋转 k}（行序 = mask 0..15）。 */
    public static final int[][] SPECIAL_SHAPE_MASK_TABLE = {
%(shape_mask_table)s
    };

/** 13 个带 shape_boxes 的终局拼形件 id（行序 = {@link #SPECIAL_SHAPES} 行序）。 */
    public static final String[] SPECIAL_SHAPE_IDS = {
%(special_shape_ids)s
    };

/** 270 个 id → {@link #SPECIAL_SHAPE_IDS} 行（-1 = 非拼形件；行序 = {@link #IDS}）。 */
    public static final int[] SPECIAL_SHAPE_ROWS = {
%(special_shape_rows)s
    };

/** 13 件 × 6 形状的 canonical 盒组（像素；未按 shape_rot 旋转）—— [row][shape][box]。 */
    public static final int[][][][] SPECIAL_SHAPES = {
%(special_shapes)s
    };

    /** id → {@link #IDS} 下标（防漂移：与 IDS / BOXES 同表）。 */
    private static final Map<String, Integer> INDEX = index();

    private static Map<String, Integer> index() {
        Map<String, Integer> m = new HashMap<>();
        for (int i = 0; i < IDS.length; i++) {
            m.put(IDS[i], i);
        }
        return m;
    }

    /** @return 方块个数（270） */
    public static int size() {
        return IDS.length;
    }

    /**
     * 方块 id → 下标。
     *
     * @param id 注册 id（{@link #IDS} 之一）
     * @return 0..{@link #size()}-1
     * @throws IllegalArgumentException id 不在表里（拼错 id 立刻炸，别静默给 0）
     */
    public static int indexOf(String id) {
        Integer i = INDEX.get(id);
        if (i == null) {
            throw new IllegalArgumentException("V5Shapes 里没有这个 id: " + id);
        }
        return i;
    }

    /**
     * 该方块的 authored 盒数。
     *
     * @param index {@link #indexOf} 的下标
     * @return 盒数（≥1）
     */
    public static int boxCount(int index) {
        requireIndex(index);
        return BOXES[index].length;
    }

    /**
     * 该方块的 authored 盒组（像素，未旋转）—— 返回<b>深拷贝</b>，调用方改不动唯一真值源。
     *
     * @param index {@link #indexOf} 的下标
     * @return {@code {x0, y0, z0, x1, y1, z1}} 盒组（像素，0..16）
     */
    public static int[][] authoredBoxes(int index) {
        requireIndex(index);
        return copyBoxes(BOXES[index]);
    }

    /**
     * 把一个像素盒绕 y 转 {@code facing} 个 90°（0=N 原样 / 1=E / 2=S / 3=W）。
     * <p>与预览 {@code render.py rot_pt} 同式：{@code (x,y,z) → (16−z, y, x)}，
     * 对盒子即 {@code (x0,y0,z0,x1,y1,z1) → (16−z1, y0, x0, 16−z0, y1, x1)}。
     *
     * @param box    源盒（6 整数，像素）
     * @param facing 水平朝向下标（0..3）
     * @return 旋转后的新盒（像素）
     */
    public static int[] rotateBox(int[] box, int facing) {
        requireFacing(facing);
        int x0 = box[0];
        int y0 = box[1];
        int z0 = box[2];
        int x1 = box[3];
        int y1 = box[4];
        int z1 = box[5];
        for (int i = 0; i < facing; i++) {
            int nx0 = PIXELS - z1;
            int nx1 = PIXELS - z0;
            int nz0 = x0;
            int nz1 = x1;
            x0 = nx0;
            x1 = nx1;
            z0 = nz0;
            z1 = nz1;
        }
        return new int[] {x0, y0, z0, x1, y1, z1};
    }

    /**
     * 该方块在某一朝向下的盒组（像素，绕 y 旋转到位）—— 返回深拷贝。
     *
     * @param index  {@link #indexOf} 的下标
     * @param facing 水平朝向下标（0=N / 1=E / 2=S / 3=W）
     * @return 与 {@link #authoredBoxes} 同长的旋转后盒组
     */
    public static int[][] boxes(int index, int facing) {
        requireIndex(index);
        requireFacing(facing);
        int[][] src = BOXES[index];
        int[][] out = new int[src.length][];
        for (int i = 0; i < src.length; i++) {
            out[i] = rotateBox(src[i], facing);
        }
        return out;
    }

    /**
     * 折板顶 shape 小写名 → 下标。
     *
     * @param shapeName {@code straight / outer_left / outer_right / inner_left / inner_right}
     * @return 0..4
     * @throws IllegalArgumentException 未知形状名
     */
    public static int foldroofShapeIndex(String shapeName) {
        for (int i = 0; i < FOLDROOF_SHAPE_NAMES.length; i++) {
            if (FOLDROOF_SHAPE_NAMES[i].equals(shapeName)) {
                return i;
            }
        }
        throw new IllegalArgumentException("V5Shapes 里没有这个折板顶形状: " + shapeName);
    }

    /**
     * 折板顶某形状的 authored 盒数（straight 4 / 四角各 7）。
     *
     * @param shape {@link #SHAPE_STRAIGHT}..{@link #SHAPE_INNER_RIGHT}
     * @return 盒数
     */
    public static int foldroofBoxCount(int shape) {
        requireShape(shape);
        return FOLDROOF_SHAPES[shape].length;
    }

    /**
     * 折板顶某形状在某一朝向下的盒组（像素）—— 先取 shape 的 authored 盒表再按 facing 旋转，
     * 返回深拷贝。
     *
     * @param shape  {@link #SHAPE_STRAIGHT}..{@link #SHAPE_INNER_RIGHT}
     * @param facing 水平朝向下标（0=N / 1=E / 2=S / 3=W）
     * @return 旋转后的盒组（像素）
     */
    public static int[][] foldroofBoxes(int shape, int facing) {
        requireShape(shape);
        requireFacing(facing);
        int[][] src = FOLDROOF_SHAPES[shape];
        int[][] out = new int[src.length][];
        for (int i = 0; i < src.length; i++) {
            out[i] = rotateBox(src[i], facing);
        }
        return out;
    }

    /**
     * 终局拼形件：该 id 是否带 shape_boxes。
     *
     * @param index {@link #indexOf} 的下标
 * @return true = 13 个拼形件之一
     */
    public static boolean hasSpecialShapes(int index) {
        requireIndex(index);
        return SPECIAL_SHAPE_ROWS[index] >= 0;
    }

    /**
     * 外露边 mask（bit0=N, bit1=E, bit2=S, bit3=W）→ {shape 下标, 顺时针 shape_rot}。
     *
     * @param exposedMask 0..15
     * @return 长度 2 的新数组 {shape, rot}
     */
    public static int[] specialShapeForMask(int exposedMask) {
        if (exposedMask < 0 || exposedMask >= SPECIAL_SHAPE_MASK_TABLE.length) {
            throw new IllegalArgumentException("未知的外露边 mask: " + exposedMask);
        }
        return SPECIAL_SHAPE_MASK_TABLE[exposedMask].clone();
    }

    /**
     * 终局拼形件某形状的 authored 盒数。
     *
     * @param index {@link #indexOf} 的下标
     * @param shape {@link #SPECIAL_SHAPE_INTERIOR}..{@link #SPECIAL_SHAPE_SINGLE}
     * @return 盒数
     */
    public static int specialShapeBoxCount(int index, int shape) {
        requireIndex(index);
        int row = SPECIAL_SHAPE_ROWS[index];
        if (row < 0) {
            throw new IllegalArgumentException("不是终局拼形件: " + IDS[index]);
        }
        requireSpecialShape(shape);
        return SPECIAL_SHAPES[row][shape].length;
    }

    /**
     * 终局拼形件某形状在（世界）旋转 {@code rot} 下的盒组（像素）——
     * 先取 canonical 盒表再按 {@link #rotateBox} 旋转，返回深拷贝。
     * 运行时碰撞/选择框传世界 shape_rot（由世界 conn 推导，与 facing 无关）。
     *
     * @param index {@link #indexOf} 的下标
     * @param shape {@link #SPECIAL_SHAPE_INTERIOR}..{@link #SPECIAL_SHAPE_SINGLE}
     * @param rot   总旋转 0..3（顺时针 90° 步数；0=N / 1=E / 2=S / 3=W）
     * @return 旋转后的盒组（像素）
     */
    public static int[][] specialShapeBoxes(int index, int shape, int rot) {
        requireIndex(index);
        requireFacing(rot);
        int row = SPECIAL_SHAPE_ROWS[index];
        if (row < 0) {
            throw new IllegalArgumentException("不是终局拼形件: " + IDS[index]);
        }
        requireSpecialShape(shape);
        int[][] src = SPECIAL_SHAPES[row][shape];
        int[][] out = new int[src.length][];
        for (int i = 0; i < src.length; i++) {
            out[i] = rotateBox(src[i], rot);
        }
        return out;
    }

    /**
     * MC {@code Direction#get2DDataValue()}（实测 1.21.1：{@code SOUTH=0 / WEST=1 / NORTH=2 / EAST=3}，
     * 竖直方向为 -1）→ 本类水平朝向下标（{@code N=0 / E=1 / S=2 / W=3}）。
     * <p>与 {@code PoolGeometry#facingIndexFrom2D} 逐条同表；无方向 / 越界一律回落
     * {@link #NORTH}（不抛异常，兜住方块被挖掉那一帧 air 状态）。
     *
     * @param twoDDataValue {@code Direction#get2DDataValue()}
     * @return 0..3
     */
    public static int facingIndexFrom2D(int twoDDataValue) {
        return switch (twoDDataValue) {
            case 0 -> SOUTH;
            case 1 -> WEST;
            case 2 -> NORTH;
            case 3 -> EAST;
            default -> NORTH;
        };
    }

    private static int[][] copyBoxes(int[][] src) {
        int[][] out = new int[src.length][];
        for (int i = 0; i < src.length; i++) {
            out[i] = src[i].clone();
        }
        return out;
    }

    private static void requireIndex(int index) {
        if (index < 0 || index >= BOXES.length) {
            throw new IllegalArgumentException("V5Shapes 下标越界: " + index);
        }
    }

    private static void requireFacing(int facing) {
        if (facing < 0 || facing >= FACING_COUNT) {
            throw new IllegalArgumentException("未知的水平朝向下标: " + facing);
        }
    }

    private static void requireShape(int shape) {
        if (shape < 0 || shape >= FOLDROOF_SHAPES.length) {
            throw new IllegalArgumentException("未知的折板顶形状下标: " + shape);
        }
    }

    private static void requireSpecialShape(int shape) {
        if (shape < 0 || shape >= SPECIAL_SHAPE_COUNT) {
            throw new IllegalArgumentException("未知的终局拼形形状下标: " + shape);
        }
    }
}
'''


def emit_java(blocks, rows, fold_rows, special_rows):
    ids_lines = ["            \"%s\"," % b["bid"] for b in blocks]
    box_lines = []
    for i, (b, boxes) in enumerate(zip(blocks, rows)):
        box_lines.append("            /* %d %s */ %s," % (i, b["bid"], fmt_boxes(boxes)))
    # BOXES 每 40 行一个分块方法（单方法 < 64KB 字节码上限）
    box_chunk_calls = []
    box_chunks = []
    for ci in range(0, len(box_lines), 40):
        lines = box_lines[ci:ci + 40]
        call = "            boxesChunk%d()%s" % (
            ci // 40, "," if ci + 40 < len(box_lines) else "")
        box_chunk_calls.append(call)
        box_chunks.append(
            "    private static int[][][] boxesChunk%d() {\n"
            "        return new int[][][] {\n"
            "%s\n"
            "        };\n"
            "    }\n" % (ci // 40, "\n".join(lines)))
    fold_lines = []
    for s, name in enumerate(kit.DG_SHAPES):
        fold_lines.append("            /* %d %s */ %s," % (s, name, fmt_boxes(fold_rows[s])))
    mask_lines = []
    for m in range(16):
        sh, k = T.SHAPE_MASKS[m]
        mask_lines.append("            /* mask %d */ {%d, %d},"
                          % (m, T.SP_SHAPES.index(sh), k))
    sp_ids = [b["bid"] for b in blocks if b["shape_kind"] == "special"]
    assert len(sp_ids) == EXPECTED_SHAPE_SPECIAL, len(sp_ids)
    sp_id_lines = ["            \"%s\"," % bid for bid in sp_ids]
    sp_row_by_bid = {bid: r for r, bid in enumerate(sp_ids)}
    row_vals = [sp_row_by_bid.get(b["bid"], -1) for b in blocks]
    row_lines = []
    for i in range(0, len(row_vals), 12):
        row_lines.append("            " + ", ".join(str(v) for v in row_vals[i:i + 12]) + ",")
    sp_shape_lines = []
    for r, bid in enumerate(sp_ids):
        inner = []
        for s, sh in enumerate(T.SP_SHAPES):
            inner.append("                    /* %s */ %s,"
                         % (sh, fmt_boxes(special_rows[bid][s])))
        sp_shape_lines.append("            /* %d %s */ {\n%s\n            },"
                              % (r, bid, "\n".join(inner)))
    return JAVA_TEMPLATE % {
        "ids": "\n".join(ids_lines),
        "box_chunk_calls": "\n".join(box_chunk_calls),
        "box_chunks": "\n".join(box_chunks),
        "fold_shapes": "\n".join(fold_lines),
        "shape_mask_table": "\n".join(mask_lines),
        "special_shape_ids": "\n".join(sp_id_lines),
        "special_shape_rows": "\n".join(row_lines),
        "special_shapes": "\n".join(sp_shape_lines),
    }


# ═══════════════════════════════════════════════════════════════════════════
# 写后读回校验
# ═══════════════════════════════════════════════════════════════════════════
def _parse_row(line):
    m = re.match(r"\s*/\* (\d+) (\S+) \*/ (\{.*\}),\s*$", line)
    if not m:
        return None
    return int(m.group(1)), m.group(2), ast.literal_eval(m.group(3).replace("{", "[").replace("}", "]"))


def parse_java(text):
    """把生成的 V5Shapes.java 解析回 (ids, boxes, fold_shapes, special_data)。"""
    m = re.search(r"String\[\]\s+IDS\s*=\s*\{(.*?)\};", text, re.S)
    assert m, "生成文件里找不到 IDS"
    ids = re.findall(r'"([^"]+)"', m.group(1))

    def parse_rows(name):
        m2 = re.search(r"int\[\]\[\]\[\]\s+%s\s*=\s*\{(.*?)\n    \};" % name, text, re.S)
        out = {}
        if m2:
            for line in m2.group(1).splitlines():
                row = _parse_row(line)
                if row is not None:
                    idx, key, val = row
                    assert idx == len(out), (name, idx, len(out))
                    out[idx] = (key, val)
            return out
        # BOXES 走 boxesChunkN() 分块方法（规避 64KB 字节码上限）
        assert name == "BOXES", "生成文件里找不到 %s" % name
        for cm in re.finditer(
                r"private static int\[\]\[\]\[\] boxesChunk\d+\(\) \{\s*"
                r"return new int\[\]\[\]\[\] \{(.*?)\n        \};", text, re.S):
            for line in cm.group(1).splitlines():
                row = _parse_row(line)
                if row is not None:
                    idx, key, val = row
                    assert idx == len(out), (name, idx, len(out))
                    out[idx] = (key, val)
        assert out, "生成文件里找不到 BOXES 分块"
        return out

    boxes = parse_rows("BOXES")
    folds = parse_rows("FOLDROOF_SHAPES")

    m = re.search(r"String\[\]\s+SPECIAL_SHAPE_IDS\s*=\s*\{(.*?)\};", text, re.S)
    assert m, "找不到 SPECIAL_SHAPE_IDS"
    sp_ids = re.findall(r'"([^"]+)"', m.group(1))
    m = re.search(r"int\[\]\s+SPECIAL_SHAPE_ROWS\s*=\s*\{(.*?)\n    \};", text, re.S)
    assert m, "找不到 SPECIAL_SHAPE_ROWS"
    sp_rows = [int(x) for x in re.findall(r"-?\d+", re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S))]

    def parse_jarray(name, decl):
        m2 = re.search(r"%s\s+%s\s*=\s*\{(.*?)\n    \};" % (decl, name), text, re.S)
        assert m2, "找不到 %s" % name
        body = re.sub(r"/\*.*?\*/", "", m2.group(1), flags=re.S)
        return ast.literal_eval("[" + body.replace("{", "[").replace("}", "]") + "]")

    sp_shapes = parse_jarray("SPECIAL_SHAPES", r"int\[\]\[\]\[\]\[\]")
    mask_table = parse_jarray("SPECIAL_SHAPE_MASK_TABLE", r"int\[\]\[\]")
    return ids, boxes, folds, dict(ids=sp_ids, rows=sp_rows,
                                   shapes=sp_shapes, mask_table=mask_table)


def verify_written(path, blocks, rows, fold_rows, special_rows):
    text = read_text(path)
    ids, boxes, folds, sp = parse_java(text)
    assert ids == [b["bid"] for b in blocks], "写后 IDS 与真值不一致"
    assert len(boxes) == EXPECTED_TOTAL, len(boxes)
    for i, b in enumerate(blocks):
        key, val = boxes[i]
        assert key == b["bid"], (i, key)
        assert val == [list(x) for x in rows[i]], (b["bid"], val, rows[i])
    assert len(folds) == len(kit.DG_SHAPES), len(folds)
    for s, name in enumerate(kit.DG_SHAPES):
        key, val = folds[s]
        assert key == name, (s, key)
        assert val == [list(x) for x in fold_rows[s]], (name, val)
    # 终局拼形件
    sp_ids = [b["bid"] for b in blocks if b["shape_kind"] == "special"]
    assert sp["ids"] == sp_ids, "SPECIAL_SHAPE_IDS 不一致"
    row_by_bid = {bid: r for r, bid in enumerate(sp_ids)}
    want_rows = [row_by_bid.get(b["bid"], -1) for b in blocks]
    assert sp["rows"] == want_rows, "SPECIAL_SHAPE_ROWS 不一致"
    want_shapes = []
    for bid in sp_ids:
        want_shapes.append([
            [[int(v) for v in box] for box in special_rows[bid][s]]
            for s in range(len(T.SP_SHAPES))])
    assert sp["shapes"] == want_shapes, "SPECIAL_SHAPES 与真值不一致"
    want_mask = [[T.SP_SHAPES.index(T.SHAPE_MASKS[m][0]), T.SHAPE_MASKS[m][1]]
                 for m in range(16)]
    assert sp["mask_table"] == want_mask, "SPECIAL_SHAPE_MASK_TABLE 不一致"


def main():
    # 2026-12-31 task-154 / task-160：G 目录 270（已删 v5k_gauge 与 4 个熔铸炉专属件）；
    # REMOVED_SPECIAL_IDS 过滤保留作防御（现已无命中）。
    blocks = [b for b in G.build_catalog() if b["bid"] not in REMOVED_SPECIAL_IDS]
    rows, fold_rows, special_rows = validate(blocks)
    content = emit_java(blocks, rows, fold_rows, special_rows)
    # 确定性：再构建一次逐字节一致
    assert content == emit_java(blocks, rows, fold_rows, special_rows), \
        "生成内容不确定（两次不一致）"

    old = read_text(OUT) if os.path.isfile(OUT) else None
    changed = old != content
    if changed:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    verify_written(OUT, blocks, rows, fold_rows, special_rows)

    n_boxes = sum(len(r) for r in rows)
    fold_counts = " / ".join("%s=%d" % (sh, len(fold_rows[s]))
                            for s, sh in enumerate(kit.DG_SHAPES))
    print("V5Shapes.java %s；%d id / %d 盒；foldroof: %s；拼形件: %d 件 × 6 形状"
          % ("已更新" if changed else "无变化", len(blocks), n_boxes, fold_counts,
             len(special_rows)))
    print("  %s" % OUT)


if __name__ == "__main__":
    main()
