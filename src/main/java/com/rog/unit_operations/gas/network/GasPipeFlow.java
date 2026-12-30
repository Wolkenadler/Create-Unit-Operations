/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>一条连接上的「流」</b>（Create {@code PipeConnection.Flow} 的换皮）。
 *
 * <p>{@link #fluid} 是整段 {@link FluidStack}（带 {@code gas_composition} 组件）；
 * {@link #complete} 一建流即真（搬运只看流是否入向；{@link #progress} 只给护目镜/渲染动画）。
 */
public final class GasPipeFlow {

    /** 入向：流体经这条连接<b>进入本格</b>；false = 经这条连接离开本格。 */
    public boolean inbound;

    /** 流体栈（整段搬运，组件随栈走）。 */
    public FluidStack fluid;

    /** 显示用进度 0..1（不参与搬运）。 */
    public float progress;

    /** 流是否已建立（建流即真；保留字段与 Create 同形）。 */
    public boolean complete;

    public GasPipeFlow(boolean inbound, FluidStack fluid) {
        this.inbound = inbound;
        this.fluid = fluid == null ? FluidStack.EMPTY : fluid;
        this.progress = 0.0F;
        this.complete = true;
    }

    public boolean isEmpty() {
        return fluid == null || fluid.isEmpty();
    }
}
