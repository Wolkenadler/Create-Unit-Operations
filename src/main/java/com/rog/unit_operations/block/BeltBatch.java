/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>传送带上整叠物品的批处理口径</b> —— 一次配方只加工 1 件。
 *
 * <h2>🔴 为什么必须拆</h2>
 * Create 的 {@code TransportedItemStack.stack} 可能是 count &gt; 1 的整叠
 * （7 片硅片、8 片钝化晶圆 …）。若完成时把整叠一次性替换成「一份产物」，
 * 其余 6 / 7 件就被吞掉了。正确口径是 <b>1 件做一次配方</b>：
 * <ul>
 *   <li>取 1 件当 subject 算产物 / 掷骰 / 扣 1 份辅料 / 扣 1 点芯片耐久；</li>
 *   <li>余数 {@code count - 1} 用 {@code convertToAndLeaveHeld} 留在带上；</li>
 *   <li>下一 tick 继续处理余数（配合 {@code beltActive = true}）。</li>
 * </ul>
 *
 * <p>本类无 {@code net.minecraft} import ⇒ 离线自测可直接断言
 * 1 / 8 / 12 件的拆分与余数。
 */
public final class BeltBatch {

    private BeltBatch() {
    }

    /**
     * 这一叠是否需要拆分（count &gt; 1）。
     *
     * @param count 带上那一叠的数量
     * @return 需要拆分为 {@code true}
     */
    public static boolean needsSplit(int count) {
        return count > 1;
    }

    /**
     * 本次配方实际消化的件数（有料就 1 件，空叠 0 件）。
     *
     * @param count 带上那一叠的数量
     * @return 0 或 1
     */
    public static int processedCount(int count) {
        return count > 0 ? 1 : 0;
    }

    /**
     * 本此配方后留在带上的余数。
     *
     * @param count 带上那一叠的数量
     * @return {@code max(0, count - 1)}
     */
    public static int remainderCount(int count) {
        return Math.max(0, count - 1);
    }
}
