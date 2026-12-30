/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.research.ComputerLinkSavedData;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.entity.BlockEntity;

import java.util.Collections;
import java.util.Set;
import java.util.WeakHashMap;
import java.util.concurrent.ConcurrentHashMap;

/**
 * <b>计算设备新架构 v6 · 已加载终端索引 + dirty 广播 + 驱动租约</b>（服务端内存，不落盘）。
 *
 * <ul>
 *   <li>终端 BE 载入 / 每 tick 登记自己的坐标；移除时注销；</li>
 *   <li>{@link #markAllDirty(ServerLevel)}：任何计算机节点 / 接线器 / 数据线变化 → 给已加载终端
 *       置 dirty（通常 1~4 台），下一 tick 合并重算；</li>
 *   <li>{@link #isDriver(ServerLevel, NetworkTerminalHost)}：多终端共享同一
 *       {@code ResearchState} 时，按最小坐标的「就绪」终端驱动队列，防双倍推进 / 重复扣 FE。</li>
 * </ul>
 */
public final class ComputerNetworkManager {

    private ComputerNetworkManager() {
    }

    private static final java.util.Map<ServerLevel, Set<BlockPos>> TERMINALS =
            Collections.synchronizedMap(new WeakHashMap<>());

    /** 登记一个已加载终端。 */
    public static void register(ServerLevel level, BlockPos pos) {
        if (level == null || pos == null) {
            return;
        }
        TERMINALS.computeIfAbsent(level, k -> Collections.newSetFromMap(new ConcurrentHashMap<>()))
                .add(pos.immutable());
    }

    /** 注销（终端被移除）。 */
    public static void unregister(ServerLevel level, BlockPos pos) {
        if (level == null || pos == null) {
            return;
        }
        Set<BlockPos> set = TERMINALS.get(level);
        if (set != null) {
            set.remove(pos);
        }
    }

    /** 某维度已加载终端坐标集合（实时视图；ConcurrentHashMap 集合可安全遍历，
     *  2026-12-28：不再每次 Set.copyOf（isDriver 每 tick 每终端调一次））。 */
    public static Set<BlockPos> terminals(ServerLevel level) {
        Set<BlockPos> set = TERMINALS.get(level);
        return set == null ? Set.of() : set;
    }

    /** 给该维度所有已加载终端标 dirty。 */
    public static void markAllDirty(ServerLevel level) {
        if (level == null) {
            return;
        }
        for (BlockPos pos : terminals(level)) {
            // 2026-12-29：未加载区块的坐标直接跳过 —— getBlockEntity 会同步加载区块。
            if (!level.isLoaded(pos)) {
                continue;
            }
            if (level.getBlockEntity(pos) instanceof NetworkTerminalHost t) {
                t.scheduleNetworkRescan();
            }
        }
    }

    /**
     * 驱动租约：多宿主共享同一份世界研究队列时只让一个宿主推进。
     *
     * <p>2026-12-28 木质研究桌纳入：<b>计算终端（{@link NetworkTerminalHost}，晶体管 / 小型机）
     * 优先</b> —— 只要有任意已加载、就绪的计算终端，就在它们之间按坐标字典序最小者驱动；
     * 只有不存在就绪计算终端时，才在其它已登记宿主（木质研究桌）里选坐标最小者。
     * ⇒ 桌 + 主机 / 小型机并存不会双倍推进或重复扣费；只有桌子时桌子驱动。
     */
    public static boolean isDriver(ServerLevel level, ResearchTerminalHost self) {
        if (level == null || self == null || !self.isDriveReady()) {
            return false;
        }
        BlockPos minTerminal = null;
        BlockPos minOther = null;
        for (BlockPos pos : terminals(level)) {
            if (!level.isLoaded(pos)) {
                continue;
            }
            BlockEntity be = level.getBlockEntity(pos);
            if (!(be instanceof ResearchTerminalHost t) || !t.isDriveReady()) {
                continue;
            }
            if (be instanceof NetworkTerminalHost) {
                if (minTerminal == null || ComputerLinkSavedData.compare(pos, minTerminal) < 0) {
                    minTerminal = pos;
                }
            } else if (minOther == null || ComputerLinkSavedData.compare(pos, minOther) < 0) {
                minOther = pos;
            }
        }
        BlockPos chosen = minTerminal != null ? minTerminal : minOther;
        return chosen != null && chosen.equals(self.getBlockPos());
    }
}
