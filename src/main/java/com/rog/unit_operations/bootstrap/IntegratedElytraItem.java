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
 * <b>集成鞘翅</b>（{@code integrated_elytra}）—— 基岩合金胸甲配方的实体部件（R3 定稿）。
 *
 * <p>定位：不可穿戴的胸甲实体部件 —— 不占装备槽、无耐久、无右键、无 GUI、<b>不提供滑翔</b>，
 * 只作胸甲配方的输入被消耗；全工程只有 {@code craft_integrated_elytra} 一条配方产出它
 * （必需人工鞘翅 ×1）。胸甲穿上后的滑翔来自这个被锻进胸甲的集成鞘翅
 * （见 {@link BedrockAlloyArmorItem#canElytraFly} / {@link BedrockAlloyArmorItem#elytraFlightTick}），
 * 与集成式喷气背包授予的创造式飞行共存。
 * <p>堆叠 64、{@code fireResistant()}（见 {@link ModItems#INTEGRATED_ELYTRA}）。
 *
 * <p>⚠️ tooltip 只有一行，走单独一次 {@code tooltip.add(...)}，<b>不写 {@code \n}</b>
 * （与 {@link IntegratedJetpackItem}、{@link BedrockAlloyArmorItem} 同一口径）。
 */
public class IntegratedElytraItem extends Item {

    public IntegratedElytraItem(Item.Properties properties) {
        super(properties);
    }

    /**
     * 物品自身一行提示：{@code tooltip.unit_operations.integrated_elytra}
     * （文案由语言文件提供，这里只引用键）。
     */
    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("tooltip.unit_operations.integrated_elytra")
                .withStyle(ChatFormatting.GRAY));
    }
}
