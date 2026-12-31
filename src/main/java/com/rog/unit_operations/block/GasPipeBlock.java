/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.Optional;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.GasPipeBlockEntity;
import com.rog.unit_operations.gas.network.GasPropagator;
import com.rog.unit_operations.gas.network.GasTransportBlock;

import com.simibubi.create.content.equipment.wrench.IWrenchableWithBracket;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SimpleWaterloggedBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;

import java.util.Locale;
import java.util.Map;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.ticks.TickPriority;

/**
 * <b>气体管道（{@code unit_operations:gas_pipe}）</b> —— <b>自建</b>连接状态机。
 *
 * <h2>🔴 2026-10-04 P1：不再继承 Create 的流体管道（这是「串线」的根治）</h2>
 * 用户实机报的「气体管道和原版机械动力的管道还是会串线」，根因被 {@code javap} 钉死：
 * Create 的 {@code FluidPipeBlock.isPipe(BlockState)} 逐字是
 * {@code state.getBlock() instanceof FluidPipeBlock}；只要我们<b>继承它</b>，
 * {@code isPipe(我们的管) == true} ⇒ 我们与 Create 的铜管<b>本来就是同一张网</b>。
 * <p>⇒ P1 本类的超类从 {@code FluidPipeBlock} 换成<b>原版</b>
 * {@link net.minecraft.world.level.block.PipeBlock}，构造器照样给 {@code 0.25F}
 * ⇒ <b>碰撞箱 / 十字形状逐像素不变</b>（原版 {@code PipeBlock(float, Properties)} 就是
 * Create 那一支的父类）。六个方向布尔属性也沿用原版
 * {@code NORTH/EAST/SOUTH/WEST/UP/DOWN} ⇒ 现存
 * {@code assets/unit_operations/blockstates/gas_pipe.json} 的 6 个 {@code when} 键
 * <b>一个都不用改</b>，老存档按「属性名 + 值」原样读回。
 *
 * <h2>🔴 白送没了 ⇒ 全得自己写（照学它的行为模式，不抄它的代码）</h2>
 * 原来这些是 {@code FluidPipeBlock} 白送的，现在本类自己实现（算法照学，见下）：
 * <ul>
 *   <li>{@link #createBlockStateDefinition} —— 把六个方向布尔挂进状态定义；</li>
 *   <li>{@link #getStateForPlacement} / {@link #updateShape} / {@link #neighborChanged}
 *       / {@link #onPlace} / {@link #onRemove} / {@link #tick} —— 连接状态机的生命周期；</li>
 *   <li>{@link #updateBlockState} —— 六向扫描 + 两处特判（「单开口端」「相邻数 == 2 取原态」）；</li>
 *   <li>{@link #canConnectTo} —— 与谁连（规则全在 {@link GasConnection}）。</li>
 * </ul>
 * <p>🔴 <b>不再有</b>：{@code canConnectTo} 里那四路 Create 判据（流体能力 / 特殊原版方块 /
 * {@code FluidTransportBehaviour} / {@code isPipe}）只剩<b>我们自己的两路</b> ⇒
 * Create 的管<b>看不见我们</b>，我们也<b>看不见 Create 的管</b>。
 *
 * <h2>🔴 与 Create 的流体世界彻底脱钩</h2>
 * 本类<b>不</b>实现 Create 的 {@code IBE}（那是「Create 的方块实体」接口）、
 * <b>不</b>挂任何 {@code FluidTransportBehaviour}、<b>不</b>引用
 * {@code FluidPropagator} / 任何 Create 管道类。方块实体见 {@link GasPipeBlockEntity}
 * （普通 {@code BlockEntity} + 自建输运）。
 *
 * <h2>🔴 2026-10-06（#10）：管道会被水冲走 —— 补回 {@code SimpleWaterloggedBlock}</h2>
 * <b>用户原话</b>：「管道会被水冲走，这个不行，要改掉」。根因（用反编译字节码核过）：
 * 原版水判断「这格能不能占」走 {@code FlowingFluid#canHoldFluid} —— 这格不是
 * {@link LiquidBlockContainer} 时，判据退化成 {@code !state.blocksMotion()}；而本类
 * {@code super(0.25F, …)}（管芯 0.5³、横直管包围盒 1.0/0.5/0.5，三边均值 0.667）
 * ⇒ 碰撞箱<b>不「实心」</b> ⇒ {@code blocksMotion() == false} ⇒ {@code canHoldFluid}
 * 为真 ⇒ {@code FlowingFluid#spreadTo} 直接 {@code level.setBlock(pos, 水)}，
 * <b>把这一格管子换成水</b>。
 * <p>⇒ 现象正是「<b>横着铺的和拐弯的被冲掉，竖着的和汇流处没事</b>」
 * （竖直管的 {@code y} 边 = 1.0，命中「实心」判据的另一条）。
 * <p>🔴 <b>回归点</b>：旧版本类继承 Create 的 {@code FluidPipeBlock}，而它
 * {@code implements SimpleWaterloggedBlock} ⇒ 走 {@code canHoldFluid} 的
 * {@link LiquidBlockContainer} 分支，水只把管子变「含水」、<b>不拆它</b>。
 * 2026-10-04 那轮「脱离 Create」（P1）把这个接口一起丢了
 * （见下 {@link #createBlockStateDefinition} 的沿革）。
 * <p>🔴 <b>修法（方案 A，用户已选）</b>：本类重新
 * {@code implements SimpleWaterloggedBlock} —— 加 {@link #WATERLOGGED} 属性、
 * 覆写 {@link #getFluidState}、在 {@link #createBlockStateDefinition} 里登记、
 * {@code registerDefaultState} 给 {@code false}、并在 {@link #updateShape} 里补上
 * 「含水就排一个水 tick」（原版每个 waterlogged 方块都这么写）。
 * 接口默认的 {@code canPlaceLiquid / placeLiquid / pickupBlock} 直接用 ——
 * 它们只对 {@code Fluids.WATER} 放行（{@code SimpleWaterloggedBlock.canPlaceLiquid}
 * 逐字是 {@code fluid == Fluids.WATER}）⇒ <b>岩浆也进不来</b>。
 * <p>🔴 <b>碰撞箱一行没动</b>：{@code getShape} / {@code getCollisionShape} 本类
 * 从不覆写（形状全由原版 {@code PipeBlock} 的 {@code shapeByIndex} 给）⇒
 * 「模型与碰撞箱逐像素不变」这条硬要求是<b>结构上</b>成立的，不靠自觉。
 * <p>⚠️ <b>不推荐只覆写 {@code canBeReplaced(BlockState, Fluid)}</b>：全库核过，
 * {@code FlowingFluid} <b>根本不调它</b>（只有 {@code BucketItem} 与
 * {@code FallingBlockEntity} 调）⇒ 挡不住流动的水，不能当主修法（本类没加它）。
 * <p>🔸 <b>blockstates json 不用改</b>（已验）：它是 multipart，{@code when} 只写
 * 6 个方向键 ⇒ {@code WATERLOGGED} <b>任意值都匹配</b>；6 条臂选择器 + 无条件 core
 * 的判据（自测第 29 组）也不受影响。
 *
 * <h2>🔸 P4：{@code MANIFOLD} 属性已删（2026-11-21）</h2>
 * 汇流节（{@code manifold}）在自建输运里从来不需要（混合是每格缓冲的天然行为）。
 * P1 曾经保留属性以免存档迁移；P4 已删，旧存档的 {@code ManifoldGas} 也一并忽略
 * （用户已明确不再考虑旧存档兼容）。blockstates json 里本来就没有它 ⇒ 外观逐像素不变。
 *
 * <h2>🔴 扳手：走我们自己的 {@link #onWrenched}，<b>不再换方块</b></h2>
 * 原来继承 {@code FluidPipeBlock} 时，扳手右击会把这一格<b>换成 Create 的玻璃流体管道</b>
 * （{@code create:glass_fluid_pipe}），而且在那边再也转不回来（转回来得到的是
 * {@code create:fluid_pipe}）⇒ 玩家的气体管道会<b>永久变成别人的管子</b>。
 * 现在基类换成原版 {@code PipeBlock}（它<b>不</b>是 {@code IWrenchable}）⇒ 那条路
 * <b>在结构上已经不存在</b>；本类仍显式实现 {@link IWrenchableWithBracket} 与
 * {@link #onWrenched}，把「扳手在这一格什么都不做」这条<b>意图</b>写进代码
 * （也把支架手势的入口留着，见 {@link #onWrenched}）。
 *
 * @see GasConnection 「谁和谁能接」的唯一真值点
 * @see GasPipeBlockEntity 方块实体（每格 buffer + 自建输运）
 * @see ModGasPipe 注册表（方块 / BE 类型 / 方块物品）
 */
