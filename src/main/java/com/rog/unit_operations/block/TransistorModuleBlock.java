/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;

/**
 * <b>晶体管计算机的 6 种机柜模块方块（结构件）</b> —— 纯立方体 + 水平朝向，无 BE。
 *
 * <p>六种共用本类，仅方块 id / 贴图不同（在 {@code ModTransistorBlocks} 里各注册一次）：
 * <ul>
 *   <li>{@code transistor_cpu_cabinet} / {@code transistor_storage_cabinet} /
 *       {@code transistor_tape_drive} / {@code transistor_psu_cabinet} /
 *       {@code transistor_card_reader} / {@code transistor_cooling_fan}。</li>
 * </ul>
 *
 * <h2>朝向口径（与小型机模块一致）</h2>
 * <ul>
 *   <li>放下时正面朝玩家：{@code FACING = context.getHorizontalDirection().getOpposite()}；</li>
 *   <li>模型正面 = {@code north} 面；blockstate 的 y 旋转：north=0 / east=90 / south=180 / west=270；</li>
 *   <li>核心 spec（{@code TransistorComputerLayout}）要求全部 6 种模块 {@code FACING=SOUTH}；
 *       放反不成型（与第四代 23 台同一口径）。</li>
 * </ul>
 * <p>无 BE、无 ticker、不存状态；物品只能从读卡机位置的两个标准端口进出（能力在控制器 BE）。
 */
public class TransistorModuleBlock extends Block {

    /** 正面朝向（朝外那一面 = 模型正面）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /**
     * @param properties 方块属性（金属机件口径：石级硬度 / 需镐 / 金属声 / 活塞推不动）
     */
    public TransistorModuleBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends TransistorModuleBlock> codec() {
        return simpleCodec(TransistorModuleBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }
}
