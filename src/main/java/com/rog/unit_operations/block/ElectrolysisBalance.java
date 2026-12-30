/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>电解精炼 / 产气的纯算式口径 —— 纯类，零 MC import</b>。
 *
 * <h2>🔴 2026-12-26：数值已搬进配方 JSON，本类不再持有「每条配方的量」</h2>
 * 旧版这里写死了 {@code TICKS_PER_OPERATION} / {@code FE_PER_TICK} /
 * {@code ELECTROLYTE_PER_OPERATION} / {@code DEPOSIT_PER_OPERATION} 等常量，
 * 配方 JSON 只写身份。现在每条配方的量（电解液 mB、产物个数、时长、每刻耗电、
 * 阳极消耗数…）都在各自的 JSON 里，BE / JEI / 护目镜直接读配方字段。
 * <p>⇒ 本类只保留两类东西：
 * <ol>
 *   <li><b>工程节流量</b>（{@link #RECIPE_RECHECK_TICKS}）—— 与配方无关；</li>
 *   <li><b>可离线断言的纯算式</b>（进度 / 耗电 / 铜账守恒 / 一罐几轮）——
 *       参数由调用方从配方对象取来喂进来，不在本类存第二份数字。</li>
 * </ol>
 *
 * <h2>铜账守恒 —— 含铜件「进 = 出」（{@link #copperBalanceHolds}）</h2>
 * 一块铜阳极板含 {@link #COPPER_UNITS_PER_ANODE}（= 4）个「电解铜当量」的铜：
 * 一次循环沉积 + 残极合计应 ≤ 阳极带入的当量。{@link #COPPER_UNITS_PER_ANODE}
 * 是化学模型（不是某条配方的量），所以仍留在纯类里；沉积 / 残极个数由配方 JSON
 * 给出，自测拿 JSON 里读出来的数喂给它。
 *
 * <h2>单位约定</h2>
 * <ul>
 *   <li>{@code ticks} —— 游戏刻（20 刻 = 1 秒）。</li>
 *   <li>{@code FE} —— 能量单位 FE（Forge Energy）。</li>
 *   <li>{@code mB} —— 毫桶（1000 mB = 1 桶）。</li>
 * </ul>
 */
public final class ElectrolysisBalance {

    private ElectrolysisBalance() {
    }

    /**
     * 配方<b>未命中</b>时的重查退避间隔（游戏刻）。
     * <p>取 20 刻 = <b>1 秒</b>：插上电极但配方对不上时，每秒才查一次配方表，
     * 而不是每刻都扫 —— 这是工程节流量，不是配方数值，留在纯类里。
     */
    public static final int RECIPE_RECHECK_TICKS = 20;

    /**
     * <b>一块铜阳极板所含的铜当量</b>（以「电解铜当量」计）。
     * <p>这是铜账守恒式里的<b>进项换算</b>，属于化学模型而不是某条配方的量
     * ⇒ 仍留在纯类里；配方只写「每循环吃几块阳极、产几个沉积 / 残极」。
     */
    public static final int COPPER_UNITS_PER_ANODE = 4;

    // ── 纯函数（BE / JEI 与自测共用；参数全部由调用方从配方读来传进来）────────

    /**
     * 一次电解循环的<b>总耗能</b>（FE = 刻数 × 每刻能耗）。
     *
     * @param processingTime 单循环刻数（配方 {@code processing_time}）
     * @param fePerTick      每刻耗电（配方 {@code fe_per_tick}）
     * @return 单循环总耗能（FE）
     */
    public static int fePerOperation(int processingTime, int fePerTick) {
        return Math.max(0, processingTime) * Math.max(0, fePerTick);
    }

    /**
     * 进度是否已够一个完整循环。
     *
     * @param progress       已累计的刻数
     * @param processingTime 单循环刻数（配方 {@code processing_time}）
     * @return 累计刻数 ≥ 循环刻数时为 {@code true}
     */
    public static boolean isComplete(int progress, int processingTime) {
        return progress >= Math.max(1, processingTime);
    }

    /**
     * 推进一刻（封顶在单循环刻数，不会无限增长）。
     *
     * @param progress       当前累计刻数
     * @param processingTime 单循环刻数（配方 {@code processing_time}）
     * @return 推进后的累计刻数
     */
    public static int advance(int progress, int processingTime) {
        int total = Math.max(1, processingTime);
        return Math.min(progress + 1, total);
    }

    /**
     * <b>残极产出量</b> = 被消耗的阳极块数 × 每循环残极数。
     *
     * @param anodesConsumed        已消耗的阳极块数
     * @param spentAnodePerOperation 配方里的每循环残极产出数
     * @return 应产出的残极个数
     */
    public static int spentAnodeYield(int anodesConsumed, int spentAnodePerOperation) {
        return Math.max(0, anodesConsumed) * Math.max(0, spentAnodePerOperation);
    }

    /**
     * <b>一次循环的含铜产出当量</b> = 沉积 + 残极（阳极泥是杂质、不计入）。
     *
     * @param depositPerOperation    配方里的每循环沉积数
     * @param spentAnodePerOperation 配方里的每循环残极数
     * @return 沉积 + 残极（电解铜当量）
     */
    public static int copperYieldPerOperation(int depositPerOperation, int spentAnodePerOperation) {
        return Math.max(0, depositPerOperation) + Math.max(0, spentAnodePerOperation);
    }

    /**
     * <b>铜账守恒判据</b>：阳极带来的铜当量 ≥ 产出的含铜当量（沉积 + 残极）。
     *
     * @param anodePerOperation      配方里的每循环阳极消耗块数
     * @param depositPerOperation    配方里的每循环沉积数
     * @param spentAnodePerOperation 配方里的每循环残极数
     * @return 含铜件「进 ≥ 出」时为 {@code true}
     */
    public static boolean copperBalanceHolds(int anodePerOperation,
                                             int depositPerOperation,
                                             int spentAnodePerOperation) {
        return Math.max(0, anodePerOperation) * COPPER_UNITS_PER_ANODE
                >= copperYieldPerOperation(depositPerOperation, spentAnodePerOperation);
    }

    /**
     * 一罐电解液够跑几个完整循环（向下取整）。
     *
     * @param electrolyteMb         罐内电解液量（mB）
     * @param electrolytePerOperation 配方里的每循环电解液消耗（mB）
     * @return 可支撑的完整循环数（每循环消耗 ≤ 0 ⇒ 0）
     */
    public static int operationsFromElectrolyte(int electrolyteMb, int electrolytePerOperation) {
        if (electrolytePerOperation <= 0) {
            return 0;
        }
        return Math.max(0, electrolyteMb) / electrolytePerOperation;
    }

    /**
     * 进度占比（0.0 .. 1.0），供读数/渲染用。
     *
     * @param progress       当前累计刻数
     * @param processingTime 单循环刻数（配方 {@code processing_time}）
     * @return 进度占比（越界自动夹在 0..1）
     */
    public static float progressFraction(int progress, int processingTime) {
        if (progress <= 0) {
            return 0.0F;
        }
        int total = Math.max(1, processingTime);
        if (progress >= total) {
            return 1.0F;
        }
        return (float) progress / total;
    }
}
