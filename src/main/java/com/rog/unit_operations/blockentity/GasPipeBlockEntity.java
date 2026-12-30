/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.List;

import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.block.GasConnection;
import com.rog.unit_operations.block.GasPipeBlock;
import com.rog.unit_operations.bootstrap.ModGasPipe;
import com.rog.unit_operations.gas.network.GasPropagator;
import com.rog.unit_operations.gas.network.GasTransportState;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.foundation.utility.CreateLang;

import net.createmod.catnip.lang.LangBuilder;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>气体管道的方块实体</b> —— 换皮后的<b>输运件</b>（2026-12-27）：
 * <b>无库存</b>，每面一个 {@link com.rog.unit_operations.gas.network.GasPipeConnection}，
 * 由 {@link GasTransportState} 驱动（Create {@code FluidTransportBehaviour} 换皮，
 * 自写、不继承 Create）。
 *
 * <p>不再登记 {@code GasHandlers.GAS_HANDLER}（输运件不交能力；只有端点交）。
 * 护目镜读当前通过的流体（流的成分明细复用收集室的 {@code addCompositionLines}）。
 */
public class GasPipeBlockEntity extends BlockEntity
        implements IHaveGoggleInformation, GasTransportState.Holder {

    /** NBT 键：输运状态（每面连接 / 压力 / 流）。 */
    private static final String KEY_TRANSPORT = "Transport";

    /** 客户端同步节流（刻）。 */
    private static final int SYNC_INTERVAL_TICKS = 10;

    private final GasTransportState transport = new GasTransportState(this);

    /** 有没有「流 / 连接状态变了、还没推给客户端」的事。 */
    private boolean syncDirty;

    /** 客户端同步节流倒计时（仅服务端有意义）。 */
    private int syncCooldown;

    /** 首次服务端 tick 补一次压力传播（区块重载后泵能发现这根管）。 */
    private boolean firstTick = true;

    /** 首次传播错峰延迟（0..7 刻；按坐标散开，避免整片区块同一刻一起 BFS）。 */
    private int firstTickDelay = -1;

    public GasPipeBlockEntity(BlockPos pos, BlockState state) {
        super(ModGasPipe.GAS_PIPE_BE.get(), pos, state);
    }

    @Override
    public GasTransportState gasTransport() {
        return transport;
    }

    /** 让本格下次同步窗口把状态推给客户端（护目镜读数新鲜）。 */
    public void markSyncDirty() {
        syncDirty = true;
    }

    /**
     * 服务端每刻一次（由 {@code GasPipeBlock#getTicker} 挂）。
     */
    public void serverTick() {
        if (level == null || level.isClientSide) {
            return;
        }
        if (firstTick) {
            if (firstTickDelay < 0) {
                firstTickDelay = Math.floorMod(worldPosition.hashCode(), 8);
            }
            if (firstTickDelay > 0) {
                firstTickDelay--;
            } else {
                firstTick = false;
                // 同片网络在窗口内只做一次 BFS（其余管被覆盖去重），避免加载尖峰。
                GasPropagator.propagateOnLoad(level, worldPosition, getBlockState());
            }
        }
        if (transport.tick()) {
            syncDirty = true;
        }
        if (syncCooldown > 0) {
            syncCooldown--;
        }
        if (syncDirty && syncCooldown == 0) {
            syncDirty = false;
            syncCooldown = SYNC_INTERVAL_TICKS;
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_ALL);
        }
    }

    // ── 落盘 / 同步 ────────────────────────────────────────────────────────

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

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        return saveWithoutMetadata(registries);
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    // ── 护目镜读数 ──────────────────────────────────────────────────────────

    /**
     * 气体管道护目镜：标题 + 管网接入路数 + 当前通过流体的成分明细。
     */
    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.gas_pipe.title")
                        .withStyle(ChatFormatting.WHITE))
                .forGoggles(tooltip);

        int links = countLinks();
        LangBuilder netLine = CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_pipe.network")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ");
        if (links == 0) {
            netLine.add(Component.translatable("tooltip.unit_operations.gas_pipe.network.none")
                    .withStyle(ChatFormatting.DARK_GRAY));
        } else {
            netLine.add(Component.translatable("tooltip.unit_operations.gas_pipe.network.linked", links)
                    .withStyle(ChatFormatting.AQUA));
        }
        netLine.forGoggles(tooltip, 1);

        FluidStack shown = transport.displayFluid();
        if (!shown.isEmpty()) {
            ModFluids.addCompositionLines(tooltip, shown);
        }
        return true;
    }

    private int countLinks() {
        if (level == null) {
            return 0;
        }
        BlockState state = getBlockState();
        int n = 0;
        for (Direction d : Direction.values()) {
            if (!state.hasProperty(PipeBlock.PROPERTY_BY_DIRECTION.get(d))
                    || !state.getValue(PipeBlock.PROPERTY_BY_DIRECTION.get(d))) {
                continue;
            }
            BlockPos neighbourPos = worldPosition.relative(d);
            if (GasConnection.canConnectTo(level, neighbourPos,
                    level.getBlockState(neighbourPos), d)) {
                n++;
            }
        }
        return n;
    }
}
