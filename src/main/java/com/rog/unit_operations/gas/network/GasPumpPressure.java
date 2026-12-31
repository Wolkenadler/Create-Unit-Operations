/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

/**
 * <b>气体泵的压力口径 —— 纯类、零 MC import</b>（Create 6.0.10 泵压公式的换皮实现，
 * 离线自测可直接调）。
 *
 * <h2>Create 口径（javap 现核 / 源码对照）</h2>
 * <ul>
 *   <li>泵是压力源：自己的进气面写 {@code pressure[inbound] = |speed|}、{@code outward = 0}；
 *       出气面写 {@code pressure[outbound] = |speed|}、{@code inward = 0}；</li>
 *   <li>手轮是总闸：关 ⇒ 两面全 0；取整转速 0 ⇒ 两面全 0（<b>无泵不流动</b>）；</li>
 *   <li>沿管路传播：每个端点分压 {@code |speed| / max(1, 端点数 - 1)}；</li>
 *   <li>网络限速：{@code max(1, pressure / 2) mB/t}（32 RPM ⇒ 16 mB/t）。</li>
 * </ul>
 */
public final class GasPumpPressure {

    private GasPumpPressure() {
    }

    /** 基准转速（与 {@code GasKinetics.REFERENCE_RPM} / 机器支同值）。 */
    public static final float REFERENCE_RPM = 256.0F;

    /** 手轮是不是总闸：开着才可能给压力。 */
    public static boolean shouldPump(boolean open) {
        return open;
    }

    /**
     * 泵此刻的压力大小（Create 用 {@code Math.abs(getSpeed())}；手轮关 / 取整停转 ⇒ 0）。
     *
     * @param open  手轮开关
     * @param speed 有符号转速（RPM）
     * @return 0..∞（RPM 刻度）；关 / 停转 ⇒ 0
     */
    public static float pumpPressure(boolean open, float speed) {
        if (!open || Math.round(speed) == 0) {
            return 0.0F;
        }
        return Math.abs(speed);
    }

    /**
     * 泵自己某一面写进 {@code inbound} 槽的压力：进气面 = |speed|、出气面 = 0。
     * 与 {@link #outwardPressureOnFace} 成对，合起来就是 Create 的
     * {@code pressure.set(side == inletFace(), |speed|); pressure.set(side != inletFace(), 0f)}。
     */
    public static float inboundPressureOnFace(boolean open, float speed, boolean inletSide) {
        return inletSide ? pumpPressure(open, speed) : 0.0F;
    }

    /**
     * 泵自己某一面写进 {@code outward} 槽的压力：出气面 = |speed|、进气面 = 0。
     */
    public static float outwardPressureOnFace(boolean open, float speed, boolean inletSide) {
        return inletSide ? 0.0F : pumpPressure(open, speed);
    }

    /**
     * Create {@code FluidNetwork} 的限速：{@code (int) max(1f, pressure / 2f)}（mB/t）。
     * 只能由「有压力 / 有流动」的连接发起（无泵不流动由压力门槛保证）。
     */
    public static int transferSpeed(float pressure) {
        return (int) Math.max(1.0F, pressure / 2.0F);
    }

    /**
     * 端点搜索分压：{@code |speed| / max(1, 端点数 - 1)}（单端点 = 全额）。
     */
    public static float endpointShare(float pressure, int endpointCount) {
        if (pressure <= 0.0F) {
            return 0.0F;
        }
        return pressure / Math.max(1, endpointCount - 1);
    }

    /**
     * 分气池旧口径的驱动千分比（0..1000；手轮关 / 停转 ⇒ 0，到基准转速满）。
     * 仅供尚未退役的分气池做方向判读；与新网络限速同一来源（转速）。
     */
    public static int drivePermille(boolean open, float speed) {
        if (!open || Math.round(speed) == 0) {
            return 0;
        }
        double ratio = Math.min(Math.abs((double) speed) / REFERENCE_RPM, 1.0);
        return (int) Math.round(ratio * 1000.0);
    }

    /**
     * 泵护目镜「出力」六态后缀（关 / 停转 / 没出口 / 出口满 / 没气抽 / 推气中）——
     * 自旧 {@code GasPressureBalance.pushStatusSuffix} 迁入，判据不变。
     */
    public static String pushStatusSuffix(boolean open, boolean turning,
                                          boolean sourceHasGas, boolean outletPresent,
                                          boolean outletAccepts) {
        if (!open) {
            return "off";
        }
        if (!turning) {
            return "stopped";
        }
        if (!outletPresent) {
            return "nopipe";
        }
        if (!outletAccepts) {
            return "blocked";
        }
        return sourceHasGas ? "active" : "idle";
    }
}
