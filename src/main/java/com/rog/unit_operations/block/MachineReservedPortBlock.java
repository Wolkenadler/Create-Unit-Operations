/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.MachineReservedPortBlockEntity;
import com.rog.unit_operations.multiblock.MachinePortPlacement;
import com.rog.unit_operations.multiblock.MachineRole;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.neoforge.fluids.FluidUtil;

/**
 * <b>流体 / 气体标准端口方块</b>（{@code machine_fluid_port} / {@code machine_gas_port}）——
 * 结构件（4 向 + 盒表）+ 存在性 BE + 流体口的手持容器交互。
 *
 * <p>能力本体仍由 {@code ModBlockCapabilities} 按<b>方块</b>登记（反查控制器 BE 交它的
 * 处理器）；本类只补两件端到端链路必需的东西：
 * <ol>
 *   <li><b>存在性 BE</b>（{@link EntityBlock} / {@link MachineReservedPortBlockEntity}，
 *       0 tick / 0 包）：创想动力流体管的 {@code FluidPropagator.hasFluidCapability} 与
 *       {@code FlowSource.FluidHandler.manageSource} 都先查 {@code getBlockEntity(端口格)}，
 *       为 null 直接判无能力 / Blocked ⇒ 没 BE 时管道「看着接上、水灌不进去」；</li>
 *   <li><b>流体口的手持容器交互</b>（水桶 / 空桶等）：NeoForge 1.21.1 的桶不会自动找
 *       {@code IFluidHandler}，所以对 {@code machine_fluid_port} 朝外面右键时在这里调
 *       {@link FluidUtil#interactWithFluidHandler}（灌入 / 舀出都走端口能力；
 *       面门控仍由 provider 把关，点朝外面才有能力）。</li>
 * </ol>
 */
public class MachineReservedPortBlock extends Block implements EntityBlock {

    /** 水平朝向（与通用件 / 核心同一原版单例）。 */
    public static final DirectionProperty FACING = DirectionalStructurePartBlock.FACING;

    /** 本口在 {@link MachineReservedPortDefs#ALL} 里的下标。 */
    private final int portIndex;

    /** 是不是标准流体口（只有它挂 {@code Capabilities.FluidHandler.BLOCK}，才接手持容器）。 */
    private final boolean fluidPort;

    public MachineReservedPortBlock(Properties properties, String portId) {
        super(properties);
        this.portIndex = MachineReservedPortDefs.indexOf(portId);
        this.fluidPort = "machine_fluid_port".equals(portId);
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
    }

    /** 存在性 BE（让 Create 流体管等 BE-first 调用方看到这一格；不参与能力计算）。 */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new MachineReservedPortBlockEntity(pos, state);
    }

    /**
     * 手持流体容器（水桶 / 空桶 / 瓶罐…）右键流体口：交给 {@code FluidUtil} 灌入或舀出。
     * <p>只有标准流体口处理；其它面 / 气体口 / 非流体物品一律 PASS 回默认流程。
     * 端口能力仍只在 {@code FACING} 那一面暴露（provider 门控），所以点朝外面才生效。
     *
     * <p>🔴 客户端只做「这一下会被吃掉吗」的只读预测（摆手），不碰任何罐：真正灌 / 舀只在
     * 服务端执行一次（与电解池 / 压滤机等既有 {@code useItemOn} 同口径，避免双端各改一次）。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        if (!this.fluidPort || stack.isEmpty()) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (level.isClientSide) {
            // 客户端只按「手里是流体容器 + 点的是朝外面（FACING）」预测摆手，不去查控制器 / 成型态
            // （客户端同步可能滞后）——宁可多摆手一次，也不能让客户端误判 PASS 后把水桶的
            // useItem 预测灌到隔壁空气格、再被服务端当真。
            boolean mayInteract = state.hasProperty(FACING)
                    && state.getValue(FACING) == hit.getDirection()
                    && FluidUtil.getFluidHandler(stack).isPresent();
            return mayInteract ? ItemInteractionResult.SUCCESS
                    : ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (FluidUtil.interactWithFluidHandler(player, hand, level, pos, hit.getDirection())) {
            return ItemInteractionResult.CONSUME;
        }
        return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
    }

    // ── 放 / 拆 ⇒ 控制器重识别一次（端口是必需结构格）──────────────────────

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        notifyController(level, pos, state.getValue(FACING));
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())) {
            notifyController(level, pos, state.getValue(FACING));
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /** 流体口可能是 FLUID_IN 或 FLUID_OUT 两格，两种角色都通知一次（各自由反查把关）。 */
    private void notifyController(Level level, BlockPos pos, Direction facing) {
        if (this.fluidPort) {
            MachinePortPlacement.notifyController(level, pos, MachineRole.FLUID_IN, facing);
            MachinePortPlacement.notifyController(level, pos, MachineRole.FLUID_OUT, facing);
        } else {
            MachinePortPlacement.notifyController(level, pos, MachineRole.GAS, facing);
        }
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // 与物品 / FE / 应力口同一口径：附近有匹配控制器时优先抄布局算出的朝外朝向，
        // 否则才按玩家水平朝向。流体口同时承担 FLUID_IN / FLUID_OUT 两格，逐个尝试。
        Direction auto = null;
        if (this.fluidPort) {
            auto = MachinePortPlacement.autoFacing(
                    context.getLevel(), context.getClickedPos(), MachineRole.FLUID_IN);
            if (auto == null) {
                auto = MachinePortPlacement.autoFacing(
                        context.getLevel(), context.getClickedPos(), MachineRole.FLUID_OUT);
            }
        } else {
            auto = MachinePortPlacement.autoFacing(
                    context.getLevel(), context.getClickedPos(), MachineRole.GAS);
        }
        Direction facing = auto != null
                ? auto
                : context.getHorizontalDirection().getOpposite();
        return defaultBlockState().setValue(FACING, facing);
    }

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return MachineReservedPortDefs.shape(this.portIndex, facingOf(state));
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return MachineReservedPortDefs.shape(this.portIndex, facingOf(state));
    }

    private static int facingOf(BlockState state) {
        return PoolGeometry.facingIndexFrom2D(state.getValue(FACING).get2DDataValue());
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }
}
