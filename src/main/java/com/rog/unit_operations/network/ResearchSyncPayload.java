/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.network;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * <b>研究进度同步包（服务器 → 客户端）</b>：两个 {@code long} = 最多 128 个研究节点的完成位掩码。
 *
 * <p>{@code maskLow} 承载节点 0..63，{@code maskHigh} 的低位承载节点 64..127（bit 0 = 节点 64）；
 * 位序与 {@code ResearchSyncMask} / 终端界面节点下标一致（不含根节点，客户端恒视为已完成）。
 * 客户端在 {@code ClientResearchCache.update(maskLow, maskHigh)} 里还原成节点 id 集合，供 JEI
 * 「需研究」提示查门禁。包本身不碰客户端类（客户端更新在 {@link ResearchSync} 的处理 lambda 里）。
 */
public record ResearchSyncPayload(long maskLow, long maskHigh) implements CustomPacketPayload {

    /** 包类型 id：{@code unit_operations:research_sync}。 */
    public static final CustomPacketPayload.Type<ResearchSyncPayload> TYPE =
            new CustomPacketPayload.Type<>(
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "research_sync"));

    /** 编解码：两个 long（固定 16 字节，不依赖顶点注册表）。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, ResearchSyncPayload> STREAM_CODEC =
            StreamCodec.of(
                    (buf, payload) -> {
                        buf.writeLong(payload.maskLow());
                        buf.writeLong(payload.maskHigh());
                    },
                    buf -> new ResearchSyncPayload(buf.readLong(), buf.readLong()));

    @Override
    public CustomPacketPayload.Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
