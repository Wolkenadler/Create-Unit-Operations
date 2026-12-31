/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>终局奇观「邻接自动拼形」基座件（12 件 shape_boxes）专用方块</b> —— 在
 * {@link V5ConnectedBlock} 的「6 个世界方向连接布尔」之上，把<b>水平四邻是否同件</b>
 * 推导成 6 种形状（interior / edge / corner / strip / end / single）+ 顺时针旋转
 * （设计真值 {@code 预览/终局奇观-20261228/_shared/render.py} 的
 * {@code SHAPE_MASKS / SP_SHAPES / assign_special_shapes / sp_shape_boxes}）。
 *
 * <h2>🔴 属性（不新增 shape/rot 属性）</h2>
 * <ul>
 *   <li>沿用父类 6 个布尔 {@code cn/cs/ce/cw/cu/cd}（世界方向邻格同件 = true，
 *       64 状态）；有朝向的 {@code v5s_vd_foot} 用内部类 {@link Facing}
 *       （额外 {@code FACING}，256 状态）。</li>
 *   <li>形状 + 旋转由水平连接布尔推导：外露边 mask = 未连接的四边
 *       （N=1 if !cn、E=2 if !ce、S=4 if !cs、W=8 if !cw），
 *       查 {@link V5Shapes#specialShapeForMask(int)} → {@code {shape, shape_rot}}
 *       （与 render.py {@code SHAPE_MASKS} 逐项一致；内部连接位不参与 shape）。</li>
 *   <li>碰撞 / 选择框：构造时预构建 {@code [shape][rot]} 的 {@link VoxelShape}
 *       （{@link V5Shapes#specialShapeBoxes(int, int, int)} canonical 盒表按<b>世界</b>
 *       旋转 {@code shape_rot} 旋转；由世界 conn 推导，与 facing 无关）；选择框 / 碰撞框同形。</li>
 * </ul>
 *
 * <h2>🔴 渲染对应（gen_v5_blocks_assets.py 同口径）</h2>
 * <ul>
 *   <li>canonical 盒表 = facing=north / shape_rot=0（与 SHAPE_MASKS 的外露边约定同向）。
 *       模型按 {@code (shape, model_rot, masks)} 去重，其中
 *       {@code model_rot = (shape_rot - facing) mod 4}；blockstate 对带 facing 件另加
 *       {@code y=90*facing}，故世界几何总旋转 = {@code model_rot + facing ≡ shape_rot}
 *       ——任意朝向、任意混放都由世界 conn 唯一决定，不再依赖固定 facing。</li>
 *   <li>贴图面按 {@code render.tex_sp} 同口径按 {@code model_rot} 变换 + 连纹边饰
 *       （mask 用 {@code masks_for(conn, facing, code)} 的世界方向连接位计算）。</li>
 * </ul>
 *
 * <p>无 BlockEntity / 无 ticker；邻居变化只更新 6 个连接布尔（形状随布尔推导）；
 * 掉落自身（掉落表由生成器生成）。旋转 / 镜像沿用父类（连接布尔按方向置换）。
 */
public class V5SpecialShapeBlock extends V5ConnectedBlock {

    /** 预构建形状表：[shape 下标 0..5][总旋转 0..3]（构造时算一次，之后直接查表）。 */
    private final VoxelShape[][] shapeCache;

    /**
     * 单参构造 —— 仅给 {@code simpleCodec} 兜底（未绑定 id ⇒ 整格形状）。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     */
    public V5SpecialShapeBlock(Properties properties) {
        this(properties, null);
    }

    /**
     * 注册用构造：按 id 绑定 {@link V5Shapes} 的 12 件拼形盒表。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     * @param id         方块注册 id（{@link V5Shapes#IDS} 之一；{@code null} = 整格兜底）
     */
    public V5SpecialShapeBlock(Properties properties, String id) {
        super(properties, id);
        this.shapeCache = buildSpecialShapeCache(shapeIndex);
        registerDefaultState(connDefault(defaultBlockState()));
    }

    /**
     * 预构建 {@code [shape][rot]} 的 VoxelShape 缓存（{@code shapeIndex < 0} 时全部整格）。
     *
     * @param shapeIndex {@link V5Shapes} 下标（-1 = 未绑定）
     * @return 形状缓存
     */
    static VoxelShape[][] buildSpecialShapeCache(int shapeIndex) {
        int ns = V5Shapes.SPECIAL_SHAPE_COUNT;
        VoxelShape[][] out = new VoxelShape[ns][V5Shapes.FACING_COUNT];
        for (int s = 0; s < ns; s++) {
            for (int r = 0; r < V5Shapes.FACING_COUNT; r++) {
                int[][] px = shapeIndex < 0
                        ? V5Shapes.FULL_BLOCK
                        : V5Shapes.specialShapeBoxes(shapeIndex, s, r);
                out[s][r] = shapeOf(px);
            }
        }
        return out;
    }

    /**
     * 由 6 个连接布尔推导 {@code {shape 下标, shape_rot}}（render.py assign_special_shapes 同口径）。
     *
     * @param state 方块状态
     * @return 长度 2 的数组 {shape, shape_rot}
     */
    static int[] specialShapeOf(BlockState state) {
        int exposed = 0;
        if (!state.getValue(CN)) {
            exposed |= 1;
        }
        if (!state.getValue(CE)) {
            exposed |= 2;
        }
        if (!state.getValue(CS)) {
            exposed |= 4;
        }
        if (!state.getValue(CW)) {
            exposed |= 8;
        }
        return V5Shapes.specialShapeForMask(exposed);
    }

    @Override
    protected MapCodec<? extends V5SpecialShapeBlock> codec() {
        return simpleCodec(V5SpecialShapeBlock::new);
    }

    /** 选择框 = 当前 (shape, shape_rot) 的模型盒组（预构建缓存）。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        int[] sr = specialShapeOf(state);
        return shapeCache[sr[0]][sr[1]];
    }

    /**
     * 带水平朝向的拼形件（parts.py {@code facing="4"}：终局 {@code v5s_vd_foot} 及
     * 火力发电机组 bpl / chm / chc 等）：在 {@link V5FacingConnectedBlock} 的
     * {@code facing + 6 连纹布尔} 之上按同样的**世界** conn 推导 shape / shape_rot；
     * 世界几何总旋转 = 世界 {@code shape_rot}（与 facing 无关：模型侧已预旋
     * {@code shape_rot - facing}，blockstate 再加 y=90*facing）。
     */
    public static class Facing extends V5FacingConnectedBlock {

        /** 预构建形状表：[shape 下标 0..5][总旋转 0..3]。 */
        private final VoxelShape[][] shapeCache;

        /**
         * 单参构造 —— 仅给 {@code simpleCodec} 兜底。
         *
         * @param properties 方块属性
         */
        public Facing(Properties properties) {
            this(properties, null);
        }

        /**
         * 注册用构造。
         *
         * @param properties 方块属性（见 {@link V5Block}）
         * @param id         方块注册 id（{@link V5Shapes#IDS} 之一；{@code null} = 整格兜底）
         */
        public Facing(Properties properties, String id) {
            super(properties, id);
            this.shapeCache = buildSpecialShapeCache(shapeIndex);
            registerDefaultState(connDefault(defaultBlockState())
                    .setValue(FACING, Direction.NORTH));
        }

        @Override
        protected MapCodec<? extends Facing> codec() {
            return simpleCodec(Facing::new);
        }

        /** 选择框 = (shape, 世界 shape_rot) 的模型盒组（预构建缓存；facing 已含在 conn 的世界方向里）。 */
        @Override
        public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                                   CollisionContext context) {
            int[] sr = specialShapeOf(state);
            return shapeCache[sr[0]][sr[1]];
        }
    }
}
