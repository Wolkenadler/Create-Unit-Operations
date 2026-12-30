/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.ComputerNetworkManager;
import com.rog.unit_operations.blockentity.TerminalNetworkState;
import com.rog.unit_operations.bootstrap.ModComputerBlocks;
import com.rog.unit_operations.network.ComputerWireSync;
import com.rog.unit_operations.research.ComputerCableGraph;
import com.rog.unit_operations.research.ComputerLinkSavedData;
import com.rog.unit_operations.research.ComputerNetworkRules;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * <b>数据线交互（服务端）</b> —— 选起点 / 连线 / 断开 / 剪全部 / 查看；只按方块 id 识别
 * 我方数据接线柱（{@code unit_operations:data_connector}）。
 */
public final class ComputerCableInteractions {

    private ComputerCableInteractions() {
    }

    private static final String KEY_START = "uo_cable_start";
    private static final String KEY_START_DIM = "uo_cable_dim";
    private static final String KEY_START_TIME = "uo_cable_time";
    /** 起点有效期（tick，30 秒）。 */
    private static final long START_TTL_TICKS = 600L;

    /** 是否数据接线柱（只认我方 {@code unit_operations:data_connector}）。 */
    public static boolean isConnector(Level level, BlockPos pos) {
        if (level == null || pos == null || !level.isLoaded(pos)) {
            return false;
        }
        return TerminalNetworkState.isConnectorId(TerminalNetworkState.blockIdOf(level.getBlockState(pos)));
    }

