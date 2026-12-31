/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.component.ItemAttributeModifiers;

/**
 * 六档新增五档（钢 / 不锈钢 / 钛 / 镍基高温合金 / 特种钢）共 25 件工具的
 * <b>主手属性修饰符工厂</b> —— 唯一出处（仿 {@link BedrockAlloyToolAttributes}）。
 *
 * <h2>🔴 为什么必须显式挂 {@code .attributes(...)}</h2>
 * 1.21.1 原版 {@code SwordItem(Tier, Properties)} / {@code PickaxeItem(Tier, Properties)} 等
 * <b>不会</b>自带攻击伤害 / 攻击速度；它们只由各自的 {@code createAttributes(Tier, 伤害参数, 攻速参数)}
 * 生成 {@code ItemAttributeModifiers}，再经 {@code Item.Properties#attributes(...)} 写进
 * {@code DataComponents.ATTRIBUTE_MODIFIERS}。漏挂 ⇒ 物品只有玩家基础 1.0 伤害 / 4.0 攻速。
 * <p>🔴 伤害 = 玩家基础 1 + {@code Tier#getAttackDamageBonus()} + 这里的伤害参数；
 * 攻速 = 玩家基础 4.0 + 这里的攻速参数。等级加成只从 Tier 取，<b>本类不重复写</b>。
 *
 * <h2>参数表（方案 §5.3）</h2>
 * <table border="1">
 *   <caption>五件工具的基础参数（按档只有锄的伤害参数不同）</caption>
 *   <tr><th>件</th><th>伤害参数</th><th>攻速参数</th></tr>
 *   <tr><td>剑</td><td>3</td><td>-2.4</td></tr>
 *   <tr><td>镐</td><td>1.0</td><td>-2.8</td></tr>
 *   <tr><td>斧</td><td>5.0</td><td>-3.0</td></tr>
 *   <tr><td>锹</td><td>1.5</td><td>-3.0</td></tr>
 *   <tr><td>锄</td><td>钢/不锈钢/钛 -3.0；高温合金 -4.0；特种钢 -4.5</td><td>0.0</td></tr>
 * </table>
 * ※ 青铜五件沿用铁级参数（剑 3/-2.4、镐 1/-2.8、斧 6/-3.1、锹 1.5/-3.0、锄 -2/-1），
 * 直接写在 {@link ModEarlyGame} 的注册里，不经过本类（斧/锄参数与五档新工具不同）。
 * <p>🔸 2026-12-31：R7 与 R8 两次全装备数值加码（因产业链投入高）；当前 R8 生效的攻击加成为
 * 钢 +8.0 / 不锈钢 +12.0 / 钛 +16.0 / 镍基高温合金 +21.0 / 特种钢 +28.0。
 * <b>本类的伤害参数与攻速参数始终不动</b>，成品伤害自然随 {@code Tier#getAttackDamageBonus()}
 * 上调（各方法注释已按 R8 加成重算）。
 */
public final class MetalGearToolAttributes {

    private MetalGearToolAttributes() {
    }

    // ── 通用参数（5 个新档共用；仅锄按档取 3 个不同常量） ──────────────────
    /** 剑伤害参数（+ Tier 加成）。 */
    public static final int SWORD_DAMAGE_PARAMETER = 3;
    /** 剑攻速参数。 */
    public static final float SWORD_ATTACK_SPEED_PARAMETER = -2.4F;
    /** 镐伤害参数。 */
    public static final float PICKAXE_DAMAGE_PARAMETER = 1.0F;
    /** 镐攻速参数。 */
    public static final float PICKAXE_ATTACK_SPEED_PARAMETER = -2.8F;
    /** 斧伤害参数。 */
    public static final float AXE_DAMAGE_PARAMETER = 5.0F;
    /** 斧攻速参数。 */
    public static final float AXE_ATTACK_SPEED_PARAMETER = -3.0F;
    /** 锹伤害参数。 */
    public static final float SHOVEL_DAMAGE_PARAMETER = 1.5F;
    /** 锹攻速参数。 */
    public static final float SHOVEL_ATTACK_SPEED_PARAMETER = -3.0F;
    /** 锄攻速参数（五档新工具统一 0.0 ⇒ 4.0 次/秒）。 */
    public static final float HOE_ATTACK_SPEED_PARAMETER = 0.0F;
    /** 锄伤害参数：钢 / 不锈钢 / 钛（Tier 加成 +8.0/+12.0/+16.0 ⇒ 成品 6.0 / 10.0 / 14.0）。 */
    public static final float HOE_DAMAGE_PARAMETER_STANDARD = -3.0F;
    /** 锄伤害参数：镍基高温合金（+21.0 加成下成品 18.0）。 */
    public static final float HOE_DAMAGE_PARAMETER_SUPERALLOY = -4.0F;
    /** 锄伤害参数：特种钢（+28.0 加成下成品 24.5）。 */
    public static final float HOE_DAMAGE_PARAMETER_SPECIAL_STEEL = -4.5F;

