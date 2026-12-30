/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.block.DirectionalStructurePartBlock;
import com.rog.unit_operations.block.LithographyControllerBlock;
import com.rog.unit_operations.block.LithographyLayout;
import com.rog.unit_operations.block.MachineFePortBlock;
import com.rog.unit_operations.block.MachineItemPortBlock;
import com.rog.unit_operations.block.MachineReservedPortBlock;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.PortExtenderBlock;
import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity;
import com.rog.unit_operations.blockentity.ChemistryPoolBlockEntity;
import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;
import com.rog.unit_operations.blockentity.FuelCellPlantBlockEntity;
import com.rog.unit_operations.blockentity.ComputerCabinetBlockEntity;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;
import com.rog.unit_operations.blockentity.LithographyControllerBlockEntity;
import com.rog.unit_operations.blockentity.MachineFePortBlockEntity;
import com.rog.unit_operations.blockentity.ThermalPowerBlockEntity;
import com.rog.unit_operations.gas.GasHandler;
import com.rog.unit_operations.gas.GasHandlers;
import com.rog.unit_operations.multiblock.MachinePortPlacement;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.PortExtenderChain;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.items.IItemHandler;

/**
 * <b>本模组方块层的能力登记处</b>：
 * 机床（master）的能量 / 流体能力、从方块的块级能量能力、
 * 光刻机 {@code fe_port} 的块级能量能力、通用多方块的标准端口
 * （物品 / 流体 / 气体 / FE 端口 + 拓展接口）、以及<b>竖炉动力端口
 * {@code furnace_power_port} 的块级能量能力</b>（⑥）。
 *
 * <p>🔴 <b>2026-12-27：控制器 / 中控台 / 池终端本体的能力登记全部删除</b>
 * （原 ⑤ 的 19 站四条 + 原 {@code ModPoolBlockEntities.registerCapabilities}）。
 * 新一系 V5 起所有机器（19 站 + 两池 + 气体机 …）都只能从标准端口进出，
 * 端口 provider 反查控制器 BE 调它自己的处理器；控制器方块本身不交任何能力
 * （否则漏斗 / 管道 / 连接器能贴着控制器绕过端口，玉也会把终端显示成容器）。
 *
 * <h2>🔴 为什么它单独一个类</h2>
 * 能力走的是 {@code RegisterCapabilitiesEvent}（mod 总线上的<b>事件</b>），
 * 而不属于 {@code DeferredRegister} 家族。单列一类，由 {@code UnitOperations}
 * 显式挂到 mod 总线上，于是「本模组注册了什么」的答案仍然只有一处。
 *
 * <h2>🔴 用 NeoForge 标准能力，不 import createaddition 的类</h2>
 * 用户裁定「创想附加的电力逻辑就行」，而它用的就是
 * {@code net.neoforged.neoforge.energy.IEnergyStorage}。兼容靠同一个标准接口达成，
 * 不是靠编译期耦合。
 *
 * <h2>⚠️ 本版不注册机床的物品能力、也不注册任何控制器的能力</h2>
 * 机床没有 {@code Capabilities.ItemHandler} 的注册 ⇒ 漏斗 / 溜槽 / 机械臂塞不进也抽不走。
 * 那是刻意的边界（见 {@code MachineToolBlockEntity} 的类 javadoc）。
 * 多方块机器一律走标准端口（⑦/⑧/⑨/⑧b），控制器本体恒无能力。
 *
 * <h2>🔴 从方块那条块级能量能力（含 2026-10-04 的更正）</h2>
 * 机床的 11 个从方块（{@code MACHINE_TOOL_PART} / {@code LATHE_PART}）没有 BE，
 * 用 {@code registerBlock} 把从方块上的问询转给 master 的 BE（provider 返回 master BE
 * <b>自己那一个</b>蓄电罐，不是新造一个）。
 *
 * <p>🔴 <b>更正（留沿革，2026-10-04）</b>：本段原文写
 * 「连接器贴在从方块上时，若只有 master 那条 BE 级注册，问到的是空」
 * —— <b>那句话是假的</b>。反汇编核实：创想附加 1.7.2 的
 * {@code ConnectorMode.test(Level, BlockPos, Direction)} <b>第一件事就是
 * {@code level.getBlockEntity(pos)}，为 null 直接 {@code return None}</b>
 * —— <b>根本走不到能力查询这一步</b>。
 * ⇒ 这一行 {@code registerBlock} 的作用是：让玩家<b>手动</b>把连接器切成
 * {@code Push} 时能连通；它<b>从不修复自动模式</b>。
 * <b>自动模式的唯一前提是那一格有 BE</b> —— 光刻机的 {@code fe_port} 已补一个薄 BE
 * （{@link com.rog.unit_operations.block.FePortBlock} /
 * {@link com.rog.unit_operations.blockentity.FePortBlockEntity}）。
 * <p>⚠️ <b>机床的从方块仍是这个毛病</b>（手动 Push 能用、自动模式恒 {@code None}）
 * —— 用户只选了修 {@code fe_port}，机床那批<b>已知缺口，未修</b>。
 */
