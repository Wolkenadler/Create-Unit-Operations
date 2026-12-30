/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.SortingTableBlockEntity;
import com.rog.unit_operations.menu.ModMenus;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * <b>分选机中控台（{@code machine_console_sorting_table}）</b> —— 继承
 * {@link SortingTableBlock}，追加 {@link #PALETTE}（成型材质）。
 */
public class SortingConsoleBlock extends SortingTableBlock {

    /** 成型材质（与其它中控台共用一套）。 */
    public static final EnumProperty<MachinePalette.Palette> PALETTE =
            MachinePalette.PALETTE;

    public SortingConsoleBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState()
                .setValue(FACING, Direction.NORTH)
                .setValue(PALETTE, MachinePalette.Palette.DEFAULT));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(PALETTE);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState()
                .setValue(FACING, context.getHorizontalDirection().getOpposite())
                .setValue(PALETTE, MachinePalette.Palette.DEFAULT);
    }

    /**
     * <b>放下中控台 ⇒ 登记一次虚影请求</b>（公共侧只入队，客户端类负责画）。
     * <p>⚠️ 客户端不触发 {@code onPlace}（见 {@code MachineConsoleBlock#onPlace} 的说明），
     * 真正可靠的触发在 {@code MachineGhostClient} 的 10 tick 兜底扫描。
     */
    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachineGhostRequests.request(level, pos);
    }

    @Override
    protected MapCodec<? extends SortingTableBlock> codec() {
        return simpleCodec(SortingConsoleBlock::new);
    }

    /**
     * 空手右键中控台 ⇒ 开分选摇床面板（服务端开；客户端只回成功）。
     * <p>🔴 持扳手 / 拿着物品 ⇒ 让路（PASS）⇒ 扳手转向与放方块不受影响。
     */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (GasWrenchGestures.holdsWrench(player) || !player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide && player instanceof ServerPlayer serverPlayer
                && level.getBlockEntity(pos) instanceof SortingTableBlockEntity table) {
            ModMenus.openSortingTable(serverPlayer, table);
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
}
