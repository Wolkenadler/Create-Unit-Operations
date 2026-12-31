/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/**
 * <b>集成式喷气背包</b>（{@code integrated_jetpack}）—— 基岩合金胸甲配方的实体部件。
 *
 * <p>定位（设计稿 §3）：可合成的终局部件，<b>不是独立胸甲</b> —— 不可穿戴、不占装备槽、
 * 无耐久、无 GUI、无右键功能；只在锻造台里作为胸甲的第 4 种输入被消耗。
 * 胸甲穿上后授予的飞行来自这个被锻进胸甲的喷气背包（见 {@link JetpackFlightEvents}），
 * 所以脱下胸甲，飞行也随之失效。
 * <p>堆叠 64、{@code fireResistant()}（见 {@link ModItems#INTEGRATED_JETPACK}）。
 *
 * <p>⚠️ tooltip 只有一行，走单独一次 {@code tooltip.add(...)}，<b>不写 {@code \n}</b>
 * （与 {@link BedrockAlloyArmorItem} 同一口径：这个整合包会把 {@code \n} 渲染成 "LF"）。
 */
public class IntegratedJetpackItem extends Item {

    public IntegratedJetpackItem(Item.Properties properties) {
        super(properties);
    }

    /**
     * 物品自身一行提示：{@code tooltip.unit_operations.integrated_jetpack}
     * （文案由语言文件提供，这里只引用键）。
     */
    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("tooltip.unit_operations.integrated_jetpack")
                .withStyle(ChatFormatting.GRAY));
    }
}
