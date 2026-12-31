/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.blockentity.FuelCellPlantBlockEntity;
import com.rog.unit_operations.bootstrap.ModFuelCellPlant;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

/**
 * <b>氢氧燃料电池发电机组专用面板菜单</b> —— {@code unit_operations:fuel_cell_plant}。
 *
 * <p>只读面板：<b>无机器槽位、无按钮、无开关</b>（仅玩家物品栏 9×3 + 快捷栏 9 格）；
 * 全部读数走 {@link FuelCellPlantBlockEntity} 的 {@code ContainerData}（12 个数据槽，
 * 见设计.md §五）。屏幕见 {@code client/FuelCellPlantScreen}。
 *
 * <h2>🔴 几何常量（菜单建槽与屏幕画槽井共用同一组）</h2>
 * <pre>
 *   PANEL_W = 196, PANEL_H = 190            // 上方机器面板逻辑尺寸
 *   INV_X = 10 (= MachinePanelLayout.invX(196))
 *   INV_Y = 200 (= PANEL_H + GAP)
 *   玩家背包格：x = INV_X + 8 + col*18, y = INV_Y + 18 + row*18  (row 0..2)
 *   快捷栏格：  x = INV_X + 8 + col*18, y = INV_Y + 76
 *   整屏逻辑尺寸：196 × (200 + 96 = 296)
 * </pre>
 */
public class FuelCellPlantMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 机器面板逻辑宽（px）。 */
    public static final int PANEL_W = 196;
    /** 机器面板逻辑高（px）。 */
    public static final int PANEL_H = 190;
    /** 机器槽总数（只读面板恒 0）。 */
    public static final int MACHINE_SLOTS = 0;
    /** 玩家物品栏槽数（27 背包 + 9 快捷栏）。 */
    public static final int PLAYER_SLOT_COUNT = 36;
    /** 原版物品栏框相对面板左缘的 x。 */
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    /** 原版物品栏框相对面板上缘的 y。 */
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);
    /** 背包格相对物品栏框的起点 x。 */
    public static final int INV_COL_X = MachinePanelLayout.INV_COL_X;
    /** 背包第一行相对物品栏框的 y。 */
    public static final int INV_ROW_Y = MachinePanelLayout.INV_ROW_Y;
    /** 快捷栏行相对物品栏框的 y。 */
    public static final int INV_HOTBAR_Y = MachinePanelLayout.INV_HOTBAR_Y;

    /** 那个方块实体（客户端尚未同步时可能为 null）。 */
    private final FuelCellPlantBlockEntity be;
    /** 数据槽来源（服务端 BE；客户端 BE 缺失时为空壳）。 */
    private final ContainerData data;

    public FuelCellPlantMenu(int windowId, Inventory inventory, FuelCellPlantBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原（顺序必须与服务端写的一致：一个 BlockPos）。 */
    public FuelCellPlantMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof FuelCellPlantBlockEntity machine ? machine : null,
                null);
    }

    private FuelCellPlantMenu(int windowId, Inventory inventory, FuelCellPlantBlockEntity be,
                              Void unused) {
        super(ModFuelCellPlant.FUEL_CELL_PLANT_MENU.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(FuelCellPlantBlockEntity.DATA_COUNT);
        addPlayerSlots(inventory);
        addDataSlots(this.data);
    }

    private void addPlayerSlots(Inventory inventory) {
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inventory, 9 + row * 9 + col,
                        INV_X + INV_COL_X + col * 18,
                        INV_Y + INV_ROW_Y + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inventory, col,
                    INV_X + INV_COL_X + col * 18,
                    INV_Y + INV_HOTBAR_Y));
        }
    }

    // ── 数据槽只读窗口 ──────────────────────────────────────────────────────

    /** @return 面板对应的控制器坐标（客户端 BE 缺失 ⇒ {@code BlockPos.ZERO}） */
    public BlockPos getPos() {
        return this.be != null ? this.be.getBlockPos() : BlockPos.ZERO;
    }

    /** @return 状态序数（0..7 = UNFORMED / NO_H2 / NO_O2 / WATER_FULL / FE_FULL / NO_STRESS / RUNNING / FULL） */
    public int getStatusOrdinal() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_STATUS);
    }

    /** @return 0 待校验 / 1 已成型 / 2 未成型 */
    public int getStructureState() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_STRUCTURE);
    }

    /** @return 未成型时对不上的格数 */
    public int getMismatchCount() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_MISMATCH);
    }

    /** @return FE 缓冲存量 FE（0..128,000） */
    public int getFeBuffer() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_FE);
    }

    /** @return 当前功率 FE/t（0..16,384 = 有效 u × 16） */
    public int getPowerFePerTick() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_POWER);
    }

    /** @return 电堆单元 u（0..1,024；停堆态 0） */
    public int getUnitsPerTick() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_UNITS);
    }

    /** @return H₂ 罐存量 mB（0..32,000） */
    public int getH2Amount() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_H2);
    }

    /** @return O₂ 罐存量 mB（0..16,000） */
    public int getO2Amount() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_O2);
    }

    /** @return 副产水罐存量 mB（0..32,000） */
    public int getWaterAmount() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_WATER);
    }

    /** @return 应力 RPM（0..256） */
    public int getStressRpm() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_STRESS_RPM);
    }

    /** @return 应力 SU（0..128 = min(128, RPM // 2)） */
    public int getStressSu() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_STRESS_SU);
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(FuelCellPlantBlockEntity.DATA_MANUAL_RUN) != 0;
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

    /** 只读面板无机器槽：Shift 点击只在玩家背包（0..26）与快捷栏（27..35）之间搬运。 */
    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        if (index < 0 || index >= this.slots.size()) {
            return ItemStack.EMPTY;
        }
        Slot slot = this.slots.get(index);
        if (slot == null || !slot.hasItem()) {
            return ItemStack.EMPTY;
        }
        ItemStack stack = slot.getItem();
        ItemStack before = stack.copy();
        if (index < 27) {
            if (!moveItemStackTo(stack, 27, 36, false)) {
                return ItemStack.EMPTY;
            }
        } else if (!moveItemStackTo(stack, 0, 27, false)) {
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
