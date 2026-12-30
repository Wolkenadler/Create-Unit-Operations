/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.FilterPressBlockEntity;
import com.simibubi.create.content.equipment.wrench.IWrenchable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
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
 * <b>压滤机顶块（结构件，无 BE）</b> —— 1×1×2 板框压滤机的上半格。
 *
 * <h2>🔴 只能放在底块正上方</h2>
 * 压滤机是<b>两块竖直叠放</b>的机器：底块 {@link FilterPressBottomBlock} 是控制器 +
 * BE，顶块是液压压头 / 背轴的结构件。
 * <ul>
 *   <li>放置：正下方不是底块 ⇒ {@link #getStateForPlacement} 返回 {@code null}，
 *       物品放不下去；</li>
 *   <li>存活：{@link #canSurvive} 也只认底块，底块没了顶块不该继续存在；</li>
 *   <li>朝向：顶块的 {@code FACING} 在放下时<b>照抄底块</b>，保证压头 / 背轴与
 *       底块的端口面永远对同一侧。</li>
 * </ul>
 *
 * <h2>🔴 拆顶块 ≠ 拆整机</h2>
 * 拆顶块只让机器停下（底块 BE 的 {@link FilterPressBlockEntity#structureComplete()}
 * 返回 false），底块与里面剩余的滤布 / 滤饼 / 浆料都保留。这条语义在
 * {@link #onRemove} 里只做「通知 BE 停下」，<b>不</b>去动底块。
 *
 * <h2>🔴 没有应力轴（2026-11-23 修正）</h2>
 * 压滤机的应力轴 / 轴承在<b>底块背面</b>（BE 与 Create 轴都在底块）。顶块只有
 * 液压压头 / 顶架，<b>不接线、不参与传动</b>。它的 {@code FACING} 由底块派生：
 * 底块被扳手旋转 / 邻居更新 / BE 每 tick 都会把新的朝向同步过来。
 *
 * <h2>🔴 扳手旋转</h2>
 * 本类实现 {@link IWrenchable} 但 {@link #onWrenched} <b>拒绝旋转</b>：单独转顶块
 * 没有意义（它必须跟底块一致）。要转向请用扳手转<b>底块</b>，顶块会跟随。
 *
 * <h2>🔴 为什么本类没有 BE / 没有能力</h2>
 * 端口（浆料 / 滤液 / 滤布 / 滤饼）全在底块 BE 上；顶块只是「让机器看起来完整、
 * 让压头有地方装」的结构件。给它挂 BE 只会多一份要同步的账。
 */
@Deprecated
public class FilterPressTopBlock extends Block implements IWrenchable {

    /** 正面朝向（水平四向）；与底块同名同义，放下时从底块复制。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /**
     * @param properties 方块属性
     */
    public FilterPressTopBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends FilterPressTopBlock> codec() {
        return simpleCodec(FilterPressTopBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    /**
     * <b>只允许放在底块正上方，且朝向照抄底块。</b>
     *
     * @param context 放置上下文
     * @return 对齐后的状态；正下方不是底块时返回 {@code null}（放不下去）
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockPos below = context.getClickedPos().below();
        BlockState belowState = context.getLevel().getBlockState(below);
        if (belowState.getBlock() instanceof FilterPressBottomBlock) {
            return defaultBlockState().setValue(FACING,
                    belowState.getValue(FilterPressBottomBlock.FACING));
        }
        return null;
    }

    /**
     * <b>正下方必须是底块</b>。
     *
     * <p>顶块没有自己独立的生存条件 —— 它存在的前提就是底块在下面。
     * 底块被拆时 {@link FilterPressBottomBlock#onRemove} 会主动把顶块一起破坏掉落，
     * 所以正常流程不会留下「顶块悬空」；本方法只兜住放置 / 结构更新的边界。
     */
    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        return level.getBlockState(pos.below()).getBlock() instanceof FilterPressBottomBlock;
    }

    /**
     * <b>拒绝单独用扳手旋转顶块</b>：朝向由底块派生，转顶块没有意义。
     *
     * <p>返回 {@link InteractionResult#SUCCESS} 表示「这次扳手点击已被处理」，
     * 但不改任何方块状态。要转向请转底块（{@link FilterPressBottomBlock#updateAfterWrenched}
     * 会把顶块同步过去）。
     */
    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        return InteractionResult.SUCCESS;
    }

    /**
     * 底块邻居变化 ⇒ 兜底把顶块朝向同步成底块朝向（覆盖扳手之外的旋转来源）。
     * <p>真正的同步逻辑只有一份：{@link FilterPressBottomBlock#syncTopFacing}。
     */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos,
                                   Block neighborBlock, BlockPos fromPos, boolean movedByPiston) {
        super.neighborChanged(state, level, pos, neighborBlock, fromPos, movedByPiston);
        if (level.isClientSide) {
            return;
        }
        BlockPos belowPos = pos.below();
        BlockState below = level.getBlockState(belowPos);
        if (below.getBlock() instanceof FilterPressBottomBlock) {
            FilterPressBottomBlock.syncTopFacing(level, belowPos, below);
        }
    }

    /**
     * <b>顶块被拆</b>：通知底块 BE 停下（不碰底块、不吐内容物）。
     *
     * <p>底块 BE 本来每 tick 也会检测顶块是否在（{@link FilterPressBlockEntity#tick()}），
     * 这里提前把状态收干净，护目镜 / 客户端下一拍就知道「没在跑」。
     */
    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                         boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && !level.isClientSide
                && level.getBlockEntity(pos.below()) instanceof FilterPressBlockEntity be) {
            be.onTopRemoved();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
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
}
