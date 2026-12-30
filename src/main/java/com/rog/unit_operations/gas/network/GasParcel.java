/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

/**
 * <b>整段搬运的值语义模型 —— 纯类、零 MC import</b>。
 *
 * <p>运行期搬的是 NeoForge {@code FluidStack}（{@code copyWithAmount} 原样保留
 * {@code gas_composition} 组件）；本类是同一条不变式的离线可测镜像：
 * {@link #copyWithAmount(int)} 只改量、不改流体 id 与成分签名，
 * {@link #isSameFluidSameComponents(GasParcel)} 同时比对流体 id 与成分签名
 * （对应 {@code FluidStack.isSameFluidSameComponents}）。
 */
public final class GasParcel {

    private final String fluidId;
    private final String composition;
    private final int amount;

    public GasParcel(String fluidId, String composition, int amount) {
        if (fluidId == null || fluidId.isEmpty()) {
            throw new IllegalArgumentException("fluidId 不能为空");
        }
        this.fluidId = fluidId;
        this.composition = composition == null ? "" : composition;
        this.amount = Math.max(0, amount);
    }

    public String fluidId() {
        return fluidId;
    }

    public String composition() {
        return composition;
    }

    public int amount() {
        return amount;
    }

    public boolean isEmpty() {
        return amount <= 0;
    }

    /** 只改量，流体 id 与成分组件原样保留（{@code FluidStack.copyWithAmount} 同义）。 */
    public GasParcel copyWithAmount(int newAmount) {
        return new GasParcel(fluidId, composition, newAmount);
    }

    /** 同流体且同成分才可合并（{@code FluidStack.isSameFluidSameComponents} 同义）。 */
    public boolean isSameFluidSameComponents(GasParcel other) {
        return other != null
                && fluidId.equals(other.fluidId)
                && composition.equals(other.composition);
    }

    @Override
    public String toString() {
        return fluidId + amount + "[" + composition + "]";
    }
}
