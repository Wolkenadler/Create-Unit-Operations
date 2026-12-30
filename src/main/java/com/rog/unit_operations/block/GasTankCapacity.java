/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>储气这两支的容量口径的「唯一真相源」（纯类，零 import）</b> ——
 * 与 {@link GasShapes} / {@code MachineShapes} / {@code PoolGeometry} 同一口径：
 * 一个 {@code net.minecraft} 的 import 都没有，于是离线自测（{@code UnitOperationsSelfTest}）
 * 能<b>直接加载它</b>并断言数值，不必把 4000 抄进断言里。
 *
 * <h2>🔴 为什么单开一个纯类，而不是把 4000 写在 BE 里</h2>
 * <ol>
 *   <li><b>4000 是用户拍板的口径</b>（Create 默认 8000/格）—— 它必须有一条
 *       <b>能注入即红</b>的离线锚点：改这里的 {@link #PER_BLOCK}，自测第 32 组必红；</li>
 *   <li>储气罐（方块）与气瓶（方块形态）两处共用「本模组的气体计量口径」，
 *       写两份就是给「漂移」留位置。</li>
 * </ol>
 *
 * <h2>🔴 只对我们的罐/瓶生效，不动 Create 的 config</h2>
 * Create {@code FluidTankBlockEntity} 的每格容量来自 <b>static</b>
 * {@code getCapacityMultiplier()}（默认 {@code fluidTankCapacity=8} 桶 = 8000 mB）。
 * 它是静态绑定，子类「覆盖」不生效（核实文档 §一.6 路 C 行不通）。
 * ⇒ 旧实现是靠<b>实例方法覆盖</b>（覆盖 {@code createInventory()} /
 * {@code applyFluidTankSize(int)} / {@code getTankSize(int)} / {@code read}）把那
 * 8000 掰回 4000 的；<b>2026-10-06（P6）自建 BE 之后，那四处覆盖整段消失</b> ——
 * {@code GasTankBlockEntity} 的容量<b>原生</b>就是
 * {@link #total}({@link GasTankMerge#cellCount})。Create 自己的铜罐仍是 8000/格。
 *
 * @see GasTankBlockEntity 把这套口径落到储气罐上
 * @see GasBottleBlockEntity 用 {@link #BOTTLE} 作气瓶方块形态的容量
 */
public final class GasTankCapacity {

    /** 工具类，不许实例化。 */
    private GasTankCapacity() {
    }

    /**
     * <b>储气罐每格容量（mB）</b> —— 用户拍板：单格 4000，容量 = 4000 × 格数。
     * <p>Create 默认是 8000/格；我们<b>只改自己的罐</b>，不改 Create 的 config。
     * <p>合并形状（Create 硬约束）：底面 1×1 / 2×2 / 3×3 的正方形棱柱、只能沿 Y 长高
     * ⇒ 2×2×2 = 8 格 = <b>32000 mB</b>，3×3×3 = 27 格 = <b>108000 mB</b>。
     */
    public static final int PER_BLOCK = 4000;

    /** <b>气瓶（方块形态 / 物品形态）容量（mB）</b> —— 用户拍板：一桶当量 1000。 */
    public static final int BOTTLE = 1000;

    /**
     * 容量 = 格数 × {@link #PER_BLOCK}。
     *
     * @param blocks 格数（单格 1 / 2×2×2 = 8 / 3×3×3 = 27）
     * @return 总容量（mB）
     */
    public static int total(int blocks) {
        return blocks * PER_BLOCK;
    }
}
