/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

/**
 * <b>计算设备新架构 v6 · 规则与 W 供电公式（纯类，零 MC import）</b>。
 *
 * <h2>v6 W 供电口径</h2>
 * <ul>
 *   <li>每台<b>已接电</b>电源柜 = {@link #PSU_W_PER_CABINET} 600 W；总供电 = 已接电电源柜数 × 600；</li>
 *   <li>柜机功耗 W（每台）：终端 50 · 计算柜 100 · 存储柜 60 · 散热柜 40 · 磁带柜 30 · 读卡柜 20；
 *       电源柜不计功耗；</li>
 *   <li>总功耗 ≤ 总供电 → 满速；0 &lt; 总供电 &lt; 总功耗 → 按比例降速（× 总供电/总功耗，不冻结）；
 *       总供电 = 0 → 停机冻结「电源柜未接电」；</li>
 *   <li>底线：≥1 计算 / ≥1 存储 / ≥1 电源 / ≥1 散热（磁带 / 读卡可选）。</li>
 * </ul>
 * <p>🔸 2026-12-31 task-159：旧版固定模式（旧 FE 上限口径）已删除；本类只服务 v6 网络模式。
 */
public final class ComputerNetworkRules {

    private ComputerNetworkRules() {
    }

    /** 终端自身功耗 W。 */
    public static final int TERMINAL_POWER_W = 50;
    /** 每台已接电电源柜的额定供电 W。 */
    public static final int PSU_W_PER_CABINET = 600;

    /** 缺项位：缺计算柜。 */
    public static final int MISSING_CPU = 1;
    /** 缺项位：缺存储柜。 */
    public static final int MISSING_STORAGE = 2;
    /** 缺项位：缺电源柜。 */
    public static final int MISSING_PSU = 4;
    /** 缺项位：缺散热柜。 */
    public static final int MISSING_FAN = 8;

    /** 网络状态：正常可运行。 */
    public static final int STATUS_OK = 0;
    /** 网络状态：组件含 ≥2 台终端（冲突，柜机不计）。 */
    public static final int STATUS_CONFLICT = 1;
    /** 网络状态：组件有节点区块未加载（冻结上次快照）。 */
    public static final int STATUS_INCOMPLETE = 2;
    /** 网络状态：全部电源柜未接电（总供电 0 → 停机冻结）。 */
    public static final int STATUS_NO_POWER = 3;
    /** 网络状态：缺最低柜机（计算/存储/电源/散热）。 */
    public static final int STATUS_MISSING = 4;
    /** 网络状态：计算柜全部失效（寿命耗尽 → 无可用 CPU）。 */
    public static final int STATUS_ALL_CPU_FAILED = 5;

    /** 单条数据线最大距离（格，欧氏距离）。 */
    public static final int MAX_LINK_DISTANCE = 32;
    /** 每个接线柱最多链接数。 */
    public static final int MAX_LINKS_PER_CONNECTOR = 6;
    /** 单连通组件节点上限（终端 + 柜机 + 接线柱）。 */
    public static final int MAX_COMPONENT_NODES = 512;
    /** 电源柜「已接电」判定窗口（tick，5 秒）。 */
    public static final int PSU_ACTIVE_WINDOW_TICKS = 100;

    /** 终端功耗 W。 */
    public static int terminalPowerW() {
        return TERMINAL_POWER_W;
    }

    /** 某角色每台功耗 W。 */
    public static int cabinetPowerW(ComputerCabinetRole role) {
        return role == null ? 0 : role.powerW();
    }

    /** 总功耗 W = 终端 50 + 计算 100×n + 存储 60×n + 散热 40×n + 磁带 30×n + 读卡 20×n（PSU 不计）。 */
    public static int totalDrawW(int cpu, int storage, int fan, int tape, int reader) {
        return TERMINAL_POWER_W
                + 100 * clamp(cpu, 0, ResearchTuning.MAX_CPU)
                + 60 * clamp(storage, 0, ResearchTuning.MAX_STORAGE)
                + 40 * clamp(fan, 0, ResearchTuning.MAX_FANS)
                + 30 * clamp(tape, 0, ResearchTuning.MAX_TAPE)
                + 20 * clamp(reader, 0, 8);
    }

    /** 总供电 W = 已接电电源柜数 × 600（按档位上限夹紧）。 */
    public static int totalSupplyW(int energizedPsus, ComputerTerminalTier tier) {
        int max = tier == null ? ResearchTuning.MAX_PSU : tier.maxPsu();
        return clamp(energizedPsus, 0, max) * PSU_W_PER_CABINET;
    }

    /**
     * 供电倍率：总供电 ≤ 0 → 0；总功耗 ≤ 总供电 → 1；否则 总供电 / 总功耗（不冻结、按比例降速）。
     */
    public static double powerRatio(int drawW, int supplyW) {
        if (supplyW <= 0) {
            return 0.0;
        }
        if (drawW <= 0 || supplyW >= drawW) {
            return 1.0;
        }
        return (double) supplyW / (double) drawW;
    }

    /** 缺项位掩码（计算/存储/电源/散热任一为 0 即置位）。 */
    public static int missingMask(int cpu, int storage, int psu, int fan) {
        int mask = 0;
        if (cpu <= 0) {
            mask |= MISSING_CPU;
        }
        if (storage <= 0) {
            mask |= MISSING_STORAGE;
        }
        if (psu <= 0) {
            mask |= MISSING_PSU;
        }
        if (fan <= 0) {
            mask |= MISSING_FAN;
        }
        return mask;
    }

    /** 缺项掩码里缺的类别数（0..4）。 */
    public static int missingCount(int mask) {
        int n = 0;
        for (int bit = 1; bit <= 8; bit <<= 1) {
            if ((mask & bit) != 0) {
                n++;
            }
        }
        return n;
    }

    /** rank6 需要的最少散热柜数 = ceil((3 + 9 × CPU) / 10)（等价的温度公式解）。 */
    public static int fansNeededForRank6(int cpu) {
        int c = clamp(cpu, 0, ResearchTuning.MAX_CPU);
        int need = (3 + 9 * c + 9) / 10;
        return Math.max(0, need);
    }

    /** 按档位上限夹紧后的柜机计数（数组顺序：cpu, storage, psu, fan, tape, reader）。 */
    public static int[] clampCounts(ComputerTerminalTier tier, int cpu, int storage, int psu,
                                    int fan, int tape, int reader) {
        ComputerTerminalTier t = tier == null ? ComputerTerminalTier.T1 : tier;
        return new int[] {
                clamp(cpu, 0, t.maxCpu()),
                clamp(storage, 0, t.maxStorage()),
                clamp(psu, 0, t.maxPsu()),
                clamp(fan, 0, t.maxFan()),
                clamp(tape, 0, t.maxTape()),
                clamp(reader, 0, t.maxReader()),
        };
    }

    /** 判定网络状态（已假定组件归属/加载/计数已解析）：缺项 → 全失效 → 未接电 → 正常。 */
    public static int resolveStatus(int missingMask, boolean anyCpuPresent, int activeCpu,
                                    int supplyW) {
        if (missingMask != 0) {
            if ((missingMask & MISSING_CPU) != 0 && anyCpuPresent && activeCpu <= 0) {
                return STATUS_ALL_CPU_FAILED;
            }
            return STATUS_MISSING;
        }
        if (supplyW <= 0) {
            return STATUS_NO_POWER;
        }
        return STATUS_OK;
    }

    private static int clamp(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }
}