public final class ModBlockCapabilities {

    /** 工具类，不许实例化。 */
    private ModBlockCapabilities() {
    }

    /**
     * 把本模组方块的能力登记到 {@code RegisterCapabilitiesEvent} 上。
     * <b>由 {@code UnitOperations} 挂一次</b>（mod 总线）。
     *
     * @param event 能力注册事件（mod 总线）
     */
    public static void register(RegisterCapabilitiesEvent event) {
        // ⑩ 计算设备新架构 v6（2026-12-28）—— FE 隔离：
        //    · 只有 computer_cabinet_psu 注册【只进不出】的 FE 能力（外部 FE 接电 → 600 W/台）；
        //    · 只有 computer_card_reader 注册物品输入/输出视图（空白卡进 / 废卡出，代理归属终端卡槽）；
        //    · 终端 / 其它 5 种柜机 / 接线柱 零能力；数据线 data_cable 不带 FE。
        event.registerBlock(
                Capabilities.EnergyStorage.BLOCK,
                (level, pos, state, be, side) ->
                        be instanceof ComputerCabinetBlockEntity cab ? cab.energyStorageView() : null,
                ModComputerBlocks.PSU.get());
        event.registerBlock(
                Capabilities.ItemHandler.BLOCK,
                (level, pos, state, be, side) ->
                        be instanceof ComputerCabinetBlockEntity cab ? cab.readerItemView() : null,
                ModComputerBlocks.READER.get());
        // ①~③ 2026-12-28 机床 / 车床重置：旧 3×2×2 machine_tool / lathe 的 master 能量 / 流体
        //    BE 级能力与从方块块级能量能力随旧方块整体退役。新一系 v5 两台机器
        //    （lathe / machine_tool）改走标准端口 + 共用 machine_recipe 中控台
        //    （GasMachineBlockEntity），能力全部经 ⑦/⑧/⑨ 的端口 provider 暴露。

        // ④ 光刻机的电气接口（fe_port）—— 电只从这一格、且只从【朝外那一面】进。
        //    🔴 控制器（control_panel）的 BE【不】单独注册能量能力 —— 否则连接器
        //       贴在控制器任何一面都能充，违背用户口径「从背面进」。
        //    🔸 2026-10-04：fe_port 现在挂了「存在性 BE」（FePortBlockEntity）——
        //       这是创想附加连接器【自动模式】的前提（ConnectorMode.test 先要 BE）。
        //       本 provider 仍按【方块】注册、面门控不变；那个 BE 不参与能力。
        event.registerBlock(
                Capabilities.EnergyStorage.BLOCK,
                ModBlockCapabilities::energyOfFePort,
                ModStructureBlocks.byId("fe_port").get());

        // ⑤ 🔴 2026-12-27：19 个工位中控台（ModProcessStations.BE）的 BE 级能力登记【全部删除】。
        //    新一系 V5 起 19 站都是多方块机器：中控台只是控制器，物品 / 流体 / 能量 / 气体
        //    一律只能从标准端口进（item_input_port / item_output_port / machine_fluid_port /
        //    machine_gas_port / machine_fe_port），由 ⑦/⑧/⑨ 的端口 provider 直接调用控制器
        //    BE 的方法（exposedItems / getFluidHandler / getEnergyStorage / getFluidHandler）。
        //    控制器本体再挂能力会：① 漏斗 / 管道 / 连接器直接贴在控制器上绕过端口；
        //    ② 玉（Jade）按通用能力探测把中控台显示成「容器 + 4B 液罐」。
        //    与 {@link com.rog.unit_operations.multiblock.MultiblockController} 的
        //    「控制器本身不暴露物品 / FE 能力」同一条纪律。

        // ⑦ 通用多方块物品端口（2026-11-24 试点）—— 输入口只进、输出口只出。
        //    🔴 按【方块】注册：两个物品口都没有 BE，能力是「反查控制器 → 交它的槽视图」。
        //    漏登记的症状是静默的：漏斗 / 溜槽贴上去「就是不连」，不崩溃、不报错。
        //    🔸 分两次登记（而不是一次传两个方块）：NeoForge 的 registerBlock 重载
        //       在不同小版本里对 varargs 的推断不一致，分两次最稳。
        event.registerBlock(
                Capabilities.ItemHandler.BLOCK,
                ModBlockCapabilities::itemHandlerOfMachinePort,
                ModMachinePorts.ITEM_IN_BLOCK.get());
        event.registerBlock(
                Capabilities.ItemHandler.BLOCK,
                ModBlockCapabilities::itemHandlerOfMachinePort,
                ModMachinePorts.ITEM_OUT_BLOCK.get());

        // ⑧ 通用多方块 FE 端口 —— 只在朝外那一面（FACING）暴露控制器的蓄电罐。
        //    🔴 用 registerBlockEntity：它有一个「存在性 BE」（连接器自动模式的前提），
        //       但 BE 本身不存电量，provider 实时反查控制器。
        event.registerBlockEntity(
                Capabilities.EnergyStorage.BLOCK,
                ModMachinePorts.FE_BE.get(),
                ModBlockCapabilities::energyOfMachineFePort);

        // ⑧b 拓展接口（port_extender，2026-12-26）—— 无状态转发器：贴在标准端口朝外面外侧，
        //     把宿主四类能力原样转出去（背面 1 面恒 null、其余 5 面可查）。
        //     🔴 按【方块】注册四次（四种能力各一条，分四次调用避免 varargs 推断差异）：
        //        物品 / 流体 / 气体 / 能量。拓展接口自己的存在性 BE 不参与能力。
        //     🔴 隔离：provider 先按纯类 PortExtenderChain 解析宿主链，再按宿主类别分派到
        //        宿主自己的 provider（贴流体口时物品 / 气体 / FE 恒 null；反之亦然）。
        //     🔴 不认 machine_stress_port / 旧竖炉 furnace_*_port / 旧池专用口 ——
        //        白名单唯一真值点在 PortExtenderChain#cellForBlockPath。
        event.registerBlock(
                Capabilities.ItemHandler.BLOCK,
                ModBlockCapabilities::itemHandlerOfPortExtender,
                ModPortExtender.BLOCK.get());
        event.registerBlock(
                Capabilities.FluidHandler.BLOCK,
                ModBlockCapabilities::fluidHandlerOfPortExtender,
                ModPortExtender.BLOCK.get());
        event.registerBlock(
                GasHandlers.GAS_HANDLER,
                ModBlockCapabilities::gasHandlerOfPortExtender,
                ModPortExtender.BLOCK.get());
        event.registerBlock(
                Capabilities.EnergyStorage.BLOCK,
                ModBlockCapabilities::energyOfPortExtender,
                ModPortExtender.BLOCK.get());

        // ⑨ 标准流体 / 气体端口（2026-12-26）—— 两件都是无 BE 的结构口（MachineReservedPortBlock），
        //    按【方块】注册：只在朝外那一面（FACING）交出控制器自己的处理器。
        //    🔴 隔离：machine_fluid_port 只登记 Capabilities.FluidHandler.BLOCK、
        //       machine_gas_port 只登记我们自己的 GasHandlers.GAS_HANDLER ——
        //       两侧互不登记，Create 流体管看不见气体口，气体管也不会经流体能力接上流体口。
        //    🔴 旧池专用口（chem_pool_* / electro_pool_*）不登记：它们不再出现在任何 v4 spec。
        for (var block : ModMachineReservedPorts.ALL_BLOCKS) {
            String path = block.getId().getPath();
            if ("machine_fluid_port".equals(path)) {
                event.registerBlock(
                        Capabilities.FluidHandler.BLOCK,
                        ModBlockCapabilities::fluidHandlerOfMachineFluidPort,
                        block.get());
            } else if ("machine_gas_port".equals(path)) {
                event.registerBlock(
                        GasHandlers.GAS_HANDLER,
                        ModBlockCapabilities::gasHandlerOfMachineGasPort,
                        block.get());
            }
        }
    }

