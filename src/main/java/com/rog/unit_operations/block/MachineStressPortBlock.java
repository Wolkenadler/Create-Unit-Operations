/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.MachineStressPortBlockEntity;
import com.rog.unit_operations.multiblock.MachinePortPlacement;
import com.rog.unit_operations.multiblock.MachineRole;
import com.simibubi.create.content.kinetics.base.KineticBlock;
import com.simibubi.create.foundation.block.IBE;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>{@code machine_stress_port}</b> —— 通用多方块机器的应力口（铜色 4×4 轴孔）。
 *
 * <h2>🔴 它是<u>唯一</u>进 Create 传动网络的一格</h2>
 * 控制器本身<b>不是</b> {@link KineticBlock}、没有任何一面接轴；玩家把 Create 轴
 * 接在本端口的 {@code FACING} 面。{@link MachineStressPortBlockEntity} 作为
 * {@code KineticBlockEntity} 在网络里给出转速，控制器通过
 * {@code kineticSpeed()} <b>读</b>它；应力账也记在端口那张网络上
 * （{@code calculateStressApplied()} 反查控制器取 {@code stressApplied()}）。
 *
 * <h2>🔴 轴不贯穿</h2>
 * 只有 {@code FACING} 那一面 {@code hasShaftTowards} 为真；背面贴结构、其余面
 * 不接轴。否则玩家能从机器内部把轴插到端口背面，等于绕过「端口在外面」的设计。
 *
 * <h2>🔴 与竖炉端口的关系</h2>
 * 形状 / 行为照 {@code FurnaceStressPortBlock}，但<b>不写死竖炉布局</b>：
 * 放 / 拆通知与归属校验全部走 {@link MachinePortPlacement}（按
 * {@code MachineSpec} 反查）。这样同一支端口方块能给任意机器用。
 */
public class MachineStressPortBlock extends KineticBlock
        implements IBE<MachineStressPortBlockEntity> {

    /** 轴孔 / 朝外那一面。模型正面 = {@code north}，blockstate 四向旋转。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    public MachineStressPortBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends MachineStressPortBlock> codec() {
        return simpleCodec(MachineStressPortBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    /** 放下时优先抄附近匹配控制器的布局朝向；没有控制器才按玩家朝向。 */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction auto = MachinePortPlacement.autoFacing(
                context.getLevel(), context.getClickedPos(), MachineRole.STRESS);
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

    /** 传动轴沿 {@code FACING} 的法线。 */
    @Override
    public Direction.Axis getRotationAxis(BlockState state) {
        return state.getValue(FACING).getAxis();
    }

    /** 只有 {@code FACING} 那一面接轴；反查到不吃应力的控制器时整支端口不接轴（GAP-3）。 */
    @Override
    public boolean hasShaftTowards(LevelReader level, BlockPos pos, BlockState state,
                                   Direction face) {
        if (!acceptsShaftOn(state.getValue(FACING), face)) {
            return false;
        }
        // 2026-12-29 GAP-3：控制器不吃应力（纯 FE 工位 / 电解池）⇒ 应力口不接轴，
        // 不再「轴接得上但机器永远用不到」。反查不到控制器时保持可接轴（先铺轴后放控制器）。
        if (level instanceof Level world) {
            MachinePortPlacement.Found found = MachinePortPlacement.findControllerByFacing(
                    world, pos, MachineRole.STRESS, state.getValue(FACING));
            if (found != null && !found.controller().usesStress()) {
                return false;
            }
        }
        return true;
    }

    /** 纯函数真值点（自测可直接断言）：只有 {@code facing} 那一面接轴。 */
    public static boolean acceptsShaftOn(Direction facing, Direction face) {
        return facing != null && facing == face;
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
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachinePortPlacement.notifyController(level, pos, MachineRole.STRESS,
                state.getValue(FACING));
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                         boolean movedByPiston) {
        if (!state.is(newState.getBlock())) {
            MachinePortPlacement.notifyController(level, pos, MachineRole.STRESS,
                    state.getValue(FACING));
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── IBE ────────────────────────────────────────────────────────────────

    @Override
    public Class<MachineStressPortBlockEntity> getBlockEntityClass() {
        return MachineStressPortBlockEntity.class;
    }

    @Override
    public BlockEntityType<? extends MachineStressPortBlockEntity> getBlockEntityType() {
        return com.rog.unit_operations.bootstrap.ModMachinePorts.STRESS_BE.get();
    }
}
