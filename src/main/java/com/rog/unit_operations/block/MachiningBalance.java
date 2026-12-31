/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>车床 / 卧式铣床的冷却液 + 刀头纯口径</b> —— 零 {@code net.minecraft} / NeoForge import，
 * 可离线自测（{@code UnitOperationsSelfTest}）。
 *
 * <h2>🔴 口径（2026-12-28 用户补充）</h2>
 * <ul>
 *   <li><b>冷却液入口二选一</b>：{@code unit_operations:coolant}（正式）或
 *       {@code minecraft:water}（低配替代）；</li>
 *   <li><b>水耗量很高</b>：{@link #WATER_MULT} = 8 倍（配方标称冷却液 250 / 500 mB 每批 ⇒
 *       水 2000 / 4000 mB 每批；车床罐 4000 可跑 2 批、铣床 4000 正好 1 批）；</li>
 *   <li><b>刀头耐久</b>：1 个刀头 = {@link #TOOL_DURABILITY}（= 1000）点；
 *       用冷却液每批磨 {@link #WEAR_COOLANT}（1 点 ⇒ 1000 次），
 *       用水每批磨 {@link #WEAR_WATER}（20 点 ⇒ 50 次）；</li>
 *   <li><b>逐刻扣液</b>：整批标称量为 N、周期 T 刻，第 k 刻（progress = k）扣
 *       {@code ceil((k+1)N/T) - ceil(kN/T)}，整批合计恰好 N（不丢不多）。</li>
 * </ul>
 */
public final class MachiningBalance {

    private MachiningBalance() {
    }

    /** 正式冷却液流体 id。 */
    public static final String COOLANT_FLUID_ID = "unit_operations:coolant";
    /** 低配替代：水。 */
    public static final String WATER_FLUID_ID = "minecraft:water";

    /** 车床刀头（车刀）。 */
    public static final String TURNING_TOOL_ID = "unit_operations:turning_tool";
    /** 卧式铣床刀头（铣刀）。 */
    public static final String MILLING_CUTTER_ID = "unit_operations:milling_cutter";

    /** 水相对冷却液的耗量倍率（水耗量很高）。 */
    public static final int WATER_MULT = 8;

    /** 刀头耐久上限（与 {@code ModItems.TOOL_DURABILITY} 同值，自测钉住）。 */
    public static final int TOOL_DURABILITY = 1_000;
    /** 用冷却液时每批磨损点（1 点 ⇒ 1000 次）。 */
    public static final int WEAR_COOLANT = 1;
    /** 用水时每批磨损点（20 点 ⇒ 50 次）。 */
    public static final int WEAR_WATER = 20;

    /**
     * @param machineId 机器 id
     * @return 是不是带冷却液 + 刀头双前置的机加工机器（{@code lathe} / {@code machine_tool}）
     */
    public static boolean isMachining(String machineId) {
        return GasMachineBalance.LATHE.equals(machineId)
                || GasMachineBalance.MACHINE_TOOL.equals(machineId);
    }

    /**
     * @param machineId 机器 id
     * @return 这台机器用的刀头物品 id；非机加工机器 ⇒ 空串
     */
    public static String toolItemIdFor(String machineId) {
        if (GasMachineBalance.LATHE.equals(machineId)) {
            return TURNING_TOOL_ID;
        }
        if (GasMachineBalance.MACHINE_TOOL.equals(machineId)) {
            return MILLING_CUTTER_ID;
        }
        return "";
    }

    /**
     * @param fluidId 流体完整 id
     * @return 这台机床的液体入口是否接受该流体（冷却液 / 水 二选一）
     */
    public static boolean acceptsCoolantFluid(String fluidId) {
        return COOLANT_FLUID_ID.equals(fluidId) || WATER_FLUID_ID.equals(fluidId);
    }

    /**
     * @param fluidId 流体完整 id
     * @return 是不是低配替代「水」
     */
    public static boolean isWater(String fluidId) {
        return WATER_FLUID_ID.equals(fluidId);
    }

    /**
     * <b>本 tick 需扣的标称冷却液当量（mB）</b>：整批 N mB / T 刻，第 progress 刻
     * （从 0 起、即将推进到 progress+1）的份额 = {@code ceil((k+1)N/T) - ceil(kN/T)}；
     * {@code sum(k=0..T-1)} 恰好 = N，每刻 ≥ 0。
     *
     * @param progress  当前进度（0..T-1；越界自动夹住）
     * @param ticks     整批刻数（≤0 按 1）
     * @param nominal   整批标称冷却液量（mB，≥0）
     * @return 本刻份额（mB）
     */
    public static int coolantTickDelta(int progress, int ticks, int nominal) {
        int t = Math.max(1, ticks);
        int n = Math.max(0, nominal);
        int k = Math.max(0, Math.min(progress, t - 1));
        long before = ((long) k * n + t - 1) / t;
        long after = ((long) (k + 1) * n + t - 1) / t;
        return (int) Math.max(0L, after - before);
    }

    /**
     * @param nominalDelta 标称冷却液份额（mB）
     * @param water        罐里是不是水（×{@link #WATER_MULT}）
     * @return 本 tick 实际从罐里扣掉的液量（mB）
     */
    public static int actualFluidDrain(int nominalDelta, boolean water) {
        int d = Math.max(0, nominalDelta);
        return water ? d * WATER_MULT : d;
    }

    /**
     * @param usedWater 本批是否用过水
     * @return 交付时刀头磨损点（冷却液 1 ⇒ 1000 次；水 20 ⇒ 50 次）
     */
    public static int wearFor(boolean usedWater) {
        return usedWater ? WEAR_WATER : WEAR_COOLANT;
    }

    /**
     * @param maxDamage 刀头耐久上限
     * @param damage    当前磨损值
     * @return 剩余加工次数（0 = 已耗尽）
     */
    public static int usesRemaining(int maxDamage, int damage) {
        if (maxDamage <= 0) {
            return 0;
        }
        return Math.max(0, maxDamage - Math.max(0, damage));
    }
}
