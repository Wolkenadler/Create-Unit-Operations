/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import net.minecraft.ChatFormatting;
import net.minecraft.advancements.CriteriaTriggers;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;

/**
 * <b>药剂（配方饮品）物品</b>（{@code oxygen_carrier} 等 9 件）—— <b>不是 {@code PotionItem}</b>：
 * 没有原版 {@code potion_contents} 组件，效果与冷却由 {@link ModFormulaItems} 在构造时传入，
 * 全部服务端结算。
 *
 * <h2>🔴 饮用口径（2026-12-31）</h2>
 * <ul>
 *   <li><b>32 刻</b>饮用（{@link #DRINK_DURATION}；{@link #getUseDuration}/{@link #getUseAnimation}），
 *       右键 {@link #use} 开始饮用（{@code startUsingItem} + {@code consume}）；</li>
 *   <li>{@link #finishUsingItem}：<b>仅服务端</b>（{@code ServerPlayer}）应用效果、写
 *       {@code ItemCooldowns} 冷却；随后按原版药水口径扣 1 件（{@code ItemStack.consume(1, player)}）——
 *       <b>生存模式</b>：吃的是最后一瓶 → 返回 1 个空玻璃瓶；还有剩余（堆叠 > 1）→ 把空玻璃瓶放进背包
 *       （满则掉在脚下）；<b>创造模式</b>（{@code hasInfiniteMaterials()}）：不扣物品、不返空瓶
 *       （与原版药水 / 蜂蜜瓶在创造模式的行为一致）；</li>
 *   <li>冷却：{@code player.getCooldowns().addCooldown(this, cooldownTicks)}（服务端写入、由
 *       {@code ItemCooldowns} 同步客户端）；</li>
 *   <li>效果列表 / 清除中毒·凋零 / 止痛药特殊分支在 {@link #apply(ServerPlayer)}：
 *       清除负面效果 → 止痛药走 {@link ModFormulaItems#applyAnalgesic} 属性修饰符 → 逐个
 *       {@code player.addEffect(new MobEffectInstance(effect))}；</li>
 *   <li>tooltip（2026-12-31 改为原版药水效果行，风格与原版一致）：①效果行由
 *       {@link PotionContents#addPotionTooltip(Iterable, java.util.function.Consumer, float, float)}
 *       生成（原版效果名 / 等级 / 时长 / 类别配色；{@code effects} 为空时不调用，避免原版
 *       “No Effects” 行）；②清除中毒 / 凋零各一行 GRAY；③止痛药：BLUE 属性效果行 + GRAY 时长行；
 *       ④冷却行 GRAY（参数 = {@code cooldownTicks / 20} 秒）；⑤返瓶说明 DARK_GRAY。
 *       旧 {@code tooltip.unit_operations.<id>} 单行读取已移除。</li>
 * </ul>
 */
public class FormulaDrinkItem extends Item {

    /** 饮用时长：32 刻（1.6 秒）。 */
    public static final int DRINK_DURATION = 32;

    /** 效果表（构造时传入；真正应用时复制一份新的 {@link MobEffectInstance}）。 */
    private final List<MobEffectInstance> effects;
    /** 物品冷却刻数（20 刻 = 1 秒）。 */
    private final int cooldownTicks;
    /** 是否清除中毒（broad_antidote / antivenom）。 */
    private final boolean clearsPoison;
    /** 是否清除凋零（broad_antidote）。 */
    private final boolean clearsWither;
    /** 是否走止痛药属性修饰符分支（analgesic，非 MobEffect）。 */
    private final boolean analgesic;

    public FormulaDrinkItem(Item.Properties properties,
                            List<MobEffectInstance> effects, int cooldownTicks,
                            boolean clearsPoison, boolean clearsWither, boolean analgesic) {
        super(properties);
        this.effects = List.copyOf(effects);
        this.cooldownTicks = cooldownTicks;
        this.clearsPoison = clearsPoison;
        this.clearsWither = clearsWither;
        this.analgesic = analgesic;
    }

    /** 冷却刻数（自测 / 提示共用）。 */
    public int cooldownTicks() {
        return this.cooldownTicks;
    }

    /** 效果表只读视图。 */
    public List<MobEffectInstance> effects() {
        return this.effects;
    }

    /** 是否清中毒。 */
    public boolean clearsPoison() {
        return this.clearsPoison;
    }

    /** 是否清凋零。 */
    public boolean clearsWither() {
        return this.clearsWither;
    }

    /** 是否走止痛药属性修饰符分支。 */
    public boolean isAnalgesic() {
        return this.analgesic;
    }

