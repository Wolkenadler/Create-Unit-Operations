/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tier;

/**
 * 特种钢剑 —— 逐件耐久 {@link MetalGearBalance#SPECIAL_STEEL_SWORD_USES}（R8：7600）。
 *
 * <p>为什么不走 {@code .durability(...)}：{@code TieredItem} 构造器会
 * {@code properties.durability(tier.getUses())} 把物品属性里的值盖掉
 * ⇒ 逐件耐久只能覆写 {@code getMaxDamage(ItemStack)}（与 {@link BedrockAlloySwordItem} 同法）。
 * <p>无范围能力、无 tooltip、不防火。
 */
public class SpecialSteelSwordItem extends SwordItem {

    public SpecialSteelSwordItem(Tier tier, Item.Properties properties) {
        super(tier, properties);
    }

    @Override
    public int getMaxDamage(ItemStack stack) {
        return MetalGearBalance.SPECIAL_STEEL_SWORD_USES;
    }
}
