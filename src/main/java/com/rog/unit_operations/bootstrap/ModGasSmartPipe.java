/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasSmartPipeBlock;
import com.rog.unit_operations.blockentity.GasSmartPipeBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>智能气体管（{@code gas_smart_pipe}）这一支的注册器</b> —— 方块 + BE 类型 + 方块物品，
 * 自包含的三个 {@link DeferredRegister}（同 {@link ModGasPump} / {@link ModGasPipe}
 * 「一支一表、可整体摘掉」口径）。
 *
 * <h2>注册顺序（三者不能反）</h2>
 * <ol>
 *   <li><b>方块</b>（BE 类型与方块物品都引用它）；</li>
 *   <li><b>BE 类型</b>（{@code Builder.of(..., GAS_SMART_PIPE.get())}）；</li>
 *   <li><b>方块物品</b>（{@code registerSimpleBlockItem}）。</li>
 * </ol>
 *
 * <h2>🔴 能力登记：一条都不登</h2>
 * 智能气体管是<b>输运件</b>（与管 / 阀 / 泵同口径）：
 * <ul>
 *   <li>不登记 {@code GasHandlers.GAS_HANDLER}（只有端点交：罐 / 收集室 / 机器气口 / 拓展口）；</li>
 *   <li>不登记 {@code Capabilities.FluidHandler.BLOCK}（隔离铁律：Create 永远看不见我们）。</li>
 * </ul>
 * 连接 / 过流判据由 {@code GasConnection}（{@code GasTransportBlock.canHaveFlowToward}）
 * 与 BE 的过滤门（{@code canPullFluidFrom}）回答。
 * <p>🔴 注册 id 写成<b>字符串字面量</b>（{@code check_lang_keys.py} 按字面量解析注册面）。
 */
public final class ModGasSmartPipe {

    private ModGasSmartPipe() {
    }

    /** 注册 id / 模型 / 资产文件名（逐字）。 */
    public static final String ID = "gas_smart_pipe";

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 智能气体管方块。 */
    public static final DeferredBlock<GasSmartPipeBlock> GAS_SMART_PIPE =
            BLOCKS.register("gas_smart_pipe",
                    () -> new GasSmartPipeBlock(ModGasBlocks.machineProperties()));

    /** 智能气体管的方块实体类型。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<GasSmartPipeBlockEntity>>
            GAS_SMART_PIPE_BE =
            BLOCK_ENTITY_TYPES.register("gas_smart_pipe",
                    () -> BlockEntityType.Builder
                            .of(GasSmartPipeBlockEntity::new, GAS_SMART_PIPE.get())
                            .build(null));

    /** 智能气体管的方块物品。 */
    public static final DeferredItem<BlockItem> GAS_SMART_PIPE_ITEM =
            ITEMS.registerSimpleBlockItem("gas_smart_pipe", GAS_SMART_PIPE);

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        BLOCK_ENTITY_TYPES.register(bus);
        ITEMS.register(bus);
    }

    /**
     * 能力登记钩子（挂到 mod 总线，与其余气体支同形）：<b>刻意什么都不登</b> ——
     * 输运件不交 {@code GAS_HANDLER}，也不交 {@code Capabilities.FluidHandler.BLOCK}。
     */
    public static void registerCapabilities(RegisterCapabilitiesEvent event) {
        // 2026-12-27 第 2 期：gas_smart_pipe 是输运件（轴向过流 + 过滤门）⇒ 不登记任何流体能力。
    }
}
