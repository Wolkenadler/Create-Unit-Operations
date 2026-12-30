/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.bootstrap.ModMachineReservedPorts;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>{@code machine_fluid_port} / {@code machine_gas_port} 的「存在性 BE」</b>
 * —— 不存状态、不 tick、不同步、不渲染。
 *
 * <h2>🔴 为什么必须有一个（哪怕什么都不做的）BE</h2>
 * 流体 / 气体能力本身全部按<b>方块</b>登记在 {@code ModBlockCapabilities}
 * （{@code registerBlock}），BE 不参与任何能力计算。但创想动力 6.0.10 的
 * {@code FluidPropagator.hasFluidCapability(BlockGetter, BlockPos, Direction)}
 * 第一句就是 {@code blockGetter.getBlockEntity(pos)}，为 {@code null} 直接返回
 * {@code false}；{@code FlowSource.FluidHandler.manageSource} 同样先取
 * {@code level.getBlockEntity(邻格)}，为 {@code null} 就停在 {@code EMPTY}。
 * ⇒ 端口没有 BE 时，Create 流体管「看起来接上了」（直管兜底把朝向端口的臂置 true），
 * 但端源恒为 {@code Blocked}、水永远流不进来（2026-12-29 实机报障「水灌不进去」的根因）。
 * 与 {@link MachineFePortBlockEntity} / {@link PortExtenderBlockEntity} 同一先例：
 * {@code machine_fe_port} 为创想附加连接器的 BE-first 检查补了存在性 BE，
 * 标准流体 / 气体口因同样的 BE-first 检查补这一颗。
 *
 * <p>🔴 <b>不要</b>补 {@code getTicker} / {@code getUpdatePacket} / {@code getUpdateTag}：
 * 那会把这一格从 0 开销变成每 tick / 每包开销，而端口没有任何自己的状态要同步。
 *
 * <p>旧存档里已经摆好的端口方块（改版前没有 BE 数据）由
 * {@code ModMachineReservedPorts#backfillBlockEntities} 在服务端区块加载后补建；
 * 新放置 / 蓝图放置的端口由 {@code LevelChunk.setBlockState} 正常创建。
 */
public class MachineReservedPortBlockEntity extends BlockEntity {

    public MachineReservedPortBlockEntity(BlockPos pos, BlockState state) {
        this(ModMachineReservedPorts.BE.get(), pos, state);
    }

    public MachineReservedPortBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }
}
