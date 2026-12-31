/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * <b>发酵浸取罐中间体物品（2026-12-31）</b> —— 独立、自包含的 {@link DeferredRegister.Items}，
 * 不在共享的 {@code ModFabItems} / {@code FabProcess} 里抢改。
 *
 * <ul>
 *   <li>{@link #WHEAT_PROTEIN} 小麦蛋白 —— 小麦×2 + 水 1000 mB → 小麦蛋白×1
 *       （机器配方 {@code ferment_wheat_protein}，machine = {@code fermenter}，100 刻 · 2400 FE · 16 SU · 加热）；</li>
 *   <li>{@link #CAFFEINE_EXTRACT} 咖啡因浸膏 —— 可可豆×4 + 乙醇×1 → 咖啡因浸膏×1
 *       （机器配方 {@code ferment_caffeine_extract}，machine = {@code fermenter}，100 刻 · 3200 FE · 16 SU · 加热）。</li>
 * </ul>
 * 两件都是普通物品（堆叠 64），无数据组件；物品模型
 * {@code models/item/{wheat_protein,caffeine_extract}.json} 指向
 * {@code unit_operations:item/{wheat_protein,caffeine_extract}}。
 *
 * <p>集成阶段：{@code UnitOperations} 构造里调用 {@link #register(IEventBus)}，
 * 创造栏（化工与气体页 · 有机化学试剂分区）追加 {@link #ALL}。
 */
public final class ModFermentItems {

    private ModFermentItems() {
    }

    /** 小麦蛋白物品 id。 */
    public static final String WHEAT_PROTEIN_ID = "wheat_protein";

    /** 咖啡因浸膏物品 id。 */
    public static final String CAFFEINE_EXTRACT_ID = "caffeine_extract";

    /** 物品注册器（自包含一份，与 ModItems / ModFabItems 同口径）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 小麦蛋白（中间体，堆叠 64）。 */
    public static final DeferredItem<Item> WHEAT_PROTEIN =
            ITEMS.registerSimpleItem(WHEAT_PROTEIN_ID, new Item.Properties());

    /** 咖啡因浸膏（中间体，堆叠 64）。 */
    public static final DeferredItem<Item> CAFFEINE_EXTRACT =
            ITEMS.registerSimpleItem(CAFFEINE_EXTRACT_ID, new Item.Properties());

    /** 本族全部物品（创造栏 / 自测 / 集成并入用；顺序：小麦蛋白 → 咖啡因浸膏）。 */
    public static final List<DeferredItem<?>> ALL = List.of(WHEAT_PROTEIN, CAFFEINE_EXTRACT);

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