    // ── 通用多方块端口的能力 provider ──────────────────────────────────────

    /**
     * <b>物品端口 → 控制器的输入 / 输出槽视图</b>。
     *
     * <p>🔴 面门控：只有端口朝外那一面（{@code FACING}）交能力。否则漏斗可以贴在
     * 端口内侧（从机体内部）把料塞进输入口 / 把产物抽走，等于端口不设防。
     * <p>🔴 反查走 {@link MachinePortPlacement#findController}（布局表一次减法），
     * 不扫描。找不到控制器 ⇒ {@code null}（端口还没接上机器）。
     *
     * @param level 世界
     * @param pos   端口位置
     * @param state 端口状态（读 FACING）
     * @param be    恒 null（物品口没有 BE）
     * @param side  被问的那一面
     * @return 控制器的单向槽视图；面不对 / 反查不到 ⇒ null
     */
    private static IItemHandler itemHandlerOfMachinePort(Level level, BlockPos pos,
                                                         BlockState state, BlockEntity be,
                                                         Direction side) {
        if (level == null || side == null
                || !(state.getBlock() instanceof MachineItemPortBlock port)
                || !state.hasProperty(MachineItemPortBlock.FACING)
                || state.getValue(MachineItemPortBlock.FACING) != side) {
            return null;
        }
        // 🔴 用端口自己的 FACING 做一次减法（MachinePorts.controllerFromPort），
        //    不遍历 4 个整机朝向 —— 放反的端口反查不到控制器，能力自然不接通。
        MachinePortPlacement.Found found = MachinePortPlacement.findControllerByFacing(
                level, pos, port.role(), state.getValue(MachineItemPortBlock.FACING));
        if (found == null) {
            return null;
        }
        // 🔴 未成型 ⇒ 不接物品口（与 FE / 气 / 液口同口径：结构不完整不吞吐物品）。
        if (!found.controller().isStructureFormed()) {
            return null;
        }
        // 角色 → 槽视图的唯一分派；不要在这里再判断「输入 / 输出」之外的第三种角色
        // （构造期已限制 MachineItemPortBlock 只能是 ITEM_IN / ITEM_OUT）。
        return port.role() == MachineRole.ITEM_IN
                ? found.controller().inputItems()
                : found.controller().outputItems();
    }

