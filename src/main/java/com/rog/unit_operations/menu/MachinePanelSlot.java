/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import java.util.function.Predicate;

import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;

import net.minecraft.world.Container;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

/**
 * <b>机器面板槽位</b> —— 只按角色加 {@code mayPlace} 门控。
 *
 * <p>规则与 19 工位一致：输入槽接受任意物品、输出槽一律拒放（只能取）；
 * 电解池的两极槽只收对应电极物品（与 BE 的 {@code insertElectrode} 同一口径）；
 * 机床刀头槽（{@link Role#TOOL}）只收本机刀头（车床 = 车刀 / 铣床 = 铣刀）。
 */
public class MachinePanelSlot extends Slot {

    /** 槽位角色。 */
    public enum Role {
        /** 输入槽：可放可拿（快速转移只从玩家背包进这里）。 */
        INPUT,
        /** 输出槽：拒放（只能取出 / 快速转移出去）。 */
        OUTPUT,
        /** 电解池阳极槽。 */
        ANODE,
        /** 电解池阴极槽。 */
        CATHODE,
        /** 机床刀头槽：只收本机刀头（谓词由菜单传入）。 */
        TOOL
    }

    private final Role role;
    /** TOOL 角色的准入谓词（其它角色忽略）。 */
    private final Predicate<ItemStack> toolPredicate;

    public MachinePanelSlot(Container container, int slot, Role role, int x, int y) {
        this(container, slot, role, x, y, null);
    }

    public MachinePanelSlot(Container container, int slot, Role role, int x, int y,
                            Predicate<ItemStack> toolPredicate) {
        super(container, slot, x, y);
        this.role = role;
        this.toolPredicate = toolPredicate;
    }

    @Override
    public boolean mayPlace(ItemStack stack) {
        if (stack.isEmpty()) {
            return true;
        }
        return switch (this.role) {
            case INPUT -> true;
            case OUTPUT -> false;
            case ANODE -> ElectrolysisCellBlockEntity.isAnodeItem(stack);
            case CATHODE -> ElectrolysisCellBlockEntity.isCathodeItem(stack);
            case TOOL -> this.toolPredicate != null && this.toolPredicate.test(stack);
        };
    }
}
