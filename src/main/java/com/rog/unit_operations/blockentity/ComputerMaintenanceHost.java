/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;

/**
 * <b>计算设备新架构 v6 · 维护 / 更换界面宿主接口</b>。
 *
 * <p>终端 BE（晶体管终端 / 小型机终端）都实现本接口：
 * 网络模式列出组件内每个 {@code computer_cabinet_cpu}（每柜 = 1 个维护单元）；
 * 旧版固定模式折算成 CPU 计算单元（晶体管 4 组、小型机 8 组）。
 * 其它 5 种柜机（存储/电源/散热/磁带/读卡）不需要维护、不进列表。
 */
public interface ComputerMaintenanceHost {

    /** 宿主方块位置（打开菜单 / stillValid 用）。 */
    BlockPos getBlockPos();

    /** 菜单是否仍然有效（距离 / 方块还在）。 */
    boolean stillValid(Player player);

    /** 维护单元总数（计算柜数量；旧模式为折算单元数）。 */
    int maintenanceUnitCount();

    /** 第 {@code index} 个维护单元（越界返回 null）。 */
    MaintenanceUnit maintenanceUnit(int index);

    /**
     * 服务端：把第 {@code index} 个维护单元寿命回满（不计物品消耗 —— 消耗由调用方先做）。
     *
     * @return 是否成功
     */
    boolean restoreMaintenanceUnit(int index);

    /** 让终端立即重算网络快照 / 同步客户端。 */
    void markMaintenanceDirty();

    /** 维护菜单按钮：{@code 0..63} 单个更换（全局单元下标）；{@code 64} 全部更换。 */
    boolean handleMaintenanceButton(Player player, int buttonId);

    /** 终端档位（{@code ComputerTerminalTier.KIND_*}：小型机 T1 = 0，晶体管 T2 = 1）；仅用于界面主题。 */
    default int tierKind() {
        return 0;
    }

    /**
     * 一个维护单元的信息。
     *
     * @param itemKind   维护物品代码（{@code ComputerMaintenance.ITEM_TRANSISTOR} / {@code ITEM_KIT}）
     * @param itemCount  每柜消耗数量
     * @param durability 寿命 0..100
     * @param pos        计算柜方块坐标；旧版固定模式折算单元为 null
     */
    record MaintenanceUnit(int itemKind, int itemCount, float durability, BlockPos pos) {
    }
}
