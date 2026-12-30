/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;

/**
 * <b>研究终端界面宿主接口</b> —— 「晶体管计算机终端」与「1980 年代小型机终端」
 * 共用同一份 420×236 研究终端界面（{@code ResearchTerminalMenu} /
 * {@code ResearchTerminalScreen}）与同一份世界共享研究进度。
 *
 * <p>菜单只认这个接口：{@link #getCount()} / {@link #get(int)} / {@link #set(int, int)}
 * 来自 {@link ContainerData}（37 项数据同步）；{@link #handleMenuButton(int)} 处理
 * 入队 / 移出按钮；{@link #stillValid(Player)} 决定菜单还该不该开着。
 */
public interface ResearchTerminalHost extends ContainerData {

    /** 宿主方块位置（打开菜单时写进缓冲区）。 */
    BlockPos getBlockPos();

    /** 菜单是否仍然有效（距离 / 方块还在）。 */
    boolean stillValid(Player player);

    /** 界面按钮（{@code 0..32} 入队 / {@code 64..96} 移出）。 */
    boolean handleMenuButton(int buttonId);

    /**
     * 带玩家参数的界面按钮（木质研究桌需要扣 / 退该玩家背包的空白卡与废卡）。
     * <p>默认转旧方法 ⇒ 晶体管 / 小型机零改动。
     */
    default boolean handleMenuButton(Player player, int buttonId) {
        return handleMenuButton(buttonId);
    }

    /**
     * 当前是否具备驱动共享研究队列的条件（驱动租约用；晶体管 / 小型机在 {@code NetworkTerminalHost}
     * 里按结构 / 网络可运行判定，研究桌恒为 true）。默认 false。
     */
    default boolean isDriveReady() {
        return false;
    }

    /** 界面宿主类别：0 = 计算终端（晶体管 / 小型机），1 = 木质研究桌（全屏木质主题）。 */
    default int hostKind() {
        return 0;
    }

    /** 是否处于「计算设备新架构 v6」网络模式（邻接簇 + 数据线）；旧固定模式返回 false。 */
    default boolean isNetworkMode() {
        return false;
    }

    /** 本终端是否认领该坐标的机柜（读卡柜能力 / 机柜护目镜用）。 */
    default boolean ownsCabinet(BlockPos pos) {
        return false;
    }

    /** 终端档位（{@code ComputerTerminalTier.KIND_*}）：小型机 T1 = 0，晶体管 T2 = 1。 */
    default int tierKind() {
        return 0;
    }
}
