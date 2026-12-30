/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>新一系 v5 造型件的基类（2026-12-27）</b> —— 通用机件 v5k_*（kit 19 件：
 * 4 件可换饰面 × 5 饰面 + 15 固定件 = 35 块）与各机专属特殊件 v5s_*（97 件）里
 * 单态方块直接用它；有朝向 / 连纹的走 {@link V5FacingBlock} /
 * {@link V5ConnectedBlock} / {@link V5FacingConnectedBlock} / {@link V5FoldRoofBlock}。
 *
 * <h2>🔴 外观与碰撞 / 选择框</h2>
 * <ul>
 *   <li><b>外观</b>：模型是轴对齐子盒子拼出来的造型件（不是六面画满 16³），所以方块属性
 *       必须带 {@code noOcclusion()}（见 {@code ModV5Blocks#properties()}），否则邻格
 *       朝向本件的面会被错误当成被挡住而剔除。</li>
 *   <li><b>碰撞 / 选择框</b>（2026-12-27 用户反馈「方块碰撞箱要和视觉上相符」）：
 *       与模型盒子一致 —— 盒表唯一真值在纯类 {@link V5Shapes}（由
 *       {@code 工具/gen_v5_shapes.py} 从预览设计真值生成），本类在<b>构造时</b>把盒组
 *       并成 {@link VoxelShape} 并缓存；{@link #getShape} 与 {@link #getCollisionShape}
 *       返回同一形状（无朝向件直接用 authored 盒；有朝向 / 折板顶 shape 见子类）。</li>
 *   <li>构造时传 {@code id} 绑定 {@link V5Shapes} 行；单参构造（codec 兜底）回落整格。</li>
 * </ul>
 *
 * <p>无 BlockEntity、无 ticker、无朝向 / 连纹属性；掉落自身（掉落表由
 * {@code 工具/gen_v5_blocks_assets.py} 生成）。
 */
public class V5Block extends Block {

    /** {@link V5Shapes#IDS} 里的下标；{@code -1} = 未绑定 id（codec 兜底 / 整格）。 */
    protected final int shapeIndex;

    /** authored 盒组并成的形状（无朝向件直接返回；有朝向件由子类另存旋转缓存）。 */
    private final VoxelShape shape;

    /**
     * 单参构造 —— 仅给 {@code simpleCodec} 兜底（未绑定 id ⇒ 整格形状）。
     *
     * @param properties 方块属性（{@code ModV5Blocks#properties()}）
     */
    public V5Block(Properties properties) {
        this(properties, null);
    }

    /**
     * 注册用构造：按 id 绑定 {@link V5Shapes} 里的模型盒表。
     *
     * @param properties 方块属性（{@code ModV5Blocks#properties()}：金属 / 需镐 /
     *                   石级硬度 / 金属声 / 活塞推不动 / {@code noOcclusion()}）
     * @param id         方块注册 id（{@link V5Shapes#IDS} 之一；{@code null} = 整格兜底）
     */
    public V5Block(Properties properties, String id) {
        super(properties);
        this.shapeIndex = id == null ? -1 : V5Shapes.indexOf(id);
        this.shape = shapeOf(shapeIndex < 0
                ? V5Shapes.FULL_BLOCK
                : V5Shapes.authoredBoxes(shapeIndex));
    }

    /**
     * 把一组像素盒并成一个 {@link VoxelShape}（{@code Block.box} 的入参正是像素 0..16）。
     *
     * @param boxes 非空盒组（{@code {x0, y0, z0, x1, y1, z1}}）
     * @return 并集形状
     */
    protected static VoxelShape shapeOf(int[][] boxes) {
        int[] first = boxes[0];
        VoxelShape out = Block.box(first[0], first[1], first[2],
                first[3], first[4], first[5]);
        for (int i = 1; i < boxes.length; i++) {
            int[] b = boxes[i];
            out = Shapes.or(out, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));
        }
        return out;
    }

    /**
     * 预构建 4 个水平朝向（0=N / 1=E / 2=S / 3=W）的 VoxelShape
     * （每个朝向 = authored 盒组按 {@link V5Shapes#boxes(int, int)} 旋转后并起来）。
     * 子类在构造时调用一次并缓存；{@code shapeIndex < 0} 时四向都是整格。
     *
     * @return 长度 4 的形状数组
     */
    protected VoxelShape[] buildFacingShapes() {
        VoxelShape[] out = new VoxelShape[V5Shapes.FACING_COUNT];
        if (shapeIndex < 0) {
            java.util.Arrays.fill(out, shape);
        } else {
            for (int f = 0; f < out.length; f++) {
                out[f] = shapeOf(V5Shapes.boxes(shapeIndex, f));
            }
        }
        return out;
    }

    @Override
    protected MapCodec<? extends V5Block> codec() {
        return simpleCodec(V5Block::new);
    }

    /** 选择框 = 模型盒表（{@link V5Shapes}，无朝向件直接用 authored 盒）。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return shape;
    }

    /** 碰撞盒 = 与 {@link #getShape} 同形（子类覆写 getShape 即同步生效）。 */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return getShape(state, level, pos, context);
    }
}
