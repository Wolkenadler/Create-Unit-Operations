/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.MachiningBalance;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;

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
 * <b>车床 / 卧式铣床专用面板</b> —— {@code unit_operations:machining}（2026-12-28）。
 *
 * <p>与气体机面板（{@link GasMachineMenu}）共用同一个 {@link GasMachineBlockEntity} 的
 * {@code ContainerData}（只读，不 new 第二本账），但槽位 / 面板内容专为机加工：
 * <ul>
 *   <li>4 输入 + 4 输出 + <b>1 刀头槽</b>（{@link MachinePanelSlot.Role#TOOL}：车床只收车刀、
 *       铣床只收铣刀）；</li>
 *   <li>冷却液 / 水条（读 {@code DATA_IN_FLUID_AMOUNT / DATA_IN_FLUID_ID}）；</li>
 *   <li>转速 / 应力（{@code DATA_RPM}）与刀头剩余次数（{@code DATA_TOOL_USES}）；</li>
 *   <li>进度 / 电量 / 状态（含 {@code PAUSED_COOLANT / PAUSED_TOOL}）。</li>
 * </ul>
 * 屏幕见 {@code client/MachiningScreen}。
 */
public class MachiningMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 几何常量（菜单建槽与屏幕画槽井共用）。 */
    public static final int PANEL_W = 196;
    public static final int PANEL_H = 140;
    public static final int INPUT_X = 10;
    public static final int INPUT_Y = 26;
    public static final int INPUT_COUNT = GasMachineBalance.INPUT_ITEM_SLOTS;
    public static final int OUTPUT_X = 110;
    public static final int OUTPUT_Y = 26;
    public static final int OUTPUT_COUNT = GasMachineBalance.OUTPUT_ITEM_SLOTS;
    /** 刀头槽（中间：输入与输出槽之间）。 */
    public static final int TOOL_X = 88;
    public static final int TOOL_Y = 26;
    /** 机器槽位数：4 入 + 4 出 + 1 刀头。 */
    public static final int TOOL_SLOT = INPUT_COUNT + OUTPUT_COUNT;
    public static final int MACHINE_SLOTS = TOOL_SLOT + 1;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);

    /** 那个方块实体（客户端尚未同步时可能为 null）。 */
    private final GasMachineBlockEntity be;
    /** 数据槽来源（服务端 BE；客户端 BE 缺失时为空壳）。 */
    private final ContainerData data;

    public MachiningMenu(int windowId, Inventory inventory, GasMachineBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原（顺序必须与服务端写的一致）。 */
    public MachiningMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof GasMachineBlockEntity machine ? machine : null,
                null);
    }

    private MachiningMenu(int windowId, Inventory inventory, GasMachineBlockEntity be, Void unused) {
        super(ModMenus.MACHINING.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(GasMachineBlockEntity.DATA_COUNT);
        Container machine = be != null
                ? MachinePanelContainers.ofPair(be.inputHandler(), be.outputHandler(), be::setChanged)
                : new SimpleContainer(INPUT_COUNT + OUTPUT_COUNT);

        for (int i = 0; i < INPUT_COUNT; i++) {
            addSlot(new MachinePanelSlot(machine, i, MachinePanelSlot.Role.INPUT,
                    INPUT_X + i * 18, INPUT_Y));
        }
        for (int i = 0; i < OUTPUT_COUNT; i++) {
            addSlot(new MachinePanelSlot(machine, INPUT_COUNT + i, MachinePanelSlot.Role.OUTPUT,
                    OUTPUT_X + i * 18, OUTPUT_Y));
        }
        Container tool = be != null
                ? MachinePanelContainers.of(be.toolHandler(), be::setChanged)
                : new SimpleContainer(1);
        addSlot(new MachinePanelSlot(tool, 0, MachinePanelSlot.Role.TOOL, TOOL_X, TOOL_Y,
                be != null ? be::acceptsTool : stack -> false));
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

    /** @return 冷却液 / 水罐余量（mB）。 */
    public int getCoolantAmount() {
        return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_AMOUNT);
    }

    /** @return 冷却液 / 水罐流体编码（{@link MachinePanelFluid}）。 */
    public int getCoolantFluidCode() {
        return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_ID);
    }

    /** @return 应力端口转速（有符号 RPM 取整）。 */
    public int getRpm() {
        return this.data.get(GasMachineBlockEntity.DATA_RPM);
    }

    /** @return 刀头剩余加工次数（无刀头 0）。 */
    public int getToolUsesRemaining() {
        return this.data.get(GasMachineBlockEntity.DATA_TOOL_USES);
    }

    /** @return 罐里是不是水（低配替代）。 */
    public boolean isWaterCoolant() {
        return getCoolantFluidCode() == MachinePanelFluid.codeOf(MachiningBalance.WATER_FLUID_ID);
    }

    /** @return 罐里是不是正式冷却液。 */
    public boolean isRealCoolant() {
        return getCoolantFluidCode() == MachinePanelFluid.codeOf(MachiningBalance.COOLANT_FLUID_ID);
    }

    /** @return 机器 id（{@code lathe} / {@code machine_tool}；客户端 BE 缺失 ⇒ 空串）。 */
    public String getMachineId() {
        return this.be != null ? this.be.machineId() : "";
    }

    /** @return 是不是车床（否则按卧式铣床处理）。 */
    public boolean isLathe() {
        return GasMachineBalance.LATHE.equals(getMachineId());
    }

    /** @return 单只液体输入罐容量（mB）。 */
    public int getCoolantCapacity() {
        return GasMachineBalance.FLUID_TANK_CAPACITY;
    }

    /** @return 刀头耐久上限（{@link MachiningBalance#TOOL_DURABILITY}）。 */
    public int getToolMaxUses() {
        return MachiningBalance.TOOL_DURABILITY;
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(GasMachineBlockEntity.DATA_MANUAL_RUN) != 0;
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
        } else if (this.be != null && this.be.acceptsTool(stack)) {
            // 刀头优先进刀头槽，满了再退回输入槽
            if (!moveItemStackTo(stack, TOOL_SLOT, TOOL_SLOT + 1, false)
                    && !moveItemStackTo(stack, 0, INPUT_COUNT, false)) {
                return ItemStack.EMPTY;
            }
        } else if (!moveItemStackTo(stack, 0, INPUT_COUNT, false)) {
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
