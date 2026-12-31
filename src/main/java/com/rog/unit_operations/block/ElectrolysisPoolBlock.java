/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;
import com.rog.unit_operations.menu.ModMenus;

import com.simibubi.create.content.equipment.wrench.IWrenchable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>电解池终端（{@code electrolysis_pool_terminal}）的普通方块类</b>。
 *
 * <h2>🔴 为什么不再继承 Create 的 {@code BasinBlock}</h2>
 * 用户口径：「电解池终端的方块底子还是老的电解池模型，给他换成普通方块」。
 * 终端资源早已是 16³ 的 clean 整块中控台模型（{@code blockstates/electrolysis_pool_terminal.json}
 * 五个朝向变体 + {@code models/block/electrolysis_pool_terminal.json} 整块 cube），但旧
 * {@code ElectrolysisCellBlock} 仍 {@code extends BasinBlock} ⇒ 选中/碰撞形状仍是工作盆
 * （{@code getShape} 还并着旧电极柱）、旧 BER（{@code ElectrolysisCellRenderer}）还在画液面与
 * 电极、Basin 的右键/懒刻/掉落行为也还在。本类改成只继承普通 {@link Block}，同时自己实现
 * {@link EntityBlock} 与扳手转向 —— 与化学反应池终端 {@link ChemistryPoolBlock} 同一套底子。
 *
 * <h2>🔴 电解池逻辑原样留在 {@link ElectrolysisCellBlockEntity}</h2>
 * 配方 / 能量 / 罐 / 端口 / 电极槽 / NBT 键全部不动。新方块只负责：
 * 形状与碰撞 = {@link Shapes#block()}、静态模型 {@link RenderShape#MODEL}、
 * 放置朝向 / 结构旋转镜像 / 扳手转向、BE 构造与双端 tick、拆机掉落、空手开面板与手持电极直插。
 * 液面与电极不再由 BER 绘制（旧渲染器随旧方块一并退役）；电极仍由 GUI 阳极/阴极槽与
 * 物品输入口自动搬运（{@code ElectrolysisCellBlockEntity#pullElectrodesFromInput}）参与配方。
 *
 * <h2>🔴 朝向属性必须与 BasinBlock.FACING 同一个实例</h2>
 * 旧池用 {@code BasinBlock.FACING}，它实际就是 {@link BlockStateProperties#FACING_HOPPER}
 * （5 值：down/north/east/south/west，没有 up）。本类直接用同一个实例 ⇒ 现有 blockstate
 * 五个显式朝向、{@code MachineGhostClient}（查 {@code BasinBlock.FACING}）、
 * {@code ChemicalReactionPoolBlockEntity}（结构校验 / 朝向读取）都天然继续命中，不改任何资产。
 * <p>⚠️ 注意：BE 仍 {@code extends BasinBlockEntity}，Create 的 {@code lazyTick} 里的
 * {@code updateSpoutput()} 仍会把 FACING 当水龙头方向写回 —— 由
 * {@code ChemicalReactionPoolBlockEntity#lazyTick()} 的「夺回朝向」守卫兜住（已改成判
 * {@code hasProperty(BasinBlock.FACING)}，不能再判 {@code instanceof BasinBlock}）。
 */
public class ElectrolysisPoolBlock extends Block implements EntityBlock, IWrenchable {

    /** 朝向属性（与 {@code BasinBlock.FACING} 同一个实例）。 */
    public static final DirectionProperty FACING = BlockStateProperties.FACING_HOPPER;

    public ElectrolysisPoolBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends ElectrolysisPoolBlock> codec() {
        return simpleCodec(ElectrolysisPoolBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING,
                context.getHorizontalDirection().getOpposite());
    }

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    /** 选中/轮廓 = 整块 1×1×1（与 16³ clean 整块模型一致，不再并旧电极柱）。 */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return Shapes.block();
    }

    /** 碰撞 = 整块 1×1×1（普通方块，不再吃 Create 盆形碰撞）。 */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return Shapes.block();
    }

    // ── 水平 4 向：状态 ↔ 下标（口径同 PoolGeometry）────────────────────────

    /**
     * 方块状态 → 水平朝向下标（0=north / 1=east / 2=south / 3=west）。
     * <p>🔴 全函数：无 {@code FACING} 状态（如脚下已是空气）也返回 north、不抛。
     * 下标决策委托给纯类 {@link PoolGeometry#facingIndexFrom2D}(int)。
     */
    public static int facingIndex(BlockState state) {
        return PoolGeometry.facingIndexFrom2D(
                state.hasProperty(FACING) ? state.getValue(FACING).get2DDataValue() : -1);
    }

    /** {@link #facingIndex} 的逆：水平朝向下标 → Direction（写回状态用）。 */
    public static Direction facingDirection(int facing) {
        return switch (facing) {
            case PoolGeometry.EAST -> Direction.EAST;
            case PoolGeometry.SOUTH -> Direction.SOUTH;
            case PoolGeometry.WEST -> Direction.WEST;
            default -> Direction.NORTH;
        };
    }

    /** 顺时针转 {@code steps} 个 90°（结构旋转与扳手转向共用）。 */
    public static BlockState rotateHorizontal(BlockState state, int steps) {
        int facing = facingIndex(state);
        for (int i = 0; i < steps; i++) {
            facing = PoolGeometry.rotatedFacing(facing);
        }
        return state.setValue(FACING, facingDirection(facing));
    }

    /** {@link Rotation} → 顺时针 90° 步数。 */
    public static int clockwiseSteps(Rotation rot) {
        return switch (rot) {
            case NONE -> 0;
            case CLOCKWISE_90 -> 1;
            case CLOCKWISE_180 -> 2;
            case COUNTERCLOCKWISE_90 -> 3;
        };
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        return rotateHorizontal(state, clockwiseSteps(rot));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return rotateHorizontal(state, 1);
    }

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

    // ── BE / ticker ────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ElectrolysisCellBlockEntity(pos, state);
    }

    /**
     * <b>双端都跑 {@link ElectrolysisCellBlockEntity#tick()}</b> —— 逐字保留旧
     * {@code BasinBlock}（Create IBE → {@code SmartBlockEntityTicker}）的 tick 语义。
     *
     * <p>🔴 <b>不能照 {@link ChemistryPoolBlock} 在客户端返回 null</b>：电解池 BE 仍继承
     * {@code BasinBlockEntity}（{@code SmartBlockEntity}），旧 ticker 双端调用
     * {@code SmartBlockEntity.tick()} 做初始化 / 懒刻 / behaviours；客户端分支在
     * {@code ElectrolysisCellBlockEntity#tick()} 里自己会因 {@code isClientSide} 提前返回、不加工，
     * 因此双端调用是安全的。同时 {@code SmartBlockEntityTicker} 原本会补 {@code setLevel}，这里照做。
     * <p>加工 / 校验 / 物品搬运 / 能量账全在服务端分支。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        return (lvl, pos, st, be) -> {
            if (be instanceof ElectrolysisCellBlockEntity cell) {
                if (!cell.hasLevel()) {
                    cell.setLevel(lvl);
                }
                cell.tick();
            }
        };
    }

    // ── 结构检测通知 / 虚影 / 拆机掉出 ─────────────────────────────────────

    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachineGhostRequests.request(level, pos);
        scheduleValidation(level, pos);
    }

    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos fromPos, boolean movedByPiston) {
        super.neighborChanged(state, level, pos, neighborBlock, fromPos, movedByPiston);
        scheduleValidation(level, pos);
    }

    private static void scheduleValidation(Level level, BlockPos pos) {
        if (level.isClientSide) {
            return;
        }
        if (level.getBlockEntity(pos) instanceof ElectrolysisCellBlockEntity cell) {
            cell.scheduleStructureValidation();
        }
    }

    /**
     * <b>拆控制器方块</b>：电极与 18 格输入 / 9 格输出（以及 spoutputBuffer）物品掉出。
     *
     * <p>🔴 旧方块靠 {@code BasinBlock#onRemove → IBE.onRemove} 做两件事：
     * ① {@code SmartBlockEntity#destroy()} → {@code BasinBlockEntity#destroy()} 掉出库存；
     * ② {@code level.removeBlockEntity(pos)} 立刻移除 BE（服务端 Chunk 的 setBlock 流程不会替我们
     * 删旧 BE，Create 正是靠这一句）。普通方块不继承 IBE，所以这里逐条补回：
     * 先 {@link ElectrolysisCellBlockEntity#dropElectrodes()}（旧方块本来的顺序），
     * 再 {@code destroy()} + {@code removeBlockEntity(pos)}。
     * {@code ChemicalReactionPoolBlockEntity} 构造器已把继承的 input/output 换成 18/9 格
     * {@code BasinInventory}，所以 {@code destroy()} 掉出的就是面板上那两份库存。
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && !level.isClientSide
                && level.getBlockEntity(pos) instanceof ElectrolysisCellBlockEntity cell) {
            cell.dropElectrodes();
            cell.destroy();
            level.removeBlockEntity(pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * <b>空手右键：开电解池终端面板</b>（照 {@link ChemistryPoolBlock}）。
     * <p>🔴 持扳手 / 主手非空 ⇒ 让路（PASS）：扳手转向走 {@link #onWrenched}，
     * 手持物品（包括电极）走 {@link #useItemOn}，由它决定直插或继续原版交互。
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (GasWrenchGestures.holdsWrench(player)) {
            return InteractionResult.PASS;
        }
        if (!player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        if (level.getBlockEntity(pos) instanceof ElectrolysisCellBlockEntity cell
                && player instanceof ServerPlayer serverPlayer) {
            ModMenus.openElectrolysisPool(serverPlayer, cell);
        }
        return InteractionResult.SUCCESS;
    }

    /**
     * <b>手持电极右键 ⇒ 直接插入对应极槽</b>（保留旧方块世界右键插电极的便捷玩法）。
     *
     * <p>旧方块靠「瞄准模型上方西/东两排电极柱」区分阳极/阴极；终端改成 clean 整块 cube
     * 之后已没有可见的电极柱与两柱命中盒，因此改为按 <b>物品类别</b> 分流：
     * <ul>
     *   <li>{@link ElectrolysisCellBlockEntity#isAnodeItem} 命中 ⇒ 阳极槽；</li>
     *   <li>否则 {@link ElectrolysisCellBlockEntity#isCathodeItem} 命中 ⇒ 阴极槽
     *       （石墨电极同时属两极时阳极优先，与面板 {@code quickMoveStack} 同口径）；</li>
     *   <li>其余物品 / 空手 / 扳手 ⇒ {@code PASS_TO_DEFAULT_BLOCK_INTERACTION}（不吞方块放置、
     *       扳手转向与空手 {@link #useWithoutItem}）。</li>
     * </ul>
     * 只在服务端调 {@code insertElectrode}（内部处理同种累加 / 异种退回 / 上限 / 创造模式 / 标脏同步），
     * 双端都返回 {@code SUCCESS}（客户端摆手，照旧方块写法）。
     * <p>取出电极走面板阳极/阴极槽（{@code ElectrolysisPoolMenu} 的 {@code Role.ANODE/CATHODE} +
     * {@code ElectrodeContainer}）；物品输入口进料由 BE 每刻 {@code pullElectrodesFromInput()} 自动搬运。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
                                              Player player, InteractionHand hand, BlockHitResult hit) {
        if (stack.isEmpty() || GasWrenchGestures.holdsWrench(player)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        boolean anode = ElectrolysisCellBlockEntity.isAnodeItem(stack);
        boolean cathode = !anode && ElectrolysisCellBlockEntity.isCathodeItem(stack);
        if (!anode && !cathode) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof ElectrolysisCellBlockEntity cell) {
            cell.insertElectrode(anode, player, hand);
        }
        return ItemInteractionResult.SUCCESS;
    }
}