public class GasPipeBlock extends PipeBlock
        implements EntityBlock, IWrenchableWithBracket, SimpleWaterloggedBlock, GasTransportBlock {

    /**
     * 该面能不能过流：真连接臂 {@code true}，或单连接管子的死端管口 {@code CAP_DIR}
     * （真开放端，通到放散端点）。
     */
    @Override
    public boolean canHaveFlowToward(BlockState state, Direction side) {
        if (state == null || side == null) {
            return false;
        }
        BooleanProperty prop = PROPERTY_BY_DIRECTION.get(side);
        if (prop != null && state.hasProperty(prop) && state.getValue(prop)) {
            return true;
        }
        return state.hasProperty(CAP_DIR) && state.getValue(CAP_DIR) == CapSide.of(side);
    }

    /**
     * <b>含水</b> —— 原版全局单例（名 {@code waterlogged}，与旧父类
     * {@code FluidPipeBlock} 逐字同）。
     *
     * <p>🔴 <b>2026-10-06（#10）补回</b>：它的唯一作用是让水流到这一格时
     * <b>只把管子变含水、不拆管子</b>（见类 javadoc 的根因）。名字不许改：
     * 它是存档里那一格状态的键。
     */
    public static final BooleanProperty WATERLOGGED = BlockStateProperties.WATERLOGGED;

    /**
     * <b>死端管口方向</b>（2026-11-26 修模型）。
     *
     * <p>🔴 旧实现：单开口端特判把<b>对面那个方向布尔</b>置真，模型于是画出一根
     * <b>假臂</b>。后果：拐弯 / 三通 / 十字里，凡是「某轴只通一端」都会在不通的那一面
     * 长出 <b>mouth 模型</b>（因为 mouth 的条件是「本面 false、对面 true」）⇒
     * 一个弯头会同时出现南、西两个多余的黑管口，整台管子读成多孔盒子。
     *
     * <p>现在：方向布尔只表示<b>真连接</b>；单开口端的「对面是死端」记在这个属性里。
     * blockstate 只在 {@code cap_dir=<dir>} 时画那一面的 mouth；拐弯 / 三通 /
     * 十字的已用轴不再补假臂、也不再长多余管口。输运层的「封口臂」判据改读本属性
     * （见 {@code GasPipeBlockEntity#step}）。
     */
    public static final EnumProperty<CapSide> CAP_DIR =
            EnumProperty.create("cap_dir", CapSide.class);

    /**
     * <b>六个「封闭端盖」布尔</b>（2026-11-26 修模型）。
     *
     * <p>shell 只画 12×12 的框，六个面的 <b>6×6 面心</b>是空的：
     * 真连接由 arm 的环填（内方 = 管孔），死端由 mouth 填（开口法兰），
     * <b>其余未连接的面必须由 cap 单板封住</b>。旧实现把 cap 做成「一根轴两端
     * 都空才画一对」，于是弯头 / 三通里「一轴通、另一端空」的那面没有 cap
     * ⇒ 露出暗腔 hub，整台管读成多孔盒子。
     */
    public static final BooleanProperty CAP_UP = BooleanProperty.create("cap_up");
    public static final BooleanProperty CAP_DOWN = BooleanProperty.create("cap_down");
    public static final BooleanProperty CAP_NORTH = BooleanProperty.create("cap_north");
    public static final BooleanProperty CAP_SOUTH = BooleanProperty.create("cap_south");
    public static final BooleanProperty CAP_EAST = BooleanProperty.create("cap_east");
    public static final BooleanProperty CAP_WEST = BooleanProperty.create("cap_west");

    /** 方向 → 该方向的封闭端盖属性（与 {@link PipeBlock#PROPERTY_BY_DIRECTION} 同序）。 */
    public static final Map<Direction, BooleanProperty> CAP_BY_DIRECTION = Map.of(
            Direction.UP, CAP_UP, Direction.DOWN, CAP_DOWN,
            Direction.NORTH, CAP_NORTH, Direction.SOUTH, CAP_SOUTH,
            Direction.EAST, CAP_EAST, Direction.WEST, CAP_WEST);

    /**
     * <b>孤立直管的轴向</b>（2026-12-29，用户：「气体管道放置时开口对人」）。
     *
     * <p>只在<b>六个方向布尔全 false</b>（零连接 = 外观由 blockstate 的孤立直管
     * 选择器画）时有视觉意义：authored 的 {@code gas_pipe_isolated} 模型沿 Z 轴
     * （开口在南北两面）；{@code iso_x=false} 保持 Z（默认，旧行为），
     * {@code iso_x=true} 用同一模型加 {@code "y": 90} ⇒ 沿 X 轴（开口在东西两面）。
     * <p>放置时由 {@link #getStateForPlacement} 按玩家水平朝向取轴
     * （{@link #isoXForPlacement}）：玩家面朝东/西 ⇒ X（开口朝玩家），面朝南/北 ⇒ Z。
     * 连上邻居后这个值不影响外观，但随状态保留；邻居全拆光后孤立直管仍保持放置朝向。
     * {@link #rotate} 转 90° 时交换；
     * 结构镜像 / 180° 旋转不改变轴。
     */
    public static final BooleanProperty ISO_X = BooleanProperty.create("iso_x");

    /**
     * {@link #CAP_DIR} 的取值：{@code none} + 六个世界方向（小写，与 blockstate 键一致）。
     */
    public enum CapSide implements StringRepresentable {
        NONE, UP, DOWN, NORTH, SOUTH, EAST, WEST;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }

        /** @param dir 世界方向 @return 对应的枚举值（不会是 {@link #NONE}） */
        public static CapSide of(Direction dir) {
            return switch (dir) {
                case UP -> UP;
                case DOWN -> DOWN;
                case NORTH -> NORTH;
                case SOUTH -> SOUTH;
                case EAST -> EAST;
                case WEST -> WEST;
            };
        }
    }

    // 🔸 2026-11-21（P4）：`manifold` 属性已删。
    //    汇流节在自建输运里从来不需要 —— 混合是每格缓冲的天然行为；
    //    用户已明确不再考虑旧存档兼容。旧 NBT 键 `ManifoldGas` 也一并忽略。

    /**
     * @param properties 方块属性（在 {@link ModGasPipe} 里给定：金属色、石级硬度、
     *                   需镐、金属声、{@code noOcclusion()}、活塞推不动、非红石导体
     *                   —— 与气体族其余机件同口径）
     */
    public GasPipeBlock(BlockBehaviour.Properties properties) {
        // 🔴 0.25F 与 Create 的 FluidPipeBlock 逐字同值 ⇒ 碰撞 / 选中形状逐像素不变。
        super(0.25F, properties);
        // 🔴 必须显式登记默认值：原版 PipeBlock 的构造器**不**调 registerDefaultState
        //    （javap 核过 —— 它只填 shapeByIndex）。
        // 🔴 2026-10-06（#10）：WATERLOGGED 的默认值**必须**在这里给 ——
        //    SimpleWaterloggedBlock 的默认实现会直接 `state.getValue(WATERLOGGED)`，
        //    没登记默认值 ⇒ 一放下就抛（而且是在流体 tick 里抛，很难查）。
        BlockState defaults = defaultBlockState()
                .setValue(WATERLOGGED, false)
                .setValue(CAP_DIR, CapSide.NONE)
                .setValue(ISO_X, false);
        for (BooleanProperty cap : CAP_BY_DIRECTION.values()) {
            defaults = defaults.setValue(cap, false);
        }
        registerDefaultState(defaults);
    }

    /**
     * 原版 {@code PipeBlock} 是<b>抽象类</b>，{@code codec()} 必须由子类实现
     * （javap 核过：{@code protected abstract MapCodec<? extends PipeBlock> codec()}）。
     * <p>用 {@code simpleCodec} 指回本类构造器即可 —— 本工程的方块一贯这么写。
     *
     * @return 本方块的状态编解码器
     */
    @Override
    protected MapCodec<? extends PipeBlock> codec() {
        return simpleCodec(GasPipeBlock::new);
    }

    /**
     * <b>状态定义</b>：六个方向布尔（沿用<b>原版</b> {@code PipeBlock} 的属性对象）
     * + {@link #WATERLOGGED}（P4 起不再有 {@code MANIFOLD}）。
     *
     * <p>🔴 <b>不调 super</b>：原版 {@code PipeBlock} <b>没有</b>覆写
     * {@code createBlockStateDefinition}（javap 核过，它是 {@code Block} 的空实现）
     * ⇒ 六个属性在本类登记，重复 {@code add} 会抛异常，所以这里就是全部。
     * <p>⚠️ 原来继承 {@code FluidPipeBlock} 时它还加了 {@code WATERLOGGED}；
     * 我们的管从不涵水 ⇒ 不登记（文档 §5.1：旧态缺键安全回落）。
     *
     * <p>🔴 <b>2026-10-06（#10）更正</b>：上面那句判断<b>是错的</b>（当时把
     * 「我们不主动涵水」当成了「水永远不会来这一格」）—— 事实相反：原版水
     * <b>会</b>往这一格铺，而且正因为当时没登记 {@code WATERLOGGED}、
     * 也没实现 {@code SimpleWaterloggedBlock}，水直接把管子<b>换成水</b>
     * （用户报「管道会被水冲走」；机制见类 javadoc）。⇒ 现在
     * {@link #WATERLOGGED} <b>必须</b>登记进状态定义（不登记 ⇒
     * {@code SimpleWaterloggedBlock} 的默认实现一取值就抛）。
     * <p>⚠️ 上句「文档 §5.1：旧态缺键安全回落」保留其字面：那条是<b>老存档兼容</b>
     * 的说明（用户 2026-10-06 已明确<b>不再需要考虑老存档</b>），本行提到它只是为了
     * 让后来者知道那句判断当时的出处，<b>不是</b>本处的理由。
     *
     * @param builder 状态定义构造器
     */
    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(NORTH, EAST, SOUTH, WEST, UP, DOWN, WATERLOGGED, CAP_DIR, ISO_X);
        builder.add(CAP_UP, CAP_DOWN, CAP_NORTH, CAP_SOUTH, CAP_EAST, CAP_WEST);
    }

    // ── 方块实体（自建类型；不再走 Create 的 IBE 接口）──────────────────────

    /** 🔴 造<b>我们自己的</b> BE —— 漏了它管道就是「长得像管子的普通方块」。 */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new GasPipeBlockEntity(pos, state);
    }

    /**
     * <b>挂服务端 ticker</b>（自建输运的节流入口）。
     * <p>客户端返回 {@code null}（不白跑）；写法照 {@code GasPortBlock#getTicker}。
     *
     * @param level 世界（决定要不要 ticker）
     * @param state 方块态（本件不用）
     * @param type  BE 类型（本件不用 —— 挂法由注册表决定）
     * @return 服务端 ticker；客户端 {@code null}
     */
    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof GasPipeBlockEntity pipe) {
                pipe.serverTick();
            }
        };
    }

    // ── 连接状态机（照学 Create 的算法，实现自己写）─────────────────────────

    /**
     * <b>放下时的状态</b>：六向各问一次「该不该连」，再走上 {@link #updateBlockState}
     * 的两处特判（照学 Create 的 {@code getStateForPlacement}）。
     *
     * <p>{@code dir} 取玩家<b>看的方向</b>、{@code cameFrom} 给 {@code null}
     * （= 六面全查）—— 与 Create 逐字同一套。
     *
     * <p>🔸 2026-12-29：同时把孤立直管的朝向 {@link #ISO_X} 也按玩家水平朝向定下来
     * （口径与智能气体管一致：取 {@code getNearestLookingDirections()[0]}，竖直时
     * 退回 {@code getHorizontalDirection()}）—— 玩家面朝东/西 ⇒ X 轴（开口在东西
     * 两面、正对玩家），面朝南/北 ⇒ Z 轴（开口在南北两面、正对玩家）。
     *
     * @param context 放置上下文
     * @return 初始方块态
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // 🔴 2026-10-06（#10）：放下时先记「这一格现在是不是水」—— 原版每个
        //    waterlogged 方块都这么写（照 TrapDoorBlock 那一行）。漏了它 ⇒ 往水里
        //    放管道会得到一格「不含水」的管子，可水就在同一格 ⇒ 看起来正常、
        //    其实流体态与方块态对不上（水会在这里闪一下再重算）。
        Direction look = context.getNearestLookingDirections()[0];
        if (look.getAxis().isVertical()) {
            look = context.getHorizontalDirection();
        }
        BlockState initial = defaultBlockState()
                .setValue(WATERLOGGED,
                        context.getLevel().getFluidState(context.getClickedPos()).getType() == Fluids.WATER)
                .setValue(ISO_X, isoXForPlacement(look));
        return updateBlockState(initial, context.getNearestLookingDirection(), null,
                context.getLevel(), context.getClickedPos());
    }

    /**
     * <b>孤立直管该沿 X 还是 Z</b>（纯判断，供放置与离线自测）。
     *
     * <p>玩家水平朝东/西（look 落在 X 轴）⇒ 管子沿 X（{@code iso_x=true}）；
     * 朝南/北（Z 轴）⇒ 沿 Z（{@code iso_x=false}，默认模型方向）。
     *
     * @param look 玩家水平朝向（竖直朝向请先退回 {@code getHorizontalDirection()}）
     * @return {@code true} ⇒ 沿 X 轴旋转 90°
     */
    public static boolean isoXForPlacement(Direction look) {
        return look != null && look.getAxis() == Direction.Axis.X;
    }

    /**
     * <b>邻居的方块态变了</b>：重算本格的六向，并在「本面本来是开着的」时排一个立刻的
     * {@code HIGH} 优先 tick（照学 Create —— 让连通的刷动尽早发生）。
     *
     * <p>⚠️ 原来这里还会调 {@code FluidPropagator.validateNeighbourChange} 决定要不要排 tick；
     * 自建后没有管网传播这回事，判据简化成「本面开着就排」，其余交给 {@link #updateBlockState}。
     *
     * @param state        本格状态
     * @param level        世界
     * @param pos          本格位置
     * @param neighborBlock 变化的邻居方块（本件不用）
     * @param neighborPos  邻居位置（本件不用）
     * @param isMoving     是否活塞推动（本件不用）
     * @return 重算后的方块态
     */
    @Override
    protected BlockState updateShape(BlockState state, Direction dir, BlockState neighborState,
                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        // 🔴 2026-10-06（#10）：「含水就排一个水 tick」—— 原版每个 waterlogged 方块
        //    都在这里排（照 TrapDoorBlock#updateShape 逐字）。漏了它的后果是静默的：
        //    邻居一变（比如旁边那格水没了），这一格里含的水<b>不会</b>重新流动 /
        //    不会自己退掉 ⇒ 出现「一格永远含水的管子」。
        //    ⚠️ 排的是**流体** tick（Fluids.WATER），不是本方块自己的 tick ——
        //    与本方法下面那个 HIGH 优先的方块 tick 两不相干，不会互相吃。
        if (state.getValue(WATERLOGGED)) {
            level.scheduleTick(pos, Fluids.WATER, Fluids.WATER.getTickDelay(level));
        }
        BlockState refreshed = updateBlockState(state, dir, dir.getOpposite(), level, pos);
        // 2026-12-29 性能：只有本格连接态真的变了（臂开 / 关、死端管口变）才排 HIGH tick；
        // 邻居只是改了无关方块态（例如池子 FACING / 机器亮灯）时不再触发半径 16 的整网 BFS。
        if (refreshed != state) {
            level.scheduleTick(pos, this, 1, TickPriority.HIGH);
        }
        return refreshed;
    }

    /**
     * <b>流体态</b> —— 含水那一格交出水源（{@code SimpleWaterloggedBlock} 的标准实现；
     * 逐字照 {@code GasValveBlock#getFluidState} / 原版 {@code TrapDoorBlock}）。
     *
     * <p>🔴 <b>这一条是「不被冲走」的另一半</b>：{@code canHoldFluid} 只决定「水能不能
     * 占这一格」，而水占了之后要靠 {@code getFluidState} 把这一格<b>报成水</b>
     * （否则水会在这里「凭空消失」—— 方块态说含水、流体态说没水）。
     *
     * @param state 本方块状态
     * @return 含水 ⇒ 水源的 {@link FluidState}；否则交回父类（空）
     */
    @Override
    protected FluidState getFluidState(BlockState state) {
        return state.getValue(WATERLOGGED)
                ? Fluids.WATER.getSource(false)
                : super.getFluidState(state);
    }

    /**
     * <b>六向扫描 + 两处特判</b>（算法照学 Create 的 {@code FluidPipeBlock.updateBlockState}，
     * 逐行对齐，只把「与谁连」换成 {@link GasConnection#canConnectTo}）。
     *
     * <ol>
     *   <li><b>先把六个方向各自刷成「该连不该连」</b>（{@code cameFrom} 那一面跳过）；
     *       只有 {@link GasConnection#canConnectTo} 为真的方向才允许有臂；</li>
     *   <li><b>单开口端</b>：刷完若<b>恰好只有一个</b>真连接，把<b>对面</b>记进
     *       {@link #CAP_DIR}（死端管口），<b>不</b>再给对面补一根假臂。
     *       🔴 <b>2026-11-26 修模型</b>：旧写法给对面补假臂，模型在拐弯 / 三通的
     *       「单通轴」不通那一面多画一个 mouth ⇒ 一个弯头出现多余黑管口。
     *       现在 blockstate 只在 {@code cap_dir=<dir>} 那一面画 mouth；
     *       输运层仍按「唯一那根接的是装置 / 管子」判封口臂（{@link GasVenting#isCapArm}），
     *       但「有没有朝空气的臂」改读 {@code CAP_DIR != NONE}
     *       （{@code GasPipeBlockEntity#step}）；</li>
     *   <li><b>两根以上</b>：没有死端管口，{@code cap_dir = none}；</li>
     *   <li><b>零连接</b>（2026-12-26 修放置 bug）：<b>不再按放置方向 {@code dir} 强制长
     *       一根 stub 臂</b> —— 旧规则⑤ 不检查对面是不是真能连，贴着旧空壳
     *       {@code machine_gas_port} / Create 流体管 / 任意方块放都会长出一根假臂 +
     *       对面 mouth（用户实机报的「粗铜大开口 mouth + stub 臂 / 与流体管产生连接反应」）。
     *       现在零连接 ⇒ 六个方向全 false、六个 cap 全 false、{@code cap_dir = none}；
     *       外观由 blockstate 的「孤立直管」选择器画成一截横向直管（2026-12-28 修：
     *       旧写法零连接仍把六个 cap 置 true，六块板围成一个奶油方块）。</li>
     * </ol>
     *
     * <p>🔴 <b>2026-12-26 去掉「原态相邻数 == 2 取原态」分支</b>：旧规则③ 在本格原先
     * 恰有 2 个臂时直接返回 {@code original}（<b>刷新前</b>的状态），会丢掉这一轮
     * 新连上的第三个邻居、或在邻居被拆后留下旧臂（假臂 / 丢连接）。方向布尔永远以
     * 本轮六向刷新结果为准（{@code cameFrom} 那一面本轮邻格没变，保持原值）。
     *
     * @param state    当前状态
     * @param dir      本轮「新增」/变化的方向（放置时 = 玩家看的方向；零连接时不再用它造 stub）
     * @param cameFrom 本轮不改写的方向（可为 {@code null} = 六面全查）
     * @param level    世界
     * @param pos      本格位置
     * @return 刷好的方块态
     */
    public BlockState updateBlockState(BlockState state, Direction dir, Direction cameFrom,
                                       BlockAndTintGetter level, BlockPos pos) {
        // ① 六向各自刷一遍（cameFrom 那一面本轮邻格没变，保留原值）。
        for (Direction d : Direction.values()) {
            if (d == cameFrom) {
                continue;
            }
            BlockPos neighbourPos = pos.relative(d);
            BlockState neighbourState = level.getBlockState(neighbourPos);
            boolean connect = GasConnection.canConnectTo(level, neighbourPos, neighbourState, d);
            state = state.setValue(PROPERTY_BY_DIRECTION.get(d), connect);
        }

        // ② 单开口端：方向布尔只表示真连接（不再给对面补假臂，2026-11-26）；
        //    死端方向记进 CAP_DIR，模型只在那一面画 mouth。
        int refreshed = 0;
        Direction only = null;
        for (Direction d : Direction.values()) {
            if (isOpen(state, d)) {
                refreshed++;
                only = d;
            }
        }
        // ② 单开口端 → 对面记 cap_dir；两根以上 / 零连接 → cap_dir = none。
        //    2026-12-26 零连接不再按放置方向 dir 造 stub 臂（见方法 javadoc 规则 ④）。
        return withCaps(state, capDirFor(refreshed, only));
    }

    /**
     * <b>纯逻辑：刷新后的真连接数 → 模型的死端管口方向 {@code cap_dir}</b>。
     *
     * <p>只有<b>恰好一个</b>真连接时，它的<b>对面</b>才是死端（{@code cap_dir} = 那个连接的反方向）；
     * 零连接（不再造 stub 臂）/ 两根以上（含直通、拐弯、三通）都返回 {@link CapSide#NONE}。
     * 抽成公开静态纯函数是为了让离线自测能直接断言「零连接不产生 mouth」。
     *
     * @param refreshed 本轮六向刷新后的真连接数
     * @param onlyOpen  恰好一个真连接时的方向（其它情况可为 {@code null}）
     * @return 死端管口方向；没有死端 ⇒ {@link CapSide#NONE}
     */
    public static CapSide capDirFor(int refreshed, Direction onlyOpen) {
        Direction dead = GasConnection.deadEndCapDirection(refreshed, onlyOpen);
        return dead == null ? CapSide.NONE : CapSide.of(dead);
    }

    /**
     * <b>把六个 cap 布尔按「未连接且不是 mouth」刷一遍</b>（2026-11-26 修模型）。
     *
     * <p>blockstate 的 shell 只画 12×12 框；每个面的 6×6 面心必须由
     * arm（真连接，内方是管孔）/ mouth（cap_dir，开口法兰）/ cap（其余）三选一填。
     * 这里只写 cap 布尔；arm / mouth 由方向布尔和 {@link #CAP_DIR} 表达。
     *
     * <p>🔴 2026-12-28 修「单独放一根气体管道渲染成一整个奶油方块」：cap 板是
     * <b>壳框</b>上的面心补片 —— 只有<b>至少有一根真连接</b>（壳被画出）时才该补。
     * 零连接时六臂全 false、壳不画，若仍把六个 cap 全置 true，六块板会围成一个
     * 8×8 实心方块（模型里看不见管芯）。因此 <b>零连接 ⇒ 六个 cap 全 false</b>，
     * 单独一格的外观交给 blockstate 的「孤立直管」选择器（横向直管模型）。
     *
     * @param state  已刷好方向布尔的方块态
     * @param capDir 死端管口方向（没有则 {@link CapSide#NONE}）
     * @return 六个 cap 布尔 + {@code cap_dir} 都写好的状态
     */
    private static BlockState withCaps(BlockState state, CapSide capDir) {
        boolean anyOpen = false;
        for (Direction d : Direction.values()) {
            if (isOpen(state, d)) {
                anyOpen = true;
                break;
            }
        }
        for (Direction d : Direction.values()) {
            boolean open = isOpen(state, d);
            boolean capped = anyOpen && !open && capDir != CapSide.of(d);
            state = state.setValue(CAP_BY_DIRECTION.get(d), capped);
        }
        return state.setValue(CAP_DIR, capDir);
    }

    // ── 结构旋转 / 镜像（蓝图 / /place / 结构方块）──────────────────────────
    //
    //   原版 1.21.1 PipeBlock 不再覆写 rotate/mirror（javap 核过，继承 BlockBehaviour
    //   的恒等实现）⇒ 不补的话带旋转的结构里六向臂与 CAP_DIR 原地不动、与旁边方块
    //   错位。这里把六向布尔、六个 cap 布尔与 cap_dir 一起按方向旋转/镜像；
    //   90° 旋转再把孤立直管轴向 ISO_X 翻转（Z ↔ X），180° / 镜像不改变轴。

    /**
     * <b>结构旋转</b>：九向数据（六臂 + 六 cap + cap_dir）跟着转，90° 时翻
     * {@link #ISO_X}。
     *
     * @param state 方块态
     * @param rot   旋转
     * @return 旋转后的方块态
     */
    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        switch (rot) {
            case CLOCKWISE_180:
                return state.setValue(NORTH, state.getValue(SOUTH))
                        .setValue(EAST, state.getValue(WEST))
                        .setValue(SOUTH, state.getValue(NORTH))
                        .setValue(WEST, state.getValue(EAST))
                        .setValue(CAP_NORTH, state.getValue(CAP_SOUTH))
                        .setValue(CAP_EAST, state.getValue(CAP_WEST))
                        .setValue(CAP_SOUTH, state.getValue(CAP_NORTH))
                        .setValue(CAP_WEST, state.getValue(CAP_EAST))
                        .setValue(CAP_DIR, transformCap(state.getValue(CAP_DIR), rot::rotate));
            case CLOCKWISE_90:
                return state.setValue(NORTH, state.getValue(WEST))
                        .setValue(EAST, state.getValue(NORTH))
                        .setValue(SOUTH, state.getValue(EAST))
                        .setValue(WEST, state.getValue(SOUTH))
                        .setValue(CAP_NORTH, state.getValue(CAP_WEST))
                        .setValue(CAP_EAST, state.getValue(CAP_NORTH))
                        .setValue(CAP_SOUTH, state.getValue(CAP_EAST))
                        .setValue(CAP_WEST, state.getValue(CAP_SOUTH))
                        .setValue(CAP_DIR, transformCap(state.getValue(CAP_DIR), rot::rotate))
                        .setValue(ISO_X, !state.getValue(ISO_X));
            case COUNTERCLOCKWISE_90:
                return state.setValue(NORTH, state.getValue(EAST))
                        .setValue(EAST, state.getValue(SOUTH))
                        .setValue(SOUTH, state.getValue(WEST))
                        .setValue(WEST, state.getValue(NORTH))
                        .setValue(CAP_NORTH, state.getValue(CAP_EAST))
                        .setValue(CAP_EAST, state.getValue(CAP_SOUTH))
                        .setValue(CAP_SOUTH, state.getValue(CAP_WEST))
                        .setValue(CAP_WEST, state.getValue(CAP_NORTH))
                        .setValue(CAP_DIR, transformCap(state.getValue(CAP_DIR), rot::rotate))
                        .setValue(ISO_X, !state.getValue(ISO_X));
            default:
                return state;
        }
    }

    /**
     * <b>结构镜像</b>：{@code LEFT_RIGHT} 交换南北（Z 轴镜像），{@code FRONT_BACK}
     * 交换东西（X 轴镜像）；{@link #ISO_X} 是「哪根水平轴」不受镜像影响。
     *
     * @param state  方块态
     * @param mirror 镜像
     * @return 镜像后的方块态
     */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        switch (mirror) {
            case LEFT_RIGHT:
                return state.setValue(NORTH, state.getValue(SOUTH))
                        .setValue(SOUTH, state.getValue(NORTH))
                        .setValue(CAP_NORTH, state.getValue(CAP_SOUTH))
                        .setValue(CAP_SOUTH, state.getValue(CAP_NORTH))
                        .setValue(CAP_DIR, transformCap(state.getValue(CAP_DIR), mirror::mirror));
            case FRONT_BACK:
                return state.setValue(EAST, state.getValue(WEST))
                        .setValue(WEST, state.getValue(EAST))
                        .setValue(CAP_EAST, state.getValue(CAP_WEST))
                        .setValue(CAP_WEST, state.getValue(CAP_EAST))
                        .setValue(CAP_DIR, transformCap(state.getValue(CAP_DIR), mirror::mirror));
            default:
                return state;
        }
    }

    /** 把 {@code cap_dir} 按给定方向变换（{@code Rotation::rotate} / {@code Mirror::mirror}）改写。 */
    private static CapSide transformCap(CapSide cap,
                                        java.util.function.UnaryOperator<Direction> f) {
        if (cap == null || cap == CapSide.NONE) {
            return CapSide.NONE;
        }
        Direction dir = switch (cap) {
            case UP -> Direction.UP;
            case DOWN -> Direction.DOWN;
            case NORTH -> Direction.NORTH;
            case SOUTH -> Direction.SOUTH;
            case EAST -> Direction.EAST;
            case WEST -> Direction.WEST;
            default -> null;
        };
        return dir == null ? CapSide.NONE : CapSide.of(f.apply(dir));
    }

    /**
     * <b>这一面是不是开着</b> —— 读那一面的方向布尔。
     * <p>🔴 <b>不能</b>直接抄 Create 的 {@code isOpenAt}：那是它自己类上的公开静态方法，
     * 原版 {@code PipeBlock} 没有 ⇒ 自建时必须自己写这一行（否则编译期就红）。
     *
     * @param state 方块态
     * @param dir   方向
     * @return 该面的方向布尔
     */
    private static boolean isOpen(BlockState state, Direction dir) {
        return state.getValue(PROPERTY_BY_DIRECTION.get(dir));
    }

    /**
     * <b>放下</b>：叫醒本格与六邻的「下一步搬运」，并（状态真的变了时）排一个立刻的 tick。
     * <p>照学 Create 的 {@code onPlace}（它只做后半段）；前半段是自建输运的「拓扑变了 ⇒
     * 立刻重算」落点（文档 §5.2：拓扑只在变动时重建，绝不每 tick）。
     */
    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        if (level.isClientSide) {
            return;
        }
        if (state != oldState) {
            level.scheduleTick(pos, this, 1, TickPriority.HIGH);
        }
    }

    /**
     * <b>被拆</b>：把压力传播给相邻管网（它们少了一根可搬的管）。
     * <p>🔴 末尾必须 {@code super.onRemove(...)}：原版 {@code BlockBehaviour.onRemove} 负责
     * {@code level.removeBlockEntity(pos)}。漏了它 ⇒ 挖掉管子留下孤儿 BE + 残留 ticker
     * （日志 `Block entity gas_pipe @ ... state air invalid for ticking`；存档里 air 格挂着 BE）。</p>
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!level.isClientSide && !state.is(newState.getBlock())) {
            GasPropagator.propagateChangedPipe(level, pos, state);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * <b>邻居方块变了</b>：只有「这一面本来就开着臂」或「新邻居是可接对象」时才排一个
     * {@code HIGH} 优先 tick（重算压力传播）。邻居的无关状态变化（机器亮灯、红石、杂项方块）
     * 不再无条件触发半径 16 的整段清压重传播。
     *
     * <p>臂还没开、且新邻居是输运件时：输运件自己那一侧的 {@code onPlace} / {@code updateShape}
     * 会排 tick（并触发本格的 {@code updateShape} 补臂）；只有「新接上的是端点」
     * （交出 {@code GAS_HANDLER}、自己没有传播入口）才由这里补排。</p>
     */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos neighborPos, boolean movedByPiston) {
        if (level.isClientSide) {
            return;
        }
        Direction dir = null;
        for (Direction d : Direction.values()) {
            if (pos.relative(d).equals(neighborPos)) {
                dir = d;
                break;
            }
        }
        if (dir == null) {
            return;
        }
        BlockState neighborState = level.getBlockState(neighborPos);
        boolean wasOpen = isOpen(state, dir);
        boolean nowConnectable = GasConnection.canConnectTo(level, neighborPos, neighborState, dir);
        if (!wasOpen) {
            if (!nowConnectable) {
                return;
            }
            if (neighborState.getBlock() instanceof GasTransportBlock) {
                return;   // 输运件自己的 onPlace / updateShape 已排 tick
            }
        } else if (nowConnectable && !(neighborState.getBlock() instanceof GasTransportBlock)) {
            // 2026-12-29 性能：开着臂 + 邻居仍可连 + 非输运件 ⇒ 连接态没变
            //（邻居只是改了无关状态），不必排 HIGH tick 重跑整段清压 / 重传播。
            // 输运件邻居（泵 / 阀 / 智能管换向、换轴）仍照排：它们的方块态变化会影响压力分布。
            return;
        }
        level.scheduleTick(pos, this, 1, TickPriority.HIGH);
    }

    /**
     * <b>排到的那一拍</b>：叫醒本格与六邻的下一步搬运。
     * <p>🔴 自建管网没有「全图压力传播」要在这一拍跑（那是 Create 的做法）；这里只把
     * 「下一步搬运」提前到下一 tick —— 这就是 {@link GasPipeBlockEntity} 里
     * 「拓扑变动 ⇒ 立刻重算，否则每 5 刻一步」的落点。
     */
    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        GasPropagator.propagateChangedPipe(level, pos, state);
    }

    // ── 扳手（过渡实现：见类 javadoc）─────────────────────────────────────

    /**
     * <b>扳手右击本管</b> —— 只处理支架拆卸手势，其余一律 {@code PASS}
     * （<b>绝不换方块</b>）。
     *
     * <p>🔴 <b>为什么必须有这个覆写</b>：原来继承 Create 的管道时，扳手会把这一格换成
     * {@code create:glass_fluid_pipe}（玻璃流体管道），而且<b>转不回来</b>
     * （转回来得到 {@code create:fluid_pipe}）—— 玩家的气体管会永久变成别人的管子，
     * {@code MANIFOLD} 与格里的气全丢。基类换成原版 {@code PipeBlock} 后那条路已经在
     * 结构上不存在；本方法把「<b>PASS</b>」这条意图显式写下来，不留「万一将来基类又
     * 带上扳手行为」的口子。
     *
     * <p>🔴 <b>第一行必须是支架</b>：{@code tryRemoveBracket} 是
     * {@link IWrenchableWithBracket} 的默认实现（先查支架 behaviour）。
     * ⚠️ <b>P1 的实情</b>：支架 behaviour（{@code BracketedBlockEntityBehaviour}）
     * 原本是 {@code FluidPipeBlockEntity#addBehaviours} <b>无条件挂</b>的；P1 之后我们的
     * BE 是普通 {@code BlockEntity}、<b>不挂任何 behaviour</b> ⇒ 这一格<b>不可能有支架</b>，
     * {@code tryRemoveBracket} 现在恒返回 {@code false}。这一行是<b>留给将来的稳定入口</b>：
     * 哪一阶段把支架行为装回来（或 P7 给阀门做吸附时顺手统一），不用再动本方法。
     *
     * <p>🔸 <b>替换点（若日后要做自己的观察窗变体）</b>：就在这里。
     * 用户还没拍板「要不要做我们自己的玻璃气体管道」；真要做时，本方法改成
     * 「换成 {@code GasPipeBlock} 的观察窗方块态 / 换成一个同族的观察窗方块」即可，
     * <b>调用方一行不用动</b>（它们只认 {@code IWrenchable} 这一个手势）。
     *
     * @param state   本格状态
     * @param context 右击上下文
     * @return 拆到支架 ⇒ {@code SUCCESS}；其余 ⇒ {@code PASS}（无事可做）
     */
    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        if (tryRemoveBracket(context)) {
            return InteractionResult.SUCCESS;
        }
        return InteractionResult.PASS;
    }

    /**
     * {@link IWrenchableWithBracket} 要求的抽象方法 —— <b>本件没有支架可拆</b>
     * （见 {@link #onWrenched}：P1 后我们的 BE 不挂支架 behaviour）。
     *
     * @param level             世界
     * @param pos               位置
     * @param inOnReplacedContext 是否在 {@code onRemove} 上下文里
     * @return 恒 {@link Optional#empty()}
     */
    @Override
    public Optional<ItemStack> removeBracket(BlockGetter level, BlockPos pos,
                                             boolean inOnReplacedContext) {
        return Optional.empty();
    }
}