    /**
     * 接线器右键总入口（数据线 / 空手）。
     *
     * @return 是否已处理（true = 调用方应取消方块默认交互）
     */
    public static boolean handleConnectorClick(ServerLevel server, ServerPlayer player, BlockPos pos,
                                               ItemStack held, InteractionHand hand, boolean sneaking) {
        if (!isConnector(server, pos)) {
            return false;
        }
        boolean cable = held.is(ModComputerBlocks.DATA_CABLE.get());
        boolean empty = held.isEmpty();
        if (!cable && !empty) {
            return false; // 其它物品不处理，交回方块 / 物品自身
        }
        ComputerLinkSavedData data = ComputerLinkSavedData.get(server);
        CompoundTag pd = player.getPersistentData();
        if (sneaking) {
            // 空手潜行 / 手持数据线潜行：断开该柱全部并返还
            int removed = data.removeAllAt(pos);
            clearStart(pd);
            if (removed > 0) {
                refund(player, removed);
                ComputerWireSync.broadcast(server);
                ComputerNetworkManager.markAllDirty(server);
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.data_cable.cut_all", removed), true);
            } else {
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.data_cable.no_links"), true);
            }
            return true;
        }
        if (empty) {
            // 空手右键：报状态
            int degree = data.degreeOf(pos);
            List<BlockPos> peers = data.peersOf(pos);
            if (degree == 0) {
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.data_cable.status_empty"), false);
            } else {
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < peers.size(); i++) {
                    if (i > 0) {
                        sb.append(", ");
                    }
                    BlockPos p = peers.get(i);
                    sb.append(p.getX()).append(',').append(p.getY()).append(',').append(p.getZ());
                }
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.data_cable.status_links", degree, sb.toString()), false);
            }
            return true;
        }
        // 手持数据线
        BlockPos start = readStart(server, pd);
        if (start == null) {
            writeStart(pd, server, pos);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.data_cable.start_selected",
                    pos.getX(), pos.getY(), pos.getZ()), true);
            return true;
        }
        if (start.equals(pos)) {
            clearStart(pd);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.data_cable.start_cancelled"), true);
            return true;
        }
        if (data.isLinked(start, pos)) {
            data.removeLink(start, pos);
            refund(player, 1);
            ComputerWireSync.broadcast(server);
            ComputerNetworkManager.markAllDirty(server);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.data_cable.disconnected"), true);
            return true;
        }
        // 校验新链接
        if (!isConnector(server, start)) {
            clearStart(pd);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.data_cable.invalid_start"), true);
            return true;
        }
        // 2026-12-30 修复「两柱相距较远时永远连不上」：discover 只沿 6 邻接 + 已有 Links
        // 从单一种子出发；B 不在 A 的连通分量里时不在 nodes 中 → checkLink 误判 NOT_CONNECTOR。
        // 先后发现 A / B 各自所在分量并合并，checkLink 才能在合并后的图上校验两端与组件规模。
        Map<ComputerCableGraph.Pos, ComputerCableGraph.Node> nodes = discover(server, start, data);
        ComputerCableGraph.Pos targetPos = TerminalNetworkState.toPos(pos);
        if (!nodes.containsKey(targetPos)) {
            nodes.putAll(discover(server, pos, data));
        }
        Set<ComputerCableGraph.Link> graphLinks = data.toGraphLinks();
        int check = ComputerCableGraph.checkLink(TerminalNetworkState.toPos(start),
                TerminalNetworkState.toPos(pos), nodes, graphLinks);
        if (check != ComputerCableGraph.LINK_OK) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.data_cable.rejected." + rejectKey(check)), true);
            return true;
        }
        if (!player.getAbilities().instabuild) {
            held.shrink(1);
        }
        data.addLink(start, pos);
        ComputerWireSync.broadcast(server);
        ComputerNetworkManager.markAllDirty(server);
        writeStart(pd, server, pos); // 起点顺延到 B，方便连续拉线（A→B→C…）
        player.displayClientMessage(Component.translatable(
                "message.unit_operations.data_cable.connected"), true);
        return true;
    }

    private static String rejectKey(int code) {
        return switch (code) {
            case ComputerCableGraph.LINK_SELF -> "self";
            case ComputerCableGraph.LINK_NOT_CONNECTOR -> "not_connector";
            case ComputerCableGraph.LINK_TOO_FAR -> "too_far";
            case ComputerCableGraph.LINK_DUPLICATE -> "duplicate";
            case ComputerCableGraph.LINK_DEGREE_FULL -> "degree_full";
            case ComputerCableGraph.LINK_COMPONENT_TOO_LARGE -> "too_large";
            default -> "unknown";
        };
    }

    private static BlockPos readStart(ServerLevel server, CompoundTag pd) {
        if (!pd.contains(KEY_START_DIM) || !server.dimension().location().toString().equals(pd.getString(KEY_START_DIM))) {
            clearStart(pd);
            return null;
        }
        long now = server.getGameTime();
        if (pd.contains(KEY_START_TIME) && now - pd.getLong(KEY_START_TIME) > START_TTL_TICKS) {
            clearStart(pd);
            return null;
        }
        if (!pd.contains(KEY_START)) {
            return null;
        }
        long packed = pd.getLong(KEY_START);
        return BlockPos.of(packed);
    }

    private static void writeStart(CompoundTag pd, ServerLevel server, BlockPos pos) {
        pd.putLong(KEY_START, pos.asLong());
        pd.putString(KEY_START_DIM, server.dimension().location().toString());
        pd.putLong(KEY_START_TIME, server.getGameTime());
    }

    private static void clearStart(CompoundTag pd) {
        pd.remove(KEY_START);
        pd.remove(KEY_START_DIM);
        pd.remove(KEY_START_TIME);
    }

    /** 给玩家或掉落物返还数据线。 */
    public static void refund(Player player, int count) {
        if (count <= 0) {
            return;
        }
        ItemStack stack = new ItemStack(ModComputerBlocks.DATA_CABLE.get(), count);
        if (!player.addItem(stack)) {
            player.drop(stack, false);
        }
    }

    /**
     * 从种子出发发现连通组件内的全部节点（6 邻接 + 接线器 Links），供链接合法性校验。
     * 只访问已加载区块；节点上限 512 + 64 防爆炸。
     */
    private static Map<ComputerCableGraph.Pos, ComputerCableGraph.Node> discover(
            ServerLevel server, BlockPos seed, ComputerLinkSavedData data) {
        Map<ComputerCableGraph.Pos, ComputerCableGraph.Node> nodes = new HashMap<>();
        Set<ComputerCableGraph.Pos> visited = new HashSet<>();
        ArrayDeque<ComputerCableGraph.Pos> queue = new ArrayDeque<>();
        ComputerCableGraph.Pos s = TerminalNetworkState.toPos(seed);
        nodes.put(s, ComputerCableGraph.Node.connector(s));
        visited.add(s);
        queue.add(s);
        int limit = ComputerNetworkRules.MAX_COMPONENT_NODES + 64;
        while (!queue.isEmpty() && nodes.size() < limit) {
            ComputerCableGraph.Pos cur = queue.poll();
            BlockPos cpos = TerminalNetworkState.toBlock(cur);
            ComputerCableGraph.Node node = nodes.get(cur);
            if (node != null && node.type() == ComputerCableGraph.NODE_CONNECTOR) {
                for (BlockPos peerBp : data.peersOf(cpos)) {
                    if (!server.isLoaded(peerBp)) {
                        continue;
                    }
                    String id = TerminalNetworkState.blockIdOf(server.getBlockState(peerBp));
                    if (!TerminalNetworkState.isConnectorId(id)) {
                        continue;
                    }
                    ComputerCableGraph.Pos pp = TerminalNetworkState.toPos(peerBp);
                    if (visited.add(pp)) {
                        nodes.put(pp, ComputerCableGraph.Node.connector(pp));
                        queue.add(pp);
                    }
                }
            }
            for (int[] d : ComputerCableGraph.DIRS6) {
                BlockPos nb = cpos.offset(d[0], d[1], d[2]);
                if (!server.isLoaded(nb)) {
                    continue;
                }
                ComputerCableGraph.Pos np = TerminalNetworkState.toPos(nb);
                if (visited.contains(np)) {
                    continue;
                }
                String id = TerminalNetworkState.blockIdOf(server.getBlockState(nb));
                if (TerminalNetworkState.isTerminalId(id)) {
                    visited.add(np);
                    nodes.put(np, ComputerCableGraph.Node.terminal(np));
                    queue.add(np);
                } else if (TerminalNetworkState.isConnectorId(id)) {
                    visited.add(np);
                    nodes.put(np, ComputerCableGraph.Node.connector(np));
                    queue.add(np);
                } else if (TerminalNetworkState.roleOfId(id) != null) {
                    visited.add(np);
                    nodes.put(np, ComputerCableGraph.Node.cabinet(np, TerminalNetworkState.roleOfId(id)));
                    queue.add(np);
                }
            }
        }
        return nodes;
    }

    /** 清理某接线器被拆 / 爆炸 / 活塞后的全部链接并掉落数据线（方块事件调用）。 */
    public static int cleanupConnectorRemoved(ServerLevel server, BlockPos pos) {
        ComputerLinkSavedData data = ComputerLinkSavedData.get(server);
        if (data.degreeOf(pos) == 0) {
            return 0;
        }
        int removed = data.removeAllAt(pos);
        if (removed > 0) {
            ItemStack drop = new ItemStack(ModComputerBlocks.DATA_CABLE.get(), removed);
            net.minecraft.world.Containers.dropItemStack(server, pos.getX() + 0.5, pos.getY() + 0.5,
                    pos.getZ() + 0.5, drop);
            ComputerWireSync.broadcast(server);
            ComputerNetworkManager.markAllDirty(server);
        }
        return removed;
    }
}
