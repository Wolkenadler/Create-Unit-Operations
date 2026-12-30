/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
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
 * <b>前期生存 P1 注册（青铜锭 / 5 件青铜工具 / 淘洗盘）</b> —— 零研究零门禁。
 *
 * <p>青铜工具：铁级（可挖钻石 / 红石 / 铁）· 耐久 300 · 挖掘速度 7.0 · 附魔 16 · 攻击同铁；
 * 数值唯一出处 = {@link EarlyGameBalance}。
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
    /** 青铜剑。 */
    public static final DeferredItem<SwordItem> BRONZE_SWORD =
            ITEMS.registerItem("bronze_sword", p -> new SwordItem(BRONZE_TIER, p));
    /** 青铜镐。 */
    public static final DeferredItem<PickaxeItem> BRONZE_PICKAXE =
            ITEMS.registerItem("bronze_pickaxe", p -> new PickaxeItem(BRONZE_TIER, p));
    /** 青铜斧。 */
    public static final DeferredItem<AxeItem> BRONZE_AXE =
            ITEMS.registerItem("bronze_axe", p -> new AxeItem(BRONZE_TIER, p));
    /** 青铜锹。 */
    public static final DeferredItem<ShovelItem> BRONZE_SHOVEL =
            ITEMS.registerItem("bronze_shovel", p -> new ShovelItem(BRONZE_TIER, p));
    /** 青铜锄。 */
    public static final DeferredItem<HoeItem> BRONZE_HOE =
            ITEMS.registerItem("bronze_hoe", p -> new HoeItem(BRONZE_TIER, p));
    /** 淘洗盘（耐久 96 · 不可堆叠）。 */
    public static final DeferredItem<GoldPanItem> GOLD_PAN =
            ITEMS.registerItem("gold_pan", p -> new GoldPanItem(
                    p.stacksTo(1).durability(EarlyGameBalance.PAN_DURABILITY)));

    /** 全部 P1 物品（自测 / 创造栏）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(
            BRONZE_INGOT, BRONZE_SWORD, BRONZE_PICKAXE, BRONZE_AXE,
            BRONZE_SHOVEL, BRONZE_HOE, GOLD_PAN);

    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}
