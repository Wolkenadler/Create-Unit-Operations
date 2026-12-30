/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas;

import net.neoforged.neoforge.fluids.capability.IFluidHandler;

/**
 * <b>我们自己的气体能力</b> —— 自建气体管网（P2 端点对接层）对外唯一的「谁交得出气」
 * 入口，与 {@link GasHandlers#GAS_HANDLER} 这个<b>我们自己的</b> {@code BlockCapability}
 * 配套使用。
 *
 * <h2>🔴 它和 Create 的流体能力是什么关系（隔离的真正落点）</h2>
 * 隔离<b>不</b>靠改方法名，靠的是 <b>能力（capability）对象本身</b>：
 * Create 的 {@code FluidPropagator.hasFluidCapability} 查的逐字是
 * {@code Capabilities.FluidHandler.BLOCK}；我们另开一个
 * {@code unit_operations:gas_handler}，Create <b>永远查不到</b>它。
 * ⇒ <b>凡是「我们自己的气」这一侧，一律只查 {@code GasHandlers.GAS_HANDLER}，
 * 绝不允许注册 / 查询 {@code Capabilities.FluidHandler.BLOCK}</b>
 * （见 {@code 思路-自建气体管网.md} §三-Q3、§4.1 的 C6/C7a/C8a）。
 *
 * <h2>🔴 为什么它 {@code extends IFluidHandler}（而不是另起一套方法名）</h2>
 * 我们的气本来就是 NeoForge 流体：成分挂在 {@code FluidStack} 的数据组件上
 * （{@code ModFluids.GAS_COMPOSITION}），{@code FluidAction} 的「先模拟后执行」两步式
 * 也正是全工程搬运守恒不变式的写法。另起一套平行的栈类型只能换来一整套改名，
 * <b>没有额外的隔离收益</b>（隔离在能力对象上，不在方法名上），却会把
 * {@code ModFluids} 的成分归一 / 各端点罐的实现全部翻一遍。
 * ⇒ 本接口 = <b>「这是我们自己的气」的标记 + NeoForge 流体栈语义的复用</b>。
 * <p>⚠️ 反过来要记牢：一个 {@code GasHandler} 实例<b>仍然</b>是一个
 * {@code IFluidHandler} 实例 —— 所以「有没有把它登记到
 * {@code Capabilities.FluidHandler.BLOCK} 上」才是唯一要紧的事，
 * <b>登记面必须逐个核对</b>（这正是判据 C6/C7a 存在的理由）。
 *
 * @see GasHandlers 能力对象 + {@code IFluidHandler → GasHandler} 的适配器
 * @see com.rog.unit_operations.block.GasConnection 连接层唯一的真值点（查的就是本能力）
 */
public interface GasHandler extends IFluidHandler {
}
