/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.network.PowerConnectorLinkSyncPayload;

import net.minecraft.resources.ResourceLocation;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * <b>客户端高压 / 特高压导线链接表缓存（只存本维 / 已收到同步的维度）</b>。
 * 由 {@code PowerConnectorWireSync} 的 playToClient 处理更新；{@link PowerWireRenderer} 读取。
 */
public final class ClientPowerWireCache {

    private ClientPowerWireCache() {
    }

    private static final Map<ResourceLocation, List<PowerConnectorLinkSyncPayload.Link>> BY_DIM = new HashMap<>();

    /** 收到服务器全量链接表：按维度整体替换。 */
    public static void update(ResourceLocation dimension, List<PowerConnectorLinkSyncPayload.Link> links) {
        if (dimension == null) {
            return;
        }
        BY_DIM.put(dimension, links == null ? new ArrayList<>() : List.copyOf(links));
    }

    /** 某维度的链接表（无则空）。 */
    public static List<PowerConnectorLinkSyncPayload.Link> linksOf(ResourceLocation dimension) {
        if (dimension == null) {
            return List.of();
        }
        return BY_DIM.getOrDefault(dimension, List.of());
    }

    /** 清空（断开连接 / 测试用）。 */
    public static void clear() {
        BY_DIM.clear();
    }
}
