#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_endgame_machine_recipes.py —— 终局奇观 36 条 machine_recipe + 6 条中控台 craft + 4 条 Create

数据真值：预览/终局材料与奇观-20261228/impl_data.md §4.2 / §4.6；
  2026-12-30 基岩合金加码包 + 工艺审计（见 预览/基岩合金工艺审计-20261230/工艺依据表.md）。
  · 36 条 unit_operations:machine_recipe（6 台奇观 + 冶金烧结/电弧/车床）
  · 6 条 create:mechanical_crafting 中控台合成（pattern SCS / PHP / MAM）
  · 4 条 Create 配方（milling / mixing / compacting；含工艺审计迁移的 press_compact /
    mill_sic_whisker→machine_recipe / make_re_grain_refiner）

幂等：同内容不重写。跑法：python 工具/gen_endgame_machine_recipes.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import console_craft_defs as ccd  # 2026-12-29 中控台统一真值源（工具/console_craft_defs.py）
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")

UO = "unit_operations:"
MC = "minecraft:"
NL = None  # 无热（"heat": "—"）

# (id, machine, items_in[(id,count)], fluids_in[(id,amount)], gases_in[(id,amount)],
#  items_out[(id,count)], fluids_out[(id,amount)], ticks, fe, stress, heat)
MACHINE_RECIPES = [
    # ── A 前期 ──
    ("sinter_tungsten_carbide", "sintering_furnace",
     [(UO + "tungsten_powder", 2), (UO + "graphite_powder", 2)], [], [],
     [(UO + "tungsten_carbide", 2)], [], 200, 24000, 48, "高温"),
    ("metal_iridium_reduce", "vacuum_arc_furnace",
     [(UO + "precious_metal_concentrate", 2)], [],
     [(UO + "hydrogen", 2000)],
     [(UO + "iridium_ingot", 1)], [], 200, 24000, 64, "高温"),
    # 2026-12-30 基岩合金加码包：4 料预烧 → 复合配料×2 → 硬质相复合粉×2
    ("sinter_hard_phase_blend", "sintering_furnace",
     [(UO + "composite_feed", 2)], [], [],
     [(UO + "hard_phase_blend", 2)], [], 200, 24000, 48, "高温"),
    # ── A2 基岩合金加码包（2026-12-30）新配方 ──
    # 工艺审计 2026-12-30：碳化硅晶须是高温气相/再结晶生长产物，不是把块体 SiC 机械磨碎
    # 能得到的；mill_sic_whisker 保留 recipe id（研究树 unlock 引用），改真空烧结炉高温 +
    # 氩气保护（1600–1800 ℃ 再结晶生长，VS 机制），不再用 Create 粉碎。
    ("mill_sic_whisker", "sintering_furnace",
     [(UO + "silicon_carbide", 1)], [], [(UO + "argon", 1000)],
     [(UO + "sic_whisker", 2)], [], 240, 28800, 48, "高温"),
    ("arc_silicon_carbide", "vacuum_arc_furnace",
     [(MC + "quartz_block", 2), (UO + "graphite_powder", 2)], [], [],
     [(UO + "silicon_carbide", 2)], [], 200, 24000, 64, "高温"),
    ("arc_special_steel", "vacuum_arc_furnace",
     [(UO + "high_purity_iron_ingot", 4), (UO + "chromium_ingot", 1),
      (UO + "tungsten_powder", 1), (UO + "graphite_powder", 1)], [], [],
     [(UO + "special_steel_ingot", 2)], [], 240, 36000, 64, "高温"),
    ("sinter_special_steel", "sintering_furnace",
     [(UO + "special_steel_ingot", 1)], [], [],
     [(UO + "special_steel_billet", 1)], [], 200, 16000, 48, "高温"),
    ("lathe_special_steel_part", "lathe",
     [(UO + "special_steel_billet", 1)], [(UO + "coolant", 250)], [],
     [(UO + "special_steel_part", 2)], [], 100, 6000, 32, "—"),
    ("sinter_composite_billet", "sintering_furnace",
     [(UO + "composite_green_compact", 2)], [], [],
     [(UO + "composite_sintered_billet", 2)], [], 300, 48000, 64, "高温"),
    # ── B 分子重组仪 ──
    ("synthesize_artificial_star", "molecular_reassembler",
     [(UO + "nd_laser_rod", 1), (UO + "tungsten_ingot", 2)], [],
     [(UO + "hydrogen", 2000), (UO + "argon", 1000)],
     [(UO + "artificial_nether_star", 1)], [], 600, 480000, 128, "高温"),
    # ── C 虚空蒸馏塔 ──
    ("distill_void_star", "void_distillation_tower",
     [(UO + "artificial_nether_star", 1)], [], [],
     [], [(UO + "void_star_distillate", 2000), (UO + "void_residue", 250)],
     300, 48000, 48, "高温"),
    ("distill_bionic_breath", "void_distillation_tower",
     [], [(UO + "bionic_dragon_breath", 2000)], [],
     [], [(UO + "void_breath_distillate", 1000), (UO + "void_residue", 1000)],
     100, 16000, 32, "加热"),
    ("distill_vanilla_star_emergency", "void_distillation_tower",
     [(MC + "nether_star", 1)], [], [],
     [], [(UO + "void_star_distillate", 500), (UO + "void_residue", 50)],
     300, 48000, 48, "高温"),
    ("distill_vanilla_breath_emergency", "void_distillation_tower",
     [(MC + "dragon_breath", 1)], [], [],
     [(MC + "glass_bottle", 1)],
     [(UO + "void_breath_distillate", 250), (UO + "void_residue", 100)],
     100, 16000, 32, "加热"),
    # ── D 基岩合金熔铸炉熔下界合金 ──
    ("melt_liquid_netherite_debris", "bedrock_foundry",
     [(MC + "ancient_debris", 1)], [], [],
     [], [(UO + "liquid_netherite", 1000)], 240, 36000, 64, "高温"),
    ("melt_liquid_netherite_scrap", "bedrock_foundry",
     [(MC + "netherite_scrap", 1)], [], [],
     [], [(UO + "liquid_netherite", 1000)], 240, 36000, 64, "高温"),
    # 工艺审计 2026-12-30：原版下界合金锭 = 4 碎片 + 4 金锭，净下界合金量 = 4 份碎片
    # （1 碎片 = 1000 mB）⇒ 1 锭应熔出 4000 mB，与 scrap 配方一致（旧 5000 多算了 1 份）。
    ("melt_liquid_netherite_ingot", "bedrock_foundry",
     [(MC + "netherite_ingot", 1)], [], [],
     [], [(UO + "liquid_netherite", 4000)], 240, 36000, 64, "高温"),
    # ── E 超固态物质聚合场 ──
    # 2026-12-30 基岩合金加码包：硬质相复合粉×2 + 钴锭×1 → 烧结坯×2
    ("aggregate_artificial_bedrock", "aggregation_field",
     [(UO + "composite_sintered_billet", 2)],
     [(UO + "liquid_netherite", 1000)], [(UO + "argon", 1000)],
     [(UO + "artificial_bedrock", 2)], [], 600, 240000, 128, "高温"),
    # ── F 基岩合金熔铸（2026-12-30 加码：人工星×1 + 双馏分各 1000 mB；600 刻 / 300,000 FE / 128 SU）──
    ("cast_bedrock_alloy", "bedrock_foundry",
     [(UO + "artificial_bedrock", 2), (UO + "artificial_nether_star", 1)],
     [(UO + "void_star_distillate", 1000), (UO + "void_breath_distillate", 1000)], [],
     [(UO + "bedrock_alloy_ingot", 2)], [], 600, 300000, 128, "高温"),
    # ── G 空间压缩工厂 ──
    ("spatial_compress_bedrock_alloy_block", "spatial_compressor",
     [(UO + "bedrock_alloy_ingot", 9)], [(UO + "void_breath_distillate", 100)], [],
     [(UO + "bedrock_alloy_block", 1)], [], 100, 36000, 48, "—"),
    ("spatial_decompress_bedrock_alloy_block", "spatial_compressor",
     [(UO + "bedrock_alloy_block", 1)], [], [],
     [(UO + "bedrock_alloy_ingot", 9)], [], 60, 12000, 32, "—"),
    ("spatial_compress_gold_block", "spatial_compressor",
     [(MC + "gold_ingot", 9)], [(UO + "void_breath_distillate", 25)], [],
     [(MC + "gold_block", 1)], [], 60, 12000, 32, "—"),
    ("spatial_decompress_gold_block", "spatial_compressor",
     [(MC + "gold_block", 1)], [], [],
     [(MC + "gold_ingot", 9)], [], 40, 6000, 16, "—"),
    ("spatial_compress_iron_block", "spatial_compressor",
     [(MC + "iron_ingot", 9)], [(UO + "void_breath_distillate", 25)], [],
     [(MC + "iron_block", 1)], [], 60, 12000, 32, "—"),
    ("spatial_decompress_iron_block", "spatial_compressor",
     [(MC + "iron_block", 1)], [], [],
     [(MC + "iron_ingot", 9)], [], 40, 6000, 16, "—"),
    # ── H 基岩合金锻造台 9 件（2026-12-30 加码：追加特种钢件 护甲×2 / 工具×1）──
    # 2026-12-30 收尾：5 件工具原本只靠「锭数 + 特种钢件×1」区分，machine_recipe 按
    # inputEntryCount 降序 → id 字典序选择，导致 pickaxe/sword/hoe 被 axe/hoe 等遮蔽。
    # 每件工具加 1 个互不相同且与 4 件护甲（碳化钨/铱/碳-碳/人工基岩）也不重叠的
    # 区分料，使 9 条配方输入状态两两不构成覆盖。
    ("forge_bedrock_sword", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 2), (UO + "special_steel_part", 1),
      ("create:golden_sheet", 1)], [], [],
     [(UO + "bedrock_alloy_sword", 1)], [], 160, 48000, 64, "高温"),
    ("forge_bedrock_pickaxe", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 3), (UO + "special_steel_part", 1),
      ("create:iron_sheet", 1)], [], [],
     [(UO + "bedrock_alloy_pickaxe", 1)], [], 160, 48000, 64, "高温"),
    ("forge_bedrock_axe", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 3), (UO + "special_steel_part", 1),
      ("create:andesite_alloy", 1)], [], [],
     [(UO + "bedrock_alloy_axe", 1)], [], 160, 48000, 64, "高温"),
    ("forge_bedrock_shovel", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 1), (UO + "special_steel_part", 1),
      ("create:brass_sheet", 1)], [], [],
     [(UO + "bedrock_alloy_shovel", 1)], [], 100, 24000, 48, "高温"),
    ("forge_bedrock_hoe", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 2), (UO + "special_steel_part", 1),
      ("create:zinc_ingot", 1)], [], [],
     [(UO + "bedrock_alloy_hoe", 1)], [], 120, 36000, 64, "高温"),
    ("forge_bedrock_helmet", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 5), (UO + "tungsten_carbide", 1),
      (UO + "special_steel_part", 2)], [], [],
     [(UO + "bedrock_alloy_helmet", 1)], [], 160, 64000, 64, "高温"),
    ("forge_bedrock_chestplate", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 8), (UO + "iridium_ingot", 1),
      (UO + "special_steel_part", 2)], [], [],
     [(UO + "bedrock_alloy_chestplate", 1)], [], 240, 96000, 96, "高温"),
    ("forge_bedrock_leggings", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 7), (UO + "carbon_carbon", 1),
      (UO + "special_steel_part", 2)], [], [],
     [(UO + "bedrock_alloy_leggings", 1)], [], 240, 84000, 96, "高温"),
    ("forge_bedrock_boots", "bedrock_forge",
     [(UO + "bedrock_alloy_ingot", 4), (UO + "artificial_bedrock", 1),
      (UO + "special_steel_part", 2)], [], [],
     [(UO + "bedrock_alloy_boots", 1)], [], 120, 48000, 64, "高温"),
    # ── I 分子重组仪点石成金 / 铱兜底 ──
    ("reassemble_gold", "molecular_reassembler",
     [(MC + "deepslate", 32)],
     [(UO + "void_star_distillate", 100), (UO + "void_breath_distillate", 100)], [],
     [(MC + "gold_ingot", 1)], [], 240, 120000, 96, "高温"),
    # 2026-12-30 收尾：原第二馏分用 void_breath_distillate 1000，与 reassemble_gold
    # （星 100 + 息 100 + 深板岩 32）构成子集 → gold id 在前永远遮蔽 iridium。
    # 改第二馏分为虚空釜残 void_residue 1000（蒸馏副产，与 breath 互不重叠），两侧状态互不满足。
    ("reassemble_iridium", "molecular_reassembler",
     [(MC + "deepslate", 64)],
     [(UO + "void_star_distillate", 1000), (UO + "void_residue", 1000)], [],
     [(UO + "iridium_ingot", 1)], [], 800, 800000, 128, "高温"),
]

