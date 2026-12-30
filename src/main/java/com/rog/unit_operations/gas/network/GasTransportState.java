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
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.fluids.FluidStack;

import java.util.Collection;
import java.util.EnumMap;
import java.util.Map;
import java.util.function.Predicate;

/**
 * <b>一个输运件方块的输运状态</b>（Create {@code FluidTransportBehaviour} 的换皮）：
 * 每面一个 {@link GasPipeConnection}，三相位（WAIT_FOR_PUMPS → FLIP_FLOWS → IDLE），
 * 碰撞清流、NBT 落盘。
 */
public final class GasTransportState {

    /** 输运件 BE 统一实现它，供网络 / 邻格拿到 {@link GasTransportState}。 */
    public interface Holder {
        GasTransportState gasTransport();
    }

    public enum UpdatePhase {
        WAIT_FOR_PUMPS,
        FLIP_FLOWS,
        IDLE
    }

    /** 固定的六向数组（避免每 tick 调用 {@code Direction.values()} 克隆一次）。 */
    private static final Direction[] DIRS = Direction.values();

    /**
     * 异流碰撞后的冷却（tick）：清流后先停 N 刻再重新起流，避免两端持续互送异气时
     * 同一格每 tick 反复「碰撞 → 整网 BFS」。语义不变：碰撞当刻立即清流、不混不耗。
     */
    private static final int COLLISION_RETRY_COOLDOWN_TICKS = 20;

    private final BlockEntity owner;
    private final Map<Direction, GasPipeConnection> interfaces = new EnumMap<>(Direction.class);
    private UpdatePhase phase = UpdatePhase.WAIT_FOR_PUMPS;
    private int collisionCooldown;

    public GasTransportState(BlockEntity owner) {
        this.owner = owner;
    }

    public boolean isRemoved() {
        return owner.isRemoved();
    }

    public GasPipeConnection getConnection(Direction side) {
        return interfaces.get(side);
    }

    public Collection<GasPipeConnection> connections() {
        return interfaces.values();
    }

    public GasPipeFlow getFlow(Direction side) {
        GasPipeConnection conn = interfaces.get(side);
        return conn == null ? null : conn.getFlow();
    }

    public FluidStack getProvidedOutwardFluid(Direction side) {
        GasPipeConnection conn = interfaces.get(side);
        return conn == null ? FluidStack.EMPTY : conn.provideOutboundFlow();
    }

    /** 护目镜显示用：本格任一条连接上的流所载流体（没有 ⇒ EMPTY）。 */
    public FluidStack displayFluid() {
        for (GasPipeConnection conn : interfaces.values()) {
            GasPipeFlow flow = conn.getFlow();
            if (flow != null && !flow.fluid.isEmpty()) {
                return flow.fluid;
            }
        }
        return FluidStack.EMPTY;
    }

    public boolean hasAnyPressure() {
        for (GasPipeConnection conn : interfaces.values()) {
            if (conn.hasPressure()) {
                return true;
            }
        }
        return false;
    }

    public void addPressure(Direction side, boolean inbound, float pressure) {
        GasPipeConnection conn = interfaces.get(side);
        if (conn == null) {
            return;
        }
        conn.addPressure(inbound, pressure);
        owner.setChanged();
    }

    public void wipePressure() {
        refreshConnections();
        for (GasPipeConnection conn : interfaces.values()) {
            conn.wipePressure();
        }
        phase = UpdatePhase.WAIT_FOR_PUMPS;
        owner.setChanged();
    }

    private boolean refreshConnections() {
        BlockState state = owner.getBlockState();
        boolean changed = false;
        boolean isTransport = state.getBlock() instanceof GasTransportBlock;
        for (Direction d : DIRS) {
            boolean open = isTransport
                    && ((GasTransportBlock) state.getBlock()).canHaveFlowToward(state, d);
            if (open) {
                if (!interfaces.containsKey(d)) {
                    interfaces.put(d, new GasPipeConnection(d));
                    changed = true;
                }
            } else if (interfaces.remove(d) != null) {
                changed = true;
            }
        }
        return changed;
    }