    /**
     * <b>FE 端口 → 控制器的蓄电罐</b>。
     *
     * <p>🔴 只从 {@code FACING} 那一面暴露；端口不当电池、不 new 新罐子
     * （与 {@link #energyOfFurnacePort} 同一纪律）。
     * <p>🔴 归属校验在 {@link MachinePortPlacement#findController}：
     * 反推出的控制器必须是同一份布局实例且朝向吻合，避免两台机器挨着时串电。
     *
     * @param be   端口的存在性 BE
     * @param side 被问的那一面
     * @return 控制器的蓄电罐；面不对 / 反查不到 ⇒ null
     */
    private static IEnergyStorage energyOfMachineFePort(MachineFePortBlockEntity be,
                                                        Direction side) {
        if (be == null || side == null) {
            return null;
        }
        BlockState state = be.getBlockState();
        if (!(state.getBlock() instanceof MachineFePortBlock)
                || !state.hasProperty(MachineFePortBlock.FACING)
                || state.getValue(MachineFePortBlock.FACING) != side) {
            return null;
        }
        Level level = be.getLevel();
        if (level == null) {
            return null;
        }
        MachinePortPlacement.Found found = MachinePortPlacement.findControllerByFacing(
                level, be.getBlockPos(), MachineRole.FE,
                state.getValue(MachineFePortBlock.FACING));
        if (found == null) {
            return null;
        }
        // 🔴 未成型 ⇒ 不接受 FE（用户口径「未成型不加工、不吃电/应力」）。
        //    成型后同一个 BE 的蓄电罐才对外可见；端口自己不缓存电量。
        if (!found.controller().isStructureFormed()) {
            return null;
        }
        // 🔴 2026-12-29 电力接口上限提升（预览/电力连接器-20261229/design.md §6）：
        //    单口最大抽取上限口径 = 65,536 FE/t（MachineFePortBlock.FE_PORT_CAP）。
        //    cappedView 只给源侧蓄电罐（GeneratorEnergyStorage，canExtract）包一层 FePortCapStorage：
        //    每刻合计 ≤ min(源自身 maxExtract, 65,536)（火电 8,192 行为不变），同一端口多连接器共享额度；
        //    FePortCapStorage 只是 IEnergyStorage 视图（不 extends EnergyStorage、不缓存电量）。
        //    🔴 2026-12-29 紧急修复：纯受电罐（MachineEnergyStorage，只进不出）/ null（GAP-3）
        //    在 cappedView 里原样返回 —— 否则 FePortCapStorage 的 receiveEnergy=0 / canReceive=false
        //    会把所有机器的 FE 入口整死。
        return be.cappedView(found.controller().energyStorage());
    }

    /**
     * <b>光刻机 fe_port 的块级能量 provider</b> —— 把控制器那一格的蓄电罐交出去，
     * <b>但只在 fe_port 朝外那一面（它的 {@code FACING} 指向的那面）</b>。
     *
     * <p>🔴 <b>不扫描</b>：fe_port 的特征面朝外（＝整台背面法线），故
     * {@code machineFacing = fe_port 朝向的反向}，再从纯类
     * {@link LithographyLayout#worldOffset} 用 fe_port 那一格的相对偏移
     * <b>一次减法</b>推回控制器位置（与 {@code energyStorageOfPart} 同一形态）。
     * <p>🔴 <b>校验归属</b>：推出来的那一格必须<b>真的是</b> {@code control_panel}
     * 且它的朝向 == 推出的整机朝向，否则返回 null（两台机器挨着时不误连别人的电）。
     * <p>🔸 2026-11-22 竖炉两路都做成基座结构格（FE {@code (0,0,0)}、应力另一角），
     * {@code fe_port} 保持光刻机专用，不转交任何工位的蓄电罐。
     *
     * @param level 世界
     * @param pos   fe_port 自己的位置
     * @param state fe_port 自己的状态（要用它的 FACING）
     * @param be    那一格的 BE（2026-10-04 起 {@code fe_port} 有「存在性 BE」；
     *              本 provider 不用它，能力仍按方块注册、面门控在下面）
     * @param side  被问的那一面；只有 == 朝外那一面（{@code FACING}）才暴露
     * @return 控制器的蓄电罐；面不对 / 推不出控制器时返回 null
     */
    private static IEnergyStorage energyOfFePort(Level level, BlockPos pos, BlockState state,
                                                 BlockEntity be, Direction side) {
        if (level == null || side == null || !state.hasProperty(DirectionalStructurePartBlock.FACING)) {
            return null;
        }
        Direction facing = state.getValue(DirectionalStructurePartBlock.FACING);
        // 只有朝外那一面暴露 FE。
        if (side != facing) {
            return null;
        }
        // 🔸 2026-11-22 竖炉改用基座 furnace_power_port；fe_port 退回光刻机专用，
        //    不再扫描相邻工位转交蓄电罐（否则竖炉会留下第二条供电路径）。
        int fePortFacing = PoolGeometry.facingIndexFrom2D(facing.get2DDataValue());
        int machineFacing = LithographyLayout.machineFacingFromFePortFacing(fePortFacing);
        int[] o = LithographyLayout.worldOffset(LithographyLayout.fePortCell(), machineFacing);
        BlockPos controllerPos = pos.offset(-o[0], -o[1], -o[2]);
        // 未加载区块不查（Level.getBlockState 在 1.21.1 会同步加载 / 生成区块）。
        if (!level.isLoaded(controllerPos)) {
            return null;
        }
        BlockState controllerState = level.getBlockState(controllerPos);
        if (!(controllerState.getBlock() instanceof LithographyControllerBlock)
                || !controllerState.hasProperty(DirectionalStructurePartBlock.FACING)) {
            return null;
        }
        if (PoolGeometry.facingIndexFrom2D(
                controllerState.getValue(DirectionalStructurePartBlock.FACING).get2DDataValue())
                != machineFacing) {
            return null;
        }
        if (level.getBlockEntity(controllerPos) instanceof LithographyControllerBlockEntity controller) {
            return controller.getEnergyStorage();
        }
        // ⚠️ 不许在这里造一个新罐子顶上（同其它 provider）。
        return null;
    }

