/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ItemInputPortBlock;
import com.rog.unit_operations.block.ItemOutputPortBlock;
import com.rog.unit_operations.block.MachineFePortBlock;
import com.rog.unit_operations.block.MachineStressPortBlock;
import com.rog.unit_operations.blockentity.MachineFePortBlockEntity;
import com.rog.unit_operations.blockentity.MachineStressPortBlockEntity;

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
 * <b>通用多方块端口方块</b> —— 自包含的一支注册器：4 个方块 + 4 个方块物品
 * + 2 个 BE 类型（FE 存在性 BE / 应力 KineticBlockEntity）。
 *
 * <h2>🔴 为什么独立成表，不塞进 {@link ModProcessStations} / {@link ModMagneticPress}</h2>
 * 这 4 件是<b>框架件</b>：磁压机用，后面 22 台机器也用。塞进某一台机器的注册表
 * 会让「这台机器的方块数」判据漂移，也不利于以后整体替换美术。
 *
 * <h2>🔴 端口 id 逐字固定</h2>
 * {@code item_input_port} / {@code item_output_port} / {@code machine_fe_port} /
 * {@code machine_stress_port} —— 布局表（{@link com.rog.unit_operations.multiblock.MachineSpecs}）、
 * 能力 provider、lang、loot、模型全部按这四个 id 对齐，改名要四处一起改。
 *
 * <h2>🔴 只有 FE / 应力有 BE</h2>
 * <ul>
 *   <li><b>FE</b>：需要「存在性 BE」让创想附加连接器自动模式能识别；</li>
 *   <li><b>应力</b>：需要 {@code KineticBlockEntity} 进 Create 传动网络；</li>
 *   <li><b>两个物品口</b>：方块级能力即可，<b>不挂 BE</b>（少存档、少 ticker 解析）。</li>
 * </ul>
 *
 * <h2>🔴 能力不在这里登记</h2>
 * 全部集中到 {@link ModBlockCapabilities}（工程口径：能力注册只有一处）。
 * 本类只负责方块 / 物品 / BE 类型。
 */
public final class ModMachinePorts {

    private ModMachinePorts() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 物品输入口 id。 */
    public static final String ITEM_IN_ID = "item_input_port";
    /** 物品输出口 id。 */
    public static final String ITEM_OUT_ID = "item_output_port";
    /** FE 电力口 id。 */
    public static final String FE_ID = "machine_fe_port";
    /** 应力口 id。 */
    public static final String STRESS_ID = "machine_stress_port";

    /** 物品输入口方块。 */
    public static final DeferredBlock<ItemInputPortBlock> ITEM_IN_BLOCK =
            BLOCKS.register(ITEM_IN_ID, () -> new ItemInputPortBlock(properties()));

    /** 物品输出口方块。 */
    public static final DeferredBlock<ItemOutputPortBlock> ITEM_OUT_BLOCK =
            BLOCKS.register(ITEM_OUT_ID, () -> new ItemOutputPortBlock(properties()));

    /** FE 电力口方块（蓝色端子）。 */
    public static final DeferredBlock<MachineFePortBlock> FE_BLOCK =
            BLOCKS.register(FE_ID, () -> new MachineFePortBlock(properties()));

    /** 应力口方块（铜色轴孔）。 */
    public static final DeferredBlock<MachineStressPortBlock> STRESS_BLOCK =
            BLOCKS.register(STRESS_ID, () -> new MachineStressPortBlock(properties()));

    /** 物品输入口方块物品。 */
    public static final DeferredItem<BlockItem> ITEM_IN_ITEM =
            ITEMS.registerSimpleBlockItem(ITEM_IN_ID, ITEM_IN_BLOCK);

    /** 物品输出口方块物品。 */
    public static final DeferredItem<BlockItem> ITEM_OUT_ITEM =
            ITEMS.registerSimpleBlockItem(ITEM_OUT_ID, ITEM_OUT_BLOCK);

    /** FE 电力口方块物品。 */
    public static final DeferredItem<BlockItem> FE_ITEM =
            ITEMS.registerSimpleBlockItem(FE_ID, FE_BLOCK);

    /** 应力口方块物品。 */
    public static final DeferredItem<BlockItem> STRESS_ITEM =
            ITEMS.registerSimpleBlockItem(STRESS_ID, STRESS_BLOCK);

    /** FE 口的「存在性 BE」类型（连接器自动模式的前提；0 tick / 0 包）。 */
    public static final DeferredHolder<BlockEntityType<?>,
            BlockEntityType<MachineFePortBlockEntity>> FE_BE =
            BLOCK_ENTITY_TYPES.register(FE_ID, () -> BlockEntityType.Builder.of(
                    MachineFePortBlockEntity::new, FE_BLOCK.get()).build(null));

    /** 应力口的 KineticBlockEntity 类型（进 Create 传动网络）。 */
    public static final DeferredHolder<BlockEntityType<?>,
            BlockEntityType<MachineStressPortBlockEntity>> STRESS_BE =
            BLOCK_ENTITY_TYPES.register(STRESS_ID, () -> BlockEntityType.Builder.of(
                    MachineStressPortBlockEntity::new, STRESS_BLOCK.get()).build(null));

    /**
     * 金属机件口径：与 19 站 / 竖炉端口逐字一致
     * （石级硬度 / 需镐 / 金属声 / 活塞推不动 / 非红石导体）。
     * <p>{@code noOcclusion()} 必须保留：端口模型有凹槽 / 端子凸出，不加它会让
     * 邻居的面被错误剔除（洞里透出天空）。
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
