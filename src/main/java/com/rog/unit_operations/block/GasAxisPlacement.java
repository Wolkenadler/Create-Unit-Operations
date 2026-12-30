/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>「放下一个气体方向件时，它的功能轴落在哪根轴」的全部算术 —— 阀门与气泵共用的
 * 唯一真值点：纯类、零 {@code net.minecraft} import</b>。
 *
 * <h2>🔴 为什么要把它从 {@link GasValvePlacement} 里抽出来（本工程明令：不许两本账）</h2>
 * 2026-10-05 的「竖直方向」这一摊要给 <b>往复气泵</b>（{@link GasPumpBlock}）也写放置逻辑。
 * 对照两件发现：<b>「功能轴」的语义不同</b>（阀门是「沿管轴可穿过」；气泵是
 * 「进气面 → 出气面」，还多一条「传动面必须垂直于功能轴」的硬约束），
 * <b>但「怎么从六向邻管 + 玩家点的那个面推出目标轴」这一步是逐字相同的</b>：
 * <ol>
 *   <li>唯一「直管」轴（正反两侧都能接）⇒ 对齐；</li>
 *   <li>否则玩家意图轴若能接 ⇒ 听玩家的；</li>
 *   <li>否则唯一可接轴 ⇒ 吸附；</li>
 *   <li>否则听玩家的（空旷处：点顶/底面 ⇒ 竖直、点侧面 ⇒ 那根水平轴）。</li>
 * </ol>
 * ⇒ 把这一段（连同它的方向序 / 轴序 / 六个方向的相反 / 「哪些轴能接」的小工具）
 * 抽到本类，<b>阀门与气泵都只调这里</b>。两件各自<b>剩下</b>的部分（怎么把目标轴
 * 编码成 {@code FACING + axis_along_first}、进气面/出气面怎么落）留在各自的纯类里
 * —— 那部分语义确实不同，见 {@link GasValvePlacement} / {@link GasPumpPlacement}
 * 的类 javadoc，<b>刻意不合并</b>。
 *
 * <h2>🔴 编号口径（与「属性名 + 值」的存档 / blockstate 是同一套）</h2>
 * <ul>
 *   <li><b>方向下标</b> {@code 0..5} = {@code DOWN, UP, NORTH, SOUTH, WEST, EAST}
 *       —— 逐字等于原版 {@code Direction} 的枚举序；</li>
 *   <li><b>轴下标</b> {@code 0..2} = {@code X, Y, Z}
 *       —— 逐字等于原版 {@code Direction.Axis} 的枚举序。</li>
 * </ul>
 *
 * @see GasValvePlacement 阀门侧的编码（{@code pipeAxis} 等）—— 调用本类的定轴优先级
 * @see GasPumpPlacement 气泵侧的编码（进气面 / 出气面 / 传动面）—— 调用本类的定轴优先级
 * @see GasConnection 六向「能不能接」的唯一真值点（本类只管拿到布尔之后怎么定轴）
 */
public final class GasAxisPlacement {

    /** 工具类，不许实例化。 */
    private GasAxisPlacement() {
    }

    // ── 方向下标（= 原版 Direction 枚举序）────────────────────────────────
    /** 下。 */
    public static final int DOWN = 0;
    /** 上。 */
    public static final int UP = 1;
    /** 北。 */
    public static final int NORTH = 2;
    /** 南。 */
    public static final int SOUTH = 3;
    /** 西。 */
    public static final int WEST = 4;
    /** 东。 */
    public static final int EAST = 5;
    /** 方向个数。 */
    public static final int DIR_COUNT = 6;

    // ── 轴下标（= 原版 Direction.Axis 枚举序 = Create Iterate.axes 序）──────
    /** X 轴。 */
    public static final int AXIS_X = 0;
    /** Y 轴。 */
    public static final int AXIS_Y = 1;
    /** Z 轴。 */
    public static final int AXIS_Z = 2;
    /** 轴的个数。 */
    public static final int AXIS_COUNT = 3;

    /**
     * <b>每个方向落在哪根轴</b>（下标 = 方向下标，值 = 轴下标）。
     * <p>与 Create {@code Iterate.axes = Direction.Axis.values() = [X, Y, Z]} 同一把尺。
     */
    public static final int[] DIR_AXIS = {
            AXIS_Y,   // DOWN
            AXIS_Y,   // UP
            AXIS_Z,   // NORTH
            AXIS_Z,   // SOUTH
            AXIS_X,   // WEST
            AXIS_X,   // EAST
    };

