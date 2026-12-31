/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.block.LithographyProcess;

import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * <b>带「制程档位 / 光刻层号」后缀的物品</b> —— 名称后追加 {@code " · 6μm"} 与/或
 * {@code " · 第 2 层"}。
 *
 * <h2>🔴 为什么用「一个物品 + 一个组件」而不是多件物品</h2>
 * 后道的裸片 / 贴片件 / 键合件 / 塑封件、掩模中间件都是<b>同一件东西</b>
 * 在不同档位下流转；用四件物品会让配方、JEI、创造栏全部 ×N。
 * 档位落在 {@link ModDataComponents#TECH_TIER} 上，本类只负责「让人一眼看出是哪一档」。
 *
 * <h2>🔴 为什么这里也读 {@link ModDataComponents#WAFER_LAYER}</h2>
 * {@code coated_wafer} 用本类注册（它是曝光输入、带层号但不一定带档位）——
 * 层号写在组件里却不在名称中显示，玩家会分不清「这是第几遍涂胶」。
 * 两个组件各自独立判断：
 * <ul>
 *   <li>档位缺失（{@code -1}）→ 不追加 {@code " · Xμm"}；</li>
 *   <li>层号缺失 / {@code <= 0} → 不追加 {@code " · 第 N 层"}。</li>
 * </ul>
 *
 * <p>🔸 名称串仍以 {@code super.getName(stack)} 打底 ⇒ 翻译键 / 附魔名 / 重命名全部照旧。
 */
public class TieredItem extends Item {

    /**
     * @param properties 物品属性
     */
    public TieredItem(Properties properties) {
        super(properties);
    }

    @Override
    public Component getName(ItemStack stack) {
        Integer tier = stack.get(ModDataComponents.TECH_TIER.get());
        Integer layer = stack.get(ModDataComponents.WAFER_LAYER.get());
        boolean hasTier = tier != null && tier >= 0 && tier < LithographyProcess.TIER_COUNT;
        boolean hasLayer = layer != null && layer > 0;
        if (!hasTier && !hasLayer) {
            return super.getName(stack);
        }
        var text = Component.empty().append(super.getName(stack));
        if (hasTier) {
            text.append(Component.literal(" · " + LithographyProcess.micronLabel(tier)));
        }
        if (hasLayer) {
            text.append(Component.literal(" · 第 " + layer + " 层"));
        }
        return text;
    }
}
