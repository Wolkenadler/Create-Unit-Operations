/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.MagneticPressBlockEntity;
import com.rog.unit_operations.menu.ModMenus;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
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
 * <b>{@code magnetic_press} —— 磁压机的「中控面板」（多方块控制器）</b>。
 *
 * <h2>🔴 形态彻底变了（用户已批准，不做存档兼容）</h2>
 * 旧版是 1×1 的 Create {@code KineticBlock}：放传送带 / 置物台上，背面接轴、
 * 侧面 FE，靠 {@code MechanicalPressBlockEntity} 压带上的物品。
 * 新版是 <b>5×3×3 多方块机器</b>的控制器：玩家逐块搭结构，料从
 * {@code item_input_port} 进、从 {@code item_output_port} 出，FE 走
 * {@code machine_fe_port}，应力走 {@code machine_stress_port}。
 * <b>本方块自己不再接轴、不再有 FE 面、不再压世界里的物品</b>。
 *
 * <h2>🔴 为什么不再继承 {@code KineticBlock}</h2>
 * 控制器不再是传动网络的一部分（应力记在端口上）。继续继承会带来两件错事：
 * ① 控制器任何一面都能被 Create 轴接上，绕过端口；② 「控制器本身也算一个
 * 应力消费者」，与端口双份扣应力。改成普通 {@link Block} + {@link EntityBlock}，
 * 传动与 FE 都只从端口进。
 *
 * <h2>🔴 结构检测的触发点</h2>
 * <ul>
 *   <li>控制器放下 / 邻居变化 ⇒ {@link #scheduleValidation}；</li>
 *   <li>四个端口放 / 拆 ⇒ 端口方块自己通知（见 {@code MachinePortPlacement}）；</li>
 *   <li>控制器 BE 载入 ⇒ 排一次；</li>
 *   <li>🔸 复用的 Create / 原版结构件<b>没有</b>我们的 onPlace 钩子 —— 拆了
 *       远处一格控制器收不到邻居变化。BE 里有一条<b>低频兜底</b>重验（约 5 秒一次，
 *       只读 45 格，不是每 tick 扫描）；等蓝图 / 事件系统落地后再撤。</li>
 * </ul>
 *
 * <h2>🔴 拆控制器 ⇒ 内容物掉出来</h2>
 * 输入 / 输出槽里的东西不能在拆方块时静默消失（用户口径「内容物安全掉出」）。
 * 见 {@link #onRemove}。
 */
public class MagneticPressBlock extends Block implements EntityBlock {

    /** 中控面板朝外那一面。模型正面 = {@code north}，blockstate 四向旋转。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    public MagneticPressBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends MagneticPressBlock> codec() {
        return simpleCodec(MagneticPressBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    /**
     * 放下时面板朝玩家（{@code FACING = 玩家水平朝向的反向}）。
     * <p>🔴 这个朝向同时是<b>整机朝向</b>：玩家先放控制器、再围着它搭结构，
     * 布局表按这个朝向旋转（见 {@code MachineSpec#worldOffset}）。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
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

    // ── BE / ticker ────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new MagneticPressBlockEntity(pos, state);
    }

    /**
     * 服务端每 tick 跑结构守卫 + 加工；客户端返回 {@code null}（不白跑）。
     * <p>🔴 客户端不跑 ticker 是刻意的：加工与结构判定都只认服务端那一份，
     * 客户端只通过 {@code getUpdateTag} 收到结果。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof MagneticPressBlockEntity press) {
                press.serverTick();
            }
        };
    }

    // ── 结构检测通知 ───────────────────────────────────────────────────────

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        scheduleValidation(level, pos);
    }

    /**
     * 紧贴控制器的格变了 ⇒ 排一次结构核对。
     * <p>离控制器远的格由端口通知 + BE 低频兜底覆盖（复用的 Create 结构件没有
     * 我们的 onPlace 钩子，见类 javadoc）。
     */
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
        if (level.getBlockEntity(pos) instanceof MagneticPressBlockEntity press) {
            press.scheduleStructureValidation();
        }
    }

    /**
     * <b>拆控制器</b> ⇒ 先把输入 / 输出槽吐到世界里，再走父类通知。
     * <p>🔴 判 {@code !state.is(newState.getBlock())}：只有「真的换成了别的方块」
     * 才掉内容；同一方块的属性变化（如果有）不能掉。
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && level.getBlockEntity(pos) instanceof MagneticPressBlockEntity press) {
            press.dropContents();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── 空手右键：开面板（潜行空手保留聊天栏结构状态）──────────────────────

    /**
     * 空手右键控制器：普通空手 ⇒ 开磁压机面板；潜行空手 ⇒ 聊天栏报结构状态
     * （「已成型 / 结构不完整（缺 N 格）/ 正在核对」）。
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (!player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        if (level.getBlockEntity(pos) instanceof MagneticPressBlockEntity press) {
            if (player.isShiftKeyDown()) {
                player.displayClientMessage(press.statusComponent(), false);
            } else if (player instanceof ServerPlayer serverPlayer) {
                ModMenus.openMagneticPress(serverPlayer, press);
            }
        }
        return InteractionResult.SUCCESS;
    }
}
