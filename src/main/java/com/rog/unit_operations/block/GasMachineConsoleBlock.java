/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;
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
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>机器中控台（{@code machine_console_<machine>}）</b> —— 以 {@code unit_operations:machine_recipe}
 * 驱动的机器控制器方块（8 台气体机 + 5 台冶金 + filter_press + 2 台机床 + 6 台终局奇观，
 * 共用 {@link GasMachineBlockEntity}）。blockstate = {@code facing × palette} 12 变体；
 * 每个方块 id 固定一个机器 id（{@link #machineId}），BE 的 {@code spec()} 与配方
 * {@code machine} 字段由它派生。
 */
public class GasMachineConsoleBlock extends Block implements EntityBlock, IWrenchable {

    /** 水平朝向属性（与既有中控台同一原版单例，名字就是 {@code facing}）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /** 成型材质 palette（neutral / clean / steel；成型由 BE 刷）。 */
    public static final net.minecraft.world.level.block.state.properties.EnumProperty<
            MachinePalette.Palette> PALETTE = MachinePalette.PALETTE;

    /** 本中控台固定的机器 id（{@link com.rog.unit_operations.multiblock.MachineSpecs#byId} 的键）。 */
    private final String machineId;

    /**
     * @param properties 方块属性
     * @param machineId  该中控台对应的机器 id（{@link com.rog.unit_operations.multiblock.MachineSpecs#byId} 的键）
     */
    public GasMachineConsoleBlock(Properties properties, String machineId) {
        super(properties);
        this.machineId = machineId;
        registerDefaultState(defaultBlockState()
                .setValue(FACING, Direction.NORTH)
                .setValue(PALETTE, MachinePalette.Palette.DEFAULT));
    }

    /** @return 本中控台固定的机器 id */
    public String machineId() {
        return this.machineId;
    }

    @Override
    protected MapCodec<? extends GasMachineConsoleBlock> codec() {
        return simpleCodec(properties -> new GasMachineConsoleBlock(properties, this.machineId));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PALETTE);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState()
                .setValue(FACING, context.getHorizontalDirection().getOpposite())
                .setValue(PALETTE, MachinePalette.Palette.DEFAULT);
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

    // ── 旋转 / 扳手转向 ────────────────────────────────────────────────────

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    /** 扳手：水平顺时针转 90°（调换朝向后再让 BE 重新核结构）。 */
    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return state.setValue(FACING, state.getValue(FACING).getClockWise());
    }

    /**
     * 扳手交互：
     * <ul>
     *   <li><b>潜行</b>扳手点中控台 ⇒ 排空进气罐（气作废，与拆机口径一致；不动出气罐）；</li>
     *   <li>普通扳手 ⇒ 水平顺时针转 90°。</li>
     * </ul>
     */
    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        Player player = context.getPlayer();
        if (player != null && player.isShiftKeyDown()) {
            if (!level.isClientSide
                    && level.getBlockEntity(pos) instanceof GasMachineBlockEntity machine) {
                machine.drainInputGas();
            }
            return InteractionResult.SUCCESS;
        }
        BlockState rotated = getRotatedBlockState(state, context.getClickedFace());
        if (rotated == state || !rotated.canSurvive(level, pos)) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide) {
            level.setBlockAndUpdate(pos, rotated);
            IWrenchable.playRotateSound(level, pos);
            scheduleValidation(level, pos);
        }
        return InteractionResult.SUCCESS;
    }

    // ── BE / ticker ────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new GasMachineBlockEntity(pos, state);
    }

    /**
     * 仅服务端跑 tick（结构校验 + 加工 + 节流同步）；客户端只读同步 NBT。
     * <p>客户端返回 {@code null} 是刻意的：所有账只在服务端动（照化学池 BE）。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof GasMachineBlockEntity machine) {
                machine.serverTick();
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
        if (level.getBlockEntity(pos) instanceof GasMachineBlockEntity machine) {
            machine.scheduleStructureValidation();
        }
    }

    /**
     * 拆控制器方块 ⇒ 输入 / 输出物品掉出，气体罐作废；已原子消耗的当前配方输入不退
     * （与化学池同口径）。
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && level.getBlockEntity(pos) instanceof GasMachineBlockEntity machine) {
            machine.dropContents();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * 空手右键：普通空手 ⇒ 开气体机器面板；潜行空手 ⇒ 聊天栏报结构 / 运行状态。
     * <p>🔴 持扳手 ⇒ 让路（PASS）⇒ {@code WrenchItem#useOn} 才能走到 {@link #onWrenched}
     * （转 90° / 潜行排空进气罐）。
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
        if (level.getBlockEntity(pos) instanceof GasMachineBlockEntity machine) {
            if (player.isShiftKeyDown()) {
                player.displayClientMessage(machine.statusComponent(), false);
            } else if (player instanceof ServerPlayer serverPlayer) {
                if (machine.isMachining()) {
                    ModMenus.openMachining(serverPlayer, machine);   // 车床 / 卧式铣床专用面板
                } else if (com.rog.unit_operations.menu.EndgameMachineLayout
                        .isEndgame(machine.machineId())) {
                    ModMenus.openEndgameMachine(serverPlayer, machine); // 6 台终局奇观定制面板
                } else {
                    ModMenus.openGasMachine(serverPlayer, machine);
                }
            }
        }
        return InteractionResult.SUCCESS;
    }
}
