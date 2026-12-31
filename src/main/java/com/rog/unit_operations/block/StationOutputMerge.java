/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.List;

import net.minecraft.world.item.ItemStack;

/**
 * <b>工位产物格的纯合并工具</b> —— 只操作 {@code List<ItemStack>}，<b>不碰
 * {@code ItemStackHandler#insertItem}</b>。
 *
 * <h2>🔴 为什么不能直接用 {@code ItemStackHandler#insertItem}</h2>
 * 工位的输出格是一个 <b>只出不进</b> 的 {@code ItemStackHandler}：它的
 * {@link net.neoforged.neoforge.items.ItemStackHandler#isItemValid} 恒返回
 * {@code false}（挡漏斗 / 机械臂）。但 NeoForge 的 {@code insertItem} <b>第一步</b>
 * 就查 {@code isItemValid} ⇒ 机器自己内部塞产物也会被拒，
 * 「扣了料、产物却静默消失」。本类绕开那条入口，只做纯列表合并：
 * <ol>
 *   <li>与原物品 <b>同 item、同 components</b> 且未满的叠可以并；</li>
 *   <li>否则放进第一个空格；</li>
 *   <li>放不下就返回 {@code false}（调用方必须先 {@link #canFit} 干跑）。</li>
 * </ol>
 *
 * <p>本类没有 Level / TileEntity 依赖，因此可以在离线自测里用
 * {@code new ItemStack(Items.QUARTZ, n)} 直接断言行为。
 */
public final class StationOutputMerge {

    private StationOutputMerge() {
    }

    /**
     * 这叠产物能不能<b>整体</b>放进 {@code slots}（可能跨多个槽）。
     *
     * @param slots 输出格快照（可含空栈）
     * @param stack 要放的产物
     * @return 能全部放下为 {@code true}
     */
    public static boolean canFit(List<ItemStack> slots, ItemStack stack) {
        if (stack.isEmpty()) {
            return true;
        }
        int remaining = stack.getCount();
        int max = stack.getMaxStackSize();
        for (ItemStack slot : slots) {
            if (remaining <= 0) {
                return true;
            }
            if (slot.isEmpty()) {
                remaining -= max;
            } else if (ItemStack.isSameItemSameComponents(slot, stack)) {
                remaining -= Math.max(0, max - slot.getCount());
            }
        }
        return remaining <= 0;
    }

    /**
     * 把这叠产物并进 {@code slots}（<b>直接修改列表里的栈</b>）。
     *
     * <p>优先填同物品同组件且未满的槽，再占用空槽；不检查 {@code isItemValid}。
     *
     * @param slots 输出格快照（可含空栈；会被原地修改）
     * @param stack 要放的产物（**不**会修改它）
     * @return 是否全部放下
     */
    public static boolean merge(List<ItemStack> slots, ItemStack stack) {
        if (stack.isEmpty()) {
            return true;
        }
        int remaining = stack.getCount();
        int max = stack.getMaxStackSize();

        // ① 先把同物品同组件的未满槽填满（不浪费已占用的槽）。
        for (int i = 0; i < slots.size() && remaining > 0; i++) {
            ItemStack slot = slots.get(i);
            if (!slot.isEmpty()
                    && ItemStack.isSameItemSameComponents(slot, stack)
                    && slot.getCount() < max) {
                int move = Math.min(max - slot.getCount(), remaining);
                slot.grow(move);
                remaining -= move;
            }
        }
        // ② 再占用空槽。
        for (int i = 0; i < slots.size() && remaining > 0; i++) {
            if (slots.get(i).isEmpty()) {
                int move = Math.min(max, remaining);
                slots.set(i, stack.copyWithCount(move));
                remaining -= move;
            }
        }
        return remaining <= 0;
    }
}
