/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>往复气泵（{@code gas_pump}）的「目标功能轴 → (FACING, axis_along_first)」、
 * 「进气面 / 出气面落在哪个方向」、「放下时传动面选哪一面」的全部算术 —— 纯类、
 * 单一真值点、零 {@code net.minecraft} import</b>。
 *
 * <h2>🔴 它<b>不</b>与 {@link GasValvePlacement} 合并（两件的轴语义真的不一样）</h2>
 * 阀门的「管轴」是<b>无向的</b>：{@code pipeAxis} 只要挑出「那一根轴」，
 * 管腔正反两侧对称、哪一头进哪一头出无所谓 ⇒ 只需 {@code facing(6) × aaf(2) = 12}
 * 个状态，且 {@code facing} 只是个「与管轴垂直的占位」。
 * <p>气泵的「功能轴」是<b>有向的</b>，而且多一条硬约束：
 * <ul>
 *   <li><b>进气面 → 出气面</b>：两端<b>不对称</b>（{@code in.*} 青 / {@code out.*} 橙，
 *       输运层只做 进→出）；</li>
 *   <li><b>传动面 ⟂ 功能轴</b>：南面 {@code drive.*} 是应力接口，它必须垂直于气缸轴
 *       —— 否则「竖起来」时传动座会跑到顶/底，接不上任何传动轴。</li>
 * </ul>
 * ⇒ 若照抄阀门的 {@code pipeAxis}（在 X,Y,Z 里取「非 facing 的第一/第二根」），
 * <b>老存档里 facet=east/west 的泵会从『水平轴 Z』变成『竖轴 Y』</b>（读档即歪）。
 * 因此气泵把「功能轴」的<b>编码</b>与「定轴优先级」分开：
 * <ul>
 *   <li><b>定轴优先级</b>（从六向邻管 + 玩家方向挑目标轴）<b>共用</b>
 *       {@link GasAxisPlacement#axisForPlacement} —— 两件这一步逐字相同；</li>
 *   <li><b>编码</b>（本类）是气泵专有：{@code FACING} = 车身「正面」，<b>传动面 = 它的反面</b>
 *       （沿用 2026-10-04 起就有的口径，老存档一字不改）；
 *       {@code AXIS_ALONG_FIRST_COORDINATE} 在这里的含义是
 *       <b>「功能轴取两根垂直轴里的第二根（= 竖直那根）」</b>。</li>
 * </ul>
 *
 * <h2>🔴 直轴 / 竖轴：功能轴 = 垂直于 FACING 轴的两根轴里选一根</h2>
 * {@code FACING} 恒为<b>水平四向</b>（老存档兼容 + 传动面恒水平 ⇒ 竖直泵的轴也是水平的）。
 * 垂直于 {@code FACING} 轴的两根轴里：
 * <pre>
 *   aaf=false ⇒ 另一根<b>水平</b>轴（= 2026-10-04 起的老口径，老存档读回原样）
 *   aaf=true  ⇒ <b>竖直</b>轴 Y      （= 2026-10-05 新增的「竖起来」）
 * </pre>
 * 核对（老存档一字不改）：{@code FACING=north}(轴 Z) + false ⇒ 另一根水平轴 X ✓；
 * {@code FACING=east}(轴 X) + false ⇒ 另一根水平轴 Z ✓。这正是旧实现
 * {@code facing.getAxis()} 的「另一根」。
 *
 * <h2>🔴 进气面 / 出气面 —— <b>朝向定轴、转向定正反</b>（2026-10-06 用户裁定）</h2>
 * 用户原话：<b>「往复气泵还是没有明显的泵气方向提示，你这样改吧，
 * 传动轴转动方向不一样，泵气方向不一样」</b>。方案 (a)：<b>朝向只定哪一条轴，
 * 沿轴的正反由传动轴转向定</b>（正转一个方向、反转相反方向）。
 * <p>本类只做<b>「功能轴 + 正反朝向」→ 进/出气面</b>这一步几何；
 * 「什么转速算反转」在纯类 {@link GasKinetics#reversedFor(int)}（零 MC import，离线可测）。
 * <p>「正转基准」（{@code reversed=false}）<b>逐字就是 2026-10-05 的老口径</b>
 * （老存档 / 老判据读回来的值与原来一样）：
 * <ul>
 *   <li>{@code aaf=false}：沿<b>另一根水平轴</b>，出气 = {@code FACING} 顺时针 90°、
 *       进气 = 逆时针 90°（逐字等于旧实现 {@code inletFace/outletFace}）；</li>
 *   <li>{@code aaf=true}：<b>出气 = UP、进气 = DOWN</b>（竖泵「下进上出」——
 *       与「手轮尽量朝上 / 功能轴取正方向」的同一套取向）。</li>
 * </ul>
 * <b>{@code reversed=true} 就是把上面两条各取相反方向</b>：
 * <ul>
 *   <li>水平形态：进 / 出<b>互换</b>（原本的进气面变成出气面）；</li>
 *   <li><b>竖直形态：变成「上进下出」</b> —— 这正是用户要的效果
 *       （2026-10-05 起竖泵只会「下进上出」，转向定方向之后两个方向都做得到）。
 *       竖直形态的进/出两侧永远在 UP / DOWN 这一对里换，
 *       <b>不会跑到某个水平面上</b>（那两面是机身与传动座，本来就不是口）。</li>
 * </ul>
 * <p>🔸 <b>沿革</b>：2026-10-05 的文字把进 / 出气面写成「{@code (FACING, aaf)} 的纯函数」。
 * 那句话在转向定方向之后<b>不再完整</b> —— 现在它还差一位「正反」，本类用重载把它显式化
 * （而不是偷偷把旧签名改成会读转速的样子：旧签名是纯几何，读不到转速，也不该读）。
 *
 * <h2>🔴 放下时怎么选（传动面那一面是哪一面）</h2>
 * 目标功能轴由 {@link GasAxisPlacement#axisForPlacement} 定（与阀门同一份优先级）。
 * 再把「传动方向」定下来：
 * <ol>
 *   <li>玩家放下方向若<b>水平且不沿功能轴</b> ⇒ <b>听玩家的</b>（传动面朝玩家点的那一侧）；</li>
 *   <li>否则 ⇒ 取「水平且垂直于功能轴」的方向里<b>方向下标最小</b>的一根（确定性的兜底）。</li>
 * </ol>
 * 结构件在这一步定死，之后玩家用 Create 扳手转（本泵可拧）。
 *
 * @see GasAxisPlacement 定轴优先级的唯一真值点（与阀门共用）
 * @see GasValvePlacement 阀门侧的编码（刻意不合并，理由见类 javadoc）
 * @see com.rog.unit_operations.block.GasPumpBlock 调用方（世界 ↔ 整数的换算都在那边）
 */
public final class GasPumpPlacement {

    private GasPumpPlacement() {
    }

    /** 方向下标别名（见 {@link GasAxisPlacement}）。 */
    public static final int DOWN = GasAxisPlacement.DOWN;
    /** 方向下标别名。 */
    public static final int UP = GasAxisPlacement.UP;
    /** 方向下标别名。 */
    public static final int NORTH = GasAxisPlacement.NORTH;
    /** 方向下标别名。 */
    public static final int SOUTH = GasAxisPlacement.SOUTH;
    /** 方向下标别名。 */
    public static final int WEST = GasAxisPlacement.WEST;
    /** 方向下标别名。 */
    public static final int EAST = GasAxisPlacement.EAST;
    /** 轴下标别名。 */
    public static final int AXIS_X = GasAxisPlacement.AXIS_X;
    /** 轴下标别名。 */
    public static final int AXIS_Y = GasAxisPlacement.AXIS_Y;
    /** 轴下标别名。 */
    public static final int AXIS_Z = GasAxisPlacement.AXIS_Z;

    /**
     * <b>水平方向判据</b>（轴 ≠ Y）。
     *
     * @param dirIndex 方向下标（0..5）
     * @return 是水平方向 ⇒ {@code true}
     */
    public static boolean isHorizontal(int dirIndex) {
        GasAxisPlacement.requireDir(dirIndex);
        return GasAxisPlacement.DIR_AXIS[dirIndex] != AXIS_Y;
    }

    /**
     * <b>这个功能轴是不是「竖起来」</b> —— 竖轴 ⇒ 泵立起来（气缸竖直、传动面水平侧面）。
     *
     * @param flowAxis 功能轴下标（0..2）
     * @return 是竖直轴 ⇒ {@code true}（{@code axis_along_first} 该为 true）
     */
    public static boolean isVertical(int flowAxis) {
        GasAxisPlacement.requireAxis(flowAxis);
        return flowAxis == AXIS_Y;
    }

    /**
     * <b>(FACING, aaf) → 功能轴</b> —— 本类下段的编码（见类 javadoc）。
     *
     * @param facingIndex {@code FACING} 的方向下标（<b>必须水平</b>）
     * @param vertical    {@code AXIS_ALONG_FIRST_COORDINATE} 属性值
     * @return 功能轴下标（0..2）
     * @throws IllegalArgumentException {@code facingIndex} 不是水平方向
     */
    public static int flowAxisFor(int facingIndex, boolean vertical) {
        GasAxisPlacement.requireDir(facingIndex);
        if (!isHorizontal(facingIndex)) {
            throw new IllegalArgumentException(
                    "气泵的 FACING 恒水平（传动面恒水平），收到竖直方向下标 " + facingIndex);
        }
        if (vertical) {
            return AXIS_Y;
        }
        int facingAxis = GasAxisPlacement.DIR_AXIS[facingIndex];
        for (int axis = 0; axis < GasAxisPlacement.AXIS_COUNT; axis++) {
            if (axis != facingAxis && axis != AXIS_Y) {
                return axis;                 // 另一根水平轴
            }
        }
        throw new IllegalStateException("Impossible: 水平 facing 必有另一根水平轴");
    }

    /**
     * <b>(FACING, aaf) → 出气方向（正转基准）</b> —— 纯几何、<b>逐字是 2026-10-05 的老口径</b>。
     *
     * <p>{@code aaf=false} ⇒ {@code FACING} 顺时针 90°（= 旧 {@code outletFace}）；
     * {@code aaf=true} ⇒ {@link #UP}。
     * <p>🔴 <b>「正转基准」只说明「转向为正时出气在哪一面」，不代表泵此刻一定在正转</b> ——
     * 反转时出气面是 {@link #outletFor(int, boolean, boolean)} 的 {@code reversed=true} 那一支。
     *
     * @param facingIndex {@code FACING} 的方向下标（水平）
     * @param vertical    {@code AXIS_ALONG_FIRST_COORDINATE} 属性值
     * @return 正转时的出气方向下标（0..5）
     */
    public static int outletFor(int facingIndex, boolean vertical) {
        if (vertical) {
            return UP;
        }
        return clockwise(facingIndex);
    }

    /**
     * <b>(FACING, aaf) → 进气方向（正转基准）</b>
     * （恒为 {@link #outletFor(int, boolean)} 的相反方向）。
     *
     * @param facingIndex {@code FACING} 的方向下标（水平）
     * @param vertical    {@code AXIS_ALONG_FIRST_COORDINATE} 属性值
     * @return 正转时的进气方向下标（0..5）
     */
    public static int inletFor(int facingIndex, boolean vertical) {
        return GasAxisPlacement.opposite(outletFor(facingIndex, vertical));
    }

    /**
     * <b>(FACING, aaf, 转向) → 出气方向</b> —— 「转向定方向」的几何落点（2026-10-06）。
     *
     * <p>🔴 <b>就一句话：反转 ⇒ 出气面 = 正转时的进气面</b>
     * （{@code reversed} 只把正转基准的两个口<b>互换</b>，绝不换轴）。
     * 于是：
     * <ul>
     *   <li>水平形态 ⇒ 进 / 出对调，两个口仍在那「另一根水平轴」的两端；</li>
     *   <li>竖直形态 ⇒ {@link #UP} / {@link #DOWN} 对调，即<b>「上进下出」</b>。</li>
     * </ul>
     * <p>唯一真值点是 {@link #outletFor(int, boolean)} / {@link #inletFor(int, boolean)}
     * 这一对 —— 本方法<b>不另写一份朝向算术</b>（写第二份就会漂）。
     *
     * @param facingIndex {@code FACING} 的方向下标（水平）
     * @param vertical    {@code AXIS_ALONG_FIRST_COORDINATE} 属性值
     * @param reversed    传动轴是否<b>反转</b>（判据：{@link GasKinetics#reversedFor(int)}）
     * @return 出气方向的下标（0..5）
     */
    public static int outletFor(int facingIndex, boolean vertical, boolean reversed) {
        int forward = outletFor(facingIndex, vertical);
        return reversed ? GasAxisPlacement.opposite(forward) : forward;
    }

    /**
     * <b>(FACING, aaf, 转向) → 进气方向</b>（恒为
     * {@link #outletFor(int, boolean, boolean)} 的相反方向 —— 单一真值点，只有一处取反）。
     *
     * @param facingIndex {@code FACING} 的方向下标（水平）
     * @param vertical    {@code AXIS_ALONG_FIRST_COORDINATE} 属性值
     * @param reversed    传动轴是否反转
     * @return 进气方向的下标（0..5）
     */
    public static int inletFor(int facingIndex, boolean vertical, boolean reversed) {
        return GasAxisPlacement.opposite(outletFor(facingIndex, vertical, reversed));
    }

    /**
     * <b>玩家水平朝向的「垂直方向」</b>（顺时针 90°）—— 气泵自由放置时的意图方向。
     *
     * <p>2026-12-29（用户：「气体泵要横过来，开口在两侧」）：空旷处放泵时，功能轴
     * 取<b>垂直于玩家水平朝向</b>的那根水平轴 ⇒ 进 / 出气口在玩家的左右两侧。
     * 把本方法返回的方向下标喂给 {@link GasAxisPlacement#axisForPlacement} 即可复用
     * 共用定轴优先级：规则①直管对齐、规则③唯一可接轴吸附都不变，只把规则②/④的
     * 「玩家意图轴」换成垂直轴。
     * <ul>
     *   <li>{@code NORTH} → {@code EAST}（轴 Z → X）</li>
     *   <li>{@code SOUTH} → {@code WEST}（轴 Z → X）</li>
     *   <li>{@code EAST} → {@code SOUTH}（轴 X → Z）</li>
     *   <li>{@code WEST} → {@code NORTH}（轴 X → Z）</li>
     * </ul>
     *
     * @param playerDirIndex 玩家水平朝向的方向下标（0..5，必须水平）
     * @return 与它垂直的另一根水平方向下标（0..5）
     * @throws IllegalArgumentException 收到竖直方向下标
     */
    public static int perpendicularDir(int playerDirIndex) {
        GasAxisPlacement.requireDir(playerDirIndex);
        if (!isHorizontal(playerDirIndex)) {
            throw new IllegalArgumentException(
                    "气泵的玩家方向恒水平，收到竖直方向下标 " + playerDirIndex);
        }
        return clockwise(playerDirIndex);
    }

    /**
     * <b>放下时传动方向取哪一面</b>（见类 javadoc 的两条）。
     *
     * @param flowAxis       目标功能轴下标（0..2）
     * @param playerDirIndex 玩家放下方向的下标（0..5，来自 {@code getNearestLookingDirections()[0]}）
     * @return <b>传动方向</b>的方向下标（恒水平、恒 ⟂ {@code flowAxis}）
     */
    public static int driveForFlowAxis(int flowAxis, int playerDirIndex) {
        GasAxisPlacement.requireAxis(flowAxis);
        GasAxisPlacement.requireDir(playerDirIndex);
        if (isHorizontal(playerDirIndex) && GasAxisPlacement.DIR_AXIS[playerDirIndex] != flowAxis) {
            return playerDirIndex;
        }
        for (int d = 0; d < GasAxisPlacement.DIR_COUNT; d++) {
            if (isHorizontal(d) && GasAxisPlacement.DIR_AXIS[d] != flowAxis) {
                return d;
            }
        }
        throw new IllegalStateException("Impossible: 任何轴都有水平垂直方向");
    }

    /**
     * <b>放下时的 FACING</b> = 传动方向的相反方向（车身「正面」，传动面 = 它的反面）。
     *
     * @param flowAxis       目标功能轴下标（0..2）
     * @param playerDirIndex 玩家放下方向的下标
     * @return {@code FACING} 的方向下标（恒水平）
     */
    public static int facingForFlowAxis(int flowAxis, int playerDirIndex) {
        return GasAxisPlacement.opposite(driveForFlowAxis(flowAxis, playerDirIndex));
    }

    /**
     * <b>放下时的 {@code AXIS_ALONG_FIRST_COORDINATE}</b> —— 功能轴竖直 ⇒ true。
     *
     * @param flowAxis 目标功能轴下标（0..2）
     * @return {@code axis_along_first} 的值
     */
    public static boolean axisAlongFirstFor(int flowAxis) {
        return isVertical(flowAxis);
    }

    // ── 内部工具：水平面的顺时针 / 逆时针（视图从上往下）──────────────────────
    //
    //   与 MC 的 Direction#getClockWise 逐字同向：
    //     NORTH -> EAST -> SOUTH -> WEST -> NORTH
    //   旧实现的 inletFace = facing.getCounterClockWise() / outletFace = facing.getClockWise()
    //   就是这两条 ⇒ 老存档的进/出朝向不可能漂移。

    /** 水平方向顺时针 90°（{@code getClockWise}）；非水平方向回落到 {@link #NORTH}。 */
    private static int clockwise(int dirIndex) {
        GasAxisPlacement.requireDir(dirIndex);
        return switch (dirIndex) {
            case NORTH -> EAST;
            case EAST -> SOUTH;
            case SOUTH -> WEST;
            case WEST -> NORTH;
            default -> NORTH;                 // 竖直方向没有「水平顺时针」，不该被调用
        };
    }

    /**
     * 水平方向逆时针 90°（{@code getCounterClockWise}）；仅自测与对称性核对用。
     *
     * @param dirIndex 方向下标
     * @return 逆时针 90° 后的方向下标
     */
    public static int counterClockwise(int dirIndex) {
        GasAxisPlacement.requireDir(dirIndex);
        return switch (dirIndex) {
            case NORTH -> WEST;
            case WEST -> SOUTH;
            case SOUTH -> EAST;
            case EAST -> NORTH;
            default -> NORTH;
        };
    }
}
