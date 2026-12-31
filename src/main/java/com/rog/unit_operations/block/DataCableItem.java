/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.world.item.Item;

/**
 * <b>数据线（{@code data_cable}）</b> —— <b>中间件物品</b>（2026-12-31 线轴化后）。
 *
 * <p>🔴 用户口径“数据线也是要统一成合成线轴”：本物品保留注册 / 旧配方产出，
 * 但<b>不再直接用于连线</b> —— 不覆写 {@code useOn}，右键数据接线柱不再有任何连接交互。
 * 连接请合成<b>数据线轴</b>（{@link DataCableSpoolItem}，{@code data_cable_spool}）；
 * 空线轴（{@code createaddition:spool}）用于拆链。
 */
public class DataCableItem extends Item {

    public DataCableItem(Properties properties) {
        super(properties);
    }
}
