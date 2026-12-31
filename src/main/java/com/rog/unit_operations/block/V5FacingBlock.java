/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>新一系 v5 造型件里「有朝向、无连纹」的方块</b>（v5k_* / v5s_* 中 facing="4"
 * 且无 conn 的件）。
 *
 * <h2>朝向口径（与第四代 / 既有方向件同口径）</h2>
 * <ul>
 *   <li>模型一律按<b>正面朝北（-Z）</b>画；blockstate 4 变体
 *       {@code facing=north/east/south/west} → 同一份基础模型 + {@code y = 0/90/180/270}。</li>
 *   <li><b>放下时正面朝玩家</b>：{@code FACING = context.getHorizontalDirection().getOpposite()}。</li>
 *   <li>{@link #rotate} / {@link #mirror} 让朝向跟着结构旋转 / 镜像走。</li>
 * </ul>
 *
 * <h2>碰撞 / 选择框</h2>
 * 与模型盒子一致：构造时按 {@link V5Shapes} 的 authored 盒表预构建 4 个朝向的
 * {@link VoxelShape} 并缓存（{@code facing} 下标 0=N/1=E/2=S/3=W 由
 * {@link V5Shapes#facingIndexFrom2D(int)} 从 {@code Direction#get2DDataValue()} 换算；
 * 旋转映射与 blockstate {@code y=90*F} / 预览 {@code rot_pt} 同式）。
 */
public class V5FacingBlock extends V5Block {

    /** 水平朝向属性（名字就是 {@code facing}）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /** 预构建的 4 朝向形状（0=N / 1=E / 2=S / 3=W；构造时算一次，之后直接查表）。 */
    private final VoxelShape[] facingShapes;

    /**
     * 单参构造 —— 仅给 {@code simpleCodec} 兜底（未绑定 id ⇒ 整格形状）。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     */
    public V5FacingBlock(Properties properties) {
        this(properties, null);
    }

    /**
     * 注册用构造：按 id 绑定 {@link V5Shapes} 盒表并预构建 4 朝向形状。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     * @param id         方块注册 id（{@link V5Shapes#IDS} 之一；{@code null} = 整格兜底）
     */
    public V5FacingBlock(Properties properties, String id) {
        super(properties, id);
        this.facingShapes = buildFacingShapes();
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends V5FacingBlock> codec() {
        return simpleCodec(V5FacingBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    /** 选择框 = 当前 facing 旋转后的模型盒组（预构建缓存）。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        int f = V5Shapes.facingIndexFrom2D(state.getValue(FACING).get2DDataValue());
        return facingShapes[f];
    }

    /** 结构旋转：朝向跟着转（north→east→south→west）。 */
    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    /** 结构镜像：朝向按镜像后的方向落位。 */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return state.setValue(FACING, mirror.mirror(state.getValue(FACING)));
    }
}
