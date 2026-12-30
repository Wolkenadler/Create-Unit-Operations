/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasPipeBlock;
import com.rog.unit_operations.blockentity.GasPipeBlockEntity;
import com.rog.unit_operations.gas.GasHandlers;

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
 * <b>气体管道这一支的注册器</b> —— 管道本体（{@code gas_pipe}，带 BE）。自包含的三个
 * {@link DeferredRegister}，不往 {@link ModGasBlocks} / {@link ModGasPump} 里塞
 * （同「一支一表、可整体摘掉」口径）。
 * <p>2026-12-27 第 5 期：旧变径气体接口 {@code gas_port} 已退役并从本类删除；
 * 本类只保留 {@code gas_pipe} 的方块 / BE / 物品注册。
 *
 * <h2>🔴 注册顺序（三者不能反）</h2>
 * <ol>
 *   <li><b>方块</b>（BE 类型与方块物品都引用它）；</li>
 *   <li><b>BE 类型</b>（{@code Builder.of(..., X.get())}；参数延迟求值，但顺序仍须在后）；</li>
 *   <li><b>方块物品</b>（{@code registerSimpleBlockItem}）。</li>
 * </ol>
 * ⚠️ 反了会拿到 null（症状是「运行期方块不 tick」/「物品拿不到」）。
 *
 * <h2>🔴 为什么管道的 BE 类型必须自建</h2>
 * Create 的 {@code AllBlockEntityTypes.FLUID_PIPE} 用 {@code .validBlocks(AllBlocks.FLUID_PIPE)}
 * 白名单锁死，子类方块塞不进去（核实文档 §四.1）。自建口径照 {@link ModPoolBlockEntities}。
 *
 * <h2>🔴 能力登记（2026-12-27 换皮之后）</h2>
 * {@code gas_pipe} 是输运件（无库存）⇒ <b>不登记</b> {@code GAS_HANDLER}；
 * 连接 / 通过判据由 {@code GasConnection} + {@code GasTransportBlock} 回答。
 * {@link #registerCapabilities} 保留为空钩子（与其余气体支同形）。
 * <p>🔴 <b>能力对象是 {@code unit_operations:gas_handler}（{@code GasHandlers.GAS_HANDLER}），
 * 不是 {@code Capabilities.FluidHandler.BLOCK}</b> —— 后者是 Create 也看得见的全局能力，
 * 谁登记它谁就被 Create 的管网认走（用户报的「串线」）。P2 之前本工程整套端点件登记的都是
 * 后者；P2 起逐件换成我们自己的（见 {@code 思路-自建气体管网.md} §2.4 / §4.1 C7a）。
 * <p>🔸 <b>沿革</b>：2026-10-03 汇流节那一轮这里曾多一条「{@code gas_pipe} 在
 * {@code manifold=true} 时交出 {@code FluidHandler.BLOCK}」；<b>P1 删掉它</b>（隔离），
 * <b>P2 换成我们自己的能力重新登记</b>（管道既是端点件的邻居，也是端点件入向读取的来源）。
 *
 * <p>🔸 方块属性<b>复用</b> {@link ModGasBlocks#machineProperties()}（同一族金属机件口径）。
 */
public final class ModGasPipe {

    private ModGasPipe() {
    }

    /** 管道注册 id / 模型 / 资产文件名（逐字）。 */
    public static final String PIPE_ID = "gas_pipe";
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    // ── 管道本体 ───────────────────────────────────────────────────────────

    /** 气体管道方块（2026-10-04 P1 起<b>自建</b>：继承原版 {@code PipeBlock}）。 */
    public static final DeferredBlock<GasPipeBlock> GAS_PIPE =
            BLOCKS.register(PIPE_ID, () -> new GasPipeBlock(ModGasBlocks.machineProperties()));

    /** 管道的方块实体类型（自建；见类 javadoc）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<GasPipeBlockEntity>> GAS_PIPE_BE =
            BLOCK_ENTITY_TYPES.register(PIPE_ID,
                    () -> BlockEntityType.Builder.of(GasPipeBlockEntity::new, GAS_PIPE.get()).build(null));

    /** 管道的方块物品。 */
    public static final DeferredItem<BlockItem> GAS_PIPE_ITEM =
            ITEMS.registerSimpleBlockItem(PIPE_ID, GAS_PIPE);

    /**
     * 挂载三个注册器（顺序见类 javadoc）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        BLOCK_ENTITY_TYPES.register(bus);
        ITEMS.register(bus);
    }

    /**
     * 能力钩子（空）：输运件不交 {@code GAS_HANDLER}；旧 {@code gas_port} 已退役。
     *
     * @param event 能力注册事件（mod 总线）
     */
    public static void registerCapabilities(RegisterCapabilitiesEvent event) {
        // 2026-12-27 换皮：gas_pipe 是输运件（无库存）⇒ 撤 GAS_HANDLER 登记。
        // 2026-12-27 第 5 期：gas_port 已退役 ⇒ 本方法为空钩子。
        // 连接判据由 GasConnection（GasTransportBlock + canHaveFlowToward）回答。
    }
}
