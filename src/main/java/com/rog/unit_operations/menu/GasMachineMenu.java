/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.SeparationTargets;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;
import com.rog.unit_operations.client.widget.CryoSepLayout;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;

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
 * <b>气体/冶金机器面板（14 台共用）</b> —— {@code unit_operations:gas_machine}。
 *
 * <p>共用 {@link GasMachineBlockEntity} 的 22 台 machine_recipe 机器里：8 台气体机 +
 * 真空电弧炉 + 真空烧结炉 + 焙烧回转窑 + 熔铸炉 + 浸出槽 + 板框压滤机共 14 台走本菜单；
 * 车床 / 卧式铣床走 {@code MachiningMenu}，6 台终局奇观走 {@code EndgameMachineMenu}。
 *
 * <p>4 输入 + 4 输出物品槽；罐量 / 进度 / 电量 / 状态 / 选气档位 / 手动运行开关全部走
 * {@link GasMachineBlockEntity} 的 {@code ContainerData}（100 槽）。屏幕见
 * {@code client/GasMachineScreen}。
 *
 * <p>🔴 2026-12-30：罐行<b>按本机 {@link MachineSpec} 端口角色显隐</b> —— 有唯一
 * {@link MachineRole#GAS} 口才画 2 进 + 2 出气体罐行；有 {@link MachineRole#FLUID_IN} 口才画
 * 2 行进液罐；有 {@link MachineRole#FLUID_OUT} 口才画 2 行出液罐；无口 0 行。熔铸炉等无气体口
 * 的机器不再画假气体栏，也不再给无进液口的机器画占位进液行。面板高随实际罐行数收缩
 * （{@link #panelHeightForRows(int)}），物品栏 y 由实例 {@code invY} 同步给出，避免空洞/错位。
 *
 * <p>🔴 深冷空分塔（通用分离塔，{@code cryo_air_tower}）仍固定
 * {@link CryoSepLayout#PANEL_H_TOWER}（218 高）：4 只气体罐行各带 9px 成分副行，底部入口按钮
 * y=187（{@link CryoSepLayout#ENTRY_Y}），进度/能量/状态固定 146/159/173；隐藏其无口的占位进液行
 * 不改变这套塔几何。
 */
public class GasMachineMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 几何常量（菜单建槽与屏幕画槽井共用）。 */
    public static final int PANEL_W = 196;
    /** 非分离塔满行（4 气 + 4 液 = 8 行）面板高上限：90 + 12×8 = 186；空分塔固定 218。 */
    public static final int PANEL_H = 186;
    /** 罐行区起点 y（槽井下方）与普通行步长（菜单高度公式与屏幕绘制共用）。 */
    public static final int TANK_Y0 = 48;
    public static final int TANK_STEP = 12;
    /** 进度条距最后一行罐下缘的间隙（2）、状态文字相对进度条的偏移（27，9px 字高）、面板底留白（4）。 */
    public static final int FOOTER_GAP = 2;
    public static final int STATUS_OFFSET = 27;
    public static final int STATUS_TEXT_H = 9;
    public static final int BOTTOM_PAD = 4;
    /**
     * 深冷空分塔进度条 y（= 入口按钮 187 上方 41：状态行 9 + 间距 5 + 状态距进度 27）。
     * <p>隐藏空分塔无口的占位进液行后仍保持塔布局 146/159/173 与按钮 187，不漂移。
     */
    public static final int TOWER_PROGRESS_Y = CryoSepLayout.ENTRY_Y - 41;
    public static final int INPUT_X = 10;
    public static final int INPUT_Y = 26;
    public static final int INPUT_COUNT = GasMachineBalance.INPUT_ITEM_SLOTS;
    public static final int OUTPUT_X = 110;
    public static final int OUTPUT_Y = 26;
    public static final int OUTPUT_COUNT = GasMachineBalance.OUTPUT_ITEM_SLOTS;
    public static final int MACHINE_SLOTS = INPUT_COUNT + OUTPUT_COUNT;
    public static final int PLAYER_SLOT_COUNT = 36;
    public static final int INV_X = MachinePanelLayout.invX(PANEL_W);
    public static final int INV_Y = MachinePanelLayout.invY(PANEL_H);

    /** 那个方块实体（客户端尚未同步时可能为 null）。 */
    private final GasMachineBlockEntity be;
    /** 数据槽来源（服务端 BE；客户端 BE 缺失时为空壳）。 */
    private final ContainerData data;
    /** 实例物品栏 y（= MachinePanelLayout.invY(panelHeight())：90→100、114→124、138→148、162→172、218→228）。 */
    private final int invY;

    public GasMachineMenu(int windowId, Inventory inventory, GasMachineBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原（顺序必须与服务端写的一致）。 */
    public GasMachineMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof GasMachineBlockEntity machine ? machine : null,
                null);
    }

    private GasMachineMenu(int windowId, Inventory inventory, GasMachineBlockEntity be, Void unused) {
        super(ModMenus.GAS_MACHINE.get(), windowId);
        this.be = be;
        this.invY = MachinePanelLayout.invY(panelHeight());
        this.data = be != null ? be : new SimpleContainerData(GasMachineBlockEntity.DATA_COUNT);
        Container machine = be != null
                ? MachinePanelContainers.ofPair(be.inputHandler(), be.outputHandler(), be::setChanged)
                : new SimpleContainer(MACHINE_SLOTS);

        for (int i = 0; i < INPUT_COUNT; i++) {
            addSlot(new MachinePanelSlot(machine, i, MachinePanelSlot.Role.INPUT,
                    INPUT_X + i * 18, INPUT_Y));
        }
        for (int i = 0; i < OUTPUT_COUNT; i++) {
            addSlot(new MachinePanelSlot(machine, INPUT_COUNT + i, MachinePanelSlot.Role.OUTPUT,
                    OUTPUT_X + i * 18, OUTPUT_Y));
        }
        addPlayerSlots(inventory);
        addDataSlots(this.data);
    }

    private void addPlayerSlots(Inventory inventory) {
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inventory, 9 + row * 9 + col,
                        INV_X + MachinePanelLayout.INV_COL_X + col * 18,
                        this.invY + MachinePanelLayout.INV_ROW_Y + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inventory, col,
                    INV_X + MachinePanelLayout.INV_COL_X + col * 18,
                    this.invY + MachinePanelLayout.INV_HOTBAR_Y));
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

    public int getInputFluidAmount() {
        return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_AMOUNT);
    }

    public int getInputFluidId() {
        return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_ID);
    }

    /** @return 第 {@code tank} 只进液罐（0/1）当前存量（mB；越界 ⇒ 0） */
    public int getInputFluidAmount(int tank) {
        if (tank == 0) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_AMOUNT);
        }
        if (tank == 1) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_1_AMOUNT);
        }
        return 0;
    }

    /** @return 第 {@code tank} 只进液罐（0/1）流体编码（{@code MachinePanelFluid.encode}；越界 ⇒ 0） */
    public int getInputFluidId(int tank) {
        if (tank == 0) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_ID);
        }
        if (tank == 1) {
            return this.data.get(GasMachineBlockEntity.DATA_IN_FLUID_1_ID);
        }
        return 0;
    }

    /** @return 第 {@code tank} 只出液罐（0/1）当前存量（mB；越界 ⇒ 0） */
    public int getOutputFluidAmount(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_FLUID_BASE + tank * 2);
    }

    /** @return 第 {@code tank} 只出液罐（0/1）流体编码（越界 ⇒ 0） */
    public int getOutputFluidId(int tank) {
        return this.data.get(GasMachineBlockEntity.DATA_OUT_FLUID_BASE + tank * 2 + 1);
    }

    // ── 罐行显隐 / 面板几何：全部以 MachineSpec 端口角色为准（静态纯函数，自测直接喂 spec）──

    /**
     * @param spec 机器规格（可为 null）
     * @return 气体罐行总数：有唯一 {@link MachineRole#GAS} 口 ⇒ 2 进 + 2 出 = 4 行；否 0 行
     */
    public static int gasTankRows(MachineSpec spec) {
        return hasRole(spec, MachineRole.GAS)
                ? GasMachineBalance.INPUT_GAS_TANKS + GasMachineBalance.OUTPUT_GAS_TANKS : 0;
    }

    /** @return 进液罐行数：有唯一 {@link MachineRole#FLUID_IN} 口 ⇒ 2 行；无口 0 行（不再有占位行） */
    public static int inFluidTankRows(MachineSpec spec) {
        return hasRole(spec, MachineRole.FLUID_IN) ? GasMachineBalance.INPUT_FLUID_TANKS : 0;
    }

    /** @return 出液罐行数：有唯一 {@link MachineRole#FLUID_OUT} 口 ⇒ 2 行；无口 0 行 */
    public static int outFluidTankRows(MachineSpec spec) {
        return hasRole(spec, MachineRole.FLUID_OUT) ? GasMachineBalance.OUTPUT_FLUID_TANKS : 0;
    }

    /** @return 实际要画的罐行总数（气体 4 + 进液 2 + 出液 2，按端口取舍） */
    public static int tankRowCount(MachineSpec spec) {
        return gasTankRows(spec) + inFluidTankRows(spec) + outFluidTankRows(spec);
    }

    /**
     * @param rows 罐行数（≤0 按 0）
     * @return 非分离塔面板高 = TANK_Y0(48) + rows×12 + 进度/能量/状态三行(2+27+9) + 底留白 4
     *         = 90 + 12×rows；8 行满配 = {@link #PANEL_H}(186)，无罐行（熔铸炉）= 90
     */
    public static int panelHeightForRows(int rows) {
        return TANK_Y0 + Math.max(0, rows) * TANK_STEP
                + FOOTER_GAP + STATUS_OFFSET + STATUS_TEXT_H + BOTTOM_PAD;
    }

    /**
     * @param spec 机器规格（可为 null）
     * @return 面板高：深冷空分塔固定 {@link CryoSepLayout#PANEL_H_TOWER}(218)，其余按实际罐行推出
     */
    public static int panelHeightForSpec(MachineSpec spec) {
        if (spec != null && SeparationTargets.isSeparator(spec.id())) {
            return CryoSepLayout.PANEL_H_TOWER;
        }
        return panelHeightForRows(tankRowCount(spec));
    }

    private static boolean hasRole(MachineSpec spec, MachineRole role) {
        return spec != null && spec.uniqueRoleCell(role) >= 0;
    }

    /** @return 本机能力查询用的规格（客户端 BE 缺失 / 未知机器 ⇒ null ⇒ 零罐行最矮面板） */
    private MachineSpec spec() {
        return MachineSpecs.byId(getMachineId());
    }

    /** @return 是否显示气体罐行（本机布局有唯一 GAS 端口） */
    public boolean hasGasPort() {
        return gasTankRows(spec()) > 0;
    }

    /** @return 面板显示的进气罐行数（有 GAS 口 2 行；无口 0 行） */
    public int getInGasTankRows() {
        return hasGasPort() ? GasMachineBalance.INPUT_GAS_TANKS : 0;
    }

    /** @return 面板显示的出气罐行数（有 GAS 口 2 行；无口 0 行） */
    public int getOutGasTankRows() {
        return hasGasPort() ? GasMachineBalance.OUTPUT_GAS_TANKS : 0;
    }

    /** @return 面板显示几只进液罐（有 FLUID_IN 口 2 只；无口 0 行，不再画占位行） */
    public int getInFluidTankRows() {
        return inFluidTankRows(spec());
    }

    /** @return 面板显示出液罐行数（有 FLUID_OUT 口 2 只；无口 0） */
    public int getOutFluidTankRows() {
        return outFluidTankRows(spec());
    }

    /** @return 机器 id（{@code cryo_air_tower} / {@code gas_mixer} / …；客户端 BE 缺失 ⇒ 空串） */
    public String getMachineId() {
        return this.be != null ? this.be.machineId() : "";
    }

    /** @return 是不是深冷空分塔（通用分离塔，面板显示 6 档选气条） */
    public boolean isSeparator() {
        return SeparationTargets.isSeparator(getMachineId());
    }

    /** @return 是不是发酵浸取罐（fermenter 专属 GUI 皮肤；其它机器 false） */
    public boolean isFermenter() {
        return GasMachineBalance.FERMENTER.equals(getMachineId());
    }

    /** @return 深冷空分塔当前选气档位（0..7；非分离塔恒 0） */
    public int getSepTarget() {
        return this.data.get(GasMachineBlockEntity.DATA_SEP_TARGET);
    }

    /** @return 深冷空分塔放掉位掩码（18 位） */
    public int getSepDiscard() {
        return this.data.get(GasMachineBlockEntity.DATA_SEP_DISCARD)
                & SeparationTargets.DISCARD_MAX;
    }

    /** @return pickInputTank(目标) 选中的进气罐 0/1；无 mixed_gas ⇒ -1 */
    public int getSepTank() {
        return this.data.get(GasMachineBlockEntity.DATA_SEP_TANK);
    }

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(GasMachineBlockEntity.DATA_MANUAL_RUN) != 0;
    }

    /**
     * 解码第 {@code tank} 只气体罐的成分槽（0=进气1, 1=进气2, 2=出气1, 3=出气2）。
     *
     * @return 18 条（空槽为 ("", 0)）；越界 ⇒ 空表
     */
    public List<CryoSepLayout.CompEntry> getTankComp(int tank) {
        if (tank < 0 || tank >= 4) {
            return List.of();
        }
        int base = GasMachineBlockEntity.DATA_COMP_BASE
                + tank * GasMachineBlockEntity.COMP_STRIDE;
        List<CryoSepLayout.CompEntry> out = new ArrayList<>(CryoSepLayout.COMP_STRIDE);
        for (int k = 0; k < GasMachineBlockEntity.COMP_STRIDE; k++) {
            out.add(CryoSepLayout.decodeComp(this.data.get(base + k)));
        }
        return out;
    }

    /** @return 面板高度：空分塔固定 218（塔布局），其余随实际端口罐行数收缩（90..186） */
    public int panelHeight() {
        return panelHeightForSpec(spec());
    }

    /** @return 单只出气罐容量（空分塔 20000，其余 4000） */
    public int getOutGasCapacity() {
        return GasMachineBalance.outputCapacityFor(getMachineId());
    }

    // ── 原版要求 ────────────────────────────────────────────────────────────

    /**
     * 面板按钮：分离塔 0..7 = 设分出目标；8..25 = 翻转放掉位（k = id − 8）；
     * 其余按钮 / 非分离塔走原版默认。
     */
    @Override
    public boolean clickMenuButton(Player player, int id) {
        if (id == ManualRunControl.BTN_TOGGLE) {
            // 统一「开始 / 停止」toggle（2026-12-30）：服务端复核距离 + 改 BE 开关。
            return this.be != null && stillValid(player) && this.be.toggleManualRunEnabled();
        }
        if (this.be != null && this.isSeparator()) {
            if (id >= 0 && id < SeparationTargets.SEPARABLE_COUNT) {
                this.be.setSepTarget(id);
                return true;
            }
            if (id >= SeparationTargets.BTN_DISCARD_BASE
                    && id < SeparationTargets.BTN_DISCARD_BASE
                    + SeparationTargets.ALL_SPECIES_COUNT) {
                this.be.toggleSepDiscard(id - SeparationTargets.BTN_DISCARD_BASE);
                return true;
            }
        }
        return super.clickMenuButton(player, id);
    }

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
