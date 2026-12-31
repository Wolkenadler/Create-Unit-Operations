/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.bootstrap.ModItems;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.ItemStack;

/**
 * <b>Boss 掉落表（附魔书方案 §7.3，纯函数）</b> —— 只涉及末影龙 / 凋零 / 坚守者三个 Boss，
 * 成书直接是原版 {@code minecraft:enchanted_book}（等级 I，不经过装订 / 取向 / 开封）。
 *
 * <h2>🔴 首杀（每名玩家每个 Boss 仅一次，由 {@link RelicBossFirstKills} 记账）</h2>
 * 必掉该 Boss <b>2 本专属随机 1 本（50/50）</b> + <b>残卷 ×2</b>。
 *
 * <h2>🔴 重复击杀（含无玩家击杀；不写首杀记录）</h2>
 * <ul>
 *   <li>主题成书 <b>15%</b>：触发后先 <b>70%</b> 进专属池（该 Boss 2 本专属各 50%），
 *       再 <b>30%</b> 进通用池（通用 6 条等权，各 1/6）；均 I 级；</li>
 *   <li>残卷：<b>1 张必掉</b> + <b>50%</b> 额外 1 张（平均 1.5 张）。</li>
 * </ul>
 *
 * <p>Boss 池：末影龙 → 矢量喷口 / 龙息附着；凋零 → 凋零汲取 / 凋零侵蚀；
 * 坚守者 → 幽匿静默 / 幽匿声波。通用 6 条 = {@link BindingBalance#COMMON_ENCHANTS}。
 * 普通装订池的 6 条特殊不进 Boss 池；Boss / 遗迹掉落不设研究门禁。
 */
public final class RelicDrops {

    private RelicDrops() {
    }

    public static final String BOSS_ENDER_DRAGON = "ender_dragon";
    public static final String BOSS_WITHER = "wither";
    public static final String BOSS_WARDEN = "warden";
    /** 三个 Boss 的内部 key（顺序固定；对应实体 id {@code minecraft:<key>}）。 */
    public static final String[] BOSS_KEYS = {BOSS_ENDER_DRAGON, BOSS_WITHER, BOSS_WARDEN};

    /** 末影龙专属 2 本（各 50%）。 */
    public static final String[] ENDER_DRAGON_EXCLUSIVES = {"vector_thruster", "dragon_breath_imbue"};
    /** 凋零专属 2 本（各 50%）。 */
    public static final String[] WITHER_EXCLUSIVES = {"wither_siphon", "withering_touch"};
    /** 坚守者专属 2 本（各 50%）。 */
    public static final String[] WARDEN_EXCLUSIVES = {"sculk_silence", "sculk_sonic"};

    /** 重复击杀掉主题成书的概率（15%）。 */
    public static final double THEME_BOOK_CHANCE = 0.15D;
    /** 主题池中专属池的权重（70%；其余 30% 为通用池）。 */
    public static final double EXCLUSIVE_POOL_CHANCE = 0.70D;
    /** 重复击杀额外再掉 1 张残卷的概率（50%；另有 1 张必掉）。 */
    public static final double EXTRA_SCROLL_CHANCE = 0.50D;
    /** 首杀必掉的残卷张数。 */
    public static final int FIRST_KILL_SCROLLS = 2;
    /** 重复击杀必掉的残卷张数。 */
    public static final int REPEAT_GUARANTEED_SCROLLS = 1;

    /**
     * 实体类型 → Boss 内部 key；只认 {@code minecraft:ender_dragon / wither / warden}，其他 → {@code null}。
     */
    public static String bossKey(EntityType<?> type) {
        if (type == null) {
            return null;
        }
        ResourceLocation id = BuiltInRegistries.ENTITY_TYPE.getKey(type);
        if (id == null || !"minecraft".equals(id.getNamespace())) {
            return null;
        }
        return switch (id.getPath()) {
            case "ender_dragon" -> BOSS_ENDER_DRAGON;
            case "wither" -> BOSS_WITHER;
            case "warden" -> BOSS_WARDEN;
            default -> null;
        };
    }

    /** 是否三个 Boss key 之一。 */
    public static boolean isBossKey(String bossKey) {
        for (String key : BOSS_KEYS) {
            if (key.equals(bossKey)) {
                return true;
            }
        }
        return false;
    }

