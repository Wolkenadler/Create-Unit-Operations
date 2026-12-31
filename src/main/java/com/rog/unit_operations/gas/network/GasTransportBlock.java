/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import net.minecraft.core.Direction;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>气体输运件（管 / 阀 / 泵 / 将来的智能管）的共同接口</b> —— 与 Create 的
 * {@code FluidTransportBehaviour} 同形，但由我们自己的方块实现、零 Create 依赖。
 *
 * <ul>
 *   <li>{@link #canHaveFlowToward} —— 这一面能不能过流（= 该面有没有「接口臂」）；</li>
 *   <li>{@link #canPullFluidFrom} —— 过滤门（管 / 泵恒 true；阀 = {@code ENABLED}；
 *       智能管 = 过滤匹配）。<b>两侧都生效</b>（Create {@code SmartPipeBehaviour} 同口径）。</li>
 * </ul>
 */
public interface GasTransportBlock {

    /** 该面能不能过流（不是连接臂的物理判断，而是「该面是否是输运件的开口面」）。 */
    boolean canHaveFlowToward(BlockState state, Direction side);

    /** 允许从这个方向抽/放这种流体吗（默认全部放行）。空栈必须放行（避免卡死收尾）。 */
    default boolean canPullFluidFrom(FluidStack stack, BlockState state, Direction side) {
        return true;
    }

    /**
     * <b>带 BE 上下文的过滤门</b>（第 2 期智能气体管接入点）：过滤条件存在 BE 字段里
     * （阀是方块态 {@code ENABLED}，纯方块层就能答；智能管的过滤气种是 BE 的 NBT 字段）
     * ⇒ {@link GasTransportState} 调这一重载，把 {@code owner} 交给方块。
     * 默认转发到无 BE 的 {@link #canPullFluidFrom(FluidStack, BlockState, Direction)}
     * ⇒ 管 / 阀 / 泵一行不用改。
     */
    default boolean canPullFluidFrom(BlockEntity owner, FluidStack stack, BlockState state,
                                     Direction side) {
        return canPullFluidFrom(stack, state, side);
    }
}
