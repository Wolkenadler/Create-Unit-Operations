/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.block.EndgameMachineControl;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.ManualRunControl;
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
import net.neoforged.neoforge.items.IItemHandlerModifiable;

/**
 * <b>6 台终局奇观定制面板菜单</b> —— {@code unit_operations:endgame_machine}。
 *
 * <p>槽位井坐标按各机预览设计（{@link EndgameMachineLayout}）：每台 4 个输入槽 + 4 个输出槽
 * （BE 恒为 4 入 + 4 出）。设计稿槽井少于 4 口时，最后一口井绑成「合并视图」
 * （{@link SlotView}）覆盖剩余 BE 槽——不影响 BE 的 4×4 库存口径，也不让任何槽位失联；
 * 预览里 3×3 输入格（space compressor）只前 4 格是真槽，其余 5 格是装饰井。
 *
 * <p>数据槽沿用 {@link GasMachineBlockEntity} 的 {@code ContainerData}（25 槽）：
 * 进度 / 总刻 / 电量 / 状态 / 结构 / 气罐 / 液罐 / 转速，全部实时读。
 */
public class EndgameMachineMenu extends AbstractContainerMenu implements ManualRunMenu {

    public static final int WELL = 18;
    public static final int MACHINE_SLOT_COUNT = 8;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = EndgameMachineLayout.INV_X;
    public static final int INV_Y = EndgameMachineLayout.INV_Y;
    public static final int INV_COL_X = EndgameMachineLayout.INV_COL_X;
    public static final int INV_ROW_Y = EndgameMachineLayout.INV_ROW_Y;
    public static final int INV_HOTBAR_Y = EndgameMachineLayout.INV_HOTBAR_Y;

    private final GasMachineBlockEntity be;
    private final ContainerData data;
    private final String machineId;
    private final int inputWells;
    private final int outputWells;

