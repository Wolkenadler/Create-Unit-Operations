/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.core.Holder;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.Equipable;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.DispenserBlock;
import net.minecraft.world.level.gameevent.GameEvent;

/**
 * <b>人工鞘翅</b>（{@code artificial_elytra}）—— R3 定稿的独立胸槽滑翔件（不是护甲）。
 *
 * <p>定位：可穿戴的胸槽鞘翅，耐久 600（原版鞘翅 432 的 +39%，每 20 刻滑翔扣 1 点）；
 * 护甲值 0、不防火、堆叠 1（{@code durability(600)} 自动）；<b>不参与</b>
 * {@link ModEvents#wearsFullSet} 全套判定。附魔（耐久 / 经验修补）由数据标签挂接。
 *
 * <p>依据（NeoForge 1.21.1）：滑翔判定要求两个钩子同时为真 ——
 * {@link #canElytraFly} 决定“能不能飞”，{@link #elytraFlightTick} 决定“这一 tick 是否继续飞并扣耐久”；
 * 只覆写前者的话，起飞后下一 tick 会被默认的 {@code false} 取消。
 * <ul>
 *   <li>{@code isFlyEnabled}：剩 1 点耐久时不能滑翔（与 {@code ElytraItem.isFlyEnabled} 同口径）；</li>
 *   <li>{@code elytraFlightTick}：仅服务端执行；第 10 刻 {@code GameEvent.ELYTRA_GLIDE}、
 *       第 20 刻 {@code hurtAndBreak(1, entity, EquipmentSlot.CHEST)}，恒返回 {@code true}；</li>
 *   <li>修复材料：<b>碳-碳复合材料</b> {@link ModFabItems#CARBON_CARBON}（不是怪物掉落）；
 *       每份修 25% 最大耐久是原版铁砧规则，无需另写；</li>
 *   <li>穿戴：胸槽 {@link EquipmentSlot#CHEST}，右键 = {@code swapWithEquipmentSlot}，
 *       装备音效 {@code SoundEvents.ARMOR_EQUIP_ELYTRA}；发射器行为在构造器登记。</li>
 * </ul>
 */
public class ArtificialElytraItem extends Item implements Equipable {

    public ArtificialElytraItem(Item.Properties properties) {
        super(properties);
        // 发射器可把人工鞘翅装备到胸槽（与护甲共用原版行为）
        DispenserBlock.registerBehavior(this, ArmorItem.DISPENSE_ITEM_BEHAVIOR);
    }

    /**
     * 还能不能滑翔：当前损伤 &lt; 最大耐久 − 1（剩最后 1 点也不能再飞）。
     * 与 {@code ElytraItem.isFlyEnabled} 同一口径；{@code public static} 便于其他代码 / 自测复用。
     */
    public static boolean isFlyEnabled(ItemStack stack) {
        return stack.getDamageValue() < stack.getMaxDamage() - 1;
    }

    /** 是否允许滑翔：与 {@link #isFlyEnabled} 一致。 */
    @Override
    public boolean canElytraFly(ItemStack stack, LivingEntity entity) {
        return isFlyEnabled(stack);
    }

    /**
     * 滑翔每 tick 的回调：服务端每 10 刻发一次滑翔游戏事件、每 20 刻扣 1 点耐久；
     * 恒返回 {@code true}（由服务端权威决定继续飞）。无耐久时由 {@link #canElytraFly} 先拦住。
     */
    @Override
    public boolean elytraFlightTick(ItemStack stack, LivingEntity entity, int flightTicks) {
        if (!entity.level().isClientSide) {
            int next = flightTicks + 1;
            if (next % 10 == 0) {
                if (next % 20 == 0) {
                    stack.hurtAndBreak(1, entity, EquipmentSlot.CHEST);
                }
                entity.gameEvent(GameEvent.ELYTRA_GLIDE);
            }
        }
        return true;
    }

    /**
     * 铁砧修复材料：<b>碳-碳复合材料</b>（{@link ModFabItems#CARBON_CARBON}，
     * 由真空烧结炉用固化预浸料自动化生产）；这是人工鞘翅唯一的修复材料。
     */
    @Override
    public boolean isValidRepairItem(ItemStack toRepair, ItemStack repair) {
        return repair.is(ModFabItems.CARBON_CARBON.get());
    }

    /** 右键穿戴到胸槽（原版鞘翅同一条路径）。 */
    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        return this.swapWithEquipmentSlot(this, level, player, hand);
    }

    /** 装备音效：原版鞘翅同款。 */
    @Override
    public Holder<SoundEvent> getEquipSound() {
        return SoundEvents.ARMOR_EQUIP_ELYTRA;
    }

    /** 占胸槽。 */
    @Override
    public EquipmentSlot getEquipmentSlot() {
        return EquipmentSlot.CHEST;
    }
}
