/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.blockentity.ChemistryPoolBlockEntity;
import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;
import com.rog.unit_operations.blockentity.GasSmartPipeBlockEntity;
import com.rog.unit_operations.blockentity.LithographyControllerBlockEntity;
import com.rog.unit_operations.blockentity.MagneticPressBlockEntity;
import com.rog.unit_operations.blockentity.SortingTableBlockEntity;

import com.simibubi.create.content.fluids.pipes.SmartFluidPipeBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.inventory.MenuType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>本模组菜单的登记处</b> —— 一条线：{@code unit_operations:machine}。
 *
 * <h2>🔴 两台机器共用一个 MenuType</h2>
 * 铣床与车床共用同一个方块实体 ⇒ 只能有一个 MenuType。两个的话会出现
 * 「注册两遍、漏一遍」（症状是「车床的界面打不开」）。
 *
 * <h2>🔴 类型参数的写法：{@code IMenuTypeExtension.create(...)}</h2>
 * 原版 {@code new MenuType<>(...)} 收的是 {@code MenuSupplier}（客户端拿不到方块位置）
 * ⇒ 界面重建不出来。{@code IMenuTypeExtension.create(IContainerFactory)} 多一个
 * {@code create(id, inv, buf)} 重载 ⇒ 客户端能从包里读回位置。
 * <p>⚠️ {@code create} 是接口上的静态方法，Java 不会把它继承进 {@code MenuType}
 * ⇒ 必须写成 {@code IMenuTypeExtension.create(...)}。
 */
public final class ModMenus {

    /** 工具类，不许实例化。 */
    private ModMenus() {
    }

    /** 菜单注册器。 */
    public static final DeferredRegister<MenuType<?>> MENUS =
            DeferredRegister.create(Registries.MENU, UnitOperations.MODID);

