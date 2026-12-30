/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>两台竖炉的物理化纯口径</b> —— RPM 窗口 / 道次增益 / 晶体品质 / 成功与额外产出。
 *
 * <h2>🔴 为什么单独一个纯类</h2>
 * 设计稿 {@code 思路-两种竖炉-物理化重做.md §2.2 / §3.2} 的所有数值都收在这里，
 * BE / GUI / 护目镜 / 自测只调用，不许再抄一个数字：
 * <ul>
 *   <li><b>零 {@code net.minecraft} import</b> ⇒ 离线自测可直接逐条断言；</li>
 *   <li>区域炉：环速、每道次纯度增量、成功 / 额外阈值；</li>
 *   <li>直拉炉：拉伸速率、每刻品质增减、成功 / 额外产出概率、维护递增。</li>
 * </ul>
 *
 * <h2>🔴 2026-11-22 物理化重做</h2>
 * 旧的「指针 + 绿区 + 漂移 + 自动回正」整组删除。两台炉都改成吃应力（KINETIC）：
 * <ul>
 *   <li>区域炉：轴一转，熔区环沿横躺石英管 x=1..4 往返走；3 道次后等玩家用斧切端；</li>
 *   <li>直拉炉：轴一转，绞盘把籽晶杆往上提；熔体耗尽 / 长度到顶后等收获。</li>
 * </ul>
 * 维护（0..5）现在同时降低区域炉的纯度增量与直拉炉的品质增量。
 */
public final class FurnaceControl {

    private FurnaceControl() {
    }

    /** 效率窗口下沿（RPM）—— 与 {@link StationBalance#RPM_BAND_MIN} 同源。 */
    public static final int RPM_BAND_MIN = StationBalance.RPM_BAND_MIN;
    /** 效率窗口上沿（RPM）—— 与 {@link StationBalance#RPM_BAND_MAX} 同源。 */
    public static final int RPM_BAND_MAX = StationBalance.RPM_BAND_MAX;

    /** 维护等级上限。 */
    public static final int MAINTENANCE_MAX = 5;

    /** 额外产出概率在品质 1.0 时的上限。 */
    public static final double BONUS_MAX_CHANCE = 0.25D;

    /** 32 RPM 时每刻的拉伸长度（100 / 400 刻 = 0.25）。 */
    public static final double CRYSTAL_PULL_UNITS_PER_TICK_AT_MIN_RPM = 0.25D;

    /** 区域炉：每级维护削掉的纯度增量比例（{@code 1 - 0.10 * maintenance}）。 */
    public static final double ZONE_MAINTENANCE_PENALTY = 0.10D;

    /** 直拉炉：每级维护削掉的品质增量比例（{@code 1 - 0.08 * maintenance}）。 */
    public static final double CRYSTAL_MAINTENANCE_PENALTY = 0.08D;

    /**
     * 转速是否落在效率窗口 {@code 32..64 RPM}（含两端；反向旋转也认）。
     *
     * @param rpm 当前转速（RPM，可负）
     */
    public static boolean inRpmBand(float rpm) {
        float abs = Math.abs(rpm);
        return abs >= RPM_BAND_MIN && abs <= RPM_BAND_MAX;
    }

    /**
     * 区域炉完成一个道次时的纯度增量。
     *
     * <p>{@code gain = (窗口内 ? 0.34 : 0.17) * (1 - 0.10 * maintenance)}。
     *
     * @param inBand      本道次是否在窗口内
     * @param maintenance 维护等级（越界自动夹到 0..5）
     */
    public static double zoneGain(boolean inBand, int maintenance) {
        double base = inBand
                ? StationBalance.ZONE_GAIN_IN_BAND
                : StationBalance.ZONE_GAIN_OUT_BAND;
        return base * (1.0D - ZONE_MAINTENANCE_PENALTY * clampMaintenance(maintenance));
    }

