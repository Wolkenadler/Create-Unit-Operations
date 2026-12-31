/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

/**
 * <b>平衡数值的唯一出处</b> —— 一个 {@code net.minecraft} import 都没有的纯类。
 *
 * <h2>🔴 为什么要把这个数从 {@link ModEvents} 里抠出来</h2>
 * 「穿满全套的固定减伤」这一条曾经在<b>三处各写一个数</b>：
 * {@code ModEvents} 的代码、它的类 javadoc、以及两个语言文件。
 * 结果是 80% / 95% / 95% 三个数字长期打架，而<b>没有一条判据盯着它</b> ——
 * 谁改都发现不了。抠成一个常量之后：
 * <ul>
 *   <li>代码只有一处真相（{@link #FULL_SET_DAMAGE_MULTIPLIER}）；</li>
 *   <li>它是<b>纯类</b> ⇒ 能被离线自测加载，
 *       于是 {@code UnitOperationsSelfTest} 终于能对它有断言（注入即红）。</li>
 * </ul>
 * <p>🔸 沿革：原 80% → 2026-10-03 某轮改 95%（javadoc 未同步，属失真的由来）
 * → 2026-10-03 改 99%。本常量即 99% 那一版。
 */
public final class Balance {

    private Balance() {
    }

    /**
     * 穿满基岩合金全套时，<b>最终落地伤害</b>的倍率。
     *
     * <p>作用点在 {@code LivingDamageEvent.Pre}（护甲 / 附魔 / 抗性全部结算之后），
     * 所以它是"一刀 0.01 倍"的**固定倍率** —— 不受护甲值、韧性、护甲穿透影响。
     * <p>🔴 {@code 0.01F} = 减伤 <b>99%</b>。改这个数就等于改减伤百分比，
     * 两个语言文件里的 tooltip 也是描述它的，必须一起改（自测会拦）。
     */
    public static final float FULL_SET_DAMAGE_MULTIPLIER = 0.01F;

    /**
     * 穿满全套时的减伤百分比（{@code 1 - 倍率}，四舍五入到整数）。
     *
     * <p>供自测独立核对"0.01F 就是 99%"这条等价关系；
     * <b>不要</b>在别处再手写一遍百分比，一律引用本方法。
     */
    public static int fullSetDamageReductionPercent() {
        return Math.round((1.0F - FULL_SET_DAMAGE_MULTIPLIER) * 100.0F);
    }

    // =================================================================
    // 2026-10-03 本轮新增：剑 / 斧 的 300 实战 DPS 参数 + 靴子移速加成
    // -----------------------------------------------------------------
    // 🔴 这里**只**放本轮点名的数值，且全是纯数字 ⇒ 离线自测可断言。
    //    ⚠️ 等级加成（{@code getAttackDamageBonus()} 的 30.0F）**故意不搬进来** ——
    //       它属于"不许动的数值"，不进本类。
    // =================================================================

    /**
     * 剑的伤害参数（{@code SwordItem.createAttributes} 的第 2 个实参）。
     *
     * <p>成品伤害 = 玩家基础 1 + 等级加成 30 + 本参数 ⇒ <b>1 + 30 + 50 = 81</b>。
     * <p>搭配攻速参数 {@link #SWORD_ATTACK_SPEED_PARAMETER} = {@code -0.3F}
     * （玩家基础攻速 4.0 ⇒ 每秒 3.7 击）⇒ <b>标称</b> DPS ≈ <b>299.7</b>。
     * <p>🔴 <b>这 299.7 是「标称」，不是「实战」</b> —— 实战还受<b>无敌帧</b>封顶：
     * 有效攻速 = {@code min(攻速, 2)}/秒 ⇒ 攻速 &gt;2 的武器实战 DPS 只有标称的一半
     * （机制与出处见 memory {@code mc-attack-speed-ifame-cap.md}）。
     * 本件攻速 3.7 &gt; 2 ⇒ 实战 ≈ 81×2 = <b>162</b>。
     * <p>🔴 <b>沿革（旧句子逐字留此，可核对、可回滚，不删）</b>：这一行原写
     * 「…⇒ <b>实战 DPS ≈ 299.7</b>」—— 那是把<b>标称</b>误写成"实战"（乘的是 3.7 次/秒，
     * 而不是封顶后的 2 次/秒）。2026-10-06 按上面的机制更正。
     */
    public static final int SWORD_DAMAGE_PARAMETER = 50;

    /** 斧的伤害参数。成品伤害 = 1 + 30 + 89 = <b>120</b>。 */
    public static final int AXE_DAMAGE_PARAMETER = 89;

