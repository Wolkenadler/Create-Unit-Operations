/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/**
 * 基岩合金护甲 —— 只为了两件事：<b>把这一件的能力写出来</b>，
 * 以及<b>穿满全套时不掉耐久</b>。
 *
 * <h2>🔴 tooltip 一律<b>不</b>用 {@code \n} 分行 —— 用多次 {@code tooltip.add()}</h2>
 * 用户 2026-10-03 的实机截图里，lang 里的 {@code \n} **没有变成换行**，
 * 而是被渲染成了 **`␊`（Unicode `U+240A`「SYMBOL FOR LINE FEED」，字形就是 "LF" 两个字母）** ——
 * 那个包里有东西把**控制字符可视化了**（而那是个好功能：它让不可见字符变得可见）。
 * <p>⇒ 结论：**在这个整合包里 `\n` 不是可靠的分行手段**。
 * 每一次 {@code tooltip.add(...)} 天然就是一行，**不依赖任何字符解析**，所以改用它。
 *
 * <h2>🔴 提示是<b>按件</b>的（每种能力绑在对应部位，用户 2026-10-03）</h2>
 * 所以这里按 {@link Type} 分派到不同的 lang 键，而不是写一句"穿满全套如何"。
 * <p>⚠️ 免击退那条<b>尤其</b>需要提示：它走的是事件（不是护甲属性），
 * <b>护甲的属性面板里看不到它</b>。不写就真的没人知道。
 */
public class BedrockAlloyArmorItem extends ArmorItem {

    public BedrockAlloyArmorItem(Holder<ArmorMaterial> material, Type type, Item.Properties properties) {
        super(material, type, properties);
    }

    /**
     * 🔴 <b>穿满全套 ⇒ 护甲不掉耐久</b>（用户 2026-10-03 裁定：「全套不掉耐久可以」）。
     *
     * <p>依据：<b>下界之星</b>——「提供超越物理规则的能量」。整套齐了，它是自持的。
     *
     * <p>🔸 实现方式是**覆写 {@code damageItem} 并返回 0**，而不是去"修回来"：
     * 前者是**从源头不产生损耗**，后者会有一次可观测的"先掉再涨"（且会闪耐久条）。
     * <p>⚠️ 签名里的 {@code Consumer} 是 <b>{@code Consumer<Item>}</b> 而不是 {@code Consumer<T>} ——
     * NeoForge 的 {@code IItemExtension} 就是这么定义的，写成 {@code <T>} 会报"不覆盖超类型方法"。
     */
    @Override
    public <T extends LivingEntity> int damageItem(ItemStack stack, int amount, T entity,
                                                   java.util.function.Consumer<Item> onBroken) {
        if (entity instanceof Player p && ModEvents.wearsFullSet(p)) {
            return 0;
        }
        return super.damageItem(stack, amount, entity, onBroken);
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        // ① 这一件自己的能力
        String key = switch (getType()) {
            case HELMET -> "tooltip.unit_operations.bedrock_alloy.helmet";
            case CHESTPLATE -> "tooltip.unit_operations.bedrock_alloy.chestplate";
            case LEGGINGS -> "tooltip.unit_operations.bedrock_alloy.leggings";
            case BOOTS -> "tooltip.unit_operations.bedrock_alloy.boots";
            default -> null;
        };
        if (key != null) {
            tooltip.add(Component.translatable(key).withStyle(ChatFormatting.GRAY));
        }
        // ② 整套才有的 —— **单独一次 add（不是 \n）**，见类注释
        tooltip.add(Component.translatable("tooltip.unit_operations.bedrock_alloy.full_set")
                .withStyle(ChatFormatting.GRAY));
    }
}
