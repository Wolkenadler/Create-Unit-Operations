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
 * <p>位序 = {@link ResearchTree#nodes()} 里<b>非根节点</b>的 JSON 顺序（当前 0..64；
 * 整棵树 66 节点 = 根 1 + 研究节点 65），
 * 与终端界面 {@code ResearchUiLayout.NODE_COUNT} / {@code ResearchTerminalScreen}
 * 的节点下标逐位一致。根节点 {@code basic_computing} 不进掩码（客户端恒视为已完成）。
 *
 * <p>2026-12-31《药剂与食物》制剂与营养节点（index 65）后研究节点达到 65 个，超过单个
 * {@code long} 的 64 位上限，因此网络包 {@code ResearchSyncPayload} 与掩码全部扩为
 * <b>两个 {@code long}</b>：{@link Bits#low()} 承载节点 0..63，{@link Bits#high()}
 * 的低位承载节点 64..127（high 的 bit 0 = 节点 64）。服务端写用
 * {@link #encode(ResearchTree, Collection)}，客户端收到后按
 * {@link #decode(ResearchTree, long, long)} 还原成节点 id 集合，供 JEI「需研究」提示查
 * {@link ResearchGate}。新增节点时仍须确认不超过 128 个。
 */
public final class ResearchSyncMask {

    /** 单个 long 承载的节点位数。 */
    public static final int BITS_PER_LONG = Long.SIZE;
    /** 两段 long 掩码的节点容量。 */
    public static final int CAPACITY = Long.SIZE * 2;

    private ResearchSyncMask() {
    }

    /** 两段 long 的不可变完成位掩码：low = 节点 0..63，high = 节点 64..127（bit 0 = 节点 64）。 */
    public record Bits(long low, long high) {
        /** 空掩码。 */
        public static final Bits EMPTY = new Bits(0L, 0L);
    }

    /** 进掩码的研究节点数（不含根；当前 65）。 */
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
     * 已完成节点集合 → 两段 long 掩码（上限 128 位；只取非根节点；未知 id / 根节点忽略，位序 = JSON 顺序）。
     */
    public static Bits encode(ResearchTree tree, Collection<String> done) {
        if (done == null || done.isEmpty()) {
            return Bits.EMPTY;
        }
        long low = 0L;
        long high = 0L;
        int i = 0;
        for (ResearchNode node : tree.nodes().values()) {
            if (node.root()) {
                continue;
            }
            if (done.contains(node.id()) && i < CAPACITY) {
                if (i < Long.SIZE) {
                    low |= 1L << i;
                } else {
                    high |= 1L << (i - Long.SIZE);
                }
            }
            i++;
        }
        return new Bits(low, high);
    }

    /** 位掩码 → 已完成研究节点 id 集合（不含根；按树内顺序）。 */
    public static Set<String> decode(ResearchTree tree, Bits mask) {
        return decode(tree, mask.low(), mask.high());
    }

    /** 位掩码 → 已完成研究节点 id 集合（不含根；按树内顺序）。 */
    public static Set<String> decode(ResearchTree tree, long low, long high) {
        Set<String> out = new LinkedHashSet<>();
        int i = 0;
        for (ResearchNode node : tree.nodes().values()) {
            if (node.root()) {
                continue;
            }
            boolean set = i < CAPACITY && (i < Long.SIZE
                    ? (low & (1L << i)) != 0L
                    : (high & (1L << (i - Long.SIZE))) != 0L);
            if (set) {
                out.add(node.id());
            }
            i++;
        }
        return out;
    }

    /** 掩码里某位是否置位（越界返回 false）。 */
    public static boolean isSet(ResearchTree tree, Bits mask, int index) {
        return isSet(tree, mask.low(), mask.high(), index);
    }

    /** 掩码里某位是否置位（越界返回 false）。 */
    public static boolean isSet(ResearchTree tree, long low, long high, int index) {
        if (index < 0 || index >= nodeCount(tree) || index >= CAPACITY) {
            return false;
        }
        return index < Long.SIZE
                ? (low & (1L << index)) != 0L
                : (high & (1L << (index - Long.SIZE))) != 0L;
    }
}