    // ── 标准流体 / 气体端口（machine_fluid_port / machine_gas_port）──────────

    /**
     * <b>标准流体端口 → 控制器的流体处理器</b>（2026-12-26）。
     *
     * <p>🔴 面门控：只在端口朝外那一面（{@code FACING}）交能力；其它面 / {@code side == null}
     * ⇒ {@code null}。
     * <p>🔴 角色：{@code machine_fluid_port} 同时用于 {@link MachineRole#FLUID_IN} 与
     * {@link MachineRole#FLUID_OUT} 两格 ⇒ 依次尝试两个角色反查（{@link MachinePortPlacement#findControllerByFacing}）；
     * 反查命中的那一格必须确实是 machine_fluid_port 方块（布局角色唯一性保证），
     * 且控制器已成型（{@code isStructureFormed()}）。
     * <p>🔴 不 new 新罐：按控制器实际类型分派到它<b>自己</b>的处理器 ——
     * <ul>
     *   <li>{@link ProcessStationBlockEntity}（19 工位）→ {@code getFluidHandler(null)}
     *       （= 唯一 {@code tank}，与控制器自身登记在 {@code ModProcessStations.BE}
     *       上的 {@code getFluidHandler(side)} 是同一个罐）；</li>
     *   <li>{@link ChemistryPoolBlockEntity}（化学池新 BE）→
     *       {@link ChemistryPoolBlockEntity#getFluidPortCapability()}：液体端口独立视图
     *       （{@code fill} → 液体输入罐、{@code drain} → 液体输出罐；拒气体、拒非原料）；</li>
     *   <li>{@link ChemicalReactionPoolBlockEntity}（电解池终端，含子类）→
     *       {@link ChemicalReactionPoolBlockEntity#getCombinedCapability()}：
     *       {@code fill} → 输入罐、{@code drain} → 产物罐（电解池 = 副产碱液罐）；</li>
     *   <li>其它控制器类型 → {@code null}。</li>
     * </ul>
     */
    private static IFluidHandler fluidHandlerOfMachineFluidPort(Level level, BlockPos pos,
                                                               BlockState state, BlockEntity be,
                                                               Direction side) {
        if (level == null || side == null
                || !(state.getBlock() instanceof MachineReservedPortBlock)
                || !state.hasProperty(MachineReservedPortBlock.FACING)
                || state.getValue(MachineReservedPortBlock.FACING) != side) {
            return null;
        }
        MachinePortPlacement.Found found = null;
        MachineRole foundRole = null;
        for (MachineRole role : new MachineRole[] {MachineRole.FLUID_IN, MachineRole.FLUID_OUT}) {
            MachinePortPlacement.Found candidate = MachinePortPlacement.findControllerByFacing(
                    level, pos, role, side);
            if (candidate != null && "unit_operations:machine_fluid_port"
                    .equals(candidate.spec().expectedId(candidate.portCell()))) {
                found = candidate;
                foundRole = role;
                break;
            }
        }
        if (found == null || !found.controller().isStructureFormed()) {
            return null;
        }
        if (found.controller() instanceof ProcessStationBlockEntity station) {
            // 2026-12-29 GAP-1：按角色窄化 —— FLUID_IN 只进不出且只收本站配方需要的流体
            // （同一本账 = 工位唯一 tank）；工位没有 FLUID_OUT ⇒ 该角色返回 null。
            return station.getFluidPortCapability(foundRole);
        }
        if (found.controller() instanceof ChemistryPoolBlockEntity pool) {
            // 2026-12-29 GAP-2：按角色窄化 —— FLUID_IN 只看进液罐 / FLUID_OUT 只看产液罐。
            return pool.getFluidPortCapability(foundRole);
        }
        if (found.controller() instanceof ChemicalReactionPoolBlockEntity pool) {
            // 2026-12-29 GAP-2：按角色窄化 —— FLUID_IN 只看输入罐 / FLUID_OUT 只看产物罐
            // （电解池 = 副产碱液罐）。
            return pool.getFluidPortCapability(foundRole);
        }
        if (found.controller() instanceof GasMachineBlockEntity gasMachine) {
            // 2026-12-26 气体机器第二批（蒸汽重整炉 FLUID_IN）；2026-12-28 终局奇观扩到
            // 2 进液罐 + 2 出液罐：按端口角色窄化 —— FLUID_IN 口只能灌、FLUID_OUT 口只能抽。
            // 同一本账，不 new 罐。
            if (foundRole == null) {
                return gasMachine.getFluidPortCapability();
            }
            return gasMachine.getFluidPortCapability(foundRole);
        }
        if (found.controller() instanceof ThermalPowerBlockEntity thermalPower) {
            // 2026-12-29 火力发电机组（FLUID_IN 单口分流）：同一口按流体种类灌进
            // 水罐（只认 minecraft:water）或液体燃料罐（只认 createaddition:liquid_burning
            // 配方流体）；只进不出；无 FLUID_OUT ⇒ 该角色返回 null。同一本账，不 new 罐。
            return thermalPower.getFluidPortCapability(foundRole);
        }
        if (found.controller() instanceof FuelCellPlantBlockEntity fuelCell) {
            // 2026-12-29 氢氧燃料电池发电机组：FLUID_OUT 只出副产水（minecraft:water）；
            // 没有 FLUID_IN ⇒ 该角色返回 null。同一本账，不 new 罐。
            return fuelCell.getFluidPortCapability(foundRole);
        }
        return null;
    }

