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
 * <b>高压导线（{@code hv_wire}）/ 特高压导线（{@code uhv_wire}）</b> ——
 * 只用于在同型连接器之间建链（设计：{@code 预览/电力连接器-20261229/design.md} §5.1）。
 *
 * <ul>
 *   <li>手持对应导线右键连接器 A → 选起点（30 秒有效）→ 右键同型连接器 B → 建链（耗 1 根）；</li>
 *   <li>对已连的两个连接器再右键 → 断开并返还 1 根；</li>
 *   <li>潜行右键连接器 → 断开该连接器全部链接并返还导线；空手右键连接器 → 报状态；</li>
 *   <li>分型：高压导线只认同 <code>hv_connector</code>，特高压导线只认同 <code>uhv_connector</code>；
 *       跨型 / 超长（24 / 48 格）/ 链接已满（6 / 4 条）都拒绝并提示，不消耗导线。</li>
 * </ul>
 */
public class PowerConnectorWireItem extends Item {

    private final PowerConnectorTier tier;

    public PowerConnectorWireItem(PowerConnectorTier tier, Properties properties) {
        super(properties);
        this.tier = tier;
    }

    /** 这根导线的电压等级。 */
    public PowerConnectorTier tier() {
        return tier;
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        if (!(level.getBlockState(pos).getBlock() instanceof PowerConnectorBlock)) {
            return InteractionResult.PASS;
        }
        Player player = context.getPlayer();
        if (player == null) {
            return InteractionResult.PASS;
        }
        if (level instanceof ServerLevel server && player instanceof ServerPlayer sp) {
            PowerConnectorInteractions.handleWireClick(server, sp, pos, tier,
                    context.getItemInHand(), context.getHand(), player.isShiftKeyDown());
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
}
