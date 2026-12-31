/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.SortingTableBlockEntity;
import com.rog.unit_operations.bootstrap.ModLowGrade;
import com.simibubi.create.content.kinetics.base.KineticBlock;
import com.simibubi.create.content.kinetics.belt.BeltBlock;
import com.simibubi.create.content.logistics.depot.DepotBlock;
import com.simibubi.create.foundation.block.IBE;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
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
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>分选机 / 摇床（{@code sorting_table}）—— 独立第 20 类机器，单方块，应力驱动</b>。
 *
 * <h2>🔴 为什么是「独立方块」，不是第 20 个 {@code StationKind}</h2>
 * 用户纪律：<b>不改 19 站的 {@link StationKind} 枚举 / 计数 / 端口表</b>。
 * 分选机不参与芯片链的 19 站口径，也不共享它们的配方类型
 * （{@code unit_operations:sorting} 是独立类型，见 {@code SortingRecipe}）。
 *
 * <h2>🔴 输入 / 输出走 Create 的物流</h2>
 * 主路径不靠内部槽：物品在<b>正下方 1 / 2 格</b>的传送带或置物台上，
 * BE 每 tick 扫它们（与 {@code ProcessStationBlockEntity} 同一套
 * {@code TransportedItemStackHandlerBehaviour} 协议）；分选完把产物
 * <b>放回带 / 台</b>，下游的漏斗 / 机械臂照常抽走。
 * 2026-12-29 起另给 v5 布局的 {@code item_input_port}/{@code item_output_port}
 * 一组真实端口缓冲（输入 1 格只插、输出 4 格只抽，见
 * {@code SortingTableBlockEntity#tickBuffer()}）；本机不吃 FE。
 *
 * <h2>🔴 轴在背面</h2>
 * 正面 = {@link #FACING}（模型 authored {@code north}）；轴口只在<b>背面</b>，
 * 不贯穿、不对面。没有 FE 端子 —— 分选是纯机械工序（摇床 / 筛分）。
 * 轴的旋转由 {@code StationShaftRenderer.SHAFT} 那份模型在 BER 里画
 * （见 {@code SortingTableRenderer}），入体处由静态模型的齿轮箱壳体包住。
 */
public class SortingTableBlock extends KineticBlock implements IBE<SortingTableBlockEntity> {

    /** 正面朝向（水平四向）。模型正面 = {@code north}。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /**
     * @param properties 方块属性（金属机件口径，见 {@code ModLowGrade})
     */
    public SortingTableBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends SortingTableBlock> codec() {
        return simpleCodec(SortingTableBlock::new);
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

    /** 旋转轴 = 背面那条水平轴（= 正面朝向的轴）。 */
    @Override
    public Direction.Axis getRotationAxis(BlockState state) {
        return state.getValue(FACING).getAxis();
    }

    /** <b>只有背面能接轴</b>：正面是筛床面板，其余面不贯穿。 */
    @Override
    public boolean hasShaftTowards(LevelReader level, BlockPos pos, BlockState state, Direction face) {
        return face == state.getValue(FACING).getOpposite();
    }

    /**
     * <b>允许分选机悬空贴在传送带 / 置物台上方</b>。
     * <p>理由逐字同 {@code ProcessStationBlock#canSurvive}：Create 的
     * {@link BeltBlock} 是 4/16 薄板、{@link DepotBlock} 是 13/16 的 casing，
     * 原版支撑规则<b>不放行</b>；不重写就根本放不上去。
     * <p>用户口径「隔一格或贴在上面，由功能决定」⇒ 正下方 1 格或 2 格都放行。
     */
    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        return isBeltOrDepot(level, pos.below())
                || isBeltOrDepot(level, pos.below(2))
                || super.canSurvive(state, level, pos);
    }

    private static boolean isBeltOrDepot(LevelReader level, BlockPos pos) {
        Block block = level.getBlockState(pos).getBlock();
        return block instanceof BeltBlock || block instanceof DepotBlock;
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
     * <b>摇床工作时的筛屑粒子</b>（纯客户端、只影响观感）。
     * <p>只在本机<b>真的在分选</b>时、且玩家 8 格内才发；每 6 刻一次。
     * 不替代护目镜读数（进度 / 收率在那边），只是让远处也能看出「这台在动」。
     */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (!level.isClientSide) {
            return;
        }
        SortingTableBlockEntity be = level.getBlockEntity(pos)
                instanceof SortingTableBlockEntity table ? table : null;
        if (be == null || !be.isSorting() || random.nextInt(6) != 0) {
            return;
        }
        if (level.getNearestPlayer(pos.getX() + 0.5D, pos.getY() + 0.5D,
                pos.getZ() + 0.5D, 8.0D, false) == null) {
            return;
        }
        level.addParticle(ParticleTypes.CRIT,
                pos.getX() + 0.5D + (random.nextDouble() - 0.5D) * 0.55D,
                pos.getY() + 0.72D,
                pos.getZ() + 0.5D + (random.nextDouble() - 0.5D) * 0.55D,
                (random.nextDouble() - 0.5D) * 0.01D, 0.012D,
                (random.nextDouble() - 0.5D) * 0.01D);
    }

    /**
     * <b>拆控制器 ⇒ 把端口缓冲（输入 1 格 / 输出 4 格）吐到世界里</b>。
     * <p>与工位 / 磁压机 / 化学池同一口径：拆机不让缓冲物品静默消失。
     */
    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                         boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && level.getBlockEntity(pos) instanceof SortingTableBlockEntity be) {
            be.dropContents();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── IBE ────────────────────────────────────────────────────────────────

    @Override
    public Class<SortingTableBlockEntity> getBlockEntityClass() {
        return SortingTableBlockEntity.class;
    }

    @Override
    public BlockEntityType<? extends SortingTableBlockEntity> getBlockEntityType() {
        return ModLowGrade.BE.get();
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SortingTableBlockEntity(pos, state);
    }
}
