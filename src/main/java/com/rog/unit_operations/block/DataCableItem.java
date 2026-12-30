/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;

/**
 * <b>数据线（{@code data_cable}）</b> —— 用于连接数据接线柱（{@code unit_operations:data_connector}）。
 *
 * <ul>
 *   <li>手持右键接线柱 A → 选起点（30 秒有效）→ 右键接线柱 B → 建 Links（耗 1 根）；</li>
 *   <li>对已连两柱再右键 → 断开并返还 1 根；</li>
 *   <li>空手 / 手持数据线潜行右键接线柱 → 断开该柱全部链接并逐条返还；</li>
 *   <li>空手右键接线柱 → 报链接数 / 对端；</li>
 *   <li>只认我方数据接线柱；不当作 FE 线；其它物品 / 方块交互不受影响。</li>
 * </ul>
 */
public class DataCableItem extends Item {

    public DataCableItem(Properties properties) {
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
