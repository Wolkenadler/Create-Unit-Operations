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

import java.util.ArrayList;
import java.util.List;

/**
 * <b>30-A 第二段：难熔金属 + 硼硅玻璃 + 镍基高温合金</b>（2026-11-22）——
 * 10 件普通物品，无方块形态。
 *
 * <h2>🔴 为什么独立成表</h2>
 * 这 10 件是 O1 矿石产物的<b>下游加工物</b>（钨 / 钛 / 钼三条难熔金属链
 * + 两件合金），既不是 12 种矿方块，也不属于芯片链的工艺中间物。
 * 照 {@link ModOres} / {@link ModRocks} 的做法自包含一个物品注册器，
 * 不往 {@link ModItems} / {@link ModFabItems} 里塞：O1 资源层整块可摘，
 * 这三张表（矿方块 / 加工产物 / 本轮深加工物）各管各的。
 *
 * <h2>🔴 与化学桥的边界</h2>
 * 硫酸 / 氢氟酸 / 磷酸 / 硼酸与酸桶由化学桥那一支负责（见 {@link ModItems}
 * 的 {@code GYPSUM} / {@code BORIC_ACID} 与 {@code ModFluids}）。
 * <b>本表不碰流体、不注册桶、不做气体</b>；配方里只是把
 * {@code unit_operations:hydrogen} / {@code oxygen} /
 * {@code sodium_hydroxide_solution} 当输入引用。
 *
 * <h2>🔴 声明口径</h2>
 * {@link #PRODUCT_IDS} 必须是 {@code String[]}（不是 {@code List}）：
 * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析
 * 注册面；写 {@code List.of(...)} 会让它解析不出 id 而 fail-closed（exit 2）。
 * 理由与 {@link ModOres#PRODUCT_IDS} 完全一致。
 */
public final class ModAdvancedMaterials {

    private ModAdvancedMaterials() {
    }

    /** 物品注册器（10 件普通物品）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>10 件深加工物</b>，顺序 = {@code 工具/phase30a_design.json} 的
     * {@code items[]} 里 {@code tungsten_oxide} 之后的部分
     * （也是创造栏 / 加工链的顺序）：
     * <pre>
     * 钨：三氧化钨 → 钨粉 → 钨锭
     * 钛：海绵钛 → 钛锭
     * 钼：三氧化钼 → 钼粉 → 钼锭
     * 合金：硼硅玻璃 / 镍基高温合金锭
     * </pre>
     * <p>🔴 上游输入（{@code tungsten_concentrate} / {@code titanium_dioxide} /
     * {@code molybdenum_concentrate} / {@code nickel_ingot}）已在
     * {@link ModOres#PRODUCT_IDS} 里；{@code chromium_ingot} 在
     * {@link ModFabItems} 里。本表只登记它们的<b>下游产物</b>。
     */
    public static final String[] PRODUCT_IDS = {
            "tungsten_oxide", "tungsten_powder", "tungsten_ingot",
            "titanium_sponge", "titanium_ingot",
            "molybdenum_oxide", "molybdenum_powder", "molybdenum_ingot",
            "borosilicate_glass", "nickel_superalloy_ingot"};

    /** 创造栏用：10 件产物（顺序 = {@link #PRODUCT_IDS}）。 */
    public static final List<DeferredItem<Item>> PRODUCT_ITEMS = new ArrayList<>();

    static {
        for (String productId : PRODUCT_IDS) {
            PRODUCT_ITEMS.add(ITEMS.registerSimpleItem(productId, new Item.Properties()));
        }
    }

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     * <p>⚠️ 必须排在自定义配方（{@code ModRecipes}）之前：配方数据包加载时
     * 按名反查这些物品。见 {@link UnitOperations} 的调用顺序。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
