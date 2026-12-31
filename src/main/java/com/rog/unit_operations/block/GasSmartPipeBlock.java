/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.GasSmartPipeBlockEntity;
import com.rog.unit_operations.gas.network.GasPropagator;
import com.rog.unit_operations.gas.network.GasSmartPipeFilter;

import com.simibubi.create.content.equipment.wrench.IWrenchable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>智能气体管（{@code unit_operations:gas_smart_pipe}）</b> —— 第 2 期新增，
 * 2026-12-29 六臂建模返工。
 *
 * <h2>🔴 2026-12-29：从「AXIS 直管」改成六臂连接状态机（继承 {@link GasPipeBlock}）</h2>
 * 用户报「智能气体管道建模也是缺失的」：旧版把智能管做成 {@code axis=x/y/z} 的直管，
 * 只有轴两端能连、模型是固定一根贯通直管；而普通气体管在 2026-12-29 已经换成
 * 「六向连接布尔 + CAP_DIR 死端管口 + 六个 CAP_* 布尔 + ISO_X 孤立朝向」的
 * multipart 建模。现在智能管<b>直接继承 {@link GasPipeBlock}</b>，完整复用同一套
 * 连接状态机（不是两本账）：
 * <ul>
 *   <li><b>状态</b>：{@code up/down/north/south/east/west} 六臂 + {@code WATERLOGGED}
 *       + {@code CAP_DIR}（单连接死端管口）+ 六个 {@code CAP_*} + {@code ISO_X}；</li>
 *   <li><b>放置</b>（{@link GasPipeBlock#getStateForPlacement}）：六向问
 *       {@link GasConnection#canConnectTo} 后走 {@link GasPipeBlock#updateBlockState}；
 *       同时按玩家水平朝向写 {@code ISO_X}（面朝东/西 ⇒ X，开口对人）；</li>
 *   <li><b>邻格变化</b>（{@link GasPipeBlock#updateShape}）：重算六臂 / cap_dir /
 *       CAP_*，连接态真变才排 HIGH tick；</li>
 *   <li><b>结构旋转 / 镜像</b>：继承 {@link GasPipeBlock#rotate} / {@link GasPipeBlock#mirror}
 *       （六臂 + CAP + CAP_DIR + ISO_X 一起变换）；</li>
 *   <li><b>输运</b>：{@link GasPipeBlock#canHaveFlowToward} 读六臂布尔 + CAP_DIR
 *       （不再只有轴两端）；</li>
 *   <li><b>🔴 六臂互连</b>：{@link GasConnection#canConnectTo} 对
 *       {@code instanceof GasPipeBlock} 无条件可连 —— 智能管现在也走这一支，所以
 *       两根新放的智能管 / 智能管 ↔ 普通管会像普通管一样互相长臂（不会死锁）。</li>
 * </ul>
 *
 * <h2>智能管自己的部分（本类只留这些）</h2>
 * <ul>
 *   <li><b>过滤门</b>：{@link #canPullFluidFrom(BlockEntity, FluidStack, BlockState, Direction)}
 *       读 BE 的 {@link GasSmartPipeBlockEntity#getFilterGas()}，规则委托纯类
 *       {@link GasSmartPipeFilter#matches(String, String)}（空栈放行 / 无过滤放行 /
 *       纯气按流体 id 精确匹配 / 混气只被「全部」放行）；6 个面全部生效；</li>
 *   <li><b>形状</b>：{@link #getShape}/{@link #getCollisionShape} 用纯类
 *       {@link GasSmartPipeShapes} 算：智能外壳 10³ + 各连接臂（8×8×4）+ cap_dir
 *       法兰（10×10×2）+ 孤立直管（iso_x 决定 X/Z），与 blockstate 的 multipart
 *       模型逐块一致；按 (六臂掩码, cap_dir, iso_x) 缓存；</li>
 *   <li><b>方块实体</b>：{@link #newBlockEntity} 返回 {@link GasSmartPipeBlockEntity}；
 *       {@link #getTicker} 在服务端调 {@code pipe.serverTick()}（客户端 null）；</li>
 *   <li><b>拓扑传播</b>：{@link #onPlace}/{@link #onRemove} 照旧调
 *       {@link GasPropagator#propagateChangedPipe}；</li>
 *   <li><b>扳手</b>：右击翻转 {@code ISO_X}（智能外壳 + 孤立直管朝向转 90°）并重传播
 *       + {@link GasPropagator#resetAffectedFluidNetworks}；潜行 + 扳手仍走
 *       {@link IWrenchable} 默认的拆管。</li>
 * </ul>
 *
 * <p>🔴 隔离：本类只引用 Create 的 {@link IWrenchable} 公开接口（扳手手势约定），
 * 不引用任何 Create 流体类；不登记 {@code GAS_HANDLER} / {@code FluidHandler.BLOCK}
 * （见 {@code ModGasSmartPipe}）。
 */
public class GasSmartPipeBlock extends GasPipeBlock {

    /**
     * 形状缓存按 (open 6 位 | (cap_dir+1) 3 位 | iso_x 1 位) 索引：最多 64×7×2 = 896
     * 格，取 1024。形状与 CAP_* 布尔 / WATERLOGGED 无关，所以不必按完整 BlockState 存。
     */
    private static final VoxelShape[] SHAPE_CACHE = new VoxelShape[1 << 10];

    /**
     * @param properties 方块属性（{@code ModGasBlocks#machineProperties()}：金属色、石级硬度、
     *                   需镐、金属声、{@code noOcclusion()}、活塞推不动、非红石导体）
     */
    public GasSmartPipeBlock(Properties properties) {
        // GasPipeBlock 的构造器负责 registerDefaultState（WATERLOGGED=false /
        // CAP_DIR=none / ISO_X=false / 六 cap=false）与 0.25F 碰撞参数。
        super(properties);
    }

    /**
     * 本类自己的状态编解码器（原版要求：{@code codec()} 指向具体子类构造器）。
     * 不覆写会继承 {@code simpleCodec(GasPipeBlock::new)} ⇒ 反序列化回普通管。
     */
    @Override
    protected MapCodec<? extends PipeBlock> codec() {
        return simpleCodec(GasSmartPipeBlock::new);
    }

    // ── 过滤门（智能管专属）────────────────────────────────────────────────

    /**
     * 无 BE 上下文的回落：没有过滤可读 ⇒ 按「无过滤」放行（空栈与实流都放行）。
     * 真正的过滤门走带 {@code owner} 的重载（{@code GasTransportState} 传 BE 进来）。
     */
    @Override
    public boolean canPullFluidFrom(FluidStack stack, BlockState state, Direction side) {
        return isPullAllowed(GasSmartPipeFilter.NONE, stack);
    }

    /**
     * <b>真正的过滤门</b>：读 BE 存的过滤气种，交给纯类 {@link GasSmartPipeFilter}。
     * 过滤在六个面都生效（不看 {@code side}，与 Create {@code SmartPipeBehaviour} 同口径）。
     */
    @Override
    public boolean canPullFluidFrom(BlockEntity owner, FluidStack stack, BlockState state,
                                    Direction side) {
        String filter = owner instanceof GasSmartPipeBlockEntity pipe
                ? pipe.getFilterGas()
                : GasSmartPipeFilter.NONE;
        return isPullAllowed(filter, stack);
    }

    /** 空栈放行；其余按过滤 id 精确匹配（纯类唯一判据）。 */
    private static boolean isPullAllowed(String filterGas, FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return true;
        }
        return GasSmartPipeFilter.matches(filterGas, fluidIdOf(stack));
    }

    /**
     * 一份流体栈的流体 id（如 {@code unit_operations:nitrogen}）；空栈 / 查不到 ⇒ 空串。
     * 纯类不能碰 MC 类型 ⇒「{@code FluidStack} → id 字符串」这一步住在方块层。
     */
    public static String fluidIdOf(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return "";
        }
        Fluid fluid = stack.getFluid();
        if (fluid == null) {
            return "";
        }
        ResourceLocation id = BuiltInRegistries.FLUID.getKey(fluid);
        return id == null ? "" : id.toString();
    }

    // ── 形状：智能外壳 + 六臂 + 法兰 + 孤立直管（盒表在纯类 GasSmartPipeShapes）──

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return shapeFor(state);
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return shapeFor(state);
    }

    /**
     * 把一个方块态折成 {@link GasSmartPipeShapes#boxes(boolean[], int, boolean)} 的
     * 三个入参并查缓存：六臂布尔 → {@code open[Direction.ordinal()]}；{@code cap_dir}
     * → 0..5（{@code none} ⇒ -1）；{@code iso_x} 原样。
     *
     * <p>方向序不靠 {@code Direction.values()} 的隐式顺序：按下标逐条写死到
     * {@link GasSmartPipeShapes#DOWN}..{@link GasSmartPipeShapes#EAST}，与纯类同尺。
     */
    private static VoxelShape shapeFor(BlockState state) {
        boolean[] open = new boolean[GasSmartPipeShapes.DIR_COUNT];
        int mask = 0;
        for (Direction d : Direction.values()) {
            int index = shapeIndexOf(d);
            boolean on = state.getValue(PipeBlock.PROPERTY_BY_DIRECTION.get(d));
            open[index] = on;
            if (on) {
                mask |= 1 << index;
            }
        }
        int capIdx = shapeIndexOf(state.getValue(CAP_DIR));
        boolean isoX = state.getValue(ISO_X);
        int key = mask | ((capIdx + 1) << 6) | ((isoX ? 1 : 0) << 9);
        VoxelShape cached = SHAPE_CACHE[key];
        if (cached == null) {
            VoxelShape shape = Shapes.empty();
            for (int[] b : GasSmartPipeShapes.boxes(open, capIdx, isoX)) {
                shape = Shapes.or(shape, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));
            }
            SHAPE_CACHE[key] = shape;
            cached = shape;
        }
        return cached;
    }

    /** 原版方向 → {@link GasSmartPipeShapes} 方向下标（0..5，逐条写死不靠 ordinal）。 */
    private static int shapeIndexOf(Direction direction) {
        return switch (direction) {
            case DOWN -> GasSmartPipeShapes.DOWN;
            case UP -> GasSmartPipeShapes.UP;
            case NORTH -> GasSmartPipeShapes.NORTH;
            case SOUTH -> GasSmartPipeShapes.SOUTH;
            case WEST -> GasSmartPipeShapes.WEST;
            case EAST -> GasSmartPipeShapes.EAST;
        };
    }

    /** {@code cap_dir} 枚举 → {@link GasSmartPipeShapes} 方向下标；{@code NONE} → -1。 */
    private static int shapeIndexOf(GasPipeBlock.CapSide cap) {
        if (cap == null) {
            return GasSmartPipeShapes.NO_CAP;
        }
        return switch (cap) {
            case NONE -> GasSmartPipeShapes.NO_CAP;
            case DOWN -> GasSmartPipeShapes.DOWN;
            case UP -> GasSmartPipeShapes.UP;
            case NORTH -> GasSmartPipeShapes.NORTH;
            case SOUTH -> GasSmartPipeShapes.SOUTH;
            case WEST -> GasSmartPipeShapes.WEST;
            case EAST -> GasSmartPipeShapes.EAST;
        };
    }

    // ── 方块实体 ───────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new GasSmartPipeBlockEntity(pos, state);
    }

    /** 服务端 ticker（输运层每刻推进）；客户端返回 {@code null}。 */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof GasSmartPipeBlockEntity pipe) {
                pipe.serverTick();
            }
        };
    }

    // ── 拓扑变化 → 泵压重传播 ──────────────────────────────────────────────

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        if (level.isClientSide) {
            return;
        }
        GasPropagator.propagateChangedPipe(level, pos, state);
        super.onPlace(state, level, pos, oldState, movedByPiston);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!level.isClientSide && !state.is(newState.getBlock())) {
            GasPropagator.propagateChangedPipe(level, pos, state);
        }
        // 🔴 super.onRemove 负责 level.removeBlockEntity(pos)（漏掉 = 孤儿 BE）。
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── 扳手：翻转 ISO_X（智能外壳 / 孤立直管朝向转 90°）+ 重传播 ───────────

    /**
     * 扳手右击后的状态：{@code ISO_X} 取反（Z ↔ X）。六臂连接由邻居自动决定，
     * 不再需要旧版的 {@code axis} 循环；{@code iso_x} 让智能外壳与孤立直管一起转 90°。
     */
    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return state.setValue(ISO_X, !state.getValue(ISO_X));
    }

    /**
     * 扳手右击 ⇒ 翻转 {@code ISO_X}（保留含水 / 六臂 / cap_dir），并在服务端重传播泵压
     * + 重置受影响网络。潜行 + 扳手仍走 {@link IWrenchable} 默认的
     * {@code onSneakWrenched}（拆下来）。
     */
    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        BlockState rotated = getRotatedBlockState(state, context.getClickedFace());
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        level.setBlockAndUpdate(pos, rotated);
        IWrenchable.playRotateSound(level, pos);
        GasPropagator.propagateChangedPipe(level, pos, rotated);
        GasPropagator.resetAffectedFluidNetworks(level, pos, null);
        return InteractionResult.SUCCESS;
    }
}
