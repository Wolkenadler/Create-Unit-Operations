#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链 F3 · 全部配方 JSON 生成器（2026-11-21）
================================================

一次生成 ≈100 条配方，覆盖：
  A 上游硅（弧炉 → 区熔 → 直拉 → 切片 → 抛光 → 清洗 → 氧化）
  B 涂胶（首层 + 各档 2..N 层）
  C 前道（显影 / 刻蚀 / 去胶检测 / 钝化）
  D 后道（划片 / 贴片 / 键合 / 塑封 / 测试）
  E 掩膜线（电子束直写 / 显影 / 刻蚀 / 去胶 / 检测 / 贴膜）
  F 光刻胶化工与铬（化学池 11 条 + Create 搅拌 2 条 + 研磨 / 粉碎 / 压床 / 合成 6 条）
  G 后道材料 / 首块手搓 / 芯片用途（合成台 + Create 切割）
  H 废品回收（Create 研磨）

口径：
  * `unit_operations:process_station` 的字段名以
    `src/main/java/com/rog/unit_operations/recipe/ProcessStationRecipe.java`
    的 CODEC 为准；第一个 ingredient 是 subject，其余在工位输入格匹配。
  * 配料一律 `{"item": ...}`；`{"id": ...}` 只用于 results。
  * `chance` 是概率 0..1（缺省 1.0）。
  * 档位 / 层数 / 良品率读 `LithographyProcess` 的四张表（本脚本抄成常量，
    由 `工具/check_fab_recipes.py` 再与 Java 源文件逐项比对）。
  * 只写身份，不写刻数 / 流体量 / FE / 应力（那些在 StationBalance）。

跑法： python 工具/gen_fab_recipes.py
幂等： 维护 `工具/.gen_fab_recipes_manifest.json`；重跑只删除「上次产出、
       这次不再产出」的文件；另外顺带清理本波明令删除的 29 条旧配方。
