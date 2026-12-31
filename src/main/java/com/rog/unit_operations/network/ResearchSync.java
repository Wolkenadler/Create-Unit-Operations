/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.network;

import com.rog.unit_operations.client.ClientResearchCache;
import com.rog.unit_operations.research.ResearchSavedData;
import com.rog.unit_operations.research.ResearchSyncMask;
import com.rog.unit_operations.research.ResearchTree;

import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/**
 * <b>研究进度的网络同步</b>（服务器 → 客户端，只发一个 {@link ResearchSyncPayload}）。
 *
 * <h2>什么时候发</h2>
 * <ul>
 *   <li><b>登录 / 重生 / 换维度</b>：{@link #onPlayerLoggedIn} / {@link #onPlayerRespawn} /
 *       {@link #onPlayerChangedDimension} 发给该玩家；</li>
 *   <li><b>进度变化</b>：{@link #broadcast(MinecraftServer)} 广播给所有在线玩家 ——
 *       由终端 BE（研究完成 / 起点自动完成）、{@code /unitoperations research unlock|reset}
 *       与 {@code CreativeResearchUnlock}（创造 + 作弊世界登录自动解锁）调用。</li>
 * </ul>
 *
 * <p>客户端更新在 {@link #register} 的处理 lambda 里延迟引用
 * {@link ClientResearchCache}（专用服务器永不执行该 lambda，避免客户端类被服务端加载）。
 */
public final class ResearchSync {

    private ResearchSync() {
    }

    /** mod 总线：登记 {@code playToClient} 编解码与客户端处理。 */
    public static void register(RegisterPayloadHandlersEvent event) {
        PayloadRegistrar registrar = event.registrar("1");
        registrar.playToClient(ResearchSyncPayload.TYPE, ResearchSyncPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(
                        () -> ClientResearchCache.update(payload.maskLow(), payload.maskHigh())));
    }

    /** 取当前世界共享进度的位掩码。 */
    public static ResearchSyncMask.Bits currentMask(MinecraftServer server) {
        return ResearchSyncMask.encode(ResearchTree.bundled(),
                ResearchSavedData.get(server).state().done());
    }

    /** 把当前进度发给一个在线玩家。 */
    public static void sendTo(ServerPlayer player) {
        MinecraftServer server = player.getServer();
        if (server == null) {
            return;
        }
        ResearchSyncMask.Bits mask = currentMask(server);
        player.connection.send(new ResearchSyncPayload(mask.low(), mask.high()));
    }

    /** 把当前进度广播给所有在线玩家（服务端线程调用）。 */
    public static void broadcast(MinecraftServer server) {
        if (server == null) {
            return;
        }
        ResearchSyncMask.Bits mask = currentMask(server);
        ResearchSyncPayload payload = new ResearchSyncPayload(mask.low(), mask.high());
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            player.connection.send(payload);
        }
    }

    /** 玩家登录（服务器侧）→ 发一次全量进度。 */
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            sendTo(player);
        }
    }

    /** 玩家重生 / 从末地返回 → 重发全量进度。 */
    public static void onPlayerRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            sendTo(player);
        }
    }

    /** 玩家换维度 → 重发全量进度。 */
    public static void onPlayerChangedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            sendTo(player);
        }
    }
}
