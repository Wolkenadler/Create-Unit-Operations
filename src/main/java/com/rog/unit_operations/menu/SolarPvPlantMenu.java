/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.blockentity.SolarPvPlantBlockEntity;
import com.rog.unit_operations.bootstrap.ModSolarPvPlant;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;

/**
 * <b>太阳能光伏电站专用面板菜单</b> —— {@code unit_operations:solar_pv_plant}。
 *
 * <p>只读简化面板（180×108 单面板 · 无物品槽 / 无按钮 / 无开关，也不画原版物品栏）：
 * 全部读数走 {@link SolarPvPlantBlockEntity} 的 {@code ContainerData}（8 个数据槽）。
 * 屏幕见 {@code client/SolarPvPlantScreen}（{@code Screen implements MenuAccess}）。
 */
public class SolarPvPlantMenu extends AbstractContainerMenu implements ManualRunMenu {

    /** 机器面板逻辑宽（px）。 */
    public static final int PANEL_W = 180;
    /** 机器面板逻辑高（px）。 */
    public static final int PANEL_H = 108;
    /** 机器槽总数（只读面板恒 0）。 */
    public static final int MACHINE_SLOTS = 0;
    /** 玩家物品栏槽数（本面板不画物品栏 ⇒ 0）。 */
    public static final int PLAYER_SLOT_COUNT = 0;

    /** 那个方块实体（客户端尚未同步时可能为 null）。 */
    private final SolarPvPlantBlockEntity be;
    /** 数据槽来源（服务端 BE；客户端 BE 缺失时为空壳）。 */
    private final ContainerData data;

    public SolarPvPlantMenu(int windowId, Inventory inventory, SolarPvPlantBlockEntity be) {
        this(windowId, inventory, be, null);
    }

    /** 客户端构造：只从 {@code BlockPos} 复原（顺序必须与服务端写的一致：一个 BlockPos）。 */
    public SolarPvPlantMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof SolarPvPlantBlockEntity machine ? machine : null,
                null);
    }

    private SolarPvPlantMenu(int windowId, Inventory inventory, SolarPvPlantBlockEntity be,
                             Void unused) {
        super(ModSolarPvPlant.SOLAR_PV_PLANT_MENU.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(SolarPvPlantBlockEntity.DATA_COUNT);
        addDataSlots(this.data);
    }

    // ── 数据槽只读窗口 ──────────────────────────────────────────────────────

    /** @return 面板对应的控制器坐标（客户端 BE 缺失 ⇒ {@code BlockPos.ZERO}） */
    public BlockPos getPos() {
        return this.be != null ? this.be.getBlockPos() : BlockPos.ZERO;
    }

    /** @return 状态序数（0..4 = UNFORMED / OCCLUDED / NIGHT / FE_FULL / RUNNING） */
    public int getStatusOrdinal() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_STATUS);
    }

    /** @return 当前太阳发电量 P(t) FE/t（0..65,536；缓冲满照显公式值；未成型 / 遮挡 / 夜间 0） */
    public int getPowerFePerTick() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_POWER);
    }

    /** @return FE 缓冲（内置电池）存量 FE（0..262,144） */
    public int getEnergy() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_ENERGY);
    }

    /** @return FE 缓冲容量 FE（固定 262,144） */
    public int getEnergyCapacity() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_ENERGY_CAP);
    }

    /** @return 世界时间取模 24,000（0..23,999） */
    public int getDayTime() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_DAY_TIME);
    }

    /** @return 0/1：是否正午峰值（P(t) == 65,536） */
    public int getPeakFlag() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_PEAK);
    }

    /** @return 0 待校验 / 1 已成型 / 2 未成型 */
    public int getStructureState() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_STRUCTURE);
    }

    /** @return 未成型时对不上的格数 */
    public int getMismatchCount() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_MISMATCH);
    }

    // ── 手动运行开关（2026-12-30）───────────────────────────────────────────

    /** @return 手动运行开关是否已打开（读 BE 数据槽；服务端真值经原版数据槽同步）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.data.get(SolarPvPlantBlockEntity.DATA_MANUAL_RUN) != 0;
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

    /** 无物品槽 ⇒ 永远搬不动。 */
    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }
}
