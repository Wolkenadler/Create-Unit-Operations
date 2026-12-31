/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.FermenterConsoleBlock;
import com.rog.unit_operations.block.FermenterVatBlock;
import com.rog.unit_operations.blockentity.FermenterMachineBlockEntity;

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

import java.util.List;

/**
 * <b>发酵浸取罐注册：中控台（{@code machine_console_fermenter}）+ 专属槽体（{@code fermenter_vat}）</b>
 * （2026-12-31；专属槽体为同日用户批准追加）。
 *
 * <p>独立一路（fermenter-dev）的自包含注册类：中控台方块 / 物品 + 专属 BE 类型
 * {@code unit_operations:fermenter_machine}（{@link FermenterMachineBlockEntity} 继承
 * {@code GasMachineBlockEntity}，机器 id 固定 {@code fermenter}），以及专属发酵罐槽体
 * {@code fermenter_vat}（{@link FermenterVatBlock}：6 布尔连纹 64 态 + 专属罐体形状，
 * <b>不带 BE</b>，BE 仍只绑中控台）。
 * 结构真值见 {@code multiblock/FermenterSpec.java}（5×5×4，控制器 (2,0,4) 朝南）；
 * 配方 {@code ferment_wheat_protein} / {@code ferment_caffeine_extract} 走
 * {@code unit_operations:machine_recipe}（machine = {@code fermenter}）。
 *
 * <p>接入点（2026-12-31 已全部接好；本类故意**不并入** {@code gas_machine} BE 类型与
 * {@code ModGasMachines.ALL_*}，避免与共享中控台清单耦合）：
 * <ul>
 *   <li>{@code UnitOperations} 构造里调用 {@link #register(IEventBus)}（排在 ModRecipes 之前）；</li>
 *   <li>{@code MachineSpecs} 静态块注册 {@code FermenterSpec.SPEC}；</li>
 *   <li>{@code GasMachineBalance} 追加 {@code FERMENTER} / {@code CONSOLE_FERMENTER} 常量、
 *       {@code KNOWN_MACHINES} 末尾与两向映射（配方 {@code machine} 校验 / 端口反查用）；</li>
 *   <li>{@code ModCreativeTabs}（{@code machine.consoles_fermenter} 分区）/
 *       {@code GasMachineCategory} / {@code UnitOperationsJeiPlugin} /
 *       {@code ResearchTerminalScreen} 图标兜底 / {@code BlueprintInstaller} 蓝图清单；</li>
 *   <li>{@code ALL_BLOCKS / ALL_ITEMS} 各 <b>2 项</b>（顺序 console → vat；自测与创造栏展示共用这一份）。</li>
 * </ul>
 *
 * <p>🔸 {@code fermenter_vat} 的 blockstate 为 6 布尔 64 变体（{@code cn/cs/ce/cw/cu/cd}，
 * 继承自 {@code V5ConnectedBlock}；{@code cu/cd} 不影响模型选型），模型
 * {@code models/block/fermenter_vat_cNN.json}、物品模型、掉落表与贴图由 ranged-data 负责；
 * 本类只登记方块 / 物品并给出属性与专属形状。
 */
public final class ModFermentMachines {

    private ModFermentMachines() {
    }

    /** 机器 id（{@code MachineSpecs.byId} / 配方 {@code machine} 字段 / 研究节点 machine 共用）。 */
    public static final String MACHINE_ID = "fermenter";

    /** 中控台方块注册名（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_ID = "machine_console_fermenter";

    /** 专属发酵罐槽体注册名（{@code FermenterSpec} y=1 的 3×3 九格）。 */
    public static final String FERMENTER_VAT_ID = "fermenter_vat";

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 发酵浸取罐中控台（{@code machine_console_fermenter}，机器 id {@code fermenter}）。 */
    public static final DeferredBlock<FermenterConsoleBlock> FERMENTER_CONSOLE =
            BLOCKS.register(CONSOLE_ID,
                    () -> new FermenterConsoleBlock(consoleProperties(), MACHINE_ID));

    /** 发酵浸取罐中控台物品。 */
    public static final DeferredItem<BlockItem> FERMENTER_CONSOLE_ITEM =
            ITEMS.registerSimpleBlockItem(CONSOLE_ID, FERMENTER_CONSOLE);

    /**
     * 发酵浸取罐专属槽体（{@code fermenter_vat}）—— 5×5×4 布局 y=1 的 3×3 九格使用；
     * 继承 {@link V5ConnectedBlock} 的 6 布尔连纹（64 态），形状为专属罐体（底座 / 四壁 / 内部下部实体）。
     */
    public static final DeferredBlock<FermenterVatBlock> FERMENTER_VAT =
            BLOCKS.register(FERMENTER_VAT_ID,
                    () -> new FermenterVatBlock(vatProperties()));

    /** 发酵浸取罐专属槽体物品。 */
    public static final DeferredItem<BlockItem> FERMENTER_VAT_ITEM =
            ITEMS.registerSimpleBlockItem(FERMENTER_VAT_ID, FERMENTER_VAT);

    /**
     * 发酵浸取罐的专属 BE 类型（{@code unit_operations:fermenter_machine}）。
     * <p>与共享的 {@code gas_machine} 类型并存：{@link FermenterMachineBlockEntity} 继承
     * {@code GasMachineBlockEntity}，所有按 {@code instanceof GasMachineBlockEntity} 分派的
     * 能力与菜单照常命中。
     */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<FermenterMachineBlockEntity>> BE =
            BE_TYPES.register("fermenter_machine",
                    () -> BlockEntityType.Builder.of(FermenterMachineBlockEntity::new,
                            FERMENTER_CONSOLE.get()).build(null));

    /** 2 个方块（创造栏 / 自测 / 集成并入用；顺序 console → vat）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(FERMENTER_CONSOLE, FERMENTER_VAT);

    /** 2 个物品（创造栏 / 自测 / 集成并入用；顺序 console → vat）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(FERMENTER_CONSOLE_ITEM, FERMENTER_VAT_ITEM);

    /** 完整实心中控台口径（与其它中控台一致，不 noOcclusion）。 */
    private static BlockBehaviour.Properties consoleProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }

    /**
     * 专属槽体 {@code fermenter_vat} 属性：照 v5 造型件口径（金属 / 需镐 / 石级硬度 3.5F,6.0F /
     * 金属声 / 活塞推不动 / {@code noOcclusion()}——子盒子造型件必须）。
     */
    private static BlockBehaviour.Properties vatProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK)
                .noOcclusion();
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
