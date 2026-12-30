/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.neoforged.neoforge.fluids.FluidStack;

import java.util.Optional;
import java.util.function.Predicate;

/**
 * <b>输运件某一面的连接状态</b>（Create {@code PipeConnection} 的换皮）：
 * 压力（入向 / 出向）、来源 {@link GasFlowSource}、流 {@link GasPipeFlow}、网络。</p>
 *
 * <p>压力语义与 Create 逐字同：
 * {@code comparePressure = outward - inbound}；正值 = 流从本格经该面流出，
 * 负值 = 流从邻格经该面进入本格。</p>
 */
public final class GasPipeConnection {

    private final Direction side;

    /** 入向压力（吸气侧 / 泵进气面方向）。 */
    private float inboundPressure;

    /** 出向压力（排气侧 / 泵出气面方向）。 */
    private float outwardPressure;

    private Optional<GasFlowSource> source = Optional.empty();
    private Optional<GasFlowSource> previousSource = Optional.empty();

    private Optional<GasPipeFlow> flow = Optional.empty();

    private GasNetwork network;

    public GasPipeConnection(Direction side) {
        this.side = side;
    }

    public Direction side() {
        return side;
    }

    // ── 流 ──────────────────────────────────────────────────────────────────

    public boolean hasFlow() {
        return flow.isPresent();
    }

    public GasPipeFlow getFlow() {
        return flow.orElse(null);
    }

    /** 入向且已建立的流才算本格「提供」的流体（供其它连接 / 下游使用）。 */
    public FluidStack getProvidedFluid() {
        if (!hasFlow()) {
            return FluidStack.EMPTY;
        }
        GasPipeFlow f = flow.get();
        if (!f.inbound || !f.complete) {
            return FluidStack.EMPTY;
        }
        return f.fluid;
    }

    /** 出向流（供邻管的 {@code OtherPipe.provideFluid} 读）。 */
    public FluidStack provideOutboundFlow() {
        if (!hasFlow()) {
            return FluidStack.EMPTY;
        }
        GasPipeFlow f = flow.get();
        if (!f.complete || f.inbound) {
            return FluidStack.EMPTY;
        }
        return f.fluid;
    }

    /** 压力方向翻转时翻转流的入 / 出向（单侧有压时才翻转，照 Create）。 */
    public boolean flipFlowsIfPressureReversed() {
        if (!hasFlow()) {
            return false;
        }
        boolean singlePressure = comparePressure() != 0
                && (inboundPressure == 0 || outwardPressure == 0);
        GasPipeFlow f = flow.get();
        if (!singlePressure || comparePressure() < 0 == f.inbound) {
            return false;
        }
        f.inbound = !f.inbound;
        if (!f.complete) {
            flow = Optional.empty();
        }
        return true;
    }

    // ── 来源 ────────────────────────────────────────────────────────────────

    public void manageSource(Level world, BlockPos pos, BlockEntity blockEntity) {
        if (!source.isPresent() && !determineSource(world, pos)) {
            return;
        }
        source.get().manageSource(world, blockEntity);
    }

    public boolean determineSource(Level world, BlockPos pos) {
        BlockPos relative = pos.relative(side);
        if (!world.isLoaded(relative)) {
            return false;
        }
        if (GasPropagator.isOpenEnd(world, pos, side)) {
            if (previousSource.orElse(null) instanceof GasFlowSource.OpenEnd openEnd
                    && openEnd.side() == side && openEnd.pos().equals(pos)) {
                source = previousSource;
            } else {
                source = Optional.of(new GasFlowSource.OpenEnd(pos, side));
            }
            return true;
        }
        if (GasPropagator.hasGasCapability(world, relative, side.getOpposite())) {
            source = Optional.of(new GasFlowSource.Handler(world, pos, side));
            return true;
        }
        GasTransportState other = GasPropagator.getPipe(world, relative);
        source = Optional.of(other == null
                ? new GasFlowSource.Blocked(pos, side)
                : new GasFlowSource.OtherPipe(world, pos, side));
        return true;
    }

    public Optional<GasFlowSource> getSource() {
        return source;
    }

    // ── 流的建立 / 维护 / 网络 ──────────────────────────────────────────────