    private boolean canPullFluidFrom(FluidStack stack, BlockState state, Direction side) {
        if (state.getBlock() instanceof GasTransportBlock transport) {
            return transport.canPullFluidFrom(owner, stack, state, side);
        }
        return true;
    }

    /**
     * 每 tick 调一次（服务端；客户端不调）。
     *
     * @return 本 tick 是否有流 / 状态变化（BE 据此标脏同步护目镜读数）
     */
    public boolean tick() {
        if (collisionCooldown > 0) {
            collisionCooldown--;
        }
        if (phase == UpdatePhase.WAIT_FOR_PUMPS) {
            refreshConnections();
            phase = UpdatePhase.FLIP_FLOWS;
            return false;
        }
        Level level = owner.getLevel();
        if (level == null) {
            return false;
        }
        BlockPos pos = owner.getBlockPos();
        BlockState state = owner.getBlockState();
        boolean changed = refreshConnections();

        Collection<GasPipeConnection> connections = interfaces.values();
        boolean sendUpdate = changed;
        for (GasPipeConnection conn : connections) {
            sendUpdate |= conn.flipFlowsIfPressureReversed();
            conn.manageSource(level, pos, owner);
        }

        if (phase == UpdatePhase.FLIP_FLOWS) {
            phase = UpdatePhase.IDLE;
            if (sendUpdate) {
                owner.setChanged();
            }
            return sendUpdate;
        }

        FluidStack availableFlow = FluidStack.EMPTY;
        FluidStack collidingFlow = FluidStack.EMPTY;
        GasPipeConnection singleSource = null;
        for (GasPipeConnection conn : connections) {
            FluidStack flu = conn.getProvidedFluid();
            if (flu.isEmpty()) {
                continue;
            }
            if (availableFlow.isEmpty()) {
                singleSource = conn;
                availableFlow = flu;
                continue;
            }
            if (FluidStack.isSameFluidSameComponents(availableFlow, flu)) {
                singleSource = null;
                availableFlow = flu;
                continue;
            }
            collidingFlow = flu;
            break;
        }

        if (!collidingFlow.isEmpty()) {
            // 异流同管：清流（不混合、不损耗）；流体留在各自端点罐里
            if (GasFlowCollision.collides(false, false, false)) {
                for (GasPipeConnection conn : connections) {
                    conn.clearFlow();
                }
                // 整网 BFS 只在本轮（冷却外）做一次；冷却是为了不在两端持续互送异气时
                // 每 tick 重复清流 + 全网络 BFS。当刻仍然立刻清流、不混不耗。
                if (collisionCooldown <= 0) {
                    collisionCooldown = COLLISION_RETRY_COOLDOWN_TICKS;
                    GasPropagator.resetAffectedFluidNetworks(level, pos, null);
                }
                owner.setChanged();
            }
            return true;
        }
        if (collisionCooldown > 0) {
            // 碰撞后的短暂停流：本格不重新起流 / 不推进会再次撞上的流。
            return false;
        }

        for (GasPipeConnection conn : connections) {
            FluidStack internalFluid = singleSource != conn ? availableFlow : FluidStack.EMPTY;
            Predicate<FluidStack> extraction = extracted
                    -> canPullFluidFrom(extracted, state, conn.side());
            sendUpdate |= conn.manageFlows(level, pos, internalFluid, extraction);
        }
        if (sendUpdate) {
            owner.setChanged();
        }
        for (GasPipeConnection conn : connections) {
            conn.tickFlowProgress(level, pos);
        }
        return sendUpdate;
    }

    // ── NBT ────────────────────────────────────────────────────────────────

    public void writeNbt(CompoundTag tag, HolderLookup.Provider registries) {
        for (GasPipeConnection conn : interfaces.values()) {
            conn.serializeNbt(tag, registries);
        }
    }

    public void readNbt(CompoundTag tag, HolderLookup.Provider registries) {
        interfaces.clear();
        collisionCooldown = 0;
        for (Direction face : DIRS) {
            if (tag.contains(face.getName())) {
                GasPipeConnection conn = new GasPipeConnection(face);
                conn.deserializeNbt(tag, registries);
                interfaces.put(face, conn);
            }
        }
        phase = UpdatePhase.WAIT_FOR_PUMPS;
    }
}
