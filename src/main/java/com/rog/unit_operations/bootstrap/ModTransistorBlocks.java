/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.TransistorComputerTerminalBlock;
import com.rog.unit_operations.block.TransistorModuleBlock;
import com.rog.unit_operations.blockentity.ResearchTerminalBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.Item;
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
import java.util.List;

/**
 * <b>晶体管计算机（第二批 · 主机本体）注册</b> —— 7 个新方块 + 2 个新物品 + 1 个 BE 类型。
 *
 * <h2>方块（7）</h2>
 * <ul>
 *   <li>{@code transistor_computer_terminal} —— 终端控制器（唯一 BE / 多方块入口）；</li>
 *   <li>{@code transistor_cpu_cabinet} / {@code transistor_storage_cabinet} /
 *       {@code transistor_tape_drive} / {@code transistor_psu_cabinet} /
 *       {@code transistor_card_reader} / {@code transistor_cooling_fan} —— 旧固定模式的
 *       6 种结构件（共用 {@link TransistorModuleBlock}，无 BE）；旧固定模式已于 2026-12-31
 *       删除，这些方块仍保留注册/配方，仅作装饰/中间件，不再参与任何机器布局（v6 网络模式
 *       使用 {@code computer_cabinet_*} 六种机柜）；</li>
 * </ul>
 * <h2>物品（2）</h2>
 * <ul>
 *   <li>{@code blank_punch_card} 空白打孔卡（读卡机输入口只认它）</li>
 *   <li>{@code spent_punch_card} 废打孔卡（完成研究吐出 / 4 张回收 1 张纸）</li>
 * </ul>
 *
 * <p>🔴 能力登记：本类<b>不</b>登记任何能力。旧固定模式（标准端口进出）已于 2026-12-31
 * 随任务 task-159 删除；现行 v6 网络模式的终端不实现 {@code MultiblockController}，
 * 物品 / FE 只经邻接机柜进出（{@code computer_cabinet_*}）。
 * <h2>注册顺序（{@code UnitOperations} 构造器里调用）</h2>
 * 方块 → 方块物品 → 普通物品 → BE 类型（BE 类型引用方块，必须排在方块之后）。
 */
public final class ModTransistorBlocks {

    private ModTransistorBlocks() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    // ── 7 个方块 ────────────────────────────────────────────────────────────

    /** 终端控制器（多方块唯一入口 + 研究终端 BE）。 */
    public static final DeferredBlock<TransistorComputerTerminalBlock> TERMINAL =
            BLOCKS.register("transistor_computer_terminal",
                    () -> new TransistorComputerTerminalBlock(machineProperties()));
    /** CPU 柜。 */
    public static final DeferredBlock<TransistorModuleBlock> CPU =
            BLOCKS.register("transistor_cpu_cabinet", () -> new TransistorModuleBlock(machineProperties()));
    /** 存储柜。 */
    public static final DeferredBlock<TransistorModuleBlock> STORAGE =
            BLOCKS.register("transistor_storage_cabinet", () -> new TransistorModuleBlock(machineProperties()));
    /** 磁带机。 */
    public static final DeferredBlock<TransistorModuleBlock> TAPE =
            BLOCKS.register("transistor_tape_drive", () -> new TransistorModuleBlock(machineProperties()));
    /** 电源柜。 */
    public static final DeferredBlock<TransistorModuleBlock> PSU =
            BLOCKS.register("transistor_psu_cabinet", () -> new TransistorModuleBlock(machineProperties()));
    /** 读卡机。 */
    public static final DeferredBlock<TransistorModuleBlock> READER =
            BLOCKS.register("transistor_card_reader", () -> new TransistorModuleBlock(machineProperties()));
    /** 冷却风扇。 */
    public static final DeferredBlock<TransistorModuleBlock> FAN =
            BLOCKS.register("transistor_cooling_fan", () -> new TransistorModuleBlock(machineProperties()));

    // ── 7 个方块物品 ────────────────────────────────────────────────────────

    /** 终端控制器物品。 */
    public static final DeferredItem<?> TERMINAL_ITEM =
            ITEMS.registerSimpleBlockItem("transistor_computer_terminal", TERMINAL);
    /** CPU 柜物品。 */
    public static final DeferredItem<?> CPU_ITEM =
            ITEMS.registerSimpleBlockItem("transistor_cpu_cabinet", CPU);
    /** 存储柜物品。 */
    public static final DeferredItem<?> STORAGE_ITEM =
            ITEMS.registerSimpleBlockItem("transistor_storage_cabinet", STORAGE);
    /** 磁带机物品。 */
    public static final DeferredItem<?> TAPE_ITEM =
            ITEMS.registerSimpleBlockItem("transistor_tape_drive", TAPE);
    /** 电源柜物品。 */
    public static final DeferredItem<?> PSU_ITEM =
            ITEMS.registerSimpleBlockItem("transistor_psu_cabinet", PSU);
    /** 读卡机物品。 */
    public static final DeferredItem<?> READER_ITEM =
            ITEMS.registerSimpleBlockItem("transistor_card_reader", READER);
    /** 冷却风扇物品。 */
    public static final DeferredItem<?> FAN_ITEM =
            ITEMS.registerSimpleBlockItem("transistor_cooling_fan", FAN);

    // ── 2 个新物品 ──────────────────────────────────────────────────────────

    /** 空白打孔卡。 */
    public static final DeferredItem<Item> BLANK_PUNCH_CARD =
            ITEMS.registerSimpleItem("blank_punch_card", new Item.Properties());
    /** 废打孔卡。 */
    public static final DeferredItem<Item> SPENT_PUNCH_CARD =
            ITEMS.registerSimpleItem("spent_punch_card", new Item.Properties());

    // ── BE 类型 ─────────────────────────────────────────────────────────────

    /** 终端控制器 BE 类型（{@code unit_operations:research_terminal}）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ResearchTerminalBlockEntity>> BE =
            BE_TYPES.register("research_terminal",
                    () -> BlockEntityType.Builder.of(ResearchTerminalBlockEntity::new,
                            TERMINAL.get()).build(null));

    /** 7 个方块（创造栏 / 自测）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(
            TERMINAL, CPU, STORAGE, TAPE, PSU, READER, FAN);

    /** 9 个物品（7 方块物品 + 2 卡片；创造栏 / 自测）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = buildAllItems();

    private static List<DeferredItem<?>> buildAllItems() {
        List<DeferredItem<?>> out = new ArrayList<>(9);
        out.add(TERMINAL_ITEM);
        out.add(CPU_ITEM);
        out.add(STORAGE_ITEM);
        out.add(TAPE_ITEM);
        out.add(PSU_ITEM);
        out.add(READER_ITEM);
        out.add(FAN_ITEM);
        out.add(BLANK_PUNCH_CARD);
        out.add(SPENT_PUNCH_CARD);
        return List.copyOf(out);
    }

    /** 金属机件口径：石级硬度 / 需镐 / 金属声 / 活塞推不动。 */
    private static BlockBehaviour.Properties machineProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     * 顺序：方块 → 方块物品 / 普通物品 → BE 类型。
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
