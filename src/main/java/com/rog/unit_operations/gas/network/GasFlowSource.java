/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import com.rog.unit_operations.gas.GasHandler;
import com.rog.unit_operations.gas.GasHandlers;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler.FluidAction;

import java.util.function.Predicate;

/**
 * <b>输运件某一面的「流来源」</b>（Create {@code FlowSource} 的换皮，只走
 * {@link GasHandlers#GAS_HANDLER}）。
 *
 * <ul>
 *   <li>{@link Handler} —— 邻格交出 {@code GAS_HANDLER}（端点：罐 / 收集室 / 机器气口 / 扩展口）；</li>
 *   <li>{@link OpenEnd} —— 开放管口：<b>只放散、不吸</b>（照 Create 端点语义，不做世界流体交互）；</li>
 *   <li>{@link OtherPipe} —— 邻格是另一个输运件（读它朝外的出流）；</li>
 *   <li>{@link Blocked} —— 别的（实心面等）：既非来源也非端点。</li>
 * </ul>
 */
public abstract class GasFlowSource {

    protected final BlockPos pos;
    protected final Direction side;

    protected GasFlowSource(BlockPos pos, Direction side) {
        this.pos = pos;
        this.side = side;
    }

    /** 输运件所在位置。 */
    public BlockPos pos() {
        return pos;
    }

    /** 从输运件指向邻格的方向（本连接的 side）。 */
    public Direction side() {
        return side;
    }

    /** 邻格位置。 */
    public BlockPos connectedPos() {
        return pos.relative(side);
    }

    public abstract boolean isEndpoint();

    /** 端点（或开放端）交出的气体能力；非端点 / 未就绪 ⇒ {@code null}。 */
    public GasHandler provideHandler() {
        return null;
    }

    public void manageSource(Level world, BlockEntity networkBE) {
    }

    public void whileFlowPresent(Level world, boolean pulling) {
    }

    public void keepAlive() {
    }

    /**
     * 默认实现：Create {@code FlowSource.provideFluid(Predicate)} 的逐字两步 + 遍历罐。
     * 子类复用 {@link GasProvideRules}（纯类，可离线自测）。
     */
    public FluidStack provideFluid(Predicate<FluidStack> extractionPredicate) {
        GasHandler tank = provideHandler();
        if (tank == null) {
            return FluidStack.EMPTY;
        }
        return GasProvideRules.provideFluid(new GasProvideRules.Tanks<FluidStack>() {
            @Override
            public int tankCount() {
                return tank.getTanks();
            }

            @Override
            public FluidStack fluidInTank(int index) {
                return tank.getFluidInTank(index);
            }

            @Override
            public boolean isEmpty(FluidStack stack) {
                return stack == null || stack.isEmpty();
            }

            @Override
            public FluidStack empty() {
                return FluidStack.EMPTY;
            }

            @Override
            public FluidStack copyWithAmount(FluidStack stack, int amount) {
                return stack.copyWithAmount(amount);
            }

            @Override
            public FluidStack drainAmount(int maxAmount) {
                return tank.drain(maxAmount, FluidAction.SIMULATE);
            }

            @Override
            public FluidStack drainStack(FluidStack resource) {
                return tank.drain(resource, FluidAction.SIMULATE);
            }
        }, extractionPredicate);
    }

    // ── 端点：邻格交出 GasHandlers.GAS_HANDLER ──────────────────────────────

    public static final class Handler extends GasFlowSource {

        private final Level level;
        private net.minecraft.world.level.block.state.BlockState lastState;
        private GasHandler cached;

        public Handler(Level level, BlockPos pos, Direction side) {
            super(pos, side);
            this.level = level;
        }

        @Override
        public boolean isEndpoint() {
            return true;
        }

        @Override
        public void manageSource(Level world, BlockEntity networkBE) {
            if (world == null || !world.isLoaded(connectedPos())) {
                return;   // 未加载区块：不查能力（避免同步加载）
            }
            net.minecraft.world.level.block.state.BlockState now =
                    world.getBlockState(connectedPos());
            if (cached != null && now != lastState) {
                cached = null;
            }
            if (cached == null) {
                cached = GasHandlers.get(world, connectedPos(), side.getOpposite());
                lastState = now;
            }
        }

        @Override
        public GasHandler provideHandler() {
            if (level == null || !level.isLoaded(connectedPos())) {
                return null;
            }
            BlockState now = level.getBlockState(connectedPos());
            if (cached != null && now != lastState) {
                cached = null;
            }
            if (cached == null) {
                cached = GasHandlers.get(level, connectedPos(), side.getOpposite());
                lastState = now;
            }
            return cached;
        }
    }

    // ── 开放端：只放散、不吸大气 ──────────────────────────────────────────

    /** 放散端点交出的能力：fill 全部接下（= 放散），drain 恒空（不吸大气）。 */
    private static final GasHandler VENT_SINK = new GasHandler() {
        @Override
        public int getTanks() {
            return 0;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            return FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            return 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return false;
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return resource == null || resource.isEmpty() ? 0 : GasFlowRules.openEndFill(resource.getAmount());
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return FluidStack.EMPTY;
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return FluidStack.EMPTY;
        }
    };

    public static final class OpenEnd extends GasFlowSource {

        public OpenEnd(BlockPos pos, Direction side) {
            super(pos, side);
        }

        @Override
        public boolean isEndpoint() {
            return GasFlowRules.openEndIsEndpoint();
        }

        @Override
        public GasHandler provideHandler() {
            return VENT_SINK;
        }

        @Override
        public FluidStack provideFluid(Predicate<FluidStack> extractionPredicate) {
            // 只放散不吸：不向大气要气
            return FluidStack.EMPTY;
        }
    }

    // ── 另一个输运件 ────────────────────────────────────────────────────────

    public static final class OtherPipe extends GasFlowSource {

        private final Level level;

        public OtherPipe(Level level, BlockPos pos, Direction side) {
            super(pos, side);
            this.level = level;
        }

        @Override
        public boolean isEndpoint() {
            return false;
        }

        @Override
        public FluidStack provideFluid(Predicate<FluidStack> extractionPredicate) {
            GasTransportState other = GasPropagator.getPipe(level, connectedPos());
            if (other == null) {
                return FluidStack.EMPTY;
            }
            FluidStack outward = other.getProvidedOutwardFluid(side.getOpposite());
            return extractionPredicate.test(outward) ? outward : FluidStack.EMPTY;
        }
    }

    // ── 别的（实心面 / 无可通） ──────────────────────────────────────────────

    public static final class Blocked extends GasFlowSource {

        public Blocked(BlockPos pos, Direction side) {
            super(pos, side);
        }

        @Override
        public boolean isEndpoint() {
            return false;
        }
    }
}
