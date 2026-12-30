/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import java.util.function.Predicate;

/**
 * <b>Create {@code FlowSource.provideFluid(Predicate)} 的两步 + 遍历罐语义 —— 纯类</b>。
 *
 * <ol>
 *   <li>先 {@code drain(1, SIMULATE)} 试探；结果过谓词 ⇒ 直接返回它；</li>
 *   <li>否则<b>遍历 {@code getTanks()}</b>：挑第一个非空且过谓词的罐，
 *       {@code copy + setAmount(1)} 交给 {@code drain(FluidStack, SIMULATE)} 返回；</li>
 *   <li>都没有 ⇒ 空。</li>
 * </ol>
 * 第 2 步就是「智能管过滤气种 / 混合气时能跳过 1 号罐选到 2 号罐」的机制
 * （前提：容器 {@code drain(FluidStack)} 按 {@code isSameFluidSameComponents} 逐罐匹配）。
 */
public final class GasProvideRules {

    private GasProvideRules() {
    }

    /** 对流体栈容器的最小抽象（零 MC 类型；运行期用 {@code FluidStack} 实现）。 */
    public interface Tanks<T> {
        int tankCount();
        T fluidInTank(int tank);
        boolean isEmpty(T stack);
        T empty();
        T copyWithAmount(T stack, int amount);
        /** {@code handler.drain(maxAmount, SIMULATE)} */
        T drainAmount(int maxAmount);
        /** {@code handler.drain(resource, SIMULATE)}（按成分匹配选罐） */
        T drainStack(T resource);
    }

    public static <T> T provideFluid(Tanks<T> tanks, Predicate<T> extractionPredicate) {
        T immediate = tanks.drainAmount(1);
        if (extractionPredicate.test(immediate)) {
            return immediate;
        }
        for (int i = 0; i < tanks.tankCount(); i++) {
            T contained = tanks.fluidInTank(i);
            if (tanks.isEmpty(contained)) {
                continue;
            }
            if (!extractionPredicate.test(contained)) {
                continue;
            }
            T toExtract = tanks.copyWithAmount(contained, 1);
            return tanks.drainStack(toExtract);
        }
        return tanks.empty();
    }
}
