/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;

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
 * <b>电解池终端面板</b> —— {@code unit_operations:electrolysis_pool}。
 *
 * <p>18 输入（6×3）+ 9 输出（3×3）+ 阳极 / 阴极 2 个电极槽；
 * 电解液（2×4000）/ 副产（4000）/ 积气（4000）/ 电量（20000 FE）/ 进度 / 状态
 * 走 BE 的 {@code ContainerData}（14 槽）。
 */
public class ElectrolysisPoolMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 几何常量（菜单建槽与屏幕画槽井共用）。 */
    public static final int PANEL_W = 240;
    public static final int PANEL_H = 164;
    public static final int INPUT_X = 10;
    public static final int INPUT_Y = 18;
    public static final int INPUT_COLS = 6;
    public static final int INPUT_ROWS = 3;
    public static final int OUTPUT_X = 150;
    public static final int OUTPUT_Y = 18;
    public static final int OUTPUT_COLS = 3;
    public static final int OUTPUT_ROWS = 3;
    public static final int ANODE_X = 10;
    public static final int ANODE_Y = 78;
    public static final int CATHODE_X = 96;
    public static final int CATHODE_Y = 78;
    public static final int INPUT_COUNT = 18;
    public static final int OUTPUT_COUNT = 9;
    /** 菜单槽下标：18 输入 + 9 输出 + 1 阳极 + 1 阴极。 */
    public static final int ANODE_SLOT = INPUT_COUNT + OUTPUT_COUNT;
    public static final int CATHODE_SLOT = ANODE_SLOT + 1;
    public static final int MACHINE_SLOTS = CATHODE_SLOT + 1;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);

    private final ElectrolysisCellBlockEntity be;
    private final ContainerData data;

    public ElectrolysisPoolMenu(int windowId, Inventory inventory, ElectrolysisCellBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原。 */
    public ElectrolysisPoolMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof ElectrolysisCellBlockEntity cell ? cell : null,
                null);
    }

    private ElectrolysisPoolMenu(int windowId, Inventory inventory, ElectrolysisCellBlockEntity be,
                                 Void unused) {
        super(ModMenus.ELECTROLYSIS_POOL.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(ElectrolysisCellBlockEntity.DATA_COUNT);
        Container input = be != null
                ? MachinePanelContainers.of(be.getInputInventory(), be::setChanged)
                : new SimpleContainer(INPUT_COUNT);
        Container output = be != null
                ? MachinePanelContainers.of(be.getOutputInventory(), be::setChanged)
                : new SimpleContainer(OUTPUT_COUNT);
        Container anode = be != null ? new ElectrodeContainer(be, true) : new SimpleContainer(1);
        Container cathode = be != null ? new ElectrodeContainer(be, false) : new SimpleContainer(1);

        for (int row = 0; row < INPUT_ROWS; row++) {
            for (int col = 0; col < INPUT_COLS; col++) {
                int idx = row * INPUT_COLS + col;
                addSlot(new MachinePanelSlot(input, idx, MachinePanelSlot.Role.INPUT,
                        INPUT_X + col * 18, INPUT_Y + row * 18));
            }
        }
        for (int row = 0; row < OUTPUT_ROWS; row++) {
            for (int col = 0; col < OUTPUT_COLS; col++) {
                int idx = row * OUTPUT_COLS + col;
                addSlot(new MachinePanelSlot(output, idx, MachinePanelSlot.Role.OUTPUT,
                        OUTPUT_X + col * 18, OUTPUT_Y + row * 18));
            }
        }
        addSlot(new MachinePanelSlot(anode, 0, MachinePanelSlot.Role.ANODE, ANODE_X, ANODE_Y));
        addSlot(new MachinePanelSlot(cathode, 0, MachinePanelSlot.Role.CATHODE,
                CATHODE_X, CATHODE_Y));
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
        return this.data.get(ElectrolysisCellBlockEntity.DATA_PROGRESS);
    }

    public int getProcessingTime() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_PROCESSING_TIME);
    }

    public int getEnergy() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_ENERGY);
    }

    /** @return 0 核对中 / 1 未成型 / 2 电解中 / 3 缺电 / 4 待料 / 5 待机 */
    public int getStatusCode() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_STATUS);
    }

    public int getStructureState() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_STRUCTURE);
    }

    public int getMismatchCount() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_MISMATCH);
    }

    public int getElectrolyteAmount(int tank) {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_ELECTROLYTE0_AMOUNT + tank * 2);
    }

    public int getElectrolyteId(int tank) {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_ELECTROLYTE0_ID + tank * 2);
    }

    public int getByproductAmount() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_BYPRODUCT_AMOUNT);
    }

    public int getByproductId() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_BYPRODUCT_ID);
    }

    public int getGasAmount() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_GAS_AMOUNT);
    }

    public int getGasId() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_GAS_ID);
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(ElectrolysisCellBlockEntity.DATA_MANUAL_RUN) != 0;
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
            boolean moved = false;
            if (ElectrolysisCellBlockEntity.isAnodeItem(stack)) {
                moved = moveItemStackTo(stack, ANODE_SLOT, ANODE_SLOT + 1, false);
            }
            if (!moved && ElectrolysisCellBlockEntity.isCathodeItem(stack)) {
                moved = moveItemStackTo(stack, CATHODE_SLOT, CATHODE_SLOT + 1, false);
            }
            if (!moved) {
                moved = moveItemStackTo(stack, 0, INPUT_COUNT, false);
            }
            if (!moved) {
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
     * 阳极 / 阴极槽的 {@code Container} 适配器：读写直通
     * {@link ElectrolysisCellBlockEntity#getAnodeStack()} / {@code setElectrodeSlot}。
     */
    private static final class ElectrodeContainer implements Container {

        private final ElectrolysisCellBlockEntity be;
        private final boolean anode;

        ElectrodeContainer(ElectrolysisCellBlockEntity be, boolean anode) {
            this.be = be;
            this.anode = anode;
        }

        private ItemStack current() {
            return this.anode ? this.be.getAnodeStack() : this.be.getCathodeStack();
        }

        @Override
        public int getContainerSize() {
            return 1;
        }

        @Override
        public boolean isEmpty() {
            return current().isEmpty();
        }

        @Override
        public ItemStack getItem(int slot) {
            return current();
        }

        @Override
        public ItemStack removeItem(int slot, int amount) {
            ItemStack cur = current();
            if (cur.isEmpty() || amount <= 0) {
                return ItemStack.EMPTY;
            }
            int take = Math.min(amount, cur.getCount());
            ItemStack taken = cur.copyWithCount(take);
            ItemStack left = cur.getCount() <= take ? ItemStack.EMPTY
                    : cur.copyWithCount(cur.getCount() - take);
            this.be.setElectrodeSlot(this.anode, left);
            return taken;
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            ItemStack cur = current();
            if (cur.isEmpty()) {
                return ItemStack.EMPTY;
            }
            this.be.setElectrodeSlot(this.anode, ItemStack.EMPTY);
            return cur;
        }

        @Override
        public void setItem(int slot, ItemStack stack) {
            this.be.setElectrodeSlot(this.anode, stack);
        }

        @Override
        public void setChanged() {
            this.be.setChanged();
        }

        @Override
        public boolean stillValid(Player player) {
            return true;
        }

        @Override
        public void clearContent() {
            this.be.setElectrodeSlot(this.anode, ItemStack.EMPTY);
        }
    }
}
