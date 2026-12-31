/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * <b>带「光刻层号」后缀的物品</b> —— 名称后追加 {@code " · 第 2 层"}。
 *
 * <h2>🔴 为什么层号必须是组件</h2>
 * 一片晶圆要在「涂胶 → 曝光 → 显影 → 刻蚀 → 去胶」之间循环 {@code layerCount} 遍，
 * 只有层号能区分「这是第几遍」。用四件物品会把循环变成四条互不相干的直线。
 *
 * <p>🔸 层号存在 {@link ModDataComponents#WAFER_LAYER}；缺失或 {@code <= 0} 时
 * <b>不追加</b>（免得显示「第 0 层」）。
 * <p>🔸 与 {@link TieredItem} 分开：晶圆的档位由掩模版决定，不总带 {@code tech_tier}；
 * 硬塞一个「· 10μm」会让第 1 层的涂胶晶圆看起来像已经定档。
 */
public class LayerItem extends Item {

    /**
     * @param properties 物品属性
     */
    public LayerItem(Properties properties) {
        super(properties);
    }

    @Override
    public Component getName(ItemStack stack) {
        Integer layer = stack.get(ModDataComponents.WAFER_LAYER.get());
        if (layer == null || layer <= 0) {
            return super.getName(stack);
        }
        return Component.empty()
                .append(super.getName(stack))
                .append(Component.literal(" · 第 " + layer + " 层"));
    }
}
