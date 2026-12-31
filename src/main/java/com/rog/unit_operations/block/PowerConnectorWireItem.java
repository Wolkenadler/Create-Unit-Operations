/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.world.item.Item;

/**
 * <b>高压导线（{@code hv_wire}）/ 特高压导线（{@code uhv_wire}）</b> ——
 * <b>中间件物品</b>（2026-12-31 线轴化后）。
 *
 * <p>🔴 用户口径“导线也借用线轴合成对应线轴后才能连接”：本物品保留注册 / 旧配方产出，
 * 但<b>不再直接用于建链</b> —— 不覆写 {@code useOn}，右键连接器不再有任何连接交互。
 * 连接请合成对应<b>导线轴</b>（{@link PowerConnectorSpoolItem}，{@code hv_wire_spool} /
 * {@code uhv_wire_spool}）；空线轴（{@code createaddition:spool}）用于拆链。
 * <p>保留 {@link #tier()} 访问器与旧类名（自测 / 旧调用方兼容）。
 */
public class PowerConnectorWireItem extends Item {

    private final PowerConnectorTier tier;

    public PowerConnectorWireItem(PowerConnectorTier tier, Properties properties) {
        super(properties);
        this.tier = tier;
    }

    /** 这根导线的电压等级（中间件属性；建链请用 {@link PowerConnectorSpoolItem}）。 */
    public PowerConnectorTier tier() {
        return this.tier;
    }
}
