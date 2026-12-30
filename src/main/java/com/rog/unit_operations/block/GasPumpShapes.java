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
 * 工具脚本 {@code 工具/gen_gas_pump_assets.py}（只读预览模型、写 src 资产 + 打印本表）：
 * 逐 element 出一个整数盒（下取整 min、上取整 max，夹到 0..16），再贪心并到
 * {@link #MAX_BOXES}；用的是<b>全量模型（含手轮那 7 个 element）</b>——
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

    /** 🔴 每方块盒数上限 = 10（与 {@link GasShapes#MAX_BOXES} 同值同理由）。 */
    public static final int MAX_BOXES = 10;

    /** 方块水平中心（像素）—— blockstate y 旋转的轴。 */
    private static final double CENTER = 8.0;

    /**
     * <b>往复气泵的 authored 盒表</b>（像素，{@code facing=north}，全量模型）。
     * <p>盒是 {@code {minX, minY, minZ, maxX, maxY, maxZ}}，与 {@code Block.box} 入参同序。
     *
     * <h2>🔴 刻意保持：这张碰撞盒表<b>落后于模型</b>，是<b>故意的</b>，别当 bug 修（2026-10-04）</h2>
     * 用户 2026-10-04 要求「管道类方块要有黑色空腔（抽象的管道内壁）」⇒ 气泵的两个
     * <b>真管道口</b>（西 in / 东 out；南面传动座是结构件、不开）已由
     * {@code 工具/socket_lib.py#hollow_port} 换成<b>空心插座</b>（法兰环 + 四片管壁 + 黑底），
     * 模型里那两处端口<b>不再是实心</b>；但<b>本表仍按实心端口写</b>。
     * <h3>为什么这么选</h3>
     * 新表算出来：{@code gas_pump} = <b>10 盒 / 参照体积 2556</b>（用
     * {@code 工具/gen_gas_pump_assets.py} 打印）。过填上升 ⇒ 碰撞体比材料大 ⇒
     * <b>玩家会撞到端口里的空气</b>（看不见的墙）。⇒ <b>保持旧表（参照体积仍 2684）：碰撞
     * 仍把端口占住</b>，手感更好。**外观不受影响**（外观只看模型，不看碰撞）。
     * <h3>如果哪天要同步（把这张表换成新表），该改哪些数</h3>
     * <ul>
     *   <li>参照体积 <b>2684 → 2556</b>（盒数仍 10）；</li>
     *   <li>🔴 同时必须改<b>离线自测第 28 组</b>里独立写死的
     *       {@code GAS_PUMP_REF_VOLUME}（那是自测 owner 的文件，不在本类里）；</li>
     *   <li>改完请把本段说明一并更新（或删掉）—— 否则「刻意分歧」就变成「静默漂移」。</li>
     * </ul>
     * <p>🔸 <b>沿革（2026-10-06，逐字留）：上面那个「新表 2556」是<b>加流向牌之前</b>的数。</b>
     * 2026-10-06「转向定方向」轮给泵加了机盖前缘的流向牌（element {@code flow.sign}，
     * 3..13 / 12.75..13.75 / 2.3..3.35）⇒ 再跑生成器打印出来的新表是
     * <b>参照体积 2572</b>（盒数仍 10，盒组也换了几条边）。<b>本表仍刻意保持旧表</b>
     * （理由同上一段），所以这里<b>继续留着 2556</b> 这个「当时那个新表」的数 ——
     * 判据 {@code 工具/check_collision_table_policy.py} 钉的正是它。
     * ⇒ <b>要人拍</b>：把碰口的空气占住这条手感口径是否仍然成立（流向牌只多 16 px³，
     * 不影响那个判断），若哪天要同步，把 2556 一并改成 2572 并同步改判据。
     * <p>🔸 判据：{@code 工具/check_collision_table_policy.py} 钉住「本段说明仍在」+
     *    「本表仍是 10 盒」⇒ <b>删说明会红、悄悄换成新表也会红</b>。
     */
    private static final double[][] BOXES = {
            {0, 0, 2, 16, 13, 14},     // 机身主体（卧式缸体 + 进出口法兰 + 底脚）
            {1, 10, 1, 15, 11, 15},    // 缸体中段环箍
            {1, 12, 0, 15, 13, 15},    // 缸盖 + 四根拉杆（南）
            {3, 3, 0, 13, 4, 3},       // 缸体北段（十字头 / 活塞杆一侧，探出格外的部分被夹到 z=0）
            {3, 12, 6, 7, 15, 10},     // 手轮（西臂）
            {4, 4, 0, 12, 12, 2},      // 缸体圆柱（北，夹到 z=0..2）
            {5, 5, 13, 11, 11, 16},    // 南面应力口（传动座 + 轴段，探到 17.7 被夹到 16）
            {5, 11, 14, 11, 14, 15},   // 南面压力表
            {6, 12, 3, 10, 16, 13},    // 手轮（中轴盘体 + 轮毂 + 支撑颈）
            {9, 12, 6, 13, 15, 10},    // 手轮（东臂）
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
