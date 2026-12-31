/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.bootstrap.ModPortExtender;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>{@code port_extender} 的「存在性 BE」</b> —— 不存状态、不 tick、不同步、不渲染。
 *
 * <p>唯一作用：让 {@code level.getBlockEntity(pos) != null}，从而让创想附加连接器的
 * {@code ConnectorMode.test} 能走到能力查询那一步（根因与
 * {@link MachineFePortBlockEntity} / {@link FePortBlockEntity} 完全相同）。
 * 拓展接口的四类能力全部按<b>方块</b>登记在
 * {@code ModBlockCapabilities}，BE 不参与任何能力计算。
 *
 * <p>🔴 <b>不要</b>补 {@code getTicker} / {@code getUpdatePacket} / {@code getUpdateTag}：
 * 那会把这一格从 0 开销变成每 tick / 每包开销，而拓展接口没有任何自己的状态要同步。
 */
public class PortExtenderBlockEntity extends BlockEntity {

    public PortExtenderBlockEntity(BlockPos pos, BlockState state) {
        this(ModPortExtender.BE.get(), pos, state);
    }

    public PortExtenderBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }
}
