/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>氢氧燃料电池发电机组（{@code fuel_cell_plant}）数值与状态机的纯数学</b> ——
 * 零 {@code net.minecraft} / NeoForge import（离线可自测，BE 与面板同口径）。
 *
 * <h2>🔴 原子单元</h2>
 * <pre>
 *   2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE   （8 FE / mB H₂；16 FE / mB O₂；2 FE / mB 水）
 * </pre>
 *
 * <h2>🔴 每刻单元数</h2>
 * <pre>
 *   u = min(1,024, FE 余量 // 16, H₂ // 2, O₂, 水罐余量 // 2)
 * </pre>
 * 满功率 u = 1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t。
 *
 * <h2>🔴 8 状态与优先级（冻结设计值）</h2>
 * <pre>
 *   未成型 → 缺氢 → 缺氧 → 水满 → FE 满 → 应力不足 → 运行中 → 满功率
 * </pre>
 * 停堆态一律 u = 0（不扣气、不产水、不发电、不占应力）。
 *
 * <h2>🔴 应力口径</h2>
 * 256 RPM 满速 = 128 SU（2 RPM = 1 SU）：{@code su = clamp(rpm // 2, 0, 128)}。
 * 应力不足即 SU &lt; 128（RPM &lt; 256 或端口过载）。
 */
public final class FuelCellPlantBalance {

    private FuelCellPlantBalance() {
    }

    /** 机器 id。 */
    public static final String MACHINE_ID = "fuel_cell_plant";

    // ── 罐容 / 缓冲 ────────────────────────────────────────────────────────
    /** H₂ 罐容量（mB；只收 {@code unit_operations:hydrogen}，只进不出）。 */
    public static final int H2_CAPACITY = 32_000;
    /** O₂ 罐容量（mB；只收 {@code unit_operations:oxygen}，只进不出）。 */
    public static final int O2_CAPACITY = 16_000;
    /** 副产水罐容量（mB；只出 {@code minecraft:water}）。 */
    public static final int WATER_CAPACITY = 32_000;
    /** FE 缓冲容量（只出不进）。 */
    public static final int FE_CAPACITY = 128_000;
    /** FE 口每刻最多可被抽走（FE/t）。 */
    public static final int MAX_EXTRACT = 16_384;

    // ── 电堆单元 ───────────────────────────────────────────────────────────
    /** 每刻最多电堆单元数。 */
    public static final int MAX_UNITS = 1_024;
    /** 1 单元产出 FE。 */
    public static final int FE_PER_UNIT = 16;
    /** 1 单元消耗 H₂（mB）。 */
    public static final int H2_PER_UNIT = 2;
    /** 1 单元消耗 O₂（mB）。 */
    public static final int O2_PER_UNIT = 1;
    /** 1 单元副产水（mB）。 */
    public static final int WATER_PER_UNIT = 2;
    /** 满功率（u = 1,024）每刻产出 FE。 */
    public static final int MAX_POWER = MAX_UNITS * FE_PER_UNIT;

    // ── 应力 ───────────────────────────────────────────────────────────────
    /** 应力需求（SU）。 */
    public static final int STRESS_SU = 128;
    /** 满速转速（RPM；256 RPM = 128 SU，2 RPM = 1 SU）。 */
    public static final int MAX_RPM = 256;

    /** 氢 / 氧气体注册表 id。 */
    public static final String HYDROGEN_GAS_ID = "unit_operations:hydrogen";
    public static final String OXYGEN_GAS_ID = "unit_operations:oxygen";

    /**
     * <b>运行状态（8 态，序数与 ContainerData 槽 0 一致）</b>。
     * 同时是状态判定的优先级顺序（ordinal 越小越优先）。
     */
    public enum Status {
        UNFORMED,
        NO_H2,
        NO_O2,
        WATER_FULL,
        FE_FULL,
        NO_STRESS,
        RUNNING,
        FULL;

        /** 面板 / 护目镜短名 lang 键。 */
        public String translationKey() {
            return "gui.unit_operations.fuel_cell_plant.state." + name().toLowerCase(java.util.Locale.ROOT);
        }
    }

    /**
     * 应力口转速 → 有效 SU：256 RPM 满速 = 128 SU（2 RPM = 1 SU），夹到 [0, 128]。
     *
     * @param rpm 端口转速（RPM；负值与越界夹取）
     * @return 0..128 SU
     */
    public static int suFromRpm(int rpm) {
        int r = Math.max(0, rpm);
        return Math.min(STRESS_SU, r / 2);
    }

    /**
     * 每刻可运行单元数：{@code u = min(1,024, FE 余量//16, H₂//2, O₂, 水罐余量//2)}。
     * <p>只按资源计算，不含状态门（停堆由 {@link #status} / {@link #effectiveUnits} 判）。
     *
     * @param fe    当前 FE 缓冲存量
     * @param h2    H₂ 罐存量（mB）
     * @param o2    O₂ 罐存量（mB）
     * @param water 副产水罐存量（mB）
     * @return 0..1,024
     */
    public static int unitsPerTick(int fe, int h2, int o2, int water) {
        int feRoom = FE_CAPACITY - Math.max(0, fe);
        int h2Amount = Math.max(0, h2);
        int o2Amount = Math.max(0, o2);
        int waterRoom = WATER_CAPACITY - Math.max(0, water);
        int u = Math.min(MAX_UNITS, Math.min(feRoom / FE_PER_UNIT,
                Math.min(h2Amount / H2_PER_UNIT, Math.min(o2Amount / O2_PER_UNIT,
                        waterRoom / WATER_PER_UNIT))));
        return Math.max(0, u);
    }

    /**
     * 8 状态判定（优先级：未成型 → 缺氢 → 缺氧 → 水满 → FE 满 → 应力不足 → 运行中 → 满功率）。
     *
     * @param formed 结构是否成型
     * @param h2     H₂ 罐存量（mB）
     * @param o2     O₂ 罐存量（mB）
     * @param water  副产水罐存量（mB）
     * @param fe     FE 缓冲存量
     * @param su     有效应力 SU（0..128；应力口过载按 0 处理）
     * @return 状态
     */
    public static Status status(boolean formed, int h2, int o2, int water, int fe, int su) {
        if (!formed) {
            return Status.UNFORMED;
        }
        if (Math.max(0, h2) < H2_PER_UNIT) {
            return Status.NO_H2;
        }
        if (Math.max(0, o2) < O2_PER_UNIT) {
            return Status.NO_O2;
        }
        if (WATER_CAPACITY - Math.max(0, water) < WATER_PER_UNIT) {
            return Status.WATER_FULL;
        }
        if (FE_CAPACITY - Math.max(0, fe) < FE_PER_UNIT) {
            return Status.FE_FULL;
        }
        if (su < STRESS_SU) {
            return Status.NO_STRESS;
        }
        return unitsPerTick(fe, h2, o2, water) >= MAX_UNITS ? Status.FULL : Status.RUNNING;
    }

    /**
     * 有效单元数：停堆态一律 0；运行中 / 满功率按 {@link #unitsPerTick}。
     *
     * @return 0..1,024
     */
    public static int effectiveUnits(Status status, int fe, int h2, int o2, int water) {
        if (status != Status.RUNNING && status != Status.FULL) {
            return 0;
        }
        return unitsPerTick(fe, h2, o2, water);
    }
}
