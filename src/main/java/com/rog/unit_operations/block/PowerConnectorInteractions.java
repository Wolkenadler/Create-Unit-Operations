/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.List;

import com.rog.unit_operations.blockentity.PowerConnectorBlockEntity;
import com.rog.unit_operations.bootstrap.ModPowerConnectors;
import com.rog.unit_operations.network.PowerConnectorWireSync;
import com.rog.unit_operations.research.PowerConnectorLinks;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>高压 / 特高压连接器的交互（建链 / 断链 / 拆链 / 状态）</b> ——
 * 设计：{@code 预览/电力连接器-20261229/design.md} §5.1 建链规则 / §7 状态与异常。
 *
 * <p>建链校验全走纯函数 {@link PowerConnectorRules#checkLink}（自测可直接断言）；
 * 本类只负责读存档、改链接表、发包同步、提示消息与掉落返还。
 * <p>🔴 <b>单次一对一</b>：一次「选点 → 右键目标」只在所选 A、B 两连接器之间建立这一对链接
 * （耗 1 个已装导线轴），建链成功后立即清除起点（{@code clearStart}），<b>不再</b>把起点顺延到目标、
 * 不自动连锁；要再接下一对必须重新选点。每端 {@link PowerConnectorTier#maxLinks()} 额度保留。
 *
 * <h2>🔴 线轴化（2026-12-31）</h2>
 * <ul>
 *   <li><b>已装导线轴</b>（{@link PowerConnectorSpoolItem}：{@code hv_wire_spool} / {@code uhv_wire_spool}）
 *       负责建链：生存模式成功时消耗 1 个并返还 1 个 {@code createaddition:spool} 空线轴
 *       （背包满掉在连接器处）；创造模式不消耗、不返空轴；</li>
 *   <li><b>空线轴</b>（{@code createaddition:spool}）负责拆链：右键两已连端点 → 断开该条链接并
 *       返还对应等级的已装导线轴；未连接 → 提示“无链接”并清起点；第一下仍是选起点（30 秒有效）；</li>
 *   <li><b>潜行 + 右键</b>（空手 / 空线轴 / 已装线轴任一）→ 拆该连接器全部链接并逐条返还已装导线轴；</li>
 *   <li><b>空手右键</b>状态查询不变；旧 {@code hv_wire} / {@code uhv_wire} 为中间件，不再触发建链。</li>
 * </ul>
 */
public final class PowerConnectorInteractions {

    private PowerConnectorInteractions() {
    }

    private static final String K_POS = "uo_power_connector_start_pos";
    private static final String K_TIER = "uo_power_connector_start_tier";
    private static final String K_DIM = "uo_power_connector_start_dim";
    private static final String K_TIME = "uo_power_connector_start_time";
    /** 起点有效时长（刻）= 30 秒。 */
    private static final int START_TTL_TICKS = 600;

    /** 连接器方块显示名（按等级）。 */
    private static Component blockName(PowerConnectorTier tier) {
        return Component.translatable(tier == PowerConnectorTier.UHV
                ? "block.unit_operations.uhv_connector" : "block.unit_operations.hv_connector");
    }

    /** 已装导线轴物品显示名（按等级；消息 key 名沿用，参数改为线轴名）。 */
    private static Component spoolName(PowerConnectorTier tier) {
        return Component.translatable(tier == PowerConnectorTier.UHV
                ? "item.unit_operations.uhv_wire_spool" : "item.unit_operations.hv_wire_spool");
    }

    // ── 起点（玩家持久数据）────────────────────────────────────────────────

    private static BlockPos readStart(ServerLevel level, ServerPlayer player) {
        CompoundTag pd = player.getPersistentData();
        if (!pd.contains(K_POS)) {
            return null;
        }
        String dim = pd.getString(K_DIM);
        if (!level.dimension().location().toString().equals(dim)) {
            clearStart(player);
            return null;
        }
        long t0 = pd.getLong(K_TIME);
        if (level.getGameTime() - t0 > START_TTL_TICKS) {
            clearStart(player);
            return null;
        }
        long v = pd.getLong(K_POS);
        return BlockPos.of(v);
    }

    private static void writeStart(ServerLevel level, ServerPlayer player, BlockPos pos, PowerConnectorTier tier) {
        CompoundTag pd = player.getPersistentData();
        pd.putLong(K_POS, pos.asLong());
        pd.putString(K_TIER, tier.id());
        pd.putString(K_DIM, level.dimension().location().toString());
        pd.putLong(K_TIME, level.getGameTime());
    }

    private static void clearStart(ServerPlayer player) {
        CompoundTag pd = player.getPersistentData();
        pd.remove(K_POS);
        pd.remove(K_TIER);
        pd.remove(K_DIM);
        pd.remove(K_TIME);
    }

    // ── 手持已装导线轴右键连接器 ─────────────────────────────────────────────

    /**
     * 手持<b>已装导线轴</b>右键连接器：选起点 / 建链 / 断链 / 潜行拆全部。
     *
     * @param level    服务端世界
     * @param player   玩家
     * @param pos      被右键的连接器坐标
     * @param wireTier 手持导线轴的等级
     * @param held     手持物品栈（建链成功耗 1 个已装线轴）
     * @param hand     手
     * @param sneaking 是否潜行（潜行 = 拆除该连接器全部链接并返还）
     * @return 是否已处理（false = 不是连接器，交回原版）
     */
    public static boolean handleWireClick(ServerLevel level, ServerPlayer player, BlockPos pos,
                                          PowerConnectorTier wireTier, ItemStack held, InteractionHand hand,
                                          boolean sneaking) {
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof PowerConnectorBlock target)) {
            return false;
        }
        PowerConnectorTier targetTier = target.tier();
        if (sneaking) {
            clearStart(player);
            cutAllAndRefund(level, pos, player);
            return true;
        }
        PowerConnectorLinks data = PowerConnectorLinks.get(level);
        // 分型：导线必须与所点连接器同型
        if (wireTier != targetTier) {
            clearStart(player);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.rejected.type_mismatch",
                    spoolName(wireTier), blockName(targetTier)), true);
            return true;
        }
        BlockPos start = readStart(level, player);
        if (start == null) {
            writeStart(level, player, pos, targetTier);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.start_selected",
                    pos.getX(), pos.getY(), pos.getZ(), blockName(targetTier), START_TTL_TICKS / 20), true);
            return true;
        }
        if (start.equals(pos)) {
            clearStart(player);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.start_cancelled"), true);
            return true;
        }
        BlockState sst = level.getBlockState(start);
        if (!(sst.getBlock() instanceof PowerConnectorBlock startBlock) || startBlock.tier() != targetTier) {
            clearStart(player);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.invalid_start"), true);
            return true;
        }
        // 已连两格再右键 → 断开并返还 1 个对应等级的已装导线轴（仍保留旧便利口径）。
        PowerConnectorLinks.Link existing = data.linkBetween(start, pos);
        if (existing != null) {
            data.removeLink(start, pos);
            clearStart(player);
            giveOrDrop(level, player, pos, new ItemStack(ModPowerConnectors.spoolItem(existing.tier())));
            PowerConnectorWireSync.broadcast(level);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.disconnected", spoolName(existing.tier())), true);
            return true;
        }
        double dist = PowerConnectorRules.distance(start.getX(), start.getY(), start.getZ(),
                pos.getX(), pos.getY(), pos.getZ());
        PowerConnectorRules.Reject reject = PowerConnectorRules.checkLink(wireTier.id(), startBlock.tier().id(),
                targetTier.id(), dist, data.degreeOf(start), data.degreeOf(pos), start.equals(pos));
        switch (reject) {
            case SELF -> {
                clearStart(player);
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.power_connector.rejected.self"), true);
            }
            case TYPE_MISMATCH -> {
                clearStart(player);
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.power_connector.rejected.type_mismatch",
                        spoolName(wireTier), blockName(targetTier)), true);
            }
            case TOO_LONG -> player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.rejected.too_long",
                    String.format("%.1f", dist), targetTier.maxLength()), true);
            case LINKS_FULL -> player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.rejected.links_full",
                    targetTier.maxLinks(), targetTier.maxLinks()), true);
            case OK -> {
                data.addLink(start, pos, wireTier);
                if (!player.isCreative()) {
                    held.shrink(1);
                    // 返还 Create Addition 空线轴（createaddition:spool）；背包满掉在连接器处。
                    PowerConnectorSpoolItem.returnEmptySpool(level, player, pos);
                }
                PowerConnectorWireSync.broadcast(level);
                // 单次一对一：只建立所选 A、B 之间这一对链接；建链后清除起点，
                // 不再顺延到目标 / 不自动连锁（下一次连接需重新选点）。
                clearStart(player);
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.power_connector.connected",
                        spoolName(wireTier)), true);
            }
            default -> {
            }
        }
        return true;
    }

    // ── 手持空线轴右键连接器 ────────────────────────────────────────────────

    /**
     * 手持<b>空线轴</b>（{@code createaddition:spool}）右键连接器：
     * 潜行 → 拆该点全部；否则选起点（30 秒）→ 右键已连端点 → 断开该 link 并返还对应等级的
     * 已装导线轴；两点未连接 → 提示“无链接”并清起点。
     *
     * @param level    服务端世界
     * @param player   玩家
     * @param pos      被右键的连接器坐标
     * @param sneaking 是否潜行
     * @return 是否已处理（false = 不是连接器，交回原版）
     */
    public static boolean handleEmptySpoolClick(ServerLevel level, ServerPlayer player,
                                                BlockPos pos, boolean sneaking) {
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof PowerConnectorBlock target)) {
            return false;
        }
        if (sneaking) {
            clearStart(player);
            cutAllAndRefund(level, pos, player);
            return true;
        }
        PowerConnectorLinks data = PowerConnectorLinks.get(level);
        BlockPos start = readStart(level, player);
        if (start == null) {
            writeStart(level, player, pos, target.tier());
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.start_selected",
                    pos.getX(), pos.getY(), pos.getZ(), blockName(target.tier()), START_TTL_TICKS / 20), true);
            return true;
        }
        if (start.equals(pos)) {
            clearStart(player);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.start_cancelled"), true);
            return true;
        }
        PowerConnectorLinks.Link link = data.linkBetween(start, pos);
        if (link != null) {
            data.removeLink(start, pos);
            clearStart(player);
            giveOrDrop(level, player, pos, new ItemStack(ModPowerConnectors.spoolItem(link.tier())));
            PowerConnectorWireSync.broadcast(level);
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.disconnected", spoolName(link.tier())), true);
            return true;
        }
        // 两点之间没有链接：提示“无链接”并清起点。
        clearStart(player);
        player.displayClientMessage(Component.translatable(
                "message.unit_operations.power_connector.no_links"), true);
        return true;
    }

    // ── 空手右键连接器 ──────────────────────────────────────────────────────

    /**
     * 空手右键连接器：潜行 = 拆除全部链接并返还；否则报状态
     * （电压等级 · 额定 · 状态 · 当前 FE/t · 链接数）。
     */
    public static void handleEmptyClick(ServerLevel level, ServerPlayer player, BlockPos pos, boolean sneaking) {
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof PowerConnectorBlock block)) {
            return;
        }
        if (sneaking) {
            clearStart(player);
            cutAllAndRefund(level, pos, player);
            return;
        }
        PowerConnectorTier tier = block.tier();
        PowerConnectorLinks data = PowerConnectorLinks.get(level);
        PowerConnectorBlockEntity be = level.getBlockEntity(pos) instanceof PowerConnectorBlockEntity c ? c : null;
        PowerConnectorRules.State st = be == null ? PowerConnectorRules.State.UNLINKED : be.lastState();
        int flow = be == null ? 0 : be.lastFlow();
        player.displayClientMessage(Component.translatable(
                "message.unit_operations.power_connector.status",
                blockName(tier), tier.rated(), tier.maxLength(), tier.maxLinks(),
                Component.translatable(PowerConnectorBlockEntity.stateKey(st)),
                flow, data.degreeOf(pos), tier.maxLinks()), false);
    }

    // ── 拆除全部链接并返还 ──────────────────────────────────────────────────

    /**
     * 拆除某格连接器的全部链接，并按等级返还<b>已装导线轴</b>（掉落物）。
     * （2026-12-31 线轴化：原返还导线 → 现返还 hv_wire_spool / uhv_wire_spool。）
     *
     * @param level  服务端世界
     * @param pos    连接器坐标
     * @param player 触发玩家（可为 null：拆方块时）；非 null 时发提示
     */
    public static void cutAllAndRefund(ServerLevel level, BlockPos pos, ServerPlayer player) {
        List<PowerConnectorLinks.Link> removed = PowerConnectorLinks.get(level).removeAllAt(pos);
        if (removed.isEmpty()) {
            if (player != null) {
                player.displayClientMessage(Component.translatable(
                        "message.unit_operations.power_connector.no_links"), true);
            }
            return;
        }
        int hv = 0;
        int uhv = 0;
        for (PowerConnectorLinks.Link l : removed) {
            if (l.tier() == PowerConnectorTier.UHV) {
                uhv++;
            } else {
                hv++;
            }
        }
        if (hv > 0) {
            Block.popResource(level, pos, new ItemStack(ModPowerConnectors.spoolItem(PowerConnectorTier.HV), hv));
        }
        if (uhv > 0) {
            Block.popResource(level, pos, new ItemStack(ModPowerConnectors.spoolItem(PowerConnectorTier.UHV), uhv));
        }
        PowerConnectorWireSync.broadcast(level);
        if (player != null) {
            player.displayClientMessage(Component.translatable(
                    "message.unit_operations.power_connector.cut_all", removed.size()), true);
        }
    }

    private static void giveOrDrop(ServerLevel level, ServerPlayer player, BlockPos pos, ItemStack stack) {
        if (!player.getInventory().add(stack)) {
            Block.popResource(level, pos, stack);
        }
    }
}
