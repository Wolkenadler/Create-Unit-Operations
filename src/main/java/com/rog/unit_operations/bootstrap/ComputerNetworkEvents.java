/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ComputerCableInteractions;
import com.rog.unit_operations.block.PowerConnectorSpoolItem;
import com.rog.unit_operations.blockentity.ComputerNetworkManager;
import com.rog.unit_operations.blockentity.TerminalNetworkState;
import com.rog.unit_operations.network.ComputerWireSync;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;

import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.level.PistonEvent;

import java.util.HashSet;
import java.util.Set;

/**
 * <b>计算设备新架构 v6 · 全局方块 / 数据线 / 区块事件</b>（游戏总线）。
 *
 * <ul>
 *   <li>数据接线柱（{@code unit_operations:data_connector}）右键：数据线轴连 / 空线轴断 / 剪全部 / 查看；</li>
 *   <li>拆 / 放 / 爆炸 / 活塞：清理失效 Links 并返还数据线轴；给已加载终端标 dirty（下一 tick 合并重算）；</li>
 *   <li>区块加载 / 卸载：标 dirty（未加载冻结在终端重算时判定）；</li>
 *   <li>玩家登录 / 重生 / 换维度：补发本维数据线链接表（渲染用）。</li>
 * </ul>
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class ComputerNetworkEvents {

    private ComputerNetworkEvents() {
    }

    /**
     * 接线器右键：手持 data_cable_spool 连线 / 断链；手持 createaddition:spool 空线轴断链；
     * 空手潜行或手持线轴潜行剪全部；空手查看。
     * <p>🔸 2026-12-31 线轴化：旧 {@code data_cable} 为中间件，不再进入本路由。
     */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        if (event.getSide().isClient()) {
            return;
        }
        if (!(event.getLevel() instanceof ServerLevel server)) {
            return;
        }
        BlockPos pos = event.getPos();
        if (!ComputerCableInteractions.isConnector(server, pos)) {
            return;
        }
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        ItemStack stack = event.getItemStack();
        boolean loadedSpool = stack.is(ModComputerBlocks.DATA_CABLE_SPOOL.get());
        boolean emptySpool = PowerConnectorSpoolItem.isEmptySpool(stack);
        if (!loadedSpool && !emptySpool && !stack.isEmpty()) {
            return; // 其它物品（含旧 data_cable 中间件）不处理，交回方块 / 物品自身
        }
        boolean handled = ComputerCableInteractions.handleConnectorClick(server, player, pos, stack,
                event.getHand(), player.isShiftKeyDown());
        if (handled) {
            event.setCanceled(true);
            event.setCancellationResult(InteractionResult.SUCCESS);
        }
    }

    /** 玩家 / 实体拆方块：接线器拆掉 → 清理 Links 并掉落数据线轴；计算机节点 → 标 dirty。 */
    @SubscribeEvent
    public static void onBlockBreak(BlockEvent.BreakEvent event) {
        if (event.isCanceled() || !(event.getLevel() instanceof ServerLevel server)) {
            return;
        }
        BlockPos pos = event.getPos();
        BlockState state = event.getState();
        String id = TerminalNetworkState.blockIdOf(state);
        if (TerminalNetworkState.isConnectorId(id)) {
            ComputerCableInteractions.cleanupConnectorRemoved(server, pos);
        } else if (isComputerId(id)) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    /** 放方块：计算机节点 / 接线器 → 标 dirty。 */
    @SubscribeEvent
    public static void onEntityPlace(BlockEvent.EntityPlaceEvent event) {
        if (!(event.getLevel() instanceof ServerLevel server)) {
            return;
        }
        String id = TerminalNetworkState.blockIdOf(event.getPlacedBlock());
        if (TerminalNetworkState.isConnectorId(id) || isComputerId(id)) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    /** 爆炸：接线器被炸 → 清理 Links 并掉落数据线轴；计算机节点受影响 → 标 dirty。 */
    @SubscribeEvent
    public static void onExplosion(ExplosionEvent.Detonate event) {
        if (!(event.getLevel() instanceof ServerLevel server)) {
            return;
        }
        boolean dirty = false;
        Set<BlockPos> connectors = new HashSet<>();
        for (BlockPos pos : event.getAffectedBlocks()) {
            if (!server.isLoaded(pos)) {
                continue;
            }
            String id = TerminalNetworkState.blockIdOf(server.getBlockState(pos));
            if (TerminalNetworkState.isConnectorId(id)) {
                connectors.add(pos.immutable());
            } else if (isComputerId(id)) {
                dirty = true;
            }
        }
        for (BlockPos p : connectors) {
            ComputerCableInteractions.cleanupConnectorRemoved(server, p);
        }
        if (dirty || !connectors.isEmpty()) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    /** 活塞：正前方那一格若是接线器 / 被推走后链接失效 → 清理 + 标 dirty。 */
    @SubscribeEvent
    public static void onPiston(PistonEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel server)) {
            return;
        }
        BlockPos front = event.getFaceOffsetPos();
        if (front == null) {
            return;
        }
        boolean far = false;
        boolean stillConnector = false;
        if (server.isLoaded(front)) {
            String id = TerminalNetworkState.blockIdOf(server.getBlockState(front));
            if (TerminalNetworkState.isConnectorId(id)) {
                far = true;
                stillConnector = true; // 接线柱 pushReaction=BLOCK：活塞推不动，链接仍然有效
            } else if (isComputerId(id)) {
                far = true;
            }
        }
        // 链接对端已不是接线柱（被推走 / 推毁）→ 清理并返还数据线；
        // 仍留在原位（被活塞顶住 / 推不动）→ 保留链接，不误剪。
        int removed = stillConnector ? 0 : ComputerCableInteractions.cleanupConnectorRemoved(server, front);
        if (far || removed > 0) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    /** 区块加载 / 卸载 → 标 dirty（终端重算时对未加载节点区块冻结上次快照）。 */
    @SubscribeEvent
    public static void onChunkLoad(ChunkEvent.Load event) {
        if (event.getLevel() instanceof ServerLevel server) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    @SubscribeEvent
    public static void onChunkUnload(ChunkEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel server) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    /** 玩家登录 / 重生 / 换维度：补发本维数据线链接表。 */
    @SubscribeEvent
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            ComputerWireSync.sendTo(player);
        }
    }

    @SubscribeEvent
    public static void onPlayerRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            ComputerWireSync.sendTo(player);
        }
    }

    @SubscribeEvent
    public static void onPlayerChangedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            ComputerWireSync.sendTo(player);
        }
    }

    private static boolean isComputerId(String id) {
        return TerminalNetworkState.isTerminalId(id) || TerminalNetworkState.roleOfId(id) != null;
    }
}