    /**
     * <b>标准气体端口 → 控制器的 {@link GasHandler}</b>（2026-12-26）。
     *
     * <p>🔴 面门控同上：只有 {@code side == FACING} 才交出；反查 {@link MachineRole#GAS}
     * （{@link MachinePortPlacement#findControllerByFacing}），命中格必须确实是
     * machine_gas_port 方块，且控制器已成型。
     * <p>🔴 按控制器类型分派（与既有气体登记同一本账）：
     * <ul>
     *   <li>{@link ProcessStationBlockEntity}（氧化炉 / 蚀刻 / 去胶）→
     *       {@code GasHandlers.of(station.getFluidHandler(side))} —— 与 ⑤b 给工位登记的
     *       {@code GasHandlers.of(be.getFluidHandler(side))} 同一个罐；</li>
     *   <li>{@link ChemistryPoolBlockEntity}（化学池新 BE）→
     *       {@code GasHandlers.of(pool.getGasPortCapability())} —— 气体端口独立视图
     *       （{@code fill} → 气体输入罐、{@code drain} → 气体输出罐；拒液体、拒非纯气体原料）；</li>
     *   <li>{@link ElectrolysisCellBlockEntity}（电解池）→
     *       {@code GasHandlers.of(cell.getGasPortCapability())} —— 气体端口独立视图
     *       （{@code fill} 拒收、{@code drain} 只从池内 {@code gasTank} 抽；2026-12-28
     *       弃用气体收集室后由标准气体口直接接自建管网）；</li>
     *   <li>{@link ChemicalReactionPoolBlockEntity}（旧化学反应池终端）→
     *       {@code GasHandlers.of(pool.getCombinedCapability())}（保留兜底）；</li>
     *   <li>其它控制器类型 → {@code null}。</li>
     * </ul>
     * <p>🔴 只登记 {@code GasHandlers.GAS_HANDLER}，<b>不</b>登记
     * {@code Capabilities.FluidHandler.BLOCK} ⇒ 气体管 / Create 流体管互不相通。
     */
    private static GasHandler gasHandlerOfMachineGasPort(Level level, BlockPos pos,
                                                         BlockState state, BlockEntity be,
                                                         Direction side) {
        if (level == null || side == null
                || !(state.getBlock() instanceof MachineReservedPortBlock)
                || !state.hasProperty(MachineReservedPortBlock.FACING)
                || state.getValue(MachineReservedPortBlock.FACING) != side) {
            return null;
        }
        MachinePortPlacement.Found found = MachinePortPlacement.findControllerByFacing(
                level, pos, MachineRole.GAS, side);
        if (found == null || !found.controller().isStructureFormed()) {
            return null;
        }
        if (!"unit_operations:machine_gas_port".equals(
                found.spec().expectedId(found.portCell()))) {
            return null;
        }
        if (found.controller() instanceof ProcessStationBlockEntity station) {
            // 2026-12-29 GAP-1：气体口与液体口共用同一只 tank —— 只进不出 + 只收本站配方气体。
            return GasHandlers.of(station.getGasPortCapability());
        }
        if (found.controller() instanceof ChemistryPoolBlockEntity pool) {
            return GasHandlers.of(pool.getGasPortCapability());
        }
        if (found.controller() instanceof GasMachineBlockEntity gasMachine) {
            // 2026-12-26 气体机器：双向组合口 —— fill → 进气罐（2×4000，只收
            // 本机配方认得的原料）、drain → 出气罐（2×4000，只出；第二批扩到 2 罐支持多气体输出）。
            return GasHandlers.of(gasMachine.getGasPortCapability());
        }
        if (found.controller() instanceof ElectrolysisCellBlockEntity cell) {
            // 2026-12-28：电解池产气只走 gasTank（只出不进），不再经收集室。
            return GasHandlers.of(cell.getGasPortCapability());
        }
        if (found.controller() instanceof FuelCellPlantBlockEntity fuelCell) {
            // 2026-12-29 氢氧燃料电池发电机组：双 GAS 口按端口格号区分 ——
            // GAS_H2（格 1）只收纯 unit_operations:hydrogen、GAS_O2（格 5）只收纯
            // unit_operations:oxygen；两罐都只进不出。同一本账，不 new 罐。
            return GasHandlers.of(fuelCell.getGasPortCapability(found.portCell()));
        }
        if (found.controller() instanceof ChemicalReactionPoolBlockEntity pool) {
            return GasHandlers.of(pool.getCombinedCapability());
        }
        return null;
    }

