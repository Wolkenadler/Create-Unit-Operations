/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * <b>ResearchGate 在配方查表上的唯一挂点</b> —— 把 {@code RecipeManager} 的命中结果
 * 按世界共享的研究进度过滤。
 *
 * <h2>为什么是「查表时过滤」而不是删配方</h2>
 * 配方是数据包 / 同步给客户端的公共资产（JEI、配方书都要看见它），
 * 研究进度是<b>世界级</b>可变状态 ⇒ 只能在服务端「匹配前」检查。
 * 概念稿口径：「ResearchGate：机器配方与本 mod 自定义合成在匹配前检查：未解锁则拒绝匹配」。
 * 本工程的自定义配方（过程站 / 化学池 / 电解 / 曝光 / 磁压 / 分选）都由各自的 BE
 * 调这里的 {@link #find} / {@link #findAll} 查表，所以<b>一处封装、八处替换</b>就够。
 *
 * <h2>口径</h2>
 * <ul>
 *   <li>只有服务端过滤；客户端（或 {level} 不是 {@link ServerLevel}）原样返回 ——
 *       客户端本来也不跑配方匹配。</li>
 *   <li>配方 id 不在研究树的归属表里（{@link ResearchGate#isGated} 为假）⇒ 永远放行。</li>
 *   <li>归属节点已完成 ⇒ 放行；否则剔除（等同「没有这条配方」，BE 退回待机，不扣料不扣电）。</li>
 * </ul>
 *
 * <p>⚠️ <b>未覆盖</b>：Create 的机械合成（26 条中控台 / 终端）与原版工作台合成
 * （7 条芯片应用）走的是别的配方类型 / 别的查表入口，本类<b>不</b>拦它们（见交接 / 待办）。
 * 它们的归属已写进研究树，等接入（mixin 或等价钩子）后生效。
 */
public final class ResearchRecipes {

    private ResearchRecipes() {
    }

    /**
     * 查当前世界进度下<b>已解锁</b>的配方列表（保持 {@code RecipeManager} 的命中顺序）。
     * <p>等价于 {@code getRecipesFor(...)} 去掉被门禁拦住的项。
     */
    public static <I extends RecipeInput, T extends Recipe<I>> List<RecipeHolder<T>> findAll(
            Level level, RecipeType<T> type, I input) {
        if (level == null || type == null || input == null) {
            return List.of();
        }
        List<RecipeHolder<T>> list = level.getRecipeManager().getRecipesFor(type, input, level);
        if (list.isEmpty() || !(level instanceof ServerLevel server)) {
            return list;
        }
        ResearchSavedData data = ResearchSavedData.get(server);
        ResearchState state = data.state();
        ResearchTree tree = ResearchTree.bundled();
        List<RecipeHolder<T>> out = new ArrayList<>(list.size());
        for (RecipeHolder<T> h : list) {
            if (ResearchGate.isUnlocked(tree, state.done(), h.id().toString())) {
                out.add(h);
            }
        }
        return out;
    }

    /**
     * 查当前世界进度下<b>已解锁</b>的第一条命中配方。
     * <p>等价于 {@code getRecipeFor(...)}，只是被门禁拦住的配方视作不存在。
     */
    public static <I extends RecipeInput, T extends Recipe<I>> Optional<RecipeHolder<T>> find(
            Level level, RecipeType<T> type, I input) {
        return findAll(level, type, input).stream().findFirst();
    }

    /**
     * 单条配方是否放行（不查表，只查门禁）。
     *
     * @return 非服务端 / 不受门禁 / 归属节点已完成 → {@code true}
     */
    public static boolean isUnlocked(Level level, ResourceLocation recipeId) {
        if (recipeId == null || !(level instanceof ServerLevel server)) {
            return true;
        }
        ResearchState state = ResearchSavedData.get(server).state();
        return ResearchGate.isUnlocked(ResearchTree.bundled(), state.done(), recipeId.toString());
    }
}
