/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.network;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>高压 / 特高压连接器链接表同步包（服务器 → 客户端，仅本维）</b>：
 * 维度 id + 链接列表（每端一个 {@link BlockPos} + 等级短 id）。客户端只用于全局渲染导线。
 */
public record PowerConnectorLinkSyncPayload(ResourceLocation dimension, List<Link> links)
        implements CustomPacketPayload {

    /** 单包链接上限（防异常包撑爆客户端）。 */
    public static final int MAX_LINKS = 8192;

    /** 包类型 id：{@code unit_operations:power_connector_link_sync}。 */
    public static final CustomPacketPayload.Type<PowerConnectorLinkSyncPayload> TYPE =
            new CustomPacketPayload.Type<>(
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "power_connector_link_sync"));

    /** 一条渲染用链接（两端坐标 + 等级短 id）。 */
    public record Link(BlockPos a, BlockPos b, String tier) {
    }

    /** 编解码。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, PowerConnectorLinkSyncPayload> STREAM_CODEC =
            StreamCodec.of(
                    (buf, payload) -> {
                        buf.writeResourceLocation(payload.dimension());
                        buf.writeVarInt(payload.links().size());
                        for (Link l : payload.links()) {
                            buf.writeBlockPos(l.a());
                            buf.writeBlockPos(l.b());
                            buf.writeUtf(l.tier() == null ? "hv" : l.tier(), 8);
                        }
                    },
                    buf -> {
                        ResourceLocation dim = buf.readResourceLocation();
                        int n = Math.min(MAX_LINKS, buf.readVarInt());
                        List<Link> list = new ArrayList<>(n);
                        for (int i = 0; i < n; i++) {
                            BlockPos a = buf.readBlockPos();
                            BlockPos b = buf.readBlockPos();
                            String tier = buf.readUtf(8);
                            list.add(new Link(a, b, tier));
                        }
                        return new PowerConnectorLinkSyncPayload(dim, list);
                    });

    @Override
    public CustomPacketPayload.Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
