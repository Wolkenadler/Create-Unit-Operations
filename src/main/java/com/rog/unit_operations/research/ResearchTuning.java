/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

/**
 * <b>研究主机与终端的公式 / 常量唯一出处</b> —— 纯类（零 MC import ⇒ 离线自测可断言）。
 *
 * <h2>口径</h2>
 * 每一条都对应晶体管主机 32×5×15 异形单柜阵的模块划分
 * （固定默认 8 CPU / 4 存储 / 3 电源 / 12 风扇 / 3 磁带，取消扩展机柜）：
 * <ul>
 *   <li>研究速度倍率 = 0.5 + 0.25 × CPU 柜列（默认 8 → ×2.50）；</li>
 *   <li>研究队列槽位 = max(1, 2 × 存储柜列)（默认 4 → 8 槽）；</li>
 *   <li>FE 缓冲上限 = max(2,000, 8,000 × 电源柜列)（默认 3 → 24,000 FE）；</li>
 *   <li>散热上限 = 55 + 10 × 冷却风扇列（默认 12 → 175 °C）；</li>
 *   <li>运行温度（目标）= 40 + 6 × rank × (0.5 + CPU / 4)（空闲 40 °C）；</li>
 *   <li>CPU 负载 = 运行中 min(100, 30 + 12 × rank + 4 × (CPU − 1))；空闲 8%；</li>
 *   <li>有效时长 = 基准秒数 ÷ 速度倍率；程序带预读：磁带列每列让速度额外 +10%
 *       （与 CPU 倍率相乘，默认 3 列 → ×1.30，上限 8 列 → ×1.80）；FE 按进度线性扣；</li>
 *   <li>外部供电 = 1,200 FE/s；空白卡开始研究时一次扣、完成时等量吐废卡；</li>
 *   <li>废卡回收：4 张废卡 → 1 张纸；卡槽上限 64。</li>
 * </ul>
 * <p>🔴 模块列数有规格上限（上面括号里的 0..N）—— 越界输入在函数里夹紧，
 * 不信任调用方（滑条 / 方块状态被改坏也不该算出 NaN 或负上限）。
 */
public final class ResearchTuning {

    private ResearchTuning() {
    }

    // ── 主机模块：默认 / 上限 ────────────────────────────────────────────────
    /** 晶体管主机 32×5×15 异形单柜阵的固定默认 CPU 列数（4 台 CPU 凹形柜 × 2 列）。 */
    public static final int DEFAULT_CPU = 8;
    /** 默认存储柜列数（2 台存储 L 形柜 × 2 列）。 */
    public static final int DEFAULT_STORAGE = 4;
    /** 默认电源柜列数（3 台电源 I 形柜 × 1 列）。 */
    public static final int DEFAULT_PSU = 3;
    /** 默认冷却风扇列数（12 组 × 10 格，柜顶 10 组 + 主控塔顶冠 2 组）。 */
    public static final int DEFAULT_FANS = 12;
    /** 默认磁带列数（3 台磁带 I 形柜 × 1 列；程序带预读 ×1.30）。 */
    public static final int DEFAULT_TAPE = 3;

    /**
     * CPU 柜最大列数（规格上限；当前晶体管主机固定 8 列，不再扫描扩展机柜）。
     */
    public static final int MAX_CPU = 12;
    /** 存储柜最大列数（规格上限）。 */
    public static final int MAX_STORAGE = 10;
    /** 电源柜最大列数（规格上限）。 */
    public static final int MAX_PSU = 10;
    /** 冷却风扇最大组数（规格上限）。 */
    public static final int MAX_FANS = 12;
    /** 磁带机最大列数（规格上限，8 列 → ×1.80）。 */
    public static final int MAX_TAPE = 8;

    // ── 程序卡 ───────────────────────────────────────────────────────────────
    /** 卡槽上限（空白卡 / 废卡各自的叠加上限）。 */
    public static final int CARD_STACK = 64;
    /** 几张废卡回收成 1 张纸。 */
    public static final int SPENT_PER_PAPER = 4;
    /** 新世界 / 重置后的初始空白卡。 */
    public static final int INITIAL_CARDS = 24;

    // ── 能量 / 热 ────────────────────────────────────────────────────────────
    /** 外部供电速率（FE / 秒）。 */
    public static final double POWER_RATE = 1200.0;
    /** 新世界 / 重置后的初始 FE 缓冲。 */
    public static final double INITIAL_FE = 12400.0;

    /** 速度公式：基准倍率。 */
    public static final double SPEED_BASE = 0.5;
    /** 速度公式：每列 CPU 柜加成。 */
    public static final double SPEED_PER_CPU = 0.25;

    /** 木质研究桌速度倍率（= {@link #speedMultiplier(int) speedMultiplier(0)} = 0.50；全树可研）。 */
    public static final double DESK_SPEED = 0.5;
    /** 木质研究桌队列槽位（= {@link #queueSlots(int) queueSlots(0)} = 1）。 */
    public static final int DESK_QUEUE_SLOTS = 1;

