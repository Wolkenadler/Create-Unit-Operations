/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import java.util.ArrayList;
import java.util.List;

import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;

/**
 * <b>JEI 槽位用的小工具</b> —— 目前只有「把物品条件展开成带数量的栈表」一件。
 *
 * <h2>🔴 为什么它单独一个类，而不是留在某一个分类页里</h2>
 * 电解精炼（进料个数 = {@code ElectrolysisBalance.ANODE_PER_OPERATION}）、
 * 光刻曝光（进料晶圆个数 = {@code LithographyBalance.WAFER_PER_OPERATION}）
 * <b>都要这一件</b>。留在分类页里就得复制第二份（两本账）⇒ 抽到此处，
 * 三张分类页共用同一份实现。
 *
 * <h2>🔴 数量是入参，不是本类里的常数</h2>
 * 配方 JSON 只说「进料是铜阳极板 / 涂胶晶圆」，<b>个数在纯类里</b>
 * （见各 {@code *Balance}）。本方法只负责把两者拼起来 ——
 * 即「配方身份 × 数值口径」的交汇点之一。
 */
final class JeiStacks {

    private JeiStacks() {
    }

    /**
     * 把一份 {@link Ingredient} 展开成「每个候选物品都带同一个数量」的栈表。
     *
     * <p>候选可能是标签（例如 {@code #unit_operations:cathode}）⇒
     * 逐项 {@link Ingredient#getItems()} 展开，本方法<b>不</b>抄那份成员表。
     *
     * @param ingredient 配方里的物品条件（可以是标签）
     * @param count      要显示的数量（来自各 {@code *Balance} 纯类）
     * @return 每个候选项各一份、数量已改写的副本
     */
    static List<ItemStack> withCount(Ingredient ingredient, int count) {
        List<ItemStack> stacks = new ArrayList<>();
        for (ItemStack stack : ingredient.getItems()) {
            ItemStack copy = stack.copy();
            copy.setCount(count);
            stacks.add(copy);
        }
        return stacks;
    }
}
