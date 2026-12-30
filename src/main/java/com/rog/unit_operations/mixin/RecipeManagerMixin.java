/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.mixin;

import com.rog.unit_operations.research.ResearchServerGate;

import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.Optional;

/**
 * <b>原版 {@link RecipeManager} 的匹配时门禁</b>（只 mixin 原版，不碰任何第三方 mod）。
 *
 * <p>所有 {@code getRecipeFor} 重载最终都汇聚到
 * {@code getRecipeFor(RecipeType, RecipeInput, Level, RecipeHolder)}：
 * <ul>
 *   <li>Create 机械合成器（{@code RecipeGridHandler.tryToApplyRecipe}）走三参
 *       {@code getRecipeFor(type, input, level)}；</li>
 *   <li>原版工作台（{@code CraftingMenu.slotChangedCraftingGrid}）走四参
 *       {@code getRecipeFor(type, input, level, lastRecipe)}（RecipeHolder 重载）；</li>
 *   <li>两者都在本方法里落回同一个 {@code Optional<RecipeHolder>}。</li>
 * </ul>
 * 因此在 {@code RETURN} 处看返回值：命中的 recipe id 若归属研究树节点且该节点未完成，
 * 就把返回值改成 {@code Optional.empty()}（工作台合不出结果、机械合成器匹配不到）。
 * 不过滤 {@code getAllRecipesFor} / {@code getRecipes()}（JEI 扫描与配方同步需要全量列表）。
 *
 * <p>29 条 {@code unit_operations} 专有类型配方不走这里，仍由各 BE 的 {@code ResearchRecipes} 查表门禁拦截。
 */
@Mixin(RecipeManager.class)
public abstract class RecipeManagerMixin {

    @Inject(
            method = "getRecipeFor(Lnet/minecraft/world/item/crafting/RecipeType;Lnet/minecraft/world/item/crafting/RecipeInput;Lnet/minecraft/world/level/Level;Lnet/minecraft/world/item/crafting/RecipeHolder;)Ljava/util/Optional;",
            at = @At("RETURN"),
            cancellable = true)
    private void unitOperations$gateLockedRecipe(
            RecipeType<?> recipeType,
            RecipeInput input,
            Level level,
            RecipeHolder<?> lastRecipe,
            CallbackInfoReturnable<Optional<RecipeHolder<?>>> cir) {
        Optional<RecipeHolder<?>> result = cir.getReturnValue();
        if (result == null || result.isEmpty()) {
            return;
        }
        RecipeHolder<?> holder = result.get();
        if (holder == null) {
            return;
        }
        if (ResearchServerGate.isLocked(level, holder.id().toString())) {
            cir.setReturnValue(Optional.empty());
        }
    }
}
