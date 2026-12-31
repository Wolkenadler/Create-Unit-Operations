/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.gui;

import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.client.ClientResearchCache;
import com.rog.unit_operations.recipe.ModRecipes;
import com.rog.unit_operations.research.ResearchGate;
import com.rog.unit_operations.research.ResearchNode;
import com.rog.unit_operations.research.ResearchText;
import com.rog.unit_operations.research.ResearchTree;

import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeHolder;

import java.util.List;
import java.util.Set;
import java.util.function.Predicate;

/**
 * <b>机器面板的「需研究」提示（纯客户端只读）</b> —— 承接任务 task-37。
 *
 * <p>根因背景：服务端 {@code ResearchGate} / {@code ResearchRecipes} 在配方匹配前把未解锁配方
 * 当作「不存在」（{@code GasMachineBlockEntity.tryStartRecipe} / 各 BE 的
 * {@code ResearchRecipes.find}），机器退回待机；旧面板只显示「空闲 / 待机 / 缺料」，玩家看不出
 * 是科研没解锁。本类只读三样东西，给出与 JEI 装饰器同口径的提示：
 * <ul>
 *   <li>{@link ClientResearchCache#isSynced()} / {@link ClientResearchCache#done()} —— 服务端
 *       同步来的世界共享研究进度（未同步前返回 {@code null}，避免进服瞬间误报）；</li>
 *   <li>{@link ResearchTree#bundled()} / {@link ResearchGate#isUnlocked} —— 判定某条配方是否被锁；</li>
 *   <li>客户端同步到的配方表 {@code RecipeManager#getAllRecipesFor} —— 取本机 / 本工位 / 本类型的配方清单。</li>
 * </ul>
 *
 * <p>返回 {@link Hint}：{@code shortLine} = 「需研究：&lt;节点标题&gt;」（复用既有 JEI 键
 * {@code jei.unit_operations.research.locked}，中英已本地化，给状态行直接显示）；
 * {@code fullLine} = {@link ResearchText#lockedLine}（带未完成前置，给状态行 hover tooltip）。
 * 「存在锁定配方」即返回提示（全锁 / 部分锁一致；与 forge 的 {@code researchLockedHint} 同口径）；
 * 不受门禁或已解锁的配方跳过。
 *
 * <p>不改门禁 / 配方 / 研究树 / 协议 / 数据槽；不写任何游戏状态。
 */
public final class ClientResearchHint {

    /** 状态行短提示键（既有的 JEI 锁定键：zh「需研究：%s」/ en「Requires research: %s」）。 */
    public static final String SHORT_KEY = ResearchText.LOCKED_KEY;

    private ClientResearchHint() {
    }

    /**
     * @param shortLine 状态行短提示（「需研究：&lt;节点&gt;」）
     * @param fullLine  完整提示（{@link ResearchText#lockedLine}，带未完成前置；hover 用）
     */
    public record Hint(Component shortLine, Component fullLine) {
    }

    /**
     * 气体 / 冶金 / 机床等 {@code machine_recipe} 机器：按 {@code machineId} 过滤本机配方。
     *
     * @return 存在锁定配方时的提示；无锁 / 未同步 / 客户端 BE 缺失（id 为空）⇒ {@code null}
     */
    public static Hint forMachine(Minecraft mc, String machineId) {
        if (machineId == null || machineId.isEmpty() || !ready(mc)) {
            return null;
        }
        return scan(mc.level.getRecipeManager().getAllRecipesFor(ModRecipes.MACHINE_RECIPE.get()),
                holder -> machineId.equals(holder.value().machine()));
    }

    /**
     * 19 工位：按 {@link StationKind} 过滤 {@code process_station} 配方。
     */
    public static Hint forStation(Minecraft mc, StationKind kind) {
        if (kind == null || !ready(mc)) {
            return null;
        }
        return scan(mc.level.getRecipeManager().getAllRecipesFor(ModRecipes.PROCESS_STATION.get()),
                holder -> holder.value().station() == kind);
    }

    /**
     * 化学反应池：{@code chemistry_pool} 配方（75 条：70 受门禁 / 5 放行）。
     */
    public static Hint forChemistryPool(Minecraft mc) {
        if (!ready(mc)) {
            return null;
        }
        return scan(mc.level.getRecipeManager().getAllRecipesFor(ModRecipes.CHEMISTRY_POOL.get()),
                holder -> true);
    }

    /**
     * 电解池 · 电解精炼：{@code electrolysis_refining} 配方（3 条全受门禁；产气炉型
     * {@code electrolysis_gas} 的 2 条不受门禁，不在此列）。
     */
    public static Hint forElectrolysisRefining(Minecraft mc) {
        if (!ready(mc)) {
            return null;
        }
        return scan(mc.level.getRecipeManager().getAllRecipesFor(ModRecipes.ELECTROLYSIS_REFINING.get()),
                holder -> true);
    }

    /**
     * 光刻机曝光：{@code lithography_exposure} 配方（4 条全受门禁）。
     */
    public static Hint forLithography(Minecraft mc) {
        if (!ready(mc)) {
            return null;
        }
        return scan(mc.level.getRecipeManager().getAllRecipesFor(ModRecipes.LITHOGRAPHY_EXPOSURE.get()),
                holder -> true);
    }

    /**
     * 分选摇床：{@code sorting} 配方（1 条，受 sorting_table 节点门禁）。
     */
    public static Hint forSorting(Minecraft mc) {
        if (!ready(mc)) {
            return null;
        }
        return scan(mc.level.getRecipeManager().getAllRecipesFor(ModRecipes.SORTING.get()),
                holder -> true);
    }

    /**
     * 只读前提：客户端世界 / 配方表可用，且已收到服务端的研究进度同步
     * （{@link ClientResearchCache#isSynced()} 为假时一律不出提示，避免进服瞬间误报）。
     */
    private static boolean ready(Minecraft mc) {
        return mc != null && mc.level != null && mc.level.getRecipeManager() != null
                && ClientResearchCache.isSynced();
    }

    /**
     * 在某一配方类型的清单里找第一条「满足过滤且被研究门禁锁住」的配方，并生成提示。
     *
     * <p>受门禁但归属节点缺失（异常数据，{@code lockedLine} 返回 null）时继续找下一条。
     */
    private static <T extends Recipe<?>> Hint scan(List<RecipeHolder<T>> holders,
                                                   Predicate<RecipeHolder<T>> filter) {
        if (holders == null) {
            return null;
        }
        ResearchTree tree = ResearchTree.bundled();
        Set<String> done = ClientResearchCache.done();
        for (RecipeHolder<T> holder : holders) {
            if (holder == null || (filter != null && !filter.test(holder))) {
                continue;
            }
            String recipeId = holder.id().toString();
            if (ResearchGate.isUnlocked(tree, done, recipeId)) {
                continue;   // 不受门禁，或归属节点已完成
            }
            Hint hint = hintFor(tree, done, recipeId);
            if (hint != null) {
                return hint;
            }
        }
        return null;
    }

    /** 单条被锁配方的提示：short = JEI 锁定键 + 节点标题；full = {@link ResearchText#lockedLine}。 */
    private static Hint hintFor(ResearchTree tree, Set<String> done, String recipeId) {
        Component full = ResearchText.lockedLine(tree, done, recipeId);
        if (full == null) {
            return null;
        }
        String owner = tree.ownerOf(recipeId);
        ResearchNode node = owner == null ? null : tree.node(owner);
        Component shortLine = node == null
                ? full
                : Component.translatable(SHORT_KEY, ResearchText.title(node));
        return new Hint(shortLine, full);
    }
}