# 中控台合成：id、柜体 H、M（×2）、A（×2）
CONSOLE_CRAFTS = [
    ("craft_machine_console_aggregation_field", "aggregation_field",
     UO + "v4_cabinet_steel", UO + "hard_phase_blend", UO + "tungsten_carbide"),
    ("craft_machine_console_molecular_reassembler", "molecular_reassembler",
     UO + "v4_cabinet", UO + "nd_laser_rod", UO + "quartz_resonator"),
    ("craft_machine_console_void_distillation_tower", "void_distillation_tower",
     UO + "v4_cabinet", UO + "rare_earth_phosphor", UO + "quartz_resonator"),
    # 2026-12-28 WP-E 可达性修正：M 由 artificial_bedrock 改为 hard_phase_blend ——
    # 人工基岩只能由超固态物质聚合场产出，而聚合场配方吃液态下界合金（只能由本机熔出），
    # 若本机中控台也吃人工基岩会形成「聚合场 ↔ 熔铸炉」死锁（reachability 阻断）。
    ("craft_machine_console_bedrock_foundry", "bedrock_foundry",
     UO + "v4_cabinet_brick", UO + "hard_phase_blend", UO + "tungsten_carbide"),
    ("craft_machine_console_spatial_compressor", "spatial_compressor",
     UO + "v4_cabinet_steel", UO + "bedrock_alloy_ingot", "create:precision_mechanism"),
    ("craft_machine_console_bedrock_forge", "bedrock_forge",
     UO + "v4_cabinet_brick", UO + "bedrock_alloy_ingot", UO + "nickel_superalloy_ingot"),
]


