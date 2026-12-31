/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * <b>磁压机中控台（{@code machine_console_magnetic_press}）</b> —— 继承
 * {@link MagneticPressBlock}，追加 {@link #PALETTE}（成型材质）。
 */
public class MagneticPressConsoleBlock extends MagneticPressBlock {

    /** 成型材质（与其它中控台共用一套）。 */
    public static final EnumProperty<MachinePalette.Palette> PALETTE =
            MachinePalette.PALETTE;

    public MagneticPressConsoleBlock(Properties properties) {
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
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachineGhostRequests.request(level, pos);
    }

    @Override
    protected MapCodec<? extends MagneticPressBlock> codec() {
        return simpleCodec(MagneticPressConsoleBlock::new);
    }
}
