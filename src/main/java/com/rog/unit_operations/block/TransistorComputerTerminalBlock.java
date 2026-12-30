/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.ComputerNetworkManager;
import com.rog.unit_operations.blockentity.ResearchTerminalBlockEntity;
import com.rog.unit_operations.bootstrap.ComputerMaintenanceActions;
import com.rog.unit_operations.menu.ModMenus;
import com.simibubi.create.content.equipment.wrench.WrenchItem;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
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
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;

/**
 * <b>{@code transistor_computer_terminal} —— 晶体管计算机终端方块（BE：
 * {@link ResearchTerminalBlockEntity}）</b>。
 *
 * <ul>
 *   <li>双模式：默认 v6 网络模式（终端 + 6 邻接柜机 / 数据接线柱，经数据线连成网络）；
 *       旧的 32×5×15 固定单柜阵仅当结构哨兵命中时作为兼容模式生效；</li>
 *   <li>BE 负责结构校验、端口能力反查与研究运转；方块自身不暴露物品 / FE 能力；</li>
 *   <li>空手右键：网络模式或旧模式成型后打开研究终端界面，未成型报缺格；潜行右键只报状态；</li>
 *   <li>Create 扳手右键：只报结构状态，不打开界面也不旋转。</li>
 * </ul>
 * <p>拆控制器时把 2 格内部清单（空白卡 / 废卡）掉到世界里。
 */
public class TransistorComputerTerminalBlock extends Block implements EntityBlock {

    /** 整机正面朝向（模型正面 = north，blockstate 四向旋转）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    public TransistorComputerTerminalBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends TransistorComputerTerminalBlock> codec() {
        return simpleCodec(TransistorComputerTerminalBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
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

    // ── BE / ticker ────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ResearchTerminalBlockEntity(pos, state);
    }

    /**
     * 服务端每 tick 跑结构守卫 + 研究推进；客户端返回 {@code null}（不白跑）。
     * <p>客户端只通过 {@code getUpdateTag}（护目镜读数）与菜单数据槽看状态。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof ResearchTerminalBlockEntity terminal) {
                terminal.serverTick();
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
        if (level.getBlockEntity(pos) instanceof ResearchTerminalBlockEntity terminal) {
            terminal.scheduleStructureValidation();
        }
    }

    /**
     * 拆控制器 ⇒ 先把 2 格内部清单（空白卡 / 废卡）吐到世界里。
     * <p>判 {@code !state.is(newState.getBlock())}：只有真的换成了别的方块才掉内容。
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && level.getBlockEntity(pos) instanceof ResearchTerminalBlockEntity terminal) {
            terminal.dropContents();
            ComputerNetworkManager.unregister((net.minecraft.server.level.ServerLevel) level, pos);
            ComputerNetworkManager.markAllDirty((net.minecraft.server.level.ServerLevel) level);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── 右键：未成型报状态 / 成型开研究终端 / 扳手只报状态 ───────────────────

    /**
     * 手持 Create 扳手右键 ⇒ 只报结构状态（未成型报缺几格，成型报列数）。
     * <p>本方块<b>不</b>实现 {@code IWrenchable}（不转向），Create 扳手落到这里；
     * 返回 {@code SKIP_DEFAULT_BLOCK_INTERACTION} 放行走 Create 扳手余下的链路
     * （照 {@code LithographyControllerBlock}）。其余物品退回默认，
     * 空手仍走 {@link #useWithoutItem}。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        if (hand == InteractionHand.MAIN_HAND && ComputerMaintenanceActions.isMaintenanceItem(stack.getItem())
                && level instanceof net.minecraft.server.level.ServerLevel server
                && level.getBlockEntity(pos) instanceof ResearchTerminalBlockEntity terminal) {
            ComputerMaintenanceActions.maintainAllWithHeld(server, terminal, player, stack);
            return ItemInteractionResult.SUCCESS;
        }
        if (hand == InteractionHand.MAIN_HAND && stack.getItem() instanceof WrenchItem) {
            if (!level.isClientSide
                    && level.getBlockEntity(pos) instanceof ResearchTerminalBlockEntity terminal) {
                player.displayClientMessage(terminal.statusComponent(), false);
            }
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        return super.useItemOn(stack, state, level, pos, player, hand, hit);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        if (!(level.getBlockEntity(pos) instanceof ResearchTerminalBlockEntity terminal)) {
            return InteractionResult.PASS;
        }
        if (player.isShiftKeyDown()) {
            // 潜行右键：强制下一 tick 重扫网络 + 报摘要
            terminal.scheduleNetworkRescan();
            player.displayClientMessage(terminal.statusComponent(), false);
            return InteractionResult.SUCCESS;
        }
        if (!terminal.isStructureFormed() && !terminal.isNetworkMode()) {
            player.displayClientMessage(terminal.statusComponent(), false);
            return InteractionResult.SUCCESS;
        }
        if (player instanceof ServerPlayer serverPlayer) {
            ModMenus.openResearchTerminal(serverPlayer, terminal);
        }
        return InteractionResult.SUCCESS;
    }
}
