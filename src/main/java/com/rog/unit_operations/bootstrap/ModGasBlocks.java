/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasValveBlock;
import com.rog.unit_operations.blockentity.GasValveBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>气体管道族的静态方块注册表</b>（2026-12-27 第 5 期起只剩一件：气体阀门 {@code gas_valve}）
 * —— 自包含的一份 {@link DeferredRegister}，不往 {@link ModBlocks} / {@link ModPoolBlocks}
 * / {@link ModStructureBlocks} 里塞。
 * <p>沿革：分离器 {@code gas_separator} 已随第 5 期退役删除；{@code gas_tank} 自成一表。
 * <p>属性取向取自「金属机件」：石级硬度 / 需镐 / 金属声 / {@code noOcclusion()} /
 * 活塞推不动 / 非红石导体；{@code gas_valve} 的状态机来自 Create 父类
 * （facing × axis_along_first × enabled × waterlogged = 48 态）。
 */
public final class ModGasBlocks {

    private ModGasBlocks() {
    }

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /**
     * <b>全部方块的注册句柄</b>（当前仅气体阀门），物品注册 / 创造栏 / 自测共用。
     */
    public static final List<DeferredBlock<? extends Block>> ALL = new ArrayList<>();

    /**
     * 气体阀门的注册 id（🔴 这个 id 不许改：blockstate / model / loot_table / lang 都在引用它）。
     */
    public static final String VALVE_ID = "gas_valve";

    /**
     * <b>气体阀门（{@code gas_valve}）</b> —— 红石控制的<b>分路闸</b>，
     * {@code extends Create FluidValveBlock}，自建 BE 类型 {@link #GAS_VALVE_BE}。
     */
    public static final DeferredBlock<GasValveBlock> GAS_VALVE =
            BLOCKS.register(VALVE_ID, () -> new GasValveBlock(machineProperties()));

    /**
     * <b>方块实体类型注册器</b> —— 只装阀门的 BE 类型（{@link #GAS_VALVE_BE}）。
     */
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /**
     * <b>气体阀门的方块实体类型（自建）</b> —— 不能复用 Create 的
     * {@code AllBlockEntityTypes.FLUID_VALVE}（白名单锁死，子类方块塞不进去）。
     */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<GasValveBlockEntity>>
            GAS_VALVE_BE =
            BLOCK_ENTITY_TYPES.register(VALVE_ID,
                    () -> BlockEntityType.Builder
                            .of(GasValveBlockEntity::new, GAS_VALVE.get())
                            .build(null));

    static {
        ALL.add(GAS_VALVE);
    }

    /**
     * 气体阀门等金属机件共用的属性。
     */
    public static BlockBehaviour.Properties machineProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .sound(SoundType.METAL)
                .requiresCorrectToolForDrops()
                .noOcclusion()
                .pushReaction(PushReaction.BLOCK)
                .isRedstoneConductor((state, level, pos) -> false);
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        // 🔴 BE 类型引用方块 ⇒ 排在 BLOCKS 之后（同 ModGasPipe 口径）。
        BLOCK_ENTITY_TYPES.register(bus);
    }

    /**
     * 能力钩子（空）：2026-12-27 换皮后 {@code gas_valve} 是输运件（轴向过流，无库存）
     * ⇒ 撤 {@code GAS_HANDLER} 登记；连接 / 通断由 {@code GasTransportBlock} 回答。
     *
     * @param event 能力注册事件（mod 总线）
     */
    public static void registerCapabilities(RegisterCapabilitiesEvent event) {
        // 2026-12-27 换皮：gas_valve 是输运件（轴向过流，无库存）⇒ 撤 GAS_HANDLER 登记。
        // 连接 / 通断改由 GasTransportBlock.canHaveFlowToward / canPullFluidFrom 回答。
    }
}
