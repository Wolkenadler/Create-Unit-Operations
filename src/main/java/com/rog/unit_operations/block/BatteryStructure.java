/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.Arrays;

/**
 * <b>储能电池多方块合并 / 共享能量池的纯逻辑</b>（2026-12-29 改版；零 Minecraft import）。
 *
 * <h2>🔴 用户口径（与 Create 流体储罐同型）</h2>
 * <ul>
 *   <li>只合并<b>同档</b>（同一个 block id）面相邻的连通块；异档相邻各自独立。</li>
 *   <li>一个连通块必须是一个<b>竖向柱体</b>：水平截面为完整正方形，边长只能是
 *       {@link #MIN_SIDE}..{@link #MAX_SIDE}（1 / 2 / 3）；竖直方向连续堆叠任意高度
 *       （≥1 层）；每一层都是同样边长、格全满的正方形。满足 ⇒ 整个连通块合并为一个
 *       多方块「整体」（共享能量池）；不满足（1×2 长条 / 2×3 / L 形 / 2×2 底座上只叠
 *       1 格 / 缺角…）⇒ 整个连通块<b>不合并</b>，每块按独立 1×1×1 单块行为。</li>
 *   <li>合并后：总容量 = 单块容量 × 块数；最大充 / 放 = 单块 maxIn / maxOut × 块数
 *       （N 块并联；T8 仍非对称）；满充满放 1:1 无损。</li>
 * </ul>
 *
 * <h2>🔴 long 运算（2026-12-30 long 化：不再 int 饱和）</h2>
 * 单块最大容量 524,288,000（T7/T8），2×2（4 块）= 2,097,152,000 仍在 int 内，5 块起
 * （3×3 或 2×2×2 等）就会越过 {@link Integer#MAX_VALUE}（如 3×3×1 = 4,718,592,000、
 * 2×2×2 = 4,194,304,000）。因此池容量 / 池速率 / 存量 / 份额 / 分配结果全部是
 * <b>{@code long}</b>：{@link #poolCapacity} / {@link #poolRate} 直接返回
 * {@code (long) 单块 × 块数}（只在 long 自身溢出时饱和到 {@link Long#MAX_VALUE}），
 * {@link #removedShare} / {@link #remainingAfterRemoval} / {@link #allocate} 也全用
 * long 算术，不再有 int 上限。外部 {@code IEnergyStorage} 的 int 读数由
 * {@code BatteryEnergyStorage} 适配层按 {@link Integer#MAX_VALUE} 夹取。
 *
 * <h2>🔴 拆 / 放 / 分裂的守恒算术（纯函数，离线自测钉死）</h2>
 * <ul>
 *   <li><b>拆一块</b>：被拆块应得份额 {@code share = floor(S / N)}（{@link #removedShare}）；
 *       剩余 {@code S' = S - share}（{@link #remainingAfterRemoval}）。因为
 *       {@code S ≤ c×N}，可证 {@code share ≤ c} 且 {@code S' ≤ c×(N−1)}：不会溢出
 *       被拆块容量，也不会超出剩余块的总容量（无溢出也守恒；总能量 = share + S'）。</li>
 *   <li><b>拆后剩余分配</b>（{@link #allocate}）：剩余块按新形状分成若干「单元」——
 *       合法柱体 = 一个单元（权重 = 块数）；非法连通块 = 每块各成一个独立单元（权重 1）。
 *       每个单元容量 = 单块容量 × 单元块数（long，不再 int 饱和）。按块数比例向下取整分配，
 *       余数优先补给主单元（原 controller 所在单元；若原 controller 被拆则给
 *       坐标最小 / 新主 controller 所在单元），仍有余数则按单元顺序循环给未满的单元
 *       各 +1（保证不超容量）。总分配 = min(S', 各单元容量之和)（long）。</li>
 *   <li><b>放一块</b>：新块组件电量进入所在连通块总账；合法 ⇒ 一个池（容量 ×N，
 *       溢出 clamp 到总容量）；非法 ⇒ 旧的合法结构溶解 / 各块独立，同样按比例
 *       {@link #allocate} 重新分配（新块自己保留其组件电量若仍独立）。</li>
 * </ul>
 */
public final class BatteryStructure {

    /** 水平截面最小边长（1×1）。 */
    public static final int MIN_SIDE = 1;
    /** 水平截面最大边长（3×3；与 Create 储罐的小/中/大口径对应）。 */
    public static final int MAX_SIDE = 3;

    private BatteryStructure() {
    }

    /**
     * 形状判定结果（不可变）。
     * <ul>
     *   <li>{@link #valid} = true ⇒ {@link #side} ∈ 1..3、{@link #height} ≥ 1、
     *       {@link #blocks} = side² × height；</li>
     *   <li>false ⇒ 非法（{@link #side} / {@link #height} / {@link #blocks} 均为 0）。</li>
     * </ul>
     */
    public static final class Shape {
        /** 是否形成合法柱体。 */
        public final boolean valid;
        /** 水平边长（1..3；非法 = 0）。 */
        public final int side;
        /** 竖直高度（层数；非法 = 0）。 */
        public final int height;
        /** 块数 = side² × height（非法 = 0）。 */
        public final int blocks;

