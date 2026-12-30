/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>磁场取向压机（magnetic_press）的数值口径 —— 纯类，零 MC import</b>。
 *
 * <h2>🔴 务实版：只做「压机 + FE 门槛」</h2>
 * 不做取向质量 / 磁场梯度系统（用户口径：别过度理想化）。本机 = Create 压机行为
 * （{@code MechanicalPressBlockEntity} / {@code PressingBehaviour}）+ 每压一次扣一笔 FE。
 * {@code create:pressing} 配方 {@code ndfeb_powder → ndfeb_green_compact} 由 Create
 * 压机原逻辑处理；本类只给容量 / 单次 FE / 应力占位。
 *
 * <h2>⚠️ 数值全是占位（TODO）</h2>
 * 容量 / 最大输入 / 单次压制 FE / 应力 SU 都在这里，调参只改本文件。
 */
public final class MagneticPressBalance {

    private MagneticPressBalance() {
    }

    /** 蓄电罐容量（FE）。TODO：按线圈能耗实测重定。 */
    public static final int ENERGY_CAPACITY = 8000;

    /** 最大输入速率（FE/t）。TODO。 */
    public static final int MAX_RECEIVE = 1024;

    /** 每成功压制一次扣掉的 FE。TODO：按一次压制周期 / 线圈功率重定。 */
    public static final int FE_PER_PRESS = 500;

    /** 本机占用的应力（SU，占位 TODO）。 */
    public static final float STRESS_SU = 8.0F;

    /**
     * @param stored 当前蓄电
     * @return 够不够压一次
     */
    public static boolean hasPower(int stored) {
        return stored >= FE_PER_PRESS;
    }
}
