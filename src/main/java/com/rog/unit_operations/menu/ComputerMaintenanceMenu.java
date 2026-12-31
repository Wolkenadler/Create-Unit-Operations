/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.blockentity.ComputerMaintenanceHost;
import com.rog.unit_operations.research.ComputerMaintenance;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;

/**
 * <b>计算柜维护 / 更换界面菜单</b>（无物品槽纯界面；服务端 = 终端 BE，客户端 = 同步副本）。
 *
 * <h2>数据槽（{@link #DATA_COUNT} 个 int）</h2>
 * <pre>
 *   0            单元总数（计算柜数；旧版固定模式为折算 CPU 单元数）
 *   1 + i*7 + f  第 i 个单元：f0 维护物品代码(0 晶体管/1 保养套件)、f1 每柜数量、
 *                f2 寿命 0..100、f3 灯状态(0 绿/1 黄/2 红)、f4 x、f5 y、f6 z（旧模式 -1）
 * </pre>
 * <p>按钮号：{@code 0..63} 单个更换（全局单元下标）；{@code 64} 全部更换。
 * “背包里够不够”由客户端屏幕按玩家背包实时判断（缺件红字）。
 */
public class ComputerMaintenanceMenu extends AbstractContainerMenu {

    /** 最多同步的维护单元数（满配 53 柜内）。 */
    public static final int MAX_UNITS = 64;
    /** 每个单元 7 个字段。 */
    public static final int UNIT_FIELDS = 7;
    /** 容器数据总数 = 1 + 64×7 = 449。 */
    public static final int DATA_COUNT = 1 + MAX_UNITS * UNIT_FIELDS;
    /** 按钮号：全部更换。 */
    public static final int BTN_REPLACE_ALL = 64;

    private final ComputerMaintenanceHost host;
    private final MenuData data;

    /** 服务端构造。 */
    public ComputerMaintenanceMenu(int windowId, Inventory inventory, ComputerMaintenanceHost host) {
        super(ModMenus.COMPUTER_MAINTENANCE.get(), windowId);
        this.host = host;
        this.data = new MenuData(host, true);
        addDataSlots(this.data);
    }

    /** 客户端构造：只读回一个 BlockPos。 */
    public ComputerMaintenanceMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        super(ModMenus.COMPUTER_MAINTENANCE.get(), windowId);
        var pos = buf.readBlockPos();
        var be = inventory.player.level().getBlockEntity(pos);
        this.host = be instanceof ComputerMaintenanceHost h ? h : null;
        this.data = new MenuData(this.host, false);
        addDataSlots(this.data);
    }

    public int get(int index) {
        if (index < 0 || index >= DATA_COUNT) {
            return 0;
        }
        return this.data.get(index);
    }

    /** 终端档位（小型机 T1 = 0 / 晶体管 T2 = 1）；用于维护界面的现代主题配色。 */
    public int tierKind() {
        return this.host == null ? 0 : this.host.tierKind();
    }

    /** 单元总数（同步值）。 */
    public int unitCount() {
        return Math.min(MAX_UNITS, Math.max(0, get(0)));
    }

    /** 第 idx 个单元的一行同步数据。 */
    public UnitRow unit(int idx) {
        int base = 1 + idx * UNIT_FIELDS;
        return new UnitRow(
                get(base), get(base + 1), get(base + 2), get(base + 3),
                get(base + 4), get(base + 5), get(base + 6));
    }

    /** 维护界面一行。 */
    public record UnitRow(int itemKind, int itemCount, int durabilityPct, int light,
                          int x, int y, int z) {
    }

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (this.host == null || !this.host.stillValid(player)) {
            return false;
        }
        return this.host.handleMaintenanceButton(player, buttonId);
    }

    @Override
    public boolean stillValid(Player player) {
        return this.host != null && this.host.stillValid(player);
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }

    /** 服务端从宿主实时计算；客户端读同步缓存。 */
    private static final class MenuData implements ContainerData {
        private final ComputerMaintenanceHost host;
        private final boolean serverSide;
        private final int[] cache = new int[DATA_COUNT];

        private MenuData(ComputerMaintenanceHost host, boolean serverSide) {
            this.host = host;
            this.serverSide = serverSide;
        }

        @Override
        public int getCount() {
            return DATA_COUNT;
        }

        @Override
        public int get(int index) {
            if (index < 0 || index >= DATA_COUNT) {
                return 0;
            }
            if (!this.serverSide || this.host == null) {
                return this.cache[index];
            }
            if (index == 0) {
                return Math.min(MAX_UNITS, Math.max(0, this.host.maintenanceUnitCount()));
            }
            int rel = index - 1;
            int idx = rel / UNIT_FIELDS;
            int field = rel % UNIT_FIELDS;
            ComputerMaintenanceHost.MaintenanceUnit u = this.host.maintenanceUnit(idx);
            if (u == null) {
                return 0;
            }
            int pct = Math.max(0, Math.min(100, Math.round(u.durability())));
            return switch (field) {
                case 0 -> u.itemKind();
                case 1 -> u.itemCount();
                case 2 -> pct;
                case 3 -> ComputerMaintenance.lightOf(u.durability());
                case 4 -> u.pos() == null ? -1 : u.pos().getX();
                case 5 -> u.pos() == null ? -1 : u.pos().getY();
                case 6 -> u.pos() == null ? -1 : u.pos().getZ();
                default -> 0;
            };
        }

        @Override
        public void set(int index, int value) {
            if (index >= 0 && index < DATA_COUNT) {
                this.cache[index] = value;
            }
        }
    }
}
