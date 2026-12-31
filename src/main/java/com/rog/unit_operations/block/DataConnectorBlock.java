/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import org.jetbrains.annotations.Nullable;

/**
 * <b>数据接线柱（{@code data_connector}，计算机数据网络专用小型表面贴装接线柱）</b>。
 *
 * <ul>
 *   <li><b>6 向 {@link #FACING}</b> = 被贴宿主方块的那一面（{@code getClickedFace().getOpposite()}）：
 *       柱身沿 {@code FACING.getOpposite()} 朝外伸出，
 *       可贴在终端 / 机柜 / 任意实体方块的任意一面（地面 / 天花 / 四侧）；</li>
 *   <li><b>小 VoxelShape</b>（按 FACING 旋转，选取 / 描边用）+ 无碰撞 + 不遮光；</li>
 *   <li><b>造型</b>（本地基形 = 柱身朝上 = {@code facing=down}，与
 *       {@code 工具/gen_computer_connector_assets.py} 同一份盒表真值）：
 *       钢底座法兰 6×2 → 暖瓷柱身 4×2 → 蓝青识别环 4×1 → 钢 / 蓝青接线耳 2×2，
 *       总高 7 px；与高压 / 特高压电力连接器（瓷柱 + 紫铜顶帽）区分；</li>
 *   <li><b>无 BE</b>：只作方块 id 存在性节点（终端 / 机柜 / 接线柱 6 邻接自动成边；
 *       接线柱之间用 {@code data_cable} 写 Links），不注册任何能力；</li>
 *   <li>宿主被拆 / 不是实体面 → {@code canSurvive} 为假、{@code neighborChanged} 掉落自身；
 *       2026-12-31：非整格但实体碰撞的宿主（如创想附加的创造发电机，自定义小外形使
 *       {@code isFaceSturdy} 为假）也允许贴装 —— 判据是宿主有非空碰撞形状；
 *       {@code onRemove} 清理该柱全部 Links 并返还数据线。</li>
 * </ul>
 */
public class DataConnectorBlock extends Block {

    /** 本方块注册 id。 */
    public static final String ID = "unit_operations:data_connector";

    /** 6 向朝向：= 被贴宿主方块的那一面（本地基形 facing=down = 柱身朝上）。 */
    public static final DirectionProperty FACING = BlockStateProperties.FACING;

    /**
     * 本地盒表（柱身朝上 = facing=down；与生成器 / 模型 / VoxelShape 同一份真值）：
     * <pre>
     *   (5,0,5)-(11,2,11)  钢底座法兰 6×2×6
     *   (6,2,6)-(10,4,10)  暖瓷柱身 4×2×4
     *   (6,4,6)-(10,5,10)  蓝青数据识别环 4×1×4
     *   (7,5,7)-(9,7,9)    钢 / 蓝青接线耳 2×2×2（顶面 y=7 = 数据线锚点）
     * </pre>
     */
    public static final int[][] BOXES = {
            {5, 0, 5, 11, 2, 11},
            {6, 2, 6, 10, 4, 10},
            {6, 4, 6, 10, 5, 10},
            {7, 5, 7, 9, 7, 9},
    };

    /** 总高（px，自宿主面向外）；数据线锚点 = 接线耳顶端 y=7。 */
    public static final int HEIGHT_PX = 7;

    /** 6 个朝向的选取形状（index = Direction.ordinal()）。 */
    private final VoxelShape[] shapes = new VoxelShape[Direction.values().length];