        private Shape(boolean valid, int side, int height, int blocks) {
            this.valid = valid;
            this.side = side;
            this.height = height;
            this.blocks = blocks;
        }

        private static final Shape INVALID = new Shape(false, 0, 0, 0);

        private static Shape of(int side, int height) {
            return new Shape(true, side, height, side * side * height);
        }
    }

    /** 非法形状单例（供调用方比较 / 判空）。 */
    public static final Shape INVALID = Shape.INVALID;

    /**
     * 合法柱体判定（纯函数）。
     *
     * <p>输入是一个同档连通块的全部坐标（{@code int[]{x, y, z}}）。判定：
     * 1) x / z 跨度相等且为 1..3（完整正方形截面）；2) y 连续（min..max）；
     * 3) 每一层的 side×side 格子全满且与其它层对齐（x/z 范围一致）；4) 无重复坐标；
     * 5) 总块数恰好 side² × height。
     *
     * @param positions 连通块坐标数组（每项长度 3；允许 null / 空 ⇒ 非法）
     * @return 合法 Shape（side / height / blocks）或 {@link #INVALID}
     */
    public static Shape analyze(int[][] positions) {
        if (positions == null || positions.length == 0) {
            return INVALID;
        }
        int minX = Integer.MAX_VALUE;
        int maxX = Integer.MIN_VALUE;
        int minY = Integer.MAX_VALUE;
        int maxY = Integer.MIN_VALUE;
        int minZ = Integer.MAX_VALUE;
        int maxZ = Integer.MIN_VALUE;
        for (int[] p : positions) {
            if (p == null || p.length != 3) {
                return INVALID;
            }
            minX = Math.min(minX, p[0]);
            maxX = Math.max(maxX, p[0]);
            minY = Math.min(minY, p[1]);
            maxY = Math.max(maxY, p[1]);
            minZ = Math.min(minZ, p[2]);
            maxZ = Math.max(maxZ, p[2]);
        }
        int sideX = maxX - minX + 1;
        int sideZ = maxZ - minZ + 1;
        if (sideX != sideZ || sideX < MIN_SIDE || sideX > MAX_SIDE) {
            return INVALID;
        }
        int side = sideX;
        int height = maxY - minY + 1;
        if (height < 1 || positions.length != side * side * height) {
            return INVALID;
        }
        // 每层必须是完整的 side×side 正方形，且所有层 x/z 范围一致（由 minX/minZ 对齐）。
        boolean[] seen = new boolean[positions.length];
        for (int[] p : positions) {
            int dx = p[0] - minX;
            int dy = p[1] - minY;
            int dz = p[2] - minZ;
            if (dx < 0 || dx >= side || dy < 0 || dy >= height || dz < 0 || dz >= side) {
                return INVALID;
            }
            int idx = (dy * side + dz) * side + dx;
            if (seen[idx]) {
                return INVALID;
            }
            seen[idx] = true;
        }
        for (boolean b : seen) {
            if (!b) {
                return INVALID;
            }
        }
        return Shape.of(side, height);
    }

    /**
     * 边长为 {@code side}、高度为 {@code height} 的柱体块数（side² × height）。
     *
     * @param side   水平边长
     * @param height 层数
     * @return 块数
     */
    public static int blockCount(int side, int height) {
        return side * side * height;
    }

    /**
     * 合并池总容量 = 单块容量 × 块数（long，不再 int 饱和：T7/T8 5 块起可超过 int）。
     *
     * @param perBlockCapacity 单块容量（FE）
     * @param blocks           合并块数（≥1；≤0 返回 0）
     * @return 池容量（FE，long；仅 long 溢出时饱和到 {@link Long#MAX_VALUE}）
     */
    public static long poolCapacity(int perBlockCapacity, int blocks) {
        return satMul(Math.max(0, perBlockCapacity), Math.max(0, blocks));
    }

    /**
     * 合并池最大充 / 放速率 = 单块速率 × 块数（long，不再 int 饱和）。
     *
     * @param perBlockRate 单块速率（maxIn 或 maxOut，FE/t）
     * @param blocks       合并块数（≥1；≤0 返回 0）
     * @return 池速率（FE/t，long）
     */
    public static long poolRate(int perBlockRate, int blocks) {
        return satMul(Math.max(0, perBlockRate), Math.max(0, blocks));
    }

    /**
     * 拆一块时给被拆块物品的份额 = floor(totalStored / blockCount)（见类头守恒证明）。
     *
     * @param totalStored 拆除前整体池存量（FE，long）
     * @param blockCount  拆除前整体块数 N（≥1）
     * @return 被拆块应得 FE（0..单块容量，long）
     */
    public static long removedShare(long totalStored, int blockCount) {
        if (blockCount <= 0 || totalStored <= 0L) {
            return 0L;
        }
        return totalStored / blockCount;
    }

