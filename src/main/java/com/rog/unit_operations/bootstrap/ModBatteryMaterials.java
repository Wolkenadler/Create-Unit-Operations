/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.fluid.ModFluids;

import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>储能电池七档（2026-12-29）· Wave 2 材料链 / 电芯 / 矿 / 桶注册表</b>。
 *
 * <h2>🔴 本波只做「材料链 + 流体 + 电芯 + 矿 + 桶」</h2>
 * 电芯装配线（{@code battery_cell_line}）及其 4 件 {@code v5s_bcl_*} 专属件、
 * 蓝图、5 条电芯机器配方留给 Wave 3；本类只负责让材料链与电芯在注册表里「存在」：
 * <ul>
 *   <li><b>材料 19 件物品</b>（{@link #MATERIAL_IDS}；第 20 项锂辉石是方块 {@link #SPODUMENE}）；</li>
 *   <li><b>电芯 5 件</b>（{@link #CELL_IDS}）；</li>
 *   <li><b>锂辉石矿方块 {@link #SPODUMENE}</b>（简单 {@link Block}，无 BE / 无 ticker；
 *       世界生成三层 JSON 由 {@code 工具/gen_battery_materials_assets.py} 落盘）；</li>
 *   <li><b>4 只新流体的桶</b>（{@code lithium_sulfate_solution} / {@code dimethyl_carbonate} /
 *       {@code sodium_electrolyte} / {@code lithium_electrolyte}）。</li>
 * </ul>
 * 流体本体登记在 {@link ModFluids}（类型 → 源 → 流动 → 方块 + CLIENT_TYPES）；
 * 这里只登记 {@link BucketItem}，{@link ModFluids#propsLITHIUM_SULFATE_SOLUTION()} 等处
 * 以 {@code Supplier} 形式反向引用本类字段（懒求值，无初始化顺序风险）。
 *
 * <h2>🔴 注册写法</h2>
 * 全部 id 直接写字符串字面量（不走数组循环）：{@code 工具/check_lang_keys.py} 按
 * 「注册调用 → 第一个实参」解析注册面，并要求两份 lang 齐全（与 {@link ModBattery} 同）。
 *
 * <h2>🔴 顺序</h2>
 * 方块（锂辉石）→ 方块物品 + 普通物品 + 桶（同一个 {@code ITEMS} 注册器）。
 * 必须在 {@code ModRecipes} 之前挂载（配方数据包加载按名反查物品 / 流体）。
 */
public final class ModBatteryMaterials {

    private ModBatteryMaterials() {
    }

    /** 方块注册器（锂辉石矿）。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器（19 件材料 + 5 件电芯 + 1 件方块物品 + 4 只桶）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    // ── 锂辉石矿（方块；同既有矿脉矿管线，不做低品位 / 摇床变体）──────────────

    /** <b>{@code unit_operations:spodumene} —— 锂辉石矿</b>（简单 Block，无 BE / 无 ticker）。 */
    public static final DeferredBlock<Block> SPODUMENE =
            BLOCKS.register("spodumene", () -> new Block(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.STONE)
                    .sound(SoundType.STONE)
                    .requiresCorrectToolForDrops()
                    .strength(3.5F, 3.5F)));
    /** 锂辉石矿方块物品（创造栏「地质构造」页用）。 */
    public static final DeferredItem<BlockItem> SPODUMENE_ITEM =
            ITEMS.registerSimpleBlockItem("spodumene", SPODUMENE);

    // ── 材料 19 件物品 ──────────────────────────────────────────────────────
    // 顺序 = 设计 §3.2 清单（锂辉石方块排在第 6 位，见上）。

    /** <b>二氧化锰</b>（{@code manganese_dioxide}）—— 化学池：锰锭 + 氧气 → 正极活性物。 */
    public static final DeferredItem<Item> MANGANESE_DIOXIDE =
            ITEMS.registerSimpleItem("manganese_dioxide", new Item.Properties());
    /** <b>氧化铅</b>（{@code lead_oxide}）—— 化学池：铅锭 + 氧气 → 铅酸正极膏。 */
    public static final DeferredItem<Item> LEAD_OXIDE =
            ITEMS.registerSimpleItem("lead_oxide", new Item.Properties());
    /** <b>碳酸钠</b>（{@code sodium_carbonate}）—— 化学池：NaOH 溶液 + CO₂ → 沉锂剂。 */
    public static final DeferredItem<Item> SODIUM_CARBONATE =
            ITEMS.registerSimpleItem("sodium_carbonate", new Item.Properties());
    /** <b>钠电正极材料</b>（{@code sodium_cathode}）—— 烧结炉：碳酸钠 + Ni/Mn/Fe。 */
    public static final DeferredItem<Item> SODIUM_CATHODE =
            ITEMS.registerSimpleItem("sodium_cathode", new Item.Properties());
    /** <b>硬碳负极材料</b>（{@code hard_carbon}）—— 烧结炉：煤沥青高温碳化。 */
    public static final DeferredItem<Item> HARD_CARBON =
            ITEMS.registerSimpleItem("hard_carbon", new Item.Properties());
    /** <b>锂辉石粗矿</b>（{@code crushed_spodumene}）—— Create 粉碎锂辉石矿产物。 */
    public static final DeferredItem<Item> CRUSHED_SPODUMENE =
            ITEMS.registerSimpleItem("crushed_spodumene", new Item.Properties());
    /** <b>精制锂辉石</b>（{@code refined_spodumene}）—— Create 水洗粗矿产物。 */
    public static final DeferredItem<Item> REFINED_SPODUMENE =
            ITEMS.registerSimpleItem("refined_spodumene", new Item.Properties());
    /** <b>硫酸锂焙砂</b>（{@code roasted_spodumene}）—— 焙烧回转窑：精制 + 硫酸 → 焙砂。 */
    public static final DeferredItem<Item> ROASTED_SPODUMENE =
            ITEMS.registerSimpleItem("roasted_spodumene", new Item.Properties());
    /** <b>碳酸锂</b>（{@code lithium_carbonate}）—— 化学池：硫酸锂溶液 + 碳酸钠 → Li₂CO₃。 */
    public static final DeferredItem<Item> LITHIUM_CARBONATE =
            ITEMS.registerSimpleItem("lithium_carbonate", new Item.Properties());
    /** <b>铝锭</b>（{@code aluminum_ingot}）—— 电解池熔盐电解氧化铝。 */
    public static final DeferredItem<Item> ALUMINUM_INGOT =
            ITEMS.registerSimpleItem("aluminum_ingot", new Item.Properties());
    /** <b>铝箔</b>（{@code aluminum_foil}）—— Create 压片：铝锭 → 铝箔。 */
    public static final DeferredItem<Item> ALUMINUM_FOIL =
            ITEMS.registerSimpleItem("aluminum_foil", new Item.Properties());
    /** <b>磷酸铁</b>（{@code iron_phosphate}）—— 化学池：铁锭 + 磷酸 + 氧气 → FePO₄。 */
    public static final DeferredItem<Item> IRON_PHOSPHATE =
            ITEMS.registerSimpleItem("iron_phosphate", new Item.Properties());
    /** <b>磷酸铁锂正极材料</b>（{@code lfp_cathode}）—— 烧结炉：磷酸铁 + 碳酸锂 → LFP。 */
    public static final DeferredItem<Item> LFP_CATHODE =
            ITEMS.registerSimpleItem("lfp_cathode", new Item.Properties());
    /** <b>氢氧化锂</b>（{@code lithium_hydroxide}）—— 化学池：碳酸锂 + 水 → LiOH。 */
    public static final DeferredItem<Item> LITHIUM_HYDROXIDE =
            ITEMS.registerSimpleItem("lithium_hydroxide", new Item.Properties());
    /** <b>高镍三元前驱体</b>（{@code ncm_precursor}）—— 化学池：Ni/Co/Mn + 硫酸 + NaOH。 */
    public static final DeferredItem<Item> NCM_PRECURSOR =
            ITEMS.registerSimpleItem("ncm_precursor", new Item.Properties());
    /** <b>高镍三元正极材料</b>（{@code ncm_cathode}）—— 烧结炉：前驱体 + 氢氧化锂 + 氧气。 */
    public static final DeferredItem<Item> NCM_CATHODE =
            ITEMS.registerSimpleItem("ncm_cathode", new Item.Properties());
    /** <b>硅碳负极材料</b>（{@code silicon_carbon_anode}）—— 烧结炉：冶金硅锭 + 石墨 + 煤沥青。 */
    public static final DeferredItem<Item> SILICON_CARBON_ANODE =
            ITEMS.registerSimpleItem("silicon_carbon_anode", new Item.Properties());
    /** <b>磷酸钛铝锂固态电解质</b>（{@code latp_electrolyte}）—— 化学池过热：Li₂CO₃ + Al₂O₃ + TiO₂ + 磷酸。 */
    public static final DeferredItem<Item> LATP_ELECTROLYTE =
            ITEMS.registerSimpleItem("latp_electrolyte", new Item.Properties());
    /** <b>活性炭</b>（{@code activated_carbon}）—— 化学池过热：碳-碳复合材料 + 水蒸气 → 活性炭。 */
    public static final DeferredItem<Item> ACTIVATED_CARBON =
            ITEMS.registerSimpleItem("activated_carbon", new Item.Properties());
    /** <b>干电池（锌锰）</b>（{@code dry_battery}）—— 2026-12-29 终稿改为普通物品（不再是电池方块 / 无可放置 / 无 battery_charge），作低级配方原料。 */
    public static final DeferredItem<Item> DRY_BATTERY =
            ITEMS.registerSimpleItem("dry_battery", new Item.Properties());
    /** <b>储氢合金</b>（{@code hydrogen_storage_alloy}）—— 化学池：镍锭 + 稀土氢氧化物 + 锰锭 → 镍氢负极合金。 */
    public static final DeferredItem<Item> HYDROGEN_STORAGE_ALLOY =
            ITEMS.registerSimpleItem("hydrogen_storage_alloy", new Item.Properties());
    /** <b>钴酸锂</b>（{@code lco_cathode}）—— 化学池：碳酸锂 + 钴锭 + 氧气 → LiCoO₂ 正极。 */
    public static final DeferredItem<Item> LCO_CATHODE =
            ITEMS.registerSimpleItem("lco_cathode", new Item.Properties());
    /** <b>硫碳复合正极</b>（{@code sulfur_carbon_cathode}）—— 化学池：硫粉 + 碳-碳复合材料 → 锂硫正极。 */
    public static final DeferredItem<Item> SULFUR_CARBON_CATHODE =
            ITEMS.registerSimpleItem("sulfur_carbon_cathode", new Item.Properties());
    /** <b>锂箔</b>（{@code lithium_foil}）—— 化学池过热：碳酸锂 + 氢气 → 锂箔（锂硫负极）。 */
    public static final DeferredItem<Item> LITHIUM_FOIL =
            ITEMS.registerSimpleItem("lithium_foil", new Item.Properties());

    // ── 电芯 5 件（电芯装配线产物；机器配方 Wave 3）─────────────────────────

    /** <b>钠离子电芯</b>（{@code sodium_ion_cell}）。 */
    public static final DeferredItem<Item> SODIUM_ION_CELL =
            ITEMS.registerSimpleItem("sodium_ion_cell", new Item.Properties());
    /** <b>LFP 刀片电芯</b>（{@code lfp_blade_cell}）。 */
    public static final DeferredItem<Item> LFP_BLADE_CELL =
            ITEMS.registerSimpleItem("lfp_blade_cell", new Item.Properties());
    /** <b>NCM 4680 大圆柱电芯</b>（{@code ncm_4680_cell}）。 */
    public static final DeferredItem<Item> NCM_4680_CELL =
            ITEMS.registerSimpleItem("ncm_4680_cell", new Item.Properties());
    /** <b>固态电芯</b>（{@code solid_state_cell}）。 */
    public static final DeferredItem<Item> SOLID_STATE_CELL =
            ITEMS.registerSimpleItem("solid_state_cell", new Item.Properties());
    /** <b>超级电容电芯</b>（{@code supercap_cell}）。 */
    public static final DeferredItem<Item> SUPERCAP_CELL =
            ITEMS.registerSimpleItem("supercap_cell", new Item.Properties());
    /** <b>钴酸锂电芯</b>（{@code lco_18650_cell}）。 */
    public static final DeferredItem<Item> LCO_18650_CELL =
            ITEMS.registerSimpleItem("lco_18650_cell", new Item.Properties());
    /** <b>锂硫电芯</b>（{@code li_s_cell}）。 */
    public static final DeferredItem<Item> LI_S_CELL =
            ITEMS.registerSimpleItem("li_s_cell", new Item.Properties());

    // ── 3 只新流体的桶（原版口径 BucketItem：一桶 1000 mB = 一个源方块）───────
    // 2026-12-29 终稿：锂链 lithium_sulfate_solution + DMC 中间体 + 通用电解液 battery_electrolyte。
    // 🔴 三处配套：① ModFluids.propsXxx() 的 .bucket(...)；② models/item/<id>_bucket.json
    //    （neoforge:fluid_container）；③ lang 的 item.unit_operations.<id>_bucket。

    /** <b>硫酸锂溶液桶</b>（{@code lithium_sulfate_solution_bucket}）。 */
    public static final DeferredItem<Item> LITHIUM_SULFATE_SOLUTION_BUCKET =
            ITEMS.registerItem("lithium_sulfate_solution_bucket", props -> new BucketItem(
                    ModFluids.LITHIUM_SULFATE_SOLUTION.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));
    /** <b>碳酸二甲酯桶</b>（{@code dimethyl_carbonate_bucket}）。 */
    public static final DeferredItem<Item> DIMETHYL_CARBONATE_BUCKET =
            ITEMS.registerItem("dimethyl_carbonate_bucket", props -> new BucketItem(
                    ModFluids.DIMETHYL_CARBONATE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));
    /** <b>通用电解液桶</b>（{@code battery_electrolyte_bucket}）。 */
    public static final DeferredItem<Item> BATTERY_ELECTROLYTE_BUCKET =
            ITEMS.registerItem("battery_electrolyte_bucket", props -> new BucketItem(
                    ModFluids.BATTERY_ELECTROLYTE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** 24 件材料物品（19 原 + 干电池物品 + 储氢合金 / 钴酸锂 / 硫碳正极 / 锂箔；不含锂辉石方块物品）。 */
    public static final List<DeferredItem<?>> MATERIAL_ITEMS = List.of(
            MANGANESE_DIOXIDE, LEAD_OXIDE, SODIUM_CARBONATE, SODIUM_CATHODE,
            HARD_CARBON, CRUSHED_SPODUMENE, REFINED_SPODUMENE, ROASTED_SPODUMENE,
            LITHIUM_CARBONATE, ALUMINUM_INGOT, ALUMINUM_FOIL, IRON_PHOSPHATE,
            LFP_CATHODE, LITHIUM_HYDROXIDE, NCM_PRECURSOR, NCM_CATHODE,
            SILICON_CARBON_ANODE, LATP_ELECTROLYTE, ACTIVATED_CARBON,
            DRY_BATTERY, HYDROGEN_STORAGE_ALLOY, LCO_CATHODE, SULFUR_CARBON_CATHODE, LITHIUM_FOIL);

    /** 7 件电芯（5 原 + 钴酸锂电芯 / 锂硫电芯）。 */
    public static final List<DeferredItem<?>> CELL_ITEMS = List.of(
            SODIUM_ION_CELL, LFP_BLADE_CELL, NCM_4680_CELL, SOLID_STATE_CELL, SUPERCAP_CELL,
            LCO_18650_CELL, LI_S_CELL);

    /** 3 只桶（lithium_sulfate_solution / dimethyl_carbonate / battery_electrolyte）。 */
    public static final List<DeferredItem<?>> BUCKET_ITEMS = List.of(
            LITHIUM_SULFATE_SOLUTION_BUCKET, DIMETHYL_CARBONATE_BUCKET, BATTERY_ELECTROLYTE_BUCKET);

    /** 主栏用：24 材料 + 7 电芯 + 3 桶（锂辉石方块只在「地质构造」页）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = buildAllItems();

    private static List<DeferredItem<?>> buildAllItems() {
        List<DeferredItem<?>> out = new ArrayList<>(34);
        out.addAll(MATERIAL_ITEMS);
        out.addAll(CELL_ITEMS);
        out.addAll(BUCKET_ITEMS);
        return List.copyOf(out);
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     * 顺序：方块 → 物品（方块物品 + 材料 + 电芯 + 桶）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
    }
}
