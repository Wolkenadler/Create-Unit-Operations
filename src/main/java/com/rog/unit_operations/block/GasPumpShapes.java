/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>往复气泵（{@code gas_pump}）的「一格 → 哪些长方体」的唯一权威</b> ——
 * 与 {@link GasShapes} / {@link StructureShapes} / {@link MachineShapes} 同款：
 * 一个 {@code net.minecraft} 的 import 都没有的纯类
 * （工程铁律：能被离线自测验的代码必须与 MC 解耦）。
 *
 * <h2>为什么它<b>不</b>并进 {@link GasShapes}</h2>
 * 气体族那三件是「没有方块实体的静态薄壳」，本泵是「带 BE + 手轮 BER + 开关 NBT」
 * 的另一支。并进去会让 {@code GasShapes.size()==3} 与自测第 26 组一起改，
 * 违反本轮的「只追加、不重排既有内容」纪律 ⇒ 单开一份，只装这一件。
 *
 * <h2>坐标系与朝向</h2>
 * <ul>
 *   <li><b>authored 局部</b> = 模型在 {@code FACING = north}（blockstate y=0）下的坐标，
 *       单位<b>像素</b>，落在该方块自己的 0..16 里；</li>
 *   <li><b>world 局部</b> = authored 盒绕水平中心 {@code (8,*,8)} 按 {@code facing}
 *       转到位（与 {@link PoolGeometry#rotateXZ} / {@link GasShapes#rotateXZ} 逐字同源）。</li>
 * </ul>
 * 朝向编号：{@code 0=north / 1=east / 2=south / 3=west}。
 *
 * <h2>🔴 盒表是怎么算出来的（算法，别凭记忆改数）</h2>
 * 工具脚本 {@code 工具/gen_gas_pump_assets.py}（{@code --check} 只读校验、只打印本表不写盘）：
 * 逐 element 出一个整数盒（下取整 min、上取整 max，夹到 0..16），再贪心并到
 * {@link #MAX_BOXES}（当前 20）；用的是<b>全量模型（123 elements，含手轮那 7 个 element 与流向牌）</b>——
 * 手轮是实心件，玩家不该从它中间穿过去。
 * <p>🔸 手轮扫掠半径 4.99 px（美术侧 {@code clearance_violations()} 对 R 版输出 NONE）
 * ⇒ 任意旋转角下它的水平外接都落在 x/z ∈ [3.01,12.99]（本格内，也在本表 x/z 的跨度内）。
 * 本表是<b>静态</b>的（按 authored 朝向算一次），BER 转手轮不改它；手轮的扫掠区
 * 与机身材料不相交 ⇒ 不穿模。
 *
 * <h2>⚠️ 它<b>验不到</b>什么</h2>
 * 「游戏里玩家撞上去手感对不对」—— 要有客户端。它保证的只有
 * 「返回哪几个盒子、盒子在不在本格内、覆盖够不够、四个朝向转得对不对」。
 *
 * @see GasShapes 气体族三件的姊妹纯类（同一套口径）
 * @see GasPumpBlock 搬运本表的方块层
 */
public final class GasPumpShapes {

    private GasPumpShapes() {
    }

    /** 注册 id（本类只装这一件）。 */
    public static final String ID = "gas_pump";

    // ── 朝向编号（与 PoolGeometry / GasShapes 同一口径）──────────────────
    /** 北（authored，blockstate y=0）。 */
    public static final int NORTH = 0;
    /** 东。 */
    public static final int EAST = 1;
    /** 南。 */
    public static final int SOUTH = 2;
    /** 西。 */
    public static final int WEST = 3;
    /** 水平朝向的个数。 */
    public static final int FACING_COUNT = 4;

    /**
     * 🔴 每方块盒数上限 = 20 —— 2026-12-30 按用户要求把碰撞箱同步当前全量模型后的盒数
     * （{@code TARGET_BOXES = 20}，共 20 盒；与 {@link GasShapes} 不再同值，气泵单独细化）。
     */
    public static final int MAX_BOXES = 20;

    /** 方块水平中心（像素）—— blockstate y 旋转的轴。 */
    private static final double CENTER = 8.0;

    /**
     * <b>往复气泵的 authored 盒表</b>（像素，{@code facing=north}，全量模型 123 elements）。
     * <p>盒是 {@code {minX, minY, minZ, maxX, maxY, maxZ}}，与 {@code Block.box} 入参同序。
     *
     * <h2>🔴 2026-12-30：已按用户要求同步当前全量模型（不再「刻意落后」）</h2>
     * 用户 2026-12-30 要求「给往复气泵的模型细化一下碰撞箱，然后改一下破坏时的粒子效果」⇒
     * 本表由 {@code 工具/gen_gas_pump_assets.py}（{@code TARGET_BOXES = 20}）按当前全量模型
     * （含手轮 7 件 / 流向牌，共 123 elements）重新生成：
     * <ul>
     *   <li>盒数 <b>10 → 20</b>（{@link #MAX_BOXES} 同步 10 → 20）；</li>
     *   <li>参照体积（整数 element 盒并集）<b>2556 px³</b>；</li>
     *   <li>本表并集体积 <b>2620 px³</b>，过填 <b>1.025</b>（2.5%；旧 10 盒表为 3004 / 1.175）；</li>
     *   <li>逐盒仍为整数、0..16、正体积；盒数 ≤ {@link #MAX_BOXES}；四朝向 + 竖形态由
     *       {@link #boxesPx(int, boolean)} 从同一张表派生。</li>
     * </ul>
     * <p>🔸 <b>沿革（逐字留）</b>：2026-10-04 曾<b>刻意保持</b>旧表（10 盒 / 参照体积 2684），
     * 因为当时两个真管道口（西 in / 东 out）改成空心插座后新表是 10 盒 / 参照 2556，
     * 担心「玩家撞到端口里的空气（看不见的墙）」；2026-10-06 加流向牌（element
     * {@code flow.sign}）后当时的「新表」参照体积变为 2572。2026-12-30 模型细化为
     * 123 elements 后用户明确要求细化碰撞箱 ⇒ 采用 target=20 的<b>新同步表</b>
     * （20 盒 / 参照 2556 / 并集 2620 / 过填 1.025），旧「碰撞盒刻意落后于模型」策略结束。
     * <p>🔸 判据：{@code 工具/check_collision_table_policy.py} 钉住这张新同步表
     * （盒数 20 + 2556 / 2620 / 1.025 + 本说明段）；改动表而不更新说明/判据，或退回旧表，
     * 都会红。
     * <p>算法（别凭记忆改数）：生成器对每个 element 取整数外接盒（下取整 min、上取整 max、
     * 夹到 0..16），再贪心合并到 {@code TARGET_BOXES = 20}；用的是<b>全量模型（含手轮）</b>
     * ——手轮是实心件，玩家不该从它中间穿过去。手轮扫掠半径 4.99 px ⇒ 任意旋转角下它的水平
     * 外接都落在 x/z ∈ [3.01,12.99]；本表是静态的（按 authored 朝向算一次），BER 转手轮不改它。
     */
    private static final double[][] BOXES = {
            {0, 1, 2, 2, 12, 4},       // 西进气管口 · 北半法兰
            {0, 1, 12, 2, 12, 14},     // 西进气管口 · 南半法兰
            {0, 3, 3, 2, 4, 13},       // 西进气管口 · 下缘
            {0, 12, 3, 2, 13, 13},     // 西进气管口 · 上缘
            {1, 0, 2, 15, 1, 5},       // 北侧底脚 / 滑撬
            {1, 0, 11, 5, 1, 14},      // 西南底脚
            {1, 4, 4, 2, 12, 12},      // 进气管口内壁（西）
            {2, 0, 2, 14, 13, 14},     // 泵壳主体 + 底座 + 部分手轮
            {3, 12, 2, 13, 14, 4},     // 机盖前缘 + 流向牌 + 缸盖北段
            {3, 12, 6, 13, 15, 10},    // 手轮（横臂上部）
            {4, 4, 0, 12, 12, 3},      // 缸体北段（夹到 z=0..3）
            {5, 5, 13, 11, 11, 16},    // 南面传动座（应力口，夹到 z=16）
            {6, 12, 3, 10, 15, 13},    // 手轮（中轴盘体 / 支撑颈）
            {6, 15, 6, 10, 16, 10},    // 手轮（顶缘 / 轮毂最高段）
            {11, 0, 11, 15, 1, 14},    // 东南底脚
            {14, 1, 2, 16, 12, 4},     // 东出气管口 · 北半法兰
            {14, 1, 12, 16, 12, 14},   // 东出气管口 · 南半法兰
            {14, 3, 3, 16, 4, 13},     // 东出气管口 · 下缘
            {14, 4, 4, 15, 12, 12},    // 出气管口内壁（东）
            {14, 12, 3, 16, 13, 13},   // 东出气管口 · 上缘
    };

    /** 盒数（自测与方块层共用）。 */
    public static int boxCount() {
        return BOXES.length;
    }

    /**
     * authored 盒组（像素，未旋转）—— 返回<b>副本</b>，调用方改不动唯一真相源。
     *
     * @return 1..{@link #MAX_BOXES} 个 {@code {minX,minY,minZ,maxX,maxY,maxZ}}（像素，0..16）
     */
    public static double[][] authoredBoxes() {
        double[][] out = new double[BOXES.length][];
        for (int i = 0; i < BOXES.length; i++) {
            out[i] = BOXES[i].clone();
        }
        return out;
    }

    // 🔸 沿革（2026-10-04）：这里原有 `public static String facingKeySuffix(int facing)`
    //   （水平朝向下标 → north/east/south/west 的方向名后缀），曾为**气泵护目镜的
    //   「朝向：北/东/南/西」那一行**提供 lang 键后缀。该行按用户 2026-10-04 裁定
    //   （「**朝向这种有点多余了**，最基本的就是里面有什么、状态是什么」）删除后，
    //   本方法**再无任何生产调用方** ⇒ 连同 `UnitOperationsSelfTest` 第 60 组里那 6 条
    //   纯类断言一并删除（**「绿但没人调用」的形态**：判据还在替一个没人用的函数守门）。
    //   🔴 若将来又给泵加回朝向读数：本处与 `UnitOperationsSelfTest` 第 60 组**一起**加回。
    //   ⚠️ 一并失效的还有 `block/MachineCoolant.java:100` 那句「形态照抄
    //   {@code GasPumpShapes#facingKeySuffix}」的**形态参照**（那个文件不在本摊名下，
    //   已回报给主 agent 转交）。

    /**
     * authored 局部像素 {@code (x,z)} → world 局部像素。绕 {@code (8,8)} 按 {@code facing}。
     * <p>四条分支逐字等于 {@link GasShapes#rotateXZ} / {@link PoolGeometry#rotateXZ}：
     * north 不变 / east {@code (-dz,dx)} / south {@code (-dx,-dz)} / west {@code (dz,-dx)}。
     *
     * @param x      authored x（像素）
     * @param z      authored z（像素）
     * @param facing 水平朝向下标（0..3）
     * @return {@code {x', z'}}（world 局部像素）
     */
    public static double[] rotateXZ(double x, double z, int facing) {
        requireFacing(facing);
        double dx = x - CENTER;
        double dz = z - CENTER;
        double rx;
        double rz;
        switch (facing) {
            case EAST -> {
                rx = -dz;
                rz = dx;
            }
            case SOUTH -> {
                rx = -dx;
                rz = -dz;
            }
            case WEST -> {
                rx = dz;
                rz = -dx;
            }
            default -> {
                rx = dx;
                rz = dz;
            }
        }
        return new double[] {CENTER + rx, CENTER + rz};
    }

    /**
     * <b>本方块在某一朝向下的盒组</b>（水平形态）—— 等价于
     * {@link #boxesPx(int, boolean) boxesPx(facing, false)}。
     *
     * @param facing 水平朝向下标（0..3）
     * @return 与 {@link #authoredBoxes} 同长的盒组（world 局部像素）
     * @throws IllegalArgumentException 朝向不认识
     */
    public static double[][] boxesPx(int facing) {
        return boxesPx(facing, false);
    }

    /**
     * <b>把 authored 盒绕 Z 轴（水平中心 8,8）转 90°</b> —— 「竖起来」的几何，
     * 对应模型 {@code gas_pump_body_vert.json}（由生成器把 authored 机身按同一变换烘出来）。
     *
     * <p>变换（与生成器的旋转逐字同源）：{@code (x, y) -> (16 - y, x)}；盒
     * {@code [x0,y0,z0,x1,y1,z1] -> [16-y1, x0, z0, 16-y0, x1, z1]}。
     * 90° 的整数倍 ⇒ 轴对齐盒仍是轴对齐盒，且端点仍是整数（碰撞盒表不另开一份）。
     *
     * @param box {@code {minX,minY,minZ,maxX,maxY,maxZ}}（像素）
     * @return 转好的盒（新数组）
     */
    public static double[] rotateZ90(double[] box) {
        if (box == null || box.length != 6) {
            throw new IllegalArgumentException("盒必须是长度 6 的数组");
        }
        return new double[] {16.0 - box[4], box[0], box[2], 16.0 - box[1], box[3], box[5]};
    }

    /**
     * <b>本方块在某一朝向 + 形态下的盒组</b>（world 局部像素）—— 与
     * {@link GasShapes#boxesPx} 同一算法，多一道「竖起来」的前置旋转。
     *
     * @param facing   水平朝向下标（0..3）
     * @param vertical {@code true} = 竖起来（气缸沿 Y，对应 {@code axis_along_first=true}）
     * @return 与 {@link #authoredBoxes} 同长的盒组（world 局部像素）
     * @throws IllegalArgumentException 朝向不认识
     */
    public static double[][] boxesPx(int facing, boolean vertical) {
        requireFacing(facing);
        double[][] out = new double[BOXES.length][];
        for (int i = 0; i < BOXES.length; i++) {
            double[] b = vertical ? rotateZ90(BOXES[i]) : BOXES[i];
            double loX = Double.POSITIVE_INFINITY;
            double hiX = Double.NEGATIVE_INFINITY;
            double loZ = Double.POSITIVE_INFINITY;
            double hiZ = Double.NEGATIVE_INFINITY;
            for (double x : new double[] {b[0], b[3]}) {
                for (double z : new double[] {b[2], b[5]}) {
                    double[] r = rotateXZ(x, z, facing);
                    loX = Math.min(loX, r[0]);
                    hiX = Math.max(hiX, r[0]);
                    loZ = Math.min(loZ, r[1]);
                    hiZ = Math.max(hiZ, r[1]);
                }
            }
            out[i] = new double[] {loX, b[1], loZ, hiX, b[4], hiZ};
        }
        return out;
    }

    private static void requireFacing(int facing) {
        if (facing < 0 || facing >= FACING_COUNT) {
            throw new IllegalArgumentException("未知的水平朝向: " + facing);
        }
    }
}