    /**
     * <b>光刻机曝光面板</b> —— {@code unit_operations:lithography}（2026-10-03 新增）。
     * <p>与机床面板同一套视觉语言，槽位 / 读数不同，见 {@link LithographyMenu}。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<LithographyMenu>> LITHOGRAPHY =
            MENUS.register("lithography", () -> IMenuTypeExtension.create(LithographyMenu::new));

    /**
     * <b>智能流体管道「过滤哪种液体」菜单</b> —— {@code unit_operations:smart_pipe_filter}
     * （2026-10-06 新增）。
     *
     * <p>🔴 这个 MenuType <b>服务的是别人的方块</b>（Create 的智能流体管道）——
     * 我们不改它的注册、不 mixin 它，只是借我们自己的菜单挂一块屏幕上去
     * （入口见 {@code bootstrap/SmartPipeFilterInteraction}）。
     * <p>与分离器那块同一套外壳（无物品槽 + 一个滑块 + 读数 + 关闭键），
     * 只是清单（4 种有桶的液体）与调色板（铜色候选 C）不同，见
     * {@link SmartPipeFilterMenu}。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<SmartPipeFilterMenu>> SMART_PIPE_FILTER =
            MENUS.register("smart_pipe_filter",
                    () -> IMenuTypeExtension.create(SmartPipeFilterMenu::new));

    /**
     * <b>智能气体管「过滤哪种气体」菜单</b> —— {@code unit_operations:gas_smart_pipe_filter}
     * （2026-12-27 第 2 期新增）。
     *
     * <p>服务我们自己的方块 {@code gas_smart_pipe}（入口：{@code GasSmartPipeInteraction}，
     * 潜行 + 非扳手 + 右键）。客户端是选气网格屏 {@code GasSmartPipeFilterGridScreen}，
     * 清单是 {@code GasSmartPipeFilter} 的 19 项（0 无 / 1..18 纯气；v2.1 无混合气档）。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<GasSmartPipeFilterMenu>>
            GAS_SMART_PIPE_FILTER =
            MENUS.register("gas_smart_pipe_filter",
                    () -> IMenuTypeExtension.create(GasSmartPipeFilterMenu::new));

    /**
     * <b>通用工位面板</b> —— {@code unit_operations:process_station}（2026-11-21 写实重制）。
     *
     * <p>19 个工位共用一套 MenuType（它们共用同一个 BE 类型）；
     * 差异（是否有芯片槽 / 档位按钮）由 BE 的 {@code stationKind()} 与数据槽决定，
     * 不为 EBEAM 另开一个 MenuType —— 两个类型会出现「注册两遍、漏一遍」。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<ProcessStationMenu>> PROCESS_STATION =
            MENUS.register("process_station",
                    () -> IMenuTypeExtension.create(ProcessStationMenu::new));

    /**
     * <b>研究终端面板</b> —— {@code unit_operations:research_terminal}（2026-12-26 第二批）。
     *
     * <p>晶体管计算机的终端界面：无物品槽的纯界面菜单（19 个 {@code ContainerData} int +
     * {@code clickMenuButton} 按钮号）。漏登记这一行 ⇒ 右键闪一下、零 WARN。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<ResearchTerminalMenu>> RESEARCH_TERMINAL =
            MENUS.register("research_terminal",
                    () -> IMenuTypeExtension.create(ResearchTerminalMenu::new));

    /**
     * <b>计算柜维护 / 更换界面</b> —— {@code unit_operations:computer_maintenance}（2026-12-28 v6）。
     * <p>右键计算柜空手 / 研究终端界面「维护」按钮打开；服务端 / 客户端各读回一个 {@code BlockPos}。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<ComputerMaintenanceMenu>> COMPUTER_MAINTENANCE =
            MENUS.register("computer_maintenance",
                    () -> IMenuTypeExtension.create(ComputerMaintenanceMenu::new));

    /**
     * <b>气体机器面板（6 台共用）</b> —— {@code unit_operations:gas_machine}（2026-12-27）。
     *
     * <p>6 台机器共用同一个 BE 类型 ⇒ 共用一个 MenuType（差异由标题方块名 / 罐数据决定）。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<GasMachineMenu>> GAS_MACHINE =
            MENUS.register("gas_machine",
                    () -> IMenuTypeExtension.create(GasMachineMenu::new));

    /**
     * <b>6 台终局奇观定制面板</b> —— {@code unit_operations:endgame_machine}（2026-12-28 · WP-D）。
     *
     * <p>6 台奇观共用同一个 {@link GasMachineBlockEntity} 类型但与 {@link #GAS_MACHINE} 分开：
     * 定制面板的槽位井坐标按各机预览设计（208×134 搪瓷面板 + 原版物品栏），旧 15 台仍走旧面板。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<EndgameMachineMenu>> ENDGAME_MACHINE =
            MENUS.register("endgame_machine",
                    () -> IMenuTypeExtension.create(EndgameMachineMenu::new));

    /**
     * <b>车床 / 卧式铣床专用面板</b> —— {@code unit_operations:machining}（2026-12-28）。
     *
     * <p>两台机床共用同一个 {@link GasMachineBlockEntity} 类型；与 {@link #GAS_MACHINE}
     * 分开一个 MenuType 是为了「4 入 + 4 出 + 1 刀头槽」的独立槽位 / 面板布局，不改动
     * 其它 13 台气体 / 冶金机器的面板。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<MachiningMenu>> MACHINING =
            MENUS.register("machining",
                    () -> IMenuTypeExtension.create(MachiningMenu::new));

    /**
     * <b>化学反应池终端面板</b> —— {@code unit_operations:chemistry_pool}（2026-12-27）。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<ChemistryPoolMenu>> CHEMISTRY_POOL =
            MENUS.register("chemistry_pool",
                    () -> IMenuTypeExtension.create(ChemistryPoolMenu::new));

    /**
     * <b>电解池终端面板</b> —— {@code unit_operations:electrolysis_pool}（2026-12-27）。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<ElectrolysisPoolMenu>> ELECTROLYSIS_POOL =
            MENUS.register("electrolysis_pool",
                    () -> IMenuTypeExtension.create(ElectrolysisPoolMenu::new));

    /**
     * <b>磁场取向压机面板</b> —— {@code unit_operations:magnetic_press}（2026-12-27）。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<MagneticPressMenu>> MAGNETIC_PRESS =
            MENUS.register("magnetic_press",
                    () -> IMenuTypeExtension.create(MagneticPressMenu::new));

    /**
     * <b>分选摇床中控台面板</b> —— {@code unit_operations:sorting_table}（2026-12-27）。
     */
    public static final DeferredHolder<MenuType<?>, MenuType<SortingTableMenu>> SORTING_TABLE =
            MENUS.register("sorting_table",
                    () -> IMenuTypeExtension.create(SortingTableMenu::new));