    // =================================================================
    // 钢（Tier 加成 +8.0）
    // =================================================================
    /** 钢剑：伤害 1+8+3 = 12.0，攻速 1.6。 */
    public static ItemAttributeModifiers steelSword() {
        return SwordItem.createAttributes(MetalGearMaterials.STEEL_TIER,
                SWORD_DAMAGE_PARAMETER, SWORD_ATTACK_SPEED_PARAMETER);
    }

    /** 钢镐：伤害 1+8+1 = 10.0，攻速 1.2。 */
    public static ItemAttributeModifiers steelPickaxe() {
        return PickaxeItem.createAttributes(MetalGearMaterials.STEEL_TIER,
                PICKAXE_DAMAGE_PARAMETER, PICKAXE_ATTACK_SPEED_PARAMETER);
    }

    /** 钢斧：伤害 1+8+5 = 14.0，攻速 1.0。 */
    public static ItemAttributeModifiers steelAxe() {
        return AxeItem.createAttributes(MetalGearMaterials.STEEL_TIER,
                AXE_DAMAGE_PARAMETER, AXE_ATTACK_SPEED_PARAMETER);
    }

    /** 钢锹：伤害 1+8+1.5 = 10.5，攻速 1.0。 */
    public static ItemAttributeModifiers steelShovel() {
        return ShovelItem.createAttributes(MetalGearMaterials.STEEL_TIER,
                SHOVEL_DAMAGE_PARAMETER, SHOVEL_ATTACK_SPEED_PARAMETER);
    }

    /** 钢锄：伤害 1+8-3 = 6.0，攻速 4.0。 */
    public static ItemAttributeModifiers steelHoe() {
        return HoeItem.createAttributes(MetalGearMaterials.STEEL_TIER,
                HOE_DAMAGE_PARAMETER_STANDARD, HOE_ATTACK_SPEED_PARAMETER);
    }

    // =================================================================
    // 不锈钢（Tier 加成 +12.0）
    // =================================================================
    /** 不锈钢剑：伤害 1+12+3 = 16.0，攻速 1.6。 */
    public static ItemAttributeModifiers stainlessSteelSword() {
        return SwordItem.createAttributes(MetalGearMaterials.STAINLESS_STEEL_TIER,
                SWORD_DAMAGE_PARAMETER, SWORD_ATTACK_SPEED_PARAMETER);
    }

    /** 不锈钢镐：伤害 1+12+1 = 14.0，攻速 1.2。 */
    public static ItemAttributeModifiers stainlessSteelPickaxe() {
        return PickaxeItem.createAttributes(MetalGearMaterials.STAINLESS_STEEL_TIER,
                PICKAXE_DAMAGE_PARAMETER, PICKAXE_ATTACK_SPEED_PARAMETER);
    }

    /** 不锈钢斧：伤害 1+12+5 = 18.0，攻速 1.0。 */
    public static ItemAttributeModifiers stainlessSteelAxe() {
        return AxeItem.createAttributes(MetalGearMaterials.STAINLESS_STEEL_TIER,
                AXE_DAMAGE_PARAMETER, AXE_ATTACK_SPEED_PARAMETER);
    }

    /** 不锈钢锹：伤害 1+12+1.5 = 14.5，攻速 1.0。 */
    public static ItemAttributeModifiers stainlessSteelShovel() {
        return ShovelItem.createAttributes(MetalGearMaterials.STAINLESS_STEEL_TIER,
                SHOVEL_DAMAGE_PARAMETER, SHOVEL_ATTACK_SPEED_PARAMETER);
    }

    /** 不锈钢锄：伤害 1+12-3 = 10.0，攻速 4.0。 */
    public static ItemAttributeModifiers stainlessSteelHoe() {
        return HoeItem.createAttributes(MetalGearMaterials.STAINLESS_STEEL_TIER,
                HOE_DAMAGE_PARAMETER_STANDARD, HOE_ATTACK_SPEED_PARAMETER);
    }

    // =================================================================
    // 钛（Tier 加成 +16.0）
    // =================================================================
    /** 钛剑：伤害 1+16+3 = 20.0，攻速 1.6。 */
    public static ItemAttributeModifiers titaniumSword() {
        return SwordItem.createAttributes(MetalGearMaterials.TITANIUM_TIER,
                SWORD_DAMAGE_PARAMETER, SWORD_ATTACK_SPEED_PARAMETER);
    }

    /** 钛镐：伤害 1+16+1 = 18.0，攻速 1.2。 */
    public static ItemAttributeModifiers titaniumPickaxe() {
        return PickaxeItem.createAttributes(MetalGearMaterials.TITANIUM_TIER,
                PICKAXE_DAMAGE_PARAMETER, PICKAXE_ATTACK_SPEED_PARAMETER);
    }

