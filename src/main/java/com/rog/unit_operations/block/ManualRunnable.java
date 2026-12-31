/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>机器「手动运行开关」统一接口</b>（2026-12-30，用户要求：所有机器 GUI 加一个手动开始按钮，
 * 开始后再按才会停止）。
 *
 * <h2>语义（全机器统一，见 {@link ManualRunControl}）</h2>
 * <ul>
 *   <li><b>关闭（默认）</b>：待机 / 已停止 —— 冻结进度与空闲启动，<b>保留</b>已扣输入、
 *       当前批次进度与输出；结构 / 动力 / 配方门禁仍照常显示（不掩盖原来的等待原因）。</li>
 *   <li><b>打开</b>：允许推进 —— 原有结构 / 配方 / 科研 / 能量 / 应力 / 热 / 输出空间门禁
 *       全部照旧生效，只是多了一道「用户已按开始」的总闸。</li>
 *   <li>再按一次即关闭（= 停止），再按即恢复（从原进度续跑）。</li>
 * </ul>
 *
 * <p>实现类：{@code GasMachineBlockEntity}（22 台）、{@code ProcessStationBlockEntity}（19 工位）、
 * {@code ChemistryPoolBlockEntity}、{@code ChemicalReactionPoolBlockEntity}（电解池父类）、
 * {@code MagneticPressBlockEntity}、{@code SortingTableBlockEntity}、
 * {@code LithographyControllerBlockEntity}、{@code FuelCellPlantBlockEntity}、
 * {@code ThermalPowerBlockEntity}、{@code SolarPvPlantBlockEntity}。
 * 纯接口零 MC import，离线自测可直接用匿名实现验证开关语义。
 */
public interface ManualRunnable {

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    boolean isManualRunEnabled();

    /**
     * 设置手动运行开关（服务端校验入口：客户端一律拒绝）。
     * <p>只改开关本身，不直接改进度 / 输入；具体冻结由各 BE 的 tick 顶部 gate 完成。
     *
     * @param enabled true = 开始 / 继续；false = 停止 / 待机
     * @return 是否被接受（客户端调用返回 false；值未变化也返回 true）
     */
    boolean setManualRunEnabled(boolean enabled);

    /** 切换手动运行开关（开始 ↔ 停止）。 */
    default boolean toggleManualRunEnabled() {
        return setManualRunEnabled(!isManualRunEnabled());
    }
}
