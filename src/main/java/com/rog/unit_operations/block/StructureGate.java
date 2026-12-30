/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>运行期「结构门」</b> —— 未成型的竖炉不加工，其它 17 站恒放行。
 *
 * <h2>🔴 为什么单独一个纯类</h2>
 * 门要同时被三条路径问：传送带（{@code findBeltRecipe}）、置物台
 * （{@code processDepotItem}）、手动推进（{@code tickServer}）。
 * 把判据写成一个<b>纯函数</b>（零 {@code net.minecraft} import）⇒ 19 站 × 4 种
 * {@code (formed, validated)} 组合都能离线穷举（自测第 101 组）。
 *
 * <h2>🔴 门不是配方条件</h2>
 * 配方 JSON 原样保留（不新增 {@code requires_structure}）。JEI 仍显示配方，
 * 玩家在未成型机器上「放得进料、但机器不跑」—— 这是刻意的（设计稿 §5.1）。
 *
 * <h2>🔴 允许预装料 / 接电</h2>
 * 门只拦「加工推进」。{@code insertOne}（右键塞料）与 {@code extractOutputsTo}
 * （取产物）<b>不加门</b>：成型后机器自动开始跑。
 *
 * @see VerticalFurnaceLayout 两台竖炉的布局引擎
 */
public final class StructureGate {

    private StructureGate() {
    }

    /**
     * 这个工位是不是「结构检测式多方块」。
     *
     * @return 只有 {@link StationKind#ZONE_REFINER} / {@link StationKind#CRYSTAL_PULLER}
     */
    public static boolean requiresStructure(StationKind kind) {
        return kind != null && kind.requiresStructure();
    }

    /**
     * <b>这一 tick 能不能加工</b>。
     * <ul>
     *   <li>非结构站 ⇒ 恒 {@code true}（其余 17 站行为一个字不变）；</li>
     *   <li>结构站 ⇒ 必须 {@code formed && validated}
     *       （{@code validated == false} = 载入后还没得到一次结论性结果，暂停加工，
     *       避免用旧缓存跑料）。</li>
     * </ul>
     *
     * @param kind      工位种类（{@code null} = 方块已被换掉，按放行处理）
     * @param formed    结构是否成型
     * @param validated 载入后是否已得到一次结论性判定
     */
    public static boolean canProcess(StationKind kind, boolean formed, boolean validated) {
        return !requiresStructure(kind) || (formed && validated);
    }

    /**
     * <b>泛化口径</b>：调用方已经知道「本机是否需要结构」时用这个重载。
     * <p>2026-11-26 全机实装后，{@code ProcessStationBlockEntity} 的 19 个工位
     * 全部需要结构（17 站走 {@code MachineSpec}，两台竖炉走旧布局），
     * 但 {@link StationKind#requiresStructure()} 仍只标两台竖炉（第 101 组钉住）。
     *
     * @param requires  本机是否需要结构
     * @param formed    结构是否成型
     * @param validated 载入后是否已得到一次结论性判定
     */
    public static boolean canProcess(boolean requires, boolean formed, boolean validated) {
        return !requires || (formed && validated);
    }
}
