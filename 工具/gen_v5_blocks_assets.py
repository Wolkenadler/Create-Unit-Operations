#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v5_blocks_assets.py —— 新一系 v5 方块家族（v5k_* 34 + v5s_* 236 = 270 件）资源实装生成器。

设计真值（只读，不改预览目录）：
  · 通用机件：预览/新一系-20261227/_shared/kit.py（19 件；4 件可换饰面 × 5 饰面 + 14 固定件 = 34 块）
      - 4 件 fins=True：deck / column / truss / foldroof
          基色 base_fin 的 id = v5k_<pid>，其余 4 饰面 = v5k_<pid>_<fin>；
      - 14 件固定件：v5k_<pid>。
      - 2026-12-31 task-160：v5k_gauge 整块删除（预览 kit.py 真值只读保留，本生成器目录跳过 gauge）。
  · 专属件：预览/新一系-20261227/_work/<mid>/parts.py（23 台）
            预览/新一系-气体-20261227/_work/<mid>/parts.py（8 台）
            预览/新一系-冶金-20261228/_work/<mid>/parts.py（5 台）
            预览/新一系-机床车床-20261228/_work/<mid>/parts.py（2 台：车床 / 卧式铣床）
            预览/终局奇观-20261228/_work/<mid>/parts.py（5 台终局奇观：76 件；bedrock_forge 已移除）
            预览/新一系-压滤-20261228/_work/<mid>/parts.py（1 台：板框压滤机 3 件）
      - 236 件（既有 160 + 终局 76；4 个已退役熔铸炉专属件 v5s_crucible / v5s_launder /
        v5s_mold_tray / v5s_power_cab 不入目录），id 规则：pid 已以 v5s_ 开头直接用（勿双前缀），否则加 v5s_ 前缀。
      - 其中 13 件带 shape_boxes（邻接自动拼形：interior/edge/corner/strip/end/single）：
        v5s_as_plinth/v5s_as_foot、mr_plinth/mr_foot、vd_plinth/vd_foot、bf_plinth/bf_foot、
        v5s_sc_plinth/v5s_sc_foot（另有火力 3 件）；形状 + 旋转由 conn 水平四邻推导
        （V5SpecialShapeBlock；blockstate 仍为 64 态 / 带 facing 256 态）。
  · 贴图（工具/v5_textures.py 装载，与预览 render.py 同口径）：
      - 基础面：仅生成模型实际用到的 (blockid, shape, face, mask) 去重贴图；
        非连纹面只生成 mask 0 → <id>[_<shape>]_<face>.png；
        连纹面按 conn 语义生成用到的 mask（xy → 0..15；x → 0/4/8/12）：
          mask 0 → <id>[_<shape>]_<face>.png；mask>0 → <id>[_<shape>]_<face>_mNN.png；
        （`_<shape>` 仅折板顶转角 4 形状 outer_left/outer_right/inner_left/inner_right 带；
          straight 沿用旧名 <id>_<face>[_mNN] 零回归）
      - 16×16 RGB（不透明），逐通道夹 ≤238（同 gen_v4g_blocks_assets.hexc238）。
      - 通用件：kit.face(pid, fin, face, mask, shape)；专属件：sp_face(p, face, mask) 口径。
  · 折板顶转角（v5k_foldroof × 5 饰面，设计真值 kit.DG_SHAPES / DG_SHAPE_BOXES）：
      - 5 形状 straight / outer_left / outer_right / inner_left / inner_right；
        盒子：straight 4 盒 / 四角形状各 7 盒；贴图按 kit._t_dg_shape(fin, shape) 6 面；
      - 模型名：straight 沿用 <id>_fF_cNN；转角形状 <id>_<shape>_fF_cNN；
        blockstate 键：cd,ce,cn,cs,cu,cw,facing=…,shape=…（字母序）；
        变体数 = 4 facing × 64 连纹 × 5 shape = 1280 / 件。
  · 模型（models/block/）：
      - 每盒一个 element；16×16 投影 UV face_uv_rect（north/south 显式反写 u 端点，
        抵消 MC FaceBakery 的 u 轴与预览 _corners 相反 —— 见 face_uv_rect 注释）；
        被同件其它盒完全遮住的面省略；
        parent=block/block、ambientocclusion=false、particle=north；
        朝向模型一律按 north 画，blockstate 用 y 旋转；
      - 基础模型 <id>（straight 盒表 + 全 mask 0 = 孤立外观；物品模型 parent 到它）；
      - 连纹 / 有朝向连纹：按「实际不同贴图组合」去重生成状态模型：
          无朝向连纹：<id>_cNN（NN = 6 位状态码十进制两位，代表态）；
          有朝向连纹：<id>_fF_cNN（F=0..3 = north/east/south/west，NN 代表态码）；
          有朝向连纹 + shape（折板顶）：按 (shape, masks) 去重，模型名见上；
        blockstate 中多个状态可指向同一模型（不相关方向位不影响外观）；
        每个状态实际用到的 (f, code) 掩码组合由 v5_textures.face_mask 计算（同 render.py build_scene）。
  · blockstates（blockstates/<id>.json）六类（2026-12-28 起设计真值全部件 facing="4"，
      当前实装分类：facing 131 / facing+conn 113 / facing+conn+shape 5 / special_shape_facing 12；
      下列 none 分支仍保留支持）：
      - facing=none & conn 空       → 单态 ""；
      - facing=4 & conn 空          → facing=south|west|north|east 4 态（y 0/90/180/270）；
      - facing=none & conn 非空     → 64 变体（键字母序 cd,ce,cn,cs,cu,cw）；
      - facing=4 & conn 非空        → 256 变体（前缀六布尔 + ,facing=…；y=90*F）；
        模型名与 y 旋转照 v4g 口径（F=0..3 → facing north/east/south/west，y=90*F）；
      - facing=4 & conn 非空 & shape → 1280 变体（六布尔 + ,facing=… + ,shape=…；y=90*F）。
      - 终局拼形件（shape_boxes，shape/rot 由 conn 推导，无 shape 属性）：64 / 256 变体；
        模型按 (shape, shape_rot, masks) 去重：<id>_<shape>_r<K>_[f<F>_]c<CC>，
        贴图按 (shape, shape_rot, face, mask) 用 render.tex_sp 同口径
        （single/r0 沿用 <id>_<face>[_mNN]；其余 <id>_<shape>_r<K>_<face>[_mNN]）。
        （2026-12-28：拼形件全部 facing="4" ⇒ 各 256 态；现 13 件。）
  · 物品模型 models/item/<id>.json（parent=对应基础模型）；
    掉落表 data/unit_operations/loot_table/blocks/<id>.json（掉自身）。
  · lang：assets/unit_operations/lang/zh_cn.json / en_us.json 追加
      block.unit_operations.<id> + item.unit_operations.<id>（中英各 261×2）；
      只做「末尾插入缺失键」，不重排 / 不改写既有内容；键已齐全时不动文件。
  · 幂等 / 确定性：内存构建两次逐字节断言一致；只写内容变化的文件；
    清理 v5k_/v5s_ 旧残留（不在本次 files 集合里的同前缀文件，其它前缀一概不碰）；
    写完读回全量校验并打印 manifest。

