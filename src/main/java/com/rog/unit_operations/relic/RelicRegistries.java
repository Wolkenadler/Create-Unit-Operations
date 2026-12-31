/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.UnitOperations;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.crafting.IngredientType;
import net.neoforged.neoforge.common.loot.IGlobalLootModifier;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/**
 * <b>附魔书系统（relic）的 NeoForge 注册表登记</b> —— 两个 DeferredRegister：
 * <ul>
 *   <li>{@code NeoForgeRegistries.Keys.INGREDIENT_TYPES}：自定义 Ingredient 类型
 *       {@code unit_operations:relic_book}（{@link RelicBookIngredient}，动力锯拆书输入）；</li>
 *   <li>{@code NeoForgeRegistries.Keys.GLOBAL_LOOT_MODIFIER_SERIALIZERS}：Global Loot Modifier
 *       类型 {@code unit_operations:relic_scroll_ruins}（{@link RelicScrollLootModifier}，
 *       遗迹箱子残卷）。</li>
 * </ul>
 * 两类注册表都是 NeoForge 自建注册表（{@code NeoForgeRegistries.INGREDIENT_TYPES} /
 * {@code NeoForgeRegistries.GLOBAL_LOOT_MODIFIER_SERIALIZERS}，键在 {@code NeoForgeRegistries.Keys}），
 * 用 {@code DeferredRegister.create(ResourceKey, modId)} 登记。
 * <p>必须在数据包（配方 / 战利品修改器）加载前挂到 mod 总线：由 {@code UnitOperations} 构造器调用
 * {@link #register(IEventBus)}（排在自定义配方注册之前）。
 */
public final class RelicRegistries {

    private RelicRegistries() {
    }

    /** 自定义 Ingredient 类型注册器（{@code unit_operations:relic_book}）。 */
    public static final DeferredRegister<IngredientType<?>> INGREDIENT_TYPES =
            DeferredRegister.create(NeoForgeRegistries.Keys.INGREDIENT_TYPES, UnitOperations.MODID);

    /** 自定义 Ingredient 类型：{@code unit_operations:relic_book}（无字段单例）。 */
    public static final DeferredHolder<IngredientType<?>, IngredientType<RelicBookIngredient>> RELIC_BOOK_INGREDIENT_TYPE =
            INGREDIENT_TYPES.register("relic_book", () -> RelicBookIngredient.TYPE);

    /** Global Loot Modifier 序列化器注册器（{@code unit_operations:relic_scroll_ruins}）。 */
    public static final DeferredRegister<MapCodec<? extends IGlobalLootModifier>> LOOT_MODIFIER_SERIALIZERS =
            DeferredRegister.create(NeoForgeRegistries.Keys.GLOBAL_LOOT_MODIFIER_SERIALIZERS,
                    UnitOperations.MODID);

    /** GLM 序列化器：{@code unit_operations:relic_scroll_ruins}。 */
    public static final DeferredHolder<MapCodec<? extends IGlobalLootModifier>, MapCodec<RelicScrollLootModifier>> RELIC_SCROLL_LOOT_MODIFIER =
            LOOT_MODIFIER_SERIALIZERS.register("relic_scroll_ruins", () -> RelicScrollLootModifier.CODEC);

    /**
     * 挂到 mod 总线（由 {@code UnitOperations} 构造器调用一次）。
     *
     * @param modBus mod 事件总线（不是 {@code NeoForge.EVENT_BUS}）
     */
    public static void register(IEventBus modBus) {
        INGREDIENT_TYPES.register(modBus);
        LOOT_MODIFIER_SERIALIZERS.register(modBus);
    }
}
