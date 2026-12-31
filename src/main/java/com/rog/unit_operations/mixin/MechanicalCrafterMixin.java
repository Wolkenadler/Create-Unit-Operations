/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.mixin;

import com.rog.unit_operations.bootstrap.ModItems;
import com.rog.unit_operations.relic.BindingBalance;
import com.simibubi.create.AllRecipeTypes;
import com.simibubi.create.content.kinetics.crafter.MechanicalCraftingInput;
import com.simibubi.create.content.kinetics.crafter.RecipeGridHandler;

import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * <b>Create 机械合成 · 装订书概率抽卡（服务端 Mixin，Create 6.0.10）</b>。
 *
 * <h2>🔴 为什么不靠数据包 / 事件</h2>
 * Create 6.0.10 的 {@code create:mechanical_crafting} 产物固定，机械合成<b>不触发</b>
 * {@code PlayerEvent.ItemCraftedEvent}；纯数据包做不到「0.1%–5% 成功、失败变普通书」。
 * 因此必须在此处拦截。
 *
 * <h2>🔴 注入位置与依据（已用 javap 核 Create 6.0.10 字节码）</h2>
 * 目标是 {@code RecipeGridHandler.tryToApplyRecipe(Level, GroupedItems)} 的 {@code RETURN}：
 * 该方法内部先（可选）走普通工作台配方，再走 {@code AllRecipeTypes.MECHANICAL_CRAFTING.find(...)}
 * 并调 {@code Recipe.assemble}，返回最终 {@code ItemStack}；{@code MechanicalCrafterBlockEntity}
 * 在开始合成时调用一次本方法并把返回值存进 {@code scriptedResult}（之后按脚本结果弹出）。
 * 在 RETURN 处：
 * <ol>
 *   <li>仅当 {@code level} 非客户端（{@code level.isClientSide} 直接返回，客户端 / JEI 不抽卡）
 *       且原返回值是 {@code unit_operations:binding_book}；</li>
 *   <li>用相同的 {@link MechanicalCraftingInput}（{@code MechanicalCraftingInput.of(groupedItems)}）
 *       重新向 {@code AllRecipeTypes.MECHANICAL_CRAFTING} 查一次命中的配方 Holder，取配方 id；</li>
 *   <li>若 id 是五条 {@code unit_operations:bind_scroll_*} 之一，按
 *       {@link BindingBalance#bindingChance(int)} 用 {@code level.getRandom()}（服务端
 *       {@code RandomSource}）掷一次：
 *       成功 → 带 {@code binding_tier} 组件（0..4）的装订书；
 *       失败 → {@code minecraft:book}（普通书，不写组件，不回收、不返料）。</li>
 * </ol>
 * 非本系统的配方（包括别的数据包产出 {@code binding_book} 的配方）一律原样返回，不改动。
 * 客户端 / JEI 显示的固定产物仍是装订书；实际概率与失败结果由本 Mixin 在服务端决定。
 * <p>版本耦合：Create 升级后需重新核对 {@code RecipeGridHandler#tryToApplyRecipe} 与
 * {@code AllRecipeTypes#MECHANICAL_CRAFTING} 的方法签名（自测有目标方法存在性锚点）。
 */
@Mixin(RecipeGridHandler.class)
public abstract class MechanicalCrafterMixin {

    @Inject(method = "tryToApplyRecipe", at = @At("RETURN"), cancellable = true)
    private static void unitOperations$rollBindingBook(Level level,
                                                       RecipeGridHandler.GroupedItems groupedItems,
                                                       CallbackInfoReturnable<ItemStack> cir) {
        if (level == null || level.isClientSide) {
            return;                                  // 只在服务端抽卡
        }
        ItemStack result = cir.getReturnValue();
        if (result == null || result.isEmpty() || !result.is(ModItems.BINDING_BOOK.get())) {
            return;                                  // 不是装订书：原样放行
        }
        MechanicalCraftingInput input = MechanicalCraftingInput.of(groupedItems);
        var found = AllRecipeTypes.MECHANICAL_CRAFTING.find(input, level);
        if (found.isEmpty()) {
            return;
        }
        int tier = BindingBalance.tierForRecipeId(found.get().id());
        if (tier < 0) {
            return;                                  // 不是五条装订配方：不改动
        }
        cir.setReturnValue(BindingBalance.rollBindingResult(tier, level.getRandom()));
    }
}
