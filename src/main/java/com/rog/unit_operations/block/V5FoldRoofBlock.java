/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>新一系 v5 折板顶（{@code v5k_foldroof} × 5 饰面）专用方块</b> —— 在
 * {@link V5FacingConnectedBlock} 的「朝向 + 6 个世界方向连纹布尔」之上，再加一个
 * {@code shape} 属性做<b>折板顶转角形状</b>（设计真值
 * {@code 预览/新一系-20261227/_shared/kit.py} 的 {@code dg_shape / DG_SHAPES / DG_SHAPE_BOXES}）。
 *
 * <h2>🔴 属性与语义</h2>
 * <ul>
 *   <li>{@code facing}（north/east/south/west）= 折板顶的<b>低边 / 正面方向</b>
 *       （0=N 1=E 2=S 3=W；与 kit 的 dg facing 同口径）。放置时取玩家水平朝向的反向。</li>
 *   <li>{@code cn/cs/ce/cw/cu/cd} = 6 个世界方向邻格是否同方块（同饰面 id），
 *       与父类完全一致（6 邻 {@code is(this)}）。</li>
 *   <li>{@code shape} = {@link Shape} 5 值：{@code straight / outer_left / outer_right /
 *       inner_left / inner_right}（小写名与 blockstate 键、kit.DG_SHAPES 一致）。</li>
 *   <li>状态总数 = 4 facing × 64 连纹 × 5 shape = <b>1280</b> 变体 / 件。</li>
 * </ul>
 *
 * <h2>形状判定（与 kit.dg_shape 逐条同式）</h2>
 * <pre>
 * f  = facing 下标（0=N,1=E,2=S,3=W）
 * bk = 反方向 (f+2)%4 邻格的 facing（同方块才有值，否则 None）
 * 若 bk 是垂直朝向（(bk-f) 为奇数）→ outer_left 若 bk==(f-1)%4，否则 outer_right
 * 否则 fr = 正方向 f 邻格的 facing
 *   若 fr 是垂直朝向 → inner_left 若 fr==(f-1)%4，否则 inner_right
 *   否则 straight
 * </pre>
 * 只取<b>水平四邻</b>（同层同 y；垂直邻居只影响 cu/cd 连纹位，不影响 shape）——
 * 同一交界只一侧成角。形状是相对 blockstate 模型（正面朝北）的左右，模型一律按
 * {@code facing} 的 y 旋转 + 形状盒表（straight 4 盒 / 转角 7 盒）出图。
 *
 * <h2>旋转 / 镜像</h2>
 * <ul>
 *   <li>{@link #rotate}：facing 与 6 连纹位按旋转置换；shape 左右手性不变（只跟着
 *       facing 的 y 旋转走）。</li>
 *   <li>{@link #mirror}：facing 与 6 连纹位按镜像置换；镜像是反射，左右互换
 *       （{@code outer_left↔outer_right}、{@code inner_left↔inner_right}，
 *       {@code straight} 不变）。</li>
 * </ul>
 *
 * <h2>碰撞 / 选择框</h2>
 * 与模型盒子一致：构造时按 {@link V5Shapes#FOLDROOF_SHAPES}（5 种 shape）× 朝向预构建
 * {@code [shape][facing]} 的 {@link VoxelShape} 并缓存；{@link #getShape} 按状态的
 * {@code SHAPE} 与 {@code FACING} 直接查表（{@code Shape} 枚举序 =
 * {@link V5Shapes#FOLDROOF_SHAPE_NAMES} = kit.DG_SHAPES；facing 下标 0=N/1=E/2=S/3=W）。
 *
 * <p>无 BlockEntity / 无 ticker；掉落自身。
 */
public class V5FoldRoofBlock extends V5FacingConnectedBlock {

    /**
     * <b>折板顶转角形状</b>（5 个值；{@code getSerializedName()} 小写名与
     * blockstate 变体键 / kit.DG_SHAPES 一一对应）。
     */
    public enum Shape implements StringRepresentable {

        /** 直段（4 段阶梯，沿局部 +Z 抬高）。 */
        STRAIGHT("straight"),
        /** 外角·左（高台收到左后 1/4 角）。 */
        OUTER_LEFT("outer_left"),
        /** 外角·右（{@code outer_left} 的 x→16−x 镜像）。 */
        OUTER_RIGHT("outer_right"),
        /** 内角·左（低台只剩左前 1/4 角）。 */
        INNER_LEFT("inner_left"),
        /** 内角·右（{@code inner_left} 的 x→16−x 镜像）。 */
        INNER_RIGHT("inner_right");

        private final String id;

        Shape(String id) {
            this.id = id;
        }

        @Override
        public String getSerializedName() {
            return id;
        }
    }

    /** 折板顶转角形状属性（名字 {@code shape}，5 值见 {@link Shape}）。 */
    public static final EnumProperty<Shape> SHAPE =
            EnumProperty.create("shape", Shape.class);

    /** 预构建形状表：[shape 枚举序][facing 0..3]（构造时算一次，之后直接查表）。 */
    private final VoxelShape[][] shapeShapes;

    /**
     * 单参构造 —— 仅给 {@code simpleCodec} 兜底（未绑定 id ⇒ 整格形状）。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     */
    public V5FoldRoofBlock(Properties properties) {
        this(properties, null);
    }

    /**
     * 注册用构造：按 id 绑定 {@link V5Shapes} 折板顶形状盒表并预构建
     * {@code [shape][facing]} 形状缓存。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     * @param id         方块注册 id（{@link V5Shapes#IDS} 之一；{@code null} = 整格兜底）
     */
    public V5FoldRoofBlock(Properties properties, String id) {
        super(properties, id);
        Shape[] values = Shape.values();
        this.shapeShapes = new VoxelShape[values.length][V5Shapes.FACING_COUNT];
        for (int s = 0; s < values.length; s++) {
            for (int f = 0; f < V5Shapes.FACING_COUNT; f++) {
                int[][] px = shapeIndex < 0
                        ? V5Shapes.FULL_BLOCK
                        : V5Shapes.foldroofBoxes(s, f);
                shapeShapes[s][f] = shapeOf(px);
            }
        }
        registerDefaultState(connDefault(defaultBlockState())
                .setValue(FACING, Direction.NORTH)
                .setValue(SHAPE, Shape.STRAIGHT));
    }

    @Override
    protected MapCodec<? extends V5FoldRoofBlock> codec() {
        return simpleCodec(V5FoldRoofBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(SHAPE);
    }

    /** 选择框 = 当前 shape × facing 的模型盒组（预构建缓存）。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        int s = state.getValue(SHAPE).ordinal();
        int f = V5Shapes.facingIndexFrom2D(state.getValue(FACING).get2DDataValue());
        return shapeShapes[s][f];
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = super.getStateForPlacement(context);
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        return state.setValue(SHAPE, shapeAt(state, null, null, level, pos));
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState,
                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        BlockState out = state.setValue(property(direction), neighborState.is(this));
        if (direction.getAxis().isHorizontal()) {
            out = out.setValue(SHAPE, shapeAt(out, direction, neighborState, level, pos));
        }
        return out;
    }

    /**
     * 取本格的四水平邻同方块 facing 并算 shape。
     *
     * @param state       本格状态（取 facing / 方块类型）
     * @param changedDir  正在变化的水平方向（可为 {@code null} = 放置时）
     * @param changedNb   该方向的新邻格状态（可为 {@code null} = 直接读世界）
     * @param level       世界视图
     * @param pos         本格位置
     * @return 新 shape
     */
    private static Shape shapeAt(BlockState state, Direction changedDir, BlockState changedNb,
                                 LevelAccessor level, BlockPos pos) {
        int[] nb = {-1, -1, -1, -1};
        for (Direction d : Direction.Plane.HORIZONTAL) {
            BlockState neighbor = (d == changedDir) ? changedNb : level.getBlockState(pos.relative(d));
            if (neighbor != null && neighbor.is(state.getBlock())) {
                nb[d.get2DDataValue()] = neighbor.getValue(FACING).get2DDataValue();
            }
        }
        return shapeFor(state.getValue(FACING), nb);
    }

    /**
     * 形状判定纯函数（与 kit.dg_shape 逐条同式）。
     *
     * @param facing 本格 facing（低边/正面方向；只能是水平方向）
     * @param nb     4 个水平邻的 facing 下标（0=N,1=E,2=S,3=W；非同方块填 -1）
     * @return 形状
     */
    public static Shape shapeFor(Direction facing, int[] nb) {
        int f = facing.get2DDataValue();
        int bk = nb[(f + 2) % 4];
        if (bk >= 0 && ((bk - f) & 1) == 1) {
            return bk == (f + 3) % 4 ? Shape.OUTER_LEFT : Shape.OUTER_RIGHT;
        }
        int fr = nb[f];
        if (fr >= 0 && ((fr - f) & 1) == 1) {
            return fr == (f + 3) % 4 ? Shape.INNER_LEFT : Shape.INNER_RIGHT;
        }
        return Shape.STRAIGHT;
    }

    /**
     * 镜像时左右互换（反射改写手性）。
     *
     * @param shape 原形状
     * @return 镜像后的形状
     */
    public static Shape mirrorShape(Shape shape) {
        return switch (shape) {
            case OUTER_LEFT -> Shape.OUTER_RIGHT;
            case OUTER_RIGHT -> Shape.OUTER_LEFT;
            case INNER_LEFT -> Shape.INNER_RIGHT;
            case INNER_RIGHT -> Shape.INNER_LEFT;
            case STRAIGHT -> Shape.STRAIGHT;
        };
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState out = connDefault(defaultBlockState())
                .setValue(FACING, rotation.rotate(state.getValue(FACING)))
                .setValue(SHAPE, state.getValue(SHAPE));
        for (Direction d : Direction.values()) {
            out = out.setValue(property(rotation.rotate(d)), state.getValue(property(d)));
        }
        return out;
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState out = connDefault(defaultBlockState())
                .setValue(FACING, mirror.mirror(state.getValue(FACING)))
                .setValue(SHAPE, mirrorShape(state.getValue(SHAPE)));
        for (Direction d : Direction.values()) {
            out = out.setValue(property(mirror.mirror(d)), state.getValue(property(d)));
        }
        return out;
    }
}