跑法：python 工具/gen_v5_blocks_assets.py
"""
import hashlib
import io
import json
import os
import re
import sys
from collections import Counter
from functools import lru_cache

sys.dont_write_bytecode = True

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import v5_textures as T          # noqa: E402
import kit                       # noqa: E402
import v4_textures_v5 as V5      # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")
BLOCK_MODELDIR = os.path.join(ASSETS, "models", "block")
ITEM_MODELDIR = os.path.join(ASSETS, "models", "item")
BLOCKSTATEDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
LANGDIR = os.path.join(ASSETS, "lang")

FACES = ("north", "south", "east", "west", "up", "down")
FACINGS = ("north", "east", "south", "west")   # F=0..3 → facing 名 / y = 90*F
MAXLUM = 238
PREFIXES = ("v5k_", "v5s_")

FINS_ZH = {"porcelain": "暖瓷", "olive": "军绿", "steel": "钢灰",
           "graphite": "石墨", "brick": "砖砌"}
FINS_EN = {"porcelain": "Warm Porcelain", "olive": "Olive", "steel": "Steel",
           "graphite": "Graphite", "brick": "Brick"}

# 2026-12-30 显示名消歧（只改 lang 显示名，不改 id / 存档 / 设计件）：
#   · v5k_* 34 件全部加「饰件 / Trim」后缀（纯装饰造型件，避免顶着原版漏斗/Create 泵阀名）；
#   · 11 组中文重名 v5s/v4 造型件按所属多方块加前缀。
# 设计真值（预览/新一系-*/parts.py）保持只读；本表在 lang 生成/校验两端统一生效。
LANG_NAME_OVERRIDE = {
    'v5k_busbar': ('母排饰件', 'Busbar Run Trim'),
    'v5k_carriage': ('滑座饰件', 'Linear Carriage Trim'),
    'v5k_chuck': ('转盘卡盘饰件', 'Turntable Chuck Trim'),
    'v5k_coil': ('感应加热套饰件', 'Induction Heater Jacket Trim'),
    'v5k_column': ('钢灰框架立柱饰件', 'Steel Frame Column Trim'),
    'v5k_column_brick': ('砖砌框架立柱饰件', 'Brick Frame Column Trim'),
    'v5k_column_graphite': ('石墨框架立柱饰件', 'Graphite Frame Column Trim'),
    'v5k_column_olive': ('军绿框架立柱饰件', 'Olive Frame Column Trim'),
    'v5k_column_porcelain': ('暖瓷框架立柱饰件', 'Warm Porcelain Frame Column Trim'),
    'v5k_deck': ('钢灰地台饰件', 'Steel Platform Deck Trim'),
    'v5k_deck_brick': ('砖砌地台饰件', 'Brick Platform Deck Trim'),
    'v5k_deck_graphite': ('石墨地台饰件', 'Graphite Platform Deck Trim'),
    'v5k_deck_olive': ('军绿地台饰件', 'Olive Platform Deck Trim'),
    'v5k_deck_porcelain': ('暖瓷地台饰件', 'Warm Porcelain Platform Deck Trim'),
    'v5k_electrode': ('电极饰件', 'Clamped Electrode Trim'),
    'v5k_foldroof': ('暖瓷折板顶饰件', 'Warm Porcelain Folded Roof Cap Trim'),
    'v5k_foldroof_brick': ('砖砌折板顶饰件', 'Brick Folded Roof Cap Trim'),
    'v5k_foldroof_graphite': ('石墨折板顶饰件', 'Graphite Folded Roof Cap Trim'),
    'v5k_foldroof_olive': ('军绿折板顶饰件', 'Olive Folded Roof Cap Trim'),
    'v5k_foldroof_steel': ('钢灰折板顶饰件', 'Steel Folded Roof Cap Trim'),
    'v5k_hopper': ('落料斗饰件', 'Hopper Trim'),
    'v5k_motor': ('电机饰件', 'Drive Motor Trim'),
    'v5k_pipe': ('管道饰件', 'Pipe Run Trim'),
    'v5k_pump': ('泵站饰件', 'Pump Unit Trim'),
    'v5k_rail': ('导轨饰件', 'Linear Rail Trim'),
    'v5k_roller': ('滚轮饰件', 'Roller Conveyor Trim'),
    'v5k_tank': ('立式储罐饰件', 'Vertical Tank Trim'),
    'v5k_truss': ('钢灰桁架梁饰件', 'Steel Truss Beam Trim'),
    'v5k_truss_brick': ('砖砌桁架梁饰件', 'Brick Truss Beam Trim'),
    'v5k_truss_graphite': ('石墨桁架梁饰件', 'Graphite Truss Beam Trim'),
    'v5k_truss_olive': ('军绿桁架梁饰件', 'Olive Truss Beam Trim'),
    'v5k_truss_porcelain': ('暖瓷桁架梁饰件', 'Warm Porcelain Truss Beam Trim'),
    'v5k_valve': ('阀门饰件', 'Inline Valve Trim'),
    'v5k_vat': ('浸槽饰件', 'Process Vat Trim'),
    'v5s_as_foot': ('聚合场切角墩座', 'Aggregation Field Chamfered Foot Pier'),
    'v5s_as_plinth': ('聚合场阶梯台座', 'Aggregation Field Stepped Plinth'),
    'v5s_bf_flue_crown': ('熔铸炉烟囱帽', 'Foundry Flue Crown'),
    'v5s_bf_melt_hearth': ('熔铸炉熔池炉膛', 'Foundry Melt Hearth'),
    'v5s_eb_stage': ('直写站掩模载台', 'Mask Writer Stage'),
    'v5s_hearth': ('电弧炉炉膛', 'Arc Furnace Hearth'),
    'v5s_lathe_bed': ('车床床身', 'Lathe Bed'),
    'v5s_lathe_headstock': ('车床主轴箱', 'Lathe Headstock'),
    'v5s_maskstage': ('贴膜站掩模载台', 'Pellicle Station Mask Stage'),
    'v5s_mill_column': ('铣床立柱', 'Mill Column'),
    'v5s_mr_foot': ('分子重组仪切角墩座', 'Molecular Reassembler Chamfered Foot Pedestal'),
    'v5s_mr_plinth': ('分子重组仪阶梯台座', 'Molecular Reassembler Stepped Plinth'),
    'v5s_probe_card': ('v5s 探针卡', 'v5s Probe Card'),
    'v5s_sc_plinth': ('空间压缩厂阶梯台座', 'Spatial Compressor Stepped Plinth'),
    'v5s_tpu_chimney': ('火电烟囱', 'Thermal Power Chimney'),
    'v5s_tpu_chimney_cap': ('火电烟囱帽', 'Thermal Power Chimney Cap'),
    'v5s_vd_foot': ('虚空蒸馏塔切角墩座', 'Void Distillation Tower Chamfered Foot Pier'),
    'v5s_vd_plinth': ('虚空蒸馏塔阶梯台座', 'Void Distillation Tower Stepped Plinth'),
}

# 状态位（与 V5ConnectedBlock 的 6 个世界方向属性一一对应；与 v4g 同表）
PROP_BIT = {"cn": 1, "cs": 2, "ce": 4, "cw": 8, "cu": 16, "cd": 32}

EXPECTED_KIT = 34
# 2026-12-29：电芯装配线（battery_cell_line）设计预览尚未实装，由 v5_textures.EXCLUDE_WORK 排除；
# 2026-12-29 氢氧燃料电池 fuel_cell_plant 15 件 fcp_* 收录：253 专属 + 35 kit = 288
# 2026-12-29 太阳能光伏电站 solar_pv_plant 3 件 spv_* 收录：256 专属 + 35 kit = 291
# 2026-12-31 口径 A 移除基岩合金锻造台：删 16 个 v5s_bfg_* → 240 专属 + 35 kit = 275
# 2026-12-31 task-160：v5k_gauge 整块删除；4 个已退役熔铸炉专属件不再收录 → 236 专属 + 34 kit = 270
EXPECTED_SPECIAL = 236
EXPECTED_TOTAL = 270
EXPECTED_SHAPE_SPECIAL = 13

# 2026-12-31 task-160：task-109 / task-154 已删的 4 个熔铸炉专属件（ModV5Blocks 已无；不得再生成资源）
REMOVED_SPECIAL_IDS = (
    "v5s_crucible",
    "v5s_launder",
    "v5s_mold_tray",
    "v5s_power_cab",
)


# ═══════════════════════════════════════════════════════════════════════════
# 目录（270 块：先 kit 34，再 special 236；v5k_gauge 与 4 个熔铸炉专属件已删）
# ═══════════════════════════════════════════════════════════════════════════
_CATALOG = None


def shapes_of(p, kind):
    """该件的形状表：kit 折板顶按 kit.DG_SHAPES 顺序；专属拼形件按 T.SP_SHAPES 顺序；其余仅 straight。"""
    sb = p.get("shape_boxes")
    if kind == "kit" and sb:
        return tuple(s for s in kit.DG_SHAPES if s in sb)
    if kind == "special" and sb:
        return tuple(s for s in T.SP_SHAPES if s in sb)
    return ("straight",)


def boxes_of_shape(b, shape):
    """取该件某形状的 canonical 盒表（无 shape_boxes 或 straight 用基础盒表）。"""
    sb = b["p"].get("shape_boxes")
    if b["shape_kind"] == "dg" and sb and shape in sb:
        return sb[shape]
    if b["shape_kind"] == "special" and sb:
        return T.sp_shape_boxes(b["p"], shape, 0)
    return b["p"]["boxes"]


def build_catalog():
    """返回 blocks 列表（每项 dict：bid/kind/pid/p/fin/mid/facing/conn/shapes/zh/en）。"""
    blocks = []
    for p in kit.PARTS:
        pid = p["pid"]
        if pid == "gauge":
            continue  # 2026-12-31 task-160：v5k_gauge 整块删除（预览 kit.py 真值只读保留）
        conn = dict(p.get("conn") or {})
        facing = (p.get("facing") == "4")
        shapes = shapes_of(p, "kit")
        kind_sh = "dg" if len(shapes) > 1 else "none"
        if p["fins"]:
            base = p["base_fin"]
            fins = [base] + [f for f in kit.FINISHES if f != base]
            for fin in fins:
                bid = "v5k_" + pid + ("" if fin == base else "_" + fin)
                blocks.append(dict(
                    bid=bid, kind="kit", pid=pid, p=p, fin=fin, mid=None,
                    facing=facing, conn=conn, shapes=shapes, shape_kind=kind_sh,
                    zh=FINS_ZH[fin] + p["zh"], en=FINS_EN[fin] + " " + p["en"]))
        else:
            bid = "v5k_" + pid
            blocks.append(dict(
                bid=bid, kind="kit", pid=pid, p=p, fin=p["base_fin"], mid=None,
                facing=facing, conn=conn, shapes=shapes, shape_kind=kind_sh,
                zh=p["zh"], en=p["en"]))

    specials = T.load_all_specials()
    # 2026-12-31 口径 A：基岩合金锻造台已移除，只排除该机独有的 16 件 v5s_bfg_*；
    # 其余机器（含共享 kit 件）不受影响。
    specials = [(mid, p) for mid, p in specials if mid != "bedrock_forge"]
    cnt = Counter(p["pid"] for _mid, p in specials)
    for mid, p in specials:
        pid = p["pid"]
        # pid 已以 v5s_ 开头直接用（终局 29 件），避免 v5s_v5s_ 双前缀；重复则带机名区分
        if pid.startswith("v5s_"):
            bid = pid
        elif cnt[pid] == 1:
            bid = "v5s_" + pid
        else:
            bid = "v5s_%s_%s" % (mid, pid)
        if bid in REMOVED_SPECIAL_IDS:
            continue  # 2026-12-31 task-160：已退役熔铸炉专属件不入目录
        conn = dict(p.get("conn") or {})
        shapes = shapes_of(p, "special")
        blocks.append(dict(
            bid=bid, kind="special", pid=pid, p=p, fin=None, mid=mid,
            facing=(p.get("facing") == "4"), conn=conn, shapes=shapes,
            shape_kind=("special" if len(shapes) > 1 else "none"),
            zh=p.get("zh", pid), en=p.get("en", pid)))
    return blocks


def catalog():
    global _CATALOG
    if _CATALOG is None:
        _CATALOG = build_catalog()
    return _CATALOG


def validate_catalog(blocks):
    assert len(blocks) == EXPECTED_TOTAL, len(blocks)
    assert sum(1 for b in blocks if b["kind"] == "kit") == EXPECTED_KIT
    assert sum(1 for b in blocks if b["kind"] == "special") == EXPECTED_SPECIAL
    assert sum(1 for b in blocks if b["shape_kind"] == "special") == EXPECTED_SHAPE_SPECIAL
    bids = [b["bid"] for b in blocks]
    assert len(set(bids)) == len(bids), [k for k, v in Counter(bids).items() if v > 1]
    for b in blocks:
        assert b["bid"].startswith(("v5k_", "v5s_")), b["bid"]
        assert b["p"]["facing"] in ("none", "4"), (b["bid"], b["p"]["facing"])
        boxes = b["p"]["boxes"]
        assert boxes, b["bid"]
        for i, box in enumerate(boxes):
            assert len(box) == 6 and all(isinstance(v, int) for v in box), (b["bid"], i, box)
            x0, y0, z0, x1, y1, z1 = box
            assert 0 <= x0 < x1 <= 16 and 0 <= y0 < y1 <= 16 and 0 <= z0 < z1 <= 16, \
                (b["bid"], i, box)
        for f, mode in b["conn"].items():
            assert f in FACES and mode in ("x", "xy"), (b["bid"], f, mode)
        # 折板顶转角形状盒表 / 专属拼形件 6 形状盒表
        sb = b["p"].get("shape_boxes")
        if b["shape_kind"] == "dg":
            assert b["kind"] == "kit" and b["pid"] == "foldroof" \
                and b["shapes"] == tuple(kit.DG_SHAPES), b["bid"]
            assert sb["straight"] == boxes, b["bid"]
            for sh in b["shapes"]:
                assert [list(x) for x in sb[sh]] == [list(x) for x in boxes_of_shape(b, sh)], \
                    (b["bid"], sh)
                for i, box in enumerate(sb[sh]):
                    assert len(box) == 6 and all(isinstance(v, int) for v in box), \
                        (b["bid"], sh, i, box)
                    x0, y0, z0, x1, y1, z1 = box
                    assert 0 <= x0 < x1 <= 16 and 0 <= y0 < y1 <= 16 \
                        and 0 <= z0 < z1 <= 16, (b["bid"], sh, i, box)
        elif b["shape_kind"] == "special":
            assert b["kind"] == "special" and sb, b["bid"]
            assert b["shapes"] == tuple(s for s in T.SP_SHAPES if s in sb), (b["bid"], b["shapes"])
            assert [list(x) for x in sb["single"]] == [list(x) for x in boxes], b["bid"]
            for sh in b["shapes"]:
                for i, box in enumerate(sb[sh]):
                    assert len(box) == 6 and all(isinstance(v, int) for v in box), \
                        (b["bid"], sh, i, box)
                    x0, y0, z0, x1, y1, z1 = box
                    assert 0 <= x0 < x1 <= 16 and 0 <= y0 < y1 <= 16 \
                        and 0 <= z0 < z1 <= 16, (b["bid"], sh, i, box)
        else:
            assert not sb, b["bid"]
            assert b["shapes"] == ("straight",), (b["bid"], b["shapes"])
            assert [list(x) for x in boxes_of_shape(b, "straight")] == \
                [list(x) for x in boxes], b["bid"]
    # kit 件 pid 在 kit.PART 中；special pid 唯一
    kp = [b for b in blocks if b["kind"] == "kit"]
    assert len({b["bid"] for b in kp}) == EXPECTED_KIT
    sp = [b for b in blocks if b["kind"] == "special"]
    assert len({b["pid"] for b in sp}) == EXPECTED_SPECIAL, "special pid 重复"


# ═══════════════════════════════════════════════════════════════════════════
# 颜色 / 图像 / JSON 工具（与 gen_v4g_blocks_assets 同口径）
# ═══════════════════════════════════════════════════════════════════════════
def hexc238(c):
    """#rrggbb → (r,g,b)，逐通道夹到 238。"""
    assert isinstance(c, str) and len(c) == 7 and c[0] == "#", c
    return tuple(min(MAXLUM, int(c[i:i + 2], 16)) for i in (1, 3, 5))


