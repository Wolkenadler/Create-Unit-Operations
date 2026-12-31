/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.MachineStressPortBlock;
import com.rog.unit_operations.bootstrap.ModMachinePorts;
import com.rog.unit_operations.multiblock.MachinePortPlacement;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.simibubi.create.content.kinetics.KineticNetwork;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>{@code machine_stress_port} 的 BE</b> —— 机器应力账的唯一落点。
 *
 * <h2>🔴 为什么应力值要「反查控制器」而不是写死在端口里</h2>
 * 同一支端口方块要给所有机器用；不同机器的应力不同。写死一个常量会导致
 * 加第二台机器时必须复制一支端口 BE（或改这个文件），端口就不再通用。
 * 本类在 {@link #calculateStressApplied()} 里用布局反查控制器，取
 * {@link MultiblockController#stressApplied()} —— 数值的唯一真值留在各机器自己身上。
 *
 * <h2>🔴 找不到控制器 ⇒ 0</h2>
 * 孤立的应力端口（放歪了 / 控制器被拆）不应在网络上白吃应力。返回 0 让它
 * 只是一个「空轴」，玩家看到转速但机器不工作，符合「结构不完整 ⇒ 不加工」。
 */
public class MachineStressPortBlockEntity extends KineticBlockEntity {

    public MachineStressPortBlockEntity(BlockPos pos, BlockState state) {
        this(ModMachinePorts.STRESS_BE.get(), pos, state);
    }

    public MachineStressPortBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    /**
     * 应力记在端口网络上；具体 SU 问控制器。
     * <p>🔴 必须防 {@code level == null}：BE 在极早期（注册 / 读档）可能还没有世界。
     */
    @Override
    public float calculateStressApplied() {
        float r = 0.0F;
        if (this.level != null) {
            // 用端口自己的 FACING + 角色做一次减法反查（与 hasShaftTowards 同口径）：
            // 放反 / 朝向不符的应力口不能向控制器记 SU，也不会被相邻同型机器误命中。
            BlockState state = getBlockState();
            MachinePortPlacement.Found found = state.hasProperty(MachineStressPortBlock.FACING)
                    ? MachinePortPlacement.findControllerByFacing(this.level, this.worldPosition,
                            MachineRole.STRESS, state.getValue(MachineStressPortBlock.FACING))
                    : null;
            if (found != null && found.controller().usesStress()) {
                // 2026-12-29 GAP-3：不吃应力的控制器（纯 FE 工位 / 电解池）⇒ 0 SU。
                r = found.controller().stressApplied();
            }
        }
        // 🔴 与基类 KineticBlockEntity.calculateStressApplied 同口径：把结果写回
        //    protected lastStressApplied（存档 "AddedStress" 读的是它）。不写回 ⇒ 存档
        //    恒 0，重载后旧应力扣不掉、新值再加 = 重复计入。所有返回路径（含 0）都写。
        this.lastStressApplied = r;
        return r;
    }

    /**
     * <b>运行中应力变化时立即刷新 Create 应力网络</b>（化学池在启动 / 完成 / 拆机 /
     * 成型态变化时调）。
     *
     * <p>🔴 {@link #calculateStressApplied()} 平时只在端口加入网络 / 网络重建时被问一次；
     * 化学池的占用随配方（{@code recipe.stress()}）动态变化，不主动刷新就会「打开配方了
     * 网络却还以为占用 0」。{@code getOrCreateNetwork()} 在尚未联网时返回 null，必须判空。
     */
    public void refreshStress() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        KineticNetwork network = getOrCreateNetwork();
        if (network != null) {
            network.updateStressFor(this, calculateStressApplied());
        }
    }
}