    /**
     * <b>某个方向的相反方向</b> —— {@code DOWN↔UP(0↔1)} / {@code NORTH↔SOUTH(2↔3)}
     * / {@code WEST↔EAST(4↔5)}。三对恰好都是「偶数 ↔ 偶数+1」⇒ 一个异或就够，
     * 不用查表、也不可能写错。
     *
     * @param dirIndex 方向下标（0..5）
     * @return 相反方向的下标
     */
    public static int opposite(int dirIndex) {
        requireDir(dirIndex);
        return dirIndex ^ 1;
    }

    /**
     * <b>某个轴上，正反两侧里至少有一侧能接</b>。
     *
     * @param connects 六向「能不能接」的读数（下标 = 方向下标；长度须为 {@link #DIR_COUNT}）
     * @param axis     轴下标（0..2）
     * @return 有一侧能接 ⇒ {@code true}
     */
    public static boolean axisHasConnect(boolean[] connects, int axis) {
        requireConnects(connects);
        requireAxis(axis);
        return connects[firstDirOfAxis(axis)] || connects[opposite(firstDirOfAxis(axis))];
    }

    /**
     * <b>唯一的「直管」轴</b>：该轴<b>正反两侧都能接</b>。命中多个（拐角 / 三通）或
     * 一个都没有 ⇒ {@code -1}（不确定，交回调用方）。
     *
     * @param connects 六向读数
     * @return 轴下标；不确定时 {@code -1}
     */
    public static int straightRunAxis(boolean[] connects) {
        requireConnects(connects);
        int found = -1;
        for (int axis = 0; axis < AXIS_COUNT; axis++) {
            int a = firstDirOfAxis(axis);
            if (connects[a] && connects[opposite(a)]) {
                if (found >= 0) {
                    return -1;               // 两个轴都成一线 ⇒ 不猜
                }
                found = axis;
            }
        }
        return found;
    }

    /**
     * <b>唯一一个有邻管可接的轴</b>（只要求该轴至少一侧能接）。命中两个轴
     * （拐角 / 三通 / 两侧不同轴）或零个 ⇒ {@code -1}。
     *
     * @param connects 六向读数
     * @return 轴下标；不确定时 {@code -1}
     */
    public static int singleConnectAxis(boolean[] connects) {
        requireConnects(connects);
        int found = -1;
        for (int axis = 0; axis < AXIS_COUNT; axis++) {
            if (axisHasConnect(connects, axis)) {
                if (found >= 0) {
                    return -1;
                }
                found = axis;
            }
        }
        return found;
    }

    /**
     * <b>放下方向件时功能轴落在哪根轴</b> —— 报障 #9（不吸附）与 #11（竖不起来）的主治。
     *
     * <p>优先级（逐条理由见类 javadoc）：
     * <ol>
     *   <li>唯一「直管」轴（{@link #straightRunAxis}）⇒ 对齐；</li>
     *   <li>玩家意图轴（{@link #DIR_AXIS}{@code [playerDirIndex]}）若能接 ⇒ 听玩家的；</li>
     *   <li>唯一可接轴（{@link #singleConnectAxis}）⇒ 吸附；</li>
     *   <li>否则 ⇒ 玩家意图轴（空旷处手动摆放：点顶面竖直、点侧面躺下）。</li>
     * </ol>
     *
     * @param connects       六向读数（下标 = 方向下标）
     * @param playerDirIndex 玩家放下方向的<b>方向下标</b>（0..5）
     * @return 目标功能轴下标（0..2）
     */
    public static int axisForPlacement(boolean[] connects, int playerDirIndex) {
        requireConnects(connects);
        requireDir(playerDirIndex);

        int run = straightRunAxis(connects);
        if (run >= 0) {
            return run;
        }
        int playerAxis = DIR_AXIS[playerDirIndex];
        if (axisHasConnect(connects, playerAxis)) {
            return playerAxis;
        }
        int single = singleConnectAxis(connects);
        if (single >= 0) {
            return single;
        }
        return playerAxis;
    }

    // ── 内部工具 ──────────────────────────────────────────────────────────

    /** 某轴的两个方向里「排前面」的那一个（DOWN/WEST/NORTH 三选一，按方向下标取小）。 */
    static int firstDirOfAxis(int axis) {
        return switch (axis) {
            case AXIS_X -> WEST;
            case AXIS_Y -> DOWN;
            default -> NORTH;
        };
    }

    static void requireDir(int dirIndex) {
        if (dirIndex < 0 || dirIndex >= DIR_COUNT) {
            throw new IllegalArgumentException("未知的方向下标: " + dirIndex);
        }
    }

    static void requireAxis(int axis) {
        if (axis < 0 || axis >= AXIS_COUNT) {
            throw new IllegalArgumentException("未知的轴下标: " + axis);
        }
    }

    static void requireConnects(boolean[] connects) {
        if (connects == null || connects.length != DIR_COUNT) {
            throw new IllegalArgumentException(
                    "六向读数必须是长度 " + DIR_COUNT + " 的数组");
        }
    }
}