    /**
     * 把本包的注册器挂到 mod 总线上（由 {@code UnitOperations} 调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        MENUS.register(bus);
    }

    /**
     * <b>给玩家打开光刻机曝光面板</b>。
     *
     * <h2>🔴 写进包里的东西，顺序是协议的一部分</h2>
     * 服务端写<b>一个</b> {@code BlockPos}，客户端构造读<b>一个</b> {@code BlockPos}
     * （见 {@link LithographyMenu#LithographyMenu(int, net.minecraft.world.entity.player.Inventory, RegistryFriendlyByteBuf)}）。
     *
     * @param player 谁要用（服务端玩家）
     * @param be     光刻机控制器（非 null）
     */
    public static void openLithography(ServerPlayer player, LithographyControllerBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = Component.translatable("gui.unit_operations.lithography.title");
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new LithographyMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开智能流体管道的「过滤哪种液体」菜单</b>
     * （入口：{@code SmartPipeFilterInteraction}，潜行 + 非扳手 + 右键）。
     *
     * <h2>🔴 写进包里的东西，顺序是协议的一部分</h2>
     * 服务端写<b>一个</b> {@code BlockPos}，客户端构造读<b>一个</b> {@code BlockPos}
     * （见 {@link SmartPipeFilterMenu} 的客户端构造）。
     *
     * <p>🔸 标题走自己的键（{@code gui.unit_operations.smart_pipe_filter.title}）——
     * 这块面板服务的是 Create 的方块，没有"我们的方块名"可以复用。
     *
     * @param player 谁要用（服务端玩家）
     * @param be     那只智能流体管道（非 null）
     */
    public static void openSmartPipeFilter(ServerPlayer player, SmartFluidPipeBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = Component.translatable("gui.unit_operations.smart_pipe_filter.title");
        player.openMenu(
                new SimpleMenuProvider((id, inv, p) -> new SmartPipeFilterMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开智能气体管的「过滤哪种气体」菜单</b>
     * （入口：{@code GasSmartPipeInteraction}，潜行 + 非扳手 + 右键）。
     *
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，
     * 客户端 {@link GasSmartPipeFilterMenu} 的 {@code (int, Inventory, RegistryFriendlyByteBuf)}
     * 构造读一个 {@code BlockPos}。
     *
     * @param player 谁要用（服务端玩家）
     * @param be     那只智能气体管（非 null）
     */
    public static void openGasSmartPipeFilter(ServerPlayer player, GasSmartPipeBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = Component.translatable("gui.unit_operations.gas_smart_pipe_filter.title");
        player.openMenu(
                new SimpleMenuProvider((id, inv, p) -> new GasSmartPipeFilterMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开通用工位面板</b>（普通空手右键调用）。
     *
     * <h2>🔴 写进包里的东西，顺序是协议的一部分</h2>
     * 服务端写<b>一个</b> {@code BlockPos}，客户端构造读<b>一个</b> {@code BlockPos}
     * （见 {@link ProcessStationMenu} 的客户端构造）。
     *
     * <p>🔸 标题直接用方块名（{@code block.unit_operations.<blockId>}）——
     * 19 个工位各说各的名字，不为每个站再抄一条 {@code gui.*.title}。
     *
     * @param player 谁要用（服务端玩家）
     * @param be     那台工位（非 null）
     */
    /**
     * <b>给玩家打开研究终端界面</b>（右键晶体管计算机控制器，且结构已成型）。
     *
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，
     * 客户端 {@code ResearchTerminalMenu(int, Inventory, RegistryFriendlyByteBuf)} 读一个。
     *
     * @param player 谁要用（服务端玩家）
     * @param be     终端控制器 BE（非 null）
     */
    public static void openResearchTerminal(ServerPlayer player,
                                            com.rog.unit_operations.blockentity.ResearchTerminalHost be) {
        openResearchTerminal(player, be,
                Component.translatable("block.unit_operations.transistor_computer_terminal"));
    }

    /**
     * <b>给玩家打开研究终端界面（指定标题）</b> —— 晶体管计算机终端与 1980 年代小型机终端共用。
     *
     * @param player 谁要用（服务端玩家）
     * @param be     研究终端宿主 BE（非 null）
     * @param title  菜单标题（方块名）
     */
    public static void openResearchTerminal(ServerPlayer player,
                                            com.rog.unit_operations.blockentity.ResearchTerminalHost be,
                                            Component title) {
        BlockPos pos = be.getBlockPos();
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new ResearchTerminalMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开计算柜维护 / 更换界面</b>。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，客户端构造读一个。
     */
    public static void openComputerMaintenance(ServerPlayer player,
                                               com.rog.unit_operations.blockentity.ComputerMaintenanceHost host) {
        BlockPos pos = host.getBlockPos();
        Component title = Component.translatable("gui.unit_operations.computer_maintenance.title");
        player.openMenu(new SimpleMenuProvider(
                        (id, inv, p) -> new ComputerMaintenanceMenu(id, inv, host), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    public static void openProcessStation(ServerPlayer player, ProcessStationBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        StationKind kind = be.stationKind();
        Component title = Component.translatable(kind == null
                ? "gui.unit_operations.process_station.title"
                : "block.unit_operations." + kind.blockId());
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new ProcessStationMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开气体机器面板</b>（6 台共用）。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，
     * 客户端构造读一个。标题 = 方块名。
     */
    public static void openGasMachine(ServerPlayer player, GasMachineBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new GasMachineMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开终局奇观定制面板</b>（6 台奇观共用，2026-12-28 · WP-D）。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，客户端构造读一个。
     * 标题 = 方块名（{@code block.unit_operations.machine_console_<mid>}）。
     */
    public static void openEndgameMachine(ServerPlayer player, GasMachineBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(
                new SimpleMenuProvider((id, inv, p) -> new EndgameMachineMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开车床 / 卧式铣床专用面板</b>（2026-12-28）。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，客户端构造读一个。
     */
    public static void openMachining(ServerPlayer player, GasMachineBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new MachiningMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开化学反应池终端面板</b>。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，客户端读一个。
     */
    public static void openChemistryPool(ServerPlayer player, ChemistryPoolBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new ChemistryPoolMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开电解池终端面板</b>。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，客户端读一个。
     */
    public static void openElectrolysisPool(ServerPlayer player, ElectrolysisCellBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new ElectrolysisPoolMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开磁场取向压机面板</b>。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，客户端读一个。
     */
    public static void openMagneticPress(ServerPlayer player, MagneticPressBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new MagneticPressMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }

    /**
     * <b>给玩家打开分选摇床中控台面板</b>。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，客户端读一个。
     */
    public static void openSortingTable(ServerPlayer player, SortingTableBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(new SimpleMenuProvider((id, inv, p) -> new SortingTableMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }
}
