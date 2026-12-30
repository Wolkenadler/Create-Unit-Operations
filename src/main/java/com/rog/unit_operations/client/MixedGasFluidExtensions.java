/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.fluid.ModFluids;

import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.registries.DeferredHolder;

/**
 * <b>混合气 {@code mixed_gas} 专用的客户端流体扩展</b> —— 与其它流体唯一的区别：
 * 它<b>覆写 {@code getTintColor(FluidStack)}</b>，按该 stack 的成分现算颜色。
 *
 * <h2>🔴 为什么只有它覆写 tint</h2>
 * 纯气（氯 / 氢 / 氧 / 二氧化硫 / 三氧化硫）与全部溶液的颜色是<b>烤进 PNG 像素</b>的
 * （见 {@code 工具/gen_fluids_v2.py} 的 {@code RAMPS}）⇒ 它们用默认白（不染色）。
 * 混合气只有<b>一张中性灰阶贴图</b>要服务所有配比 ⇒ 颜色只能按成分现算。
 * <p>⇒ 父类 {@link UnitOperationsFluidExtensions} 不覆写 {@code getTintColor}；
 * 本子类只挂给 {@link ModFluids#MIXED_GAS_TYPE} <b>一个</b> FluidType
 * （见 {@link ClientSetup#onRegisterClientExtensions}）。
 *
 * <h2>🔴 算法不在这里</h2>
 * 这里只做一次转发，真值源是 {@link ModFluids#tintColorFor(FluidStack)}
 * （纯函数：按成分千分比加权混色的代表色 + 色度保底；无成分 / 未知 ⇒ 中性灰）。
 * <b>别在这里再写一份取色逻辑</b> —— 气瓶 / 储气罐 / 气瓶物品窗读的是同一个函数。
 */
public final class MixedGasFluidExtensions extends UnitOperationsFluidExtensions {

    /**
     * 按混合气的登记项造一份扩展。
     *
     * @param type 流体类型登记项（必须是 {@link ModFluids#MIXED_GAS_TYPE}）
     */
    public MixedGasFluidExtensions(DeferredHolder<FluidType, FluidType> type) {
        super(type);
    }

    /**
     * <b>按 {@code FluidStack} 现算的 tint</b> —— 转发到唯一真值源。
     *
     * @param stack 正在渲染的那一份混合气栈（可能带成分表）
     * @return {@code 0xAARRGGBB} 的 tint
     */
    @Override
    public int getTintColor(FluidStack stack) {
        return ModFluids.tintColorFor(stack);
    }
}