    /**
     * 拆一块后留给剩余结构的存量 = totalStored − removedShare。
     *
     * @param totalStored 拆除前整体池存量（FE，long）
     * @param blockCount  拆除前整体块数 N（≥1）
     * @return 剩余存量（FE；≤ 单块容量 × (N−1)，long）
     */
    public static long remainingAfterRemoval(long totalStored, int blockCount) {
        if (totalStored <= 0L) {
            return 0L;
        }
        return totalStored - removedShare(totalStored, blockCount);
    }

    /**
     * 把一份存量按单元块数比例分给若干新单元（纯函数；拆后分裂 / 溶解 / 放置重排共用）。
     *
     * <ul>
     *   <li>{@code groupSizes.length} = 单元个数；每个单元容量 = {@code poolCapacity(perBlockCapacity, size)}（long）；</li>
     *   <li>有效总量 = min(totalStored, Σ 各单元容量)（long）；</li>
     *   <li>先按 {@code floor(有效总量 × size / 总块数)} 分给每个单元（不超过其容量）；</li>
     *   <li>余数从 {@code primaryIndex} 开始、按单元索引顺序循环，每次给仍有容量的单元 +1
     *       直到分完（保证每单元 ≤ 容量且总和精确 = 有效总量）。</li>
     * </ul>
     *
     * @param totalStored      待分配存量（FE，long）
     * @param perBlockCapacity 单块容量（FE；决定每个单元的容量）
     * @param groupSizes       各单元块数（每项 ≥1）
     * @param primaryIndex     主单元索引（余数优先；越界则按 0 处理）
     * @return 与 groupSizes 等长的分配结果（long；总和 = min(totalStored, Σ容量)）
     */
    public static long[] allocate(long totalStored, int perBlockCapacity, int[] groupSizes, int primaryIndex) {
        if (groupSizes == null || groupSizes.length == 0) {
            return new long[0];
        }
        int groups = groupSizes.length;
        long[] out = new long[groups];
        long totalBlocks = 0;
        long[] caps = new long[groups];
        long totalCap = 0;
        int perBlock = Math.max(0, perBlockCapacity);
        for (int i = 0; i < groups; i++) {
            int size = Math.max(0, groupSizes[i]);
            totalBlocks += size;
            long cap = satMul(perBlock, size);
            caps[i] = cap;
            totalCap = satAdd(totalCap, cap);
        }
        if (totalBlocks <= 0 || totalStored <= 0L) {
            return out;
        }
        long effective = Math.min(totalStored, totalCap);
        if (effective <= 0L) {
            return out;
        }
        long distributed = 0L;
        for (int i = 0; i < groups; i++) {
            if (groupSizes[i] <= 0) {
                continue;
            }
            // floor(effective * size / totalBlocks)，除法拆开避免乘法溢出
            long share = (effective / totalBlocks) * groupSizes[i]
                    + (effective % totalBlocks) * groupSizes[i] / totalBlocks;
            if (share > caps[i]) {
                share = caps[i];
            }
            out[i] = share;
            distributed += share;
        }
        long rem = effective - distributed;
        int primary = (primaryIndex >= 0 && primaryIndex < groups) ? primaryIndex : 0;
        while (rem > 0L) {
            boolean any = false;
            for (int step = 0; step < groups && rem > 0L; step++) {
                int i = (primary + step) % groups;
                if (groupSizes[i] <= 0) {
                    continue;
                }
                if (out[i] < caps[i]) {
                    out[i]++;
                    rem--;
                    any = true;
                }
            }
            if (!any) {
                break;
            }
        }
        return out;
    }

    /** 非负 long 乘法，溢出饱和到 {@link Long#MAX_VALUE}。 */
    private static long satMul(long a, long b) {
        if (a <= 0L || b <= 0L) {
            return 0L;
        }
        if (a > Long.MAX_VALUE / b) {
            return Long.MAX_VALUE;
        }
        return a * b;
    }

    /** 非负 long 加法，溢出饱和到 {@link Long#MAX_VALUE}。 */
    private static long satAdd(long a, long b) {
        if (a <= 0L) {
            return Math.max(0L, b);
        }
        if (b <= 0L) {
            return a;
        }
        if (a > Long.MAX_VALUE - b) {
            return Long.MAX_VALUE;
        }
        return a + b;
    }

    /**
     * 把 long 饱和到 int 的 {@code [0, Integer.MAX_VALUE]}（兼容旧调用；结构内部已全 long）。
     *
     * @param value long 值
     * @return 饱和 int
     */
    public static int saturate(long value) {
        if (value <= 0) {
            return 0;
        }
        return value >= Integer.MAX_VALUE ? Integer.MAX_VALUE : (int) value;
    }

    /**
     * 调试 / 自测用：数组字符串（避免 Java 数组 toString 的坑）。
     *
     * @param a 数组
     * @return 文本
     */
    public static String debug(int[] a) {
        return Arrays.toString(a);
    }

    /**
     * 调试 / 自测用：long 数组字符串。
     *
     * @param a 数组
     * @return 文本
     */
    public static String debug(long[] a) {
        return Arrays.toString(a);
    }
}
