/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.ChemistryPoolBlockEntity;
import com.rog.unit_operations.menu.ModMenus;

import com.simibubi.create.content.equipment.wrench.IWrenchable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>化学池（{@code chemistry_pool} / {@code chemistry_pool_terminal}）的新方块类</b>。
 *
 * <h2>🔴 为什么不再继承 Create 的 {@code BasinBlock}</h2>
 * 用户口径：化学池改掉 Create 搅拌壳（不套用）—— 旧池是「长得像工作盆的盆」，
 * 会跑 {@code create:mixing}、会被搅拌机驱动（旧压滤头早已移除）。新体系里
 * 化学池是独立多方块机器（BE 直接 {@code extends BlockEntity}），原料从端口进、
 * 凑齐一整份后一次性消耗、按 {@code unit_operations:chemistry_pool} 配方推进。
 * 因此本类只继承普通 {@link Block}，同时自己实现 {@link EntityBlock} 与扳手转向。
 *
 * <h2>🔴 朝向属性必须与 BasinBlock.FACING 同一个实例</h2>
 * {@code ChemicalReactionPoolBlock}（旧池）用的是 {@code BasinBlock.FACING}，
 * 而它实际就是 {@code BlockStateProperties.FACING_HOPPER}（5 值：
 * down/north/east/south/west，没有 up）。新方块直接用
 * {@link BlockStateProperties#FACING_HOPPER} —— <b>同一个属性实例</b> ⇒
 * 现有 blockstate（5 个显式朝向）、虚影客户端（查 {@code BasinBlock.FACING}）、
 * 收集室落点（同）都天然继续命中，不需要改任何资产。
 */
public class ChemistryPoolBlock extends Block implements EntityBlock, IWrenchable {

    /** 朝向属性（与 {@code BasinBlock.FACING} 同一个实例）。 */
    public static final DirectionProperty FACING = BlockStateProperties.FACING_HOPPER;

    public ChemistryPoolBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends ChemistryPoolBlock> codec() {
        return simpleCodec(ChemistryPoolBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING,
                context.getHorizontalDirection().getOpposite());
    }

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return Shapes.block();
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return Shapes.block();
    }

    // ── 水平 4 向：状态 ↔ 下标（口径同 PoolGeometry / 两池旧方块）────────────

    /**
     * 方块状态 → 水平朝向下标（0=north / 1=east / 2=south / 3=west）。
     * <p>🔴 全函数：无 {@code FACING} 状态（如脚下已是空气）也返回 north、不抛。
     * 下标决策委托给纯类 {@link PoolGeometry#facingIndexFrom2D}(int)。
     */
    public static int facingIndex(BlockState state) {
        return PoolGeometry.facingIndexFrom2D(
                state.hasProperty(FACING) ? state.getValue(FACING).get2DDataValue() : -1);
    }

    /** {@link #facingIndex} 的逆：水平朝向下标 → Direction（写回状态用）。 */
    public static Direction facingDirection(int facing) {
        return switch (facing) {
            case PoolGeometry.EAST -> Direction.EAST;
            case PoolGeometry.SOUTH -> Direction.SOUTH;
            case PoolGeometry.WEST -> Direction.WEST;
            default -> Direction.NORTH;
        };
    }

    /** 顺时针转 {@code steps} 个 90°（结构旋转与扳手转向共用）。 */
    public static BlockState rotateHorizontal(BlockState state, int steps) {
        int facing = facingIndex(state);
        for (int i = 0; i < steps; i++) {
            facing = PoolGeometry.rotatedFacing(facing);
        }
        return state.setValue(FACING, facingDirection(facing));
    }

    /** {@link Rotation} → 顺时针 90° 步数。 */
    public static int clockwiseSteps(Rotation rot) {
        return switch (rot) {
            case NONE -> 0;
            case CLOCKWISE_90 -> 1;
            case CLOCKWISE_180 -> 2;
            case COUNTERCLOCKWISE_90 -> 3;
        };
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        return rotateHorizontal(state, clockwiseSteps(rot));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return rotateHorizontal(state, 1);
    }

    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        BlockState rotated = getRotatedBlockState(state, context.getClickedFace());
        if (rotated == state || !rotated.canSurvive(level, pos)) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide) {
            level.setBlockAndUpdate(pos, rotated);
            IWrenchable.playRotateSound(level, pos);
        }
        return InteractionResult.SUCCESS;
    }

    // ── BE / ticker ────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ChemistryPoolBlockEntity(pos, state);
    }

    /**
     * 仅服务端跑 tick（结构校验 + 加工 + 节流同步）；客户端只读同步 NBT。
     * <p>客户端返回 {@code null} 是刻意的：所有账只在服务端动。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof ChemistryPoolBlockEntity pool) {
                pool.serverTick();
            }
        };
    }

    // ── 结构检测通知 / 虚影 / 拆机掉出 ─────────────────────────────────────

    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachineGhostRequests.request(level, pos);
        scheduleValidation(level, pos);
    }

    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos fromPos, boolean movedByPiston) {
        super.neighborChanged(state, level, pos, neighborBlock, fromPos, movedByPiston);
        scheduleValidation(level, pos);
    }

    private static void scheduleValidation(Level level, BlockPos pos) {
        if (level.isClientSide) {
            return;
        }
        if (level.getBlockEntity(pos) instanceof ChemistryPoolBlockEntity pool) {
            pool.scheduleStructureValidation();
        }
    }

    /**
     * 拆控制器方块 ⇒ 输入 / 输出 / pendingOutputs 的物品掉出，液体气体作废
     * （已原子消耗的当前配方输入不退）。
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && level.getBlockEntity(pos) instanceof ChemistryPoolBlockEntity pool) {
            pool.dropContents();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * 空手右键：普通空手 ⇒ 开化学反应池终端面板；潜行空手 ⇒ 聊天栏报结构 / 运行状态。
     * <p>🔴 持扳手 ⇒ 让路（PASS）⇒ 扳手转向才能走到 {@link #onWrenched}。
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (GasWrenchGestures.holdsWrench(player)) {
            return InteractionResult.PASS;
        }
        if (!player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        if (level.getBlockEntity(pos) instanceof ChemistryPoolBlockEntity pool) {
            if (player.isShiftKeyDown()) {
                player.displayClientMessage(pool.statusComponent(), false);
            } else if (player instanceof ServerPlayer serverPlayer) {
                ModMenus.openChemistryPool(serverPlayer, pool);
            }
        }
        return InteractionResult.SUCCESS;
    }
}
