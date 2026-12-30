/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.research.ComputerCabinetRole;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;

/**
 * <b>计算柜（CPU）</b> —— 6 种单格机柜里<b>唯一</b>带外部指示灯 {@link #LIGHT}（0 绿 / 1 黄 / 2 红）
 * 方块态的机柜。
 *
 * <p>🔴 为什么要单独一个子类：{@code createBlockStateDefinition} 会在父类 {@code super(properties)}
 * 的 Block 构造器里被调用，那时 {@code ComputerCabinetBlock.role} 实例字段还没赋值（Java 先 super
 * 后初始化字段），所以基类不能依赖 {@code role} 决定是否加 LIGHT。这里覆写后无条件同时加 FACING
 * 与 LIGHT；默认态由父类构造器在 {@code role = CPU} 之后注册（FACING=NORTH、LIGHT=LIGHT_GREEN）。
 */
public class CpuCabinetBlock extends ComputerCabinetBlock {

    public CpuCabinetBlock(BlockBehaviour.Properties properties) {
        super(ComputerCabinetRole.CPU, properties);
    }

    @Override
    protected MapCodec<? extends ComputerCabinetBlock> codec() {
        return simpleCodec(CpuCabinetBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
        builder.add(LIGHT);
    }
}
