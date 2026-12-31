/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.multiblock.MachinePortPlacement;
import com.rog.unit_operations.multiblock.MachineRole;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>通用物品端口的基类</b>（{@code item_input_port} / {@code item_output_port} 共用）。
 *
 * <h2>🔴 输入 / 输出是<b>两个方块</b>，不是同一方块的两个模式</h2>
 * 用户口径「独立物品进/出口」。做成两个方块 + 两个 block id 的好处：
 * <ul>
 *   <li>创造栏里看得到、拆得下、放得回；</li>
 *   <li>能力注册按方块分派，<b>不存在</b>「右击切换模式」这种会与成型判定打架的状态；</li>
 *   <li>布局表里 {@link MachineRole#ITEM_IN} / {@link MachineRole#ITEM_OUT} 各一格，
 *       反查无歧义。</li>
 * </ul>
 *
 * <h2>🔴 它自己<u>不</u>持有物品</h2>
 * 端口只是<b>控制器槽位的一扇门</b>：能力 provider 反查到控制器后，把
 * {@code controller.inputItems()} / {@code outputItems()} 交给外部。
 * 端口里不存 ItemStack ⇒ 拆端口不会掉出机器里的料（料在控制器 BE 里，
 * 拆控制器时才统一掉）。
 *
 * <h2>🔴 为什么没有 BE</h2>
 * 物品能力走 {@code RegisterCapabilitiesEvent#registerBlock}（方块级），
 * 漏斗 / 机械臂 / 溜槽都按能力查，不需要 {@code getBlockEntity}。
 * 少一个 BE = 少一份存档 + 少一次 ticker 解析。
 *
 * <h2>朝向</h2>
 * {@code FACING} = <b>朝外</b>那一面（玩家从机器外侧放端口时，它朝玩家）。
 * 放下时若附近已有布局匹配的控制器，会<b>自动抄</b>布局算出的朝向；否则
 * 回退到玩家朝向。放反了不会成型（见 {@link MachineSpec} 的成型判定）。
 */
public abstract class MachineItemPortBlock extends Block {

    /** 端口朝外那一面。模型正面 = {@code north}，blockstate 四向旋转。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /** 本实例是输入口还是输出口（由子类构造时固定）。 */
    private final MachineRole role;

    /**
     * @param properties 方块属性（与其它金属机件同一份口径）
     * @param role       只能是 {@link MachineRole#ITEM_IN} / {@link MachineRole#ITEM_OUT}
     */
    protected MachineItemPortBlock(BlockBehaviour.Properties properties, MachineRole role) {
        super(properties);
        if (!role.isItemPort()) {
            // 构造期炸：把「输入口被误注册成 FE 角色」这种配置错误挡在最前面。
            throw new IllegalArgumentException("物品端口的角色必须是 ITEM_IN / ITEM_OUT: " + role);
        }
        this.role = role;
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    /** @return 本端口角色（能力 provider / 自测读它） */
    public MachineRole role() {
        return this.role;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    /**
     * 放下时定朝向：优先抄附近匹配控制器的布局朝向；没有控制器才按玩家朝向。
     * <p>🔴 这一步只是「便民」——放反了仍然能放下，只是不成型，玩家可以拆了重放。
     * 不做「放反就拒绝放置」，否则在控制器之前先摆端口的搭法会被挡住。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        Direction auto = MachinePortPlacement.autoFacing(level, pos, this.role);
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

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    // ── 放 / 拆 ⇒ 控制器重识别一次（端口是必需结构格）──────────────────────

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachinePortPlacement.notifyController(level, pos, this.role, state.getValue(FACING));
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())) {
            MachinePortPlacement.notifyController(level, pos, this.role, state.getValue(FACING));
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
