/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.GasValveBlock;
import com.rog.unit_operations.bootstrap.ModGasBlocks;
import com.rog.unit_operations.gas.network.GasPropagator;
import com.rog.unit_operations.gas.network.GasTransportState;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.foundation.utility.CreateLang;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import java.util.List;

/**
 * <b>气体阀门方块实体</b> —— 换皮后的<b>轴向输运件</b>（2026-12-27）：
 * 无阀腔 / 无库存 / 不交 {@code GAS_HANDLER}。
 *
 * <p>输运件契约：{@code canHaveFlowToward} = 管轴两面；
 * {@code canPullFluidFrom} = {@code ENABLED && super}（关阀 = 墙）。
 * 开合变化触发 {@link GasPropagator} 重传播与受影响网络重置。
 */
public class GasValveBlockEntity extends BlockEntity
        implements IHaveGoggleInformation, GasTransportState.Holder {

    private static final String KEY_TRANSPORT = "Transport";

    private final GasTransportState transport = new GasTransportState(this);

    /** 上一拍的通断（变化时重传播压力）。 */
    private boolean lastOpen;

    public GasValveBlockEntity(BlockPos pos, BlockState state) {
        super(ModGasBlocks.GAS_VALVE_BE.get(), pos, state);
        this.lastOpen = isOpen();
    }

    @Override
    public GasTransportState gasTransport() {
        return transport;
    }

    /** 本阀此刻通不通 —— 读方块态 {@code ENABLED}（唯一真值源）。 */
    public boolean isOpen() {
        BlockState state = getBlockState();
        return state.hasProperty(GasValveBlock.ENABLED) && state.getValue(GasValveBlock.ENABLED);
    }

    /** 服务端每刻一次（由 {@code GasValveBlock#getTicker} 挂）。 */
    public void serverTick() {
        if (level == null || level.isClientSide) {
            return;
        }
        boolean open = isOpen();
        if (open != lastOpen) {
            lastOpen = open;
            GasPropagator.propagateChangedPipe(level, worldPosition, getBlockState());
            GasPropagator.resetAffectedFluidNetworks(level, worldPosition, null);
        }
        transport.tick();
    }

    // ── 落盘 ────────────────────────────────────────────────────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        CompoundTag transportTag = new CompoundTag();
        transport.writeNbt(transportTag, registries);
        if (!transportTag.getAllKeys().isEmpty()) {
            tag.put(KEY_TRANSPORT, transportTag);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains(KEY_TRANSPORT)) {
            transport.readNbt(tag.getCompound(KEY_TRANSPORT), registries);
        }
    }

    // ── 护目镜读数：开 / 关 + 红石 ──────────────────────────────────────────

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.gas_valve.title")
                        .withStyle(ChatFormatting.WHITE))
                .forGoggles(tooltip);
        boolean open = readEnabled();
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_valve.state")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(Component.translatable(open
                                ? "tooltip.unit_operations.gas_valve.open"
                                : "tooltip.unit_operations.gas_valve.closed")
                        .withStyle(open ? ChatFormatting.GREEN : ChatFormatting.RED))
                .forGoggles(tooltip, 1);
        boolean powered = level != null && level.hasNeighborSignal(worldPosition);
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_valve.redstone")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(Component.translatable(powered
                                ? "tooltip.unit_operations.gas_valve.redstone.powered"
                                : "tooltip.unit_operations.gas_valve.redstone.unpowered")
                        .withStyle(powered ? ChatFormatting.GOLD : ChatFormatting.DARK_GRAY))
                .forGoggles(tooltip, 1);
        return true;
    }

    /** 读方块状态的 ENABLED（唯一真值源）；方块态被挖掉那一帧兜底「关」。 */
    private boolean readEnabled() {
        BlockState state = getBlockState();
        return state.hasProperty(GasValveBlock.ENABLED) && state.getValue(GasValveBlock.ENABLED);
    }
}
