/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Tier;

/**
 * 基岩合金斧 —— 耐久 <b>逐件</b>（<b>90000</b>，与锹同级）。见 {@link BedrockAlloySwordItem} 的长注释。
 *
 * <p>🔴 <b>沿革（旧值逐字留此，可核对、可回滚，不删）</b>：这一行原写「<b>20000</b>，与锹同级」——
 * 那是 {@link ModMaterials} 把耐久「整体再拉一个量级」之前的旧刻度（现 {@code DUR_AXE}=90000）；
 * 排序关系「与锹同级」不变（{@code DUR_SHOVEL} 同为 90000）。
 */
public class BedrockAlloyAxeItem extends AxeItem {

    public BedrockAlloyAxeItem(Tier tier, Item.Properties properties) {
        super(tier, properties);
    }

    @Override
    public int getMaxDamage(ItemStack stack) {
        return ModMaterials.DUR_AXE;
    }
}
