/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

/**
 * <b>研究节点的显示文案助手（i18n）</b> —— 服务端 / 客户端都能用。
 *
 * <p>节点名 / 副题 / 说明走 lang 键
 * {@code gui.unit_operations.research_node.<节点 id>.title|sub|desc}；
 * 键缺失（老语言包 / 数据包新增节点）时用 {@link Component#translatableWithFallback}
 * 回落到 {@link ResearchNode} 里随包 JSON 的中文，行为安全。
 *
 * <p>也提供 JEI / 命令用的「需研究」本地化提示（纯中文的
 * {@link ResearchGate#lockedHint} 保留给纯类测试与旧调用）。
 */
public final class ResearchText {

    /** 节点文案键前缀（后缀 {@code .title} / {@code .sub} / {@code .desc}）。 */
    public static final String NODE_KEY_PREFIX = "gui.unit_operations.research_node.";
    /** JEI 锁定提示键：「需研究：%s」。 */
    public static final String LOCKED_KEY = "jei.unit_operations.research.locked";
    /** JEI 前置提示键：「（前置：%s）」。 */
    public static final String PREREQ_KEY = "jei.unit_operations.research.prereq";
    /** JEI 前置列表分隔符键。 */
    public static final String LIST_SEP_KEY = "jei.unit_operations.research.list_sep";

    private ResearchText() {
    }

    /** 节点某字段的 lang 键。 */
    public static String key(String nodeId, String field) {
        return NODE_KEY_PREFIX + nodeId + "." + field;
    }

    /** 节点标题（lang 优先，缺失回落 JSON 中文）。 */
    public static Component title(ResearchNode node) {
        return Component.translatableWithFallback(key(node.id(), "title"), node.title());
    }

    /** 节点副题。 */
    public static Component sub(ResearchNode node) {
        return Component.translatableWithFallback(key(node.id(), "sub"), node.sub());
    }

    /** 节点说明。 */
    public static Component desc(ResearchNode node) {
        return Component.translatableWithFallback(key(node.id(), "desc"), node.desc());
    }

    /** 节点标题字符串（GUI 自绘用）。 */
    public static String titleString(ResearchNode node) {
        return title(node).getString();
    }

    /** 节点副题字符串（GUI 自绘用）。 */
    public static String subString(ResearchNode node) {
        return sub(node).getString();
    }

    /** 节点说明字符串（GUI 自绘用）。 */
    public static String descString(ResearchNode node) {
        return desc(node).getString();
    }

    /**
     * JEI / 客户端用的「需研究」本地化提示；配方不受门禁或已解锁返回 {@code null}。
     *
     * <p>格式：{@code 需研究：<节点标题>（前置：<未完成的前置标题…>）}；
     * 没有缺失前置时省略括号段。
     */
    public static Component lockedLine(ResearchTree tree, Collection<String> doneNodes, String recipeId) {
        if (tree == null || doneNodes == null || recipeId == null) {
            return null;
        }
        if (!ResearchGate.isGated(tree, recipeId) || ResearchGate.isUnlocked(tree, doneNodes, recipeId)) {
            return null;
        }
        String owner = tree.ownerOf(recipeId);
        ResearchNode node = tree.node(owner);
        if (node == null) {
            return null;
        }
        MutableComponent line = Component.translatable(LOCKED_KEY, title(node));
        List<ResearchNode> missing = new ArrayList<>();
        for (String p : tree.missingPrereqs(doneNodes, owner)) {
            ResearchNode pn = tree.node(p);
            if (pn != null && !pn.root()) {
                missing.add(pn);
            }
        }
        if (!missing.isEmpty()) {
            MutableComponent list = Component.empty();
            for (int i = 0; i < missing.size(); i++) {
                if (i > 0) {
                    list.append(Component.translatable(LIST_SEP_KEY));
                }
                list.append(title(missing.get(i)));
            }
            line.append(Component.translatable(PREREQ_KEY, list));
        }
        return line;
    }
}
