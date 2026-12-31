/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>运行期「结构门」</b> —— 未成型的多方块不加工。
 *
 * <h2>🔴 为什么单独一个纯类</h2>
 * 门要同时被多条路径问：传送带（{@code findBeltRecipe}）、置物台
 * （{@code processDepotItem}）、手动推进（{@code tickServer}）。
 * 把判据写成一个<b>纯函数</b>（零 {@code net.minecraft} import）⇒
 * 各种 {@code (formed, validated)} 组合都能离线穷举。
 *
 * <h2>🔴 门不是配方条件</h2>
 * 配方 JSON 原样保留（不新增 {@code requires_structure}）。JEI 仍显示配方，
 * 玩家在未成型机器上「放得进料、但机器不跑」—— 这是刻意的（设计稿 §5.1）。
 *
 * <h2>🔴 允许预装料 / 接电</h2>
 * 门只拦「加工推进」。{@code insertOne}（右键塞料）与 {@code extractOutputsTo}
 * （取产物）<b>不加门</b>：成型后机器自动开始跑。
 *
 */
public final class StructureGate {

    private StructureGate() {
    }

    /**
     * <b>这一 tick 能不能加工</b>。
     * <ul>
     *   <li>不需要结构检测的站 ⇒ 恒 {@code true}；</li>
     *   <li>结构站 ⇒ 必须 {@code formed && validated}（{@code validated == false} =
     *       载入后还没得到一次结论性结果，暂停加工，避免用旧缓存跑料）。</li>
     * </ul>
     *
     * @param requires  本机是否需要结构
     * @param formed    结构是否成型
     * @param validated 载入后是否已得到一次结论性判定
     */
    public static boolean canProcess(boolean requires, boolean formed, boolean validated) {
        return !requires || (formed && validated);
    }
}