# ── 基岩合金加码包（2026-12-30）：Create 搅拌 / 粉碎 / 压实 4 条 ──
# 工艺审计 2026-12-30：
#   · mill_sic_whisker 已迁真空烧结炉（高温晶须生长），不在此表。
#   · press_compact 原用 unit_operations:magnetic_press（磁场取向压机，专为钕铁硼取向
#     成型设计），对非磁性的 WC-Co 硬质相粉没有依据；改 create:compacting（常温模压/
#     压实，与 fab_press_cure_prepreg 同一类机械压机）。并改 2 压坯出 2（原 2→1 与下一
#     步 2→1 叠加会把整条粉冶链的 W/C/Ir/稀土与能耗放大 4 倍，违背质量守恒与 80:20 设计）。
#   · mix_composite_feed 保持 8 料→复合配料×2，配合压/烧 1:1 后每 2 锭恰为 1 炉搅拌
#     （WC2 + C-C2 + SiC 晶须1 + 粘结相1 + Ir1 + 细化剂1），即设计稿的 80:20 凝相配比。
#   · make_re_grain_refiner 原为化学池「加热、无液体、0 FE/t」的干粉混合；氧化镧+氧化铈
#     是干法预混/球磨成复合氧化物细化剂，改 create:mixing（机械干混，常温，无 FE）。
# (id, type, ingredients[(item, count)], results[(id, count)], processing_time)
CREATE_RECIPES = [
    ("mill_special_steel_binder", "create:milling",
     [(UO + "special_steel_ingot", 1)], [(UO + "special_steel_binder", 1)], 200),
    ("mix_composite_feed", "create:mixing",
     [(UO + "tungsten_carbide", 2), (UO + "carbon_carbon", 2),
      (UO + "sic_whisker", 1), (UO + "special_steel_binder", 1),
      (UO + "iridium_ingot", 1), (UO + "re_grain_refiner", 1)],
     [(UO + "composite_feed", 2)], 200),
    ("press_compact", "create:compacting",
     [(UO + "hard_phase_blend", 2)],
     [(UO + "composite_green_compact", 2)], 100),
    ("make_re_grain_refiner", "create:mixing",
     [(UO + "lanthanum_oxide", 1), (UO + "cerium_oxide", 1)],
     [(UO + "re_grain_refiner", 8)], 100),
]

