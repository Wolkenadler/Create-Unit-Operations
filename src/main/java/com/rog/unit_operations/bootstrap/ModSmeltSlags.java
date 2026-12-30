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
 * <b>倍矿路线 A（标准现实线）的渣 / 尾矿层</b>（2026-11-23）。
 *
 * <h2>🔴 这一层是什么</h2>
 * 路线 A 的主线是 12 矿通用主线：矿 → 粉碎 → 精制 → 熔炼 → 渣回收 → 尾矿。
 * 金属 5 条（锡 / 铅 / 镍 / 锰 / 钴）的熔炼由 {@code minecraft:blasting}
 * 改为 {@code create:mixing} + {@code heated}，除 2 锭外另出 1 个
 * {@code smelt_slag_<ore>}；渣再经 {@code slag_recover_a_<ore>} 回收 1 锭，
 * 最后留下 {@code leach_residue}，可用 {@code leach_residue_disposal}
 * 压成砾石。
 *
 * <h2>🔴 为什么单开一张表</h2>
 * 这 6 件既不是 O1 的 29 件初级产物（{@link ModOres#PRODUCT_IDS}），
 * 也不是 12 件精制矿（{@link ModRefinedOres#PRODUCT_IDS}），更不是
 * 30-C 的低品位 / 尾矿（{@link ModLowGrade}）—— 它们是<b>倍矿 A 主线的
 * 中间渣 / 残渣</b>，照 {@link ModRefinedOres} 的做法自包含一支。
 *
 * <h2>🔴 id 防撞</h2>
 * 30-C 已占用 {@code tailings} / {@code stone_grit} / {@code low_grade_*} /
 * {@code sorting_table}。本表<b>不复用、不改名</b>它们；本表的残渣 id 是
 * {@code leach_residue}，与 30-C 的 {@code tailings} 不同。5 个渣用
 * {@code smelt_slag_<ore>}，与 O1 / 精制矿 / 30-C 均不重名。
 *
 * <h2>🔴 声明口径</h2>
 * {@link #PRODUCT_IDS} 必须是 {@code String[]}（不是 {@code List}）：
 * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析
 * 注册面；写 {@code List.of(...)} 会让它解析不出 id 而 fail-closed（exit 2）。
 *
 * <p>⚠️ 本层不进任何 {@code c:} 标签；配方按名反查物品，故
 * {@link UnitOperations} 里必须排在 {@code ModRecipes} 之前。
 */
public final class ModSmeltSlags {

    private ModSmeltSlags() {
    }

    /** 物品注册器（6 件普通物品）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * 6 件渣 / 残渣，顺序 = 创造栏 / 自测顺序：
     * <pre>
     * 5 渣：锡 / 铅 / 镍 / 锰 / 钴（熔炼副产 → 渣回收）
     * 1 残渣：leach_residue（渣回收副产 → 压成砾石）
     * </pre>
     */
    public static final String[] PRODUCT_IDS = {
            "smelt_slag_cassiterite", "smelt_slag_galena",
            "smelt_slag_nickel", "smelt_slag_manganese",
            "smelt_slag_cobalt", "leach_residue"};

    /** 创造栏用：6 件（顺序 = {@link #PRODUCT_IDS}）。 */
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
