/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.block.StationBalance;
import com.rog.unit_operations.block.StationKind;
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
 * <b>通用工位面板</b> —— 19 个工位共用（{@code unit_operations:process_station}）。
 *
 * <h2>🔴 一套面板服务 19 个工位</h2>
 * 布局固定：6 输入 + 2 输出；EBEAM 额外一个芯片槽 + 4 个档位按钮。
 * 「是不是 EBEAM」由 {@link #isEbeam()} 决定，而它读 BE 的
 * {@link ProcessStationBlockEntity#stationKind()} ⇒ 不需要两个 MenuType。
 *
 * <h2>🔴 数据全走数据槽，屏幕不碰方块实体的字段</h2>
 * 进度 / 电量 / 罐量 / 选中档位 / 芯片档位都从 {@link ContainerData} 读；
 * 芯片那件物品本身走菜单的 {@code Slot}。
 *
 * <h2>🔴 两个按钮号是网络协议的一部分</h2>
 * <ul>
 *   <li>{@link #BUTTON_TAKE_OUTPUT} = 取出全部产物；</li>
 *   <li>{@link #BUTTON_TIER_BASE} + 0..3 = 选择 EBEAM 档位。</li>
 * </ul>
 */
public class ProcessStationMenu extends AbstractContainerMenu implements ManualRunMenu {

    // ── 槽位坐标（面板相对；屏幕那一侧引用同一组常量）────────────────────
    // 🔴 2026-12-26 定制化 GUI：独立双框（机器面板 176/200/208 × 134 + 缝 10 + 物品栏 176×96）。
    //    几何唯一真值点在 StationGuiLayout，菜单与屏幕共用。
    public static final int INPUT_X = StationGuiLayout.INPUT_X;
    public static final int INPUT_Y = StationGuiLayout.INPUT_Y;
    public static final int INPUT_COLS = StationGuiLayout.INPUT_COLS;
    public static final int INPUT_ROWS = StationGuiLayout.INPUT_ROWS;
    public static final int OUTPUT_X = StationGuiLayout.OUTPUT_X;
    public static final int OUTPUT_Y = StationGuiLayout.OUTPUT_Y;
    public static final int CHIP_X = StationGuiLayout.CHIP_X;
    public static final int CHIP_Y = StationGuiLayout.CHIP_Y;

    /** 背包第一行槽位 y（面板相对；物品栏原点 144 已计入）。 */
    public static final int INV_ROW_Y = StationGuiLayout.INV_ROW_Y;
    /** 背包 / 快捷栏槽位在物品栏面板内的 x（还要加 StationGuiLayout.inventoryX(kind)）。 */
    public static final int INV_COL_X = StationGuiLayout.INV_COL_X;
    public static final int HOTBAR_Y = StationGuiLayout.HOTBAR_Y;

    /** 机器槽数量（输入 6 + 输出 2 + 可选芯片 1）。 */
    public static final int INPUT_START = 0;
    public static final int OUTPUT_START = StationBalance.INPUT_SLOTS;
    public static final int CHIP_SLOT = StationBalance.INPUT_SLOTS + StationBalance.OUTPUT_SLOTS;
    public static final int PLAYER_SLOT_COUNT = 36;

    /** 「取出全部产物」按钮。 */
    public static final int BUTTON_TAKE_OUTPUT = 0;
    /** 档位按钮起点（0..3 加在它上面）。 */
    public static final int BUTTON_TIER_BASE = 10;

    /** 槽的种类 —— 只用来决定 {@link StationSlot#mayPlace}。 */
    private enum Kind {
        INPUT, OUTPUT, CHIP
    }

    /** 那个方块实体（客户端 BE 尚未同步时会短暂为 null）。 */
    private final ProcessStationBlockEntity be;

    /** 数据槽的来源（服务端是 BE 自己，客户端是一个壳）。 */
    private final ContainerData data;

    /** 本菜单是不是电子束直写站。 */
    private final boolean ebeam;

    /** 这台工位的种类（客户端按方块状态复原；BE 尚未同步时可能为 null）。 */
    private final StationKind stationKind;

    /**
     * <b>服务端构造</b>。
     *
     * @param windowId  容器窗口号
     * @param inventory 玩家背包
     * @param be        那台工位（非 null）
     */
    public ProcessStationMenu(int windowId, Inventory inventory, ProcessStationBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /**
     * <b>客户端构造</b>：只从一个 {@code BlockPos} 复原。
     *
     * <p>🔴 读的顺序必须与服务端写的顺序逐字一致（见 {@code ModMenus#openProcessStation}）。
     *
     * @param windowId  容器窗口号
     * @param inventory 玩家背包
     * @param buf       服务端写过来的那一段（只有一个 BlockPos）
     */
    public ProcessStationMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof ProcessStationBlockEntity station ? station : null,
                null);
    }

    private ProcessStationMenu(int windowId, Inventory inventory,
                               ProcessStationBlockEntity be, Void unused) {
        super(ModMenus.PROCESS_STATION.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(ProcessStationBlockEntity.DATA_COUNT);
        this.ebeam = be != null && be.stationKind() == StationKind.EBEAM;
        this.stationKind = be != null ? be.stationKind() : null;

        int machineSize = StationBalance.INPUT_SLOTS + StationBalance.OUTPUT_SLOTS + (this.ebeam ? 1 : 0);
        Container container = be != null ? new StationContainer(be, this.ebeam) : new SimpleContainer(machineSize);

        // ── 输入 3×2 ────────────────────────────────────────────────────
        for (int row = 0; row < INPUT_ROWS; row++) {
            for (int col = 0; col < INPUT_COLS; col++) {
                int index = INPUT_START + row * INPUT_COLS + col;
                addSlot(new StationSlot(container, index, Kind.INPUT,
                        INPUT_X + col * 18, INPUT_Y + row * 18));
            }
        }
        // ── 输出 1×2 ────────────────────────────────────────────────────
        for (int i = 0; i < StationBalance.OUTPUT_SLOTS; i++) {
            addSlot(new StationSlot(container, OUTPUT_START + i, Kind.OUTPUT,
                    OUTPUT_X, OUTPUT_Y + i * 18));
        }
        // ── 芯片槽（仅 EBEAM）──────────────────────────────────────────
        if (this.ebeam) {
            addSlot(new StationSlot(container, CHIP_SLOT, Kind.CHIP, CHIP_X, CHIP_Y));
        }

        // ── 玩家背包（独立物品栏面板 176×96：水平居中于机器面板之下）──────────
        int invX = StationGuiLayout.inventoryX(this.stationKind);
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inventory, 9 + row * 9 + col,
                        invX + INV_COL_X + col * 18, INV_ROW_Y + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inventory, col, invX + INV_COL_X + col * 18, HOTBAR_Y));
        }

        addDataSlots(this.data);
    }

    /** @return 本面板是不是电子束直写站（决定是否画芯片槽 / 档位按钮） */
    public boolean isEbeam() {
        return this.ebeam;
    }

    /** @return 这台工位的种类；客户端方块实体尚未同步时为 {@code null} */
    public StationKind getStationKind() {
        return this.stationKind;
    }

    /**
     * @return 这一站是不是两台竖炉之一（GUI 才画控制台区域）。
     *         🔴 客户端 BE 尚未同步时也按 {@link #stationKind} 判，避免控制台一开一关。
     */
    public boolean isFurnace() {
        return this.stationKind == StationKind.ZONE_REFINER
                || this.stationKind == StationKind.CRYSTAL_PULLER;
    }

    /** @return 这一站吃 FE（GUI 才画电力竖条 / 电力读数） */
    public boolean acceptsEnergy() {
        return this.stationKind != null && this.stationKind.acceptsEnergy();
    }

    /** @return 这一站有流体工序（GUI 才画流体罐 / 流体读数） */
    public boolean hasFluidTank() {
        return this.stationKind != null
                && StationBalance.fluidMbOf(this.stationKind) > 0;
    }

    /** @return 机器槽的数量（Shift 点击时区分「机器侧 / 玩家侧」）。 */
    public int machineSlotCount() {
        return StationBalance.INPUT_SLOTS + StationBalance.OUTPUT_SLOTS + (this.ebeam ? 1 : 0);
    }

    /** @return 输出槽里是否有产物（没有时底部「取出产物」按钮应禁用 / 不响应）。 */
    public boolean hasAnyOutput() {
        for (int i = 0; i < StationBalance.OUTPUT_SLOTS; i++) {
            Slot slot = this.slots.get(OUTPUT_START + i);
            if (slot != null && slot.hasItem()) {
                return true;
            }
        }
        return false;
    }

    // ── 数据槽的只读窗口（屏幕只许从这里读）──────────────────────────────

    public int getProgress() {
        return this.data.get(ProcessStationBlockEntity.DATA_PROGRESS);
    }

    public int getProgressMax() {
        return this.data.get(ProcessStationBlockEntity.DATA_REQUIRED);
    }

    public int getEnergy() {
        return this.data.get(ProcessStationBlockEntity.DATA_ENERGY);
    }

    public int getTankAmount() {
        return this.data.get(ProcessStationBlockEntity.DATA_TANK);
    }

    public int getTankCapacity() {
        return StationBalance.TANK_CAPACITY;
    }

    /** @return 玩家选中档位（-1 = 自动取芯片最高档） */
    public int getSelectedTier() {
        return this.data.get(ProcessStationBlockEntity.DATA_SELECTED_TIER);
    }

    /** @return 当前可写最高档（空槽 = 0；芯片解锁到下一档） */
    public int getChipTier() {
        return this.data.get(ProcessStationBlockEntity.DATA_CHIP_TIER);
    }

    public boolean isRunning() {
        return (this.data.get(ProcessStationBlockEntity.DATA_FLAGS)
                & ProcessStationBlockEntity.FLAG_RUNNING) != 0;
    }

    public boolean isPowered() {
        return (this.data.get(ProcessStationBlockEntity.DATA_FLAGS)
                & ProcessStationBlockEntity.FLAG_POWERED) != 0;
    }

    // ── 两台竖炉的只读数据（施工图 §4.4 / §4.5；其它站恒 0）────────────────

    /** @return 区域炉 {@code ringPos*100}；直拉炉 {@code crystalLength} */
    public int getControlValue() {
        return this.data.get(ProcessStationBlockEntity.DATA_CONTROL);
    }

    /** @return 区域炉纯度 / 直拉炉品质（0..1；数据槽是 0..1000） */
    public float getQuality() {
        return this.data.get(ProcessStationBlockEntity.DATA_QUALITY) / 1000.0F;
    }

    /** @return 维护等级 0..5 */
    public int getMaintenance() {
        return this.data.get(ProcessStationBlockEntity.DATA_MAINTENANCE);
    }

    /** @return 区域炉已完成道次 / 直拉炉剩余熔体格数 */
    public int getFurnaceProgress() {
        return this.data.get(ProcessStationBlockEntity.DATA_PROGRESS);
    }

    /** @return 区域炉道次分母 = 3 */
    public int getFurnaceProgressMax() {
        return this.data.get(ProcessStationBlockEntity.DATA_REQUIRED);
    }

    /** @return 待切端 / 待收获（DATA_MODE bit0） */
    public boolean isFurnaceReady() {
        return (this.data.get(ProcessStationBlockEntity.DATA_MODE) & 1) != 0;
    }

    /** @return 直拉炉籽晶已装（DATA_MODE bit1） */
    public boolean isSeedLoaded() {
        return (this.data.get(ProcessStationBlockEntity.DATA_MODE) & 2) != 0;
    }

    /** @return 结构已成型（DATA_MODE bit2） */
    public boolean isFurnaceFormed() {
        return (this.data.get(ProcessStationBlockEntity.DATA_MODE) & 4) != 0;
    }

    /** @return 应力门满足（DATA_MODE bit3；两台竖炉：应力需求 8 SU 已接入、未过载且 |转速| ≥ 1 RPM；2026-12-31 起不再要求 ≥32 RPM） */
    public boolean isKineticOk() {
        return (this.data.get(ProcessStationBlockEntity.DATA_MODE) & 8) != 0;
    }

    /** @return FE 门满足（DATA_MODE bit4；两台竖炉：蓄电够付加热费） */
    public boolean isEnergyOk() {
        return (this.data.get(ProcessStationBlockEntity.DATA_MODE) & 16) != 0;
    }

    /** @return 效率窗口下沿（RPM） */
    public int getBandMin() {
        return this.data.get(ProcessStationBlockEntity.DATA_BAND_MIN);
    }

    /** @return 效率窗口上沿（RPM） */
    public int getBandMax() {
        return this.data.get(ProcessStationBlockEntity.DATA_BAND_MAX);
    }

    /**
     * @return 当前转速绝对值（RPM）；客户端 BE 尚未同步时为 0。
     * <p>两路竖炉的转速在基座 {@code machine_stress_port} 的 BE 上，
     * 走 {@link ProcessStationBlockEntity#kineticSpeed()} 读；其余站就是自己的转速。
     */
    public float getRpm() {
        return this.be == null ? 0.0F : Math.abs(this.be.kineticSpeed());
    }

    /** @return 结构状态码（0 待核对 / 1 已成型 / 2 未成型） */
    public int getStructureState() {
        return this.data.get(ProcessStationBlockEntity.DATA_STRUCTURE);
    }

    /** @return 未成型时缺的格子数 */
    public int getStructureMismatchCount() {
        return this.data.get(ProcessStationBlockEntity.DATA_STRUCTURE_MISMATCH);
    }

    /** @return 芯片槽里那一叠（画名称 / 耐久条用；可能为空栈） */
    public ItemStack getChipStack() {
        return this.be == null ? ItemStack.EMPTY : this.be.getChipStack();
    }

    // ── 按钮 ────────────────────────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(ProcessStationBlockEntity.DATA_MANUAL_RUN) != 0;
    }

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (this.be == null) {
            return false;
        }
        if (buttonId == com.rog.unit_operations.block.ManualRunControl.BTN_TOGGLE) {
            // 统一「开始 / 停止」toggle（2026-12-30）：服务端复核距离 + 改 BE 开关。
            return stillValid(player) && this.be.toggleManualRunEnabled();
        }
        if (buttonId == BUTTON_TAKE_OUTPUT) {
            // 直拉炉：晶体长成后「取出产物」按钮必须先收获晶棒（与潜行空手/提拉腔
            // 同一口径 harvestCrystalToPlayer），否则 output 格仍为空、按钮点了没反应。
            if (this.stationKind == StationKind.CRYSTAL_PULLER && this.be.isBouleReady()) {
                if (this.be.harvestCrystalToPlayer(player)) {
                    return true;
                }
                return this.be.extractOutputsTo(player);
            }
            return this.be.extractOutputsTo(player);
        }
        if (buttonId >= BUTTON_TIER_BASE && buttonId < BUTTON_TIER_BASE + 4) {
            if (!this.ebeam) {
                return false;
            }
            int tier = buttonId - BUTTON_TIER_BASE;
            // 服务端同口径闸门：未解锁档位不许被手工包选中（GUI 按钮已 active=false）。
            if (tier > this.getChipTier()) {
                return false;
            }
            this.be.setSelectedTier(tier);
            return true;
        }
        return false;
    }

    // ── 原版要求的两条 ──────────────────────────────────────────────────

    /** @return 界面还该不该开着（方块还在、玩家够近）。 */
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

        int machineEnd = machineSlotCount();
        int playerStart = machineEnd;
        int playerEnd = playerStart + PLAYER_SLOT_COUNT;
        if (index < machineEnd) {
            if (!moveItemStackTo(stack, playerStart, playerEnd, true)) {
                return ItemStack.EMPTY;
            }
        } else {
            int target = this.ebeam && ModLithoItems.isChip(stack)
                    ? CHIP_SLOT
                    : INPUT_START;
            int targetEnd = target == CHIP_SLOT ? CHIP_SLOT + 1 : INPUT_START + StationBalance.INPUT_SLOTS;
            if (!moveItemStackTo(stack, target, targetEnd, false)) {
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
     * <p>不把 BE 自己实现成 {@code Container}：那会打开一条谁都没要的自动化入口
     * （漏斗的判据就是 {@code instanceof Container}），而那条路不经过 {@code Slot#mayPlace}。
     */
    private static final class StationContainer implements Container {

        private final ProcessStationBlockEntity be;
        private final int size;

        StationContainer(ProcessStationBlockEntity be, boolean ebeam) {
            this.be = be;
            this.size = StationBalance.INPUT_SLOTS + StationBalance.OUTPUT_SLOTS + (ebeam ? 1 : 0);
        }

        private boolean isInput(int slot) {
            return slot >= INPUT_START && slot < OUTPUT_START;
        }

        private boolean isOutput(int slot) {
            return slot >= OUTPUT_START && slot < OUTPUT_START + StationBalance.OUTPUT_SLOTS;
        }

        @Override
        public int getContainerSize() {
            return this.size;
        }

        @Override
        public boolean isEmpty() {
            for (int i = 0; i < this.size; i++) {
                if (!getItem(i).isEmpty()) {
                    return false;
                }
            }
            return true;
        }

        @Override
        public ItemStack getItem(int slot) {
            if (isInput(slot)) {
                return this.be.inputHandler().getStackInSlot(slot);
            }
            if (isOutput(slot)) {
                return this.be.outputHandler().getStackInSlot(slot - OUTPUT_START);
            }
            if (slot == CHIP_SLOT) {
                return this.be.chipHandler().getStackInSlot(0);
            }
            return ItemStack.EMPTY;
        }

        @Override
        public ItemStack removeItem(int slot, int amount) {
            if (isInput(slot)) {
                return this.be.inputHandler().extractItem(slot, amount, false);
            }
            if (isOutput(slot)) {
                return this.be.outputHandler().extractItem(slot - OUTPUT_START, amount, false);
            }
            if (slot == CHIP_SLOT) {
                return this.be.chipHandler().extractItem(0, amount, false);
            }
            return ItemStack.EMPTY;
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            ItemStack current = getItem(slot);
            if (current.isEmpty()) {
                return ItemStack.EMPTY;
            }
            setItem(slot, ItemStack.EMPTY);
            return current;
        }

        @Override
        public void setItem(int slot, ItemStack stack) {
            if (isInput(slot)) {
                this.be.inputHandler().setStackInSlot(slot, stack);
            } else if (isOutput(slot)) {
                this.be.outputHandler().setStackInSlot(slot - OUTPUT_START, stack);
            } else if (slot == CHIP_SLOT) {
                this.be.chipHandler().setStackInSlot(0, stack);
            }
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
            for (int i = 0; i < this.size; i++) {
                setItem(i, ItemStack.EMPTY);
            }
        }
    }

    /** 工位的槽：只加 {@code mayPlace}。 */
    private static final class StationSlot extends Slot {

        private final Kind kind;

        StationSlot(Container container, int index, Kind kind, int x, int y) {
            super(container, index, x, y);
            this.kind = kind;
        }

        @Override
        public boolean mayPlace(ItemStack stack) {
            if (stack.isEmpty()) {
                return true;
            }
            return switch (this.kind) {
                case INPUT -> true;
                case CHIP -> ModLithoItems.isChip(stack);
                case OUTPUT -> false;
            };
        }
    }
}
