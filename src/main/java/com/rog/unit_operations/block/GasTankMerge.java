/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>储气罐多方块合并规则的「唯一真相源」（纯类，零 {@code net.minecraft} import）</b> ——
 * 与 {@link GasShapes} / {@link GasTankCapacity} / {@code PoolGeometry} 同一口径：
 * 一个 MC 的 import 都没有 ⇒ 离线自测（{@code UnitOperationsSelfTest}）能<b>直接加载</b>
 * 它并断言数值 / 形状 / 合并结果，不必把 {@code 4000}、{@code 6 个 shape 名}、
 * 「正方底 1..3」这些口径在断言里再抄一遍。
 *
 * <h2>🔴 2026-10-06（P6）：为什么合并规则能住进一个纯类</h2>
 * 旧实现继承 Create 的 {@code FluidTankBlock} / {@code FluidTankBlockEntity}，合并交给
 * Create 的通用多方块引擎 {@code ConnectivityHandler}（{@code formMulti} / 优先队列 /
 * 双向递归 / {@code SearchCache}）。那套引擎要支持<b>任意轴 / 任意宽高 / 任意形状 /
 * 任意容器</b>，所以只能是一个运行期状态机，<b>离线一行都断言不了</b>。
 * <p>我们的形状被用户与 Create 双方锁死：<b>底面恒为 1×1 / 2×2 / 3×3 的正方形、
 * 主轴恒为 Y</b>（设计文档 §八.4）。于是整套引擎化成一个<b>有界枚举</b>：
 * <pre>
 *   认锚点格 → for w in {3,2,1} → 试所有把锚点包进去的 w×w 底位 → 底满则沿 Y 数层高
 *            → 取最大的那个 w（同 Create「最大优先」）
 * </pre>
 * 一次 {@code O(w²·h ≤ 27)} 扫描，<b>没有任何运行期状态</b> ⇒ 可以整段离线断言
 * （见 {@link #resolve} 的解释器口径 + 自测第 32 组的真值表）。
 *
 * <h2>🔴 三条口径的分工</h2>
 * <ul>
 *   <li><b>容量</b> = {@link GasTankCapacity#PER_BLOCK} × {@link #cellCount} —— 用户拍板
 *       单格 4000 mB（Create 默认 8000/格，只在<b>我们的</b>罐上改成 4000）；</li>
 *   <li><b>外观（shape）</b> = {@link #shapeIndex} —— 逐字复刻 Create
 *       {@code FluidTankBlockEntity.setWindows}（javap 现核，偏移 633）的 6 值逻辑；
 *       `w=1` 恒 {@code WINDOW}、`w=2` 四角各一、`w=3` 只有 {@code |dx−dz|==1} 那一圈；</li>
 *   <li><b>合并</b> = {@link #resolve} —— 从锚点格出发，算出包含它的最大方形棱柱
 *       （宽度、层高、以及<b>控制器的相对坐标</b>）。</li>
 * </ul>
 *
 * <h2>🔴 控制器 = 棱柱的「最小角」</h2>
 * Create 的控制器是「最后触发重建的那一格」（谁调用 {@code formMulti} 谁当控制器，
 * 气因此会跟着搬家）；那是个不确定的选址。本工程改成<b>确定性</b>的：控制器恒等于
 * <b>{@code (最小 X, 最小 Y, 最小 Z)} 那个角</b>。⇒ 「气留在控制器那一格」这句
 * （设计文档 §八.4）有了唯一、可复现的定义，离线的 {@link #resolve} 也能直接给出它。
 * <p>⚠️ 与 Create 的可见差异：宽 2 的罐在<b>开窗</b>时，四个角窗（NW/SW/NE/SE）落在哪个
 * 角取决于控制器角落 —— Create 随建造顺序漂，本工程恒以最小角为 NW。没开窗
 * （默认 {@code window=false}）时全部 {@code PLAIN}，<b>看不出任何区别</b>。
 *
 * @see GasTankBlock 把这个规则落到方块层（属性 / 放下 / 挖掉 / 扳手 / 比较器）
 * @see GasTankBlockEntity 把这个规则落到方块实体层（控制器指针 / 容量账 / 重建）
 */
public final class GasTankMerge {

    /** 工具类，不许实例化。 */
    private GasTankMerge() {
    }

    /** 底面最小边长（1×1 = 单格）。 */
    public static final int MIN_WIDTH = 1;

    /** 底面最大边长 —— 与 Create {@code getMaxWidth() = 3} 硬编码同值。 */
    public static final int MAX_WIDTH = 3;

    /** 最大层高 —— 与 Create {@code getMaxHeight()}（配置默认 32）同值。 */
    public static final int MAX_HEIGHT = 32;

    // ── shape 的 6 个值（下标与 GasTankBlock.Shape 枚举序严格一致）──────────
    //    🔴 下标就是 EnumProperty 的序号：改这里 / 改枚举顺序都会把 blockstate 变体
    //       指向错误的模型（静默错位），故两条都进了自测与判据。

    /** 无窗（`w=1` 关窗 / `w=3` 的非边圈格 / 任何关窗态）。 */
    public static final int SHAPE_PLAIN = 0;

    /** 一整圈窗（`w=1` 开窗、`w=3` 的 {@code |dx−dz|==1} 边圈）。 */
    public static final int SHAPE_WINDOW = 1;

    /** 2×2 开窗：西北角。 */
    public static final int SHAPE_WINDOW_NW = 2;

    /** 2×2 开窗：西南角。 */
    public static final int SHAPE_WINDOW_SW = 3;

    /** 2×2 开窗：东北角。 */
    public static final int SHAPE_WINDOW_NE = 4;

    /** 2×2 开窗：东南角。 */
    public static final int SHAPE_WINDOW_SE = 5;

    /**
     * <b>占用查询</b> —— 给「相对锚点格」的坐标 {@code (dx, dy, dz)}，回答那一格
     * 是不是<b>同族储气罐</b>（方块 + BE 都对）。
     *
     * <p>🔴 运行期由 {@code GasTankBlockEntity} 用 {@code level.getBlockState/BE} 实现；
     * 离线自测直接拿一个 {@code HashSet} 实现它 ⇒ <b>同一段 {@link #resolve} 逻辑
     * 既可以跑在世界里，也可以跑在断言里</b>（这正是把规则抽成纯类的意义）。
     */
    public interface Occupancy {

        /**
         * @param dx 相对锚点格的 X 偏移
         * @param dy 相对锚点格的 Y 偏移
         * @param dz 相对锚点格的 Z 偏移
         * @return 那一格是同族储气罐 ⇒ {@code true}
         */
        boolean isTank(int dx, int dy, int dz);
    }

    /**
     * <b>一个解出来的方形棱柱</b>（不可变）。
     *
     * @param width   底面边长（1..3）
     * @param height  层高（1..32）
     * @param originX 控制器（最小角）相对锚点格的 X 偏移
     * @param originY 控制器（最小角）相对锚点格的 Y 偏移（≤ 0）
     * @param originZ 控制器（最小角）相对锚点格的 Z 偏移
     */
    public record Merge(int width, int height, int originX, int originY, int originZ) {

        /** @return 格数 = {@code width² · height}。 */
        public int cells() {
            return cellCount(width, height);
        }

        /** @return 总容量（mB）= {@code 4000 · width² · height}。 */
        public int capacity() {
            return GasTankMerge.capacity(width, height);
        }

        /** @return 单格（1×1×1）。 */
        public boolean isSingle() {
            return width == 1 && height == 1;
        }
    }

    /** <b>退无可退的解</b>：锚点自己一格（任何格子都至少是它自己）。 */
    public static final Merge SINGLE = new Merge(MIN_WIDTH, 1, 0, 0, 0);

    // ── 纯算术 ─────────────────────────────────────────────────────────────

    /**
     * <b>格数</b> = {@code width² · height}。
     *
     * @param width  底面边长（1..3）
     * @param height 层高（≥1）
     * @return 格数（单格 1 / 2×2×2 = 8 / 3×3×3 = 27）
     */
    public static int cellCount(int width, int height) {
        return width * width * height;
    }

    /**
     * <b>总容量（mB）</b> = {@link GasTankCapacity#total}（格数） = {@code 4000 · width² · height}。
     *
     * @param width  底面边长
     * @param height 层高
     * @return 总容量（单格 4000 / 2×2×2 = 32000 / 3×3×3 = 108000）
     */
    public static int capacity(int width, int height) {
        return GasTankCapacity.total(cellCount(width, height));
    }

    /**
     * <b>底面边长是不是允许的正方形</b>（1..3）—— 「正方底」这条硬约束的唯一判据。
     * <p>「1×3 横排」「L 形」「4×4」都不成立（Create {@code getMaxWidth()=3} 同款）。
     *
     * @param width 待判的边长
     * @return 1..3 ⇒ {@code true}
     */
    public static boolean isSquareBase(int width) {
        return width >= MIN_WIDTH && width <= MAX_WIDTH;
    }

    /**
     * <b>某一格的 window 形状下标</b> —— 逐字复刻 Create
     * {@code FluidTankBlockEntity.setWindows}（javap 现核，偏移 633）的 6 值逻辑。
     *
     * <table border="1">
     *   <caption>规则（{@code window=false} ⇒ 一律 {@link #SHAPE_PLAIN}）</caption>
     *   <tr><th>宽度</th><th>该格 ⇒ shape</th></tr>
     *   <tr><td>1</td><td>全部 {@link #SHAPE_WINDOW}</td></tr>
     *   <tr><td>2</td><td>(0,0)→NW、(0,1)→SW、(1,0)→NE、(1,1)→SE</td></tr>
     *   <tr><td>3</td><td>{@code |dx−dz|==1} 那一圈 → {@link #SHAPE_WINDOW}，其余 {@link #SHAPE_PLAIN}</td></tr>
     * </table>
     *
     * @param width  底面边长
     * @param dx     该格在底面上的 X 下标（0 起）
     * @param dz     该格在底面上的 Z 下标（0 起）
     * @param window 控制器那一格的 {@code window} 开关
     * @return 0..5，与 {@code GasTankBlock.Shape} 的枚举序一致
     */
    public static int shapeIndex(int width, int dx, int dz, boolean window) {
        if (!window) {
            return SHAPE_PLAIN;
        }
        if (width == 1) {
            return SHAPE_WINDOW;
        }
        if (width == 2) {
            if (dx == 0 && dz == 0) {
                return SHAPE_WINDOW_NW;
            }
            if (dx == 0) {
                return SHAPE_WINDOW_SW;
            }
            if (dz == 0) {
                return SHAPE_WINDOW_NE;
            }
            return SHAPE_WINDOW_SE;
        }
        if (width == 3) {
            return Math.abs(dx - dz) == 1 ? SHAPE_WINDOW : SHAPE_PLAIN;
        }
        return SHAPE_PLAIN;
    }

    /**
     * <b>比较器红石等级</b> —— 逐字等价于 Create
     * {@code ComparatorUtil.fractionToRedstoneLevel}（javap 现核）：{@code floor(clamp(f*14 + (f>0?1:0), 0, 15))}
     * ⇒ <b>空 = 0、有一滴就有 1、满 = 15</b>。
     *
     * <p>🔴 住纯类是为了离线可断言（住 BE 里这个 JVM 加载不了）。
     *
     * @param amount   当前存量（mB）
     * @param capacity 容量（mB）
     * @return 0..15；{@code capacity ≤ 0} ⇒ 0
     */
    public static int redstoneLevel(int amount, int capacity) {
        if (capacity <= 0) {
            return 0;
        }
        double f = (double) amount / (double) capacity;
        if (f < 0.0D) {
            f = 0.0D;
        }
        if (f > 1.0D) {
            f = 1.0D;
        }
        double level = f * 14.0D + (f > 0.0D ? 1.0D : 0.0D);
        if (level < 0.0D) {
            level = 0.0D;
        }
        if (level > 15.0D) {
            level = 15.0D;
        }
        return (int) Math.floor(level);
    }

    // ── 合并解算 ───────────────────────────────────────────────────────────

    /**
     * <b>从锚点格出发，解出包含它的最大方形棱柱</b>（设计文档 §八.4 的化简算法）。
     *
     * <h2>口径（与 Create「最大优先」同结果）</h2>
     * <ol>
     *   <li>宽度 {@code w} 从 {@link #MAX_WIDTH} 递减到 1；<b>第一个解得出</b>的 w 就是它
     *       （所以「取最大成立的 w」）；</li>
     *   <li>给定 w，枚举锚点在这层底面上的所有可能下标 {@code (lx, lz)}（共 w² 个）——
     *       每个都反推一个「原点」（最小角），要求那一层 {@code w×w} <b>全是同族</b>；</li>
     *   <li>底满则沿 Y <b>上下各数</b>到不再满为止，得到层高 h；</li>
     *   <li>同一 w 若有多个候选成立（正常情况下至多一个），取格数最多的；再平票取
     *       原点坐标最小者（确定性）。</li>
     * </ol>
     *
     * <h2>🔴 为什么这样能当「放下即合并 / 挖一格裂开」的离线判据</h2>
     * 整个判定只依赖 {@link Occupancy}（一个纯谓词）⇒ 自测可以摆任意一组坐标，
     * 直接断言解出来的 {@code (width,height,控制器偏移)} 是不是那一组该有的形状。
     *
     * @param occupancy 占用查询（相对锚点格；运行期由 BE 拿世界实现）
     * @return 包含锚点的最大方形棱柱；锚点自己都不同族（异常输入）时回落 {@link #SINGLE}
     */
    public static Merge resolve(Occupancy occupancy) {
        if (!occupancy.isTank(0, 0, 0)) {
            return SINGLE;
        }
        for (int w = MAX_WIDTH; w >= MIN_WIDTH; w--) {
            Merge best = null;
            for (int lx = 0; lx < w; lx++) {
                for (int lz = 0; lz < w; lz++) {
                    int ox = -lx;
                    int oz = -lz;
                    if (!layerFull(occupancy, ox, 0, oz, w)) {
                        continue;
                    }
                    // 🔴 沿 Y 只能走到「没被更宽的满层抢走」的那一层为止 —— 否则窄柱会
                    //    一头扎进更宽棱柱的地盘，两条棱柱重叠 ⇒ 谁最后重建谁赢（不确定）。
                    //    例：2×2×2 被挖掉顶层一格后，剩下的顶层残格**不得**向下吞并下面
                    //    那层 2×2（它属于更大的棱柱）⇒ 残格各自成单格（与 Create 的
                    //    「大者优先 + SearchCache」同结果）。
                    int up = 0;
                    while (up < MAX_HEIGHT - 1 && layerFull(occupancy, ox, up + 1, oz, w)
                            && !claimedByWiderLayer(occupancy, ox, up + 1, oz, w)) {
                        up++;
                    }
                    int down = 0;
                    while (up + down < MAX_HEIGHT - 1 && layerFull(occupancy, ox, -down - 1, oz, w)
                            && !claimedByWiderLayer(occupancy, ox, -down - 1, oz, w)) {
                        down++;
                    }
                    Merge candidate = new Merge(w, up + down + 1, ox, -down, oz);
                    if (better(candidate, best)) {
                        best = candidate;
                    }
                }
            }
            if (best != null) {
                return best;
            }
        }
        return SINGLE;
    }

    /**
     * 一层 {@code w×w}（原点 {@code (ox, oz)}、Y = {@code y}）是不是全满。
     *
     * @param occupancy 占用查询
     * @param ox        该层原点的 X 偏移
     * @param y         该层的 Y 偏移
     * @param oz        该层原点的 Z 偏移
     * @param w         边长
     * @return 全部 {@code w²} 格都占用 ⇒ {@code true}
     */
    private static boolean layerFull(Occupancy occupancy, int ox, int y, int oz, int w) {
        for (int i = 0; i < w; i++) {
            for (int j = 0; j < w; j++) {
                if (!occupancy.isTank(ox + i, y, oz + j)) {
                    return false;
                }
            }
        }
        return true;
    }

    /**
     * <b>这一层（原点 {@code (ox, oz)}、Y = {@code y}、边长 {@code w}）是不是落在
     * 一个「更宽的满层」的footprint 里</b>（该满层把本层的 {@code w×w} 整个盖住）。
     *
     * <p>🔴 这是「不让窄柱吞并更宽棱柱的地盘」的判据（见 {@link #resolve} 的说明）：
     * 只要存在 {@code w' ∈ (w, MAX_WIDTH]} 与一个把本 footprint 整个盖住的
     * {@code w'×w'×y} 满层 ⇒ 本层的这些格子属于那条更宽的棱柱 ⇒ 窄柱到此为止。
     *
     * @param occupancy 占用查询
     * @param ox        本层原点 X
     * @param y         本层 Y
     * @param oz        本层原点 Z
     * @param w         本层边长
     * @return 被更宽的满层盖住 ⇒ {@code true}
     */
    private static boolean claimedByWiderLayer(Occupancy occupancy, int ox, int y, int oz, int w) {
        for (int w2 = w + 1; w2 <= MAX_WIDTH; w2++) {
            // 让 w2×w2 的 footprint「整个盖住」本层的 x/z 区间：
            //   ox2 <= ox 且 ox2 + w2 >= ox + w   ⇒  ox2 ∈ [ox + w - w2, ox]
            for (int ox2 = ox + w - w2; ox2 <= ox; ox2++) {
                for (int oz2 = oz + w - w2; oz2 <= oz; oz2++) {
                    if (layerFull(occupancy, ox2, y, oz2, w2)) {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    /**
     * 候选择优：格数多者胜；格数相同取原点 {@code (originX, originZ, originY)} 字典序小者。
     *
     * @param candidate 新候选（非 null）
     * @param best      当前最优（可为 null）
     * @return 新候选更优 ⇒ {@code true}
     */
    private static boolean better(Merge candidate, Merge best) {
        if (best == null) {
            return true;
        }
        if (candidate.cells() != best.cells()) {
            return candidate.cells() > best.cells();
        }
        if (candidate.originX() != best.originX()) {
            return candidate.originX() < best.originX();
        }
        if (candidate.originZ() != best.originZ()) {
            return candidate.originZ() < best.originZ();
        }
        return candidate.originY() < best.originY();
    }
}