    public DataConnectorBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.DOWN));
        for (Direction d : Direction.values()) {
            VoxelShape s = Shapes.empty();
            for (int[] b : BOXES) {
                int[] r = rotateBox(b, d);
                s = Shapes.or(s, Shapes.box(r[0] / 16.0, r[1] / 16.0, r[2] / 16.0,
                        r[3] / 16.0, r[4] / 16.0, r[5] / 16.0));
            }
            shapes[d.ordinal()] = s.optimize();
        }
    }

    /**
     * 本地基形盒（柱身朝上 = facing=down）→ 某 FACING 下的世界盒（16³ 坐标）。
     * 映射与生成器写出的 blockstate x / y 旋转逐一对应（MC BlockModelRotation：先绕 X 转 -x、再绕 Y 转 -y），
     * 与 {@code PowerConnectorBlock.rotateBox} 同口径。
     */
    public static int[] rotateBox(int[] b, Direction facing) {
        int x0 = b[0], y0 = b[1], z0 = b[2], x1 = b[3], y1 = b[4], z1 = b[5];
        int[][] pts = {{x0, y0, z0}, {x1, y1, z1}};
        int[] lo = {16, 16, 16};
        int[] hi = {0, 0, 0};
        for (int[] pt : pts) {
            int x = pt[0], y = pt[1], z = pt[2];
            int nx, ny, nz;
            switch (facing) {
                case UP -> {
                    nx = x;
                    ny = 16 - y;
                    nz = 16 - z;
                }
                case NORTH -> {
                    nx = x;
                    ny = 16 - z;
                    nz = y;
                }
                case SOUTH -> {
                    nx = x;
                    ny = z;
                    nz = 16 - y;
                }
                case WEST -> {
                    nx = y;
                    ny = 16 - z;
                    nz = 16 - x;
                }
                case EAST -> {
                    nx = 16 - y;
                    ny = 16 - z;
                    nz = x;
                }
                default -> {
                    nx = x;
                    ny = y;
                    nz = z;
                }
            }
            lo[0] = Math.min(lo[0], nx);
            lo[1] = Math.min(lo[1], ny);
            lo[2] = Math.min(lo[2], nz);
            hi[0] = Math.max(hi[0], nx);
            hi[1] = Math.max(hi[1], ny);
            hi[2] = Math.max(hi[2], nz);
        }
        return new int[] {lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]};
    }

    @Override
    protected MapCodec<? extends DataConnectorBlock> codec() {
        return simpleCodec(DataConnectorBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    /** 放下：FACING = 点击面反向（被贴宿主方块那一面）；宿主不是实体面 ⇒ 放不下。 */
    @Nullable
    @Override
    public BlockState getStateForPlacement(net.minecraft.world.item.context.BlockPlaceContext context) {
        Direction clicked = context.getClickedFace();
        if (clicked == null) {
            return null;
        }
        Direction facing = clicked.getOpposite();
        BlockState state = defaultBlockState().setValue(FACING, facing);
        return state.canSurvive(context.getLevel(), context.getClickedPos()) ? state : null;
    }

    /**
     * 被贴宿主方块（{@code FACING} 侧）的对应面须可依附（地面 / 天花 / 四侧任意实体方块）。
     *
     * <p>🔸 2026-12-31 用户：“我们自己的接线柱无法往创造发电机上面放置”。创造发电机
     * （{@code createaddition:creative_energy}）是自定义小外形的 {@code CrateBlock}，
     * 面不满足 {@code isFaceSturdy}。这里在原有的“整格实体面”之外放宽一条：
     * 宿主不是空气、且有<b>非空碰撞形状</b>（排除火把 / 植物 / 液体等无碰撞方块）也允许贴装。
     * 这样终端 / 机柜 / 创造发电机 / 普通方块都能贴，无碰撞的装饰件仍拒绝。
     */
    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        Direction facing = state.getValue(FACING);
        BlockPos host = pos.relative(facing);
        BlockState hostState = level.getBlockState(host);
        if (hostState.isFaceSturdy(level, host, facing.getOpposite())) {
            return true;
        }
        return !hostState.isAir() && !hostState.getCollisionShape(level, host).isEmpty();
    }

    /** 宿主被拆 / 不是实体面 → 掉落自身；Links 由 {@link #onRemove} 清理并返还数据线。 */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos neighborPos, boolean movedByPiston) {
        if (!level.isClientSide && !state.canSurvive(level, pos)) {
            Block.dropResources(state, level, pos);
            level.removeBlock(pos, false);
        }
        super.neighborChanged(state, level, pos, neighborBlock, neighborPos, movedByPiston);
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    /** 小形状（按 FACING 旋转后的柱体；选取框 / 描边）。 */
    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                                  CollisionContext context) {
        return shapes[state.getValue(FACING).ordinal()];
    }

    /** 被拆 / 被替换 / 宿主消失 → 清理该柱全部 Links 并掉落返还数据线（不吞线）。 */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && level instanceof ServerLevel server) {
            ComputerCableInteractions.cleanupConnectorRemoved(server, pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