    /** 程序带预读（磁带列）：每列研究速度额外加成（与 CPU 倍率相乘）。 */
    public static final double TAPE_SPEED_PER_COL = 0.10;

    /** 队列槽：每列存储柜的槽数。 */
    public static final int SLOTS_PER_STORAGE = 2;
    /** 队列槽：下限。 */
    public static final int SLOTS_MIN = 1;

    /** FE 缓冲：下限。 */
    public static final long FE_CAP_MIN = 2000L;
    /** FE 缓冲：每列电源柜。 */
    public static final long FE_CAP_PER_PSU = 8000L;

    /** 散热上限：基准（°C）。 */
    public static final int HEAT_CAP_BASE = 55;
    /** 散热上限：每组风扇加成（°C）。 */
    public static final int HEAT_CAP_PER_FAN = 10;

    /** 温度：空闲温度（°C）。 */
    public static final int TEMP_IDLE = 40;
    /** 温度：每 rank 运行温升系数（°C）。 */
    public static final int TEMP_PER_RANK = 6;

    /** CPU 负载：基准（%）。 */
    public static final int LOAD_BASE = 30;
    /** CPU 负载：每 rank（%）。 */
    public static final int LOAD_PER_RANK = 12;
    /** CPU 负载：每额外 CPU 柜（%）。 */
    public static final int LOAD_PER_CPU = 4;
    /** CPU 负载：空闲（%）。 */
    public static final int LOAD_IDLE = 8;

    // ── 纯函数（夹紧输入；越界不抛异常） ────────────────────────────────────

    private static int clamp(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    /** 研究速度倍率 = 0.5 + 0.25 × CPU 柜列。 */
    public static double speedMultiplier(int cpu) {
        return SPEED_BASE + SPEED_PER_CPU * clamp(cpu, 0, MAX_CPU);
    }

    /** 程序带预读倍率 = 1 + 0.10 × clamp(磁带机列, 0, 8)（0 列 → ×1.00；8 列 → ×1.80）。 */
    public static double tapeSpeedMultiplier(int tape) {
        return 1.0 + TAPE_SPEED_PER_COL * clamp(tape, 0, MAX_TAPE);
    }

    /** 总速度倍率 = CPU 倍率 × 磁带预读倍率。 */
    public static double combinedSpeedMultiplier(int cpu, int tape) {
        return speedMultiplier(cpu) * tapeSpeedMultiplier(tape);
    }

    /** 研究队列槽位 = max(1, 2 × 存储柜列)。 */
    public static int queueSlots(int storage) {
        return Math.max(SLOTS_MIN, SLOTS_PER_STORAGE * clamp(storage, 0, MAX_STORAGE));
    }

    /** FE 缓冲上限 = max(2,000, 8,000 × 电源柜列)。 */
    public static long feCapacity(int psu) {
        return Math.max(FE_CAP_MIN, FE_CAP_PER_PSU * clamp(psu, 0, MAX_PSU));
    }

    /** 散热上限 = 55 + 10 × 冷却风扇列（°C）。 */
    public static int heatCapacity(int fans) {
        return HEAT_CAP_BASE + HEAT_CAP_PER_FAN * clamp(fans, 0, MAX_FANS);
    }

    /**
     * 运行温度目标（°C）= 40 + 6 × rank × (0.5 + CPU / 4)。
     * <p>传 {@code rank = 0}（空闲）得到空闲温度 40 °C。
     */
    public static double targetTemperature(int rank, int cpu) {
        int c = clamp(cpu, 0, MAX_CPU);
        return TEMP_IDLE + TEMP_PER_RANK * Math.max(0, rank) * (0.5 + c / 4.0);
    }

    /** CPU 负载（%）= 运行中 min(100, 30 + 12 × rank + 4 × (CPU − 1))；rank 0（空闲）→ 8%。 */
    public static int cpuLoad(int rank, int cpu) {
        if (rank <= 0) {
            return LOAD_IDLE;
        }
        int c = clamp(cpu, 0, MAX_CPU);
        return Math.min(100, LOAD_BASE + LOAD_PER_RANK * rank + LOAD_PER_CPU * (c - 1));
    }

    /** 有效研究时长（秒）= 基准秒数 ÷ 研究速度倍率（无磁带机）。 */
    public static double effectiveSeconds(int baseSeconds, int cpu) {
        return effectiveSeconds(baseSeconds, cpu, 0);
    }

    /** 有效研究时长（秒）= 基准秒数 ÷ (CPU 倍率 × 磁带预读倍率)。 */
    public static double effectiveSeconds(int baseSeconds, int cpu, int tape) {
        return Math.max(0, baseSeconds) / combinedSpeedMultiplier(cpu, tape);
    }
}
