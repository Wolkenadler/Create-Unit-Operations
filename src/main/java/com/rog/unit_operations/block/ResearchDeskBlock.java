/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.ComputerNetworkManager;
import com.rog.unit_operations.blockentity.ResearchDeskBlockEntity;
import com.rog.unit_operations.menu.ModMenus;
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
import net.minecraft.world.level.BlockGetter;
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
 * <b>{@code research_desk} —— 木质研究桌（前期单方块研究终端）</b>。
 *
 * <ul>
 *   <li>单方块 1×1×1：{@code facing} 水平四向（正面 = 抽屉面，放下时朝玩家）；</li>
 *   <li>BE = {@link ResearchDeskBlockEntity}（{@code ResearchTerminalHost}，不是多方块）；</li>
 *   <li>空手右键：打开全屏研究界面（木质主题）；潜行右键：聊天栏报状态；</li>
 *   <li>Create 扳手右键：只报状态不旋转；戴护目镜只读（BE 实现 IHaveGoggleInformation）；</li>
 *   <li>静态模型（RenderShape.MODEL，无 BER）；自掉 1 个（无内部物品）。</li>
 * </ul>
 */
public class ResearchDeskBlock extends Block implements EntityBlock {

    /** 正面朝向（模型正面 = north，blockstate 四向旋转）。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    public ResearchDeskBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected MapCodec<? extends ResearchDeskBlock> codec() {
        return simpleCodec(ResearchDeskBlock::new);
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

    /** 轮廓与碰撞都是满格 16³（与单个 16³ element 模型一致）。 */
    private static final VoxelShape SHAPE = Shapes.block();

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                               CollisionContext context) {
        return SHAPE;
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return SHAPE;
    }

    // ── BE / ticker ────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ResearchDeskBlockEntity(pos, state);
    }

    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof ResearchDeskBlockEntity desk) {
                desk.serverTick();
            }
        };
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && level instanceof ServerLevel server) {
            ComputerNetworkManager.unregister(server, pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    // ── 右键：开界面 / 报状态 / 扳手只报状态 ─────────────────────────────────

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        if (hand == InteractionHand.MAIN_HAND && stack.getItem() instanceof WrenchItem) {
            if (!level.isClientSide
                    && level.getBlockEntity(pos) instanceof ResearchDeskBlockEntity desk) {
                player.displayClientMessage(desk.statusComponent(), false);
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
        if (!(level.getBlockEntity(pos) instanceof ResearchDeskBlockEntity desk)) {
            return InteractionResult.PASS;
        }
        if (player.isShiftKeyDown()) {
            player.displayClientMessage(desk.statusComponent(), false);
            return InteractionResult.SUCCESS;
        }
        if (player instanceof ServerPlayer serverPlayer) {
            ModMenus.openResearchTerminal(serverPlayer, desk,
                    Component.translatable("block.unit_operations.research_desk"));
        }
        return InteractionResult.SUCCESS;
    }
}
