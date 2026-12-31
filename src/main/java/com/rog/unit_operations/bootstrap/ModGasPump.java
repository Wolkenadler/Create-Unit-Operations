/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasKinetics;
import com.rog.unit_operations.block.GasPumpBlock;
import com.rog.unit_operations.block.GasPumpShapes;
import com.rog.unit_operations.blockentity.GasPumpBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>往复气泵（{@code gas_pump}）这一支的注册器</b> —— 方块 + BE 类型 + 方块物品，
 * 自包含的三个 {@link DeferredRegister}，不往 {@link ModGasBlocks} / {@link ModBlockEntities}
 * 里塞（同那两支「一支一表、可整体摘掉」口径）。
 *
 * <h2>🔴 为什么单开一支，不并进 {@link ModGasBlocks}</h2>
 * 那支的 {@code ALL} 是「循环 {@code GasShapes.IDS} 注册、物品侧再按同一顺序取名」——
 * 泵不在 {@code GasShapes.IDS} 里（它带 BE、形状表另开，见 {@code GasPumpShapes}）。
 * 把它塞进 {@code ALL} 会让物品注册的下标与 {@code GasShapes.IDS} 对不上（越界）。
 * ⇒ 单开这一支，只装这一件。
 *
 * <h2>🔴 注册顺序（三者不能反）</h2>
 * <ol>
 *   <li><b>方块</b>（BE 类型与方块物品都引用它）；</li>
 *   <li><b>BE 类型</b>（{@code Builder.of(..., GAS_PUMP.get())} —— 参数延迟求值，
 *       但顺序仍须在方块之后）；</li>
 *   <li><b>方块物品</b>（{@code registerSimpleBlockItem(ID, GAS_PUMP)}）。</li>
 * </ol>
 * ⚠️ 反了会拿到 null（症状是「运行期某个方块不 tick」/「物品拿不到」）。
 *
 * <p>🔸 方块属性<b>复用</b> {@link ModGasBlocks#machineProperties()}（同一族的金属机件口径），
 * 不另抄一份 —— 抄一份就是给「漂移」留位置。
 */
public final class ModGasPump {

    private ModGasPump() {
    }

    /** 注册 id —— 逐字等于 {@link GasPumpShapes#ID}（形状表与注册共用一个字面量）。 */
    public static final String ID = GasPumpShapes.ID;

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /**
     * 往复气泵方块。
     * <p>🔴 2026-10-04：比同族多叠一条 {@code lightLevel} —— 「吃到应力就亮」的小红灯的
     * <b>方块级光</b>（Sodium 下唯一生效的那一层）。判据在纯类
     * {@link GasKinetics#lampBlockLight(boolean)}，满值
     * {@link GasKinetics#INDICATOR_BLOCK_LIGHT} = 7（与机床照明灯的 15 刻意不同）。
     */
    public static final DeferredBlock<GasPumpBlock> GAS_PUMP =
            BLOCKS.register(ID, () -> new GasPumpBlock(ModGasBlocks.machineProperties()
                    .lightLevel(state -> GasKinetics.lampBlockLight(
                            state.getValue(GasPumpBlock.LIT)))));

    /** 往复气泵的方块实体类型（只为手轮开关存状态）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<GasPumpBlockEntity>> GAS_PUMP_BE =
            BLOCK_ENTITY_TYPES.register(ID,
                    () -> BlockEntityType.Builder.of(GasPumpBlockEntity::new, GAS_PUMP.get()).build(null));

    /** 往复气泵的方块物品（没有它 ⇒ 创造栏拿不到、放下了也拆不回）。 */
    public static final DeferredItem<BlockItem> GAS_PUMP_ITEM =
            ITEMS.registerSimpleBlockItem(ID, GAS_PUMP);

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

    // ══════════════════════════════════════════════════════════════════════
    //  流体能力登记（2026-10-04：修「管道不识别往复气泵」）
    // ══════════════════════════════════════════════════════════════════════

    // 2026-12-27 换皮：泵是输运件 + 压力源 —— 不再设 STRUCTURAL_PORT，也不登记 GAS_HANDLER。
    public static void registerCapabilities(RegisterCapabilitiesEvent event) {
        // 2026-12-27 换皮：gas_pump 是输运件 + 压力源（无库存、不交 GAS_HANDLER）⇒
        // 撤 STRUCTURAL_PORT 登记。进气 / 出气两面由 GasPumpBlock.canHaveFlowToward 回答。
    }
}
