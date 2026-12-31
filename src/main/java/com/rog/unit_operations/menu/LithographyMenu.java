/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.block.LithographyProcess;
import com.rog.unit_operations.blockentity.LithographyControllerBlockEntity;
import com.rog.unit_operations.bootstrap.ModLithoItems;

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
 * <b>光刻机曝光面板</b> —— 与 {@link MachineMenu} 同属机器面板口径的第三块面板。
 *
 * <h2>🔴 几何口径（2026-12-30 新界面；与 {@code client/LithographyScreen} 共用）</h2>
 * <pre>
 *   PANEL_W = 208, PANEL_H = 190            // 上方机器面板逻辑尺寸
 *   掩模版槽 (95,55) · 涂胶晶圆槽 (95,120) · 产物槽 (159,92)
 *   INV_X = 16 (= MachinePanelLayout.invX(208)), INV_Y = 200 (= PANEL_H + 10)
 *   背包格：x = INV_X + 8 + col*18, y = INV_Y + 18 + row*18  (row 0..2)
 *   快捷栏：x = INV_X + 8 + col*18, y = INV_Y + 76
 *   整屏逻辑尺寸：208 × 296
 * </pre>
 * 与 {@link ThermalPowerMenu} 同一套 {@link MachinePanelLayout} 口径：机器面板 +
 * 10 px 缝 + 176×96 原版物品栏框。缩放 / 槽位命中 / tooltip 由 {@code MachinePanelScreen} 统一处理。
 *
 * <h2>🔴 数据全走数据槽 + 原版槽同步，屏幕不碰方块实体</h2>
 * 屏幕只从本类那几个 {@code get*} 只读窗口取数。
 */
public class LithographyMenu extends AbstractContainerMenu implements ManualRunMenu {

    // ── 槽位坐标（面板相对；屏幕那一侧引用同一组常量）────────────────────

    /** 机器面板逻辑宽。 */
    public static final int PANEL_W = 208;
    /** 机器面板逻辑高。 */
    public static final int PANEL_H = 190;
    /** 掩模版槽 x。 */
    public static final int SLOT_RETICLE_X = 95;
    /** 掩模版槽 y。 */
    public static final int SLOT_RETICLE_Y = 55;
    /** 涂胶晶圆槽 x。 */
    public static final int SLOT_WAFER_X = 95;
    /** 涂胶晶圆槽 y。 */
    public static final int SLOT_WAFER_Y = 120;
    /** 产物槽 x。 */
    public static final int SLOT_OUTPUT_X = 159;
    /** 产物槽 y。 */
    public static final int SLOT_OUTPUT_Y = 92;

