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
 * <b>数据线链接表同步包（服务器 → 客户端，仅本维）</b>：
 * 维度 id + 链接列表（每端一个 {@link BlockPos}）。客户端只用于全局渲染青绿悬挂线。
 */
public record ComputerLinkSyncPayload(ResourceLocation dimension, List<Link> links)
        implements CustomPacketPayload {

    /** 单包链接上限（防异常包撑爆客户端）。 */
    public static final int MAX_LINKS = 4096;

    /** 包类型 id：{@code unit_operations:computer_link_sync}。 */
    public static final CustomPacketPayload.Type<ComputerLinkSyncPayload> TYPE =
            new CustomPacketPayload.Type<>(
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "computer_link_sync"));

    /** 一条渲染用链接（两端坐标）。 */
    public record Link(BlockPos a, BlockPos b) {
    }

    /** 编解码。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, ComputerLinkSyncPayload> STREAM_CODEC =
            StreamCodec.of(
                    (buf, payload) -> {
                        buf.writeResourceLocation(payload.dimension());
                        buf.writeVarInt(payload.links().size());
                        for (Link l : payload.links()) {
                            buf.writeBlockPos(l.a());
                            buf.writeBlockPos(l.b());
                        }
                    },
                    buf -> {
                        ResourceLocation dim = buf.readResourceLocation();
                        int n = Math.min(MAX_LINKS, buf.readVarInt());
                        List<Link> list = new ArrayList<>(n);
                        for (int i = 0; i < n; i++) {
                            list.add(new Link(buf.readBlockPos(), buf.readBlockPos()));
                        }
                        return new ComputerLinkSyncPayload(dim, list);
                    });

    @Override
    public CustomPacketPayload.Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
