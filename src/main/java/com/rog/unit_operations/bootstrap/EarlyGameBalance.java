/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

/**
 * <b>前期生存 P1 数值唯一出处</b>（青铜 / 淘洗盘）—— 纯类（零 MC import ⇒ 离线自测可断言）。
 */
public final class EarlyGameBalance {

    private EarlyGameBalance() {
    }

    // ── 淘洗盘 ────────────────────────────────────────────────────────────
    /** 淘洗盘耐久。 */
    public static final int PAN_DURABILITY = 96;
    /** 一次淘洗的用时（tick；30 tick = 1.5 s）。 */
    public static final int PAN_USE_TICKS = 30;
    /** 需要的水源搜寻半径（格，以目标方块为中心 ±3）。 */
    public static final int PAN_WATER_RADIUS = 3;

    /** 掉落条目（物品 id + 百分比概率）。 */
    public record Drop(String itemId, float chancePercent) {
    }

    /** 砂砾掉落表（砂砾 → 锡粒 1.2% / 铁粒 3% / 金粒 0.2% / 石英 1.5% / 燧石 10% / 黏土球 3%）。 */
    public static final List<Drop> GRAVEL_DROPS = List.of(
            new Drop("unit_operations:tin_nugget", 1.2F),
            new Drop("minecraft:iron_nugget", 3.0F),
            new Drop("minecraft:gold_nugget", 0.2F),
            new Drop("minecraft:quartz", 1.5F),
            new Drop("minecraft:flint", 10.0F),
            new Drop("minecraft:clay_ball", 3.0F));

    /** 沙掉落表（沙 → 锡粒 1.0% / 铁粒 2% / 金粒 0.25% / 石英 2.5% / 黏土球 4%；无燧石）。 */
    public static final List<Drop> SAND_DROPS = List.of(
            new Drop("unit_operations:tin_nugget", 1.0F),
            new Drop("minecraft:iron_nugget", 2.0F),
            new Drop("minecraft:gold_nugget", 0.25F),
            new Drop("minecraft:quartz", 2.5F),
            new Drop("minecraft:clay_ball", 4.0F));

    // ── 青铜 ──────────────────────────────────────────────────────────────
    /** 青铜工具耐久（R8 加码 700；铁 250）。 */
    public static final int BRONZE_USES = 700;
    /** 青铜工具挖掘速度（R8 加码 8.5；铁 6.0）。 */
    public static final float BRONZE_SPEED = 8.5F;
    /** 青铜工具附魔价值（铁 14）。 */
    public static final int BRONZE_ENCHANT = 16;
    /** 青铜工具攻击加成（R8 加码 +4.0 ⇒ 剑 8 点伤害；原同铁 2.0）。 */
    public static final float BRONZE_ATTACK_BONUS = 4.0F;
}
