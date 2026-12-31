/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import com.rog.unit_operations.gas.GasHandler;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler.FluidAction;

import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Supplier;

/**
 * <b>气体流动网络</b>（Create 6.0.10 {@code FluidNetwork} 的换皮重写）——
 * BFS 沿流找到端点，按 {@code max(1, pressure/2) mB/t} 限速，把<b>整段
 * {@code FluidStack}</b>（成分组件原样随栈走）均分给目标端点。
 *
 * <p>只走 {@link GasHandler}（{@code GasHandlers.GAS_HANDLER}）；
 * 不碰 Create 的流体能力 / 网络类。
 */
public final class GasNetwork {

    private static final int CYCLES_PER_TICK = GasFlowRules.CYCLES_PER_TICK;

    /** 两趟搬运的固定顺序（先 SIMULATE 后 EXECUTE）；常量数组避免每 tick 分配。 */
    private static final boolean[] SIMULATE_THEN_EXECUTE = {true, false};

    private final Level world;
    private final Face start;
    private final Supplier<GasHandler> sourceSupplier;
    private GasHandler source;
    private int transferSpeed;

    private int pauseBeforePropagation;
    private final List<Face> queued = new ArrayList<>();
    private final Set<Frontier> frontier = new HashSet<>();
    private final Set<BlockPos> visited = new HashSet<>();
    private FluidStack fluid = FluidStack.EMPTY;
    // 2026-12-28：原来用 List，tick() 每次 frontier 看到端点都 add 一条 ——
    // 流动未 complete / 分支被压住时 frontier 留在集合里，重复 add 会让 targets
    // 只增不减（内存 + 每 tick 复制列表的 CPU）。按 Face 去重后最多只剩每个端点一条。
    private final Map<Face, Target> targets = new LinkedHashMap<>();
    private final Map<BlockPos, WeakReference<GasTransportState>> cache = new HashMap<>();

    public GasNetwork(Level world, BlockPos startPos, Direction startSide,
                      Supplier<GasHandler> sourceSupplier) {
        this.world = world;
        this.start = new Face(startPos, startSide);
        this.sourceSupplier = sourceSupplier;
        reset();
    }

    public void reset() {
        frontier.clear();
        visited.clear();
        targets.clear();
        queued.clear();
        fluid = FluidStack.EMPTY;
        queued.add(start);
        pauseBeforePropagation = 2;
    }

