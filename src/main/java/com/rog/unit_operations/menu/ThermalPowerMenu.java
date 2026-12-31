/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.block.ThermalPowerBalance;
import com.rog.unit_operations.blockentity.ThermalPowerBlockEntity;
import com.rog.unit_operations.bootstrap.ModThermalPower;

import net.minecraft.core.BlockPos;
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
 * <b>火力发电机组专用面板菜单</b> —— {@code unit_operations:thermal_power}。
 *
 * <p>机器槽只有 1 个物品燃料槽（0 号槽）；水罐 / 液体燃料罐 / 发电缓冲 / 当前 FE/t /
 * 燃烧进度 / 状态灯全部走 {@link ThermalPowerBlockEntity} 的 {@code ContainerData}
 * （12 个数据槽，见 {@code DATA_*}；2026-12-29 取消燃烧室拓建后去掉燃烧室数 / 并炉倍率两槽）。
 * 屏幕见 {@code client/ThermalPowerScreen}。
 *
 * <h2>🔴 几何常量（菜单建槽与屏幕画槽井共用同一组）</h2>
 * <pre>
 *   PANEL_W = 196, PANEL_H = 190            // 上方机器面板逻辑尺寸
 *   FUEL_X = 24, FUEL_Y = 44                // 燃料槽（1 格）在面板内的槽位左上角
 *   INV_X = 10 (= MachinePanelLayout.invX(196))
 *   INV_Y = 200 (= PANEL_H + GAP)
 *   玩家背包格：x = INV_X + 8 + col*18, y = INV_Y + 18 + row*18  (row 0..2)
 *   快捷栏格：  x = INV_X + 8 + col*18, y = INV_Y + 76
 *   整屏逻辑尺寸：196 × (200 + 96 = 296)
 * </pre>
 * 与 GasMachineMenu 同一套 {@link MachinePanelLayout} 口径（机器面板 + 10 px 缝 +
 * 176×96 原版物品栏框）。
 */
public class ThermalPowerMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 机器面板逻辑宽（px）。 */
    public static final int PANEL_W = 196;
    /** 机器面板逻辑高（px）。 */
    public static final int PANEL_H = 190;
    /** 燃料槽槽位 x（面板内左上角）。 */
    public static final int FUEL_X = 24;
    /** 燃料槽槽位 y（面板内左上角）。 */
    public static final int FUEL_Y = 44;
    /** 燃料槽数量（恒 1）。 */
    public static final int FUEL_SLOT_COUNT = 1;
    /** 机器槽总数（= FUEL_SLOT_COUNT）。 */
    public static final int MACHINE_SLOTS = FUEL_SLOT_COUNT;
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
    private final ThermalPowerBlockEntity be;
    /** 数据槽来源（服务端 BE；客户端 BE 缺失时为空壳）。 */
    private final ContainerData data;

    public ThermalPowerMenu(int windowId, Inventory inventory, ThermalPowerBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原（顺序必须与服务端写的一致：一个 BlockPos）。 */
    public ThermalPowerMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof ThermalPowerBlockEntity machine ? machine : null,
                null);
    }

    private ThermalPowerMenu(int windowId, Inventory inventory, ThermalPowerBlockEntity be,
                             Void unused) {
        super(ModThermalPower.THERMAL_POWER_MENU.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(ThermalPowerBlockEntity.DATA_COUNT);
        Container fuelContainer = be != null
                ? MachinePanelContainers.of(be.fuelHandler(), be::setChanged)
                : new SimpleContainer(FUEL_SLOT_COUNT);
        // 燃料槽只收可燃物（与 BE 的 fuelHandler.isItemValid 同一口径；GUI 放入也拦）。
        addSlot(new Slot(fuelContainer, 0, FUEL_X, FUEL_Y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return ThermalPowerBlockEntity.isFuelItem(stack);
            }
        });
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

    /** @return {@link ThermalPowerBalance.Status} 的序数（0..6） */
    public int getStatusOrdinal() {
        return this.data.get(ThermalPowerBlockEntity.DATA_STATUS);
    }

    /** @return 0 待校验 / 1 已成型 / 2 未成型 */
    public int getStructureState() {
        return this.data.get(ThermalPowerBlockEntity.DATA_STRUCTURE);
    }

    /** @return 未成型时对不上的格数 */
    public int getMismatchCount() {
        return this.data.get(ThermalPowerBlockEntity.DATA_MISMATCH);
    }

    /** @return 发电缓冲存量 FE */
    public int getEnergy() {
        return this.data.get(ThermalPowerBlockEntity.DATA_ENERGY);
    }

    /** @return 发电缓冲容量 FE（恒 128,000） */
    public int getEnergyCapacity() {
        return this.data.get(ThermalPowerBlockEntity.DATA_ENERGY_CAP);
    }

    /** @return 当前每刻输出功率 FE/t */
    public int getPower() {
        return this.data.get(ThermalPowerBlockEntity.DATA_POWER);
    }

    /** @return 本轮剩余燃烧刻数 */
    public int getBurnRemain() {
        return this.data.get(ThermalPowerBlockEntity.DATA_BURN_REMAIN);
    }

    /** @return 本轮总燃烧刻数 d */
    public int getBurnDuration() {
        return this.data.get(ThermalPowerBlockEntity.DATA_BURN_DURATION);
    }

    /** @return 本轮总电量 E（FE） */
    public int getBurnTotalFe() {
        return this.data.get(ThermalPowerBlockEntity.DATA_BURN_TOTAL_FE);
    }

    /** @return 蓄水罐存量 mB */
    public int getWaterAmount() {
        return this.data.get(ThermalPowerBlockEntity.DATA_WATER);
    }

    /** @return 液体燃料罐存量 mB */
    public int getFuelFluidAmount() {
        return this.data.get(ThermalPowerBlockEntity.DATA_FUEL_FLUID_AMOUNT);
    }

    /**
     * @return 液体燃料罐流体注册表 id（0 = 空；非空用
     *         {@code BuiltInRegistries.FLUID.byId(id)} 还原流体）
     */
    public int getFuelFluidId() {
        return this.data.get(ThermalPowerBlockEntity.DATA_FUEL_FLUID_ID);
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(ThermalPowerBlockEntity.DATA_MANUAL_RUN) != 0;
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
            // 燃料槽 → 玩家背包
            if (!moveItemStackTo(stack, playerStart, playerEnd, true)) {
                return ItemStack.EMPTY;
            }
        } else {
            // 玩家背包 → 燃料槽（只收可燃物；moveItemStackTo 走 Slot.mayPlace）
            if (!moveItemStackTo(stack, 0, FUEL_SLOT_COUNT, false)) {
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
