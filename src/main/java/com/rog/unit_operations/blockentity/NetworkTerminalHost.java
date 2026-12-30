/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.research.ResearchMachine;

import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * <b>计算设备新架构 v6 · 网络终端宿主接口</b> —— 晶体管终端 / 小型机终端两个 BE
 * 共用同一套网络快照（{@link TerminalNetworkState}）与事件驱动重算 / 驱动租约。
 */
public interface NetworkTerminalHost extends ResearchTerminalHost {

    /** 通知本终端：下一 tick 重算网络组件。 */
    void scheduleNetworkRescan();

    /** 当前网络模式（哨兵未命中）还是旧固定多方块模式。 */
    @Override
    boolean isNetworkMode();

    /** 当前是否具备驱动共享研究队列的条件（旧模式 = 成型；网络模式 = 组件可运行）。 */
    boolean isDriveReady();

    /** 本终端的网络快照（服务端实时；客户端为上次同步/空）。 */
    TerminalNetworkState networkState();

    /** 本终端使用的引擎实例。 */
    ResearchMachine machineForNetwork();

    /** 本终端的 2 格内部清单（空白卡 / 废卡）。 */
    ItemStackHandler cardItemsForNetwork();

    /** 维护后 / 灯变色后通知终端标脏（重算 + 同步）。 */
    void markMaintenanceDirty();

    /** 旧版固定模式计算单元寿命数组（网络模式不使用）。 */
    float[] oldCpuDurability();
}
