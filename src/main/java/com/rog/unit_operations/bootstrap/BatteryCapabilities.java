/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;

/**
 * <b>储能电池的 FE 能力登记</b>（设计定稿 {@code 预览/储能电池-20261229/设计.md} §6）。
 *
 * <h2>🔴 登记内容</h2>
 * {@code Capabilities.EnergyStorage.BLOCK} → {@code ModBattery.BATTERY_BE}：
 * provider 直接交 BE 的 {@code getEnergyStorage()}（{@code BatteryEnergyStorage}），
 * <b>6 个面（含 unsided = null）返回同一个实例</b> —— 全向双向（D3）。
 *
 * <h2>🔴 为什么按 BE 类型登记而不是按方块</h2>
 * 电池每块一个 BE、档位由方块决定，能力就是 BE 自己的储能；7 个方块共用同一个 BE 类型，
 * 一条 {@code registerBlockEntity} 全包。创想附加连接器（已核对 1.7.2 字节码）：
 * {@code ConnectorMode.test} 先看 {@code canExtract()}（电池 true ⇒ 放下自动 Pull = 放电），
 * 充电用扳手把贴在电池上的连接器切到 Push（{@code canReceive()} 也 true）。
 * 不改 {@code canExtract()}：那会让 CA 连接器自动模式丢失放电能力；我方高压/特高压连接器
 * （{@code PowerConnectorNetwork}）自动按「有纯源即受电」充电，无需切模式，是主要充电路径。
 * <p>不 import 任何 createaddition 类，只注册 NeoForge 标准能力（与
 * {@link ModBlockCapabilities} 同一纪律）。
 *
 * <h2>🔴 为什么单独一个类（不并进 ModBlockCapabilities）</h2>
 * 电池这一支自包含（{@link ModBattery} 自带 blocks/items/BE 三个注册器），能力监听
 * 跟着同一支走，{@code UnitOperations} 构造期挂一行
 * {@code modBus.addListener(BatteryCapabilities::register)}。
 * 漏挂的症状是静默的：连接器贴上去拿不到能力（{@code ConnectorMode.test} → None）。
 */
public final class BatteryCapabilities {

    private BatteryCapabilities() {
    }

    /**
     * 把电池的 FE 能力登记到 {@code RegisterCapabilitiesEvent} 上（mod 总线）。
     *
     * @param event 能力注册事件
     */
    public static void register(RegisterCapabilitiesEvent event) {
        event.registerBlockEntity(
                Capabilities.EnergyStorage.BLOCK,
                ModBattery.BATTERY_BE.get(),
                (be, side) -> be == null ? null : be.getEnergyStorage());
    }
}
