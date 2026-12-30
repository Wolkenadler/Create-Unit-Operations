/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.LithographyControllerBlockEntity;

import com.simibubi.create.api.equipment.goggles.IProxyHoveringInformation;

import net.minecraft.core.BlockPos;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>四向对称的「静态结构件」方块</b> —— 本轮的 9 件对称光刻机结构件
 * （{@code casing / plinth / frame_post / frame_beam / wafer_stage / lens_barrel /
 * reticle_stage / source_chamber / vent_panel}）与<b>气体收集室</b>（{@code gas_chamber}）
 * 共用这一个薄壳。
 *
 * <h2>🔴 一片「薄壳」薄在哪</h2>
 * <ul>
 *   <li><b>没有方块实体</b> —— 只多两件事：① 被放/拆时<b>通知附近的光刻机控制器</b>
 *       重识别一次（见 {@link #onPlace} / {@link #onRemove}）；② 实现方块层的
 *       {@link IProxyHoveringInformation}，把护目镜读数<b>代理到控制器那一格</b>
 *       （见 {@link #getInformationSource}）。两件都不存任何状态、都不 tick；</li>
 *   <li><b>没有属性</b> —— 四向对称的模型转 90° 与自己全等，做四向 blockstate 是
 *       {@code Overlapping definition} 的温床，遂<b>一个属性都不加</b>
 *       （blockstate 就一个 {@code ""} 变体，见 {@code 工具/gen_structure_assets.py}）；</li>
 *   <li><b>碰撞/选中盒</b> 从纯类 {@link StructureShapes} 搬来，逐方块贴合模型，
 *       而不是整格 —— 见 {@link #getShape}。</li>
 * </ul>
 *
 * <h2>🔴 为什么朝向件用<b>子类</b>而不是一个 {@code boolean directional} 字段</h2>
 * {@link Block#createBlockStateDefinition} 是在 {@code super(properties)} 里被调的
 * —— 那一刻子类字段还没赋值 ⇒ 用字段判断「要不要加 {@code FACING}」会恒读到初始值
 * {@code false}（症状：朝向件的 {@code setValue(FACING, ...)} 在放下时抛
 * {@code IllegalArgumentException}，且 blockstate 全解析失败）。
 * 所以朝向单独落在子类 {@link DirectionalStructurePartBlock} 上（它的
 * {@code createBlockStateDefinition} 是常量行为，不读字段）。
 *
 * @see StructureShapes 形状的唯一权威
 * @see DirectionalStructurePartBlock 有正面的那 3 件
 */
public class StructurePartBlock extends Block implements IProxyHoveringInformation {

    /** 这个方块在 {@link StructureShapes} 里的下标（由构造参数决定，之后不变）。 */
    protected final int shapeIndex;

    /**
     * @param properties 方块属性（在 {@code ModStructureBlocks#partProperties()} 里给定：
     *                   金属色、石级硬度、需镐、金属声、{@code noOcclusion()}、
     *                   {@code PushReaction.BLOCK}、非红石导体）
     * @param shapeId    {@link StructureShapes} 里的注册 id（拼错会立刻抛，不静默）
     */
    public StructurePartBlock(Properties properties, String shapeId) {
        super(properties);
        this.shapeIndex = StructureShapes.indexOf(shapeId);
    }

    /**
     * <b>这一格该按哪个朝向取盒</b> —— 对称件恒 {@link StructureShapes#NORTH}
     * （四个朝向的盒组对它全等，转不转一样）。朝向件在子类里重写成读 {@code FACING}。
     */
    protected int facingOf(BlockState state) {
        return StructureShapes.NORTH;
    }

    // ── 碰撞 / 选中形状：贴合模型轮廓（唯一真相源 = StructureShapes）────────────

    /**
     * <b>选中框</b> —— 这一格的盒组（{@link StructureShapes#boxesPx}）。
     * <p>🔴 一个方块的「能不能被点到」全看它：形状为空 ⇒ 玩家点不到 ⇒ 放错了也拆不掉。
     * 纯类 {@code StructureShapes} 保证每块至少 1 个正体积盒。
     */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return shapeAt(state);
    }

    /**
     * <b>碰撞形状</b> —— 与 {@link #getShape} 同盒。
     * <p>逐方块贴合模型：{@code frame_post} 的十字镂空、{@code source_chamber} 的开敞笼、
     * {@code wafer_stage} 的上半空腔都<b>不再</b>拿整格去挡，玩家不会撞在模型里是空气的地方。
     */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return shapeAt(state);
    }

    /**
     * （方块 × 朝向）→ 预先并好的 {@link VoxelShape}
     * （懒加载；盒组不变，逐帧重并 ≤ {@link StructureShapes#MAX_BOXES} 个盒是白白的开销）。
     * <p>下标 = {@code shapeIndex * FACING_COUNT + facing}。
     * <p>🔸 对称件永远只用下标 {@code NORTH} 那一格，其余三格是留给朝向件的。
     */
    private static final VoxelShape[][] SHAPES =
            new VoxelShape[StructureShapes.size()][StructureShapes.FACING_COUNT];

    /** 取本格形状：下标来自构造期，朝向来自 {@link #facingOf}。 */
    protected final VoxelShape shapeAt(BlockState state) {
        int facing = facingOf(state);
        VoxelShape cached = SHAPES[shapeIndex][facing];
        if (cached == null) {
            cached = unionShape(StructureShapes.boxesPx(shapeIndex, facing));
            SHAPES[shapeIndex][facing] = cached;
        }
        return cached;
    }

    // ── 结构检测的「通知」：结构件被放/拆 ⇒ 附近的光刻机 / 竖炉控制器排一次识别 ──────
    //   🔴 为什么需要它：控制器的 neighborChanged 只覆盖「紧贴控制器」的格，
    //      而 60 格里绝大多数格离控制器 1~2 格远 —— 在那里放/拆一格，控制器收不到
    //      邻居变化。遂由结构件自己在被放/拆时，扫一个【恰好覆盖任一格到控制器最大
    //      距离】的小范围，找到控制器就叫它排一次验证。
    //   🔴 那个小范围扫描【只为通知】——找到就通知，不判归属、不推导 master。
    //      两台机器挨着时，改动可能同时通知到两台控制器，但各自按【自己算出的
    //      已知相对坐标】核对，错的自然核不过 ⇒ 不误伤（与 MachineMultiblock 忌惮的
    //      "扫一片包围盒去找 master" 不是一回事）。
    //   🔸 2026-11-21 F11：竖直炉控制器在 authored (0,1,0)，结构件最高 y=5 ⇒
    //      最大 dy=4、dx/dz 仍 ≤2 ⇒ 通知盒扩成 5×9×5（225 次 getBlockEntity/次放置）。
    //   ⚠️ 只为通知，不做重活：scheduleValidation() / scheduleStructureValidation()
    //      都只置一个 boolean，逐个 tick 合并。

    /** 通知半径（X/Z 各向外 N 格）—— 覆盖「任一结构格 → 控制器」的最大水平距离 2。 */
    private static final int NOTIFY_RADIUS_XZ = 2;

    /** 通知半径（Y 各向外 N 格）—— 竖炉控制器在 y=1、结构件最高 y=5 ⇒ 最大 4。 */
    private static final int NOTIFY_RADIUS_Y = 4;

    /** 结构件被放下 ⇒ 让附近的控制器重识别一次。 */
    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        notifyControllers(level, pos);
    }

    /** 结构件被移除 ⇒ 让附近的控制器重识别一次（拆一格 ⇒ 退回未成型）。 */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())) {
            notifyControllers(level, pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /** 把 {@code pos} 周围通知盒里的光刻机 / 竖炉控制器各排一次识别（服务端）。 */
    private static void notifyControllers(Level level, BlockPos pos) {
        if (level.isClientSide) {
            return;
        }
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int dx = -NOTIFY_RADIUS_XZ; dx <= NOTIFY_RADIUS_XZ; dx++) {
            for (int dy = -NOTIFY_RADIUS_Y; dy <= NOTIFY_RADIUS_Y; dy++) {
                for (int dz = -NOTIFY_RADIUS_XZ; dz <= NOTIFY_RADIUS_XZ; dz++) {
                    cursor.set(pos.getX() + dx, pos.getY() + dy, pos.getZ() + dz);
                    if (level.getBlockEntity(cursor) instanceof LithographyControllerBlockEntity controller) {
                        controller.scheduleValidation();
                    } else if (level.getBlockEntity(cursor) instanceof ProcessStationBlockEntity station
                            && station.requiresStructure()) {
                        // 只对两台竖炉通知；其它 17 站的结构门恒放行，不需要重识别。
                        station.scheduleStructureValidation();
                    }
                }
            }
        }
    }

    // ── 护目镜：把读数「代理」到控制器那一格（方块层钩子，不新增 BE）───────────
    //   🔴 为什么是这一条路：Create 的护目镜只认「被悬停坐标处的 BE」
    //      （GoggleOverlayRenderer.proxiedOverlayPosition → getBlockEntity → instanceof
    //      IHaveGoggleInformation，javap 已核），结构件本身没有能报数的 BE
    //      （🔸 2026-10-04：fe_port 有了一个「存在性 BE」，但它【不】实现
    //       IHaveGoggleInformation ⇒ 读数仍靠代理到控制器）
    //      ⇒ 其余 11 件是哑的。Create 自己给了方块层的第二条路：
    //      IProxyHoveringInformation（先例 = WaterWheelStructuralBlock 把结构件代理到
    //      水车主机）⇒ 悬停任意一格结构件 = 显示整台机器的读数。
    //   🔴 代价 = 0 个 BE / 0 个 ticker / 0 次 per-tick 计算：
    //      反查走的是**结构性推导**（纯类 LithographyLayout 预缓存的候选偏移表，
    //      不含任何世界扫描），只在本格被准星指着时每帧探 ≤52 次 getBlockState
    //      —— 不是每 tick，也不在任何其它时机。TTL 缓存因此不必要。

    /**
     * <b>护目镜代理源</b> —— 返回<b>控制器那一格</b>的坐标，让 Create 去取那格的 BE 读数；
     * 找不到（这不是成型/未成型机器的一格）则返回自己的坐标 ⇒ 本格就没有读数
     * （**不报**比**乱报**好，见下）。
     *
     * <p>判定 = 纯几何反查 + 一次朝向校验：候选来自
     * {@link LithographyLayout#controllerOffsetCandidates}（只取「本件会出现的格」算出的偏移），
     * 逐个加到自己坐标上，看那一格是不是**朝向恰好相符**的
     * {@link LithographyControllerBlock}。相符 ⇒ 由 {@code worldOffset} 铺满 60 格这一点，
     * 本格**必然**是那台机器的对应格 ⇒ 不存在「贴着已成型机器的散件被误报成那台机器的件」。
     */
    @Override
    public BlockPos getInformationSource(Level level, BlockPos pos, BlockState state) {
        BlockPos controller = findOwningController(level, pos);
        return controller != null ? controller : pos;
    }

    /** 反查本格所属的控制器（找不到 ⇒ {@code null}）。先光刻机，再两台竖炉。 */
    private BlockPos findOwningController(Level level, BlockPos pos) {
        if (level == null) {
            return null;
        }
        BlockPos lithography = findLithographyController(level, pos);
        if (lithography != null) {
            return lithography;
        }
        BlockPos zone = findFurnaceController(level, pos, ZoneRefinerLayout.SPEC);
        if (zone != null) {
            return zone;
        }
        return findFurnaceController(level, pos, CrystalPullerLayout.SPEC);
    }

    // ── 结构件交互路由（两台竖炉；施工图 §4.3）──────────────────────────────
    //   🔴 只有「本格确实属于一台竖炉控制器」时才转发；光刻机结构件、散件、
    //      以及不属于本机的格子一律 PASS，绝不抢默认交互。

    /**
     * <b>手持物品右键结构件</b>：区域炉 {@code heating_coil} 铲清渣 / 斧切端；
     * 直拉炉 {@code crucible} 补料 / 换坩埚。服务端执行。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hitResult) {
        ProcessStationBlockEntity be = furnaceControllerAt(level, pos);
        if (be == null) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide) {
            return ItemInteractionResult.SUCCESS;
        }
        boolean handled = be.onStructurePartUsed(
                StructureShapes.IDS[this.shapeIndex], pos, stack, player, hand);
        return handled
                ? ItemInteractionResult.SUCCESS
                : ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
    }

    /**
     * <b>空手右键结构件</b>：直拉炉 {@code pull_chamber} 收获（其余件 PASS）。
     * 服务端执行。
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hitResult) {
        ProcessStationBlockEntity be = furnaceControllerAt(level, pos);
        if (be == null) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        boolean handled = be.onStructurePartUsed(StructureShapes.IDS[this.shapeIndex], pos,
                ItemStack.EMPTY, player, InteractionHand.MAIN_HAND);
        return handled ? InteractionResult.SUCCESS : InteractionResult.PASS;
    }

    /** @return 本格所属的竖炉控制器 BE；不属于竖炉 / 光刻机 / 散件 ⇒ {@code null} */
    private ProcessStationBlockEntity furnaceControllerAt(Level level, BlockPos pos) {
        BlockPos controller = findOwningController(level, pos);
        if (controller == null) {
            return null;
        }
        if (level.getBlockEntity(controller) instanceof ProcessStationBlockEntity be
                && be.isFurnaceStation()) {
            return be;
        }
        return null;
    }

    /** 光刻机候选：本件的短 id 会落在的每一格 × 4 个整机朝向（缓存表，只读）。 */
    private BlockPos findLithographyController(Level level, BlockPos pos) {
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int[] c : LithographyLayout.controllerOffsetCandidates(StructureShapes.IDS[shapeIndex])) {
            cursor.set(pos.getX() + c[0], pos.getY() + c[1], pos.getZ() + c[2]);
            if (isControllerFacing(level.getBlockState(cursor), c[3])) {
                return cursor.immutable();
            }
        }
        return null;
    }

    /**
     * 竖炉候选：控制器 = 结构件 + 偏移；命中时校验那一格是
     * <b>对应工位</b> 的 {@link ProcessStationBlock} 且朝向恰好等于候选朝向。
     * <p>🔴 朝向与工位两重校验都不可省：两台反向贴着的机器 / 两台不同的炉
     * 会共享同一组偏移，不校验就会认错。
     */
    private BlockPos findFurnaceController(Level level, BlockPos pos,
                                           VerticalFurnaceLayout.Spec spec) {
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        String partId = StructureShapes.IDS[shapeIndex];
        for (int[] c : VerticalFurnaceLayout.controllerOffsetCandidates(spec, partId)) {
            cursor.set(pos.getX() + c[0], pos.getY() + c[1], pos.getZ() + c[2]);
            if (isFurnaceControllerFor(level.getBlockState(cursor), spec, c[3])) {
                return cursor.immutable();
            }
        }
        return null;
    }

    /** 那一格是不是<b>朝向为 {@code machineFacing}</b> 的、属于 {@code spec} 那台炉的控制器。 */
    private static boolean isFurnaceControllerFor(BlockState state,
                                                  VerticalFurnaceLayout.Spec spec,
                                                  int machineFacing) {
        if (!(state.getBlock() instanceof ProcessStationBlock station)) {
            return false;
        }
        if (VerticalFurnaceLayout.forStation(station.kind()) != spec) {
            return false;
        }
        if (!state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
            return false;
        }
        return PoolGeometry.facingIndexFrom2D(
                state.getValue(BlockStateProperties.HORIZONTAL_FACING).get2DDataValue()) == machineFacing;
    }

    /**
     * 那一格是不是<b>朝向为 {@code machineFacing}</b> 的光刻机控制器。
     * <p>🔴 朝向校验不是可选项：候选偏移是按某个整机朝向算出来的，不校验朝向就可能
     * 命中相邻机器的控制器（两台机器反向贴在一起时同一组偏移会指向不同机器）。
     */
    private static boolean isControllerFacing(BlockState state, int machineFacing) {
        if (!(state.getBlock() instanceof LithographyControllerBlock)) {
            return false;
        }
        if (!state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
            return false;
        }
        return PoolGeometry.facingIndexFrom2D(
                state.getValue(BlockStateProperties.HORIZONTAL_FACING).get2DDataValue()) == machineFacing;
    }

    /** 把一组像素盒并成一个 {@link VoxelShape}（{@code Block.box} 的入参正是像素）。 */
    private static VoxelShape unionShape(double[][] boxes) {
        VoxelShape shape = Shapes.empty();
        for (double[] b : boxes) {
            shape = Shapes.or(shape, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));
        }
        return shape;
    }
}
