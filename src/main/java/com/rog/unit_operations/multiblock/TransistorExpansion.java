/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>晶体管计算机的扩展机柜扫描（纯口径）</b> —— 零 MC import，离线自测可加载。
 *
 * <h2>规则（2026-12-26 拍板 Q9/Q10）</h2>
 * <ul>
 *   <li>核心 {@link TransistorComputerLayout#SPEC} 不动、校验不变（只看包围盒 462 格）；</li>
 *   <li>扩展槽位在<b>左右两侧</b>，沿后排机柜带对齐：{@code z=0..1 · y=0..5}；
 *       西侧 {@code x=-1..-4}、东侧 {@code x=11..14}，每侧最多 4 个槽；</li>
 *   <li>一个槽 = 1 宽 × 2 深 × 6 高 = <b>12 格同种</b>可扩展模块
 *       （CPU 柜 / 存储柜 / 电源柜 / 冷却风扇 / 磁带机）；</li>
 *   <li>列必须与核心或前一列<b>连续</b>：某一侧第 k 列（k=0 紧贴核心）有效的前提是
 *       0..k-1 全部有效；遇到第一个无效列即停止该侧扫描（后面隔着空位的列不算）；</li>
 *   <li>未填满 / 混种 / 掺入其它方块 ⇒ 该列无效，<b>不破坏核心成型</b>（只是不计入扩展）。</li>
 * </ul>
 *
 * <h2>每列效果（进入 {@code ResearchTuning} 的主机列数）</h2>
 * <ul>
 *   <li>CPU 柜：CPU 总列数 +1 → 速度 +0.25×，rank6 运行温度目标 +9 °C（公式不变）；</li>
 *   <li>存储柜：存储总列数 +1 → 队列槽 +2；</li>
 *   <li>电源柜：电源总列数 +1 → FE 上限 +8,000；</li>
 *   <li>冷却风扇：风扇总组数 +1 → 散热上限 +10 °C；</li>
 *   <li>磁带机：程序带预读 —— 每列让研究速度额外 +10%（与 CPU 倍率相乘），最多 8 列
 *       （{@code ResearchTuning.TAPE_SPEED_PER_COL} / {@code MAX_TAPE}）。</li>
 * </ul>
 * <p>核心自带 4 CPU / 2 存储 / 2 电源 / 4 风扇；合计最多 8 列扩展（CPU 最多 12 列、存储 / 电源最多 10、
 * 风扇最多 12）。上下文（世界坐标）的读取在 BE 里做；本类只问 {@link BlockReader} 要 authored 坐标的方块 id。
 */
public final class TransistorExpansion {

    private TransistorExpansion() {
    }

    /** 每侧最多扩展列数。 */
    public static final int MAX_PER_SIDE = 4;

    /** 核心自带 CPU 柜列数。 */
    public static final int CORE_CPU = 4;
    /** 核心自带存储柜列数。 */
    public static final int CORE_STORAGE = 2;
    /** 核心自带电源柜列数。 */
    public static final int CORE_PSU = 2;
    /** 核心自带冷却风扇组数。 */
    public static final int CORE_FANS = 4;

    /** 扩展列宽（X 方向格数）。 */
    public static final int COLUMN_WIDTH = 1;
    /** 扩展列深（Z 方向：z=0..1）。 */
    public static final int COLUMN_DEPTH = 2;
    /** 扩展列高（Y 方向：y=0..5）。 */
    public static final int COLUMN_HEIGHT = 6;
    /** 一列总格数（1×2×6）。 */
    public static final int COLUMN_CELLS = COLUMN_WIDTH * COLUMN_DEPTH * COLUMN_HEIGHT;

    /** 可扩展模块种类。 */
    public enum Kind {
        /** CPU 柜。 */
        CPU("unit_operations:transistor_cpu_cabinet"),
        /** 存储柜。 */
        STORAGE("unit_operations:transistor_storage_cabinet"),
        /** 电源柜。 */
        PSU("unit_operations:transistor_psu_cabinet"),
        /** 冷却风扇。 */
        FAN("unit_operations:transistor_cooling_fan"),
        /** 磁带机（程序带预读：每列速度额外 +10%）。 */
        TAPE("unit_operations:transistor_tape_drive");

        private final String blockId;

        Kind(String blockId) {
            this.blockId = blockId;
        }

        /** @return 完整方块 id */
        public String blockId() {
            return blockId;
        }
    }

    /** 按方块 id 找可扩展种类；不是五种之一 ⇒ {@code null}。 */
    public static Kind kindOf(String fullBlockId) {
        if (fullBlockId == null) {
            return null;
        }
        for (Kind k : Kind.values()) {
            if (k.blockId.equals(fullBlockId)) {
                return k;
            }
        }
        return null;
    }

    /** 读取 authored 相对坐标 {@code (x,y,z)} 处的方块 id（空位返回 {@code "minecraft:air"} 或 null 都行）。 */
    @FunctionalInterface
    public interface BlockReader {
        /** @return 该格的完整方块 id；读不到 / 空气返回 null 或 {@code "minecraft:air"} */
        String idAt(int x, int y, int z);
    }

    /**
     * 扫描结果。
     *
     * @param extraCpu     额外 CPU 柜列数
     * @param extraStorage 额外存储柜列数
     * @param extraPsu     额外电源柜列数
     * @param extraFans    额外冷却风扇列数
     * @param extraTape    额外磁带机列数
     * @param westColumns  西侧有效列数（0..4）
     * @param eastColumns  东侧有效列数（0..4）
     */
    public record HostCounts(int extraCpu, int extraStorage, int extraPsu, int extraFans,
                             int extraTape, int westColumns, int eastColumns) {

        /** CPU 总列数（核心 4 + 扩展）。 */
        public int cpuCols() {
            return CORE_CPU + extraCpu;
        }

        /** 存储总列数（核心 2 + 扩展）。 */
        public int storageCols() {
            return CORE_STORAGE + extraStorage;
        }

        /** 电源总列数（核心 2 + 扩展）。 */
        public int psuCols() {
            return CORE_PSU + extraPsu;
        }

        /** 冷却风扇总组数（核心 4 + 扩展）。 */
        public int fanCols() {
            return CORE_FANS + extraFans;
        }

        /** 磁带机扩展列数（0..8；程序带预读，每列速度额外 +10%）。 */
        public int tapeCols() {
            return extraTape;
        }

        /** 扩展总列数（0..8）。 */
        public int totalExtra() {
            return extraCpu + extraStorage + extraPsu + extraFans + extraTape;
        }
    }

    /** 没有扩展时的主机列数（核心默认）。 */
    public static final HostCounts NONE = new HostCounts(0, 0, 0, 0, 0, 0, 0);

    /**
     * 扫描左右两侧扩展列。
     *
     * @param reader authored 坐标读取器（x 可跨 -4..14；y 0..5；z 0..1）
     * @return 主机列数（含核心）
     */
    public static HostCounts scan(BlockReader reader) {
        int[] west = scanSide(reader, true);
        int[] east = scanSide(reader, false);
        return new HostCounts(
                west[0] + east[0], west[1] + east[1], west[2] + east[2],
                west[3] + east[3], west[4] + east[4], west[5], east[5]);
    }

    /**
     * 扫一侧；返回 {@code {cpu, storage, psu, fans, tape, validColumns}}。
     */
    private static int[] scanSide(BlockReader reader, boolean westSide) {
        int[] out = new int[6];
        for (int k = 0; k < MAX_PER_SIDE; k++) {
            int x = westSide ? -(k + 1) : (TransistorComputerLayout.SIZE_X + k);
            Kind kind = columnKind(reader, x);
            if (kind == null) {
                break;   // 不完整 / 混种 ⇒ 该列无效；连续规则要求后面也不再算
            }
            switch (kind) {
                case CPU -> out[0]++;
                case STORAGE -> out[1]++;
                case PSU -> out[2]++;
                case FAN -> out[3]++;
                case TAPE -> out[4]++;
                default -> { }
            }
            out[5]++;
        }
        return out;
    }

    /**
     * 检查某一列（x 固定）是否 12 格全为同一种可扩展模块。
     *
     * @return 该列种类；不合格 ⇒ {@code null}
     */
    private static Kind columnKind(BlockReader reader, int x) {
        Kind found = null;
        for (int y = 0; y < COLUMN_HEIGHT; y++) {
            for (int z = 0; z < COLUMN_DEPTH; z++) {
                Kind k = kindOf(reader.idAt(x, y, z));
                if (k == null) {
                    return null;
                }
                if (found == null) {
                    found = k;
                } else if (found != k) {
                    return null;
                }
            }
        }
        return found;
    }
}
