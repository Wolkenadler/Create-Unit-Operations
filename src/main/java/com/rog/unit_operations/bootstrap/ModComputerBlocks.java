/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ComputerCabinetBlock;
import com.rog.unit_operations.block.CpuCabinetBlock;
import com.rog.unit_operations.block.DataCableItem;
import com.rog.unit_operations.block.DataCableSpoolItem;
import com.rog.unit_operations.block.DataConnectorBlock;
import com.rog.unit_operations.blockentity.ComputerCabinetBlockEntity;
import com.rog.unit_operations.research.ComputerCabinetRole;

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
 * <b>计算设备新架构 v6（2026-12-28）注册</b> —— 6 个单格机柜方块 + 6 方块物品 + 4 物品 + 1 BE 类型
 * （2026-12-31 线轴化：新增 {@code data_cable_spool} 数据线轴）。
 *
 * <h2>方块（6 · 共用 {@link ComputerCabinetBlock} / {@link ComputerCabinetBlockEntity}）</h2>
 * <ul>
 *   <li>{@code computer_cabinet_cpu} 计算柜（有寿命 / 指示灯 light 方块态 / 维护单元）；</li>
 *   <li>{@code computer_cabinet_storage} 存储柜；</li>
 *   <li>{@code computer_cabinet_psu} 电源柜（唯一注册只进不出 FE 能力）；</li>
 *   <li>{@code computer_cabinet_fan} 散热柜；</li>
 *   <li>{@code computer_cabinet_tape} 磁带柜；</li>
 *   <li>{@code computer_card_reader} 读卡柜（唯一注册物品 I/O，代理归属终端卡槽）。</li>
 * </ul>
 * <h2>接线柱（1 · 2026-12-30 新增）</h2>
 * <ul>
 *   <li>{@code data_connector} 数据接线柱（6 向表面贴装小接线柱；无 BE；数据网络唯一接线柱）。</li>
 * </ul>
 * <h2>物品（3 · 仅物品，无方块）</h2>
 * <ul>
 *   <li>{@code data_cable_spool} 数据线轴（<b>已装数据线</b>，手持右键数据接线柱连线；生存消耗 1 个
 *       返 {@code createaddition:spool} 空线轴；<b>点对点</b>：一次只连 A-B 一条，成功后清起点）；</li>
 *   <li>{@code data_cable} 数据线（<b>中间件</b>，保留旧配方产出；2026-12-31 线轴化后不再直接连线）；</li>
 *   <li>{@code maintenance_kit} 保养套件（小型机计算柜维护耗材：1 个/柜）。</li>
 * </ul>
 * <p>🔴 2026-12-28 用户拍板：晶体管计算柜的维护耗材直接用机械动力的电子管
 * （{@code create:electron_tube}），不再注册自研 {@code transistor} 物品。</p>
 * <p>旧 12 个模块（{@code transistor_*} / {@code minicomputer_*}）由各自注册类保留，不参与新计数。
 */
public final class ModComputerBlocks {