    /** 右键开始饮用（32 刻）。 */
    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        player.startUsingItem(hand);
        return InteractionResultHolder.consume(player.getItemInHand(hand));
    }

    /** 饮用时长 32 刻。 */
    @Override
    public int getUseDuration(ItemStack stack, LivingEntity entity) {
        return DRINK_DURATION;
    }

    /** 饮用动画 = 原版 DRINK。 */
    @Override
    public UseAnim getUseAnimation(ItemStack stack) {
        return UseAnim.DRINK;
    }

    /**
     * 饮完结算（服务端应用效果 + 冷却；扣件 / 返空瓶照原版药水口径）。
     * 客户端只同步同一步骤里的物品数量与动画，不应用效果。
     */
    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity entity) {
        Player player = entity instanceof Player p ? p : null;
        if (player instanceof ServerPlayer serverPlayer) {
            CriteriaTriggers.CONSUME_ITEM.trigger(serverPlayer, stack);
        }
        if (!level.isClientSide && player instanceof ServerPlayer serverPlayer) {
            apply(serverPlayer);
            serverPlayer.getCooldowns().addCooldown(this, this.cooldownTicks);
        }
        if (player != null) {
            player.awardStat(Stats.ITEM_USED.get(this));
            stack.consume(1, player);
        }
        // 空瓶返还：创造模式（hasInfiniteMaterials）不扣不返；生存模式最后一瓶直接返回空瓶，
        // 还有剩余则把空瓶塞回背包（满则掉落）。
        if (player == null || !player.hasInfiniteMaterials()) {
            if (stack.isEmpty()) {
                return new ItemStack(net.minecraft.world.item.Items.GLASS_BOTTLE);
            }
            if (player != null) {
                ItemStack bottle = new ItemStack(net.minecraft.world.item.Items.GLASS_BOTTLE);
                if (!player.getInventory().add(bottle)) {
                    player.drop(bottle, false);
                }
            }
        }
        entity.gameEvent(GameEvent.DRINK);
        return stack;
    }

    /** 服务端应用一瓶药剂：清负面效果 → 止痛药修饰符 → 逐个添加 MobEffect。 */
    private void apply(ServerPlayer player) {
        if (this.clearsPoison) {
            player.removeEffect(MobEffects.POISON);
        }
        if (this.clearsWither) {
            player.removeEffect(MobEffects.WITHER);
        }
        if (this.analgesic) {
            ModFormulaItems.applyAnalgesic(player);
        }
        for (MobEffectInstance effect : this.effects) {
            player.addEffect(new MobEffectInstance(effect));
        }
    }

    /**
     * 药剂提示行（2026-12-31 起改用原版药水效果行）—— 顺序：
     * <ol>
     *   <li><b>效果</b>：{@link PotionContents#addPotionTooltip(Iterable, java.util.function.Consumer, float, float)}
     *       （1.0F, 1.0F）输出原版效果名 / 等级 / 时长 / 类别配色（需要时含原版「当你饮用时」属性段）；
     *       {@code effects} 为空（止痛药）时<b>不调用</b>，避免原版把空列表画成 “No Effects” 行；</li>
     *   <li>清除负面：GRAY {@code tooltip.unit_operations.formula.clears_poison} /
     *       {@code tooltip.unit_operations.formula.clears_wither}；</li>
     *   <li>止痛药：BLUE {@code tooltip.unit_operations.formula.analgesic_effect}（击退抗性 +0.4）+
     *       GRAY {@code tooltip.unit_operations.formula.analgesic_duration}（75 秒）；</li>
     *   <li>所有药剂：GRAY {@code tooltip.unit_operations.formula.cooldown}（唯一参数 =
     *       {@code cooldownTicks / 20} 秒）+ DARK_GRAY {@code tooltip.unit_operations.formula.bottle}。</li>
     * </ol>
     */
    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        // ① 效果行：原版药水效果词条（空列表不调用，避免原版 “No Effects” 行）。
        if (!this.effects.isEmpty()) {
            PotionContents.addPotionTooltip(this.effects, tooltip::add, 1.0F, 1.0F);
        }
        // ② 清除负面效果说明。
        if (this.clearsPoison) {
            tooltip.add(Component.translatable("tooltip.unit_operations.formula.clears_poison")
                    .withStyle(ChatFormatting.GRAY));
        }
        if (this.clearsWither) {
            tooltip.add(Component.translatable("tooltip.unit_operations.formula.clears_wither")
                    .withStyle(ChatFormatting.GRAY));
        }
        // ③ 止痛药：属性型效果行（原版正向属性行用蓝色）+ 持续时长（灰）。
        if (this.analgesic) {
            tooltip.add(Component.translatable("tooltip.unit_operations.formula.analgesic_effect")
                    .withStyle(ChatFormatting.BLUE));
            tooltip.add(Component.translatable("tooltip.unit_operations.formula.analgesic_duration")
                    .withStyle(ChatFormatting.GRAY));
        }
        // ④ 冷却（秒 = 刻 / 20）+ ⑤ 返瓶说明。
        tooltip.add(Component.translatable("tooltip.unit_operations.formula.cooldown",
                        this.cooldownTicks / 20)
                .withStyle(ChatFormatting.GRAY));
        tooltip.add(Component.translatable("tooltip.unit_operations.formula.bottle")
                .withStyle(ChatFormatting.DARK_GRAY));
    }
}
