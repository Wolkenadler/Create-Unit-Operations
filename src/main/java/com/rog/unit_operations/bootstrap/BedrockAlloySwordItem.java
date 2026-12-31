/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tier;

/**
 * 基岩合金剑 —— 耐久 <b>逐件</b>（<b>80000</b>，低于镐的 100000）。
 *
 * <p>2026-12-30：基岩合金唐刀（{@code bedrock_alloy_tang_dao}）也注册为本类，与基岩合金剑
 * 共用同一 tier / 耐久 / 防火；属性各自独立——剑 {@code sword()} 81 伤害 / 3.7 攻速，
 * 唐刀 {@code tangDao()} 100 伤害 / 3.0 攻速（用户「用一定攻速换取攻击力」），
 * 另仅贴图、名称与重锻配方（剑 + 金板）不同。
 *
 * <p>🔴 <b>沿革（旧值逐字留此，可核对、可回滚，不删）</b>：这一行原写「<b>18000</b>，低于镐」——
 * 那是 {@link ModMaterials} 把耐久「整体再拉一个量级」之前的旧刻度（现 {@code DUR_SWORD}=80000），
 * 本行没跟上（即 `comment-drift`：注释不在任何判据的射程内，只会漂）。排序关系「低于镐」不变。
 *
 * <h2>🔴 为什么必须逐件覆写 {@code getMaxDamage}</h2>
 * 用户 2026-10-03：「**做一下耐久差异性**」。
 * <p>{@code TieredItem#getMaxDamage} 返回的是 <b>工具等级</b>那一个<b>共用值</b>
 * ⇒ 五件工具必然同耐久，做不到差异。**只能逐件覆写**。
 * <p>⚠️ 因此 {@code Item.Properties#durability()} <b>在这条路上是无效的</b>
 * （父类会用 tier 的值把它盖掉）—— 在那里设是<b>静默失效</b>，别设。
 */
public class BedrockAlloySwordItem extends SwordItem {

    public BedrockAlloySwordItem(Tier tier, Item.Properties properties) {
        super(tier, properties);
    }

    @Override
    public int getMaxDamage(ItemStack stack) {
        return ModMaterials.DUR_SWORD;
    }
}
