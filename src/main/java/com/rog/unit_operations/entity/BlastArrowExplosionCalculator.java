/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.entity;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Explosion;
import net.minecraft.world.level.ExplosionDamageCalculator;
import net.minecraft.world.phys.Vec3;

import javax.annotation.Nullable;

/**
 * <b>爆裂箭的爆炸伤害计算器</b>（R5 §7.2.3）—— 中心 6.0、半径 2.0、按距离线性衰减，再乘
 * {@code Explosion.getSeenPercent} 遮挡折减；半径内击退 ×0.5；不伤 / 不推射手。
 *
 * <p>🔴 只配合 13 参 {@code Level#explode(..., ExplosionInteraction.NONE, ...)} 使用：
 * {@code NONE} → {@code BlockInteraction.KEEP} ⇒ 不破坏方块、不掉落、不点燃、不引爆 TNT / 不触发红石，
 * 只保留伤害、击退、粒子与声音。**不要**改用 6 参 {@code explode(..., 2.0F, NONE)}（默认计算器中心 29）。
 *
 * <p>距离取爆心 {@link #center} 到实体包围盒最近点的欧氏距离（{@code Entity#distanceToSqr(Vec3)} 口径）；
 * 距离 ≥ 半径时伤害 / 击退为 0。
 */
public class BlastArrowExplosionCalculator extends ExplosionDamageCalculator {

    private final Vec3 center;
    private final float radius;
    private final float centerDamage;
    private final float knockbackMultiplier;
    @Nullable
    private final Entity owner;

    /**
     * @param center             爆心（命中点）
     * @param radius             半径（2.0）
     * @param centerDamage       爆心基础伤害（6.0，线性衰减）
     * @param knockbackMultiplier 半径内击退倍率（0.5）
     * @param owner              射手（排除对象；可空 = 发射器 / 无主箭）
     */
    public BlastArrowExplosionCalculator(Vec3 center, float radius, float centerDamage,
                                         float knockbackMultiplier, @Nullable Entity owner) {
        this.center = center;
        this.radius = radius;
        this.centerDamage = centerDamage;
        this.knockbackMultiplier = knockbackMultiplier;
        this.owner = owner;
    }

    /** 爆心。 */
    public Vec3 center() {
        return this.center;
    }

    /** 半径。 */
    public float radius() {
        return this.radius;
    }

    /**
     * 对单个实体的爆炸伤害：{@code centerDamage × clamp(1 − dist/radius, 0, 1) × getSeenPercent(center, entity)}。
     * 中心 6.0 → 0.5 格 4.5 → 1 格 3.0 → 1.5 格 1.5 → ≥2 格 0；墙体遮挡按原版视线采样折减。
     */
    @Override
    public float getEntityDamageAmount(Explosion explosion, Entity entity) {
        double distance = Math.sqrt(entity.distanceToSqr(this.center));
        if (distance >= (double) this.radius) {
            return 0.0F;
        }
        double falloff = 1.0 - distance / (double) this.radius;
        if (falloff <= 0.0) {
            return 0.0F;
        }
        double seen = Explosion.getSeenPercent(this.center, entity);
        return (float) (this.centerDamage * falloff * seen);
    }

    /** 击退倍率：距爆心 &lt; 半径时返回 0.5，其余 0（原版再乘 (1 − dist / (2R)) × seen）。 */
    @Override
    public float getKnockbackMultiplier(Entity entity) {
        return Math.sqrt(entity.distanceToSqr(this.center)) < (double) this.radius
                ? this.knockbackMultiplier
                : 0.0F;
    }

    /** 不伤 / 不推射手（Explosion 的实体列表已排除 source，这里再兜一层）。 */
    @Override
    public boolean shouldDamageEntity(Explosion explosion, Entity entity) {
        return entity != this.owner;
    }
}
