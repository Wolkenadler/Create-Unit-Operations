/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import javax.annotation.Nullable;

import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/**
 * 六档金属护甲中<b>带全套能力</b>的那两档（钛 / 镍基高温合金）用的护甲物品：
 * 只在原版属性行之后追加<b>一行</b>已批准的「全套」能力提示。
 *
 * <p>🔴 提示键是构造时传入的 lang 键（{@code tooltip.unit_operations.titanium.full_set} /
 * {@code tooltip.unit_operations.nickel_superalloy.full_set}）；传 {@code null} 即无能力行。
 * <p>🔴 与 {@link BedrockAlloyArmorItem} 同一口径：用 {@code tooltip.add(...)} 分行，
 * <b>不用 {@code \n}</b>（整合包会把控制字符渲染成可见的 "LF"）。
 * <p>🔸 青铜 / 钢 / 不锈钢 / 特种钢四档没有能力行，直接注册为原版 {@link ArmorItem}。
 * <p>🔸 能力本体的判定在 {@link ModEvents}：钛四件齐全移速 +8%
 * （{@link ModEvents#wearsTitaniumFullSet}）；高温合金四件齐全火焰 / 岩浆伤害 ×0.5
 * （{@link ModEvents#wearsSuperalloyFullSet}）。本类只负责把能力写出来。
 */
public class MetalGearArmorItem extends ArmorItem {

    /** 全套能力提示的 lang 键；{@code null} = 该档无能力行。 */
    @Nullable
    private final String fullSetTooltipKey;

    public MetalGearArmorItem(Holder<ArmorMaterial> material, Type type, Item.Properties properties) {
        this(material, type, properties, null);
    }

    public MetalGearArmorItem(Holder<ArmorMaterial> material, Type type, Item.Properties properties,
                              @Nullable String fullSetTooltipKey) {
        super(material, type, properties);
        this.fullSetTooltipKey = fullSetTooltipKey;
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        super.appendHoverText(stack, context, tooltip, flag);
        if (fullSetTooltipKey != null) {
            tooltip.add(Component.translatable(fullSetTooltipKey).withStyle(ChatFormatting.GRAY));
        }
    }
}
