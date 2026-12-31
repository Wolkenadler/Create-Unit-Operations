/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>高压 / 特高压连接器的纯函数规则</b>（无任何 MC 类型，离线自测直接断言）——
 * 设计真值：{@code 预览/电力连接器-20261229/design.md} §5 输电规则 / §6 接口上限 / §7 状态。
 *
 * <ul>
 *   <li><b>建链规则</b>（{@link #checkLink}）：同型互连 · 欧氏距离 ≤ 24 / 48 · 每端 ≤ 6 / 4 链接 ·
 *       非自连；跨型 / 超长 / 满链接 / 自连分别给出 {@link Reject}；</li>
 *   <li><b>每刻输电口径</b>：每连接器每刻抽 / 送 ≤ 额定（16,384 / 65,536 FE/t）；无损、无缓存；
 *       受电按对方 maxReceive 夹取；同一 FE 口方块端口合计 ≤ {@link #FE_PORT_CAP}（65,536 FE/t）；</li>
 *   <li><b>网络流量</b>：{@code flow = min(Σ 可供, Σ 可受)}，再按确定性顺序贪心分配
 *       （{@link #greedyAlloc} / {@link #totalFlow}）；</li>
 *   <li><b>状态</b>：{@link State}（未连 / 无源 / 无受电 / 运行 / 满载）。</li>
 * </ul>
 */
public final class PowerConnectorRules {

    private PowerConnectorRules() {
    }

    // ── 冻结常量（design.md §2 / §6）────────────────────────────────────────

    /** 高压连接器额定（FE/t）。 */
    public static final int HV_RATED = 16_384;
    /** 特高压连接器额定（FE/t）。 */
    public static final int UHV_RATED = 65_536;
    /** 特高压 / 高压 额定倍数（= 4）。 */
    public static final int UHV_MULTIPLE = 4;
    /** 高压导线单根最长（格）。 */
    public static final int HV_MAX_LEN = 24;
    /** 特高压导线单根最长（格）。 */
    public static final int UHV_MAX_LEN = 48;
    /** 高压连接器每端最多链接（条）。 */
    public static final int HV_MAX_LINKS = 6;
    /** 特高压连接器每端最多链接（条）。 */
    public static final int UHV_MAX_LINKS = 4;
    /** {@code machine_fe_port} 单口最大抽取上限（FE/t）= 当前最高发电机峰值。 */
    public static final int FE_PORT_CAP = 65_536;
    /** 同一方块 6 个面各最多 1 个连接器。 */
    public static final int FACES_PER_BLOCK = 6;

    /** 建链结果 / 拒绝原因。 */
    public enum Reject {
        /** 允许建链。 */
        OK,
        /** 导线与连接器电压等级不符（分型不互连）。 */
        TYPE_MISMATCH,
        /** 两端中心欧氏距离超过该等级上限（24 / 48 格）。 */
        TOO_LONG,
        /** 端点的链接数已达上限（6 / 4 条）。 */
        LINKS_FULL,
        /** 不能连接同一个连接器。 */
        SELF
    }

    /** 连接器 / 网络状态（HUD 用）。 */
    public enum State {
        /** 没有导线链接：不抽不送。 */
        UNLINKED,
        /** 网内没有 FE 源（或源余量 = 0）：不动作。 */
        NO_SOURCE,
        /** 网内没有可接收 FE 的受电方块（或受电已满）：不抽不送。 */
        NO_SINK,
        /** 输送中（0 < flow < 额定）。 */
        TRANSFER,
        /** 有连接器每刻抽 / 送达到额定：超出部分不抽。 */
        SATURATED
    }

    // ── 距离 ────────────────────────────────────────────────────────────────

    /** 两块中心（+0.5）之间的欧氏距离（格，含 Y 轴）。 */
    public static double distance(int ax, int ay, int az, int bx, int by, int bz) {
        double dx = (ax - bx);
        double dy = (ay - by);
        double dz = (az - bz);
        return Math.sqrt(dx * dx + dy * dy + dz * dz);
    }

    /** 欧氏距离的平方（免开方比较用）。 */
    public static double distanceSq(int ax, int ay, int az, int bx, int by, int bz) {
        double dx = (ax - bx);
        double dy = (ay - by);
        double dz = (az - bz);
        return dx * dx + dy * dy + dz * dz;
    }

    // ── 导线锚点（纯函数）──────────────────────────────────────────────────

    /**
     * <b>导线锚点自方块最小角起算的表面高度（格）</b>：HV = 7/16（接线耳顶面 7 px），
     * UHV = 9/16（接线耳顶面 9 px）—— 与 {@code PowerConnectorBlock.HV_BOXES / UHV_BOXES}
     * 的柱高一致（模型盒坐标 0..16 是「方块最小角 → 最大角」，不是相对中心）。
     *
     * @param uhv true = 特高压（9/16）；false = 高压（7/16）
     * @return 接线耳顶面在方块局部坐标里的高度（格）
     */
    public static double wireAnchorTip(boolean uhv) {
        return (uhv ? 9.0 : 7.0) / 16.0;
    }

    /**
     * <b>导线锚点相对方块中心（+0.5）的偏移（格）</b>：沿柱身朝外方向（outward）取
     * {@code tip - 0.5}（HV -1/16 · UHV +1/16）。
     * <p>🔴 旧实现用 {@code center + outward × tip}，把「自方块最小角起算的柱高」直接加到
     * 方块中心上，整体偏高 0.5 格（贴地 HV 落 y=15/16 而非 7/16，UHV 落 17/16 而非 9/16）。
     * 正确口径：{@code 世界坐标 = 中心 + outward × (tip - 0.5)} ——
     * 贴地（facing=DOWN、outward=UP）HV y=7/16、UHV y=9/16；6 向旋转 / 上下颠倒一致。
     *
     * @param outwardStepX 朝外方向单位向量 x 分量（-1 / 0 / 1）
     * @param outwardStepY 朝外方向单位向量 y 分量（-1 / 0 / 1）
     * @param outwardStepZ 朝外方向单位向量 z 分量（-1 / 0 / 1）
     * @param uhv          true = 特高压（9/16）；false = 高压（7/16）
     * @return {@code {dx, dy, dz}}（相对方块中心的偏移，格）
     */
    public static double[] wireAnchorOffset(int outwardStepX, int outwardStepY, int outwardStepZ, boolean uhv) {
        double d = wireAnchorTip(uhv) - 0.5;
        return new double[] {outwardStepX * d, outwardStepY * d, outwardStepZ * d};
    }

    // ── 建链规则 ────────────────────────────────────────────────────────────

    /**
     * <b>建链校验（纯函数）</b>。
     *
     * @param wireTier    手持导线的电压等级短 id（{@link PowerConnectorTier#id()}）
     * @param startTier   起点连接器的等级短 id
     * @param targetTier  目标连接器的等级短 id
     * @param dist        两端方块中心欧氏距离（格）
     * @param startLinks  起点连接器当前链接数
     * @param targetLinks 目标连接器当前链接数
     * @param samePos     起点与目标是否同一格
     * @return {@link Reject#OK} 或具体拒绝原因
     */
    public static Reject checkLink(String wireTier, String startTier, String targetTier,
                                   double dist, int startLinks, int targetLinks, boolean samePos) {
        PowerConnectorTier wire = PowerConnectorTier.byId(wireTier);
        PowerConnectorTier start = PowerConnectorTier.byId(startTier);
        PowerConnectorTier target = PowerConnectorTier.byId(targetTier);
        if (wire == null || start == null || target == null) {
            return Reject.TYPE_MISMATCH;
        }
        // 分型：导线、起点、目标必须是同一电压等级
        if (wire != start || wire != target) {
            return Reject.TYPE_MISMATCH;
        }
        if (samePos) {
            return Reject.SELF;
        }
        if (dist > wire.maxLength() + 1e-9) {
            return Reject.TOO_LONG;
        }
        if (startLinks >= wire.maxLinks() || targetLinks >= wire.maxLinks()) {
            return Reject.LINKS_FULL;
        }
        return Reject.OK;
    }

    // ── 每刻输电口径 ────────────────────────────────────────────────────────

    /**
     * 单连接器每刻可抽出量的夹取：{@code min(额定, 源当前可抽)}。
     * 无损：抽多少就是多少，不会多抽也不会凭空造电。
     */
    public static int supplyCap(int rated, int sourceAvailable) {
        if (rated <= 0 || sourceAvailable <= 0) {
            return 0;
        }
        return Math.min(rated, sourceAvailable);
    }

    /**
     * 单连接器每刻可送入量的夹取：{@code min(额定, 受电方块当刻 maxReceive 余量)}。
     */
    public static int demandCap(int rated, int sinkMaxReceive) {
        if (rated <= 0 || sinkMaxReceive <= 0) {
            return 0;
        }
        return Math.min(rated, sinkMaxReceive);
    }

    /**
     * 同一 FE 口方块每刻的源上限：{@code min(源自身 maxExtract, 端口上限 65,536)}（≥ 0）。
     * 用：端口合计 ≤ {@link #FE_PORT_CAP}，且不突破机器自己的 maxExtract（火电 8,192 不变）。
     */
    public static int sourceTickCap(int sourceMaxExtract, int portCap) {
        int cap = portCap > 0 ? portCap : 0;
        int own = sourceMaxExtract > 0 ? sourceMaxExtract : 0;
        return Math.min(own, cap);
    }

    /** 某源方块本刻还剩多少可抽额度（已抽 ≤ 上限时返回剩余，否则 0）。 */
    public static int sourceBudgetLeft(int tickCap, int alreadyPulledThisTick) {
        return Math.max(0, tickCap - Math.max(0, alreadyPulledThisTick));
    }

    /** 取请求量与本刻额度、剩余需求的较小值（≥ 0）。 */
    public static int clampRequest(int requested, int budgetLeft) {
        if (requested <= 0 || budgetLeft <= 0) {
            return 0;
        }
        return Math.min(requested, budgetLeft);
    }

    /** 网络总流量 = {@code min(Σ 各连接器可供, Σ 各连接器可受)}（无损、零缓存）。 */
    public static int totalFlow(int[] supplyCaps, int[] demandCaps) {
        long s = 0;
        long d = 0;
        if (supplyCaps != null) {
            for (int v : supplyCaps) {
                if (v > 0) {
                    s += v;
                }
            }
        }
        if (demandCaps != null) {
            for (int v : demandCaps) {
                if (v > 0) {
                    d += v;
                }
            }
        }
        long m = Math.min(s, d);
        return (int) Math.min(Integer.MAX_VALUE, m);
    }

    /**
     * <b>确定性贪心分配</b>：按数组顺序把 {@code budget} 分给各额度，每项 ≤ 其额度；
     * 返回每项实际分配量（总和 = {@code min(budget, Σ caps)}，不超分、不丢量）。
     */
    public static int[] greedyAlloc(int[] caps, int budget) {
        int n = caps == null ? 0 : caps.length;
        int[] out = new int[n];
        int left = Math.max(0, budget);
        for (int i = 0; i < n && left > 0; i++) {
            int c = Math.max(0, caps[i]);
            int take = Math.min(c, left);
            out[i] = take;
            left -= take;
        }
        return out;
    }

    /**
     * 状态判定：未连 / 无源 / 无受电 / 满载 / 运行。
     *
     * @param linked      本连接器是否有链接（links &gt; 0）
     * @param totalSupply  网络可供合计（各连接器 supplyCap 之和）
     * @param totalDemand  网络可受合计
     * @param flow         实际每刻输送量
     * @param rated        本连接器额定
     * @param anySaturated 是否有连接器本刻抽 / 送达到额定
     */
    public static State classify(boolean linked, int totalSupply, int totalDemand, int flow,
                                 int rated, boolean anySaturated) {
        if (!linked) {
            return State.UNLINKED;
        }
        if (totalSupply <= 0) {
            return State.NO_SOURCE;
        }
        if (totalDemand <= 0 || flow <= 0) {
            return State.NO_SINK;
        }
        if (anySaturated || (rated > 0 && flow >= rated)) {
            return State.SATURATED;
        }
        return State.TRANSFER;
    }
}
