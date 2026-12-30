/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

/**
 * <b>换皮气体网络的纯规则 —— 零 MC import</b>：均分、限速、开放端语义、无泵不流动。
 *
 * <p>运行期 {@link GasNetwork} / {@link GasFlowSource} / {@link GasPipeConnection}
 * 都调这里，离线自测也直接对着真类断言。
 */
public final class GasFlowRules {

    private GasFlowRules() {
    }

    /** Create {@code FluidNetwork.CYCLES_PER_TICK}。 */
    public static final int CYCLES_PER_TICK = 16;

    /**
     * 均分：{@code total / targets}，余数从下标 0 起逐个 +1
     * （与 Create 的 {@code dividedTransfer + remainder} 逐字同口径）。
     */
    public static int share(int total, int targets, int index) {
        if (targets <= 0 || total <= 0 || index < 0 || index >= targets) {
            return 0;
        }
        int base = total / targets;
        int remainder = total % targets;
        return base + (index < remainder ? 1 : 0);
    }

    /** 无泵不流动：只有带着正压力的连接才允许开流（压力来自泵）。 */
    public static boolean canStartFlow(boolean hasPressure) {
        return hasPressure;
    }

    /** 开放端作为目标：全都接下（= 放散，不会憋住上游）。 */
    public static int openEndFill(int offered) {
        return Math.max(0, offered);
    }

    /** 开放端作为来源：恒 0（不吸大气）。 */
    public static int openEndDrain(int requested) {
        return 0;
    }

    /** 开放端永远是端点（可作目标），但只能放散。 */
    public static boolean openEndIsEndpoint() {
        return true;
    }

    /** Create 限速 {@code max(1, pressure/2)} 的薄委托。 */
    public static int transferSpeed(float pressure) {
        return GasPumpPressure.transferSpeed(pressure);
    }
}
