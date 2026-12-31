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
 * <b>{@code item_input_port}</b> —— 多方块机器的物品输入口。
 *
 * <p>只暴露控制器的<b>输入槽</b>（槽 0）：外部可 {@code insertItem}、
 * {@code extractItem} 恒返回空。语义真值表在
 * {@link com.rog.unit_operations.multiblock.ItemPortSemantics}，能力 provider 在
 * {@code ModBlockCapabilities}。
 *
 * <p>🔴 不要把它做成「六面都能进」—— 端口嵌在机体表面，朝外那一面
 * （{@link #FACING}）才是玩家 / 漏斗该接的面。从机体内部能塞料等于端口形同虚设。
 */
public class ItemInputPortBlock extends MachineItemPortBlock {

    public ItemInputPortBlock(BlockBehaviour.Properties properties) {
        super(properties, MachineRole.ITEM_IN);
    }

    @Override
    protected MapCodec<? extends ItemInputPortBlock> codec() {
        return simpleCodec(ItemInputPortBlock::new);
    }
}