    public boolean manageFlows(Level world, BlockPos pos, FluidStack internalFluid,
                               Predicate<FluidStack> extractionPredicate) {
        GasNetwork retainedNetwork = network;
        network = null;

        if (!source.isPresent() && !determineSource(world, pos)) {
            return false;
        }
        GasFlowSource flowSource = source.get();

        if (!hasFlow()) {
            if (!hasPressure() || !GasFlowRules.canStartFlow(hasPressure())) {
                return false;
            }
            boolean prioritizeInbound = comparePressure() < 0;
            for (int pass = 0; pass < 2; pass++) {
                boolean trueFalse = pass == 0;
                boolean inbound = prioritizeInbound == trueFalse;
                if (getPressure(inbound) == 0.0F) {
                    continue;
                }
                if (tryStartingNewFlow(inbound, inbound
                        ? flowSource.provideFluid(extractionPredicate)
                        : internalFluid)) {
                    return true;
                }
            }
            return false;
        }

        GasPipeFlow f = flow.get();
        FluidStack provided = f.inbound
                ? flowSource.provideFluid(extractionPredicate)
                : internalFluid;
        if (!hasPressure() || provided.isEmpty()
                || !FluidStack.isSameFluidSameComponents(provided, f.fluid)) {
            flow = Optional.empty();
            return true;
        }

        if (f.inbound != comparePressure() < 0) {
            boolean inbound = !f.inbound;
            if ((inbound && !provided.isEmpty()) || (!inbound && !internalFluid.isEmpty())) {
                GasPropagator.resetAffectedFluidNetworks(world, pos, side);
                tryStartingNewFlow(inbound, inbound
                        ? flowSource.provideFluid(extractionPredicate)
                        : internalFluid);
                return true;
            }
        }

        flowSource.whileFlowPresent(world, f.inbound);
        if (!flowSource.isEndpoint()) {
            return false;
        }
        if (!f.inbound) {
            return false;
        }

        network = retainedNetwork;
        if (network == null) {
            network = new GasNetwork(world, pos, side, flowSource::provideHandler);
        }
        network.tick();
        return false;
    }

    private boolean tryStartingNewFlow(boolean inbound, FluidStack providedFluid) {
        if (providedFluid == null || providedFluid.isEmpty()) {
            return false;
        }
        flow = Optional.of(new GasPipeFlow(inbound, providedFluid.copy()));
        return true;
    }

    /** 清掉本连接的流（碰撞清流用：不混、不耗；流体留在端点罐）。 */
    public void clearFlow() {
        flow = Optional.empty();
        network = null;
    }

    public void tickFlowProgress(Level world, BlockPos pos) {
        if (!hasFlow()) {
            return;
        }
        GasPipeFlow f = flow.get();
        if (f.fluid.isEmpty()) {
            return;
        }
        if (world.isClientSide) {
            return;
        }
        float speed = 1.0F / 32.0F
                + Mth.clamp(getPressure(f.inbound) / 128.0F, 0.0F, 1.0F) * 31.0F / 32.0F;
        f.progress = Math.min(f.progress + speed, 1.0F);
        if (f.progress >= 1.0F) {
            f.complete = true;
        }
    }

    // ── 压力 ────────────────────────────────────────────────────────────────

    public float comparePressure() {
        return outwardPressure - inboundPressure;
    }

    public float getPressure(boolean inbound) {
        return inbound ? inboundPressure : outwardPressure;
    }

    public void setPressure(boolean inbound, float value) {
        if (inbound) {
            inboundPressure = value;
        } else {
            outwardPressure = value;
        }
    }

    public void addPressure(boolean inbound, float pressure) {
        if (inbound) {
            inboundPressure += pressure;
        } else {
            outwardPressure += pressure;
        }
    }

    public boolean hasPressure() {
        return inboundPressure != 0.0F || outwardPressure != 0.0F;
    }

    public void wipePressure() {
        inboundPressure = 0.0F;
        outwardPressure = 0.0F;
        if (source.isPresent()) {
            previousSource = source;
        }
        source = Optional.empty();
        resetNetwork();
    }

    public boolean hasNetwork() {
        return network != null;
    }

    public void resetNetwork() {
        if (network != null) {
            network.reset();
        }
    }

    // ── NBT ────────────────────────────────────────────────────────────────

    public void serializeNbt(CompoundTag parent, HolderLookup.Provider registries) {
        CompoundTag data = new CompoundTag();
        parent.put(side.getName(), data);
        if (hasPressure()) {
            data.putFloat("InboundPressure", inboundPressure);
            data.putFloat("OutwardPressure", outwardPressure);
        }
        if (hasFlow()) {
            CompoundTag flowData = new CompoundTag();
            GasPipeFlow f = flow.get();
            flowData.put("Fluid", f.fluid.saveOptional(registries));
            flowData.putBoolean("In", f.inbound);
            flowData.putFloat("Progress", f.progress);
            flowData.putBoolean("Complete", f.complete);
            data.put("Flow", flowData);
        }
    }

    public void deserializeNbt(CompoundTag parent, HolderLookup.Provider registries) {
        CompoundTag data = parent.getCompound(side.getName());
        if (data.contains("InboundPressure") || data.contains("OutwardPressure")) {
            inboundPressure = data.getFloat("InboundPressure");
            outwardPressure = data.getFloat("OutwardPressure");
        } else {
            inboundPressure = 0.0F;
            outwardPressure = 0.0F;
        }
        source = Optional.empty();
        previousSource = Optional.empty();
        if (data.contains("Flow")) {
            CompoundTag flowData = data.getCompound("Flow");
            FluidStack fluid = flowData.contains("Fluid")
                    ? FluidStack.parseOptional(registries, flowData.getCompound("Fluid"))
                    : FluidStack.EMPTY;
            if (!fluid.isEmpty()) {
                GasPipeFlow f = new GasPipeFlow(flowData.getBoolean("In"), fluid);
                f.progress = flowData.getFloat("Progress");
                f.complete = !flowData.contains("Complete") || flowData.getBoolean("Complete");
                flow = Optional.of(f);
            } else {
                flow = Optional.empty();
            }
        } else {
            flow = Optional.empty();
        }
        network = null;
    }
}
