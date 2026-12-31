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
 * <b>新一系 v5 造型件里「有朝向 + 有连纹」的方块</b>（v5k_* / v5s_* 中 facing="4"
 * 且 conn 非空的件：桁架梁 / 包板 / 折板顶 / 百叶窗板 / 管段 / 阀门 / 导轨 / 滚轮 /
 * 感应加热套 / 母排等，以及各机连纹专属件）。
 *
 * <h2>🔴 属性语义与模型 / blockstate 的对应</h2>
 * <ul>
 *   <li>6 个连纹布尔沿用父类 {@link V5ConnectedBlock} 的<b>世界方向</b>语义
 *       （{@code cn/cs/ce/cw/cu/cd} = 该世界方向邻格是同件）。</li>
 *   <li>模型一律按<b>正面朝北</b>画：连纹面 mask 按「本地边方向 → 经
 *       {@code facing} 旋到世界方向 → 取该世界方向连接位」算（与预览
 *       {@code render.py build_scene} 的 {@code rot_dir(FACE_DIRS[face], f)} 同式）。
 *       blockstate 状态 = facing 4 向 × 64 个连纹 code = 256 变体，
 *       模型名 {@code <id>_f<F>_c<CC>}，变体带 {@code "y": 90*F} 旋转。</li>
 *   <li>放置：先取朝向 {@code FACING = 玩家水平朝向的反向}，再在 6 个世界方向查同件邻居。</li>
 *   <li>邻居变化：{@link #updateShape} 只改该世界方向的连接位。</li>
 *   <li>旋转 / 镜像：{@code FACING} 与 6 个世界方向连接位一起按 {@link Rotation} /
 *       {@link Mirror} 置换。</li>
 * </ul>
 *
 * <h2>碰撞 / 选择框</h2>
 * 与模型盒子一致：构造时按 {@link V5Shapes} 的 authored 盒表预构建 4 个朝向的
 * {@link VoxelShape} 并缓存（连纹状态不影响几何盒子；facing 下标 0=N/1=E/2=S/3=W
 * 由 {@link V5Shapes#facingIndexFrom2D(int)} 换算）。
 */
public class V5FacingConnectedBlock extends V5ConnectedBlock {

    /** 水平朝向属性（名字 {@code facing}；与 {@link V5FacingBlock} 同名单例）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /** 预构建的 4 朝向形状（0=N / 1=E / 2=S / 3=W；构造时算一次，之后直接查表）。 */
    private final VoxelShape[] facingShapes;

    /**
     * 单参构造 —— 仅给 {@code simpleCodec} 兜底（未绑定 id ⇒ 整格形状）。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     */
    public V5FacingConnectedBlock(Properties properties) {
        this(properties, null);
    }

    /**
     * 注册用构造：按 id 绑定 {@link V5Shapes} 盒表并预构建 4 朝向形状。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     * @param id         方块注册 id（{@link V5Shapes#IDS} 之一；{@code null} = 整格兜底）
     */
    public V5FacingConnectedBlock(Properties properties, String id) {
        super(properties, id);
        this.facingShapes = buildFacingShapes();
        registerDefaultState(connDefault(defaultBlockState()).setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends V5FacingConnectedBlock> codec() {
        return simpleCodec(V5FacingConnectedBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return super.getStateForPlacement(context)
                .setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    /** 选择框 = 当前 facing 旋转后的模型盒组（预构建缓存）。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        int f = V5Shapes.facingIndexFrom2D(state.getValue(FACING).get2DDataValue());
        return facingShapes[f];
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState out = connDefault(defaultBlockState())
                .setValue(FACING, rotation.rotate(state.getValue(FACING)));
        for (Direction d : Direction.values()) {
            out = out.setValue(property(rotation.rotate(d)), state.getValue(property(d)));
        }
        return out;
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState out = connDefault(defaultBlockState())
                .setValue(FACING, mirror.mirror(state.getValue(FACING)));
        for (Direction d : Direction.values()) {
            out = out.setValue(property(mirror.mirror(d)), state.getValue(property(d)));
        }
        return out;
    }
}
