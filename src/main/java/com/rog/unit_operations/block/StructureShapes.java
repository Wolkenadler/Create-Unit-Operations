/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>保留的 12 个静态方块的「一格 → 哪些长方体」的唯一权威</b> —— 一个
 * {@code net.minecraft} 的 import 都没有的纯类
 * （工程铁律 §四#10：能被离线自测验的代码必须与 MC 解耦）。
 *
 * <h2>覆盖谁</h2>
 * <ul>
 *   <li><b>光刻机 12 件结构件</b>：
 *       {@code casing / plinth / frame_post / frame_beam / wafer_stage / lens_barrel /
 *       control_panel / reticle_stage / source_chamber / viewport / vent_panel / fe_port}；</li>
 *   <li><b>两种竖炉 4 件结构件（2026-11-21）</b>：
 *       {@code heating_coil / top_cap / crucible / pull_chamber}（全部四向对称、无 BE）；</li>
 *   <li><b>重工业耐火炉 7 件新结构件（2026-11-22）</b>：
 *       {@code firebrick_base / firebrick_wall / iron_post / iron_beam / heat_window /
 *       exhaust_stack / winch_cap}（{@code heat_window} 为方向件，其余四向对称、无 BE）；</li>
 *   <li><b>直拉炉独立石墨/钢/云母套件 5 件（2026-11-22）</b>：
 *       {@code graphite_base / steel_post / steel_beam / mica_window / crystal_heater}
 *       —— 与区域熔炼炉的砖/铸铁/铜套件<b>零共用</b>（{@code mica_window} 为方向件，
 *       其余四向对称、无 BE）；</li>
 *   <li><b>直拉炉封闭钢塔外壳（2026-11-22 用户反馈）</b>：
 *       {@code steel_shell}（整格钢壳板，四向对称、无 BE）——
 *       把 Y3/Y4 原先敞开的钢桁架换成封闭钢壳，只留正面云母窗。</li>
 * </ul>
 * 它们是「结构检测式大型多方块」的<b>专用结构件</b>：本轮只做方块（拿到、放下、
 * 长得对、有碰撞），不写任何结构检测 / 成型 / 控制器逻辑。
 *
 * <h2>🔴 为什么形状的唯一真相必须放在纯类里</h2>
 * 同 {@link MachineShapes} / {@link PoolGeometry}：本项目没有客户端，碰撞盒"贴不贴合
 * 模型"在游戏里肉眼验不了，只能离线断言。写进纯类之后，离线自测可以逐块调用
 * {@link #authoredBoxes} / {@link #boxesPx}，把「盒数」「每盒非空」「不越出本格」
 * 「覆盖得住模型材料」「四个朝向都转得对」这几条钉死。
 * <p>⚠️ <b>不要顺手 import 一个 {@code Direction} 进来</b> —— 那会让自测里那批断言
 * 直接加载不了（症状是 {@code ExceptionInInitializerError: Not bootstrapped}）。
 * 「哪套朝向编号」由调用方按 {@link PoolGeometry#facingIndexFrom2D} 的口径保证。
 *
 * <h2>坐标系与朝向</h2>
 * <ul>
 *   <li><b>authored 局部</b> = 模型在 {@code FACING = north}（blockstate y=0）下的坐标，
 *       单位<b>像素</b>，落在<b>该方块自己的 0..16</b> 里；</li>
 *   <li><b>world 局部</b> = authored 盒绕<b>水平中心 {@code (8,*,8)}</b> 按 {@code facing}
 *       转到位（与 {@link PoolGeometry#rotateXZ} / {@link MachineShapes#rotateXZ} 逐字同源
 *       —— blockstate 的 {@code y} 旋转就是绕这个中心转）。</li>
 * </ul>
 * 朝向编号：{@code 0=north / 1=east / 2=south / 3=west}。
 *
 * <h2>🔴 数据是怎么从模型算出来的（算法，别凭记忆改数）</h2>
 * 工具脚本 {@code 工具/gen_part_shapes.py}（只读模型，不参与构建）：
 * <ol>
 *   <li><b>逐 element 出一个整数盒</b>：读它的 {@code from}/{@code to}
 *       （带 {@code rotation} 的 element 先绕 origin 转 8 个角再取包围盒），
 *       每轴<b>下取整 min、上取整 max</b>（保守：宁可大一点也绝不漏掉材料），
 *       再夹到该方块自己的 0..16 —— <b>探出本格外的装饰凸台在碰撞里被夹掉</b>
 *       （{@code control_panel} / {@code fe_port} 的正面凸出、{@code viewport} 的前沿）；
 *   </li>
 *   <li><b>贪心合并</b>（与 {@link MachineShapes} 同一算法）：反复挑「并集多出来的体积最小」
 *       的一对盒合并（含<b>负代价</b> —— 互相重叠的 element 合并后并集反而更小），
 *       直到只剩 <b>≤ {@link #MAX_BOXES}（= 10）</b> 个盒。</li>
 * </ol>
 * 为什么不是一个并集包围盒：<b>藤框/笼架式</b>模型（{@code frame_post} 的十字、
 * {@code source_chamber} 的开敞笼、{@code viewport} 的窗框）的单并集就是整格
 * ⇒ 玩家照样撞空气。多盒版贴着实体材料走，把空腔让出来。
 * <p>运行时不读 JSON、不算模型 —— 表就是真相。模型改了要重跑脚本再核对。
 *
 * <h2>🔴 「材料覆盖」判据（自测第 24 组）</h2>
 * 参照体积 {@code refVol} = 模型全部 element 整数盒的<b>并集</b>体积（离线数死）。
 * 因为每个最终盒都是若干 element 盒的并集 ⇒ 形状恒包含参照 ⇒ 覆盖率恒 1.000。
 * 自测据此断言两个方向：<b>覆盖得住</b>（shapeVol ≥ 0.98×refVol）与
 * <b>没填过头</b>（shapeVol ≤ 1.25×refVol）。
 * <p>⚠️ 上界取 1.25 而不是 {@link MachineShapes} 的 1.15：有件模型的 element
 * <b>互相重叠</b>（{@code lens_barrel} 的十字交叉），
 * 贪心合并会把四角填回，实际最高 <b>1.18×</b>（{@code lens_barrel}），仍远小于
 * 「整格填实」的（{@code lens_barrel} 若填成整格 = 1.54×）。
 *
 * <h2>⚠️ 它<b>验不到</b>什么</h2>
 * 「游戏里玩家撞上去手感对不对」—— 验不了，要有客户端。它保证的只有
 * 「每方块返回哪几个盒子、盒子在不在本格内、覆盖够不够、四个朝向转得对不对」。
 *
 * @see MachineShapes 机床 12 格（同一套"纯类 + 旋转 + 覆盖"口径的先例）
 * @see PoolGeometry 池子几何（同一套口径的另一个先例）
 */
public final class StructureShapes {

    private StructureShapes() {
    }

    // ── 朝向编号（与 PoolGeometry / MachineShapes 同一口径）────────────────────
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
     * 🔴 <b>每方块盒数上限 = 10</b>。
     * <p>{@code VoxelShape} 扛得住几十个盒，但碰撞检测每帧都要遍历它们
     * ⇒ 逐 element 一盒会把性能吃掉。
     * 生成器把每块贪心合并到 ≤ 本值。
     * <p>⚠️ 取 10 而不是 {@link MachineShapes} 的 8：为更复杂的结构件留一点余量；
     * 现行 12 件（光刻机结构件）在 8 / 10 下盒组<b>逐字相同</b>。
     */
    public static final int MAX_BOXES = 10;

    /** 方块水平中心（像素）—— blockstate y 旋转的轴。 */
    private static final double CENTER = 8.0;

    // ══════════════════════════════════════════════════════════════════════
    //  12 个方块的 id 与 authored 盒表（像素，0..16）
    // ══════════════════════════════════════════════════════════════════════
    //  🔴 顺序 = IDS 的顺序 = 盒表的顺序；indexOf 靠它把 id 映射成下标。
    //     改顺序 = 所有下标平移，自测第 24 组会全红（这是故意的）。
    //  🔸 2026-12-28：气体收集室 gas_chamber 已退役删除，原 1..12 顺移为 0..11。
    //     原 0..12 是旧 13 件（光刻机 12 件 + 收集室）。
    //  🔸 2026-11-21 F11b：原 0..12 是旧 13 件（顺序与值一字未动），
    //     13..16 是两种竖炉的 4 件新结构件（W3 追加在末尾）。
    //  🔸 2026-11-22：17..23 是重工业耐火炉的 7 件新结构件（追加在末尾，
    //     0..16 一字未动 ⇒ 光刻机与旧存档不受影响）。
    //  🔸 2026-11-22（直拉炉套件）：24..28 是直拉炉独立的石墨/钢/云母 5 件，
    //     同样只追加在末尾 —— 区域熔炼炉的 0..23 一字未动。
    //  🔸 2026-11-22（封闭钢塔）：29 是 steel_shell 钢壳板 —— 只追加在末尾，
    //     0..28 一字未动。
    //  ⚠️ 盒是 {minX, minY, minZ, maxX, maxY, maxZ}，与 Block.box 入参同序。

    /** 全部 12 个方块的注册 id（顺序 = 下面各表的行序）。 */
    public static final String[] IDS = {
            "casing",          // 0  机身壁板
            "plinth",          // 1  基座
            "frame_post",      // 2  框架立柱
            "frame_beam",      // 3  框架梁
            "wafer_stage",     // 4  晶圆台
            "lens_barrel",     // 5  投影物镜筒
            "control_panel",   // 6  主机柜
            "reticle_stage",   // 7  掩模台
            "source_chamber",  // 8  汞灯室
            "viewport",        // 9  观察窗
            "vent_panel",      // 10 通风栅板
            "fe_port",         // 11 电气接口块
    };

    /** 机身壁板 —— 模型是整格（1 盒 = 全格）。 */
    private static final double[][] CASING = {
            {0, 0, 0, 16, 16, 16},
    };

    /** 基座 —— 悬空底板 + 四角暖钢地脚（5 盒）。 */
    private static final double[][] PLINTH = {
            {0, 0, 0, 3, 3, 3},
            {0, 0, 13, 3, 3, 16},
            {0, 2, 0, 16, 16, 16},
            {13, 0, 0, 16, 3, 3},
            {13, 0, 13, 16, 3, 16},
    };

    /** 框架立柱 —— 中心方柱 + 四角立柱（十字镂空，5 盒）。 */
    private static final double[][] FRAME_POST = {
            {0, 0, 0, 2, 16, 2},
            {0, 0, 14, 2, 16, 16},
            {2, 0, 2, 14, 16, 14},
            {14, 0, 0, 16, 16, 2},
            {14, 0, 14, 16, 16, 16},
    };

    /** 框架梁 —— 5 层横带叠满整格（合并成 1 盒 = 全格）。 */
    private static final double[][] FRAME_BEAM = {
            {0, 0, 0, 16, 16, 16},
    };

    /** 晶圆台 —— 三层递减圆台，最高 10px（3 盒，上半是空气）。 */
    private static final double[][] WAFER_STAGE = {
            {1, 0, 1, 15, 7, 15},
            {2, 7, 2, 14, 9, 14},
            {3, 9, 3, 13, 10, 13},
    };

    /** 投影物镜筒 —— 八边形镜筒（element 互相重叠 ⇒ 合并成外接盒，全高）。 */
    private static final double[][] LENS_BARREL = {
            {1, 0, 1, 15, 16, 15},
    };

    /** 主机柜 —— 全格柜体 + 正面凸出仪表盘（凸出被夹掉 ⇒ 1 盒 = 全格）。 */
    private static final double[][] CONTROL_PANEL = {
            {0, 0, 0, 16, 16, 16},
    };

    /** 掩模台 —— 平台 + 四向夹爪（6 盒，最高 9px）。 */
    private static final double[][] RETICLE_STAGE = {
            {1, 0, 1, 15, 4, 15},
            {1, 4, 1, 4, 9, 4},
            {1, 4, 12, 4, 9, 15},
            {4, 4, 4, 12, 8, 12},
            {12, 4, 1, 15, 9, 4},
            {12, 4, 12, 15, 9, 15},
    };

    /** 汞灯室 —— 开敞笼架：顶底 + 四立柱 + 中央发光核（7 盒，侧向留缝）。 */
    private static final double[][] SOURCE_CHAMBER = {
            {1, 0, 1, 15, 3, 15},
            {1, 3, 1, 4, 14, 4},
            {1, 3, 12, 4, 14, 15},
            {1, 13, 1, 15, 16, 15},
            {4, 3, 4, 12, 13, 12},
            {12, 3, 1, 15, 14, 4},
            {12, 3, 12, 15, 14, 15},
    };

    /** 观察窗 —— 上下框 + 左右窗棂 + 居中玻璃薄片（5 盒，前后面留窗）。 */
    private static final double[][] VIEWPORT = {
            {0, 0, 0, 16, 2, 16},
            {0, 2, 0, 2, 14, 16},
            {0, 14, 0, 16, 16, 16},
            {2, 2, 7, 14, 14, 9},
            {14, 2, 0, 16, 14, 16},
    };

    /** 通风栅板 —— 模型是整格（1 盒 = 全格）。 */
    private static final double[][] VENT_PANEL = {
            {0, 0, 0, 16, 16, 16},
    };

    /** 电气接口块 —— 全格接线盒 + 四面端子 + 一面警示牌（凸出/薄牌被夹掉 ⇒ 全格）。 */
    private static final double[][] FE_PORT = {
            {0, 0, 0, 16, 16, 16},
    };

    /**
     * <b>12 个方块的 authored 盒表</b>（像素）—— 行序与 {@link #IDS} 逐字对应。
     * <p>{@code BOXES[i][b]} = {@code {minX, minY, minZ, maxX, maxY, maxZ}}。
     */
    private static final double[][][] BOXES = {
            CASING, PLINTH, FRAME_POST, FRAME_BEAM, WAFER_STAGE,
            LENS_BARREL, CONTROL_PANEL, RETICLE_STAGE, SOURCE_CHAMBER,
            VIEWPORT, VENT_PANEL, FE_PORT,
    };

    /** 每个方块在 {@link #IDS} / {@link #BOXES} 里的下标（自测与方块类共用，防漂移）。 */
    private static final java.util.Map<String, Integer> INDEX = index();

    private static java.util.Map<String, Integer> index() {
        java.util.Map<String, Integer> m = new java.util.HashMap<>();
        for (int i = 0; i < IDS.length; i++) {
            m.put(IDS[i], i);
        }
        return m;
    }

    /** 方块个数。 */
    public static int size() {
        return IDS.length;
    }

    /**
     * 方块 id → 下表下标。
     *
     * @param id 注册 id（{@link #IDS} 里的某一个）
     * @return 下标（0..{@link #size()}-1）
     * @throws IllegalArgumentException id 不在表里（拼错 id 时立刻炸，别静默给 0）
     */
    public static int indexOf(String id) {
        Integer i = INDEX.get(id);
        if (i == null) {
            throw new IllegalArgumentException("StructureShapes 里没有这个 id: " + id);
        }
        return i;
    }

    /** 该方块的 authored 盒数。 */
    public static int boxCount(int index) {
        requireIndex(index);
        return BOXES[index].length;
    }

    /**
     * 该方块的 authored 盒组（像素，未旋转）—— 返回<b>副本</b>，调用方改不动唯一真相源。
     *
     * @param index 下标（{@link #indexOf}）
     * @return 1..{@link #MAX_BOXES} 个 {@code {minX,minY,minZ,maxX,maxY,maxZ}}（像素，0..16）
     */
    public static double[][] authoredBoxes(int index) {
        requireIndex(index);
        double[][] src = BOXES[index];
        double[][] out = new double[src.length][];
        for (int i = 0; i < src.length; i++) {
            out[i] = src[i].clone();
        }
        return out;
    }

    /**
     * authored 局部像素 {@code (x,z)} → world 局部像素。绕 {@code (8,8)} 按 {@code facing}。
     * <p>四条分支逐字等于 {@link PoolGeometry#rotateXZ} / {@link MachineShapes#rotateXZ}：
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
     * <b>该方块在某一朝向下的盒组</b>（world 局部像素）—— 与
     * {@link MachineShapes#boxesPx} 同一算法：逐盒把 {@code (x,z)} 四角按 {@link #rotateXZ}
     * 转到 world 局部再取 min/max（绕中心转 90° 的整倍数 ⇒ 轴对齐盒仍是轴对齐盒）；
     * {@code y} 不受 {@code y} 旋转影响，原样保留。
     *
     * @param index  下标（{@link #indexOf}）
     * @param facing 水平朝向下标（0..3）
     * @return 与 {@link #authoredBoxes} 同长的盒组（world 局部像素）
     * @throws IllegalArgumentException 下标或朝向不认识
     */
    public static double[][] boxesPx(int index, int facing) {
        requireIndex(index);
        requireFacing(facing);
        double[][] src = BOXES[index];
        double[][] out = new double[src.length][];
        for (int i = 0; i < src.length; i++) {
            double[] b = src[i];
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

    private static void requireIndex(int index) {
        if (index < 0 || index >= BOXES.length) {
            throw new IllegalArgumentException("StructureShapes 下标越界: " + index);
        }
    }

    private static void requireFacing(int facing) {
        if (facing < 0 || facing >= FACING_COUNT) {
            throw new IllegalArgumentException("未知的水平朝向: " + facing);
        }
    }
}
