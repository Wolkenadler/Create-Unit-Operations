/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.MachineConsoleBlock;
import com.rog.unit_operations.block.ProcessStationBlock;
import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.block.StationKind;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.Block;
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

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * <b>芯片链的 19 个固定中控台</b>（2026-11-26）—— 自包含的一支注册器：
 * 方块 + 方块物品 + BE 类型。
 *
 * <p>2026-12-26 旧 19 个单方块控制器（与 {@link StationKind#blockId()} 同名的
 * {@code arc_furnace} …）已从注册表 / 物品 / 资源彻底删除；保留 19 个固定中控台
 * {@code machine_console_<station>} 与共用 {@link ProcessStationBlockEntity}。
 *
 * <h2>🔴 顺序：方块 → 物品 → BE 类型</h2>
 * <ul>
 *   <li>物品的工厂读方块句柄 ⇒ 方块先注册；</li>
 *   <li>BE 类型的 {@code Builder.of(...)} 读 19 个方块句柄 ⇒ 方块先注册；</li>
 *   <li>{@code DeferredRegister.register(bus)} 是<b>立即</b>把条目交给注册表的，
 *       所以同一方法里排在前面的先落地。</li>
 * </ul>
 *
 * <h2>🔴 每个方块物品<b>只注册一次</b></h2>
 * 2026-11-21 那次事故的根因是「同一 id 在两张表里各注册一次」（{@code Duplicate registration}）。
 * 本类把「注册方块物品」收进 19 个中控台循环里，同一 id 不会被第二条路径再注册。
 */
public final class ModProcessStations {

    private ModProcessStations() {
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

    // ── 19 个固定中控台（2026-11-26 用户定案：一台机器一个）────────────────
    //
    // id = "machine_console_" + StationKind.blockId()，例如
    //   machine_console_arc_furnace / machine_console_inspect_station /
    //   machine_console_mask_writer / machine_console_package_station。
    // 过渡版的一块通用 machine_console + machine 属性已删除。

    /** 固定中控台的 id 前缀。 */
    public static final String CONSOLE_PREFIX = "machine_console_";

    /** 工位 → 中控台方块（19 件）。 */
    public static final Map<StationKind, DeferredBlock<MachineConsoleBlock>> CONSOLES =
            new EnumMap<>(StationKind.class);

    /** 工位 → 中控台方块物品（19 件）。 */
    public static final Map<StationKind, DeferredItem<?>> CONSOLE_ITEMS =
            new EnumMap<>(StationKind.class);

    /** 19 个中控台方块（创造栏 / 自测按 StationKind 顺序）。 */
    public static final List<DeferredBlock<MachineConsoleBlock>> ALL_CONSOLE_BLOCKS =
            new ArrayList<>(19);

    /** 19 个中控台方块物品（创造栏 / JEI / 掉落表读它们）。 */
    public static final List<DeferredItem<?>> ALL_CONSOLE_ITEMS = new ArrayList<>(19);

    static {
        for (StationKind kind : StationKind.values()) {
            // 🔴 注册实参写成 consoleId(kind)（而不是局部变量 id）：
            //    工具/check_lang_keys.py 按「方法调用 → return 表达式」解析注册面，
            //    这样 19 个 id 能被它看见；局部变量名会让它 fail-closed。
            DeferredBlock<MachineConsoleBlock> block = BLOCKS.register(consoleId(kind),
                    () -> new MachineConsoleBlock(consoleProperties(), kind));
            // 19 件只走这一个入口，同一 id 不会被第二条路径再注册。
            DeferredItem<?> item = ITEMS.registerSimpleBlockItem(consoleId(kind), block);
            CONSOLES.put(kind, block);
            CONSOLE_ITEMS.put(kind, item);
            ALL_CONSOLE_BLOCKS.add(block);
            ALL_CONSOLE_ITEMS.add(item);
        }
    }

    /**
     * @param kind 工位
     * @return 该工位固定中控台的注册 id（{@code machine_console_inspect_station} …）
     */
    public static String consoleId(StationKind kind) {
        // 字面量前缀（不写 CONSOLE_PREFIX）：check_lang_keys.py 的 resolve
        // 只认「"前缀" + expr」这一种拼接，常量 + 方法调用它解析不了。
        return "machine_console_" + kind.blockId();
    }

    /**
     * 19 个工位共用的 BE 类型 —— 一个类型服务全部 19 个固定中控台，
     * 能力登记一次覆盖全部。
     */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ProcessStationBlockEntity>> BE =
            BE_TYPES.register("process_station",
                    () -> BlockEntityType.Builder.of(ProcessStationBlockEntity::new,
                            consoleBlockArray()).build(null));

    /** @return 19 个固定中控台的方块数组（BE 类型绑定用）。 */
    private static Block[] consoleBlockArray() {
        Block[] blocks = new Block[ALL_CONSOLE_BLOCKS.size()];
        int i = 0;
        for (DeferredBlock<MachineConsoleBlock> block : ALL_CONSOLE_BLOCKS) {
            blocks[i++] = block.get();
        }
        return blocks;
    }

    /** 中控台 = 完整实心方块：不 noOcclusion（否则邻居面会被错误剔除）。 */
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
     * <b>由 {@code UnitOperations} 构造调用一次。</b>
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
