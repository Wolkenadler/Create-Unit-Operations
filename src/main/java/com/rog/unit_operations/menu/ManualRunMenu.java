/*
 * Unit Operations —— 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

/**
 * <b>机器面板菜单的「手动运行开关」只读视图</b>（2026-12-30）。
 *
 * <p>共享外壳 {@code MachinePanelScreen} 只认这个接口：{@code this.menu instanceof ManualRunMenu}
 * 就画「开始 / 停止」toggle 并把点击按 {@code ManualRunControl.BTN_TOGGLE} 发给服务端。
 * 状态来自 BE 的 {@code ContainerData} 新槽位（服务端真值经原版数据槽同步），
 * 不在客户端直接读 / 改 BE 字段。
 *
 * <p>实现：12 个机器菜单 —— {@code GasMachineMenu}、{@code MachiningMenu}、
 * {@code EndgameMachineMenu}、{@code ProcessStationMenu}、{@code ChemistryPoolMenu}、
 * {@code ElectrolysisPoolMenu}、{@code MagneticPressMenu}、{@code SortingTableMenu}、
 * {@code LithographyMenu}、{@code FuelCellPlantMenu}、{@code ThermalPowerMenu}、
 * {@code SolarPvPlantMenu}。
 */
public interface ManualRunMenu {

    /** @return 对应 BE 的手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    boolean isManualRunEnabled();
}