    public EndgameMachineMenu(int windowId, Inventory inventory, GasMachineBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原（顺序必须与服务端写的一致：一个 BlockPos）。 */
    public EndgameMachineMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof GasMachineBlockEntity machine ? machine : null,
                null);
    }

    private EndgameMachineMenu(int windowId, Inventory inventory, GasMachineBlockEntity be,
                               Void unused) {
        super(ModMenus.ENDGAME_MACHINE.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(GasMachineBlockEntity.DATA_COUNT);
        this.machineId = be != null ? be.machineId() : "";
        EndgameMachineLayout.Spec spec = EndgameMachineLayout.of(this.machineId);
        if (spec == null || be == null) {
            // 兜底（正常路径不会走到）：4 入 + 4 出空槽
            this.inputWells = 4;
            this.outputWells = 4;
            for (int i = 0; i < 4; i++) {
                addSlot(new MachinePanelSlot(new SimpleContainer(1), 0, MachinePanelSlot.Role.INPUT,
                        7 + (i % 2) * 18 + 1, 30 + (i / 2) * 18 + 1));
            }
            for (int i = 0; i < 4; i++) {
                addSlot(new MachinePanelSlot(new SimpleContainer(1), 0, MachinePanelSlot.Role.OUTPUT,
                        47 + (i % 2) * 18 + 1, 30 + (i / 2) * 18 + 1));
            }
        } else {
            this.inputWells = spec.wells.inX.length;
            this.outputWells = spec.wells.outX.length;
            int inIdx = 0;
            for (int i = 0; i < this.inputWells; i++) {
                int span = Math.max(1, spec.wells.inSpan[i]);
                Container view = new SlotView(be.inputHandler(), inIdx, Math.min(4, inIdx + span),
                        be::setChanged);
                addSlot(new MachinePanelSlot(view, 0, MachinePanelSlot.Role.INPUT,
                        spec.wells.inX[i] + 1, spec.wells.inY[i] + 1));
                inIdx += span;
            }
            int outIdx = 0;
            for (int i = 0; i < this.outputWells; i++) {
                int span = Math.max(1, spec.wells.outSpan[i]);
                Container view = new SlotView(be.outputHandler(), outIdx, Math.min(4, outIdx + span),
                        be::setChanged);
                addSlot(new MachinePanelSlot(view, 0, MachinePanelSlot.Role.OUTPUT,
                        spec.wells.outX[i] + 1, spec.wells.outY[i] + 1));
                outIdx += span;
            }
        }
        addPlayerSlots(inventory);
        addDataSlots(this.data);
    }

    private void addPlayerSlots(Inventory inventory) {
        // 🔴 EndgameMachineLayout.INV_COL_X/ROW_Y/HOTBAR_Y (7/17/75) 是「槽井左上角」坐标；
        //    MachinePanelScreen 统一按 MachinePanelLayout 画物品栏（槽井在框内 7/17/75、物品槽
        //    在 8/18/76）。菜单 Slot 坐标必须落在槽井内 +1，否则物品画在槽井左上角、
        //    悬停 / 点击热区整体偏 1px（与机器槽井 spec.wells.inX + 1 同一口径）。
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inventory, 9 + row * 9 + col,
                        INV_X + INV_COL_X + 1 + col * 18,
                        INV_Y + INV_ROW_Y + 1 + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inventory, col,
                    INV_X + INV_COL_X + 1 + col * 18,
                    INV_Y + INV_HOTBAR_Y + 1));
        }
    }

    // ── 数据槽只读窗口 ──────────────────────────────────────────────────────

    public String getMachineId() {
        return this.machineId;
    }

    public int getInputWells() {
        return this.inputWells;
    }

    public int getOutputWells() {
        return this.outputWells;
    }

    public int getProgress() {
        return this.data.get(GasMachineBlockEntity.DATA_PROGRESS);
    }

    public int getProcessingTime() {
        return Math.max(1, this.data.get(GasMachineBlockEntity.DATA_PROCESSING_TIME));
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

    /** @return 应力端口转速（RPM，取整；DATA_RPM）。 */
    public int getRpm() {
        return this.data.get(GasMachineBlockEntity.DATA_RPM);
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

    public int getOutGasCapacity() {
        return GasMachineBalance.outputCapacityFor(this.machineId);
    }

    /** @return 第 {@code tank} 只进液罐（0/1）存量（mB） */
    public int getInputFluidAmount(int tank) {
        if (tank == 0) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_AMOUNT);
        }
        if (tank == 1) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_1_AMOUNT);
        }
        return 0;
    }

    /** @return 第 {@code tank} 只进液罐（0/1）流体编码 */
    public int getInputFluidId(int tank) {
        if (tank == 0) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_ID);
        }
        if (tank == 1) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_1_ID);
        }
        return 0;
    }

    public int getOutputFluidAmount(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_FLUID_BASE + tank * 2);
    }

    public int getOutputFluidId(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_FLUID_BASE + tank * 2 + 1);
    }

    // ── 终局面板控制状态（客户端读同步值 → 画 LED / 高亮 / 禁用态）──────────

    /** @return 是否处于手动暂停（终局奇观；= 手动运行开关关闭 / 默认待机）。 */
    public boolean isPaused() {
        return this.be != null && !isManualRunEnabled();
    }

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(GasMachineBlockEntity.DATA_MANUAL_RUN) != 0;
    }

    /** @return 当前选中的配方组（-1 = 自动匹配全部）。 */
    public int getSelectedGroup() {
        return this.be != null ? this.be.getSelectedGroup() : -1;
    }

    /** @return 本机配方组数量（面板档位按钮个数；非终局 ⇒ 0）。 */
    public int getGroupCount() {
        return EndgameMachineControl.groupCount(this.machineId);
    }

    /** @return 输出槽里是否还有成品（没有时「取出成品」按钮禁用）。 */
    public boolean hasAnyOutput() {
        int start = this.inputWells;
        int end = Math.min(this.slots.size(), start + this.outputWells);
        for (int i = start; i < end; i++) {
            if (this.slots.get(i).hasItem()) {
                return true;
            }
        }
        return false;
    }

    // ── 按钮协议（服务端校验入口）───────────────────────────────────────────

    /**
     * 终局面板按钮：id 语义见 {@link EndgameMachineControl}
     * （0 运行 / 1 暂停 / 2 复位 / 3 自动 / 4 上一档 / 5 下一档 / 6 取出成品 /
     * 10..18 直接选配方组）。服务端在本方法里复核 stillValid 与机器类别，
     * 越界 id 直接拒绝；具体动作由 BE 方法再次校验。
     */
    @Override
    public boolean clickMenuButton(Player player, int id) {
        if (this.be == null || !stillValid(player)
                || !EndgameMachineControl.isControllable(this.machineId)) {
            return false;
        }
        if (id == ManualRunControl.BTN_TOGGLE) {
            // 统一「开始 / 停止」toggle（2026-12-30）：与 PLAY(0) / PAUSE(1) 映射同一手动运行开关。
            return this.be.toggleManualRunEnabled();
        }
        if (id == EndgameMachineControl.BTN_RUN) {
            return this.be.setManualPaused(false);
        }
        if (id == EndgameMachineControl.BTN_PAUSE) {
            return this.be.setManualPaused(true);
        }
        if (id == EndgameMachineControl.BTN_RESET) {
            return this.be.resetEndgameBatch();
        }
        if (id == EndgameMachineControl.BTN_AUTO) {
            return this.be.toggleAutoSelection();
        }
        if (id == EndgameMachineControl.BTN_PREV) {
            return this.be.cycleRecipeGroup(-1);
        }
        if (id == EndgameMachineControl.BTN_NEXT) {
            return this.be.cycleRecipeGroup(1);
        }
        if (id == EndgameMachineControl.BTN_EXTRACT) {
            return this.be.extractOutputsToPlayer(player);
        }
        if (id >= EndgameMachineControl.BTN_SELECT_BASE
                && id < EndgameMachineControl.BTN_SELECT_BASE
                        + EndgameMachineControl.SELECT_LIMIT) {
            return this.be.selectRecipeGroup(id - EndgameMachineControl.BTN_SELECT_BASE);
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
        if (index < 0 || index >= this.slots.size()) {
            return ItemStack.EMPTY;
        }
        Slot slot = this.slots.get(index);
        if (slot == null || !slot.hasItem()) {
            return ItemStack.EMPTY;
        }
        ItemStack stack = slot.getItem();
        ItemStack before = stack.copy();
        int playerStart = this.slots.size() - PLAYER_SLOT_COUNT;
        int playerEnd = this.slots.size();
        if (index < playerStart) {
            if (!moveItemStackTo(stack, playerStart, playerEnd, true)) {
                return ItemStack.EMPTY;
            }
        } else {
            // 玩家背包 → 输入槽井（输出槽 mayPlace 恒 false，自动跳过）
            if (!moveItemStackTo(stack, 0, this.inputWells, false)) {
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
     * <b>把 BE 的连续库存槽合并成 1 个菜单槽</b>（列表设计稿槽井少于 4 口时用）。
     *
     * <p>读取：同种物品合并计数（封顶单槽堆叠上限）；取出：按索引顺序依次扣减。
     * <p>🔴 写入 / 变更走「按当前显示栈与底层实际存量的差值增量同步」：
     * 原版 {@code AbstractContainerMenu.moveItemStackTo} 会<b>就地改</b> {@code getItem()}
     * 返回的栈再调 {@code setChanged()}，而 {@code getItem()} 给的是副本 ⇒ 旧实现只
     * {@code onChanged.run()} 而不写回，会出现「叠进合并槽的物品凭空消失」；合出（shift 点出）
     * 时旧实现 {@code setItem(EMPTY)} 清空整段，又会把显示上限（64）之外的余量一起吞掉。
     * 现在：{@link #setChanged()} 按差量扣 / 补；{@link #setItem} 只替换被显示的那一份，
     * 不碰同段里其它物品；普通单槽（start..start+1）行为与直接视图一致。
     */
    private static final class SlotView implements Container {

        private final IItemHandlerModifiable handler;
        private final int start;
        private final int end;
        private final Runnable onChanged;
        /** 上次 {@link #getItem(int)} 交出去的栈，以及它的只读快照（差分基准）。 */
        private ItemStack lastReturned = ItemStack.EMPTY;
        private ItemStack lastExposed = ItemStack.EMPTY;

        SlotView(IItemHandlerModifiable handler, int start, int end, Runnable onChanged) {
            this.handler = handler;
            this.start = Math.max(0, start);
            this.end = Math.max(this.start + 1, end);
            this.onChanged = onChanged == null ? () -> { } : onChanged;
        }

        private int hi() {
            return Math.min(this.end, this.handler.getSlots());
        }

        @Override
        public int getContainerSize() {
            return 1;
        }

        @Override
        public boolean isEmpty() {
            for (int i = this.start; i < hi(); i++) {
                if (!this.handler.getStackInSlot(i).isEmpty()) {
                    return false;
                }
            }
            return true;
        }

        /** 合并段首种物品的聚合栈（封顶单槽堆叠上限；空段 ⇒ EMPTY）。 */
        private ItemStack aggregate() {
            ItemStack proto = ItemStack.EMPTY;
            int total = 0;
            for (int i = this.start; i < hi(); i++) {
                ItemStack s = this.handler.getStackInSlot(i);
                if (s.isEmpty()) {
                    continue;
                }
                if (proto.isEmpty()) {
                    proto = s.copy();
                    total = s.getCount();
                } else if (ItemStack.isSameItemSameComponents(proto, s)) {
                    total += s.getCount();
                }
            }
            if (proto.isEmpty()) {
                return ItemStack.EMPTY;
            }
            proto.setCount(Math.min(total, proto.getMaxStackSize()));
            return proto;
        }

        private int totalOf(ItemStack type) {
            int total = 0;
            for (int i = this.start; i < hi(); i++) {
                ItemStack s = this.handler.getStackInSlot(i);
                if (!s.isEmpty() && ItemStack.isSameItemSameComponents(s, type)) {
                    total += s.getCount();
                }
            }
            return total;
        }

        private int extractType(ItemStack type, int amount) {
            int left = Math.max(0, amount);
            int done = 0;
            for (int i = this.start; i < hi() && left > 0; i++) {
                ItemStack s = this.handler.getStackInSlot(i);
                if (s.isEmpty() || !ItemStack.isSameItemSameComponents(s, type)) {
                    continue;
                }
                ItemStack ext = this.handler.extractItem(i, left, false);
                done += ext.getCount();
                left -= ext.getCount();
            }
            return done;
        }

        private int insertType(ItemStack type, int amount) {
            int left = Math.max(0, amount);
            int done = 0;
            for (int i = this.start; i < hi() && left > 0; i++) {
                ItemStack s = this.handler.getStackInSlot(i);
                if (!s.isEmpty() && !ItemStack.isSameItemSameComponents(s, type)) {
                    continue;
                }
                ItemStack rem = this.handler.insertItem(i, type.copyWithCount(left), false);
                done += left - rem.getCount();
                left = rem.getCount();
            }
            return done;
        }

        /** 把「显示栈从 prev 变成 next」翻译成对底层连续槽的增量写。 */
        private void applyChange(ItemStack prev, ItemStack next) {
            ItemStack p = prev == null ? ItemStack.EMPTY : prev;
            ItemStack d = next == null ? ItemStack.EMPTY : next;
            if (!d.isEmpty() && !p.isEmpty() && ItemStack.isSameItemSameComponents(p, d)) {
                int delta = d.getCount() - p.getCount();
                if (delta > 0) {
                    insertType(d, delta);
                } else if (delta < 0) {
                    extractType(d, -delta);
                }
            } else if (!d.isEmpty()) {
                if (!p.isEmpty()) {
                    extractType(p, p.getCount());
                }
                int delta = d.getCount() - totalOf(d);
                if (delta > 0) {
                    insertType(d, delta);
                } else if (delta < 0) {
                    extractType(d, -delta);
                }
            } else if (!p.isEmpty()) {
                extractType(p, p.getCount());
            }
        }

        private void syncFromHandler() {
            ItemStack agg = aggregate();
            this.lastExposed = agg;
            this.lastReturned = agg.copy();
        }

        @Override
        public ItemStack getItem(int slot) {
            ItemStack agg = aggregate();
            this.lastExposed = agg.copy();
            this.lastReturned = agg;
            return agg;
        }

        @Override
        public ItemStack removeItem(int slot, int amount) {
            if (amount <= 0) {
                return ItemStack.EMPTY;
            }
            ItemStack agg = aggregate();
            if (agg.isEmpty()) {
                syncFromHandler();
                return ItemStack.EMPTY;
            }
            int got = extractType(agg, Math.min(amount, agg.getCount()));
            ItemStack out = got > 0 ? agg.copyWithCount(got) : ItemStack.EMPTY;
            syncFromHandler();
            if (got > 0) {
                this.onChanged.run();
            }
            return out;
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            ItemStack cur = aggregate();
            if (cur.isEmpty()) {
                syncFromHandler();
                return ItemStack.EMPTY;
            }
            int got = extractType(cur, cur.getCount());
            syncFromHandler();
            return got > 0 ? cur.copyWithCount(got) : ItemStack.EMPTY;
        }

        @Override
        public void setItem(int slot, ItemStack stack) {
            applyChange(this.lastExposed, stack == null ? ItemStack.EMPTY : stack);
            syncFromHandler();
            this.onChanged.run();
        }

        @Override
        public void setChanged() {
            applyChange(this.lastExposed, this.lastReturned);
            syncFromHandler();
            this.onChanged.run();
        }

        @Override
        public boolean stillValid(Player player) {
            return true;
        }

        @Override
        public void clearContent() {
            for (int i = this.start; i < hi(); i++) {
                this.handler.setStackInSlot(i, ItemStack.EMPTY);
            }
            syncFromHandler();
            this.onChanged.run();
        }
    }
}
