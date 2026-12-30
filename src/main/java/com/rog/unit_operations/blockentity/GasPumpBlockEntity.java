/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.GasKinetics;
import com.rog.unit_operations.block.GasPumpBlock;
import com.rog.unit_operations.bootstrap.ModGasPump;
import com.rog.unit_operations.gas.GasHandler;
import com.rog.unit_operations.gas.GasHandlers;
import com.rog.unit_operations.gas.network.GasPipeConnection;
import com.rog.unit_operations.gas.network.GasPropagator;
import com.rog.unit_operations.gas.network.GasPumpPressure;
import com.rog.unit_operations.gas.network.GasTransportBlock;
import com.rog.unit_operations.gas.network.GasTransportState;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import com.simibubi.create.foundation.utility.CreateLang;

import net.createmod.catnip.lang.LangBuilder;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * <b>往复气泵方块实体</b> —— Create 6.0.10 机械泵机制的换皮（2026-12-27）：
 * <ul>
 *   <li><b>输运件 + 压力源</b>：持 {@link GasTransportState}（进气 / 出气两面可过流）；
 *       每 tick 向自己的连接写压力（进气面 inbound=|speed|、出气面 outward=|speed|，
 *       手轮关 / 停转 ⇒ 0）；</li>
 *   <li><b>端点搜索分压</b>：{@link #distributePressureTo(Direction)}（≤
 *       {@link GasPropagator#GAS_PUMP_RANGE} 格）找端点面并按
 *       {@code |speed| / max(1, 端点数-1)} 给路径上所有输运件的连接加压力；</li>
 *   <li><b>不存气、不交 {@code GAS_HANDLER}</b>（撤 STRUCTURAL_PORT）；
 *       保留手轮开关、转向定方向、应力 16 SU/RPM、LIT / REVERSED 模型状态与护目镜。</li>
 * </ul>
 */
public class GasPumpBlockEntity extends KineticBlockEntity
        implements IHaveGoggleInformation, GasTransportState.Holder {

    /** NBT 键：手轮开关是否打开。 */
    public static final String KEY_OPEN = "Open";

    private static final String KEY_TRANSPORT = "Transport";

    /** 开时的目标角（度）。关 = 0°、开 = 90°。 */
    private static final float OPEN_ANGLE = 90.0F;

    /** 手轮开关。默认关。 */
    private boolean open;

    private final GasTransportState transport = new GasTransportState(this);

    private boolean pressureInitialized;
    private float lastSpeed;
    private boolean lastOpen;
    private boolean lastReversed;

    /**
     * 转速重传播的死区（RPM）与冷却（tick）：
     * 应力网络抖动导致的亚刻度转速波动不再每 tick 触发半径 16 的双向 BFS；
     * 真正的转速变化最多延迟 {@link #PRESSURE_REPROPAGATE_COOLDOWN_TICKS} 刻后照样传播。
     */
    private static final float SPEED_PROPAGATE_EPSILON = 0.01F;
    private static final int PRESSURE_REPROPAGATE_COOLDOWN_TICKS = 5;
    private int pressureCooldown;

    private boolean updateFront;
    private boolean updateBack;

    public GasPumpBlockEntity(BlockPos pos, BlockState state) {
        super(ModGasPump.GAS_PUMP_BE.get(), pos, state);
    }

    @Override
    public GasTransportState gasTransport() {
        return transport;
    }

    public boolean isOpen() {
        return open;
    }

    public float targetAngleDegrees() {
        return open ? OPEN_ANGLE : 0.0F;
    }

    /** 翻一次开关（服务端）—— 翻值、标脏、同步客户端、重传播压力。 */
    public void toggle() {
        open = !open;
        setChanged();
        if (level != null && !level.isClientSide) {
            sendData();
            updatePressureChange();
        }
    }

    // ── 每 tick ─────────────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();
        syncLit();
        syncReversed();
        serverTick();
    }

    private void syncLit() {
        if (level == null) {
            return;
        }
        BlockState state = getBlockState();
        if (!state.hasProperty(GasPumpBlock.LIT)) {
            return;
        }
        boolean lit = GasKinetics.litFor(Math.round(getSpeed()));
        if (state.getValue(GasPumpBlock.LIT) == lit) {
            return;
        }
        level.setBlock(worldPosition, state.setValue(GasPumpBlock.LIT, lit), 2);
    }

    private void syncReversed() {
        if (level == null || level.isClientSide) {
            return;
        }
        BlockState state = getBlockState();
        if (!state.hasProperty(GasPumpBlock.REVERSED)) {
            return;
        }
        boolean reversed = reversed();
        if (state.getValue(GasPumpBlock.REVERSED) == reversed) {
            return;
        }
        level.setBlock(worldPosition, state.setValue(GasPumpBlock.REVERSED, reversed), 2);
    }

    private void serverTick() {
        if (level == null || level.isClientSide) {
            return;
        }
        float speed = getSpeed();
        boolean rev = reversed();
        if (pressureCooldown > 0) {
            pressureCooldown--;
        }
        if (!pressureInitialized) {
            pressureInitialized = true;
            lastSpeed = speed;
            lastOpen = open;
            lastReversed = rev;
            updatePressureChange();
        } else {
            boolean stateChanged = open != lastOpen || rev != lastReversed;
            boolean speedChanged = Math.abs(speed - lastSpeed) > SPEED_PROPAGATE_EPSILON;
            if (stateChanged || (speedChanged && pressureCooldown <= 0)) {
                lastSpeed = speed;
                lastOpen = open;
                lastReversed = rev;
                updatePressureChange();
                pressureCooldown = PRESSURE_REPROPAGATE_COOLDOWN_TICKS;
            }
        }

        transport.tick();

        if (updateFront) {
            updateFront = false;
            distributePressureTo(outletFace());
        }
        if (updateBack) {
            updateBack = false;
            distributePressureTo(inletFace());
        }
        applyPumpPressure();
    }

    /** 每 tick 给泵自己的两条连接写压力（Create {@code PumpFluidTransferBehaviour.tick} 等价）。 */
    private void applyPumpPressure() {
        Direction in = inletFace();
        for (GasPipeConnection conn : transport.connections()) {
            boolean inletSide = conn.side() == in;
            conn.setPressure(true,
                    GasPumpPressure.inboundPressureOnFace(open, getSpeed(), inletSide));
            conn.setPressure(false,
                    GasPumpPressure.outwardPressureOnFace(open, getSpeed(), inletSide));
        }
    }

    // ── 压力传播（Create PumpBlockEntity.distributePressureTo 的换皮）─────────

    /** 转速 / 手轮 / 转向变化：清压 + 双向重传播 + 两侧重排分压。 */
    public void updatePressureChange() {
        if (level == null || level.isClientSide) {
            return;
        }
        Direction front = outletFace();
        Direction back = inletFace();
        BlockPos frontPos = worldPosition.relative(front);
        BlockPos backPos = worldPosition.relative(back);
        GasPropagator.propagateChangedPipe(level, frontPos, level.getBlockState(frontPos));
        GasPropagator.propagateChangedPipe(level, backPos, level.getBlockState(backPos));
        transport.wipePressure();
        updateFront = true;
        updateBack = true;
    }

    public void updatePipesOnSide(Direction side) {
        if (!isSideAccessible(side)) {
            return;
        }
        updatePipeNetwork(isFront(side));
        transport.wipePressure();
    }

    private void updatePipeNetwork(boolean front) {
        if (front) {
            updateFront = true;
        } else {
            updateBack = true;
        }
    }

    /** 这一面是不是泵的「前 / 出气面」（Create {@code isFront} 等价）。 */
    public boolean isFront(Direction side) {
        return side == outletFace();
    }

    /** 进气侧 = 抽（true）；出气侧 = 推（false）。 */
    public boolean isPullingOnSide(boolean front) {
        return !front;
    }

    public boolean isSideAccessible(Direction side) {
        return side == inletFace() || side == outletFace();
    }

    protected void distributePressureTo(Direction side) {
        float pressureValue = GasPumpPressure.pumpPressure(open, getSpeed());
        if (pressureValue <= 0.0F || level == null) {
            return;
        }
        Face start = new Face(worldPosition, side);
        boolean pull = !isFront(side);
        Set<Face> targets = new HashSet<>();
        Map<BlockPos, GraphNode> pipeGraph = new HashMap<>();

        if (!pull) {
            GasPropagator.resetAffectedFluidNetworks(level, worldPosition, side.getOpposite());
        }

        if (!hasReachedValidEndpoint(start, pull)) {
            graphNode(pipeGraph, worldPosition, 0).map.put(side, pull);
            BlockPos firstPipe = start.connectedPos();
            graphNode(pipeGraph, firstPipe, 1).map.put(side.getOpposite(), !pull);

            java.util.ArrayDeque<SearchPos> frontier = new java.util.ArrayDeque<>();
            Set<BlockPos> visited = new HashSet<>();
            frontier.add(new SearchPos(1, firstPipe));
            int maxDistance = GasPropagator.GAS_PUMP_RANGE;

            while (!frontier.isEmpty()) {
                SearchPos entry = frontier.poll();
                int distance = entry.distance();
                BlockPos currentPos = entry.pos();

                if (!level.isLoaded(currentPos)) {
                    continue;
                }
                if (!visited.add(currentPos)) {
                    continue;
                }
                BlockState currentState = level.getBlockState(currentPos);
                GasTransportState pipeBehaviour = GasPropagator.getPipe(level, currentPos);
                if (pipeBehaviour == null) {
                    continue;
                }
                if (!(currentState.getBlock() instanceof GasTransportBlock tb)) {
                    continue;
                }
                for (Direction face : Direction.values()) {
                    if (!tb.canHaveFlowToward(currentState, face)) {
                        continue;
                    }
                    Face blockFace = new Face(currentPos, face);
                    BlockPos connectedPos = blockFace.connectedPos();
                    if (!level.isLoaded(connectedPos)) {
                        continue;
                    }
                    if (blockFace.isEquivalent(start)) {
                        continue;
                    }
                    if (hasReachedValidEndpoint(blockFace, pull)) {
                        graphNode(pipeGraph, currentPos, distance).map.put(face, pull);
                        targets.add(blockFace);
                        continue;
                    }
                    GasTransportState nextBehaviour = GasPropagator.getPipe(level, connectedPos);
                    if (nextBehaviour == null) {
                        continue;
                    }
                    if (level.getBlockEntity(connectedPos) instanceof GasPumpBlockEntity) {
                        continue;
                    }
                    if (visited.contains(connectedPos)) {
                        continue;
                    }
                    if (distance + 1 >= maxDistance) {
                        graphNode(pipeGraph, currentPos, distance).map.put(face, pull);
                        targets.add(blockFace);
                        continue;
                    }
                    graphNode(pipeGraph, currentPos, distance).map.put(face, pull);
                    graphNode(pipeGraph, connectedPos, distance + 1)
                            .map.put(face.getOpposite(), !pull);
                    frontier.add(new SearchPos(distance + 1, connectedPos));
                }
            }
        }

        Map<Integer, Set<Face>> validFaces = new HashMap<>();
        // 沿路径的 visited（防环 / 防同一格在一条路径上被重复展开）。
        Set<BlockPos> onPath = new HashSet<>();
        searchForEndpointRecursively(pipeGraph, targets, validFaces,
                new Face(start.pos(), start.oppositeFace()), pull, onPath);

        for (Set<Face> set : validFaces.values()) {
            int parallelBranches = Math.max(1, set.size() - 1);
            for (Face face : set) {
                BlockPos pipePos = face.pos();
                Direction pipeSide = face.face();
                if (pipePos.equals(worldPosition)) {
                    continue;
                }
                GraphNode node = pipeGraph.get(pipePos);
                if (node == null) {
                    continue;
                }
                Boolean inbound = node.map.get(pipeSide);
                if (inbound == null) {
                    continue;
                }
                GasTransportState targetPipe = GasPropagator.getPipe(level, pipePos);
                if (targetPipe == null) {
                    continue;
                }
                targetPipe.addPressure(pipeSide, inbound,
                        GasPumpPressure.endpointShare(pressureValue, set.size()));
            }
        }
    }

    private boolean searchForEndpointRecursively(Map<BlockPos, GraphNode> pipeGraph,
                                                 Set<Face> targets,
                                                 Map<Integer, Set<Face>> validFaces,
                                                 Face currentFace, boolean pull,
                                                 Set<BlockPos> onPath) {
        BlockPos currentPos = currentFace.pos();
        GraphNode node = pipeGraph.get(currentPos);
        if (node == null) {
            return false;
        }
        if (!onPath.add(currentPos)) {
            return false;   // 本路径已展开过该格（防环）
        }
        int distance = node.depth;
        boolean atLeastOneBranchSuccessful = false;
        for (Direction nextFacing : Direction.values()) {
            if (nextFacing == currentFace.face()) {
                continue;
            }
            if (!node.map.containsKey(nextFacing)) {
                continue;
            }
            Face localTarget = new Face(currentPos, nextFacing);
            if (targets.contains(localTarget)) {
                validFaces.computeIfAbsent(distance, k -> new HashSet<>()).add(localTarget);
                atLeastOneBranchSuccessful = true;
                continue;
            }
            Boolean recorded = node.map.get(nextFacing);
            if (recorded == null || recorded != pull) {
                continue;
            }
            if (!searchForEndpointRecursively(pipeGraph, targets, validFaces,
                    new Face(currentPos.relative(nextFacing), nextFacing.getOpposite()), pull,
                    onPath)) {
                continue;
            }
            validFaces.computeIfAbsent(distance, k -> new HashSet<>()).add(localTarget);
            atLeastOneBranchSuccessful = true;
        }
        if (atLeastOneBranchSuccessful) {
            validFaces.computeIfAbsent(distance, k -> new HashSet<>()).add(currentFace);
        }
        onPath.remove(currentPos);
        return atLeastOneBranchSuccessful;
    }

    private boolean hasReachedValidEndpoint(Face blockFace, boolean pull) {
        BlockPos connectedPos = blockFace.connectedPos();
        BlockState connectedState = level.getBlockState(connectedPos);
        BlockEntity blockEntity = level.getBlockEntity(connectedPos);
        Direction face = blockFace.face();

        if (connectedState.getBlock() instanceof GasPumpBlock
                && blockEntity instanceof GasPumpBlockEntity pump
                && pump.isSideAccessible(face)) {
            return pump.isPullingOnSide(pump.isFront(blockFace.oppositeFace())) != pull;
        }
        GasTransportState pipe = GasPropagator.getPipe(level, connectedPos);
        if (pipe != null && connectedState.getBlock() instanceof GasTransportBlock tb
                && tb.canHaveFlowToward(connectedState, face.getOpposite())) {
            return false;
        }
        if (GasHandlers.get(level, connectedPos, face.getOpposite()) != null) {
            return true;
        }
        return GasPropagator.isOpenEnd(level, blockFace.pos(), face);
    }

    private static GraphNode graphNode(Map<BlockPos, GraphNode> graph, BlockPos pos, int depth) {
        return graph.computeIfAbsent(pos, k -> new GraphNode(depth));
    }

    private static final class GraphNode {
        final int depth;
        final Map<Direction, Boolean> map = new HashMap<>();

        GraphNode(int depth) {
            this.depth = depth;
        }
    }

    private record SearchPos(int distance, BlockPos pos) {
    }

    private record Face(BlockPos pos, Direction face) {
        BlockPos connectedPos() {
            return pos.relative(face);
        }

        Direction oppositeFace() {
            return face.getOpposite();
        }

        boolean isEquivalent(Face other) {
            return equals(other)
                    || (connectedPos().equals(other.pos()) && pos.equals(other.connectedPos()));
        }
    }

    // ── 方向 / 驱动势（与分气池等旧件的兼容读数）────────────────────────────

    public boolean reversed() {
        return GasKinetics.reversedFor(Math.round(getSpeed()));
    }

    public Direction inletFace() {
        return GasPumpBlock.inletFace(getBlockState(), reversed());
    }

    public Direction outletFace() {
        return GasPumpBlock.outletFace(getBlockState(), reversed());
    }

    /** 手轮开关是否激活（旧分气池方向判读用）。 */
    public boolean sourceActive() {
        return open;
    }

    /** 旧分气池方向判读用的驱动千分比（0..1000；关 / 停转 ⇒ 0）。 */
    public int drivePermille() {
        return GasPumpPressure.drivePermille(open, getSpeed());
    }

    @Override
    public float calculateStressApplied() {
        this.lastStressApplied = GasKinetics.STRESS_IMPACT;
        return GasKinetics.STRESS_IMPACT;
    }

    // ── 存档 / 同步 ────────────────────────────────────────────────────────

    @Override
    protected void write(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.write(tag, registries, clientPacket);
        tag.putBoolean(KEY_OPEN, open);
        CompoundTag transportTag = new CompoundTag();
        transport.writeNbt(transportTag, registries);
        if (!transportTag.getAllKeys().isEmpty()) {
            tag.put(KEY_TRANSPORT, transportTag);
        }
    }

    @Override
    protected void read(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.read(tag, registries, clientPacket);
        open = tag.getBoolean(KEY_OPEN);
        if (tag.contains(KEY_TRANSPORT)) {
            transport.readNbt(tag.getCompound(KEY_TRANSPORT), registries);
        }
    }

    // ── 护目镜读数 ──────────────────────────────────────────────────────────

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.gas_pump.title")
                        .withStyle(ChatFormatting.WHITE))
                .forGoggles(tooltip);
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_pump.state")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(Component.translatable(open
                                ? "tooltip.unit_operations.gas_pump.on"
                                : "tooltip.unit_operations.gas_pump.off")
                        .withStyle(open ? ChatFormatting.GREEN : ChatFormatting.RED))
                .forGoggles(tooltip, 1);

        Direction in = inletFace();
        Direction out = outletFace();
        GasHandler src = handlerAt(in);
        GasHandler dst = handlerAt(out);
        boolean sourceHasGas = GasHandlers.amountOf(src) > 0;
        if (!sourceHasGas && level != null) {
            GasTransportState neighbor = GasPropagator.getPipe(level, worldPosition.relative(in));
            if (neighbor != null) {
                for (GasPipeConnection conn : neighbor.connections()) {
                    if (conn.hasFlow() && !conn.getFlow().fluid.isEmpty()) {
                        sourceHasGas = true;
                        break;
                    }
                }
            }
        }
        boolean outletPresent = dst != null || (level != null
                && level.getBlockState(worldPosition.relative(out)).getBlock() instanceof GasTransportBlock);
        boolean outletAccepts;
        if (dst != null) {
            outletAccepts = GasHandlers.capacityOf(dst) > GasHandlers.amountOf(dst);
        } else {
            outletAccepts = outletPresent;
        }
        String pushSuffix = GasPumpPressure.pushStatusSuffix(
                open, GasPumpPressure.pumpPressure(open, getSpeed()) > 0.0F,
                sourceHasGas, outletPresent, outletAccepts);
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_pump.push")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(Component.translatable("tooltip.unit_operations.gas_pump.push." + pushSuffix)
                        .withStyle("active".equals(pushSuffix) ? ChatFormatting.GREEN
                                : ChatFormatting.DARK_GRAY))
                .forGoggles(tooltip, 1);

        LangBuilder faces = CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_pump.faces")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(Component.translatable("tooltip.unit_operations.gas_pump.face." + faceKey(in))
                        .withStyle(ChatFormatting.AQUA))
                .add(Component.translatable("tooltip.unit_operations.gas_pump.nb." + neighbourKindKey(in))
                        .withStyle(ChatFormatting.DARK_AQUA))
                .text(" / ")
                .add(Component.translatable("tooltip.unit_operations.gas_pump.face." + faceKey(out))
                        .withStyle(ChatFormatting.GOLD))
                .add(Component.translatable("tooltip.unit_operations.gas_pump.nb." + neighbourKindKey(out))
                        .withStyle(ChatFormatting.DARK_GRAY));
        if (reversed()) {
            faces.add(Component.translatable("tooltip.unit_operations.gas_pump.reversed")
                    .withStyle(ChatFormatting.LIGHT_PURPLE));
        }
        faces.forGoggles(tooltip, 1);
        return true;
    }

    private GasHandler handlerAt(Direction face) {
        if (level == null) {
            return null;
        }
        return GasHandlers.get(level, worldPosition.relative(face), face.getOpposite());
    }

    private String neighbourKindKey(Direction face) {
        if (level == null) {
            return "empty";
        }
        BlockPos neighbourPos = worldPosition.relative(face);
        BlockEntity neighbour = level.getBlockEntity(neighbourPos);
        if (neighbour instanceof GasPumpBlockEntity) {
            return "pump";
        }
        BlockState neighbourState = level.getBlockState(neighbourPos);
        return (neighbourState.getBlock() instanceof GasTransportBlock
                || GasHandlers.get(level, neighbourPos, face.getOpposite()) != null)
                ? "pipe" : "empty";
    }

    private static String faceKey(Direction face) {
        return switch (face) {
            case DOWN -> "down";
            case UP -> "up";
            case NORTH -> "north";
            case SOUTH -> "south";
            case WEST -> "west";
            case EAST -> "east";
        };
    }
}
