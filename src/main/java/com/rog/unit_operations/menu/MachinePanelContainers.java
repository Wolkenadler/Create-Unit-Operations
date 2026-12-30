/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.IItemHandlerModifiable;

/**
 * <b>把 BE 已有的 {@code IItemHandler} 包成菜单 {@code Container}</b> ——
 * 不复制库存、不绕过 BE 的 {@code onContentsChanged}（写回走 handler 自己，
 * 再由回调标脏 / 同步）。只为 {@code Slot} 而存在，因此不把 BE 本身实现成
 * {@code Container}（不额外打开漏斗入口）。
 */
public final class MachinePanelContainers {

    private MachinePanelContainers() {
    }

    /**
     * @param handler   BE 的库存（任何 {@link IItemHandlerModifiable}，如 ItemStackHandler / SmartInventory）
     * @param onChanged 写后回调（通常 {@code be::setChanged}）
     * @return 菜单可用的最小 {@link Container} 视图
     */
    public static Container of(IItemHandlerModifiable handler, Runnable onChanged) {
        return new HandlerContainer(handler, onChanged);
    }

    /**
     * 两段库存拼成一个按索引连续寻址的视图（输入在前、输出在后）。
     *
     * @param first     前段（槽 0..first.getSlots()-1）
     * @param second    后段
     * @param onChanged 写后回调
     */
    public static Container ofPair(IItemHandlerModifiable first, IItemHandlerModifiable second,
                                   Runnable onChanged) {
        return new PairContainer(first, second, onChanged);
    }

    private static final class PairContainer implements Container {

        private final IItemHandlerModifiable first;
        private final IItemHandlerModifiable second;
        private final Runnable onChanged;

        PairContainer(IItemHandlerModifiable first, IItemHandlerModifiable second,
                      Runnable onChanged) {
            this.first = first;
            this.second = second;
            this.onChanged = onChanged == null ? () -> { } : onChanged;
        }

        private IItemHandlerModifiable part(int slot) {
            return slot < this.first.getSlots() ? this.first : this.second;
        }

        private int local(int slot) {
            return slot < this.first.getSlots() ? slot : slot - this.first.getSlots();
        }

        @Override
        public int getContainerSize() {
            return this.first.getSlots() + this.second.getSlots();
        }

        @Override
        public boolean isEmpty() {
            for (int i = 0; i < getContainerSize(); i++) {
                if (!getItem(i).isEmpty()) {
                    return false;
                }
            }
            return true;
        }

        @Override
        public ItemStack getItem(int slot) {
            if (slot < 0 || slot >= getContainerSize()) {
                return ItemStack.EMPTY;
            }
            return part(slot).getStackInSlot(local(slot));
        }

        @Override
        public ItemStack removeItem(int slot, int amount) {
            if (slot < 0 || slot >= getContainerSize()) {
                return ItemStack.EMPTY;
            }
            IItemHandlerModifiable h = part(slot);
            int i = local(slot);
            if (h instanceof IItemHandler ext) {
                return ext.extractItem(i, amount, false);
            }
            ItemStack cur = h.getStackInSlot(i);
            if (cur.isEmpty()) {
                return ItemStack.EMPTY;
            }
            ItemStack taken = cur.copyWithCount(Math.min(amount, cur.getCount()));
            h.setStackInSlot(i, cur.getCount() <= amount ? ItemStack.EMPTY
                    : cur.copyWithCount(cur.getCount() - amount));
            return taken;
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            ItemStack cur = getItem(slot);
            if (cur.isEmpty()) {
                return ItemStack.EMPTY;
            }
            setItem(slot, ItemStack.EMPTY);
            return cur;
        }

        @Override
        public void setItem(int slot, ItemStack stack) {
            if (slot < 0 || slot >= getContainerSize()) {
                return;
            }
            part(slot).setStackInSlot(local(slot), stack);
        }

        @Override
        public void setChanged() {
            this.onChanged.run();
        }

        @Override
        public boolean stillValid(Player player) {
            return true;
        }

        @Override
        public void clearContent() {
            for (int i = 0; i < getContainerSize(); i++) {
                setItem(i, ItemStack.EMPTY);
            }
        }
    }

    private static final class HandlerContainer implements Container {

        private final IItemHandlerModifiable handler;
        private final Runnable onChanged;

        HandlerContainer(IItemHandlerModifiable handler, Runnable onChanged) {
            this.handler = handler;
            this.onChanged = onChanged == null ? () -> { } : onChanged;
        }

        @Override
        public int getContainerSize() {
            return this.handler.getSlots();
        }

        @Override
        public boolean isEmpty() {
            for (int i = 0; i < this.handler.getSlots(); i++) {
                if (!this.handler.getStackInSlot(i).isEmpty()) {
                    return false;
                }
            }
            return true;
        }

        @Override
        public ItemStack getItem(int slot) {
            return this.handler.getStackInSlot(slot);
        }

        @Override
        public ItemStack removeItem(int slot, int amount) {
            if (this.handler instanceof IItemHandler ext) {
                return ext.extractItem(slot, amount, false);
            }
            ItemStack cur = this.handler.getStackInSlot(slot);
            if (cur.isEmpty()) {
                return ItemStack.EMPTY;
            }
            ItemStack taken = cur.copyWithCount(Math.min(amount, cur.getCount()));
            ItemStack left = cur.getCount() <= amount ? ItemStack.EMPTY : cur.copyWithCount(cur.getCount() - amount);
            this.handler.setStackInSlot(slot, left);
            return taken;
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            ItemStack cur = this.handler.getStackInSlot(slot);
            if (cur.isEmpty()) {
                return ItemStack.EMPTY;
            }
            this.handler.setStackInSlot(slot, ItemStack.EMPTY);
            return cur;
        }

        @Override
        public void setItem(int slot, ItemStack stack) {
            this.handler.setStackInSlot(slot, stack);
        }

        @Override
        public void setChanged() {
            this.onChanged.run();
        }

        @Override
        public boolean stillValid(Player player) {
            return true;
        }

        @Override
        public void clearContent() {
            for (int i = 0; i < this.handler.getSlots(); i++) {
                this.handler.setStackInSlot(i, ItemStack.EMPTY);
            }
        }
    }
}
