/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.ComputerCabinetBlockEntity;
import com.rog.unit_operations.blockentity.ComputerNetworkManager;
import com.rog.unit_operations.blockentity.ResearchTerminalHost;
import com.rog.unit_operations.bootstrap.ComputerMaintenanceActions;
import com.rog.unit_operations.menu.ModMenus;
import com.rog.unit_operations.research.ComputerCabinetRole;
import com.rog.unit_operations.research.ComputerMaintenance;
import com.simibubi.create.content.equipment.wrench.WrenchItem;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.BlockHitResult;

/**
 * <b>计算设备新架构 v6 · 6 种统一单格机柜方块</b>。
 *
 * <ul>
 *   <li>同一套逻辑按 {@link #role()} 区分：计算柜 / 存储柜 / 电源柜 / 散热柜 / 磁带柜 / 读卡柜；</li>
 *   <li>水平朝向 {@link #FACING}；<b>只有计算柜</b>额外有 {@link #LIGHT} 方块态
 *       （0 绿 / 1 黄 / 2 红）—— 方块外面那盏灯，灯色随磨损由 BE 用
 *       {@code UPDATE_CLIENTS} 单独更新（不触发邻居级联）；</li>
 *   <li>与终端 / 其它机柜 / 接线柱 6 邻接紧贴即自动并入同一邻接簇；</li>
 *   <li>右键：空手（计算柜）= 打开维护界面；潜行 = 报状态；手持维护物品 = 给该计算柜换新；
 *       扳手 = 只报状态不旋转。</li>
 * </ul>
 */
public class ComputerCabinetBlock extends Block implements EntityBlock {

    /** 水平朝向。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;
    /** 计算柜外部指示灯：0 = 绿（正常）/ 1 = 黄（低寿命预警）/ 2 = 红（失效 / 需要更换）。 */
    public static final IntegerProperty LIGHT = IntegerProperty.create("light", 0, 2);

    private final ComputerCabinetRole role;

    public ComputerCabinetBlock(ComputerCabinetRole role, BlockBehaviour.Properties properties) {
        super(properties);
        this.role = role;
        if (role == ComputerCabinetRole.CPU) {
            registerDefaultState(stateDefinition.any()
                    .setValue(FACING, Direction.NORTH)
                    .setValue(LIGHT, ComputerMaintenance.LIGHT_GREEN));
        } else {
            registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
        }
    }

    /**
     * 🔴 注意：本方法在 super(properties) 的 Block 构造器里就会被调用 —— 那时子类实例字段
     * {@code role} 还没有赋值（Java 先 super 再初始化实例字段）。所以这里**只能**加 FACING，
     * 绝不能依赖 {@code role} 判断是否加 LIGHT（否则 CPU 柜 stateDefinition 里永远没有 light，
     * 构造器里 setValue(LIGHT) 直接抛 IllegalArgumentException 导致注册整体失败）。
     * 带灯的计算柜由子类 {@link CpuCabinetBlock} 覆写本方法追加 {@link #LIGHT}。
     */

    /** 机柜角色。 */
    public ComputerCabinetRole role() {
        return role;
    }

    @Override
    protected MapCodec<? extends ComputerCabinetBlock> codec() {
        return simpleCodec(props -> new ComputerCabinetBlock(role, props));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState st = defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
        if (role == ComputerCabinetRole.CPU) {
            st = st.setValue(LIGHT, ComputerMaintenance.LIGHT_GREEN);
        }
        return st;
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
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ComputerCabinetBlockEntity(pos, state);
    }

