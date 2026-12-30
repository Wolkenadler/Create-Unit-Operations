/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.Set;

/**
 * <b>研究进度同步的长位掩码编解码</b> —— 纯类（零 MC import ⇒ 离线自测可断言）。
 *
 * <p>位序 = {@link ResearchTree#nodes()} 里<b>非根节点</b>的 JSON 顺序（0..33），
 * 与终端界面 {@code ResearchUiLayout.NODE_COUNT} / {@code ResearchTerminalScreen}
 * 的节点下标逐位一致。根节点 {@code basic_computing} 不进掩码（客户端恒视为已完成）。
 *
 * <p>网络包 {@code ResearchSyncPayload} 只带一个 {@code long}；服务端写用
 * {@link #encode(ResearchTree, Collection)}，客户端收到后按 {@link #decode(ResearchTree, long)}
 * 还原成节点 id 集合，供 JEI「需研究」提示查 {@link ResearchGate}。
 */
public final class ResearchSyncMask {

    private ResearchSyncMask() {
    }

    /** 进掩码的研究节点数（不含根；当前 34）。 */
    public static int nodeCount(ResearchTree tree) {
        int n = 0;
        for (ResearchNode node : tree.nodes().values()) {
            if (!node.root()) {
                n++;
            }
        }
        return n;
    }

    /**
     * 已完成节点集合 → 34 位掩码（只取非根节点；未知 id / 根节点忽略，位序 = JSON 顺序）。
     */
    public static long encode(ResearchTree tree, Collection<String> done) {
        if (done == null || done.isEmpty()) {
            return 0L;
        }
        long mask = 0L;
        int i = 0;
        for (ResearchNode node : tree.nodes().values()) {
            if (node.root()) {
                continue;
            }
            if (done.contains(node.id())) {
                mask |= 1L << i;
            }
            i++;
        }
        return mask;
    }

    /** 34 位掩码 → 已完成研究节点 id 集合（不含根；按树内顺序）。 */
    public static Set<String> decode(ResearchTree tree, long mask) {
        Set<String> out = new LinkedHashSet<>();
        int i = 0;
        for (ResearchNode node : tree.nodes().values()) {
            if (node.root()) {
                continue;
            }
            if ((mask & (1L << i)) != 0L) {
                out.add(node.id());
            }
            i++;
        }
        return out;
    }

    /** 掩码里某位是否置位（越界返回 false）。 */
    public static boolean isSet(ResearchTree tree, long mask, int index) {
        return index >= 0 && index < nodeCount(tree) && (mask & (1L << index)) != 0L;
    }
}