    /** 钛斧：伤害 1+16+5 = 22.0，攻速 1.0。 */
    public static ItemAttributeModifiers titaniumAxe() {
        return AxeItem.createAttributes(MetalGearMaterials.TITANIUM_TIER,
                AXE_DAMAGE_PARAMETER, AXE_ATTACK_SPEED_PARAMETER);
    }

    /** 钛锹：伤害 1+16+1.5 = 18.5，攻速 1.0。 */
    public static ItemAttributeModifiers titaniumShovel() {
        return ShovelItem.createAttributes(MetalGearMaterials.TITANIUM_TIER,
                SHOVEL_DAMAGE_PARAMETER, SHOVEL_ATTACK_SPEED_PARAMETER);
    }

    /** 钛锄：伤害 1+16-3 = 14.0，攻速 4.0。 */
    public static ItemAttributeModifiers titaniumHoe() {
        return HoeItem.createAttributes(MetalGearMaterials.TITANIUM_TIER,
                HOE_DAMAGE_PARAMETER_STANDARD, HOE_ATTACK_SPEED_PARAMETER);
    }

    // =================================================================
    // 镍基高温合金（Tier 加成 +21.0）
    // =================================================================
    /** 高温合金剑：伤害 1+21+3 = 25.0，攻速 1.6。 */
    public static ItemAttributeModifiers nickelSuperalloySword() {
        return SwordItem.createAttributes(MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                SWORD_DAMAGE_PARAMETER, SWORD_ATTACK_SPEED_PARAMETER);
    }

    /** 高温合金镐：伤害 1+21+1 = 23.0，攻速 1.2。 */
    public static ItemAttributeModifiers nickelSuperalloyPickaxe() {
        return PickaxeItem.createAttributes(MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                PICKAXE_DAMAGE_PARAMETER, PICKAXE_ATTACK_SPEED_PARAMETER);
    }

    /** 高温合金斧：伤害 1+21+5 = 27.0，攻速 1.0。 */
    public static ItemAttributeModifiers nickelSuperalloyAxe() {
        return AxeItem.createAttributes(MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                AXE_DAMAGE_PARAMETER, AXE_ATTACK_SPEED_PARAMETER);
    }

    /** 高温合金锹：伤害 1+21+1.5 = 23.5，攻速 1.0。 */
    public static ItemAttributeModifiers nickelSuperalloyShovel() {
        return ShovelItem.createAttributes(MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                SHOVEL_DAMAGE_PARAMETER, SHOVEL_ATTACK_SPEED_PARAMETER);
    }

    /** 高温合金锄：伤害 1+21-4 = 18.0，攻速 4.0。 */
    public static ItemAttributeModifiers nickelSuperalloyHoe() {
        return HoeItem.createAttributes(MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                HOE_DAMAGE_PARAMETER_SUPERALLOY, HOE_ATTACK_SPEED_PARAMETER);
    }

    // =================================================================
    // 特种钢（Tier 加成 +28.0）
    // =================================================================
    /** 特种钢剑：伤害 1+28+3 = 32.0，攻速 1.6。 */
    public static ItemAttributeModifiers specialSteelSword() {
        return SwordItem.createAttributes(MetalGearMaterials.SPECIAL_STEEL_TIER,
                SWORD_DAMAGE_PARAMETER, SWORD_ATTACK_SPEED_PARAMETER);
    }

    /** 特种钢镐：伤害 1+28+1 = 30.0，攻速 1.2。 */
    public static ItemAttributeModifiers specialSteelPickaxe() {
        return PickaxeItem.createAttributes(MetalGearMaterials.SPECIAL_STEEL_TIER,
                PICKAXE_DAMAGE_PARAMETER, PICKAXE_ATTACK_SPEED_PARAMETER);
    }

    /** 特种钢斧：伤害 1+28+5 = 34.0，攻速 1.0。 */
    public static ItemAttributeModifiers specialSteelAxe() {
        return AxeItem.createAttributes(MetalGearMaterials.SPECIAL_STEEL_TIER,
                AXE_DAMAGE_PARAMETER, AXE_ATTACK_SPEED_PARAMETER);
    }

    /** 特种钢锹：伤害 1+28+1.5 = 30.5，攻速 1.0。 */
    public static ItemAttributeModifiers specialSteelShovel() {
        return ShovelItem.createAttributes(MetalGearMaterials.SPECIAL_STEEL_TIER,
                SHOVEL_DAMAGE_PARAMETER, SHOVEL_ATTACK_SPEED_PARAMETER);
    }

    /** 特种钢锄：伤害 1+28-4.5 = 24.5，攻速 4.0。 */
    public static ItemAttributeModifiers specialSteelHoe() {
        return HoeItem.createAttributes(MetalGearMaterials.SPECIAL_STEEL_TIER,
                HOE_DAMAGE_PARAMETER_SPECIAL_STEEL, HOE_ATTACK_SPEED_PARAMETER);
    }
}
