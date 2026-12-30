/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.GasValveBlockEntity;
import com.rog.unit_operations.gas.network.GasPropagator;
import com.rog.unit_operations.gas.network.GasTransportBlock;
import com.rog.unit_operations.bootstrap.ModGasBlocks;

import net.neoforged.neoforge.fluids.FluidStack;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.SimpleWaterloggedBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>气体阀门（{@code unit_operations:gas_valve}）</b> —— 红石控制的<b>分路闸</b>，
 * 插在任意一段 {@code gas_pipe} 中间起作用。
 *
 * <h2>🔴 一句话定位（用户 2026-10-03 裁定）</h2>
 * <b>泵 = 总闸（动力层，手轮开关）；阀 = 分路闸（管路层，红石开关）。</b>
 * 泵决定整条线有没有气；本阀插在<b>某一支</b>管段上，只决定那一支通不通 ⇒
 * 选路 / 隔离氯氢两路 / 检修时切断一段 / 安全联锁。
 *
 * <h2>🔴 2026-10-05 P7：不再继承 Create 的 {@code FluidValveBlock}（自建）</h2>
 * 用户口径「<b>只继承行为、代码重构</b>」（{@code 思路-自建气体管网.md} §〇#5）：
 * 整条气体线（管道 / 罐 / 阀 / 分气池）都不再继承 Create 的流体类。本类现在是
 * <b>原版 {@link Block} + {@link EntityBlock}</b>，四件事全部自建：
 * <ol>
 *   <li><b>属性 / 状态机</b> —— {@code facing} / {@code axis_along_first} /
 *       {@code enabled} / {@code waterlogged} 四个属性名<b>逐个沿用</b>（前两个之外
 *       都是原版属性；{@code axis_along_first} 是本类的自定义同名
 *       {@link BooleanProperty}）⇒ 现存
 *       {@code blockstates/gas_valve.json} 的 <b>48 变体键一字不改</b>，
 *       老存档按「属性名 + 值」原样读回；</li>
 *   <li><b>管轴</b> —— {@link #pipeAxis(BlockState)} 是 Create
 *       {@code FluidValveBlock.getPipeAxis} 的逐字等价，但<b>算术住纯类</b>
 *       {@link GasValvePlacement#pipeAxis(int, boolean)}（离线可断言）；</li>
 *   <li><b>放置 / 吸附</b> —— {@link #getStateForPlacement} 自己写：六向邻管走
 *       {@link GasConnection}（<b>唯一真值点</b>），管轴由
 *       {@link GasValvePlacement#axisForPlacement} 定（见那边的优先级）；</li>
 *   <li><b>红石通断</b> —— {@code ENABLED} 方块态是<b>唯一真值源</b>：
 *       {@link #neighborChanged} 排一个刻，{@link #tick} 读
 *       {@code level.hasNeighborSignal}，<b>不同才写回</b>。</li>
 * </ol>
 *
 * <h2>🔴 为什么必须脱离（不只是「洁癖」）</h2>
 * 父类 {@code FluidValveBlock} 的邻管吸附调的是 {@code FluidPipeBlock.isPipe /
 * canConnectTo}（{@code GasValveBlock} 旧代码 238-243 行）。<b>P1 把管道脱离 Create
 * 之后，这两个判据对我们的管恒为假</b> ⇒ 「阀门不与附近的管自动识别连接」
 * （用户报障 #9）、竖直段更吸不住。而且父类对 UP/DOWN <b>只认传动轴、不认管道</b>。
 * ⇒ 只能把整套放置逻辑换成我们自己的（{@link GasConnection}）。
 *
 * <h2>🔴 放置：管轴怎么定（报障 #9 + #11 的主治）</h2>
 * 旧实现的朝向 = {@code getNearestLookingDirection().getOpposite()}，
 * <b>与点哪个面无关</b> ⇒ 空旷处平视往前放，映射出来的管轴恒为 <b>Y（立起来）</b>，
 * 要低头 ≥45° 才躺下。本类改成<b>先看邻管、再看玩家点的那一面</b>：
 * 优先级见 {@link GasValvePlacement#axisForPlacement}——「插进一段直管」永远自动对齐；
 * 空旷处<b>点地面顶面 ⇒ 竖直、点侧面 ⇒ 那根水平轴</b>。
 *
 * <h2>🔴 它<b>不</b>吃应力、<b>不</b>接传动</h2>
 * 旧实现靠覆盖 {@code hasShaftTowards} 恒 false 来「不接轴」。自建后本类
 * <b>根本不是动能方块</b>（不实现 {@code IRotate}）⇒ 这条在结构上成立，无需覆盖。
 *
 * <h2>🔴 形状：复刻 Create {@code AllShapes.FLUID_VALVE}</h2>
 * 不引用 Create 的形状对象（离开 Create 的流体件），改为在 {@link #shapeFor} 里
 * 用原版 {@link Block#box} 复刻同一组盒（{@code javap} 现核的 base = 竖直管
 * {@code [3,0,3]-[13,16,13]} ∪ 核心方块 {@code [2,2,2]-[14,14,14]}，
 * {@code forAxis()} 按轴旋转）⇒ 碰撞 / 选中盒与旧版<b>逐像素相同</b>。
 *
 * @see GasValvePlacement 管轴 / 放置算术（纯类）
 * @see GasValveFlow 「关阀 = 墙」的纯函数
 * @see GasValveBlockEntity 方块实体（红石驱动 + 护目镜读数 + 沿轴输运）
 * @see ModGasBlocks 注册表（方块 / BE 类型 / 能力登记）
 */
public class GasValveBlock extends Block implements EntityBlock, SimpleWaterloggedBlock, GasTransportBlock {

    /** 轴向两面可过流（阀 = 一段可穿过的直管）。 */
    @Override
    public boolean canHaveFlowToward(BlockState state, Direction side) {
        return state != null && side != null && side.getAxis() == pipeAxis(state);
    }

    /** 开阀放行；关阀 = 墙（{@code ENABLED && super}）。 */
    @Override
    public boolean canPullFluidFrom(FluidStack stack, BlockState state, Direction side) {
        return state != null && state.hasProperty(ENABLED) && state.getValue(ENABLED)
                && GasTransportBlock.super.canPullFluidFrom(stack, state, side);
    }

    /** <b>六向朝向</b> —— 原版全局单例（名 {@code facing}，与旧父类逐字同）。 */
    public static final DirectionProperty FACING = BlockStateProperties.FACING;

    /**
     * <b>管轴择一</b> —— 自定义的<b>同名</b>布尔（名 {@code axis_along_first}，
     * 与 Create {@code DirectionalAxisKineticBlock} 的同名字面量）。
     * <p>🔴 名字不许改：它是 blockstate 变体键与存档里那一格状态的键。
     */
    public static final BooleanProperty AXIS_ALONG_FIRST_COORDINATE =
            BooleanProperty.create("axis_along_first");

    /**
     * <b>通断</b> —— 有红石信号 = 通（开）、无 = 断（关）；放下默认关。
     * <p>🔴 <b>唯一真值源</b>：红石只是它的输入、护目镜只是它的投影、
     * 输运层只是它的消费者，不存在第二本账。
     */
    public static final BooleanProperty ENABLED = BooleanProperty.create("enabled");

    /** <b>含水</b> —— 原版全局单例（名 {@code waterlogged}，与旧父类逐字同）。 */
    public static final BooleanProperty WATERLOGGED = BlockStateProperties.WATERLOGGED;

    /** 轴下标（{@link GasValvePlacement} 的 0/1/2）→ 原版轴。 */
    private static final Direction.Axis[] AXIS_BY_INDEX = {
            Direction.Axis.X, Direction.Axis.Y, Direction.Axis.Z,
    };

    /** 方向下标（{@link GasValvePlacement} 的 0..5）→ 原版方向（枚举序）。 */
    private static final Direction[] DIR_BY_INDEX = {
            Direction.DOWN, Direction.UP, Direction.NORTH,
            Direction.SOUTH, Direction.WEST, Direction.EAST,
    };

    /**
     * @param properties 方块属性（在 {@link ModGasBlocks#machineProperties()} 里给定：
     *                   金属色、石级硬度、需镐、金属声、{@code noOcclusion()}、
     *                   活塞推不动、非红石导体 —— 与气体族其余机件同口径）
     */
    public GasValveBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState()
                .setValue(FACING, Direction.NORTH)
                .setValue(AXIS_ALONG_FIRST_COORDINATE, false)
                .setValue(ENABLED, false)
                .setValue(WATERLOGGED, false));
    }

    /**
     * <b>状态定义：四个属性一次登记齐</b>。
     * <p>🔴 不调 super：原版 {@link Block} 是空实现；重复 {@code add} 会抛异常。
     */
    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, AXIS_ALONG_FIRST_COORDINATE, ENABLED, WATERLOGGED);
    }

    // ── 管轴（纯类算术 + 世界 ↔ 整数的换算）──────────────────────────────

    /**
     * <b>本状态的管轴</b> —— 管腔沿它贯通、两个接口面在它的正反两侧。
     *
     * <p>🔴 与 Create {@code FluidValveBlock.getPipeAxis} 逐字等价（见
     * {@link GasValvePlacement#pipeAxis(int, boolean)} 的推导）；<b>它 ≠
     * {@code FACING} 的轴</b>（映射只在非 facing 轴里挑）。
     *
     * @param state 本方块状态
     * @return 管轴
     */
    public static Direction.Axis pipeAxis(BlockState state) {
        int idx = GasValvePlacement.pipeAxis(
                indexOf(state.getValue(FACING)),
                state.getValue(AXIS_ALONG_FIRST_COORDINATE));
        return AXIS_BY_INDEX[idx];
    }

    /** 原版方向 → {@link GasValvePlacement} 的方向下标（枚举序，逐条写死不靠 ordinal）。 */
    static int indexOf(Direction direction) {
        return switch (direction) {
            case DOWN -> GasValvePlacement.DOWN;
            case UP -> GasValvePlacement.UP;
            case NORTH -> GasValvePlacement.NORTH;
            case SOUTH -> GasValvePlacement.SOUTH;
            case WEST -> GasValvePlacement.WEST;
            case EAST -> GasValvePlacement.EAST;
        };
    }

    /** {@link GasValvePlacement} 的方向下标 → 原版方向。 */
    static Direction directionOf(int index) {
        return DIR_BY_INDEX[index];
    }

    // ── 放置 ──────────────────────────────────────────────────────────────

    /**
     * <b>放下时的状态</b> —— 先按六向邻管定管轴（{@link GasValvePlacement#axisForPlacement}），
     * 再反解 {@code FACING} / {@code AXIS_ALONG_FIRST_COORDINATE}，最后带上
     * 红石初值与含水。
     *
     * <p>🔴 <b>六向读数只走 {@link GasConnection#canConnectTo}</b>（唯一真值点）——
     * 与管道层刷臂用的是<b>同一个</b>判据，所以「阀门以为自己接上了、管子却没长臂」
     * 这种两本账不可能发生。
     *
     * <p>🔴 玩家方向取 {@code context.getNearestLookingDirections()[0]}：原版实现会把
     * 「<b>被点击面的反面</b>」提到首位 ⇒ <b>「点地面顶面」给出竖直、「点侧面」给出
     * 那根水平轴</b>（这正是报障 #11 要的「竖得起来」）。
     *
     * @param context 放置上下文
     * @return 初始方块态
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();

        boolean[] connects = new boolean[GasValvePlacement.DIR_COUNT];
        for (Direction d : Direction.values()) {
            BlockPos neighbourPos = pos.relative(d);
            connects[indexOf(d)] = GasConnection.canConnectTo(
                    level, neighbourPos, level.getBlockState(neighbourPos), d);
        }
        // 🔴 2026-11-21：对着地面/天花板放时，视线竖直（DOWN/UP）会把管轴定成 Y。
        //    用户要的是「躺在地上、水平」⇒ 视线竖直时改用玩家水平朝向。
        //    插在已有直管上时仍由 connects（straightRunAxis）优先对齐，不受影响。
        Direction look = context.getNearestLookingDirections()[0];
        if (look.getAxis().isVertical()) {
            look = context.getHorizontalDirection();
        }
        int playerDir = indexOf(look);
        int axis = GasValvePlacement.axisForPlacement(connects, playerDir);
        int facing = GasValvePlacement.facingForAxis(axis, playerDir);

        return defaultBlockState()
                .setValue(FACING, directionOf(facing))
                .setValue(AXIS_ALONG_FIRST_COORDINATE,
                        GasValvePlacement.axisAlongFirstFor(facing, axis))
                .setValue(ENABLED, level.hasNeighborSignal(pos))
                .setValue(WATERLOGGED, level.getFluidState(pos).getType() == Fluids.WATER);
    }

    // ── 形状：复刻 AllShapes.FLUID_VALVE（按轴缓存）────────────────────────

    /** 每根轴一个预算好的形状。 */
    private static final VoxelShape[] SHAPES = new VoxelShape[GasValvePlacement.AXIS_COUNT];

    /**
     * <b>选中框</b> —— 管腔沿管轴的十字 / 方管轮廓（{@link #shapeFor}）。
     */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return shapeFor(pipeAxis(state));
    }

    /**
     * <b>碰撞形状</b> —— 与 {@link #getShape} 同盒。
     * <p>逐像素复刻 Create {@code AllShapes.FLUID_VALVE}：base（竖直管）
     * {@code [3,0,3]-[13,16,13]} ∪ 核心方块 {@code [2,2,2]-[14,14,14]}，按轴旋转。
     */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return shapeFor(pipeAxis(state));
    }

    /** 取某轴的形状（懒加载；盒组不变，逐帧重并是白白的开销）。 */
    private static VoxelShape shapeFor(Direction.Axis axis) {
        int index = switch (axis) {
            case X -> GasValvePlacement.AXIS_X;
            case Y -> GasValvePlacement.AXIS_Y;
            case Z -> GasValvePlacement.AXIS_Z;
        };
        VoxelShape cached = SHAPES[index];
        if (cached == null) {
            VoxelShape tube = switch (axis) {
                case X -> Block.box(0, 3, 3, 16, 13, 13);
                case Y -> Block.box(3, 0, 3, 13, 16, 13);
                case Z -> Block.box(3, 3, 0, 13, 13, 16);
            };
            VoxelShape body = Block.box(2, 2, 2, 14, 14, 14);
            cached = Shapes.or(tube, body);
            SHAPES[index] = cached;
        }
        return cached;
    }

    // ── 含水（原版 SimpleWaterloggedBlock；属性在，行为也要在）─────────────

    /**
     * <b>流体态</b> —— 含水那一格交出水源（{@code SimpleWaterloggedBlock} 的标准实现）。
     *
     * @param state 本方块状态
     * @return 含水 ⇒ 水源的 {@code FluidState}；否则空
     */
    @Override
    protected FluidState getFluidState(BlockState state) {
        return state.getValue(WATERLOGGED)
                ? Fluids.WATER.getSource(false)
                : super.getFluidState(state);
    }

    // ── 方块实体 ───────────────────────────────────────────────────────────

    /** 🔴 造<b>我们自己的</b> BE —— 漏了它就是「长得像阀门的普通方块」。 */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new GasValveBlockEntity(pos, state);
    }

    /**
     * <b>挂服务端 ticker</b>（阀门沿管轴搬气的节流入口）。
     * <p>客户端返回 {@code null}（不白跑）；写法照 {@code GasPipeBlock#getTicker}。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof GasValveBlockEntity valve) {
                valve.serverTick();
            }
        };
    }

    // ── 红石：有信号 = 通（开）/ 无信号 = 断（关）───────────────────────────

    /**
     * <b>放下</b>：叫醒本格与六邻的输运（拓扑变了），并排一个刻对齐红石
     * （{@code getStateForPlacement} 已给初值，这一步兜住活塞等旁路）。
     */
    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        if (level.isClientSide) {
            return;
        }
        GasPropagator.propagateChangedPipe(level, pos, state);
        level.scheduleTick(pos, this, 1);
    }

    /** <b>被拆</b>：把压力传播给相邻管网（它们少了一格可穿过的元件）。 */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!level.isClientSide && !state.is(newState.getBlock())) {
            GasPropagator.propagateChangedPipe(level, pos, state);
        }
        // 🔴 原版 BlockBehaviour.onRemove 负责 level.removeBlockEntity(pos)；漏掉 = 孤儿 BE。
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * <b>邻居变化 ⇒ 排一个刻的 tick 去重读红石</b>。
     * <p>⚠️ 不在这里直接改状态：方块更新期间改自己的状态容易与正在进行的邻居遍历打架，
     * 排到下一 tick 更稳（旧实现同一口径）。
     */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos neighborPos, boolean movedByPiston) {
        if (level.isClientSide) {
            return;
        }
        // 2026-12-29 性能：只有当红石读数真的与当前 ENABLED 不同（tick 会改状态）时才排刻；
        // 邻居的无关方块态变化（池子 FACING 等）不再每 tick 白排一次 tick。
        if (state.hasProperty(ENABLED) && level.hasNeighborSignal(pos) != state.getValue(ENABLED)) {
            level.scheduleTick(pos, this, 1);
        }
    }

    /**
     * <b>方块 tick（服务端）</b> —— 把方块状态 {@code ENABLED} 对齐到红石信号。
     *
     * <p>🔴 「信号没变 ⇒ 什么都不做」：{@code ENABLED} 是唯一真值源，红石只是输入；
     * 读到不同才写回（{@code setBlockAndUpdate} 会通知邻居 + 同步客户端 ——
     * 输运层与模型都跟着它变）。
     */
    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        boolean powered = level.hasNeighborSignal(pos);
        if (powered != state.getValue(ENABLED)) {
            BlockState next = state.setValue(ENABLED, powered);
            level.setBlockAndUpdate(pos, next);
            GasPropagator.propagateChangedPipe(level, pos, next);
        }
    }

    /**
     * <b>可读的红石判据</b>（供护目镜读数与自测复用）—— 一句话：<b>有信号 = 通</b>。
     * 与 {@link #tick} 里写回 {@code ENABLED} 的判据逐字同源。
     *
     * @param powered 该格是否有红石信号
     * @return {@code true} = 通（开）
     */
    public static boolean isOpenWhenPowered(boolean powered) {
        return powered;
    }

}
