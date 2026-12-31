/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.blockentity.SortingTableBlockEntity;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

/**
 * <b>分选摇床中控台面板</b> —— {@code unit_operations:sorting_table}。
 *
 * <p>无物品槽（料在正下方传送带 / 置物台上）；只显示状态 / 进度 / 转速 / 功率。
 */
public class SortingTableMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 几何常量（菜单建槽与屏幕共用）。 */
    public static final int PANEL_W = 200;
    public static final int PANEL_H = 88;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);

    private final SortingTableBlockEntity be;
    private final ContainerData data;

    public SortingTableMenu(int windowId, Inventory inventory, SortingTableBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原。 */
    public SortingTableMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof SortingTableBlockEntity table ? table : null,
                null);
    }

    private SortingTableMenu(int windowId, Inventory inventory, SortingTableBlockEntity be,
                             Void unused) {
        super(ModMenus.SORTING_TABLE.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(SortingTableBlockEntity.DATA_COUNT);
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
        addDataSlots(this.data);
    }

    // ── 数据槽只读窗口 ──────────────────────────────────────────────────────

    public int getProgress() {
        return this.data.get(SortingTableBlockEntity.DATA_PROGRESS);
    }

    public int getRequired() {
        return this.data.get(SortingTableBlockEntity.DATA_REQUIRED);
    }

    public boolean isSorting() {
        return this.data.get(SortingTableBlockEntity.DATA_SORTING) != 0;
    }

    public boolean isPowered() {
        return this.data.get(SortingTableBlockEntity.DATA_POWERED) != 0;
    }

    /** @return 0 核对中 / 1 已成型 / 2 未成型 */
    public int getStructureState() {
        return this.data.get(SortingTableBlockEntity.DATA_STRUCTURE);
    }

    public int getMismatchCount() {
        return this.data.get(SortingTableBlockEntity.DATA_MISMATCH);
    }

    /** @return 转速 × 10（0.1 RPM 精度） */
    public int getSpeedTenths() {
        return this.data.get(SortingTableBlockEntity.DATA_SPEED);
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(SortingTableBlockEntity.DATA_MANUAL_RUN) != 0;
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
        boolean moved;
        if (index < 27) {
            moved = moveItemStackTo(stack, 27, PLAYER_SLOT_COUNT, true);
        } else {
            moved = moveItemStackTo(stack, 0, 27, false);
        }
        if (!moved) {
            return ItemStack.EMPTY;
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
