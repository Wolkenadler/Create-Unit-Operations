/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.entity.SpecialArrowEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>弓弩 R6 注册总成：23 件物品 + 1 个实体类型 + 2 个数据组件</b>。
 *
 * <h2>清单（id 与 R6 方案 §3 / §4 / 附录 A 逐字一致）</h2>
 * <ul>
 *   <li><b>5 复合弓</b>（{@link CompoundBowItem} + {@link RangedBalance.BowSpec}）：
 *       {@code steel_compound_bow} / {@code carbon_fiber_compound_bow} /
 *       {@code stainless_steel_compound_bow} / {@code titanium_compound_bow} /
 *       {@code special_steel_compound_bow}；</li>
 *   <li><b>5 连弩</b>（{@link RepeatingCrossbowItem} + {@link RangedBalance.CrossbowSpec}）：
 *       {@code bronze_repeating_crossbow} / {@code steel_repeating_crossbow} /
 *       {@code stainless_steel_repeating_crossbow} / {@code titanium_repeating_crossbow} /
 *       {@code special_steel_repeating_crossbow}；默认挂
 *       {@code unit_operations:magazine}（空）与 {@code unit_operations:repeater_state}（IDLE）；</li>
 *   <li><b>4 特殊箭</b>（{@link SpecialArrowItem}，默认堆叠 64）：
 *       {@code armor_piercing_arrow} / {@code incendiary_arrow} / {@code blast_arrow} / {@code flare_arrow}；</li>
 *   <li><b>2 零件</b>（普通 {@code Item::new}，堆叠 64、无耐久 / 无右键）：
 *       {@code compound_bow_pulley} / {@code repeating_crossbow_magazine}；</li>
 *   <li><b>7 中间件</b>（普通 {@code Item::new}，堆叠 64；只作合成材料）：
 *       {@code steel_bow_frame} / {@code stainless_steel_bow_frame} / {@code titanium_bow_frame} /
 *       {@code bronze_crossbow_stock} / {@code bowstring} / {@code crossbow_trigger} /
 *       {@code magazine_spring}。</li>
 * </ul>
 *
 * <p>🔸 原“箭镞坯”物品已按用户要求取消（不再注册）：特殊箭改为“8 根原版箭环绕核心物品”的
 * 八箭环配方，不再需要独立镞坯物品（中间件 8 → 7，物品 24 → 23）。
 *
 * <p>🔴 <b>不重复注册</b>既有材料：{@code carbon_fiber}（碳纤维）、{@code bronze_ingot}（青铜锭）、
 * {@code steel_ingot} / {@code stainless_steel_ingot} / {@code titanium_ingot} / {@code special_steel_ingot}
 * 只作为修复 id / 配方引用，真值在 {@link RangedBalance}。
 * <p>🔴 <b>1 个实体类型</b>：{@code unit_operations:special_arrow}（{@link SpecialArrowEntity}；客户端渲染器
 * {@code SpecialArrowRenderer}，贴图 {@code textures/entity/<四箭itemId>.png}）。
 * <p>🔴 {@link #register} 必须排在 {@code ModRecipes.register} 之前（配方数据包按名反查物品 / 实体）；
 * 内部先挂 {@link ModRangedComponents}（数据组件），再挂物品与实体注册器。
 */
public final class ModRangedGear {

    private ModRangedGear() {
    }

    /** 弓弩物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 弓弩实体注册器（本模组第一个实体类型）。 */
    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, UnitOperations.MODID);

    // ══════════════════════════════════════════════════════════════════
    //  5 复合弓（创造栏顺序：钢 → 碳纤维 → 不锈钢 → 钛 → 特种钢）
    // ══════════════════════════════════════════════════════════════════

    /** 钢制复合弓（P2）。 */
    public static final DeferredItem<CompoundBowItem> STEEL_COMPOUND_BOW = bow(RangedBalance.STEEL_BOW);
    /** 碳纤维复合弓（P2 中期；修碳纤维）。 */
    public static final DeferredItem<CompoundBowItem> CARBON_FIBER_COMPOUND_BOW = bow(RangedBalance.CARBON_FIBER_BOW);
    /** 不锈钢复合弓（P2 晚）。 */
    public static final DeferredItem<CompoundBowItem> STAINLESS_STEEL_COMPOUND_BOW =
            bow(RangedBalance.STAINLESS_STEEL_BOW);
    /** 钛合金复合弓（P3）。 */
    public static final DeferredItem<CompoundBowItem> TITANIUM_COMPOUND_BOW = bow(RangedBalance.TITANIUM_BOW);
    /** 特种钢复合弓（P4）。 */
    public static final DeferredItem<CompoundBowItem> SPECIAL_STEEL_COMPOUND_BOW = bow(RangedBalance.SPECIAL_STEEL_BOW);

    // ══════════════════════════════════════════════════════════════════
    //  5 连弩（创造栏顺序：青铜 → 钢 → 不锈钢 → 钛 → 特种钢）
    // ══════════════════════════════════════════════════════════════════

    /** 青铜连弩（P1；修青铜锭）。 */
    public static final DeferredItem<RepeatingCrossbowItem> BRONZE_REPEATING_CROSSBOW =
            crossbow(RangedBalance.BRONZE_REPEATING_CROSSBOW);
    /** 钢制连弩（P2）。 */
    public static final DeferredItem<RepeatingCrossbowItem> STEEL_REPEATING_CROSSBOW =
            crossbow(RangedBalance.STEEL_REPEATING_CROSSBOW);
    /** 不锈钢连弩（P2 晚）。 */
    public static final DeferredItem<RepeatingCrossbowItem> STAINLESS_STEEL_REPEATING_CROSSBOW =
            crossbow(RangedBalance.STAINLESS_STEEL_REPEATING_CROSSBOW);
    /** 钛合金连弩（P3）。 */
    public static final DeferredItem<RepeatingCrossbowItem> TITANIUM_REPEATING_CROSSBOW =
            crossbow(RangedBalance.TITANIUM_REPEATING_CROSSBOW);
    /** 特种钢连弩（P4）。 */
    public static final DeferredItem<RepeatingCrossbowItem> SPECIAL_STEEL_REPEATING_CROSSBOW =
            crossbow(RangedBalance.SPECIAL_STEEL_REPEATING_CROSSBOW);

    // ══════════════════════════════════════════════════════════════════
    //  4 特殊箭（普通箭基型之上的功能箭；堆叠 64）
    // ══════════════════════════════════════════════════════════════════

    /** 穿甲箭：命中追加 2.0 点无视护甲伤害。 */
    public static final DeferredItem<SpecialArrowItem> ARMOR_PIERCING_ARROW =
            arrow(SpecialArrowKind.ARMOR_PIERCING);
    /** 燃烧箭：命中生物点燃 6 秒，不点燃方块。 */
    public static final DeferredItem<SpecialArrowItem> INCENDIARY_ARROW =
            arrow(SpecialArrowKind.INCENDIARY);
    /** 爆裂箭：命中点半径 2.0 / 中心 6.0 小爆炸，不破坏方块、不伤射手。 */
    public static final DeferredItem<SpecialArrowItem> BLAST_ARROW =
            arrow(SpecialArrowKind.BLAST);
    /** 信号箭：升空 24 格化作信号弹（32 格内发光 45 秒，爆开为强化烟花爆炸 + 红色余辉）；未达高度命中则轻微燃烧。 */
    public static final DeferredItem<SpecialArrowItem> FLARE_ARROW =
            arrow(SpecialArrowKind.FLARE);

    // ══════════════════════════════════════════════════════════════════
    //  2 零件（纯物品：堆叠 64、无耐久 / 无右键 / 不参与弓弩逻辑）
    // ══════════════════════════════════════════════════════════════════

    /** 复合弓滑轮（合成材料；不是弓，无功能）。 */
    public static final DeferredItem<Item> COMPOUND_BOW_PULLEY =
            ITEMS.registerSimpleItem("compound_bow_pulley", new Item.Properties());
    /** 连弩弹匣（合成材料；与数据组件 {@code unit_operations:magazine} 不是一回事）。 */
    public static final DeferredItem<Item> REPEATING_CROSSBOW_MAGAZINE =
            ITEMS.registerSimpleItem("repeating_crossbow_magazine", new Item.Properties());

    // ══════════════════════════════════════════════════════════════════
    //  7 中间件（纯物品：堆叠 64；顺序 = R6 §3：3 弓身 → 弩托 → 弓弦 → 弩机 → 弹簧；无箭镞坯）
    // ══════════════════════════════════════════════════════════════════

    /** 钢制弓身机加件（卧式铣床）。 */
    public static final DeferredItem<Item> STEEL_BOW_FRAME =
            ITEMS.registerSimpleItem("steel_bow_frame", new Item.Properties());
    /** 不锈钢弓身机加件（卧式铣床）。 */
    public static final DeferredItem<Item> STAINLESS_STEEL_BOW_FRAME =
            ITEMS.registerSimpleItem("stainless_steel_bow_frame", new Item.Properties());
    /** 钛合金弓身机加件（卧式铣床）。 */
    public static final DeferredItem<Item> TITANIUM_BOW_FRAME =
            ITEMS.registerSimpleItem("titanium_bow_frame", new Item.Properties());
    /** 青铜弩托铸件（Create 加热压合）。 */
    public static final DeferredItem<Item> BRONZE_CROSSBOW_STOCK =
            ITEMS.registerSimpleItem("bronze_crossbow_stock", new Item.Properties());
    /** 复合弓弦（线 + 粘液球，机械合成）。 */
    public static final DeferredItem<Item> BOWSTRING =
            ITEMS.registerSimpleItem("bowstring", new Item.Properties());
    /** 弩机（齿轮 + 轴 + 铁板 + 供弹弹簧，机械合成）。 */
    public static final DeferredItem<Item> CROSSBOW_TRIGGER =
            ITEMS.registerSimpleItem("crossbow_trigger", new Item.Properties());
    /** 供弹弹簧（Create 压机）。 */
    public static final DeferredItem<Item> MAGAZINE_SPRING =
            ITEMS.registerSimpleItem("magazine_spring", new Item.Properties());

    // ══════════════════════════════════════════════════════════════════
    //  实体类型：unit_operations:special_arrow
    // ══════════════════════════════════════════════════════════════════

    /** 特殊箭实体（4 种箭共用一个实体类型，按同步的 kind 分派效果；贴图 {@code textures/entity/<itemId>.png}）。 */
    public static final DeferredHolder<EntityType<?>, EntityType<SpecialArrowEntity>> SPECIAL_ARROW =
            ENTITY_TYPES.register("special_arrow",
                    () -> EntityType.Builder.<SpecialArrowEntity>of(SpecialArrowEntity::new, MobCategory.MISC)
                            .sized(0.5F, 0.5F)
                            .clientTrackingRange(4)
                            .updateInterval(20)
                            .build("unit_operations:special_arrow"));

    // ══════════════════════════════════════════════════════════════════
    //  列表（创造栏 / 自测 / 文档共用同一顺序）
    // ══════════════════════════════════════════════════════════════════

    /** 5 把复合弓：钢 → 碳纤维 → 不锈钢 → 钛 → 特种钢。 */
    public static final List<DeferredItem<?>> BOW_ITEMS = List.of(
            STEEL_COMPOUND_BOW, CARBON_FIBER_COMPOUND_BOW, STAINLESS_STEEL_COMPOUND_BOW,
            TITANIUM_COMPOUND_BOW, SPECIAL_STEEL_COMPOUND_BOW);

    /** 5 把连弩：青铜 → 钢 → 不锈钢 → 钛 → 特种钢。 */
    public static final List<DeferredItem<?>> CROSSBOW_ITEMS = List.of(
            BRONZE_REPEATING_CROSSBOW, STEEL_REPEATING_CROSSBOW, STAINLESS_STEEL_REPEATING_CROSSBOW,
            TITANIUM_REPEATING_CROSSBOW, SPECIAL_STEEL_REPEATING_CROSSBOW);

    /** 4 种特殊箭：穿甲 → 燃烧 → 爆裂 → 信号。 */
    public static final List<DeferredItem<?>> ARROW_ITEMS = List.of(
            ARMOR_PIERCING_ARROW, INCENDIARY_ARROW, BLAST_ARROW, FLARE_ARROW);

    /** 2 个零件：复合弓滑轮 → 连弩弹匣。 */
    public static final List<DeferredItem<?>> PART_ITEMS = List.of(
            COMPOUND_BOW_PULLEY, REPEATING_CROSSBOW_MAGAZINE);

    /** 创造栏 {@code main.ranged} 的 16 件：5 弓 → 5 弩 → 4 箭 → 2 零件。 */
    public static final List<DeferredItem<?>> RANGED_ITEMS = seq(BOW_ITEMS, CROSSBOW_ITEMS, ARROW_ITEMS, PART_ITEMS);

    /** 7 个中间件（创造栏 {@code main.ranged_parts}）：3 弓身 → 弩托 → 弓弦 → 弩机 → 弹簧（无箭镞坯）。 */
    public static final List<DeferredItem<?>> INTERMEDIATE_ITEMS = List.of(
            STEEL_BOW_FRAME, STAINLESS_STEEL_BOW_FRAME, TITANIUM_BOW_FRAME, BRONZE_CROSSBOW_STOCK,
            BOWSTRING, CROSSBOW_TRIGGER, MAGAZINE_SPRING);

    /** 本类注册的全部 23 件物品（16 成品 + 7 中间件）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = seq(RANGED_ITEMS, INTERMEDIATE_ITEMS);

    // ══════════════════════════════════════════════════════════════════
    //  注册帮手
    // ══════════════════════════════════════════════════════════════════

    /** 复合弓：{@link CompoundBowItem} + 该档耐久（{@code .durability(...)} 自动 maxStackSize = 1）。 */
    private static DeferredItem<CompoundBowItem> bow(RangedBalance.BowSpec spec) {
        return ITEMS.register(spec.id(), () -> new CompoundBowItem(spec,
                new Item.Properties().durability(spec.durability())));
    }

    /**
     * 连弩：{@link RepeatingCrossbowItem} + 该档耐久 + 默认组件
     * {@code magazine = 空}、{@code repeater_state = IDLE}。
     */
    private static DeferredItem<RepeatingCrossbowItem> crossbow(RangedBalance.CrossbowSpec spec) {
        return ITEMS.register(spec.id(), () -> new RepeatingCrossbowItem(spec,
                new Item.Properties()
                        .durability(spec.durability())
                        .component(ModRangedComponents.MAGAZINE, ModRangedComponents.Magazine.EMPTY)
                        .component(ModRangedComponents.REPEATER_STATE, ModRangedComponents.RepeaterState.IDLE)));
    }

    /** 特殊箭：{@link SpecialArrowItem}（默认堆叠 64）。 */
    private static DeferredItem<SpecialArrowItem> arrow(SpecialArrowKind kind) {
        return ITEMS.register(kind.itemId(), () -> new SpecialArrowItem(kind, new Item.Properties()));
    }

    /** 拼接若干列表并保持顺序。 */
    @SafeVarargs
    private static List<DeferredItem<?>> seq(List<? extends DeferredItem<?>>... parts) {
        List<DeferredItem<?>> all = new ArrayList<>();
        for (List<? extends DeferredItem<?>> part : parts) {
            all.addAll(part);
        }
        return List.copyOf(all);
    }

    /**
     * 挂到 mod 总线（由 {@link UnitOperations} 构造器在 {@code ModRecipes.register} 之前调用）。
     * <p>顺序：数据组件 → 物品 → 实体类型。
     */
    public static void register(IEventBus bus) {
        ModRangedComponents.register(bus);
        ITEMS.register(bus);
        ENTITY_TYPES.register(bus);
    }
}
