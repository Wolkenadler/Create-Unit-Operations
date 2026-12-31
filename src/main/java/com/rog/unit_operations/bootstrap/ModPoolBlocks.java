/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ChemistryPoolBlock;
import com.rog.unit_operations.block.ElectrolysisPoolBlock;

import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>两台池子方块</b>（化学反应池 / 电解池）的注册表 —— 自包含的一份
 * {@link DeferredRegister}，不往 {@link ModBlocks} 里塞。
 *
 * <p>🔸 独立成表的好处：这一整块（方块 + 物品 + BE + 能力 + 资产）可以整体摘掉，
 * 而不用在一张已经装了两台机床的大表里做减法。
 *
 * <p>属性取向取自「金属机件」：石级硬度 / 需镐 / 金属声 / {@code noOcclusion()}
 * （池子模型画不满一格，去掉它邻居的面会被错误剔除）。
 *
 * <p>🔴 <b>方块状态里带 {@code facing}</b>（两台终端都用普通方块类，{@code FACING =
 * BlockStateProperties.FACING_HOPPER}，与 {@code BasinBlock.FACING} 同一实例）——
 * 所以资产树里的 {@code blockstates/*.json} <b>必须显式列出 5 个朝向变体</b>
 * （down/north/east/south/west）；美术预览给的是「无属性方块」的单变体 {@code ""}，
 * 直接铺进去会变成 missing model。
 */
public final class ModPoolBlocks {

    private ModPoolBlocks() {
    }

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /**
     * <b>第四代化学反应池终端</b>（{@code chemistry_pool_terminal}，2026-12-26）——
     * 方块类 {@link ChemistryPoolBlock} / BE 类型 {@code ChemistryPoolBlockEntity} /
     * 能力登记，是 v4 {@code MachineSpecsLibrary} 里 {@code chemistry_pool} 的正式 CONTROLLER 方块。
     * <p>2026-12-26 旧 {@code chemistry_pool} 方块已整体删除（注册 / 物品 / 资源）。
     */
    public static final DeferredBlock<ChemistryPoolBlock> CHEMISTRY_POOL_TERMINAL =
            BLOCKS.register("chemistry_pool_terminal",
                    () -> new ChemistryPoolBlock(poolProperties()));

    /**
     * <b>第四代电解池终端</b>（{@code electrolysis_pool_terminal}，2026-12-26）——
     * 方块类 {@link ElectrolysisPoolBlock} / BE 类型 {@code ElectrolysisCellBlockEntity} /
     * 能力登记，是 v4 {@code MachineSpecsLibrary} 里 {@code electrolysis_pool} 的正式 CONTROLLER 方块。
     * <p>2026-12-26 旧 {@code electrolysis_pool} 方块已整体删除（注册 / 物品 / 资源）。
     * <p>2026-12-30：方块类从旧 {@code ElectrolysisCellBlock}（Create 工作盆子类 + 旧 BER）
     * 换成普通方块 {@link ElectrolysisPoolBlock}（形状/碰撞整块、RenderShape.MODEL、无 BER）。
     */
    public static final DeferredBlock<ElectrolysisPoolBlock> ELECTROLYSIS_POOL_TERMINAL =
            BLOCKS.register("electrolysis_pool_terminal",
                    () -> new ElectrolysisPoolBlock(poolProperties()));

    /**
     * <b>方块注册名 → 机器 spec id</b>（{@code MachineSpecs.byId} 的键）。
     *
     * <p>第四代终端方块在注册表里是 {@code chemistry_pool_terminal} /
     * {@code electrolysis_pool_terminal}，但 spec id / 配方 / 手册仍沿用
     * {@code chemistry_pool} / {@code electrolysis_pool} ⇒ 这里做一次映射。
     * 旧池方块名（已删除） / 其它方块名原样返回。
     *
     * @param path 方块注册名（{@code BuiltInRegistries.BLOCK.getKey(...).getPath()}）
     * @return 机器 spec id
     */
    public static String machineIdForBlockPath(String path) {
        if ("chemistry_pool_terminal".equals(path)) {
            return "chemistry_pool";
        }
        if ("electrolysis_pool_terminal".equals(path)) {
            return "electrolysis_pool";
        }
        return path;
    }

    private static BlockBehaviour.Properties poolProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.0F, 6.0F)
                .sound(SoundType.METAL)
                .requiresCorrectToolForDrops()
                .noOcclusion()
                .isRedstoneConductor((state, level, pos) -> false);
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
    }
}
