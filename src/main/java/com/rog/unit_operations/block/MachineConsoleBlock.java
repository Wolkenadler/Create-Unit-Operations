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
 * <b>固定工位中控台（{@code machine_console_<station>}）</b> —— 一块 16×16×16 方块，
 * 一台机器一个 block id / item，服务 19 个 {@link StationKind} 工位。
 * blockstate = {@code FACING × PALETTE} 12 变体；成型时由
 * {@code ProcessStationBlockEntity.applyPalette} 刷成 clean / steel，拆解恢复 neutral。
 */
public class MachineConsoleBlock extends ProcessStationBlock {

    /** 成型材质 palette（neutral / clean / steel）。 */
    public static final EnumProperty<MachinePalette.Palette> PALETTE =
            MachinePalette.PALETTE;

    /** 本中控台固定的工位种类。 */
    private final StationKind kind;

    /**
     * @param properties 方块属性
     * @param kind       该中控台对应的工位（固定，不随状态变化）
     */
    public MachineConsoleBlock(Properties properties, StationKind kind) {
        super(properties, kind);
        this.kind = kind;
        registerDefaultState(defaultBlockState()
                .setValue(FACING, Direction.NORTH)
                .setValue(PALETTE, MachinePalette.Palette.DEFAULT));
    }

    @Override
    public StationKind kind(BlockState state) {
        return this.kind;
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
     * <b>放下中控台 ⇒ 登记一次「请显示这台机器的虚影」请求</b>。
     *
     * <p>🔴 本方法在客户端<b>不会</b>被原版调用（{@code LevelChunk#setBlockState}
     * 把 {@code onPlace} 放在 {@code !isClientSide} 分支里）。这里的调用属于
     * 「公共侧契约 + 未来可能出现的客户端放置路径」；真正可靠的触发是
     * {@code MachineGhostClient} 每 10 tick 的客户端兜底扫描。
     */
    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachineGhostRequests.request(level, pos);
    }

    @Override
    protected MapCodec<? extends ProcessStationBlock> codec() {
        return simpleCodec(properties -> new MachineConsoleBlock(properties, this.kind));
    }
}
