/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import java.util.Optional;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModItems;

import net.minecraft.core.Holder;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.EnchantedBookItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentInstance;

/**
 * <b>附魔书系统数值与抽卡逻辑（旧世界遗产，2026-12-31 定稿）</b> —— 纯常量 + 纯函数，
 * 不注册任何东西、不读写世界；Mixin / 物品 / 掉落事件都调这里，方便离线自测。
 *
 * <h2>① Create 动力合成 · 基础装订（唯一失败门）</h2>
 * 五条 {code bind_scroll_*} 配方固定写产物 {@code binding_book}，实际由
 * {@code MechanicalCrafterMixin} 在服务端按配方 id 抽卡：
 * <ul>
 *   <li>成功率（档 0..4）：<b>0.1% / 0.4% / 1.0% / 2.5% / 5.0%</b>
 *       （{@link #BINDING_CHANCES}）；</li>
 *   <li>成功 → {@code binding_book} + {@code binding_tier} 组件（0..4）；</li>
 *   <li>失败 → {@code minecraft:book}（普通书，不回收、不返料、无保底）。</li>
 * </ul>
 *
 * <h2>② 开封 · 100% 成书（无第二次失败）</h2>
 * <ul>
 *   <li>池选择：当前取向池 <b>85%</b>，其余两池各 <b>7.5%</b>（{@link #OWN_POOL_CHANCE} /
 *       {@link #OTHER_POOL_CHANCE}）；</li>
 *   <li>池内权重：通用条目 <b>3</b>、特殊条目 <b>1</b>（{@link #COMMON_WEIGHT} /
 *       {@link #SPECIAL_WEIGHT}）；</li>
 *   <li>等级：通用 I–III <b>60 / 30 / 10</b>；特殊 I–II 档（只有超压供弹）
 *       <b>80 / 20</b>；其余单级特殊 <b>100% I</b>；</li>
 *   <li>Boss 专属 6 条不在任何取向池里，只能由对应 Boss 掉成书。</li>
 * </ul>
 *
 * <p>池定义与本类公开常量一一对应，供自测直接断言：战斗 5 条（通用 2 + 特殊 3）、
 * 工具 4 条（2 + 2）、其他 3 条（2 + 1）；通用 6 条 = 弹道校准 / 定力 / 精工 / 富集 / 长航 / 磁吸。
 */
public final class BindingBalance {

    private BindingBalance() {
    }

    // ── ① 装订概率（0 = 基础；1..4 = 档 I..IV）──────────────────────────
    /** 五档成功率：0.1% / 0.4% / 1.0% / 2.5% / 5.0%。 */
    public static final double[] BINDING_CHANCES = {0.001D, 0.004D, 0.010D, 0.025D, 0.050D};

    /** 五条装订配方的路径（命名空间固定 {@code unit_operations}），下标 = 档位 0..4。 */
    public static final String[] BINDING_RECIPE_PATHS = {
            "bind_scroll_base",
            "bind_scroll_tier_1",
            "bind_scroll_tier_2",
            "bind_scroll_tier_3",
            "bind_scroll_tier_4"};

    // ── ② 取向 ─────────────────────────────────────────────────────────
    public static final String ORIENTATION_COMBAT = "combat";
    public static final String ORIENTATION_TOOLS = "tools";
    public static final String ORIENTATION_OTHER = "other";

    /** 三个取向（固定顺序；"其余两池"的 7.5% 顺序也按这张表）。 */
    public static final String[] ORIENTATIONS = {ORIENTATION_COMBAT, ORIENTATION_TOOLS, ORIENTATION_OTHER};

    /** 当前取向池被选中的概率；另两池各占剩余一半。 */
    public static final double OWN_POOL_CHANCE = 0.85D;
    /** 其余两池各自被选中的概率（0.15 / 2 = 0.075）。 */
    public static final double OTHER_POOL_CHANCE = 0.075D;

    /** 通用条目在池内的权重。 */
    public static final int COMMON_WEIGHT = 3;
    /** 特殊条目在池内的权重。 */
    public static final int SPECIAL_WEIGHT = 1;

    // ── 取向池（12 条入池；顺序 = 池内展示 / 抽取顺序）──────────────────
    /** 战斗池 · 通用（弹道校准、定力）。 */
    public static final String[] COMBAT_COMMON = {"ballistic_calibration", "steadfast"};
    /** 战斗池 · 特殊（震荡弹头、超压供弹、应急护盾）。 */
    public static final String[] COMBAT_SPECIAL = {"shock_warhead", "overpressure_feed", "emergency_shield"};
    /** 战斗池全表（通用在前、特殊在后）。 */
    public static final String[] COMBAT_POOL = {"ballistic_calibration", "steadfast",
            "shock_warhead", "overpressure_feed", "emergency_shield"};

