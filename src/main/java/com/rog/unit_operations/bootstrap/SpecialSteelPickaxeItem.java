/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.Tier;

/**
 * 特种钢镐 —— 逐件耐久 {@link MetalGearBalance#SPECIAL_STEEL_PICKAXE_USES}（R8：9000）。
 *
 * <p>逐件耐久走覆写 {@code getMaxDamage(ItemStack)}（见 {@link SpecialSteelSwordItem} 类注释）。
 * <p>无范围能力、无 tooltip、不防火。
 */
public class SpecialSteelPickaxeItem extends PickaxeItem {

    public SpecialSteelPickaxeItem(Tier tier, Item.Properties properties) {
        super(tier, properties);
    }

    @Override
    public int getMaxDamage(ItemStack stack) {
        return MetalGearBalance.SPECIAL_STEEL_PICKAXE_USES;
    }
}
