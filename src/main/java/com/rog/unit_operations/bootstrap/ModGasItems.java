/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.item.BlockItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>气体管道族静态方块的方块物品注册表</b>（2026-12-27 第 5 期起只剩气体阀门一件）
 * —— 一个自包含的 {@link DeferredRegister.Items}。
 *
 * <p>🔴 <b>没有方块物品 ⇒ 方块拿不到手里</b>（创造栏里也放不了它）。
 * <p>⚠ 类初始化顺序：{@link ModGasBlocks} 必须先于本类被触碰，见 {@code UnitOperations}
 * 构造器里的注册次序。
 */
public final class ModGasItems {

    private ModGasItems() {
    }

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 方块物品清单（当前仅气体阀门；创造栏共用）。 */
    public static final List<DeferredItem<BlockItem>> ALL = new ArrayList<>();

    static {
        ALL.add(ITEMS.registerSimpleBlockItem(ModGasBlocks.VALVE_ID, ModGasBlocks.GAS_VALVE));
    }

    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
