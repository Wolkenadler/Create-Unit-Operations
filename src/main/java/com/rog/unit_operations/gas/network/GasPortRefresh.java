/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import com.rog.unit_operations.block.GasPipeBlock;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.PortExtenderBlock;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MultiblockController;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

import java.util.HashSet;
import java.util.Set;

/**
 * <b>多方块成型 / 拆解时刷新相邻气体输运件的连接</b> —— 修旧待办
 * 「先放气管、后搭成型机器 ⇒ 气管不长臂」。
 *
 * <h2>🔴 为什么需要它</h2>
 * 标准气体口（{@code machine_gas_port}）对外的 {@code GasHandlers.GAS_HANDLER}
 * 只有在控制器<b>已成型</b>时才交出能力（未成型 ⇒ null）。气管的臂在
 * {@link GasPipeBlock#updateShape} 里按 {@code GasConnection.canConnectTo} 六向重算；
 * 玩家先后放好气管与端口方块、再去补最后一格让机器成型时，<b>端口那一格的方块态没有变</b>
 * ⇒ 邻格气管收不到 {@code updateShape} / {@code neighborChanged} ⇒ 臂一直不长
 * （拆机器时同理：机器散了，臂还挂着）。
 *
 * <h2>🔴 怎么修</h2>
 * 控制器 {@code applyFormed} 在成型态真正翻转时调用本类：
 * <ul>
 *   <li>遍历布局里全部 {@code unit_operations:machine_gas_port} 格（世界坐标 = 控制器 +
 *       {@link MachineSpec#worldOffset}）；</li>
 *   <li>对该格六邻里的输运件：{@link GasPipeBlock} 直接重算六臂
 *       （{@link GasPipeBlock#updateBlockState}）并写回；其它输运件（智能管 / 阀 / 泵）
 *       不靠方块态表达连接，只需重新传播压力；</li>
 *   <li>若邻格是 {@code port_extender}（拓展接口转发同一份宿主能力），沿它继续看一圈
 *       （级联也覆盖，带 visited 防环）。</li>
 * </ul>
 * 只在成型翻转（罕见事件）跑一次，不是每 tick 扫描。
 */
public final class GasPortRefresh {

    /** 标准气体口方块 id（与布局表 expectedId 同字面量）。 */
    private static final String GAS_PORT_ID = "unit_operations:machine_gas_port";

    private GasPortRefresh() {
    }

    /**
     * 控制器成型态翻转后调用：刷新它名下所有标准气体口周围的气体输运件。
     *
     * @param level      世界（服务端才处理）
     * @param controller 成型态刚翻转的控制器
     */
    public static void refreshAroundMachine(Level level, MultiblockController controller) {
        if (level == null || level.isClientSide || controller == null) {
            return;
        }
        MachineSpec spec = controller.spec();
        BlockPos controllerPos = controller.controllerPos();
        Direction facing = controller.controllerFacing();
        if (spec == null || controllerPos == null || facing == null
                || !facing.getAxis().isHorizontal()) {
            return;
        }
        int machineFacing = PoolGeometry.facingIndexFrom2D(facing.get2DDataValue());
        Set<BlockPos> visited = new HashSet<>();
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            if (spec.role(cell) != MachineRole.GAS
                    || !GAS_PORT_ID.equals(spec.expectedId(cell))) {
                continue;
            }
            int[] offset = spec.worldOffset(cell, machineFacing);
            BlockPos portPos = controllerPos.offset(offset[0], offset[1], offset[2]);
            refreshNeighbours(level, portPos, visited);
        }
    }

    private static void refreshNeighbours(Level level, BlockPos center, Set<BlockPos> visited) {
        for (Direction dir : Direction.values()) {
            BlockPos neighbourPos = center.relative(dir);
            if (!visited.add(neighbourPos)) {
                continue;
            }
            BlockState neighbourState = level.getBlockState(neighbourPos);
            Block block = neighbourState.getBlock();
            if (block instanceof PortExtenderBlock) {
                // 拓展接口原样转发同一个宿主气体口：沿它再看一圈（级联覆盖）。
                refreshNeighbours(level, neighbourPos, visited);
                continue;
            }
            if (block instanceof GasPipeBlock pipe) {
                BlockState updated = pipe.updateBlockState(
                        neighbourState, dir.getOpposite(), null, level, neighbourPos);
                if (updated != neighbourState) {
                    level.setBlock(neighbourPos, updated, Block.UPDATE_ALL);
                    neighbourState = updated;
                }
                GasPropagator.propagateChangedPipe(level, neighbourPos, neighbourState);
                GasPropagator.resetAffectedFluidNetworks(level, neighbourPos, null);
            } else if (block instanceof GasTransportBlock) {
                GasPropagator.propagateChangedPipe(level, neighbourPos, neighbourState);
                GasPropagator.resetAffectedFluidNetworks(level, neighbourPos, null);
            }
        }
    }
}
