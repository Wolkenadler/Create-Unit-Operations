/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>气体阀门的「管轴怎么定」与「facing / axis_along_first 怎么反解」全部算术
 * —— 纯类、单一真值点、零 {@code net.minecraft} import</b>。
 *
 * <h2>🔴 它为什么必须与 MC 解耦</h2>
 * 本工程没有客户端可跑，能被机器验证的只有<b>纯函数</b>。P7 把阀门从 Create 的
 * {@code FluidValveBlock} 上剥下来之后，「放下时管轴落在哪个轴」「哪个
 * {@code (facing, axis_along_first)} 组合渲染出哪条轴」这两件事必须能被<b>离线自测</b>
 * 直接对着真类跑真值表（见 {@code dev/UnitOperationsSelfTest} 第 40/26 组与
 * {@code 工具/check_gas_facing.py} 的 B 段）—— 所以它们全部住在这里。
 *
 * <h2>🔴 编号口径（与「属性名 + 值」的存档 / blockstate 是同一套）</h2>
 * <ul>
 *   <li><b>方向下标</b> {@code 0..5} = {@code DOWN, UP, NORTH, SOUTH, WEST, EAST}
 *       —— <b>逐字等于原版 {@code Direction} 的枚举序</b>（它的
 *       {@code get3DDataValue()} 就是 {@code ordinal()}），方块层用
 *       {@code Direction} ↔ 下标的显式 {@code switch} 来回换算；</li>
 *   <li><b>轴下标</b> {@code 0..2} = {@code X, Y, Z}
 *       —— 逐字等于原版 {@code Direction.Axis} 的枚举序，也是 Create 的
 *       {@code Iterate.axes} 序（{@code getPipeAxis} 的循环就是按它走的）。</li>
 * </ul>
 *
 * <h2>🔴 管轴映射 = Create {@code FluidValveBlock.getPipeAxis} 的逐字等价</h2>
 * 父类那段的字节码（{@code javap -c} 现核）是：
 * <pre>
 *   flag = !axis_along_first;
 *   for (Axis a : {X, Y, Z}) {
 *       if (a == facing.getAxis()) continue;
 *       if (!flag) flag = true;       // 吃掉「第一根非 facing 轴」
 *       else return a;                // 第二根
 *   }
 * </pre>
 * 也就是：<b>{@code !axis_along_first} ⇒ 头一根非 facing 轴；{@code axis_along_first}
 * ⇒ 第二根</b>。本类的 {@link #pipeAxis(int, boolean)} 就是这一段，一个字符没改语义。
 *
 * <h2>🔴 「管轴永远 ⟂ facing 轴」（这是个硬事实，别踩）</h2>
 * 因为 {@code getPipeAxis} 只在<b>非 facing 的两根轴</b>里挑 ⇒ <b>{@code facing} 的
 * 轴不可能是管轴</b>。所以 {@link #facingForAxis(int, int)} 在「偏好朝向恰好落在目标轴上」
 * 时必须换一根与目标轴垂直的朝向，否则<b>无解</b>（{@link #axisAlongFirstFor} 会抛）。
 * <p>🔸 <b>渲染不受影响</b>：{@code blockstates/gas_valve.json} 只按<b>管轴</b>决定
 * 模型旋转（{@code 工具/gen_gas_valve.py} 的 {@code ROT}：Z→(0,0) / X→(0,90) /
 * Y→(90,0)）⇒ 同一根管轴下的所有 {@code (facing, aaf)} 组合<b>渲染逐像素相同</b>，
 * 所以这里怎么取舍都不让模型歪（这一点由自测逐条钉住）。
 *
 * <h2>🔴 放置判据：先看邻管、再看玩家点的那一面</h2>
 * 用户 2026-10-04 报的「<b>不会和附近的管道自动识别连在一起，和原版机械动力管道放置的
 * 逻辑不一样</b>」与「<b>阀门竖不起来</b>」两条，根因都是「旧实现完全没自己写放置逻辑，
 * 朝向 = {@code getNearestLookingDirection().getOpposite()}，与点哪个面无关」。
 * <p>⇒ 本类的 {@link #axisForPlacement(boolean[], int)} 按下面这个优先级定管轴
 * （输入只有两个：六向能不能接 + 玩家放下的那一个方向）：
 * <ol>
 *   <li><b>唯一「直管」轴</b>（某一轴正反两侧都能接）⇒ 直接对齐它
 *       —— 「插进一段直管中间」永远自动接上（报障 #9 的主治）；</li>
 *   <li>否则，<b>玩家意图轴若能接上</b>（该轴至少一侧有邻管）⇒ 听玩家的
 *       —— 手动摆放不会被邻近的单根管子硬拽走；</li>
 *   <li>否则，<b>唯一一个可接轴</b> ⇒ 吸附过去（旁边只有一根管子时自动接上）；</li>
 *   <li>否则（空旷 / 多轴不确定）⇒ <b>听玩家的</b> ——
 *       <b>点地面顶面 ⇒ 竖直、点某面的侧面 ⇒ 那根水平轴</b>（报障 #11 的主治）。</li>
 * </ol>
 * 玩家那一个方向由方块层给 {@code context.getNearestLookingDirections()[0]}
 * —— <b>它是「看玩家点的是哪个面」的那一个</b>（原版实现会把 {@code 点击面的反面}
 * 提到首位），不是纯看向哪。
 *
 * @see com.rog.unit_operations.block.GasValveBlock 调用方（世界 ↔ 整数的换算都在那边）
 * @see GasConnection 六向「能不能接」的唯一真值点（本类只管拿到布尔之后怎么定轴）
 */
public final class GasValvePlacement {

    /** 工具类，不许实例化。 */
    private GasValvePlacement() {
    }

    // ── 方向 / 轴常量（🔴 唯一真值源已抽到 GasAxisPlacement，本处只是别名）────
    //
    //   2026-10-05「竖直方向」这一摊：气泵（GasPumpBlock）也要同一套「从六向邻管 +
    //   玩家方向推目标轴」的优先级 ⇒ 那一段连同这些常量搬去 GasAxisPlacement（唯一
    //   真值点），本类保留同名常量与同名方法<b>只为不改既有调用方与判据</b>。
    //   本类**剩下**的是阀门专有的编码（pipeAxis / facingForAxis / axisAlongFirstFor）——
    //   它与气泵的编码语义不同（见 GasPumpPlacement 的类 javadoc），刻意不合并。

    /** 下（= {@link GasAxisPlacement#DOWN}）。 */
    public static final int DOWN = GasAxisPlacement.DOWN;
    /** 上（= {@link GasAxisPlacement#UP}）。 */
    public static final int UP = GasAxisPlacement.UP;
    /** 北（= {@link GasAxisPlacement#NORTH}）。 */
    public static final int NORTH = GasAxisPlacement.NORTH;
    /** 南（= {@link GasAxisPlacement#SOUTH}）。 */
    public static final int SOUTH = GasAxisPlacement.SOUTH;
    /** 西（= {@link GasAxisPlacement#WEST}）。 */
    public static final int WEST = GasAxisPlacement.WEST;
    /** 东（= {@link GasAxisPlacement#EAST}）。 */
    public static final int EAST = GasAxisPlacement.EAST;
    /** 方向个数（= {@link GasAxisPlacement#DIR_COUNT}）。 */
    public static final int DIR_COUNT = GasAxisPlacement.DIR_COUNT;
    /** X 轴（= {@link GasAxisPlacement#AXIS_X}）。 */
    public static final int AXIS_X = GasAxisPlacement.AXIS_X;
    /** Y 轴（= {@link GasAxisPlacement#AXIS_Y}）。 */
    public static final int AXIS_Y = GasAxisPlacement.AXIS_Y;
    /** Z 轴（= {@link GasAxisPlacement#AXIS_Z}）。 */
    public static final int AXIS_Z = GasAxisPlacement.AXIS_Z;
    /** 轴的个数（= {@link GasAxisPlacement#AXIS_COUNT}）。 */
    public static final int AXIS_COUNT = GasAxisPlacement.AXIS_COUNT;

    /**
     * <b>每个方向落在哪根轴</b> —— 🔴 <b>同一张表</b>（{@link GasAxisPlacement#DIR_AXIS}），
     * 不是副本。判据 {@code 工具/check_gas_facing.py} 会跟着别名读到真表。
     */
    public static final int[] DIR_AXIS = GasAxisPlacement.DIR_AXIS;

    /** <b>某个方向的相反方向</b>（{@link GasAxisPlacement#opposite} 的别名）。 */
    public static int opposite(int dirIndex) {
        return GasAxisPlacement.opposite(dirIndex);
    }

    // ── 管轴 ──────────────────────────────────────────────────────────────

    /**
     * <b>{@code (facing, axis_along_first)} → 管轴</b> —— Create
     * {@code FluidValveBlock.getPipeAxis} 的逐字等价（见类 javadoc 的字节码原文）。
     *
     * @param facingIndex     {@code FACING} 的方向下标（0..5）
     * @param axisAlongFirst  {@code AXIS_ALONG_FIRST_COORDINATE} 属性值
     * @return 管轴下标（0..2）；恒 ≠ {@code DIR_AXIS[facingIndex]}
     * @throws IllegalArgumentException {@code facingIndex} 越界
     */
    public static int pipeAxis(int facingIndex, boolean axisAlongFirst) {
        requireDir(facingIndex);
        int facingAxis = DIR_AXIS[facingIndex];
        int seen = 0;
        for (int axis = 0; axis < AXIS_COUNT; axis++) {
            if (axis == facingAxis) {
                continue;
            }
            if (!axisAlongFirst) {
                return axis;                 // 头一根非 facing 轴
            }
            if (seen == 0) {
                seen = 1;                    // 吃掉「第一根」
                continue;
            }
            return axis;                     // 第二根
        }
        throw new IllegalStateException("Impossible axis.");
    }

    /**
     * <b>给定一根目标管轴与一个「偏好朝向」，挑一个能表达它的 {@code FACING}</b>。
     *
     * <p>🔴 {@code facing} 的轴<b>不能等于</b>目标轴（见类 javadoc 的硬事实）⇒
     * 偏好朝向落在目标轴上时换一根垂直的：<b>竖轴 ⇒ 北</b>（水平那根之一），
     * <b>否则 ⇒ 上</b>（竖直那根）。这两个默认与 {@code gen_gas_valve.py} 的
     * 轴→旋转表无关（渲染只看管轴），只关乎语义一致。
     *
     * @param targetAxis          目标管轴下标（0..2）
     * @param preferredFacingIndex 玩家 / 上下文给的偏好朝向（0..5）
     * @return 一个 {@code facing} 下标，其轴 ≠ 目标轴
     */
    public static int facingForAxis(int targetAxis, int preferredFacingIndex) {
        requireAxis(targetAxis);
        requireDir(preferredFacingIndex);
        if (DIR_AXIS[preferredFacingIndex] != targetAxis) {
            return preferredFacingIndex;
        }
        return targetAxis == AXIS_Y ? NORTH : UP;
    }

    /**
     * <b>反解 {@code axis_along_first}</b>：给定 {@code facing} 与目标管轴，返回那个
     * 让 {@link #pipeAxis(int, boolean)} 恰好等于目标轴的布尔值。
     *
     * <p>它就是 {@link #pipeAxis} 的反函数：目标轴在「两根非 facing 轴」里排第 0 ⇒
     * {@code false}，排第 1 ⇒ {@code true}。
     *
     * @param facingIndex {@code FACING} 的方向下标（0..5）
     * @param targetAxis  目标管轴下标（0..2）
     * @return {@code AXIS_ALONG_FIRST_COORDINATE} 的值
     * @throws IllegalArgumentException 目标轴与 {@code facing} 轴相同（无解）
     */
    public static boolean axisAlongFirstFor(int facingIndex, int targetAxis) {
        requireDir(facingIndex);
        requireAxis(targetAxis);
        int facingAxis = DIR_AXIS[facingIndex];
        if (facingAxis == targetAxis) {
            throw new IllegalArgumentException(
                    "管轴不能等于 facing 轴（getPipeAxis 只在非 facing 轴里挑）");
        }
        int seen = 0;
        for (int axis = 0; axis < AXIS_COUNT; axis++) {
            if (axis == facingAxis) {
                continue;
            }
            if (axis == targetAxis) {
                return seen == 1;
            }
            seen++;
        }
        throw new IllegalStateException("Impossible axis.");
    }

    // ── 六向邻管 → 管轴（🔴 实现已抽到 GasAxisPlacement，与气泵共用）──────────

    /** <b>某个轴上至少一侧能接</b>（{@link GasAxisPlacement#axisHasConnect} 的别名）。 */
    public static boolean axisHasConnect(boolean[] connects, int axis) {
        return GasAxisPlacement.axisHasConnect(connects, axis);
    }

    /** <b>唯一的「直管」轴</b>（{@link GasAxisPlacement#straightRunAxis} 的别名）。 */
    public static int straightRunAxis(boolean[] connects) {
        return GasAxisPlacement.straightRunAxis(connects);
    }

    /** <b>唯一一个有邻管可接的轴</b>（{@link GasAxisPlacement#singleConnectAxis} 的别名）。 */
    public static int singleConnectAxis(boolean[] connects) {
        return GasAxisPlacement.singleConnectAxis(connects);
    }

    /**
     * <b>放下阀门时管轴落在哪根轴</b> —— 报障 #9（不吸附）与 #11（竖不起来）的主治。
     *
     * <p>🔴 实现<b>不在这里</b>：整段优先级（直管 → 玩家轴 → 唯一可接轴 → 玩家轴）
     * 住在 {@link GasAxisPlacement#axisForPlacement} —— 与气泵
     * （{@link GasPumpPlacement}）<b>共用同一份</b>，本方法只是别名（保住既有调用方
     * 与自测第 40 组的锚点）。
     *
     * @param connects       六向读数（下标 = 方向下标）
     * @param playerDirIndex 玩家放下方向的<b>方向下标</b>（0..5）
     * @return 目标管轴下标（0..2）
     */
    public static int axisForPlacement(boolean[] connects, int playerDirIndex) {
        return GasAxisPlacement.axisForPlacement(connects, playerDirIndex);
    }

    // ── 内部工具 ──────────────────────────────────────────────────────────

    private static void requireDir(int dirIndex) {
        GasAxisPlacement.requireDir(dirIndex);
    }

    private static void requireAxis(int axis) {
        GasAxisPlacement.requireAxis(axis);
    }
}