def grid_check(g, label):
    assert isinstance(g, (list, tuple)) and len(g) == 16 and all(len(r) == 16 for r in g), \
        "不是 16×16 网格: %s" % label
    for row in g:
        for c in row:
            assert isinstance(c, str) and len(c) == 7 and c[0] == "#", (label, c)


def to_im(g, label="?"):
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


# ═══════════════════════════════════════════════════════════════════════════
# 几何（与预览 render.py / v4g 同口径）
# ═══════════════════════════════════════════════════════════════════════════
def face_uv_rect(b, face):
    """盒子面 → 16×16 贴图取图矩形 [u1,v1,u2,v2]。

    🔴 north / south 的 u 端点是**反写**的（u1 > u2），不是预览 `_face_uv_rect` 的原样：
      · 预览 machine_render._corners（render.py 同款）把 north 的 +u 映射到 +X、
        south 的 +u 映射到 −X，所以预览下 north 的 col=x、south 的 col=16−x；
      · MC `FaceBakery` 的 NORTH 顶点序是 v0=(MAX_X,MAX_Y,MIN_Z)，`BlockFaceUV.getU`
        把 uvs[0] 给 v0/v1 —— 即 north 的 +u 落到 −X（south 的 +u 落到 +X），
        与预览**恰好左右相反**（east/west/up/down 两面一致，不用动）。
      · 不反写的话，游戏里所有 v5 模型的 north/south 面都被水平镜像：多盒面按元素
        各自镜像/错片；更关键的是连纹 mask（bit4=col0、bit8=col15，由 kit.FACE_DIRS
        按预览口径算）会落到对面边上 —— 东邻在 north 面被画到西边、连纹方向全反。
      · 反写 u 端点后 MC 的 u(x) 与预览逐像素一致（u=x / u=16−x），连纹 mask 的
        左右边（同时也是北南邻接边）才落在正确的世界边上。
    """
    x0, y0, z0, x1, y1, z1 = b
    if face == "north":
        # 预览 u=x（col0 在西）；MC north 的 u1 落在 MAX_X，故 u1=x1、u2=x0 才得到 u=x
        return [x1, 16 - y1, x0, 16 - y0]
    if face == "south":
        # 预览 u=16−x（col0 在东）；MC south 的 u1 落在 MIN_X，故 u1=16−x0、u2=16−x1
        return [16 - x0, 16 - y1, 16 - x1, 16 - y0]
    if face == "west":
        return [z0, 16 - y1, z1, 16 - y0]
    if face == "east":
        return [16 - z1, 16 - y1, 16 - z0, 16 - y0]
    if face == "up":
        return [x0, z0, x1, z1]
    return [x0, 16 - z1, x1, 16 - z0]   # down


