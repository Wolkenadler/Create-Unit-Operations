/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>智能气体管的碰撞 / 选中盒表（纯类，零 {@code net.minecraft} import）</b> ——
 * 2026-12-29 六臂建模：与 {@code gas_smart_pipe.json} 的 multipart 模型逐块对应。
 *
 * <h2>口径（与模型同一份几何）</h2>
 * <ul>
 *   <li><b>智能管芯（表头盒）</b> {@code [3,3,3]-[13,13,13]} —— 所有状态恒有（hub
 *       选择器无条件画智能外壳，10×10×10）；</li>
 *   <li><b>连接臂</b> 六向各一，8×8 管臂从方块面伸入 4 像素（Create
 *       {@code rim_connector} 的原尺寸：北 {@code [4,4,0]-[12,12,4]} 等）；</li>
 *   <li><b>死端管口法兰（rim）</b> 六向各一，10×10×2（Create {@code rim} 原尺寸：
 *       北 {@code [3,3,0]-[13,13,2]} 等）；只在 {@code cap_dir} 那一面画；</li>
 *   <li><b>孤立直管</b>（六臂全 false）：贯通 8×8 直管 + 两端法兰。
 *       {@code iso_x=false} 沿 Z（开口南北：{@code [4,4,0]-[12,12,16]}）；
 *       {@code iso_x=true} 沿 X（开口东西：{@code [0,4,4]-[16,12,12]}），与
 *       blockstate 的 {@code "y": 90} 旋转完全一致。</li>
 * </ul>
 *
 * <p><b>方向下标</b> = 原版 {@code Direction} 枚举序：
 * {@code DOWN=0, UP=1, NORTH=2, SOUTH=3, WEST=4, EAST=5}（逐条写死，不靠 ordinal 猜）。
 * 方块层 {@link GasSmartPipeBlock} 只负责把这里的整数像素盒转成 {@code VoxelShape}，
 * 并按 (open 位掩码, cap_dir, iso_x) 缓存；离线自测直接读本表。
 */
public final class GasSmartPipeShapes {

    private GasSmartPipeShapes() {
    }

    /** 下（= {@code Direction.DOWN.ordinal()}）。 */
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
    /** 没有死端管口（{@code cap_dir=none}）。 */
    public static final int NO_CAP = -1;

    /** 智能外壳（10×10×10，与模型 hub 的 housing element 同盒）。 */
    private static final int[] HUB = {3, 3, 3, 13, 13, 13};

    /**
     * 六向连接臂（8×8、从对应方块面伸入 4 像素；与 Create
     * {@code fluid_pipe/rim_connector/<dir>.json} 逐盒同尺寸）。
     * <p>顺序 = {@link #DOWN}/{@link #UP}/{@link #NORTH}/{@link #SOUTH}/{@link #WEST}/{@link #EAST}。
     */
    private static final int[][] ARM = {
            {4, 0, 4, 12, 4, 12},       // DOWN
            {4, 12, 4, 12, 16, 12},     // UP
            {4, 4, 0, 12, 12, 4},       // NORTH
            {4, 4, 12, 12, 12, 16},     // SOUTH
            {0, 4, 4, 4, 12, 12},       // WEST
            {12, 4, 4, 16, 12, 12},     // EAST
    };

    /**
     * 六向死端管口法兰（10×10×2；与 Create {@code fluid_pipe/rim/<dir>.json}
     * 逐盒同尺寸）。只在 {@code cap_dir} 指示的方向叠加在连接臂上（与 gas_pipe
     * 的 {@code cap_dir} 出口同规则）。
     */
    private static final int[][] RIM = {
            {3, 0, 3, 13, 2, 13},       // DOWN
            {3, 14, 3, 13, 16, 13},     // UP
            {3, 3, 0, 13, 13, 2},       // NORTH
            {3, 3, 14, 13, 13, 16},     // SOUTH
            {0, 3, 3, 2, 13, 13},       // WEST
            {14, 3, 3, 16, 13, 13},     // EAST
    };

