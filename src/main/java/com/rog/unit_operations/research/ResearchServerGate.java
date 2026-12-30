/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.server.ServerLifecycleHooks;

/**
 * <b>服务端配方门禁（mixin 用）</b>：在原版 {@code RecipeManager.getRecipeFor} 返回后
 * 判断命中的配方 id 是否被研究锁拦住。
 *
 * <p>规则与 {@link ResearchGate} 完全同口径：不受门禁的配方（不在树里）放行；
 * 受门禁的配方看世界共享的 {@link ResearchSavedData} 里归属节点是否已完成。
 * <ul>
 *   <li>取不到当前服务器（离线自测 / 纯环境 / 数据包重载早期）→ 放行；</li>
 *   <li>客户端侧 {@code level.isClientSide()} → 放行（客户端配方表不拦）；</li>
 *   <li>任何运行时异常 → 放行（门禁绝不能把合成表弄崩）。</li>
 * </ul>
 */
public final class ResearchServerGate {

    private ResearchServerGate() {
    }

    /**
     * 该配方在当前世界是否被研究锁拦住。
     *
     * @param level    调用 {@code getRecipeFor} 的关卡（客户端 / null 直接放行）
     * @param recipeId 命中的配方 id（{@code namespace:path}）
     * @return {@code true} = 未完成归属节点，应返回 {@code Optional.empty()}
     */
    public static boolean isLocked(Level level, String recipeId) {
        if (level == null || level.isClientSide() || recipeId == null) {
            return false;
        }
        try {
            ResearchTree tree = ResearchTree.bundled();
            if (!ResearchGate.isGated(tree, recipeId)) {
                return false;
            }
            MinecraftServer server = ServerLifecycleHooks.getCurrentServer();
            if (server == null || server.overworld() == null) {
                return false;
            }
            ResearchState state = ResearchSavedData.get(server).state();
            return !ResearchGate.isUnlocked(tree, state.done(), recipeId);
        } catch (RuntimeException e) {
            return false;
        }
    }
}