# ── 磁压机专属配方（保留表；press_compact 已迁 Create 压实，当前无条目）──
# (id, input, input_count, result_id, result_count, processing_time, min_rpm)
PRESS_RECIPES = []


def create_recipe_json(rid, ctype, ingredients, results, processing_time):
    ing = []
    for iid, cnt in ingredients:
        ing.extend({"item": iid} for _ in range(cnt))
    res = []
    for iid, cnt in results:
        r = {"id": iid}
        if cnt != 1:
            r["count"] = cnt
        res.append(r)
    if ctype == "create:milling":
        return {"type": ctype, "ingredients": ing,
                "processing_time": processing_time, "results": res}
    return {"type": ctype, "ingredients": ing, "results": res,
            "processing_time": processing_time}


def press_recipe_json(rid, inp, input_count, result_id, result_count,
                      processing_time, min_rpm):
    return {
        "type": "unit_operations:magnetic_press",
        "input": {"item": inp},
        "input_count": input_count,
        "result": {"id": result_id, "count": result_count},
        "processing_time": processing_time,
        "min_rpm": min_rpm,
    }


def machine_recipe_json(rec):
    (rid, machine, items_in, fluids_in, gases_in,
     items_out, fluids_out, ticks, fe, stress, heat) = rec
    inputs = {}
    if items_in:
        inputs["items"] = [{"item": i, "count": c} for i, c in items_in]
    if fluids_in:
        inputs["fluids"] = [{"fluid": f, "amount": a} for f, a in fluids_in]
    if gases_in:
        inputs["gases"] = [{"gas": g, "amount": a} for g, a in gases_in]
    outputs = {}
    if items_out:
        outputs["items"] = [{"id": i, "count": c} for i, c in items_out]
    if fluids_out:
        outputs["fluids"] = [{"fluid": f, "amount": a} for f, a in fluids_out]
    doc = {
        "type": "unit_operations:machine_recipe",
        "machine": machine,
        "inputs": inputs,
        "outputs": outputs,
        "ticks": ticks,
        "fe": fe,
        "stress": stress,
        "heat": heat,
    }
    return doc


