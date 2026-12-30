/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.SolarPvPlantConsoleBlock;
import com.rog.unit_operations.blockentity.SolarPvPlantBlockEntity;
import com.rog.unit_operations.menu.SolarPvPlantMenu;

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
 * <b>太阳能光伏电站（{@code solar_pv_plant}）注册表</b> —— 1 个方块 +
 * 1 个方块物品 + 1 个 BE 类型 + 1 个菜单类型。
 *
 * <ul>
 *   <li>{@code machine_console_solar_pv_plant} —— 中控台（控制器，{@link SolarPvPlantConsoleBlock}
 *       + {@link SolarPvPlantBlockEntity}）；</li>
 *   <li>3 件专属件 {@code v5s_spv_panel} / {@code v5s_spv_panel_end} / {@code v5s_spv_trestle}
 *       与通用件 {@code v5k_deck*} 已在 {@link ModV5Blocks} 注册（阶段 1）。</li>
 * </ul>
 *
 * <h2>🔴 顺序：方块 → 物品 → BE 类型</h2>
 * BE 类型的 {@code Builder.of(...)} 读方块句柄，必须在方块注册之后；方块物品的工厂也读
 * 方块句柄（与 {@link ModFuelCellPlant} / {@link ModThermalPower} 同）。
 *
 * <h2>🔴 方块 id 写字符串字面量</h2>
 * 让 {@code 工具/check_lang_keys.py} 能把注册面解析出来并要求两份 lang 齐全；
 * 不要改成局部变量传参（会被 fail-closed 报解析不出）。
 */
public final class ModSolarPvPlant {

    private ModSolarPvPlant() {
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

    /** 太阳能光伏电站中控台（控制器，固定机器 id {@code solar_pv_plant}）。 */
    public static final DeferredBlock<SolarPvPlantConsoleBlock> CONSOLE =
            BLOCKS.register("machine_console_solar_pv_plant",
                    () -> new SolarPvPlantConsoleBlock(consoleProperties()));

    /** 中控台物品。 */
    public static final DeferredItem<BlockItem> CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_solar_pv_plant", CONSOLE);

    /** 太阳能光伏电站 BE 类型（只绑定中控台）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SolarPvPlantBlockEntity>>
            SOLAR_PV_PLANT_BE =
            BE_TYPES.register("solar_pv_plant",
                    () -> BlockEntityType.Builder.of(SolarPvPlantBlockEntity::new,
                            CONSOLE.get()).build(null));

    /** 太阳能光伏电站专用面板菜单。 */
    public static final DeferredHolder<MenuType<?>, MenuType<SolarPvPlantMenu>> SOLAR_PV_PLANT_MENU =
            MENUS.register("solar_pv_plant",
                    () -> IMenuTypeExtension.create(SolarPvPlantMenu::new));

    /** 本家族 1 个方块（创造栏 / 自测）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(CONSOLE);

    /** 本家族 1 个物品（创造栏 / 自测）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(CONSOLE_ITEM);

    /** 中控台：完整实心，与既有中控台（ModFuelCellPlant.consoleProperties）逐项一致。 */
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
     * <b>给玩家打开太阳能光伏电站专用面板</b>。
     * <p>🔴 写进包里的顺序是协议的一部分：服务端写一个 {@code BlockPos}，
     * 客户端构造读一个。标题 = 方块名（{@code block.unit_operations.machine_console_solar_pv_plant}）。
     */
    public static void openSolarPvPlant(ServerPlayer player, SolarPvPlantBlockEntity be) {
        BlockPos pos = be.getBlockPos();
        Component title = be.getBlockState().getBlock().getName();
        player.openMenu(
                new SimpleMenuProvider((id, inv, p) -> new SolarPvPlantMenu(id, inv, be), title),
                (RegistryFriendlyByteBuf buf) -> buf.writeBlockPos(pos));
    }
}