    /** 原版物品栏框相对面板左缘的 x。 */
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    /** 原版物品栏框相对面板上缘的 y。 */
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);
    /** 玩家背包列在物品栏框内的起点 x。 */
    public static final int INV_COL_X = MachinePanelLayout.INV_COL_X;
    /** 玩家背包第一行在物品栏框内的 y。 */
    public static final int INV_ROW_Y = MachinePanelLayout.INV_ROW_Y;
    /** 快捷栏行在物品栏框内的 y。 */
    public static final int INV_HOTBAR_Y = MachinePanelLayout.INV_HOTBAR_Y;

    /** 机器槽起点（= 0）。 */
    public static final int MACHINE_START = 0;
    /** 玩家背包起点（机器槽之后）。 */
    public static final int INV_START = LithographyControllerBlockEntity.SLOT_COUNT;
    /** 快捷栏起点。 */
    public static final int HOTBAR_START = INV_START + 27;
    /** 玩家槽位总数（27 + 9）。 */
    public static final int PLAYER_SLOT_COUNT = 36;

    /** 槽的种类 —— 只用来决定 {@link LithographySlot#mayPlace}。 */
    private enum Kind {
        RETICLE, WAFER, OUTPUT
    }

    /** 那个方块实体（可能为 null，只在客户端、且 BE 还没同步过来时）。 */
    private final LithographyControllerBlockEntity be;

    /** 数据槽的来源（服务端是 BE 自己，客户端是一个壳）。 */
    private final ContainerData data;

    /**
     * <b>服务端构造</b>：从方块实体造一个菜单。
     *
     * @param windowId  容器窗口号
     * @param inventory 玩家的背包
     * @param be        那台机器（非 null）
     */
    public LithographyMenu(int windowId, Inventory inventory, LithographyControllerBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /**
     * <b>客户端构造</b>：只从一个 {@code BlockPos} 复原。
     *
     * <p>🔴 读的顺序必须与服务端写的顺序逐字一致（见 {@code ModMenus#openLithography}）。
     */
    public LithographyMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof LithographyControllerBlockEntity controller ? controller : null,
                null);
    }

    private LithographyMenu(int windowId, Inventory inventory,
                            LithographyControllerBlockEntity be, Void unused) {
        super(ModMenus.LITHOGRAPHY.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(LithographyControllerBlockEntity.DATA_COUNT);

        Container container = be != null ? new LithographyContainer(be)
                : new SimpleContainer(LithographyControllerBlockEntity.SLOT_COUNT);

        addSlot(new LithographySlot(container, LithographyControllerBlockEntity.SLOT_RETICLE,
                Kind.RETICLE, SLOT_RETICLE_X, SLOT_RETICLE_Y));
        addSlot(new LithographySlot(container, LithographyControllerBlockEntity.SLOT_WAFER,
                Kind.WAFER, SLOT_WAFER_X, SLOT_WAFER_Y));
        addSlot(new LithographySlot(container, LithographyControllerBlockEntity.SLOT_OUTPUT,
                Kind.OUTPUT, SLOT_OUTPUT_X, SLOT_OUTPUT_Y));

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

        addDataSlots(this.data);
    }

    // ── 数据槽的只读窗口（屏幕只许从这里读）──────────────────────────────

    /** @return 这一片曝光了几刻。 */
    public int getProgress() {
        return this.data.get(LithographyControllerBlockEntity.DATA_PROGRESS);
    }

    /** @return 一片要跑几刻（分母）。 */
    public int getRequiredTicks() {
        return this.data.get(LithographyControllerBlockEntity.DATA_REQUIRED);
    }

    /** @return 蓄电罐现有 FE。 */
    public int getEnergy() {
        return this.data.get(LithographyControllerBlockEntity.DATA_ENERGY);
    }

    /** @return 蓄电罐容量 FE。 */
    public int getEnergyMax() {
        return this.data.get(LithographyControllerBlockEntity.DATA_ENERGY_MAX);
    }

    /** @return 整台成型了吗。 */
    public boolean isFormed() {
        return (this.data.get(LithographyControllerBlockEntity.DATA_FLAGS)
                & LithographyControllerBlockEntity.FLAG_FORMED) != 0;
    }

    /**
     * @return 掩模版槽那一档的微米数；没插掩模版 = 0
     *         （{@link LithographyProcess#NO_TIER} 在 BE 侧已被折成 0，见 {@code get(DATA_PROCESS_MICRON)}）。
     */
    public int getProcessMicron() {
        return this.data.get(LithographyControllerBlockEntity.DATA_PROCESS_MICRON);
    }

    // ── 槽内物品只读窗口（原版槽同步；屏幕画状态 / 产物名用）─────────────────

    /** @return 掩模版槽当前物品（空槽 = {@code ItemStack.EMPTY}）。 */
    public ItemStack getReticleStack() {
        return this.slots.get(LithographyControllerBlockEntity.SLOT_RETICLE).getItem();
    }

    /** @return 涂胶晶圆槽当前物品。 */
    public ItemStack getWaferStack() {
        return this.slots.get(LithographyControllerBlockEntity.SLOT_WAFER).getItem();
    }

    /** @return 产物槽当前物品。 */
    public ItemStack getOutputStack() {
        return this.slots.get(LithographyControllerBlockEntity.SLOT_OUTPUT).getItem();
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(LithographyControllerBlockEntity.DATA_MANUAL_RUN) != 0;
    }

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (buttonId == com.rog.unit_operations.block.ManualRunControl.BTN_TOGGLE) {
            return this.be != null && stillValid(player) && this.be.toggleManualRunEnabled();
        }
        return false;
    }

    // ── 原版要求的两条 ──────────────────────────────────────────────────

    /** @return 界面还该不该开着（判据转发给 BE）。 */
    @Override
    public boolean stillValid(Player player) {
        return this.be != null && this.be.stillValid(player);
    }

    /**
     * <b>Shift + 点击的搬运规则</b>。
     * <p>① 点机器槽 ⇒ 搬进玩家背包；② 点玩家背包 ⇒ 按物品猜它该进哪一格
     * （掩模版 → 掩模版槽；涂胶晶圆 → 晶圆槽；其余不动）。
     * 🔴 猜错了不要紧：每次搬运都过 {@code Slot#mayPlace}。
     */
    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        Slot slot = this.slots.get(index);
        if (slot == null || !slot.hasItem()) {
            return ItemStack.EMPTY;
        }
        ItemStack stack = slot.getItem();
        ItemStack before = stack.copy();

        int machineEnd = LithographyControllerBlockEntity.SLOT_COUNT;
        int playerEnd = INV_START + PLAYER_SLOT_COUNT;
        if (index < machineEnd) {
            if (!moveItemStackTo(stack, INV_START, playerEnd, true)) {
                return ItemStack.EMPTY;
            }
        } else {
            int target = ModLithoItems.isReticle(stack)
                    ? LithographyControllerBlockEntity.SLOT_RETICLE
                    : ModLithoItems.isCoatedWafer(stack)
                            ? LithographyControllerBlockEntity.SLOT_WAFER
                            : -1;
            if (target < 0 || !moveItemStackTo(stack, target, target + 1, false)) {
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

    /**
     * <b>方块实体 ↔ {@code Container} 的最小适配器</b> —— 只为 {@link Slot} 而存在。
     *
     * <p>🔴 不让方块实体自己实现 {@code Container}：那会打开一条谁都没要的自动化入口
     * （漏斗的判据就是 {@code instanceof Container}），而那条路完全不经过
     * {@code Slot#mayPlace}（与 {@code MachineMenu.MachineContainer} 同一理由）。
     */
    private static final class LithographyContainer implements Container {

        private final LithographyControllerBlockEntity be;

        LithographyContainer(LithographyControllerBlockEntity be) {
            this.be = be;
        }

        @Override
        public int getContainerSize() {
            return LithographyControllerBlockEntity.SLOT_COUNT;
        }

        @Override
        public boolean isEmpty() {
            return this.be.isMachineEmpty();
        }

        @Override
        public ItemStack getItem(int slot) {
            return this.be.getItem(slot);
        }

        @Override
        public ItemStack removeItem(int slot, int amount) {
            return this.be.removeItem(slot, amount);
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            return this.be.removeItemNoUpdate(slot);
        }

        @Override
        public void setItem(int slot, ItemStack stack) {
            this.be.setItem(slot, stack);
        }

        @Override
        public void setChanged() {
            this.be.setChanged();
        }

        @Override
        public boolean stillValid(Player player) {
            return this.be.stillValid(player);
        }

        @Override
        public void clearContent() {
            this.be.clearMachineContent();
        }
    }

    /**
     * <b>机器的三格</b> —— 在普通 {@link Slot} 上只加 {@link #mayPlace}。
     * <p>🔴 产物格「谁都不许放」；掩模版格只收掩模版；晶圆格只收涂胶晶圆。
     */
    private static final class LithographySlot extends Slot {

        private final Kind kind;

        LithographySlot(Container container, int index, Kind kind, int x, int y) {
            super(container, index, x, y);
            this.kind = kind;
        }

        @Override
        public boolean mayPlace(ItemStack stack) {
            if (stack.isEmpty()) {
                return true;
            }
            switch (this.kind) {
                case RETICLE:
                    return ModLithoItems.isReticle(stack);
                case WAFER:
                    return ModLithoItems.isCoatedWafer(stack);
                case OUTPUT:
                default:
                    return false;
            }
        }
    }
}
