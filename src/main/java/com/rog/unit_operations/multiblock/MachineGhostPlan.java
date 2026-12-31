/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>「中控台放下后，这台机器还缺哪些方块」的纯计算器</b> —— 零 MC import。
 *
 * <h2>🔴 它只算「缺什么」，不碰世界</h2>
 * 世界那一侧只给一个 {@link BlockLookup}（坐标 → 方块完整 id），
 * 它自己不知道 {@code Level}、{@code BlockState}、客户端渲染这些东西。
 * 这样同一套算法既能进游戏（客户端 tick 调用），也能离线穷举自测
 * （第 134 组用假 lookup 直接断言）。
 *
 * <h2>🔴 反推控制器原点：先找「接受入口 id 的那一格」</h2>
 * 第四代（2026-12-25 / 12-26）每台机器的入口 = spec 的 {@code CONTROLLER} 格：
 * 19 个工位 + 分选机 + 磁压机是 {@code machine_console_<station>}；
 * 两台池子的控制器是重做的新终端方块（{@code chemistry_pool_terminal} /
 * {@code electrolysis_pool_terminal}，第四代不再有独立的
 * {@code machine_console_chemistry_pool} 结构格）。
 * 这里优先认 {@code CONTROLLER} 格（{@link MachineRole#CONTROLLER}），再用
 * {@link MachineCell#accepts} 确认入口 id；少数旧布局的中控台若不在 CONTROLLER 格，
 * 仍按全表 accepts 兜底。拿到入口格后用 {@link MachineSpec#worldOffset} 反推：
 * <pre>
 *   origin（控制器世界坐标） = 入口世界坐标 - worldOffset(入口格, machineFacing)
 * </pre>
 * 反推完成之后，所有格的世界坐标都走同一个 {@code origin + worldOffset}，
 * 不需要再区分「谁才是 controller」。
 *
 * <h2>🔴 什么算「已满足」/「未知」/「缺」</h2>
 * <ul>
 *   <li><b>已满足</b>：世界坐标处的实际 id 命中该格 {@code acceptedIds} 任意一个；</li>
 *   <li><b>未知</b>：lookup 返回 {@code null} 或空串（客户端区块未加载）——
 *       <b>不报缺</b>，否则会在未加载区域画出一片假虚影；</li>
 *   <li><b>缺</b>：其余情况。用 {@link MachineCell#expectedId()}（= acceptedIds[0]）
 *       作为虚影要显示的方块。</li>
 * </ul>
 * {@link MachineRole#AIR} / ignored 格永远不画：要求空气的格「缺空气」不是玩家
 * 需要补的方块，画出来只会误导。
 *
 * <h2>🔴 朝向</h2>
 * 结构件的 authored 朝向要按整机旋转后的世界朝向画
 * （{@link MachineSpec#rotateFacing}）；不约束朝向的格给
 * {@link MachineSpec#NO_FACING}（-1），渲染侧原样保留默认状态。
 */
public final class MachineGhostPlan {

    /**
     * 旧版 23 个中控台 id 的公共前缀（{@code machine_console_<station>}）。
     *
     * <p>⚠️ 第四代之后不再用作识别入口的唯一判据：两台池子的入口已是
     * {@code chemistry_pool_terminal} / {@code electrolysis_pool_terminal}（不是这个前缀）。
     * 保留常量只为旧引用 / 文档兼容；识别入口请用
     * {@link #findConsoleCell(MachineSpec, String)} / {@link #controllerCell(MachineSpec)}
     * 或「spec 的 CONTROLLER 格 accepts 的 id」。
     */
    public static final String CONSOLE_PREFIX = "unit_operations:machine_console_";

    private MachineGhostPlan() {
    }

    /**
     * <b>世界坐标 → 方块完整 id</b> 的只读查询。
     *
     * <p>返回 {@code null} / 空串表示「这一格现在查不到」（区块未加载）——
     * {@link #plan} 会把它当未知格跳过，不产生虚影。
     */
    @FunctionalInterface
    public interface BlockLookup {

        /**
         * @param x 世界 x
         * @param y 世界 y
         * @param z 世界 z
         * @return 完整方块 id（如 {@code unit_operations:v4_plinth_brick}）；
         *         未知 ⇒ {@code null} 或空串
         */
        String blockId(int x, int y, int z);
    }

    /**
     * <b>一格要画的虚影</b>。
     *
     * @param cell      spec 里的格号（自测 / 调试定位用）
     * @param x         世界 x
     * @param y         世界 y
     * @param z         世界 z
     * @param relX      相对控制器原点的 x（origin 恒为 0）
     * @param relY      相对控制器原点的 y
     * @param relZ      相对控制器原点的 z
     * @param blockId   期望方块的完整 id（= acceptedIds[0]）
     * @param facing    旋转后的世界水平朝向（0..3）；{@link MachineSpec#NO_FACING} = 不约束
     * @param role      这一格的角色（只做调试 / 以后按角色配色，不参与成型判定）
     */
    public record GhostCell(int cell,
                            int x, int y, int z,
                            int relX, int relY, int relZ,
                            String blockId, int facing, MachineRole role) {

        /**
         * @return 该格是否有朝向约束（{@code false} ⇒ 渲染时用方块默认状态）
         */
        public boolean hasFacing() {
            return this.facing != MachineSpec.NO_FACING;
        }
    }

    /**
     * <b>一次完整计算结果</b>。
     *
     * @param consoleCell   中控台在 spec 里的格号；{@code -1} = 这个 id 不是本机器的入口
     * @param machineFacing 计算时使用的整机朝向（0..3）
     * @param originX       控制器原点的世界 x
     * @param originY       控制器原点的世界 y
     * @param originZ       控制器原点的世界 z
     * @param cells         还缺的格（按 spec 格号升序；不可变列表）
     */
    public record Plan(int consoleCell, int machineFacing,
                       int originX, int originY, int originZ,
                       List<GhostCell> cells) {

        public Plan {
            cells = List.copyOf(cells);
        }

        /**
         * @return 这个中控台 id 是否是本 spec 的入口（{@code false} ⇒ 不显示任何虚影）
         */
        public boolean known() {
            return this.consoleCell >= 0;
        }

        /**
         * @return 是否已经没有缺格（机器成型 ⇒ 不显示）
         */
        public boolean empty() {
            return this.cells.isEmpty();
        }
    }

    /**
     * <b>本 spec 的控制器格号</b>（{@link MachineRole#CONTROLLER}）。
     *
     * <p>{@link MachineSpec} 构造期已保证恰好一格 CONTROLLER，所以这里就是那唯一一格；
     * 正常布局恒 {@code >= 0}，仅防御 null / 旧数据时返回 {@code -1}。
     *
     * @param spec 机器布局
     * @return 控制器格号；没有 ⇒ {@code -1}
     */
    public static int controllerCell(MachineSpec spec) {
        if (spec == null) {
            return -1;
        }
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            if (spec.role(cell) == MachineRole.CONTROLLER) {
                return cell;
            }
        }
        return -1;
    }

    /**
     * <b>找 spec 里接受入口 id 的那一格</b>。
     *
     * <p>第四代（2026-12-25 / 12-26）：入口恒为 {@code CONTROLLER} 格（19 工位 /
     * 分选 / 磁压 = {@code machine_console_<station>}；两台池子 = 新终端
     * {@code chemistry_pool_terminal} / {@code electrolysis_pool_terminal}）。先查 CONTROLLER 格；
     * 若入口 id 不在 CONTROLLER 格（旧布局的中控台结构格），再全表 accepts 兜底。
     *
     * @param spec      机器布局
     * @param consoleId 入口方块完整 id
     * @return 格号；不是本机器的入口 ⇒ {@code -1}
     */
    public static int findConsoleCell(MachineSpec spec, String consoleId) {
        if (spec == null || consoleId == null || consoleId.isEmpty()) {
            return -1;
        }
        int ctrl = controllerCell(spec);
        if (ctrl >= 0 && spec.cell(ctrl).accepts(consoleId)) {
            return ctrl;
        }
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            if (spec.cell(cell).accepts(consoleId)) {
                return cell;
            }
        }
        return -1;
    }

    /**
     * <b>算一次「还缺什么」</b>。
     *
     * @param spec          机器布局（非 null）
     * @param machineFacing 中控台世界水平朝向（0..3，口径 = {@code PoolGeometry}）
     * @param consoleId     中控台完整 id
     * @param consoleX      中控台世界 x
     * @param consoleY      中控台世界 y
     * @param consoleZ      中控台世界 z
     * @param lookup        世界方块查询（非 null；未知格返回 null / 空串）
     * @return 计算结果；{@code consoleId} 不是本机器入口时 {@link Plan#known()} 为 false、
     *         缺格表为空
     * @throws IllegalArgumentException spec / lookup 为空，或 machineFacing 越界
     */
    public static Plan plan(MachineSpec spec, int machineFacing, String consoleId,
                            int consoleX, int consoleY, int consoleZ, BlockLookup lookup) {
        if (spec == null) {
            throw new IllegalArgumentException("MachineGhostPlan.plan: spec 不能为空");
        }
        if (lookup == null) {
            throw new IllegalArgumentException("MachineGhostPlan.plan: lookup 不能为空");
        }
        int consoleCell = findConsoleCell(spec, consoleId);
        if (consoleCell < 0) {
            // 不是本机器的入口：不猜其它格，直接交一张空表。
            return new Plan(-1, machineFacing, consoleX, consoleY, consoleZ, List.of());
        }

        // 中控台坐标 - 中控台格相对控制器的偏移 = 控制器世界坐标。
        int[] consoleOffset = spec.worldOffset(consoleCell, machineFacing);
        int originX = consoleX - consoleOffset[0];
        int originY = consoleY - consoleOffset[1];
        int originZ = consoleZ - consoleOffset[2];

        List<GhostCell> missing = new ArrayList<>();
        int count = spec.cellCount();
        for (int cell = 0; cell < count; cell++) {
            // 中控台自己那一格一定已经在世界上了（玩家刚放下它）⇒ 直接视为满足。
            if (cell == consoleCell) {
                continue;
            }
            // 空气 / 忽略格永远不画：它们不是「玩家要补的方块」。
            if (spec.isIgnored(cell) || spec.isAir(cell)) {
                continue;
            }

            int[] offset = spec.worldOffset(cell, machineFacing);
            int wx = originX + offset[0];
            int wy = originY + offset[1];
            int wz = originZ + offset[2];

            String actual = lookup.blockId(wx, wy, wz);
            if (actual == null || actual.isEmpty()) {
                // 区块未加载 ⇒ 未知，不报缺（否则会在远处画出一片假虚影）。
                continue;
            }
            if (spec.cell(cell).accepts(actual)) {
                continue;
            }

            int authored = spec.authoredFacing(cell);
            int facing = authored == MachineSpec.NO_FACING
                    ? MachineSpec.NO_FACING
                    : spec.rotateFacing(authored, machineFacing);
            missing.add(new GhostCell(cell, wx, wy, wz,
                    offset[0], offset[1], offset[2],
                    spec.expectedId(cell), facing, spec.role(cell)));
        }
        return new Plan(consoleCell, machineFacing, originX, originY, originZ, missing);
    }

    /**
     * @param plan 计算结果
     * @param cell 格号
     * @return 该格的虚影；没有 ⇒ {@code null}（自测 / 调试小工具）
     */
    public static GhostCell findCell(Plan plan, int cell) {
        if (plan == null) {
            return null;
        }
        for (GhostCell ghost : plan.cells()) {
            if (ghost.cell() == cell) {
                return ghost;
            }
        }
        return null;
    }
}
