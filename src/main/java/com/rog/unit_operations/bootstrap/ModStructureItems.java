/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.StructureShapes;

import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.Block;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>光刻机 12 件结构件的方块物品</b> —— 一个自包含的 {@link DeferredRegister.Items}。
 *
 * <p>🔴 <b>没有方块物品 ⇒ 方块拿不到手里</b>（创造栏里也放不了它）。
 * 本工程对"方块物品挂在哪张表"的规矩是：
 * 看它是不是「这一支的方块」的直接产物 —— 这批结构件自成一模组分支 ⇒ 挂本表
 * （与 {@link ModPoolItems} 挂池子方块物品同一口径）。
 *
 * <p>🔴 <b>循环注册</b>：id 取自 {@link StructureShapes#IDS}、方块句柄取自
 * {@link ModStructureBlocks#ALL}，两者顺序逐字相同（{@code ALL} 就是按 {@code IDS}
 * 的顺序建的）⇒ 不存在"某一件物品的 id 与方块对不上"这种抄写错误。
 * <p>⚠ 类初始化顺序：{@link ModStructureBlocks} 必须先于本类被触碰
 * （它的静态块把 {@code ALL} 填满），见 {@code UnitOperations} 构造器里的注册次序。
 */
public final class ModStructureItems {

    private ModStructureItems() {
    }

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 12 个方块物品，顺序逐字等于 {@link StructureShapes#IDS}（创造栏共用）。 */
    public static final List<DeferredItem<BlockItem>> ALL = new ArrayList<>();

    static {
        for (int i = 0; i < ModStructureBlocks.ALL.size(); i++) {
            DeferredBlock<? extends Block> block = ModStructureBlocks.ALL.get(i);
            ALL.add(ITEMS.registerSimpleBlockItem(StructureShapes.IDS[i], block));
        }
    }

    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
