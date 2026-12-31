/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>池子一类的「气源」</b> —— 池子把气积在自己肚子里，
 * <b>顶面不暴露任何 {@code FluidHandler} 能力</b>；认识它的只有<b>气体收集室</b>。
 *
 * <h2>🔴 为什么要有这个接口（用户 2026-10-03 裁定）</h2>
 * 用户原话「<b>气体从两池收集只能用气体收集室，不然不是白做了吗</b>」。
 * Create 的管道是<b>按能力找对象</b>的（邻居 {@code hasFluidCapability} 就长臂接上去）
 * ⇒ 只要池子顶面挂了 {@code Capabilities.FluidHandler.BLOCK}，管道就<b>直接接上池子</b>，
 * 收集室被绕过、白做。
 * <p>⇒ 正确形态：<b>池子顶面不暴露任何流体能力</b>，气只积在池子内部；
 * 收集室认这个接口、主动来抽。管道够不着池子（它只看能力）。
 *
 * <h2>🔴 契约已冻结，不许改名 / 改签名</h2>
 * 另一个 agent（气体收集室那一摊）按这两个方法名写死调用。
 *
 * @see com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity
 * @see com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity
 */
public interface GasSource {

    /**
     * 当前积的气（<b>只读快照</b>；没有则 {@link FluidStack#EMPTY}）。
     *
     * <p>🔸 返回的 {@code FluidStack} 可能带数据组件（混合气的成分表，见
     * {@code ModFluids.GasComposition}）——调用方<b>不必</b>理解组件，
     * 原样搬运即可（Create 的管网与 NeoForge 的罐都按
     * {@code isSameFluidSameComponents} 认栈，组件会跟着走）。
     *
     * @return 池内气体的只读快照；空池返回 {@link FluidStack#EMPTY}
     */
    FluidStack peekGas();

    /**
     * 从池内抽走最多 {@code maxAmount} mB，返回<b>实际抽到</b>的那一份。
     *
     * @param maxAmount 最多抽多少 mB
     * @return 实际抽到的气；池空 / {@code maxAmount <= 0} 返回 {@link FluidStack#EMPTY}
     */
    FluidStack drainGas(int maxAmount);
}