def face_covered(boxes, self_i, face, b):
    """该盒子的这一面是否被同件其它盒子完全遮住（预览 _covered 逐字）。"""
    x0, y0, z0, x1, y1, z1 = b
    if face == "north":
        plane, axis, sign = z0, 2, -1; r1, r2 = (x0, x1), (y0, y1)
    elif face == "south":
        plane, axis, sign = z1, 2, 1; r1, r2 = (x0, x1), (y0, y1)
    elif face == "west":
        plane, axis, sign = x0, 0, -1; r1, r2 = (z0, z1), (y0, y1)
    elif face == "east":
        plane, axis, sign = x1, 0, 1; r1, r2 = (z0, z1), (y0, y1)
    elif face == "down":
        plane, axis, sign = y0, 1, -1; r1, r2 = (x0, x1), (z0, z1)
    else:
        plane, axis, sign = y1, 1, 1; r1, r2 = (x0, x1), (z0, z1)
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
            assert faces, "盒#%d 全部面被遮住（与预览不一致）: %s" % (i, boxes)
        elements.append({"from": list(b[:3]), "to": list(b[3:]), "faces": faces})
    assert elements, "盒表全部被遮住: %s" % (boxes,)
    return elements


# ═══════════════════════════════════════════════════════════════════════════
# 穿模消解（终局设计真值里「大件互相咬合」的部分重叠 → 沿对方边界平面切分）
# ═══════════════════════════════════════════════════════════════════════════
# 预览 parts.py 的盒子是多个盒子的并集；部分盒对存在 0 < 交集体积/小件 < 0.90 的
# 部分重叠（check_model_solid 会判「穿模」）。这里只在检测到这种部分重叠时，把两个
# 盒子沿彼此的边界平面切成子盒 —— 体积并集不变、逐个面贴图 UV 取 face_uv_rect(子盒)
# 恰是原盒子该面的线性子矩形（绝对坐标投影），外观逐像素不变；切完任意重叠对都是
# 「完全不相交」或「整盒包含（占比 1 ≥ 0.90）」。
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
    """返回消解部分重叠后的盒表（无部分重叠时原样返回）。"""
    raw = tuple(tuple(int(v) for v in b) for b in boxes)
    return list(_normalize_boxes_cached(raw))


