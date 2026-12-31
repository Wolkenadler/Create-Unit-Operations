/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.fluid.ModFluids;

import net.minecraft.resources.ResourceLocation;
import net.neoforged.neoforge.client.extensions.common.IClientFluidTypeExtensions;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.registries.DeferredHolder;

/**
 * <b>一种自建流体在客户端的贴图口径</b> —— 把 {@link ModFluids#CLIENT_TYPES} 里的一条
 * 变成 NeoForge 认得的扩展对象。
 *
 * <h2>🔴 它补的是哪条断裂</h2>
 * 不挂扩展时 {@code IClientFluidTypeExtensions.DEFAULT} 的
 * {@code getStillTexture()} / {@code getFlowingTexture()} <b>都返回 {@code null}</b>
 * ⇒ {@code FluidSpriteCache} 拿它当不可变 Map 的键 ⇒ NPE ⇒ 区块重建崩溃
 * （<b>不是</b>紫黑格）。
 *
 * <h2>🔴 权威入口是无参那两个</h2>
 * 带 {@code FluidStack} / {@code FluidState} 的重载都默认委托给无参版本
 * ⇒ 只覆写无参那两个，两条路一起通。
 *
 * <h2>🔴 本类<b>不</b>覆写 {@code getTintColor}</h2>
 * 纯气 / 溶液的颜色<b>烤进 PNG</b> ⇒ 必须用默认白（= 不染色）。
 * 只有混合气需要按成分现算颜色 —— 那条覆盖在<b>子类</b>
 * {@link MixedGasFluidExtensions} 上，<b>只挂给 mixed_gas 一个 FluidType</b>
 * （用户口径「只给 mixed_gas 的 FluidType；单气体不 tint」）。在基类里覆写
 * {@code getTintColor} 会让所有流体都走一遍 tint 逻辑，是两本账的开端。
 *
 * <h2>🔴 为什么这个类可以活在 {@code client/} 包里</h2>
 * 它 import 了 {@code neoforge.client.*}，只许被 {@link ClientSetup} 直接引用。
 */
public class UnitOperationsFluidExtensions implements IClientFluidTypeExtensions {

    private final ResourceLocation still;
    private final ResourceLocation flowing;

    /**
     * 按一条流体登记项造一份扩展。
     *
     * <p>🔴 路径不在这里拼 —— 拼的活是 {@link ModFluids.FluidTexture#of} 的。
     *
     * @param type 流体类型登记项
     */
    public UnitOperationsFluidExtensions(DeferredHolder<FluidType, FluidType> type) {
        ModFluids.FluidTexture texture = ModFluids.FluidTexture.of(type);
        this.still = texture.still();
        this.flowing = texture.flowing();
    }

    /** @return 静止（源）流体的贴图 —— 权威入口。 */
    @Override
    public ResourceLocation getStillTexture() {
        return this.still;
    }

    /** @return 流动流体的贴图 —— 权威入口。 */
    @Override
    public ResourceLocation getFlowingTexture() {
        return this.flowing;
    }
}
