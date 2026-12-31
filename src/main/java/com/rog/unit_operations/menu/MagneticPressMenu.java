/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.blockentity.MagneticPressBlockEntity;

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
 * <b>磁场取向压机面板</b> —— {@code unit_operations:magnetic_press}。
 *
 * <p>1 输入 + 1 输出物品槽；进度 / 时长 / 电量 / 转速 / 状态由 BE 的
 * {@code ContainerData}（7 槽）同步。
 */
public class MagneticPressMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 几何常量（菜单建槽与屏幕画槽井共用）。 */
    public static final int PANEL_W = 200;
    public static final int PANEL_H = 108;
    public static final int INPUT_X = 46;
    public static final int INPUT_Y = 28;
    public static final int OUTPUT_X = 136;
    public static final int OUTPUT_Y = 28;
    public static final int MACHINE_SLOTS = 2;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);

    private final MagneticPressBlockEntity be;
    private final ContainerData data;

    public MagneticPressMenu(int windowId, Inventory inventory, MagneticPressBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原。 */
    public MagneticPressMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof MagneticPressBlockEntity press ? press : null,
                null);
    }

    private MagneticPressMenu(int windowId, Inventory inventory, MagneticPressBlockEntity be,
                              Void unused) {
        super(ModMenus.MAGNETIC_PRESS.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(MagneticPressBlockEntity.DATA_COUNT);
        Container machine = be != null
                ? MachinePanelContainers.of(be.itemsHandler(), be::setChanged)
                : new SimpleContainer(MACHINE_SLOTS);

        addSlot(new MachinePanelSlot(machine, 0, MachinePanelSlot.Role.INPUT, INPUT_X, INPUT_Y));
        addSlot(new MachinePanelSlot(machine, 1, MachinePanelSlot.Role.OUTPUT, OUTPUT_X, OUTPUT_Y));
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
        return this.data.get(MagneticPressBlockEntity.DATA_PROGRESS);
    }

    public int getProcessingTime() {
        return this.data.get(MagneticPressBlockEntity.DATA_PROCESSING_TIME);
    }

    public int getEnergy() {
        return this.data.get(MagneticPressBlockEntity.DATA_ENERGY);
    }

    /** @return 0 核对中 / 1 未成型 / 2 已成型 */
    public int getStructureState() {
        return this.data.get(MagneticPressBlockEntity.DATA_STRUCTURE);
    }

    public int getMismatchCount() {
        return this.data.get(MagneticPressBlockEntity.DATA_MISMATCH);
    }

    /** @return 转速 × 10（0.1 RPM 精度） */
    public int getSpeedTenths() {
        return this.data.get(MagneticPressBlockEntity.DATA_SPEED);
    }

    /** @return 0 核对中 / 1 未成型 / 2 待机 / 3 应力不足或过载 / 4 缺电 / 5 原料 / 6 输出满 / 7 压制中 */
    public int getStatusCode() {
        return this.data.get(MagneticPressBlockEntity.DATA_STATUS);
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(MagneticPressBlockEntity.DATA_MANUAL_RUN) != 0;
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
            if (!moveItemStackTo(stack, 0, 1, false)) {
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
