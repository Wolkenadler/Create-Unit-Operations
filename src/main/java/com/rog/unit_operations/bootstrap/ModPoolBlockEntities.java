/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.blockentity.ChemistryPoolBlockEntity;
import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>两台池子的 BE 类型</b>。
 *
 * <h2>🔴 2026-12-27：池终端本体的 BE 级能力登记【已删除，不再重登】</h2>
 * 旧版这里在 {@code RegisterCapabilitiesEvent} 上给 {@code CHEMICAL_POOL} /
 * {@code ELECTROLYSIS_POOL} 重登物品 / 液体（化学池再加重气体、电解池再加能量），
 * 原因是旧工作盆基类只对 Create 的 {@code BASIN} 类型注册能力。
 * 新一系 V5 起两台池子都是多方块机器：所有进出走标准端口
 * （{@code item_input_port / item_output_port / machine_fluid_port / machine_gas_port /
 * machine_fe_port}），由 {@code ModBlockCapabilities} 的端口 provider 反查控制器 BE
 * 调 {@code getItemCapability() / getFluidPortCapability() / getGasPortCapability() /
 * getCombinedCapability() / getEnergyStorage()}。
 * 终端方块再挂 BE 级能力会让漏斗 / 管道 / 连接器绕过端口，也会让玉（Jade）
 * 把终端显示成「容器 + 4B 液罐」。控制器本体恒无能力。
 *
 * <h2>🔴 顺序</h2>
 * 本注册器必须在 {@link ModPoolBlocks#BLOCKS} <b>之后</b>挂载 ——
 * BE 类型引用方块，方块不存在时 {@code BlockEntityType.Builder.of(...)} 会拿到 null。
 */
public final class ModPoolBlockEntities {

    private ModPoolBlockEntities() {
    }

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 化学池新 BE 类型（只绑定第四代化学池终端方块）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ChemistryPoolBlockEntity>>
            CHEMICAL_POOL = BLOCK_ENTITY_TYPES.register("chemistry_pool",
            () -> BlockEntityType.Builder.of(ChemistryPoolBlockEntity::new,
                    ModPoolBlocks.CHEMISTRY_POOL_TERMINAL.get()).build(null));

    /** 电解池的 BE 类型（只绑定第四代电解池终端方块）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ElectrolysisCellBlockEntity>>
            ELECTROLYSIS_POOL = BLOCK_ENTITY_TYPES.register("electrolysis_pool",
            () -> BlockEntityType.Builder.of(ElectrolysisCellBlockEntity::new,
                    ModPoolBlocks.ELECTROLYSIS_POOL_TERMINAL.get()).build(null));

    public static void register(IEventBus bus) {
        BLOCK_ENTITY_TYPES.register(bus);
    }
}