# 2026-12-31 task-154（用户澄清）：火力发电厂“观察窗”= 炉门 v5s_tpu_firebox_door（不是
# v5s_tpu_turbine_hall）。把该件改完整 16×16×16 全方块：模型生成以此表覆盖预览 parts 的
# 原始盒表（仅此一件；其它 v5s_tpu_* 不动）。gen_v5_shapes.py 的 BOXES 行也取 model_elements()。
MODEL_BOX_OVERRIDES = {
    "v5s_tpu_firebox_door": ((0, 0, 0, 16, 16, 16),),
}


def model_elements(b, shape="straight", rot=0):
    """该方块某形状（拼形件再带 shape_rot）的模型 elements（穿模消解后，丢全遮盒子）。"""
    override = MODEL_BOX_OVERRIDES.get(b["bid"])
    if override is not None:
        return build_elements(normalize_boxes(override), drop_hidden=True)
    sk = b["shape_kind"]
    if sk == "special":
        raw = T.sp_shape_boxes(b["p"], shape, rot)
    elif sk == "dg":
        sb = b["p"].get("shape_boxes") or {}
        raw = sb[shape] if shape in sb else b["p"]["boxes"]
    else:
        raw = b["p"]["boxes"]
    return build_elements(normalize_boxes(raw), drop_hidden=True)


# ═══════════════════════════════════════════════════════════════════════════
# 命名
# ═══════════════════════════════════════════════════════════════════════════
def tex_name(bid, face, mask, shape="straight", rot=None):
    """mask 0 → <id>[_<shape>[_r<K>]]_<face>；mask>0 → ..._mNN。

    · 既有件 / 折板顶（rot is None）：straight 不带 shape 段；折板顶转角带 `_<shape>`。
    · 终局拼形件（rot 为 int）：single 且 r0 沿用 canonical `<id>_<face>[_mNN]`；
      其余带 `_<shape>_r<K>`（K=shape_rot 0..3）。
    """
    if rot is not None:
        if not (shape == "single" and int(rot) % 4 == 0):
            bid = "%s_%s_r%d" % (bid, shape, int(rot) % 4)
    elif shape != "straight":
        bid = "%s_%s" % (bid, shape)
    if mask == 0:
        return "%s_%s" % (bid, face)
    return "%s_%s_m%02d" % (bid, face, mask)


def build_model(bid, elements, masks, shape="straight", rot=None):
    """按盒表 + 6 面 mask（顺序 north,south,east,west,up,down）造模型 dict。"""
    texs = {}
    for f, m in zip(FACES, masks):
        texs[f] = "unit_operations:block/" + tex_name(bid, f, m, shape, rot)
    texs = dict(particle=texs["north"], **texs)
    return {
        "parent": "block/block",
        "ambientocclusion": False,
        "textures": texs,
        "elements": elements,
    }


def variant_key(code, facing=None, shape=None):
    """blockstate 变体键：字母序属性名 cd,ce,cn,cs,cu,cw（+ facing，+ shape，末尾）。"""
    def b(bit):
        return "true" if (code & bit) else "false"
    key = "cd=%s,ce=%s,cn=%s,cs=%s,cu=%s,cw=%s" % (
        b(32), b(4), b(1), b(2), b(16), b(8))
    if facing is not None:
        key += ",facing=" + FACINGS[facing]
    if shape is not None:
        key += ",shape=" + shape
    return key


def item_model(bid):
    return {"parent": "unit_operations:block/" + bid}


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


# ═══════════════════════════════════════════════════════════════════════════
# 贴图网格
# ═══════════════════════════════════════════════════════════════════════════
def block_grid(b, face, mask, shape="straight", rot=None):
    """(block, face, mask[, shape, rot]) → 16×16 hex 网格（kit.face / sp_face / render.tex_sp 口径）。"""
    if b["kind"] == "kit":
        return T.kit_face(b["pid"], b["fin"], face, mask, shape)
    if b["shape_kind"] == "special":
        return T.sp_tex_grid(b["p"], face, mask, shape, rot or 0)
    return T.sp_face(b["p"], face, mask)


# ═══════════════════════════════════════════════════════════════════════════
# 构建（纯内存；幂等基础）
# ═══════════════════════════════════════════════════════════════════════════
def build_lang_entries(blocks):
    """返回 {'zh_cn.json': [(key,val)...], 'en_us.json': [...]}（稳定顺序）。"""
    out = {"zh_cn.json": [], "en_us.json": []}
    for b in blocks:
        bid = b["bid"]
        zh, en = LANG_NAME_OVERRIDE.get(bid, (b["zh"], b["en"]))
        for fn, val in (("zh_cn.json", zh), ("en_us.json", en)):
            out[fn].append(("block.unit_operations." + bid, val))
            out[fn].append(("item.unit_operations." + bid, val))
    return out


