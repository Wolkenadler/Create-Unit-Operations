/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import com.rog.unit_operations.block.GasConnection;
import com.rog.unit_operations.block.GasPipeBlock;
import com.rog.unit_operations.block.GasPumpBlock;
import com.rog.unit_operations.block.GasVenting;
import com.rog.unit_operations.blockentity.GasPumpBlockEntity;
import com.rog.unit_operations.gas.GasHandlers;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;

/**
 * <b>气体管网的压力传播（事件驱动）</b> —— Create {@code FluidPropagator} 的换皮，
 * 半径 {@value #GAS_PUMP_RANGE} 格；只认 {@link GasHandlers#GAS_HANDLER} 与
 * {@link GasTransportBlock}。
 */
public final class GasPropagator {

    /** 泵压传播半径（Create {@code mechanicalPumpRange} 默认值）。 */
    public static final int GAS_PUMP_RANGE = 16;

    /** 区块加载首 tick 传播的覆盖去重窗口（刻）。 */
    private static final int LOAD_COVERAGE_TICKS = 8;

    /** 按世界弱引用记录「最近一次首次加载传播覆盖过的位置」（只留最新窗口，不拖世界）。 */
    private static final Map<Level, LoadCoverage> LOAD_COVERAGE = new WeakHashMap<>();

    private static final class LoadCoverage {
        long tick = Long.MIN_VALUE;
        final Set<BlockPos> covered = new HashSet<>();
    }

    private GasPropagator() {
    }

    /**
     * 拓扑 / 阀 / 滤网 / 泵速变化时调用：从变更格 BFS（≤ {@link #GAS_PUMP_RANGE}），
     * 逐格清压；发现泵后让其按侧重新分压。
     */
    public static void propagateChangedPipe(LevelAccessor world, BlockPos pipePos, BlockState pipeState) {
        propagateChangedPipeCollect(world, pipePos, pipeState);
    }

    /**
     * <b>区块加载首 tick 的传播</b>：同一连通片在一小段时间内只跑一次整段 BFS。
     * <p>🔴 2026-12-29 性能：此前 100+ 根管各自在 firstTick 跑一次半径 16 BFS（加载尖峰）。
     * 这里按「已覆盖位置」去重：同一窗口内已被邻居的 BFS 覆盖过的管直接跳过；
     * 真实拓扑 / 压力语义不变（第一次 BFS 已把整片清压并让泵分压）。
     */
    public static void propagateOnLoad(Level level, BlockPos pipePos, BlockState pipeState) {
        if (level == null || pipePos == null) {
            return;
        }
        long now = level.getGameTime();
        synchronized (LOAD_COVERAGE) {
            LoadCoverage cov = LOAD_COVERAGE.get(level);
            if (cov == null || now - cov.tick > LOAD_COVERAGE_TICKS || now < cov.tick) {
                cov = new LoadCoverage();
                cov.tick = now;
                LOAD_COVERAGE.put(level, cov);
            }
            if (cov.covered.contains(pipePos)) {
                return;
            }
        }
        Set<BlockPos> visited = propagateChangedPipeCollect(level, pipePos, pipeState);
        synchronized (LOAD_COVERAGE) {
            LoadCoverage cov = LOAD_COVERAGE.get(level);
            if (cov != null && now - cov.tick <= LOAD_COVERAGE_TICKS && now >= cov.tick) {
                cov.covered.addAll(visited);
            }
        }
    }

    private static Set<BlockPos> propagateChangedPipeCollect(LevelAccessor world, BlockPos pipePos,
                                                             BlockState pipeState) {
        // 2026-12-28 性能：用 ArrayDeque 代替 ArrayList.remove(0)（后者 O(n²)，
        // 加载区块时每根管道 firstTick 都跑一次整网 BFS，会卡服务端线程）。
        java.util.ArrayDeque<SearchEntry> frontier = new java.util.ArrayDeque<>();
        Set<BlockPos> visited = new HashSet<>();
        Set<PumpTarget> discoveredPumps = new HashSet<>();
        frontier.add(new SearchEntry(0, pipePos));

        while (!frontier.isEmpty()) {
            SearchEntry entry = frontier.poll();
            int distance = entry.distance();
            BlockPos currentPos = entry.pos();
            if (visited.contains(currentPos)) {
                continue;
            }
            if (world instanceof Level currentLevel && !currentLevel.isLoaded(currentPos)) {
                continue;   // 未加载区块：别为了一次清压把区块同步加载起来
            }
            visited.add(currentPos);
            BlockState currentState = currentPos.equals(pipePos)
                    ? pipeState
                    : world.getBlockState(currentPos);
            GasTransportState pipe = getPipe(world, currentPos);
            if (pipe == null) {
                continue;
            }
            pipe.wipePressure();

            if (!(currentState.getBlock() instanceof GasTransportBlock transport)) {
                continue;
            }
            for (Direction direction : Direction.values()) {
                if (!transport.canHaveFlowToward(currentState, direction)) {
                    continue;
                }
                BlockPos target = currentPos.relative(direction);
                if (world instanceof Level level && !level.isLoaded(target)) {
                    continue;
                }
                BlockEntity blockEntity = world.getBlockEntity(target);
                BlockState targetState = world.getBlockState(target);
                if (blockEntity instanceof GasPumpBlockEntity pump) {
                    if (!(targetState.getBlock() instanceof GasPumpBlock)
                            || !pump.isSideAccessible(direction)) {
                        continue;
                    }
                    discoveredPumps.add(new PumpTarget(pump, direction.getOpposite()));
                    continue;
                }
                if (visited.contains(target)) {
                    continue;
                }
                GasTransportState targetPipe = getPipe(world, target);
                if (targetPipe == null) {
                    continue;
                }
                if (distance >= GAS_PUMP_RANGE && !targetPipe.hasAnyPressure()) {
                    continue;
                }
                if (targetState.getBlock() instanceof GasTransportBlock targetTransport
                        && targetTransport.canHaveFlowToward(targetState, direction.getOpposite())) {
                    frontier.add(new SearchEntry(distance + 1, target));
                }
            }
        }

        for (PumpTarget pair : discoveredPumps) {
            pair.pump().updatePipesOnSide(pair.direction());
        }
        return visited;
    }

