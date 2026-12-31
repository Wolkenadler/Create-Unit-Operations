/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.MachineFePortBlockEntity;
import com.rog.unit_operations.multiblock.MachinePortPlacement;
import com.rog.unit_operations.multiblock.MachineRole;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>{@code machine_fe_port}</b> —— 通用多方块机器的 FE 电力口（蓝色端子）。
 *
 * <h2>🔴 只从朝外那一面暴露 FE</h2>
 * provider（{@code ModBlockCapabilities#energyOfMachineFePort}）只在
 * {@code side == FACING} 时把<b>控制器的蓄电罐</b>交出去。其余五面返回 null。
 * 六面全开的症状是「连接器贴哪一面都能充」—— 模型上的蓝色端子就没有意义了，
 * 也等于允许从机器内部接线。
 *
 * <h2>🔴 为什么必须有「存在性 BE」</h2>
 * 创想附加 1.7.2 的 {@code ConnectorMode.test(Level, BlockPos, Direction)}
 * 第一件事是 {@code level.getBlockEntity(pos)}，为 null 直接 {@code None}，
 * <b>根本走不到能力查询</b>。所以这一格必须有一个（哪怕什么都不做的）BE，
 * 否则连接器自动模式永远识别不到。BE 不 tick、不同步、不渲染。
 *
 * <h2>🔴 它自己不当电池</h2>
 * 端口不存电量。provider 返回的是控制器 BE 那一个 {@code MachineEnergyStorage}
 * 实例 —— 外面的读数与机器里的账天然同源。
 */
public class MachineFePortBlock extends Block implements EntityBlock {

    /** 蓝色端子朝外那一面。模型正面 = {@code north}，blockstate 四向旋转。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /**
     * <b>{@code machine_fe_port} 单口最大抽取上限（FE/t）= 65,536</b> —— 2026-12-29 电力接口上限提升
     * （设计：{@code 预览/电力连接器-20261229/design.md} §6）：覆盖所有机器峰值（太阳能正午 65,536）。
     * <ul>
     *   <li>实际每台仍受自身 {@code maxExtract} 限制：火电 8,192 / 燃料电池 16,384 / 太阳能 65,536；</li>
     *   <li>provider（{@code ModBlockCapabilities#energyOfMachineFePort}）仍只从朝外面暴露控制器蓄电罐，
     *       但包一层 {@link FePortCapStorage}：每刻合计 ≤ {@code min(源 maxExtract, 65,536)}，
     *       跨多个连接器共享（同一个 FE 口方块 6 面各最多 1 个连接器，合计不超 65,536）。</li>
     * </ul>
     */
    public static final int FE_PORT_CAP = 65_536;

    public MachineFePortBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends MachineFePortBlock> codec() {
        return simpleCodec(MachineFePortBlock::new);
    }

    /** 存在性 BE（连接器自动模式的前提；0 tick / 0 包）。 */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new MachineFePortBlockEntity(pos, state);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    /** 放下时优先抄附近匹配控制器的布局朝向；没有控制器才按玩家朝向。 */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction auto = MachinePortPlacement.autoFacing(
                context.getLevel(), context.getClickedPos(), MachineRole.FE);
        Direction facing = auto != null
                ? auto
                : context.getHorizontalDirection().getOpposite();
        return defaultBlockState().setValue(FACING, facing);
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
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

    // ── 放 / 拆 ⇒ 控制器重识别一次（端口是必需结构格）──────────────────────

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachinePortPlacement.notifyController(level, pos, MachineRole.FE, state.getValue(FACING));
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())) {
            MachinePortPlacement.notifyController(level, pos, MachineRole.FE,
                    state.getValue(FACING));
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
