/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.PortExtenderBlock;
import com.rog.unit_operations.blockentity.PortExtenderBlockEntity;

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

/**
 * <b>拓展接口（{@code port_extender}）自包含注册器</b> —— 方块 + 方块物品
 * + 存在性 BE 类型（共 1 个方块）。
 *
 * <h2>🔴 为什么单独一支，不塞进 {@link ModMachinePorts} / {@link ModMachineReservedPorts}</h2>
 * <ul>
 *   <li>{@link ModMachinePorts} 是「四个通用端口」的固定集合（自测 / 创造栏按件对齐），
 *       往那张表里加会改变「四件端口 + 两类 BE」的口径；</li>
 *   <li>{@link ModMachineReservedPorts} 是「7 个预留结构口」的固定集合（自测按 7 件计数）；</li>
 *   <li>拓展接口是<b>能力转发件</b>，不是机器结构格（不进任何 {@code MachineSpec}），
 *       独立成表最不容易碰坏既有计数。</li>
 * </ul>
 *
 * <h2>🔴 为什么有 BE（但不存任何东西）</h2>
 * 四类能力全部按<b>方块</b>登记在 {@link ModBlockCapabilities}；这里挂
 * {@link PortExtenderBlockEntity} 只是为了让创想附加连接器<b>自动模式</b>能识别
 * （{@code ConnectorMode.test} 先查 {@code getBlockEntity}，无 BE 直接 {@code None}），
 * 与 {@code machine_fe_port} / {@code machine_stress_port} 同一先例。0 tick / 0 包。
 *
 * <h2>🔴 资源清单（由 {@code 工具/gen_port_extender_assets.py} 生成）</h2>
 * <ul>
 *   <li>{@code blockstates/port_extender.json}：{@code facing} 四向（y = 0/90/180/270）；</li>
 *   <li>{@code models/block/port_extender.json} + {@code models/item/port_extender.json}；</li>
 *   <li>{@code textures/block/v4p_port_extender_{north,south,east,west,up,down}.png}；</li>
 *   <li>{@code data/unit_operations/loot_table/blocks/port_extender.json}；</li>
 *   <li>lang：{@code block.unit_operations.port_extender} / {@code item.unit_operations.port_extender}。</li>
 * </ul>
 */
public final class ModPortExtender {

    private ModPortExtender() {
    }

    /** 方块 / 方块物品 / BE 类型的注册 id 逐字 {@code port_extender}。 */
    public static final String ID = "port_extender";

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器（只有存在性 BE）。 */
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /**
     * 拓展接口方块（水平四向 FACING；能力转发在 {@link ModBlockCapabilities}）。
     * <p>注册 id 用字面量 {@code "port_extender"}（不是 {@link #ID} 常量）：
     * {@code 工具/check_lang_keys.py} 按注册调用的字面量实参解析方块 / 物品 id，
     * 写成常量会让解析器失效（fail-closed 直接非零退出）。
     */
    public static final DeferredBlock<PortExtenderBlock> BLOCK =
            BLOCKS.register("port_extender", () -> new PortExtenderBlock(properties()));

    /** 拓展接口方块物品（创造栏 / 掉落表读它）。 */
    public static final DeferredItem<BlockItem> ITEM =
            ITEMS.registerSimpleBlockItem("port_extender", BLOCK);

    /** 存在性 BE 类型（连接器自动模式的前提；0 tick / 0 包，不参与能力）。 */
    public static final DeferredHolder<BlockEntityType<?>,
            BlockEntityType<PortExtenderBlockEntity>> BE =
            BLOCK_ENTITY_TYPES.register("port_extender", () -> BlockEntityType.Builder.of(
                    PortExtenderBlockEntity::new, BLOCK.get()).build(null));

    /**
     * 金属机件口径：与 {@link ModMachinePorts} 及其他端口逐字一致
     * （金属色 / 石级硬度 / 需镐 / 金属声 / 活塞推不动 / noOcclusion / 非红石导体）。
     * <p>{@code noOcclusion()} 必须保留：模型是整块贴图但仍按端口家族口径，
     * 避免与相邻端口 / 结构件的面剔除判断不一致。
     */
    private static BlockBehaviour.Properties properties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK)
                .noOcclusion()
                .isRedstoneConductor((state, level, pos) -> false);
    }

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     * 顺序：方块 → 方块物品 → BE 类型（BE builder 引用方块，必须后挂）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BLOCK_ENTITY_TYPES.register(bus);
    }
}
