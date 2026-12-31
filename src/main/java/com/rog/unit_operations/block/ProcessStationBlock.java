/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.bootstrap.ModFabItems;
import com.rog.unit_operations.bootstrap.ModLithoItems;
import com.rog.unit_operations.bootstrap.ModProcessStations;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.menu.ModMenus;
import com.simibubi.create.content.equipment.wrench.WrenchItem;
import com.simibubi.create.content.kinetics.base.KineticBlock;
import com.simibubi.create.content.kinetics.belt.BeltBlock;
import com.simibubi.create.content.logistics.depot.DepotBlock;
import com.simibubi.create.foundation.block.IBE;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.ItemTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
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
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>通用单方块工位</b>（19 个）—— 用户 2026-11-21 定的形态：
 * 「生产链条是用的通用部件，和需要应力和 FE 的那种」。
 *
 * <h2>🔴 一个类、十九个实例</h2>
 * 19 个工位共用本类；差异只是构造时传进来的 {@link StationKind}。
 * 配方 / BE / 能力 / 模型类型全部共用 ⇒ 不会出现「十九份代码各自漂移」。
 * 每个实例的动力口径由 {@link StationKind.PowerKind} 决定；两台竖炉是
 * {@link StationKind.PowerKind#HYBRID}（轴 + FE 双接口，缺一即停）。
 *
 * <h2>🔴 为什么继承 {@link KineticBlock}</h2>
 * 「接轴转」这件事 Create 已经有一整套：应力结算、转速、传动网络、扳手交互。
 * 用它的公开接口，是「和机械动力联动」而不是另起一套。
 * 轴 = 该站动力侧（{@link StationKind#side()}）那条水平轴；
 * {@link #hasShaftTowards} 只认应力站那一面 —— 两台竖炉的 {@code side()} 为
 * {@code null}，控制器四面都不接轴，Create 轴接基座的 {@code machine_stress_port}。
 *
 * <h2>🔴 物品 / 流体 / 能量能力</h2>
 * 全部注册在 {@code ModBlockCapabilities}（不是本类）。漏注册的症状是静默的：
 * 漏斗「就是不进」、管道「就是不连」、连接器「就是不给电」。
 */
public class ProcessStationBlock extends KineticBlock implements IBE<ProcessStationBlockEntity> {

    /** 正面朝向（水平四向）。模型正面 = {@code north}。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    /** 本实例的工位种类。 */
    private final StationKind kind;

    /**
     * @param properties 方块属性
     * @param kind       工位种类
     */
    public ProcessStationBlock(BlockBehaviour.Properties properties, StationKind kind) {
        super(properties);
        this.kind = kind;
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    /** @return 本方块对应的工位种类（旧方块固定；中控台按 MACHINE 属性读） */
    public StationKind kind() {
        return this.kind;
    }

    /** @return 该状态对应的工位种类（默认固定；{@link MachineConsoleBlock} 覆盖） */
    public StationKind kind(BlockState state) {
        return this.kind;
    }

    @Override
    protected MapCodec<? extends ProcessStationBlock> codec() {
        return simpleCodec(properties -> new ProcessStationBlock(properties, this.kind));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // 正面朝向玩家 ⇒ 接轴的那条轴在玩家背后。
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

    /**
     * <b>旋转轴 = 该站动力端口那条水平轴</b>（侧别由 {@link StationKind#side()} 决定）。
     *
     * <p>2026-11-22 用户裁定「可以是方块背面或左右一个方向，不要贯穿，多来点变式」
     * ⇒ 侧别收进 {@link StationKind.PortSide}：LEFT 是 X、RIGHT 是 X、BACK 是 Z。
     * 应力站拿 {@link StationPorts#shaftFace} 的轴；HYBRID 站（两台竖炉）的
     * {@code side()} 为 {@code null}（两路都做进基座结构格）⇒ 这里退回到正面水平轴，
     * 纯防御；{@link #hasShaftTowards} 对 HYBRID 恒 {@code false}，
     * Create 不会真的去转控制器。
     */
    @Override
    public Direction.Axis getRotationAxis(BlockState state) {
        Direction facing = state.getValue(FACING);
        Direction port = StationPorts.shaftFace(kind(state), facing);
        return port != null ? port.getAxis() : facing.getAxis();
    }

    /**
     * <b>只有该站的轴口面能接轴</b>（侧别见 {@link StationKind#side()}）——
     * 正面永远是面板，FE 面不接传动，其余面更不贯穿。
     * <p>HYBRID 站（两台竖炉）<b>四面都不接轴</b>：应力与 FE 都在基座结构格
     * （现行 v5 布局的 {@code machine_stress_port} / {@code machine_fe_port}），
     * 控制器本身没有轴口。
     * <p>🔴 判据收在 {@link StationPorts#acceptsShaftOn}：本方法只做转发，
     * 不许在这里再抄一遍 {@code getCounterClockWise()} / {@code getClockWise()}。
     */
    @Override
    public boolean hasShaftTowards(LevelReader level, BlockPos pos, BlockState state, Direction face) {
        // 只有应力站才有轴口，且只在该站的轴面；
        // 纯 FE 站（刻蚀 / 直写 / 测试 …）与 HYBRID 竖炉都不接轴。
        return StationPorts.acceptsShaftOn(kind(state), state.getValue(FACING), face);
    }

    /**
     * <b>允许工位悬空贴在传送带 / 置物台上方</b>。
     *
     * <h2>🔴 为什么必须重写</h2>
     * 原版 {@code Block#canSurvive} 要求正下方是「可支撑面」；Create 的
     * {@link BeltBlock} 碰撞是 4/16 薄板、{@link DepotBlock} 是 13/16 的
     * {@code CASING_13PX}，<b>都不算可支撑面</b> ⇒ 不重写就<b>根本放不上去</b>，
     * 传送带 / 置物台也就永远等不到工位（2026-11-22 实机反馈：站子放不上去）。
     * Create 自己的压床正是靠重写 {@code canSurvive}（只排除工作盆）做到悬空。
     *
     * <p>用户 2026-11-22 定的口径：<b>「隔一格或贴在上面，由功能决定」</b>，
     * 所以正下方 1 格或 2 格是 belt / depot 都放行；其余情况仍走原版支撑规则。
     *
     * <p>⚠️ 这里<b>只</b>重写 {@code canSurvive}，<b>不</b>重写 {@code updateShape}：
     * 原版 {@code BlockBehaviour#updateShape} 默认原样返回，不会重查本方法，
     * 所以拆掉下方带子 / 置物台时工位<b>不会自动掉落</b>（留在原地，玩家照常打掉）。
     * 这是有意的保守口径 —— 自动掉落会走 {@code Block.updateOrDestroy}，而本类没有为
     * 17 个普通站写自动掉内容（只有两台竖炉在 {@link #onRemove} 里 {@code dropContents}），
     * 贸然掉落可能吞掉 BE 里的输入 / 输出。另外 2 格外的那一格本来也不在
     * 原版形状更新的通知半径内。
     */
    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        return isBeltOrDepot(level, pos.below())
                || isBeltOrDepot(level, pos.below(2))
                || super.canSurvive(state, level, pos);
    }

    /** 这一格是不是 Create 的传送带 / 置物台（会随方块更新被调用，保持零分配）。 */
    private static boolean isBeltOrDepot(LevelReader level, BlockPos pos) {
        Block block = level.getBlockState(pos).getBlock();
        return block instanceof BeltBlock || block instanceof DepotBlock;
    }

    /**
     * <b>FE 端子所在的面</b>（FE 站读 {@code side()}，HYBRID 读 {@code feSide()}）。
     * <p>只有 FE 站 / HYBRID 站才有这个面；纯应力站（显影 / 塑封 …）返回 {@code null}。
     * <p>两台竖炉：恒为 {@code null} —— 应力与 FE 两路都在基座结构格
     * （{@code machine_stress_port} / {@code machine_fe_port}），控制器本身
     * 没有 FE 端子板。
     * <p>与单动力 FE 站模型里的 {@code fe_port_plate} 元素对应；能力只在这一面暴露（见
     * {@code ModBlockCapabilities}）。
     * <p>🔴 与 {@link #hasShaftTowards} 共用 {@link StationPorts} 这一个真值点。
     */
    public Direction feFace(BlockState state) {
        return StationPorts.feFace(kind(state), state.getValue(FACING));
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

    // ── 端口提示粒子（客户端）──────────────────────────────────────────────

    /** 粒子只在离玩家这么近时才生成（格）：远处不刷噪音、不耗客户端。 */
    private static final double PARTICLE_RANGE = 8.0D;

    /**
     * <b>动力端口的世界提示粒子</b>（客户端，每 tick 调）。
     *
     * <ul>
     *   <li><b>FE 站</b>：在 {@link StationPorts#feFace} 那一面的中心生成少量
     *       {@link ParticleTypes#ELECTRIC_SPARK}；加工中更密（约 4 刻一次 vs 待机 10 刻一次）。</li>
     *   <li><b>应力站</b>：在 {@link StationPorts#shaftFace} 那一面生成少量
     *       {@link ParticleTypes#CRIT}；<b>只在有转速或正在加工时</b>生成
     *       —— 机器不转还冒火花会误导玩家。</li>
     * </ul>
     * 所有粒子都先过 {@link #PARTICLE_RANGE} 的玩家距离闸门，避免远处一堆快照。
     * <p>提示只做「哪一面有端口」，不替代模型 / tooltip；所以这里宁可稀一点。
     */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (!level.isClientSide) {
            return;
        }
        Direction facing = state.getValue(FACING);
        // HYBRID 两个面同时提示：背面 FE 火花 + 轴侧转动火花；
        // 单动力站只有一个面非 null（见 StationPorts）。
        // 🔴 2026-11-22 第二次定案：两台竖炉控制器上两个面都成了 null（两路在基座），
        //    但炉体环境粒子 / 低频声仍要发 ⇒ 结构站不能因为「控制器无端口」提前返回。
        Direction feFace = StationPorts.feFace(kind(state), facing);
        Direction shaftFace = StationPorts.shaftFace(kind(state), facing);
        boolean furnace = kind(state).requiresStructure();
        if (feFace == null && shaftFace == null && !furnace) {
            return;
        }
        // 只有玩家在附近才生成（animateTick 本身只在客户端，但视野可能很远）。
        if (level.getNearestPlayer(pos.getX() + 0.5D, pos.getY() + 0.5D,
                pos.getZ() + 0.5D, PARTICLE_RANGE, false) == null) {
            return;
        }

        ProcessStationBlockEntity be = level.getBlockEntity(pos)
                instanceof ProcessStationBlockEntity station ? station : null;
        // 两台炉：区域炉横管熔区 / 直拉炉坩埚与籽晶杆的少量环境反馈（F11c-2）。
        if (kind(state).requiresStructure()) {
            furnaceAmbientTick(level, pos, random, be, facing);
        }
        boolean running = be != null && be.isRunning();
        // 2026-12-31：统一为应力口径后，“在转”的最低事实门槛 = MIN_SPIN_RPM（1 RPM），不再看 32 RPM。
        boolean spinning = be != null
                && Math.abs(be.kineticSpeed()) >= StationBalance.MIN_SPIN_RPM;
        // 轴面没有转速也不在加工 ⇒ 轴侧不冒；FE 面仍按待机频率提示端子位置。
        if (shaftFace != null && !running && !spinning) {
            shaftFace = null;
        }
        if (feFace == null && shaftFace == null) {
            return;
        }

        // 待机约 10 刻一次；加工中约 4 刻一次。
        int period = running ? 4 : 10;
        if (random.nextInt(period) != 0) {
            return;
        }

        if (feFace != null) {
            double x = pos.getX() + 0.5D + feFace.getStepX() * 0.53D;
            double y = pos.getY() + 0.5D + feFace.getStepY() * 0.53D;
            double z = pos.getZ() + 0.5D + feFace.getStepZ() * 0.53D;
            level.addParticle(ParticleTypes.ELECTRIC_SPARK, x, y, z,
                    (random.nextDouble() - 0.5D) * 0.02D,
                    (random.nextDouble() - 0.5D) * 0.02D,
                    (random.nextDouble() - 0.5D) * 0.02D);
        }
        if (shaftFace != null) {
            double x = pos.getX() + 0.5D + shaftFace.getStepX() * 0.53D;
            double y = pos.getY() + 0.5D + shaftFace.getStepY() * 0.53D;
            double z = pos.getZ() + 0.5D + shaftFace.getStepZ() * 0.53D;
            level.addParticle(ParticleTypes.CRIT, x, y, z,
                    shaftFace.getStepX() * 0.01D,
                    shaftFace.getStepY() * 0.01D + 0.01D,
                    shaftFace.getStepZ() * 0.01D);
        }
    }

    /**
     * <b>两台竖炉的环境粒子 / 低频声音</b>（F11c-2；只客户端）。
     *
     * <p>落点全部由 {@link MachineSpec} 的格子按 {@code FACING} 算，不写死世界坐标：
     * <ul>
     *   <li>区域炉（新一系 v5 横躺隧道 8×3×3）：熔区环沿 {@code (x=2..6, y=2, z=1)}
     *       的横管冒 FLAME；过热补 SMOKE，管下一层 {@code y=1} 两侧 {@code z=0/2} 的
     *       电源包板墙 / 前护板偶尔 ELECTRIC_SPARK，横管远端 {@code (coreX+2)} 偶尔 SMOKE；</li>
     *   <li>直拉炉（新一系 v5 竖塔 5×6×4）：坩埚炉膛 {@code (2,1,3)} 的 END_ROD / FLAME，
     *       籽晶杆顶的 ELECTRIC_SPARK；偏离绿区时更多 SMOKE。</li>
     * </ul>
     * 粒子每 10 tick 一次（{@code nextInt(10)==0}），声音约 60 tick 一次；
     * 距离闸门沿用 {@link #animateTick} 的 8 格。只做观感，不改任何加工状态。
     */
    private void furnaceAmbientTick(Level level, BlockPos pos, RandomSource random,
                                    ProcessStationBlockEntity be, Direction facing) {
        if (be == null || !be.isStructureFormed()) {
            return;
        }
        BlockState state = be.getBlockState();
        MachineSpec spec = be.spec();
        if (spec == null) {
            return;
        }
        int machineFacing = PoolGeometry.facingIndexFrom2D(facing.get2DDataValue());
        boolean running = be.isRunning();
        boolean inBand = FurnaceControl.inRpmBand(be.kineticSpeed());

        // 无 CORE 角色：工艺中心格由功能件承担（新一系 v5：zone_refiner = (4,2,1)
        // 熔区环 v5s_zone_ring、crystal_puller = (2,1,3) 坩埚炉膛 v5s_crucible_hearth；
        // 旧布局仍取 CORE 格）—— 见 MachineSpec#processCenterCell。
        // 兜底仍是 v5 区域炉中心 (4,2,1)。
        int coreCell = spec.processCenterCell();
        int coreX = coreCell < 0 ? 4 : spec.cellX(coreCell);
        int coreY = coreCell < 0 ? 2 : spec.cellY(coreCell);
        int coreZ = coreCell < 0 ? 1 : spec.cellZ(coreCell);
        int[] bottom = spec.worldOffset(coreCell < 0 ? spec.cellIndex(coreX, coreY, coreZ)
                : coreCell, machineFacing);
        double cx = pos.getX() + bottom[0] + 0.5D;
        double cz = pos.getZ() + bottom[2] + 0.5D;
        double baseY = pos.getY() + bottom[1];

        if (kind(state) == StationKind.ZONE_REFINER) {
            // 新一系 v5 布局：熔区环沿 y / z = 核心所在层（横管 y=2,z=1）、
            // x = coreX±2 的隧道走。
            int nearCell = spec.cellIndex(Math.max(0, coreX - 2), coreY, coreZ);
            int farCell = spec.cellIndex(Math.min(spec.sizeX() - 1, coreX + 2), coreY, coreZ);
            int[] near = spec.worldOffset(nearCell, machineFacing);
            int[] far = spec.worldOffset(farCell, machineFacing);
            float ringPos = Mth.clamp(be.getRingPos(), 0.0F, 1.0F);
            double tubeY = pos.getY() + near[1] + 0.5D;   // y = 1.5
            double tubeX = pos.getX() + near[0] + 0.5D
                    + (far[0] - near[0]) * (double) ringPos;
            double tubeZ = pos.getZ() + near[2] + 0.5D
                    + (far[2] - near[2]) * (double) ringPos;

            if (running && random.nextInt(10) == 0) {
                // 火焰贴着横管上方的熔区环冒，不再沿竖直中央柱插值。
                level.addParticle(ParticleTypes.FLAME,
                        tubeX + (random.nextDouble() - 0.5D) * 0.30D,
                        tubeY + (random.nextDouble() - 0.5D) * 0.30D,
                        tubeZ + (random.nextDouble() - 0.5D) * 0.30D,
                        0.0D, 0.012D, 0.0D);
                if (!inBand && random.nextBoolean()) {
                    level.addParticle(ParticleTypes.SMOKE,
                            tubeX, tubeY + 0.55D, tubeZ,
                            0.0D, 0.015D, 0.0D);
                }
            }
            if (running && random.nextInt(20) == 0) {
                // 新一系 v5：横管两侧 z=0/2 的包板/电源墙在管下一层（y=1），
                // 取环当前位置对应的那一段 H。
                int side = random.nextBoolean() ? 0 : 2;
                int coilX = Math.max(0, Math.min(spec.sizeX() - 1,
                        coreX - 2 + (int) (ringPos * 4.0F)));
                int coilY = Math.max(0, Math.min(spec.sizeY() - 1, coreY - 1));
                int[] coil = spec.worldOffset(spec.cellIndex(coilX, coilY, side),
                        machineFacing);
                level.addParticle(ParticleTypes.ELECTRIC_SPARK,
                        pos.getX() + coil[0] + 0.5D, pos.getY() + coil[1] + 0.75D,
                        pos.getZ() + coil[2] + 0.5D,
                        (random.nextDouble() - 0.5D) * 0.02D, 0.01D,
                        (random.nextDouble() - 0.5D) * 0.02D);
            }
            if (running && random.nextInt(40) == 0) {
                // 新一系 v5 无外挂烟囱：横管远端（coreX+2，随包围盒夹紧）冒烟。
                int[] vent = spec.worldOffset(spec.cellIndex(
                        Math.min(spec.sizeX() - 1, coreX + 2),
                        Math.min(spec.sizeY() - 1, coreY + 1), coreZ), machineFacing);
                level.addParticle(ParticleTypes.SMOKE,
                        pos.getX() + vent[0] + 0.5D, pos.getY() + vent[1] + 1.0D,
                        pos.getZ() + vent[2] + 0.5D, 0.0D, 0.01D, 0.0D);
            }
        } else if (kind(state) == StationKind.CRYSTAL_PULLER) {
            if (running && random.nextInt(10) == 0) {
                level.addParticle(ParticleTypes.END_ROD, cx, baseY + 0.75D, cz,
                        (random.nextDouble() - 0.5D) * 0.02D, 0.02D,
                        (random.nextDouble() - 0.5D) * 0.02D);
                if (random.nextBoolean()) {
                    level.addParticle(ParticleTypes.FLAME,
                            cx + (random.nextDouble() - 0.5D) * 0.25D, baseY + 0.55D,
                            cz + (random.nextDouble() - 0.5D) * 0.25D,
                            0.0D, 0.01D, 0.0D);
                }
            }
            if (running && random.nextInt(12) == 0) {
                // 籽晶杆高度 = crystalLength / 100 * 3（提拉腔 y=3..5），不写死。
                double rodTopY = baseY + 0.6D
                        + be.getCrystalLength() / (double) StationBalance.CRYSTAL_TARGET_LENGTH
                        * 3.0D;
                level.addParticle(ParticleTypes.ELECTRIC_SPARK,
                        cx, rodTopY, cz,
                        (random.nextDouble() - 0.5D) * 0.02D, 0.005D,
                        (random.nextDouble() - 0.5D) * 0.02D);
            }
            if (running && !inBand && random.nextInt(10) == 0) {
                level.addParticle(ParticleTypes.SMOKE, cx, baseY + 1.1D, cz,
                        0.0D, 0.01D, 0.0D);
            }
        }

        // 低频炉声：约 60 tick 一次，音量 0.2~0.3；本机播放，不走网络包。
        if (running && random.nextInt(60) == 0) {
            if (kind(state) == StationKind.ZONE_REFINER) {
                // 声音跟着横管中段走，不再从竖直中央柱发。
                int[] mid = spec.worldOffset(coreCell, machineFacing);
                level.playLocalSound(pos.getX() + mid[0] + 0.5D,
                        pos.getY() + mid[1] + 0.5D, pos.getZ() + mid[2] + 0.5D,
                        SoundEvents.FURNACE_FIRE_CRACKLE, SoundSource.BLOCKS,
                        0.22F, 0.80F + random.nextFloat() * 0.25F, false);
            } else {
                level.playLocalSound(cx, baseY + 1.4D, cz,
                        SoundEvents.BLAZE_BURN, SoundSource.BLOCKS,
                        0.22F, 0.70F + random.nextFloat() * 0.30F, false);
            }
        }
    }

    // ── 结构检测触发点（只对两台竖炉生效）────────────────────────────────────

    /**
     * 控制器放下 ⇒ 排一次结构核对（放下那一刻整台当然还没齐，但行为统一）。
     * <p>其它 17 站：{@link StationKind#requiresStructure()} 为假，什么都不做。
     */
    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        scheduleStructureValidation(level, pos);
    }

    /**
     * 紧贴控制器的格变了 ⇒ 排一次结构核对。
     * <p>离控制器远的格子由 {@link StructurePartBlock} 的放/拆通知兜住。
     */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos fromPos, boolean movedByPiston) {
        super.neighborChanged(state, level, pos, neighborBlock, fromPos, movedByPiston);
        scheduleStructureValidation(level, pos);
    }

    /**
     * @return 本工位是否需要结构检测。
     * <p>2026-11-26 全机实装后 19 个工位都有 {@code MachineSpec}；两台竖炉仍由
     * {@link StationKind#requiresStructure()} 标记（旧布局分支），其余 17 站用
     * {@link com.rog.unit_operations.multiblock.MachineSpecs#byId(String)} 判定。
     */
    private boolean requiresStructure(BlockState state) {
        StationKind kind = kind(state);
        return kind != null && (kind.requiresStructure()
                || com.rog.unit_operations.multiblock.MachineSpecs.byId(
                        kind.blockId()) != null);
    }

    private void scheduleStructureValidation(Level level, BlockPos pos) {
        if (level.isClientSide || !requiresStructure(level.getBlockState(pos))) {
            return;
        }
        if (level.getBlockEntity(pos) instanceof ProcessStationBlockEntity be) {
            be.scheduleStructureValidation();
        }
    }

    /**
     * 控制器被拆 ⇒ 把输入 / 输出格吐到世界里（两台竖炉；其它 17 站行为不变）。
     */
    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                         boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && requiresStructure(state)
                && level.getBlockEntity(pos) instanceof ProcessStationBlockEntity be) {
            be.dropContents();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── 手动交互：右键塞料 / 空手取产物 ─────────────────────────────────────

    /**
     * <b>右键塞一件料进输入格</b>（传送带 / 漏斗之外的兜底交互）。
     *
     * <p>两台竖炉的机身手势（斧切端 / 铲清渣 / 坩埚换新 / 生长中补料）全部在
     * {@code insertOne} <b>之前</b>拦截 —— 工具与坩埚绝不能进输入格。
     * 其余 17 站行为不变：只塞 1 件。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        // 🔴 扳手：只在「结构站」上生效（未成型报缺 / 已成型拆解），且必须在
        //    「右键塞料」之前拦下，别把扳手塞进输入格（设计稿 §4.5 / §8.6）。
        //    返回 SKIP_DEFAULT_BLOCK_INTERACTION，放行走 Create 扳手余下的链路。
        if (requiresStructure(state) && stack.getItem() instanceof WrenchItem) {
            if (!level.isClientSide) {
                ProcessStationBlockEntity be = getBlockEntity(level, pos);
                if (be != null) {
                    be.onWrenched(player);
                }
            }
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }

        ProcessStationBlockEntity be = getBlockEntity(level, pos);

        // 🔴 两台竖炉的机身手势（施工图 §2.3 / §3.3）—— 必须先于 insertOne。
        if (kind(state).requiresStructure()) {
            if (kind(state) == StationKind.ZONE_REFINER) {
                // 斧：zoneReady 时切端；未就绪也吞掉手势，绝不把斧塞进输入格。
                if (stack.is(ItemTags.AXES)) {
                    if (!level.isClientSide && be != null) {
                        be.cutZoneRod(player, hand, stack);
                    }
                    return ItemInteractionResult.SUCCESS;
                }
                // 铲：清渣（维护归 0）。
                if (stack.is(ItemTags.SHOVELS)) {
                    if (!level.isClientSide && be != null) {
                        be.cleanFurnace(player, hand, stack);
                    }
                    return ItemInteractionResult.SUCCESS;
                }
            } else if (kind(state) == StationKind.CRYSTAL_PULLER) {
                // 高纯硅：生长中直接补 4 格熔体；未生长则落回输入格。
                if (stack.is(ModFabItems.PURIFIED_SILICON_INGOT.get())
                        && be != null && be.isCrystalGrowing()) {
                    if (!level.isClientSide) {
                        be.addMeltFromHand(player, hand, stack);
                    }
                    return ItemInteractionResult.SUCCESS;
                }
            }
        }

        if (stack.isEmpty()) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide) {
            return ItemInteractionResult.SUCCESS;
        }
        if (be == null) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        // 🔴 直写工位：手里是芯片 ⇒ 进芯片插槽（不是进料格）。
        if (be.stationKind() == StationKind.EBEAM && ModLithoItems.isChip(stack)) {
            if (!be.insertChip(stack)) {
                return ItemInteractionResult.FAIL;
            }
            if (!player.getAbilities().instabuild) {
                stack.shrink(1);
            }
            return ItemInteractionResult.SUCCESS;
        }
        if (!be.insertOne(stack)) {
            return ItemInteractionResult.FAIL;
        }
        // 真正塞进去才扣手里那一件；创造模式不扣（与工程既有的电极交互同口径）。
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        return ItemInteractionResult.SUCCESS;
    }

    /**
     * <b>空手右键</b>：普通空手 = 开 GUI；潜行空手 = 取回芯片（其它站）/ 快速收获（两台竖炉）。
     *
     * <p>🔴 产物不再从「空手右键」直接搬走 —— 那样与「开 GUI」抢同一个手势。
     * 取出路径有两条，都有明确落点：
     * <ul>
     *   <li>GUI 里的「取出全部产物」按钮（{@code ProcessStationMenu.BUTTON_TAKE_OUTPUT}）；</li>
     *   <li>漏斗 / 机械臂从输出格抽（能力已注册）。</li>
     * </ul>
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        ProcessStationBlockEntity be = getBlockEntity(level, pos);
        if (be == null) {
            return InteractionResult.PASS;
        }
        if (player.isShiftKeyDown()) {
            // 🔴 两台竖炉：潜行空手 = 快速收获 / 取输出（施工图 §2.3 / §3.3）。
            if (kind(state).requiresStructure()) {
                boolean moved;
                if (kind(state) == StationKind.CRYSTAL_PULLER && be.isBouleReady()) {
                    moved = be.harvestCrystalToPlayer(player);
                } else {
                    moved = be.extractOutputsTo(player);
                }
                return moved ? InteractionResult.SUCCESS : InteractionResult.PASS;
            }
            // 其它站保持现状：潜行空手 = 取回芯片（直写站）。
            return be.extractChipTo(player) ? InteractionResult.SUCCESS : InteractionResult.PASS;
        }
        // 普通空手 = 开通用工位界面。
        if (player instanceof ServerPlayer serverPlayer) {
            ModMenus.openProcessStation(serverPlayer, be);
        }
        return InteractionResult.SUCCESS;
    }

    // ── IBE ────────────────────────────────────────────────────────────────

    @Override
    public Class<ProcessStationBlockEntity> getBlockEntityClass() {
        return ProcessStationBlockEntity.class;
    }

    @Override
    public BlockEntityType<? extends ProcessStationBlockEntity> getBlockEntityType() {
        return ModProcessStations.BE.get();
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ProcessStationBlockEntity(pos, state);
    }
}