    /** 孤立直管 · 沿 Z（iso_x=false）：贯通管身 [4,4,0]-[12,12,16] + 南北双法兰。 */
    private static final int[][] ISOLATED_Z = {
            {4, 4, 0, 12, 12, 16},
            {3, 3, 0, 13, 13, 2},
            {3, 3, 14, 13, 13, 16},
    };

    /** 孤立直管 · 沿 X（iso_x=true，模型 y=90）：贯通管身 [0,4,4]-[16,12,12] + 东西双法兰。 */
    private static final int[][] ISOLATED_X = {
            {0, 4, 4, 16, 12, 12},
            {0, 3, 3, 2, 13, 13},
            {14, 3, 3, 16, 13, 13},
    };

    /**
     * 算出一个方块状态的全部碰撞 / 选中盒。
     *
     * @param open   六向连接布尔（长度 {@link #DIR_COUNT}，下标见类 javadoc）
     * @param capDir 死端管口方向（{@link #NO_CAP} 或 0..5；与 gas_pipe 的
     *               {@code cap_dir} 同义：恰好一个真连接时是它的对面）
     * @param isoX   孤立直管是否沿 X（仅六向全 false 时有视觉 / 形状意义）
     * @return 盒表（每盒 = {@code {x1,y1,z1,x2,y2,z2}}，0..16 像素坐标）
     */
    public static int[][] boxes(boolean[] open, int capDir, boolean isoX) {
        if (open == null || open.length != DIR_COUNT) {
            throw new IllegalArgumentException(
                    "六向读数必须是长度 " + DIR_COUNT + " 的数组");
        }
        if (capDir < NO_CAP || capDir >= DIR_COUNT) {
            throw new IllegalArgumentException("未知的死端管口方向下标: " + capDir);
        }
        // 1 个管芯 + 最多 6 条连接臂 + (cap_dir 的臂 + 法兰)，孤立态 = 管芯 + 3 盒。
        int[][] out = new int[1 + DIR_COUNT + 2][];
        int n = 0;
        out[n++] = HUB.clone();
        boolean anyOpen = false;
        for (int d = 0; d < DIR_COUNT; d++) {
            if (open[d]) {
                anyOpen = true;
                out[n++] = ARM[d].clone();
            }
        }
        if (!anyOpen) {
            // 六臂全 false = 孤立态：画贯通直管 + 两端法兰（朝向由 iso_x 定）。
            int[][] iso = isoX ? ISOLATED_X : ISOLATED_Z;
            for (int[] b : iso) {
                out[n++] = b.clone();
            }
        } else if (capDir != NO_CAP) {
            // 单连接死端管口：连接臂 + 法兰叠在 cap_dir 那一面。
            out[n++] = ARM[capDir].clone();
            out[n++] = RIM[capDir].clone();
        }
        int[][] result = new int[n][];
        System.arraycopy(out, 0, result, 0, n);
        return result;
    }

    /** @return 智能外壳盒（拷贝）[3,3,3]-[13,13,13]。 */
    public static int[] hubBox() {
        return HUB.clone();
    }

    /** @return 某方向的连接臂盒（拷贝）；越界抛 {@link IllegalArgumentException}。 */
    public static int[] armBox(int dir) {
        requireDir(dir);
        return ARM[dir].clone();
    }

    /** @return 某方向的死端法兰盒（拷贝）；越界抛 {@link IllegalArgumentException}。 */
    public static int[] rimBox(int dir) {
        requireDir(dir);
        return RIM[dir].clone();
    }

    /** @return 孤立直管的盒表（拷贝；{@code isoX=false} 沿 Z，{@code true} 沿 X）。 */
    public static int[][] isolatedBoxes(boolean isoX) {
        int[][] src = isoX ? ISOLATED_X : ISOLATED_Z;
        int[][] out = new int[src.length][];
        for (int i = 0; i < src.length; i++) {
            out[i] = src[i].clone();
        }
        return out;
    }

    private static void requireDir(int dir) {
        if (dir < 0 || dir >= DIR_COUNT) {
            throw new IllegalArgumentException("未知的方向下标: " + dir);
        }
    }
}
