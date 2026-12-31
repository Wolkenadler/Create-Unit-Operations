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
 * <b>发酵浸取罐专属槽体 {@code fermenter_vat}</b>（2026-12-31 用户批准实装）——
 * 继承 {@link V5ConnectedBlock}：沿用 v5 造型件同款的 6 个世界方向连纹布尔
 * {@code cn / cs / ce / cw / cu / cd}（64 态）、放置时查同件邻居、邻接更新与旋转 / 镜像逻辑，
 * 但<b>不绑定 {@link V5Shapes} 的通用盒表</b>（构造传 {@code id = null}），
 * 选择框 / 碰撞框用本类自带的专属罐体形状 {@link #SHAPE}。
 *
 * <h2>🔴 专属罐体形状（单位：像素 0..16；authored 朝向 = 无朝向）</h2>
 * <ul>
 *   <li><b>底座</b>：{@code y 0..3}，整格 {@code x 0..16 / z 0..16}；</li>
 *   <li><b>北 / 南壁</b>：{@code y 3..11}，{@code z 0..2} 与 {@code z 14..16}（沿 X 满宽 0..16）；</li>
 *   <li><b>东 / 西壁</b>：{@code y 3..11}，{@code x 0..2} 与 {@code x 14..16}（z 2..14，与南北壁并集后闭合）；</li>
 *   <li><b>内部下部实体</b>：{@code y 3..8}，{@code x 2..14 / z 2..14} 填充（液面 / 内容物高度）；</li>
 *   <li><b>上方开口</b>：{@code y 11..16} 不进形状（罐口可见内部；凸出的阀门 / 手柄在相邻空气格内，
 *       不进碰撞箱）。</li>
 * </ul>
 * 预构建一次静态 {@link VoxelShape}；{@link #getShape} 与 {@link #getCollisionShape} 都返回它
 * （不是整格满方块碰撞）。
 *
 * <h2>🔴 外观 / 资源衔接</h2>
 * 方块属性由 {@code ModFermentMachines#vatProperties()} 给出：金属材质 / 需镐 /
 * 石级硬度（3.5F, 6.0F）/ 金属声 / 活塞推不动 / {@code noOcclusion()}（子盒子造型件必须）。
 * blockstate 为 6 布尔 64 变体（{@code cn/cs/ce/cw/cu/cd}；{@code cu/cd} 不参与选型，
 * 只作为父类连纹状态位保留），模型 {@code models/block/fermenter_vat_cNN.json} 与
 * 掉落表 / 贴图由 ranged-data 负责落盘。
 */
public class FermenterVatBlock extends V5ConnectedBlock {

    /** 专属罐体形状（底座 + 四壁 + 内部下部实体；上方开口）。 */
    private static final VoxelShape SHAPE = buildShape();

    /**
     * 单参构造（注册与 {@code simpleCodec} 共用）：
     * {@code super(properties, null)} → 不查 {@link V5Shapes}；父类把 6 个连纹布尔默认置 false。
     *
     * @param properties 方块属性（见 {@code ModFermentMachines#vatProperties()}）
     */
    public FermenterVatBlock(Properties properties) {
        super(properties, null);
    }

    /** 预构建罐体形状：底座 + 四壁（y3..11）+ 内部下部实体（y3..8），上方开口。 */
    private static VoxelShape buildShape() {
        // 底座：y 0..3，整格 16×16
        VoxelShape shape = Block.box(0, 0, 0, 16, 3, 16);
        // 北 / 南壁：y 3..11，z 0..2 / z 14..16（沿 X 满宽）
        shape = Shapes.or(shape, Block.box(0, 3, 0, 16, 11, 2));
        shape = Shapes.or(shape, Block.box(0, 3, 14, 16, 11, 16));
        // 东 / 西壁：y 3..11，x 0..2 / x 14..16（z 2..14）
        shape = Shapes.or(shape, Block.box(0, 3, 2, 2, 11, 14));
        shape = Shapes.or(shape, Block.box(14, 3, 2, 16, 11, 14));
        // 内部下部实体：y 3..8，x/z 2..14 填充
        shape = Shapes.or(shape, Block.box(2, 3, 2, 14, 8, 14));
        return shape;
    }

    /** 序列化 codec：单参构造（{@code simpleCodec}），与父类 64 态属性表一致。 */
    @Override
    protected MapCodec<? extends V5ConnectedBlock> codec() {
        return simpleCodec(FermenterVatBlock::new);
    }

    /** 选择框 = 专属罐体形状（不随连纹状态变化）。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return SHAPE;
    }

    /** 碰撞框 = 与 {@link #getShape} 相同的专属罐体形状（非整格满方块）。 */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return SHAPE;
    }
}