def build_all():
    blocks = catalog()
    validate_catalog(blocks)

    files = {}
    maxlums = {}
    state_models = {}      # bid -> {model_name: bytes}
    model_by_masks = {}    # bid -> {masks_tuple: model_name}
    blockstates = {}       # bid -> dict
    base_models = {}       # bid -> bytes

    cls_cnt = Counter()
    tex_n = 0
    n_state_models = 0
    n_variants = 0

    for b in blocks:
        bid = b["bid"]
        conn = b["conn"]
        facing = b["facing"]
        shapes = b["shapes"]
        shape_kind = b["shape_kind"]
        is_spec_shape = shape_kind == "special"
        has_shape = shape_kind == "dg"
        boxes = b["p"]["boxes"]

        block_tex_jobs = set()   # (shape, rot, face, mask) for special shape parts

        # 0) 盒表 → elements（按形状；无 shape 的件只有 straight 一套）
        if is_spec_shape:
            elem_cache = {}

            def spec_elements(shape, rot):
                k = (shape, int(rot) % 4)
                if k not in elem_cache:
                    elem_cache[k] = model_elements(b, shape, k[1])
                return elem_cache[k]

            elements_by_shape = {}
        else:
            elements_by_shape = {sh: model_elements(b, sh) for sh in shapes}

        # 1) 贴图：既有件仅生成模型实际用到的 (shape, face, mask)；
        #    拼形件在状态模型处收集 (shape, rot, face, mask) 精确去重后生成。
        if not is_spec_shape:
            for sh in shapes:
                for face in FACES:
                    for mask in T.legal_masks(conn, face):
                        label = tex_name(bid, face, mask, sh)
                        g = block_grid(b, face, mask, sh)
                        im = to_im(g, label)
                        mx = im_max(im)
                        assert mx <= MAXLUM, "%s 亮部 %d > %d" % (label, mx, MAXLUM)
                        maxlums[label + ".png"] = mx
                        files[os.path.join(TEXDIR, label + ".png")] = png_bytes(im)
                        tex_n += 1

        # 2) 基础模型（straight/single 盒表 + 全 mask 0 = 孤立外观）
        if is_spec_shape:
            base_json = build_model(bid, spec_elements("single", 0),
                                    (0, 0, 0, 0, 0, 0), "single", 0)
        else:
            base_json = build_model(bid, elements_by_shape["straight"], (0, 0, 0, 0, 0, 0))
        base_bytes = json_bytes(base_json)
        base_models[bid] = base_bytes
        files[os.path.join(BLOCK_MODELDIR, bid + ".json")] = base_bytes

        # 3) 状态模型 + blockstate
        variants = {}
        by_masks = {}
        sm = {}
        if is_spec_shape:
            base_key = ("single", 0, (0, 0, 0, 0, 0, 0))

            def special_state(name, code, f, body_y):
                shape, rot = T.shape_for_conn(code, b["p"]["shape_boxes"])
                # canonical 盒表 = facing=north / shape_rot=0；模型本地位形要扣掉 facing
                # （模型预旋 shape_rot - facing，blockstate 再加 y=90*facing ⇒ 世界总旋转
                #  恒为世界外露 mask 推得的世界 shape_rot，任意朝向一致）。
                mrot = (rot - f) % 4 if facing else rot
                masks = T.masks_for(conn, f, code)
                k = (shape, mrot, masks)
                nm = by_masks.get(k)
                if nm is None:
                    if k == base_key:
                        nm = bid
                    elif facing:
                        nm = "%s_%s_r%d_f%d_c%02d" % (bid, shape, mrot, f, code)
                    else:
                        nm = "%s_%s_r%d_c%02d" % (bid, shape, mrot, code)
                    by_masks[k] = nm
                    if nm != bid:
                        sm[nm] = json_bytes(build_model(
                            bid, spec_elements(shape, mrot), masks, shape, mrot))
                    for fi, fc in enumerate(FACES):
                        block_tex_jobs.add((shape, mrot, fc, masks[fi]))
                if body_y:
                    variants[name] = {
                        "model": "unit_operations:block/" + nm, "y": 90 * f}
                else:
                    variants[name] = {"model": "unit_operations:block/" + nm}

            if facing:
                cls_cnt["special_shape_facing"] += 1
                for f in range(4):
                    for code in range(64):
                        special_state(variant_key(code, f), code, f, True)
            else:
                cls_cnt["special_shape"] += 1
                for code in range(64):
                    special_state(variant_key(code), code, 0, False)

            for sh, rt, fc, mask in sorted(block_tex_jobs):
                label = tex_name(bid, fc, mask, sh, rt)
                g = T.sp_tex_grid(b["p"], fc, mask, sh, rt)
                im = to_im(g, label)
                mx = im_max(im)
                assert mx <= MAXLUM, "%s 亮部 %d > %d" % (label, mx, MAXLUM)
                maxlums[label + ".png"] = mx
                files[os.path.join(TEXDIR, label + ".png")] = png_bytes(im)
                tex_n += 1
        elif not facing and not conn:
            cls_cnt["single"] += 1
            variants[""] = {"model": "unit_operations:block/" + bid}
        elif facing and not conn:
            cls_cnt["facing"] += 1
            for f, fname in enumerate(FACINGS):
                variants["facing=" + fname] = {
                    "model": "unit_operations:block/" + bid, "y": 90 * f}
        elif conn and not facing:
            cls_cnt["conn"] += 1
            for code in range(64):
                masks = T.masks_for(conn, 0, code)
                name = by_masks.get(masks)
                if name is None:
                    name = "%s_c%02d" % (bid, code)
                    by_masks[masks] = name
                    sm[name] = json_bytes(
                        build_model(bid, elements_by_shape["straight"], masks))
                variants[variant_key(code)] = {
                    "model": "unit_operations:block/" + name}
        elif has_shape:   # facing + conn + shape（折板顶 5 形状）
            cls_cnt["facing_conn_shape"] += 1
            for sh in shapes:
                elements = elements_by_shape[sh]
                for f in range(4):
                    for code in range(64):
                        masks = T.masks_for(conn, f, code)
                        key = (sh, masks)
                        name = by_masks.get(key)
                        if name is None:
                            if sh == "straight":
                                name = "%s_f%d_c%02d" % (bid, f, code)
                            else:
                                name = "%s_%s_f%d_c%02d" % (bid, sh, f, code)
                            by_masks[key] = name
                            sm[name] = json_bytes(
                                build_model(bid, elements, masks, sh))
                        variants[variant_key(code, f, sh)] = {
                            "model": "unit_operations:block/" + name, "y": 90 * f}
        else:   # facing + conn
            cls_cnt["facing_conn"] += 1
            elements = elements_by_shape["straight"]
            for f in range(4):
                for code in range(64):
                    masks = T.masks_for(conn, f, code)
                    name = by_masks.get(masks)
                    if name is None:
                        name = "%s_f%d_c%02d" % (bid, f, code)
                        by_masks[masks] = name
                        sm[name] = json_bytes(build_model(bid, elements, masks))
                    variants[variant_key(code, f)] = {
                        "model": "unit_operations:block/" + name, "y": 90 * f}
        state_models[bid] = sm
        model_by_masks[bid] = by_masks
        for name, data in sm.items():
            files[os.path.join(BLOCK_MODELDIR, name + ".json")] = data
        n_state_models += len(sm)
        n_variants += len(variants)
        blockstates[bid] = {"variants": variants}
        files[os.path.join(BLOCKSTATEDIR, bid + ".json")] = json_bytes(
            blockstates[bid])

        # 4) 物品模型 / 掉落表
        files[os.path.join(ITEM_MODELDIR, bid + ".json")] = json_bytes(item_model(bid))
        files[os.path.join(LOOTDIR, bid + ".json")] = json_bytes(loot_table(bid))

    lang_entries = build_lang_entries(blocks)
    for fn, entries in lang_entries.items():
        assert len(entries) == EXPECTED_TOTAL * 2, (fn, len(entries))
        assert len({k for k, _v in entries}) == len(entries), fn

    plan = dict(
        files=files,
        maxlums=maxlums,
        blocks=blocks,
        state_models=state_models,
        model_by_masks=model_by_masks,
        blockstates=blockstates,
        base_models=base_models,
        lang_entries=lang_entries,
        stats=dict(tex_n=tex_n, n_state_models=n_state_models,
                   n_variants=n_variants, cls=dict(cls_cnt)),
    )
    return plan


# ═══════════════════════════════════════════════════════════════════════════
# lang：末尾插入缺失键（不改写既有内容；键齐全时不动文件）
# ═══════════════════════════════════════════════════════════════════════════
def lang_append_text(raw, entries, fn):
    """在 raw（已有 JSON 文本）末尾 `}` 前只插入缺失键；返回 (new_text, inserted_keys)。

    保留 raw 中已有字节不动（不重排），仅在最后一条键值后追加 `,` + 新行。
    """
    data = json.loads(raw)
    missing = [(k, v) for k, v in entries if k not in data]
    if not missing:
        return raw, []
    stripped = raw.rstrip()
    assert stripped.endswith("}"), fn
    idx = len(stripped) - 1
    body = stripped[:idx].rstrip()
    sep = "" if body.endswith("{") else ","
    lines = []
    for k, v in missing:
        lines.append("  %s: %s" % (json.dumps(k, ensure_ascii=False),
                                   json.dumps(v, ensure_ascii=False)))
    new_text = body + sep + "\n" + ",\n".join(lines) + "\n}\n"
    # 复核：新文本可解析且既有键值未被改动
    new_data = json.loads(new_text)
    assert new_data == dict(data, **{k: v for k, v in missing}), fn
    return new_text, [k for k, _v in missing]


def update_lang(plan):
    inserted = {}
    for fn, entries in plan["lang_entries"].items():
        path = os.path.join(LANGDIR, fn)
        assert os.path.isfile(path), "缺 lang 文件: " + path
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        new_text, added = lang_append_text(raw, entries, fn)
        if added:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new_text)
        inserted[fn] = added
    return inserted


