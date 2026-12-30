/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.blockentity.ResearchTerminalBlockEntity;
import com.rog.unit_operations.blockentity.ResearchTerminalHost;
import com.rog.unit_operations.client.ResearchUiLayout;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;

/**
 * <b>研究终端（晶体管计算机）面板的菜单</b> —— 无物品槽的「纯界面」菜单。
 *
 * <h2>数据怎么同步（零自定义网络包）</h2>
 * <ul>
 *   <li><b>读</b>：{@link ContainerData} —— 服务端是 BE 自己（{@code DATA_COUNT} = 37 个 int 现算），
 *       菜单开着时原版 {@code addDataSlots} 开屏全量 + 之后每 tick 只差量发变化项；
 *       客户端 {@code set(index, value)} 写进 BE 副本的缓存数组，屏幕从 {@link #get(int)} 读。
 *       下标 / 编码全部在纯类 {@link ResearchUiLayout}。</li>
 *   <li><b>写</b>：{@link #clickMenuButton(Player, int)} —— 屏幕调
 *       {@code gameMode.handleInventoryButtonClick(containerId, buttonId)}：
 *       {@code 0..32} 入队（研究节点下标，不含起点），{@code 64..96} 移出队列。</li>
 * </ul>
 * <p>🔴 面板<b>没有玩家背包槽</b>，也<b>没有</b>任何放入物品的格子：空白卡只从
 * {@code item_input_port} 进读卡机、废卡只从 {@code item_output_port} 出。
 */
public class ResearchTerminalMenu extends AbstractContainerMenu {

    /** 终端宿主 BE（客户端那一瞬间可能为 null；晶体管计算机与小型机共用本菜单）。 */
    private final ResearchTerminalHost be;

    /** 数据源（服务端 = BE；客户端 = BE 副本）。 */
    private final ContainerData data;

    /**
     * 服务端构造（晶体管计算机终端入口）。
     *
     * @param windowId  容器窗口号
     * @param inventory 玩家背包
     * @param be        终端控制器 BE
     */
    public ResearchTerminalMenu(int windowId, Inventory inventory, ResearchTerminalBlockEntity be) {
        this(windowId, inventory, (ResearchTerminalHost) be);
    }

    /**
     * 服务端构造（通用宿主：晶体管计算机终端 / 1980 年代小型机终端）。
     *
     * @param windowId  容器窗口号
     * @param inventory 玩家背包
     * @param be        研究终端宿主 BE
     */
    public ResearchTerminalMenu(int windowId, Inventory inventory, ResearchTerminalHost be) {
        super(ModMenus.RESEARCH_TERMINAL.get(), windowId);
        this.be = be;
        this.data = be != null ? be : new SimpleContainerData(ResearchUiLayout.DATA_COUNT);
        addDataSlots(this.data);
    }

    /**
     * 客户端构造：只复原一个 {@code BlockPos}（读的顺序与服务端写的一致）。
     */
    public ResearchTerminalMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory,
                inventory.player.level().getBlockEntity(buf.readBlockPos())
                        instanceof ResearchTerminalHost terminal ? terminal : null);
    }

    /** 读第 {@code index} 个同步整数（越界回落 0）。 */
    public int get(int index) {
        if (index < 0 || index >= ResearchUiLayout.DATA_COUNT) {
            return 0;
        }
        return this.data.get(index);
    }

    /**
     * 按钮点击（服务端）：转给 BE 的 {@code handleMenuButton}。
     *
     * @param player   点击的玩家
     * @param buttonId 0..32 入队 / 64..96 移出；其它 → false
     * @return 是否被接受
     */
    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (this.be == null || !this.be.stillValid(player)) {
            return false;
        }
        // 研究终端界面「维护」按钮 → 打开计算柜维护 / 更换界面（不关研究终端也可返回）
        if (buttonId == ResearchUiLayout.BTN_OPEN_MAINTENANCE) {
            if (this.be instanceof com.rog.unit_operations.blockentity.ComputerMaintenanceHost host
                    && player instanceof net.minecraft.server.level.ServerPlayer sp) {
                ModMenus.openComputerMaintenance(sp, host);
                return true;
            }
            return false;
        }
        return this.be.handleMenuButton(player, buttonId);
    }

    /** 界面宿主类别（0 = 计算终端，1 = 木质研究桌）；客户端按 BlockPos 取到的 BE 上直接读。 */
    public int hostKind() {
        return this.be == null ? 0 : this.be.hostKind();
    }

    /** 终端档位（ComputerTerminalTier.KIND_*：小型机 T1 = 0，晶体管 T2 = 1）；开屏构造时即可读（不依赖数据同步）。 */
    public int tierKind() {
        return this.be == null ? 0 : this.be.tierKind();
    }

    @Override
    public boolean stillValid(Player player) {
        return this.be != null && this.be.stillValid(player);
    }

    /** 没有物品槽 ⇒ 永远搬不动。 */
    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }
}
