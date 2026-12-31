/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;

/**
 * <b>高压 / 特高压导线轴</b>（{@code hv_wire_spool} / {@code uhv_wire_spool}）——
 * 2026-12-31 按用户“导线也借用线轴合成对应线轴后才能连接”实装；
 * 语义照 Create Addition 线轴（{@code createaddition:spool} 为空线轴）。
 *
 * <ul>
 *   <li>手持<b>已装线轴</b>（本类）右键同型连接器 A → 选起点 → 右键同型连接器 B →
 *       建链成功：生存模式消耗 1 个已装线轴并返还 1 个 {@code createaddition:spool} 空线轴
 *       （背包满则掉在连接器处）；创造模式不消耗、不返空轴；</li>
 *   <li>单次一对一：建链成功后清起点，不再顺延；</li>
 *   <li>手持<b>空线轴</b>（{@code createaddition:spool}）右键两已连端点 → 断链并返还对应
 *       已装导线轴；潜行 + 右键（空手 / 空线轴 / 已装线轴任一）→ 拆该点全部并逐条返还。
 *       空线轴的右键入口在 {@link PowerConnectorBlock#useItemOn}（Create Addition 的空轴
 *       物品不归我们改）。</li>
 *   <li>旧 {@code hv_wire} / {@code uhv_wire} 降为中间件，不再直接建链
 *       （{@link PowerConnectorWireItem} 不覆写 {@code useOn}）。</li>
 * </ul>
 */
public class PowerConnectorSpoolItem extends Item {

    /** Create Addition 空线轴物品 id（连接成功返还 / 空轴拆链用）。 */
    public static final ResourceLocation EMPTY_SPOOL_ID =
            ResourceLocation.fromNamespaceAndPath("createaddition", "spool");

    private final PowerConnectorTier tier;

    public PowerConnectorSpoolItem(PowerConnectorTier tier, Properties properties) {
        super(properties);
        this.tier = tier;
    }

    /** 这个线轴的电压等级。 */
    public PowerConnectorTier tier() {
        return this.tier;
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
            PowerConnectorInteractions.handleWireClick(server, sp, pos, this.tier,
                    context.getItemInHand(), context.getHand(), player.isShiftKeyDown());
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    /** @return {@code stack} 是不是 Create Addition 的空线轴（{@code createaddition:spool}） */
    public static boolean isEmptySpool(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        Item empty = BuiltInRegistries.ITEM.get(EMPTY_SPOOL_ID);
        return empty != null && stack.is(empty);
    }

    /** @return 一个新的空线轴栈（{@code createaddition:spool} ×1）；扩展缺失时为空栈 */
    public static ItemStack emptySpoolStack() {
        Item empty = BuiltInRegistries.ITEM.get(EMPTY_SPOOL_ID);
        return empty == null ? ItemStack.EMPTY : new ItemStack(empty);
    }

    /**
     * 给玩家 1 个空线轴（建链成功消费已装线轴后的返还）。
     *
     * @param level  服务端世界
     * @param player 玩家
     * @param pos    连接器坐标（背包满时掉落在此处）
     */
    public static void returnEmptySpool(ServerLevel level, ServerPlayer player, BlockPos pos) {
        ItemStack empty = emptySpoolStack();
        if (empty.isEmpty()) {
            return;
        }
        if (!player.getInventory().add(empty)) {
            net.minecraft.world.level.block.Block.popResource(level, pos, empty);
        }
    }
}