# ═══════════════════════════════════════════════════════════════════════════
# 读盘后校验
# ═══════════════════════════════════════════════════════════════════════════
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_variant_code(key):
    """变体键（cd,ce,cn,cs,cu,cw 六项齐全）→ code；否则 None。"""
    parts = key.split(",")
    if len(parts) != 6:
        return None
    got = {}
    for part in parts:
        if "=" not in part:
            return None
        k, v = part.split("=", 1)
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


def _prefixed(names):
    return {fn for fn in names if fn.startswith(PREFIXES)}


def validate_all(plan):
    files = plan["files"]
    blocks = plan["blocks"]

    # 1) 贴图：v5k_/v5s_ 集合一致、16×16、通道 ≤238
    expected_tex = {os.path.basename(p) for p in files
                    if os.path.dirname(p) == TEXDIR and p.endswith(".png")}
    on_disk_tex = _prefixed(fn for fn in os.listdir(TEXDIR) if fn.endswith(".png"))
    assert on_disk_tex == expected_tex, (
        "v5 贴图集合不一致: 多 %s / 缺 %s"
        % (sorted(on_disk_tex - expected_tex)[:8], sorted(expected_tex - on_disk_tex)[:8]))
    assert len(expected_tex) == plan["stats"]["tex_n"]
    for fn in sorted(on_disk_tex):
        im = Image.open(os.path.join(TEXDIR, fn))
        assert im.size == (16, 16), (fn, im.size)
        assert im_max(im) <= MAXLUM, fn

    # 2) 模型集合一致
    expected_models = {os.path.basename(p) for p in files
                       if os.path.dirname(p) == BLOCK_MODELDIR and p.endswith(".json")}
    on_disk_models = _prefixed(fn for fn in os.listdir(BLOCK_MODELDIR)
                               if fn.endswith(".json"))
    assert on_disk_models == expected_models, (
        "v5 模型集合不一致: 多 %s / 缺 %s"
        % (sorted(on_disk_models - expected_models)[:8],
           sorted(expected_models - on_disk_models)[:8]))

    # 3) 逐件：基础模型 / 物品模型 / 掉落表 / blockstate
    n_variants = 0
    model_files_checked = set()
    for b in blocks:
        bid = b["bid"]
        conn = b["conn"]
        facing = b["facing"]
        shape_kind = b["shape_kind"]
        is_spec = shape_kind == "special"
        has_shape = shape_kind == "dg"

        # 3a) 基础模型
        m = load_json(os.path.join(BLOCK_MODELDIR, bid + ".json"))
        assert m == json.loads(plan["base_models"][bid]), "基础模型不符: " + bid
        assert m.get("parent") in ("block/block", "minecraft:block/block"), bid
        assert m.get("ambientocclusion") is False, bid
        assert m["textures"]["particle"] == m["textures"]["north"], bid
        assert len(m["elements"]) == len(model_elements(
            b, "single" if is_spec else "straight")), bid
        for el in m["elements"]:
            assert 1 <= len(el["faces"]) <= 6, (bid, el)
            for face, body in el["faces"].items():
                assert face in FACES and body["texture"] == "#" + face, (bid, face)
                uv = body["uv"]
                assert len(uv) == 4 and all(0 <= v <= 16 for v in uv), (bid, face, uv)
        for f in FACES:
            ref = m["textures"][f]
            assert ref.startswith("unit_operations:block/"), (bid, f, ref)
            png = ref.split("/")[-1] + ".png"
            assert os.path.isfile(os.path.join(TEXDIR, png)), (bid, f, png)
        model_files_checked.add(bid + ".json")

        # 3b) 物品模型 / 掉落表
        assert load_json(os.path.join(ITEM_MODELDIR, bid + ".json")) == item_model(bid), bid
        assert load_json(os.path.join(LOOTDIR, bid + ".json")) == loot_table(bid), bid

        # 3c) blockstate + 状态模型
        bspath = os.path.join(BLOCKSTATEDIR, bid + ".json")
        bs = load_json(bspath)
        assert list(bs.keys()) == ["variants"], bspath
        assert bs == plan["blockstates"][bid], "blockstate 与生成结果不符: " + bspath
        variants = bs["variants"]
        n_variants += len(variants)
        sm = plan["state_models"][bid]
        by_masks = plan["model_by_masks"][bid]
        seen_codes = set()

        def check_state_variant(key, body, f, code, shape="straight"):
            masks = T.masks_for(conn, f, code)
            if is_spec:
                sh_, rt_ = T.shape_for_conn(code, b["p"]["shape_boxes"])
                mrot_ = (rt_ - f) % 4 if facing else rt_
                lookup = (sh_, mrot_, masks)
                tshape, trot = sh_, mrot_
            elif has_shape:
                lookup = (shape, masks)
                tshape, trot = shape, None
            else:
                lookup = masks
                tshape, trot = "straight", None
            want_name = by_masks.get(lookup)
            assert want_name is not None, (bid, key)
            want = {"model": "unit_operations:block/" + want_name}
            if facing:
                want["y"] = 90 * f
            assert body == want, (bid, key, body, want)
            mfile = os.path.join(BLOCK_MODELDIR, want_name + ".json")
            assert os.path.isfile(mfile), mfile
            if want_name + ".json" not in model_files_checked:
                doc = load_json(mfile)
                assert doc == json.loads(sm[want_name]), mfile
                # 形状模型：盒数按该形状盒表（拼形件按 shape_rot 旋转后，穿模消解后）；每面贴图取自该形状 + 该面 mask
                nb = len(model_elements(b, tshape, trot or 0))
                assert len(doc["elements"]) == nb, (mfile, tshape, trot)
                for fi, face in enumerate(FACES):
                    ref = doc["textures"][face]
                    assert ref == "unit_operations:block/" + tex_name(
                        bid, face, masks[fi], tshape, trot), (mfile, face, ref)
                    png = ref.split("/")[-1] + ".png"
                    assert os.path.isfile(os.path.join(TEXDIR, png)), (mfile, face, png)
                model_files_checked.add(want_name + ".json")

        if is_spec:
            if facing:
                assert len(variants) == 256, bid
                seen_fc = set()
                for key, body in variants.items():
                    assert ",facing=" in key, (bid, key)
                    fname = key.rsplit(",facing=", 1)[-1]
                    assert fname in FACINGS, (bid, key)
                    f = FACINGS.index(fname)
                    code = parse_variant_code(key.rsplit(",facing=", 1)[0])
                    assert code is not None and (f, code) not in seen_fc, (bid, key)
                    assert key == variant_key(code, f), (bid, key)
                    seen_fc.add((f, code))
                    check_state_variant(key, body, f, code)
                assert seen_fc == {(f, c) for f in range(4) for c in range(64)}, bid
            else:
                assert len(variants) == 64, bid
                for key, body in variants.items():
                    assert "facing" not in key, (bid, key)
                    code = parse_variant_code(key)
                    assert code is not None and code not in seen_codes, (bid, key)
                    assert key == variant_key(code), (bid, key)
                    seen_codes.add(code)
                    check_state_variant(key, body, 0, code)
                assert seen_codes == set(range(64)), bid
        elif not facing and not conn:
            assert list(variants.keys()) == [""], bid
            assert variants[""] == {"model": "unit_operations:block/" + bid}, bid
        elif facing and not conn:
            assert len(variants) == 4, bid
            for f, fname in enumerate(FACINGS):
                body = variants.get("facing=" + fname)
                assert body == {"model": "unit_operations:block/" + bid,
                                "y": 90 * f}, (bid, fname, body)
        elif conn and not facing:
            assert len(variants) == 64, bid
            for key, body in variants.items():
                assert "facing" not in key, (bid, key)
                code = parse_variant_code(key)
                assert code is not None and code not in seen_codes, (bid, key)
                seen_codes.add(code)
                check_state_variant(key, body, 0, code)
            assert seen_codes == set(range(64)), bid
        elif has_shape:
            assert facing and conn, bid
            assert len(variants) == 4 * 64 * len(b["shapes"]), bid
            seen_fcs = set()
            for key, body in variants.items():
                assert ",facing=" in key and ",shape=" in key, (bid, key)
                head, sh = key.rsplit(",shape=", 1)
                assert sh in b["shapes"], (bid, key)
                head2, fname = head.rsplit(",facing=", 1)
                assert fname in FACINGS, (bid, key)
                f = FACINGS.index(fname)
                code = parse_variant_code(head2)
                assert code is not None and (f, code, sh) not in seen_fcs, (bid, key)
                assert key == variant_key(code, f, sh), (bid, key)
                seen_fcs.add((f, code, sh))
                check_state_variant(key, body, f, code, sh)
            assert seen_fcs == {(f, c, sh) for f in range(4) for c in range(64)
                                for sh in b["shapes"]}, bid
            assert {sh for (sh, _m) in by_masks} == set(b["shapes"]), bid
        else:
            assert len(variants) == 256, bid
            seen_fc = set()
            for key, body in variants.items():
                assert ",facing=" in key, (bid, key)
                fname = key.rsplit(",facing=", 1)[-1]
                assert fname in FACINGS, (bid, key)
                f = FACINGS.index(fname)
                code = parse_variant_code(key.rsplit(",facing=", 1)[0])
                assert code is not None and (f, code) not in seen_fc, (bid, key)
                seen_fc.add((f, code))
                check_state_variant(key, body, f, code)
            assert seen_fc == {(f, c) for f in range(4) for c in range(64)}, bid

        # 状态模型文件齐全（本件）
        for name in sm:
            assert os.path.isfile(os.path.join(BLOCK_MODELDIR, name + ".json")), name
    assert model_files_checked == expected_models, (
        sorted(expected_models - model_files_checked)[:8],
        sorted(model_files_checked - expected_models)[:8])
    assert n_variants == plan["stats"]["n_variants"], (n_variants, plan["stats"]["n_variants"])

    # 4) lang：EXPECTED_TOTAL × 2 键 × 中英齐全且值符合
    lang_entries = plan["lang_entries"]
    for fn, entries in lang_entries.items():
        data = load_json(os.path.join(LANGDIR, fn))
        assert isinstance(data, dict), fn
        for k, v in entries:
            assert k in data, "缺 lang 键: %s %s" % (fn, k)
            assert data[k] == v, (fn, k, data[k], v)
        n_block = sum(1 for k in data if k.startswith("block.unit_operations.v5"))
        n_item = sum(1 for k in data if k.startswith("item.unit_operations.v5"))
        assert n_block >= EXPECTED_TOTAL and n_item >= EXPECTED_TOTAL, (fn, n_block, n_item)


