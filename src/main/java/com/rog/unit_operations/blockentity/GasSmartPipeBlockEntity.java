/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.bootstrap.ModGasSmartPipe;
import com.rog.unit_operations.gas.network.GasPropagator;
import com.rog.unit_operations.gas.network.GasSmartPipeFilter;
import com.rog.unit_operations.gas.network.GasTransportState;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.foundation.utility.CreateLang;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.fluids.FluidStack;

import java.util.List;

/**
 * <b>智能气体管的方块实体</b> —— 轴向输运件（{@link GasTransportState}）+ 过滤气种
 * （{@link #filterGas}，空串 = 不过滤）。<b>不交</b> {@code GasHandlers.GAS_HANDLER}。
 *
 * <h2>过滤改变 ⇒ 重传播</h2>
 * {@link #setFilterGas(String)}（菜单选档 / 读档收口）在服务端调
 * {@link GasPropagator#propagateChangedPipe} + {@link GasPropagator#resetAffectedFluidNetworks}
 * （照 Create {@code onFilterChanged}），并立刻广播 BE 数据给客户端（护目镜读数新鲜）。
 *
 * <h2>同步</h2>
 * <ul>
 *   <li>过滤气种：{@link #getUpdateTag} / {@link #getUpdatePacket} 随方块广播同步；</li>
 *   <li>菜单高亮：{@code GasSmartPipeFilterMenu} 的 {@code DataSlot} 实时镜像
 *       （不依赖上面的方块广播）；</li>
 *   <li>输运流态：与 {@code GasPipeBlockEntity} 同款节流（{@code SYNC_INTERVAL_TICKS}）。</li>
 * </ul>
 */
public class GasSmartPipeBlockEntity extends BlockEntity
        implements IHaveGoggleInformation, GasTransportState.Holder {

    /** NBT 键：过滤气种（流体全名 / 空串 = 无过滤）。 */
    public static final String KEY_FILTER_GAS = "FilterGas";

    /** NBT 键：输运状态。 */
    private static final String KEY_TRANSPORT = "Transport";

    /** 客户端同步节流（刻）。 */
    private static final int SYNC_INTERVAL_TICKS = 10;

    private final GasTransportState transport = new GasTransportState(this);

    /** 过滤气种（{@link GasSmartPipeFilter#NONE} = 不过滤；否则是 19 档清单里的纯气流体 id）。 */
    private String filterGas = GasSmartPipeFilter.NONE;

    /** 有没有「流 / 连接状态变了、还没推给客户端」的事。 */
    private boolean syncDirty;

    /** 客户端同步节流倒计时（仅服务端有意义）。 */
    private int syncCooldown;

    /** 首次服务端 tick 补一次压力传播（区块重载后泵能发现这根智能管）。 */
    private boolean firstTick = true;

    /** 首次传播错峰延迟（0..7 刻；按坐标散开，避免整片区块同一刻一起 BFS）。 */
    private int firstTickDelay = -1;

    public GasSmartPipeBlockEntity(BlockPos pos, BlockState state) {
        super(ModGasSmartPipe.GAS_SMART_PIPE_BE.get(), pos, state);
    }

    @Override
    public GasTransportState gasTransport() {
        return transport;
    }

    /** @return 当前过滤气种（{@link GasSmartPipeFilter#NONE} = 不过滤）。 */
    public String getFilterGas() {
        return filterGas;
    }

    /**
     * 设置过滤气种（非法值/占位 id 收口成无过滤）。
     *
     * @param gas 目标过滤 id 或空串
     * @return 真的变了 ⇒ true
     */
    public boolean setFilterGas(String gas) {
        String next = GasSmartPipeFilter.sanitize(gas);
        if (next.equals(this.filterGas)) {
            return false;
        }
        this.filterGas = next;
        setChanged();
        if (level != null && !level.isClientSide) {
            GasPropagator.propagateChangedPipe(level, worldPosition, getBlockState());
            GasPropagator.resetAffectedFluidNetworks(level, worldPosition, null);
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_ALL);
        }
        return true;
    }

    /**
     * 服务端每刻一次（由 {@code GasSmartPipeBlock#getTicker} 挂）。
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
        if (!filterGas.isEmpty()) {
            tag.putString(KEY_FILTER_GAS, filterGas);
        }
        CompoundTag transportTag = new CompoundTag();
        transport.writeNbt(transportTag, registries);
        if (!transportTag.getAllKeys().isEmpty()) {
            tag.put(KEY_TRANSPORT, transportTag);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        filterGas = GasSmartPipeFilter.sanitize(
                tag.contains(KEY_FILTER_GAS) ? tag.getString(KEY_FILTER_GAS) : GasSmartPipeFilter.NONE);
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

    // ── 护目镜读数：过滤气种 + 当前通过的流体 ──────────────────────────────

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.gas_smart_pipe.title")
                        .withStyle(ChatFormatting.WHITE))
                .forGoggles(tooltip);

        String filter = getFilterGas();
        Component filterValue;
        if (filter.isEmpty()) {
            filterValue = Component.translatable("tooltip.unit_operations.gas_smart_pipe.filter.none");
        } else {
            filterValue = Component.translatable(GasSmartPipeFilter.nameKeyFor(filter));
        }
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_smart_pipe.filter")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(filterValue.copy().withStyle(ChatFormatting.AQUA))
                .forGoggles(tooltip, 1);

        FluidStack shown = transport.displayFluid();
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_smart_pipe.flow")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(shown.isEmpty()
                        ? Component.translatable("tooltip.unit_operations.gas_smart_pipe.flow.none")
                        .withStyle(ChatFormatting.DARK_GRAY)
                        : shown.getHoverName().copy().withStyle(ChatFormatting.GREEN))
                .forGoggles(tooltip, 1);
        if (!shown.isEmpty()) {
            ModFluids.addCompositionLines(tooltip, shown);
        }
        return true;
    }
}
