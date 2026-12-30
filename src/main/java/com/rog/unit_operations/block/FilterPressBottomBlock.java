/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.FilterPressBlockEntity;
import com.rog.unit_operations.bootstrap.ModFilterPress;
import com.rog.unit_operations.bootstrap.ModRareEarthItems;
import com.simibubi.create.content.equipment.wrench.IWrenchable;
import com.simibubi.create.content.kinetics.base.KineticBlock;
import com.simibubi.create.foundation.block.IBE;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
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
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>压滤机底块（控制器 + BE）</b> —— 1×1×2 板框压滤机的下半格。
 *
 * <h2>🔴 结构：底块是控制器，顶块是结构件</h2>
 * 底块 = 滤板组 + 滤布 + 滴液盘（模型），并承载唯一的
 * {@link FilterPressBlockEntity}；顶块 {@link FilterPressTopBlock} 只是液压压头 /
 * 背轴的结构件，<b>没有 BE</b>。玩家逐块放：先放底块，再在正上方放顶块。
 *
 * <h2>🔴 动力：Create {@link KineticBlock}</h2>
 * 背面（{@code FACING} 的反向）是应力轴。用 Create 的公开接口（应力网络 / 转速 /
 * 传动 / 扳手语义）而不是另起一套。{@link #getRotationAxis} 与
 * {@link #hasShaftTowards} 都只认背面 —— 「轴不贯穿」。
 * <p>🔴 <b>可见的轴 / 轴承也在这块背面</b>：静态模型带深色轴承板，BER 从板里
 * 画出转动的铜色轴（{@code filter_press_bottom_shaft}）。顶块没有轴、不接线。
 *
 * <h2>🔴 扳手旋转（2026-11-23 修正）</h2>
 * 本类经 {@link KineticBlock}（→ {@code IRotate}）继承 {@link IWrenchable} 的扳手语义，
 * 并覆写 {@link #getRotatedBlockState} 让扳手每次转 90°；在 {@link #updateAfterWrenched}
 * 里把正上方的顶块 {@code FACING} 同步成新朝向。{@link FilterPressTopBlock} 自己
 * 拒绝单独旋转（朝向由底块派生）。另外 {@link #neighborChanged} 与 BE 的每 tick
 * {@code ensureTopAligned()} 是两条兜底，任何来源的底块旋转都不会留下错位的顶块。
 *
 * <h2>🔴 端口按面分派</h2>
 * 面的真值表在纯类 {@link FilterPressPorts}（左浆料 / 右滤液 / 顶前滤布 / 前底滤饼）。
 * 本类只回答「哪一面是轴」；物品 / 流体能力的面分派在 BE 与
 * {@link ModFilterPress#registerCapabilities}。
 *
 * <h2>🔴 拆任一格都要处理结构</h2>
 * <ul>
 *   <li>拆<b>底块</b>：先把 BE 里的滤布 / 滤饼 / 整桶流体吐出来，再把正上方的顶块
 *       {@link Block#destroyBlock 破坏并掉落}（不让它悬空）；</li>
 *   <li>拆<b>顶块</b>：底块保留，BE 下一 tick 检测到顶块缺失后停止加工
 *       （见 {@link FilterPressBlockEntity#structureComplete()}）。</li>
 * </ul>
 * 顶块永远不能单独放置（{@link FilterPressTopBlock#getStateForPlacement} 返回 null）。
 */
@Deprecated
@SuppressWarnings("deprecation")   // IWrenchable#getRotatedBlockState 在 Create 6.0.10 里带 @Deprecated
public class FilterPressBottomBlock extends KineticBlock
        implements IBE<FilterPressBlockEntity> {

    /** 正面朝向（水平四向）。模型正面 = {@code north}（与 staging blockstate 一致）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /**
     * @param properties 方块属性
     */
    public FilterPressBottomBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends FilterPressBottomBlock> codec() {
        return simpleCodec(FilterPressBottomBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // 正面朝向玩家 ⇒ 接轴的背面在玩家背后。
        return defaultBlockState().setValue(FACING,
                context.getHorizontalDirection().getOpposite());
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    // ── 扳手旋转 / 顶块朝向同步（2026-11-23 修正）──────────────────────────

    /**
     * <b>扳手每次转 90°</b>（只转水平四向）。
     *
     * <p>Create 的 {@link IWrenchable} 默认实现只认
     * {@code HorizontalKineticBlock.HORIZONTAL_FACING} / {@code DirectionalKineticBlock.FACING}
     * 等它自己的属性；本类用的是 {@link HorizontalDirectionalBlock#FACING} ⇒
     * 必须显式覆写，否则扳手会「按了没反应」。
     */
    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return state.rotate(Rotation.CLOCKWISE_90);
    }

    /**
     * <b>转完底块，立刻把顶块 FACING 同步过去</b>（默认 {@code onWrenched} 在
     * {@code switchToBlockState} 之前调用本方法）。
     *
     * <p>顶块没有自己的朝向意志：它只是液压压头 / 顶架，朝向必须与底块一致，
     * 否则结构判定会把它判成「错位」并停机。
     */
    @Override
    public BlockState updateAfterWrenched(BlockState newState, UseOnContext context) {
        // 默认实现就是 Block.updateFromNeighbourShapes；这里显式写出来，
        // 因为 IWrenchable 是通过 KineticBlock → IRotate 间接继承的，
        // 不能用 IWrenchable.super 调默认方法。
        BlockState updated = Block.updateFromNeighbourShapes(newState,
                context.getLevel(), context.getClickedPos());
        syncTopFacing(context.getLevel(), context.getClickedPos(), updated);
        return updated;
    }

    /**
     * 把正上方顶块的 {@code FACING} 同步成底块的 {@code FACING}。
     *
     * <p>🔴 只在服务端写方块；没有顶块 / 朝向已一致时什么都不做。三个调用点：
     * ① 扳手 {@link #updateAfterWrenched}；② 底块 {@link #neighborChanged}；
     * ③ BE 每 tick 的 {@code ensureTopAligned()}（任何来源的旋转都收敛）。
     *
     * @param level       世界
     * @param bottomPos   底块位置
     * @param bottomState 底块状态（提供目标 {@code FACING}）
     */
    public static void syncTopFacing(Level level, BlockPos bottomPos, BlockState bottomState) {
        if (level == null || level.isClientSide || bottomState == null
                || !bottomState.hasProperty(FACING)) {
            return;
        }
        BlockPos above = bottomPos.above();
        BlockState top = level.getBlockState(above);
        if (top.getBlock() instanceof FilterPressTopBlock
                && top.hasProperty(FilterPressTopBlock.FACING)
                && top.getValue(FilterPressTopBlock.FACING) != bottomState.getValue(FACING)) {
            // flag 3 = 通知邻居 + 发客户端更新（顶块模型 / BE 结构判定立刻跟上）。
            level.setBlock(above, top.setValue(FilterPressTopBlock.FACING,
                    bottomState.getValue(FACING)), 3);
        }
    }

    /**
     * 底块邻居变化 ⇒ 兜底同步一次顶块朝向（覆盖非扳手来源的旋转 / 数据包改状态）。
     */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos,
                                   Block neighborBlock, BlockPos fromPos, boolean movedByPiston) {
        super.neighborChanged(state, level, pos, neighborBlock, fromPos, movedByPiston);
        syncTopFacing(level, pos, state);
    }

    /**
     * <b>旋转轴 = 背面那条水平轴</b>（应力轴）。
     *
     * <p>背面 = {@code FACING.getOpposite()}；它的 {@code getAxis()} 只可能是 X / Z
     * （水平四向）⇒ 不贯穿、也不是竖直轴。
     */
    @Override
    public Direction.Axis getRotationAxis(BlockState state) {
        return state.getValue(FACING).getOpposite().getAxis();
    }

    /**
     * <b>只有背面能接轴</b>。
     *
     * <p>正面是面板 / 端口，左右是流体口，顶面被顶块压头占住，底面是滴液盘 ——
     * 这些面都不接传动。判据与 {@link #getRotationAxis} 同源（{@code getOpposite()}）。
     */
    @Override
    public boolean hasShaftTowards(LevelReader level, BlockPos pos, BlockState state, Direction face) {
        return face == state.getValue(FACING).getOpposite();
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

    /**
     * <b>右键塞滤布</b>（漏斗 / 传送带 / 机械手之外的兜底手动路径）。
     *
     * <p>只接受 {@link ModRareEarthItems#FILTER_CLOTH_ITEM}；塞进入口格后扣手里 1 件
     * （创造模式不扣，与工程既有的电极 / 进料交互同口径）。滤饼只能从
     * {@link FilterPressPorts.ItemRole} 给出的面抽走，不能用手右右键「搬」——
     * 本类不提供取出路径，保持与「前 / 底物品口」的自动化语义一致。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        if (stack.isEmpty() || !stack.is(ModRareEarthItems.FILTER_CLOTH_ITEM.get())) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide) {
            return ItemInteractionResult.SUCCESS;
        }
        if (!(level.getBlockEntity(pos) instanceof FilterPressBlockEntity be)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (!be.insertCloth(stack)) {
            return ItemInteractionResult.FAIL;
        }
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        return ItemInteractionResult.SUCCESS;
    }

    /**
     * <b>底块被拆 / 被替换</b>：吐出 BE 内容物，并把正上方的顶块一起破坏掉落。
     *
     * <p>🔴 顶块必须一起处理 —— 否则会留下一个悬空的 1 格结构件，玩家再想拆
     * 还得先搭脚手架，而且 BE 已消失、顶块永远等不到底块。
     * <p>🔴 只在<b>真正换成了别的方块</b>时做（{@code state.is(newState.getBlock())}
     * 为 false）；箱子 / 活塞搬动等「同方块状态更新」不走这条分支。
     */
    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                         boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && !level.isClientSide) {
            if (level.getBlockEntity(pos) instanceof FilterPressBlockEntity be) {
                be.dropContents();
            }
            BlockPos above = pos.above();
            if (level.getBlockState(above).getBlock() instanceof FilterPressTopBlock) {
                // dropBlock = true ⇒ 走顶块自己的掉落表（掉一个 filter_press_top 物品）。
                level.destroyBlock(above, true);
            }
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── IBE ────────────────────────────────────────────────────────────────

    @Override
    public Class<FilterPressBlockEntity> getBlockEntityClass() {
        return FilterPressBlockEntity.class;
    }

    @Override
    public BlockEntityType<? extends FilterPressBlockEntity> getBlockEntityType() {
        return ModFilterPress.BE.get();
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new FilterPressBlockEntity(pos, state);
    }
}
