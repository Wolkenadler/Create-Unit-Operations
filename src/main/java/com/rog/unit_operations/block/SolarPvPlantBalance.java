/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.Locale;

/**
 * <b>太阳能光伏电站（{@code solar_pv_plant}）数值、状态机与时间文本的纯数学</b> ——
 * 零 {@code net.minecraft} / NeoForge import（离线可自测，BE 与面板同口径）。
 *
 * <h2>🔴 发电公式（冻结设计值）</h2>
 * <pre>
 *   t = dayTime % 24000（0 日出 06:00 · 6000 正午 12:00 · 12000 日落 18:00 · 18000 午夜 00:00）
 *   0 ≤ t &lt; 12000：P(t) = round(65,536 × sin²(π·t / 12000)) FE/t
 *   12000 ≤ t &lt; 24000：P(t) = 0
 * </pre>
 * 关键点：t=0 → 0；t=3000（09:00）→ 32,768；t=4000（10:00）→ 49,152；
 * t=5000（11:00）→ 61,146；t=6000（12:00）→ 65,536；t=9000（15:00）→ 32,768；
 * t=12000 → 0；t=18000 → 0。日总 ≈ 393,216,000 FE/日，24h 均摊 16,384 FE/t。
 *
 * <h2>🔴 5 状态与优先级（冻结设计值）</h2>
 * <pre>
 *   未成型 → 遮挡 → 夜间 → 缓冲满 → 运行中
 * </pre>
 * 缓冲满（FE_FULL）时不注入，但终端「当前发电量」仍按公式显示 P(t)。
 * 正午 P == 65,536（{@link #isPeak(long)}）仍为运行中，界面标注「正午峰值」。
 *
 * <h2>🔴 棚下作物加速</h2>
 * 成型时每 tick 对棚下开放区（{@link #UNDER_CANOPY_AIR_CELLS} = 212 格）每株未成熟作物以
 * {@code CROP_GROWTH_EXTRA_ROLLS / CROP_GROWTH_EXTRA_DENOM} = 3 / 4096 概率追加一次
 * {@code randomTick}（= 16³ 子区块随机刻选取概率 ⇒ 生长速度 ×2，{@link #CROP_GROWTH_MULT}）。
 */
public final class SolarPvPlantBalance {

    private SolarPvPlantBalance() {
    }

    /** 机器 id。 */
    public static final String MACHINE_ID = "solar_pv_plant";

    // ── 发电 / 缓冲 ────────────────────────────────────────────────────────
    /** 正午峰值（FE/t）= 8× 火电 8,192 = 4× 燃料电池 16,384。 */
    public static final int PEAK = 65_536;
    /** FE 缓冲（内置电池）容量（只出不进）。 */
    public static final int ENERGY_CAPACITY = 262_144;
    /** FE 口每刻最多可被抽走（FE/t）；正午满缓冲 4 刻抽空。 */
    public static final int MAX_EXTRACT = 65_536;
    /** 日总发电量（FE/日）= 65,536 × 0.5 × 12,000（≈ 393,216,000）。 */
    public static final int FE_PER_DAY = 393_216_000;
    /** 24h 均摊功率（FE/t）；= 火电 8,192 的 2×。 */
    public static final int AVG = 16_384;

    // ── 世界日钟 ──────────────────────────────────────────────────────────
    /** 一整天的刻数（dayTime 取模基数）。 */
    public static final int DAY_TICKS = 24_000;
    /** 白天起点 / 日出（t = 0 → 06:00）。 */
    public static final int DAY_START = 0;
    /** 日落 / 夜间起点（t = 12,000 → 18:00）。 */
    public static final int NIGHT_START = 12_000;
    /** 正午（t = 6,000 → 12:00）。 */
    public static final int NOON = 6_000;

    // ── 棚下作物加速 ──────────────────────────────────────────────────────
    /** 每刻每株未成熟作物的追加随机刻选取次数（分子）。 */
    public static final int CROP_GROWTH_EXTRA_ROLLS = 3;
    /** 追加随机刻选取基数（分母 = 16³ 子区块随机刻概率）。 */
    public static final int CROP_GROWTH_EXTRA_DENOM = 4096;
    /** 棚下作物生长倍率（1 + 3/4096 ÷ (1/4096) = 2×）。 */
    public static final int CROP_GROWTH_MULT = 2;
    /** 棚下开放区空气格数（布局中角色为 AIR 的格：x 0..8 × z 0..6 × y 0..3）。 */
    public static final int UNDER_CANOPY_AIR_CELLS = 212;

