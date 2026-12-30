/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ThermalPowerConsoleBlock;
import com.rog.unit_operations.blockentity.ThermalPowerBlockEntity;
import com.rog.unit_operations.menu.ThermalPowerMenu;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>火力发电机组（{@code thermal_power_unit}）注册表</b> —— 1 个方块 +
 * 1 个方块物品 + 1 个 BE 类型 + 1 个菜单类型（2026-12-29 用户裁定后精简）。
 *
 * <ul>
 *   <li>{@code machine_console_thermal_power_unit} —— 中控台（控制器，{@link ThermalPowerConsoleBlock}
 *       + {@link ThermalPowerBlockEntity}）；</li>
 * </ul>
 *
 * <h2>🔴 2026-12-29 用户裁定：取消燃烧室拓建 + 复用旧 FE 口</h2>
 * <ul>
 *   <li>不再注册 {@code combustion_chamber}（并炉倍率固定 S = 128，见
 *       {@code ThermalPowerBalance.POWER_MULTIPLIER}）；</li>
 *   <li>不再注册 {@code machine_power_out_port}：FE 输出直接走既有蓝色
 *       {@code machine_fe_port}，其 provider（{@code ModBlockCapabilities.energyOfMachineFePort}）
 *       通过 {@code MultiblockController.energyStorage()} 交出的正是本机的
 *       {@code GeneratorEnergyStorage}（只出不进，maxExtract = 8192 FE/t）。</li>
 * </ul>
 *
 * <h2>🔴 顺序：方块 → 物品 → BE 类型</h2>
 * BE 类型的 {@code Builder.of(...)} 读方块句柄，必须在方块注册之后；方块物品的工厂也读
 * 方块句柄（与 {@link ModGasMachines} 同）。
 *
 * <h2>🔴 方块 id 写字符串字面量</h2>
 * 让 {@code 工具/check_lang_keys.py} 能把注册面解析出来并要求两份 lang 齐全；
 * 不要改成局部变量传参（会被 fail-closed 报解析不出）。
 */
public final class ModThermalPower {

    private ModThermalPower() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 菜单类型注册器。 */
    public static final DeferredRegister<MenuType<?>> MENUS =
            DeferredRegister.create(Registries.MENU, UnitOperations.MODID);

    /** 火力发电机组中控台（控制器，固定机器 id {@code thermal_power_unit}）。 */
    public static final DeferredBlock<ThermalPowerConsoleBlock> CONSOLE =
            BLOCKS.register("machine_console_thermal_power_unit",
                    () -> new ThermalPowerConsoleBlock(consoleProperties()));

    /** 中控台物品。 */
    public static final DeferredItem<BlockItem> CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_thermal_power_unit", CONSOLE);

    /** 火力发电机组 BE 类型（只绑定中控台）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ThermalPowerBlockEntity>>
            THERMAL_POWER_BE =
            BE_TYPES.register("thermal_power_unit",
                    () -> BlockEntityType.Builder.of(ThermalPowerBlockEntity::new,
                            CONSOLE.get()).build(null));

    /** 火力发电机组专用面板菜单。 */
    public static final DeferredHolder<MenuType<?>, MenuType<ThermalPowerMenu>> THERMAL_POWER_MENU =
            MENUS.register("thermal_power",
                    () -> IMenuTypeExtension.create(ThermalPowerMenu::new));

    /** 本家族 1 个方块（创造栏 / 自测）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(CONSOLE);

    /** 本家族 1 个物品（创造栏 / 自测）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(CONSOLE_ITEM);

    /** 中控台：完整实心，与既有中控台（ModGasMachines.consoleProperties）逐项一致。 */
    private static BlockBehaviour.Properties consoleProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
        MENUS.register(bus);
    }

    /**
     * <b>给玩家打开火力发电机组专用面板</b>。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，
     * 客户端构造读一个。标题 = 方块名（{@code block.unit_operations.machine_console_thermal_power_unit}）。
     */
    public static void openThermalPower(ServerPlayer player, ThermalPowerBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(
                new SimpleMenuProvider((id, inv, p) -> new ThermalPowerMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }
}
