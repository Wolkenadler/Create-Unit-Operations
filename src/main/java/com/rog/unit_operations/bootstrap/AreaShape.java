/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

/**
 * <b>纯数学</b>：范围操作的"平面形状" —— <b>零 {@code net.minecraft} import</b>。
 *
 * <h2>🔴 为什么单独一个类</h2>
 * 工程总纲 §四 #10：判据必须能<b>注入即红</b>，纯逻辑类承担离线自测。
 * 「往哪个轴展开、3×3 是哪 9 个偏移」是纯整数几何，跟 MC 毫无关系 ⇒
 * 抽在这里，{@code dev/UnitOperationsSelfTest} 就能在不启动 FML 的 JVM 里验它。
 *
 * <h2>🔴 为什么要写成"公用形状"而不是只服务锹</h2>
 * 合金镐/锹的范围采掘选的是"<b>垂直于主轴的那个平面</b>"，锹铲草径用的是
 * "<b>垂直于点击面</b>"——<b>两者是同一个几何</b>，只是轴的来源不同
 * （一个来自视线，一个来自点击面）。所以这里只暴露"给定法线 → 平面偏移"，
 * 谁都能用；<b>本轮只接锹</b>，不动镐/锄（避免并发区交叉）。
 *
 * <h2>方向用 {@code int} 而不是 {@code Direction}</h2>
 * 本类要在没有 MC 的 JVM 里加载 ⇒ <b>签名里一个 MC 类型都不能有</b>。
 * 轴用 {@link #AXIS_X}/{@link #AXIS_Y}/{@link #AXIS_Z} 三个 int 表示。
 */
public final class AreaShape {

    /** 范围半径。半径 1 ⇒ 边长 3 ⇒ 3×3。 */
    public static final int RADIUS = 1;

    /** 轴：X（法线沿 x ⇒ 平面在 y-z 上）。 */
    public static final int AXIS_X = 0;
    /** 轴：Y（法线沿 y ⇒ 平面在 x-z 上）。地面铲草径走这条。 */
    public static final int AXIS_Y = 1;
    /** 轴：Z（法线沿 z ⇒ 平面在 x-y 上）。 */
    public static final int AXIS_Z = 2;

    private AreaShape() {
    }

    /** 3×3 平面的格子数 —— <b>含中心</b>，恒为 9。 */
    public static int cellCount() {
        int side = 2 * RADIUS + 1;
        return side * side;
    }

    /**
     * 由法线分量挑出主轴：<b>绝对值最大的那个分量</b>。
     *
     * <p>返回 {@link #AXIS_X}/{@link #AXIS_Y}/{@link #AXIS_Z}。
     * 平手时的取舍与 {@code ModEvents} 范围采掘一致（先 x、再 y、再 z），
     * 这样两条路径在同一条视线上选出的平面<b>不会打架</b>。
     *
     * @param nx 法线 x 分量（可正可负；只看绝对值）
     * @param ny 法线 y 分量
     * @param nz 法线 z 分量
     */
    public static int dominantAxis(double nx, double ny, double nz) {
        double ax = Math.abs(nx);
        double ay = Math.abs(ny);
        double az = Math.abs(nz);
        if (ax >= ay && ax >= az) {
            return AXIS_X;
        }
        if (ay >= az) {
            return AXIS_Y;
        }
        return AXIS_Z;
    }

    /**
     * 垂直于 {@code axis} 轴的 3×3 平面偏移，<b>含中心</b>，共 {@link #cellCount()} 行，
     * 每行 {@code {dx, dy, dz}}。
     *
     * <p>不变量：<b>axis 方向的分量恒为 0</b> ⇒ 结果是"垂直于该法线的一个平面"。
     * 中心 {@code {0,0,0}} 一定在原点；遍历顺序为先外层 {@code a}、后内层 {@code b}，
     * 与既有范围采掘的双层循环一致。
     *
     * <p>轴向映射：{@link #AXIS_X} ⇒ {@code {0,a,b}}；{@link #AXIS_Y} ⇒ {@code {a,0,b}}；
     * 其余（{@link #AXIS_Z}）⇒ {@code {a,b,0}}。
     */
    public static int[][] planeOffsets(int axis) {
        int[][] out = new int[cellCount()][3];
        int i = 0;
        for (int a = -RADIUS; a <= RADIUS; a++) {
            for (int b = -RADIUS; b <= RADIUS; b++) {
                out[i++] = switch (axis) {
                    case AXIS_X -> new int[] {0, a, b};
                    case AXIS_Y -> new int[] {a, 0, b};
                    default -> new int[] {a, b, 0};
                };
            }
        }
        return out;
    }
}
