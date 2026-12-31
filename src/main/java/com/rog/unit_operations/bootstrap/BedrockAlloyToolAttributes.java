/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.component.ItemAttributeModifiers;

/**
 * 基岩合金五件工具的<b>属性修饰符</b> —— <b>唯一的那个出处</b>。
 *
 * <h2>🔴 本类存在的理由：{@code DataComponents.ATTRIBUTE_MODIFIERS} 是<b>替换型</b>组件</h2>
 * 1.21 里物品的属性修饰符挂在 {@code Item.Properties#attributes(...)} 上，
 * 它写的是 {@code DataComponents.ATTRIBUTE_MODIFIERS} —— <b>整块替换</b>。
 * 工具的<b>攻击力 / 攻速</b>本来就来自 {@code SwordItem.createAttributes(...)} /
 * {@code DiggerItem.createAttributes(...)}（返回一个 {@link ItemAttributeModifiers}）。
 * <p>⇒ 如果为了加交互距离而<b>另起一个</b> {@code new ItemAttributeModifiers(...)} 塞进去，
 * 工具原本的攻击力 / 攻速会被<b>整个冲掉</b>（这是本任务最容易踩的坑）。
 *
 * <h2>🔴 正确做法：在<b>基准之上追加</b>，绝不重建</h2>
 * 先按原样算出基准（{@code XxxItem.createAttributes(...)}，一个字都不改），
 * 再用 {@link ItemAttributeModifiers#withModifierAdded} <b>追加</b>两条交互距离 ——
 * 那个方法只会剔除「同属性 + 同 id」的旧条目，<b>其余条目原样保留</b>，
 * 所以攻击力 / 攻速条目<b>仍然在集合里</b>，一个字节都没动。
 *
 * <h2>🔴 为什么把"五个基准"也收进本类</h2>
 * 这样 {@link ModItems} 只写 {@code .attributes(sword())} —— 它拿到的就是
 * <b>离线自测能直接调用的同一个对象</b>。判据于是验的是"物品真正挂上去的那一份"，
 * 而不是"判据自己另搭的一份"（后者与实物可能分叉，是假绿）。
 *
 * <h2>⚠️ 本类不做什么</h2>
 * 不改任何既有数值（伤害 / 攻速逐字照抄 {@link ModItems} 原样）；
 * 不碰挖掘等级、耐久（那些在 {@link ModMaterials}）。
 */
public final class BedrockAlloyToolAttributes {

    private BedrockAlloyToolAttributes() {
    }

