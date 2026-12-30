/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.fluid.ModFluids;

import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * <b>终局材料与奇观 · 材料链 P1 物品族</b>（2026-12-28）—— 自包含一支。
 *
 * <h2>新增 6 件材料物品（其中人工基岩为方块物品，注册在 {@link ModBlocks}）</h2>
 * <ul>
 *   <li>{@code tungsten_carbide}（碳化钨）—— {@code sinter_tungsten_carbide}；</li>
 *   <li>{@code re_grain_refiner}（稀土晶粒细化剂）—— {@code make_re_grain_refiner}；</li>
 *   <li>{@code hard_phase_blend}（硬质相复合粉）—— {@code sinter_hard_phase_blend}；</li>
 *   <li>{@code artificial_bedrock}（人工基岩）—— {@code aggregate_artificial_bedrock}；
 *       可放置方块（{@link ModBlocks#ARTIFICIAL_BEDROCK}），其方块物品在 {@link #ALL} 里占位；</li>
 *   <li>{@code nd_laser_rod}（掺钕激光玻璃棒）—— {@code pull_nd_laser_rod}；</li>
 *   <li>{@code artificial_nether_star}（人工下界之星）—— {@code synthesize_artificial_star}。</li>
 * </ul>
 *
 * <h2>新增 5 只液体的桶</h2>
 * {@code liquid_netherite} / {@code bionic_dragon_breath} / {@code void_star_distillate} /
 * {@code void_breath_distillate} / {@code void_residue} 各一只原版口径 {@link BucketItem}
 * （一桶 = 1000 mB = 一个源方块、倒空留空桶）。
 * <p>🔴 三处配套：① {@link ModFluids} 的 {@code propsXxx()} 里 {@code .bucket(...)}；
 * ② {@code models/item/<id>_bucket.json}（{@code neoforge:fluid_container}）；
 * ③ lang 的 {@code item.unit_operations.<id>_bucket}。
 *
 * <p>🔴 注册 id 一律直接写字面量，便于 {@code 工具/check_lang_keys.py} 解析注册面。
 * <p>🔴 必须在 {@code ModRecipes} 之前挂载（配方数据包加载按名反查物品 / 流体）。
 */
public final class ModEndgameItems {

    private ModEndgameItems() {
    }

    /** 物品注册器（5 件材料 + 5 只桶；人工基岩的方块物品在 {@link ModBlocks}）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    // ── 终局材料物品（人工基岩见 ModBlocks.ARTIFICIAL_BEDROCK_ITEM）────────

    /** <b>碳化钨</b>（{@code tungsten_carbide}）—— 硬质相晶粒；真空烧结炉产物。 */
    public static final DeferredItem<Item> TUNGSTEN_CARBIDE =
            ITEMS.registerSimpleItem("tungsten_carbide", new Item.Properties());

    /** <b>稀土晶粒细化剂</b>（{@code re_grain_refiner}）—— La/Ce 复合氧化物；化学池产物。 */
    public static final DeferredItem<Item> RE_GRAIN_REFINER =
            ITEMS.registerSimpleItem("re_grain_refiner", new Item.Properties());

    /** <b>硬质相复合粉</b>（{@code hard_phase_blend}）—— 凝相预制粉；真空烧结炉产物。 */
    public static final DeferredItem<Item> HARD_PHASE_BLEND =
            ITEMS.registerSimpleItem("hard_phase_blend", new Item.Properties());

    /** <b>掺钕激光玻璃棒</b>（{@code nd_laser_rod}）—— 激光增益介质；直拉单晶炉产物。 */
    public static final DeferredItem<Item> ND_LASER_ROD =
            ITEMS.registerSimpleItem("nd_laser_rod", new Item.Properties());

    /** <b>人工下界之星</b>（{@code artificial_nether_star}）—— 工业合成的虚空星核。 */
    public static final DeferredItem<Item> ARTIFICIAL_NETHER_STAR =
            ITEMS.registerSimpleItem("artificial_nether_star", new Item.Properties());

    // ── 基岩合金加码包（2026-12-30）：9 件新物品 ──────────────────────────

    /** <b>碳化硅</b>（{@code silicon_carbide}）—— 真空电弧炉：石英块 + 石墨粉。 */
    public static final DeferredItem<Item> SILICON_CARBIDE =
            ITEMS.registerSimpleItem("silicon_carbide", new Item.Properties());

    /** <b>碳化硅晶须</b>（{@code sic_whisker}）—— Create 粉碎碳化硅。 */
    public static final DeferredItem<Item> SIC_WHISKER =
            ITEMS.registerSimpleItem("sic_whisker", new Item.Properties());

    /** <b>特种钢锭</b>（{@code special_steel_ingot}）—— 真空电弧炉：高纯铁 + 铬 + 钨粉 + 石墨粉。 */
    public static final DeferredItem<Item> SPECIAL_STEEL_INGOT =
            ITEMS.registerSimpleItem("special_steel_ingot", new Item.Properties());

    /** <b>特种钢坯</b>（{@code special_steel_billet}）—— 真空烧结炉淬火回火。 */
    public static final DeferredItem<Item> SPECIAL_STEEL_BILLET =
            ITEMS.registerSimpleItem("special_steel_billet", new Item.Properties());

    /** <b>特种钢件</b>（{@code special_steel_part}）—— 车床：特种钢坯 + 冷却液。 */
    public static final DeferredItem<Item> SPECIAL_STEEL_PART =
            ITEMS.registerSimpleItem("special_steel_part", new Item.Properties());

    /** <b>特种钢粘结相粉</b>（{@code special_steel_binder}）—— Create 粉碎特种钢锭。 */
    public static final DeferredItem<Item> SPECIAL_STEEL_BINDER =
            ITEMS.registerSimpleItem("special_steel_binder", new Item.Properties());

    /** <b>复合配料</b>（{@code composite_feed}）—— Create 搅拌混合的粉冶配料。 */
    public static final DeferredItem<Item> COMPOSITE_FEED =
            ITEMS.registerSimpleItem("composite_feed", new Item.Properties());

    /** <b>复合压坯</b>（{@code composite_green_compact}）—— 磁压机压制硬质相复合粉。 */
    public static final DeferredItem<Item> COMPOSITE_GREEN_COMPACT =
            ITEMS.registerSimpleItem("composite_green_compact", new Item.Properties());

    /** <b>烧结坯</b>（{@code composite_sintered_billet}）—— 真空烧结炉烧结复合压坯。 */
    public static final DeferredItem<Item> COMPOSITE_SINTERED_BILLET =
            ITEMS.registerSimpleItem("composite_sintered_billet", new Item.Properties());

    // ── 5 只液体的桶 ───────────────────────────────────────────────────────

    /** <b>液态下界合金桶</b>（{@code liquid_netherite_bucket}）。 */
    public static final DeferredItem<Item> LIQUID_NETHERITE_BUCKET =
            ITEMS.registerItem("liquid_netherite_bucket", props -> new BucketItem(
                    ModFluids.LIQUID_NETHERITE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>仿生龙息桶</b>（{@code bionic_dragon_breath_bucket}）。 */
    public static final DeferredItem<Item> BIONIC_DRAGON_BREATH_BUCKET =
            ITEMS.registerItem("bionic_dragon_breath_bucket", props -> new BucketItem(
                    ModFluids.BIONIC_DRAGON_BREATH.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>虚空星馏分桶</b>（{@code void_star_distillate_bucket}）。 */
    public static final DeferredItem<Item> VOID_STAR_DISTILLATE_BUCKET =
            ITEMS.registerItem("void_star_distillate_bucket", props -> new BucketItem(
                    ModFluids.VOID_STAR_DISTILLATE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>虚空息馏分桶</b>（{@code void_breath_distillate_bucket}）。 */
    public static final DeferredItem<Item> VOID_BREATH_DISTILLATE_BUCKET =
            ITEMS.registerItem("void_breath_distillate_bucket", props -> new BucketItem(
                    ModFluids.VOID_BREATH_DISTILLATE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>虚空釜残桶</b>（{@code void_residue_bucket}）。 */
    public static final DeferredItem<Item> VOID_RESIDUE_BUCKET =
            ITEMS.registerItem("void_residue_bucket", props -> new BucketItem(
                    ModFluids.VOID_RESIDUE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** 本波全部物品（5 件材料 + 人工基岩 BlockItem + 9 件加码包物品 + 5 只桶；创造栏按这个顺序摆）。 */
    public static final List<DeferredItem<?>> ALL = List.of(
            TUNGSTEN_CARBIDE, RE_GRAIN_REFINER, HARD_PHASE_BLEND,
            ModBlocks.ARTIFICIAL_BEDROCK_ITEM, ND_LASER_ROD, ARTIFICIAL_NETHER_STAR,
            SILICON_CARBIDE, SIC_WHISKER, SPECIAL_STEEL_INGOT, SPECIAL_STEEL_BILLET,
            SPECIAL_STEEL_PART, SPECIAL_STEEL_BINDER, COMPOSITE_FEED,
            COMPOSITE_GREEN_COMPACT, COMPOSITE_SINTERED_BILLET,
            LIQUID_NETHERITE_BUCKET, BIONIC_DRAGON_BREATH_BUCKET,
            VOID_STAR_DISTILLATE_BUCKET, VOID_BREATH_DISTILLATE_BUCKET,
            VOID_RESIDUE_BUCKET);

    /**
     * 把本族的物品注册器挂到 mod 总线上。
     * <b>由 {@code UnitOperations} 构造调用一次。</b>
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
