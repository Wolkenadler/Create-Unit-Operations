/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>磁压机加工的纯算式口径</b> —— 纯类，零 MC import。
 *
 * <h2>🔴 2026-12-26：配方已数据化</h2>
 * 旧版这里写死了「唯一配方」的 {@code INPUT_ID / OUTPUT_ID / OUTPUT_COUNT /
 * TICKS_PER_PRESS / MIN_RPM}，BE 直接读这些常量。现在每条配方的
 * 输入 / 产物 / 周期 / 转速门槛都在 {@code unit_operations:magnetic_press} 的
 * JSON 里（{@code MagneticPressRecipe}），BE 按输入槽物品查 {@code RecipeManager}。
 * <p>⇒ 本类不再持有任何配方常量，只保留可离线断言的纯工具：
 * 转速门槛判据、进度推进 / 完成 / 百分比。所有数字由调用方从配方对象取来传入。
 */
public final class MagneticPressProcess {

    private MagneticPressProcess() {
    }

    /**
     * @param speedRpm 应力端口读到的转速（有符号）
     * @param minRpm   配方要求的最低转速（RPM，来自 JSON 的 {@code min_rpm}）
     * @return 动力是否够（取绝对值 ≥ {@code minRpm}）
     */
    public static boolean kineticReady(float speedRpm, float minRpm) {
        return Math.abs(speedRpm) >= minRpm;
    }

    /**
     * 推进一步进度。
     *
     * @param progress       当前进度（刻）
     * @param ready          本 tick 的所有前置是否满足（成型 / 动力 / 电 / 料 / 出料空间）
     * @param processingTime 配方周期（刻，来自 JSON 的 {@code processing_time}）
     * @return 新进度；<b>前置不满足 ⇒ 冻结（原样返回 {@code progress}，不清零）</b>。
     *         换配方 / 无输入时的清零由 BE 自己做（比对 {@code activeRecipeId}）。
     */
    public static int nextProgress(int progress, boolean ready, int processingTime) {
        int clamped = Math.max(0, progress);
        if (!ready) {
            return clamped;
        }
        int total = Math.max(1, processingTime);
        int next = clamped + 1;
        return next >= total ? 0 : next;
    }

    /**
     * @param progress       当前进度
     * @param ready          本 tick 的前置是否满足
     * @param processingTime 配方周期（刻）
     * @return 本 tick 推进后是否正好完成一次压制
     */
    public static boolean completesThisTick(int progress, boolean ready, int processingTime) {
        return ready && progress + 1 >= Math.max(1, processingTime);
    }

    /**
     * @param progress       当前进度
     * @param processingTime 配方周期（刻）
     * @return 0..100（给护目镜 / 未来 GUI 用）
     */
    public static int percent(int progress, int processingTime) {
        int total = Math.max(1, processingTime);
        int clamped = Math.max(0, Math.min(total, progress));
        return clamped * 100 / total;
    }
}
