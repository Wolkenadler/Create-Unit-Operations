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
 * <b>30-B2 精制矿 / 倍矿层</b>（2026-11-23）—— 12 件普通物品，无方块形态。
 *
 * <h2>🔴 这条层治的是什么</h2>
 * 用户 2026-11-23 定案：「矿物是需要有倍矿路线的，并且要有精制矿这种东西存在」，
 * 同时明确<b>本轮是初版路线</b>，具体数值细调留到后面。路线：
 * <pre>
 * 矿 → 粉碎 (O1 已落地，1 + 75% ≈ 1.75×)
 *    → 精制（本表：粉碎物 / 粉 / 磷矿石 + 水 500 mB + 方解石，加热混合）
 *    → 2× 初级产物（金属走鼓风熔炼，非金属走加热压实）
 * 总倍率 ≈ 1.75 × 2 = 3.5×（相对矿石方块口径的初版目标，不是最终平衡）。
 * </pre>
 *
 * <h2>🔴 为什么单开一张表</h2>
 * 这 12 件既不是矿方块（{@link ModOres} / {@link ModRareEarthOres}），
 * 也不是 O1 的 29 件初级产物（{@link ModOres#PRODUCT_IDS}），更不是
 * 原版矿提纯物（{@link ModPurifiedMaterials}）或 30-A 深加工物
 * （{@link ModAdvancedMaterials}）—— 它们是<b>O1 矿的高级精制层</b>，
 * 服务后续化学链 / 稀土链。照 {@link ModPurifiedMaterials} 的做法自包含
 * 一个物品注册器，不往 {@link ModItems} / {@link ModFabItems} 里塞。
 *
 * <h2>🔴 id 冲突纪律（交接 §二 / §四.1）</h2>
 * <ul>
 *   <li>{@code borax} 是矿方块 id、{@code borax_dust} 是 O1 产物 id；
 *       本表用 {@code refined_borax}，<b>不抢</b>这两个名字；</li>
 *   <li>12 个 {@code refined_<ore>} 与 O1 的 {@code crushed_<ore>} /
 *       {@code refined_zinc}（电解线的既有物品，属 {@link ModPoolItems}）
 *       均不重名 —— 后者是锌电解产物，本表不含锌。</li>
 * </ul>
 *
 * <h2>🔴 标签口径</h2>
 * 交接 §二 明确：精制矿<b>暂不进 {@code c:} 标签</b>，避免与现有
 * {@code c:raw_materials/*} 混淆。本层只注册物品 + 语言键 + 图标 + 配方。
 *
 * <h2>🔴 声明口径</h2>
 * {@link #PRODUCT_IDS} 必须是 {@code String[]}（不是 {@code List}）：
 * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析
 * 注册面；写 {@code List.of(...)} 会让它解析不出 id 而 fail-closed（exit 2）。
 * 理由与 {@link ModPurifiedMaterials#PRODUCT_IDS} 完全一致。
 */
public final class ModRefinedOres {

    private ModRefinedOres() {
    }

    /** 物品注册器（12 件普通物品）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>12 件精制矿</b>，顺序 = {@code 工具/phase30b_chemistry_design.json}
     * 的 {@code refined_ores[]}（也是创造栏 / 自测顺序）：
     * <pre>
     * 金属 5：精制锡石 / 方铅矿 / 镍矿 / 锰矿 / 钴矿 → 鼓风熔炼 2× 锭
     * 非金属 7：精制萤石 / 硫铁矿 / 硼砂 / 磷灰石 / 钨锰铁矿 / 钛铁矿 /
     *           辉钼矿 → 加热压实 2~4× 对应初级产物
     * </pre>
     * <p>🔴 顺序只在本表定义一次，别在别处重抄。
     */
    public static final String[] PRODUCT_IDS = {
            "refined_cassiterite", "refined_galena", "refined_fluorite",
            "refined_pyrite", "refined_borax", "refined_apatite",
            "refined_nickel", "refined_wolframite", "refined_ilmenite",
            "refined_manganese", "refined_cobalt", "refined_molybdenite"};

    /** 创造栏用：12 件精制矿（顺序 = {@link #PRODUCT_IDS}）。 */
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
