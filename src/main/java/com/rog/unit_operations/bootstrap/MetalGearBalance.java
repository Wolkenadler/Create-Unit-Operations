/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

/**
 * <b>六档金属装备（R2 实装，R7 / R8 数值加码）数值唯一出处</b> —— 纯类（零 MC import ⇒ 离线自测可直接断言）。
 *
 * <p>六档 = 青铜（仅补 4 甲）→ 钢 → 不锈钢 → 钛 → 镍基高温合金 → 特种钢；
 * 基岩合金终局不动。方案见 {@code 预览/金属锭装备梯度-R2-20261230/方案.md} §5 / §6；
 * R8 数值见 {@code 预览/全装备数值膨胀-R8-20261231/方案.md}。
 * <p>🔸 2026-12-31 R7 全装备数值加码：因产业链投入高，六档护甲的防御 / 耐久基数 / 韧性 /
 * 击退抗性 / 附魔与五档新工具的耐久 / 挖掘速度 / 攻击加成一起上调（数值见下表）；
 * <b>基岩合金装备、套装能力、挖掘等级、修复材料、攻击/攻速参数一律不变</b>。
 * <p>🔸 2026-12-31 R8 第二次数值加码：用户批准的最新修正版 —— 六档护甲防御按逐档递增
 * （青铜 3/7/5/2 合计 17，仍低于钻石 20；钢/不锈/钛/镍/特钢合计 25/29/32/36/40），
 * 基耐久 / 韧性 / 击退 / 附魔与五档工具面板再次上调；套装能力、附魔、挖掘等级、
 * 修复材料、攻击/攻速参数不变。
 *
 * <p>🔴 <b>只在本文写一次</b>：
 * <ul>
 *   <li>{@link MetalGearMaterials} 读护甲 / 工具数值来造 6 个 {@code ArmorMaterial} 与 5 个 {@code Tier}；</li>
 *   <li>{@link ModMetalGear} / {@link ModEarlyGame} 读护甲耐久基数来挂
 *       {@code .durability(type.getDurability(base))}；</li>
 *   <li>{@link ModEvents} 读钛全套移速与高温合金火焰倍率；</li>
 *   <li>{@link SpecialSteelSwordItem} 等 5 个子类读特种钢逐件耐久。</li>
 * </ul>
 *
 * <h2>口径（每件各加一次）</h2>
 * 护甲材质里的韧性 / 击退抗性是<b>每件</b>值：四件全套合计为 4 倍
 * （如特种钢韧性 9.0/件 → 全套 36.0；击退 0.25/件 → 全套 1.00）。
 * 原版护甲减伤在护甲值合计 20 点处封顶 80%（青铜 17 仍低于封顶；钢起各档合计均 ≥ 20），
 * 后档差异靠韧性 / 击退抗性 / 耐久 / 附魔 / 能力体现。
 */
public final class MetalGearBalance {

    private MetalGearBalance() {
    }

    // ── 护甲四件耐久系数（与 ArmorItem.Type 同口径：基数 × 11 / 16 / 15 / 13） ──
    /** 头盔耐久系数。 */
    public static final int HELMET_DURABILITY_FACTOR = 11;
    /** 胸甲耐久系数。 */
    public static final int CHESTPLATE_DURABILITY_FACTOR = 16;
    /** 护腿耐久系数。 */
    public static final int LEGGINGS_DURABILITY_FACTOR = 15;
    /** 靴子耐久系数。 */
    public static final int BOOTS_DURABILITY_FACTOR = 13;

    /**
     * 一档护甲的材质级数值（{@code ArmorMaterial} 的七个实参，防御按四个部位拆开；
     * {@code BODY} 沿用胸甲值）。
     */
    public record ArmorSpec(int helmetDefense, int chestplateDefense, int leggingsDefense,
                            int bootsDefense, int durabilityBase, float toughness,
                            float knockbackResistance, int enchantmentValue) {

        /** 防御合计（头 + 胸 + 腿 + 靴）。 */
        public int totalDefense() {
            return helmetDefense + chestplateDefense + leggingsDefense + bootsDefense;
        }

        /** 某一部位耐久系数下的实算耐久（与 {@code ArmorItem.Type#getDurability} 同口径）。 */
        public int durabilityFor(int factor) {
            return durabilityBase * factor;
        }
    }

    /** 一档工具的等级数值（五件共用；仅特种钢逐件覆写耐久，见 {@code SPECIAL_STEEL_*_USES}）。 */
    public record ToolSpec(int uses, float speed, float attackDamageBonus, int enchantmentValue) {
    }