    /**
     * 剑的攻速参数（{@code createAttributes} 的第 3 个实参）。
     * <p>🔴 这是"好不容易调好"的那一档，改它就是事故。
     */
    public static final float SWORD_ATTACK_SPEED_PARAMETER = -0.3F;

    // =================================================================
    // 2026-12-30 唐刀 R9：用攻速换攻击力
    // 用户原话：「唐刀的数值呢，我想的是用一定攻速换取攻击力」。
    // -----------------------------------------------------------------
    // 基岩合金剑：成品 81 伤害 × 3.7 次/秒 = 标称 299.7（无敌帧封顶后实战 81×2 = 162）。
    // 基岩合金唐刀：成品 100 伤害 × 3.0 次/秒 = 标称 300.0（封顶后实战 100×2 = 200）。
    //   ⇒ 每击 +19（+23.5%），攻速 −0.7 次/秒（−18.9%），标称 DPS 持平（299.7→300.0），
    //     实战落在剑（162）与斧（240）之间。
    //   换算：成品伤害 = 玩家基础 1 + tier 加成 30 + 参数 ⇒ 69 → 100（剑 50 → 81）；
    //         攻速 = 玩家基础 4.0 + 参数 ⇒ -1.0F → 3.0（剑 -0.3F → 3.7）。
    // 🔴 只换「攻速 ↔ 攻击力」这一对；耐久 80000 / 交互 +2 / 防火 / tier / 附魔上限全部沿用剑，不动。
    // =================================================================

    /** 唐刀伤害参数（成品 1 + 30 + 69 = <b>100</b>；基岩剑为 50 ⇒ 81）。 */
    public static final int TANG_DAO_DAMAGE_PARAMETER = 69;

    /** 唐刀攻速参数（4.0 + (-1.0) = <b>3.0</b> 次/秒；基岩剑为 -0.3 ⇒ 3.7）。 */
    public static final float TANG_DAO_ATTACK_SPEED_PARAMETER = -1.0F;

    /**
     * 斧的攻速参数。4.0 + (-1.5) = 2.5 击/秒 ⇒ <b>标称</b> DPS = 120 × 2.5 = <b>300.0</b>。
     * <p>⚠️ 同上：2.5 &gt; 2 ⇒ 实战受无敌帧封顶 ≈ 120×2 = <b>240</b>
     * （见 {@link #SWORD_DAMAGE_PARAMETER} 那条与 memory {@code mc-attack-speed-ifame-cap.md}）。
     */
    public static final float AXE_ATTACK_SPEED_PARAMETER = -1.5F;

    /**
     * 穿基岩合金靴子时的移动速度加成（{@code ADD_MULTIPLIED_TOTAL}，+20%）。
     *
     * <p>🔴 <b>照原版"速度 I"药水的写法</b>：原版 {@code MobEffects.MOVEMENT_SPEED}
     * 用的就是 {@code Attributes.MOVEMENT_SPEED} + {@code ADD_MULTIPLIED_TOTAL}
     * + {@code 0.2}（见 {@code MobEffects} 静态块）⇒ 两者数值、量纲一致，
     * 但本实现**不走 MobEffect**（那会进状态栏），而是直接挂属性修饰符。
     */
    public static final double BOOTS_SPEED_BONUS = 0.20;

    /**
     * 基岩合金五件工具的<b>交互距离加成</b>（{@code ADD_VALUE}，<b>+2 格</b>）。
     *
     * <p>用户 2026-10-06：「**再给所有的基岩合金工具的交互距离 +2**」。
     *
     * <h2>🔴 口径：<b>在基准上再加 2 格</b>，不是"设成 2"</h2>
     * 它是 {@link net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation#ADD_VALUE}
     * 的<b>加数</b> ⇒ 实际值 = 玩家基准 + 2：
     * <ul>
     *   <li>{@code Attributes.BLOCK_INTERACTION_RANGE} 基准 <b>4.5</b> ⇒ <b>6.5</b>；</li>
     *   <li>{@code Attributes.ENTITY_INTERACTION_RANGE} 基准 <b>3.0</b> ⇒ <b>5.0</b>。</li>
     * </ul>
     * 🔸 两条属性<b>都要加</b>：方块交互管"够得着多远的方块"，实体交互管
     * "够得着多远的实体"（剑的交互对象正是实体）。"交互距离"这个说法通用地含两者。
     * <p>🔸 它进本类的理由与靴子移速一样：本类是<b>纯类</b>（零 MC import）
     * ⇒ 离线自测能对它断言（注入即红）。数值级断言在
     * {@code UnitOperationsSelfTest} 第 73 组；<b>落在物品上</b>的机制在
     * {@code BedrockAlloyToolAttributes}。
     */
    public static final double TOOL_REACH_BONUS = 2.0;
}
