/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.MagneticPressBlock;
import com.rog.unit_operations.blockentity.MagneticPressBlockEntity;

import net.minecraft.core.registries.Registries;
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
 * <b>磁场取向压机（{@code magnetic_press}）的控制器注册</b> —— 多方块试点。
 *
 * <h2>🔴 只注册「中控面板」三件套</h2>
 * 方块 + 方块物品 + BE 类型。旧版的 1×1 独立工作能力（背面轴 / 侧面 FE /
 * Create 压机行为）<b>已删除</b>；FE / 应力 / 物品进出全部由
 * {@link ModMachinePorts} 的四个端口方块承担，能力统一登记在
 * {@link ModBlockCapabilities}。
 *
 * <h2>🔴 为什么本类不再有 {@code registerCapabilities}</h2>
 * 控制器本身不暴露任何能力（用户口径：外部只能从端口进）。留着一条
 * {@code registerBlockEntity(EnergyStorage)} 会让连接器贴控制器任意一面都能充，
 * 端口就失去意义。能力注册的「唯一入口」是 {@link ModBlockCapabilities}。
 */
public final class ModMagneticPress {

    private ModMagneticPress() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 磁场取向压机方块。 */
    public static final DeferredBlock<MagneticPressBlock> PRESS =
            BLOCKS.register("magnetic_press",
                    () -> new MagneticPressBlock(machineProperties()));

    /** 磁场取向压机方块物品。 */
    public static final DeferredItem<?> ITEM =
            ITEMS.registerSimpleBlockItem("magnetic_press", PRESS);

    /** BE 类型。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<MagneticPressBlockEntity>> BE =
            BE_TYPES.register("magnetic_press",
                    () -> BlockEntityType.Builder.of(MagneticPressBlockEntity::new,
                            PRESS.get(), ModMachineConsoles.MAGNETIC_PRESS_CONSOLE.get())
                            .build(null));

    /** 金属机件口径：石级硬度 / 需镐 / 金属声 / 活塞推不动 / 非红石导体。 */
    private static BlockBehaviour.Properties machineProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK)
                .noOcclusion();   // 背轴 / FE 端子 / 压头凸出格体
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     * 顺序：方块 → 物品 → BE 类型。
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }

}
