/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.enchant;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.enchantment.Enchantment;

/**
 * <b>遗物附魔书的 18 条自定义附魔 key</b>（R8 实装；数据在
 * {@code data/unit_operations/enchantment/<id>.json}，描述键 {@code enchantment.unit_operations.<id>}）。
 *
 * <p>通用 6（I–III）：ballistic_calibration / steadfast / finecraft / enrichment / long_flight / magnet；
 * 特殊 6（普通装订池）：overpressure_feed / shock_warhead / emergency_shield / grain_felling /
 * thermal_management / self_loading；
 * Boss 专属 6（两两互斥 {@code #unit_operations:boss_exclusive}）：vector_thruster / dragon_breath_imbue /
 * wither_siphon / withering_touch / sculk_silence / sculk_sonic。
 *
 * <p>本类只声明 {@link ResourceKey}，供各效果类 / 自测共用；不注册任何东西、不改原版附魔标签。
 */
public final class RelicEnchantKeys {

    private RelicEnchantKeys() {
    }

    private static ResourceKey<Enchantment> key(String id) {
        return ResourceKey.create(Registries.ENCHANTMENT,
                ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, id));
    }

    // ── 通用 6（I–III） ──
    /** 弹道校准（弓 / 弩）：箭矢重力 −10/20/30%。 */
    public static final ResourceKey<Enchantment> BALLISTIC_CALIBRATION = key("ballistic_calibration");
    /** 定力（护甲）：击退抗性 +0.05/0.10/0.15，封顶 0.75。 */
    public static final ResourceKey<Enchantment> STEADFAST = key("steadfast");
    /** 精工（镐 / 斧 / 锹 / 锄）：挖掘速度 +0.4/0.8/1.2，与效率互斥。 */
    public static final ResourceKey<Enchantment> FINECRAFT = key("finecraft");
    /** 富集（镐 / 锹）：基础掉落复制概率 +10/15/30%，与时运互斥。 */
    public static final ResourceKey<Enchantment> ENRICHMENT = key("enrichment");
    /** 长航（原版鞘翅 / 人工鞘翅 / 基岩合金胸甲）：烟花助推最高初速维持时间 +0.5/1.0/1.5 秒。 */
    public static final ResourceKey<Enchantment> LONG_FLIGHT = key("long_flight");
    /** 磁吸（护甲）：可拾取物品吸附半径 +1/2/3 格。 */
    public static final ResourceKey<Enchantment> MAGNET = key("magnet");

    // ── 特殊 6（普通装订池；overpressure_feed I–II，其余 I） ──
    /** 超压供弹（连弩）：弹匣最后一发伤害 +1/+2（固定值），每匣最多 1 次，与多重射击互斥。 */
    public static final ResourceKey<Enchantment> OVERPRESSURE_FEED = key("overpressure_feed");
    /** 震荡弹头（弓 / 弩）：命中减速 20% 2 秒（Boss 1 秒），同目标 8 秒冷却。 */
    public static final ResourceKey<Enchantment> SHOCK_WARHEAD = key("shock_warhead");
    /** 应急护盾（胸甲）：≤30% 血受伤后 4 点吸收 5 秒，90 秒冷却。 */
    public static final ResourceKey<Enchantment> EMERGENCY_SHIELD = key("emergency_shield");
    /** 顺纹伐木（斧）：潜行连锁砍同树种原木 ≤32 块，与精准采集互斥。 */
    public static final ResourceKey<Enchantment> GRAIN_FELLING = key("grain_felling");
    /** 热管理（镐）：连续挖掘第 5 块起 +15%、第 10 块起 +30%，与效率互斥。 */
    public static final ResourceKey<Enchantment> THERMAL_MANAGEMENT = key("thermal_management");
    /** 自装填（连弩）：收起后每 3 秒耗背包 1 支箭补 1 发直至满，与快速装填互斥。 */
    public static final ResourceKey<Enchantment> SELF_LOADING = key("self_loading");

    // ── Boss 专属 6（均 I；两两互斥 #unit_operations:boss_exclusive） ──
    /** 矢量喷口（人工鞘翅 / 基岩合金胸甲）：烟花助推时潜行冲刺 0.8 格/刻 × 0.4 秒。 */
    public static final ResourceKey<Enchantment> VECTOR_THRUSTER = key("vector_thruster");
    /** 龙息附着（剑 / 斧 / 唐刀）：近战命中 +3 魔法伤害。 */
    public static final ResourceKey<Enchantment> DRAGON_BREATH_IMBUE = key("dragon_breath_imbue");
    /** 凋零汲取（剑 / 斧 / 唐刀）：近战击杀带凋零目标回 2（凋零 Boss +4）。 */
    public static final ResourceKey<Enchantment> WITHER_SIPHON = key("wither_siphon");
    /** 凋零侵蚀（剑 / 斧 / 唐刀）：近战命中挂凋零 I 5 秒。 */
    public static final ResourceKey<Enchantment> WITHERING_TOUCH = key("withering_touch");
    /** 幽匿静默（靴 / 腿）：潜行振动等级 −1。 */
    public static final ResourceKey<Enchantment> SCULK_SILENCE = key("sculk_silence");
    /** 幽匿声波（仅剑含唐刀）：潜行 + 右键 16 格声波射线 4 点魔法伤害。 */
    public static final ResourceKey<Enchantment> SCULK_SONIC = key("sculk_sonic");
}