    private ModComputerBlocks() {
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

    // ── 6 个单格机柜方块 ────────────────────────────────────────────────────

    /** 计算柜（CPU）。 */
    public static final DeferredBlock<ComputerCabinetBlock> CPU =
            BLOCKS.register("computer_cabinet_cpu",
                    () -> new CpuCabinetBlock(cabinetProperties()));
    /** 存储柜。 */
    public static final DeferredBlock<ComputerCabinetBlock> STORAGE =
            BLOCKS.register("computer_cabinet_storage",
                    () -> new ComputerCabinetBlock(ComputerCabinetRole.STORAGE, cabinetProperties()));
    /** 电源柜（PSU）。 */
    public static final DeferredBlock<ComputerCabinetBlock> PSU =
            BLOCKS.register("computer_cabinet_psu",
                    () -> new ComputerCabinetBlock(ComputerCabinetRole.PSU, cabinetProperties()));
    /** 散热柜。 */
    public static final DeferredBlock<ComputerCabinetBlock> FAN =
            BLOCKS.register("computer_cabinet_fan",
                    () -> new ComputerCabinetBlock(ComputerCabinetRole.FAN, cabinetProperties()));
    /** 磁带柜。 */
    public static final DeferredBlock<ComputerCabinetBlock> TAPE =
            BLOCKS.register("computer_cabinet_tape",
                    () -> new ComputerCabinetBlock(ComputerCabinetRole.TAPE, cabinetProperties()));
    /** 读卡柜。 */
    public static final DeferredBlock<ComputerCabinetBlock> READER =
            BLOCKS.register("computer_card_reader",
                    () -> new ComputerCabinetBlock(ComputerCabinetRole.READER, cabinetProperties()));

    // ── 6 个方块物品 ────────────────────────────────────────────────────────

    /** 计算柜物品。 */
    public static final DeferredItem<?> CPU_ITEM =
            ITEMS.registerSimpleBlockItem("computer_cabinet_cpu", CPU);
    /** 存储柜物品。 */
    public static final DeferredItem<?> STORAGE_ITEM =
            ITEMS.registerSimpleBlockItem("computer_cabinet_storage", STORAGE);
    /** 电源柜物品。 */
    public static final DeferredItem<?> PSU_ITEM =
            ITEMS.registerSimpleBlockItem("computer_cabinet_psu", PSU);
    /** 散热柜物品。 */
    public static final DeferredItem<?> FAN_ITEM =
            ITEMS.registerSimpleBlockItem("computer_cabinet_fan", FAN);
    /** 磁带柜物品。 */
    public static final DeferredItem<?> TAPE_ITEM =
            ITEMS.registerSimpleBlockItem("computer_cabinet_tape", TAPE);
    /** 读卡柜物品。 */
    public static final DeferredItem<?> READER_ITEM =
            ITEMS.registerSimpleBlockItem("computer_card_reader", READER);

    // ── 数据接线柱（2026-12-30 · 6 向表面贴装小接线柱，无 BE）──────────────

    /** 数据接线柱（数据网络节点）。 */
    public static final DeferredBlock<DataConnectorBlock> DATA_CONNECTOR =
            BLOCKS.register("data_connector",
                    () -> new DataConnectorBlock(connectorProperties()));
    /** 数据接线柱方块物品。 */
    public static final DeferredItem<?> DATA_CONNECTOR_ITEM =
            ITEMS.registerSimpleBlockItem("data_connector", DATA_CONNECTOR);

    // ── 3 个物品 ────────────────────────────────────────────────────────────

    /** 数据线（连接接线柱用，堆叠 64）。 */
    public static final DeferredItem<DataCableItem> DATA_CABLE =
            ITEMS.register("data_cable", () -> new DataCableItem(new Item.Properties().stacksTo(64)));
    /**
     * 数据线轴（已装数据线，连接接线柱用，堆叠 64）—— 2026-12-31 线轴化新增；
     * 空线轴用 Create Addition 的 {@code createaddition:spool}。
     */
    public static final DeferredItem<DataCableSpoolItem> DATA_CABLE_SPOOL =
            ITEMS.register("data_cable_spool", () -> new DataCableSpoolItem(new Item.Properties().stacksTo(64)));
    /** 保养套件（小型机计算柜维护耗材）。 */
    public static final DeferredItem<Item> MAINTENANCE_KIT =
            ITEMS.registerSimpleItem("maintenance_kit", new Item.Properties());

    // ── BE 类型 ─────────────────────────────────────────────────────────────

    /** 6 种机柜共用 BE 类型（{@code unit_operations:computer_cabinet}）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ComputerCabinetBlockEntity>> CABINET_BE =
            BE_TYPES.register("computer_cabinet",
                    () -> BlockEntityType.Builder.of(ComputerCabinetBlockEntity::new,
                            CPU.get(), STORAGE.get(), PSU.get(), FAN.get(), TAPE.get(), READER.get())
                            .build(null));

    /** 7 个方块（6 机柜 + 数据接线柱）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(
            CPU, STORAGE, PSU, FAN, TAPE, READER, DATA_CONNECTOR);

    /** 10 个物品（6 机柜 + 数据接线柱方块物品 + 数据线轴 / 数据线中间件 / 保养套件）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = buildAllItems();

    private static List<DeferredItem<?>> buildAllItems() {
        List<DeferredItem<?>> out = new ArrayList<>(12);
        out.add(CPU_ITEM);
        out.add(STORAGE_ITEM);
        out.add(PSU_ITEM);
        out.add(FAN_ITEM);
        out.add(TAPE_ITEM);
        out.add(READER_ITEM);
        out.add(DATA_CONNECTOR_ITEM);
        out.add(DATA_CABLE_SPOOL);
        out.add(DATA_CABLE);
        out.add(MAINTENANCE_KIT);
        return List.copyOf(out);
    }

    /** 金属机件口径：石级硬度 / 需镐 / 金属声 / 活塞推不动。 */
    private static BlockBehaviour.Properties cabinetProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }

    /** 数据接线柱：表面贴装小柱体（无碰撞 / 不遮光 / 需镐 / 金属声 / 活塞推不动）。 */
    private static BlockBehaviour.Properties connectorProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(2.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .noCollission()
                .noOcclusion()
                .pushReaction(PushReaction.BLOCK);
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     * 顺序：方块 → 方块物品 / 物品 → BE 类型。
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
