/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ArtificialBedrockBlock;

import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * 基岩合金块。
 *
 * <p>🔴 数值：硬度 <b>80</b>、爆炸抗性 <b>3600</b>
 * （下界合金块 50 / 1200 ⇒ ×1.6 与 ×3）。爆炸抗性给得更高 ——
 * 那是"这个材料不会被炸掉"的读法。
 *
 * <p>⚠️ 它<b>不是基岩</b>：基岩硬度是 -1（不可破坏）。这里是<b>可采集</b>的，只是很硬。
 *
 * <p>🔸 沿革（2026-12-28 机床 / 车床重置）：旧 3×2×2 放置铺满的 {@code machine_tool} /
 * {@code lathe}（master + 11 从方块）及其类已整体退役；两台机器改走新一系 v5 多方块，
 * 中控台注册在 {@link ModGasMachines}（{@code machine_console_lathe} /
 * {@code machine_console_machine_tool}），布局见
 * {@link com.rog.unit_operations.multiblock.MachiningMachineSpecs}。
 */
public final class ModBlocks {

    private ModBlocks() {
    }

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    public static final DeferredBlock<Block> BEDROCK_ALLOY_BLOCK =
            BLOCKS.register("bedrock_alloy_block", () -> new Block(
                    BlockBehaviour.Properties.of()
                            .mapColor(MapColor.COLOR_LIGHT_BLUE)
                            .strength(50.0F, 9999.0F)
                            .sound(SoundType.NETHERITE_BLOCK)
                            .requiresCorrectToolForDrops()));

    /** 方块物品 —— 挂在 {@link ModItems#ITEMS} 的注册器上（同一个命名空间）。 */
    public static final DeferredItem<BlockItem> BEDROCK_ALLOY_BLOCK_ITEM =
            ModItems.ITEMS.registerSimpleBlockItem("bedrock_alloy_block", BEDROCK_ALLOY_BLOCK);

    /**
     * <b>人工基岩</b>（{@code artificial_bedrock}）—— 终局可放置方块。
     * 外观用原版基岩贴图（{@code minecraft:block/bedrock}），仅基岩合金镐能破坏；
     * 抗爆 3,600,000、活塞不可推（{@link ArtificialBedrockBlock}）。
     */
    public static final DeferredBlock<Block> ARTIFICIAL_BEDROCK =
            BLOCKS.register("artificial_bedrock", () -> new ArtificialBedrockBlock(
                    BlockBehaviour.Properties.of()
                            .mapColor(MapColor.STONE)
                            .strength(50.0F, 3600000.0F)
                            .sound(SoundType.STONE)
                            .requiresCorrectToolForDrops()
                            .pushReaction(PushReaction.BLOCK)));

    /** 人工基岩的方块物品（与方块同 id；进创造栏）。 */
    public static final DeferredItem<BlockItem> ARTIFICIAL_BEDROCK_ITEM =
            ModItems.ITEMS.registerSimpleBlockItem("artificial_bedrock", ARTIFICIAL_BEDROCK);

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
    }
}
