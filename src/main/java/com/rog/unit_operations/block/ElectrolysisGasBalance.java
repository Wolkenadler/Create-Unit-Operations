/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.LinkedHashMap;
import java.util.Map;

import com.rog.unit_operations.fluid.ModFluids;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.material.Fluid;

/**
 * <b>电解产气（氯碱 / 电解水）的纯口径 —— 罐容量 / 成分归一 / 放空算式</b>。
 *
 * <h2>🔴 2026-12-26：每条配方的量已搬进 JSON</h2>
 * 旧版这里写死了 {@code BASE_GAS_PER_OPERATION} / {@code BYPRODUCT_PER_OPERATION}
 * 与 {@code hydrogenRich} 开关；现在阳极气产量、阴极气产量、副产碱液量、电解液用量、
 * 时长与每刻耗电都在各自的 {@code electrolysis_gas} 配方 JSON 里
 * （字段 {@code anode_gas_amount} / {@code cathode_gas_amount} /
 * {@code byproduct_amount} / {@code electrolyte_amount} / {@code processing_time} /
 * {@code fe_per_tick}）。
 * <p>⇒ 本类不再定义任何「一循环产多少」的常量；只保留与配方数值无关的东西：
 * <ul>
 *   <li><b>罐容量</b>（{@link #GAS_TANK_CAPACITY} / {@link #BYPRODUCT_TANK_CAPACITY}）——
 *       机器规格，不是配方量；</li>
 *   <li><b>放空 / 显示判据</b>（{@link #collectedAmount} / {@link #showsByproductLine}）——
 *       纯算式，离线可断言；</li>
 *   <li><b>成分归一</b>（{@link #compositionOf(Fluid, int, Fluid, int)}）——
 *       把配方给的两个产量归一成千分比成分表；</li>
 *   <li><b>混合气总量</b>（{@link #mixtureAmount(int, int)}）= 两组分产量之和。</li>
 * </ul>
 *
 * <h2>🔴 一种 mixed_gas + 成分表（2026-10-03 改案沿用）</h2>
 * 池内只有一种流体 {@code unit_operations:mixed_gas}，里面是什么气、各占多少
 * 挂在 {@code FluidStack} 的数据组件上（{@link ModFluids.GasComposition}，千分比）。
 * 成分表由配方 JSON 给的两种气各自产量归一而来，不是「每个配比一种流体」。
 *
 * <h2>单位约定</h2>
 * <ul>
 *   <li>{@code *_mB} / {@code amount} —— mB（毫桶，1000 mB = 1 桶）。</li>
 *   <li>{@code GAS_TANK_CAPACITY} —— mB（池内<b>单只</b>积气罐容量）。</li>
 * </ul>
 */
public final class ElectrolysisGasBalance {

    private ElectrolysisGasBalance() {
    }

    /**
     * <b>池内积气罐容量</b>（mB）—— 单只，装的是带成分表的 {@code mixed_gas}。
     * <p>取 4000（= 4 桶）：与池子的液体容量同口径，机器规格不是配方量。
     */
    public static final int GAS_TANK_CAPACITY = 4000;

    /**
     * <b>一批气里「罐子收得下多少」</b>（mB）—— 本模组「<b>未收集的气直接漏掉消失</b>」
     * 那条口径的<b>数值定义</b>。
     *
     * @param amountMb    这一批气有多少（mB）
     * @param freeSpaceMb 罐内空余（mB）
     * @return 真正收得下的量（mB），落在 {@code 0 .. amountMb}
     */
    public static int collectedAmount(int amountMb, int freeSpaceMb) {
        if (amountMb <= 0 || freeSpaceMb <= 0) {
            return 0;
        }
        return Math.min(amountMb, freeSpaceMb);
    }

    /**
     * <b>副产碱液罐容量</b>（mB）—— 碱液从池子<b>侧面</b>出，容量与池子输入侧同口径（4000）。
     */
    public static final int BYPRODUCT_TANK_CAPACITY = 4000;

    /**
     * <b>护目镜上「副产」那一行要不要出现</b> —— 口径 = <b>罐里有东西才显示</b>。
     * <p>判据放在纯类里：离线自测只跑得起纯类（不启动 FML），
     * 搬进本类后能拿 {@code showsByproductLine(0)} / {@code showsByproductLine(250)} 真的跑一遍。
     *
     * @param tankAmountMb 副产罐里现有的量（mB）
     * @return 该不该显示「副产」那一行
     */
    public static boolean showsByproductLine(int tankAmountMb) {
        return tankAmountMb > 0;
    }

    /**
     * 一次循环产出的<b>混合气总量</b>（mB）= 两个组分量之和。
     * <p>两个量由配方 JSON 给出（{@code anode_gas_amount} / {@code cathode_gas_amount}）。
     *
     * @param anodeGasAmount   阳极组分产量（mB）
     * @param cathodeGasAmount 阴极组分产量（mB）
     * @return 混合气总量（mB）
     */
    public static int mixtureAmount(int anodeGasAmount, int cathodeGasAmount) {
        return Math.max(0, anodeGasAmount) + Math.max(0, cathodeGasAmount);
    }

    /**
     * <b>本配方的成分表</b> —— 由「配方说出的两种气身份」×「配方说出的两个产量」
     * 归一成千分比。
     *
     * @param anodeGas       阳极组分气体（氯气 / 氧气）
     * @param anodeGasAmount 阳极组分产量（mB，来自配方 JSON）
     * @param cathodeGas     阴极组分气体（氢气）
     * @param cathodeGasAmount 阴极组分产量（mB，来自配方 JSON）
     * @return 千分比成分表（和恒为 1000）
     */
    public static ModFluids.GasComposition compositionOf(Fluid anodeGas, int anodeGasAmount,
                                                        Fluid cathodeGas, int cathodeGasAmount) {
        Map<ResourceLocation, Integer> amounts = new LinkedHashMap<>();
        putAmount(amounts, anodeGas, anodeGasAmount);
        putAmount(amounts, cathodeGas, cathodeGasAmount);
        return ModFluids.GasComposition.fromAmounts(amounts);
    }

    /** 把「流体 → mB」并进成分表；流体未注册（理论上不会）时跳过，不抛。 */
    private static void putAmount(Map<ResourceLocation, Integer> amounts, Fluid fluid, int mb) {
        if (fluid == null || mb <= 0) {
            return;
        }
        ResourceLocation id = BuiltInRegistries.FLUID.getKey(fluid);
        if (id != null) {
            amounts.merge(id, mb, Integer::sum);
        }
    }
}