"""

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "src", "main", "resources", "data",
                   "unit_operations", "recipe")
MANIFEST = os.path.join(HERE, ".gen_fab_recipes_manifest.json")

NS = "unit_operations"
KEYS = ("10um", "6um", "3um", "1um")

# 🔴 与 LithographyProcess.java 同步；check_fab_recipes.py 会逐项比对。
LAYERS = (1, 2, 3, 4)
DICE_PER_WAFER = (4, 6, 10, 16)  # F-06：3/1μm 档 8/12 → 10/16
INSPECT_YIELD = (0.98, 0.96, 0.94, 0.92)
TEST_YIELD = (0.98, 0.95, 0.90, 0.85)

# 本波明令删除的旧配方（27 条）。旧「13 条」的口径漏数了 ebeam 四档。
LEGACY_DELETE = (
    # 5 条错误的原版序列装配
    "sequenced_coat_wafer.json",
    "sequenced_chip_10um.json", "sequenced_chip_6um.json",
    "sequenced_chip_3um.json", "sequenced_chip_1um.json",
    # 旧涂胶
    "process_coat.json",
    # 旧工位配方 16 条（4 显影 + 4 刻蚀 + 4 封装 + 4 直写）
    "process_develop_10um.json", "process_develop_6um.json",
    "process_develop_3um.json", "process_develop_1um.json",
    "process_etch_10um.json", "process_etch_6um.json",
    "process_etch_3um.json", "process_etch_1um.json",
    "process_package_10um.json", "process_package_6um.json",
    "process_package_3um.json", "process_package_1um.json",
    "process_ebeam_10um.json", "process_ebeam_6um.json",
    "process_ebeam_3um.json", "process_ebeam_1um.json",
    # 被新配方替代的 5 条
    "mask_blank.json",
    "photoresist.json",
    "reticle_10um_handcraft.json",
    "silicon_from_quartz.json",
    "silicon_wafer_cutting.json",
    # 2026-12-28 终局材料与奇观：旧基岩合金配方被新机器配方取代（cast_bedrock_alloy /
    # spatial_compress_bedrock_alloy_block）。
    "fab_chem_bedrock_alloy.json",
    "fab_craft_bedrock_alloy_block.json",
)


# ── 小工具 ────────────────────────────────────────────────────────────────

def uo(short):
    """本模组物品 / 流体完整 id。"""
    return "%s:%s" % (NS, short)


def mc(short):
    """原版物品 / 流体完整 id。"""
    return "minecraft:" + short


def item(pid):
    """物品配料（🔴 只能是 item，不能是 id）。"""
    return {"item": pid}


def items(*pids):
    return [item(p) for p in pids]


def fluid(pid, amount):
    """Create 处理配方的流体配料（flat SizedFluidIngredient）。"""
    return {"type": "neoforge:single", "amount": amount, "fluid": pid}


def out(pid, count=1, chance=None):
    """Create 处理配方的产物（🔴 这里是 id，不是 item）。"""
    d = {"id": pid}
    if count != 1:
        d["count"] = count
    if chance is not None:
        d["chance"] = chance
    return d


def ps(station, ings, result, **kw):
    """一条 `unit_operations:process_station` 配方。

    kw 支持：result_count / byproduct / byproduct_count / fluid / chance /
    fail_result / chip_tier / tier / layer / tier_op / layer_op。
    只写调用方显式给出的可选字段；未给出的走 codec 缺省。
    """
    d = {
        "type": "unit_operations:process_station",
        "station": station,
        "ingredients": ings,
    }
    if "fluid" in kw:
        d["fluid"] = kw.pop("fluid")
    d["result"] = result
    if "result_count" in kw:
        d["result_count"] = kw.pop("result_count")
    if "byproduct" in kw:
        d["byproduct"] = kw.pop("byproduct")
    if "byproduct_count" in kw:
        d["byproduct_count"] = kw.pop("byproduct_count")
    if "chance" in kw:
        d["chance"] = kw.pop("chance")
    if "fail_result" in kw:
        d["fail_result"] = kw.pop("fail_result")
    if "chip_tier" in kw:
        d["chip_tier"] = kw.pop("chip_tier")
    if "tier" in kw:
        d["tier"] = kw.pop("tier")
    if "layer" in kw:
        d["layer"] = kw.pop("layer")
    if "tier_op" in kw:
        d["tier_op"] = kw.pop("tier_op")
    if "layer_op" in kw:
        d["layer_op"] = kw.pop("layer_op")
    if kw:
        raise ValueError("未知的 process_station 字段: %s" % sorted(kw))
    return d


def mixing(ings, results, heated=False, time=None):
    d = {"type": "create:mixing"}
    if heated:
        d["heat_requirement"] = "heated"
    d["ingredients"] = ings
    d["results"] = results
    if time is not None:
        d["processing_time"] = time
    return d


def chemistry_pool(item_ins=None, fluid_ins=None, gas_ins=None,
                   item_outs=None, fluid_outs=None, gas_outs=None,
                   heated=False, superheated=False, time=100,
                   fe=0, min_rpm=0.0, stress=0.0, priority=0):
    """一条 `unit_operations:chemistry_pool` 配方（字段顺序照化学池 JSON 写法）。

    item_ins  : [(物品 id, 件数), ...]
    fluid_ins : [(液体 id, mB), ...]
    gas_ins   : [(气体物种 id, mB), ...]
    item_outs : [(物品 id, 件数, 概率), ...]
    fluid_outs / gas_outs : [(流体/气体 id, mB), ...]
    """
    d = {"type": "unit_operations:chemistry_pool"}
    if item_ins:
        d["item_inputs"] = [
            {"ingredient": item(pid), "count": count}
            for pid, count in item_ins]
    if fluid_ins:
        d["fluid_inputs"] = [
            {"fluid": pid, "amount": amount} for pid, amount in fluid_ins]
    if gas_ins:
        d["gas_inputs"] = [
            {"fluid": pid, "amount": amount} for pid, amount in gas_ins]
    if item_outs:
        d["item_outputs"] = [
            {"id": pid, "count": count, "chance": chance}
            for pid, count, chance in item_outs]
    if fluid_outs:
        d["fluid_outputs"] = [
            {"fluid": pid, "amount": amount} for pid, amount in fluid_outs]
    if gas_outs:
        d["gas_outputs"] = [
            {"fluid": pid, "amount": amount} for pid, amount in gas_outs]
    d["processing_time"] = time
    d["fe_per_tick"] = fe
    d["min_rpm"] = min_rpm
    d["stress"] = stress
    if heated:
        d["heat_requirement"] = "heated"
    elif superheated:
        d["heat_requirement"] = "superheated"
    if priority:
        d["priority"] = priority
    return d


def milling(ings, results, time=200):
    return {
        "type": "create:milling",
        "ingredients": ings,
        "processing_time": time,
        "results": results,
    }


def crushing(ings, results, time=250):
    return {
        "type": "create:crushing",
        "ingredients": ings,
        "processing_time": time,
        "results": results,
    }


def pressing(ings, results):
    return {"type": "create:pressing", "ingredients": ings, "results": results}


def compacting(ings, results, heated=False, time=None):
    d = {"type": "create:compacting"}
    if heated:
        d["heat_requirement"] = "heated"
    d["ingredients"] = ings
    d["results"] = results
    if time is not None:
        d["processing_time"] = time
    return d


def machine_recipe(machine, item_ins=None, fluid_ins=None, gas_ins=None,
                   item_outs=None, fluid_outs=None, ticks=100, fe=0,
                   stress=32, heat="—"):
    """unit_operations:machine_recipe（如真空烧结炉高温碳化）。"""
    d = {"type": "unit_operations:machine_recipe", "machine": machine}
    ins = {}
    if item_ins:
        ins["items"] = [{"item": pid, "count": count} for pid, count in item_ins]
    if fluid_ins:
        ins["fluids"] = [{"fluid": pid, "amount": amount} for pid, amount in fluid_ins]
    if gas_ins:
        ins["gases"] = [{"gas": pid, "amount": amount} for pid, amount in gas_ins]
    if ins:
        d["inputs"] = ins
    outs = {}
    if item_outs:
        outs["items"] = [{"id": pid, "count": count} for pid, count in item_outs]
    if fluid_outs:
        outs["fluids"] = [{"fluid": pid, "amount": amount} for pid, amount in fluid_outs]
    d["outputs"] = outs
    d["ticks"] = ticks
    d["fe"] = fe
    d["stress"] = stress
    d["heat"] = heat
    return d


def mechanical_crafting(pattern, key, result, count=1):
    """一条 Create 机械合成配方（字段顺序照既有 craft_* 机械合成）。"""
    return {
        "type": "create:mechanical_crafting",
        "accept_mirrored": False,
        "category": "misc",
        "key": {k: key[k] for k in sorted(key)},
        "pattern": pattern,
        "result": {"count": count, "id": result},
        "show_notification": False,
    }


def cutting(ings, results, time=200):
    return {
        "type": "create:cutting",
        "ingredients": ings,
        "processing_time": time,
        "results": results,
    }


def blasting(ing, result, time=200, experience=0.1):
    return {
        "type": "minecraft:blasting",
        "category": "misc",
        "cookingtime": time,
        "experience": experience,
        "ingredient": ing,
        "result": result,
    }


def shaped(pattern, key, result, count=1):
    return {
        "type": "minecraft:crafting_shaped",
        "pattern": pattern,
        "key": key,
        "result": {"id": result, "count": count},
    }


def shapeless(ings, result, count=1):
    return {
        "type": "minecraft:crafting_shapeless",
        "ingredients": ings,
        "result": {"id": result, "count": count},
    }


# ── A. 上游硅（13 条）────────────────────────────────────────────────────

def build_upstream(files):
    # 2026-12-28 第 2 批：SiO₂ + 2C → Si + 2CO（原 石英×2 + 煤×1 缺碳且丢一半硅）。
    files["fab_arc_silicon.json"] = ps(
        "arc", items(mc("quartz"), mc("coal"), mc("coal")),
        uo("silicon_ingot"))
    files["fab_zone_purify.json"] = ps(
        "zone", items(uo("silicon_ingot")), uo("purified_silicon_ingot"),
        fail_result=uo("silicon_ingot"))
    files["fab_crystal_pull.json"] = ps(
        "crystal", items(uo("purified_silicon_ingot"), uo("seed_crystal")),
        uo("monocrystal_silicon_ingot"),
        byproduct=uo("seed_crystal"),
        fail_result=uo("purified_silicon_ingot"))
    # 2026-12-30 配方绕路审计：单晶硅锭 → 硅片×8 + 籽晶 是纯锯切，迁 Create 动力锯
    # （create:cutting，同 fab_cut_bond_wire；id / 产出不变，原 process_station saw 160 刻）。
    files["fab_saw_ingot.json"] = cutting(
        items(uo("monocrystal_silicon_ingot")),
        [out(uo("silicon_wafer"), 8), out(uo("seed_crystal"))], time=160)
    files["fab_polish_wafer.json"] = ps(
        "polish", items(uo("silicon_wafer"), uo("quartz_dust")),
        uo("polished_wafer"), fluid=mc("water"))
    files["fab_clean_wafer.json"] = ps(
        "clean", items(uo("polished_wafer")), uo("clean_wafer"),
        fluid=mc("water"))
    files["fab_oxidize_wafer.json"] = ps(
        "furnace", items(uo("clean_wafer")), uo("oxidized_wafer"),
        fluid=uo("oxygen"))
    # 2026-12-30 配方绕路审计：石英块 → 熔融石英是单输入单输出高温熔融（不耗氧），
    # 迁原版高炉烧炼（minecraft:blasting，cookingtime 200 同原站刻数）。
    files["fab_fused_silica.json"] = blasting(
        item(mc("quartz_block")),
        {"id": uo("fused_silica"), "count": 1}, time=200)
    files["fab_polish_substrate.json"] = ps(
        "polish", items(uo("fused_silica"), uo("quartz_dust")),
        uo("fused_silica_substrate"), fluid=mc("water"))
    files["fab_clean_substrate.json"] = ps(
        "clean", items(uo("fused_silica_substrate")),
        uo("cleaned_substrate"), fluid=mc("water"))
    files["fab_sputter_chromium.json"] = ps(
        "sputter", items(uo("cleaned_substrate"), uo("chromium_target")),
        uo("chromed_substrate"))
    files["fab_sputter_ar.json"] = ps(
        "sputter",
        items(uo("chromed_substrate"), uo("chromium_oxide_target")),
        uo("ar_coated_substrate"))
    files["fab_spin_mask_blank.json"] = ps(
        "spin", items(uo("ar_coated_substrate"), uo("e_beam_resist")),
        uo("mask_blank"))


# ── B. 涂胶（7 条）───────────────────────────────────────────────────────

def build_coat(files):
    # 首层：氧化硅片默认层号 0 → 1
    files["fab_spin_coat_first.json"] = ps(
        "spin", items(uo("oxidized_wafer"), uo("photoresist")),
        uo("coated_wafer"), tier_op="NONE", layer_op="NEXT")
    # 第 2 层起：每档从 layer=1 涂到 LAYERS[tier]-1
    for tier, key in enumerate(KEYS):
        for layer in range(1, LAYERS[tier]):
            name = "fab_spin_coat_%s_layer%d.json" % (key, layer)
            files[name] = ps(
                "spin",
                items(uo("patterned_wafer_" + key), uo("photoresist")),
                uo("coated_wafer"),
                layer=layer, tier_op="COPY", layer_op="NEXT")


# ── C. 前道（16 条）──────────────────────────────────────────────────────

def build_frontend(files):
    for tier, key in enumerate(KEYS):
        files["fab_develop_%s.json" % key] = ps(
            "develop", items(uo("exposed_wafer_" + key)),
            uo("developed_wafer_" + key),
            fluid=uo("sodium_hydroxide_solution"),
            tier_op="COPY", layer_op="COPY")
        # 2026-12-28 第 3 批：SiO₂ 图形转移用氢氟酸湿法刻蚀（氯气刻不动 SiO₂；掩膜铬膜刻蚀仍用氯气）。
        files["fab_etch_%s.json" % key] = ps(
            "etch", items(uo("developed_wafer_" + key)),
            uo("etched_wafer_" + key),
            fluid=uo("hydrofluoric_acid"),
            tier_op="COPY", layer_op="COPY")
        files["fab_strip_%s.json" % key] = ps(
            "strip", items(uo("etched_wafer_" + key)),
            uo("patterned_wafer_" + key),
            fluid=uo("oxygen"),
            chance=INSPECT_YIELD[tier],
            fail_result=uo("defective_wafer"),
            tier_op="COPY", layer_op="COPY")
        files["fab_passivate_%s.json" % key] = ps(
            "furnace", items(uo("patterned_wafer_" + key)),
            uo("passivated_wafer"),
            fluid=uo("oxygen"),
            layer=LAYERS[tier],
            tier_op="COPY", layer_op="NONE")


# ── D. 后道（11 条）──────────────────────────────────────────────────────
#
# 🔴 F5 提示（本波不改 Java，故先记在这里）：
#    施工图要求钝化 `tier_op: COPY`，但曝光 BE
#    （LithographyControllerBlockEntity#finishExposure）目前只把 `wafer_layer`
#    从涂胶晶圆复制到已曝光晶圆，**不写 `tech_tier`**。
#    ⇒ 沿 曝光 → 显影 → 刻蚀 → 去胶 → 钝化 传下来的 `passivated_wafer`
#    没有档位组件；下面划片配方的 `tier: T` 输入约束（以及测试配方）
#    在实机里不会命中。
#    F5 需要在曝光结算时按掩模版档位写 `tech_tier`（或用等价方案），
#    配方 JSON 这一层无需改动。

def build_backend(files):
    for tier, key in enumerate(KEYS):
        files["fab_dice_%s.json" % key] = ps(
            "saw", items(uo("passivated_wafer"), uo("dicing_tape")),
            uo("diced_die"),
            result_count=DICE_PER_WAFER[tier],
            tier=tier, tier_op="COPY")
    files["fab_die_attach.json"] = ps(
        "die_attach",
        items(uo("diced_die"), uo("die_attach"), uo("lead_frame")),
        uo("die_attached"), tier_op="COPY")
    files["fab_wire_bond.json"] = ps(
        "wire_bond", items(uo("die_attached"), uo("bond_wire")),
        uo("bonded_die"), tier_op="COPY")
    files["fab_mold.json"] = ps(
        "mold", items(uo("bonded_die"), uo("molding_compound")),
        uo("molded_chip"), tier_op="COPY")
    for tier, key in enumerate(KEYS):
        files["fab_test_%s.json" % key] = ps(
            "test", items(uo("molded_chip")), uo("chip_" + key),
            chance=TEST_YIELD[tier],
            fail_result=uo("defective_chip"),
            tier=tier)


# ── E. 掩膜线（15 条）────────────────────────────────────────────────────

def build_mask(files):
    for tier, key in enumerate(KEYS):
        files["fab_ebeam_%s.json" % key] = ps(
            "ebeam", items(uo("mask_blank")), uo("written_mask"),
            chip_tier=tier, tier_op="CHIP_TIER")
    files["fab_mask_develop.json"] = ps(
        "develop", items(uo("written_mask")), uo("developed_mask"),
        fluid=uo("sodium_hydroxide_solution"), tier_op="COPY")
    files["fab_mask_etch.json"] = ps(
        "etch", items(uo("developed_mask")), uo("etched_mask"),
        fluid=uo("chlorine"), tier_op="COPY")
    files["fab_mask_strip.json"] = ps(
        "strip", items(uo("etched_mask")), uo("stripped_mask"),
        fluid=uo("oxygen"), tier_op="COPY")
    for tier, key in enumerate(KEYS):
        files["fab_mask_inspect_%s.json" % key] = ps(
            "inspect", items(uo("stripped_mask")), uo("inspected_mask"),
            chance=INSPECT_YIELD[tier],
            fail_result=uo("defective_mask"),
            tier=tier, tier_op="COPY")
        files["fab_mask_pellicle_%s.json" % key] = ps(
            "pellicle", items(uo("inspected_mask"), uo("pellicle")),
            uo("reticle_" + key), tier=tier, tier_op="NONE")


# ── F. 光刻胶化工 / 铬（19 条：13 化学池 + 6 Create）────────────────────

def build_chemistry(files):
    # 63 煤 → 煤焦油（干馏，化学池）
    files["fab_chem_coal_tar.json"] = chemistry_pool(
        item_ins=[(mc("coal"), 1)],
        item_outs=[(uo("coal_tar"), 1, 1.0)],
        heated=True, time=100)
    # 64 煤焦油分馏 → 苯 + 萘 + 甲苯（化学池）
    files["fab_chem_benzene.json"] = chemistry_pool(
        item_ins=[(uo("coal_tar"), 1)],
        item_outs=[(uo("benzene"), 1, 1.0), (uo("naphthalene"), 1, 1.0),
                   (uo("toluene"), 1, 1.0)],
        time=100)
    # 65 苯 + 氯气 + 氢氧化钠溶液 → 苯酚（化学池）
    files["fab_chem_phenol.json"] = chemistry_pool(
        item_ins=[(uo("benzene"), 1)],
        fluid_ins=[(uo("sodium_hydroxide_solution"), 500)],
        gas_ins=[(uo("chlorine"), 500)],
        item_outs=[(uo("phenol"), 1, 1.0)])
    # 66 煤 + 水（合成气近似）→ 甲醇（化学池）
    files["fab_chem_methanol.json"] = chemistry_pool(
        item_ins=[(mc("coal"), 1)],
        fluid_ins=[(mc("water"), 1000)],
        item_outs=[(uo("methanol"), 1, 1.0)],
        heated=True, time=100)
    # 67 甲醇 + 氧气 → 甲醛（化学池）
    files["fab_chem_formaldehyde.json"] = chemistry_pool(
        item_ins=[(uo("methanol"), 1)],
        gas_ins=[(uo("oxygen"), 500)],
        item_outs=[(uo("formaldehyde"), 1, 1.0)],
        heated=True)
    # 68 苯酚 + 甲醛 → 酚醛树脂（化学池）
    files["fab_chem_novolak.json"] = chemistry_pool(
        item_ins=[(uo("phenol"), 1), (uo("formaldehyde"), 1)],
        item_outs=[(uo("novolak_resin"), 1, 1.0)],
        heated=True, time=100)
    # 69 萘 + 氧化铬 + 氧气 → 萘醌（化学池）
    files["fab_chem_naphthoquinone.json"] = chemistry_pool(
        item_ins=[(uo("naphthalene"), 1), (uo("chromium_oxide"), 1)],
        gas_ins=[(uo("oxygen"), 500)],
        item_outs=[(uo("naphthoquinone"), 1, 1.0)],
        heated=True)
    # 70 酚醛树脂 + 萘醌 + 乙醇 → 光刻胶 ×2（2026-12-30 绕路审计：纯调配无热/电/气，
    # 化学池 → Create 搅拌 create:mixing，无热，100 刻）
    files["fab_chem_photoresist.json"] = mixing(
        items(uo("novolak_resin"), uo("naphthoquinone"), uo("ethanol")),
        [out(uo("photoresist"), 2)], time=100)
    # 71 酚醛树脂 + 萘醌 + 甲苯 → 电子束胶 ×2（同上，Create 搅拌无热）
    files["fab_chem_e_beam_resist.json"] = mixing(
        items(uo("novolak_resin"), uo("naphthoquinone"), uo("toluene")),
        [out(uo("e_beam_resist"), 2)], time=100)
    # 72 糖 + 水 → 乙醇（发酵近似，化学池）
    files["fab_chem_ethanol.json"] = chemistry_pool(
        item_ins=[(mc("sugar"), 1)],
        fluid_ins=[(mc("water"), 1000)],
        item_outs=[(uo("ethanol"), 1, 1.0)],
        time=100)
    # 73 石英 → 石英粉
    files["fab_mill_quartz_dust.json"] = milling(
        items(mc("quartz")), [out(uo("quartz_dust"))])
    # 74 深板岩 → 铬铁矿碎块（25%）
    files["fab_crush_chromite.json"] = crushing(
        items(mc("deepslate")), [out(uo("chromite_chunk"), chance=0.25)])
    # 74b 黑石 → 铬铁矿碎块（25%，与深板岩并列的第二个入口）
    files["fab_crush_chromite_blackstone.json"] = crushing(
        items(mc("blackstone")), [out(uo("chromite_chunk"), chance=0.25)])
    # 75 铬铁矿碎块 + 煤 → 铬锭（化学池）
    files["fab_chem_chromium.json"] = chemistry_pool(
        item_ins=[(uo("chromite_chunk"), 1), (mc("coal"), 1)],
        item_outs=[(uo("chromium_ingot"), 1, 1.0)],
        heated=True, time=100)
    # 76 铬锭 + 氧气 → 氧化铬（化学池）
    files["fab_chem_chromium_oxide.json"] = chemistry_pool(
        item_ins=[(uo("chromium_ingot"), 1)],
        gas_ins=[(uo("oxygen"), 500)],
        item_outs=[(uo("chromium_oxide"), 1, 1.0)],
        heated=True)
    # 2026-12-28 终局材料与奇观：删除旧 fab_chem_bedrock_alloy（由 cast_bedrock_alloy 取代）
    # 与 fab_craft_bedrock_alloy_block（由 spatial_compress_bedrock_alloy_block 取代）；
    # 两个文件名已进 LEGACY_DELETE，重跑本脚本不会回潮。
    # 77 / 78 压床：靶材
    files["fab_press_chromium_target.json"] = pressing(
        items(uo("chromium_ingot")), [out(uo("chromium_target"))])
    files["fab_press_chromium_oxide_target.json"] = pressing(
        items(uo("chromium_oxide")), [out(uo("chromium_oxide_target"))])


# ── F2. L3 有机化工链 + control_pcb（2026-12-28；7 化学池 + 4 压实 + 1 机械合成）──

def build_organic(files):
    # 1. 煤焦油蒸馏 → 煤沥青（化学池 · heated）
    # 2026-12-30 配方包含冲突修复：fab_chem_benzene「煤焦油×1（无热）→ 苯+萘+甲苯」
    # 与本草同为 1 条目且允许余料，字典序在前 → 放 2 个煤焦油也永远出苯，coal_tar_pitch 不可得。
    # priority=1 让煤沥青在「≥2 煤焦油」时优先；只放 1 个煤焦油仍走苯/萘/甲苯。
    files["fab_chem_coal_tar_pitch.json"] = chemistry_pool(
        item_ins=[(uo("coal_tar"), 2)],
        item_outs=[(uo("coal_tar_pitch"), 1, 1.0)],
        heated=True, time=120, priority=1)
    # 2. 熔融纺丝 → 沥青纤维（化学池 · heated · 32 RPM / 16 SU）
    files["fab_chem_pitch_fiber.json"] = chemistry_pool(
        item_ins=[(uo("coal_tar_pitch"), 1)],
        item_outs=[(uo("pitch_fiber"), 2, 1.0)],
        heated=True, time=120, min_rpm=32.0, stress=16.0)
    # 3. 氧化稳定化 → 预氧化纤维（化学池 · heated + O₂）
    files["fab_chem_fiber_stabilize.json"] = chemistry_pool(
        item_ins=[(uo("pitch_fiber"), 2)],
        gas_ins=[(uo("oxygen"), 500)],
        item_outs=[(uo("stabilized_fiber"), 2, 1.0)],
        heated=True, time=140)
    # 4. 碳化 → 碳纤维（化学池 · superheated + 40 FE/t）
    #    工艺审计 2026-12-30 备注：现实碳化是 1000–1500 ℃ 惰性/真空炉热解，本应进真空烧结炉；
    #    但碳纤维 → prepreg → 覆铜板 → control_pcb 是所有机器中控台的通用前置，迁入烧结炉会把
    #    烧结炉中控台自己锁死（reachability 阻断）。故暂留化学池 superheated 作简化近似，列为建议项。
    files["fab_chem_fiber_carbonize.json"] = chemistry_pool(
        item_ins=[(uo("stabilized_fiber"), 2)],
        item_outs=[(uo("carbon_fiber"), 2, 1.0)],
        superheated=True, time=200, fe=40)
    # 5. 酚醛浸渍 + 石英粉填料 → 预浸料（化学池 · heated）
    files["fab_chem_prepreg.json"] = chemistry_pool(
        item_ins=[(uo("carbon_fiber"), 2), (uo("novolak_resin"), 1),
                  (uo("quartz_dust"), 1)],
        item_outs=[(uo("carbon_fiber_prepreg"), 4, 1.0)],
        heated=True, time=140)
    # 6. 热压固化 → 固化预浸料（Create 压实 · heated · 200 刻）
    files["fab_press_cure_prepreg.json"] = compacting(
        items(uo("carbon_fiber_prepreg"), uo("carbon_fiber_prepreg")),
        [{"id": uo("cured_prepreg"), "count": 2}], heated=True, time=200)
    # 7. 树脂炭化 → 碳-碳复合材料（工艺审计 2026-12-30：原化学池干法 superheated 错配。
    #    现实为固化预浸料在 1000–2000 ℃ 真空/惰性炉中树脂热解 + 碳基体致密化 ⇒ 真空烧结炉 · 高温）
    #    旁路 / 终局材料：不进入 PCB 链，是人工基岩硬质相复合粉的碳-碳组分。
    files["fab_chem_carbon_carbon.json"] = machine_recipe(
        "sintering_furnace",
        item_ins=[(uo("cured_prepreg"), 2)],
        item_outs=[(uo("carbon_carbon"), 1)],
        ticks=240, fe=28800, stress=48, heat="高温")
    # 8. 叠压 → 酚醛层压板（Create 压实 · heated；2 固化预浸料 + 1 酚醛树脂 → 2 板）
    files["fab_press_phenolic_laminate.json"] = compacting(
        items(uo("cured_prepreg"), uo("cured_prepreg"), uo("novolak_resin")),
        [{"id": uo("phenolic_laminate"), "count": 2}], heated=True, time=200)
    # 9. 覆铜热压 → 覆铜层压板 CCL（Create 压实 · heated）
    files["fab_press_copper_clad_laminate.json"] = compacting(
        items(uo("phenolic_laminate"), "create:copper_sheet",
              "create:copper_sheet", mc("redstone")),
        [{"id": uo("copper_clad_laminate"), "count": 1}], heated=True, time=220)
    # 10. 显影 / 蚀刻 / 去胶 → 蚀刻电路板裸板（化学池 · 无热）
    files["fab_chem_pcb_etch.json"] = chemistry_pool(
        item_ins=[(uo("copper_clad_laminate"), 1), (uo("photoresist"), 1)],
        fluid_ins=[(uo("sodium_hydroxide_solution"), 500), (mc("water"), 500)],
        gas_ins=[(uo("chlorine"), 500)],
        item_outs=[(uo("etched_pcb"), 1, 1.0)],
        time=160)
    # 11. 石英谐振器（Create 压实 · 无热）
    files["fab_press_quartz_resonator.json"] = compacting(
        items(mc("quartz"), mc("gold_nugget")),
        [{"id": uo("quartz_resonator"), "count": 1}], time=100)
    # 12. 控制电路板总装（Create 机械合成；沿用旧 id，替换原 shaped）
    files["fab_craft_control_pcb.json"] = mechanical_crafting(
        ["GQ", " B"],
        {"G": item(mc("gold_nugget")), "Q": item(uo("quartz_resonator")),
         "B": item(uo("etched_pcb"))},
        uo("control_pcb"))


# ── G. 后道材料 / 首块手搓 / 用途（19 条）───────────────────────────────

def build_uses(files):
    # 79 引线框架：4 铜锭 + 4 金粒（11-22 拍板的机械化：塑形）
    files["fab_craft_lead_frame.json"] = compacting(
        items(mc("copper_ingot"), mc("copper_ingot"), mc("copper_ingot"),
              mc("copper_ingot"), mc("gold_nugget"), mc("gold_nugget"),
              mc("gold_nugget"), mc("gold_nugget")),
        [{"id": uo("lead_frame"), "count": 1}])
    # 80 键合金丝：金锭拉丝 ×8
    files["fab_cut_bond_wire.json"] = cutting(
        items(mc("gold_ingot")), [out(uo("bond_wire"), count=8)])
    # 81 贴片胶：酚醛树脂 + 金粒 + 乙醇 → 贴片胶 ×2
    files["fab_craft_die_attach.json"] = mixing(
        items(uo("novolak_resin"), mc("gold_nugget"), uo("ethanol")),
        [{"id": uo("die_attach"), "count": 2}], time=100)
    # 82 塑封料：酚醛树脂 + 石英粉 + 煤 + 黏土球 → 塑封料 ×2
    files["fab_craft_molding_compound.json"] = mixing(
        items(uo("novolak_resin"), uo("quartz_dust"), mc("coal"),
              mc("clay_ball")),
        [{"id": uo("molding_compound"), "count": 2}], heated=True, time=120)
    # 83 划片胶带：纸 + 粘液球（11-22 拍板的机械化：塑形）
    files["fab_craft_dicing_tape.json"] = compacting(
        items(mc("paper"), mc("slime_ball")),
        [{"id": uo("dicing_tape"), "count": 1}])
    # 84 防护膜
    files["fab_craft_pellicle.json"] = shapeless(
        items(mc("glass_pane"), mc("slime_ball"), mc("iron_nugget")),
        uo("pellicle"))
    # 85 控制电路板已改走 `build_organic`（L3 有机化工链，Create 机械合成总装）。
    # 86 首枚籽晶（手搓）
    files["fab_craft_seed_crystal.json"] = shapeless(
        items(uo("purified_silicon_ingot"), mc("diamond")),
        uo("seed_crystal"))
    # 87 高纯石英（手搓第 1 步）
    files["fab_craft_high_purity_quartz.json"] = shaped(
        ["QQQ", "QDQ", "QQQ"],
        {"Q": item(mc("quartz_block")), "D": item(mc("diamond"))},
        uo("high_purity_quartz"))
    # 88 手工抛光基板（手搓第 2 步）
    files["fab_craft_hand_polished_substrate.json"] = shapeless(
        items(uo("high_purity_quartz"), mc("diamond"), uo("quartz_dust")),
        uo("hand_polished_substrate"))
    # 89 手工镀铬涂胶基板（手搓第 3 步）
    files["fab_craft_hand_coated_blank.json"] = shapeless(
        items(uo("hand_polished_substrate"), uo("chromium_ingot"),
              uo("e_beam_resist")),
        uo("hand_coated_blank"))
    # 90 首块 10μm 掩模版（手搓第 4 步）
    files["fab_craft_reticle_10um.json"] = shaped(
        [" D ", "GBG", " R "],
        {"D": item(mc("diamond")), "G": item(mc("gold_block")),
         "B": item(uo("hand_coated_blank")), "R": item(mc("redstone"))},
        uo("reticle_10um"))
    # 91-94 机器控制模块
    for key in KEYS:
        files["fab_craft_machine_control_module_%s.json" % key] = shaped(
            [" G ", "GPG", " C "],
            {"G": item(mc("gold_nugget")), "P": item(uo("control_pcb")),
             "C": item(uo("chip_" + key))},
            uo("machine_control_module_" + key))
    # 95 量子控制核心（1μm）
    files["fab_craft_quantum_control_core.json"] = shaped(
        ["DKD", "BCB", "GRG"],
        {"D": item(mc("diamond")), "K": item(uo("chip_1um")),
         "B": item(uo("bedrock_alloy_block")),
         "C": item(uo("machine_control_module_1um")),
         "G": item(mc("gold_block")), "R": item(mc("redstone_block"))},
        uo("quantum_control_core"))
    # 96 自检与能量护盾控制模块（1μm）
    files["fab_craft_self_check_shield_module.json"] = shaped(
        [" D ", "BCB", " K "],
        {"D": item(mc("diamond")),
         "B": item(uo("bedrock_alloy_block")),
         "C": item(uo("control_pcb")), "K": item(uo("chip_1um"))},
        uo("self_check_shield_module"))
    # 97 任务指挥核心（3μm）
    files["fab_craft_quest_command_core.json"] = shaped(
        [" E ", "GCG", " K "],
        {"E": item(mc("emerald_block")), "G": item(mc("gold_block")),
         "C": item(uo("control_pcb")), "K": item(uo("chip_3um"))},
        uo("quest_command_core"))


# ── H. 废品回收（3 条）───────────────────────────────────────────────────

def build_recycle(files):
    # 2026-12-28 F-11：缺陷晶圆是单晶硅片，不再磨成 2 石英粉；改成 25% 回收 1 冶金硅锭。
    files["fab_recycle_wafer.json"] = milling(
        items(uo("defective_wafer")), [out(uo("silicon_ingot"), chance=0.25)])
    files["fab_recycle_chip.json"] = milling(
        items(uo("defective_chip")), [out(mc("gold_nugget"))])
    files["fab_recycle_mask.json"] = milling(
        items(uo("defective_mask")), [out(uo("quartz_dust"), count=2)])


# ── 写盘 / 清单 ──────────────────────────────────────────────────────────

def write_json(name, data):
    """同内容不重写（幂等，返回是否实际写入）。"""
    path = os.path.join(OUT, name)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if os.path.isfile(path):
        try:
            if open(path, encoding="utf-8").read() == text:
                return False
        except OSError:
            pass
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(text)
    return True


def load_manifest():
    if not os.path.isfile(MANIFEST):
        return set()
    try:
        with open(MANIFEST, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        return set(data.get("files", []))
    except (OSError, ValueError):
        return set()


def save_manifest(files):
    text = json.dumps({"generator": "gen_fab_recipes.py",
                       "count": len(files),
                       "files": sorted(files)},
                      ensure_ascii=False, indent=2) + "\n"
    if os.path.isfile(MANIFEST):
        try:
            if open(MANIFEST, encoding="utf-8").read() == text:
                return
        except OSError:
            pass
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(text)


def main():
    os.makedirs(OUT, exist_ok=True)
    files = {}
    build_upstream(files)
    build_coat(files)
    build_frontend(files)
    build_backend(files)
    build_mask(files)
    build_chemistry(files)
    build_organic(files)
    build_uses(files)
    build_recycle(files)

    previous = load_manifest()

    # 1) 写本次全部产出（同内容不重写；内容变了也能纠正）
    written = 0
    for name, data in files.items():
        if write_json(name, data):
            written += 1

    # 2) 删「上次产出、这次不再产出」
    stale = sorted(previous - set(files))
    for name in stale:
        path = os.path.join(OUT, name)
        if os.path.isfile(path):
            os.remove(path)

    # 3) 清理本波明令删除的旧配方（幂等）
    legacy = []
    for name in LEGACY_DELETE:
        path = os.path.join(OUT, name)
        if os.path.isfile(path):
            os.remove(path)
            legacy.append(name)

    save_manifest(files)

    # 4) 汇总
    by_cat = {
        "A 上游": len([n for n in files if n.startswith("fab_arc")
                       or n in ("fab_zone_purify.json",
                                "fab_crystal_pull.json", "fab_saw_ingot.json",
                                "fab_polish_wafer.json", "fab_clean_wafer.json",
                                "fab_oxidize_wafer.json",
                                "fab_fused_silica.json",
                                "fab_polish_substrate.json",
                                "fab_clean_substrate.json",
                                "fab_sputter_chromium.json",
                                "fab_sputter_ar.json",
                                "fab_spin_mask_blank.json")]),
        "B 涂胶": len([n for n in files if n.startswith("fab_spin_coat")]),
        "C 前道": len([n for n in files if n.startswith(
            ("fab_develop_", "fab_etch_", "fab_strip_",
             "fab_passivate_"))]),
        "D 后道": len([n for n in files if n.startswith(
            ("fab_dice_", "fab_die_attach", "fab_wire_bond",
             "fab_mold", "fab_test_"))]),
        "E 掩膜": len([n for n in files if n.startswith(
            ("fab_ebeam_", "fab_mask_"))]),
        "F 化工/铬": len([n for n in files if n.startswith(
            ("fab_chem_", "fab_mill_", "fab_crush_", "fab_press_"))]),
        "G 用途/手搓": len([n for n in files if n.startswith(
            ("fab_craft_", "fab_cut_bond_wire"))]),
        "H 回收": len([n for n in files if n.startswith("fab_recycle_")]),
    }
    print("OK -> 生成 %d 条配方（写入 %d），删除旧配方 %d 条%s"
          % (len(files), written, len(legacy),
             ("，清理上次残留 %d 条" % len(stale)) if stale else ""))
    for cat, n in by_cat.items():
        print("  %-12s %d" % (cat, n))
    if legacy:
        print("  已删除旧配方:")
        for name in legacy:
            print("    - " + name)


if __name__ == "__main__":
    main()