    /**
     * 直拉炉生长中每刻的品质变化。
     *
     * <ul>
     *   <li>窗口内：{@code +0.005 * (1 - 0.08 * maintenance)}；</li>
     *   <li>出窗口：{@code -0.02}（维护不放大衰减）。</li>
     * </ul>
     *
     * @param inBand      本刻是否在窗口内
     * @param maintenance 维护等级
     */
    public static double crystalGain(boolean inBand, int maintenance) {
        if (!inBand) {
            return -StationBalance.CRYSTAL_QUALITY_LOSS_PER_TICK;
        }
        return StationBalance.CRYSTAL_QUALITY_GAIN_PER_TICK
                * (1.0D - CRYSTAL_MAINTENANCE_PENALTY * clampMaintenance(maintenance));
    }

    /**
     * 直拉炉的拉伸速率（长度单位 / 刻）：{@code 0.25 * (|rpm| / 32)}。
     *
     * @param rpm 当前转速（RPM，可负）
     */
    public static double pullRate(float rpm) {
        return CRYSTAL_PULL_UNITS_PER_TICK_AT_MIN_RPM * Math.abs(rpm) / RPM_BAND_MIN;
    }

    /**
     * 区域炉环每刻的位移（0..1 刻度）：{@code (|rpm| / 32) / 120}。
     *
     * @param rpm 当前转速（RPM，可负）
     */
    public static float ringStep(float rpm) {
        return (float) (Math.abs(rpm) / (double) RPM_BAND_MIN
                / StationBalance.ZONE_HALF_PASS_TICKS);
    }

    /**
     * 通用成功判定：{@code value >= threshold}。
     *
     * @param value     纯度 / 品质
     * @param threshold 阈值
     */
    public static boolean success(double value, double threshold) {
        return value >= threshold;
    }

    /**
     * 区域炉切端成功判定：{@code purity >= 0.60}。
     *
     * @param purity 当前纯度 0..1
     */
    public static boolean zoneSuccess(double purity) {
        return success(purity, StationBalance.ZONE_SUCCESS);
    }

    /**
     * 区域炉是否触发额外 +1：{@code purity >= 0.90}（确定性，不掷骰）。
     *
     * @param purity 当前纯度 0..1
     */
    public static boolean zoneBonus(double purity) {
        return success(purity, StationBalance.ZONE_BONUS);
    }

    /**
     * 直拉炉收获成功判定：{@code quality >= 0.40}（长度门槛由调用方另判）。
     *
     * @param quality 当前品质 0..1
     */
    public static boolean crystalSuccess(double quality) {
        return success(quality, StationBalance.CRYSTAL_QUALITY_SUCCESS);
    }

    /**
     * 直拉炉是否达到额外产出阈值：{@code quality >= 0.80}。
     *
     * @param quality 当前品质 0..1
     */
    public static boolean crystalBonus(double quality) {
        return success(quality, StationBalance.CRYSTAL_QUALITY_BONUS);
    }

    /**
     * 直拉炉额外产出概率。
     *
     * <ul>
     *   <li>{@code quality < 0.80} ⇒ 0；</li>
     *   <li>{@code 0.80 .. 1.0} ⇒ 线性升到 {@link #BONUS_MAX_CHANCE}（1.0 时 0.25）。</li>
     * </ul>
     *
     * @param quality 收获瞬间的品质
     */
    public static double bonusChance(double quality) {
        if (!crystalBonus(quality)) {
            return 0.0D;
        }
        double t = Math.min(1.0D,
                (quality - StationBalance.CRYSTAL_QUALITY_BONUS)
                        / (1.0D - StationBalance.CRYSTAL_QUALITY_BONUS));
        return t * BONUS_MAX_CHANCE;
    }

    /**
     * 完成一道次 / 收获一根后的维护等级：当前 + 1，clamp 0..5。
     *
     * @param current 当前维护等级
     */
    public static int maintenanceAfter(int current) {
        return Math.min(MAINTENANCE_MAX, Math.max(0, current) + 1);
    }

    /** 维护等级夹到 0..5。 */
    public static int clampMaintenance(int maintenance) {
        return Math.max(0, Math.min(MAINTENANCE_MAX, maintenance));
    }

    /** 品质 / 纯度夹到 0..1。 */
    public static double clamp01(double value) {
        return Math.max(0.0D, Math.min(1.0D, value));
    }
}
