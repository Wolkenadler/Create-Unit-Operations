/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.GasPumpBlockEntity;
import com.rog.unit_operations.bootstrap.ModGasPump;
import com.rog.unit_operations.gas.network.GasTransportBlock;

import com.simibubi.create.content.kinetics.base.KineticBlock;
import com.simibubi.create.foundation.block.IBE;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>往复气泵（{@code unit_operations:gas_pump}）</b> —— R 版：卧式缸体 + 螺栓缸盖
 * + 四根拉杆 + 填料压盖伸出的活塞杆 + 十字头 + 两只单向阀罩 + 顶部一只<b>能转的手轮</b>。
 *
 * <h2>它为什么<b>不</b>复用 {@link GasMachineBlock}</h2>
 * 那支薄壳是「无方块实体的静态件」——它的形状来源写死成 {@link GasShapes}、
 * {@code shapeAt} 是 {@code final}。本泵要挂 BE（开关 NBT + 手轮 BER）且形状表
 * 另开一份（{@link GasPumpShapes}，因为它带手轮那一支）。强行派生得改既有类 +
 * 把 {@code gas_pump} 塞进 {@code GasShapes.IDS}（连带改自测第 26 组）——
 * 违反本轮「只追加、不重排既有内容」的并发写纪律。所以本类照
 * {@link GasMachineBlock} / {@link LithographyControllerBlock} 的写法自成一类。
 *
 * <h2>🔴 为什么<b>要</b>朝向（读模型读出来的，不是照抄任务书）</h2>
 * 判据 = 本工程既有的「方向件」判据：模型的 element 盒组绕 Y 转 90° 后与自身不全等。
 * 本泵 authored（北）下三个水平面各有特征：
 * <ul>
 *   <li>进气口在<b>西</b>（{@code in.*}，x 0..3.6）；</li>
 *   <li>出气口在<b>东</b>（{@code out.*}，x 12.4..16）；</li>
 *   <li>应力接口（传动座）在<b>南</b>（{@code drive.*}，z 13.4..17.7）；
 *       压力表也在南面。</li>
 * </ul>
 * ⇒ 转 90° 三个口的位置全变 ⇒ 必定不全等 ⇒ <b>要 {@code FACING}</b>。
 * （手轮本身在竖直中轴上、四向全等，决定朝向的不是手轮而是这三个口。）
 *
 * <h2>朝向口径（逐字照抄 {@link GasMachineBlock}）</h2>
 * <ul>
 *   <li>放下时特征面（authored -Z＝北面）朝玩家 ⇒
 *       {@code FACING = context.getHorizontalDirection().getOpposite()}；</li>
 *   <li>blockstate {@code y} 角度 = {@code facing*90}
 *       （north=0 / east=90 / south=180 / west=270，由资产脚本落地）；</li>
 *   <li>状态 → 下标走 {@link PoolGeometry#facingIndexFrom2D}（<b>不</b>另抄一份映射）。</li>
 * </ul>
 *
 * <h2>🔴 范围</h2>
 * <b>做</b>：注册 · 朝向 · 碰撞/选中盒 · 方块实体 · <b>右键翻手轮开关</b>（存 NBT）·
 * <b>ON 时给相邻管网补压力</b> · <b>接入 Create 应力</b>（2026-10-04 用户
 * 「接应力还是要的」）· <b>吃到应力就亮的小红灯</b> · 🔴 <b>2026-10-06 起还带
 * {@link #REVERSED}（转向定方向 ⇒ 流向牌两态）</b>。
 * <p>🔴 <b>2026-12-30</b>：用户要求「改一下破坏时的粒子效果」⇒ 服务端破坏粒子爆发见
 * {@link #spawnAfterBreak}（主路）与 {@link #playerWillDestroy}（创造 / 不可采集兜底），
 * 主题 = 泵体/管口泄压气雾 + 手轮/传动金属火花（21 颗，保留原版碎屑）。
 * <p>🔴 <b>手轮不接转速</b>：它只是 0°/90° 的开关。真正转的是<b>南面传动座</b>
 * （{@code drive.*}，轴 = Z、轴心 x=8/y=8），由 BER 画（{@code GasPumpRenderer}）。
 *
 * @see GasPumpShapes 形状的唯一权威（纯类）
 * @see GasPumpBlockEntity 开关状态（NBT）/ 转速 / LIT 同步
 * @see com.rog.unit_operations.client.GasPumpRenderer 手轮（开关）+ 传动座（转速）的 BER
 * @see GasMachineBlock 姊妹类（无 BE 的气体族静态壳）
 */
public class GasPumpBlock extends KineticBlock implements IBE<GasPumpBlockEntity>, GasTransportBlock {

    /** 只有进气 / 出气两面可过流（泵 = 输运件 + 压力源）。 */
    @Override
    public boolean canHaveFlowToward(BlockState state, Direction side) {
        if (state == null || side == null) {
            return false;
        }
        boolean rev = state.hasProperty(REVERSED) && state.getValue(REVERSED);
        return side == inletFace(state, rev) || side == outletFace(state, rev);
    }

    /** <b>水平朝向</b> —— 原版全局单例（与气体族 / 机床 / 池子同一取向）。 */
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;

    /**
     * <b>竖起来</b> —— 名字与阀门 / Create 的同名字面量一致（{@code axis_along_first}）。
     *
     * <p>🔴 气泵这里的含义（见 {@link GasPumpPlacement} 的类 javadoc）：
     * <b>「功能轴取两根垂直轴里的第二根 = 竖直那根 Y」</b>。
     * {@code false} = 2026-10-04 起的老口径（功能轴 = 另一根<b>水平</b>轴）⇒ <b>老存档
     * 缺这个属性时默认 false，读回原样</b>；{@code true} = 竖泵（气缸沿 Y、下进上出）。
     */
    public static final BooleanProperty AXIS_ALONG_FIRST_COORDINATE =
            BooleanProperty.create("axis_along_first");

    /**
     * <b>指示灯状态</b> —— 语义 = <b>「这一 tick 有没有吃到应力（在转）」</b>，
     * <b>与手轮开关无关</b>（手轮只决定通不通气）。
     * <p>🔴 由 BE 每 tick 按 {@code GasKinetics.litFor(getSpeed())} 写回。
     */
    public static final BooleanProperty LIT = BlockStateProperties.LIT;

    /**
     * <b>传动轴是不是反转</b>（{@code rpm &lt; 0}）—— 流向牌的<b>两态开关</b>。
     *
     * <h2>🔴 2026-10-06（#5）「转向定方向」的落点：<b>用 blockstate 选模型</b></h2>
     * 用户拍板「流向标识就按 _pump_flow_sign」（预览/气体流向标识/_pump_flow_sign.png）
     * 之后，主 agent 在三案里定了 <b>(a) blockstate 加一位</b>：
     * <b>纯资源、运行时零每帧开销</b>，且工程里阀门 {@code gas_valve} 的
     * {@code enabled} 就是「用 blockstate 选模型」的现成先例。
     * <p>这一位<b>只</b>决定 blockstate 指到哪一套模型：{@code false} =
     * {@code gas_pump_body[_vert][_lit]}（那块流向牌烘成**指东**＝正转基准），
     * {@code true} = {@code gas_pump_body_rev[_vert][_lit]}（同一块牌子换一枚
     * **镜像**瓦片 ⇒ 楔子指西）。两套模型**只差流向牌的 uv**
     * （见 工具/gen_gas_pump_assets.py 的 {@code with_rev_sign}）。
     *
     * <h2>⚠️ 它<b>不</b>是第二个真值源</h2>
     * 「此刻算不算反转」的唯一判据仍在纯类 {@link GasKinetics#reversedFor(int)}
     * （由 BE 的 {@code reversed()} 回答）。这一位只是<b>那个判据在方块状态里的投影</b>
     * —— 由 {@code GasPumpBlockEntity#syncReversed()} <b>只在它变的那一刻</b>写回。
     * <p>🔴 <b>老存档</b>读回来没有这一位 ⇒ 取属性默认值 {@code false}
     * ＝ 正转基准 ⇒ <b>老存档 / 老搭法的观感一字不变</b>
     * （那 16 个变体仍逐字指向老模型名）。
     */
    public static final BooleanProperty REVERSED = BooleanProperty.create("reversed");

    /** 方向下标（{@link GasAxisPlacement} 的 0..5）→ 原版方向（枚举序）。 */
    private static final Direction[] DIR_BY_INDEX = {
            Direction.DOWN, Direction.UP, Direction.NORTH,
            Direction.SOUTH, Direction.WEST, Direction.EAST,
    };

    /**
     * @param properties 方块属性（在 {@code ModGasPump#properties()} 里给定：金属色、
     *                   石级硬度、需镐、金属声、{@code noOcclusion()}、活塞推不动、非红石导体）
     */
    public GasPumpBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState()
                .setValue(FACING, Direction.NORTH)
                .setValue(AXIS_ALONG_FIRST_COORDINATE, false));
    }

    /**
     * 把 {@code FACING} / {@code AXIS_ALONG_FIRST_COORDINATE} / {@code LIT} /
     * {@code REVERSED} 登记进方块状态。
     * <p>🔴 2026-10-06：加 {@code REVERSED}（转向定方向 ⇒ 流向牌两态）⇒
     * 变体数 16 → <b>32</b>（4 朝向 × 2 竖/横 × 2 lit × 2 reversed）。
     */
    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, AXIS_ALONG_FIRST_COORDINATE, LIT, REVERSED);
    }

    /** 原版方向 → {@link GasAxisPlacement} 的方向下标（枚举序，逐条写死不靠 ordinal）。 */
    static int indexOf(Direction direction) {
        return switch (direction) {
            case DOWN -> GasAxisPlacement.DOWN;
            case UP -> GasAxisPlacement.UP;
            case NORTH -> GasAxisPlacement.NORTH;
            case SOUTH -> GasAxisPlacement.SOUTH;
            case WEST -> GasAxisPlacement.WEST;
            case EAST -> GasAxisPlacement.EAST;
        };
    }

    /** {@link GasAxisPlacement} 的方向下标 → 原版方向。 */
    static Direction directionOf(int index) {
        return DIR_BY_INDEX[index];
    }

    /**
     * <b>放下时</b>：先按六向邻管定<b>功能轴</b>（{@link GasAxisPlacement#axisForPlacement}，
     * 与阀门<b>同一份</b>优先级），再定 F 传动面 / 是否竖起来。
     *
     * <h2>🔴 2026-10-05：不再「特征面朝玩家」</h2>
     * 旧实现是 {@code GasFacing.facingForPlacement(context)}（{@code getHorizontalDirection()
     * .getOpposite()}）—— 只看玩家朝向、<b>与点哪个面无关</b> ⇒ 这就是报障 #11
     * 「气泵竖不起来」。现在改为<b>看点击面</b>：玩家方向取
     * {@code context.getNearestLookingDirections()[0]}（原版会把「被点击面」提到首位）
     * ⇒ <b>点顶/底面 ⇒ 默认水平（沿玩家水平朝向，躺在地上、接口露出来）；
     * 点侧面 ⇒ 那根水平轴</b>。
     * （2026-11-21 用户要求：默认放置躺在地上，不再自动竖起来。）
     * 六向「能不能接」一律走 {@link GasConnection#canConnectTo}（唯一真值点）。
     *
     * <h2>🔴 2026-12-29：空旷处横过来，开口在两侧</h2>
     * 用户原话：「气体泵要横过来，开口在两侧」。喂给共用定轴优先级的「玩家意图方向」
     * 改为<b>垂直于玩家水平朝向</b>的那根方向（{@link GasPumpPlacement#perpendicularDir}）：
     * <ul>
     *   <li>规则①（唯一直管轴）与规则③（唯一可接轴，如放在管道顶上 ⇒ 竖泵、下进上出）
     *       原样不动；</li>
     *   <li>规则②：若左右两侧那根垂直轴上有可接邻居就听它（对齐旁边那根管）；</li>
     *   <li>规则④（空旷处）：功能轴落在左右轴 ⇒ 玩家面朝南/北 ⇒ 功能轴 X（开口东西），
     *       面朝东/西 ⇒ 功能轴 Z（开口南北）。</li>
     * </ul>
     * FACING 仍用<b>原玩家方向</b>算（{@code facingForFlowAxis(flowAxis, playerDir)}）：
     * 玩家朝向水平且 ⟂ 功能轴 ⇒ 传动方向取玩家看的方向，FACING（传动面的反面）朝玩家
     * —— 与既有朝向口径一致。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();

        boolean[] connects = new boolean[GasAxisPlacement.DIR_COUNT];
        for (Direction d : Direction.values()) {
            BlockPos neighbourPos = pos.relative(d);
            connects[indexOf(d)] = GasConnection.canConnectTo(
                    level, neighbourPos, level.getBlockState(neighbourPos), d);
        }
        // 🔴 2026-11-21：视线竖直（对着地面/天花板）时，改用玩家水平朝向 ⇒ 默认躺在地上。
        //    插在已有直管上时仍由 connects（straightRunAxis）优先对齐。
        Direction look = context.getNearestLookingDirections()[0];
        if (look.getAxis().isVertical()) {
            look = context.getHorizontalDirection();
        }
        int playerDir = indexOf(look);
        // 🔴 2026-12-29：意图轴 = 玩家水平朝向的垂直方向（左右两侧）⇒ 空旷处泵横过来、
        //    开口在两侧；直管 / 单轴吸附的优先级仍在 axisForPlacement 里。
        int intentDir = GasPumpPlacement.perpendicularDir(playerDir);
        int flowAxis = GasAxisPlacement.axisForPlacement(connects, intentDir);
        boolean vertical = GasPumpPlacement.axisAlongFirstFor(flowAxis);
        int facing = GasPumpPlacement.facingForFlowAxis(flowAxis, playerDir);

        return defaultBlockState()
                .setValue(FACING, directionOf(facing))
                .setValue(AXIS_ALONG_FIRST_COORDINATE, vertical);
    }

    /**
     * <b>本状态是不是竖起来的泵</b>（{@code axis_along_first=true}）。
     *
     * @param state 本方块状态
     * @return 竖泵 ⇒ {@code true}；属性缺失（旧状态 / 异物）⇒ {@code false}
     */
    public static boolean isVertical(BlockState state) {
        return state != null && state.hasProperty(AXIS_ALONG_FIRST_COORDINATE)
                && state.getValue(AXIS_ALONG_FIRST_COORDINATE);
    }

    /**
     * <b>结构旋转</b>（{@code /place}、结构方块）。
     * <p>不重写 ⇒ 继承 {@code Block#rotate} 的默认实现（原样返回），结构整体旋转时
     * 这一件的朝向不跟着走。
     */
    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        return state.setValue(FACING, rot.rotate(state.getValue(FACING)));
    }

    /**
     * <b>结构镜像</b> —— 先取镜像对应的旋转、再调本类的 {@link #rotate}
     * （不是直接改 {@code FACING} —— 那样在 {@code Mirror.FRONT_BACK} 下会错）。
     */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    // ── 碰撞 / 选中形状：贴合模型轮廓（唯一真相源 = GasPumpShapes）────────────

    /** <b>选中框</b> —— 这一格的盒组（{@link GasPumpShapes#boxesPx}）。永不为空。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return shapeAt(state);
    }

    /**
     * <b>碰撞形状</b> —— 与 {@link #getShape} 同盒。
     * <p>盒表来自<b>全量模型（含手轮）</b>的整数 element 盒（authored 朝向，与 {@link GasShapes}
     * 同算法）：手轮是实心件，玩家不该从它中间穿过去。
     * <p>⚠️ 本表是<b>静态</b>的 —— BER 转手轮不动它。手轮扫掠半径 4.99 px ⇒ 任意转角下
     * 它的外接都在本格 x/z ∈ [3.01,12.99] 内，且扫掠区不与机身材料相交（自测第 28 组钉住）。
     */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return shapeAt(state);
    }

    /**
     * 形态 → 朝向 → 预先并好的 {@link VoxelShape}
     * （下标 {@code [vertical ? 1 : 0][facing]}；懒加载，盒组不变、逐帧重并是白白的开销）。
     */
    private static final VoxelShape[][] SHAPES = new VoxelShape[2][GasPumpShapes.FACING_COUNT];

    /**
     * 取本格形状：朝向来自 {@code FACING}（下标走 {@link GasFacing#indexOf}，
     * <b>显式 {@code Plane.HORIZONTAL} 序</b>），形态来自 {@link #AXIS_ALONG_FIRST_COORDINATE}
     * （竖起来时盒组由 {@link GasPumpShapes#boxesPx(int, boolean)} 先绕 Z 转 90°）。
     */
    private static VoxelShape shapeAt(BlockState state) {
        int facing = GasFacing.indexOf(state, FACING);
        int v = isVertical(state) ? 1 : 0;
        VoxelShape cached = SHAPES[v][facing];
        if (cached == null) {
            cached = unionShape(GasPumpShapes.boxesPx(facing, v == 1));
            SHAPES[v][facing] = cached;
        }
        return cached;
    }

    /** 把一组像素盒并成一个 {@link VoxelShape}（{@code Block.box} 的入参正是像素）。 */
    private static VoxelShape unionShape(double[][] boxes) {
        VoxelShape shape = Shapes.empty();
        for (double[] b : boxes) {
            shape = Shapes.or(shape, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));
        }
        return shape;
    }

    // ── 方块实体 ───────────────────────────────────────────────────────────

    /**
     * 造 BE。
     * <p>🔴 {@code EntityBlock} 的默认实现<b>返回 null</b> ⇒ 不重写 ⇒ 方块能放、
     * 但右键读不到 BE（开关永远翻不动）。
     */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new GasPumpBlockEntity(pos, state);
    }

    /** @return 本方块对应的 BE 类。 */
    @Override
    public Class<GasPumpBlockEntity> getBlockEntityClass() {
        return GasPumpBlockEntity.class;
    }

    /** @return 本方块的 BE 类型（延迟取，不在静态初始化里 {@code .get()}）。 */
    @Override
    public BlockEntityType<? extends GasPumpBlockEntity> getBlockEntityType() {
        return ModGasPump.GAS_PUMP_BE.get();
    }

    // ── 传动：轴 = FACING 那条水平轴，只有传动座那一面能接 ──────────────────

    /**
     * <b>传动座在哪个世界面</b> —— authored 南面（{@code drive.*}，+Z）经
     * {@code y = facing*90} 转出来的面。
     *
     * @param state 本方块状态
     * @return {@code FACING.getOpposite()}（facing=north ⇒ 南）
     */
    private static Direction driveFace(BlockState state) {
        return state.getValue(FACING).getOpposite();
    }

    /**
     * <b>进气面（世界面）</b> —— 口径收在纯类
     * {@link GasPumpPlacement#inletFor(int, boolean, boolean)}。
     *
     * <p>水平形态（{@code aaf=false}）：authored 西面经 {@code y = facing*90} 转出来
     * （{@code facing=north} ⇒ 西）—— 与 2026-10-04 起的老口径逐字相同；
     * 竖直形态（{@code aaf=true}）：<b>下</b>（气缸沿 Y、下进上出）。
     *
     * <p>🔴 <b>2026-10-06 起多一个「转向」入参</b>（用户裁定「传动轴转动方向不一样，
     * 泵气方向不一样」）：上面那些说的是<b>正转基准</b>；{@code reversed=true}
     * 时进 / 出气面<b>互换</b>（竖直泵于是变成「上进下出」）。
     * 「什么转速算反转」在纯类 {@link GasKinetics#reversedFor(int)}，
     * <b>本类不读转速</b>（方块状态里没有转速，读它是第二本账）。
     *
     * @param state    本方块状态
     * @param reversed 传动轴是否反转（判据：{@link GasKinetics#reversedFor(int)}）
     * @return 进气面（P3 起：泵<b>只</b>从这一面吸气）
     */
    public static Direction inletFace(BlockState state, boolean reversed) {
        return directionOf(GasPumpPlacement.inletFor(
                indexOf(state.getValue(FACING)), isVertical(state), reversed));
    }

    /**
     * <b>出气面（世界面）</b> —— 口径收在纯类
     * {@link GasPumpPlacement#outletFor(int, boolean, boolean)}。
     *
     * <p>水平形态：authored 东面转出来（{@code facing=north} ⇒ 东）；竖直形态：<b>上</b>。
     * 这些是<b>正转基准</b>；{@code reversed=true} ⇒ 互换（见
     * {@link #inletFace(BlockState, boolean)} 的同一条说明）。
     *
     * @param state    本方块状态
     * @param reversed 传动轴是否反转
     * @return 出气面（P3 起：泵<b>只</b>往这一面推气）
     */
    public static Direction outletFace(BlockState state, boolean reversed) {
        return directionOf(GasPumpPlacement.outletFor(
                indexOf(state.getValue(FACING)), isVertical(state), reversed));
    }

    /**
     * 旋转轴 = <b>{@link #FACING} 那条水平轴</b>（南北 = 前后）。
     * <p>依据：authored（FACING=north）下传动座在南面（{@code drive.*} z 13.4..17.7）
     * ⇒ 轴 = Z；blockstate 的 {@code y = facing*90} 把 authored Z 转到 FACING 的轴。
     */
    @Override
    public Direction.Axis getRotationAxis(BlockState state) {
        return state.getValue(FACING).getAxis();
    }

    /**
     * 哪几个面能接传动轴：<b>只有传动座那一面</b>（facing 的反面）。
     * <p>🔴 与机床那种「轴的两个端面都行」刻意不同：本泵只有南面模型上真有一根
     * 传动轴，反面（北面）是气缸头（{@code cyl.head}）—— 接上去只会穿进气缸里。
     */
    @Override
    public boolean hasShaftTowards(LevelReader level, BlockPos pos, BlockState state, Direction face) {
        return face == driveFace(state);
    }

    // ── 右键：翻手轮开关 ────────────────────────────────────────────────────

    /**
     * <b>空手右键 ⇒ 手轮开关翻转</b>（开 ↔ 关），手轮由 BER 平滑转到另一个角度。
     *
     * <h2>🔴 为什么挂在 {@code useWithoutItem}（空手）而不是 {@code useItemOn}</h2>
     * 手里拿着方块右键时，原版 {@code BlockItem#useOn} 要能照常把方块放下去
     * —— 抢了它，玩家就没法靠着泵搭东西。空手右键是「操作这台机器」的自然手势，
     * 且不与放置/其它物品交互打架。
     *
     * <p>🔴 <b>只在服务端翻</b>：客户端也翻的话两边各翻各的、永远对不上
     * （客户端那份只是服务端推过来的镜像，见 {@link GasPumpBlockEntity}）。
     *
     * <h2>🔴 持扳手 ⇒ <b>让路</b>（不翻开关，交回 Create 的扳手管线）</h2>
     * 原版时序（{@code ServerPlayerGameMode#useItemOn} 反编译，见 {@link GasWrenchGestures}）：
     * 本方法在 {@code ItemStack#useOn} <b>之前</b>跑，而 {@code WrenchItem#useOn} 才在那之后调
     * {@code IWrenchable#onWrenched}（{@link #getRotatedBlockState} → 转 90°）。
     * ⇒ 这里若照旧「翻开关 + 消费」，<b>扳手永远转不动、只会翻手轮</b>
     * （用户实机报的「拿扳手右键应当只改朝向、不翻开关」）。
     *
     * @see GasWrenchGestures 让路判据与整条时序的依据
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        // 🔴 持 Create 扳手 ⇒ PASS（不消费）。于是第 4 步 stack.useOn 照常跑，
        //    WrenchItem#useOn → IWrenchable#onWrenched → 本类的 getRotatedBlockState（只转朝向）。
        if (GasWrenchGestures.holdsWrench(player)) {
            return InteractionResult.PASS;
        }
        if (level.getBlockEntity(pos) instanceof GasPumpBlockEntity pump) {
            if (!level.isClientSide) {
                pump.toggle();
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
        return InteractionResult.PASS;
    }

    // ── 扳手转向：玩家「能设置方向」（放置之外的第二条路）────────────────────
    //
    //   用户原话：「气体泵你做一个能设置方向的功能即可，类似于动力泵」。
    //   放下时本来就按玩家朝向定了方向（getStateForPlacement）；本条补的是
    //   「放下之后也能改」—— 与 Create 动力泵的扳手手势一致。本工程对扳手
    //   并无统一口径（化学反应池/电解池可拧、机床不可拧，各自成案），故此处按
    //   「本泵是方向件、拧一下最自然」定案：可拧。

    /**
     * <b>扳手转出来的状态</b> —— <b>顺时针走一步</b>（复用 {@link #rotate}，与结构旋转同一条路）。
     *
     * <p>🔴 为什么复用 {@code rotate(state, Rotation.CLOCKWISE_90)} 而不另写一张
     * 「下标 +1」的表：本泵的朝向属性就是 {@code BlockStateProperties.HORIZONTAL_FACING}，
     * MC {@code Rotation#rotate(Direction)} 对它正是 north→east→south→west
     * （与 {@link PoolGeometry#rotatedFacing} 逐条同向）⇒ 扳手与结构旋转<b>不可能漂移</b>。
     *
     * @param state 当前状态
     * @param face  被点击的面（本泵不看它，拧一圈与点击哪个面无关）
     * @return 顺时针 90° 后的状态
     */
    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return rotate(state, Rotation.CLOCKWISE_90);
    }

    /**
     * <b>扳手右击 ⇒ 转 90°「设置方向」</b>。
     *
     * <p>🔴 2026-10-04 起本类<b>不再覆写 {@code onWrenched}</b>：本泵现在是动能方块
     * （{@code extends KineticBlock}）⇒ {@code IWrenchable} 的默认实现走
     * {@code KineticBlockEntity.switchToBlockState}，转速 / 网络随状态一起搬
     * —— 比手工 {@code setBlockAndUpdate} 正确（与分离器同口径）。
     *
     * <p>⚠️ <b>与空手右键的分工</b>：空手 ⇒ {@link #useWithoutItem} 翻手轮<b>开关</b>；
     * 手持扳手 ⇒ 走默认实现改<b>方向</b>（Create {@code WrenchItem} 认出
     * {@code IWrenchable} 后调到这里）。两条手势互不打架。
     */

    // ── 破坏粒子：泵体/管口泄压气雾 + 手轮/传动金属火花（2026-12-30 用户要求）──────

    /** 进 / 出气口泄压气雾（{@code CLOUD}）总数：进气口 4 + 出气口 4 = 8。 */
    private static final int BREAK_CLOUD_COUNT = 8;
    /** 顶部格栅白烟（{@code WHITE_SMOKE}）总数：5。 */
    private static final int BREAK_WHITE_SMOKE_COUNT = 5;
    /** 顶部格栅深灰烟（{@code SMOKE}）总数：2。 */
    private static final int BREAK_SMOKE_COUNT = 2;
    /** 手轮轮毂 2 + 南面传动座 2（{@code ELECTRIC_SPARK}）总数：4。 */
    private static final int BREAK_ELECTRIC_SPARK_COUNT = 4;
    /** 手轮轮毂 1 + 南面传动座 1（{@code CRIT} 星火）总数：2。 */
    private static final int BREAK_CRIT_COUNT = 2;

    /**
     * <b>破坏粒子爆发（2026-12-30，用户要求「改一下破坏时的粒子效果」）</b>。
     *
     * <h2>主题与清单（共 21 颗 ∈ [15,25]，短寿命、小速度、不卡）</h2>
     * <ul>
     *   <li>{@code CLOUD} ×8 —— 进气口 4 + 出气口 4：泵体/管口泄压的灰白气雾；</li>
     *   <li>{@code WHITE_SMOKE} ×5 —— 顶部格栅：余压白烟；</li>
     *   <li>{@code SMOKE} ×2 —— 顶部格栅：少量深灰烟；</li>
     *   <li>{@code ELECTRIC_SPARK} ×4 —— 手轮轮毂 2 + 南面传动座 2：金属电火花；</li>
     *   <li>{@code CRIT} ×2 —— 手轮轮毂 1 + 南面传动座 1：金属崩出的星火。</li>
     * </ul>
     * <p>另有<b>原版方块碎屑</b>：本类不碰客户端破坏特效 / {@code addDestroyBlockEffect}；
     * {@code super.playerWillDestroy(...)}（→ {@code Block#spawnDestroyParticles} → levelEvent 2001）
     * 照常执行，碎屑一块不少。
     *
     * <h2>🔴 为什么是「{@code spawnAfterBreak} 主路 + {@code playerWillDestroy} 兜底」</h2>
     * 逐行读过 1.21.1 / NeoForge 21.1.250 源码（{@code ServerPlayerGameMode#destroyBlock}）：
     * <ul>
     *   <li>生存且工具够（可采集）：{@code playerDestroy → Block.dropResources →
     *       CommonHooks.handleBlockDrops → state.spawnAfterBreak(...)} ⇒ 主路恰好一次；</li>
     *   <li><b>创造模式</b>（creative 分支直接 {@code removeBlock}）与<b>工具不够、不掉落</b>的
     *       生存破坏：<b>不会</b>走到 {@code spawnAfterBreak} ⇒ 由 {@code playerWillDestroy}
     *       在服务端补发；</li>
     *   <li>{@code playerWillDestroy} 在客户端也会被调用（{@code MultiPlayerGameMode}）⇒ 用
     *       {@code level instanceof ServerLevel} 守卫，只在服务端发，客户端靠 {@code sendParticles}
     *       广播；</li>
     *   <li><b>两路互斥</b>：正途（非创造且可采集）在 {@code playerWillDestroy} 不发，交给
     *       {@code spawnAfterBreak}；创造 / 不可采集在 {@code playerWillDestroy} 发完，之后
     *       {@code spawnAfterBreak} 也不会被调 ⇒ <b>任意一次玩家破坏恰好爆发一次</b>
     *       （{@code canHarvestBlock} 与 {@code ServerPlayerGameMode} 的 {@code flag1} 在同一时刻、
     *       同一工具/世界状态下求值，判据一致）。</li>
     * </ul>
     * 另：爆炸等非玩家破坏只走 {@code onExplosionHit → spawnAfterBreak}（也只一次）；
     * 不覆盖 {@code playerDestroy} / {@code onDestroyedByPlayer}，不引客户端专用类（专用服安全），
     * 不改破坏/掉落/冷却/网络逻辑。
     * <p>🔸 沿革：2026-12-30 之前本类没有定制破坏粒子（只有原版碎屑）。
     */
    @Override
    protected void spawnAfterBreak(BlockState state, ServerLevel level, BlockPos pos,
                                   ItemStack stack, boolean dropExperience) {
        super.spawnAfterBreak(state, level, pos, stack, dropExperience);
        spawnBreakBurst(state, level, pos);
    }

    /**
     * 玩家破坏前的服务端兜底 —— 只补 {@code spawnAfterBreak} 到不了的两路
     * （创造模式 / 工具不够不可采集）；正途不发，避免双触发。
     * <p>🔴 {@code super.playerWillDestroy(...)} 必须调用：它发原版碎屑事件并返回状态。
     */
    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
        if (level instanceof ServerLevel server && player != null
                && (player.isCreative() || !state.canHarvestBlock(server, pos, player))) {
            spawnBreakBurst(state, server, pos);
        }
        return super.playerWillDestroy(level, pos, state, player);
    }

    /** 服务端爆发本体（{@code sendParticles} 广播给周围玩家；纯服务端 API，无客户端类）。 */
    private static void spawnBreakBurst(BlockState state, ServerLevel level, BlockPos pos) {
        // 锚点 = authored 模型像素点 → 竖形态 Rz90 → FACING 水平旋转 → 本格世界坐标。
        double[] inlet = breakAnchor(state, pos, 0.35D, 8.0D, 8.0D);   // 西进气管口端面中心
        double[] outlet = breakAnchor(state, pos, 15.65D, 8.0D, 8.0D); // 东出气管口端面中心
        double[] vent = breakAnchor(state, pos, 11.6D, 13.0D, 5.1D);   // 顶部格栅正上方
        double[] wheel = breakAnchor(state, pos, 8.0D, 14.4D, 8.0D);   // 手轮轮毂中心
        double[] drive = breakAnchor(state, pos, 8.0D, 8.0D, 15.25D);  // 南面传动座中心
        // 进 / 出气口泄压：灰白气雾（每口 4 颗，共 8）
        level.sendParticles(ParticleTypes.CLOUD, inlet[0], inlet[1], inlet[2],
                BREAK_CLOUD_COUNT / 2, 0.16D, 0.16D, 0.16D, 0.012D);
        level.sendParticles(ParticleTypes.CLOUD, outlet[0], outlet[1], outlet[2],
                BREAK_CLOUD_COUNT / 2, 0.16D, 0.16D, 0.16D, 0.012D);
        // 顶部格栅：白烟 5 + 深灰烟 2（短寿命、慢速）
        level.sendParticles(ParticleTypes.WHITE_SMOKE, vent[0], vent[1], vent[2],
                BREAK_WHITE_SMOKE_COUNT, 0.26D, 0.08D, 0.26D, 0.008D);
        level.sendParticles(ParticleTypes.SMOKE, vent[0], vent[1], vent[2],
                BREAK_SMOKE_COUNT, 0.22D, 0.10D, 0.22D, 0.006D);
        // 手轮轮毂：电火花 2 + 星火 1
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, wheel[0], wheel[1], wheel[2],
                BREAK_ELECTRIC_SPARK_COUNT / 2, 0.20D, 0.14D, 0.20D, 0.020D);
        level.sendParticles(ParticleTypes.CRIT, wheel[0], wheel[1], wheel[2],
                BREAK_CRIT_COUNT / 2, 0.10D, 0.08D, 0.10D, 0.012D);
        // 南面传动座：电火花 2 + 星火 1
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, drive[0], drive[1], drive[2],
                BREAK_ELECTRIC_SPARK_COUNT / 2, 0.18D, 0.18D, 0.12D, 0.020D);
        level.sendParticles(ParticleTypes.CRIT, drive[0], drive[1], drive[2],
                BREAK_CRIT_COUNT / 2, 0.10D, 0.10D, 0.06D, 0.012D);
    }

    /**
     * authored 模型像素锚点 → 本格世界坐标（与 {@link GasPumpShapes#boxesPx(int, boolean)} 同一
     * 变换链：竖形态先绕 Z 转 90°、再按 {@code FACING} 绕水平中心 {@code (8,8)} 旋转）。
     * <p>复用 {@link GasPumpShapes#rotateZ90(double[])}（退化盒 {@code {p,p}} 的前三字段即变换后的点）
     * 与 {@link GasPumpShapes#rotateXZ(double, double, int)}，不另抄旋转公式 ⇒ 与碰撞盒/模型同向，
     * 四朝向 + 竖形态都贴合。
     */
    private static double[] breakAnchor(BlockState state, BlockPos pos,
                                        double ax, double ay, double az) {
        double x = ax;
        double y = ay;
        double z = az;
        if (isVertical(state)) {
            double[] r = GasPumpShapes.rotateZ90(new double[] {x, y, z, x, y, z});
            x = r[0];
            y = r[1];
            z = r[2];
        }
        double[] p = GasPumpShapes.rotateXZ(x, z, GasFacing.indexOf(state, FACING));
        return new double[] {
                pos.getX() + p[0] / 16.0D,
                pos.getY() + y / 16.0D,
                pos.getZ() + p[1] / 16.0D,
        };
    }
}
