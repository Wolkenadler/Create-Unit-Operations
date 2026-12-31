/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.block.Block;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * <b>前期生存 P1 注册（青铜锭 / 4 件青铜护甲 / 5 件青铜工具 / 淘洗盘）</b> —— 零研究零门禁。
 *
 * <p>青铜工具（R8 加码）：铁级（可挖钻石 / 红石 / 铁）· 耐久 700 · 挖掘速度 8.5 · 附魔 16 ·
 * 攻击加成 +4.0（成品：剑 8 / 斧 11 / 镐 6 / 锹 6.5 / 锄 3）；数值唯一出处 = {@link EarlyGameBalance}。
 * <p>🔴 2026-12-30 R2：五件工具补显式 {@code .attributes(...)}（原版主手属性行，
 * 伤害 / 攻速真正生效；不自拟 tooltip、不新增 lang 键）。
 * <p>青铜护甲（R2 新增 4 件；R8 加码）：防御 3/7/5/2（合计 17，高于铁 15、低于钻石 20）·
 * 基耐久 40（实算 440/640/600/520）· 韧性 1.0/件 · 附魔 16 · 无能力 / 无 tooltip / 不防火；
 * 数值出处 = {@link MetalGearBalance#BRONZE_ARMOR}，材质 = {@link MetalGearMaterials#BRONZE_ARMOR}。
 */
public final class ModEarlyGame {

    private ModEarlyGame() {
    }

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 青铜工具等级（铁级）。 */
    public static final Tier BRONZE_TIER = new Tier() {
        @Override
        public int getUses() {
            return EarlyGameBalance.BRONZE_USES;
        }

        @Override
        public float getSpeed() {
            return EarlyGameBalance.BRONZE_SPEED;
        }

        @Override
        public float getAttackDamageBonus() {
            return EarlyGameBalance.BRONZE_ATTACK_BONUS;
        }

        @Override
        public TagKey<Block> getIncorrectBlocksForDrops() {
            return BlockTags.INCORRECT_FOR_IRON_TOOL;
        }

        @Override
        public int getEnchantmentValue() {
            return EarlyGameBalance.BRONZE_ENCHANT;
        }

        @Override
        public Ingredient getRepairIngredient() {
            return Ingredient.of(ModEarlyGame.BRONZE_INGOT.get());
        }
    };

    /** 青铜锭。 */
    public static final DeferredItem<Item> BRONZE_INGOT =
            ITEMS.registerItem("bronze_ingot", Item::new);
    /** 青铜头盔（R8 青铜甲：防御 3，基耐久 40，无能力）。 */
    public static final DeferredItem<ArmorItem> BRONZE_HELMET =
            bronzeArmor("bronze_helmet", ArmorItem.Type.HELMET);
    /** 青铜胸甲（R8 青铜甲：防御 7，基耐久 40，无能力）。 */
    public static final DeferredItem<ArmorItem> BRONZE_CHESTPLATE =
            bronzeArmor("bronze_chestplate", ArmorItem.Type.CHESTPLATE);
    /** 青铜护腿（R8 青铜甲：防御 5，基耐久 40，无能力）。 */
    public static final DeferredItem<ArmorItem> BRONZE_LEGGINGS =
            bronzeArmor("bronze_leggings", ArmorItem.Type.LEGGINGS);
    /** 青铜靴子（R8 青铜甲：防御 2，基耐久 40，无能力）。 */
    public static final DeferredItem<ArmorItem> BRONZE_BOOTS =
            bronzeArmor("bronze_boots", ArmorItem.Type.BOOTS);
    /** 青铜剑。 */
    public static final DeferredItem<SwordItem> BRONZE_SWORD =
            ITEMS.registerItem("bronze_sword", p -> new SwordItem(BRONZE_TIER,
                    p.attributes(SwordItem.createAttributes(BRONZE_TIER, 3, -2.4F))));
    /** 青铜镐。 */
    public static final DeferredItem<PickaxeItem> BRONZE_PICKAXE =
            ITEMS.registerItem("bronze_pickaxe", p -> new PickaxeItem(BRONZE_TIER,
                    p.attributes(PickaxeItem.createAttributes(BRONZE_TIER, 1.0F, -2.8F))));
    /** 青铜斧。 */
    public static final DeferredItem<AxeItem> BRONZE_AXE =
            ITEMS.registerItem("bronze_axe", p -> new AxeItem(BRONZE_TIER,
                    p.attributes(AxeItem.createAttributes(BRONZE_TIER, 6.0F, -3.1F))));
    /** 青铜锹。 */
    public static final DeferredItem<ShovelItem> BRONZE_SHOVEL =
            ITEMS.registerItem("bronze_shovel", p -> new ShovelItem(BRONZE_TIER,
                    p.attributes(ShovelItem.createAttributes(BRONZE_TIER, 1.5F, -3.0F))));
    /** 青铜锄。 */
    public static final DeferredItem<HoeItem> BRONZE_HOE =
            ITEMS.registerItem("bronze_hoe", p -> new HoeItem(BRONZE_TIER,
                    p.attributes(HoeItem.createAttributes(BRONZE_TIER, -2.0F, -1.0F))));
    /** 淘洗盘（耐久 96 · 不可堆叠）。 */
    public static final DeferredItem<GoldPanItem> GOLD_PAN =
            ITEMS.registerItem("gold_pan", p -> new GoldPanItem(
                    p.stacksTo(1).durability(EarlyGameBalance.PAN_DURABILITY)));

    /** 全部 P1 物品（自测 / 创造栏）：锭 → 头盔/胸甲/护腿/靴子 → 剑/镐/斧/锹/锄 → 淘洗盘。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(
            BRONZE_INGOT,
            BRONZE_HELMET, BRONZE_CHESTPLATE, BRONZE_LEGGINGS, BRONZE_BOOTS,
            BRONZE_SWORD, BRONZE_PICKAXE, BRONZE_AXE, BRONZE_SHOVEL, BRONZE_HOE,
            GOLD_PAN);

    /**
     * 青铜护甲 4 件共用：材质 {@link MetalGearMaterials#BRONZE_ARMOR}，耐久基数取
     * {@link MetalGearBalance#BRONZE_ARMOR}（R8：40 ⇒ 440/640/600/520）。无能力行、不防火。
     */
    private static DeferredItem<ArmorItem> bronzeArmor(String name, ArmorItem.Type type) {
        return ITEMS.register(name, () -> new ArmorItem(
                MetalGearMaterials.BRONZE_ARMOR,
                type,
                new Item.Properties().durability(type.getDurability(
                        MetalGearBalance.BRONZE_ARMOR.durabilityBase()))));
    }

    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
