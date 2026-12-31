/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import java.util.List;

import com.rog.unit_operations.bootstrap.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;

/**
 * <b>装订书（未开封）</b>（{@code binding_book}）—— 旧世界遗产附魔书系统的中间物品。
 *
 * <h2>🔴 数据组件</h2>
 * <ul>
 *   <li>{@code unit_operations:binding_tier}（int 0–4）：装订档位（0 基础 0.1% … 4 档 5.0%），
 *       只用于提示与记录，<b>不影响开封</b>；由动力合成 Mixin 在成功时写入；</li>
 *   <li>{@code unit_operations:binding_orientation}（{@code combat} / {@code tools} / {@code other}）：
 *       缺省 = 未取向；由原版锻造台 {@code smithing_transform} 的结果组件写入，基底的 tier 随
 *       {@code transmuteCopy} 保留。</li>
 * </ul>
 *
 * <h2>🔴 开封（{@link #use} / {@link #useOn} 同一逻辑，只在服务端结算）</h2>
 * <ul>
 *   <li><b>未取向</b>（无组件 / 非法值）：提示
 *       {@code message.unit_operations.binding_book.no_orientation}，<b>不消耗</b>；</li>
 *   <li><b>已取向</b>：<b>100% 成书</b>（没有第二次失败、没有保底）—— 按
 *       {@link BindingBalance} 的池权重（当前池 85% / 另两池各 7.5%；池内通用 3、特殊 1）
 *       抽 1 条附魔与等级，产出原版 {@code minecraft:enchanted_book}，<b>扣 1 本</b>；
 *       物品栏满时掉在脚下。</li>
 * </ul>
 *
 * <p>⚠️ tooltip 全部单独 {@code tooltip.add(...)}（不写 {@code \n}，与全工程口径一致）：
 * 有 tier 时显示 {@code tooltip.unit_operations.binding_book.tier} + {@code binding.unit_operations.tier.<n>}；
 * 取向行总是显示（未取向显示 {@code binding.unit_operations.orientation.none}）。
 */
public class BindingBookItem extends Item {

    public BindingBookItem(Item.Properties properties) {
        super(properties);
    }

    /** 右键空气：服务端开封。 */
    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!level.isClientSide) {
            openBindingBook(level, player, stack);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide());
    }

    /** 右键方块：与右键空气走同一逻辑（不会放置 / 使用方块）。 */
    @Override
    public InteractionResult useOn(UseOnContext context) {
        Level level = context.getLevel();
        Player player = context.getPlayer();
        if (player != null && !level.isClientSide) {
            openBindingBook(level, player, context.getItemInHand());
        }
        return InteractionResult.sidedSuccess(level.isClientSide());
    }

    /**
     * 开封的唯一入口（仅服务端执行；客户端调用直接返回 false）。
     *
     * @return 是否真的开出成书并扣了 1 本（未取向 / 附魔注册表缺失时为 false，不消耗）
     */
    public static boolean openBindingBook(Level level, Player player, ItemStack stack) {
        if (level.isClientSide || player == null || stack == null || stack.isEmpty()) {
            return false;
        }
        if (!(stack.getItem() instanceof BindingBookItem)) {
            return false;
        }
        String orientation = stack.get(ModDataComponents.BINDING_ORIENTATION.get());
        if (!BindingBalance.isKnownOrientation(orientation)) {
            player.displayClientMessage(
                    Component.translatable("message.unit_operations.binding_book.no_orientation"), false);
            return false;
        }
        ItemStack book = BindingBalance.openedBook(orientation, level.registryAccess(), level.getRandom());
        if (book.isEmpty()) {
            return false;
        }
        stack.shrink(1);
        if (!player.getInventory().add(book)) {
            player.drop(book, false);
        }
        return true;
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        // ① 装订档位（仅当组件存在）
        Integer tier = stack.get(ModDataComponents.BINDING_TIER.get());
        if (tier != null) {
            tooltip.add(Component.translatable("tooltip.unit_operations.binding_book.tier",
                            Component.translatable("binding.unit_operations.tier." + tier))
                    .withStyle(ChatFormatting.GRAY));
        }
        // ② 取向（未取向也显示 none）—— 单独一次 add，不写 \n
        String orientation = stack.get(ModDataComponents.BINDING_ORIENTATION.get());
        String orientationKey = BindingBalance.isKnownOrientation(orientation)
                ? "binding.unit_operations.orientation." + orientation
                : "binding.unit_operations.orientation.none";
        tooltip.add(Component.translatable("tooltip.unit_operations.binding_book.orientation",
                        Component.translatable(orientationKey))
                .withStyle(ChatFormatting.GRAY));
    }
}
