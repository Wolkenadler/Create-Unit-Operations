/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.mixin;

import net.minecraft.world.entity.LivingEntity;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/**
 * <b>仅给「龙息附着」追加 magic 伤害时暂存 / 还原无敌帧阈值用</b>的 {@link LivingEntity} 访问器。
 *
 * <p>1.21.1 的 {@code LivingEntity#hurt} 在无敌帧内用 protected 字段 {@code lastHurt} 判断
 * 「本次伤害是否超过上次原始伤害」；{@code MeleeEnchantEffects} 在 {@code ServerTickEvent.Post}
 * 结算龙息附着的 3 点额外 magic 伤害时，需要暂存该字段、清零 {@code invulnerableTime} 造成伤害、
 * 再原样恢复，避免改写原版攻击留下的无敌帧窗口与伤害阈值。除这对访问器外不注入任何逻辑。
 * （{@code invulnerableTime} 本身是 {@code Entity} 的 public 字段，无需访问器。）
 */
@Mixin(LivingEntity.class)
public interface MeleeLivingEntityAccessor {

    @Accessor("lastHurt")
    float getLastHurt();

    @Accessor("lastHurt")
    void setLastHurt(float lastHurt);
}
