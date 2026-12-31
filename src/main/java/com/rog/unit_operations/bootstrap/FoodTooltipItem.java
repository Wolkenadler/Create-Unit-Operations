/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;
import java.util.Locale;

import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.alchemy.PotionContents;

/**
 * <b>带效果词条的食物物品（2026-12-31；10 种食物共用）</b> —— {@link ModFoodItems} 的 10 件食物
 * 全部改由本类构造；食物的营养 / 饱和修正 / 效果 / 堆叠 / 食用时间仍由原版 {@link FoodProperties}
 * 组件（{@code DataComponents.FOOD}）携带，本类<b>只影响 tooltip，不改变任何食用行为</b>。
 *
 * <h2>🔴 tooltip 行顺序（用户要求：风格和原版一致）</h2>
 * <ol>
 *   <li><b>饱食 / 饱和度</b>（GRAY，键 {@value #KEY_NUTRITION}，2 参数）：
 *       {@code fp.nutrition()} 与 {@code fp.saturation()}（1.21.1 的 {@code saturation()} 即
 *       <b>实际总饱和度</b> = 营养 × 饱和修正 × 2，如压缩营养棒 7 → 16.8）；整数显示整数、
 *       非整数保留 1 位小数（{@link Locale#ROOT}，不受游戏语言影响）；</li>
 *   <li><b>每条可能效果</b>：遍历 {@code fp.effects()} 的 {@link FoodProperties.PossibleEffect}，
 *       取其 {@link FoodProperties.PossibleEffect#effect()}（NeoForge 1.21.1 返回新
 *       {@link MobEffectInstance} 副本），调用原版
 *       {@link PotionContents#addPotionTooltip(Iterable, java.util.function.Consumer, float, float)}
 *       （参数 1.0F, 1.0F）生成与原版药水一致的效果行：效果名、等级（{@code potion.withAmplifier}）、
 *       时长（{@code potion.withDuration}，格式化由原版 {@code MobEffectUtil.formatDuration} 完成）
 *       与效果类别配色；附带属性修饰的效果还会按原版追加「当你饮用时」属性段；</li>
 *   <li><b>概率行</b>（仅当该效果 {@code probability() < 1.0F}，GRAY，键 {@value #KEY_CHANCE}，
 *       1 参数 = 整数百分比，如 0.25F → 25）：紧跟在对应效果行之后。</li>
 * </ol>
 * 无效果食物（{@code ration_bar}）的 {@code effects()} 为空 ⇒ 只显示饱食 / 饱和度行
 * （不会出现原版 “No Effects” 行）。
 *
 * <h2>🔴 1.21.1 API 口径（已对 NeoForge 21.1.250 源码核对）</h2>
 * <ul>
 *   <li>{@code FoodProperties} 是 record：{@code nutrition()} / {@code saturation()} /
 *       {@code effects()}；{@code PossibleEffect} 是 record，访问器 {@code effect()} 与
 *       {@code probability()} 均为 public；</li>
 *   <li>{@code PotionContents.addPotionTooltip(Iterable<MobEffectInstance>, Consumer<Component>,
 *       float durationFactor, float ticksPerSecond)} 为 1.21.1 原生静态方法（两 float 均传 1.0F）。</li>
 * </ul>
 */
public class FoodTooltipItem extends Item {

    /** 饱食 / 饱和度行 lang 键（2 参数：营养整数、实际总饱和度整数或 1 位小数；均应使用 {@code %s}）。 */
    public static final String KEY_NUTRITION = "tooltip.unit_operations.food.nutrition";

    /** 概率行 lang 键（1 参数：整数百分比；{@code %d}）。 */
    public static final String KEY_CHANCE = "tooltip.unit_operations.food.chance";

    /**
     * @param properties 物品属性（须已挂 {@code .food(FoodProperties)}；本类不改任何属性）
     */
    public FoodTooltipItem(Item.Properties properties) {
        super(properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        FoodProperties food = stack.get(DataComponents.FOOD);
        if (food == null) {
            return;
        }
        // ① 饱食 / 饱和度（实际总饱和度）：整数原样，小数 1 位（Locale.ROOT）。
        tooltip.add(Component.translatable(KEY_NUTRITION,
                        Integer.toString(food.nutrition()), formatAmount(food.saturation()))
                .withStyle(ChatFormatting.GRAY));
        // ② 逐条效果：原版药水效果行（名 / 等级 / 时长 / 类别配色）；概率 < 100% 时紧跟一行灰色概率。
        for (FoodProperties.PossibleEffect possible : food.effects()) {
            MobEffectInstance effect = possible.effect();
            PotionContents.addPotionTooltip(List.of(effect), tooltip::add, 1.0F, 1.0F);
            if (possible.probability() < 1.0F) {
                int percent = Math.round(possible.probability() * 100.0F);
                tooltip.add(Component.translatable(KEY_CHANCE, percent)
                        .withStyle(ChatFormatting.GRAY));
            }
        }
    }

    /**
     * 数值显示：整数原样（如 {@code "7"}），非整数保留 1 位小数（如 {@code "16.8"}）；
     * 固定 {@link Locale#ROOT}（小数点恒为 {@code .}，不受游戏语言影响）。
     *
     * @param value 数值（营养 / 饱和度）
     * @return 显示用字符串
     */
    public static String formatAmount(float value) {
        if (Math.abs(value - Math.round(value)) < 0.0001F) {
            return Integer.toString(Math.round(value));
        }
        return String.format(Locale.ROOT, "%.1f", value);
    }
}
