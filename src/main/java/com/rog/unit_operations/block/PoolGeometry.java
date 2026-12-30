/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>两个池子的「朝向 → 几何」的唯一真相</b> —— 一个 {@code net.minecraft} 的
 * import 都没有的纯类（工程铁律 §四#10：能被离线自测验的代码必须与 MC 解耦）。
 *
 * <h2>🔴 为什么要有这个类</h2>
 * 电解池的电极有<b>三处</b>必须描述同一个盒子：命中盒（{@code ElectrolysisCellBlock#getShape}）、
 * 渲染位置（{@code ElectrolysisCellRenderer}）、阳极/阴极判定
 * （{@code ElectrolysisCellBlock#electrodeSideOf}）。
 * 只要这三处各自写死一份绝对坐标，方块一转就会「看得见的柱子和打得中的柱子错位」
 * ⇒ 方案②（瞄着柱子插电极）当场失效。
 * <p>⇒ 全部改成从<b>这里的同一份 authored 局部坐标</b> + {@link #rotateXZ 同一个朝向旋转变换}
 * 推导。三处里任何一处改口径，另外两处自动跟着走。
 *
 * <h2>坐标系</h2>
 * <ul>
 *   <li><b>authored 局部</b> = 模型在 {@code facing=north} 下的坐标（像素，0..16）；
 *       两台池子的「特征面」都在<b>北</b>侧 ——
 *       化学池是加料口/搅拌轴（{@code z 0..6}），电解池是安全红灯（{@code z<0}）。</li>
 *   <li><b>world 局部</b> = 方块自己那一格里的坐标，{@code (0,0,0)} 是方块西北下角。</li>
 * </ul>
 * 旋转绕<b>方块水平中心</b> {@code (8,*,8)}（与 MC 模型 {@code y} 旋转同轴），
 * 四条分支逐字等于 {@link MachineLayout#worldOffset} 的朝向口径：
 * north 不变 / east {@code (-dz,dx)} / south {@code (-dx,-dz)} / west {@code (dz,-dx)}。
 *
 * <h2>朝向编号</h2>
 * {@code 0=north / 1=east / 2=south / 3=west}，blockstate 的 {@code y} = {@code facing*90}
 * （见 {@link #yAngle}）。
 */
public final class PoolGeometry {

    private PoolGeometry() {
    }

    // ── 朝向编号（与 MachineLayout.worldOffset 同一口径）────────────────────
    /** 北。 */
    public static final int NORTH = 0;
    /** 东。 */
    public static final int EAST = 1;
    /** 南。 */
    public static final int SOUTH = 2;
    /** 西。 */
    public static final int WEST = 3;
    /** 水平朝向的个数。 */
    public static final int FACING_COUNT = 4;

    // ── 电极命中判定的返回值 ───────────────────────────────────────────────
    /** 没瞄在电极上。 */
    public static final int SIDE_NONE = 0;
    /** 阳极（authored 局部在西侧）。 */
    public static final int SIDE_ANODE = 1;
    /** 阴极（authored 局部在东侧）。 */
    public static final int SIDE_CATHODE = 2;

    /** 方块中心（像素）—— 模型 {@code y} 旋转的轴。 */
    private static final double CENTER = 8.0;

    // ── 电极判定带 / 渲染板的 authored 局部包络（像素）────────────────────
    //   🔴 口径改了（2026-10-03 用户报「判定范围有点小、和电极体积不一致」）：
    //   新带 = 【模型里电极硬件的实际范围】向外扩到方块边 + 留一点好瞄的余量。
    //   模型（models/block/electrolysis_pool.json）里电极硬件的实际包围盒：
    //     西（阳极）x 0.05..1.95 · 东（阴极）x 14.05..15.95 · y 16.0..19.82 · z 2.0..14.0
    //     （绝缘子 10/12/14/16 + 母排 18/19 + 端子 20..23 的并集）
    //   ⇒ 判定带取 x 0..4 / 12..16：**把模型硬件整段包住**（x 0.05 那点不再漏），
    //     厚 4px = 模型硬件（1.9px）的两倍多 ⇒ 瞄得中；y/z 与旧口径同（16..20 / 0..16）。
    //   🔸 同一组常量现在【判定 / 渲染 / 阳极判定】三处共读，渲染不再打折（MARGIN = 1.0）。
    /** 阳极侧 authored 局部 x 下沿（像素）—— 方块西边。 */
    public static final double ANODE_MIN_X = 0.0;
    /** 阳极侧 authored 局部 x 上沿（像素）—— 4px 厚，包住模型西侧硬件（0.05..1.95）。 */
    public static final double ANODE_MAX_X = 4.0;
    /** 阴极侧 authored 局部 x 下沿（像素）。 */
    public static final double CATHODE_MIN_X = 12.0;
    /** 阴极侧 authored 局部 x 上沿（像素）—— 方块东边。 */
    public static final double CATHODE_MAX_X = 16.0;
    /** 电极带 y 下沿（像素）—— 母排绝缘子的底。 */
    public static final double COL_MIN_Y = 16.0;
    /** 电极带 y 上沿（像素）—— 与模型端子顶 19.82 取整对齐，且不高于化学池搅拌座 20.0。 */
    public static final double COL_MAX_Y = 20.0;
    /** 电极带 z 下沿（像素）—— 铺满整格，好瞄（模型硬件 z 2..14 在其中）。 */
    public static final double COL_MIN_Z = 0.0;
    /** 电极带 z 上沿（像素）。 */
    public static final double COL_MAX_Z = 16.0;

    /** 像素 → 方块单位。 */
    public static final double PX = 1.0 / 16.0;

    /**
     * blockstate 的 {@code y} 角（度）—— 两个池子共用。
     * <p>特征面（authored 北）要转到 {@code facing} 方向，而本工程口径
     * （见 {@link MachineLayout}）里 north/east/south/west 恰好对应 y = 0/90/180/270。
     *
     * @param facing 水平朝向下标（0..3）
     * @return blockstate 的 y 角度
     */
    public static int yAngle(int facing) {
        requireFacing(facing);
        return facing * 90;
    }

    /**
     * <b>顺时针转 90° 的下一个水平朝向</b> —— 扳手转向与结构旋转共用的同一张映射。
     * <p>{@code north(0) → east(1) → south(2) → west(3) → north(0)}，
     * 逐字等于 MC {@code Rotation.CLOCKWISE_90.rotate(Direction)} 的循环
     * （结构旋转那一侧就是连乘这个函数任意步得到的，见
     * {@code ChemicalReactionPoolBlock#rotateHorizontal} / {@code #rotate}）。
     * <p>🔴 纯函数、可离线断言（自测第 18 组）：把 {@code + 1} 改成 {@code + 3} 即红。
     *
     * @param facing 水平朝向下标（0..3）
     * @return 顺时针 90° 后的水平朝向下标
     */
    public static int rotatedFacing(int facing) {
        requireFacing(facing);
        return (facing + 1) % FACING_COUNT;
    }

    /**
     * <b>MC 水平方向序号 → 池子水平朝向下标</b> —— 块状态里 {@code FACING} 属性的适配器，
     * 也是「无方向 ⇒ north」这条出口的<b>唯一真相</b>。
     *
     * <h2>入参口径（实测，不是猜的）</h2>
     * {@code 0=south / 1=west / 2=north / 3=east}，即
     * {@code Direction#get2DDataValue()} —— 本工程跑官方 1.21.1 jar 打印 {@code Direction.values()}
     * 逐个核对过（{@code SOUTH=0 / WEST=1 / NORTH=2 / EAST=3}，{@code DOWN/UP=-1}）。
     * 池子自己的口径（本类）：{@code NORTH=0 / EAST=1 / SOUTH=2 / WEST=3}。
     * 两边都是「顺时针一圈」，只是零点差 180°（2D 的 0 是 south，本类的 0 是 north）
     * ⇒ 映射逐条为：{@code 2D 0→SOUTH(2) · 1→WEST(3) · 2→NORTH(0) · 3→EAST(1)}。
     *
     * <h2>🔴 全函数：任何 {@code int} 都不许抛异常</h2>
     * {@code -1}（{@code Direction.DOWN}/{@code UP} 的 2D 值，也是调用方在「无 {@code FACING} 属性」
     * 时兜底传的值）以及任何越界值，一律返回 {@link #NORTH} —— 与 BlockState 侧
     * 旧代码 {@code switch(Direction)} 的 {@code default} 同一条出口。
     *
     * <p>【2026-10-03 留沿革】这条出口就是 {@code Block{minecraft:air}} 那条路：池子被挖掉
     * 那一帧，方块实体还在（Sodium 的 BE 渲染列表慢一帧），渲染器拿到的状态是
     * {@code minecraft:air} ⇒ 旧代码 {@code getValue(FACING)} 抛
     * {@code IllegalArgumentException} ⇒ <b>客户端崩</b>
     * （{@code crash-2026-10-03_15.39.20-client.txt}）。
     * 把「无方向 ⇒ north」这条<b>决策</b>搬进本纯函数，是为了让自测能直接调到它
     * （{@code UnitOperationsSelfTest} 第 20 组）—— 谁删掉这里的兜底，那一组必红。
     * <p>⚠️ 调用方仍需自己判断「属性在不在」（{@code BlockState#hasProperty}）：那是 MC 类型上的
     * 一次存在性检查，落在自测射程之外；本函数只兜住「拿到 -1 之后怎么走」。
     *
     * @param twoDDataValue {@code Direction#get2DDataValue()} 的值（水平 0..3；无方向 = -1）
     * @return 池子水平朝向下标（{@link #NORTH}=0 / {@link #EAST}=1 / {@link #SOUTH}=2 / {@link #WEST}=3）
     */
    public static int facingIndexFrom2D(int twoDDataValue) {
        return switch (twoDDataValue) {
            case 0 -> SOUTH;   // Direction.SOUTH.get2DDataValue() == 0
            case 1 -> WEST;    // Direction.WEST.get2DDataValue()  == 1
            case 2 -> NORTH;   // Direction.NORTH.get2DDataValue() == 2
            case 3 -> EAST;    // Direction.EAST.get2DDataValue()  == 3
            // -1（AIR 无 FACING 属性 / Direction.DOWN / UP）与任何越界值 → north，绝不抛。
            default -> NORTH;
        };
    }

    /**
     * 把「以方块中心为原点的偏移」按 {@code facing} 绕竖直轴旋转。
     * <p>四条分支与 {@link MachineLayout#worldOffset} 逐字相同。
     *
     * @param dx      authored 局部 x 偏移（相对中心）
     * @param dz      authored 局部 z 偏移（相对中心）
     * @param facing  水平朝向下标（0..3）
     * @return {@code {dx', dz'}}
     */
    public static double[] rotateOffset(double dx, double dz, int facing) {
        return switch (facing) {
            case NORTH -> new double[] {dx, dz};
            case EAST -> new double[] {-dz, dx};
            case SOUTH -> new double[] {-dx, -dz};
            case WEST -> new double[] {dz, -dx};
            default -> throw new IllegalArgumentException("未知的水平朝向: " + facing);
        };
    }

    /**
     * authored 局部像素 {@code (x,z)} → world 局部像素。绕 {@code (8,8)}。
     *
     * @param x      authored x（像素）
     * @param z      authored z（像素）
     * @param facing 水平朝向下标
     * @return {@code {x', z'}}（world 局部像素）
     */
    public static double[] rotateXZ(double x, double z, int facing) {
        double[] r = rotateOffset(x - CENTER, z - CENTER, facing);
        return new double[] {CENTER + r[0], CENTER + r[1]};
    }

    /**
     * {@link #rotateXZ} 的逆变换（把 world 局部像素转回 authored 局部像素）。
     * <p>逆 = 转 {@code (4 - facing) % 4} 个 90°（四次复合恒等，见自测）。
     *
     * @param x      world 局部 x（像素）
     * @param z      world 局部 z（像素）
     * @param facing 水平朝向下标
     * @return {@code {authoredX, authoredZ}}
     */
    public static double[] unrotateXZ(double x, double z, int facing) {
        requireFacing(facing);
        return rotateXZ(x, z, (FACING_COUNT - facing) % FACING_COUNT);
    }

    /**
     * 某一极电极板的包围盒（world 局部像素，已按 {@code facing} 旋转）。
     *
     * @param facing 水平朝向下标
     * @param anode  true = 阳极，false = 阴极
     * @return {@code [minX, minY, minZ, maxX, maxY, maxZ]}（像素）
     */
    public static double[] boxPx(int facing, boolean anode) {
        requireFacing(facing);
        double minX = anode ? ANODE_MIN_X : CATHODE_MIN_X;
        double maxX = anode ? ANODE_MAX_X : CATHODE_MAX_X;
        double loA = Double.POSITIVE_INFINITY;
        double hiA = Double.NEGATIVE_INFINITY;
        double loB = Double.POSITIVE_INFINITY;
        double hiB = Double.NEGATIVE_INFINITY;
        double[][] corners = {
                {minX, COL_MIN_Z}, {minX, COL_MAX_Z},
                {maxX, COL_MIN_Z}, {maxX, COL_MAX_Z},
        };
        for (double[] c : corners) {
            double[] r = rotateXZ(c[0], c[1], facing);
            loA = Math.min(loA, r[0]);
            hiA = Math.max(hiA, r[0]);
            loB = Math.min(loB, r[1]);
            hiB = Math.max(hiB, r[1]);
        }
        // 绕中心转 90° 的整倍数 ⇒ 轴对齐盒仍是轴对齐盒，取四角的 min/max 即可。
        return new double[] {loA, COL_MIN_Y, loB, hiA, COL_MAX_Y, hiB};
    }

    /**
     * 某一极电极板的中心（world 局部像素）—— 渲染时平移到的那一点。
     *
     * @param facing 水平朝向下标
     * @param anode  true = 阳极
     * @return {@code [cx, cy, cz]}（像素）
     */
    public static double[] centerPx(int facing, boolean anode) {
        double[] b = boxPx(facing, anode);
        return new double[] {(b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0, (b[2] + b[5]) / 2.0};
    }

    /**
     * 电极板的三个尺寸（像素）：{@code [沿母排长度(local X), 高(local Y), 厚(local Z)]}。
     * <p>绕竖直轴转 90° 的整倍数不改变「沿哪个局部轴多长」，所以这三个数与 {@code facing} 无关。
     *
     * @return {@code [length, height, thickness]}（像素）
     */
    public static double[] plateSizePx() {
        return new double[] {
                COL_MAX_Z - COL_MIN_Z,
                COL_MAX_Y - COL_MIN_Y,
                ANODE_MAX_X - ANODE_MIN_X,
        };
    }

    /**
     * 电极板的法线朝向（度）—— 渲染时绕 Y 转的角度，<b>规范化到 [0,360)</b>。
     * <p>authored 法线：阳极 {@code (-1,0)}（朝西）、阴极 {@code (+1,0)}（朝东）；
     * 按 {@code facing} 旋转后，取向量的 {@code atan2(nx, nz)}（渲染的正 +Z 转到该向量的 yaw）。
     * <p>⚠️ {@code atan2} 对「{@code nx} 是负零」会返回 {@code -180} 而不是 {@code +180}
     * —— 渲染上等价，但断言/日志里两个值不好比对 ⇒ 这里统一折到 {@code [0,360)}。
     *
     * @param facing 水平朝向下标
     * @param anode  true = 阳极
     * @return yaw（度，0 ≤ yaw &lt; 360）
     */
    public static float yawDegrees(int facing, boolean anode) {
        double[] n = rotateOffset(anode ? -1.0 : 1.0, 0.0, facing);
        float deg = (float) Math.toDegrees(Math.atan2(n[0], n[1]));
        return (deg % 360.0F + 360.0F) % 360.0F;
    }

    /**
     * <b>命中点落在哪一极</b> —— 把 world 局部坐标逆旋回 authored 局部，再套 authored 包围盒。
     * <p>这是「命中盒 / 渲染位置 / 阳极判定」三处同源的第三条：命中盒由
     * {@link #boxPx} 正着算，判定则把点反着转回去，两边是同一个变换的互逆。
     *
     * @param lx     命中点的方块内 x（0..1）
     * @param ly     命中点的方块内 y（0..1）
     * @param lz     命中点的方块内 z（0..1）
     * @param facing 水平朝向下标
     * @return {@link #SIDE_ANODE} / {@link #SIDE_CATHODE} / {@link #SIDE_NONE}
     */
    public static int sideAt(double lx, double ly, double lz, int facing) {
        requireFacing(facing);
        double ay = ly / PX;
        if (ay < COL_MIN_Y || ay > COL_MAX_Y) {
            return SIDE_NONE;
        }
        double[] a = unrotateXZ(lx / PX, lz / PX, facing);
        double ax = a[0];
        double az = a[1];
        if (az < COL_MIN_Z || az > COL_MAX_Z) {
            return SIDE_NONE;
        }
        if (ax >= ANODE_MIN_X && ax <= ANODE_MAX_X) {
            return SIDE_ANODE;
        }
        if (ax >= CATHODE_MIN_X && ax <= CATHODE_MAX_X) {
            return SIDE_CATHODE;
        }
        return SIDE_NONE;
    }

    // ── 化学反应池「顶架」的碰撞/选中盒（authored 局部，像素）──────────────
    //   🔴 需求（用户原话）：「化学反应池上面的小东西也优化一下碰撞吧」——
    //      池顶那座架子（加料口 4 件 + 轴桥 + 轴座）原本没有任何 shape，
    //      玩家<b>直接从中间穿过去</b>。这里给出「按朝向算盒子」的唯一真相，
    //      由 {@code ChemicalReactionPoolBlock#getShape / #getCollisionShape} 搬成 VoxelShape。
    //
    //   口径 = 模型 {@code models/block/chemistry_pool.json} 里 y > 16 的 6 个 element，
    //   逐 element 出一个<b>整数保守盒</b>（每轴 min 下取整 / max 上取整，
    //   与 {@link MachineShapes} 同一算法：宁可大一点也绝不漏掉材料）。
    //   模型里第 7 个越过 y=16 的 element「搅拌轴」不单列 ——
    //   它 y 16..18.06 那一段整段落在「轴桥」的盒子内（x0..16 · y16..19 · z3..6），
    //   已被覆盖，再列一份是重复盒。
    //
    //   ⚠️ 这些盒子的 y 会<b>越过本格 0..16</b>（最高到 20px）—— 这是有意的：
    //      顶架本来就在池口之上（与栅栏碰撞到 1.5 同理），不适用「不越出本格」那条约束。
    /** 顶架：加料口·西（立柱）。 */
    private static final double[] RACK_WEST_POST = {5, 16, 0, 6, 19, 3};
    /** 顶架：加料口·东（立柱）。 */
    private static final double[] RACK_EAST_POST = {10, 16, 0, 11, 19, 3};
    /** 顶架：加料口·北（横梁）。 */
    private static final double[] RACK_NORTH_BEAM = {6, 16, 0, 10, 19, 1};
    /** 顶架：加料口·南（横梁）。 */
    private static final double[] RACK_SOUTH_BEAM = {6, 16, 2, 10, 19, 3};
    /** 顶架：轴桥（宽托板）。 */
    private static final double[] RACK_BRIDGE = {0, 16, 3, 16, 19, 6};
    /** 顶架：轴座（顶部小盒）。 */
    private static final double[] RACK_SOCKET = {6, 18, 3, 10, 20, 6};

    /**
     * 顶架的 authored 盒子组（像素，未旋转）—— 6 个盒子，见上面各常量。
     * <p>返回副本，调用方改不动唯一真相源。
     */
    private static final double[][] RACK_BOXES = {
            RACK_WEST_POST, RACK_EAST_POST,
            RACK_NORTH_BEAM, RACK_SOUTH_BEAM,
            RACK_BRIDGE, RACK_SOCKET,
    };

    /** 顶架盒子数（自测断言用）。 */
    public static int rackBoxCount() {
        return RACK_BOXES.length;
    }

    /**
     * <b>池顶架在某一朝向下的盒子组</b>（world 局部像素）—— 与
     * {@link MachineShapes#boxesPx} 同一算法：逐盒把 {@code (x,z)} 四角按
     * {@link #rotateXZ} 转到 world 局部再取 min/max（绕中心转 90° 的整倍数 ⇒
     * 轴对齐盒仍是轴对齐盒）；{@code y} 不受 {@code y} 旋转影响，原样保留。
     * <p>🔸 这座架子在 authored 局部<b>是偏的</b>（托板 z3..6、立柱 z0..3）
     * ⇒ 盒子必须随朝向一起转，不能写死 —— 本方法就是那条保证。
     *
     * @param facing 水平朝向下标（0..3）
     * @return 6 个 {@code {minX,minY,minZ,maxX,maxY,maxZ}}（像素；y 会越过 16）
     * @throws IllegalArgumentException 朝向不认识
     */
    public static double[][] rackBoxesPx(int facing) {
        requireFacing(facing);
        double[][] out = new double[RACK_BOXES.length][];
        for (int i = 0; i < RACK_BOXES.length; i++) {
            double[] b = RACK_BOXES[i];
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

    // ── 两路气体的「从哪一面出」—— 🔴 2026-10-03 改案后【已删除】──────────
    //   【沿革，不许当成"漏了"】这里曾有两个方法：
    //     anodeOutFacing(f)   = 西(3) + f  取模    （阳极气从阳极侧那一面出）
    //     cathodeOutFacing(f) = 东(1) + f  取模    （阴极气从阴极侧那一面出）
    //   它们服务的是旧口径「两路气体从池子的不同侧面出来（两路分开）」。
    //   2026-10-03 用户改案：**侧面不再出气**（腾出来当输入面），两股气并成
    //   **一路混合气**装进池内罐（{@code unit_operations:mixed_gas}，成分挂在
    //   FluidStack 的数据组件上），由气体收集室经 {@code GasSource} 从顶面抽走。
    //   ⇒ 「哪个侧面出哪种气」这个概念已不存在；两个方法<b>已无任何调用方</b>
    //     （写几行前已核：全工程只剩它们自己的定义），随之删除；自测里那 12 条
    //     出气面断言一并删除（见 UnitOperationsSelfTest 第 56 组 ⑤ 的沿革注释）。
    //   ⚠️ 别把它们加回来：气不再经任何侧面出，加了也没人调用（"绿但无调用方"
    //      的断言是本工程最典型的假绿形态）。

    private static void requireFacing(int facing) {
        if (facing < 0 || facing >= FACING_COUNT) {
            throw new IllegalArgumentException("未知的水平朝向: " + facing);
        }
    }
}
