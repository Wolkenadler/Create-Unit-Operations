/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import com.rog.unit_operations.block.BatteryBlock;
import com.rog.unit_operations.block.BatteryTier;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/**
 * <b>储能电池的方块物品</b> —— 只补一件事：<b>物品 tooltip 显示电量</b>
 * （设计 §5.3：拆下带电，背包里一眼看得见还剩多少 FE）。
 *
 * <h2>🔴 tooltip 口径</h2>
 * <ul>
 *   <li>读物品数据组件 {@code unit_operations:battery_charge}（long；缺省 = 0，旧 int 值由
 *       Codec 兼容读入），按本档容量夹取后显示（千分位 long）；</li>
 *   <li>{@code stored > 0} → {@code tooltip.unit_operations.battery.tooltip.charge}
 *       （已存 / 容量 FE）；{@code 0} → {@code ...tooltip.empty}（空电可堆叠）；</li>
 *   <li>可充档追加「满充满放 1:1 无损耗」（2026-12-29 二稿去掉效率百分比，键名沿用旧键）；
 *       T0 一次电池追加「不可充电」提示。</li>
 * </ul>
 * 放置 / 破坏 / 中键三处的组件读写全在 {@link BatteryBlock} 里（方块层），
 * 本类<b>不</b>碰放置逻辑（放稳后再由 {@code setPlacedBy} 灌进 BE）。
 */
public class BatteryBlockItem extends BlockItem {

    private final BatteryTier tier;

    /**
     * @param block      对应电池方块（取档位）
     * @param properties 物品属性
     */
    public BatteryBlockItem(BatteryBlock block, Item.Properties properties) {
        super(block, properties);
        this.tier = block.tier();
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        Long charge = stack.get(ModDataComponents.BATTERY_CHARGE.get());
        long stored = tier.clampCharge(charge == null ? 0L : charge);
        if (stored > 0L) {
            tooltip.add(Component.translatable("tooltip.unit_operations.battery.tooltip.charge",
                    String.format(java.util.Locale.ROOT, "%,d", stored),
                    String.format(java.util.Locale.ROOT, "%,d", (long) tier.capacity()))
                    .withStyle(ChatFormatting.GRAY));
        } else {
            tooltip.add(Component.translatable("tooltip.unit_operations.battery.tooltip.empty")
                    .withStyle(ChatFormatting.DARK_GRAY));
        }
        if (tier.chargeable()) {
            // 满充满放 1:1 无损耗：不再显示效率百分比（lang 文案已改为无损耗说明）
            tooltip.add(Component.translatable("tooltip.unit_operations.battery.tooltip.efficiency")
                    .withStyle(ChatFormatting.DARK_GRAY));
        } else {
            tooltip.add(Component.translatable("tooltip.unit_operations.battery.tooltip.primary")
                    .withStyle(ChatFormatting.DARK_GRAY));
        }
    }
}