    /** 该 Boss 的 2 本专属附魔路径；非法 key → {@code null}。 */
    public static String[] exclusivesFor(String bossKey) {
        if (bossKey == null) {
            return null;
        }
        return switch (bossKey) {
            case BOSS_ENDER_DRAGON -> ENDER_DRAGON_EXCLUSIVES;
            case BOSS_WITHER -> WITHER_EXCLUSIVES;
            case BOSS_WARDEN -> WARDEN_EXCLUSIVES;
            default -> null;
        };
    }

    /**
     * 首杀专属成书：该 Boss 的 2 本专属等概率（50/50），等级 I。
     */
    public static ItemStack rollFirstKillBook(String bossKey, HolderLookup.Provider registries,
                                             RandomSource random) {
        String[] exclusives = exclusivesFor(bossKey);
        if (exclusives == null) {
            return ItemStack.EMPTY;
        }
        return BindingBalance.enchantedBook(exclusives[random.nextInt(exclusives.length)], 1, registries);
    }

    /**
     * 已确定要掉主题书时的池内抽取：70% 专属池（该 Boss 2 本各 50%），
     * 30% 通用池（通用 6 条等权，各 1/6）；均 I 级。
     */
    public static ItemStack rollThemeBook(String bossKey, HolderLookup.Provider registries,
                                          RandomSource random) {
        String[] exclusives = exclusivesFor(bossKey);
        if (exclusives == null) {
            return ItemStack.EMPTY;
        }
        String path;
        if (random.nextDouble() < EXCLUSIVE_POOL_CHANCE) {
            path = exclusives[random.nextInt(exclusives.length)];
        } else {
            String[] common = BindingBalance.COMMON_ENCHANTS;
            path = common[random.nextInt(common.length)];
        }
        return BindingBalance.enchantedBook(path, 1, registries);
    }

    /**
     * 重复击杀的主题书判定：先掷 15%，命中再走 {@link #rollThemeBook}；未命中返回
     * {@link ItemStack#EMPTY}。
     */
    public static ItemStack rollRepeatThemeBook(String bossKey, HolderLookup.Provider registries,
                                                RandomSource random) {
        if (!isBossKey(bossKey)) {
            return ItemStack.EMPTY;
        }
        if (random.nextDouble() >= THEME_BOOK_CHANCE) {
            return ItemStack.EMPTY;
        }
        return rollThemeBook(bossKey, registries, random);
    }

    /**
     * 完整 Boss 掉落列表：
     * <ul>
     *   <li>{@code firstKill = true}：专属成书 ×1 + 残卷 ×2；</li>
     *   <li>{@code firstKill = false}：15% 主题成书（可能没有）+ 残卷 ×1 + 50% 额外残卷 ×1。</li>
     * </ul>
     * 随机抽取顺序固定为：成书相关判定 → 残卷额外判定；供确定性测试使用。
     */
    public static List<ItemStack> rollBossDrops(String bossKey, boolean firstKill,
                                                HolderLookup.Provider registries, RandomSource random) {
        List<ItemStack> drops = new ArrayList<>();
        if (!isBossKey(bossKey)) {
            return drops;
        }
        if (firstKill) {
            addIfPresent(drops, rollFirstKillBook(bossKey, registries, random));
            for (int i = 0; i < FIRST_KILL_SCROLLS; i++) {
                drops.add(new ItemStack(ModItems.RELIC_SCROLL.get()));
            }
            return drops;
        }
        addIfPresent(drops, rollRepeatThemeBook(bossKey, registries, random));
        for (int i = 0; i < REPEAT_GUARANTEED_SCROLLS; i++) {
            drops.add(new ItemStack(ModItems.RELIC_SCROLL.get()));
        }
        if (random.nextDouble() < EXTRA_SCROLL_CHANCE) {
            drops.add(new ItemStack(ModItems.RELIC_SCROLL.get()));
        }
        return drops;
    }

    private static void addIfPresent(List<ItemStack> drops, ItemStack stack) {
        if (stack != null && !stack.isEmpty()) {
            drops.add(stack);
        }
    }
}
