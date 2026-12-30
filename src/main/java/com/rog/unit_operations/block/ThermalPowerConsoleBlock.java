/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.ThermalPowerBlockEntity;
import com.rog.unit_operations.bootstrap.ModThermalPower;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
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
 * <b>火力发电机组中控台（{@code machine_console_thermal_power_unit}）</b> ——
 * 机器 {@code thermal_power_unit} 的唯一控制器方块，自带
 * {@link ThermalPowerBlockEntity}（全新独立 BE，不共用 {@code GasMachineBlockEntity}）。
 *
 * <h2>🔴 形状口径照 GasMachineConsoleBlock</h2>
 * 普通 {@link Block} + {@link EntityBlock} + {@code FACING}（原版
 * {@code HORIZONTAL_FACING}，键名 {@code facing}）+ {@link MachinePalette#PALETTE}
 * （键名 {@code palette}，成型由 BE 刷 CLEAN / 拆解恢复 NEUTRAL）。
 * 不做成 Create 动力学方块：本机不接应力（汽轮机自转，{@code usesStress() == false}），
 * 应力 / FE / 物品 / 流体全部走独立端口。
 *
 * <h2>🔴 方块的职责边界</h2>
 * <ul>
 *   <li>放置 / 邻格变化 ⇒ 排一次结构核对 + 登记虚影请求（`onPlace` 只在服务端调用，
 *       虚影入队口自带客户端闸门，照搬既有中控台）；</li>
 *   <li>服务端 tick 只转发 BE 的 {@code serverTick()}（结构 / 燃烧 / 20 刻同步兜底）；</li>
 *   <li>拆机 ⇒ {@code dropContents()}：燃料槽掉出、水 / 液燃罐作废、燃烧室火口熄灭；</li>
 *   <li>空手右键：潜行 = 聊天栏报状态；普通 = 服务端打开专用面板（{@link ModThermalPower#openThermalPower}）。
 *       客户端不碰 BE 业务（只回 SUCCESS 让手臂摆动，与服务端结果一致）。</li>
 * </ul>
 */
public class ThermalPowerConsoleBlock extends Block implements EntityBlock {

    /** 水平朝向属性（与既有中控台同一原版单例，名字就是 {@code facing}）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /** 材质 palette（成型由 BE 刷 CLEAN，拆解恢复 NEUTRAL）。 */
    public static final net.minecraft.world.level.block.state.properties.EnumProperty<
            MachinePalette.Palette> PALETTE = MachinePalette.PALETTE;

    public ThermalPowerConsoleBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState()
                .setValue(FACING, Direction.NORTH)
                .setValue(PALETTE, MachinePalette.Palette.DEFAULT));
    }

    @Override
    protected MapCodec<? extends ThermalPowerConsoleBlock> codec() {
        return simpleCodec(ThermalPowerConsoleBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PALETTE);
    }

    /** 放下时中控台正面朝玩家（与既有中控台同口径）。 */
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

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    // ── BE / ticker ────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ThermalPowerBlockEntity(pos, state);
    }

    /**
     * 仅服务端跑 tick（结构核对 + 燃烧发电 + 燃烧室 BFS + 节流同步）；客户端只读同步 NBT。
     * <p>客户端返回 {@code null} 是刻意的：所有账只在服务端动（照气体机器中控台）。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof ThermalPowerBlockEntity machine) {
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
        if (level.getBlockEntity(pos) instanceof ThermalPowerBlockEntity machine) {
            machine.scheduleStructureValidation();
        }
    }

    /** 拆控制器：燃料槽掉出、水 / 液体燃料作废、燃烧室火口全灭（设计口径同既有中控台）。 */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && level.getBlockEntity(pos) instanceof ThermalPowerBlockEntity machine) {
            machine.dropContents();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * 空手右键：普通空手 ⇒ 服务端开专用面板；潜行空手 ⇒ 聊天栏报结构 / 运行状态。
     * <p>客户端只回 {@code SUCCESS}（不碰菜单 / BE），保证与旧中控台同一交互手感。
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (!player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        if (level.getBlockEntity(pos) instanceof ThermalPowerBlockEntity machine) {
            if (player.isShiftKeyDown()) {
                player.displayClientMessage(machine.statusComponent(), false);
            } else if (player instanceof ServerPlayer serverPlayer) {
                ModThermalPower.openThermalPower(serverPlayer, machine);
            }
        }
        return InteractionResult.SUCCESS;
    }
}
