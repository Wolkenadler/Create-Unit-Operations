/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ResearchDeskBlock;
import com.rog.unit_operations.blockentity.ResearchDeskBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.Item;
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
 * <b>木质研究桌（{@code research_desk}）注册</b> —— 1 方块 + 1 方块物品 + 1 BE 类型。
 *
 * <p>属性：{@code MapColor.WOOD} · 硬度 2.0 / 抗爆 3.0 · {@code SoundType.WOOD} · 斧 / 镐可挖
 * （{@code mineable/axe} + {@code mineable/pickaxe}）· {@code noOcclusion()} · 活塞推不动。
 * <p>顺序：方块 → 方块物品 → BE 类型（BE 类型引用方块，必须排在方块之后）。
 */
public final class ModResearchDesk {

    private ModResearchDesk() {
    }

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 木质研究桌方块。 */
    public static final DeferredBlock<ResearchDeskBlock> RESEARCH_DESK =
            BLOCKS.register("research_desk", () -> new ResearchDeskBlock(deskProperties()));

    /** 木质研究桌方块物品。 */
    public static final DeferredItem<?> RESEARCH_DESK_ITEM =
            ITEMS.registerSimpleBlockItem("research_desk", RESEARCH_DESK);

    /** 木质研究桌 BE 类型。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ResearchDeskBlockEntity>> BE =
            BE_TYPES.register("research_desk",
                    () -> BlockEntityType.Builder.of(ResearchDeskBlockEntity::new,
                            RESEARCH_DESK.get()).build(null));

    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(RESEARCH_DESK);
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(RESEARCH_DESK_ITEM);

    private static BlockBehaviour.Properties deskProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.WOOD)
                .strength(2.0F, 3.0F)
                .sound(SoundType.WOOD)
                .noOcclusion()
                .pushReaction(PushReaction.BLOCK);
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
