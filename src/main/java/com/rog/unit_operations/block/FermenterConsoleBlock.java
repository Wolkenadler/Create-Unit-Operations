/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.FermenterMachineBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>发酵浸取罐中控台（{@code machine_console_fermenter}）</b> —— 复用
 * {@link GasMachineConsoleBlock} 的朝向 / palette / 扳手 / 交互 / 拆机逻辑，
 * 只把 BE 换成独立注册的 {@link FermenterMachineBlockEntity}（自属 BE 类型
 * {@code unit_operations:fermenter_machine}）。
 *
 * <p>独立注册的原因（2026-12-31 并发协调）：发酵浸取罐由独立一路接入，以自包含的
 * 新类落盘，不并入共享的 {@code gas_machine} BE 类型与 {@code ModGasMachines} 清单。
 * 能力（物品 / 流体 / FE）全部经标准端口反查控制器，只认 {@code GasMachineBlockEntity}
 * 类型（本 BE 继承之），不依赖具体 BE 类型注册项。
 */
public class FermenterConsoleBlock extends GasMachineConsoleBlock {

    /**
     * @param properties 方块属性（与其它中控台同一口径）
     * @param machineId  机器 id（固定 {@code fermenter}，= {@code MachineSpecs.byId} 的键）
     */
    public FermenterConsoleBlock(Properties properties, String machineId) {
        super(properties, machineId);
    }

    @Override
    protected MapCodec<? extends GasMachineConsoleBlock> codec() {
        return simpleCodec(properties -> new FermenterConsoleBlock(properties, this.machineId()));
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new FermenterMachineBlockEntity(pos, state);
    }
}
