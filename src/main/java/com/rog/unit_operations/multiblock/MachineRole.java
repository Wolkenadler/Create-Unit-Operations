/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>多方块机器每一格「扮演什么」的角色表</b> —— 纯枚举，零 MC import。
 *
 * <h2>🔴 为什么角色和方块 id 要分开</b>
 * 同一件事（例如「外壳」）在蓝图里可能接受多个方块（工业铁块 / 安山机壳），
 * 而同一件方块（例如 {@code create:industrial_iron_block}）可能在不同机器里
 * 当「机架」或「压头核心」。<b>方块 id 只是材料，角色才是语义</b>：
 * 端口能力、护目镜提示、未来蓝图配色都按 {@link MachineRole} 走，
 * 不按 id 走 —— 否则换一种外壳材料就要改能力注册。
 *
 * <h2>🔴 哪些角色「有方块」</h2>
 * <ul>
 *   <li><b>有实体方块</b>：{@link #FRAME} / {@link #SHELL} / {@link #GLASS} /
 *       {@link #CORE} / {@link #CONTROLLER} / 四类端口；</li>
 *   <li><b>空气</b>：{@link #AIR}（必需空气，只比 id）；</li>
 *   <li><b>忽略</b>：{@link #IGNORED}（置物台位之类，校验直接跳过）；</li>
 *   <li><b>预留</b>：{@link #FLUID_IN} / {@link #FLUID_OUT} / {@link #GAS} /
 *       {@link #HEAT} —— 本批<b>不建方块</b>，只先把角色位置留出来，
 *       以后加流体 / 气体 / 热端口时不用改布局坐标系。</li>
 * </ul>
 *
 * <p>⚠️ 角色只描述「这一格是什么」，<b>不描述朝向</b>。朝向在
 * {@link MachineCell#authoredFacing()}（-1 = 不约束）。
 */
public enum MachineRole {

    /** 控制器 / 中控面板：整台机器的唯一入口，成型判定与加工状态机都在它身上。 */
    CONTROLLER,

    /** 机架：承重、不可拆的骨架。通常接受工业铁块一类。 */
    FRAME,

    /** 外壳：包住机体的板件。通常接受机壳类方块。 */
    SHELL,

    /** 玻璃观察窗：透明结构件，允许看到内部核心。 */
    GLASS,

    /** 核心：压头 / 线圈 / 坩埚等「机器真正干活的那一格」。 */
    CORE,

    /** 必需空气：这一格必须是空气（只比 id，不比朝向）。 */
    AIR,

    /** 忽略格：校验直接跳过（预留给置物台 / 外部物流位）。 */
    IGNORED,

    /** 物品输入口：只暴露控制器的输入槽；外部可插入、不可抽取。 */
    ITEM_IN,

    /** 物品输出口：只暴露控制器的输出槽；外部可抽取、不可插入。 */
    ITEM_OUT,

    /** 流体输入口（本批只留角色，不建方块）。 */
    FLUID_IN,

    /** 流体输出口（本批只留角色，不建方块）。 */
    FLUID_OUT,

    /** 气体口（本批只留角色，不建方块）。 */
    GAS,

    /** FE 电力口：只从朝外那一面暴露控制器的蓄电罐。 */
    FE,

    /** 应力口：Create 传动网络的落点，控制器只读它的转速。 */
    STRESS,

    /** 热口（本批只留角色，不建方块）。 */
    HEAT;

    /**
     * @return 这一角色是不是<b>物品端口</b>（{@link #ITEM_IN} / {@link #ITEM_OUT}）
     */
    public boolean isItemPort() {
        return this == ITEM_IN || this == ITEM_OUT;
    }

    /**
     * @return 这一角色是不是<b>本批已建方块</b>的端口（物品 / FE / 应力）
     */
    public boolean isImplementedPort() {
        return this == ITEM_IN || this == ITEM_OUT || this == FE || this == STRESS;
    }

    /**
     * @return 这一角色是不是「暂时只占位、等后续批次」的端口角色。
     *         自测用它钉住「本批不把流体 / 气体 / 热口偷偷当成已实现」。
     */
    public boolean isReservedPort() {
        return this == FLUID_IN || this == FLUID_OUT || this == GAS || this == HEAT;
    }
}
