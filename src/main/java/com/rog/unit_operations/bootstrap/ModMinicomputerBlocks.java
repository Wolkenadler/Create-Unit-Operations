/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.MinicomputerModuleBlock;
import com.rog.unit_operations.block.MinicomputerTerminalBlock;
import com.rog.unit_operations.blockentity.MinicomputerTerminalBlockEntity;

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
 * <b>1980 年代小型机（minicomputer）注册</b> —— 7 个新方块 + 共享程序卡 + 1 个 BE 类型。
 *
 * <h2>方块（7）</h2>
 * <ul>
 *   <li>{@code minicomputer_terminal} —— 终端控制器（唯一 BE / 多方块入口）；</li>
 *   <li>{@code minicomputer_processor} / {@code minicomputer_memory} /
 *       {@code minicomputer_tape_drive} / {@code minicomputer_psu} /
 *       {@code minicomputer_fan} / {@code minicomputer_card_reader} —— 旧固定模式的
 *       6 种结构件（共用 {@link MinicomputerModuleBlock}，无 BE）；旧固定模式已于 2026-12-31
 *       删除，这些方块仍保留注册/配方，仅作装饰/中间件，不再参与任何机器布局（v6 网络模式
 *       使用 {@code computer_cabinet_*} 六种机柜）；</li>
 * </ul>
 * <h2>物品（2 · 复用晶体管计算机的程序卡）</h2>
 * <ul>
 *   <li>{@code blank_punch_card} 空白打孔卡（读卡机输入口只认它）</li>
 *   <li>{@code spent_punch_card} 废打孔卡（完成研究吐出 / 4 张回收 1 张纸）</li>
 * </ul>
 *
 * <p>🔴 能力登记：本类<b>不</b>登记任何能力。旧固定模式（标准端口进出）已于 2026-12-31
 * 随任务 task-159 删除；现行 v6 网络模式的终端不实现 {@code MultiblockController}，
 * 物品 / FE 只经邻接机柜进出（{@code computer_cabinet_*}）。
 * <h2>注册顺序（{@code UnitOperations} 构造器里调用）</h2>
 * 方块 → 方块物品 → BE 类型（BE 类型引用方块，必须排在方块之后）。
 */
public final class ModMinicomputerBlocks {

    private ModMinicomputerBlocks() {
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
    public static final DeferredBlock<MinicomputerTerminalBlock> TERMINAL =
            BLOCKS.register("minicomputer_terminal",
                    () -> new MinicomputerTerminalBlock(machineProperties()));
    /** 处理器板。 */
    public static final DeferredBlock<MinicomputerModuleBlock> PROCESSOR =
            BLOCKS.register("minicomputer_processor", () -> new MinicomputerModuleBlock(machineProperties()));
    /** 内存柜。 */
    public static final DeferredBlock<MinicomputerModuleBlock> MEMORY =
            BLOCKS.register("minicomputer_memory", () -> new MinicomputerModuleBlock(machineProperties()));
    /** 磁带机。 */
    public static final DeferredBlock<MinicomputerModuleBlock> TAPE =
            BLOCKS.register("minicomputer_tape_drive", () -> new MinicomputerModuleBlock(machineProperties()));
    /** 电源。 */
    public static final DeferredBlock<MinicomputerModuleBlock> PSU =
            BLOCKS.register("minicomputer_psu", () -> new MinicomputerModuleBlock(machineProperties()));
    /** 冷却风扇。 */
    public static final DeferredBlock<MinicomputerModuleBlock> FAN =
            BLOCKS.register("minicomputer_fan", () -> new MinicomputerModuleBlock(machineProperties()));
    /** 读卡机。 */
    public static final DeferredBlock<MinicomputerModuleBlock> READER =
            BLOCKS.register("minicomputer_card_reader", () -> new MinicomputerModuleBlock(machineProperties()));

    // ── 7 个方块物品 ────────────────────────────────────────────────────────

    /** 终端控制器物品。 */
    public static final DeferredItem<?> TERMINAL_ITEM =
            ITEMS.registerSimpleBlockItem("minicomputer_terminal", TERMINAL);
    /** 处理器板物品。 */
    public static final DeferredItem<?> PROCESSOR_ITEM =
            ITEMS.registerSimpleBlockItem("minicomputer_processor", PROCESSOR);
    /** 内存柜物品。 */
    public static final DeferredItem<?> MEMORY_ITEM =
            ITEMS.registerSimpleBlockItem("minicomputer_memory", MEMORY);
    /** 磁带机物品。 */
    public static final DeferredItem<?> TAPE_ITEM =
            ITEMS.registerSimpleBlockItem("minicomputer_tape_drive", TAPE);
    /** 电源物品。 */
    public static final DeferredItem<?> PSU_ITEM =
            ITEMS.registerSimpleBlockItem("minicomputer_psu", PSU);
    /** 冷却风扇物品。 */
    public static final DeferredItem<?> FAN_ITEM =
            ITEMS.registerSimpleBlockItem("minicomputer_fan", FAN);
    /** 读卡机物品。 */
    public static final DeferredItem<?> READER_ITEM =
            ITEMS.registerSimpleBlockItem("minicomputer_card_reader", READER);

    // ── 程序卡（复用晶体管计算机注册的 2 张卡）──────────────────────────────

    /** 空白打孔卡（与晶体管计算机共用）。 */
    public static final DeferredItem<Item> BLANK_PUNCH_CARD = ModTransistorBlocks.BLANK_PUNCH_CARD;
    /** 废打孔卡（与晶体管计算机共用）。 */
    public static final DeferredItem<Item> SPENT_PUNCH_CARD = ModTransistorBlocks.SPENT_PUNCH_CARD;

    // ── BE 类型 ─────────────────────────────────────────────────────────────

    /** 终端控制器 BE 类型（{@code unit_operations:minicomputer_terminal}）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<MinicomputerTerminalBlockEntity>> BE =
            BE_TYPES.register("minicomputer_terminal",
                    () -> BlockEntityType.Builder.of(MinicomputerTerminalBlockEntity::new,
                            TERMINAL.get()).build(null));

    /** 7 个方块（自测）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(
            TERMINAL, PROCESSOR, MEMORY, TAPE, PSU, FAN, READER);

    /** 7 个物品（7 方块物品；程序卡复用晶体管计算机的 2 张）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = buildAllItems();

    private static List<DeferredItem<?>> buildAllItems() {
        List<DeferredItem<?>> out = new ArrayList<>(7);
        out.add(TERMINAL_ITEM);
        out.add(PROCESSOR_ITEM);
        out.add(MEMORY_ITEM);
        out.add(TAPE_ITEM);
        out.add(PSU_ITEM);
        out.add(FAN_ITEM);
        out.add(READER_ITEM);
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
     * 顺序：方块 → 方块物品 → BE 类型。
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