    /** 工具池 · 通用（精工、富集）。 */
    public static final String[] TOOLS_COMMON = {"finecraft", "enrichment"};
    /** 工具池 · 特殊（顺纹伐木、热管理）。 */
    public static final String[] TOOLS_SPECIAL = {"grain_felling", "thermal_management"};
    /** 工具池全表。 */
    public static final String[] TOOLS_POOL = {"finecraft", "enrichment",
            "grain_felling", "thermal_management"};

    /** 其他池 · 通用（长航、磁吸）。 */
    public static final String[] OTHER_COMMON = {"long_flight", "magnet"};
    /** 其他池 · 特殊（自装填）。 */
    public static final String[] OTHER_SPECIAL = {"self_loading"};
    /** 其他池全表。 */
    public static final String[] OTHER_POOL = {"long_flight", "magnet", "self_loading"};

    /** 通用 6 条（也是 Boss 重复掉落通用池的 6 条；均 I–III）。 */
    public static final String[] COMMON_ENCHANTS = {
            "ballistic_calibration", "steadfast", "finecraft", "enrichment", "long_flight", "magnet"};

    /** 唯一 I–II 档的特殊附魔（80 / 20）；其余单级特殊 100% I。 */
    public static final String OVERPRESSURE_FEED = "overpressure_feed";

    /** 6 条通用附魔的等级权重（档 1/2/3 对应 60/30/10）。 */
    public static final int[] COMMON_LEVEL_WEIGHTS = {60, 30, 10};
    /** 超压供弹的等级权重（档 1/2 对应 80/20）。 */
    public static final int[] OVERPRESSURE_LEVEL_WEIGHTS = {80, 20};

    // ── ① 装订抽卡 ─────────────────────────────────────────────────────

    /**
     * 档位对应的成功率；越界返回 0（不抽中、不抛异常，防止脏组件 / 脏配方 id 炸服务端）。
     */
    public static double bindingChance(int tier) {
        if (tier < 0 || tier >= BINDING_CHANCES.length) {
            return 0.0D;
        }
        return BINDING_CHANCES[tier];
    }

    /**
     * 按配方 id 求档位：{@code unit_operations:bind_scroll_base} → 0，
     * {@code bind_scroll_tier_1..4} → 1..4；不是这五条 → {@code -1}。
     */
    public static int tierForRecipeId(ResourceLocation id) {
        if (id == null || !UnitOperations.MODID.equals(id.getNamespace())) {
            return -1;
        }
        for (int tier = 0; tier < BINDING_RECIPE_PATHS.length; tier++) {
            if (BINDING_RECIPE_PATHS[tier].equals(id.getPath())) {
                return tier;
            }
        }
        return -1;
    }

    /** 按 {@link RecipeHolder} 求档位；不是五条装订配方 → {@code -1}。 */
    public static int tierForRecipe(RecipeHolder<?> holder) {
        return holder == null ? -1 : tierForRecipeId(holder.id());
    }

    /** 对指定档位掷一次：{@code random.nextDouble() < bindingChance(tier)}。 */
    public static boolean rollBinding(int tier, RandomSource random) {
        return bindingChance(tier) > 0.0D && random.nextDouble() < bindingChance(tier);
    }

    /**
     * 服务端按配方 Holder 抽卡：成功返回本次命中的档位 0..4，失败或不是装订配方返回 {@code -1}。
     * （"成功/失败"与档位的唯一判定入口；Mixin 用 {@link #rollBindingResult} 直接取产物。）
     */
    public static int rollTier(RecipeHolder<?> holder, RandomSource random) {
        int tier = tierForRecipe(holder);
        if (tier < 0) {
            return -1;
        }
        return rollBinding(tier, random) ? tier : -1;
    }

    /** 一本带 {@code binding_tier} 组件的装订书（未取向）。 */
    public static ItemStack bindingBook(int tier) {
        ItemStack book = new ItemStack(ModItems.BINDING_BOOK.get());
        book.set(ModDataComponents.BINDING_TIER.get(), tier);
        return book;
    }

    /**
     * 一次装订的产物：成功 → 带档位组件的装订书；失败 → 普通书（{@code minecraft:book}，
     * 不写任何组件，不回收、不返料）。
     */
    public static ItemStack rollBindingResult(int tier, RandomSource random) {
        if (rollBinding(tier, random)) {
            return bindingBook(tier);
        }
        return new ItemStack(Items.BOOK);
    }

    // ── ② 开封抽卡 ─────────────────────────────────────────────────────

    /** 是否三个合法取向之一。 */
    public static boolean isKnownOrientation(String orientation) {
        if (orientation == null) {
            return false;
        }
        for (String o : ORIENTATIONS) {
            if (o.equals(orientation)) {
                return true;
            }
        }
        return false;
    }

    /** 某取向池的全表（通用在前、特殊在后）；未知取向 → {@code null}。 */
    public static String[] poolFor(String orientation) {
        if (ORIENTATION_COMBAT.equals(orientation)) {
            return COMBAT_POOL;
        }
        if (ORIENTATION_TOOLS.equals(orientation)) {
            return TOOLS_POOL;
        }
        if (ORIENTATION_OTHER.equals(orientation)) {
            return OTHER_POOL;
        }
        return null;
    }

