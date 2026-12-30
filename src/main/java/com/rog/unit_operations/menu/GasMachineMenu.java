/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.SeparationTargets;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;
import com.rog.unit_operations.client.widget.CryoSepLayout;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

/**
 * <b>气体机器面板（8 台共用）</b> —— {@code unit_operations:gas_machine}。
 *
 * <p>4 输入 + 4 输出物品槽；罐量 / 进度 / 电量 / 状态 / 选气档位全部走
 * {@link GasMachineBlockEntity} 的 {@code ContainerData}（17 槽）。屏幕见
 * {@code client/GasMachineScreen}。
 *
 * <p>🔴 深冷空分塔（通用分离塔）在罐区下方多一块 6 档选气条（N₂ / O₂ / Ar / CO₂ /
 * Cl₂ / H₂）：点第 i 片 ⇒ {@code clickMenuButton(i)} ⇒ 服务端 {@code setSepTarget(i)}。
 * 面板高度随之加高到 186（其它机器该区域留空）。
 */
public class GasMachineMenu extends AbstractContainerMenu {

    /** 几何常量（菜单建槽与屏幕画槽井共用）。 */
    public static final int PANEL_W = 196;
    /** 面板高：原 150 + 下方 6 档选气条区（36 px）。 */
    public static final int PANEL_H = 186;
    public static final int INPUT_X = 10;
    public static final int INPUT_Y = 26;
    public static final int INPUT_COUNT = GasMachineBalance.INPUT_ITEM_SLOTS;
    public static final int OUTPUT_X = 110;
    public static final int OUTPUT_Y = 26;
    public static final int OUTPUT_COUNT = GasMachineBalance.OUTPUT_ITEM_SLOTS;
    public static final int MACHINE_SLOTS = INPUT_COUNT + OUTPUT_COUNT;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);

    /** 那个方块实体（客户端尚未同步时可能为 null）。 */
    private final GasMachineBlockEntity be;
    /** 数据槽来源（服务端 BE；客户端 BE 缺失时为空壳）。 */
    private final ContainerData data;
    /** 实例物品栏 y（分离塔面板 218 → 228；其余 186 → 196）。 */
    private final int invY;

    public GasMachineMenu(int windowId, Inventory inventory, GasMachineBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原（顺序必须与服务端写的一致）。 */
    public GasMachineMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof GasMachineBlockEntity machine ? machine : null,
                null);
    }

    private GasMachineMenu(int windowId, Inventory inventory, GasMachineBlockEntity be, Void unused) {
        super(ModMenus.GAS_MACHINE.get(), windowId);
        this.be = be;
        this.invY = MachinePanelLayout.invY(panelHeight());
        this.data = be != null ? be : new SimpleContainerData(GasMachineBlockEntity.DATA_COUNT);
        Container machine = be != null
                ? MachinePanelContainers.ofPair(be.inputHandler(), be.outputHandler(), be::setChanged)
                : new SimpleContainer(MACHINE_SLOTS);

        for (int i = 0; i < INPUT_COUNT; i++) {
            addSlot(new MachinePanelSlot(machine, i, MachinePanelSlot.Role.INPUT,
                    INPUT_X + i * 18, INPUT_Y));
        }
        for (int i = 0; i < OUTPUT_COUNT; i++) {
            addSlot(new MachinePanelSlot(machine, INPUT_COUNT + i, MachinePanelSlot.Role.OUTPUT,
                    OUTPUT_X + i * 18, OUTPUT_Y));
        }
        addPlayerSlots(inventory);
        addDataSlots(this.data);
    }

    private void addPlayerSlots(Inventory inventory) {
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inventory, 9 + row * 9 + col,
                        INV_X + MachinePanelLayout.INV_COL_X + col * 18,
                        this.invY + MachinePanelLayout.INV_ROW_Y + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inventory, col,
                    INV_X + MachinePanelLayout.INV_COL_X + col * 18,
                    this.invY + MachinePanelLayout.INV_HOTBAR_Y));
        }
    }

    // ── 数据槽只读窗口 ──────────────────────────────────────────────────────

    public int getProgress() {
        return this.data.get(GasMachineBlockEntity.DATA_PROGRESS);
    }

    public int getProcessingTime() {
        return this.data.get(GasMachineBlockEntity.DATA_PROCESSING_TIME);
    }

    public int getEnergy() {
        return this.data.get(GasMachineBlockEntity.DATA_ENERGY);
    }

    /** @return {@link GasMachineBalance.Status} 的序数 */
    public int getStatusOrdinal() {
        return this.data.get(GasMachineBlockEntity.DATA_STATUS);
    }

    /** @return 0 核对中 / 1 已成型 / 2 未成型 */
    public int getStructureState() {
        return this.data.get(GasMachineBlockEntity.DATA_STRUCTURE);
    }

    public int getMismatchCount() {
        return this.data.get(GasMachineBlockEntity.DATA_MISMATCH);
    }

    public int getInGasAmount(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_IN_GAS_BASE + tank * 2);
    }

    public int getInGasFluid(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_IN_GAS_BASE + tank * 2 + 1);
    }

    public int getOutGasAmount(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_GAS_BASE + tank * 2);
    }

    public int getOutGasFluid(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_GAS_BASE + tank * 2 + 1);
    }

    public int getInputFluidAmount() {
        return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_AMOUNT);
    }

    public int getInputFluidId() {
        return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_ID);
    }

    /** @return 第 {@code tank} 只进液罐（0/1）当前存量（mB；越界 ⇒ 0） */
    public int getInputFluidAmount(int tank) {
        if (tank == 0) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_AMOUNT);
        }
        if (tank == 1) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_1_AMOUNT);
        }
        return 0;
    }

    /** @return 第 {@code tank} 只进液罐（0/1）流体编码（{@code MachinePanelFluid.encode}；越界 ⇒ 0） */
    public int getInputFluidId(int tank) {
        if (tank == 0) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_ID);
        }
        if (tank == 1) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_1_ID);
        }
        return 0;
    }

    /** @return 第 {@code tank} 只出液罐（0/1）当前存量（mB；越界 ⇒ 0） */
    public int getOutputFluidAmount(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_FLUID_BASE + tank * 2);
    }

    /** @return 第 {@code tank} 只出液罐（0/1）流体编码（越界 ⇒ 0） */
    public int getOutputFluidId(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_FLUID_BASE + tank * 2 + 1);
    }

    /** @return 面板显示几只进液罐（有 FLUID_IN 口 2 只；其余保留旧界面 1 只占位行） */
    public int getInFluidTankRows() {
        return this.be != null && this.be.hasFluidInPort()
                ? GasMachineBalance.INPUT_FLUID_TANKS : 1;
    }

    /** @return 面板显示出液罐行数（有 FLUID_OUT 口 2 只；无口 0） */
    public int getOutFluidTankRows() {
        return this.be != null && this.be.hasFluidOutPort()
                ? GasMachineBalance.OUTPUT_FLUID_TANKS : 0;
    }

    /** @return 机器 id（{@code cryo_air_tower} / {@code gas_mixer} / …；客户端 BE 缺失 ⇒ 空串） */
    public String getMachineId() {
        return this.be != null ? this.be.machineId() : "";
    }

    /** @return 是不是深冷空分塔（通用分离塔，面板显示 6 档选气条） */
    public boolean isSeparator() {
        return SeparationTargets.isSeparator(getMachineId());
    }

    /** @return 深冷空分塔当前选气档位（0..7；非分离塔恒 0） */
    public int getSepTarget() {
        return this.data.get(GasMachineBlockEntity.DATA_SEP_TARGET);
    }

    /** @return 深冷空分塔放掉位掩码（18 位） */
    public int getSepDiscard() {
        return this.data.get(GasMachineBlockEntity.DATA_SEP_DISCARD)
                & SeparationTargets.DISCARD_MAX;
    }

    /** @return pickInputTank(目标) 选中的进气罐 0/1；无 mixed_gas ⇒ -1 */
    public int getSepTank() {
        return this.data.get(GasMachineBlockEntity.DATA_SEP_TANK);
    }

    /**
     * 解码第 {@code tank} 只气体罐的成分槽（0=进气1, 1=进气2, 2=出气1, 3=出气2）。
     *
     * @return 18 条（空槽为 ("", 0)）；越界 ⇒ 空表
     */
    public List<CryoSepLayout.CompEntry> getTankComp(int tank) {
        if (tank < 0 || tank >= 4) {
            return List.of();
        }
        int base = GasMachineBlockEntity.DATA_COMP_BASE
                + tank * GasMachineBlockEntity.COMP_STRIDE;
        List<CryoSepLayout.CompEntry> out = new ArrayList<>(CryoSepLayout.COMP_STRIDE);
        for (int k = 0; k < GasMachineBlockEntity.COMP_STRIDE; k++) {
            out.add(CryoSepLayout.decodeComp(this.data.get(base + k)));
        }
        return out;
    }

    /** @return 整屏面板高度：分离塔 218（4 只气体罐带成分副行），其余 186 */
    public int panelHeight() {
        return isSeparator() ? CryoSepLayout.PANEL_H_TOWER : PANEL_H;
    }

    /** @return 单只出气罐容量（空分塔 20000，其余 4000） */
    public int getOutGasCapacity() {
        return GasMachineBalance.outputCapacityFor(getMachineId());
    }

    // ── 原版要求 ────────────────────────────────────────────────────────────

    /**
     * 面板按钮：分离塔 0..7 = 设分出目标；8..25 = 翻转放掉位（k = id − 8）；
     * 其余按钮 / 非分离塔走原版默认。
     */
    @Override
    public boolean clickMenuButton(Player player, int id) {
        if (this.be != null && this.isSeparator()) {
            if (id >= 0 && id < SeparationTargets.SEPARABLE_COUNT) {
                this.be.setSepTarget(id);
                return true;
            }
            if (id >= SeparationTargets.BTN_DISCARD_BASE
                    && id < SeparationTargets.BTN_DISCARD_BASE
                    + SeparationTargets.ALL_SPECIES_COUNT) {
                this.be.toggleSepDiscard(id - SeparationTargets.BTN_DISCARD_BASE);
                return true;
            }
        }
        return super.clickMenuButton(player, id);
    }

    @Override
    public boolean stillValid(Player player) {
        return this.be != null
                && this.be.getLevel() != null
                && this.be.getBlockPos().distSqr(player.blockPosition()) <= 64.0D;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        Slot slot = this.slots.get(index);
        if (slot == null || !slot.hasItem()) {
            return ItemStack.EMPTY;
        }
        ItemStack stack = slot.getItem();
        ItemStack before = stack.copy();
        int playerStart = MACHINE_SLOTS;
        int playerEnd = playerStart + PLAYER_SLOT_COUNT;
        if (index < MACHINE_SLOTS) {
            if (!moveItemStackTo(stack, playerStart, playerEnd, true)) {
                return ItemStack.EMPTY;
            }
        } else {
            if (!moveItemStackTo(stack, 0, INPUT_COUNT, false)) {
                return ItemStack.EMPTY;
            }
        }
        if (stack.isEmpty()) {
            slot.setByPlayer(ItemStack.EMPTY);
        } else {
            slot.setChanged();
        }
        if (before.getCount() == stack.getCount()) {
            return ItemStack.EMPTY;
        }
        slot.onTake(player, stack);
        return before;
    }
}
