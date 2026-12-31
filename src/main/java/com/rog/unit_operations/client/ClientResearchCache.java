/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.research.ResearchSyncMask;
import com.rog.unit_operations.research.ResearchTree;

import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;

/**
 * <b>客户端研究进度缓存</b>（只住 client 包；专用服务器不加载）。
 *
 * <p>由 {@code ResearchSyncPayload} 的客户端处理（{@code enqueueWork}）调用
 * {@link #update(long, long)} 写入：两段 {@code long} 位掩码按
 * {@link ResearchSyncMask#decode(ResearchTree, long, long)} 还原成已完成节点 id 集合
 * （恒含根节点 {@code basic_computing}）。JEI「需研究」装饰器读 {@link #done()}。
 *
 * <p>未同步时 / 单人刚进服瞬间：集合只有根节点（所有研究节点视为未完成），
 * 装饰器据此显示锁定提示；不抛异常。
 */
public final class ClientResearchCache {

    private static volatile long maskLow;
    private static volatile long maskHigh;
    private static volatile Set<String> done = rootOnly();
    private static volatile boolean synced;

    private ClientResearchCache() {
    }

    private static Set<String> rootOnly() {
        return Collections.singleton(ResearchTree.bundled().rootId());
    }

    /** 用服务器发来的位掩码覆盖缓存（客户端主线程调用）。 */
    public static void update(long newLow, long newHigh) {
        ResearchTree tree = ResearchTree.bundled();
        Set<String> set = new LinkedHashSet<>();
        set.add(tree.rootId());
        set.addAll(ResearchSyncMask.decode(tree, newLow, newHigh));
        done = Collections.unmodifiableSet(set);
        maskLow = newLow;
        maskHigh = newHigh;
        synced = true;
    }

    /** 重置为「只有根节点」、回到未同步态（断线 / 切世界时用）。 */
    public static void clear() {
        maskLow = 0L;
        maskHigh = 0L;
        done = rootOnly();
        synced = false;
    }

    /** 是否已收到过服务器的进度同步（未同步前 JEI 提示不画，避免进服瞬间误报）。 */
    public static boolean isSynced() {
        return synced;
    }

    /** 已完成节点 id 集合（不可变；恒含根节点）。 */
    public static Set<String> done() {
        return done;
    }

    /** 最近一次同步的位掩码低段（节点 0..63）。 */
    public static long maskLow() {
        return maskLow;
    }

    /** 最近一次同步的位掩码高段（节点 64..127；bit 0 = 节点 64）。 */
    public static long maskHigh() {
        return maskHigh;
    }

    /** 该节点是否已完成（根节点恒为真）。 */
    public static boolean isDone(String nodeId) {
        return nodeId != null && done.contains(nodeId);
    }
}
