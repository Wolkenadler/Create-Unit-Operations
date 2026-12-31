/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.mixin;

import com.rog.unit_operations.bootstrap.RepeatingCrossbowItem;

import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * <b>连弩箭矢 / 弩箭的无敌帧穿透</b>（R9-B，只 mixin 原版 {@link LivingEntity}，不改任何第三方 mod）。
 *
 * <h2>🔴 为什么需要它</h2>
 * 原版 {@code LivingEntity.hurt(DamageSource, float)} 在 {@code invulnerableTime > 10} 时走“无敌帧”分支：
 * 同一次攻击的伤害 {@code amount <= lastHurt} 会被直接拒绝返回 {@code false}。钛合金连弩的连发间隔是
 * <b>3 刻</b>（特种钢 4 刻），一梭子里相邻两发会在上一发的 10 刻受击无敌窗口内命中同一目标 ⇒ 第二发起
 * {@code target.hurt(...)} 返回 {@code false} ⇒ 原版 {@code AbstractArrow.onHitEntity} 把这次命中当成
 * “被挡下”走 {@code deflect(REVERSE, ...)}：箭被弹飞、该发伤害丢失，玩家看到的就是“连弩 4 tick 连射
 * 打在怪上会被弹开；改连点就正常”（连点两发间隔 > 10 刻，没有被无敌帧挡住）。
 *
 * <h2>🔴 修复口径（只影响连弩射出的箭）</h2>
 * 在 {@code hurt} 的 {@code HEAD}：若伤害的直接来源是 {@link AbstractArrow}，且该箭记录的发射武器栈
 * （{@code arrow.getWeaponItem()}，由 {@code ProjectileWeaponItem#shoot → createProjectile → createArrow}
 * 传入的 weaponStack）的物品是 {@link RepeatingCrossbowItem}，就把本实体的 {@code invulnerableTime} 清零。
 * 这样本次 {@code hurt} 会正常进入完整的受击结算分支并返回 {@code true}（不触发 {@code deflect} 反弹）。
 * <ul>
 *   <li>只认 {@code RepeatingCrossbowItem}：模组 5 档连弩射出的<b>普通箭 / 特殊箭 / 多重射击 / 穿透</b>都带这把
 *       武器栈 ⇒ 全部生效；原版弓 / 弩 / 三叉戟 / 其它模组武器 / 陷阱 / 爆炸等直接来源不是“连弩射出的箭”的
 *       伤害一律不受影响；</li>
 *   <li>{@code invulnerableTime} 是 {@code Entity} 上的 <b>public int</b> 字段（1.21.1 已 javap 核对）；
 *       {@code LivingEntity.hurt(DamageSource, float)Z} 为 public；</li>
 *   <li>清零发生在 {@code hurt} 最开头（无敌判定之前），于是该伤害进入 {@code else} 完整结算分支：重置
 *       {@code lastHurt} / {@code invulnerableTime=20} 并正常扣血、触发附魔与击退；</li>
 *   <li>兼容性：不取消事件、不修改任何返回值，只在 HEAD 修改本实体字段；服务端与客户端通用
 *       （{@code hurt} 为双方共用逻辑）；</li>
 *   <li>连弩自身的“连发最小间隔 I”仍由 {@code RepeatingCrossbowItem} 的状态机约束，本 Mixin 只管命中结算。</li>
 * </ul>
 *
 * <p>⚠️ 本类须由 {@code unit_operations.mixins.json} 的 {@code "mixins"} 数组登记
 * （{@code "CrossbowIFrameMixin"}）后才会生效；本任务只建类，mixins.json 由 lead 合入。
 */
@Mixin(LivingEntity.class)
public abstract class CrossbowIFrameMixin {

    /**
     * 连弩射出的箭命中时清掉受击无敌帧：让 {@code hurt} 返回 true，避免 {@code AbstractArrow.onHitEntity}
     * 把连发中后续几发当作被挡下而 {@code deflect} 反弹。
     *
     * @param source 本次伤害来源（{@code getDirectEntity()} 为箭实体）
     * @param amount 伤害量（未使用）
     * @param cir    原方法返回值回调（本注入不修改返回值；清无敌帧后原方法自行进入正常结算分支并返回 true）
     */
    @Inject(method = "hurt(Lnet/minecraft/world/damagesource/DamageSource;F)Z", at = @At("HEAD"))
    private void unit_operations$clearInvulnerableTimeForRepeatingCrossbowArrow(DamageSource source, float amount,
                                                                              CallbackInfoReturnable<Boolean> cir) {
        if (!(source.getDirectEntity() instanceof AbstractArrow arrow)) {
            return;
        }
        ItemStack weapon = arrow.getWeaponItem();
        if (weapon != null && !weapon.isEmpty() && weapon.getItem() instanceof RepeatingCrossbowItem) {
            // invulnerableTime 声明在 Entity（public int）；LivingEntity 继承该字段，清 0 后本次 hurt 不被无敌帧拒绝。
            ((LivingEntity) (Object) this).invulnerableTime = 0;
        }
    }
}
