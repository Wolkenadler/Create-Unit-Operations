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
 * <b>原版 / Create 既有矿的提纯链产物</b>（2026-11-22）—— 6 件普通物品，
 * 无方块形态。
 *
 * <h2>🔴 这条链治的是什么</h2>
 * 用户 2026-11-22 定案：「原版铁矿当赤铁矿，铁 / 铜 / 锌要加提纯」。
 * 原版 / Create 已经存在的三种矿（铁 / 铜 / 锌）在世界里不掉新方块，
 * 但它们的<b>精加工路线</b>在本设定里要走一遍：
 * <pre>
 * 铁：原版铁矿石 = 赤铁矿（Fe₂O₃）
 *     Create 粉碎粗铁（赤铁矿精矿）+ 煤 + 方解石（熔剂）→ 海绵铁 + 铁渣
 *     海绵铁 ×2 压实 → 高纯铁锭
 * 铜：原版 / Create 铜矿石 = 黄铜矿 / 氧化铜
 *     粉碎粗铜 + 硫酸 500 mB + 水 500 mB → 硫酸铜溶液 1000 mB（进现有电解池）
 *     电解铜 ×2 压实 → 高纯铜锭
 * 锌：Create 锌矿石 = 闪锌矿（ZnS）
 *     粉碎粗锌 + 氧 1000 mB（焙烧）→ 氧化锌 + SO₂ 1000 mB
 *     氧化锌 + 煤（还原）→ 高纯锌锭
 * </pre>
 *
 * <h2>🔴 为什么独立成表</h2>
 * 这 6 件不属于 12 种矿方块、不属于 O1 的 29 件产物，也不属于 30-A 的
 * 10 件难熔金属深加工物 —— 它们是<b>原版 / Create 矿的下游提纯物</b>。
 * 照 {@link ModOres} / {@link ModAdvancedMaterials} 的做法自包含一个物品
 * 注册器，不往 {@link ModItems} / {@link ModFabItems} / {@link ModOres} 里塞：
 * 各条资源线各管各的注册面。
 *
 * <h2>🔴 与现有链的接口</h2>
 * 铜的浸出液直接进<b>现有电解池</b>（产出 {@code electrolytic_copper} 在
 * {@link ModPoolItems}）；锌的氧 / SO₂ 与铜的硫酸都是已有流体
 * （{@code ModFluids} / 化学桥）。<b>本表不碰流体、不注册桶、不做气体</b>，
 * 配方里只是按名引用它们。
 *
 * <h2>🔴 声明口径</h2>
 * {@link #PRODUCT_IDS} 必须是 {@code String[]}（不是 {@code List}）：
 * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析
 * 注册面；写 {@code List.of(...)} 会让它解析不出 id 而 fail-closed（exit 2）。
 * 理由与 {@link ModOres#PRODUCT_IDS} / {@link ModAdvancedMaterials#PRODUCT_IDS}
 * 完全一致。
 */
public final class ModPurifiedMaterials {

    private ModPurifiedMaterials() {
    }

    /** 物品注册器（6 件普通物品）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>6 件提纯链产物</b>，顺序 = {@code 工具/purification_design.json} 的
     * {@code items[]}（也是创造栏 / 加工链的顺序）：
     * <pre>
     * 铁：海绵铁 → 高纯铁锭（铁渣是副产）
     * 铜：高纯铜锭
     * 锌：氧化锌 → 高纯锌锭
     * </pre>
     * <p>🔴 「铁渣」排在高纯铁锭之后、高纯铜锭之前，与 spec 的 items[] 顺序一致。
     */
    public static final String[] PRODUCT_IDS = {
            "sponge_iron", "high_purity_iron_ingot", "iron_slag",
            "high_purity_copper_ingot", "zinc_oxide", "high_purity_zinc_ingot"};

    /** 创造栏用：6 件产物（顺序 = {@link #PRODUCT_IDS}）。 */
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
