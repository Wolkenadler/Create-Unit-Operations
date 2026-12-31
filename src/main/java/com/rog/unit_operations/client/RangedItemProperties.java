/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModRangedComponents;
import com.rog.unit_operations.bootstrap.ModRangedGear;
import com.rog.unit_operations.bootstrap.RangedBalance;

import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * <b>弓弩物品模型 predicate（仅客户端）</b> —— 由 {@code ClientSetup#onClientSetup} 调 {@link #register()}。
 *
 * <p>原版 {@code pull} / {@code pulling} / {@code charged} 只注册给原版弓 / 弩物品实例；
 * 本模组 10 把武器必须按<b>每个物品</b>单独注册（数据同事的模型 JSON 已按下面四个 id 写好）：
 * <ul>
 *   <li><b>5 把复合弓</b>：
 *     <ul>
 *       <li>{@code unit_operations:pulling} = 正按住且 {@code getUseItem() == stack} → 1，否则 0；</li>
 *       <li>{@code unit_operations:pull} = {@code clamp((getUseDuration − getUseItemRemainingTicks) / T, 0, 1)}，
 *           各按自己的拉满刻数 T 归一化（不是原版写死的 20）；模型阈值 0.65 / 0.9 仍写在模型 JSON 里。</li>
 *     </ul>
 *   </li>
 *   <li><b>5 把连弩</b>：
 *     <ul>
 *       <li>{@code unit_operations:reloading} = 正按住本物品 且 {@code repeater_state.phase == RELOADING} → 1；</li>
 *       <li>{@code unit_operations:loaded} = 弹匣里有至少一支合法箭 → 1（空仓 / 状态 IDLE 时回基础图）。</li>
 *     </ul>
 *   </li>
 * </ul>
 * <p>⚠️ 漏注册不会报错，模型只会永远停在基础贴图 —— 实机拉弓 / 装填时按四个状态逐一核对。
 */
public final class RangedItemProperties {

    private RangedItemProperties() {
    }

    /** 是否正在拉弓（{@code pulling} predicate id）。 */
    public static final ResourceLocation PULLING =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "pulling");
    /** 归一化拉弓进度（{@code pull} predicate id；按各自 T）。 */
    public static final ResourceLocation PULL =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "pull");
    /** 是否正在装填（{@code reloading} predicate id）。 */
    public static final ResourceLocation RELOADING =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "reloading");
    /** 弹匣是否有弹（{@code loaded} predicate id）。 */
    public static final ResourceLocation LOADED =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "loaded");

    /** 在客户端初始化（FMLClientSetupEvent）里注册 5 弓 ×2 + 5 弩 ×2 共 20 条 predicate。 */
    public static void register() {
        registerBow(ModRangedGear.STEEL_COMPOUND_BOW.get(), RangedBalance.STEEL_BOW);
        registerBow(ModRangedGear.CARBON_FIBER_COMPOUND_BOW.get(), RangedBalance.CARBON_FIBER_BOW);
        registerBow(ModRangedGear.STAINLESS_STEEL_COMPOUND_BOW.get(), RangedBalance.STAINLESS_STEEL_BOW);
        registerBow(ModRangedGear.TITANIUM_COMPOUND_BOW.get(), RangedBalance.TITANIUM_BOW);
        registerBow(ModRangedGear.SPECIAL_STEEL_COMPOUND_BOW.get(), RangedBalance.SPECIAL_STEEL_BOW);

        registerCrossbow(ModRangedGear.BRONZE_REPEATING_CROSSBOW.get());
        registerCrossbow(ModRangedGear.STEEL_REPEATING_CROSSBOW.get());
        registerCrossbow(ModRangedGear.STAINLESS_STEEL_REPEATING_CROSSBOW.get());
        registerCrossbow(ModRangedGear.TITANIUM_REPEATING_CROSSBOW.get());
        registerCrossbow(ModRangedGear.SPECIAL_STEEL_REPEATING_CROSSBOW.get());
    }

    /** 一把复合弓：{@code unit_operations:pulling} + {@code unit_operations:pull}（按该档 T 归一化）。 */
    private static void registerBow(Item item, RangedBalance.BowSpec spec) {
        ItemProperties.register(item, PULLING, (stack, level, entity, seed) ->
                entity != null && entity.isUsingItem() && entity.getUseItem() == stack ? 1.0F : 0.0F);
        ItemProperties.register(item, PULL, (stack, level, entity, seed) -> {
            if (entity == null || !entity.isUsingItem() || entity.getUseItem() != stack) {
                return 0.0F;
            }
            int elapsed = stack.getUseDuration(entity) - entity.getUseItemRemainingTicks();
            return Mth.clamp((float) elapsed / (float) spec.fullDrawTicks(), 0.0F, 1.0F);
        });
    }

    /** 一把连弩：{@code unit_operations:reloading} + {@code unit_operations:loaded}。 */
    private static void registerCrossbow(Item item) {
        ItemProperties.register(item, RELOADING, (stack, level, entity, seed) ->
                entity != null && entity.isUsingItem() && entity.getUseItem() == stack
                        && ModRangedComponents.stateOf(stack).phase() == ModRangedComponents.RepeaterPhase.RELOADING
                        ? 1.0F : 0.0F);
        ItemProperties.register(item, LOADED, (stack, level, entity, seed) ->
                hasLoadedRound(stack) ? 1.0F : 0.0F);
    }

    /** 弹匣里是否至少有一支合法箭（只做只读检查，不复制 ItemStack）。 */
    private static boolean hasLoadedRound(ItemStack stack) {
        for (ItemStack round : ModRangedComponents.magazineOf(stack)) {
            if (ModRangedComponents.isArrowAmmo(round)) {
                return true;
            }
        }
        return false;
    }
}