def console_craft_json(cid, mid, cabinet, m_item, a_item):
    doc = {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": {
            "A": {"item": a_item},
            "C": {"item": "create:copper_sheet"},
            "H": {"item": cabinet},
            "M": {"item": m_item},
            "P": {"item": UO + "control_pcb"},
            "S": {"item": UO + "v4_screen"},
        },
        "pattern": ["SCS", "PHP", "MAM"],
        "result": {"count": 1, "id": UO + "machine_console_" + mid},
        "show_notification": False,
    }
    return doc


def write_if_changed(path, doc):
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    cur = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
    if cur == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def validate(recs, crafts):
    ids = [r[0] for r in recs]
    if len(ids) != 36 or len(set(ids)) != 36:
        raise AssertionError("machine_recipe 应 36 条唯一（原 30 + 加码包 5 + 晶须迁入 1），实际 %d/%d"
                             % (len(ids), len(set(ids))))
    machines = {"aggregation_field", "molecular_reassembler", "void_distillation_tower",
                "bedrock_foundry", "spatial_compressor", "bedrock_forge",
                "sintering_furnace", "vacuum_arc_furnace", "lathe"}
    for rec in recs:
        (rid, machine, items_in, fluids_in, gases_in,
         items_out, fluids_out, ticks, fe, stress, heat) = rec
        if machine not in machines:
            raise AssertionError("%s 机器 id 非法: %s" % (rid, machine))
        if len(items_in) > 4:
            raise AssertionError("%s 物品输入超过 4 槽: %d" % (rid, len(items_in)))
        if len(set(f for f, _ in fluids_in)) > 2:
            raise AssertionError("%s 液体输入超过 2 罐: %s" % (rid, fluids_in))
        fluid_in_machines = {"molecular_reassembler", "void_distillation_tower",
                             "bedrock_foundry", "aggregation_field", "spatial_compressor",
                             "lathe"}
        fluid_out_machines = {"void_distillation_tower", "bedrock_foundry"}
        if len(fluids_in) and machine not in fluid_in_machines:
            raise AssertionError("%s 机器没有 FLUID_IN 口却吃液体" % rid)
        if len(fluids_in) > 2:
            raise AssertionError("%s 液体输入条目超过 2 罐" % rid)
        # 液体输出总容量（2 罐 × 4000，同 id 可跨罐；不同 id 各占罐）
        if fluids_out:
            if machine not in fluid_out_machines:
                raise AssertionError("%s 机器没有 FLUID_OUT 口却出液体" % rid)
            if len(fluids_out) > 2:
                raise AssertionError("%s 液体输出超过 2 罐" % rid)
            for f, a in fluids_out:
                if a > 8000:
                    raise AssertionError("%s 单液体输出 %d > 2×4000" % (rid, a))
            if len(fluids_out) == 2 and len(set(f for f, _ in fluids_out)) == 2:
                for f, a in fluids_out:
                    if a > 4000:
                        raise AssertionError("%s 双液输出单罐超过 4000: %s %d" % (rid, f, a))
        if heat not in ("—", "加热", "高温"):
            raise AssertionError("%s heat 非法: %s" % (rid, heat))
        if heat != "—" and fe <= 0:
            raise AssertionError("%s 有热要求但 fe <= 0" % rid)
        # 单输入液体 ≤ 4000×2；单输入气体 ≤ 4000×2
        if len(gases_in) > 2:
            raise AssertionError("%s 气体输入超过 2 罐" % rid)
        for g, a in gases_in:
            if a > 4000:
                raise AssertionError("%s 单种气体输入 %d > 4000" % (rid, a))
    cids = [c[0] for c in crafts]
    if len(cids) != 6 or len(set(cids)) != 6:
        raise AssertionError("中控台 craft 应 6 条唯一")
    for cid, mid, cab, m, a in crafts:
        if mid not in machines:
            raise AssertionError("craft %s mid 非法" % cid)
    # 加码包 3 条 Create + 1 条磁压机：id 唯一且不与既有冲突（交由 main 写盘）
    extra_ids = [c[0] for c in CREATE_RECIPES] + [p[0] for p in PRESS_RECIPES]
    if len(extra_ids) != 4 or len(set(extra_ids)) != 4 or set(extra_ids) & set(ids):
        raise AssertionError("加码包 Create / 磁压机 id 非法: %s" % extra_ids)
    for rid, ctype, ingredients, results, pt in CREATE_RECIPES:
        if ctype not in ("create:milling", "create:mixing", "create:compacting"):
            raise AssertionError("%s 类型非法: %s" % (rid, ctype))
        if pt <= 0 or not ingredients or not results:
            raise AssertionError("%s 配方字段非法" % rid)
    for rid, inp, cnt, res, rcnt, pt, rpm in PRESS_RECIPES:
        if cnt < 1 or rcnt < 1 or pt <= 0 or rpm < 0:
            raise AssertionError("%s 磁压机配方字段非法" % rid)


def main():
    validate(MACHINE_RECIPES, CONSOLE_CRAFTS)
    os.makedirs(RECIPE_DIR, exist_ok=True)
    written = 0
    for rec in MACHINE_RECIPES:
        path = os.path.join(RECIPE_DIR, rec[0] + ".json")
        if write_if_changed(path, machine_recipe_json(rec)):
            written += 1
    for craft in CONSOLE_CRAFTS:
        # 2026-12-29：中控台配方改由 console_craft_defs 统一维护（序列装配 + 独特起始料）
        path = os.path.join(RECIPE_DIR, craft[0] + ".json")
        if write_if_changed(path, ccd.build_console(craft[1])):
            written += 1
    for cr in CREATE_RECIPES:
        path = os.path.join(RECIPE_DIR, cr[0] + ".json")
        if write_if_changed(path, create_recipe_json(*cr)):
            written += 1
    for pr in PRESS_RECIPES:
        path = os.path.join(RECIPE_DIR, pr[0] + ".json")
        if write_if_changed(path, press_recipe_json(*pr)):
            written += 1
    print("endgame recipes: 36 machine_recipe + 6 console craft + 4 create + 0 magnetic_press；wrote %d files" % written)


if __name__ == "__main__":
    main()
