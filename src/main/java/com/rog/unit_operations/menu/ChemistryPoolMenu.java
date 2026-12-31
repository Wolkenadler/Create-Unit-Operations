/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.block.ChemistryPoolBalance;
import com.rog.unit_operations.blockentity.ChemistryPoolBlockEntity;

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
 * <b>化学反应池终端面板</b> —— {@code unit_operations:chemistry_pool}。
 *
 * <p>18 输入（6×3）+ 9 输出（3×3）物品槽；4 组罐（输入液 / 输入气 / 输出液 / 输出气，
 * 各 2×4000 mB）与进度 / 电量 / 状态走 BE 的 {@code ContainerData}（22 槽）。
 */
public class ChemistryPoolMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 几何常量（菜单建槽与屏幕画槽井共用）。 */
    public static final int PANEL_W = 320;
    public static final int PANEL_H = 130;
    public static final int INPUT_X = 8;
    public static final int INPUT_Y = 24;
    public static final int INPUT_COLS = 6;
    public static final int INPUT_ROWS = 3;
    public static final int OUTPUT_X = 130;
    public static final int OUTPUT_Y = 24;
    public static final int OUTPUT_COLS = 3;
    public static final int OUTPUT_ROWS = 3;
    public static final int INPUT_COUNT = ChemistryPoolBalance.INPUT_ITEM_SLOTS;
    public static final int OUTPUT_COUNT = ChemistryPoolBalance.OUTPUT_ITEM_SLOTS;
    public static final int MACHINE_SLOTS = INPUT_COUNT + OUTPUT_COUNT;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);

    /** 罐组下标。 */
    public static final int GROUP_INPUT_LIQUID = 0;
    public static final int GROUP_INPUT_GAS = 1;
    public static final int GROUP_OUTPUT_LIQUID = 2;
    public static final int GROUP_OUTPUT_GAS = 3;

    private final ChemistryPoolBlockEntity be;
    private final ContainerData data;

    public ChemistryPoolMenu(int windowId, Inventory inventory, ChemistryPoolBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原。 */
    public ChemistryPoolMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof ChemistryPoolBlockEntity pool ? pool : null,
                null);
    }

    private ChemistryPoolMenu(int windowId, Inventory inventory, ChemistryPoolBlockEntity be,
                              Void unused) {
        super(ModMenus.CHEMISTRY_POOL.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(ChemistryPoolBlockEntity.DATA_COUNT);
        Container machine = be != null
                ? MachinePanelContainers.ofPair(be.inputHandler(), be.outputHandler(), be::setChanged)
                : new SimpleContainer(MACHINE_SLOTS);

        for (int row = 0; row < INPUT_ROWS; row++) {
            for (int col = 0; col < INPUT_COLS; col++) {
                int idx = row * INPUT_COLS + col;
                addSlot(new MachinePanelSlot(machine, idx, MachinePanelSlot.Role.INPUT,
                        INPUT_X + col * 18, INPUT_Y + row * 18));
            }
        }
        for (int row = 0; row < OUTPUT_ROWS; row++) {
            for (int col = 0; col < OUTPUT_COLS; col++) {
                int idx = INPUT_COUNT + row * OUTPUT_COLS + col;
                addSlot(new MachinePanelSlot(machine, idx, MachinePanelSlot.Role.OUTPUT,
                        OUTPUT_X + col * 18, OUTPUT_Y + row * 18));
            }
        }
        addPlayerSlots(inventory);
        addDataSlots(this.data);
    }

    private void addPlayerSlots(Inventory inventory) {
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inventory, 9 + row * 9 + col,
                        INV_X + MachinePanelLayout.INV_COL_X + col * 18,
                        INV_Y + MachinePanelLayout.INV_ROW_Y + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inventory, col,
                    INV_X + MachinePanelLayout.INV_COL_X + col * 18,
                    INV_Y + MachinePanelLayout.INV_HOTBAR_Y));
        }
    }

    // ── 数据槽只读窗口 ──────────────────────────────────────────────────────

    public int getProgress() {
        return this.data.get(ChemistryPoolBlockEntity.DATA_PROGRESS);
    }

    public int getProcessingTime() {
        return this.data.get(ChemistryPoolBlockEntity.DATA_PROCESSING_TIME);
    }

    public int getEnergy() {
        return this.data.get(ChemistryPoolBlockEntity.DATA_ENERGY);
    }

    /** @return {@link ChemistryPoolBalance.Status} 的序数 */
    public int getStatusOrdinal() {
        return this.data.get(ChemistryPoolBlockEntity.DATA_STATUS);
    }

    /** @return 0 核对中 / 1 已成型 / 2 未成型 */
    public int getStructureState() {
        return this.data.get(ChemistryPoolBlockEntity.DATA_STRUCTURE);
    }

    public int getMismatchCount() {
        return this.data.get(ChemistryPoolBlockEntity.DATA_MISMATCH);
    }

    /**
     * @param group 罐组（{@link #GROUP_INPUT_LIQUID} 等）
     * @param tank  组内第几只罐（0..1）
     * @return 现有量 mB
     */
    public int getTankAmount(int group, int tank) {
        return this.data.get(ChemistryPoolBlockEntity.DATA_TANK_BASE
                + group * 4 + tank * 2);
    }

    /**
     * @param group 罐组
     * @param tank  组内第几只罐
     * @return 流体编码（{@link MachinePanelFluid}）
     */
    public int getTankFluid(int group, int tank) {
        return this.data.get(ChemistryPoolBlockEntity.DATA_TANK_BASE
                + group * 4 + tank * 2 + 1);
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(ChemistryPoolBlockEntity.DATA_MANUAL_RUN) != 0;
    }

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (buttonId == com.rog.unit_operations.block.ManualRunControl.BTN_TOGGLE) {
            return this.be != null && stillValid(player) && this.be.toggleManualRunEnabled();
        }
        return false;
    }

    // ── 原版要求 ────────────────────────────────────────────────────────────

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