    public void tick() {
        if (pauseBeforePropagation > 0) {
            pauseBeforePropagation--;
            return;
        }

        for (int cycle = 0; cycle < CYCLES_PER_TICK; cycle++) {
            boolean shouldContinue = false;

            for (Iterator<Face> iterator = queued.iterator(); iterator.hasNext(); ) {
                Face face = iterator.next();
                if (!isPresent(face)) {
                    continue;
                }
                GasPipeConnection conn = get(face);
                if (conn != null) {
                    if (face.equals(start)) {
                        transferSpeed = GasPumpPressure.transferSpeed(conn.getPressure(true));
                    }
                    frontier.add(new Frontier(face, conn));
                }
                iterator.remove();
            }

            for (Iterator<Frontier> iterator = frontier.iterator(); iterator.hasNext(); ) {
                Frontier entry = iterator.next();
                Face face = entry.face();
                GasPipeConnection conn = entry.connection();
                if (!conn.hasFlow()) {
                    continue;
                }
                GasPipeFlow flow = conn.getFlow();
                if (!fluid.isEmpty() && !FluidStack.isSameFluidSameComponents(flow.fluid, fluid)) {
                    iterator.remove();
                    continue;
                }
                if (!flow.inbound) {
                    if (conn.comparePressure() >= 0) {
                        iterator.remove();
                    }
                    continue;
                }
                if (!flow.complete) {
                    continue;
                }
                if (fluid.isEmpty()) {
                    fluid = flow.fluid;
                }

                boolean canRemove = true;
                for (Direction side : Direction.values()) {
                    if (side == face.side()) {
                        continue;
                    }
                    Face adjacentLocation = new Face(face.pos(), side);
                    GasPipeConnection adjacent = get(adjacentLocation);
                    if (adjacent == null) {
                        continue;
                    }
                    if (!adjacent.hasFlow()) {
                        if (adjacent.hasPressure() && adjacent.getPressure(false) > 0.0F) {
                            canRemove = false;
                        }
                        continue;
                    }
                    GasPipeFlow outFlow = adjacent.getFlow();
                    if (outFlow.inbound) {
                        if (adjacent.comparePressure() > 0.0F) {
                            canRemove = false;
                        }
                        continue;
                    }
                    if (!outFlow.complete) {
                        canRemove = false;
                        continue;
                    }
                    if (!adjacent.getSource().isPresent()
                            && !adjacent.determineSource(world, face.pos())) {
                        canRemove = false;
                        continue;
                    }
                    if (adjacent.getSource().isPresent()
                            && adjacent.getSource().get().isEndpoint()) {
                        targets.put(adjacentLocation, new Target(adjacentLocation, adjacent.getSource().get()));
                        continue;
                    }
                    if (visited.add(adjacentLocation.connectedPos())) {
                        queued.add(adjacentLocation.opposite());
                        shouldContinue = true;
                    }
                }
                if (canRemove) {
                    iterator.remove();
                }
            }
            if (!shouldContinue) {
                break;
            }
        }

        if (source == null) {
            source = sourceSupplier.get();
        }
        if (source == null) {
            return;
        }
        if (targets.isEmpty()) {
            return;
        }

        int flowSpeed = transferSpeed;
        Map<GasHandler, Integer> accumulatedFill = new IdentityHashMap<>();

        for (boolean simulate : SIMULATE_THEN_EXECUTE) {
            FluidAction action = simulate ? FluidAction.SIMULATE : FluidAction.EXECUTE;
            if (source == null) {
                return;
            }
            GasHandler sourceCap = source;
            if (sourceCap == null) {
                return;
            }

            FluidStack transfer = FluidStack.EMPTY;
            for (int i = 0; i < sourceCap.getTanks(); i++) {
                FluidStack contained = sourceCap.getFluidInTank(i);
                if (contained.isEmpty()) {
                    continue;
                }
                if (!FluidStack.isSameFluidSameComponents(contained, fluid)) {
                    continue;
                }
                FluidStack toExtract = contained.copyWithAmount(flowSpeed);
                transfer = sourceCap.drain(toExtract, action);
                break;
            }
            if (transfer.isEmpty()) {
                FluidStack genericExtract = sourceCap.drain(flowSpeed, action);
                if (!genericExtract.isEmpty()
                        && FluidStack.isSameFluidSameComponents(genericExtract, fluid)) {
                    transfer = genericExtract;
                }
            }
            if (transfer.isEmpty()) {
                return;
            }
            if (simulate) {
                flowSpeed = transfer.getAmount();
            }

            List<Target> availableOutputs = new ArrayList<>(targets.values());
            while (!availableOutputs.isEmpty() && transfer.getAmount() > 0) {
                int dividedTransfer = transfer.getAmount() / availableOutputs.size();
                int remainder = transfer.getAmount() % availableOutputs.size();

                for (Iterator<Target> iterator = availableOutputs.iterator(); iterator.hasNext(); ) {
                    Target pair = iterator.next();
                    int toTransfer = dividedTransfer;
                    if (remainder > 0) {
                        toTransfer++;
                        remainder--;
                    }
                    if (transfer.isEmpty()) {
                        break;
                    }
                    GasHandler targetHandler = pair.source().provideHandler();
                    if (targetHandler == null) {
                        iterator.remove();
                        continue;
                    }

                    int simulatedTransfer = toTransfer;
                    if (simulate) {
                        simulatedTransfer += accumulatedFill.getOrDefault(targetHandler, 0);
                    }
                    FluidStack divided = transfer.copy();
                    divided.setAmount(simulatedTransfer);
                    int fill = targetHandler.fill(divided, action);

                    if (simulate) {
                        accumulatedFill.put(targetHandler, fill);
                        fill -= simulatedTransfer - toTransfer;
                    }

                    transfer.setAmount(transfer.getAmount() - fill);
                    if (fill < simulatedTransfer) {
                        iterator.remove();
                    }
                }
            }
            flowSpeed -= transfer.getAmount();
        }
    }

    private GasPipeConnection get(Face location) {
        GasTransportState state = getFluidTransfer(location.pos());
        if (state == null) {
            return null;
        }
        return state.getConnection(location.side());
    }

    private boolean isPresent(Face location) {
        return world.isLoaded(location.pos());
    }

    private GasTransportState getFluidTransfer(BlockPos pos) {
        if (!world.isLoaded(pos)) {
            return null;
        }
        WeakReference<GasTransportState> ref = cache.get(pos);
        GasTransportState state = ref != null ? ref.get() : null;
        if (state != null && state.isRemoved()) {
            state = null;
        }
        if (state == null) {
            state = GasPropagator.getPipe(world, pos);
            if (state != null) {
                cache.put(pos, new WeakReference<>(state));
            }
        }
        return state;
    }

    private record Frontier(Face face, GasPipeConnection connection) {
    }

    private record Target(Face face, GasFlowSource source) {
    }

    private record Face(BlockPos pos, Direction side) {
        BlockPos connectedPos() {
            return pos.relative(side);
        }

        Face opposite() {
            return new Face(pos.relative(side), side.getOpposite());
        }
    }
}
