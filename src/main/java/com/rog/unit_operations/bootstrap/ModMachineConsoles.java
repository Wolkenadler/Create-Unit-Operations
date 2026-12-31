/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.MagneticPressConsoleBlock;
import com.rog.unit_operations.block.SortingConsoleBlock;

import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * <b>分选机 / 磁压机中控台</b>（{@code machine_console_sorting_table} /
 * {@code machine_console_magnetic_press}）：{@link SortingConsoleBlock} 继承
 * {@link com.rog.unit_operations.block.SortingTableBlock} 的分选逻辑，
 * {@link MagneticPressConsoleBlock} 继承磁压机逻辑，各自挂对应 BE。
 * 本类必须在 {@link ModLowGrade} / {@link ModMagneticPress} <b>之前</b>挂到总线：
 * 它们的 BE 类型会把这里的中控台方块加进绑定数组。
 */
public final class ModMachineConsoles {

    private ModMachineConsoles() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 分选机中控台。 */
    public static final DeferredBlock<SortingConsoleBlock> SORTING_CONSOLE =
            BLOCKS.register("machine_console_sorting_table",
                    () -> new SortingConsoleBlock(consoleProperties()));

    /** 磁压机中控台。 */
    public static final DeferredBlock<MagneticPressConsoleBlock> MAGNETIC_PRESS_CONSOLE =
            BLOCKS.register("machine_console_magnetic_press",
                    () -> new MagneticPressConsoleBlock(consoleProperties()));

    /** 分选机中控台物品。 */
    public static final DeferredItem<BlockItem> SORTING_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_sorting_table", SORTING_CONSOLE);

    /** 磁压机中控台物品。 */
    public static final DeferredItem<BlockItem> MAGNETIC_PRESS_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem("machine_console_magnetic_press", MAGNETIC_PRESS_CONSOLE);

    /** 2 个中控台方块（创造栏 / 自测）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(
            SORTING_CONSOLE, MAGNETIC_PRESS_CONSOLE);

    /** 2 个中控台物品（创造栏 / 自测）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(
            SORTING_CONSOLE_ITEM, MAGNETIC_PRESS_CONSOLE_ITEM);

    /** 完整实心中控台口径：不 noOcclusion（否则邻居面会被错误剔除）。 */
    private static BlockBehaviour.Properties consoleProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }

    /**
     * 挂到 mod 总线上。
     * <b>由 {@code UnitOperations} 构造调用一次，且必须在依赖它的 BE 注册器之前。</b>
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
    }
}