# ═══════════════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════════════
def main():
    for d in (TEXDIR, BLOCK_MODELDIR, ITEM_MODELDIR, BLOCKSTATEDIR, LOOTDIR, LANGDIR):
        assert os.path.isdir(d), "缺目录: " + d

    # 1) 构建两次 → 断言确定性
    plan = build_all()
    plan2 = build_all()
    assert plan["files"] == plan2["files"], "两次构建字节不一致（生成器不确定）"
    assert plan["lang_entries"] == plan2["lang_entries"], "lang 表两次构建不一致"
    assert plan["stats"] == plan2["stats"], "统计两次构建不一致"
    files = plan["files"]

    # 2) 清理 v5k_/v5s_ 旧残留（只动同前缀且不在本次 files 的文件）
    expected_paths = set(files)
    removed = []
    for d, ext in ((TEXDIR, ".png"), (BLOCK_MODELDIR, ".json"),
                   (ITEM_MODELDIR, ".json"), (BLOCKSTATEDIR, ".json"),
                   (LOOTDIR, ".json")):
        for fn in sorted(os.listdir(d)):
            if not fn.startswith(PREFIXES) or not fn.endswith(ext):
                continue
            path = os.path.join(d, fn)
            if path not in expected_paths:
                os.remove(path)
                removed.append(os.path.relpath(path, ROOT).replace("\\", "/"))

    # 3) 写盘（只写内容不同的）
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

    # 4) lang 追加（只补缺键；第二次运行应 0 插入）
    inserted = update_lang(plan)

    # 5) 重新读盘 → 全量校验
    validate_all(plan)

    # 6) manifest
    manifest = hashlib.sha256()
    for path in sorted(files):
        with open(path, "rb") as f:
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            manifest.update(rel.encode("utf-8") + b"\0" + f.read())

    st = plan["stats"]
    n_tex = sum(1 for p in files if p.endswith(".png"))
    n_base = len(plan["blocks"])
    n_state = st["n_state_models"]
    n_item = sum(1 for p in files if os.path.dirname(p) == ITEM_MODELDIR)
    n_bs = sum(1 for p in files if os.path.dirname(p) == BLOCKSTATEDIR)
    n_loot = sum(1 for p in files if os.path.dirname(p) == LOOTDIR)
    print("v5 blocks assets (%d blocks: kit %d + special %d):"
          % (EXPECTED_TOTAL, EXPECTED_KIT, EXPECTED_SPECIAL))
    print("  classes    : single %d / facing %d / conn %d / facing+conn %d / facing+conn+shape %d / special_shape %d / special_shape_facing %d"
          % (st["cls"].get("single", 0), st["cls"].get("facing", 0),
             st["cls"].get("conn", 0), st["cls"].get("facing_conn", 0),
             st["cls"].get("facing_conn_shape", 0),
             st["cls"].get("special_shape", 0),
             st["cls"].get("special_shape_facing", 0)))
    print("  textures   : %d (16x16 RGB, channels <= %d: %d)"
          % (n_tex, MAXLUM, max(plan["maxlums"].values())))
    print("  models     : %d new (%d base + %d state + %d item)"
          % (n_base + n_state + n_item, n_base, n_state, n_item))
    print("  blockstates: %d files / %d variants" % (n_bs, st["n_variants"]))
    print("  loot tables: %d" % n_loot)
    print("  lang       : inserted zh=%d en=%d (target %d keys each)"
          % (len(inserted.get("zh_cn.json", [])), len(inserted.get("en_us.json", [])),
             EXPECTED_TOTAL * 2))
    print("  removed stale: %d %s" % (len(removed), removed[:8]))
    print("  written: %d files, unchanged: %d files" % (len(written), len(unchanged)))
    print("  manifest sha256:", manifest.hexdigest())


if __name__ == "__main__":
    main()
