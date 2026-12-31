/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * <b>食物物品（2026-12-31，用户确认实装；本次只做 10 种食物，不含药剂 / 药用中间体）</b> ——
 * 独立、自包含的 {@link DeferredRegister.Items}，不抢改共享的 {@code ModItems} / {@code ModFabItems}。
 *
 * <h2>🔴 10 种食物（{@link FoodTooltipItem} + 原版 {@link FoodProperties}）</h2>
 * <p>2026-12-31：10 件食物全部改用 {@link FoodTooltipItem}（{@link Item} 子类，只覆写
 * {@code appendHoverText}）：饱食/饱和度行 + 原版药水效果行（{@code PotionContents.addPotionTooltip}）
 * + 概率 &lt; 100% 时的灰色概率行；食物的属性 / 效果 / 堆叠 / 食用时间完全不变（仍由下列
 * {@link FoodProperties} 常量决定）。
 * <table border="1">
 *   <caption>营养 / 饱和修正 / 效果（时长 · 概率） / 堆叠 / 食用时间</caption>
 *   <tr><th>id</th><th>中文</th><th>营养</th><th>饱和修正</th><th>效果</th><th>堆叠</th><th>食用</th></tr>
 *   <tr><td>{@code ration_bar}</td><td>压缩营养棒</td><td>7</td><td>1.2</td><td>无</td><td><b>32</b></td><td>32 刻</td></tr>
 *   <tr><td>{@code berry_can}</td><td>蜜渍浆果罐头</td><td>6</td><td>1.6</td><td>再生 I 0:05（100 刻，1.0）</td><td>16</td><td>32 刻</td></tr>
 *   <tr><td>{@code energy_gel}</td><td>咖啡因能量胶</td><td>3</td><td>0.6</td><td>急迫 I 0:30（600 刻，1.0）</td><td>16</td><td>32 刻</td></tr>
 *   <tr><td>{@code plant_protein_steak}</td><td>植物蛋白排</td><td>9</td><td>1.4</td><td>伤害吸收 I 0:05（100 刻，1.0）</td><td>16</td><td>32 刻</td></tr>
 *   <tr><td>{@code popping_candy}</td><td>跳跳糖</td><td>2</td><td>0.6</td><td>跳跃提升 II 0:08（160 刻，amp 1，1.0）</td><td>16</td><td><b>16 刻（fast）</b></td></tr>
 *   <tr><td>{@code sparkling_water}</td><td>气泡水</td><td>2</td><td>0.3</td><td>跳跃提升 I 0:10（200 刻，1.0）+ 速度 I 0:10（200 刻，1.0）</td><td>16</td><td>32 刻</td></tr>
 *   <tr><td>{@code ice_cream}</td><td>冰淇淋</td><td>5</td><td>1.2</td><td>缓降 I 0:12（240 刻，1.0）+ 抗火 I 0:08（160 刻，1.0）</td><td>16</td><td>32 刻</td></tr>
 *   <tr><td>{@code fortune_cookie}</td><td>幸运饼干</td><td>3</td><td>0.6</td><td>幸运 I 0:30（600 刻，1.0）+ 再生 I 0:05（100 刻，<b>0.25</b>）</td><td>16</td><td>32 刻</td></tr>
 *   <tr><td>{@code spicy_protein_strip}</td><td>香辣蛋白条</td><td>4</td><td>0.6</td><td>力量 I 0:05（100 刻，1.0）+ 速度 I 0:15（300 刻，1.0）</td><td>16</td><td>32 刻</td></tr>
 *   <tr><td>{@code honey_cake}</td><td>蜂蜜蛋糕</td><td>8</td><td>1.2</td><td>再生 I 0:03（60 刻，1.0）</td><td>16</td><td>32 刻</td></tr>
 * </table>
 *
 * <h2>🔴 口径与 API（1.21.1 / NeoForge 21.1.250 已核）</h2>
 * <ul>
 *   <li>{@link FoodProperties.Builder#nutrition(int)} / {@link FoodProperties.Builder#saturationModifier(float)}
 *       / {@link FoodProperties.Builder#effect(MobEffectInstance, float)} / {@link FoodProperties.Builder#fast()}
 *       / {@link FoodProperties.Builder#build()}；{@link Item.Properties#food(FoodProperties)} 挂到物品。</li>
 *   <li><b>饱和修正口径</b>：任务表括号里的“总饱和”按 {@code 营养 × 修正} 记（如 ration_bar 7×1.2=8.4）；
 *       原版 1.21.1 {@code FoodConstants.saturationByModifier(nutrition, modifier) = nutrition × modifier × 2}
 *       ⇒ {@link FoodProperties#saturation()} 实际为表中两倍（ration_bar 16.8）。本类如实传任务给的
 *       {@code saturationModifier}（1.2 等），不另改数值。</li>
 *   <li><b>饱食度</b>：{@code alwaysEdible(false)} 是原版默认（饱食度满时不能吃），本类不调用
 *       {@code alwaysEdible()}；{@code fast()} 仅 {@code popping_candy}（eatSeconds 0.8 → 16 刻），
 *       其余默认 1.6 秒（32 刻）。</li>
 *   <li>效果实例 {@code new MobEffectInstance(MobEffects.<效果>, 刻数[, 等级-1])}；概率传
 *       {@code float}（1.0F 必触发，fortune_cookie 的再生 I 为 0.25F）。</li>
 *   <li>堆叠：{@code ration_bar} <b>32</b>，其余九件 <b>16</b>（无耐久、不可装备、无右键功能）。</li>
 * </ul>
 *
 * <p>集成：{@code UnitOperations} 构造调用 {@link #register(IEventBus)}；创造栏主栏「机械动力：工法」
 * 末尾有 {@code main.formulations}（{@link #BASE_FOODS} 4 件）与 {@code main.flavor}
 * （{@link #FLAVOR_FOODS} 6 件；2026-12-31 用户要求自化学页迁入）。配方 / 语言键 / 研究树由
 * ranged-data / r3-data 负责。
 */
public final class ModFoodItems {

    private ModFoodItems() {
    }

    /** 物品注册器（自包含一份，与 ModItems / ModFermentItems 同口径）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    // ── 食物属性（public 常量，便于自测直接断言）────────────────────────

    /** 压缩营养棒：营养 7 / 饱和修正 1.2 / 无效果 / 堆叠 32。 */
    public static final FoodProperties RATION_BAR_FOOD = new FoodProperties.Builder()
            .nutrition(7)
            .saturationModifier(1.2F)
            .build();

    /** 蜜渍浆果罐头：营养 6 / 1.6 / 再生 I 100 刻 100%。 */
    public static final FoodProperties BERRY_CAN_FOOD = new FoodProperties.Builder()
            .nutrition(6)
            .saturationModifier(1.6F)
            .effect(new MobEffectInstance(MobEffects.REGENERATION, 100), 1.0F)
            .build();

    /** 咖啡因能量胶：营养 3 / 0.6 / 急迫 I 600 刻 100%。 */
    public static final FoodProperties ENERGY_GEL_FOOD = new FoodProperties.Builder()
            .nutrition(3)
            .saturationModifier(0.6F)
            .effect(new MobEffectInstance(MobEffects.DIG_SPEED, 600), 1.0F)
            .build();

    /** 植物蛋白排：营养 9 / 1.4 / 伤害吸收 I 100 刻 100%。 */
    public static final FoodProperties PLANT_PROTEIN_STEAK_FOOD = new FoodProperties.Builder()
            .nutrition(9)
            .saturationModifier(1.4F)
            .effect(new MobEffectInstance(MobEffects.ABSORPTION, 100), 1.0F)
            .build();

    /** 跳跳糖：营养 2 / 0.6 / 跳跃提升 II 160 刻 100% / fast（16 刻）。 */
    public static final FoodProperties POPPING_CANDY_FOOD = new FoodProperties.Builder()
            .nutrition(2)
            .saturationModifier(0.6F)
            .effect(new MobEffectInstance(MobEffects.JUMP, 160, 1), 1.0F)
            .fast()
            .build();

    /** 气泡水：营养 2 / 0.3 / 跳跃提升 I 200 刻 100% + 速度 I 200 刻 100%。 */
    public static final FoodProperties SPARKLING_WATER_FOOD = new FoodProperties.Builder()
            .nutrition(2)
            .saturationModifier(0.3F)
            .effect(new MobEffectInstance(MobEffects.JUMP, 200), 1.0F)
            .effect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 200), 1.0F)
            .build();

    /** 冰淇淋：营养 5 / 1.2 / 缓降 I 240 刻 100% + 抗火 I 160 刻 100%。 */
    public static final FoodProperties ICE_CREAM_FOOD = new FoodProperties.Builder()
            .nutrition(5)
            .saturationModifier(1.2F)
            .effect(new MobEffectInstance(MobEffects.SLOW_FALLING, 240), 1.0F)
            .effect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 160), 1.0F)
            .build();

    /** 幸运饼干：营养 3 / 0.6 / 幸运 I 600 刻 100% + 再生 I 100 刻 25%。 */
    public static final FoodProperties FORTUNE_COOKIE_FOOD = new FoodProperties.Builder()
            .nutrition(3)
            .saturationModifier(0.6F)
            .effect(new MobEffectInstance(MobEffects.LUCK, 600), 1.0F)
            .effect(new MobEffectInstance(MobEffects.REGENERATION, 100), 0.25F)
            .build();

    /** 香辣蛋白条：营养 4 / 0.6 / 力量 I 100 刻 100% + 速度 I 300 刻 100%。 */
    public static final FoodProperties SPICY_PROTEIN_STRIP_FOOD = new FoodProperties.Builder()
            .nutrition(4)
            .saturationModifier(0.6F)
            .effect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 100), 1.0F)
            .effect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 300), 1.0F)
            .build();

    /** 蜂蜜蛋糕：营养 8 / 1.2 / 再生 I 60 刻 100%。 */
    public static final FoodProperties HONEY_CAKE_FOOD = new FoodProperties.Builder()
            .nutrition(8)
            .saturationModifier(1.2F)
            .effect(new MobEffectInstance(MobEffects.REGENERATION, 60), 1.0F)
            .build();

    // ── 基础食物 4（main.formulations）──────────────────────────────────

    /** 压缩营养棒（{@code ration_bar}）—— 堆叠 32、无效果。 */
    public static final DeferredItem<Item> RATION_BAR =
            ITEMS.register("ration_bar", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(32).food(RATION_BAR_FOOD)));

    /** 蜜渍浆果罐头（{@code berry_can}）—— 再生 I 0:05。 */
    public static final DeferredItem<Item> BERRY_CAN =
            ITEMS.register("berry_can", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(BERRY_CAN_FOOD)));

    /** 咖啡因能量胶（{@code energy_gel}）—— 急迫 I 0:30。 */
    public static final DeferredItem<Item> ENERGY_GEL =
            ITEMS.register("energy_gel", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(ENERGY_GEL_FOOD)));

    /** 植物蛋白排（{@code plant_protein_steak}）—— 伤害吸收 I 0:05。 */
    public static final DeferredItem<Item> PLANT_PROTEIN_STEAK =
            ITEMS.register("plant_protein_steak", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(PLANT_PROTEIN_STEAK_FOOD)));

    // ── 趣味食物 6（main.flavor）────────────────────────────────────────

    /** 跳跳糖（{@code popping_candy}）—— 跳跃提升 II 0:08、fast（16 刻）。 */
    public static final DeferredItem<Item> POPPING_CANDY =
            ITEMS.register("popping_candy", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(POPPING_CANDY_FOOD)));

    /** 气泡水（{@code sparkling_water}）—— 跳跃提升 I 0:10 + 速度 I 0:10。 */
    public static final DeferredItem<Item> SPARKLING_WATER =
            ITEMS.register("sparkling_water", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(SPARKLING_WATER_FOOD)));

    /** 冰淇淋（{@code ice_cream}）—— 缓降 I 0:12 + 抗火 I 0:08。 */
    public static final DeferredItem<Item> ICE_CREAM =
            ITEMS.register("ice_cream", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(ICE_CREAM_FOOD)));

    /** 幸运饼干（{@code fortune_cookie}）—— 幸运 I 0:30 + 再生 I 0:05（25%）。 */
    public static final DeferredItem<Item> FORTUNE_COOKIE =
            ITEMS.register("fortune_cookie", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(FORTUNE_COOKIE_FOOD)));

    /** 香辣蛋白条（{@code spicy_protein_strip}）—— 力量 I 0:05 + 速度 I 0:15。 */
    public static final DeferredItem<Item> SPICY_PROTEIN_STRIP =
            ITEMS.register("spicy_protein_strip", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(SPICY_PROTEIN_STRIP_FOOD)));

    /** 蜂蜜蛋糕（{@code honey_cake}）—— 再生 I 0:03。 */
    public static final DeferredItem<Item> HONEY_CAKE =
            ITEMS.register("honey_cake", () -> new FoodTooltipItem(
                    new Item.Properties().stacksTo(16).food(HONEY_CAKE_FOOD)));

    // ── 列表（创造栏 / 自测）───────────────────────────────────────────

    /** 基础食物 4 件（{@code main.formulations}）：压缩营养棒 → 蜜渍浆果罐头 → 咖啡因能量胶 → 植物蛋白排。 */
    public static final List<DeferredItem<?>> BASE_FOODS =
            List.of(RATION_BAR, BERRY_CAN, ENERGY_GEL, PLANT_PROTEIN_STEAK);

    /** 趣味食物 6 件（{@code main.flavor}）：跳跳糖 → 气泡水 → 冰淇淋 → 幸运饼干 → 香辣蛋白条 → 蜂蜜蛋糕。 */
    public static final List<DeferredItem<?>> FLAVOR_FOODS =
            List.of(POPPING_CANDY, SPARKLING_WATER, ICE_CREAM, FORTUNE_COOKIE,
                    SPICY_PROTEIN_STRIP, HONEY_CAKE);

    /** 全部 10 件食物（基础 4 在前、趣味 6 在后，与创造栏两分区一致）。 */
    public static final List<DeferredItem<?>> ALL = List.of(
            RATION_BAR, BERRY_CAN, ENERGY_GEL, PLANT_PROTEIN_STEAK,
            POPPING_CANDY, SPARKLING_WATER, ICE_CREAM, FORTUNE_COOKIE,
            SPICY_PROTEIN_STRIP, HONEY_CAKE);

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次，必须在 {@code ModRecipes} 之前）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
