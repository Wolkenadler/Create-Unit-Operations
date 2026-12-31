/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;

/**
 * <b>数据线轴</b>（{@code data_cable_spool}）—— 2026-12-31 按用户“数据线也是统一成合成线轴”
 * 实装；语义照 Create Addition 线轴（{@code createaddition:spool} 为空线轴）。
 *
 * <ul>
 *   <li>手持本线轴右键数据接线柱 A → 选起点 → 右键接线柱 B → 只建立 A-B 一条链接
 *       （<b>点对点</b>），生存模式消耗 1 个数据线轴并返还 1 个 {@code createaddition:spool}
 *       空线轴（背包满则掉在接线柱处）；创造模式不消耗、不返空轴；</li>
 *   <li>建链成功后清起点，<b>不再顺延</b>到 B（下一次需重新选点）；</li>
 *   <li>手持空线轴右键已连两柱 → 断链并返还 1 个数据线轴；潜行右键（空手 / 空线轴 /
 *       本线轴任一）→ 拆该柱全部并逐条返还数据线轴；空手右键报状态；</li>
 *   <li>旧 {@code data_cable} 降为中间件，不再直接连线（{@link DataCableItem} 不覆写
 *       {@code useOn}）。空线轴右键接线柱的入口在
 *       {@code bootstrap.ComputerNetworkEvents#onRightClickBlock}。</li>
 * </ul>
 */
public class DataCableSpoolItem extends Item {

    public DataCableSpoolItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        if (!ComputerCableInteractions.isConnector(level, pos)) {
            return InteractionResult.PASS;
        }
        Player player = context.getPlayer();
        if (level.isClientSide || player == null) {
            return InteractionResult.SUCCESS;
        }
        if (player instanceof ServerPlayer sp && level instanceof ServerLevel sl) {
            boolean handled = ComputerCableInteractions.handleConnectorClick(sl, sp, pos,
                    context.getItemInHand(), context.getHand(), player.isShiftKeyDown());
            if (handled) {
                return InteractionResult.sidedSuccess(false);
            }
        }
        return InteractionResult.PASS;
    }
}
