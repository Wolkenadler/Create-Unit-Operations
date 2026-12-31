/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import javax.annotation.Nullable;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.block.Block;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>基岩合金的数值</b> —— 护甲材质与工具等级。
 *
 * <h2>🔴 口径：它是<b>终局材料</b>，各项都要<b>远超下界合金</b></h2>
 * 用户原话：「**这是个真正终极的材料，远超下界合金**」。
 * ⇒ 这不是"按原版习惯推"出来的数值，是**按定位定的**：每一项都往下界合金之上走一档，
 *    关键项（耐久、韧性、击退抗性、挖掘速度）走<b>一大档</b>。
 *
 * <h2>数值对照（原版 1.21.1 实测口径）</h2>
 * <table border="1">
 *   <caption>护甲</caption>
 *   <tr><th>项</th><th>钻石</th><th>下界合金</th><th><b>基岩合金</b></th><th>倍数</th></tr>
 *   <tr><td>耐久基数</td><td>33</td><td>37</td><td><b>1000</b></td><td>×27.03</td></tr>
 *   <tr><td>头盔 / 胸甲 / 护腿 / 靴 防御</td><td>3/8/6/3</td><td>3/8/6/3</td><td><b>20/30/26/20</b></td><td>合计 20 → <b>96</b></td></tr>
 *   <tr><td>韧性（toughness）</td><td>2.0</td><td>3.0</td><td><b>60.0</b></td><td>×20</td></tr>
 *   <tr><td>击退抗性</td><td>0</td><td>0.1</td><td><b>完全免击退</b>（绑胸甲）</td><td>—</td></tr>
 *   <tr><td>附魔价值</td><td>10</td><td>15</td><td><b>50</b></td><td>×3.33</td></tr>
 * </table>
 * ⚠️ <b>击退抗性这一格要当心口径</b>：材质级 {@code knockbackResistance} 写的是
 *    <b>{@code 0.0F}</b>（上面 {@code new ArmorMaterial(...)} 的最后一个实参）——
 *    因为材质级是"一戴四件都给"，做不到"只绑胸甲"。真正的完全免击退在事件里
 *    （{@code ModEvents#onKnockBack}，只在穿胸甲时生效）。
 * 🔸 <b>为什么韧性/击退抗性给得最狠</b>：防御点有**硬顶**（减伤公式在 20 点处封顶 80%），
 *    再加防御点<b>一分收益都没有</b>；而**韧性（削减穿甲）与击退抗性没有那个顶**
 *    ⇒ "远超下界合金"这句只能靠这两项兑现。这是数值上唯一说得通的地方。
 *
 * <table border="1">
 *   <caption>工具</caption>
 *   <tr><th>项</th><th>钻石</th><th>下界合金</th><th><b>基岩合金</b></th><th>倍数</th></tr>
 *   <tr><td>耐久</td><td>1561</td><td>2031</td><td><b>30000</b>（逐件覆写 70000~100000）</td><td>×14.77；逐件 ×34~49</td></tr>
 *   <tr><td>挖掘速度</td><td>8.0</td><td>9.0</td><td><b>30.0</b></td><td>×3.33</td></tr>
 *   <tr><td>攻击加成</td><td>3.0</td><td>4.0</td><td><b>30.0</b></td><td>×7.5</td></tr>
 *   <tr><td>附魔价值</td><td>10</td><td>15</td><td><b>50</b></td><td>×3.33</td></tr>
 * </table>
 * 🔸 挖掘等级沿用**下界合金那一档**（`INCORRECT_FOR_NETHERITE_TOOL`）——
 *    原版**没有比它更高的等级**，所以"远超"只能体现在**速度/耐久/伤害**上，这一点如实记。
 *
 * <h2>🔴 根因：这些数<b>从来不进</b> {@link Balance}，所以它们只会漂</h2>
 * {@link Balance} 那套「常量 + 离线断言」只收了四样（{@code FULL_SET_DAMAGE_MULTIPLIER}、
 * 剑 / 斧的伤害与攻速参数、靴子移速）—— 本类的护甲 / 工具数值<b>一个都不在里面</b>
 * （{@link Balance} 里还专门写了一句"等级加成 {@code getAttackDamageBonus()} 的 30.0F
 * 故意不搬进来"）。⇒ 本类的数值<b>不在任何判据的射程内</b>，改代码不会有东西变红，
 * 上面两张表于是整体漂了一轮：耐久基数 / 防御 / 韧性 / 附魔 / 工具耐久<b>全与代码不符</b>。
 * 本次逐项按代码重算（见下沿革）。
 *
 * <p>🔴 <b>沿革（旧表逐字留此，可核对、可回滚，不删）</b>—— 更正前这里写的是：
 * <pre>
 *   护甲：耐久基数 120（×3.24）；防御 6/12/10/6（合计 20 → 34）；
 *         韧性 20.0（×6.67）；击退抗性 1.0（绑胸甲，×10）；附魔价值 30（×2）。
 *   工具：耐久 12000（×5.91）；挖掘速度 30.0（×3.33）；
 *         攻击加成 30.0（×7.5）；附魔价值 30（×2）。
 * </pre>
 * 其中"攻击加成"这一格更早还曾写作 <b>12.0</b>（倍数 ×3）—— 那是本类早期的旧值，
 * 比这一次更正还早一轮（至少在 2026-10-03 之前代码就已是 {@code return 30.0F;}，
 * 而表一直没跟上）。该 12.0 一并留此备查。本次更正日期 = 2026-10-04。
 *
 * <h2>🔴 特殊能力：每一项都追溯到一种原料</h2>
 * 用户 2026-10-03：「**玩家经历那么多，结果获得了原版加强**」＋「**可以做一些特殊能力**」。
 * ⇒ 一条从阳极泥提铱走到光刻的链，终点只给"比下界合金多 2 点防御"是**亏账**。
 *    但能力也不能是魔法 —— 每一项都要**指得出是哪一种原料给的**：
 * <table border="1">
 *   <caption>能力 ← 原料</caption>
 *   <tr><th>原料</th><th>材料学性质</th><th>能力（穿满全套）</th></tr>
 *   <tr><td><b>碳-碳复合材料</b></td><td>耐高温</td><td>免疫火焰 / 岩浆</td></tr>
 *   <tr><td><b>人工基岩</b></td><td>它<b>就是地面</b></td><td>免疫摔落伤害</td></tr>
 *   <tr><td><b>铱</b></td><td>极高密度</td><td>免疫爆炸伤害 + <b>完全免击退</b>（1.0）</td></tr>
 * </table>
 * 判定在 {@link ModEvents}（服务端），提示文案在 lang 的
 * {@code tooltip.unit_operations.bedrock_alloy.set_bonus}。
 *
 * <h2>⚠️ 本类<b>不</b>管什么</h2>
 * 只装数值。<b>能力</b>在 {@link ModEvents}；<b>提示</b>在 {@link BedrockAlloyArmorItem}。
 */
public final class ModMaterials {

    private ModMaterials() {
    }

    // ── 护甲 ─────────────────────────────────────────────────────────────
    /** 耐久基数（`ArmorItem.Type#getDurability` 会乘各自的系数）。下界合金 = 37。 */
    public static final int ARMOR_DURABILITY = 1000;

    // 🔴 **耐久差异性**（用户 2026-10-03：「**做一下耐久差异性**」）。
    //    原版所有工具共用一个 `Tier#getUses()` ⇒ 五件工具的耐久**必然一样**。
    //    要做出差异，只能**逐件覆写 `getMaxDamage`**（TieredItem 会用自己的 tier 值把它盖掉，
    //    所以 `Item.Properties#durability()` 在这条路上**是无效的**）。
    //    排序依据：**按本包的使用强度** —— 挖矿是主循环（镐最高），锄最低。
    // 🔴 用户 2026-10-03：「**耐久还不够高**」⇒ 整体再拉一个量级。
    //    （下界合金 = 2031，我们是它的 **34~49 倍**。）
    public static final int DUR_PICKAXE = 100000;
    public static final int DUR_AXE = 90000;
    public static final int DUR_SHOVEL = 90000;
    public static final int DUR_SWORD = 80000;
    public static final int DUR_HOE = 70000;

    public static final DeferredRegister<ArmorMaterial> ARMOR_MATERIALS =
            DeferredRegister.create(Registries.ARMOR_MATERIAL, UnitOperations.MODID);

    /** 护甲材质。穿戴贴图：`textures/models/armor/bedrock_alloy_layer_1/2.png`。 */
    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> BEDROCK_ALLOY_ARMOR =
            ARMOR_MATERIALS.register("bedrock_alloy", () -> new ArmorMaterial(
                    defense(),
                    50,                                     // 附魔价值（下界合金 15）
                    SoundEvents.ARMOR_EQUIP_NETHERITE,
                    () -> Ingredient.of(ModItems.BEDROCK_ALLOY_INGOT.get()),
                    List.of(new ArmorMaterial.Layer(
                            ResourceLocation.fromNamespaceAndPath(
                                    UnitOperations.MODID, "bedrock_alloy"))),
                    60.0F,                                  // 韧性（下界合金 3.0）
                    // 🔴 击退抗性**留 0** —— 免击退要**绑在胸甲上**（用户 2026-10-03），
                    //    而材质级的 knockbackResistance 是"一戴就四件都给"⇒ 做不到。
                    //    实现改在 ModEvents#onKnockBack（事件）。
                    0.0F));

    private static Map<ArmorItem.Type, Integer> defense() {
        Map<ArmorItem.Type, Integer> m = new EnumMap<>(ArmorItem.Type.class);
        // ⚠️ **如实记**：原版 `Attributes.ARMOR` 的**上限就是 30**，
        //    而减伤公式里**护甲值的贡献在合计 20 点处就封顶了** ⇒
        //    下面这组数**除了 tooltip 上的字变大，不会多给一点减伤**。
        //    真正在起作用的是**韧性（削减穿甲）**和 `ModEvents` 里那条 **99% 固定减伤**。
        //    ⇒ 用户要"数值看起来高"，就给足；但别指望它在数值上还能再翻。
        m.put(ArmorItem.Type.HELMET, 20);       // 下界合金 3
        m.put(ArmorItem.Type.CHESTPLATE, 30);   // 8（30 = 原版 armor 属性上限）
        m.put(ArmorItem.Type.LEGGINGS, 26);     // 6
        m.put(ArmorItem.Type.BOOTS, 20);        // 3
        m.put(ArmorItem.Type.BODY, 30);         // 狼甲（原版要求有 BODY 这个键）
        return m;
    }

    // ── 工具 ─────────────────────────────────────────────────────────────
    /** 工具等级。 */
    public static final Tier BEDROCK_ALLOY_TIER = new Tier() {
        @Override
        public int getUses() {
            return 30000;                           // 下界合金 2031（逐件覆写见 DUR_*）
        }

        @Override
        public float getSpeed() {
            return 30.0F;                           // 下界合金 9.0
        }

        @Override
        public float getAttackDamageBonus() {
            return 30.0F;                           // 下界合金 4.0 —— 武器伤害的主要来源
        }

        @Override
        public TagKey<Block> getIncorrectBlocksForDrops() {
            // ⚠️ 原版**没有**比下界合金更高的等级 ⇒ 沿用这一档（见类注释）
            return BlockTags.INCORRECT_FOR_NETHERITE_TOOL;
        }

        @Override
        public int getEnchantmentValue() {
            return 50;                              // 下界合金 15
        }

        @Override
        public Ingredient getRepairIngredient() {
            return Ingredient.of(ModItems.BEDROCK_ALLOY_INGOT.get());
        }
    };

    /** {@code ResourceLocation.fromNamespaceAndPath} 的简写（本类用得到多次）。 */
    private static final String MODID = UnitOperations.MODID;

    public static void register(net.neoforged.bus.api.IEventBus bus) {
        ARMOR_MATERIALS.register(bus);
    }
}