    // ── 拓展接口（port_extender）的能力转发（2026-12-26）─────────────────────
    //
    // 🔴 设计要点（为什么这样分四个入口 + 一个共享解析）
    //   1) 门控在拓展接口自身：side == null 或 side == 背面（FACING 的反向）⇒ 恒 null；
    //      其余 5 面（正面 + 东/西/上/下）才进入宿主链解析。
    //   2) 宿主链解析走纯类 PortExtenderChain（零 MC import，离线自测）；本类只提供
    //      「Level → Cell/facing」的薄适配器。
    //   3) 链尾必须是五类标准端口之一且与拓展接口同朝向；到达宿主后，按宿主类别直接
    //      调用宿主自己的 provider（与 level.getCapability 命中宿主登记的是同一方法），
    //      并把宿主的 FACING（= 拓展接口 FACING）作为被问面传进去。
    //      隔离天然成立：宿主是流体口时物品 / 气体 / FE 入口在类别分派处就返回 null。
    //   4) 每次问询实时解析、不缓存、不 new 罐、不 new 控制器 —— 机器拆掉 / 改朝向 /
    //      未成型时宿主 provider 自己返回 null，拓展接口随之 null。

    /**
     * <b>拓展接口的背面门控 + 宿主链解析</b>。
     *
     * <p>🔴 {@code side == null}（无面查询）或 {@code side == FACING.getOpposite()}（背面，
     * 贴宿主那一面）⇒ 不解析、直接 {@code null}，避免从宿主那一侧「穿墙」回灌。
     * 其余 5 面交给 {@link PortExtenderChain#resolve} 沿背面走：
     * 同朝向拓展接口可级联，链尾必须是同朝向的五类标准端口，否则 {@code null}。
     *
     * @return 命中的宿主（含世界坐标 / 类别 / 朝向）；未命中 ⇒ {@code null}
     */
    private static PortExtenderChain.Host resolvePortExtenderHost(Level level, BlockPos pos,
                                                                  BlockState state,
                                                                  Direction side) {
        if (level == null || pos == null || state == null || side == null
                || !(state.getBlock() instanceof PortExtenderBlock)
                || !state.hasProperty(PortExtenderBlock.FACING)) {
            return null;
        }
        Direction facing = state.getValue(PortExtenderBlock.FACING);
        // 🔴 背面门控：贴宿主那一面恒 null（side == null 已在上面挡掉）。
        if (side == facing.getOpposite()) {
            return null;
        }
        return PortExtenderChain.resolve(new ExtenderChainWorld(level),
                pos.getX(), pos.getY(), pos.getZ(), MachinePortPlacement.facingIndex(facing));
    }

    /**
     * <b>拓展接口 → 物品能力</b>：仅当链尾宿主是 {@code item_input_port} /
     * {@code item_output_port} 时转发宿主的单向槽视图。
     * <p>按宿主类别分派（隔离）：宿主是流体 / 气体 / FE 口时恒 {@code null}。
     */
    private static IItemHandler itemHandlerOfPortExtender(Level level, BlockPos pos,
                                                          BlockState state, BlockEntity be,
                                                          Direction side) {
        PortExtenderChain.Host host = resolvePortExtenderHost(level, pos, state, side);
        if (host == null
                || (host.kind() != PortExtenderChain.Cell.ITEM_IN
                        && host.kind() != PortExtenderChain.Cell.ITEM_OUT)) {
            return null;
        }
        BlockPos hostPos = new BlockPos(host.x(), host.y(), host.z());
        // 宿主的朝外面 = 宿主 FACING（解析器已保证 == 拓展接口 FACING）。
        return itemHandlerOfMachinePort(level, hostPos, level.getBlockState(hostPos), null,
                MachinePortPlacement.facing(host.facing()));
    }

