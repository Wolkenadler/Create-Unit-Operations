/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.blockentity.ComputerCabinetBlockEntity;
import com.rog.unit_operations.blockentity.ComputerMaintenanceHost;
import com.rog.unit_operations.blockentity.NetworkTerminalHost;
import com.rog.unit_operations.blockentity.ResearchTerminalHost;
import com.rog.unit_operations.blockentity.TerminalNetworkState;
import com.rog.unit_operations.research.ComputerMaintenance;
import com.rog.unit_operations.research.ComputerTerminalTier;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

import java.util.List;

/**
 * <b>计算设备新架构 v6 · 维护动作（服务器侧）</b>。
 *
 * <ul>
 *   <li>维护单元 = 计算柜（{@code computer_cabinet_cpu}）；旧版固定模式折算成 CPU 计算单元；</li>
 *   <li>晶体管终端（T2）：每柜消耗机械动力电子管（{@code create:electron_tube}）×4；</li>
 *   <li>小型机终端（T1）：每柜消耗 {@code maintenance_kit} ×1；</li>
 *   <li>换新只回满该计算柜寿命；进度 / 队列 / 已投入材料 / 其它柜机原样不动。</li>
 * </ul>
 */
public final class ComputerMaintenanceActions {

    private ComputerMaintenanceActions() {
    }

    /**
     * 晶体管计算柜（T2）的维护耗材 = 机械动力的电子管 {@code create:electron_tube}
     * （2026-12-28 用户拍板，不再注册自研 {@code transistor} 物品）。
     *
     * <p>🔴 用 {@link BuiltInRegistries#ITEM} 按 id 取，不 import {@code AllItems}
     * —— {@code AllItems.ELECTRON_TUBE} 的类型是 registrate 的 {@code ItemEntry}，
     * 而 registrate jar 只在 Create 的 {@code META-INF/jarjar} 里，不在编译类路径上。
     */
    public static Item transistorItem() {
        return BuiltInRegistries.ITEM.get(ResourceLocation.fromNamespaceAndPath("create", "electron_tube"));
    }

    /** 是不是维护物品（晶体管 / 保养套件）。 */
    public static boolean isMaintenanceItem(Item item) {
        return itemKindOf(item) >= 0;
    }

    /** 物品 → 维护物品代码（{@link ComputerMaintenance#ITEM_TRANSISTOR} / ITEM_KIT）；其它 -1。 */
    public static int itemKindOf(Item item) {
        if (item == transistorItem()) {
            return ComputerMaintenance.ITEM_TRANSISTOR;
        }
        if (item == ModComputerBlocks.MAINTENANCE_KIT.get()) {
            return ComputerMaintenance.ITEM_KIT;
        }
        return -1;
    }

    /** 维护物品代码 → 物品。 */
    public static Item itemFor(int kind) {
        return kind == ComputerMaintenance.ITEM_TRANSISTOR
                ? transistorItem() : ModComputerBlocks.MAINTENANCE_KIT.get();
    }

    private static Component itemName(int kind) {
        return kind == ComputerMaintenance.ITEM_TRANSISTOR
                ? transistorItem().getDescription()
                : Component.translatable("item.unit_operations.maintenance_kit");
    }

    /** 某档位每台计算柜需要的维护物品代码。 */
    public static int itemKindForTier(int tierKind) {
        return ComputerTerminalTier.of(tierKind).maintenanceItemKind();
    }

    /** 某档位每台计算柜消耗数量。 */
    public static int itemCountForTier(int tierKind) {
        return ComputerTerminalTier.of(tierKind).maintenanceItemCount();
    }

    /** 玩家背包里某物品总数。 */
    public static int countInInventory(Player player, Item item) {
        int n = 0;
        for (int i = 0; i < player.getInventory().getContainerSize(); i++) {
            ItemStack st = player.getInventory().getItem(i);
            if (st.is(item)) {
                n += st.getCount();
            }
        }
        return n;
    }

    /** 从玩家背包扣除某物品 count 个（不够返回 false 且不扣）。 */
    public static boolean consumeFromInventory(Player player, Item item, int count) {
        if (count <= 0) {
            return true;
        }
        if (player.getAbilities().instabuild) {
            return true;
        }
        if (countInInventory(player, item) < count) {
            return false;
        }
        int left = count;
        for (int i = 0; i < player.getInventory().getContainerSize() && left > 0; i++) {
            ItemStack st = player.getInventory().getItem(i);
            if (st.is(item)) {
                int take = Math.min(left, st.getCount());
                st.shrink(take);
                left -= take;
            }
        }
        return true;
    }