    // ── 稳定 id（本工程命名空间）─────────────────────────────────────────
    // 🔴 必须是"稳定的 id"：它进存档 / 进网络包，改名 = 旧物品上的修饰符对不上。
    //    两条属性各一个 id —— withModifierAdded 的"同属性+同 id 去重"据此工作。
    /** 方块交互距离修饰符的 id。 */
    public static final ResourceLocation BLOCK_REACH_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "bedrock_alloy_tool_block_reach");

    /** 实体交互距离修饰符的 id。 */
    public static final ResourceLocation ENTITY_REACH_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "bedrock_alloy_tool_entity_reach");

    // =================================================================
    // 五个基准 + 追加交互距离 —— ModItems 直接引用这五个方法
    // =================================================================
    // ⚠️ 下面 createAttributes 的实参**逐字照抄 ModItems 原值**（含 -0.3F 这类字面量）——
    //    本次任务是"加交互距离"，**不许顺手改伤害 / 攻速**。
    //    攻击力条目 = 参数 + tier.getAttackDamageBonus()（30.0F）；
    //    攻速条目 = 参数（剑 -0.3 ⇒ 4.0-0.3 = 3.7 次/秒）。
    // =================================================================

    /** 合金剑：伤害 30+50，攻速 -0.3，外加交互距离 +2。 */
    public static ItemAttributeModifiers sword() {
        return withReach(SwordItem.createAttributes(
                ModMaterials.BEDROCK_ALLOY_TIER, Balance.SWORD_DAMAGE_PARAMETER, -0.3F));
    }

    /**
     * 合金唐刀：伤害 30+69，攻速 -1.0，外加交互距离 +2。
     *
     * <p>🔴 2026-12-30 用户：「我想的是用一定攻速换取攻击力」——唐刀<b>刻意不走</b>
     * {@link #sword()}：成品 81→100 伤害（每击 +19）、攻速 3.7→3.0（−0.7 次/秒），
     * 标称 DPS 299.7→300.0 持平，实战 162→200（枪、斧之间）。tier / 耐久 / 交互 +2 不变。
     * 参数只在 {@link Balance#TANG_DAO_DAMAGE_PARAMETER} 与
     * {@link Balance#TANG_DAO_ATTACK_SPEED_PARAMETER} 两处，别在 ModItems 里另写数。
     */
    public static ItemAttributeModifiers tangDao() {
        return withReach(SwordItem.createAttributes(
                ModMaterials.BEDROCK_ALLOY_TIER,
                Balance.TANG_DAO_DAMAGE_PARAMETER,
                Balance.TANG_DAO_ATTACK_SPEED_PARAMETER));
    }

    /** 合金镐：伤害 30+1，攻速 -2.8，外加交互距离 +2。 */
    public static ItemAttributeModifiers pickaxe() {
        return withReach(PickaxeItem.createAttributes(
                ModMaterials.BEDROCK_ALLOY_TIER, 1, -2.8F));
    }

    /** 合金斧：伤害 30+89，攻速 -1.5，外加交互距离 +2。 */
    public static ItemAttributeModifiers axe() {
        return withReach(AxeItem.createAttributes(
                ModMaterials.BEDROCK_ALLOY_TIER, Balance.AXE_DAMAGE_PARAMETER, -1.5F));
    }

    /** 合金锹：伤害 30+1.5，攻速 -3.0，外加交互距离 +2。 */
    public static ItemAttributeModifiers shovel() {
        return withReach(ShovelItem.createAttributes(
                ModMaterials.BEDROCK_ALLOY_TIER, 1.5F, -3.0F));
    }

    /** 合金锄：伤害 30-4，攻速 0.0，外加交互距离 +2。 */
    public static ItemAttributeModifiers hoe() {
        return withReach(HoeItem.createAttributes(
                ModMaterials.BEDROCK_ALLOY_TIER, -4, 0.0F));
    }

    /**
     * 在<b>基准之上追加</b>「方块交互距离 +2」与「实体交互距离 +2」，<b>两条都挂主手</b>。
     *
     * <p>🔴 <b>不许改成"先取基准再 {@code new ItemAttributeModifiers(...)}"</b> ——
     * 那正是会冲掉攻击力 / 攻速的写法。这里只调 {@code withModifierAdded}。
     * <p>🔴 每次调用都<b>新建</b> {@link AttributeModifier} ——
     * 同一个 {@code AttributeModifier} 实例被多个物品共享会出隐患
     * （NeoForge 在 {@code ItemAttributeModifierEvent} 等路径上会按值比较，
     * 共享实例没有任何好处，反而容易被后续代码就地改坏）。
     *
     * @param base {@code XxxItem.createAttributes(...)} 的原样结果
     * @return 基准的全部条目 + 两条交互距离（基准的条目一个不减）
     */
    public static ItemAttributeModifiers withReach(ItemAttributeModifiers base) {
        return base
                // 方块交互：站在 4.5+2 = 6.5 格处仍够得着方块
                .withModifierAdded(Attributes.BLOCK_INTERACTION_RANGE,
                        new AttributeModifier(BLOCK_REACH_ID, Balance.TOOL_REACH_BONUS,
                                AttributeModifier.Operation.ADD_VALUE),
                        EquipmentSlotGroup.MAINHAND)
                // 实体交互：3.0+2 = 5.0 格内够得着实体的交互对象
                .withModifierAdded(Attributes.ENTITY_INTERACTION_RANGE,
                        new AttributeModifier(ENTITY_REACH_ID, Balance.TOOL_REACH_BONUS,
                                AttributeModifier.Operation.ADD_VALUE),
                        EquipmentSlotGroup.MAINHAND);
    }
}