    /**
     * 重置受影响流动网络（换向 / 碰撞清流后调用）。
     * {@code side == null} = 从起点向全部方向扩散。
     */
    public static void resetAffectedFluidNetworks(Level world, BlockPos start, Direction side) {
        if (world == null || start == null || !world.isLoaded(start)) {
            return;
        }
        java.util.ArrayDeque<BlockPos> frontier = new java.util.ArrayDeque<>();
        Set<BlockPos> visited = new HashSet<>();
        frontier.add(start);

        while (!frontier.isEmpty()) {
            BlockPos pos = frontier.poll();
            if (visited.contains(pos)) {
                continue;
            }
            if (!world.isLoaded(pos)) {
                continue;
            }
            visited.add(pos);
            GasTransportState pipe = getPipe(world, pos);
            if (pipe == null) {
                continue;
            }
            for (Direction d : Direction.values()) {
                if (pos.equals(start) && side != null && d != side) {
                    continue;
                }
                BlockPos target = pos.relative(d);
                if (visited.contains(target) || !world.isLoaded(target)) {
                    continue;
                }
                GasPipeConnection connection = pipe.getConnection(d);
                if (connection == null || !connection.hasFlow()) {
                    continue;
                }
                GasPipeFlow flow = connection.getFlow();
                if (!flow.inbound) {
                    continue;
                }
                connection.resetNetwork();
                frontier.add(target);
            }
        }
    }

    /** 取一格输运件的状态（非输运件 / 已移除 / 未加载区块 ⇒ {@code null}）。 */
    public static GasTransportState getPipe(BlockGetter reader, BlockPos pos) {
        if (reader == null || pos == null) {
            return null;
        }
        if (reader instanceof Level level && !level.isLoaded(pos)) {
            return null;   // 不要为查 BE 把未加载区块同步加载起来
        }
        BlockEntity be = reader.getBlockEntity(pos);
        if (be == null || be.isRemoved()) {
            return null;
        }
        if (be instanceof GasTransportState.Holder holder) {
            return holder.gasTransport();
        }
        return null;
    }

    /**
     * 这一面是不是<b>开放管口</b>（只放散、不吸）。判据沿用 {@link GasVenting}：
     * <ul>
     *   <li>邻格是能朝我们过流的输运件 ⇒ 不是；</li>
     *   <li>邻格交出 {@code GAS_HANDLER}（端点）⇒ 不是（装置不漏）；</li>
     *   <li>管道的封口臂（唯一一根连接接的是装置）⇒ 不是（管嘴封住）；</li>
     *   <li>唯一一根连接接的是管子（管网真末端 / 分支支管）⇒ 是；</li>
     *   <li>实心面 ⇒ 不是；其余朝空气 ⇒ 是。</li>
     * </ul>
     */
    public static boolean isOpenEnd(BlockGetter reader, BlockPos pos, Direction side) {
        BlockPos connectedPos = pos.relative(side);
        if (reader instanceof Level openedLevel
                && (!openedLevel.isLoaded(pos) || !openedLevel.isLoaded(connectedPos))) {
            return false;   // 未加载区块：不当作开放端（也不去同步加载它）
        }
        BlockState state = reader.getBlockState(pos);
        BlockState connectedState = reader.getBlockState(connectedPos);

        if (connectedState.getBlock() instanceof GasTransportBlock transport
                && transport.canHaveFlowToward(connectedState, side.getOpposite())) {
            return false;
        }
        if (reader instanceof Level level
                && GasHandlers.get(level, connectedPos, side.getOpposite()) != null) {
            return false;
        }
        if (state.getBlock() instanceof GasPipeBlock
                && state.hasProperty(GasPipeBlock.CAP_DIR)
                && state.getValue(GasPipeBlock.CAP_DIR) == GasPipeBlock.CapSide.of(side)) {
            Direction only = null;
            int count = 0;
            for (Direction d : Direction.values()) {
                if (state.getValue(PipeBlock.PROPERTY_BY_DIRECTION.get(d))) {
                    count++;
                    only = d;
                }
            }
            if (count == 1) {
                BlockState onlyState = reader.getBlockState(pos.relative(only));
                boolean device = !GasConnection.isGasPipe(onlyState);
                return GasVenting.openEndDrains(true, 1, device ? 1 : 0);
            }
        }
        if (!connectedState.isAir() && connectedState.isSolidRender(reader, connectedPos)) {
            return false;
        }
        return true;
    }

    public static boolean hasGasCapability(BlockGetter reader, BlockPos pos, Direction side) {
        if (!(reader instanceof Level level)) {
            return false;
        }
        // 端点能力可以登记在方块上（machine_gas_port / port_extender），不要求有 BE。
        return GasHandlers.get(level, pos, side) != null;
    }

    private record SearchEntry(int distance, BlockPos pos) {
    }

    private record PumpTarget(GasPumpBlockEntity pump, Direction direction) {
    }
}
