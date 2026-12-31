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
 *
 * <h2>🔴 胸甲 · 集成式喷气背包飞行</h2>
 * 胸甲配方里锻进了<b>集成式喷气背包</b>（{@link ModItems#INTEGRATED_JETPACK}），
 * 所以胸甲额外带一行「双击跳跃切换飞行」提示（仅 {@link Type#CHESTPLATE}）；
 * 机制是 {@link JetpackFlightEvents} 给穿胸甲的玩家挂
 * {@code NeoForgeMod.CREATIVE_FLIGHT} 属性修饰符 —— 操作沿用原版创造飞行，
 * 卸下胸甲即撤掉修饰符并自动停飞，其余三件不受影响。
 *
 * <h2>🔴 胸甲 · 集成鞘翅滑翔（与喷气飞行共存）</h2>
 * 胸甲配方里还锻进了<b>集成鞘翅</b>（{@link ModItems#INTEGRATED_ELYTRA}），
 * 所以仅 {@link Type#CHESTPLATE} 覆写 {@link #canElytraFly} 与 {@link #elytraFlightTick}，
 * 其余三件返回 {@code false} —— 空中<b>潜行 + 跳跃</b>显式展翼滑翔（已展翼后松开潜行继续）、
 * 不潜行时 7 刻内双击跳跃切创造式飞行；滑翔<b>不扣胸甲耐久</b>。
 * <p>⚠️ 为什么起始展翼要加“潜行”：若空中任意一次按跳跃就自动展翼，则“双击跳跃喷气飞行”的
 * 第一下会先进入鞘翅滑翔（把下落速度转换成水平速度），第二下切创造飞行后高速被保留 + 惯性放大，
 * 表现为莫名被拉走 / 瞬移。加潜行门槛后两种能力输入互不误触（双击飞行仍按原版双击）。
 * {@code LivingEntity.updateFallFlying} 要求两个钩子同时为真，缺一不可。
 * 胸甲多一行「空中按跳跃键展开滑翔」提示（{@code chestplate_elytra}，位于飞行行之后；
 * 文案需同步为“潜行 + 跳跃”，见交接说明）。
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

    /**
     * <b>胸甲滑翔（R3 实装，输入门槛修正）：能不能飞</b> —— 仅胸甲；其余三件不提供滑翔。
     * <ul>
     *   <li>尚未展翼时：必须<b>潜行</b>（{@code isShiftKeyDown}）才允许起始展翼 —— 避免与
     *       “双击跳跃喷气飞行”的第一下误触（先展翼再切飞行会把下落速度转成水平速度并被惯性放大，
     *       表现为“瞬移”）；</li>
     *   <li>已展翼时：{@code isFallFlying()} 为真，直接继续（松开潜行不收翼）；由原版
     *       {@code LivingEntity.updateFallFlying} 在落地 / 入水 / 岩浆时收起。</li>
     * </ul>
     */
    @Override
    public boolean canElytraFly(ItemStack stack, LivingEntity entity) {
        if (getType() != Type.CHESTPLATE) {
            return false;
        }
        return entity.isFallFlying() || entity.isShiftKeyDown();
    }

    /**
     * <b>胸甲滑翔（R3）：这一 tick 是否继续滑翔</b> —— 仅胸甲返回 {@code true}，
     * 且<b>不扣耐久</b>（与人工鞘翅每 20 刻扣 1 点不同，胸甲是全额耐久装备）。
     * 必须与 {@link #canElytraFly} 同时覆写：默认 {@code elytraFlightTick} 返回 {@code false}，
     * 只写前者会让起飞下一 tick 就被取消。
     */
    @Override
    public boolean elytraFlightTick(ItemStack stack, LivingEntity entity, int flightTicks) {
        return getType() == Type.CHESTPLATE;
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
        // ①.5 胸甲专属：内置集成式喷气背包（飞行能力）—— 加在部位能力行之后、full_set 之前；
        //     同样单独一次 add（不是 \n），其他三件不加这行
        if (getType() == Type.CHESTPLATE) {
            tooltip.add(Component.translatable(
                            "tooltip.unit_operations.bedrock_alloy.chestplate_flight")
                    .withStyle(ChatFormatting.GRAY));
            // ①.6 胸甲专属：内置集成鞘翅（滑翔能力）—— 飞行行之后、full_set 之前，同样单独一次 add
            tooltip.add(Component.translatable(
                            "tooltip.unit_operations.bedrock_alloy.chestplate_elytra")
                    .withStyle(ChatFormatting.GRAY));
        }
        // ② 整套才有的 —— **单独一次 add（不是 \n）**，见类注释
        tooltip.add(Component.translatable("tooltip.unit_operations.bedrock_alloy.full_set")
                .withStyle(ChatFormatting.GRAY));
    }
}
