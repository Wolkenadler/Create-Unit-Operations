/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.TooltipFlag;

/**
 * 基岩合金锄 —— 耐久 <b>逐件</b>（<b>70000</b>，五件里最低）。
 *
 * <p>🔴 <b>沿革（旧值逐字留此，可核对、可回滚，不删）</b>：这一行原写「<b>16000</b>，五件里最低」——
 * 那是 {@link ModMaterials} 把耐久「整体再拉一个量级」之前的旧刻度（现 {@code DUR_HOE}=70000）；
 * 排序关系「五件里最低」不变。
 *
 *
 * <p>🔴 用户 2026-10-03：「**然后锄头也要特殊能力**」
 * ⇒ 能力是 <b>范围耕地</b>（潜行时一次耕 3×3，默认单格 —— 与外两条工具同款开关）。
 * 判定在 {@link ModEvents#onRightClickBlock}。
 */
public class BedrockAlloyHoeItem extends HoeItem implements AreaMiner {

    public BedrockAlloyHoeItem(Tier tier, Item.Properties properties) {
        super(tier, properties);
    }

    @Override
    public int getMaxDamage(ItemStack stack) {
        return ModMaterials.DUR_HOE;
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("tooltip.unit_operations.bedrock_alloy.area_till")
                .withStyle(ChatFormatting.GRAY));
    }
}
