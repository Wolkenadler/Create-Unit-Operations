/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.MachineReservedPortBlock;
import com.rog.unit_operations.block.MachineReservedPortDefs;
import com.rog.unit_operations.blockentity.MachineReservedPortBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * <b>流体 / 气体预留端口注册器</b>（2026-11-26）—— 7 个结构口，4 向、无能力。
 * <p>它们让 03/04/07/08/09/11/12/13 的布局能搭满；流体 / 气体暂由各机器
 * 自己的控制器处理。
 */
public final class ModMachineReservedPorts {

    private ModMachineReservedPorts() {
    }

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    public static final List<DeferredBlock<MachineReservedPortBlock>> ALL_BLOCKS =
            new ArrayList<>();

    public static final List<DeferredItem<BlockItem>> ALL_ITEMS =
            new ArrayList<>();

    static {
        for (MachineReservedPortDefs.Def def : MachineReservedPortDefs.ALL) {
            final String portId = def.id();
            DeferredBlock<MachineReservedPortBlock> block = BLOCKS.register(def.id(),
                    () -> new MachineReservedPortBlock(ModStructureBlocks.partProperties(), portId));
            ALL_BLOCKS.add(block);
            ALL_ITEMS.add(ITEMS.registerSimpleBlockItem(def.id(), block));
        }
    }

    /** 存在性 BE 类型注册器（0 tick / 0 包；只为让 {@code getBlockEntity} 非 null，不参与能力）。 */
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /**
     * 两口共用的「存在性 BE」类型（{@code machine_reserved_port}）。
     * <p>🔴 2026-12-29 修复：创想动力流体管（{@code FluidPropagator.hasFluidCapability} /
     * {@code FlowSource.FluidHandler.manageSource}）先查 {@code getBlockEntity(端口格)}，
     * 为 null 直接判无能力 / Blocked ⇒ 无 BE 的流体口「看着接上了但水灌不进去」。
     * 与 {@code machine_fe_port} / {@code port_extender} 的存在性 BE 同一先例。
     */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<MachineReservedPortBlockEntity>> BE =
            BLOCK_ENTITY_TYPES.register("machine_reserved_port", () -> BlockEntityType.Builder.of(
                    MachineReservedPortBlockEntity::new,
                    ALL_BLOCKS.stream().map(b -> (Block) b.get()).toArray(Block[]::new)).build(null));

    public static List<DeferredBlock<MachineReservedPortBlock>> blocks() {
        return Collections.unmodifiableList(ALL_BLOCKS);
    }

    public static List<DeferredItem<BlockItem>> items() {
        return Collections.unmodifiableList(ALL_ITEMS);
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BLOCK_ENTITY_TYPES.register(bus);
    }
}
