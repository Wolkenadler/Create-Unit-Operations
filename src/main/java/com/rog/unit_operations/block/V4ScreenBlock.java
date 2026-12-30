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
 * <b>第四代通用件「控制屏面板」{@code v4_screen} —— 整块 + 水平四向朝向</b>。
 *
 * <h2>为什么单独给 v4_screen 一个方块类</h2>
 * <p>v4 通用件里其余 38 件都是无属性的整块（物品栏 / 放置都不用转），但控制屏是
 * 晶体管计算机（154 格屏墙）与小型机（2 格控制屏）的结构格：原来单变体模型把
 * CRT 画在 north / south 面，整机转到东 / 西朝向后屏墙就转成了空白钢面。
 * 2026-12-28 起本类补上 {@link HorizontalDirectionalBlock#FACING} 四向水平朝向，
 * blockstate 用 {@code y: 0/90/180/270} 旋转同一份既有模型（不新增贴图 / 模型）。
 *
 * <h2>朝向口径</h2>
 * <ul>
 *   <li>正面（CRT 画面）= 方块水平朝向 {@code FACING}；放下时正面朝玩家：
 *       {@code context.getHorizontalDirection().getOpposite()}；</li>
 *   <li>模型 north / south 面都是 CRT（两张贴图逐字节相同），east / west / up 是钢面、
 *       down 是暗面 ⇒ {@code facing=north} 与 {@code facing=south} 视觉相同、
 *       {@code facing=east} 与 {@code facing=west} 视觉相同；</li>
 *   <li>默认态 {@code FACING=SOUTH}：<b>旧存档迁移</b> —— 加属性前放下的屏没有
 *       {@code facing}，读档时按方块默认态补齐 ⇒ 旧存档统一变成 {@code facing=south}
 *       （与旧单变体模型曾画在 north/south 的画面一致）。旧机器按整机朝向旋转后的
 *       {@code v4_screen} 格子校验走 {@code MachineCell.acceptedFacingMask} 容忍四向，
 *       不会因为旧存档而散架；新放置 / 蓝图 / 虚影都会写入旋转后的正确朝向。</li>
 * </ul>
 * <p>无 BlockEntity、无 ticker、无网络包；{@link #codec()} 用 {@code simpleCodec}。
 */
public class V4ScreenBlock extends Block {

    /** 水平四向朝向（与 {@code BlockStateProperties.HORIZONTAL_FACING} 同一属性实例）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /**
     * @param properties 方块属性（与其余 v4 通用件共用 {@code ModV4Blocks.properties()}）
     */
    public V4ScreenBlock(BlockBehaviour.Properties properties) {
        super(properties);
        // 默认态 = SOUTH：旧存档无 facing 属性时解析到默认态，画面与旧单变体模型一致
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.SOUTH));
    }

    @Override
    protected MapCodec<? extends V4ScreenBlock> codec() {
        return simpleCodec(V4ScreenBlock::new);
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