    // ── 放 / 拆 / 邻居变化 → 标所有已加载终端 dirty ─────────────────────────

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        if (!level.isClientSide && level instanceof ServerLevel server) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos fromPos, boolean movedByPiston) {
        super.neighborChanged(state, level, pos, neighborBlock, fromPos, movedByPiston);
        if (!level.isClientSide && level instanceof ServerLevel server) {
            ComputerNetworkManager.markAllDirty(server);
        }
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && !level.isClientSide && level instanceof ServerLevel server) {
            ComputerNetworkManager.markAllDirty(server);
            // 清掉瞬态归属缓存（不落盘）
            if (level.getBlockEntity(pos) instanceof ComputerCabinetBlockEntity cab) {
                cab.setOwnerTerminal(null);
            }
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── 交互 ───────────────────────────────────────────────────────────────

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        if (hand != InteractionHand.MAIN_HAND) {
            return super.useItemOn(stack, state, level, pos, player, hand, hit);
        }
        if (stack.getItem() instanceof WrenchItem) {
            if (!level.isClientSide && level.getBlockEntity(pos) instanceof ComputerCabinetBlockEntity cab) {
                player.displayClientMessage(statusComponent(cab), false);
            }
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        if (ComputerMaintenanceActions.isMaintenanceItem(stack.getItem())) {
            if (!level.isClientSide && level instanceof ServerLevel server
                    && level.getBlockEntity(pos) instanceof ComputerCabinetBlockEntity cab) {
                ComputerMaintenanceActions.maintainSingleCabinet(server, pos, cab, player, stack);
            }
            return ItemInteractionResult.SUCCESS;
        }
        return super.useItemOn(stack, state, level, pos, player, hand, hit);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        if (!(level.getBlockEntity(pos) instanceof ComputerCabinetBlockEntity cab)) {
            return InteractionResult.PASS;
        }
        if (player.isShiftKeyDown()) {
            // 潜行右键机柜：让归属终端立即重扫网络 + 报状态
            ResearchTerminalHost owner = cab.owningTerminalHost();
            if (owner instanceof com.rog.unit_operations.blockentity.NetworkTerminalHost nt) {
                nt.scheduleNetworkRescan();
            }
            player.displayClientMessage(statusComponent(cab), false);
            return InteractionResult.SUCCESS;
        }
        if (cab.isCpu() && player instanceof ServerPlayer serverPlayer) {
            ResearchTerminalHost terminalHost = cab.owningTerminalHost();
            if (terminalHost instanceof com.rog.unit_operations.blockentity.ComputerMaintenanceHost host) {
                ModMenus.openComputerMaintenance(serverPlayer, host);
            } else {
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.computer_cabinet.not_connected"), false);
            }
            return InteractionResult.SUCCESS;
        }
        player.displayClientMessage(statusComponent(cab), false);
        return InteractionResult.SUCCESS;
    }

    /** 聊天栏状态摘要（右键 / 潜行右键 / 扳手共用）。 */
    public static Component statusComponent(ComputerCabinetBlockEntity cab) {
        ComputerCabinetRole role = cab.role();
        if (role == ComputerCabinetRole.CPU) {
            int pct = Math.round(cab.durability());
            int light = cab.lightState();
            Component lightText = Component.translatable(
                    "tooltip.unit_operations.computer_cabinet.light." + ComputerCabinetBlockEntity.lightKey(light));
            ResearchTerminalHost owner = cab.owningTerminalHost();
            if (owner != null) {
                BlockPos p = cab.ownerTerminal();
                return Component.translatable("message.unit_operations.computer_cabinet.status_owned",
                        Component.translatable("block.unit_operations." + role.blockId()),
                        pct, lightText, p.getX(), p.getY(), p.getZ());
            }
            return Component.translatable("message.unit_operations.computer_cabinet.status_unowned",
                    Component.translatable("block.unit_operations." + role.blockId()), pct, lightText);
        }
        return Component.translatable("message.unit_operations.computer_cabinet.status_role",
                Component.translatable("block.unit_operations." + role.blockId()),
                Component.translatable("tooltip.unit_operations.computer_cabinet.role."
                        + role.name().toLowerCase(java.util.Locale.ROOT)));
    }
}