    // ── 单个计算柜（手持物品右键机柜）──────────────────────────────────────

    public static void maintainSingleCabinet(ServerLevel server, BlockPos pos,
                                             ComputerCabinetBlockEntity cab, Player player,
                                             ItemStack held) {
        if (!cab.isCpu()) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.not_cpu"), true);
            return;
        }
        ResearchTerminalHost owner = cab.owningTerminalHost();
        int tierKind = owner != null ? owner.tierKind() : ComputerTerminalTier.KIND_TRANSISTOR;
        int needKind = itemKindForTier(tierKind);
        int heldKind = itemKindOf(held.getItem());
        if (heldKind != needKind) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.wrong_item", itemName(needKind)), true);
            return;
        }
        if (cab.durability() >= ComputerMaintenance.MAX_DURABILITY) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.no_need"), true);
            return;
        }
        int cost = itemCountForTier(tierKind);
        if (!player.getAbilities().instabuild && held.getCount() < cost) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.not_enough",
                    itemName(needKind), cost, held.getCount()), true);
            return;
        }
        if (!player.getAbilities().instabuild) {
            held.shrink(cost);
        }
        cab.restoreFull();
        if (owner instanceof NetworkTerminalHost nt) {
            nt.markMaintenanceDirty();
        }
        player.displayClientMessage(Component.translatable(
                "message.unit_operations.computer_maintenance.replaced_one",
                itemName(needKind), cost), true);
    }

    // ── 终端（手持维护物品右键终端）：一键更换组件内全部磨损计算柜 ───────────

    public static void maintainAllWithHeld(ServerLevel server, ResearchTerminalHost terminal,
                                           Player player, ItemStack held) {
        if (!(terminal instanceof ComputerMaintenanceHost host)) {
            return;
        }
        int tierKind = terminal.tierKind();
        int needKind = itemKindForTier(tierKind);
        int heldKind = itemKindOf(held.getItem());
        if (heldKind != needKind) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.wrong_item", itemName(needKind)), true);
            return;
        }
        int cost = itemCountForTier(tierKind);
        int worn = 0;
        int count = host.maintenanceUnitCount();
        for (int i = 0; i < count; i++) {
            ComputerMaintenanceHost.MaintenanceUnit u = host.maintenanceUnit(i);
            if (u != null && u.durability() < ComputerMaintenance.MAX_DURABILITY) {
                worn++;
            }
        }
        if (worn == 0) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.no_need"), true);
            return;
        }
        int need = worn * cost;
        if (!player.getAbilities().instabuild && held.getCount() < need) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.not_enough_all",
                    itemName(needKind), need, held.getCount()), true);
            return;
        }
        if (!player.getAbilities().instabuild) {
            held.shrink(need);
        }
        for (int i = 0; i < count; i++) {
            ComputerMaintenanceHost.MaintenanceUnit u = host.maintenanceUnit(i);
            if (u != null && u.durability() < ComputerMaintenance.MAX_DURABILITY) {
                host.restoreMaintenanceUnit(i);
            }
        }
        host.markMaintenanceDirty();
        player.displayClientMessage(Component.translatable(
                "message.unit_operations.computer_maintenance.replaced_all",
                worn, itemName(needKind), need), true);
    }

    // ── 维护界面按钮（背包扣件）────────────────────────────────────────────

    /** 单个更换（背包扣件）；返回是否成功。 */
    public static boolean maintainUnitFromInventory(ServerLevel server,
                                                    ComputerMaintenanceHost host, Player player,
                                                    int index) {
        ComputerMaintenanceHost.MaintenanceUnit u = host.maintenanceUnit(index);
        if (u == null) {
            return false;
        }
        if (u.durability() >= ComputerMaintenance.MAX_DURABILITY) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.no_need"), true);
            return false;
        }
        Item item = itemFor(u.itemKind());
        if (!consumeFromInventory(player, item, u.itemCount())) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.not_enough",
                    itemName(u.itemKind()), u.itemCount(),
                    countInInventory(player, item)), true);
            return false;
        }
        boolean ok = host.restoreMaintenanceUnit(index);
        if (ok) {
            host.markMaintenanceDirty();
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.replaced_one",
                    itemName(u.itemKind()), u.itemCount()), true);
        }
        return ok;
    }

    /** 全部更换（背包扣件）；返回是否成功。 */
    public static boolean maintainAllFromInventory(ServerLevel server,
                                                   ComputerMaintenanceHost host, Player player) {
        int count = host.maintenanceUnitCount();
        int[] needByKind = new int[2];
        int[] unitsByKind = new int[2];
        int worn = 0;
        List<Integer> wornIndexes = new java.util.ArrayList<>();
        for (int i = 0; i < count; i++) {
            ComputerMaintenanceHost.MaintenanceUnit u = host.maintenanceUnit(i);
            if (u != null && u.durability() < ComputerMaintenance.MAX_DURABILITY) {
                worn++;
                wornIndexes.add(i);
                needByKind[u.itemKind()] += u.itemCount();
                unitsByKind[u.itemKind()]++;
            }
        }
        if (worn == 0) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.computer_maintenance.no_need"), true);
            return false;
        }
        for (int kind = 0; kind < 2; kind++) {
            if (needByKind[kind] > 0) {
                Item item = itemFor(kind);
                if (!player.getAbilities().instabuild
                        && countInInventory(player, item) < needByKind[kind]) {
                    player.displayClientMessage(Component.translatable(
                            "message.unit_operations.computer_maintenance.not_enough_all",
                            itemName(kind), needByKind[kind], countInInventory(player, item)), true);
                    return false;
                }
            }
        }
        for (int kind = 0; kind < 2; kind++) {
            if (needByKind[kind] > 0) {
                consumeFromInventory(player, itemFor(kind), needByKind[kind]);
            }
        }
        for (int idx : wornIndexes) {
            host.restoreMaintenanceUnit(idx);
        }
        host.markMaintenanceDirty();
        player.displayClientMessage(Component.translatable(
                "message.unit_operations.computer_maintenance.replaced_all",
                worn, itemName(0), needByKind[0] + needByKind[1]), true);
        return true;
    }

    /**
     * 服务端：终端当前维护单元列表（网络模式 = 组件内计算柜；旧模式 = 折算计算单元）。
     */
    public static List<ComputerMaintenanceHost.MaintenanceUnit> unitsOf(ServerLevel server,
                                                                        NetworkTerminalHost terminal) {
        int tierKind = terminal.tierKind();
        int itemKind = itemKindForTier(tierKind);
        int itemCount = itemCountForTier(tierKind);
        List<ComputerMaintenanceHost.MaintenanceUnit> out = new java.util.ArrayList<>();
        if (terminal.isNetworkMode()) {
            TerminalNetworkState st = terminal.networkState();
            List<BlockPos> positions = st.cpuPositions;
            for (int i = 0; i < positions.size(); i++) {
                BlockPos bp = positions.get(i);
                float d = i < st.cpuDurability.length ? st.cpuDurability[i] : 100.0F;
                if (server.getBlockEntity(bp) instanceof ComputerCabinetBlockEntity cab) {
                    d = cab.durability();
                }
                out.add(new ComputerMaintenanceHost.MaintenanceUnit(itemKind, itemCount, d, bp));
            }
        } else {
            float[] old = terminal.oldCpuDurability();
            for (int i = 0; i < old.length; i++) {
                out.add(new ComputerMaintenanceHost.MaintenanceUnit(itemKind, itemCount, old[i], null));
            }
        }
        return out;
    }

    /** 服务端：把第 index 个单元寿命回满。 */
    public static boolean restoreUnit(ServerLevel server, NetworkTerminalHost terminal, int index) {
        if (terminal.isNetworkMode()) {
            TerminalNetworkState st = terminal.networkState();
            if (index < 0 || index >= st.cpuPositions.size()) {
                return false;
            }
            BlockPos bp = st.cpuPositions.get(index);
            if (server.getBlockEntity(bp) instanceof ComputerCabinetBlockEntity cab && cab.isCpu()) {
                cab.restoreFull();
            }
            if (index < st.cpuDurability.length) {
                st.cpuDurability[index] = ComputerMaintenance.MAX_DURABILITY;
            }
            return true;
        }
        float[] old = terminal.oldCpuDurability();
        if (index < 0 || index >= old.length) {
            return false;
        }
        old[index] = ComputerMaintenance.MAX_DURABILITY;
        return true;
    }
}
