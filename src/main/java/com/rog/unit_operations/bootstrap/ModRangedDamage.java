/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;

import javax.annotation.Nullable;

/**
 * <b>弓弩相关伤害类型 key</b> —— 1.21.1 的伤害类型是数据驱动，代码只持有
 * {@link ResourceKey}；伤害类型 JSON 与标签由数据同事提供：
 * <ul>
 *   <li>{@code data/unit_operations/damage_type/armor_piercing.json}（{@code message_id: "armor_piercing"}）；</li>
 *   <li>{@code data/minecraft/tags/damage_type/{bypasses_armor,bypasses_cooldown,bypasses_wolf_armor,no_knockback}.json}
 *       均追加 {@code unit_operations:armor_piercing}。</li>
 * </ul>
 *
 * <p>🔴 为什么穿甲箭不用 {@code damageSources().magic()}：{@code magic} 不在
 * {@code bypasses_cooldown} 里，主箭命中后目标的 {@code invulnerableTime = 20}、{@code lastHurt = 8}，
 * 追加的 2 点会因 {@code 2 <= lastHurt} 被原版受击规则直接吞掉；自定义类型进
 * {@code bypasses_cooldown} 才真正生效（R5 §7.2.1）。
 */
public final class ModRangedDamage {

    private ModRangedDamage() {
    }

    /** 穿甲箭追加伤害的伤害类型：{@code unit_operations:armor_piercing}。 */
    public static final ResourceKey<DamageType> ARMOR_PIERCING = ResourceKey.create(
            Registries.DAMAGE_TYPE,
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "armor_piercing"));

    /**
     * 构造穿甲追加伤害来源：击杀归属给 {@code causingEntity}（射手，缺省为本箭），
     * 直接来源给 {@code directEntity}（本箭）。
     */
    public static DamageSource armorPiercing(Level level, @Nullable Entity causingEntity,
                                             @Nullable Entity directEntity) {
        return level.damageSources().source(ARMOR_PIERCING, causingEntity, directEntity);
    }
}
