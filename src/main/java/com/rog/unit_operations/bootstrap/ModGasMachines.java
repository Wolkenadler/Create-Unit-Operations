/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.GasMachineConsoleBlock;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * <b>机器中控台 + 共用 BE 类型</b>（8 台气体机 + 5 台冶金 + filter_press + 2 台机床 +
 * 6 台终局奇观，共 22 块 {@link GasMachineConsoleBlock}，共用 {@link GasMachineBlockEntity}
 * 与同一个 BE 类型 {@code gas_machine}）。物品 / 流体 / 气体 / 能量能力只在标准端口上暴露
 * （见 {@link ModBlockCapabilities}）。
 *
 * <p>顺序：方块 → 物品 → BE 类型；方块 id 必须写字符串字面量（让 {@code check_lang_keys.py}
 * 能解析注册面）。
 */
public final class ModGasMachines {

    private ModGasMachines() {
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

    /** 深冷空分塔中控台。 */
    public static final DeferredBlock<GasMachineConsoleBlock> CRYO_AIR_TOWER_CONSOLE =
            BLOCKS.register("machine_console_cryo_air_tower",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.CRYO_AIR_TOWER));

    /** 合成氨塔中控台。 */
    public static final DeferredBlock<GasMachineConsoleBlock> AMMONIA_SYNTHESIS_TOWER_CONSOLE =
            BLOCKS.register("machine_console_ammonia_synthesis_tower",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.AMMONIA_SYNTHESIS_TOWER));

    /** 蒸汽重整炉中控台（第二批 · 2026-12-26）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> STEAM_REFORMER_CONSOLE =
            BLOCKS.register("machine_console_steam_reformer",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.STEAM_REFORMER));

    /** 臭氧发生器中控台（第二批 · 2026-12-26）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> OZONE_GENERATOR_CONSOLE =
            BLOCKS.register("machine_console_ozone_generator",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.OZONE_GENERATOR));

    /** 气相沉积炉中控台（第二批 · 2026-12-26）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> CVD_FURNACE_CONSOLE =
            BLOCKS.register("machine_console_cvd_furnace",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.CVD_FURNACE));

    /** 气体混配器中控台（第二批 · 2026-12-26）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> GAS_MIXER_CONSOLE =
            BLOCKS.register("machine_console_gas_mixer",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.GAS_MIXER));

    /** 大气收集机中控台（第七台 · 2026-12-27）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> ATMOSPHERE_COLLECTOR_CONSOLE =
            BLOCKS.register("machine_console_atmosphere_collector",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.ATMOSPHERE_COLLECTOR));

    /** 灌装台中控台（第八台 · 2026-12-27）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> BOTTLING_STATION_CONSOLE =
            BLOCKS.register("machine_console_bottling_station",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.BOTTLING_STATION));

    /** 焙烧回转窑中控台（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> ROASTING_KILN_CONSOLE =
            BLOCKS.register("machine_console_roasting_kiln",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.ROASTING_KILN));

    /** 熔铸炉中控台（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> MELTING_FURNACE_CONSOLE =
            BLOCKS.register("machine_console_melting_furnace",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.MELTING_FURNACE));

    /** 真空电弧炉中控台（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> VACUUM_ARC_FURNACE_CONSOLE =
            BLOCKS.register("machine_console_vacuum_arc_furnace",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.VACUUM_ARC_FURNACE));

    /** 真空烧结炉中控台（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> SINTERING_FURNACE_CONSOLE =
            BLOCKS.register("machine_console_sintering_furnace",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.SINTERING_FURNACE));

    /** 选矿浸出槽中控台（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> LEACHING_VAT_CONSOLE =
            BLOCKS.register("machine_console_leaching_vat",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.LEACHING_VAT));

    /** 板框压滤机中控台（压滤 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> FILTER_PRESS_CONSOLE =
            BLOCKS.register("machine_console_filter_press",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.FILTER_PRESS));

    /** 车床中控台（机床 / 车床重置 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> LATHE_CONSOLE =
            BLOCKS.register("machine_console_lathe",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.LATHE));

    /** 卧式铣床中控台（机床 / 车床重置 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> MACHINE_TOOL_CONSOLE =
            BLOCKS.register("machine_console_machine_tool",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.MACHINE_TOOL));

    /** 超固态物质聚合场中控台（终局奇观 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> AGGREGATION_FIELD_CONSOLE =
            BLOCKS.register("machine_console_aggregation_field",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.AGGREGATION_FIELD));

    /** 分子重组仪中控台（终局奇观 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> MOLECULAR_REASSEMBLER_CONSOLE =
            BLOCKS.register("machine_console_molecular_reassembler",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.MOLECULAR_REASSEMBLER));

    /** 虚空蒸馏塔中控台（终局奇观 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> VOID_DISTILLATION_TOWER_CONSOLE =
            BLOCKS.register("machine_console_void_distillation_tower",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.VOID_DISTILLATION_TOWER));

    /** 基岩合金熔铸炉中控台（终局奇观 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> BEDROCK_FOUNDRY_CONSOLE =
            BLOCKS.register("machine_console_bedrock_foundry",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.BEDROCK_FOUNDRY));

    /** 空间压缩工厂中控台（终局奇观 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> SPATIAL_COMPRESSOR_CONSOLE =
            BLOCKS.register("machine_console_spatial_compressor",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.SPATIAL_COMPRESSOR));

    /** 基岩合金锻造台中控台（终局奇观 · 2026-12-28）。 */
    public static final DeferredBlock<GasMachineConsoleBlock> BEDROCK_FORGE_CONSOLE =
            BLOCKS.register("machine_console_bedrock_forge",
                    () -> new GasMachineConsoleBlock(consoleProperties(),
                            GasMachineBalance.BEDROCK_FORGE));

    /** 深冷空分塔中控台物品。 */
    public static final DeferredItem<BlockItem> CRYO_AIR_TOWER_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_cryo_air_tower",
                    CRYO_AIR_TOWER_CONSOLE);

    /** 合成氨塔中控台物品。 */
    public static final DeferredItem<BlockItem> AMMONIA_SYNTHESIS_TOWER_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_ammonia_synthesis_tower",
                    AMMONIA_SYNTHESIS_TOWER_CONSOLE);

    /** 蒸汽重整炉中控台物品。 */
    public static final DeferredItem<BlockItem> STEAM_REFORMER_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_steam_reformer",
                    STEAM_REFORMER_CONSOLE);

    /** 臭氧发生器中控台物品。 */
    public static final DeferredItem<BlockItem> OZONE_GENERATOR_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_ozone_generator",
                    OZONE_GENERATOR_CONSOLE);

    /** 气相沉积炉中控台物品。 */
    public static final DeferredItem<BlockItem> CVD_FURNACE_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_cvd_furnace",
                    CVD_FURNACE_CONSOLE);

    /** 气体混配器中控台物品。 */
    public static final DeferredItem<BlockItem> GAS_MIXER_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_gas_mixer",
                    GAS_MIXER_CONSOLE);

    /** 大气收集机中控台物品。 */
    public static final DeferredItem<BlockItem> ATMOSPHERE_COLLECTOR_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_atmosphere_collector",
                    ATMOSPHERE_COLLECTOR_CONSOLE);

    /** 灌装台中控台物品。 */
    public static final DeferredItem<BlockItem> BOTTLING_STATION_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_bottling_station",
                    BOTTLING_STATION_CONSOLE);

    /** 焙烧回转窑中控台物品（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> ROASTING_KILN_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_roasting_kiln",
                    ROASTING_KILN_CONSOLE);

    /** 熔铸炉中控台物品（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> MELTING_FURNACE_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_melting_furnace",
                    MELTING_FURNACE_CONSOLE);

    /** 真空电弧炉中控台物品（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> VACUUM_ARC_FURNACE_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_vacuum_arc_furnace",
                    VACUUM_ARC_FURNACE_CONSOLE);

    /** 真空烧结炉中控台物品（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> SINTERING_FURNACE_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_sintering_furnace",
                    SINTERING_FURNACE_CONSOLE);

    /** 选矿浸出槽中控台物品（冶金缺失机器 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> LEACHING_VAT_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_leaching_vat",
                    LEACHING_VAT_CONSOLE);

    /** 板框压滤机中控台物品（压滤 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> FILTER_PRESS_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_filter_press",
                    FILTER_PRESS_CONSOLE);

    /** 车床中控台物品（机床 / 车床重置 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> LATHE_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_lathe",
                    LATHE_CONSOLE);

    /** 卧式铣床中控台物品（机床 / 车床重置 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> MACHINE_TOOL_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_machine_tool",
                    MACHINE_TOOL_CONSOLE);

    /** 超固态物质聚合场中控台物品（终局奇观 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> AGGREGATION_FIELD_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_aggregation_field",
                    AGGREGATION_FIELD_CONSOLE);

    /** 分子重组仪中控台物品（终局奇观 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> MOLECULAR_REASSEMBLER_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_molecular_reassembler",
                    MOLECULAR_REASSEMBLER_CONSOLE);

    /** 虚空蒸馏塔中控台物品（终局奇观 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> VOID_DISTILLATION_TOWER_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_void_distillation_tower",
                    VOID_DISTILLATION_TOWER_CONSOLE);

    /** 基岩合金熔铸炉中控台物品（终局奇观 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> BEDROCK_FOUNDRY_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_bedrock_foundry",
                    BEDROCK_FOUNDRY_CONSOLE);

    /** 空间压缩工厂中控台物品（终局奇观 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> SPATIAL_COMPRESSOR_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_spatial_compressor",
                    SPATIAL_COMPRESSOR_CONSOLE);

    /** 基岩合金锻造台中控台物品（终局奇观 · 2026-12-28）。 */
    public static final DeferredItem<BlockItem> BEDROCK_FORGE_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_bedrock_forge",
                    BEDROCK_FORGE_CONSOLE);

    /** 二十二台共用 machine_recipe 的机器（8 气体 + 6 冶金 / 压滤 + 2 机床 + 6 终局奇观）共用的 BE 类型。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<GasMachineBlockEntity>> BE =
            BE_TYPES.register("gas_machine",
                    () -> BlockEntityType.Builder.of(GasMachineBlockEntity::new,
                            CRYO_AIR_TOWER_CONSOLE.get(),
                            AMMONIA_SYNTHESIS_TOWER_CONSOLE.get(),
                            STEAM_REFORMER_CONSOLE.get(),
                            OZONE_GENERATOR_CONSOLE.get(),
                            CVD_FURNACE_CONSOLE.get(),
                            GAS_MIXER_CONSOLE.get(),
                            ATMOSPHERE_COLLECTOR_CONSOLE.get(),
                            BOTTLING_STATION_CONSOLE.get(),
                            ROASTING_KILN_CONSOLE.get(),
                            MELTING_FURNACE_CONSOLE.get(),
                            VACUUM_ARC_FURNACE_CONSOLE.get(),
                            SINTERING_FURNACE_CONSOLE.get(),
                            LEACHING_VAT_CONSOLE.get(),
                            FILTER_PRESS_CONSOLE.get(),
                            LATHE_CONSOLE.get(),
                            MACHINE_TOOL_CONSOLE.get(),
                            AGGREGATION_FIELD_CONSOLE.get(),
                            MOLECULAR_REASSEMBLER_CONSOLE.get(),
                            VOID_DISTILLATION_TOWER_CONSOLE.get(),
                            BEDROCK_FOUNDRY_CONSOLE.get(),
                            SPATIAL_COMPRESSOR_CONSOLE.get(),
                            BEDROCK_FORGE_CONSOLE.get()).build(null));

    /** 22 个中控台方块（创造栏 / 自测）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(
            CRYO_AIR_TOWER_CONSOLE, AMMONIA_SYNTHESIS_TOWER_CONSOLE,
            STEAM_REFORMER_CONSOLE, OZONE_GENERATOR_CONSOLE,
            CVD_FURNACE_CONSOLE, GAS_MIXER_CONSOLE, ATMOSPHERE_COLLECTOR_CONSOLE,
            BOTTLING_STATION_CONSOLE,
            ROASTING_KILN_CONSOLE, MELTING_FURNACE_CONSOLE, VACUUM_ARC_FURNACE_CONSOLE,
            SINTERING_FURNACE_CONSOLE, LEACHING_VAT_CONSOLE, FILTER_PRESS_CONSOLE,
            LATHE_CONSOLE, MACHINE_TOOL_CONSOLE,
            AGGREGATION_FIELD_CONSOLE, MOLECULAR_REASSEMBLER_CONSOLE,
            VOID_DISTILLATION_TOWER_CONSOLE, BEDROCK_FOUNDRY_CONSOLE,
            SPATIAL_COMPRESSOR_CONSOLE, BEDROCK_FORGE_CONSOLE);

    /** 22 个中控台物品（创造栏 / 自测）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(
            CRYO_AIR_TOWER_CONSOLE_ITEM, AMMONIA_SYNTHESIS_TOWER_CONSOLE_ITEM,
            STEAM_REFORMER_CONSOLE_ITEM, OZONE_GENERATOR_CONSOLE_ITEM,
            CVD_FURNACE_CONSOLE_ITEM, GAS_MIXER_CONSOLE_ITEM,
            ATMOSPHERE_COLLECTOR_CONSOLE_ITEM, BOTTLING_STATION_CONSOLE_ITEM,
            ROASTING_KILN_CONSOLE_ITEM, MELTING_FURNACE_CONSOLE_ITEM,
            VACUUM_ARC_FURNACE_CONSOLE_ITEM, SINTERING_FURNACE_CONSOLE_ITEM,
            LEACHING_VAT_CONSOLE_ITEM, FILTER_PRESS_CONSOLE_ITEM,
            LATHE_CONSOLE_ITEM, MACHINE_TOOL_CONSOLE_ITEM,
            AGGREGATION_FIELD_CONSOLE_ITEM, MOLECULAR_REASSEMBLER_CONSOLE_ITEM,
            VOID_DISTILLATION_TOWER_CONSOLE_ITEM, BEDROCK_FOUNDRY_CONSOLE_ITEM,
            SPATIAL_COMPRESSOR_CONSOLE_ITEM, BEDROCK_FORGE_CONSOLE_ITEM);

    /** 完整实心中控台口径（与其它中控台一致，不 noOcclusion）。 */
    private static BlockBehaviour.Properties consoleProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次；
     * 必须排在 {@code ModRecipes} 之前与 {@code ModBlockCapabilities} 之前）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