    // ── 六档护甲（P1 青铜 / P2 钢 / P2 晚 不锈钢 / P3 钛 / P3 晚 高温合金 / P4 特种钢） ──
    /** 青铜甲：防御 3/7/5/2（合计 17）、基耐久 40、韧性 1.0、击退 0、附魔 16。 */
    public static final ArmorSpec BRONZE_ARMOR = new ArmorSpec(3, 7, 5, 2, 40, 1.0F, 0.0F, 16);
    /** 钢甲：防御 5/9/7/4（合计 25）、基耐久 64、韧性 3.0、击退 0、附魔 16。 */
    public static final ArmorSpec STEEL_ARMOR = new ArmorSpec(5, 9, 7, 4, 64, 3.0F, 0.0F, 16);
    /** 不锈钢甲：防御 5/11/8/5（合计 29）、基耐久 88、韧性 4.5、击退 0.08/件、附魔 18。 */
    public static final ArmorSpec STAINLESS_STEEL_ARMOR = new ArmorSpec(5, 11, 8, 5, 88, 4.5F, 0.08F, 18);
    /** 钛甲：防御 6/11/9/6（合计 32）、基耐久 80、韧性 5.0、击退 0.08/件、附魔 18。 */
    public static final ArmorSpec TITANIUM_ARMOR = new ArmorSpec(6, 11, 9, 6, 80, 5.0F, 0.08F, 18);
    /** 镍基高温合金甲：防御 7/13/10/6（合计 36）、基耐久 120、韧性 7.0、击退 0.15/件、附魔 22。 */
    public static final ArmorSpec NICKEL_SUPERALLOY_ARMOR = new ArmorSpec(7, 13, 10, 6, 120, 7.0F, 0.15F, 22);
    /** 特种钢甲：防御 8/14/11/7（合计 40）、基耐久 160、韧性 9.0、击退 0.25/件、附魔 24。 */
    public static final ArmorSpec SPECIAL_STEEL_ARMOR = new ArmorSpec(8, 14, 11, 7, 160, 9.0F, 0.25F, 24);

    // ── 五档新工具 Tier（青铜沿用 EarlyGameBalance.BRONZE_*） ──
    /** 钢工具：2200 / 9.5 / +8.0 / 附魔 16（钻石级挖掘）。 */
    public static final ToolSpec STEEL_TOOL = new ToolSpec(2200, 9.5F, 8.0F, 16);
    /** 不锈钢工具：3600 / 10.5 / +12.0 / 附魔 18（钻石级挖掘）。 */
    public static final ToolSpec STAINLESS_STEEL_TOOL = new ToolSpec(3600, 10.5F, 12.0F, 18);
    /** 钛工具：3000 / 11.0 / +16.0 / 附魔 18（钻石级挖掘）。 */
    public static final ToolSpec TITANIUM_TOOL = new ToolSpec(3000, 11.0F, 16.0F, 18);
    /** 镍基高温合金工具：5200 / 12.0 / +21.0 / 附魔 20（下界合金级挖掘）。 */
    public static final ToolSpec NICKEL_SUPERALLOY_TOOL = new ToolSpec(5200, 12.0F, 21.0F, 20);
    /**
     * 特种钢工具：默认耐久 9000（= 镐的逐件值）/ 13.0 / +28.0 / 附魔 22（下界合金级挖掘）。
     * <p>⚠️ 五件工具的<b>实际</b>最大耐久由 {@link SpecialSteelSwordItem} 等 5 个子类
     * 覆写 {@code getMaxDamage(ItemStack)} 返回下面的逐件常量（{@code Tier#getUses()} 仅作默认值）。
     */
    public static final ToolSpec SPECIAL_STEEL_TOOL = new ToolSpec(9000, 13.0F, 28.0F, 22);

    // ── 特种钢逐件耐久（镐 9000 / 斧 8200 / 锹 8200 / 剑 7600 / 锄 6200） ──
    /** 特种钢镐耐久。 */
    public static final int SPECIAL_STEEL_PICKAXE_USES = 9000;
    /** 特种钢斧耐久。 */
    public static final int SPECIAL_STEEL_AXE_USES = 8200;
    /** 特种钢锹耐久。 */
    public static final int SPECIAL_STEEL_SHOVEL_USES = 8200;
    /** 特种钢剑耐久。 */
    public static final int SPECIAL_STEEL_SWORD_USES = 7600;
    /** 特种钢锄耐久。 */
    public static final int SPECIAL_STEEL_HOE_USES = 6200;

    // ── 全套能力数值 ──
    /** 钛四件齐全：移动速度 {@code ADD_MULTIPLIED_TOTAL +0.08}（+8%）。 */
    public static final double TITANIUM_FULL_SET_SPEED_BONUS = 0.08;
    /** 镍基高温合金四件齐全：{@code IS_FIRE}（火焰/岩浆/点燃/热地面）伤害 ×0.5。 */
    public static final float SUPERALLOY_FULL_SET_FIRE_MULTIPLIER = 0.5F;
}