    /**
     * <b>拓展接口 → 流体能力</b>：仅当链尾宿主是 {@code machine_fluid_port} 时
     * 转发宿主的 {@link IFluidHandler}（与端口自身同一本账）。
     */
    private static IFluidHandler fluidHandlerOfPortExtender(Level level, BlockPos pos,
                                                            BlockState state, BlockEntity be,
                                                            Direction side) {
        PortExtenderChain.Host host = resolvePortExtenderHost(level, pos, state, side);
        if (host == null || host.kind() != PortExtenderChain.Cell.FLUID) {
            return null;
        }
        BlockPos hostPos = new BlockPos(host.x(), host.y(), host.z());
        return fluidHandlerOfMachineFluidPort(level, hostPos, level.getBlockState(hostPos), null,
                MachinePortPlacement.facing(host.facing()));
    }

    /**
     * <b>拓展接口 → 气体能力</b>：仅当链尾宿主是 {@code machine_gas_port} 时
     * 转发宿主的 {@link GasHandler}（只走自建气体能力，不混流体能力）。
     */
    private static GasHandler gasHandlerOfPortExtender(Level level, BlockPos pos,
                                                       BlockState state, BlockEntity be,
                                                       Direction side) {
        PortExtenderChain.Host host = resolvePortExtenderHost(level, pos, state, side);
        if (host == null || host.kind() != PortExtenderChain.Cell.GAS) {
            return null;
        }
        BlockPos hostPos = new BlockPos(host.x(), host.y(), host.z());
        return gasHandlerOfMachineGasPort(level, hostPos, level.getBlockState(hostPos), null,
                MachinePortPlacement.facing(host.facing()));
    }

    /**
     * <b>拓展接口 → FE 能力</b>：仅当链尾宿主是 {@code machine_fe_port} 时
     * 转发控制器的蓄电罐（实时反查、未成型 / 反查不到 ⇒ {@code null}、不 new 罐）。
     *
     * <p>宿主的 FE 能力登记在它的存在性 BE 上（{@code energyOfMachineFePort}），
     * 这里取同一格的 BE 并调用同一 provider（与 {@code level.getCapability} 等价）。
     */
    private static IEnergyStorage energyOfPortExtender(Level level, BlockPos pos,
                                                       BlockState state, BlockEntity be,
                                                       Direction side) {
        PortExtenderChain.Host host = resolvePortExtenderHost(level, pos, state, side);
        if (host == null || host.kind() != PortExtenderChain.Cell.FE) {
            return null;
        }
        BlockPos hostPos = new BlockPos(host.x(), host.y(), host.z());
        if (level.getBlockEntity(hostPos) instanceof MachineFePortBlockEntity fePort) {
            return energyOfMachineFePort(fePort, MachinePortPlacement.facing(host.facing()));
        }
        return null;
    }

    /**
     * <b>{@code Level} → {@link PortExtenderChain.World} 的薄适配器</b>。
     *
     * <p>每次能力问询 new 一个（只持有一个 {@code Level} 引用 + 一个复用的
     * {@code MutableBlockPos}），不缓存世界状态；解析到的宿主位置由纯类返回。
     */
    private static final class ExtenderChainWorld implements PortExtenderChain.World {

        private final Level level;
        private final BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();

        ExtenderChainWorld(Level level) {
            this.level = level;
        }

        @Override
        public PortExtenderChain.Cell cellAt(int x, int y, int z) {
            cursor.set(x, y, z);
            // 未加载区块不查（Level.getBlockState 在 1.21.1 会同步加载 / 生成区块）。
            if (!level.isLoaded(cursor)) {
                return PortExtenderChain.Cell.OTHER;
            }
            return extenderChainCell(level.getBlockState(cursor));
        }

        @Override
        public int facingAt(int x, int y, int z) {
            cursor.set(x, y, z);
            if (!level.isLoaded(cursor)) {
                return -1;
            }
            BlockState state = level.getBlockState(cursor);
            return state.hasProperty(PortExtenderBlock.FACING)
                    ? MachinePortPlacement.facingIndex(state.getValue(PortExtenderBlock.FACING)) : -1;
        }
    }

    /**
     * <b>方块状态 → 链格类别</b>。
     *
     * <p>先按类粗筛：只有拓展接口与标准端口所属的方块类才会去查注册名；
     * 白名单唯一真值点在 {@link PortExtenderChain#cellForBlockPath(String)}。
     * <p>🔴 不认的方块（{@code machine_stress_port}、旧竖炉 {@code furnace_*_port}、
     * 旧池专用口……）在粗筛处直接 {@code OTHER}（链断）。
     */
    private static PortExtenderChain.Cell extenderChainCell(BlockState state) {
        Block block = state.getBlock();
        if (!(block instanceof PortExtenderBlock)
                && !(block instanceof MachineItemPortBlock)
                && !(block instanceof MachineFePortBlock)
                && !(block instanceof MachineReservedPortBlock)) {
            return PortExtenderChain.Cell.OTHER;
        }
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(block);
        if (!"unit_operations".equals(id.getNamespace())) {
            return PortExtenderChain.Cell.OTHER;
        }
        return PortExtenderChain.cellForBlockPath(id.getPath());
    }
}
