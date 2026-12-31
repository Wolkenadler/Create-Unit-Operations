/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>气体动能件的纯口径</b>（零 {@code net.minecraft} import ⇒ 离线自测可断言）：
 * 应力、指示灯、转向位。
 *
 * <p>2026-12-27 换皮重置：删掉旧的 {@code driveFor / drivePermilleFor / stepFor /
 * stepCapFor / P_MAX}（旧自建压力层的量）；泵压公式收进纯类
 * {@link com.rog.unit_operations.gas.network.GasPumpPressure}。
 * 剩余：{@link #STRESS_IMPACT} / {@link #litFor(int)} / {@link #lampBlockLight} /
 * {@link #reversedFor(int)}。
 */
public final class GasKinetics {

    private GasKinetics() {
    }

    /** 基准转速（与 256.0F 同值）。 */
    public static final float REFERENCE_RPM = 256.0F;

    /** 指示灯（"吃到应力"的小红灯）的方块光满值 7（与机床照明 15 刻意不同）。 */
    public static final int INDICATOR_BLOCK_LIGHT = 7;

    /** 气泵 / 分离器吃到的应力（SU/RPM）= 16.0。 */
    public static final float STRESS_IMPACT = 16.0F;

    /** 指示灯亮不亮：转速非 0（无论方向）。手轮开关不参与。 */
    public static boolean litFor(int rpm) {
        return rpm != 0;
    }

    /** 按转速取方块光（0 或 {@link #INDICATOR_BLOCK_LIGHT}）。 */
    public static int lampBlockLight(int rpm) {
        return lampBlockLight(litFor(rpm));
    }

    /** 按方块状态里的 {@code LIT} 取方块光。 */
    public static int lampBlockLight(boolean lit) {
        return lit ? INDICATOR_BLOCK_LIGHT : 0;
    }

    /** 传动轴转向 → 泵气方向反转位（负转速 = 反转；停转 = false）。 */
    public static boolean reversedFor(int rpm) {
        return rpm < 0;
    }
}
