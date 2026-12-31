/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.bootstrap.ModFermentMachines;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>发酵浸取罐中控台 BE</b> —— 直接继承 {@link GasMachineBlockEntity}，复用全部
 * 结构校验 / 配方匹配（{@code unit_operations:machine_recipe}）/ 液体输入罐 / 物品槽 /
 * FE 蓄电 / 应力 / 状态机 / 面板菜单逻辑；只做两件事：
 * <ul>
 *   <li>绑定自己的 BE 类型 {@code unit_operations:fermenter_machine}；</li>
 *   <li>{@link #machineId()} 固定返回 {@code "fermenter"}（不依赖共享的
 *       {@code GasMachineBalance.machineIdForBlockPath} 映射表）。</li>
 * </ul>
 * <p>端口能力（ITEM_IN / ITEM_OUT / FLUID_IN / FE）经 {@code MachinePortPlacement} 反查
 * 到本 BE（{@code instanceof GasMachineBlockEntity} 成立）后照常暴露。
 */
public class FermenterMachineBlockEntity extends GasMachineBlockEntity {

    public FermenterMachineBlockEntity(BlockPos pos, BlockState state) {
        super(ModFermentMachines.BE.get(), pos, state);
    }

    @Override
    public String machineId() {
        return ModFermentMachines.MACHINE_ID;
    }
}
