/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.multiblock.MachineRole;

import net.minecraft.world.level.block.state.BlockBehaviour;

/**
 * <b>{@code item_output_port}</b> —— 多方块机器的物品输出口。
 *
 * <p>只暴露控制器的<b>输出槽</b>（槽 1）：外部可 {@code extractItem}、
 * {@code insertItem} 原样退回。语义真值表在
 * {@link com.rog.unit_operations.multiblock.ItemPortSemantics}。
 *
 * <p>🔴 输出口拒绝插入不是可选项：否则漏斗会把「要取走的产物」当成缓存，
 * 甚至把原料反向塞进输出槽，机器的产物槽就变成第二个输入槽。
 */
public class ItemOutputPortBlock extends MachineItemPortBlock {

    public ItemOutputPortBlock(BlockBehaviour.Properties properties) {
        super(properties, MachineRole.ITEM_OUT);
    }

    @Override
    protected MapCodec<? extends ItemOutputPortBlock> codec() {
        return simpleCodec(ItemOutputPortBlock::new);
    }
}
