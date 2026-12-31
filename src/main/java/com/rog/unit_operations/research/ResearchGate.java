/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

/**
 * <b>ResearchGate —— 配方门禁的纯口径</b>（零 MC import ⇒ 离线自测可断言）。
 *
 * <h2>规则（2026-12-26 拍板：全部按推荐）</h2>
 * <ul>
 *   <li>受门禁 = 研究树里 {@code unlock.recipes} 列出的配方 id（条数与构成见随包 research_tree.json 与
 *       离线自测第 138 / 157 组断言：当前 341 条 = 291 条 {@code unit_operations} 专有类型 + 41 条 P1+ 中控台 / 终端 + 9 条芯片应用）；
 *       每条有且仅属于一个节点（{@link ResearchTree#ownerOf(String)}）。</li>
 *   <li>配方<b>不在</b>归属表里 ⇒ <b>不设门禁</b>（原版 / Create / 创想附加 / P0 起步 / 旧件）。</li>
 *   <li>归属节点在已完成的集合里 ⇒ 放行；否则拒绝（JEI 显示「需研究：节点名」）。</li>
 *   <li>入队校验用的五种故障码（缺卡 / 缺电 / 过热 / 前置未完成 / 队列满）在
 *       {@link ResearchMachine}；本类只管「配方」这一维。</li>
 * </ul>
 *
 * <p>🔴 本类不碰 Level / RecipeManager：MC 侧的查表封装在 {@code ResearchRecipes}。
 */
public final class ResearchGate {

    private ResearchGate() {
    }

    /** 该配方是否受门禁（有归属节点）。 */
    public static boolean isGated(ResearchTree tree, String recipeId) {
        return tree.ownerOf(recipeId) != null;
    }

    /** 配方归属节点 id；不受门禁返回 {@code null}。 */
    public static String ownerOf(ResearchTree tree, String recipeId) {
        return tree.ownerOf(recipeId);
    }

    /**
     * 该配方当前是否放行。
     *
     * @param tree     研究树
     * @param doneNodes 已完成节点集合（世界共享的 ResearchState.done）
     * @param recipeId 配方 id（全限定 {@code namespace:path}）
     * @return 不受门禁 → {@code true}；受门禁 → 归属节点是否已完成
     */
    public static boolean isUnlocked(ResearchTree tree, Collection<String> doneNodes, String recipeId) {
        String owner = tree.ownerOf(recipeId);
        return owner == null || doneNodes.contains(owner);
    }

    /** 列出当前仍被门禁拦住的配方 id（按树内顺序；命令 / 自测用）。 */
    public static List<String> lockedRecipes(ResearchTree tree, Collection<String> doneNodes) {
        List<String> out = new ArrayList<>();
        for (ResearchNode n : tree.nodes().values()) {
            if (doneNodes.contains(n.id())) {
                continue;
            }
            out.addAll(n.recipes());
        }
        return out;
    }

    /** 某节点的前置里还差哪些（顺序按节点的 prereq；未知节点返回空表）。 */
    public static List<String> missingPrereqs(ResearchTree tree, Collection<String> doneNodes, String nodeId) {
        return tree.missingPrereqs(doneNodes, nodeId);
    }

    /**
     * JEI / 命令用的「需研究」提示文本；不受门禁或已解锁返回 {@code null}。
     * <p>格式：{@code 需研究：<节点标题>（前置链：根 → … → 节点）}。
     */
    public static String lockedHint(ResearchTree tree, Collection<String> doneNodes, String recipeId) {
        if (isUnlocked(tree, doneNodes, recipeId)) {
            return null;
        }
        String owner = tree.ownerOf(recipeId);
        ResearchNode node = tree.node(owner);
        if (node == null) {
            return null;
        }
        List<String> chain = tree.longestChain(owner);
        StringBuilder sb = new StringBuilder("需研究：").append(node.title());
        if (chain.size() > 1) {
            sb.append("（前置链：");
            for (int i = 0; i < chain.size(); i++) {
                if (i > 0) {
                    sb.append(" → ");
                }
                ResearchNode c = tree.node(chain.get(i));
                sb.append(c == null ? chain.get(i) : c.title());
            }
            sb.append("）");
        }
        return sb.toString();
    }
}
