/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.network;

import com.rog.unit_operations.block.PowerConnectorTier;
import com.rog.unit_operations.client.ClientPowerWireCache;
import com.rog.unit_operations.research.PowerConnectorLinks;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>高压 / 特高压连接器链接表的网络同步</b>（服务器 → 客户端）。
 *
 * <ul>
 *   <li>登录 / 重生 / 换维度：把玩家所在维度的全部链接发给他；</li>
 *   <li>建链 / 断链 / 拆连接器：{@link #broadcast(ServerLevel)} 把该维度全量链接发给该维度所有在线玩家；</li>
 *   <li>客户端只存本维链接表，给全局 {@code RenderLevelStageEvent} 画导线。</li>
 * </ul>
 */
public final class PowerConnectorWireSync {

    private PowerConnectorWireSync() {
    }

    /** mod 总线：登记 playToClient 编解码与客户端处理。 */
    public static void register(RegisterPayloadHandlersEvent event) {
        PayloadRegistrar registrar = event.registrar("1");
        registrar.playToClient(PowerConnectorLinkSyncPayload.TYPE, PowerConnectorLinkSyncPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(
                        () -> ClientPowerWireCache.update(payload.dimension(), payload.links())));
    }

    /** 某维度的当前链接快照。 */
    public static PowerConnectorLinkSyncPayload snapshot(ServerLevel level) {
        PowerConnectorLinks data = PowerConnectorLinks.get(level);
        List<PowerConnectorLinkSyncPayload.Link> list = new ArrayList<>(data.links().size());
        for (PowerConnectorLinks.Link l : data.links()) {
            PowerConnectorTier t = l.tier() == null ? PowerConnectorTier.HV : l.tier();
            list.add(new PowerConnectorLinkSyncPayload.Link(l.a(), l.b(), t.id()));
        }
        return new PowerConnectorLinkSyncPayload(level.dimension().location(), list);
    }

    /** 把某维度全量链接发给该维度所有在线玩家。 */
    public static void broadcast(ServerLevel level) {
        if (level == null || level.getServer() == null) {
            return;
        }
        PowerConnectorLinkSyncPayload payload = snapshot(level);
        for (ServerPlayer player : level.players()) {
            player.connection.send(payload);
        }
    }

    /** 把玩家当前维度的链接发给他（登录 / 重生 / 换维度）。 */
    public static void sendTo(ServerPlayer player) {
        if (player == null || !(player.level() instanceof ServerLevel level)) {
            return;
        }
        player.connection.send(snapshot(level));
    }

    /** 玩家登录（服务器侧）。 */
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            sendTo(player);
        }
    }

    /** 玩家重生 / 从末地返回。 */
    public static void onPlayerRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            sendTo(player);
        }
    }

    /** 玩家换维度。 */
    public static void onPlayerChangedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            sendTo(player);
        }
    }
}
