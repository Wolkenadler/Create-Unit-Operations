/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.SwordItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>六档金属装备 R2 实装（R7 / R8 数值加码）：2 个新锭 + 5 档 × 9 件装备 = 47 个新物品</b>
 * （青铜 4 甲在 {@link ModEarlyGame}；合计 51 个新物品）。
 *
 * <h2>清单（id 与 R2 方案 §4.3 逐字一致）</h2>
 * <ul>
 *   <li>新锭：{@code steel_ingot} / {@code stainless_steel_ingot}；</li>
 *   <li>钢 / 不锈钢 / 钛 / 镍基高温合金 / 特种钢 各 9 件：
 *       {@code <p>_helmet / _chestplate / _leggings / _boots / _sword / _pickaxe / _axe / _shovel / _hoe}。</li>
 * </ul>
 * <p>🔴 全部物品<b>不防火</b>（不加 {@code fireResistant()}）—— 下界合金 / 基岩合金的独有待遇不下放。
 * <p>🔴 全部工具都经 {@link MetalGearToolAttributes} 显式挂主手属性（1.21.1 原版
 * {@code new XxxItem(Tier, Properties)} 不自带攻击力 / 攻速）。
 * <p>🔴 特种钢五件用 {@link SpecialSteelSwordItem} 等薄子类逐件覆写耐久；其余四档五件共用
 * {@code Tier#getUses()}。
 * <p>数值唯一出处 = {@link MetalGearBalance}；材质 / Tier 在 {@link MetalGearMaterials}。
 * <p>🔸 2026-12-31 R7 数值加码：护甲防御 / 耐久 / 韧性 / 击退 / 附魔与工具耐久 / 速度 / 攻击加成
 * 统一上调，各字段 Javadoc 已按新值同步；基岩合金、套装能力、挖掘等级、修复材料均不变。
 * <p>🔸 2026-12-31 R8 第二次数值加码：按用户批准的最新修正版再上调护甲防御 / 基耐久 / 韧性 / 击退 /
 * 附魔与工具耐久 / 速度 / 攻击加成，各字段 Javadoc 已按 R8 新值同步（青铜甲合计 17 仍低于钻石；
 * 基岩合金、套装能力、挖掘等级、修复材料均不变）。
 */
public final class ModMetalGear {

    private ModMetalGear() {
    }

    /** 金属装备物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 钛甲全套能力提示 lang 键（四件钛甲共用，每件一行）。 */
    public static final String TITANIUM_FULL_SET_TOOLTIP_KEY =
            "tooltip.unit_operations.titanium.full_set";
    /** 镍基高温合金甲全套能力提示 lang 键（四件共用，每件一行）。 */
    public static final String NICKEL_SUPERALLOY_FULL_SET_TOOLTIP_KEY =
            "tooltip.unit_operations.nickel_superalloy.full_set";

    // ══════════════════════════════════════════════════════════════════
    //  新锭（2）
    // ══════════════════════════════════════════════════════════════════
    /** 钢锭（P2 熔铸炉）。 */
    public static final DeferredItem<Item> STEEL_INGOT =
            ITEMS.registerItem("steel_ingot", Item::new);
    /** 不锈钢锭（P2 晚 熔铸炉）。 */
    public static final DeferredItem<Item> STAINLESS_STEEL_INGOT =
            ITEMS.registerItem("stainless_steel_ingot", Item::new);

    // ══════════════════════════════════════════════════════════════════
    //  钢（9）：甲 4 + 工具 5
    // ══════════════════════════════════════════════════════════════════
    /** 钢头盔（防御 5，基耐久 64，无能力）。 */
    public static final DeferredItem<ArmorItem> STEEL_HELMET =
            armor("steel_helmet", ArmorItem.Type.HELMET,
                    MetalGearMaterials.STEEL_ARMOR, MetalGearBalance.STEEL_ARMOR);
    /** 钢胸甲（防御 9，基耐久 64，无能力）。 */
    public static final DeferredItem<ArmorItem> STEEL_CHESTPLATE =
            armor("steel_chestplate", ArmorItem.Type.CHESTPLATE,
                    MetalGearMaterials.STEEL_ARMOR, MetalGearBalance.STEEL_ARMOR);
    /** 钢护腿（防御 7，基耐久 64，无能力）。 */
    public static final DeferredItem<ArmorItem> STEEL_LEGGINGS =
            armor("steel_leggings", ArmorItem.Type.LEGGINGS,
                    MetalGearMaterials.STEEL_ARMOR, MetalGearBalance.STEEL_ARMOR);
    /** 钢靴子（防御 4，基耐久 64，无能力）。 */
    public static final DeferredItem<ArmorItem> STEEL_BOOTS =
            armor("steel_boots", ArmorItem.Type.BOOTS,
                    MetalGearMaterials.STEEL_ARMOR, MetalGearBalance.STEEL_ARMOR);
    /** 钢剑（12.0 伤害 / 1.6 攻速，耐久 2200）。 */
    public static final DeferredItem<SwordItem> STEEL_SWORD =
            ITEMS.register("steel_sword", () -> new SwordItem(MetalGearMaterials.STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.steelSword())));
    /** 钢镐（10.0 伤害 / 1.2 攻速，耐久 2200，钻石级挖掘）。 */
    public static final DeferredItem<PickaxeItem> STEEL_PICKAXE =
            ITEMS.register("steel_pickaxe", () -> new PickaxeItem(MetalGearMaterials.STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.steelPickaxe())));
    /** 钢斧（14.0 伤害 / 1.0 攻速，耐久 2200）。 */
    public static final DeferredItem<AxeItem> STEEL_AXE =
            ITEMS.register("steel_axe", () -> new AxeItem(MetalGearMaterials.STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.steelAxe())));
    /** 钢锹（10.5 伤害 / 1.0 攻速，耐久 2200）。 */
    public static final DeferredItem<ShovelItem> STEEL_SHOVEL =
            ITEMS.register("steel_shovel", () -> new ShovelItem(MetalGearMaterials.STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.steelShovel())));
    /** 钢锄（6.0 伤害 / 4.0 攻速，耐久 2200）。 */
    public static final DeferredItem<HoeItem> STEEL_HOE =
            ITEMS.register("steel_hoe", () -> new HoeItem(MetalGearMaterials.STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.steelHoe())));

    // ══════════════════════════════════════════════════════════════════
    //  不锈钢（9）：甲 4 + 工具 5
    // ══════════════════════════════════════════════════════════════════
    /** 不锈钢头盔（防御 5，基耐久 88，无能力）。 */
    public static final DeferredItem<ArmorItem> STAINLESS_STEEL_HELMET =
            armor("stainless_steel_helmet", ArmorItem.Type.HELMET,
                    MetalGearMaterials.STAINLESS_STEEL_ARMOR, MetalGearBalance.STAINLESS_STEEL_ARMOR);
    /** 不锈钢胸甲（防御 11，基耐久 88，无能力）。 */
    public static final DeferredItem<ArmorItem> STAINLESS_STEEL_CHESTPLATE =
            armor("stainless_steel_chestplate", ArmorItem.Type.CHESTPLATE,
                    MetalGearMaterials.STAINLESS_STEEL_ARMOR, MetalGearBalance.STAINLESS_STEEL_ARMOR);
    /** 不锈钢护腿（防御 8，基耐久 88，无能力）。 */
    public static final DeferredItem<ArmorItem> STAINLESS_STEEL_LEGGINGS =
            armor("stainless_steel_leggings", ArmorItem.Type.LEGGINGS,
                    MetalGearMaterials.STAINLESS_STEEL_ARMOR, MetalGearBalance.STAINLESS_STEEL_ARMOR);
    /** 不锈钢靴子（防御 5，基耐久 88，无能力）。 */
    public static final DeferredItem<ArmorItem> STAINLESS_STEEL_BOOTS =
            armor("stainless_steel_boots", ArmorItem.Type.BOOTS,
                    MetalGearMaterials.STAINLESS_STEEL_ARMOR, MetalGearBalance.STAINLESS_STEEL_ARMOR);
    /** 不锈钢剑（16.0 伤害 / 1.6 攻速，耐久 3600）。 */
    public static final DeferredItem<SwordItem> STAINLESS_STEEL_SWORD =
            ITEMS.register("stainless_steel_sword", () -> new SwordItem(
                    MetalGearMaterials.STAINLESS_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.stainlessSteelSword())));
    /** 不锈钢镐（14.0 伤害 / 1.2 攻速，耐久 3600，钻石级挖掘）。 */
    public static final DeferredItem<PickaxeItem> STAINLESS_STEEL_PICKAXE =
            ITEMS.register("stainless_steel_pickaxe", () -> new PickaxeItem(
                    MetalGearMaterials.STAINLESS_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.stainlessSteelPickaxe())));
    /** 不锈钢斧（18.0 伤害 / 1.0 攻速，耐久 3600）。 */
    public static final DeferredItem<AxeItem> STAINLESS_STEEL_AXE =
            ITEMS.register("stainless_steel_axe", () -> new AxeItem(
                    MetalGearMaterials.STAINLESS_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.stainlessSteelAxe())));
    /** 不锈钢锹（14.5 伤害 / 1.0 攻速，耐久 3600）。 */
    public static final DeferredItem<ShovelItem> STAINLESS_STEEL_SHOVEL =
            ITEMS.register("stainless_steel_shovel", () -> new ShovelItem(
                    MetalGearMaterials.STAINLESS_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.stainlessSteelShovel())));
    /** 不锈钢锄（10.0 伤害 / 4.0 攻速，耐久 3600）。 */
    public static final DeferredItem<HoeItem> STAINLESS_STEEL_HOE =
            ITEMS.register("stainless_steel_hoe", () -> new HoeItem(
                    MetalGearMaterials.STAINLESS_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.stainlessSteelHoe())));

    // ══════════════════════════════════════════════════════════════════
    //  钛（9）：甲 4（每件带全套能力行）+ 工具 5
    // ══════════════════════════════════════════════════════════════════
    /** 钛头盔（防御 6，基耐久 80，全套移速 +8%）。 */
    public static final DeferredItem<MetalGearArmorItem> TITANIUM_HELMET =
            abilityArmor("titanium_helmet", ArmorItem.Type.HELMET,
                    MetalGearMaterials.TITANIUM_ARMOR, MetalGearBalance.TITANIUM_ARMOR,
                    TITANIUM_FULL_SET_TOOLTIP_KEY);
    /** 钛胸甲（防御 11，基耐久 80，全套移速 +8%）。 */
    public static final DeferredItem<MetalGearArmorItem> TITANIUM_CHESTPLATE =
            abilityArmor("titanium_chestplate", ArmorItem.Type.CHESTPLATE,
                    MetalGearMaterials.TITANIUM_ARMOR, MetalGearBalance.TITANIUM_ARMOR,
                    TITANIUM_FULL_SET_TOOLTIP_KEY);
    /** 钛护腿（防御 9，基耐久 80，全套移速 +8%）。 */
    public static final DeferredItem<MetalGearArmorItem> TITANIUM_LEGGINGS =
            abilityArmor("titanium_leggings", ArmorItem.Type.LEGGINGS,
                    MetalGearMaterials.TITANIUM_ARMOR, MetalGearBalance.TITANIUM_ARMOR,
                    TITANIUM_FULL_SET_TOOLTIP_KEY);
    /** 钛靴子（防御 6，基耐久 80，全套移速 +8%）。 */
    public static final DeferredItem<MetalGearArmorItem> TITANIUM_BOOTS =
            abilityArmor("titanium_boots", ArmorItem.Type.BOOTS,
                    MetalGearMaterials.TITANIUM_ARMOR, MetalGearBalance.TITANIUM_ARMOR,
                    TITANIUM_FULL_SET_TOOLTIP_KEY);
    /** 钛剑（20.0 伤害 / 1.6 攻速，耐久 3000）。 */
    public static final DeferredItem<SwordItem> TITANIUM_SWORD =
            ITEMS.register("titanium_sword", () -> new SwordItem(MetalGearMaterials.TITANIUM_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.titaniumSword())));
    /** 钛镐（18.0 伤害 / 1.2 攻速，耐久 3000，钻石级挖掘）。 */
    public static final DeferredItem<PickaxeItem> TITANIUM_PICKAXE =
            ITEMS.register("titanium_pickaxe", () -> new PickaxeItem(MetalGearMaterials.TITANIUM_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.titaniumPickaxe())));
    /** 钛斧（22.0 伤害 / 1.0 攻速，耐久 3000）。 */
    public static final DeferredItem<AxeItem> TITANIUM_AXE =
            ITEMS.register("titanium_axe", () -> new AxeItem(MetalGearMaterials.TITANIUM_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.titaniumAxe())));
    /** 钛锹（18.5 伤害 / 1.0 攻速，耐久 3000）。 */
    public static final DeferredItem<ShovelItem> TITANIUM_SHOVEL =
            ITEMS.register("titanium_shovel", () -> new ShovelItem(MetalGearMaterials.TITANIUM_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.titaniumShovel())));
    /** 钛锄（14.0 伤害 / 4.0 攻速，耐久 3000）。 */
    public static final DeferredItem<HoeItem> TITANIUM_HOE =
            ITEMS.register("titanium_hoe", () -> new HoeItem(MetalGearMaterials.TITANIUM_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.titaniumHoe())));

    // ══════════════════════════════════════════════════════════════════
    //  镍基高温合金（9）：甲 4（每件带全套能力行）+ 工具 5
    // ══════════════════════════════════════════════════════════════════
    /** 镍基高温合金头盔（防御 7，基耐久 120，全套火焰/岩浆伤害 ×0.5）。 */
    public static final DeferredItem<MetalGearArmorItem> NICKEL_SUPERALLOY_HELMET =
            abilityArmor("nickel_superalloy_helmet", ArmorItem.Type.HELMET,
                    MetalGearMaterials.NICKEL_SUPERALLOY_ARMOR, MetalGearBalance.NICKEL_SUPERALLOY_ARMOR,
                    NICKEL_SUPERALLOY_FULL_SET_TOOLTIP_KEY);
    /** 镍基高温合金胸甲（防御 13，基耐久 120，全套火焰/岩浆伤害 ×0.5）。 */
    public static final DeferredItem<MetalGearArmorItem> NICKEL_SUPERALLOY_CHESTPLATE =
            abilityArmor("nickel_superalloy_chestplate", ArmorItem.Type.CHESTPLATE,
                    MetalGearMaterials.NICKEL_SUPERALLOY_ARMOR, MetalGearBalance.NICKEL_SUPERALLOY_ARMOR,
                    NICKEL_SUPERALLOY_FULL_SET_TOOLTIP_KEY);
    /** 镍基高温合金护腿（防御 10，基耐久 120，全套火焰/岩浆伤害 ×0.5）。 */
    public static final DeferredItem<MetalGearArmorItem> NICKEL_SUPERALLOY_LEGGINGS =
            abilityArmor("nickel_superalloy_leggings", ArmorItem.Type.LEGGINGS,
                    MetalGearMaterials.NICKEL_SUPERALLOY_ARMOR, MetalGearBalance.NICKEL_SUPERALLOY_ARMOR,
                    NICKEL_SUPERALLOY_FULL_SET_TOOLTIP_KEY);
    /** 镍基高温合金靴子（防御 6，基耐久 120，全套火焰/岩浆伤害 ×0.5）。 */
    public static final DeferredItem<MetalGearArmorItem> NICKEL_SUPERALLOY_BOOTS =
            abilityArmor("nickel_superalloy_boots", ArmorItem.Type.BOOTS,
                    MetalGearMaterials.NICKEL_SUPERALLOY_ARMOR, MetalGearBalance.NICKEL_SUPERALLOY_ARMOR,
                    NICKEL_SUPERALLOY_FULL_SET_TOOLTIP_KEY);
    /** 高温合金剑（25.0 伤害 / 1.6 攻速，耐久 5200）。 */
    public static final DeferredItem<SwordItem> NICKEL_SUPERALLOY_SWORD =
            ITEMS.register("nickel_superalloy_sword", () -> new SwordItem(
                    MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.nickelSuperalloySword())));
    /** 高温合金镐（23.0 伤害 / 1.2 攻速，耐久 5200，下界合金级挖掘）。 */
    public static final DeferredItem<PickaxeItem> NICKEL_SUPERALLOY_PICKAXE =
            ITEMS.register("nickel_superalloy_pickaxe", () -> new PickaxeItem(
                    MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.nickelSuperalloyPickaxe())));
    /** 高温合金斧（27.0 伤害 / 1.0 攻速，耐久 5200）。 */
    public static final DeferredItem<AxeItem> NICKEL_SUPERALLOY_AXE =
            ITEMS.register("nickel_superalloy_axe", () -> new AxeItem(
                    MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.nickelSuperalloyAxe())));
    /** 高温合金锹（23.5 伤害 / 1.0 攻速，耐久 5200）。 */
    public static final DeferredItem<ShovelItem> NICKEL_SUPERALLOY_SHOVEL =
            ITEMS.register("nickel_superalloy_shovel", () -> new ShovelItem(
                    MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.nickelSuperalloyShovel())));
    /** 高温合金锄（18.0 伤害 / 4.0 攻速，耐久 5200）。 */
    public static final DeferredItem<HoeItem> NICKEL_SUPERALLOY_HOE =
            ITEMS.register("nickel_superalloy_hoe", () -> new HoeItem(
                    MetalGearMaterials.NICKEL_SUPERALLOY_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.nickelSuperalloyHoe())));

    // ══════════════════════════════════════════════════════════════════
    //  特种钢（9）：甲 4 + 工具 5（逐件耐久，无能力、不防火）
    // ══════════════════════════════════════════════════════════════════
    /** 特种钢头盔（防御 8，基耐久 160，无能力）。 */
    public static final DeferredItem<ArmorItem> SPECIAL_STEEL_HELMET =
            armor("special_steel_helmet", ArmorItem.Type.HELMET,
                    MetalGearMaterials.SPECIAL_STEEL_ARMOR, MetalGearBalance.SPECIAL_STEEL_ARMOR);
    /** 特种钢胸甲（防御 14，基耐久 160，无能力）。 */
    public static final DeferredItem<ArmorItem> SPECIAL_STEEL_CHESTPLATE =
            armor("special_steel_chestplate", ArmorItem.Type.CHESTPLATE,
                    MetalGearMaterials.SPECIAL_STEEL_ARMOR, MetalGearBalance.SPECIAL_STEEL_ARMOR);
    /** 特种钢护腿（防御 11，基耐久 160，无能力）。 */
    public static final DeferredItem<ArmorItem> SPECIAL_STEEL_LEGGINGS =
            armor("special_steel_leggings", ArmorItem.Type.LEGGINGS,
                    MetalGearMaterials.SPECIAL_STEEL_ARMOR, MetalGearBalance.SPECIAL_STEEL_ARMOR);
    /** 特种钢靴子（防御 7，基耐久 160，无能力）。 */
    public static final DeferredItem<ArmorItem> SPECIAL_STEEL_BOOTS =
            armor("special_steel_boots", ArmorItem.Type.BOOTS,
                    MetalGearMaterials.SPECIAL_STEEL_ARMOR, MetalGearBalance.SPECIAL_STEEL_ARMOR);
    /** 特种钢剑（32.0 伤害 / 1.6 攻速，逐件耐久 7600）。 */
    public static final DeferredItem<SpecialSteelSwordItem> SPECIAL_STEEL_SWORD =
            ITEMS.register("special_steel_sword", () -> new SpecialSteelSwordItem(
                    MetalGearMaterials.SPECIAL_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.specialSteelSword())));
    /** 特种钢镐（30.0 伤害 / 1.2 攻速，逐件耐久 9000，下界合金级挖掘）。 */
    public static final DeferredItem<SpecialSteelPickaxeItem> SPECIAL_STEEL_PICKAXE =
            ITEMS.register("special_steel_pickaxe", () -> new SpecialSteelPickaxeItem(
                    MetalGearMaterials.SPECIAL_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.specialSteelPickaxe())));
    /** 特种钢斧（34.0 伤害 / 1.0 攻速，逐件耐久 8200）。 */
    public static final DeferredItem<SpecialSteelAxeItem> SPECIAL_STEEL_AXE =
            ITEMS.register("special_steel_axe", () -> new SpecialSteelAxeItem(
                    MetalGearMaterials.SPECIAL_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.specialSteelAxe())));
    /** 特种钢锹（30.5 伤害 / 1.0 攻速，逐件耐久 8200）。 */
    public static final DeferredItem<SpecialSteelShovelItem> SPECIAL_STEEL_SHOVEL =
            ITEMS.register("special_steel_shovel", () -> new SpecialSteelShovelItem(
                    MetalGearMaterials.SPECIAL_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.specialSteelShovel())));
    /** 特种钢锄（24.5 伤害 / 4.0 攻速，逐件耐久 6200）。 */
    public static final DeferredItem<SpecialSteelHoeItem> SPECIAL_STEEL_HOE =
            ITEMS.register("special_steel_hoe", () -> new SpecialSteelHoeItem(
                    MetalGearMaterials.SPECIAL_STEEL_TIER,
                    new Item.Properties().attributes(MetalGearToolAttributes.specialSteelHoe())));

    // ══════════════════════════════════════════════════════════════════
    //  按档列表（创造栏 / 自测用；顺序 = 锭 → 头盔/胸甲/护腿/靴子 → 剑/镐/斧/锹/锄）
    // ══════════════════════════════════════════════════════════════════
    /** 钢：钢锭 → 4 甲 → 5 工具（10 件）。 */
    public static final List<DeferredItem<?>> STEEL_ITEMS = List.of(
            STEEL_INGOT,
            STEEL_HELMET, STEEL_CHESTPLATE, STEEL_LEGGINGS, STEEL_BOOTS,
            STEEL_SWORD, STEEL_PICKAXE, STEEL_AXE, STEEL_SHOVEL, STEEL_HOE);

    /** 不锈钢：不锈钢锭 → 4 甲 → 5 工具（10 件）。 */
    public static final List<DeferredItem<?>> STAINLESS_STEEL_ITEMS = List.of(
            STAINLESS_STEEL_INGOT,
            STAINLESS_STEEL_HELMET, STAINLESS_STEEL_CHESTPLATE, STAINLESS_STEEL_LEGGINGS, STAINLESS_STEEL_BOOTS,
            STAINLESS_STEEL_SWORD, STAINLESS_STEEL_PICKAXE, STAINLESS_STEEL_AXE, STAINLESS_STEEL_SHOVEL,
            STAINLESS_STEEL_HOE);

    /** 钛：4 甲 → 5 工具（9 件；钛锭为既有物品，不在本表）。 */
    public static final List<DeferredItem<?>> TITANIUM_ITEMS = List.of(
            TITANIUM_HELMET, TITANIUM_CHESTPLATE, TITANIUM_LEGGINGS, TITANIUM_BOOTS,
            TITANIUM_SWORD, TITANIUM_PICKAXE, TITANIUM_AXE, TITANIUM_SHOVEL, TITANIUM_HOE);

    /** 镍基高温合金：4 甲 → 5 工具（9 件；高温合金锭为既有物品，不在本表）。 */
    public static final List<DeferredItem<?>> NICKEL_SUPERALLOY_ITEMS = List.of(
            NICKEL_SUPERALLOY_HELMET, NICKEL_SUPERALLOY_CHESTPLATE,
            NICKEL_SUPERALLOY_LEGGINGS, NICKEL_SUPERALLOY_BOOTS,
            NICKEL_SUPERALLOY_SWORD, NICKEL_SUPERALLOY_PICKAXE, NICKEL_SUPERALLOY_AXE,
            NICKEL_SUPERALLOY_SHOVEL, NICKEL_SUPERALLOY_HOE);

    /** 特种钢：4 甲 → 5 工具（9 件；特种钢锭为既有物品，不在本表）。 */
    public static final List<DeferredItem<?>> SPECIAL_STEEL_ITEMS = List.of(
            SPECIAL_STEEL_HELMET, SPECIAL_STEEL_CHESTPLATE, SPECIAL_STEEL_LEGGINGS, SPECIAL_STEEL_BOOTS,
            SPECIAL_STEEL_SWORD, SPECIAL_STEEL_PICKAXE, SPECIAL_STEEL_AXE, SPECIAL_STEEL_SHOVEL, SPECIAL_STEEL_HOE);

    /** 本类注册的全部 47 件物品（2 新锭 + 45 装备）；青铜 4 甲不在此表（见 {@link ModEarlyGame#ALL_ITEMS}）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = seq(
            STEEL_ITEMS, STAINLESS_STEEL_ITEMS, TITANIUM_ITEMS, NICKEL_SUPERALLOY_ITEMS, SPECIAL_STEEL_ITEMS);

    // ══════════════════════════════════════════════════════════════════
    //  注册帮手
    // ══════════════════════════════════════════════════════════════════

    /** 无能力行的护甲：原版 {@link ArmorItem}；耐久 = 基数 × 部位系数。 */
    private static DeferredItem<ArmorItem> armor(String name, ArmorItem.Type type,
                                                  DeferredHolder<ArmorMaterial, ArmorMaterial> material,
                                                  MetalGearBalance.ArmorSpec spec) {
        return ITEMS.register(name, () -> new ArmorItem(material, type,
                new Item.Properties().durability(type.getDurability(spec.durabilityBase()))));
    }

    /**
     * 带全套能力提示行的护甲：{@link MetalGearArmorItem} 追加一行 lang 键（不用 {@code \n}）。
     * 只用于钛（全套移速）与镍基高温合金（全套火焰/岩浆减半）两档。
     */
    private static DeferredItem<MetalGearArmorItem> abilityArmor(String name, ArmorItem.Type type,
                                                                 DeferredHolder<ArmorMaterial, ArmorMaterial> material,
                                                                 MetalGearBalance.ArmorSpec spec,
                                                                 String fullSetTooltipKey) {
        return ITEMS.register(name, () -> new MetalGearArmorItem(material, type,
                new Item.Properties().durability(type.getDurability(spec.durabilityBase())),
                fullSetTooltipKey));
    }

    /** 拼接若干列表并保持顺序（{@link #ALL_ITEMS} 用）。 */
    @SafeVarargs
    private static List<DeferredItem<?>> seq(List<? extends DeferredItem<?>>... parts) {
        List<DeferredItem<?>> all = new ArrayList<>();
        for (List<? extends DeferredItem<?>> part : parts) {
            all.addAll(part);
        }
        return List.copyOf(all);
    }

    /** 挂到 mod 总线（由 {@link UnitOperations} 在 {@link ModEarlyGame} 附近调用）。 */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
