/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.simibubi.create.content.fluids.FluidPropagator;
import com.simibubi.create.content.fluids.pipes.FluidPipeBlock;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

import java.util.HashSet;
import java.util.Set;

/**
 * <b>多方块成型 / 拆解时刷新相邻 Create 流体输运件的连接与能力缓存</b> ——
 * {@link com.rog.unit_operations.gas.network.GasPortRefresh} 的流体对应物。
 *
 * <h2>🔴 为什么需要它</h2>
 * 标准流体口（{@code machine_fluid_port}）只有在控制器<b>已成型</b>时才交出
 * {@code Capabilities.FluidHandler.BLOCK}（未成型 ⇒ {@code null}）。玩家常见的
 * 「先放流体管、再补最后一格让机器成型」顺序下，端口那格的方块态<b>不会变化</b>，
 * Create 6.0.10 的两层缓存都不会自己失效：
 * <ul>
 *   <li><b>管道臂 / 连接表</b>：{@link FluidPipeBlock} 的连接臂只在
 *       {@code updateShape} 里按 {@code FluidPropagator.hasFluidCapability} 重算；
 *       {@code FluidTransportBehaviour#interfaces} 的 {@code PipeConnection} 也只在
 *       {@code initialize} / {@code wipePressure} 时重建。</li>
 *   <li><b>端点能力缓存</b>：{@code FlowSource.FluidHandler} 用 NeoForge
 *       {@code BlockCapabilityCache} 缓存 {@code level.getCapability(...)} 的结果
 *       （含 {@code null}），该缓存只会被 {@code Level#invalidateCapabilities(BlockPos)}
 *       或 BE 移除失效 —— 端口成型不改变方块态，缓存会一直停在 {@code null}。</li>
 * </ul>
 * 因此成型态翻转时必须三件事一起做：
 * <ol>
 *   <li>对端口格（及级联 {@code port_extender} 格）调 {@code level.invalidateCapabilities}，
 *       清掉 NeoForge / Create 的端点能力缓存；</li>
 *   <li>对相邻 {@link FluidPipeBlock} 调 {@code updateBlockState} 重算六臂并在方块态
 *       变化时 {@code setBlock}；</li>
 *   <li>对相邻输运件调 {@code FluidPropagator.propagateChangedPipe}（内部经
 *       {@code wipePressure} 重建连接表、并触发范围内泵的 {@code updatePipesOnSide}）
 *       与 {@code resetAffectedFluidNetworks}（复位已有流向）。</li>
 * </ol>
 *
 * <h2>🔴 覆盖范围</h2>
 * <ul>
 *   <li>布局里全部 {@code machine_fluid_port} 格（{@link MachineRole#FLUID_IN} /
 *       {@link MachineRole#FLUID_OUT}）；</li>
 *   <li>邻接的 {@link PortExtenderBlock} 递归级联（带 visited 防环）；</li>
 *   <li>直接相邻的其它 Create 流体输运件（泵 / 阀 / 智能管 / 玻璃管 / 包壳管——
 *       凡 {@code FluidPropagator.getPipe} 非 null 的方块）。</li>
 * </ul>
 * 只在成型翻转（罕见事件）跑一次，不是每 tick 扫描。
 */
public final class MachineFluidPortRefresh {

    /** 标准流体口方块 id（与布局表 expectedId 同字面量）。 */
    private static final String FLUID_PORT_ID = "unit_operations:machine_fluid_port";

    private MachineFluidPortRefresh() {
    }

    /**
     * <b>纯逻辑：某一格是不是标准流体口</b>（{@code FLUID_IN} / {@code FLUID_OUT}
     * 且期望方块 id 为 {@code machine_fluid_port}）。
     *
     * @param spec 布局（可为 null）
     * @param cell 格号
     * @return 是标准流体口格 → true
     */
    public static boolean isFluidPortCell(MachineSpec spec, int cell) {
        if (spec == null || cell < 0 || cell >= spec.cellCount()) {
            return false;
        }
        MachineRole role = spec.role(cell);
        return (role == MachineRole.FLUID_IN || role == MachineRole.FLUID_OUT)
                && FLUID_PORT_ID.equals(spec.expectedId(cell));
    }

    /**
     * 控制器成型态翻转后调用：刷新它名下所有标准流体口周围（含拓展接口级联）的
     * Create 流体输运件连接与端点能力缓存。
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
            if (!isFluidPortCell(spec, cell)) {
                continue;
            }
            int[] offset = spec.worldOffset(cell, machineFacing);
            BlockPos portPos = controllerPos.offset(offset[0], offset[1], offset[2]);
            if (!level.isLoaded(portPos)) {
                continue;
            }
            // 端口格上可能挂着相邻管道的 BlockCapabilityCache（缓存了 null）。
            level.invalidateCapabilities(portPos);
            refreshNeighbours(level, portPos, visited);
        }
    }

    private static void refreshNeighbours(Level level, BlockPos center, Set<BlockPos> visited) {
        for (Direction dir : Direction.values()) {
            BlockPos neighbourPos = center.relative(dir);
            if (!level.isLoaded(neighbourPos)) {
                continue;
            }
            if (!visited.add(neighbourPos)) {
                continue;
            }
            BlockState neighbourState = level.getBlockState(neighbourPos);
            Block block = neighbourState.getBlock();
            if (block instanceof PortExtenderBlock) {
                // 拓展接口原样转发宿主能力：其格上也可能挂了能力缓存；沿它级联。
                level.invalidateCapabilities(neighbourPos);
                refreshNeighbours(level, neighbourPos, visited);
                continue;
            }
            if (block instanceof FluidPipeBlock pipe) {
                // 重算六臂：与 FluidPipeBlock.updateShape 同一调用口径
                // （被重算的是朝向宿主的那一面，另一面保持不动）。
                Direction toCenter = dir.getOpposite();
                BlockState updated = pipe.updateBlockState(
                        neighbourState, toCenter, toCenter.getOpposite(), level, neighbourPos);
                if (updated != neighbourState) {
                    level.setBlock(neighbourPos, updated, Block.UPDATE_ALL);
                    neighbourState = updated;
                }
                FluidPropagator.propagateChangedPipe(level, neighbourPos, neighbourState);
                FluidPropagator.resetAffectedFluidNetworks(level, neighbourPos, null);
            } else if (FluidPropagator.getPipe(level, neighbourPos) != null) {
                // 泵 / 阀 / 智能管 / 玻璃管 / 包壳管等：重建连接表并触发泵重算。
                FluidPropagator.propagateChangedPipe(level, neighbourPos, neighbourState);
                FluidPropagator.resetAffectedFluidNetworks(level, neighbourPos, null);
            }
        }
    }
}
