/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

/**
 * <b>计算设备新架构 v6 · 终端档位（纯类，零 MC import）</b> —— 小型机终端 T1 / 晶体管终端 T2。
 *
 * <h2>只规定「上限」，没有范围 / 距离概念</h2>
 * 网络模式（邻接簇 + 数据线）下，终端只按连通组件的柜机数量计；
 * 档位把计数夹到 {@link #maxCpu()} / {@link #maxStorage()} / {@link #maxPsu()} /
 * {@link #maxFan()} / {@link #maxTape()} / {@link #maxReader()} 以内。
 * <ul>
 *   <li>T1 = 小型机终端 {@code minicomputer_terminal}：上限取旧小型机固定列数 8/4/4/8/2；</li>
 *   <li>T2 = 晶体管终端 {@code transistor_computer_terminal}：上限取
 *       {@link ResearchTuning#MAX_CPU} 等（12/10/10/12/8）。</li>
 * </ul>
 * <p>旧版固定多方块模式（哨兵命中）继续用各自的 {@code HOST_*} 常量与旧公式，不读本类上限。
 */
public final class ComputerTerminalTier {

    /** 档位：1980 年代小型机终端（T1）。 */
    public static final int KIND_MINICOMPUTER = 0;
    /** 档位：晶体管终端（T2）。 */
    public static final int KIND_TRANSISTOR = 1;

    /** 小型机终端（T1）：上限 8/4/4/8/2，读卡柜上限 4。 */
    public static final ComputerTerminalTier T1 = new ComputerTerminalTier(
            KIND_MINICOMPUTER, "minicomputer_terminal",
            8, 4, 4, 8, 2, 4);
    /** 晶体管终端（T2）：上限 12/10/10/12/8，读卡柜上限 8。 */
    public static final ComputerTerminalTier T2 = new ComputerTerminalTier(
            KIND_TRANSISTOR, "transistor_computer_terminal",
            ResearchTuning.MAX_CPU, ResearchTuning.MAX_STORAGE, ResearchTuning.MAX_PSU,
            ResearchTuning.MAX_FANS, ResearchTuning.MAX_TAPE, 8);

    private final int kind;
    private final String terminalBlockId;
    private final int maxCpu;
    private final int maxStorage;
    private final int maxPsu;
    private final int maxFan;
    private final int maxTape;
    private final int maxReader;

    private ComputerTerminalTier(int kind, String terminalBlockId, int maxCpu, int maxStorage,
                                 int maxPsu, int maxFan, int maxTape, int maxReader) {
        this.kind = kind;
        this.terminalBlockId = terminalBlockId;
        this.maxCpu = maxCpu;
        this.maxStorage = maxStorage;
        this.maxPsu = maxPsu;
        this.maxFan = maxFan;
        this.maxTape = maxTape;
        this.maxReader = maxReader;
    }

    /** 按档位号取档位；未知回落到 T1。 */
    public static ComputerTerminalTier of(int kind) {
        return kind == KIND_TRANSISTOR ? T2 : T1;
    }

    /** 档位号（{@link #KIND_MINICOMPUTER} / {@link #KIND_TRANSISTOR}）。 */
    public int kind() {
        return kind;
    }

    /** 对应的终端方块短 id。 */
    public String terminalBlockId() {
        return terminalBlockId;
    }

    /** CPU 上限。 */
    public int maxCpu() {
        return maxCpu;
    }

    /** 存储上限。 */
    public int maxStorage() {
        return maxStorage;
    }

    /** 电源上限。 */
    public int maxPsu() {
        return maxPsu;
    }

    /** 散热上限。 */
    public int maxFan() {
        return maxFan;
    }

    /** 磁带上限。 */
    public int maxTape() {
        return maxTape;
    }

    /** 读卡柜上限。 */
    public int maxReader() {
        return maxReader;
    }

    /**
     * 维护寿命（秒，满载运行 3 小时 / 10 小时口径）：
     * T1 小型机 10 小时（36,000 s）、T2 晶体管 3 小时（10,800 s）。
     * 见 {@link ComputerMaintenance}。
     */
    public double cpuLifeSeconds() {
        return ComputerMaintenance.lifeSeconds(kind);
    }

    /** 每台计算柜的维护物品与数量（T1 = 保养套件 ×1；T2 = 晶体管 ×4）。 */
    public int maintenanceItemKind() {
        return kind == KIND_TRANSISTOR
                ? ComputerMaintenance.ITEM_TRANSISTOR : ComputerMaintenance.ITEM_KIT;
    }

    /** 每台计算柜的维护物品数量。 */
    public int maintenanceItemCount() {
        return kind == KIND_TRANSISTOR
                ? ComputerMaintenance.TRANSISTOR_PER_CPU_CABINET
                : ComputerMaintenance.KIT_PER_CPU_CABINET;
    }

    /** 旧版固定模式 CPU 计算单元数：T1 = 8（处理器板 ×1 列）、T2 = 4（CPU 柜 ×2 列）。 */
    public int oldCpuUnits() {
        return kind == KIND_TRANSISTOR ? 4 : 8;
    }

    /** 旧版固定模式每个计算单元折算的 CPU 列数。 */
    public int oldCpuColsPerUnit() {
        return kind == KIND_TRANSISTOR ? 2 : 1;
    }
}