    /**
     * <b>运行状态（5 态，序数与 ContainerData 槽 0 一致）</b>。
     * 同时是状态判定的优先级顺序（ordinal 越小越优先）。
     */
    public enum Status {
        UNFORMED,
        OCCLUDED,
        NIGHT,
        FE_FULL,
        RUNNING;

        /** 面板 / 护目镜短名 lang 键。 */
        public String translationKey() {
            return "gui.unit_operations.solar_pv_plant.state."
                    + name().toLowerCase(Locale.ROOT);
        }
    }

    /** @return 世界时间取模一天（0..23999；负数按正模处理）。 */
    public static int dayTimeMod(long dayTime) {
        return (int) Math.floorMod(dayTime, (long) DAY_TICKS);
    }

    /**
     * 当前太阳发电量（公式值，不含遮挡 / 成型 / 缓冲门）：
     * {@code 0 ≤ t < 12000 → Math.round(65,536 × sin²(π t / 12000))}，否则 0。
     *
     * @param dayTime 世界时间（{@code level.getDayTime()}；任意 long）
     * @return 0..65,536 FE/t
     */
    public static int solarPower(long dayTime) {
        int t = dayTimeMod(dayTime);
        if (t < DAY_START || t >= NIGHT_START) {
            return 0;
        }
        double s = Math.sin(Math.PI * t / (double) NIGHT_START);
        return (int) Math.round(PEAK * s * s);
    }

    /**
     * 24h 制时间文本（{@code 06:00 + t/1000 小时}；t = 0 → "06:00"、t = 5000 → "11:00"、
     * t = 12000 → "18:00"、t = 18000 → "00:00"）。
     *
     * @param dayTime 世界时间（任意 long）
     * @return {@code HH:MM}
     */
    public static String clockText(long dayTime) {
        int t = dayTimeMod(dayTime);
        // t = 0 对应 06:00；每 1000 刻 = 1 小时；24h 制回绕。
        int totalMinutes = (6 * 60 + (int) ((long) t * 60L / 1000L)) % (24 * 60);
        int hh = totalMinutes / 60;
        int mm = totalMinutes % 60;
        return String.format(Locale.ROOT, "%02d:%02d", hh, mm);
    }

    /**
     * 5 状态判定（优先级：未成型 → 遮挡 → 夜间 → 缓冲满 → 运行中）。
     *
     * @param formed    结构是否成型
     * @param occluded  任一光伏板格正上方同列更高处存在非空气方块
     * @param dayTime   世界时间（任意 long；内部取模 24,000）
     * @param fe        FE 缓冲存量
     * @return 状态
     */
    public static Status status(boolean formed, boolean occluded, long dayTime, int fe) {
        if (!formed) {
            return Status.UNFORMED;
        }
        if (occluded) {
            return Status.OCCLUDED;
        }
        int t = dayTimeMod(dayTime);
        if (t >= NIGHT_START) {
            return Status.NIGHT;
        }
        if (Math.max(0, fe) >= ENERGY_CAPACITY) {
            return Status.FE_FULL;
        }
        return Status.RUNNING;
    }

    /**
     * 终端大读数（当前太阳发电量）：未成型 / 遮挡 / 夜间为 0；缓冲满仍照显公式值 P(t)；
     * 运行中为 P(t)。
     *
     * @param status  当前状态
     * @param dayTime 世界时间
     * @return 0..65,536 FE/t
     */
    public static int displayPower(Status status, long dayTime) {
        if (status == null || status == Status.UNFORMED
                || status == Status.OCCLUDED || status == Status.NIGHT) {
            return 0;
        }
        return solarPower(dayTime);
    }

    /**
     * @param dayTime 世界时间
     * @return 是否正午峰值（P(t) == 65,536；界面标注「运行中 · 正午峰值」）
     */
    public static boolean isPeak(long dayTime) {
        return solarPower(dayTime) == PEAK;
    }

    /**
     * 棚下作物追加随机刻判定（纯函数，便于自测）：roll 落在 {@code 0..2} 时追加一次。
     *
     * @param roll 均匀随机整数（{@code random.nextInt(CROP_GROWTH_EXTRA_DENOM)}）
     * @return 是否追加一次 {@code randomTick}
     */
    public static boolean cropExtraRoll(int roll) {
        return roll >= 0 && roll < CROP_GROWTH_EXTRA_ROLLS;
    }
}
