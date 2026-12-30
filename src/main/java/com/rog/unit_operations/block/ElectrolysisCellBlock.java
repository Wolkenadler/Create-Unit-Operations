/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;
import com.rog.unit_operations.bootstrap.ModPoolBlockEntities;
import com.rog.unit_operations.menu.ModMenus;

import com.simibubi.create.content.equipment.wrench.IWrenchable;
import com.simibubi.create.content.processing.basin.BasinBlock;
import com.simibubi.create.content.processing.basin.BasinBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>电解池</b> —— 工作盆子类 + <b>电极插座（方案 ②）</b> + <b>水平 4 向</b>。
 *
 * <h2>方案 ② 是什么</h2>
 * 池子上方有两处可见的电极位（阳 / 阴），<b>瞄着哪一处右键就插进哪一处</b>；
 * 空手右键那一处则把插着的东西还给你。瞄偏了落到池体 ⇒ 走工作盆继承来的正常放料行为。
 *
 * <h2>🔴 关键事实：模型上的电极硬件在方块格之外（y &gt; 1.0）</h2>
 * S1 模型（{@code 预览/池子3d}）里，电极硬件是
 * <b>绝缘子 + 母排 + 端子</b>，从 y=16px 一直长到 y≈19.8px，<b>全在 1 格立方体之上</b>。
 * 原版射线只测「方块自己的 shape」，默认 shape 覆盖不到那一段 ⇒
 * 光靠模型是<b>瞄不到</b>的、右键永远落到盆体上。
 * <p>⇒ 这里把两处电极位的包围盒<b>并进 {@link #getShape}</b>（轮廓/选块形状）：
 * 射线于是能在电极的位置上命中<b>这个方块</b>，而
 * {@code getCollisionShape} <b>不并</b>（碰撞仍是盆身，玩家不会撞到半空的梁）。
 *
 * <h2>🔴 哪边是阳极、哪边是阴极（随朝向转）</h2>
 * authored（{@code facing=north}）模型里，<b>西</b>排（判定带 x 0..4）是<b>阳极</b>、
 * <b>东</b>排（x 12..16）是<b>阴极</b>；方块一转，两处跟着转
 * （带子口径见 {@link PoolGeometry}：包住模型硬件 0.05..1.95 / 14.05..15.95）。
 * <p>🔴 <b>命中盒 / 渲染位置 / 阳极判定三处全部从 {@link PoolGeometry} 推导</b>
 * （同一份 authored 局部坐标 + 同一个朝向旋转变换），不再有任何一处写死绝对坐标。
 * 这是「玩家瞄着看得见的柱子点，命中的就是那根」的唯一保证。
 *
 * @see PoolGeometry 三处几何的唯一真相（纯类，可离线验）
 */
public class ElectrolysisCellBlock extends BasinBlock {

    /** 阳极侧（authored 西）。 */
    public static final int SIDE_NONE = PoolGeometry.SIDE_NONE;
    /** 阳极侧（authored 西）。 */
    public static final int SIDE_ANODE = PoolGeometry.SIDE_ANODE;
    /** 阴极侧（authored 东）。 */
    public static final int SIDE_CATHODE = PoolGeometry.SIDE_CATHODE;

    public ElectrolysisCellBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    @Override
    public BlockEntityType<? extends BasinBlockEntity> getBlockEntityType() {
        return ModPoolBlockEntities.ELECTROLYSIS_POOL.get();
    }

    /**
     * <b>放下电解池 ⇒ 登记一次「请显示这台机器的虚影」请求</b>（第四代 2026-12-25）。
     *
     * <p>第四代池子入口 = 本方块类（{@code electrolysis_pool_terminal} 是 spec 的
     * {@code CONTROLLER} 格；旧 {@code electrolysis_pool} 仍注册兼容），不再另放
     * {@code machine_console_electrolysis_pool} 结构格。
     * 与其它中控台方块同一写法；真正可靠的触发仍是
     * {@code MachineGhostClient} 每 10 tick 的客户端兜底扫描。
     */
    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachineGhostRequests.request(level, pos);
    }

    // ── 水平 4 向 ──────────────────────────────────────────────────────────

    /**
     * <b>当前方块状态 → 水平朝向下标</b>（0=north / 1=east / 2=south / 3=west）。
     * <p>命中盒 / 渲染 / 判定三处都先过这一关，保证拿到的是同一个下标。
     * <p>⚠️ {@code facing=down}（旧存档 / {@code /setblock} 造的盆）不可能是水平四向之一，
     * 按 north 处理（电极朝北）—— 与 blockstate 的 {@code ""} 兜底同一取向。
     *
     * @param state 方块状态
     * @return 水平朝向下标
     */
    public static int facingIndex(BlockState state) {
        // 🔴 口径只有一份，在 ChemicalReactionPoolBlock —— 这里只转发（两个池子不许各写一套）。
        return ChemicalReactionPoolBlock.facingIndex(state);
    }

    /**
     * <b>放下时特征面朝玩家</b> —— {@code FACING = 玩家朝向的反向}。
     * <p>本池子的「特征面」是<b>安全红灯</b>（authored 北面）＋两排端子；
     * blockstate 的 {@code y} 取 {@link PoolGeometry#yAngle}。
     * <p>⚠️ <b>【2026-10-03 更正，留沿革】</b>原文曾写：
     * 「{@code FACING} 是 {@link BasinBlock} 的六向属性，这里只写水平四向，
     * 其余（down/up）由 blockstate 的 {@code ""} 兜底 —— 删兜底键 = 放下即 missing model。」
     * —— 这一段<b>两条都不成立</b>，逐条更正：
     * <ol>
     *   <li>{@link BasinBlock#FACING} 实为 {@code BlockStateProperties.FACING_HOPPER}
     *       （{@code javap} 可验），<b>只有 5 个值</b> down/north/east/south/west，<b>没有 up</b>。</li>
     *   <li>{@code ""} 不但接不住，<b>正是「刚放下瞬间紫黑格」的病根</b>：兜底键与 5 个显式
     *       {@code facing=} 同表会报 {@code Overlapping definition}，整张变体表判定失败
     *       ⇒ 那一瞬间掉 missing model（2026-10-03 池子实机报「放下的一瞬间是紫黑格，之后就正常了」）。
     *       现写法 = 5 个显式朝向、<b>不含 {@code ""}</b>，已在 {@code blockstates/*.json} 落地。</li>
     * </ol>
     * <p>🔴 <b>不要给池子的 blockstate 加 {@code ""} 兜底键</b> —— 它与 5 个显式 {@code facing=}
     * 同表会报 {@code Overlapping definition}。兜底键<b>只能单独用</b>
     * （如 {@code bedrock_alloy_block.json} / {@code coolant.json}）。
     * 判据：{@code python 工具/check_blockstates.py}（{@code ""} 与显式键同表 ⇒ 红）。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(BasinBlock.FACING,
                context.getHorizontalDirection().getOpposite());
    }

    /**
     * <b>结构旋转</b> —— 走与化学反应池（及扳手）<b>同一张</b>
     * {@link ChemicalReactionPoolBlock#rotateHorizontal} 映射，四向跟着转。
     */
    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        return ChemicalReactionPoolBlock.rotateHorizontal(state,
                ChemicalReactionPoolBlock.clockwiseSteps(rot));
    }

    /** <b>结构镜像</b> —— 先取镜像对应的旋转，再走本类的 {@link #rotate}。 */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(BasinBlock.FACING)));
    }

    /**
     * <b>扳手转出来的状态</b> —— 顺时针一步，与化学反应池同一条实现
     * （{@link PoolGeometry#rotatedFacing}）。
     * <p>电极的「判定带 / 渲染位置 / 阳极判定」三处全从 {@link PoolGeometry} 出发、
     * 只吃 {@code facingIndex(state)} ⇒ 这里一转，<b>三处一起换边</b>。
     */
    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return ChemicalReactionPoolBlock.rotateHorizontal(state, 1);
    }

    /** <b>扳手右击 ⇒ 转 90°</b>（必须重写 {@code onWrenched}：Create {@link BasinBlock} 覆盖了它，见化学反应池那份注释）。 */
    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        BlockState rotated = getRotatedBlockState(state, context.getClickedFace());
        if (rotated == state || !rotated.canSurvive(level, pos)) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide) {
            level.setBlockAndUpdate(pos, rotated);
            IWrenchable.playRotateSound(level, pos);
        }
        return InteractionResult.SUCCESS;
    }

    /**
     * 把两处电极位的包围盒并进「轮廓形状」，让射线能命中它们。
     * <p>🔴 包围盒来自 {@link PoolGeometry#boxPx}（像素）—— 与渲染器读的是同一个方法。
     * <p>⚠️ 只用 {@code super.getShape} 拿盆身那一份，<b>不</b>并进
     * {@code getCollisionShape} —— 否则玩家会撞在半空的电极上。
     */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        int facing = facingIndex(state);
        return Shapes.or(super.getShape(state, level, pos, context),
                columnShape(facing, true), columnShape(facing, false));
    }

    /** authored 包围盒（像素）→ {@link VoxelShape}；{@code Block.box} 的入参正是像素。 */
    private static VoxelShape columnShape(int facing, boolean anode) {
        double[] b = PoolGeometry.boxPx(facing, anode);
        return Block.box(b[0], b[1], b[2], b[3], b[4], b[5]);
    }

    /**
     * <b>右键入口</b>：先判是不是瞄在电极上。
     * <ul>
     *   <li>瞄在电极上 + 手里有东西 ⇒ 插进那一侧（原来插着的整叠还给玩家）；</li>
     *   <li>瞄在电极上 + 空手 ⇒ 把那一侧插着的整叠还给玩家；</li>
     *   <li>否则 ⇒ <b>原样交给 {@code super}</b>（工作盆继承来的放料/扳手行为）。</li>
     * </ul>
     * 🔴 两端都返回 {@code SUCCESS}：客户端要它来摆手；服务端真改状态。
     * 客户端分支<b>不</b>碰 BE，避免双端各改一次。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
                                              Player player, InteractionHand hand, BlockHitResult hit) {
        int side = electrodeSideOf(hit, pos, facingIndex(state));
        if (side == SIDE_NONE) {
            // 空手（非潜行、非扳手）点池体 ⇒ 开电解池终端面板。
            // 手持电极瞄电极那两支在上面就返回了；这里只管池体。
            if (stack.isEmpty() && !GasWrenchGestures.holdsWrench(player)
                    && !player.isShiftKeyDown()) {
                if (!level.isClientSide && player instanceof ServerPlayer serverPlayer
                        && level.getBlockEntity(pos) instanceof ElectrolysisCellBlockEntity cell) {
                    ModMenus.openElectrolysisPool(serverPlayer, cell);
                }
                return ItemInteractionResult.SUCCESS;
            }
            return super.useItemOn(stack, state, level, pos, player, hand, hit);
        }
        if (!level.isClientSide() && level.getBlockEntity(pos) instanceof ElectrolysisCellBlockEntity cell) {
            if (stack.isEmpty()) {
                cell.removeElectrode(side == SIDE_ANODE, player);
            } else {
                cell.insertElectrode(side == SIDE_ANODE, player, hand);
            }
        }
        return ItemInteractionResult.SUCCESS;
    }

    /** 拆池子时把插着的两极吐出来（不吐 = 静默吞物品）。 */
    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean isMoving) {
        if (!state.is(newState.getBlock())
                && level.getBlockEntity(pos) instanceof ElectrolysisCellBlockEntity cell) {
            cell.dropElectrodes();
        }
        super.onRemove(state, level, pos, newState, isMoving);
    }

    /**
     * <b>瞄的是哪一极</b> —— 只做「世界坐标 → 方块内局部」，判定本身在
     * {@link PoolGeometry#sideAt}（纯函数，随朝向逆旋回 authored 坐标）。
     *
     * @param hit    命中结果（世界坐标）
     * @param pos    池子那一格
     * @param facing 水平朝向下标（{@link #facingIndex}）
     * @return {@link #SIDE_ANODE} / {@link #SIDE_CATHODE} / {@link #SIDE_NONE}
     */
    public static int electrodeSideOf(BlockHitResult hit, BlockPos pos, int facing) {
        Vec3 loc = hit.getLocation();
        return PoolGeometry.sideAt(loc.x - pos.getX(), loc.y - pos.getY(), loc.z - pos.getZ(), facing);
    }
}