    /** 某附魔在池内的权重：通用 3、特殊 1。未知附魔 → 0。 */
    public static int weightOf(String enchantPath) {
        if (enchantPath == null) {
            return 0;
        }
        if (isCommon(enchantPath)) {
            return COMMON_WEIGHT;
        }
        for (String[] specials : new String[][]{COMBAT_SPECIAL, TOOLS_SPECIAL, OTHER_SPECIAL}) {
            for (String special : specials) {
                if (special.equals(enchantPath)) {
                    return SPECIAL_WEIGHT;
                }
            }
        }
        return 0;
    }

    /** 是否通用 6 条之一。 */
    public static boolean isCommon(String enchantPath) {
        for (String common : COMMON_ENCHANTS) {
            if (common.equals(enchantPath)) {
                return true;
            }
        }
        return false;
    }

    /**
     * 先选池：当前取向 85%；其余两池按 {@link #ORIENTATIONS} 顺序各 7.5%
     * （random ∈ [0.85, 0.925) 取第一顺位，[0.925, 1) 取第二顺位）。
     */
    public static String selectPool(String orientation, RandomSource random) {
        if (!isKnownOrientation(orientation)) {
            return null;
        }
        double roll = random.nextDouble();
        if (roll < OWN_POOL_CHANCE) {
            return orientation;
        }
        String[] others = new String[2];
        int n = 0;
        for (String candidate : ORIENTATIONS) {
            if (!candidate.equals(orientation)) {
                others[n++] = candidate;
            }
        }
        return roll < OWN_POOL_CHANCE + OTHER_POOL_CHANCE ? others[0] : others[1];
    }

    /**
     * 先选池、再按池内权重（通用 3 / 特殊 1）抽 1 条附魔，返回附魔路径（不含命名空间）。
     * 未知取向 → {@code null}。
     */
    public static String rollEnchantment(String orientation, RandomSource random) {
        String pool = selectPool(orientation, random);
        if (pool == null) {
            return null;
        }
        String[] entries = poolFor(pool);
        int total = 0;
        for (String entry : entries) {
            total += weightOf(entry);
        }
        int roll = random.nextInt(total);
        for (String entry : entries) {
            roll -= weightOf(entry);
            if (roll < 0) {
                return entry;
            }
        }
        return entries[entries.length - 1];
    }

    /**
     * 抽等级：通用 I–III = 60% / 30% / 10%；超压供弹 I–II = 80% / 20%；
     * 其余特殊一律 I（100%）。
     */
    public static int rollLevel(String enchantPath, RandomSource random) {
        if (isCommon(enchantPath)) {
            int roll = random.nextInt(100);
            if (roll < COMMON_LEVEL_WEIGHTS[0]) {
                return 1;
            }
            return roll < COMMON_LEVEL_WEIGHTS[0] + COMMON_LEVEL_WEIGHTS[1] ? 2 : 3;
        }
        if (OVERPRESSURE_FEED.equals(enchantPath)) {
            return random.nextInt(100) < OVERPRESSURE_LEVEL_WEIGHTS[0] ? 1 : 2;
        }
        return 1;
    }

    /** 本模组附魔 id：{@code unit_operations:<path>}。 */
    public static ResourceLocation enchantmentId(String enchantPath) {
        return ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, enchantPath);
    }

    /**
     * 用原版附魔书承载一条自定义附魔：{@code minecraft:enchanted_book} +
     * {@code stored_enchantments}。附魔数据未加载 / 不存在时返回 {@link ItemStack#EMPTY}
     * （调用方据此决定不消耗）。
     */
    public static ItemStack enchantedBook(String enchantPath, int level,
                                          HolderLookup.Provider registries) {
        if (enchantPath == null || registries == null) {
            return ItemStack.EMPTY;
        }
        ResourceKey<Enchantment> key = ResourceKey.create(Registries.ENCHANTMENT, enchantmentId(enchantPath));
        Optional<Holder.Reference<Enchantment>> holder =
                registries.lookupOrThrow(Registries.ENCHANTMENT).get(key);
        if (holder.isEmpty()) {
            return ItemStack.EMPTY;
        }
        return EnchantedBookItem.createForEnchantment(new EnchantmentInstance(holder.get(), level));
    }

    /**
     * 开封一次（100% 成书）：按取向选池 → 抽附魔 → 抽等级 → 原版附魔书。
     * 未知取向或附魔注册表缺失时返回 {@link ItemStack#EMPTY}。
     */
    public static ItemStack openedBook(String orientation, HolderLookup.Provider registries,
                                       RandomSource random) {
        String path = rollEnchantment(orientation, random);
        if (path == null) {
            return ItemStack.EMPTY;
        }
        int level = rollLevel(path, random);
        return enchantedBook(path, level, registries);
    }
}
