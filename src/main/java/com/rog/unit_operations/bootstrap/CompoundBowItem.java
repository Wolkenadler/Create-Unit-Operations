/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.event.EventHooks;

import java.util.List;

/**
 * <b>复合弓（5 把共用一个类）</b> —— {@code CompoundBowItem extends BowItem}，构造传一档 {@link RangedBalance.BowSpec}。
 *
 * <p>设计（R5 §9.1 / §9.2，数值按 R6 §6.1）：
 * <ul>
 *   <li><b>蓄力</b>：原版 {@code BowItem.getPowerForTime} 写死 20 刻；这里整体覆写 {@link #releaseUsing}，
 *       用 {@link RangedBalance#powerForCharge(int, int)} 以档位拉满刻数 T 代入
 *       {@code clamp((x² + 2x)/3)}，保留 {@code f < 0.1} 不可发射门槛与 {@code f == 1.0} 才暴击；</li>
 *   <li><b>箭速 / 基础伤害</b>：发射速度 = {@code f × V}（满蓄力 = V）；
 *       {@link #customArrow} 把基础伤害设为 {@code B = D / V}（满蓄力无附魔下限 = D）；</li>
 *   <li>其余 {@code use} / {@code getUseDuration}（72000）/ {@code getUseAnimation}（BOW）/
 *       {@code getAllSupportedProjectiles}（ARROW_ONLY，读 {@code #minecraft:arrows}）沿用 {@link BowItem}；</li>
 *   <li>附魔值 / 修复材料按档覆写；修复物品 id 只在 {@link RangedBalance} 写一次，这里按注册表 id 解析
 *       （碳纤维弓 = {@code carbon_fiber}，其余四把 = 对应档锭）。</li>
 *   <li><b>物品提示</b>：按用户要求删除数值注释——{@code appendHoverText} 不再覆写（物品栏不显示数值行）；
 *       数值 / 效果信息见工法手册（{@code TOOLTIP_STATS_KEY} 常量一并移除）。</li>
 * </ul>
 * <p>模型 predicate（客户端 {@code RangedItemProperties}）：{@code unit_operations:pulling}、
 * {@code unit_operations:pull}（按各自 T 归一化）。
 */
public class CompoundBowItem extends BowItem {

    private final RangedBalance.BowSpec spec;

    public CompoundBowItem(RangedBalance.BowSpec spec, Item.Properties properties) {
        super(properties);
        this.spec = spec;
    }

    /** 这一把的数值（RangedBalance 唯一真值源）。 */
    public RangedBalance.BowSpec spec() {
        return this.spec;
    }

    /**
     * 松开右键：按档位 T 重算蓄力，满蓄力才暴击（{@code f == 1.0F}），箭速 = {@code f × V}。
     * <p>保留原版流程：{@code EventHooks.onArrowLoose} → {@code draw}（按附魔 / 创造取箭）→
     * 服务端 {@code shoot} → {@code ARROW_SHOOT} 音效 → {@code Stats.ITEM_USED}。
     */
    @Override
    public void releaseUsing(ItemStack stack, Level level, LivingEntity entityLiving, int timeLeft) {
        if (entityLiving instanceof Player player) {
            ItemStack ammo = player.getProjectile(stack);
            if (!ammo.isEmpty()) {
                int i = this.getUseDuration(stack, entityLiving) - timeLeft;
                i = EventHooks.onArrowLoose(stack, level, player, i, !ammo.isEmpty());
                if (i < 0) {
                    return;
                }
                float f = RangedBalance.powerForCharge(i, this.spec.fullDrawTicks());
                if (!((double) f < RangedBalance.MIN_POWER_TO_SHOOT)) {
                    List<ItemStack> list = draw(stack, ammo, player);
                    if (level instanceof ServerLevel serverLevel && !list.isEmpty()) {
                        this.shoot(serverLevel, player, player.getUsedItemHand(), stack, list,
                                f * this.spec.arrowSpeed(), 1.0F, f == 1.0F, null);
                    }
                    level.playSound(null, player.getX(), player.getY(), player.getZ(),
                            SoundEvents.ARROW_SHOOT, SoundSource.PLAYERS, 1.0F,
                            1.0F / (level.getRandom().nextFloat() * 0.4F + 1.2F) + f * 0.5F);
                    player.awardStat(Stats.ITEM_USED.get(this));
                }
            }
        }
    }

    /**
     * 箭实体基础伤害设为 B = D / V（满蓄力无附魔下限 = D，暴击由原版 {@code isCritArrow} 路径随机
     * {@code 0..floor(D/2)+1}）。Power 经原版附魔管线在 {@code AbstractArrow.onHitEntity} 里追加。
     */
    @Override
    public AbstractArrow customArrow(AbstractArrow arrow, ItemStack projectileStack, ItemStack weaponStack) {
        arrow.setBaseDamage(this.spec.baseDamage());
        return arrow;
    }

    /** 附魔值按档覆写（R6：16 / 16 / 18 / 18 / 20）。 */
    @Override
    public int getEnchantmentValue() {
        return this.spec.enchantmentValue();
    }

    /** 修复材料按档：碳纤维弓 = {@code unit_operations:carbon_fiber}，其余四把 = 对应档锭。 */
    @Override
    public boolean isValidRepairItem(ItemStack stack, ItemStack repairCandidate) {
        return matchesItemId(repairCandidate, this.spec.repairItemId());
    }

    /** 候选物品是否就是给定注册 id 的物品（RangedBalance 只存 id，不引 MC 类型）。 */
    static boolean matchesItemId(ItemStack candidate, String itemId) {
        if (candidate.isEmpty()) {
            return false;
        }
        ResourceLocation id = ResourceLocation.tryParse(itemId);
        return id != null && candidate.is(BuiltInRegistries.ITEM.get(id));
    }
}
